#!/usr/bin/env python3
"""Gate: wired GLBs must be baked (no float COLOR_0/NORMAL), and a config with "info" must name every model and sound. Usage: tools/check.py --config games/tiecuo/config.json
--budget: assets must not grow past tools/budget.json (docs/budget.md), no steering wheel may face the wrong way (tools/steering.py), and a cockpit must have its sockets (tools/sockets.py)."""
import argparse, json, os, struct, sys
ap=argparse.ArgumentParser(); m=ap.add_mutually_exclusive_group(required=True); m.add_argument('--config'); m.add_argument('--budget',action='store_true',help='size gate, see docs/budget.md'); a,rest=ap.parse_known_args()
if a.budget:
    import budget, sockets, steering; sys.exit(budget.main(rest) or (0 if rest else max(steering.main(), min(1, sockets.check_cockpits()))))
if rest: ap.error(f'unknown {rest}')
cfg=json.load(open(a.config)); bad=[]
# names and groups for the gallery: one line in "info" for every model, and every sound complete
if 'info' in cfg:
    bad+=[f'{k} has no info' for k in cfg['models'] if k not in cfg['info']]
    bad+=[f'{k} info without a model' for k in cfg['info'] if k not in cfg['models']]
    for k,v in [*cfg['info'].items(),*cfg.get('sounds',{}).items()]:
        if not all(v.get(f) for f in ('zh','group','sub')): bad.append(f'{k} needs zh, group and sub')
        elif v['group'] not in cfg['groups']: bad.append(f'{k} group {v["group"]} is not in "groups"')
    bad+=[f'{k} sound file is missing' for k,v in cfg.get('sounds',{}).items() if not os.path.isfile(v.get('file',''))]
# textures, pictures and fonts (tiecuo #467): "at" says the file is not in this library (art bucket, game site, web)
for k,v in cfg.get('assets',{}).items():
    if not all(v.get(f) for f in ('file','zh','group','sub')): bad.append(f'{k} needs file, zh, group and sub')
    elif v['group'] not in cfg['groups']: bad.append(f'{k} group {v["group"]} is not in "groups"')
    elif 'at' not in v and not os.path.isfile(v['file']): bad.append(f'{k} file is missing')
for key,path in cfg['models'].items():
    if not path.endswith('.glb') or not os.path.exists(path): continue
    d=open(path,'rb').read(20)
    ln=struct.unpack('<I',d[12:16])[0]
    g=json.loads(open(path,'rb').read()[20:20+ln])
    for mesh in g.get('meshes',[]):
        for p in mesh['primitives']:
            for attr in ('COLOR_0','NORMAL'):
                if attr in p['attributes']:
                    ct=g['accessors'][p['attributes'][attr]]['componentType']
                    if ct==5126: bad.append(f'{key} {attr} float')
print('\n'.join(bad) if bad else 'all baked')
sys.exit(1 if bad else 0)
