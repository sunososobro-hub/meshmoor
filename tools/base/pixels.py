"""Is there anything in this picture, and does it join up when it is laid side by side? Arrays in, numbers out: no files, no model names (docs/pbr-gate.md).
Every array is (height, width) or (height, width, channels) in 0..255, whole or float. A script can ask before it saves: `require(a, 'baseColor', wrap='xy', name='pavement_c')`.
The thresholds come from the pictures in this library, January 2027: 1,398 different ones for FLAT, 354 tiling ones and 2,115 cut too short on purpose for the seams.
The seam measure (the seam against the LARGEST step inside the picture, so that joints and planks do not count as seams) follows the idea of seam_ratio in
github.com/RNT56/agent-skill-blender-export-three.js (MIT, commit 630165a); written anew here."""
import numpy as np

BAD, LOOK = 'bad', 'look'           # bad: nobody would want this; look: can be right, a person decides
FLAT = 5                            # levels of 255 between the darkest and the brightest. The flattest real colour map here spans 7, the widest plain one 4
TAIL = .1                           # percent left out at each end, so a few stray pixels do not make a flat picture look alive
SEAM, SEAM_LOOK = 2., 1.6           # seam / largest step inside. Worst picture here that joins up: 1.84
STILL = 2.                          # levels: steps below this are what jpg and webp leave behind, not picture
PARTS = 32                          # a seam can also be a change of tone under strong grain: compared again with the line averaged in this many parts
UP = np.array([127.5, 127.5, 255.]); LEAN = 4  # a normal map that says "flat": blue, give or take
ROLES = {'baseColor': (), 'normal': (), 'orm': ('AO', '粗糙', '金屬'), 'roughmetal': (None, '粗糙', '金屬'), 'occlusion': ('AO',), 'data': ()}

BLOCK = 64                          # pixels; sharpness is measured block by block, so that one soft cell of an atlas is not hidden by its neighbours
KEEP = (22, 16, 11, 8, 6, 4)        # of the 32 waves a block can hold: the sizes a block is shrunk to, in half octaves
EDGE = 4 / 3                        # enlarging a picture smears the last quarter of its waves: one enlarged 4 times keeps 6 of 32, not 8
LOST = .02                          # what shrinking may cost, as a share of the picture that is left in the two octaves below. 307 colour maps from here, blurred on purpose: see docs/pbr-gate.md
SEEN = 9.                           # levels squared: less contrast than this (3 levels rms) is a plain surface, and nothing can be said about it
LEFT = .1                           # of the grain: its strength is measured from one block, give or take this much
SOFT, NEAR = .34, .47               # share of the size that is used. Enlarged 4 times: .25, and seldom over .33; twice: .46, but many a good photo is that soft, so it is only reported
CRISP, SOME = .67, .25              # blocks that use more than two thirds; when more than a quarter of them do, the picture is a mixture, not a blurred one
ONE = 1.9                           # one direction this many times sharper than the other: bark and wood stretched along the grain, but corrugated sheet too
ENOUGH, SURE = 4, 9                 # blocks with something in them before a picture gets a number, and before it can be called bad (128 pixels square has 4)
USED = {'normal': (0, 1), 'orm': (0, 1, 2), 'roughmetal': (1, 2), 'occlusion': (0,)}        # channels that are read; every other role: brightness

def channels(a):
    a = np.asarray(a)
    if a.ndim == 2: a = a[..., None]
    if a.ndim != 3 or not a.size: raise ValueError(f'not a picture: {a.shape}')
    return a

def spread(a):
    """(range, mean) of every channel, the range without the last TAIL percent at each end"""
    v = channels(a).reshape(-1, channels(a).shape[2]).astype(np.float64)
    lo, hi = np.percentile(v, (TAIL, 100 - TAIL), axis=0); return hi - lo, v.mean(0)

