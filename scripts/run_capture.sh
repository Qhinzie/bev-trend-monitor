#!/usr/bin/env bash
# scripts/run_capture.sh — one-shot ON-DEMAND capture wrapper (D69/D71).
#
# D69 deprecated the scheduled weekly cadence (cron ac0cc4442cb4 paused).
# A capture is triggered by the operator with ANY chosen tag (no week sequence
# — D71: tags are set as we work):
#   scripts/run_capture.sh 2026-11-25
#   scripts/run_capture.sh run-3
#
# Sources credentials (env-only contract), runs the full capture pipeline
# (menus + channels + evidence + flags + media gate + novel context +
# dated snapshot), logs to data/logs/. Exit codes: 0 ok, 1 pipeline fail.
set -euo pipefail

# T10 (2026-11-26, Fresh-Clone Review): derive the project root from the
# script's own location instead of a hardcoded macOS path — a fresh checkout
# (or Windows/WSL grader) no longer fails immediately.
PROJECT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT"

if [ $# -lt 1 ]; then
  echo "usage: scripts/run_capture.sh <tag> [--reports]   (ANY label: 2026-11-25, run-3, ...)" >&2
  exit 2
fi
TAG="$1"
REPORTS=""
[ "${2:-}" = "--reports" ] && REPORTS="--reports"

# 1. credentials (env-only; never printed)
for f in ~/.config/bev-trend-monitor/bluesky_creds.sh ~/.config/bev-trend-monitor/mediacloud_creds.sh; do
  if [ -f "$f" ]; then set -a; source "$f"; set +a; fi
done

# 2. run the pipeline (menus + channels + evidence + flags + media gate +
#    novel context + dated snapshot). Reports off by default (LLM cost gated
#    separately); enable explicitly when a report is wanted.
LOG_DIR="$PROJECT/data/logs"
mkdir -p "$LOG_DIR"
TS=$(date +%Y%m%d_%H%M)
LOG="$LOG_DIR/${TAG}_${TS}.log"

echo "[run_capture] tag=$TAG started $(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee "$LOG"
if "$PROJECT/.venv/bin/python" "$PROJECT/capture_run.py" "$TAG" $REPORTS >>"$LOG" 2>&1; then
  echo "[run_capture] $TAG OK — exit 0" | tee -a "$LOG"
  tail -5 "$LOG"
  exit 0
else
  RC=$?
  echo "[run_capture] $TAG FAILED — exit $RC" | tee -a "$LOG"
  tail -30 "$LOG"
  exit "$RC"
fi
