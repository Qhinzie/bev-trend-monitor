# Backtest report — 2026-11-18

> **Artifact status — 2026-12-03:** Historical November 18 replay result, retained unchanged below. These failed/intermediate rules and reconstructed inputs do not describe the current engine. The raw HTML pages were removed; the manifest remains. No current operational or empirical-accuracy conclusion follows from this report.

**Overall: FAIL** — 0/2 positive legs; control clean.

## Method (pre-registered spec §6 / D24; amended 2026-11-18)
- Venue set: 30 content-positive venues (menu_html/menu_pdf confirmed).
- Supply: Wayback CDX captures in window, word-boundary phrase scan; attention: Media Cloud
  exact-phrase monthly story counts (US national). Truncated replay with running priors;
  Emerging floor max(2, 3×prior); Adopting n_metros≥1+attention; Diffusing n_metros≥2+attention.
- Amendment: venue subset = trend-bearing strata only (bar/cocktail-forward + full-bar
  restaurant); capture depth ~30/venue; **forward-filled state** (a venue's phrase
  presence persists across capture gaps until a new capture refutes it) — fixes
  capture-gap phantom zeros and same-month co-occurrence artifacts identified in run 2.
- Scope boundary: engine validation only — never roster-specific detection.

## Verdicts

| trend | phase | emerging | adopting | diffusing | pass |
|---|---|---|---|---|---|
| espresso martini | positive | ∅ | 202404 | ∅ | FAIL |
| hugo spritz | positive | ∅ | ∅ | ∅ | FAIL |
| aperol spritz | control | ∅ | ∅ | ∅ | PASS |

## Caveats
- Retro row counts are capture-limited (CDX density at venues); monthly granularity.
- Media Cloud series are exact-phrase (no synonyms); aperol control expects NO Emerging.
- Scope boundary applies: verdicts validate rule ordering on reconstructed history,
