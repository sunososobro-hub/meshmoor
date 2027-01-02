"""Tags of the parts: `tags` of an item in an index.json. The only words allowed are those in the table of docs/tree-rules.md (「標籤」).
Used by tools/catalog.py, which writes them into catalog.json and searches them; tested by tools/test_base_tags.py."""
import json, os, re, subprocess

TABLE = re.compile(r'<!-- tags:start -->(.*?)<!-- tags:end -->', re.S)
NATURE = ('nature', 'animals')        # every item of these categories must say what it is
MUST = ('動物或植物', '哪一類')       # the rows of the table it needs exactly one word from

def words(root):
    """{question: {tag: Chinese name}} from the table"""
    text = TABLE.search(open(os.path.join(root, 'docs/tree-rules.md'), encoding='utf8').read())[1]; out = {}
    for row in re.findall(r'^\| *([^|`]+?) *\|(.*)\|$', text, re.M):
        pairs = dict(re.findall(r'`(\w+)` *([^、|`]+?) *(?=、|\||$)', row[1]))
        if pairs: out[row[0]] = pairs
    return out

def indexes(root):
    return sorted(p for p in subprocess.run(['git', '-C', root, 'ls-files', '-co', '--exclude-standard', 'base/*index.json', 'styles/*index.json'], capture_output=True, text=True, check=True).stdout.split('\n') if p and os.path.exists(os.path.join(root, p)))

def items(root):
    """(path of the model, item, category) of every index.json that lists parts"""
    for f in indexes(root):
        d = json.load(open(os.path.join(root, f), encoding='utf8')); at = os.path.dirname(f); here = os.path.basename(at)
        for cat, group in d.get('categories', {here: d}).items():
            for it in (group.get('items') or {}).values() if isinstance(group.get('items'), dict) else ():
                if it.get('file'): yield f"{at}/{it['file']}", it, cat

def collect(root):
    """({path: [tags]}, [what is wrong])"""
    table = words(root); known = {t for w in table.values() for t in w}; out, bad = {}, []
    for path, it, cat in items(root):
        tags = it.get('tags', [])
        bad += [f'{path}: tag {t!r} is not in the table of docs/tree-rules.md' for t in tags if t not in known]
        if len(set(tags)) != len(tags): bad.append(f'{path}: a tag is there twice')
        if cat.split('/')[0] in NATURE: bad += [f'{path}: needs exactly one tag for 「{q}」' for q in MUST if sum(t in table[q] for t in tags) != 1]
        if tags: out[path] = list(tags)
    return dict(sorted(out.items())), bad

def find(root, asked):
    """[(path, Chinese name, tags)] that carry all the asked tags; a tag may be given by its word or its Chinese name"""
    zh = {z: t for w in words(root).values() for t, z in w.items()}; known = set(zh.values()); want = {zh.get(a, a) for a in asked}
    if want - known: raise KeyError(', '.join(sorted(want - known)))
    return [(p, it.get('zh', ''), it['tags']) for p, it, _ in items(root) if want <= set(it.get('tags', []))]
