# Diagnostics record — diag-1129-a (capture 1) and diag-1129-b (capture 2)

Date: 2026-11-29 (MST). Status: diagnostic phase runs; NOT official checkpoint captures.
Code: `astra_pass` @ 5568c23 + PR #7 closed-DB fix (`8095f4a`) merged **locally, not pushed**.
Branch rebased onto `astra_pass` @ `760383e` (2026-11-29) per PR #9 review — the run itself executed
at 5568c23 + 8095f4a; findings marked *fixed on base* were addressed by `d8bdf2e`.

---

## Run report — diag-1129-a

- Command: `.venv/bin/python capture_run.py diag-1129-a --reports`
- Exit code: **0** · runtime ~25 min (events 17:47:41 → 18:12:40 UTC = 10:47–11:12 MST)
- Stage timings: ingest 1027.6 s (17.1 min; Media Cloud leg ~13–14 min) · novel-context 450.5 s (7.5 min) · flags 0.0 s · media-gate 0.0 s · bluesky-gate 0.0 s · reports 20.9 s · snapshot 0.1 s

### Health check

| check | result |
|---|---|
| menus read | **71 / 74** — failures: ANVIL (`HTTP Error 404: Not Found`), Sunken Harbor Club (`Errno 54 Connection reset by peer`), 1886 Humble Backyard (`HTTP Error 403: Forbidden`) |
| bluesky | 25/25 tracked drinks pulled; no DEAD/PARTIAL |
| media cloud | 25/25 tracked drinks pulled; no DEAD/PARTIAL |
| evidence integrity | 121 rows; 0 rows with `menu_incidence > menu_total`; 0 duplicate `(week, metro, entity)` |
| flags integrity | 4 flags; 0 duplicate rows (Saturating = 1 row per metro) |
| snapshot | row present + `data/snapshots/store_diag-1129-a.db` (store sha `b6900719d168`); `manifest_sha` column empty in the store table (noted) |
| errors | 3 error events, all venue fetch failures above |

### Flags

| entity | flag | detail |
|---|---|---|
| tequila | **Saturating** | Denver, frac 0.5 (50% of metro corpus) |
| vodka | **Saturating** | Denver, frac 0.5 |
| maple bourbon | **emerging:bsky** | 7-day 36 vs 7 (5.14x); 30-day 64 vs 27 (2.37x); baseline venues 4; signal in Denver / Los Angeles / Seattle |
| whiskey smash | **emerging:bsky** | 30-day 4 vs 2 posts (2.0x); **0 baseline venues** |
| emerging:media | **0 fired** | see finding F3 |

### Review queue (25 items, all dismissed/promoted via `monitor/controls.py`)

All 25 candidates came from **one venue group, one metro** — venue:
`The William Vale; Leuca; Little Fino; Turf Club; Vale Park; Vale Pool; Westlight` (NYC).

| term | group | action taken | n | metro |
|---|---|---|---|---|
| basil | herb-spice | dismiss → tombstone (menu_descriptor_noise) | 9 | NYC |
| parmesan | cheese | dismiss → tombstone (menu_descriptor_noise) | 5 | NYC |
| pecorino | cheese | dismiss → tombstone (menu_descriptor_noise) | 4 | NYC |
| sicily | region | dismiss → tombstone (menu_descriptor_noise) | 4 | NYC |
| pumpkin seed gremolata | dish | dismiss → tombstone (menu_descriptor_noise) | 3 | NYC |
| pickled peppers | dish | dismiss → tombstone (menu_descriptor_noise) | 3 | NYC |
| fresno chili | dish | dismiss → tombstone (menu_descriptor_noise) | 3 | NYC |
| peperoncino | herb-spice | dismiss → tombstone (menu_descriptor_noise) | 3 | NYC |
| mint | herb-spice | dismiss → tombstone (menu_descriptor_noise) | 3 | NYC |
| veneto | region | dismiss → tombstone (menu_descriptor_noise) | 3 | NYC |
| france glass | wine-list wording | dismiss → tombstone (menu_descriptor_noise) | 3 | NYC |
| spain | region | dismiss → tombstone (menu_descriptor_noise) | 3 | NYC |
| oreganata | dish | dismiss → tombstone (menu_descriptor_noise) | 2 | NYC |
| puntarelle | dish | dismiss → tombstone (menu_descriptor_noise) | 2 | NYC |
| rabe italian chili crisp | dish | dismiss → tombstone (menu_descriptor_noise) | 2 | NYC |
| herbs | herb-spice | dismiss → tombstone (menu_descriptor_noise) | 2 | NYC |
| sherry | real drink | vocab-add → vocabulary.wine | 2 | NYC |
| marche | region | dismiss → tombstone (menu_descriptor_noise) | 2 | NYC |
| abruzzo | region | dismiss → tombstone (menu_descriptor_noise) | 2 | NYC |
| campania | region | dismiss → tombstone (menu_descriptor_noise) | 2 | NYC |
| bodegas lustau | producer | dismiss → tombstone (menu_descriptor_noise) | 2 | NYC |
| risotto sunday sunday supper | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| rosemary | herb-spice | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| wood-roasted cabbage caesar flavors | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| salsa giallo | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |

### Findings

- **F1 — queue fills first-come in scan order.** All 25 slots came from one
  venue group (William Vale campus, NYC); the queue never saw another venue.
  Must be treated as a sampling bias, not a market signal.
  **Fixed on base (d8bdf2e, E17): the queue cap now counts DISTINCT tokens —
  one venue group cannot starve the queue.**
