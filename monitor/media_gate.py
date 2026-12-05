"""monitor/media_gate.py — FINAL media gate (D39: two-anchor + per-regime floor).

Evolution trace (kept in the module for cold readers):
  D31  trailing-window delta fired aperol (seasonality)  -> falsified
  D32  single YoY anchor (1.5x vs prior-year)            -> fired at zero-prior
       artifact months; aperol quiet (seasonality fixed)
  D36  single YoY anchor flooded by mean reversion on the FRESH set
       (martini/tonic/mojito/sangria fired: suppressed-2024 recovery) -> falsified
  D38  two-anchor (prior-year AND two-years-prior)        -> fresh-set 4/4 quiet,
       but flat floor 20 sacrificed hugo (Aug 2025 = 19 < 20 despite 9.5x)
  D39  FINAL: two anchors + PER-REGIME floor max(5, 0.1x series peak)
       -> full-universe: hugo fires (2025-06), espresso/amaro/spritz/highball
       fire, aperol + 20 classics quiet; martini residual carried by the
       B menu-regime precondition (flags.py), not by the gate.

FINAL formulation (accepted; no further iteration — surface exhausted):
  hit(month) := count >= max(per_regime_floor, 1.5x count(1yr-prior))
              AND count >= max(per_regime_floor, 1.5x count(2yr-prior))
              AND 1yr-prior >= 1 AND 2yr-prior >= 1
  emergence  := two ADJACENT hit months (consecutive-window de-noising)

Baselines: anchored pulls (D31 incident lesson) + media_baselines table,
maintained forward per D38 (fold per-capture / re-anchor at snapshots).
Elevation: pull_token_series() backfills at promotion (D32 contract).

Media gate output is a CANDIDATE (emerging:media) — B precondition and
corroboration (D30/D37) decide whether it becomes a flag.
"""
import datetime, os, time

import monitor.config as cfg
from monitor import events

# measured anchors (independent of the pull — from D23 probes / prior runs)
ANCHORS = {
    'hugo spritz':      {('202507',): 24, ('202508',): 19, ('202407',): 11},
    'espresso martini': {tuple(f'2024{m:02d}' for m in range(1, 7)): 192},
    'aperol spritz':    {tuple(f'2024{m:02d}' for m in range(1, 7)): 117},
}
START = datetime.date(2023, 1, 1)
END = datetime.date(2025, 12, 31)
GATE_RATIO = 1.5
CONSECUTIVE = 2
FLOOR_ABS_MIN = 5            # D39: never below 5
FLOOR_PEAK_FRAC = 0.1        # D39: 10% of the series' own peak
MEDIA_RECENCY_MONTHS = 12    # D89 (2026-11-28): emergence month must be within
                             # the trailing 12 months of the reference (capture)
                             # month — stored history is context, not current
                             # news (the testing lead's highball-202504 live repro).
MENU_PRECONDITION = 5        # B: baseline_freq < 5 menu venues or media gate silent


def pull_token_series(store, token, anchor=True, tag='baseline'):
    """Pull monthly exact-phrase story counts 2023-01..2025-12 for one token,
    anchor-verify, write media_baselines rows. Returns {month: count}.

    T6: events are logged under `tag` (default 'baseline' — this series IS
    the frozen media baseline, pulled at promotion/backfill time alongside
    the Bluesky baselines that are also tagged 'baseline')."""
    if not cfg.MEDIACLOUD_TOKEN:
        events.error(tag, 'mediacloud', f'no token — media gate baseline for {token} skipped')
        return None
    from mediacloud.api import SearchApi
    api = SearchApi(cfg.MEDIACLOUD_TOKEN)
    pts = None
    for attempt in range(6):
        try:
            pts = api.story_count_over_time(
                f'"{token}"', start_date=START, end_date=END,
                collection_ids=[34412234])
            break
        except Exception as e:
            if attempt == 5:
                events.error(tag, 'mediacloud',
                             f'media gate baseline FAILED for {token}', str(e)[:150])
                return None
            time.sleep(40)
    monthly = {}
    for p in pts:
        ds = str(p.get('date', ''))
        m = ds[:4] + ds[5:7] if len(ds) >= 7 else ds[:6]
        monthly[m] = monthly.get(m, 0) + int(p.get('count', 0))
    if anchor and token in ANCHORS:
        for months_tuple, expected in ANCHORS[token].items():
            got = sum(monthly.get(m, 0) for m in months_tuple)
            if got != expected:
                events.error(tag, 'mediacloud',
                             f'ANCHOR MISMATCH {token} {months_tuple}: got {got} expected {expected}',
                             'series rejected — NOT written')
                return None
    for m, c in monthly.items():
        store.set_media_month(token, m, c)
    events.info(tag, 'mediacloud', f'media gate baseline pulled: {token}',
                f'{len(monthly)} months (2023-01..2025-12)')
    return monthly


