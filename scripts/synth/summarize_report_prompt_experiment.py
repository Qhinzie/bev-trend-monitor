"""Summarize saved receipts and explicit manual reviews; never infer factual passes."""
import argparse
import collections
import json
import pathlib
import statistics
import sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]))


def summarize(directory):
    manifest=json.loads((directory/'manifest.json').read_text())
    results=[json.loads(line) for line in (directory/'results.jsonl').read_text().splitlines()]
    review_path=directory/'review.json'
    review=json.loads(review_path.read_text()) if review_path.exists() else {}
    models=json.loads((directory/'endpoint.json').read_text()).get('models',[])
    context=next((m.get('max_model_len') or m.get('context_length') for m in models if m.get('id')==manifest['model']),None)
    output={'requests_planned':len(manifest['tasks']),'requests_recorded':len(results),
            'reviewed':sum(r['id'] in review for r in results),'context_limit_advertised':context,
            'generation_success_is_not_factual_pass':True,'groups':{}}
    groups=collections.defaultdict(list)
    tasks={t['id']:t for t in manifest['tasks']}
    for r in results:
        cap=tasks[r['id']].get('max_tokens',manifest['max_tokens'])
        key=f'{r["arm"]}|{"capacity" if r["case"]=="capacity25" else "small"}|{cap if cap is not None else "server-default"}'
        groups[key].append(r)
    for key,rows in groups.items():
        assessed=[r for r in rows if r['id'] in review]
        stats={'requests':len(rows),'nonempty':sum(r['status']=='ok' for r in rows),
               'finished_stop':sum(r.get('finish_reason')=='stop' for r in rows),
               'reviewed':len(assessed),
               'reports_with_material_errors':sum(bool(review[r['id']]['material_errors']) for r in assessed),
               'material_error_categories':dict(collections.Counter(e['category'] for r in assessed for e in review[r['id']]['material_errors'])),
               'missing_entity_reports':sum(bool(r.get('screen',{}).get('missing_entities')) for r in rows),
               'over_400_words':sum(r.get('screen',{}).get('word_count',0)>400 for r in rows),
               'example_leakage_reports':sum(bool(r.get('screen',{}).get('example_name_leakage')) for r in rows),
               'prior_sentence_repetition_reports':sum(bool(r.get('screen',{}).get('prior_sentence_repeats')) for r in rows),
               'internal_sentence_repetition_reports':0,
               'latency_median_seconds':round(statistics.median(r['seconds'] for r in rows),2)}
        import re
        for row in rows:
            entity_names={f['name'].lower() for f in tasks[row['id']]['entities']}
            prose='\n'.join(line for line in row.get('text','').splitlines()
                            if line.strip(' #*`').lower().split(' | ', 1)[0] not in entity_names)
            parts=[s.strip().lower() for s in re.split(r'(?<=[.!?])\s+',prose) if len(s.split())>=6]
            if len(parts)!=len(set(parts)):stats['internal_sentence_repetition_reports']+=1
        for metric in ('prompt_tokens','completion_tokens','reasoning_tokens'):
            vals=[r.get('usage',{}).get(metric) for r in rows]
            vals=[v for v in vals if isinstance(v,int)]
            if vals:stats[metric]={'min':min(vals),'max':max(vals),'mean':round(statistics.mean(vals),1)}
        cap=tasks[rows[0]['id']].get('max_tokens',manifest['max_tokens'])
        if context and cap is not None and 'prompt_tokens' in stats:
            stats['minimum_reserved_context_headroom_percent']=round(100*(context-stats['prompt_tokens']['max']-cap)/context,1)
        output['groups'][key]=stats
    (directory/'summary.json').write_text(json.dumps(output,indent=2)+'\n')
    return output


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=pathlib.Path)
    print(json.dumps(summarize(p.parse_args().directory),indent=2))
