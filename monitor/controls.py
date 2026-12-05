"""monitor/controls.py — UI write-control bridges (C2/C3/C4/C5), single
source of truth shared by the Gradio app AND the CLI scripts.

D69/D71 ownership split (DECISIONS 2026-11-21): internal-system writes are
owned by the back-end lead — these functions are the REAL pipeline paths. Every control
writes a REAL audit event via events.*; nothing here mocks.

Bridges:
  C2 promote_candidate  -> store.promote_novel_token (promotion gate)
  C3 dismiss_candidate  -> reviewed=1 + vocabulary tombstone round-trip
  C4 add_token          -> D66 external-knowledge intake (refuse-to-clobber)
  C5 retire_trend       -> store.retire_entity + vocabulary append (D69)

All return (ok: bool, message: str) so the UI renders clean status; the
CLI scripts map this to exit codes / prints.
"""
import sys, json, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import monitor.config as cfg; cfg.ensure_dirs()
from monitor.store import Store
from monitor import events


def _op_tag(store, fallback):
    """D20 (#12 run 1, 2026-11-30): add/retire audit events were tagged
    'd66'/'dismiss' — labels that match no capture — so they only appeared
    in the UNFILTERED log, invisible from any capture view. Bind to the
    latest capture tag when one exists (the operation happened in that
    capture's context); pre-capture, keep the honest op label."""
    try:
        weeks = store.capture_weeks_ordered()
    except Exception:
        weeks = []
    return weeks[-1] if weeks else fallback
from monitor.textmatch import make_alias_pattern, matches

ROOT = pathlib.Path(__file__).resolve().parents[1]
VOCAB = ROOT / 'scripts' / 'vocabulary.json'

VOCAB_CATEGORIES = ('beer', 'wine', 'spirits', 'cocktail_formats',
                    'low_abv_aperitif', 'mixers_ingredients', 'brands',
                    'menu_chrome_service', 'menu_descriptor_noise',
                    'non_alcoholic_out_of_scope', 'other')


def _read_vocab():
    """Tolerant vocabulary.json read (AUDIT-1/B2, 2026-11-21): a malformed
    file must never crash a user action (C6 vocab-add / C3 tombstone-add).
    Returns a bare reference dict on any read/parse failure — the caller's
    setdefault then rebuilds the structure on the next write."""
    try:
        return json.loads(VOCAB.read_text()) if VOCAB.exists() else {}
    except (OSError, ValueError):
        return {}


def _vocab_append(term, category):
    """Partition invariant (D69): dismiss/retire -> vocabulary.<category>.

    Writes into the CANONICAL nested structure — vocabulary.<category> —
    matching scripts/emit_vocabulary.py's schema ({tracked, vocabulary,
    tombstones}). DO NOT write top-level category arrays (that was a bug:
    2026-11-21, adds landed top-level and drifted from the worksheet).
    """
    vocab = _read_vocab()
    bucket = vocab.setdefault('vocabulary', {}).setdefault(category, [])
    if term.lower() not in {t.lower() for t in bucket}:
        bucket.append(term)
        VOCAB.write_text(json.dumps(vocab, indent=2, sort_keys=True) + '\n')
        return f'vocabulary.json: {term} -> vocabulary.{category}'
    return f'vocabulary.json: {term} already in vocabulary.{category} (no dup)'


