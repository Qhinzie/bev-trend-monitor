# D78 report-memory suite — authored by the testing lead (branch test/d78-report-memory,
# merged into astra_pass 2026-11-27); validates the D78 prior-report port
# (testing-plan T9): continuity, last-capture-only, stub exclusion, scratch
# continuity (R7h), real "no flags" reports kept (R7i).
"""NEG report-memory suite: D78 prior-report continuity (testing plan T9).

D78: each report's prompt carries the PREVIOUS capture's report as
continuity context — last capture only, per entity (trend_report) or per
batch (week_report). Error stubs, empty reports and the "No flags" batch
stub are never fed forward.

  NEG-R7   two captures -> the second capture's prompt carries the first
           capture's report (batch and per-entity).
  NEG-R7b  last capture only: the third capture's prompt carries the
           second's report, never the first's.
  NEG-R7c  a prior report with status='error' is skipped.
  NEG-R7d  a prior report that is empty / whitespace is skipped.
  NEG-R7e  the prior "No flags ... nothing to report" batch stub is skipped.
  NEG-R7f  the first real capture has no prior block (baseline has no report).
  NEG-R7g  refreshing the latest capture still reads the capture BEFORE it,
           never its own earlier report.
  NEG-R7h  a scratch capture (verify-*) between two real captures does not
           break continuity: the prior is the last REAL capture.
  NEG-R7i  a real prior report that merely contains the words "no flags"
           is still fed forward (only the stub is excluded).

The LLM is never called: report.llm_call is replaced by a stub that records
the prompt and returns canned text. Throwaway stores only; no network, no
key needed. Run from the repo root:

    python scripts/synth/neg_report_memory.py   # or: python -m pytest scripts/synth/neg_report_memory.py
"""
import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from monitor import events                 # noqa: E402
from monitor import report                 # noqa: E402
from monitor.store import Store            # noqa: E402
from monitor.ingest import Ingester        # noqa: E402
from monitor.flags import FlagEngine       # noqa: E402

MARKS = ("PREVIOUS CAPTURE'S REPORT",   # trend_report prior block
         "PRIOR CAPTURE'S REPORT")      # week_report prior block


class FakeLLM:
    """Stands in for report.llm_call: records prompts + max_tokens, returns
    canned text. Mirrors the REAL llm_call's max_tokens default at
    construction so recorded tokens reflect the shipping contract (the
    report sites rely on the module default; the fake must not shadow it
    with its own)."""

    def __init__(self):
        import inspect
        real_default = inspect.signature(report.llm_call).parameters['max_tokens'].default
        self.prompts = []
        self.tokens = []
        self.reply = None
        self._default_tokens = real_default

    def __call__(self, prompt, max_tokens=None, temperature=None):
        self.prompts.append(prompt)
        self.tokens.append(max_tokens if max_tokens is not None else self._default_tokens)
        return self.reply or f'REPORT-{len(self.prompts)}'


def _store():
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    st = Store(path)
    events.bind(st)
    return st, path


def _drop(st, path):
    try:
        st.close()
    finally:
        pathlib.Path(path).unlink(missing_ok=True)


def _seed(st):
    vids = {}
    for m in ('NYC', 'Chicago'):
        for i in range(4):
            vids[(m, i)] = st.upsert_venue(m, f'{m} venue {i}', 'bar',
                                           f'https://{m.lower()}.example/{i}', 'html-menu')
    st.upsert_entity('yuzu', 'ingredient', aliases=['yuzu'])
    return vids


def _capture(st, vids, tag, hits=3):
    """One capture of `tag`: yuzu on `hits` of 4 venues per metro."""
    ing = Ingester(st, tag)
    ing.aliases = {'yuzu': ['yuzu']}
    for (m, i), vid in vids.items():
        if i < hits:
            ing.scan_menu(vid, m, f'{m} venue {i}', 'Yuzu Sour  $14')
    ing.write_evidence({}, {'yuzu': 3}, {'yuzu': 1})
    FlagEngine(st, tag).run()


