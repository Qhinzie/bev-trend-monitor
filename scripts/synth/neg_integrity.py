"""NEG integrity suite: re-runs, dead channels, event tags, secrets.

Negative tests for the fixes tracked in docs/TESTING_PLAN.md:

  NEG-E16  (T1) re-running the SAME capture tag must not duplicate evidence
           rows or flag rows. Counts RAW rows, never set() (N1: the synth
           runner's sorted(set(flags)) hides duplicates).
  NEG-E16b (T1, the back-end lead 2026-11-25) two DIFFERENT tags captured the same day
           stay two distinct captures.
  NEG-E16d (T1, the research lead PR #6) re-running an earlier tag keeps its place in
           the capture order (upsert keeps the evidence id).
  NEG-E16c (T1) a store that already holds duplicate evidence rows is
           de-duplicated on open (latest values, earliest id) and gets the index.
  NEG-F5   (T2) a channel that returns nothing (no creds, dead session) is
           reported as a channel gap with an error event under the tag;
           a partial pull is reported too.
  NEG-R6   (T6) report and media-gate events carry a tag, never ''.
  NEG-K1   (T7) no API key / token / password has a non-empty code default.

Runs on throwaway stores only; no network. Run from the repo root:

    python scripts/synth/neg_integrity.py        # or: python -m pytest scripts/synth/neg_integrity.py
"""
import os
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from monitor import config as cfg          # noqa: E402
from monitor import events                 # noqa: E402
from monitor.store import Store            # noqa: E402
from monitor.ingest import Ingester        # noqa: E402
from monitor.flags import FlagEngine       # noqa: E402

TAG = '2026-11-25'


def _store():
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    st = Store(path)
    events.bind(st)
    return st, path


def _drop(st, path):
    try:
        st.close()
    finally:
        pathlib.Path(path).unlink(missing_ok=True)


def _seed(st, metros=('NYC', 'Chicago'), per_metro=4):
    vids = {}
    for m in metros:
        for i in range(per_metro):
            vids[(m, i)] = st.upsert_venue(m, f'{m} venue {i}', 'bar',
                                           f'https://{m.lower()}.example/{i}', 'html-menu')
    st.upsert_entity('yuzu', 'ingredient', aliases=['yuzu'])
    return vids


def _capture(st, vids, tag, bsky=None, mc=None):
    """One capture of `tag`: 3 of 4 venues per metro list yuzu (saturating
    in both metros, so the engine writes one saturating row per metro)."""
    ing = Ingester(st, tag)
    ing.aliases = {'yuzu': ['yuzu']}
    for (m, i), vid in vids.items():
        if i < 3:
            ing.scan_menu(vid, m, f'{m} venue {i}', 'Yuzu Sour  $14')
    ing.write_evidence({}, bsky if bsky is not None else {'yuzu': 3},
                       mc if mc is not None else {'yuzu': 1})
    eng = FlagEngine(st, tag)
    eng.run()
    eng.media_gate_flags()
    eng.bluesky_gate_flags()


def _evidence_rows(st, tag):
    return st.db.execute(
        'SELECT metro, entity, COUNT(*) n FROM evidence WHERE week=? '
        'GROUP BY metro, entity', (tag,)).fetchall()


def _flag_rows(st, tag):
    return st.db.execute(
        'SELECT entity, flag, evidence FROM flags WHERE week=? '
        'ORDER BY entity, flag, evidence', (tag,)).fetchall()


# ---------------------------------------------------------------- T1
def test_neg_e16_same_tag_rerun_is_idempotent():
    st, path = _store()
    try:
        vids = _seed(st)
        _capture(st, vids, TAG)
        ev1 = [tuple(r) for r in _evidence_rows(st, TAG)]
        fl1 = [tuple(r) for r in _flag_rows(st, TAG)]
        assert fl1, 'fixture should produce flags'
        _capture(st, vids, TAG)
        ev2 = [tuple(r) for r in _evidence_rows(st, TAG)]
        fl2 = [tuple(r) for r in _flag_rows(st, TAG)]
        dup_ev = [r for r in ev2 if r[2] != 1]
        assert not dup_ev, f'duplicate evidence rows after re-run: {dup_ev}'
        assert len(fl2) == len(fl1), (
            f'flag rows grew on re-run: {len(fl1)} -> {len(fl2)} ({fl2})')
        assert fl2 == fl1, 'flag rows changed on an identical re-run'
    finally:
        _drop(st, path)


