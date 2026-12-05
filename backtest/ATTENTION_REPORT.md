# Attention-native backtest report — D30 amendment (2026-11-18)

> **Artifact status — 2026-12-03:** Historical November 18 replay result, retained unchanged below. These failed/intermediate rules and reconstructed inputs do not describe the current engine. The raw HTML pages were removed; the manifest remains. No current operational or empirical-accuracy conclusion follows from this report.

**Overall: FAIL**
Rules (pre-registered): MENU gate unchanged; MEDIA gate `count >= max(2, 1.5× 
trailing-8-window stable mean)`, warm-up 4 months; dominance = >=2× gate fires
standalone; aperol must stay quiet. Diffusing via sustained-window proxy
(geo-scoping unavailable — probed 2026-11-18).

## Verdicts

| trend | phase | emerging | adopting | diffusing | dominant | pass |
|---|---|---|---|---|---|---|
| espresso martini | positive | 202405 | ∅ | 202406 | - | FAIL E=202405 A=- D=202406 |

### espresso martini (from 202401 to 202512)
| month | count | stable_mean | gate | flag |
|---|---|---|---|---|
| 202401 | 36 | 0.0 | 0 |  |
| 202402 | 16 | 0.0 | 0 |  |
| 202403 | 26 | 0.0 | 0 |  |
| 202404 | 31 | 26.0 | 39 |  |
| 202405 | 42 | 27.2 | 40 | Emerging |
| 202406 | 41 | 30.2 | 45 | Diffusing |
| 202407 | 54 | 32.0 | 48 |  |
| 202408 | 34 | 35.1 | 52 |  |
| 202409 | 40 | 35.0 | 52 |  |
| 202410 | 66 | 35.5 | 53 |  |
| 202411 | 107 | 41.8 | 62 |  |
| 202412 | 115 | 51.9 | 77 |  |
| 202501 | 49 | 62.4 | 93 |  |
| 202502 | 47 | 63.2 | 94 |  |
| 202503 | 61 | 64.0 | 96 |  |
| 202504 | 71 | 64.9 | 97 |  |
| 202505 | 57 | 69.5 | 104 |  |
| 202506 | 64 | 71.6 | 107 |  |
| 202507 | 86 | 71.4 | 107 |  |
| 202508 | 80 | 68.8 | 103 |  |
| 202509 | 97 | 64.4 | 96 |  |
| 202510 | 99 | 70.4 | 105 |  |
| 202511 | 144 | 76.9 | 115 |  |
| 202512 | 120 | 87.2 | 130 |  |
| hugo spritz | positive | 202405 | ∅ | 202406 | - | FAIL E=202405 A=- D=202406 |

### hugo spritz (from 202401 to 202512)
| month | count | stable_mean | gate | flag |
|---|---|---|---|---|
| 202401 | 5 | 0.0 | 0 |  |
| 202403 | 1 | 0.0 | 0 |  |
| 202405 | 2 | 1.5 | 2 | Emerging |
| 202406 | 4 | 1.6 | 2 | Diffusing |
| 202407 | 11 | 2.0 | 3 |  |
| 202408 | 2 | 3.3 | 4 |  |
| 202409 | 1 | 3.1 | 4 |  |
| 202410 | 3 | 2.6 | 3 |  |
| 202411 | 2 | 3.0 | 4 |  |
| 202412 | 3 | 3.1 | 4 |  |
| 202504 | 2 | 1.4 | 2 |  |
| 202505 | 5 | 1.4 | 2 |  |
| 202506 | 11 | 1.9 | 2 |  |
| 202507 | 24 | 2.9 | 4 |  |
| 202508 | 19 | 5.6 | 8 |  |
| 202509 | 1 | 7.6 | 11 |  |
| 202510 | 2 | 7.8 | 11 |  |
| 202511 | 1 | 8.0 | 12 |  |
| aperol spritz | control | 202405 | ∅ | 202406 | - | FAIL (E=202405) |

### aperol spritz (from 202401 to 202512)
| month | count | stable_mean | gate | flag |
|---|---|---|---|---|
| 202401 | 15 | 0.0 | 0 |  |
| 202402 | 12 | 0.0 | 0 |  |
| 202403 | 10 | 0.0 | 0 |  |
| 202404 | 23 | 12.3 | 18 |  |
| 202405 | 23 | 15.0 | 22 | Emerging |
| 202406 | 34 | 16.6 | 24 | Diffusing |
| 202407 | 43 | 19.5 | 29 |  |
| 202408 | 34 | 22.9 | 34 |  |
| 202409 | 18 | 24.2 | 36 |  |
| 202410 | 32 | 24.6 | 36 |  |
| 202411 | 15 | 27.1 | 40 |  |
| 202412 | 11 | 27.8 | 41 |  |
| 202501 | 13 | 26.2 | 39 |  |
| 202502 | 14 | 25.0 | 37 |  |
| 202503 | 19 | 22.5 | 33 |  |
| 202504 | 22 | 19.5 | 29 |  |
| 202505 | 28 | 18.0 | 27 |  |
| 202506 | 40 | 19.2 | 28 |  |
| 202507 | 45 | 20.2 | 30 |  |
| 202508 | 42 | 24.0 | 36 |  |
| 202509 | 21 | 27.9 | 41 |  |
| 202510 | 26 | 28.9 | 43 |  |
| 202511 | 13 | 30.4 | 45 |  |
| 202512 | 30 | 29.6 | 44 |  |