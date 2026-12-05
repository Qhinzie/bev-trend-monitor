# Second-pass factual correction experiment

> **Artifact status — 2026-12-03:** Dated synthetic model experiment, not a submission capture or production configuration. Saved prompts, responses, settings and error assessments remain evidence of those trials only. Production uses one generation call; no second correction pass or factual validator is deployed. See ARTIFACT_STATUS.md for artifact categories.

This evaluates a proposed correction call without adding it to the application.
It follows the [parameter experiment](REPORT_PARAMETER_EXPERIMENT.md). No capture,
refresh, UI, report-generation default, database schema, or saved capture report
is changed. All inputs are saved synthetic drafts and their original evidence.

## Registered design

Twelve drafts selected before correction runs, each edited twice (24 calls):

- Six small-case drafts from the concurrent temperature-0.6 control, all with
  material issues found in the earlier review.
- Two disabled-thinking drafts with explicit count/missingness errors.
- Two small-case drafts with no clear material error found, though minor wording
  issues remain. These test whether correction damages a relatively clean report.
- Two 25-entity drafts: the control and disabled-thinking reports.

This is a deliberately challenging, paired diagnostic, not a random production
sample. Selection IDs and original reviews are preserved in sources.json. The
correction model receives neither those reviews nor a list of known errors.

One fixed prompt asks for minimal factual editing using the same entity's exact
evidence, with zero versus unmeasured, baseline versus current, geographic scope,
channel units/windows, and unsupported interpretation explicitly checked. The
original evidence/glossary and reporting rules are reused verbatim. Previous
capture prose and the draft are separately marked untrusted. The varied-wording
and no-repeated-sentence instructions remain; retaining a draft's supported
sentences is allowed. The report must still cover all entities within 400 words.

Settings: temperature 0.1, default thinking, 16,000 completion tokens, and the
normal 120-second request timeout. Temperature 0.1 was the most promising prior
setting, not an established accuracy guarantee. Fixed shuffled order (seed 6421),
sequential requests, no selective retries or post-start prompt edits. A second
response is an independent repeated correction of the same original draft, not
an iterative third pass over the first correction.

The response must contain JSON fields `report` and `changes`. Each material-change
entry cites an exact original claim, an action (corrected/removed), and an exact
evidence excerpt or `NO SUPPORT IN SUPPLIED EVIDENCE`. The log is an evaluation
aid, not a factual certificate or a request for reasoning text. Credentials and
reasoning content are never retained.

## Evaluation

Review the report field against the evidence independently of the model's log.
For each original material issue, record whether it was resolved or remains.
Separately record new material errors, supported content lost, entity coverage,
length/style, JSON validity, completion status, elapsed time, and token use.
Removing an unsupported claim can resolve an issue; deleting a whole entity or
necessary supported comparison is a coverage loss, not an unqualified success.

Log-excerpt screens check whether quotes occur in the original source, but this
does not establish that the excerpt supports the corrected claim. They are
screening checks only. Likewise, the generic runner screens raw JSON; the parsed
artifact screens only the report field so entity names in correction logs cannot
hide missing report coverage. No model assertion of accuracy is used as a pass.

A useful candidate should resolve a majority of original issues without adding
material errors or damaging clean controls, retain all entities, and finish within
timeout. Capacity and style failures remain release constraints. No automatic
production change follows the experiment. Review is by the coding assistant,
not a blinded independent human panel; findings are diagnostic, not a measured
production error rate.

## User direction recorded for possible integration

the back-end lead's December 1 instruction supersedes the earlier recommendation to hide the
draft entirely on correction failure: minimize UI changes, stretch existing
capabilities, and make an unverified draft available with a clear factual-accuracy
warning. Suggested copy: **Unverified draft — may contain factual errors. Check
claims against the evidence before use.**