def _with_fake_llm(fn):
    """Run fn(st, vids, llm) on a seeded throwaway store with the LLM stubbed."""
    st, path = _store()
    saved = report.llm_call
    llm = FakeLLM()
    report.llm_call = llm
    try:
        fn(st, _seed(st), llm)
    finally:
        report.llm_call = saved
        _drop(st, path)


def _prior_block(prompt):
    hits = [prompt.find(m) for m in MARKS if m in prompt]
    return prompt[min(hits):] if hits else ''


# ---------------------------------------------------------------- R7
def test_neg_r7_second_capture_reads_first_report():
    def body(st, vids, llm):
        _capture(st, vids, 'cap-1')
        assert report.week_report(st, 'cap-1') == 'REPORT-1'
        assert report.trend_report(st, 'cap-1', 'yuzu') == 'REPORT-2'
        _capture(st, vids, 'cap-2')
        report.week_report(st, 'cap-2')
        report.trend_report(st, 'cap-2', 'yuzu')
        batch, entity = llm.prompts[2], llm.prompts[3]
        assert 'cap-1' in st.capture_weeks_ordered() and 'REPORT-1' in _prior_block(batch), 'batch prompt lacks the prior batch report'
        assert 'cap-1' in _prior_block(batch), 'batch prior block does not name the prior capture'
        assert 'REPORT-2' in _prior_block(entity), 'entity prompt lacks the prior entity report'
        assert 'REPORT-1' not in entity, 'entity prompt picked up the BATCH report'
    _with_fake_llm(body)


def test_neg_r7b_last_capture_only():
    def body(st, vids, llm):
        for n, tag in enumerate(('cap-1', 'cap-2', 'cap-3'), 1):
            _capture(st, vids, tag)
            llm.reply = f'BATCH-{tag}'
            report.week_report(st, tag)
        third = llm.prompts[2]
        assert 'BATCH-cap-2' in _prior_block(third), 'third prompt lacks the second report'
        assert 'BATCH-cap-1' not in third, 'third prompt reaches back two captures'
    _with_fake_llm(body)


def test_neg_r7c_prior_error_report_is_skipped():
    def body(st, vids, llm):
        _capture(st, vids, 'cap-1')
        st.save_report('cap-1', report.BATCH_ENTITY, 'ERROR-STUB-TEXT', status='error')
        st.save_report('cap-1', 'yuzu', 'ERROR-STUB-TEXT', status='error')
        _capture(st, vids, 'cap-2')
        report.week_report(st, 'cap-2')
        report.trend_report(st, 'cap-2', 'yuzu')
        for p in llm.prompts:
            assert not _prior_block(p) and 'ERROR-STUB-TEXT' not in p, 'error report fed forward'
    _with_fake_llm(body)


def test_neg_r7d_prior_empty_report_is_skipped():
    def body(st, vids, llm):
        _capture(st, vids, 'cap-1')
        st.save_report('cap-1', report.BATCH_ENTITY, '   \n', status='ok')
        st.save_report('cap-1', 'yuzu', '', status='ok')
        _capture(st, vids, 'cap-2')
        report.week_report(st, 'cap-2')
        report.trend_report(st, 'cap-2', 'yuzu')
        for p in llm.prompts:
            assert not _prior_block(p), 'empty prior report produced a prior block'
    _with_fake_llm(body)


def test_neg_r7e_no_flags_stub_is_skipped():
    def body(st, vids, llm):
        _capture(st, vids, 'cap-1')
        st.db.execute("DELETE FROM flags WHERE week='cap-1'")   # a capture with no flags
        st.db.commit()
        stub = report.week_report(st, 'cap-1')
        assert not llm.prompts, 'no-flag capture should not call the LLM'
        assert 'no flags' in stub.lower(), f'unexpected stub: {stub!r}'
        _capture(st, vids, 'cap-2')
        report.week_report(st, 'cap-2')
        assert not _prior_block(llm.prompts[0]), 'the "No flags" stub was fed forward'
    _with_fake_llm(body)


def test_neg_r7f_first_capture_has_no_prior_block():
    def body(st, vids, llm):
        _capture(st, vids, 'baseline')               # calibration, never reported (D59)
        _capture(st, vids, 'cap-1')
        report.week_report(st, 'cap-1')
        report.trend_report(st, 'cap-1', 'yuzu')
        for p in llm.prompts:
            assert not _prior_block(p), 'first capture got a prior block'
    _with_fake_llm(body)


