# UI Output Contract — Beverage Alcohol Trend Monitor

> **Artifact status — 2026-12-03:** Superseded UI contract. Its Normative label and app.py/mockup references below apply to the November design only. Current behavior is defined in updated_spec11.12.md §12: capture history selector, current-only queue/roster, latest-attempt audit log and one capture-wide report.

**Status:** Normative. Any UI (current `app.py`, `origin/UI` mockups, future
surfaces) MUST render the system's real outputs per the rules below. Demo
content is irrelevant — the contract is about how real state is captured and
presented.  ·  **Dated:** 2026-11-20 (D70-alignment era)

---

## 0. Ground truth: what the system actually outputs

All UI renders from the SQLite store (`data/monitor.db`). Inventory of real
outputs (verified against code + store):

| Output | Shape | Notes |
|---|---|---|
| **Flags** | week · entity · flag · lifecycle · evidence(JSON) · computed_at | flag ∈ {emerging, emerging:media, emerging:bsky, adopting, diffusing, saturating}; evidence carries trigger rows (hit months, YoY ratios, baseline_venues, dominance) |
| **Evidence vectors** | week · metro · entity · menu_incidence · menu_total · bluesky_count · media_count | the per-tone raw data (D61 expectation) |
| ~~**Opportunity gap**~~ *(struck 2026-11-21, D82)* | ~~entity · attention · menu_incidence~~ | ~~computed: attention > 0 ∧ menu_incidence ≤ 2 (app.py)~~ — removed with the app tab; group decision (UI `8e65c14`), engine has no input (NEG-E11) |
| **Trend report** | week · entity(`__batch__`) · prompt_hash · model · temperature · max_tokens · text · status | ONE batch row per captured week; **D59-gated** — no report without a real capture |
| **Events / audit log** | tag · source · level · message · detail · created_at | sources incl. ingest, bluesky, mediacloud, flags, report, **add_monitor, retire, graduate, archive, dismiss** |
| **Review queue** | novel_tokens (tag·token·metro·venue·phrase·count·reviewed) + novel_elevation (token·klass·known_to_world·rationale·batch_id) | bounded batch K=15/M=5; elevation = 6 classes + novelty gate; human review is the ONLY promotion path |
| **Watched set** | entities (entity · entity_type · initial_state · baseline_freq · retired_at) + `tracked ∪ vocabulary` partition + `vocab_baseline.json` prevalence | 25 tracked today; vocabulary nested under 10 categories; tombstones |
| **Graduation** | graduation_state (member · week · venues) + `graduate` events | N=3 new-incidence + D70 baseline-prevalence gate |

Current store state (2026-11-20): **zero real captures** — `baseline` evidence
only, 0 flags, `has_capture(week)=False`. The UI must render this honestly
(see Rule 1).

---

## 1. Capture-based time; honest empty/gated states

- The system's unit of time is the **capture tag** — ANY operator-chosen
  label (`baseline`, `2026-11-25`, `run-3`, …; D71 — no week sequence),
  NOT the calendar. Never render "this week", "weekly digest",
  "this month", "Week of X" as system output — cadence is on-demand (D69).
- Render "**latest capture: <tag> @ <timestamp>**" prominently; a
  capture-trigger/refresh control is appropriate.
- **STATE NAVIGATION (2026-11-20, note for group consideration — branch
  `capture-state-ui`):** the UI MUST expose a state selector over
  `store.snapshot_tags()` (never a hardcoded list — on-demand tags can be
  anything, and there is NO week sequence: capture tags are whatever the
  operator chooses, per D71), and rebind ALL tabs (Flags / Trend report /
  Events / Novel candidates) to the chosen checkpoint so a
  grader can walk the timeline and see each freeze render in one session.
  `app.py` implements this: `store_tags()` + a top-level
  `Capture state (checkpoint)` dropdown driving `rebind_all()`. The Events
  and Novel-candidates tag filters derive from the same tag source (no
  hardcoded `['', 'baseline', 'week1', 'week2']`-style lists).
- **Empty state is an output.** With zero real captures: flag tables are
  honestly empty; the trend report tab MUST show the D59 gate message —
  *"no report until a real capture exists (baseline data never produces a
  report)"* — never a plausible-looking digest. Coverage gaps logged, never
  silence (system-wide rule); the UI states "no capture yet", it does not
  fake one.
- Scratch/verification tags (`-verify` style, D58) never appear in UI
  surfaces as if real.
- **\[Amended 2026-11-25, astra_pass B3\]** The status monitor includes a
  **Panel coverage** card per capture: per-metro `readable/total` — the
  curated panel (74 venues, D65) vs menus actually fetched this capture
  (menu_bodies rows; a failed fetch is UNMEASURED per D85, never silently
  zero). Shows `deg` until every active venue is readable. This makes the
  curated-panel denominator of every incidence fraction visible in the UI,
  not buried in docs.

## 2. Flags are channel-qualified — never collapsed

- Render the flag **with its channel**: `emerging` (menu), `emerging:media`,
  `emerging:bsky` are epistemically DIFFERENT — menu-evidence vs
  attention-led. Collapsing to "Emerging" hides the D30/D37 story
  (attention-led candidates are not promoted).
- For attention-led flags, display the dominance label from evidence JSON
  ("attention-led (no menu corroboration required)") and menu incidence as
  "n/a (attention-only)" — the shipped app already does this; preserve it.
- Lifecycle renders the value as emitted (e.g., active, established,
  dormant; "recently surfaced" appears only where the system emits the
  baseline honesty label).
