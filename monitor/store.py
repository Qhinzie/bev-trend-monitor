"""monitor/store.py — SQLite store for the trend monitor.

Schema (spec §4/§5): venues, entities (typed + canonical + aliases), sightings
log (the radar — no threshold), per-capture evidence vectors, flags, snapshots.

The store is the persisted history: snapshot-aware (each capture passes
freeze dated copies — capture tags are ANY operator-chosen label per D71,
no week sequence implied). All writes go through this module.
"""
import sqlite3, json, os, datetime, hashlib


def utcnow():
    # microseconds: two bluesky posts in the same second must not collide on
    # the UNIQUE(venue_id, entity_id, observed_at, source) dedup (D44 fix)
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='microseconds')


SCHEMA = """
CREATE TABLE IF NOT EXISTS capture_runs (
    run_id TEXT PRIMARY KEY, tag TEXT NOT NULL, status TEXT NOT NULL,
    stage TEXT DEFAULT 'starting', pid INTEGER, started_at TEXT NOT NULL,
    finished_at TEXT, message TEXT DEFAULT '', exit_code INTEGER,
    published INTEGER DEFAULT 0, snapshot_saved INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS menu_reads (
    week TEXT NOT NULL, venue_id INTEGER NOT NULL, metro TEXT NOT NULL,
    status TEXT NOT NULL, detail TEXT DEFAULT '', PRIMARY KEY(week,venue_id)
);
CREATE TABLE IF NOT EXISTS venues (
    venue_id INTEGER PRIMARY KEY,
    metro TEXT NOT NULL,
    name TEXT NOT NULL,
    stratum TEXT,
    menu_url TEXT,
    menu_class TEXT,
    status TEXT DEFAULT 'active',
    coverage TEXT,
    added_at TEXT
);
CREATE TABLE IF NOT EXISTS entities (
    entity_id INTEGER PRIMARY KEY,
    entity TEXT NOT NULL UNIQUE,          -- canonical name
    entity_type TEXT NOT NULL,            -- ingredient | technique | product | flavor | composite
    aliases TEXT DEFAULT '[]',            -- json list
    constituents TEXT DEFAULT '[]',       -- json list
    initial_state TEXT,                   -- established | emerging-at-baseline | dormant | novel
    baseline_freq REAL,                   -- corpus share at baseline
    created_at TEXT,
    retired_at TEXT                       -- D69: soft-retire timestamp; NULL = active
);
CREATE TABLE IF NOT EXISTS sightings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    venue_id INTEGER,
    metro TEXT,
    entity_id INTEGER,
    entity TEXT,
    entity_type TEXT,
    source TEXT,                          -- menu | bluesky | media_cloud | seed
    week TEXT,                            -- capture tag (ASTRAPASS): the raw log
                                          -- is capture-scoped; evidence reads
                                          -- only THIS capture's sightings, so
                                          -- sub-daily re-captures (D69/D71
                                          -- operator-chosen cadence) can never
                                          -- inherit a prior capture's rows.
    observed_at TEXT,
    detail TEXT DEFAULT '',               -- context (e.g. menu segment)
    uri TEXT DEFAULT '',                  -- D44: post URI (bluesky) for dedup + citation
    UNIQUE(venue_id, entity_id, observed_at, source)
);
CREATE TABLE IF NOT EXISTS evidence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    week TEXT,                            -- capture tag: ANY operator-chosen label
    metro TEXT,
    entity TEXT,
    menu_incidence INTEGER DEFAULT 0,
    menu_total INTEGER DEFAULT 0,
    bluesky_count INTEGER DEFAULT 0,
    media_count INTEGER DEFAULT 0,
    observed_at TEXT
);
CREATE TABLE IF NOT EXISTS flags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    week TEXT,
    entity TEXT,
    flag TEXT,                            -- emerging | adopting | diffusing | saturating
    lifecycle TEXT,
    evidence TEXT DEFAULT '[]',           -- json: trigger rows
    computed_at TEXT
);
CREATE TABLE IF NOT EXISTS channel_baselines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT NOT NULL,
    source TEXT NOT NULL,                 -- bluesky | media_cloud
    count INTEGER NOT NULL,
    pulled_at TEXT NOT NULL,
    tag TEXT DEFAULT 'baseline',          -- the snapshot this anchors
    UNIQUE(token, source, tag)
);
CREATE TABLE IF NOT EXISTS menu_bodies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    venue_id INTEGER NOT NULL,
    venue TEXT,
    metro TEXT,
    week TEXT NOT NULL,                   -- capture tag: ANY operator-chosen label (baseline, week1, 2026-11-25, ...)
    sha256 TEXT NOT NULL,
    body TEXT NOT NULL,
    captured_at TEXT NOT NULL,
    UNIQUE(venue_id, week)
);
CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    week TEXT NOT NULL,
    entity TEXT NOT NULL,
    prompt_hash TEXT,                     -- sha256 of the prompt (reproducibility)
    model TEXT,
    temperature REAL,
    max_tokens INTEGER,
    text TEXT,                            -- report body (or error note)
    status TEXT DEFAULT 'ok',             -- ok | error
    created_at TEXT,
    UNIQUE(week, entity)
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tag TEXT DEFAULT '',
    source TEXT NOT NULL,                 -- ingest | bluesky | mediacloud | flags | report | snapshot
    level TEXT NOT NULL,                  -- info | warn | error
    message TEXT NOT NULL,
    detail TEXT DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS novel_tokens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tag TEXT NOT NULL,                    -- capture tag: ANY operator-chosen label
    token TEXT NOT NULL,
    metro TEXT NOT NULL,
    venue TEXT DEFAULT '',
    phrase TEXT DEFAULT '',               -- raw matched phrase with context
    count INTEGER DEFAULT 0,
    reviewed INTEGER DEFAULT 0,           -- 0 = unreviewed candidate
    note TEXT DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_novel_tokens ON novel_tokens (tag, token);
-- B2 (2026-11-26, Fresh-Clone Review): novel_elevation was only created by
-- scripts/llm_elevate.py, so a fresh seed (which never runs llm_elevate)
-- lacked the table and /api/queue 500'd on store.novel_elevations(). The
-- table is now part of SCHEMA; llm_elevate's CREATE IF NOT EXISTS is a no-op.
CREATE TABLE IF NOT EXISTS novel_elevation (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT NOT NULL, week TEXT, batch_id TEXT, klass TEXT,
    known_to_world TEXT, rationale TEXT, created_at TEXT
);
CREATE TABLE IF NOT EXISTS novel_context (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT NOT NULL,
    channel TEXT NOT NULL,                -- bluesky | media_cloud
    count INTEGER DEFAULT 0,
    detail TEXT DEFAULT '',               -- top titles/post texts (json)
    week TEXT DEFAULT '',
    pulled_at TEXT NOT NULL,
    UNIQUE(token, channel, week)
);
CREATE TABLE IF NOT EXISTS media_baselines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT NOT NULL,
    month TEXT NOT NULL,                  -- YYYYMM
    count INTEGER NOT NULL,
    pulled_at TEXT NOT NULL,
    UNIQUE(token, month)
);
CREATE INDEX IF NOT EXISTS idx_media_baselines ON media_baselines (token);
CREATE TABLE IF NOT EXISTS snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tag TEXT UNIQUE,                      -- capture tag: ANY operator-chosen label
    created_at TEXT,
    manifest_sha TEXT
);
"""


