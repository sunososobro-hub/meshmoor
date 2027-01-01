"""Reproduce the fixed ten-model A1 comparison, using local Three.js and Chromium."""
import argparse
import base64
import json
from pathlib import Path
from statistics import median
from urllib.parse import unquote, urlsplit
from mimetypes import guess_type

from playwright.sync_api import sync_playwright

SAMPLES = {
    'buildings/house_tin': '鐵皮屋',
    'civic/fire_station': '消防局',
    'handheld/camera': '相機',
    'lighting/hex_lantern_post': '六角燈柱',
    'outdoor/picnic_table': '野餐桌',
    'shops/supermarket': '超市',
    'signs/shop_sign_01': '店面招牌',
    'street/bus_stop': '公車站',
    'temple/jinlu_furnace': '金爐',
    'vehicles/scooter': '機車',
}
MODELS = {f'styles/taiwan/lowpoly/{k}.glb': v for k, v in SAMPLES.items()}


def compare(out, three, chrome, rounds=8, frames=30):
    report = json.loads((out / 'report.json').read_text())
    sources = {}
    models = []
    for i, (path, name) in enumerate(MODELS.items()):
        row = report[path]
        urls = [f'/{i}-a.glb', f'/{i}-b.glb']
        sources[urls[0]] = Path(path)
        sources[urls[1]] = out / path if row['status'] == 'candidate' else Path(path)
        models.append(dict(name=name, path=path, urls=urls,
                           tris=[row[k]['triangles'] for k in ('before', 'after')]))

    data = render(three, chrome, sources, Path(__file__).with_suffix('.js'),
                  dict(models=models, rounds=rounds, frames=frames))
    (out / 'comparison.jpg').write_bytes(base64.b64decode(data.pop('sheet')))
    data['median_fps'] = {v: median(b['fps'] for b in data['blocks'] if b['version'] == v)
                          for v in ['before', 'after']}
    (out / 'benchmark.json').write_text(json.dumps(data, indent=2)+'\n')
    print(data['renderer'], data['median_fps'])
    for path, record in data['models'].items():
        print(path, record['changedPixels'])


def render(three, chrome, sources, script, args):
    scripts = {f'/{path}': three / path for path in [
        'build/three.module.js', 'examples/jsm/loaders/GLTFLoader.js',
        'examples/jsm/utils/BufferGeometryUtils.js']}
    sources.update(scripts)

    def serve(route):
        path = unquote(urlsplit(route.request.url).path)
        if path == '/':
            return route.fulfill(content_type='text/html', body=(
                '<!doctype html><meta charset=utf-8><script type=importmap>'
                '{"imports":{"three":"/build/three.module.js"}}</script>'))
        if path not in sources:
            return route.abort()
        mime = 'text/javascript' if path.endswith('.js') else guess_type(path)[0] or 'model/gltf-binary'
        route.fulfill(path=sources[path], content_type=mime)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chrome, args=[
            '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        page = browser.new_page()
        page.route('**/*', serve)
        page.goto('http://localhost/')
        js = script.read_text()
        data = page.evaluate(js, args)
        data['chromium'] = browser.version
        browser.close()
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--three', type=Path, required=True)
    parser.add_argument('--chrome', required=True)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    compare(args.out, args.three, args.chrome)
