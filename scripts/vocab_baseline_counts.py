"""scripts/vocab_baseline_counts.py — D70: baseline prevalence counts for the
expanded vocabulary (read-only measurement over the FROZEN baseline).

Not a re-baseline. The 74 baseline bodies (resolve_baseline_bodies, same
source corpus_calibrate uses) are scanned with the expanded matcher:
  - tracked entities: make_alias_pattern([canon] + aliases) — the SAME
    pattern calibrate used, so counts must match the freeze (regression check)
  - vocabulary terms: canonical word-boundary hits (vocabulary has no aliases)
Output: scripts/vocab_baseline.json {tracked: {...}, vocabulary: {...},
tombstones: {...}, corpus_size, computed_at} — prevalence in venue counts.

Regression gate: every tracked count must equal store.baseline_venues();
any mismatch is drift and FAILS the pass (nothing is written on failure).
"""
import sys, json, pathlib, datetime

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import monitor.config as cfg; cfg.ensure_dirs()
from monitor.store import Store
from monitor.textmatch import make_alias_pattern, matches
from monitor.review_batch import word_boundary_hits
from monitor.seed import load_aliases_default
import corpus_calibrate as cc

ROOT = pathlib.Path(__file__).resolve().parents[1]
VOCAB = ROOT / 'scripts' / 'vocabulary.json'
OUT = ROOT / 'scripts' / 'vocab_baseline.json'


def merged_aliases(store):
    """THE canonical alias map (same as corpus_calibrate + per-capture ingest):
    seed defaults + persisted file + DB entities columns. Anything that
    matches a tracked entity MUST use this — a narrower source silently
    under-matches and drifts from the freeze."""
    aliases = dict(load_aliases_default())
    aliases.update(cfg.load_aliases())
    for e in store.entities():
        try:
            al = json.loads(e['aliases']) if e['aliases'] else []
        except Exception:
            al = []
        aliases.setdefault(e['entity'], []).extend(al or [])
    return {c: [a.lower() for a in al if a] for c, al in aliases.items()}


def main():
    store = Store(cfg.STORE_PATH)
    bodies = cc.resolve_baseline_bodies(store)
    if len(bodies) != 74:
        print(f"ERROR: expected 74 baseline bodies, resolved {len(bodies)}")
        sys.exit(2)
    print(f"[d70] scanning {len(bodies)} frozen baseline bodies")

    vocab = json.loads(VOCAB.read_text())
    all_terms = {}
    for cat, terms in vocab.get('vocabulary', {}).items():
        for t in terms:
            all_terms[t.lower()] = f'vocab:{cat}'
    for t in vocab.get('tombstones', []):
        all_terms[t['term'].lower()] = 'tombstone'
    for canon in vocab.get('tracked', {}):
        all_terms[canon.lower()] = 'tracked'

    # tracked: alias-expanded patterns from the MERGED map (same source the
    # freeze used -> regression check is apples-to-apples)
    merged = merged_aliases(store)
    tracked_counts = {}
    regress_fail = []
    for canon, alist in sorted(merged.items()):
        pat = make_alias_pattern([canon] + alist)
        hit = sum(1 for vid, (m, n, body) in bodies.items() if matches(pat, body))
        tracked_counts[canon.lower()] = hit
        frozen = store.baseline_venues(canon)
        if hit != frozen:
            regress_fail.append((canon, hit, frozen))
    if regress_fail:
        print("REGRESSION FAIL — tracked counts differ from the freeze:")
        for canon, hit, frozen in regress_fail:
            print(f"  {canon!r}: bodies={hit} freeze={frozen}")
        print("NOTHING WRITTEN (frozen baseline must stay authoritative)")
        sys.exit(3)
    print(f"[d70] tracked regression OK ({len(tracked_counts)} entities match the freeze)")

    # vocabulary + tombstones: canonical word-boundary hits
    voc_counts = {}
    for t, kind in sorted(all_terms.items()):
        if kind == 'tracked':
            continue
        hit = sum(1 for vid, (m, n, body) in bodies.items()
                  if word_boundary_hits(body.lower(), [t]))
        voc_counts[t] = hit

    out = {
        'corpus_size': len(bodies),
        'computed_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'tracked': tracked_counts,
        'vocabulary': voc_counts,
    }
    OUT.write_text(json.dumps(out, indent=2, sort_keys=True) + '\n')
    n_voc = len(voc_counts)
    rare = sum(1 for v in voc_counts.values() if v <= 2)
    print(f"[d70] wrote {OUT} — {n_voc} vocabulary terms; {rare} rare/absent (<=2 venues)")
    print("  top prevalence:", sorted(voc_counts.items(), key=lambda kv: -kv[1])[:8])


if __name__ == '__main__':
    main()
