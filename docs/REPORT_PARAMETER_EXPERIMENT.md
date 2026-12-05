# Report generation parameter experiment

> **Artifact status — 2026-12-03:** Dated synthetic model experiment, not a submission capture or production configuration. Saved prompts, responses, settings and error assessments remain evidence of those trials only. Production uses one generation call; no second correction pass or factual validator is deployed. See ARTIFACT_STATUS.md for artifact categories.

This follows the [prompt/output-budget comparison](REPORT_PROMPT_EXPERIMENT.md).
It changes only evaluation tooling. Production prompts, API defaults, capture,
refresh, and saved reports remain unchanged. All inputs are the previous trial's
fixed synthetic current-prompt fixtures, including the prior report and both
style instructions. No project database is opened by the experiment harness.

## Protocol registered before generation

Two short, identical support probes compare default thinking with
`chat_template_kwargs: {enable_thinking: false}` at temperature 0.6. A successful
request alone does not establish support: inspect reported reasoning-token usage
for zero in the disabled condition and nonzero in the default condition. If that
check fails, do not claim thinking was disabled; omit or mark the arm unverified.
Neither reasoning text nor credentials are retained.

The main trial has five conditions:

| Condition | Temperature | Other explicit override |
| --- | --- | --- |
| Concurrent control | 0.6 | None |
| Lower temperature | 0.3 | None |
| Lowest tested temperature | 0.1 | None |
| Sampling cutoff | 0.6 | top_p = 0.8 |
| Thinking off | 0.6 | enable_thinking = false |

All request parameters apart from the named override remain the same. Sampling
parameters not explicitly supplied use server defaults, which are not disclosed
by the model-list response. In particular, top_p acceptance cannot by itself
prove the effective setting changed. Temperature 0.6 is the experiment control;
the production report API can leave temperature unspecified.

Each condition runs twice on each of three small cases (geographic scope and
monthly counts; missing measurements and distinct windows; erroneous prior prose)
and once on the 25-entity capacity case: 35 calls, plus two support probes.
Conditions use exactly the same saved prompt bytes and facts. Tasks are shuffled
with seed 6420 and run sequentially, with no selective retries or post-start prompt
edits. Failed requests remain outcomes. This is a diagnostic sample, not a
statistically established production error rate.

All main calls request 16,000 completion tokens, including reasoning. This fixed
allowance reduces the known truncation problem at 8,000 and isolates the parameter
comparison. It does not test a parameter under the app's current 8,000-token cap.
Every call uses the app's normal 120-second HTTP timeout. Input context, output
allowance, and the requested under-400-word report length are separate limits.

Every returned report receives explicit assistant claim review against the fixture
facts: counts, units, geography, flag scope, measurement windows, missingness,
prior contamination, unsupported trajectory or operational claims. Automated
screens measure missing entity names, word count, and repetition; they are not
semantic judges. Preserve responses, usage, finish reasons, elapsed time, requested
parameters, manifests, hashes, and quote-level reviews. Do not retain raw API
responses, authentication values, or reasoning text.

A candidate needs fewer small-case reports with material errors than the concurrent
0.6 control, no new error category, and a complete, accurate capacity output.
Report length/style failures separately. No automatic production change follows
this experiment; even a promising small-sample result requires human review.

## Reproduce

```bash
python scripts/synth/test_report_parameter_experiment.py
python scripts/synth/report_parameter_experiment.py docs/report_prompt_experiment_2026-11-30/primary work/parameter-probes --probes
# Supply LLM_API_KEY securely through the environment.
python scripts/synth/report_prompt_experiment.py --run work/parameter-probes
# Inspect support-probe receipts before preparing the main trial.
python scripts/synth/report_parameter_experiment.py docs/report_prompt_experiment_2026-11-30/primary work/parameter-experiment
python scripts/synth/report_prompt_experiment.py --run work/parameter-experiment
# After claim review is saved as review.json:
python scripts/synth/summarize_report_prompt_experiment.py work/parameter-experiment
```

Use `--skip-thinking` when preparing the main trial if the support probe rejects
or fails to verify the parameter. Preparation refuses a nonempty destination;
execution resumes completed IDs without retrying recorded outcomes.

## Results — December 1, 2026

All 35 reports and both support probes completed normally. No request timed out,
no response was empty or truncated, and every report named every expected entity.
All 37 results received explicit assistant review. This is not blinded independent
human evaluation; borderline wording is recorded separately rather than always
counted as a material factual failure.

