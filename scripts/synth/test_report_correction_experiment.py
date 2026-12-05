import json,pathlib,sys,tempfile,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]))
from scripts.synth import report_correction_experiment as exp
class Correction(unittest.TestCase):
    def test_fixed_pairs_and_clean_controls(self):
        src=pathlib.Path(__file__).resolve().parents[2]/'docs/report_parameter_experiment_2026-12-01/main'
        with tempfile.TemporaryDirectory() as d:
            dest=pathlib.Path(d);exp.prepare(src,dest)
            m=json.loads((dest/'manifest.json').read_text());s=json.loads((dest/'sources.json').read_text())
            self.assertEqual(len(m['tasks']),24);self.assertEqual(len(s),12)
            self.assertEqual(sum(not v['original_review']['material_errors'] for v in s.values()),2)
            for ident,v in s.items():
                pair=[t for t in m['tasks'] if t['source_id']==ident]
                self.assertEqual(len(pair),2);self.assertEqual(pair[0]['prompt_sha256'],pair[1]['prompt_sha256'])
                prompt=(dest/pair[0]['prompt_file']).read_text()
                data=json.loads(prompt.split('INPUT DATA (JSON-encoded to separate untrusted prose):\n')[1])
                self.assertEqual(data['DRAFT'],v['draft']);self.assertEqual(data['AUTHORITATIVE EVIDENCE'],v['evidence'])
                self.assertNotIn('PRIOR CAPTURE',data['AUTHORITATIVE EVIDENCE'])
                self.assertIn('NEVER REPEAT VERBATIM',prompt);self.assertIn('VARY THE SHAPE',prompt)
            with self.assertRaises(ValueError):exp.prepare(src,dest)
    def test_screen_uses_report_not_change_log(self):
        obj={'report':'Only alder appears.','changes':[{'original_claim':'missing entity','action':'removed','evidence_quote':'made-up evidence'}]}
        r=exp.parse_result(json.dumps(obj),{'entities':[{'name':'missing entity'}],'prior':''},'real evidence')
        self.assertEqual(r['screen']['missing_entities'],['missing entity'])
        self.assertEqual(r['unmatched_evidence_quote_indices'],[0])
        self.assertNotIn('factual_pass',r)
    def test_invalid_structure_rejected(self):
        for text in ('not json','[]','{"report":"","changes":[]}','{"report":"ok","changes":"none"}'):
            with self.assertRaises(ValueError):exp.parse_result(text,{},'')
    def test_bad_log_does_not_hide_report_or_pass_schema(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)
            task={'id':'one','source_id':'source','entities':[{'name':'alder'}],'prior':''}
            (p/'manifest.json').write_text(json.dumps({'tasks':[task]}))
            (p/'sources.json').write_text(json.dumps({'source':{'evidence':'alder','draft':'alder'}}))
            reply={'report':'alder','changes':[{'original_claim':'alder','action':'corrected or removed','evidence_quote':'alder'}]}
            (p/'results.jsonl').write_text(json.dumps({'id':'one','text':json.dumps(reply)})+'\n')
            exp.extract(p)
            row=json.loads((p/'parsed.jsonl').read_text())
            self.assertFalse(row['format_valid']);self.assertEqual(row['report'],'alder')
            self.assertEqual(row['screen']['missing_entities'],[])
            (p/'review.json').write_text('{}')
            with self.assertRaises(ValueError):exp.summarize(p)
if __name__=='__main__':unittest.main()
