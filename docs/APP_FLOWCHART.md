# Bev Trend Monitor: System Flowchart

This document shows how the application works end to end, from building the venue sample to delivering flags and reports to the end user. It reflects the MVP capture build integrated into `main` (PR #18), with December 1 evidence. Historical test counts below apply to the recorded runs, not a fresh release test. This document replaces `docs/SYSTEM_AT_A_GLANCE.md`, which is deprecated.

**Summary:** menus are the evidence, deterministic rules raise the flags, the LLM explains the results, and every new drink requires human approval.

**Color key:** blue = external platform · purple = LLM step (course endpoint) · peach = human decision · green = project code (deterministic rules). Gray rounded boxes link to another section. Names such as `sightings` are tables in the SQLite store (`data/monitor.db`).

---

## Overview

```mermaid
flowchart LR
  classDef sec fill:#f8fafc,stroke:#475569,color:#0f172a,stroke-width:1.5px
  A["<b>1 · One-time setup</b><br/>venue sample + baseline"]:::sec
  B["<b>2 · Capture</b><br/>collect fresh evidence"]:::sec
  C["<b>3 · Flag engine</b><br/>deterministic rules"]:::sec
  D["<b>4 · Outputs</b><br/>reports + app"]:::sec
  E["<b>5 · New drinks</b><br/>discovery and review"]:::sec
  F["<b>6 · Validation</b><br/>tests and controls"]:::sec
  A --> B --> C --> D
  B --> E
  E -->|"approved drinks join<br/>the next capture"| B
  F -.->|validates| C
```

---

## 1 · One-time setup: build the venue sample and baseline

```mermaid
flowchart TB
  classDef plat fill:#dbeafe,stroke:#2563eb,color:#0f172a
  classDef ai fill:#ede9fe,stroke:#7c3aed,color:#0f172a
  classDef human fill:#ffedd5,stroke:#ea580c,color:#0f172a
  classDef code fill:#dcfce7,stroke:#16a34a,color:#0f172a
  classDef stub fill:#f3f4f6,stroke:#9ca3af,color:#374151,stroke-dasharray:4 3

  reg["<b>Public license records</b><br/>NY SLA · Chicago business licenses ·<br/>Denver liquor licenses · CA ABC (LA County) ·<br/>TABC (Houston) · King County inspections (Seattle)"]:::plat
  places["<b>Google Places API</b><br/>Live check at build time: open,<br/>on-premise drink venue.<br/>Places attributes are not stored;<br/>place IDs are kept"]:::plat
  mix["<b>Score and mix</b><br/>Bar/cocktail 35% · restaurant with bar 35%<br/>· upscale/lounge 15% · neighborhood 15%"]:::code
  pages["<b>Locate menu pages</b><br/>Classified as HTML, PDF,<br/>image-only or blocked"]:::code
  audit["<b>Coverage audit</b><br/>Course LLM review + 3 correction passes;<br/>all 74 venues yield usable menus (D65)"]:::ai
  roster["<b>74 venues, 6 metros</b><br/>NYC 12 · CHI 10 · DEN 12<br/>HOU 13 · LA 14 · SEA 13"]:::code
  freeze["<b>Baseline freeze</b><br/>Menu text saved per venue<br/>+ sha256 manifest"]:::code
  calib["<b>Calibration</b><br/>Per drink: baseline venue count (B),<br/>Bluesky and news history"]:::code
  next(["To 2 · Capture"]):::stub

  subgraph pick["Select the venues"]
    direction LR
    reg --> places --> mix --> pages
  end
  subgraph lock["Verify menus and freeze the baseline"]
    direction LR
    audit --> roster --> freeze --> calib
  end
  style pick fill:#ffffff,stroke:#cbd5e1
  style lock fill:#ffffff,stroke:#cbd5e1
  pick --> lock --> next
```

**Frozen venue list (D87):** the 74-venue list was built with manual review and swaps, so it ships as a frozen file (`corpus_seed/clean/roster_freeze_d65.csv`). The code that built it was removed from the repo; `corpus_venue_list_memo.md` records the method. `python -m monitor.seed --seed` rebuilds the store from the frozen list.

---

## 2 · Capture: collect fresh evidence

Captures run on demand under any tag (for example `2026-11-25` or `run-3`); a capture started from the app without a tag gets a timestamp. Only one capture can run at a time. Each capture collects into a temporary copy of the store and saves its results in one step, so a failed or stopped capture leaves the last saved checkpoint unchanged (PR #18). Under the team's capture protocol (`TESTING_PLAN.md` §5), test captures run on a copy of the store, and capture health is reviewed before acceptance: menu coverage, channel results, report status, logs and frozen artifacts are inspected. Exit 0 indicates Complete; exit 22 indicates Partial and requires review of its missing coverage or failed stages rather than automatic rejection or automatic acceptance. Unread menus make a capture Partial (exit 22) with its results saved; the team accepted the Dec 1 checkpoint as Partial at 72/74 menus because both failures were on the venue side (`docs/CLOSEOUT_CHECKS_2026-12-01.md`).

```mermaid
flowchart LR
  classDef plat fill:#dbeafe,stroke:#2563eb,color:#0f172a
  classDef ai fill:#ede9fe,stroke:#7c3aed,color:#0f172a
  classDef human fill:#ffedd5,stroke:#ea580c,color:#0f172a
  classDef code fill:#dcfce7,stroke:#16a34a,color:#0f172a
  classDef stub fill:#f3f4f6,stroke:#9ca3af,color:#374151,stroke-dasharray:4 3

  calib(["From 1 · Calibration"]):::stub
  fromnew(["From 5 · New drinks"]):::stub
  tracked["<b>Tracked set</b><br/>25 drinks + aliases (entities).<br/>Capped at 25"]:::code
  start["<b>Start a capture</b><br/>Capture &amp; refresh in the app,<br/>or capture_run.py with a tag"]:::human
  guard{"<b>Pre-capture checks</b><br/>Store seeded?<br/>At least 1 tracked drink?<br/>Review queue empty?<br/>No other capture running?"}:::code
  refused(["Refused and logged<br/>exit 3–7, 23 or 24"]):::stub
  lockn["<b>Capture reserved</b><br/>Attempt recorded; work runs on a<br/>temporary copy. Capture button disabled"]:::code
  media["<b>Media Cloud API</b><br/>Exact-phrase story counts per drink,<br/>past week (8-day window), US national;<br/>1 call per 32 s"]:::plat
  bsky["<b>Bluesky API</b><br/>Post search per drink: total,<br/>7-day, 30-day and prior 30-day counts"]:::plat
  sites["<b>Venue websites</b><br/>74 drink menus, multi-page;<br/>PDF text extracted with pypdf"]:::plat
  scanner["<b>Menu scanner</b><br/>Word-boundary match for the 25 drinks<br/>→ sightings (tagged with the capture),<br/>menu_bodies"]:::code
  radar["<b>Radar</b><br/>Unmatched phrases next to a price (case-insensitive)<br/>→ novel_tokens. Skips known vocabulary;<br/>dismissed terms are refused"]:::code
  evid["<b>Evidence builder</b><br/>Per drink and metro: venues listing it<br/>out of menus read this capture,<br/>Bluesky, news → evidence"]:::code
  toflags(["To 3 · Flag engine"]):::stub
  tonew(["To 5 · New drinks"]):::stub

  calib -->|used by every capture| tracked
  fromnew -->|added before the next capture| tracked
  tracked --> start --> guard
  guard -->|no| refused
  guard -->|yes| lockn
  lockn --> media
  lockn --> bsky
  lockn --> sites
  sites --> scanner
  scanner --> radar --> tonew
  media --> evid
  bsky --> evid
  scanner --> evid
  evid --> toflags
```

**Stage order:** pulls and evidence → new-drink context → flag engine and gates → capture report (always on from the app) → save checkpoint → snapshot.

**Failure handling (D74, PR #18):** every stage is wrapped, so a failure is written to `events` instead of crashing silently. A failure in the menu pulls or the flag engine stops the run and nothing is saved; the previous checkpoint stays as it was. The run finishes as INCOMPLETE (exit 22, shown as Partial in the app), with its results saved, when any menu could not be read, a Bluesky or news channel is dead or partial, or the context, report or snapshot step fails. A capture process that dies is marked failed automatically.

**Missing vs zero (D85):** a Bluesky or news pull that fails for a drink is stored as missing and shown as "—", so 0 always means a measured zero. A venue whose menu could not be read is left out of that capture's count instead of counting as a zero (E4).

**Re-runs (T1, D90):** re-running the latest tag replaces its rows instead of adding a second copy; re-running an older tag is refused (exit 24).

| Exit code | Meaning |
|---|---|
| 3 | Refused: no tracked drinks to capture |
| 4 | Refused: review queue is not empty; every candidate must be reviewed before capturing (D80) |
| 5 / 6 / 7 | Refused: reference files, baseline or venues missing; the store is not seeded (D88) |
| 20 | Stopped: the pull stage failed or no menu could be read; nothing saved |
| 21 | Stopped: flag engine or the news/Bluesky gates failed; nothing saved |
| 22 | Completed as INCOMPLETE (Partial in the app), results saved: a menu could not be read, a Bluesky or news channel was dead or partial, or the context, report or snapshot step failed |
| 23 | Refused: another capture is already running |
| 24 | Refused: re-running an older tag, or a reserved tag (D90) |

---

## 3 · Flag engine: deterministic rules

For each drink, the menu path is an ordered ladder that assigns at most one menu-path flag per capture. A drink on menus in 2 or more metros is evaluated only for Diffusing (D86); otherwise it receives no menu flag. A drink in one metro is evaluated for Adopting, which also requires Bluesky or news activity, and failing that for Emerging · menu (jump threshold). The ladder runs per drink and never stops the overall pass. Saturating, the news gate and the Bluesky gate are evaluated separately for every drink, so one drink can carry several flags (one row per flag).

*Verified:* multiple flags per drink occur in practice. The capture runs all three flag producers (menu path, news gate, Bluesky gate), and a synthetic run produced both `saturating` and `adopting` for one drink in one capture. The capture report groups flags by drink and passes the full flag list to the LLM.

**B check:** the Emerging flags and Adopting fire only for drinks found on fewer than 5 venues at baseline. Drinks above that threshold are logged in `events` as news-regime and are not flagged.

**Diffusing (D86):** a metro's first sustained appearance is the first capture where the drink is listed and is still listed in the next capture. With two or more such metros, the arrival lag is the number of captures between the first and the last. A lag of 1 to 8 with Bluesky or news activity inside that span is Diffusing. A lag of 0 is a nationwide debut and a lag above 8 is too slow; both are logged, not flagged. A metro seen only in the latest capture shows as "pending confirm" until the next capture.

**Activity:** only a measured Bluesky or news count above 0 counts; a missing value from a failed pull never does (D85). Both sources are national, so each counts once.

```mermaid
flowchart TB
  classDef plat fill:#dbeafe,stroke:#2563eb,color:#0f172a
  classDef ai fill:#ede9fe,stroke:#7c3aed,color:#0f172a
  classDef human fill:#ffedd5,stroke:#ea580c,color:#0f172a
  classDef code fill:#dcfce7,stroke:#16a34a,color:#0f172a
  classDef stub fill:#f3f4f6,stroke:#9ca3af,color:#374151,stroke-dasharray:4 3

  evid(["From 2 · Evidence builder"]):::stub

  q1{"How many metros<br/>list it this capture?"}:::code
  d1{"Sustained in 2+ metros?<br/>(listed two captures in a row)"}:::code
  pend["Pending confirm<br/>logged, no flag yet"]:::stub
  d2{"Arrival lag between<br/>metros, in captures?"}:::code
  debut["Nationwide debut<br/>logged, no flag"]:::stub
  d3{"Bluesky or news activity<br/>within the lag span?"}:::code
  c1{"Any Bluesky or<br/>news activity?"}:::code
  q3{"Menu jump of at least<br/>max(2, 3× the prior<br/>8 captures' total)?"}:::code
  diff["<b>Diffusing</b>"]:::code
  adopt["<b>Adopting</b><br/>(B check)"]:::code
  emmenu["<b>Emerging · menu</b><br/>(B check)"]:::code
  none["No menu flag"]:::stub

  satq{"On 50% or more of a<br/>metro's active venues?"}:::code
  sat["<b>Saturating</b>"]:::code

  news{"News: ≥1.5× the same month<br/>in both prior years, above a floor,<br/>2 consecutive months?"}:::code
  emnews["<b>Emerging · news</b><br/>emerging:media (B check)"]:::code

  bs{"Bluesky: at least 5 and ≥1.5× the<br/>previous 7-day or prior 30-day count,<br/>with a previous count of at least 1?"}:::code
  embsky["<b>Emerging · Bluesky</b><br/>emerging:bsky (B check)"]:::code

  saved[("<b>Saved to flags</b><br/>Each flag records its channel (menu, media or bsky)<br/>and the values that triggered it")]:::code
  toout(["To 4 · Outputs"]):::stub

  evid --> q1
  q1 -->|2 or more| d1
  q1 -->|1| c1
  d1 -->|not yet| pend
  d1 -->|yes| d2
  d2 -->|0| debut
  d2 -->|more than 8| none
  d2 -->|1 to 8| d3
  d3 -->|yes| diff
  d3 -->|no| none
  c1 -->|yes| adopt
  c1 -->|no| q3
  q3 -->|yes| emmenu
  q3 -->|no| none
  evid --> satq -->|yes| sat
  evid --> news -->|yes| emnews
  evid --> bs -->|yes| embsky
  diff --> saved
  adopt --> saved
  emmenu --> saved
  sat --> saved
  emnews --> saved
  embsky --> saved
  saved --> toout
```

---

## 4 · Outputs

```mermaid
flowchart LR
  classDef plat fill:#dbeafe,stroke:#2563eb,color:#0f172a
  classDef ai fill:#ede9fe,stroke:#7c3aed,color:#0f172a
  classDef human fill:#ffedd5,stroke:#ea580c,color:#0f172a
  classDef code fill:#dcfce7,stroke:#16a34a,color:#0f172a
  classDef stub fill:#f3f4f6,stroke:#9ca3af,color:#374151,stroke-dasharray:4 3

  saved(["From 3 · Saved flags"]):::stub
  snap["<b>Snapshot</b><br/>End of each capture: dated store copy,<br/>sha256 manifest, JSONL evidence export"]:::code
  report["<b>LLM report</b> (Qwen3.6-35B-A3B, temp 0.6)<br/>One capture report, written at capture time and saved;<br/>reads the previous capture's report (D78).<br/>Real captures only (D59) → reports"]:::ai
  events["<b>Events (audit log)</b><br/>Pull failures, refusals, retries<br/>and decisions, with exit codes → events"]:::code
  app["<b>FastAPI app</b> (api_server.py → assets/app.html,<br/>127.0.0.1:7861)<br/>Landing: Capture &amp; refresh · Trend Explorer:<br/>Trend report, Flags vs previous capture ·<br/>Review Queue: queue, Watched set ·<br/>Operations: Status, Audit log"]:::code
  reader["<b>End user</b><br/>Bar manager or beverage director:<br/>reviews flags and reports"]:::human

  saved --> snap
  saved --> report --> app
  saved --> app
  events --> app
  app --> reader
```

**App:** the FastAPI app replaced the Gradio interface. It serves the agreed mockup (`UI_OUTPUT_CONTRACT`) with live data; `app.py` holds the data functions behind its endpoints.

**Report memory (D78):** each capture report reads the previous capture's report for continuity. The report is given menu counts per metro and Bluesky and news counts as national figures, and it is saved at capture time instead of being regenerated each time it is opened. If the stored report is missing or failed, opening it in the app generates it once at the same temperature and logs the retry in `events`; the capture outcome and snapshot do not change (PR #18).

**Shipped checkpoint (Dec 1):** `data/monitor.db` holds the baseline plus the Dec 1 checkpoint capture, and that capture's frozen store copy, manifest and evidence export are in `data/snapshots/`. The next capture compares against it.

---

## 5 · New drinks: discovery and review

Candidates reach review two ways: unmatched phrases from the radar, and known vocabulary terms that graduate (the only path for vocabulary terms, D77). The review queue holds at most 25 distinct candidates, admitted by how many metros and venues list them (D72, Option A), and must be fully reviewed before the next capture can start (D80). The context pass runs inside each capture; graduation (`scripts/graduate_vocab.py`) and LLM classification (`scripts/llm_elevate.py`) run as separate steps afterward. Reviewers act in the app's Review Queue; a candidate shows "unclassified · awaiting review" until the LLM classification step has run.

```mermaid
flowchart LR
  classDef plat fill:#dbeafe,stroke:#2563eb,color:#0f172a
  classDef ai fill:#ede9fe,stroke:#7c3aed,color:#0f172a
  classDef human fill:#ffedd5,stroke:#ea580c,color:#0f172a
  classDef code fill:#dcfce7,stroke:#16a34a,color:#0f172a
  classDef stub fill:#f3f4f6,stroke:#9ca3af,color:#374151,stroke-dasharray:4 3

  radar(["From 2 · Radar<br/>unmatched phrases"]):::stub
  ctx["<b>Context pass</b> (during capture)<br/>Top 10 by venue and metro spread get<br/>Bluesky and news counts; context only, never a flag"]:::code
  batch["<b>Review batch</b><br/>15 candidates per round,<br/>at least 5 with no known match.<br/>Graduates are guaranteed a slot"]:::code
  vocab["<b>Vocabulary list</b><br/>439 known terms in 11 categories;<br/>retired trends move here"]:::code
  grad["<b>Vocabulary graduation</b><br/>New on 3+ venues in one capture,<br/>or 2+ across consecutive captures,<br/>and rare at baseline or above its<br/>baseline count → candidate"]:::code
  elev["<b>LLM classification</b><br/>Assigns one of 6 classes and checks<br/>whether the term is known to the LLM"]:::ai
  person["<b>Human review</b><br/>The only path into the tracked set.<br/>The LLM never adds a drink"]:::human
  tomb["<b>Tombstones</b><br/>1,008 dismissed terms;<br/>never presented again"]:::code
  manual["<b>Manual add</b><br/>Operator-reported drink via the<br/>Watched set tab or add_monitor_token.py"]:::human
  promote["<b>Add to tracked set</b><br/>Checks the 74 baseline menus first (D75):<br/>absent → added as new with B = 0;<br/>present → added as established"]:::code
  tracked(["To 2 · Tracked set<br/>included in the next capture"]):::stub
  tovocab(["Filed in the vocabulary list<br/>as a known term"]):::stub

  radar --> ctx --> batch --> elev
  vocab -->|only path for<br/>known terms| grad --> batch
  elev --> person
  person -->|Promote| promote
  person -->|Add to vocab| tovocab
  person -->|Dismiss| tomb
  manual --> promote
  promote --> tracked
```

---

## 6 · Validation and controls

| Check | Purpose |
|---|---|
| **Synthetic engine suite** (`scripts/synth/run.py`) | 40 constructed scenarios with known expected flags, including D86 lag cases; all pass |
| **Negative integrity tests** (`scripts/synth/neg_integrity.py`) | Re-runs, dead channels, event tags, secret defaults and the queue cap (T1, T2, T6, T7); 13 of 13 pass |
| **Capture-integrity suite** (`scripts/synth/neg_capture_integrity.py`, PR #18) | One-step save, failed re-runs keeping the last checkpoint, missing sources, snapshot failure and promotion guards; 25 tests |
| **Full regression suite** (pytest, `docs/CLOSEOUT_CHECKS_2026-12-01.md`) | 91 tests plus 27 subtests pass on macOS, including the submission acceptance checks; native Windows CI (Python 3.11 and 3.14, `.github/workflows/windows-regressions.yml`) passes |
| **Live test captures** (`docs/diagnostics/`) | Diagnostic captures on Nov 29–Dec 1, including one on native Windows (diag-1201-a, PR #20), and the Dec 1 checkpoint capture; report numbers checked against the stored evidence |
| **Menu-path replay** (`scripts/menu_path_validation.py`) | Controlled replay of the menu path; found and fixed the prior-count defect (D45) |
| **Back-test, 2024–25** (`docs/BACKTEST_VALIDATION.md`) | Historical experiment only; sparse menu replay was abandoned and does not validate current detection accuracy |
| **Gold set** (`docs/GOLD_SET_PROTOCOL.md`) | Deferred precision/recall study; not completed or required for accepted MVP scope |
| **Testing plan** | Historical v3.3 plan and amendments; subsequent outcomes are in the submission acceptance and closeout records; unexecuted cases remain deferred |
| **Capture protocol** | `TESTING_PLAN.md` §5: test captures on a store copy, a health check before a capture is kept, integrity checks and screenshots |
| **Capture controls** | Pre-capture checks (D72, D80, D88, D90), stage-level failure handling with exit codes (D74), one capture at a time (D79), one-step save and attempt tracking (PR #18) |
| **Decision log** (`docs/DECISIONS.md`) | D01 onward: each rule recorded before it was tested against data |
| **Secret sweep** (`scripts/secret_sweep.py`) | Confirms no API keys are committed; keys are submitted separately through Canvas, using a private copy of `docs/EVALUATOR_SETUP.txt` |
| **SQLite store** (`data/monitor.db`) | Holds every table above. `python -m monitor.seed --seed` rebuilds the baseline store from the D65 freeze roster. The shipped store holds the baseline (D83) plus the Dec 1 checkpoint capture, adopted as the submission artifact; diagnostic capture stores are never committed. Evaluators follow `docs/EVALUATOR_SETUP.txt` and do not seed or rebuild |

---

## Code map

| Step | File |
|---|---|
| Frozen venue list and baseline | `corpus_seed/clean/roster_freeze_d65.csv`, `monitor/seed.py`, `corpus_baseline*.py`, `corpus_calibrate.py`, `corpus_media_baselines.py` |
| Start a capture | `capture_run.py`, `scripts/run_capture.sh` (renamed from `weekly_run.py`, D71), `monitor/capture_jobs.py` (one-step save, attempt status), `monitor/operation_lock.py`, `monitor/capture_lock.py` |
| Pulls, menu scanner, evidence builder | `monitor/ingest.py`, `monitor/baseline_channels.py`, `monitor/textmatch.py` |
| Flag engine | `monitor/flags.py`, `monitor/media_gate.py` |
| Reports | `monitor/report.py` |
| Events log, snapshot, store | `monitor/events.py`, `monitor/snapshot.py`, `monitor/store.py` |
| App and controls | `api_server.py`, `assets/app.html`, `assets/fetchbridge.js`, `app.py` (data functions), `monitor/controls.py` (capture checks, promote, add to vocab, dismiss, add drink, retire) |
| Radar, context pass, review batch | `monitor/radar.py`, `monitor/novel_context.py`, `monitor/review_batch.py` |
| LLM classification | `scripts/llm_elevate.py` |
| Adding, graduating and retiring drinks | `scripts/promote_novel.py`, `scripts/add_monitor_token.py`, `scripts/graduate_vocab.py`, `scripts/retire_trend.py` |

---

## Revision history

**Dec 1, 2026 (rev. 8):** added the Dec 1 checkpoint: the store now ships with it (accepted as Partial at 72/74 menus), with its frozen copy in `data/snapshots/`. Exit 22 is labeled Partial, a missing or failed report is generated once when opened and the retry is logged, vocabulary and tombstone counts are current, and the full regression suite, native Windows CI, the Windows diagnostic capture and the evaluator setup file are listed.

**Nov 30, 2026 (rev. 7):** updated to the MVP capture build (`fix/mvp-capture-integrity`, PR #18). Captures now run on a temporary copy and save in one step, any unread menu marks a capture INCOMPLETE, exit 24 added, the PR #6 fixes and D78 report memory are built, the Bluesky floor is 5, the report runs at temperature 0.6 and is saved at capture time, the queue admits candidates by spread, and vocabulary and tombstone counts, tests and the store note are current.

**Nov 27, 2026 (rev. 6):** updated to the submission build (`astra_pass`, PR #5). D85 (failed pull stored as missing) and D86 (Diffusing arrival lag) are now built and drawn as such; the FastAPI app replaces the Gradio app and the mockup node; D78 report memory is marked not done; added the store-seeded check (D88, exit 5–7), the frozen venue file (D87), testing plan v3, and the PR #6 fixes as *Pending*.

**Nov 24, 2026 (rev. 5):** added the agreed but unbuilt changes for failed pulls (D85) and the Diffusing arrival lag (D86) as *Planned* notes, the frozen venue list (D87), and the capture protocol and testing plan v2.

**Nov 23, 2026 (rev. 4):** applied amendments 7–10 in `docs/FLOWCHART_AMENDMENTS.md`:

- The pre-capture check now requires an empty review queue (D80).
- Radar matching is case-insensitive (D81).
- Clarified that the menu-path ladder runs per drink, with a verified note on multiple flags per drink.
- Removed the Opportunity gap tab (D82).

Also updated the mockup description to the agreed UI surface, which excludes the diffusion and opportunity-gap views, and the store note for the prebuilt submission store (D83).

**Nov 22, 2026 (rev. 3), accuracy review against the code:**

- Corrected the menu path in the flag engine. A drink in 2+ metros with no Bluesky or news activity receives no menu flag; Emerging · menu applies only to a drink in one metro with no Bluesky or news activity.
- Reports: the capture report is generated when a capture runs with `--reports`; drink reports are generated on demand in the app.
- Corrected the license sources: Seattle uses King County inspection records, as no Washington license list was available.
- Added the Media Cloud query window (last 7 days, US national collection).
- Noted which new-drink steps run during a capture and which run separately.
- Removed personal names.

**Nov 22, 2026 (rev. 2):** applied the six amendments in `docs/FLOWCHART_AMENDMENTS.md`: capture entry point and lock (D71, D79), radar vocabulary exclusion (D77), graduate priority in the review batch (D77), failure handling and exit codes (D74), report continuity (D78), and deprecation of `SYSTEM_AT_A_GLANCE.md`. Also added pre-capture checks (D72), the three review actions with tombstones (D73), the baseline check on promotion (D75) and the new app controls.

**Nov 21, 2026 (rev. 1):** first version, drawn from `main` through D70.

## Scope of this chart

Exact thresholds and edge cases are documented in `docs/DECISIONS.md` and `docs/NEGATIVE_TESTS.md`. Known defects are not drawn; the open ones are listed in the T-list in `TESTING_PLAN.md`. D76 (parallel channel pulls) is out of scope. To correct a step, edit the Mermaid source in this file or open an issue.
