"""Gate for third-party/ (#556): the only part of the library that is not CC0. Rules in words: third-party/README.md. Standard library only.
  python3 tools/third_party.py            red if a source lacks its LICENSE, SOURCE.md or credit, has a licence we do not take, or is mixed into the CC0 part
Also used by tools/catalog.py (licence and credit of the shelf), tools/phone.py (papers that go with small copies) and tools/r2/upload.py."""
import json, os, posixpath, re, struct, sys
from pathlib import Path
from urllib.parse import unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZONE, PHONE = 'third-party/', 'phone/'
PAPERS = ('LICENSE', 'SOURCE.md')                # every source has both, and they go wherever its files go
CC0 = 'CC0 1.0'
CC0_DIRS = ('base', 'games', 'phone', 'styles')
FIELDS = ('作者', '版權行', '網址', 'commit', '授權', '改了什麼', '要顯示的名字')
# the licences we take, and words that are in the full text of each. Anything else is red
MIT = 'permission is hereby granted, free of charge', 'the software is provided "as is"'
BSD = 'redistribution and use in source and binary forms', 'this software is provided by'
TEXTS = {'MIT': MIT, 'Apache-2.0': ('apache license version 2.0', 'grant of patent license', 'end of terms and conditions'), 'BSD-2-Clause': BSD, 'BSD-3-Clause': (*BSD, 'neither the name'),
         'CC BY 4.0': ('attribution 4.0 international', 'section 1 -- definitions', 'section 8 -- interpretation')}
NAMED = ('MIT', 'BSD-2-Clause', 'BSD-3-Clause')  # the copyright line is part of these texts
REFUSED = re.compile(r'gnu (lesser |affero |library )?general public license|attribution[- ]*(noncommercial|sharealike|noderivatives|noderivs)|creative commons attribution-', re.I)
PAPER = re.compile(r'(licen[sc]e|copying)([-._](?!.*\.(glb|gltf|png|jpe?g|webp|ktx2|wav|mp3|ogg)$).*)?', re.I)      # license_plate.glb is not one

def flat(text):
    """one line, straight quotes, plain dashes: licence files differ in all three"""
    text = re.sub('[“”]|``|\'\'', '"', text); return re.sub(r'\s+', ' ', re.sub('[–—]', '--', text)).strip()

LINE = re.compile(r'^[-*] *([^：:\n]+?) *[：:](.*)$', re.M)
def fields(text):
    """the '- 授權：MIT' lines of a SOURCE.md, and its title as '名稱'"""
    out = {k: v.strip() for k, v in LINE.findall(text)}
    title = re.search(r'^# +(.+)$', text, re.M); out['名稱'] = title[1].strip() if title else ''
    return out

def read(root, path):
    """text of a real file (the R2 upload skips links), or None"""
    p = os.path.join(root, path)
    return Path(p).read_text(encoding='utf8', errors='replace') if os.path.isfile(p) and not os.path.islink(p) else None

def source_of(path):
    """'third-party/<source>' of a file or folder in the zone or of its small copy for phones, else None"""
    p = path.removeprefix(PHONE).split('/')
    return '/'.join(p[:2]) if p[0] + '/' == ZONE and len(p) > 1 and p[1] else None

def sources(root):
    d = os.path.join(root, ZONE); return [ZONE + n for n in sorted(os.listdir(d)) if os.path.isdir(os.path.join(d, n))] if os.path.isdir(d) else []

def walk(root, tops):
    for top in tops:
        for r, ds, fs in os.walk(os.path.join(root, top)):
            ds.sort()
            for f in sorted(fs + [d for d in ds if os.path.islink(os.path.join(r, d))]): yield os.path.relpath(os.path.join(r, f), root).replace(os.sep, '/')

