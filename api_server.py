"""api_server.py — FastAPI server for the BevTrend Monitor (FastAPI build).

Serves the mockup-derived app page (assets/app.html) and exposes the
engine's pure functions as JSON endpoints. The page's JS adapter
(assets/fetchbridge.js) replaces the mockup's sample constants with real
data.

ZERO reimplementation: `import app` (app.py) provides every data/render
function & review action; the Gradio Blocks build at import is harmless
(launch is guarded by __main__). This file adds only HTTP routes.
"""
import datetime
import pathlib
import sys

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

import app as A                       # pure functions, no launch
from monitor.capture_lock import capture_inflight

BASE = pathlib.Path(__file__).resolve().parent
APP_HTML = BASE / 'assets' / 'app.html'

# ---- FastAPI app ----
app = FastAPI(title='BevTrend Monitor', docs_url=None, redoc_url=None)


@app.get('/', response_class=HTMLResponse)
def index():
    return FileResponse(APP_HTML)


@app.get('/api/state')
def state():
    tags = A.store_tags()
    latest = A.latest_tag()
    inflight, info = capture_inflight()
    n_unrev, n_q = A.queue_status()
    from monitor import capture_jobs as jobs
    attempt = jobs.state()
    return {
        'tags': tags, 'latest': latest, 'in_flight': inflight,
        'queue': {'unreviewed': n_unrev, 'total': n_q,
                  'cap': A.cfg.REVIEW_QUEUE_CAP},
        'data_state': latest, 'capture_info': info,
        'audit_tag': attempt['tag'] if attempt else latest,
        'captures': A.capture_times(),   # {tag: created_at} — real timestamps
    }


@app.get('/api/flags')
def flags(tag: str | None = None):
    rows, week = A.load_rows(tag)
    return {'week': week, 'rows': rows}


@app.get('/api/report')
def report(entity: str = None, tag: str | None = None, batch: bool = False):
    week = tag or A.latest_tag()
    # D3 (Issue #16, 2026-11-30): the capture-time BATCH report is now
    # fetchable — entity='__batch__' row via the batch=true flag.
    if batch:
        return {'entity': '__batch__', 'week': week, 'text': A.batch_text(week),
                'prov': A.report_provenance('__batch__', week)}
    return {'entity': entity, 'week': week, 'text': A.trend_text(entity, week),
            # D16 (#12 run 1, 2026-11-30): report provenance (E7, Rule 5) —
            # model/temperature/max_tokens/status were stored on every row
            # but never surfaced. The client renders the prov line.
            'prov': A.report_provenance(entity, week)}


@app.get('/api/drill')
def drill(entity: str = None, tag: str | None = None):
    week = tag or A.latest_tag()
    cur, prev = A.flag_drill(entity, week)
    return {'week': week, 'current': cur, 'previous': prev}


@app.get('/api/queue')
def queue(tag: str | None = None):
    week = tag or A.latest_tag()
    gate_txt, _, enabled = A.queue_gate(week)
    rows = _queue_dicts(week) if enabled else []
    return {'week': week,
            'gate': {'reason': gate_txt, 'enabled': enabled},
            'rows': rows}


