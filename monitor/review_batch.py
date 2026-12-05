"""monitor/review_batch.py — D69: bounded review batch selection.

Selects the K candidates for LLM elevation + human review from the
unreviewed `novel_tokens` pool:

  K = 15 candidates max per capture (config REVIEW_BATCH_K, default 15)
  M = 5 floor guaranteed to the no-alias-hit pool (config REVIEW_BATCH_M)

Ranking: beverage-cue priority (a drink-like phrase scores over chrome/
junk — reuse radar's lead-stop/chrome hints) × metro spread (venues hit).
No-hit candidates (no overlap with tracked ∪ vocabulary reference) get the
M floor so discovery signal can't be crowded out by known-vocab matches.

Pure read — no DB writes; the batch is consumed by the LLM elevation pass.
"""
import json
from collections import Counter

from monitor.config import REVIEW_BATCH_K, REVIEW_BATCH_M, load_aliases

# radar's stop-ish hints — a candidate containing any of these is likely
# chrome/descriptor rather than a drink; used ONLY to rank, never to exclude.
CHROME_HINT = ('cocktail', 'beers', 'wines', 'bottle', 'shots', 'pints', 'pour',
               'glass', 'menu', 'house', 'special', 'happy hour', 'signature',
               'shot', 'mug', 'carafe', 'schooner', 'pitch', 'dozen', 'half dozen')
# food cues — down-weighted in ranking (menu noise, not drink candidates)
FOOD_HINT = ('mayo', 'cheese', 'burger', 'pizza', 'pancake', 'ice cream',
             'salad', 'wings', 'fries', 'taco', 'wrap', 'sandwich', 'bacon',
             'chicken', 'steak', 'sushi', 'nacho', 'quesadilla', 'chili',
             'soup', 'bread', 'butter', 'eggs', 'potato', 'rice',
             'onion', 'bbq', 'pretzel', 'doughnut', 'donut', 'cake',
             'cookie', 'pudding', 'sauce', 'dip', 'hummus', 'guacamole',
             'egg', 'avocado', 'chips', 'tortillas', 'salsa', 'lunch',
             'french toast', 'chorizo', 'chile verde', 'burrito', 'enchilada',
             'tostada', 'queso', 'guac', 'appetizer', 'entree', 'dinner',
             'breakfast', 'brunch', 'salmon', 'shrimp', 'oyster', 'mussels',
             'clams', 'crab', 'lobster', 'calamari', 'meatball', 'ribeye',
             'tenderloin', 'pork', 'lamb', 'turkey', 'duck', 'tofu', 'tempeh',
             'gnocchi', 'risotto', 'linguine', 'fettuccine', 'penne', 'tagliatelle',
             'margherita', 'pepperoni', 'mushroom', 'spinach', 'kale', 'arugula')


def load_reference():
    """tracked + vocabulary → the known set for hit detection (CURATED ref).

    D71 (2026-11-21) split: tombstones are EXCLUDED here. Tombstoned tokens
    are 'recognized, not novel — never re-present'; they can never arrive in
    the review batch (the float guard in store.add_novel_token refuses
    them), so including them here would only (a) grow the per-candidate
    scan with every dismissal and (b) inject short-word tombstone noise
    into batch hit annotations. The tombstone check lives ONLY in the
    float guard, which is authoritative.
    """
    aliases = load_aliases()  # {canonical: [variants]}
    tracked = set()
    for canon, alist in aliases.items():
        tracked.add(canon.lower())
        tracked.update(a.lower() for a in alist)
    try:
        vocab = json.loads((__import__('pathlib').Path(__file__).resolve().parents[1]
                            / 'scripts' / 'vocabulary.json').read_text())
    except (OSError, ValueError):
        vocab = {'vocabulary': {}, 'tombstones': []}
    vocab_set = set()
    for cat_terms in vocab.get('vocabulary', {}).values():
        vocab_set.update(t.lower() for t in cat_terms)
    return tracked, vocab_set


_WB_CACHE = {}

def word_boundary_hits(low_text, terms):
    """Reference terms present in low_text at word boundaries.

    CASE-INSENSITIVE (D81, 2026-11-21): callers may pass raw candidates
    ('ROTATING DRAFT' from an all-caps menu line) or pre-lowercased text;
    the match must succeed either way. Substring hits ('gin' in 'ginger',
    'rum' in 'crumble', 'ale' in 'nopales') are FALSE — never counted.
    Cached by term for speed (compiled once per term)."""
    import re
    hits = []
    for t in terms:
        if not t or len(t) < 3:
            continue
        pat = _WB_CACHE.get(t)
        if pat is None:
            pat = re.compile(r'(?<![a-z])' + re.escape(t) + r'(?![a-z])',
                             re.IGNORECASE)
            if len(_WB_CACHE) > 5000:
                _WB_CACHE.clear()
            _WB_CACHE[t] = pat
        if pat.search(low_text):
            hits.append(t)
    return hits


def beverage_cue(phrase):
    """Drink-like score 0..3: food/chrome cues pull down; drink cues pull up."""
    low = phrase.lower()
    score = 1
    if any(c in low for c in CHROME_HINT):
        score -= 1
    if any(f in low for f in FOOD_HINT):
        score -= 1
    for w in ('ipa', 'ale', 'stout', 'lager', 'martini', 'negroni', 'sour',
              'fizz', 'toddy', 'julep', 'smash', 'spritz', 'punch', 'cider',
              'cocktail', 'wine', 'whiskey', 'whisky', 'gin', 'rum',
              'tequila', 'vodka', 'amaro', 'margarita', 'mojito', 'mule',
              'paloma', 'manhattan', 'old fashioned', 'daiquiri', 'mai tai',
              'hurricane', 'sidecar', 'sazerac', 'french 75', 'bloody mary'):
        if w in low:
            score += 1
    for w in ('espresso', 'mezcal', 'bourbon', 'rye', 'amaretto', 'aperol',
              'campari', 'vermouth', 'chartreuse', 'absinthe', 'sake', 'pisco'):
        if w in low:
            score += 1
    return max(0, min(3, score))


