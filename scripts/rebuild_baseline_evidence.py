"""scripts/rebuild_baseline_evidence.py — D51 baseline evidence re-derivation.

After the D48/D49 venue campaign the week='baseline' evidence rows still
described the pre-campaign roster (menus_total 9..20 per metro; replacement
venues' 145 sightings unfolded; 2 baseline sightings from swapped venues
still countable). This rebuilds baseline evidence from the sightings table
joined to ACTIVE venues only:

  incidence  = distinct active venues per entity-metro with baseline-origin
               menu sightings (detail LIKE 'baseline%' — covers both the
               original 'baseline calibration (venue ...)' rows and the
               campaign's 'baseline (replacement capture ...)' rows)
  menu_total = active venue count per metro

Semantics mirror corpus_calibrate.py (venue-count per entity-metro); the
difference is the source of truth (live sightings vs snapshot manifest),
which is required because the campaign's replacement venues have no
snapshot files.

Usage: ./.venv/bin/python scripts/rebuild_baseline_evidence.py
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import monitor.config as cfg
from monitor.store import Store, utcnow
from monitor import events

def main():
    cfg.ensure_dirs()
    store = Store(cfg.STORE_PATH)
    events.bind(store)

    # 1) per-metro active totals
    metro_total = {}
    for v in store.venues(active_only=True):
        metro_total[v['metro']] = metro_total.get(v['metro'], 0) + 1

    # 2) incidence: distinct active venues per (metro, entity) with
    #    baseline-origin menu sightings
    rows = store.db.execute(
        "SELECT s.metro, s.entity, COUNT(DISTINCT s.venue_id) n "
        "FROM sightings s "
        "JOIN venues v ON v.venue_id = s.venue_id AND v.status='active' "
        "WHERE s.source='menu' AND s.detail LIKE 'baseline%' "
        "GROUP BY s.metro, s.entity").fetchall()

    # 3) wipe + rewrite baseline evidence
    store.db.execute("DELETE FROM evidence WHERE week='baseline'")
    for r in rows:
        metro, entity, n = r['metro'], r['entity'], r['n']
        store.set_evidence('baseline', metro, entity, n,
                           metro_total.get(metro, 0), 0, 0, utcnow())
    store.db.commit()

    # 4) report
    print(f'[D51] baseline evidence rebuilt from {len(rows)} entity-metro groups')
    print(f'[D51] metro totals (active): '
          + ', '.join(f'{m}={metro_total[m]}' for m in sorted(metro_total)))
    ev = store.db.execute("SELECT COUNT(*) c, SUM(menu_incidence) i, "
                          "SUM(menu_total) t FROM evidence WHERE week='baseline'").fetchone()
    print(f'[D51] evidence: rows={ev["c"]} total_incidence={ev["i"]} total_menu_denom={ev["t"]}')

    # 5) visibility check: the two swapped-venue sightings must be gone from
    #    every countable path
    for tok in ('port', 'vodka'):
        bv = store.baseline_venues(tok)
        print(f'[D51] baseline_venues({tok}) = {bv} (post-campaign, active-only)')
    store.close()

if __name__ == '__main__':
    main()
