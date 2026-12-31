#!/usr/bin/env python3
"""Refine the existing hinged door leaves; one vertex-coloured mesh, no texture.
From the repo root: python3 tools/buildings/townhouse/refine_doors.py; then tools/bake.py.
Hinge stays at x=0 on the floor. No stationary jamb or threshold is attached.
"""
from pathlib import Path
import json, struct
import numpy as np

OUT = Path(__file__).resolve().parents[3] / 'styles/taiwan/lowpoly/doors'

def srgb(c):
    c = np.clip(np.array(c, dtype=float) / 255, 0, 1)
    return tuple(np.rint(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4) * 255).astype(int))

class Leaf:
    def __init__(self):
        self.vertices, self.indices, self.lookup = [], [], {}

    def face(self, pts, colors, outward):
        pts = [np.array(p, dtype=float) for p in pts]
        normal = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        if np.dot(normal, outward) < 0:
            pts, colors, normal = pts[::-1], colors[::-1], -normal
        unit = normal / np.linalg.norm(normal)
        qn = tuple(np.rint(unit * 127).astype(int))
        ii = []
        for p, c in zip(pts, colors):
            key = (tuple(np.round(p, 6)), qn, (*srgb(c), 255))
            if key not in self.lookup:
                self.lookup[key] = len(self.vertices)
                self.vertices.append(key)
            ii.append(self.lookup[key])
        for i in range(1, len(ii) - 1):
            self.indices += [ii[0], ii[i], ii[i+1]]

    def save(self, name, old):
        p = np.array([v[0] for v in self.vertices], '<f4')
        n = np.array([v[1] for v in self.vertices], 'i1')
        c = np.array([v[2] for v in self.vertices], 'u1')
        idx = np.array(self.indices, '<u2')
        j = json.loads(json.dumps(old)); j['bufferViews'] = []
        a = []
        for i, b in enumerate((p.tobytes(), n.tobytes(), c.tobytes(), idx.tobytes())):
            j['bufferViews'].append({'buffer': 0, 'byteOffset': sum(map(len,a)), 'byteLength': len(b)})
            a.append(b + b'\0' * (-len(b) % 4))
        j['buffers'] = [{'byteLength': sum(map(len, a))}]
        j['accessors'][0].update(count=len(p), min=p.min(0).tolist(), max=p.max(0).tolist())
        j['accessors'][1]['count'] = j['accessors'][2]['count'] = len(p)
        j['accessors'][3]['count'] = len(idx)
        head = json.dumps(j, separators=(',', ':')).encode()
        head += b' ' * (-len(head) % 4)
        blob = b''.join(a)
        target = OUT / name
        target.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(head) + len(blob)) +
            struct.pack('<I4s', len(head), b'JSON') + head +
            struct.pack('<I4s', len(blob), b'BIN\0') + blob)
        print(target.name, len(idx)//3, 'tri', len(p), 'vertices', target.stat().st_size, 'bytes')

def build(name, steel):
    src = (OUT / name).read_bytes()
    old = json.loads(src[20:20+struct.unpack_from('<I', src, 12)[0]])
    lo, hi = old['accessors'][0]['min'], old['accessors'][0]['max']
    w = round(hi[0], 2); bottom = round(lo[1], 2); top = round(hi[1], 2)
    m = Leaf()
    # Vertical weathering and a little asymmetric patina. Colours are encoded
    # in linear RGBA8, not lighting baked into a new texture.
    def tone(p, base, off=0):
        t = (p[1]-bottom)/(top-bottom)
        lower = min(1., t*3.1)
        f = .72 + .28*lower + .045*(p[0]/w-.5)
        return np.array(base)*f+off
    def face(pts,base,normal,off=0):
        m.face(pts, [tone(p, base, off) for p in pts], normal)
    def rect(x0,y0,x1,y1,z):
        return [(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)]
    thickness = .038 if steel else .045
    border = .075 if steel else .135
    sill = .14 if steel else .22
    top_rail = .10 if steel else .16
    bevel = .018 if steel else .032
    rim = (91,103,100) if steel else (112,76,48)
    panel = (116,127,117) if steel else (139,95,59)
    slope = (67,79,76) if steel else (80,49,29)
    metal = (151,151,135) if steel else (164,139,91)
    root = (66,73,70) if steel else (80,72,53)

    # Outer side walls (8 tri), both faces are modelled as a continuous recess
    # with rails, not intersecting panels laid on a flat door.
    front, back = rect(0,bottom,w,top,thickness), rect(0,bottom,w,top,-thickness)
    for i,out in enumerate(((0,-1,0),(1,0,0),(0,1,0),(-1,0,0))):
        k=(i+1)%4
        face([back[i],back[k],front[k],front[i]],rim,out,-9 if i in (0,3) else -3)
    for sign in (1,-1):
        outer = rect(0,bottom,w,top,sign*thickness)
        edge = rect(border,bottom+sill,w-border,top-top_rail,sign*thickness)
        core = rect(border+bevel,bottom+sill+bevel,w-border-bevel,top-top_rail-bevel,sign*(thickness-.023))
        for i in range(4):
            k=(i+1)%4
            # bottom kick edge has mud/wear; top edge slightly bleached.
            face([outer[i],outer[k],edge[k],edge[i]],rim,(0,0,sign),[-8,-2,8,2][i])
            face([edge[i],edge[k],core[k],core[i]],slope,(0,0,sign),[-5,2,9,-3][i])
        face(core,panel,(0,0,sign))
        # The entire handle is a tapered solid with dark lock plate leading
        # into a brighter grip, same extents as the original hardware.
        x0,x1 = w-.168,w-.052
        h0,h1 = .91,1.115
        a=rect(x0,h0,x1,h1,sign*(thickness-.026))
        b=rect(w-.164,.98,w-.056,1.044,sign*.095)
        for i in range(4):
            k=(i+1)%4
            pts=[a[i],a[k],b[k],b[i]]
            # Base embedded in the leaf; cap and exposed sides stay closed.
            cols=[tone(pts[0],root),tone(pts[1],root),tone(pts[2],metal),tone(pts[3],metal)]
            m.face(pts,cols,(0,0,sign))
        face(b,metal,(0,0,sign),10)
    m.save(name,old)

if __name__ == '__main__':
    build('door_wood_narrow.glb', True)
    build('door_wood_wide.glb', False)
