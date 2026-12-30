"""Parts shared by the three houses of the Rollins School of Public Health (centre_claudia_rollins.py, centre_grace_rollins.py, centre_randall_rollins.py)."""
import os
from contextlib import nullcontext
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from kit import *
from kit.mesh import earcut2, prism_mesh, unit
from kit.openings import _cuts
from kit.classical import _glyphs


def arc(c, r, a0, a1, n):
    """n + 1 points on a circle, angles in degrees counter-clockwise from +x of the frame."""
    t = np.radians(np.linspace(a0, a1, n + 1)); return [(c[0] + r * np.cos(q), c[1] + r * np.sin(q)) for q in t]


def polar(c, r, a): return arc(c, r, a, a, 0)[0]
def ccw(r): r = [tuple(p) for p in r]; a = sum(r[i - 1][0] * r[i][1] - r[i][0] * r[i - 1][1] for i in range(len(r))); return r if a > 0 else r[::-1]
def length(q): q = np.asarray(q, float)[:, :2]; return float(np.hypot(*np.diff(q, axis=0).T).sum())


def resample(q, n):
    """n equal steps along a polyline."""
    q = np.asarray(q, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; t = np.linspace(0, s[-1], n + 1); return [(float(np.interp(v, s, q[:, 0])), float(np.interp(v, s, q[:, 1]))) for v in t]


def shift(path, d):
    """The path moved d to its left, corners mitred."""
    q = np.asarray(path, float)[:, :2]; t = np.diff(q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; m = np.r_[t[:1], t] + np.r_[t, t[-1:]]; m = np.c_[-m[:, 1], m[:, 0]]; return q + m * (2 * d / (m * m).sum(1))[:, None]


def station(path, s):
    """Point of a path after s metres, and its direction there in degrees."""
    q = np.asarray(path, float)[:, :2]; d = np.diff(q, axis=0); L = np.linalg.norm(d, axis=1); S = np.r_[0, np.cumsum(L)]; i = min(max(int(np.searchsorted(S, s, "right")) - 1, 0), len(L) - 1); return q[i] + d[i] * (s - S[i]) / L[i], float(np.degrees(np.arctan2(d[i][1], d[i][0])))


def along(f, c, a):
    """Position on the straight wall side f of the ray from the point c at angle a (degrees): where a line of the common centre of two arcs meets a facet."""
    t = np.radians(a); d = np.array([np.cos(t), np.sin(t)]); p, q = np.asarray(f.a, float)[:2], np.asarray(f.e, float)[:2]; e = unit(q - p); return float(np.linalg.solve(np.c_[e, -d], np.asarray(c, float) - p)[0])


class Outline:
    """A wall path whose sides have names: add(name, point, top, foot) starts the side `name` at that point. .p points, .z tops, .f feet of the sides."""
    def __init__(self): self.p, self.z, self.f, self.n = [], [], [], {}
    def add(self, name, pt, top, foot=None):
        self.n.setdefault(name, []).append(len(self.p)); self.p.append((float(pt[0]), float(pt[1]))); self.z.append(top); self.f.append(foot); return self
    def pts(self, *names): return [self.p[i] for n in names for i in self.n[n]]
    def of(self, w, name, k=0): return w[self.n[name][k]]
    def all(self, w, name): return [w[i] for i in self.n[name]]


def enamel(p, x0, x1, z0, z1, y, mat, up=0.0, k=.99, seed=200, lod=FINE):
    """Enamelled field right behind green glass: the shader's painted "tube" (use 250), on which no lamp shines (room number above 191). It mirrors like the panes beside it.
    k: share of the light that comes back; up: height of this part above its floor when the part is only built here and set in place later."""
    a = min(np.linspace(-.99, .65, 165), key=lambda q: abs(.75 * np.sqrt(1 - q * q) + .65 * q - k)); v = 10 + a - up + p._floor
    p.emit([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2), (0, 2, 3)], [(0, -1, 0)] * 4, [(x0, v), (x1, v), (x1, v + .03), (x0, v + .03)], mat, tint=250, seed=seed, lod=lod, uv_done=True)


def _dice(room, floor, use, k=0):
    """The two dice of the shader (bInside in glass.glsl.ts) for cell k of a room: below the share of lit rooms of its use the lamps burn, below the share of blinds a blind hangs down."""
    s = lambda v: (v & 0xffffffff) - ((v & 0x80000000) << 1); h = s(room * 374761393 + round(floor * 2) * 2147483647) & 0xffffffff; h = s((h ^ (h >> 13)) * 1274126177) & 0xffffffff; n = (h ^ (h >> 16)) & 255
    F = np.float32; f = lambda v: F(v - np.floor(v))
    def g(x, y): X, Y = f(F(x) * F(.1031)), f(F(y) * F(.1031)); d = X * (X + F(2) * Y + F(66.66)) + F(33.33) * Y; return float(f((X + Y + F(2) * d) * (X + d)))
    return g(F(room) * F(1.7) + F(k) * F(13.1), F(use) * F(5.3) + F(2.1)), g(F(n) * F(1.3) + F(k), F(room) * F(3.1) + F(7))


def rooms(floor, i, *, lit=None, cells=(0,), use=0, blinds=.12):
    """Number of the i-th room on a floor behind whose cells no blind hangs. lit: (lowest, highest) die of the lamps, (0, .2) burns until late, (.7, 1) never; or how many of the cells burn until late.
    cells: numbers of the cells (4.2 m wide, 0 in the middle of the opening). use: 0 office, 1 classroom, 2 lab."""
    ok = []
    for r in range(256):
        D = [_dice(r, floor, use, k) for k in cells]
        if all(d[1] > blinds + .03 for d in D) and (lit is None or (sum(d[0] < .22 for d in D) == lit if isinstance(lit, int) else all(lit[0] <= d[0] <= lit[1] for d in D))): ok.append(r)
    return ok[(i * 7 + int(floor * 3)) % len(ok)]


class Glazing(Curtain):
    """Curtain wall whose transoms may have a colour of their own (hmat). panels: {(column, row): material} instead of glass. strong: {bar number: (width, out)} for thicker uprights,
    thin: the same for transoms (0 = none). In the middle stage every bar is one flat strip.
    In a run with thrift=True the middle stage is a flat picture too. paint: "plate" = a sheet in the colour of the frame with the glass on it; "group" = only the glass, because the
    caller lays one sheet and the uprights over the whole group of storeys (storeys()).
    bare: sides without a reveal (0 foot, 1 right, 2 head, 3 left) where the next opening begins; mtint: tint of the frame. mitre=(left, right): the window goes on round the
    corner of the house at that end: no reveal there, the glass stops where it meets the glass of the other wall. enamel=(up, k, room): the spandrel rows are enamelled fields behind the glass, see enamel().
    lift=(row, height, room): from this row on the lights belong to the next storey, whose floor lies `height` higher and whose room number is `room` more.
    flat=True: bars without cheeks, one strip each, for windows high above the ground.
    glass="glass_clear": one looks through it into a modelled inside: a single sheet per light with the tint `clear` (100 lets three quarters through), bars with backs, nothing in the far stage."""
    def __init__(self, *a, hmat=None, panels=None, strong=None, thin=None, paint="plate", stint=None, bare=(), mtint=None, mitre=(False, False), enamel=None, lift=None, clear=100, flat=False, **k):
        super().__init__(*a, **k); self.flat = flat; self.hmat, self.panels, self.strong, self.thin, self.paint, self.stint, self.mtint, self.mitre, self.en = hmat or self.mat, panels or {}, strong or {}, thin or {}, paint, stint, mtint, mitre, enamel; self.lift, self.clear = lift, clear if self.glass == "glass_clear" else None
        self.bare = set(bare) | ({3} if mitre[0] else set()) | ({1} if mitre[1] else set())

    def _sheet(self, p, x0, x1, z0, z1, y, lod): p.poly([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], "glass_clear", tint=self.clear, lod=lod)

    def _leaf(self, p, i, x0, x1, z0, z1, y):
        with p.at(tint=self.mtint) as r:
            if self.clear: r.panes = lambda X, Z, yb, m, **k: self._sheet(r, X[0], X[-1], Z[0], Z[-1], yb, FINE)
            try: self.doors[i].fine(r, x0, x1, z0, z1, y, self)
            finally: r.__dict__.pop("panes", None)

    def _on(self, p, j): return p.at(floor=self.lift[1], room=self.lift[2]) if self.lift and j >= self.lift[0] else nullcontext()

    def _bars(self):
        """Positions of the uprights and transoms; at a mitred end the last upright stands back by the depth of the glass."""
        a = self.w / 2; X, Z = _cuts(-a, a, self.cols), _cuts(0, self.h, self.rows); X = np.array(X, float); X[0] += self.depth * self.mitre[0]; X[-1] -= self.depth * self.mitre[1]; return X, Z

    def _rim(self, p, o, d, mat, lod, bottom=None, y0=0.0, foot=0.0):
        if not self.bare: return super()._rim(p, o, d, mat, lod, bottom, y0, foot)
        for i in range(4):
            if i in self.bare or lod == (1,) and i == 0: continue
            a, c, y = o[i], o[(i + 1) % 4], foot if i == 0 else y0; l, r = d * self.mitre[0], d * self.mitre[1]; e, g = {0: (l, -r), 2: (-r, l)}.get(i, (0, 0))
            p.quad((a[0], y, a[1]), (c[0], y, c[1]), (c[0] + g, d, c[1]), (a[0] + e, d, a[1]), bottom if bottom is not None and i == 0 else mat, lod=lod)

    def _paint_fill(self, p, l, y):
        a = self.w / 2; X, Z = _cuts(-a, a, self.cols), _cuts(0, self.h, self.rows); nx = len(X) - 1; q = lambda x0, x1, z0, z1, m, yy: p.quad((x0, yy, z0), (x1, yy, z0), (x1, yy, z1), (x0, yy, z1), m, lod=(l,))
        rows = [j for j in range(len(Z) - 1) if j not in self.spandrel]; runs = []
        for j in rows:
            if runs and runs[-1][1] == j - 1 and not (self.lift and j == self.lift[0]): runs[-1][1] = j
            else: runs.append([j, j])
        cols = {i for i in range(nx) if all((i, j) in self.panels for j in rows)}; plate = self.paint == "plate"
        if plate and (l == 1 or cols): q(-a, a, 0, self.h, self.mat if not cols else next(iter(self.panels.values())), y)
        for j in self.spandrel if plate or self.en else (): enamel(p, -a, a, Z[j], Z[j + 1], y - .02, self.glass, *self.en, lod=(l,)) if self.en else q(-a, a, Z[j], Z[j + 1], self.smat, y - .02)
        e = .04 if plate and l == 1 else 0; i = 0
        while i < nx:
            k = i
            if plate and i in cols: i += 1; continue
            while k + 1 < nx and not (plate and k + 1 in cols): k += 1
            for j, m in runs:
                with self._on(p, j): q(X[i] + e, X[k + 1] - e, Z[j] + (e if j == 0 else 0), Z[m + 1] - (e if m == len(Z) - 2 else 0), "glass_curtain" if self.clear else self.glass, y - (.03 if plate and (l == 1 or cols) else 0))
            i = k + 1

    def fill(self, p, mat):
        X, Z = self._bars(); x0, x1 = float(X[0]), float(X[-1]); d = self.depth; nx = len(X) - 1
        for j in range(len(Z) - 1):
            if self.en and j in self.spandrel: [enamel(p, x0, x1, Z[j], Z[j + 1], y, self.glass, *self.en, lod=(l,)) for l, y in ((0, d), (1, d), (2, 0))]; continue
            base = self.smat if j in self.spandrel else self.glass; kind = lambda i: "door" if j == 0 and i in self.doors else self.panels.get((i, j), base); i = 0
            while i < nx:
                k = i; m = kind(i)
                if m == "door":
                    self._leaf(p, i, X[i] + self.cap[0] / 2, X[i + 1] - self.cap[0] / 2, Z[j], Z[j + 1] - self.hcap[0] / 2, d); m = self.glass
                else:
                    while k + 1 < nx and kind(k + 1) == m: k += 1
                if m == "glass_clear": self._sheet(p, X[i], X[k + 1], Z[j], Z[j + 1], d, (1,) if kind(i) == "door" else MID); i = k + 1; continue
                with self._on(p, j):
                    if kind(i) != "door":
                        if m.startswith("glass"): p.panes(X[i:k + 2], Z[j:j + 2], d, m, lod=FINE, under=False)
                        else: p.quad((X[i], d, Z[j]), (X[k + 1], d, Z[j]), (X[k + 1], d, Z[j + 1]), (X[i], d, Z[j + 1]), m, tint=self.stint, lod=FINE)
                    for l, y in ((1, d), (2, 0)): p.quad((X[i], y, Z[j]), (X[k + 1], y, Z[j]), (X[k + 1], y, Z[j + 1]), (X[i], y, Z[j + 1]), m, lod=(l,))
                i = k + 1
        ds = sorted(i for i in self.doors)
        if ds: p.mark("door", (X[ds[0]] + X[ds[-1] + 1]) / 2, 0, Z[0], w=round(float(X[ds[-1] + 1] - X[ds[0]]), 2), glass=True)
        e = 0 if self.edge else 1
        for i in range(e, len(X) - e):
            w, o = self.strong.get(i, self.cap); x = np.clip(X[i], x0 + w / 2, x1 - w / 2)
            if w < .001: continue
            if self.flat: p.quad((x - w / 2, d - o, 0), (x + w / 2, d - o, 0), (x + w / 2, d - o, self.h), (x - w / 2, d - o, self.h), self.mat, tint=self.mtint, lod=FINE)
            else: p.box(x - w / 2, x + w / 2, d - o, d, 0, self.h, self.mat, skip="BTD" if o <= d else "B", tint=self.mtint, lod=FINE)
            if self.clear: p.quad((x + w / 2, d + .004, 0), (x - w / 2, d + .004, 0), (x - w / 2, d + .004, self.h), (x + w / 2, d + .004, self.h), self.mat, tint=self.mtint, lod=FINE)
            if w > .035: p.quad((x - w / 2, d - .05, 0), (x + w / 2, d - .05, 0), (x + w / 2, d - .05, self.h), (x - w / 2, d - .05, self.h), self.mat, tint=self.mtint, lod=(1,))
        for j in range(e, len(Z) - e):
            w, o = self.thin.get(j, self.hcap)
            if w < .001: continue
            z = np.clip(Z[j], w / 2 + .004, self.h - w / 2 - .004)
            if self.flat: p.quad((x0, d - o * .95, z - w / 2), (x1, d - o * .95, z - w / 2), (x1, d - o * .95, z + w / 2), (x0, d - o * .95, z + w / 2), self.hmat, tint=self.mtint, lod=FINE)
            else: p.box(x0, x1, d - o * .95, d, z - w / 2, z + w / 2, self.hmat, skip="BLR", tint=self.mtint, lod=FINE)
            if self.clear: p.quad((x1, d + .003, z - w / 2), (x0, d + .003, z - w / 2), (x0, d + .003, z + w / 2), (x1, d + .003, z + w / 2), self.hmat, tint=self.mtint, lod=FINE)
            if w > .045: p.quad((x0, d - .06, z - w / 2), (x1, d - .06, z - w / 2), (x1, d - .06, z + w / 2), (x0, d - .06, z + w / 2), self.hmat, tint=self.mtint, lod=(1,))


def joints(f, up=(), level=(), *, mat="paint_grey", w=.018, y=-.008, tint=None):
    """Open joints between large stone panels: hairlines on the wall that stop at the openings. up: (u, z0, z1), level: (z, u0, u1). Call it after the openings."""
    B = [(o["u"] - o["op"].w / 2 - .02, o["u"] + o["op"].w / 2 + .02, o["v"] - .02, o["v"] + o["op"].h + .02) for o in f.ops]
    def free(lo, hi, cut):
        for a, c in sorted(cut):
            if a > lo + .02: yield lo, min(a, hi)
            lo = max(lo, c)
            if lo >= hi: return
        yield lo, hi
    with f.on() as p:
        for u, z0, z1 in up:
            for a, c in free(z0, z1, [(q[2], q[3]) for q in B if q[0] < u < q[1]]):
                if c - a > .03: p.quad((u - w / 2, y, a), (u + w / 2, y, a), (u + w / 2, y, c), (u - w / 2, y, c), mat, tint=tint, lod=FINE)
        for z, u0, u1 in level:
            for a, c in free(u0, u1, [(q[0], q[1]) for q in B if q[2] < z < q[3]]):
                if c - a > .03: p.quad((a, y, z - w / 2), (c, y, z - w / 2), (c, y, z + w / 2), (a, y, z + w / 2), mat, tint=tint, lod=FINE)


def lid(p, ring, z, mat, down=False, lod=ALL, holes=(), tint=None):
    """Level plane over a plan polygon; down: seen from below."""
    r = ccw(ring); hs = [ccw(h) for h in holes]; up = lambda q: [(x, y, z) for x, y in q]
    if down: p.poly(up(r[::-1]), mat, holes=[up(h) for h in hs], lod=lod, tint=tint)
    else: p.poly(up(r), mat, holes=[up(h[::-1]) for h in hs], lod=lod, tint=tint)


def drape(b, ring, mat, *, up=None, dz=.04, step=1.0, hem=0.0, tint=None, lod=MID, walk=False, crown=None, rim=None, top=None, uv=1.0, sink=0.0):
    """Soil or paving of the model laid over the drawn ground, nowhere lower than up(x, y): where the ground of the campus sinks towards a terrace, or still shows what stood there before.
    ring: outline in local metres; hem: its edge goes on that far down; walk: people walk on it; crown: (height, slope), a bed is that much higher inside than at its edge, or than at the line rim; top(x, y): nowhere higher than that; uv: scale of the pattern, below 1 its stones are larger; sink: the sheet itself lies that much lower, as a bed for flags. Returns points and triangles of the floor."""
    from scipy.spatial import Delaunay
    if lod == MID: drape(b, ring, mat, up=up, dz=dz, step=3 * step, tint=tint, lod=(1,), crown=crown, rim=rim, top=top, uv=uv); lod = FINE      # the middle stage needs no fine net and no edge
    P = Polygon(ring).buffer(0); I_ = P.buffer(-.4 * step); x0, y0, x1, y1 = P.bounds; c = [tuple(q) for q in np.array(P.exterior.coords)[:-1]]; V = []
    for p, q in zip(c, c[1:] + c[:1]): n = max(1, int(np.ceil(np.hypot(q[0] - p[0], q[1] - p[1]) / step))); V += [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n)]
    V += [(x, y) for x in np.arange(x0 + step / 2, x1, step) for y in np.arange(y0 + step / 2, y1, step) if I_.contains(Point(x, y))]; V = np.array(V); T = Delaunay(V).simplices; m = V[T].mean(1); T = T[[P.contains(Point(q)) for q in m]]
    e1, e2 = V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]; s = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]; T = T[np.abs(s) > 1e-5]; s = s[np.abs(s) > 1e-5]; T[s < 0] = T[s < 0][:, ::-1]
    z = level(b, V[:, 0], V[:, 1]) + dz + (0 if crown is None else np.minimum(crown[0], crown[1] * np.array([(P.exterior if rim is None else LineString(rim)).distance(Point(q)) for q in V]))); z = z if up is None else np.maximum(z, [up(*q) for q in V]); z = z if top is None else np.minimum(z, [top(*q) for q in V]); W = np.c_[V, z]; n = np.cross(W[T[:, 1]] - W[T[:, 0]], W[T[:, 2]] - W[T[:, 0]]); N = np.zeros_like(W); [np.add.at(N, T[:, k], n) for k in range(3)]
    b.emit(W - [0, 0, sink], T, N / np.linalg.norm(N, axis=1)[:, None], V * uv, mat, tint, None, lod)
    if walk: b.collide(W, T)
    if hem:
        E = {}
        for t in T:
            for i in range(3): E[(int(t[i]), int(t[(i + 1) % 3]))] = 1
        for i, j in E:
            if (j, i) not in E: p, q = W[i], W[j]; b.quad((p[0], p[1], p[2] - hem), (q[0], q[1], q[2] - hem), tuple(q), tuple(p), mat, tint=tint, lod=lod)
    return W, T


