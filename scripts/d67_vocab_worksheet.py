"""scripts/d67_vocab_worksheet.py — D69: draft the categorized vocabulary
reference worksheet.

Assembles: D67 arm_b_known (144) + overlap-35 + b_only brand instances,
deduped against the tracked set (tracked wins — partition invariant), then
asks the class endpoint (9001) to propose a category for each term. Output:
review_worksheet_vocab.csv with action/reviewer_note columns for the back-end lead's pass.
Commentary only — no live-store writes.
"""
import sys, json, pathlib, csv
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import monitor.config as cfg; cfg.ensure_dirs()
from monitor.store import Store
from monitor.report import llm_call

OUT = pathlib.Path(__file__).resolve().parents[1] / 'scripts' / 'd67_2026-11-19'

CATS = ("beer|wine|spirits|cocktail_formats|low_abv_aperitif|mixers_ingredients|"
        "brands|menu_chrome_service|menu_descriptor_noise|non_alcoholic_out_of_scope")

SYS = (
    "You categorize beverage-menu terms for a beverage-alcohol trend monitor. "
    "Categories:\n"
    " beer — beer styles/types (lager, hazy IPA, stout)\n"
    " wine — grapes, regions, styles, wine formats (chardonnay, prosecco, rosé)\n"
    " spirits — spirit categories (gin, rye, cognac, shochu)\n"
    " cocktail_formats — named drinks (sazerac, french 75, mai tai)\n"
    " low_abv_aperitif — vermouth, bitter, sherry, spritz-adjacent aperitif formats\n"
    " mixers_ingredients — bitters, soda, tonic, citrus, syrups, garnishes\n"
    " brands — brand/product instances (Bud Light, Jameson, Cocchi Americano)\n"
    " menu_chrome_service — service/format words, not drinks (bottle, pints, full pour, signature cocktail)\n"
    " menu_descriptor_noise — menu-language words, not beverages (picante, baby, g)\n"
    " non_alcoholic_out_of_scope — NA/coffee/juice items (latte, coca-cola, sparkling water)\n"
    "Reply with one line per term: TERM|category. No preamble, no explanation."
)

def classify(terms):
    out = {}
    batch = list(terms)
    for i in range(0, len(batch), 40):
        chunk = batch[i:i+40]
        body = "\n".join(chunk)
        txt = llm_call(SYS + "\n\nTERMS:\n" + body + "\n\nCLASSIFY:", max_tokens=6000, temperature=0.1)
        if not txt:
            print(f"[warn] empty content on chunk {i//80}", file=sys.stderr)
            continue
        for line in txt.splitlines():
            line = line.strip()
            if '|' not in line:
                continue
            term, _, cat = line.partition('|')
            out[term.strip().lower()] = cat.strip().lower()
    return out

def main():
    store = Store(cfg.STORE_PATH)
    tracked = {e['entity'].lower() for e in store.entities()}

    known = {t.lower() for t in json.load(open(OUT/'arm_b_known.json'))}
    novel = {t.lower() for t in json.load(open(OUT/'arm_b_novel.json'))}
    radar_rows = list(csv.DictReader(open(OUT/'arm_a_radar.csv')))
    radar = {r['phrase'].strip().lower() for r in radar_rows}
    overlap = sorted(radar & novel)

    brand_src = {}
    for t in list(novel - radar - known):
        if any(w in t for w in ('bud light','coors','corona','guinness','jameson','heineken',
                                'crown royal','four roses','angel','blue moon','avery','bodhizafa',
                                'absolut','pbr','michelob','sierra nevada','stella','lagunitas',
                                'white claw','modelo','pacifico','miller lite','terlato','federalist')):
            brand_src[t] = 'b_only'
        elif any(t == o for o in overlap if any(b in o for b in ('bud','coors','corona','guinness',
                                'jameson','heineken','blue moon','avery','bodhizafa','modelo','miller',
                                'michelob','stella','pacifico','white claw','four roses','terlato',
                                'federalist','lagunitas','cocchi'))):
            brand_src[t] = 'overlap'

    vocab = {}
    for t in sorted(known):
        vocab[t] = 'd67_known'
    for t in overlap:
        vocab.setdefault(t, 'overlap_35')
    for t in sorted(brand_src):
        vocab.setdefault(t, 'b_only_brand')

    # partition invariant: tracked wins, never duplicated into vocabulary
    dropped = sorted(t for t in vocab if t in tracked)
    terms = [t for t in vocab if t not in tracked]

    cats = classify(terms)

    rows = []
    for t in sorted(terms):
        rows.append({
            'term': t,
            'source': vocab.get(t, ''),
            'proposed_category': cats.get(t, ''),
            'scope_flag': '',
            'action': '',
            'reviewer_note': '',
        })
    ws = OUT / 'review_worksheet_vocab.csv'
    with open(ws, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"worksheet: {len(rows)} terms -> {ws}")
    print(f"dropped (tracked precedence): {dropped}")
    from collections import Counter
    print("category proposal counts:", dict(Counter(r['proposed_category'] for r in rows)))
    unassigned = [r['term'] for r in rows if not r['proposed_category']]
    print("unassigned:", unassigned)

if __name__ == '__main__':
    main()