def _queue_dicts(week=None):
    """Queue rows as dicts (mockup shape) — 10-col contract (§5c)."""
    store = A.Store(A.cfg.STORE_PATH)
    try:
        elev = {}
        for e in store.novel_elevations():
            elev.setdefault(e['token'].strip().lower(), e)
        ctx = {}
        # ASTRAPASS B (2026-11-25): dated fallback — when THIS capture is
        # unmeasured for a token, surface the most recent prior measured
        # context as '— (last known: <tag>: N)' instead of a bare '—' that
        # hides the history (report E4 principle: retain last observation,
        # clearly dated, excluded from fresh-change claims).
        last_known = {}
        for r in store.novel_context():   # all weeks — build the latest per token+channel
            key = r['token'].strip().lower()
            # normalize channel: novel_context stores 'media_cloud' but the
            # public contract uses 'media' (API else-branch); key uniformly
            ch = 'bluesky' if r['channel'] == 'bluesky' else 'media'
            cur = last_known.get(key, {})
            if ch not in cur or r['id'] > cur[ch]['id']:
                cur[ch] = {'id': r['id'], 'week': r['week'], 'count': r['count']}
                last_known[key] = cur
        for r in store.novel_context(week=week or None):
            key = r['token'].strip().lower()
            entry = ctx.setdefault(key, {'bluesky': None, 'media': None})
            if r['channel'] == 'bluesky':
                entry['bluesky'] = r['count']
            else:
                entry['media'] = r['count']

        def _ctx_val(c, ch, key):
            """Measured count for this capture; else dated last-known; else '—'."""
            if c.get(ch) is not None:
                return c[ch]
            prior = (last_known.get(key) or {}).get(ch)
            if prior and prior['week'] not in (None, '', week):
                return f'— (last known: {prior["week"]}: {prior["count"]})'
            return '—'
        metros = {}
        for r in store.db.execute(
                'SELECT token, metro FROM novel_tokens GROUP BY token, metro').fetchall():
            metros.setdefault(r['token'].strip().lower(), []).append(r['metro'])
        out = []
        for r in store.novel_summary(tag=week or None):
            tok = r['token']
            tk = tok.strip().lower()
            el = elev.get(tk)
            c = ctx.get(tk) or {}
            metro_txt = ', '.join(sorted(metros.get(tk, []))) or '—'
            out.append({
                'tok': tok,
                'grad': bool(el and el['klass'] == 'graduate'),
                'metro': metro_txt,
                # Astra-2 (2026-11-25): unclassified must not read as
                # measured-empty. Rows awaiting human elevation show
                # 'unclassified' explicitly (no auto-enrichment — R2/D80);
                # '—' would suggest a deliberate no-label.
                'klass': (el['klass'] if el else 'unclassified'),
                'known': (el['known_to_world'] if el else '—'),
                'rat': (el['rationale'] if el else '—'),
                'prev': 'not verified',
                'venues': r['venues'],
                'bluesky': _ctx_val(c, 'bluesky', tk),
                'media': _ctx_val(c, 'media', tk),
                'cat': (el['category'] if el and 'category' in el.keys() else 'other'),
            })
        return out
    finally:
        store.close()


@app.get('/api/watched')
def watched():
    rows = []
    for r in A.watched_set_rows():
        rows.append({
            'entity': r['entity'], 'type': r['type'],
            'state': r['state'],
            'freq': f"{r['baseline_freq']:.4g}" if r['baseline_freq'] else '—',
            'venues': str(r['baseline_venues']),
            'status': r.get('status', 'tracked'),
        })
    return {'rows': rows}


@app.get('/api/events')
def events(tag: str | None = None, level: str | None = None,
           limit: int = 50, offset: int = 0):
    # ui-port-issue8: REAL pagination (issue #8 item 6) — the UI pages the
    # audit log 50 at a time past the old fixed 200-row window; total lets
    # the client size the pager truthfully.
    limit = max(1, min(int(limit), 500))
    offset = max(0, int(offset))
    rows, total = A.event_rows(tag, level, limit=limit, offset=offset)
    return {'rows': [
        {
            'when': r['When (UTC)'][:16],
            'lvl': r['Level'], 'src': r['Source'], 'msg': r['Message'],
            'b': True,
        } for r in rows], 'total': total}


@app.get('/api/status')
def status(tag: str | None = None):
    week = tag or A.latest_tag()
    store = A.Store(A.cfg.STORE_PATH)
    try:
        cards = A.capture_status(store, week)
    finally:
        store.close()
    return {'rows': cards}


@app.get('/api/capture/state')
def capture_state(run_id: str | None = None):
    from monitor import capture_jobs as jobs
    run = jobs.state(run_id)
    return {'inflight':bool(run and run['status'] in jobs.ACTIVE), 'run':run,
            'info':run['message'] if run else 'No capture attempt recorded'}


class CaptureReq(BaseModel):
    tag: str = None


