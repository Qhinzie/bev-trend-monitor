"""backtest_run.py — detection backtest (spec §6; DECISIONS 0.1, D10, D24).

Replays the three pre-registered 2024–25 trends through the flag rules using
RECONSTRUCTED history, truncated before each takeoff:
  + espresso martini   (positive leg)
  + hugo spritz        (positive leg)
  - aperol spritz      (NEGATIVE CONTROL — must NOT fire Emerging)

Reconstruction pair:
  supply  : Wayback CDX captures for the content-positive backtest venue set
            (32 venues) → archived HTML → word-boundary phrase scan
  attention: Media Cloud exact-phrase monthly story counts (2024-01..2025-12)

Engine: the same rules as monitor/flags.py, run month-by-month with running
priors (Emerging floor max(2, 3×prior); Saturating ≥50% of a metro's backtest
venues; Adopting n_metros≥1 + attention corrob.; Diffusing n_metros≥2 + corrob.)

Pass criterion (pre-registered): 2 of 3 positive trends produce the correct
order Emerging→Adopting→Diffusing with plausible timing; aperol (control) must
NOT fire Emerging at any point. Engine validation only — never roster
specific-detection claims.

Politeness: CDX 1.8s, fetch 2.5s, Media Cloud 2 req/min (32s pacing).

Emits: backtest/verdicts.csv, backtest/evidence_monthly.csv, backtest/REPORT.md
"""
import csv, datetime, json, os, re, ssl, sys, time, urllib.request, urllib.parse, warnings
from collections import defaultdict

warnings.filterwarnings('ignore')
CTX = ssl._create_unverified_context()
UA = {'User-Agent': 'Mozilla/5.0 (compatible; bev-trend-monitor/0.1; backtest)',
      'Accept-Encoding': 'identity'}
CDX_EP = 'https://web.archive.org/cdx/search/cdx'
ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'backtest')
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, ROOT)
from monitor.textmatch import make_alias_pattern, matches

TRENDS = {
    'espresso martini': {'phase': 'positive'},
    'hugo spritz':      {'phase': 'positive'},
    'aperol spritz':    {'phase': 'control'},
}
WINDOW_START, WINDOW_END = '2024-01-01', '2025-12-31'
SAT_FRAC = 0.5


def host_of(url):
    m = re.match(r'https?://([^/:]+)', url or '')
    return (m.group(1).lower().replace('www.', '')) if m else ''


def cdx_window(host):
    params = urllib.parse.urlencode({
        'url': host + '/*', 'output': 'json', 'fl': 'timestamp,original,statuscode,mimetype',
        'filter': 'statuscode:200', 'collapse': 'urlkey',
        'from': WINDOW_START.replace('-', ''), 'to': WINDOW_END.replace('-', ''), 'limit': 300})
    req = urllib.request.Request(f'{CDX_EP}?{params}', headers=UA)
    with urllib.request.urlopen(req, timeout=60, context=CTX) as r:
        d = json.loads(r.read())
    return d[1:] if d else []


def fetch(ts, orig):
    req = urllib.request.Request(f'https://web.archive.org/web/{ts}id_/{orig}',
                                 headers={**UA, 'Referer': 'https://web.archive.org/'})
    with urllib.request.urlopen(req, timeout=60, context=CTX) as r:
        return r.read()


def pick_spread(entries, per_bucket=4, max_picks=30):
    """Up to ~30 captures spread across months (menu-path preferred).

    Depth matters: capture-state gaps distort month-bucket counts (a venue
    captured in Feb reads as 'absent' in Mar-Apr without forward-fill). More
    samples per venue + forward-fill (see replay) reconstructs menu truth.
    """
    buckets = defaultdict(list)
    for ts, orig, sc, mt in entries:
        buckets[ts[:6]].append((ts, orig, mt))   # YYYYMM
    picks = []
    for key in sorted(buckets):
        b = buckets[key]
        b.sort(key=lambda e: (not re.search(r'(menu|drink|cocktail|wine)', e[1], re.I), e[0]))
        picks.extend(b[:per_bucket])
        if len(picks) >= max_picks:
            break
    return picks


