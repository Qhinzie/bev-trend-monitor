# Sources, models and acknowledgments

Updated December 2, 2026 for the MBAX 6418 submission. This file credits external
inputs and distinguishes documented provenance from team-reported use. It contains no credentials. It does not certify licensing,
complete reproducibility, model accuracy or successful live execution.

## Data and external services

| Source | Role and retained provenance |
|---|---|
| Restaurant and bar operators' public websites and menus | Primary menu evidence. Credit individual venues and their source URLs through the [final 74-venue roster](corpus_seed/clean/roster_freeze_d65.csv). This roster is the current panel; older manifests can include excluded venues and unsuccessful source selections. |
| Bluesky and the authors of public posts | Public discussion evidence and provider-reported search totals. Runtime implementation: [ingest.py](monitor/ingest.py) and [novel_context.py](monitor/novel_context.py). Individual retained sightings carry source URIs when available. Search coverage is not a census of all discussion. |
| Media Cloud and the underlying news publishers | News-search counts and available story evidence; current collection queries use US national collection ID 34412234. See [ingest.py](monitor/ingest.py). Aggregated counts alone do not supply article-level citations; credit retained story links where available. |
| Google Places API (New) | Historical venue screening/site-discovery support described in the [construction memo](corpus_venue_list_memo.md). Not required for routine captures from the supplied store. |
| Government licensing/open-data authorities | The construction memo identifies NYS Liquor Authority, Los Angeles county/city records, Chicago business/liquor licensing, Denver Excise and Licenses, Washington State Liquor and Cannabis Board, and Texas TABC as source frames. Some memo entries are prospective; this attribution is not proof that every proposed dataset was successfully used. Exact as-used dataset/export citations require team confirmation where not retained. |
| Internet Archive / Wayback Machine CDX | Historical capture-density and reconstruction investigation. See [backtest report](backtest/REPORT.md) and retained CDX artifacts. Historical replay was not established as a valid performance evaluation; Wayback is not a live signal channel. |

