# Corpus Venue-List Construction Memo (Working Draft)

**Status:** HOLD — for discussion. Do not treat as final; project spec will be adjusted later.
**Purpose:** Define how the bespoke broad-scan corpus is constructed once aggregators (OpenMenu/Yelp API) are out of the core path.
**Design goal:** A defensible, stratified, metro-node sample with a known frame — so incidence ("X% of sampled venues") and diffusion (time-lagged appearance across metro nodes) are precise and honest.

---

## 1. Core principle

The corpus is a **sample with a known frame**, not a convenience list.

- Frame = the government liquor-license registry for each metro (the universe of on-premise venues).
- Sample = stratified draw from that frame (by license class), enriched with contact/menu-fetch targets.
- Claims are always expressed as **incidence within the sample**, per metro, per week.

This is the key difference from OpenMenu/Yelp: the denominator is known, public, and TOS-clean.

---

## 2. Six metro nodes (approved directionally 2026-11-10)

| Metro | License source (frame) | Fetch/enrichment source | Notes |
|---|---|---|---|
| NYC | NYS Liquor Authority open data (`data.ny.gov` — active licenses, 58K+ rows, city field) | Google Places free tier; venue websites | Highest venue density; strong bar culture |
| Los Angeles | LA County / City business + liquor license records (open data / county permit data) | Google Places free tier; venue websites | Validate source availability in Test A |
| Chicago | City of Chicago business licenses / Liquor License dataset (`data.cityofchicago.org`, daily updates) | Google Places free tier; venue websites | Daily refresh; "Tavern" / "Consumption on Premises" classes |
| Denver | Denver Excise & Licenses registry | Google Places free tier; venue websites | Mountain-West node; manageable size |
| Seattle | Washington State Liquor & Cannabis Board retail license lists (state open data) | Google Places free tier; venue websites | Validate source format in Test A |
| Houston | Texas TABC retail license lists (state open data) | Google Places free tier; venue websites | Validate source format in Test A |

*NYC, Chicago, St. Louis-type data quality varies by municipality — Test A arbitrates per-metro frame viability.*

---

## 3. Stratification target per metro

Target: **20–30 venues per metro** (~120–180 total). Strata (adjust after Test A):

| Stratum | Target share | License-class proxy | Rationale |
|---|---|---|---|
| Bar / cocktail-forward | ~35% | Tavern, bar, cocktail lounge | Where drink trends show up first |
| Restaurant with full bar | ~35% | Restaurant + liquor license | Wider adoption signal; menu often online |
| Upscale / lounge / hotel bar | ~15% | Lounge, hotel, club | Trend entry + premium diffusion |
| Neighborhood / tavern | ~15% | Tavern, pub | Catch-all base-rate layer |

Replacement rule: closed venues are replaced with same-license-class, same-zip venues; each swap is logged (venue change = corpus break; track it).

---

## 4. Construction steps (one-time, per metro)

