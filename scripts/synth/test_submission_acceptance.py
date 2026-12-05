"""Offline submission checks: scratch stores and stubbed providers only."""
import contextlib, io, json, multiprocessing as mp, os, pathlib, socket, sqlite3, sys, time, unittest
from unittest.mock import patch
from scripts.synth import neg_capture_integrity as base
from monitor import config as cfg, capture_jobs as jobs, controls, report, capture_lock
from monitor.store import utcnow
import capture_run


_socket_connect = socket.socket.connect


def offline_connect(sock, address):
    # Windows asyncio creates a loopback socketpair for its own wakeup pipe.
    # Permit literal loopback only; provider/network traffic stays prohibited.
    if isinstance(address, tuple) and address[0] in ('127.0.0.1', '::1'):
        return _socket_connect(sock, address)
    raise AssertionError('Network prohibited in offline test')


def configure(root):
    root=pathlib.Path(root)
    cfg.DATA_DIR=root/'data'; cfg.STORE_PATH=cfg.DATA_DIR/'monitor.db'
    cfg.ALIAS_FILE=cfg.DATA_DIR/'aliases.json'; cfg.SNAPSHOT_DIR=root/'snapshots'
    controls.VOCAB=root/'scripts/vocabulary.json'; capture_lock.LOCK=None


def racing_request(root,tag,barrier,release,results):
    configure(root)
    with patch.object(socket.socket,'connect',offline_connect):
        import api_server
        from fastapi.testclient import TestClient
        original=jobs.reserve
        launches=[]
        def reserve(*a,**kw):
            barrier.wait(20)
            return original(*a,**kw)
        class Stub:
            pid=os.getpid()
            def __init__(self,*a,**kw): launches.append(1)
            def wait(self): release.wait(30); return 0
        try:
            with patch.object(jobs,'reserve',reserve),patch.object(api_server.A.subprocess,'Popen',Stub):
                with TestClient(api_server.app) as client:
                    r=client.post('/api/capture',json={'tag':tag})
                results.put({'http':r.status_code,'body':r.json(),'launches':len(launches)})
                release.wait(30)
        except Exception as e: results.put({'error':str(e)})


def interrupt_worker(root,entered):
    configure(root)
    def fetch(url):
        entered.set(); time.sleep(30); return 'Beer $8'
    with patch.object(socket.socket,'connect',offline_connect),patch('monitor.ingest.fetch_text',side_effect=fetch),patch.object(sys,'argv',['capture_run.py','capture','--no-novel-context','--reports']):
        capture_run.main()


