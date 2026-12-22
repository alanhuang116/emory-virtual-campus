"""Bridges that stand on the ground, measured in the lidar: deck height along the way and deck edges.  Enclosed skyways between buildings belong to the building data.

Every entry of BRIDGES is an OSM way.  The deck height is the smoothest line through the returns above the ground (dynamic programming), the edges are
where the returns at deck height end.  Output .cache/ground/bridges.pkl: list of dict(id, name, kind, top, q [n,2] centre line, z [n] deck height,
g [n] ground, left [n], right [n] metres to the deck edges, a, b = first and last sample that hangs free)."""
import os, pickle, time
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from gcommon import *

# way: (kind of bridge, paving on top, fixed edges left and right of the OSM line where trees hide them, metres added at both ends; a negative number: the first end is a building)
BRIDGES = {
    40547249: ("road", "concrete", (-7.8, 9.3), 2.0), 41169870: ("road", "street", (-3.9, 3.5), 2.0), 224613291: ("plaza", "brickHerr", None, 2.0), 40503669: ("foot", "concrete", (-3.1, 2.1), 1.0), 64626836: ("road", "concrete", (-5.4, 5.4), 3.0),
    224161121: ("drive", "concrete", (-2.8, 1.4), 1.5), 224161222: ("drive", "concrete", (-1.8, 1.8), 1.5), 224161225: ("drive", "concrete", (-2.6, 2.0), 1.5), 42729589: ("foot", "concrete", (-2.1, .9), -1.0), 171973379: ("foot", "wood", (-1.2, 1.2), -4.0),
    887077472: ("foot", "wood", (-1.2, 1.2), 1.0), 887077468: ("foot", "wood", (-1.0, 1.0), 1.0)}


def profile(q, g, pts, z, rad=1.6, step=.1, reach=12.0):
    """Votes of the returns near every sample, then the best path that changes slowly and starts and ends on the ground."""
    zs = np.arange(-26, 24, step); n = len(q); V = np.zeros((n, len(zs))); t = cKDTree(pts)
    for k in range(n):
        h = z[np.array(t.query_ball_point(q[k], rad), int)]; h = h[(h > g[k] - .6) & (h < g[k] + reach)]
        for v in h: V[k] += np.exp(-((zs - v) / .12) ** 2)
    V = np.minimum(V, 6); C = np.full((n, len(zs)), -1e9); B = np.zeros((n, len(zs)), int); C[0] = V[0] - 20 * np.abs(zs - g[0]); W = 5; ix = np.arange(len(zs))
    for k in range(1, n):
        best = np.full(len(zs), -1e9); arg = np.zeros(len(zs), int)
        for w in range(-W, W + 1):
            c = np.roll(C[k - 1], w) - 1.2 * abs(w)
            if w > 0: c[:w] = -1e9
            if w < 0: c[w:] = -1e9
            m = c > best; best[m] = c[m]; arg[m] = ix[m] - w
        C[k] = best + V[k]; B[k] = arg
    e = int(np.argmax(C[-1] - 20 * np.abs(zs - g[-1]))); o = [e]
    for k in range(n - 1, 0, -1): e = B[k, e]; o.append(e)
    return gaussian_filter1d(zs[np.array(o[::-1])], 2.0, mode="nearest")


def main():
    import osm
    t0 = time.time(); d = osm.load(); H = np.load(os.path.join(WORK, "heights.npz"))["z"]; L = lidar(); xyz = L["xyz"]; Z = xyz[:, 2] - BASE; out = []
    for i, (kind, top, edge, ext) in BRIDGES.items():
        p = np.array(osm.coords(d, d["ways"][i][0])); E = 8.0; a, b = p[0] - p[1], p[-1] - p[-2]; p = np.vstack([p[0] + a / np.linalg.norm(a) * E, p, p[-1] + b / np.linalg.norm(b) * E]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        s = np.linspace(0, l[-1], int(l[-1]) + 1); q = np.c_[np.interp(s, l, p[:, 0]), np.interp(s, l, p[:, 1])]; q = gaussian_filter1d(q, 1.5, axis=0, mode="nearest"); g = bilinear(H, q[:, 0], q[:, 1], 1.0); m = (np.abs(xyz[:, :2] - q.mean(0)) < np.ptp(q, 0) / 2 + 25).all(1); P, z = xyz[m, :2], Z[m]; r = profile(q, g, P, z)
        r = np.maximum(r, g - .02); house = ext < 0; ext = abs(ext)
        if house: j = int(E); r[:j + 3] = r[j + 3]  # the deck leaves the building level, it does not climb out of the ground
        free = np.flatnonzero(r - g > .25); a, b = max(int(E) if house else 0, free[0] - int(np.ceil(ext))), min(len(s) - 1, free[-1] + int(np.ceil(ext))); T = np.gradient(q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[-T[:, 1], T[:, 0]]
        if edge is None: # deck edges per metre: the outermost returns at deck height that connect to the middle
            dd, k = cKDTree(q).query(P); o = ((P - q[k]) * N[k]).sum(1); on = np.abs(z - r[k]) < .25; lo, hi = np.zeros(len(s)), np.zeros(len(s))
            for j in range(len(s)):
                w = np.sort(o[on & (np.abs(k - j) <= 2) & (np.abs(o) < 16)]); w = np.r_[w[w < 0], 0, w[w > 0]] if len(w) else np.zeros(1); c = np.searchsorted(w, 0); gap = np.diff(w) > 1.3; left = np.flatnonzero(gap[:c]); right = np.flatnonzero(gap[c:]); lo[j] = w[left[-1] + 1] if len(left) else w[0]; hi[j] = w[c + right[0]] if len(right) else w[-1]
            from scipy.ndimage import median_filter
            lo, hi = (gaussian_filter1d(median_filter(v, 7, mode="nearest"), 1.0, mode="nearest") for v in (lo, hi)); mid = slice(free[0], free[-1] + 1); lo[:free[0]] = lo[free[0]]; hi[:free[0]] = hi[free[0]]; lo[free[-1] + 1:] = lo[free[-1]]; hi[free[-1] + 1:] = hi[free[-1]]; lo -= .15; hi += .15
        else: lo, hi = np.full(len(s), edge[0]), np.full(len(s), edge[1])
        out.append(dict(id=i, name=d["ways"][i][1].get("name"), kind=kind, top=top, q=q, n=N, z=r, g=g, left=lo, right=hi, a=a, b=b)); print(i, d["ways"][i][1].get("name"), kind, "free from", int(s[free[0]] - E), "to", int(s[free[-1]] - E), "m; deck", np.round(r[free[0]], 2), np.round(r[(free[0] + free[-1]) // 2], 2), np.round(r[free[-1]], 2), "clear", np.round((r - g).max(), 2), "edges", np.round([np.median(lo[mid]) if edge is None else lo[0], np.median(hi[mid]) if edge is None else hi[0]], 2), flush=True)
    pickle.dump(out, open(os.path.join(WORK, "bridges.pkl"), "wb")); print(len(out), "bridges", round(time.time() - t0, 1), "s")


if __name__ == "__main__": main()
