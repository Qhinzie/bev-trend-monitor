"""monitor/capture_lock.py — single in-flight capture lock (D79, 2026-11-21).

One capture may run at a time. The lock is a small FILE under data/ holding
the PID + tag + start time, owned by capture_run.py: acquired AFTER the
pre-capture guard passes (a refused run never leaves a lock), released on
EVERY exit path (success, fatal stage exit, SystemExit, exception).

Why a file, not a DB flag: the store can be locked/rolled back by a
crashed run; the lock file must survive kill -9 so the NEXT invocation can
detect and clear a stale run. Liveness = platform-safe, non-destructive PID check —
a stale lock with a dead PID is cleared on the next acquire.

The app reads capture_inflight() to grey the capture button; capture_run.py
owns acquire()/release().
"""
import json, os, pathlib, time

import monitor.config as cfg
from monitor.process_state import pid_alive as _pid_alive

LOCK = None  # resolved lazily (cfg.DATA_DIR may be redirected in tests)


def _lock_path():
    global LOCK
    if LOCK is None:
        LOCK = pathlib.Path(cfg.DATA_DIR) / 'capture.inflight'
    return LOCK


def capture_inflight():
    """(in_flight: bool, info: str) — for the UI button grey-out."""
    from monitor.capture_jobs import state, ACTIVE
    run = state()
    if run and run['status'] in ACTIVE:
        return True, f"tag {run['tag']} — {run['stage']}"
    p = _lock_path()
    if not p.exists():
        return False, ''
    try:
        d = json.loads(p.read_text())
    except (OSError, ValueError):
        return False, 'stale/corrupt lock'  # cleared on next acquire
    if not _pid_alive(d.get('pid')):
        return False, f'stale lock (pid {d.get("pid")} dead)'
    return True, f"pid {d.get('pid')} — tag {d.get('tag', '?')} — started {d.get('started_at', '?')}"


def acquire(tag):
    """Try to take the in-flight lock. Returns one of:
      'acquired'        — lock now ours
      'in_flight'       — another capture is LIVE (pid alive): refused
      'stale_replaced'  — a dead-run lock existed; cleared, now ours
    """
    p = _lock_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        try:
            d = json.loads(p.read_text())
        except (OSError, ValueError):
            d = {}
        if _pid_alive(d.get('pid')):
            return 'in_flight'
        # dead PID -> stale; clear and take over
        try:
            p.unlink()
        except OSError:
            pass
        stale = True
    else:
        stale = False
    p.write_text(json.dumps({
        'pid': os.getpid(), 'tag': tag,
        'started_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
    }))
    return 'stale_replaced' if stale else 'acquired'


def release():
    """Remove the lock IF it is ours (pid matches) — a foreign live lock
    is never clobbered by release."""
    p = _lock_path()
    if not p.exists():
        return
    try:
        d = json.loads(p.read_text())
    except (OSError, ValueError):
        d = {}
    if str(d.get('pid', '')) == str(os.getpid()):
        try:
            p.unlink()
        except OSError:
            pass


def clear_stale():
    """Force-remove a dead run's lock (operator tool / tests)."""
    p = _lock_path()
    if p.exists() and not _pid_alive(json.loads(p.read_text() or '{}').get('pid')):
        p.unlink()
