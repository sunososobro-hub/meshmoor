"""Better clothes for anybody of people.py, one step at a time, each as a new file `<name>_v2.glb` (the old one stays). Proven on the uncle (#984).

    MH_DATA=<makehuman/data> PEOPLE_CACHE=/tmp/cloth python3 tools/people/upgrade.py <name in people.py> <out folder> [cut] [bag] [wet]

No step named: all three. cut: the new cut (cuts.py), shows the most. bag: a belt and a hip bag (carry.py). wet: what they wear when dead, with blood
that is thick and shines (dead_wet.py). A finer picture alone hardly shows, so it is no step: it only comes along, because the new pieces need the room.
From Python: `o = fine(name); new_cut(o, ...); hip_bag(o); build(o, out)`."""
import os, sys
from pathlib import Path
import cuts, carry, people, person, dead_wet

def fine(name):
    """the description of people.py with room for more: a 2048 picture, as `<name>_v2`"""
    o = people.describe(name); o.update(name=name + '_v2', size=2048, dead=False, dens_={'hand': 1.05, 'arm': .8, 'sleeves': .30, 'mask': .6, 'sole': .5, 'shoe': 1.0, 'lip': .2}); return o
def new_cut(o, shirt='#6f8a7a', check=cuts.CHECK, undershirt='#e6e3d8', trousers='#6b6455', sleeve=.97, leg=.083, shirt_dyes=None, trouser_dyes=None):
    """an open check shirt over a white undershirt and trousers on the shoes, in place of whatever they wore (the game dyes 'jacket', 'jeans', 'tee')"""
    old = o['dyes']; o.update(split=int(os.environ.get('SPLIT', 3)), mesh_levels=[1, 0], sleeve=sleeve, tee_margin=.05, tee_within=.115, wear=dict(tee=cuts.undershirt(undershirt), jeans=cuts.trousers(trousers, leg=leg), jacket=cuts.open_shirt(shirt, check, sleeve)),
        gear_paint={**o.get('gear_paint', {}), 'collar': cuts.check_collar(check)}, dyes=dict(jacket=shirt_dyes or old['tee'], jeans=trouser_dyes or old['jeans'], tee=['#e6e3d8', '#d6d2c4', '#c8ccca'])); return o
def hip_bag(o, gear=carry.belt_and_bag, more=None):
    """a belt and a bag on the trousers; `gear`, `more`: somebody's own things on top (see uncle_v2.py)"""
    o.update(gear=gear, gear_paint={**o.get('gear_paint', {}), **carry.PAINT, **(more or {})}); return o
def build(o, out, wet=True, skin=None):
    """the GLB, and beside it what it wears when dead"""
    D = int(os.environ.get('DRAW', 4096)); person.build(o, out, D); dead_wet.dress(Path(out) / f"{o['name']}.glb", wet, {k: [x / D for x in v] for k, v in o['places'].items()}, skin)

if __name__ == '__main__':
    name, out, steps = sys.argv[1], sys.argv[2], sys.argv[3:] or ['cut', 'bag', 'wet']; assert set(steps) <= {'cut', 'bag', 'wet'}, steps
    o = fine(name)
    if 'cut' in steps: new_cut(o)
    if 'bag' in steps: hip_bag(o)
    build(o, out, 'wet' in steps)