_CUT = {}


def cut_floors(b, slug, r=.3):
    """(x, y) -> how low a floor of the model may lie there: the drawn ground ends round the floors that it found in the last export of the model, with an upright face up to them (tools/ground/bake.ts, risers), and where a new floor
    lies lower that face stands out of it. r: how far from a place its old floor counts. -inf away from these outlines, or without the record of the ground module; the next run of the ground takes the new floors."""
    if slug not in _CUT:
        import pickle, shapely; from scipy.spatial import cKDTree
        d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".cache", "ground"); a, c = os.path.join(d, "footprints.pkl"), os.path.join(d, "final.pkl"); _CUT[slug] = None
        if os.path.exists(a) and os.path.exists(c):
            P = np.asarray(pickle.load(open(a, "rb")).get(slug, {}).get("at", ()), float).reshape(-1, 3)
            if len(P): E = pickle.load(open(c, "rb"))["floors"].boundary; P = P[shapely.dwithin(shapely.points(P[:, :2]), E, .45)]
            if len(P): _CUT[slug] = cKDTree(P[:, :2]), P[:, 2]
    q = _CUT[slug]
    def low(x, y): k = q[0].query_ball_point(np.asarray(b.campus((x, y)), float)[:2], r) if q else (); return float(q[1][k].max()) + .004 if len(k) else -1e9
    return low


