"""Single capture-wide Trend Report; fixture APIs, actual app.html."""
import json, pathlib, unittest
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[2]
class SingleReport(unittest.TestCase):
    def test_report_selection_and_evidence_separation(self):
        with sync_playwright() as p:
            for engine in (p.chromium,p.webkit):
                browser=engine.launch(headless=True)
                try:
                    page=browser.new_page(viewport={'width':1280,'height':1000})
                    report_urls=[]
                    def route(r):
                        from urllib.parse import urlsplit,parse_qs
                        url=urlsplit(r.request.url); qs=parse_qs(url.query)
                        if url.path=='/': return r.fulfill(body=(ROOT/'assets/app.html').read_text(),content_type='text/html')
                        data={'rows':[]}
                        if url.path=='/api/state':
                            data={'latest':'cap-one','tags':['baseline','cap-one','cap-two'],'captures':{},'queue':{'cap':25,'unreviewed':0},'data_state':'captured'}
                        elif url.path=='/api/capture/state': data={'inflight':False}
                        elif url.path=='/api/queue': data={'rows':[],'gate':{'enabled':True}}
                        elif url.path=='/api/events': data={'rows':[],'total':0}
                        elif url.path=='/api/report':
                            report_urls.append(r.request.url)
                            tag=qs.get('tag',['MISSING'])[0]
                            data={'week':tag,'entity':'__batch__','text':'Stored batch for '+tag,'prov':{'model':'fixture','status':'ok','temperature':0.6,'max_tokens':8000}}
                        return r.fulfill(body=json.dumps(data),content_type='application/json')
                    page.route('**/*',route)
                    page.goto('http://single-report.test/')
                    page.wait_for_timeout(300)
                    self.assertEqual(page.locator('#expTabs button').all_text_contents(),['Trend Report','Flags'])
                    self.assertEqual(page.locator('#detailEntity').count(),0)
                    page.locator('[data-go="explore"]').click()
                    page.wait_for_function("document.querySelector('#detailBody').textContent.includes('Stored batch for cap-one')")
                    self.assertNotIn('Prose on top',page.locator('#panel-detail').inner_text())
                    self.assertEqual(page.locator('#panel-detail .evrow').count(),0)
                    self.assertIn('fixture',page.locator('#detailBody').inner_text())
                    self.assertIn('original capture outcome and frozen snapshot remain unchanged',page.locator('#detailBody').inner_text())
                    page.evaluate("async()=>{await loadAll('cap-two'); renderAll();}")
                    page.wait_for_function("document.querySelector('#detailBody').textContent.includes('Stored batch for cap-two')")
                    page.evaluate("async()=>{await loadAll('baseline'); renderAll();}")
                    self.assertIn('Baseline',page.locator('#detailBody').inner_text())
                    self.assertNotIn('Stored batch',page.locator('#detailBody').inner_text())
                    self.assertTrue(report_urls)
                    self.assertTrue(all('batch=true' in u and 'tag=' in u and 'entity=' not in u for u in report_urls),report_urls)
                    page.evaluate("""()=>{dst='cap-two'; FLAGS=[{entity:'flagged drink',flag:'adopting',life:'active',dom:'menu-evidence',prev:null,ev:[['Denver','2/12',75,41]],trig:'fixture'}];renderFlags();wireEvToggles();}""")
                    page.locator('[data-exppanel="flags"]').click()
                    page.locator('.evtog').click()
                    self.assertTrue(page.locator('#flagBody2 .evrow').is_visible())
                    page.close()
                finally: browser.close()
if __name__=='__main__': unittest.main()
