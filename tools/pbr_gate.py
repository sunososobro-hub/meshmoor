#!/usr/bin/env python3
"""PBR material gate (#438, docs/pbr-gate.md). Standard library only.
  tools/pbr_gate.py --report DIR                 scan the whole library, write summary.md + slots.csv
  BASE=<commit> tools/pbr_gate.py --gate         fail on new or substantively changed materials that are not PASS/EXEMPT
  BASE=<commit> tools/pbr_gate.py --gate --dry-run   same findings, always exit 0
  tools/pbr_gate.py --show file.glb              name, signature and status of each slot (what a review record needs)
A material is approved only by a record in tools/pbr/reviews.json. Nothing is approved from a name, a colour or the mere presence of a texture."""
import argparse, base64, collections, csv, hashlib, json, os, posixpath, re, struct, subprocess, sys
from urllib.parse import unquote
import budget

ROOT=budget.ROOT
CONFIG=('tools/pbr/registry.json','tools/pbr/reviews.json')
OK=('PASS','EXEMPT_FACTOR','EXEMPT_SPECIAL')
STATUSES={'PASS':'合格 textured PBR','EXEMPT_FACTOR':'核准 factor-only','EXEMPT_SPECIAL':'核准 special',
          'UNCLASSIFIED':'未分類','MISSING':'缺必需圖','REVIEW':'疑似不匹配／待審','NO_MESH':'無可見 mesh'}
SPECIAL=('unlit','emissive','billboard','far_lod')
WEAK=re.compile(r'效能|性能|不知道|不確定|performance|unknown|todo|tbd',re.I)
TEXSLOTS=('baseColor','metallicRoughness','normal','occlusion','emissive')

def sha(b): return hashlib.sha256(b).hexdigest()

def channels(d):
    """colour channels from the header; None if unknown"""
    if d[:8]==b'\x89PNG\r\n\x1a\n': return {0:1,2:3,3:3,4:2,6:4}.get(d[25])
    if d[:2]==b'\xff\xd8':
        i=2
        while i+9<len(d):
            if d[i]!=255 or d[i+1]==255: i+=1; continue
            t=d[i+1]
            if 0xC0<=t<=0xCF and t not in (0xC4,0xC8,0xCC): return d[i+9]
            i+=2 if t==1 or 0xD0<=t<=0xD9 else 2+struct.unpack('>H',d[i+2:i+4])[0]
    return None

def parse(d):
    if d[:4]!=b'glTF': raise ValueError('not a GLB')
    n=struct.unpack('<I',d[12:16])[0]; return json.loads(d[20:20+n]), d[28+n:]

def uv_usable(g, blob, index):
    """False when every vertex has the same UV. Unreadable layouts count as not usable."""
    a=g['accessors'][index]
    if 'bufferView' not in a: return False
    v=g['bufferViews'][a['bufferView']]
    if v.get('buffer',0)!=0 or 'uri' in g['buffers'][0]: return False
    size={5121:1,5123:2,5126:4,5120:1,5122:2}[a['componentType']]*2
    step=v.get('byteStride',size); start=v.get('byteOffset',0)+a.get('byteOffset',0)
    first=blob[start:start+size]
    return len(first)==size and any(blob[start+i*step:start+i*step+size]!=first for i in range(1,a['count']))

