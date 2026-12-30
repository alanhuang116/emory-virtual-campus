"""Clean ground heights from the lidar ground returns and the finished layout.

Streets and everything else are fitted separately (local planes, robust weights), so kerbs do not smear into the pavement and lidar noise
(2-3 cm) does not make walks bumpy.  Outside a street edge the 1 m grid runs from street level at the edge to the true level 1 m behind it;
the ground mesh adds the kerb upstand h * (1 - d) back on, see kerbs.py.

Retaining walls (walls.py) and the rims of pits and sunken courts (wishes.py) are barriers: a point of the ground only learns from returns that it can see past them, and the
grid cells that they cross are cut along the line with separate heights on both sides (cut.py).  Away from walls the ground stays within 0.3 m of the survey, and it is nowhere steeper than 45 degrees.

Output .cache/ground/heights.npz: z (1441 x 1441 corner samples, world Y), raw (the same before it was lowered under the floors of finished buildings), zR street surface, zO other ground; cuts.pkl (Cuts, heights of its
points); public/assets/ground/height_core.bin.gz in the format of world/terrain_core.bin.gz, cuts.bin.gz, and their record terrain.core in world.json.
"""
import gzip, json, os, pickle, time
import numpy as np, shapely
from numba import njit, prange
from scipy import ndimage as ndi
from gcommon import *
import cut, edits, strips


@njit(parallel=True, cache=True)
def fit(Q, z0, P, start, n, sig, sr, rmax, need, seg, sst):
    """Local plane at every query point Q[m,2] from points P[k,3] binned in 1 m cells (start[n*n+1], sorted by cell), as far as they can be seen past the barriers `seg` (cut.buckets)."""
    out = np.full(len(Q), np.nan); cnt = np.zeros(len(Q), np.int32)
    for i in prange(len(Q)):
        qx, qy = Q[i, 0], Q[i, 1]; ref = z0[i]; s = sig[i]; D = np.empty((700, 3)); B = np.empty((200, 4))
        for attempt in range(3):
            r = min(rmax, 2.6 * s); cx, cy = int(np.floor(qx)), int(np.floor(qy)); k = int(np.ceil(r)); best = 0.; ok = False; off = 9.; c = nb = 0
            for gy in range(max(cy - k - 1, 0), min(cy + k + 2, n)):
                for j in range(sst[gy * n + max(cx - k - 1, 0)], sst[gy * n + min(cx + k + 1, n - 1) + 1]):
                    if nb < 200: B[nb, 0] = seg[j, 0]; B[nb, 1] = seg[j, 1]; B[nb, 2] = seg[j, 2]; B[nb, 3] = seg[j, 3]; nb += 1
            for gy in range(max(cy - k, 0), min(cy + k + 1, n)):
                for j in range(start[gy * n + max(cx - k, 0)], start[gy * n + min(cx + k, n - 1) + 1]):
                    dx = P[j, 0] - qx; dy = P[j, 1] - qy
                    if dx * dx + dy * dy > r * r or c >= 700: continue
                    see = True
                    for t in range(nb):
                        if cut._cross(qx, qy, P[j, 0], P[j, 1], B[t, 0], B[t, 1], B[t, 2], B[t, 3]): see = False; break
                    if see: D[c, 0] = dx; D[c, 1] = dy; D[c, 2] = P[j, 2]; c += 1
            if c < need: s *= 1.7; continue
            zc = ref
            if nb:  # the survey grid is a slope across a wall and tells nothing here
                m = 0; h = np.empty(c)
                for w_ in (1.2, 1.8, 9.):
                    m = 0
                    for j in range(c):
                        if D[j, 0] ** 2 + D[j, 1] ** 2 < (w_ * s) ** 2: h[m] = D[j, 2]; m += 1
                    if m >= 5: break
                zc = np.median(h[:m])
            for it in range(3):
                A00 = A01 = A02 = A11 = A12 = A22 = b0 = b1 = b2 = 0.
                for j in range(c):
                    dx, dy = D[j, 0], D[j, 1]; d2 = dx * dx + dy * dy; e = (D[j, 2] - zc) / (sr if it == 0 else sr * .6); lim = 1. + .12 * np.sqrt(d2) / sr; w = np.exp(-d2 / (2 * s * s) - .5 * (e / lim) ** 2); h_ = D[j, 2] - ref
                    A00 += w; A01 += w * dx; A02 += w * dy; A11 += w * dx * dx; A12 += w * dx * dy; A22 += w * dy * dy; b0 += w * h_; b1 += w * dx * h_; b2 += w * dy * h_
                if A00 < 1.5: break
                rd = .04 * s * s * A00; A11 += rd; A22 += rd; d = A00 * (A11 * A22 - A12 * A12) - A01 * (A01 * A22 - A12 * A02) + A02 * (A01 * A12 - A11 * A02)
                if abs(d) < 1e-9: break
                off = np.sqrt(A01 * A01 + A02 * A02) / A00; best = ref + (b0 * (A11 * A22 - A12 * A12) - A01 * (b1 * A22 - A12 * b2) + A02 * (b1 * A12 - A11 * b2)) / d; zc = best; ok = True
            if ok and off < .75 * s + .15: out[i] = best; cnt[i] = c; break  # not when it would extrapolate, for example under a building
            s *= 1.7
    return out, cnt


def bins(P, n=1440):
    c = np.clip(np.floor(P[:, 1]).astype(np.int64), 0, n - 1) * n + np.clip(np.floor(P[:, 0]).astype(np.int64), 0, n - 1); o = np.argsort(c, kind="stable"); s = np.zeros(n * n + 1, np.int64); np.add.at(s, c + 1, 1); return P[o], np.cumsum(s)


def without_holes(X):
    """Areaways and light wells at walls (tools/geo/pits.py) take the height of the ground around them instead of the returns from their floor."""
    d = np.load(os.path.join(GEO, "dem_half.npz")); H = d["hole"]; r = np.clip(np.rint((Y1 - X[:, 1]) * 2).astype(int), 0, H.shape[0] - 1); c = np.clip(np.rint((X[:, 0] - X0) * 2).astype(int), 0, H.shape[1] - 1); X = X[~H[r, c]]; r, c = np.nonzero(H)
    return np.r_[X, np.c_[X0 + c * .5, Y1 - r * .5, d["z"][r, c] - BASE]]


def frame(l, p):
    """Station along and offset across (left positive) of points [k,2] on a polyline [n,2]."""
    a, d = l[:-1], np.diff(l, axis=0); L2 = np.maximum((d * d).sum(1), 1e-12); L = np.r_[0, np.cumsum(np.sqrt(L2))]; u, v = np.zeros(len(p)), np.zeros(len(p))
    for i in range(0, len(p), 20000):
        q = p[i:i + 20000, None] - a[None]; t = np.clip((q * d[None]).sum(2) / L2, 0, 1); e = q - t[..., None] * d[None]; k = (e ** 2).sum(2).argmin(1); j = np.arange(len(q)); t, e = t[j, k], e[j, k]; u[i:i + 20000] = L[k] + t * np.sqrt(L2[k]); v[i:i + 20000] = np.sign(d[k, 0] * e[:, 1] - d[k, 1] * e[:, 0]) * np.linalg.norm(e, axis=1)
    return u, v, L[-1]


