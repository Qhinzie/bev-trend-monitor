"""monitor/seed.py — build store from the pinned corpus artifacts (baseline init).

Loads roster_<metro>.csv + entities (aliases from data/aliases.json) into the
store and writes baseline evidence: the incidence table's row 1 (spec §6).
Run once at baseline freeze:
    python -m monitor.seed
"""
import csv, json, pathlib, datetime
import monitor.config as cfg
from monitor.store import Store

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLEAN = ROOT / 'corpus_seed' / 'clean'

SEED_TOKENS = ['espresso martini', 'amaro', 'fat-wash', 'spritz', 'old fashioned',
               'negroni', 'mezcal', 'tonic', 'highball', 'manhattan', 'vodka', 'margarita',
               'martini']
# NOTE: 'wine', 'beer', 'cocktail' are GENERIC categories — per spec §5 generic
# items are suppressed from tracking (they would saturate every metro by design);
# they may serve as normalization denominators, never tracked entities.


def load_aliases_default():
    # from token-sanity substrate: alias variants per canonical token (incl.
    # high-prevalence tokens so the radar fires on the food-forward roster)
    return {
        'espresso martini': ['espresso martini', 'espresso-martini'],
        'amaro': ['amaro', 'amari'],
        'old fashioned': ['old fashioned', 'old-fashioned'],
        'negroni': ['negroni', 'negronis'],
        'spritz': ['spritz', 'spritzes', 'aperol spritz'],
        'mezcal': ['mezcal', 'mescal'],
        'vodka': ['vodka', 'vodkas'],
        'martini': ['martini', 'martinis', 'dirty martini'],
        'margarita': ['margarita', 'margaritas'],
        'manhattan': ['manhattan', 'manhattans'],
        'tonic': ['tonic', 'tonics', 'gin and tonic'],
        'highball': ['highball', 'highballs'],
    }


def seed_store(path=None):
    cfg.ensure_dirs()
    store = Store(path or cfg.STORE_PATH)
    # venues — D65-aware: the freeze roster is the authoritative 74-venue
    # baseline set (D65, 2026-11-19: roster 111 -> 74 after the coverage
    # audit + genuine-zero removal). Fall back to the legacy per-metro
    # roster_<metro>.csv files ONLY if the freeze artifact is absent
    # (that legacy path reproduces the pre-D65 universe — 109 — and is
    # kept for historical reconstruction, never as the default).
    freeze = CLEAN / 'roster_freeze_d65.csv'
    total = 0
    if freeze.exists():
        for r in csv.DictReader(open(freeze)):
            store.upsert_venue(r['metro'], r['name'], r['stratum'], r['menu_url'],
                               r['menu_class'])
            total += 1
    else:
        for metro in ['NYC', 'Chicago', 'Houston', 'Seattle', 'LA', 'Denver']:
            rf = CLEAN / f'roster_{metro.lower().replace(" ", "_")}.csv'
            if not rf.exists():
                continue
            for r in csv.DictReader(open(rf)):
                if r['menu_class'] in ('html-menu', 'pdf-menu'):
                    store.upsert_venue(metro, r['name'], r['stratum'], r['menu_url'],
                                       r['menu_class'])
                    total += 1
    # entities + aliases
    aliases = cfg.load_aliases()
    if not aliases:
        # seed default alias set from the Stage-1 sanity substrate
        aliases = load_aliases_default()
        cfg.save_aliases(aliases)
    for ent in SEED_TOKENS:
        store.upsert_entity(ent, 'product', aliases=aliases.get(ent, []))
    # baseline evidence: incidence from token sanity hits (venus share per metro)
    ts = CLEAN / 'token_sanity.tsv'
    if ts.exists():
        hits = {}
        for r in csv.DictReader(open(ts), delimiter='\t'):
            if r['hit'] == 'Y':
                hits.setdefault(r['token'], set()).add(r['venue'])
        venues_by_metro = {}
        for v in store.venues():
            venues_by_metro.setdefault(v['metro'], []).append(v)
        for token, vset in hits.items():
            for metro, vlist in venues_by_metro.items():
                n = sum(1 for v in vlist if v['name'] in vset)
                if n:
                    store.set_evidence('baseline', metro, token, n, len(vlist), 0, 0,
                                       datetime.datetime.now(datetime.timezone.utc).isoformat())
    store.freeze('baseline')
    store.close()
    print(f'seeded store: {total} venues, {len(SEED_TOKENS)} seed entities, baseline evidence written')


if __name__ == '__main__':
    # D75 (2026-11-21): seed guard — this module runs seed_store() on ANY
    # invocation (no argparse), so `python -m monitor.seed --help` re-runs
    # the whole seed and silently re-inserts the ENTIRE pre-D65 roster as
    # active (109 venues, found live 2026-11-21). Seeding is a baseline-freeze
    # operation only: require an explicit --seed flag, print usage otherwise.
    import argparse as _ap
    _p = _ap.ArgumentParser(
        prog='python -m monitor.seed',
        description='Baseline-freeze init: load the pinned corpus artifacts '
                    'into a store. DANGER: re-running upserts the full roster '
                    'CSV set as active — only run at baseline freeze.')
    _p.add_argument('--seed', action='store_true',
                    help='REQUIRED: actually run the seed')
    _a = _p.parse_args()
    if not _a.seed:
        _p.print_help()
        raise SystemExit('refusing: seed requires --seed (re-runs silently '
                         're-insert the full pre-D65 roster — D75)')
    seed_store()