def test_neg_e16b_distinct_tags_same_day_stay_distinct():
    st, path = _store()
    try:
        vids = _seed(st)
        _capture(st, vids, f'{TAG}-am')
        _capture(st, vids, f'{TAG}-pm')
        for tag in (f'{TAG}-am', f'{TAG}-pm'):
            rows = _evidence_rows(st, tag)
            assert len(rows) == 2 and all(r['n'] == 1 for r in rows), (
                f'{tag}: expected one evidence row per metro, got {[tuple(r) for r in rows]}')
            assert _flag_rows(st, tag), f'{tag}: flags missing'
    finally:
        _drop(st, path)


def test_neg_e16d_rerun_of_earlier_tag_keeps_capture_order():
    # the research lead's PR #6 review: INSERT OR REPLACE gave a re-run a new evidence id
    # and moved that tag to the end of the capture order (D86 lags, prior window).
    st, path = _store()
    try:
        vids = _seed(st)
        tags = ['cap-1', 'cap-2', 'cap-3']
        for t in tags:
            _capture(st, vids, t)
        _capture(st, vids, 'cap-1')                      # re-run the earliest tag
        order = [w for w in st.capture_weeks_ordered() if w in tags]
        assert order == tags, f'capture order changed after re-run: {order}'
        assert st.prior_capture_week('cap-2') == 'cap-1', \
            f"prior of cap-2 should stay cap-1, got {st.prior_capture_week('cap-2')!r}"
    finally:
        _drop(st, path)