@njit(cache=True)
def profile(S, u, v, z, sig, fall):
    """Height and cross fall of a walk at the stations S from ground returns (sorted by u): local lines along the walk, robust, with one gentle slope across."""
    n = len(S); h = np.full(n, np.nan); c = np.zeros(n); a0 = 0
    for k in range(n):
        while a0 < len(u) and u[a0] < S[k] - 3 * sig: a0 += 1
        a1 = a0
        while a1 < len(u) and u[a1] < S[k] + 3 * sig: a1 += 1
        if a1 - a0 < 8: continue
        zc = np.median(z[a0:a1]); s1 = 0.; cf = 0.; ok = True
        for it in range(4):
            A = np.zeros((3, 3)); b = np.zeros(3); near = 0.
            for j in range(a0, a1):
                du = u[j] - S[k]; e = (z[j] - zc - s1 * du - cf * v[j]) / (.25 if it == 0 else .06); w = np.exp(-.5 * (du / sig) ** 2) / (1 + e * e); q = (1., du, v[j]); near += np.exp(-.5 * (du / sig) ** 2)
                for r in range(3):
                    b[r] += w * q[r] * z[j]
                    for t in range(3): A[r, t] += w * q[r] * q[t]
            if near < 3 or A[0, 0] < 1: ok = False; break
            A[1, 1] += .03 * A[0, 0]; A[2, 2] += .12 * A[0, 0]; x = np.linalg.solve(A, b); zc, s1, cf = x[0], x[1], min(max(x[2], -fall), fall)
        if ok: h[k] = zc; c[k] = cf
    return h, c


def bank(a):
    """How much higher or lower than paving the ground may lie, a metres behind the level strip along its edge: a bank of 1:2, beyond 1.5 m of 1:1."""
    return np.where(a < 1.5, .5 * np.maximum(a, 0), a - .75)


def feet(D, P, reach):
    """Points outside a paved area (signed distance raster D, 0.25 m) but not further than reach: index, distance, direction away from the edge."""
    f = lambda q: bilinear(D, q[:, 0], q[:, 1], .25, corner=False); d = f(P); i = np.flatnonzero((d > 0) & (d < reach)); q = P[i]; g = np.c_[f(q + (.5, 0)) - f(q - (.5, 0)), f(q + (0, .5)) - f(q - (0, .5))]; l = np.linalg.norm(g, axis=1); k = l > .6; return i[k], d[i][k], g[k] / l[k][:, None]


def grade(b, P, X, F, C, seg, sst, base, S1, wide):
    """Walks keep their own even surface: fitted along their centre line from the returns between their edges, so that a bank or a wall beside a walk does not wave into it.  Every grid cell that the walk touches
    lies in its plane; behind that strip the ground falls or rises by at most 1:2 (bank), if it takes no more than a metre of cut or fill.  Plazas and streets the same way, from returns inside their edges.  b: heights of the points P [k,2] (grid nodes, then the free
    corners of C); S1: the survey there; wide: [(signed distance raster, returns (bins), sigma, True if a kerb stands at the edge)].  Returns the heights and which points have a paved neighbour."""
    from scipy.spatial import cKDTree
    num, den = np.zeros(len(b)), np.zeros(len(b)); lo, hi = np.full(len(b), -1e9), np.full(len(b), 1e9); t, T = cKDTree(X[:, :2]), cKDTree(P); n = 0; g = cut.Ground(b[:1441 ** 2].reshape(1441, 1441), (C, b[1441 ** 2:])).height(X[:, 0], X[:, 1]); near = np.abs(X[:, 2] - g) < .6; loc = np.array([X0, Y0]); take = lambda q: np.unique(np.concatenate([np.asarray(k, int) for k in q])) if len(q) else np.zeros(0, int)
    def put(i, d, y, sure, strip=True):
        """d: metres outside the edge (negative on the paving); y: height of the paving carried on to the point."""
        if strip: e = np.clip((1.6 - d) / .55, 0, 1); e = e * e * (3 - 2 * e) * sure; v = b[i] + np.clip(y - b[i], *(lambda m: (-m, m))(np.where(d < 0, .35, 1.4))); q = e ** 2 + 1e-9; num[i] += q * v; den[i] += q
        k = (d > (1.05 if strip else 1.)) & (sure > .5); j = i[k]; m = bank(d[k] - 1.05) + (0 if strip else .35); lo[j] = np.maximum(lo[j], y[k] - m); hi[j] = np.minimum(hi[j], y[k] + m)
    for l, w, _ in F["chains"]:
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))]
        if L[-1] < 5 or np.median(w) > 7: continue
        S = np.linspace(0, L[-1], int(L[-1] / .5) + 1); m = np.c_[np.interp(S, L, l[:, 0]), np.interp(S, L, l[:, 1])]; W = np.interp(S, L, w); r = float(W.max()) / 2; foot = lambda u: np.c_[np.interp(u, S, m[:, 0]), np.interp(u, S, m[:, 1])]; hit = take(t.query_ball_point(m[::2], r + .6)); hit = hit[near[hit]] if len(hit) else hit
        if len(hit) < 20: continue
        u, v, _ = frame(m, X[hit, :2]); k = np.abs(v) < np.interp(u, S, W) / 2 - .12; k[k] &= ~cut._blocked(X[hit[k], :2] - loc, foot(u[k]) - loc, seg, sst); o = np.argsort(u[k]); u, v, z = u[k][o], v[k][o], X[hit, 2][k][o]
        if len(u) < 20: continue
        h, c = profile(S, u, v, z, 1.5, .05); ok = np.isfinite(h)
        if ok.sum() < 4: continue
        i = take(T.query_ball_point(m[::2], r + 4.2)); u, v, _ = frame(m, P[i]); hw = np.interp(u, S, W) / 2; k = (np.abs(v) < hw + 4) & ~cut._blocked(P[i] - loc, foot(u) - loc, seg, sst); i, u, v, hw = i[k], u[k], v[k], hw[k]
        if not len(i): continue
        f = lambda q: np.interp(u, S[ok], q[ok]); put(i, np.abs(v) - hw, f(h) + f(c) * np.clip(v, -hw - .4, hw + .4), np.interp(u, S, ok.astype(float))); n += 1
    for D, (Q, st), sig, kerb in wide:
        i, d, g = feet(D, P, 4.); f0 = P[i] - g * (d + .3)[:, None]; f1 = f0 - g * 1.5; z0, z1 = (fit(q - loc, bilinear(base, q[:, 0], q[:, 1], .5), Q, st, 1440, np.full(len(q), sig), .22, 6., 6, seg, sst)[0] for q in (f0, f1)); y = z0 + np.nan_to_num(np.clip((z0 - z1) / 1.5, -.06, .06)) * (np.minimum(d, 1.4) + .3); k = np.isfinite(z0) & ~cut._blocked(P[i] - loc, f0 - loc, seg, sst); put(i[k], d[k], y[k], np.ones(k.sum()), not kerb)
    a = np.sqrt(np.clip(den, 0, 1)); out = np.where(den > 1e-6, b * (1 - a) + num / np.maximum(den, 1e-9) * a, b); d = np.abs(out - b)[a > .5]; print("walks graded", n, "points", int((a > .5).sum()), "change p50 p90 p99 m", np.percentile(d, [50, 90, 99]).round(3))
    m = (lo + hi) / 2; x = lo > hi; lo, hi = np.where(x, m, lo), np.where(x, m, hi); q = np.where(a < .98, np.clip(out, lo, hi), out); far = np.maximum(np.abs(out - S1), .8); q = np.clip(q, S1 - far, S1 + far); d = np.abs(q - out); k = d > .02; print("banks beside paving", int(k.sum()), "points, change p50 p90 max m", np.percentile(d[k], [50, 90, 100]).round(2)); return q, (den > 1e-6) | (lo > -1e8)


