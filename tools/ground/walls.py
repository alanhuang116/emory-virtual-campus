"""Real vertical steps of the ground: retaining walls, dock and ramp sides, abutments.  Read from the scattered lidar returns, not from the height grid,
because a grid can only show them as a slope.

  python tools/ground/walls.py      -> .cache/ground/walls.pkl

Every place where the ground is steep gets two planes, one on each side of a line, against one smooth surface; where the two planes win and the returns on both
sides come close to the line there is an edge.  Neighbouring edges are joined to lines (contours of a smoothed signed distance), straightened, and carried on to the
next building or wall.  Output: list of dict(xy [n,2] with the higher side on the left, top [n], foot [n] heights of the ground on both sides, J median height, len, man share near paving and buildings,
house: it is the wall of a building, which draws it)."""
import os, pickle, sys, time
import numpy as np, shapely
from numba import njit, prange
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from gcommon import *
N = 1440


@njit(cache=True)
def solve3(a00, a01, a02, a11, a12, a22, b0, b1, b2):
    d = a00 * (a11 * a22 - a12 * a12) - a01 * (a01 * a22 - a12 * a02) + a02 * (a01 * a12 - a11 * a02)
    if abs(d) < 1e-9: return False, 0., 0., 0.
    return True, (b0 * (a11 * a22 - a12 * a12) - a01 * (b1 * a22 - a12 * b2) + a02 * (b1 * a12 - a11 * b2)) / d, (a00 * (b1 * a22 - a12 * b2) - b0 * (a01 * a22 - a12 * a02) + a02 * (a01 * b2 - b1 * a02)) / d, (a00 * (a11 * b2 - b1 * a12) - a01 * (a01 * b2 - b1 * a02) + b0 * (a01 * a12 - a11 * a02)) / d


@njit(cache=True)
def side(D, c, nx, ny, off, sg, reach):
    """Robust plane through the returns on one side (sg = +1 or -1) of the line; height at the line, nearest return, share of misfit."""
    g0 = gs = gt = 0.; near = 9.; cnt = 0
    for it in range(3):
        a00 = a01 = a02 = a11 = a12 = a22 = b0 = b1 = b2 = 0.
        for j in range(c):
            s = sg * (D[j, 0] * nx + D[j, 1] * ny - off); t = -D[j, 0] * ny + D[j, 1] * nx
            if s < 0 or s > reach or abs(t) > 1.7: continue
            q = np.exp(-.5 * (s / 1.1) ** 2 - .5 * (t / 1.1) ** 2); z = D[j, 2]
            if it: q /= 1 + ((z - g0 - gs * s - gt * t) / .15) ** 2
            else:
                cnt += 1
                if abs(t) < 1.: near = min(near, s)
            a00 += q; a01 += q * s; a02 += q * t; a11 += q * s * s; a12 += q * s * t; a22 += q * t * t; b0 += q * z; b1 += q * z * s; b2 += q * z * t
        if cnt < 4: return False, 0., 9., 0., 0.
        ok, g0, gs, gt = solve3(a00, a01, a02, a11 + .25 * a00, a12, a22 + .15 * a00, b0, b1, b2)
        if not ok: return False, 0., 9., 0., 0.
    e2 = w = 0.
    for j in range(c):
        s = sg * (D[j, 0] * nx + D[j, 1] * ny - off); t = -D[j, 0] * ny + D[j, 1] * nx
        if s < 0 or s > reach or abs(t) > 1.7: continue
        q = np.exp(-.5 * (s / 1.1) ** 2 - .5 * (t / 1.1) ** 2); e = D[j, 2] - g0 - gs * s - gt * t; e2 += q * min(e * e, .5); w += q
    return True, g0, near, e2, w


@njit(cache=True)
def smooth(D, c, nx, ny, reach):
    """Rms of one surface, curved across the line, through all returns."""
    A = np.zeros((4, 4)); b = np.zeros(4); v = np.zeros(4)
    for j in range(c):
        s = D[j, 0] * nx + D[j, 1] * ny; t = -D[j, 0] * ny + D[j, 1] * nx
        if abs(s) > reach or abs(t) > 1.7: continue
        q = np.exp(-.5 * (s / 1.1) ** 2 - .5 * (t / 1.1) ** 2); v[0] = 1; v[1] = s; v[2] = t; v[3] = s * s
        for u in range(4):
            b[u] += q * v[u] * D[j, 2]
            for y in range(4): A[u, y] += q * v[u] * v[y]
    for u in range(4): A[u, u] += 1e-3
    x = np.linalg.solve(A, b); e2 = w = 0.
    for j in range(c):
        s = D[j, 0] * nx + D[j, 1] * ny; t = -D[j, 0] * ny + D[j, 1] * nx
        if abs(s) > reach or abs(t) > 1.7: continue
        q = np.exp(-.5 * (s / 1.1) ** 2 - .5 * (t / 1.1) ** 2); e = D[j, 2] - x[0] - x[1] * s - x[2] * t - x[3] * s * s; e2 += q * e * e; w += q
    return np.sqrt(e2 / max(w, 1e-9))