def bank(b, rim, rise=.35, lip=.03):
    """top= for a drape() whose edge `rim` has to lie on the ground as it is drawn: there `lip` above it, and from there inwards no steeper than `rise`. (The ground module lets the ground down under the floors of a model and a little way round them:
    a sheet on the measured height would stand clear of the lawn there.)"""
    L = LineString(rim)
    def top(x, y): q = Point(x, y); r = L.interpolate(L.project(q)); return max(float(b.ground(x, y)) + min(lip, .02), float(b.ground(r.x, r.y)) + lip + rise * L.distance(q))
    return top


def surface(*parts):
    """Height function of floors given as (points, triangles): the highest of them over a point, NaN beside them."""
    A, B, C = (np.vstack([np.asarray(V, float)[np.asarray(T)[:, k]] for V, T in parts]) for k in range(3)); u, v = B - A, C - A; den = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]; ok = np.abs(den) > 1e-9; A, u, v, den = A[ok], u[ok], v[ok], den[ok]
    def z(x, y):
        p, q = x - A[:, 0], y - A[:, 1]; s = (p * v[:, 1] - q * v[:, 0]) / den; t = (u[:, 0] * q - u[:, 1] * p) / den; k = (s > -1e-3) & (t > -1e-3) & (s + t < 1.001)
        return float((A[k, 2] + s[k] * u[k, 2] + t[k] * v[k, 2]).max()) if k.any() else float("nan")
    return z