# ---- pre-capture guard (D71-hardening) ----
def capture_guard(store=None, tag=None):
    """Pre-capture preconditions. Returns (ok, reason, exit_code).

    A capture is REFUSED when:
      0. structural state missing (D88, 2026-11-24): reference files
         (exit 5), baseline state (exit 6), venue corpus (exit 7) —
         checked FIRST: an unready system need not even count tokens.
      1. fewer active watched tokens than CAPTURE_MIN_TOKENS (hollow capture,
         exit 3),
      2. ANY unreviewed candidates remain in the review queue (D80,
         exit 4 — the queue must be EMPTY before a new capture begins),
      3. the tag already has evidence AND is NOT the latest capture
         (exit 24, 2026-11-26): re-running an OLD tag rewrites a historical
         capture in place — the re-run's channel windows are computed
         "today" and the D46 vol7 pairing (pulled_at-ordered) silently
         mispairs, so the numbers stop meaning what the tag claims.
         ALLOWED (Case A): a fresh tag, or a re-run of the LATEST capture
         (refresh — correct bad numbers / refresh stale fetches; row id
         preserved by the set_evidence upsert, the research lead #1).
    Pure check — the caller writes the audit entry and renders the UI error.
    """
    store = store or Store(cfg.STORE_PATH)
    # ---- D88: structural state gate (exit 5/6/7, checked first) ----
    import pathlib as _pl, json as _json
    _vp = _pl.Path(cfg.STORE_PATH).resolve().parents[1] / 'scripts' / 'vocabulary.json'
    _vocab_ok = _vp.exists()
    if _vocab_ok:
        try:
            _json.loads(_vp.read_text())
        except (OSError, ValueError):
            _vocab_ok = False
    if not _vocab_ok:
        return (False,
                'reference files missing/corrupt (scripts/vocabulary.json) — '
                'restore them before capturing (D88)', 5)
    try:
        aliases = _json.loads((cfg.DATA_DIR / 'aliases.json').read_text())
        aliases_ok = isinstance(aliases, dict) and all(
            isinstance(k,str) and isinstance(v,list) and all(isinstance(a,str) for a in v)
            for k,v in aliases.items())
    except (OSError,ValueError):
        aliases_ok = False
    if not aliases_ok:
        return (False,
                'reference files missing/corrupt (data/aliases.json) — '
                'restore them before capturing (D88)', 5)
    n_venues = len(store.venues(active_only=True))
    if n_venues == 0:
        return (False,
                'no venues — corpus not loaded; seed the store against the '
                'freeze roster first (D88)', 7)
    has_baseline = store.db.execute(
        "SELECT COUNT(*) c FROM evidence WHERE week='baseline'").fetchone()['c']
    if has_baseline == 0:
        return (False,
                'baseline evidence missing — seed the store against the '
                'freeze roster first (D88)', 6)
    # ---- existing checks (3 = hollow, 4 = queue not empty) ----
    n_tokens = len(store.entities(active_only=True))
    if n_tokens < cfg.CAPTURE_MIN_TOKENS:
        return (False,
                f'{n_tokens} active watched token(s) < CAPTURE_MIN_TOKENS='
                f'{cfg.CAPTURE_MIN_TOKENS} — add a token first', 3)
    n_unreviewed = store.db.execute(
        'SELECT COUNT(DISTINCT lower(token)) c FROM novel_tokens WHERE reviewed=0').fetchone()['c']
    if n_unreviewed > 0:
        return (False,
                f'review queue NOT EMPTY ({n_unreviewed} unreviewed) — '
                f'promote, add-to-vocab, or dismiss every candidate to clear '
                f'the queue BEFORE capturing (D80)', 4)
    # ---- Case B guard (2026-11-26, exit 24): old-tag re-run refused ----
    # Re-running a tag that already has evidence AND is not the LATEST
    # capture rewrites a historical capture with TODAY's channel windows
    # (vol7/vol30 are computed relative to now) and mispairs the D46 vol7
    # bucket (pulled_at-ordered). The evidence timeline stays stable
    # (upsert preserves id, the research lead #1) but the channels stop meaning what
    # the tag claims. Fresh tags and re-runs of the LATEST tag (refresh,
    # Case A) are allowed.
    if tag and (tag.startswith('verify') or not tag.strip()):
        return False, 'Reserved or empty capture tag', 24
    if tag:
        from monitor.snapshot import collision_reason
        reason = collision_reason(tag, store)
        if reason:
            return False, reason, 24
        # 'baseline' is NEVER a capture — it is seeded (monitor/seed.py,
        # calibration evidence). Re-running it would rewrite the frozen
        # calibration anchor with today's windows. Refuse outright.
        if tag == 'baseline':
            return (False,
                    "re-run of tag 'baseline' refused — the baseline is the "
                    "seeded calibration anchor (monitor/seed.py), never a "
                    "capture. Captures get their own tag (e.g. the ISO date).", 24)
        # Latest REAL capture only: capture_weeks_ordered() includes
        # baseline + scratch/verify tags, which would make a smoke-test tag
        # the 'latest' and block refreshing the actual newest capture
        # (the testing lead edge case, PR #5). has_capture() already excludes
        # baseline/verify* (D58/D59 semantics).
        latest = [w for w in store.capture_weeks_ordered()
                  if store.has_capture(w)]
        latest_tag = latest[-1] if latest else None
        if store.has_capture(tag) and tag != latest_tag:
            return (False,
                    f're-run of OLD tag {tag!r} refused (evidence already '
                    f'exists; latest capture is {latest_tag!r}) — re-running '
                    'a historical tag stamps TODAY\'s channel windows onto '
                    'the old capture and mispairs the D46 buckets. Re-run '
                    'only the latest tag (refresh), or pick a new tag.', 24)
    return (True, 'ok', 0)


