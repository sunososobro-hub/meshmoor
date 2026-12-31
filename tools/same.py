#!/usr/bin/env python3
"""Refactor gate (#447): run one model script from two versions of tools/ and check that everything it writes is the same.
  python3 tools/same.py --need styles/taiwan/lowpoly -- python3 tools/street/build.py
  python3 tools/same.py --base <ref> --need <folder or file> ... -- <command>
Checks out --base (default origin/main) twice and the current commit once, each in a throwaway worktree with tools/ and the --need paths,
runs the command in each, and compares what it wrote there. The base runs twice so that a script that never gives the same file twice is
reported as such and not blamed on the refactor. Commit first: uncommitted changes are not seen. Scripts must write inside the repository.
Exit 0 `SAME`; 1 `DIFFERENT`; 2 could not judge (command failed, nothing written, or the base differs from itself)."""
import argparse, hashlib, json, os, shutil, struct, subprocess, sys, tempfile

GLB, JSON, BIN = 0x46546C67, 0x4E4F534A, 0x004E4942
IGNORE = ('tools/', '.git')                              # code is what changed; only what it writes counts

def git(*a, cwd=None):
    r = subprocess.run(['git', *a], cwd=cwd, capture_output=True, text=True)
    if r.returncode: raise SystemExit(f"git {' '.join(a)}: {r.stderr.strip()[-300:]}")
    return r.stdout

def glb(data):
    """(json, bin) of a binary glTF; raises ValueError when it is cut short or not one"""
    if len(data) < 20: raise ValueError('too short')
    magic, version, total = struct.unpack_from('<III', data)
    if magic != GLB or version != 2 or total != len(data): raise ValueError('bad header')
    out, at = {}, 12
    while at + 8 <= total:
        size, kind = struct.unpack_from('<II', data, at); at += 8
        if at + size > total: raise ValueError('chunk runs past the end')
        out[kind] = data[at:at + size]; at += size
    if JSON not in out: raise ValueError('no JSON chunk')
    return json.loads(out[JSON]), out.get(BIN, b'')

def differs(a, b, path=''):
    """None when two files hold the same thing, else a short reason. A glb may differ in asset.generator, which names the script."""
    if a == b: return None
    if not path.endswith('.glb'): return f'{len(a)} -> {len(b)} bytes'
    try: (ja, ba), (jb, bb) = glb(a), glb(b)
    except ValueError as e: return f'unreadable glb: {e}'
    for j in (ja, jb): j.get('asset', {}).pop('generator', None)
    keys = [k for k in sorted({*ja, *jb}) if ja.get(k) != jb.get(k)]
    if ba != bb: keys.append(f'binary data ({len(ba)} -> {len(bb)} bytes)')
    return ', '.join(keys) or None

def compare(A, B):
    """{path: reason} for two {path: bytes}"""
    out = {}
    for p in sorted({*A, *B}):
        why = 'only in the new version' if p not in A else 'missing in the new version' if p not in B else differs(A[p], B[p], p)
        if why: out[p] = why
    return out

def checkout(ref, where, need):
    git('worktree', 'add', '--no-checkout', '--detach', '-f', where, ref)
    git('sparse-checkout', 'set', '--no-cone', '/tools/', *('/' + n.strip('/') for n in need), cwd=where)
    git('checkout', '-q', '--detach', ref, cwd=where)

def snapshot(where):
    out = {}
    for d, dirs, files in os.walk(where):
        dirs[:] = [x for x in dirs if x not in ('.git', '__pycache__')]
        for f in files:
            p = os.path.relpath(os.path.join(d, f), where).replace(os.sep, '/')
            if not p.startswith(IGNORE):
                with open(os.path.join(d, f), 'rb') as h: out[p] = h.read()
    return out

def run(ref, where, need, cmd, timeout):
    """what the command added or changed, plus the outputs it rewrote with equal bytes (seen by their new mtime)"""
    checkout(ref, where, need); before = snapshot(where); old = {}
    for p in before: os.utime(os.path.join(where, p), (1, 1))
    try: r = subprocess.run(cmd, cwd=where, capture_output=True, text=True, timeout=timeout, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONHASHSEED': '0'})
    except subprocess.TimeoutExpired: raise RuntimeError(f'{ref[:9]}: no end after {timeout} s')
    if r.returncode: raise RuntimeError(f'{ref[:9]}: exit {r.returncode}\n{(r.stderr or r.stdout)[-1200:]}')
    after = snapshot(where)
    wrote = {p: b for p, b in after.items() if p not in before or os.stat(os.path.join(where, p)).st_mtime != 1}
    gone = {p for p in before if p not in after}
    if gone: raise RuntimeError(f'{ref[:9]}: deleted {sorted(gone)[:3]}')
    return wrote

def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if '--' not in argv: raise SystemExit(__doc__)
    cut = argv.index('--'); cmd = argv[cut + 1:]
    ap = argparse.ArgumentParser(); ap.add_argument('--base', default='origin/main'); ap.add_argument('--head', default='HEAD')
    ap.add_argument('--need', nargs='*', default=[]); ap.add_argument('--timeout', type=int, default=1800); a = ap.parse_args(argv[:cut])
    if not cmd: raise SystemExit('no command after --')
    base, head = (git('rev-parse', '--verify', r + '^{commit}').strip() for r in (a.base, a.head))
    top = tempfile.mkdtemp(prefix='same-'); trees = {n: os.path.join(top, n) for n in ('base', 'again', 'head')}
    try:
        got = {n: run(head if n == 'head' else base, w, a.need, cmd, a.timeout) for n, w in trees.items()}
    except RuntimeError as e: print('CANNOT JUDGE', e); return 2
    finally:
        for w in trees.values(): subprocess.run(['git', 'worktree', 'remove', '--force', w], capture_output=True)
        shutil.rmtree(top, ignore_errors=True); subprocess.run(['git', 'worktree', 'prune'], capture_output=True)
    if not got['base']: print('CANNOT JUDGE the command wrote nothing inside the repository'); return 2
    shaky = compare(got['base'], got['again'])
    if shaky: print('CANNOT JUDGE the base does not repeat itself:'); [print(f'  {p}: {w}') for p, w in shaky.items()]; return 2
    bad = compare(got['base'], got['head'])
    for p, w in bad.items(): print(f'  {p}: {w}')
    digest = hashlib.sha256(b''.join(p.encode() + hashlib.sha256(b).digest() for p, b in sorted(got['head'].items()))).hexdigest()[:12]
    print(f"{'DIFFERENT' if bad else 'SAME'} {len(got['base'])} files, {base[:9]} -> {head[:9]}, {digest}")
    return int(bool(bad))

if __name__ == '__main__': sys.exit(main())
