# Integration Surface Audit — AUDIT-2 (pre-build)

> **Artifact status — 2026-12-03:** Historical design, audit or test-plan record scoped to its original date. Proposals, branch references and findings below are not current requirements or proof of unresolved defects. Use updated_spec11.12.md §§12–14 for accepted scope and CLOSEOUT_CHECKS_2026-12-01.md for recorded checks; unexecuted scenarios are not passes.

**Date:** 2026-11-24 · **Status:** PRE-BUILD findings matrix — feeds the
integration build, does NOT replace the post-hoc audit (AUDIT-3, agenda §9).

**Sources audited:** engine code (`monitor/store.py`, `app.py`, `capture_run.py`,
`monitor/controls.py`, `monitor/flags.py`) vs final mockup (`origin/UI @ 2b794d6`,
the UI lead's final pass) + the resolved rulings (agenda §3/§4/§5b/§5c/§5d/§5e).

**Verdict legend:** MATCH · GAP-ENGINE (surface has no data backing / join
missing) · GAP-UI (engine output has no surface — none found this pass) ·
DELIBERATE (documented out-of-scope / decorative) · COPY (not data — text).

---

## Pass A — Engine outputs → mockup surfaces (18 outputs)

| # | Engine output | Surface in mockup | Verdict | Note |
|---|---|---|---|---|
| A1 | Flags (all types, channel-qualified, lifecycle) | panel-flags (Explorer → Flags) | MATCH | |
| A2 | C9 flag drill (current vs prev) | panel-flags row expansion | MATCH | |
| A3 | LLM trend reports (batch + per-entity) | panel-detail (Explorer → Trend Report) | MATCH | §5e.6: report-ONLY, no flags table inside |
| A4 | Evidence vector (entity×metro) | panel-detail + flag-row expansion | MATCH | |
| A5 | Review queue (unreviewed candidates) | Review Queue tab | MATCH | §5e.8: Decision column must render |
| A6 | Elevation class / known-to-world / rationale + grad badge | Review Queue cols | **GAP-ENGINE** | app never reads `novel_elevation` — new join (agreed §5c) |
| A7 | Watched set roster | panel-watched + Operations→Watched | MATCH | |
| A8 | Events / audit log | panel-events + Operations→Audit | MATCH | |
| A9 | Status aggregation | Operations→Status | **GAP-ENGINE** | ruling 3: build `capture_status(tag)` |
| A10 | Capture console (idle/running/stages/ETA) | screen-land console | **GAP-ENGINE** | needs stage-boundary events + ETA; §5e.2: landing only |
| A11 | Capture trigger (single) | landGo ONLY | MATCH | §5e.1: mockup has 3 buttons — build one |
| A12 | Checkpoint selector | stateSel (Explorer header) | MATCH | |
| A13 | Exit-code refusals 3/4/23 + 5/6/7 | refusalBox render | MATCH | D88 5/6/7 to be built (§5d) |
| A14 | Snapshots / manifest | Status Store card (manifest line) | DELIBERATE | submission artifact shown in Status |
| A15 | Tombstones / vocabulary partitions | none | DELIBERATE | reference, not display (D69) |
| A16 | Channel baselines (vol7/vol30) | none | DELIBERATE | internal gate inputs |
| A17 | Candidate metrics (venues/metros/bluesky/media) | Review Queue table | MATCH | |
| A18 | Baseline prevalence n/74 (D75) | Review Queue "Baseline prevalence" col | MATCH | |

## Pass B — Mockup fields → engine sources (20 fields)

| # | Mockup field | Engine backing | Verdict | Note |
|---|---|---|---|---|
| B1 | Review Queue "Metro / City" (city labels: "New York"…) | metro CODES per token in `novel_tokens` | **RULED (2026-11-24): metro codes, ALL metros per instance** | **RULED (the back-end lead):** show the metro code (NYC/LA/…) for any and all metros that apply to the instance — no labels, no cap. Engine already carries per-token metros in `novel_tokens`; render the full distinct set comma-joined. |
| B2 | Baseline prevalence n/74 | `baseline_venues(token)` | MATCH | |
| B3 | graduate · D77 priority badge | `novel_elevation.klass == 'graduate'` | GAP-ENGINE | same join as A6 |
| B4 | Decision col (per-row action) | sandbox-safe re-express: row-select + action buttons | MATCH | §5e.8; mockup's per-row `<select>` is illustrative |
| B5 | Landing "Data as of" (eyebrow) | latest capture timestamp | MATCH | §5e.3: DELETE from hero bubble |
| B6 | Hero copy ("We watch… somm") | — (COPY) | COPY | §5e.4: replace with true copy |
| B7 | Landing tagline ("…what's moving on drink menus") | — (COPY) | COPY | §5e.5: rewrite as specified |
| B8 | Nav "Data as of" chip | latest capture timestamp | MATCH | keep |
| B9 | Status Store card (tracked · manifest · queue) | entities + snapshots + queue_status | MATCH | |
| B10 | Status "Menu fetch 104/109 (95%)" | corpus is **74** (D65) | **mockup sample — stale 109** | build renders 74-based truth (Ruling 4: mockup sample not a gate) |
| B11 | Status "13/25 tokens probed" | engine pulls ALL 25 (D69) | **mockup understates** | build renders real counts |
| B12 | Status "1×429 → retried OK" | **no retry in engine (ruling)** | **mockup implies nonexistent retry** | build renders honest partial/deg; post-D85 "unmeasured" |
| B13 | Flags table (Drink/Flag/Lifecycle) | store.flags() | MATCH | |
| B14 | Watched table (incl. Retire) | entities + baseline_venues | MATCH | |
| B15 | Audit table (When/Level/Source/Message) | store.events() | MATCH | |
| B16 | Audit level filter | events level param | MATCH | |
| B17 | Glassware floor icons | — decorative | DELIBERATE | visual only, no data |
| B18 | Night mode | CSS theme | MATCH | engine-agnostic |
| B19 | Data-state selector (baseline/week1/fresh) | evidence_weeks_ordered() | MATCH | |
| B20 | Queue meter (n/25 · cap ∥ · K15/M5/N3) | queue_status() | MATCH | |

## Pass C — Behavioral contracts (resolved rulings, checked against both)

| # | Contract | Status | Where |
|---|---|---|---|
| C1 | ONE capture button, landing only | RULED §5e.1 | build: `landGo` only; delete capTop/capRefresh behavior |
| C2 | Capture status monitor landing-only | RULED §5e.2 | build: console under hero, nowhere else |
| C3 | Hero copy + tagline | RULED §5e.4/5e.5 | build: copy swap, hardcoded |
| C4 | Flags = tags + drill; Trend Report = LLM only | RULED §5e.6/5e.7 | build: panel separation |
| C5 | Queue Decision column renders | RULED §5e.8 | build: row-select + action buttons (sandbox-safe) |
| C6 | Queue lock follows checkpoint selector | RULED §5b | build: non-latest checkpoint → whole tab inert |
| C7 | Exit codes incl. D88 5/6/7 | RULED §5d | build: guard checks + renders at capture button |
| C8 | D85 "—" vs "0" channel renders | RULED (D85) | build with status + queue cols |
| C9 | Empty states (fresh/baseline/drained) | RULED (UI contract R1) | build: honest states |
| C10 | No-retry honesty in Status | RULED (the back-end lead 2026-11-24) | build: partial/deg render, never "retried OK" |
| C11 | Queue row contract (10 cols) | RULED §5c | build: exact column set incl. elevation join |
| C12 | Review actions = C2/C6b/C3 with real events | Contract R4 | exists; stay real |

## Key findings for the build (summary)

1. **Three GAP-ENGINE items are the known new build work:** A6/B3
   (`novel_elevation` join for class/known/rationale/badge), A9
   (`capture_status` aggregation), A10 (console stage events + ETA).
2. **B1 is a NEW design decision:** Metro/City column needs a
   metro-code→city-label map + a ruling on multi-metro tokens (mockup
   shows one city). Recommend: show `N metros` with city labels
   comma-joined (≤2) or "N metros" for spread tokens.
3. **B10/B11/B12 confirmed stale/illustrative** — Ruling 4 already says
   mockup sample is not a gate; build renders real numbers with
   no-retry honesty (B12).
4. **Pass D (visual bar) intentionally deferred** to the build's design
   checkpoint — the mockup is the reference; the built screens get
   compared arm's-length at AUDIT-3 with 1440/390 widths + night mode.

## Deliverable pointer

Full findings matrix lives in this file. Fix routing: engine-side
(A6/A9/A10) → `ui-integration` branch as part of the build; COPY items
(B6/B7) → hardcoded truth copy at build time; B1 → ruling requested
before the queue table is built.
