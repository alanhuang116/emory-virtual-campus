"""Roof planes over any plan polygon: a shrinking wavefront (weighted straight skeleton).

Each eave moves inward at its own speed; where moving edges meet they draw the hips, valleys and ridges. Buildings are full of
right angles, so many things happen at the same instant. Instead of telling event types apart, the front is advanced to the next
event and then repaired: zero edges go, folded edges become ridges, touching fronts split."""
from __future__ import annotations
import numpy as np

EPS = 2e-5


class _V:
    __slots__ = ("p", "born", "a", "b")
    def __init__(self, p, a, b): self.p = np.asarray(p, float); self.born = self.p.copy(); self.a = a; self.b = b  # a, b: line before, line after


def _clean_ring(ring):
    r = np.asarray(ring, float); r = r[:-1] if np.linalg.norm(r[0] - r[-1]) < 1e-9 else r
    r = r[np.linalg.norm(r - np.roll(r, 1, 0), axis=1) > 1e-6]
    if ((np.roll(r[:, 1], -1) * r[:, 0] - np.roll(r[:, 0], -1) * r[:, 1])).sum() < 0: r = r[::-1]
    return r


class Front:
    """Wavefront of one plan polygon (counter-clockwise). speed: inward metres per unit time and edge; 0 = a gable that stays put."""

    def __init__(self, ring, speed=1.0):
        r = _clean_ring(ring); n = len(r); self.ring = r; d = np.roll(r, -1, 0) - r; d /= np.linalg.norm(d, axis=1, keepdims=True)
        self.d = d; self.n = np.c_[-d[:, 1], d[:, 0]]; self.c = (self.n * r).sum(1); self.s = np.broadcast_to(np.asarray(speed, float), n).copy(); self.t = 0.0
        self.loops = [[_V(r[i], (i - 1) % n, i) for i in range(n)]]; self.arcs = []; self._settle()

    def line(self, i): return self.c[i] + self.s[i] * self.t

    def _vel(self, v):
        i, j = v.a, v.b; det = self.n[i, 0] * self.n[j, 1] - self.n[i, 1] * self.n[j, 0]
        if abs(det) < 1e-7: return self.n[i] * self.s[i] if self.s[i] >= self.s[j] else self.n[j] * self.s[j]
        return np.array([self.s[i] * self.n[j, 1] - self.s[j] * self.n[i, 1], self.n[i, 0] * self.s[j] - self.n[j, 0] * self.s[i]]) / det

    def _arc(self, a, b):
        if np.linalg.norm(a - b) > EPS: self.arcs.append((a.copy(), b.copy()))

    def _next(self):
        best = np.inf
        for L in self.loops:
            m = len(L); V = np.array([self._vel(v) for v in L]); Q = np.array([v.p for v in L]); e = np.array([v.b for v in L]); D = self.d[e]
            ln = ((np.roll(Q, -1, 0) - Q) * D).sum(1); rt = ((np.roll(V, -1, 0) - V) * D).sum(1); k = rt < -1e-9
            if k.any(): best = min(best, float((ln[k] / -rt[k]).min()))
            for i, v in enumerate(L):  # reflex corners may run into a far edge
                if self.d[v.a, 0] * self.d[v.b, 1] - self.d[v.a, 1] * self.d[v.b, 0] > -1e-7: continue
                for j in range(m):
                    if j == i or j == (i - 1) % m: continue
                    l = e[j]; dist = self.n[l] @ v.p - self.line(l); cl = self.s[l] - self.n[l] @ V[i]
                    if cl < 1e-9 or dist < -EPS: continue
                    t = max(dist, 0) / cl
                    if t >= best: continue
                    h = v.p + V[i] * t; a = Q[j] + V[j] * t; b = Q[(j + 1) % m] + V[(j + 1) % m] * t
                    if (h - a) @ self.d[l] > -EPS and (b - h) @ self.d[l] > -EPS: best = t
        return best

    def advance(self, until):
        """Move the front to time `until` (or until it has vanished)."""
        for _ in range(10000):
            if not self.loops or self.t >= until - 1e-12: break
            dt = min(max(self._next(), 0.0), until - self.t); vel = [[self._vel(v) for v in L] for L in self.loops]
            for L, W in zip(self.loops, vel):
                for v, w in zip(L, W): v.p = v.p + w * dt
            self.t += dt; self._settle()
        return self

    def _settle(self):
        """Repair the front after an event."""
        out = []; todo = self.loops
        while todo:
            L = todo.pop(); changed = True
            while changed and L:
                changed = False; m = len(L)
                if m < 3:
                    if m == 2: self._arc(L[0].p, L[1].p)
                    for v in L: self._arc(v.born, v.p)
                    L = []; break
                for i in range(m):  # an edge has shrunk to nothing
                    v, w = L[i], L[(i + 1) % m]
                    if np.linalg.norm(v.p - w.p) < EPS:
                        self._arc(v.born, v.p); self._arc(w.born, w.p); u = _V(v.p, v.a, w.b); L = [x for k, x in enumerate(L) if k not in (i, (i + 1) % m)]; L.insert(i if i + 1 < m else len(L), u); changed = True; break
                if changed: continue
                for i in range(m):
                    u, v, w = L[i - 1], L[i], L[(i + 1) % m]; di, dj = self.d[v.a], self.d[v.b]; cr = di[0] * dj[1] - di[1] * dj[0]
                    if abs(cr) > 1e-6: continue
                    if di @ dj > 0:  # two edges in line
                        if abs(self.s[v.a] - self.s[v.b]) < 1e-9: self._arc(v.born, v.p) if np.linalg.norm(v.born - v.p) > EPS and v.a != v.b else None; w.a = v.a; L.pop(i); changed = True; break
                        continue
                    la, lb = np.linalg.norm(u.p - v.p), np.linalg.norm(w.p - v.p); self._arc(v.born, v.p)  # folded back on itself: a ridge
                    if abs(la - lb) < EPS: self._arc(v.p, u.p); self._arc(u.born, u.p); self._arc(w.born, w.p); x = _V(u.p, u.a, w.b); k = [i, (i - 1) % m, (i + 1) % m]; at = (i - 1) % m; rest = [y for q, y in enumerate(L) if q not in k]; rest.insert(sum(1 for q in range(at) if q not in k), x); L = rest
                    elif la < lb: self._arc(v.p, u.p); self._arc(u.born, u.p); x = _V(u.p, u.a, v.b); L[i] = x; L.pop((i - 1) % m)
                    else: self._arc(v.p, w.p); self._arc(w.born, w.p); x = _V(w.p, v.a, w.b); L[i] = x; L.pop((i + 1) % m)
                    changed = True; break
                if changed: continue
                hit = None
                for i in range(m):  # the front touches itself
                    v = L[i]
                    for j in range(m):
                        if j in (i, (i - 1) % m): continue
                        a, b = L[j], L[(j + 1) % m]; e = b.p - a.p; ln = np.linalg.norm(e); q = v.p - a.p; s = q @ e / ln
                        if s < -EPS or s > ln + EPS or abs(q[0] * e[1] - q[1] * e[0]) / ln > EPS: continue
                        if s < EPS: hit = (i, j, True) if j != (i + 1) % m else None
                        elif s > ln - EPS: hit = (i, (j + 1) % m, True) if (j + 1) % m not in ((i - 1) % m, i) else None
                        else: hit = (i, j, False)
                        if hit: break
                    if hit: break
                if hit:
                    i, j, vert = hit; v = L[i]; self._arc(v.born, v.p); rot = lambda a, b: [L[(a + k) % m] for k in range((b - a) % m)]
                    if vert: w = L[j]; self._arc(w.born, w.p); A = [_V(v.p, w.a, v.b)] + rot(i + 1, j); B = [_V(v.p, v.a, w.b)] + rot(j + 1, i)
                    else: l = L[j].b; A = [_V(v.p, l, v.b)] + rot(i + 1, j + 1); B = [_V(v.p, v.a, l)] + rot(j + 1, i)
                    todo.append(B); L = A; changed = True
            if L: out.append(L)
        self.loops = out

    def rings(self): return [np.array([v.p for v in L]) for L in self.loops]

    def edges(self): """Current front as (line, start, end)."""; return [(v.b, v.p, L[(i + 1) % len(L)].p) for L in self.loops for i, v in enumerate(L)]


