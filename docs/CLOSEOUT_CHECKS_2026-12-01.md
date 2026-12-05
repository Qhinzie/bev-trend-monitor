# Submission closeout — 2026-12-01

Implementation under live test: `37a8dbc` (runtime identical to `6ee1d7b`).
Isolated worktree: `work/ui-closeout`, localhost port 7862. The supplied store
was copied by checkout; 74 active venues, 25 active tokens, empty review queue.
Private evaluator credentials are supplied only through the process environment.
No keys are retained here. Capture launched through the shipped UI with tag
`2026-12-01T21-55-48-077371Z`.

## Consolidated offline checks

- 91 tests plus 27 subtests passed via pytest across integrity, report-memory,
  D13, capture-integrity, acceptance, portability and filesystem modules.
- Standalone radar-noise runner: 30/30 passed. Its checks are inside `main`, so
  pytest discovery alone does not execute these cases.
- Deterministic engine runner: 40/40 scenarios passed.
- Standalone menu-path validation: ALL PASS, including updated B3 coverage copy.

Two test-only defects were found and corrected: D13 did not scope its event
log to its own temporary database; the single-word tombstone test wrote to the
repository vocabulary. The latter now uses a temporary vocabulary and redirects
its reader as well as writer. The exact original vocabulary was restored, and
the full combined suite reran successfully without a vocabulary diff.
These test fixes do not change the application tested by the live run.

## Live observations — completed

- Capture initiated by the UI, not by directly invoking the capture endpoint.
- Reload during ingest: capture status recovered, same tag remained running.
- A second in-app browser tab independently displayed the running capture.
  This is a second page, not evidence from a different browser profile.
- Navigation through Operations, Review Queue and Watched Set retained progress.
- Attempted Add Token (`negroni`) refused with a visible capture-running message.
- Menu stage: 72/74 reads succeeded. ANVIL succeeded with its replacement PDF.
  Failures: 13 CELSIUS read timeout; 1886 Humble Backyard HTTP 403.
- Finished at 22:19:49 UTC (about 24 minutes), with internal `incomplete`, exit 22,
  `published=1`, `snapshot_saved=1`; the reason is menu coverage only.
- Both tracked attention channels completed 25/25 tokens with no errors/refusals.
  The report rendered successfully; five entities have five channel-qualified flags.
- Landing shows Partial and checkpoint frozen, restores Capture & Refresh, and
  updates Data as of to 12/01/2026. The second tab received completion too.
- Operations shows 72/74 readable; Houston 11/13. Stored Houston evidence uses
  11 as its denominator; ANVIL has `ok` and at most one sighting per tracked term.
- Audit Log shows final WARN with the Partial reason and snapshot completion,
  even when Operations had selected baseline history.
- Snapshot SHA-256 matches its manifest. All 150 evidence rows, five flags, one
  report and 74 menu outcomes for this tag match between live and frozen databases.
  The frozen attempt also records `incomplete`, published and snapshot saved.
- All pre-existing evidence, flags and reports are preserved. Only the disposable
  test store received capture records; no captured database is committed.
- After capture completion, the test server was restarted with the published
  legacy-label change. Reload retained the completed status. Selecting baseline
  rendered the explicit legacy denominator label; current capture coverage stays
  72/74. This label check did not rerun the capture.

## Newly observed presentation concern

The baseline Operations card displays 74/231 readable menus and legacy per-metro
counts derived from historical evidence denominators. It explicitly says legacy
fetch outcomes were not recorded, but the wording still resembles current-panel
coverage (the active panel is 74). Preserve the historical data; a narrow label clarification is approved and published in `528a947`. A new
regression confirms legacy labels differ from actual capture coverage. The earlier
baseline promotion fix (74 active venue bodies, not the legacy total 231) remains
intact; this is a display omission, not a calculation regression. This does not describe current capture
coverage and is not a reason to rebuild baseline artifacts.

## Scope retained

Original issue #12 is not exhausted. Broad load/soak testing, every-stage process
kills, all browser/viewport combinations and universal factual accuracy remain
deferred. Audit pagination, historical queue playback and per-drink report UI
checks are superseded by accepted MVP design. Historical stress and capture
results remain tied to their actual tested commits.


### Responsive UI observations

The user noticed the landing status bar below the decorative strip. `showScreen`
was moving it outside the landing wrapper; the fix returns it to that wrapper.
The updated HTML was applied to the test worktree without changing/restarting
the active capture worker. Verified placement after reload and mobile transitions
through Explorer, Queue, Operations and logo return to landing.
At 390 px and 1440 px the page width equals viewport width. At 768 px the header
initially overflowed by 9 px; wrapping the header at the existing 900 px breakpoint
removed that overflow. Active-stage detail text lacked a contrasting default in
day mode; it now uses the existing light console color, retaining status overrides.
Rechecked all three widths. Browser viewport override was reset afterward.
These are in-app browser checks, not a full cross-browser certification.

## Expanded Windows checks

