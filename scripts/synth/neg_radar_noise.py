"""NEG radar-noise tests (testing-plan capture-test findings, 2026-11-28).

the testing lead's initial capture test filled the review queue with junk: "oz", "pm",
food words, and invisible-formatting runs. These tests encode what the radar
MUST drop (noise) and MUST keep (real drink phrases), test-first (§7.3).

  R-A1  unit words (oz, ml, pm, am) never float alone or as phrase tails.
  R-A2  time-only phrases (7pm, 4-7pm) never float.
  R-A3  words shorter than 3 chars never float.
  R-B1  &nbsp; (and HTML entities / zero-width runs) do not create
        space-free runs that defeat phrase matching or feed noise.
  R-B2  real drink phrases separated by &nbsp; still match.
  R-C1  a real drink phrase near a price survives all filters.
  R-C2  food words (cheese, burger, fries) never float as candidates.

Run: python scripts/synth/neg_radar_noise.py
"""
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from monitor.radar import extract_novel_phrases  # noqa: E402
from monitor.store import Store                # noqa: E402
from monitor.ingest import Ingester            # noqa: E402
import os, shutil, tempfile                    # noqa: E402
import monitor.config as cfg                   # noqa: E402


def phrases(text):
    return [p for p, _ in extract_novel_phrases(text, set())]


def scan_queue(menu_lines):
    """Run one capture scan over the given menu lines; return pending queue
    tokens (reviewed=0, spread-ranked). Uses the REAL tracked alias set from
    the shipped store (espresso martini, moscow mule, ...).
    Option A (2026-11-29): scan_menu STAGES floats; the queue fills via
    finalize_novel_queue — the harness exercises the same two-step path a
    real capture runs."""
    fd, path = tempfile.mkstemp(suffix='.db'); os.close(fd)
    shutil.copy(cfg.STORE_PATH, path)
    try:
        s = Store(path)
        ing = Ingester(s, 'exact-test')
        for i, line in enumerate(menu_lines):
            ing.scan_menu(f'v{i}', 'NYC', f'Venue {i}', line)
        s.finalize_novel_queue('exact-test', ing._floats)
        return [r['token'] for r in s.novel_summary()]
    finally:
        try: s.close()
        except Exception: pass
        os.unlink(path)


def check(name, cond, detail=''):
    tag = 'PASS' if cond else 'FAIL'
    print(f"{tag}  {name}" + (f"  [{detail}]" if detail else ''))
    return cond


