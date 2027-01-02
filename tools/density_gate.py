#!/usr/bin/env python3
"""Keeps a pull request from adding blurred or pulled surfaces (#586; docs/pbr-gate.md). Only what changed since BASE is looked at. Needs numpy and pillow.
  BASE=<commit> tools/density_gate.py [--dry-run] [--px-slack .5] [--pull-slack .05] [--safe 512] [--min-area .1]
Red: a new model, or a changed one, has a blurred or pulled surface (the numbers of tools/density_check.py) that it did not have at BASE. What was already that bad at BASE stays allowed, as
far as its area goes, so a rename, a move or a split of a material changes nothing, and neither of them can be used to make something worse. Registered exceptions: tools/pbr/blur_ok.json.
Judged by the size of the picture file. That the picture itself holds less than its size (#584) is only listed. Also only listed: a surface that is
nothing but pulled while even its blurriest way has --safe pixels per metre, and a material with under --min-area square metres too much. px-slack and pull-slack are the measuring error. Exit 1 = red, 0 = fine or --dry-run."""
import argparse, json, os, subprocess, sys
import budget, density_check as check
from base import density

SLACK = .1                          # a tenth: rounding of quantized UVs and corners, not a worse surface
OPTIONS = {'px': density.PX, 'pull': density.PULL, 'reach': 3., 'view': 10., 'scale': {},
           'px_slack': .5, 'pull_slack': .05, 'safe': 512., 'min_area': .1}

def limits(o):
    """where it really turns red: the asked numbers less the measuring error"""
    return dict(o, px=o['px'] - o['px_slack'], pull=o['pull'] + o['pull_slack'])

def exceptions(root):
    """[{file, material, why}] from tools/pbr/blur_ok.json; one without a reason counts for nothing"""
    try:
        with open(os.path.join(root, 'tools/pbr/blur_ok.json'), encoding='utf-8') as f: got = json.load(f)
    except FileNotFoundError: return []
    return [e for e in got if str(e.get('why', '')).strip()]

def name(row): return row['material'].partition(' ')[2] or row['material']

def mine(pieces, row): return [q for q in pieces if (q['file'], q['material']) == (row['file'], row['material'])]

def level(q, o): return min(q['low'], o['px']), max(q['pull'], o['pull'])     # what is good enough is all the same

def judge(old, now, o=OPTIONS):
    """(material rows of now, each with the piece that is too much) for (rows, pieces) before and after"""
    credit = [dict(q, left=q['area'] * q['bad']) for q in old[1] if 'bad' in q]
    asks = []
    for r in now[0]:
        if r['state'] != check.BAD: continue
        units = [q for q in mine(now[1], r) if q['state'] == check.BAD] or [r]
        asks += [(r, q) for q in units]
    red = {}
    for r, q in sorted(asks, key=lambda t: (level(t[1], o)[0], -level(t[1], o)[1], t[0]['file'], t[0]['material'])):
        low, pull = level(q, o); need = q['area'] * q['bad']
        fits = [c for c in credit if low >= level(c, o)[0] * (1 - SLACK) and pull <= level(c, o)[1] * (1 + SLACK)
                and (c['file'] == q['file'] or c['content'] == q['content'])]          # another file only with the very same picture: that is a move
        if sum(c['left'] for c in fits) * (1 + SLACK) < need: red.setdefault((r['file'], r['material']), (r, q)); continue
        for c in sorted(fits, key=lambda c: (c['file'] != q['file'], c['material'] != q['material'])):
            took = min(c['left'], need); c['left'] -= took; need -= took
    return list(red.values())

def spare(red, now, o=OPTIONS):
    """(red, [(row, piece, why it is only listed)]): pulled but sharp every way, or too little of it to matter"""
    m = limits(o); stop, watch = [], []
    for r, q in red:
        units = [u for u in mine(now[1], r) if u['state'] == check.BAD] or [r]
        area = sum(u['area'] * u['bad'] for u in units)
        if all(u['low'] >= m['px'] and u['worst'] >= o['safe'] - o['px_slack'] for u in units):
            watch.append((r, q, f'只是拉長 {q["pull"]:.1f} 倍，最糊方向也有 {o["safe"]:g} px/m 以上'))
        elif area < o['min_area']: watch.append((r, q, f'不合格面積 {area:.3f} m²，不到 {o["min_area"]:g}'))
        else: stop.append((r, q))
    return stop, watch

def entry(r):
    return json.dumps({'file': r['file'], 'material': name(r), 'why': ''}, ensure_ascii=False)

