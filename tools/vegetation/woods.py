"""Packs the trees for the game: world/trees.bin.gz and vegetation/placement.bin.gz (assign.py) become
  vegetation/woods.bin.gz       the trees of the campus and those of the ring that are drawn from afar (what the first picture needs)
  vegetation/woods_ring.bin.gz  the other trees of the ring, fetched when the visitor is already walking

  python -I -X utf8 tools/vegetation/woods.py        after assign.py

What cannot be found out from above comes from tools/vegetation/edits.json (planted.py).

Layout, read by src/world/vegetation/woods.ts: u32 trees in both files, trees in this one, trees of the campus, cells, lifted trees; u16 key of every cell of 40 m ((floor(x / 40) + 64) * 128 + floor(z / 40) + 64), u16 number of every lifted tree;
u8 trees in every cell, then byte by byte for all trees: x, z in the cell (campus 1/20 m, low bytes; ring 1/4 m), height (1/4 m), radius (0.07 m), model, crowding, crown base (as in placement.bin); for the campus the high bits of x and z (2 + 2); lift (1/20 m).
Trees lie cell by cell, the cells of a block of 160 m together, and in a cell in the order in which they are left out in the distance (rankOf in plants.ts), which hangs on their place: whoever changes the steps must keep both sides alike.
"""
import gzip, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from planted import planted

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); A = os.path.join(ROOT, 'public', 'assets'); V = os.path.join(A, 'vegetation')
T = planted(); x, z, h, r, model, crowd, base, lift, N, C, M = (T[k] for k in ('x', 'z', 'h', 'r', 'model', 'crowd', 'base', 'lift', 'N', 'C', 'M')); core = np.arange(N) < C; keep = model != 255


def hashed(a, c, s):
    n = (np.round(a * 20).astype(np.int64) * 374761393 + np.round(c * 20).astype(np.int64) * 668265263 + s * 1274126177) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return (n ^ (n >> 16)) / 4294967296
def rank(a, c):
    n = (np.minimum(65535, np.floor(hashed(a, c, 2) * 65536)).astype(np.int64) * 668265263 + 91 * 2654435761) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; n = ((n ^ (n >> 15)) * 2246822519) & 0xffffffff; return ((n ^ (n >> 16)) >> 8) & 255


def part(sel, step, n, coarse):
    """Trees of one step size in their final order: cells, trees per cell, bytes."""
    i = np.flatnonzero(sel); X, Z = np.round(x[i] / step).astype(np.int64), np.round(z[i] / step).astype(np.int64); cx, cz = X // n, Z // n; o = np.lexsort((rank(X * step, Z * step), cz, cx, cz >> 2, cx >> 2)); i, X, Z, cx, cz = i[o], X[o], Z[o], cx[o], cz[o]
    key = (cx + 64) * 128 + cz + 64; first = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); count = np.diff(np.r_[first, len(key)]); assert count.max(initial=0) < 256 and np.all((cx > -64) & (cx < 64) & (cz > -64) & (cz < 64))
    u, v = X - cx * n, Z - cz * n; q = lambda a, k: (np.round(a / k) * k).clip(0, 255).astype(np.uint8); f = 2 if coarse else 1; low = np.ceil(base[i] / (5 if coarse else 2)) * (5 if coarse else 2)
    return i, key[first].astype(np.uint16), count.astype(np.uint8), [(u & 255).astype(np.uint8), (v & 255).astype(np.uint8), q(h[i] * 4, f), q(r[i] / .07, f), model[i], q(crowd[i].astype(float), 17 if coarse else 9), low.clip(0, 255).astype(np.uint8)], ((u >> 8) | ((v >> 8) << 2)).astype(np.uint8)


def write(name, parts, campus):
    ids = np.concatenate([p[0] for p in parts]); up = np.flatnonzero(lift[ids] > 0); keys, counts = np.concatenate([p[1] for p in parts]), np.concatenate([p[2] for p in parts]); assert len(ids) < 65536 or not len(up)
    out = np.array([int(keep.sum()), len(ids), campus, len(keys), len(up)], np.uint32).tobytes() + keys.tobytes() + up.astype(np.uint16).tobytes() + counts.tobytes() + b''.join(np.concatenate([p[3][k] for p in parts]).tobytes() for k in range(7)) + (parts[0][4].tobytes() if campus else b'') + np.round(lift[ids][up] * 20).astype(np.uint8).tobytes()
    f = os.path.join(V, name)
    with open(f, 'wb') as fh:
        with gzip.GzipFile(fileobj=fh, mode='wb', compresslevel=9, mtime=0) as g: g.write(out)
    print(f'{name}: {len(ids)} trees ({campus} of the campus) in {len(keys)} cells, {os.path.getsize(f) / 1024:.0f} KB')


rx, rz = np.round(x * 4) / 4, np.round(z * 4) / 4; often = rank(rx, rz) < 62  # KEEP in plants.ts: at most 0.24 of the trees stand for all of them in the distance
a = part(core & keep, .05, 800, False); write('woods.bin.gz', [a, part(~core & keep & often, .25, 160, True)], len(a[0])); write('woods_ring.bin.gz', [part(~core & keep & ~often, .25, 160, True)], 0)
