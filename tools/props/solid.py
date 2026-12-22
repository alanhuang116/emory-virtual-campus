"""Curved bodies from implicit surfaces: sample a signed field, march it, paint regions by cutting along mask outlines, reduce, and hand back kit meshes."""
import os, struct, subprocess, tempfile
import numpy as np
from numba import njit, prange
from scipy import ndimage as nd
from skimage.measure import marching_cubes
from kit import Mesh, merge_tris
HERE = os.path.dirname(os.path.abspath(__file__))


def smax(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.maximum(a, b) + h * h * k * .25
def smin(a, b, k): return -smax(-a, -b, k)
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def bump(x, c, w): return np.exp(-((x - c) / w) ** 2)
def curve(pts, smooth=True):
    """Monotone interpolation through (x, y) points; returns a function."""
    from scipy.interpolate import PchipInterpolator
    p = np.array(pts, float); f = PchipInterpolator(p[:, 0], p[:, 1]); return lambda x: f(np.clip(x, p[0, 0], p[-1, 0]))


@njit(parallel=True, fastmath=True, cache=True)
def _poly(px, py, X, Y, out):
    n = len(px)
    for i in prange(len(X)):
        x, y = X[i], Y[i]; best = 1e30; ins = False; j = n - 1
        for k in range(n):
            ax, ay, bx, by = px[j], py[j], px[k], py[k]; ex, ey, wx, wy = bx - ax, by - ay, x - ax, y - ay; t = min(1., max(0., (wx * ex + wy * ey) / (ex * ex + ey * ey + 1e-18))); dx, dy = wx - ex * t, wy - ey * t; d = dx * dx + dy * dy; best = min(best, d)
            if (ay > y) != (by > y) and x < ex * (y - ay) / (by - ay) + ax: ins = not ins
            j = k
        out[i] = -best ** .5 if ins else best ** .5


def poly_sd(pts, x, y, r=0.):
    """Signed distance to a closed outline (negative inside); r rounds the corners."""
    p = np.array(pts, float); x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); s = x.shape
    if r > 0:
        import shapely.geometry as sg
        q = sg.Polygon(p).buffer(-r, join_style=2).buffer(r, quad_segs=6); q = max(q.geoms, key=lambda g: g.area) if hasattr(q, "geoms") else q; p = np.array(q.exterior.coords)[:-1]
    out = np.zeros(x.size); _poly(p[:, 0].copy(), p[:, 1].copy(), x.ravel().astype(float), y.ravel().astype(float), out); return out.reshape(s)


class Outline:
    """Smoothed signed distance of a closed 2-D outline on a fine grid, sampled with cubic splines so that surface normals stay clean."""
    def __init__(s, pts, soft=.012, res=.006, pad=.5, spline=0):
        p = np.array(pts, float)
        if spline: from kit import spline as sp; p = sp(np.c_[p, np.zeros(len(p))], spline, True)[:, :2]
        s.o = p.min(0) - pad; n = np.ceil((p.max(0) + pad - s.o) / res).astype(int); s.res = res; X, Y = np.meshgrid(s.o[0] + np.arange(n[0]) * res, s.o[1] + np.arange(n[1]) * res, indexing="ij"); d = poly_sd(p, X, Y); s.c = nd.spline_filter(nd.gaussian_filter(d, soft / res), order=3, output=np.float64)
    def __call__(s, x, y):
        x, y = np.broadcast_arrays(x, y); q = np.stack([((x - s.o[0]) / s.res).ravel(), ((y - s.o[1]) / s.res).ravel()]); return nd.map_coordinates(s.c, q, order=3, prefilter=False, mode="nearest").reshape(x.shape)