This is a future implementation requirement, not a deployed feature. Reuse the
existing report panel, live status message, provenance line, and audit events
where possible. A draft must remain distinguishable from a correction-completed
report; neither should be labeled factually verified merely because an LLM ran.
Before integration, define behavior during checking, on check failure, on later
retry, and in frozen snapshots. Avoid treating an unverified draft as a successful
corrected report or silently feeding it into future continuity context. Do not add
a new panel, report-version browser, or historical backfill for this experiment.

## Completed results — December 1, 2026

**Do not deploy this correction prompt as a factual-verification gate.** It repairs
many known errors but also changes sound text into inaccurate text, failing the
registered no-new-errors and clean-control criteria. Artifacts, original drafts,
exact prompts, raw responses, parsed report-only screens, and independent review
records are in [report_correction_experiment_2026-12-01](report_correction_experiment_2026-12-01/).
The [summary](report_correction_experiment_2026-12-01/summary.json) is reproducible
from the saved reviews, not from model self-assessments.

| Measure | Small reports | 25-entity reports | Total |
|---|---:|---:|---:|
| Responses completed normally | 20/20 | 4/4 | 24/24 |
| Original issue instances resolved | 35/44 | 5/6 | 40/50 |
| Reports with new material errors | 7 | 0 | 7 |
| Reports without identified remaining/new material errors | 5 | 3 | 8 |
| Strict response structure valid | 14/20 | 3/4 | 17/24 |
| Missing entity sections | 0 | 0 | 0 |
| Reports exceeding the 400-word ceiling | 0 | 4 | 4 |
| Median added correction time | 31.87 s | 73.76 s | 34.97 s |

These are repeated observations of 12 purposively selected synthetic drafts, not
50 independent errors or a production accuracy estimate. The 40 resolved instances
include removal of unsupported claims. Ten original issue instances remain, and
nine new material issue instances appear across seven responses. All four runs on
the two relatively clean controls introduce a material error. Those controls were
not certified perfect: the earlier review allowed minor wording imprecision.
Absence of an identified material error in eight outputs does not certify accuracy
or compliance with all other requirements.

Concrete failures and benefits:

- Current-zero versus historical-non-use claims and unsupported regional-preference
  interpretations often disappear. Both capacity corrections of the disabled-thinking
  draft repair its repeated false claim that Chicago/Denver have no readable data.
- A clean scope/counts draft acquires “platform-wide news indexing,” although the
  media source is a specified US collection. Its other repetition broadens
  “platform-wide” across both Bluesky and media counts.
- A clean gaps draft acquires “sustained menu presence” from one snapshot. Its other
  repetition invents zero media stories for an entity whose media data is unmeasured.
- One correction assigns cacao fizz eight current media “snapshots” instead of its
  one story, apparently borrowing the other entity's count.
- One correction deletes the valid Bluesky 32-versus-12 adjacent-30-day comparison,
  substituting the separate seven-day zero. Its log explicitly calls this a correction.
  This is both a factual regression and a loss of necessary supported evidence.
- Repeated runs disagree: one may remove an unsupported claim while its paired run
  retains it. Several still call the short current news snapshot the monthly media gate.

All responses finished within 120 seconds; longest correction was 81.83 seconds.
Median saved-draft generation plus correction time was 56.36 seconds for small
cases and 97.86 seconds for capacity cases. These sums are experimental call times,
not full capture durations. Total usage was 109,308 input plus 167,557 completion
tokens (276,865 total). Completion usage includes model reasoning; reasoning text
was not saved. Five corrections, including all four capacity cases, exceeded the
production 8,000-completion-token allowance; this trial used 16,000. Success at
that test allowance does not validate current production limits for a second pass.

Capacity outputs ranged from 514 to 1,471 words despite the 400-word instruction.
Some repeat identical sentences. All 25 entities and their supplied counts remain,
so the problem is length/style compliance rather than dropped entity sections.

