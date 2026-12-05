# Phase 0 — Keyless Probe Results (2026-11-10)

> **Artifact status — 2026-12-03:** Historical design, audit or test-plan record scoped to its original date. Proposals, branch references and findings below are not current requirements or proof of unresolved defects. Use updated_spec11.12.md §§12–14 for accepted scope and CLOSEOUT_CHECKS_2026-12-01.md for recorded checks; unexecuted scenarios are not passes.

Status: initial probes; not full Test A. Source: live API checks performed 2026-11-10; **Media Cloud verification added 2026-11-11 (supersedes the GDELT news channel — see below).**

## Bluesky (authenticated probe — Test B leg)

| Token | posts (page/25) | hitsTotal | Note |
|---|---|---|---|
| amaro | 25 (full) | 10,000 (capped) | heavy; top results mostly noise (game content) |
| fat-wash | 24 | 1,806 | niche; off-topic results (soap/fitness) |
| espresso martini | 25 (full) | 10,000 (capped) | heavy; mix of relevant + irrelevant |

- Auth path confirmed: `createSession` → PDS (`discina.us-west.host.bsky.network`) → proxied AppView search. No approval required.
- `hitsTotal` IS populated (capped ~10k; use as relative signal only).
- **Precision finding:** raw search is noisy → deterministic alias-filter + LLM relevance gate are load-bearing, not optional.

## Wayback CDX (keyless probe — pre-baseline feasibility)

Venue-domain presence in the archive (sample of known bars):

| Domain | Metro | Archived? |
|---|---|---|
| deathandcompany.com | NYC | ✅ since 2007 |
| theaviary.com | Chicago | ✅ since 1996 (long tail) |
| punchdrinks.com | (industry) | ✅ since 2011 |
| canonseattle.com | Seattle | ✅ since 2012 |
| attaboynyc.com | NYC | ❌ 0 captures |
| dereksdensf.com | SF | ❌ 0 captures |
| deadringertx.com | Houston | ❌ 0 captures |
| anvilbarhouston.com | Houston | ❌ 0 captures |

**≈50% of boutique cocktail-bar domains have NO archive presence.** Implication: pre-baseline "first observed" claims will be available for roughly half the corpus; venue-level pre-baseline claims must be gated on per-venue CDX presence (bulk probe at Test A).

## License registries (keyless spot checks)

| Metro | Source | Status |
|---|---|---|
| NYC | data.ny.gov 9s3h-dpkz (SLA active licenses) | ✅ LIVE (26 MB sample pull) |
| Chicago | data.cityofchicago.org r5kz-chrr (biz licenses) | ✅ LIVE (Socrata JSON) |
| Chicago | wpui-qyab (liquor lookup) | ⚠️ responds but content unclear — verify dataset still is what it claims |
| Denver | data.denvergov.org — **ArcGIS Hub, org `zdB7qR0BtYrg0Xpl`** | ✅ **Liquor Licenses (Feature Service)** + Excise license districts + "Breweries, Bars & Distilleries" layer found |
| LA County | data.lacounty.gov — **ArcGIS Hub, org `RmCCgQtiZLDCtblq`** | ✅ **On-Premises Alcohol Outlet Density** + Off-Premises density (feature services) + Environmental Health Restaurant & Market Inspections (CSV) |
| Seattle | lcb.wa.gov frequently-requested-lists | ⚠️ page live; Excel lists are **cannabis-weighted**; WA alcohol-retail licensee list needs a deeper route (LCB alcohol download or King County inspections) |
| Houston | TABC | ⚠️ **no city-level open-data frame found** (COHGIS/ArcGIS org search = 0 relevant hits; city portal is a dead end) — TX state-level dataset works but Houston-specific list needs TABC license file or comptroller tax-permit route |

## Second-pass resolutions (2026-11-10)

