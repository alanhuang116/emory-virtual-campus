"""Hard level surfaces that the survey does not call ground: forecourts on decks, raised plazas, aprons, and roofs that people walk on.

The lidar classifies some paving as building, bridge or low plants, and the survey grid then runs metres below it.  All single returns that lie in one even plane
with their neighbours are joined to regions; which regions are walked on was decided by eye on the aerial photo (2025) - all others are roofs, awnings, lorries.
Roads and walks without ground returns follow, tied to measured ground at their ends.
Output .cache/ground/flats.npz: xyz [n,3] of the returns (campus metres, height above 280), region [n] (1000 = along a road or walk); flats.pkl: list of dict(name, area, height, poly);
base.npz: S = the survey grid with all of it laid over (2881 x 2881 corner samples, half a metre), on = where."""
import os, pickle, time
import cv2, numpy as np, shapely
from numba import njit, prange
from scipy import ndimage as ndi
from shapely.geometry import Polygon
from gcommon import *
import edits
# x, z (game coordinates) of a point on the region, and what the photo shows there
WALKED = [(-177, -933, "plaza with a round lawn"), (-528, -944, "forecourt on a deck"), (377, -218, "court"), (-409, -889, "curved terraces and walk"), (412, -168, "parking circle"), (222, -88, "court between buildings"), (254, -102, "forecourt on a deck"),
    (97, 80, "end of a drive"), (-50, -801, "lawn on a wall"), (692, -466, "drive"), (385, -288, "ground under trees"), (324, -329, "planted strip on a wall"), (-400, -395, "drive to a parking deck"), (147, 246, "apron of a parking deck"),
    (164, -556, "bank"), (131, -627, "strip between walls"), (135, -613, "landing of the raised walk"), (52, -648, "raised walk along a parking deck"), (-81, -242, "terrace"), (18, -181, "brick landing"), (-152, 100, "ground"), (30, 54, "drive"), (523, 172, "drive"), (83, -357, "planted strip"),
    (68, -283, "walk on a wall"), (120, -213, "landing"), (15, -365, "walk"), (100, -877, "parking apron"), (213, -570, "ground"), (568, -31, "drive"), (141, -155, "drive"), (-242, -836, "drive"), (-18, -144, "terrace on the roof of the energy plant"), (-44, -125, "court between Tarbutton Hall and Modern Languages")]

BRIDGED = [Polygon([(-402.3, 893), (-402.3, 878), (-372, 866), (-368, 884)])]  # decks that hang above other ground: the footbridge east of the curved terraces, way 887077469


@njit(parallel=True, cache=True)
def planar(Q, st, n, r, tol):
    """For every point: share and number of its neighbours (r in plan, 1.2 m in height) that lie with it in one plane, and the slope of that plane."""
    m = len(Q); share = np.zeros(m); cnt = np.zeros(m, np.int32); slope = np.zeros(m)
    for i in prange(m):
        cx = int(Q[i, 0]); cy = int(Q[i, 1]); k = int(np.ceil(r)); X = np.empty((160, 3)); c = 0
        for gy in range(max(cy - k, 0), min(cy + k + 1, n)):
            for gx in range(max(cx - k, 0), min(cx + k + 1, n)):
                for j in range(st[gy * n + gx], st[gy * n + gx + 1]):
                    dx = Q[j, 0] - Q[i, 0]; dy = Q[j, 1] - Q[i, 1]; dz = Q[j, 2] - Q[i, 2]
                    if dx * dx + dy * dy <= r * r and abs(dz) < 1.2 and c < 160: X[c, 0] = dx; X[c, 1] = dy; X[c, 2] = dz; c += 1
        if c < 6: continue
        gx0 = gy0 = z0 = 0.
        for it in range(4):
            a00 = a01 = a02 = a11 = a12 = a22 = b0 = b1 = b2 = 0.
            for j in range(c):
                e = X[j, 2] - z0 - gx0 * X[j, 0] - gy0 * X[j, 1]; sg = .12 if it == 0 else .05; w = 1 / (1 + (e / sg) ** 2) ** 2
                a00 += w; a01 += w * X[j, 0]; a02 += w * X[j, 1]; a11 += w * X[j, 0] * X[j, 0]; a12 += w * X[j, 0] * X[j, 1]; a22 += w * X[j, 1] * X[j, 1]; b0 += w * X[j, 2]; b1 += w * X[j, 2] * X[j, 0]; b2 += w * X[j, 2] * X[j, 1]
            a11 += .05 * a00; a22 += .05 * a00; d = a00 * (a11 * a22 - a12 * a12) - a01 * (a01 * a22 - a12 * a02) + a02 * (a01 * a12 - a11 * a02)
            if abs(d) < 1e-9: break
            z0 = (b0 * (a11 * a22 - a12 * a12) - a01 * (b1 * a22 - a12 * b2) + a02 * (b1 * a12 - a11 * b2)) / d; gx0 = (a00 * (b1 * a22 - a12 * b2) - b0 * (a01 * a22 - a12 * a02) + a02 * (a01 * b2 - b1 * a02)) / d; gy0 = (a00 * (a11 * b2 - b1 * a12) - a01 * (a01 * b2 - b1 * a02) + b0 * (a01 * a12 - a11 * a02)) / d
        g = 0
        for j in range(c):
            if abs(X[j, 2] - z0 - gx0 * X[j, 0] - gy0 * X[j, 1]) < tol: g += 1
        share[i] = g / c if abs(z0) < tol else 0.; cnt[i] = g; slope[i] = np.sqrt(gx0 * gx0 + gy0 * gy0)
    return share, cnt, slope


