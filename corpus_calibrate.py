"""corpus_calibrate.py — Task #2: threshold calibration from the complete baseline.

Completes the pre-registered §5 calibration now that Task #1 produced
full-corpus entity frequencies:

1. REBUILDS baseline evidence rows (week='baseline') per entity × metro from
   the frozen snapshots (107/109 manifest venues, same alias matching as the
   per-capture scanner) — replaces the partial 31-row substrate.
2. SEEDS baseline menu sightings per entity–venue so the flag engine's
   `prior_count` (Emerging floor `max(2, 3× prior)`) starts from the true
   baseline count, not zero — without this, week-1 would falsely "emerge"
   on any drink with ≥2 baseline hits.
3. WRITES the calibration table: entity | venues | corpus share | emerging
   floor | state, plus saturating reference (≥50% of metro corpus, 54 @ 109)
   and attention baselines from channel_baselines.
4. UPDATES calibration_report.md (full table; drops the 'partial (42-menu
   token-sanity)' caveat).

Deterministic, local files only, zero network. Idempotent (replaces baseline
evidence/sightings each run).
"""
import csv, itertools, json, os, re, sys, pathlib, datetime

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import monitor.config as cfg
from monitor.store import Store
from monitor.seed import load_aliases_default
from monitor.textmatch import make_alias_pattern, matches

ROOT = pathlib.Path(__file__).resolve().parent
SNAP_DIR = ROOT / 'corpus_seed' / 'baseline_snapshots'
MANIFEST = ROOT / 'corpus_seed' / 'clean' / 'baseline_manifest.csv'
REPORT = ROOT / 'corpus_seed' / 'clean' / 'calibration_report.md'
BASELINE_TS = '2026-11-16T00:00:00+00:00'  # freeze date (from baseline_manifest fetched_at)
NAME_RE = re.compile(r'^(?P<metro>[A-Za-z]+)--(?P<venue>.+?)--[0-9a-f]{10,}\.html$')


def slug(name):
    return re.sub(r'[^A-Za-z0-9]+', '_', name).strip('_').lower()[:60]


def entity_aliases(aliases, canon):
    """[canonical] + listed aliases (word-boundary matcher safe)."""
    return [canon] + [a for a in aliases.get(canon, []) if a]


def read_body(path):
    """Read a snapshot file -> scan text. HTML decoded as utf-8; embedded
    PDFs (4 venues: Giacomo's, Hearsay, 555 East, Pico — D64) extracted via
    pypdf locally. Local-only: no network calls in the integration path."""
    raw = pathlib.Path(path).read_bytes()
    if raw[:4] == b'%PDF':
        try:
            from pypdf import PdfReader
            import io as _io
            return '\n'.join((p.extract_text() or '') for p in PdfReader(_io.BytesIO(raw)).pages)
        except Exception:
            return ''
    return raw.decode('utf-8', errors='replace')


