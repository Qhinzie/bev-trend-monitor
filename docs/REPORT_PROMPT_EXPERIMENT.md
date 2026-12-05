# Few-shot and shared-definition report experiment

> **Artifact status — 2026-12-03:** Dated synthetic model experiment, not a submission capture or production configuration. Saved prompts, responses, settings and error assessments remain evidence of those trials only. Production uses one generation call; no second correction pass or factual validator is deployed. See ARTIFACT_STATUS.md for artifact categories.

This is an isolated evaluation harness, not a change to the app's report prompt.
It tests the suggestions made after the November 30 report-grounding review.
The user requested that moving repeated channel definitions and caveats be
measured separately from adding examples. No production database, saved report,
flag rule, capture behavior, or refresh behavior is changed by this harness.

## Design fixed before generation

Four conditions use identical underlying facts and prior-report context:

1. Current shipped prompt.
2. Current prompt plus three compact, invented evidence-to-prose examples.
3. Current prompt with repeated definitions, caveats, and capture-wide panel
   coverage moved to one shared block and referenced at their original locations.
4. Both examples and the shared block.

The shared representation must expand byte-for-byte to the original prompt.
This checks that shifting text does not silently remove measurements, units,
windows, caveats, prior context, or either style instruction. It does not prove
that the model understands the shorter representation equally well.

The example entities are disjoint from evaluation entities. Three held-out cases
exercise one-metro saturation; distinct channel units and geographic scope;
five-versus-two and seven-versus-three monthly counts against two prior years;
separate short-window news snapshots; frozen baseline versus current absence;
unmeasured versus zero; partial menu coverage; seven-day snapshots versus 30-day
social triggers; and an erroneous prior report marked successful. Each case runs
twice per condition. Four additional calls exercise 25 flagged entities across
six metros with prior-report context. Total: 28 calls, in a fixed shuffled order.

The existing 8,000 output-token allowance and temperature 0.6 are retained.
Requests are sequential. No cherry-picked retries or prompt changes are allowed
after the manifest is generated. An interrupted run resumes completed request IDs;
recorded failures are not retried. The capacity case retains the app's under-400-word
instruction so that entity-coverage pressure is visible rather than hidden.

## Measures and decision rule

Record the endpoint's advertised model/context metadata, exact API-reported
input/output/reasoning token usage where available, finish reason, latency,
empty responses, request failures, and prompt hashes. Do not store credentials,
raw authenticated responses, or reasoning text. Successful generation is not a
semantic pass. At least 20% context headroom after reserving 8,000 output tokens
is the planning target, not an endpoint guarantee.

Review every returned report against its fixture facts. Assess channel units,
geography and windows; flag scope; counts and comparison periods; baseline/current
separation; unsupported operational advice or demand claims; missingness; prior
contamination; example leakage; sentence repetition; entity completeness; and
word limit. Automated screens only identify items for review: for example,
"do not infer retail demand" legitimately contains the word "retail".

A candidate is not adopted into the app unless it reduces materially incorrect
reports versus the current prompt across the small cases, introduces no new error
category, and passes the capacity technical check. Prefer the simpler change on
ties. This is a small diagnostic comparison, not a statistically established
production error rate. Review is by the coding assistant against explicit facts,
not an independent blinded human panel; human review of presentation reports remains.

## Reproduce

From the repository root, with the existing project Python dependencies:

```bash
python scripts/synth/test_report_prompt_experiment.py
python scripts/synth/report_prompt_experiment.py --prepare work/report-experiment
# Supply LLM_API_KEY through your environment; never put its value in the repo.
python scripts/synth/report_prompt_experiment.py --run work/report-experiment
```

The preparation step writes the preregistered protocol, case facts, shuffled call
manifest, and full prompts. The live step saves endpoint metadata and one result
per line in `results.jsonl`. Preparation should use a fresh directory; preserve
previous runs as artifacts. Running the live step on the same directory resumes
rather than regenerating completed requests. Reports are generated from temporary
synthetic stores; the app's main store is never opened by the harness.


## Separate output-budget follow-up

After the first large current-prompt request consumed all 8,000 completion tokens
in reasoning without returning prose, the user authorized testing higher or omitted
limits. This follow-up preserves the original comparison and reuses its exact
25-entity prompts for the current and combined conditions. Each runs once at
16,000 requested completion tokens and once with `max_tokens` omitted (four extra
calls). Omission means a server-chosen limit, not unlimited context or output.
HTTP waits are bounded at 240 and 420 seconds respectively; the normal app's
120-second timeout is unchanged, so any longer completion is not a demonstrated
success under the production timeout. No automatic retry is performed.

