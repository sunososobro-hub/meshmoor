"""What becomes of a shop: the same shop with less on its shelves, and what any shop can have before its front. styles/taiwan/lowpoly/shops/
  python3 tools/shops/states.py        needs numpy, Pillow and a Chinese font (Noto Sans CJK)
supermarket_low / _empty, convenience_plum / _brick (kept in order) with _low / _empty: how much is left. `store_front_plum` / `_brick` are the same stores abandoned.
shop_shutter, shop_shutter_pried: one 1.3 m wide piece of a steel roll-up shutter, 3.0 m high; as many side by side as the front is wide. shop_notice: a sheet of paper, closed today.
Origin of these three: on the ground, in the middle, the back of it at z = 0, looking to +z. A burnt shop is the same shop with its colours darkened by the game."""
import json, math, os
import big_box
from convenience import BRICK, PLUM, store
from food_drink import Mesh, OUT, rect

SLAT, SLAT2, BAR, RAIL, RUBBER, INSIDE = '#a7aba9', '#979c9a', '#7c8180', '#6b706f', '#3b3d3c', '#5d6160'
HALF, HIGH, STEP = .65, 3.0, .125

def market(stock):
    big_box.STOCK = stock
    try: return big_box.supermarket()
    finally: big_box.STOCK = 1.

def slat(m, a, b, col, n=4):
    """one slat between two lines (y, z) across the width, seen from both sides; n pieces so that it can be bent"""
    at = lambda u, p: (-HALF + 2 * HALF * u, p[0](u), p[1](u))
    for i in range(n):
        u, v = i / n, (i + 1) / n; q = at(u, a), at(v, a), at(v, b), at(u, b)
        m.quad(*q, col); m.quad(*q[::-1], INSIDE)

def shutter(pried):
    m = Mesh(); rows = int(HIGH / STEP); edge = 1.5                 # below this it is bent up and out
    def bend(y):
        """where a height of the curtain is now, for each place across"""
        if not pried or y >= edge: return lambda u: y, lambda u: .03
        t = (edge - y) / edge
        lift = lambda u: .72 + .28 * math.sin(math.pi * min(1, u * 1.15 + .05))         # one corner hangs lower
        return lambda u: y + t * t * 1.28 * lift(u) * edge * .72, lambda u: .03 + .62 * math.sin(t * 1.9) * lift(u)
    for k in range(rows):
        y0, y1 = k * STEP, k * STEP + STEP * .82
        slat(m, bend(y0), bend(y1), SLAT if k % 2 else SLAT2, 6 if pried and y0 < edge else 1)
        slat(m, tuple((lambda f, d: lambda u: f(u) - d)(f, d) for f, d in zip(bend(y1), (0, 0))), tuple((lambda f, d: lambda u: f(u) - d)(f, d) for f, d in zip(bend(y1 + STEP * .18), (0, .012))), BAR, 6 if pried and y0 < edge else 1)
    lo = bend(0); slat(m, (lambda u: lo[0](u) - .05, lambda u: lo[1](u) + .02), (lambda u: lo[0](u) + .04, lambda u: lo[1](u) + .02), RUBBER, 6 if pried else 1)
    for s in (-1, 1):
        x0, x1 = sorted((s * HALF, s * (HALF - .035))); m.box(x0, 0, 0, x1, HIGH, .055 if not pried else .03, RAIL)
    if not pried: m.box(-.13, .1, .03, .13, .16, .07, BAR)            # the handle
    return m

def notice():
    """four characters on a sheet, from runs of a small picture of them"""
    from PIL import Image, ImageDraw, ImageFont
    N = 34; font = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc', N, index=3)
    m = Mesh(); W, H = .34, .44; m.box(-W, 1.2, 0, W, 1.2 + 2 * H, .008, '#f1ecdc')
    for x in (-W + .05, W - .05):
        for y in (1.2 + .03, 1.2 + 2 * H - .03): m.box(x - .05, y - .02, .008, x + .05, y + .02, .011, '#c9b98d')
    for i, c in enumerate('今日公休'):
        im = Image.new('L', (N + 4, N + 4)); ImageDraw.Draw(im).text((2, -8), c, 255, font); px = im.load(); done = set(); s = .29 / (N + 4)
        x0, y0 = -.3 + (i % 2) * .305, 1.2 + 2 * H - .1 - (i // 2) * .36
        for r in range(N + 4):
            c0 = 0
            while c0 < N + 4:
                if px[c0, r] < 128 or (c0, r) in done: c0 += 1; continue
                c1 = c0
                while c1 < N + 4 and px[c1, r] >= 128 and (c1, r) not in done: c1 += 1
                r1 = r
                while r1 < N + 4 and all(px[q, r1] >= 128 and (q, r1) not in done for q in range(c0, c1)): r1 += 1
                done |= {(q, w) for q in range(c0, c1) for w in range(r, r1)}
                rect(m, x0 + c0 * s, y0 - r1 * s, x0 + c1 * s, y0 - r * s, .0125, '#b3261e'); c0 = c1
    return m

LOW = .35
ITEMS = [(lambda: market(LOW), 'supermarket_low', '超市（快賣完）'), (lambda: market(0), 'supermarket_empty', '超市（架上空的）'),
         *[(lambda look=look, stock=stock: store(look, stock), f'convenience_{name}{end}', f'便利商店（{zh}，{state}）') for look, name, zh in ((PLUM, 'plum', '深紫'), (BRICK, 'brick', '磚紅'))
           for stock, end, state in ((1., '', '營業中'), (LOW, '_low', '快賣完'), (0., '_empty', '架上空的'))],
         (lambda: shutter(False), 'shop_shutter', '店面鐵捲門（一片）'), (lambda: shutter(True), 'shop_shutter_pried', '店面鐵捲門（被撬開，一片）'), (notice, 'shop_notice', '今日公休告示')]

if __name__ == '__main__':
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw); items = ix['categories']['shops']['items']
    for fn, name, zh in ITEMS: items[name] = {'zh': zh, **fn().save('shops', name)}; print(name, items[name]['tris'], items[name]['size'])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
