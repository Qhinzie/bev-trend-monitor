# DECISIONS.md — Project Decision & Reasoning Journal

> **Artifact status — 2026-12-03:** Append-only reasoning history containing superseded decisions and intermediate findings. Read later amendments and updated_spec11.12.md §§12–14 before treating an older entry as current. ARTIFACT_STATUS.md identifies current submission evidence.

## Public-facing copy cleanup (2026-11-30)

the back-end lead requested internal reasoning/decision references removed from rendered
copy while retaining the explanations. Static copy now omits those IDs in
empty/gated states, flag lineage, queue-full/empty messages, graduation badges
and category tooltips. A small presentation-only formatter strips reference
annotations from explanatory API fields (reports, status details, queue
rationales/gates, drill prose, audit messages) and refusal/empty-state text.
This also handles older stored prose without rewriting the database or logs.
It does not change raw API responses, stored records, field identifiers, capture
tags, token names, model metadata, operational exit codes, counts or thresholds.
No engine rule or pipeline behavior changed. Unavailable provenance fields no
longer print 'undefined'. Chromium/WebKit fixture-response tests verify cleaned
report/status/audit/queue/refusal/tooltip/baseline copy, retained numeric facts
and unchanged identity fields, including identifier-shaped fixture names.
All recent surface regressions and existing engine/report/menu-path suites pass;
secret sweep retains 105 existing findings (exit 1), not a zero-hit clearance.

## Global latest-capture date and audit scope note (2026-11-30)

the back-end lead requested the top-right Data as of bubble always identify the latest
capture, independent of historical Status/Explorer selection. Global freshness
now reads /api/state.latest + captures[latest], separately from selected-view
lastRun. A baseline-only store retains its baseline timestamp with a no-capture
tooltip; fresh state says No data yet, and missing timestamps render a dash,
not an invented date. renderAll synchronizes the label after refreshed state.
The Audit Log card now begins with a small note: "Only the most current capture
is shown (up to 50 log entries). Its date appears in the top-right ‘Data as of’
bubble." No API, row-limit or data changes. Actual app browser regression on
Chromium/WebKit at 1280 and 560px verifies old/baseline selection cannot change
the global date, historical status still changes, and the note is visible.
All recent surface regressions pass (pre-existing alias-file ResourceWarnings
remain outside this change).

## Status-local selector / independent latest audit (2026-11-30)

the back-end lead requested the Operations capture selector inside the Status bubble rather
than above both subtabs. The existing control is moved between its Explorer
header host and the Status-card host on navigation; it is not duplicated.
Changing Status capture requests the selected capture's status cards. Audit Log
requests explicitly use the latest capture and limit=50, independent of selected
history (the old code still used the shared tag despite the intended behavior).
Review Queue and Watched Set remain current-only without the selector. Existing
pagination remains removed, and no stored data changed. Targeted regression
on the actual app.html in Chromium/WebKit at 1280 and 560px verifies placement,
visibility, selected historical status, latest-only audit data and 50-row cap,
and round-trip navigation back to Explorer and Queue. Narrow layouts retain
existing column-hiding behavior; the desktop audit message is checked visible.
Other recent browser regressions also pass.

## Current-only Review Queue / Watched Set (2026-11-30)

the back-end lead confirmed these are current operational surfaces, not capture-history views.
The shared capture selector is hidden on Review Queue and Watched Set. A shared
scope note sits below those subtabs and above the content card, explaining the
latest-capture candidate scope, active roster and top-right Data as of reference.
Queue
requests explicitly use latest capture regardless of historical Explorer or
Operations selection, and entering Review Queue reloads current state. Watched
Set is the current active roster (not only entities added during this pass).
Retired rows leave this view immediately; underlying entity/history rows remain.
This supersedes the earlier D8 archived-row display choice, not soft retirement.

Existing successful mutations already await loadAll then renderAll; regression
coverage now exercises add, promote and retire without a reload or capture.
Real FastAPI + controls on a temporary store also verify those paths. This exposed
add/retire refusal results incorrectly wrapped in ok:true; those two adapters now
preserve (ok,msg) like review actions, and obsolete manual-refresh copy is removed.
A duplicate add or missing-entity retire returns ok:false and leaves the roster
unchanged. Chromium/WebKit fixture-API tests confirm latest-only queue requests,
hidden selector on both views, immediate roster changes and visible refusals.
No tests mutate the shipped store or reference files or make provider calls.

## Trend Explorer consolidation (2026-11-30)

the back-end lead confirmed one report surface, with evidence only within the flag paradigm.
The Trend Report tab now shows the combined __batch__ narrative for the selected
capture. The extra Capture Report tab, token selector, stale evidence chip and
per-token report-fetch wiring are removed. Flags → Drill keeps its metro rows,
channel definitions and lineage. Batch provenance is returned by the API.
Capture tags are passed explicitly and asynchronous responses are rendered only
when their tag is still selected. Baseline/fresh empty states remain honest.
No stored reports, evidence, flags, queue capacity or audit-log scope changed.
The existing batch fetch/generation policy is unchanged; the UI no longer calls
the per-token report endpoint. Targeted Chromium/WebKit tests verify single tab,
selected-capture rebinding, baseline state, provenance and evidence separation;
the D13 browser regression and report-memory 13/13 also pass.

## D13 implementation note — windowed Bluesky evidence (2026-11-30)

the back-end lead approved Option A: tracked-token evidence uses the already-requested
`bluesky_vol7` provider search total rather than the latest-50 response length.
Measured zero remains zero; missing window totals remain unmeasured. No extra
network requests, schema migration, historical evidence rewrite, or change to
the delta-gate thresholds. Corroboration can now disappear when the recent
window is zero despite older posts existing; this is intended recent-signal
semantics. The separate review-queue `novel_context` sample stays latest-50.

Both report prompts receive explicit channel definitions through their shared
evidence formatter: Bluesky matching posts, trailing 7-day search window,
platform-wide (not US-geofiltered); Media Cloud matching news stories in US
collection 34412234, query start=pull date minus 8 days, end=pull date. Provider
index coverage and caps apply: these are search totals, not complete censuses.
Posts and stories are not interchangeable measures of strength, reach, or
weight. Monthly media YoY gates are distinct from these capture snapshots.
For older tags, the formatter uses a stored vol7 row when available and the
channel is measured; otherwise it labels the legacy evidence sample explicitly.
Stored evidence and previously generated reports are not rewritten.

Surface follow-up (the back-end lead approval): the tracked-token drill headings and trigger
facts explicitly say Bluesky posts / Media stories. An inline drill note defines
the current query windows and geographic scope, explains repeated channel values,
warns that legacy captures may retain latest-50 samples, and distinguishes zero
from unmeasured. Metro rows, review-queue capacity and tag-scoped audit-log limit
are unchanged. `scripts/synth/d13_surface.py` drives the actual assets/app.html
with offline fixture APIs in Chromium and WebKit at 1280, 900 and 560px. It
verifies all six metro rows, visible note, unit headings, non-overrunning header
text and no audit pager. This targeted browser regression passes; it is not an
exhaustive re-verification of the app.

Verification: new offline D13 regression suite (6 tests) covers 75 vs 50,
measured zero, missing totals, legacy labels, and real ingestion through stored
evidence into both captured report prompts. Network responses and LLM output
are fixtures, not live-provider validation or a model-behavior evaluation.
Existing integrity 13/13, radar 30/30, report-memory 13/13, engine 40/40 and
menu-path validation passed. The existing config.load_aliases unclosed-file
ResourceWarning remains outside this change. Secret sweep remains at 105
existing findings (exit 1); not a zero-hit security clearance.


**Companion to the working spec.** The spec (`docs/updated_spec11.12.md`) states
*what* the system is and does; this journal states *why* each piece exists, what
we rejected, and — critically — **how claims are substantiated given the time
available before submission**. If you are assessing this project's feasibility,
read **Part 0** first. Entries are chronological within parts; dates are
2026 (project runs Oct 22 → Dec 5 submission).

---

## Part 0 — The Validation Strategy (read first)

The project had ~6 weeks of build time and only ~18 days of forward data before
submission. An 8-week observation runway — the classic prerequisite for
trend-detection evidence — was unobtainable. We did not treat that as a blocker;
we restructured *where each claim gets its proof*. Three substitutions, each
deliberate and each with a documented boundary:

### 0.1 Backtest = engine validation (the Emerging-flag proof)

**The question:** how can the tool credibly fire "Emerging" on a brand-new trend
when it has only weeks of forward data?

**The substitution:** the flag engine is validated on **reconstructed history** —
2–3 real 2024–25 beverage trends (espresso martini variants; amaro-led spritzes;
+1 TBD), each truncated *before* its takeoff, replayed through the engine using
Wayback CDX menu snapshots (supply side) + Media Cloud exact-phrase counts
(attention side). The engine must produce the pre-registered lifecycle order
**Emerging → Adopting → Diffusing** for each trend. Pass: 2 of 3 (pre-registered
in spec §6).

**Why this substantiates a forward "Emerging" firing:** the "Emerging" rule
(floor `max(2, 3× prior-8-week count)`) is a *trigger over observations*, not a
claim about calendar time. If the engine demonstrably produces the correct
lifecycle ordering when fed genuine historical observations, then the same rules
firing on forward data are sound *given the observations that exist* — short
runway changes what we can show (saturation of rare trends), not whether the
rules are correct. The backtest is the proof-of-correctness; the forward run is
the proof-of-operation.

**Boundary (honesty requirement):** the backtest validates the **engine**, not
the **roster**. Backtest venues are chosen to maximize overlap with the forward
roster (coverage-positive first; per-run overlap rate documented), but detection
claims about *specific* venues remain the forward gold-set's job. Two claims,
two proofs — never conflated in write-ups.

### 0.2 Baseline = calibration event, not snapshot

**The question:** how are thresholds defensible if there's no years-long norm?

**The substitution:** thresholds are **pre-registered in spec §5** as *rules with
parameters* (Emerging floor `max(2, 3× prior-8-week)`, attention delta `1.5×
prev 30-day`, Saturating `≥50% of metro corpus`); the baseline capture **calibrates
the parameters from observed data** via `calibration_report.md` (frequency
distributions, per-entity floors, saturating denominators). The baseline is the
**calibration event**, not merely a stored artifact. A grader can re-derive every
threshold from the calibration report — nothing is invented post hoc.

**Two-step design:** (1) a one-time corpus freeze (scripts + manifest, the
seed-freeze record); (2) the **tool owns baseline construction as a capability**
(weekly ingestion; first run sets lifecycle states + noise floors; a cold
restart reconstructs the baseline with the tool). The tool, not a script, is the
reproducible unit — this is what makes grader restarts legitimate.

### 0.3 Snapshot progression = live operation evidence

**The question:** with only two forward captures (week1, week2), what does the
grader see that proves the tool *runs*?

**The substitution:** baseline → week-1 → week-2 **store freezes + UI captures**
form the evidence of operation: dated store copies, sha256 manifests, hash
diffs showing real menu drift, and the **events/error audit log** (typed rows
for every pull failure — coverage gaps logged, never silent). The state
evolution between captures is the demonstration; trend *conclusions* ride on
0.1, not on the two weeks of forward data. A thin forward window shows
differentiation (common items saturate; rare items dangle as Emerging) even
without a full lifecycle unfolding.

**Why 0.1–0.3 together defeat the "impossible" verdict:** each capability claim
has a designated proof location; none depends on 8 weeks of forward history.
The forward run proves the pipeline operates end-to-end; the backtest proves the
engine's judgments are correct; the baseline proves the thresholds are
calibrated to data; the audit log proves failures are visible, not hidden.

---

## Part 1 — The Evidence Model (associations that carry the claims)

1. **Three channels = three diffusion modes.** Menu incidence = *realized
   adoption* (slow, lags, high commitment — a drink must be worth a menu line).
   Bluesky = *aspirational discussion* (fast, leads, low commitment). Media
   Cloud = *news attention* (institutional arbitrage of culture). Corroboration
   across ≥2 channels is the Adopting criterion — a single channel is never
   sufficient, because each channel alone has known failure modes (menu: stale
   PDFs; social: echo chambers; news: hype cycles).
2. **Lead–lag is an engine output, not an input.** Because menu adoption lags
   attention by construction (bars move slower than posts), the ordering of
   channel signals is the *measurement* — and it became testable at all only
   because Media Cloud has 2024–25 archive depth (GDELT's 3-month window made
   the attention arm of the backtest impossible; see decision D08).
3. **Sightings radar vs. threshold flags.** *Every* token match is logged
   without thresholding; flags are derived views computed at weekly cadence by
   pre-registered rules. The raw record never depends on the rules →
   re-deriving flags with different thresholds is always possible; evidence is
   immutable, interpretation is cheap and revisable.
4. **Corpus-relative diffusion.** "Saturating" is defined as ≥50% of the
   metro's *licensed-universe sample* (109 venues across 6 metros), not some
   absolute share. Because the roster is a stratified sample of the license
   registry (see Part 2), corpus-relative fractions are claims about the
   metro's signal landscape — this is what lets a 109-venue sample support
   diffusion statements at all.
5. **Compliance is a design constraint, not paperwork.** Places payloads are a
   live selection gate only (place_id persists; attributes never stored — ToS);
   Bluesky search must route through the account PDS (public AppView 403s);
   Media Cloud is paced at 2 req/min with 403-with-quota-text treated as
   backoff, not auth failure. The tool's data posture was chosen to *survive
   real quotas* — resilience under limits is itself a demonstrated capability.

---

## Part 2 — Decision log

### Data-source decisions

- **D01 (Oct 27) YouTube dropped.** Policy boundary (derived-metrics clause for
  channel-owner accounts) + effort vs. signal. The "social video stretch"
  died with it. *Rejected:* TikTok (same class of policy risk on our terms).
- **D02 (Oct 28) Reddit/OpenMenu/Yelp excluded.** Pushshift dead, Apify is
  scraping-by-proxy, Yelp ToS blocks programmatic collection, OpenMenu is not a
  scan layer. *Why it matters:* the project stands on TOS-compliant sources —
  that posture is a feature (grader auditability), not a limitation.
- **D03 (Oct 30) Bluesky locked as the discussion channel.** Probe PASS:
  searchPosts works authenticated via the account PDS; results carry text +
  engagement. *Noted boundary:* Bluesky has no historical search → the social
  arm exists forward-only; the backtest is CDX + Media Cloud.
- **D04 (Nov 7) CDX (Wayback) as keyless supply-side history.** ~50% Phase-0
  coverage → later **density**-flipped to 105/110 at full corpus probe (D11),
  then **content-audited down to 33/110 usable (30%)** (D22, 2026-11-17).
  1.8s pacing kills 503s.
- **D05 (Nov 10) GDELT demoted to optional corroboration — after controlled
  probes.** DOC API serves only cached canonical queries (`"islamic state"`
  + timelinevolinfo = 200; *every* other phrase/mode/datetime = identical 429,
  two networks). GKG/ngrams endpoints absent (404). Diagnosis: fresh
  computational queries refused; "rate limit" text is a generic rejection.
  Raw data files (`data.gdeltproject.org/gdeltv2/`) are open but that is a
  bulk-ETL path, not a query API. *Rejected:* Analysis Service / Cloud-NextGen
  (paid Academic plan) / BigQuery (GCP + keyed infra beyond scope).
- **D06 (Nov 14) Media Cloud adopted as the news channel — replacing GDELT in
  the lock set.** Verified live: exact-drink-name full-text (`"espresso
  martini"` → 1,583 stories 2024–25), daily time series back to 2023, story-
  level evidence (publish_date/title/url/media_name), 2 req/min enforced.
  *This decision is what made the backtest's attention arm possible* (D08).
- **D07 (Nov 14) Media Cloud quotas fit ~10×.** 4,000 req/wk + 10,000
  hits/wk vs. ~50 steady-state / ~250–400 launch quarter; backtest week = one
  45–70 min serial sitting. Multi-key strategy: test key + clean submission
  key.

### Retrospective & backtest decisions

- **D08 (Nov 14) The backtest became CDX + Media Cloud.** GDELT's hard 3-month
  rolling window made 2024–25 recall impossible → CDX-only was the interim
  plan → Media Cloud adoption (D06) restored the attention arm. The lead–lag
  question ("did news lead or lag menu spread in 2024–25?") became answerable.
- **D09 (Nov 14) Retrospective query mode ELIMINATED.** The spec's "answer
  questions about the past" mode was gutted by the CDX+3-month reality (venue-
  side only, shallow). Eliminating it cost almost nothing: §3.8 dissolves; the
  sole real dependency (baseline edge case "re-set state retroactively")
  collapses to conservative-until-proven labeling; weekly monitor, flags,
  lifecycle, opportunity gap, backtest, evaluation, dashboard — zero impact.
  *Why we made the call:* history is forward-observed; past data serves only
  the baseline freeze + the backtest. This kept the build honest and bounded.
- **D10 (Nov 15) Backtest = engine validation only; venue set maximizes
  roster overlap.** With the roster evolving (44 swaps), backtest venues =
  coverage-positive roster venues first, reserves fill breadth gaps; per-run
  overlap rate documented. Claim boundary fixed: engine validation, never
  roster-specific detection (roster-specific claims = the live gold-set's job).
- **D23 (Nov 17) Backtest trend 3 locked: "hugo spritz" — takeoff verified.**
  Media Cloud exact-phrase monthly counts (US national, 2023-01→2026-11):
  hugo spritz single-digits through 2023–24 (summer peak 2024-07: 11), then
  **amplitude shift summer 2025 (2025-07: 24, 2025-08: 19)**, sustained 2026
  (2026-08: 18) — seasonal-rhythm takeoff (YOY amplification, not debut).
  Aperol spritz (within-family control): **flat** across 2024–25 (summer
  peaks 2024-07: 43 → 2025-07: 45) — no amplification → the Hugo surge is not
  "all spritzes rising"; the control isolates the event. Espresso martini:
  canonical takeoff visible 2024H2 (416) → 2025H2 (626). **Implication for
  trend 2:** "amaro-led spritzes" as named — if anchored on aperol spritz,
  the leg is FLAT in-window (no Emerging possible → fails by design).
  **Resolution constraint (user, 2026-11-17): do NOT float distinct product
  names for the same trend idea — that is selection-on-outcome.** If the
  amaro family is measured at all, it must be as ONE pre-registered family
  series (exact phrase set + aggregation rule fixed before inspection), and
  a flat family fails the leg honestly. Alternative: run 2 positive legs
  (espresso martini, hugo spritz) + aperol spritz as a pre-registered
  **negative control** (must NOT flag) — negative controls strengthen the
  engine-validation claim (proves no false-positive on a saturated trend)
- **D24 (Nov 17) Backtest trend set LOCKED (option b): espresso martini +
  hugo spritz (positive legs) + aperol spritz (negative control, must NOT
  flag).** 2-of-3 pass criterion applies to the two positive legs; the
  control is an additive claim. Tracked as a debugging note for forward
  ingestion: **variant normalization is alias-table-deterministic, not
  semantic.** "Same underlying trend" is only recognized when the variant is
  pre-listed in the entity's alias set (current table: `spritz` →
  `aperol spritz`; `hugo/cynar/nonino/montenegro spritz` are NOT rolled up).
  Failure mode = under-detection or pseudo-entity fragmentation (an unlisted
  variant surfacing as its own "trend" candidate). Mitigation: pre-register
  family alias expansion if the family becomes a tracked entity; never let
  the LLM report layer invent rollups the deterministic layer didn't make.
