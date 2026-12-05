"""scripts/graduate_vocab.py — D69: N=3 new-incidence graduation pass.

A vocabulary member (e.g. "hazy IPA") graduates from KNOWN to FLOATED
candidate only on NEW INCIDENCE: first appearance on a venue's menu since
the prior capture, in a body that changed (sha256 differs).

Rule (pre-registered D69): >= 3 venues in one capture, OR >= 2 venues
across two consecutive captures (compounded via graduation_state: each run
persists its new-incidence venue sets; the next run unions them with the
prior capture's state to implement the true consecutive limb). Presence on
unchanged menus is background, never a trigger.

Output: prints graduating members + a `graduation` audit event per member
(no promotion — candidates still flow through the LLM elevation + human
review). Writes `graduation_state` (compounding state only; never touches
entities/sightings/evidence).
"""
import sys, json, pathlib, argparse

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import monitor.config as cfg; cfg.ensure_dirs()
from monitor.store import Store
from monitor.review_batch import word_boundary_hits

ROOT = pathlib.Path(__file__).resolve().parents[1]
VOCAB = ROOT / 'scripts' / 'vocabulary.json'

N_SINGLE = 3    # D69: venues in ONE capture
N_CONSEC = 2    # D69: venues across TWO consecutive captures
# D70 amendment (pre-registered): the baseline-prevalence gate. A vocabulary
# member may graduate ONLY if it was RARE/ABSENT at baseline (<= 2 active
# venues of 74 carry it in the frozen corpus) OR its new-incidence venue
# count EXCEEDS its baseline prevalence. This blocks the menu-churn class:
# a style on 40/74 menus at baseline (e.g. hazy IPA) re-graduating forever
# on unrelated menu edits is NOT emergence — it is ubiquitous vocabulary.
BASELINE_RARE_MAX = 2   # venues at baseline <= this => rare/absent


def load_baseline_counts():
    """{term_lower: baseline_venues} from scripts/vocab_baseline.json (D70)."""
    try:
        bl = json.loads((pathlib.Path(__file__).resolve().parents[1]
                         / 'scripts' / 'vocab_baseline.json').read_text())
        out = dict(bl.get('tracked', {}))
        out.update(bl.get('vocabulary', {}))
        return out
    except (OSError, ValueError):
        return {}


def load_vocab_members():
    try:
        vocab = json.loads(VOCAB.read_text())
        members = set()
        for cat_terms in vocab.get('vocabulary', {}).values():
            members.update(t.lower() for t in cat_terms)
        return members
    except (OSError, ValueError):
        return set()


def ensure_state_table(store):
    store.db.execute(
        'CREATE TABLE IF NOT EXISTS graduation_state ('
        ' member TEXT NOT NULL,'
        ' week TEXT NOT NULL,'
        ' venues TEXT NOT NULL,'
        ' created_at TEXT,'
        ' PRIMARY KEY (member, week))')
    store.db.commit()


def load_prior_state(store, week):
    """{member: set(venue_id)} — new-incidence venues recorded at a PRIOR run's
    CURRENT week (the state written when that capture was processed)."""
    out = {}
    for r in store.db.execute('SELECT member, venues FROM graduation_state WHERE week=?', (week,)).fetchall():
        try:
            out[r['member']] = set(json.loads(r['venues']))
        except (TypeError, ValueError):
            continue
    return out


def save_state(store, week, new_inc):
    """Record this capture's new-incidence venue set per member (upsert)."""
    now = __import__('datetime').datetime.utcnow().isoformat()
    for m, vids in new_inc.items():
        store.db.execute(
            'INSERT INTO graduation_state (member, week, venues, created_at) VALUES (?,?,?,?) '
            'ON CONFLICT(member, week) DO UPDATE SET venues=excluded.venues, created_at=excluded.created_at',
            (m, week, json.dumps(sorted(vids)), now))
    store.db.commit()


def changed_bodies(store, cur_week, prev_week):
    """{venue_id: (cur_body, prev_body)} for venues whose sha256 changed."""
    cur = {r['venue_id']: r for r in store.db.execute(
        "SELECT venue_id, body, sha256 FROM menu_bodies WHERE week=?", (cur_week,)).fetchall()}
    prev = {r['venue_id']: r for r in store.db.execute(
        "SELECT venue_id, body, sha256 FROM menu_bodies WHERE week=?", (prev_week,)).fetchall()}
    out = {}
    for vid, cr in cur.items():
        pr = prev.get(vid)
        if pr is None or pr['sha256'] != cr['sha256']:
            out[vid] = (cr['body'], (pr['body'] if pr else ''))
    return out