def textures_of(m, g, blob, path, read):
    """{slot: info} for every texture the material really references"""
    pbr=m.get('pbrMetallicRoughness',{})
    refs={'baseColor':pbr.get('baseColorTexture'),'metallicRoughness':pbr.get('metallicRoughnessTexture'),
          'normal':m.get('normalTexture'),'occlusion':m.get('occlusionTexture'),'emissive':m.get('emissiveTexture')}
    out={}
    for slot,ref in refs.items():
        if ref is None: continue
        xf=ref.get('extensions',{}).get('KHR_texture_transform',{})
        info={'texCoord':xf.get('texCoord',ref.get('texCoord',0)),'transform':xf,'sha':None,'pixels':0,'channels':None,
              'sampler':None,'scale':ref.get('scale',ref.get('strength',1))}
        out[slot]=info
        try:
            t=g['textures'][ref['index']]; ext=t.get('extensions',{})
            src=next((ext[k]['source'] for k in ('EXT_texture_webp','KHR_texture_basisu') if k in ext), t.get('source'))
            info['sampler']=g['samplers'][t['sampler']] if 'sampler' in t else None
            im=g['images'][src]; uri=im.get('uri')
            if uri is None:
                v=g['bufferViews'][im['bufferView']]; o=v.get('byteOffset',0); raw=blob[o:o+v['byteLength']]
            elif uri.startswith('data:'): raw=base64.b64decode(uri.split(',',1)[1])
            else:
                p=posixpath.normpath(posixpath.join(posixpath.dirname(path),unquote(uri))); raw=read(p)
                if raw is None and p.startswith('phone/'): raw=read(p[6:])   # no small copy: phones load the full file (docs/r2-plan.md)
        except (KeyError,IndexError,TypeError,ValueError): raw=None
        if not raw: continue
        info['sha']=sha(raw)
        try: size=budget.image(raw)
        except Exception: size=None
        if size: info.update(pixels=size[0], channels=channels(raw))
        else: info['sha']=None                       # not a picture we can read
    return out

def slots(path, read):
    """one row per material slot that a node actually draws"""
    g,blob=parse(read(path)); mats=g.get('materials',[])
    used=collections.OrderedDict()
    for node in g.get('nodes',[]):
        if 'mesh' not in node: continue
        for p in g['meshes'][node['mesh']]['primitives']:
            used.setdefault(p.get('material'),[]).append(p)
    out=[]
    for index,prims in sorted(used.items(),key=lambda kv: -1 if kv[0] is None else kv[0]):
        m=mats[index] if index is not None else {}
        pbr=m.get('pbrMetallicRoughness',{}); tex=textures_of(m,g,blob,path,read)
        attrs=[p.get('attributes',{}) for p in prims]
        uvs=sorted({t['texCoord'] for t in tex.values()})
        nouv=[k for k in uvs if not all(f'TEXCOORD_{k}' in a for a in attrs)]
        flat=[k for k in uvs if k not in nouv and not all(uv_usable(g,blob,a[f'TEXCOORD_{k}']) for a in attrs)]
        look={'base':[round(x,4) for x in pbr.get('baseColorFactor',[1,1,1,1])],
              'metallic':round(pbr.get('metallicFactor',1),4),'roughness':round(pbr.get('roughnessFactor',1),4),
              'emissive':[round(x,4) for x in m.get('emissiveFactor',[0,0,0])],
              'alpha':m.get('alphaMode','OPAQUE'),'cutoff':m.get('alphaCutoff',0.5),'double':m.get('doubleSided',False),
              'ext':m.get('extensions',{}),
              'tex':{k:[t['sha'],t['texCoord'],t['transform'],t['sampler'],t['scale']] for k,t in tex.items()},
              'vcolor':all('COLOR_0' in a for a in attrs),'nouv':nouv,'flatuv':flat}
        out.append({'file':path,'index':index,'name':m.get('name',''),
                    'sig':sha(json.dumps(look,sort_keys=True).encode())[:24],
                    'look':look,'tex':tex,'claimed':(m.get('extras') or {}).get('surface_id')})
    return out

