"""Offline safeguards for the experiment, not tests of model correctness."""
import json
import pathlib
import sys
import tempfile
import unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]))
from scripts.synth import report_prompt_experiment as exp


class Experiment(unittest.TestCase):
    def test_held_out_names_and_complete_factorial(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=pathlib.Path(tmp)
            exp.prepare(path)
            manifest=json.loads((path/'manifest.json').read_text())
            self.assertEqual(len(manifest['tasks']),28)
            for case in ('scope_counts','gaps','prior_errors','capacity25'):
                tasks=[t for t in manifest['tasks'] if t['case']==case]
                self.assertEqual({t['arm'] for t in tasks},set(exp.ARMS))
                self.assertEqual(len(tasks),4 if case=='capacity25' else 8)
                self.assertTrue(all(t['entities']==tasks[0]['entities'] and t['prior']==tasks[0]['prior'] for t in tasks))
                self.assertTrue(all(f['name'] not in exp.EXAMPLES.lower() for f in tasks[0]['entities']))

    def test_shared_definitions_reduce_repetition_without_losing_facts(self):
        base,_=exp.build_prompt('capacity25')
        versions,count=exp.variants(base)  # shared() also asserts byte-exact expansion
        self.assertGreater(count,5)
        self.assertLess(len(versions['shared_definitions']),len(base))
        self.assertLess(len(versions['combined']),len(base))
        for i in range(25):
            self.assertIn(f'fixture drink {i:02d}',versions['combined'])
        self.assertIn('US collection 34412234',versions['combined'])
        self.assertIn('NEVER REPEAT VERBATIM',versions['combined'])
        self.assertIn('VARY THE SHAPE',versions['combined'])
        self.assertIn("PRIOR CAPTURE'S REPORT",versions['combined'])

    def test_fixture_exercises_baseline_windows_and_missingness(self):
        prompt,_=exp.build_prompt('scope_counts')
        self.assertIn('baseline venues 4',prompt)
        self.assertIn('2026-09: 5 stories; 2025-09: 2 stories; 2024-09: 2 stories',prompt)
        prompt,_=exp.build_prompt('gaps')
        self.assertIn('LA 3/4 panel menus readable',prompt)
        self.assertIn('bluesky — (unmeasured)',prompt)
        self.assertIn('media —',prompt)
        self.assertIn('bluesky 0',prompt)
        self.assertIn('vol30 32 vs 12',prompt)

    def test_prepare_cannot_overwrite_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=pathlib.Path(tmp)
            (path/'results.jsonl').write_text('preserve')
            with self.assertRaises(ValueError): exp.prepare(path)
            self.assertEqual((path/'results.jsonl').read_text(),'preserve')

    def test_limit_followup_reuses_capacity_prompts(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=pathlib.Path(tmp)/'original'; dest=pathlib.Path(tmp)/'limits'
            exp.prepare(source); exp.prepare_limits(source,dest)
            manifest=json.loads((dest/'manifest.json').read_text())
            self.assertEqual(len(manifest['tasks']),4)
            self.assertEqual({t['max_tokens'] for t in manifest['tasks']},{None,16000})
            for t in manifest['tasks']:
                self.assertEqual((dest/t['prompt_file']).read_text(),(source/t['prompt_file']).read_text())

    def test_screen_is_not_a_semantic_judge(self):
        task={'entities':[{'name':'x'}],'prior':'This prior sentence is sufficiently long to test exact copying.'}
        screening=exp.screen('x: Do not infer retail demand. This prior sentence is sufficiently long to test exact copying.',task)
        self.assertIn('retail',screening['review_terms'])  # valid negation still needs review
        self.assertEqual(len(screening['prior_sentence_repeats']),1)
        self.assertNotIn('pass',screening)


if __name__=='__main__':unittest.main()