def flagstones(b, area, z, mat, size=.60, *, gap=.004, lift=.004, tints=(70, 90, 110, 130, 150), lod=FINE):
    """Square flags in straight rows, one by one, each in its own shade, over the part `area` (shapely) of a floor on the height z(x, y). What lies under them shows as the joints (gap on each side); from afar, where a joint is thinner than a pixel, the shades still show the rows."""
    x0, y0, x1, y1 = area.bounds; from shapely.geometry import box; from shapely.prepared import prep; A = prep(area); rng = np.random.default_rng(7)
    for i in range(int(np.floor(x0 / size)), int(np.ceil(x1 / size))):
        for j in range(int(np.floor(y0 / size)), int(np.ceil(y1 / size))):
            o = np.array([i, j]) * size; c = box(*(o + gap), *(o + size - gap)); t = int(tints[rng.integers(len(tints))]); at = np.array([.3, 17 * rng.random()]) - o
            if not A.intersects(c): continue
            c = c if A.contains(c) else c.intersection(area)
            for q in getattr(c, "geoms", [c]):
                if q.geom_type != "Polygon" or q.area < 4e-3: continue
                r = [tuple(p) for p in np.array(q.exterior.coords)[:-1]]; r = r if q.exterior.is_ccw else r[::-1]; b.poly([(*p, z(*p) + lift) for p in r], mat, uv=np.array(r) + at, tint=t, lod=lod)