[Actions run 46756145402](https://Actions run (see repository checks)) passed at `528a947` on native Windows with Python 3.11 and 3.14. Each passed 90 tests plus 27 subtests, with one POSIX-only test skipped; radar checks passed 30/30, engine scenarios 40/40, and menu-path validation ALL PASS. The subsequent `f4f4e39` changes affect only responsive CSS and were checked in the in-app browser as described above.

## Interpretation limits

The generated report was displayed and frozen successfully; this is an availability
and checkpoint-consistency check, not certification of factual prose. For example,
it describes menu presence and then recommends watching for first listings in
some of those same markets. Existing factual-review limitations still apply; no
additional report-generation or correction regime was introduced for this closeout.
The two menu failures remain visible and produce the accepted Partial result.
Source replacement can create apparent first sightings through better coverage,
so ANVIL's new observations are not proof of new adoption.

## Focused browser matrix — responsive smoke checks completed

Executed against the approved saved capture, using commit 5c07ca6
plus local CSS repairs. Safari 26.6.2 responsive mode was inspected at
390×844, 768×900 and 1440×900. Landing/status-bar layout, report and flags were
inspected across these sizes; additional phone checks covered expanded evidence,
baseline/capture selection, queue-empty state, Operations, audit messages and
reload. Day/night views were inspected on phone and desktop. Reload returns to
the landing page and default day theme; the saved capture remains available.

Two shared CSS issues were repaired locally: queue-specific column hiding had
also hidden the phone Flags drill and audit-message columns; desktop heading
rules overrode the phone heading alignment and size. Queue compaction is now
scoped to the queue, phone flags retain a visible drill control, and phone page
headings align left. Safari and the in-app browser confirmed the heading fix.
The watched roster remains a horizontally scrollable table at phone width.
The in-app browser scrolled its Retire control into view and opened Confirm?;
the confirmation was not submitted. Physical touch/swipe behavior was not tested.

Chrome's initial automation failure cleared on a later attempt. Visible Chrome
152.0.7977.65 checks covered 390×844, 768×900 and 1440×900: landing/report/flags
layout, phone evidence expansion and scrolling, phone audit messages, Operations,
tablet baseline-to-capture selection, queue-empty state, phone/desktop themes,
and reload. This was a focused smoke pass, not every action at every size.

A third shared CSS repair removes the unused ten-column header when the queue
is empty, so its message fits rather than extending beyond the tablet card.
Verified visually in Chrome at tablet/desktop size and measured in the visible
in-app browser at 390 and 768 pixels (card scrollWidth equals clientWidth).
Populated queue review actions were not retested against this empty artifact.
No substantial Safari-specific repair was identified; Chrome-only support is
not warranted by these findings. Browser emulation does not certify iOS devices.
No live capture, report regeneration or queue mutation was performed for this
pass. Physical devices and exhaustive browser coverage remain outside scope.

## Deployment handoff — pending decision and verification

The real capture above was published automatically into its isolated working
store. It has not been adopted as the submission's operational store. Normal
captures already copy the current store into staging, publish the capture's
records back transactionally, and freeze a checkpoint. Subsequent captures use
that accumulated history. Frozen baseline records remain distinct.

Proposed handoff: preserve the existing submission store, check for intervening
roster/review/data changes, validate the post-capture working store and its
checkpoint bundle, then adopt that store as data/monitor.db in the designated
deployment. Verify next-capture history inputs on an offline disposable copy
before adoption. Keep the frozen checkpoint and manifest unchanged. Do not
replace an independently updated deployment store without reconciling its changes.
This handoff has not yet been performed.

### Required queue gate and history-navigation check

Before another live capture, review every outstanding candidate: capture_guard
refuses ANY nonempty unreviewed queue, not only a full queue. This saved capture
has 25 queued candidates. Resolve them through promotion, vocabulary addition or
dismissal with recorded reasons; do not bypass the gate or silently clear records.
Queue review is not required merely to package or browse this completed capture.
Preserve its frozen checkpoint; review decisions belong to the operational store
and associated alias/vocabulary files.

The handoff verification must also exercise baseline → saved capture → baseline
in the UI and confirm the correct report, flags, evidence and status for each
selection. Queue and watched-set views retain their current operational scope.

## Handoff verification and local adoption — completed

Remote PR18 head rechecked at `16770f1`; no data/aliases/vocabulary changes
since the capture checkout. SQLite integrity passed. Original venue/entity/media
baseline rows are unchanged; all prior evidence, sightings, flags, reports, menu
bodies and channel baselines are preserved. An offline disposable next-capture
probe confirmed all 25 menu-prior totals include this capture, all 25 latest
Bluesky seven-day values belong to it, and prior-report lookup selects its tag.
The probe was discarded and never entered the adopted database.

UI history navigation verified baseline empty report/flags → saved report/five
flags → baseline, with captured tequila evidence drill and historical Operations
coverage. The new operational store was adopted locally as data/monitor.db, with
the original saved outside Git. Frozen artifacts were copied unchanged into
data/snapshots. No queue decisions have been applied and no second capture ran.
The handoff is included in the approved submission-artifact change.

### Consistent status-bar layout on all pages

Moved the explorer console into its existing .wrap container, matching landing.
At viewport widths 390/768/1440, all four top-level views now have identical
console widths of 362/720/1112 px and left offsets 14/24/164 px respectively.
No console or page overflow was observed. The browser override was reset.
The shared container also serves the Flags, Watched Set and Audit Log subviews.
This is a presentation-only change; capture/report/database logic is unchanged.

### Approved queue review — applied locally

Applied eight reference-vocabulary additions (Buffalo Trace, Taylor Small Batch,
Weller Special Reserve, vanilla, single barrel, small batch, served carbonated,
served frozen) and seventeen dismissals with recorded reasons. Queue is empty,
25 watched terms remain, and capture_guard accepts a new unique tag. Reports
and all frozen artifact hashes are unchanged. No second live capture was run.
A local submission data overlay includes the reviewed operational store, matching
aliases/vocabulary, untouched frozen artifacts, installation instructions and
SHA-256 checksums. The approved submission-artifact change includes these data/reference/UI updates
and explicitly tracks the three frozen checkpoint files.
