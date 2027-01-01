"""The comparison sheet of one garden plant: low-poly and real, same camera, same light, beside the giant taro of the wood. What has no low-poly one stands beside a figure 1.7 m high; the betel palm is shown before and after.
  THREE_DIR=<three@0.128> python3 tools/nature/plants/garden/compare.py <kind> <out.jpg> [folder with the old betel_palm]      draws with ../farm/compare.mjs
  WORK=<folder> ... all <out.jpg>      one sheet of all, out of the pictures the single sheets left in WORK"""
import glob, json, math, os, random, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); R = 'styles/modern/realistic/nature/'; LOW = 'styles/taiwan/lowpoly/'; TARO = R + 'forest/giant_taro'
# low-poly one (or none), Chinese name, where the camera stands, looks, how wide it sees (and where the taro is); field: how far apart, how deep, how far the row in front is
def K(zh, low, stand, near, extra, extra2, field, step, deep, size=9, two=('低模', '寫實')): return dict(zh=zh, low=low, stand=stand, near=near, extra=extra, extra2=extra2, field=field, step=step, deep=deep, size=size, two=two)
V = dict(
 shrub_round=K('矮樹叢', LOW + 'street/shrub_cluster', ([0, 1.65, 7.5], [0, .6, 0], 56, [1.6, 0, 3.0]), ([.1, 1.5, 4.15], [.1, .7, 1.6], 56, [-1.1, 0, 2.95]), ('由上往下', [0, 7, 5], [0, .4, 0], 50), ('低看枝條', [.3, .6, 3.9], [0, .35, 0], 50), ([0, 1.7, 2], [0, .6, -20], 58), 9, 110),
 cherry_tree=K('櫻花', LOW + 'nature/cherry_tree', ([0, 1.65, 8], [0, 2.9, 0], 54, [2.4, 0, 2.2]), ([.6, 1.6, 2.7], [0, 3.3, 0], 62, [-1.5, 0, .2]), ('樹冠', [1.3, 4.3, 4.2], [.2, 4.2, 0], 42), ('背光側', [-5, 1.65, -6], [0, 3, 0], 54), ([0, 1.7, 0], [0, 2.6, -30], 60), 6.5, 110),
 pine=K('松樹', LOW + 'nature/pine', ([0, 1.65, 5.6], [0, 1.95, 0], 52, [1.9, 0, 1.2]), ([.4, 1.6, 2.1], [0, 2.0, 0], 60, [1.15, 0, .1]), ('由上往下', [1.3, 4.6, 2.6], [0, 2.3, 0], 48), ('背光側', [-4, 1.65, -4], [0, 2, 0], 52), ([0, 1.7, 0], [0, 1.6, -24], 58), 4.2, 80),
 court_tree=K('庭院樹（柏）', LOW + 'nature/court_tree', ([0, 1.65, 13], [0, 5.1, 0], 54, [3.2, 0, 3.2]), ([.7, 1.6, 3.0], [0, 3.9, 0], 66, [-1.4, 0, .6]), ('樹冠', [2.4, 6.2, 5.0], [0, 6.4, 0], 45), ('背光側', [-9, 1.65, -9], [0, 5.1, 0], 54), ([0, 1.7, 0], [0, 4, -30], 60), 5.5, 100),
 tree_round=K('圓樹', LOW + 'nature/tree_round', ([0, 1.65, 6.2], [0, 2.1, 0], 54, [2.1, 0, 1.6]), ([.6, 1.6, 2.9], [0, 2.3, 0], 60, [1.45, 0, .6]), ('樹冠', [1.5, 3.4, 3.9], [0, 2.8, 0], 46), ('旁邊是 street_tree', [0, 1.65, 9.5], [1.6, 3, 0], 56), ([0, 1.7, 0], [0, 2, -24], 58), 4.8, 90))
