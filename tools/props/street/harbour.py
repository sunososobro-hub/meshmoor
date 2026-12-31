"""Harbour edge pieces: a cast-iron mooring bollard and a tyre fender, in the builder and the picture of kitbash.py.
  python3 tools/props/street/harbour.py          needs numpy, scipy, pillow; then tools/bake.py on the two files
Metres, +y up, lowest point y = 0. The bollard stands on the quay; the fender hangs on a wall with its back at z = 0."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from apocalypse import *

def disc(m, prof, col, tile='rust', k=14):
    """profile [(radius, height)] turned around the upright axis"""
    m.rings([[(r * math.cos(a), y, -r * math.sin(a)) for a in np.arange(k) * 2 * math.pi / k] for r, y in prof], col, tile, (False, True), smooth=False)

def bollard():
    m = Kit(3); red, edge = '#b2412f', '#8c3426'
    disc(m, [(.21, 0.), (.21, .035), (.17, .05)], '#4a4c4d', 'steel')
    disc(m, [(.13, .045), (.105, .11), (.1, .29), (.115, .33)], red, 'paint')
    disc(m, [(.115, .33), (.18, .365), (.185, .42), (.15, .465), (.07, .49)], edge, 'paint')
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2; m.box((.172 * math.cos(a), .055, .172 * math.sin(a)), (.036, .03, .036), '#6b5446', 'rust', bev=.006)
    return m

def tyre_fender():
    m = Kit(5); y, z, R, r = .42, .12, .31, .11; k, j = 18, 8
    ring = []
    for i in range(k + 1):
        a = 2 * math.pi * i / k; ring.append([((R + r * math.cos(b)) * math.sin(a), y + (R + r * math.cos(b)) * math.cos(a), z + r * .95 * math.sin(b)) for b in np.arange(j) * 2 * math.pi / j])
    m.rings(ring, '#2e2e2f', 'rubber', (False, False))
    for s in (-1, 1):                                     # two chains up to their eyes in the wall
        m.tube([(s * .2, y + .34, z + .09), (s * .25, y + .46, z + .06), (s * .34, 1.04, .02)], .016, '#8b6a52', 'rust', 5)
        m.box((s * .34, 1.05, .018), (.09, .09, .036), '#7a5a45', 'rust', bev=.008)
    return m

PIECES = {
    'bollard': ('港邊繫船柱', bollard, {'grime': .45, 'mx': 2.}, '紅漆鑄鐵柱，立在碼頭邊'),
    'tyre_fender': ('輪胎護舷', tyre_fender, {'grime': .3, 'mx': 2.}, '舊輪胎加兩條鐵鍊；背面 z=0 貼在碼頭牆上'),
}
if __name__ == '__main__':
    for name, (zh, make, opt, note) in PIECES.items():
        info = make().save('street', name, '../tex/debris_c.jpg', **opt); register(name, 'street', zh, info, note)
