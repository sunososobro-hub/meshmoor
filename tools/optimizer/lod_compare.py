"""Render the fixed LOD sample set and benchmark completed WebGL frames."""
import argparse
import base64
import json
from pathlib import Path
from statistics import median

from compare import render

SAMPLES = {
    'civic/hospital': '醫院',
    'homes/sanheyuan': '三合院',
    'rural/factory': '工廠',
    'machines/tower_crane': '塔式起重機',
    'street/transmission_tower': '高壓電塔',
    'temple/dragon_column': '龍柱',
    'house_parts/utilities/water_tank': '水塔',
    'figures/maitreya': '彌勒佛像',
    'vehicles/scooter': '機車',
    'civic/metro_entrance': '捷運入口',
}
MODELS = {f'styles/taiwan/lowpoly/{k}.glb': v for k, v in SAMPLES.items()}


AUDIT_MODELS = {
    **{p: n for p, n in MODELS.items() if n in ('醫院', '工廠', '塔式起重機', '高壓電塔', '龍柱', '水塔')},
    'styles/taiwan/lowpoly/homes/highrise_apartment.glb': '高樓公寓',
    'styles/taiwan/lowpoly/street/traffic_light.glb': '紅綠燈',
    'styles/three-kingdoms/lowpoly/siege/ladder_cart.glb': '雲梯車',
    'styles/modern/realistic/apparitions/drowned_1.glb': '溺屍',
}


def compare(out, three, chrome, rounds, frames, audit=False):
    report = json.loads((out / ('audit.json' if audit else 'lod.json')).read_text())
    sources, models = {}, []
    for i, (path, name) in enumerate((AUDIT_MODELS if audit else MODELS).items()):
        row = report[path]
        urls = [f'/{i}-{j}.glb' for j in range(3)]
        if audit:
            sources[urls[0]] = Path(path)
            tris = [row['near']['draw_triangles']]
            for url, name_key in zip(urls[1:], ('mid', 'far')):
                if row[name_key]['status'] != 'accepted':
                    raise ValueError(f'{path} has no accepted {name_key}')
                sources[url] = out / 'accepted' / (path[:-4] + '_' + name_key + '.glb')
                tris.append(row[name_key]['metrics']['draw_triangles'])
            models.append(dict(name=name, path=path, urls=urls, tris=tris))
            continue
        for url, suffix in zip(urls, ('', '_mid', '_far')):
            sources[url] = out / (path[:-4] + suffix + '.glb')
        if sources[urls[0]].read_bytes() != Path(path).read_bytes():
            raise ValueError('near differs from original: ' + path)
        models.append(dict(name=name, path=path, urls=urls,
                           tris=[row[k]['triangles'] for k in ('near', 'mid', 'far')]))
    data = render(three, chrome, sources, Path(__file__).with_suffix('.js'),
                  dict(models=models, rounds=rounds, frames=frames, audit=audit))
    for key in ('sheet', 'preview'):
        (out / f'{key}.jpg').write_bytes(base64.b64decode(data.pop(key)))
    for path, item in data['models'].items():
        print(path, [round(min(v['iou'] for v in views), 3) for views in item['views']])
    if not rounds:
        (out / 'views.json').write_text(json.dumps(data, indent=2)+'\n')
        return
    for name, pairs in data['runs'].items():
        summary = {k: median(p[k]['fps'] for p in pairs) for k in ('original', 'lod')}
        summary['paired_percent'] = median((p['lod']['fps']/p['original']['fps']-1)*100 for p in pairs)
        data['summary'][name] = summary
        print(name, summary)
    (out / 'fps.json').write_text(json.dumps(data, indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--three', type=Path, required=True)
    parser.add_argument('--chrome', required=True)
    parser.add_argument('--rounds', type=int, default=10, help='0 for images only')
    parser.add_argument('--frames', type=int, default=20)
    parser.add_argument('--audit', action='store_true', help='benchmark the initial A4 batch')
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    compare(args.out, args.three, args.chrome, args.rounds, args.frames, args.audit)
