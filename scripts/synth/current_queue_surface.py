"""Live queue/watch scope and immediate rendering; never touches shipped data."""
import json, pathlib, sys, tempfile, unittest
from unittest.mock import patch
from contextlib import ExitStack
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

class CurrentQueueSurface(unittest.TestCase):
    def test_current_scope_and_immediate_mutations(self):
        with sync_playwright() as p:
            for engine in (p.chromium,p.webkit):
                browser=engine.launch(headless=True)
                try:
                    page=browser.new_page(viewport={'width':1280,'height':1000})
                    active=['existing drink']; candidates=['current candidate']; queries=[]
                    def route(r):
                        from urllib.parse import urlsplit,parse_qs
                        u=urlsplit(r.request.url); qs=parse_qs(u.query)
                        if u.path=='/': return r.fulfill(body=(ROOT/'assets/app.html').read_text(),content_type='text/html')
                        d={'rows':[]}
                        if u.path=='/api/state': d={'latest':'cap-now','tags':['baseline','cap-old','cap-now'],'captures':{},'queue':{'cap':25,'unreviewed':len(candidates)},'data_state':'captured'}
                        elif u.path=='/api/capture/state': d={'inflight':False}
                        elif u.path=='/api/queue':
                            queries.append(qs.get('tag',['cap-now'])[0]); names=candidates if queries[-1]=='cap-now' else ['historical candidate']
                            d={'rows':[{'tok':n,'metro':'NYC','klass':'unclassified','known':'fixture','rat':'fixture','prev':'0','venues':1,'bluesky':2,'media':0} for n in names],'gate':{'enabled':True}}
                        elif u.path=='/api/watched': d={'rows':[{'entity':n,'type':'product','state':'novel','status':'tracked','venues':0} for n in active]}
                        elif u.path=='/api/events': d={'rows':[],'total':0}
                        elif u.path=='/api/report': d={'text':'Fixture report','prov':{}}
                        elif u.path in ('/api/watch','/api/retire','/api/review'):
                            payload=r.request.post_data_json
                            if u.path=='/api/watch' and payload['entity'] in active:
                                return r.fulfill(body=json.dumps({'ok':False,'msg':'already tracked — fixture refusal'}),content_type='application/json')
                            if u.path=='/api/watch': active.append(payload['entity'])
                            elif u.path=='/api/retire': active.remove(payload['entity'])
                            else: candidates.remove(payload['choice']); active.append(payload['choice'])
                            d={'ok':True,'msg':'fixture mutation'}
                        return r.fulfill(body=json.dumps(d),content_type='application/json')
                    page.route('**/*',route)
                    page.goto('http://current-only.test/')
                    page.wait_for_timeout(250)
                    page.evaluate("async()=>{await loadAll('cap-old');renderAll();}")
                    page.locator('[data-go="queue"]').click()
                    page.wait_for_timeout(150)
                    self.assertFalse(page.locator('#stateSel').is_visible())
                    note = page.locator('#queueScopeNote')
                    self.assertTrue(note.is_visible())
                    self.assertIn('most current capture', note.inner_text())
                    self.assertIn('current active roster', note.inner_text())
                    self.assertIn('top-right', note.inner_text())
                    self.assertIn('Data as of', note.inner_text())
                    self.assertTrue(note.evaluate("e=>{const n=e.getBoundingClientRect(),t=document.querySelector('#qTabs').getBoundingClientRect(),b=document.querySelector('#panel-queue .excard').getBoundingClientRect();return n.top>=t.bottom && n.bottom<=b.top;}"))
                    self.assertNotIn('historical candidate',page.locator('#queueBody').inner_text())
                    self.assertIn('current candidate',page.locator('#queueBody').inner_text())
                    self.assertNotIn('cap-old',queries,queries)
                    # Exercise the actual mutation functions; no reload/capture follows.
                    await_js="async()=>{await doAddToken('added drink');}"
                    page.evaluate(await_js)
                    page.locator('[data-spanel="watched"]').click()
                    self.assertTrue(page.locator('#panel-watched').is_visible())
                    self.assertIn('added drink',page.locator('#watchBody').inner_text())
                    page.locator('[data-ret="added drink"]').click()
                    page.locator('[data-ret="added drink"]').click()
                    page.wait_for_function("!document.querySelector('#watchBody').textContent.includes('added drink')")
                    self.assertIn('existing drink',page.locator('#watchBody').inner_text())
                    self.assertFalse(page.locator('#stateSel').is_visible())
                    page.evaluate("async()=>{await doReview('current candidate','promote','other');}")
                    self.assertIn('current candidate',page.locator('#watchBody').inner_text())
                    self.assertNotIn('current candidate',page.locator('#queueBody').inner_text())
                    before = page.locator('#watchBody').inner_text()
                    page.evaluate("async()=>{await doAddToken('existing drink');}")
                    self.assertTrue(page.locator('#refusalBox').is_visible())
                    self.assertIn('already tracked', page.locator('#refusalBox').inner_text())
                    self.assertEqual(page.locator('#watchBody').inner_text(),before)
                    page.locator('[data-go="explore"]').click()
                    self.assertTrue(page.locator('#stateSel').is_visible())
                    page.close()
                finally: browser.close()

