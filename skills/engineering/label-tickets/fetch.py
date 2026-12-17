#!/usr/bin/env python3
"""Find open tickets with a label gap and propose the rule-based labels.

usage: fetch.py --workspace <ws> --product <product> --rubric <rubric.json>
                --out <todo.json> [--concurrency 6] [--ticket <n|cuid> ...]

Open = every status except DONE, DEPLOYED, ARCHIVED. A gap = no repo label. A
missing Pillar is not a gap on its own ("a Pillar when one fits"): the rules add
the Pillar a topic or repo label implies, and judges add one only when it fits. For each
picked ticket it writes the current tags, the rule-based labels and the gaps.
Runs `exponential` with the inherited HOME, so prefix this script the same way
the repo prefixes its `exponential` calls.
"""
import argparse, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tags import tags_for  # noqa: E402

CLOSED = {'DONE', 'DEPLOYED', 'ARCHIVED'}
GH = re.compile(r'github\.com/[\w.-]+/([\w.-]+?)(?:\.git)?(?:/(?:pull|blob|tree|commit|issues)\b|[\s)\]>]|$)')

ap = argparse.ArgumentParser()
ap.add_argument('--workspace', required=True)
ap.add_argument('--product', required=True)
ap.add_argument('--rubric', required=True, help='rubric.json from rubric.py')
ap.add_argument('--out', required=True)
ap.add_argument('--concurrency', type=int, default=6)
ap.add_argument('--ticket', action='append', default=[], help='ticket number or CUID (repeatable)')
a = ap.parse_args()
R = json.load(open(a.rubric))


out = subprocess.run(['exponential', 'tickets', 'list', '--product', a.product,
                      '--workspace', a.workspace, '--json'], capture_output=True, text=True, check=True).stdout
data = json.loads(out)
tickets = data['tickets'] if isinstance(data, dict) else data
if a.ticket:
    want = set(a.ticket)
    tickets = [t for t in tickets if t['id'] in want or str(t['number']) in want]
else:
    tickets = [t for t in tickets if t['status'] not in CLOSED]

with ThreadPoolExecutor(a.concurrency) as pool:
    current = dict(zip([t['id'] for t in tickets], pool.map(tags_for, [t['id'] for t in tickets])))

by_name = {e['name'].lower(): e for k in ('pillar', 'repo', 'type', 'topic') for e in R[k]}
pillar_ids = {e['id'] for e in R['pillar']}
process = by_name.get('process')
repo_ids = {e['id'] for e in R['repo']}
repo_by_name = {r.lower(): e for e in R['repo'] for r in e['repos']}
bug = by_name.get('bug')
# A retired label maps to its replacement only when the rubric names exactly one, unconditionally.
retire = {}
for row in R['retire']:
    if len(row['replace']) == 1 and row['replace'][0].lower() in by_name \
            and not re.search(r'\b(else|or|if)\b', row['note']):
        for old in row['labels']:
            retire[old.lower()] = by_name[row['replace'][0].lower()]

todo, counts = [], {'open': len(tickets), 'with_gap': 0}
for t in tickets:
    have = current[t['id']]
    ids = {x['id'] for x in have}
    add = {}  # id -> (name, why)

    def propose(entry, why):
        if entry and entry['id'] not in ids and entry['id'] not in add:
            add[entry['id']] = {'id': entry['id'], 'name': entry['name'], 'why': why}

    text = ' '.join(filter(None, [t.get('prUrl'), t.get('body')]))
    for repo in set(GH.findall(text)):
        propose(repo_by_name.get(repo.lower()), f'GitHub link to {repo}')
    if t['type'] == 'BUG':
        propose(bug, 'type is BUG')
    for x in have:
        propose(retire.get(x['name'].lower()), f'replaces retired label {x["name"]}')
    for e in R['topic'] + R['repo']:
        if e['id'] in ids | set(add) and e.get('implies'):
            propose(by_name.get(e['implies'].lower()), f'implied by {e["name"]}')

    after = ids | set(add)
    gaps = [] if after & repo_ids else ['repo']
    if not gaps and not add:
        continue
    counts['with_gap'] += 1
    has_pillar = bool(after & (pillar_ids | ({process['id']} if process else set())))
    todo.append({'id': t['id'], 'n': t['number'], 'type': t['type'], 'status': t['status'],
                 'title': t['title'], 'body': t.get('body') or '',
                 'epic': (t.get('epic') or {}).get('name'), 'feature': (t.get('feature') or {}).get('name'),
                 'current': have, 'rule_adds': list(add.values()), 'gaps': gaps,
                 'has_pillar': has_pillar})

json.dump({'rubric': a.rubric, 'counts': counts, 'tickets': todo}, open(a.out, 'w'), indent=1)
gr = sum('repo' in t['gaps'] for t in todo)
gp = sum(not t['has_pillar'] for t in todo)
ra = sum(len(t['rule_adds']) for t in todo)
print(f'{len(tickets)} open tickets; {len(todo)} need labels -> {a.out}')
print(f'  rule-based adds: {ra}; left for judgement: {gr} without a repo label ({gp} of the picked tickets also have no Pillar)')
