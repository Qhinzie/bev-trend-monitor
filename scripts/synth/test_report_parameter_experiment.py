import json
import pathlib
import sys
import tempfile
import unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]))
from scripts.synth import report_prompt_experiment as exp
from scripts.synth import report_parameter_experiment as params

class Parameters(unittest.TestCase):
    def test_controlled_matrix_preserves_prompts_and_facts(self):
        source=pathlib.Path(__file__).resolve().parents[2]/'docs/report_prompt_experiment_2026-11-30/primary'
        with tempfile.TemporaryDirectory() as tmp:
            dest=pathlib.Path(tmp);params.prepare(source,dest)
            tasks=json.loads((dest/'manifest.json').read_text())['tasks']
            self.assertEqual(len(tasks),35)
            for t in tasks:
                self.assertEqual((source/t['prompt_file']).read_text(),(dest/t['prompt_file']).read_text())
                self.assertEqual(t['max_tokens'],16000)
                self.assertEqual(t['timeout'],120)
                self.assertEqual({k:t[k] for k in ('temperature','top_p','enable_thinking') if k in t},params.ARMS[t['arm']])
            for arm in params.ARMS:
                self.assertEqual(sum(t['arm']==arm for t in tasks),7)
            with self.assertRaises(ValueError):params.prepare(source,dest)

    def test_payload_only_changes_explicit_parameters(self):
        manifest=dict(model='fixture',temperature=.6,max_tokens=8000)
        base=exp.request_payload(manifest,{},'same prompt')
        self.assertNotIn('top_p',base);self.assertNotIn('chat_template_kwargs',base)
        self.assertEqual(exp.request_payload(manifest,{'temperature':.1},'same prompt'),dict(base,temperature=.1))
        actual=exp.request_payload(manifest,{'enable_thinking':False,'top_p':.8,'untrusted':'ignored'},'same prompt')
        self.assertEqual(actual,dict(base,top_p=.8,chat_template_kwargs={'enable_thinking':False}))
        self.assertNotIn('max_tokens',exp.request_payload(manifest,{'max_tokens':None},'same prompt'))

if __name__=='__main__':unittest.main()
