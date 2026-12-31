#!/usr/bin/env python3
"""Generate near, _mid and _far GLBs offline in a separate directory.
Usage: python3 tools/lod.py --out ../trial --simplifier <local module> <GLB or folder> ...
See docs/mesh-optimizer-lod.md for the static GLB restrictions.

Legacy in-place game config mode:

Usage: python3 tools/lod.py --config games/tiecuo/config.json [--min-tris 8000]
Mid = 37% tris (error cap 0.02), far = 11% tris (error cap 0.05),
via gltfpack (npx). Skips survivor_man_mid (generator-made, hero.py).
"""
from pathlib import Path
import argparse, json, os, shutil, struct, subprocess, sys

def tris(path):
    d = open(path, 'rb').read()
    ln = struct.unpack('<I', d[12:16])[0]
    g = json.loads(d[20:20+ln])
    return sum((g['accessors'][p['indices']]['count'] if 'indices' in p
                else g['accessors'][p['attributes']['POSITION']]['count']) // 3
               for m in g.get('meshes', []) for p in m['primitives'])

def main():
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--config')
    mode.add_argument('--out', type=Path, help='offline LOD output in a new directory')
    ap.add_argument('--simplifier', type=Path, help='local meshopt_simplifier.module.js')
    ap.add_argument('inputs', type=Path, nargs='*')
    ap.add_argument('--min-tris', type=int, help='legacy --config only (default 8000)')
    a = ap.parse_args()
    if a.out:
        if not a.simplifier or not a.inputs:
            ap.error('--out requires --simplifier and source GLBs or directories')
        if a.min_tris is not None:
            ap.error('--min-tris is for --config only')
        from optimizer.levels import batch
        sys.exit(batch(a.out, a.inputs, a.simplifier))
    if a.simplifier or a.inputs:
        ap.error('use --out for offline batch processing')
    cfg = json.load(open(a.config))
    made = 0
    for key, path in cfg['models'].items():
        if not path.endswith('.glb') or not os.path.exists(path):
            continue
        t = tris(path)
        if t < (8000 if a.min_tris is None else a.min_tris):
            continue
        base = os.path.splitext(path)[0]
        for suf, ratio, se in (('_mid', '0.37', '0.02'), ('_far', '0.11', '0.05')):
            if key == 'survivor_man' and suf == '_mid':
                continue
            dst = base + suf + '.glb'
            subprocess.run([shutil.which('npx') or 'npx.cmd', '-y', 'gltfpack', '-i', path, '-o', dst,
                            '-si', ratio, '-se', se, '-noq', '-kn', '-km'],
                           check=True, capture_output=True)
            print(key, suf, t, '->', tris(dst), os.path.getsize(dst), 'B')
            made += 1
    print('made', made, 'files')

if __name__ == '__main__':
    main()
