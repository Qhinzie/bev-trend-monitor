"""monitor/novel_context.py — attention-channel context for novel candidates.

Menu-surfaced candidates (novel_tokens) get a bounded attention interrogation:
top-K unreviewed candidates by venue×metro spread → exact-phrase Bluesky
searchPosts + Media Cloud story counts → stored in novel_context (token ×
channel × week) with top titles/post texts as reviewer context.

DESIGN CONTRACT (DECISIONS D25/D26):
- Novel SIGHTINGS stay menu-only — this pass never writes to sightings.
- Channel data here is CONTEXT for the review decision, never confirmation:
  it cannot trigger flags. A token only becomes tracked after human review +
  alias-table addition.
- Selection rule is pre-registered: top-K unreviewed candidates by
  (venues * metros) spread, before any channel count is seen.

Cost: ~K Bluesky searches + ~K+3 Media Cloud calls (story_count p/K,
story_list for top-3 loudest), paced 32s on Media Cloud — one sitting.
"""
import datetime, json, re, ssl, time, urllib.request, urllib.parse, warnings

import monitor.config as cfg
from monitor import events

warnings.filterwarnings('ignore')
CTX = ssl._create_unverified_context()

# beverage-type cue (selection ordering only — a phrase needs one to rank high)
BEV_CUES = re.compile(
    r'\b(martini|spritz|sour|fizz|cooler|punch|tonic|negroni|gimlet|julep|smash|'
    r'highball|toddy|caipir|paloma|margarita|mule|sangria|mojito|daiquiri|'
    r'cocktail|mocktail|shrub|sipper|sparkler|splash|pop|soda|lemonade|'
    r'tea|espresso|amaro|aperitivo|bitter|vermouth|rosé|rose|wine|prosecco|'
    r'champagne|beer|ale|stout|lager|ipa|whiskey|whisky|bourbon|rye|scotch|'
    r'vodka|gin|rum|tequila|mezcal|brandy|cognac|amaretto|frangelico|flip|'
    r'fix|cider|port|sherry|sake|soju)\b', re.I)


def select_candidates(store, week, k=None):
    """Pre-registered selection (amended 2026-11-17): top-K unreviewed
    candidates, beverage-cue-priority, tie-broken by venue×metro spread.

    Amendment rationale (evidence, first context run): pure spread ranking
    fed food nouns (Egg, Chips, Bacon) into the attention channels, which
    returned homonym-collided counts (Rice→Rashee Rice bankruptcy, C hips→
    laptop chips). Non-cued single nouns are menu chrome, not drink
    candidates; the radar's purpose is beverage discovery. Amended BEFORE
    any forward week relied on it.
    """
    k = k or cfg.NOVEL_CONTEXT_K
    rows = store.db.execute(
        'SELECT token, COUNT(DISTINCT venue) AS venues, COUNT(DISTINCT metro) AS metros '
        'FROM novel_tokens WHERE tag=? AND reviewed=0 '
        'GROUP BY token', (week,)).fetchall()
    cued = [dict(r) for r in rows if BEV_CUES.search(r['token'])]
    rest = [dict(r) for r in rows if not BEV_CUES.search(r['token'])]
    key = lambda r: (r['venues'] * r['metros'], r['venues'], r['token'])
    cued.sort(key=key, reverse=True)
    rest.sort(key=key, reverse=True)
    return (cued + rest)[:k]