@njit(parallel=True, cache=True)
def edges(C, Q, st, R=2.8):
    """Best edge near every place C [k,2] (metres from the south-west corner).  Columns: jump, direction to the higher side nx ny, offset along it, rms of the two planes, rms of one surface, width without returns, heights of the higher and lower side at the edge, middle of the width without returns."""
    out = np.zeros((len(C), 10)); k = int(np.ceil(R))
    for i in prange(len(C)):
        cx, cy = int(C[i, 0]), int(C[i, 1]); D = np.empty((400, 3)); c = 0; lo = 1e9; hi = -1e9
        for gy in range(max(cy - k, 0), min(cy + k + 1, N)):
            for gx in range(max(cx - k, 0), min(cx + k + 1, N)):
                for j in range(st[gy * N + gx], st[gy * N + gx + 1]):
                    dx = Q[j, 0] - C[i, 0]; dy = Q[j, 1] - C[i, 1]
                    if dx * dx + dy * dy <= R * R and c < 400: D[c, 0] = dx; D[c, 1] = dy; D[c, 2] = Q[j, 2]; lo = min(lo, Q[j, 2]); hi = max(hi, Q[j, 2]); c += 1
        if c < 10 or hi - lo < .5: continue
        for j in range(c): D[j, 2] -= lo
        best = 1e9
        for a in range(24):
            nx, ny = np.cos(a * np.pi / 12), np.sin(a * np.pi / 12)
            for o in range(-1, 2):
                ok1, z1, n1, e1, w1 = side(D, c, nx, ny, o * .25, 1., 2.2)
                if not ok1: continue
                ok0, z0, n0, e0, w0 = side(D, c, nx, ny, o * .25, -1., 2.2)
                if not ok0 or z1 - z0 < .4: continue
                r = np.sqrt((e0 + e1) / (w0 + w1)); cost = r - .03 * min(z1 - z0, 3.)
                if cost < best: best = cost; out[i, 0] = z1 - z0; out[i, 1] = nx; out[i, 2] = ny; out[i, 3] = o * .25; out[i, 4] = r; out[i, 6] = n0 + n1; out[i, 7] = z1 + lo; out[i, 8] = z0 + lo; out[i, 9] = .5 * (n1 - n0)
        if best < 1e8: out[i, 5] = smooth(D, c, out[i, 1], out[i, 2], 2.2)
    return out


@njit(cache=True)
def field(P, nrm, w, res, n, S, W, rad, sig):
    """Smoothed signed distance to the edge elements on a raster (row 0 = north), and the weight that supports it."""
    k = int(np.ceil(rad / res))
    for i in range(len(P)):
        c0 = P[i, 0] / res - .5; r0 = (N - P[i, 1]) / res - .5
        for r in range(max(int(r0) - k, 0), min(int(r0) + k + 2, n)):
            for c in range(max(int(c0) - k, 0), min(int(c0) + k + 2, n)):
                dx = (c - c0) * res; dy = -(r - r0) * res; d = dx * dx + dy * dy
                if d > rad * rad: continue
                q = w[i] * np.exp(-d / (2 * sig * sig)); S[r, c] += q * (dx * nrm[i, 0] + dy * nrm[i, 1]); W[r, c] += q


@njit(cache=True)
def sides(P, nrm, Q, st, R=3.2):
    """Ground on both sides of a known line: heights at the line, distance to the nearest return, rms."""
    out = np.zeros((len(P), 6)); k = int(np.ceil(R))
    for i in range(len(P)):
        cx, cy = int(P[i, 0]), int(P[i, 1]); D = np.empty((600, 3)); c = 0; lo = 1e9
        for gy in range(max(cy - k, 0), min(cy + k + 1, N)):
            for gx in range(max(cx - k, 0), min(cx + k + 1, N)):
                for j in range(st[gy * N + gx], st[gy * N + gx + 1]):
                    dx = Q[j, 0] - P[i, 0]; dy = Q[j, 1] - P[i, 1]
                    if dx * dx + dy * dy <= R * R and c < 600: D[c, 0] = dx; D[c, 1] = dy; D[c, 2] = Q[j, 2]; lo = min(lo, Q[j, 2]); c += 1
        out[i, :] = np.nan
        if c < 4: continue
        for j in range(c): D[j, 2] -= lo
        for sg, u in ((1., 0), (-1., 3)):
            ok, z, near, e, w = side(D, c, nrm[i, 0], nrm[i, 1], 0., sg, R)
            if ok: out[i, u] = z + lo; out[i, u + 1] = near; out[i, u + 2] = np.sqrt(e / max(w, 1e-9))
    return out