- **Denver:** ArcGIS Hub confirmed; org `zdB7qR0BtYrg0Xpl` → **"Liquor Licenses" feature service** = the frame (queryable via FeatureServer).
- **LA County:** ArcGIS Hub org `RmCCgQtiZLDCtblq` → **"On-Premises Alcohol Outlet Density"** feature service (+ restaurant/market inspection CSV) = the frame.
- **Texas/Houston — RESOLVED:** `data.texas.gov` **TABC License Information** (`7hf9-qc9f`) is LIVE via SODA. Field check: **`city` field exists** (case-sensitive: `city="Houston"` correct; lowercase/uppercase variants return 0). Houston **15,005 active licenses total**; on-premise types: MB 2,687 + BQ 1,896 + BG 1,353 + Q 1,090 + NT 873 + P 428 + others ≈ **7,189 active on-premise license records** — frame size far exceeds the 20–30 venue target. Minor data-quality artifacts (trailing spaces, "Houston Tx") manageable with normalization.
- **Seattle — RESOLVED (fallback route):** WA LCB publishes **no active retail licensee list** — frequently-requested-lists contains winery lists, cannabis lists, and compliance/violation files only; the `licensee-list` page serves an ad-shell with no data files; site migrated to wslcb.com and catalog datasets are global catalog ghosts (no Seattle-hosted liquor dataset found). **Working route:** King County restaurant-inspection data as the venue frame (food-establishment universe incl. bars + addresses — exact dataset ID to confirm on data.kingcounty.gov at build time) **+ Google Places free tier to filter for beverage service** (`servesCocktails`/`servesBeer`) and capture website URLs. Falls back cleanly to the memo's construction steps.
- **Houston note for corpus seed:** TABC records include `trade_name` + `address` + `city` + `zip` — directly usable as the stratified frame; active-status + on-premise-type filter yields the sample universe.

## Findings update — environment notes

- Socrata hosts (Chicago `data.cityofchicago.org`, and now Seattle/WA/TX via `data.wa.gov`/`data.texas.gov`) work **via curl but fail Python 3.14 default SSL** — same cert-chain quirk; unverified context used for the probe. Pipeline must handle this (curl-friendly store or documented context).
- ArcGIS Hub orgs do NOT expose their datasets through `/data.json` or Socrata catalog APIs — use the ArcGIS Search API (`arcgis.com/sharing/rest/search?q=(orgid:<id>) AND (<term>)`), with org IDs extracted from the hub page HTML `orgId` JSON key.

## Technical notes (environment)

- Python 3.14 SSL verification fails on Socrata hosts (`data.cityofchicago.org`, `api.us.socrata.com`) while curl succeeds — Socrata serves a chain Python's bundled store rejects. Workaround used: `ssl._create_unverified_context()` (acceptable for probe; pipeline should use curl-friendly store or document this).
- Wayback CDX throttles aggressive queries (503s) — use low limits + 1.5s+ delays (as done here) and prefix/bulk queries at build time.

## GDELT probe (Test B leg) — 2026-11-10

