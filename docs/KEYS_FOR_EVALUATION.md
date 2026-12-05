# API keys for evaluation — professor handoff (EXCEPTION to repo hygiene)

**Authoritative setup process and required inputs:** [EVALUATOR_SETUP.txt](EVALUATOR_SETUP.txt).
The owner supplies a completed private copy with new Bluesky/Media Cloud credentials
and the course key alongside the submission. Use its runtime setup steps; this
page is supplementary provider background, not a requirement to rebuild the corpus.
Provider quota figures below are historical notes, not guaranteed current limits.

**Status: defined contract. Real keys are NOT in this repository.**

The project owner has made an explicit exception to the usual secrets posture:
for THIS project, the API keys are offered to the professor for evaluation.
The keys themselves are delivered outside the repo (secure channel); this file
documents what exists, what each key unlocks, its limits, and how a grader can
use them to re-run the pipeline or query the channels.

## Keys (values withheld — delivered separately)

| Key | Provider service | Scope of access | Limits (documented) |
|---|---|---|---|
| `GOOGLE_PLACES_API_KEY` | Google Cloud Places API (New) | Venue gating & site discovery (corpus build Stages 2/4/5) | Free tier: ~5,000 Text Search calls/month; key restricted to Places API only |
| `BLUESKY_APP_PASSWORD` (+ identifier `YOUR_BLUESKY_ACCOUNT_HANDLE`) | Bluesky public API | Read-only `searchPosts` / author feeds for the trend-monitor corpus tokens | Session create 30/5min, 300/day; app-password usage is self-service terms-compliant (reads) |
| `MEDIACLOUD_API_TOKEN` | Media Cloud (NU/UMass/MEAG) | Full-text news search: exact-phrase drink-name counts + story evidence | ~4,000 API requests/week default; 2 req/min on search endpoints |
| `LLM_API_KEY` (+ `LLM_BASE_URL`/`LLM_PORT`, default `http://dobolyi.com:9001`) | Course LLM endpoint (Qwen class server) | LLM trend-report prose + candidate elevation-classification gate | Class-shared key issued in the course; env-only, **no code default** (T7) |

All are free-tier/self-service accounts created for this project
(Bluesky + Media Cloud), restricted to the single API (Places), or the
course-issued class LLM key.

## How a grader uses them

1. **Re-run the venue corpus** — copy `.env.example` values into the runtime
   env (see README runbook); the corpus scripts only need
   `GOOGLE_PLACES_API_KEY`.
2. **Query the attention channels** — Bluesky:
   `curl -X POST https://bsky.social/xrpc/com.atproto.server.createSession -d
   '{"identifier": "...", "password": "..."}'` then `app.bsky.feed.searchPosts`
   on `espresso martini`, `amaro`, `fat-wash`. Media Cloud: `pip install
   mediacloud`; `SearchApi(token).story_list('"espresso martini"', ...)`
   (see `docs/STAGE1_RESULTS.md` for the verified queries).
3. **No UI/console access** is implied by any key — API-only.

## Terms & compliance posture (why this exception is safe)

- **Places**: key restricted to the Places API; the build stores only place IDs
  + verdicts (Google attribute payload never cached — the corpus is compliant
  with Places caching terms by design).
- **Bluesky**: reads only (no automated writes); dedicated project account;
  bounded probes (~100/page), no census abuse.
- **Media Cloud**: academic-research platform; the project is coursework —
  squarely its intended use; outputs (counts/time series) are reusable per its
  ToU §2.2; cites, never redistributes article text.
- **Repo hygiene preserved**: no secret *values* are committed; the exception is
  documented here, and `.env`/creds files remain untracked.

## Rotation / revocation

On project close (or if the professor declines), all three keys should be
rotated or the accounts closed: Places key delete in Cloud Console; Bluesky app
password revoke in settings; Media Cloud token rotate on the profile page.