def one(root, d):
    """what is wrong with the papers of one source"""
    bad = []; lic, src = (read(root, f'{d}/{p}') for p in PAPERS)
    if not re.fullmatch(r'[a-z0-9]+([._-][a-z0-9]+)*', d[len(ZONE):]): bad.append(f'{d}: 資料夾名用英文小寫，單字用 - 或 _ 接')
    for p, t in zip(PAPERS, (lic, src)):
        if not (t or '').strip(): bad.append(f'{d}: 缺 {p}')
    extra = [p for p in walk(root, [d]) if PAPER.fullmatch(posixpath.basename(p)) and p != f'{d}/LICENSE']
    bad += [f'{p}: 一個來源只有一份 LICENSE；授權不同的部分另開資料夾' for p in extra]
    if lic and REFUSED.search(flat(lic)): bad.append(f'{d}/LICENSE: 內文是不收的授權')
    if not (src or '').strip(): return bad
    f = fields(src); name = f.get('授權', '')
    bad += [f'{d}/SOURCE.md: 缺「{k}」' for k in FIELDS if not f.get(k)]
    keys = [k for k, _ in LINE.findall(src)]; bad += [f'{d}/SOURCE.md: 「{k}」寫了兩次' for k in FIELDS if keys.count(k) > 1]
    if not f['名稱']: bad.append(f'{d}/SOURCE.md: 缺標題（# 名稱）')
    if f.get('網址') and not re.match(r'https?://[^/\s]+\.', f['網址']): bad.append(f'{d}/SOURCE.md: 「網址」不是網址')
    if f.get('commit') and not re.fullmatch(r'[0-9a-f]{40}|\d{4}-\d\d-\d\d', f['commit']): bad.append(f'{d}/SOURCE.md: 「commit」要完整 40 碼；來源沒有 commit 就寫下載日期 YYYY-MM-DD')
    if name and name not in TEXTS: bad.append(f'{d}/SOURCE.md: 不收 {name}；只收 {"、".join(TEXTS)}')
    elif name and lic:
        t = flat(lic).lower()
        if not all(w in t for w in TEXTS[name]): bad.append(f'{d}/LICENSE: 不是 {name} 的全文')
        if name in NAMED and f.get('版權行') and flat(f['版權行']).lower() not in t: bad.append(f'{d}/LICENSE: 找不到 SOURCE.md 寫的版權行')
    return bad

def points_at(path, root):
    """files a glb or gltf names outside itself, from the root of the library"""
    with open(os.path.join(root, path), 'rb') as f:
        if path.lower().endswith('.gltf'): g = json.load(f)
        else:
            h = f.read(20)
            if len(h) < 20 or h[:4] != b'glTF': return []
            g = json.loads(f.read(struct.unpack('<I', h[12:16])[0]))
    return [posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(x['uri']))) for x in g.get('images', []) + g.get('buffers', []) if 'uri' in x and not x['uri'].startswith('data:')]

def mixed(root):
    """third-party files that also stand in the CC0 part: a link, a model that uses one, the same file twice, an old CC0 name"""
    bad = []; size = lambda p: os.path.getsize(os.path.join(root, p)); raw = lambda p: Path(root, p).read_bytes(); known = {}
    here = [p for p in walk(root, [ZONE, PHONE + ZONE]) if source_of(p) and not os.path.islink(os.path.join(root, p))]
    for p in here:
        if os.path.basename(p) not in PAPERS and size(p): known.setdefault(size(p), []).append(p)
    for p in walk(root, CC0_DIRS):
        if source_of(p): continue
        full = os.path.join(root, p)
        if os.path.islink(full):
            to = os.path.relpath(os.path.realpath(full), os.path.realpath(root)).replace(os.sep, '/')
            if (to + '/').startswith((ZONE, PHONE + ZONE)): bad.append(f'{p}: CC0 區的捷徑指到 {to}')
            continue
        bad += [f'{p}: 和 {t} 是同一個檔，只能放 {ZONE}' for t in known.get(size(p), []) if raw(t) == raw(p)]
        if p.lower().endswith(('.glb', '.gltf')): bad += [f'{p}: CC0 區的模型用到 {u}，整件要算 {ZONE}' for u in points_at(p, root) if u.startswith((ZONE, PHONE + ZONE))]
    moved = os.path.join(root, 'tools/r2/moved.json')
    for new, old in json.loads(Path(moved).read_text(encoding='utf8')) if os.path.exists(moved) else []:
        if new.startswith(ZONE) and source_of(new) != source_of(old): bad.append(f'tools/r2/moved.json: {new} 不能再用別區的舊名字 {old}')
    return bad

