"""scripts/review_worksheet.py — baseline candidate review worksheet.

Generates a guided review artifact: all UNREVIEWED baseline novel candidates,
beverage-cued first, with venue×metro spread and any fetched channel context
(Bluesky/Media Cloud from the novel-context pass). Purpose: one guided pass —
promote the real drinks present at baseline, reject the menu chrome/food
nouns. NO auto-promotion; judgments are human (scripts/promote_novel.py).

Usage:
  ./.venv/bin/python scripts/review_worksheet.py            # print top candidates
  ./.venv/bin/python scripts/review_worksheet.py --csv out  # also write CSV
"""
import argparse, csv, json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import monitor.config as cfg
from monitor.store import Store
from monitor.novel_context import BEV_CUES

OUT = pathlib.Path(__file__).resolve().parent.parent / 'corpus_seed' / 'clean'


def load_context(store, week=None):
    """Context rows per token, scoped to ONE capture (week tag). ASTRAPASS
    A (2026-11-25): the old no-week read merged ALL weeks with first-wins
    = OLDEST capture's counts for a token — stale-by-oldest in a labeling
    artifact. Pass the tag under review; the reviewing script passes its
    --tag. ASTRAPASS B: when THIS capture is unmeasured for a token, the
    cell carries the dated last-known value ('— (last known: <tag>: N)')
    instead of a bare '—' — retain the last observation, clearly dated,
    excluded from fresh-change claims (report E4 principle)."""
    ctx = {}
    rows = store.novel_context(week=week)
    # last-known per token+channel across ALL weeks (latest id wins)
    last_known = {}
    for r in store.novel_context():
        key = r['token'].strip().lower()
        cur = last_known.get(key, {})
        if r['channel'] not in cur or r['id'] > cur[r['channel']]['id']:
            cur[r['channel']] = {'id': r['id'], 'week': r['week'], 'count': r['count']}
            last_known[key] = cur
    for r in rows:
        d = {}
        try:
            d = json.loads(r['detail']) if r['detail'] else {}
        except Exception:
            pass
        e = ctx.setdefault(r['token'], {})
        if r['channel'] == 'bluesky':
            e['bluesky'] = r['count']
            e['bs_top'] = d.get('top', [])[:1]
        else:
            e['media'] = r['count']
            e['mc_top'] = [s.get('title', '')[:70] for s in d.get('stories', [])[:1]]
    # ASTRAPASS B: fill unmeasured channels with the dated last-known value
    # — iterate the accumulated tokens (the loop above is done; `r` is gone)
    for tok, ent in ctx.items():
        lk = last_known.get(tok.strip().lower(), {})
        for ch, lk_ch, label in (('bluesky', 'bluesky', 'bs_top'),
                                 ('media', 'media_cloud', 'mc_top')):
            if ent.get(ch) is None and lk_ch in lk \
                    and lk[lk_ch]['week'] not in (None, '', week):
                ent[ch] = f'— (last known: {lk[lk_ch]["week"]}: {lk[lk_ch]["count"]})'
                ent[label] = []
    return ctx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tag', default='baseline', help='candidate week tag (default baseline)')
    ap.add_argument('--limit', type=int, default=60)
    ap.add_argument('--csv', default='', help='path to write CSV (default none)')
    args = ap.parse_args()

    cfg.ensure_dirs()
    store = Store(cfg.STORE_PATH)
    # ASTRAPASS A: scope context to the tag under review — never merge all
    # weeks (oldest-wins was stale-by-oldest for a labeling artifact).
    ctx = load_context(store, week=args.tag)

    rows = store.db.execute(
        'SELECT token, COUNT(DISTINCT venue) AS venues, COUNT(DISTINCT metro) AS metros, '
        'COUNT(*) AS n FROM novel_tokens WHERE tag=? AND reviewed=0 '
        'GROUP BY token', (args.tag,)).fetchall()
    cued = [dict(r) for r in rows if BEV_CUES.search(r['token'])]
    rest = [dict(r) for r in rows if not BEV_CUES.search(r['token'])]
    key = lambda r: (r['venues'] * r['metros'], r['venues'], r['token'])
    all_c = sorted(cued, key=key, reverse=True) + sorted(rest, key=key, reverse=True)
    all_c = all_c[:args.limit]

    print(f'=== BASELINE CANDIDATE REVIEW ({args.tag}) — {len(all_c)} shown '
          f'({len(cued)} beverage-cued of {len(all_c)} first) ===')
    print(f'{"#":>3} {"BEV":>3} {"VEN":>3} {"MET":>3} {"token":<36} BSY  MC   context-hint')
    out = []
    for i, r in enumerate(all_c, 1):
        c = ctx.get(r['token'], {})
        bsy = c.get('bluesky', '—')
        mc = c.get('media', '—')
        hint = (c.get('bs_top') or c.get('mc_top') or [''])[0]
        cue = 'Y' if BEV_CUES.search(r['token']) else '.'
        print(f'{i:>3} {cue:>3} {r["venues"]:>3} {r["metros"]:>3} '
              f'{r["token"][:36]:<36} {str(bsy):>4} {str(mc):>4}  {hint[:44]}')
        out.append({'rank': i, 'bev_cue': cue, 'venues': r['venues'], 'metros': r['metros'],
                    'token': r['token'], 'bluesky': bsy, 'media': mc, 'context': hint})
    if args.csv:
        p = pathlib.Path(args.csv)
        with open(p, 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
            w.writeheader()
            w.writerows(out)
        print(f'\n-> {p}')

    n_meta = store.db.execute(
        'SELECT COUNT(DISTINCT token) FROM novel_tokens WHERE tag=? AND reviewed=0',
        (args.tag,)).fetchone()[0]
    print(f'\n{n_meta} baseline candidates total unreviewed; promote via '
          f'scripts/promote_novel.py --initial-state established --baseline-freq <share>')
    store.close()


if __name__ == '__main__':
    main()
