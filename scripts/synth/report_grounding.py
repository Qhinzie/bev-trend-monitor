"""Report evidence regressions; optional live prose evaluation on throwaway stores.

Run directly for offline checks. For live samples, set LLM_API_KEY and use
--live-output PATH. Outputs are synthetic evaluation artifacts, not captures.
Review live prose manually; successful generation alone is not a semantic pass.
"""
import argparse
import json
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from monitor import report
from monitor.store import Store
from scripts.synth.neg_report_memory import _seed, _capture


def fixture(st, tag):
    vids = _seed(st)
    _capture(st, vids, tag)
    st.clear_flags(tag, ('saturating', 'adopting', 'diffusing', 'emerging'))
    st.set_flag(tag, 'yuzu', 'saturating', 'active', [{'metro': 'NYC', 'frac': .75}])
    st.set_evidence(tag, 'Chicago', 'yuzu', 1, 4, 75, 41, 'fixture')
    st.set_evidence(tag, 'NYC', 'yuzu', 3, 4, 75, 41, 'fixture')
    st.set_channel_baseline('yuzu', 'bluesky_vol7', 75, tag=tag)
    st.upsert_entity('whiskey smash', 'cocktail', aliases=['whiskey smash'])
    for metro in ('Chicago', 'NYC'):
        st.set_evidence(tag, metro, 'whiskey smash', 0, 4, 0, 1, 'fixture')
    st.set_channel_baseline('whiskey smash', 'bluesky_vol7', 0, tag=tag)
    st.set_flag(tag, 'whiskey smash', 'emerging:media', 'active', [{
        'emergence_month': '202610', 'baseline_venues': 0,
        'hits': [['202501', 999, 100, 100, 9.99, 9.99],
                 ['202610', 5, 2, 2, 2.5, 2.5],
                 ['202611', 5, 2, 2, 2.5, 2.5]]}])


class Grounding(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.st = Store(pathlib.Path(self.tmp.name) / 'fixture.db')
        fixture(self.st, 'cap-1')

    def tearDown(self):
        self.st.close()
        self.tmp.cleanup()

    def test_vector_uses_stored_qualifying_pair_with_years(self):
        vector, _ = report.build_evidence_string(self.st, 'cap-1', 'whiskey smash')
        for month in ('10', '11'):
            self.assertIn(f'2026-{month}: 5 stories; 2025-{month}: 2 stories; 2024-{month}: 2 stories', vector)
        self.assertNotIn('999', vector)
        self.assertIn('media 1', vector)  # short-window snapshot stays separate
        # Ratios from unrelated historical hits must not leak via rationale either.
        self.assertNotIn('9.99', report._flag_rationale(self.st, 'cap-1', 'whiskey smash'))

    def test_december_pair_and_missing_counts(self):
        self.st.clear_flags('cap-1', ('emerging:media',))
        self.st.set_flag('cap-1', 'whiskey smash', 'emerging:media', 'active', [{
            'emergence_month': '202512', 'hits': [['202512', 5, 2, 2]]}])
        vector, _ = report.build_evidence_string(self.st, 'cap-1', 'whiskey smash')
        self.assertIn('2025-12: 5 stories; 2024-12: 2 stories; 2023-12: 2 stories', vector)
        self.assertIn('202601: stored comparison counts unavailable', vector)
        self.assertNotIn('2026-01: 0', vector)

    def test_both_paths_receive_facts_and_retain_style(self):
        prompts = []
        with patch.object(report, 'llm_call', side_effect=lambda p, **kw: prompts.append(p) or 'Fixture'):
            report.week_report(self.st, 'cap-1')
            report.trend_report(self.st, 'cap-1', 'whiskey smash')
        for prompt in prompts:
            self.assertIn('2026-10: 5 stories', prompt)
            self.assertIn('on-premise', prompt)
            self.assertIn('Name the qualifying metro(s)', prompt)
            self.assertIn('VARY THE SHAPE', prompt)
            self.assertIn('NEVER REPEAT VERBATIM', prompt)
            self.assertNotIn('which NATIONAL channel leads', prompt)
            self.assertNotIn('CHANNELS ARE NATIONAL', prompt)
        self.assertIn('saturating | NYC frac 0.75', prompts[0])
        self.assertNotIn('saturating | Chicago', prompts[0])


def live(output):
    samples = []
    with tempfile.TemporaryDirectory() as tmp:
        st = Store(pathlib.Path(tmp) / 'live-evaluation.db')
        try:
            fixture(st, 'cap-1')
            for tag in ('cap-1', 'cap-2'):
                if tag == 'cap-2':
                    fixture(st, tag)
                text = report.week_report(st, tag, temperature=.6)
                row = dict(st.reports(week=tag, entity=report.BATCH_ENTITY)[0])
                samples.append({'case': 'batch-' + tag, 'status': row['status'],
                                'prompt_hash': row['prompt_hash'], 'text': text})
                pathlib.Path(output).write_text(json.dumps(samples, indent=2) + '\n')
                print(samples[-1]['case'], row['status'], flush=True)
            text = report.trend_report(st, 'cap-2', 'whiskey smash', temperature=.6)
            row = dict(st.reports(week='cap-2', entity='whiskey smash')[0])
            samples.append({'case': 'per-entity-media', 'status': row['status'],
                            'prompt_hash': row['prompt_hash'], 'text': text})
            pathlib.Path(output).write_text(json.dumps(samples, indent=2) + '\n')
            print(samples[-1]['case'], row['status'], flush=True)
        finally:
            st.close()
    return 0 if all(s['status'] == 'ok' for s in samples) else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--live-output')
    args = parser.parse_args()
    if args.live_output:
        sys.exit(live(args.live_output))
    unittest.main(argv=[sys.argv[0]])
