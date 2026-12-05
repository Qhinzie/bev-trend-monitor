"""Prepare isolated parameter experiments using immutable prompts from the first trial."""
import argparse
import datetime
import hashlib
import json
import pathlib
import random
import subprocess
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from scripts.synth import report_prompt_experiment as exp

ARMS = {
    'temperature_06': {'temperature': 0.6},
    'temperature_03': {'temperature': 0.3},
    'temperature_01': {'temperature': 0.1},
    'top_p_08': {'temperature': 0.6, 'top_p': 0.8},
    'thinking_off': {'temperature': 0.6, 'enable_thinking': False},
}


def prepare(source, directory, probes=False, skip_thinking=False):
    original = json.loads((source / 'manifest.json').read_text())
    directory.mkdir(parents=True, exist_ok=True)
    if any(directory.iterdir()):
        raise ValueError('Use an empty directory to preserve existing evidence.')
    tasks = []
    if probes:
        prompt = 'Use only these facts: Alder fizz appears on 3 of 4 Seattle menus and 1 of 4 NYC menus. In one sentence report both fractions and cities. Do not infer sales.'
        (directory / 'probe.txt').write_text(prompt)
        for mode in ('default', 'off'):
            task = dict(id='probe-' + mode, case='probe', arm=mode, repeat=1,
                        prompt_file='probe.txt', prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                        prompt_characters=len(prompt), entities=[{'name':'Alder fizz'}], prior='', max_tokens=4000,
                        temperature=0.6, timeout=120)
            if mode == 'off': task['enable_thinking'] = False
            tasks.append(task)
    else:
        for case in ('scope_counts','gaps','prior_errors','capacity25'):
            source_task = next(t for t in original['tasks'] if t['case']==case and t['arm']=='current')
            prompt = (source / source_task['prompt_file']).read_text()
            assert hashlib.sha256(prompt.encode()).hexdigest() == source_task['prompt_sha256']
            (directory / source_task['prompt_file']).write_text(prompt)
            for arm, params in ARMS.items():
                if skip_thinking and arm == 'thinking_off': continue
                for repeat in range(1, (1 if case=='capacity25' else 2)+1):
                    task = dict(source_task)
                    task.update(id=f'{case}-{arm}-{repeat}', arm=arm, repeat=repeat,
                                max_tokens=16000, timeout=120, **params)
                    tasks.append(task)
        random.Random(6420).shuffle(tasks)
    manifest = dict(created_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    base_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                    model=original['model'],temperature=0.6,max_tokens=16000,tasks=tasks,
                    protocol={
                        'design':'Two support probes' if probes else 'Five isolated conditions: temperature .6/.3/.1; top_p .8 at temperature .6; thinking disabled at temperature .6. All other request parameters and exact original current prompts fixed.',
                        'sample_size':len(tasks),
                        'cap':'Main trial requests 16000 completion tokens in every arm to reduce known reasoning truncation confounding. This is not the production 8000-token cap. Normal production HTTP timeout remains 120 seconds.',
                        'support':'Thinking parameter support requires accepted request and reported zero reasoning tokens versus nonzero default probe. If inconclusive, label unverified and do not assert the mode changed. top_p acceptance alone does not prove the server honored it; no server effective-parameter introspection available.',
                        'ordering':'Main tasks shuffled with seed 6420. Sequential calls. No selective retries or changes after registration.',
                        'review':'Review all claims against fixtures, separately from transport/word count. Two repeats per small case; one capacity run per arm. Not a production error-rate or statistical-significance estimate.',
                        'adoption':'A candidate needs fewer small-case reports with material errors than concurrent .6 control, no new error category, and complete accurate capacity output. Report word/style failures separately. Do not automatically change production defaults; retain human review.',
                        'skipped_thinking':skip_thinking})
    (directory / 'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Prepared',len(tasks),'parameter requests.')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=pathlib.Path);p.add_argument('directory',type=pathlib.Path)
    p.add_argument('--probes',action='store_true');p.add_argument('--skip-thinking',action='store_true')
    args=p.parse_args();prepare(args.source,args.directory,args.probes,args.skip_thinking)
