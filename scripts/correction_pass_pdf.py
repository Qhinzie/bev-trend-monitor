"""scripts/correction_pass_pdf.py — D65 round 3: PDF menu rescue.

Venues whose pages carry downloadable-menu hints (PDF links, "View Full PDF
Menu") get every .pdf URL on their page fetched and parsed by existing
toolkit (pypdf). Only menus that actually yield no extractable text (or no
tokens after extraction) are dismissed as image-only/unparseable.
"""
import sys, json, re, time, pathlib, datetime, hashlib, urllib.parse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import monitor.config as cfg
from monitor.store import Store, utcnow
from monitor.ingest import fetch_text
from monitor.seed import load_aliases_default
from monitor.textmatch import make_alias_pattern, matches

ROOT = pathlib.Path(__file__).resolve().parent.parent
TARGETS = [5, 6, 25, 43, 48, 51, 52, 70, 80, 88, 26]  # C-group + v26 dup

PDF_RE = re.compile(r'(?:href|data-href|src)=["\']([^"\']+?\.pdf[^"\']*)["\']', re.I)
LINK_RE = re.compile(r'href=["\']([^"\']+)["\']', re.I)
DRINK_WORDS = ('drink', 'menu', 'cocktail', 'beverage', 'wine', 'beer',
               'spirit', 'liquor', 'happy', 'bar')
BAD_WORDS = ('.css', '.js', '.png', '.jpg', '.jpeg', '.gif', '.svg',
             '.woff', 'facebook.com', 'instagram.com', 'wp-json', 'oembed',
             'feed', 'privacy', 'terms', 'login', 'mailto:', 'tel:')


def fetch(url):
    try:
        t = fetch_text(url, timeout=45)
        return None if t.startswith('FETCH_ERROR') else t
    except Exception:
        return None


def collect_pdfs(html, base, seen):
    out = []
    for pat in (PDF_RE, LINK_RE):
        for m in pat.finditer(html or ''):
            h = m.group(1).strip()
            if not h or any(b in h.lower() for b in BAD_WORDS):
                continue
            u = urllib.parse.urljoin(base, h)
            if u.endswith('.pdf') and u not in seen:
                seen.add(u)
                out.append(u)
    return out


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
            results[vid] = {'name': v['name'], 'status': 'ROOT_FAIL', 'tokens': []}
            print(f'v{vid:3d} {v["name"][:38]:38s} ROOT_FAIL')
            continue
        seen = set()
        pdfs = collect_pdfs(html, base, seen)
        combined, pages = [], []
        # also scan the body we already have (menu_bodies) for pdf links
        rows = store.db.execute(
            "SELECT body FROM menu_bodies WHERE venue_id=? AND week='baseline' ORDER BY id DESC LIMIT 1",
            (int(vid),)).fetchall()
        if rows:
            pdfs += collect_pdfs(rows[0]['body'], base, seen)
        pdfs = pdfs[:6]
        if not pdfs:
            results[vid] = {'name': v['name'], 'status': 'NO_PDF_LINK', 'pages': [], 'tokens': []}
            print(f'v{vid:3d} {v["name"][:38]:38s} NO_PDF_LINK')
            continue
        for u in pdfs:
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
        print(f'v{vid:3d} {v["name"][:38]:38s} {status:9s} pdfs={len(pdfs)} tokens={sorted(found)[:5]}')
        time.sleep(1.0)
    store.db.commit()
    store.close()
    out = ROOT / 'scripts' / f'correction_pass_pdf_{datetime.date.today().isoformat()}.json'
    out.write_text(json.dumps(results, indent=1))
    print(f'\n-> {out}')


if __name__ == '__main__':
    main()
