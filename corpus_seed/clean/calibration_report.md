# Baseline calibration report — 2026-11-17 (full-corpus, replaces 11-16 partial)

> **Artifact status — 2026-12-03:** Historical baseline-construction measurements. Baseline venue counts are provenance, not current capture coverage; the listed experimental floors are not a current engine specification. Current thresholds still require forward calibration for signal precision (docs/updated_spec11.12.md).

## Corpus
- Roster fetchable venues: **74**; snapshots scanned: **74** (manifest-pinned; 2 NYC rows unfiled — see roster)
- Per-metro totals: Chicago 10, Denver 12, Houston 13, LA 14, NYC 12, Seattle 13

## Per-entity calibration (derived from complete baseline scan) +
| Entity | Type | Baseline venues | Corpus share | Emerging floor (max(2, 3×prior)) | State |
|---|---|---|---|---|---|
| vodka | product | 50 | 0.676 | 150 | established |
| tequila | ingredient | 44 | 0.595 | 132 | established |
| martini | product | 33 | 0.446 | 99 | established |
| old fashioned | product | 31 | 0.419 | 93 | established |
| ginger beer | ingredient | 28 | 0.378 | 84 | established |
| margarita | product | 27 | 0.365 | 81 | established |
| mezcal | product | 25 | 0.338 | 75 | established |
| spritz | product | 24 | 0.324 | 72 | established |
| port | product | 22 | 0.297 | 66 | established |
| negroni | product | 17 | 0.230 | 51 | established |
| espresso martini | product | 16 | 0.216 | 48 | established |
| amaro | product | 15 | 0.203 | 45 | established |
| manhattan | product | 15 | 0.203 | 45 | established |
| sangria | product | 14 | 0.189 | 42 | established |
| paloma | product | 14 | 0.189 | 42 | established |
| tonic | product | 12 | 0.162 | 36 | established |
| moscow mule | product | 10 | 0.135 | 30 | established |
| absinthe | ingredient | 10 | 0.135 | 30 | established |
| mojito | product | 6 | 0.081 | 18 | established |
| cooler | product | 5 | 0.068 | 15 | established |
| highball | product | 4 | 0.054 | 12 | established |
| maple bourbon | product | 4 | 0.054 | 12 | established |
| white sangria | product | 2 | 0.027 | 6 | established |
| whiskey smash | product | 0 | 0.000 | 2 | novel |
| fat-wash | product | 0 | 0.000 | 2 | dormant |

## Calibration notes (pre-registered; floors derived here)
- **Saturating reference**: ≥50% of metro corpus (111-active-denominator → per-metro per-metro fractions used in the engine).
- **Emerging floor**: `max(2, 3× prior)` — prior seeded from the baseline menu-sighting count (this report), so week-1 comparisons are against the true baseline, not zero.
- **Attention deltas**: 1.5× prev-30-day — channel baselines frozen 2026-11-16/17 (Bluesky post counts + hitsTotal; Media Cloud 7-day exact-phrase counts); flags compare week-over-week evidence, not baseline-to-week.
- **Inter-metro lag windows**: remain *assumed* ≤8 weeks until forward data calibrates (unchanged).
- **Model note**: the frequency table is now full-corpus (replaces the 42-menu token-sanity substrate); entity states assigned in Task #1 (23 established / 1 dormant).
