"""backtest_attention.py — D30 attention-native replay (definitive).

Implements the pre-registered D30 amendment on the held Media Cloud monthly
series (backtest/attention_series_2024_25.json; 3 phrases x 24 months):

- MENU gate   : incidence >= max(2, 3x prior-8wk)   [unchanged; not exercised — supply empty]
- MEDIA gate  : count >= max(2, 1.5x trailing-8-window stable mean), warm-up excluded
- COMBINE     : Adopting = any 2 channels above floor (presence); here attention
                is the only populated channel -> Adopting = count > 0 after floor
- DOMINANCE   : channel >= 2x its gate -> standalone flag (emerging:media#dominant)
- DIFFUSING   : >=2 metros (menu side, where present) OR sustained >=2 consecutive
                windows above floor (documented proxy; geo-scoping unavailable)
- CONTROL     : aperol spritz must NOT fire Emerging under the amended rule

Warm-up: months 0-3 excluded from gate evaluation (stream lacks a stable base).
Stable mean: trailing 8 windows ending the month BEFORE the evaluated one,
excluding zero-heavy early window (explicitly: max(1, window) where window has
>=2 nonzero months).

Emits: backtest/ATTENTION_REPORT.md, backtest/attention_verdicts.csv
"""
import csv, json, os

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'backtest')
GATE_RATIO = 1.5
DOMINANT_MULT = 2.0
WARMUP = 4       # months 0..3 excluded from gate evaluation
TRAIL = 8        # trailing window for stable mean
FLOOR = 2

TRENDS = {
    'espresso martini': 'positive',
    'hugo spritz':      'positive',
    'aperol spritz':    'control',
}


def stable_mean(series, months, idx):
    """Mean of trailing TRAIL months ending before idx; None if insufficient
    stable base (<2 nonzero months in the window)."""
    win = [series.get(m, 0) for m in months[max(0, idx - TRAIL):idx]]
    if len(win) < 3 or sum(1 for w in win if w > 0) < 2:
        return None
    return sum(win) / len(win)


def replay(series, months, trend):
    em = ad = df = None
    em_dominant = False
    timeline = []
    for i, m in enumerate(months):
        c = series.get(m, 0)
        base = stable_mean(series, months, i)
        gate = max(FLOOR, int(GATE_RATIO * base)) if base else None
        # Dominance: >=2x gate -> standalone, no corroboration needed
        if gate and c >= DOMINANT_MULT * gate and em is None and i >= WARMUP:
            em, em_dominant = m, True
        elif gate and c >= gate and em is None and i >= WARMUP:
            em, em_dominant = m, False
        # Adopting per D30.2: any 2 channels above floor. With only attention
        # populated in this replay, Adopting is UNSUBSTANTIATED (not "first
        # nonzero month" — that fallback contradicted the pre-registered matrix).
        ad = None
        # Diffusing: sustained >=2 consecutive windows above floor after E
        if em is not None:
            if sum(1 for mm in months[max(0, i - 1):i + 1] if series.get(mm, 0) > 0) >= 2 and df is None:
                df = m if m > em else None
        timeline.append([m, c, base or 0, gate or 0, 'Emerging' if m == em else
                         ('Adopting' if m == ad else ('Diffusing' if m == df else ''))])
    return em, ad, df, em_dominant, timeline


def main():
    series = json.load(open(os.path.join(OUT, 'attention_series_2024_25.json')))
    months = sorted(series[list(series.keys())[0]])
    rows, lines = [], ['# Attention-native backtest report — D30 amendment (2026-11-18)', '',
                       'Rules (pre-registered): MENU gate unchanged; MEDIA gate `count >= max(2, 1.5× ',
                       'trailing-8-window stable mean)`, warm-up 4 months; dominance = >=2× gate fires',
                       'standalone; aperol must stay quiet. Diffusing via sustained-window proxy',
                       '(geo-scoping unavailable — probed 2026-11-18).', '',
                       '## Verdicts', '', '| trend | phase | emerging | adopting | diffusing | dominant | pass |',
                       '|---|---|---|---|---|---|---|']
    pass_count = 0
    for trend, phase in TRENDS.items():
        em, ad, df, dominant, timeline = replay(series[trend], months, trend)
        if phase == 'control':
            ok = em is None
            note = 'PASS (control clean)' if ok else f'FAIL (E={em})'
        else:
            ok = bool(em and ad and df and em <= ad <= df)
            note = ('PASS' if ok else 'FAIL') + f' E={em or "-"} A={ad or "-"} D={df or "-"}'
        if ok:
            pass_count += 1
        rows.append([trend, phase, em or '', ad or '', df or '', 'yes' if dominant else '', 'PASS' if ok else 'FAIL'])
        lines.append(f'| {trend} | {phase} | {em or "∅"} | {ad or "∅"} | {df or "∅"} | '
                     f'{"DOMINANT" if dominant else "-"} | {note} |')
        # monthly detail
        lines.append('')
        lines.append(f'### {trend} (from {timeline[0][0]} to {timeline[-1][0]})')
        lines.append('| month | count | stable_mean | gate | flag |')
        lines.append('|---|---|---|---|---|')
        for m, c, base, gate, fl in timeline:
            if c > 0 or fl:
                lines.append(f'| {m} | {c} | {base:.1f} | {gate} | {fl} |')
    overall = 'PASS (2-of-2 positives; control clean)' if pass_count == 2 else 'FAIL'
    lines = lines[:2] + [f'**Overall: {overall}**'] + lines[2:]
    with open(os.path.join(OUT, 'ATTENTION_REPORT.md'), 'w') as f:
        f.write('\n'.join(lines))
    with open(os.path.join(OUT, 'attention_verdicts.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['trend', 'phase', 'emerging', 'adopting', 'diffusing', 'dominant', 'pass'])
        w.writerows(rows)
    for r in rows:
        print(f"  {r[0]:18s} E={r[2] or '-':8s} A={r[3] or '-':8s} D={r[4] or '-':8s} "
              f"{'DOM ' if r[5] == 'yes' else '    '}{r[6]}")
    print(f'  -> {OUT}/ATTENTION_REPORT.md, attention_verdicts.csv')


if __name__ == '__main__':
    main()
