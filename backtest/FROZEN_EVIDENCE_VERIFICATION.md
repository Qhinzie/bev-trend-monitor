# Frozen Evidence Verification — 2026-11-18 (D53)

> **Clarification (2026-12-02, issue #21).** The 805 raw HTML pages this report checked were removed from the submission tree. `backtest/supply_captures_raw/manifest.csv` is kept, and the pages remain in Git history at `a6f413b` and earlier (`git checkout a6f413b -- backtest/supply_captures_raw`). The findings below are unchanged and describe the pages as they were on 2026-11-18.

Permanent, reproducible checks over `backtest/supply_captures_raw/`
(30 venues, 2024–25 Wayback captures behind the backtest's supply-side
measurements).

## Content coverage

| Measure | Files | Share |
|---|---|---|
| Captures total | 805 | 100% |
| **Broad menu/food/beverage lexicon (38 terms)** | **605** | **75.2%** |
| Tracked-entity present (of 24 monitored) | 85 | 10.6% |
| Truly empty (no menu/food/beverage word) | 200 | 24.8% |

**Correction recorded:** the earlier "122/805 = 15%" figure used a
10-token drink-name list only. The broad lexicon is the content measure;
sparsity is ~25%, not 85%.

Truly-empty files are templated shells / stubs (top words: elementor,
grid, width, button, align — WP/page-builder chrome; {'10-100KB': 48, '<1KB stub': 86, '1-10KB': 55, '100KB+ shell': 11}).

## Hugo spritz absence (the keystone claim)

- Captures containing hugo spritz (exact + alias scan): **0**
  (— absent from every capture)

## Positive controls (proves the matcher sees menu text)

| Control token | Files containing it |
|---|---|
| wine | 108 |
| beer | 96 |
| tequila | 43 |
| cocktail | 31 |
| vodka | 21 |
| martini | 11 |
| old fashioned | 9 |
| negroni | 3 |
| espresso martini | 3 |
| spritz | 2 |

The control tokens fire across the same capture set hugo scans — so
absence is measured presence-vs-context, not extraction blindness.

## Evidence meaning

- **hugo-zero is verified on frozen, on-disk evidence with pairwise
  controls** — no live Wayback needed to re-examine it.
- **CDX sparsity is ~25% empty (shells/stubs), not 85%** — the corrected
  number reflects real menu content, not a tight token list.
