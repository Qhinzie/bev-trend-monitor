"""corpus_baseline_entities.py — Task #1: initial-state + baseline_freq for all entities.

Scans the 109 frozen baseline snapshots (manifest-pinned, LOCAL files, zero
network) with the same alias-matching the weekly scanner uses, then writes:
  - baseline_freq = distinct venues with the entity / 109
  - initial_state = 'established' if present at baseline,
                    'dormant' if seeded-but-absent (watchlist, unseen),
                    unchanged for post-baseline promotions (novel).

Consistency principle: baseline incidence must be measured with the SAME
matching logic as the weekly evidence vector, or the two aren't comparable.

Usage: ./.venv/bin/python corpus_baseline_entities.py [--dry-run]
Emits: baseline_freq/initial_state updates in store + a CSV summary.
"""
import argparse, csv, os, re, sys, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import monitor.config as cfg
from monitor.store import Store
from monitor.seed import load_aliases_default
from monitor.textmatch import make_alias_pattern, matches

ROOT = pathlib.Path(__file__).resolve().parent
SNAP_DIR = ROOT / 'corpus_seed' / 'baseline_snapshots'
MANIFEST = ROOT / 'corpus_seed' / 'clean' / 'baseline_manifest.csv'
OUT_CSV = ROOT / 'corpus_seed' / 'clean' / 'entity_baseline_states.csv'
NAME_RE = re.compile(r'^(?P<metro>[A-Za-z]+)--(?P<venue>.+?)--[0-9a-f]{10,}\.html$')
DEN = 109


def slug(name):
    return re.sub(r'[^A-Za-z0-9]+', '_', name).strip('_').lower()[:60]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    cfg.ensure_dirs()
    store = Store(cfg.STORE_PATH)

    # alias map: canonical -> [aliases], merging persisted file + seed defaults
    aliases = dict(load_aliases_default())
    aliases.update(cfg.load_aliases())          # promotions live here
    # fold in any DB entity without aliases (exact-name matching)
    for e in store.entities():
        al = e['aliases']
        try:
            import json
            al = json.loads(al) if al else []
        except Exception:
            al = []
        aliases.setdefault(e['entity'], []).extend(al or [])
    alias_lower = {canon: [a.lower() for a in alist if a] for canon, alist in aliases.items()}

    # file -> venue map from manifest (freeze record)
    files_by_key = {}
    for fn in os.listdir(SNAP_DIR):
        m = NAME_RE.match(fn)
        if m:
            files_by_key.setdefault((m['metro'], slug(m['venue'])), os.path.join(SNAP_DIR, fn))
    manifest = list(csv.DictReader(open(MANIFEST, encoding='utf-8-sig')))
    bodies = []
    for row in manifest:
        path = files_by_key.get((row['metro'], slug(row['venue'])))
        if path:
            try:
                bodies.append(open(path, encoding='utf-8', errors='replace').read())
            except Exception:
                pass

    # scan each canonical against all menus
    found = {}
    for canon, alist in alias_lower.items():
        pat = make_alias_pattern([canon] + alist)
        found[canon] = sum(1 for body in bodies if matches(pat, body))

    print(f'[scan] {len(bodies)}/{len(manifest)} baseline menus scanned, {len(found)} entities')
    if args.dry_run:
        print('DRY-RUN — no writes. Preview:')
    rows = []
    for e in store.entities():
        canon = e['entity']
        v = found.get(canon, 0)
        freq = round(v / DEN, 4)
        cur = e['initial_state']
        # state: established if present at baseline, dormant if watchlisted-unseen,
        # else keep existing (novel promotions stay novel, established stays)
        if cur in ('established', 'dormant', 'novel', None):
            new_state = cur if cur in ('established', 'dormant') else ('established' if v > 0 else 'dormant')
        else:
            new_state = 'established' if v > 0 else 'dormant'
        # baseline_freq is ALWAYS recomputed from this scan (matcher changes
        # invalidate prior values — consistency with sightings/evidence)
        changed = bool(new_state != cur or abs((new_freq := freq) - (e['baseline_freq'] or 0)) > 1e-9)
        rows.append({'entity_id': e['entity_id'], 'entity': canon, 'venues': v,
                     'baseline_freq': freq, 'initial_state': new_state,
                     'changed': changed})
        if changed:
            flag = 'WRITE' if not args.dry_run else 'DRY'
            print(f'  [{flag}] {canon:22s} venues={v:3d} freq={freq:.4f} state={cur} -> {new_state}')
    if not args.dry_run:
        for r in rows:
            if r['changed']:
                store.db.execute('UPDATE entities SET initial_state=?, baseline_freq=? WHERE entity=?',
                                 (r['initial_state'], r['baseline_freq'], r['entity']))
        store.db.commit()
        with open(OUT_CSV, 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        print(f'\n-> {OUT_CSV}')
    store.close()


if __name__ == '__main__':
    main()
