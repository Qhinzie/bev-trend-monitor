# D68 — MVP Reorientation: Downstream Impact Assessment

> **Artifact status — 2026-12-03:** Historical design, audit or test-plan record scoped to its original date. Proposals, branch references and findings below are not current requirements or proof of unresolved defects. Use updated_spec11.12.md §§12–14 for accepted scope and CLOSEOUT_CHECKS_2026-12-01.md for recorded checks; unexecuted scenarios are not passes.

**Date:** 2026-11-19 · **Status:** ASSESSMENT ONLY — nothing implemented
**Direction (user):** MVP grounding; capture cadence weekly → on-demand (cadence
dropdown = future work); dismiss the alias/elimination list in favor of a smaller
**bounded count** of watched trends; intake via deterministic-radar → LLM
elevation → human review → manual add; trends removable with **artifacts retained**
(no later review surface required).

This document maps each change to the concrete code/schema it touches, the
downstream consequence, and the decision each requires. Grounded in the live
store (`data/monitor.db`) and current schema.

---

## Schema ground truth (verified 2026-11-19)

| Table | Key columns | Entity linkage |
|---|---|---|
| `entities` | entity_id, entity, entity_type, aliases, constituents, initial_state, baseline_freq, created_at | — |
| `evidence` | week, metro, **entity** (text), menu_incidence, menu_total, bluesky_count, media_count | **by text** |
| `sightings` | venue_id, metro, **entity** (text), source, observed_at, detail | **by text** |
| `reports` | week, **entity**, prompt_hash, ..., status, created_at | **by text** |
| `novel_tokens` | tag, token, metro, venue, phrase, count, reviewed, note | **by text** |
| `flags` | week, entity, type, detail | **by text** |

**Consequence: artifact retention is free.** No FK constraints anywhere —
removing a trend never orphans a row. Every historical sighting/evidence/report
row keeps its entity name string forever. This is the load-bearing fact for
the "removal with retention" requirement: it costs nothing in the schema.

**Entities has NO status/retired column.** The removal capability requires a
migration (`retired_at` and/or `status`), plus an active-only filter on
`store.entities()` consumers.

---

## Tier 1 — Trend removal + artifact retention (NEW capability)

**What it touches**
- `monitor/store.py`: `ALTER TABLE entities ADD COLUMN retired_at TEXT` +
  `retire_entity(name)` + active-only filter so gates/ingest skip retired rows.
- Consumers of `store.entities()`: `ingest.py` weekly token list, both channel
  gates, `report.py` flagged-entity iteration, `corpus_calibrate.py` active
  scope. All read `entities()` → one filter change covers all.
- Evidence/sightings/reports: **untouched** — retention is automatic (text link).

**Downstream impact**
- Removing a trend stops its channel pulls immediately (quota headroom) and
  removes it from future flags/reports, while its whole history stays queryable
  in the store (and in committed freeze artifacts).
- No review surface needed later — the user explicitly waived it; data remains
  in SQLite for any future tooling.
- Existing rows for removed trends in `novel_context`/`novel_tokens` persist;
  no cleanup required.

**Decision needed:** none blocking. Confirm migration shape (soft `retired_at`
vs hard delete — recommend soft; aligns with retention principle).

---

## Tier 2 — Alias/elimination dismissal (the deep one)

**What "the alias list" is today**
- `data/aliases.json` — `{canonical: [variants]}` persisted map (gitignored),
  seeded from `monitor/seed.py load_aliases_default()`, extended at promotion
  (`store.promote_novel_token` → `cfg.save_aliases`).
- Consumers: `ingest.py:63` (menu matching), `corpus_calibrate.py` (baseline
  incidence), `radar.py` known-set (novelty suppression via
  `any(k in low for k in known)`), `textmatch.make_alias_pattern`.
- The "elimination list" (D67 `known_vocab.json`) was proposed but **never
  built** — dismissing it costs nothing in code; the D67 artifacts remain an
  experiment record only.

**What breaks / changes when matching is canonical-only**
1. **Matching recall drops.** "espresso martini" vs "espresso-martini",
   "amari" vs "amaro", plurals — all variants currently in `aliases.json`
   silently stop matching unless folded into the canonical token or handled by
   the LLM elevation step.
2. **Baseline incidence re-derives.** `corpus_calibrate` computes
   `baseline_venues` PER ENTITY using alias patterns. Canonical-only matching →
   different incidence → **every B precondition value changes** (e.g., vodka 50,
   martini 33, ginger beer 21 from D65) → some B-open/B-closed typings flip →
   **gate behavior changes on forward data**. Past frozen weeks unaffected.
3. **Radar novelty suppression loosens.** Fewer known terms → radar surfaces
   MORE candidates (already-proven noise — 1,220 un-reviewed `novel_tokens`
   exist). The LLM elevation + human review layers absorb the difference;
   without them the queue floods (this is exactly the D67 finding).
4. **Test suites**: `menu_path_validation.py` fixtures match canonical entities —
   likely survive (they use canonical names); `synthetic` suite (35/35) operates
   on synthetic stores with entity names — unaffected in logic; may need a
   re-point if an S-fixture relies on alias variants (verify at build).
5. **`add_monitor_token.py` (D66) writes aliases** at add-time — becomes
   vestigial or simplified (canonical-only add).

