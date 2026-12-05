# Diagnostic capture diag-1201-a (the QA lead, 2026-12-01)

A test capture launched from the app's Capture button on Windows, run on a scratch copy of the repo (never the shipped store). This is a diagnostic run, not an official checkpoint capture. Its purpose was to confirm that a capture runs end to end through the UI on the current PR #18 code, including the back-end lead's Windows fix.

- **Code** `fix/mvp-capture-integrity` (PR #18) at `ae0ba58` ("Make capture locking and process polling safe on Windows"), no local changes
- **Environment** Windows, Python 3.14, app started with `python api_server.py`, capture started from the UI Capture button (the UI passes `--reports`)
- **Capture tag** `2026-12-01T18-48-41-467259Z` (auto-assigned by the UI)
- **Keys** personal Bluesky account (`the QA lead's Bluesky account`) and a personal Media Cloud token, not the project accounts. The real capture should switch back to the project accounts.
- **Repo state** untouched. The repo's `data/monitor.db` was not written or committed.
- **Screenshots** of the Operations Status and Audit Log screens are in this folder (`diag-1201-a-status.png`, `diag-1201-a-audit-log-top.png`, `diag-1201-a-audit-log-bottom.png`).

## Run summary

| | diag-1201-a |
|---|---|
| UI outcome | Amber **Partial** ("results saved; incomplete menu coverage"), checkpoint frozen |
| Exit | 22 (INCOMPLETE) · published = yes · snapshot saved = yes |
| Duration | 24.5 min |
| Stages | ingest 985.3 s · novel-context 441.4 s · flags 0.2 s · media-gate 0.0 s · bluesky-gate 0.1 s · reports 39.8 s · snapshot 0.3 s |
| Menus | **72/74** readable. Both failures are in Houston (see below) |
| Panel coverage | Chicago 10/10 · Denver 12/12 · Houston 11/13 · LA 14/14 · NYC 12/12 · Seattle 13/13 |
| Bluesky / Media Cloud | 25/25 · 25/25 tokens, 0 errors, 0 refusals, 0 missing values across 150 evidence rows |
| Events for the tag | 2 error · 2 warn · 44 info |
| Flags | 5 (see below) |
| LLM report | 1 batch report, status ok, 4,580 chars |
| Integrity | 0 duplicate `(week, metro, entity)` rows · 0 rows with incidence above total · snapshot manifest `ec60f49` |

### Failed menus

| Venue | Metro | URL | Error |
|---|---|---|---|
| ANVIL | Houston | anvilhouston.com/bar-food | HTTP 404 Not Found |
| 1886 Humble Backyard | Houston | 1886humble.com/menu | HTTP 403 Forbidden |

Both failures are on the venue side. ANVIL also failed in diag-1129-c, d and e, so its menu page appears to be gone for good. 1886 Humble Backyard also failed in diag-1129-c.

## Main finding for the team

> **Disposition update — 2026-12-01:** The findings and health-gate table below
> preserve the original run record and the testing plan used at that time.
> Current MVP acceptance allows a published, frozen Partial capture (exit 22)
> with documented menu gaps; ANVIL's recurring failure does not require a venue
> substitution, exemption, or completeness-rule change. Inspect all other errors
> separately. The highball discrepancy remains a report-accuracy limitation;
> further diagnosis was explicitly deferred. These decisions supersede follow-ups
> 1–2 below. No additional capture or verification is claimed by this note.


**On PR #18, any failed menu makes the whole capture Partial (exit 22).** the testing lead's diag-1129-d and e had the same kind of gap (72/74, ANVIL included) and ended as exit 0 Complete on `astra_pass`. The rule changed in PR #18 (`capture_run.py` adds "menu coverage" to the incomplete list whenever `menu_gaps` is non-empty).

Because ANVIL's page returns 404 every time, **every real capture on PR #18 will end as Partial** unless the team does one of the following before the real capture.

1. Swap ANVIL (and possibly 1886 Humble Backyard) for a same-stratum reserve venue
2. Accept a known-gap list so those venues don't count against completeness
3. Change the rule so Partial only triggers below a coverage threshold (the testing plan's health gate already uses 90%)

## Health gate (TESTING_PLAN §5 step 3)

| Check | Result |
|---|---|
| Menu fetch at least 90% of 74 | ✅ 72/74 (97%) |
| Bluesky and Media Cloud value for every tracked token | ✅ 25/25 each, no NULLs |
| Zero `error` rows for the tag | ❌ 2 (the two failed menus) |
| Exit code 0 | ❌ 22 (Partial, from the rule above) |

The pipeline and UI work. The two failed checks both come from the two Houston venues.

## Windows and UI behavior

- The Capture button launched the run and the status banner moved through each stage to "Capture finished".
- Status polling ran for the whole 24.5 minutes without ending the capture, so `ae0ba58` fixes the Windows process check (before it, `os.kill(pid, 0)` would have terminated the run).
- The operations lock (`msvcrt` on Windows) worked. Before `ae0ba58`, the Capture button crashed immediately because the `fcntl` module doesn't exist on Windows.
- The Operations Status cards and the Audit Log matched the database for this tag.

## Flags

| Drink | Flag | Basis |
|---|---|---|
| tequila | `saturating` | Denver only, 6/12 = 50% |
| vodka | `saturating` | Denver only, 6/12 = 50% |
| highball | `emerging:bsky` | vol30 411 vs 272 (1.51x), 4 baseline venues |
| maple bourbon | `emerging:bsky` | vol7 30 vs 7 (4.29x) and vol30 65 vs 31 (2.1x), 4 baseline venues |
| whiskey smash | `emerging:bsky` | vol30 5 vs 2 (2.5x), 0 baseline venues |

All 25 tracked drinks also logged a `diffusing_gate` "simultaneous multi-metro debut (lag 0)" info event. That is expected on the first capture after baseline. Ginger beer, manhattan and espresso martini had Bluesky delta hits but were held back as menu-saturated (venues at least 5).

## Review queue

- 974 radar floats were ranked out below the cap of 25 and not admitted (warn event).
- The queue now holds **25 distinct terms (49 rows)**, shown in the app as "queue 49/25". The queue must be reviewed or reset before another capture on this store (D80).

## Report check

The batch report (`cyankiwi/Qwen3.6-35B-A3B-AWQ-4bit`, temperature 0.6, max_tokens 8000, prompt `a21a83e75253`) was compared against the stored evidence for this tag.

| Check | Result |
|---|---|
| Per-metro menu fractions | ✅ All match the evidence rows |
| Flag scope | ✅ Tequila and vodka are described as Denver-only, not nationwide (diag-1129-d/e problem fixed) |
| Channels are national | ✅ The report says platform counts span the whole network |
| Calendar wording ("next week") | ✅ None |
| Bluesky counts | ✅ 85, 30, 822, 1,510 and 3 match the evidence rows |
| Media Cloud counts | ⚠️ Highball says "twenty-seven matching stories", but the stored evidence has 7. The others (1, 46, 52, 0) match. Not traced further |
| Wording | ⚠️ Maple bourbon's 30-day window is written "shifted from 31 versus 65", which is hard to read. The numbers are right |

The full report text is in the `reports` table of the scratch store and in the app's Trend Report view for this tag.

## Follow-ups

1. Decide how to handle ANVIL and 1886 Humble Backyard before the real capture (see the main finding).
2. Trace the highball Media Cloud number (27 in the report vs 7 in the evidence).
3. Use the project Bluesky and Media Cloud accounts for the real capture.
4. Clear or reset the review queue before the next capture on any store.
