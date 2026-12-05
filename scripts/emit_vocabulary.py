"""scripts/emit_vocabulary.py — D69: emit scripts/vocabulary.json from the
reviewed worksheet (review_worksheet_vocab.csv) + live tracked set.

Shape (partition invariant — tracked ∪ vocabulary = the known set):
{
  "tracked": {"canonical": ["alias", ...], ...},     // from entities table (active), aliases from DB row
  "vocabulary": {category: [term, ...], ...},        // nested under spec-scope categories
  "tombstones": [{"term": ..., "category": ..., "note": ...}]  // removed-by-review, recognized as not-novel
}
Rows with action=remove become tombstones; rows without action stamp are
kept under their proposed_category (the default). swap→X rows use X.
Commentary only — no DB writes.
"""
import sys, json, csv, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import monitor.config as cfg; cfg.ensure_dirs()
from monitor.store import Store
from monitor.seed import load_aliases_default

ROOT = pathlib.Path(__file__).resolve().parents[1]
WS = ROOT / 'scripts' / 'd67_2026-11-19' / 'review_worksheet_vocab.csv'
OUT = ROOT / 'scripts' / 'vocabulary.json'


def main():
    store = Store(cfg.STORE_PATH)

    # D70: tracked aliases come from the MERGED map (seed + file + entities
    # columns) — the same map corpus_calibrate and the per-capture ingest match
    # with. The entities column alone under-matches (e.g. moscow mule's file
    # aliases: Cafe/Moscow Mule variants) and would drift from the freeze.
    merged = {}
    for canon, alist in (dict(load_aliases_default()) | cfg.load_aliases()).items():
        merged[canon] = [a.lower() for a in alist if a]
    for e in store.entities():
        try:
            al = json.loads(e['aliases']) if e['aliases'] else []
        except Exception:
            al = []
        if e['entity'] in merged:
            merged[e['entity']] += [a.lower() for a in al if a]
        else:
            merged[e['entity']] = [a.lower() for a in al if a]

    tracked = {canon: sorted(set(alist)) for canon, alist in sorted(merged.items())}

    vocab = {cat: [] for cat in (
        'beer', 'wine', 'spirits', 'cocktail_formats', 'low_abv_aperitif',
        'mixers_ingredients', 'brands', 'menu_chrome_service',
        'menu_descriptor_noise', 'non_alcoholic_out_of_scope')}
    # Preserve EXISTING tombstones (2026-11-28, capture-test fix): the C3
    # dismiss path (controls._tombstone_add) writes tombstones DIRECTLY to
    # vocabulary.json — they are authoritative and must never be clobbered
    # by a re-emit. The worksheet adds/keeps rows; anything already in the
    # file survives (union by term).
    try:
        existing_ts = json.loads(OUT.read_text()).get('tombstones', [])
    except (OSError, ValueError):
        existing_ts = []
    ts_by_term = {t['term'].lower(): t for t in existing_ts}
    tombstones = list(existing_ts)

    for r in csv.DictReader(open(WS)):
        term, cat, action = r.get('term', '').strip().lower(), (r.get('proposed_category') or '').strip(), (r.get('action') or '').strip()
        if not term:
            continue
        if action == 'remove':
            if term not in ts_by_term:
                tombstones.append({'term': term, 'category': cat,
                                   'note': (r.get('reviewer_note') or 'removed by review').strip()})
                ts_by_term[term] = tombstones[-1]
            continue
        if cat.startswith('swap→'):
            cat = cat[4:]
        if cat in vocab:
            vocab[cat].append(term)
        else:
            vocab.setdefault('other', []).append(term)

    # dedupe within categories + drop anything that became tracked (partition)
    tracked_lower = {t.lower() for t in tracked}
    for cat in list(vocab):
        seen, kept = set(), []
        for t in vocab[cat]:
            if t in tracked_lower or t in seen:
                continue
            seen.add(t); kept.append(t)
        vocab[cat] = sorted(kept)
    vocab = {k: v for k, v in vocab.items() if v}

    out = {'tracked': tracked, 'vocabulary': vocab, 'tombstones': tombstones}
    OUT.write_text(json.dumps(out, indent=2, sort_keys=True) + '\n')
    n_tracked = len(tracked)
    n_vocab = sum(len(v) for v in vocab.values())
    print(f"vocabulary.json -> tracked {n_tracked} | vocabulary {n_vocab} | tombstones {len(tombstones)}")
    for k, v in sorted(vocab.items()):
        print(f"  {k}: {len(v)}")
    # Consistency invariant (2026-11-28, capture-test fix): the SCAN list
    # (data/aliases.json) and this reference must not diverge — the cheese
    # bug was exactly that (aliases.json carried cheese; vocab.json's tracked
    # set did not, so the elevation 'known member' gate never saw it).
    # Fail loudly instead of silently emitting a divergent reference.
    try:
        aliases = cfg.load_aliases()
    except Exception:
        aliases = {}
    missing = sorted(set(aliases) - set(tracked))
    if missing:
        raise SystemExit(
            f'CONSISTENCY FAIL: aliases.json keys absent from vocabulary.json '
            f'tracked: {missing} — track or tombstone them, then re-emit '
            '(cheese/cheese-plate precedent, 2026-11-28).')


if __name__ == '__main__':
    main()