def flat(a, role='baseColor'):
    """[(BAD or LOOK, why)] for a picture, or a channel of it, that says nothing"""
    if role not in ROLES: raise ValueError(f'role {role}: one of {", ".join(ROLES)}')
    a = channels(a); r, mean = spread(a); rgb = r[:3]; still = rgb <= FLAT; m = mean[:3]; say = ','.join(f'{x:.0f}' for x in m)
    if role in ('orm', 'roughmetal', 'occlusion'):
        names = ROLES[role]; use = [i for i, n in enumerate(names) if n and i < len(rgb)]
        if len(use) > 1 and all(still[i] and m[i] <= FLAT for i in use): return [(BAD, '全黑：粗糙和金屬都是 0，像沒烘到')]
        stuck = [f'{names[i]} 固定 {m[i]:.0f}' for i in use if still[i]]
        return [(LOOK, ('整張固定：' if len(stuck) == len(use) else '') + '、'.join(stuck))] if stuck else []
    if not still.all(): return []
    if role == 'normal':
        if len(m) == 3 and (np.abs(m - UP) <= LEAN).all(): return [(LOOK, '法線全平')]
        return [(BAD, f'全平，而且不是朝上的法線（{say}）')]
    if role == 'data': return [(LOOK, f'整張固定（{say}）')]
    if a.shape[2] in (2, 4) and r[-1] > FLAT: return [(LOOK, f'顏色全平（{say}），只有透明度有變化')]
    if m.min() >= 255 - FLAT: return [(LOOK, '全白，等於沒有貼圖')]
    return [(BAD, f'顏色全平（{say}）')]

