# AGENTS.md — read this first (any session working in this repo)

This file auto-loads into agentic sessions (Hermes, Claude Code, Codex, etc.)
that start in this directory. If you opened this repo fresh, start here.

## Feasibility — read before judging the project

The submission demonstrates the supplied engine and capture pipeline with
saved artifacts and documented tests. Do not rebuild the corpus or regenerate
vocabulary as a submission prerequisite. Read README's methodology and
reproducibility limitation: construction included manual interventions that the
retained scripts do not fully reproduce.

1. **Engine validation:** the deterministic suite passed 40/40 scenarios on
   2026-12-01 against implementation `3773dad`. These are tested rule cases,
   not exhaustive proof or empirical trend precision/recall. Historical replay
   was attempted and abandoned because menu evidence was too sparse (D53/D54);
   retained CDX artifacts document that attempt.
2. **Calibration:** frozen observations informed rule development, but the
   current floors and thresholds still require forward calibration for signal
   precision. Menu priors and diffusion lag use capture positions, not weeks.
   Do not claim all thresholds or geographic lag windows are empirically validated.
3. **Operation:** actual captures and diagnostics demonstrate only the behavior
   they record. Do not describe planned UI testing or possible grader testing
   as completed validation. Generated prose needs review against evidence.

## Authoritative evaluator setup

`docs/EVALUATOR_SETUP.txt` defines the supplied data, credential names and launch
process. The completed private copy is delivered outside Git. Never insert actual
credentials into the repository template. The application does not auto-load .env.

## Pinned acceptance testing plan — 2026-12-01

See `docs/MVP_CAPTURE_REPAIR.md`, “Planned submission acceptance checks”. Review
the QA lead's live-run evidence first, then fill unobserved interactions with a focused
capture. Simultaneous launch, failure-boundary and small offline volume checks passed
on macOS; see `docs/SUBMISSION_ACCEPTANCE_2026-12-01.md`. The focused live UI run and native Windows offline checks subsequently passed;
see docs/CLOSEOUT_CHECKS_2026-12-01.md for exact scope and versions. This narrows the old issue 12 matrix to current MVP behavior;
do not infer passes or run additional live captures merely because this plan exists.

## Approved MVP scope — 2026-11-30

Read working spec §§12–13 and docs/SPEC_ALIGNMENT_AUDIT_2026-11-30.md for
the back-end lead's accepted post-audit scope. Those decisions supersede older requirements
for mandatory classifier elevation, universal seasonality controls, an absolute
Established→Emerging ban, and immutable UI checkpoint playback. Intake is
human-reviewed with optional classifier assistance; the selector is capture
history. Use unique tags for longitudinal captures. Submit repo + artifacts +
actual test evidence; possible grader live testing is not completed validation.
Do not add deferred features merely to satisfy superseded prose. This scope
alignment is documentation-only; runtime limitations remain disclosed.

## Current D13 metric semantics

Tracked-token evidence now uses provider-reported `bluesky_vol7`, not the
latest-50 search-page size. Review-queue context remains a separate sample.
Report input defines units, query windows, provider coverage, and legacy
fallback; posts and news stories are not comparable channel-strength units.
See the D13 implementation note in DECISIONS.md and
`scripts/synth/neg_d13.py` (offline fixtures; no live-API/LLM validation).

## Trend Explorer surface

Trend Explorer has one capture-wide Trend Report plus Flags. The token
report selector and separate Capture Report tab are removed. Evidence stays
in Flags → Drill. Reports are fetched with batch=true and the selected tag;
per-token report API functions remain for compatibility, not UI use.

## Current-only queue and roster

Review Queue / Watched Set are live operational views, not checkpoint views.
The capture selector is hidden for both; queue fetches always use the latest
capture even when Explorer/Operations selects history. Watched Set lists active
entities only; retirement removes the row while retaining stored history.
Successful add/promote/retire refreshes both lists immediately. Add/retire API
responses preserve engine ok/refusal status. See current_queue_surface.py.

## Operations selector placement and log scope

In Operations the existing capture selector is nested inside the Status card;
it is hidden on Audit Log. Explorer retains the selector in its header. Audit
Log fetches the latest capture attempt tag's most recent 50 events, including
unpublished failures, independently of historical Status/Explorer selection. No pagination or cross-capture log.

## Global freshness bubble

The top-right Data as of bubble uses the latest recorded checkpoint timestamp,
not the selected historical view. With no real capture, baseline timestamp is
shown with a baseline/no-capture tooltip; a fresh store says No data yet.
Audit Log's header note points to this global bubble for the latest date.

## Public copy vs internal references

Rendered explanations omit internal decision/rule IDs (D80, R2, D85, etc.).
The app's publicCopy/publicPayload formatting covers explanatory text only;
raw API/storage/audit records, identity fields, operational exit codes and
numeric evidence are preserved. Static page copy is cleaned directly.

## Authoritative pointers

- **Working spec:** `docs/updated_spec11.12.md` (rename history:
  `spec_specific.md` → `updated_spec11.11.md` → `updated_spec11.12.md`).
  The spec states WHAT; DECISIONS.md states WHY.
