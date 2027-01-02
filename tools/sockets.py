#!/usr/bin/env python3
"""Mounts that travel inside a model: nodes[0].extras.sockets of the GLB, {name: [[x, y, z], ...]} in the model's own metres.
Run again after a generator has rewritten a model. Only the JSON chunk changes; the geometry is left as it is.
  head    where a lamp's light leaves it
  grip    the middle of the fist          muzzle  where the fire comes out     port  where empty cases come out
  sights  rear dot, then tip of the front post    magazine  two corners (min, max) of the box that holds the part that comes off
Cockpits (COCKPITS below, docs/vehicle-sockets.md): view_driver, steer_axis, wiper_*_axis, vehicle_footprint. `--check-cockpits` holds them against the geometry."""
import json, math, pathlib, struct, sys

import steering

ROOT = pathlib.Path(__file__).resolve().parent.parent
MODERN = 'styles/modern/realistic/weapons/'
LOW = 'styles/modern/lowpoly/'


def gun(muzzle, **more):
    return {'grip': [[0, 0, 0]], 'muzzle': [muzzle], **more}


MODELS = {
    'styles/taiwan/realistic/weapons/billhook.glb': {'grip': [[0, 0.075, 0]]},
    LOW + 'weapons/cleaver.glb': {'grip': [[0, 0.055, 0]]},
    LOW + 'sports_gear/bat.glb': {'grip': [[0, 0.09, 0]]},
    LOW + 'weapons/stick.glb': {'grip': [[0, 0.11, 0]]},
    MODERN + 'service_pistol.glb': gun([0, 0.0605, 0.15]),
    MODERN + 'service_rifle.glb': gun([0, 0.078, 0.58]),
    MODERN + 'worn_pistol.glb': gun([0, 0.0605, 0.158]),
    MODERN + 'worn_carbine.glb': gun([0, 0.078, 0.568]),
    MODERN + 'compact_smg.glb': gun([0, 0.078, 0.356], port=[[-0.02, 0.085, 0.06]],
                                    sights=[[0, 0.1285, 0.03], [0, 0.1405, 0.3]],
                                    magazine=[[-0.0135, -0.14, 0.06], [0.0135, 0.012, 0.12]]),
    MODERN + 'belt_mg.glb': gun([0, 0.078, 0.712], port=[[0, 0.044, 0.13]],
                                sights=[[0, 0.15, 0.004], [0, 0.15, 0.5695]],
                                magazine=[[0.0128, -0.12, 0.02], [0.11, 0.12, 0.17]]),
    'styles/taiwan/lowpoly/street/street_lamp.glb': {'head': [[0, 7.85, 1.95]]},
}

VEHICLES = 'styles/modern/realistic/vehicles/'
# What a game needs to hang the inside of a vehicle around the driver's eyes and to move it; added to what the generator wrote
COCKPITS = {
    VEHICLES + 'offroad_cockpit.glb': {
        'view_driver': [[0.36, 1.43, -0.65], [0.36, 1.43, 0.35]],
        'steer_axis': [[0.36, 1.115, 0.075], [0.36, 0.6455, 0.9579]],
        'wiper_l_axis': [[0.4306, 1.1888, 0.6237], [0.4306, 0.7988, -0.2963]],
        'wiper_r_axis': [[-0.1945, 1.1888, 0.6237], [-0.1945, 0.7988, -0.2963]],
        'vehicle_footprint': [[-0.925, 0, -2.03], [0.925, 0, 2.09]]},
    VEHICLES + 'moto_cockpit.glb': {
        'view_driver': [[0, 1.32, -0.36], [0, 1.32, 0.64]]},
}


def write(path, sockets, merge=False):
    data = path.read_bytes()
    size = struct.unpack_from('<I', data, 12)[0]
    doc = json.loads(data[20:20 + size])
    target = doc['nodes'][0].setdefault('extras', {})
    if merge:
        if all(target.get('sockets', {}).get(k) == v for k, v in sockets.items()):
            return  # idempotent; keep the whole GLB byte-for-byte
        target.setdefault('sockets', {}).update(sockets)
    else:
        target['sockets'] = sockets
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    rest = data[20 + size:]
    path.write_bytes(struct.pack('<3I', 0x46546C67, 2, 20 + len(text) + len(rest)) + struct.pack('<2I', len(text), 0x4E4F534A) + text + rest)


def vehicle_files():
    """The canonical near-model coordinates are used for all levels."""
    manifest = json.loads((ROOT / 'tools/vehicle_sockets.json').read_text())
    for name, sockets in manifest.items():
        for suffix in ('', '_mid', '_far'):
            path = ROOT / (name[:-4] + suffix + '.glb')
            yield path, sockets


