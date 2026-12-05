"""Persistent attempt state and atomic publication of a capture's records."""

import os
import contextlib
import sqlite3
import uuid
import pathlib
import shutil
from monitor.store import Store, utcnow
from monitor import config as cfg
from monitor.process_state import pid_alive as alive

ACTIVE = ("queued", "running")
SCOPED = {
    "menu_reads": "week",
    "sightings": "week",
    "menu_bodies": "week",
    "evidence": "week",
    "flags": "week",
    "reports": "week",
    "channel_baselines": "tag",
    "novel_context": "week",
    "novel_tokens": "tag",
}


def recover(db):
    """Record worker loss and its audit event in the caller's transaction."""
    recovered = []
    for row in db.execute(
        "SELECT run_id,pid,tag,stage FROM capture_runs WHERE status IN ('queued','running')"
    ).fetchall():
        if not alive(row["pid"]):
            stamp = utcnow()
            message = "Capture process stopped before recording an outcome."
            changed = db.execute(
                "UPDATE capture_runs SET status='failed',finished_at=?,message=?,exit_code=20 "
                "WHERE run_id=? AND status IN ('queued','running')",
                (stamp, message, row["run_id"]),
            ).rowcount
            if changed:
                # Conditional transition prevents duplicate logs from concurrent
                # pollers; the same transaction makes status and event inseparable.
                db.execute(
                    "INSERT INTO events(tag,source,level,message,detail,created_at) "
                    "VALUES (?,?,?,?,?,?)",
                    (row["tag"], "capture", "error",
                     f"Capture FAILED (exit 20): {message} Last recorded stage: {row['stage']}.",
                     f"run_id={row['run_id']}; pid={row['pid']}; detected during recovery",
                     stamp),
                )
                recovered.append(dict(row))
    return recovered


def cleanup_recovered(recovered, path):
    """After committing failure, remove only UUID-owned staging directories.

    Legacy random names, symlinks, snapshots and backups are never candidates.
    A warning leaves cleanup to the operator; failure recovery stays committed.
    """
    root = pathlib.Path(path).parent
    for run in recovered:
        run_id = run["run_id"]
        if not isinstance(run_id, str) or len(run_id) != 32:
            continue
        try:
            if uuid.UUID(run_id).hex != run_id:
                continue
        except ValueError:
            continue
        if alive(run["pid"]):
            continue
        try:
            for folder in root.glob(f"capture-{run_id}-*"):
                if folder.is_symlink() or not folder.is_dir():
                    continue
                try:
                    shutil.rmtree(folder)
                except FileNotFoundError:
                    pass  # Another recovery reader already removed it.
        except OSError as exc:
            with contextlib.closing(sqlite3.connect(path, timeout=30)) as db, db:
                db.execute(
                    "INSERT INTO events(tag,source,level,message,detail,created_at) VALUES (?,?,?,?,?,?)",
                    (run["tag"], "capture_cleanup", "warn",
                     "Stopped capture's temporary files could not be removed; manual cleanup may be needed.",
                     f"run_id={run_id}; {type(exc).__name__}: {exc}", utcnow()),
                )


def reserve(tag, path=None):
    from monitor.operation_lock import exclusive

    with exclusive():
        return _reserve(tag, path)


def _reserve(tag, path=None):
    st = Store(path or cfg.STORE_PATH)
    try:
        st.db.execute("BEGIN IMMEDIATE")
        recovered = recover(st.db)
        if st.db.execute(
            "SELECT 1 FROM capture_runs WHERE status IN ('queued','running')"
        ).fetchone():
            raise RuntimeError("Another capture is already queued or running.")
        run_id = uuid.uuid4().hex
        st.db.execute(
            "INSERT INTO capture_runs(run_id,tag,status,stage,pid,started_at,message) VALUES (?,?,?,?,?,?,?)",
            (
                run_id,
                tag,
                "queued",
                "starting",
                os.getpid(),
                utcnow(),
                "Capture queued",
            ),
        )
        st.db.commit()
        cleanup_recovered(recovered, path or cfg.STORE_PATH)
        return run_id
    finally:
        st.close()


