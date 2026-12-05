"""Status-local capture selector; latest-only capped Audit Log (offline APIs)."""
import json, pathlib, unittest
from urllib.parse import urlsplit, parse_qs
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[2]

class OperationsSelector(unittest.TestCase):
    def test_status_history_does_not_scope_audit(self):
        with sync_playwright() as p:
            for engine in (p.chromium,p.webkit):
                browser=engine.launch(headless=True)
                try:
                    for width in (1280,560):
                        page=browser.new_page(viewport={'width':width,'height':1000})
                        logs=[]
                        def route(r):
                            u=urlsplit(r.request.url); q=parse_qs(u.query); tag=q.get('tag',['cap-now'])[0]
                            if u.path=='/': return r.fulfill(body=(ROOT/'assets/app.html').read_text(),content_type='text/html')
                            d={'rows':[]}
                            if u.path=='/api/state': d={'tags':['baseline','cap-old','cap-now'],'latest':'cap-now','captures':{'baseline':'2026-11-22T09:00:00+00:00','cap-old':'2026-11-29T09:00:00+00:00','cap-now':'2026-11-30T09:00:00+00:00'},'queue':{'cap':25,'unreviewed':0},'data_state':'captured'}
                            elif u.path=='/api/capture/state': d={'inflight':False}
                            elif u.path=='/api/queue': d={'rows':[],'gate':{'enabled':True}}
                            elif u.path=='/api/status': d={'rows':[{'ch':'fixture status','st':'ok','det':'status for '+tag}]}
                            elif u.path=='/api/events':
                                logs.append(tag)
                                d={'rows':[{'when':'fixture','lvl':'info','src':'fixture','msg':tag+' event '+str(n)} for n in range(50)],'total':55}
                            elif u.path=='/api/report': d={'text':'Fixture narrative','prov':{}}
                            return r.fulfill(body=json.dumps(d),content_type='application/json')
                        page.route('**/*',route)
                        page.goto('http://operations.test/')
                        page.wait_for_timeout(200)
                        page.locator('[data-go="ops"]').click()
                        self.assertEqual(page.locator('#panel-status .excard #stateSel').count(),1)
                        self.assertTrue(page.locator('#stateSel').is_visible())
                        page.locator('#stateSel').select_option('cap-old')
                        page.wait_for_function("document.querySelector('#statusGrid').textContent.includes('status for cap-old')")
                        self.assertEqual(page.locator('#navCapture').text_content(),'Data as of 11/30/2026')
                        page.locator('[data-opspanel="events"]').click()
                        note = page.locator('#panel-events .audit-scope-note')
                        self.assertTrue(note.is_visible())
                        self.assertIn('most current capture',note.inner_text())
                        self.assertIn('top-right',note.inner_text())
                        self.assertIn('Data as of',note.inner_text())
                        self.assertFalse(page.locator('#stateSel').is_visible())
                        self.assertEqual(page.locator('#eventBody2 tr').count(),50)
                        self.assertIn('cap-now event',page.locator('#eventBody2').text_content() or '')
                        self.assertNotIn('cap-old event',page.locator('#eventBody2').text_content() or '')
                        if width == 1280:
                            self.assertIn('cap-now event',page.locator('#eventBody2').inner_text())
                        self.assertTrue(all(t=='cap-now' for t in logs),logs)
                        page.locator('[data-opspanel="status"]').click()
                        self.assertEqual(page.locator('#stateSel').input_value(),'cap-old')
                        self.assertIn('status for cap-old',page.locator('#statusGrid').inner_text())
                        page.locator('#stateSel').select_option('baseline')
                        page.wait_for_function("document.querySelector('#statusGrid').textContent.includes('status for baseline')")
                        self.assertEqual(page.locator('#navCapture').text_content(),'Data as of 11/30/2026')
                        page.locator('[data-go="explore"]').click()
                        self.assertEqual(page.locator('#captureSelectorHome #stateSel').count(),1)
                        self.assertTrue(page.locator('#stateSel').is_visible())
                        page.locator('[data-go="queue"]').click()
                        self.assertFalse(page.locator('#stateSel').is_visible())
                        self.assertEqual(page.locator('#stateSel').count(),1)
                        page.close()
                finally: browser.close()
if __name__=='__main__': unittest.main()
