# MVP capture integrity repair

This repair makes captures publish as coherent checkpoints and records real
attempt outcomes for the existing live status bar. Offline and live UI checks are recorded in
CLOSEOUT_CHECKS_2026-12-01.md, including the accepted Partial December 1
checkpoint. These are dated results; final fresh-deployment and ZIP checks
remain pending, and future provider availability is not guaranteed.

## Behavior

- Each attempt has a durable ID, actual stage, and complete/incomplete/failed
  outcome. A vanished worker is a failure, not an inferred success.
- Collection and calculation run against a temporary SQLite backup. Publication
  replaces only that capture tag's generated records in one transaction. A failed
  calculation leaves the previously published checkpoint intact.
- Successful refreshes remove stale evidence and reports. Readable menus with no
  matches are measured zero; unread menus remain missing. Per-capture coverage is
  recorded. Full-panel saturation thresholds are unchanged.
- Frozen snapshots use SQLite backup and include the attempt outcome. Snapshot
  failure is visible as incomplete, even if results were published. Old freeze
  metadata is removed when refreshing a tag.
- Social flags require a current measurement; persistence respects intervening
  captures and never uses future evidence. Media gating considers recent valid
  pairs. Unknown baseline prevalence cannot authorize promotion.
- Human controls and capture reservations serialize through a local operation
  lock. Review actions are refused during capture. Confirmation is tied to the
  selected action, token, and category.
- Explorer keeps the selected checkpoint across navigation and failed loads.
  Flag drill panels are distinct and API text is escaped before HTML rendering.

## Installation and database preservation

The repair commit contains source, tests, and documentation only. It does not
contain a replacement database. The repository currently tracks data/monitor.db;
do not restore or replace that file from Git while installing this repair.

1. Stop the app and capture workers. Preserve the current working tree changes.
2. Apply the source-only repair commit to the intended application branch, or
   apply its exported patch. Resolve any source conflicts before starting the app.
3. With the project's Python environment, run:

   `python scripts/prepare_capture_store.py --store data/monitor.db`

   This creates a consistent backup in data/backups, adds capture_runs and
   menu_reads if absent, and verifies every pre-existing table's rows are
   unchanged. On verification failure it restores the backup. No sources are
   contacted and no historical evidence is recalculated.
4. Start `python api_server.py` with the existing environment credentials.
5. Take one uniquely named capture from the UI. Confirm real stage updates,
   readable-menu coverage, per-channel availability, stored report, and frozen
   snapshot. Reopen that checkpoint after restarting the app.
6. Take a second uniquely named capture when appropriate. Confirm that switching
   between checkpoints changes the report and flags together. Treat incomplete
   source coverage as a diagnostic result, not proof of absence or decline.

Keep the backup outside any deployment operation that might replace data files.
For rollback, stop all writers and restore via SQLite's backup API from the saved
backup into the live database; do not copy over a running WAL-mode database.
Roll back source as needed. Restoring the backup discards later captures, so keep
a separate backup of the current database first.

## Validation and limits

The existing five offline suites pass 102 checks. The new capture-integrity suite
passes 21 tests, including atomic rollback, failed refresh preservation, missing
source handling, persisted state, snapshot failure, promotion guards, and API
error reporting. Two old fixtures were updated to represent current social
measurements and at least one readable menu under the clarified contract.

A migration rehearsal on a copy of the user's database preserved all 3,432 rows
across 14 existing tables. Browser fixture checks covered checkpoint navigation,
failed loads, explicit review confirmation, separate drills, escaped candidate
text, and visible capture failure without losing saved results.

No live external capture or model call was performed. Existing history is not
repaired retroactively. Old captures without menu_reads cannot supply exact
historical coverage. The separate emit_vocabulary and llm_elevate maintenance
workflows were not redesigned; this repair does not close every audit item or
establish the empirical quality of future trend conclusions. Run live diagnostics
before treating the MVP as submission-ready.

## Partial outcome presentation

