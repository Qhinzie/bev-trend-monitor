"""scripts/synth/schemas.py — pre-registered scenario library (D53).

Engine surfaces are driven with synthetic-but-determined corpora and series so
every cell of the definition matrix is asserted against the REAL pipeline
(monitor.flags / monitor.media_gate / store) — never a mock. Ground truth is
known by construction: each scenario injects an exact pattern and declares the
expected flags (or the expected absence).

Pre-registered 2026-11-18 (D53) — written before any run, matching the
project rule: "thresholds are pre-registered rules; only parameters calibrate."

Field conventions
  baseline_venues : count of baseline-origin menu sightings for the entity
                    (drives the B precondition; <5 = gate open)
  entity_state    : initial_state for the entity (established/dormant/novel)
  menu_incidence  : {week: {metro: count}}
  channels        : {week: {'media': n, 'bluesky': n}} — corroboration only
  media_series    : {YYYYMM: count} — 3-4 year span for gate_series (G group)
  bsky_vol7       : list of (tag, count) channel_baselines rows (ordered)
  bsky_vol30      : (prev_30, curr_30) tuple, or None for no vol30 rows
  metro_sizes     : {metro: total_active_venues} (defaults per metro = 10)
  expected        : list of flag strings to assert, possibly empty
  news_regime     : True if the scenario expects a B-gated 'news-regime'
                    event (saturated entity) instead of a flag
"""

# ---------------------------------------------------------------------------
# A. MENU-SIDE FLAGS (FlagEngine.run)
# ---------------------------------------------------------------------------
# Realistic active-venue counts per metro (matches the live roster) so
# saturating-fraction arithmetic matches production semantics.
REAL_METROS = {'NYC': 18, 'Chicago': 18, 'Houston': 18,
               'Seattle': 15, 'LA': 20, 'Denver': 22}