The supplied store, curated vocabulary and panel incorporate manual selection and
corrections. See [README methodology and limitations](README.md#submission-methodology-and-reproducibility-limitation).
Source access does not transfer ownership of menus, posts or news content.

## Acknowledgment of the abandoned historical backtest

We acknowledge the Internet Archive's Wayback Machine and CDX index for enabling
our attempted reconstruction of historical restaurant/bar menu evidence. The work
used CDX capture listings and archived pages to investigate whether past menu
observations could support a retrospective test of the trend engine.

The attempted backtest was abandoned as a validation approach because retained
menu evidence was too sparse to support broad historical testing. That limitation
concerns the suitability of the available observations for this project, not a
claim that the archive service failed. The retained artifacts document the attempt
and helped identify the limits of retrospective evaluation; they are not evidence
of validated trend-detection accuracy or a live input to the deployed system.

See [decisions D53/D54](docs/DECISIONS.md), the historical
[backtest report](backtest/REPORT.md), and the retained
[CDX coverage inventory](corpus_seed/clean/cdx_coverage.csv). Interpret the older
report's validation wording in light of D53/D54 and the current README limitations.

## Models used by the application and model experiments

The course-hosted endpoint is configured to request
`cyankiwi/Qwen3.6-35B-A3B-AWQ-4bit`. Credit the Qwen model developers, the
named quantization distributor, and the course endpoint provider for making the
model available. This is the client-requested model identifier, not an independent
verification of the server's underlying weights or serving configuration.

- Application use: generated Trend Reports and optional candidate-classification
  assistance. Configuration and request construction: [config.py](monitor/config.py)
  and [report.py](monitor/report.py).
- Prompt evaluation: [evaluation record](docs/REPORT_PROMPT_EVALUATION_2026-11-30.json)
  and [prompt experiment](docs/REPORT_PROMPT_EXPERIMENT.md).
- Sampling/temperature evaluation: [parameter experiment](docs/REPORT_PARAMETER_EXPERIMENT.md)
  and its [manifest](docs/report_parameter_experiment_2026-12-01/main/manifest.json).
- Experimental second-pass editing: [correction experiment](docs/REPORT_CORRECTION_EXPERIMENT.md)
  and its [manifest](docs/report_correction_experiment_2026-12-01/manifest.json).
  This is test work, not a deployed automatic fact-checking feature.

Manifests and per-run records document requested settings; do not assume a
manifest's default temperature or token budget applied to every experimental arm.
The reports table supports model/settings provenance. The approved December 1
capture now supplies a saved report with that provenance; these application
records cannot establish all models used during development. Generated prose
requires human evidence review.

## UI visual and structural references

The team identified the following applications and publications as references
for visual language and information architecture. These credits describe design
influences, not data sources or application dependencies. The references were
reported as visual/structural inspiration only, not copied code or assets.

| Reference | Reported influence on this application |
|---|---|
| Vivino | Overall premium wine-oriented feel: deep wine tones, gold accents, serif touches, and cards that communicate emerging popularity. |
| Punch (punchdrink.com) | Landing-page cocktail-editorial style, large serif headlines, and trend-story framing. |
| Untappd | Drink-level popularity signals and venue presence, informing the Trending/Flags tables and drink-level data presentation. |
| Binwise | Organization of bar-intelligence dashboards into inventory, reports and status tabs, informing the Trend Explorer / Review Queue / Operations layout. |

These acknowledgments do not imply affiliation or endorsement by the referenced
organizations. Any separately identified reused code, fonts, icons or imagery
would require its own attribution and applicable license notice.

## Development and testing assistance

The following tools and models supported research, implementation, review,
documentation and testing. Credits are organized by tool/model rather than team
member. Git and PR records retain contribution history; this section acknowledges
external assistance and does not assign individual contribution shares.

| Tool / model | Reported uses | Provenance and limits |
|---|---|---|
| Hermes Agent / DeepSeek v4; DeepSeek-V4-Flash-0731 (custom provider) | Project development, code and merge reviews, diagnostic captures, review-queue work, Windows verification, and QA documentation. | Team-reported use. The specific Flash model identifier applies to the sessions reported with that label; other DeepSeek v4 sessions were not identified more precisely. Some QA documentation was maintained outside the repository. |
| OpenAI Codex / GPT-6 Astra | MVP development, debugging, code review, report-prompt evaluation, browser testing, documentation and submission preparation. | Team-reported tool/model pairing; not an exact attribution of every task or commit. |
| Hermes Agent / GPT-6 Sol | Intermittent fallback during development sessions when the DeepSeek endpoint had extreme latency. | Team-reported use; exact tasks, dates and commits are unknown. |
| Claude (Anthropic) / Claude Opus 5.5 | Data-source and venue research; presentation, workflow and testing documentation; test-suite development and execution, stress checks and UI testing; code review, integration and debugging; Windows compatibility diagnosis; diagnostic captures, report-prompt comparisons and report checks against stored evidence. | Team-reported use, with some supporting repository records and co-author labels. This includes historical and unmerged work; it does not imply that every proposed change was deployed. Diagnostic assistance does not imply automated review-queue decisions; those decisions were reported as human-made. |

This inventory combines team disclosures received December 1–2, 2026 with retained
repository records. Model names are preserved as reported. Git authorship, push
identity, PR approval and timestamps do not automatically establish the model
used; co-author trailers are optional. Agent or branch names alone are not model
provenance. The assistant operating a capture or writing a test is distinct from
the course model under test or generating application reports.

The team remains responsible for the submitted work and its interpretation.
This disclosure does not independently validate test outcomes or establish exact
model attribution for every line of code.

## Software dependencies

Credit Python and its standard library (including SQLite integration), SQLite,
and the maintainers of the declared packages in [requirements.txt](requirements.txt):
FastAPI, Uvicorn, the Media Cloud Python client, pypdf, pytest and HTTPX.
Browser-based synthetic surface checks additionally use Playwright where installed;
they are separate from a live provider-backed UI acceptance run.
Dependency versions are not fully pinned by this inventory. Refer to the installed
package distributions for their respective licenses and notices; this file does
not replace those notices or claim that all development tools ship with the app.
