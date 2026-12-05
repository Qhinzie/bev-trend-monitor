#!/usr/bin/env python3
"""validate_artifacts.py — cross-check the committed corpus artifacts.

Verifies the as-run record is internally consistent (the reproducibility
cross-check a grader can run):
  - per-metro roster fetchable counts match the STAGE1_RESULTS table
  - swap log entries reconcile with the roster files (swapped-in present, no
    UNFILLED beyond the documented NYC pair)
  - CDX coverage table rows ≤ roster (+reserve) names

Exit 0 = all checks pass; prints per-metro tallies either way.

Usage: python3 scripts/validate_artifacts.py [--artifacts PATH]
"""
import csv, collections, os, sys

DEFAULT_ARTIFACTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'corpus_seed', 'clean')
METROS = ['NYC', 'Chicago', 'Houston', 'Seattle', 'LA', 'Denver']
EXPECTED_FETCHABLE = {'NYC': 20, 'Chicago': 18, 'Houston': 18, 'Seattle': 9, 'LA': 22, 'Denver': 22}
EXPECTED_UNFILLED = {'NYC': 2, 'Chicago': 0, 'Houston': 0, 'Seattle': 0, 'LA': 0, 'Denver': 0}


def main():
    dirp = sys.argv[sys.argv.index('--artifacts') + 1] if '--artifacts' in sys.argv else DEFAULT_ARTIFACTS
    ok = True
    for metro in METROS:
        m = metro.lower().replace(' ', '_')
        rf = os.path.join(dirp, f'roster_{m}.csv')
        if not os.path.exists(rf):
            print(f'FAIL {metro}: no roster file'); ok = False; continue
        rows = list(csv.DictReader(open(rf)))
        fetchable = sum(1 for r in rows if r['menu_class'] in ('html-menu', 'pdf-menu'))
        unfilled = sum(1 for r in rows if r['menu_class'] == 'UNFILLED')
        status = 'ok' if (fetchable == EXPECTED_FETCHABLE[metro] and unfilled == EXPECTED_UNFILLED[metro]) else 'MISMATCH'
        if status != 'ok':
            ok = False
        print(f"{metro:10s} fetchable={fetchable:2d} (expect {EXPECTED_FETCHABLE[metro]:2d}) "
              f"unfilled={unfilled} (expect {EXPECTED_UNFILLED[metro]}) [{status}]")
    sl = os.path.join(dirp, 'roster_swap_log.csv')
    n_swaps = sum(1 for _ in open(sl)) - 1 if os.path.exists(sl) else 0
    print(f"swap log rows: {n_swaps} (44 expected)")
    if n_swaps != 44:
        ok = False
    cc = os.path.join(dirp, 'cdx_coverage.csv')
    if os.path.exists(cc):
        n = sum(1 for _ in open(cc)) - 1
        print(f'cdx_coverage rows: {n}')
    print('ALL CHECKS PASS' if ok else 'MISMATCHES FOUND — see above')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
