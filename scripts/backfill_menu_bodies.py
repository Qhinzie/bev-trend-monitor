"""scripts/backfill_menu_bodies.py — D51 follow-up: baseline body backfill.

The swap-pass scripts wrote replacement sightings directly, bypassing the
D50 persist hook inside ingest_menus() — so menu_bodies carried bodies for
only 1 of 12 replacement venues. This backfills baseline bodies for every
active replacement venue by re-fetching its URL set (single or multi-page)
and UPSERTing into menu_bodies (venue_id, week='baseline') — idempotent,
no quota cost (plain menu fetches).

Usage: ./.venv/bin/python scripts/backfill_menu_bodies.py
"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import monitor.config as cfg
from monitor.ingest import Ingester, fetch_text
from monitor.store import Store, utcnow
from monitor import events


def main():
    cfg.ensure_dirs()
    store = Store(cfg.STORE_PATH)
    events.bind(store)
    ing = Ingester(store, 'baseline')
    venues = [v for v in store.venues(active_only=True)
              if v['coverage'] == 'replacement-2026-11-18']
    print(f'[backfill] {len(venues)} replacement venues')
    done = 0
    for v in venues:
        urls = ing._venue_urls(v)
        body_bits, status = [], 'ok'
        for u in urls:
            try:
                b = fetch_text(u, timeout=60)
                if b.strip():
                    body_bits.append(b)
            except Exception as e:
                status = f'error:{str(e)[:40]}'
                events.error('baseline', 'ingest', f'backfill fetch failed {v["name"]}',
                             str(e)[:200])
        body = "\n".join(body_bits)
        if not body.strip():
            print(f'  {v["name"][:34]:34s} EMPTY ({status}) — no body persisted')
            continue
        import hashlib
        h = hashlib.sha256(body.encode()).hexdigest()
        store.db.execute(
            "INSERT INTO menu_bodies (venue_id, venue, metro, week, sha256, body, captured_at) "
            "VALUES (?,?,?,?,?,?,?) "
            "ON CONFLICT(venue_id, week) DO UPDATE SET "
            "sha256=excluded.sha256, body=excluded.body, captured_at=excluded.captured_at",
            (v['venue_id'], v['name'], v['metro'], 'baseline', h, body, utcnow()))
        done += 1
        print(f'  {v["name"][:34]:34s} {len(body):>7d} chars from {len(urls)} page(s)')
    store.db.commit()
    n = store.db.execute("SELECT COUNT(DISTINCT venue_id) c FROM menu_bodies").fetchone()['c']
    print(f'[backfill] persisted {done}; menu_bodies now covers {n} distinct venues')
    store.close()


if __name__ == '__main__':
    main()
