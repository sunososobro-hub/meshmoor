"""Produce A2-1 / A2-2 candidates under a fresh output directory, never edit sources."""
import argparse
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
import re
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
from collections import Counter

from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import bake
import material_optimizer as a2

# Cross-node batching is restricted to static decorative objects whose batches
# were reviewed. Do not infer safety solely from material compatibility.
STATIC = {f'styles/taiwan/lowpoly/{category}/{name}.glb'
          for category,names in {
              'nature': {'cherry_tree','court_tree','pine','tree_round','flower_pot_shop'},
              'temple': {'dragon_column'}, 'figures': {'moai'}, 'outdoor': {'railing'},
              'buildings': {'pavilion'},
          }.items() for name in names}
ACTIVE = {'store_front_plum','fast_food_shop','gas_station','breakfast_shop','coffee_shop',
          'drink_shop','hot_pot_eatery','retail_shop','banyan','broadleaf',
          'flower_pot_street','tetrapod'}
INTERACTIVE = {'characters','anims','animals','apparitions','athletes','crowd','weapons',
               'vehicles','siege','headwear','handheld','sports_gear','doors','machines',
               'fittings','festival','lighting','props','interiors','furniture','house_parts'}
SAFE_EXT = {'KHR_texture_transform','KHR_mesh_quantization'}
LOD = re.compile(r'_(?:mid|far|lod[0-9]+)$',re.I)

def digest(blob):
    return sha256(blob).hexdigest()

def image_pixels(blob):
    with Image.open(BytesIO(blob)) as im:
        im.load()
        return im.size,im.mode,digest(im.tobytes())

def view_data(g,b,i):
    v=g['bufferViews'][i]
    start=v.get('byteOffset',0)
    return b[start:start+v['byteLength']]