def march(f, lo, hi, res, chunk=48):
    """Zero surface of f(x, y, z) in a box, vertices polished onto the surface, faces outward (f < 0 inside)."""
    lo = np.array(lo, float); n = np.ceil((np.array(hi) - lo) / res).astype(int) + 1; ax = [lo[i] + np.arange(n[i]) * res for i in range(3)]; V = np.empty(n, np.float32)
    for i in range(0, n[2], chunk): X, Y, Z = np.meshgrid(ax[0], ax[1], ax[2][i:i + chunk], indexing="ij"); V[:, :, i:i + chunk] = f(X, Y, Z)
    v, t, _, _ = marching_cubes(V, 0.); v = v * res + lo; t = t.astype(np.int64)
    for _ in range(3): g = grad(f, v); e = f(*v.T); v = v - g * (np.clip(e, -res, res) / np.maximum((g * g).sum(1), .2))[:, None]
    a = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); g = grad(f, v[t].mean(1)); 
    if (a * g).sum() < 0: t = t[:, ::-1].copy()
    return v, t


def grad(f, v, e=.004): x, y, z = v.T; return np.stack([f(x + e, y, z) - f(x - e, y, z), f(x, y + e, z) - f(x, y - e, z), f(x, y, z + e) - f(x, y, z - e)], 1) / (2 * e)
def normals(f, v, e=.005): g = grad(f, v, e); return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)


def cut(v, t, m, d, sel, inside, f=None):
    """Split triangles with sel along d = 0 (d per vertex); parts with d < 0 get material `inside`."""
    d = np.where(np.abs(d) < 2e-4, -2e-4, d); s = d[t] < 0; k = s.sum(1); m = m.copy(); m[sel & (k == 3)] = inside; x = sel & (k > 0) & (k < 3)
    # an edge that is cut in one triangle must be cut in its neighbour too, even when that one is not selected
    E = np.sort(np.stack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]], 1), 2); cr = s != np.roll(s, -1, 1); key = E[..., 0] * len(v) + E[..., 1]; used = np.unique(key[x][cr[x]]); hit = np.isin(key, used) & cr; todo = hit.any(1)
    if not todo.any(): return v, t, m
    a, b = used // len(v), used % len(v); w = d[a] / (d[a] - d[b]); nv = v[a] * (1 - w)[:, None] + v[b] * w[:, None]
    if f is not None:
        for _ in range(2): g = grad(f, nv); nv = nv - g * (np.clip(f(*nv.T), -.01, .01) / np.maximum((g * g).sum(1), .2))[:, None]
    base = len(v); T, M = [t[~todo]], [m[~todo]]; idx = lambda ky: base + np.searchsorted(used, ky); q = t[todo]; ky = key[todo]; h = hit[todo]; ss = s[todo]; mm = m[todo]; xs = x[todo]
    for r in range(3):                                                               # rotate so that corner 0 is alone on its side
        lone = (h[:, r] & h[:, (r + 2) % 3]) & ~h[:, (r + 1) % 3]
        if not lone.any(): continue
        A, B, C = q[lone, r], q[lone, (r + 1) % 3], q[lone, (r + 2) % 3]; P, Q = idx(ky[lone, r]), idx(ky[lone, (r + 2) % 3]); ia = ss[lone, r]; w_ = xs[lone]; mo = mm[lone]; T += [np.c_[A, P, Q], np.c_[P, B, C], np.c_[P, C, Q]]; M += [np.where(w_ & ia, inside, mo), np.where(w_ & ~ia, inside, mo), np.where(w_ & ~ia, inside, mo)]
    for r in range(3):                                                               # only one edge cut: neighbour of a selected triangle
        one = h[:, r] & ~h[:, (r + 1) % 3] & ~h[:, (r + 2) % 3]
        if one.any(): A, B, C = q[one, r], q[one, (r + 1) % 3], q[one, (r + 2) % 3]; P = idx(ky[one, r]); T += [np.c_[A, P, C], np.c_[P, B, C]]; M += [mm[one], mm[one]]
    return np.concatenate([v, nv]), np.concatenate(T), np.concatenate(M)


