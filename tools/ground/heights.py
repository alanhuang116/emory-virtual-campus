"""Clean ground heights from the lidar ground returns and the finished layout.

Streets and everything else are fitted separately (local planes, robust weights), so kerbs do not smear into the pavement and lidar noise
(2-3 cm) does not make walks bumpy.  Outside a street edge the 1 m grid runs from street level at the edge to the true level 1 m behind it;
the ground mesh adds the kerb upstand h * (1 - d) back on, see kerbs.py.

Output .cache/ground/heights.npz: z (1441 x 1441 corner samples, world Y), raw (the same before it was lowered under the floors of finished buildings), zR street surface, zO other ground; and
public/assets/ground/height_core.bin.gz in the format of world/terrain_core.bin.gz (record in .cache/ground/height_core.json).
"""
import gzip, json, os, pickle, time
import numpy as np, shapely
from numba import njit, prange
from scipy import ndimage as ndi
from gcommon import *
import edits


@njit(parallel=True, cache=True, fastmath={'contract', 'arcp', 'nsz', 'reassoc'})
def fit(Q, z0, P, start, n, sig, sr, rmax, need):
    """Local plane at every query point Q[m,2] from points P[k,3] binned in 1 m cells (start[n*n+1], sorted by cell)."""
    out = np.full(len(Q), np.nan); cnt = np.zeros(len(Q), np.int32)
    for i in prange(len(Q)):
        qx, qy = Q[i]; ref = z0[i]; s = sig[i]
        for attempt in range(3):
            r = min(rmax, 2.6 * s); cx, cy = int(np.floor(qx)), int(np.floor(qy)); k = int(np.ceil(r)); best = 0.; ok = False; zc = ref; off = 9.
            for it in range(3):
                A00 = A01 = A02 = A11 = A12 = A22 = b0 = b1 = b2 = 0.; m = 0
                for gy in range(max(cy - k, 0), min(cy + k + 1, n)):
                    for gx in range(max(cx - k, 0), min(cx + k + 1, n)):
                        for j in range(start[gy * n + gx], start[gy * n + gx + 1]):
                            dx = P[j, 0] - qx; dy = P[j, 1] - qy; d2 = dx * dx + dy * dy
                            if d2 > r * r: continue
                            e = (P[j, 2] - zc) / (sr if it == 0 else sr * .6); lim = 1. + .12 * np.sqrt(d2) / sr; w = np.exp(-d2 / (2 * s * s) - .5 * (e / lim) ** 2); m += 1; h = P[j, 2] - ref
                            A00 += w; A01 += w * dx; A02 += w * dy; A11 += w * dx * dx; A12 += w * dx * dy; A22 += w * dy * dy; b0 += w * h; b1 += w * dx * h; b2 += w * dy * h
                if m < need or A00 < 1.5: break
                rd = .04 * s * s * A00; A11 += rd; A22 += rd; d = A00 * (A11 * A22 - A12 * A12) - A01 * (A01 * A22 - A12 * A02) + A02 * (A01 * A12 - A11 * A02)
                if abs(d) < 1e-9: break
                off = np.sqrt(A01 * A01 + A02 * A02) / A00; best = ref + (b0 * (A11 * A22 - A12 * A12) - A01 * (b1 * A22 - A12 * b2) + A02 * (b1 * A12 - A11 * b2)) / d; zc = best; ok = True
            if ok and off < .75 * s + .15: out[i] = best; cnt[i] = m; break  # not when it would extrapolate, for example under a building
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