MENU_SCENARIOS = [
    dict(id='M1', name='de-novo emergence (zero prior)',
         baseline_venues=0, entity_state='emerging-at-baseline',
         menu_incidence={'baseline': {'NYC': 0}, 'week1': {'NYC': 0},
                         'week2': {'NYC': 0}, 'week3': {'NYC': 6}},
         metro_sizes=REAL_METROS, channels={},
         expected=['emerging'], news_regime=False,
         note='S1 de-novo fix: fires from zero prior (floor max(2,0)=2; 6>=2); '
              '6/18=33% < 50% so NO saturating co-fire'),
    dict(id='M2', name='emergence from quiet baseline',
         baseline_venues=1, entity_state='emerging-at-baseline',
         menu_incidence={'baseline': {'NYC': 1}, 'week1': {'NYC': 1},
                         'week2': {'NYC': 0}, 'week3': {'NYC': 7}},
         metro_sizes=REAL_METROS, channels={},
         expected=['emerging'], news_regime=False,
         note='prior=2 -> floor max(2,6)=6; 7 >= 6 fires; 7/18=39% < 50% so '
              'NO saturating co-fire'),
    dict(id='M2b', name='sustained volume self-tightens the 3x floor',
         baseline_venues=1, entity_state='emerging-at-baseline',
         menu_incidence={'baseline': {'NYC': 1}, 'week1': {'NYC': 1},
                         'week2': {'NYC': 4}, 'week3': {'NYC': 8}},
         metro_sizes=REAL_METROS, channels={},
         expected=[], news_regime=False,
         note='prior = 1+1+4 = 6 -> floor 18; count 8 < 18 -> no emerging; '
              '8/18=44% < 50% -> no saturating. The 3x-prior floor '
              'self-tightens on sustained volume (D30 self-defeating-floor '
              'shape, documented)'),
    dict(id='M3', name='suppression below floor',
         baseline_venues=1, entity_state='emerging-at-baseline',
         menu_incidence={'baseline': {'NYC': 1}, 'week1': {'NYC': 1},
                         'week2': {'NYC': 1}, 'week3': {'NYC': 5}},
         metro_sizes=REAL_METROS, channels={},
         expected=[], news_regime=False,
         note='prior=3 -> floor 9; 5 < 9 -> no fire'),
    dict(id='M4', name='B precondition gates menu-Emerging (saturated entity)',
         baseline_venues=9, entity_state='established',
         menu_incidence={'week3': {'NYC': 6}},
         metro_sizes=REAL_METROS, channels={},
         expected=[], news_regime=True,
         note='D53/D55 fix (was a divergence): menu-Emerging spike on an '
              'established entity (baseline_venues 9 >= 5, prior 0 -> floor 2, '
              'count 6) is now B-gated -> no flag, news-regime event. '
              'Spec D44/D46: ALL Emerging paths are B-subject.'),
    dict(id='M5', name='adopting with media corroboration',
         baseline_venues=1, entity_state='emerging-at-baseline',
         menu_incidence={'baseline': {'NYC': 1}, 'week1': {'NYC': 1},
                         'week2': {'NYC': 1}, 'week3': {'NYC': 3}},
         metro_sizes=REAL_METROS,
         channels={'week3': {'media': 4, 'bluesky': 0}},
         expected=['adopting'], news_regime=False),
    dict(id='M6', name='adopting with bluesky corroboration',
         baseline_venues=1, entity_state='emerging-at-baseline',
         menu_incidence={'baseline': {'NYC': 1}, 'week1': {'NYC': 1},
                         'week2': {'NYC': 1}, 'week3': {'NYC': 3}},
         metro_sizes=REAL_METROS,
         channels={'week3': {'media': 0, 'bluesky': 5}},
         expected=['adopting'], news_regime=False),
    dict(id='M7', name='one metro no channel -> no flag',
         baseline_venues=1, entity_state='emerging-at-baseline',
         menu_incidence={'baseline': {'NYC': 1}, 'week1': {'NYC': 1},
                         'week2': {'NYC': 1}, 'week3': {'NYC': 2}},
         metro_sizes=REAL_METROS,
         channels={'week3': {'media': 0, 'bluesky': 0}},
         expected=[], news_regime=False,
         note='no corroboration and below 3x floor'),
    dict(id='M8', name='diffusing: temporal arrival lag 1 (2 metros staggered)',
         baseline_venues=1, entity_state='emerging-at-baseline',
         menu_incidence={'week1': {'NYC': 2},
                         'week2': {'NYC': 2, 'Chicago': 2},
                         'week3': {'NYC': 2, 'Chicago': 2}},
         metro_sizes=REAL_METROS,
         channels={'week2': {'media': 3, 'bluesky': 0}},
         expected=['diffusing'], news_regime=False,
         note='NYC first-sustained week1, Chicago week2 (N=2 floors); lag=1 '
              'within 8-window; media corroboration inside the window span'),
    dict(id='M9', name='diffusing 2 metros no channel in window',
         baseline_venues=1, entity_state='emerging-at-baseline',
         menu_incidence={'week1': {'NYC': 2},
                         'week2': {'NYC': 2, 'Chicago': 2},
                         'week3': {'NYC': 2, 'Chicago': 2}},
         metro_sizes=REAL_METROS,
         channels={'week2': {'media': 0, 'bluesky': 0}},
         expected=[], news_regime=False,
         note='lag 1 but no corroboration within the window span -> no flag'),
    dict(id='M12', name='lag=0 simultaneous debut -> nationwide-debut class, NOT diffusing',
         baseline_venues=1, entity_state='emerging-at-baseline',
         menu_incidence={'week1': {'NYC': 2, 'Chicago': 2},
                         'week2': {'NYC': 2, 'Chicago': 2}},
         metro_sizes=REAL_METROS,
         channels={'week1': {'media': 3, 'bluesky': 0}},
         expected=[], news_regime=False,
         note='both metros first-sustained week1 -> lag 0 = press/national '
              'launch class; D86: never "diffusing"'),
    dict(id='M13', name='pending confirm: one metro first appears at latest capture',
         baseline_venues=1, entity_state='emerging-at-baseline',
         menu_incidence={'week1': {'NYC': 2},
                         'week2': {'NYC': 2},
                         'week3': {'NYC': 2, 'Chicago': 2}},
         metro_sizes=REAL_METROS,
         channels={'week3': {'media': 3, 'bluesky': 0}},
         expected=[], news_regime=False,
         note='Chicago appears ONLY at week3 (the latest capture) -> its '
              'persistence floor second observation (week4) does not exist '
              'yet -> pending confirm, no false final (D86)'),
    dict(id='M15', name='lag 9 exceeds 8-week window -> too slow, no diffusing',
         baseline_venues=1, entity_state='emerging-at-baseline',
         menu_incidence={'week1': {'NYC': 2},
                         'week2': {'NYC': 2},
                         'week3': {'NYC': 2},
                         'week4': {'NYC': 2},
                         'week5': {'NYC': 2},
                         'week6': {'NYC': 2},
                         'week7': {'NYC': 2},
                         'week8': {'NYC': 2},
                         'week9': {'NYC': 2},
                         'week10': {'NYC': 2, 'Chicago': 2},
                         'week11': {'NYC': 2, 'Chicago': 2}},
         metro_sizes=REAL_METROS,
         channels={'week10': {'media': 3, 'bluesky': 0}},
         expected=[], news_regime=False,
         note='NYC first-sustained week1; Chicago first-sustained week10 -> '
              'lag 9 > 8-window -> too slow, no flag'),
    dict(id='M10', name='saturating at 50% boundary',
         baseline_venues=5, entity_state='established',
         menu_incidence={'baseline': {'NYC': 5}, 'week1': {'NYC': 5},
                         'week2': {'NYC': 5}, 'week3': {'NYC': 9}},
         metro_sizes={'NYC': 18},
         expected=['saturating'], news_regime=False,
         note='9/18 = 50% exactly -> fires'),
    dict(id='M11', name='saturating at 44% (under)',
         baseline_venues=4, entity_state='established',
         menu_incidence={'baseline': {'NYC': 4}, 'week1': {'NYC': 4},
                         'week2': {'NYC': 4}, 'week3': {'NYC': 8}},
         metro_sizes={'NYC': 18}, channels={},
         expected=[], news_regime=False,
         note='8/18=44% -> no saturating; prior=12 -> floor 36 -> no emerging'),
    dict(id='M12', name='dormant entity re-emergence',
         baseline_venues=2, entity_state='dormant',
         menu_incidence={'baseline': {'NYC': 0}, 'week1': {'NYC': 0},
                         'week2': {'NYC': 0}, 'week3': {'NYC': 3}},
         metro_sizes=REAL_METROS, channels={},
         expected=['emerging'], news_regime=False),
    dict(id='M13', name='novel entity adopting with channel',
         baseline_venues=1, entity_state='novel',
         menu_incidence={'week1': {'NYC': 1}, 'week2': {'NYC': 1},
                         'week3': {'NYC': 3}},
         metro_sizes=REAL_METROS,
         channels={'week3': {'media': 2, 'bluesky': 0}},
         expected=['adopting'], news_regime=False),
    dict(id='M4b', name='B precondition gates menu-Adopting (saturated entity)',
         baseline_venues=9, entity_state='established',
         menu_incidence={'week3': {'NYC': 3}},
         metro_sizes=REAL_METROS,
         channels={'week3': {'media': 5, 'bluesky': 0}},
         expected=[], news_regime=True,
         note='D56 fix (was a documented observation): 9 baseline venues + 3 '
              'menus + media corroboration would previously fire adopting; '
              'now B-gated -> no flag, news-regime event (already adopted). '
              'Spec D44/D46 saturation principle applied to Adopting.'),
]