# ---- C6: add a candidate to the reference vocabulary (established entity) ----
def vocab_add(token_id, category='other', note=''):
    """ADD TO VOCAB (2026-11-21): flush a candidate into the REFERENCE
    vocabulary as a known established entity (operator knowledge), WITHOUT
    promoting it to the tracked/watched set. DISTINCT from dismiss (noise
    round-trip) and promote (tracked): this is the vocabulary-build path —
    the user recognizes the token as an established drink/brand/etc. and
    files it under a category. Writes vocabulary.<category>, marks the
    token reviewed (drains the queue), audit event 'vocab_add'."""
    store = Store(cfg.STORE_PATH)
    events.bind(store)
    try:
        row = store.db.execute(
            'SELECT token, tag FROM novel_tokens WHERE id=?', (int(token_id),)).fetchone()
        if row is None:
            store.close()
            return False, f'no novel_token id={token_id}'
        # R2 (astra_pass): one row per TOKEN in the queue (§5c); the action
        # consumes every unreviewed observation row of the token.
        store.review_token(row['token'], (note + ' [vocab-add]').strip())
        events.info(row['tag'], 'vocab_add',
                    f'novel candidate added to reference vocabulary: {row["token"]}',
                    f'token_id={token_id}; category={category}; note: {note}')
        store.db.commit()
        vmsg = _vocab_append(row['token'], category)
        store.close()
        return True, f'added {row["token"]} → vocabulary.{category}; {vmsg}'
    except Exception as e:
        store.close()
        return False, f'vocab-add failed: {type(e).__name__}: {str(e)[:160]}'


def _tombstone_add(term, category, note=''):
    """Tombstone write (D71, 2026-11-21): dismiss -> tombstones. The
    tombstones list is the authoritative 'recognized, not novel — never
    re-present' record: distributed in vocabulary.json like the rest of
    the reference, read by the float guard (add_novel_token) so a
    tombstoned token cannot re-enter the review queue even if its
    novel_tokens row is pruned later."""
    vocab = _read_vocab()
    ts = vocab.setdefault('tombstones', [])
    if term.lower() not in {t['term'].lower() for t in ts}:
        ts.append({'term': term, 'category': category, 'note': note})
        VOCAB.write_text(json.dumps(vocab, indent=2, sort_keys=True) + '\n')
        return f'vocabulary.json: {term} tombstoned ({category})'
    return f'vocabulary.json: {term} already tombstoned (no dup)'


# ---- baseline-presence check (D75 2026-11-21) ----
def baseline_presence(canon, aliases, store=None):
    """Verify a token's presence in the FROZEN baseline corpus (read-only).

    D75 ruling: promoting a GENUINELY NOVEL token means it must NOT appear
    in the previous baseline documentation — baseline_freq is then 0 (a
    verified zero, not an assumed one). If the token IS present at baseline,
    it is not genuinely novel (it predates the freezer) and 'novel' state
    is a false claim (D70 precedent: "never manufacture a false novelty
    claim"). Returns (venue_count, corpus_size) over resolve_baseline_bodies
    using the SAME alias-expanded matcher as corpus_calibrate. The alias
    set is the caller's list MERGED with the canonical's existing aliases
    from the merged map (D70: the merged map — seed defaults + persisted
    file + entities columns — is THE matcher truth; matching on caller
    aliases alone under-matches, e.g. moscow mule venues carried by 'Cafe
    Mule'/'moscow-mule'). Local-only (snapshot files + manifest) — no
    network, no quota.
    """
    store = store or Store(cfg.STORE_PATH)
    # The delivered baseline is the active curated roster (D83), not the
    # historical calibration denominator retained in baseline evidence rows.
    # Require every roster ID: equal counts alone can hide a missing venue.
    expected_ids = {v['venue_id'] for v in store.venues(active_only=True)}
    bodies = {r['venue_id']:(r['metro'],r['venue'],r['body']) for r in store.db.execute(
        "SELECT venue_id,metro,venue,body FROM menu_bodies WHERE week='baseline' AND trim(body)!=''")
        if r['venue_id'] in expected_ids}
    if expected_ids - bodies.keys():
        try:
            import corpus_calibrate as cc
            resolved = {vid: value for vid, value in cc.resolve_baseline_bodies(store).items()
                        if vid in expected_ids and value[2] and value[2].strip()}
            bodies = {**resolved, **bodies}
        except (OSError,ValueError):
            pass
    if not expected_ids or expected_ids - bodies.keys():
        return None, len(bodies)
    corpus = len(expected_ids)
    alist = [a.lower() for a in aliases if a]
    # merge canonical's existing aliases from the merged map (D70 source of truth)
    try:
        import json as _json
        from monitor.seed import load_aliases_default
        merged = dict(load_aliases_default())
        merged.update(cfg.load_aliases())
        for e in store.entities():
            try:
                al = _json.loads(e['aliases']) if e['aliases'] else []
            except Exception:
                al = []
            merged.setdefault(e['entity'], []).extend(al or [])
        if canon.lower() in merged:
            alist = list(dict.fromkeys(alist + [a.lower() for a in merged[canon.lower()]]))
    except Exception:
        pass  # merge is best-effort; caller aliases still apply
    pat = make_alias_pattern([canon.lower()] + alist)
    n = sum(1 for vid, (m, name, body) in bodies.items() if matches(pat, body))
    return n, corpus