- **D25 (Nov 17) Unmatched-token radar built — novelty discovery now real.**
  Follow-up to D24's gap (the tool detected novel *states* of listed entities
  but never surfaced unknown tokens). Added `monitor/radar.py`: deterministic
  capture of price-adjacent capitalized phrases not covered by any alias →
  `novel_tokens` table (tag, token, metro, venue, count, reviewed) + weekly
  ingest pass + UI "Novel candidates" tab + **baseline inventory scan**
  (`corpus_novel_baseline.py`) that re-reads the frozen snapshots locally
  (107/109 manifest venues → 1,220 candidate rows, 1,147 distinct tokens;
  zero network, freeze hashes untouched). Design contract: radar **surfaces
  only** — no family assignment, no flags, no LLM inference; review →
  alias-table addition is the pre-registration gate before any flag trusts a
  new token. Beverage-cue ordering is indexing only (never filters — cue-less
  drinks like Paloma must survive). The baseline inventory gives the
  "absent at baseline, first sighted week N" sentence instead of "not in our
  alias list."
- **D26 (Nov 17) Novel candidates get attention-channel CONTEXT (not confirmation).**
  Menu-surfaced radar candidates (novel_tokens) are interrogated by the
  attention channels each week: pre-registered top-K (cfg.NOVEL_CONTEXT_K=10)
  unreviewed candidates by venue×metro spread → exact-phrase Bluesky
  searchPosts + Media Cloud story counts → `novel_context` table (token ×
  channel × week, counts + top titles/post texts). **Structural contract
  (user, 2026-11-17): novel SIGHTINGS stay menu-only — the radar remains the
  sole discovery surface; channel data never enters sightings for unreviewed
  tokens.** The pass provides context for the review decision ("how loud is
  this candidate out there?") and cannot trigger flags; a token becomes
  tracked only after review + alias-table addition. UI: Novel candidates tab
  now shows bluesky/media counts + example story/post titles per candidate.
  Weekly cost: ~10 Bluesky searches + ~13 Media Cloud calls (one paced
  sitting); `weekly_run.py` runs it by default, `--no-novel-context` skips.
  **Selection amendment (same date, pre-registration discipline):** the
  initial spread-only ranking (venue×metro) fed food nouns (Egg, Chips,
  Bacon) into the attention channels, returning homonym-collided counts
  (Rice→Rashee Rice stories, Chips→laptop chips). Selection amended to
  **beverage-cue-priority** (BEV_CUES index: phrase must carry a drink-type
  cue to rank high; tie-broken by spread) — amended BEFORE any forward week
  relied on it, evidenced by the first context run. Also fixed: Bluesky post
  text lives in `record.text`, not top-level `text`.
  Decision record: D25 (radar) + D26 (context pass) complete the
  menu-discovery → human-review → pre-registration loop.
- **D27 (Nov 17) Promotion gate built — discovery→detection loop CLOSED.**
  `store.promote_novel_token()` graduates a reviewed candidate into the
  tracked-detection loop: writes the entities row (`initial_state='novel'`),
  appends aliases to the persistent alias file (which the weekly scan +
  context-known set read), marks the candidate reviewed with the promotion
  reference, and logs a `promote` event carrying the source token — the
  lineage radar → review → aliased → first flag. CLI: `scripts/promote_novel.py`
  (human review action with `--note` audit text). Verified live: candidate
  2403 (Moscow Mule, baseline radar) → entity #14 `white sangria`, aliases
  resolved by the scanner on next run. **Contract now fully closed:** the
  promotion gate is the ONLY path from discovery to detection — flags never
  fire on unreviewed tokens (D25/D26), and nothing reaches the detection loop
  without a logged promote event.
- **D28 (Nov 17) Entity-granularity line drawn (user review + agreement).**
  After the back-end lead's manual review of the 1,077-token baseline tail, the standing
  rule for what becomes a tracked entity:
  1. **Sparse at baseline** — can diffuse (1→4 venues is signal; 12→14 is
     weather). Saturated items (wine on wine lists, horchata on NA lists)
     have a noise floor ≈100% and can never "emerge" (D21 logic).
  2. **Corroborable by exact-phrase attention** — attention must add signal,
     not homonym buzz (Rose: 2,245 media hits, almost all personal names;
     chardonnay class = review/restaurant buzz → untrackable regardless of
     reality).
  3. **Alias-proxy: ≤8 aliases to cover the family.** More = category, not
     trend (amaro: 1; beer styles: 30+; enumerate-and-see).
  Applied: **absinthe PROMOTED** (ingredient, sparse 1 ven, corroborable,
  small alias set — same class as tequila/amaro). **Held in radar: horchata**
  (NA base, fails scope + saturates), **beer styles** (category labels;
     named style-waves tracked as products only when sparse + attention-delta
     confirmed), **wine varieties** (attention = buzz; process/styles like
     orange wine / pet-nat tracked if they clear the gate). **Asymmetry
     rationale:** post-radar, under-tracking costs a week of latency (candidate
     stays surfaced with context); over-tracking costs structurally (alias
     bloat, homonym noise in evidence, saturating baselines breaking
     calibration denominators) → the error budget favors narrow.
- **D29 (Nov 17) Baseline manual-review queue DISMISSED (user decision).**
  The 1,077-token review CSV stays as a repo artifact
  (`corpus_seed/clean/unreviewed_tokens_review.csv`) but is **no longer
  pending work** — no token-by-token judgment pass will be run against it.
  Rationale: the D28 granularity line + radar-first posture makes the queue
  redundant — anything genuinely trending surfaces as a candidate with
  context and gets reviewed at that point; pre-reviewing the long tail of
  food/chrome tokens has zero downstream value. Dismissed items remain
  unreviewed-but-invisible (radar still surfaces them on changeless re-scan
  only if the weekly ingest re-logs them; no flags can fire on them).
- **D30 (Nov 18) Attention-native flag rules + per-channel gates (pre-registered
  amendment).** Triggered by the three-run backtest verdict: menu-side
  observation density cannot validate the engine at this corpus (proven not
  artifact: trend-bearing subset + 30-cap/venue + forward-fill → espresso
  martini 1 venue/1 metro, hugo 0 venues). Simulation on the held attention
  series then showed the *rule-shape* finding: **`max(2, 3× prior-8wk)` is
  unfireable on any sustained stream** — the 3× prior self-raises as the
  window fills; only de-novo-from-zero spikes can Emerge (menu AND attention
  streams both silent for espresso/hugo). The spec's *other* §5 rule, the
  attention delta `1.5× prev-30d`, does fire on sustained streams but needs a
  stable-baseline formulation (naive 3-month window violates the aperol
  control — its seasonal wobble crosses 1.5× over a low trailing base).
  **Amendment (rules; parameters remain calibration outputs):**
  1. **Per-channel emergence gates** — each channel has its own pre-registered
     gate: MENU `incidence ≥ max(2, 3× prior-8wk)` (unchanged); MEDIA
     `count ≥ max(2, 1.5× trailing-8-window stable mean)`, warm-up window
     excluded; BLUESKY hitsTotal delta ≥ 1.5× prev-30d (forward only, no
     archive). Channel-id is carried on every flag (`emerging:menu`,
     `emerging:media`, …).
  2. **Combination matrix** — Adopting: any 2 channels above their *floor*
     (presence, not gate); Diffusing: ≥2 metros + corroboration; Saturating
     unchanged; Emerging: ANY channel crossing ITS gate fires with
     channel provenance.
  3. **Dominance overrides corroboration** (the overwhelming-channel path):
     a channel at ≥ **2× its gate** fires its flag standalone
     (`emerging:media#dominant`) — attention-only emergence is a first-class
     flag because the menu-side backtest PROVED attention leads menu presence
     (espresso martini news-Adopting 2024-03 vs 1 menu venue; hugo 0 menus
     with real 2025-07 spike).
  4. **Diffusing metro dimension**: per-metro attention geo-scoping UNAVAILABLE
     at our access (probed `state:NY`/`geo:USA-NY` — both accepted-but-empty
     while the bare phrase returns 152) → Diffusing uses menu-side metros
     where they exist, else a documented `sustained ≥2 consecutive windows`
     proxy. Honest boundary, not a silent substitution.
  Calibration history: naive-1.5× simulation (2026-11-18) fired aperol at
  2024-05 → formulation amended to stable-8-window + warm-up BEFORE the
  definitive replay; the control's quiet is a falsifiable test of that
  formulation.
- **D31 (Nov 18) D30 gate formulation FALSIFIED by its own replay — control
  fires; root cause = baseline structure, not ratio.** Definitive replay on
  anchor-verified series: **espresso martini, hugo spritz, AND aperol spritz
  all fire Emerging at 202405 — the first gate-eligible month.** Mechanics:
  at the warm-up boundary the trailing-8 window is dominated by near-zero
  months, so the stable mean ≈ 0 and the gate collapses to the absolute floor
  (2); any stream with ≥2 counts in its first evaluable month fires — aperol
  (a genuinely flat, saturated trend) included. **Also recorded: a data-integrity
  incident** — the first saved attention series was silently rate-degraded
  (hugo 2025-07 recorded as 1, true 24); re-pulled with independent-anchor
  verification (5/5 anchors OK: hugo 07/08-2025 = 24/19, 07-2024 = 11, espresso
  H1-2024 = 192, aperol H1-2024 = 117). Lesson encoded: any future series
  save requires anchor checks, not just retry loops.
  **Correction direction (pre-registered, not ad hoc):** channel gates need
  2023 as the calibration baseline year (pre-trend period — we hold 2023
  series for all three from the D23 probes) and **seasonality-aware
  comparison** (same-month-prior-year, not trailing-window mean): aperol's
  genuine seasonal ramp (winter→summer) is indistinguishable from "emergence"
  to a trailing-mean delta, which is exactly why the control fired. The next
  amendment (D32 draft pending) re-baselines each channel gate on pre-window
  data and tests YoY deltas; the aperol quiet-condition remains the falsifiable
  check.
- **D32 (DRAFT — not yet executed, awaiting 2023 re-pull) Seasonality-aware
  channel gates.** Proposes: each channel gate is calibrated on the **2023
  pre-trend baseline year** (we hold 2023 series for all three trends from the
  D23 probes; re-pull required to persist them) and evaluates **year-over-year
  deltas**: Emerging fires when `count(month) ≥ max(2, 1.5× count(same-month
  prior-year))` for two consecutive windows (de-noising), with aperol's
  YoY-flat profile (2024-07: 43 → 2025-07: 45) as the control's quiet
  condition and hugo's YoY-amplified profile (2024-07: 11 → 2025-07: 24,
  2.18×) as the positive. Pre-registration discipline: this formulation is
  fixed BEFORE the 2023 pull and replay; aperol quiet + hugo fire + espresso
  fire are the three pre-registered acceptance conditions. NOT yet approved —
  listed to make the falsification trail complete.
- **D33–D37 (Nov 18) — the YoY gate campaign: approved, executed, and
  FALSIFIED on fresh data (the campaign's most valuable run).**
  - **D32 APPROVED + elevation contract folded in:** every promoted token
    gets a YoY media baseline backfill at elevation (`pull_token_series`,
    anchored — hugo 24/19/11, espresso 192, aperol 117 as mandatory checks
    after the D31 rate-degradation incident). Batch executed: 24/24 entities
    pulled, 36 months each, 0 failures.
  - **D32 replay (anchored series):** espresso martini FIRES 2024-09 (six
    confirmed gate months); hugo spritz fires but at an artifact month
    (2024-10: 3 stories vs zero-prior-year 2023-10 → gate collapses to floor
    2) — its true takeoff (2025-05/06, 2.5×/2.75×) is in the hit list but
    pre-empted; aperol QUIET (seasonality fix works).
  - **D33 (approved): zero-prior guard** — YoY gate requires prior-year
    count ≥ 1 (or absolute floor 5) before crossing.
  - **D34 (approved) generalization diagnostic** on 8 held tokens: fire-side
    clean (spritz, amaro, mezcal all fire), quiet-side 2/4 — vodka and
    moscow mule misfire. Diagnoses: (a) vodka = macro-news volume regime
    (2025 totals 4,439 vs 3,765; sustained Apr–Aug lift, not a spike),
    (b) moscow mule = noise-scale (single digits; 3→6 flips the ratio; 2025
    totals actually FALLING 125→99).
  - **D35 (approved) volume floor** — absolute count ≥ 20 on the media gate
    (principled: single-digit national exact-phrase counts are noise-scale;
    disclosed as a scale judgment, correctness to be *tested*).
  - **D36 FRESH-SET evaluation (never-seen tokens, expectations
    pre-registered):** margarita FIRES 2025-07 ✓, highball FIRES 2025-04 ✓,
    tequila MISS (quiet), martini/tonic/mojito/sangria ALL FIRE — **quiet
    side 0/4.** The volume floor did not save it (martini fires at
    264–350/mo — real news volume, not noise). **KEY FINDING: the YoY ratio
    gate cannot distinguish true emergence (hugo) from baseline recovery /
    mean reversion (martini: suppressed 2024 → recovered 2025; cyclic
    classics) — both are 'count rose a lot YoY.'** Seasonal (aperol) and
    noise-scale (mule) are fixed; recovery is not, and no two-year-window
    formulation separates it.
  - **D37 falsification conclusion (recorded):** a single-channel media-only
    YoY gate cannot, at this corpus with these rules, fire true positives
    and reject saturated-classic recoveries simultaneously. **Attention-only
    `emerging:media` is not trustworthy without menu/second-channel
    corroboration** — the D30 corroboration matrix is thereby *required*,
    not optional. All gate tuning stops here; no further threshold iteration
    without fresh falsifiable tests. (User pre-authorized stopping tuning
    and closing the record; series + scripts + reports pushed for the group.)
- **D38 (Nov 18) Amendment bundle — A (two-anchor gate) + B (menu-regime
  precondition) + elevation upgrades — pre-registered with fresh-set test.**
  Response to D37's falsification (media-only YoY gate cannot separate
  emergence from mean reversion). Pre-registered BEFORE any evaluation:
  1. **A — two-anchor media gate:** Emerging requires `count(month) ≥ max(2,
     1.5× count(1yr-prior))` AND `count(month) ≥ max(2, 1.5× count(2yr-prior))`
     — recovery from a 2024 dip fails the 2023 anchor; true emergence (hugo:
     24 vs 2 behind ×2 anchors) passes. Builds on the D36 formulation (volume
     floor 20 + consecutive-2-window + zero-prior guard) — only the second
     anchor is new.
  2. **B — menu-regime precondition:** `emerging:media` fires only for
     entities with `baseline_freq < 5` menu venues at baseline (saturated
     classics are typed 'news-regime move on menu-saturated entity', tracked
     but never trend-flagged). D37's conclusion made architectural.
  3. **Elevation upgrades (approved with the bundle):**
     - `baseline_freq` at promotion becomes **programmatically derived** from
       radar scan venues (override allowed only with logged note) — it is now
       a gate precondition, not a label.
     - `media_baselines` table **maintained forward**: weekly observations
       folded in / quarterly re-anchor — A's two-year anchor decays
       otherwise. Policy: fold weekly on ingest, re-anchor at snapshot passes.
  4. **Fresh-set test (7 never-evaluated tokens, series held, expectations
     written before execution):** negroni QUIET, white sangria QUIET, ginger
     beer QUIET, maple bourbon QUIET (4 scored); absinthe weak-FIRE
     (informational — genuine mild revival expected); cooler + port
     **homonym diagnostics** (exact phrases collide with water coolers /
     airports — firing is informative about phrase noise, never scored).
     **Acceptance:** ≥3/4 scored QUIET under A alone; A+B verified (B-gated
     tokens quiet by construction — a verification, not a test, stated as
     such).
- **D39 (Nov 18) FINAL GATE — per-regime floor; full-universe execution
  approved as the closing evaluation.** Amendment to D38-A: replace the flat
  volume floor (20) with the **per-regime floor** `max(5, 0.1 × series peak)`
  — "a month must clear 10% of the trend's own peak range" — the same
  count-ratio philosophy as the gate ratio, applied to the floor.
  **Rationale (measured, pre-registered before execution):** flat-20
  sacrificed hugo spritz (Aug 2025 = 19 < 20 — below floor despite 9.5× on
  both anchors); D39's regime floor (5 for hugo) restores the spike class.
  **Truth-table expectation (written before the pass below):** hugo FIRES
  2025-06, espresso FIRES 2025-06, aperol QUIET (single-month hits only),
  negroni/white sangria/ginger beer/maple bourbon/all quiet. Execution
  confirmed 2/2 positives, 4/4 quiet, control held.
  **FINAL state — no further gate iteration:** the clean falsifiable surface
  is exhausted (27 tokens spent); this is the accepted gate for the forward
  monitor. Remaining behaviors ride the D37 architecture: spike/attention
  trends first surface as unconfirmed candidates; menu/second-channel
  corroboration (the D30 matrix) promotes them to flags. Media gate alone is
  a candidate detector, never a sole flag authority.