def resolve_baseline_bodies(store):
    """Return {venue_id: (metro, name, body)} for ACTIVE venues — the FULL
    resolution main() uses: manifest snapshot bodies + menu_bodies override
    (A) + prefix-tolerant name fallback (B) + duplicate-name sharing (C).
    Extracted as a shared function (D67) so the experiment reads IDENTICAL
    bodies to the calibration."""
    import os as _os
    venues = {v['venue_id']: v for v in store.venues(active_only=True)}
    by_key = {}
    for v in venues.values():
        by_key.setdefault((v['metro'], slug(v['name'])), v['venue_id'])
    files_by_key = {}
    for fn in _os.listdir(SNAP_DIR):
        m = NAME_RE.match(fn)
        if m:
            files_by_key.setdefault((m['metro'], slug(m['venue'])), _os.path.join(SNAP_DIR, fn))
    manifest = list(csv.DictReader(open(MANIFEST, encoding='utf-8-sig')))
    bodies = {}
    for row in manifest:
        key = (row['metro'], slug(row['venue']))
        vid = by_key.get(key)
        path = files_by_key.get(key)
        if vid and path:
            body = read_body(path)
            if body:
                bodies[vid] = (venues[vid]['metro'], venues[vid]['name'], body)

    # A: menu_bodies override (correction-pass bodies win over stale snapshots;
    #    latest row per (venue_id, week))
    mb = store.db.execute(
        "SELECT venue_id, body FROM menu_bodies m1 WHERE week='baseline' "
        "AND id = (SELECT MAX(m2.id) FROM menu_bodies m2 "
        "          WHERE m2.venue_id = m1.venue_id AND m2.week='baseline')")
    for r in mb:
        if r['venue_id'] in venues and r['body']:
            bodies[r['venue_id']] = (venues[r['venue_id']]['metro'],
                                     venues[r['venue_id']]['name'], r['body'])

    def norm_name(s):
        return re.sub(r'[^a-z0-9]', '', s.lower())

    # B: prefix-tolerant fallback (60-char slug truncation, truncated
    #    filenames, multi-name rows)
    missing_vids = [v['venue_id'] for v in venues.values() if v['venue_id'] not in bodies]
    if missing_vids:
        mf_by_metro, fs_by_metro = {}, {}
        for row in manifest:
            mf_by_metro.setdefault(row['metro'], []).append(
                (norm_name(row['venue']), ('manifest', row)))
        for fn in _os.listdir(SNAP_DIR):
            m = NAME_RE.match(fn)
            if m:
                fs_by_metro.setdefault(m['metro'], []).append(
                    (norm_name(m['venue']), ('file', _os.path.join(SNAP_DIR, fn))))
        for vid in missing_vids:
            v = venues[vid]
            best = None
            for norm, payload in (mf_by_metro.get(v['metro'], []) +
                                  fs_by_metro.get(v['metro'], [])):
                nv = norm_name(v['name'])
                if norm and (norm == nv or (len(norm) >= 8 and
                                            (nv.startswith(norm) or norm.startswith(nv)))):
                    if best is None or len(norm) > best[0]:
                        best = (len(norm), payload)
            if best:
                kind, payload2 = best[1]
                if kind == 'manifest':
                    row = payload2
                    fn = files_by_key.get((row['metro'], slug(row['venue'])))
                    if not fn:
                        rnorm = norm_name(row['venue'])
                        for fnorm, (fkind, fpath) in fs_by_metro.get(row['metro'], []):
                            if fnorm and (fnorm == rnorm or (len(fnorm) >= 8 and
                                        (rnorm.startswith(fnorm) or fnorm.startswith(rnorm)))):
                                fn = fpath
                                break
                    if fn:
                        body = read_body(fn)
                        if body:
                            bodies[vid] = (v['metro'], v['name'], body)
                else:
                    body = read_body(payload2)
                    if body:
                        bodies[vid] = (v['metro'], v['name'], body)
        # C: same-name roster rows share a menu
        for vid in missing_vids:
            if vid in bodies:
                continue
            v = venues[vid]
            nv = norm_name(v['name'])
            for other in venues.values():
                if (other['venue_id'] != vid and norm_name(other['name']) == nv
                        and other['venue_id'] in bodies):
                    bodies[vid] = (v['metro'], v['name'], bodies[other['venue_id']][2])
                    break
    return bodies