MAN = 'styles/taiwan/realistic/characters/people/uncle_v4.glb'      # 1.71 m; he stands at 0, the plant beside him at AT, for a copy of a figure with bones can not be moved
AT = (1.35, 0, 0)
NEW = dict(     # picture after picture: (what it shows, camera, looks at, how wide, which level, the man, the taro)
 shell_ginger=dict(zh='月桃', step=2.6, shots=[('旁邊 1.7 m 人形', [.9, 1.6, 4.3], [.9, 1.0, 0], 44, '', 1, 0), ('近看 1.5 m', [1.6, 1.6, 1.75], [1.35, 1.15, 0], 52, '', 0, 1), ('花串', [1.9, 1.15, 1.45], [1.55, 1.05, .2], 34, '', 0, 0), ('由上往下', [1.9, 3.3, 1.9], [1.35, .8, 0], 48, '', 0, 0), ('背光側', [-.6, 1.6, -2.9], [1.35, 1.0, 0], 44, '', 0, 0), ('旁邊是姑婆芋', [1.9, 1.65, 4.0], [2.1, .9, 0], 48, '', 0, 1), ('中級 _mid', [1.9, 1.65, 4.0], [2.1, .9, 0], 48, '_mid', 0, 1), ('遠級 _far', [1.9, 1.65, 4.0], [2.1, .9, 0], 48, '_far', 0, 1)]),
 tree_round_tall=dict(zh='圓樹，修過下枝', step=6, shots=[('旁邊 1.7 m 人形', [1.2, 1.6, 9.0], [1.2, 2.6, 0], 46, '', 1, 0), ('中級', [1.2, 1.6, 9.0], [1.2, 2.6, 0], 46, '_mid', 1, 0), ('遠級', [1.2, 1.6, 9.0], [1.2, 2.6, 0], 46, '_far', 1, 0), ('樹下往上看', [2.4, 1.6, 2.2], [1.35, 3.3, 0], 62, '', 0, 0), ('樹幹和分枝', [2.9, 1.7, 2.6], [1.35, 1.9, 0], 50, '', 0, 0), ('樹冠', [3.4, 4.9, 4.2], [1.35, 4.2, 0], 46, '', 0, 0), ('背光側', [-3, 1.65, -6.5], [1.35, 3, 0], 50, '', 0, 0), ('由上往下', [3.2, 8.6, 4], [1.35, 3.6, 0], 46, '', 0, 0)]),
 hibiscus=dict(zh='朱槿', step=2.8, shots=[('旁邊 1.7 m 人形', [.9, 1.6, 4.3], [.9, 1.0, 0], 44, '', 1, 0), ('近看 1.5 m', [1.5, 1.6, 2.0], [1.35, 1.15, 0], 52, '', 0, 1), ('花', [1.95, 1.25, 1.55], [1.62, 1.02, .5], 34, '', 0, 0), ('由上往下', [1.9, 3.3, 1.9], [1.35, .9, 0], 48, '', 0, 0), ('背光側', [-.6, 1.6, -2.9], [1.35, 1.0, 0], 44, '', 0, 0), ('旁邊是姑婆芋', [1.9, 1.65, 4.0], [2.1, .9, 0], 48, '', 0, 1), ('中級 _mid', [1.9, 1.65, 4.0], [2.1, .9, 0], 48, '_mid', 0, 1), ('遠級 _far', [1.9, 1.65, 4.0], [2.1, .9, 0], 48, '_far', 0, 1)]))
def views_new(n):
    k = NEW[n]; f = R + 'garden/' + n; o = [dict(name=f's{i}', w=640, h=640, cam=c, look=l, fov=fov, size=5, put=[[f + lev + '.glb', *AT, 0]] + ([[MAN, 0, 0, 0, 0]] if man else []) + ([[TARO + lev + '.glb', 3.0, 0, .3, 1]] if taro else [])) for i, (_, c, l, fov, lev, man, taro) in enumerate(k['shots'])]
    rnd = random.Random(4); st = k['step']; put = [[TARO + '.glb', 1.0, 0, -2.6, 1, 1]]
    for iz in range(1, 22):
        for ix in range(-9, 10): x = (ix + .5 + rnd.uniform(-.28, .28)) * st; z = -(iz + .2 + rnd.uniform(-.28, .28)) * st; d = math.hypot(x, z); put.append([f + ('' if d < 12 else '_mid' if d < 30 else '_far') + '.glb', x, 0, z, rnd.uniform(0, 6.28), rnd.uniform(.85, 1.08)])
    o.append(dict(name='field', w=1600, h=560, cam=[0, 1.7, 0], look=[0, .9, -12], fov=46, size=20, put=put)); return o