The user-facing status bar and latest-attempt card call internal `incomplete`
results “Partial”; exit 22 and the internal state remain unchanged. The status
bar is amber and names the missing coverage or failed stage. Published results
remain available; snapshot availability is shown separately. The final partial
capture summary logs a warning. Individual stage errors retain their error
severity, and fatal captures remain Failed/red. Coverage cards and historical
records are unchanged. No venues were deactivated for this presentation change.

## Baseline promotion correction

The shipped store retains historical baseline evidence denominators totaling 231,
but its delivered active roster has 74 baseline menu bodies. Promotion completeness
now requires a nonempty baseline body for each active venue ID, matching the
existing baseline resolver's roster scope. It does not use historical evidence
menu_total values or accept unrelated bodies as substitutes. Missing baseline
content still refuses novel intake. A new active venue requires baseline content;
changes to the active panel change the verification scope and should be deliberate.

Validated on a temporary copy of the shipped store: 74 bodies accepted despite
legacy total 231, an absent fixture promoted through the shared control, a known
baseline term detected, and a missing body refused. External backfill was disabled.
The source database was hash-verified unchanged. The 21-test capture suite passes,
including expanded coverage for wrong venue IDs and blank fallback content.

## Interrupted-worker audit recovery

When status polling or a new reservation detects a stopped queued/running worker,
the attempt becomes failed and one error event is inserted in the same database
transaction. The entry identifies the attempt, last recorded stage, and exit 20;
it records detection time, not an inferred exact crash time. Repeated polling
does not duplicate it. Already-terminal historical attempts are not backfilled.
The audit UI follows the latest attempt tag, even if no checkpoint was published;
Explorer selection and the latest-saved-data timestamp retain their existing scope.

## Stopped-attempt temporary-file cleanup

New staging folders are named capture-<attempt UUID>-<random suffix> beside the
main database. Recovery first commits the failed attempt and audit entry, then
removes only folders with that exact validated attempt UUID, after another worker
liveness check. It does not follow folder symlinks, sweep by age or capture tag,
or touch legacy random-name folders, backups, or snapshots. Active attempts and
same-tag retries have separate UUIDs and remain protected. Already-published
results remain in the main database even if the interruption was during snapshot
creation. Deletion failure produces a warning and leaves manual cleanup to the
operator without blocking the next capture; polling does not repeatedly retry it.
No existing user files are cleaned as part of installing this code.

Interrupted staging content is discarded on recovery, so it is not retained as a
diagnostic artifact. Logs and the failure record remain. Regression coverage uses
scratch stores and simulated stopped workers: active folder preservation,
interrupted latest-tag refresh and retry, post-publication failure, symlink
exclusion, warning on deletion failure, and no cleanup before failure commit.
The capture suite now passes 25 tests; live UI/crash testing is still separate.

## Bluesky omitted-total handling

A successful search with an explicit nonnegative integer hitsTotal, including 0,
is a measured count. Missing/null totals, negative or noninteger totals, and
empty post lists without a total do not establish measured volume. The same
validation now applies to all three required windows, including the prior
30-day window that previously could be missing without marking the token
unmeasured. Missing required totals therefore contribute a channel gap and a
Partial outcome, rather than silently manufacturing zero or reporting complete
measurement. Valid individual window measurements may remain stored, but the
combined token evidence is not reported as fully measured.

Upstream evidence reviewed: Bluesky's search implementation allows undefined
hitsTotal and filters posts during hydration/presentation. An empty returned
list is not a guarantee of zero indexed matches:
https://github.com/bluesky-social/atproto/blob/main/packages/bsky/src/api/app/bsky/feed/searchPosts.ts
This source review does not prove that zero-result requests omit totals on the
team's deployed provider. No authenticated provider query was made in this pass.
The appropriate live diagnostic is to retain redacted response shapes for empty
and nonempty searches, including window, total availability, and cursor presence;
never retain session tokens. Do not replace missing totals with page lengths.

Validation: 10 D13 response/prompt tests and 25 capture-integrity tests pass,
using fixture responses and scratch stores. No historical counts are rewritten.


## Report grounding and evidence-vector refinement