def select_batch(unreviewed_rows, reference=None, k=REVIEW_BATCH_K, m=REVIEW_BATCH_M):
    """unreviewed_rows: list of dicts/rows with token, metro, venue, count.

    Aggregates by token (metro spread = distinct metros, total count = sum
    across venues), then ranks: no-hit first (M floor), then beverage-cue
    × metro spread × count. Returns (batch, hit_rows) — batch is the K
    selection for the LLM pass + human review.
    """
    # AUDIT-1/A4 (2026-11-21): normalize input up front — callers may pass
    # raw sqlite3.Row objects (which lack .get, the D78 crash class) or
    # dicts; this guard makes the row-shape contract explicit instead of
    # implicit. The llm_elevate caller already pre-converts; this protects
    # any future caller (and costs one list comprehension).
    unreviewed_rows = [dict(r) for r in unreviewed_rows]
    if reference is None:
        tracked, vocab_set = load_reference()
        reference = (tracked, vocab_set)
    tracked, vocab_set = reference

    # aggregate by token
    agg = {}
    for row in unreviewed_rows:
        tok = row['token'].lower()
        a = agg.setdefault(tok, {'token': tok, 'count': 0, 'metros': set(),
                                 'venues': set()})
        a['count'] += int(row.get('count', 1) or 1)
        if row.get('metro'):
            a['metros'].add(row['metro'])
        if row.get('venue'):
            a['venues'].add(row['venue'])
        # D77: capture the graduation verdict if present (survives aggregation):
        # a 'graduated vocab member' note makes this candidate a GATE+VERDICT
        # row — guaranteed batch visibility (see below), distinct from the
        # plain hit pool. Keep the most informative note seen. (Guard against
        # str.startswith('') which is ALWAYS True — check by membership, not
        # by prefix-of-empty.)
        note = str(row.get('note') or '')
        if note.startswith('graduated vocab member') and \
                not str(a.get('note', '')).startswith('graduated vocab member'):
            a['note'] = note

    def is_graduate(a):
        # D77: gate-passed vocabulary member — review-priority class.
        return str(a.get('note', '')).startswith('graduated vocab member')

    def is_hit(a):
        # word-boundary match — substring matches ('rum' in 'crumble') are NOT hits
        return bool(word_boundary_hits(a['token'], tracked) or
                    word_boundary_hits(a['token'], vocab_set))

    nohit, hit, grad = [], [], []
    for a in agg.values():
        if is_graduate(a):
            grad.append(a)
        elif not is_hit(a):
            nohit.append(a)
        else:
            hit.append(a)

    def rank(a):
        return (beverage_cue(a['token']) * 100
                + min(10, len(a['metros'])) * 10
                + min(20, a['count']))

    nohit.sort(key=rank, reverse=True)
    hit.sort(key=rank, reverse=True)
    grad.sort(key=rank, reverse=True)
    # rank ALL together first (pre-registered: beverage-cue x metro spread),
    # then enforce the no-hit floor as a MINIMUM by swap, not pre-allocation.
    pool = sorted(nohit + hit + grad, key=rank, reverse=True)
    batch = pool[:k]
    if len(nohit) < m:
        # fewer no-hit candidates than the floor — take what exists (can't invent)
        # D77: graduates fill EMPTY slots only here — never displace an
        # existing no-hit entry when the floor is already short (the floor is
        # the reason we're in this branch).
        for g in grad:
            if g not in batch and len(batch) < k:
                batch.append(g)
        batch.sort(key=rank, reverse=True)
        return batch, hit
    nohit_in_batch = {id(b) for b in batch if not is_hit(b) and not is_graduate(b)}
    if len(nohit_in_batch) < m:
        missing = m - len(nohit_in_batch)
        # swap in top no-hit candidates not yet in batch, drop lowest-ranked
        # non-graduate entries (graduates are never evicted — D77)
        for a in nohit:
            if missing <= 0:
                break
            if id(a) in nohit_in_batch:
                continue
            if a in batch:
                continue
            # find lowest-ranked non-graduate entry to evict
            evict = next((b for b in reversed(batch)
                          if not is_graduate(b) and is_hit(b)), None)
            if evict is None:
                break
            batch.remove(evict)
            batch.append(a)
            nohit_in_batch.add(id(a))
            missing -= 1
    # D77: guarantee graduates are IN the batch (gate verdict = mandatory
    # review); graduates never displace the M no-hit floor entries.
    # Protection set: the top-M no-hit candidates (floor) — everything else
    # in the batch is evictable by a graduate (lowest-ranked first).
    floor_protected = {id(a) for a in nohit[:m]}
    for g in grad:
        if g in batch:
            continue
        if len(batch) < k:
            batch.append(g)
            continue
        evict = next((b for b in reversed(batch)
                      if not is_graduate(b) and id(b) not in floor_protected), None)
        if evict is not None:
            batch.remove(evict)
            batch.append(g)
    batch.sort(key=rank, reverse=True)
    return batch, hit


def pick_top_novel(novel_rows, k=5):
    """Utility: top-k pure novel (no-hit) rows — for quick human scanning."""
    _, vocab_set = load_reference()
    def is_hit(row):
        low = row['token'].lower()
        return any(v and v in low for v in vocab_set)
    cands = [r for r in novel_rows if not is_hit(r)]
    cands.sort(key=lambda r: r.get('count', 1), reverse=True)
    return cands[:k]
