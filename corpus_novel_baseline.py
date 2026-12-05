"""corpus_novel_baseline.py — baseline novel-token inventory (radar over the freeze).

Re-scans the sha256-pinned baseline SNAPSHOTS LISTED IN THE MANIFEST (109 frozen
rows; local files, zero network) with the unmatched-token radar and logs
candidates with tag='baseline' — so the forward radar can answer "absent at
baseline, first sighted week N". Re-scanning the same bytes does not mutate
the freeze; it adds a derived inventory row per candidate.

Candidates: price-adjacent capitalized phrases not covered by any alias.
No family assignment — raw recall surface, human-reviewed. Soft beverage-cue
score is ORDERING ONLY (never filters; cue-less drinks like Paloma must
survive). Manifest-driven, deduped per venue.

Usage: ./.venv/bin/python corpus_novel_baseline.py [--clear]
"""
import argparse, csv, os, re, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import monitor.config as cfg
from monitor.store import Store
from monitor.radar import extract_novel_phrases
from monitor.seed import load_aliases_default

SNAP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        'corpus_seed', 'baseline_snapshots')
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        'corpus_seed', 'clean', 'baseline_manifest.csv')
NAME_RE = re.compile(r'^(?P<metro>[A-Za-z]+)--(?P<venue>.+?)--[0-9a-f]{10,}\.html$')

# beverage-type cue words (ordering only — a phrase scores 0.5 if any appears)
BEV_CUES = re.compile(
    r'\b(martini|spritz|sour|fizz|cooler|punch|tonic|negroni|gimlet|julep|smash|'
    r'highball|toddy|caipir|paloma|margarita|mule|sangria|mojito|daiquiri|'
    r'cocktail|mocktail|shrub|sipper|sparkler|splash|pop|soda|lemonade|'
    r'tea|espresso|amaro|aperitivo|bitter|vermouth|rosé|rose|wine|prosecco|'
    r'champagne|beer|ale|stout|lager|ipa|whiskey|whisky|bourbon|rye|scotch|'
    r'vodka|gin|rum|tequila|mezcal|brandy|cognac|amaretto|frangelico|flip|'
    r'fix|champagne|cider|port|sherry|sake|soju|highball)\b', re.I)


def slug(name):
    return re.sub(r'[^A-Za-z0-9]+', '_', name).strip('_').lower()[:60]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--clear', action='store_true')
    args = ap.parse_args()

    cfg.ensure_dirs()
    store = Store(cfg.STORE_PATH)
    if args.clear:
        store.db.execute("DELETE FROM novel_tokens WHERE tag='baseline'")
        store.db.commit()

    aliases = load_aliases_default()
    known = set()
    for canon, alist in aliases.items():
        known.add(canon)
        known.update(alist)
    known.update(e['entity'] for e in store.entities())

    manifest = list(csv.DictReader(open(MANIFEST, encoding='utf-8-sig')))
    files_by_key = {}
    for fn in os.listdir(SNAP_DIR):
        m = NAME_RE.match(fn)
        if m:
            files_by_key.setdefault((m['metro'], slug(m['venue'])), os.path.join(SNAP_DIR, fn))

    n_venues = n_hits = 0
    per_token = {}
    for row in manifest:
        metro = row['metro']
        key = (metro, slug(row['venue']))
        path = files_by_key.get(key)
        if not path:
            continue
        try:
            body = open(path, encoding='utf-8', errors='replace').read()
        except Exception:
            continue
        n_venues += 1
        for phrase, count in extract_novel_phrases(body, known):
            t = per_token.setdefault(phrase, {'venues': 0, 'metros': set(), 'cue': 0})
            t['venues'] += 1
            t['metros'].add(metro)
            t['cue'] = max(t['cue'], 1 if BEV_CUES.search(phrase) else 0)
            store.add_novel_token('baseline', phrase, metro, venue=row['venue'],
                                  phrase=phrase, count=count, note='radar candidate — unreviewed')
            n_hits += 1

    print(f'[baseline radar] manifest-driven: {n_venues}/{len(manifest)} venues scanned → '
          f'{n_hits} rows, {len(per_token)} distinct tokens')
    print('\nReview-ordered candidates (beverage-cued first, then venue spread):')
    ranked = sorted(per_token.items(),
                    key=lambda kv: (kv[1]['cue'], kv[1]['venues'], -len(kv[1]['metros'])),
                    reverse=True)
    for phrase, t in ranked[:30]:
        cue = 'BEV' if t['cue'] else '   '
        print(f"  [{cue}] {phrase[:42]:42s} {t['venues']:2d} venue(s), "
              f"{len(t['metros'])} metro(s)")
    store.close()


if __name__ == '__main__':
    main()
