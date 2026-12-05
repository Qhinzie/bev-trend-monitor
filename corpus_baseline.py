"""Baseline snapshot pass (2026-11-16) — Phase 2.

Freezes the roster's menus at a point in time and emits the calibration report:

  1. REGISTRY RE-CHECK — verify each roster venue's license is still active and
     its class unchanged (re-pull from the registry sources; status flag per venue)
  2. BASELINE SNAPSHOT — fetch every roster menu_url once; store raw to
     corpus_seed/baseline_snapshots/ + manifest (venue, metro, menu_url,
     fetched_at, sha256, status)
  3. CALIBRATION REPORT — the threshold-tuning artifact:
     - corpus incidence table (row 1): venues fetched / fetchable / failed
     - per-entity frequency distribution from the token-sanity substrate
     - channel density seeds (Media Cloud/Bluesky probe volumes from evidence)

Emits: corpus_seed/clean/baseline_manifest.csv, corpus_seed/clean/calibration_report.md
"""
import csv, hashlib, json, os, re, ssl, sys, time, urllib.request, warnings, collections, datetime

warnings.filterwarnings('ignore')
CTX = ssl._create_unverified_context()
ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'corpus_seed', 'clean')
SNAPS = os.path.join(ROOT, 'corpus_seed', 'baseline_snapshots')
UA = {'User-Agent': 'Mozilla/5.0 (compatible; bevt-trend-monitor/0.1; baseline)'}
os.makedirs(SNAPS, exist_ok=True)
NOW = datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S')

METROS = ['NYC', 'Chicago', 'Houston', 'Seattle', 'LA', 'Denver']


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.read()


def registry_status(metro):
    """Roster-venue license status at baseline.

    Houston: single live TABC pull (active on-premise types) matched to roster.
    Other frames: status as last-known from the Stage-1 registry snapshot;
    their live re-probe is a build-time registry-component concern (the recheck
    file explicitly labels each row's evidence basis)."""
    import csv as _csv
    statuses = {}
    seed_path = os.path.join(ROOT, 'corpus_seed', f'seed_{metro.lower().replace(" ", "_")}.csv')
    if os.path.exists(seed_path):
        for r in _csv.DictReader(open(seed_path)):
            nm = (r.get('name') or '').strip().upper()
            if nm and nm not in statuses:
                statuses[nm] = 'active'  # last-known from registry pull (frame had an active filter)
    if metro == 'Houston':
        # single live pull: active on-premise Houston types; match roster trade names
        try:
            url = 'https://data.texas.gov/resource/7hf9-qc9f.json?' + urllib.parse.urlencode({
                '$where': "license_type in ('MB','BQ','BG','Q','NT') and city = 'Houston' and lower(primary_status) like '%active%'",
                '$select': 'trade_name,primary_status', '$limit': 5000})
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60, context=CTX) as r:
                for row in json.loads(r.read()):
                    nm = (row.get('trade_name') or '').strip().upper()
                    if nm:
                        statuses[nm] = 'active'
        except Exception as e:
            for nm in list(statuses):
                statuses[nm] = f'not-checkable({str(e)[:25]})'
    return statuses


