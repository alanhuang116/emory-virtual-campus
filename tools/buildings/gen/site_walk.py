"""Walks from the foot of the steps to the nearest path of the map: the easiest way round trees, benches and corners. Only their outlines are kept (meta.paving): tools/ground paves them."""
from __future__ import annotations
import heapq, json, os
import numpy as np, shapely
from shapely.geometry import LineString, Polygon
import foot
from kit import *
from kit import survey

R = .5  # metres, cell of the search


def route(g, start, out, reach=34.0, forbid=None):
    """Campus points of the easiest way from `start` (first metre along `out`) to paving; [] if it begins on paving, None if there is none."""
    W = foot.world(); n = int(2 * reach / R); c = np.round(start / R) * R; x0, y0 = c - reach; X, Y = np.meshgrid(x0 + (np.arange(n) + .5) * R, y0 + (np.arange(n) + .5) * R); P = np.c_[X.ravel(), Y.ravel()]
    from scipy import ndimage as ndi
    pv = W.paved(X, Y); pv[shapely.contains_xy(g.paved_before, P[:, 0], P[:, 1]).reshape(X.shape)] = False; L, k = ndi.label(pv); a = np.bincount(L.ravel()); goal = pv & (a[L] * R * R > 14)
    for q in g.paved_now: goal |= shapely.contains_xy(q, P[:, 0], P[:, 1]).reshape(X.shape)
    j, i = int((start[0] - x0) / R), int((start[1] - y0) / R); s2 = start + out * .8; ja, ia = int((s2[0] - x0) / R), int((s2[1] - y0) / R)
    if goal[ia, ja]: return []
    Z = W.ground(X, Y); block = np.zeros(X.shape, bool); own = shapely.union_all([Polygon(g.b.campus(np.array(s.poly.exterior.coords))) for s in g.shells]).buffer(.55); block |= shapely.contains_xy(own, P[:, 0], P[:, 1]).reshape(X.shape)
    for q, _ in g.near: block |= shapely.contains_xy(Polygon(g.b.campus(np.array(q.exterior.coords))).buffer(.6) if q.geom_type == "Polygon" else q, P[:, 0], P[:, 1]).reshape(X.shape)
    for q in g.pads: r = Polygon(g.b.campus(np.array(q.exterior.coords))).buffer(.1); block |= shapely.contains_xy(r, P[:, 0], P[:, 1]).reshape(X.shape)
    for t in W.trees[np.abs(W.trees[:, :2] - c).max(1) < reach]: block |= np.hypot(X - t[0], Y - t[1]) < t[2] + .75
    for q in W.pxy[np.abs(W.pxy - c).max(1) < reach]: block |= np.hypot(X - q[0], Y - q[1]) < .9
    line = [start + out * d for d in (0, .4, .8)]; block &= ~(np.hypot(X - s2[0], Y - s2[1]) < .6); N = n * n; cost = np.full(N, np.inf); prev = np.full(N, -1); s = ia * n + ja; cost[s] = 0; Q = [(0.0, s)]; bl, go, z = block.ravel(), goal.ravel(), Z.ravel(); step = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414), (2, 1, 2.236), (1, 2, 2.236), (-2, 1, 2.236), (-1, 2, 2.236), (2, -1, 2.236), (1, -2, 2.236), (-2, -1, 2.236), (-1, -2, 2.236)]
    while Q:
        k, p = heapq.heappop(Q)
        if k > cost[p] + 1e-9: continue
        if go[p]:
            t = [p]
            while prev[t[-1]] >= 0: t.append(int(prev[t[-1]]))
            W2 = P[t[::-1]]; e = W2[-1] + (W2[-1] - W2[-2]) / max(np.hypot(*(W2[-1] - W2[-2])), 1e-6) * .5 if len(W2) > 1 else W2[-1]; q = np.array(LineString(np.vstack([line[-1:], W2[1:], [e]])).simplify(.55).coords) if len(W2) > 1 else np.vstack([line[-1:], [e]]); return np.vstack([line[:1], q])
        i, j = divmod(p, n)
        for di, dj, l in step:
            a, b = i + di, j + dj
            if not (0 <= a < n and 0 <= b < n): continue
            o = a * n + b
            if bl[o]: continue
            d = l * R; sl = abs(z[o] - z[p]) / d; v = k + d * (1 + max(0.0, sl - .07) * 9)
            if v < cost[o] - 1e-9: cost[o] = v; prev[o] = p; heapq.heappush(Q, (v, o))
    return None


def smooth(q, n=2):
    q = np.asarray(q, float)
    for _ in range(n):
        if len(q) < 3: break
        q = np.vstack([q[:1]] + [np.array([a + (c - a) * .25, a + (c - a) * .75]) for a, c in zip(q[:-1], q[1:])] + [q[-1:]])
    return q


def ribbon(g, q, w):
    """Outline of a walk of width w along campus points, for the ground."""
    ln = LineString(q); n = max(2, int(ln.length / .8) + 1); C = np.array([ln.interpolate(t).coords[0] for t in np.linspace(0, ln.length, n)]); T = np.gradient(C, axis=0); T /= np.maximum(np.hypot(*T.T), 1e-9)[:, None]; N = np.c_[-T[:, 1], T[:, 0]] * w / 2; r = np.vstack([C + N, (C - N)[::-1]])
    g.paved_now.append(Polygon(r).buffer(0)); g.b.paving.append(np.round(r, 2).tolist())


def before(slug):
    """The walks this building asked for last time: the ground may have them already, but they must not count as paths of the map, or the next model would ask for none."""
    f = os.path.join(foot.OUT, slug + ".npz")
    if not os.path.exists(f): return Polygon()
    return shapely.union_all([Polygon(r).buffer(.35) for r in json.loads(str(np.load(f)["meta"])).get("paving", []) if len(r) > 2])


def walks(g):
    """One walk per door, main doors first; later ones may end at an earlier one. Walks that lie in the campus already (ordinary/placed.json) stay as they are."""
    if getattr(g, "fixed_walks", None) is not None: g.paved_now = [Polygon(r).buffer(0) for r in g.fixed_walks]; g.b.paving.extend(g.fixed_walks); return
    g.paved_now = []; g.paved_before = before(g.b.slug); b = g.b
    for k in sorted(g.walks, key=lambda k: not k["main"]):
        f = k["f"]; o = f.dir * k["along"] if k.get("along") else f.out; p = b.campus(f.point(k["u"], k["out"])); d = b.R.T @ o; q = route(g, p, d)
        if q is None: b.note("No footpath of the map lies within 34 m of a door."); continue
        if len(q) < 2 or LineString(q).length < .7: continue
        ribbon(g, smooth(q), max(1.2, k["w"]) if k["main"] else 1.2)
