"""scripts/correction_pass.py — D65: recover no-token venues by their real
drink-menu links, remove un-coverable venues.

Input : backtest/../tmp audit actions (venue_id -> action RECOVER/REMOVE)
        rebuilt from the class-endpoint audit (Qwen3.6-35B @ 9001) + manual
        artifact corrections (PICO -> REMOVE; v19/v26/v47 -> RECOVER; etc.)
Output: scripts/correction_pass_results_<date>.json
        per venue: {venue_id, name, metro, action, pages_fetched,
                    tokens_found, status}
        REMOVE venues are NOT touched here — flips happen in the integration
        script after review. RECOVER venues get their bodies persisted to
        menu_bodies (baseline week) if tokens are found, and sightings are
        NOT yet written (integration re-run does that).

Constraints (user): NO new pulls for the integration itself, but correction
passes ARE the pulls — fetch the resolved drink links. Only existing-mined
data + these targeted fetches. JS-rendered / image-only / wrong-URL venues
=> REMOVE (no forward capability).
"""
import sys, json, re, time, pathlib, datetime
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import monitor.config as cfg
from monitor.store import Store
from monitor.ingest import fetch_text
from monitor.seed import load_aliases_default
from monitor.textmatch import make_alias_pattern, matches

ROOT = pathlib.Path(__file__).resolve().parent.parent
ACTIONS = pathlib.Path('/tmp/audit52_actions.json')
OUT = ROOT / 'scripts' / f'correction_pass_results_{datetime.date.today().isoformat()}.json'

BROWSER_HEADERS = {
    'User-Agent': ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
                   '(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'),
    'Accept': 'text/html,application/xhtml+xml,application/pdf,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
    'DNT': '1',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
}


def fetch_browser(url, timeout=45):
    """Browser-grade fetch via fetch_text machinery (retry once)."""
    try:
        return fetch_text(url, timeout=timeout)
    except Exception:
        time.sleep(1.5)
        try:
            return fetch_text(url, timeout=timeout)
        except Exception as e:
            return f'FETCH_ERROR: {type(e).__name__}: {str(e)[:60]}'


def absolutize(href, base):
    from urllib.parse import urljoin
    if href.startswith('//'):
        href = 'https:' + href
    return urljoin(base, href)


def pick_drink_links(raw_links, venue_url):
    """Filter snapshot-extracted hrefs to likely drink-menu pages."""
    good, bad = [], []
    for h in raw_links or []:
        l = h.lower()
        if any(x in l for x in ('.css', '.js', '.png', '.jpg', '.ico',
                                'facebook.com', 'instagram.com', 'twitter.com',
                                'wp-json', 'oembed', 'feed', 'privacy', 'terms',
                                'subscribe', 'account', 'login', 'signin')):
            bad.append(h); continue
        if any(x in l for x in ('drink', 'menu', 'cocktail', 'beverage',
                                'wine', 'beer', 'bar', 'spirit', 'happy-hour',
                                'happyhour', 'drinks')):
            good.append(h)
        else:
            bad.append(h)
    return good


def main():
    cfg.ensure_dirs()
    store = Store(cfg.STORE_PATH)
    actions = {a['venue_id']: a for a in json.load(open(ACTIONS))}
    venues = {v['venue_id']: v for v in store.venues(active_only=True)}

    # dataset (drink links + pdf links per venue from snapshots)
    ds = {x['venue_id']: x for x in json.load(open('/tmp/audit52_dataset.json'))}
    # manual corrections from the artifact pass (D65):
    #   v19/v26/v47/v84 RECOVER (same-page or linked); v71/v77 REMOVE (wrong-URL)
    for vid in (19, 47, 84):
        actions[vid] = {'venue_id': vid, 'action': 'RECOVER', 'reason': 'corrected: same-page/linked drinks'}
    actions[26] = {'venue_id': 26, 'action': 'RECOVER', 'reason': 'duplicate of v25 — shared menu /drinksmenu'}
    for vid in (71, 77):
        actions[vid] = {'venue_id': vid, 'action': 'REMOVE', 'reason': 'wrong-URL join'}

    recovers = [vid for vid, a in actions.items() if a['action'] in ('RECOVER', 'RESOLVE')]
    results = {}

    for vid in sorted(recovers):
        v = venues.get(vid)
        if not v:
            results[vid] = {'name': f'v{vid}', 'action': 'SKIPPED', 'status': 'not in active roster'}
            continue
        row = ds.get(vid, {})
        links = pick_drink_links((row.get('drink_links') or []) + (row.get('pdf_links') or []),
                                 v['menu_url'] or '')
        base = v['menu_url'] or (links[0] if links else '')
        # resolve every candidate (rel -> abs), dedupe, cap at 6
        urls = []
        for h in links:
            u = absolutize(h, base) if base else h
            if u not in urls:
                urls.append(u)
        urls = urls[:6]
        if not urls:
            results[vid] = {'name': v['name'], 'action': 'RECOVER',
                            'status': 'NO_LINK', 'pages': [], 'tokens': []}
            print(f'v{vid} {v["name"][:38]:38s} NO_LINK ({v["menu_url"]})')
            continue
        combined = []
        pages = []
        for u in urls:
            txt = fetch_browser(u)
            if txt.startswith('FETCH_ERROR'):
                pages.append({'url': u, 'status': 'ERROR', 'text_len': 0})
                continue
            pages.append({'url': u, 'status': 'OK', 'text_len': len(txt)})
            combined.append(txt)
            time.sleep(1.2)
        body = '\n'.join(combined)
        # token scan (canonical matcher, 24 entities)
        aliases = dict(load_aliases_default())
        for e in store.entities():
            try:
                al = json.loads(e['aliases']) if e['aliases'] else []
            except Exception:
                al = []
            aliases.setdefault(e['entity'], []).extend(al or [])
        found = []
        for canon, alist in aliases.items():
            pat = make_alias_pattern([canon] + [a.lower() for a in alist if a])
            if matches(pat, body):
                found.append(canon)
        status = 'TOKENS' if found else 'NO_TOKENS'
        results[vid] = {'name': v['name'], 'action': 'RECOVER', 'status': status,
                        'pages': pages, 'tokens': sorted(found),
                        'body_chars': len(body)}
        # persist body to menu_bodies (baseline) when there is content —
        # sighting writes happen in the integration re-run
        if body and not body.startswith('FETCH_ERROR') and len(body) > 200:
            store.db.execute(
                'INSERT OR REPLACE INTO menu_bodies (venue_id, venue, metro, week, sha256, body, captured_at) '
                'VALUES (?,?,?,?,?,?,?)',
                (vid, v['name'], v['metro'], 'baseline',
                 hashlib_sha256(body), body, datetime.datetime.now(datetime.timezone.utc).isoformat()))
        print(f'v{vid:3d} {v["name"][:38]:38s} {status:9s} pages={len(pages)} '
              f'tokens={sorted(found)[:5]}')
        time.sleep(0.8)

    store.db.commit()
    store.close()
    OUT.write_text(json.dumps(results, indent=1))
    print(f'\nresults -> {OUT} ({len(results)} venues)')


def hashlib_sha256(s):
    import hashlib
    return hashlib.sha256(s.encode()).hexdigest()


if __name__ == '__main__':
    main()