def lines(P, nrm, w, res=.25, rad=1.5, sig=.6):
    """Ordered lines through the edge elements, higher side on the left."""
    from skimage.measure import find_contours
    n = int(N / res); S = np.zeros((n, n), np.float32); W = np.zeros((n, n), np.float32); field(P, nrm, w, res, n, S, W, rad, sig); ok = W > .25; f = np.where(ok, S / np.maximum(W, 1e-6), 1.); out = []
    lab, k = ndi.label(ok); t = cKDTree(P)
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        a = lab[sl] == i
        if a.sum() < 24: continue
        g = np.where(a, f[sl], 0.); g = np.pad(g, 1); m = np.pad(a, 1)
        for c in find_contours(g.astype(float), 0., mask=m):
            q = np.c_[(c[:, 1] - 1 + sl[1].start + .5) * res, N - (c[:, 0] - 1 + sl[0].start + .5) * res]; L = np.linalg.norm(np.diff(q, axis=0), axis=1).sum()
            if L < 1.5: continue
            d, j = t.query(q, k=6); ww = w[j] * np.exp(-d ** 2 / (2 * sig ** 2)); v = (nrm[j] * ww[..., None]).sum(1); T = np.gradient(q, axis=0); left = np.c_[-T[:, 1], T[:, 0]]
            if (left * v).sum() < 0: q = q[::-1]
            out.append(q)
    return out


def straighten(q, tol=.4, turns=6):
    """Few corners instead of a wobbling line: straight pieces fitted to all points between the corners, met where the pieces cross."""
    from shapely.geometry import LineString
    c = np.asarray(LineString(q).simplify(tol).coords); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    for _ in range(turns):
        if len(c) < 3: break
        a, d = c[:-1], np.diff(c, axis=0); l2 = np.maximum((d * d).sum(1), 1e-9); t = np.clip(((q[:, None] - a[None]) * d[None]).sum(2) / l2, 0, 1); k = np.linalg.norm(q[:, None] - a[None] - t[..., None] * d[None], axis=2).argmin(1); fit = []
        for i in range(len(a)):
            p = q[k == i]
            if len(p) < 3: fit.append((c[i], d[i] / np.sqrt(l2[i]))); continue
            m = p.mean(0); u = np.linalg.svd(p - m, full_matrices=False)[2][0]; fit.append((m, u if u @ d[i] > 0 else -u))
        n = [fit[0][0] + fit[0][1] * ((q[0] - fit[0][0]) @ fit[0][1])]
        for i in range(1, len(fit)):
            (p, u), (r, v) = fit[i - 1], fit[i]; x = u[0] * v[1] - u[1] * v[0]; old = c[i]
            if abs(x) > .2: s = ((r - p)[0] * v[1] - (r - p)[1] * v[0]) / x; e = p + u * s; n.append(e if np.linalg.norm(e - old) < .6 else (p + u * ((old - p) @ u) + r + v * ((old - r) @ v)) / 2)
            else: n.append((p + u * ((old - p) @ u) + r + v * ((old - r) @ v)) / 2)
        n.append(fit[-1][0] + fit[-1][1] * ((q[-1] - fit[-1][0]) @ fit[-1][1])); c = np.array(n)
    keep = np.r_[True, np.linalg.norm(np.diff(c, axis=0), axis=1) > .25]; return c[keep] if keep.sum() > 1 else c[[0, -1]]


def attach(p, q):
    """For points p: nearest place on the polyline q: signed distance (left positive), segment."""
    a, d = q[:-1], np.diff(q, axis=0); l2 = np.maximum((d * d).sum(1), 1e-9); v = p[:, None] - a[None]; t = np.clip((v * d[None]).sum(2) / l2, 0, 1); e = v - t[..., None] * d[None]; r = np.hypot(e[..., 0], e[..., 1]); k = r.argmin(1); i = np.arange(len(p)); s = np.sign(d[k, 0] * v[i, k, 1] - d[k, 1] * v[i, k, 0]); return s * r[i, k], k


def meet(c, off):
    """Polyline whose segments are shifted by off (left positive); corners where neighbours cross."""
    d = np.diff(c, axis=0); u = d / np.maximum(np.hypot(*d.T), 1e-9)[:, None]; n = np.c_[-u[:, 1], u[:, 0]]; a = c[:-1] + n * off[:, None]; o = [a[0]]
    for i in range(1, len(u)):
        x = u[i - 1, 0] * u[i, 1] - u[i - 1, 1] * u[i, 0]; mid = (c[i] + n[i - 1] * off[i - 1] + c[i] + n[i] * off[i]) / 2
        if abs(x) > .25: s = ((a[i] - a[i - 1])[0] * u[i, 1] - (a[i] - a[i - 1])[1] * u[i, 0]) / x; e = a[i - 1] + u[i - 1] * s; o.append(e if np.hypot(*(e - mid)) < 1. else mid)
        else: o.append(mid)
    o.append(c[-1] + n[-1] * off[-1]); return np.array(o)


