"""scripts/llm_elevate.py — D69: LLM elevation pass over the bounded review batch.

Reads the unreviewed novel_tokens pool → selects the K=15/M=5 batch →
one batched LLM call per candidate-group (hits-only alias annotations,
constant-size prompt) → classifies each candidate into the six classes +
runs the novelty gate ("unknown to the LLM", spec §6) → writes
`novel_elevation` rows for human review.

Classes (D69, option-3 depth-aware):
  real_drink            — a specific drink worth tracking consideration
  sub_category_emergence— narrower than a known member (e.g. hazy IPA) → escalate
  brand_instance        — brand + known member (e.g. Bodhizafa IPA)
  category_vocabulary   — equal to a known member (already in reference)
  menu_chrome           — service/format/chrome words (bottle, shots…)
  out_of_scope          — NA/food/coffee (never novel)
LLM NEVER creates entities; the output feeds human review only.

Store writes: `novel_elevation` rows (token, week, batch_id, klass, known_to_world,
rationale, created_at). Pure-additive; nothing in the pipeline reads this
table yet — human review is the ONLY promotion path (D37, D69).
"""
import sys, json, pathlib, argparse, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import monitor.config as cfg; cfg.ensure_dirs()
from monitor.store import Store
from monitor.review_batch import select_batch, load_reference, word_boundary_hits
from monitor.report import llm_call

ROOT = pathlib.Path(__file__).resolve().parents[1]
VOCAB = ROOT / 'scripts' / 'vocabulary.json'

SYS = (
    "You classify beverage-menu candidate phrases for a trend monitor. "
    "Classes:\n"
    " real_drink — a specific drink (cocktail, beer, wine, spirit, format) worth tracking consideration\n"
    " sub_category_emergence — a candidate NARROWER than a known family member (e.g. 'hazy IPA' within family 'IPA') — escalate, it may be an emerging sub-style\n"
    " brand_instance — a brand or brand+member compound (e.g. 'Bodhizafa IPA', 'Bud Light')\n"
    " category_vocabulary — a broad known category/term (e.g. 'IPA', 'lager', 'chardonnay')\n"
    " menu_chrome — service/format words (bottle, pints, full pour, signature cocktail)\n"
    " out_of_scope — non-alcoholic, food, coffee, juice (never novel)\n"
    "For the specificity rule: a candidate CONTAINING a known vocabulary term but ADDING "
    "specificity is sub_category_emergence; equal to the term is category_vocabulary; "
    "brand+term is brand_instance.\n"
    "Reply one line per candidate: CANDIDATE|class|known_to_world(yes/no)|short rationale. "
    "No preamble."
)

CLASSES = ('real_drink', 'sub_category_emergence', 'brand_instance',
           'category_vocabulary', 'menu_chrome', 'out_of_scope')

# D70: frozen baseline prevalence (term -> venues/74) for annotation context.
baseline_counts = {}


def _load_baseline_counts():
    global baseline_counts
    try:
        bl = json.loads((ROOT / 'scripts' / 'vocab_baseline.json').read_text())
        baseline_counts = {**bl.get('tracked', {}), **bl.get('vocabulary', {})}
    except (OSError, ValueError):
        baseline_counts = {}


_load_baseline_counts()


def enumerate_reference():
    """Return {term: category} flat map from vocabulary.json + tracked aliases.

    D71 (2026-11-21) split: TOMBSTONES ARE EXCLUDED. This ref feeds the LLM
    gate's hits-only annotations; tombstoned tokens can never arrive in the
    batch (the float guard refuses them), and including them would (a) grow
    the per-candidate scan with every dismissal and (b) inject short-word
    tombstone noise ("black → tombstone") into the gate's annotations. The
    float guard in store.add_novel_token owns tombstone checking.
    """
    ref = {}
    try:
        vocab = json.loads(VOCAB.read_text())
        for cat, terms in vocab.get('vocabulary', {}).items():
            for t in terms:
                ref[t.lower()] = cat
        for canon in vocab.get('tracked', {}):
            ref[canon.lower()] = 'tracked'
            for a in vocab['tracked'][canon]:
                ref[a.lower()] = 'tracked'
    except (OSError, ValueError):
        pass
    return ref


def annotate(candidate, ref):
    """hits-only annotation (word-boundary): reference terms the candidate
    contains at word boundaries, mapped to their category, with D70 baseline
    prevalence (n/74) appended when counts exist. Substring hits are FALSE
    positives and never annotated."""
    hits = word_boundary_hits(candidate.lower(), list(ref))
    hits.sort(key=len, reverse=True)
    if not hits:
        return 'no alias hit'
    ann = []
    for h in hits[:4]:
        cat = ref[h]
        base = baseline_counts.get(h, baseline_counts.get(candidate.lower(), 0))
        ann.append(f"{h} → {cat}" + (f" ({base}/74 baseline)" if base else ""))
    return '; '.join(ann)


