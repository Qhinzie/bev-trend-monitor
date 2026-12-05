"""scripts/synth/run.py — D53 synthetic engine suite runner.

Builds a fresh in-memory store per scenario, populates it with the
synthetic corpus/series declared in schemas.py, drives the REAL pipeline
(FlagEngine.run / media_gate_flags / bluesky_gate_flags — never mocks),
asserts the expected flags, and emits a rule x scenario x pass matrix.

Usage: ./.venv/bin/python scripts/synth/run.py [--json out.json]
Exit: 0 if every scenario passed, 1 otherwise (used as a gate).
"""
import argparse, json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent.parent))
from monitor.store import Store
from monitor.flags import FlagEngine
from monitor import config as cfg
from monitor import events
import schemas

METRO_TOTAL_DEFAULT = 10   # used when metro_sizes absent; realistic sizes preferred


def build_store(scen, week='week3'):
    """Fresh store populated to the scenario's declared truth."""
    fd, path = tempfile.mkstemp(suffix='.db'); import os; os.close(fd)
    store = Store(path)
    events.bind(store)
    # one entity under test
    store.upsert_entity('synth entity', 'product',
                        initial_state=scen.get('entity_state', 'emerging-at-baseline'))
    eid = store.entity_id('synth entity')
    # active venues across metros (for menu_total denominators)
    metros = ['NYC', 'Chicago', 'Houston', 'Seattle', 'LA', 'Denver']
    sizes = scen.get('metro_sizes', {})
    vids = {}
    n = 1
    for m in metros:
        sz = sizes.get(m, METRO_TOTAL_DEFAULT)
        for _ in range(sz):
            vids[(m, n)] = store.upsert_venue(m, f'{m} venue {n}', 'bar/cocktail-forward',
                                              f'https://{m.lower()}.example/{n}', 'html-menu')
            n += 1
    # baseline-origin sightings for the B precondition count
    for i in range(scen.get('baseline_venues', 0)):
        v = vids[('NYC', i + 1)]
        store.add_sighting(v, 'NYC', 'synth entity', 'product', 'menu', '2026-11-01T00:00:00+00:00',
                           week='baseline',
                           detail=f'baseline calibration (venue NYC venue {i+1})')
    # evidence rows: menu incidence + channel corroboration per week
    for wk, metros_ in (scen.get('menu_incidence') or {}).items():
        for m, cnt in metros_.items():
            ch = (scen.get('channels') or {}).get(wk, {})
            store.set_evidence(wk, m, 'synth entity', cnt, sizes.get(m, METRO_TOTAL_DEFAULT),
                               ch.get('bluesky', 0), ch.get('media', 0), '2026-11-18T00:00:00+00:00')
    # media series for gate_series
    if scen.get('media_series'):
        for month, cnt in scen['media_series'].items():
            store.set_media_month('synth entity', month, cnt)
    # bluesky buckets
    if scen.get('bsky_vol7'):
        for tag, cnt in scen['bsky_vol7']:
            store.set_channel_baseline('synth entity', 'bluesky_vol7', cnt, tag=tag)
    if scen.get('bsky_vol30'):
        p30, c30 = scen['bsky_vol30']
        store.set_channel_baseline('synth entity', 'bluesky_vol30_prev', p30, tag=scen['tag'])
        store.set_channel_baseline('synth entity', 'bluesky_vol30', c30, tag=scen['tag'])
    store.db.commit()
    return store, path


def run_scenario(scen):
    store, path = build_store(scen)
    try:
        # evaluate at the scenario's FINAL capture (dict order = chronological
        # timeline); scenarios without menu_incidence default to week3
        mi = scen.get('menu_incidence') or {}
        week = list(mi)[-1] if mi else 'week3'
        # D89 recency anchor: synthetic G scenarios build HISTORICAL series
        # (2023-2025 months) relative to their own timeline, so pass the
        # series' LATEST month as the reference — production captures pass
        # None (= now) via the app/CLI paths.
        from monitor.media_gate import gate_series
        ms = scen.get('media_series') or {}
        as_of = max(ms) if ms else None
        eng = FlagEngine(store, week, media_as_of=as_of)
        flags = [fl for _, fl, *_ in eng.run()]
        flags += [fl for _, fl, *_ in eng.media_gate_flags()]
        flags += [fl for _, fl, *_ in eng.bluesky_gate_flags()]
        flags = sorted(set(flags))
        expected = sorted(set(scen['expected']))
        got_news = _news_regime_observed(store, week)
        ok = (flags == expected) and (got_news == scen['news_regime'])
        return {
            'id': scen['id'], 'name': scen['name'], 'expected': expected,
            'observed': flags, 'news_regime': got_news,
            'news_regime_expected': scen['news_regime'], 'pass': ok,
        }
    finally:
        try: store.close()
        except Exception: pass
        pathlib.Path(path).unlink(missing_ok=True)


def _news_regime_observed(store, week):
    evs = [dict(e) for e in store.events(tag=week)]
    return any('news-regime' in (e.get('message') or '') or
               'news-regime' in (e.get('detail') or '') for e in evs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', help='write matrix artifact to this path')
    args = ap.parse_args()
    rows = [run_scenario(s) for s in schemas.ALL_SCENARIOS]
    n_pass = sum(1 for r in rows if r['pass'])
    n = len(rows)
    print(f'SYNTH ENGINE SUITE — {n_pass}/{n} scenarios pass\n')
    print(f'{"id":5s} {"scenario":38s} {"expected":22s} {"observed":22s} {"B-regime":8s} result')
    print('-' * 108)
    for r in rows:
        exp = ','.join(r['expected']) or 'none'
        obs = ','.join(r['observed']) or 'none'
        nb = 'Y' if r['news_regime'] else '-'
        exb = 'Y' if r['news_regime_expected'] else '-'
        mark = 'PASS' if r['pass'] else '<<< FAIL'
        print(f'{r["id"]:5s} {r["name"][:38]:38s} {exp[:22]:22s} {obs[:22]:22s} '
              f'{exb}/{nb:3s} {mark}')
    if args.json:
        pathlib.Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(args.json).write_text(json.dumps(
            {'generated': '2026-11-18', 'n_scenarios': n, 'n_pass': n_pass,
             'rows': rows}, indent=2))
        print(f'\nmatrix -> {args.json}')
    sys.exit(0 if n_pass == n else 1)


if __name__ == '__main__':
    main()
