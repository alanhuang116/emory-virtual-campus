"""The distant ground as few triangles: every triangle is as large as the shape of the land allows.

  python -I -X utf8 -c "import sys; sys.path.insert(0, r'tools/ground'); import far; far.main()"

Reads the corrected heights (stage) and writes stage/ground/far.bin.gz for src/world/terrain/far.ts.  The core box comes twice: in cells of 64 m that keep to 30 cm (used some hundred
metres around the player; the detailed tiles take their place one by one) and in cells of 128 m that keep to 80 cm; the land around it in cells of 240 m.  Corners lie on whole metres of
the height grid, so heights need not be stored: the page looks them up.  Cells of one level share the corners on their common sides, therefore there are no cracks between them; where two
levels meet the page hangs a curtain from the coarser one.  Just behind a retaining wall the ground may lie anywhere between foot and top: the wall itself is a model of its own and hides
the slope.
File: u32 length of a JSON head {levels: [[side in metres, cells in a row, cells], …], cells, verts, tris}, the head, then per cell x0, y0 (i16, metres from the south-west corner of the
outer box), nv, nt (u16), then the bytes of all corners (metres east, then all metres north) and of all triangles (first corner, and the other two as differences), each as its own plane.
"""
import gzip
import json
import multiprocessing as mp
import pickle
import struct
import numpy as np
import shapely
from scipy import ndimage as ndi
from scipy.spatial import Delaunay
from gcommon import *
import cut

LEVELS, BIG, STEP = ((64, 1.5), (128, 4.0)), 240, 8  # side of a cell and its tolerance in units of `prepare`
RIM = .045  # metres; tolerance along the border of the core
MOST = 252  # corners of one cell: their numbers are stored in one byte
OX0, OY0, OX1, OY1 = -1700, -1500, 2100, 2300
CX0, CY0, CX1, CY1 = (int(v) for v in CORE)
G = {}


def prepare(stage=True):
    """Heights the triangles may take: low … high at every whole metre of the core, and at every 8 m outside."""
    H = cut.Ground(stage=stage).H.astype(np.float32); lo, hi = ndi.minimum_filter(H, 3), ndi.maximum_filter(H, 3); steep = ndi.binary_dilation(hi - lo > .55, iterations=1); er = np.where(steep, ndi.minimum_filter(H, 5), H)
    try:
        F = pickle.load(open(WORK + '/final.pkl', 'rb')); B = shapely.union_all([F['buildings'], F['floors']]).buffer(-1.2)
    except Exception as e:
        print('no buildings:', e); B = shapely.Polygon()
    shapely.prepare(B); r, c = np.mgrid[0:H.shape[0], 0:H.shape[1]]; free = shapely.contains_xy(B, X0 + c.ravel() * 1., Y1 - r.ravel() * 1.).reshape(H.shape)
    # paths and lawns people see must be right to a hand's breadth or two; the floor of the woods may be coarser
    tol = np.full(H.shape, .20, np.float32); wild = surface(H.shape); tol[wild] = .38; tol[steep] = np.maximum(tol[steep], .32); slope = np.hypot(*np.gradient(ndi.gaussian_filter(H, 1.5))); tol += np.clip(slope - .15, 0, .5) * .6
    G.update(H=H, er=er, tol=tol, free=free)


def surface(shape):
    """Woods and private gardens, on the height grid: nobody looks closely there."""
    import surface as S
    raw = np.frombuffer(gzip.open(fresh('world/surface.bin.gz')).read(), np.uint8)[-2880 * 2880:].reshape(2880, 2880); wild = np.isin(raw, [S.CODE[k] for k in S.CODE if 'wood' in k or 'private' in k or 'golf' in k])
    m = np.zeros(shape, bool); m[:1440, :1440] = wild[::2, ::2]; return ndi.binary_opening(m, iterations=3)


