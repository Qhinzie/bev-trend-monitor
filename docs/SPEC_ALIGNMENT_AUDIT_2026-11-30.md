# Working-spec alignment audit — 2026-11-30

Scope: docs/updated_spec11.12.md against repair commit 6effa78 and its inherited
November 30 changes. This is a source/contract audit, not a fresh live test or
verification of external provider terms. Only documentation is changed here.

## Corrections made

| Spec area | Required difference | Implementation / decision evidence |
|---|---|---|
| Status; §2 | Built MVP entering validation; one capture-wide report; lifecycle labels, not a state machine | api_server.py report route; assets/app.html; monitor/flags.py; existing §5 lifecycle deferral |
| §1, §6–7, §10 | Remove guaranteed detection claims; historical backtest replaced by synthetic rule validation; phase plan historical | DECISIONS D53/D54; scripts/synth; AGENTS evaluation framing |
| §3.1, §5, §11.1 | Menu arrival/persistence/prior windows use capture units; source windows still use calendar time | FlagEngine.first_sustained_captures/prior_count; Store.capture_weeks_ordered |
| §3.3, §12 | Durable attempts, serialized reservations, actual progress and terminal outcome, attempt-specific logs | monitor/capture_jobs.py; monitor/operation_lock.py; app.launch_capture |
| §3.4, §5 | Measured zero is absence among readable menus; unread venues do not prove disappearance | monitor/ingest.py; report coverage instructions |
| §5 | Saturation uses full active metro panel; readable evidence denominator is separate | FlagEngine.run; monitor/status.py |
| §5 | Seven-day windows may overlap; require current measurement; comparison can skip failed pulls | FlagEngine.bluesky_gate_flags |
| §5 | Cross-track/composition outputs deferred consistently | Existing composition/aggregate deferrals; no composed-evidence pipeline |
| §10 | Deterministic alias matching, not LLM mention resolution; active-set media pulls, not top-K | monitor/ingest.py; monitor/controls.py |
| §12 | Atomic publication, refresh cleanup, partial outcomes, snapshot failure, report retries | capture_run.py; monitor/capture_jobs.py; monitor/snapshot.py; app.py |
| §12 | Checkpoint selection versus current Queue/Watched Set; action-bound confirmation; unknown baseline refusal | assets/app.html; monitor/controls.py; scripts/graduate_vocab.py |

## Disposition — approved by the back-end lead, 2026-11-30

All seven findings now have explicit MVP decisions, recorded in spec §13.
The original findings and recommendations below are retained as the audit trail;
they are not pending approval or promises to add code.

| Item | Approved disposition |
|---|---|
| 1 | Human-reviewed intake; optional LLM assistance; corpus-relative novelty. |
| 2 | Submit repo and artifacts; grader may run additional live tests. No new team gold-set study required for this MVP scope; no unmeasured accuracy claims. This replaces the auditor's recommendation for a new live evaluation and does not alter external grading criteria. |
| 3 | Media-only YoY protection; disclose seasonal menu/social uncertainty. |
| 4 | Emerging means sample-relative growth, including eligible established drinks. |
| 5 | Accept contextual matching limits; address demonstrated errors selectively. |
| 6 | Unique tags for longitudinal captures; historical replay/correction deferred. |
| 7 | Capture-history selector accepted; frozen snapshots remain separate artifacts. No immutable playback work. |

Implementation of these decisions is documentation-only, as requested. Existing
runtime limitations remain; accepting scope does not make missing capabilities
implemented or establish empirical accuracy.

## Original findings and recommendations (historical)

These were not all newly introduced by the repair. The approvals above and spec
§13 supersede the original recommendations where they differ.

1. **LLM elevation / novelty gate is not enforced end to end (high).** §3.5,
   §6 and §11.8 describe LLM screening before human promotion and three-part
   novelty proof. capture_run._run_stages runs context, flags and optional report,
   not scripts/llm_elevate.py. Shared promotion verifies baseline absence but does
   not require an accepted novel_elevation record or complete long-horizon proof.
   Recommendation: for the MVP, explicitly approve human-reviewed intake with
   “new to this corpus” wording and optional classifier assistance, or make the
   elevation result a tested server-side prerequisite. Do not claim worldwide
   novelty or an enforced classifier gate in the meantime.

2. **Evaluation claims exceed completed evidence (high).** §3.7 requires a
   hand-labeled gold set and precision/recall. Synthetic pass counts establish
   rule correctness, not real-world trend accuracy. This audit does not establish
   that a completed empirical evaluation exists. Recommendation: retain the
   requirement as pending, label a manageable sample of live capture observations,
   and report measured results with the sample size and labeling method. Separately
   document extraction quality and rule behavior; do not present either as proof
   of predictive market performance.

3. **Seasonality protection is channel-specific (medium).** §3.6/§10 say YoY
   baselines are mandatory. The media gate uses historical monthly anchors; menu
   and Bluesky paths do not apply equivalent annual seasonal controls. Recommendation:
   approve explicit media-only seasonal protection for the MVP and qualify menu/social
   claims, or implement additional controls. No such scope waiver is made here.

4. **Established-state exclusion is stronger in the spec than the code (medium).**
   §6 says Established can never fire Emerging. The engine gates Emerging on baseline
   menu prevalence (<5 venues), not a universal initial_state == established veto.
   An established but sparsely represented entity can qualify. Recommendation:
   resolve whether “Emerging” means newly increasing in the monitored sample or
   genuinely novel. Keep novelty labels separate from growth flags; do not alter
   thresholds merely to harmonize a sentence.

5. **Contextual entity disambiguation is not general (medium).** §5 promises
   same-string resolution by context (cocktail versus food use). Boundary-based
   aliases, scoped extraction and review are not a general semantic disambiguator.
   Recommendation: state this limitation and add targeted negative examples from
   live errors; do not advertise universal contextual resolution.

6. **Historical correction is outside the supported capture workflow.**
   **Audit correction:** the earlier wording overstated exposure to historical
   refresh. `monitor.controls.capture_guard` already refuses baseline and existing
   non-latest tags (exit 24), and the API generates unique default tags. Only the
   latest existing capture can be refreshed through the supported workflow.
   Capture ordering uses evidence IDs; bypassing the guard through direct storage
   operations is not a supported history-repair path and does not recalculate
   downstream flags/reports. Use unique tags for longitudinal captures. Stable
   ordering and downstream recomputation remain prerequisites only if historical
   correction is added later; no additional guard is needed for the accepted scope.

7. **Frozen snapshots and UI history are different artifacts (medium).** UI selection
   reads tag-scoped records from the main database, not the frozen snapshot file.
   Report retries and same-tag refreshes can change that view. Recommendation:
   retain §12's distinction; if the requirement is exact immutable snapshot playback,
   implement a snapshot-backed read mode rather than claiming the current selector
   provides it.

## Review boundary

The updated spec describes the repaired candidate branch, not deployed production
state. The document still contains historical resolutions and some aspirational
requirements; the findings above now have explicit accepted-scope dispositions.
No algorithm, thresholds, source integrations, UI code, or database changed in
this documentation pass. No new live-test claim is made.
