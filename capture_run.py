"""On-demand capture: collect privately, publish a coherent checkpoint, freeze it."""

import argparse
import datetime
import os
import sys
import tempfile
import pathlib

from monitor import config as cfg, events, report, novel_context, capture_jobs as jobs
from monitor.store import Store, utcnow
from monitor.console import configure_output, diagnostic_print
from monitor.ingest import run_week as ingest_run
from monitor.flags import FlagEngine
from monitor.snapshot import snapshot


class StageFailure(Exception):
    def __init__(self, stage, code, cause):
        super().__init__(f"{stage} failed: {cause}")
        self.code = code


def main():
    configure_output()
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--no-snapshot", action="store_true")
    ap.add_argument("--reports", action="store_true")
    ap.add_argument("--no-novel-context", action="store_true")
    ap.add_argument("--screenshots", action="store_true")
    ap.add_argument("--run-id", help=argparse.SUPPRESS)
    args = ap.parse_args()
    cfg.ensure_dirs()
    main_path = cfg.STORE_PATH
    st = Store(main_path)
    with events.destination(main_path):
        from monitor.controls import capture_guard

        ok, reason, code = capture_guard(st, tag=args.tag)
        st.close()
        if not ok:
            events.error(args.tag, "capture", f"capture REFUSED: {reason}")
            if args.run_id:
                jobs.update(
                    args.run_id,
                    status="failed",
                    message=reason,
                    exit_code=code,
                    finished_at=utcnow(),
                )
            raise SystemExit(code)
        try:
            run_id = args.run_id or jobs.reserve(args.tag)
            record = jobs.state(run_id)
            if not record or record["tag"] != args.tag or record["status"] != "queued":
                raise RuntimeError(
                    "Capture reservation is missing or no longer queued."
                )
        except RuntimeError as e:
            events.error(args.tag, "capture", str(e))
            raise SystemExit(23)
        jobs.update(
            run_id, status="running", pid=os.getpid(), message="Starting capture"
        )
        try:
            with tempfile.TemporaryDirectory(
                prefix=f"capture-{run_id}-", dir=main_path.parent
            ) as temp:
                work_path = pathlib.Path(temp) / "monitor.db"
                jobs.copy_database(main_path, work_path)
                cfg.STORE_PATH = work_path
                work = Store(work_path)
                try:
                    incomplete = _run_stages(args, work, run_id, main_path)
                finally:
                    work.close()
                    cfg.STORE_PATH = main_path
                jobs.update(run_id, stage="publish", message="Saving checkpoint")
                jobs.publish(work_path, main_path, args.tag, run_id=run_id)
            status = "incomplete" if incomplete else "complete"
            msg = (
                ("Partial — results saved; incomplete: " + ", ".join(incomplete))
                if incomplete
                else "Capture complete"
            )
            outcome = {
                "status": status,
                "message": msg,
                "exit_code": 22 if incomplete else 0,
                "finished_at": utcnow(),
                "snapshot_saved": int(not args.no_snapshot),
            }
            if not args.no_snapshot:
                jobs.update(run_id, stage="snapshot", message="Freezing checkpoint")
                events.info(args.tag, "stage", "stage STARTED: snapshot")
                try:
                    snapshot(args.tag, args.screenshots, run_id=run_id, outcome=outcome)
                    events.info(args.tag, "stage", "stage COMPLETE: snapshot")
                except Exception as e:
                    events.error(args.tag, "snapshot", f"snapshot FAILED: {e}")
                    outcome.update(
                        status="incomplete",
                        message=(msg + "; snapshot failed") if incomplete else "Partial — results saved; snapshot failed",
                        exit_code=22,
                        snapshot_saved=0,
                    )
            jobs.update(run_id, stage="finished", **outcome)
            events.log(
                args.tag,
                "capture",
                "info" if outcome["status"] == "complete" else "warn",
                outcome["message"],
            )
            diagnostic_print(f'[capture {args.tag}] {outcome["message"]}')
            code = outcome["exit_code"]
        except BaseException as e:
            cfg.STORE_PATH = main_path
            code = getattr(e, "code", 20)
            if not isinstance(code, int):
                code = 20
            jobs.update(
                run_id,
                status="failed",
                message=str(e),
                exit_code=code,
                finished_at=utcnow(),
            )
            events.error(args.tag, "capture", f"capture FAILED: {e}")
            if isinstance(e, (KeyboardInterrupt, SystemExit)):
                raise
        finally:
            cfg.STORE_PATH = main_path
        if code:
            raise SystemExit(code)


def _run_stages(args, store, run_id, main_path):
    incomplete = []

    def stage(name, fatal, fn, *a, **kw):
        jobs.update(run_id, path=main_path, stage=name, message=f"Running {name}")
        events.info(args.tag, "stage", f"stage STARTED: {name}")
        start = datetime.datetime.now(datetime.timezone.utc)
        try:
            result = fn(*a, **kw)
            events.info(
                args.tag,
                "stage",
                f"stage COMPLETE: {name}",
                f"duration_s={(datetime.datetime.now(datetime.timezone.utc)-start).total_seconds():.1f}",
            )
            return result
        except Exception as e:
            events.error(args.tag, name, f"{name} FAILED", str(e)[:400])
            if fatal:
                raise StageFailure(name, 20 if name == "ingest" else 21, e) from e
            incomplete.append(name)

    result = stage("ingest", True, ingest_run, args.tag)
    if result.get("menu_gaps"):
        incomplete.append("menu coverage")
    incomplete.extend(
        f'{ch} channel ({g["state"]})'
        for ch, g in result.get("channel_gaps", {}).items()
    )
    if not args.no_novel_context:
        stage("novel-context", False, novel_context.run, store, args.tag)
    eng = FlagEngine(store, args.tag)
    stage("flags", True, eng.run)
    stage("media-gate", True, eng.media_gate_flags)
    stage("bluesky-gate", True, eng.bluesky_gate_flags)
    if args.reports and store.has_capture(args.tag):
        stage(
            "reports",
            False,
            report.week_report,
            store,
            args.tag,
            temperature=cfg.LLM_TEMPERATURE,
        )
        batch = store.reports(week=args.tag, entity=report.BATCH_ENTITY)
        if (not batch or batch[0]["status"] != "ok") and "reports" not in incomplete:
            incomplete.append("reports")
    return incomplete


if __name__ == "__main__":
    main()
