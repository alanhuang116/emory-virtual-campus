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
import cut, edits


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


def grade(b, P, X, F, C, seg, sst):
    """Walks keep their own even surface: fitted along their centre line from the returns between their edges, so that a bank or a wall beside a walk does not wave into it.  Every grid cell that the walk touches
    lies in its plane: banks begin about a metre away.  b: heights of the points P [k,2] (grid nodes, then the free corners of C)."""
    from scipy.spatial import cKDTree
    num, den = np.zeros(len(b)), np.zeros(len(b)); t, T = cKDTree(X[:, :2]), cKDTree(P); n = 0; g = cut.Ground(b[:1441 ** 2].reshape(1441, 1441), (C, b[1441 ** 2:])).height(X[:, 0], X[:, 1]); near = np.abs(X[:, 2] - g) < .6; loc = np.array([X0, Y0]); take = lambda q: np.unique(np.concatenate([np.asarray(k, int) for k in q])) if len(q) else np.zeros(0, int)
    for l, w, _ in F["chains"]:
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))]
        if L[-1] < 5 or np.median(w) > 7: continue
        S = np.linspace(0, L[-1], int(L[-1] / .5) + 1); m = np.c_[np.interp(S, L, l[:, 0]), np.interp(S, L, l[:, 1])]; W = np.interp(S, L, w); r = float(W.max()) / 2; foot = lambda u: np.c_[np.interp(u, S, m[:, 0]), np.interp(u, S, m[:, 1])]; hit = take(t.query_ball_point(m[::2], r + .6)); hit = hit[near[hit]] if len(hit) else hit
        if len(hit) < 20: continue
        u, v, _ = frame(m, X[hit, :2]); k = np.abs(v) < np.interp(u, S, W) / 2 - .12; k[k] &= ~cut._blocked(X[hit[k], :2] - loc, foot(u[k]) - loc, seg, sst); o = np.argsort(u[k]); u, v, z = u[k][o], v[k][o], X[hit, 2][k][o]
        if len(u) < 20: continue
        h, c = profile(S, u, v, z, 1.5, .05); ok = np.isfinite(h)
        if ok.sum() < 4: continue
        i = take(T.query_ball_point(m[::2], r + 2.1)); u, v, _ = frame(m, P[i]); hw = np.interp(u, S, W) / 2; k = (np.abs(v) < hw + 1.6) & ~cut._blocked(P[i] - loc, foot(u) - loc, seg, sst); i, u, v, hw = i[k], u[k], v[k], hw[k]
        if not len(i): continue
        e = np.clip((hw + 1.6 - np.abs(v)) / .55, 0, 1); e = e * e * (3 - 2 * e) * np.interp(u, S, ok.astype(float)); f = lambda q: np.interp(u, S[ok], q[ok]); y = f(h) + f(c) * np.clip(v, -hw - .4, hw + .4); most = np.where(np.abs(v) < hw, .35, .6); y = b[i] + np.clip(y - b[i], -most, most); q = e ** 2 + 1e-9; num[i] += q * y; den[i] += q; n += 1
    a = np.sqrt(np.clip(den, 0, 1)); out = np.where(den > 1e-6, b * (1 - a) + num / np.maximum(den, 1e-9) * a, b); d = np.abs(out - b)[a > .5]; print("walks graded", n, "points", int((a > .5).sum()), "change p50 p90 p99 m", np.percentile(d, [50, 90, 99]).round(3)); return out