@njit(cache=True)
def grow(Z, lab, reach, dz):
    """Regions of cells that follow each other without a step."""
    n = Z.shape[0]; k = 0; stack = np.empty((n * n, 2), np.int32)
    for r0 in range(n):
        for c0 in range(n):
            if lab[r0, c0] or np.isnan(Z[r0, c0]): continue
            k += 1; lab[r0, c0] = k; m = 1; stack[0, 0] = r0; stack[0, 1] = c0
            while m:
                m -= 1; r, c = stack[m]
                for a in range(-reach, reach + 1):
                    for b in range(-reach, reach + 1):
                        q, w = r + a, c + b
                        if q < 0 or w < 0 or q >= n or w >= n or lab[q, w] or np.isnan(Z[q, w]): continue
                        if abs(Z[q, w] - Z[r, c]) < dz * (1 + .5 * np.hypot(a, b)): lab[q, w] = k; stack[m, 0] = q; stack[m, 1] = w; m += 1
    return k


def overlay(S, xyz, regions):
    """The survey grid with the walked surfaces laid over it; and which region covers a sample."""
    from scipy.spatial import cKDTree
    m = np.zeros(S.shape, np.uint16); m[:2880, :2880] = fill_poly([o["poly"] for o in regions], .5, values=list(range(1, len(regions) + 1)), dtype=np.uint16); r, c = np.nonzero(m); d, j = cKDTree(xyz[:, :2]).query(np.c_[X0 + c * .5, Y1 - r * .5], k=4, distance_upper_bound=3); w = np.where(np.isfinite(d), np.exp(-(d / .6) ** 2) + 1e-6, 0); z = np.r_[xyz[:, 2], 0]; out = S.copy()
    out[r, c] = np.where(w.sum(1) > 0, (w * z[j]).sum(1) / np.maximum(w.sum(1), 1e-9), S[r, c]); return out, m


def profile(s, cand, grade=.16, slack=.12, far=45.):
    """The most believable surface along a road: heights (one list of (z, votes) per station) that follow each other without a step.  Returns the chosen height per station, nan where nothing speaks for one."""
    n = len(s); A = [(i, z, v) for i in range(n) for z, v in cand[i]]
    if not A: return np.full(n, np.nan)
    I, Z, V = (np.array(q, float) for q in zip(*A)); I = I.astype(int); best = V.copy(); prev = np.full(len(A), -1)
    for k in range(1, len(A)):
        d = s[I[k]] - s[I[:k]]; ok = np.flatnonzero((d > 0) & (d < far) & (np.abs(Z[k] - Z[:k]) <= grade * d + slack))
        if len(ok): c = best[ok] + V[k] - .01 * d[ok] - .6 * np.maximum(np.abs(Z[k] - Z[ok]) - .1 * d[ok], 0); j = int(c.argmax()); best[k], prev[k] = (c[j], ok[j]) if c[j] > best[k] else (best[k], -1)
    k = int(best.argmax()); out = np.full(n, np.nan)
    while k >= 0: out[I[k]] = Z[k]; k = prev[k]
    return out