class Store:
    def __init__(self, path):
        self.path = path
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self._migrate()
        self.db.commit()

    def _migrate(self):
        """D44: add sightings.uri to pre-existing databases (fresh DBs get it
        from SCHEMA). Partial unique index: bluesky URIs dedup; empty strings
        on menu/media rows are ignored for uniqueness.
        D69: add entities.retired_at (soft-retire support).
        ASTRAPASS: add sightings.week (capture-scoped raw log). Existing rows
        pre-date the column and are left NULL — they belong to captures already
        recorded in `evidence`, and a NULL week never matches a capture's
        evidence-write filter, so legacy rows are inert but preserved."""
        cols = [r['name'] for r in self.db.execute('PRAGMA table_info(sightings)').fetchall()]
        if 'uri' not in cols:
            self.db.execute("ALTER TABLE sightings ADD COLUMN uri TEXT DEFAULT ''")
        if 'week' not in cols:
            self.db.execute('ALTER TABLE sightings ADD COLUMN week TEXT')
        self.db.execute(
            'CREATE UNIQUE INDEX IF NOT EXISTS idx_sightings_uri '
            "ON sightings(uri) WHERE uri != ''")
        ecols = [r['name'] for r in self.db.execute('PRAGMA table_info(entities)').fetchall()]
        if 'retired_at' not in ecols:
            self.db.execute('ALTER TABLE entities ADD COLUMN retired_at TEXT')
        # T1/the research lead-1 (2026-11-26): ONE evidence row per (capture tag, metro,
        # entity). The unique index makes set_evidence's upsert actually
        # replace; without it, re-running a tag appended a second row per
        # entity-metro (inflating prior counts and the app's rows). Distinct
        # tags — including several captures on the same day (D71) — stay
        # distinct rows. De-dupe keeps the EARLIEST id (capture order =
        # evidence MIN(id), D86) but the LATEST values, per the research lead's review —
        # keeping MAX(id) would move a re-run tag to the end of the sequence.
        has_idx = self.db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='index' "
            "AND name='idx_evidence_capture'").fetchone()
        if not has_idx:
            # Kept row = MIN(id) (earliest = original position in capture
            # order); values copied from the NEWEST duplicate so a re-run's
            # data wins (the research lead finding #1: "earliest id with latest values").
            self.db.execute(
                'UPDATE evidence SET '
                'menu_incidence=(SELECT e2.menu_incidence FROM evidence e2 '
                '  WHERE e2.week=evidence.week AND e2.metro=evidence.metro '
                '  AND e2.entity=evidence.entity ORDER BY e2.id DESC LIMIT 1), '
                'menu_total=(SELECT e2.menu_total FROM evidence e2 '
                '  WHERE e2.week=evidence.week AND e2.metro=evidence.metro '
                '  AND e2.entity=evidence.entity ORDER BY e2.id DESC LIMIT 1), '
                'bluesky_count=(SELECT e2.bluesky_count FROM evidence e2 '
                '  WHERE e2.week=evidence.week AND e2.metro=evidence.metro '
                '  AND e2.entity=evidence.entity ORDER BY e2.id DESC LIMIT 1), '
                'media_count=(SELECT e2.media_count FROM evidence e2 '
                '  WHERE e2.week=evidence.week AND e2.metro=evidence.metro '
                '  AND e2.entity=evidence.entity ORDER BY e2.id DESC LIMIT 1), '
                'observed_at=(SELECT e2.observed_at FROM evidence e2 '
                '  WHERE e2.week=evidence.week AND e2.metro=evidence.metro '
                '  AND e2.entity=evidence.entity ORDER BY e2.id DESC LIMIT 1) '
                'WHERE id IN (SELECT MIN(id) FROM evidence '
                'GROUP BY week, metro, entity)')
            self.db.execute(
                'DELETE FROM evidence WHERE id NOT IN ('
                'SELECT MIN(id) FROM evidence GROUP BY week, metro, entity)')
            self.db.execute(
                'CREATE UNIQUE INDEX idx_evidence_capture '
                'ON evidence(week, metro, entity)')

    def close(self):
        self.db.close()

    # ---- venues ----
    def upsert_venue(self, metro, name, stratum, menu_url, menu_class, coverage=None, status='active'):
        cur = self.db.execute(
            'INSERT INTO venues (metro, name, stratum, menu_url, menu_class, coverage, status, added_at) '
            'VALUES (?,?,?,?,?,?,?,?) '
            'ON CONFLICT(venue_id) DO UPDATE SET menu_url=excluded.menu_url, menu_class=excluded.menu_class, '
            'status=excluded.status',
            (metro, name, stratum, menu_url, menu_class, coverage, status, utcnow()))
        self.db.commit()
        return cur.lastrowid

    def venues(self, metro=None, active_only=False):
        q = 'SELECT * FROM venues'
        conds = []
        if metro:
            conds.append('metro=?')
        if active_only:
            conds.append("status='active'")
        if conds:
            q += ' WHERE ' + ' AND '.join(conds)
        return self.db.execute(q, (metro,) if metro else ()).fetchall()

    # ---- entities ----
    def upsert_entity(self, entity, entity_type, aliases=None, constituents=None,
                      initial_state=None, baseline_freq=None):
        self.db.execute(
            'INSERT INTO entities (entity, entity_type, aliases, constituents, initial_state, baseline_freq, created_at) '
            'VALUES (?,?,?,?,?,?,?) '
            'ON CONFLICT(entity) DO UPDATE SET entity_type=excluded.entity_type, aliases=excluded.aliases, '
            'constituents=excluded.constituents',
            (entity, entity_type, json.dumps(aliases or []), json.dumps(constituents or []),
             initial_state, baseline_freq, utcnow()))
        self.db.commit()

    def entities(self, active_only=True):
        # D69: active_only filters retired trends (retired_at IS NULL).
        # Default TRUE so every consumer (gates, ingest, calibrate, channels)
        # automatically stops querying retired trends. Pass active_only=False
        # for archive/history reads.
        if active_only:
            return self.db.execute("SELECT * FROM entities WHERE retired_at IS NULL").fetchall()
        return self.db.execute('SELECT * FROM entities').fetchall()

    def retire_entity(self, entity, vocab_category='', note='', tag='dismiss'):
        """D69: soft-retire a tracked trend.

        Sets retired_at; writes a `dismiss` audit event. The canonical name
        remains in `entities` (retention: sightings/evidence/reports are
        text-linked and survive). Moving the token into vocabulary.<category>
        is the CALLER's responsibility (vocabulary file write) — this method
        owns the DB side + audit trail. Aliases stay archived in the row.
        """
        row = self.db.execute("SELECT * FROM entities WHERE entity=? AND retired_at IS NULL",
                              (entity,)).fetchone()
        if row is None:
            return False
        self.db.execute("UPDATE entities SET retired_at=? WHERE entity_id=?",
                        (utcnow(), row['entity_id']))
        self.log_event(tag, 'retire', 'info', f'trend retired: {entity}',
                       json.dumps({'vocab_category': vocab_category, 'note': note}))
        self.db.commit()
        return True

    def entity_id(self, entity):
        row = self.db.execute('SELECT entity_id FROM entities WHERE entity=?', (entity,)).fetchone()
        return row['entity_id'] if row else None

    # ---- sightings ----
    def add_sighting(self, venue_id, metro, entity, entity_type, source, observed_at,
                     detail='', uri='', engagement=None, week=None):
        """Record an occurrence. `uri` dedups bluesky posts (D44); `engagement`
        ({likes,reposts,replies,quotes}) is folded into detail as JSON when
        present so citation-grade signals survive ingest.
        `week` (ASTRAPASS) = the CAPTURE TAG the sighting belongs to — the raw
        log is capture-scoped so evidence writes read only their own capture's
        rows. Backwards-compatible default None (legacy callers/tests)."""
        eid = self.entity_id(entity)
        if eid is None:
            self.upsert_entity(entity, entity_type)
            eid = self.entity_id(entity)
        if engagement:
            try:
                meta = json.dumps(engagement)
                detail = f'{detail} |eng| {meta}' if detail else meta
            except (TypeError, ValueError):
                pass  # keep plain detail on serialization failure
        self.db.execute(
            'INSERT OR IGNORE INTO sightings (venue_id, metro, entity_id, entity, entity_type, source, week, observed_at, detail, uri) '
            'VALUES (?,?,?,?,?,?,?,?,?,?)',
            (venue_id, metro, eid, entity, entity_type, source, week, observed_at, detail, uri))
        self.db.commit()

    def sightings_for_capture(self, week):
        """All sighting rows recorded under ONE capture tag. ASTRAPASS: the
        capture-scoped read — sub-daily re-captures (D69/D71) never inherit
        another capture's rows because each write carries its own tag."""
        return self.db.execute(
            'SELECT * FROM sightings WHERE week=?', (week,)).fetchall()

    # ---- evidence ----
    def set_evidence(self, week, metro, entity, menu_incidence, menu_total,
                     bluesky_count, media_count, observed_at):
        # the research lead finding #1 (PR #6 review, 2026-11-26): INSERT OR REPLACE
        # deletes the old row and inserts a NEW id, so re-running an older
        # capture moved it to the END of capture order (evidence MIN(id) =
        # capture sequence — D86 lag / Emerging prior depend on it). The
        # upsert keeps the row id: order preserved, values replaced.
        self.db.execute(
            'INSERT INTO evidence (week, metro, entity, menu_incidence, menu_total, '
            'bluesky_count, media_count, observed_at) VALUES (?,?,?,?,?,?,?,?) '
            'ON CONFLICT(week, metro, entity) DO UPDATE SET '
            'menu_incidence=excluded.menu_incidence, menu_total=excluded.menu_total, '
            'bluesky_count=excluded.bluesky_count, media_count=excluded.media_count, '
            'observed_at=excluded.observed_at',
            (week, metro, entity, menu_incidence, menu_total, bluesky_count, media_count, observed_at))
        self.db.commit()

    def evidence(self, week=None):
        q = 'SELECT * FROM evidence'
        if week:
            q += ' WHERE week=?'
            return self.db.execute(q, (week,)).fetchall()
        return self.db.execute(q).fetchall()

    # ---- flags ----
    def set_flag(self, week, entity, flag, lifecycle, evidence):
        self.db.execute(
            'INSERT INTO flags (week, entity, flag, lifecycle, evidence, computed_at) VALUES (?,?,?,?,?,?)',
            (week, entity, flag, lifecycle, json.dumps(evidence), utcnow()))
        self.db.commit()

    def clear_flags(self, week, flag_types):
        """T1 (2026-11-26): delete one capture's flags of the given types
        before recompute, so re-running a tag replaces its flags instead of
        appending a second copy. Each flag stage clears only the types it
        writes (menu-path vs the two gate flags)."""
        marks = ','.join('?' * len(flag_types))
        self.db.execute(f'DELETE FROM flags WHERE week=? AND flag IN ({marks})',
                        (week, *flag_types))
        self.db.commit()

    def flags(self, week=None):
        q = 'SELECT * FROM flags'
        if week:
            q += ' WHERE week=?'
            return self.db.execute(q, (week,)).fetchall()
        return self.db.execute(q).fetchall()

    # ---- snapshots ----
    def log_event(self, tag, source, level, message, detail=''):
        self.db.execute(
            'INSERT INTO events (tag, source, level, message, detail, created_at) VALUES (?,?,?,?,?,?)',
            (tag, source, level, message, detail, utcnow()))
        self.db.commit()

    def events(self, tag=None, level=None, limit=200, offset=0):
        q = 'SELECT * FROM events'
        conds, args = [], []
        if tag:
            conds.append('tag=?')
            args.append(tag)
        if level:
            conds.append('level=?')
            args.append(level)
        if conds:
            q += ' WHERE ' + ' AND '.join(conds)
        q += ' ORDER BY id DESC LIMIT ? OFFSET ?'
        args += [limit, offset]
        return self.db.execute(q, args).fetchall()

    def event_count(self, tag=None, level=None):
        """Total events matching the same filters as events() — the
        pagination ceiling for /api/events (ui-port-issue8: real paging,
        not a client-side slice of a fixed 200-row window)."""
        q = 'SELECT COUNT(*) c FROM events'
        conds, args = [], []
        if tag:
            conds.append('tag=?')
            args.append(tag)
        if level:
            conds.append('level=?')
            args.append(level)
        if conds:
            q += ' WHERE ' + ' AND '.join(conds)
        return self.db.execute(q, args).fetchone()['c']

    def add_novel_token(self, tag, token, metro, venue='', phrase='', count=1, note=''):
        # D71 (2026-11-21): a token already REVIEWED (promoted or dismissed)
        # is never re-floated. Unreviewed re-floats across captures still insert
        # (they accumulate until review; the bounded batch consumes them).
        # ASTRAPASS-1: fold to lowercase at write. The channels (menu textmatch
        # re.IGNORECASE, Media Cloud + Bluesky quoted exact-phrase search) all
        # fold case; novel_tokens must store the same canonical case or the
        # review queue splits one drink into two items ('Cheese' vs 'cheese').
        # Phrase keeps the menu's original text (display/context only).
        token = str(token).strip().lower()
        row = self.db.execute(
            "SELECT id FROM novel_tokens WHERE lower(token)=lower(?) AND reviewed=1 LIMIT 1",
            (token,)).fetchone()
        if row is not None:
            return 'dup_reviewed'
        # D71 (2026-11-21): TOMBSTONES are authoritative — a dismissed token
        # never re-enters the review queue, even if its novel_tokens row was
        # pruned. Read from vocabulary.json tombstones so the guard survives
        # cleanup. 'analyzed, not reviewable' class.
        # D73 (2026-11-21) matching model — blast-radius control:
        #   SINGLE-WORD tombstones match EXACTLY (case-insensitive) only:
        #   'black' refuses the token 'black', NEVER 'black manhattan'.
        #   MULTI-WORD tombstones match as WORD-BOUNDARY phrases:
        #   'moscow mule' refuses 'virgin moscow mule' but never 'mule' alone.
        #   (word_boundary_hits semantics = word-boundary regex, not substring.)
        try:
            import pathlib as _pl, json as _json, re as _re
            _vp = _pl.Path(_pl.Path(__file__).resolve().parents[1]) / 'scripts' / 'vocabulary.json'
            if _vp.exists():
                _v = _json.loads(_vp.read_text())
                _tok = str(token).strip().lower()
                for tb in _v.get('tombstones', []):
                    _term = str(tb.get('term', '')).strip()
                    if not _term:
                        continue
                    _t = _term.lower()
                    if ' ' in _t:
                        # multi-word tombstone: word-boundary phrase match
                        _pat = r'(?<![a-z0-9])' + _re.escape(_t) + r'(?![a-z0-9])'
                        if _re.search(_pat, _tok):
                            return 'tombstoned'
                    else:
                        # single-word tombstone: EXACT match only
                        if _t == _tok:
                            return 'tombstoned'
        except Exception:
            pass  # guard is best-effort; the reviewed-flag check above still holds
        # D71-hardening (2026-11-21): hard cap on the UNREVIEWED review queue.
        # When at cap, new floats are REFUSED — the queue is unbounded only by
        # human review (promote/dismiss drain it). Return 'queue_full' so the
        # caller can surface a UI error distinct from the events-log entry.
        # E17 (2026-11-29, real-capture fix): the cap counts DISTINCT tokens,
        # not raw rows — the queue is one row per TOKEN per the UI contract,
        # but every venue×phrase inserts its own row, so a venue GROUP
        # (William Vale: 6 venues × 5 phrases) filled 25/25 rows (~5 distinct
        # drinks) and starved later floats ("Asahi", "Smoked Maple Old
        # Fashioned" refused queue_full). Distinct-token counting matches the
        # D80 guard + novel_summary's display UNIT.
        import monitor.config as cfg
        n_unreviewed = self.db.execute(
            'SELECT COUNT(DISTINCT lower(token)) c FROM novel_tokens '
            'WHERE reviewed=0').fetchone()['c']
        if n_unreviewed >= cfg.REVIEW_QUEUE_CAP:
            return 'queue_full'
        self.db.execute(
            'INSERT INTO novel_tokens (tag, token, metro, venue, phrase, count, reviewed, note, created_at) '
            'VALUES (?,?,?,?,?,?,0,?,?)',
            (tag, token, metro, venue, phrase, count, note, utcnow()))
        self.db.commit()
        return 'added'

    def novel_tokens(self, tag=None, unreviewed_only=False, limit=500):
        q = 'SELECT * FROM novel_tokens'
        conds, args = [], []
        if tag:
            conds.append('tag=?')
            args.append(tag)
        if unreviewed_only:
            conds.append('reviewed=0')
        if conds:
            q += ' WHERE ' + ' AND '.join(conds)
        q += ' ORDER BY id DESC LIMIT ?'
        args.append(limit)
        return self.db.execute(q, args).fetchall()

    def finalize_novel_queue(self, tag, floats_capture):
        """Option A (ratified 2026-11-29): defer + rank review-queue fill.

        Radar floats during a capture were previously admitted one-by-one
        (first-come by scan order) — a dense group scanning early (William
        Vale, 24 single-venue chrome terms) filled the 25 distinct-token
        cap and later-scanned real drinks ('asahi', 'house margarita')
        were refused queue_full (diag-1129-c, 31 refusals: E17 fixed the
        unit, not the allocation). This pass runs ONCE after the capture's
        scans complete: it ranks the capture's floats by SPREAD (venues
        DESC, metros DESC, rows DESC — the same order the queue displays)
        and admits up to REVIEW_QUEUE_CAP distinct tokens. Floats that
        rank below the cap are logged as 'ranked out' events — nothing
        silent, no mid-scan refusal.

        floats_capture: iterable of (token, metro, venue, phrase, count).
        Reads existing unreviewed tokens (pre-existing queue) so the cap
        applies across captures; tombstones/dup-reviewed still refuse via
        add_novel_token per admitted token.
        """
        import monitor.config as cfg
        from monitor import events
        n_unreviewed = self.db.execute(
            'SELECT COUNT(DISTINCT lower(token)) c FROM novel_tokens '
            'WHERE reviewed=0').fetchone()['c']
        cap_room = max(0, cfg.REVIEW_QUEUE_CAP - n_unreviewed)
        # aggregate staged floats: fold case, track spread
        from collections import defaultdict
        by_token = defaultdict(lambda: {'venues': set(), 'metros': set(),
                                        'rows': [], 'count': 0})
        for token, metro, venue, phrase, count in floats_capture:
            tok = str(token).strip().lower()
            agg = by_token[tok]
            agg['venues'].add(venue or '')
            agg['metros'].add(metro or '')
            agg['rows'].append((metro, venue, phrase, count))
            agg['count'] += int(count or 1)
        ranked = sorted(by_token.items(),
                        key=lambda kv: (-len(kv[1]['venues']),
                                        -len(kv[1]['metros']),
                                        -kv[1]['count'],
                                        kv[0]))
        admitted, ranked_out = [], []
        for tok, agg in ranked:
            if len(admitted) >= cap_room:
                ranked_out.append(tok)
                continue
            rc = self.add_novel_token(
                tag, tok, agg['rows'][0][0], venue=agg['rows'][0][1],
                phrase=agg['rows'][0][2], count=agg['rows'][0][3],
                note='radar candidate — unreviewed')
            if rc == 'added':
                admitted.append(tok)
                # remaining rows of the same token carry the venue spread
                for metro, venue, phrase, count in agg['rows'][1:]:
                    self.add_novel_token_unchecked(
                        tag, tok, metro, venue=venue, phrase=phrase, count=count)
            else:
                # tombstoned / dup_reviewed / queue raced — rank it out
                ranked_out.append(tok)
        if ranked_out:
            events.warn(tag, 'radar',
                        f'novel queue ranked out {len(ranked_out)} float(s) '
                        f'below the cap ({cfg.REVIEW_QUEUE_CAP}) — not admitted',
                        ', '.join(ranked_out)[:400])
        return {'admitted': admitted, 'ranked_out': ranked_out}

    def add_novel_token_unchecked(self, tag, token, metro, venue='', phrase='', count=1, note=''):
        """Insert a float row with NO cap/tombstone/dup checks — used by
        finalize_novel_queue to preserve an admitted token's venue spread.
        Token already validated there; this is the raw row write."""
        self.db.execute(
            'INSERT INTO novel_tokens (tag, token, metro, venue, phrase, count, reviewed, note, created_at) '
            'VALUES (?,?,?,?,?,?,0,?,?)',
            (tag, str(token).strip().lower(), metro, venue, phrase, count, note, utcnow()))
        self.db.commit()

    def novel_summary(self, tag=None, limit=300):
        """Aggregate candidate tokens: venues, metros, first seen.

        ASTRAPASS-1: aggregates on lower(token) so case variants ('Cheese' /
        'cheese') collapse into one candidate — tokens are folded at write
        (add_novel_token) and presented folded throughout the queue.

        Queue semantics fix (2026-11-28, capture-test noise): the Review
        Queue renders UNREVIEWED candidates ONLY (reviewed=0). The D69
        archive marks food/chrome floats as reviewed — those are history,
        not the queue; before this filter the display served all ~300
        archived rows forever (cheese, caesar salad, chips... on top of
        every new capture's floats). Matches the D80 queue-empty guard,
        which also counts reviewed=0.
        """
        q = ('SELECT lower(token) AS token, COUNT(DISTINCT venue) AS venues, '
             'COUNT(DISTINCT metro) AS metros, COUNT(*) AS rows, '
             'MIN(created_at) AS first_seen FROM novel_tokens '
             'WHERE reviewed=0')
        conds, args = [], []
        if tag:
            conds.append('tag=?')
            args.append(tag)
        if conds:
            q += ' AND ' + ' AND '.join(conds)
        q += ' GROUP BY lower(token) ORDER BY venues DESC, metros DESC, rows DESC, token ASC LIMIT ?'
        args.append(limit)
        return self.db.execute(q, args).fetchall()

    def review_novel_token(self, token_id, note=''):
        self.db.execute('UPDATE novel_tokens SET reviewed=1, note=? WHERE id=?', (note, token_id))
        self.db.commit()

    def review_token(self, token, note=''):
        """R2 (astra_pass): mark ALL unreviewed rows of a token reviewed.

        The review queue is one row per TOKEN (§5c); a Decision acts on the
        token, so every unreviewed observation row of it is consumed by one
        action — the queue drains the whole token, never one venue-row at a
        time. Case-insensitive (D81) so folded/mixed-case rows all match.
        """
        self.db.execute(
            'UPDATE novel_tokens SET reviewed=1, note=? '
            'WHERE lower(token)=lower(?) AND reviewed=0',
            (note, token))
        self.db.commit()

    def promote_novel_token(self, token_id, canonical, entity_type='product',
                            aliases=None, note='', initial_state='novel',
                            baseline_freq=None):
        """Graduate a reviewed novel candidate into the tracked-detection loop.

        Writes BOTH representations the detection loop reads:
          1. entities table row (initial_state + baseline_freq configurable)
          2. persistent alias file (data/aliases.json) consumed by the per-capture
             scan + context-known set
        Marks the candidate reviewed with the promotion reference and logs a
        'promote' event — the audit-trail link: radar → review → aliased →
        first flag. Returns entity_id.

        initial_state semantic: 'established' + baseline_freq for tokens the
        baseline inventory proves were present at freeze (never 'novel' for
        those — that would manufacture a false novelty claim); 'novel' for
        post-baseline discoveries (default).

        Design contract (D25/D26): the promotion gate is the ONLY path from
        discovery to detection; flags never fire on unreviewed tokens.
        """
        import monitor.config as cfg
        row = self.db.execute('SELECT * FROM novel_tokens WHERE id=?', (token_id,)).fetchone()
        if row is None:
            raise ValueError(f'no novel_token id={token_id}')
        aliases = [a.strip() for a in (aliases or [row['token']]) if a.strip()]
        # 1. entity row (aliases persist in the table too)
        self.upsert_entity(canonical, entity_type, aliases=aliases,
                           initial_state=initial_state,
                           baseline_freq=baseline_freq)
        # upsert_entity's conflict path is insert-only for state fields —
        # set them explicitly so re-promotion (e.g. correcting novel→established)
        # actually lands:
        self.db.execute(
            'UPDATE entities SET initial_state=?, baseline_freq=? WHERE entity=?',
            (initial_state, baseline_freq, canonical))
        self.db.commit()
        eid = self.entity_id(canonical)
        # 2. persistent alias file (scan + context-known set read this)
        alias_file = cfg.load_aliases()
        alias_file[canonical] = sorted(set(alias_file.get(canonical, []) + aliases))
        cfg.save_aliases(alias_file)
        # 3. mark reviewed + audit event
        ref = f'promoted->entity:{canonical} (entity_id {eid}, state {initial_state})'
        if baseline_freq is not None:
            ref += f', baseline_freq {baseline_freq}'
        self.db.execute(
            'UPDATE novel_tokens SET reviewed=1, note=? WHERE id=?',
            (f'{note} [{ref}]'.strip(), token_id))
        self.db.commit()
        self.log_event(row['tag'], 'promote',
                       f'novel candidate promoted to tracked entity: {canonical}',
                       f'aliases={aliases} source_token={row["token"]} state={initial_state}')
        return eid

    def set_novel_context(self, token, channel, count, week='', detail=''):
        self.db.execute(
            'INSERT OR REPLACE INTO novel_context (token, channel, count, detail, week, pulled_at) '
            'VALUES (?,?,?,?,?,?)',
            (token, channel, count, detail, week, utcnow()))
        self.db.commit()

    def novel_context(self, token=None, week=None, channel=None, limit=500):
        q = 'SELECT * FROM novel_context'
        conds, args = [], []
        for field, val in (('token', token), ('week', week), ('channel', channel)):
            if val:
                conds.append(f'{field}=?')
                args.append(val)
        if conds:
            q += ' WHERE ' + ' AND '.join(conds)
        q += ' ORDER BY id DESC LIMIT ?'
        args.append(limit)
        return self.db.execute(q, args).fetchall()

    def set_channel_baseline(self, token, source, count, tag='baseline'):
        self.db.execute(
            'INSERT OR REPLACE INTO channel_baselines (token, source, count, pulled_at, tag) '
            'VALUES (?,?,?,?,?)', (token, source, count, utcnow(), tag))
        self.db.commit()

    # ---- LLM reports (persisted; D57) ----
    def has_capture(self, week):
        """True if `week` has real captured evidence (not 'baseline', which
        is the calibration event, and not a scratch/verification tag).

        D58/D59 guard: a report is only meaningful over a REAL capture (D69:
        on-demand) — baseline-only or synthetic-tag data must never produce
        reports. The caller checks this before any LLM call.
        """
        if not week or week == 'baseline' or week.startswith('verify'):
            return False
        return self.db.execute(
            'SELECT 1 FROM evidence WHERE week=? LIMIT 1', (week,)).fetchone() is not None

    def save_report(self, week, entity, text, *, prompt_hash=None, model=None,
                    temperature=None, max_tokens=None, status='ok'):
        """Upsert one LLM trend report (UNIQUE week+entity — re-runs update)."""
        self.db.execute(
            'INSERT INTO reports (week, entity, prompt_hash, model, temperature, '
            'max_tokens, text, status, created_at) VALUES (?,?,?,?,?,?,?,?,?) '
            'ON CONFLICT(week, entity) DO UPDATE SET '
            'prompt_hash=excluded.prompt_hash, model=excluded.model, '
            'temperature=excluded.temperature, max_tokens=excluded.max_tokens, '
            'text=excluded.text, status=excluded.status, created_at=excluded.created_at',
            (week, entity, prompt_hash, model, temperature, max_tokens,
             text, status, utcnow()))
        self.db.commit()

    def reports(self, week=None, entity=None):
        q = 'SELECT * FROM reports'
        conds, args = [], []
        if week:
            conds.append('week=?'); args.append(week)
        if entity:
            conds.append('entity=?'); args.append(entity)
        if conds:
            q += ' WHERE ' + ' AND '.join(conds)
        q += ' ORDER BY entity'
        return self.db.execute(q, args).fetchall()

    def capture_weeks_ordered(self):
        """All capture weeks in TRUE capture sequence (evidence MIN(id) —
        insertion order = capture order). Tag-agnostic (D71): on-demand
        labels like '2026-11-25' / 'capture-3' have NO guaranteed lexical
        order, so week strings are NEVER sorted directly. Baseline (if
        present) sorts first by construction (earliest evidence).
        (Backported from report-context-access, D78 — Ruling 2,
        ui-integration 2026-11-24.)"""
        return [r['week'] for r in self.db.execute(
            'SELECT week, MIN(id) AS first_id FROM evidence GROUP BY week '
            'ORDER BY first_id')]

    def prior_capture_week(self, week):
        """The capture immediately BEFORE `week` in true capture sequence,
        or None if `week` is the first capture / unknown (D78: prior-report
        context for the LLM is LAST-CAPTURE-ONLY — previous capture's
        reports feed the current generation, never deeper history).

        REAL captures only (2026-11-27, testing-plan T9 edge case): a
        scratch/verify tag landing between two real captures must NOT
        become the 'prior' — the next report would lose its continuity
        anchor. Same root cause as the D90 guard fix (capture_weeks_ordered
        includes scratch tags); has_capture() excludes baseline/verify*.
        """
        ordered = [w for w in self.capture_weeks_ordered()
                   if self.has_capture(w)]
        if week not in ordered:
            return None
        i = ordered.index(week)
        return ordered[i - 1] if i > 0 else None

    def set_media_month(self, token, month, count):
        """YoY gate baseline month (D32): media_baselines table (token × month)."""
        self.db.execute(
            'INSERT OR REPLACE INTO media_baselines (token, month, count, pulled_at) '
            'VALUES (?,?,?,?)', (token, month, count, utcnow()))
        self.db.commit()

    def media_series(self, token):
        """{month: count} for a token's YoY gate baseline (media_baselines)."""
        rows = self.db.execute(
            'SELECT month, count FROM media_baselines WHERE token=?', (token,)).fetchall()
        return {r['month']: r['count'] for r in rows}

    def media_tokens_with_series(self):
        return [r[0] for r in
                self.db.execute('SELECT DISTINCT token FROM media_baselines').fetchall()]

    def derive_baseline_freq(self, token):
        """D38 elevation: baseline menu share derived from the frozen snapshots —
        distinct venues whose sighting log shows the token at baseline tag.
        Returns (venue_count, corpus_size) for the promotion script; the caller
        decides the fraction. This removes the human-judgment loophole in B's
        precondition (reviewer under-reporting baseline_freq to keep the
        media gate open)."""
        return self.baseline_venues(token), self.baseline_corpus()

    def novel_elevations(self, token=None, week=None):
        """Elevation rows for a token/capture (A6 join, ui-integration
        2026-11-24): the LLM 6-class verdict + novelty gate + rationale the
        Review Queue table renders. The table exists (written by
        scripts/llm_elevate.py) but the app never read it before the
        integration pass — this is the missing join."""
        q = ('SELECT id, token, week, batch_id, klass, known_to_world, '
             'rationale, created_at FROM novel_elevation')
        conds, args = [], []
        if token:
            conds.append('lower(token)=lower(?)'); args.append(token)
        if week:
            conds.append('week=?'); args.append(week)
        if conds:
            q += ' WHERE ' + ' AND '.join(conds)
        q += ' ORDER BY id DESC'
        return self.db.execute(q, args).fetchall()

    def baseline_venues(self, token):
        """Distinct ACTIVE venues carrying the token at the baseline calibration
        (sightings whose detail records baseline origin, joined to current
        active venues so swapped/removed venues never count — D51). venue
        COUNT — the quantity B's menu-regime precondition thresholds on."""
        rows = self.db.execute(
            "SELECT COUNT(DISTINCT s.venue_id) n FROM sightings s "
            "JOIN venues v ON v.venue_id = s.venue_id AND v.status='active' "
            "WHERE s.entity=? AND s.detail LIKE 'baseline%'", (token,)).fetchone()
        return rows['n'] if rows else 0

    def baseline_corpus(self):
        return self.db.execute(
            "SELECT COUNT(DISTINCT venue_id) n FROM sightings "
            "WHERE detail LIKE 'baseline%'").fetchone()['n'] or 1

    def channel_baselines(self, tag='baseline'):
        return self.db.execute(
            'SELECT * FROM channel_baselines WHERE tag=?', (tag,)).fetchall()

    def freeze(self, tag, manifest_sha=''):
        """Freeze a dated snapshot: mark tag, return manifest hash for the freezer.
        D19 (#12 run 1, 2026-11-30): the caller (snapshot.snapshot) computes
        the manifest SHA but it was never persisted here — status cards
        showed 'manifest not recorded' even after a snapshot wrote the SHA
        to disk. The SHA now lands on the row at freeze time."""
        cur = self.db.execute('INSERT OR REPLACE INTO snapshots (tag, created_at, manifest_sha) VALUES (?,?,?)',
                              (tag, utcnow(), manifest_sha or ''))
        self.db.commit()
        return cur.lastrowid

    def snapshot_tags(self):
        return [r['tag'] for r in self.db.execute('SELECT tag FROM snapshots ORDER BY created_at')]

    def snapshot_times(self):
        """{tag: created_at} for every checkpoint snapshot — the REAL
        capture timestamps (issue #8 #7: the UI's 'Data as of' chip must
        show the actual capture time, not a hardcoded demo date)."""
        return {r['tag']: r['created_at'] for r in
                self.db.execute('SELECT tag, created_at FROM snapshots ORDER BY created_at')}