- **D40 (Nov 18) A+B wired into the flag engine (code closure).** media_gate.py
  is the FINAL gate (two anchors + per-regime floor + zero-prior guard +
  consecutive-2, evolution trace in module docstring); flags.py gains
  media_gate_flags() emitting `emerging:media` candidates subject to the B
  menu-regime precondition (baseline MENU VENUE count < 5 — fractional
  baseline_freq is NOT the threshold; caught a units bug during wire-up that
  would have let martini through B). weekly_run.py invokes the gate; app.py
  renders attention-only flags distinctly (metro_incidence = 'n/a
  (attention-only)'). Elevation contract code-complete: promote_novel.py has
  --media-backfill (YoY gate baseline at elevation) and --derive-freq
  (programmatic baseline_freq from frozen snapshots — closes B's
  human-judgment loophole). media_baselines maintenance: fold_weekly()
  appends forward observations so the two-anchor reference years never decay.
  Verified live on the store: amaro + highball flagged (3 venues each);
  espresso martini (8)/spritz (11)/martini (16) B-typed news-regime, NOT
  flagged. Correct schema discovery in passing: baseline origin lives in
  sighting detail ('baseline calibration ...'), not a tag column.
- **D41 (Nov 18) Backtest close-out — remaining work is presentation, not
  computation.** Engine validation = the D30→D39 trail (three falsifications,
  each pre-registered and measured; final gate accepted on the exhausted
  surface); menu-side ordering = documented density limitation (three runs +
  forward-fill + trend-bearing subset all measured); forward calibration
  (rolling windows, lag logger, YoY-revalidation) = post-submission per D09.
  Two honest gaps named: (1) no forward month has yet accumulated under the
  FINAL gate — week-1/week-2 runs are its first live tests; (2) the media
  gate was validated for EXACT-phrase news series only — Bluesky gate
  calibration still waits on forward hitsTotal deltas (no archive). Neither
  is blockable; both are stated boundaries, not silent defaults.
- **D42 (Nov 18) Bluesky caps diagnosed + windowed volume added (code).**
  Probe of the account PDS (production path, verbatim): all-time `hitsTotal`
  CAPS at 10,000 — precise below, saturated "≥10k" flag above (pizza, amaro,
  espresso martini all read 10,000 regardless of true volume). The
  `since`/`until` window params return TRUE per-window counts and are
  uncapped at beverage scale (measured: espresso martini 75/7d · 411/30d ·
  1,205/90d; fat-wash 0/7d · 2/30d). ingest.py now also captures
  `bluesky_vol7` + `bluesky_vol30` per token each pull — the calibratable
  volume axis for the forward Bluesky gate (resolves the layer-3 gap:
  the 1.5×-delta rule can be measured against window volumes instead of a
  capped total). ALIGNMENT FIX (caught in the requested audit): puller
  hardcoded tag='baseline', so the first weekly run would have silently
  REPLACED the frozen 11-16 channel baselines (UNIQUE(token,source,tag)
  upsert). pull_bluesky_counts now takes a tag; weekly runs pass the week
  tag (week1/...), baseline_channels.py keeps 'baseline' frozen. Verified:
  novel_context.py never writes channel_baselines; evidence uses bounded
  counts only; baseline filled with windowed rows (preserving frozen
  anchors). Note: windowed `since` = today-Nd is a trailing window — the
  vol30 series at week N overlaps at week N-1 (rolled-forward cadence
  documented; the all-time axis remains the non-overlapping anchor).
- **D43 (Nov 18) Bluesky historical-window assessment on hugo spritz (arc
  validation + window-length lesson).** Pre-registered five-window test over
  the known trend arc (Media Cloud-anchored): W1 2024 · W2 early-2025 ·
  W3 takeoff 2025-06→08 · W4 late-2025 · W5 2026. Results: W3 highest of
  W1–W4 (154) with W4 collapse (65) — pass criteria met; monthly peak
  region 25·39·70·45·22 (peak July) mirrors the MC arc (5·11·24·19·1) at
  ~3× scale. **Index depth covers 2024** (no zero windows) — the 'no
  archive' boundary is refined: windowed COUNTS are available historically;
  post-level retrieval depth untested. **W5 correction:** the initial raw
  reading (428 > 154) suggested a possible second wave; the aperol spritz
  control (same five windows, flat YoY: 400/mo 2026 vs 461/mo 2025 summer
  peak) ruled out platform/index inflation, and per-month normalization
  showed hugo 2026 (41/mo) sits BELOW its 2025 takeoff rate (51/mo) — the
  'spike' was a window-length artifact (10.5-mo vs 3-mo raw totals).
  Lesson recorded: compare per-month rates, never raw window totals across
  unequal spans. Bonus: aperol's summer peak (461/mo vs 209/mo late-2025)
  independently demonstrates seasonal structure in Bluesky volume —
  confirms the YoY-comparison design for non-novelty gates.
- **D44 (Nov 18) Operational-weakness triage — decisions from the repo-state
  assessment.** (1) **Spec-status amendment (Tier1.1):** §5 menu-Emerging
  (3×-prior) is formally superseded — D30 falsification cited; Emerging is
  candidate-gated per D37 (media-gate candidates + corroboration). Spec text
  updated in the same commit. (2) **Diffusing (Tier1.2):** hybrid adopted —
  co-presence fires, evidence carries per-metro first-appearance dates +
  computed inter-metro lag (`spread observed; lag = N weeks between firsts`)
  so the §3.1 lag measurement remains a headline output even at weekly
  granularity. (3) **Bluesky delta gate (Tier1.3/Tier3.2):** NOT resolved by
  D42's trailing windows; the gate will use DATE-BUCKETED non-overlapping
  windows (since = last week boundary), because trailing-window-vs-trailing-
  window deltas dilute (~23d overlap per weekly step) — vol7/vol30 remain the
  data axis, bucketing is the gate design. (4) **Attention coverage
  (Tier2.1):** widening to full 24-token set RECOMMENDED (media +19 calls/wk
  ≈13 min pacing, ~2% of quota; bluesky +57 searches ≈2 min) — consequence
  named: flag volume rises as corroboration surface completes; aligns live
  corroboration with the 24-token archive-gate set. (5) **Limitations
  recorded (Tier2.4/2.5):** Seattle under-sampling (9 venues, bar-only) and
  image-only venue exclusion (OCR rejected) are documented limitations — no
  further action, stated not silent. (6) **WEEK_START (Tier2.6):** amended
  2026-11-18 — WEDNESDAY cadence, anchored to the full-24 channel baseline
  pull (2026-11-18, a Wednesday), superseding the earlier Monday plan
  (11-16 baseline). Rationale: the full-24 re-pull re-stamps ALL
  channel_baselines rows to 11-18 (UNIQUE token/source/tag upsert), so a
  constant Wednesday weekday gives every tracked entity an EXACTLY 7-day
  reference-zero interval, and makes trailing vol7 windows
  contiguous/non-overlapping week-to-week (D44 bucketing property achieved
  automatically). First capture = Wednesday 2026-11-25. (7)
  **Gold set (Tier1.6/Tier3):** harness (rubric, cell-selection protocol,
  label-sheet generator) built + scheduled; labeling and P/R computation
  explicitly GATED on a verified week-1 pull (correct fetch, sane evidence)
  — never automated blind. (8) **Week-1 expectations (Tier3.3):** scoped to
  the 24 known entities only; novelty/recycling = observed-not-expected.
- **D45 (Nov 18) Menu-path controlled-replay suite — a real engine bug found
  and fixed (Tier 3.1).** Built `scripts/menu_path_validation.py`: scripted
  deterministic validation of the menu-side flag path on a scratch store copy
  (S1 de-novo dormant fires at floor; S2 established low-presence silent at
  floor 24; S3 sustained 4-week presence never fires — D30 self-raising-floor
  property mechanized; S4 scripted Adopting→Diffusing across metros). **BUG
  FOUND:** `prior_count()` counted ALL menu sightings INCLUDING the current
  week's own — a de-novo spike can never exceed 3× itself (inject 2 → prior 2
  → floor 6 → never fires), so menu-Emerging was unfireable for EVERY entity,
  regardless of data; the calibration's 'floor 2 (dormant)' assumed prior=0 at
  evaluation time, but the code re-priced prior after the week's sightings
  landed. **FIXED (spec-faithful):** `prior_count(entity, exclude_week)` sums
  evidence menu_incidence from up-to-8 weeks STRICTLY BEFORE the current week
  (week < exclude_week; baseline < week1 < ...), matching spec §5 'prior
  8-week count' — closes both the concurrency flaw and the all-time-vs-window
  rule/code gap in one change. Forward implication: live week-1 menu-Emerging
  can now actually fire (the calibration always assumed it could). Suite
  iterations were honest: run 1 FAIL=engine bug, run 2 FAIL=harness deleted
  baseline evidence (espresso prior 8 is a real prior source — preserved),
  run 3 ALL PASS. Zero API cost, repeatable, permanent validation artifact.
- **D46 (Nov 18) Bluesky bucketed delta gate — pre-registered build (Option A,
  vol7 + vol30).** Implements spec §5's Bluesky emergence rule
  ("30-day count delta ≥ 1.5× previous 30-day window") as executable code,
  with D44's bucketing discipline (non-overlapping windows — no trailing
  dilution):
  - **vol7 axis:** adjacent 7-day buckets, compared across consecutive week
    tags (tag order baseline < week1 < week2 ...; the Wednesday cadence makes
    the trailing vol7 reads contiguous, so tag-consecutive IS bucket-
    consecutive — zero extra queries).
  - **vol30 axis:** adjacent disjoint 30-day windows — trailing [t-30d, t]
    vs prior [t-60d, t-30d]; the weekly puller gains one query per token
    (`bluesky_vol30_prev`, +24 calls/run ≈ 40s) because a full-MONTH prior
    window is not recoverable from overlapping trailing reads.
  - **Hit rule (both axes):** `curr ≥ max(HITS_BREW_MIN=2, 1.5 × prev)` AND
    `prev ≥ 1` (zero-prior guard — D32 lesson: floor-collapse at zero priors
    creates artifact fires; prev=0 ⇒ no delta signal, stay quiet).
  - **B precondition (carried from D39/D37):** baseline menu venue count < 5
    required for a `emerging:bsky` candidate flag; saturated entities
    (vodka/martini/tonic/port class) get event-logged "news-regime on
    saturated entity", never flagged — the misfire guard that made the media
    gate trustworthy applies identically.
  - **Flag:** `emerging:bsky` (channel-provenanced, symmetric with
    `emerging:media`); weekly_run invokes both gates; app.py renders the
    attention-only flag distinctly.
  - **Falsification test (pre-registered, written BEFORE data):** the gate is
    validated by week-1/week-2 forward behavior — a saturated-classic or
    zero-prior artifact fire is a FAILURE, and the recorded fallback amendment
    is the consecutive-2-week confirmation variant (same discipline path as
    the media gate's D31→D39 iterations). Single-window delta now, per §5
    text; the consecutive-pair variant is the pre-registered contingency if
    forward data shows noise firing.
  - **Scope note:** this gate is a CANDIDATE detector — `emerging:bsky` alone
    never promotes to a trend claim without corroboration (D37 matrix).
- **D47 (Nov 18) Media relevance gate — deferred by decision (spec §4 A1).**
  The spec's "alias pre-filter + relevance gate on news results — raw output
  never enters flags unreviewed" described an unimplemented mechanism. The
  alignment pass (2026-11-18) assessed building it: story-title-level
  relevance requires `story_list` per token (quota cost against the 10k/wk
  answer cap) and every implementation is silent-failure-prone (round-ups and
  gift guides pass any beverage regex; LLM gating = per-story endpoint cost).
  Residual harm is bounded by architecture: news counts are corroboration-only
  (never lead-alone), the B precondition gates saturated entities, and
  Adopting requires the entity already be on a corpus menu — the menu is the
  relevance filter. DECISION: do not build the gate now; amend the spec to
  state news counts are volume signals used only as corroboration with menu
  evidence. Recorded here so the amendment is a decision, not an omission.

### Corpus & selection decisions

- **D11 (Nov 16) Corpus probe flipped the coverage premise (density).**
  Full-corpus CDX probe: 105/110 roster venues **capture-dense**, all 6 metros
  positive (2024–25 window: NYC 19, CHI 14, HOU 16, SEA 9, LA 22, DEN 20) vs.
  Phase-0's ~50%. Broad-starting-list rationale confirmed: diversity beats
  density; coverage-positive-first is the tiebreaker.
  **⚠️ Superseded by D22 (Nov 17): this was density, not content.** The
  content audit corrected the usable figure to 33/110 (30%) — see D22. The
  "backtest is not coverage-starved" conclusion did *not* survive; sparsity
  is load-bearing, not a test case.
- **D22 (Nov 17) Content audit: capture density ≠ menu content — 33/110
  usable, OCR rejected.** Full-roster audit (URL-targeted, 110 venues) +
  date-filtered second pass (20 no-capture verdicts re-probed → 8 confirmed
  genuinely empty; only 1 recovered: 10 Pin Bowling, CHI). **Firm usable:
  33/110 = 30%** — usable per metro: Houston 9, LA 9, Denver 6, Seattle 4,
  Chicago 3, NYC 2. Zero-scan classes 24/110 (content_blind 14, image 6,
  social 4). Stratum cross-tab: bar/cocktail-forward 18/52 (35%) best-served;
  restaurant 12/45 (27%); neighborhood 2/12 (17%); upscale 0/1. Two
  decisions fell out of the measured data:
  1. **Backtest venue set redefined: content-positive** (confirmed
     `menu_html`/`menu_pdf` captures), never density — antecedent claims
     ("105/110 backtest-usable") were ~3.2× overstated. The engine-validation
     framing and 2-of-3 pass criterion are untouched; expected observation
     density per trend is now honest.
  2. **OCR for image menus: rejected.** Unlock ≤9 venues (8% of roster),
     concentrated in the lowest-trend-relevance strata (Applebee's ×2,
     Italian/Thai/sushi, food-forward) at the cost of an OCR subsystem +
     token-level accuracy calibration. The trend-bearing stratum is already
     the best-served (35%) — the cross-tab is the evidence. Documented as a
     boundary, not a deferral.
  Forward roster **unchanged** (109) — live menu fetch has no CDX dependency;
  content-positive constrains the backtest set only. No re-baseline. Trend
  selection must favor the cocktail-forward stratum (espresso martini,
  amaro-spritz families); beer-adjacent trends would be observation-starved.
- **D12 (Nov 15) Six metros locked: NYC, LA, Chicago, Denver, Seattle,
  Houston.** 20–30 venues each; NYC shortfall accepted (20/22; 2 unfilled:
  Hard Rock Stadium Tenant — bar without a menu, Voco Astoria — upscale,
  blocked). Tabled flags: NYC upscale stratum = 1 pass; Seattle bar-only frame
  (King County inspections carry no alcohol signal → Places stratifies; the
  weak frame is documented, not hidden).
- **D13 (Nov 15) Deterministic venue selection (§4a memo): license registry →
  Places live gate → weighted relevance score → mix + fetchability gate.**
  Chain cap ≤3/metro; every swap logged (`roster_swap_log.csv`, 44 swaps).
  Places payload = live selection gate only; place_id persists; website pulled
  from the venue's own site at fetch time. *Why:* reproducibility (the roster
  is a *derivation*, re-runnable) + ToS compliance + stratum balance.
- **D14 (Nov 15) Corpus expansion = append-and-label, not re-baseline.**
  Adding venues mid-sequence invalidates prevalence denominators and compares
  new venues with no frozen history. Expansion after the snapshot passes gets
  an entry-date baseline (`corpus_expansion` event) + recomputed denominators
  labeled "share of current corpus" — a one-line caveat, not a re-freeze.
  Full re-baseline only if the expansion is large and early.

### Baseline & threshold decisions

- **D15 (Nov 16) Baseline = two steps: one-time freeze + tool-owned capability.**
  Freeze: 109/109 menus, sha256 manifest, registry recheck 111/111 active
  (Houston live-probed; 93 last-known(seed) labeled per row). Capability: the
  tool constructs/rereconstructs baseline from store + manifests — a grader or
  cold restart uses the tool, not the script. This is the design backbone of
  the restart-from-fresh story.
- **D16 (Nov 16) Thresholds pre-registered (spec §5), parameters calibrated
  from the baseline capture.** Denominators from the freeze (Saturating = 54
  @ 109); per-entity Emerging floors from observed frequency (token-sanity
  substrate: vodka 8%, martini 6%, spritz/margarita/old-fashioned/manhattan
  4%...); attention deltas 1.5×/30d. Frequency table is *partial* (42-menu
  token substrate) until the full LLM extraction pass runs — labeled as such;
  nothing is presented as calibrated beyond its evidence.
- **D17 (Nov 16) Channel baselines established (Bluesky + Media Cloud).**
  Menu-only baselines were insufficient: "rising vs. noise" for attention
  channels needs anchors too. Baseline freeze per seeded token (Bluesky post
  counts capped at 50 → hitsTotal companion captures relative volume — fat-wash
  173 vs. capped 10,000s; Media Cloud exact-phrase 7-day counts: old fashioned
  184, spritz 58, amaro 18, espresso martini 18, fat-wash 0). Week-1 deltas
  are computed against these anchors.

### Build decisions

- **D18 (Nov 17) Single-pass full build > incremental.** 18 days to
  submission; build the complete tool first, then capture week-1/week-2.
  Deliberate gaps between captures = menu drift time (a same-day capture would
  show a frozen corpus). Hard-stop discipline: if the build overruns, cut
  channel depth, not capture windows.
- **D19 (Nov 17) Snapshot progression = baseline → week1 → week2 store
  freezes + UI captures.** The store (not screenshots) is the evidence: dated
  copies, manifests, hash diffs; screenshots anchor the UI pass. Grader
  restarts reconstruct stores from `monitor.seed` + pinned CSVs.
- **D20 (Nov 17) Events/error audit log is a first-class surface.** Every
  pull failure writes a typed row (ingest/bluesky/mediacloud/report, level,
  message, detail); UI tab filters by week + level. *Why:* "low count" must be
  distinguishable from "failed pull." Coverage gaps are logged, never silence —
  this is what keeps thin forward data honest (see Part 0.3).
- **D21 (Nov 17) Generic tokens suppressed from tracking.** wine/beer/cocktail
  saturated every metro at baseline (noise floor = everything). The typed-
  entity design (spec §7) demotes generic categories to the suppressed set —
  they remain denominators, never tracked entities.

---

## Part 3 — Explicit boundaries (do not overclaim)

