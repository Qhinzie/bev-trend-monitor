"""Offline lifecycle and checkpoint regressions. No live providers or LLMs."""

import contextlib
import io
import json
import pathlib
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from monitor import config as cfg, events, controls, capture_jobs as jobs, media_gate
from monitor.store import Store, utcnow
from monitor.ingest import Ingester
from monitor.flags import FlagEngine
import capture_run


class CaptureIntegrity(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name)
        (self.root / "data").mkdir()
        (self.root / "scripts").mkdir()
        (self.root / "scripts/vocabulary.json").write_text("{}")
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        for key, value in {
            "DATA_DIR": self.root / "data",
            "STORE_PATH": self.root / "data/monitor.db",
            "ALIAS_FILE": self.root / "data/aliases.json",
            "SNAPSHOT_DIR": self.root / "snapshots",
        }.items():
            self.stack.enter_context(patch.object(cfg, key, value))
        self.stack.enter_context(
            patch.object(controls, "VOCAB", self.root / "scripts/vocabulary.json")
        )
        cfg.save_aliases({"yuzu": ["yuzu"]})
        st = Store(cfg.STORE_PATH)
        for i in range(4):
            st.upsert_venue(
                "Denver", f"Fixture {i}", "bar", f"https://fixture.invalid/{i}", "html"
            )
        st.upsert_entity(
            "yuzu",
            "ingredient",
            aliases=["yuzu"],
            initial_state="novel",
            baseline_freq=0,
        )
        st.set_evidence("baseline", "Denver", "yuzu", 0, 4, 0, 0, utcnow())
        st.close()
        self.stack.enter_context(events.destination(cfg.STORE_PATH))
        self.stack.enter_context(patch("monitor.ingest.time.sleep"))
        # Any accidental network access fails rather than spending quota.
        self.stack.enter_context(
            patch(
                "urllib.request.urlopen",
                side_effect=AssertionError("Network prohibited in offline test"),
            )
        )
        self.addCleanup(self.temp.cleanup)

    def run_capture(
        self,
        tag="capture",
        body="Yuzu $14",
        bsky=None,
        flags_error=False,
        snapshot_error=False,
    ):
        with contextlib.ExitStack() as stack:
            stack.enter_context(
                patch.object(
                    sys,
                    "argv",
                    ["capture_run.py", tag, "--no-novel-context", "--reports"],
                )
            )
            stack.enter_context(
                patch(
                    "monitor.ingest.fetch_text",
                    side_effect=body if callable(body) else None,
                    return_value=body,
                )
            )
            stack.enter_context(
                patch.object(
                    Ingester,
                    "ingest_bluesky",
                    return_value={"yuzu": 0} if bsky is None else bsky,
                )
            )
            stack.enter_context(
                patch.object(Ingester, "ingest_mediacloud", return_value={"yuzu": 0})
            )
            stack.enter_context(
                patch(
                    "monitor.report.llm_call",
                    return_value="Fixture report based on current evidence.",
                )
            )
            if flags_error:
                stack.enter_context(
                    patch.object(
                        FlagEngine,
                        "run",
                        side_effect=ValueError("fixture flags failure"),
                    )
                )
            if snapshot_error:
                stack.enter_context(
                    patch.object(
                        capture_run,
                        "snapshot",
                        side_effect=OSError("fixture disk error"),
                    )
                )
            with contextlib.redirect_stdout(io.StringIO()):
                try:
                    capture_run.main()
                    return 0
                except SystemExit as e:
                    return e.code

    def rows(self, table, tag="capture"):
        with contextlib.closing(sqlite3.connect(cfg.STORE_PATH)) as db, db:
            db.row_factory = sqlite3.Row
            return [
                dict(r)
                for r in db.execute(f"SELECT * FROM {table} WHERE week=?", (tag,))
            ]

    def test_success_runs_full_pipeline_and_freezes_terminal_state(self):
        self.assertEqual(self.run_capture(), 0)
        run = jobs.state()
        self.assertEqual(run["status"], "complete")
        self.assertEqual(run["snapshot_saved"], 1)
        self.assertEqual(self.rows("evidence")[0]["menu_incidence"], 4)
        self.assertTrue(self.rows("reports"))
        with contextlib.closing(sqlite3.connect(cfg.SNAPSHOT_DIR / "store_capture.db")) as db, db:
            self.assertEqual(
                db.execute("SELECT status FROM capture_runs").fetchone()[0], "complete"
            )
        st = Store(cfg.STORE_PATH)
        try:
            self.assertIn("capture", st.snapshot_tags())
        finally:
            st.close()

    def test_refresh_removes_old_presence_and_report(self):
        self.assertEqual(self.run_capture(), 0)
        self.assertEqual(self.run_capture(body="Beer $8"), 0)
        self.assertEqual(self.rows("evidence")[0]["menu_incidence"], 0)
        self.assertEqual(self.rows("sightings"), [])
        self.assertEqual(self.rows("flags"), [])
        self.assertFalse(
            any("Fixture report" in r["text"] for r in self.rows("reports"))
        )
        self.assertEqual(self.rows("evidence", "baseline")[0]["menu_incidence"], 0)

    def test_failed_refresh_retains_entire_published_checkpoint(self):
        self.run_capture()
        before = {
            t: self.rows(t) for t in ("evidence", "flags", "reports", "menu_bodies")
        }
        self.assertEqual(self.run_capture(body="Beer $8", flags_error=True), 21)
        self.assertEqual(jobs.state()["status"], "failed")
        self.assertFalse(jobs.state()["published"])
        self.assertEqual(before, {t: self.rows(t) for t in before})

    def test_partial_fetch_cannot_keep_a_previous_body(self):
        self.run_capture()

        def fetch(url):
            if url.endswith("/0"):
                raise OSError("fixture offline")
            return "Yuzu $14"

        self.assertEqual(self.run_capture(body=fetch), 22)
        self.assertEqual(len(self.rows("menu_bodies")), 3)
        self.assertEqual(self.rows("evidence")[0]["menu_total"], 3)
        self.assertEqual(jobs.state()["status"], "incomplete")
        self.assertIn("Partial", jobs.state()["message"])
        self.assertIn("menu coverage", jobs.state()["message"])
        with contextlib.closing(sqlite3.connect(cfg.STORE_PATH)) as db, db:
            level, message = db.execute(
                "SELECT level,message FROM events WHERE source='capture' ORDER BY id DESC LIMIT 1"
            ).fetchone()
        self.assertEqual(level, "warn")
        self.assertIn("results saved", message)

    def test_empty_extraction_fails_without_a_checkpoint(self):
        self.assertEqual(self.run_capture(body=""), 20)
        self.assertFalse(jobs.state()["published"])
        self.assertEqual(self.rows("evidence"), [])

    def test_dead_social_channel_saves_incomplete_not_zero(self):
        self.assertEqual(self.run_capture(bsky={}), 22)
        self.assertIsNone(self.rows("evidence")[0]["bluesky_count"])
        self.assertEqual(jobs.state()["snapshot_saved"], 1)

    def test_snapshot_failure_is_incomplete_with_saved_results(self):
        self.assertEqual(self.run_capture(snapshot_error=True), 22)
        self.assertTrue(jobs.state()["published"])
        self.assertFalse(jobs.state()["snapshot_saved"])
        self.assertIn("Partial", jobs.state()["message"])
        self.assertIn("snapshot failed", jobs.state()["message"])
        self.assertNotIn("Capture complete", jobs.state()["message"])
        with contextlib.closing(sqlite3.connect(cfg.STORE_PATH)) as db, db:
            self.assertEqual(db.execute(
                "SELECT level FROM events WHERE source='capture' ORDER BY id DESC LIMIT 1"
            ).fetchone()[0], "warn")
            self.assertEqual(db.execute(
                "SELECT level FROM events WHERE source='snapshot' ORDER BY id DESC LIMIT 1"
            ).fetchone()[0], "error")

    def test_logging_survives_closed_caller_connection(self):
        st = Store(cfg.STORE_PATH)
        events.bind(st)
        st.close()
        events.error("test", "report", "fixture failure")
        with contextlib.closing(sqlite3.connect(cfg.STORE_PATH)) as db, db:
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM events WHERE tag='test'").fetchone()[
                    0
                ],
                1,
            )

    def test_missing_current_social_measurement_does_not_flag(self):
        st = Store(cfg.STORE_PATH)
        try:
            st.set_channel_baseline("yuzu", "bluesky_vol7", 2, "old1")
            st.set_channel_baseline("yuzu", "bluesky_vol7", 8, "old2")
            self.assertEqual(FlagEngine(st, "new").bluesky_gate_flags(), [])
            st.set_channel_baseline("yuzu", "bluesky_vol7", 16, "new")
            self.assertTrue(FlagEngine(st, "new").bluesky_gate_flags())
        finally:
            st.close()

    def test_persistence_keeps_unmeasured_capture_gap(self):
        st = Store(cfg.STORE_PATH)
        try:
            for tag, ent in [("a", "yuzu"), ("gap", "other"), ("c", "yuzu")]:
                st.set_evidence(tag, "Denver", ent, 1, 4, 0, 0, utcnow())
            weeks, sustained = FlagEngine(st, "c").first_sustained_captures("yuzu")
            self.assertIn("gap", weeks)
            self.assertNotIn("Denver", sustained)
            self.assertEqual(FlagEngine(st, "a").prior_count("yuzu", "a"), 0)
        finally:
            st.close()

    def test_recent_media_pair_not_hidden_by_old_pair(self):
        series = {
            f"{y}{m}": n
            for y, n in [(2022, 2), (2023, 2), (2024, 10), (2025, 2), (2026, 20)]
            for m in ("01", "02")
        }
        self.assertEqual(media_gate.gate_series(series, as_of="202611")[0], "202601")

    def test_unknown_baseline_cannot_become_verified_novel(self):
        with patch.object(controls, "baseline_presence", return_value=(None, 0)):
            ok, msg = controls.add_token(
                "elderflower", media_backfill=False, bluesky_baseline=False
            )
        self.assertFalse(ok)

    def test_corrupt_alias_file_refuses_before_capture(self):
        cfg.ALIAS_FILE.write_text("{broken")
        st = Store(cfg.STORE_PATH)
        try:
            self.assertFalse(controls.capture_guard(st, "new")[0])
        finally:
            st.close()

    def test_reservation_prevents_second_launch_and_review(self):
        run = jobs.reserve("one")
        with self.assertRaises(RuntimeError):
            jobs.reserve("two")
        self.assertFalse(
            controls.add_token(
                "elderflower", media_backfill=False, bluesky_baseline=False
            )[0]
        )
        self.assertEqual(jobs.state(run)["status"], "queued")

    def test_partial_baseline_refuses_and_full_db_baseline_works_without_files(self):
        st = Store(cfg.STORE_PATH)
        try:
            for vid in range(1, 5):
                st.db.execute(
                    "INSERT INTO menu_bodies(venue_id,venue,metro,week,sha256,body,captured_at) VALUES (?,?,?,?,?,?,?)",
                    (
                        vid,
                        f"Fixture {vid}",
                        "Denver",
                        "baseline",
                        "fixture",
                        "Beer $8",
                        utcnow(),
                    ),
                )
            st.db.commit()
            # Legacy calibration totals must not redefine the delivered roster.
            st.db.execute("UPDATE evidence SET menu_total=231 WHERE week='baseline'")
            st.db.commit()
            self.assertEqual(controls.baseline_presence("elderflower", [], st), (0, 4))
            self.assertEqual(controls.baseline_presence("beer", [], st), (4, 4))
            st.db.execute("DELETE FROM menu_bodies WHERE venue_id=4")
            st.db.commit()
            # An unrelated body must not substitute for the missing roster ID.
            st.db.execute("INSERT INTO menu_bodies(venue_id,venue,metro,week,sha256,body,captured_at) VALUES (999,'Unrelated','Denver','baseline','x','Beer $8',?)", (utcnow(),))
            st.db.commit()
            with patch("corpus_calibrate.resolve_baseline_bodies", return_value={}):
                self.assertIsNone(controls.baseline_presence("elderflower", [], st)[0])
            # Blank fallback content must also remain unmeasured.
            with patch("corpus_calibrate.resolve_baseline_bodies", return_value={4: ('Denver','Fixture 4','  ')}):
                self.assertIsNone(controls.baseline_presence("elderflower", [], st)[0])
        finally:
            st.close()

    def test_http_status_retains_failed_attempt_and_unknown_id_is_not_success(self):
        from fastapi.testclient import TestClient
        import api_server

        run = jobs.reserve("attempt")
        with TestClient(api_server.app) as client:
            reply = client.get("/api/capture/state", params={"run_id": run}).json()
            self.assertTrue(reply["inflight"])
            self.assertEqual(reply["run"]["status"], "queued")
            jobs.update(
                run,
                status="failed",
                message="fixture failure",
                finished_at=utcnow(),
                exit_code=20,
            )
            reply = client.get("/api/capture/state", params={"run_id": run}).json()
            self.assertFalse(reply["inflight"])
            self.assertEqual(reply["run"]["status"], "failed")
            self.assertIsNone(
                client.get("/api/capture/state?run_id=missing").json()["run"]
            )

    def test_api_refusal_is_logged_and_never_launches(self):
        from fastapi.testclient import TestClient
        import api_server

        cfg.ALIAS_FILE.write_text("{broken")
        with patch.object(api_server.A, "launch_capture") as launch, TestClient(
            api_server.app
        ) as client:
            response = client.post("/api/capture", json={"tag": "refused"}).json()
            self.assertFalse(response["ok"])
            launch.assert_not_called()
        with contextlib.closing(sqlite3.connect(cfg.STORE_PATH)) as db, db:
            self.assertEqual(
                db.execute(
                    "SELECT COUNT(*) FROM events WHERE tag='refused' AND level='error'"
                ).fetchone()[0],
                1,
            )

    def test_report_api_can_log_failure_after_a_control_closed_its_store(self):
        from fastapi.testclient import TestClient
        import api_server

        self.run_capture()
        st = Store(cfg.STORE_PATH)
        events.bind(st)
        st.db.execute("DELETE FROM reports WHERE week='capture'")
        st.db.commit()
        st.close()
        with patch(
            "monitor.report.llm_call", side_effect=ValueError("fixture unavailable")
        ), TestClient(api_server.app) as client:
            response = client.get("/api/report?batch=true&tag=capture")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["prov"]["status"], "error")

    def test_publish_failure_rolls_back_entire_replacement(self):
        self.run_capture()
        before = self.rows("evidence")
        work = self.root / "broken.db"
        jobs.copy_database(cfg.STORE_PATH, work)
        with contextlib.closing(sqlite3.connect(work)) as db, db:
            db.execute("UPDATE evidence SET menu_incidence=0 WHERE week='capture'")
            db.execute("DROP TABLE flags")
        with self.assertRaises(sqlite3.OperationalError):
            jobs.publish(work, cfg.STORE_PATH, "capture")
        self.assertEqual(self.rows("evidence"), before)

    def test_stopped_process_becomes_failed(self):
        run = jobs.reserve("stopped")
        jobs.update(run, pid=999999999)
        self.assertEqual(jobs.state(run)["status"], "failed")
        self.assertEqual(jobs.state(run)["status"], "failed")
        with contextlib.closing(sqlite3.connect(cfg.STORE_PATH)) as db, db:
            rows = db.execute("SELECT level,message,detail FROM events WHERE tag='stopped' AND source='capture'").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "error")
        self.assertIn("exit 20", rows[0][1])
        self.assertIn("starting", rows[0][1])
        self.assertIn(run, rows[0][2])
        from fastapi.testclient import TestClient
        import api_server
        with TestClient(api_server.app) as client:
            state = client.get('/api/state').json()
            self.assertEqual(state['audit_tag'], 'stopped')
            self.assertNotEqual(state['latest'], 'stopped')
            logs = client.get('/api/events?tag=stopped').json()['rows']
            self.assertEqual(len(logs), 1)
            self.assertEqual(logs[0]['lvl'], 'error')

    def test_recovery_event_failure_rolls_back_status(self):
        run = jobs.reserve("rollback")
        folder = cfg.DATA_DIR / f'capture-{run}-fixture'
        folder.mkdir()
        jobs.update(run, pid=999999999)
        with contextlib.closing(sqlite3.connect(cfg.STORE_PATH)) as db, db:
            db.execute("CREATE TRIGGER reject_recovery BEFORE INSERT ON events BEGIN SELECT RAISE(ABORT, 'fixture'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            jobs.state(run)
        with contextlib.closing(sqlite3.connect(cfg.STORE_PATH)) as db, db:
            self.assertEqual(db.execute('SELECT status FROM capture_runs WHERE run_id=?', (run,)).fetchone()[0], 'queued')
            self.assertTrue(folder.exists())
            db.execute('DROP TRIGGER reject_recovery')
        self.assertEqual(jobs.state(run)['status'], 'failed')


    def test_stopped_refresh_cleanup_preserves_checkpoint_and_retry(self):
        self.run_capture()
        before = self.rows("evidence")
        run = jobs.reserve("capture")
        folder = cfg.DATA_DIR / f"capture-{run}-fixture"
        folder.mkdir()
        (folder / "monitor.db").write_text("unfinished work")
        legacy = cfg.DATA_DIR / "capture-old-random"
        legacy.mkdir()
        protected = cfg.DATA_DIR / "snapshots"
        protected.mkdir()
        (protected / "keep.db").write_text("saved snapshot")
        # A live refresh must keep its staging folder.
        self.assertEqual(jobs.state(run)['status'], 'queued')
        self.assertTrue(folder.exists())
        jobs.update(run, pid=999999999, status='running')
        # Reservation also recovers a dead attempt before starting its retry.
        retry = jobs.reserve("capture")
        retry_folder = cfg.DATA_DIR / f"capture-{retry}-fixture"
        retry_folder.mkdir()
        self.assertFalse(folder.exists())
        self.assertEqual(jobs.state(run)['status'], 'failed')
        self.assertTrue(retry_folder.exists())
        self.assertTrue(legacy.exists())
        self.assertEqual((protected / 'keep.db').read_text(), 'saved snapshot')
        self.assertEqual(self.rows('evidence'), before)
        jobs.update(retry, status='failed')
        self.assertEqual(self.run_capture(), 0)

    def test_cleanup_keeps_published_results_and_does_not_follow_symlinks(self):
        self.run_capture()
        before = self.rows('evidence')
        run = jobs.reserve('capture')
        jobs.update(run, pid=999999999, status='running', published=1, stage='snapshot')
        target = self.root / 'protected'
        target.mkdir()
        (target / 'keep').write_text('keep')
        link = cfg.DATA_DIR / f'capture-{run}-link'
        link.symlink_to(target, target_is_directory=True)
        folder = cfg.DATA_DIR / f'capture-{run}-fixture'
        folder.mkdir()
        state = jobs.state(run)
        self.assertTrue(state['published'])
        self.assertFalse(folder.exists())
        self.assertTrue(link.is_symlink())
        self.assertEqual((target / 'keep').read_text(), 'keep')
        self.assertEqual(self.rows('evidence'), before)

    def test_cleanup_failure_warns_and_allows_next_capture(self):
        run = jobs.reserve('stopped')
        folder = cfg.DATA_DIR / f'capture-{run}-fixture'
        folder.mkdir()
        jobs.update(run, pid=999999999)
        with patch.object(jobs.shutil, 'rmtree', side_effect=PermissionError('fixture denied')):
            self.assertEqual(jobs.state(run)['status'], 'failed')
        self.assertTrue(folder.exists())
        jobs.state(run)
        with contextlib.closing(sqlite3.connect(cfg.STORE_PATH)) as db, db:
            rows = db.execute("SELECT level,detail FROM events WHERE source='capture_cleanup'").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], 'warn')
        self.assertIn(run, rows[0][1])
        self.assertIsNotNone(jobs.reserve('next'))

    def test_direct_cli_and_api_promote_share_whole_token_review(self):
        import scripts.promote_novel as cli

        with patch.object(
            controls, "promote_candidate", return_value=(True, "fixture promoted")
        ) as promote, patch.object(
            sys, "argv", ["promote_novel.py", "5", "--canonical", "yuzu"]
        ):
            cli.main()
        promote.assert_called_once()
        self.assertEqual(promote.call_args.args, (5, "yuzu"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
