# NEGATIVE_TESTS.md: Edge-Case (Negative) Test Plan, DRAFT v3

> **Artifact status — 2026-12-03:** Historical design, audit or test-plan record scoped to its original date. Proposals, branch references and findings below are not current requirements or proof of unresolved defects. Use updated_spec11.12.md §§12–14 for accepted scope and CLOSEOUT_CHECKS_2026-12-01.md for recorded checks; unexecuted scenarios are not passes.

**Draft by:** the research lead · 2026-11-19 · for review by the back-end lead and the testing lead
**Checked against:** `scripts/synth/results/matrix_2026-11-18.json` (36 scenarios, 36/36 PASS), `scripts/synth/README.md`, `docs/DECISIONS.md` (through D56)

## Purpose

The synthetic suite (D53) proves the engine **fires when it should**. These cases check what happens when inputs are **noisy, stacked, contradictory, or broken**, and how failures show up in the UI and the LLM report. the back-end lead's framing: "how do the gates handle really noisy inputs; what happens if multiple or contradictory trigger patterns flow into the engine for the same token inside the time window."

## How to use

- **Expected results are written before running** (same pre-registration rule as D53 / `schemas.py`).
- Two labels:
  - **Set by:** a doc already decides the right answer. Write the test now.
  - **DECISION:** the team picks the expected result first.
- Cases are split by **where they'd run**, because some go beyond what `scripts/synth/` drives (`FlagEngine.run`, the media and Bluesky gates, store semantics):
  - **Part A:** engine cases. They fit `scripts/synth/` as a new `NEG-E` family, in the same shape as the matrix (`expected`, `news_regime_expected`).
  - **Part B:** menu-text matching cases. They need menu-text fixtures through the scanner.
  - **Part C:** ingest failures and error display. They need faked fetch/API failures; overlaps the testing lead's `TESTING_PLAN.md`.
  - **Part D:** LLM report checks.

---

## Already covered by the existing suite (dropped from this plan)

| Idea | Covered by |
|---|---|
| Saturating at exactly 50% vs under | M10, M11 |
| Homonym-inflated / seasonal / mean-reverting news volume stays quiet | G2, G3, G4 |
| Media-only spike stays a candidate, not a trend | C1 |
| Saturated entity + spike never flagged | M4, M4b, C5, G7, B6 |
| Bluesky 1.49× boundary, zero-prior guard, cold start | B2, B3, B7 |

---

## Open watch (the back-end lead, 2026-11-25) — for the testing lead's diagnostic work + the research lead's capture work

