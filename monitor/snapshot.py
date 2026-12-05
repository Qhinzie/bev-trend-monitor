"""SQLite-consistent frozen checkpoint and evidence export."""

import argparse
import hashlib
import json
import os
import tempfile
from urllib.parse import quote
from monitor import config as cfg
from monitor.store import Store, utcnow
from monitor import capture_jobs as jobs


def snapshot_names(tag):
    name = quote(tag, safe="")
    return (f"store_{name}.db", f"evidence_{name}.jsonl", f"manifest_{name}.json")


def collision_reason(tag, store):
    """Refuse case-only filename collisions on every OS; keep exact refresh."""
    wanted = snapshot_names(tag)
    folded = {name.casefold() for name in wanted}
    recorded = store.db.execute(
        "SELECT week AS tag FROM evidence UNION SELECT tag FROM snapshots"
    ).fetchall()
    for row in recorded:
        other = row['tag']
        if other != tag and folded.intersection(n.casefold() for n in snapshot_names(other)):
            return f"Capture tag {tag!r} collides with saved tag {other!r} on case-insensitive filesystems. Choose a distinct tag."
    if cfg.SNAPSHOT_DIR.exists():
        for path in cfg.SNAPSHOT_DIR.iterdir():
            if path.name not in wanted and path.name.casefold() in folded:
                return f"Capture tag {tag!r} collides with an existing checkpoint filename. Choose a distinct tag."
    return None


def snapshot(tag, with_screenshots=False, *, run_id=None, outcome=None):
    cfg.ensure_dirs()
    # Also guard direct snapshot callers, before replacing any frozen files.
    st = Store(cfg.STORE_PATH)
    try:
        reason = collision_reason(tag, st)
        if reason:
            raise ValueError(reason)
    finally:
        st.close()
    dest, js, mpath = (cfg.SNAPSHOT_DIR / name for name in snapshot_names(tag))
    created = utcnow()
    with tempfile.TemporaryDirectory(dir=cfg.SNAPSHOT_DIR) as temp:
        from pathlib import Path

        tmp = Path(temp)
        jobs.copy_database(cfg.STORE_PATH, tmp / "store.db")
        frozen = Store(tmp / "store.db")
        try:
            frozen.freeze(tag)
            if run_id and outcome:
                jobs.update(run_id, path=tmp / "store.db", stage="finished", **outcome)
            with (tmp / "evidence.jsonl").open("w") as f:
                for table in ("evidence", "flags"):
                    for row in frozen.db.execute(f"SELECT * FROM {table}"):
                        f.write(json.dumps(dict(row)) + "\n")
        finally:
            frozen.close()
        sha = hashlib.sha256((tmp / "store.db").read_bytes()).hexdigest()

        def display(path):
            try:
                return str(path.relative_to(cfg.PROJECT_ROOT))
            except ValueError:
                return str(path)

        manifest = {
            "tag": tag,
            "created_at": created,
            "store_file": display(dest),
            "store_sha256": sha,
            "evidence_export": display(js),
            "screenshots": with_screenshots,
        }
        (tmp / "manifest.json").write_text(json.dumps(manifest, indent=2))
        os.replace(tmp / "store.db", dest)
        os.replace(tmp / "evidence.jsonl", js)
        os.replace(tmp / "manifest.json", mpath)
    st = Store(cfg.STORE_PATH)
    try:
        st.freeze(tag, sha)
    finally:
        st.close()
    return manifest


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--screenshots", action="store_true")
    args = ap.parse_args()
    print(snapshot(args.tag, args.screenshots))