def main():
    results = []
    # --- R-A1: unit words never float ---
    results.append(check(
        'R-A1a "oz" alone', 'oz' not in phrases('oz $3'),
        str(phrases('oz $3'))))
    results.append(check(
        'R-A1b "1 oz — $3" (unit phrase tail)', not any(
            p.endswith('oz') for p in phrases('1 oz — $3')),
        str(phrases('1 oz — $3'))))
    results.append(check(
        'R-A1c "pm"/"am" never', not any(
            w in p for p in phrases('Happy Hour 4 pm $5')
            for w in ('pm', 'am')),
        str(phrases('Happy Hour 4 pm $5'))))
    results.append(check(
        'R-A1d "ml" unit never', 'ml' not in phrases('500 ml $12'),
        str(phrases('500 ml $12'))))
    # --- R-A2: time-only phrases never float ---
    results.append(check(
        'R-A2a "7pm"', not any(p == '7pm' or '7pm' in p
                               for p in phrases('Happy Hour 7pm $6')),
        str(phrases('Happy Hour 7pm $6'))))
    results.append(check(
        'R-A2b "4-7 pm"', not any('4-7 pm' in p or '4-7pm' in p
                                  for p in phrases('Happy Hour 4-7 pm $6')),
        str(phrases('Happy Hour 4-7 pm $6'))))
    # --- R-A3: <3-char words never float ---
    results.append(check(
        'R-A3a "eg" 2-char', not any(len(w) < 3 for p in
                                     phrases('Fresh Juice eg $8')
                                     for w in p.split()),
        str(phrases('Fresh Juice eg $8'))))
    results.append(check(
        'R-A3b 1-char words', not any(len(w) < 3 for p in
                                      phrases('A & B Sour $9')
                                      for w in p.split()),
        str(phrases('A & B Sour $9'))))
    results.append(check(
        'R-A3c standalone <3 floats blocked wholly', not any(
            p for p in phrases('2 oz $4') if len(p.split()) <= 2 and
            any(len(w) < 3 for w in p.split())),
        str(phrases('2 oz $4'))))
    # --- R-B1: &nbsp; does not create space-free noise runs ---
    results.append(check(
        'R-B1a "Martini&nbsp;$14" still matches drink',
        any('Martini' in p for p in phrases('Espresso&nbsp;Martini&nbsp;$14')),
        str(phrases('Espresso&nbsp;Martini&nbsp;$14'))))
    results.append(check(
        'R-B1b long &nbsp; styling run does not hang or float junk',
        (lambda ps: len(ps) <= 2)(phrases(
            'A' * 200 + '&nbsp;' * 50 + 'B' * 200 + ' $20')),
        'len guarded'))
    # --- R-B2: real phrases separated by &nbsp; still match ---
    results.append(check(
        'R-B2a "Moscow&nbsp;Mule $14"', any(
            'Moscow Mule' in p for p in phrases('Moscow&nbsp;Mule $14')),
        str(phrases('Moscow&nbsp;Mule $14'))))
    results.append(check(
        'R-B2b "Old&nbsp;Fashioned &mdash; $15"', any(
            'Old Fashioned' in p for p in phrases('Old&nbsp;Fashioned&mdash;$15')),
        str(phrases('Old&nbsp;Fashioned&mdash;$15'))))
    # --- R-C1: real drink phrase near price survives ---
    results.append(check(
        'R-C1a "Yuzu Sour $16"', 'Yuzu Sour' in phrases('Yuzu Sour $16'),
        str(phrases('Yuzu Sour $16'))))
    results.append(check(
        'R-C1b "Espresso Martini — $14"',
        'Espresso Martini' in phrases('Espresso Martini — $14'),
        str(phrases('Espresso Martini — $14'))))
    # --- R-C2: food words never float ---
    results.append(check(
        'R-C2a "Cheese Plate $18"', 'Cheese Plate' not in phrases('Cheese Plate $18'),
        str(phrases('Cheese Plate $18'))))
    results.append(check(
        'R-C2b "Burger $15"', 'Burger' not in phrases('Burger $15'),
        str(phrases('Burger $15'))))
    results.append(check(
        'R-C2c "Fries $8"', 'Fries' not in phrases('Fries $8'),
        str(phrases('Fries $8'))))
    results.append(check(
        'R-C2d "Salad $12"', 'Salad' not in phrases('Salad $12'),
        str(phrases('Salad $12'))))
    # --- R-C3: real drinks containing a food word still float (avoid the
    # over-suppression false-negative: "Fish House Punch", "Red Snapper") ---
    results.append(check(
        'R-C3a "Fish House Punch $14" floats (drink cue: punch)',
        any('Fish House Punch' in p for p in phrases('Fish House Punch $14')),
        str(phrases('Fish House Punch $14'))))
    results.append(check(
        'R-C3b "Shrimp Roll $16" food-only still dropped',
        'Shrimp Roll' not in phrases('Shrimp Roll $16'),
        str(phrases('Shrimp Roll $16'))))
    # --- R-E: short-word ALLOWLIST (2026-11-29, real capture finding) ---
    # "La Paloma" was dropped by the <3-char rule ("La" = 2). Real drink
    # names carry language articles (la/el/le/de/...); junk units (eg/oz) do
    # not. Allow listed articles, keep the unit/short filter for everything
    # else.
    results.append(check(
        'R-E1a "La Paloma $14" floats (allowlisted article)',
        'La Paloma' in phrases('La Paloma $14'),
        str(phrases('La Paloma $14'))))
    results.append(check(
        'R-E1b "El Diablo $15" floats',
        'El Diablo' in phrases('El Diablo $15'),
        str(phrases('El Diablo $15'))))
    results.append(check(
        'R-E1c "Le Vieux Carre $16" floats',
        'Le Vieux Carre' in phrases('Le Vieux Carre $16'),
        str(phrases('Le Vieux Carre $16'))))
    results.append(check(
        'R-E2 junk units still dropped ("2 oz $4")',
        not any('oz' in p for p in phrases('2 oz $4')),
        str(phrases('2 oz $4'))))
    results.append(check(
        'R-E3 short word NOT in allowlist still dropped ("eg $4")',
        'eg' not in phrases('Fresh eg $4'),
        str(phrases('Fresh eg $4'))))
    # --- R-D: exact-match tracked aliases are suppressed at the float ---
    # (2026-11-28, user ruling): a menu listing a TRACKED name verbatim is
    # not discovery. Variants (candidate CONTAINS the tracked name at word
    # boundaries but is longer) still float — D69 alias-blind discovery is
    # preserved for variant surfacing, only the exact duplicate is dropped.
    # Test tokens chosen to isolate the R-D rule: 'esp-/mosc' words are not
    # in the D77 vocab gate so no other suppression interferes. ('Espresso
    # Martini Royale' is separately suppressed by the D77 vocab gate since
    # 'espresso' is an ingredient vocab member — that rule is independent.)
    q = scan_queue(['Paloma $14'])
    results.append(check(
        'R-D1 exact tracked "Paloma" never floats (no history, no vocab word)',
        'paloma' not in q, str(q)))
    q2 = scan_queue(['Moscow Mule Royale $17', 'Moscow Mule Blackberry $16',
                     'Cafe Mule $15'])
    results.append(check(
        'R-D2 tracked VARIANTS still float (discovery kept)',
        len(q2) >= 2 and all('moscow mule' != t for t in q2), str(q2)))
    q3 = scan_queue(['Moscow Mule — $15'])   # same words, price/dash — still exact
    results.append(check(
        'R-D3 punctuation/price form of tracked name still exact',
        'moscow mule' not in q3, str(q3)))
    # R-D4: an UNTRACKED drink must still float. 'yuzu sour' was the
    # fixture; the 2026-11-30 reference pass put 'sour' in
    # vocabulary.cocktail_formats, so any '* sour' phrase is now a D77
    # vocab member (graduation gate only) — that's the gate BY DESIGN.
    # Hermetic fixture: a synthetic drink no reference can contain.
    q4 = scan_queue(['zz-Hibiscus Cooler $16'])   # NOT tracked — must float
    results.append(check(
        'R-D4 untracked drink still floats',
        'zz-hibiscus cooler' in q4, str(q4)))

    n_pass = sum(results)
    print(f"\n{n_pass}/{len(results)} passed")
    return 0 if n_pass == len(results) else 1


if __name__ == '__main__':
    sys.exit(main())
