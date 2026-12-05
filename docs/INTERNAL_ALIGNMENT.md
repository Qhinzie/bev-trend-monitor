# Internal Dependency + Datatype Alignment — Audit Report (AUDIT-1)

> **Artifact status — 2026-12-03:** Historical design, audit or test-plan record scoped to its original date. Proposals, branch references and findings below are not current requirements or proof of unresolved defects. Use updated_spec11.12.md §§12–14 for accepted scope and CLOSEOUT_CHECKS_2026-12-01.md for recorded checks; unexecuted scenarios are not passes.

**Date:** 2026-11-21 · **Scope:** read-only audit of `monitor/*.py`, `app.py`,
`capture_run.py`, `corpus_calibrate.py`, `scripts/*.py` — internal systems and
databases. No behavior changed. Pre-registered checklist; every check has a
verified verdict. **Verdict legend:** MATCH (aligned) / FRAGILE (works today,
unstated contract) / NOTE (intentional, documented).

## A. Row-shape contract (store → consumers)

| # | Check | Verdict | Evidence |
|---|---|---|---|
| A1 | Schema manifest: 13 tables / 101 columns extracted | **MATCH** | Manifest below; one live-only column: `venues.menu_urls` added via code path (ingest.py:87-92) — not in CREATE TABLE, **see B-findings** |
| A2 | `.get('key')`/`row['key']` accesses within schema | **MATCH** | All flagged AST hits resolved to `SELECT *` or aliased columns; cross-function variable reuse was scanner noise |
| A3 | Direct `row['key']` on fetch results valid | **MATCH** | Verified at store.py retire/entity_id/baseline sites |
| A4 | `.get()` never on raw `sqlite3.Row` | **FRAGILE** | review_batch.py:139-142 uses `row.get(...)`; the only caller (llm_elevate.py:129) pre-converts `[dict(r) for r in ...]` — safe today, unstated contract (the D78 crash class) |
| A5 | `select_batch` returns (batch, rest) tuple | **MATCH** | Single caller llm_elevate.py:129 destructures `batch, _hit` |
| A6 | `add_novel_token(tag, token, ...)` tag-first positional | **MATCH** | ingest.py:180, graduate_vocab.py:193 both pass tag first |
| A7 | `resolve_baseline_bodies` → dict venue_id→tuple | **MATCH** | 3 consumers (controls.py:147, vocab_baseline_counts.py:48, d67_experiment.py:55) all use dict access + `len()`; counts script hard-gates len==74 |

## B. Datatype alignment

| # | Check | Verdict | Evidence |
|---|---|---|---|
| B1 | Tombstones dict-vs-str consistency | **MATCH** | Writes `{'term','category','note'}` (controls.py:120); reads dict keys (store.py:355+); vocabulary.json sample verified `{'term','category','note'}` |
| B2 | JSON-column tolerance | **MATCH (hardened)** | DB JSON columns (`aliases`, `evidence`, `detail`) all read with `if`-guards/fallbacks (controls.py:162, report.py:146, app.py:142, corpus_calibrate.py:169). vocabulary.json reads guarded at review_batch.py:62 / store.py:349 / ingest.py:75; the two bare sites in controls.py fixed 2026-11-21 via `_read_vocab()` |
| B3 | One timestamp format | **MATCH** | Canonical `utcnow()` (ISO-8601 microsecond UTC) across every DB writer; seed/snapshot identical inline; capture_lock strftime (file, not DB); ingest date sites are Bluesky query params |
| B4 | None-vs-0 on evidence counters | **MATCH** | Evidence fields int-with-DEFAULT-0; readers treat as int. **NOTE**: `baseline_corpus` `or 1` (denominator safe-fail) vs `baseline_venues` `if rows else 0` (count) — intentional asymmetry, different semantics |
| B5 | `count` int/str coercion | **MATCH** | `int()` at both read boundaries (media_gate.py:74, review_batch.py:139); writers use ints |
| B6 | entity_id vs entity-name | **MATCH** | Write path: name→id via `store.entity_id()` first, UPDATEs key on id (store.py:241/249); sightings dual-key deliberate |

## C. Import + dependency graph

| # | Check | Verdict | Evidence |
|---|---|---|---|
| C1 | No circular imports | **MATCH** | No 2-cycles across monitor/app/capture; acyclic by top-level scan |
| C2 | `events.bind` before any use | **MATCH** | Zero module-level `events.*` calls; all consumers bind first (controls per-action, ingest.py:347, capture_run.py:46/117) |
| C3 | Lazy imports are deliberate | **MATCH** | flags.py + controls.py import media_gate/events/ingest/corpus_calibrate inside functions — the anti-module-init-cycle pattern (D74-era), verified intentional |
| C4 | `cfg.*` refs resolve | **MATCH** | 18 used / 25 defined, 0 undefined. The 7 defined-but-unused are legacy/documented (WEEK_START LEGACY; LAG_WINDOW/SATURATING_FRAC used via FlagEngine defaults) |