def test_neg_r7g_refresh_of_latest_reads_the_capture_before_it():
    def body(st, vids, llm):
        _capture(st, vids, 'cap-1')
        llm.reply = 'BATCH-cap-1'
        report.week_report(st, 'cap-1')
        _capture(st, vids, 'cap-2')
        llm.reply = 'BATCH-cap-2-first'
        report.week_report(st, 'cap-2')
        _capture(st, vids, 'cap-2')                  # refresh the latest (D90 Case A)
        llm.reply = 'BATCH-cap-2-refresh'
        report.week_report(st, 'cap-2')
        refresh = llm.prompts[-1]
        assert 'BATCH-cap-1' in _prior_block(refresh), 'refresh lost the prior capture'
        assert 'BATCH-cap-2-first' not in refresh, 'refresh fed its own earlier report forward'
    _with_fake_llm(body)


def test_neg_r7h_scratch_capture_does_not_break_continuity():
    def body(st, vids, llm):
        _capture(st, vids, 'cap-1')
        llm.reply = 'BATCH-cap-1'
        report.week_report(st, 'cap-1')
        _capture(st, vids, 'verify-smoke')           # scratch tag, has_capture() is False
        _capture(st, vids, 'cap-2')
        llm.reply = 'BATCH-cap-2'
        report.week_report(st, 'cap-2')
        assert 'BATCH-cap-1' in _prior_block(llm.prompts[-1]), (
            'prior block missing: prior_capture_week(cap-2) = '
            f'{st.prior_capture_week("cap-2")!r}, not the last real capture')
    _with_fake_llm(body)


def test_neg_r7i_real_report_mentioning_no_flags_is_kept():
    def body(st, vids, llm):
        _capture(st, vids, 'cap-1')
        llm.reply = 'Yuzu is Saturating in NYC; Chicago shows no flags beyond that.'
        report.week_report(st, 'cap-1')
        _capture(st, vids, 'cap-2')
        llm.reply = None
        report.week_report(st, 'cap-2')
        assert 'Chicago shows no flags' in _prior_block(llm.prompts[-1]), (
            'a real report was dropped because it contains the words "no flags"')
    _with_fake_llm(body)


def test_neg_r7j_report_calls_use_8k_max_tokens():
    """2026-11-29 real-capture finding: the 2nd capture's report came back
    EMPTY at 4k max_tokens — the D78 prior block lengthens the prompt and
    the reasoning model consumed the cap (8001's Qwen class; report.py
    documents 'content may be null at low max_tokens'). 8k fixes it
    (scratch-tested). Both report sites must request 8000."""
    def body(st, vids, llm):
        _capture(st, vids, 'cap-1')
        assert report.week_report(st, 'cap-1') == 'REPORT-1'
        assert report.trend_report(st, 'cap-1', 'yuzu') == 'REPORT-2'
        assert llm.tokens == [8000, 8000], f'max_tokens per call: {llm.tokens}'
    _with_fake_llm(body)