class WatchedAPIScratch(unittest.TestCase):
    def setUp(self):
        import hashlib
        protected = [ROOT/'data'/'monitor.db', ROOT/'data'/'aliases.json', ROOT/'scripts'/'vocabulary.json']
        before = {p:hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
        def unchanged():
            for path, digest in before.items():
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest, str(path)+' changed during scratch test')
        self.addCleanup(unchanged)

    def test_api_add_promote_retire_and_refusals(self):
        from monitor import config as cfg, controls, media_gate
        from monitor.store import Store
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            root=pathlib.Path(tmp); db=root/'monitor.db'; alias=root/'aliases.json'
            alias.write_text('{}'); (root/'scripts').mkdir(); (root/'scripts'/'vocabulary.json').write_text(json.dumps({'vocabulary':{},'tombstones':[],'tracked':{}}))
            for name,value in [('STORE_PATH',db),('ALIAS_FILE',alias),('MEDIACLOUD_TOKEN',''),('BSKY_APP_PASSWORD','')]: stack.enter_context(patch.object(cfg,name,value))
            stack.enter_context(patch.object(controls,'ROOT',root))
            stack.enter_context(patch.object(controls,'VOCAB',root/'scripts'/'vocabulary.json'))
            stack.enter_context(patch.object(controls,'baseline_presence',return_value=(0,1)))
            stack.enter_context(patch.object(media_gate,'pull_token_series',return_value={}))
            # Network is forbidden in this integration test.
            stack.enter_context(patch('urllib.request.urlopen',side_effect=AssertionError('network forbidden')))
            import api_server as api
            from fastapi.testclient import TestClient
            client=TestClient(api.app)
            s=Store(db); s.upsert_entity('existing drink','product',aliases=['existing drink']); s.add_novel_token('cap-now','fixture candidate zz','NYC','fixture venue'); s.close()
            names=lambda:[r['entity'] for r in client.get('/api/watched').json()['rows']]
            self.assertIn('existing drink',names())
            res=client.post('/api/watch',json={'entity':'added drink zz','state':'established','freq':0.1,'confirm':True}).json()
            self.assertTrue(res['ok'],res); self.assertIn('added drink zz',names())
            res=client.post('/api/retire',json={'entity':'added drink zz','confirm':True}).json()
            self.assertTrue(res['ok'],res); self.assertNotIn('added drink zz',names())
            res=client.post('/api/review',json={'choice':'fixture candidate zz','action':'promote','confirm':True}).json()
            self.assertTrue(res['ok'],res); self.assertIn('fixture candidate zz',names())
            before=names()
            res=client.post('/api/watch',json={'entity':'existing drink','confirm':True}).json()
            self.assertFalse(res['ok'],res); self.assertEqual(names(),before)
            res=client.post('/api/retire',json={'entity':'missing drink','confirm':True}).json()
            self.assertFalse(res['ok'],res); self.assertEqual(names(),before)

if __name__=='__main__': unittest.main()
