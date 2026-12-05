"""monitor/status.py — per-capture status aggregation (Ruling 3, 2026-11-24).

Feeds the Status panel (Operations tab) with per-integration health for a
selected capture: menu fetch ratio, channel token/error counts, LLM report
rows, flag counts, store counts. Everything is derived from tables that
already exist (D74 seam events, evidence, flags, reports, snapshots,
channel_baselines) — no new sources, no capture changes.

Render semantics (resolved rulings):
- FAILED/partially-failed channel pulls are 'deg' (degraded) — NEVER
  'retried OK' (no retries — the back-end lead 2026-11-24).
- Post-D85, channel failure = 'unmeasured' (missing), distinct from a
  genuine 0.
- A clean capture = zero error rows for the tag (the testing lead's pass rule).
"""

from collections import defaultdict
import json

import monitor.config as cfg

# sources that indicate per-integration health in the events log
MENU_SRC = ('ingest',)
ERROR_LEVELS = ('error',)
WARN_LEVELS = ('warn',)


def _ev_errors(store, tag):
    """error rows for a tag by source."""
    out = defaultdict(int)
    for r in store.db.execute(
            'SELECT source, COUNT(*) n FROM events WHERE tag=? AND level=? '
            'GROUP BY source', (tag, 'error')):
        out[r['source']] = r['n']
    return out


def _ev_warns(store, tag):
    out = defaultdict(int)
    for r in store.db.execute(
            'SELECT source, COUNT(*) n FROM events WHERE tag=? AND level=? '
            'GROUP BY source', (tag, 'warn')):
        out[r['source']] = r['n']
    return out


def capture_status(store, tag):
    """Six-card status dict for `tag` (mirrors the mockup's STATUS shape).

    Returns a list of {ch, st, det} cards:
      st: 'ok' | 'deg' | 'pend' (like mockup: red only when really red).
    """
    cards = []
    errors = _ev_errors(store, tag)
    warns = _ev_warns(store, tag)

    reads = store.db.execute('SELECT metro,status,COUNT(*) n FROM menu_reads WHERE week=? GROUP BY metro,status',(tag,)).fetchall()
    panel = {}; readable = {}
    for row in reads:
        panel[row['metro']] = panel.get(row['metro'],0)+row['n']
        if row['status']=='ok': readable[row['metro']]=row['n']
    if not reads:
        # Legacy checkpoints did not retain fetch outcomes. Label uncertainty.
        panel = {r['metro']:r['n'] for r in store.db.execute("SELECT metro,MAX(menu_total) n FROM evidence WHERE week=? GROUP BY metro",(tag,))}
        readable = {r['metro']:r['n'] for r in store.db.execute("SELECT metro,COUNT(*) n FROM menu_bodies WHERE week=? AND trim(body)!='' GROUP BY metro",(tag,))}
    total=sum(panel.values()); fetched=sum(readable.values())
    cards.append({'ch':'Menu fetch','st':'ok' if reads and fetched==total else 'deg' if total else 'pend',
                  'det':(f'{fetched}/{total} readable menus' if reads else
                         f'{fetched} stored menu bodies · legacy evidence denominator {total}; '
                         'fetch coverage not recorded')})
    if panel:
        cards.append({'ch':'Panel coverage','st':'ok' if reads and fetched==total else 'deg',
                      'det':' · '.join(f'{m} {readable.get(m,0)}/{panel[m]}' for m in sorted(panel))+
                      (' — readable / panel. Menu prevalence uses readable menus; saturation requires half the full panel.'
                       if reads else ' — stored menu bodies / legacy evidence denominators; '
                       'not current-panel coverage.')})

    # ---- 2/3. Channels: tokens w/ baselines this tag, errors, refusals ----
    # D9 (#12 run 1, 2026-11-30): the channel key was 'media' in two
    # places that read DIFFERENT stores — the count query hit
    # channel_baselines.source ('media_cloud') while the error lookup hit
    # events.source ('mediacloud'). Both were fed 'media' so Media Cloud
    # always read '0/N tokens · 0 errors'. Fix: match each source key to
    # the table that holds it.
    for ch, err_key, label in (('bluesky_vol7', 'bluesky', 'Bluesky'),
                               ('media_cloud', 'mediacloud', 'Media Cloud')):
        n_tok = store.db.execute(
            'SELECT COUNT(DISTINCT token) n FROM channel_baselines '
            'WHERE tag=? AND source=?', (tag, ch)).fetchone()['n']
        # a full-count pull has one channel_baselines row per token
        total = len(store.entities(active_only=True))
        n_err = errors.get(err_key, 0)
        if total == 0:
            cards.append({'ch': label, 'st': 'pend',
                          'det': 'awaiting baseline freeze'})
        elif n_err or n_tok < total:
            cards.append({'ch': label, 'st': 'deg',
                          'det': f'{n_tok}/{total} tokens · {n_err} error(s); '
                                 'failed pulls logged unmeasured (D85)'})
        else:
            cards.append({'ch': label, 'st': 'ok',
                          'det': f'{n_tok}/{total} tokens · 0 errors '
                                 f'· 0 refusals'})

    # ---- 4. LLM reports: rows + error-status rows for the tag ----
    n_rows = store.db.execute(
        'SELECT COUNT(*) n FROM reports WHERE week=?', (tag,)).fetchone()['n']
    n_fail = store.db.execute(
        "SELECT COUNT(*) n FROM reports WHERE week=? AND status='error'",
        (tag,)).fetchone()['n']
    if n_rows == 0:
        cards.append({'ch': 'LLM reports', 'st': 'pend',
                      'det': 'D59 gate — no reports for a captured week '
                             '(or --reports not run)'})
    elif n_fail:
        cards.append({'ch': 'LLM reports', 'st': 'deg',
                      'det': f'{n_rows} rows · {n_fail} failed -> honest '
                             'error status row (R5/D63), never fabricated '
                             'prose'})
    else:
        cards.append({'ch': 'LLM reports', 'st': 'ok',
                      'det': f'{n_rows}/{n_rows} rows ok'})

    # ---- 5. Flag engine ----
    n_flags = store.db.execute(
        'SELECT COUNT(*) n FROM flags WHERE week=?', (tag,)).fetchone()['n']
    n_ents = store.db.execute(
        'SELECT COUNT(DISTINCT entity) n FROM flags WHERE week=?',
        (tag,)).fetchone()['n']
    if n_flags == 0:
        cards.append({'ch': 'Flag engine', 'st': 'pend',
                      'det': 'No flags for this checkpoint; inspect capture outcome and coverage.'})
    else:
        cards.append({'ch': 'Flag engine', 'st': 'ok',
                      'det': f'{n_ents} entities · {n_flags} channel-'
                             'qualified flags'})

    # ---- 6. Store ----
    n_tracked = len(store.entities(active_only=True))
    snap = store.db.execute(
        'SELECT manifest_sha FROM snapshots WHERE tag=? ORDER BY id DESC '
        'LIMIT 1', (tag,)).fetchone()
    n_unrev = store.db.execute(
        'SELECT COUNT(DISTINCT lower(token)) n FROM novel_tokens WHERE reviewed=0').fetchone()['n']
    snap_txt = ''
    if snap:
        sha = str(snap['manifest_sha'] or '').strip()
        snap_txt = f'data snapshot frozen · manifest {sha[:7]}' if sha \
            else 'data snapshot frozen (manifest not recorded)'
    cards.append({'ch': 'Store', 'st': 'ok',
                  'det': f'{n_tracked} tracked · '
                         + (snap_txt + ' · ' if snap_txt else '')
                         + f'queue {n_unrev}/{cfg.REVIEW_QUEUE_CAP}'})
    attempt=store.db.execute('SELECT * FROM capture_runs WHERE tag=? ORDER BY rowid DESC LIMIT 1',(tag,)).fetchone()
    if attempt:
        cards.insert(0,{'ch':'Latest capture attempt','st':'ok' if attempt['status']=='complete' else 'pend' if attempt['status'] in ('running','queued') else 'deg',
                        'det':('partial' if attempt['status']=='incomplete' else attempt['status'])+': '+attempt['message']+(' — previously saved checkpoint retained' if not attempt['published'] and store.has_capture(tag) else '')})
    return cards


