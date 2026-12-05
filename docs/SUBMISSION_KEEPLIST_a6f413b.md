# Submission keep-list and preservation check (issue #21 step 4)

Prepared by the QA lead, 2026-12-02. Checked against `main` at `a6f413b` (after the approved integration merges). Every check below was read-only on a scratch export of `main`. Nothing in the repository was changed.

## Critical artifacts

These checksums record the pre-cleanup state at `a6f413b`. The three accepted December 1 checkpoint files must remain byte-identical. Cleanup must also preserve the operational database, aliases, vocabulary and supporting data; later accepted captures or review decisions may update operational files, with refreshed checksums. Documentation may change through reviewed corrections, including the evaluator setup update in PR #24.

| Artifact | Path | Bytes | SHA-256 |
|---|---|---|---|
| Operational database | `data/monitor.db` | 42,856,448 | `d889431c5a911be87317454a28dcd7cf7052d2d8ff34985f0b7c4bd87bd6c3d9` |
| Aliases | `data/aliases.json` | 1,594 | `65b0b6b27b4f58d774104062e57a78612cd333d4ad27ad47eb1c0dbdb8c02386` |
| Frozen checkpoint store | `data/snapshots/store_2026-12-01T21-55-48-077371Z.db` | 42,844,160 | `94b92fc36472e4262c3a43b6bbfe07952587ee15984930c1c6e43b5b9c4e0cca` |
| Frozen checkpoint evidence | `data/snapshots/evidence_2026-12-01T21-55-48-077371Z.jsonl` | 58,949 | `553501f8a2b0bc0df63ce835ec6cea938e6f72fa4135bc7e1ddfe9b3531e99e4` |
| Frozen checkpoint manifest | `data/snapshots/manifest_2026-12-01T21-55-48-077371Z.json` | 357 | `2debff0ea31014ad3b94dbd8dfc2183cd514b22d5c1c462571ede0c3fcaef24a` |
| Vocabulary | `scripts/vocabulary.json` | 203,354 | `2dea08a3dafd1b4ddc922d7ad241bc80900bbd3c19042ae7479b608945f453a1` |
| Vocabulary baseline | `scripts/vocab_baseline.json` | 17,399 | `4831d51143f8cef65909a03473aa3113b13baa44537130b94c2ab2999b792f45` |
| Venue panel freeze | `corpus_seed/clean/roster_freeze_d65.csv` | 8,157 | `f81209c7e31d0ede436151a5c7733b9f5343d29c5feb75fb20bf183dbda3c15e` |
| Baseline manifest | `corpus_seed/clean/baseline_manifest.csv` | 19,674 | `b7847b14fe07b21bc0a226971ad535a0bdbe0c229c775df9234f0b78dc0c0ebe` |
| Evaluator setup | `docs/EVALUATOR_SETUP.txt` | 10,715 | `f882ab89bf4a2c01435a6e731f489a55bd7ba7769a5de44cd20ff000c7dac36d` |
| Sources | `SOURCES.md` | 9,862 | `e20a63cfc2867d0168407c219f9cd006839085f0fdf19184fa9c912a64667abc` |

The full per-file list (241 files with path, bytes, SHA-256 and git blob) is in the companion `docs/submission_keeplist_a6f413b.csv` (CSV SHA-256 `a1e5f5e6f7be30bf2b2e9399e2b61654ce3b0754578c3766f2daca5eb83e8b51`).

## Keep-list by category

| Category | Files | Size | What it covers |
|---|---|---|---|
| Application | 33 | 0.4 MB | `api_server.py`, `app.py`, `capture_run.py`, `monitor/`, `assets/`, `requirements.txt`, `.github/`, `.env.example` (placeholders only), `.gitignore` |
| Operational data | 2 | 42.9 MB | `data/monitor.db`, `data/aliases.json` |
| Frozen checkpoint | 3 | 42.9 MB | the approved capture's store, evidence and manifest |
| Supporting data | 18 | 0.4 MB | vocabulary, vocabulary baseline, `corpus_seed/clean/` panel, rosters and baseline references |
| Documentation | 31 | 0.6 MB | README, SOURCES, AGENTS, spec, decisions, evaluator setup, acceptance, testing plan, flowchart and other `docs/` files |
| Historical evidence | 85 | 2.5 MB | `docs/diagnostics/`, report experiments, backtest summaries |
| Tooling | 69 | 0.7 MB | historical and validation scripts, `scripts/synth/` test suites |
| **Total kept** | **241** | **~90 MB** | |