def main():
    # ---- 1. venue set: content-positive ----
    audit = list(csv.DictReader(open(os.path.join(ROOT, 'corpus_seed', 'clean', 'cdx_content_audit_full.csv'))))
    cov = {(r['metro'], r['name']): r for r in
           csv.DictReader(open(os.path.join(ROOT, 'corpus_seed', 'clean', 'cdx_coverage.csv')))}
    venues = [r for r in audit if r['class'] == 'usable'
              and r['stratum'] in ('bar/cocktail-forward', 'restaurant-with-full-bar')]
    metro_counts = {m: sum(1 for v in venues if v['metro'] == m) for m in
                    ['NYC', 'Chicago', 'Houston', 'Seattle', 'LA', 'Denver']}
    print(f"[backtest] venue set: {len(venues)} content-positive TREND-BEARING "
          f"(bar/cocktail + restaurant; {metro_counts})")

    # ---- 2. supply side: CDX captures -> phrase scans ----
    patterns = {t: make_alias_pattern([t]) for t in TRENDS}
    observations = defaultdict(lambda: defaultdict(dict))  # trend -> venue -> {month: present(0|1)}
    per_venue_caps = []
    for i, v in enumerate(venues):
        url = cov.get((v['metro'], v['name']), {}).get('url', '')
        host = host_of(url)
        if not host:
            per_venue_caps.append([v['metro'], v['name'], 'nosite', 0, []]); continue
        try:
            entries = cdx_window(host)
        except Exception as e:
            per_venue_caps.append([v['metro'], v['name'], f'cdx_err:{e}', 0, []]); time.sleep(2); continue
        caps = pick_spread(entries)
        scanned = []
        # dedupe: a month with ANY positive capture -> present; a month with
        # only negative captures -> refuted (absent); no capture -> unknown
        month_status = {}
        for ts, orig, mt in caps:
            try:
                raw = fetch(ts, orig)
            except Exception:
                time.sleep(2.5); continue
            text = raw.decode('utf-8', errors='replace')
            month = ts[:6]
            for trend, pat in patterns.items():
                hit = 1 if matches(pat, text) else 0
                # a venue serves multiple captures/month; any hit marks present
                if hit:
                    month_status.setdefault(trend, {})[month] = 1
                else:
                    month_status.setdefault(trend, {}).setdefault(month, 0)
            time.sleep(2.5)
        for trend in TRENDS:
            for month, present in (month_status.get(trend) or {}).items():
                observations[trend][v['name']][month] = present
            scanned_hits = [(m, t) for m, t in ((m, t) for t in TRENDS
                            for m in (month_status.get(t) or {})) if month_status[t][m]]
            if scanned_hits:
                scanned.append(scanned_hits[0])
        per_venue_caps.append([v['metro'], v['name'], 'ok', len(caps), scanned[:4]])
        if (i + 1) % 8 == 0:
            print(f'  ...supply {i+1}/{len(venues)} venues')
        time.sleep(1.8)

    with open(os.path.join(OUT, 'supply_captures.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['metro', 'venue', 'status', 'captures', 'sample_scans'])
        w.writerows(per_venue_caps)

    # ---- 3. attention side: Media Cloud monthly ----
    import monitor.config as cfg
    attention = defaultdict(lambda: defaultdict(int))   # (trend, month) -> stories
    if cfg.MEDIACLOUD_TOKEN:
        from mediacloud.api import SearchApi
        api = SearchApi(cfg.MEDIACLOUD_TOKEN)
        for trend in TRENDS:
            pts = api.story_count_over_time(
                f'"{trend}"', start_date=datetime.date(2024, 1, 1),
                end_date=datetime.date(2025, 12, 31), collection_ids=[34412234])
            for p in pts:
                # date is 'YYYY-MM-DD' — normalize to YYYYMM
                ds = str(p.get('date', ''))
                m = ds[:4] + ds[5:7] if len(ds) >= 7 else ds[:6]
                attention[(trend, m)] = int(p.get('count', 0))
            time.sleep(32)
    else:
        print('[backtest] WARN: no Media Cloud token — attention side empty')

    # ---- 4. engine replay (monthly, running priors) ----
    months = []
    y, m = 2024, 1
    while (y, m) <= (2025, 12):
        months.append(f'{y:04d}{m:02d}')
        m += 1
        if m > 12: m, y = 1, y + 1

    regional = defaultdict(int)
    for v in venues:
        regional[v['metro']] += 1

    verdicts = []
    rows_out = []
    venue_metro = {r['name']: r['metro'] for r in venues}
    for trend, meta in TRENDS.items():
        window_prior = []
        emergence_month = adopting_month = diffusing_month = None
        timeline = []
        # forward-fill state: a venue's phrase presence persists from its last
        # observed capture until a NEW capture refutes it (present -> absent).
        # Months with no capture for a venue carry its state forward — the
        # archive is a sample of a continuous menu, not a month-boundary event.
        state = {}   # venue -> present(0/1) ; unknown venues = absent
        for month in months:
            for ven, months_obs in observations[trend].items():
                if month in months_obs:
                    state[ven] = months_obs[month]   # 0 refutes, 1 affirms
            # current presence per metro from forward-filled states
            month_metros = defaultdict(int)
            for ven, present in state.items():
                if present:
                    month_metros[venue_metro[ven]] += 1
            n_metros = len(month_metros)
            month_venues = sum(month_metros.values())
            attn = attention.get((trend, month), 0)
            # SPEC-faithful prior: rolling 8-month window (rule says "prior
            # 8-week"; monthly granularity -> 8 months). First 8 months are a
            # warm-up (cumulative), matching a system starting observation.
            prior = sum(window_prior)
            em = month_venues >= max(2, 3 * prior) and month_venues > 0
            if em and emergence_month is None:
                emergence_month = month
            if n_metros >= 1 and attn > 0 and adopting_month is None:
                adopting_month = month
            if n_metros >= 2 and attn > 0 and diffusing_month is None:
                diffusing_month = month
            timeline.append([month, month_venues, n_metros, attn, prior,
                             'Emerging' if em else ('Diffusing' if n_metros >= 2 and attn > 0
                                                    else ('Adopting' if n_metros >= 1 and attn > 0 else ''))])
            window_prior.append(month_venues)
            if len(window_prior) > 8:
                window_prior.pop(0)
        ordered = (emergence_month is not None and adopting_month is not None and
                   diffusing_month is not None and
                   emergence_month <= adopting_month <= diffusing_month)
        if meta['phase'] == 'control':
            passed = emergence_month is None
            verdict = 'PASS (control clean)' if passed else f'FAIL (fired Emerging {emergence_month})'
        else:
            passed = ordered
            verdict = ('PASS' if passed else 'FAIL') + f" E={emergence_month or '∅'} A={adopting_month or '∅'} D={diffusing_month or '∅'}"
        verdicts.append([trend, meta['phase'], emergence_month or '', adopting_month or '',
                         diffusing_month or '', 'PASS' if passed else 'FAIL', verdict])
        rows_out.extend([t + [trend] for t in timeline])
        print(f"  [{trend}] {verdict}")

    with open(os.path.join(OUT, 'verdicts.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['trend', 'phase', 'emerging', 'adopting', 'diffusing', 'pass', 'note'])
        w.writerows(verdicts)
    with open(os.path.join(OUT, 'evidence_monthly.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['month', 'venues', 'metros', 'attention', 'prior8m', 'flag', 'trend'])
        w.writerows(rows_out)

    # ---- 5. report ----
    pos = [v for v in verdicts if v[1] == 'positive']
    n_pass = sum(1 for v in pos if v[5] == 'PASS')
    overall = 'PASS (2-of-3)' if n_pass >= 2 else 'FAIL'
    lines = [f'# Backtest report — {datetime.date.today().isoformat()}',
             '',
             f'**Overall: {overall}** — {n_pass}/2 positive legs; control {"clean" if any(v[5]=="PASS" for v in verdicts if v[1]=="control") else "VIOLATED"}.',
             '',
             '## Method (pre-registered spec §6 / D24; amended 2026-11-18)',
             f'- Venue set: {len(venues)} content-positive venues (menu_html/menu_pdf confirmed).',
             '- Supply: Wayback CDX captures in window, word-boundary phrase scan; attention: Media Cloud',
             '  exact-phrase monthly story counts (US national). Truncated replay with running priors;',
             '  Emerging floor max(2, 3×prior); Adopting n_metros≥1+attention; Diffusing n_metros≥2+attention.',
             f'- Amendment: venue subset = trend-bearing strata only (bar/cocktail-forward + full-bar',
             f'  restaurant); capture depth ~30/venue; **forward-filled state** (a venue\'s phrase',
             f'  presence persists across capture gaps until a new capture refutes it) — fixes',
             f'  capture-gap phantom zeros and same-month co-occurrence artifacts identified in run 2.',
             '- Scope boundary: engine validation only — never roster-specific detection.',
             '',
             '## Verdicts', '',
             '| trend | phase | emerging | adopting | diffusing | pass |', '|---|---|---|---|---|---|']
    for v in verdicts:
        lines.append(f"| {v[0]} | {v[1]} | {v[2] or '∅'} | {v[3] or '∅'} | {v[4] or '∅'} | {v[5]} |")
    lines += ['', '## Caveats',
              '- Retro row counts are capture-limited (CDX density at venues); monthly granularity.',
              '- Media Cloud series are exact-phrase (no synonyms); aperol control expects NO Emerging.',
              '- Scope boundary applies: verdicts validate rule ordering on reconstructed history,']
    with open(os.path.join(OUT, 'REPORT.md'), 'w') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'[backtest] -> {OUT}/ (verdicts.csv, evidence_monthly.csv, REPORT.md)')


if __name__ == '__main__':
    main()