def steps(a, parts=0):
    """mean difference between every line and the next one; the last entry is the seam, last line to first"""
    d = np.roll(a, -1, 0) - a
    if parts: d = d[:, :d.shape[1] // parts * parts].reshape(len(d), parts, -1, d.shape[2]).mean(2)
    return np.abs(d).mean((1, 2))

def seam(a, way='x'):
    """how much the seam stands out: 1 or less = like any other place in the picture. way 'x': left edge against right edge, 'y': bottom against top"""
    a = channels(a).astype(np.float32)
    if a.shape[2] in (2, 4): a = np.concatenate([a[..., :-1] * (a[..., -1:] / 255), a[..., -1:]], 2)      # what cannot be seen does not count
    if way == 'x': a = np.moveaxis(a, 1, 0)
    elif way != 'y': raise ValueError(f'way {way}: x or y')
    if len(a) < 8: return 0.
    worst = 0.
    for p in (0, PARTS) if a.shape[1] >= 2 * PARTS else (0,):
        s = steps(a, p); worst = max(worst, float(s[-1]) / max(float(s[:-1].max()), STILL))
    return worst

def waves(g):
    """energy per wave number for blocks of one channel: (rows, columns, 2, 33), [..., 0, :] along x and [..., 1, :] along y, in levels squared"""
    h, w = (n // BLOCK for n in g.shape); g = g[:h * BLOCK, :w * BLOCK].reshape(h, BLOCK, w, BLOCK).swapaxes(1, 2)
    win = np.hanning(BLOCK + 1)[:BLOCK].astype(np.float32); k = np.arange(BLOCK, dtype=np.float32) - (BLOCK - 1) / 2; out = []
    for t in (g, g.swapaxes(2, 3)):
        t = t - t.mean(3, keepdims=True); t = t - (t @ k)[..., None] * k / (k @ k)                    # a slope across the block is shading, not detail
        f = np.fft.rfft(t * win, axis=3); e = f.real ** 2 + f.imag ** 2; e[..., 1:-1] *= 2; out.append(e.mean(2) / BLOCK / (win ** 2).sum())
    # grain: the same strength at every wave number and in every pixel. Speckles and edges are strong in few pixels, the median does not see them
    r = g[:, :, 1:-1] * 2 - g[:, :, :-2] - g[:, :, 2:]; r = (r[..., 1:-1] * 2 - r[..., :-2] - r[..., 2:]) / 6
    grain = (1.4826 * np.median(np.abs(r).reshape(h, w, -1), 2)) ** 2 / (BLOCK // 2)
    return np.stack(out, 2), grain

def sizes(use, see):
    """sharpness() on one grid of blocks; use: the channels, see: alpha or None"""
    e = taken = 0
    for g in use: got, grain = waves(g); flat = np.minimum(got[..., 27:32].mean(-1), 1.5 * grain[..., None]); e = e + got - flat[..., None]; taken = taken + flat
    size = np.ones(e.shape[:3], np.float32); left = e[..., 8:27].sum(-1); go = np.ones(size.shape, bool)
    for k in KEEP:
        below = e[..., max(1, k // 4):k + 1].sum(-1); go &= e[..., k + 2:27].sum(-1) < LOST * np.maximum(below, SEEN) + LEFT * taken * (25 - k)
        size[go] = min(1, EDGE * k / (BLOCK // 2)); left[go] = below[go]
    size[left < SEEN] = np.nan
    if see is not None: h, w = size.shape[:2]; size[(see[:h * BLOCK, :w * BLOCK].reshape(h, BLOCK, w, BLOCK) > 8).mean((1, 3)) < .95] = np.nan
    return size

def sharpness(a, role='baseColor'):
    """How big would this picture have to be to show what it shows? (rows, columns, 2) for blocks of BLOCK pixels: along x and along y, 1 = its own size, .25 = a quarter
    would do, nan = too plain or hidden; below 1/6 it cannot tell. Every block is shrunk and enlarged again (waves above the new size dropped, the rest untouched) as long as that costs next to
    nothing compared with what is left. Grain is taken off first: it is not detail, however fine. Times pixels per metre along the same axis = real pixels per metre."""
    a = channels(a).astype(np.float32); h, w = (n // BLOCK for n in a.shape[:2]); see = a[..., -1] if a.shape[2] in (2, 4) else None; c = a if see is None else a[..., :-1]
    if not h or not w: return np.full((h, w, 2), np.nan)
    use = [c[..., i] for i in USED[role] if i < c.shape[2]] if role in USED else [c[..., 0] if c.shape[2] < 3 else c[..., :3] @ np.array([.299, .587, .114], np.float32)]
    size = sizes(use, see); o = BLOCK // 2
    if h > 1 and w > 1:             # a joint that runs along the edge of the blocks is seen by neither of them: a second grid, half a block on, and the sharper one counts
        late = sizes([g[o:, o:] for g in use], None if see is None else see[o:, o:]); u, v = late.shape[:2]
        for y in (0, 1):
            for x in (0, 1): t = size[y:y + u, x:x + v]; n = late[:t.shape[0], :t.shape[1]]; np.fmax(t, n, out=t)
    return size

def real(size):
    """[x, y]: the typical share of its size a picture really uses, from sharpness(); None = too small or too plain to say"""
    return [float(np.median(v)) if len(v) >= ENOUGH else None for v in (size[..., d][np.isfinite(size[..., d])] for d in (0, 1))]

def blur(size, sure=True):
    """[(BAD or LOOK, why)] from sharpness(). sure=False: a picture that may well be soft (skin, sky, masks, normals), so a person decides"""
    r = real(size); have = [v for v in r if v is not None]; say = '、'.join(f'{n}只用到 {v:.0%}' for n, v in zip(('橫向', '直向'), r) if v is not None)
    if have and (min(have) <= SOFT or min(have) <= NEAR and (max(have) <= NEAR or max(have) >= ONE * min(have)) and len(have) > 1):
        if len(have) < 2 or max(have) > NEAR: return [(LOOK, f'只糊一個方向：{say}')]
        ok = np.isfinite(size); mixed = ((size > CRISP).sum((0, 1)) > SOME * ok.sum((0, 1))).any()
        return [(BAD if sure and not mixed and min(have) <= SOFT and ok.sum((0, 1)).min() >= SURE else LOOK, ('大半糊，也有清楚的地方：' if mixed else '糊：') + say)]
    b = (size <= SOFT).all(2)
    if min(b.shape, default=0) > 1:
        q = b[:-1, :-1] & b[1:, :-1] & b[:-1, 1:] & b[1:, 1:]
        if q.any(): y, x = np.argwhere(q)[0] * BLOCK; return [(LOOK, f'局部糊：{b.sum()} 塊（共 {b.size} 塊，一塊 {BLOCK} px），第一處在左上角算起 ({x}, {y})')]
    return []

def check(a, role='baseColor', wrap=''):
    """[(BAD or LOOK, 'flat' or 'seam', why)]; wrap: '', 'x', 'y' or 'xy', the ways the picture repeats"""
    out = [(v, 'flat', why) for v, why in flat(a, role)]
    for way in wrap:
        k = seam(a, way)
        if k > SEAM_LOOK: out.append((BAD if k > SEAM else LOOK, 'seam', f'{"左右" if way == "x" else "上下"}接縫是圖內最大落差的 {k:.2f} 倍'))
    return out

def require(a, role='baseColor', wrap='', name='picture'):
    """ValueError instead of a bad picture on disk; gives the array back untouched"""
    bad = [why for v, _, why in check(a, role, wrap) if v == BAD]
    if bad: raise ValueError(f'{name}: ' + '；'.join(bad))
    return a
