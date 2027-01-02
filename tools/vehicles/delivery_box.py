"""The box of a delivery rider, on the rack behind the seat of a scooter: styles/taiwan/lowpoly/vehicles/delivery_box.glb
  python3 tools/vehicles/delivery_box.py        needs numpy
A soft square bag with a flat lid, a reflecting band and a carrying strap; a colour and no mark of its own. Metres, looking to +z like the scooters.
Origin: on the ground under the middle of the scooter of `taiwan/lowpoly/vehicles/scooter.glb`, so it is put where the scooter is."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shops'))
from food_drink import Mesh, OUT

BODY, SIDE, LID, EDGE, BAND, STRAP, RACK = '#d9822b', '#c87424', '#e0913f', '#3a3c3e', '#e9ebe6', '#2b2d2f', '#6f7476'
W, D, LOW, HIGH, MID = .22, .21, .80, 1.24, -.60             # half width, half depth, bottom, top, how far behind the middle

def box():
    m = Mesh(); z0, z1 = MID - D, MID + D
    m.box(-.15, LOW - .05, z0 + .06, .15, LOW, z1 + .05, RACK)
    m.box(-W, LOW, z0, W, HIGH - .06, z1, BODY)
    m.box(-W - .008, LOW, z0 - .008, W + .008, LOW + .03, z1 + .008, EDGE)
    m.box(-W - .012, HIGH - .06, z0 - .012, W + .012, HIGH, z1 + .012, LID)
    m.box(-W - .016, HIGH - .068, z0 - .016, W + .016, HIGH - .054, z1 + .016, EDGE)
    for a, b in ((z0 - .004, z0), (z1, z1 + .004)): m.box(-W + .02, LOW + .16, a, W - .02, LOW + .22, b, BAND)
    for a, b in ((-W - .004, -W), (W, W + .004)): m.box(a, LOW + .16, z0 + .02, b, LOW + .22, z1 - .02, BAND)
    for x in (-.13, .13): m.box(x - .02, LOW + .01, z1, x + .02, HIGH - .07, z1 + .014, STRAP)
    m.box(-.08, HIGH, MID - .015, .08, HIGH + .018, MID + .015, STRAP)
    return m

if __name__ == '__main__':
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw)
    item = ix['categories']['vehicles']['items']['delivery_box'] = {'zh': '外送箱（裝在機車後面）', **box().save('vehicles', 'delivery_box')}; print(item)
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
