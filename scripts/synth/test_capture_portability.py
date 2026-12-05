"""Offline portability checks; native process/lock tests also run on Windows.

Run: python -m unittest scripts.synth.test_capture_portability -v
No providers, credentials, or production database access.
"""
import ctypes
import errno
import os
import pathlib
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

from monitor import operation_lock, process_state, capture_jobs, capture_lock
from monitor import config as cfg
from monitor.store import Store, utcnow


class CapturePortability(unittest.TestCase):
    def test_invalid_pids_never_probe(self):
        with patch.object(process_state.os, 'kill') as kill:
            for pid in (None, '', 'bad', 0, -1, 2**40):
                self.assertFalse(process_state.pid_alive(pid))
            kill.assert_not_called()

    def test_windows_status_is_read_only_and_closes_handles(self):
        for result, expected in ((258, True), (0, False), (0xFFFFFFFF, True)):
            with self.subTest(result=result):
                kernel = Mock()
                kernel.OpenProcess.return_value = 123
                kernel.WaitForSingleObject.return_value = result
                with patch.object(process_state.sys, 'platform', 'win32'), \
                     patch.object(ctypes, 'WinDLL', return_value=kernel, create=True), \
                     patch.object(process_state.os, 'kill') as kill:
                    self.assertEqual(process_state.pid_alive(42), expected)
                kernel.OpenProcess.assert_called_once_with(0x00100000, False, 42)
                kernel.WaitForSingleObject.assert_called_once_with(123, 0)
                kernel.CloseHandle.assert_called_once_with(123)
                kill.assert_not_called()
                kernel.TerminateProcess.assert_not_called()

    def test_windows_missing_or_inaccessible_pid(self):
        for error, expected in ((87, False), (5, True), (8, True)):
            with self.subTest(error=error):
                kernel = Mock()
                kernel.OpenProcess.return_value = 0
                with patch.object(process_state.sys, 'platform', 'win32'), \
                     patch.object(ctypes, 'WinDLL', return_value=kernel, create=True), \
                     patch.object(ctypes, 'get_last_error', return_value=error, create=True), \
                     patch.object(process_state.os, 'kill') as kill:
                    self.assertEqual(process_state.pid_alive(42), expected)
                kernel.WaitForSingleObject.assert_not_called()
                kernel.CloseHandle.assert_not_called()
                kill.assert_not_called()

    def test_windows_handle_closes_on_probe_error(self):
        kernel = Mock()
        kernel.OpenProcess.return_value = 123
        kernel.WaitForSingleObject.side_effect = OSError('probe failed')
        with patch.object(ctypes, 'WinDLL', return_value=kernel, create=True):
            with self.assertRaises(OSError):
                process_state._windows_alive(42)
        kernel.CloseHandle.assert_called_once_with(123)

    @unittest.skipIf(sys.platform == 'win32', 'POSIX-only probe branch')
    def test_posix_dead_and_permission_denied(self):
        with patch.object(process_state.os, 'kill', side_effect=ProcessLookupError):
            self.assertFalse(process_state.pid_alive(42))
        with patch.object(process_state.os, 'kill', side_effect=PermissionError):
            self.assertTrue(process_state.pid_alive(42))

    def test_both_capture_paths_share_safe_probe(self):
        self.assertIs(capture_jobs.alive, process_state.pid_alive)
        self.assertIs(capture_lock._pid_alive, process_state.pid_alive)

    def test_windows_lock_uses_same_byte_and_releases_on_exception(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            (root / 'operations.lock').write_bytes(b'old lock contents')
            calls = []
            def locking(fd, mode, count):
                calls.append((os.lseek(fd, 0, os.SEEK_CUR), mode, count))
            crt = types.SimpleNamespace(LK_NBLCK=2, LK_UNLCK=0, locking=locking)
            with patch.object(cfg, 'DATA_DIR', root), \
                 patch.object(operation_lock.sys, 'platform', 'win32'), \
                 patch.dict(sys.modules, {'msvcrt': crt, 'fcntl': None}):
                with self.assertRaisesRegex(ValueError, 'body failure'):
                    with operation_lock.exclusive():
                        raise ValueError('body failure')
            self.assertEqual(calls, [(0, 2, 1), (0, 0, 1)])
            self.assertEqual((root / 'operations.lock').read_bytes(), b'old lock contents')

    def test_windows_lock_contention_and_other_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            for error, expected in ((errno.EACCES, RuntimeError), (errno.EBADF, OSError)):
                with self.subTest(error=error):
                    locking = Mock(side_effect=OSError(error, 'lock failure'))
                    crt = types.SimpleNamespace(LK_NBLCK=2, LK_UNLCK=0, locking=locking)
                    with patch.object(cfg, 'DATA_DIR', root), \
                         patch.object(operation_lock.sys, 'platform', 'win32'), \
                         patch.dict(sys.modules, {'msvcrt': crt, 'fcntl': None}):
                        with self.assertRaises(expected):
                            with operation_lock.exclusive():
                                self.fail('Failed lock must not enter operation')
                    self.assertEqual(locking.call_count, 1)

    def test_native_polling_preserves_worker_and_recovers_after_exit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / 'scratch.db'
            st = Store(path)
            child = subprocess.Popen([sys.executable, '-c',
                                      'import sys; sys.stdin.read()'], stdin=subprocess.PIPE)
            try:
                st.db.execute("INSERT INTO capture_runs(run_id,tag,status,stage,pid,started_at) VALUES (?,?,?,?,?,?)",
                              ('portability', 'scratch', 'running', 'ingest', child.pid, utcnow()))
                st.db.commit()
                for _ in range(10):
                    self.assertTrue(capture_jobs.alive(child.pid))
                    self.assertTrue(capture_lock._pid_alive(child.pid))
                    self.assertEqual(capture_jobs.recover(st.db), [])
                    self.assertIsNone(child.poll(), 'Status polling terminated worker')
                child.stdin.close()
                child.wait(timeout=10)
                self.assertFalse(process_state.pid_alive(child.pid))
                self.assertEqual(len(capture_jobs.recover(st.db)), 1)
                self.assertEqual(capture_jobs.recover(st.db), [])
                self.assertEqual(st.db.execute('SELECT status FROM capture_runs').fetchone()[0], 'failed')
            finally:
                if child.poll() is None:
                    child.terminate()
                    child.wait(timeout=10)
                if child.stdin and not child.stdin.closed:
                    child.stdin.close()
                st.close()

    def test_native_lock_excludes_second_process_and_releases(self):
        child_code = '''import pathlib,sys
from monitor import config as cfg
from monitor.operation_lock import exclusive
cfg.DATA_DIR=pathlib.Path(sys.argv[1])
try:
    with exclusive(): pass
except RuntimeError:
    sys.exit(23)
'''
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            def contender():
                return subprocess.run([sys.executable, '-c', child_code, directory],
                                      capture_output=True, text=True, timeout=15)
            with patch.object(cfg, 'DATA_DIR', root):
                with self.assertRaisesRegex(ValueError, 'body failure'):
                    with operation_lock.exclusive():
                        result = contender()
                        self.assertEqual(result.returncode, 23, result.stderr)
                        raise ValueError('body failure')
                result = contender()
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