def roads(P, z, cl, nr, S, laid, on, foot=False, tell=False):
    """Roads and drives (foot: walks) without ground returns (decks, drives between buildings): their height from all single returns, bridged along the road where nothing was hit.
    laid: the survey with the walked surfaces laid over it, on: where they are."""
    from scipy.spatial import cKDTree
    import bridges
    W = pickle.load(open(os.path.join(WORK, "ways_smooth.pkl"), "rb")); k = nr == 1; t = cKDTree(P[k][:, :2]); zz, cc = z[k], cl[k]; out = []; names = []
    for r in W:
        l = r["line"]
        if r["road"] == foot or r["hidden"] or r["way"] in bridges.BRIDGES or len(l) < 2 or r["tags"]["highway"] == "steps": continue
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))]
        if L[-1] < 4: continue
        s = np.linspace(0, L[-1], int(L[-1]) + 1); p = np.c_[np.interp(s, L, l[:, 0]), np.interp(s, L, l[:, 1])]; g = bilinear(S, p[:, 0], p[:, 1], .5); cand = []; seen = np.zeros(len(s), bool)
        for i, near in enumerate(t.query_ball_point(p, 1.4)):
            j = np.asarray(near, int); h, c = zz[j], cc[j]; m = (h > g[i] - 2) & (h < g[i] + 10); h, c = h[m], c[m]; u = []; seen[i] = (c == 2).sum() > 3
            if seen[i]: u.append((float(np.median(h[c == 2])), 1.2))
            if len(h) > 4 and not seen[i]:
                q = np.sort(h); a = np.searchsorted(q, q + .24) - np.arange(len(q))
                for _ in range(2):
                    b = int(a.argmax())
                    if a[b] < 5 or a[b] < .3 * len(q): break
                    u.append((float(np.median(q[b:b + a[b]])), min(a[b], 12) / 12)); a[(q > q[b] - .5) & (q < q[b] + .7)] = 0
            cand.append(u)
        f = profile(s, cand); ok = np.isfinite(f)
        if ok.sum() < 3: continue
        f = np.interp(s, s[ok], f[ok]); inside = (s >= s[ok][0] - .1) & (s <= s[ok][-1] + .1); off = (np.abs(f - g) > .3) & ~seen & inside; lab, n = ndi.label(ndi.binary_closing(np.pad(off, 4), iterations=2)[4:-4] & ~seen); at = on[np.clip(((Y1 - p[:, 1]) * 2).astype(int), 0, 2879), np.clip(((p[:, 0] - X0) * 2).astype(int), 0, 2879)]; firm = (seen & (np.abs(f - g) < .3)) | (at & (np.abs(f - bilinear(laid, p[:, 0], p[:, 1], .5)) < .3)); hit = np.array([any(v > .6 and abs(q - h) < .15 for q, v in u) for u, h in zip(cand, f)])
        for k in range(1, n + 1):  # believed where it is tied to measured ground at both ends, or where nearly every metre of it was hit
            i = np.flatnonzero(lab == k); ends = int(firm[max(i[0] - 8, 0):i[0] + 1].any()) + int(firm[i[-1]:i[-1] + 9].any()); full = hit[i].mean()
            if len(i) < 3 or not (ends == 2 and (full > .35 or len(i) < 13) or ends == 1 and full > (.6 if foot else .3)): off[i] = False
        if off.sum() < 3: continue
        off = ndi.binary_dilation(off, iterations=3) & ~seen & inside; T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; f = ndi.gaussian_filter1d(f, 1.5, mode="nearest"); w = np.interp(s, L, r["wid"]) / 2
        for i in np.flatnonzero(off): v = np.arange(-w[i] + .3, w[i] - .2, .7); out.append(np.c_[p[i] + np.c_[-T[i, 1] * v, T[i, 0] * v], np.full(len(v), f[i])])
        d = (f - g)[off]; names.append((float(np.abs(d).max()), r["way"], r["tags"].get("service") or r["tags"]["highway"], int(off.sum()), p[off][len(p[off]) // 2], float(d[np.abs(d).argmax()])))
    for m, way, tag, n, c, d in sorted(names, key=lambda q: -q[0]) if tell else []: print(f"  {'walk' if foot else 'road'} way {way:<11d} {tag:14s} {n:3d} m at x {c[0]:.0f} z {-c[1]:.0f}  up to {d:+.1f} m from the survey")
    return np.concatenate(out) if out else np.zeros((0, 3))


def main():
    from heights import bins
    t0 = time.time(); L = lidar(); P = L["xyz"]; z = P[:, 2] - BASE; cl, nr = L["cls"], L["nr"]; S = dem(); x, y = P[:, 0] - X0, P[:, 1] - Y0; s = bilinear(S, P[:, 0], P[:, 1], .5); B = [Polygon(o["footprint"]).buffer(.6) for o in buildings() if o["core"] and o["id"] not in edits.UNDERGROUND]; fp = fill_poly(B, .5) > 0
    inb = fp[np.clip(((Y1 - P[:, 1]) * 2).astype(int), 0, 2879), np.clip((x * 2).astype(int), 0, 2879)]; ok = ~np.isin(cl, (2, 7, 9, 20)) & (nr == 1) & ~inb & (z > s - 1) & (z < s + 9) & (x > 1) & (x < 1439) & (y > 1) & (y < 1439); I = np.flatnonzero(ok); Q, st = bins(np.c_[x[I], y[I], z[I], I])
    sh, cn, sl = planar(Q[:, :3].copy(), st, 1440, 1.6, .07); G = Q[(sh > .75) & (cn >= 9) & (sl < .22)]; n = 2880; r = (2879 - np.floor(G[:, 1] * 2)).astype(int); c = np.floor(G[:, 0] * 2).astype(int); A, C = np.zeros((n, n)), np.zeros((n, n)); np.add.at(A, (r, c), G[:, 2]); np.add.at(C, (r, c), 1)
    Z = np.where(C > 0, A / np.maximum(C, 1), np.nan); lab = np.zeros((n, n), np.int32); k = grow(Z, lab, 2, .09); at = lab[r, c]; out, keep, reg = [], np.zeros(len(G), bool), np.zeros(len(G), np.int32); xy = np.c_[G[:, 0] + X0, -(G[:, 1] + Y0)]; big = np.bincount(lab.ravel(), minlength=k + 1) > 11
    from scipy.spatial import cKDTree
    use = np.flatnonzero(big[at]); t = cKDTree(xy[use]); sl = ndi.find_objects(lab)
    for a, b, what in WALKED:
        near = use[np.array(t.query_ball_point((a, b), 9.0), int)]
        if not len(near): print("  nothing at", a, b, what); continue
        d = np.hypot(*(xy[near] - (a, b)).T); ids = np.bincount(at[near], np.exp(-(d / 3) ** 2)); i = int(ids.argmax()); m = at == i; keep |= m; reg[m] = len(out) + 1; q = np.pad(lab[sl[i - 1]] == i, 4); q = ndi.binary_closing(q, iterations=3); q = ndi.binary_fill_holes(q)
        cs = [Polygon((u[:, 0] + .5) * .5 + [0, 0] if u.ndim == 2 else (u[:, 0].astype(float) + .5) * .5) for u in cv2.findContours(q.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0] if len(u) > 6]; ox, oy = X0 + (sl[i - 1][1].start - 4) * .5, Y1 - (sl[i - 1][0].start - 4) * .5
        poly = shapely.union_all([shapely.transform(g, lambda p: np.c_[ox + p[:, 0], oy - p[:, 1]]).buffer(.25).simplify(.3) for g in cs]); h = G[m, 2]; ds = h - bilinear(S, G[m, 0] + X0, G[m, 1] + Y0, .5); out.append(dict(name=what, x=a, z=b, area=poly.area, height=float(np.median(h)), poly=poly)); print(f"  {a:5d} {b:5d} {what:32s} {poly.area:5.0f} m2  height {np.median(h):5.1f}  {np.median(ds):+.1f} m from the survey")
    import final
    air = shapely.union_all([*BRIDGED, final.decks(True).buffer(.3)])
    for i, o in enumerate(out, 1):  # without the parapets and edges of roofs that hang on to them, and without what a bridge carries
        g = o["poly"].buffer(-1.6, join_style="mitre").buffer(1.65, join_style="mitre") if o["area"] > 60 else o["poly"]; o["poly"] = g.difference(air); m = reg == i; keep[m] &= shapely.contains_xy(o["poly"].buffer(.3), G[m, 0] + X0, G[m, 1] + Y0)
    laid, mask = overlay(S, np.c_[G[keep, 0] + X0, G[keep, 1] + Y0, G[keep, 2]], out); on = mask[:2880, :2880] > 0; n = 0
    while True:  # a piece of road that is known holds the next one
        R = np.r_[roads(P, z, cl, nr, S, laid, on), roads(P, z, cl, nr, S, laid, on, True)]
        if len(R) == n: break
        n = len(R); r, c = np.clip(((Y1 - R[:, 1]) * 2).astype(int), 0, 2879), np.clip(((R[:, 0] - X0) * 2).astype(int), 0, 2879)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1): laid[np.clip(r + a, 0, 2880), np.clip(c + b, 0, 2880)] = R[:, 2]; on[np.clip(r + a, 0, 2879), np.clip(c + b, 0, 2879)] = True
    for foot in (False, True): roads(P, z, cl, nr, S, laid, on, foot, True)
    np.savez(os.path.join(WORK, "base.npz"), S=laid.astype(np.float32), on=on); np.savez(os.path.join(WORK, "flats.npz"), xyz=np.r_[np.c_[G[keep, 0] + X0, G[keep, 1] + Y0, G[keep, 2]], R], region=np.r_[reg[keep], np.full(len(R), 1000)]); pickle.dump(out, open(os.path.join(WORK, "flats.pkl"), "wb")); print(len(out), "surfaces,", round(sum(o["area"] for o in out)), "m2,", int(keep.sum()), "returns", round(time.time() - t0, 1), "s")


if __name__ == "__main__": main()
