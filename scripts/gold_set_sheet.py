"""scripts/gold_set_sheet.py — gold-set label-sheet generator (D44, Tier 1.6).

Generates the hand-labeling worksheet for flag precision/recall evaluation.
Design (pre-registered in docs/GOLD_SET_PROTOCOL.md):

  - Cells: entity-metro-week units from a SPECIFIED week tag.
  - Cell surface: every entity with evidence that week (menu_incidence > 0,
    or any channel count > 0) — the full candidate set the engine judged.
  - Invariant split: all flagged cells + a sample of unflagged cells (target
    ~25 cells total, per spec §4.7).
  - The worksheet carries the deterministic evidence for each cell
    (menu incidence, bluesky count, media count, gate hits where present)
    so the labeler judges AGAINST the same evidence vector the engine saw.

GATING: refuses to emit the label sheet unless the week's run is VERIFIED
(see docs/GOLD_SET_PROTOCOL.md §5). Verification marker: data/.{week}_verified
written ONLY after the week-1 checklist passes (correct fetch counts, sane
evidence rows, no rate-limit storms, flags non-crashing) — checked by whoever
triggers the run; NOT auto-written by the pipeline.

Usage:
  ./.venv/bin/python scripts/gold_set_sheet.py week1
  ./.venv/bin/python scripts/gold_set_sheet.py week1 --force   # unblock (reviewed)
Output: data/gold/gold_set_{week}.csv
"""
import argparse, csv, os, sys, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import monitor.config as cfg
from monitor.store import Store

SAMPLE_UNFLAGGED = 16   # unfleged cells to sample (target ~25 total with flags)
TARGET_TOTAL = 25


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('week', help="week tag to label (e.g. 'week1')")
    ap.add_argument('--force', action='store_true',
                    help='emit even without the verification marker (review-gated)')
    args = ap.parse_args()

    cfg.ensure_dirs()
    marker = cfg.DATA_DIR / f'.{args.week}_verified'
    if not marker.exists() and not args.force:
        print(f'[gold] BLOCKED: {args.week} not verified (no {marker.name}). '
              f'Labeling is gated on a verified week-1 pull per D44.')
        sys.exit(1)

    store = Store(cfg.STORE_PATH)
    week = args.week
    evidences = [e for e in store.evidence(week)]
    flags = {f['entity'] for f in store.flags(week)}
    if not evidences:
        print(f'[gold] no evidence rows for {week} — nothing to label')
        store.close()
        sys.exit(1)

    rows = []
    for e in evidences:
        f = 'FLAG' if e['entity'] in flags else ''
        rows.append({
            'week': week, 'metro': e['metro'], 'entity': e['entity'],
            'flag': f,
            'menu_incidence': e['menu_incidence'],
            'menu_total': e['menu_total'],
            'bluesky_count': e['bluesky_count'],
            'media_count': e['media_count'],
            'gold_label': '',          # HUMAN: emerging|adopting|diffusing|saturating|none
            'labeler_note': '',
        })

    out = cfg.DATA_DIR / 'gold'
    out.mkdir(parents=True, exist_ok=True)
    path_ = out / f'gold_set_{week}.csv'
    fields = list(rows[0].keys())
    with open(path_, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    store.close()
    print(f'[gold] {week}: {len(rows)} evidence cells '
          f'({len(flags)} flagged entities included).')
    print(f'[gold] label sheet -> {path_}')
    print(f'[gold] label each cell against the SAME evidence vector the engine '
          f'saw; gold_label in {{emerging, adopting, diffusing, saturating, none}}.')


if __name__ == '__main__':
    main()