def course(b, line, w, mat, z, *, size=.60, gap=.004, lift=.005, tints=(0, 8, 16, 24, 32), cut=None):
    """A row of flags along a line, on its left, one by one; cut: what stands in the way (shapely; a corner inside a column would be baked black). Returns the area under them."""
    from shapely.ops import unary_union
    q = np.array(line, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; out = []; rng = np.random.default_rng(11)
    for lod, k, up, g in ((FINE, 1, lift, gap), ((1,), 3, 4 * lift, 0)):
        n = max(1, int(round(s[-1] / (size * k)))); t = np.linspace(0, s[-1], n + 1); C = np.c_[np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])]; d = np.gradient(C, axis=0); d /= np.hypot(*d.T)[:, None]; l = np.c_[-d[:, 1], d[:, 0]] * w
        for i in range(n):
            e = (C[i + 1] - C[i]) * g * n / s[-1]; f = l[i] * g / w; r = [C[i] + e + f, C[i + 1] - e + f, C[i + 1] - e + l[i + 1] - f, C[i] + e + l[i] - f]; shade = int(tints[rng.integers(len(tints))])
            if lod == FINE and cut is not None and Polygon(r).intersects(cut):
                for g_ in getattr(Polygon(r).difference(cut), "geoms", [Polygon(r).difference(cut)]):
                    if g_.geom_type == "Polygon" and g_.area > 4e-3: m = [tuple(p) for p in np.array(g_.exterior.coords)[:-1]]; m = m if g_.exterior.is_ccw else m[::-1]; u = d[i] / np.hypot(*d[i]); b.poly([(*p, z(*p) + up) for p in m], mat, uv=np.array([((p - C[i]) @ u + t[i], (p - C[i]) @ (-u[1], u[0])) for p in np.array(m)]), tint=shade, lod=lod)
            else: b.quad(*[(*p, z(*p) + up) for p in r], mat, uv=np.array([(t[i], 0), (t[i + 1], 0), (t[i + 1], w), (t[i], w)]), tint=shade, lod=lod)
            if lod == FINE: out.append(Polygon([C[i], C[i + 1], C[i + 1] + l[i + 1], C[i] + l[i]]))
    return unary_union(out)


def strip(b, line, w, mat, z, *, lift=.008, step=.5, off=0.0, tint=None, uv=1.0):
    """A course of stone let into a paving: a flat band of width w along a line (off: its middle lies that far to the right of it), laid on the height z(x, y)."""
    for k, up, lod in ((1, lift, FINE), (3, 2.5 * lift, (1,))):
        q = [np.array(p, float) for p in line]; s = np.r_[0, np.cumsum([np.hypot(*(d - c)) for c, d in zip(q, q[1:])])]; t = np.unique(np.concatenate([np.linspace(c, d, max(2, int(np.ceil((d - c) / (k * step))) + 1)) for c, d in zip(s, s[1:])]).round(4)); q = np.array(q); C = np.c_[np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])]
        d = np.gradient(C, axis=0); d /= np.hypot(*d.T)[:, None]; n = np.c_[d[:, 1], -d[:, 0]]; P = [[(*(c + e * v), z(*(c + e * v)) + up) for v in (off - w / 2, off, off + w / 2)] for c, e in zip(C, n)]
        for i in range(len(P) - 1):
            for j in (0, 1): b.quad(P[i][j + 1], P[i + 1][j + 1], P[i + 1][j], P[i][j], mat, uv=np.array([(t[i], (j + 1) * w / 2), (t[i + 1], (j + 1) * w / 2), (t[i + 1], j * w / 2), (t[i], j * w / 2)]) * uv, tint=tint, lod=lod)


def simple(ring, tol): """The ring with fewer points."""; return [tuple(q) for q in np.array(Polygon(ring).simplify(tol).exterior.coords)[:-1]]


def words(p, text, h, mat, *, x=0.0, z=0.0, y=-.004, width=None, tol=.035, align="center", font="STIXGeneral", weight="normal", tracking=0.0, lod=FINE, tint=None):
    """p.letters() for small cut letters: the outlines keep only what is wider than tol of the capital height, which takes half the triangles."""
    G, (b0, b1), cap = _glyphs(text, font, weight, tracking); k = h / cap; kx = k if width is None else width / (b1 - b0); x0 = {"center": -(b0 + b1) / 2 * kx, "left": -b0 * kx, "right": -b1 * kx}[align]
    for g in G:
        g = g.simplify(cap * tol)
        for q in getattr(g, "geoms", [g]):
            if q.is_empty: continue
            rs = [np.array(ccw(list(q.exterior.coords)[:-1]))] + [np.array(ccw(list(i.coords)[:-1])[::-1]) for i in q.interiors]; rs = [r * [kx, k] + [x0 + x, z] for r in rs]; V = np.vstack(rs); p.emit(np.c_[V[:, 0], np.full(len(V), y), V[:, 1]], earcut2(rs), np.broadcast_to([0, -1.0, 0], (len(V), 3)), V, mat, tint=tint, lod=lod)


def round_post(b, x, y, z0, z1, r, mat, n=(18, 9, 4), collar=None, collide=True, lod=ALL, tint=None, joints=(), seam=None):
    """Round steel column. collar: (z, dr): the casing below z is thicker by dr. joints: heights of the joints of the casing; seam: angle of its upright joint."""
    plain = Profile(r, z0).to(r, z1); pr = plain if collar is None else Profile(r + collar[1], z0).to(r + collar[1], collar[0]).to(r, collar[0]).to(r, z1); q = b.at(x, y, 0) if tint is None else b.at(x, y, 0, tint=tint)
    with q as p:
        p.revolve(pr, mat, n=(n[0], 0, 0), caps=False, lod=FINE); p.revolve(plain, mat, n=(0, *n[1:]), caps=False, lod=COARSE if n[2] else (1,))
        for z in joints: e = r + (collar[1] if collar and z < collar[0] else 0) + .004; p.revolve(Profile(e, z - .008).to(e, z + .008), "metal_panel_dark", n=(n[0], 0, 0), caps=False, lod=FINE)
        if seam is not None:
            for a, c, e in ((z0, collar[0], r + collar[1] + .004), (collar[0], z1, r + .004)) if collar else ((z0, z1, r + .004),): t = np.radians(seam); u = np.array([np.cos(t), np.sin(t)]) * e; v = np.array([-np.sin(t), np.cos(t)]) * .007; p.quad((*(u - v), a), (*(u + v), a), (*(u + v), c), (*(u - v), c), "metal_panel_dark", lod=FINE)
        if collide: p.collide_box(-r * .85, r * .85, -r * .85, r * .85, z0, min(z1, z0 + 3.0))


