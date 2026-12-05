"""monitor/ingest.py — capture ingestion (spec §7; on-demand cadence per D69).

Runs the capture cycle for the current tag (ANY operator-chosen label — D69
on-demand cadence; no week sequence implied):
  1. fetch each roster venue's menu_url → body + sha256 (diff vs. last hash)
  2. deterministic token/alias pass over the body → menu sightings
  3. Bluesky searchPosts (bounded, top-K entities) → discussion sightings
  4. Media Cloud story counts (top-K entities) → attention evidence
  5. write evidence vector rows

Pacing per measured limits: Media Cloud 2 req/min; Bluesky bounded ~100/page;
venue fetches 0.4s apart. All state lands in the Store.
"""
import hashlib, json, os, re, ssl, time, urllib.request, urllib.parse, datetime

import monitor.config as cfg
from monitor.store import Store, utcnow
from monitor import events
from monitor.radar import extract_novel_phrases
from monitor.textmatch import make_alias_pattern, matches
from monitor.review_batch import word_boundary_hits

warnings_filter = None
import warnings
warnings.filterwarnings('ignore')
CTX = ssl._create_unverified_context()
UA = {'User-Agent': 'Mozilla/5.0 (compatible; bev-trend-monitor/0.1; ingest)'}

TOKEN_RE = re.compile(r"[\w'’\-& ]+", re.U)  # word-ish tokens for scanning


def bluesky_window_total(payload, window):
    """Only an explicit provider integer measures search volume.

    Empty returned posts cannot substitute for an omitted total: provider
    filtering and hydration can change the returned page independently.
    """
    value = payload.get('hitsTotal') if isinstance(payload, dict) else None
    if type(value) is not int or value < 0:
        raise ValueError(f'{window}: provider total missing or invalid; volume unmeasured')
    return value


def fetch_text(url, timeout=30):
    """Fetch URL -> text. HTML decoded; PDFs get text extracted via pypdf."""
    req = urllib.request.Request(url, headers=UA)
    req.add_header('Accept', 'text/html,application/pdf,application/xhtml+xml,*/*;q=0.8')
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        ctype = r.headers.get('Content-Type', '')
        if 'pdf' in ctype.lower():
            raw = r.read()   # PDFs: read fully — truncation corrupts the file
        else:
            raw = r.read(800_000)
    if raw[:4] == b'%PDF' or 'pdf' in ctype.lower():
        try:
            import io
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(raw))
            txt = "\n".join((page.extract_text() or '') for page in reader.pages)
            if txt.strip():
                return txt
            raise ValueError('empty pypdf extraction')
        except Exception:
            try:
                import io
                from pdfminer.high_level import extract_text
                return extract_text(io.BytesIO(raw))
            except Exception:
                return ''   # unextractable PDF -> empty body (scanner finds nothing)
    return raw.decode('utf-8', errors='ignore')



_ADDRESS_LINE = re.compile(
    r'^[^$¥€£]{0,40}\b(st|ave|avenue|rd|road|blvd|boulevard|way|ln|lane|'
    r'dr|drive|ct|court|pl|place|sq|square|pkwy)\b[^$¥€£]*$',
    re.I)
_CONTACT_LINE = re.compile(
    r'^[^$¥€£]{0,30}\b(tel|phone|contact|email|hours|open|closed|'
    r'menu\.pdf|call us|reservations?|order online|follow us|facebook|'
    r'instagram|twitter|directions|located at)\b[^$¥€£]*$', re.I)
# longest-match-wins: when multiple aliases of the SAME entity match the
# same span, prefer the longest phrase ('mule' never fires when
# 'virgin moscow mule' matches at that position). The pattern is built
# with the longest-first alternation, but re.search finds the earliest
# position, so an entity fires ONCE per scan regardless — the ordering
# only matters when one alias is a proper substring of another AND we
# count matches; the count stays per-entity, so the double-count is
# already impossible. The real T3 win is the region filter above.

