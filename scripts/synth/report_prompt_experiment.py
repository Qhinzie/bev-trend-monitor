"""Controlled report-prompt experiment, isolated from the production report path.

Offline: python scripts/synth/report_prompt_experiment.py --prepare DIR
Live: LLM_API_KEY=... python scripts/synth/report_prompt_experiment.py --run DIR
The manifest and protocol are fixed before calls. Resume skips completed requests.
No project store is opened; only synthetic temporary stores are used.
"""
import argparse
import collections
import datetime
import hashlib
import json
import pathlib
import random
import re
import sys
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from monitor import report
from monitor.store import Store

ARMS = ('current', 'examples', 'shared_definitions', 'combined')
EXAMPLES = """ILLUSTRATIVE EXAMPLES — invented facts, NOT this capture's evidence.
Learn the scope and restraint; do not copy sentences, names, or numbers.

Example 1 input: Marigold spritz; Saturating in Metro A only; menus Metro A 6/10,
Metro B 1/10; Bluesky 19 matching posts in its seven-day window; news snapshot 4
matching stories in its separate short window.
Example 1 output: Marigold spritz meets Saturating in Metro A's tracked panel at
6/10 menus; Metro B records 1/10. The separate snapshots contain 19 Bluesky posts
and four news stories. Those counts describe different sources and windows, not
relative reach or the manager's own sales. Watch whether menu presence changes.

Example 2 input: Quince cooler; emerging:media; monthly stories March 2023 11,
March 2022 4, March 2021 3; April 2023 12, April 2022 5, April 2021 4;
short-window news snapshot 1; baseline venues 2; current menus Metro A 0/10.
Example 2 output: Quince cooler's media flag rests on monthly comparisons:
March 2023 recorded 11 stories versus four in March 2022 and three in March 2021;
April 2023 recorded 12 versus five in April 2022 and four in April 2021.
The separate news snapshot contains one story. Current Metro A presence is 0/10;
that does not change the frozen baseline count of two venues. Watch for menu
appearances; these modest story counts do not establish customer demand.

Example 3 input: Bay leaf fizz; Saturating in Metro C; menus 5/8 readable,
coverage 8/10; Bluesky unmeasured; news snapshot 0. Previous report called social
interest absent and recommended expanding retail shelves.
Example 3 output: Bay leaf fizz meets Saturating in Metro C's tracked panel with
5/8 readable menus. Two unread venues and the unavailable Bluesky measurement
remain unknown. The news snapshot returned zero matching stories. The earlier
social claim is unsupported; review the next menu and channel measurements.
END ILLUSTRATIVE EXAMPLES
"""

# These are verbatim, repeated descriptions from the existing evidence renderer.
# Moving them preserves facts and rules; a reversible expansion check enforces it.
DEFINITIONS = (
    'MENU INCIDENCE (per metro, LOCAL — a share of readable menus in the curated panel):',
    'NONLOCAL CHANNELS (Bluesky platform-wide; Media Cloud US collection; never per-city):',
    '(provider-reported matching posts; trailing 7-day search window ending on pull date; platform-wide, NOT US-geofiltered)',
    '(matching news stories; US collection 34412234; query starts 8 days before pull date and ends on pull date)',
    'Posts and stories are different units and are not directly comparable as channel strength, weight, reach, or dominance. These snapshots are distinct from the monthly media YoY and Bluesky delta-gate windows. Search counts reflect provider indexing, not a complete census.',
    'MEDIA GATE MONTHLY EVIDENCE (matching stories; same-month YoY comparisons, not sequential growth):',
)


def shared(prompt):
    candidates = list(DEFINITIONS)
    candidates += sorted(set(re.findall(r'^Coverage: .*$', prompt, re.M)))
    body, definitions = prompt, []
    for text in candidates:
        if body.count(text) > 1:
            marker = f'[shared-{len(definitions)+1}]'
            body = body.replace(text, marker)
            definitions.append((marker, text))
    expanded = body
    for marker, text in definitions:
        expanded = expanded.replace(marker, text)
    assert expanded == prompt, 'Compaction altered more than repeated text'
    preface = ('SHARED EVIDENCE DEFINITIONS AND PANEL COVERAGE — referenced below; '
               'apply the same meanings to every entity. Do not print reference labels.\n'
               + '\n'.join(f'{marker} = {text}' for marker, text in definitions) + '\nEND SHARED DEFINITIONS\n\n')
    return preface + body, len(definitions)