- **F2 — short-word rule drops real drink names.** `La Paloma` appears on a
  diag-1129-a menu (1 venue) but never entered the queue (radar drops phrases
  containing a <3-letter word). Same class: `Agua de Jamaica`-style names are
  structurally ineligible.
  **Fixed on base (d8bdf2e, R-E): language-article allowlist (`la`, `el`, `le`,
  `de`…) — `La Paloma` floats now.**
- **F3 — emerging:media cannot fire.** Media-gate recency bound (12 months,
  D89) vs. stored news history ending Dec 2025 ⇒ 0 attention-led candidates,
  by design.
- **F4 — Bluesky 2-post floor is permissive.** whiskey smash fired on
  4 vs 2 posts (ratio 2.0x, 0 menu venues).
  Borderline signal strength; review the floor.
  **Fixed on base (d8bdf2e): Bluesky floor raised to 5 posts.**
- **F5 — maple bourbon is likely seasonal** (Thanksgiving cocktail; 4 baseline
  venues, 5.1x 7-day social jump). Watch whether it decays post-holiday.

---

## Appendix A — diag-1129-b (capture 2)

- Command: same; `menus=70/74` — failures: ANVIL 404, **555 EAST (timeout)**, Sunken Harbor Club (reset), 1886 Humble Backyard 403 (ANVIL/Sunken/1886 repeat from run a)
- Exit **22 — INCOMPLETE: reports** only (see Appendix B); evidence + flags + snapshot valid
- Flags: same 4 entities as run a (tequila/vodka Saturating Denver 0.5; maple bourbon emerging:bsky — vol7 axis did not fire this run, 30-day 64 vs 27 (2.37x); whiskey smash unchanged)

### Queue (25 items)

| term | group | action taken | n | metro |
|---|---|---|---|---|
| tomato sugo | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| endive | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| blistered peppers half | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| caper honey | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| potatoes vesuvius | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| robiola | cheese | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| basil aioli | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| grilled onions | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| jam | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| sliced seasonal fruit | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| pistachio granola | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| poached egg | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| garlic crumbs | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| smoked trout roe | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| vanilla panna | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| fontina | cheese | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| salsa rossa | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| calabrian chili | herb-spice | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| puglia | region | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| sicilian oregano | herb-spice | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| bell pepper | dish | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| sarsaparilla | real drink | vocab-add → vocabulary.non_alcoholic_out_of_scope | 1 | NYC |
| ginger | herb-spice | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| vermont | region | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |
| maine | region | dismiss → tombstone (menu_descriptor_noise) | 1 | NYC |

### Refusals — `novel queue FULL (25)`, 33 refuse warnings (32 distinct terms, one case-variant duplicate: `italy glass`/`Italy glass`)

5 real drink name(s) lost to the full queue: mini martini, Frozen Fruity Margarita, House Margarita, Asahi, Smoked Maple Old Fashioned.
Remaining 28 warning rows (27 distinct) refused floats (noise/chrome): Wisconsin, each, Italy glass, Fresh from France, Vegan, year, straws, made rosemary focaccia slice, tanos, bar and lounge for, Spicy crawfish, Under All items, get, Selected drinks, corn and aji, italy glass, Tonic Water, ballantine's scotch SPECIALS, pido, Creme Highballs FLOWER CHILD, tajin rim, Served with White Rice, chives, INTERMISSION, CALIFORNIA Glass, washington, grilled za'atar pita, SNACK TRIO.
(Refusal events carry no venue; all floats logged during the menu-scan phase.)

---

## Appendix B — reports failure (proposed fix only, NOT in this PR)

2nd capture only: `report.week_report` stored `status='error'` —
`LLM returned empty content (reasoning budget consumed the token cap — raise max_tokens)`.
Scratch-copy tests (2026-11-29):
- :9001 Qwen @ max_tokens 4000 → **fails** (reproduced)
- :9001 Qwen @ max_tokens 8000 → **works** (full report)
- env switch to :9000 DeepSeek-V4-Flash-0731 → **times out** (>120 s)

Proposal: raise `max_tokens` 4000 → 8000 in `monitor/report.py`. **LANDED on base
(`d8bdf2e`, 2026-11-29): astra_pass now ships max_tokens 8000.** This appendix is kept as the
record of the finding; it is no longer an open proposal.

---

## Appendix C — suggested filter-list additions (proposals only, no code changes)

| group | suggested tombstone category | example terms | real drink name it would wrongly block |
|---|---|---|---|
| regions | menu_descriptor_noise | abruzzo, campania, marche, puglia, sicily, spain, veneto, vermont, maine | **Maine Root Cola** (soda brand), "New York Sour" if `new york` added |
| herbs/spices | menu_descriptor_noise | basil, mint, rosemary, chives, oregano(s), peperoncino, calabrian chili | **Basil Smash**, **Mint Julep** (both classic cocktails) |
| cheeses | menu_descriptor_noise | parmesan, pecorino, fontina, robiola | none identified (cheese terms rarely name drinks) |
| dishes/ingredients | menu_descriptor_noise | poached egg, salsa rossa, tomato sugo, caper honey, jam | none identified on this corpus |
| glassware / list wording | menu_chrome_service | france glass, italy glass, CALIFORNIA Glass, INTERMISSION, "Under All items" | none identified |
| producers | brands | bodegas lustau | **bodegas lustau** itself (brand vs. drink line — prefer alias of `sherry`) |

Single-word tombstones match exactly (case-insensitive); multi-word match on word
boundaries — proposals above are multi-word wherever a short generic word
(`spain`, `jam`) could collide with a drink phrase.