def fill(h, S, E, D, blind, foot):
    """Heights where nothing was measured (under buildings, in gaps): they run on from the known ground around them with the slopes of the survey S, but not with steps that the survey invents where no return
    fell (blind), and level along the foot of the houses (foot).  E, D: grid edges (to the east, to the south) that a barrier cuts."""
    from scipy.sparse import coo_matrix, diags
    from scipy.sparse.linalg import cg
    H = h.copy(); un = np.isnan(H); idx = np.full(H.shape, -1); idx[un] = np.arange(un.sum()); m = int(un.sum()); I, J, V, rhs, dia = [], [], [], np.zeros(m), np.full(m, 1e-4)
    for ax, C in ((1, E), (0, D)):
        a = (slice(None), slice(0, -1)) if ax else (slice(0, -1), slice(None)); b = (slice(None), slice(1, None)) if ax else (slice(1, None), slice(None)); k = ~C[a] & (un[a] | un[b]); ia, ib = idx[a][k], idx[b][k]; d = np.clip(S[a][k] - S[b][k], -.7, .7); d = np.where((blind[a][k] | blind[b][k]) & (np.abs(d) > .2), 0, d); d = np.where(foot[a][k] | foot[b][k], np.clip(d, -.05, .05), d); ha, hb = H[a][k], H[b][k]
        q = ia >= 0; np.add.at(dia, ia[q], 1); np.add.at(rhs, ia[q], d[q] + np.where(ib[q] < 0, hb[q], 0)); w = ib >= 0; np.add.at(dia, ib[w], 1); np.add.at(rhs, ib[w], -d[w] + np.where(ia[w] < 0, ha[w], 0)); t = q & w; I += [ia[t], ib[t]]; J += [ib[t], ia[t]]; V += [np.full(2 * t.sum(), -1.)]
    rhs += 1e-4 * S[un]; A = coo_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), (m, m)).tocsr() + diags(dia); x, info = cg(A, rhs, x0=S[un], rtol=1e-6, maxiter=4000, M=diags(1 / dia)); H[un] = x; print("filled", m, "nodes", "" if not info else f"not finished: {info}"); return H


@njit(cache=True)
def ease(H, E, D, free, most, sweeps):
    """No bank steeper than `most` along the grid: neighbours that differ more give way half each (free = how much a node may move)."""
    n = H.shape[0]
    for s in range(sweeps):
        worst = 0.
        for r in range(n):
            for c in range(n):
                for k in range(2):
                    r1, c1 = (r, c + 1) if k == 0 else (r + 1, c)
                    if r1 >= n or c1 >= n or (E[r, c] if k == 0 else D[r, c]): continue
                    d = H[r, c] - H[r1, c1]; x = abs(d) - most; f = free[r, c] + free[r1, c1]
                    if x <= 0 or f == 0: continue
                    q = x * (1. if d > 0 else -1.); H[r, c] -= q * free[r, c] / f; H[r1, c1] += q * free[r1, c1] / f; worst = max(worst, x)
        if worst < .01: break
    return worst


@njit(cache=True)
def lower(H, x, y, t, sweeps):
    """Smallest lowering of the grid (triangles cut north-west to south-east) that brings it under the height t at every point."""
    n = H.shape[1]; worst = 0.
    for s in range(sweeps):
        worst = 0.
        for k in range(len(x)):
            c, r = int(x[k]), int(y[k]); fx, fy = x[k] - c, y[k] - r
            if fx >= fy: wb = fx - fy; wa = 1 - fx; we = fy; rb, cb = r, c + 1
            else: wb = fy - fx; wa = 1 - fy; we = fx; rb, cb = r + 1, c
            e = wa * H[r, c] + wb * H[rb, cb] + we * H[r + 1, c + 1] - t[k]
            if e > 0: q = e / (wa * wa + wb * wb + we * we); H[r, c] -= q * wa; H[rb, cb] -= q * wb; H[r + 1, c + 1] -= q * we; worst = max(worst, e)
        if worst < .002: break
    return worst


def spans():
    """Floors of the bridge models near the ground, in the form of footprints.pkl."""
    import wishes; out = {}
    for n, f in wishes.files():
        if not wishes.bridge(n): continue
        d = np.load(f, allow_pickle=False); p = d["col_pos"].astype(float); t = np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1)[d["col_idx"].reshape(-1, 3)]; m = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); t = t[np.abs(m[:, 2]) > .8 * np.linalg.norm(m, axis=1)]; at = []
        for a, b, c in t:
            lo, hi = np.floor(np.minimum(np.minimum(a, b), c)[:2] * 4) / 4, np.maximum(np.maximum(a, b), c)[:2]; x, y = (v.ravel() for v in np.meshgrid(np.arange(lo[0], hi[0] + .25, .25), np.arange(lo[1], hi[1] + .25, .25))); D = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]); u = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / D; v = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / D; k = (u >= 0) & (v >= 0) & (u + v <= 1); at.append(np.c_[x, y, a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])][k])
        out[n] = dict(at=np.concatenate(at), floors=[g for g in shapely.get_parts(shapely.union_all(shapely.polygons(t[..., :2]).tolist(), grid_size=1 / 256))])
    return out


def carve(H, h, C, seg, sst):
    """The ground passes under the floors that finished buildings and bridges bring along (loggias, landings, steps, decks): 1.5 cm at their edge, 10 cm further in."""
    from scipy.spatial import cKDTree
    f = os.path.join(WORK, "footprints.pkl"); M = {**(pickle.load(open(f, "rb")) if os.path.exists(f) else {}), **spans()}; H, h = H.copy(), h.copy(); own = np.zeros((1441, 1441), bool); own[[r for r, *_ in C.cells], [c for _, c, *_ in C.cells]] = True; T = cKDTree(np.c_[C.x, C.y]) if len(C.x) else None
    for n, q in M.items():
        if not len(q["at"]) or not q["floors"]: continue
        P = np.asarray(q["at"], float); P = P[~np.any([np.hypot(P[:, 0] - cx, P[:, 1] - cy) < r for cx, cy, r in edits.PIERS], 0)]; U = shapely.union_all(q["floors"])
        if not len(P): continue
        d = shapely.distance(shapely.points(P[:, 0], P[:, 1]), shapely.boundary(U)); d = np.where(shapely.contains_xy(U, P[:, 0], P[:, 1]), d, 0); t = P[:, 2] - .015 - .085 * np.clip((d - .45) / .6, 0, 1); x, y = P[:, 0] - X0, Y1 - P[:, 1]; k = (x > 1) & (x < 1439) & (y > 1) & (y < 1439); x, y, t = x[k], y[k], t[k]
        if T is not None:  # corners on a barrier below a floor
            dd, j = cKDTree(np.c_[X0 + x, Y1 - y]).query(np.c_[C.x, C.y], distance_upper_bound=.3); i = np.flatnonzero(np.isfinite(dd)); i = i[(h[i] - t[j[i]] < 1.3) & ~cut._blocked(np.c_[C.x[i] - X0, C.y[i] - Y0], np.c_[x[j[i]], Y1 - y[j[i]] - Y0], seg, sst)]; h[i] = np.minimum(h[i], t[j[i]])  # not across the barrier: the rim of a pit stays up
        k = ~own[y.astype(int), x.astype(int)]; x, y, t = x[k], y[k], t[k]; e = bilinear(H, X0 + x, Y1 - y, 1.0) - t; k = e < 1.3; w = lower(H, x[k], y[k], t[k], 400); print("  under", n, "samples", len(x), "to lower", int((e > 0).sum()), "deepest", round(float(e.max(initial=0)), 2), "left", round(w, 3), "too deep", int((~k).sum()))
    return H, h


def signed_distance(poly, res=.25):
    """Metres to the polygon edge, positive outside, on a raster of the core (pixel centres)."""
    m = fill_poly([poly], res) > 0; return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)).astype(np.float32) * res - np.where(m, -.5, .5).astype(np.float32) * res


def crown(g, h, rise, reach):
    """Height of a bed that rises behind its walls: h along its edge."""
    e = g.boundary; shapely.prepare(e); return lambda x, y: h + rise * (1 - np.exp(-shapely.distance(e, shapely.points(x, y)) / reach))


