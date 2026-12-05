"""scripts/add_monitor_token.py — D66: manually add a token to the monitored
set for evaluation on subsequent captures (on-demand cadence, D69).

This script is a thin CLI wrapper over `monitor.controls.add_token` (the
single source of truth — the Gradio UI calls the same function, so CLI and
UI can never drift).

Why this exists (design decision, D66):
  The channel gates (media/bluesky) only query tokens already in the entities
  table, so something an operator knows about but the pipeline has not seen —
  "I heard about this thing" — can never be noticed by the tool on its own.
  This script is the EXTERNAL-KNOWLEDGE INTAKE path: it turns "I heard about
  this thing" into a data-driven picture across all channels on the next
  capture(s). Distinct from radar promotion: the source is human knowledge,
  not menu discovery — the evidence trail records that provenance.

Usage:
  ./.venv/bin/python scripts/add_monitor_token.py "hugo spritz" --aliases "hugo,spritz" --note "client mention"
  ./.venv/bin/python scripts/add_monitor_token.py "hugo spritz" --no-media-backfill --no-bluesky-baseline
"""
import sys, argparse, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import monitor.config as cfg; cfg.ensure_dirs()
from monitor.controls import add_token


def main():
    ap = argparse.ArgumentParser(description='Add a token to the monitored set (D66 external-knowledge intake)')
    ap.add_argument('canonical', help='canonical entity name, e.g. "hugo spritz"')
    ap.add_argument('--aliases', default='', help='comma-separated alias variants')
    ap.add_argument('--type', default='product', dest='entity_type')
    ap.add_argument('--initial-state', default='novel', choices=['novel', 'established'])
    ap.add_argument('--baseline-freq', type=float, default=None)
    ap.add_argument('--note', default='', help='why this token is being added (audit trail; pre-registration)')
    ap.add_argument('--no-media-backfill', action='store_true')
    ap.add_argument('--no-bluesky-baseline', action='store_true')
    args = ap.parse_args()

    ok, msg = add_token(
        args.canonical,
        aliases=args.aliases,
        entity_type=args.entity_type,
        note=args.note,
        initial_state=args.initial_state,
        baseline_freq=args.baseline_freq,
        media_backfill=not args.no_media_backfill,
        bluesky_baseline=not args.no_bluesky_baseline,
    )
    print(msg)
    if not ok:
        sys.exit(2)


if __name__ == '__main__':
    main()
