"""monitor/config.py — runtime configuration & credentials (env-only).

All credentials live in the environment (sourced from ~/.config/bev-trend-monitor/*creds.sh),
never in files. Course-provided LLM endpoint (class endpoints) handled here.
"""
import os, json, pathlib, datetime

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / 'data'
STORE_PATH = DATA_DIR / 'monitor.db'
SNAPSHOT_DIR = DATA_DIR / 'snapshots'
WEEK_START = datetime.time(hour=4, minute=0)  # LEGACY (D69): the old scheduled weekly anchor
                                             # (WEDNESDAYS 04:00, aligned with the 2026-11-18
                                             # full-24 channel pull). Cadence is ON-DEMAND since
                                             # D69 — this constant is retained only so historical
                                             # logs/tags remain interpretable; nothing schedules
                                             # against it (cron paused). Do not reintroduce a
                                             # schedule without a D-entry.

# Credentials (env-only)
PLACES_KEY = os.environ.get('GOOGLE_PLACES_API_KEY', '')
BSKY_IDENTIFIER = os.environ.get('BLUESKY_IDENTIFIER', '')
BSKY_APP_PASSWORD = os.environ.get('BLUESKY_APP_PASSWORD', '')
MEDIACLOUD_TOKEN = os.environ.get('MEDIACLOUD_API_TOKEN', '')

# Course LLM endpoints (class-endpoints skill: dobolyi.com)
LLM_BASE_URL = os.environ.get('LLM_BASE_URL', 'http://dobolyi.com')
LLM_APP_KEY = os.environ.get('LLM_API_KEY', '')  # class key: env-only, never a code default (T7; see .env.example)
LLM_PORT = int(os.environ.get('LLM_PORT', '9001'))       # basic LLM tasks (Qwen3.6-35B)
EMBED_PORT = int(os.environ.get('LLM_EMBED_PORT', '9002'))
LLM_MODEL = os.environ.get('LLM_MODEL', 'cyankiwi/Qwen3.6-35B-A3B-AWQ-4bit')
LLM_TEMPERATURE = float(os.environ.get('LLM_TEMPERATURE', '0.6'))  # report prose; 0.4=peaked/static, 0.6 trialed 2026-11-30 for organic variation
# D57/D61: low default keeps evidence faithful; 0.4 gives the synthesis
# report modest interpretive latitude (user sees raw per-tone data in UI,
# so the report's value is interpretation — D61 raised from 0.2).

# Fixed parameters (pre-registered — spec §5)
# NOTE (D69): the old WEEKLY_TOKENS cap was removed — the bounded watched
# count IS the promotion gate + active-only entities() filter (DECISIONS
# D66/D69; ingest.py and baseline_channels.py iterate store.entities()
# with NO slice). Any future slicing would silently drop entity 24+.
NOVEL_CONTEXT_K = 10         # top-K unreviewed novel candidates for channel context (per capture)
REVIEW_BATCH_K = 15          # D69: bounded review batch — candidates per capture floated to LLM elevation + human review
REVIEW_BATCH_M = 5           # D69: no-hit floor — at least M of K guaranteed to the no-alias-hit (novel) pool
# D71-hardening (2026-11-21). The two bounds are PARALLEL by construction:
# the review queue may hold at most one full watched set's worth of
# unreviewed candidates (WATCHED_SET_CAP), so the pipeline can never
# accumulate more pending candidates than it is allowed to watch. Cap = 25:
# 25 trends actively monitored -> at most 25 unreviewed candidates.
WATCHED_SET_CAP = 25         # D69 declared ceiling: bounded watched-trend set
                             # (enforced by the human promotion gate, not a slice)
REVIEW_QUEUE_CAP = WATCHED_SET_CAP  # parallel: queue <= watched set by construction
# When the queue is at cap, new radar floats are REFUSED and the UI renders a
# queue-full error (distinct surface from the events log — the log still gets
# the entry). Human review (promote/dismiss) drains the queue.
CAPTURE_MIN_TOKENS = 1       # D71-hardening (2026-11-21): a capture with FEWER active watched tokens
                             # than this is REFUSED (pre-capture guard); the UI renders an error at
                             # attempt time, distinct from the events log entry.
LAG_WINDOW_WEEKS = 8         # assumed inter-metro lag (forward-calibrated)
HITS_BREW_MIN = 5            # E18 (2026-11-29): was 2 — a 2→4 post baseline
                             # fired emerging:bluesky on measurement noise.
                             # Absolute floor for any channel delta verdict:
                             # the CURRENT window must reach 5+ to flag.
SATURATING_FRAC = 0.5        # >=50% of metro corpus

# Alias calibration substrate (from Stage-1 token-sanity pass → docs)
ALIAS_FILE = PROJECT_ROOT / 'data' / 'aliases.json'


def load_aliases():
    if ALIAS_FILE.exists():
        return json.loads(ALIAS_FILE.read_text())
    return {}

def save_aliases(aliases):
    ALIAS_FILE.parent.mkdir(parents=True, exist_ok=True)
    ALIAS_FILE.write_text(json.dumps(aliases, indent=2))


def ensure_dirs():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