- **Decision & reasoning journal:** `docs/DECISIONS.md` — conclusions,
  discarded alternatives, validation strategy. Read it; the nuance lives there.
- **Corpus construction + deterministic selection:** `corpus_venue_list_memo.md`.
- **Data-source verdicts:** `docs/probe_results_2026-11-12.md`.
- **Corpus build results + ledger:** `corpus_seed/STAGE1_RESULTS.md`.
- **Baseline freeze + calibration:** `corpus_seed/clean/` (manifest,
  registry recheck, calibration report — all pinned CSV artifacts).

## Stale files — do NOT anchor on these

| File | Status |
|---|---|
| `proposal_draft.md` | **Deprecated** by user decision — do not use |
| `spec.md` | Superseded by `docs/updated_spec11.12.md` |
| `build_notes_storage_tokens.md` | Historical scratch |
| `youtube_live_context_summary.md` | Pre-dates current channel set (YouTube dropped) |
| `submission_draft.md` | In-progress writing, not normative |
| `GroupD_proposal.pdf` | Not created by the build; unrecognized artifact |

**Branch status (updated 2026-12-02).** The integration sequence in issue #21
was merged into `main` (head `a6f413b`), including PR #5, PR #18 (with PR #20),
PR #19, PR #11, PR #13 and PR #22. `main` is the submission branch. PR2, PR3,
PR7 and PR9 stay open until the release is tagged, then close as
contained or superseded. The current branch summary follows.

**Branch status (checked 2026-12-03):** `main` is the submission branch.
The reviewed implementation and diagnostics were integrated at `a6f413b`;
keep-list and cleanup PRs #23/#24 are merged through `e3b3319`. Earlier PR
heads below or in historical documents are provenance, not deployment targets.
Final capture, refreshed artifact inventory, ZIP and fresh-deployment checks
remain pending. See `docs/ARTIFACT_STATUS.md` and `docs/MERGE_PLAN.txt`.

## Credential policy (binding)

- Credentials are **never committed**: all values via env vars / `~/.config/bev-trend-monitor/*creds.sh`
  (`bluesky_creds.sh`, `mediacloud_creds.sh`, `places_creds.sh`). `chmod 600`.
- `docs/KEYS_FOR_EVALUATION.md` may name *where* keys live for the grader —
  values themselves are supplied out-of-band. Never print or paste values.
- `data/monitor.db` and `data/aliases.json` are tracked exceptions to the
  data ignore rules. Runtime snapshots and raw baseline snapshot files are
  ignored. The submitted store includes the frozen baseline bodies; seed
  cannot reconstruct the full store. Start `api_server.py` with supplied
  artifacts. Do not run seed or vocabulary regeneration as setup. Preserve
  a copy of the store before diagnostics; credentials remain out of band.

## Runbook (one-liners)

```
./.venv/bin/python capture_run.py <tag> [--reports]  # ON-DEMAND capture cycle (D69/D71): menus → channels → radar context → flags → snapshot. Cadence = operator-chosen, no week sequence (cadence dropdown = future work); use a new unique tag; baseline and existing non-latest tags are refused
./.venv/bin/python api_server.py                     # FastAPI app (port 7861) — the shipped UI (assets/app.html) (P-7: Gradio UI removed)
./.venv/bin/python scripts/promote_novel.py <id> --canonical "Name" [--aliases "..."] [--note "..."]
./.venv/bin/python scripts/add_monitor_token.py "Token" [--aliases "..."] [--note "..."]   # D66: manual external-knowledge intake
./.venv/bin/python scripts/retire_trend.py "Token" [--category beer|wine|...] [--note "..."]  # D69: soft-retire -> vocabulary.<category>, history retained
./.venv/bin/python scripts/llm_elevate.py [--dry-run] [--tag t]   # D69: bounded batch K=15/M=5 -> LLM 6-class + novelty gate -> novel_elevation rows
./.venv/bin/python scripts/graduate_vocab.py <cur_week> <prev_week>  # D69/D70: N=3 new-incidence graduation + baseline-prevalence gate (vocab member -> candidate)
./.venv/bin/python scripts/vocab_baseline_counts.py # D70: frozen baseline prevalence for ALL vocabulary terms (read-only; tracked regression check vs freeze)
./.venv/bin/python scripts/validate_artifacts.py    # cross-check pinned CSVs
./.venv/bin/python scripts/secret_sweep.py          # no-secrets gate (run before any push)
```

Historical construction utilities are not setup commands. `monitor.seed --seed`
requires explicit use and reactivates roster rows; it cannot reproduce captured
bodies or the complete historical store. `scripts/emit_vocabulary.py` can omit
later JSON-only corrections, including lime, coconut and basil. Preserve the
supplied artifacts for submission; document this limitation rather than rebuild.

## Novel-discovery flow (D25–D27 — menus → review → promote → detection)

