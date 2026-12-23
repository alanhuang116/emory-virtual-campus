"""Builds every texture of the building material and encodes it.   .cache/tools/venv/Scripts/python.exe -X utf8 tools/buildings/textures/build.py [step…]
Steps: marble layers macro noise rooms encode (default: all, in that order; each can run on its own; `rooms` needs a GPU and about two minutes).

Each array is two files: <name>_half.ktx2 with every level but the largest, which is all that the start needs, and <name>_top.ktx2 with the largest alone, loaded while the game runs. <name>_mini.ktx2: a quarter of the size, for the smallest devices.
  albedo        array, sRGB: 8 marbles, then LAYERS; plain RGB        normal       array: layers with relief, X in RGB, Y in A
  walls         array, sRGB, 2048×1024: the seven complete marble walls as seen from a distance (same slabs as the near shader draws)
  rooms         array, sRGB, 512²: the rooms behind the windows (rooms.py), a leaded window and the tree line that glass mirrors (panes.py)
  slabs.bin.gz  every slab of the seven walls, 8 bytes each (layout.py)  macro.ktx2   large soft patterns: R clouds, G vertical runs, B blotches, A fine grain
"""
import gzip, json, os, subprocess, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from noise import blur, clouds, fbm, grid, save, srgb
import cv2

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../..'))
TMP = os.path.join(ROOT, '.cache/work/bmat/tex'); OUT = os.environ.get('OUT') or os.path.join(ROOT, 'public/assets/buildings'); os.makedirs(TMP, exist_ok=True); os.makedirs(OUT, exist_ok=True)
RELIEF = ['stucco', 'concrete_boards', 'brick', 'shingle', 'slate', 'granite_ashlar']


def marble():
    from marble import sheet, KINDS
    for f in os.listdir(TMP):
        if f[0] == 'a' and f[1:3].isdigit() and int(f[1:3]) < len(KINDS): os.remove(f'{TMP}/{f}')
    for i, (k, s) in enumerate(KINDS): c, r = sheet(k, 1024, s); save(f'{TMP}/a{i:02d}_{k}.png', srgb(c)); print(k, c.reshape(-1, 3).mean(0).round(3))


def layers():
    from layers import LAYERS, normal
    from marble import KINDS
    info = {}
    for f in os.listdir(TMP):
        if f.endswith('.png') and (f[0] == 'n' or f[0] == 'a' and f[1:3].isdigit() and int(f[1:3]) >= len(KINDS)): os.remove(f'{TMP}/{f}')
    for i, (k, f) in enumerate(LAYERS):
        c, h, S = f(1024); save(f'{TMP}/a{i + len(KINDS):02d}_{k}.png', srgb(c)); info[k] = dict(albedo=i + len(KINDS), size=S, mean=[round(float(v), 4) for v in c.reshape(-1, 3).mean(0)])
        if k in RELIEF: nm = normal(h, S); save(f'{TMP}/n{RELIEF.index(k):02d}_{k}.png', nm * .5 + .5); info[k]['normal'] = RELIEF.index(k)
    for i, (k, _) in enumerate(KINDS): info[f'marble_{k}'] = dict(albedo=i, size=1.28)
    json.dump(info, open(f'{TMP}/layers.json', 'w'), indent=1); print(json.dumps(info))


def macro():
    from marble import sheet, KINDS
    from layout import all_walls, bake
    S = [sheet(k, 1024, s)[0] for k, s in KINDS]; Ws = all_walls(); Ls = [w.pack() for w in Ws]
    T = [w.table() for w in Ws]; raw = np.array([len(t) for t in T], '<u4').tobytes() + b''.join(t.tobytes() for t in T); os.makedirs(f'{TMP}/out', exist_ok=True); z = gzip.compress(raw, 9, mtime=0); open(f'{TMP}/out/slabs.bin.gz', 'wb').write(z); print('slabs', [len(t) for t in T], len(z), 'bytes; they reach the game with the next `encode`')
    for i, L in enumerate(Ls): im = bake(L, S, i); save(f'{TMP}/w{i}.png', srgb(im)); save(f'{TMP}/v{i}.png', srgb(im.reshape(512, 2, 1024, 2, 3).mean((1, 3)))); print('wall', i, im.mean((0, 1)).round(3))