def gate_series(series, as_of=None):
    """FINAL D39 gate over a full {month: count} series.

    Returns: (emergence_month | None, hits) where hits = confirmed gate
    months [(month, count, y1, y2, r1, r2)] — both anchors above cutoff with
    per-regime floor; emergence requires two ADJACENT hit months.

    RECENCY BOUND (D89 media-recency item, 2026-11-28, live repro by the testing lead):
    emergence must be within MEDIA_RECENCY_MONTHS of `as_of` (default: the
    current month). The stored series is HISTORY — a capture today must not
    fire 'emerging:media' on an adjacent-hit pair from months/years ago (the
    highball 202504 repro: 31 vs 16/19 anchors, but April 2025 is not
    current news). The bound applies to the EMERGENCE month (the first of
    the adjacent pair) — hits may confirm an old pair, but the flag only
    fires when the pair is recent. Synth/scratch callers that build
    historical series pass `as_of` explicitly; production passes nothing
    (now).
    """
    if not series:
        return None, []
    if as_of is None:
        import datetime as _dt
        now = _dt.datetime.now()
        as_of = f'{now.year}{now.month:02d}'
    peak = max(series.values())
    floor = max(FLOOR_ABS_MIN, int(FLOOR_PEAK_FRAC * peak))
    hits = []
    for m in sorted(series):
        y, mm = int(m[:4]), m[4:]
        p1, p2 = f'{y - 1}{mm}', f'{y - 2}{mm}'
        if p1 not in series or p2 not in series:
            continue
        c, a1, a2 = series[m], series[p1], series[p2]
        if (c >= max(floor, GATE_RATIO * a1) and c >= max(floor, GATE_RATIO * a2)
                and a1 >= 1 and a2 >= 1):
            hits.append((m, c, a1, a2, round(c / a1, 2) if a1 else None,
                         round(c / a2, 2) if a2 else None))
    emergence = None
    for j in range(len(hits) - 1):
        if _adjacent(hits[j][0], hits[j + 1][0]):
            pair = hits[j]
            # recency bound: the emergence month must be within the trailing
            # window of the reference month (production = now).
            ey, emm = int(pair[0][:4]), pair[0][4:]
            lo_y, lo_m = int(as_of[:4]), int(as_of[4:])
            age = (lo_y - ey) * 12 + (lo_m - int(emm))
            if 0 <= age <= MEDIA_RECENCY_MONTHS:
                emergence = pair[0]
                break
    return emergence, hits


def menu_precondition(baseline_venues):
    """B precondition: media gate may emit candidates only for entities whose
    BASELINE MENU VENUE COUNT is below MENU_PRECONDITION (saturated classics
    are typed news-regime, tracked but never solo-media flagged). Thresholds
    on venues, NOT on the baseline_freq fraction (martini 16 venues must be
    gated; its freq 0.15 would wrongly pass)."""
    return (baseline_venues or 0) < MENU_PRECONDITION


def fold_capture(store, token, month, count):
    """Maintenance hook (D38): keep media_baselines forward-fresh by folding
    each capture's exact-phrase observation into the monthly cell. Called from
    the per-capture media pull for every tracked token.

    NOTE: the monthly cell needs the FULL month's count for the YoY anchors;
    a partial capture's count must be ADDED (cumulative) rather than replaced.
    The caller supplies the observed count for the capture; cumulative semantics
    mean the gate reads the close of the most recent full month.
    """
    prev = store.db.execute(
        'SELECT count FROM media_baselines WHERE token=? AND month=?',
        (token, month)).fetchone()
    new = (prev['count'] if prev else 0) + count
    store.set_media_month(token, month, new)
    return new


def _adjacent(m1, m2):
    y1, mm1 = int(m1[:4]), int(m1[4:])
    y2, mm2 = int(m2[:4]), int(m2[4:])
    return (y2 * 12 + mm2) - (y1 * 12 + mm1) == 1