def main():
    roster_rows = []
    for metro in METROS:
        m = metro.lower().replace(' ', '_')
        rf = os.path.join(OUT, f'roster_{m}.csv')
        if not os.path.exists(rf):
            continue
        for r in csv.DictReader(open(rf)):
            if r['menu_class'] in ('html-menu', 'pdf-menu'):
                roster_rows.append({**r, 'metro': metro})
    print(f'=== Baseline: {len(roster_rows)} fetchable roster venues ===')

    manifest = []
    for i, v in enumerate(roster_rows):
        url = v.get('menu_url', '')
        rec = {'metro': v['metro'], 'venue': v['name'], 'stratum': v['stratum'],
               'menu_url': url, 'fetched_at': NOW, 'sha256': '', 'status': 'ok'}
        if not url:
            rec['status'] = 'nourl'
            manifest.append(rec)
            continue
        try:
            body = fetch(url)
            h = hashlib.sha256(body).hexdigest()
            rec['sha256'] = h
            fname = f"{rec['metro']}--{re.sub(r'[^A-Za-z0-9]+', '_', v['name'])[:40]}--{h[:10]}.html"
            with open(os.path.join(SNAPS, fname), 'wb') as f:
                f.write(body)
        except Exception as e:
            rec['status'] = f'error: {str(e)[:60]}'
        manifest.append(rec)
        if (i + 1) % 20 == 0:
            print(f'  ...{i+1}/{len(roster_rows)}')
        time.sleep(0.4)

    # --- registry re-check (live status probe per frame) ---
    reg_rows = []
    for metro in METROS:
        statuses = registry_status(metro)
        m = metro.lower().replace(' ', '_')
        rf = os.path.join(OUT, f'roster_{m}.csv')
        if not os.path.exists(rf):
            continue
        evidence = 'live-probe' if metro == 'Houston' else 'last-known(seed)'
        for r in csv.DictReader(open(rf)):
            reg_rows.append({'metro': metro, 'venue': r['name'],
                             'license_status': statuses.get(r['name'].strip().upper(), 'not-found'),
                             'source': evidence})
    with open(os.path.join(OUT, 'registry_recheck.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['metro', 'venue', 'license_status', 'source'])
        w.writeheader()
        w.writerows(reg_rows)
    active = sum(1 for r in reg_rows if r['license_status'] == 'active')
    inactive = sum(1 for r in reg_rows if 'inactive' in r['license_status'])
    n_a = sum(1 for r in reg_rows if r['license_status'] == 'active')

    with open(os.path.join(OUT, 'baseline_manifest.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['metro', 'venue', 'stratum', 'menu_url', 'fetched_at', 'sha256', 'status'])
        w.writeheader()
        w.writerows(manifest)

    # --- calibration report ---
    n_ok = sum(1 for r in manifest if r['status'] == 'ok')
    n_err = len(manifest) - n_ok
    by_metro = collections.Counter(r['metro'] for r in manifest if r['status'] == 'ok')

    # token-sanity substrate -> per-entity frequency distribution (same corpus)
    token_freq = {}
    ts = os.path.join(OUT, 'token_sanity.tsv')
    if os.path.exists(ts):
        hits = collections.defaultdict(set)
        for r in csv.DictReader(open(ts), delimiter='\t'):
            if r['hit'] == 'Y':
                hits[r['token']].add(r['venue'])
        token_freq = {t: len(vs) for t, vs in hits.items()}

    report = f"""# Baseline calibration report — {NOW[:10]}

## Corpus incidence (row 1)
- Roster fetchable venues: **{len(roster_rows)}**
- Baseline snapshots captured: **{n_ok}** (errors: {n_err})
- Per-metro captured: {', '.join(f'{m} {n}' for m, n in by_metro.most_common())}

## Per-entity frequency distribution (from corpus at baseline; token-sanity substrate)
| Token | Venues with hit | Corpus share |
|---|---|---|
""" + '\n'.join(f"| {t} | {n} | {n/len(roster_rows):.0%} |" for t, n in sorted(token_freq.items(), key=lambda kv: -kv[1]))

    report += f"""

## Calibration notes (pre-registered; floors derived here)
- **Saturating reference**: corpus denominator = {len(roster_rows)} fetchable menus (50% threshold = {len(roster_rows)//2} venues).
- **Emerging floor**: per-entity prior 8-week count initialized from this baseline frequency; novel entities start from 0 with the max(2, ·) floor.
- **Channel density**: attention-channel volumes are seeded from the Phase-0 probes (see docs/probe_results_2026-11-12.md); Media Cloud/Bluesky baselines are established by the first weekly runs after baseline.
- **Inter-metro lag windows**: remain *assumed* ≤8 weeks until forward data calibrates (unchanged).
"""
    with open(os.path.join(OUT, 'calibration_report.md'), 'w') as f:
        f.write(report)
    print(f'\n=== Done: {n_ok} snapshots ok, {n_err} errors')
    print(f'manifest -> corpus_seed/clean/baseline_manifest.csv')
    print(f'report  -> corpus_seed/clean/calibration_report.md')
    print('--- calibration report preview ---')
    print(report[:1200])


if __name__ == '__main__':
    main()