def reduce(v, n, t, m, targets, wn=.35, locks=None, warp=None):
    """Simplify to the given (triangles, max error m) list; vertices are split where the material changes so that outlines survive. warp = positions to measure errors on instead of the true ones."""
    key = t * 256 + m[:, None]; u, inv = np.unique(key, return_inverse=True); P = v[u // 256].astype(np.float32); N = n[u // 256].astype(np.float32); idx = inv.reshape(-1, 3).astype(np.uint32); d = tempfile.mkdtemp(prefix="simp"); a, b = os.path.join(d, "a.bin"), os.path.join(d, "b.bin")
    open(a, "wb").write(struct.pack("<4I", len(P), idx.size, len(targets), 3) + (P if warp is None else warp[u // 256].astype(np.float32)).tobytes() + N.tobytes() + np.full(3, wn, np.float32).tobytes() + idx.tobytes() + np.array([(x[0], x[1], 0) for x in targets], np.float32).tobytes() + b"".join((np.isin(u // 256, locks[i]) if locks else np.zeros(len(P), bool)).astype(np.uint8).tobytes() for i in range(len(targets)))); subprocess.run(["node", os.path.join(HERE, "simplify.mjs"), a, b], check=True)
    r = np.fromfile(b, np.uint32); o = []; i = 0
    for _ in targets: c = int(r[i]); q = r[i + 1:i + 1 + c].reshape(-1, 3); i += 1 + c; o.append((P, N, q, (u % 256)[q[:, 0]]))
    os.remove(a); os.remove(b); os.rmdir(d); return o


def to_mesh(P, N, t, m, uv=None):
    """Triangles to quads: join neighbours of the same material that are nearly flat and convex, best pairs first."""
    A = P[t]; fn = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]); l = np.linalg.norm(fn, axis=1); fn = fn / np.maximum(l, 1e-12)[:, None]; e = np.stack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]], 1); key = e[..., 0].astype(np.int64) * len(P) + e[..., 1]; rk = e[..., 1].astype(np.int64) * len(P) + e[..., 0]; o = np.argsort(key.ravel()); ks = key.ravel()[o]; j = np.searchsorted(ks, rk.ravel()); j = np.minimum(j, len(ks) - 1); ok = ks[j] == rk.ravel(); a = np.repeat(np.arange(len(t)), 3)[ok]; ea = np.tile(np.arange(3), len(t))[ok]; b = o[j[ok]] // 3; eb = o[j[ok]] % 3; s = (a < b) & (m[a] == m[b]); a, ea, b, eb = a[s], ea[s], b[s], eb[s]
    p0, p1, p2 = t[a, ea], t[a, (ea + 1) % 3], t[a, (ea + 2) % 3]; p3 = t[b, (eb + 2) % 3]; Q = np.stack([p2, p0, p3, p1], 1); X = P[Q]; nn = fn[a] + fn[b]; nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9); g = np.roll(X, -1, 1) - X; cv = np.einsum("ijk,ik->ij", np.cross(g, np.roll(g, -1, 1)), nn); dt = (fn[a] * fn[b]).sum(1); good = (cv > 1e-9).all(1) & (dt > .5); used = np.zeros(len(t), bool); F = []; M = []
    for i in np.argsort(-dt + (~good) * 9):
        if not good[i]: break
        if used[a[i]] or used[b[i]]: continue
        used[a[i]] = used[b[i]] = True; F.append(Q[i]); M.append(m[a[i]])
    r = np.flatnonzero(~used); F = np.concatenate([np.array(F, np.int64).reshape(-1, 4), t[r][:, [0, 1, 2, 2]]]); M = np.r_[np.array(M, int), m[r]].astype(np.int32)
    q = P[F]; f = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]) + np.where((F[:, 2] == F[:, 3])[:, None], np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), 0); f = f / np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-12); n = N[F].astype(float); d = np.einsum("ijk,ik->ij", n, f); b = np.clip(.62 - d, 0, 2)[..., None]; n = n + f[:, None] * b * 1.6; n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)      # a corner never leans far from its own face: no sparkling slivers
    return Mesh(P[F], None if uv is None else uv[F], M, 0, 60., n)