_RAW = []


def level(b, x, y):
    """Height of the ground as measured and ordered (`raw` of tools/ground/heights.py), before it was let down under the floors of the models: what a paving of the model has to meet.
    The drawn ground, where there is no such file or where both differ by a storey."""
    X, Y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)); g = np.atleast_1d(b.ground(X, Y))
    if not _RAW: f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".cache", "ground", "heights.npz"); _RAW.append(np.load(f)["raw"].astype(float) if os.path.exists(f) else None)
    if _RAW[0] is not None:
        H = _RAW[0]; p = b.campus(np.c_[X, Y]); u, v = p[:, 0] + 620, 960 - p[:, 1]; i, j = np.clip(v.astype(int), 0, H.shape[0] - 2), np.clip(u.astype(int), 0, H.shape[1] - 2); u, v = u - j, v - i
        r = (H[i, j] * (1 - u) + H[i, j + 1] * u) * (1 - v) + (H[i + 1, j] * (1 - u) + H[i + 1, j + 1] * u) * v; g = np.where((r > g) & (r < g + .9), r, g)
    return float(g[0]) if np.ndim(x) == 0 else g


def skirt(b, line, z, mat, down=.8):
    """Edge of a paved floor, upright into the ground: nobody looks through the joint. (A sloping edge counts as a floor for tools/ground/footprints.py, and the ground sinks under it.)
    The outside lies on the right of the line. z: height or one per point."""
    q = np.array(line, float)[:, :2]; z = np.broadcast_to(z, len(q))
    for i in range(len(q) - 1): b.quad((*q[i], z[i] - down), (*q[i + 1], z[i + 1] - down), (*q[i + 1], z[i + 1]), (*q[i], z[i]), mat, lod=MID)


def pictures(f, u0, u1, zs, glass, *, use="office", back=None, y=-.14):
    """Far stage by hand: one sheet of glass per storey on a closed wall. zs: (foot, head) of the glass of every storey; back: colour of a sheet behind them from the lowest to the highest."""
    q = lambda p, z0, z1, yy, m: p.quad((u0, yy, z0), (u1, yy, z0), (u1, yy, z1), (u0, yy, z1), m, lod=FAR)
    with f.on() as p:
        if back: q(p, zs[0][0], zs[-1][1], y / 2, back)
        for k, (a, c) in enumerate(zs):
            with p.at(room=(f.i * 37 + k * 91 + int(u0 * 10)) % 251, use=use, floor=a - .9) as g: q(g, a, c, y, glass)


def landing(b, x, y, rot, w, z, mat, deep=1.6, slope=1.4, z1=None, side=1.0, tint=None):
    """Level landing before a door, then a gentle slope down to the drawn ground. rot: direction of the wall (its outside at the right)."""
    with b.at(x, y, 0, rot=rot) as p:
        h = w / 2; c, s_ = np.cos(np.radians(rot)), np.sin(np.radians(rot)); e = -deep - slope
        V = [(-h, 0, z), (-h, -deep, z), (h, -deep, z), (h, 0, z)]; p.quad(*V, mat, tint=tint, lod=MID); p.collide_quad(*V)
    if z1 is not None: side = .3
    W = lambda u, v: (x + u * c - v * s_, y + u * s_ + v * c); ring = [W(*q) for q in ((-h - side, -.02), (-h, -.02), (-h, -deep), (h, -deep), (h, -.02), (h + side, -.02), (h + side, e), (-h - side, e))]; flat = Polygon([W(*q) for q in ((-h, .5), (-h, -deep), (h, -deep), (h, .5))])
    drape(b, ring, mat, up=lambda X, Y: z - .06 * flat.distance(Point(X, Y)), dz=.012, step=.7, hem=.6, tint=tint, walk=True)


def _tones():
    """Seeds 0 to 255 from the darkest to the palest leaf: emHash12 of globals.ts, which gives every seed of the material leaf_green its tone (table.ts, grid "leaf")."""
    f = lambda x: x - np.floor(x); s = np.arange(256) / 255 * 91.7; q = f(s * .1031); d = q * (q + 33.33) * 3; q = q + d; h = f((q + q) * q); return np.argsort(h + (f(h * 41.3) - .5) * .12)


TONES = _tones()


def leafage(p, S, N, size, seed, tone=(84, 26), w=.34, hang=.75, mat="leaf_green"):
    """Single leaves, one triangle each, on points S of a surface with normals N: they hang like shingles, tips down and a little out."""
    g = np.random.default_rng(seed); n = len(S); up = np.array([0, 0, 1.0]); d = N * .40 + g.normal(size=(n, 3)) * .50 - up * hang; d /= np.linalg.norm(d, axis=1)[:, None]; s = np.cross(d, N); s /= np.linalg.norm(s, axis=1)[:, None] + 1e-9; l = g.uniform(*size, n)[:, None]
    o = S + N * g.uniform(.0, .08, n)[:, None] + up * l * .4; W = l * w * g.uniform(.8, 1.2, (n, 1)); P = np.stack([o + s * W, o - s * W + d * l * .15, o + d * l], 1); q = np.einsum("ij,ij->i", np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), N) < 0; P[q] = P[q][:, (1, 0, 2)]
    v = N + up * .5 + d * .25 + s * g.normal(size=(n, 1)) * .35; tone_ = np.broadcast_to(tone[0], n) if np.ndim(tone[0]) else np.full(n, float(tone[0])); C = np.clip(tone_ + g.normal(size=n) * tone[1] + 30 * (g.uniform(size=n) > .86), 4, 251); C = np.repeat(TONES[C.astype(int)], 3)
    p.emit(P.reshape(-1, 3), np.arange(3 * n).reshape(-1, 3), np.repeat(v, 3, 0), P.reshape(-1, 3) @ np.array([[1, 0], [1, 0], [0, 1.0]]), mat, None, C, FINE)