def barriers(log=print):
    """Lines along which the ground steps: walls of walls.py, except where a building says itself how the ground lies; and rings [(polygon, height inside, how, name)], how: "max" = not above, "is" = exactly.
    Last result: what lies below bridges [(polygon, height)]: no step there, the ground beside it falls or rises as a bank."""
    import walls, wishes
    M = wishes.models(); T = wishes.terrain(); T["walls"] = [w if w.get("src") == "hand" else {**w, "src": "model"} for w in wishes.centred([w for w in T["walls"] + edits.WALLS if w.get("src") != "hand" and (w.get("src") == "model" or "file" in w)])] + [{"src": "hand", **w} for w in edits.WALLS if w.get("src") != "model"]; T["meet"] = [q for q in T["meet"] + edits.MEET if q["what"] not in edits.NO_BANK]; low = [(shapely.Polygon(q["poly"]).buffer(0), q["max"]) for q in T["lower"] if q["file"].startswith("bridges")]
    R = [(g, z, "max", n) for n, g, z, _ in wishes.pits(M)] + [(shapely.Polygon(q["poly"]).buffer(0), q["max"], "max", q["what"]) for q in T["lower"] if not q["file"].startswith("bridges")] + [(g, z, "is", n) for n, g, z in edits.SOIL] + [(g, crown(g, q["h"], *q["crown"]) if "crown" in q else q["h"], "is", q["what"]) for q in T["soil"] for g in [shapely.Polygon(q["poly"]).buffer(0)]]; CORE = shapely.box(X0 + 3, Y0 + 3, X1 - 3, Y1 - 3); part = lambda g: g if g.within(CORE) else max(shapely.get_parts(g.intersection(CORE)), key=shapely.area, default=shapely.Polygon()); R = [(part(r[0]), *r[1:]) for r in R]; R = [r for r in R if r[0].geom_type == "Polygon" and r[0].area > 0]  # a pit that crosses the border of the core is dug as far as the core goes
    f = os.path.join(WORK, "stairs.pkl"); ST = pickle.load(open(f, "rb"))["stairs"] if os.path.exists(f) else []; steps = shapely.union_all([u["poly"] for o in ST for u in o["units"]]); shapely.prepare(steps)
    W = pickle.load(open(os.path.join(WORK, "walls.pkl"), "rb")); near = shapely.union_all([g.boundary.buffer(1.0).union(g) for g, *_ in R] + [g.buffer(1.0) for g, _ in low] + [shapely.convex_hull(shapely.multipoints(np.array(q["points"])[:, :2])) for q in T["set"]] + edits.NOT_WALLS + [shapely.LineString(q["xy"]).buffer(1.6) for q in T["walls"]]) if R else shapely.Polygon(); out = []; shapely.prepare(near)
    for w in W:
        p = w["xy"]; k = ~shapely.contains_xy(near, p[:, 0], p[:, 1]); lab, n = ndi.label(k); out += [dict(xy=p[lab == i], top=w["top"][lab == i], foot=w["foot"][lab == i], src="house" if w["house"] else "found") for i in range(1, n + 1) if (lab == i).sum() > 2]
    if len(ST):  # stairs open the walls that they pass; pieces that only run along one go too
        cutout = []
        for w in out:
            k = ~shapely.contains_xy(steps.buffer(.12), w["xy"][:, 0], w["xy"][:, 1]); lab, n = ndi.label(k)
            for i in range(1, n + 1):
                m = lab == i
                if m.sum() > 1 and (shapely.distance(shapely.points(w["xy"][m]), steps) > .9).any(): cutout.append(dict(w, xy=w["xy"][m], top=w["top"][m], foot=w["foot"][m]))
        out = cutout + flanks(ST)
    for q in T["meet"]:  # the end of a road at a deck: higher side = road, foot = the ground in front of the abutment
        l, h = meeting(q, T); own = [(g, z) for g, z in low if g.distance(shapely.LineString(l)) < 1.0]
        if not own: continue
        e, f = l[1] - l[0], l[-1] - l[-2]; l[0] -= e / np.hypot(*e) * .25; l[-1] += f / np.hypot(*f) * .25; T["walls"].append(dict(what=q["what"], xy=l, top=h, foot=[max(v for _, v in own)] * len(l), src="meet"))
    for q in T["walls"]:  # given by a modeller, who draws them, or by hand: a station every metre
        p = np.array(q["xy"], float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.unique(np.r_[L, np.arange(0, L[-1], 1.0)]); t = t[np.r_[True, np.diff(t) > .05]]; out.append(dict(xy=np.c_[np.interp(t, L, p[:, 0]), np.interp(t, L, p[:, 1])], top=np.interp(t, L, q["top"]), foot=np.interp(t, L, q["foot"]), src=q.get("src", "model"), what=q["what"], file=q.get("file")))
    pickle.dump(out, open(os.path.join(WORK, "barriers.pkl"), "wb")); log("barriers:", len(out), "walls, of them", len(T["walls"]), "given;", len(R), "rings;", len(low), "places below bridges"); return out, R, T, M, low, ST


def meeting(q, T):
    """A line where road and deck meet, with the road on its left, and the height of the deck at each of its corners."""
    l = np.array(q["line"], float)[:, :2]; h = np.broadcast_to(np.asarray(q["h"], float), len(l)).copy(); U = shapely.union_all([shapely.Polygon(d["poly"]).buffer(0) for d in T["deck"]]); k = int(np.hypot(*np.diff(l, axis=0).T).argmax()); m = (l[k] + l[k + 1]) / 2; d = l[k + 1] - l[k]; d = d / np.hypot(*d) * .4; a, b = (shapely.Point(m + v).distance(U) for v in (np.array([-d[1], d[0]]), np.array([d[1], -d[0]]))); return (l[::-1], h[::-1]) if a < b else (l, h)


def heads(T, H, x, y, dn, low, seg, sst, reach=5.0):
    """In front of the end of a deck the road keeps its height, however deep the ground lies below the deck, and a bank falls away on both sides.  Returns the lowest height allowed at every point; where nothing
    is known of the ground under a deck, it runs on below it for a metre, else to the abutment.  Second: the points of the road there, which nothing may move any more."""
    from scipy.spatial import cKDTree
    hold = np.full(len(x), -1e9); pin = np.zeros(len(x), bool); U = shapely.union_all([p for p, _ in low]) if len(low) else shapely.Point(1e6, 1e6)
    for q in T["meet"]:
        l, h = meeting(q, T); d = np.diff(l, axis=0); n = np.c_[-d[:, 1], d[:, 0]] / np.hypot(*d.T)[:, None]; side = lambda t: shapely.union_all([shapely.Polygon([a, b, b + v * t, a + v * t]).buffer(0) for a, b, v in zip(l[:-1], l[1:], n)]); g = shapely.LineString(l)
        i, e = sided(side(reach), x, y, seg, sst, 3.0); P = shapely.points(x[i], y[i]); L = np.r_[0, np.cumsum(np.hypot(*d.T))]; t = shapely.distance(P, g); z = np.interp(shapely.line_locate_point(g, P), L, h); r = (dn[i] < -.5) & (e < .01) & (t > 1)
        if r.sum() > 3: H[i] = np.maximum(H[i], z + np.clip(np.median((H[i[r]] - z[r]) / t[r]), -.12, .12) * t - .05 - 1.1 * e)  # the walks beside a street rise with it
        k = e < .35; pin[i[e < .8]] = True
        if k.any(): j = cKDTree(np.c_[x[i[k]], y[i[k]]]).query(np.c_[x[i], y[i]])[1]; hold[i] = np.maximum(hold[i], H[i[k]][j] - 1.1 * np.maximum(e - .8, 0))
        i, e = sided(side(-1.4), x, y, seg, sst, 1.2); P = shapely.points(x[i], y[i]); k = ~shapely.intersects(U, P); i, e, P = i[k], e[k], P[k]
        if len(i): H[i] = np.maximum(H[i], np.interp(shapely.line_locate_point(g, P), L, h) - .05 - .1 * shapely.distance(P, g) - 1.1 * e)
    return hold, pin


def flanks(ST):
    """Barrier lines along both sides of the stairs, where the ground beside one lies higher or lower than its steps."""
    import stairs; out = []
    for o in ST:
        for u in o["units"]:
            F = u["flights"]; s = np.arange(F[0]["s0"], F[-1]["s1"] + .01, .5); s = np.r_[s[:-1], F[-1]["s1"]] if len(s) > 2 else np.array([F[0]["s0"], F[-1]["s1"]]); q, d = stairs.along(o["axis"], s); n = np.c_[-d[:, 1], d[:, 0]]; z = stairs.ramp(o, s); u["wall"] = [None, None]
            if sum(f["n"] for f in F) <= 3: continue
            for e, g in enumerate((1, -1)):
                v = o["side"][e]; k = np.isfinite(v)
                if k.sum() < 2: continue
                h = ndi.gaussian_filter1d(np.interp(s, o["side_s"][k], v[k]), 1, mode="nearest"); D = h - z
                if np.abs(D).max() < .35: continue
                up = np.median(D) > 0; h = np.maximum(h, z + .02) if up else np.minimum(h, z - .02); xy = q + g * n * (o["w"] / 2 + stairs.CHEEK - .05); r = slice(None, None, 1 if up == (g == 1) else -1); u["wall"][e] = h; out.append(dict(xy=xy[r], top=np.maximum(h, z)[r], foot=np.minimum(h, z)[r], src="stair", what=str(o["way"])))
    return out


def sided(g, x, y, seg, sst, reach):
    """Points within reach of an outline and not behind a barrier: their numbers and distances (0 inside)."""
    b = shapely.bounds(g); k = np.flatnonzero((x > b[0] - reach) & (x < b[2] + reach) & (y > b[1] - reach) & (y < b[3] + reach)); P = shapely.points(x[k], y[k]); d = shapely.distance(P, g); q = d < reach; k, P, d = k[q], P[q], d[q]
    if not len(k): return k, d
    core = g.buffer(-.35); core = g if core.is_empty else core; n = shapely.get_coordinates(shapely.shortest_line(P, core)).reshape(-1, 2, 2)[:, 1]; q = ~cut._blocked(np.c_[x[k] - X0, y[k] - Y0], n - [X0, Y0], seg, sst); return k[q], d[q]


def beside(P, W, reach):
    """Which points lie next to a wall: index, +1 on its higher side or -1, distance, height of the ground above and below it there."""
    from scipy.spatial import cKDTree
    A = np.concatenate([w["xy"][:-1] for w in W]); B = np.concatenate([w["xy"][1:] for w in W]); top = np.concatenate([(w["top"][:-1] + w["top"][1:]) / 2 for w in W]); foot = np.concatenate([(w["foot"][:-1] + w["foot"][1:]) / 2 for w in W]); first = np.concatenate([np.arange(len(w["xy"]) - 1) == 0 for w in W]); last = np.concatenate([np.arange(len(w["xy"]) - 1) == len(w["xy"]) - 2 for w in W])
    d, j = cKDTree((A + B) / 2).query(P, k=6, distance_upper_bound=reach + 1.0); i = np.flatnonzero(np.isfinite(d[:, 0])); j = j[i]; ok = j < len(A); j = np.where(ok, j, 0); a, v = A[j], B[j] - A[j]; q = P[i][:, None] - a; l2 = np.maximum((v * v).sum(2), 1e-9); t = (q * v).sum(2) / l2; tc = np.clip(t, 0, 1); e = np.where(ok, np.hypot(*np.moveaxis(q - tc[..., None] * v, 2, 0)), 1e9); k = e.argmin(1); r = np.arange(len(i)); j, t, e = j[r, k], t[r, k], e[r, k]; l = np.sqrt(l2[r, k])
    open_end = (first[j] & (t * l < -.15)) | (last[j] & ((t - 1) * l > .15)); s = np.sign(v[r, k][:, 0] * q[r, k][:, 1] - v[r, k][:, 1] * q[r, k][:, 0]); g = (e < reach) & ~open_end & (s != 0); return i[g], s[g], e[g], top[j[g]], foot[j[g]]


def seams(x, y):
    """Narrow slits between two patches of data/geo/terrain_patches.json that belong to one surface: (which points lie in them, their heights)."""
    from scipy.interpolate import LinearNDInterpolator
    Q = [np.array(q["points"], float) for q in json.load(open(os.path.join(ROOT, "data", "geo", "terrain_patches.json"), encoding="utf8")).get("set", [])]; U = shapely.union_all([shapely.convex_hull(shapely.multipoints(q[:, :2])) for q in Q]); g = U.buffer(1.0, join_style="mitre").buffer(-1.0, join_style="mitre").difference(U); on = np.zeros(len(x), bool); z = np.zeros(len(x))
    for p in getattr(g, "geoms", [g]):
        if p.is_empty or p.area < .3: continue
        i = np.flatnonzero(shapely.contains_xy(p.buffer(.02), x, y)); near = np.concatenate([q for q in Q if shapely.convex_hull(shapely.multipoints(q[:, :2])).distance(p) < .3])
        if len(i) and len(near) > 3: v = LinearNDInterpolator(near[:, :2], near[:, 2])(x[i], y[i]); k = np.isfinite(v); on[i[k]] = True; z[i[k]] = v[k]
    return on, z


@njit(cache=True)
def _place(U, V, n, cell, first, tfirst, vu, vv, T, gid, I, W):
    """The three corners (numbers in one list of grid nodes and free corners) and their weights under every place."""
    for i in range(len(U)):
        u, v = min(max(U[i], 0.), n - 1.0001), min(max(V[i], 0.), n - 1.0001); c, r = int(u), int(v); fx, fy = u - c, v - r; k = cell[r * (n - 1) + c]; best = -1e9
        if k >= 0:
            for t in range(tfirst[k], tfirst[k + 1]):
                a, b, d = first[k] + T[t, 0], first[k] + T[t, 1], first[k] + T[t, 2]; D = (vu[b] - vu[a]) * (vv[d] - vv[a]) - (vu[d] - vu[a]) * (vv[b] - vv[a])
                if D == 0: continue
                q = ((fx - vu[a]) * (vv[d] - vv[a]) - (vu[d] - vu[a]) * (fy - vv[a])) / D; w = ((vu[b] - vu[a]) * (fy - vv[a]) - (fx - vu[a]) * (vv[b] - vv[a])) / D; m = min(q, w, 1 - q - w)
                if m > best: best = m; I[i, 0] = gid[a]; I[i, 1] = gid[b]; I[i, 2] = gid[d]; W[i, 0] = 1 - q - w; W[i, 1] = q; W[i, 2] = w
                if m >= 0: break
        if best < -1e8:
            a = r * n + c; I[i, 0] = a; I[i, 2] = a + n + 1
            if fx >= fy: I[i, 1] = a + 1; W[i, 0] = 1 - fx; W[i, 1] = fx - fy; W[i, 2] = fy
            else: I[i, 1] = a + n; W[i, 0] = 1 - fy; W[i, 1] = fy - fx; W[i, 2] = fx


@njit(cache=True)
def _press(z, I, W, lim, rounds):
    """Lowers the ground just as far as it takes to be below all given heights; returns the largest excess left."""
    worst = 0.
    for _ in range(rounds):
        worst = 0.
        for k in range(len(lim)):
            e = z[I[k, 0]] * W[k, 0] + z[I[k, 1]] * W[k, 1] + z[I[k, 2]] * W[k, 2] - lim[k]
            if e > 1e-3:
                worst = max(worst, e); q = e / (W[k, 0] ** 2 + W[k, 1] ** 2 + W[k, 2] ** 2)
                for j in range(3): z[I[k, j]] -= W[k, j] * q
        if worst < 2e-3: break
    return worst


@njit(cache=True)
def _tops(t, x0, y0, res, n, m):
    """Highest of the given upward faces over every cell of a raster, nan where there is none."""
    Z = np.full((m, n), np.nan)
    for i in range(len(t)):
        ax, ay, bx, by, cx, cy = (t[i, 0, 0] - x0) / res - .5, (t[i, 0, 1] - y0) / res - .5, (t[i, 1, 0] - x0) / res - .5, (t[i, 1, 1] - y0) / res - .5, (t[i, 2, 0] - x0) / res - .5, (t[i, 2, 1] - y0) / res - .5; D = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if D == 0: continue
        for r in range(max(int(np.ceil(min(ay, by, cy))), 0), min(int(np.floor(max(ay, by, cy))), m - 1) + 1):
            for c in range(max(int(np.ceil(min(ax, bx, cx))), 0), min(int(np.floor(max(ax, bx, cx))), n - 1) + 1):
                q = ((c - ax) * (cy - ay) - (cx - ax) * (r - ay)) / D; w = ((bx - ax) * (r - ay) - (c - ax) * (by - ay)) / D
                if q < -1e-6 or w < -1e-6 or q + w > 1.000001: continue
                h = t[i, 0, 2] + (t[i, 1, 2] - t[i, 0, 2]) * q + (t[i, 2, 2] - t[i, 0, 2]) * w
                if not Z[r, c] >= h: Z[r, c] = h
    return Z


@njit(cache=True)
def _pieces(Z, tol):
    """Neighbouring cells of almost the same height belong together."""
    m, n = Z.shape; L = np.full((m, n), -1, np.int64); k = 0; stack = np.empty((m * n, 2), np.int64)
    for r in range(m):
        for c in range(n):
            if L[r, c] >= 0 or np.isnan(Z[r, c]): continue
            top = 1; stack[0, 0] = r; stack[0, 1] = c; L[r, c] = k
            while top:
                top -= 1; a, b = stack[top, 0], stack[top, 1]
                for da, db in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                    p, q = a + da, b + db
                    if 0 <= p < m and 0 <= q < n and L[p, q] < 0 and abs(Z[p, q] - Z[a, b]) < tol: L[p, q] = k; stack[top, 0] = p; stack[top, 1] = q; top += 1
            k += 1
    return L, k


def below_floors(H, h, C, F, res=.1, gap=.03):
    """Steps, landings and slabs that a building model brings along lie on the ground, not in it: where the ground cuts through one, it goes down until it is `gap` below, and the ground around it follows.
    A floor that is hidden altogether is a footing and stays where it is."""
    import wishes
    G = cut.Ground(H=H, cuts=(C, h)); V = [q for _, _, v, _ in C.cells for q in v]; NN = H.size; gid = np.array([q[1] if q[0] == 0 else NN + q[1] for q in V], np.int64); z = np.r_[H.ravel(), h].astype(float); houses = F["buildings"].buffer(-.05); shapely.prepare(houses); P, L, deep, n0 = [], [], [], 0
    for s, f in wishes.files(False):
        d = np.load(f); p = d["pos0"].astype(float)
        if not len(p): continue
        t = np.stack([p[:, 0], -p[:, 2], p[:, 1]], -1)[d["idx0"].reshape(-1, 3)]; m = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(m, axis=1); c = t.mean(1); k = (m[:, 2] > .8 * a) & (a > 4e-4) & (t[..., 0].min(1) > X0 + 3) & (t[..., 0].max(1) < X1 - 3) & (t[..., 1].min(1) > Y0 + 3) & (t[..., 1].max(1) < Y1 - 3); t, c = t[k], c[k]
        if not len(t): continue
        g = G.height(c[:, 0], c[:, 1]); big = np.ptp(t[..., :2], axis=1).max(1) > 6; k = (np.abs(c[:, 2] - g) < 1.0) | big; t = t[k]
        if not len(t): continue
        x0, y0 = t[..., :2].reshape(-1, 2).min(0) - .2; x1, y1 = t[..., :2].reshape(-1, 2).max(0) + .2; Z = _tops(t, x0, y0, res, int((x1 - x0) / res) + 1, int((y1 - y0) / res) + 1); r, c = np.nonzero(~np.isnan(Z)); X, Y = x0 + (c + .5) * res, y0 + (r + .5) * res; v = Z[r, c]; over = G.height(X, Y) - v; k = np.abs(over) < 1.0; Z[r[~k], c[~k]] = np.nan; r, c, X, Y, v, over = (q[k] for q in (r, c, X, Y, v, over))
        if not len(r): continue
        out = ~shapely.contains_xy(houses, X, Y); Z[r[~out], c[~out]] = np.nan; r, c, X, Y, v, over = (q[out] for q in (r, c, X, Y, v, over)); J, n = _pieces(Z, .035); j = J[r, c]; A = np.bincount(j, minlength=n); B = np.bincount(j, over > -.01, minlength=n)
        if not n or not B.any(): continue
        mid = ndi.median(over, j, np.arange(n)); most = ndi.maximum(over, j, np.arange(n)); cutby = (B > 1) & (A > 6) & ((B < .97 * A) | (mid < .05)); hard = cutby & (most > .5) & (B > .3 * A)
        for q in np.flatnonzero(hard): i = j == q; deep.append((s, round(float(X[i].mean()), 1), round(float(Y[i].mean()), 1), round(float(v[i].mean()), 2), round(float(most[q]), 2), round(A[q] * res * res, 2)))
        k = (cutby & ~hard)[j]; n0 += int((over[k] > .004).sum()); P.append(np.c_[X[k], Y[k]]); L.append(v[k] - gap)
    P, L = np.concatenate(P), np.concatenate(L); I, W = np.zeros((len(P), 3), np.int64), np.zeros((len(P), 3)); _place(P[:, 0] - X0, Y1 - P[:, 1], H.shape[1], G.cell, G.first, G.tfirst, G.u, G.v, G.T, gid, I, W); old = z.copy(); left = _press(z, I, W, L, 400); e = old - z
    print("floors of the models:", round(n0 * res * res, 1), "m2 were cut by the ground;", int((e > .01).sum()), "points lowered, by up to", round(float(e.max()), 2), "median", round(float(np.median(e[e > .01])), 3), "; left", round(left, 3)); print("  too deep, left as they are:", *sorted(deep, key=lambda o: -o[5])[:24], sep="\n    ")
    return z[:NN].reshape(H.shape), z[NN:]


def held(H, C, h):
    """Corners of the grid whose heights stay as they were (held.json: x and y of the north-west corner of a box, then z from north to south).
    A model whose edges were cut to the ground as it lay already lowered would press it down again, further with every computation, until its own walls hang in the air."""
    for q in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "held.json"), encoding="utf8")):
        z = np.array(q["z"], float); r, c = int(Y1 - q["y"]), int(q["x"] - X0); old = H[r:r + z.shape[0], c:c + z.shape[1]]; n = int(((C.x > q["x"]) & (C.x < q["x"] + z.shape[1] - 1) & (C.y < q["y"]) & (C.y > q["y"] - z.shape[0] + 1)).sum())
        print(f"  held: {q['what'][:90]}: {int((np.abs(z - old) > .005).sum())} of {z.size} corners, by up to {np.abs(z - old).max():.2f} m" + (f"; {n} corners of walls in it are not held" if n else "")); H[r:r + z.shape[0], c:c + z.shape[1]] = z