class Policy:
    def __init__(self, registry, reviews, read):
        self.surfaces={s['surface_id']:s for s in registry['surfaces']}
        self.reviews={}
        for r in reviews['reviews']:
            key=(r.get('material'),r.get('signature'))
            if key in self.reviews: raise ValueError(f'two review records for {key}')
            self.reviews[key]=r
        self.hashes={}                              # image hash -> {(surface, role)}
        for i,s in self.surfaces.items():
            for f,role in s.get('textures',{}).items():
                d=read(f)
                if d is None: raise ValueError(f'registry: {i} names a missing file {f}')
                self.hashes.setdefault(sha(d),set()).add((i,role))

    def defects(self, row):
        """faults that need no judgement, approved or not"""
        tex=row['tex']; missing=[]; wrong=[]
        for slot,t in tex.items():
            if not t['sha']: missing.append(f'{slot} 圖檔讀不到')
        if row['look']['nouv']: missing.append('有貼圖但缺 UV')
        if row['look']['flatuv']: wrong.append('有部件的 UV 全部落在同一點，貼圖只取到一個像素')
        bc=tex.get('baseColor',{}).get('sha')
        for slot in ('normal','metallicRoughness','occlusion'):
            t=tex.get(slot)
            if not t or not t['sha']: continue
            if t['sha']==bc: wrong.append(f'{slot} 與 baseColor 是同一張圖')
            if slot!='occlusion' and t['channels'] in (1,2): wrong.append(f'{slot} 是灰階圖，通道不足')
        want={'baseColor':'baseColor','normal':'normal','metallicRoughness':'orm','occlusion':'orm'}
        for slot,t in tex.items():
            roles={r for _,r in self.hashes.get(t['sha'],())}
            if roles and slot in want and want[slot] not in roles: wrong.append(f'{slot} 用了 {"/".join(sorted(roles))} 圖（通道／色彩空間錯）')
        return missing,wrong

    def judge(self, row):
        """(status, reason)"""
        missing,wrong=self.defects(row)
        r=self.reviews.get((row['name'],row['sig']))
        if row['claimed'] and row['claimed'] not in self.surfaces: wrong.append(f'未知的 surface_id {row["claimed"]}')
        if r is None or row['index'] is None:
            if wrong: return 'REVIEW','; '.join(wrong+missing)
            if missing: return 'MISSING','; '.join(missing)
            return 'UNCLASSIFIED','沒有審查紀錄'
        if not all(str(r.get(k,'')).strip() for k in ('reviewer','date','reason','evidence')):
            return 'REVIEW','審查紀錄缺 reviewer/date/reason/evidence'
        if not r['evidence'].startswith('https://github.com/'): return 'REVIEW','evidence 要是 GitHub 上的審查連結'
        why=r['reason'].strip()
        if len(why)<10 or (WEAK.search(why) and len(WEAK.sub('',why).strip())<20): return 'REVIEW','理由不是具體的技術理由'
        s=self.surfaces.get(r.get('surface_id'))
        if s is None: return 'REVIEW','審查紀錄的 surface_id 不在 registry'
        if row['claimed'] and row['claimed']!=r['surface_id']: wrong.append('GLB 寫的 surface_id 與審查紀錄不同')
        mode=r.get('mode')
        if mode not in s['modes']: return 'REVIEW',f'{r["surface_id"]} 不允許 {mode}'
        tex=row['tex']; look=row['look']
        for slot,t in tex.items():
            owners={i for i,_ in self.hashes.get(t['sha'],())}
            if owners and r['surface_id'] not in owners: wrong.append(f'{slot} 是 {"/".join(sorted(owners))} 的貼圖')
        if wrong: return 'REVIEW','; '.join(wrong+missing)
        if missing: return 'MISSING','; '.join(missing)
        declared=r.get('factors',{})
        physical=declared.get('metallic')==look['metallic'] and declared.get('roughness')==look['roughness']
        if mode=='textured_pbr':
            if 'baseColor' not in tex: return 'MISSING','沒有 baseColor 貼圖'
            if s['requires']['normal'] and 'normal' not in tex: return 'MISSING','沒有 normal'
            if 'metallicRoughness' not in tex and not physical: return 'MISSING','沒有 metallicRoughness 圖，紀錄也沒寫明實際常數'
            own={f for f,role in s['textures'].items() if role=='baseColor'}
            if own and not any(i==r['surface_id'] and role=='baseColor' for i,role in self.hashes.get(tex['baseColor']['sha'],())):
                return 'REVIEW','baseColor 不是這個共用表面的圖（自己的 atlas 請用 *_atlas）'
            return 'PASS',why
        if mode=='factor_only_pbr':
            if tex: return 'REVIEW','factor-only 卻引用了貼圖'
            if not physical: return 'REVIEW','紀錄的 metallic/roughness 與實際值不同'
            return 'EXEMPT_FACTOR',why
        if mode=='special_render':
            kind=r.get('special')
            fits={'unlit':'KHR_materials_unlit' in look['ext'],
                  'emissive':any(look['emissive']) or 'emissive' in tex,
                  'billboard':look['alpha'] in ('MASK','BLEND'),
                  'far_lod':row['file'].endswith('_far.glb')}
            if kind not in SPECIAL or not fits[kind]: return 'REVIEW',f'不符合 special 類型 {kind} 的條件'
            return 'EXEMPT_SPECIAL',why
        return 'REVIEW',f'未知 mode {mode}'