def message(r, q, o):
    low, pull = q['low'], q['pull']; m = limits(o); said = []
    if low < m['px']: said.append(f'只有 {low:.0f} px/m，要 {o["px"]:g}')
    if pull > m['pull']: said.append(f'拉長 {pull:.2f} 倍，最多 {o["pull"]:g}')
    if not said: said.append(f'{q["bad"]:.0%} 的面積不到 {o["px"]:g} px/m 或拉長超過 {o["pull"]:g} 倍')
    fix = []
    if low < m['px']:
        times = o['px'] / low; size = max(q['width'], q['height']); fix.append(f'貼圖多鋪 {times:.1f} 倍，或換大圖（約 {size * times:.0f} px）')
    if pull > m['pull']: fix.append('把 UV 拉回接近正方')
    where = f'〔{q["part"]}〕' if q.get('part') else ''
    return f'`{r["file"]}` 材質 `{name(r)}`{where}：' + '；'.join(said) + '。修法：' + '，'.join(fix or ['多鋪幾次或換大圖']) + f'；看起來沒問題或看不到近處，就登錄例外：在這個 PR 的 tools/pbr/blur_ok.json 陣列加一行並填 why（留空不算）：`{entry(r)}`'

def skipped(path, have):
    """copies made from a model that is judged itself"""
    return path.startswith('phone/') or check.main_file(path) != path and check.main_file(path) in have

def run(root, base, o=OPTIONS):
    """(red, listed only: exceptions used, red by the real detail of the picture, not checked; number of models looked at; spared)"""
    every = set(budget.assets(root)); paths = [p for p in check.touched(root, base) if not skipped(p, every)]
    gone = subprocess.run(['git', '-C', root, 'diff', '--no-renames', '--diff-filter=D', '--name-only', '-z', base], capture_output=True, check=True).stdout.decode().split('\0')
    read, then = check.Disk(root), check.Disk(root, base)
    before = [p for p in paths if then(p) is not None] + [p for p in gone if p.endswith('.glb') and p.startswith(tuple(d + '/' for d in budget.DIRS))]
    size = ['*']                                                      # every picture counts with the size of its file
    m = limits(o); old = check.measure_all(before, then, size, m); now = check.measure_all(paths, read, size, m)
    ok = exceptions(root); used = []; red = []
    def excused(r):
        e = next((e for e in ok if e.get('file') == r['file'] and e.get('material') in (name(r), r['material'])), None)
        if e: used.append((r, e['why']))
        return e
    stop, watch = spare(judge(old, now, m), now, o)
    for r, q in stop:
        if not excused(r): red.append((r, q))
    soft_file = os.path.join(root, 'tools/pbr/soft.json'); soft = []
    if os.path.exists(soft_file):
        with open(soft_file, encoding='utf-8') as f: soft = json.load(f)
    known = {(r['file'], r['material']) for r, *_ in red + used + watch}
    had = {r.get('content') for r in old[0]}; fresh = sorted({r['file'] for r in now[0] if r.get('content') and r['content'] not in had})
    real = []
    if fresh:                                                         # only pictures that are new: reading their real detail is the slow part
        was = check.measure_all(before, then, soft, m); is_ = check.measure_all(fresh, read, soft, m)
        real = [(r, q) for r, q in judge(was, is_, m) if (r['file'], r['material']) not in known]
    unread = [r for r in now[0] if r['state'] == check.UNREAD and not excused(r)]
    return red, used, real, unread, len(paths), watch

def main(argv=None):
    ap = argparse.ArgumentParser(prog='density_gate.py'); ap.add_argument('--root', default=budget.ROOT); ap.add_argument('--base', default=os.environ.get('BASE', '')); ap.add_argument('--dry-run', action='store_true'); 
    for k in ('px_slack', 'pull_slack', 'safe', 'min_area'): ap.add_argument('--' + k.replace('_', '-'), type=float, default=OPTIONS[k])
    a = ap.parse_args(argv); o = dict(OPTIONS, **{k: getattr(a, k) for k in ('px_slack', 'pull_slack', 'safe', 'min_area')})
    if not a.base.strip('0'): print('糊貼圖關卡：沒有 BASE，沒檢查'); return 0 if a.dry_run else 1
    try: red, used, real, unread, n, watch = run(a.root, a.base, o)
    except Exception as e:                                            # while it only lists, it must not stop anything either
        if not a.dry_run: raise
        print(f'糊貼圖關卡：沒檢查（{type(e).__name__}: {e}）'); return 0
    lines = [f'糊貼圖關卡：看了 {n} 個模型，不合格 {len(red)}、例外 {len(used)}、沒檢查 {len(unread)}' + ('（只列不擋）' if a.dry_run else '')]
    lines += ['- ❌ ' + message(r, q, o) for r, q in red]
    lines += ['- ❌ ' + check.line(r) + f'；要放行就在 tools/pbr/blur_ok.json 加一行並填 why：`{entry(r)}`' for r in unread]
    lines += [f'- 例外 `{r["file"]}` {name(r)}：{why}' for r, why in used]
    lines += [f'- 待看（圖本身糊，不擋）`{r["file"]}` 材質 `{name(r)}`：算上實際解析度只有 {q["low"]:.0f} px/m' for r, q in real]
    lines += [f'- 待看（不擋）`{r["file"]}` 材質 `{name(r)}`：{why}' for r, _, why in watch]
    print('\n'.join(lines))
    return 0 if a.dry_run or not (red or unread) else 1

if __name__ == '__main__': sys.exit(main())
