"""scripts/d67_experiment.py — D67 pre-registered experiment, stage 1.

Runs BOTH proposer arms over the SAME 74 frozen baseline bodies
(menu_bodies, week='baseline') and emits the comparison artifact:

  Arm A (radar-det): monitor/radar.extract_novel_phrases — deterministic,
    price-adjacency intact (control arm, unchanged by design).
  Arm B (llm):       class endpoint (9001) semantic vocabulary split —
    UBIQUITOUS vs NOVEL beverage-alcohol terms. NO price rule anywhere.

Outputs (written to scripts/d67_2026-11-19/):
  arm_a_radar.csv        phrase,count,venues
  arm_b_known.json       ubiquitous vocabulary (suppression list)
  arm_b_novel.json       non-ubiquitous candidates
  comparison.json        yields, overlap, B-only list, metrics
  review_worksheet.csv   union of candidates + provenance for human review:
                         phrase|source|count|plausible?|notes

Pre-registered definition (D67): ubiquitous = category-level/globally
familiar vocabulary with no trend signal (beer styles, wine grapes/
regions/styles, spirit categories, mixers, glassware, format names).
Novel = named drinks / distinct builds / branded drinks / emerging
descriptors. Already-tracked entities excluded from BOTH lists.

Baseline stays frozen: this script READS menu_bodies only; no store
writes; no new pulls.
"""
import sys, json, re, time, pathlib, csv, collections

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import monitor.config as cfg
from monitor.store import Store
from monitor.radar import extract_novel_phrases
from monitor.seed import load_aliases_default
from monitor.report import llm_call

cfg.ensure_dirs()
OUT = pathlib.Path(__file__).resolve().parent / 'd67_2026-11-19'
OUT.mkdir(exist_ok=True)

