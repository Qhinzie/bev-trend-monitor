"""Scratch-only regressions for capture output, preparation paths and snapshots."""
import contextlib
import hashlib
import io
import pathlib
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from monitor import config as cfg, capture_jobs as jobs, console, controls
from monitor.snapshot import snapshot
from monitor.store import Store
from scripts.prepare_capture_store import fingerprints, prepare
from scripts.synth import neg_capture_integrity as fixtures


class CaptureFilesystem(unittest.TestCase):
    def fixture(self):
        case = fixtures.CaptureIntegrity()
        case.setUp()
        self.addCleanup(case.doCleanups)
        return case

    def capture_with_stream(self, case, stream, **kwargs):
        redirect = contextlib.redirect_stdout
        with patch('contextlib.redirect_stdout', side_effect=lambda unused: redirect(stream)), \
             patch('capture_run.configure_output'):
            return case.run_capture(**kwargs)

    def test_legacy_codec_unicode_capture_succeeds(self):
        case = self.fixture()
        with io.TextIOWrapper(io.BytesIO(), encoding='cp1252') as stream:
            self.assertEqual(self.capture_with_stream(case, stream, tag='round-漢'), 0)
        self.assertEqual(jobs.state()['status'], 'complete')

    def test_partial_completion_cannot_be_invalidated_by_legacy_codec(self):
        case = self.fixture()
        count = [0]
        def fetch(url):
            count[0] += 1
            if count[0] == 1:
                raise OSError('fixture unread menu')
            return 'Yuzu $14'
        with io.TextIOWrapper(io.BytesIO(), encoding='cp437') as stream:
            self.assertEqual(self.capture_with_stream(case, stream, body=fetch), 22)
        run = jobs.state()
        self.assertEqual((run['status'], run['published'], run['snapshot_saved']),
                         ('incomplete', 1, 1))

    def test_failed_log_sink_does_not_fail_capture(self):
        case = self.fixture()
        class FailedLog:
            def write(self, text):
                raise OSError('fixture log unavailable')
            def flush(self):
                raise OSError('fixture log unavailable')
        self.assertEqual(self.capture_with_stream(case, FailedLog()), 0)
        self.assertEqual(jobs.state()['status'], 'complete')

    def test_configure_real_redirected_stream_as_utf8(self):
        with io.TextIOWrapper(io.BytesIO(), encoding='cp1252') as stream:
            with patch.object(console.sys, 'stdout', stream), \
                 patch.object(console.sys, 'stderr', stream):
                console.configure_output()
                self.assertEqual(stream.encoding, 'utf-8')
                self.assertEqual(stream.errors, 'backslashreplace')
                console.diagnostic_print('漢 —')

    def test_ui_worker_has_utf8_environment(self):
        self.fixture()
        import app
        import os
        from unittest.mock import Mock
        worker = Mock(pid=os.getpid())
        with patch.object(app.subprocess, 'Popen', return_value=worker) as launch, \
             patch('threading.Thread'), \
             patch.dict(os.environ, {'PYTHONIOENCODING': 'cp1252'}):
            result = app.launch_capture('unicode-漢')
        self.assertTrue(result['ok'])
        self.assertEqual(launch.call_args.kwargs['env']['PYTHONIOENCODING'],
                         'utf-8:backslashreplace')

    def test_preparation_with_escaped_path_preserves_real_rows_and_closes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            folder = root / 'review#1 % 漢 space'
            folder.mkdir()
            path = folder / 'monitor.db'
            with contextlib.closing(sqlite3.connect(path)) as db, db:
                db.execute('CREATE TABLE sentinel(value TEXT)')
                db.execute("INSERT INTO sentinel VALUES ('preserve me')")
            before = fingerprints(path)
            self.assertEqual(before['sentinel'][0], 1)
            backup, recorded = prepare(path)
            self.assertEqual(recorded, before)
            self.assertEqual(fingerprints(backup), before)
            self.assertEqual(fingerprints(path)['sentinel'], before['sentinel'])
            self.assertFalse((root / 'review').exists())
            # Also exercises release of file handles on native Windows.
            path.rename(folder / 'renamed.db')

    def test_fingerprints_does_not_create_missing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / 'missing#1.db'
            with self.assertRaises(sqlite3.OperationalError):
                fingerprints(path)
            self.assertEqual(list(path.parent.iterdir()), [])

    def test_case_collision_refused_before_publication_and_exact_refresh_allowed(self):
        case = self.fixture()
        self.assertEqual(case.run_capture(tag='RoundA'), 0)
        files = {p.name: p.read_bytes() for p in cfg.SNAPSHOT_DIR.iterdir()}
        self.assertEqual(case.run_capture(tag='rounda'), 24)
        self.assertEqual(files, {p.name: p.read_bytes() for p in cfg.SNAPSHOT_DIR.iterdir()})
        with contextlib.closing(sqlite3.connect(cfg.STORE_PATH)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM evidence WHERE week='rounda'").fetchone()[0], 0)
        self.assertEqual(case.run_capture(tag='RoundA'), 0)
        self.assertEqual(case.run_capture(tag='RoundB'), 0)
        self.assertEqual(case.run_capture(tag='RoundA'), 24)  # Historical refresh still refused.

    def test_orphan_artifact_blocks_collision_without_renaming(self):
        self.fixture()
        cfg.SNAPSHOT_DIR.mkdir(exist_ok=True)
        path = cfg.SNAPSHOT_DIR / 'store_Archive.db'
        path.write_bytes(b'preserve orphan artifact')
        st = Store(cfg.STORE_PATH)
        try:
            ok, reason, code = controls.capture_guard(st, tag='archive')
            self.assertFalse(ok)
            self.assertEqual(code, 24)
            self.assertIn('collides', reason)
        finally:
            st.close()
        self.assertEqual(path.read_bytes(), b'preserve orphan artifact')

    def test_direct_snapshot_call_cannot_overwrite_case_variant(self):
        case = self.fixture()
        self.assertEqual(case.run_capture(tag='RoundA'), 0)
        path = cfg.SNAPSHOT_DIR / 'store_RoundA.db'
        before = hashlib.sha256(path.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError, 'collides'):
            snapshot('rounda')
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), before)


if __name__ == '__main__':
    unittest.main()
