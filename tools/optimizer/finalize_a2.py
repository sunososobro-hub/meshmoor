"""A2 admission bake. Quantize normals/color with glTF alignment, preserving UV, indices and all other data."""
import argparse
from hashlib import sha256
from pathlib import Path
import json, os, struct, sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import bake
from optimizer.batch_a2 import measure, view_data

QUANT='KHR_mesh_quantization'

def bake_aligned(src,dst):
    g,b=bake.parse(src)
    if (len(g['buffers'])!=1 or 'uri' in g['buffers'][0] or g.get('animations') or g.get('skins')
        or set(g.get('extensionsUsed',[])+g.get('extensionsRequired',[])) - {QUANT,'KHR_texture_transform'}
        or any('sparse' in a for a in g['accessors'])):
        raise ValueError('unsupported input')
    uses={}
    for m in g['meshes']:
        for p in m['primitives']:
            if 'targets' in p:raise ValueError('morph targets')
            for k,i in p['attributes'].items():uses.setdefault(i,set()).add(k)
            if 'indices' in p:uses.setdefault(p['indices'],set()).add('INDICES')
    added={};remove=set()
    for i,kinds in sorted(uses.items()):
        if not kinds & {'NORMAL','COLOR_0'}:continue
        if len(kinds)!=1:raise ValueError('shared incompatible semantic')
        k=next(iter(kinds));a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
        c=a['componentType'];n=bake.NC[a['type']]
        if k=='NORMAL':
            if n!=3 or c not in (5126,5120,5122):raise ValueError('normal format')
            for label in ('extensionsUsed','extensionsRequired'):
                if QUANT not in g.setdefault(label,[]):g[label].append(QUANT)
        elif n not in (3,4) or c not in (5126,5121,5123):raise ValueError('color format')
        if c!=5126 and not a.get('normalized',False):raise ValueError('normalization required')
        stride=v.get('byteStride',struct.calcsize(bake.CT[c])*n)
        if c!=5126 and stride%4==0 and (v.get('byteOffset',0)+a.get('byteOffset',0))%4==0:continue
        vals,_=bake.read_acc(g,b,i)
        if c==5126:
            if k=='NORMAL':
                if any(abs(sum(x*x for x in row)-1)>0.003 for row in vals):raise ValueError('non-unit normals')
                vals=[tuple(round(max(-127,min(127,x*127))) for x in row) for row in vals];c=5120
            else:
                if any(not 0<=x<=1 for row in vals for x in row):raise ValueError('color range')
                vals=[tuple(round(x*255) for x in row) for row in vals];c=5121
        sz=n*struct.calcsize(bake.CT[c]);stride=(sz+3)//4*4
        raw=b''.join(struct.pack('<'+bake.CT[c]*n,*row)+bytes(stride-sz) for row in vals)
        remove.add(a['bufferView']);j=len(g['bufferViews']);added[j]=raw
        g['bufferViews'].append({'buffer':0,'byteLength':len(raw),'byteStride':stride,'target':34962})
        a.update(bufferView=j,componentType=c,normalized=True);a.pop('byteOffset',None)
        for key,fn in [('min',min),('max',max)]:
            if key in a:a[key]=[fn(row[d] for row in vals) for d in range(n)]
    refs=[a for a in g['accessors']+g.get('images',[]) if 'bufferView'in a]
    used={a['bufferView'] for a in refs};out=bytearray();new=[];remap={}
    for i,v in enumerate(g['bufferViews']):
        if i in remove and i not in used:continue
        raw=added[i] if i in added else view_data(g,b,i)
        out.extend(bytes(-len(out)%4));remap[i]=len(new)
        new.append(dict(v,byteOffset=len(out),byteLength=len(raw)));out.extend(raw)
    for a in refs:a['bufferView']=remap[a['bufferView']]
    g['bufferViews']=new;g['buffers'][0]['byteLength']=len(out)
    Path(dst).write_bytes(bake.encode(g,out))
    return len(added)

def verify(src,dst):
    g,b=bake.parse(src);h,c=bake.parse(dst)
    for k in ('nodes','meshes','materials','scenes','textures','samplers'):
        assert g.get(k)==h.get(k),k
    assert len(g.get('images',[]))==len(h.get('images',[]))
    for a,v in zip(g.get('images',[]),h.get('images',[])):
        assert {k:x for k,x in a.items() if k!='bufferView'}=={k:x for k,x in v.items() if k!='bufferView'}
        assert view_data(g,b,a['bufferView'])==view_data(h,c,v['bufferView'])
    for m in g['meshes']:
        for p in m['primitives']:
            for k,i in p['attributes'].items():
                old,a=bake.read_acc(g,b,i);val,z=bake.read_acc(h,c,i)
                if a['componentType']==5126 and k in ('NORMAL','COLOR_0'):
                    mx=127 if k=='NORMAL' else 255
                    assert val==[tuple(round(x*mx) for x in row) for row in old]
                    assert z['componentType']==(5120 if k=='NORMAL' else 5121) and z['normalized']
                else:
                    assert old==val and a['componentType']==z['componentType'] and a.get('normalized',False)==z.get('normalized',False)
                if k in ('NORMAL','COLOR_0'):
                    assert z['componentType']!=5126
                    v=h['bufferViews'][z['bufferView']]
                    assert v.get('byteStride',bake.NC[z['type']]*struct.calcsize(bake.CT[z['componentType']]))%4==0
            assert bake.read_acc(g,b,p['indices'])[0]==bake.read_acc(h,c,p['indices'])[0]
    assert bake.tri_positions(src)==bake.tri_positions(dst)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('candidate',type=Path);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    args.out.mkdir(parents=True,exist_ok=False);rows=json.loads((args.candidate/'report.json').read_text());result={}
    for p,r in rows.items():
        if r['status']!='candidate' or not p.endswith('.glb'):continue
        src=args.candidate/'assets'/p;dst=args.out/'assets'/p;dst.parent.mkdir(parents=True,exist_ok=True)
        try:
            assert sha256(src.read_bytes()).hexdigest()==r['output_sha256']
            assert sha256(Path(p).read_bytes()).hexdigest()==r['source_sha256']
            changed=bake_aligned(src,dst);verify(src,dst)
            g,b=bake.parse(dst);m=measure(g,b,dst.stat().st_size)
            assert m['file_bytes']<r['before']['file_bytes'],'file budget'
            assert all(m[k]<=r['before'][k] for k in m),'resource budget'
            assert m['triangles']==r['before']['triangles']
            result[p]={**r,'after':m,'output_sha256':sha256(dst.read_bytes()).hexdigest(),
                       'admission':'aligned bake verified','packed_accessors':changed}
        except Exception as e:
            dst.unlink(missing_ok=True);result[p]={**r,'status':'rejected','after':r['before'],'admission':str(e)}
        print(result[p]['status'],p,result[p]['admission'],flush=True)
    (args.out/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
