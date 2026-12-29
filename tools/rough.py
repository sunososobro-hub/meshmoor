#!/usr/bin/env python3
"""Floor roughnessFactor at 0.65 (kill plastic shine), keep glass/mirror/chrome."""
import argparse, json, os, struct
ap=argparse.ArgumentParser(); ap.add_argument('--config',required=True); a=ap.parse_args()
cfg=json.load(open(a.config)); changed=0
for path in cfg['models'].values():
    if not path.endswith('.glb') or not os.path.exists(path): continue
    d=open(path,'rb').read(); ln=struct.unpack('<I',d[12:16])[0]; g=json.loads(d[20:20+ln])
    hit=False
    for m in g.get('materials',[]):
        name=(m.get('name') or '').lower()
        if any(k in name for k in ('glass','mirror','chrome','water')): continue
        pbr=m.setdefault('pbrMetallicRoughness',{})
        if pbr.get('roughnessFactor',1) < 0.65:
            pbr['roughnessFactor']=0.65; hit=True
    if not hit: continue
    rest=d[20+ln:]; js=json.dumps(g,separators=(',',':')).encode(); js+=b' '*((4-len(js)%4)%4)
    open(path,'wb').write(b'glTF'+struct.pack('<II',2,12+8+len(js)+len(rest))+struct.pack('<I',len(js))+b'JSON'+js+rest)
    changed+=1
print(changed,'files roughened')
