"""scripts/promote_novel.py — human review action: graduate a novel candidate.

Usage:
  ./.venv/bin/python scripts/promote_novel.py <novel_token_id> \
      --canonical "Moscow Mule" [--aliases "moscow mule,moscow-mule"] \
      [--type product] [--note "reviewed 2026-11-17; real drink, non-menu-chrome"]

Promotion is the ONLY path from discovery (radar) to detection (flags): it
writes the entities row + persistent alias file, marks the candidate
reviewed, and logs a 'promote' event. Nothing flags until this runs.

List candidates first: the app's "Novel candidates" tab, or:
  ./.venv/bin/python - <<'PY'
  import monitor.config as cfg; cfg.ensure_dirs()
  from monitor.store import Store
  s = Store(cfg.STORE_PATH)
  for r in s.novel_tokens(unreviewed_only=True):
      print(r['id'], r['token'], f"({r['tag']})")
  PY
"""
import argparse, sys, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import monitor.config as cfg
from monitor.store import Store


def main():
    ap = argparse.ArgumentParser(description='Graduate a novel candidate into tracked detection')
    ap.add_argument('novel_id', type=int, help='novel_tokens.id (see list command above)')
    ap.add_argument('--canonical', required=True, help='canonical entity name')
    ap.add_argument('--aliases', default='', help='comma-separated extra alias variants')
    ap.add_argument('--type', default='product', dest='entity_type', help='entity type (default product)')
    ap.add_argument('--initial-state', default='novel',
                    help="'established' for baseline-present tokens (with --baseline-freq), "
                         "'novel' for post-baseline discoveries (default)")
    ap.add_argument('--baseline-freq', type=float, default=None,
                    help='corpus share at baseline (required for established promotions)')
    ap.add_argument('--derive-freq', action='store_true',
                    help='D38 elevation: auto-derive baseline_freq from the frozen baseline '
                         'snapshots instead of trusting a manual number (closes the B '
                         'precondition loophole)')
    ap.add_argument('--media-backfill', action='store_true',
                    help='D32 elevation contract: pull YoY media gate baseline (2023-01..2025-12) '
                         'for the promoted entity')
    ap.add_argument('--note', default='', help='review note (audit trail)')
    args = ap.parse_args()

    cfg.ensure_dirs()
    from monitor.controls import baseline_presence, promote_candidate
    if args.derive_freq and args.baseline_freq is None:
        store=Store(cfg.STORE_PATH)
        try:
            n,total=baseline_presence(args.canonical,args.aliases.split(','),store)
        finally:store.close()
        if n is None:
            print('REFUSED: frozen baseline is missing or incomplete');raise SystemExit(3)
        args.baseline_freq=n/total
    ok,message=promote_candidate(args.novel_id,args.canonical,entity_type=args.entity_type,
                                aliases=args.aliases,note=args.note,initial_state=args.initial_state,
                                baseline_freq=args.baseline_freq,media_backfill=args.media_backfill)
    print(message)
    if not ok:raise SystemExit(3)


if __name__ == '__main__':
    main()
