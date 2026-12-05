# Offline submission acceptance results — December 1, 2026

**Result: PASS for the scoped offline checks (pinned plan items 2–4).**
Implementation tested: `15b2d59744fe4248749f1ad679e0d4027f396ed1`
(PR18; documentation-only successor to implementation `bee7f27`). New test
harness was an uncommitted addition during the run; unrelated local source-credit
and evaluator-setup documentation drafts were present. No production source,
UI, schema, vocabulary, alias or submitted database changes were made.

Environment: macOS 26.6.2, Apple Silicon, Python 3.12.14. These are native macOS
results, not native Windows or browser-interaction evidence. No live providers,
credentials, model requests or production-store operations were used. Fixtures
redirect store/data/aliases/snapshots/vocabulary into temporary directories.
Socket connections are blocked in the new tests; supplied network responses are
simulated. The tracked submission store/aliases/vocabulary have no Git diff.

## Outcomes

| Check | Result and evidence |
|---|---|
| Simultaneous API launches, different tags | PASS. Two separate API processes synchronize immediately before reservation. Exactly one response succeeds and exactly one worker stub is launched; the other returns an operation-busy response. One reservation exists, no new checkpoint is published by the stub, baseline records are preserved, and a concurrent add-token mutation is refused. |
| Simultaneous API launches, same tag | PASS with the same exclusion and preservation checks. The busy response has no mandatory numeric exit; this matches the pinned plan. |
| Interrupted latest refresh | PASS. A real child process begins a staged refresh of an existing checkpoint, then is terminated during menu fetch. Recovery marks it failed, emits exactly one recovery event across repeated polls, removes its staging directory, preserves prior evidence/flags/reports/menu bodies and snapshot bytes, and permits a successful retry. |
| Snapshot failure after publication | PASS. A latest-tag refresh publishes changed evidence; an injected snapshot error produces Partial/exit 22, published=true, snapshot_saved=false and no stale snapshot metadata. The older physical snapshot file remains unchanged. |
| Report timeout and empty content | PASS for both failure cases. Capture saves Partial with an error report. After the capture ends, the report API retries successfully, a second read reuses the successful report without another model call, and evidence/attempt counts remain unchanged. |
| Four captures plus latest refresh | PASS. Earlier checkpoint evidence/flags/reports/menu bodies remain unchanged; latest evidence is replaced without duplicate rows, stale flags clear, one batch report remains, and the four snapshot tags persist. The state/report/flags APIs expose the selected history tags correctly. |
| 10,000 mixed-tag audit events | PASS. The state API identifies the latest unpublished failed attempt for the audit while keeping the latest saved checkpoint separately. Its newest 50 events are returned in descending order; total matches 3,334 relevant events. Response: 4,323 bytes, approximately 1.88 ms in this local run. |

The event check used a predeclared local budget of under one second and under
100 KB, with exact ordering/count assertions. This is one small local fixture
measurement, not a throughput benchmark, production SLA, browser rendering
measurement or proof of performance on other machines. No UI pagination is needed.

## Existing regression coverage and reproduction

The six new tests are in
`scripts/synth/test_submission_acceptance.py`. They reuse the isolated-store
fixture from `neg_capture_integrity.py`. The combined run also includes the 25
existing capture-integrity, 10 filesystem/output and 10 portability tests:
**51 tests passed in 2.288 seconds.** The new report test covers two failure modes
inside one test; do not describe it as 51 independent live scenarios.

```text
python -m unittest scripts.synth.test_submission_acceptance scripts.synth.test_capture_filesystem scripts.synth.test_capture_portability scripts.synth.neg_capture_integrity -v
```

[Retained execution log](SUBMISSION_ACCEPTANCE_2026-12-01.txt).
The launch test uses real concurrent API processes and a stubbed capture-worker
launch. The actual pipeline and publication are exercised separately by the
history, interruption and failure tests; this is not two concurrent live captures.

## Behavior to explain, not a new blocker

