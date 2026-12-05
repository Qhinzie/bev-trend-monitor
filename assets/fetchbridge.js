/* fetchbridge.js — injected into assets/app.html BEFORE the mockup's
 * script. Provides loadAll() (fetch real data into the mockup's globals)
 * and REST-backed replacements for the simulated handlers. The mockup's
 * render functions are used verbatim; only the DATA SOURCE changes. */

/* ---- global state (mirrors the mockup's consts — assigned by loadAll) ---- */
let QUEUE = [];
let WATCH = [];
let EVENTS = [];
let STATUS = { baseline: [{ ch: 'Store', st: 'ok', det: 'loading…' }], week1: [{ ch: 'Store', st: 'ok', det: 'loading…' }] };
let FLAGS = [];
let REPORT_CACHE = {};   // A3: per (entity|dst) report cache — reading never regenerates
let EXPLIST = [];
let DETAILS = {};
let REPORT = {};
let lastRun = { date: '—', time: '' };
let dst = 'baseline';
let CAPS = { week1: { tag: '', at: '' }, baseline: { tag: 'baseline', at: '' }, fresh: { tag: '—', at: 'no capture' } };
let CONSOLE_STAGES = [
  ['fetching menus…', '~23:10'],
  ['Bluesky tokens', '~18:40'],
  ['Media Cloud tokens', '~11:40'],
  ['novel context', '~6:20'],
  ['flags', '~2:10'],
  ['reports', '~0:50'],
];
let FCHIP = { emerging: 'em', 'emerging:media': 'em', 'emerging:bsky': 'em', adopting: 'ad', diffusing: 'df', saturating: 'sa' };

async function apiJson(path) {
  const r = await fetch(path, { cache: 'no-store' });
  if (!r.ok) throw new Error(path + ' -> ' + r.status);
  return r.json();
}

async function loadAll(chosenTag) {
  try {
    const st = await apiJson('/api/state');
    // A5 (astra_pass): honor an EXPLICIT checkpoint selection — stateSelChanged
    // passes the chosen tag; boot/capture-refresh pass nothing and derive from
    // the store's latest capture. Previously dst was always overwritten from
    // st.latest AND every fetch omitted tag=, so selecting an earlier capture
    // reloaded the latest state under the wrong label.
    const tag = chosenTag || ((st.latest === 'baseline' || !st.latest) ? 'baseline' : st.latest);
    dst = tag;
    lastRun = { date: '2026-11-24', time: '' };
    const tq = tag ? '&tag=' + encodeURIComponent(tag) : '';
    const [flags, queue, watched, events, status] = await Promise.all([
      apiJson('/api/flags?' + tq.replace(/^&/,'')), 
      apiJson('/api/queue?' + tq.replace(/^&/,'')),
      apiJson('/api/watched'),
      apiJson('/api/events?' + tq.replace(/^&/,'')),
      apiJson('/api/status?' + tq.replace(/^&/,'')),
    ]);

    QUEUE = queue.rows.map(q => ({
      tok: q.tok, grad: q.grad, metro: q.metro,
      klass: q.klass, known: q.known, rat: q.rat, prev: q.prev,
      cat: q.cat || 'other',
    }));

    WATCH = watched.rows;

    EVENTS = events.rows;

    const scards = status.rows.map(c => ({ ch: c.ch || c.channel, st: c.st, det: c.det }));
    STATUS = { [dst]: scards, baseline: scards, week1: scards };  // mockup reads STATUS[dst] || STATUS.week1

    // A2 (astra_pass): per-flag C9 lineage from the real drill endpoint —
    // 'prev' was hardcoded null and f.menu referenced a key load_rows never
    // emits (menu incidence lives in metro_incidence). Trig/ev now use the
    // real keys; prev parses the drill's Previous block unless it is
    // honestly '— (no flag)'.
    FLAGS = await Promise.all(flags.rows.map(async f => {
      let prev = null;
      try {
        const dr = await apiJson('/api/drill?entity=' + encodeURIComponent(f.entity) +
                                 '&tag=' + encodeURIComponent(dst));
        const pm = /Previous\*\*[\s\S]*?\n\n([\s\S]*)$/.exec(dr.previous || '');
        const ptxt = pm ? pm[1].trim() : '';
        prev = (ptxt && ptxt !== '— (no flag)') ? ptxt : null;
      } catch (e) { /* drill best-effort; prev stays null */ }
      return {
        entity: f.entity, flag: f.flag, prev, life: f.lifecycle,
        dom: (f.flag.includes('media') || f.flag.includes('bsky'))
          ? 'attention-led (no menu corroboration required)' : 'menu-evidence',
        trig: `menu ${f.metro_incidence} · bsky ${f.bluesky} · media ${f.media}`,
        ev: [['—', f.metro_incidence, f.bluesky, f.media]],
      };
    }));

    EXPLIST = flags.rows.map(f => f.entity);
    // A3 (astra_pass): reports are LLM-generated and SLOW (~10s+ per entity on
    // a real capture) — eagerly awaiting N reports inside loadAll froze the
    // page. DETAILS is now populated lazily by ensureReport() on selection;
    // the page renders instantly with an honest 'generating…' placeholder,
    // and the cache prevents regeneration on re-reads.
    DETAILS = {};
    REPORT = {
      prov: { model: '—', temperature: '—', max_tokens: '—', prompt_hash: '—', status: 'ok' },
      gate: 'No report until a real capture exists — baseline data never produces a report (D59 gate).',
    };
  } catch (e) {
    console.error('loadAll failed', e);
  }
}

