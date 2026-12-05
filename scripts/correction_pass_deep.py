"""scripts/correction_pass_deep.py — D65 round 2: deep link resolution for
venues whose fetched pages were still not the drink menu.

For each venue: fetch the site root, extract EVERY link containing drink /
menu / cocktail / beverage / wine / beer / spirit / happy-hour text, fetch
up to 6 (multi-page menus, Houston-Watch style), scan the 24-entity lexicon.
Venues that still yield no tokens after this are returned as NO_TOKENS for
the remove decision (no findable menu-bearing web presence).
"""
import sys, json, re, time, pathlib, datetime, hashlib, urllib.parse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import monitor.config as cfg
from monitor.store import Store, utcnow
from monitor.ingest import fetch_text
from monitor.seed import load_aliases_default
from monitor.textmatch import make_alias_pattern, matches

ROOT = pathlib.Path(__file__).resolve().parent.parent
TARGETS = [27, 34, 45, 50, 63, 64, 68, 84, 97, 109]

LINK_RE = re.compile(r'href=["\']([^"\']+)["\']', re.I)
DRINK_WORDS = ('drink', 'menu', 'cocktail', 'beverage', 'wine', 'beer',
               'spirit', 'happy', 'liquor', 'mixology', 'pour', 'tap',
               'bar-', 'fullmenu', 'all-day')
BAD_WORDS = ('.css', '.js', '.png', '.jpg', '.jpeg', '.gif', '.ico', '.svg',
             '.woff', '.xml', 'facebook.com', 'instagram.com', 'twitter.com',
             'linkedin.com', 'youtube.com', 'yelp.com', 'opentable', 'resy',
             'wp-json', 'oembed', 'feed', 'privacy', 'terms', 'subscribe',
             'login', 'signin', 'account', 'mailto:', 'tel:', '#', 'javascript:')


def fetch(url):
    try:
        t = fetch_text(url, timeout=45)
        return None if t.startswith('FETCH_ERROR') else t
    except Exception as e:
        return None


def extract_links(html, base):
    out = []
    for m in LINK_RE.finditer(html or ''):
        h = m.group(1).strip()
        if not h or any(b in h.lower() for b in BAD_WORDS):
            continue
        u = urllib.parse.urljoin(base, h)
        if u.lower().startswith(('http://', 'https://')):
            out.append(u)
    return out


def pick_drink(urls):
    good = []
    for u in urls:
        l = u.lower()
        if any(w in l for w in DRINK_WORDS):
            good.append(u)
    return good


def main():
    cfg.ensure_dirs()
    store = Store(cfg.STORE_PATH)
    venues = {v['venue_id']: v for v in store.venues(active_only=True)}
    aliases = dict(load_aliases_default())
    for e in store.entities():
        try:
            al = json.loads(e['aliases']) if e['aliases'] else []
        except Exception:
            al = []
        aliases.setdefault(e['entity'], []).extend(al or [])
    results = {}
    for vid in TARGETS:
        v = venues.get(vid)
        if not v:
            continue
        base = v['menu_url'] or ''
        html = fetch(base)
        if not html:
            results[vid] = {'name': v['name'], 'status': 'ROOT_FETCH_FAIL', 'tokens': []}
            print(f'v{vid:3d} {v["name"][:38]:38s} ROOT_FETCH_FAIL')
            continue
        links = extract_links(html, base)
        drink_links = pick_drink(links)
        # include root itself + deep links, dedupe, cap
        urls = []
        seed = [base] + drink_links[:8]
        for u in seed:
            if u not in urls:
                urls.append(u)
        urls = urls[:6]
        combined, pages = [], []
        for u in urls:
            t = fetch(u)
            if t is None:
                pages.append({'url': u, 'status': 'ERROR'})
                continue
            pages.append({'url': u, 'status': 'OK', 'text_len': len(t)})
            combined.append(t)
            time.sleep(1.2)
        body = '\n'.join(combined)
        found = []
        for canon, alist in aliases.items():
            pat = make_alias_pattern([canon] + [a.lower() for a in alist if a])
            if matches(pat, body):
                found.append(canon)
        status = 'TOKENS' if found else 'NO_TOKENS'
        results[vid] = {'name': v['name'], 'status': status, 'pages': pages,
                        'tokens': sorted(found), 'body_chars': len(body)}
        if body and len(body) > 200:
            store.db.execute(
                'INSERT OR REPLACE INTO menu_bodies (venue_id, venue, metro, week, sha256, body, captured_at) '
                'VALUES (?,?,?,?,?,?,?)',
                (vid, v['name'], v['metro'], 'baseline',
                 hashlib.sha256(body.encode()).hexdigest(), body, utcnow()))
        print(f'v{vid:3d} {v["name"][:38]:38s} {status:9s} pages={len(pages)} tokens={sorted(found)[:5]}')
        time.sleep(1.0)
    store.db.commit()
    store.close()
    out = ROOT / 'scripts' / f'correction_pass_deep_{datetime.date.today().isoformat()}.json'
    out.write_text(json.dumps(results, indent=1))
    print(f'\n-> {out}')


if __name__ == '__main__':
    main()