def _snap(points, tol=1e-4):
    from scipy.spatial import cKDTree
    P = np.asarray(points, float); t = cKDTree(P); lab = np.full(len(P), -1)
    for i in range(len(P)):
        if lab[i] < 0: q = [k for k in t.query_ball_point(P[i], tol) if lab[k] < 0]; lab[q] = i
    return P[lab]


def facets(ring, steps, speed=1.0):
    """Cut the plan into roof facets. steps: horizontal distances (times) at which the slope changes, ending with inf or where a flat deck starts.
    Returns (list of (step, edge line, plan polygon), deck rings left at the end, the Front)."""
    from shapely import polygonize, get_parts
    from shapely.geometry import LineString, Point
    from shapely.strtree import STRtree
    F = Front(ring, speed); out = []
    for k, t1 in enumerate(steps):
        if not F.loops: break
        start = [(e, a.copy(), b.copy()) for e, a, b in F.edges()]; F.arcs = []; tn = F.t
        for L in F.loops:
            for v in L: v.born = v.p.copy()
        F.advance(t1)
        for L in F.loops:
            for v in L: F._arc(v.born, v.p)
        seg = [(a, b) for _, a, b in start] + F.arcs + [(a, b) for _, a, b in F.edges()]; Q = _snap(np.array(seg).reshape(-1, 2)).reshape(-1, 2, 2)
        seen = set(); lines = []
        for a, b in Q:
            key = tuple(sorted((tuple(np.round(a, 6)), tuple(np.round(b, 6)))))
            if key[0] != key[1] and key not in seen: seen.add(key); lines.append(LineString([a, b]))
        polys = list(get_parts(polygonize(_noded(lines)))); tree = STRtree(polys); used = set()
        for e, a, b in start:
            if F.s[e] < 1e-9 or np.linalg.norm(b - a) < 1e-3: continue
            m = (a + b) / 2 + F.n[e] * min(1e-3, np.linalg.norm(b - a) * .1)
            for i in tree.query(Point(m), predicate="within"):
                r = np.array(polys[i].exterior.coords)[:-1]; r = r if (np.roll(r[:, 1], -1) * r[:, 0] - np.roll(r[:, 0], -1) * r[:, 1]).sum() > 0 else r[::-1]
                if i not in used: used.add(i); out.append((k, e, r))  # two walls in one line share a facet
    return out, F.rings(), F


def _noded(lines):
    from shapely import union_all
    g = union_all(lines, grid_size=1e-6); return list(getattr(g, "geoms", [g]))