# ---------------------------------------------------------------------------
# B. MEDIA GATE (gate_series + B precondition, monitor/media_gate.py)
# ---------------------------------------------------------------------------
def _flat(base, lo=2023, hi=2025):
    """Flat monthly series: {YYYYMM: base} for years lo..hi."""
    out = {}
    for y in range(lo, hi + 1):
        for m in range(1, 13):
            out[f'{y}{m:02d}'] = base
    return out

MEDIA_SCENARIOS = [
    dict(id='G1', name='true two-anchor emergence, adjacent months',
         baseline_venues=2, entity_state='emerging-at-baseline',
         media_series=_flat(10) | {'202501': 22, '202502': 24, '202503': 22},
         expected=['emerging:media'], news_regime=False,
         note='~2.2x both prior-year anchors; Jan+Feb adjacent -> fires'),
    dict(id='G2', name='seasonal ramp (aperol-trap class)',
         baseline_venues=2, entity_state='emerging-at-baseline',
         media_series=(_flat(10)
                       | {'202406': 18, '202407': 22, '202408': 18}
                       | {'202506': 20, '202507': 24, '202508': 20}),
         expected=[], news_regime=False,
         note='YoY ~1.0-1.2x; two-anchor needs BOTH years above 1.5x -> no fire'),
    dict(id='G3', name='mean-reversion (martini/tonic class), B open',
         baseline_venues=3, entity_state='established',
         media_series=_flat(30) | {'202506': 32, '202507': 34, '202508': 30},
         expected=[], news_regime=False,
         note='recovered to prior level; no viral growth; ratio ~1.1x -> quiet'),
    dict(id='G4', name='mean-reversion, B closed (quiet series)',
         baseline_venues=7, entity_state='established',
         media_series=_flat(30) | {'202506': 32, '202507': 34, '202508': 30},
         expected=[], news_regime=False,
         note='series quiet (ratio ~1.1x) -> gate never fires -> no B '
              'evaluation, no news-regime event. B only types events on gate '
              'HITS (see G7). Correct: no flag, no event'),
    dict(id='G5', name='zero-prior anchor guard',
         baseline_venues=2, entity_state='emerging-at-baseline',
         media_series=(_flat(10, 2023, 2024)
                       | {'202404': 0}            # one anchor zero
                       | {'202504': 55, '202505': 58}),
         expected=[], news_regime=False,
         note='2025-04 spike 55 vs anchors 202404=0, 202304=10 -> a1>=1 '
              'fails -> zero-prior guard blocks; demonstrates the guard '
              'prevents false fire when an anchor month has no volume'),
    dict(id='G6', name='non-adjacent qualifying months',
         baseline_venues=2, entity_state='emerging-at-baseline',
         media_series=_flat(10) | {'202501': 22, '202503': 24},
         expected=[], news_regime=False,
         note='Jan and Mar qualify independently; gap -> no adjacent pair'),
    dict(id='G7', name='B precondition closed (media)',
         baseline_venues=8, entity_state='established',
         media_series=_flat(10) | {'202501': 22, '202502': 24, '202503': 22},
         expected=[], news_regime=True,
         note='series qualifies but baseline_venues 8 >= 5 -> B-gated'),
    dict(id='G8', name='B precondition open (media)',
         baseline_venues=2, entity_state='emerging-at-baseline',
         media_series=_flat(10) | {'202501': 22, '202502': 24, '202503': 22},
         expected=['emerging:media'], news_regime=False),
]

