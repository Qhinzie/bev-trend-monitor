# Testing & debugging plan — bev-trend-monitor

> **Artifact status — 2026-12-03:** Historical v3.3 testing register with later amendments. Its original branch heads, open-PR statuses and defect labels are retained as provenance. Use SUBMISSION_ACCEPTANCE_2026-12-01.md and CLOSEOUT_CHECKS_2026-12-01.md for subsequent outcomes; remaining release checks are listed in ARTIFACT_STATUS.md. Do not treat every original scenario as completed.

**Owner:** the testing lead (debugging, validation, testing) · **Reviewer / merge:** the QA lead ·
**Smoke-test runs + screenshots:** the back-end lead and the research lead · **Front-end integration:** the UI lead

**Version 3.3 — refreshed 2026-11-27** against `astra_pass` @ [`3ff2856`](https://https://github.com/the research lead/bev-trend-monitor/tree/3ff2856), the back-end lead's
integration branch, which reaches `main` through PR [#5](https://PR #5). It contains all of PR [#2](https://PR #2), the FastAPI app
(`api_server.py` + `assets/app.html`; the Gradio UI was deleted from `app.py`, B1), the shipped store (`data/monitor.db`, B3), the D78 port
(all of PR [#3](https://PR #3)) with its tests, the T3/T8/T10–T15 fixes, `data/aliases.json` and the D90 re-run guard. The T2/T6 fixes and the NEG integrity suite are in
PR [#6](https://PR #6) (`822e9ca`, targets `astra_pass`, not merged yet). PR #5 is approved (the testing lead, 2026-11-27). `main` is @ `340fbbc`.
History: v1 2026-11-16 (`a9a2b12`) · v2 2026-11-23 (`main` `28711cc` + PR #2) · v3 2026-11-25 (`9014bab`) · v3.1 2026-11-25: adds T9 (D78 not done), T6/T7 owners, closes §7.9 (the QA lead's review notes) · v3.2 2026-11-27 (`4804116`): re-verified against `c67e092` + PR #6; T1–T13 statuses, D78 now built, D90, new findings T14–T17 · v3.3 2026-11-27: re-verified against `3ff2856` + PR #6; D78 tested (NEG-R7, 9/9, two edge cases fixed), T14 and T15 fixed.

This plan works alongside, not instead of:

- `scripts/synth/` (D53): positive tests — the engine fires when it should (40 scenarios).
- `scripts/menu_path_validation.py`: menu-path replay, extended on `astra_pass` with E1–E5, B1/B3 and T3 checks.
- `scripts/synth/neg_integrity.py` (PR #6): negative tests for T1/T2/T6/T7 (NEG-E16, E16b–d, F5, R6, K1).
- `scripts/synth/neg_report_memory.py` (on `astra_pass`, `3ff2856`): D78 report-memory tests (NEG-R7, R7b–i), LLM stubbed.
- `docs/NEGATIVE_TESTS.md` (the research lead): edge cases. Its IDs (`NEG-E*`, `NEG-S*`, `NEG-F*`, `NEG-R*`) are used below rather than renumbered.
- *Assignment Lessons and Reusable Agent Prompts* (team SharePoint, Nov 18): the grader's-path rules from A2/A3. Section 6 turns them into checks.

Evidence labels: **Reproduced** = run against the real code on a throwaway database (Appendix) ·
**Read** = confirmed by reading the code, not run · **Per D-log** = stated in `docs/DECISIONS.md`, not re-verified here.

---

## 1. Status of every defect (`astra_pass` @ `3ff2856` + PR #6)

| ID | Defect (from v2) | Status on `astra_pass` | Evidence |
|---|---|---|---|
| **T1** | Re-running a capture duplicates data | **Fixed** (`cc29fea`, from PR #6): unique index on `evidence(week, metro, entity)` with a one-time de-dup (earliest id, latest values); `set_evidence` is an upsert that keeps the row id, so a re-run keeps its place in the capture order (the research lead's PR #6 review); every flag stage clears its own flag types before recompute; a re-run purges the tag's earlier sightings. Distinct same-day tags stay distinct (the back-end lead's condition). | **Reproduced** (Appendix, 2026-11-27) + NEG-E16, E16b–d |
| **T2** | Failed Bluesky / Media Cloud pull stored as 0; capture still "succeeds" | **Storage fixed** (D85, `a75677c`). **Exit signalling fixed in PR #6:** a dead or partial channel logs an `error` event under the capture tag and the capture ends INCOMPLETE (exit 22); a Bluesky window-query failure now counts as unmeasured (`cc29fea`). **Still open:** Media Cloud 429s are not retried. | **Reproduced** (NEG-F5) — **on PR #6, not yet on `astra_pass`** |
| **T3** | Address/footer text counts as a drink ("Manhattan, NY") | **Fixed** (`1c38431`): menu scans keep only the menu region. | **Reproduced** (Appendix: 1 → 0) + menu-path T3 checks |
| **T4** | Failed venue stays in the denominator | **Fixed** (E4, `4aa607d`): denominator = venues actually read this capture; a measured disappearance is written as `0/readable`. Per the back-end lead's ruling §7.4. | Read |
| **T5** | Corroboration = any count > 0; Diffusing lag unused | **Fixed by design** (D86, `cd6e840`): Diffusing needs an arrival lag of 1–8 captures between metros, with a persistence floor; latest-capture verdicts render "pending confirm"; corroboration must fall within the window. | Read + Per D-log |
| **T6** | Report failures logged with an empty tag | **Fixed in PR #6:** the 5 `report.py` events and the 4 `media_gate.py` events carry the capture tag (or `baseline`). An LLM failure in `--reports` now also ends the capture INCOMPLETE (exit 22) instead of 0. **`astra_pass` alone still logs the report events with `''`.** | **Reproduced** (NEG-R6) — on PR #6 |
| **T7** | Class LLM key is a code default | **Fixed** (`1c38431` and PR #6, identical): env-only `LLM_API_KEY`, a clear error when it's missing, placeholder in `.env.example`, row in `KEYS_FOR_EVALUATION.md`. | **Reproduced** (NEG-K1) + Read |
| **T8** | Numbers in docs disagree | **Fixed** (`1c38431`): synth README (40 scenarios, M4 resolved); `GOLD_SET_PROTOCOL.md` (74 venues; the `week1` marker name is explained); `SYSTEM_AT_A_GLANCE` stays, marked deprecated. | Read |
| **T9** | Docs describe a feature the build lacked: D78 report memory | **Built and tested** (`1c38431`; PR #3 fully absorbed per the back-end lead). The spec and `DECISIONS.md` describe it accurately. NEG-R7 (9 tests): the next report reads the previous capture's report, last capture only; error, empty and "No flags" reports are skipped; no prior block on the first capture; a refresh reads the capture before it. Two edge cases found and fixed (T18, T19). | **Reproduced** (`neg_report_memory.py` 9/9; mutation-checked) |
| **T10** | `scripts/run_capture.sh` hardcoded a local path (the QA lead) | **Fixed** (`a9122fd`): derives its own root; `--reports` passes through. | Read |
| **T11** | D75 check skipped by `promote_novel.py --derive-freq` (the QA lead) | **Fixed** (`a9122fd`): baseline verification is unconditional. | Read |
| **T12** | App promote skipped the Media Cloud YoY backfill (the QA lead) | **Fixed** (`a9122fd`): the app path backfills like the CLI `--media-backfill`. | Read |
| **T13** | Unresolvable baseline counted as a verified zero (the QA lead) | **Fixed** (`a9122fd`): an indeterminate baseline refuses the promotion. | Read |
| **T14** | Fresh clone couldn't capture (2026-11-27) | **Fixed** (`065c143`): `data/aliases.json` is committed. Before, the D88 guard refused every capture on a fresh clone with exit 5. On a clean copy of `3ff2856`, `capture_guard` now passes for a new tag (rc 0). | **Reproduced** (guard called directly; no full capture run) |
| **T15** | D90 re-run guard edge cases | **Fixed** (`7159217`): (a) a `baseline` re-run is refused, exit 24 (was allowed); (b) the latest tag is taken from real captures only, so a `verify-*` capture no longer blocks refreshing the real latest one (was exit 24). | **Reproduced** (scratch store) |
| **T16** | Shipped store changes on every run (new) | **Open, low.** Any run, even a refused capture, writes an audit event to the tracked `data/monitor.db`, so `git status` always shows it modified; two people committing it would conflict. | **Reproduced** |
| **T17** | Mockup leftovers in the app page (new) | **Open, low.** `assets/app.html` still has `week1` placeholders in `STATUS`/`CAPS` (~L432–489, L965) and debug text `has_capture(week1) = false` (L926). The title and the hardcoded date option are fixed. | Read (`3ff2856`) |
| **T18** | D78: a scratch capture broke report continuity (NEG-R7h) | **Fixed** (`f34d796`): a `verify-*` capture between two real captures became the "prior capture", so the next report got no prior report. `prior_capture_week()` now uses real captures only (its only callers are the two report functions). | **Reproduced** (failed on `510a217`, passes on `3ff2856`) |
| **T19** | D78: a real report mentioning "no flags" was dropped (NEG-R7i) | **Fixed** (`f34d796`): the stub filter matched "no flags" anywhere in the text; it now matches only the stub's opening (`No flags for week`). | **Reproduced** (failed on `510a217`, passes on `3ff2856`) |

Earlier items, for the record: Emerging prior count fixed (D45) · PDF menus fixed (`pypdf`) · Bluesky dedup fixed (URI index) · Opportunity gap removed (D82) · crashes reach the events log via the D74 stage wrapper · app refresh and arbitrary capture tags handled in the new app.

---

## 2. What still needs fixing (before the capture pass)

| ID | Sev. | Remaining work | Where / owner |
|---|---|---|---|
| **T2/T6** | **High** | Merge PR #6 into `astra_pass` so dead-channel and LLM-down captures exit 22 and every event carries its tag. Mergeable at `822e9ca` (merges cleanly onto `3ff2856`); awaiting the QA lead's review. PR #5 should not merge into `main` before it. | the QA lead reviews · the testing lead merges |
| **Fresh suite** | **High** | After PR #6 merges: one clean-clone run of every suite (NEG integrity, NEG report memory, synth, menu-path), the app boot and a dry capture, before any real capture. | the testing lead |
| **T2b** | Low | Media Cloud 429s: retry with back-off before storing as unmeasured. | the back-end lead (optional) · `ingest.py` |
| **T16** | Low | Agree that only one person commits `data/monitor.db` (after the final capture), and that everyone else resets it before committing. | Team |
| **T17** | Low | Remove the `week1` placeholders and debug text from `assets/app.html`. | the UI lead |
| **Done** | — | N1 (NEG-E16 counts raw rows, PR #6) · T9 tests (NEG-R7) · T14 · T15 · T18 · T19. | — |
| **Repo** | Low | Close PR #3 (absorbed) and PR #2 (contained in `astra_pass`); decide merge-or-delete for the `UI`, `flag-drill-app`, `repo-cleaning-pass` and `capture_diagnostics` branches, which have commits that aren't in `astra_pass`; delete `test/d78-report-memory` (its file is on `astra_pass`). | the back-end lead + the QA lead · the testing lead (test branch) |

---

## 3. One test matrix (merging the research lead's negative tests and this plan)

| Part | What | Runs on | Status |
|---|---|---|---|
| **A · Engine** | NEG-E1–E21 as a `NEG-E` family in `scripts/synth/schemas.py`, expected results written **before** running (D53 rule). Includes D86 arrival-lag cases: lag 0 → no Diffusing; lag 1–8 → Diffusing; lag > 8 → event; latest capture → "pending confirm". | Synthetic store | Ready to write — rulings §7 cover most cases |
| **B · Scanner** | NEG-S1–S6 + T3 as menu-text fixtures through `Ingester.scan_menu` | Synthetic store | S1 / T3 written test-first by the back-end lead (`1c38431`); `menu_path_validation.py` ALL PASS. S2–S6 to write |
| **C · Failure injection** | Section 4 matrix | Scratch copy of a real store | Run after PR #6 merges; exit 5 and exit 24 already reproduced |
| **D · Report** | NEG-R1–R5: only evidenced entities named; "—"/no data ≠ "no coverage"; attention-only labeled as candidate; "first sighted in our sample"; plus the D78 report-memory tests (NEG-R7, R7b–i) | Scratch store + course LLM (R1–R5); stubbed LLM (R7) | **NEG-R7 9/9** (`neg_report_memory.py`); R1–R5 after the first real capture (D59 gate) |
| **E · Re-run / integrity** | `neg_integrity.py`: NEG-E16 (same-tag re-run, raw rows), E16b (same-day tags stay distinct), E16c (de-dup on open), E16d (re-run keeps capture order), F5 (dead/partial channel), R6 (tagged events), K1 (no secret defaults) + the D90 guard (exit 24) + §5 step 4 checks | Synthetic + scratch store | **8/8 pass** on PR #6 and on `3ff2856` + PR #6; D90 guard checked by hand (probe), automated test to add |

Deliverable: one runnable suite (`scripts/synth/run.py` gains the `NEG-*` families) with a dated results matrix, same shape as `matrix_2026-11-18.json`.

---

## 4. Failure-injection matrix (Part C)

Run each on a **scratch copy** of the store (never the submission store) with `capture_run.py`. Record the exit code, the events rows, and a screenshot of the app's Operations / audit log screen.

| Case | How to inject | Expected | Today (`3ff2856` + PR #6) |
|---|---|---|---|
| Reference files missing (D88) | rename `scripts/vocabulary.json` or `data/aliases.json` | refused, **exit 5**, message at the capture button | **exit 5 reproduced** with `aliases.json` missing (it hit every fresh clone until T14 was fixed) |
| Baseline missing (D88) | fresh store with no `baseline` evidence | refused, **exit 6** | expected — verify |
| Corpus missing (D88) | store with 0 active venues | refused, **exit 7** | expected — verify |
| No tracked drinks | empty watched set | refused, **exit 3** | expected — verify |
| Review queue not empty (D80) | leave a candidate unreviewed | refused, **exit 4** | expected — verify |
| Second capture while one runs (D79) | start two captures | **exit 23**; button greyed | expected — verify |
| Bluesky creds missing / wrong (NEG-F2) | unset or corrupt `BLUESKY_APP_PASSWORD` | error event; stored as missing; no `emerging:bsky`; capture INCOMPLETE | `NULL` ✓; error event under the tag + exit 22 with PR #6 (NEG-F5) — verify end to end |
| Media Cloud token bad / 429 (NEG-F1) | wrong `MEDIACLOUD_API_TOKEN`; shorten the 32 s sleep | retry/back off, then missing + error; "News unavailable" | `NULL` ✓; exit 22 with PR #6; **no retry** (T2b) |
| LLM endpoint down | `LLM_PORT=1` with `--reports` | report `status=error` shown as a failure; flags unaffected; **exit 22** | tagged error event + exit 22 with PR #6 (NEG-R6) — verify end to end |
| One venue times out (NEG-F3) | point one `menu_url` at a dead host | coverage-gap event; venue excluded from denominator | excluded ✓ (Read) — verify |
| Whole metro fails (NEG-F4 / E20) | dead hosts for all Seattle venues | metro shown as no data; no divide-by-zero | verify |
| Flag engine crash | raise inside `FlagEngine.run` | error row; **exit 21**; no snapshot | expected per D74 — verify |
| Same capture run twice (NEG-E16) | re-run the latest tag | identical rows; capture order unchanged | **identical rows ✓** (Appendix, NEG-E16/E16d) |
| Old capture re-run (D90) | re-run a tag that isn't the latest | refused, **exit 24**, message names the latest tag | **exit 24 reproduced**, including a `baseline` re-run (T15 fixed) |

**Pass rule ("red only when it's really red"):** each injected failure produces exactly one visible event at the right level and the matching exit code; a clean capture produces zero `error` rows.

---

## 5. Capture protocol for the smoke-test runs (the back-end lead + the research lead)

**Scope update (2026-12-01):** For submission, the scoped acceptance plan in
`docs/MVP_CAPTURE_REPAIR.md` on PR18 supersedes this historical test matrix
where they differ. The health gate below is updated for current capture semantics;
this wording change does not claim new test execution.

Several diagnostic captures first, then at least **two committed captures** (the first measured against baseline, the second against the updated state). A full pass takes up to ~30 minutes.

1. **Copy the store** before every run (`cp data/monitor.db data/monitor.pre_<tag>.db`). Diagnostic runs use a scratch store or the `capture_diagnostics` mechanism, never the submission store.
2. Run `python capture_run.py <tag> [--reports]` (or the app's capture button). **Use a new tag for each attempt.** Only the latest capture can be re-run (a refresh); an older tag is refused with exit 24 (D90).
3. **Health gate — current MVP update (2026-12-01):** Record menu coverage and every failed venue. The ≥90% menu-coverage target remains a diagnostic target, not the runtime completeness threshold. A documented menu gap (including ANVIL's recurring failure) makes the capture **Partial / exit 22**, even above 90%; this is an accepted coverage limitation, not by itself a failed pipeline test. Exit 0 means Complete with no incomplete stages; it is not required for an accepted Partial checkpoint. Confirm that the checkpoint was published and the snapshot was frozen, and record the manifest. Require measured Bluesky and Media Cloud values for every tracked token for the channel check. Review every error and incomplete stage separately: known menu-fetch errors may be recorded as accepted limitations, but unexplained errors, missing channel data, report failure, or snapshot failure must not be passed merely because exit 22 is allowed. Keep actual statuses and error rows visible; do not relabel Partial as Complete.
4. **Integrity checks** (SQL; to be scripted into `scripts/validate_artifacts.py`):
   - no row with `menu_incidence > menu_total`
   - exactly one evidence row per (tag, metro, entity) — now enforced by the unique index (T1)
   - no duplicate flag per (tag, entity, flag) — flags are cleared before each recompute (T1)
   - every flag has evidence rows for that tag
   - failed channels are `NULL`, never 0
5. Snapshot; record the manifest SHA.
6. **Screenshots** of the FastAPI app (`python api_server.py` → http://127.0.0.1:7861), named `<tag>_<screen>_<width>.png`: landing, Explorer, Review Queue, Operations (incl. audit log) — at 1440 px for the deck, plus 390 px for the phone check.
7. Log the run in the README test-results table: tag, date, fetch ratio, channel status, flag counts, exit code, manifest SHA.
8. **Watch items** to note in every first-capture run (the back-end lead, 2026-11-25 — hold, don't change unless the back-end lead says otherwise):
   - **Queue cap × graduation burst** (D77): `graduate held until review drains` warnings, queue occupancy at capture time, burst size. The review queue is capped at 25 and captures need an empty queue (D80), so review throughput is the real limit.
   - **Rolling windows** (D89): an `emerging:media` flag whose `emergence_month` is months old while current attention is flat; Bluesky vol7 comparisons when captures are not ~7 days apart.

---

## 6. Grader's-path audit (from the Lessons doc; run by Nov 30)

**Scope note:** the back-end lead's AUDIT-3 "grader-path boot" (path a) was deferred to this section (`docs/FASTAPI_PENDING_CHANGES.md` P-4), so this audit is the only run of it. Read-only first; findings go to the team before anything is fixed.

**Early runs of check 1** (clean copy, Python 3.11, `requirements.txt` only, no keys):
- 2026-11-26 on `3491f43`: failed — Gradio import, no `novel_elevation` table (`/api/queue` 500), no shipped store ([PR #5 review](https://PR #5#pullrequestreview-6069844021)).
- 2026-11-27 on `c67e092`: **boots** — every GET endpoint 200 (`/api/report` 422 without its param), queue loads, store ships. **Capture refused, exit 5** (T14) ([PR #5 comment](https://PR #5#issuecomment-7226789978)).
- 2026-11-27 on `3ff2856`: `aliases.json` ships; `capture_guard` passes for a new tag on the shipped store (74 venues, 25 tracked drinks, 0 captures). Guard called directly; no full capture run yet. PR #5 approved ([review](https://PR #5#pullrequestreview-6092970188)).

| # | Check | Pass when |
|---|---|---|
| 1 | Fresh clone of the submission commit, new environment, **README only** | `python api_server.py` starts on the shipped store (D83) with no undocumented step; a capture gets past the guard (T14); optional `python -m monitor.seed --seed` rebuild documented and working |
| 2 | Brand-new private browser window, server already running | data shows without action; every screen has a working refresh; empty/gated states render honestly (UI contract Rule 1); checkpoint selector loads the selected state |
| 3 | Widths 1440 / 1280 / 1024 / 768 / 390 | no overlapping text, no sideways scroll, toasts don't cover content |
| 4 | Chrome, Safari, Firefox | every screen and control works |
| 5 | Waits | capture (~30 min) shows stage progress; LLM reports (now lazy) show a loading state; nothing looks frozen |
| 6 | Two sessions at once | capture lock and review actions behave sensibly across sessions (D79) |
| 7 | Files as they render | every Markdown fence balanced; Mermaid flowchart and README render on GitHub; every link resolves (including to removed corpus-build files, D87) |
| 8 | Numbers and features | every count in README / docs / deck matches its source file (T8); every feature the docs or deck describe exists in the submission code, or is marked "not done" (T9: D78 is now built — check it's tested) |
| 9 | Secrets | no key values in the tree, any branch's history, the deck, or images (T7); the shipped store holds only the accepted third-party map keys in captured pages (per the back-end lead's B3 note) |
| 10 | Team | every teammate has given at least one **formal** GitHub review; instructor is a collaborator; issues closed or explained |

---

## 7. Decisions (the back-end lead's rulings, 2026-11-22 → 11-25)

| # | Question | Ruling | Status |
|---|---|---|---|
| 1 | Missing vs zero (T2, NEG-E21) | Failed pull = missing, 0 only for a measured zero (D85) | **Implemented** `a75677c`; exit signalling in PR #6 |
| 2 | Corroboration strength (T5, NEG-E10) | Folded into the D86 lag window | **Implemented** `cd6e840` |
| 3 | Overlapping aliases (NEG-S1) | **Test first**, then decide | **Implemented** `1c38431` (menu-region scan, S1 written first); overlapping-alias cases S2–S6 still to write |
| 4 | Failed venue in denominator (T4, NEG-F3) | Fetched-OK venues only | **Implemented** `4aa607d` |
| 5 | Skipped capture (NEG-E19) | Proposal: compare the previous two good captures | **Open** — pinned to the diagnostic phase (D89) |
| 6 | Stacked flags / opposite moves in the UI (NEG-E5, E7, E9) | — | the UI lead + the research lead; D86 adds the lag trigger to the flag row (`fca036c`) |
| 7 | Bluesky axes (NEG-E13) | Keep "either axis fires"; update D46 wording | Ruled; wording update not verified |
| 8 | Holiday / seasonal (NEG-E4) | Discuss at the meeting | **Open** |
| 9 | Arrival-lag diffusion metric (D86, proposed by the back-end lead) | Lag in capture units between first *sustained* appearances (persistence floor kept); fires when 1 ≤ lag ≤ 8; lag 0 = nationwide debut, not diffusion; latest capture renders "pending confirm" | **Closed** — implemented `cd6e840` (confirmed in the QA lead's review, 2026-11-25); Part A asserts it |
| 10 | Venue-list reproducibility (D87, the back-end lead) | The 74-venue list is a frozen data artifact; tests rely on it and never assert that code rebuilds it | **Resolved** — construction code removed from the repo (`7035737`) |
| 11 | T1/T2/T6/T7 approach (the back-end lead, 2026-11-25) | T1 yes, as long as distinct same-day tags stay distinct; T2 yes (a UI banner can read the error events); T6 yes, including the 4 media-gate sites; T7 yes | **Implemented** — PR #6 + `cc29fea` (NEG-E16b covers the same-day condition) |
| 12 | Re-run policy (D90, the back-end lead, 2026-11-26) | Re-running the latest capture is a refresh (allowed); re-running an older tag is refused by the runner guard, exit 24 | **Implemented** `c67e092`; edge cases T15 fixed `7159217` |

---

## 8. Order and timeline

| When | What | Who |
|---|---|---|
| Done Nov 25–27 | T1/T2/T6/T7 (PR #6) · T3/T8/T9/T10–T15/T18/T19 (`astra_pass`) · D90 guard · Part E 8/8 · NEG-R7 9/9 · PR #5 approved | the testing lead, the back-end lead · the research lead reviewed #6 |
| Now | Review and merge PR #6 into `astra_pass` · review this plan (PR #4) | the QA lead reviews · the testing lead merges |
| Then | **Fresh test suite** on a clean clone of `astra_pass` (NEG, synth, menu-path, boot, dry capture), before any real capture — agreed in the team chat 2026-11-27 | the testing lead |
| Then | Part C failure injection on a scratch store; UI checks against the contract | the testing lead, with the UI lead |
| Captures (11/29 was a placeholder — sooner if ready) | Full capture pass(es) with the §5 protocol; screenshots; watch items | the back-end lead + the research lead |
| After captures | Grader's-path audit (§6); approve and merge PR #5 into `main`; repo clean-up; zip test | the testing lead · the QA lead merges |
| Nov 30 / Dec 1 meetings | Triage audit findings; fill deck slide 9 numbers from the capture | Team |
| Dec 4 | Presentation | Team |

**Merge-path note:** fixes target `astra_pass`, which reaches `main` through PR #5. PR #6 targets `astra_pass`. PR #2 and PR #3 are already contained in it and can be closed. This plan (PR #4) targets `main` directly.

---

## Appendix — reproduction

A small script imports the real `monitor` package into a temporary SQLite file — no network, no change to any real store. It creates 4 NYC venues and one tracked entity, puts the entity on 2 menus, writes evidence with empty channel results (what a failed pull returns), runs the flag engine, then repeats the same capture; finally it scans an address-only page.

**2026-11-23 — `main` @ `28711cc` and PR #2 @ `b686b0f` (identical):**

```
evidence rows after same-day re-run: [('yuzu','NYC',2,4,0,0), ('yuzu','NYC',4,4,0,0)]
flag rows after re-run: [saturating, emerging, saturating, emerging]
unique index on evidence in a fresh store: none
manhattan sighted from street address: 1
```

**2026-11-25 — `astra_pass` @ `3491f43`:**

```
evidence rows after re-run: [('yuzu','NYC',2,4,None,None), ('yuzu','NYC',2,4,None,None)]
flag rows after re-run: [saturating, emerging, saturating, emerging]
unique index on evidence in a fresh store: none
failed pull stored as: (None, None)
manhattan sighted from street address: 1
```

Reading: incidence no longer inflates (2/4 both times) and failed channels are now `NULL` — T1 partly and T2 storage fixed. The duplicate evidence row, the duplicate flags and the missing index remain (T1), and the address still triggers a cocktail sighting (T3). The probe becomes the NEG-E16 / NEG-S regression tests in Parts A/B/E. (2/4 = 50% is a legitimate Saturating at the threshold in this toy setup.)

**2026-11-27 — `astra_pass` @ `c67e092` and @ `3ff2856`, each alone and merged with PR #6 @ `822e9ca` (all identical):**

```
evidence rows after re-run: [('yuzu','NYC',2,4,None,None)]
flag rows after re-run: [saturating, emerging]
unique index on evidence in a fresh store: ['idx_evidence_capture']
failed pull stored as: (None, None)
manhattan sighted from street address: 0
```

Reading: T1 and T3 are fixed — one evidence row, one copy of each flag, the unique index exists, and the address no longer counts as a drink. The exit-code side of T2 isn't visible in this probe; NEG-F5 covers it on PR #6.