def grade(b, X, F):
    """Walks keep their own even surface: fitted along their centre line from the returns between their edges, so that a bank or a wall beside a walk does not wave into it.  Every grid cell that the walk touches lies in its plane: banks begin about a metre away."""
    from scipy.spatial import cKDTree
    G = b.reshape(1441, 1441); num, den = np.zeros_like(G), np.zeros_like(G); t = cKDTree(X[:, :2]); n = 0
    for l, w, _ in F["chains"]:
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))]
        if L[-1] < 5 or np.median(w) > 7: continue
        S = np.linspace(0, L[-1], int(L[-1] / .5) + 1); m = np.c_[np.interp(S, L, l[:, 0]), np.interp(S, L, l[:, 1])]; W = np.interp(S, L, w); r = float(W.max()) / 2; hit = t.query_ball_point(m[::2], r + .6); hit = np.unique(np.concatenate([np.asarray(q, int) for q in hit])) if len(hit) else []
        if len(hit) < 20: continue
        u, v, _ = frame(m, X[hit, :2]); k = np.abs(v) < np.interp(u, S, W) / 2 - .12; k &= np.abs(X[hit, 2] - bilinear(G, X[hit, 0], X[hit, 1], 1.0)) < .6; o = np.argsort(u[k]); u, v, z = u[k][o], v[k][o], X[hit, 2][k][o]
        if len(u) < 20: continue
        h, c = profile(S, u, v, z, 1.5, .05); ok = np.isfinite(h)
        if ok.sum() < 4: continue
        x0, x1 = int(np.floor(m[:, 0].min() - X0 - r - 2)), int(np.ceil(m[:, 0].max() - X0 + r + 2)); y0, y1 = int(np.floor(Y1 - m[:, 1].max() - r - 2)), int(np.ceil(Y1 - m[:, 1].min() + r + 2)); x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, 1440), min(y1, 1440)
        if x1 <= x0 or y1 <= y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); gx, gy = gx.ravel(), gy.ravel(); near = cKDTree(m).query(np.c_[X0 + gx, Y1 - gy], distance_upper_bound=r + 2.0)[0] < 1e9; gx, gy = gx[near], gy[near]
        if not len(gx): continue
        u, v, _ = frame(m, np.c_[X0 + gx, Y1 - gy].astype(float)); hw = np.interp(u, S, W) / 2; e = np.clip((hw + 1.6 - np.abs(v)) / .55, 0, 1); e = e * e * (3 - 2 * e) * np.interp(u, S, ok.astype(float)); f = lambda q: np.interp(u, S[ok], q[ok]); y = f(h) + f(c) * np.clip(v, -hw - .4, hw + .4); e *= np.abs(y - G[gy, gx]) < 5; q = e ** 2 + 1e-9; num[gy, gx] += q * y; den[gy, gx] += q; n += 1
    a = np.clip(den, 0, 1); a = np.sqrt(a); out = np.where(den > 1e-6, G * (1 - a) + num / np.maximum(den, 1e-9) * a, G); d = np.abs(out - G)[a > .5]; print("walks graded", n, "grid points", int((a > .5).sum()), "change p50 p90 p99 m", np.percentile(d, [50, 90, 99]).round(3)); return out.ravel()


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


def carve(H):
    """The ground passes under the floors that finished buildings bring along (loggias, landings, steps): 1.5 cm at their edge, 10 cm further in."""
    f = os.path.join(WORK, "footprints.pkl"); M = pickle.load(open(f, "rb")) if os.path.exists(f) else {}; H = H.copy()
    for n, q in M.items():
        if not len(q["at"]) or not q["floors"]: continue
        P = np.asarray(q["at"], float); U = shapely.union_all(q["floors"]); d = shapely.distance(shapely.points(P[:, 0], P[:, 1]), shapely.boundary(U)); d = np.where(shapely.contains_xy(U, P[:, 0], P[:, 1]), d, 0); t = P[:, 2] - .015 - .085 * np.clip((d - .45) / .6, 0, 1); x, y = P[:, 0] - X0, Y1 - P[:, 1]; k = (x > 1) & (x < 1439) & (y > 1) & (y < 1439); x, y, t = x[k], y[k], t[k]; e = bilinear(H, X0 + x, Y1 - y, 1.0) - t; k = e < 1.3; w = lower(H, x[k], y[k], t[k], 400); print("  under", n, "samples", len(x), "to lower", int((e > 0).sum()), "deepest", round(float(e.max(initial=0)), 2), "left", round(w, 3), "too deep", int((~k).sum()))
    return H


def signed_distance(poly, res=.25):
    """Metres to the polygon edge, positive outside, on a raster of the core (pixel centres)."""
    m = fill_poly([poly], res) > 0; return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)).astype(np.float32) * res - np.where(m, -.5, .5).astype(np.float32) * res