def main():
    ap = argparse.ArgumentParser(description='D69: N=3 new-incidence graduation')
    ap.add_argument('cur_week', help='current capture week tag')
    ap.add_argument('prev_week', help='prior capture week tag')
    ap.add_argument('--no-audit', action='store_true', help='do not write audit events')
    args = ap.parse_args()

    store = Store(cfg.STORE_PATH)
    members = load_vocab_members()
    if not members:
        print("no vocabulary members found — run scripts/emit_vocabulary.py first")
        sys.exit(2)

    ensure_state_table(store)
    prior = load_prior_state(store, args.prev_week)  # state from when prev_week was CURRENT
    baseline = load_baseline_counts()                # D70: frozen prevalence anchor

    changed = changed_bodies(store, args.cur_week, args.prev_week)
    if not changed:
        print(f"no changed bodies between {args.prev_week} and {args.cur_week}")
        return

    # new incidence: member newly present in cur body, absent in prev body
    new_inc = {}  # member -> set(venue_id)
    for vid, (cb, pb) in changed.items():
        cb_low, pb_low = cb.lower(), pb.lower()
        for m in members:
            hit_cur = bool(word_boundary_hits(cb_low, [m]))
            hit_prev = bool(word_boundary_hits(pb_low, [m]))
            if hit_cur and not hit_prev:
                new_inc.setdefault(m, set()).add(vid)

    graduates = []
    blocked = []
    for m, vids in sorted(new_inc.items()):
        n = len(vids)
        if n >= N_SINGLE:
            reason = 'single'
        elif prior.get(m):
            union = vids | prior[m]
            if len(union) >= N_CONSEC:
                reason = f'consec ({len(vids)}+{len(prior[m])})'
            else:
                continue
        else:
            continue
        # D70 baseline-prevalence gate: rare/absent at baseline OR new
        # incidence exceeds baseline prevalence; else block (menu churn).
        base_n = baseline.get(m)
        if base_n is None:
            print(f'HELD: {m} — baseline prevalence has not been measured')
            continue
        eff_n = len(vids | prior.get(m, set())) if reason.startswith('consec') else len(vids)
        if base_n <= BASELINE_RARE_MAX or eff_n > base_n:
            graduates.append((m, eff_n, reason, base_n))
        else:
            blocked.append((m, eff_n, base_n))

    # persist this capture's incidence as the state for the NEXT run's compounding
    save_state(store, args.cur_week, new_inc)

    if blocked:
        print(f"BLOCKED by D70 baseline-prevalence gate ({len(blocked)}):")
        for m, n, base_n in blocked:
            print(f"  {m!r:36} new={n} baseline={base_n} -> ubiquitous vocabulary, not emergence")
    if not graduates:
        if not blocked:
            print(f"no vocabulary member reached N={N_SINGLE} (single) / N={N_CONSEC} (consec) "
                  f"on {len(changed)} changed bodies")
        return

    print(f"GRADUATED ({len(graduates)}):")
    for m, n, kind, base_n in graduates:
        print(f"  {m!r:36} new incidence on {n} venues  ({kind}, baseline={base_n})")
        if not args.no_audit:
            store.log_event(args.cur_week, 'graduate', 'info',
                            f'vocab member graduated: {m}',
                            json.dumps({'venues': n, 'kind': kind,
                                        'baseline': base_n, 'prev_week': args.prev_week}))
            # D77 (2026-11-21): FLOAT the graduate into the review queue.
            # The graduation gate (N=3/N=2 + D70 prevalence) is now the ONLY
            # path a vocabulary member takes to review (radar no longer floats
            # vocab members). The queue row carries a distinguishing note so
            # select_batch / the UI / elevation recognize the gate verdict.
            # add_novel_token applies the standard guards: reviewed-dup,
            # tombstones (a dismissed member never re-floats), queue cap.
            rc = store.add_novel_token(
                args.cur_week, m, '', venue='', phrase=m, count=n,
                note=f'graduated vocab member — {kind}, {n} venues, '
                     f'baseline {base_n}/{74} (D69 gate + D70 prevalence)')
            if rc == 'queue_full':
                # the reviewer is the binding constraint; the graduate stays
                # out until the queue drains — never a silent drop.
                store.log_event(args.cur_week, 'graduate', 'warn',
                                f'vocab member graduated but queue FULL: {m}',
                                json.dumps({'venues': n, 'kind': kind}))
                print(f"  ! queue FULL — {m!r} held until review drains")
            elif rc == 'tombstoned':
                store.log_event(args.cur_week, 'graduate', 'warn',
                                f'vocab member graduated but TOMBSTONED: {m} '
                                f'(dismissed earlier — never re-floats; D71)',
                                json.dumps({'venues': n, 'kind': kind}))
                print(f"  ! tombstoned — {m!r} refused (dismissed earlier)")


if __name__ == '__main__':
    main()