def facets(p, G, seed, tone=(10, 12), tint=0, lod=FINE):
    """A grid of points as single facets of uneven brightness: the dark inside of a bush."""
    g = np.random.default_rng(seed); a, c = G.shape[:2]; Q = np.stack([G[:-1, :-1], G[1:, :-1], G[1:, 1:], G[:-1, 1:]], 2).reshape(-1, 4, 3); T = np.where((g.uniform(size=len(Q)) > .5)[:, None, None], Q[:, [0, 1, 2, 0, 2, 3]], Q[:, [0, 1, 3, 1, 2, 3]]).reshape(-1, 3, 3)
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); k = np.linalg.norm(N, axis=1) > 1e-6; T, N = T[k], N[k]; N /= np.linalg.norm(N, axis=1)[:, None]; C = TONES[np.clip(g.normal(*tone, len(T)), 0, 200).astype(int)]; V = T.reshape(-1, 3); p.emit(V, np.arange(len(V)).reshape(-1, 3), np.repeat(N, 3, 0), V @ np.array([[1, 0], [1, 0], [0, 1.0]]), "leaf_green", tint, np.repeat(C, 3), lod)


def green(p, G, seed, dens=28, size=(.09, .16), tone=(84, 32), lod=ALL, bare=None, **k):
    """Foliage over a grid of points G[i, j] (i to the right, j up, seen from outside): the grid itself, dark, and leaves in front of it. bare(points) -> True where no leaf grows."""
    G = np.asarray(G, float); a, c = G.shape[:2]; g = np.random.default_rng(seed); e1, e2 = np.diff(G, axis=0)[:, :-1], np.diff(G, axis=1)[:-1]; A = np.linalg.norm(np.cross(e1, e2), axis=2); n = int(A.sum() * dens * 2); q = g.choice(A.size, n, p=A.ravel() / A.sum()); i, j = np.unravel_index(q, A.shape)
    if FINE[0] in lod: facets(p, G, seed + 1)
    p.grid(G, "leaf_green", tint=60, seed=int(TONES[int(np.clip(tone[0] * .8 if np.ndim(tone[0]) == 0 else 70, 4, 250))]), lod=tuple(v for v in lod if v))
    x, y = g.uniform(size=(2, n, 1)); S = G[i, j] + e1[i, j] * x + e2[i, j] * y; N = np.cross(e1[i, j], e2[i, j]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
    if bare is not None: m = ~bare(S); S, N = S[m], N[m]
    leafage(p, S, N, size, seed, tone, **k)


def shrub(p, x, y, z, r, h, seed, n=9, **k):
    """Loose bush."""
    g = np.random.default_rng(seed); a = np.linspace(0, 2 * np.pi, n + 1); R = np.r_[g.uniform(.82, 1.15, n)]; R = np.r_[R, R[0]]; T = [(.62, 0), (1.0, .42), (.86, .80), (.30, 1.0), (.02, .97)]; G = np.zeros((n + 1, len(T), 3))
    for j, (t, u) in enumerate(T): G[:, j] = np.c_[x + r * R * t * np.cos(a), y + r * R * t * np.sin(a), np.full(n + 1, z + h * u) + (np.r_[g.normal(size=n), 0] * .05 * (0 < j < 4))]
    G[-1] = G[0]; green(p, G, seed + 1, hang=.2, **k)


def bush(p, x, y, z, r, h, seed, *, dens=115, size=(.075, .135), tone=(74, 30), lod=MID, m=11):
    """Evergreen bush for a place where people walk past it: a dark body that hardly shows, many small leaves that stand out of it on all sides, several rounded heads instead of one ball."""
    g = np.random.default_rng(seed); a = np.linspace(0, 2 * np.pi, m + 1); T = np.array([(.60, .0), (.92, .16), (1.0, .40), (.93, .64), (.70, .86), (.36, .98), (.03, 1.0)]); k = int(g.integers(3, 5)); ph, am = g.uniform(0, 2 * np.pi, 2), g.uniform(.07, .13, 2)
    lobe = 1 + am[0] * np.cos(k * a + ph[0]) + am[1] * .7 * np.cos((k + 2) * a + ph[1]); G = np.zeros((m + 1, len(T), 3)); top = z + h * (1 + .10 * np.cos(2 * a + ph[1])); c = np.array([x, y, z + .42 * h])
    for j, (t, u) in enumerate(T): q = r * t * lobe; G[:, j] = np.c_[x + q * np.cos(a), y + q * np.sin(a), z + (top - z) * u - .05 * h * (1 - np.cos(k * a + ph[0])) * (.3 < u < .99)]
    I = c + (G - c) * .92; I[:, 0, 2] = z - .05; I[:, -1] = I[:, -1].mean(0); facets(p, I, seed + 1); p.grid(G, "leaf_green", tint=60, seed=int(TONES[int(np.clip(tone[0] * .8, 4, 250))]), lod=tuple(v for v in lod if v))
    e1, e2 = np.diff(G, axis=0)[:, :-1], np.diff(G, axis=1)[:-1]; A = np.linalg.norm(np.cross(e1, e2), axis=2); n = int(A.sum() * dens * 2); q = g.choice(A.size, n, p=A.ravel() / A.sum()); i, j = np.unravel_index(q, A.shape); s, t = g.uniform(size=(2, n, 1)); S = G[i, j] + e1[i, j] * s + e2[i, j] * t; N = S - c; N /= np.linalg.norm(N, axis=1)[:, None]
    up = np.array([0, 0, 1.0]); d = N * .75 + up * .30 + g.normal(size=(n, 3)) * .50; d /= np.linalg.norm(d, axis=1)[:, None]; w = np.cross(d, N + g.normal(size=(n, 3)) * .4); w /= np.linalg.norm(w, axis=1)[:, None] + 1e-9; l = g.uniform(*size, n)[:, None]; o = S - N * g.uniform(.02, .10, n)[:, None]; W = l * .30 * g.uniform(.8, 1.2, (n, 1))
    P = np.stack([o + w * W, o - w * W + d * l * .1, o + d * l], 1); f = np.einsum("ij,ij->i", np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), N) < 0; P[f] = P[f][:, (1, 0, 2)]; v = N + up * .35 + g.normal(size=(n, 3)) * .22
    C = np.clip(tone[0] + g.normal(size=n) * tone[1] + 26 * (S[:, 2] - z) / h - 13, 4, 251); p.emit(P.reshape(-1, 3), np.arange(3 * n).reshape(-1, 3), np.repeat(v, 3, 0), P.reshape(-1, 3) @ np.array([[1, 0], [1, 0], [0, 1.0]]), "leaf_green", None, np.repeat(TONES[C.astype(int)], 3), FINE)