def check_vehicle(path, sockets):
    data = path.read_bytes()
    size = struct.unpack_from('<I', data, 12)[0]
    doc = json.loads(data[20:20 + size])
    actual = doc['nodes'][0].get('extras', {}).get('sockets', {})
    if any(actual.get(k) != v for k, v in sockets.items()):
        raise ValueError(f'{path}: missing or changed vehicle sockets')
    for node in doc['nodes']:
        name = node.get('name', '')
        if name.startswith('wheel_') and 'mesh' not in node and 'translation' in node:
            if name not in sockets or any(abs(a - b) > 1e-5 for a, b in
                                           zip(sockets[name][0], node['translation'])):
                raise ValueError(f'{path}: {name} moved; review vehicle metadata')


NEAR = 0.0015       # an axis starts where its node has its origin, metres
FLAT = 0.15         # the rim keeps this close to the plane its axis stands on, as a share of its radius


def cockpit_faults(path):
    """What is missing in a cockpit, or does not fit its geometry: [text]. It is a car's with a `steering_wheel`, a motorcycle's with a `handlebar`"""
    doc, at = steering.head(path)
    nodes = {node.get('name', ''): node for node in doc.get('nodes', [])}
    sockets = {name: points for node in doc.get('nodes', []) for name, points in node.get('extras', {}).get('sockets', {}).items()}
    steered = next((name for name in (steering.NODE, 'handlebar') if name in nodes), None)
    faults = []

    def pair(name):
        points = sockets.get(name)
        if points is None:
            faults.append(f'no socket {name}')
        elif len(points) != 2 or any(len(p) != 3 or not all(isinstance(x, (int, float)) and math.isfinite(x) for x in p) for p in points) \
                or math.dist(*points) < 1e-3:
            faults.append(f'socket {name} is not two points apart')
        else:
            return points

    def axis(name, node):
        """the way it goes, one long: from the second point to the first, which is the origin of the node"""
        points = pair(name)
        if not points:
            return None
        if math.dist(points[0], nodes[node].get('translation', (0, 0, 0))) > NEAR:
            faults.append(f'{name} does not start at the origin of {node}')
        return [(a - b) / math.dist(*points) for a, b in zip(*points)]

    pair('view_driver')
    if not steered:
        return faults + [f'no node {steering.NODE} or handlebar']
    turn = axis('steer_axis', steered)
    if steered == steering.NODE:
        box = pair('vehicle_footprint')
        if box and not (box[1][0] > box[0][0] and box[1][2] > box[0][2]):
            faults.append('vehicle_footprint is not min, then max')
        if turn and 'mesh' in nodes[steered]:
            rim = []
            for p in steering.points(path, doc, at, nodes[steered]):
                along = sum(a * b for a, b in zip(p, turn))
                rim.append((math.sqrt(max(0, sum(x * x for x in p) - along * along)), abs(along)))
            radius = max(far for far, _ in rim)
            if max(along for far, along in rim if far > radius * .85) > radius * FLAT:
                faults.append('steer_axis is not the axis of the rim of steering_wheel')
    for name in nodes:
        if name.startswith('wiper'):
            axis(f'{name}_axis', name)
    return faults


def check_cockpits(paths=None):
    """every GLB called *cockpit* in the library; how many have a fault"""
    paths = [p for p in paths or steering.library(str(ROOT)) if 'cockpit' in pathlib.Path(p).name]
    bad = [(path, faults) for path in paths if (faults := cockpit_faults(path))]
    for path, faults in bad:
        print(f'{path}: {"; ".join(faults)} (docs/vehicle-sockets.md; tools/sockets.py writes them)')
    print(f'cockpits: {len(paths)} looked at, {len(bad)} wrong')
    return len(bad)


if __name__ == '__main__':
    if sys.argv[1:] in (['--vehicles'], ['--check-vehicles']):
        files = list(vehicle_files())
        for path, sockets in files:
            if sys.argv[1] == '--vehicles':
                write(path, sockets, merge=True)
            check_vehicle(path, sockets)
        print(f'OK: {len(files)} vehicle GLBs')
    elif sys.argv[1:2] == ['--check-cockpits']:
        sys.exit(1 if check_cockpits(sys.argv[2:]) else 0)
    elif not sys.argv[1:]:
        for name, sockets in MODELS.items():
            write(ROOT / name, sockets)
            print(name, *sockets)
        for name, sockets in COCKPITS.items():
            write(ROOT / name, sockets, merge=True)
            print(name, *sockets)
    else:
        sys.exit('usage: sockets.py [--vehicles | --check-vehicles | --check-cockpits [file.glb ...]]')