def main():
    from scipy.interpolate import LinearNDInterpolator
    from scipy.spatial import cKDTree
    t0 = time.time(); F = pickle.load(open(os.path.join(WORK, "final.pkl"), "rb")); D = signed_distance(F["road"]); L = lidar(); X = np.r_[without_holes(L["xyz"][L["cls"] == 2].astype(np.float64) - (0, 0, BASE)), np.load(os.path.join(WORK, "flats.npz"))["xyz"]]; print("points", len(X), round(time.time() - t0, 1), "s")
    lines, R, T, M, low, ST = barriers(); i, side, d, top, foot = beside(X[:, :2], lines, 1.8); z = X[i, 2]; J = top - foot; bad = i[np.where(side < 0, z > foot + .6 * J, z < top - .6 * J) & (J > .5)]; X = np.delete(X, bad, 0); print("returns on the wrong side of a wall", len(bad))  # both are known to about half a metre, and walls that crossed a walk were moved beside it
    C = cut.topology([w["xy"] for w in lines], [g for g, *_ in R], [n.startswith("g-") for *_, n in R]); seg, sst = cut.buckets(C.seg); E, S_ = cut.links(C); B = np.load(os.path.join(WORK, "base.npz")); base = B["S"].astype(np.float64); Z = dem(); local = lambda x, y: np.c_[np.asarray(x) - X0, np.asarray(y) - Y0]; NN = 1441 ** 2
    c, r = np.meshgrid(np.arange(1441), np.arange(1441)); x, y = np.r_[X0 + c.ravel(), C.x], np.r_[Y1 - r.ravel() * 1.0, C.y]; at = lambda a, n=2: a[np.clip(((Y1 - y) * n).astype(int), 0, a.shape[0] - 1), np.clip(((x - X0) * n).astype(int), 0, a.shape[1] - 1)]; S1 = bilinear(base, x, y, .5); S0 = bilinear(Z, x, y, .5); i, side, d, top, foot = beside(np.c_[x, y], lines, 1.9); S1[i] = np.where(side < 0, np.minimum(S1[i], foot + .2), np.maximum(S1[i], top - .2)); slit, zs = seams(x, y); S1[slit] = zs[slit]; print("slits between patches", int(slit.sum()), "nodes")
    dp = bilinear(D, X[:, 0], X[:, 1], .25, corner=False); PR, sR = bins(np.c_[local(X[:, 0], X[:, 1]), X[:, 2]][dp < -.25]); PO, sO = bins(np.c_[local(X[:, 0], X[:, 1]), X[:, 2]][dp > .2]); dn = bilinear(D, x, y, .25, corner=False); pv = at(ndi.uniform_filter((fill_poly([F["patch"][m] for m in ("concrete", "brick", "track", "court")], .5) > 0).astype(np.float32), 3))
    import osm, surface; wd = at(surface.woodland(osm.load()))
    zR = np.full(len(x), np.nan); i = dn < 1.6; zR[i], _ = fit(local(x[i], y[i]), S1[i], PR, sR, 1440, np.full(i.sum(), 2.5), .30, 11.0, 6, seg, sst)
    zO = np.full(len(x), np.nan); i = dn > -1.2; zO[i], _ = fit(local(x[i], y[i]), S1[i], PO, sO, 1440, np.where(pv[i] > .3, 1.75, np.where(wd[i], 2.3, 1.6)), .22, 11.0, 6, seg, sst); print("fitted", round(time.time() - t0, 1), "s; streets without points", round(float(np.isnan(zR[dn < 0]).mean()), 3), "other", round(float(np.isnan(zO[dn > 0]).mean()), 3))
    # ---- everything beside the streets
    b = np.where(dn < -.5, zR, zO); G = lambda v: v[:NN].reshape(1441, 1441); seen = cKDTree(X[:, :2]).query(np.c_[x[:NN], y[:NN]], distance_upper_bound=2.0)[0].reshape(1441, 1441); blind = seen > 2; inside = G(at(fill_poly([F["buildings"].buffer(-.15)], .5) > 0)) & (seen > 1.2)
    # the survey invents slopes under houses: beside their walls the ground runs on as it lies before them
    foot = (inside & (ndi.distance_transform_edt(inside) < 2.1)) | (~inside & (seen > 1) & (ndi.distance_transform_edt(~inside) < 2.1)); b[:NN][inside.ravel()] = np.nan; zR[:NN][inside.ravel()] = np.nan; under = np.r_[(foot | inside).ravel(), np.zeros(len(x) - NN, bool)]; full = fill(G(b), G(S1), E, S_, blind, foot).ravel(); face = corners(C); h = b[NN:].copy(); lost = np.isnan(h); h[lost] = near_side(C, face, full, h)[lost]; b = np.r_[full, h]; pw = signed_distance(shapely.union_all([F["patch"][m] for m in ("concrete", "brick", "asphalt", "stone", "track", "court")]).buffer(-1.7).buffer(1.7)); xw = bilinear(pw, X[:, 0], X[:, 1], .25, corner=False); b, by = grade(b, np.c_[x, y], X[dp > .2], F, C, seg, sst, base, S1, [(pw, bins(np.c_[local(X[:, 0], X[:, 1]), X[:, 2]][xw < -.1]), 1.75, False), (D, (PR, sR), 2.5, True)])
    # ---- no further from the survey than 0.3 m, except beside walls, along the paving that is graded, and round surfaces that the survey does not know
    edge = ndi.distance_transform_edt(~(ndi.binary_dilation(B["on"]) & ~ndi.binary_erosion(B["on"]))) * .5; wall = cKDTree((C.seg[:, :2] + C.seg[:, 2:]) / 2).query(np.c_[x, y], distance_upper_bound=3)[0]; pave = ndi.distance_transform_edt(~((fill_poly([F["patch"][m] for m in ("concrete", "brick")] + [F["road"]], .5) > 0))) * .5
    lim = np.where((wall < 2.5) | (at(edge) < 2.5) | by | under, 9., np.where(at(pave) < 2, .6, .3)); q = np.clip(b, S1 - lim, S1 + lim); print("held to the survey:", int((np.abs(q - b)[:NN] > .01).sum()), "nodes, by up to", round(float(np.abs(q - b).max()), 2)); b = q
    a = np.where(np.isnan(zR), b, zR); lim = np.where((wall < 2.5) | (at(edge) < 2.5) | under, 9., .35); a = np.clip(a, S1 - lim, S1 + lim); t = np.clip(dn, 0, 1); H = np.where(dn <= 0, a, np.where((dn < 1) & ~np.isnan(zR), a * (1 - t) + b * t, b))
    H[slit] = zs[slit]
    # ---- levels given by hand and by the models
    old = H.copy(); say = lambda what, i: (lambda i: print(f"  {what[:70]:70s} {len(i):5d} points  {np.median(old[i]):7.2f} -> {np.median(H[i]):7.2f}") if len(i) else print(f"  {what[:70]:70s} no point"))(np.flatnonzero(i) if i.dtype == bool else i)
    for g, z in edits.LEVELS: i = sided(g, x, y, seg, sst, .3)[0]; H[i] = z(x[i], y[i]) if callable(z) else z; say("level by hand", i)
    for q in edits.SET + T["set"]:
        p = np.array(q["points"], float); d = p[:, :2] - p[0, :2]; far = d[np.argmax((d ** 2).sum(1))]; l = np.hypot(*far) + 1e-9
        if np.abs(d[:, 0] * far[1] - d[:, 1] * far[0]).max() / l < .05:  # all on one line: the ground within .4 m of it
            o = np.argsort(d @ far); t, off = ((x - p[0, 0]) * far[0] + (y - p[0, 1]) * far[1]) / l, np.abs((x - p[0, 0]) * far[1] - (y - p[0, 1]) * far[0]) / l; s0 = d @ far / l; i = np.flatnonzero((off < .4) & (t > s0.min() - .2) & (t < s0.max() + .2)); H[i] = np.interp(t[i], s0[o], p[o, 2]); say(q["what"] + " (a line)", i); continue
        i = np.flatnonzero((x > p[:, 0].min()) & (x < p[:, 0].max()) & (y > p[:, 1].min()) & (y < p[:, 1].max())); v = LinearNDInterpolator(p[:, :2], p[:, 2])(x[i], y[i]); k = np.isfinite(v); H[i[k]] = v[k]; say(q["what"], i[k])
    for q in T["level"]:
        if "poly" in q: i, d = sided(shapely.Polygon(q["poly"]).buffer(0), x, y, seg, sst, 1.5); H[i] = np.where(d < .05, q["h"], H[i] + (q["h"] - H[i]) * np.clip(1 - d / 1.5, 0, 1)); say(q["what"], i[d < .05])
        else: p = np.array(q["point"]); d = np.hypot(x - p[0], y - p[1]); k = np.flatnonzero(d < 4.5); k = k[~cut._blocked(np.c_[x[k], y[k]] - [X0, Y0], np.repeat(p[None] - [X0, Y0], len(k), 0), seg, sst)]; j = k[d[k].argmin()]; H[k] += (q["h"] - H[j]) * np.clip((4.5 - d[k]) / 3, 0, 1); i = np.zeros(len(x), bool); i[k] = d[k] < 1.5; say(q["what"], i)
    i, side, d, top, foot = beside(np.c_[x, y], [w for w in lines if w.get("file")], 1.9); far = .6 * np.maximum(d - .35, 0); v = H[i]; t = np.where(side < 0, np.clip(v, foot - .1 - far, foot + .1 + far), np.minimum(v, top + .03 + far)); k = np.abs(t - v) < 1.5; H[i] = np.where(k, t, v); print("beside walls of the models:", int((np.abs(H[i] - v) > .03).sum()), "points moved, by up to", round(float(np.abs(H[i] - v).max()), 2), "; left alone because it would be more than 1.5 m:", int((~k).sum()))
    for (g, z, how, name), ring in zip(R, C.rings):
        i = shapely.contains_xy(ring, x, y); z = float(np.median(H[i])) - 2 if z is None and i.any() else z; H[i] = np.minimum(H[i], z) if how == "max" else z(x[i], y[i]) if callable(z) else z; say(name + (" (rim)" if how == "is" else " (pit)"), i)
    firm = at((fill_poly([F["patch"][m] for m in ("concrete", "brick", "asphalt", "stone")] + [F["road"]], .5) > 0)) > 0
    hold, pin = heads(T, H, x, y, dn, low, seg, sst)
    for g, z in low: i, d = sided(g, x, y, seg, sst, 5.0); k = (d < .05) | ~firm[i]; i, d = i[k], d[k]; H[i] = np.where(d < .05, np.minimum(H[i], z), np.maximum(np.minimum(H[i], z + .05 + .5 * d), np.minimum(H[i], hold[i])))
    import stairs
    for o in ST:  # the ground under a stair is the slope through its nosings, and it runs out within a metre beside steps without walls and before their ends
        for u in o["units"]: i, d = sided(u["poly"], x, y, seg, sst, 1.2); t, _ = stairs.frame(o["axis"], np.c_[x[i], y[i]]); up = stairs.ramp(o, t); foot = firm[i] & (d > .1) & (up > H[i]) & np.any([np.hypot(x[i] - fx, y[i] - fy) < r for fx, fy, r in edits.FEET], 0); H[i] += np.where(foot, 0, (up - H[i]) * np.clip(1 - np.maximum(d - .2, 0), 0, 1))
    raw, h = G(H).copy(), H[NN:].copy(); own = fill_poly([F["buildings"].buffer(-1.0)], .5) > 0; hold = np.ones((1441, 1441)); hold[G(np.r_[at(own)]) | G(pin)] = 0; print("steepest bank left", round(float(ease(raw, E, S_, hold, .97, 600)), 2)); h = steady(C, face, raw, h); H, h = carve(raw, h, C, seg, sst); H, h = below_floors(H, h, C, F); held(H, C, h); h = strips.settle(C, H, cut.tie(C, H, h))
    np.savez(os.path.join(WORK, "heights.npz"), z=H.astype(np.float32), raw=raw.astype(np.float32), zR=G(a).astype(np.float32), zO=G(b).astype(np.float32), d=G(dn).astype(np.float32)); pickle.dump((C, h), open(os.path.join(WORK, "cuts.pkl"), "wb"))
    e = np.abs(H - Z[::2, ::2]); print("change against the survey: p50 p90 p99 m", np.percentile(e, [50, 90, 99]).round(3)); s = lambda A, m: np.abs(A[1:-1, 2:] + A[1:-1, :-2] - 2 * A[1:-1, 1:-1])[m[1:-1, 1:-1]].mean(); st = G(dn) < -2; pvm = G(pv > .8); print("roughness (mean |2nd difference|, mm) streets", round(1e3 * s(Z[::2, ::2], st), 1), "->", round(1e3 * s(H, st), 1), " walks", round(1e3 * s(Z[::2, ::2], pvm), 1), "->", round(1e3 * s(H, pvm), 1)); write(H, C, h); print(round(time.time() - t0, 1), "s")