## Planned removal (not in the keep-list)

| Set | Files | Size | Fingerprint |
|---|---|---|---|
| `backtest/supply_captures_raw/*.html` raw Wayback pages | 805 | 304 MB | git tree `4b5362095a27c66fb70c441ab3abcace70b71d73` at `a6f413b` |

The fingerprint identifies the original directory, including the retained `manifest.csv`. The manifest is included in the keep-list and must survive cleanup unchanged.

Per the back-end lead's decision on issue #21. These pages stay in Git history, so they can be recovered from any earlier commit or from the 2026-12-02 backup bundle.

## Verification results

| Check | Result |
|---|---|
| Keep-list checksums computed twice, independently | ✅ a scratch `git archive` export and a separate download of every file from GitHub at `a6f413b` produced byte-identical CSVs, and every git blob ID matches the tree |
| Checkpoint store matches its manifest's `store_sha256` | ✅ `94b92fc3…0cca` matches |
| SQLite `integrity_check` on `data/monitor.db` | ✅ ok |
| SQLite `integrity_check` on the checkpoint store | ✅ ok |
| Approved capture present in the operational database | ✅ tag `2026-12-01T21-55-48-077371Z`, 150 evidence rows plus 121 baseline rows |
| Capture run record | ✅ status Partial (exit 22, "incomplete menu coverage"), published, snapshot saved |
| Flags and report | ✅ 5 flags, 1 batch report (status ok, 5,423 characters) |
| Venue roster | ✅ 74 active (plus 38 removed and 10 swapped as historical records), 25 tracked drinks |
| Review queue | ✅ empty, all 703 rows reviewed (619 distinct terms) |

## Operational database vs frozen checkpoint

The two databases are meant to differ, because the operational one also records the queue review done after the capture. Table by table they match except for these expected differences.

| Table | Same? | Why it differs |
|---|---|---|
| evidence, flags, reports, sightings, venues, entities, menu reads and bodies, channel and media baselines, novel context, capture runs | ✅ identical | nothing changed after capture |
| `novel_tokens` | differs | the 49 queue rows (25 distinct terms) pending at capture time were reviewed afterward |
| `events` | differs | 27 later events, the capture's final two status events (logged after the snapshot froze) plus 25 review decisions (17 dismissals, 8 vocabulary adds) |
| `snapshots` | differs | the operational copy records the checkpoint's manifest hash |
| `sqlite_sequence` | differs | ID counters follow the extra events |

The 8 vocabulary adds (weller special reserve, vanilla, taylor small batch, small batch, single barrel, served frozen, served carbonated, buffalo trace) are all present in `scripts/vocabulary.json`, so the database and the vocabulary file agree.

## Items found for step 5 cleanup

- `docs/EVALUATOR_SETUP.txt` still says "Submission candidate PR18, fix/mvp-capture-integrity". It should point to `main` now that `main` is the submission branch.
- `docs/MERGE_PLAN.txt` doesn't yet include the December 2 addendum (it was posted on issue #21 instead).
- The raw-page removal needs the README, spec and AGENTS references updated, per the back-end lead's note.

## How to re-check after cleanup

Recompute SHA-256 for every path in the companion CSV on the cleaned tree. The only removed paths should be the 805 HTML pages under `backtest/supply_captures_raw/`; retain its `manifest.csv` byte-identically. The CSV is a baseline comparison against `a6f413b`, not a claim that every file is immutable.

PR #24 intentionally changes nine retained files: `AGENTS.md`, `README.md`, `docs/DECISIONS.md`, `docs/EVALUATOR_SETUP.txt`, `docs/MERGE_PLAN.txt`, `docs/updated_spec11.12.md`, `backtest/FROZEN_EVIDENCE_VERIFICATION.md`, `scripts/freeze_supply_evidence.py` and `scripts/verify_frozen_evidence.py`. Review those differences separately; the two script changes are docstring-only. Every other listed file must match through this cleanup. This preservation report and its CSV are new records added after `a6f413b`, so they are not included in their own baseline inventory.

Friday's accepted capture may update the operational database, vocabulary or aliases and add a new checkpoint. Record the accepted changes and generate a new, dated final-release inventory, including the retained manifest and newly added submission records. Preserve the original December 1 checkpoint files unchanged. No capture or later review action is authorized merely by this checklist.

portfolio_note: Redacted copy: third-party keys and contact emails from scraped venue pages removed; checksum differs from the course submission.
