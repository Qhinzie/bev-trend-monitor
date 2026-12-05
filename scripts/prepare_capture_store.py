"""Back up a store, add capture metadata, and verify all existing rows survive.

Stop the app/capture processes before running. No provider calls or recalculation.
Usage: python scripts/prepare_capture_store.py --store data/monitor.db
"""

import argparse
import contextlib
import datetime
import hashlib
import json
import pathlib
import sqlite3
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from monitor.store import Store
from monitor.capture_jobs import copy_database


def fingerprints(path):
    uri = pathlib.Path(path).resolve().as_uri() + "?mode=ro"
    with contextlib.closing(sqlite3.connect(uri, uri=True)) as db:
        tables = [
            r[0]
            for r in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        ]
        out = {}
        for table in tables:
            quoted = '"' + table.replace('"', '""') + '"'
            rows = db.execute(f"SELECT * FROM {quoted} ORDER BY rowid").fetchall()
            out[table] = (
                len(rows),
                hashlib.sha256(json.dumps(rows, default=str).encode()).hexdigest(),
            )
        return out


def prepare(path):
    path = pathlib.Path(path).resolve()
    if not path.is_file():
        raise ValueError(f"No existing database: {path}")
    before = fingerprints(path)
    backup_dir = path.parent / "backups"
    backup_dir.mkdir(exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup = backup_dir / f"{path.stem}-before-capture-repair-{stamp}.db"
    copy_database(path, backup)
    try:
        st = Store(path)
        st.close()
        after = fingerprints(path)
        if any(after.get(table) != value for table, value in before.items()):
            raise RuntimeError("Migration changed existing records; original restored")
    except BaseException:
        copy_database(backup, path)
        raise
    return backup, before


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=pathlib.Path, required=True)
    args = parser.parse_args()
    backup, old = prepare(args.store)
    print(f"Backup: {backup}")
    print(
        f"Existing records verified unchanged across {len(old)} tables. Capture metadata is ready."
    )


if __name__ == "__main__":
    main()