# ---------------------------------------------------------------------------
# C. BLUESKY GATE (bluesky_gate_flags, monitor/flags.py)
# ---------------------------------------------------------------------------
BSKY_SCENARIOS = [
    dict(id='B1', name='vol7 delta fires',
         baseline_venues=2, entity_state='emerging-at-baseline',
         bsky_vol7=[('baseline', 3), ('week1', 3), ('week2', 3), ('week3', 9)],
         bsky_vol30=(6, 24), tag='week3',
         expected=['emerging:bsky'], news_regime=False),
    dict(id='B2', name='vol7 at 1.49x',
         baseline_venues=2, entity_state='emerging-at-baseline',
         bsky_vol7=[('baseline', 3), ('week1', 3), ('week2', 3), ('week3', 4)],
         bsky_vol30=(6, 6), tag='week3',
         expected=[], news_regime=False),
    dict(id='B3', name='vol7 zero-prior guard',
         baseline_venues=2, entity_state='emerging-at-baseline',
         bsky_vol7=[('baseline', 0), ('week1', 0), ('week2', 0), ('week3', 9)],
         bsky_vol30=(0, 24), tag='week3',
         expected=[], news_regime=False,
         note='D32: prev=0 -> guard blocks'),
    dict(id='B4', name='vol30 delta fires (vol7 flat)',
         baseline_venues=2, entity_state='emerging-at-baseline',
         bsky_vol7=[('baseline', 3), ('week1', 3), ('week2', 3), ('week3', 4)],
         bsky_vol30=(6, 24), tag='week3',
         expected=['emerging:bsky'], news_regime=False,
         note='vol30 4x fires on the vol30 axis'),
    dict(id='B5', name='vol30 flat',
         baseline_venues=2, entity_state='emerging-at-baseline',
         bsky_vol7=[('baseline', 3), ('week1', 3), ('week2', 3), ('week3', 4)],
         bsky_vol30=(6, 6), tag='week3',
         expected=[], news_regime=False),
    dict(id='B6', name='B precondition closed (bluesky)',
         baseline_venues=7, entity_state='established',
         bsky_vol7=[('baseline', 3), ('week1', 3), ('week2', 3), ('week3', 12)],
         bsky_vol30=(6, 24), tag='week3',
         expected=[], news_regime=True),
    dict(id='B7', name='cold start single bucket',
         baseline_venues=2, entity_state='emerging-at-baseline',
         bsky_vol7=[('week3', 9)], bsky_vol30=None, tag='week3',
         expected=[], news_regime=False),
]

