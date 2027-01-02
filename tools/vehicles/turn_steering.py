"""Steering wheels that were built back to front (#581): top of the rim towards the driver, column out of the hub into his chest.
Turns wheel, column and stalks about the middle of the wheel, in the finished GLB: every other vertex, the pictures, nodes and materials stay as they are.
  python3 tools/vehicles/turn_steering.py <shelf folder, styles/modern/realistic> [name ...]
The generators are right since the same change, so a rebuilt model does not need this. Files that are already right are left alone; run tools/bake.py on the others."""
import os, sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import steering
from base import glb

# tilt: degrees from level, as it was built. to: the tilt it gets, where the low edge of the rim would else cut into the seat (the middle of the wheel stays). at: middle of a wheel that is merged into `cabin`. floor: the column goes on to the floor, its foot stays. longer: metres added to the column, so that it ends inside the dashboard or at the floor
CARS = {**{f'cars/{k}': dict(tilt=t, longer=l) for k, (t, l) in dict(suv_small=(62, 0), suv_family=(62, 0), mpv=(62, .06), taxi_estate=(62, 0), van_box=(38, .16), police_car=(62, .09), ambulance=(52, .15), bus_city=(28, .38), fire_engine=(30, -.07)).items()},
        'cars/coach': dict(tilt=32, to=58),
        **{f'cars/{k}': dict(tilt=t, to=u, floor=True) for k, (t, u) in dict(truck_flatbed=(48, 26), truck_canvas=(38, 24), truck_box=(40, 25), truck_garbage=(34, 14), truck_mixer=(32, 14)).items()},
        'offroad_body': dict(tilt=62, at=(.36, 1.16, .17)), 'pickup_body': dict(tilt=64, at=(.40, 1.17, .56)), 'offroad_cockpit': dict(tilt=62, longer=.05)}
REACH, BACK, NEAR, FRONT, FOOT = .21, -.46, -.2, .06, .035     # the column's room in the wheel's own frame: radius, driver's side, at least this near to the wheel (a seat is not), far side; radius of a column that goes to the floor
TYPE = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}

def view(j, data, i):
    """an accessor as an array that writes into data"""
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; n = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)[a['type']]; t = np.dtype(TYPE[a['componentType']])
    return np.ndarray((a['count'], n), t, data, v.get('byteOffset', 0) + a.get('byteOffset', 0), (v.get('byteStride', t.itemsize * n), t.itemsize))

def pieces(P, T):
    """vertex numbers of each connected piece; vertices at the same place hold together"""
    _, same = np.unique(np.round(P * 1e4).astype(np.int64), axis=0, return_inverse=True); same = same.ravel(); E = same[T]; label = np.arange(same.max() + 1)
    while True:
        low = label[E].min(1); new = label.copy(); [np.minimum.at(new, E[:, k], low) for k in range(3)]
        if (new == label).all(): break
        label = new
    used = np.unique(T); return [used[label[same[used]] == c] for c in np.unique(label[same[used]])]

def frame(tilt, turned):
    """axes of the wheel as columns: right, towards the top of the rim, out of the hub. Built: hub ahead, top of the rim towards the driver. Turned: half a turn about the upright axis, so the low spoke stays low"""
    a = np.radians(tilt); s = -1 if turned else 1
    return np.array([[s, 0, 0], [0, np.sin(a), np.cos(a)], [0, -s * np.cos(a), s * np.sin(a)]])

def between(a, b):
    """rotation from direction a to direction b"""
    v, c = np.cross(a, b), a @ b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)

def turn(path, tilt, to=None, at=None, floor=False, longer=0.):
    j, data = glb.load(path); data = bytearray(data); node = {n.get('name'): n for n in j['nodes'] if 'mesh' in n}; wheel = node.get('steering_wheel'); c = np.array(wheel['translation'] if wheel else at); A, B = frame(tilt, False), frame(to or tilt, True); R = B @ A.T; done = []
    def put(p, which, move, rot):
        P, N = (view(j, data, p['attributes'][k]) for k in ('POSITION', 'NORMAL')); P[which] = move(P[which].astype(float)); N[which] = N[which].astype(float) @ rot.T
        a = j['accessors'][p['attributes']['POSITION']]; a['min'], a['max'] = P.min(0).tolist(), P.max(0).tolist()
    if not wheel and any(np.ptp(u[:, 0]) > .35 and np.linalg.norm(u, axis=1).max() < .22 and steering.lean(u) > 0 for p in j['meshes'][node['cabin']['mesh']]['primitives'] for P in [view(j, data, p['attributes']['POSITION']) - c] for v in pieces(P, view(j, data, p['indices']).reshape(-1, 3).astype(int)) for u in [P[v]]): return [('already right', 0)]
    for p in j['meshes'][wheel['mesh']]['primitives'] if wheel else ():
        P = view(j, data, p['attributes']['POSITION']); put(p, np.arange(len(P)), lambda q: q @ R.T, R); done.append(('wheel', len(P)))
    for nm in ('cabin', 'dash'):
        for p in j['meshes'][node[nm]['mesh']]['primitives'] if nm in node else ():
            P = view(j, data, p['attributes']['POSITION']).astype(float); q = (P - c) @ A
            for v in pieces(P, view(j, data, p['indices']).reshape(-1, 3).astype(int)):
                u = q[v]; r = np.hypot(u[:, 0], u[:, 1])
                if floor and np.abs(u[:, 0]).max() < FOOT and u[:, 1].min() < -.4 and np.linalg.norm(u, axis=1).min() < .06:
                    top, foot = c + A @ (0, 0, -.03), None; w = P[v]; low = w[w[:, 1] < w[:, 1].min() + .08]; foot = (low.min(0) + low.max(0)) / 2; foot[0] = c[0]
                    d, e = foot - top, foot - (c + B @ (0, 0, -.03)); n, m = np.linalg.norm(d), np.linalg.norm(e); S = between(d / n, e / m)
                    def move(w): t = (w - top) @ d / n; return foot - e / m * ((n - t) * m / n)[:, None] + (w - top - t[:, None] * d / n) @ S.T
                    put(p, v, move, S); done.append(('column to the floor', len(v)))
                elif r.max() < REACH and BACK < u[:, 2].min() and NEAR < u[:, 2].max() < FRONT:
                    tube = longer and r.max() < .05 and np.ptp(u[:, 2]) > .05 and abs(u[:, 1].min() + u[:, 1].max()) < .024
                    def move(w): k = (w - c) @ A; k[:, 2] -= longer * (k[:, 2] < k[:, 2].mean()) if tube else 0; return k @ B.T + c
                    put(p, v, move, R); done.append(('longer column' if tube else 'piece', len(v)))
    glb.save(path, j, bytes(data)); return done

if __name__ == '__main__':
    shelf, only = sys.argv[1], sys.argv[2:]
    for name, how in CARS.items():
        if only and os.path.basename(name) not in only: continue
        for lod in ('', '_mid', '_far'):
            f = f'{shelf}/vehicles/{name}{lod}.glb'
            if not os.path.exists(f): continue
            if 'at' not in how and not steering.wrong([f])[0]: print(f'{name}{lod}: already right'); continue
            print(f'{name}{lod}:', ', '.join(f'{a} {n}' for a, n in turn(f, **how)) or 'no wheel in this one')