def update(run_id, path=None, **fields):
    allowed = {
        "status",
        "stage",
        "pid",
        "finished_at",
        "message",
        "exit_code",
        "published",
        "snapshot_saved",
    }
    if not fields or not set(fields) <= allowed:
        raise ValueError("Invalid run fields")
    with contextlib.closing(
        sqlite3.connect(path or cfg.STORE_PATH, timeout=30)
    ) as db, db:
        db.execute(
            "UPDATE capture_runs SET "
            + ",".join(f"{k}=?" for k in fields)
            + " WHERE run_id=?",
            [*fields.values(), run_id],
        )


def state(run_id=None, path=None):
    st = Store(path or cfg.STORE_PATH)
    try:
        with st.db:
            recovered = recover(st.db)
        cleanup_recovered(recovered, path or cfg.STORE_PATH)
        row = st.db.execute(
            "SELECT * FROM capture_runs "
            + ("WHERE run_id=? " if run_id else "")
            + "ORDER BY rowid DESC LIMIT 1",
            (run_id,) if run_id else (),
        ).fetchone()
        return dict(row) if row else None
    finally:
        st.close()


def publish(work_path, main_path, tag, run_id=None):
    """One SQLite transaction: readers see either the old or new checkpoint.

    Only this tag's capture-owned records are replaced. Baseline, entities,
    vocabulary, other checkpoints, audit events and attempt history stay intact.
    IDs are allocated by the destination; evidence upserts retain old ordering.
    """
    st = Store(main_path)
    try:
        st.db.execute("ATTACH DATABASE ? AS captured", (str(work_path),))
        with st.db:
            for table, col in SCOPED.items():
                names = [
                    r["name"]
                    for r in st.db.execute(f"PRAGMA table_info({table})")
                    if r["name"] != "id"
                ]
                cols = ",".join(names)
                if table == "evidence":
                    # Preserve IDs of existing cells; remove cells no longer measured.
                    st.db.execute(
                        "DELETE FROM evidence WHERE week=? AND NOT EXISTS "
                        "(SELECT 1 FROM captured.evidence s WHERE s.week=evidence.week "
                        "AND s.metro=evidence.metro AND s.entity=evidence.entity)",
                        (tag,),
                    )
                    changes = ",".join(
                        f"{n}=excluded.{n}"
                        for n in names
                        if n not in ("week", "metro", "entity")
                    )
                    st.db.execute(
                        f"INSERT INTO evidence ({cols}) SELECT {cols} FROM captured.evidence WHERE week=? "
                        f"ON CONFLICT(week,metro,entity) DO UPDATE SET {changes}",
                        (tag,),
                    )
                elif table == "novel_tokens":
                    # Reviewed observations are human decisions, never capture output.
                    st.db.execute(
                        "DELETE FROM novel_tokens WHERE tag=? AND reviewed=0", (tag,)
                    )
                    st.db.execute(
                        f"INSERT INTO novel_tokens ({cols}) SELECT {cols} FROM captured.novel_tokens WHERE tag=? AND reviewed=0",
                        (tag,),
                    )
                else:
                    st.db.execute(f"DELETE FROM {table} WHERE {col}=?", (tag,))
                    st.db.execute(
                        f"INSERT INTO {table} ({cols}) SELECT {cols} FROM captured.{table} WHERE {col}=?",
                        (tag,),
                    )
            st.db.execute("DELETE FROM snapshots WHERE tag=?", (tag,))
            if run_id:
                st.db.execute(
                    "UPDATE capture_runs SET published=1 WHERE run_id=?", (run_id,)
                )
    finally:
        st.close()


def copy_database(source, destination):
    with contextlib.closing(sqlite3.connect(source)) as src, contextlib.closing(
        sqlite3.connect(destination)
    ) as dst:
        src.backup(dst)