- **No prefix of the forward run proves a trend.** Only the backtest proves
  engine correctness; the forward captures prove operation. Write-ups say both.
- **Bluesky is forward-only** (no archive search). Any social-history claim is
  impossible; none is made.
- **Prevalence fractions describe the corpus sample**, not the metro's full
  license universe, and are labeled as such.
- **The calibration frequency table is partial** until the full LLM extraction
  pass (42-menu token substrate as of Nov 16) — the report labels it.
- **GDELT remains listed as "optional corroboration, if reachable"** — it is
  not part of the engineering-critical path.

---

## Part 4 — Venue campaign & corpus-depth decisions (Nov 18)

- **D48 (Nov 18) Venue swap/recover campaign — full ledger executed.** The
  audit's 14-suspect triage resolved to: **10 rows swapped** (NYC 5: Grand
  Slam, ADD BAR ×2, Archer, AQUA; HOU 3: Alma, Buckhorn, D&W; LA 2: Antigua,
  Dynasty), **13 verified replacements inserted** (NYC 4, HOU 3, SEA 6),
  **3 URL repairs** (William Vale → Leuca + Westlight multi-page; Houston
  Watch → 7-page set; Backroom → State Social House). Verification evidence:
  Death & Co / Bar Dalia / Madame George SLA-registry-verified (class 0340/
  0370); **Sunken Harbor Club absent from NY SLA under all variants —
  manual-verification acceptance, registry check recorded as inconclusive**;
  Seattle ×6 accepted on manual + site verification with **WSLCB API
  unreachable documented** (same class as GDELT). Off-frame insertions
  carry `coverage='replacement-2026-11-18'`; swap ledger at
  `corpus_seed/clean/roster_swap_log.csv`.
- **D49 (Nov 18) Off-frame policy + unfixed-venue removal.** Off-frame
  sourcing (live-registry-verifiable venues outside the seed set) accepted
  for NYC/Seattle where in-frame pools are exhausted or mono-stratum.
  **Bar Dalia removed entirely** (venue status `removed`, sightings deleted):
  its menu is a JS app shell — urllib cannot render it, so it is
  structurally invisible to the scanner at any capture and cannot be
  fixed without a headless browser. **LA 2 slots left unfilled** (Antigua,
  Dynasty) as a documented coverage gap — no forced swap. Roster:
  **111 active, 10 swapped, 1 removed** (was 109). NYC −1 vs baseline (18),
  LA −2 (20); Seattle 9→15 with **mono-stratum flag cleared** (4 strata).
- **D50 (Nov 18) Corpus depth: body persistence built, constituents
  deferred.** Two depth levers examined (see session): (A) `constituents`
  structural decomposition of tracked entities — correlated with the D37
  category-mean-reversion control dimension and radar adjacency, but a
  judgment artifact requiring human review and **zero mandatory-path
  support → deferred to a future rollout, not this iteration**; (B) raw
  menu-body persistence (`menu_bodies` table, venue×week×hash×text) —
  **built and executed**: it is the substrate for the mandatory
  gold-set precision/recall harness (spec §4.7, week-1-gated), the radar's
  novel-token context window, and forward adopter-detection diffs. Neither
  lever touches any gate, floor, or calibration; no threshold changes.
- **D51 (Nov 18) Baseline evidence re-anchored to the active roster —
  deprecated-artifact hygiene.** Post-campaign audit found the
  `week='baseline'` evidence rows still described the pre-campaign roster:
  Seattle `menu_total=9` vs 15 live active, NYC 20 vs 18; the replacement
  venues' 145 baseline sightings were not folded into evidence; and 2
  sightings from swapped venues (Grand Slam→port, Buckhorn→vodka) remained
  countable — `baseline_venues()` (B precondition) and `write_evidence`/
  `flags.run()` denominators had no venue-status filter. FIX: `venues()`
  gained `active_only=`; `baseline_venues()` joins `status='active'`;
  `write_evidence` and `flags.run()` count active venues only;
  `scripts/rebuild_baseline_evidence.py` re-derives baseline evidence from
  sightings joined to active venues (incidence = distinct active venues per
  entity-metro, `menu_total` = active count). VERIFIED: port 17→16 and
  vodka 34→33 (phantom removals exactly the swapped-venue sightings); all
  six metro denominators match live active counts exactly (18/18/22/18/20/
  15); no evidence on fully-dead metros. Replacement sightings (D48/D49)
  now count; swapped/removed sightings remain physically present (audit
  trail) but count nowhere. No gate, floor, or calibration threshold
  changed.
- **D52 (Nov 18) Multi-page URL bug found via body backfill; `menu_bodies`
  completed.** The D50 body-persistence hook lives only in `ingest_menus()`,
  but the swap-pass scripts wrote sightings directly, bypassing it — so
  `menu_bodies` covered just 1 of 12 replacement venues. Backfill also
  exposed a latent bug in `Ingester._venue_urls()`: it called
  `v.get('menu_urls')` on a `sqlite3.Row` (no `.get()`), the AttributeError
  was swallowed by a blanket except, and **every multi-page venue silently
  collapsed to its single `menu_url`** — meaning the weekly scan path would
  have captured only page 1 of Houston Watch (7 pages), Canon's PDFs, etc.
  FIX: `_venue_urls` uses key-presence + index access and narrows its
  except to `(TypeError, ValueError)`; `ingest_menus()` now scans
  `venues(active_only=True)`. `scripts/backfill_menu_bodies.py` re-fetches
  all 12 replacement venues through the proper URL sets (multi-page
  confirmed: Canon 3 pages, Santos 5, Latona 2, Bottlehouse 4) and UPSERTs
  into `menu_bodies` (week='baseline'). VERIFIED: 12/12 replacement venues
  have baseline bodies; multi-page page counts correct. Menu-path
  regression suite still ALL PASS. No thresholds changed.
- **D53 (Nov 18) Synthetic engine suite built; CDX downgraded to
  reconstruction utility.** Engine-proof strategy re-grounded: the hugo
  spritz backtest's supply data came from Wayback CDX, and the CDX client
  is the only implemented Wayback reconstruction capability in the repo —
  but its data was too sparse to support broad backtesting (2/30 venues
  phrase-bearing). DECISION: (1) **`scripts/synth/`** — 35 pre-registered
  scenarios (menu M1–M13, media G1–G8, bluesky B1–B7, corroboration
  C1–C6) drive the REAL engine over synthetic-but-determined corpora;
  ground truth known by construction; **35/35 PASS**; regression-gate
  candidate. This proves the engine implements the matrix as specified
  without ANY external data. (2) **CDX reclassified** in
  `docs/updated_spec11.12.md` / AGENTS.md: historic-lens reconstruction
  TOOL (keyless, optional), not a monitored API and not a weekly-path
  dependency (verified: zero CDX references in `monitor/`, `weekly_run.py`,
  `app.py`). (3) **FINDING, OPEN DECISION (M4):** `FlagEngine.run()` menu
  path applies NO B precondition while spec D44/D46 says all Emerging
  paths are B-subject — saturated established entities can still fire
  menu-Emerging on de-novo spikes. Options: fix code (apply B on menu
  path) vs amend spec (menu pathology bounded by corroboration gate at
  promotion). No gate/threshold changed in this decision.
- **D54 (Nov 18) Frozen-evidence verification + sparsity measurement
  correction.** The D53 freeze committed 805 raw Wayback captures
  (30 venues, 2024–25) behind the backtest's supply-side measurements.
  Initial scan reported "122/805 (15%) contain beverage language" — that
  figure was a **measurement artifact**: a 10-token drink-name list. A
  principled 31-term menu/food/beverage lexicon (verified by
  `scripts/verify_frozen_evidence.py`, report at
  `backtest/FROZEN_EVIDENCE_VERIFICATION.md`) measures **605/805 (75.2%)**
  content-bearing; only 200/805 (25%) are truly empty (templated
  shells/stubs — dominant words elementor/grid/button = WP page-builder
  chrome; 86 are <1KB stubs). **The hugo-zero claim is unchanged and
  strengthened: 0/805 files contain hugo spritz under exact+alias scan,
  while positive controls fire on the same set (wine 108, beer 96, tequila
  43, cocktail 31, vodka 21, martini 11, old fashioned 9, negroni 3,
  espresso martini 3) — pairwise proof the matcher sees menu text; absence
  is measured, not extraction blindness. Only 85/805 (10.6%) contain any
  of the 24 tracked entities — the true content-positive share, consistent
  with the backtest's 2/30 phrase-bearing measurement. The 15% figure in
  the D53 commit message is superseded by this record.
  *Clarification (2026-12-02, issue #21).* The 805 raw pages were removed
  from the submission tree per the back-end lead's cleanup decision. `manifest.csv` is
  kept, and the pages remain in Git history at `a6f413b` and earlier. The
  findings above are unchanged.

- **D55 (Nov 18) M4 fix executed: menu-side Emerging now B-subject.** The
  D53 suite's M4 divergence (FlagEngine.run() menu path applied no B
  precondition) is fixed: the menu-Emerging branch now calls
  media_gate.menu_precondition(baseline_venues) — saturated entities
  (>= MENU_PRECONDITION) are event-logged as news-regime, never flagged,
  matching spec D44/D46's "ALL Emerging paths are B-subject". M4 flipped
  from divergence-documentation to an asserting regression test; suite
  re-run 35/35 PASS. **M4b recorded (NOT changed):** a saturated
  established entity with menu presence + media corroboration can still
  fire `adopting` — same family, open decision (should Adopting also be
  B-subject?); pinned in the suite as a documented observation. AGENTS.md
  CDX reclassification line: user approved in chat, but the protected-file
  write prompt timed out — left pending, not routed around.

- **D56 (Nov 18) M4b fix: Adopting is B-subject too — M4 family closed to
  spec.** The D55-recorded observation (saturated established entity with
  menu presence + media corroboration could still fire `adopting`) is
  fixed: the menu-Adopting branch now calls
  media_gate.menu_precondition(baseline_venues), matching the D44/D46
  saturation principle — saturated entities are typed news-regime
  ("already adopted"), never flagged adopting. M4b flipped to an asserting
  regression test; synthetic suite 35/35 PASS. **Menu-path regression
  suite re-pointed** (S4 fixture: ginger beer 21 baseline venues was
  saturated by the new rule → switched to highball, 4 baseline venues,
  B-open, preserving the adopt→diffuse ordering test) — ALL PASS. CDX
  reclassification line landed in AGENTS.md (with 2026-11-18 user
  approval on record). Both Emerging and Adopting menu paths now enforce
  B; Diffusing (≥2 metros) intentionally unchanged (requires corroboration
  in a second metro — spread claim, not adoption claim). No thresholds
  changed.

- **D57 (Nov 18) LLM report persistence built; temperature knob added.**
  Reports were print-to-stdout only — the GenAI surface had no store trail.
  FIX: `reports` table (week, entity, prompt_hash, model, temperature,
  max_tokens, text, status ok|error, created_at; UNIQUE week+entity —
  re-runs upsert); `Store.save_report`/`reports`; `trend_report` persists
  on success AND on failure (error text + status='error', so the trail
  keeps honest failures); `llm_call` accepts temperature (None = server
  default). `LLM_TEMPERATURE` env knob added, default 0.2 — low-temp
  restates deterministic evidence with minimal improvisation (raise via
  env for exploratory variety). VERIFIED live: amaro + highball reports
  generated at t=0.2 and persisted with hashes; LLM stated "no weekly
  evidence rows" rather than inventing figures (fidelity contract held).
  Prompt itself still inline + minimal — full prompt spec + UI display of
  persisted reports = next scope item (tabled). No thresholds changed.