def fill(h, S, E, D, blind):
    """Heights where nothing was measured (under buildings, in gaps): they run on from the known ground around them with the slopes of the survey S, but not with steps that the survey invents where no return
    fell (blind).  E, D: grid edges (to the east, to the south) that a barrier cuts."""
    from scipy.sparse import coo_matrix, diags
    from scipy.sparse.linalg import cg
    H = h.copy(); un = np.isnan(H); idx = np.full(H.shape, -1); idx[un] = np.arange(un.sum()); m = int(un.sum()); I, J, V, rhs, dia = [], [], [], np.zeros(m), np.full(m, 1e-4)
    for ax, C in ((1, E), (0, D)):
        a = (slice(None), slice(0, -1)) if ax else (slice(0, -1), slice(None)); b = (slice(None), slice(1, None)) if ax else (slice(1, None), slice(None)); k = ~C[a] & (un[a] | un[b]); ia, ib = idx[a][k], idx[b][k]; d = np.clip(S[a][k] - S[b][k], -.7, .7); d = np.where((blind[a][k] | blind[b][k]) & (np.abs(d) > .2), 0, d); ha, hb = H[a][k], H[b][k]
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


def carve(H, h, C):
    """The ground passes under the floors that finished buildings bring along (loggias, landings, steps): 1.5 cm at their edge, 10 cm further in."""
    from scipy.spatial import cKDTree
    f = os.path.join(WORK, "footprints.pkl"); M = pickle.load(open(f, "rb")) if os.path.exists(f) else {}; H, h = H.copy(), h.copy(); own = np.zeros((1441, 1441), bool); own[[r for r, *_ in C.cells], [c for _, c, *_ in C.cells]] = True; T = cKDTree(np.c_[C.x, C.y]) if len(C.x) else None
    for n, q in M.items():
        if not len(q["at"]) or not q["floors"]: continue
        P = np.asarray(q["at"], float); U = shapely.union_all(q["floors"]); d = shapely.distance(shapely.points(P[:, 0], P[:, 1]), shapely.boundary(U)); d = np.where(shapely.contains_xy(U, P[:, 0], P[:, 1]), d, 0); t = P[:, 2] - .015 - .085 * np.clip((d - .45) / .6, 0, 1); x, y = P[:, 0] - X0, Y1 - P[:, 1]; k = (x > 1) & (x < 1439) & (y > 1) & (y < 1439); x, y, t = x[k], y[k], t[k]
        if T is not None:  # corners on a barrier below a floor
            dd, j = cKDTree(np.c_[X0 + x, Y1 - y]).query(np.c_[C.x, C.y], distance_upper_bound=.3); i = np.flatnonzero(np.isfinite(dd)); h[i] = np.minimum(h[i], t[j[i]])
        k = ~own[y.astype(int), x.astype(int)]; x, y, t = x[k], y[k], t[k]; e = bilinear(H, X0 + x, Y1 - y, 1.0) - t; k = e < 1.3; w = lower(H, x[k], y[k], t[k], 400); print("  under", n, "samples", len(x), "to lower", int((e > 0).sum()), "deepest", round(float(e.max(initial=0)), 2), "left", round(w, 3), "too deep", int((~k).sum()))
    return H, h


def signed_distance(poly, res=.25):
    """Metres to the polygon edge, positive outside, on a raster of the core (pixel centres)."""
    m = fill_poly([poly], res) > 0; return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)).astype(np.float32) * res - np.where(m, -.5, .5).astype(np.float32) * res


def barriers(log=print):
    """Lines along which the ground steps: walls of walls.py, except where a building says itself how the ground lies; and rings [(polygon, height inside, how, name)], how: "max" = not above, "is" = exactly."""
    import walls, wishes
    M = wishes.models(); T = wishes.terrain(); R = [(g, z, "max", n) for n, g, z, _ in wishes.pits(M)] + [(shapely.Polygon(q["poly"]).buffer(0), q["max"], "max", q["what"]) for q in T["lower"]] + [(g, z, "is", n) for n, g, z in edits.SOIL]; R = [r for r in R if r[0].within(shapely.box(X0 + 3, Y0 + 3, X1 - 3, Y1 - 3))]
    W = [w["xy"] for w in pickle.load(open(os.path.join(WORK, "walls.pkl"), "rb"))]; near = shapely.union_all([g.boundary.buffer(1.0).union(g) for g, *_ in R] + [shapely.convex_hull(shapely.multipoints(np.array(q["points"])[:, :2])) for q in T["set"]]) if R else shapely.Polygon(); out = []; shapely.prepare(near)
    for p in W:
        k = ~shapely.contains_xy(near, p[:, 0], p[:, 1]); lab, n = ndi.label(k); out += [p[lab == i] for i in range(1, n + 1) if (lab == i).sum() > 2]
    log("barriers:", len(out), "walls,", len(R), "rings"); return out, R, T, M