def test_neg_r7k_evidence_splits_nonlocal_from_local():
    """2026-11-30 (the back-end lead): the evidence string rendered national Bluesky/
    Media counts on EVERY metro line ('Denver: menu 6/12 | bluesky 41 |
    media 55') — the LLM read them as city-specific and made metro-level
    channel claims in the report (the testing lead's D12 same finding). The input
    shape is now: MENU INCIDENCE per metro (local) + NONLOCAL CHANNELS
    (one bluesky + one media value, never under a metro label). Also:
    the saturating flag rationale must carry its SCOPE (metro + frac),
    not just the flag name."""
    def body(st, vids, llm):
        _capture(st, vids, 'cap-1')          # yuzu 3/4 in NYC + Chicago -> saturating (0.75 >= 0.5)
        assert report.week_report(st, 'cap-1') == 'REPORT-1'
        p = llm.prompts[0]
        # national block present, exactly one, carrying the channel values
        assert p.count('NONLOCAL CHANNELS') == 1, p
        assert 'bluesky 3' in p and 'media 1' in p
        # metro lines carry menu only — never a channel value under a city
        nyc_line = [l for l in p.split('\n') if l.startswith('NYC') or l.startswith('  NYC')]
        assert nyc_line and 'bluesky' not in nyc_line[0] and 'media' not in nyc_line[0], nyc_line
        # saturating rationale carries metro + frac score
        assert 'saturating' in p and '0.75' in p.replace('0.750','0.75'), 'saturating scope missing'
        # 'Denver' only appears inside the DON'T-AGGREGATE instruction example,
        # never as an evidence metro (fixture metros are NYC/Chicago)
        ev_region = p[p.find('MENU INCIDENCE'):p.find('Write the report')]
        assert 'Denver' not in ev_region, 'evidence region has a stray metro'
        # menu block precedes the national block in the evidence region
        assert ev_region.find('NONLOCAL CHANNELS') > ev_region.find('Chicago:'), ev_region
    _with_fake_llm(body)


def test_neg_r7l_flag_rationale_carries_scope_for_all_flags():
    """2026-11-30: _flag_rationale rendered media/bsky/diffusing scope but
    NOT saturating/adopting/emerging — those three fell through to a bare
    flag name ('FLAG RATIONALE: saturating') leaving the LLM to guess what
    the gate fired on. Each flag's stored evidence JSON carries its scope:
    saturating {metro, frac}, adopting {metros, corroborations}, emerging
    {count, prior}. The rationale must render it."""
    def body(st, vids, llm):
        _capture(st, vids, 'cap-1')   # saturating in both metros (3/4 >= 0.5)
        assert report.trend_report(st, 'cap-1', 'yuzu') == 'REPORT-1'
        p = llm.prompts[0]
        assert 'saturating' in p and 'frac 0.75' in p, p
    _with_fake_llm(body)


def test_neg_r7m_prompt_revision_pass():
    """2026-11-30 (the back-end lead, revision pass on the prompt):
    1. word-for-word sentence repetition across reports is EXCLUSIVELY
       disallowed (reports repeated sentences verbatim),
    2. a fail is distinct from a MEASURED ZERO and the prompt must say so
       ('empty slots reflect unmeasured pulls' collapsed the distinction),
    3. internal reasoning guidelines must NOT be shared with the user,
    4. channel counts retain unit/scope limits (the later grounding revision
       prohibits ranking posts against stories, regardless of their counts),
    5. week-level calendar wording is purged (on-demand captures, D69)."""
    def body(st, vids, llm):
        _capture(st, vids, 'cap-1')
        assert report.week_report(st, 'cap-1') == 'REPORT-1'
        assert report.trend_report(st, 'cap-1', 'yuzu') == 'REPORT-2'
        for p in llm.prompts:
            # 1. no-copy rule present in BOTH prompts
            assert 'REPEAT' in p and 'word-for-word' in p.lower(), 'no-copy rule'
            # 2. measured-zero vs fail distinction present
            assert 'MEASURED ZERO' in p or 'measured zero' in p.lower(), 'zero-vs-fail'
            assert 'UNMEASURED' in p, 'unmeasured'
            # 3. internal guidance not shared
            assert 'never share' in p.lower() or 'do not explain' in p.lower() \
                or 'internal' in p.lower(), 'internal-guidance rule'
            # 4. channel-comparison guidance remains present
            assert 'heavier' in p or 'weight' in p.lower() or 'SIZE' in p, 'weight rule'
            # 5. no week-level calendar wording in the prompt
            for bad in ('next week', 'week-level', 'WEEK: ', '[prior week', 'Weekly report'):
                assert bad not in p, f'calendar wording remains: {bad!r}'
    _with_fake_llm(body)


def main():
    tests = [(n, f) for n, f in sorted(globals().items())
             if n.startswith('test_') and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f'PASS  {name}')
        except Exception as e:     # noqa: BLE001 - report every failure
            failed += 1
            print(f'FAIL  {name}: {type(e).__name__}: {str(e)[:300]}')
    print(f'\n{len(tests) - failed}/{len(tests)} passed')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
