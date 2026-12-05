# FastAPI build — pending changes to submission-facing artifacts

> **Artifact status — 2026-12-03:** Historical migration checklist. The shipped UI is FastAPI (`api_server.py` and `assets/app.html`), integrated into main. Older pending statuses, branch names and deadline estimates below are historical, not the current release checklist.

**Status log (2026-11-24).** The FastAPI build (mockup-as-app) is
**APPROVED** by the back-end lead to live on its own branch (`fastapi-embed`) and be
pushed. The Gradio-style build branch (`ui-integration`) is NOT yet
deprecated — that remains an explicit the back-end lead decision. The items below are
the submission-facing changes the FastAPI switch requires; they are
logged here as PENDING so nothing drifts between now and submission
(2026-12-05). Each stays open until its checkbox is ticked with
evidence.

---

## P-1. `requirements.txt` — framework dependency swap — DONE (2026-11-25)

- **What:** replace `gradio>=4.0` with `fastapi` + `uvicorn` (both
  already present in the venv). Keep `mediacloud`, `pypdf`, `pytest`.
- **Verified:** no suite imports Gradio — `scripts/synth/*`,
  `scripts/menu_path_validation.py`, `monitor/*` are all Gradio-free;
  only `app.py` (the deprecated Gradio UI) imports it.
- **Gate:** only when/if `ui-integration` is deprecated (keep `gradio`
  listed while both builds exist). **Gate PASSED (the back-end lead, 2026-11-25,
  P-7 deprecation).** Applies the swap: `gradio>=4.0` → `fastapi`,
  `uvicorn`.
- [x] DONE (2026-11-25)

## P-2. `AGENTS.md` runbook + prebuilt-store line

- **What:** `.venv/bin/python app.py   # Gradio UI` becomes
  `.venv/bin/python api_server.py` (serves `http://127.0.0.1:7861`).
  The sentence *"run `app.py` and the monitor is operational"* (prebuilt
  store note) must point at the new entrypoint.
- **Why:** a grader following a stale runbook is exactly the failure
  AUDIT-3's fresh-clone boot exists to catch.
- [ ] DONE

## P-3. Doc references that name the framework

- `docs/SYSTEM_AT_A_GLANCE.md` §8: "Gradio dashboard" → FastAPI
  description.
- `docs/UI_OUTPUT_CONTRACT.md`: pointers to `app.py` as "current" →
  `api_server.py` (the contract rules are UI-agnostic by design and
  survive unchanged; only the pointer updates).
- `docs/updated_spec11.12.md` line 161: spec's letter says "dashboard
  MVP (Streamlit or Gradio)". The submission narrative must name the
  FastAPI build explicitly so the swap reads as a chosen substitution.
- [ ] DONE

## P-4. AUDIT-3 post-hoc — grader-path boot

- **What:** AUDIT-3's "fresh clone + prebuilt store + fresh-clone boot"
  runs against `api_server.py` (port 7861), and the §5e re-verification
  applies to the FastAPI page, not the deprecated Gradio build.
- **Status (2026-11-25):** AUDIT-3's **grader-path boot (Path (a)) is
  DEFERRED to the testing lead's scoped regime** — TESTING_PLAN §6 "Grader's-path
  audit" (README-only fresh clone, D83 store, browser matrix, secrets,
  team review; due Nov 30) covers exactly the same ground. Per the back-end lead's
  instruction ("complete Audit 3, path a; unless that falls under
  the testing lead's scoped testing regime"), the duplicate run is not executed.
  The non-overlapping AUDIT-3 passes (1–4 AUDIT-2 closure, §5e
  re-verify, behavioral contracts, translation-drift, visual, report)
  remain available on request.
- [x] DONE (deferred to the testing lead's regime — noted 2026-11-25)

## P-5. Fresh-clone submission snapshot

- **What:** `~/Downloads/bev-trend-monitor-fresh` sits on
  `orchestration-error-system` and does NOT carry `fastapi-embed`'s
  commits. Before submission, the build must be merged into whatever
  branch becomes the submission artifact (merge decision stays with
  the back-end lead — PRs #1–#3 still parked).
- [ ] DONE

## P-6. Assets in repo — attribution note

- **What:** `assets/app.html` is a forked copy of the UI lead's mockup (his
  original remains untouched design reference, per ownership ruling).
  A short ownership/attribution line should name this in the docs so the
  fork's provenance is unambiguous.
- [ ] DONE

## P-7. `ui-integration` deprecation — DONE (the back-end lead ruling 2026-11-25)

- **What:** the Gradio-style build branch is carried, not deleted, until
  the back-end lead explicitly says deprecated. P-1's requirements swap is gated on
  this.
- **Status:** **DEPRECATED (the back-end lead, 2026-11-25).** Pre-deprecation audit
  verified the branch carries NOTHING not already in `astra_pass`: all
  13 commits are ancestors of the current tree (merge-base == branch
  tip == `86f5179`), zero files exist on `ui-integration` that are
  absent from `astra_pass`, and every engine feature it introduced
  (D88 capture_guard exit 5/6/7, capture_status aggregation,
  capture_weeks_ordered / prior_capture_week, stage-boundary events)
  is verified present in the shipped code. Only the Gradio UI **shell**
  was superseded — by the FastAPI build (`fastapi-embed` + `astra_pass`).
  The branch is retained as history, not maintained.
- [x] DONE (2026-11-25)

---

**Guard rails:**
- No task freeze is authorized (the back-end lead, standing).
- Pending ≠ abandoned: each item is pre-registered here so AUDIT-3 can
  check them off mechanically.
- Pushes to other branches still require the back-end lead's standing affirmation.