def main():
    from scipy.interpolate import LinearNDInterpolator
    from scipy.spatial import cKDTree
    t0 = time.time(); F = pickle.load(open(os.path.join(WORK, "final.pkl"), "rb")); D = signed_distance(F["road"]); L = lidar(); X = np.r_[without_holes(L["xyz"][L["cls"] == 2].astype(np.float64) - (0, 0, BASE)), np.load(os.path.join(WORK, "flats.npz"))["xyz"]]; print("points", len(X), round(time.time() - t0, 1), "s")
    lines, R, T, M = barriers(); C = cut.topology(lines, [g for g, *_ in R]); seg, sst = cut.buckets(C.seg); E, S_ = cut.links(C); B = np.load(os.path.join(WORK, "base.npz")); base = B["S"].astype(np.float64); Z = dem(); local = lambda x, y: np.c_[np.asarray(x) - X0, np.asarray(y) - Y0]; NN = 1441 ** 2
    c, r = np.meshgrid(np.arange(1441), np.arange(1441)); x, y = np.r_[X0 + c.ravel(), C.x], np.r_[Y1 - r.ravel() * 1.0, C.y]; at = lambda a, n=2: a[np.clip(((Y1 - y) * n).astype(int), 0, a.shape[0] - 1), np.clip(((x - X0) * n).astype(int), 0, a.shape[1] - 1)]; S1 = bilinear(base, x, y, .5); S0 = bilinear(Z, x, y, .5)
    dp = bilinear(D, X[:, 0], X[:, 1], .25, corner=False); PR, sR = bins(np.c_[local(X[:, 0], X[:, 1]), X[:, 2]][dp < -.25]); PO, sO = bins(np.c_[local(X[:, 0], X[:, 1]), X[:, 2]][dp > .2]); dn = bilinear(D, x, y, .25, corner=False); pv = at(ndi.uniform_filter((fill_poly([F["patch"][m] for m in ("concrete", "brick", "track", "court")], .5) > 0).astype(np.float32), 3))
    import osm, surface; wd = at(surface.woodland(osm.load()))
    zR = np.full(len(x), np.nan); i = dn < 1.6; zR[i], _ = fit(local(x[i], y[i]), S1[i], PR, sR, 1440, np.full(i.sum(), 2.5), .30, 11.0, 6, seg, sst)
    zO = np.full(len(x), np.nan); i = dn > -1.2; zO[i], _ = fit(local(x[i], y[i]), S1[i], PO, sO, 1440, np.where(pv[i] > .3, 1.75, np.where(wd[i], 2.3, 1.6)), .22, 11.0, 6, seg, sst); print("fitted", round(time.time() - t0, 1), "s; streets without points", round(float(np.isnan(zR[dn < 0]).mean()), 3), "other", round(float(np.isnan(zO[dn > 0]).mean()), 3))
    # ---- everything beside the streets
    b = np.where(dn < -.5, zR, zO); G = lambda v: v[:NN].reshape(1441, 1441); blind = cKDTree(X[:, :2]).query(np.c_[x[:NN], y[:NN]], distance_upper_bound=2.0)[0].reshape(1441, 1441) > 2; full = fill(G(b), G(S1), E, S_, blind).ravel(); face = corners(C); h = b[NN:].copy(); lost = np.isnan(h); h[lost] = near_side(C, face, full, h)[lost]; b = np.r_[full, h]; b = grade(b, np.c_[x, y], X[dp > .2], F, C, seg, sst)
    # ---- no further from the survey than 0.3 m, except beside walls, along the paving that is graded, and round surfaces that the survey does not know
    edge = ndi.distance_transform_edt(~(ndi.binary_dilation(B["on"]) & ~ndi.binary_erosion(B["on"]))) * .5; wall = cKDTree((C.seg[:, :2] + C.seg[:, 2:]) / 2).query(np.c_[x, y], distance_upper_bound=3)[0]; pave = ndi.distance_transform_edt(~((fill_poly([F["patch"][m] for m in ("concrete", "brick")] + [F["road"]], .5) > 0))) * .5
    lim = np.where((wall < 2.5) | (at(edge) < 2.5), 9., np.where(at(pave) < 2, .6, .3)); q = np.clip(b, S1 - lim, S1 + lim); print("held to the survey:", int((np.abs(q - b)[:NN] > .01).sum()), "nodes, by up to", round(float(np.abs(q - b).max()), 2)); b = q
    a = np.where(np.isnan(zR), b, zR); lim = np.where((wall < 2.5) | (at(edge) < 2.5), 9., .35); a = np.clip(a, S1 - lim, S1 + lim); t = np.clip(dn, 0, 1); H = np.where(dn <= 0, a, np.where((dn < 1) & ~np.isnan(zR), a * (1 - t) + b * t, b))
    # ---- levels given by hand and by the models
    old = H.copy(); say = lambda what, i: print(f"  {what[:70]:70s} {i.sum():5d} points  {np.median(old[i]):7.2f} -> {np.median(H[i]):7.2f}") if i.any() else print(f"  {what[:70]:70s} no point")
    for g, z in edits.LEVELS: i = shapely.contains_xy(g.buffer(.3), x, y); H[i] = z(x[i], y[i]) if callable(z) else z; say("level by hand", i)
    for q in edits.SET + T["set"]:
        v = LinearNDInterpolator(np.array(q["points"], float)[:, :2], np.array(q["points"], float)[:, 2])(x, y); i = np.isfinite(v); H[i] = v[i]; say(q["what"], i)
    for q in T["level"]:
        if "poly" in q: g = shapely.Polygon(q["poly"]); d = shapely.distance(shapely.points(x, y), g); i = d < 1.5; H[i] = np.where(d[i] < .05, q["h"], H[i] + (q["h"] - H[i]) * np.clip(1 - d[i] / 1.5, 0, 1)); say(q["what"], d < .05)
        else: p = np.array(q["point"]); d = np.hypot(x - p[0], y - p[1]); k = np.flatnonzero(d < 4.5); k = k[~cut._blocked(np.c_[x[k], y[k]] - [X0, Y0], np.repeat(p[None] - [X0, Y0], len(k), 0), seg, sst)]; j = k[d[k].argmin()]; H[k] += (q["h"] - H[j]) * np.clip((4.5 - d[k]) / 3, 0, 1); i = np.zeros(len(x), bool); i[k] = d[k] < 1.5; say(q["what"], i)
    for (g, z, how, name), ring in zip(R, C.rings):
        i = shapely.contains_xy(ring, x, y); z = float(np.median(H[i])) - 2 if z is None and i.any() else z; H[i] = z if how == "is" else np.minimum(H[i], z); say(name + (" (rim)" if how == "is" else " (pit)"), i)
    raw, h = G(H).copy(), H[NN:].copy(); own = fill_poly([F["buildings"].buffer(-1.0)], .5) > 0; hold = np.ones((1441, 1441)); hold[G(np.r_[at(own)])] = 0; print("steepest bank left", round(float(ease(raw, E, S_, hold, .97, 600)), 2)); h = steady(C, face, raw, h); H, h = carve(raw, h, C); h = cut.tie(C, H, h)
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
    """Free corners without returns take the height of the ground on their own side."""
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