class SubmissionAcceptance(unittest.TestCase):
    def setUp(self):
        base.CaptureIntegrity.setUp(self)
        self.stack.enter_context(patch.object(socket.socket, 'connect', offline_connect))
        self.stack.enter_context(patch.object(capture_lock, 'LOCK', None))
    run_capture=base.CaptureIntegrity.run_capture
    rows=base.CaptureIntegrity.rows

    def query(self,sql,args=()):
        with contextlib.closing(sqlite3.connect(cfg.STORE_PATH)) as db:
            return db.execute(sql,args).fetchall()

    def race(self,same):
        before=self.rows('evidence','baseline')
        ctx=mp.get_context('spawn'); barrier=ctx.Barrier(2); release=ctx.Event(); results=ctx.Queue()
        ps=[ctx.Process(target=racing_request,args=(str(self.root),tag,barrier,release,results)) for tag in ['race-a','race-a' if same else 'race-b']]
        try:
            for p in ps:p.start()
            out=[results.get(timeout=30) for p in ps]
            self.assertTrue(all('error' not in r for r in out),out)
            self.assertTrue(all(r['http']==200 for r in out),out)
            self.assertEqual(sum(bool(r['body'].get('ok')) for r in out),1,out)
            self.assertEqual(sum(r['launches'] for r in out),1,out)
            loser=next(r['body'] for r in out if not r['body'].get('ok'))
            self.assertTrue(any(w in loser['msg'].lower() for w in ['operation','running','flight']),loser)
            self.assertEqual(self.query('SELECT COUNT(*) FROM capture_runs')[0][0],1)
            self.assertFalse(controls.add_token('elderflower',media_backfill=False,bluesky_baseline=False)[0])
            self.assertEqual(self.query("SELECT COUNT(*) FROM entities WHERE entity='elderflower'")[0][0],0)
            self.assertEqual(before,self.rows('evidence','baseline'))
            self.assertEqual(self.query("SELECT COUNT(*) FROM evidence WHERE week!='baseline'")[0][0],0)
            print('RACE',same,json.dumps(out),flush=True)
        finally:
            release.set()
            for p in ps:
                p.join(5)
                if p.is_alive():p.terminate();p.join(5)
            results.close()

    def test_simultaneous_different_tags(self):self.race(False)
    def test_simultaneous_same_tag(self):self.race(True)

    def test_real_interrupted_refresh(self):
        self.assertEqual(self.run_capture(),0)
        before={t:self.rows(t) for t in ['evidence','flags','reports','menu_bodies']}
        frozen=(cfg.SNAPSHOT_DIR/'store_capture.db').read_bytes()
        ctx=mp.get_context('spawn'); entered=ctx.Event()
        p=ctx.Process(target=interrupt_worker,args=(str(self.root),entered))
        try:
            p.start(); self.assertTrue(entered.wait(20))
            active=jobs.state(); self.assertEqual(active['status'],'running')
            self.assertTrue(list(cfg.DATA_DIR.glob('capture-*')))
            p.terminate();p.join(10);self.assertFalse(p.is_alive())
            self.assertEqual(jobs.state()['status'],'failed');jobs.state()
            self.assertFalse(list(cfg.DATA_DIR.glob('capture-*')))
            self.assertEqual(before,{t:self.rows(t) for t in before})
            self.assertEqual(frozen,(cfg.SNAPSHOT_DIR/'store_capture.db').read_bytes())
            self.assertEqual(self.query("SELECT COUNT(*) FROM events WHERE detail LIKE ?",('run_id='+active['run_id']+';%detected during recovery',))[0][0],1)
            self.assertEqual(self.run_capture(),0)
        finally:
            if p.is_alive():p.terminate();p.join(5)

    def test_snapshot_failure_after_refresh(self):
        self.assertEqual(self.run_capture(),0)
        frozen=(cfg.SNAPSHOT_DIR/'store_capture.db').read_bytes()
        self.assertEqual(self.run_capture(body='Beer $8',snapshot_error=True),22)
        state=jobs.state();self.assertTrue(state['published']);self.assertFalse(state['snapshot_saved'])
        self.assertEqual(state['status'],'incomplete')
        self.assertEqual(self.rows('evidence')[0]['menu_incidence'],0)
        self.assertEqual(self.query("SELECT COUNT(*) FROM snapshots WHERE tag='capture'")[0][0],0)
        self.assertEqual(frozen,(cfg.SNAPSHOT_DIR/'store_capture.db').read_bytes())

    def test_report_failures_and_retry(self):
        original_week=report.week_report;original_llm=report.llm_call
        for failure in ['timeout','empty']:
            tag='report-'+failure
            def failing(*a,**kw):
                with contextlib.ExitStack() as stack:
                    if failure=='timeout':stack.enter_context(patch.object(report,'llm_call',side_effect=TimeoutError('fixture timeout')))
                    else:
                        stack.enter_context(patch.object(report,'llm_call',original_llm))
                        stack.enter_context(patch.object(cfg,'LLM_APP_KEY','fixture-only'))
                        stack.enter_context(patch('urllib.request.urlopen',return_value=io.BytesIO(json.dumps({'choices':[{'message':{'content':''}}]}).encode())))
                    return original_week(*a,**kw)
            with patch.object(report,'week_report',failing):self.assertEqual(self.run_capture(tag=tag),22)
            self.assertIn('reports',jobs.state()['message'])
            self.assertEqual(self.rows('reports',tag)[0]['status'],'error')
            before=self.rows('evidence',tag);attempts=self.query('SELECT COUNT(*) FROM capture_runs')
            import api_server
            from fastapi.testclient import TestClient
            frozen_path=cfg.SNAPSHOT_DIR/f'store_{tag}.db'
            frozen_bytes=frozen_path.read_bytes()
            with patch.object(report,'llm_call',side_effect=TimeoutError('fixture retry timeout')),TestClient(api_server.app) as client:
                failed=client.get('/api/report',params={'tag':tag,'batch':'true'})
                self.assertEqual(failed.json()['prov']['status'],'error')
            self.assertEqual(self.query("SELECT level,message FROM events WHERE tag=? AND source='report_retry'",(tag,)),[('error','Report retry failed')])
            with patch.object(report,'llm_call',return_value='Fixture retry.') as model,TestClient(api_server.app) as client:
                r=client.get('/api/report',params={'tag':tag,'batch':'true'})
                self.assertEqual(r.status_code,200);self.assertIn('Fixture retry.',r.text)
                client.get('/api/report',params={'tag':tag,'batch':'true'})
                self.assertEqual(model.call_count,1)
                self.assertEqual(model.call_args.kwargs['temperature'],cfg.LLM_TEMPERATURE)
                self.assertEqual(r.json()['prov']['temperature'],cfg.LLM_TEMPERATURE)
            self.assertEqual(self.query("SELECT level,message FROM events WHERE tag=? AND source='report_retry' ORDER BY id",(tag,)),[('error','Report retry failed'),('info','Report retry succeeded')])
            self.assertEqual(frozen_bytes,frozen_path.read_bytes())
            self.assertEqual(self.rows('reports',tag)[0]['status'],'ok')
            self.assertEqual(before,self.rows('evidence',tag));self.assertEqual(attempts,self.query('SELECT COUNT(*) FROM capture_runs'))
            self.assertEqual(jobs.state()['status'],'incomplete')
            with contextlib.closing(sqlite3.connect(cfg.SNAPSHOT_DIR/f'store_{tag}.db')) as db:
                self.assertEqual(db.execute("SELECT status FROM reports WHERE week=? AND entity='__batch__'",(tag,)).fetchone()[0],'error')

    def test_legacy_entity_retry_and_active_capture_deferral(self):
        self.assertEqual(self.run_capture(),0)
        from monitor.store import Store
        import app
        store=Store(cfg.STORE_PATH)
        try:
            store.save_report('capture','yuzu','Previous error',status='error')
        finally:
            store.close()
        active=jobs.reserve('next-capture')
        with patch.object(report,'llm_call') as model:
            self.assertIn('waits',app.trend_text('yuzu','capture'))
            self.assertIn('waits',app.batch_text('missing-report'))
            model.assert_not_called()
        self.assertEqual(self.query("SELECT COUNT(*) FROM events WHERE source='report_retry'")[0][0],0)
        jobs.update(active,status='failed',finished_at=utcnow())
        with patch.object(report,'llm_call',return_value='Entity retry.') as model:
            self.assertEqual(app.trend_text('yuzu','capture'),'Entity retry.')
            self.assertEqual(app.trend_text('yuzu','capture'),'Entity retry.')
            self.assertEqual(model.call_count,1)
            self.assertEqual(model.call_args.kwargs['temperature'],cfg.LLM_TEMPERATURE)
        self.assertEqual(self.query("SELECT message FROM events WHERE source='report_retry'"),[('Report retry succeeded',)])

    def test_no_flags_views_do_not_log_retries(self):
        self.assertEqual(self.run_capture(),0)
        from monitor.store import Store
        import app
        store=Store(cfg.STORE_PATH)
        try:
            store.db.execute("DELETE FROM flags WHERE week='capture'")
            store.db.commit()
            message="No flags for week 'capture' — nothing to report."
            store.save_report('capture',report.BATCH_ENTITY,message,status='ok')
        finally:
            store.close()
        with patch.object(report,'llm_call') as model:
            self.assertEqual(app.batch_text('capture'),message)
            self.assertEqual(app.batch_text('capture'),message)
            model.assert_not_called()
        self.assertEqual(self.query("SELECT COUNT(*) FROM events WHERE source='report_retry'")[0][0],0)

    def test_queue_counts_terms_not_venue_observations(self):
        from monitor.store import Store
        from monitor.status import capture_status
        import app
        store=Store(cfg.STORE_PATH)
        try:
            for i in range(13):
                for venue in ['one','two']:
                    store.add_novel_token_unchecked('fixture',f'candidate {i}','Denver',venue=venue)
            store.add_novel_token_unchecked('fixture','CANDIDATE 0','Denver',venue='three')
            self.assertEqual(app.queue_status(),(13,cfg.REVIEW_QUEUE_CAP))
            card=next(c for c in capture_status(store,'fixture') if c['ch']=='Store')
            self.assertIn(f'queue 13/{cfg.REVIEW_QUEUE_CAP}',card['det'])
            with patch.object(app,'add_token',return_value=(True,'fixture success')) as action:
                self.assertTrue(app.do_add('new fixture','','product','','established',0,False,False,True)[0])
                action.assert_called_once()
            for i in range(13,cfg.REVIEW_QUEUE_CAP):
                store.add_novel_token_unchecked('fixture',f'candidate {i}','Denver',venue='one')
            with patch.object(app,'add_token') as action:
                self.assertFalse(app.do_add('new fixture','','product','','established',0,False,False,True)[0])
                action.assert_not_called()
            store.db.execute('UPDATE novel_tokens SET reviewed=1')
            store.db.commit()
            self.assertEqual(app.queue_status(),(0,cfg.REVIEW_QUEUE_CAP))
        finally:
            store.close()

    def test_legacy_coverage_is_not_presented_as_current_panel(self):
        from monitor.store import Store
        from monitor.status import capture_status
        store=Store(cfg.STORE_PATH)
        try:
            cards={c['ch']:c['det'] for c in capture_status(store,'baseline')}
            self.assertIn('legacy evidence denominator',cards['Menu fetch'])
            self.assertIn('fetch coverage not recorded',cards['Menu fetch'])
            self.assertIn('not current-panel coverage',cards['Panel coverage'])
        finally:
            store.close()
        self.assertEqual(self.run_capture(),0)
        store=Store(cfg.STORE_PATH)
        try:
            cards={c['ch']:c['det'] for c in capture_status(store,'capture')}
            self.assertIn('4/4 readable menus',cards['Menu fetch'])
            self.assertNotIn('legacy',cards['Panel coverage'])
        finally:
            store.close()

    def test_history_and_event_volume(self):
        import api_server
        from fastapi.testclient import TestClient
        tags=['history-1','history-2','history-3','history-4']
        for tag in tags:self.assertEqual(self.run_capture(tag=tag),0)
        tables=['evidence','flags','reports','menu_bodies']
        before={tag:{t:self.rows(t,tag) for t in tables} for tag in tags[:3]}
        self.assertEqual(self.run_capture(tag=tags[-1],body='Beer $8'),0)
        self.assertEqual(before,{tag:{t:self.rows(t,tag) for t in tables} for tag in before})
        self.assertEqual(self.query('SELECT tag FROM snapshots ORDER BY tag'),[(tag,) for tag in tags])
        self.assertEqual(self.query("SELECT COUNT(*) FROM reports WHERE week=? AND entity='__batch__'",(tags[-1],))[0][0],1)
        self.assertEqual(self.rows('flags',tags[-1]),[])
        self.assertEqual(len(self.rows('evidence',tags[-1])),1)
        self.assertEqual(self.rows('evidence',tags[-1])[0]['menu_incidence'],0)
        run=jobs.reserve('latest-failed');jobs.update(run,status='failed',exit_code=20,finished_at=utcnow())
        with contextlib.closing(sqlite3.connect(cfg.STORE_PATH)) as db,db:
            db.executemany('INSERT INTO events(tag,source,level,message,detail,created_at) VALUES (?,?,?,?,?,?)',[(('latest-failed' if i%3==0 else tags[i%4]),'fixture','info',f'event-{i:05d}','',utcnow()) for i in range(10000)])
        expected=[r[0] for r in self.query("SELECT message FROM events WHERE tag='latest-failed' ORDER BY id DESC LIMIT 50")]
        with TestClient(api_server.app) as client:
            state=client.get('/api/state').json()
            self.assertEqual(set(state['tags']),set(tags+['baseline']))
            self.assertEqual(state['latest'],tags[-1])
            latest=state['audit_tag'];self.assertEqual(latest,'latest-failed')
            start=time.perf_counter();r=client.get('/api/events',params={'tag':latest,'limit':50});elapsed=time.perf_counter()-start
            self.assertEqual(r.status_code,200);self.assertEqual([row['msg'] for row in r.json()['rows']],expected)
            self.assertEqual(r.json()['total'],3334);self.assertLess(len(r.content),100000);self.assertLess(elapsed,1)
            for tag in tags:
                response=client.get('/api/report',params={'tag':tag,'batch':'true'})
                self.assertEqual(response.status_code,200)
                self.assertEqual(response.json()['week'],tag)
                self.assertEqual(response.json()['prov']['status'],'ok')
                self.assertEqual(client.get('/api/flags',params={'tag':tag}).json()['week'],tag)
        print('EVENT_VOLUME',json.dumps({'seeded':10000,'returned':50,'seconds':elapsed,'bytes':len(r.content)}),flush=True)