def line(h, lo, tol, free, fixed=()):
    """Corners along a side: indices into its nodes such that straight bits between them keep to the tolerance."""
    n = len(h); keep = sorted({0, n - 1, *fixed}); at = np.arange(n)
    while True:
        z = np.interp(at, keep, h[keep]); e = np.maximum(z - h - tol, lo - tol - z); e[free] = -1; e[keep] = -1; k = int(e.argmax())
        if e[k] <= 0: return keep
        keep = sorted({*keep, k})


def fill(cell):
    """Corners and triangles of one cell. cell = (x0, y0, w, h, step, border nodes [(a, b)], heights, low, tol, free) with arrays row 0 = south."""
    x0, y0, w, h, st, rim, H, lo, tol, free, zr = cell; ny, nx = H.shape; a, b = np.meshgrid(np.arange(nx) * st, np.arange(ny) * st); a, b = a.ravel().astype(float), b.ravel().astype(float); z = H.ravel(); l = lo.ravel(); t = tol.ravel(); f = free.ravel()
    pts = np.array(rim, float); val = np.array(zr, float); inner = (a > 0) & (a < w) & (b > 0) & (b < h); a, b, z, l, t, f = a[inner], b[inner], z[inner], l[inner], t[inner], f[inner]; used = np.zeros(len(a), bool); q = np.c_[a, b]
    for turn in range(60):
        D = Delaunay(pts, qhull_options='QJ Pp' if turn > 40 else 'Qbb Qc Qz'); s = D.find_simplex(q); T = D.transform[s]; d = np.einsum('ijk,ik->ij', T[:, :2], q - T[:, 2]); k = np.c_[d, 1 - d.sum(1)]; y = (val[D.simplices[s]] * k).sum(1)
        e = np.maximum(y - z - t, l - t - y); e[f | used | (s < 0) | ~np.isfinite(y)] = -1
        if e.max() <= 0 or len(pts) >= MOST: break
        # the worst place of every triangle whose error is among the larger ones
        o = np.argsort(-e); o = o[e[o] > max(0, e[o[0]] * .45)]; _, first = np.unique(s[o], return_index=True); new = o[np.sort(first)][:max(0, MOST - len(pts))]; used[new] = True; pts = np.r_[pts, q[new]]; val = np.r_[val, z[new]]
    tri = D.simplices; p, r, u = pts[tri[:, 0]], pts[tri[:, 1]], pts[tri[:, 2]]; area = (r[:, 0] - p[:, 0]) * (u[:, 1] - p[:, 1]) - (r[:, 1] - p[:, 1]) * (u[:, 0] - p[:, 0]); tri = np.where((area < 0)[:, None], tri[:, ::-1], tri)[np.abs(area) > 1e-6]
    return x0, y0, pts.astype(int), tri


def order(pts, tri):
    """Corners from south to north, triangles by their lowest corner: that is what compresses best."""
    o = np.lexsort((pts[:, 0], pts[:, 1])); back = np.empty(len(o), int); back[o] = np.arange(len(o)); pts = pts[o]; tri = back[tri]; k = tri.argmin(1); tri = np.stack([tri[np.arange(len(tri)), (k + i) % 3] for i in range(3)], 1); return pts, tri[np.lexsort((tri[:, 1], tri[:, 0]))]


