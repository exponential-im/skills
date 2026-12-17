#!/usr/bin/env python3
"""Parse a label rubric (Exponential page or Markdown file) into JSON.

usage: rubric.py <page-id | path.md> [--out rubric.json]

The rubric has one table per section (Pillars, Repo labels, Type labels,
Topic labels, Labels to retire). Label tables have the label first and the
id in backticks in the last column. The Topic and Repo tables may have an
"Implies" column that names a Pillar. Runs `exponential` with the inherited HOME.
"""
import json, os, re, subprocess, sys

SECTIONS = {'pillars': 'pillar', 'repo labels': 'repo', 'type labels': 'type',
            'topic labels': 'topic', 'labels to retire': 'retire'}
TICK = re.compile(r'`([^`]+)`')


def load_markdown(src):
    if os.path.exists(src):
        return open(src).read()
    out = subprocess.run(['exponential', 'pages', 'get', src, '--json'],
                         capture_output=True, text=True, check=True).stdout
    page = json.loads(out)
    return (page.get('page') or page)['body']


def cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def parse(md):
    r = {'pillar': [], 'repo': [], 'type': [], 'topic': [], 'retire': []}
    section, header = None, None
    for line in md.splitlines():
        h = re.match(r'#+\s+(.*)', line)
        if h:
            section, header = SECTIONS.get(h.group(1).strip().lower()), None
            continue
        if not section or not line.lstrip().startswith('|'):
            continue
        row = cells(line)
        if header is None:
            header = [c.lower() for c in row]
            continue
        if set(''.join(row)) <= set('-: '):
            continue
        rec = dict(zip(header, row))
        first = row[0]
        if section == 'retire':
            r['retire'].append({'labels': TICK.findall(first) or [first],
                                'replace': TICK.findall(row[-1]), 'note': row[-1]})
            continue
        ids = TICK.findall(row[-1])
        if not ids:
            continue
        name = (TICK.findall(first) or [first])[0]
        entry = {'name': name, 'id': ids[0], 'use': row[1] if len(row) > 2 else ''}
        if section in ('topic', 'repo'):
            entry['implies'] = rec.get('implies', '').strip()
        if section == 'repo':
            entry['repos'] = re.findall(r'[\w.-]+', rec.get('repo', name).split('(')[0]) \
                + re.findall(r'remote:\s*([\w.-]+)', rec.get('repo', ''))
        r[section].append(entry)
    if not r['pillar']:
        sys.exit('rubric has no Pillars table with ids; check its format')
    return r


if __name__ == '__main__':
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    out = args[args.index('--out') + 1] if '--out' in args else None
    rubric = parse(load_markdown(args[0]))
    text = json.dumps(rubric, indent=1)
    open(out, 'w').write(text) if out else print(text)