- **\[Amended 2026-11-25, astra_pass B2\]** Diffusing flags render the
  arrival-lag trigger on the row itself (trigger facts line): the engine's
  D86 gate fires on `lag` in capture units with first-sustained captures
  per metro, and the row/report must show *why* it fired — `lag N ≤ 8 ·
  NYC @ week1, Chicago @ week3` — not just the flag name. Also the report
  rationale (D61 `_flag_rationale`) carries the same temporal story for
  diffusing.

## 3. Per-tone evidence below every claim

- The stated contract (D61): *"the user will have access to the raw data in
  a per-tone format for easy viewing."*
- Every flag/report/opportunity row must be expandable to its **evidence
  vector table**: entity × metro × {menu_incidence/menu_total,
  bluesky_count, media_count} for the relevant capture.
- Prose (report narrative) sits ON TOP; the checkable numbers sit BELOW;
  "every number checkable" is a hard promise — numbers must trace to
  evidence rows, never hard-coded in UI.
- **[Amended 2026-11-25, Open-1]** The evidence vector is honest per-CITY,
  never an aggregate masquerading as cities: each metro present in the
  relevant capture renders its OWN row (City | Menus n/m | Bluesky |
  Media), with D85 semantics per city — `0` = measured zero, `—` =
  unmeasured (failed/partial pull). Flags rows additionally surface the
  **prior-window line** the Emerging gate computes: `prior N → current M
  · 3×prior floor T` (engine's own `prior_count`, exclude-week
  semantics). Both render from `store.evidence` via `load_rows`
  (`ev_rows` / `prior`) — no hard-coded UI numbers.

## 4. The review queue is a first-class surface

- The human-in-the-loop center of the pipeline: bounded batch (K=15, M=5
  no-hit floor), LLM elevation classifications, N=3 graduations, promote /
  dismiss actions.
- Render: batch composition per capture (with the no-alias-hit floor
  visible), per-candidate **elevation classification + rationale +
  known_to_world**, baseline-prevalence annotation (n/74), and promote /
  dismiss affordances that write the REAL audit events (promote_novel_token
  / retire_entity paths).
- Never auto-approve; never present unreviewed candidates as tracked.

## 5. Traceability is a mechanism, not a claim

- Flag → evidence JSON trigger rows (hit months, YoY ratios,
  baseline_venues, dominance) → dated sightings/drink-list provenance:
  a working drill chain.
- The report row's provenance (model, temperature, max_tokens, prompt_hash,
  status ok/error) is displayed with the report — an `error` status row
  renders as an honest failure (D63 discipline), never fabricating content.

## 6. The watched set is a self-description — AND a control surface

- A panel rendering the tracked set: entity · type · initial_state ·
  baseline_freq · baseline_venues — and where sensible the vocabulary
  partition (categories + tombstones) + prevalence. This makes the bounded
  set, the news-regime typing (why a saturated entity can never fire
  Emerging), and removal-with-retention legible.
- Retired trends (retired_at set) show as archived, with history retained —
  not deleted, not hidden silently.
- **ADD / REMOVE TOKEN CONTROLS (2026-11-20, amendment — gap closed from
  the original contract pass, which was presentation-only):** the watched-set
  panel MUST expose the two standing token-management actions, invoking the
  REAL pipeline paths and writing the REAL audit events — never a mock:
  - **Add token** → `scripts/add_monitor_token.py` (D66 manual intake, one
    of the four D69 intake paths). The UI form takes the token name (+
    optional aliases/note), and the action must surface the D66 refusal
    path when the token already exists (refuse-to-clobber is a hard
    requirement — no silent overwrite). Audit event: `add_monitor`.
  - **Remove / retire token** → `scripts/retire_trend.py` (D69
    removal-with-retention). Distinct from Rule 4's queue *dismiss* (which
    retires a review-batch candidate): this action retires a TRACKED trend,
    moving it to `vocabulary.<category>` + setting `retired_at`, with all
    history retained (text-linked tables). Audit events: `retire`/`dismiss`.
  - Distinction is explicit: **queue-dismiss (Rule 4) vs standing-retire
    (Rule 6)** are different actions writing different audit events; the UI
    must not conflate them.
  - Never auto-approve an add or remove; an operator confirmation step is
    required, and every add/remove must be traceable in the events log
    (Rule 7).

## 7. Events log renders the full audit classes

- All levels (info/warn/error) and all sources — including the D69/D70
  classes: promote, dismiss, graduate, archive, add_monitor. The audit log
  is the provenance spine (pulls, failures, retries, report errors,
  human decisions).
- A clean run = zero red rows; errors render as errors (a failed LLM
  report is an error row, never a silent gap).

---

## Out of scope (deliberately not UI obligations)

- Founding/fictional demo data — the UI must be seeded from real store
  state; sample data is only for style reference, never presented as output.
- Cadence-selection dropdown — future work (D69); do not build as UI.
- Chat/RAG surface — deprioritized (spec §2/§9).
- Vocabulary curation/download admin — a scoping call, not a defect.

## Relationship to existing artifacts

- Normative authority: this doc + spec (`docs/updated_spec11.12.md`)
  + DECISIONS (D37, D44, D53, D57–D63, D66–D70).
- `app.py` already honors Rules 2, 3, 7 in code (channel split, per-tone
  evidence, event levels) — the gap is the empty-state contract (Rule 1),
  the review queue (Rule 4), drill-down mechanism (Rule 5), and watched-set
  panel (Rule 6).
- `origin/UI` mockup (the UI lead, 2026-11-20) carries the visual language;
  this contract defines what its panels must render from real state.