1. **Pull the license registry** (CSV/Socrata export) → filter to on-premise classes → keep venue name, address, license class, status.
2. **Sampling seed:** optionally stratify randomly within buckets, then hand-adjust for fetchability (venue has a website/menu page).
3. **Google Places (free tier) — live selection gate, NOT a stored enrichment:** confirm open status, filter beverage relevance (`servesCocktails`, `servesBeer`, `dineIn`), and use the category/website fields **only at build time** to admit venues. Per the Places data policies (2026): only **place IDs** persist indefinitely; the category/attribute/website payload is **not cached** — venue identity persists from the registry (Step 1, a government record), and each website URL is captured **from the venue's own site** at first fetch.
4. **Fetchability gate:** venue qualifies for the automated corpus only if its menu is an HTML page or PDF. Image-only menus go to a manual OCR queue and are excluded from the automated incidence denominator (or counted separately).
5. **Bulk CDX probe (corpus-wide, incl. reserve pool):** one CDX inventory pass over all corpus URLs/hosts **plus the reserve pool (score 50–69)**, all venues, all six nodes (prefix queries) → per-venue snapshot-density table (snapshots exist? count? nearest pre-baseline capture? gaps?). Venues with zero/thin archives marked `coverage=none` — pre-baseline claims only where snapshots support them ("first observed [date]" vs. "first sighted"). Sweeping the reserve in the same pass costs near-nothing (bulk prefix queries) and gives the backtest its venue set in one shot. **Sequencing note (recall 2026-11-10):** true corpus-wide coverage is only known **after the final venue list is locked** (Stages 1–4 above select it; the probe then measures it). A *provisional* CDX pass runs in Test A against the 3–4 test venues per metro to size the reality; the **full-coverage pass runs Week 1** against the final list + reserve and gates the backtest's venue set (spec: "backtest replay coverage bounded by CDX availability for the final venue list"). **Backtest venue-set rule (2026-11-12, amended 2026-11-13, amended 2026-11-17):** the replay uses **content-positive** venues from the corpus *and* the reserve — defined as venues with **confirmed menu-bearing captures** (`menu_html` or `menu_pdf`, per the full-roster content audit `CDX_CONTENT_AUDIT.md` / `cdx_content_audit_full.csv`), never density alone (capture count overstates usable supply ~3.2×: 105 "capture-dense" vs 33 content-usable of 110). Selected for **breadth across metros** (≥2 content-positive venues in ≥2 metros minimum for a valid Diffusing leg; content counts per metro documented: NYC 2 · CHI 3 · HOU 9 · SEA 4 · LA 9 · DEN 6). **Overlap-maximization clause (2026-11-13):** candidates are ranked to **prioritize forward-roster venues first** — the backtest set is drawn from {roster venues with confirmed content} before any reserve fills, so the replay validates, as much as snapshot availability allows, the *same venues the live monitor runs*. The per-run **overlap rate** (backtest venues ∩ forward roster ÷ backtest venues) is documented with the run. **Claim boundary:** the backtest validates the *engine* (extraction → resolution → flag ordering) on real history; it never validates roster-specific detection — venues without snapshot history cannot testify about the past, and the live gold-set evaluation carries that burden forward. The forward roster itself is **not** constrained by content-positive (live fetches have no CDX dependency).
6. **Emit venues table:** `venue_id, metro, license_class, stratum, address, website (from venue site), menu_url, first_seen, status, last_successful_fetch, coverage (CDX density)`. **No stored Google fields:** place IDs kept separately as the permitted persistent exception; no lat/long, no Places category/attribute columns — those are build-time gate inputs only.

## 4a. Venue selection method (deterministic, recomputable)

The selection follows rules, not hand-picking — the list is recomputable from source data and defensible if challenged ("why these venues?").

**Stage 1 — Deterministic strata from the license frame (no judgment yet).**
Map license/class codes to the four strata via the registry's own fields:

| Stratum | License-class signal (examples) |
|---|---|
| Bar / cocktail-forward | NYC: tavern; Chicago: "Tavern"; Denver: tavern; TABC: **Q** (mixed beverage), **BQ** |
| Restaurant with full bar | Restaurant + liquor; TABC: **MB**, **BG**; Denver: hotel/restaurant complete-consumption |
| Upscale / lounge / hotel bar | Hotel, club, lounge classes |
| Neighborhood / tavern | Tavern, pub, dive classes |

Inclusion rules (applied before enrichment): status = Active only; **on-premise classes only** (drop production/wholesale/off-premise — e.g., TABC "P" = package store, not a bar); dedupe chains (same chain, multiple locations = count as venues, but **cap chain share per metro at ≤3 of the 20–30** so one brand cannot swallow a stratum).

**Stage 2 — Places as a live attribute check (selection-time only), not a preference.**
For the Stage-1 pool: primary category ∈ {cocktail_bar, bar, restaurant, lounge, hotel_bar} = inclusion gate; `servesCocktails`/`servesBeer`/`servesWine` = corroboration; website URL present = fetch requirement; venue still open. A tavern that Places categorizes as a diner gets excluded or re-stratified — license says "can serve," Places says "what it actually is." Both deterministic, neither taste. **Compliance note (Places policies 2026):** the check runs live during the build session; the attribute payload is used for the admit/reject verdict and is **not stored** — only place IDs persist (the allowed exception). The durable record is registry identity + place ID; Google's category/attribute strings are never warehoused. (Seattle's Places-based stratifying stays workable — the filter is a live read, not a stored column.)