def noise():
    n = 512; x, y = grid(n); f = lambda a: np.clip(.5 + a, 0, 1)
    cloud = clouds(n, 3, 1.8, 401); runs = .62 * fbm(x, y, 26, 2, 4, .62, 402) + .38 * fbm(x, y, 60, 5, 3, .6, 403) + .25 * fbm(x, y, 3, 2, 3, .5, 404)
    blot = clouds(n, 8, 1.6, 405); r = np.random.default_rng(406); fine = blur(r.standard_normal((n, n)).astype(np.float32), .8); fine /= fine.std()
    eq = lambda a, s: f((a - a.mean()) / a.std() * s); save(f'{TMP}/macro.png', np.dstack([eq(cloud, .17), eq(runs, .17), eq(blot, .17), eq(fine, .17)]))


def rooms():
    here = os.path.dirname(os.path.abspath(__file__)); os.makedirs(f'{TMP}/../rooms', exist_ok=True)
    for f in ('rooms.py', 'panes.py'): subprocess.run([sys.executable, '-X', 'utf8', f'{here}/{f}', f'{TMP}/../rooms'], check=True, stdout=subprocess.DEVNULL)


def encode(only=os.environ.get('ONLY', '')):
    """All arrays, or with ONLY=rooms (part of a name) just those. Everything goes to a folder of its own; the finished files then take the place of the old ones together."""
    rm = [f'{TMP}/../rooms/{n}.png' for n in 'office_a office_b meeting class_a class_b lab stacks reading lobby corridor bedroom_a bedroom_b lounge hall stained trees'.split()]
    ls = lambda p: [f'{TMP}/{f}' for f in sorted(os.listdir(TMP)) if f.startswith(p) and f.endswith('.png')]; exe = next(os.path.join(d, f) for d, _, fs in os.walk(f'{ROOT}/.cache/tools/ktx/app') for f in fs if f in ('toktx', 'toktx.exe'))
    alb, nor, out = ls('a'), ls('n'), f'{TMP}/out'; os.makedirs(out, exist_ok=True)
    half = lambda n, *a: ['node', f'{ROOT}/tools/ktx.mjs', f'{out}/{n}.ktx2', *a]
    top = lambda n, q, files, *a: [exe, '--t2', *(a or ('--assign_oetf', 'srgb')), '--layers', str(len(files)), '--encode', 'etc1s', '--clevel', '2', '--qlevel', str(q), '--', f'{out}/{n}.ktx2', *files]
    jobs = {'albedo_half': half('albedo_half', '--size', '512', '--q', '100', *alb), 'albedo_top': top('albedo_top', 90, alb), 'normal_half': half('normal_half', '--normal', '--linear', '--size', '512', '--q', '80', *nor),
            'normal_top': top('normal_top', 70, nor, '--assign_oetf', 'linear', '--normal_mode', '--normalize'), 'walls_half': half('walls_half', '--q', '100', *ls('v')), 'walls_top': top('walls_top', 90, ls('w')),
            'rooms_half': half('rooms_half', '--size', '256', '--q', '170', *rm), 'rooms_top': top('rooms_top', 170, rm), 'macro': half('macro', '--linear', '--uastc', '1', f'{TMP}/macro.png'),
            'albedo_mini': half('albedo_mini', '--size', '256', '--q', '110', *alb), 'macro_mini': half('macro_mini', '--linear', '--uastc', '1', '--size', '256', f'{TMP}/macro.png')}
    jobs = {k: v for k, v in jobs.items() if only in k}; run = [(k, subprocess.Popen(v, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)) for k, v in jobs.items()]; good = True
    for k, p in run:
        o = p.communicate()[0].decode(errors='replace').strip().splitlines(); good &= p.returncode == 0; print(f'{k:14s} {os.path.getsize(f"{out}/{k}.ktx2") / 1e6 if p.returncode == 0 else -1:.2f} MB', '' if p.returncode == 0 else '\n'.join(o[-6:]))
    if good: publish()   # qualities: 90 instead of 140 costs less than 1 dB and saves 15 %


def publish():
    """The files of one build belong together: slab list and pictures of the walls, for example."""
    for f in os.listdir(f'{TMP}/out'): os.replace(f'{TMP}/out/{f}', f'{OUT}/{f}')


if __name__ == '__main__':
    for s in sys.argv[1:] or ['marble', 'layers', 'macro', 'noise', 'rooms', 'encode']: t = time.time(); globals()[s](); print(f'[{s}] {time.time() - t:.1f} s')