def core(size, loose, big):
    """Cells of the core box with their rims, row 0 = south, and the corners on the lines between them. big: places on the outer rim where the cells around the core have a corner."""
    S = lambda A: A[::-1]; h, l, t, f = S(G['H']), S(G['er']), S(G['tol']) * loose, S(G['free']); n = h.shape[0] - 1; cuts = [*range(0, n, size), n]; rows, cols, out = {}, {}, []
    for v in cuts:  # sides that run east (v = metres north of the corner) and sides that run north
        for a, b in zip(cuts, cuts[1:]):
            if v in (0, n):  # the rim of the core, where the detailed tiles meet the land around them: as exact as the tiles
                fix = [k - a for k in big if a < k < b]; rows[v, a], cols[v, a] = ([a + k for k in line(q, q, np.full(b - a + 1, RIM), np.zeros(b - a + 1, bool), fix)] for q in (h[v, a:b + 1], h[a:b + 1, v])); continue
            rows[v, a] = [a + k for k in line(h[v, a:b + 1], l[v, a:b + 1], t[v, a:b + 1], f[v, a:b + 1])]; cols[v, a] = [a + k for k in line(h[a:b + 1, v], l[a:b + 1, v], t[a:b + 1, v], f[a:b + 1, v])]
    for c, d in zip(cuts, cuts[1:]):
        for a, b in zip(cuts, cuts[1:]):
            rim = sorted({(u, c) for u in rows[c, a]} | {(u, d) for u in rows[d, a]} | {(a, v) for v in cols[a, c]} | {(b, v) for v in cols[b, c]}); s = np.s_[c:d + 1, a:b + 1]
            out.append((CX0 + a, CY0 + c, b - a, d - c, 1, [(u - a, v - c) for u, v in rim], h[s], l[s], t[s], f[s], [h[v, u] for u, v in rim]))
    return out, cuts, rows, cols