Both report paths now share one set of reporting rules. This resolves the old
conflict between incomparable channel units and instructions to say which channel
leads, corrects Bluesky's geographic description to platform-wide (not US-filtered),
and limits saturation language to the qualifying metro panel. The on-premise bar
manager audience excludes retail advice and unsupported inventory, sales, maturity,
and regional-taste claims. Wording variation and the prohibition against repeating
sentences remain. Observed growth uses literal counts and periods; the prose does
not restate numerical gate formulas or round small counts into doubling/tripling.

The existing evidence-vector renderer supplies monthly media facts from the stored
flag evidence: the qualifying adjacent pair and each month's two same-month prior-
year counts. It does not query today's mutable media series to describe an older
capture, mix these counts with the short-window news snapshot, or use the first
three unrelated historical gate hits. Missing stored comparisons remain unavailable.
No new tables, migrations, detection thresholds, capture/refresh changes, or saved
report rewrites are involved. New wording applies when reports are generated.

Offline validation: 13 report-memory checks, 10 D13 checks, and 3 new grounding
checks pass. The new checks cover qualifying-pair selection, year rollover, missing
comparison counts, both report paths, and retained style instructions. Live prose
is evaluated separately using throwaway stores and synthetic evidence, including
one-metro saturation, unequal channel units, five-versus-two monthly story counts,
and a second capture with prior-report context. Successful model calls alone are
not counted as semantic passes.

Live evaluation: nine course-model generations across three prompt revisions
(two batch captures plus one per-entity report in each round, temperature 0.6).
The final three use literal five-versus-two counts and localize saturation to the
New York panel; they do not rank posts against stories. Remaining factual issues
include naming a short-window news snapshot as a media-gate result, unsupported
claims about the reader's own menus, overstatement of low-count momentum, and
confusing current absence with baseline absence. These are NOT semantic passes.
Retain human review of generated reports for MVP use; prompt instructions are
not an enforced factual validator. Full synthetic samples, prompt hashes and
review findings are in REPORT_PROMPT_EVALUATION_2026-11-30.json. No existing
production report was regenerated or replaced.

### Single-pass instruction cleanup — December 1, 2026

the back-end lead approved retaining one generation call and deferring the experimental
correction pass. The capture-wide report now uses a soft target of about 500
words, allowing additional space for entity coverage and necessary qualifications.
Entity names alone belong in headings; qualifying channel/metro scope belongs in
prose. Factual accuracy and qualifications explicitly outrank interpretation,
wording variety, and brevity. Factual description without an added interpretation
is permitted. The variation and no-repeated-sentence requirements remain.

This is instruction cleanup, not a validated accuracy improvement. The brief
follow-up experiment used eight calls: three fresh unlimited drafts, two
corrections of the new small drafts, a saved relatively sound draft correction,
and a saved capacity draft corrected with/without the 400-word instruction.
All three new drafts contained identified material errors. Four of five corrected
outputs had no clear material error identified, but one retained a geographic
error and introduced an incorrect national scope for social signals. Corrections
also exceeded the edit-only mandate. The paired capacity outputs were 1,165 and
1,521 words with no clear factual advantage from removing the limit. The soft
500-word target itself was not live-tested and is a presentation judgment.

The endpoint, temperature behavior, 8,000-token completion allowance, timeout,
DB schema/records, UI, and existing saved reports are unchanged. New captures or
explicit report regeneration receive the revised prompt. Existing report-memory
checks (13) and evidence-grounding tests (3) passed; they do not establish prose
accuracy. No extra live requests were made for this text-only cleanup.

### Submission documentation alignment — December 1, 2026

Following the audit against implementation `3773dad`, the back-end lead approved documenting
the delivered artifacts and imperfect construction methodology rather than
rebuilding the corpus/database. README and spec §14 disclose manual interventions,
selection/coverage limits, incomplete construction reproducibility, and the
vocabulary generator's inability to preserve all later JSON-only corrections.
The correct lime/coconut/basil entries remain untouched; regeneration is not a
submission/setup step. Seed likewise does not reconstruct the supplied store.