- **D58 (Nov 18) Verification residue incident — synthetic week1 flags
  cleaned.** User caught that week1 flags existed in the live store before
  any week-1 capture (scheduled 2026-11-25). ROOT CAUSE: the D38/D39
  media-gate verification and D46 bluesky-gate verification ran the real
  engine against the live store using `week='week1'` as a scratch tag;
  their synthetic/deploy-test outputs (amaro emerging:media, highball
  emerging:media, highball emerging:bsky with fabricated vol30 200-vs-50
  buckets) were written as flags and never cleaned. The evidence table was
  unaffected (baseline only), so channels appeared real while flags under
  an un-captured week were synthetic — exactly the mislabeling that makes
  report output dangerous. FIX: deleted the 3 synthetic week1 flags + the
  2 LLM reports generated over them (this session's report test);
  store now holds zero week-tagged rows. GUARD: verification runs must use
  an explicit `-scratch` week tag (e.g. `verify1`), never a real capture
  tag; recorded here so the D46/D38 verification pattern is not repeated.
  Baseline evidence untouched.

- **D59 (Nov 18) Report generation gated on real captures — no report
  runs without one.** Following D58 (synthetic week1 residue), the LLM
  report path now hard-refuses any week that has not been actually
  captured: `Store.has_capture(week)` (evidence exists for a non-baseline,
  non-scratch tag) gates `trend_report`, `report_all`, and the
  `weekly_run --reports` CLI path. Baseline-only or synthetic-tag weeks
  return an explanatory notice with NO LLM call and NO persisted row.
  VERIFIED: baseline/week1/verify1/None all refused (0 LLM calls, 0 rows);
  a simulated real capture opened the gate (report generated + persisted),
  then cleaned up. Rationale: a report over baseline-only data is useless
  — it reads as a trend report while both channels and flags are absent;
  reports exist only to explain observed weekly movement. First report
  therefore lands with the real week-1 capture (2026-11-25).

- **D60 (Nov 18) Report shape: ONE weekly batch per week, not per-flag
  lines.** `report.week_report(store, week)` embeds EVERY flagged entity
  (flag + per-metro evidence vector) in a single prompt -> one LLM call ->
  one persisted row (entity='__batch__', UNIQUE week+entity upsert).
  weekly_run --reports uses the batch path; per-entity trend_report/
  report_all remain as guarded primitives for debugging. Standing output:
  one weekly artifact covering all flags. Also fixed the extraction
  contract: 9001's Qwen returns content (clean answer) AND reasoning
  (chain-of-thought); at 1500 max_tokens the reasoning budget ate the
  cap and content came back EMPTY for batch prompts (measured 0 chars at
  1500, ~1200 at 3000). FIX: default max_tokens 3000 (D57 note said
  'content null at low max_tokens' — batch prompts are the sharpest
  case) and parse content ONLY; empty content now raises -> persisted
  as status='error', never a reasoning dump. VERIFIED: batch report =
  711 chars clean prose, no thinking marker, 1 row, both entities,
  flags verbatim. Prompt-shape refinement (two-sentence summary not
  sharply honored) queued with prompt-spec design.

- **D61 (Nov 18) Report prompt: synthesis over restatement + gate
  mechanics + temp 0.4.** Three changes to week_report: (1) the prompt now
  frames the reader as an analyst who ALREADY has raw per-tone data (UI
  shows menus/bluesky/media per metro) — the LLM's job is interpretation,
  comparison, and week-level synthesis, explicitly NOT echoing counts;
  (2) new `_flag_rationale()` feeds the FLAG GATE MECHANICS into the
  prompt — two-anchor YoY ratios + emergence month (emerging:media),
  bucket deltas with ratios (emerging:bsky), B-precondition baseline_
  venues open/closed — so the report can say WHY a flag fired (flags gate
  on percentage change/delta, not mention counts); (3) LLM_TEMPERATURE
  default 0.2 -> 0.4 (synthesis latitude; evidence fidelity retained by
  the prompt contract). VERIFIED over a richer simulated week-1 (7
  evidence rows: amaro 4 metros incl. Austin, highball 3 metros, BOTH
  channel columns populated; flags with real rationales): the report
  discussed gate mechanics correctly ("two-anchor YoY ratios of
  2.13x/1.64x... rather than absolute volume", "4.0x 30-day Bluesky
  delta (200 vs. 50)", "B-menu precondition holding at baseline
  venues = 3, gate open"), compared entities by channel architecture, and
  synthesized a week-level read — no count-echoing, no inventions. Also
  raised llm_call max_tokens 3000 -> 4000 (synthesis prompts with
  rationale need the headroom; measured empty content at 3000 for the
  longer prompt, 1750 chars at 4000). First real report at week-1 capture
  (2026-11-25).

- **D62 (Nov 18) Synthetic week-1 demo moved out of the live store +
  evidence write hardened.** The D60/D61 simulated week-1 (7 evidence
  rows incl. a phantom 'Austin' metro, 2 flags, 1 batch report) sat under
  the real `week1` tag — dangerous: evidence and flags tables have NO
  unique constraints, so the real 11-25 capture would have APPENDED the
  synthetic rows alongside real data (OR REPLACE with no conflict target
  = plain insert), corrupting week-1 incidence (amaro would show a
  non-venue metro) and flag set. FIX: (1) demo exported to
  `backtest/synthetic_week1_demo_2026-11-18.json` — clearly labeled
  SYNTHETIC with full input rows, flags, and report; (2) all week1 rows
  deleted from the live store (evidence/flags/reports all 0 — pristine,
  verified); (3) `CREATE UNIQUE INDEX uq_evidence_week_metro_entity ON
  evidence(week, metro, entity)` — set_evidence's OR REPLACE now truly
  upserts, so the real week-1 capture (or any re-run) can never create
  duplicate evidence rows (probe: duplicate insert collapses to 1).
  flags/reports: reports already UNIQUE(week,entity); flags dedupe
  unchanged (flag set is naturally per-run keyed by the same weekly
  computation). Live store now holds ONLY real data: baseline evidence +
  channel baselines. First real capture 2026-11-25 starts clean.

- **D63 (Nov 18) Report prompt refined for the bar-manager reader.**
  Three changes from D61's analyst-voice synthesis: (1) GATE CLARITY —
  a GATE GLOSSARY now rides in the prompt (emerging:media two-anchor +
  floor + adjacent-months, emerging:bsky 1.5x non-overlapping-bucket
  delta, B precondition <5 venues); the instruction is to self-explain a
  gate ONCE on first mention in one plain clause, then plain references
  only — never define twice. (2) READER = BAR MANAGER/beverage director
  per spec: deep product knowledge, not a data analyst, raw per-tone
  counts already visible in their dashboard. Output is plain, concrete,
  decision-relevant ("watch whether NYC's four menus expand toward the
  five-venue threshold"), with conclusions drawn ONLY from evidence —
  no outside facts, prices, suppliers, or stocking advice. Explicit
  no-jargon rule. (3) COMPARISON GATED: no compare-and-contrast section;
  a single comparative sentence only for direct substitutes (same drink
  style, same menu slot) that informs a decision; otherwise entities
  stand alone (5 flagged items must not yield 10 pairwise analyses).
  VERIFIED against the preserved synthetic demo (scratch store only,
  live store untouched per D62): gates explained once and clearly (media
  gate '1.5x the same months of both prior years while still on fewer
  than five menus'), bar-manager voice throughout, comparison reduced to
  the 2-sentence week takeaway. Temp 0.4, max_tokens 4000 unchanged.
  **[REVIEW ITEM — carried from commit 40116d0, for later review]**
  Prompt may still draw directional demand readings ('suggests consumer
  interest is accelerating…') that go one step beyond strict evidence
  restatement. Currently judged WITHIN contract (soft 'suggests', no
  invented facts) — but flagged for a later decision: keep directional
  inference verbs, or tighten to evidence-only phrasing ('the data
  shows…'). One-line prompt change; revisit after first real week-1
  report or with the prompt-spec design pass.

- **D65 (Nov 19) Full-corpus coverage correction.** The D64 integration
  landed 111/111 bodies but the no-token venues were NOT genuine zeros —
  a class-endpoint audit (Qwen3.6-35B @ 9001, page-text reads, per user
  directive: no deterministic tools for the WHY) showed 52 venues split:
  35 WRONG_PAGE (drink menu elsewhere on site), 8 JS_RENDERED, 7
  IMAGE_MENU/PDF, 2 OTHER. Three correction passes executed:
  (1) `scripts/correction_pass.py` — resolved drink links embedded in the
  existing snapshots, fetched with browser-grade headers, multi-page;
  (2) `correction_pass_deep.py` — root fetch + full link extraction for
  still-wrong-page venues; (3) `correction_pass_pdf.py` — PDF rescue for
  download-button menus via existing toolkit (pypdf). AUDIT ARTIFACTS
  FIXED BEFORE EXECUTING: v19 (BKNY) has in-page DRINKS at offset 8957 —
  recovered not removed; v26 duplicate of v25 (shared /drinksmenu);
  v47 nav-link recoverable; v71/v77 WRONG-URL JOINS (Denver Book
  Society / NOLA hotel pages captured for LA venues) — removed; PICO
  verified text: event-menu PDF, ZERO tracked or broad beverage tokens
  (used 'gin' substring = word-boundary false positive) — removed per
  user rule. OUTCOME: 15 venues RECOVERED with real tokens (incl. 13
  Celsius via PDF rescue — would have been wrongly removed), 31 removed
  as un-coverable (JS-rendered x6, wrong-URL x3, age-gate, image-only,
  empty shells), then the 6 GENUINE ZEROS also REMOVED per user (North
  End craft-beer x3, Bannock beer/RTD, BKNY food-menu, Canlis wine-list:
  real menus outside the 24 tracked entities — but they contribute
  ONLY denominator dilution at the gates, so they exit the baseline
  entirely). Roster 111 -> 74 active (12/10/12/13/14/13). FIXED latent
  integration bug: `corpus_calibrate` filled bodies from snapshots first
  then menu_bodies via setdefault, so correction-pass bodies were
  silently ignored (recovered venues re-scanned stale wrong pages);
  menu_bodies rows now OVERRIDE snapshot bodies + UNIQUE(venue_id, week)
  index added (duplicates existed: no constraint, only PK). Re-integrated:
  74/74 bodies, 74/74 token-bearing, ZERO no-sighting venues, 0
  swapped/removed sights. B precondition re-derived on 74-roster
  (vodka 50, tequila 44, martini 33, old fashioned 31, margarita 27,
  ginger beer 28, spritz 24, mezcal 25, port 22, negroni 17, espresso
  martini 16, manhattan 15, amaro 15, paloma 14, sangria 14, tonic 12,
  moscow mule 10, absinthe 10, mojito 6, cooler 5, highball 4;
  fat-wash 0 dormant-expected). Suites: menu-path ALL PASS, synthetic
  35/35. Next: week-1 capture 2026-11-25 on the 74-venue baseline.

- **D66 (Nov 19) External-knowledge intake: `add_monitor_token.py`.**
  Design gap surfaced in conversation: the channel gates only query tokens
  already in the entities table, and discovery is menu-first (radar ->
  review -> promote) — a drink the user heard about, with no menu trail,
  can NEVER be noticed by the tool on its own. Resolution (user): let the
  human be the discovery channel. New script `scripts/add_monitor_token.py`
  is the radar-INDEPENDENT front door: refuses to clobber existing tracked
  entities (silent re-typing would change thresholds); creates a 'novel'
  entity (B precondition open, baseline_venues=0); writes the persistent
  alias file; backfills the Media Cloud YoY gate baseline (D32
  anchor-verified pull) and Bluesky vol7/vol30+prev baseline buckets under
  tag 'baseline'; logs an 'add_monitor' audit event recording provenance
  (external-knowledge intake = HYPOTHESIS, not discovery — mirror of the
  D25/D26 promotion gate discipline). The weekly capture picks the token up
  automatically (run_week reads store.entities()). Weekly token cap FIXED:
  `[:WEEKLY_TOKENS]` truncated at 24 (= old entity count) — a 25th token
  would have been silently dropped from channel pulls; slice removed, all
  entities queried every week. PROOF CASE verified live: added "whiskey
  smash" (entity_id 25, novel; aliases whiskey-smash/whisky smash); media
  series pulled 36 months (2023-01..2025-12), bluesky baselines written,
  alias file updated, audit event logged, gate_series=None (flat series —
  correct: measured at baseline, not flagged). Expected first-week behavior
  documented in the script: attention-channel picture with zero menu
  incidence; report frames it attention-only until menus corroborate.
  First real measurement: week-1 capture 2026-11-25.

- **D67 (Nov 19) PRE-REGISTERED EXPERIMENT — LLM vocabulary-proposer
  (stage 1: ubiquitous/novel split from baseline bodies).**
  Written BEFORE any outputs exist. Research question: does a semantic
  (LLM) proposer reading the frozen baseline bodies surface beverage-
  alcohol novelty that the deterministic radar (price-adjacency) cannot,
  with broad enough scope for beer/wine/spirits per the spec?
  HYPOTHESIS: yes — the LLM stream finds unpriced/lowercase/no-dash
  candidates that radar structurally cannot see, at a plausible-noise
  rate acceptable for human review.
  DESIGN: ONE LLM pass over the 74 frozen baseline bodies (menu_bodies,
  week='baseline', read-only) outputs TWO frozen lists:
    known_vocab.json  — UBIQUITOUS terms (exclusion; never-novel)
    novel_vocab.json  — non-ubiquitous beverage-alcohol terms (candidate pool)
  PRE-REGISTERED DEFINITION of ubiquitous: category-level or globally
  familiar beverage-alcohol vocabulary whose presence on a menu carries
  no trend-diffusion signal — beer styles/types; wine grapes, regions,
  styles; base-spirit categories; common mixers/modifiers; generic
  glassware/service terms; internationally familiar cocktails used as
  format names (e.g. 'daiquiri' as a style). Novel = named drinks,
  distinct cocktail builds, branded drinks, emerging style descriptors —
  anything a bar manager would call a specific drink or a new thing.
  Already-TRACKED entities (the 24 + aliases) are excluded from BOTH
  lists (they are neither vocab to add nor novel: they are tracked).
  ARMS (same bodies, tag by provenance, never filter LLM through radar):
    Arm A radar-det: monitor/radar.py extract_novel_phrases as-is
    (price-adjacency intact — its own precision mechanism AND the
    control arm; unchanged, by design).
    Arm B llm: semantic extraction, NO price rule anywhere in the stream.
  FUSION RULE: union for review = dedupe by canonical + provenance tag
  (radar-det | llm); human review is the ONLY promotion path; nothing
  touches entities/sightings/evidence — baseline stays frozen.
  METRICS (computed, then user-reviewed token-by-token): A yield, B yield,
  known_vocab size, novel_vocab size, overlap(A∩B), B-only novel count,
  B-only plausibility (user judgment), noise estimate.
  SUCCESS CRITERIA (pre-registered): (1) >= 5 B-only novel candidates
  that radar structurally cannot surface (unpriced/lowercase/no-dash);
  (2) known_vocab captures the obvious ubiquitous set (IPA, lager,
  chardonnay, cabernet, prosecco, bourbon, rum, vodka-as-category, tonic,
  bitters, etc.) with <= 10% junk/miss judged at review; (3) B novel list
  noise (non-beverage or non-entities) <= 40% by human count. All three
  met + user acceptance => promote pipeline design (stage 2); else keep
  deterministic-only with the negative result logged.
  CONSTRAINTS: no new pulls (bodies only); baseline untouched; live store
  read-only; 9001 (not 9000); bounded LLM calls (~4 venues/batch).

## D69 (2026-11-19) — MVP reorientation: full decision surface (one combined entry)

Direction (user): ground the submission as a minimum viable product; capture
cadence weekly → on-demand (dropdown of cadence options = future work, noted
in spec only); dismiss the alias-as-elimination concept in favor of a
partitioned reference; keep the alias list for canonical matching with no
forward suppression power; 4-path intake; removal with retention.

1. CAPTURE CADENCE: weekly_run.py moves to on-demand invocation (run with a
   tag when the operator decides). D44 Wednesday-weekly succession documented
   as superseded; cadence selection UI = future work. Reports gate (D59
   has_capture) unchanged — keyed on "real capture exists for the tag".
2. ALIAS LIST ROLE: retained for canonical word-boundary matching (keeps the
   D64/D65 baseline valid — same matcher forward/backward, no re-calibration).
   It has ZERO suppression power on forward monitoring: the radar pass no
   longer receives known-set exclusion — candidates float alias-blind. The
   alias list informs the LLM classification only (hits-only annotations).
3. PARTITION INVARIANT: the known set is a partition — a token lives in
   exactly one of {tracked, vocabulary}. tracked = gates apply (25 today).
   vocabulary = never tracked, recognized as known. promote: →tracked.
   dismiss: tracked → vocabulary.<category> with audit event; canonical
   moves only (aliases stay archived in the retained row); history retained
   (text-linked tables — no orphans, nothing deleted).
4. VOCABULARY REFERENCE (built from D67 output, reviewed 2026-11-19):
   one-level nesting under spec-scope categories beer/wine/spirits/
   cocktail_formats/low_abv_aperitif/mixers_ingredients/brands/
   menu_chrome_service/menu_descriptor_noise/non_alcoholic_out_of_scope.
   NA category KEPT FOR RECOGNITION (never tracked) so the LLM recognizes
   out-of-scope items as not-novel. 191 terms; worksheet
   scripts/d67_2026-11-19/review_worksheet_vocab.csv (action/reviewer_note
   stamped per edit). Removed terms are tombstoned (recognized as
   removed-by-review, never re-floated as novel) — D69 decision 5.
5. DEPTH-AWARE CLASSIFICATION (option 3): annotation = family hit only
   (containment). The LLM gate prompt carries one explicit rule:
   a candidate narrower than a known member = sub-category EMERGENCE
   candidate → escalate to human review; brand + known member = brand
   instance (category: brands); candidate equal to a known member =
   category vocabulary. Sub-styles therefore graduate both directions
   (emerge → track → demote to vocabulary member on saturation).
6. KNOWN-MEMBER GRADUATION HEURISTIC (D69 decision 3): a vocabulary member
   passes forward as a candidate only on NEW incidence — first appearance on
   a venue's menu since the prior capture, in bodies that changed — across
   >= 3 venues in one capture, OR >= 2 venues across two consecutive
   captures (N=3 pre-registered). Menu-change-driven: presence on unchanged
   menus is background, never a candidate trigger.
7. BOUNDED REVIEW BATCH: K=15 candidates per capture, M=5 floor guaranteed
   to the no-alias-hit pool; ranking = beverage-cue priority x metro spread;
   deduped against already-reviewed. (Pre-registered D69.)
8. INTAKE PATHS (4): deterministic radar float → LLM elevation (classifies
   + novelty-gate, BEFORE human review) → human review/promotion gate → user
   manual add (add_monitor_token.py, D66). LLM NEVER creates entities
   unilaterally; discovery remains menu-anchored; channel gates stay
   checkers on the tracked set (no channel-side discovery).
9. RETIRE PATH: soft retired_at + active-only filter on store.entities()
   (one migration, one filter covers all consumers); dismiss audit event
   (source, category, note). Evidence/sightings/reports retained; no review
   surface required for retired trends (user waives).
10. EXPERIMENT RESULT RECORDED (D67): LLM-as-proposer tested off-spec —
    negative for meaningful novelty (244 B-only = brands/descriptors;
    rejected by user judgment). Spec's actual LLM role (novelty gate per
    §6 "unknown to the LLM") is the elevation classifier in (8); D69
    builds THAT, not the proposer. known_vocab (144) re-rolled as the
    reference in (4) — it is review context, never gate authority.
11. BOUNDED COUNT: watched-trend set stays small (25 now; pre-registered
    cap enforced in ingest token list; D66 truncation fix already applied).

MAPPED: D66 add_monitor_token (manual intake) + D67 experiment + this entry
form one continuous decision surface; spec amendments recorded separately
(commit xx — see spec diff).

## D69-implementation (2026-11-19) — D69 decision surface built (tasks 1–10)

1. **Retire path** (`monitor/store.py`): `entities.retired_at` column (SCHEMA +
   `_migrate()` for existing DBs), `entities(active_only=True)` default filter —
   covers all 10 consumers (gates, ingest, calibrate, baseline_channels);
   `retire_entity()` soft-retire + `dismiss` audit event; CLI
   `scripts/retire_trend.py` (writes canonical → vocabulary.<category>,
   retaining all history — text-linked, nothing orphans).
2. **Radar alias-blind** (`monitor/ingest.py`): radar pass now floats with an
   empty known-set — no tracked alias suppresses a candidate (D69). Noise is
   bounded by the K=15/M=5 batch, never by suppression. radar.py docstring
   updated to match.
3. **Vocabulary reference** (`scripts/vocabulary.json`, emitted by
   `scripts/emit_vocabulary.py` from the reviewed D67 worksheet): partition
   shape — tracked 25 / vocabulary 187 (10 categories) / tombstones 4.
   Tracked-precedence dedupe; NA kept for recognition (never tracked).
4. **review batch** (`monitor/review_batch.py`): K=15/M=5 selector —
   aggregate-by-token, beverage-cue × metro-spread × count ranking, no-hit
   floor enforced by SWAP (minimum, not takeover); word-boundary hit
   detection (substring ghosts 'gin' in 'ginger', 'rum' in 'crumble' are
   excluded — the recurring port-substring bug class, now centralized).
5. **LLM elevation** (`scripts/llm_elevate.py`): bounded batch → one 9001
   call with hits-only annotations (word-boundary) → 6-class classification
   + novelty gate → `novel_elevation` rows. LLM never creates entities.
   Verified 15/15 classifications sensible (ramen→out_of_scope,
   lagerado→brand_instance, baja bloody mary→sub_category_emergence,
   'ginger ease the day'→real_drink/known-to-world=no = strongest signal).
6. **N=3 graduation** (`scripts/graduate_vocab.py`): vocabulary member →
   candidate only on NEW incidence (first appearance in a CHANGED body vs
   prior capture, sha256-diff) ≥3 venues one capture / ≥2 consec. Verified
   on scratch store. (Consec-capture branch approximated with cur/prev
   weeks — documented in script.)
7. **Backlog disposition**: 575/1,145 unreviewed food/chrome candidates
   archived (reviewed=1 + audit event 'backlog archive'); remaining 570 flow
   through the bounded batch over future captures. Total novel_tokens 1,220
   → 570 unreviewed.
8. **WEEKLY_TOKENS cap resolved**: the cap IS the watched set (promotion
   gate + active-only filter = fence); config comment updated (no slice).
9. **Spec alignment**: §3.3 cadence → on-demand (D69); §3.4 'weekly cron' →
   per-capture; scope envelope weekly → on-demand; operational note alias
   pre-filter language removed (vocabulary informs via annotations only,
   never suppresses detection).
10. **Suites**: synthetic 35/35 PASS + menu-path ALL PASS after all changes.

## D69-afters (2026-11-19) — the two documented follow-ups, built + verified

1. **True N_CONSEC compounding in `scripts/graduate_vocab.py`**: the
   consecutive-capture limb was approximated (>=2 venues in one run's
   changed set). Now `graduation_state` (member, week, venues) persists each
   capture's new-incidence venue set; the next run unions the current
   capture's venues with the prior capture's recorded set — implementing the
   real ">=2 venues across two consecutive captures" rule. Sequence verified
   on scratch: 1 venue in capA + 1 in capB -> union {1,2} -> GRADUATE.
   Slow-burn emergence (a style creeping one venue per capture) now fires.
2. **Parse-and-verify in `scripts/llm_elevate.py`**: after classification,
   the parser echo-checks that every batch token received exactly one row.
   Missing tokens get an honest `parse_error` elevation row + `error` audit
   event (a dropped candidate can no longer vanish silently into unreviewed
   limbo); duplicate classifications keep the first + `warn` event.
   Verified on scratch: 3-token batch, 2-token response + 1 dup ->
   'bud light' flagged missing, duplicate dropped.

## D70 (2026-11-20) — baseline prevalence for the expanded vocabulary + heuristic amendment

1. MEASUREMENT PASS (`scripts/vocab_baseline_counts.py`): read-only scan of
   the FROZEN 74 baseline bodies with the expanded matcher — tracked
   entities via the MERGED alias map (seed + file + entities columns, the
   same source corpus_calibrate and the weekly ingest use), vocabulary via
   canonical word-boundary hits. Output `scripts/vocab_baseline.json`
   {tracked, vocabulary, corpus_size=74}. NOT a re-baseline: tracked counts
   must equal the freeze on every entity (regression gate, fails-closed —
   nothing written on mismatch). VERIFIED: 25/25 tracked match the freeze
   exactly; moscow mule 10/10 (caught a source-of-truth bug in the first
   attempt — entities-column-only aliases under-matched; the merged map is
   canonical). 191 vocabulary terms measured; 60 rare/absent (<=2 venues).
2. HEURISTIC AMENDMENT (supersedes the bare D69 N=3): a vocabulary member
   graduates ONLY IF (a) the D69 new-incidence test passes AND (b) the
   baseline-prevalence gate passes — member was rare/absent at baseline
   (<=2/74) OR its new incidence EXCEEDS its baseline prevalence
   (BASELINE_RARE_MAX=2, graduate_vocab.py). Rationale: a style on 40/74
   menus at baseline re-graduating on unrelated menu edits is menu churn,
   not emergence. VERIFIED both branches on scratch: hazy ipa (baseline
   40/74, 3 new) BLOCKED; cold ipa (baseline 0, 3 new) GRADUATES.
3. ANNOTATION ENRICHMENT (llm_elevate.py): hits-only annotations now carry
   frozen prevalence — "hazy ipa → beer (14/74 baseline)" — so the LLM
   classifies with ubiquity context, not just family membership.
4. SPELLED OUT WHY THE FIX WAS THE RIGHT ONE: the measurement pass exposed
   that the entities-column alias set alone under-matches the freeze; the
   merged map (seed + file + DB) is the single source of truth the freeze
   and weekly scanner already shared. emit_vocabulary.py updated to emit the
   merged aliases so vocabulary.json's tracked section IS the matcher truth.
5. MATERIALS UPDATED: spec §11 clause 6 (amended heuristic + baseline file),
   AGENTS.md runbook + discovery-flow step 6, DECISIONS (this entry),
   scripts/vocabulary.json (merged-tracked rebuild), vocab_baseline.json.

## D70-alignment (2026-11-20) — spec alignment audit: 10 sites amended

User-requested audit of the spec's language against the shipped code after
D66-D70. Result: 0 code changes needed (all gate thresholds verified exact:
B<5, max(2,3x prior), two-anchor YoY max(5,0.1xpeak), bsky max(2,1.5x),
SATURATING_FRAC); 10 spec sites amended (all language-only):

1. §5 entity-resolution paragraph: 'every mention resolved by the LLM'
   (pre-A2 relic) -> deterministic word-boundary matching vs the
   tracked ∪ vocabulary reference; LLM = elevation gate + report only.
2. §5 Adopting row: Wayback pre-baseline evidence REMOVED as a
   corroboration path (CDX reconstruction-only per D53/D54;
   corroboration() counts bluesky+media only - verified in code).
3. §3.4 media framing: 'never lead-alone' (contradicted by attention-led
   emerging:media candidates, C1) -> candidates can be attention-led but
   flag PROMOTION requires menu evidence + D30 corroboration (D37).
4. §6 Novel triple-check: Wayback/CDX removed from the live long-horizon
   leg (Media Cloud archive + LLM world knowledge remain).
5. §7 phase plan + §10 risk table: 'weekly ingestion (cron)' / 'weekly
   cadence' -> on-demand (D69). §1/§3.8 'weekly' language annotated.
6. §4 Media Cloud row: 'alias pre-filter' removed (D69 alias-blind;
   menu is the relevance filter, D47 deferral cited).
7. §8 roles: 'LLM pipeline: extraction, entity resolution' (pre-A2) ->
   elevation gate + reports; deterministic extraction noted.
8. §5 line 85: radar terminology collision resolved (sightings log vs
   radar.py novel-phrase extractor - both distinct, documented).
9. §6 C3: seeded count 23 -> 25 (whiskey smash, D66 manual add).
10. §9 resolution log extended (2026-11-19 D65/D69 + 2026-11-20 D70).

Method note: audit was code-grounded - every spec number checked against
the live implementation (gates, schemas, corroboration(), entities()
count) before amending; amendments carry dated [alignment] markers.

## D71 (2026-11-20) — on-demand language purge + UI state navigation (branch capture-state-ui)

User directive: the weekly cadence is deprecated (D69); any language around
capture states and the documents called upon to produce them must reflect the
departure. New branch `capture-state-ui` for the work.

1. **Entry point renamed weekly_run.py -> capture_run.py** (and
   scripts/run_weekly.sh -> scripts/run_capture.sh) — the name itself asserted
   a weekly cadence. The shim no longer auto-derives a week counter; it takes
   the tag as an argument (true on-demand). AGENTS.md runbook, spec §3.3/§11,
   and SYSTEM_AT_A_GLANCE.md updated to the new names.
2. **REG RESSION FIX (D66, incomplete): the [:WEEKLY_TOKENS] slice still lived
   INSIDE pull_bluesky_counts (ingest.py:194) and pull_media_counts
   (ingest.py:270) after the D66 fix landed at the CALLER (line 310).** With
   25 entities, whiskey smash (entity 25) was silently dropped from every
   Bluesky and Media Cloud pull — the exact truncation D66 claimed to remove.
   Slices removed at both sites + baseline_channels.py; cfg.WEEKLY_TOKENS
   decommissioned (no consumers remain); config comment rewritten. Verified:
   no cfg.WEEKLY_TOKENS references in code. D69's intent — "the cap IS the
   watched set (promotion gate + active-only filter), NOT a slice" — is now
   actually true in code.
3. **Weekly language purged across the machinery**: ingest/store/textmatch/
   events/baseline_channels/media_gate docstrings (fold_weekly ->
   fold_capture), report.py (LLM prompt now "ONE report per capture",
   BATCH_ENTITY comment, evidence-empty text), capture_run.py log lines,
   WEEK_START marked LEGACY (nothing schedules against it).
3b. **D71 FOLLOW-UP (operator correction): capture cadence is NOT
    baseline > week1 > week2.** Tags are whatever the operator sets as
    they work (a date, a run number, an arbitrary label) — there is no
    implied sequence. Three ordering hazards fixed to be tag-agnostic:
    (a) snapshot.py CLI dropped choices=['baseline','week1','week2']
    (any tag accepted); (b) menu prior-count (flags.py) now orders by
    evidence id (capture order) with week != exclusion instead of
    lexical `week < ?` string comparison which assumed
    baseline<week1<week2; (c) Bluesky vol7 axis orders by pulled_at,
    not tag string. app.py evidence_weeks_ordered() groups by evidence
    id (insertion = capture sequence). Any future code MUST order
    captures by timestamp or id — NEVER by the tag string.
4. **UI state navigation (the requested update):** app.py now exposes a
   top-level "Capture state (checkpoint)" dropdown derived from
   store.snapshot_tags() (never hardcoded), and rebinds Flags / Opportunity
   gap / Trend report / Events / Novel candidates to the chosen checkpoint
   — so a grader can move baseline -> week1 -> week2 and see each state
   render. Initial render loads the latest state; Events/Novel tag filters
   source from the same list. UI Output Contract Rule 1 extended with the
   state-navigation requirement (noted "for group member consideration").
5. Both suites (synthetic 35/35 + menu-path ALL PASS) must stay green; sweep
   at 107 (accepted class) before any push.

## D72 (2026-11-21) — review-queue and capture hardening

User rulings this session (all implemented on branch `flag-drill-app`):

1. **Review queue is HARD-capped, parallel to the watched set.**
   `REVIEW_QUEUE_CAP = WATCHED_SET_CAP` (=25) by construction: the pipeline
   never holds more unreviewed candidates than it is allowed to watch.
   Originally picked as 150, corrected — user: "these should be parallel."
   At cap, radar floats are REFUSED (`queue_full`); the batch bound
   (K=15/M=5) throttles per-capture float volume; the queue cap bounds
   accumulated stock across captures. Only human review unbounds it.
2. **Captures are precondition-gated** (`capture_guard` in controls.py,
   distinct exit codes): exit 3 = fewer active watched tokens than
   `CAPTURE_MIN_TOKENS` (hollow capture — zero tokens -> zero evidence ->
   no report); exit 4 = review queue NOT EMPTY (must be cleared first —
   see D80: the queue must be empty, not merely under cap). Both write
   events-log entries AND render a distinct at-attempt UI error.
3. **The 570-row backlog had to be cleared before any capture could run.**
   Disposition (below) resolved it; queue is 0; guard now passes.
4. These hardenings reverse the earlier pinned note that the queue was
   unbounded by design (D69): the human gate remains the promotion bound,
   but the QUEUE storage is now bounded like the watched set.

## D73 (2026-11-21) — review-path rulings: three actions, tombstone dismiss,
   Codex classification, curated-vs-guard refs

1. **The review tab has THREE actions, not two** (mockup MUST render all):
   **Promote -> tracked set** (C2, the only discovery->detection path),
   **Add to vocab -> reference vocabulary** (C6b, NEW: files a recognized
   established entity under vocabulary.<category> WITHOUT promoting; distinct
   `vocab_add` audit event — the vocabulary-build path that removes the mass
   curation burden), **Dismiss -> TOMBSTONE** (C3 — see #2).
2. **Dismiss = TOMBSTONE method, not vocabulary** (user ruling). The three
   destinations are now semantically distinct: tracked (promote), reference
   vocabulary (vocab-add), tombstones (dismiss = recognized, not novel,
   never re-presented). `_tombstone_add` writes {term, category, note};
   `dismiss_candidate` no longer touches the vocabulary buckets.
3. **The tombstone is AUTHORITATIVE for re-presentation**: the float guard
   (`store.add_novel_token`) now consults the tombstones list, so a
   dismissed token is refused even if its novel_tokens row is pruned later.
   Both dismissed AND vocab-added tokens are protected from re-review
   (reviewed-flag; tombstones additionally survive row deletion). Known
   limit: exact-string matching (case-insensitive); variant spellings can
   re-float as NEW tokens.
4. **Backlog disposition** (566 rows / 550 distinct): user kept 4 (Pils,
   Skinny Rita, Cava Brut, Tempranillo) -> vocab_add under beer /
   cocktail_formats / wine; classification via the INTEGRATED CODEX
   SUBSCRIPTION (`hermes -z` one-shot, openai-codex provider, gpt-reserve
   model — the shared 9001 endpoint was flaky; brands-and-junk rubric
   dismissed brands automatically); 519 tombstones backfilled for the
   cleared tokens (no-tombstone clear was a miss — the class verdicts
   survived in scripts/backlog_classified.json; 521 eligible minus 2
   already tombstoned from the worksheet).
5. **Curated-vs-guard reference SPLIT** (today): the LLM gate's annotation
   refs (review_batch load_reference, llm_elevate enumerate_reference) are
   curated — vocabulary + tracked only. Tombstone checking lives ONLY in
   the float guard. Reason: tombstoned tokens can never arrive in the
   batch, so including them grew the per-candidate scan per dismissal and
   injected short-word tombstone noise into gate annotations. Verified:
   zero overlap; Absinthe Rinse is legitimately both tracked-alias and
   tombstoned (known via alias, float-refused via tombstone).
6. **vocab-append schema fix**: `_vocab_append` / `_tombstone_add` write
   the CANONICAL nested structure (vocabulary.<category>, tombstones list)
   — an earlier bug wrote top-level category arrays, drifting from
   emit_vocabulary.py's schema; caught when placing the 4 keeps.

## D74 (2026-11-21) — orchestration seam instrumentation + exit-code contract

1. **Every module boundary in the capture run is fault-isolated.**
   `capture_run.py` wraps each stage in try/except: a failure is logged to
   the events log (never a bare traceback) and the run either aborts where
   downstream evidence would be poisoned, or continues but completes as
   INCOMPLETE. Rationale: before D74, an exception inside any stage
   (flags, gates, snapshot) propagated out of main() with NO events row and
   left a half-state — evidence committed, `has_capture` True, zero flag
   rows — that a later --reports run would silently misread.
2. **Stage classes.** FATAL = ingest (menus/evidence are the substrate;
   partial fetch poisons every downstream read) and flags engine +
   media/bluesky gates (the capture's entire purpose; evidence without
   flags is unusable). NON-FATAL = novel-context, reports, snapshot (their
   inputs exist even if they die; evidence written must survive).
3. **Exit-code contract (the canonical table — interpretable from the
   events log alone, no external reference needed):**

   | code | meaning | where raised |
   |------|---------|--------------|
   | 3 | REFUSED: fewer active watched tokens than CAPTURE_MIN_TOKENS (hollow capture) | capture_guard, D71 |
   | 4 | REFUSED: review queue at/over REVIEW_QUEUE_CAP (must be cleared first) | capture_guard, D71 |
   | 20 | FATAL: ingest stage failed — abort, nothing downstream is meaningful | _stage(ingest) |
   | 21 | FATAL: flags/gates stage failed — evidence written but no flags; run aborted | _stage(flags/media-gate/bluesky-gate) |
   | 22 | INCOMPLETE: one or more non-fatal stages (novel-context/reports/snapshot) failed; evidence retained; INCOMPLETE summary names the stages | final check |

   Every seam error row carries the code in its message
   (`'<stage> FAILED (exit N)'`), so the events table and the process exit
   code agree without consulting source or docs. Guard codes 3/4 were
   already self-describing (REFUSED + reason in message); 20/21/22 now are
   too. Docs decision (2026-11-21): the events log is the interpretable
   surface; external documentation is the fallback, not the requirement.

## D75 (2026-11-21) — novel promotion is baseline-VERIFIED (freq=0, not assumed)

1. **User ruling:** promoting a genuinely novel token means it must NOT
   appear in the previous baseline documentation; `baseline_freq` is then
   **0 — a verified zero, not an assumed one**. A token present in the
   frozen baseline is NOT genuinely novel (it predates the freeze); `novel`
   state is a false claim (D70: "never manufacture a false novelty claim").
2. **Gate (both promotion paths + CLI):** `baseline_presence()` scans the
   frozen 74 baseline bodies (alias-expanded matcher, caller aliases MERGED
   with the canonical's merged-map aliases — the D70 source of truth;
   caller-alias-only under-matches, e.g. moscow mule 8/74 vs freeze
   10/74). Novel + present-at-baseline => REFUSED with the measured count
   ("promote as established with baseline_freq=n/74"); novel + absent =>
   `baseline_freq=0` recorded. `established` still requires a freq.
3. **B-count gates now honest:** a promoted token enters the tracked set
   with verified baseline presence — media gate precondition reads the true
   B (0 for genuinely novel, free to emit), and the adopting B-subject
   gate is no longer accidentally B-blind.
4. **Seed guard (incident 2026-11-21):** `monitor.seed.py` had NO argparse
   — any invocation (`--help` included) re-ran `seed_store()` and silently
   re-inserted the ENTIRE pre-D65 roster as active (109 venues found live,
   corrupting the baseline premise: resolve_baseline_bodies 182 vs 74;
   likely trigger: an agentic Codex one-shot ran it while 'exploring' the
   repo during the backlog classification). Fix: seed requires an explicit
   `--seed` flag; help/no-arg refuse. Store repaired; 8 test-junk alias
   keys also purged from data/aliases.json.

## D76 (2026-11-21) — concurrent channel ingestion: considered, OUT OF SCOPE (for now)

1. **Question:** should menu / Bluesky / Media Cloud pulls run CONCURRENTLY
   (channels in parallel with the menu fetch) instead of sequentially?
   Sequential today: menus (~2-5 min over ~90-110 fetches) then Bluesky
   (~3-4 min) then Media Cloud pacing floor (~13-14 min at 32s x 25
   tokens) -> ~20-25 min per capture-to-report cycle. Parallel would cut
   that to roughly max(menus, bluesky, media) + evidence/flags ~= 13-16
   min (a ~30-40% wall-clock win).
2. **Why it's architecturally sound in principle:** the three channels
   write DISJOINT tables (menu_bodies + menu sightings vs channel_baselines
   + bluesky sightings vs media sightings); write_evidence is the ONLY join
   point and consumes RESULTS (the returned count dicts), not live rows —
   so three threads that JOIN before write_evidence have no cross-channel
   dependency. Sleep patterns differ (0.4s / 1.5s / 32s) so no thundering
   herd. Media Cloud's 2 req/min pacing stays serial WITHIN its own thread
   either way (it is a quota, not a CPU bound) — parallelism does not
   touch it.
3. **Three concrete implementation caveats (why it is NOT ~15 lines):**
   a. SQLite thread mode: store.py connect() uses the default single
      connection — concurrent writes from one shared Store raise
      ProgrammingError. Needs per-thread Store connections + WAL +
      busy_timeout, or a write lock that eats the win at write bounds.
   b. events module is a global singleton (events.bind sets one _store);
      concurrent events.* from three threads need a mutex or per-thread
      binding.
   c. Commit granularity: channel pulls write per-token
      (set_channel_baseline / add_sighting), so under concurrency the
      locking windows are frequent — survivable with WAL + busy_timeout,
      not without.
   Plus new failure modes the sequential version lacks: lock timeouts,
   thread lifecycle, partial-write-on-exception (the D74 seam must catch
   per-thread exceptions and report them as stage failures).
4. **DECISION: OUT OF SCOPE for now.** Rationale: a ~13-16 vs ~20-25 min
   capture cycle is not a binding constraint at this stage (on-demand
   cadence, D69; no schedule pressure); the change adds real concurrency
   surface (SQLite threading, events singleton, per-thread failure
   handling) for a wall-clock win on a process that runs when the operator
   decides to run it. Corrected scope record: the earlier '~15 lines'
   estimate was wrong — honest build is ~35-50 lines + hardening.
5. **What IS in scope instead** (composes with the capture console + smoke
   staging): capture diagnostics keep the sequential pipeline; the status
   bar / staged ETA (§6, origin/UI) reports live progress over D74 stage
   events; --smoke staging copies the store. If a future constraint
   appears (e.g., timed cadence, quota pressure on the operator's time),
   this decision is the template for reopening — the dependency map and
   caveats above are the pre-registered design.

## D77 (2026-11-21) — vocabulary members reach review ONLY via the graduation gate

1. **User ruling:** the graduation gate (N=3 single / N=2 consecutive +
   D70 baseline-prevalence) is the ONLY path a vocabulary member takes to
   review. Before D77 a vocab member had TWO routes — the gated one
   (graduation) AND the ungated one (radar float: whatever priced phrase
   happened to appear near a price marker). The ungated route made a
   KNOWN term flow through the novelty pipeline (LLM annotates it
   '→ beer (4/74)', novelty gate says known-to-world), consuming bounded
   batch slots and reviewer attention for a decision graduation exists
   to gate.
2. **Wiring:** `graduate_vocab.py` now floats each graduate into
   `novel_tokens` with the gate verdict in the note ('graduated vocab
   member — <kind>, N venues, baseline X/74'). Standard guards apply:
   reviewed-dup, tombstone refusal (a dismissed member never re-floats,
   D71), queue-cap (graduate held + warn event — never silent). The
   reviewer remains the binding constraint.
3. **Negation:** the ingest radar no longer floats vocabulary members
   (`scan_menu` skips candidates that word-boundary-hit the vocab set).
   SCOPE: D69 alias-blindness about TRACKED entities is UNTOUCHED — this
   excludes only the known-vocabulary class, which now has its own gate.
   Variant discovery of unknown things remains un-suppressed.
4. **Batch priority:** `select_batch` treats graduates as a
   review-priority class — guaranteed presence in the K batch by
   evicting lowest-ranked non-graduate, non-floor entries; graduates
   NEVER displace the M no-hit floor (novel discovery stays protected).
   Fixed along the way: a `str.startswith('')` gotcha (any string
   startswith the empty string, so the graduate-note merge never fired
   — checks now use membership of the graduate prefix on the agg entry).
5. **Queue contents are now two kinds, one path each:** genuinely-novel
   radar candidates (ungated float, ranked by cue x spread) and GATED
   graduated vocab members (gate verdict on the row). Double-path for
   vocab is closed; elevation sees the graduate's verdict in the note.
6. **OPEN WATCH ITEM — queue-cap lift may be needed (noted 2026-11-21).**
   D77 changes the queue's arrival dynamics: graduation can now produce
   BURST arrivals (many members passing the gate in one capture), and each
   graduate competes for the same bounded `REVIEW_QUEUE_CAP` (25, parallel
   to the watched set per D71) with ongoing radar floats. If a real
   capture shows gate-bursts colliding with the cap, the queue-full
   guard will hold graduates out ("graduate held until review drains" —
   warn event, D77) — correct but possibly operationally tight. That is
   the trigger to reconsider: the cap's parallelism was a D71 choice, not
   a law; lifting it (e.g. cap = watched-set + one graduation-burst
   headroom) stays on the table IF the first real captures demonstrate
   the collision. Noted here so the decision is visible to the group and
   not rediscovered under pressure. **D80 update (2026-11-21):** with
   capture demanding an EMPTY queue, an unreviewed graduation burst now
   blocks the next capture outright — the binding constraint is review
   throughput, and the cap value is secondary.
 
## D79 (2026-11-21) — one capture at a time: in-flight lock + UI grey-out

1. **User mandate:** block a capture request while a capture is being
   processed — grey out the capture button during processing. The C1
   capture trigger did not exist in the shipped app (audit: 'none'); the
   build is trigger + lock + grey-out together.
2. **Mechanism — a FILE lock, not a DB flag** (`data/capture.inflight`,
   pid+tag+started_at): the store can be locked/rolled back by a crashed
   run; the lock file must survive so the NEXT invocation detects a stale
   run. Liveness = PID check: a live pid refuses the second capture
   (exit 23, distinct from guard 3/4 and D74 stage 20/21/22); a dead pid
   is stale and replaced on next acquire. release() never clobbers a
   FOREIGN live lock.
3. **Guard ordering:** acquire AFTER the pre-capture guard — a REFUSED run
   never leaves a lock; release in a finally covering every exit path
   (success, fatal stage, incomplete, exception).
4. **UI:** the capture button greys out (interactive=False, 'in progress')
   while the lock is held — whether the capture was started from the UI
   OR the CLI, because the app reads the lock, not its own state. The
   trigger launches capture_run.py as a subprocess with a per-tag log
   under data/ (the log is the future §6 console's tail source). Refusals
   render distinctly at attempt time (already in flight / guard fail).
5. **Exit-code table addition:** 23 = capture already in flight.

## D80 (2026-11-21) — capture requires an EMPTY review queue

User ruling (correction to the D72 cap semantics): **the review queue must
be empty before a new capture can begin.** Not merely under
`REVIEW_QUEUE_CAP` — empty.

**Change:** `monitor/controls.py` `capture_guard` refuses a capture when
ANY unreviewed `novel_tokens` row exists (exit 4, message
"review queue NOT EMPTY (N unreviewed) … BEFORE capturing (D80)").
The `REVIEW_QUEUE_CAP` bound remains for queue GROWTH (radar floats and
token adds at cap are still refused — D72/D71-hardening) — the cap no
longer governs capture admission.

**Why:** the reviewer is the binding gate on every capture, not just the
25th candidate. A dirty queue at capture time means radar floats that
round never get reviewed before the next evidence cycle; the queue was
cumulative across captures (no per-capture reset), so "under cap" was a
soft gate that let unbounded backlog ride under the radar. Empty-queue
forces the human loop into every cycle: capture -> review to zero ->
capture again. (Queue is 0/25 now; guard passes at head of this change.)

**Semantics kept:** exit CODE 4 unchanged (review-queue refusal), meaning
tightened from "queue full" to "queue not empty"; D74 table updated
above. Precondition 1 (CAPTURE_MIN_TOKENS, exit 3) unchanged.

**Impact on D77 watch item (§6):** graduation bursts still float into the
queue; with empty-queue admission, a burst that is not reviewed before the
next capture now BLOCKS that capture (previously it blocked only at cap).
This raises the stakes on the documented queue-cap-lift consideration —
but the binding constraint is now review throughput, not the cap value.

## D81 (2026-11-21) — case-insensitive radar + reference matching (D77 gap fix)

User ruling: radar extraction and vocabulary/reference matching must be
CASE-INSENSITIVE.

**Found during D77 gap-closure verification** (cherry-picking the D77
code onto orchestration-error-system exposed it; the defect exists on
flag-drill-app too — its D77 verification used lowercase canned menus):

**Branch status (record only, 2026-11-21):** `flag-drill-app` is
superseded / FROZEN — no new work; content fully absorbed into
`orchestration-error-system` (D72–D77 carried by cherry-pick + manual
DECISIONS insertion, verified content-identical at tip). Historical
record only; the living branches are `orchestration-error-system` (PR #2)
and `report-context-access` (PR #3).

1. **Extraction was capital-gated.** PHRASE_NEAR_PRICE / PHRASE_SPACED_PRICE
   required each word to start [A-Z]. All-lowercase menus (design-forward
   venues) extracted ZERO candidates — a discovery hole, and incoherent
   with the filter block, which already lowercases internally.
2. **word_boundary_hits was lowercase-only.** The compiled pattern
   ((?<![a-z])term(?![a-z])) never matched UPPERCASE or Title-Case input,
   so the D77 vocabulary skip did NOT fire on all-caps menu lines
   ('ROTATING DRAFT' floated despite being vocabulary). The single-path
   design (D77) was not enforced in production casing, and the
   review_batch annotation path (raw tokens) had the same miss.

**Change (both branches):**
- radar.py extraction patterns: [A-Z] first-letter requirement relaxed to
  [A-Za-z] (price-adjacency is the menu-item signal; casing was a proxy).
- review_batch.py word_boundary_hits: patterns compiled with
  re.IGNORECASE. Zero-regression for pre-lowercased callers
  (llm_elevate candidate.lower(), vocab_baseline_counts body.lower(),
  graduate_vocab cb_low) — verified: D70 regression identical
  (25/25 freeze, 714 terms).

**Scope kept:** the radar filter block (CHROME / LEAD_STOP / JUNK_WORD /
len<2) already lowercases internally and is unchanged; tombstone guard
was already case-insensitive (D73). D69 alias-blindness for tracked
entities untouched — tracked names still float as bounded, annotatable
noise. Flowchart wording "Unmatched capitalized phrases" is now stale →
folded into FLOWCHART_AMENDMENTS Amendment 7/8 proposal (the research lead applies).

## D82 (2026-11-21) — Opportunity gap deprecated: app tab removed, spec + contract struck

Group decision (UI branch `8e65c14`, 2026-11-21 "agreed surface,
out-of-scope views"): **Opportunity Gaps view is OUT** — "illustrative
mockup content, not shipped outputs; do not design or build." The
engine cannot fill it: `opportunity_gap()` read evidence rows, and
evidence rows exist only for entities with ≥1 menu sighting (NEG-E11),
so the core gap case (attention rising, zero supply) never renders.

**Ruled (2026-11-21):** implement the decision in code + docs. Changes:

1. **app.py:** `opportunity_gap()` helper removed; the `Opportunity gap`
   tab removed; `_init_gaps`, `gap_md/gap_df` outputs, and the
   `rebind_all` gap path (computation, header, return slot, `st_outs`
   entry) all stripped. 5 tabs remain: Flags / Trend report / Events /
   Novel candidates / Watched set (+ capture controls). Verified: app
   imports clean; zero gap references in module.
2. **updated_spec11.12.md:** §1 outputs (supply/demand opportunity gap
   struck), §2 output table row struck with rationale, §9 dashboard
   list amended — each with a dated D82 marker; resolution-log item
   added.
3. **UI_OUTPUT_CONTRACT.md:** the computed-definition row struck; the
   rule-2 rebind list no longer names the tab.

**Rationale:** the decision was pinned but never implemented — the
shipped app still rendered the tab and the spec/contract still listed
the output. A rendered-but-unfillable surface is worse than none
(honest-empty vs fake-empty); the group rule made the tab a contract
violation. Striking is not data loss: nothing was computed or stored
for it (helper was read-only over evidence).

**Note:** `docs/NEGATIVE_TESTS.md` (external draft, 77fadf1) still
carries NEG-E11 + an implementation note referencing `app.py`
`opportunity_gap`; out of scope per the standing "ignore for now"
instruction — recorded here so the reference isn't rediscovered as a
surprise. The flowchart bubble fix is Amendment 10 (origin/UI).

**Audit addendum (2026-11-21, repo-vs-spec audit):** the audit also
surfaced two related sites for the record:
1. **Store residue cleaned:** 25 orphaned `menu_bodies` rows from
   inactive/pre-D65 venues (`Lonnie's`, `Applebee's`, `AL'S SPORTS BAR`,
   `BREWINGZ`, …) deleted in this session — audit event
   `audit-2026-11-21`; backup `/tmp/monitor.db.pre-audit-cleanup`;
   `resolve_baseline_bodies` re-verified at 74 after deletion (27 DB
   bodies + snapshot resolution).
2. **F2 branch-seating:** the D78 report prior-context code (`prior
   capture's report` continuity block in `monitor/report.py`) lives on
   branch `report-context-access`, NOT on this engine tip — as of this
   audit the spec D78 delta over-claims relative to this branch's code.
   Both branches carry the D78 DECISIONS entries + spec delta; the code
   lands here at merge. Flagged so the spec-vs-code state is not a
   surprise at submission.

## D83 (2026-11-21) — submission delivery framing: ships-running, rebuild optional

**User ruling:** the submitted repo must let the grader (a) START the system
operation with our corpus + baseline immediately, and (b) OPTIONALLY look
over how the corpus was built and/or build it out themselves. The system
itself need not support the rebuild activity — the grader follows the code
and the committed process.

**Implementation (this session):**
1. **Prebuilt store ships with the repo.** `data/` (74-venue store +
   baseline evidence + events) and `corpus_seed/baseline_snapshots/` (158
   frozen bodies) are delivered as populated artifacts — the grader runs
   `app.py` and the monitor is operational. Verified in a FRESH clone with
   the copied store: 74 venues (10/12/13/14/12/13), 25 tracked, 74/74
   baseline bodies resolved, 191 vocab, 523 tombstones, queue 0.
   (Corrected 2026-11-27 per the testing lead's aliases.json audit: `baseline_snapshots/`
   is PROVENANCE, not a read dependency — `monitor.db` alone is
   self-sufficient at runtime. All 74 baseline bodies live in the shipped
   store's `menu_bodies` (verified `resolve_baseline_bodies` returns 74 with
   the snapshots dir empty), and the 1,189 baseline sightings
   `baseline_venues()` reads are in the store (verified after `seed --seed`
   over the shipped store: 428 menu rows intact, negroni 17). The snapshot
   files are NOT git-tracked; they preserve audit reproduction of the
   calibration run, which D42's freeze logic never re-executes.)
   (Addendum 2026-11-27 — WHY the manifest's 109 ≠ seed's 74, so a
   grader reading the two files does not misread an inconsistency:
   `corpus_seed/clean/baseline_manifest.csv` (109 venues, all
   `status=ok`) is the RAW CAPTURE RECEIPT — every menu URL fetched at
   baseline-crawl time, written by `corpus_baseline.py`. It answers
   "what did the original fetch?" `roster_freeze_d65.csv` (74 venues)
   is the CALIBRATED PANEL after the D65 full-corpus coverage
   correction (DECISIONS 2026-11-19): a class-endpoint audit of the 52
   no-token venues (35 WRONG_PAGE, 8 JS_RENDERED, 7 IMAGE_MENU/PDF, 2
   OTHER) + three correction passes recovered 15, removed 31 as
   un-coverable, removed 6 genuine zeros per user ruling → 111 → 74
   active (12/10/12/13/14/13). `monitor.seed` loads the 74 (freeze
   roster first; the legacy per-metro rosters reproducing the 109
   universe are fallback-only, "historical reconstruction, never the
   default" — seed.py comment). The chain is thus: manifest (capture
   receipt, 109) → freeze roster (calibrated panel, 74) → shipped
   store (74). The 35 manifest rows absent from the store were
   fetched, audited, and removed for documented reasons — by design,
   not drift. Hash-verification of shipped bodies against the
   manifest must therefore match only the 74 panel venues.)
   (Verified 2026-11-27 — hash-integrity of the shipped store, read
   directly from `HEAD:data/monitor.db` (`b89fddf`): all 74 baseline
   `menu_bodies` rows are self-consistent — stored sha256 == hash of the
   stored body, 74/74. Cross-referenced against `baseline_manifest.csv`
   (matched by normalized venue name): 37 venues byte-identical to the
   original crawl fetch; 25 differ because D65's correction passes
   deliberately REPLACED those bodies (WRONG_PAGE/PDF-rescue — the
   manifest sha records the pre-correction page, so a mismatch is the
   correction, not corruption); 12 have no manifest row (correction-era
   venues, e.g. Canon, Tavern Law, Bottlehouse — never in the 109-row
   crawl receipt, by design). A grader can reproduce this exact
   classification read-only. No store backfill was needed — the shipped
   store was already self-consistent; an audit counter that lumped
   'differs from manifest' into 'corrupt' was the only false signal.)
2. **Rebuild path exists and is optional.** `monitor.seed --seed` now
   reproduces the 74-venue corpus + baseline evidence from the committed
   D65 freeze roster (`corpus_seed/clean/roster_freeze_d65.csv`, seed is
   D65-aware per the earlier fix). The corpus-construction trail (registries
   → stage CSVs → swap log → coverage audits → freeze) was verified present
   in the committed repo: `corpus_venue_list_memo.md`, DECISIONS D64–D65,
   `corpus_calibrate.py`, `execute_swap_pass.py`, `correction_pass*.py`,
   stage/testa/swap/audit CSVs. **\[Amended 2026-11-25, D87 ruling
   (the back-end lead): the venue-list construction CODE was removed from the repo —
   only the seed (`monitor/seed.py`) + frozen artifacts (freeze roster,
   legacy rosters, token_sanity.tsv, baseline manifest + snapshots)
   ship. The methodology is documented in README.md + the construction
   memo.\]**
3. **PACKAGING BUG FOUND + FIXED:** `pypdf` was required at runtime
   (embedded-PDF menu extraction in `read_body` — Giacomo's, Hearsay,
   555 East, Pico per D64) but was NEVER declared in `requirements.txt`.
   A fresh clone seeded 74 venues but resolved only 71 baseline bodies —
   the three PDF venues silently returned empty bodies and were skipped.
   Fixed: `pypdf>=7.0` added to requirements.txt; fresh-clone re-verify →
   74/74 bodies, 0 missing.
4. **Docs:** AGENTS.md + spec §1 now state the two-path framing ("ships
   with a prebuilt store; rebuilding optional; snapshot bodies are frozen
   captured artifacts").

## D84 (2026-11-21) — shipped control surfaces named in the spec

**Finding (submission-readiness audit, user-driven):** three shipped
features were implemented + documented in the decision trail / UI
contract / integration notes but ZERO mentions in the normative spec
(updated_spec11.12.md): the THREE-action review surface (promote /
add-to-vocab / dismiss→tombstone), the novel-candidate context pass
(monitor/novel_context.py), and the C9 flag drill (app.py flag_drill).
A grader reading ONLY the spec could not map these code surfaces to
the architecture.

**Change:** §11.2 item 8 ("Review pipeline order") amended with a dated
D84 marker naming all three: the context pass (with its "channel context
only — never confirmation" boundary), the three distinct review actions
with their audit events (C2 promote / C6b vocab_add / C3 dismiss-
tombstone), the D75 baseline-verification gate at promotion, and the C9
flag drill. No behavior change — documentation only; the code already
shipped these (D72/D73/D75/D79 eras).

**Why now:** the same pattern as D82 — a shipped-vs-documented gap that
would surface at grading as "the app has features the spec never
mentions." Closed the same way (dated amendment marker + decision
entry), consistent with D71–D83.

## D85 (2026-11-22) — failed/partial channel pulls: 0 is reserved for measured zero (IMPLEMENTED 2026-11-25)

**Ruling (the back-end lead, from a the research lead review note):** the evidence vector's
`bluesky_count` / `media_count` columns must treat 0 as *measured zero
only* — a channel pull that genuinely returned no hits. A **failed** pull
(session/auth/network error) or a **partial** pull (some tokens
succeeded, some failed) must NOT write 0 for the failed tokens; it must
be logged as **missing/incomplete**, distinct from zero.

**Finding behind it (verified in code, 2026-11-22):** `write_evidence`
(ingest.py:340-341) writes `bluesky_counts.get(ent, 0)` / `media_counts.get(ent, 0)`.
Per-token failures (ingest.py:285-286 for Bluesky, 318-319 for Media
Cloud) log an `events.error` row but simply leave the token ABSENT from
the counts dict — so `.get(ent, 0)` silently substitutes 0 at write
time. The evidence row is then identical to a measured zero. The
failure IS in the events log (traceable by cross-reference) but is NOT
propagated to the evidence the flag engine and report LLM read — so
"unmeasurable" is misstated as "nobody talked about it." Direction of
harm: suppressive (every downstream consumer tests positivity →
corroboration can silently fail, D46 delta gates can't fire), never
fabricative — but the report LLM reads 0 as evidence of absence.

**Scope (narrowness verified):** only entities with menu incidence that
week get an evidence row at all; channel_baselines is unaffected
(`set_channel_baseline` only fires on success → absent, not zeroed).
The zero-default is specific to the evidence vector columns.

**Planned implementation (NOT built — pin only, per the back-end lead):** a sentinel
(NULL/None → rendered 'unmeasured'/'incomplete', not 0) at `set_evidence`
for absent channel counts; flag engine + report layer treat NULL
distinctly from 0. To be implemented in a later pass, not the UI
integration session.

**IMPLEMENTED (2026-11-25, astra_pass `a75677c`, Astra E3):** the pin is
now engine behavior, verified end-to-end:
- **Write** — `write_evidence` (ingest.py:379-380, 402-403) stores
  `bluesky_counts.get(ent)` / `media_counts.get(ent)` — dict membership
  encodes measured-vs-missing: a successful pull writes an entry for
  EVERY token (0 included); a per-token failure leaves the token absent
  → NULL; a whole-session failure returns `{}` → all NULL. The old
  `.get(ent, 0)` default is gone (both menu-incidence rows AND E4
  disappearance rows).
- **Flag engine** — `corroboration()` / `corroboration_in_window()` use
  `(e['...'] or 0) > 0`: NULL (unmeasured) corroborates nothing, 0
  (measured zero) also does not — a failed pull can never silently
  suppress a D46 delta gate.
- **Report** — evidence string renders `—` for NULL (never `None`/`0`).
- **UI** — `load_rows` renders `—` for unmeasured, `0` for measured
  zero; queue context rows (novel_context) already rendered `—` when
  absent.
- **Tests** — E3 block in `scripts/menu_path_validation.py`
  (failed → NULL, measured zero → 0, render `—` vs 0) plus the E5
  capture-scoped isolation test; gold_set_sheet gets an empty cell
  (human-labeling artifact, visibly not-0).

## D86 (2026-11-22) — lag window incorporated into Diffusing (arrival-lag metric, ratified proposal)

**Ruling (the back-end lead, 2026-11-22, on TESTING_PLAN §7 item 2):** "please see
pinned note on incorporating the lag window." The B9/T5 arrival-lag
metric proposed in the testing plan (§7 item 9) is adopted as the engine
semantics for the Diffusing gate's "inter-metro lag within assumed
window" clause:

- Measured in **capture units** (evidence id order, tag-agnostic D71; never wall-clock — captures are operator-tagged, no guaranteed cadence).
- **First-sustained-appearance capture** per metro: first capture with menu_incidence > 0 that recurs in the NEXT capture (persistence floor, N=2-consecutive pattern). Single-capture blips never start the clock.
- **Arrival lag** = (latest first-sustained) − (earliest first-sustained) across the >=2 metros with appearances.
- **Pass rule:** Diffusing fires iff `1 <= arrival lag <= lag_window (8)` — the dead `self.lag` parameter now does real work.
- **lag = 0 is NOT diffusion** — simultaneous multi-metro debut is a distinct "nationwide debut" event class (national launch / press-driven), not a wave.
- **Corroboration stays national** (no metro-level channels in the stack) but must fall within the window span, not "any count > 0 ever."
- **Honesty:** the persistence floor's second observation doesn't exist for the latest capture → that metro's verdict renders "pending confirm" until the next capture (never a false final).
- **Open sub-decision (the back-end lead):** keep the persistence floor (recommended)
  vs. drop it for thin-blip acceptance — awaiting ruling; tests should not
  assert the floor behavior until then. **CLOSED (the back-end lead, 2026-11-25): keep
  the floor (N=2-consecutive).** Discriminating tests (M8/M9 lag series +
  S4 pending-confirm→fires sequence) now assert the floor behavior; the
  floor-audit rule (raise to N=3 only if a real double-blip false-starts a
  clock) is informal, not pre-registered.

Status: **IMPLEMENTED (2026-11-25, astra_pass `cd6e840`)** — see the
B2 entry for the shipped arrival-lag engine (first_sustained_captures,
lag 1..8 in capture units, nationwide-debut class, window-span
corroboration, pending-confirm honesty) and the M8/M9/M12/M13/M15/S4
tests that pin it.

## D87 (2026-11-22) — venue-list reproducibility: frozen list is the test truth; builder-code shipping is an open question

**Finding:** the 74-venue corpus (D64/D65) was built through a process
that was messy and required manual intervention to succeed (registry
probes → rechecks → swap log → human curation — see
`corpus_venue_list_memo.md` / D64–D65 trail). **Running the
construction code will NOT reproduce the same list** — the roster is an
underlying data-source artifact with human decisions baked in, not a
deterministic pipeline output.

**Implications (the back-end lead, 2026-11-22):**
1. **Proof-of-concept tests rely on the frozen list** — never on
   re-deriving it. No grader/teammate should be expected to rebuild to
   74 venues from code, and no test asserts code → identical list.
2. **True deployment benefits from bespoke, user-needs-based list
   construction** — the frozen roster is a POC/demo artifact, not a
   turnkey builder. Not in scope for this submission.
3. **Corpus re-derivation is OFF the testing table** (recorded in
   TESTING_PLAN §7 item 10 so the testing lead's regime doesn't assert it).
4. **Open question for the group:** does the submission ship the
   corpus-build code at all, or only the construction trail/memo
   (methods + frozen artifacts + ledger)? The code documents method; it
   is not a runnable deliverable. The D83 prebuilt-store framing
   (rebuild optional via `monitor.seed --seed` from the committed
   freeze roster) is unaffected — seed reproduces the corpus FROM the
   frozen roster, which remains deterministic.

**RULED (the back-end lead, 2026-11-25): ship the seed code, remove the rest of the
venue-list construction code.** `monitor/seed.py` stays (the only
shipped corpus code); the production pipeline (registry pulls, stage
gates, swap pass, Test A probe, CDX audits, token-sanity pass) and its
intermediate CSVs are removed. README documents the basic methodology;
no construction code persists about the venue list — only the final
roster itself (`roster_freeze_d65.csv` + legacy per-metro rosters) and
data the engine actually calls on (token_sanity.tsv, baseline manifest
+ snapshots, cdx artifacts consumed by the retained backtest freezers).
Executed on `astra_pass` 2026-11-25.

## D88 (2026-11-24) — capture preconditions extended: baseline/venue/reference state gate (IMPLEMENTED 2026-11-25)

**Ruling (the back-end lead, 2026-11-24):** the app must be prevented from executing a
capture unless the required baseline state, venue list, and reference
documents are correctly loaded and accessible to the tool. Distinct,
fail-closed checks with THEIR OWN exit codes and user-facing renders —
never a generic refusal.

**Data sources the gate covers (verified in code):**

| Class | Source | Failure meaning |
|---|---|---|
| Reference files | `scripts/vocabulary.json` (tombstones + vocab partition; read at store.py:351, ingest.py:77) and `data/aliases.json` (cfg.load_aliases) | missing/corrupt reference |
| Baseline state | `evidence` rows with `week='baseline'`; baseline sightings (`detail LIKE 'baseline%'` — the B-precondition + D75 gate input) | store never seeded against the freeze |
| Corpus/venue list | active venues — `store.venues(active_only=True)` | fresh/unseeded store, zero corpus |

(Channel baselines are needed at flag time, not gate time: `bluesky_vol30_prev`
missing degrades — the D46 delta gate has no prior — it does not refuse.)

**Proposed exit codes (D74-split style, distinct per failure class):**
- **exit 5** = reference files missing/corrupt (`vocabulary.json` / `aliases.json`)
- **exit 6** = baseline state missing (no `baseline` evidence rows / baseline sightings)
- **exit 7** = corpus missing (0 active venues — unseeded)

Guard order: structural state checks (5/6/7) run FIRST, before the existing
min-token (3) and queue-empty (4) checks — an unready system need not even
count tokens.

**IMPLEMENTED (2026-11-25, astra_pass):** `capture_guard` in
monitor/controls.py checks reference files (exit 5), baseline evidence
(exit 6), and active venues (exit 7) first, then min-token (3) and
queue-empty (4); the FastAPI `/api/capture` endpoint wraps the same
preconditions and renders the failure message per exit class. `capture_guard` already returns `(ok, reason, rc)` — no
architectural change; two new checks + three codes + renders.

**Renders (per R2 — visible at the capture button at ATTEMPT time, never
only in the events log):**
- exit 5: "capture refused (exit 5) — reference files missing/corrupt
  (vocabulary.json / aliases.json); restore them before capturing"
- exit 6: "capture refused (exit 6) — baseline evidence missing; seed the
  store against the freeze roster first"
- exit 7: "capture refused (exit 7) — no venues; corpus not loaded"
- One `events.error(tag, 'preconditions', …)` row per refusal (same seam
  as 3/4 today).

**Doc ripple (integration pass):** spec/DECISIONS exit-code table + the testing lead's
failure-injection matrix (TESTING_PLAN §4) + UI contract firm up 5/6/7 as
expected codes. D83 prebuilt store naturally satisfies all three (shipped
store carries baseline + corpus + references) — the codes are the honest
refusal path when a grader rebuilds wrongly.

Status: **IMPLEMENTED (2026-11-25, astra_pass)** — `capture_guard`
(monitor/controls.py) enforces exit 5 (reference files) / 6 (baseline
state) / 7 (venue corpus) before the existing 3 (min-token) and 4
(queue-empty) checks; the FastAPI `/api/capture` endpoint wraps the
same gate and renders per-class refusals.

## D89 (2026-11-25) — rolling-window items pinned as OPEN on the diagnostic phase; no auto-enrichment

Two Astra-2 items are deliberately NOT resolved now — pinned as open
questions for the pending diagnostic work (the back-end lead ruling 2026-11-25:
"pin the rolling windows as an open question on the pending
diagnostic work"):

1. **vol7 explicit-window upgrade (Astra-1 case 5).** D46's vol7 axis
   compares successive captures' trailing-7-day counts; valid only for
   ~7-day cadence (overlapping windows otherwise). The vol30 axis
   already uses explicit disjoint windows. Fix (query two explicit
   windows per capture) costs +1 query/token/run; candidate-detector
   only (D37 matrix) — deferred as a gate-sensitivity item.
2. **Media-gate recency bound (Astra-1 case 6).** `media_gate_flags`
   scans the stored monthly series with no date-recency bound — a
   June-emergence can re-fire under a new capture. `emergence_month`
   is already emitted as an explicit historical label; the stronger
   treatment (restrict current alerts to a recent window + monthly
   series maintenance from the runner) has Media Cloud API-quota cost
   and bounded blast radius (corroboration-only channel, D37).

   **Watch trigger (same discipline as the queue-cap watch):** only
   act on first-real-capture evidence that a historical emergence
   mis-fires (an `emerging:media` flag whose `emergence_month` is
   months old while current attention is flat). Until then: emitted
   `emergence_month` renders as the explicit historical label; hold.

3. **No auto-enrichment of queue candidates (Astra-2 "discovery
   enrichment"; the back-end lead ruling 2026-11-25: "I do not want
   auto-enrichment").** Elevation classification and vocabulary
   graduation stay human-in-the-loop (D80/R2) — the runner NEVER
   auto-graduates or auto-classifies. Instead, the run summary now
   counts new radar candidates entering the queue and the queue UI
   renders `unclassified · awaiting review` explicitly (never a bare
   '—' that reads as a deliberate no-label).

Also from Astra-2 — flag-row metro aggregation (this session,
IMPLEMENTED by the back-end lead approval: row-line sums menu incidence/total
across the flag's metros; channels = any measured value; per-city
drill unchanged). The remaining Astra-2 findings (runner connection
lifecycle, completion/status/events renderer honesty, duplicate-tag
capture identity, partial-coverage disappearance + diffusion
timeline, report-cache restore) are verified-reproduced and queued —
each pending the back-end lead's approval before implementation.


## D90 (2026-11-26) — re-run policy: Case A refresh retained, Case B old-tag re-run closed (runner guard, exit 24)

**Question:** does the system allow re-running a capture that didn't fail (same tag)
or one taken on a different day (old tag)?

**Finding (verified in code):** `capture_run.py <tag>` accepts ANY operator-chosen
tag (D71); `capture_guard` checked only D88/3/4 — nothing prevented re-running a
tag that already had evidence, or re-running an OLD tag. Consequences, per case:
- **Case A — same-tag re-run (refresh):** safe since the research lead review (`cc29fea`):
  sightings purged, evidence upserted in place (id preserved), flags cleared —
  the tag keeps its position; content regenerated. Intended for correcting bad
  numbers / refreshing stale fetches.
- **Case B — old-tag re-run (different day):** HAZARD. Channel windows
  (vol7/vol30) are computed relative to TODAY, so re-running `2026-11-25` on
  12-01 writes Dec-1 windows under the Nov-25 tag; and the D46 vol7 gate pairs
  the last two `channel_baselines` rows by `pulled_at` (flags.py:294-299), so a
  re-run instantly becomes the "current" bucket and its prior bucket is a
  non-sequential capture — the delta is computed against the WRONG prior window.
  Evidence timeline stays stable (upsert), but the channels stop meaning what
  the tag claims. Nothing fails loudly.

**Ruling (user, verbatim direction):** retain Case A; close Case B **via a runner
guard, not evidence-engine changes**.

**Implementation (`monitor/controls.py` capture_guard, param `tag=`; callers
wired: capture_run.py, api_server.py capture route, app.py launch_capture):**
new guard condition — if the tag already has evidence AND is not the LATEST
capture, refuse with **exit 24** (`re-run of OLD tag ... refused ... stamps
TODAY's channel windows onto the old capture and mispairs the D46 buckets.
Re-run only the latest tag (refresh), or pick a new tag.`). Fresh tags and
re-runs of the LATEST tag pass. Exit code sits after the D74/79 contract
(3/4 = guard, 5/6/7 = D88, 20/21/22 = stages, 23 = in-flight): 24 = old-tag
re-run refused. Propagates through `run_capture.sh` (`$RC`).

**Verified (scratch stores, 2026-11-26):** fresh tag → ok; Case A re-run of
latest → ok; Case B re-run of older tag → REFUSED rc=24, message names the
latest tag. Compile OK across guard/runner/api/app.

## README maintenance (2026-11-28) — freshness pass vs. the live tree

All README commits remain authored by the back-end lead; no other user has committed
to it (verified `git log --all -- README.md`). the testing lead follows it for her
fresh-deployment grader path, so a freshness pass was run against the
current tree and three stale/incorrect spots fixed (commit 659706c
sibling, `c9ca51a`):

1. **D83 artifact table** — claimed `corpus_seed/baseline_snapshots/`
   ships with the repo; it is NOT committed (43MB, gitignored). The D75
   gate's bodies live in the SHIPPED STORE's `menu_bodies` (74/74 baked
   in). Row corrected to say so (matches the earlier D83 DECISIONS
   correction).
2. **Seeding paragraph** — claimed the store is "rebuilt from frozen
   artifacts"; a from-scratch seed cannot reproduce the full store
   (baseline calibration sightings live only in the shipped DB). Now
   states: ships PREBUILT (corpus + 74 bodies + 1,189 baseline
   sightings), seeding = rebuild/verification path only, and seeding
   over the shipped store is safe (upserts never touch sightings;
   verified 428 menu rows intact). Also corrected the old "data/
   gitignored" claim — `data/monitor.db` IS committed (B3/D83).
3. **Exit-code + test lists** — §3 now names exit 24 (D90 old-tag
   re-run refused) and exit 22 (INCOMPLETE, T2); §4 lists all five
   suites (synth, menu-path, neg_integrity, neg_report_memory,
   neg_radar_noise) + secret sweep.


## MVP spec alignment — the back-end lead approval, 2026-11-30

Working spec §§12–13 and SPEC_ALIGNMENT_AUDIT_2026-11-30.md record the
post-repair contract and seven explicit scope dispositions. Human review remains
the intake authority; classifier assistance is optional and novelty is relative
to the observed corpus. Submit the runnable repo with saved artifacts and actual
test evidence; grader-selected live tests are possible, not already completed
validation. No new team gold-set study is required by this MVP scope, and no
unmeasured empirical accuracy is claimed. Seasonal protection is media-only;
Emerging can describe growth of established drinks; general contextual meaning
resolution is not promised. Use unique tags for longitudinal captures, defer
historical recalculation, and accept the selector as capture history rather
than immutable snapshot playback. Minimize changes: documentation only, no
new runtime features, threshold changes, UI changes, or database writes.

This approval supersedes conflicting historical scope language; it does not
change external grading criteria or certify live provider/model behavior.


## Forward calibration case: whiskey smash — 2026-11-30

the testing lead's live stress-test record on issue #12 reported whiskey smash firing
`emerging:bsky` at 5 matching posts versus 2 in adjacent 30-day windows.
Source: https://https://github.com/the research lead/bev-trend-monitor/issues/12#issuecomment-7299138834
The configured gate is current >= max(5, 1.5 × previous), previous >= 1, with
baseline menu presence <5 venues. Offline reproduction confirms 2→4 does not
flag and 2→5 does. Five versus two is +3 posts and 2.5× (+150%); correct rule
execution alone does not establish meaningful demand, semantic relevance, or
a false positive. The underlying live posts were not independently reviewed
in this follow-up. Counts represent matching posts, not necessarily people.

the back-end lead approved documenting this as a tangible example of the need for forward
calibration across the gates to improve signal precision. The floor previously
rose from 2 to 5 after a 2→4 observation; raising it again solely to suppress
this one case would not constitute calibration. Keep all thresholds unchanged
for this MVP. Reports should contextualize low absolute counts and distinguish
attention-only candidates from corroborated adoption. Seven-day trailing windows
may overlap; adjacent 30-day comparisons also reuse evidence across successive
captures. Repeated flags on overlapping captures are not independent validation.

Future calibration should record gate/version, counts and query windows, source
coverage, relevant-post review, independent corroboration, and subsequent outcome
for flagged and unflagged cases. Predefine candidate rule changes and compare
precision/sensitivity on later held-out observations rather than tuning to this
single example. Menu, social and media gates have different units and failure
modes and should be evaluated separately. This is forward work, not a new MVP
implementation requirement or a claim that empirical accuracy has been measured.

Implementation is limited to report-prompt guidance and correcting window
definitions; no gate, stored flag, or historical report is rewritten.