def vine(p, u0, u1, z0, z1, seed, dens=150, size=(.085, .16), rag=(.45, .16, .22), deep=.20, tone=(135, 48), w=.34):
    """Creeper on a wall (its plane is y = 0, outside at -y): a ragged dark bed close to the stone and single leaves in front of it, thicker in some places than in others.
    rag: how far the lower edge, the upper edge and the two sides wander."""
    g = np.random.default_rng(seed); ph = g.uniform(0, 6.28, (6, 3)); fr = g.uniform(.8, 1.25, (6, 3)) * np.array([1.1, 2.9, 6.3]); am = np.array([.55, .30, .15]); wv = lambda k, t: (np.sin(np.multiply.outer(np.asarray(t, float), fr[k]) + ph[k]) * am).sum(-1)
    lo, hi = lambda u: z0 + rag[0] * (.5 + .9 * wv(0, u * 1.6)), lambda u: z1 + rag[1] * wv(1, u * 1.3); L0, R0 = lambda z: u0 + rag[2] * (.5 + .8 * wv(2, z)), lambda z: u1 - rag[2] * (.5 + .8 * wv(3, z)); lim = lambda u, z: np.minimum.reduce([z - lo(u), hi(u) - z, u - L0(z), R0(z) - u])      # distance to the edge, > 0 inside
    fat = lambda u, z: np.clip(.5 + .5 * wv(4, u) + .35 * wv(5, z), 0, 1) * np.clip(lim(u, z) / .45, .15, 1)
    for lod, st, nz in ((FINE, .36, 5), ((1,), .75, 2)):                          # the bed: columns between the lower and the upper edge, the first and the last pulled in by the sides
        n = max(3, round((u1 - u0) / st)); G = np.zeros((n + 1, nz + 1, 3)); t = np.linspace(0, 1, nz + 1)
        for i, a in enumerate(np.linspace(0, 1, n + 1)): zz = np.linspace(z0 + rag[0] * .62 + (lo(u0 + a * (u1 - u0)) - z0) * .45 + g.uniform(-.06, .06), hi(u0 + a * (u1 - u0)) - .03, nz + 1); uu = L0(zz) + .11 + (R0(zz) - L0(zz) - .22) * a; G[i] = np.c_[uu + (g.uniform(-.09, .09, nz + 1) if 0 < i < n and lod == FINE else 0), -(.025 + .5 * deep * fat(uu, zz)), zz + (g.uniform(-.09, .09, nz + 1) if lod == FINE else 0) * np.sin(np.pi * t)]
        if lod == FINE: facets(p, G, seed + 3)
        else: p.grid(G, "leaf_green", tint=60, seed=50, lod=lod)
    p.quad((u0 + .1, -.06, z0 + rag[0] * .5), (u1 - .1, -.06, z0 + rag[0] * .5), (u1 - .1, -.06, z1), (u0 + .1, -.06, z1), "leaf_green", tint=60, seed=50, lod=FAR)
    n = int((u1 - u0) * (z1 - z0) * dens * 1.12); u, z = g.uniform(u0 - .05, u1 + .05, n), g.uniform(z0, z1 + rag[1], n); L = lim(u, z); k = (L > -.12) & (g.uniform(size=n) < np.clip(.45 + L / .30, 0, 1)); u, z = u[k], z[k]; e = .05; F = fat(u, z); r = g.uniform(.35, 1, len(u))
    N = np.c_[-(fat(u + e, z) - F) / e * deep, -np.ones(len(u)), -(fat(u, z + e) - F) / e * deep + .25]; N /= np.linalg.norm(N, axis=1)[:, None]; T = tone[0] + 44 * (r - .7) + 30 * (F - .5) + 16 * wv(5, u * 2.1 + z * 1.3); leafage(p, np.c_[u, -(.04 + deep * F * r), z], N, size, seed + 1, (T, tone[1]), w)


def hedge(p, front, back, z0, h, seed, step=.6, dens=26, ends=(True, True), **k):
    """Clipped evergreen hedge between two lines on the ground (its front on the right of `front`)."""
    g = np.random.default_rng(seed); n = max(2, int(length(front) / step)); F, B = np.array(resample(front, n)), np.array(resample(back, n)); T = [(0, 0), (.03, .45), (.10, .88), (.30, 1.0), (.75, .98), (1, .80)]; G = np.zeros((n + 1, len(T), 3))
    for j, (t, u) in enumerate(T): G[:, j, :2] = F + (B - F) * np.clip(t + g.normal(size=(n + 1, 1)) * (.035 if j else 0), 0, 1); G[:, j, 2] = z0 + h * u + g.normal(size=n + 1) * (.035 if j else 0)
    green(p, G, seed, dens, **k)
    for i, on in ((0, ends[0]), (n, ends[1])):
        if on: q = [tuple(v) for v in G[i]] + [(*B[i], z0)]; p.poly(q[::-1] if i == 0 else q, "leaf_green", tint=60, lod=ALL)


def bed(b, path, top, *, hedge_h=0.0, seed=1, wall="granite_ashlar", cap="concrete_smooth", foot=.35, ends=(True, True)):
    """Planter against a house: path = its outer edge (outside on the right) from wall to wall. A low wall of split stone with a cap, soil, and a hedge."""
    q = np.array(path, float); g = min(float(b.ground(*v)) for v in q) - foot; b.sweep([tuple(v) for v in q], Profile(0, g).to(0, top - .07), wall, lod=ALL, caps=False, tol=(0, .05, .3)); b.sweep([tuple(v) for v in q], Profile(0, top - .07).to(.03, top - .07).to(.03, top).to(-.30, top).to(-.30, top - .14), cap, lod=ALL, tol=(0, .02, .3)); lid(b, [tuple(v) for v in q], top - .10, "mulch_pine", lod=MID)
    for a, c in zip(q, q[1:]): b.collide([(*a, g), (*c, g), (*c, top + hedge_h * .8), (*a, top + hedge_h * .8)], [(0, 1, 2), (0, 2, 3)])
    if hedge_h: hedge(b, shift(q[1:-1], .36), shift(q[1:-1], np.hypot(*(q[1] - q[0])) - .10), top - .12, hedge_h, seed)