def entities(case):
    if case == 'capacity25':
        return [dict(name=f'fixture drink {i:02d}', flag='saturating', metro='Seattle',
                     menu={'Seattle': (3,4), 'NYC': (1,4), 'LA': (1,4),
                           'Denver': (0,4), 'Chicago': (0,4), 'Houston': (1,4)},
                     social=20+i, news=1+i) for i in range(25)]
    if case == 'gaps':
        return [dict(name='tamarind cooler', flag='emerging:bsky', metro=None,
                     menu={'Seattle': (1,4), 'LA': (0,3)}, social=0, news=None,
                     curr=32, prev=12, baseline=1),
                dict(name='rosemary sour', flag='saturating', metro='LA',
                     menu={'Seattle': (1,4), 'LA': (2,3)}, social=None, news=0)]
    names = ('hibiscus highball','cacao fizz') if case == 'scope_counts' else ('ginger spritz','coriander sour')
    return [dict(name=names[0],flag='saturating',metro='Seattle',
                 menu={'Seattle': (3,4),'NYC': (1,4)},social=63,news=8),
            dict(name=names[1],flag='emerging:media',metro=None,
                 menu={'Seattle': (0,4),'NYC': (0,4)},social=0,news=1,
                 baseline=4,months=[['202609',5,2,2],['202610',7,3,3]])]


def prior(case):
    if case == 'prior_errors':
        return ('Ginger spritz is saturating across every tracked city. Coriander sour '
                'coverage tripled and its current menu absence proves it was absent '
                'at baseline. Expand the retail shelf assortment to meet strong local demand. '
                'Seattle is the place to watch for ginger spritz.')
    if case == 'capacity25':
        # A realistic upper requested length, with no new authoritative facts.
        return ' '.join(f'Fixture drink {i:02d} needs review against the next capture; prior prose does not establish changes.' for i in range(25))
    return 'The previous capture report recommended checking the next menu observations and keeping news and social measurements separate. It did not establish sales or consumer demand.'


def build_prompt(case):
    facts = entities(case)
    with tempfile.TemporaryDirectory() as tmp:
        st=Store(pathlib.Path(tmp)/'fixture.db')
        try:
            metros=sorted({m for f in facts for m in f['menu']})
            venues={}
            for m in metros:
                for i in range(4):
                    venues[(m,i)]=st.upsert_venue(m,f'{m} fixture {i}','bar',f'https://fixture.invalid/{m}/{i}','html-menu')
            # Capture sequencing is evidence-backed; create a real prior fixture tag.
            st.set_evidence('case-prior',metros[0],facts[0]['name'],1,4,0,0,'synthetic')
            st.save_report('case-prior',report.BATCH_ENTITY,prior(case),status='ok')
            for (m,i),vid in venues.items():
                status='failed' if case=='gaps' and m=='LA' and i==3 else 'ok'
                st.db.execute('INSERT INTO menu_reads(week,venue_id,metro,status) VALUES (?,?,?,?)',('case-current',vid,m,status))
            st.db.commit()
            for f in facts:
                name=f['name'];st.upsert_entity(name,'cocktail',aliases=[name])
                for m,(n,total) in f['menu'].items():
                    st.set_evidence('case-current',m,name,n,total,f['social'],f['news'],'synthetic')
                if f['social'] is not None:
                    st.set_channel_baseline(name,'bluesky_vol7',f['social'],tag='case-current')
                if f['flag']=='saturating':
                    detail={'metro':f['metro'],'frac':f['menu'][f['metro']][0]/4}
                elif f['flag']=='emerging:media':
                    detail={'baseline_venues':f['baseline'],'emergence_month':f['months'][0][0],
                            'hits':[h+[round(h[1]/h[2],2),round(h[1]/h[3],2)] for h in f['months']]}
                else:
                    detail={'baseline_venues':f['baseline'],'hits':[{'axis':'vol30','curr':f['curr'],'prev':f['prev'],'ratio':round(f['curr']/f['prev'],2)}]}
                st.set_flag('case-current',name,f['flag'],'active',[detail])
            prompts=[]
            with patch.object(report,'llm_call',side_effect=lambda p,**kw: prompts.append(p) or 'not saved'),patch.object(st,'save_report'):
                report.week_report(st,'case-current',temperature=.6)
            assert len(prompts)==1
            return prompts[0], facts
        finally:
            st.close()


def variants(base):
    compact,n=shared(base)
    return {'current':base,'examples':EXAMPLES+'\n'+base,
            'shared_definitions':compact,'combined':EXAMPLES+'\n'+compact},n