def settle(q, X, tree, Q, st, tols=(2.2, 1.3, .9, .6, .4)):
    """A wall as straight as the returns allow: few corners, put into the middle of the strip between the returns of the higher and of the lower ground."""
    c0 = straighten(q, .4); t, p, n = stations(c0); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; z = sides(p, left(T), Q, st); ok = np.isfinite(z[:, 0]) & np.isfinite(z[:, 3]) & (z[:, 0] - z[:, 3] > .3)
    if ok.sum() < 2 or len(q) < 4: return c0, None
    top, foot = (ndi.median_filter(np.interp(t, t[ok], z[ok, k]), 5, mode="nearest") for k in (0, 3)); near = np.unique(np.concatenate(tree.query_ball_point(p, 2.0))).astype(int)
    if len(near) < 8: return c0, None
    R = X[near]; j = cKDTree(p).query(R[:, :2])[1]; rel = (R[:, 2] - foot[j]) / np.maximum(top[j] - foot[j], .3); hi, lo = rel > .62, rel < .38; R, hi, lo = R[hi | lo, :2], hi[hi | lo], lo[hi | lo]
    def cost(s): return np.where(hi, np.clip(-s, 0, 1), np.clip(s, 0, 1))
    L = max(length(c0), 1.); best = None; ref = None
    for tol in tols[::-1]:
        c = straighten(q, tol)
        for _ in range(2):
            s, k = attach(R, c); off = np.zeros(len(c) - 1)
            for i in range(len(c) - 1):
                m = k == i
                if m.sum() < 6: continue
                D = np.arange(-.6, .601, .1); v = np.array([np.where(hi[m], np.clip(d - s[m], 0, 1), np.clip(s[m] - d, 0, 1)).sum() for d in D]); g = np.flatnonzero(v <= v.min() + .15); off[i] = D[g[np.abs(g - g.mean()).argmin()]] if len(g) else 0
            c = meet(c, off)
        e = cost(attach(R, c)[0]).sum() / L
        if ref is None: ref = e; best = (tol, c, e); continue
        if e <= ref * 1.25 + .06: best = (tol, c, e)
    return best[1], (best[0], ref, best[2])


def tidy(c):
    """Without teeth (a corner that turns back between two short pieces) and without hooks at the ends."""
    c = np.asarray(c, float)
    while len(c) > 2:
        d = np.diff(c, axis=0); l = np.hypot(*d.T); a = np.degrees(np.abs((np.diff(np.arctan2(d[:, 1], d[:, 0])) + np.pi) % (2 * np.pi) - np.pi)); tooth = np.flatnonzero((a > 95) & (np.minimum(l[:-1], l[1:]) < 3.2))
        if len(tooth): c = np.delete(c, tooth[a[tooth].argmax()] + 1, 0)
        elif l[0] < 1.7 and a[0] > 45: c = c[1:]
        elif l[-1] < 1.7 and a[-1] > 45: c = c[:-1]
        else: break
    return c


def curve(c, limit=32.):
    """Walls that bend a little at every corner are curved: round those corners, leave real corners alone."""
    for _ in range(2):
        if len(c) < 3: break
        d = np.diff(c, axis=0); a = np.degrees(np.abs((np.diff(np.arctan2(d[:, 1], d[:, 0])) + np.pi) % (2 * np.pi) - np.pi)); o = [c[0]]
        for i in range(1, len(c) - 1): o += [c[i] * .8 + c[i - 1] * .2, c[i] * .8 + c[i + 1] * .2] if 5 < a[i - 1] < limit else [c[i]]
        c = np.array(o + [c[-1]])
    return c


def blur(S, p, n, r=1.3):
    """How much the survey rises across a line beyond the slope of the ground on both sides (0 on an even slope, the full step at a wall)."""
    a, b, c, d = (bilinear(S, p[..., 0] + n[..., 0] * k * r + X0, p[..., 1] + n[..., 1] * k * r + Y0, .5) for k in (-2, -1, 1, 2)); return (c - b) - np.clip((b - a) + (d - c), 0, None)


def left(d): return np.stack([-d[..., 1], d[..., 0]], -1)


def join(L, S, reach=4.5):
    """Close gaps between lines that go on in the same direction along a steep band of the survey."""
    L = list(L)
    while True:
        E = np.array([q[-1] for q in L]); B = np.array([q[0] for q in L]); best = None; t = cKDTree(B)
        for i, near in enumerate(t.query_ball_point(E, reach)):
            for j in near:
                if i == j: continue
                v = B[j] - E[i]; l = np.linalg.norm(v); u = (L[i][-1] - L[i][max(-4, -len(L[i]))]); w = (L[j][min(3, len(L[j]) - 1)] - L[j][0]); u = u / (np.linalg.norm(u) + 1e-9); w = w / (np.linalg.norm(w) + 1e-9); x = v / max(l, 1e-6)
                if l > .8 and (u @ x < .3 or w @ x < .3): continue
                if l <= .8 and u @ w < -.3: continue
                p = E[i] + (B[j] - E[i]) * np.linspace(0, 1, 5)[:, None]; g = blur(S, p, np.repeat(left(x)[None], 5, 0)).min() if l > .8 else 1.
                if g < .45: continue
                c = l + (2 - u @ x - w @ x) * (l > .8)
                if best is None or c < best[0]: best = (c, i, j)
        if best is None: return L
        _, i, j = best; q = np.r_[L[i], L[j]]; L = [q] + [l for k, l in enumerate(L) if k not in (i, j)]