**Queue-cap × graduation-burst collision (D77 open watch item).** The review
queue is hard-capped at 25 (D71/D72), parallel to the watched set. D77
made vocabulary graduation the only path for known terms, and graduation
can produce **burst arrivals** (many members passing the N=3 / 2-consec
gate in one capture) that compete with radar floats for the same cap.
Pre-registered behavior is a warn-hold ("graduate held until review
drains") — correct, but potentially operationally tight. Since D80
(capture refuses unless the queue is EMPTY), the binding constraint is
**review throughput**, and the cap value is secondary — lifting it
changes *who waits*, not *whether captures run*.

**We are watching for a resolution from first-real-capture evidence.**
the back-end lead asked that the testing lead's diagnostic work and the research lead's capture work note
this specifically:
- **Diagnostic trigger:** a real capture where graduation bursts collide
  with the 25-cap (warn-hold events observed, capture blocked on a full
  queue). Evidence to bring back: count of `graduate held until review
  drains` warns per capture, queue occupancy at capture time, burst size.
- **Expected behavior (no action needed):** captures run on an empty
  queue (D80), so holds are temporary and review drains them.
- **If the collision is demonstrated:** the cap lift (e.g. watched-set +
  one graduation-burst headroom) is pre-reviewed and ready to implement
  (D77 note, DECISIONS). Until then: **watch, do not change.**
- This is a **trigger-only watch** — no code change is expected until
  evidence appears.

---

## Part A: Engine cases (new `NEG-E` family for `scripts/synth/`)

| ID | Name | Synthetic setup | expected | news_regime_expected | Basis |
|---|---|---|---|---|---|
| NEG-E1 | flip-flop presence | 1 venue week1 → 0 week2 → 1 week3 | `[]` | false | Set by D45 (prior = 1 → floor 3). Related to M3 |
| NEG-E2 | Bluesky spike, zero menu | vol7 10× prior, B open, no menu sightings | `["emerging:bsky"]` only, never `adopting` | false | Set by D46 scope note, D37. Bluesky twin of C1 |
| NEG-E3 | capped hitsTotal, flat windows | hitsTotal = 10,000 at baseline and week1; vol7/vol30 flat | `[]` | false | Set by D42 (gate must use windowed volume, never the capped total) |
| NEG-E4 | holiday drink | 0 → 4 venues in one December week; Bluesky vol30 2× prior; media flat YoY; B open | **Current rules likely:** `["emerging","adopting"]` | false | **DECISION:** spec §3.6 says YoY is mandatory for seasonal confounds, but the menu and Bluesky gates compare to recent weeks (D43 confirmed Bluesky is seasonal). Week 2 lands before the Dec 4 demo |
| NEG-E5 | all three Emerging gates + Adopting, same week | menu de-novo spike + media two-anchor hit + Bluesky vol7 hit, B open | One row, or `["emerging","emerging:media","emerging:bsky","adopting"]`? | false | **DECISION:** C6 shows three-channel corroboration → `["adopting"]` alone, but none of C1–C6 trips all three gates at once. Row shape + UI precedence |
| NEG-E6 | parallel two-metro debut | first sightings in 2 metros the same week + channel | `["diffusing"]`, evidence `lag = 0 weeks` | false | Set by D44. Check the evidence/UI doesn't imply the trend "moved" (M8/C4 test firing, not the lag field) |
| NEG-E7 | saturated metro + new metro | ≥50% of Seattle venues; newly on Houston menus + channel | `["saturating","diffusing"]` | true (Emerging/Adopting gated) | Set by D56 (Diffusing intentionally not B-subject). **DECISION:** how the UI shows both |
| NEG-E8 | dominant media spike | media ≥ 2× its gate, zero menu, B open | `["emerging:media"]` as a candidate, no `#dominant` standalone flag | false | **DECISION/confirm:** D30.3 allowed a dominance override; D37/D39 and the README ("media-only candidate stays candidate") say no. Is `#dominant` retired in code? |
| NEG-E9 | opposite moves, two metros | LA 1 → 3 venues; Denver 2 → 0, same week | Per-metro incidence correct; overall flag? | false | **DECISION** |
| NEG-E10 | menu up, attention falling | menu rising; Bluesky and news present but below prior | `["adopting"]` or `[]`? | false | **DECISION:** D30 says Adopting = channels "above floor (presence, not gate)". Does falling-but-present count? |
| NEG-E11 | attention up, menu gone | media two-anchor hit; incidence 1 → 0 | `["emerging:media"]`; opportunity-gap candidate | false | **DECISION:** opportunity gap's "low incidence" has no number yet |
| NEG-E12 | B crossed after baseline | 4 baseline venues → 6 in week1, spike | B stays open (frozen baseline count) | false | Set by D40/D51 (`baseline_venues()`). Confirm |
| NEG-E13 | Bluesky axes disagree | vol7 3× prior; vol30 below prior | `["emerging:bsky"]` or `[]`? | false | **DECISION:** D46 says "hit rule (both axes)". Must both hit, or either? (B4 covers vol30 hit with vol7 flat) |
| NEG-E14 | exact B cutoff | identical spike for entities at 5 and at 4 baseline venues | 5 → `[]` (news_regime); 4 → `["emerging"]` | 5: true / 4: false | Set by D40, D55. Skip if M4/G7/G8 already use exactly 5 and 4 |
| NEG-E15 | unpromoted radar token | novel token on 6 venues / 3 metros + loud context; not promoted | `[]` | false | Set by D25–D27 (promotion gate is the only path to detection) |
| NEG-E16 | same week ingested twice | run week1 twice on the same store | Evidence and flags identical to a single run | n/a | the testing lead's TESTING_PLAN bug; UNIQUE upserts (D42) |
| NEG-E17 | swapped / removed venue sighting | sighting injected from `status='swapped'` or `'removed'` | Counts in no incidence or denominator | n/a | Set by D51 (regression) |
| NEG-E18 | baseline protection | weekly channel pull with a week tag | `baseline` channel rows unchanged | n/a | Set by D42 (regression) |
| NEG-E19 | skipped week | week1 → week3 (14 days), Bluesky vol7 rising | Not compared as adjacent 7-day buckets | false | **DECISION:** skip the delta, or flag the gap? D44/D46 assume contiguous Wednesday weeks |
| NEG-E20 | empty metro | 0 fetched venues in Seattle this week | No divide-by-zero / NaN; metro marked no-data | n/a | Set by D20 |
| NEG-E21 | missing channel value | media count missing (failed pull) for an entity-week | Gate not evaluated; value stored as missing, not 0 | false | **DECISION/confirm:** spec says no stale carry-forward, but missing vs 0 isn't written down |

## Part B: Menu-text matching (scanner fixtures)

| ID | Setup (menu text) | Expected | Basis |
|---|---|---|---|
| NEG-S1 | "Espresso Martini" at a venue with no plain martini | Espresso martini +1; `martini` unchanged | **DECISION:** longest match wins, or both? (Same for spritz vs aperol spritz, tonic vs gin & tonic) |
| NEG-S2 | "yuzu tart" / "yuzu kosho" in a food section | No `yuzu` drink sighting | **DECISION:** food out of scope (spec §1), but matching is word-based |
| NEG-S3 | "ESPRESSO MARTINI ★", "Espresso-Martini", "espresso martini (seasonal)" | All → `espresso martini` | Set by spec §10; any miss is an alias gap |
| NEG-S4 | "Hugo Spritz", with alias table `spritz` → `aperol spritz` only | Not aperol spritz; appears as a radar candidate | Set by D24, D25 |
| NEG-S5 | multi-page venue; item only on page 5 | Counted | Set by D52 (regression) |
| NEG-S6 | page-builder shell / <1 KB stub / JS app shell | Content-empty event; no mass incidence drop | Set by D49, D54 |

## Part C: Ingest failures and error display (with the testing lead's plan and the UI lead's error log)

| ID | Setup | Expected | Basis |
|---|---|---|---|
| NEG-F1 | Media Cloud 429 / 403-with-quota-text, retries exhausted | Typed error row; news = missing (see E21); UI shows "News unavailable," not a quiet week | Set by D20, Part 1.5 |
| NEG-F2 | Bluesky PDS auth fails for all tokens | One error event + per-token missing; no `emerging:bsky`; UI banner | Set by D20 |
| NEG-F3 | 1 of 18 NYC venues times out | Coverage-gap event; that venue's items don't "disappear" | **DECISION:** NYC denominator 17 or 18 this week? (matters at the 50% line) |
| NEG-F4 | all Seattle venues fail | Error rows + E20 behavior; UI shows Seattle as no-data | Set by D20 |

## Part D: LLM report layer (the GenAI piece)

| ID | Setup | Expected | Basis |
|---|---|---|---|
| NEG-R1 | Week with zero flags | Report names no trends. Check: every entity named ⊆ that week's evidence | Spec §3.5 |
| NEG-R2 | News channel failed (F1) | Says news data is missing, not "no coverage" | Set by D20 |
| NEG-R3 | Unlisted variants present (hugo, cynar spritz) | No invented "spritz family" rollup | Set by D24 |
| NEG-R4 | Attention-only `emerging:media` candidate | Labeled unconfirmed / attention-only | Set by D37/D39 |
| NEG-R5 | Novel entity first sighted week1 | "First sighted in our sample," not "brand-new drink" | Set by spec §6 honesty framing |

---

## Decisions: what the code does today (read 2026-11-19 at commit faf4938) + recommendation

Sources: `monitor/flags.py`, `monitor/textmatch.py`, `monitor/ingest.py` (`write_evidence`, channel pulls), `monitor/store.py`, `app.py` (`opportunity_gap`), `monitor/report.py`, `corpus_seed/clean/entity_baseline_states.csv`. These are code-reading findings; the NEG tests are what confirm them.

| # | Decision | What the code does now | Recommendation |
|---|---|---|---|
| 1 | **S1** overlapping aliases | Each entity is matched independently with word boundaries (`textmatch.py`), so "espresso martini" also counts as **martini**, and "white sangria" also counts as **sangria** | Product-inside-product shouldn't double count (longest match wins for martini/espresso martini, sangria/white sangria). Ingredient-inside-product is fine (tequila in a margarita description). Martini and sangria are B-closed, so no false flags, but their incidence and Saturating are inflated |
| 2 | **S2** drink words in food | The whole menu text is scanned; no section awareness | Real risk for **maple bourbon** (B-open, 3 baseline venues): "maple bourbon glazed …" dishes count as sightings. Tighten its aliases or add a food-context exclusion; write NEG-S2 with a maple bourbon glaze |
| 3 | **E4** holiday drinks | Untracked holiday drinks (eggnog etc.) can't flag; they only reach the radar. Of the 24 tracked entities, the seasonal B-open one is **maple bourbon**. Because Adopting needs only one menu plus any channel count > 0 (see #6), a new maple bourbon menu in December would go straight to **Adopting** | Narrow risk. Either accept and footnote it in the demo, or require a gate hit (not just a count > 0) for corroboration |
| 4 | **E5 / E7** stacked flags | One row per flag type (`flags` table). Menu path is if/elif: **2+ metros → only Diffusing is checked**; 1 metro → Adopting if corroborated, else Emerging. Saturating, `emerging:media` and `emerging:bsky` add separate rows, so one entity can carry several rows in one week | Storage is fine. UI decision (the UI lead/the research lead): show the highest tier with the others as chips |
| 5 | **E8** `#dominant` path | No 2× dominance logic in code. A media gate hit on a B-open entity writes a standalone `emerging:media` row labeled "attention-led (no menu corroboration required)" | D30.3 is effectively retired. NEG-E8 expected = `["emerging:media"]`. The UI must label it "candidate," per D37/D39 |
| 6 | **E10** falling attention | `corroboration()` counts a channel if this week's `bluesky_count > 0` or `media_count > 0`. Falling-but-present counts; **one post is enough** | **Ask the back-end lead:** for most entities this makes Adopting ≈ "on a menu." Consider requiring a gate hit or count ≥ baseline |
| 7 | **E11** opportunity gap | `app.py`: Bluesky + news **added into one number** > 0, and total menu incidence ≤ 2 (raw count, all metros). Evidence rows only exist where an entity has ≥ 1 menu sighting, so **entities on zero menus never appear** | Conflicts with the spec three ways: not "rising," merges channels (spec: never one attention score), raw count not share. It also misses the spec's core case (attention, absent supply). Fix: rising = gate hit on either channel; low = ≤ 1 venue per metro, or a share; include zero-menu entities |
| 8 | **E9** opposite moves | Only metros with incidence > 0 are read, so a drop to 0 is invisible. Lifecycle is just the initial state (established/dormant) or "active"; no fading | Team/UI call. Simplest: show per-metro change (+2 LA, −2 Denver) on the item page; no new flag |
| 9 | **E13** Bluesky axes | Either axis (vol7 or vol30) hitting fires `emerging:bsky` | Keep "either"; update D46 wording. NEG-E13 expected = `["emerging:bsky"]` |
| 10 | **E19** skipped week | vol7 compares the **last two stored tags**, whatever they are, so a 14-day gap is treated as adjacent | Require the current week's row to exist and tags to be consecutive (see bug B3) |
| 11 | **E21** failed pull | `bluesky_counts.get(ent, 0)` / `media_counts.get(ent, 0)`, so a failed pull is **stored as 0** (an error event is logged) | the testing lead's bug #3 is still in code. Store NULL, show "unavailable," skip gates and corroboration for that channel |
| 12 | **F3** venue fetch fails | Denominator = all active venues, not successfully fetched ones. The failed venue's items look like they disappeared | Use fetched-OK venues for that week's denominator, or mark the metro-week partial |

## Possible bugs spotted while reading (for the back-end lead/the testing lead; confirm with NEG tests)

- **B1: re-running a week likely double-counts (the testing lead's bug #1, appears unfixed).** `evidence` has no UNIQUE constraint, so `INSERT OR REPLACE` just inserts again. `flags` uses a plain INSERT, and `write_evidence` counts **sighting rows since 00:00 today**, so a same-day re-run would roughly double menu incidence and duplicate evidence and flag rows. NEG-E16 tests this.
- **B2: "prior 8 weeks" is really "prior 8 evidence rows."** `prior_count` uses `LIMIT 8` on rows, and there is one row per entity-metro, so for an entity in 3 metros that's about 2.7 weeks. Duplicates from B1 would also inflate it.
- **B3: stale Bluesky fire.** If this week's Bluesky pull fails, the vol7 axis re-compares the previous two buckets and can re-fire last week's hit under this week's label.
- **B4: the report can't tell missing from zero.** `report.py` sends evidence with failed channels as 0, so the LLM will say "no news coverage." NEG-R2 tests this. Fixing #11 fixes this.
- Minor, post-submission: tags sort as text, so `week10` < `week2`.

## Still team calls (no file decides these)

- UI display of stacked flags and candidates (#4, #5): the UI lead + the research lead.
- How to show opposite metro moves (#8).
- Whether corroboration should need more than one post (#6), and whether to guard maple bourbon before the demo (#2, #3): the back-end lead.

## Housekeeping spotted while checking

- `scripts/synth/README.md` says **35 scenarios**; the matrix has **36** (M4b added in D55/D56).
- The README's "engine truths" item 1 still calls M4 an **OPEN DECISION** ("menu path applies no B check"). D55 fixed that, and the matrix shows M4 and M4b passing with `news_regime: true`. Graders read the README, so it's worth updating.
