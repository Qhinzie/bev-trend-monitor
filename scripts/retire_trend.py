"""scripts/retire_trend.py — D69: soft-retire a tracked trend.

Thin CLI wrapper over `monitor.controls.retire_trend` (single source of
truth — the Gradio UI calls the same function, so CLI and UI can never
drift). Sets entities.retired_at, writes a `dismiss` audit event, and
appends the canonical to scripts/vocabulary.json under <category>. All
history (sightings, evidence, reports) is retained — text-linked tables,
nothing orphans.

Usage:
  ./.venv/bin/python scripts/retire_trend.py "paloma" --category cocktail_formats --note "never fires; static staple"
  ./.venv/bin/python scripts/retire_trend.py "cooler"                      # category 'other' if not given
"""
import sys, argparse, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import monitor.config as cfg; cfg.ensure_dirs()
from monitor.controls import retire_trend


def main():
    ap = argparse.ArgumentParser(description='D69: retire a tracked trend (soft).')
    ap.add_argument('entity', help='canonical entity name (exact match)')
    ap.add_argument('--category', default='other',
                    help='vocabulary category the token moves into')
    ap.add_argument('--note', default='', help='dismissal note (audit trail)')
    ap.add_argument('--tag', default='dismiss', help='event tag')
    args = ap.parse_args()

    ok, msg = retire_trend(args.entity, category=args.category,
                           note=args.note, tag=args.tag)
    print(msg)
    if not ok:
        sys.exit(1)


if __name__ == '__main__':
    main()