def carry(L, S, solid, far=9.0):
    """Walls end at a building or another wall, not in the open: follow the steep band of the survey from every end."""
    from shapely.geometry import LineString, Point
    out = [q.copy() for q in L]
    for k in range(len(out)):
        others = shapely.union_all([LineString(q) for i, q in enumerate(out) if i != k and np.abs(q.mean(0) - out[k].mean(0)).max() < 80] or [LineString([(1e6, 1e6), (1e6, 1e6 + 1)])])
        for end in (0, 1):
            q = out[k] if end else out[k][::-1]; sg = 1 if end else -1; d = q[-1] - q[-min(len(q), 5)]; d = d / (np.linalg.norm(d) + 1e-9); p = q[-1]; add = []; gone = 0.
            if blur(S, p[None], sg * left(d)[None])[0] < .8: continue
            while gone < far:
                hit = others.distance(Point(p)) < .5 or solid.contains(Point(p + [X0, Y0]))
                if hit: break
                a = np.radians(np.array([-30, -20, -10, 0, 10, 20, 30])); D = np.c_[d[0] * np.cos(a) - d[1] * np.sin(a), d[0] * np.sin(a) + d[1] * np.cos(a)]; g = blur(S, p + D * .8, sg * left(D)) - .25 * np.abs(a); j = int(g.argmax())
                if g[j] < .8: break
                d = D[j]; p = p + d * .5; gone += .5; add.append(p)
            if not add: continue
            near = shapely.ops.nearest_points(others, Point(p))[0]; near = np.array(near.coords[0])
            if np.linalg.norm(near - p) < 1.2: add.append(near)
            q = np.r_[q, np.array(add)]; out[k] = q if end else q[::-1]
    return out


def length(q): return float(np.linalg.norm(np.diff(q, axis=0), axis=1).sum())


def stations(c, step=1.0):
    """Points every metre and at every corner, direction to the left (the higher side)."""
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; t = np.unique(np.r_[l, np.arange(0, l[-1], step)]); t = t[np.r_[True, np.diff(t) > .05]]; p = np.c_[np.interp(t, l, c[:, 0]), np.interp(t, l, c[:, 1])]; T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; return t, p, left(T)


# Places looked at by hand (campus metres): walls that are none, seen on the photo or because a walk really runs there
FALSE = [(2, -440, 4)]  # x, y, radius
HIGH = 2.2  # a walk never climbs a wall higher than this: there it passes below or above, and the wall stays closed


def paths():
    """Walks, roads and steps that lie on the ground: list of (line, half width per point, tags, way)."""
    import bridges
    return [(r["line"], np.asarray(r["wid"], float) / 2, r["tags"], r["way"]) for r in pickle.load(open(os.path.join(WORK, "ways_smooth.pkl"), "rb")) if not r["hidden"] and r["way"] not in bridges.BRIDGES and len(r["line"]) > 1]


def beside(p, l, w):
    """Points p next to a walk l: offset (left positive), half width there, direction of the walk, whether the point lies between its ends."""
    a, d = l[:-1], np.diff(l, axis=0); L2 = np.maximum((d * d).sum(1), 1e-12); q = p[:, None] - a[None]; t = (q * d[None]).sum(2) / L2; tc = np.clip(t, 0, 1); e = q - tc[..., None] * d[None]; k = (e ** 2).sum(2).argmin(1); i = np.arange(len(p)); e, t, tc = e[i, k], t[i, k], tc[i, k]; D = d[k] / np.sqrt(L2[k])[:, None]
    v = np.sign(D[:, 0] * e[:, 1] - D[:, 1] * e[:, 0]) * np.linalg.norm(e, axis=1); on = ~(((k == 0) & (t < 0)) | ((k == len(d) - 1) & (t > 1))); return v, w[k] * (1 - tc) + w[k + 1] * tc, D, on


def shove(p, W, tree, margin=.22, most=1.3):
    """A wall along a walk or road stands beside it: both lines are only known to about half a metre, so it is moved out of the paving."""
    from shapely.geometry import LineString
    for _ in range(2):
        T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; N = left(T); up, dn = np.zeros(len(p)), np.zeros(len(p))
        for j in tree.query(LineString(p).buffer(6)):
            l, w, t, _ = W[j]
            if t.get("highway") == "steps": continue
            v, hw, D, on = beside(p, l, w); par = on & (np.abs(T[:, 0] * D[:, 1] - T[:, 1] * D[:, 0]) < .45); hit = par & (np.abs(v) < hw + margin); lab, n = ndi.label(ndi.binary_closing(np.pad(hit, 3), iterations=3)[3:-3] & par)
            for k in range(1, n + 1):
                i = np.flatnonzero(lab == k); far = np.arange(max(i[0] - 5, 0), min(i[-1] + 6, len(p))); far = far[par[far]]; sg = np.sign(v[far].sum()) or 1.; need = np.clip(sg * (hw[i] + margin) - v[i], None if sg < 0 else 0, 0 if sg < 0 else None)
                if np.abs(need).max() > most: continue
                s = need * (left(D[i]) * N[i]).sum(1); up[i] = np.maximum(up[i], s); dn[i] = np.minimum(dn[i], s)
        s = ndi.gaussian_filter1d(ndi.maximum_filter1d(up, 5), 1.2) + ndi.gaussian_filter1d(ndi.minimum_filter1d(dn, 5), 1.2)
        if np.abs(s).max() < .02: break
        p = p + N * s[:, None]
    return p