A successful report retry updates the live report but does not rewrite the frozen
snapshot or retroactively change the original Partial attempt. The test verifies
that the original frozen report still has its error status. Capture history is
not immutable snapshot playback, and the snapshot describes what was frozen at
the time. Similarly, a failed snapshot refresh can leave an older physical file;
current metadata correctly does not identify it as a successful new freeze.
Use snapshot metadata/receipts, not filename existence alone, for submission claims.

## Pending at the initial run — superseded in part below

- Subsequently reviewed: the QA lead's PR20 native Windows capture at `ae0ba58`.
- Subsequently completed: native Windows offline execution on Python 3.11 and 3.14.
- Browser reload/tab switching/second-session behavior during an active capture,
  plus any other gaps identified after reviewing the QA lead's notes.
- Live provider/report quality and human checking of generated factual claims.

The offline checks found no defect requiring a production change. They close the
scoped offline portion of items 2–4, not the original exhaustive issue 12 matrix
or the pending live UI acceptance item. No push or merge was performed.


## Follow-up: local and native Windows checks

Tested implementation: `6ee1d7b595fd8f9ef9b6b24244a673e03cf6e03e`.
This includes queue counting by distinct term, error-only report retry events,
and ANVIL's corrected PDF URL in the supplied store. Only the venue URL and menu
classification changed in the database; historical records were preserved.

- macOS, local Python 3.12: 54 tests passed (2.484 seconds).
- GitHub `windows-latest`, Python 3.11: 54 tests, 53 passed, one POSIX-only skip.
- GitHub `windows-latest`, Python 3.14: 54 tests, 53 passed, one POSIX-only skip.
- [Windows execution logs](https://Actions run (see repository checks))
  retain the precise runner environment and per-test results.

The first Windows attempt at `c6039da` failed because the offline test harness
blocked Windows asyncio's internal loopback socketpair. The test-only correction
permits literal loopback addresses while prohibiting external socket connections.
The full local suite and both Windows versions were rerun after this correction.
No application behavior was changed to resolve that harness failure.

ANVIL's live production fetch and scratch-store ingestion passed locally; see
MVP_CAPTURE_REPAIR.md for extraction counts, representative checks and limitations.
Windows checks use offline fixtures, not a live ANVIL fetch or provider credentials.
These results cover backend/API behavior, including concurrency, interruption,
report retry, filesystem and process handling. They are not a rendered browser
or full live-provider capture test. Those remaining checkpoint/UI and ANVIL full-capture checks subsequently passed;
see [the closeout record](CLOSEOUT_CHECKS_2026-12-01.md).


## Current closeout checklist (2026-12-01)

- **Passed:** scoped concurrency, interrupted-refresh recovery, publication and
  snapshot failure, report retry, four-capture history, 10K audit events, queue
  counting, process/filesystem regressions; local and Windows results above.
- **Historical evidence:** the testing lead's monster-menu and ingest/channel kill tests on
  `b9db2bf`; the QA lead's live UI capture on `ae0ba58`. Do not label these final-head runs.
- **Passed:** consolidated engine/scanner/radar/report-memory suites on macOS
  and Windows, plus the focused live UI run on a disposable copy. See
  [the closeout record](CLOSEOUT_CHECKS_2026-12-01.md) for exact commits, counts,
  responsive checks, the accepted Partial outcome and verified frozen checkpoint.
- **Deferred:** 8–12 live captures, sustained API load, every-stage process kills,
  exhaustive browser/viewport combinations and universal LLM factual guarantees.
- **Superseded expectations:** audit pagination, historical queue playback,
  retired rows remaining in the active watched set, and per-drink report controls.
  Current product behavior is the accepted MVP contract, not those older checks.

Issue #12 remains an historical exhaustive plan, not a claim that every scenario
passed. Its stress matrix is a comment within that issue. Scope this closeout to
current MVP behavior; preserve unexecuted scenarios as deferred, not passed.
