"""Moves the edges of the asphalt onto the kerbs that the laser survey saw (kerbseen.npz).

In the photograph the pale gutter before a kerb belongs to the walk behind it, so the edge drawn from the photograph lies half a metre, in places two metres, inside the street.
Between the seen stretches the shift is carried on along the same edge, round corners and into drives it fades out."""
import os
import numpy as np, shapely
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from shapely.ops import unary_union
from gcommon import *
from kerbseen import OUT


def stations(ring):
    """[(x, y)] about 1 m apart, corners kept, street on the left."""
    p = shapely.get_coordinates(ring)[:-1]; out = []
    for a, b in zip(p, np.roll(p, -1, 0)): n = max(1, int(np.ceil(np.hypot(*(b - a))))); out.append(a + (b - a) * np.arange(n)[:, None] / n)
    return np.concatenate(out)


def shift(c, n, K, tree):
    """Metres to move every station outward."""
    m = len(c); t = np.c_[-n[:, 1], n[:, 0]]; off = np.full(m, np.nan)
    for i, near in enumerate(tree.query_ball_point(c, 3.3)):
        if not near: continue
        v = K["xy"][near] - c[i]; k = (np.abs(v @ t[i]) < 1.6) & (K["n"][near] @ n[i] > .8)
        if k.any(): off[i] = np.median((v @ n[i])[k])
    seen = np.flatnonzero(np.isfinite(off))
    if len(seen) < 4: return np.zeros(m)
    q = off.copy(); med = np.array([np.nanmedian(q[np.arange(i - 3, i + 4) % m]) for i in seen]); off[seen] = np.where(np.abs(off[seen] - med) < .8, off[seen], med)
    step = np.linalg.norm(np.roll(c, -1, 0) - c, axis=1); s = np.r_[0, np.cumsum(step)[:-1]]; L = step.sum(); ext = np.r_[s[seen] - L, s[seen], s[seen] + L]; who = np.r_[seen, seen, seen]; out = np.zeros(m)
    j = np.searchsorted(ext, s)
    for i in range(m):
        if np.isfinite(off[i]): out[i] = off[i]; continue
        w = v = 0.
        for k in (j[i] - 1, j[i]):
            d = abs(ext[k] - s[i])
            if d < 45 and n[who[k]] @ n[i] > .85: a = 1 / (d + .5); w += a; v += a * off[who[k]] * np.clip(1.5 - d / 30, 0, 1)
        out[i] = v / w if w else 0.
    return ndi.gaussian_filter1d(out, 1.6, mode="wrap")


def settle(P, road, stay=None, far=None):
    """P: dict of the paved polygons, road: what vehicles drive on, with the crossings laid in brick or concrete.
    Returns the changed dict, what the road gains and loses, and a summary; `far` collects the stretches that move by more than 1.2 m."""
    f = np.load(OUT); k = f["s"] > .35; K = {q: f[q][k].astype(float) for q in ("xy", "n")}; tree = cKDTree(K["xy"]); light = ("concrete", "brick"); plus, minus, keep, give, stat = {m: [] for m in ("asphalt", *light)}, [], {m: [] for m in light}, {m: [] for m in light}, []
    for m in light: shapely.prepare(P[m])
    if stay is not None: shapely.prepare(stay)
    for g in getattr(line := road.simplify(.04), "geoms", [line]):
        if g.area < 30: continue
        for ri, r in enumerate([g.exterior, *g.interiors]):
            if r.length < 12: continue
            if shapely.is_ccw(r) != (ri == 0): r = shapely.reverse(r)
            c = stations(r); t = np.roll(c, -1, 0) - np.roll(c, 1, 0); t = ndi.gaussian_filter1d(t, 1.2, axis=0, mode="wrap"); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]; n = np.c_[t[:, 1], -t[:, 0]]; d = shift(c, n, K, tree)
            if ri: d = np.minimum(d, .3 * shapely.polygons(r).area / r.length * 2)  # an island must not vanish
            if stay is not None: d[shapely.contains_xy(stay, c[:, 0], c[:, 1])] = 0
            d[np.abs(d) < .06] = 0; stat.append(d)
            if far is not None:
                b, k = ndi.label(np.abs(d) > 1.2)
                for j in range(1, k + 1): i = np.flatnonzero(b == j); far.append((len(i), round(float(np.median(d[i])), 1), *c[i[len(i) // 2]].round(0)))
            if not d.any(): continue
            out = c + n * d[:, None]; within, mat, next_ = [np.full(len(c), "", object) for _ in range(3)]
            for m in light:
                for a, o in ((within, -.35), (mat, .35), (next_, 1.1)): q = c + n * o; a[shapely.contains_xy(P[m], q[:, 0], q[:, 1])] = m
            c2, o2 = np.roll(c, -1, 0), np.roll(out, -1, 0); d2 = np.roll(d, -1); quad = shapely.polygons(np.stack([c, c2, o2, out], 1)); hull = np.where(shapely.is_valid(quad), quad, shapely.convex_hull(quad))
            for i in np.flatnonzero((d + d2 > .1)):
                plus[within[i] or "asphalt"].append(hull[i])
                if mat[i] and mat[i] == next_[i]: e = out[i] + n[i] * 1.5, o2[i] + n[(i + 1) % len(c)] * 1.5; keep[mat[i]].append(shapely.convex_hull(shapely.multipoints([out[i], o2[i], e[1], e[0]])))
            for i in np.flatnonzero((d + d2 < -.1)):
                minus.append(hull[i])
                if mat[i]: give[mat[i]].append(hull[i])
    plus = {m: unary_union(v).buffer(.01) for m, v in plus.items()}; add, cut = unary_union(list(plus.values())), unary_union(minus).buffer(.01); Q = dict(P); Q["asphalt"] = P["asphalt"].union(plus["asphalt"]).difference(cut).difference(unary_union([plus[m] for m in light])).buffer(.02, join_style="mitre").buffer(-.02, join_style="mitre")
    for m in light: Q[m] = unary_union([P[m].difference(add).difference(cut), plus[m], *give[m], unary_union(keep[m]).difference(road.union(add).difference(cut))]).difference(Q["asphalt"])
    Q["concrete"] = Q["concrete"].difference(Q["brick"]); s = np.concatenate(stat)
    return Q, add, cut, f"edges of the streets {len(s)} m, moved {int((s != 0).sum())} m by {np.percentile(np.abs(s[s != 0]), [50, 90, 98]).round(2)} m; asphalt {P['asphalt'].area:.0f} -> {Q['asphalt'].area:.0f} m2, concrete {P['concrete'].area:.0f} -> {Q['concrete'].area:.0f} m2"
