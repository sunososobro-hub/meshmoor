"""The others with better clothes (#984 T3), each as `<name>_v2.glb`; the old files stay.

    MH_DATA=<makehuman/data> PEOPLE_CACHE=/tmp/cloth python3 tools/people/others_v2.py <out folder> [name ...]

Everybody keeps their own kind of trousers, colours and sleeves; on top comes an open shirt over an undershirt (cuts.py), for some a hip bag
(carry.py). Those in DEAD also get the wet pictures (dead_wet.py)."""
import sys, numpy as np
from pathlib import Path
import carry, cuts, paint, person, upgrade, wardrobe as w

# check: stripes of the yarn (colour, width mm, repeat m, offset mm); none = a plain cloth
PIN = [('#7d8f99', 1.4, .014, 0)]
BLUE = [('#d9dcd8', 2.2, .060, 0), ('#1f2b40', 8., .060, 30)]
ROSE = [('#e8ddd0', 3., .038, 0), ('#5a3f46', 6., .038, 19)]
HOW = {
    'office_woman': dict(under='#eeece6'),
    'worker': dict(under='#b9bcbc', bag=True),
    'auntie': dict(under='#e8e2d8', flowers=('#a8506a', '#6a8a62'), bag=True),
    'student_man': dict(under='#e6e2d6', check=BLUE),
    'grandpa': dict(under='#e6e3d8', check=PIN, bag=True),
    'shopkeeper': dict(under='#e4ded2', check=ROSE, bag=True),
    'grandma': dict(under='#d8d2da', flowers=('#d8cfe0', '#5f6a78')),
}
# a thin arm: cut as roomy as for the uncle, the short sleeve folds into itself under the arm
SLIM = dict(wide=.020, loose=.034, puff=.15, grow=.035)
DEAD = ('office_woman', 'worker', 'auntie', 'student_man', 'grandpa')       # zombie.py was run on these (and the uncle)
# their trousers of people.py: kind, leg radius, waist, wash
LEGS = {'office_woman': ('slacks', .070, 1.02), 'worker': ('jeans', .083, 1.0, .6), 'auntie': ('slacks', .083, 1.0), 'student_man': ('jeans', .076, 1.0, .3),
        'grandpa': ('slacks', .084, 1.0), 'shopkeeper': ('jeans', .072, 1.01, .35), 'grandma': ('slacks', .082, 1.0)}

def legs(tint, kind, leg, waist, wash=.5, end=.030):
    """like cuts.trousers, in their own cloth: they break on the shoes"""
    if kind == 'slacks': return cuts.trousers(tint, leg=leg, waist=waist, end=end)
    def make(fit, name):
        for k in 'LR': fit.hits += [(s['V'], s['F']) for s in w.shoe(fit, k, '#ffffff', detail=.3)[:2]]
        a, e = waist * fit.k, end * fit.k; p = w.trousers(fit, name, tint, a, e, wide=.015, leg=leg, grow=.070, bend=.9, stiff=13, mass=.3, frames=50); p['paint'] = paint.jeans(e, a, wash); return p
    return make

def printed(make, colours):
    """the shirt with small flowers on it instead of a check"""
    def f(fit, name):
        p = make(fit, name); plain = p['paint']
        def pattern(L): A, H, r = plain(L); return paint.flowers(A, L, colours), H, r
        p['paint'] = pattern; return p
    return f

def bag_and_tucked_belt(fit, P, level):
    """carry.belt_and_bag with the belt deeper under the shirt at the sides and behind: a slim cut lies too close for it"""
    out = carry.belt_and_bag(fit, P, level); V = out[0]['V']; d = V[..., [0, 2]] - [0, (V[..., 2].max() + V[..., 2].min()) / 2]; side = np.clip((np.abs(np.arctan2(d[..., 0], d[..., 1])) - .9) / .4, 0, 1)
    V[..., [0, 2]] -= d / (np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9) * (.022 * side)[..., None]; return out

def describe(name):
    h = HOW[name]; o = upgrade.fine(name); tint, trousers, sleeve, check = o['dyes']['tee'][0], o['dyes']['jeans'][0], o['sleeve'], h.get('check', [])
    upgrade.new_cut(o, shirt=tint, check=check, undershirt=h['under'], trousers=trousers, sleeve=sleeve)
    o['wear']['jeans'] = legs(trousers, *LEGS[name])
    o.update(tee_within=.17, tee_margin=.12)                                  # her waist is narrow: the undershirt's cut edge showed at the sides
    if name != 'grandma' and (o['sex'] == 'female' or o['weight'] < .45): o['wear']['jacket'] = cuts.open_shirt(tint, check, sleeve, **SLIM)
    if 'flowers' in h: o['wear']['jacket'] = printed(o['wear']['jacket'], h['flowers'])
    if h.get('bag'): upgrade.hip_bag(o, bag_and_tucked_belt)
    return o

if __name__ == '__main__':
    out = sys.argv[1]
    for name in sys.argv[2:] or HOW:
        o = describe(name)
        if name in DEAD: upgrade.build(o, out)
        else: person.build(o, out, 4096)
