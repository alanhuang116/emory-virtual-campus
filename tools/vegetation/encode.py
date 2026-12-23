"""PNG levels made by pack_tiles.py and pack_bark.py -> KTX2 arrays (ETC1S), each in two files.

`<name>_half.ktx2` has every level but the largest: that is what a visitor waits for.  `<name>_top.ktx2` has the largest alone; the game fetches it
a moment after the start and lays it on top (src/world/vegetation/data.ts, refine).  `<name>_fine.ktx2`, leaves only, is the level above that one, for `high` and `ultra`.
    python -I -X utf8 tools/vegetation/encode.py [leaf leafn bark barkn] [--fine] [--out folder]
"""
import glob, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); WORK = os.path.join(ROOT, '.cache', 'vegetation'); TOKTX = os.path.join(ROOT, '.cache', 'tools', 'ktx', 'app', 'bin', 'toktx.exe')
# folder and names of the PNG files (layer, level), number of levels, transfer curve, quality
ARRAYS = dict(leaf=('pack', 'c_{0:03d}_{1}.png', 7, 'srgb', 225), leafn=('pack', 'n_{0:03d}_{1}.png', 6, 'linear', 175), bark=('packb', 'c{0}_{1}.png', 8, 'srgb', 190), barkn=('packb', 'n{0}_{1}.png', 8, 'linear', 150))


def encode(name, part, out):
    folder, pattern, levels, oetf, q = ARRAYS[name]; folder += '_fine' * (part == 'fine'); f = lambda layer, level: os.path.join(WORK, folder, pattern.format(layer, level)); n = 0
    while os.path.exists(f(n, 0)): n += 1
    which = [0] if part != 'half' else list(range(1, levels)); tmp = os.path.join(WORK, folder, f'{name}_{part}.ktx2'); lst = os.path.join(WORK, folder, f'{name}_{part}.txt')
    open(lst, 'w', newline='\n').write('\n'.join(f(i, l) for i in range(n) for l in which))
    r = subprocess.run([TOKTX, '--t2', '--layers', str(n), *(['--mipmap', '--levels', str(len(which))] if len(which) > 1 else []), '--assign_oetf', oetf, '--target_type', 'RGBA', '--encode', 'etc1s', '--clevel', '3', '--qlevel', str(q), '--threads', '6', tmp, '@' + lst], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'{name}_{part}: ' + r.stderr[-2000:] + r.stdout[-500:])
    to = os.path.join(out, f'{name}_{part}.ktx2'); os.replace(tmp, to); return f'{name}_{part}.ktx2  {n} layers  {os.path.getsize(to) / 1e6:.2f} MB'  # in one step: somebody may be loading it


if __name__ == '__main__':
    a = sys.argv[1:]; out = os.path.join(ROOT, 'public', 'assets', 'vegetation')
    if '--out' in a: i = a.index('--out'); out = os.path.abspath(a[i + 1]); del a[i:i + 2]
    fine = '--fine' in a; a = [n for n in a if n != '--fine']; os.makedirs(out, exist_ok=True)
    with ThreadPoolExecutor(3) as ex:
        for line in ex.map(lambda j: encode(*j, out), [(n, p) for n in a or ARRAYS for p in (('fine',) if fine else ('half', 'top'))]): print(line, flush=True)