1. **Radar** (`monitor/radar.py`, runs in every menu fetch): price-adjacent
   capitalized phrases → reviewed-queue candidates. Exact recognized tracked
   canonicals/aliases, vocabulary members and tombstones are suppressed under
   their respective guards; longer tracked-name variants can still float.
   Queue admission is spread-ranked and capped at 25 distinct tokens; the
   separate bounded assistance/context batch uses K=15/M=5.
2. **Novel-candidates tab** (UI): aggregated candidates with venue/metro spread.
3. **Context pass** (`monitor/novel_context.py`, runs in `capture_run.py`,
   `--no-novel-context` to skip): top-K unreviewed candidates (beverage-cue
   priority — see D26 amendment) → Bluesky searchPosts + Media Cloud
   exact-phrase counts → `novel_context` table with story/post titles.
   **Context only — never confirmation: novel sightings stay menu-only;
   channel data cannot trigger flags.**
4. **Optional LLM assistance:** a separate script can classify a bounded
   review batch with hits-only alias annotations. It is not an automatic capture
   stage or a prerequisite for human promotion. Model familiarity does not
   establish novelty; novel promotion requires verified absence from the
   complete frozen menu baseline, not worldwide novelty.
5. **Human review** → **promotion gate** (`store.promote_novel_token`, CLI
   `scripts/promote_novel.py`): writes the entities row (initial_state=novel)
   + persistent alias file + `promote` audit event (source-token lineage).
   **The promotion gate is the ONLY path from discovery to detection — flags
   never fire on unreviewed tokens.**
6. Baseline reference: `corpus_novel_baseline.py` inventories the frozen
   snapshots, so claims can say "absent at baseline, first sighted in capture N."
   A vocabulary member graduates to candidate only on **new incidence
   (first appearance on a venue's menu since prior capture, changed bodies)
   across ≥3 venues in one capture or ≥2 across two consecutive (D69 N=3)**
   **AND the D70 baseline-prevalence gate**: member rare/absent at baseline
   (≤2/74, `scripts/vocab_baseline.json`) OR new incidence exceeds baseline
   prevalence — ubiquitous members cannot graduate on menu churn.
7. **Dismissal (D69):** a tracked trend can be retired (soft `retired_at` +
   active-only filter); it moves → vocabulary.<category> with `dismiss`
   audit event; aliases stay archived; all history retained (text-linked
   tables, nothing orphans; no review surface required for retired trends).

Push policy: **pushes require explicit user affirmation** (project rule).

## External sources (locked set — do not add without discussion)

Bluesky (search via account PDS — public AppView 403s), Media Cloud
(`search.mediacloud.org/api/`, 2 req/min, 4k req/wk, 10k hits/wk),
Wayback CDX (keyless, **reconstruction tool only per D53/D54** — engine
validation uses deterministic scenarios via `scripts/synth/`; frozen evidence at
`backtest/supply_captures_raw/` verified by `scripts/verify_frozen_evidence.py`;
the raw pages were removed from the submission tree 2026-12-02 except `manifest.csv`; the pages remain in Git history at `a6f413b` and earlier),
Google Places (live selection gate ONLY —
payload never stored, place_id persists, ToS 30-day cache rule).
GDELT DOC = **optional corroboration, assume unreachable from course networks**
(fresh queries 429; only cached canonical queries serve). YouTube/Reddit/Yelp/
OpenMenu/Pushshift/Apify = excluded (policy + feasibility).

## Toolkit note

LLM report generation uses the configured course endpoint. `report.py` accepts
final `content` only and fails on empty content; it never uses reasoning text
as report prose. Production keeps one generation call, an 8,000-token completion
allowance and a 120-second request timeout. The capture-wide prompt targets
about 500 words with flexibility for coverage/qualifications. This target has
not been live-tested; no second-pass correction or factual validator is deployed.

## Approved submission data — 2026-12-01

The operational database includes baseline plus capture
`2026-12-01T21-55-48-077371Z` and approved queue review (empty current queue,
25 watched terms). The three explicitly tracked files in data/snapshots preserve
the pre-review capture state; do not overwrite them when reviewing the queue.
Keep later operational captures/reviews through code updates rather than restoring
the repository database over them. See docs/EVALUATOR_SETUP.txt.

## December 4 submission candidate

The operational store now includes capture `2026-12-04T14-21-47-480570Z` (Complete, 74/74 menus, seven flags, one report) in addition to baseline and December 1. Keep its 18 pending candidates for evaluator review; do not clear them without authorization. There are 25 watched terms. December 1 frozen files remain unchanged. The older December 1 approved-data note describes that prior state only. See `docs/diagnostics/submission-capture-2026-12-04.md`. Final clean-checkout/ZIP deployment validation remains pending.


## Final release verification — 2026-12-04

The final capture and clean-checkout/extracted-ZIP deployment checks are now recorded in `docs/FINAL_DEPLOYMENT_2026-12-04.md`. This dated completion note supersedes earlier pending-release statements above. The 18-candidate evaluator queue remains intentional; known report and extraction limitations remain. Use the final dated artifact inventory and tagged release for submission.
