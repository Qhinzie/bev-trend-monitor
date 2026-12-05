# Submission artifact guide

Reviewed 2026-12-03 against submission branch `main` at `e3b3319` (integration plus cleanup). This guide distinguishes operational inputs, accepted capture evidence, and historical records. It is not a claim that the final release checks have run.

## Current submission materials

| Material | Role and boundary |
|---|---|
| `data/monitor.db` | Operational store: frozen baseline, December 1 with its approved queue decisions, and the completed December 4 capture. Updated December 4: 25 watched terms and 18 deliberately pending candidates from the new capture; resolve the queue before another capture. Future accepted captures/reviews legitimately change this file. |
| `data/aliases.json`, `scripts/vocabulary.json`, `scripts/vocab_baseline.json` | Delivered aliases, curated reference vocabulary and baseline prevalence used by the app. Preserve them; regeneration is not evaluator setup. |
| `data/snapshots/store_2026-12-01T21-55-48-077371Z.db`, matching `evidence_*.jsonl` and `manifest_*.json` | Immutable accepted December 1 capture, before human queue review: 25 pending candidates, Partial at 72/74 readable menus. Keep all three together. A later capture must receive its own tag/files. |
| `README.md`, `docs/EVALUATOR_SETUP.txt` | Current startup and supplied-data instructions. The repository setup file is a blank credential template; the completed private copy is submitted separately through Canvas. |
| `docs/updated_spec11.12.md`, `docs/APP_FLOWCHART.md`, `SOURCES.md` | Current accepted behavior/limitations, architecture overview and external-source/tool credits. Historical sections in the spec are explicitly qualified. |
| `docs/CLOSEOUT_CHECKS_2026-12-01.md`, `docs/SUBMISSION_ACCEPTANCE_2026-12-01.md` and matching `.txt` log | Recorded live UI, scoped browser/format, offline and Windows validation evidence. Results apply to the versions/scenarios documented; they do not prove all devices, future deployments or empirical trend accuracy. |
| `scripts/synth/` and other test runners | Executable checks and retained fixtures/results. Synthetic inputs are not captured market observations. A checked-in result is evidence of its dated run, not automatic certification of a later release. |

## Historical and experimental material retained

| Material | Why retained / how to interpret |
|---|---|
| `docs/diagnostics/` | November 29–December 1 diagnostic reports and screenshots, including the QA lead's Windows run. These describe separate test runs, not the canonical submission checkpoint. Old failures and report errors remain as observations; later fixes do not rewrite their evidence. |
| `docs/REPORT_*EXPERIMENT.md`, `docs/REPORT_PROMPT_EVALUATION_2026-11-30.json`, `docs/report_*_experiment_*/` | Synthetic prompt/parameter/correction tests, saved model outputs, review judgments and metadata. Trial labels such as `current` mean the control at the time. They are not live capture reports or current prompt defaults. Production has one generation call, temperature 0.6, an 8,000-token allowance and an approximately 500-word target; no second-pass correction or factual validator is deployed. |
| `backtest/` | Abandoned/intermediate historical replay and attention experiments, CSV/JSON results and verification reports. No claim of current detection accuracy follows. The 805 raw HTML pages were removed; only `supply_captures_raw/manifest.csv` remains. Historical verification/replay requiring those pages cannot run from the submission export alone and is not part of app operation. |
| `corpus_seed/clean/`, `corpus_venue_list_memo.md` | Baseline/roster construction, source audits, coverage and calibration provenance. Some inputs remain used by construction utilities; preserve them. Historical coverage and experimental floors are not current live coverage or validated signal precision. The construction process is not fully reproducible from retained scripts. |
| `scripts/d67_2026-11-19/`, `scripts/correction_pass*2026-11-19.json`, `scripts/backlog_classified.json` | Historical extraction/classification/curation experiments. These are not the current queue or report correction deployment. |
| `docs/TESTING_PLAN.md`, `docs/NEGATIVE_TESTS.md` | Historical test plans with later amendments. Use acceptance/closeout records for actual outcomes. Deferred/unexecuted tests are not passed, and superseded expectations are not new MVP requirements. |
| `docs/GOLD_SET_PROTOCOL.md` | Deferred precision/recall study. Not completed and not required by the accepted MVP scope. |
| `docs/UI_OUTPUT_CONTRACT.md`, `docs/UI_INTEGRATION_NOTES.md`, `docs/FASTAPI_PENDING_CHANGES.md`, `docs/INTEGRATION_SURFACE_AUDIT.md`, `docs/INTERNAL_ALIGNMENT.md`, `docs/D68_MVP_IMPACT_ASSESSMENT.md`, `docs/probe_results_2026-11-12.md` | Superseded or dated design, migration, audit and feasibility records. Opening status notices distinguish these from current requirements. |
| `docs/SYSTEM_AT_A_GLANCE.md`, `docs/system_at_a_glance.html` | Deprecated earlier architecture views; use APP_FLOWCHART.md and the current spec. |
| `docs/DECISIONS.md`, `docs/SPEC_ALIGNMENT_AUDIT_2026-11-30.md`, `docs/MVP_CAPTURE_REPAIR.md` | Decision history, accepted scope dispositions and repair description. Earlier findings/proposals are bounded by later amendments and dated test evidence. |
| `docs/MERGE_PLAN.txt`, `docs/SUBMISSION_KEEPLIST_a6f413b.md`, `docs/submission_keeplist_a6f413b.csv` | Integration history and pre-cleanup inventory. Their original heads/checksums are provenance, not the final post-capture release inventory. Do not edit the old CSV to disguise later changes. |

Machine-readable historical evidence and screenshots retain their original contents. Their status is documented here and in companion reports rather than altering measured values or saved model responses.

## Still to complete for the final release

1. Run and review the planned final capture on the operational deployment. Resolve the review queue as approved; preserve the original December 1 checkpoint.
2. Commit accepted operational changes and explicitly track any newly approved frozen checkpoint files. Update the setup/spec data summary if its stated capture or queue state changes.
3. Record a new final inventory with hashes at the accepted release revision; retain the earlier keep-list as history.
4. Test a fresh deployment and the actual ZIP after extraction, including supplied data, startup and the agreed evaluator path. Record results and limitations; do not label planned checks as passed.
5. Publish the approved final revision/tag and create the matching submission archive.

The final slide deck, presentation recording, completed private credentials document and individual peer evaluations are separate submission deliverables. Local presentation-demo copies and their practice-reset backups are not repository artifacts and must not replace the operational database.

## December 4 release candidate update

The new capture `2026-12-04T14-21-47-480570Z` completed with 74/74 readable menus, seven flags and one report. Its store/evidence/manifest files are included alongside the unchanged December 1 files. The 18 pending candidates are intentional evaluator interaction material. See `diagnostics/submission-capture-2026-12-04.md` for integrity checks, report discrepancies and navigation verification. Final fresh-checkout/ZIP deployment checks and release tagging remain pending.


## Final release verification — 2026-12-04

The final capture and clean-checkout/extracted-ZIP deployment checks are now recorded in `FINAL_DEPLOYMENT_2026-12-04.md`. This dated completion note supersedes earlier pending-release statements above. The 18-candidate evaluator queue remains intentional; known report and extraction limitations remain. Use the final dated artifact inventory and tagged release for submission.
