# System at a Glance

> **DEPRECATED — 2026-11-21 (D71–D79 ratification).**
> This document (and `docs/system_at_a_glance.html`) describes the
> system as of mid-November (pre-D71) and is **no longer maintained**.
> The current system picture, drawn from the code after D70 and to be
> amended per D71–D79, is **`docs/APP_FLOWCHART.md`**. The normative
> reference for behavior is `docs/updated_spec11.12.md`; the decision
> trail is `docs/DECISIONS.md`. Retained for history — do not cite as
> current. (Proposed flowchart amendments: `docs/FLOWCHART_AMENDMENTS.md`.)

Companion (text) version of `docs/system_at_a_glance.html` — the visual
flowchart. Written for rapid group onboarding: what each major piece is,
what it eats, what it emits, and the shape of end-user value.

**Monitor:** Beverage-alcohol trend *diffusion* across six metros
(NYC · Chicago · Denver · Houston · LA · Seattle) — 74 venues, 25 tracked
drinks/ingredients, on-demand captures (D69 — no schedule).

---

## 1. Corpus build (one-time)

| | |
|---|---|
| **Purpose** | A defensible, registry-anchored venue sample — the frame every measurement sits on |
| **Inputs** | State license registries (NY SLA, TABC, WSLCB…) → Google Places (live identity gate, never cached) → Wayback CDX (keyless menu history for audit/backtest) |
| **Outputs** | 111 active venues across 6 metros, stratum-tagged, with multi-page menu URL sets — `venues` table, `corpus_seed/clean/*.csv` |

## 2. Weekly channel pull (`monitor/ingest.py`, `monitor/baseline_channels.py`)

| | |
|---|---|
| **Purpose** | Refresh all three evidence channels each capture |
| **Inputs** | Venue menu URLs (HTML + PDF, multi-page sets), Bluesky search, Media Cloud story counts |
| **Outputs** | `sightings` rows, `channel_baselines` (vol7/vol30/news per token), raw menu text persisted to `menu_bodies` |

## 3. Menu scanner (`Ingester.scan_menu`)

| | |
|---|---|
| **Purpose** | Deterministic word-boundary matching — no LLM in the evidence path |
| **Inputs** | Menu bodies, 24 entity aliases |
| **Outputs** | Per-venue sightings with page provenance |

## 4. Evidence builder (`write_evidence`)

| | |
|---|---|
| **Purpose** | Compress sightings into the per-capture vector flags read |
| **Inputs** | Sightings, channel counts, active-venue roster |
| **Outputs** | `evidence` rows — entity × metro incidence + `menu_total` denominator |

## 5. Flag engine (`monitor/flags.py`, `monitor/media_gate.py`)

| | |
|---|---|
| **Purpose** | Turn evidence into candidates: 4 menu flags (Emerging / Adopting / Diffusing / Saturating) + 2 channel gates (`emerging:media` two-anchor YoY & per-regime floor; `emerging:bsky` bucketed 7d/30d delta) |
| **Inputs** | Evidence, 36-month `media_baselines`, `baseline_venues` (B saturation precondition) |
| **Outputs** | `flags` rows — always candidate-gated; **no single channel flags alone** (D37); saturated entities are event-logged as news-regime, never flagged |

## 6. Radar + promote gate (`monitor/radar.py`, `monitor/novel_context.py`, `scripts/promote_novel.py`)

| | |
|---|---|
| **Purpose** | The only door for new drinks to enter monitoring — nothing is watchlisted from vibes |
| **Inputs** | Menu bodies scanned for unwatched tokens; human review of candidates |
| **Outputs** | Promoted entities carrying a full media-history backfill + derived baseline frequency (elevation contract) |

## 7. On-demand capture orchestration (`capture_run.py`, `scripts/run_capture.sh`)

| | |
|---|---|
| **Purpose** | Bind channel pull → evidence → flags → report into one repeatable run |
| **Inputs** | Config (Wednesday 04:00 cadence, 24 tokens), store |
| **Outputs** | Fresh evidence + flags + report each week — currently held/manual pending the first verified pull |

## 8. Reporting + UI (`monitor/report.py`, `app.py`)

| | |
|---|---|
| **Purpose** | End-user surface |
| **Inputs** | Flags, evidence, radar output |
| **Outputs** | Gradio dashboard (flag table, drill-downs, evidence); LLM per-capture trend report written *over* deterministic evidence only |

## 9. Backtest harness (`backtest_run.py`, `backtest_attention.py`, `docs/BACKTEST_VALIDATION.md`)

| | |
|---|---|
| **Purpose** | Prove the engine, honestly — closed as computation (D30→D41 falsification trail + D42–D50 appendix) |
| **Inputs** | 2024–25 Media Cloud series, menu supply captures, pre-registered rules |
| **Outputs** | Verdict receipts + validation report. Forward captures prove *operation*, not trends |

## 10. Quality gates (`scripts/menu_path_validation.py`, `scripts/secret_sweep.py`, `docs/DECISIONS.md`)

| | |
|---|---|
| **Purpose** | Regression safety + evidence hygiene + the D01…D52 pre-registration journal |
| **Inputs** | Code, store, git state |
| **Outputs** | All-pass regression suite, clean secret sweeps, every rule/falsification recorded before data saw it |

---

## The shape in one line

**Licensed venues → weekly menu/news/social scan → evidence store →
corroborated, gated flags → human-reviewed dashboard + report.**

New drinks enter only via radar → review → promote. The system explicitly
documents what it cannot claim (no forward-run proof; coverage gaps logged,
never silent).