Spec/runbook corrections remove obsolete branch/startup instructions, positive-only
evidence rationale, guaranteed lifecycle/report outputs and deferred-feature
claims. Capture units, PARTIAL display/internal incomplete status, optional
classification and current single-pass reporting are clarified. Experiment and
merge-plan addenda distinguish their historical results from later decisions.
The eight-call follow-up remains summarized here; its raw bundle is local only.

This change edits documentation only. No production code, UI, vocabulary, database
records or stored reports are changed. The audit's 40/40 synthetic result is dated
evidence, not a new live capture, narrative-accuracy study or UI validation.

### Native Windows capture portability — December 1, 2026

the QA lead reported that native Windows capture fails at the unconditional `fcntl`
import and that subsequent PID polling would terminate the worker. The original
code contains both paths. Python documents that Windows `os.kill` treats signals
other than its console-control exceptions as termination, including zero:
[Python process-control reference](https://docs.python.org/3/library/os.html#os.kill).
WSL uses the Linux path; a WSL capture does not validate native Windows behavior.

The narrow repair uses `msvcrt` non-blocking byte-range locking on Windows and
retains `fcntl.flock` on POSIX. Both platforms keep the same short operation
exclusion and retry message. The Windows lock always acquires/releases byte zero,
including an empty lock file; no lock-file deletion or initialization race is
introduced. See [Python locking reference](https://docs.python.org/3/library/msvcrt.html#msvcrt.locking).

Both capture-status paths now share `monitor/process_state.py`. Windows opens a
process handle with SYNCHRONIZE rights only, polls it with a zero-timeout wait,
and closes the handle; it never calls `os.kill`. A signaled process is dead;
a missing PID is dead; access failures or uncertain results conservatively retain
the live status, avoiding false recovery/cleanup. POSIX retains its signal-zero
probe. This does not add process-identity/start-time tracking, so PID reuse remains
a limitation of the existing PID-based design. See Microsoft's
[OpenProcess](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-openprocess)
and [WaitForSingleObject](https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-waitforsingleobject)
contracts.

Validation on macOS: 10 portability tests and all 25 capture-integrity tests pass.
The new suite checks Windows API branches with mocks (including no kill call,
handle closure, access errors, contention and unlock-on-exception), plus real
local child-process polling/recovery and cross-process lock exclusion/release.
Tests use scratch stores only. There are no new dependencies, schema/data changes,
UI changes, provider calls or LLM requests.

**Historical pending note; superseded by successful Windows runs recorded in SUBMISSION_ACCEPTANCE_2026-12-01.md.** On the repaired checkout, run
`python -m unittest scripts.synth.test_capture_portability -v` from native Windows
Python (not WSL), then use a copied prepared store for a UI capture. Confirm that
repeated status polling leaves the capture running and a second operation cannot
bypass the lock. The suite's POSIX-only test is expected to skip on Windows.
Only then describe these fixes as verified on native Windows; this is not a claim
of exhaustive Windows compatibility. Continue WSL diagnostics separately.

### Windows follow-up: output, preparation paths and snapshot collisions — December 1, 2026

Three additional fixture-reproduced defects received narrow repairs:

- **Diagnostic output:** the UI worker explicitly inherits a UTF-8 output setting;
  CLI capture initialization configures UTF-8 when the stream supports it. Capture
  progress/completion prints and the unbound-events console fallback are best-effort:
  legacy encoding and broken output streams cannot turn a saved outcome into a
  failed capture. Durable database events still retain their existing error behavior.
- **Preparation paths:** the backup/preparation helper constructs its read-only SQLite
  URI with `Path.resolve().as_uri()`, escaping `#`, `%`, spaces and Unicode, and
  explicitly closes the fingerprint connection. The previous raw-path interpolation
  could inspect/create the wrong file when `#` swallowed the URI query. No stored
  record or migration behavior is changed by this fix.
- **Case-only tags:** capture guards reject case-insensitive snapshot filename
  collisions against recorded evidence/snapshot tags and existing artifact names.
  Direct snapshot callers also check before replacement. `RoundA` followed by
  `rounda` is refused (exit 24); exact latest-tag refresh still works, while existing
  historical-refresh restrictions remain. Existing snapshot filenames are unchanged.
  This protects case-insensitive Windows and macOS filesystems without a naming
  migration or a new UI surface; the existing refusal message is used.

Validation: 10 new filesystem/output regressions, 10 portability tests and all 25
capture-integrity tests passed on macOS (45 total). Tests exercise legacy cp1252/
cp437 streams, an unusable output sink, UTF-8 child launch, escaped paths/read-only
failure, backup preservation, collision refusal before publication, orphan artifacts,
direct snapshot protection and exact/latest refresh. Existing integrity-test SQLite
contexts now explicitly close their scratch connections for Windows cleanup.

No production database, vocabulary, schema, dependencies or UI markup changed.
Windows execution subsequently passed; the reproduction command is retained below:

```text
python -m unittest scripts.synth.test_capture_filesystem scripts.synth.test_capture_portability scripts.synth.neg_capture_integrity -v
```

Then exercise a native UI capture and partial/refresh path on a copied prepared
store. These checks do not certify exhaustive Windows compatibility or resolve
filesystem path-length limits, PID reuse, or unrelated provider/report limitations.


## Planned submission acceptance checks — December 1, 2026

**Execution update:** items 2–4 now passed the scoped offline checks on macOS.
See [results and limits](SUBMISSION_ACCEPTANCE_2026-12-01.md) (51 tests including
existing regressions). Native Windows subsequently passed; live UI interaction checks remain pending. The
plan below is retained as the pre-execution acceptance contract.

**Pinned plan; not an execution record.** the back-end lead approved retaining items 2–4 for
later execution. Item 1 starts by reviewing the QA lead's already-started live run, then
fills evidence gaps with a focused follow-up capture. Implementation baseline:
`bee7f27` on PR18. Record the actual tested commit; if it differs, assess the delta.
Preserve the testing lead's historical results on `b9db2bf` as dated evidence.

This scoped acceptance plan updates the expectations in
[issue 12](https://https://github.com/the research lead/bev-trend-monitor/issues/12), without claiming
the original exhaustive stress matrix has passed. No new test was run to create
this plan. Use copied prepared stores and scratch fixtures; preserve submission
records and frozen artifacts.

### 1. Review the live run, then fill interaction gaps — completed; see closeout record

After the QA lead finishes, inspect the saved checkpoint, attempt/stage events, coverage,
flags, report, snapshot receipt and available UI notes. These can establish the
outcome after the run. A successful capture alone cannot establish behavior during
reload, tab switching or use from another browser session. Unrecorded checks stay
NOT RUN. Do not require the QA lead to reconstruct observations he did not make.

If needed, start one focused follow-up UI capture on a copied prepared store:

- Record commit, OS, Python/browser versions, store origin and starting checkpoint.
  Native Windows and WSL are distinct environments; WSL is Linux evidence.
- While capture is active, reload, switch Explorer/Operations and open a second
  browser session. Check truthful progress and that polling does not stop the worker.
- Attempt a second capture and a review mutation while the first is active; confirm
  refusal without duplicate work or changed review records. If controls disable the
  attempt, record UI exclusion only; item 2 tests backend concurrency separately.
- After completion, inspect the selected saved checkpoint's report/flags/coverage,
  latest-attempt audit and snapshot outcome. Review report claims against evidence.
  Record screenshots/logs and attempt/tag IDs; do not require flags to be generated.

Before declaring native Windows verified, also run the three regression modules
listed immediately above this section using native Windows Python. Report actual
passes/skips; the POSIX-only test may skip. Existing macOS results are not native
Windows execution evidence.

### 2. Simultaneous launch exclusion — passed; original plan below

Use offline stubbed workers and disposable stores for two genuinely simultaneous
launches: different tags, then the same tag. Expect one winner and one busy/refused
attempt, no second worker/publication, and intact prior records. Busy can surface
as reservation exit 23 or the short operation-lock busy response; do not require
identical exit codes across layers. Existing sequential reservation tests and
cross-process lock tests do not by themselves prove simultaneous end-to-end launch.

### 3. Failure boundaries and retry — scoped checks passed; original plan below

Reuse existing regression fixtures first; add only missing integration coverage:

- Interrupted latest-tag refresh before publication preserves the prior checkpoint.
  Recovery records failure once and cleans only eligible attempt-owned temporary
  files. Use platform-appropriate termination, not a Windows requirement for kill -9.
- Snapshot failure after publication retains saved results, removes stale freeze
  metadata and identifies the checkpoint as not successfully frozen/partial.
- Report timeout or empty output is represented honestly. Retry after the active
  attempt ends; verify successful retry without duplicate checkpoint publication.

Record which cases existing tests already cover rather than repeating every stage
kill or making repeated paid provider/model calls.

### 4. Small offline history and event-volume check — passed; original plan below

Run four fixture captures and an allowed latest-tag refresh. Check checkpoint
selection, replacement without duplicates, and preservation of other checkpoints.
Seed 10,000 mixed-tag events; verify the latest-attempt audit returns the newest
50 in the intended order with bounded response size. Measure local response time
and record environment/results; agree a useful local budget before judging speed.
There is no UI pagination requirement. Avoid building new UI for this test.

### Expectations and completion criteria

- PARTIAL is an acceptable, truthful outcome when sources fail; internal incomplete
  and exit 22 remain. Do not disable venues simply to obtain a green completion.
  ANVIL's formerly configured food-page URL produced recurring menu failures.
  Its replacement PDF is prepared locally; successful ingestion remains unverified. A coverage target such as 90% does not change runtime completeness.
  For an accepted frozen checkpoint, verify publication and snapshot receipt,
  document menu gaps, and assess every other error/incomplete stage separately.
  A blanket exit-0 / zero-error requirement from the older testing plan does not
  apply to this accepted coverage limitation; other failures are not waived.
- The selector is capture history, not immutable snapshot playback. Explorer's
  report and flags follow the selected checkpoint; Review Queue and Watched Set
  are current operational views. Audit follows the latest attempt, including failures.
- One capture-wide report is expected. A successful stored report loads without
  regeneration. Capture completion does not certify factual prose accuracy.
- Queue admission/ranking is not a guarantee that every semantically real drink
  surfaces. Threshold precision remains a forward-calibration limitation.
- Defer 8–12 live captures, broad browser/viewport matrices, load soaks, repeated
  monster-menu tests without extractor changes, and another broad LLM experiment.
- Label each result PASS, FAIL, NOT RUN or ACCEPTED LIMITATION, with expected/actual
  behavior and evidence. A planned check or accepted limitation is never a pass.
- Acceptance means no known blocking defect in capture, publication, recovery or
  review on the declared tested platform. It does not mean zero defects, exhaustive
  compatibility, or validated trend precision. Document remaining limits for graders.


## Report retry outcomes and settings — December 1, 2026

Implemented after the offline acceptance run: report reads that retry a previously
stored unavailable/error report now add a `report_retry` audit event with
“Report retry succeeded” (info) or “Report retry failed” (error), tied to the
capture tag and report entity. Existing underlying generation-failure events are
retained. Successful stored-report reads do not regenerate or add retry events;
reads deferred during an active capture do not add retry outcomes. A first
report generation with no prior row is not labeled a retry.

Both capture-wide and legacy per-entity on-read generation now pass the configured
`LLM_TEMPERATURE`, matching capture-time generation instead of leaving temperature
to the endpoint default. No model/prompt/budget or schema changes are introduced.

The existing Trend Report area explains that generation/retry updates the live
report only, leaves the original capture outcome and frozen snapshot unchanged,
and does not verify factual accuracy. No new component or explicit retry button
was added. Existing browser caching/reload behavior remains. The audit UI still
shows only the latest attempt's tag: a historical report retry is recorded under
its own tag and may not appear in that default audit view.

Validation: 32 offline tests passed (7 scoped acceptance tests plus 25 existing
capture-integrity regressions). Checks cover failed/successful batch retries,
configured temperature in requests/provenance, one audit outcome per retry,
no additional event/model call on cached successful reads, legacy entity retries,
active-capture deferral, unchanged evidence/attempt counts and byte-identical
frozen snapshots. Extracted app JavaScript passes `node --check`; diff whitespace
checks pass. Browser fixture assertion was extended for the new wording, but its
execution was blocked at Chromium launch by local environment permissions
(TargetClosedError / EPERM); rendered browser verification remains pending.
All tests used disposable stores and mocked providers. No submitted store,
alias/vocabulary, or frozen artifact was edited. Publication follows this validation record.


### ANVIL source repair — 2026-12-01; fetch/scan and full UI capture passed

The active store's venue 44 (ANVIL, Houston) now points to the PDF linked by
https://www.anvilhouston.com/ under MENU:
https://www.anvilhouston.com/_files/ugd/7c113c_0cfbd3db392949babeae1a85c157f1f7.pdf
The old `/bar-food` address is replaced and `menu_class` is `pdf-menu`.
This is a source correction for the same venue, not a roster substitution.
Frozen roster CSVs, baseline evidence, prior captures and snapshots are unchanged.
The PDF was readable through web inspection; the application fetch/extraction
path has NOT yet been tested. No parser or completeness rule was changed.

After pending fixes receive approval, add this focused check before the full UI run:

1. On a disposable store, use the production fetch and ingest path with the new
   ANVIL URL. Record redirects, response/content type, extracted text size and
   saved menu-read outcome. Confirm readable beverage content, not merely HTTP 200.
2. Compare representative extracted cocktails and ingredients against the PDF,
   covering originals and classics on multiple pages. Inspect actual tracked-term
   matches, menu-body boundaries, and a few nonmatches; food-only or truncated
   extraction must not pass. Review any floated candidates separately from matches.
3. Confirm one readable ANVIL venue contributes at most one venue incidence per
   tracked term and one unit to Houston's readable-venue denominator. Record the
   actual coverage delta; other venue failures may still make the run Partial.
4. During the approved UI capture, confirm ANVIL's saved menu-read result, Houston
   coverage, selected-checkpoint evidence, audit outcome and snapshot receipt agree.
   Compare against the known PDF examples, not just a green status card.

Changing a source from a food page to a full beverage menu can create apparent
first sightings through improved coverage. Interpret those as source-coverage
changes where applicable, not proof of new menu adoption. Keep the historical
baseline intact. The PDF's hashed address can change when the venue replaces it;
recheck the homepage menu link if it later fails. The original checks below were planned before execution; the following execution update records which have since passed.


**Execution update — 2026-12-01:** All 54 scoped offline regressions passed on
macOS after the queue-count and retry-event fixes. ANVIL's replacement PDF was
fetched using production `fetch_text` (25,074 characters; menu region 12,737),
then ingested through `Ingester.ingest_menus` in a disposable copy with only
ANVIL active. The saved menu read was `ok`; 17 tracked terms each produced one
sighting. Representative originals/classics including Pliny, Margarita,
Japanese Highball and Espresso Martini survived extraction. The fetched text
was reused for ingest to avoid a second network request. No channels, LLM or
full UI capture ran. This checks download, extraction and scan viability;
full-checkpoint denominator/UI/snapshot checks remain pending. The Windows
workflow runs the same offline modules on Python 3.11 and 3.14 without secrets;
its actual results must be recorded separately.


**Final closeout update — 2026-12-01:** The earlier pending UI and ANVIL
checkpoint checks above are now superseded by
[the completed closeout record](CLOSEOUT_CHECKS_2026-12-01.md). The UI-launched
capture saved a report and a verified frozen snapshot, with 72/74 readable menus;
ANVIL succeeded and Houston's evidence denominator was 11. Two unrelated failed
menu fetches produced the accepted Partial outcome. Reload, second-tab status,
navigation, capture-time mutation refusal and responsive layout checks passed.
Consolidated macOS and expanded Windows checks also passed. Deferred issue #12
cases remain explicitly deferred; successful report rendering is not factual
certification. The submitted baseline store was not replaced with test data.
