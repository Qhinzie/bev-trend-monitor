# Synthetic Engine Suite — D53

Deterministic, network-free proof that the flag engine implements the
definition matrix as specified. Drives the **real pipeline**
(`FlagEngine.run`, `media_gate_flags`, `bluesky_gate_flags`, store
semantics) over synthetic-but-determined corpora and series — never mocks.
Ground truth is known by construction: each scenario injects an exact
pattern and declares the expected flags.

Pre-registered 2026-11-18 (D53): scenario expectations were written in
`scripts/synth/schemas.py` before any run, matching the project rule
"thresholds are pre-registered rules; only parameters calibrate."

## Run

```
./.venv/bin/python scripts/synth/run.py --json scripts/synth/results/matrix_<date>.json
```

Exit 0 = every scenario passed (usable as a regression gate in CI-style
workflows). The matrix artifact records per-scenario expected/observed.

## What the 40 scenarios prove

| Group | Scenarios | Proves |
|---|---|---|
| **M1–M13** | menu-side flags | de-novo emergence, floor arithmetic, saturation boundary (50% / 44%), dormant re-emergence, novel lifecycle, adopting/diffusing with and without corroboration |
| **G1–G8** | media gate | two-anchor YoY emergence, per-regime floor, **seasonal-ramp defeat (aperol-trap)**, **mean-reversion defeat (martini/tonic)**, zero-prior anchor guard, adjacency requirement, B precondition both sides |
| **B1–B7** | bluesky gate | vol7/vol30 delta both axes, 1.49× boundary, zero-prior guard, cold-start, B precondition |
| **C1–C6** | corroboration matrix | media-only candidate stays candidate (D37), menu+media / menu+bluesky → adopting, two-metro → diffusing, saturated+spike never flagged (news-regime), max corroboration count |

## The engine truths the suite surfaced (documented, not hidden)

1. **M4 — menu-side B precondition divergence (RESOLVED).** The
   `FlagEngine.run()` menu path applied **no** `menu_precondition` check,
   while spec D44/D46 states all Emerging paths are B-subject (saturated
   entities → news-regime, never flagged). A saturated established entity
   with a de-novo menu spike would FIRE `emerging`. **Fixed (D55, 2026-11-18):**
   `FlagEngine.run()` menu path is now B-subject (spec D44/D46), matching
   the media/bluesky gates; the divergence is resolved and M4's expectation
   is encoded. Recorded in `docs/DECISIONS.md` D55.
2. **3×-prior floor self-tightening (M2b).** Sustained menu volume raises
   the floor until a further spike can't clear it — the D30
   self-defeating-floor shape, verified on the menu side.

## Boundary language (what this suite does NOT claim)

- **Provable relative to the encoded spec** — synthetic scenarios encode
  the world-shapes we already know. The suite proves the code implements
  the rules; it cannot prove the rules separate signal from noise in the
  wild.
- **Threshold values remain anchored to frozen real-world calibration**
  (baseline distributions, backtest regime floors) — the synthetic suite
  verifies boundary behavior around those values, it does not justify the
  values.
- **Falsification trail unchanged** — D30→D39 backtest findings remain
  the recorded real-data evidence; this suite adds determinism on top, it
  does not replace the communicated boundaries.

## Files

- `schemas.py` — pre-registered scenario library (40 scenarios, M/G/B/C)
- `run.py` — fresh-store-per-scenario runner + matrix emitter
- `results/matrix_*.json` — dated run artifacts (expected/observed/pass)
