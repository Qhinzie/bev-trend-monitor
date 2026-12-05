"""scripts/finalize_venue_capture.py — D49 completion pass (2026-11-18).

User directive: remove Bar Dalia entirely; fix or verify the remaining
venues (Canon, Latona, Bottlehouse, Santos); remove any that stay unfixable.

  Fixes applied (all pull-verified before this run):
    Canon        -> 2 PDFs (Captain's List + Fall Menu)
    Latona Pub   -> /menu + /cocktails
    Bottlehouse  -> 3 PDFs (drink, eat, happy-hour)
    Santos Lounge-> 4 PDFs (cocktail/mocktail, food, wine, happy-hour)
  Removals:
    Bar Dalia    -> JS-shell menu (urllib cannot render); user: remove entirely
  Re-captures the four fixed venues into baseline-class sightings.

Usage: ./.venv/bin/python scripts/finalize_venue_capture.py
"""
import json, pathlib, sqlite3, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import monitor.config as cfg
from monitor.store import Store, utcnow
from monitor.ingest import Ingester, fetch_text, make_alias_pattern, matches
from monitor import events

FIXES = [
    # (exact store name, menu_url, extra_urls, note)
    ("Canon", "http://www.canonseattle.com/",
     ["https://static1.squarespace.com/static/643e09a58e53b57a6af92794/t/6ac56ce3922105425f6b9142/1791323363254/Oct+2026+Captains+List.pdf",
      "http://www.canonseattle.com/s/Fall-2026-Menu-5x24.pdf"],
     "PDF menus (Captain's List + Fall)"),
    ("Latona Pub", "http://www.latonapub.com/menu",
     ["http://www.latonapub.com/cocktails"],
     "menu + cocktails pages"),
    ("Bottlehouse", "http://bottlehouseseattle.com/menu/",
     ["https://bottlehouseseattle.com/wp-content/uploads/2025/05/BH-MENU-05022025-MOBILE-DRINK.pdf",
      "https://bottlehouseseattle.com/wp-content/uploads/2025/05/BH-MENU-05022025-MOBILE-EAT.pdf",
      "https://bottlehouseseattle.com/wp-content/uploads/2025/04/BH-HH-MENU-04042025-MOBILE_01.pdf"],
     "PDF menus (drink, eat, happy-hour)"),
    ("Santos Lounge", "https://santehtx.com/menu/",
     ["http://santehtx.com/wp-content/uploads/2026/11/Sante-Cocktail-Mocktail-Menu.pdf",
      "http://santehtx.com/wp-content/uploads/2026/11/Sante-Food-Menu.pdf",
      "http://santehtx.com/wp-content/uploads/2026/11/Sante-Full-Wine-List.pdf",
      "http://santehtx.com/wp-content/uploads/2026/11/Sante-Happy-Hour-Menu.pdf"],
     "PDF menus (cocktail, food, wine, happy-hour)"),
]

REMOVE = ["Bar Dalia"]

def main():
    cfg.ensure_dirs()
    store = Store(cfg.STORE_PATH)
    events.bind(store)
    # ---- removals ----
    for name in REMOVE:
        row = store.db.execute("SELECT venue_id FROM venues WHERE name=?", (name,)).fetchone()
        if not row:
            print(f'[remove] NOT FOUND: {name}')
            continue
        vid = row['venue_id']
        store.db.execute("DELETE FROM sightings WHERE venue_id=?", (vid,))
        store.db.execute("UPDATE venues SET status='removed' WHERE venue_id=?", (vid,))
        events.info('baseline', 'swap_pass', f'remove {name}', 'JS-shell menu unfixable; user directive remove entirely')
        print(f'[remove] {name} (#{vid}) venue->removed, sightings deleted')
    store.db.commit()
    # ---- fixes: repoint URL sets ----
    for name, url, extras, note in FIXES:
        row = store.db.execute("SELECT venue_id FROM venues WHERE name=?", (name,)).fetchone()
        if not row:
            print(f'[fix] NOT FOUND: {name}')
            continue
        store.db.execute("UPDATE venues SET menu_url=?, menu_urls=?, menu_class='html-menu' WHERE venue_id=?",
                         (url, json.dumps(extras), row['venue_id']))
        events.info('baseline', 'swap_pass', f'fix {name}', note)
        print(f'[fix] {name}: {1+len(extras)} URLs ({note})')
    store.db.commit()
    # ---- re-capture fixed venues ----
    ing = Ingester(store, 'baseline')
    print('\n[re-capture]')
    for name, url, extras, note in FIXES:
        row = store.db.execute("SELECT venue_id, metro FROM venues WHERE name=?", (name,)).fetchone()
        if not row:
            continue
        vid, metro = row['venue_id'], row['metro']
        # drop previous empty exhaustive capture for this venue to avoid dupes
        store.db.execute("DELETE FROM sightings WHERE venue_id=? AND detail LIKE ?",
                         (vid, 'baseline (replacement capture%'))
        store.db.commit()
        found = {}
        for u in [url] + extras:
            try:
                body = fetch_text(u, timeout=40)
            except Exception as e:
                print(f'  {name}: fetch ERR {u} {str(e)[:60]}')
                continue
            for ent in store.entities():
                nm = ent['entity']
                pat = make_alias_pattern([nm] + ing.aliases.get(nm, []))
                if matches(pat, body):
                    found[nm] = found.get(nm, 0) + 1
            print(f'  {name}: {u.split("/")[-1][:44]:44s} len={len(body):>7d} entities={dict(sorted(found.items())) if False else sum(1 for _ in found)}...')
        for ent, n in found.items():
            eid = store.entity_id(ent)
            store.db.execute(
                "INSERT INTO sightings (venue_id, metro, entity_id, entity, entity_type, source, observed_at, detail) "
                "VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(venue_id, entity_id, observed_at, source) DO NOTHING",
                (vid, metro, eid, ent, 'product', 'menu', utcnow(),
                 f'baseline (replacement capture {name}, {n} pages)'))
        store.db.commit()
        print(f'  {name}: {len(found)} distinct entities captured')
    # ---- status summary ----
    counts = store.db.execute(
        "SELECT status, COUNT(*) c FROM venues GROUP BY status").fetchall()
    print('\nSTATUS:', {r['status']: r['c'] for r in counts})
    store.close()

if __name__ == '__main__':
    main()