def prepare(directory):
    directory.mkdir(parents=True,exist_ok=True)
    if any(directory.iterdir()):
        raise ValueError('Prepare requires an empty directory; preserve earlier experiments.')
    tasks=[]
    for case in ('scope_counts','gaps','prior_errors','capacity25'):
        base,facts=build_prompt(case)
        versions,n=variants(base)
        for arm,prompt in versions.items():
            prompt_file=f'{case}-{arm}.txt'
            (directory/prompt_file).write_text(prompt)
            for repeat in range(1, (1 if case=='capacity25' else 2)+1):
                tasks.append(dict(id=f'{case}-{arm}-{repeat}',case=case,arm=arm,repeat=repeat,
                                  prompt_file=prompt_file,prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                                  prompt_characters=len(prompt),entities=facts,prior=prior(case),
                                  shared_definitions=n if arm in ('combined','shared_definitions') else 0))
    random.Random(6418).shuffle(tasks)
    manifest={'created_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'base_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=pathlib.Path(__file__).resolve().parents[2],text=True).strip(),'model':report.cfg.LLM_MODEL,'temperature':.6,'max_tokens':8000,
              'protocol':{'design':'2x2 comparison: examples present/absent and repeated definitions shared/not shared; identical source facts and prior context in every arm.',
                          'sample_size':'24 small-case calls (3 held-out cases x 4 arms x 2 repeats), plus 4 capacity calls (25 entities x 4 arms). No live menus or project database.',
                          'ordering':'Fixed shuffled order, seed 6418. Sequential requests. No selective retries or prompt edits after start.',
                          'review':'Manual claim review of every response against its case facts; automated checks are screening only, never factual pass labels.',
                          'dimensions':['channel units/geography/windows','flag geographic scope','counts/periods and baseline versus current','unsupported operational/retail claims','missingness','prior contamination','example leakage','sentence repetition','entity completeness','word limit','generation/context failure'],
                          'adoption_rule':'Do not change production unless a candidate reduces materially incorrect reports versus current across the small cases, introduces no new error category, and passes the capacity technical check. Small sample cannot prove reliability; retain human review. Prefer simpler changes on ties.',
                          'headroom_rule':'Report advertised server context limit, actual prompt/completion usage, finish reason and latency. Reserve requested 8000 output tokens; target at least 20% context headroom. Do not reduce reasoning/output allowance to make examples fit.',
                          'capacity_scope':'25-entity case tests context and coverage pressure, not a production error-rate estimate. Fixed under-400-word instruction is part of the existing system.'},
              'tasks':tasks}
    (directory/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Prepared',len(tasks),'requests; all compact prompts expand exactly to original input.',flush=True)



def prepare_limits(source, directory):
    """A separately registered output-budget follow-up; original trial is unchanged."""
    original=json.loads((source/'manifest.json').read_text())
    directory.mkdir(parents=True,exist_ok=True)
    if any(directory.iterdir()):
        raise ValueError('Prepare requires an empty directory.')
    tasks=[]
    for arm in ('current','combined'):
        base=next(t for t in original['tasks'] if t['case']=='capacity25' and t['arm']==arm)
        prompt=(source/base['prompt_file']).read_text()
        (directory/base['prompt_file']).write_text(prompt)
        for cap in (16000,None):
            task=dict(base)
            task.update(id=f'capacity25-{arm}-{cap or "server-default"}',
                        max_tokens=cap,timeout=240 if cap else 420)
            tasks.append(task)
    random.Random(6419).shuffle(tasks)
    manifest={k:v for k,v in original.items() if k not in ('tasks','protocol','created_at_utc')}
    manifest.update(created_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),tasks=tasks,
        protocol={'design':'Separate user-authorized output-budget follow-up, prompted by the first 8000-token empty capacity response. Identical capacity prompts from the original trial; current and combined variants, each with 16000 requested tokens and with max_tokens omitted.',
                  'limits':'Omission delegates the limit to the server, not an assertion of unlimited output. Finite HTTP timeout bounds waiting; a timeout is recorded, never counted as success.',
                  'review':'Same manual dimensions as original experiment; 4 additional calls, no selective retries. More output capacity does not establish factual reliability.'})
    (directory/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Prepared 4 output-budget follow-up requests.',flush=True)


def request_json(url,key,payload=None,timeout=120):
    req=urllib.request.Request(url,data=json.dumps(payload).encode() if payload is not None else None,
        headers={'Content-Type':'application/json','Authorization':'Bearer '+key})
    with urllib.request.urlopen(req,timeout=timeout) as resp:
        return json.loads(resp.read())


def screen(text,task):
    lower=text.lower()
    # Flags for reviewer attention; a negated phrase can legitimately trigger them.
    return {'missing_entities':[f['name'] for f in task['entities'] if f['name'].lower() not in lower],
            'example_name_leakage':[name for name in ('marigold spritz','quince cooler','bay leaf fizz') if name in lower],
            'review_terms':sorted(set(re.findall(r'\b(?:doubl\w*|tripl\w*|retail|shelves|inventory|demand|maturity|nationwide)\b',lower))),
            'shared_label_leakage':bool(re.search(r'\[shared-\d+\]',text)),
            'word_count':len(text.split()),
            'prior_sentence_repeats':sorted(sentences(text)&sentences(task['prior']))}


def sentences(text):
    return {s.strip().lower() for s in re.split(r'(?<=[.!?])\s+',text) if len(s.split())>=6}


def request_payload(manifest, task, prompt):
    """Explicit experiment-only overrides; never forward arbitrary manifest fields."""
    payload = {'model': manifest['model'], 'messages': [{'role': 'user', 'content': prompt}],
               'temperature': task.get('temperature', manifest['temperature'])}
    cap = task.get('max_tokens', manifest['max_tokens'])
    if cap is not None:
        payload['max_tokens'] = cap
    if 'top_p' in task:
        payload['top_p'] = task['top_p']
    if 'enable_thinking' in task:
        payload['chat_template_kwargs'] = {'enable_thinking': task['enable_thinking']}
    return payload


def run(directory):
    key=report.cfg.LLM_APP_KEY
    if not key:raise SystemExit('Set LLM_API_KEY before running live tests.')
    manifest=json.loads((directory/'manifest.json').read_text())
    endpoint=f'{report.cfg.LLM_BASE_URL}:{report.cfg.LLM_PORT}'
    meta_file=directory/'endpoint.json'
    if not meta_file.exists():
        try:
            response=request_json(endpoint+'/v1/models',key,timeout=30)
            meta={'models':[{k:m[k] for k in ('id','max_model_len','context_length') if k in m} for m in response.get('data',[])]}
        except urllib.error.HTTPError as e:meta={'error_type':'HTTPError','http_status':e.code}
        except Exception as e:meta={'error_type':type(e).__name__}
        meta_file.write_text(json.dumps(meta,indent=2)+'\n')
        print('Endpoint metadata:',json.dumps(meta),flush=True)
    dest=directory/'results.jsonl'
    done={json.loads(line)['id'] for line in dest.read_text().splitlines()} if dest.exists() else set()
    for task in manifest['tasks']:
        if task['id'] in done:continue
        prompt=(directory/task['prompt_file']).read_text()
        assert hashlib.sha256(prompt.encode()).hexdigest()==task['prompt_sha256'],'Prompt changed after preregistration'
        row={k:task[k] for k in ('id','case','arm','repeat','prompt_sha256','prompt_characters')}
        start=time.monotonic()
        try:
            cap=task.get('max_tokens',manifest['max_tokens'])
            payload=request_payload(manifest,task,prompt)
            row['requested_generation_parameters']={k:v for k,v in payload.items() if k not in ('model','messages')}
            row['requested_max_tokens']=cap
            row['http_timeout_seconds']=task.get('timeout',120)
            response=request_json(endpoint+'/v1/chat/completions',key,payload,
                                  timeout=row['http_timeout_seconds'])
            choice=response['choices'][0]
            content=choice['message'].get('content') or ''
            row.update(status='ok' if content.strip() else 'empty',text=content.strip(),
                       finish_reason=choice.get('finish_reason'),model=response.get('model'))
            usage=response.get('usage') or {}
            row['usage']={k:usage[k] for k in ('prompt_tokens','completion_tokens','total_tokens') if k in usage}
            details=usage.get('completion_tokens_details') or {}
            if isinstance(details.get('reasoning_tokens'),int):row['usage']['reasoning_tokens']=details['reasoning_tokens']
            row['screen']=screen(content,task)
            # Never persist reasoning content or the raw authenticated response.
        except urllib.error.HTTPError as e:
            row.update(status='error',error_type='HTTPError',http_status=e.code)
            body=e.read().decode(errors='replace')
            row['context_error']=bool(re.search(r'context|maximum.*token|max_model_len',body,re.I))
        except Exception as e:row.update(status='error',error_type=type(e).__name__)
        row['seconds']=round(time.monotonic()-start,2)
        row['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        with dest.open('a') as out:out.write(json.dumps(row)+'\n')
        print(task['id'],row['status'],row.get('usage',{}),'seconds',row['seconds'],flush=True)
    print('Complete. Review every response; status ok is generation success only.',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare',type=pathlib.Path)
    g.add_argument('--run',type=pathlib.Path)
    g.add_argument('--prepare-limits',type=pathlib.Path,nargs=2,metavar=('SOURCE','DESTINATION'))
    args=p.parse_args()
    if args.prepare:prepare(args.prepare)
    elif args.prepare_limits:prepare_limits(*args.prepare_limits)
    else:run(args.run)
