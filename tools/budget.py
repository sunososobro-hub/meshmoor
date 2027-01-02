"""Size gate (#371, docs/budget.md). Run through tools/check.py --budget.
  tools/check.py --budget                               red if an asset grew more than 10% over tools/budget.json, or a new one is over its category cap
  tools/check.py --budget --update --why "原因" <file>…  record these files at today's numbers (the only way to loosen)
BASE=<commit>: a file not in the list but present in that commit is compared with that commit's copy."""
import argparse, base64, json, os, posixpath, struct, subprocess
from urllib.parse import unquote

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIRS=('base','games','phone','styles','third-party')
TEXT=('.json','.md','.py','.html','.js','.mjs')
PAPERS=('LICENSE','NOTICE')               # third-party/: papers, not assets
FIELDS=('tris','pixels','materials','draws','alpha','bytes')
ZH=('三角形','貼圖像素','材質數','繪製次數','透明','檔案大小(bytes)')

def image(d):
    """(pixels, has alpha) from the file header; None if not png/jpg/webp"""
    if d[:8]==b'\x89PNG\r\n\x1a\n':
        w,h=struct.unpack('>II',d[16:24]); return w*h, int(d[25] in (4,6) or b'tRNS' in d[:d.find(b'IDAT')])
    if d[:4]==b'RIFF' and d[8:12]==b'WEBP':
        k=d[12:16]
        if k==b'VP8X': return (1+int.from_bytes(d[24:27],'little'))*(1+int.from_bytes(d[27:30],'little')), int(bool(d[20]&16))
        if k==b'VP8L':
            v=int.from_bytes(d[21:25],'little'); return (1+(v&16383))*(1+(v>>14&16383)), v>>28&1
        w,h=struct.unpack('<HH',d[26:30]); return (w&16383)*(h&16383), 0
    if d[:2]==b'\xff\xd8':
        i=2
        while i+9<len(d):
            if d[i]!=255 or d[i+1]==255: i+=1; continue
            t=d[i+1]
            if 0xC0<=t<=0xCF and t not in (0xC4,0xC8,0xCC):
                h,w=struct.unpack('>HH',d[i+5:i+9]); return w*h, 0
            i+=2 if t==1 or 0xD0<=t<=0xD9 else 2+struct.unpack('>H',d[i+2:i+4])[0]
    return None

def measure(path, read):
    """[tris, pixels, materials, draws, alpha, bytes]; read(path) -> bytes or None"""
    d=read(path); out=[0,0,0,0,0,len(d)]
    if not path.endswith('.glb'):
        im=image(d)
        if im: out[1],out[4]=im
        return out
    n=struct.unpack('<I',d[12:16])[0]; g=json.loads(d[20:20+n]); blob=d[28+n:]
    acc=g.get('accessors',[]); meshes=g.get('meshes',[])
    for node in g.get('nodes',[]):               # as drawn: a mesh used by two nodes counts twice
        if 'mesh' not in node: continue
        inst=node.get('extensions',{}).get('EXT_mesh_gpu_instancing')
        times=acc[next(iter(inst['attributes'].values()))]['count'] if inst else 1
        for p in meshes[node['mesh']]['primitives']:
            c=acc[p.get('indices',p['attributes']['POSITION'])]['count']; mode=p.get('mode',4)
            out[0]+=times*(c//3 if mode==4 else max(c-2,0) if mode in (5,6) else 0); out[3]+=1
    out[2]=len(g.get('materials',[]))
    out[4]=int(any(x.get('alphaMode','OPAQUE')!='OPAQUE' for x in g.get('materials',[])))
    for im in g.get('images',[]):
        uri=im.get('uri')
        if uri is None:
            v=g['bufferViews'][im['bufferView']]; o=v.get('byteOffset',0); raw=blob[o:o+v['byteLength']]
        elif uri.startswith('data:'): raw=base64.b64decode(uri.split(',',1)[1])
        else: raw=read(posixpath.normpath(posixpath.join(posixpath.dirname(path),unquote(uri))))
        size=image(raw) if raw else None
        if size: out[1]+=size[0]
    return out

def category(path):
    """the cap rows that apply, closest first"""
    p=path.split('/')[:-1]
    if p[0]=='styles' and len(p)>=3:
        return (['/'.join(p[:4])] if len(p)>3 else [])+['styles/*/'+p[2]]
    return (['/'.join(p[:3])] if len(p)>2 else [])+(['/'.join(p[:2])] if len(p)>1 else [])+[p[0]]

def disk(root):
    def read(p):
        try:
            with open(os.path.join(root,p),'rb') as f: return f.read()
        except OSError: return None
    return read

def commit(root, ref):
    def read(p):
        # follows links as the disk does: nature/tex is one, and `git show` finds nothing behind it
        out=subprocess.run(['git','-C',root,'cat-file','--batch','--follow-symlinks'],input=f'{ref}:{p}\n'.encode(),capture_output=True).stdout
        head,_,data=out.partition(b'\n'); head=head.split()
        return data[:int(head[2])] if len(head)==3 and head[1]==b'blob' else None
    return read

def assets(root):
    for top in DIRS:
        for dp,_,names in os.walk(os.path.join(root,top)):
            for name in names:
                if name not in PAPERS and not name.lower().endswith(TEXT): yield os.path.relpath(os.path.join(dp,name),root).replace(os.sep,'/')

def save(file, book):
    rows=lambda o: ',\n'.join(f' {json.dumps(k,ensure_ascii=False)}: {json.dumps(o[k],ensure_ascii=False)}' for k in sorted(o))
    with open(file,'w') as f: f.write('{\n"caps": {\n'+rows(book['caps'])+'\n},\n"files": {\n'+rows(book['files'])+'\n}\n}\n')

def main(argv):
    ap=argparse.ArgumentParser(prog='check.py --budget'); ap.add_argument('--root',default=ROOT); ap.add_argument('--update',action='store_true'); ap.add_argument('--why'); ap.add_argument('paths',nargs='*'); a=ap.parse_args(argv)
    file=os.path.join(a.root,'tools/budget.json'); read=disk(a.root)
    with open(file) as f: book=json.load(f)
    if a.update:
        if not (a.why and a.paths): ap.error('--update needs --why and the file names')
        for p in a.paths: book['files'][p]=measure(p,read)+[a.why]
        save(file,book); return 0
    base=os.environ.get('BASE','')
    old=commit(a.root,base) if base.strip('0') else None
    bad=[]
    for path in sorted(assets(a.root)):
        try: now=measure(path,read)
        except Exception as e: bad.append(f'{path}: 讀不出來（{type(e).__name__}）'); continue
        was=book['files'].get(path)
        if was is None and old and old(path) is not None: was=measure(path,old)
        if was is not None:
            for i,n in enumerate(now):
                if n*10>was[i]*11: bad.append(f'{path}: {ZH[i]} {was[i]} → {n}，多 {n-was[i]}（上限是原本的 1.1 倍）')
            continue
        cap=next((book['caps'][c] for c in category(path) if c in book['caps']),None)
        if cap is None: bad.append(f'{path}: 這個位置沒有類別上限，在 tools/budget.json 的 caps 加一列'); continue
        for i,n in enumerate(now):
            if n>cap[i]: bad.append(f'{path}: 新檔案的{ZH[i]} {n}，超過類別上限 {cap[i]}，多 {n-cap[i]}')
    print('\n'.join(bad)+'\n\n放寬方法見 docs/budget.md' if bad else 'budget ok')
    return 1 if bad else 0