# ---- C2: promote a review candidate into the tracked set ----
def promote_candidate(token_id, canonical, entity_type='product',
                      aliases='', note='', initial_state='novel',
                      baseline_freq=None, media_backfill=True):
    """Human promotion gate (D25-D27): the ONLY discovery->detection path.

    D75 (2026-11-21): 'novel' state is now VERIFIED at promotion — the
    frozen baseline is scanned with the token's canonical+aliases; if the
    token appears at baseline, promotion as novel is REFUSED (it is not
    genuinely novel — it predates the freeze; promote as established with
    the measured baseline_freq instead). If absent, baseline_freq is forced
    to 0 (verified zero) when the caller supplied none.
    """
    store = Store(cfg.STORE_PATH)
    events.bind(store)
    try:
        alist = [a.strip().lower() for a in aliases.split(',') if a.strip()]
        canon = canonical.strip().lower()
        full_aliases = [canon] + alist
        if initial_state == 'novel':
            n, corpus = baseline_presence(canon, full_aliases, store)
            if n is not None and n > 0:
                store.close()
                return False, (f'REFUSED: "{canon}" is present in the FROZEN '
                               f'baseline ({n}/{corpus} venues) — not absent from '
                               f'the monitored baseline. Promote as established instead, with '
                               f'baseline_freq={n}/{corpus} (menu churn, not a '
                               f'post-baseline discovery).')
            # T13 (2026-11-26, Fresh-Clone Review): baseline_presence returns
            # (None, 0) when the frozen baseline cannot be resolved. That
            # previously fell through to baseline_freq=0 — treating "couldn't
            # check" as "verified absent". Novelty is unverifiable now:
            # refuse rather than manufacture a verified-zero claim.
            if n is None:
                store.close()
                return False, ('REFUSED: cannot verify "novel" — the frozen '
                               'baseline is not resolvable right now (check '
                               'corpus_seed baseline files / resolve_baseline_'
                               'bodies). Re-run once it resolves, or promote as '
                               'established with an explicit baseline_freq.')
            baseline_freq = 0 if baseline_freq is None else baseline_freq
        elif initial_state == 'established' and baseline_freq is None:
            store.close()
            return False, ('error: initial_state established requires '
                           'baseline_freq (measured venue share at freeze)')
        eid = store.promote_novel_token(int(token_id), canon,
                                        entity_type=entity_type,
                                        aliases=full_aliases,
                                        note=note, initial_state=initial_state,
                                        baseline_freq=baseline_freq)
        # T12 (2026-11-26, Fresh-Clone Review): UI promotion never backfilled
        # the media YoY series, so app-promoted tokens could never fire
        # emerging:media (no stored history for gate_series to scan). Same
        # backfill the CLI --media-backfill path performs. Failure is logged,
        # not fatal to the promotion.
        try:
            from monitor.media_gate import pull_token_series
            series = pull_token_series(store, canon) if media_backfill else {}
            mc_status = f'{len(series)} months' if series else ('FAILED' if media_backfill else 'skipped')
        except Exception as e:
            mc_status = f'FAILED ({str(e)[:80]})'
        events.info(canon, 'promote',
                    f'media YoY series backfill: {mc_status}',
                    'T12: app-promote now backfills like the CLI --media-backfill path')
        # R2 (astra_pass): the queue is one row per TOKEN (§5c); promotion
        # consumes every unreviewed observation row of the token, so the
        # token leaves the queue entirely (no repeat review per venue row).
        # Drain by the RAW TOKEN — the queue identity — never by the
        # canonical: a reviewer may promote 'Cheese' as canonical 'cheese
        # plate', and the drain must still match the novel_tokens rows
        # (ASTRAPASS downstream-audit finding, 2026-11-25).
        row = store.db.execute(
            'SELECT token FROM novel_tokens WHERE id=?', (int(token_id),)).fetchone()
        raw = row['token'] if row else canon
        store.review_token(raw, f'{note} [promoted]'.strip()
                           if note else '[promoted]')
        store.close()
        return True, (f'promoted {canonical} (entity_id {eid}, '
                      f'aliases={[canonical.strip().lower()] + alist}, '
                      f'state={initial_state}) — now in the tracked set')
    except Exception as e:
        store.close()
        return False, f'promote failed: {type(e).__name__}: {str(e)[:160]}'


