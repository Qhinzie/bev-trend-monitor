"""Public UI copy omits internal rule IDs; raw fixtures and identifiers survive."""
import json,pathlib,re,unittest
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[2]
REF=re.compile(r'\b(?:D\d+[a-z]?|R\d+[a-z]?|C\d+|Amd\.?\s*\d+)\b',re.I)

class PublicCopy(unittest.TestCase):
    def test_visible_context_without_internal_references(self):
        with sync_playwright() as p:
            for engine in (p.chromium,p.webkit):
                browser=engine.launch(headless=True)
                try:
                    page=browser.new_page(viewport={'width':1280,'height':1000})
                    def route(r):
                        path=urlsplit(r.request.url).path
                        if path=='/': return r.fulfill(body=(ROOT/'assets/app.html').read_text(),content_type='text/html')
                        d={'rows':[]}
                        if path=='/api/state': d={'tags':['baseline','D80','cap-now'],'latest':'cap-now','captures':{},'data_state':'captured','queue':{'cap':25,'unreviewed':1}}
                        elif path=='/api/capture/state': d={'inflight':False}
                        elif path=='/api/report': d={'text':'Measured evidence (D85): Denver 6/12; 41 stories; 75 posts. (R2)','prov':{}}
                        elif path=='/api/status': d={'rows':[{'ch':'Bluesky','st':'deg','det':'1 failed pull remains unmeasured (D85); measured zero stays 0.'}]}
                        elif path=='/api/events': d={'rows':[{'when':'fixture','lvl':'info','src':'ingest','msg':'Review required (R2/D80); exit 4; queue must be empty.'}],'total':1}
                        elif path=='/api/queue': d={'rows':[{'tok':'fixture candidate','metro':'NYC','klass':'graduate','grad':True,'known':'yes','rat':'Human review required (D80).','prev':'0/74','venues':3,'bluesky':0,'media':None}], 'gate':{'enabled':True,'reason':'Real capture required (D59).'}}
                        elif path=='/api/watched': d={'rows':[{'entity':'R2','type':'product','state':'novel','status':'tracked','venues':0}]}
                        elif path=='/api/watch': d={'ok':False,'msg':'REFUSED (D81): already tracked; nothing changed.'}
                        return r.fulfill(body=json.dumps(d),content_type='application/json')
                    page.route('**/*',route)
                    page.goto('http://public-copy.test/')
                    page.wait_for_function("document.querySelector('#detailBody').textContent.includes('Measured evidence')")
                    text=page.locator('#detailBody').text_content() or ''
                    self.assertNotRegex(text,REF)
                    for value in ('Denver 6/12','41 stories','75 posts'): self.assertIn(value,text)
                    page.locator('[data-go="ops"]').click()
                    self.assertNotRegex(page.locator('#statusGrid').inner_text(),REF)
                    self.assertIn('unmeasured',page.locator('#statusGrid').inner_text())
                    page.locator('[data-opspanel="events"]').click()
                    log=page.locator('#eventBody2').inner_text()
                    self.assertNotRegex(log,REF); self.assertIn('exit 4',log)
                    page.locator('[data-go="queue"]').click()
                    page.wait_for_timeout(100)
                    self.assertNotRegex(page.locator('#panel-queue').inner_text(),REF)
                    self.assertNotRegex(page.locator('.qcat').get_attribute('title') or '',REF)
                    page.evaluate("async()=>{await doAddToken('fixture');}")
                    self.assertNotRegex(page.locator('#refusalBox').inner_text(),REF)
                    self.assertIn('already tracked',page.locator('#refusalBox').inner_text())
                    # Identity fields are not explanatory prose and MUST survive.
                    identities=page.evaluate("async()=>{const s=await apiJson('/api/state'),w=await apiJson('/api/watched');return [s.tags,w.rows[0].entity];}")
                    self.assertIn('D80',identities[0]); self.assertEqual(identities[1],'R2')
                    # No-reference copy is unchanged, including ratios and exit codes.
                    self.assertEqual(page.evaluate("publicCopy('Denver 6/12; 75 posts; HTTP 200; exit 4.')"),'Denver 6/12; 75 posts; HTTP 200; exit 4.')
                    page.evaluate("()=>{dst='baseline';renderFlags();}")
                    self.assertNotRegex(page.locator('#flagBody2').text_content() or '',REF)
                    page.close()
                finally: browser.close()
if __name__=='__main__':unittest.main()
