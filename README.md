# Bev Trend Monitor

Bev Trend Monitor: a team course project (MBAX 6418 final project).

Tracks drink trends across 74 bar menus in six U.S. cities, flags them with deterministic rules, adds Bluesky and news attention, and writes an LLM trend report.

## Status note (2026-12-04)

The reviewed implementation (PR #18) and its
documentation and diagnostic PRs were merged into `main` at `a6f413b` under
issue #21; cleanup and documentation corrections are merged through `6a37c6c`.
`main` is the submission branch. December 4 capture integrity and clean-checkout/ZIP deployment checks are
recorded in [Final deployment checks](docs/FINAL_DEPLOYMENT_2026-12-04.md). The working spec is
`docs/updated_spec11.12.md`; decisions are recorded in `docs/DECISIONS.md`.

External data, software and AI assistance are credited in [SOURCES.md](SOURCES.md).

For retained checkpoints, test evidence, historical experiments and pending release
checks, see [Submission artifact guide](docs/ARTIFACT_STATUS.md).

## My contributions

Work I led or authored on this project, checked against the repository history and pull-request reviews:

- **App flowchart** — `docs/APP_FLOWCHART.md`: initial author and maintainer through revision 8 (December 1 checkpoint; the rev-7 "MVP capture build" PR was merged).
- **Negative-test plan** — `docs/NEGATIVE_TESTS.md`: initial author.
- **Live test captures and diagnostics** — capture records in `docs/diagnostics/` (for example the diag-1129-c capture record and generated report), plus the review-queue tombstone lists and diagnostics that feed forward curation. The "capture results and generated report" PR was merged; the "diagnostic captures: review-queue tombstones + capture diagnostics" PR is open.
- **Code reviews on the capture-integrity PR** — approved (twice) and commented on the capture-integrity implementation PR, and commented on the earlier capture re-run PR.
- **Capture crash fix** — authored PR #7 fixing a closed-store crash in the event log path.
- **Data-source and venue research** — from the team deck: initial venue-universe screening and data-source research. [CHECK: the repository's corpus memo and frozen-roster commits are attributed to other team members, so this item has no in-repo commit attribution.]
- **Slide deck** — from the team deck. [CHECK: the deck is not part of the repository, so no in-repo verification.]

## Submission methodology and reproducibility limitation

Run the supplied application with the **committed store and curated artifacts**;
rebuilding the corpus or regenerating vocabulary is not required for evaluation.
The construction process combined registry selection, fetchability screening,
manual review, replacements, and later corrections. It was not a fully reproducible
end-to-end pipeline. The retained records explain the methodology and delivered
artifacts, but do not establish that the construction scripts can recreate the
final state. The curated, fetchable panel is not a representative sample of all
venues; baseline coverage does not guarantee coverage on future captures.

Use the shipped `data/monitor.db`, `data/aliases.json`, frozen roster, and
`scripts/vocabulary.json` as the supplied starting artifacts. Back up the store
or use a copy for diagnostic captures. Historical construction tools are not
installation steps. In particular, **do not run `scripts/emit_vocabulary.py` as
part of submission setup**: it rebuilds vocabulary from an older worksheet and
preserves existing tombstones, but not all later vocabulary corrections. The
approved lime, coconut, and basil entries are correct in the supplied JSON and
absent from that worksheet; regeneration would omit them. This is an accepted
reproducibility limitation, not a request to rebuild or alter the supplied data.

Synthetic tests check encoded rule behavior; saved capture artifacts document
recorded operation. Neither establishes representative coverage, empirical trend
precision/recall, or factual accuracy of generated prose. The grader may conduct
additional live testing. See the [current spec scope](docs/updated_spec11.12.md).

## Report limitation — for presentation and evaluation

**Generated Trend Reports require human review against the stored evidence and
flag rationale.** Live model tests found that prose can mislabel a short-window
news count as a monthly gate result, overstate a small signal, or infer effects
on a reader's own menus that the tracked panel does not establish. Targeted tests of prompt
refinements showed some count-wording and geographic-scope improvements, but
also remaining errors; they do not establish a general accuracy improvement. A successful report-generation status means text was returned;
it does not certify factual accuracy. There is no automatic factual-validation
or mandatory report-approval step in the MVP.

For the presentation, describe the report as an AI-assisted interpretation of
measured signals, reviewed by a person before use. Distinguish engine-rule tests
from narrative-quality evaluation; do not claim the report is fully verified.
The [live evaluation record](docs/REPORT_PROMPT_EVALUATION_2026-11-30.json)
contains nine generations on synthetic evidence across three prompt revisions,
including remaining failures. These are a targeted diagnostic, not a measured
production error rate. The [few-shot/shared-definition experiment](docs/REPORT_PROMPT_EXPERIMENT.md) tests further improvements separately from the app; the [parameter experiment](docs/REPORT_PARAMETER_EXPERIMENT.md) compares temperatures, a sampling cutoff, and thinking mode. The [second-pass correction experiment](docs/REPORT_CORRECTION_EXPERIMENT.md) evaluates editing saved drafts against their original evidence; it is not a deployed verification feature. See the [latest single-pass decision](docs/MVP_CAPTURE_REPAIR.md#single-pass-instruction-cleanup--december-1-2026): the app retains one generation call with a soft 500-word target; the target was not separately compared in the prompt experiment. The subsequent December 1 live capture exercised the production prompt, without establishing a general factual-accuracy improvement. The brief follow-up has a committed summary; its raw bundle remains local and is not included in the repository. A UI draft-warning and automatic correction pass are not implemented.

---

## Review-queue noise and forward curation

The discovery queue is a candidate-review surface, not a verified list of new
beverage trends. Deterministic menu extraction can admit food items, service text,
formatting fragments and familiar terms. The December 4 queue provides concrete
examples, including `rice cakes`, `soy egg` and `must order`. Bounded channel
context does not validate a candidate's beverage relevance or novelty.

Continued use can reduce recurring noise when an operator deliberately adds
recognized terms to reference vocabulary or dismisses unwanted terms to persistent
tombstones. Those decisions inform screening in later captures; vocabulary terms
are suppressed from ordinary radar discovery but may return through the separate
gated graduation path. Preserve the vocabulary/tombstone file along with the
operational database across deployments so these decisions persist.

This is human-maintained screening, not automatic model learning. New phrases,
variants and ambiguous menu contexts can still require review, and the amount of
improvement has not been measured longitudinally. Forward curation can reduce
repeated noise but does not establish comprehensive extraction accuracy. The 18
December 4 candidates remain unreviewed for evaluator interaction; no dispositions
are implied by these examples.

## The venue panel

The frozen baseline contains a **curated panel** of 74 venues (NYC 12 · CHI 10 ·
DEN 12 · HOU 13 · LA 14 · SEA 13). Every menu-incidence fraction is a
share of the selected panel, not a city-wide market claim. Per-capture evidence
denominators count readable venues; saturation gates separately use the full
active metro panel. Unread venues are unknown, not measured absence (B3, D85).

**Methodology (how the panel was built).** The venue universe was drawn
from public government liquor-license registries (state/county open-data
portals), filtered to on-premise beverage-serving license classes and
stratified by venue type (bar/cocktail-forward ~35%,
restaurant-with-full-bar ~35%, upscale/lounge ~15%,
neighborhood/tavern ~15%). Candidates were gated through a Places
text-search jury (open/category/`serves*` checks — Google attribute
payloads were never stored), scored deterministically against
pre-registered weights, mixed to per-metro stratum targets, and
probed for menu-path fetchability (HTML/PDF menus only for the
automated denominator). A final coverage audit removed venues that the
toolkit could not cover (JS-rendered, image-only, age-gated, wrong-URL
joins) and six genuine-zero venues — **coverage over count** (D65).
Wayback CDX snapshots were used to assess capture density for the
backtest; CDX is reconstruction-only, never a live channel (D53).

The construction trail (memo + as-run records) is documented in
`corpus_venue_list_memo.md`; the construction *code* is intentionally
not shipped (D87 — the pipeline was messy, manual, and
not-reproducible-from-code). **The frozen roster is the truth.**

### The frozen artifacts (committed, authoritative)

| Artifact | Purpose |
|---|---|
| `corpus_seed/clean/roster_freeze_d65.csv` | **The final 74-venue roster** (D65) — the authoritative panel |
| `corpus_seed/clean/roster_<metro>.csv` | Legacy per-metro rosters (pre-D65 fallback only) |
| `corpus_seed/clean/token_sanity.tsv` | Baseline token×venue hits (feed `monitor.seed`) |
| `corpus_seed/clean/baseline_manifest.csv` | Frozen baseline capture receipt (109 venues, sha256 per fetch) — the D75 gate's body source is the SHIPPED STORE's `menu_bodies` (74/74 baseline bodies baked in; the raw `baseline_snapshots/` HTML is **not committed** — provenance only, see DECISIONS D83 correction) |
| `corpus_seed/clean/calibration_report.md` | Baseline calibration record |

### Historical seeding utility — not installation

**The repo ships with a PREBUILT store (`data/monitor.db`, committed via
D83) — the seeded 74-venue corpus + all 74 baseline bodies + the 1,189
baseline sightings + baseline evidence.** Fresh-clone users run the app
immediately; seeding is a **rebuild/verification path, not the default
boot** (and cannot reproduce the full store from scratch — the baseline
sightings the flag engine's B-precondition reads were written by the
baseline calibration, which is frozen; see the DECISIONS D83 correction).

Portfolio note: in this copy of the repository, the store databases
(`data/monitor.db` and `data/snapshots/store_*.db`) are redacted copies —
third-party keys and contact emails from scraped venue pages were removed.
Checksums in `data/snapshots/manifest_*.json` reflect the redacted copies
and differ from the course submission.

```bash
python -m monitor.seed --seed
```

`monitor/seed.py` loads the freeze roster, seed entities + aliases, and
baseline evidence from `token_sanity.tsv` (venues, entities, evidence —
NOT the calibration sightings). **Danger:** seeding re-inserts the full
roster as active — it is a baseline-freeze operation only, and the
`--seed` flag is mandatory (D75 guard). Do not seed over the submission store as routine setup: preserving sightings
does not prevent roster reactivation. Seed is not a full-store reconstruction.

---

## Running the monitor

### 1. Environment

**Start here:** use the separately submitted **`EVALUATOR_SETUP_PRIVATE.txt`**
for the supplied API credentials and authoritative installation/launch instructions.
It is delivered through Canvas alongside the repository ZIP, not inside the ZIP or
GitHub repository. [EVALUATOR_SETUP.txt](docs/EVALUATOR_SETUP.txt) is the blank repository reference template; it intentionally contains no working keys.

Follow this order:

1. Extract the complete submission ZIP or check out the final submission revision.
   Keep the supplied database, aliases, vocabulary and checkpoint files in place;
   do not seed or rebuild them. Preserve a backup before a new live capture.
2. Open `EVALUATOR_SETUP_PRIVATE.txt`, supplied separately with the submission.
   It includes the private repository link; the instructor has already been granted access.
3. Follow its **Windows** or **macOS / Linux / WSL** section to create the Python
   environment and install `requirements.txt` from the repository root.
4. Use that document's credential prompts to set the Bluesky identifier/app password,
   Media Cloud token and course endpoint key in the same terminal used to launch
   the app. Neither the text document nor `.env` is automatically loaded.
5. Start the server as instructed, keep that terminal open, and open
   `http://127.0.0.1:7861/` in Chrome. Review the supplied saved capture first;
   the document's review/live-capture section explains how to run another capture.

Keep the completed credentials document outside Git. The brief launch commands
below supplement that process; they do not replace environment and credential setup.

**Python 3.11+ is REQUIRED — the radar scanner uses atomic-group regex
(`(?>…)`); Python 3.10 and earlier reject the
pattern at import time.** Third-party deps in `requirements.txt`
(fastapi, uvicorn, mediacloud, pypdf). Channel credentials are read
from env — never from files: `BLUESKY_IDENTIFIER`/`BLUESKY_APP_PASSWORD`,
`MEDIACLOUD_API_TOKEN`, and `LLM_API_KEY` (course LLM endpoint for
reports and optional classification assistance — no code default) (see
`docs/KEYS_FOR_EVALUATION.md`).

**Native Windows:** operation locking and capture PID polling have platform-specific
implementations. Native Windows offline checks passed on Python 3.11 and 3.14;
a separate Windows UI diagnostic capture is recorded in
[diag-1201-a](docs/diagnostics/diag-1201-a.md). See the
[closeout record](docs/CLOSEOUT_CHECKS_2026-12-01.md) for exact versions and
scope. These dated checks are not exhaustive platform guarantees or completion
of the final ZIP/fresh-deployment checks. WSL exercises Linux behavior.

### 2. FastAPI app (the shipped surface)

```bash
python api_server.py     # serves http://127.0.0.1:7861
```

The app page is `assets/app.html` — a fork of the project mockup wired
to the real API through `assets/fetchbridge.js` (inlined into the page).

### 3. Captures (on-demand, D69/D71)

```bash
python capture_run.py <tag> --reports    # new unique tag; include the Trend Report
```

Pre-capture guards refuse the run when the store is unseeded (exit
5/6/7), too few tokens (exit 3), or the review queue is non-empty
(exit 4, D80) — D88/D74 seam. One capture at a time (D79, exit 23).
Re-running an OLD tag is refused (exit 24, D90: re-running a
historical tag stamps today's channel windows onto it and mispairs
the D46 buckets) — re-run only the LATEST tag (refresh, Case A) or
pick a new tag; `baseline` is reserved. Case-only snapshot filename collisions
(e.g. `RoundA` versus `rounda`) are refused to preserve existing frozen files. Failed menu coverage, partial/dead
channels, failed requested reports, or a snapshot failure can produce a saved
**PARTIAL** checkpoint (amber in the UI). Internal status remains `incomplete`,
with exit 22. No readable menus is fatal; partial results are not full coverage.

### 4. Tests

```bash
python scripts/synth/run.py                     # synthetic engine suite (40 scenarios)
python scripts/menu_path_validation.py          # menu-path + E1–E5 + B1/B3 + T3
python scripts/synth/neg_integrity.py           # re-run/channel/keys negatives (T1/T2/T6/T7)
python scripts/synth/neg_report_memory.py       # D78 prior-report continuity (T9)
python scripts/synth/test_report_prompt_experiment.py # offline experiment safeguards
python scripts/synth/test_report_parameter_experiment.py # controlled parameter matrix
python scripts/synth/test_report_correction_experiment.py # paired correction evaluation safeguards
python scripts/synth/neg_radar_noise.py         # radar/queue noise filters (R-A/B/C/D)
python scripts/secret_sweep.py                  # hygiene (no secrets tracked)
```

---

## Project structure

```
├── api_server.py                # FastAPI app (ports the engine to /api/*)
├── assets/                      # app.html (mockup fork) + fetchbridge.js
├── capture_run.py               # on-demand capture entrypoint
├── monitor/                     # ENGINE: seed, ingest, flags, store, gates…
├── corpus_calibrate.py          # baseline calibration + D75 body resolver
├── corpus_seed/                 # FROZEN panel artifacts (see table above)
├── scripts/                     # review/vocab/gold-set/validation tooling
├── backtest/                    # historical replay records; raw HTML removed
├── docs/
│   ├── updated_spec11.12.md     # WORKING SPEC (authoritative, current)
│   ├── DECISIONS.md             # rulings D1–D88+
│   ├── EVALUATOR_SETUP.txt      # authoritative setup template; private copy supplied separately
│   ├── KEYS_FOR_EVALUATION.md   # supplementary provider background
│   └── …
└── README.md                    # this file
```