# ---- C3: dismiss a review candidate (TOMBSTONE method, D71 2026-11-21) ----
def dismiss_candidate(token_id, note='', category='other'):
    """Queue-dismiss (D69/D71): mark reviewed + audit + TOMBSTONE. The
    tombstone is the authoritative 'recognized, not novel — never
    re-present' record (read by the float guard), so a dismissed token
    cannot re-enter the review queue even if rows are pruned. DISTINCT
    from retire_trend (C5, tracked trend) and vocab_add (C6b, reference
    vocabulary)."""
    store = Store(cfg.STORE_PATH)
    events.bind(store)
    try:
        row = store.db.execute(
            'SELECT token, tag FROM novel_tokens WHERE id=?', (int(token_id),)).fetchone()
        if row is None:
            store.close()
            return False, f'no novel_token id={token_id}'
        # R2 (astra_pass): one row per TOKEN in the queue (§5c); the action
        # consumes every unreviewed observation row of the token, so dismiss
        # drains the whole token (tombstone stays token-authoritative).
        store.review_token(row['token'], (note + ' [dismissed]').strip())
        events.info(row['tag'], 'dismiss',
                    f'novel candidate dismissed: {row["token"]}',
                    f'token_id={token_id}; note: {note}')
        store.db.commit()
        tmsg = _tombstone_add(row['token'], category, note=note)
        store.close()
        return True, f'dismissed {row["token"]} (id {token_id}); {tmsg}'
    except Exception as e:
        store.close()
        return False, f'dismiss failed: {type(e).__name__}: {str(e)[:160]}'