def test_neg_e16c_existing_duplicates_are_deduplicated_on_open():
    st, path = _store()
    try:
        # simulate a pre-fix store: drop the index if present, write 2 rows
        st.db.execute('DROP INDEX IF EXISTS idx_evidence_capture')
        for n in (1, 2):
            st.db.execute(
                'INSERT INTO evidence (week, metro, entity, menu_incidence, menu_total, '
                'bluesky_count, media_count, observed_at) VALUES (?,?,?,?,?,?,?,?)',
                (TAG, 'NYC', 'yuzu', n, 4, None, None, f'2026-11-25T0{n}:00:00+00:00'))
        st.db.commit()
        st.close()
        st = Store(path)
        rows = st.db.execute('SELECT menu_incidence FROM evidence WHERE week=?',
                             (TAG,)).fetchall()
        assert [r[0] for r in rows] == [2], (
            f'expected the latest row only, got {[r[0] for r in rows]}')
        idx = [r[0] for r in st.db.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='evidence'")]
        assert 'idx_evidence_capture' in idx, f'unique index missing: {idx}'
    finally:
        _drop(st, path)


# ---------------------------------------------------------------- T2
def test_neg_f5_dead_and_partial_channels_are_reported():
    from monitor.ingest import channel_gaps
    tokens = ['yuzu', 'amaro', 'fat-wash']
    gaps = channel_gaps(tokens, bluesky={}, media={'yuzu': 0, 'amaro': 2, 'fat-wash': 1})
    assert gaps == {'bluesky': {'state': 'dead', 'missing': tokens}}, gaps
    gaps = channel_gaps(tokens, bluesky={'yuzu': 1, 'amaro': 0, 'fat-wash': 4},
                        media={'yuzu': 0})
    assert gaps == {'media_cloud': {'state': 'partial', 'missing': ['amaro', 'fat-wash']}}, gaps
    # a measured zero is NOT a gap (D85)
    assert channel_gaps(['yuzu'], bluesky={'yuzu': 0}, media={'yuzu': 0}) == {}
    # no tracked tokens -> nothing to measure -> no gap
    assert channel_gaps([], bluesky={}, media={}) == {}


def test_neg_f5_run_week_logs_channel_gap_under_tag():
    from monitor import ingest
    st, path = _store()
    st.upsert_entity('yuzu', 'ingredient', aliases=['yuzu'])
    st.close()
    from unittest.mock import patch
    saved = (cfg.BSKY_APP_PASSWORD, cfg.MEDIACLOUD_TOKEN, cfg.ensure_dirs)
    try:
        cfg.BSKY_APP_PASSWORD, cfg.MEDIACLOUD_TOKEN = '', ''
        cfg.ensure_dirs = lambda: None
        with patch.object(Ingester,'ingest_menus',return_value={'fixture venue':'fixture hash'}):
            result = ingest.run_week(TAG, store_path=path)
        assert set(result['channel_gaps']) == {'bluesky', 'media_cloud'}, result
        st = Store(path)
        errs = [dict(e) for e in st.events(tag=TAG, level='error')]
        sources = sorted(e['source'] for e in errs if 'channel' in e['message'])
        assert sources == ['bluesky', 'mediacloud'], errs
    finally:
        cfg.BSKY_APP_PASSWORD, cfg.MEDIACLOUD_TOKEN, cfg.ensure_dirs = saved
        _drop(st, path)


# ---------------------------------------------------------------- T6
def test_neg_r6_report_and_media_gate_events_are_tagged():
    from monitor import report, media_gate
    st, path = _store()
    saved = (cfg.LLM_BASE_URL, cfg.LLM_PORT, cfg.MEDIACLOUD_TOKEN)
    try:
        vids = _seed(st)
        _capture(st, vids, TAG)
        cfg.LLM_BASE_URL, cfg.LLM_PORT = 'http://127.0.0.1', 1   # endpoint down
        report.trend_report(st, TAG, 'yuzu')
        report.week_report(st, TAG)
        report.trend_report(st, 'baseline', 'yuzu')              # refused (D59)
        cfg.MEDIACLOUD_TOKEN = ''
        media_gate.pull_token_series(st, 'yuzu')                 # no token
        untagged = [dict(e) for e in st.db.execute(
            "SELECT source, level, message FROM events "
            "WHERE source IN ('report', 'mediacloud') AND (tag IS NULL OR tag='')")]
        assert not untagged, f'events logged with an empty tag: {untagged}'
        report_errs = st.events(tag=TAG, level='error')
        assert any(e['source'] == 'report' for e in report_errs), \
            'LLM-down report error not logged under the capture tag'
    finally:
        cfg.LLM_BASE_URL, cfg.LLM_PORT, cfg.MEDIACLOUD_TOKEN = saved
        _drop(st, path)


# ---------------------------------------------------------------- T7
def test_neg_k1_no_secret_has_a_code_default():
    src = (ROOT / 'monitor' / 'config.py').read_text()
    bad = []
    for name, default in re.findall(r"os\.environ\.get\(\s*'(\w+)'\s*,\s*'([^']*)'\s*\)", src):
        if re.search(r'KEY|TOKEN|PASSWORD|SECRET', name) and default:
            bad.append(name)            # value deliberately not printed
    assert not bad, f'secrets with a non-empty code default: {bad}'


# ---------------------------------------------------------------- NEG-E17
def test_neg_e17_queue_cap_counts_distinct_tokens_not_rows():
    """2026-11-29 real-capture finding: William Vale group filled 25/25 with
    repeated variants and refused 'Asahi'/'Smoked Maple Old Fashioned' as
    queue_full. The cap counted RAW ROWS (one per venue×phrase) — each venue
    in a group inserts its own row of 'House Margarita', so 25 rows (≈5
    distinct drinks) starved everything after. The queue is one row per
    TOKEN per the UI contract; the cap must count distinct lower(token).
    Repro: 30 rows spread over 5 distinct tokens must NOT fill the cap."""
    st, path = _store()
    try:
        phrases = ['House Margarita', 'Frozen Fruity Margarita',
                   'Mini Martini', 'Smoked Maple Old Fashioned', 'Asahi']
        # 6 venues each floating all 5 phrases = 30 rows, 5 distinct tokens
        for v in range(6):
            for p in phrases:
                rc = st.add_novel_token('wv', p, 'NYC', f'venue-{v}',
                                        phrase=f'{p} $14')
                assert rc != 'queue_full', f'row {v}{p}: queue_full before distinct cap'
        # now a NEW distinct token must still be accepted (cap not exhausted)
        rc = st.add_novel_token('wv', 'Palomas', 'NYC', 'venue-x',
                                phrase='Palomas $14')
        assert rc == 'added', f'new distinct token refused: {rc}'
        n_unreviewed = st.db.execute(
            'SELECT COUNT(*) c FROM novel_tokens WHERE reviewed=0').fetchone()['c']
        n_distinct = st.db.execute(
            'SELECT COUNT(DISTINCT lower(token)) c FROM novel_tokens '
            'WHERE reviewed=0').fetchone()['c']
        assert n_unreviewed == 31 and n_distinct == 6, \
            f'rows={n_unreviewed} distinct={n_distinct}'
    finally:
        _drop(st, path)


def test_neg_e18_bluesky_vol7_floor():
    """2026-11-29 real-capture finding: whiskey smash fired emerging:bluesky
    on a 2→4 post baseline (curr >= max(2, 1.5×prev)). The 4-post current
    window is measurement noise. The vol7 axis needs an absolute floor so a
    tiny baseline cannot produce an 'emerging' verdict: baseline 2 → current
    4 must NOT flag (below the floor), while a real doubling at meaningful
    volume still fires."""
    st, path = _store()
    try:
        from monitor.flags import FlagEngine
        # whiskey smash: baseline 2 posts -> current 4 (the repro)
        st.upsert_entity('whiskey smash', 'product', aliases=['whiskey smash'])
        st.set_channel_baseline('whiskey smash', 'bluesky_vol7', 2, tag='w1')
        st.set_channel_baseline('whiskey smash', 'bluesky_vol7', 4, tag='w2')
        eng = FlagEngine(st, 'w2')
        flags = [fl for _, fl, *_ in eng.bluesky_gate_flags()]
        assert 'emerging:bsky' not in flags, f'2->4 posts fired: {flags}'
        # a real doubling at meaningful volume still fires: 8 -> 16
        st.set_channel_baseline('whiskey smash', 'bluesky_vol7', 8, tag='w3')
        st.set_channel_baseline('whiskey smash', 'bluesky_vol7', 16, tag='w4')
        eng2 = FlagEngine(st, 'w4')
        flags2 = [fl for _, fl, *_ in eng2.bluesky_gate_flags()]
        assert 'emerging:bsky' in flags2, f'8->16 did not fire: {flags2}'
    finally:
        _drop(st, path)


def test_neg_e19_single_word_tombstones_match_exactly():
    """2026-11-29 (PR #9 review): the research lead tombstoned herb/spice single words
    (basil, mint, ...). Concern: does that blind the monitor to cocktails
    built on them (Basil Smash, Mint Julep, Maine Root Cola)? NO — D73's
    single-word tombstones match EXACTLY (case-insensitive) and nothing
    else, so a tombstoned herb refuses only the bare word. Multi-word
    tombstones match on word boundaries. This test pins the contract so a
    future change cannot silently widen single-word matching."""
    from unittest.mock import patch
    from monitor import controls
    import monitor.store as store_module
    with tempfile.TemporaryDirectory() as root:
        root = pathlib.Path(root)
        (root / 'scripts').mkdir()
        vocab = root / 'scripts/vocabulary.json'
        vocab.write_text('{"tombstones": []}')
        with patch.object(controls, 'VOCAB', vocab), patch.object(
                store_module, '__file__', str(root / 'monitor/store.py')):
            st, path = _store()
            try:
                from monitor.controls import _tombstone_add
                _tombstone_add('basil', 'menu_descriptor_noise', 'pin test')
                _tombstone_add('mint', 'menu_descriptor_noise', 'pin test')
                # bare words refused (exact, case-insensitive)
                assert st.add_novel_token('t', 'basil', 'NYC', 'v') == 'tombstoned'
                assert st.add_novel_token('t', 'Basil', 'NYC', 'v') == 'tombstoned'
                assert st.add_novel_token('t', 'MINT', 'NYC', 'v') == 'tombstoned'
                # phrases containing the herb STILL FLOAT (discovery intact)
                assert st.add_novel_token('t', 'Basil Smash', 'NYC', 'v') == 'added'
                assert st.add_novel_token('t', 'Mint Julep', 'NYC', 'v') == 'added'
                assert st.add_novel_token('t', 'Maine Root Cola', 'NYC', 'v') == 'added'
            finally:
                _drop(st, path)


def test_neg_e20_a_defer_and_rank_queue_fill():
    """Option A (ratified 2026-11-29): radar floats are STAGED during scan
    (no per-float cap refusal — no 'queue_full' mid-scan), then the queue
    is filled ONCE per capture by a finalize pass that ranks the capture's
    floats by SPREAD (venues DESC, metros DESC, rows DESC — the same order
    the queue displays) and admits up to REVIEW_QUEUE_CAP distinct tokens.

    The diag-1129-c failure: 24 single-venue chrome terms (alsace, dizy,
    chipotle ranch, ...) from the William Vale group filled all 25 slots
    because they floated FIRST, and later-scanned real drinks (House
    Margarita, Asahi, ...) were refused queue_full. Under defer+rank the
    drinks (6 venues) out-rank single-venue chrome by construction, so
    they are admitted and the chrome fills from below.
    """
    st, path = _store()
    try:
        # HERMETIC fixture terms (2026-11-30, after the diag-1129-d/e
        # reference pass): the original fixture used REAL diag terms
        # (alsace, house margarita, asahi, ...) which the reference pass
        # just tombstoned/vocab'd — the guard correctly refused them and
        # the fixture's own terms collided with the shipped reference.
        # Synthetic zz-* names cannot collide with any real reference.
        food = [f'zz-chrome-{i:02d}' for i in range(24)]
        drinks = ['zz-drink-1', 'zz-drink-2', 'zz-drink-3',
                  'zz-drink-4', 'zz-drink-5']
        venues = ['wv-1', 'wv-2', 'wv-3', 'wv-4', 'wv-5', 'wv-6']
        floats = []
        # scan order: chrome terms first (each on ONE venue), drinks last
        # (each on ALL SIX group venues) — exactly the c-run's shape
        for i, t in enumerate(food):
            floats.append((t, 'NYC', venues[i % 6], t, 1))
        for t in drinks:
            for v in venues:
                floats.append((t, 'NYC', v, t, 1))
        res = st.finalize_novel_queue('2026-11-29', floats)
        admitted = res['admitted']
        # all 5 real drinks admitted first (6-venue spread beats 1-venue
        # chrome); ties break token ASC (deterministic across runs)
        for t in drinks:
            assert t in admitted, f'{t} not admitted: {admitted}'
        assert admitted[:5] == sorted(drinks), f'rank order wrong: {admitted}'
        # queue displays the same order as admission (venues DESC, token ASC)
        rows = st.novel_summary()
        assert [r['token'] for r in rows[:5]] == admitted[:5]
        # chrome terms admitted only below the drinks, up to the cap
        assert len(admitted) == 25, f'cap not respected: {len(admitted)}'
        assert all(t not in admitted[:5] for t in food)
        # lowest-spread chrome dropped (the 4 alphabetically-last zz-chrome
        # terms rank below the cap; was 'washington glass' pre-hermetic)
        assert 'zz-chrome-23' in res['ranked_out']
        # 29 distinct floated; 25 admitted, 4 ranked out
        assert len(res['ranked_out']) == 4
        # audit trail: ranked-out recorded, nothing silent
        evs = st.events(tag='2026-11-29')
        assert any('ranked out' in (e['message'] + ' ' + e['detail'])
                   for e in evs), 'no ranked-out audit event'
        # per-venue spread preserved in the queue rows (6 venues per drink)
        q = st.db.execute(
            'SELECT COUNT(DISTINCT venue) v FROM novel_tokens '
            "WHERE reviewed=0 AND lower(token)='zz-drink-1'").fetchone()['v']
        assert q == 6, f'venue spread lost: {q}'
    finally:
        _drop(st, path)


def test_neg_e21_retired_trends_stop_scanning():
    """2026-11-29 (litmus-test ruling): a token retired from the watchlist
    must STOP triggering scans. The aliases loop in scan_menu iterated
    aliases.json UNCONDITIONALLY — no retired_at filter — so a retired
    trend kept producing menu sightings and driving evidence forever
    (the entities loop is active-only, the aliases loop was not). The
    scan set must be aliases.json ∩ active entities. Also pins the
    reverse: an active entity with an alias file entry DOES scan."""
    st, path = _store()
    try:
        vids = {}
        for m in ('NYC', 'Chicago'):
            for i in range(2):
                vids[(m, i)] = st.upsert_venue(
                    m, f'{m} venue {i}', 'bar',
                    f'https://{m.lower()}.example/{i}', 'html-menu')
        # active tracked entity WITH an alias-file entry (litmus: it scans)
        st.upsert_entity('litmus', 'product', aliases=['litmus'])
        eid = st.entity_id('litmus')
        ing = Ingester(st, 'cap-1')
        ing.aliases = {'litmus': ['litmus']}
        ing.scan_menu(vids[('NYC', 0)], 'NYC', 'NYC venue 0',
                      'Litmus Cooler  $12')
        n1 = st.db.execute(
            "SELECT COUNT(*) c FROM sightings WHERE entity='litmus' "
            "AND source='menu'").fetchone()['c']
        assert n1 == 1, f'active litmus sighted {n1} (want 1)'
        # retire it -> the NEXT capture must NOT scan it
        assert st.retire_entity('litmus', vocab_category='cocktail_formats',
                                note='litmus test')
        ing2 = Ingester(st, 'cap-2')
        ing2.aliases = {'litmus': ['litmus']}
        ing2.scan_menu(vids[('NYC', 0)], 'NYC', 'NYC venue 0',
                       'Litmus Cooler  $12')
        n2 = st.db.execute(
            "SELECT COUNT(*) c FROM sightings WHERE entity='litmus' "
            "AND source='menu' AND week='cap-2'").fetchone()['c']
        assert n2 == 0, f'retired litmus STILL scanned ({n2} new sighting)'
        # and a still-active entity is unaffected by the other's retirement
        st.upsert_entity('yuzu', 'ingredient', aliases=['yuzu'])
        ing3 = Ingester(st, 'cap-2')
        ing3.aliases = {'litmus': ['litmus'], 'yuzu': ['yuzu']}
        ing3.scan_menu(vids[('NYC', 1)], 'NYC', 'NYC venue 1',
                       'Yuzu Sour  $14')
        ny = st.db.execute(
            "SELECT COUNT(*) c FROM sightings WHERE entity='yuzu' "
            "AND source='menu' AND week='cap-2'").fetchone()['c']
        assert ny == 1, f'active yuzu not scanned after sibling retired ({ny})'
    finally:
        _drop(st, path)


def main():
    tests = [(n, f) for n, f in sorted(globals().items())
             if n.startswith('test_') and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f'PASS  {name}')
        except Exception as e:     # noqa: BLE001 - report every failure
            failed += 1
            print(f'FAIL  {name}: {type(e).__name__}: {str(e)[:300]}')
    print(f'\n{len(tests) - failed}/{len(tests)} passed')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
