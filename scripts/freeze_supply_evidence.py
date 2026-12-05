"""scripts/freeze_supply_evidence.py — D53 evidence freeze (one-time).

Stores the RAW 2024-25 Wayback menu captures behind the backtest's
supply-side measurements (including the hugo spritz ZERO result) so the
evidence trail survives CDX's downgrade to a reconstruction utility.

Reuses backtest_run.py's proven fetching path (windowed CDX queries, raw
snapshot fetch, 1.8-2.5s pacing) but persists the capture BODY per venue
instead of only the phrase-scan outcome.

Output: backtest/supply_captures_raw/<metro>__<venue_slug>__<timestamp>.html
        (plus a manifest.csv with url, timestamp, original_url, bytes)

Note (2026-12-02, issue #21). The saved HTML pages were removed from the
submission tree; manifest.csv is kept and the pages remain in Git history at
a6f413b and earlier. Historical collection utility, not a runtime prerequisite.

Usage: ./.venv/bin/python scripts/freeze_supply_evidence.py [--limit N]
"""
import argparse, csv, json, os, pathlib, re, sys, time, urllib.request, urllib.parse, ssl

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'backtest' / 'supply_captures_raw'
AUDIT = ROOT / 'corpus_seed' / 'clean' / 'cdx_content_audit_full.csv'
COV = ROOT / 'corpus_seed' / 'clean' / 'cdx_coverage.csv'
CDX = 'https://web.archive.org/cdx/search/cdx'
CTX = ssl._create_unverified_context()
UA = {'User-Agent': 'Mozilla/5.0 (compatible; bev-trend-monitor/0.1; evidence-freeze)'}

SLUG = re.compile(r'[^a-z0-9]+')


def host_of(url):
    m = re.match(r'https?://([^/]+)', url or '')
    return m.group(1) if m else ''


def cdx_window(host):
    """Bulk CDX inventory for a host in the 2024-25 window — verbatim
    semantics from backtest_run.py (proven in the campaign)."""
    params = urllib.parse.urlencode({
        'url': host + '/*', 'output': 'json', 'fl': 'timestamp,original,statuscode,mimetype',
        'filter': 'statuscode:200', 'collapse': 'urlkey',
        'from': '20240101', 'to': '20251231', 'limit': 300})
    req = urllib.request.Request(f'{CDX}?{params}', headers=UA)
    with urllib.request.urlopen(req, timeout=60, context=CTX) as r:
        d = json.loads(r.read())
    entries = []
    for row in (d[1:] if d else []):
        try:
            entries.append((row[0], row[1]))   # timestamp, original
        except Exception:
            continue
    return entries[:40]   # cap per venue


def fetch_snapshot(ts, orig):
    req = urllib.request.Request(f'https://web.archive.org/web/{ts}id_/{orig}',
                                 headers={**UA, 'Referer': 'https://web.archive.org/'})
    with urllib.request.urlopen(req, timeout=60, context=CTX) as r:
        return r.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0, help='max venues (0=all)')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    # the 30 content-positive backtest venues (from the audit, usable class)
    audit = list(csv.DictReader(open(AUDIT, encoding='utf-8-sig')))
    cov = {f"{r['metro']}__{r['name'].strip().upper()}": r['url']
           for r in csv.DictReader(open(COV, encoding='utf-8-sig'))} if COV.exists() else {}
    venues = [(r['metro'], r['name'], r['host'])
              for r in audit if r['class'] == 'usable' and r['stratum'] in
              ('bar/cocktail-forward', 'restaurant-with-full-bar')]
    if args.limit:
        venues = venues[:args.limit]

    OUT.mkdir(parents=True, exist_ok=True)
    manifest_path = OUT / 'manifest.csv'
    new = not manifest_path.exists()
    mf = open(manifest_path, 'a', newline='')
    w = csv.writer(mf)
    if new:
        w.writerow(['metro', 'venue', 'timestamp', 'original_url', 'captured_at', 'bytes'])

    total = saved = err = 0
    for metro, name, host in venues:
        slug = SLUG.sub('_', name.lower()).strip('_')
        if not host:
            continue
        try:
            entries = cdx_window(host)
        except Exception as e:
            print(f'  {name[:30]:30s} CDX ERR {str(e)[:50]}')
            err += 1
            time.sleep(2); continue
        n = 0
        for ts, orig in entries:
            total += 1
            if args.dry_run:
                continue
            try:
                raw = fetch_snapshot(ts, orig)
                fn = OUT / f'{metro}__{slug}__{ts}.html'
                fn.write_bytes(raw)
                w.writerow([metro, name, ts, orig, time.strftime('%Y-%m-%dT%H:%M:%S'), len(raw)])
                n += 1
                saved += 1
                print(f'  {name[:26]:26s} {ts} {len(raw):>8d} bytes')
            except Exception as e:
                err += 1
                print(f'  {name[:26]:26s} {ts} FETCH ERR {str(e)[:50]}')
            time.sleep(1.8)
        mf.flush()
        print(f'== {metro}/{name[:30]} — {n}/{len(entries)} captured')
        time.sleep(0.7)

    mf.close()
    print(f'\n[freeze] venues={len(venues)} captures={saved} errors={err} '
          f'(total attempts={total}) -> {OUT}')


if __name__ == '__main__':
    main()