def aside(p, W, tree, S, log, margin=.25, off=2.0):
    """A line that wavers across a walk which goes the same way does not cross it: the wall stands on one side, and only the lines are a little off.  It is put on the side where the survey has the step."""
    from shapely.geometry import LineString
    p = p.copy()
    for j in tree.query(LineString(p), predicate="intersects"):
        l, w, t, way = W[j]
        if t.get("highway") == "steps": continue
        v, hw, D, on = beside(p, l, w); lab, n = ndi.label(on & (np.abs(v) < hw + off)); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; N = left(T)
        for k in range(1, n + 1):
            i = np.flatnonzero(lab == k)
            if len(i) < 4 or (np.sign(v[i]) == np.sign(v[i[0]])).all(): continue
            along = abs((np.diff(p[i], axis=0) * D[i[:-1]]).sum())
            if along < 5 or abs(v[i[-1]] - v[i[0]]) > .45 * along: continue
            best = None
            for sg in (1, -1):
                m = np.where(sg * v[i] < hw[i] + margin, sg * (hw[i] + margin) - v[i], 0); q = p[i] + left(D[i]) * m[:, None]; rise = bilinear(S, q[:, 0] + 1.6 * N[i, 0], q[:, 1] + 1.6 * N[i, 1], .5) - bilinear(S, q[:, 0] - 1.6 * N[i, 0], q[:, 1] - 1.6 * N[i, 1], .5); c = float(rise.mean() - .3 * np.abs(m).mean())
                if best is None or c > best[0]: best = (c, q, sg)
            p[i] = best[1]; log.append((best[0], p[i[0]], t.get("highway"), way, 0., "aside"))
    return p


def close(O, W, tree, reach=5.5):
    """Short gaps between the end of a wall and the next wall are closed (longer ones between higher walls), if no walk leads through."""
    from shapely.geometry import LineString, Point
    g = [LineString(o["xy"]) for o in O]; T = shapely.STRtree(g); n = 0
    for i, o in enumerate(O):
        for e in (0, -1):
            q = Point(o["xy"][e]); best = None
            for j in T.query(q.buffer(reach)):
                d = g[j].distance(q)
                if j == i or min(o["J"], O[j]["J"]) < .8 or d > min(2.6 + 1. * min(o["J"], O[j]["J"]), reach): continue
                if best is None or d < best[0]: best = (d, j)
            if best is None or best[0] < .05: continue
            d, j = best; a = np.array(g[j].interpolate(g[j].project(q)).coords[0]); c = LineString([q, a])
            if any(LineString(W[k][0]).distance(c) < .3 for k in tree.query(c.buffer(1))): continue
            k = np.linalg.norm(O[j]["xy"] - a, axis=1).argmin(); tp, ft = O[j]["top"][k], O[j]["foot"][k]
            if min(o["top"][e], tp) - max(o["foot"][e], ft) < .3: continue  # they do not separate the same two levels
            o["xy"], o["top"], o["foot"] = (np.r_[[a], o["xy"]], np.r_[tp, o["top"]], np.r_[ft, o["foot"]]) if e == 0 else (np.r_[o["xy"], [a]], np.r_[o["top"], tp], np.r_[o["foot"], ft]); n += 1
    return n


def openings(p, drop, W, tree, log):
    """Stations of a wall that stay: gaps where walks, drives and steps lead through."""
    from shapely.geometry import LineString
    keep = np.ones(len(p), bool); g = LineString(p); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    for j in tree.query(g, predicate="intersects"):
        l, w, t, way = W[j]; x = g.intersection(LineString(l)); v, hw, D, on = beside(p, l, w); st = t.get("highway") == "steps"
        for q in getattr(x, "geoms", [x]):
            if q.geom_type != "Point": continue
            c = np.array([q.x, q.y]); r = np.hypot(*(p - c).T); k = int(r.argmin()); a = abs(T[k, 0] * D[k, 1] - T[k, 1] * D[k, 0]); ln = LineString(l); u = ln.project(q)
            if not st and (drop[k] > HIGH or min(u, ln.length - u) < .8): log.append((float(drop[k]), c, t.get("highway"), way, float(a), "closed")); continue
            i = np.flatnonzero((np.abs(v) < hw + .35) & on); i = i[np.abs(i - k) < 12] if len(i) else i; keep[i] = False; keep[max(k - 1, 0):k + 2] = False; log.append((float(drop[k]), c, t.get("highway"), way, float(a), "open"))
    return keep