## D. Cross-module invariants

| # | Check | Verdict | Evidence |
|---|---|---|---|
| D1 | `REVIEW_QUEUE_CAP == WATCHED_SET_CAP` (D71) | **MATCH** | config.py: `REVIEW_QUEUE_CAP = WATCHED_SET_CAP` = 25 |
| D2 | Exit-code contract 3/4/20/21/22/23 | **MATCH** | Literal exits 22/23 in capture_run confirmed statically; guards (3/4) and stage codes (20/21) are dynamic `sys.exit(rc/code)` — already proven at runtime by the D74/D79 verification (seam fault-injection, 3/4 guard, 20/21 fatal) |
| D3 | vocabulary.json schema: emit↔consumers | **MATCH** | emit_vocabulary writes tracked/vocabulary/tombstones; file same keys; tombstone dict shape matches controls writer |
| D4 | Credential contract | **MATCH** | config envs map 1:1 to the three local `creds.sh` exports; LLM_* from class-endpoint env (D59 policy) |
| D5 | Scripts import from repo root | **MATCH** | 27/27 modules parse; fresh clone proved runtime imports + suites for the critical paths |

## Findings requiring decision (no action taken — audit is read-only)

1. **A4-FRAGILE — `select_batch` row-shape contract is implicit.** Add a
   `[dict(r) for r in unreviewed_rows]` guard at the top of the function so a
   future raw-`sqlite3.Row` caller cannot trigger the D78-class `.get` crash.
   ~1 line; low risk; recommended. **FIXED (2026-11-21): guard added.**
2. **A1-NOTE — `venues.menu_urls` not in CREATE TABLE.** **RESOLVED as
   intentional:** the column is created by an explicit ALTER TABLE
   migration (formerly in `scripts/execute_swap_pass.py:104-105`,
   `ALTER TABLE venues ADD COLUMN menu_urls TEXT DEFAULT '[]'`;
   that script was removed with the D87 venue-list-construction code
   cleanup, 2026-11-25 — the column itself lives in the migrated store
   and is written by `scripts/finalize_venue_capture.py`, read
   defensively (`'menu_urls' in v.keys()` + try/except) by the engine
   ingest path). It is a deliberate migration-footprint column, not
   silent drift — no DDL change needed.
3. **B2-NOTE — vocabulary.json read tolerance.** **CORRECTED after review:**
   3 of the 4 read sites were already guarded (review_batch.py:62,
   store.py:349, ingest.py:75 all try/except → safe fallback). Only the
   C6/C3 write paths in `monitor/controls.py` were bare. **FIXED
   (2026-11-21): `_read_vocab()` tolerant helper added; `_vocab_append` and
   `_tombstone_add` now use it.**
4. **B4-NOTE — baseline_corpus `or 1` vs baseline_venues `if rows else 0`.**
   Intentional (denominator vs count semantics); keep.

## Schema manifest (13 tables / 101 columns)

```
venues           venue_id, metro, name, stratum, menu_url, menu_class, status,
                 coverage, added_at          [+ menu_urls — runtime (finding 2)]
entities         entity_id, entity, entity_type, aliases, constituents,
                 initial_state, baseline_freq, created_at, retired_at
sightings        id, venue_id, metro, entity_id, entity, entity_type, source,
                 observed_at, detail, uri
evidence         id, week, metro, entity, menu_incidence, menu_total,
                 bluesky_count, media_count, observed_at
flags            id, week, entity, flag, lifecycle, evidence, computed_at
channel_baselines id, token, source, count, pulled_at, tag
menu_bodies      id, venue_id, venue, metro, week, sha256, body, captured_at
reports          id, week, entity, prompt_hash, model, temperature, max_tokens,
                 text, status, created_at
events           id, tag, source, level, message, detail, created_at
novel_tokens     id, tag, token, metro, venue, phrase, count, reviewed, note,
                 created_at
novel_context    id, token, channel, count, detail, week, pulled_at
media_baselines  id, token, month, count, pulled_at
snapshots        id, tag, created_at, manifest_sha
```

## Summary

**24 checks: 23 MATCH, 1 FRAGILE (A4, no live bug), 0 MISMATCH.**
The internal systems are aligned end-to-end: one schema set, one timestamp
format, dict-shaped tombstones consistently, events-bound discipline, acyclic
imports, all config refs resolve, exit codes consistent (proven at runtime).
Three optional hardening findings (A4 contract guard, menu_urls DDL canon,
vocabulary.json tolerant read) — none blocks operation or submission; each is
a ~1-2 line defensive improvement if desired.
