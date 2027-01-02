"""Keep catalog.json (the inventory of shelves) right.
  python3 tools/catalog.py            check: every ref and folder exists, sizes are current
  python3 tools/catalog.py --update   point changed shelves at the last pushed commit (origin/main), refresh sizes, collect the tags, redraw the tree on the front page
  python3 tools/catalog.py --tag 海底 動物     parts that carry all these tags (words: docs/tree-rules.md, Chinese or English)"""
import json, os, re, subprocess, sys
from base import tags
import third_party

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE = os.path.join(ROOT, 'catalog.json')
HERE = 'sunososobro-hub/meshmoor'
WARN_MB, MB = 800, 1048576       # GitHub recommends staying under 1 GB.
git = lambda *a: subprocess.run(['git', '-C', ROOT, *a], capture_output=True, text=True)

def folder(ref, path):
    """(tree id, size in MB, models) of a folder in a commit, or None"""
    t = git('rev-parse', f'{ref}:{path}')
    if t.returncode: return None
    rows = [l.split(None, 4) for l in git('ls-tree', '-r', '-l', t.stdout.strip()).stdout.splitlines()]
    return t.stdout.strip(), round(sum(int(r[3]) for r in rows) / MB, 1), sum(r[4].endswith('.glb') for r in rows)

if '--tag' in sys.argv:
    try: hits = tags.find(ROOT, sys.argv[sys.argv.index('--tag') + 1:])
    except KeyError as e: sys.exit(f'not in the table of docs/tree-rules.md: {e.args[0]}')
    for p, zh, t in hits: print(p, zh, ' '.join(t))
    sys.exit(f'{len(hits)} parts' if not hits else 0)

def text(cat):
    """the file: one line per tagged part, so that two branches seldom touch the same line"""
    rows = ',\n'.join(f'  {json.dumps(p)}: {json.dumps(t)}' for p, t in cat['tags'].items())
    return json.dumps({k: v for k, v in cat.items() if k != 'tags'}, ensure_ascii=False, indent=1)[:-2] + ',\n "tags": {\n' + rows + '\n }\n}\n'

cat = json.load(open(FILE, encoding='utf8')); update = '--update' in sys.argv; bad = []; warn = []
head = git('rev-parse', 'origin/main').stdout.strip()
if update:                       # third-party/: one shelf per source, licence and credit come from its SOURCE.md
    here = third_party.sources(ROOT); cat['shelves'] = {n: s for n, s in cat['shelves'].items() if not (s['path'] + '/').startswith(third_party.ZONE) or s['path'] in here}
    for p in here:
        s = cat['shelves'].setdefault(p.replace('/', '-'), {}); s.pop('list', None); s.update(third_party.shelf(ROOT, p))
        if not s.get('ref'): s['ref'] = head if folder(head, p) else git('log', '-1', '--format=%H', '--', p).stdout.strip()      # not on main yet: the commit that brings it
for name, s in cat['shelves'].items():
    if not re.fullmatch('[0-9a-f]{40}', s.get('ref', '')): bad.append(f'{name}: ref is not a full commit (a new folder must be committed first)'); continue
    new, old = folder(head, s['path']), folder(s['ref'], s['path'])
    if update and new and (not old or old[0] != new[0]): s['ref'], old = head, new
    if not old: bad.append(f'{name}: {s["path"]} is not in commit {s["ref"][:7]}'); continue
    if update: s['size_mb'], s['models'] = old[1:]
    elif (s.get('size_mb'), s.get('models')) != old[1:]: bad.append(f'{name}: size or model count is stale, run --update')
    if new and new[0] != old[0]: warn.append(f'{name}: main has newer files than the inventory')
total = sum(int(l.split(None, 4)[3]) for l in git('ls-tree', '-r', '-l', head).stdout.splitlines()) / MB
if total > WARN_MB: warn.append(f'{HERE}: {total:.0f} MB in one repository (GitHub recommends under 1000)')
found, wrong = tags.collect(ROOT); bad += wrong
if not update: bad += third_party.inventory(ROOT, cat)
if update:
    cat['tags'] = found; open(FILE, 'w', encoding='utf8').write(text(cat))
    import tree; tree.main()          # the picture and lists on the front page
elif cat.get('tags') != found: bad.append('tags are stale, run --update')
for w in warn: print('warning:', w)
if bad: sys.exit('FAIL\n- ' + '\n- '.join(bad))
print('ok:', len(cat['shelves']), 'shelves')