The change log is also unreliable. Seven responses fail the strict action schema;
the fixed prompt's example says `"corrected or removed"`, an ambiguous literal
example that contributed to those failures. This is a harness/prompt design flaw,
not solely a model limitation. Of the 17 valid structures, seven contain evidence
quotes absent as contiguous excerpts, and two contain nonverbatim original claims.
Some logs label supported statements or reasonable monitoring suggestions as
unsupported. Report text remains available for independent review even when its
log fails structure checks; it is never silently accepted as a valid response.

The working database's before/after SHA-256 is identical, recorded in
[database_integrity.json](report_correction_experiment_2026-12-01/database_integrity.json).
No UI, database schema/records, capture behavior, production prompts, model settings,
or saved report changed. Offline checks passed: 4 correction-harness tests,
6 prompt-harness tests, 2 parameter-matrix tests, 3 grounding tests, and 13 report
memory checks (28 total). These are separate from the live semantic results above.

## Follow-up status — December 1, 2026

The proposed protocol below was superseded by a smaller eight-call follow-up.
Strict edit-only correction was tested, but was not deployed: it still exceeded
its edit mandate and one corrected output retained/introduced scope errors.
See [the follow-up summary and single-pass decision](MVP_CAPTURE_REPAIR.md#single-pass-instruction-cleanup--december-1-2026).
The app retains one generation call; the soft 500-word target was not live-tested.
The brief follow-up's raw bundle remains local, not in this repository. The
original 24-call results and proposed next protocol below are preserved as history.

## Historical next-candidate proposal: strict edit-only correction

the back-end lead requested considering an explicit prohibition on new claims after this fixed
trial. The results support that experiment, but do not demonstrate its effectiveness.
Replace the current prohibition on *unsupported* additions with this narrower rule:

> Preserve supported claims. Only repair or delete an existing factual claim.
> Do not add factual claims, interpretations, examples, recommendations, or takeaways,
> even if they appear supported elsewhere in the evidence. A repair may replace an
> incorrect value, entity attribution, unit, time window, geographic scope, or flag
> description with the corresponding evidence, or add only the qualification needed
> to make that same claim accurate. Every repair must map to an exact existing claim;
> it must not introduce a separate assertion. If a claim cannot be repaired from
> the supplied evidence, delete it. Leave other supported wording unchanged.

Keep the existing prohibition on repeated sentences and the instruction to vary
wording, but constrain any necessary style edit to preserve factual meaning. Do not
use wording variation to invent temporal implications such as “sustained.” This
restriction applies to the takeaway as well as entity paragraphs. Correcting a wrong
count remains allowed; appending a new comparison or operational recommendation does not.

For a bounded next test, retain the same 12 drafts and two repeats, settings, and
independent review. First clarify the action enum example separately and apply that
clarification to both comparison arms if rerunning a concurrent control. Then change
only the edit-only instruction in the candidate arm; do not simultaneously introduce
an elaborate new validation architecture or alter channel definitions. Check new
claims, supported evidence lost, clean-control regression, and repeated-run agreement
as well as original errors resolved. A prompt prohibition alone cannot enforce factual
correctness; the observed wrong-window replacement could still occur as a purported
repair. If that persists, defer the second pass for the MVP and use the unverified-draft
warning with direct access to evidence. A constrained replacement-patch format is a
possible later experiment, not an approved production dependency here.

## Reproduce

```bash
python scripts/synth/test_report_correction_experiment.py
python scripts/synth/report_correction_experiment.py --prepare docs/report_parameter_experiment_2026-12-01/main work/correction-test
# Supply LLM_API_KEY securely in the environment.
python scripts/synth/report_prompt_experiment.py --run work/correction-test
python scripts/synth/report_correction_experiment.py --extract work/correction-test
# After independent review.json is complete:
python scripts/synth/report_correction_experiment.py --summarize work/correction-test
```

Preparation requires an empty directory; execution resumes completed IDs and
retains recorded failures. Exact source drafts, prompt hashes, original reviews,
request receipts, and parsed responses are saved for paired review.