def _menu_region(body):
    """Non-menu chrome stripped for scanning: keep price-bearing lines +
    short lines that look like list items; drop address/contact/footer
    lines. Never drops a line containing a price marker ($, ¥, €, £) —
    menu items are price-adjacent by construction (D81 radar rule)."""
    keep = []
    for ln in body.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        if re.search(r'[$¥€£]\s?\d', ln):
            keep.append(ln)
            continue
        if _ADDRESS_LINE.match(ln) or _CONTACT_LINE.match(ln):
            continue
        if len(ln.split()) <= 12:
            keep.append(ln)
    return '\n'.join(keep)


class Ingester:
    def __init__(self, store: Store, week_tag: str):
        self.store = store
        self.week = week_tag
        self.aliases = cfg.load_aliases()
        # Option A (2026-11-29): radar floats STAGED during scan, admitted
        # once by finalize_novel_queue (spread-ranked) — see scan_menu.
        self._floats = []
        # alias map: alias_lower -> canonical_entity (from alias file)
        self.alias_map = {}
        for canon, alist in self.aliases.items():
            for a in alist:
                self.alias_map[a.lower()] = canon
        # D77 (2026-11-21): VOCABULARY member set (members only — NOT tracked,
        # NOT tombstones) for the radar negation: known-vocabulary terms are
        # floated to review ONLY via the graduation gate, never by radar.
        self.vocab_set = set()
        try:
            import pathlib as _pl, json as _json
            _vp = _pl.Path(_pl.Path(__file__).resolve().parents[1]) / 'scripts' / 'vocabulary.json'
            if _vp.exists():
                _v = _json.loads(_vp.read_text())
                for cat_terms in _v.get('vocabulary', {}).values():
                    self.vocab_set.update(t.lower() for t in cat_terms)
        except Exception:
            pass  # empty set -> radar unchanged (no negation); safe default

    # ---- 1. menu fetch + diff ----
    def _venue_urls(self, v):
        """Single or multi-page URL set for a venue (P1: menu_urls JSON list)."""
        urls = []
        if v['menu_url']:
            urls.append(v['menu_url'])
        try:
            raw = v['menu_urls'] if 'menu_urls' in v.keys() else None
            extra = json.loads(raw or '[]')
            if isinstance(extra, list):
                urls.extend(u for u in extra if u and u not in urls)
        except (TypeError, ValueError):
            pass
        return urls

    def ingest_menus(self):
        venues = self.store.venues(active_only=True)
        rows = []
        ok = 0
        for v in venues:
            urls = self._venue_urls(v)
            if not urls:
                events.warn(self.week, 'ingest', f'no menu_url for {v["name"]}')
                self.store.db.execute('INSERT OR REPLACE INTO menu_reads VALUES (?,?,?,?,?)',
                    (self.week,v['venue_id'],v['metro'],'error','No menu URL'))
                self.store.db.commit()
                continue
            body_bits, status = [], 'ok'
            for url in urls:
                try:
                    text = fetch_text(url)
                    if not text or not text.strip():
                        raise ValueError('Empty menu extraction')
                    body_bits.append(text)
                except Exception as e:
                    status = f'error:{str(e)[:40]}'
                    events.error(self.week, 'ingest', f'fetch failed: {v["name"]}', str(e)[:200])
                time.sleep(0.4)
            body = "\n".join(u for u in body_bits if u)
            h = hashlib.sha256(body.encode()).hexdigest()
            rows.append((v['venue_id'], v['metro'], v['name'], h, body, status))
            self.store.db.execute('INSERT OR REPLACE INTO menu_reads VALUES (?,?,?,?,?)',
                (self.week,v['venue_id'],v['metro'],'ok' if status=='ok' else 'error',status))
            self.store.db.commit()
            if status == 'ok':
                ok += 1
        events.info(self.week, 'ingest', f'menu fetch: {ok}/{len(venues)} ok')
        # persist raw bodies (D50): substrate for gold-set P/R, radar
        # context windows, alias auditing, forward adopter diffs
        captured_at = utcnow()
        for vid, metro, name, h, body, status in rows:
            if status != 'ok':
                continue
            self.store.db.execute(
                "INSERT INTO menu_bodies (venue_id, venue, metro, week, sha256, body, captured_at) "
                "VALUES (?,?,?,?,?,?,?) "
                "ON CONFLICT(venue_id, week) DO UPDATE SET "
                "sha256=excluded.sha256, body=excluded.body, captured_at=excluded.captured_at",
                (vid, name, metro, self.week, h, body, captured_at))
        self.store.db.commit()
        # diff vs baseline/last stored hash: store hash-history table implicitly
        # via sightings detail; hash ledger files under data/hashes/
        hashes = {}
        for vid, metro, name, h, body, status in rows:
            if status != 'ok':
                continue
            hashes[name] = h
            self.scan_menu(vid, metro, name, body)
        return hashes

    # ---- 2. deterministic token/alias scan ----
    # T3 (2026-11-26, testing plan NEG-S1): scan the MENU REGION, not the
    # whole page. Address/contact/footer lines (e.g. "120 east manhattan
    # ave, new york, ny 10016") word-boundary-match tracked aliases
    # ('manhattan') and manufacture false sightings — reproduced:
    # "manhattan sighted from street address: 1". Lines matching the
    # address/contact chrome patterns are excluded from the scan region.
    def scan_menu(self, venue_id, metro, venue_name, body):
        region = _menu_region(body)
        if not region:
            return
        # E21 (2026-11-29, litmus-test ruling): the aliases loop below must
        # scan aliases.json ∩ ACTIVE entities. It previously iterated the
        # alias file unconditionally — a RETIRED trend kept producing menu
        # sightings and driving evidence forever (the entities loop was
        # active-only via entities(); the aliases loop was not). Load the
        # active set once per menu scan; retired canonicals stop scanning
        # regardless of a stale alias-file entry.
        active = {e['entity'] for e in self.store.entities(active_only=True)}
        # shared word-boundary matcher (see monitor/textmatch.py) — substring
        # matching on short canonicals is a false-positive factory
        for canon, alist in self.aliases.items():
            if canon not in active:
                continue  # retired / never-active: not a scan target
            if matches(make_alias_pattern([canon] + alist), region):
                self.store.add_sighting(venue_id, metro, canon, 'product', 'menu',
                                        utcnow(), week=self.week,
                                        detail=f'{venue_name} (alias {canon})')
        # seeded entities without aliases: exact-phrase scan
        for ent in self.store.entities():
            nm = ent['entity']
            if nm in self.aliases:
                continue
            if matches(make_alias_pattern([nm]), region):
                self.store.add_sighting(venue_id, metro, ent['entity'], ent['entity_type'],
                                        'menu', utcnow(), week=self.week,
                                        detail=venue_name)
        # unmatched-token radar: surface candidates never assigned to a family
        # D69: FLOAT IS ALIAS-BLIND — the known-set is deliberately empty so no
        # tracked alias suppresses a candidate. Noise is bounded downstream by
        # the K=15/M=5 review batch, NOT by suppression here.
        # R-D (2026-11-28, user ruling): EXCEPTION for EXACT tracked aliases.
        # A menu listing a tracked name verbatim is not discovery — it is a
        # re-observation of an entity already in the detection loop — so the
        # exact candidate never floats. VARIANTS (candidate CONTAINS a
        # tracked alias at word boundaries but is longer) still float: D69
        # alias-blind variant discovery is preserved ("Espresso Martini
        # Royale" surfaces; "Espresso Martini" alone does not).
        # D77 (2026-11-21): vocabulary members never float via radar (the
        # D69 graduation gate is their only route to review).
        tracked_exact = {(a.lower().strip()) for alist in self.aliases.values()
                         for a in ([alist] if isinstance(alist, str) else alist)}
        tracked_exact |= {c.lower().strip() for c in self.aliases}
        try:
            vocab_known = self.vocab_set  # loaded in __init__ (D77)
            for cand, n in extract_novel_phrases(body, set()):
                low_cand = cand.lower().strip()
                # R-D: exact tracked-name match -> not discovery, never float
                if low_cand in tracked_exact:
                    continue
                if vocab_known and word_boundary_hits(cand, vocab_known):
                    continue  # vocabulary member — graduated gated path only
                # Option A (ratified 2026-11-29): STAGE the float — no
                # per-float admission, no mid-scan queue-full refusal.
                # finalize_novel_queue (run_week) ranks the capture's
                # floats by spread and fills the cap once, deterministically
                # (diag-1129-c: first-come filled 25/25 with single-venue
                # chrome and refused later-scanned real drinks).
                self._floats.append((low_cand, metro, venue_name, cand, n))
        except Exception as e:
            events.warn(self.week, 'ingest', f'radar pass skipped: {e}')

    # ---- 3. Bluesky ----
    def pull_bluesky_counts(self, tokens, tag='baseline'):
        """Bounded searchPosts per token → {token: post_count}. Session reused.

        D42: channel_baselines rows are written under the supplied TAG — capture
        runs pass the tag (ANY operator-chosen label; no week sequence — the
        frozen 'baseline' anchor is never overwritten); the pre-D42 code hardcoded
        tag='baseline' and the first capture run would have silently REPLACED
        the frozen 11-16 values (UNIQUE(token, source, tag) upsert). Caught in
        the D42 alignment audit.

        Search must route through the account's PDS (public AppView returns 403
        for search even with a session token). PDS host derived from the session
        response (didDoc service), no hardcoding.
        """
        if not cfg.BSKY_APP_PASSWORD:
            events.warn(self.week, 'bluesky', 'no credentials configured')
            return {}
        try:
            import urllib.request as ur
            payload = json.dumps({'identifier': cfg.BSKY_IDENTIFIER, 'password': cfg.BSKY_APP_PASSWORD}).encode()
            req = ur.Request('https://bsky.social/xrpc/com.atproto.server.createSession',
                             data=payload, headers={'Content-Type': 'application/json'})
            with ur.urlopen(req, timeout=30, context=CTX) as r:
                sess = json.loads(r.read())
            jwt = sess['accessJwt']
            services = sess.get('didDoc', {}).get('service', [])
            pds = next((s.get('serviceEndpoint') for s in services
                        if (s.get('serviceEndpoint') or '').startswith('https://')), None)
            if not pds:
                events.error(self.week, 'bluesky', 'no PDS serviceEndpoint in session didDoc')
                return {}
        except Exception as e:
            events.error(self.week, 'bluesky', f'session failed: {e}')
            return {}
        counts = {}
        for tok in tokens:   # D69: NO slice — the bounded count IS the watched set
                             # (promotion gate + active-only filter); a slice here
                             # would silently drop entity 25+ (D66 regression, fixed
                             # on capture-state-ui branch)
            try:
                q = urllib.parse.urlencode({'q': f'"{tok}"', 'limit': '50', 'sort': 'latest'})
                req = ur.Request(f'{pds}/xrpc/app.bsky.feed.searchPosts?{q}',
                                 headers={'Authorization': f'Bearer {jwt}'})
                with ur.urlopen(req, timeout=30, context=CTX) as r:
                    data = json.loads(r.read())
                posts = data.get('posts', [])
                hits = data.get('hitsTotal')
                if hits is not None:
                    # all-time (CAPS at 10k — saturated flag, not volume; D42)
                    self.store.set_channel_baseline(tok, 'bluesky_hits', int(hits), tag=tag)
                # D42/D13: provider-reported search totals within explicit
                # since/until windows, separate from the latest-50 sample.
                # Index coverage and provider caps still apply; not a census.
                vol7 = None
                for win, days in (('bluesky_vol7', 7), ('bluesky_vol30', 30)):
                    since = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
                    qw = urllib.parse.urlencode({'q': f'"{tok}"', 'limit': '1',
                                                 'since': since, 'until': datetime.date.today().isoformat(),
                                                 'sort': 'latest'})
                    reqw = ur.Request(f'{pds}/xrpc/app.bsky.feed.searchPosts?{qw}',
                                      headers={'Authorization': f'Bearer {jwt}'})
                    with ur.urlopen(reqw, timeout=30, context=CTX) as rw:
                        v = bluesky_window_total(json.loads(rw.read()), win)
                    self.store.set_channel_baseline(tok, win, v, tag=tag)
                    if win == 'bluesky_vol7':
                        vol7 = v
                # D46: adjacent 30-day PRIOR window [t-60d, t-30d] — the vol30
                # delta gate compares DISJOINT 30-day buckets (curr [t-30,t] vs
                # prev [t-60,t-30]); a full-month prior cannot be reconstructed
                # from overlapping trailing reads, so it needs its own query.
                since30 = (datetime.date.today() - datetime.timedelta(days=60)).isoformat()
                until30 = (datetime.date.today() - datetime.timedelta(days=30)).isoformat()
                q30 = urllib.parse.urlencode({'q': f'"{tok}"', 'limit': '1',
                                              'since': since30, 'until': until30,
                                              'sort': 'latest'})
                req30 = ur.Request(f'{pds}/xrpc/app.bsky.feed.searchPosts?{q30}',
                                   headers={'Authorization': f'Bearer {jwt}'})
                with ur.urlopen(req30, timeout=30, context=CTX) as r30:
                    v30 = bluesky_window_total(json.loads(r30.read()), 'bluesky_vol30_prev')
                self.store.set_channel_baseline(tok, 'bluesky_vol30_prev', v30, tag=tag)
                # the research lead finding #3 (PR #6 review, 2026-11-26): the token is
                # only MEASURED once ALL its window queries succeeded. It used
                # to be marked measured right after the base search, so a
                # failed vol7/vol30/vol30_prev window left the token reported
                # as measured and channel_gaps never flagged the gap — even
                # though the D46 gate reads those windows. A failure anywhere
                # in this try block now propagates to the except below, the
                # token never enters `counts`, and T2 reports it unmeasured.
                # D13: evidence uses the provider's trailing-7-day count,
                # not the size of the latest-50 sample. Zero stays measured.
                counts[tok] = vol7
                for p in posts[:25]:
                    rec = p.get('record') or {}
                    self.store.add_sighting(
                        None, 'nationwide', tok, 'product', 'bluesky', utcnow(),
                        week=self.week,
                        detail=((rec.get('text') or ''))[:120],
                        uri=p.get('uri') or '',
                        engagement={k: p.get(k) for k in
                                    ('likeCount', 'repostCount', 'replyCount',
                                     'quoteCount') if p.get(k) is not None})
            except Exception as e:
                events.error(self.week, 'bluesky', f'searchPosts failed for {tok}', str(e)[:200])
            time.sleep(1.5)
        events.info(self.week, 'bluesky', f'pulled {len(counts)} tokens')
        return counts

    def ingest_bluesky(self, tokens, tag='baseline'):
        return self.pull_bluesky_counts(tokens, tag=tag)

    # ---- 4. Media Cloud ----
    def pull_media_counts(self, tokens):
        """Exact-phrase story counts per token (7-day window) → {token: count}."""
        if not cfg.MEDIACLOUD_TOKEN:
            events.warn(self.week, 'mediacloud', 'no token configured')
            return {}
        try:
            from mediacloud.api import SearchApi
            api = SearchApi(cfg.MEDIACLOUD_TOKEN)
        except Exception as e:
            events.error(self.week, 'mediacloud', f'client init failed: {e}')
            return {}
        counts = {}
        end = datetime.date.today()
        start7 = end - datetime.timedelta(days=8)
        for tok in tokens:   # D69: NO slice — same fix as pull_bluesky_counts
            try:
                c = api.story_count(f'"{tok}"', start_date=start7, end_date=end,
                                    collection_ids=[34412234])  # US national
                n = c.get('relevant', 0) if isinstance(c, dict) else 0
                counts[tok] = n
                self.store.set_channel_baseline(tok,'media_cloud',n,tag=self.week)
                if n > 0:
                    self.store.add_sighting(None, 'nationwide', tok, 'product', 'media_cloud',
                                            utcnow(), week=self.week,
                                            detail=f'{n} stories this week')
            except Exception as e:
                events.error(self.week, 'mediacloud', f'story_count failed for {tok}', str(e)[:200])
            time.sleep(32)  # 2 req/min pacing
        events.info(self.week, 'mediacloud', f'pulled {len(counts)} tokens')
        return counts

    def ingest_mediacloud(self, tokens):
        return self.pull_media_counts(tokens)

    # ---- 5. evidence vector ----
    def write_evidence(self, hashes, bluesky_counts, media_counts):
        # menu incidence per entity-metro from this week's sightings
        from collections import defaultdict
        menu_inc = defaultdict(lambda: defaultdict(int))
        # E4 (astra_pass): the fraction denominator = venues successfully READ
        # this capture. menu_bodies rows are written ONLY for status==ok
        # venues, so a metro's readable count is bodies per metro. A venue
        # whose fetch failed is UNKNOWN — it must not sit silently in the
        # denominator as if it were read and carried nothing (that would
        # manufacture a disappearance). Fallback to the active-venue count
        # when no bodies exist for the week (scratch/synthetic callers that
        # don't persist bodies) — the fallback keeps legacy callers behaving.
        readable = defaultdict(int)
        for r in self.store.db.execute(
                'SELECT metro, COUNT(DISTINCT venue_id) n FROM menu_bodies '
                'WHERE week=? GROUP BY metro', (self.week,)).fetchall():
            readable[r['metro']] = r['n']
        menu_total = defaultdict(int)
        for v in self.store.venues(active_only=True):
            menu_total[v['metro']] += 1
        for m, n in readable.items():
            menu_total[m] = n
        # B4 (astra_pass): menu incidence counts VENUES, not sighting rows.
        # A re-capture the same day or a multi-page venue (scan_menu fires per
        # page URL) stacks multiple rows for the same (metro, entity, venue) —
        # the old count inflated 1 venue to 2/1 or worse. Dedupe on
        # (metro, entity, venue_id); sighting rows collapse to one incidence.
        seen = set()
        # ASTRAPASS: read THIS capture's sightings only (week tag) — a
        # sub-daily re-capture must never inherit a prior capture's rows.
        for s in self.store.sightings_for_capture(self.week):
            if s['source'] != 'menu':
                continue
            key = (s['metro'], s['entity'], s['venue_id'])
            if key in seen:
                continue
            seen.add(key)
            menu_inc[s['metro']][s['entity']] += 1
        for metro, ents in menu_inc.items():
            for ent, n in ents.items():
                # D85/E3 (astra_pass): 0 = MEASURED zero only. The pull
                # functions write an entry for every token on success (0
                # included) and return {} / omit the token on failure — so
                # `.get(ent)` -> None means UNMEASURED (failed/partial pull),
                # stored as NULL; `.get(ent, 0)` previously erased the
                # distinction and a failed channel read as 'no attention'.
                self.store.set_evidence(self.week, metro, ent, n, menu_total[metro],
                                        bluesky_counts.get(ent),
                                        media_counts.get(ent), utcnow())
        # Zero means absent among THIS capture's readable menus, not a
        # disappearance from unread venues or from the entire market.
        for ent in self.store.entities():
            for metro,n in readable.items():
                if ent['entity'] not in menu_inc[metro]:
                    self.store.set_evidence(self.week,metro,ent['entity'],0,n,
                        bluesky_counts.get(ent['entity']),media_counts.get(ent['entity']),utcnow())