@app.post('/api/capture')
def capture(req: CaptureReq):
    # D71: operator-chosen tag; the mockup's single Capture button sends
    # '' (no tag field in the design) — default to today's ISO date, exactly
    # as launch_capture's previous caller did.
    tag = (req.tag or '').strip() or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H-%M-%S-%fZ')
    # A4 (astra_pass): launch_capture returns plain TEXT for refusals and an
    # HTML string for success — the bridge reads res.ok/res.msg (JSON), so
    # every press threw on r.json() and rendered a generic 'failed' refusal.
    # The endpoint now wraps the preconditions itself: (ok, reason, exit_code)
    # from capture_guard + the in-flight check, so refusals arrive as
    # {ok:false, msg} with the REAL reason and success enters the bridge's
    # polling path.
    inflight, info = A.capture_inflight()
    if inflight:
        return {'ok': False,
                'msg': f'Capture already in flight ({info}) — one capture at a time.',
                'exit': 23}
    store = A.Store(A.cfg.STORE_PATH)
    try:
        from monitor.controls import capture_guard
        ok, reason, rc = capture_guard(store, tag=tag)
    finally:
        store.close()
    if not ok:
        from monitor import events
        with events.destination(A.cfg.STORE_PATH):
            events.error(tag,'capture',f'Capture refused: {reason}')
        return {'ok': False, 'msg': f'Capture refused: {reason}', 'exit': rc}
    out = A.launch_capture(tag)
    return out if isinstance(out,dict) else {'ok':False,'msg':out}


class ReviewReq(BaseModel):
    action: str            # promote | vocab | dismiss
    choice: str            # 'id — token' or token
    canonical: str = ''
    aliases: str = ''
    etype: str = 'product'
    note: str = ''
    category: str = 'other'
    confirm: bool = False


@app.post('/api/review')
def review(req: ReviewReq):
    if not req.confirm:
        return {'ok': False, 'msg': 'Confirmation required — nothing auto-approves.'}
    try:
        # A1 (astra_pass): the handlers expect 'id — token' (Gradio contract
        # via unreviewed_tokens); the mockup bridge posts the token name.
        # Resolve the token -> latest unreviewed row id server-side, so the
        # wire format stays token-only while the engine contract is honored.
        choice = req.choice
        if ' — ' not in choice:
            store = A.Store(A.cfg.STORE_PATH)
            try:
                row = store.db.execute(
                    'SELECT id FROM novel_tokens WHERE lower(token)=lower(?) '
                    'AND reviewed=0 ORDER BY id DESC LIMIT 1', (choice,)).fetchone()
            finally:
                store.close()
            if row is None:
                return {'ok': False, 'msg': f'no unreviewed candidate for "{choice}"'}
            choice = f'{row["id"]} — {choice}'
        if req.action == 'promote':
            ok, msg = A.do_promote(choice, req.canonical,
                                   req.aliases, req.etype,
                                   req.note, True)
            return {'ok': ok, 'msg': msg}
        if req.action == 'vocab':
            ok, msg = A.do_vocab_add(choice, req.category, req.note, True)
            return {'ok': ok, 'msg': msg}
        if req.action == 'dismiss':
            ok, msg = A.do_dismiss(choice, req.category, req.note, True)
            return {'ok': ok, 'msg': msg}
        return {'ok': False, 'msg': f'Unknown action {req.action}'}
    except Exception as e:
        return {'ok': False, 'msg': str(e)}


class WatchReq(BaseModel):
    entity: str
    etype: str = 'product'
    state: str = 'novel'
    freq: float = None
    note: str = ''
    confirm: bool = False


@app.post('/api/watch')
def watch(req: WatchReq):
    if not req.confirm:
        return {'ok': False, 'msg': 'Confirmation required — nothing auto-approves.'}
    try:
        ok, msg = A.do_add(req.entity, '', req.etype, req.note,
                           req.state, req.freq, True, True, True)
        return {'ok': ok, 'msg': msg}
    except Exception as e:
        return {'ok': False, 'msg': str(e)}


class RetireReq(BaseModel):
    entity: str
    category: str = 'other'
    note: str = ''
    confirm: bool = False


@app.post('/api/retire')
def retire(req: RetireReq):
    if not req.confirm:
        return {'ok': False, 'msg': 'Confirmation required — nothing auto-approves.'}
    try:
        ok, msg = A.do_retire(req.entity, req.category, req.note, True)
        return {'ok': ok, 'msg': msg}
    except Exception as e:
        return {'ok': False, 'msg': str(e)}


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='127.0.0.1', port=7861)