```bash
python scripts/synth/report_prompt_experiment.py --prepare-limits work/report-experiment work/report-limits
python scripts/synth/report_prompt_experiment.py --run work/report-limits
```

After an explicit review is saved as `review.json`, the summary helper aggregates
receipts and those judgments without treating successful generation as factual
success:

```bash
python scripts/synth/summarize_report_prompt_experiment.py work/report-experiment
```

## Results: 32 live calls completed

The primary trial completed 28 requests, followed by four output-budget requests.
Every result has an explicit assistant review with quotations and reasons. The
[primary artifacts](report_prompt_experiment_2026-11-30/primary/) and
[limit-follow-up artifacts](report_prompt_experiment_2026-11-30/limits/) preserve
manifests, exact prompts, endpoint metadata, responses, reviews, and summaries.
The experiment was prepared November 30; final receipts are dated December 1 UTC.

| Condition | Small reports with material errors / 6 | 25-entity result at 8,000 completion tokens |
| --- | --- | --- |
| Current prompt | 4 / 6 | Empty; entire allowance consumed in reasoning |
| Examples added | 4 / 6 | Truncated; six entities missing |
| Shared definitions | 6 / 6 | Complete but incorrect counts, unsupported trajectory, repeated sentence, 658 words |
| Both changes | 4 / 6 | Empty; entire allowance consumed in reasoning |

These small, repeated diagnostic cases do not estimate production error rates.
Errors include confused measurement windows, unsupported novelty, borrowed counts,
and unmeasured-versus-zero confusion. No candidate met the adoption criteria.
Neither examples nor moving definitions demonstrated an accuracy improvement.

The endpoint advertised a 65,536-token context. Examples added exactly 525 input
tokens. Moving definitions reduced the capacity prompt from 12,395 to 6,735 input
tokens (45.7%); adding examples to that version used 7,260. The largest primary
prompt, including its 8,000-token output reserve, retained 68.1% context headroom.
Context overflow was not the observed bottleneck. This endpoint's advertised
limit, rather than the model family's theoretical maximum, governs this finding.

| Follow-up condition | Requested output cap | Actual completion tokens, including reasoning | Outcome |
| --- | --- | --- | --- |
| Current | Server default (parameter omitted) | 6,308 | All 25 entities; unsupported rising trajectory; 500 words |
| Both changes | 16,000 | 7,162 | All 25 entities; posts mislabeled as threads; 635 words |
| Both changes | Server default (parameter omitted) | 12,121 | All 25 entities; wrong count and invented channel formats; 772 words |
| Current | 16,000 | 9,074 | All 25 entities; many incorrect story counts; 947 words |

All four follow-ups stopped normally within 77 seconds, below the app's normal
120-second timeout. Two used more than 8,000 completion tokens, illustrating why
extra allowance can help completion. Two used fewer than 8,000; their success
cannot be attributed to the larger allowance. Each condition ran only once in
this follow-up, so stochastic variation prevents a reliable causal estimate.
Omitting the limit did not remove factual errors. Every completed capacity
report exceeded the requested 400-word limit.

## Decision and possible next comparison

Keep the production prompt and generation defaults unchanged. The harness and
saved evidence are the deliverables; the experimental variants are not wired into
capture or refresh. Before/after database hashes in the external live runner
confirmed the working repository database was unchanged in both phases. All
fixture writes used temporary stores; the user's original repository was untouched.

A useful next controlled comparison is temperature 0.6 versus 0.3 versus 0.1,
with the same evidence, prompt, output cap and repeated cases. This comparison has
**not** been run. Lower sampling variability is a hypothesis for reducing errors,
not a guarantee of factual correctness; it can also stabilize a wrong answer.
Do not change temperature and sampling cutoffs simultaneously in that comparison.

Other candidates are top_p/top_k, repetition penalties, and thinking mode. Verify
which parameters the course endpoint accepts and honors before testing them. The
[Qwen model card](https://huggingface.co/Qwen/Qwen3.6-35B-A3B#best-practices)
documents mode-specific sampling settings and a non-thinking option; those are
not verified defaults or capabilities of this quantized course deployment.
Repetition penalties should not be raised simply to enforce varied wording:
repeated entity names, units, and exact numbers are legitimate. Keep the existing
sentence-repetition and varied-wording instructions in any controlled trial.

Separately, 25 entity summaries plus geographic qualifications and a takeaway in
under 400 words creates substantial coverage pressure. A revised report layout
or deterministic rendering of verified counts may address that pressure more
directly than sampling changes, but requires a separate scoped decision and is
not implemented here. Presentation reports still require human factual review.

Validation: six offline experiment-safeguard tests, thirteen report-memory tests,
ten D13 tests, and three report-grounding tests passed (32 checks). The new files
also passed whitespace checks and a credential-pattern scan of changed files.