def channel_gaps(tokens, bluesky, media):
    """T2 (testing plan, 2026-11-25): which attention channels failed to
    return a value for a tracked drink this capture.

    The pull functions write an entry for every token they measured (0
    included) and return {} / omit the token on failure (D85), so a token
    with no entry is UNMEASURED. Returns {channel: {'state', 'missing'}}
    where state is 'dead' (nothing came back: missing creds, session or
    client failure) or 'partial' (some tokens failed). A measured zero is
    never a gap. Empty dict = both channels healthy."""
    gaps = {}
    if not tokens:
        return gaps
    for name, counts in (('bluesky', bluesky), ('media_cloud', media)):
        counts = counts or {}
        missing = [t for t in tokens if counts.get(t) is None]
        if missing:
            gaps[name] = {'state': 'dead' if len(missing) == len(tokens) else 'partial',
                          'missing': missing}
    return gaps


def run_week(week_tag: str, store_path=None):
    cfg.ensure_dirs()
    store = Store(store_path or cfg.STORE_PATH)
    events.bind(store)
    # the research lead finding #2 (PR #6 review, 2026-11-26): re-running a tag used to
    # MERGE with the first run — sightings are INSERT OR IGNORE with fresh
    # observed_at and menu_bodies upsert per venue, so sightings_for_capture
    # returned BOTH runs' rows and evidence read 3/4 while a re-run had only
    # 1/4. A re-run now REPLACES: purge the tag's prior sightings before the
    # new scan writes fresh ones (distinct tags untouched — a brand-new tag
    # has nothing to purge). Flags are cleared per-stage by the engine's
    # T1 clear (see flags.py); evidence rows are upserted (unique index).
    for table,col in (('sightings','week'),('menu_bodies','week'),('menu_reads','week'),
                      ('evidence','week'),('flags','week'),('reports','week'),
                      ('channel_baselines','tag'),('novel_context','week')):
        store.db.execute(f'DELETE FROM {table} WHERE {col}=?',(week_tag,))
    store.db.execute('DELETE FROM novel_tokens WHERE tag=? AND reviewed=0',(week_tag,))
    store.db.commit()
    ing = Ingester(store, week_tag)
    tokens = [e['entity'] for e in store.entities()]  # D44: ALL tracked entities every week (D66: no truncation for manually added tokens)
    from monitor.console import diagnostic_print
    diagnostic_print(f'[ingest {week_tag}] venues={len(store.venues())} tokens={tokens}')
    hashes = ing.ingest_menus()
    if not hashes:
        store.close()
        raise ValueError('No readable menus; checkpoint was not published')
    menu_gaps = len(hashes) < len(store.venues(active_only=True))
    # Option A (ratified 2026-11-29): radar floats were STAGED during scan
    # (no mid-scan cap refusal); admit them ONCE, spread-ranked — the
    # capture's real drinks (multi-venue) out-rank single-venue chrome by
    # construction, so later-scanned venues are never starved (diag-1129-c).
    ing.store.finalize_novel_queue(week_tag, ing._floats)
    ing._floats = []
    bsky = ing.ingest_bluesky(tokens, tag=week_tag)   # D42: week-scoped, baseline anchor preserved
    mc = ing.ingest_mediacloud(tokens)
    ing.write_evidence(hashes, bsky, mc)
    # T2: a dead or partial channel used to leave only NULLs behind and the
    # capture exited 0. Raise it: one error event per failed channel under
    # this tag (the app's audit log / banner reads it), and capture_run
    # ends the run INCOMPLETE (exit 22) — "red only when it's really red".
    gaps = channel_gaps(tokens, bsky, mc)
    for ch, g in gaps.items():
        events.error(week_tag, 'mediacloud' if ch == 'media_cloud' else 'bluesky',
                     f'channel {g["state"].upper()}: {ch} returned no value for '
                     f'{len(g["missing"])}/{len(tokens)} tracked drinks — stored as '
                     'unmeasured (D85); capture will end INCOMPLETE',
                     ', '.join(g['missing'])[:400])
    store.close()
    return {'week': week_tag, 'menus': len(hashes), 'bluesky': bsky, 'media': mc,
            'channel_gaps': gaps, 'menu_gaps': menu_gaps}