def main():
    store = Store(cfg.STORE_PATH)

    # tracked set (excluded from BOTH lists) + known aliases
    tracked = [e['entity'] for e in store.entities()]
    alias_file = dict(load_aliases_default())
    alias_file.update(cfg.load_aliases())
    known = set(tracked)
    for a in alias_file.values():
        known.update(x.lower() for x in (a or []) if x)

    # bodies: SHARED resolver (D67) — identical to corpus_calibrate's
    # manifest + menu_bodies override + prefix fallback + duplicate sharing.
    import corpus_calibrate as cc
    bodies = cc.resolve_baseline_bodies(store)
    print(f'[d67] bodies resolved: {len(bodies)}/74')

    def plain(raw):
        t = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', raw, flags=re.S | re.I)
        t = re.sub(r'<[^>]+>', ' ', t)
        return re.sub(r'\s+', ' ', t).strip()

    # ---------- Arm A: deterministic radar (unchanged) ----------
    a_count = collections.Counter()
    a_venues = collections.defaultdict(set)
    for vid, (metro, name, body) in bodies.items():
        cands = extract_novel_phrases(plain(body), known)
        for phrase, n in cands:
            a_count[phrase] += n
            a_venues[phrase].add(vid)
    with open(OUT / 'arm_a_radar.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['phrase', 'count', 'venues'])
        for phrase, n in a_count.most_common():
            w.writerow([phrase, n, len(a_venues[phrase])])
    print(f'[d67] Arm A yield: {len(a_count)} distinct phrases')

    # ---------- Arm B: LLM vocabulary split (no price rule) ----------
    # batch ~4 venues per call; each gets plain-text excerpt (up to 4k chars)
    known_list = ', '.join(sorted(known))
    novel_all, known_all, per_venue, skipped_vids = {}, {}, {}, []
    SYS = (
        "You categorize beverage-alcohol vocabulary from bar/restaurant menus into UBIQUITOUS or NOVEL.\n"
        "UBIQUITOUS = category-level/familiar terms with no trend signal (beer styles like IPA/lager, "
        "wine grapes/styles like chardonnay/prosecco, spirit categories like vodka/bourbon, mixers like "
        "tonic/bitters, glassware terms, cocktail FORMAT names like daiquiri/sour).\n"
        "NOVEL = named drinks, distinct builds, branded drinks, emerging descriptors (e.g. 'smoked paloma "
        "variation', 'yuzu highball').\n"
        "Never invent terms. Never output these TRACKED terms: " + known_list + "\n"
        "Ambiguous -> NOVEL. One line per term: 'UBIQUITOUS|term' or 'NOVEL|term'. Answer immediately, "
        "no analysis, no reasoning.")
    vids = sorted(bodies)
    for i in range(0, len(vids), 2):
        pair = vids[i:i+2]
        blk = "\n".join(
            f"===VENUE {vid} ({bodies[vid][1]}, {bodies[vid][0]})===\n"
            f"{plain(bodies[vid][2])[:1500]}" for vid in pair)
        prompt = SYS + "\n\n" + blk + "\n\nAnswer immediately with the classification lines only. NO analysis, NO reasoning."
        txt = None
        for attempt in range(3):
            try:
                txt = llm_call(prompt, max_tokens=6000, temperature=0.2)
                break
            except RuntimeError:
                time.sleep(8 + attempt * 6)
        if txt is None:
            print(f'[d67] LLM empty-content after 3 attempts for batch {i//2+1} — SKIPPED (venue {pair})')
            skipped_vids.extend(pair)
            continue
        for line in txt.splitlines():
            line = line.strip()
            if '|' not in line:
                continue
            kind, term = line.split('|', 1)
            kind, term = kind.strip().upper(), term.strip().lower()
            if kind not in ('UBIQUITOUS', 'NOVEL') or not term:
                continue
            if any(k in term for k in [k.strip().lower() for k in known] if len(k) > 2):
                continue  # tracked exclusion, double-guard
            (known_all if kind == 'UBIQUITOUS' else novel_all)[term] = \
                (known_all if kind == 'UBIQUITOUS' else novel_all).get(term, 0) + 1
        time.sleep(1.5)
        # D67: checkpoint after every batch — a timeout/retry must never lose
        # completed batches (LLM work is expensive)
        (OUT / 'checkpoint_partial.json').write_text(json.dumps({
            'known': known_all, 'novel': novel_all, 'skipped': skipped_vids,
            'processed_vids': vids[:i+2],
        }, indent=1))
        print(f'[d67] arm B batch {i//2+1}/{len(vids)//2} done (checkpoint saved)')

    json.dump(known_all, open(OUT / 'arm_b_known.json', 'w'), indent=1, sort_keys=True)
    json.dump(novel_all, open(OUT / 'arm_b_novel.json', 'w'), indent=1, sort_keys=True)
    print(f'[d67] Arm B yield: known={len(known_all)} novel={len(novel_all)}')

    # ---------- comparison ----------
    radar_set = set(a_count)
    novel_set = set(novel_all)
    b_only = sorted(novel_set - radar_set, key=lambda t: -novel_all[t])
    overlap = sorted(radar_set & novel_set)
    comparison = {
        'arm_a_radar_yield': len(radar_set),
        'arm_b_known_vocab': len(known_all),
        'arm_b_novel_vocab': len(novel_set),
        'overlap_radar_novel': len(overlap),
        'b_only_novel_count': len(b_only),
        'skipped_batches_venues': skipped_vids,
        'b_only_novel': b_only,
        'b_only_top': [(t, novel_all[t]) for t in b_only[:40]],
        'known_top': [(t, known_all[t]) for t in sorted(known_all, key=lambda t: -known_all[t])[:60]],
    }
    json.dump(comparison, open(OUT / 'comparison.json', 'w'), indent=1)

    # ---------- review worksheet (union, provenance-tagged) ----------
    with open(OUT / 'review_worksheet.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['phrase', 'source', 'radar_count', 'llm_count', 'plausible?', 'notes'])
        for t in sorted(radar_set | novel_set):
            src = []
            if t in radar_set: src.append('radar-det')
            if t in novel_set: src.append('llm')
            w.writerow([t, '+'.join(src), a_count.get(t, 0), novel_all.get(t, 0), '', ''])
    print(f'[d67] -> {OUT}')
    print(f'[d67] summary: radar={len(radar_set)} llm_novel={len(novel_set)} '
          f'overlap={len(overlap)} b_only={len(b_only)}')
    store.close()

if __name__ == '__main__':
    main()