def rows_of(path, read, policy):
    out=slots(path,read)
    for r in out: r['status'],r['reason']=policy.judge(r)
    return out

def glbs(root):
    return sorted(p for p in budget.assets(root) if p.lower().endswith('.glb'))

def load_policy(read, config_read=None):
    reg,rev=((config_read or read)(f) for f in CONFIG)
    return Policy(json.loads(reg), json.loads(rev) if rev else {'reviews':[]}, read)

def git(root,*a):
    return subprocess.run(['git','-C',root,*a],capture_output=True,check=True).stdout

def gate(root, base):
    """(failures, checked files). Approvals come from BASE, so a change cannot approve itself."""
    disk=budget.disk(root); old=budget.commit(root,base)
    git(root,'cat-file','-e',base+'^{commit}')
    changed={}
    for line in git(root,'diff','--no-renames','--name-status','-z',base).decode().split('\0'):
        if not line: continue
        if len(line)==1: status=line
        else: changed[line]=status
    for p in git(root,'ls-files','--others','--exclude-standard','-z').decode().split('\0'):
        if p: changed[p]='A'
    old_config=old if old(CONFIG[0]) is not None else disk
    reviews=old(CONFIG[1])
    policy=Policy(json.loads(old_config(CONFIG[0])), json.loads(reviews) if reviews else {'reviews':[]}, disk)
    head_policy=load_policy(disk)                  # also rejects a broken registry or duplicate records
    before_policy=Policy(json.loads(old_config(CONFIG[0])), json.loads(reviews) if reviews else {'reviews':[]}, old) if reviews else policy
    gone={}                                        # identical bytes under a new path are a move, not a new model
    for p,s in changed.items():
        if s=='D' and p.lower().endswith('.glb'): gone[sha(old(p))]=p
    fails=[]; checked=0
    if any(c in changed and old(c) is not None for c in CONFIG) and any(p.lower().endswith('.glb') for p,s in changed.items() if s!='D'):
        fails.append('審查／registry 的修改不能和 GLB 放在同一個 PR（需先單獨審查合併）')
    for path in glbs(root):
        try:
            head=slots(path,disk)
            uris=deps(path,disk)
            if path not in changed and not any(u in changed for u in uris): continue
            checked+=1
            was=path if old(path) is not None else gone.get(sha(disk(path)))
            before=rows_of(was,old,before_policy) if was else []
        except Exception as e:
            fails.append(f'{path}: 讀不出來（{type(e).__name__}: {e}）'); continue
        # a bad slot is tolerated only if the same untouched material was already bad in this file (counted, so splitting adds one)
        debt=collections.Counter(r['sig'] for r in before if r['status'] not in OK)
        for r in head:
            r['status'],r['reason']=policy.judge(r)
            if r['status'] in OK: continue
            if debt[r['sig']]>0: debt[r['sig']]-=1; continue
            fails.append(f'{path} [{r["index"]}] {r["name"] or "(無名)"} {r["sig"]}: {r["status"]} {r["reason"]}')
    return fails,checked

def deps(path, read):
    g,_=parse(read(path))
    out={posixpath.normpath(posixpath.join(posixpath.dirname(path),unquote(i['uri'])))
         for i in g.get('images',[]) if i.get('uri') and not i['uri'].startswith('data:')}
    return out|{p[6:] for p in out if p.startswith('phone/')}