def main():
    ap = argparse.ArgumentParser(description='D69: LLM elevation over the bounded review batch')
    ap.add_argument('--tag', default='elevation', help='elevation pass tag (event/row tag)')
    ap.add_argument('--dry-run', action='store_true', help='print the batch + prompt, no LLM, no writes')
    ap.add_argument('--k', type=int, default=None, help='override batch size K')
    args = ap.parse_args()

    store = Store(cfg.STORE_PATH)
    ref = enumerate_reference()

    # elevation table (idempotent creation)
    store.db.execute(
        'CREATE TABLE IF NOT EXISTS novel_elevation ('
        ' id INTEGER PRIMARY KEY AUTOINCREMENT,'
        ' token TEXT NOT NULL, week TEXT, batch_id TEXT, klass TEXT,'
        ' known_to_world TEXT, rationale TEXT, created_at TEXT)')
    store.db.commit()

    unreviewed = [dict(r) for r in store.novel_tokens(unreviewed_only=True, limit=2000)]
    batch, _hit = select_batch(unreviewed, k=args.k or cfg.REVIEW_BATCH_K)
    print(f"[elevate] batch: {len(batch)} candidates")

    if args.dry_run:
        for i, b in enumerate(batch):
            ann = annotate(b['token'], ref)
            print(f"  {i+1:2}. {b['token']!r:44} annot={ann}")
        return

    batch_id = f"{args.tag}-{int(time.time())}"
    lines = []
    for b in batch:
        ann = annotate(b['token'], ref)
        lines.append(f"CANDIDATE|{b['token']}|{b.get('metro', '?')}|{ann}")
    prompt = SYS + "\n\n" + "\n".join(lines) + "\n\nCLASSIFY:"

    txt = llm_call(prompt, max_tokens=6000, temperature=0.1)
    if not txt:
        print("[elevate] ERROR: empty LLM content — no rows written (honest failure)")
        sys.exit(2)

    n = 0
    seen_tokens = set()
    dupes = []
    for line in txt.splitlines():
        line = line.strip()
        if '|' not in line:
            continue
        parts = [p.strip() for p in line.split('|')]
        if len(parts) < 4:
            continue
        # The model echoes the candidate name — two accepted shapes:
        #   CANDIDATE|token|class|yesno|rationale   (observed)
        #   token|class|yesno|rationale             (as prompted)
        if parts[0].lower().startswith('candidate'):
            tok, klass, ktw, rationale = parts[1], parts[2].lower(), parts[3].lower(), '|'.join(parts[4:])
        else:
            tok, klass, ktw, rationale = parts[0], parts[1].lower(), parts[2].lower(), '|'.join(parts[3:])
        key = tok.lower()
        if key in seen_tokens:
            dupes.append(tok)
            continue  # keep the FIRST classification; later dupes dropped
        seen_tokens.add(key)
        if klass not in CLASSES:
            continue
        if ktw not in ('yes', 'no'):
            ktw = ''
        store.db.execute(
            'INSERT INTO novel_elevation (token, week, batch_id, klass, known_to_world, rationale, created_at) '
            'VALUES (?,?,?,?,?,?,?)',
            (tok, args.tag, batch_id, klass, ktw, rationale[:400],
             __import__('datetime').datetime.utcnow().isoformat()))
        n += 1

    # parse-and-verify (D69 afters): every batch token must have a row — a
    # candidate silently dropped by a malformed response never reaches review.
    batch_keys = {b['token'].lower() for b in batch}
    missing = sorted(batch_keys - {t.lower() for t in seen_tokens})
    for tok in missing:
        store.db.execute(
            'INSERT INTO novel_elevation (token, week, batch_id, klass, known_to_world, rationale, created_at) '
            'VALUES (?,?,?,?,?,?,?)',
            (tok, args.tag, batch_id, 'parse_error', '', 'missing from LLM response (parse-and-verify)',
             __import__('datetime').datetime.utcnow().isoformat()))
    if missing:
        store.log_event(args.tag, 'elevate', 'error',
                        f'elevation parse gap: {len(missing)} candidates missing from LLM response',
                        json.dumps({'batch_id': batch_id, 'missing': missing}))
    if dupes:
        store.log_event(args.tag, 'elevate', 'warn',
                        f'elevation duplicates: {len(dupes)} repeated classifications (first kept)',
                        json.dumps({'batch_id': batch_id, 'dupes': dupes}))
    store.db.commit()
    print(f"[elevate] wrote {n} elevation rows + {len(missing)} parse_error rows (batch {batch_id})"
          + (f" — {len(dupes)} dupes dropped" if dupes else ""))


if __name__ == '__main__':
    main()