/* REST-backed capture: POST /api/capture, then poll state until done. */
function runCapture(force) {
  if (window.__capturing) return;
  window.__capturing = true;
  setCaptureBusy(true);
  fetch('/api/capture', { method: 'POST', headers: { 'Content-Type': 'application/json' },
                          body: JSON.stringify({ tag: '' }) })
    .then(r => r.json())
    .then(res => {
      if (!res.ok) {
        setCaptureBusy(false);
        window.__capturing = false;
        refusal(res.msg || 'capture refused');
        loadAll().then(renderAll);
        return;
      }
      const poll = window.setInterval(async () => {
        const s = await apiJson('/api/capture/state');
        if (!s.inflight) {
          window.clearInterval(poll);
          renderConsole('run', CONSOLE_STAGES.length - 1, { cls: 'ok', txt: 'COMPLETE — capture frozen' });
          setCaptureBusy(false);
          window.__capturing = false;
          await loadAll();
          renderAll();
          setTimeout(() => renderConsole('idle'), 2600);
        } else {
          renderConsole('run', 2, null);
        }
      }, 2000);
    })
    .catch(e => {
      setCaptureBusy(false);
      window.__capturing = false;
      refusal('capture request failed: ' + e.message);
    });
}

/* REST-backed three-action review. */
async function doReview(token, action) {
  const res = await fetch('/api/review', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action, choice: token, confirm: true, note: 'UI review' }) });
  const j = await res.json();
  if (!j.ok) { refusal(j.msg); return; }
  QUEUE = QUEUE.filter(q => q.tok !== token);
  await loadAll();
  renderAll();
}

/* REST-backed add token. */
async function doAddToken(name) {
  const res = await fetch('/api/watch', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ entity: name, confirm: true }) });
  const j = await res.json();
  if (!j.ok) { refusal(j.msg); return; }
  await loadAll();
  renderAll();
}

/* REST-backed retire. */
async function doRetire(entity) {
  const res = await fetch('/api/retire', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ entity, confirm: true }) });
  const j = await res.json();
  if (!j.ok) { refusal(j.msg); return; }
  await loadAll();
  renderAll();
}

/* checkpoint selector: refetch everything for the chosen state */
async function stateSelChanged(tag) {
  if (!tag) return;
  dst = tag;
  await loadAll(tag);
  renderAll();
  syncCaptureLabels();
}

/* A3 (astra_pass): lazy report loader. Reports are LLM-generated and slow;
 * DETAILS is filled on demand, never during loadAll. Cached per (entity,dst)
 * and guarded against duplicate in-flight fetches (renderAll fires often). */
let REPORT_PENDING = {};
async function ensureReport(entity) {
  if (!entity || dst === 'baseline' || dst === 'fresh') return;
  const ck = entity + '|' + dst;
  if (REPORT_CACHE[ck] || REPORT_PENDING[ck]) return;
  REPORT_PENDING[ck] = true;
  try {
    const rep = await apiJson('/api/report?entity=' + encodeURIComponent(entity) +
                              '&tag=' + encodeURIComponent(dst));
    const txt = (rep.text && !rep.text.startsWith('Report not generated')) ? rep.text : null;
    if (txt) {
      REPORT_CACHE[ck] = { prose: txt, ev: [['—','—','—','—']], cites: [], drill: null };
      DETAILS[entity] = REPORT_CACHE[ck];
      if ((document.getElementById('detailEntity') || {}).value === entity) {
        renderDetail(entity);
      }
    }
  } catch (e) { /* best-effort; honest empty state stays */ }
  finally { REPORT_PENDING[ck] = false; }
}