**Status: UNAVAILABLE from our networks (diagnosed: fresh-query block; only GDELT's own cached doc-example query succeeds).**

**Diagnostic sequence (controlled probes, two networks):**
- "islamic state" (GDELT's documented example) + `mode=timelinevolinfo` + no datetimes → **200 with real data every time**.
- Every other query — "espresso martini," "amaro," "fat-wash," "france," "donald trump," "climate change"; modes artlist/timelinevolinfo/timelinevol; with and without startdatetime/enddatetime; bare and browser UAs — **429 carrying the same rate-limit notice text.**
- GKG 2.0 API and ngrams endpoints → **404 Not Found** (absent, not blocked).

**Interpretation:** the DOC API serves precomputed/cached canonical queries while refusing fresh computational queries from this network class; the "limit requests to one every 5 seconds" text is the generic rejection, not an accurate statement of enforcement. Two different networks produced identical results — it is not our IP, our parameters, or the verification procedure.

**Conclusion:** GDELT DOC cannot currently serve our beverage tokens from our networks — **the Test B GDELT verdict is "unavailable," which triggers the spec's demotion-to-optional rule in spirit** (access failure ≈ no signal). GDELT is not load-bearing (Bluesky passed; menus anchor supply). Design stance: GDELT = **optional, best-effort, treated as likely-unreachable**; weekly bounded query rule reads "if reachable."

- **Throttle note (first finding):** GDELT's own notice permits ~1 query/5s, but a small burst earlier produced a block that persisted minutes — strict pacing is mandatory *if/when* the API works.
- **Precision note (first finding):** the single successful fat-wash query returned irrelevant translingual matches (dishwashing articles) — raw GDELT output still requires relevance gating downstream.

---

## Media Cloud verification (2026-11-11) — REPLACES GDELT as the news channel

**Verdict: PASS — Media Cloud is the project's news-attention channel** (authorized, free, full-text exact drink-name search; archive reaches the 2024–25 backtest window GDELT's DOC API cannot).

| Item | Verified value |
|---|---|
| API host | `https://search.mediacloud.org/api/` (legacy `api.mediacloud.org` no longer resolves — moved) |
| Auth | Self-service token from `search.mediacloud.org` (email verification; no approval). 40-char token accepted; authenticated queries return 200. |
| Client | `pip install mediacloud` (v4: `SearchApi.story_list(query, start_date, end_date, collection_ids=[...])` → `(stories, pagination_token)`); collections required (`ss`/`cs` param — 422 without) |
| Rate limit | **2 requests/minute** on search endpoints — confirmed live: a 3rd probe within a minute returned **HTTP 429 "rate limited"** (documented + enforced predictably, unlike GDELT's opaque shed) |
| Weekly quota | Default ~4,000 API requests/week (FAQ); ≈10,000/search-story hits per week as shown on the profile page ("hits" = matching-story rows returned, per user's profile) |
| Full-text exact-phrase search | ✅ `"espresso martini"` 2024-01-01→2025-12-31 (US national collection): **1,583 relevant stories** (of 7.26M in window); real beverage coverage (The Guardian recipe, Boston Globe, Hollywood Reporter, Mercury News…) |
| Niche-token sensitivity | ✅ `"fat-wash"` 2022→now: **42 exact-match stories** (Forbes martini round-up, San Diego Union-Tribune, Philadelphia Inquirer) — the exact capability GDELT's entity-level extraction cannot provide |
| Depth/time series | ✅ `story_count_over_time` → per-day `{date, count, total_count, ratio}` buckets (verified 1,411 daily buckets 2023-01→2026-11), and `story_count` → `{'relevant': N, 'total': N}` for true volume |
| Story evidence fields | `publish_date`, `title`, `url`, `media_name`, `language` — citation-grade evidence lines for the report layer |
| Coverage | Full archive (~2013→now, $200M+ stories platform-wide; includes 2024–25) — the backtest attention pair with CDX is restored |

**Terms compliance review (Media Cloud ToU, effective 2023-05-16):**
- §2.1: platform is designed for **academic, nonprofit, and journalistic research** — this is a course research project; the framing fits (commercial market/brand research is explicitly not the design intent — keep proposal's productization language as course-scenario only).
- §2.2: **Platform Outputs (aggregates, counts, time series) are reusable/redistributable**, attribution recommended (cite: Roberts et al. 2021 or the Media Cloud homepage link).
- §2.3: underlying third-party article content is **not** licensed to us — cite titles/URLs; never bulk-reproduce article text in the deliverable.
- §2.4: **multiple accounts to circumvent rate limits are prohibited** → each group member registers their **own individual token** for their environment; the project submits **one API key at submission time**.

**Requirement fit (vs. spec):** bounded weekly top-K queries (K≈5–8) ≈ 10–16 requests/week → trivial vs. 4,000 req/wk and ~10k hits/wk; 2 req/min paces weekly runs to ~10–15 min wall time; backtest week ~60–90 queries (one ~45–70 min serial sitting) budgeted as a one-time run. Pitfall to encode: rate-limit 429s are normal within a minute — the client enforces pacing automatically; treat 429 (and 403-with-quota-text on some endpoints) as backoff, never as auth failure.

**Implication recorded in `updated_spec11.11.md` (2026-11-11 resolution log):** Media Cloud replaces GDELT as the news channel; GDELT demoted to optional corroboration; backtest pair = CDX + Media Cloud.