def small(root):
    """small copies for phones carry the papers too"""
    made = os.path.join(root, 'phone/made.json'); made = json.loads(Path(made).read_text(encoding='utf8')) if os.path.exists(made) else {}; bad = []
    for d in sorted({source_of(p) for p in [*walk(root, [PHONE + ZONE]), *made] if source_of(p)}):
        for p in PAPERS:
            want = paper(root, f'{d}/{p}')
            if want is None or f'{d}/{p}' not in made or read(root, f'{PHONE}{d}/{p}') != want: bad.append(f'{PHONE}{d}: {p} 沒有跟著手機版小檔，跑 python3 tools/phone.py')
    return bad

NOTE = '\n這裡是手機版小檔：由 `tools/phone.py` 把圖縮小並重新壓縮，原檔在 `{}/`。\n'
def paper(root, path):
    """what the phone copy of a LICENSE or SOURCE.md says: the same, and in SOURCE.md that the pictures were made smaller"""
    t = read(root, path); return t if t is None or path.endswith('/LICENSE') else t.rstrip('\n') + '\n' + NOTE.format(source_of(path))

def shelf(root, d):
    """the part of a catalog.json shelf that comes from the papers"""
    f = fields(read(root, f'{d}/SOURCE.md') or ''); page = {'list': 'index.json'} if read(root, f'{d}/index.json') else {}      # the front page shows the models of a source that has an index.json
    return {'name_zh': f['名稱'], 'look': 'third-party: not CC0, show the credit', 'path': d, 'license': f.get('授權', ''), 'credit': f.get('要顯示的名字', ''), **page}

def inventory(root, cat):
    """catalog.json says the same as the papers; the rest of the library is CC0"""
    bad = []; have = {s['path'].rstrip('/'): s for s in cat['shelves'].values()}
    for d in sources(root):
        s = have.get(d)
        if not s: bad.append(f'catalog.json: 沒有 {d}，跑 python3 tools/catalog.py --update'); continue
        if not s.get('credit'): bad.append(f'catalog.json: {d} 的 credit 是空的')
        if {k: s.get(k) for k in ('name_zh', 'path', 'license', 'credit', 'list')} != {k: shelf(root, d).get(k) for k in ('name_zh', 'path', 'license', 'credit', 'list')}: bad.append(f'catalog.json: {d} 和 SOURCE.md 不一樣，跑 python3 tools/catalog.py --update')
    for p, s in have.items():
        if (p + '/').startswith(ZONE):
            if p not in sources(root): bad.append(f'catalog.json: {p} 不是一個來源的資料夾，跑 python3 tools/catalog.py --update')
        elif s.get('license') != CC0: bad.append(f'catalog.json: {p} 不在 {ZONE}，授權只能是 {CC0}')
    return bad

def check(root=ROOT):
    d = os.path.join(root, ZONE); bad = [f'{ZONE}{n}: 放進來源的資料夾' for n in sorted(os.listdir(d)) if not os.path.isdir(os.path.join(d, n)) and n != 'README.md'] if os.path.isdir(d) else []
    bad += [f'{ZONE}{n}: 來源資料夾不能是捷徑' for n in (sorted(os.listdir(d)) if os.path.isdir(d) else []) if os.path.islink(os.path.join(d, n)) and os.path.isdir(os.path.join(d, n))]
    for s in sources(root): bad += one(root, s)
    return bad + mixed(root) + small(root) + inventory(root, json.loads(Path(root, 'catalog.json').read_text(encoding='utf8')))

if __name__ == '__main__':
    wrong = check(); print('\n'.join(wrong) + '\n\n規則見 third-party/README.md' if wrong else f'third-party ok: {len(sources(ROOT))} sources')
    sys.exit(1 if wrong else 0)
