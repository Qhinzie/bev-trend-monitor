"""D13: real ingest and prompt paths, network replaced with fixture responses."""
import sys, pathlib, tempfile, json, unittest
from unittest.mock import patch
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from monitor import ingest, report, events
from monitor.store import Store

class Response:
    def __init__(self, data): self.data = data
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def read(self): return json.dumps(self.data).encode()

class D13(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(pathlib.Path(self.tmp.name) / 'test.db')
        self.event_destination = events.destination(pathlib.Path(self.tmp.name) / 'test.db')
        self.event_destination.__enter__()
    def tearDown(self):
        self.event_destination.__exit__(None, None, None)
        self.store.close(); self.tmp.cleanup()
    def pull(self, vol7, windows=None):
        replies = iter([
            {'accessJwt':'fixture', 'didDoc':{'service':[{'serviceEndpoint':'https://fixture.invalid'}]}},
            {'posts':[{} for _ in range(50)], 'hitsTotal':900},
            *(windows if windows is not None else [{'hitsTotal':vol7}, {'hitsTotal':400}, {'hitsTotal':200}])])
        with patch.object(ingest.cfg, 'BSKY_APP_PASSWORD', 'fixture'), patch.object(ingest.cfg, 'BSKY_IDENTIFIER', 'fixture'), patch('urllib.request.urlopen', side_effect=lambda *a, **k: Response(next(replies))), patch.object(ingest.time, 'sleep'):
            return ingest.Ingester(self.store, 'cap').pull_bluesky_counts(['yuzu'], tag='cap')
    def test_count_uses_window_not_search_page(self):
        self.assertEqual(self.pull(75), {'yuzu':75})
    def test_window_count_reaches_evidence_and_both_prompts(self):
        from scripts.synth.neg_integrity import _seed
        vids = _seed(self.store)
        counts = self.pull(75)
        ing = ingest.Ingester(self.store, 'cap')
        ing.aliases = {'yuzu':['yuzu']}
        vid = next(iter(vids.values()))
        ing.scan_menu(vid, 'NYC', 'fixture venue', 'Yuzu Sour $14')
        ing.write_evidence({}, counts, {'yuzu':41})
        rows = [e for e in self.store.evidence('cap') if e['entity']=='yuzu']
        self.assertTrue(rows)
        self.assertTrue(all(e['bluesky_count']==75 for e in rows))
        self.store.set_flag('cap','yuzu','emerging:bsky','active',[])
        prompts = []
        def fake_llm(prompt, **kwargs):
            prompts.append(prompt)
            return 'Fixture prose only; not an actual model evaluation.'
        with patch.object(report, 'llm_call', side_effect=fake_llm):
            report.trend_report(self.store,'cap','yuzu')
            report.week_report(self.store,'cap')
        self.assertEqual(len(prompts),2)
        for prompt in prompts:
            self.assertIn('bluesky 75', prompt)
            self.assertIn('not directly comparable', prompt)
            self.assertIn('8 days', prompt)
    def test_zero_is_measured(self):
        self.assertEqual(self.pull(0), {'yuzu':0})
    def test_missing_window_is_unmeasured(self):
        self.assertEqual(self.pull(None), {})
    def test_explicit_zero_in_all_windows_is_measured(self):
        windows = [{'hitsTotal':0, 'posts':[]} for _ in range(3)]
        self.assertEqual(self.pull(0, windows), {'yuzu':0})
        rows = self.store.db.execute("SELECT count FROM channel_baselines WHERE source IN ('bluesky_vol7','bluesky_vol30','bluesky_vol30_prev')").fetchall()
        self.assertEqual([r['count'] for r in rows], [0,0,0])

    def test_empty_page_without_total_is_not_zero(self):
        for response in ({'posts':[]}, {'posts':[], 'cursor':'more'}, {'posts':[{}]}, {}):
            with self.subTest(response=response):
                self.assertEqual(self.pull(None, [response]), {})
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM channel_baselines WHERE source='bluesky_vol7'").fetchone()[0], 0)

    def test_missing_prior_total_is_unmeasured_and_channel_gap(self):
        counts = self.pull(7, [{'hitsTotal':7}, {'hitsTotal':10}, {'posts':[]}])
        self.assertEqual(counts, {})
        self.assertIn('bluesky', ingest.channel_gaps(['yuzu'], counts, {'yuzu':0}))
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM channel_baselines WHERE source='bluesky_vol30_prev'").fetchone()[0], 0)

    def test_invalid_totals_are_unmeasured_in_every_window(self):
        for index in range(3):
            for value in (None, -1, True, '0', 1.5):
                with self.subTest(index=index, value=value):
                    windows = [{'hitsTotal':7}, {'hitsTotal':10}, {'hitsTotal':2}]
                    windows[index] = {'hitsTotal':value, 'posts':[]}
                    self.assertEqual(self.pull(7, windows), {})

    def test_prompt_defines_units_and_window(self):
        self.store.set_evidence('cap','Denver','yuzu',2,12,50,41,'fixture')
        self.store.set_channel_baseline('yuzu','bluesky_vol7',75,tag='cap')
        text, _ = report.build_evidence_string(self.store,'cap','yuzu')
        self.assertIn('bluesky 75', text)
        self.assertIn('7-day', text)
        self.assertIn('posts', text)
        self.assertIn('stories', text)
        self.assertIn('8 days', text)
        self.assertIn('not directly comparable', text)
    def test_legacy_count_not_relabelled_as_volume(self):
        self.store.set_evidence('old','Denver','yuzu',2,12,50,41,'fixture')
        text, _ = report.build_evidence_string(self.store,'old','yuzu')
        self.assertIn('legacy', text)
        self.assertIn('50', text)

if __name__ == '__main__': unittest.main()