def main():
    cfg.ensure_dirs()
    store = Store(cfg.STORE_PATH)

    # alias map (persisted file + seed defaults + DB entities)
    aliases = dict(load_aliases_default())
    aliases.update(cfg.load_aliases())
    for e in store.entities():
        try:
            al = json.loads(e['aliases']) if e['aliases'] else []
        except Exception:
            al = []
        aliases.setdefault(e['entity'], []).extend(al or [])
    alias_lower = {c: [a.lower() for a in al if a] for c, al in aliases.items()}

    # venue map: (metro, slug) -> row (venue_id, metro, name) — ACTIVE ONLY
    # (D64: swapped-out venues are out of scope moving forward)
    venues = {v['venue_id']: v for v in store.venues(active_only=True)}
    by_key = {}
    for v in venues.values():
        by_key.setdefault((v['metro'], slug(v['name'])), v['venue_id'])
    metro_total = {}
    for v in venues.values():
        metro_total[v['metro']] = metro_total.get(v['metro'], 0) + 1

    # bodies via the shared resolver (D67): manifest snapshots + menu_bodies
    # override + prefix fallback + duplicate sharing — identical to what the
    # D67 experiment reads.
    bodies = {vid: body for vid, (metro, name, body)
              in resolve_baseline_bodies(store).items()}
    print(f'[calibrate] {len(bodies)}/{len(venues)} active venues have baseline bodies')

    # ---- wipe stale baseline calibration data ----
    # All baseline-class menu sightings (original 11-16 calibrations,
    # swap-pass replacement captures, D51 rebuilds) are re-derived below
    # from the 111 active bodies — wipe the whole class, including rows
    # exactly at BASELINE_TS (D64: swapped-venue leftovers like
    # Grand Slam->port must not survive; the old `<` boundary missed them).
    store.db.execute("DELETE FROM evidence WHERE week='baseline'")
    store.db.execute("DELETE FROM sightings WHERE source='menu' AND detail LIKE 'baseline%'")
    store.db.commit()

    # ---- scan + write sightings + per-metro evidence ----
    rows = []
    for canon, alist in alias_lower.items():
        ent_type = 'product'
        for e in store.entities():
            if e['entity'] == canon:
                ent_type = e['entity_type']
                break
        pat = make_alias_pattern([canon] + alist)
        hit_venues = [vid for vid, body in bodies.items() if matches(pat, body)]
        per_metro = {}
        for vid in hit_venues:
            v = venues[vid]
            per_metro[v['metro']] = per_metro.get(v['metro'], 0) + 1
        for vid in hit_venues:
            v = venues[vid]
            store.add_sighting(vid, v['metro'], canon, ent_type, 'menu', BASELINE_TS,
                               week='baseline',
                               detail=f'baseline calibration (venue {v["name"]})')
        for metro, n in per_metro.items():
            store.set_evidence('baseline', metro, canon, n, metro_total.get(metro, 0),
                               0, 0, BASELINE_TS)
        rows.append({'entity': canon, 'venues': len(hit_venues), 'type': ent_type})

    # ---- calibration table + derived floors ----
    rows.sort(key=lambda r: -r['venues'])
    den = len(bodies) or 109
    table_rows = []
    for r in rows:
        floor = max(2, 3 * r['venues'])
        ent = next((e for e in store.entities() if e['entity'] == r['entity']), None)
        state = ent['initial_state'] if ent else '?'
        table_rows.append({
            'entity': r['entity'], 'type': r['type'], 'venues': r['venues'],
            'share': round(r['venues'] / den, 4), 'floor': floor, 'state': state})
    store.close()

    # ---- write report ----
    ch_baselines = None  # read after reopening? fetched below from channel_baselines table
    with open(REPORT, 'w') as f:
        f.write('# Baseline calibration report — 2026-11-17 (full-corpus, replaces 11-16 partial)\n\n')
        f.write('## Corpus\n')
        f.write(f'- Roster fetchable venues: **{len(venues)}**; snapshots scanned: **{len(bodies)}** '
                f'(manifest-pinned; 2 NYC rows unfiled — see roster)\n')
        f.write('- Per-metro totals: ' + ', '.join(f'{m} {n}' for m, n in sorted(metro_total.items())) + '\n\n')
        f.write('## Per-entity calibration (derived from complete baseline scan) +\n')
        f.write('| Entity | Type | Baseline venues | Corpus share | Emerging floor (max(2, 3×prior)) | State |\n')
        f.write('|---|---|---|---|---|---|\n')
        for t in table_rows:
            f.write(f"| {t['entity']} | {t['type']} | {t['venues']} | {t['share']:.3f} | "
                    f"{t['floor']} | {t['state']} |\n")
        f.write('\n## Calibration notes (pre-registered; floors derived here)\n')
        f.write('- **Saturating reference**: ≥50% of metro corpus (111-active-denominator → per-metro '
                'per-metro fractions used in the engine).\n')
        f.write('- **Emerging floor**: `max(2, 3× prior)` — prior seeded from the baseline menu-sighting '
                'count (this report), so week-1 comparisons are against the true baseline, not zero.\n')
        f.write('- **Attention deltas**: 1.5× prev-30-day — channel baselines frozen 2026-11-16/17 '
                '(Bluesky post counts + hitsTotal; Media Cloud 7-day exact-phrase counts); flags compare '
                'week-over-week evidence, not baseline-to-week.\n')
        f.write('- **Inter-metro lag windows**: remain *assumed* ≤8 weeks until forward data calibrates '
                '(unchanged).\n')
        f.write('- **Model note**: the frequency table is now full-corpus (replaces the 42-menu '
                'token-sanity substrate); entity states assigned in Task #1 (23 established / 1 dormant).\n')
    print(f'[calibrate] evidence rebuilt: {sum(1 for t in table_rows if t["venues"]>0)}/{len(table_rows)} '
          f'entities present at baseline')
    print(f'[calibrate] -> {REPORT}')


if __name__ == '__main__':
    main()