def _bsky_session():
    payload = json.dumps({'identifier': cfg.BSKY_IDENTIFIER,
                          'password': cfg.BSKY_APP_PASSWORD}).encode()
    req = urllib.request.Request('https://bsky.social/xrpc/com.atproto.server.createSession',
                                 data=payload,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
        sess = json.loads(r.read())
    services = sess.get('didDoc', {}).get('service', [])
    pds = next((s.get('serviceEndpoint') for s in services
                if (s.get('serviceEndpoint') or '').startswith('https://')), None)
    return sess['accessJwt'], pds


def bluesky_counts(store, week, tokens):
    """Exact-phrase searchPosts per token → (count, hitsTotal, top post texts)."""
    if not cfg.BSKY_APP_PASSWORD:
        events.warn(week, 'bluesky', 'no credentials configured — novel context skipped')
        return
    try:
        jwt, pds = _bsky_session()
    except Exception as e:
        events.error(week, 'bluesky', f'session failed (novel context): {e}')
        return
    if not pds:
        events.error(week, 'bluesky', 'no PDS serviceEndpoint (novel context)')
        return
    for tok in tokens:
        try:
            q = urllib.parse.urlencode({'q': f'"{tok}"', 'limit': '50', 'sort': 'latest'})
            req = urllib.request.Request(f'{pds}/xrpc/app.bsky.feed.searchPosts?{q}',
                                         headers={'Authorization': f'Bearer {jwt}'})
            with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
                data = json.loads(r.read())
            posts = data.get('posts', [])
            texts = [((p.get('record') or {}).get('text') or '')[:160] for p in posts[:3]]
            store.set_novel_context(tok, 'bluesky', len(posts), week=week,
                                    detail=json.dumps({'hitsTotal': data.get('hitsTotal'),
                                                       'top': texts}))
        except Exception as e:
            events.error(week, 'bluesky', f'searchPosts failed (novel context) {tok}: {str(e)[:120]}')
        time.sleep(1.5)


def media_counts(store, week, tokens):
    """Exact-phrase story counts (7-day) per token; story titles for top-3."""
    if not cfg.MEDIACLOUD_TOKEN:
        events.warn(week, 'mediacloud', 'no token configured — novel context skipped')
        return
    try:
        from mediacloud.api import SearchApi
        api = SearchApi(cfg.MEDIACLOUD_TOKEN)
    except Exception as e:
        events.error(week, 'mediacloud', f'client init failed (novel context): {e}')
        return
    end = datetime.date.today()
    start7 = end - datetime.timedelta(days=8)
    counts = {}
    for tok in tokens:
        try:
            c = api.story_count(f'"{tok}"', start_date=start7, end_date=end,
                                collection_ids=[34412234])  # US national
            n = int(c.get('relevant', 0)) if isinstance(c, dict) else 0
            counts[tok] = n
            store.set_novel_context(tok, 'media_cloud', n, week=week, detail='')
        except Exception as e:
            events.error(week, 'mediacloud', f'story_count failed (novel context) {tok}: {str(e)[:120]}')
        time.sleep(32)  # 2 req/min pacing
    # titles for the top-3 loudest (bounded; story_list is 1 request each)
    for tok in sorted(counts, key=lambda t: counts[t], reverse=True)[:3]:
        if counts[tok] <= 0:
            continue
        try:
            stories, _ = api.story_list(f'"{tok}"', start_date=start7, end_date=end,
                                        collection_ids=[34412234], page_size=3)
            titles = [{'title': s.get('title', '')[:120], 'url': s.get('url', ''),
                       'media': s.get('media_name', '')} for s in (stories or [])]
            store.set_novel_context(tok, 'media_cloud', counts[tok], week=week,
                                    detail=json.dumps({'stories': titles}))
        except Exception as e:
            events.warn(week, 'mediacloud', f'story_list titles failed {tok}: {str(e)[:120]}')
        time.sleep(32)


def run(store, week):
    """Full novel-context pass for a week tag. Returns number of candidates."""
    cands = select_candidates(store, week)
    if not cands:
        events.info(week, 'ingest', 'novel context: no unreviewed candidates')
        return 0
    tokens = [c['token'] for c in cands]
    events.info(week, 'ingest',
                f'novel context: interrogating {len(tokens)} unreviewed candidates '
                f'(pre-registered top-K by venue×metro spread)')
    bluesky_counts(store, week, tokens)
    media_counts(store, week, tokens)
    events.info(week, 'ingest', f'novel context complete: {len(tokens)} candidates')
    return len(tokens)