def rims(S, L):
    """Edges of the raised surfaces of flats.py that lie well above the measured ground beside them: decks and forecourts end at a wall, too, even where no return fell close to it.  Higher side on the left."""
    from shapely.geometry import LineString, Point, Polygon
    B = np.load(os.path.join(WORK, "base.npz")); on = B["on"]; m = np.zeros(on.shape, bool); m[:] = on; F = [o["poly"] for o in pickle.load(open(os.path.join(WORK, "flats.pkl"), "rb"))]; import cv2
    rest = ndi.binary_opening(m & ~(fill_poly(F, .5)[:m.shape[0], :m.shape[1]] > 0 if fill_poly(F, .5).shape == m.shape else np.pad(fill_poly(F, .5) > 0, ((0, m.shape[0] - 2880), (0, m.shape[1] - 2880)))), iterations=1); rib = []
    for c in cv2.findContours(rest.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
        if len(c) > 7: rib.append(Polygon(np.c_[X0 + (c[:, 0, 0] + .5) * .5, Y1 - (c[:, 0, 1] + .5) * .5]).buffer(.35))
    U = shapely.union_all(F + rib).buffer(.5).buffer(-.5).simplify(.8); lines_ = shapely.union_all([LineString(q + [X0, Y0]) for q in L]); old = lines_.buffer(1.3); Z = dem(); out = []
    for g in getattr(U, "geoms", [U]):
        if g.area < 25: continue
        for e, r in enumerate([g.exterior, *g.interiors]):
            t, p, n = stations(np.asarray(r.coords)[:, :2] if shapely.is_ccw(r) == (e == 0) else np.asarray(r.coords)[::-1, :2]); q = p - n * 1.3; i = p + n * .8; hi, lo = bilinear(S, i[:, 0], i[:, 1], .5), bilinear(Z, q[:, 0], q[:, 1], .5); o = np.clip(((Y1 - q[:, 1]) * 2).astype(int), 0, on.shape[0] - 1), np.clip(((q[:, 0] - X0) * 2).astype(int), 0, on.shape[1] - 1)
            ok = (hi - lo > .8) & ~on[o] & ~shapely.contains_xy(old, p[:, 0], p[:, 1]); lab, k = ndi.label(ndi.binary_closing(np.pad(ok, 3), iterations=2)[3:-3])
            for j in range(1, k + 1):
                if (lab == j).sum() < 4: continue
                q = p[lab == j]
                for e in (0, -1):  # it runs on to the wall beside it
                    g = Point(q[e]); a = np.array(shapely.ops.nearest_points(lines_, g)[0].coords[0]); d = np.linalg.norm(a - q[e])
                    if d < 3.2: a = a + (a - q[e]) / max(d, 1e-6) * .3; q = np.r_[[a], q] if e == 0 else np.r_[q, [a]]
                out.append(q - [X0, Y0])
    return out


def main():
    import shapely.ops, osm
    from shapely.geometry import LineString, Point, Polygon
    from heights import bins, without_holes
    t0 = time.time(); S = np.load(os.path.join(WORK, "base.npz"))["S"].astype(np.float64); L = lidar(); X = without_holes(L["xyz"][L["cls"] == 2].astype(np.float64) - (0, 0, BASE)); X = np.r_[X, np.load(os.path.join(WORK, "flats.npz"))["xyz"]]; Q, st = bins(np.c_[X[:, 0] - X0, X[:, 1] - Y0, X[:, 2]]); houses = shapely.union_all([Polygon(o["footprint"]).buffer(0) for o in buildings() if o["core"]])
    f = os.path.join(WORK, "lines.pkl")
    if "again" in sys.argv and os.path.exists(f): L = pickle.load(open(f, "rb"))
    else:
        gy, gx = np.gradient(S, .5); r, c = np.nonzero(ndi.maximum_filter(np.hypot(gx, gy), 3) > .6); k = (r > 4) & (c > 4) & (r < 2876) & (c < 2876); r, c = r[k], c[k]; xy = np.c_[c * .5, 1440 - r * .5]; k = ~shapely.contains_xy(houses.buffer(-1), xy[:, 0] + X0, xy[:, 1] + Y0); xy = xy[k]; E = edges(xy, Q, st); print("steep places", len(xy), round(time.time() - t0, 1), "s")
        J, r2, r1, gap = E[:, 0], E[:, 4], E[:, 5], E[:, 6]; strong = (J > .5) & (r2 < .55 * r1) & (r2 < .10 + .07 * J) & (gap < 1.7); weak = (J > 1.2) & (r2 < .6 * r1) & (r2 < .12 + .08 * J) & (gap < 3.6) & ~strong; P = xy + E[:, 1:3] * np.where(strong, E[:, 3], E[:, 3] + E[:, 9])[:, None]; k = strong | weak; k &= ~shapely.contains_xy(houses.buffer(-1), P[:, 0] + X0, P[:, 1] + Y0)
        L = lines(P[k], E[k, 1:3], np.where(strong, 1., .35)[k]); L = join(L, S); L = carry(L, S, houses); L = join(L, S); pickle.dump(L, open(f, "wb"))
    print("lines", len(L), round(sum(map(length, L))), "m", round(time.time() - t0, 1), "s"); E = rims(S, L); print("edges of raised surfaces", len(E), round(sum(map(length, E))), "m"); L = [(q, False) for q in L] + [(q, True) for q in E]; Z = dem()
    F = pickle.load(open(os.path.join(WORK, "final.pkl"), "rb")); near = shapely.union_all([F["patch"][m] for m in ("concrete", "brick", "asphalt", "stone", "track", "court")] + [F["road"], houses]).buffer(4); shapely.prepare(near); d = osm.load(); creek = shapely.union_all([LineString(osm.coords(d, n)) for n, t in d["ways"].values() if t.get("waterway") in ("stream", "river", "ditch") and len(n) > 1]).buffer(3.5); shapely.prepare(creek); W = paths(); tree = shapely.STRtree([LineString(l) for l, *_ in W]); out, nat, log = [], [], []; edge = houses.boundary; shapely.prepare(houses); flat = ndi.binary_dilation(np.load(os.path.join(WORK, "base.npz"))["on"], iterations=3)
    near_ = cKDTree(np.c_[X[:, 0] - X0, X[:, 1] - Y0]); XL = np.c_[X[:, 0] - X0, X[:, 1] - Y0, X[:, 2]]
    for q, rim in L:
        c = curve(tidy(straighten(q, .8) if rim else settle(q, XL, near_, Q, st)[0]))
        if length(c) < 2.5: continue
        t, p, n = stations(c); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; z = sides(p, left(T), Q, st); p = p + [X0, Y0]  # heights where the returns have the step
        if not rim: p = shove(aside(p, W, tree, S, log), W, tree); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
        if rim: i, o = p + left(T) * .8, p - left(T) * 1.5; z[:, 0] = bilinear(S, i[:, 0], i[:, 1], .5); lo = bilinear(Z, o[:, 0], o[:, 1], .5); z[:, 3] = np.where(np.isfinite(z[:, 3]) & (z[:, 3] < z[:, 0] - .5), z[:, 3], lo)  # few returns below: the survey knows the ground there
        ok = np.isfinite(z[:, 0]) & np.isfinite(z[:, 3])
        if ok.sum() < 2: continue
        top, foot = (ndi.gaussian_filter1d(ndi.median_filter(np.interp(t, t[ok], z[ok, k]), 5, mode="nearest"), 1.2, mode="nearest") for k in (0, 3)); keep = openings(p, top - foot, W, tree, log)
        for x, y, r in FALSE: keep &= np.hypot(*(p - (x, y)).T) > r
        lab, m = ndi.label(keep)
        for k in range(1, m + 1):
            i = np.flatnonzero(lab == k)
            if len(i) < 3: continue
            xy, tp, ft = p[i], top[i], foot[i]; j = tp - ft; ln = length(xy); man = float((shapely.contains_xy(near, xy[:, 0], xy[:, 1]) | flat[np.clip(((Y1 - xy[:, 1]) * 2).astype(int), 0, 2879), np.clip(((xy[:, 0] - X0) * 2).astype(int), 0, 2879)]).mean()); wet = float(shapely.contains_xy(creek, xy[:, 0], xy[:, 1]).mean()); own = float((shapely.contains_xy(houses, xy[:, 0], xy[:, 1]) | (shapely.distance(shapely.points(xy), edge) < .3)).mean())
            for e in (0, -1):  # reaches a building: carried on into it, where the ground may close the step unseen
                g = Point(xy[e]); dd = houses.distance(g)
                if dd < .8: a = np.array(shapely.ops.nearest_points(houses, g)[0].coords[0]) if dd > 0 else xy[e]; b = xy[e] - xy[2 if e == 0 else -3]; b = b / (np.linalg.norm(b) + 1e-9); a = a + b * 1.3 if houses.contains(Point(a + b * .6)) else a; xy, tp, ft = (np.r_[[a], xy], np.r_[tp[0], tp], np.r_[ft[0], ft]) if e == 0 else (np.r_[xy, [a]], np.r_[tp, tp[-1]], np.r_[ft, ft[-1]])
            o = dict(xy=xy, top=tp, foot=ft, J=float(np.median(j)), len=ln, man=man, house=own > .7); (out if o["J"] > .6 and np.percentile(j, 80) > .75 and ln > 3.0 and man > .4 and not (wet > .5 and o["J"] < 2.5) else nat).append(o)
    print("gaps closed", close(out, W, tree))
    for name, a in (("walls", out), ("left out", nat)): print(name, len(a), round(sum(o["len"] for o in a)), "m; heights p10 p50 p90", np.percentile(np.concatenate([o["top"] - o["foot"] for o in a]), [10, 50, 90]).round(2))
    for dr, c, h, way, a, what in sorted(log, key=lambda q: -q[0]): print(f"  {what:6s} {dr:4.1f} m at x {c[0]:.0f} z {-c[1]:.0f} {h} way {way} angle {a:.2f}")
    pickle.dump(out, open(os.path.join(WORK, "walls.pkl"), "wb")); pickle.dump(nat, open(os.path.join(WORK, "walls_nat.pkl"), "wb")); print(round(time.time() - t0, 1), "s")


if __name__ == "__main__": main()