# ---------------------------------------------------------------------------
# D. CORROBORATION MATRIX (D37 contract — the hugo-derived rule)
# ---------------------------------------------------------------------------
CORROB_SCENARIOS = [
    dict(id='C1', name='media spike, zero menu presence',
         baseline_venues=0, entity_state='emerging-at-baseline',
         menu_incidence={}, media_series=_flat(10) | {'202501': 22, '202502': 24},
         expected=['emerging:media'], news_regime=False,
         note='gate correctly emits the emerging:media CANDIDATE (B open, '
              'baseline_venues 0); the D37 no-sole-authority contract is '
              'enforced at the promotion layer (candidate without menu '
              'corroboration is never promoted to adopting/diffusing) — '
              'asserted at the gate surface'),
    dict(id='C2', name='menu + media corroboration -> adopting',
         baseline_venues=1, entity_state='emerging-at-baseline',
         menu_incidence={'baseline': {'NYC': 1}, 'week1': {'NYC': 1},
                         'week2': {'NYC': 1}, 'week3': {'NYC': 3}},
         channels={'week3': {'media': 4, 'bluesky': 0}},
         expected=['adopting'], news_regime=False),
    dict(id='C3', name='menu + bluesky corroboration -> adopting',
         baseline_venues=1, entity_state='emerging-at-baseline',
         menu_incidence={'baseline': {'NYC': 1}, 'week1': {'NYC': 1},
                         'week2': {'NYC': 1}, 'week3': {'NYC': 3}},
         channels={'week3': {'media': 0, 'bluesky': 5}},
         expected=['adopting'], news_regime=False),
    dict(id='C4', name='temporal lag 1 + one channel -> diffusing (not co-presence)',
         baseline_venues=1, entity_state='emerging-at-baseline',
         menu_incidence={'week1': {'NYC': 2},
                         'week2': {'NYC': 2, 'Chicago': 2},
                         'week3': {'NYC': 2, 'Chicago': 2}},
         channels={'week2': {'media': 0, 'bluesky': 5}},
         expected=['diffusing'], news_regime=False,
         note='D86: co-presence alone is never diffusing — NYC first-sustained '
              'week1, Chicago week2, lag 1, bluesky corroboration inside the '
              'window span'),
    dict(id='C5', name='saturated + media spike -> never flagged',
         baseline_venues=9, entity_state='established',
         menu_incidence={'baseline': {'NYC': 5}, 'week1': {'NYC': 5},
                         'week2': {'NYC': 5}, 'week3': {'NYC': 5}},
         metro_sizes=REAL_METROS,
         media_series=_flat(10) | {'202501': 22, '202502': 24},
         expected=[], news_regime=True,
         note='menu steady (prior 15 -> floor 45; 5 << 45, no emerging; '
              '5/18=28% no saturating); media spike clears gate but '
              'baseline_venues 9 >= 5 -> B-gated news-regime, never flagged'),
    dict(id='C6', name='all three channels corroborate',
         baseline_venues=1, entity_state='emerging-at-baseline',
         menu_incidence={'baseline': {'NYC': 1}, 'week1': {'NYC': 1},
                         'week2': {'NYC': 1}, 'week3': {'NYC': 3}},
         channels={'week3': {'media': 4, 'bluesky': 2}},
         expected=['adopting'], news_regime=False,
         note='two corroborations; corroboration count is 2'),
    dict(id='E2', name='prior window = capture periods, not evidence rows (B5)',
         baseline_venues=0, entity_state='emerging-at-baseline',
         menu_incidence={'baseline': {'NYC': 0},
                         'week1': {'NYC': 1, 'Chicago': 1, 'Houston': 1,
                                   'Seattle': 1, 'LA': 1, 'Denver': 1},
                         'week2': {'NYC': 1, 'Chicago': 1, 'Houston': 1,
                                   'Seattle': 1, 'LA': 1, 'Denver': 1},
                         'week3': {'NYC': 4, 'Chicago': 4, 'Houston': 4,
                                   'Seattle': 4, 'LA': 4, 'Denver': 4}},
         metro_sizes=REAL_METROS, channels={},
         expected=[], news_regime=False,
         note='B5 (astra_pass): two prior captures x 6 metro rows = 12 prior '
              '(old LIMIT-8-row code read 8: six week2 rows + two week1 rows, '
              'fragmenting the window). week3 total 24: NEW floor max(2,3*12)=36 '
              '-> no emerging; OLD floor max(2,3*8)=24 -> emerging would fire. '
              'Expected [] proves the window is capture-period-based.'),
]

ALL_SCENARIOS = (MENU_SCENARIOS + MEDIA_SCENARIOS
                 + BSKY_SCENARIOS + CORROB_SCENARIOS)