def sheet_new(n, work, out):
    k = NEW[n]; ft, fb = ImageFont.truetype(FONT, 15), ImageFont.truetype(FONT, 22); o = Image.new('RGB', (1600, 40 + 2 * 422 + 586), 'white'); d = ImageDraw.Draw(o); d.text((10, 6), f'{k["zh"]} {n}　新做的，沒有低模版　（旁邊的大葉子是寫實姑婆芋）', font=fb, fill='#222')
    for i, s in enumerate(k['shots']): x, y = i % 4 * 400, 40 + i // 4 * 422; o.paste(Image.open(f'{work}/s{i}.jpg').resize((396, 396)), (x + 2, y)); d.text((x + 6, y + 398), s[0], font=ft, fill='#222')
    o.paste(Image.open(f'{work}/field.jpg').resize((1596, 559)), (2, 884)); d.text((6, 1446), '一片（近→中→遠三級）', font=ft, fill='#222'); keep(o, out)
V['betel_palm'] = K('檳榔樹', None, ([0, 1.65, 11], [0, 4.6, 0], 58, [2.3, 0, 2.5]), ([.75, 1.6, 1.3], [.05, 1.35, 0], 55, [-.9, 0, -.5]), ('樹冠', [2.6, 7.4, 4.6], [0, 8.25, 0], 45), ('由下往上', [.6, 1.6, 1.5], [0, 8, 0], 52), ([0, 1.7, 0], [0, 4.2, -30], 60), 4.2, 70, two=('改前', '改後'))
FONT = [f for f in glob.glob('/usr/share/fonts/**/*', recursive=True) if 'CJK' in f and 'Bold' in f and f.endswith(('ttc', 'otf', 'ttf'))][0]
def files(n, k, old=None):
    """(before, after) without the ending"""
    return k['low'] if n != 'betel_palm' else old, R + ('farm/' if n == 'betel_palm' else 'garden/') + n
def views(n, old=None):
    k = V[n]; a, b = files(n, k, old); o = []
    for tag, f in (('low', a), ('new', b)):
        have = lambda lev: f + lev + '.glb' if os.path.exists(os.path.join(HERE, '../../../..', f + lev + '.glb')) else f + '.glb'
        for v in ('stand', 'near'): c, l, fov, t = k[v]; o.append(dict(name=f'{v}_{tag}', w=640, h=640, cam=c, look=l, fov=fov, size=k['size'], put=[[f + '.glb', 0, 0, 0, 0], [TARO + '.glb', *t, 1.0]]))
        for v in ('extra', 'extra2'): zh, c, l, fov = k[v]; o.append(dict(name=f'{v}_{tag}', w=640, h=640, cam=c, look=l, fov=fov, size=k['size'], put=[[f + '.glb', 0, 0, 0, 0]] + ([[R + 'forest/street_tree.glb', 4.2, 0, 0, 0]] if 'street_tree' in zh else [])))
        for lev in ('_mid', '_far'): c, l, fov, t = k['stand']; o.append(dict(name=f'{lev[1:]}_{tag}', w=640, h=640, cam=c, look=l, fov=fov, size=k['size'], put=[[have(lev), 0, 0, 0, 0], [TARO + lev + '.glb', *t, 1.0]]))
        c, l, fov = k['field']; st = k['step']; rnd = random.Random(4); put = []; side = int(14 / st) + 2
        for iz in range(1, int(k['deep'] * .6 / st) + 1):
            for ix in range(-side, side + 1): x = (ix + .5 + rnd.uniform(-.25, .25)) * st; z = -(iz + rnd.uniform(-.25, .25)) * st; d = math.hypot(x - c[0], z - c[2]); t, s = rnd.uniform(0, 6.28), rnd.uniform(.88, 1.08); put.append([have('' if d < 14 else '_mid' if d < 40 else '_far'), x, 0, z, t, s])
        put.append([TARO + '.glb', *((1.1, 0, -4.2) if n != 'shrub_round' else (-3.0, 0, -3.2)), 1, 1]); o.append(dict(name=f'field_{tag}', w=1280, h=640, cam=c, look=l, fov=fov, size=26, put=put))
    return o
