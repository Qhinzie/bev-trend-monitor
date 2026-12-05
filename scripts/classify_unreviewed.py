"""scripts/classify_unreviewed.py — exhaustive beverage-candidate classification
of the unreviewed radar backlog (D71; v3 = CODEX backend via openai-codex
provider, no install — `hermes -z` one-shots with gpt-reserve).

Same rubric as v2 (vocabulary-worthy 1/0, brands dismissed), same output
file (scripts/backlog_classified.json), same >=90% coverage gate — but the
class endpoint (9001) is replaced by the user's integrated Codex
subscription via Hermes' provider (manual-fallback decision, 2026-11-21).

  1 = vocabulary-worthy: genuine beverage-alcohol ENTITY TYPE (drink,
      cocktail, beer, wine, spirit, mixer, distinct drink format).
  0 = food, chrome, country, generic word, NA, coffee, OCR junk, BRANDS.

Each batch -> one `hermes -z` one-shot (fresh agent session, no tools).
Robust JSON extraction: pull the outermost {...} block, tolerate prose.
"""
import sys, json, time, pathlib, re, subprocess

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import monitor.config as cfg; cfg.ensure_dirs()
from monitor.store import Store

OUT = pathlib.Path(__file__).resolve().parent / 'backlog_classified.json'
BATCH = 30

RUBRIC = (
    "You classify menu phrases for a beverage-alcohol trend monitor's reference "
    "vocabulary. A phrase is vocabulary-worthy (1) only if it is a genuine "
    "beverage-alcohol ENTITY TYPE: a drink, cocktail, beer, wine, spirit, mixer, "
    "or distinct drink format that a drinks expert would keep in a reference "
    "vocabulary. It is NOT vocabulary-worthy (0) if it is: food, menu chrome, a "
    "country, a generic word, an NA beverage, coffee, data-source noise, OCR "
    "junk, OR A BRAND NAME (brands and brand-name products are explicitly "
    "dismissed - never vocabulary-worthy). Judge each token independently."
)


def classify(batch):
    """One Codex one-shot via the openai-codex provider. Returns {} on failure."""
    tokens_payload = json.dumps(batch, ensure_ascii=False)
    prompt = (RUBRIC + "\n\nRespond with ONLY a JSON object mapping each exact "
              "token to 1 or 0. No prose, no explanation, no markdown fences.\n"
              "Tokens: " + tokens_payload)
    cmd = ["hermes", "-z", prompt, "--provider", "openai-codex",
           "--model", "gpt-reserve", "--cli"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        out = (r.stdout or '') + '\n' + (r.stderr or '')
    except Exception as e:
        print(f'  invoke failed: {type(e).__name__} {str(e)[:80]}', flush=True)
        return {}

    # robust extraction: outermost {...} block, then JSON parse
    m = re.search(r'\{.*\}', out, re.S)
    if not m:
        print(f'  no JSON block in output: {out[-200:]}', flush=True)
        return {}
    try:
        parsed = json.loads(m.group(0))
        if isinstance(parsed, dict) and len(parsed) > 0:
            return parsed
        print(f'  parsed but empty/non-dict: {str(parsed)[:120]}', flush=True)
    except Exception as e:
        print(f'  JSON parse failed: {str(e)[:80]} | raw: {out[-160:]}', flush=True)
    return {}


def main():
    vocab = {}
    vp = pathlib.Path(__file__).resolve().parents[1] / 'scripts' / 'vocabulary.json'
    if vp.exists():
        vocab = json.loads(vp.read_text())
    tracked = set(vocab.get('tracked', {}).keys())
    vocab_terms = {}
    for cat, terms in vocab.get('vocabulary', {}).items():
        for t in terms:
            vocab_terms[t.lower()] = cat
    tombstones = {t['term'].lower() for t in vocab.get('tombstones', [])}

    store = Store(cfg.STORE_PATH)
    rows = store.db.execute("SELECT DISTINCT token FROM novel_tokens WHERE reviewed=0").fetchall()
    store.close()
    unclassified = []
    for r in rows:
        tok = r['token'].strip().lower()
        if tok in tracked or tok in vocab_terms or tok in tombstones or not tok:
            continue
        unclassified.append(r['token'].strip())
    print(f'unclassified tokens: {len(unclassified)}', flush=True)

    done = json.loads(OUT.read_text()) if OUT.exists() else {}
    todo = [t for t in unclassified if t not in done]
    # resumable: keep only tokens whose batches produced a verdict
    print(f'checkpoint: {len(done)} done, {len(todo)} to go', flush=True)

    # probe before the full run (3 tokens)
    probe = todo[:3] if todo else []
    if probe:
        p = classify(probe)
        print(f'PROBE: got {len(p)}/{len(probe)}', flush=True)
        if not p:
            print('PROBE FAILED — Codex channel not returning JSON; aborting', flush=True)
            sys.exit(2)
        done.update(p)
        OUT.write_text(json.dumps(done, indent=2))
        todo = [t for t in todo if t not in done]

    for i in range(0, len(todo), BATCH):
        batch = todo[i:i + BATCH]
        out = classify(batch)
        done.update(out)
        OUT.write_text(json.dumps(done, indent=2))
        print(f'batch {i//BATCH+1}/{(len(todo)+BATCH-1)//BATCH}: got {len(out)}/{len(batch)} '
              f'(total {len(done)})', flush=True)
        time.sleep(1)

    missing = [t for t in unclassified if t not in done]
    coverage = (len(unclassified) - len(missing)) / max(1, len(unclassified))
    print(f'\ncoverage: {coverage:.1%} ({len(missing)} missing)', flush=True)
    if coverage < 0.90:
        print('GATE FAILED: coverage < 90% — output NOT usable; rerun to lap the missing', flush=True)
        sys.exit(3)

    keeps = sorted(t for t, v in done.items() if v == 1)
    print(f'\n=== VOCABULARY-WORTHY CANDIDATES: {len(keeps)} ===', flush=True)
    for t in keeps:
        print('  ', t, flush=True)
    print(f'\nfull results -> {OUT}', flush=True)


if __name__ == '__main__':
    main()