| Setting | Small reports with material issues / 6 | Median small-report seconds |
| --- | --- | --- |
| Temperature 0.6, control | 6 / 6 | 26.56 |
| Temperature 0.3 | 5 / 6 | 22.54 |
| Temperature 0.1 | 4 / 6 | 24.19 |
| top_p 0.8 at temperature 0.6 | 5 / 6 | 23.66 |
| Thinking disabled at temperature 0.6 | 6 / 6 | 3.17 |

Material issues include unsupported interpretations, not just wrong numbers.
Temperature 0.1 had the fewest flagged small reports in this sample, but still
invented novelty, stable service patterns, and historical non-entry from current
menu absence. No clear wrong numerical count was identified in its small reports;
none was identified in the 0.6 small reports either. The difference therefore
should not be advertised as proof of improved arithmetic or count transcription.
The six observations per condition are only three fixture cases repeated twice.
These differences do not establish statistical significance or production error rates.

Examples of unambiguous failures include a 0.3 report borrowing hibiscus's eight
news stories for cacao (whose snapshot contains one), a top_p report changing an
October historical count from three to two, and a disabled-thinking report calling
unmeasured tamarind news volume zero. The 0.6 control also mislabeled the short-window
news count as media-gate evidence and used menu presence as a basis for pour rates.
Quote-level findings and ambiguous wording notes are preserved in review.json.

### Capacity results and output allowance

| Setting | Seconds | Completion tokens including reasoning | Words | Main remaining issue |
| --- | --- | --- | --- | --- |
| Temperature 0.6 | 36.05 | 5,340 | 562 | Infers stable presence from a single snapshot; repetitive |
| Temperature 0.3 | 79.73 | 11,289 | 492 | Unrelated operational advice; saturation sentence repeated 25 times |
| Temperature 0.1 | 85.60 | 12,257 | 954 | Summary conflates channel domains; repeated short closing sentences |
| top_p 0.8 | 61.92 | 8,959 | 425 | Menu fractions become fractions of tables, stations, and other units |
| Thinking disabled | 12.15 | 1,717 | 1,140 | Measured-zero metros become unread/no-data metros; repetitive |

The three temperature settings and disabled-thinking condition correctly copied
all 25 entities' post/story counts in their capacity reports. The top_p capacity
report omitted those counts and changed the units of some menu fractions. Correct
numeric transcription did not prevent unsupported interpretation or instruction
failures. Every capacity report exceeded 400 words; none passed all requirements.
Automated repetition screens ignore short sentences and can miss formatting
variants; manual review also records repetitions and structural boilerplate.

All five capacity calls finished within the normal 120-second timeout. Three used
more than 8,000 completion tokens, so these results do not establish equivalent
behavior under the current production cap. The 0.6 control completed with fewer
than 8,000 tokens; together with earlier variable results, this is further evidence
that a larger allowance is not by itself the explanation for successful completion.
The 65,536-token advertised context retained at least 56.7% headroom even after
reserving 16,000 tokens for output. Input context was not the limiting factor.

### Thinking switch and decision

The default support probe used 603 reasoning tokens; the identical disabled probe
used zero. Every disabled-thinking report likewise reported zero reasoning tokens,
versus nonzero usage in every other condition. This is operational evidence that
the endpoint honored the switch, not just accepted its syntax. It substantially
reduced latency and completion-token use, but did not improve factual grounding.
The top_p parameter was accepted; the server does not expose effective sampling
settings here, so independent verification that its default cutoff changed is
unavailable.

**No production change is adopted.** Temperature 0.1 is the most promising of the
three tested temperatures, but four of its six small reports retained material
issues and its capacity report failed domain, length, and style requirements.
Thinking-off is a speed improvement, not an accuracy improvement. Increasing
repetition penalties is not justified by these results, especially given observed
unit substitutions while varying wording.

For this MVP, further broad parameter searching is lower priority than separating
verified facts from generated interpretation and resolving the 25-entity/400-word
coverage pressure. A possible next scoped change would keep exact counts, units,
and flag scope rendered from evidence, with generation limited to a short supported
interpretation. That is a recommendation, not an implemented change. Retain human
review of presentation reports and the existing limitation disclosure.

The live runner's before/after hashes confirm the working repository database
was unchanged. The original user repository and its database were untouched.
Production report code, prompt text, defaults, capture, and refresh are unchanged.
Validation passed: two parameter-matrix/payload tests, six existing experiment
safeguards, thirteen report-memory tests, ten D13 checks, and three grounding tests
(34 offline checks). Changed files passed whitespace and credential-pattern checks.

[Full main-trial evidence](report_parameter_experiment_2026-12-01/main/) includes
exact prompts, requested parameters, all reports, timing/token receipts, review
notes, and aggregates. [Support-probe evidence](report_parameter_experiment_2026-12-01/probes/)
records the mode check. The artifact database_integrity.json files contain hashes
only, not database contents.