**Stage 3 — Relevance score (documented weights, thresholded, recomputed).**
Score each candidate 0–100 with a fixed formula (weights pre-registered at Test A from observed distributions):

```
+40  license is bar/cocktail/lounge class (vs. restaurant-only)
+20  Places primary category is cocktail_bar/bar/lounge
+15  servesCocktails confirmed
+10  servesBeer/Wine confirmed
+10  website present (fetchable)
+ 5  rotating/seasonal program signal (cocktails page, menu PDFs)
threshold: ≥70 = in sample · 50–69 = reserve pool · <50 = out
```

**Stage 4 — Mix gate + fetchability gate.**
1. Strata-mix check: selection must land within §3 targets (~35/35/15/15); if scores over-weighted one stratum, rebalance by top-score within each bucket.
2. Fetchability: every selected venue must have a fetchable menu (HTML/PDF); image-only → OCR queue, excluded from automated denominator, replaced by next-in-rank from the same stratum.
3. CDX check labels coverage only (`coverage=none`) — it never selects (don't bias toward well-archived venues).

**Manual override exists but is logged:** a human swap is allowed with a written reason recorded in the venues table; the baseline list is always the deterministic output so overrides stay visible.

**Per-metro mapping:**

| Metro | Frame → deterministic filter | Stratum mapping source |
|---|---|---|
| NYC | SLA active licenses → license-description filter | SLA class descriptions |
| Chicago | r5kz-chrr → `license_description` in {Tavern, Consumption on Premises, ...} | dataset field |
| Denver | Liquor License feature service → license-type field | Denver typology |
| LA | On-premises outlet density + restaurant inspections → category + geo | county schemas |
| Houston | TABC → `license_type` ∈ {Q, MB, BQ, BG, NT} + active | TABC codes (validated: ~7.2k on-premise) |
| Seattle | King County inspections (universe) → **Places attribute filter does the stratifying** (no license-type layer) | Places categories + beverage flags |

**Known weaker frame:** Seattle has no usable licensee list (WA LCB publishes none — verified 2026-11-10); its frame relies on inspection-universe + Places filtering. Flagged in the proposal's honesty framing as a documented data-quality gap.

---

## 5. What changes for the design (diffusion reframing)

- Diffusion is now **city-node diffusion**: time-lagged first sighting across metro nodes, with temporal correlation — never "spreading across the country."
- The old regional-hub framing (East/West/Mountain/South/Midwest) is **scrubbed** unless the group decides to make metros region-representative (bigger list).
- Honest claim template: *"By week 8, token X appeared in 4 of 6 metro samples vs. 2 of 6 at baseline, with first sightings lagging Denver → Chicago by ~3 weeks."*
- Heat map: render **sampled-metro nodes only** (marker size/color = incidence), blank elsewhere, denominator in tooltip. No interpolated full-US shading.

---

## 6. Open items for group discussion

1. Venue count: 20–30 vs. 15 (Test A will arbitrate sustainable fetch labor).
2. Whether restaurant-with-full-bar stratum stays at 35% or grows (more fetchable menus → cheaper corpus).
3. Manual OCR queue: in-scope or out-of-scope for the semester.
4. Whether the group wants region-representative claim language (requires more metros/venues) or node-based claim language (current default, recommended).
5. LA/Seattle/Houston license-source availability — Test A validation.

---

## 7. Artifacts this memo will feed

- `spec_specific.md` (reconciled 2026-11-10: sample-frame corpus, six metros, CDX probe, node-diffusion).
- Proposal language (proposal_draft.md deprecated 2026-11-10 — spec is the working doc).
- Test A checklist additions (fetchability rate, strata coverage, per-metro yield, CDX density).
