# December 4 submission capture — initial data review

Capture: `2026-12-04T14-21-47-480570Z`, launched by the user through the local UI.
Runtime based on `main` at `6a37c6c`; documentation and landing-button navigation edits were prepared locally during the run. No engine changes or queue decisions were made during this review.

## Recorded outcome

- Started 14:21:47 UTC; finished 14:46:54 UTC (about 25 minutes).
- Complete, exit 0, published and frozen.
- 74/74 menus readable across all six metros.
- 150 entity/metro evidence rows; no NULL Bluesky or Media Cloud counts.
- Seven flags: amaro and mojito Diffusing; tequila and vodka Saturating (Denver); highball, maple bourbon and whiskey smash Emerging:Bluesky.
- One stored capture-wide report, generation status `ok`.
- 18 unreviewed candidates retained deliberately for evaluator interaction. Resolve the queue through the UI before another capture; do not describe this as an empty-queue starting store.
- One capture-tag warning: radar reports 971 floats ranked out below the queue cap. No error-level event was found for this capture tag. The warning is not 971 accepted or unique review candidates.

## Integrity and preservation checks

SQLite integrity check returned `ok`. The frozen store's SHA-256 matches its manifest:
`e927ae3d0c92c87e50dacda6be25aa634e32a59e97fb766e9e9fa6fb4699a4e7`.

New-capture rows match between operational and frozen stores for sightings (790), evidence (150), flags (7), context (20), menu bodies (74), reports (1), menu reads (74), and elevation (0). Baseline and December 1 rows in those tables match the pre-capture backup. The original three December 1 frozen files are byte-identical to their submitted versions.

This verifies persistence and selected record preservation, not empirical trend accuracy or exhaustive application correctness.

## Report review — original prose preserved

The generated report is not factually cleared. Examples visible against its supplied evidence:

- Highball is called a novel appearance despite a four-venue baseline; Emerging does not imply corpus novelty.
- Highball and maple bourbon are described as awaiting menu placement despite current nonzero menu incidence stated in the same report.
- Whiskey smash has zero matches among readable menus; wording suggesting no successful readings conflates absence with failed coverage.
- Several short-window media counts are called media-gate results. This is the previously documented channel-window labeling limitation.

The original report remains unchanged in the operational and frozen stores. Generation status `ok` means prose was returned, not factual validation. No new report-generation/correction regime was introduced.

## Remaining release work

Verify the landing-button navigation change without another provider capture; review checkpoint/history in the UI; explicitly track the new checkpoint; update evaluator starting-state instructions; run focused regressions and final fresh-checkout/ZIP deployment checks. This initial review does not mark those tasks complete or publish any files.

## Post-capture checks — December 4

- Focused offline suite: 45 tests passed across capture filesystem, portability and capture integrity modules. These are local fixture tests, not a new native Windows run.
- Chrome: refreshed UI stayed on the landing page when Capture & Refresh was clicked. The populated-queue guard refused launch; no additional capture was created. The check exposed an initially hidden refusal message, corrected by moving the existing refusal box with the shared status panel. Recheck confirmed the queue warning is visible on the landing page.
- Chrome: explicit navigation to Trend Explorer worked; baseline displayed its no-report state, December 1 displayed its saved highball report, and December 4 displayed its saved amaro-led report. The populated queue was inspected without applying decisions.
- Capture-start success and completion paths were inspected for forced navigation; no new provider capture was launched to retest those paths.
- Evaluator setup template and separate private document now describe both checkpoints and the intentional 18-candidate queue.

Fresh-checkout/ZIP deployment testing and final release tagging remain pending.

## Review-queue noise limitation

The retained 18-candidate queue includes food/service fragments such as `rice cakes`, `soy egg` and `must order`. These are discovery candidates, not verified beverage trends. Future operator vocabulary/tombstone decisions can suppress recurring noise, while unfamiliar variants and contextual ambiguities remain possible. Improvement through repeated curation has not been measured longitudinally. No queue decisions were applied; the evaluator receives the original populated queue.

portfolio_note: Redacted copy: third-party keys and contact emails from scraped venue pages removed; checksum differs from the course submission.