def corners(C):
    """For every free corner of the cut cells: the grid nodes and the other free corners of the faces that it belongs to."""
    out = [[set(), set()] for _ in range(len(C.x))]
    for _, _, V, T in C.cells:
        F = {}
        for a, b, c, f in T: F.setdefault(f, set()).update((a, b, c))
        for v in F.values():
            n = [V[i][1] for i in v if V[i][0] == 0]; e = [V[i][1] for i in v if V[i][0] == 1]
            for i in e: out[i][0].update(n); out[i][1].update(e)
    return out


def near_side(C, face, H, h):
    """Free corners without returns take the height of the ground on their own side.  Those of narrow strips between two walls find none and are left at 0: strips.py joins them to the ground beside them at the end."""
    o = h.copy(); px = lambda k: np.c_[X0 + np.asarray(k) % 1441, Y1 - np.asarray(k) // 1441]
    for _ in range(4):
        for i in np.flatnonzero(np.isnan(o)):
            n, e = list(face[i][0]), [j for j in face[i][1] if not np.isnan(o[j])]
            if n: w = 1 / (np.hypot(*(px(n) - [C.x[i], C.y[i]]).T) + .2); o[i] = (w * H[n]).sum() / w.sum()
            elif e: o[i] = np.mean([o[j] for j in e])
    o[np.isnan(o)] = 0; return o


def steady(C, face, H, h, most=.8):
    """A free corner never lies further from the ground of its own side than a steep bank could reach."""
    H = H.ravel(); o = h.copy()
    for i in range(len(h)):
        n = np.array(list(face[i][0]), int)
        if len(n): d = np.hypot(X0 + n % 1441 - C.x[i], Y1 - n // 1441 - C.y[i]); lo, hi = (H[n] - .1 - most * d).max(), (H[n] + .1 + most * d).min(); o[i] = np.clip(h[i], lo, hi) if lo < hi else H[n[d.argmin()]]
    return o


def write(H, C=None, h=None):
    """The grid, the cut cells, and the record of both for world.json."""
    from build_terrain import pack
    off = float(np.floor(min(H.min(), h.min() if h is not None and len(h) else 1e9))); v = np.rint((H - off) / .0025).astype(np.uint16); b = gzip.compress(pack(v), 9, mtime=0); open(os.path.join(OUT, "height_core.bin.gz"), "wb").write(b)
    rec = dict(file="ground/height_core.bin.gz", cols=1441, rows=1441, x0=X0, y1=Y1, res=1.0, offset=off, scale=.0025, enc="delta2")
    if C is not None: rec["cut"] = C.write(H, h, off, .0025)
    json.dump(rec, open(os.path.join(WORK, "height_core.json"), "w")); record("terrain.core", rec); print("height_core.bin.gz", len(b) // 1000, "kB", rec)


if __name__ == "__main__": main()
