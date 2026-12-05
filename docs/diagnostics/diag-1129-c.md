# Diagnostics record — diag-1129-c (capture 3, completed rerun)

Date: 2026-11-29 (MST). Status: diagnostic phase run — NOT an official checkpoint capture.
Code: `fix/capture-closed-db` (PR #7 closed-DB fix) with `astra_pass` @ `760383e` merged locally,
not pushed — `d8bdf2e` fixes live: distinct-token queue cap (E17), short-word article allowlist
(R-E), Bluesky floor 5 (E18), report max_tokens 8000 (R7j). The first attempt at this tag was
stopped partway (ingest only); this record covers the completed rerun of the same tag (refresh
semantics; bodies/evidence/reports are upsert-idempotent, verified).

## 1. Run health

- Command: `.venv/bin/python capture_run.py diag-1129-c --reports` (rerun)
- Exit code: **0** · runtime 24.3 min (events 20:45:33 → 21:09:51 UTC = 13:45–14:09 MST)
- Stages: ingest 968.1 s (16.1 min) · novel-context 421.2 s (7.0 min) · flags 0.0 s · media-gate 0.0 s ·
  bluesky-gate 0.0 s · reports 23.4 s · snapshot 0.2 s
- Menus: **71 / 74** — failed (both attempts, same 3): ANVIL (`HTTP Error 404`), Sunken Harbor Club
  (`Errno 54 connection reset`), 1886 Humble Backyard (`HTTP Error 403`)
- Channels: Bluesky **25/25** drinks pulled · Media Cloud **25/25** pulled · no DEAD/PARTIAL
- Error events: **6, of which 3 are from the interrupted first attempt** (event ids 347–349,
  20:09–20:10 UTC) and 3 from the rerun (ids 417–419, 20:46–20:47 UTC) — same three venues
- Integrity: evidence 121 rows, 0 with `menu_incidence > menu_total`, 0 duplicate `(week, metro, entity)`;
  snapshot row present + `data/snapshots/store_diag-1129-c.db` (store sha `93fc44e5c505`)

## 2. Report (single row, verbatim from the reports table)

- `entity=__batch__` · `status=ok` · `model=cyankiwi/Qwen3.6-35B-A3B-AWQ-4bit` · `temperature=0.4` ·
  `max_tokens=8000` · generated 2026-11-29T21:09:51 UTC

> **maple bourbon**
> Flag: emerging:bsky. This places the drink in the early building phase. Its emerging:bsky flag fired — social volume rose more than 1.5x against the prior tracking bucket from a non-zero base while still sitting on fewer than five menus at baseline — and now tracks across Denver, LA, and Seattle. Conversation leads the signal, while menu placement remains thin at 1 of 12 tracked venues in Denver, 1 of 14 in LA, and 1 of 13 in Seattle. Watch next week to see if that online attention converts to actual menu additions or stays purely conversational.
>
> **tequila**
> Flag: saturating. This marks tequila as established, meaning it has reached wide distribution across our tracked venues and expansion is slowing. The signal holds steady across Chicago, Denver, Houston, LA, NYC, and Seattle, with menu presence ranging from 3 to 6 of the venues we track in each market. Social and media coverage are flat. Next week, monitor whether any new bottlings or regional styles are quietly shifting share within these mature markets, or if demand simply confirms stable rotation.
>
> **vodka**
> Flag: saturating. Vodka is also established, showing broad placement and flat momentum across the same six metros. Menu penetration runs from 3 to 5 of the tracked venues per city, with social and media tones holding steady. Next week, watch for any recipe swaps or seasonal pushes that might temporarily shift bar focus away from standard formulations.
>
> **Week-level takeaway**
> Social chatter drove the only new movement this capture, with maple bourbon testing early traction while tequila and vodka hold steady at peak distribution. Builders should track menu conversion rates closely, while established categories require monitoring for subtle style shifts rather than broad expansion.

### Report claims vs. flags/evidence

| claim | verdict |
|---|---|
| maple bourbon: >1.5× vs prior bucket from a non-zero base | supported — flag detail vol30: 64 vs 27 (2.37×) |
| maple bourbon: fewer than five menus at baseline | supported — `baseline_venues: 4` |
| maple bourbon: 1/12 Denver, 1/14 LA, 1/13 Seattle | supported — evidence rows exactly (Denver 1/12, LA 1/14, Seattle 1/13) |
| tequila: menu presence 3–6 venues per market across all six metros | supported — 3/10, 6/12, 4/11, 3/14, 3/11, 4/13 |
| vodka: menu penetration 3–5 venues per city | **not supported for Denver** — evidence Denver 6/12 (range is 3–6) |
| tequila/vodka social + media flat | qualitative; media counts identical to run b (41/55), nothing contradicts |

### Previous-capture reference

No — the report does not reference diag-1129-b by name or value; "prior tracking bucket" is generic
wording and the only numbers used are from this capture's evidence/flags.

## 3. Flags vs diag-1129-a / diag-1129-b

| entity | a | b | c |
|---|---|---|---|
| tequila | saturating (Denver 0.50) | saturating (Denver 0.50) | saturating (Denver 0.50) |
| vodka | saturating (Denver 0.50) | saturating (Denver 0.50) | saturating (Denver 0.50) |
| maple bourbon | emerging:bsky (vol7 36v7 5.14×; vol30 64v27 2.37×) | emerging:bsky (vol30 only) | emerging:bsky (vol30 only, 64v27 2.37×) |
| whiskey smash | emerging:bsky (vol30 4v2 2.0×) | emerging:bsky (vol30 4v2 2.0×) | **absent** |

- **Appears/disappears:** whiskey smash disappears in c — the Bluesky floor-5 fix (E18) holds, as
  designed. Nothing new appeared. emerging:media still cannot fire (12-month bound, D89).
- **Saturating metro share moves >5 points (evidence-level, flag-level stable):** only Denver is
  flagged saturating (0.50 in all three runs). Evidence-level: tequila LA 0.21 → 0.15 (b) → 0.21 (c),
  a 6-point dip/recovery; vodka LA 0.36 → 0.31 (b) → 0.36 (c), 5 points. Both track the LA venue-fetch
  variance (menu denominators 14 / 13 / 14 across runs), not menu drift.
- **maple bourbon 7-day posts:** c's flag carries **no vol7 axis** (the 7-day window did not cross
  the gate in b or c; only vol30: 64 vs 27). The last 7-day firing was run a: **36 current vs 7 prior
  (5.14×)**.

