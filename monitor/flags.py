"""monitor/flags.py — deterministic flag engine (spec §5).

Flags are derived views over the sightings log with pre-registered rules:

- Emerging:    count >= max(2, 3x prior-week count) in the rolling window OR
               30-day Bluesky delta >= 1.5x previous 30d
- Adopting:   >=1 corpus menu in a metro + >=1 corroborating channel
- Diffusing:  >=2 metros + inter-metro lag within assumed window + corroboration
- Saturating: >=50% of metro corpus carries the entity
Lifecycle: initial_state + transitions (novel->active->fading->dormant->reviving;
revival path for dormant entities, never novelty).
"""
import json, datetime
from collections import defaultdict

import monitor.config as cfg


class FlagEngine:
    def __init__(self, store, week, lag_window_weeks=8, saturating_frac=0.5,
                 media_as_of=None):
        self.store = store
        self.week = week
        self.lag = lag_window_weeks
        self.sat_frac = saturating_frac
        self.media_as_of = media_as_of  # D89 recency anchor (None = now; synth passes its series' reference month)

    def menu_incidence(self):
        """{entity: {metro: count}} from evidence rows this week."""
        out = defaultdict(lambda: defaultdict(int))
        for e in self.store.evidence(self.week):
            if e['menu_incidence'] > 0:
                out[e['entity']][e['metro']] = e['menu_incidence']
        return out

    def corroboration(self, entity, metro_evidence):
        """Number of corroborating channels (bluesky/media) for entity.
        Wayback/CDX is reconstruction-only per D53/D54 — never a live
        monitored channel — so it cannot corroborate.
        D85 (astra_pass): NULL = UNMEASURED (failed pull) — it corroborates
        nothing; only a MEASURED count > 0 corroborates. 0 (measured zero)
        also does not corroborate.
        D86/B2 (astra_pass): corroboration stays NATIONAL — Bluesky/Media
        Cloud are nationwide sources, so an entity in three metros with one
        channel present corroborates ONCE, not three times. Count distinct
        channels with a measured count > 0 in the current capture."""
        evs = [e for e in self.store.evidence(self.week) if e['entity'] == entity]
        bsky = any((e['bluesky_count'] or 0) > 0 for e in evs)
        media = any((e['media_count'] or 0) > 0 for e in evs)
        return (1 if bsky else 0) + (1 if media else 0)

    def corroboration_in_window(self, entity, weeks):
        """Distinct corroborating channels present anywhere within the given
        capture labels (the D86 arrival window span). National sources: a
        channel corroborates at most once across the window. NULL counts
        (failed pull, D85) never corroborate."""
        rows = []
        if weeks:
            ph = ','.join('?' * len(weeks))
            rows = self.store.db.execute(
                f'SELECT bluesky_count, media_count FROM evidence '
                f'WHERE entity=? AND week IN ({ph})',
                [entity] + list(weeks)).fetchall()
        bsky = any((r['bluesky_count'] or 0) > 0 for r in rows)
        media = any((r['media_count'] or 0) > 0 for r in rows)
        return (1 if bsky else 0) + (1 if media else 0)

    def first_sustained_captures(self, entity):
        """D86: {metro: capture_index} — the FIRST-SUSTAINED-APPEARANCE
        capture per metro: the first capture with menu_incidence > 0 that
        RECURS in the next capture (persistence floor, N=2-consecutive
        pattern; single-capture blips never start the clock).

        Capture order = evidence id order (D71 — tag-agnostic; operator
        tags have no lexical order). A metro with a gap (no row at capture
        i+1) never counts that run as sustained — a missing row means the
        metro was unmeasured there, and D85 says unmeasured confirms
        nothing. Returns (capture_weeks, sustained):
          capture_weeks[k] = week label of capture index k (entity's
          capture sequence), sustained[metro] = first-sustained index."""
        weeks = self.store.capture_weeks_ordered()
        weeks = [w for w in weeks if w == 'baseline' or self.store.has_capture(w)]
        if self.week in weeks:
            weeks = weeks[:weeks.index(self.week)+1]
        idx = {w: i for i, w in enumerate(weeks)}
        mrows = self.store.db.execute(
            'SELECT metro, week, menu_incidence FROM evidence '
            'WHERE entity=? ORDER BY id', (entity,)).fetchall()
        series = defaultdict(list)
        for r in mrows:
            if r['week'] in idx:
                series[r['metro']].append((idx[r['week']], r['menu_incidence']))
        sustained = {}
        for metro, pts in series.items():
            m_idx = {i: inc for i, inc in pts}
            for i in range(len(weeks) - 1):
                if (m_idx.get(i) or 0) > 0 and (m_idx.get(i + 1) or 0) > 0:
                    sustained[metro] = i
                    break
        return weeks, sustained

    def run(self):
        # T1 (2026-11-26): re-running a tag replaces its menu-path flags —
        # without the clear, each re-run appended a second full copy and the
        # app/drill showed duplicates (testing-plan finding; the research lead #2 scope).
        self.store.clear_flags(self.week, ('saturating', 'diffusing', 'adopting', 'emerging'))
        incidence = self.menu_incidence()
        entities = {e['entity']: e for e in self.store.entities()}
        flags = []
        # metro corpus sizes (active venues only — D51; swapped/removed
        # venues never enter denominators)
        metro_total = defaultdict(int)
        for v in self.store.venues(active_only=True):
            metro_total[v['metro']] += 1

        for entity, metros in incidence.items():
            ent_meta = dict(entities.get(entity, {})) if entities.get(entity) else {}
            initial = ent_meta.get('initial_state') or 'emerging-at-baseline'
            life = initial if initial in ('established', 'dormant') else 'active'
            evid = []

            n_metros = len(metros)
            # Saturating
            for metro, n in metros.items():
                if metro_total.get(metro) and n / metro_total[metro] >= self.sat_frac:
                    self.store.set_flag(self.week, entity, 'saturating', life,
                                        [{'metro': metro, 'frac': round(n / metro_total[metro], 3)}])
                    flags.append((entity, 'saturating'))
            # Diffusing (D86/B2 temporal implementation — NOT co-presence):
            # a wave = >=2 metros each with a FIRST-SUSTAINED appearance
            # (N=2-consecutive floors; single-capture blips never start the
            # clock) whose arrival lag (in capture units) is 1..lag_window.
            #
            #   lag = (latest first-sustained) - (earliest first-sustained)
            #
            # lag=0 = simultaneous multi-metro debut = the NATIONWIDE-DEBUT
            # event class (national launch / press-driven), never "diffusing".
            # Corroboration must fall WITHIN the window span, not "any count
            # > 0 ever". A metro whose floor's second observation doesn't
            # exist yet (its first capture IS the latest capture) renders
            # "pending confirm" — never a false final (D86).
            if n_metros >= 2:
                from monitor import events as _ev
                weeks, sust = self.first_sustained_captures(entity)
                confirmed = [m for m in metros if m in sust]
                pending = [m for m in metros if m not in sust]
                if len(confirmed) >= 2:
                    lag = max(sust[m] for m in confirmed) \
                        - min(sust[m] for m in confirmed)
                    if lag == 0:
                        _ev.info(self.week, 'diffusing_gate',
                                 f'{entity} simultaneous multi-metro debut '
                                 '(lag 0) — NATIONWIDE-DEBUT class, not a wave',
                                 f'metros={sorted(confirmed)}, '
                                 f'first_sustained={ {wd: weeks[sust[wd]] for wd in confirmed} }')
                    elif lag <= self.lag:
                        win_weeks = weeks[min(sust[m] for m in confirmed):
                                          max(sust[m] for m in confirmed) + 1]
                        corr = self.corroboration_in_window(entity, win_weeks)
                        evid.append({'metros': sorted(metros),
                                     'first_sustained': {wd: weeks[sust[wd]]
                                                         for wd in confirmed},
                                     'lag': lag, 'lag_window': self.lag,
                                     'window': win_weeks,
                                     'corroborations': corr})
                        if corr >= 1:
                            self.store.set_flag(self.week, entity, 'diffusing',
                                                life, evid)
                            flags.append((entity, 'diffusing'))
                        else:
                            _ev.info(self.week, 'diffusing_gate',
                                     f'{entity} lag {lag} but no corroboration '
                                     'within the window span',
                                     f'window={win_weeks}, corr={corr}')
                    else:
                        _ev.info(self.week, 'diffusing_gate',
                                 f'{entity} arrival lag {lag} exceeds window '
                                 f'{self.lag} — too slow for a wave',
                                 f'first_sustained={ {wd: weeks[sust[wd]] for wd in confirmed} }')
                elif pending:
                    # Some metros present but their persistence floor's second
                    # observation doesn't exist yet (first capture = latest).
                    # Honest render: pending confirm, never a false final.
                    _ev.info(self.week, 'diffusing_gate',
                             f'{entity} metro(s) {sorted(pending)} pending '
                             'confirm — persistence floor second observation '
                             'awaits the next capture (D86)',
                             f'confirmed={sorted(confirmed)}, '
                             f'pending={sorted(pending)}')
            # Adopting: >=1 menu in a metro + corroboration
            elif n_metros >= 1:
                corr = self.corroboration(entity, metros)
                evid.append({'metros': sorted(metros), 'corroborations': corr})
                if corr >= 1:
                    # D55/M4b (D56): Adopting is B-subject too — a saturated
                    # entity is already adopted; typed news-regime, never
                    # flagged adopting (same principle as D44/D46 Emerging).
                    from monitor import media_gate as mg
                    from monitor import events
                    venues_b = self.store.baseline_venues(entity)
                    if mg.menu_precondition(venues_b):
                        self.store.set_flag(self.week, entity, 'adopting', life, evid)
                        flags.append((entity, 'adopting'))
                    else:
                        events.info(self.week, 'menu_gate',
                                    f'{entity} menu-Adopting hit but menu-saturated '
                                    f'(venues={venues_b} >= {mg.MENU_PRECONDITION})',
                                    f'metros={sorted(metros)}, corr={corr}, '
                                    'typed: news-regime on saturated entity (already adopted)')
                else:
                    # emerging: relative threshold from prior weeks (spec §5:
                    # prior 8-week window, past only — S1 de-novo fix)
                    prior = self.prior_count(entity, exclude_week=self.week)
                    week_count = sum(metros.values())
                    if week_count >= max(2, 3 * prior):
                        # D53/M4 (D55): B precondition now applies on the
                        # menu path too — spec D44/D46 says ALL Emerging
                        # paths are B-subject. Saturated entities are typed
                        # news-regime, event-logged, never flagged.
                        from monitor import media_gate as mg
                        from monitor import events
                        venues_b = self.store.baseline_venues(entity)
                        if mg.menu_precondition(venues_b):
                            self.store.set_flag(self.week, entity, 'emerging',
                                                'novel' if initial == 'novel' else life,
                                                [{'count': week_count, 'prior': prior}])
                            flags.append((entity, 'emerging'))
                        else:
                            events.info(self.week, 'menu_gate',
                                        f'{entity} menu-Emerging hit but menu-saturated '
                                        f'(venues={venues_b} >= {mg.MENU_PRECONDITION})',
                                        f'count={week_count}, prior={prior}, '
                                        'typed: news-regime on saturated entity')
        return flags

    def prior_count(self, entity, exclude_week=None):
        """Prior-window count (spec §5: prior 8-week window, PAST weeks only).

        FIX (menu_path_validation S1, 2026-11-18): the old implementation
        counted ALL menu sightings INCLUDING the current week's own — so a
        de-novo spike could never exceed 3× itself (inject 2 -> prior 2 ->
        floor 6 -> never fires) and menu-Emerging was unfireable for every
        entity regardless of data. Now sums evidence menu_incidence from the
        up-to-8 rows BEFORE the current capture (excludes the current week;
        ordering by evidence id = capture order — tag-agnostic per D71, so
        on-demand capture labels of any shape sort correctly, unlike the old
        lexical week-string comparison which assumed baseline < week1 < week2).
        """
        limit = 8
        # B5 (astra_pass): the prior window is 8 CAPTURE PERIODS, not 8
        # evidence rows. Evidence rows are per (week, metro, entity) — six
        # metros in one capture = six rows, so LIMIT 8 could span as few as
        # two captures or fragment a capture mid-window, silently changing the
        # 3×prior gate. Aggregate to one row per capture (by evidence id =
        # true capture order per D71), then take the last 8 periods.
        weeks = self.store.capture_weeks_ordered()
        if exclude_week in weeks:
            weeks = weeks[:weeks.index(exclude_week)]
        weeks = [w for w in weeks if w == 'baseline' or self.store.has_capture(w)][-limit:]
        if not weeks: return 0
        marks = ','.join('?' for _ in weeks)
        return self.store.db.execute(
            f'SELECT COALESCE(SUM(menu_incidence),0) n FROM evidence WHERE entity=? AND week IN ({marks})',
            [entity]+weeks).fetchone()['n']

    def bluesky_gate_flags(self):
        """D46 bucketed Bluesky delta gate — `emerging:bsky` candidates.
        T1 (2026-11-26): a re-run clears the prior tag's gate flags first.

        Two axes (trailing seven-day reads may overlap on demand):
          - vol7:  most recent capture pair by pulled_at (D71: tag-agnostic —
                   on-demand captures have no guaranteed tag order; the old
                   baseline < week1 < ... lexical assumption is gone)
          - vol30: current [t-30d,t] vs `bluesky_vol30_prev` [t-60d,t-30d]
                   (own query per token, D46)
        Hit: curr >= max(HITS_BREW_MIN, 1.5 x prev) AND prev >= 1
        (zero-prior guard — D32 floor-collapse lesson).
        B precondition: baseline menu venues < 5 (saturated entities are typed
        news-regime, event-logged, never flagged). Candidate detector only —
        corroboration (D37 matrix) decides promotion.
        """
        self.store.clear_flags(self.week, ('emerging:bsky',))   # T1: re-run replaces
        from monitor import media_gate as mg
        from monitor import events
        out = []
        for e in self.store.entities():
            ent = e['entity']
            venues = self.store.baseline_venues(ent)
            hits = []
            # vol7 axis: most recent capture pair (tag-agnostic — D71: order by
            # pulled_at, not tag string; on-demand labels have no lexical order)
            v7 = self.store.db.execute(
                'SELECT tag, count FROM channel_baselines '
                'WHERE token=? AND source=? ORDER BY pulled_at',
                (ent, 'bluesky_vol7')).fetchall()
            if len(v7) >= 2 and v7[-1]['tag'] == self.week:
                prev_tag, curr_tag = v7[-2], v7[-1]
                prev, curr = prev_tag['count'], curr_tag['count']
                if (curr >= max(cfg.HITS_BREW_MIN, 1.5 * prev) and prev >= 1):
                    hits.append({'axis': 'vol7', 'curr': curr, 'prev': prev,
                                 'ratio': round(curr / prev, 2),
                                 'buckets': [prev_tag['tag'], curr_tag['tag']]})
            # vol30 axis: curr [t-30,t] vs prev [t-60,t-30]
            c30 = self.store.db.execute(
                'SELECT count FROM channel_baselines '
                'WHERE token=? AND source=? AND tag=? ORDER BY pulled_at DESC LIMIT 1',
                (ent, 'bluesky_vol30', self.week)).fetchone()
            p30 = self.store.db.execute(
                'SELECT count FROM channel_baselines '
                'WHERE token=? AND source=? AND tag=? ORDER BY pulled_at DESC LIMIT 1',
                (ent, 'bluesky_vol30_prev', self.week)).fetchone()
            if c30 and p30:
                prev, curr = p30['count'], c30['count']
                if (curr >= max(cfg.HITS_BREW_MIN, 1.5 * prev) and prev >= 1):
                    hits.append({'axis': 'vol30', 'curr': curr, 'prev': prev,
                                 'ratio': round(curr / prev, 2)})
            if not hits:
                continue
            if mg.menu_precondition(venues):
                detail = {'hits': hits, 'baseline_venues': venues,
                          'channel': 'bluesky',
                          'dominance': 'social-led (no menu corroboration required)'}
                self.store.set_flag(self.week, ent, 'emerging:bsky', 'active', [detail])
                out.append((ent, 'emerging:bsky', detail))
            else:
                events.info(self.week, 'bluesky_gate',
                            f'{ent} bluesky delta hit but menu-saturated '
                            f'(venues={venues} >= {mg.MENU_PRECONDITION})',
                            f'hits={hits}, typed: news-regime on saturated entity')
        return out

    def media_gate_flags(self):
        """D39 media gate over the stored baseline series (A) with the B
        precondition. Returns list of (entity, 'emerging:media', detail). An
        entity that clears the gate but fails the B precondition is event-logged
        as a news-regime observation, NOT flagged (saturated classic typing).
        T1 (2026-11-26): a re-run clears the prior tag's gate flags first."""
        self.store.clear_flags(self.week, ('emerging:media',))  # T1: re-run replaces
        from monitor import media_gate as mg
        out = []
        for e in self.store.entities():
            ent = e['entity']
            series = self.store.media_series(ent) or {}
            emergence, hits = mg.gate_series(series, as_of=self.media_as_of)
            if not emergence:
                continue
            venues = self.store.baseline_venues(ent)
            if mg.menu_precondition(venues):
                detail = {'emergence_month': emergence,
                          'hits': hits,
                          'baseline_venues': venues,
                          'channel': 'media_cloud',
                          'dominance': 'attention-led (no menu corroboration required)'}
                self.store.set_flag(self.week, ent, 'emerging:media',
                                    'active', [detail])
                out.append((ent, 'emerging:media', detail))
            else:
                from monitor import events
                events.info(self.week, 'media_gate',
                            f'{ent} media-gate hit but menu-saturated '
                            f'(venues={venues} >= {mg.MENU_PRECONDITION})',
                            f"emergence={emergence}, hits={hits}, "
                            'typed: news-regime on saturated entity')
        return out
