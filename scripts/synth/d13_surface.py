"""Offline browser regression against assets/app.html, never the mockup.
Fixture APIs prevent captures, remote calls, and report generation.
"""
import json
import pathlib
import unittest
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parents[2]

class D13Surface(unittest.TestCase):
    def test_drill_units_scope_and_legacy_note(self):
        html = (ROOT / 'assets/app.html').read_text()
        with sync_playwright() as p:
            for engine in (p.chromium, p.webkit):
                browser = engine.launch(headless=True)
                try:
                    for width in (1280, 900, 560):
                        page = browser.new_page(viewport={'width':width,'height':1000})
                        def route(req):
                            path = req.request.url.split('d13.test')[-1].split('?')[0]
                            if path == '/':
                                return req.fulfill(body=html, content_type='text/html')
                            data = {'rows':[]}
                            if path == '/api/state':
                                data = {'tags':['baseline'], 'latest':'baseline','captures':{},'queue':{'cap':25,'unreviewed':0},'data_state':'baseline'}
                            elif path == '/api/capture/state': data = {'inflight':False}
                            elif path == '/api/queue': data = {'rows':[],'gate':{'enabled':False}}
                            elif path == '/api/events': data = {'rows':[],'total':0}
                            return req.fulfill(body=json.dumps(data),content_type='application/json')
                        page.route('**/*', route)
                        page.goto('http://d13.test/')
                        page.wait_for_timeout(250)
                        page.evaluate('''() => {
                            dst='fixture';
                            FLAGS=[{entity:'fixture drink',flag:'adopting',dom:'menu-evidence',life:'active',prev:null,
                              ev:['NYC','LA','Chicago','Denver','Seattle','Houston'].map(m=>[m,'2/12',75,41]),
                              trig:'menu 2/12 · Bluesky posts 75 · Media stories 41',prior:null}];
                            renderFlags(); wireEvToggles();
                            document.querySelector('[data-go="explore"]').click();
                            document.querySelector('[data-exppanel="flags"]').click();
                            document.querySelector('.evtog').click();
                        }''')
                        drill = page.locator('#flagBody2 .evsub')
                        self.assertEqual(drill.locator('.evrow').count(),6)
                        headers = drill.locator('.evhead').inner_text()
                        self.assertIn('BLUESKY POSTS', headers.upper())
                        self.assertIn('MEDIA STORIES', headers.upper())
                        note = drill.locator('.metric-note').inner_text()
                        for text in ('7-day','8 days','platform-wide','US','legacy','not directly comparable'):
                            self.assertIn(text,note)
                        self.assertTrue(drill.locator('.metric-note').is_visible())
                        # Each column must wrap within its own box, not overrun a neighbour.
                        self.assertTrue(drill.locator('.evhead span').evaluate_all('(els)=>els.every(e=>e.scrollWidth<=e.clientWidth+1)'))
                        self.assertEqual(page.locator('#evPager').count(),0)
                        page.close()
                finally: browser.close()

if __name__ == '__main__': unittest.main()