def scan(root):
    disk=budget.disk(root); policy=load_policy(disk); rows=[]; errors=[]
    for path in glbs(root):
        try:
            got=rows_of(path,disk,policy)
            rows+=got or [{'file':path,'index':None,'name':'','sig':'','status':'NO_MESH','reason':'','tex':{},'look':{}}]
        except Exception as e: errors.append(f'{path}: {type(e).__name__}: {e}')
    return rows,errors

def report(root, out):
    rows,errors=scan(root); os.makedirs(out,exist_ok=True)
    safe=lambda s: "'"+s if s[:1] in '=+-@' else s       # spreadsheet formula injection
    with open(os.path.join(out,'slots.csv'),'w',newline='',encoding='utf-8') as f:
        w=csv.writer(f,lineterminator='\n'); w.writerow(['file','slot','material','signature','status','textures','reason'])
        for r in rows: w.writerow([r['file'],'' if r['index'] is None else r['index'],safe(r['name']),r['sig'],r['status'],'+'.join(k for k in TEXSLOTS if k in r['tex']),r['reason']])
    count=collections.Counter(r['status'] for r in rows)
    real=[r for r in rows if r['status']!='NO_MESH']
    nobc=[r for r in real if 'baseColor' not in r['tex']]
    lines=['# PBR 全庫 dry-run','',f'- GLB：{len({r["file"] for r in rows})+len(errors)}',f'- 實際繪製的材質槽：{len(real)}',
           f'- 沒有 baseColor 貼圖的槽：{len(nobc)}（分布在 {len({r["file"] for r in nobc})} 個 GLB；只是事實，不等於違規）',
           f'- 讀取失敗：{len(errors)}','','| 狀態 | 代碼 | 材質槽／檔 | GLB 數 |','|---|---|---:|---:|']
    for k,v in STATUSES.items(): lines.append(f'| {v} | {k} | {count[k]} | {len({r["file"] for r in rows if r["status"]==k})} |')
    for k in ('MISSING','REVIEW','UNCLASSIFIED','NO_MESH'):
        ex=[r for r in rows if r['status']==k][:5]
        if ex: lines+=['',f'## {k} 範例']+[f'- `{r["file"]}` {r["name"]}：{r["reason"]}' for r in ex]
    if errors: lines+=['','## 讀取失敗']+[f'- {e}' for e in errors]
    with open(os.path.join(out,'summary.md'),'w',encoding='utf-8') as f: f.write('\n'.join(lines)+'\n')
    print('\n'.join(lines)); return 1 if errors else 0

def main(argv=None):
    ap=argparse.ArgumentParser(prog='pbr_gate.py'); m=ap.add_mutually_exclusive_group(required=True)
    m.add_argument('--report'); m.add_argument('--gate',action='store_true'); m.add_argument('--show')
    ap.add_argument('--root',default=ROOT); ap.add_argument('--base',default=os.environ.get('BASE','')); ap.add_argument('--dry-run',action='store_true')
    a=ap.parse_args(argv)
    if a.report: return report(a.root,a.report)
    if a.show:
        disk=budget.disk(a.root)
        for r in rows_of(a.show,disk,load_policy(disk)):
            print(json.dumps({'material':r['name'],'signature':r['sig'],'status':r['status'],'reason':r['reason'],
                              'metallic':r['look']['metallic'],'roughness':r['look']['roughness']},ensure_ascii=False))
        return 0
    try:
        if not a.base.strip('0'): raise ValueError('沒有 BASE，無法比較')
        fails,checked=gate(a.root,a.base)
    except Exception as e: fails,checked=[f'gate 無法執行：{type(e).__name__}: {e}'],0
    print('\n'.join(fails) if fails else 'pbr ok', f'\n檢查 {checked} 個 GLB，{len(fails)} 項不合格', '（dry-run，不擋）' if a.dry_run else '')
    return 0 if a.dry_run or not fails else 1

if __name__=='__main__': sys.exit(main())
