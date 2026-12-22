"""Posed human figures for the bronzes: MIT-licensed Rocketbox avatars (tools/props/dump_avatars.py) are posed bone by bone, melted into a signed field and
finished with cloth, hair and objects from sculpt.py. Avatar frame: metres, Y up, the person looks toward +Z, their left is +X."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from numba import njit, prange
from scipy import ndimage as nd
from skimage.measure import marching_cubes
import solid as S
from sculpt import streaks
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); DIR = os.path.join(ROOT, ".cache", "props", "avatars")


def unit(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-12)
def between(a, b):
    """Smallest rotation from direction a to direction b."""
    a, b = unit(a), unit(b); v = np.cross(a, b); c = a @ b
    if c < -.9999: v = unit(np.cross(a, [1, 0, 0] if abs(a[0]) < .9 else [0, 1, 0])); return 2 * np.outer(v, v) - np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)
def about(axis, deg): u = unit(axis); a = np.radians(deg); K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


class Figure:
    def __init__(s, name):
        d = np.load(os.path.join(DIR, name + ".npz"), allow_pickle=False); s.v = d["pos"].astype(float); s.t = d["tri_v"].astype(int); s.m = d["tri_mat"].astype(int); s.n = d["nrm"].astype(float); s.J, s.W = d["J"].astype(int), d["W"].astype(float); s.names = [str(b).replace("Bip01 ", "") for b in d["bones"]]; s.par = d["parent"].astype(int); s.j = d["bind"][:, :3, 3].astype(float); s.R = np.tile(np.eye(3), (len(s.par), 1, 1)); s.p = s.j.copy(); s.ix = {n: i for i, n in enumerate(s.names)}
        s.kids = [[i] for i in range(len(s.par))]
        for i in range(len(s.par) - 1, 0, -1): s.kids[s.par[i]] += s.kids[i]
    def at(s, b): return s.p[s.ix[b]].copy()
    def rot(s, bone, Q, pivot=None):
        """Turn a bone and everything below it by the world rotation Q."""
        i = s.ix[bone]; k = s.kids[i]; o = s.p[i].copy() if pivot is None else np.asarray(pivot, float); s.R[k] = Q @ s.R[k]; s.p[k] = o + (s.p[k] - o) @ Q.T; return s
    def turn(s, bone, axis, deg): return s.rot(bone, about(axis, deg))
    def aim(s, bone, child, d, roll=0.):
        """Point the bone (toward its child joint) along d; roll turns it about itself."""
        s.rot(bone, between(s.at(child) - s.at(bone), d)); return s.rot(bone, about(d, roll)) if roll else s
    def place(s, d, yaw=0.):
        """Turn the whole person about the vertical and move them."""
        Q = about((0, 1, 0), yaw); s.R = Q @ s.R; s.p = s.p @ Q.T + np.asarray(d, float); return s
    def flat(s, bone, yaw=0., pitch=0.):
        """Give a foot its standing attitude back, turned by yaw, heel up by pitch."""
        i = s.ix[bone]; return s.rot(bone, about((0, 1, 0), yaw) @ about((1, 0, 0), pitch) @ s.R[i].T)
    def reach(s, a, b, c, target, pole):
        """Two-bone reach: a-b-c bends toward `pole` so that joint c lands on target."""
        A, T = s.at(a), np.asarray(target, float); l1, l2 = np.linalg.norm(s.at(b) - A), np.linalg.norm(s.at(c) - s.at(b)); L = min(np.linalg.norm(T - A), (l1 + l2) * .999); u = unit(T - A); k = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L); p = np.asarray(pole, float); v = unit(p - (p @ u) * u); K = A + u * l1 * k + v * l1 * np.sqrt(max(1 - k * k, 0)); return s.aim(a, b, K - A).aim(b, c, T - K)
    def palm(s, side): h = s.at(f"{side} Hand"); a, b = s.at(f"{side} Finger1"), s.at(f"{side} Finger4"); ax = unit(b - a) * (-1 if side == "L" else 1); m = (a + b) / 2; d = unit(m - h); return h, m, d, unit(np.cross(d, ax))
    def hand(s, side, fingers, palm):
        """Turn the hand so that the fingers point along one direction and the palm looks along another."""
        h, m, d, p = s.palm(side); F = lambda d, p: np.stack([unit(d), unit(p - (p @ unit(d)) * unit(d)), np.cross(unit(d), unit(p - (p @ unit(d)) * unit(d)))], 1); G = F(np.asarray(fingers, float), np.asarray(palm, float)); Q = G @ F(d, p).T; u = unit(h - s.at(f"{side} Forearm")); ph = np.arccos(np.clip((np.trace(Q) - 1) / 2, -1, 1)); n = np.array([Q[2, 1] - Q[1, 2], Q[0, 2] - Q[2, 0], Q[1, 0] - Q[0, 1]]); n = n / max(np.linalg.norm(n), 1e-9); s.rot(f"{side} Forearm", about(u, np.degrees(np.arctan2((n @ u) * np.sin(ph / 2), np.cos(ph / 2)) * 1.2))); h, m, d, p = s.palm(side); return s.rot(f"{side} Hand", G @ F(d, p).T)      # the forearm takes over the larger part of the twist
    def curl(s, side, deg, thumb=12., spread=(1, 1, 1, 1)):
        """Close the fingers about the knuckle axis."""
        h = s.at(f"{side} Hand"); a, b = s.at(f"{side} Finger1"), s.at(f"{side} Finger4"); ax = unit(b - a) * (-1 if side == "L" else 1); palm = np.cross(ax, (a + b) / 2 - h)
        for f, k in zip("1234", spread):
            for e, w in (("", .8), ("1", 1.), ("2", .7)): s.rot(f"{side} Finger{f}{e}", about(ax, deg * w * k))
        t = unit(s.at(f"{side} Finger0") - h)
        for e in ("", "1", "2"): s.rot(f"{side} Finger0{e}", about(np.cross(t, palm), thumb))
        return s
    def skin(s, keep=None, drop=(), fine=3, wear=None):
        """Triangles of the posed skin; `fine` = curved subdivision that hides the polygons of the source; wear(q, n) = thickness of cloth by place in the bind pose."""
        w = np.maximum(s.W.sum(1), 1e-9)[:, None, None]; M = sum(s.W[:, k, None, None] * s.R[s.J[:, k]] for k in range(s.J.shape[1])) / w; r = sum(s.W[:, k:k + 1] * (s.p[s.J[:, k]] + np.einsum("ijk,ik->ij", s.R[s.J[:, k]], s.v - s.j[s.J[:, k]])) for k in range(s.J.shape[1])) / w[:, 0]
        a = ~np.isin(s.m, drop); a &= keep(s.v[s.t].mean(1)) if keep is not None else True; t, n = s.t[a], s.n[a]; n = np.einsum("ijab,ijb->ija", M[t], n); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9); k = max(fine, 1); T = curved(r[t], n, k)
        if wear is None: return T
        _, iv = np.unique(np.round(s.v, 4), axis=0, return_inverse=True); iv = iv.ravel(); av = np.zeros((iv.max() + 1, 3)); np.add.at(av, iv[s.t], s.n); av = av[iv[t]]; av /= np.maximum(np.linalg.norm(av, axis=2, keepdims=True), 1e-9)   # one normal per place, so that no seam opens
        q, m, b = flat(s.v[t], k), flat(np.einsum("ijab,ijb->ija", M[t], av), k), flat(av, k); m /= np.maximum(np.linalg.norm(m, axis=2, keepdims=True), 1e-9); return T + m * wear(q[..., 0], q[..., 1], q[..., 2], b)[..., None]


def flat(P, k):
    """Corner values of the k-times split triangles, in the order of curved()."""
    G = {(i, j): P[:, 0] * (1 - (i + j) / k) + P[:, 1] * (i / k) + P[:, 2] * (j / k) for i in range(k + 1) for j in range(k + 1 - i)}; o = []
    for i in range(k):
        for j in range(k - i):
            o.append(np.stack([G[i, j], G[i + 1, j], G[i, j + 1]], 1))
            if i + j < k - 1: o.append(np.stack([G[i + 1, j], G[i + 1, j + 1], G[i, j + 1]], 1))
    return np.concatenate(o)


def curved(P, N, k):
    """PN triangles: split every triangle k times along its edges and bend it to its corner normals."""
    e = lambda i, j: (2 * P[:, i] + P[:, j] - ((P[:, j] - P[:, i]) * N[:, i]).sum(1, keepdims=True) * N[:, i]) / 3
    b = {(3, 0, 0): P[:, 0], (0, 3, 0): P[:, 1], (0, 0, 3): P[:, 2], (2, 1, 0): e(0, 1), (1, 2, 0): e(1, 0), (0, 2, 1): e(1, 2), (0, 1, 2): e(2, 1), (1, 0, 2): e(2, 0), (2, 0, 1): e(0, 2)}; E = (b[2, 1, 0] + b[1, 2, 0] + b[0, 2, 1] + b[0, 1, 2] + b[1, 0, 2] + b[2, 0, 1]) / 6; b[1, 1, 1] = E + (E - P.mean(1)) / 2; f = {0: 1, 1: 1, 2: 2, 3: 6}
    q = lambda u, v, w: sum(6 / (f[i] * f[j] * f[l]) * u ** i * v ** j * w ** l * c for (i, j, l), c in b.items()); G = {(i, j): q(1 - (i + j) / k, i / k, j / k) for i in range(k + 1) for j in range(k + 1 - i)}; o = []
    for i in range(k):
        for j in range(k - i):
            o.append(np.stack([G[i, j], G[i + 1, j], G[i, j + 1]], 1))
            if i + j < k - 1: o.append(np.stack([G[i + 1, j], G[i + 1, j + 1], G[i, j + 1]], 1))
    return np.concatenate(o)


@njit(cache=True)
def _splat(T, lo, h, band, D):
    nx, ny, nz = D.shape
    for k in range(len(T)):
        a, b, c = T[k, 0], T[k, 1], T[k, 2]; e0, e1 = b - a, c - a; i0 = np.empty(3, np.int64); i1 = np.empty(3, np.int64)
        for q in range(3): i0[q] = max(0, int((min(a[q], b[q], c[q]) - band - lo[q]) / h)); i1[q] = min(D.shape[q] - 1, int((max(a[q], b[q], c[q]) + band - lo[q]) / h) + 1)
        a00, a01, a11 = (e0 * e0).sum(), (e0 * e1).sum(), (e1 * e1).sum(); det = max(a00 * a11 - a01 * a01, 1e-18)
        for i in range(i0[0], i1[0] + 1):
            for j in range(i0[1], i1[1] + 1):
                for l in range(i0[2], i1[2] + 1):
                    wx, wy, wz = lo[0] + i * h - a[0], lo[1] + j * h - a[1], lo[2] + l * h - a[2]; d0 = wx * e0[0] + wy * e0[1] + wz * e0[2]; d1 = wx * e1[0] + wy * e1[1] + wz * e1[2]; s = (a11 * d0 - a01 * d1) / det; t = (a00 * d1 - a01 * d0) / det
                    if s < 0 or t < 0 or s + t > 1:                                  # closest point on the three edges
                        best = 1e9; bs = bt = 0.
                        u = min(1., max(0., d0 / max(a00, 1e-18))); x = u; y = 0.; r = (wx - x * e0[0]) ** 2 + (wy - x * e0[1]) ** 2 + (wz - x * e0[2]) ** 2
                        if r < best: best, bs, bt = r, x, y
                        u = min(1., max(0., d1 / max(a11, 1e-18))); r = (wx - u * e1[0]) ** 2 + (wy - u * e1[1]) ** 2 + (wz - u * e1[2]) ** 2
                        if r < best: best, bs, bt = r, 0., u
                        ex, ey, ez = e1[0] - e0[0], e1[1] - e0[1], e1[2] - e0[2]; u = ((wx - e0[0]) * ex + (wy - e0[1]) * ey + (wz - e0[2]) * ez) / max(ex * ex + ey * ey + ez * ez, 1e-18); u = min(1., max(0., u)); r = (wx - e0[0] - u * ex) ** 2 + (wy - e0[1] - u * ey) ** 2 + (wz - e0[2] - u * ez) ** 2
                        if r < best: best = r
                        d = best ** .5
                    else: d = ((wx - s * e0[0] - t * e1[0]) ** 2 + (wy - s * e0[1] - t * e1[1]) ** 2 + (wz - s * e0[2] - t * e1[2]) ** 2) ** .5
                    if d < D[i, j, l]: D[i, j, l] = d


class Clay:
    """A block of voxels in which meshes and formulas are melted together."""
    def __init__(s, lo, hi, h=.005): s.lo = np.asarray(lo, float); s.h = h; s.n = np.ceil((np.asarray(hi) - s.lo) / h).astype(int) + 1; s.V = np.full(s.n, .05, np.float32); s.ax = [s.lo[i] + np.arange(s.n[i]) * h for i in range(3)]
    def grid(s): return np.meshgrid(*s.ax, indexing="ij", sparse=True)
    def mesh(s, tris, thick=.003, soft=.9, band=.05, seal=1.1, plug=None):
        """Signed distance of a triangle soup with holes: whatever cannot be reached from outside is inside. plug = field that closes a wide opening."""
        D = np.full(s.n, band, np.float32); _splat(np.ascontiguousarray(tris, dtype=np.float64), s.lo, s.h, band * .5, D); shell = D < s.h * seal; shell = shell if plug is None else shell | (np.broadcast_to(plug(*s.grid()), D.shape) < 0); lab, _ = nd.label(~shell); out = lab == lab[0, 0, 0]; side = np.where(shell, 0, np.where(out, 1, 2)); idx = nd.distance_transform_edt(side == 0, return_distances=False, return_indices=True); near = side[tuple(idx)]; f = np.where(near == 2, -D, D) - thick; return nd.gaussian_filter(f, soft) if soft else f
    def add(s, f, k=.0): s.V = np.minimum(s.V, f) if k == 0 else S.smin(s.V, f, k); s.V = s.V.astype(np.float32); return s
    def cut(s, f, k=.0): s.V = (np.maximum(s.V, -f) if k == 0 else S.smax(s.V, -f, k)).astype(np.float32); return s
    def put(s, f, lo, hi, k=0., cut=False):
        """Melt a formula into (or cut it out of) a small part of the block."""
        a = [max(0, int((lo[i] - s.lo[i]) / s.h)) for i in range(3)]; b = [min(int(s.n[i]), int((hi[i] - s.lo[i]) / s.h) + 2) for i in range(3)]; w = tuple(slice(x, y) for x, y in zip(a, b)); d = f(*np.meshgrid(*[s.ax[i][w[i]] for i in range(3)], indexing="ij")); v = s.V[w]
        s.V[w] = (np.maximum(v, -d) if k == 0 else S.smax(v, -d, k)) if cut else (np.minimum(v, d) if k == 0 else S.smin(v, d, k)); return s
    def surface(s, soft=0.):
        V = nd.gaussian_filter(s.V, soft) if soft else s.V; v, t, _, _ = marching_cubes(V, 0.); g = [nd.map_coordinates(a, v.T, order=1) for a in np.gradient(nd.gaussian_filter(V, .7))]; n = np.stack(g, 1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); p = v * s.h + s.lo; t = t.astype(np.int64)
        a = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        if (a * n[t].mean(1)).sum() < 0: t = t[:, ::-1].copy()
        return p, n, t
    def levels(s, targets, mat, paint=None, uv=1., soft=0., wn=.35):
        """s.focus = (centre, radius, gain): this part gets more triangles (a face)."""
        p, n, t = s.surface(soft); g = getattr(s, "focus", None); w = None if g is None else p + (p - g[0]) * (g[2] * np.exp(-((p - g[0]) ** 2).sum(1) / g[1] ** 2))[:, None]; m = np.full(len(t), mat) if paint is None else np.asarray(paint(p[t].mean(1), n[t].mean(1))); s.last = (p, n, t); return [streaks(S.to_mesh(P, N, T, M), uv) for P, N, T, M in S.reduce(p, n, t, m, targets, wn, warp=w)]


def look(path, p, n, views=(0, 45, 180), px=420, zoom=None, base=(.42, .33, .25)):
    """Quick picture of a dense point surface from several sides, for checking without a browser."""
    import cv2
    out = []; c = (p.min(0) + p.max(0)) / 2; H = zoom or (p.max(0) - p.min(0))[1] * 1.06; c = c if zoom is None or np.isscalar(zoom) else c
    for a in views:
        r = np.radians(a); cs, sn = np.cos(r), np.sin(r); q = p - c; x = -(q[:, 0] * cs - q[:, 2] * sn); z = q[:, 0] * sn + q[:, 2] * cs; nx, nz = -(n[:, 0] * cs - n[:, 2] * sn), n[:, 0] * sn + n[:, 2] * cs; u = (x / H * px * 1.6 + px / 2).astype(int); v = ((.5 - q[:, 1] / H) * px * 1.6).astype(int); hh = int(px * 1.6); ok = (u >= 0) & (u < px) & (v >= 0) & (v < hh) & (nz > -.05); o = np.argsort(z[ok]); u, v = u[ok][o], v[ok][o]; N = np.c_[nx, n[:, 1], nz][ok][o]; L = unit([-.5, .7, .6]); d = np.clip(N @ L, 0, 1); sp = np.clip(N @ unit(L + [0, 0, 1]), 0, 1) ** 24; col = np.array(base) * (.25 + .9 * d[:, None] + .2 * N[:, 1:2]) + .35 * sp[:, None]; im = np.full((hh, px, 3), .75); im[v, u] = col; out.append(np.clip(im, 0, 1) ** (1 / 1.6))
    cv2.imwrite(path, (np.concatenate(out, 1)[..., ::-1] * 255).astype(np.uint8), [1, 92])