# ---- C4: manual token intake (D66 external-knowledge path) ----
def add_token(canonical, aliases='', entity_type='product', note='',
              initial_state='novel', baseline_freq=None,
              media_backfill=True, bluesky_baseline=True):
    """D66 manual add — 'I heard about this thing' path. Refuses to clobber
    an existing tracked entity (a hard requirement — no silent re-type)."""
    canon = canonical.strip().lower()
    if not canon:
        return False, 'error: canonical empty'
    aliases = [a.strip().lower() for a in aliases.split(',') if a.strip()]

    store = Store(cfg.STORE_PATH)
    events.bind(store)

    # 1. refuse to clobber an existing tracked entity
    existing = store.db.execute(
        'SELECT entity, initial_state, baseline_freq FROM entities WHERE entity=?',
        (canon,)).fetchone()
    if existing:
        store.close()
        return False, (f'REFUSED: "{canon}" is already tracked '
                       f'(initial_state={existing["initial_state"]}, '
                       f'baseline_freq={existing["baseline_freq"]}). A manual add '
                       f'must not silently re-type an existing entity; retire it '
                       f'first or use promote for radar-originated tokens.')
    # D75 (2026-11-21): novel state must be VERIFIED at intake too — a
    # token present in the frozen baseline is not genuinely novel.
    if initial_state == 'novel':
        n, corpus = baseline_presence(canon, [canon] + aliases, store)
        if n is not None and n > 0:
            store.close()
            return False, (f'REFUSED: "{canon}" is present in the FROZEN '
                           f'baseline ({n}/{corpus} venues) — not absent from '
                           f'the monitored baseline. Use initial_state=established with '
                           f'baseline_freq={n}/{corpus}, or dismiss if it is '
                           f'menu churn.')
        if n is None:
            store.close()
            return False, 'REFUSED: cannot verify novel status — the frozen baseline is missing or incomplete.'
        baseline_freq = 0 if baseline_freq is None else baseline_freq
    if initial_state == 'established' and baseline_freq is None:
        store.close()
        return False, 'error: initial_state established requires baseline_freq'

    # 2. entity row (novel by default — zero menu presence, B precondition open)
    store.upsert_entity(canon, entity_type, aliases=[canon] + aliases,
                        initial_state=initial_state, baseline_freq=baseline_freq)
    store.db.execute('UPDATE entities SET initial_state=?, baseline_freq=? WHERE entity=?',
                     (initial_state, baseline_freq, canon))
    store.db.commit()

    # 3. persistent alias file
    alias_file = cfg.load_aliases()
    alias_file[canon] = sorted(set(alias_file.get(canon, []) + [canon] + aliases))
    cfg.save_aliases(alias_file)

    # 4. media gate YoY baseline backfill (D32 anchor-verified pull)
    mc_status = 'skipped'
    if media_backfill:
        if cfg.MEDIACLOUD_TOKEN:
            try:
                from monitor.media_gate import pull_token_series
                series = pull_token_series(store, canon)
                mc_status = f'{len(series)} months' if series else 'FAILED'
            except Exception as e:
                mc_status = f'FAILED: {type(e).__name__}: {str(e)[:80]}'
        else:
            mc_status = 'no MEDIACLOUD_TOKEN'

    # 5. bluesky bucket baselines (vol7/vol30 + prev) under tag 'baseline'
    bsky_status = 'skipped'
    if bluesky_baseline:
        try:
            from monitor.ingest import Ingester
            ing = Ingester(store, 'baseline')
            counts = ing.pull_bluesky_counts([canon], tag='baseline')
            bsky_status = str(counts.get(canon, '?')) if isinstance(counts, dict) else 'pulled'
        except Exception as e:
            bsky_status = f'FAILED: {type(e).__name__}: {str(e)[:80]}'

    # 6. audit event (pre-registration trail)
    eid = store.entity_id(canon)
    ref = (f'manual add (D66 external-knowledge intake), state={initial_state}, '
           f'media_backfill={mc_status}, bluesky_baseline={bsky_status}')
    events.info(_op_tag(store, 'd66'), 'add_monitor', f'monitor token added: {canon} (entity_id {eid})',
                ref + (f'; note: {note}' if note else ''))
    store.db.commit()
    store.close()

    return True, (f'Added "{canon}" (entity_id {eid}, aliases={[canon] + aliases}, '
                  f'initial_state={initial_state}); media YoY: {mc_status}; '
                  f'bluesky buckets: {bsky_status}. Expected first behavior: '
                  f'attention-only until menus corroborate.')


# ---- C5: retire a tracked trend (removal-with-retention) ----
def retire_trend(entity, category='other', note='', tag=None):
    """D69 standing retire of a TRACKED trend. All history retained.
    DISTINCT from dismiss_candidate (C3) — only for entities with retired_at.
    D20 (2026-11-30): the audit event's tag binds to the latest capture when
    one exists (contextual grouping), else falls back to 'dismiss'."""

    store = Store(cfg.STORE_PATH)
    if tag is None:
        tag = _op_tag(store, 'dismiss')
    if not store.retire_entity(entity, vocab_category=category, note=note, tag=tag):
        store.close()
        return False, f'no ACTIVE entity named {entity!r} — nothing retired'
    store.close()

    vmsg = _vocab_append(entity, category)
    return True, (f'retired: {entity} (category={category}) — history retained; {vmsg}')


if __name__ == '__main__':
    # CLI back-compat smoke: controls are imported by the scripts; this entry
    # exists so `python -m monitor.controls` shows the bridge inventory.
    print('monitor/controls.py — C2/C3/C4/C5 write bridges')
    print('  promote_candidate / dismiss_candidate / add_token / retire_trend')


def _between_captures(fn):
    from functools import wraps
    @wraps(fn)
    def guarded(*args, **kwargs):
        from monitor.capture_jobs import state, ACTIVE
        from monitor.operation_lock import exclusive
        try:
            with exclusive():
                current = state()
                if current and current['status'] in ACTIVE:
                    return False, 'Capture is running. Review or change the watched set after it finishes.'
                return fn(*args, **kwargs)
        except RuntimeError as e:
            return False, str(e)
    return guarded

for _name in ('add_token','promote_candidate','dismiss_candidate','retire_trend','vocab_add'):
    globals()[_name] = _between_captures(globals()[_name])