**Honest framing:** dismissing aliases means *stopping use*, not deleting data.
Recommend: keep the alias columns/file as archived context (retention
principle), but matching consumes canonical tokens only. This is the decision
with the largest blast radius — it effectively re-baselines B/floors for the
bounded set at first re-calibration.

**Decision needed:** (a) stop-using vs delete aliases (recommend stop-using);
(b) pre-register that calibration re-derivation happens once, before the first
on-demand capture, with floors documented as canonical-only.

---

## Tier 3 — Intake paths: deterministic → LLM → human → manual

**What exists today**
- Deterministic: radar (`monitor/radar.py`) → `novel_tokens` ✓
- Human: promotion gate (`scripts/promote_novel.py`, D25–D27) ✓
- Manual: `scripts/add_monitor_token.py` (D66, built & verified) ✓
- LLM elevation: **does not exist as a pipeline step** — the spec (§6 triple
  gate: "unknown to the LLM novelty gate") assigns the LLM a *knowledge-gate /
  classifier* role over radar surfacings, which is exactly the "LLM elevates"
  path named here and the one the D67 experiment tested off-spec (as proposer).
  The spec-aligned build: batch LLM call over top-K un-reviewed radar
  candidates (beverage-cue priority, per D26) → classifies real-drink /
  brand-instance / chrome / ubiquity → the real-drink class escalates to human
  review. Context pass (`monitor/novel_context.py`) already pulls channel
  context for top-K — the LLM step slots next to it.

**Downstream impact**
- One bounded LLM batch per capture (K candidates × one call) — small quota
  cost; matches the course-endpoint courtesy budget.
- Review queue precision improves (LLM pre-filters brand noise like Bud Light
  before humans see it) — directly addresses the 1,220-backlog hygiene problem
  without the eliminated alias list.
- No change to the promotion gate, manual add, or discovery-spec alignment.
  Novel claims stay menu-anchored; LLM never creates entities unilaterally.

**Decision needed:** K (top candidates per capture, e.g., 15–25) — pre-register.

---

## Tier 4 — Cadence: weekly → on-demand (+ future dropdown)

**What it touches**
- Cron `ac0cc4442cb4` (held/dormant), `run_weekly.sh`, `~/.config/bev-trend-monitor/scripts`
  shim, `WEEK_START` Wednesday semantics, `weekly_run.py` invocation.
- Report D59 gate (`has_capture(week)`) — keyed on "a real capture exists for
  the tag" — **works unchanged** for on-demand tags.

**Downstream impact**
- No code redesign: on-demand = run `weekly_run.py <tag>` when the user decides
  (tag semantics per run; D58 guard: real capture tags never `-verify`-style).
  The cadence *dropdown* (weekly/monthly/on-demand) is explicitly deferred —
  note in spec/DECISIONS only, no UI.
- Submission narrative gains an honest MVP shape: demonstrated on-demand
  capture, cadence options listed as future work.
- D44 (Wednesday cadence) marked superseded in DECISIONS; AGENTS.md runbook
  updated to reflect manual invocation.

**Decision needed:** none blocking; confirm cron retirement (dormant → removed
with record).

---

## Tier 5 — MVP surface (reports, UI, suites)

- Reports: batch `__batch__` row per captured tag; bounded trend set → cleaner
  report, fewer entities, unchanged bar-manager voice + gates (D57–D63 stack
  intact). `reports` table is currently empty — no migration debt.
- UI (`app.py`): Flags / Novel candidates / Trend report already exist;
  heat-map pane remains tabled (per prior user call). MVP = existing panes +
  on-demand capture + bounded trends; per-tone raw-data display already a spec
  expectation for the UI pass.
- Suites: synthetic 35/35 + menu-path ALL PASS must re-verify post-changes;
  the bounded-set re-point is the only expected edit (verify, don't assume).

---

## Tier 6 — Docs / record / hygiene

- DECISIONS.md: D68 entry (this assessment + the decisions taken below).
- Spec (`docs/updated_spec11.12.md`): amend cadence (on-demand + future
  dropdown), bounded watched-trend count + 4-path intake, alias dismissal
  (canonical matching), removal-with-retention (spec §6 lifecycle gains a
  "retired" state or a documented removal path).
- AGENTS.md: runbook one-liners + novelty-flow step 3 gains the LLM elevation
  line; `weekly_run.py` wording → on-demand.
- `secret_sweep.py` still runs before any push (standing gate).

---

## Decision checklist (pre-implementation)

| # | Decision | Recommendation |
|---|---|---|
| 1 | Bounded trend count N | Pre-register (e.g., 10–15); cap enforced in ingest token list |
| 2 | Alias dismissal semantics | Stop-using (retain data as archive); canonical matching only |
| 3 | Calibration re-derivation | Once, pre-registered, before first on-demand capture; floors rec'd canonical-only |
| 4 | LLM elevation K | Pre-register 15–25 un-reviewed candidates per capture |
| 5 | 1,220-token backlog disposition | Archive (bulk mark reviewed-archived) or leave; recommend archive for queue hygiene |
| 6 | Retire migration shape | Soft `retired_at` + active-only `entities()` filter |
| 7 | Cron retirement | Dormant → removed, recorded in DECISIONS |
| 8 | MVP UI scope | Existing panes only; heat-map stays tabled |

---

*Assessment grounded in live schema + store counts (entities 25, evidence 121,
sightings 1,189, novel_tokens 1,220, reports 0, menu_bodies 52). Nothing in this
document is implemented; implementation begins only after review.*