def measure(g,b,size):
    ps=[p for m in g.get('meshes',[]) for p in m.get('primitives',[])]
    va=g.get('accessors',[])
    views={va[i]['bufferView'] for p in ps for i in [*p['attributes'].values(), *([p['indices']] if 'indices' in p else [])] if 'bufferView'in va[i]}
    return dict(file_bytes=size,draws=sum(len(g['meshes'][n['mesh']]['primitives']) for n in g.get('nodes',[]) if 'mesh'in n),
                triangles=sum((va[p.get('indices',p['attributes']['POSITION'])]['count']//3) for p in ps if p.get('mode',4)==4),
                geometry_bytes=sum(g['bufferViews'][i]['byteLength'] for i in views),
                image_bytes=sum(g['bufferViews'][i['bufferView']]['byteLength'] for i in g.get('images',[]) if 'bufferView'in i),
                materials=len(g.get('materials',[])))

def strip_layout(g):
    g=deepcopy(g)
    for v in g.get('bufferViews',[]):
        v.pop('byteOffset',None);v.pop('byteLength',None)
    for b in g['buffers']:b.pop('byteLength',None)
    return g

def png_glb(src, dest, g,b):
    if len(g.get('buffers',[]))!=1 or 'uri'in g['buffers'][0] or set(g.get('extensionsUsed',[])+g.get('extensionsRequired',[]))-SAFE_EXT:
        return False
    if any('sparse'in a for a in g.get('accessors',[])):return False
    used={a.get('bufferView') for a in g.get('accessors',[])}
    added={}
    for i in {im['bufferView'] for im in g.get('images',[]) if im.get('mimeType')=='image/png' and 'bufferView'in im} - used:
        raw=view_data(g,b,i); packed=a2.png_pack(raw)
        if len(packed)<len(raw):
            assert image_pixels(raw)==image_pixels(packed)
            added[i]=packed
    if not added:return False
    data=a2.pack(deepcopy(g),b,added,False)
    if len(data)>=src.stat().st_size:return False
    dest.parent.mkdir(parents=True,exist_ok=True); dest.write_bytes(data)
    h,c=bake.parse(dest)
    assert strip_layout(g)==strip_layout(h)
    for i,_ in enumerate(g['bufferViews']):
        orig,new=view_data(g,b,i),view_data(h,c,i)
        assert (image_pixels(orig)==image_pixels(new)) if i in added else (orig==new)
    return True

def verify_batches(g,b,h,c,groups):
    """Verify each reviewed single-primitive static leaf, including untouched nodes.
    Compare expanded indexed corner attributes in triangle order, material
    parameters, and the exact intended tint / normal quantization.
    """
    assert len(g['nodes'])==len(h['nodes'])
    by_target={v['target']:[s['node'] for s in v['sources']] for v in groups}
    covered={n for ns in by_target.values() for n in ns}
    def prim(doc,idx):
        return doc['meshes'][doc['nodes'][idx]['mesh']]['primitives']
    def attrs(doc,buf,p):
        vs={k:bake.read_acc(doc,buf,i)[0] for k,i in p['attributes'].items()}
        ids=[v[0] for v in bake.read_acc(doc,buf,p['indices'])[0]]
        return vs,ids
    def mat(doc,p):
        return deepcopy(doc['materials'][p['material']])
    def params(doc,p,merge):
        m=mat(doc,p)
        if merge:
            m.pop('name',None)
            m.setdefault('pbrMetallicRoughness',{}).pop('baseColorFactor',None)
        return m
    def corners(doc,buf,p,merge,expected):
        vs,ids=attrs(doc,buf,p)
        if merge and expected:
            tint=tuple(round(x*65535) for x in mat(doc,p).get('pbrMetallicRoughness',{}).get('baseColorFactor',[1]*4))
            assert 'COLOR_0' not in vs
            vs['COLOR_0']=[tint]*len(vs['POSITION'])
            vs['NORMAL']=[tuple(round(max(-127,min(127,x*127))) for x in n) for n in vs['NORMAL']]
        keys=sorted(vs)
        return keys,[tuple(tuple(vs[k][idx]) for k in keys) for idx in ids]
    for i,(n,m) in enumerate(zip(g['nodes'],h['nodes'])):
        assert {k:v for k,v in n.items() if k!='mesh'}=={k:v for k,v in m.items() if k!='mesh'}
        if i in by_target:
            source=[]
            for j in by_target[i]:
                pp=prim(g,j);assert len(pp)==1;source+=pp
            pp=prim(h,i);assert len(pp)==1
            q=pp[0]
            merge=len({p['material'] for p in source})>1
            all_corners=[]
            for p in source:
                ks,vs=corners(g,b,p,merge,True)
                assert ks==sorted(q['attributes'])
                assert params(g,p,merge)==params(h,q,merge)
                all_corners.extend(vs)
            _,actual=corners(h,c,q,merge,False)
            assert actual==all_corners
            if merge:
                for key,component in [('COLOR_0',5123),('NORMAL',5120)]:
                    acc=h['accessors'][q['attributes'][key]]
                    assert acc['componentType']==component and acc['normalized']
        elif i in covered:
            assert 'mesh' not in m
        elif 'mesh' in n:
            old,new=prim(g,i),prim(h,i)
            assert len(old)==len(new)
            for p,q in zip(old,new):
                assert mat(g,p)==mat(h,q)
                assert corners(g,b,p,False,False)==corners(h,c,q,False,False)
        else:assert 'mesh' not in m


def row(task):
    path,out=task
    p=Path(path); dest=Path(out)/'assets'/p
    r={'source_sha256':digest(p.read_bytes()),'status':'original','stage':'none'}
    try:
        if p.suffix.lower()=='.png':
            raw=p.read_bytes();r['before']={'file_bytes':len(raw)};r['after']=r['before']
            if 'characters' in p.parts:return path,dict(r,reason='interactive texture')
            new=a2.png_pack(raw)
            if len(new)<len(raw):
                assert image_pixels(raw)==image_pixels(new)
                dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(new)
                r.update(status='candidate',stage='A2-1',after={'file_bytes':len(new)},output_sha256=digest(new),validation='exact PNG pixels')
            else:r['reason']='no smaller PNG'
            return path,r
        g,b=bake.parse(p)
        before=measure(g,b,p.stat().st_size)
        r.update(before=before,after=before)
        if LOD.search(p.stem):return path,dict(r,reason='existing LOD')
        if p.stem in ACTIVE:return path,dict(r,reason='open refine PR')
        if (p.parts[3] in INTERACTIVE or g.get('animations') or g.get('skins') or
            any('skin'in n for n in g.get('nodes',[])) or any('targets'in q for m in g.get('meshes',[]) for q in m['primitives'])):
            return path,dict(r,reason='interactive or animated')
        has_png=png_glb(p,dest,g,b)
        if has_png:
            stage1=Path(out)/'a2-1'/p
            stage1.parent.mkdir(parents=True,exist_ok=True);stage1.write_bytes(dest.read_bytes())
            h,c=bake.parse(dest)
            r.update(status='candidate',stage='A2-1',phase1=measure(h,c,dest.stat().st_size),
                     validation='identical JSON except layout; non-PNG bytes and decoded PNG pixels exact')
        # Run the shared algorithm only for reviewed fixed decor, never on movable components.
        if path in STATIC:
            opt=Path(out)/'a2-2'/p
            info=a2.process(p,opt,True)
            if info['status']=='candidate' and info['after']['primitives']<info['before']['primitives']:
                assert bake.tri_positions(p)==bake.tri_positions(opt)
                h,c=bake.parse(opt)
                verify_batches(g,b,h,c,info['batches'])
                for im,jm in zip(g.get('images',[]),h.get('images',[])):
                    if im.get('mimeType')=='image/png':
                        assert image_pixels(view_data(g,b,im['bufferView']))==image_pixels(view_data(h,c,jm['bufferView']))
                    else:
                        assert view_data(g,b,im['bufferView'])==view_data(h,c,jm['bufferView'])
                if has_png and opt.stat().st_size>dest.stat().st_size:
                    r['stage2_reason']='larger than A2-1 candidate'
                else:
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    dest.write_bytes(opt.read_bytes())
                    r.update(status='candidate',stage='A2-2',batches=info['batches'],
                             validation='triangle positions, ordered corners, UV, material parameters and textures verified; tint and normals quantized as specified')
        if r['status']=='candidate':
            h,c=bake.parse(dest);after=measure(h,c,dest.stat().st_size)
            assert before['triangles']==after['triangles'] and after['file_bytes']<before['file_bytes']
            assert all(after[k]<=before[k] for k in before)
            r.update(after=after,output_sha256=digest(dest.read_bytes()))
        else:r['reason']='no smaller PNG or reviewed compatible material batch'
        return path,r
    except Exception as e:
        dest.unlink(missing_ok=True)
        return path,dict(r,status='rejected',stage='none',after=r.get('before',{}),reason=type(e).__name__+': '+str(e))

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',required=True,type=Path);cli.add_argument('--workers',type=int,default=4)
    args=cli.parse_args();args.out.mkdir(parents=True,exist_ok=False)
    inputs=sorted(str(p) for root in ('styles','base') for p in Path(root).rglob('*') if p.suffix.lower() in {'.glb','.png'})
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows=dict(pool.map(row,[(p,str(args.out)) for p in inputs],chunksize=8))
    (args.out/'report.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n')
    from collections import Counter
    print(Counter((r['status'],r['stage']) for r in rows.values()),flush=True)
    print(Counter(r.get('reason') for r in rows.values()),flush=True)

if __name__=='__main__':main()