def cells():
    """All cells: the core at both levels, then the land around it."""
    h = G['H'][::-1]; n = h.shape[0] - 1; out, levels = [], []
    for size, loose in LEVELS: got, cuts, rows, cols = core(size, loose, range(0, n + 1, BIG)); out += got; levels.append([size, len(cuts) - 1, len(got)])
    # around the core: 8 m nodes of the same lattice, coarser and coarser towards the edge
    Z = json.load(open(ROOT + '/public/assets/world/world.json'))['terrain']['outer']; raw = outer(Z)
    def height(x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); inside = (x >= CX0) & (x <= CX1) & (y >= CY0) & (y <= CY1); u = np.clip((x - Z['x0']) / Z['res'], 0, Z['cols'] - 1.0001); v = np.clip((Z['y1'] - y) / Z['res'], 0, Z['rows'] - 1.0001); c, r = u.astype(int), v.astype(int); fx, fy = u - c, v - r
        z = raw[r, c] * (1 - fx) * (1 - fy) + raw[r, c + 1] * fx * (1 - fy) + raw[r + 1, c] * (1 - fx) * fy + raw[r + 1, c + 1] * fx * fy; return np.where(inside, h[np.clip(np.round(y - CY0).astype(int), 0, n), np.clip(np.round(x - CX0).astype(int), 0, n)], z)
    def tolerance(x, y): d = np.hypot(np.maximum(np.maximum(CX0 - x, 0), x - CX1), np.maximum(np.maximum(CY0 - y, 0), y - CY1)); return .8 + d * .0045
    xs = sorted({OX0, OX1, *(x for x in range(CX0 - 10 * BIG, CX1 + 10 * BIG + 1, BIG) if OX0 < x < OX1)}); ys = sorted({OY0, OY1, *(y for y in range(CY0 - 10 * BIG, CY1 + 10 * BIG + 1, BIG) if OY0 < y < OY1)}); side = {}
    def edge(x0, y0, x1, y1):
        """Corners along a side of the outer cells; along the core they are the corners of the small cells there."""
        k = (x0, y0, x1, y1)
        if k not in side:
            if y0 == y1 and y0 in (CY0, CY1) and CX0 <= x0 and x1 <= CX1: v = y0 - CY0; side[k] = sorted({(CX0 + u, y0) for a in cuts[:-1] for u in rows[v, a] if x0 <= CX0 + u <= x1})
            elif x0 == x1 and x0 in (CX0, CX1) and CY0 <= y0 and y1 <= CY1: v = x0 - CX0; side[k] = sorted({(x0, CY0 + u) for a in cuts[:-1] for u in cols[v, a] if y0 <= CY0 + u <= y1})
            else:
                n = max(1, (x1 - x0 + y1 - y0) // STEP); p = [(x0 + (x1 - x0) * i // n, y0 + (y1 - y0) * i // n) for i in range(n + 1)]; q = np.array(p, float); z = height(q[:, 0], q[:, 1]); side[k] = [p[i] for i in line(z, z, tolerance(q[:, 0], q[:, 1]), np.zeros(n + 1, bool))]
        return side[k]
    for y0, y1 in zip(ys, ys[1:]):
        for x0, x1 in zip(xs, xs[1:]):
            if x0 >= CX0 and x1 <= CX1 and y0 >= CY0 and y1 <= CY1: continue
            rim = sorted({*edge(x0, y0, x1, y0), *edge(x0, y1, x1, y1), *edge(x0, y0, x0, y1), *edge(x1, y0, x1, y1)}); nx, ny = (x1 - x0) // STEP, (y1 - y0) // STEP; a, b = np.meshgrid(x0 + np.arange(nx + 1) * STEP, y0 + np.arange(ny + 1) * STEP); z = height(a, b); r = np.array(rim, float)
            out.append((x0, y0, x1 - x0, y1 - y0, STEP, [(u - x0, v - y0) for u, v in rim], z, z, tolerance(a, b), np.zeros(z.shape, bool), list(height(r[:, 0], r[:, 1]))))
    levels.append([BIG, 0, len(out) - sum(k[2] for k in levels)]); return out, levels


def outer(Z):
    """Heights of the coarse ring, row 0 = north (src/world/terrainData.ts, decodeDelta2)."""
    b = np.frombuffer(gzip.open(ROOT + '/public/assets/' + Z['file']).read(), np.uint8); n = Z['cols'] * Z['rows']; r, c = Z['rows'], Z['cols']
    u = b[:n].astype(np.int64) | b[n:2 * n].astype(np.int64) << 8; v = ((u >> 1) ^ -(u & 1)).reshape(r, c); q = np.cumsum(np.cumsum(v, 0), 1) & 65535; return Z['offset'] + q * Z['scale']


def main(stage=True):
    import time
    t = time.time(); prepare(stage); todo, levels = cells()
    with mp.Pool(12) as pool: got = pool.map(fill, todo, chunksize=8)
    got = [(x, y, *order(p, q)) for x, y, p, q in got]; nv = np.array([len(g[2]) for g in got]); nt = np.array([len(g[3]) for g in got]); assert nv.max() < 256, nv.max()
    P = np.concatenate([g[2] for g in got]); T = np.concatenate([g[3] for g in got]); head = json.dumps({'levels': levels, 'cells': len(got), 'verts': int(nv.sum()), 'tris': int(nt.sum())}).encode()
    raw = struct.pack('<I', len(head)) + head + np.array([g[0] - OX0 for g in got], '<i2').tobytes() + np.array([g[1] - OY0 for g in got], '<i2').tobytes() + nv.astype('<u2').tobytes() + nt.astype('<u2').tobytes()
    same = np.repeat(np.arange(len(got)), nv); dy = P[:, 1].copy(); dy[1:] -= np.where(same[1:] == same[:-1], P[:-1, 1], 0); first = np.repeat(np.arange(len(got)), nt); d0 = T[:, 0].copy(); d0[1:] -= np.where(first[1:] == first[:-1], T[:-1, 0], 0)
    raw += P[:, 0].astype(np.uint8).tobytes() + dy.astype(np.uint8).tobytes() + d0.astype(np.uint8).tobytes() + ((T[:, 1] - T[:, 0]) & 255).astype(np.uint8).tobytes() + ((T[:, 2] - T[:, 1]) & 255).astype(np.uint8).tobytes()
    out = (WORK + '/stage/ground/far.bin.gz') if stage else WORK + '/far_test.bin.gz'
    with open(out, 'wb') as f: f.write(gzip.compress(raw, 9))
    import os
    at = np.cumsum([0] + [k[2] for k in levels]); print(f'far.bin.gz {os.path.getsize(out) / 1e3:.0f} kB; triangles', *(f'{k[0]} m: {nt[a:b].sum()} in {k[2]} cells,' for k, a, b in zip(levels, at, at[1:])), f'corners {nv.sum()} (most {nv.max()}), {time.time() - t:.1f} s')