## 4. Review queue

- **26 rows = 25 distinct tokens** — the cap is 25 *distinct* (E17, working as designed); the run's
  "26 new candidate(s)" message counts rows. One case/fold duplicate: `italy glass` appears twice
  (NYC n=1, Chicago n=3).
- **Spread (vs 1 venue / 1 metro in a and b):** 3 venue groups, **2 metros** (NYC + Chicago) — first
  queue with non-NYC content. Tombstones + E17 improved spread but did not stop the William Vale
  group's distinct food terms from filling the cap.
- **Queue-full refusals (rerun): 31** (64 total including the interrupted attempt's 33). Real drinks
  lost **again** in the rerun: `mini martini`, `Frozen Fruity Margarita`, `House Margarita`, `Asahi`,
  `Smoked Maple Old Fashioned` — the same five as runs b/c-interrupted. E17 changed the accounting
  (distinct tokens), not the flood; later-scanned venues still starve. Flag for the back-end lead.

### Keep/dismiss proposal (NOT applied; awaiting human review)

| action | terms |
|---|---|
| keep → vocabulary.cocktail_formats | `long island` (Long Island Iced Tea family) |
| dismiss → menu_descriptor_noise (24) | alsace, ask for current flavors, australia glass, austria glass, chigny-les-roses, chipotle ranch, cream and cocoa powder, day ask the barista, dizy, each, epernay, greece, italy glass, lemon wedge, lime juice, oregon glass, pickled shallots, reims, rilly-la-montagne, salsa trio, secret schmear, served with marinara sauce, sweet cream, washington glass |