def main():
    t0 = time.time(); F = pickle.load(open(os.path.join(WORK, "final.pkl"), "rb")); D = signed_distance(F["road"]); L = lidar(); g = L["cls"] == 2; X = without_holes(L["xyz"][g].astype(np.float64) - (0, 0, BASE)); print("points", len(X), round(time.time() - t0, 1), "s")
    dp = bilinear(D, X[:, 0], X[:, 1], .25, corner=False); Z = dem(); local = lambda x, y: np.c_[np.asarray(x) - X0, np.asarray(y) - Y0]
    PR = np.c_[local(X[:, 0], X[:, 1]), X[:, 2]][dp < -.25]; PO = np.c_[local(X[:, 0], X[:, 1]), X[:, 2]][dp > .2]; PR, sR = bins(PR); PO, sO = bins(PO)
    c, r = np.meshgrid(np.arange(1441), np.arange(1441)); x, y = X0 + c.ravel(), Y1 - r.ravel() * 1.0; dn = bilinear(D, x, y, .25, corner=False); z0 = bilinear(Z, x, y, .5); paved = fill_poly([F["patch"]["concrete"], F["patch"]["brick"], F["patch"]["track"], F["patch"]["court"]], .5); pv = ndi.uniform_filter(paved.astype(np.float32), 3)[np.clip(((Y1 - y) * 2).astype(int), 0, 2879), np.clip(((x - X0) * 2).astype(int), 0, 2879)]
    import osm, surface; wd = surface.woodland(osm.load())[np.clip(((Y1 - y) * 2).astype(int), 0, 2879), np.clip(((x - X0) * 2).astype(int), 0, 2879)]
    zR = np.full(len(x), np.nan); i = dn < 1.6; zR[i], nR = fit(local(x[i], y[i]), z0[i], PR, sR, 1440, np.full(i.sum(), 2.5), .30, 11.0, 6)
    zO = np.full(len(x), np.nan); i = dn > -1.2; zO[i], nO = fit(local(x[i], y[i]), z0[i], PO, sO, 1440, np.where(pv[i] > .3, 1.75, np.where(wd[i], 2.3, 1.6)), .22, 11.0, 6); print("fitted", round(time.time() - t0, 1), "s; streets without points", round(float(np.isnan(zR[dn < 0]).mean()), 3), "other", round(float(np.isnan(zO[dn > 0]).mean()), 3))
    from build_terrain import fill
    G = lambda v: v.reshape(1441, 1441); wall = G(dn > .75); street = G(dn < -.5); O_ = G(zO).copy(); O_[street] = G(zR)[street]; b = grade(fill(O_).ravel(), X[dp > .2], F)
    for g, z in edits.LEVELS: i = shapely.contains_xy(g.buffer(.3), x, y); b[i] = z(x[i], y[i]) if callable(z) else z
    R_ = G(zR).copy(); R_[wall] = np.nan; a = np.where(np.isnan(zR), fill(R_).ravel(), zR); a = np.where(dn < 2, a, b)  # gaps under buildings close smoothly from the fitted ground around them
    t = np.clip(dn, 0, 1); H = np.where(dn <= 0, a, a * (1 - t) + b * t); raw = H.reshape(1441, 1441); H = carve(raw); np.savez(os.path.join(WORK, "heights.npz"), z=H.astype(np.float32), raw=raw.astype(np.float32), zR=a.reshape(1441, 1441).astype(np.float32), zO=b.reshape(1441, 1441).astype(np.float32), d=dn.reshape(1441, 1441).astype(np.float32))
    e = np.abs(H - Z[::2, ::2]); print("change against the first grid: p50 p90 p99 m", np.percentile(e, [50, 90, 99]).round(3)); s = lambda A, m: np.abs(A[1:-1, 2:] + A[1:-1, :-2] - 2 * A[1:-1, 1:-1])[m[1:-1, 1:-1]].mean(); st = dn.reshape(1441, 1441) < -2; pvm = (pv > .8).reshape(1441, 1441); print("roughness (mean |2nd difference|, mm) streets", round(1e3 * s(Z[::2, ::2], st), 1), "->", round(1e3 * s(H, st), 1), " walks", round(1e3 * s(Z[::2, ::2], pvm), 1), "->", round(1e3 * s(H, pvm), 1)); write(H)


def write(H):
    from build_terrain import pack
    off = float(np.floor(H.min())); v = np.rint((H - off) / .0025).astype(np.uint16); b = gzip.compress(pack(v), 9, mtime=0); open(os.path.join(OUT, "height_core.bin.gz"), "wb").write(b)
    rec = dict(file="ground/height_core.bin.gz", cols=1441, rows=1441, x0=X0, y1=Y1, res=1.0, offset=off, scale=.0025, enc="delta2"); json.dump(rec, open(os.path.join(WORK, "height_core.json"), "w")); print("height_core.bin.gz", len(b) // 1000, "kB", rec)


if __name__ == "__main__": main()
