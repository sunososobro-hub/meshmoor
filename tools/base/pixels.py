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