# ---- A10 (2026-11-24): capture-console progress reader ----
# The landing console reads stage-boundary events while a capture is in
# flight. Stages (in run order): ingest, novel-context, flags, media-gate,
# bluesky-gate, reports, snapshot. Pacing floors for ETA estimation:
# menus 0.4s/venue, Bluesky 1.5s/token, Media Cloud 32s/token (measured,
# per spec §4). ETA is an ESTIMATE — "pacing floor included" per the mockup.

STAGE_PACING = {  # seconds expected per stage, rough floor
    'ingest': lambda: None,  # computed live from venue/token counts
    'novel-context': 90,     # bounded searchPosts + story_count (10 cands)
    'flags': 3,
    'media-gate': 5,
    'bluesky-gate': 5,
    'reports': 40,
    'snapshot': 10,
}


def console_state(store, tag=None, inflight=False):
    """(stage_name_or_idle, progress_lines) for the landing console.

    Reads stage STARTED/COMPLETE info events for the CURRENT capture (the
    tag of the in-flight run — passed by the caller from capture_inflight).
    Returns (current_stage, [lines]) where lines are ready-to-render.
    """
    if not tag:
        return ('idle', ['No capture running', 'idle'])
    rows = store.db.execute(
        "SELECT message, detail, created_at FROM events "
        "WHERE source='stage' AND tag=? ORDER BY id", (tag,)).fetchall()
    if not rows:
        return ('starting', [f'Capture "{tag}" starting…', ''])
    lines = []
    current = 'idle'
    for r in rows:
        msg = str(r['message'])
        det = str(r['detail'] or '')
        if msg.startswith('stage STARTED:'):
            current = msg.split(':', 1)[1].strip()
            lines.append([current, '', 'running'])
        elif msg.startswith('stage COMPLETE:'):
            name = msg.split(':', 1)[1].strip()
            dur = ''
            for part in det.split(';'):
                if part.startswith('duration_s='):
                    dur = f'{float(part.split("=", 1)[1]):.0f}s'
            lines.append([name, dur, 'done'])
    # last RUNNING line is the current stage
    currents = [l for l in lines if l[2] == 'running']
    return ((currents[-1][0] if currents else current), lines)