def sheet(n, work, out):
    k = V[n]; ft, fb = ImageFont.truetype(FONT, 15), ImageFont.truetype(FONT, 22); two = k['two']; rows = [[('stand', '站著看'), ('near', '近看 1.5 m')], [('extra', k['extra'][0]), ('extra2', k['extra2'][0])], [('mid', '中級 _mid'), ('far', '遠級 _far')]]; c = 400; o = Image.new('RGB', (1600, 40 + 3 * (c - 40 + 26) + 430), 'white'); d = ImageDraw.Draw(o); d.text((10, 6), f'{k["zh"]} {n}　{two[0]}（舊）／{two[1]}（新）　旁邊的大葉子是寫實姑婆芋', font=fb, fill='#222'); y = 40
    for r in rows:
        x = 0
        for v, t in r:
            for tag, zh in zip(('low', 'new'), two): i = Image.open(f'{work}/{v}_{tag}.jpg').resize((c - 4, c - 4)).crop((0, 18, c - 4, c - 22)); o.paste(i, (x + 2, y)); d.text((x + 6, y + c - 40), f'{t}　{zh}', font=ft, fill='#222'); x += c
        y += c - 40 + 26
    for q, (tag, zh) in enumerate(zip(('low', 'new'), two)): i = Image.open(f'{work}/field_{tag}.jpg').resize((796, 398)); o.paste(i, (2 + q * 800, y)); d.text((6 + q * 800, y + 400), f'一片（近→中→遠三級）　{zh}', font=ft, fill='#222')
    keep(o, out)
def every(work, out):
    c = 216; ft, fb = ImageFont.truetype(FONT, 12), ImageFont.truetype(FONT, 20); o = Image.new('RGB', (c * 6, 36 + 8 * (c + 20)), 'white'); d = ImageDraw.Draw(o); d.text((8, 5), '#534 庭院植物寫實版（低模／寫實、檳榔改前／改後），旁邊的大葉子是寫實姑婆芋', font=fb, fill='#222')
    for j, n in enumerate(['shrub_round', 'cherry_tree', 'pine', 'court_tree', 'tree_round', 'shell_ginger', 'hibiscus', 'betel_palm']):
        y = 36 + j * (c + 20)
        if n in NEW: k = NEW[n]; row = [(f's{i}', k['shots'][i][0]) for i in (0, 1, 2, 3, 5)] + [('field', '一片')]
        else: k = V[n]; row = [(f'{v}_{t}', f'{zh}　{w}') for v, zh in (('stand', '站著看'), ('near', '近看 1.5 m')) for t, w in zip(('low', 'new'), k['two'])] + [('extra_new', f'{k["extra"][0]}　{k["two"][1]}'), ('field_new', f'一片　{k["two"][1]}')]
        if n == 'betel_palm': row = row[:2] + [('extra_low', '樹冠　改前'), ('extra_new', '樹冠　改後'), ('extra2_new', '由下往上　改後'), row[-1]]
        for i, (f, zh) in enumerate(row): p = Image.open(f'{work}/{n}/{f}.jpg'); w, h = p.size; p = p.crop(((w - h) // 2, 0, (w + h) // 2, h)); o.paste(p.resize((c - 4, c - 4), Image.LANCZOS), (i * c + 2, y)); d.text((i * c + 5, y + c - 4), f'{k["zh"]}　{zh}', font=ft, fill='#222')
    keep(o, out)
def keep(o, out):
    for q in range(88, 46, -4):
        o.save(out, quality=q, optimize=True)
        if os.path.getsize(out) < 300000: break
    print(out, os.path.getsize(out), q)
if __name__ == '__main__' and sys.argv[1] == 'all': every(os.environ['WORK'], sys.argv[2])
elif __name__ == '__main__':
    n, out = sys.argv[1:3]; work = os.environ.get('WORK') or tempfile.mkdtemp(); work += '/' + n; os.makedirs(work, exist_ok=True); json.dump(views_new(n) if n in NEW else views(n, *sys.argv[3:4]), open(work + '/list.json', 'w')); subprocess.run(['node', os.path.join(HERE, '../farm/compare.mjs'), work, work + '/list.json'], check=True); (sheet_new if n in NEW else sheet)(n, work, out)
