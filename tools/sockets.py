#!/usr/bin/env python3
"""Mounts that travel inside a model: nodes[0].extras.sockets of the GLB, {name: [[x, y, z], ...]} in the model's own metres.
Run again after a generator has rewritten a model. Only the JSON chunk changes; the geometry is left as it is.
  head    where a lamp's light leaves it
  grip    the middle of the fist          muzzle  where the fire comes out     port  where empty cases come out
  sights  rear dot, then tip of the front post    magazine  two corners (min, max) of the box that holds the part that comes off"""
import json, pathlib, struct, sys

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


if __name__ == '__main__':
    if sys.argv[1:] in (['--vehicles'], ['--check-vehicles']):
        files = list(vehicle_files())
        for path, sockets in files:
            if sys.argv[1] == '--vehicles':
                write(path, sockets, merge=True)
            check_vehicle(path, sockets)
        print(f'OK: {len(files)} vehicle GLBs')
    elif not sys.argv[1:]:
        for name, sockets in MODELS.items():
            write(ROOT / name, sockets)
            print(name, *sockets)
    else:
        sys.exit('usage: sockets.py [--vehicles | --check-vehicles]')
