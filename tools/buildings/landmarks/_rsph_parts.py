"""Parts shared by the three houses of the Rollins School of Public Health (centre_claudia_rollins.py, centre_grace_rollins.py, centre_randall_rollins.py)."""
import numpy as np
from shapely.geometry import LineString, Polygon
from kit import *
from kit.mesh import earcut2, prism_mesh, unit
from kit.openings import _cuts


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


class Glazing(Curtain):
    """Curtain wall whose transoms may have a colour of their own (hmat). panels: {(column, row): material} instead of glass. strong: {bar number: (width, out)} for thicker uprights,
    thin: the same for transoms (0 = none). In the middle stage every bar is one flat strip.
    In a run with thrift=True the middle stage is a flat picture too. paint: "plate" = a sheet in the colour of the frame with the glass on it; "group" = only the glass, because the
    caller lays one sheet and the uprights over the whole group of storeys (storeys()).
    bare: sides without a reveal (0 foot, 1 right, 2 head, 3 left) where the next opening begins; mtint: tint of the frame."""
    def __init__(self, *a, hmat=None, panels=None, strong=None, thin=None, paint="plate", stint=None, bare=(), mtint=None, **k):
        super().__init__(*a, **k); self.hmat, self.panels, self.strong, self.thin, self.paint, self.stint, self.bare, self.mtint = hmat or self.mat, panels or {}, strong or {}, thin or {}, paint, stint, bare, mtint

    def _rim(self, p, o, d, mat, lod, bottom=None, y0=0.0, foot=0.0):
        if not self.bare: return super()._rim(p, o, d, mat, lod, bottom, y0, foot)
        for i in range(4):
            a, c, y = o[i], o[(i + 1) % 4], foot if i == 0 else y0
            if i not in self.bare: p.quad((a[0], y, a[1]), (c[0], y, c[1]), (c[0], d, c[1]), (a[0], d, a[1]), bottom if bottom is not None and i == 0 else mat, lod=lod)

    def _paint_fill(self, p, l, y):
        a = self.w / 2; X, Z = _cuts(-a, a, self.cols), _cuts(0, self.h, self.rows); nx = len(X) - 1; q = lambda x0, x1, z0, z1, m, yy: p.quad((x0, yy, z0), (x1, yy, z0), (x1, yy, z1), (x0, yy, z1), m, lod=(l,))
        rows = [j for j in range(len(Z) - 1) if j not in self.spandrel]; runs = []
        for j in rows:
            if runs and runs[-1][1] == j - 1: runs[-1][1] = j
            else: runs.append([j, j])
        cols = {i for i in range(nx) if all((i, j) in self.panels for j in rows)}; plate = self.paint == "plate"
        if plate and (l == 1 or cols): q(-a, a, 0, self.h, self.mat if not cols else next(iter(self.panels.values())), y)
        for j in self.spandrel if plate else (): q(-a, a, Z[j], Z[j + 1], self.smat, y - .02)
        e = .04 if plate and l == 1 else 0; i = 0
        while i < nx:
            k = i
            if plate and i in cols: i += 1; continue
            while k + 1 < nx and not (plate and k + 1 in cols): k += 1
            for j, m in runs: q(X[i] + e, X[k + 1] - e, Z[j] + (e if j == 0 else 0), Z[m + 1] - (e if m == len(Z) - 2 else 0), self.glass, y - (.03 if plate and (l == 1 or cols) else 0))
            i = k + 1

    def fill(self, p, mat):
        a = self.w / 2; X, Z = _cuts(-a, a, self.cols), _cuts(0, self.h, self.rows); d = self.depth; nx = len(X) - 1
        for j in range(len(Z) - 1):
            base = self.smat if j in self.spandrel else self.glass; kind = lambda i: "door" if j == 0 and i in self.doors else self.panels.get((i, j), base); i = 0
            while i < nx:
                k = i; m = kind(i)
                if m == "door":
                    self.doors[i].fine(p, X[i] + self.cap[0] / 2, X[i + 1] - self.cap[0] / 2, Z[j], Z[j + 1] - self.hcap[0] / 2, d, self); m = self.glass
                else:
                    while k + 1 < nx and kind(k + 1) == m: k += 1
                    if m.startswith("glass"): p.panes(X[i:k + 2], Z[j:j + 2], d, m, lod=FINE, under=False)
                    else: p.quad((X[i], d, Z[j]), (X[k + 1], d, Z[j]), (X[k + 1], d, Z[j + 1]), (X[i], d, Z[j + 1]), m, tint=self.stint, lod=FINE)
                for l, y in ((1, d), (2, 0)): p.quad((X[i], y, Z[j]), (X[k + 1], y, Z[j]), (X[k + 1], y, Z[j + 1]), (X[i], y, Z[j + 1]), m, lod=(l,))
                i = k + 1
        ds = sorted(i for i in self.doors)
        if ds: p.mark("door", (X[ds[0]] + X[ds[-1] + 1]) / 2, 0, Z[0], w=round(float(X[ds[-1] + 1] - X[ds[0]]), 2), glass=True)
        e = 0 if self.edge else 1
        for i in range(e, len(X) - e):
            w, o = self.strong.get(i, self.cap); x = np.clip(X[i], -a + w / 2, a - w / 2)
            if w < .001: continue
            p.box(x - w / 2, x + w / 2, d - o, d, 0, self.h, self.mat, skip="BTD" if o <= d else "B", tint=self.mtint, lod=FINE)
            if w > .035: p.quad((x - w / 2, d - .05, 0), (x + w / 2, d - .05, 0), (x + w / 2, d - .05, self.h), (x - w / 2, d - .05, self.h), self.mat, tint=self.mtint, lod=(1,))
        for j in range(e, len(Z) - e):
            w, o = self.thin.get(j, self.hcap)
            if w < .001: continue
            z = np.clip(Z[j], w / 2 + .004, self.h - w / 2 - .004); p.box(-a, a, d - o * .95, d, z - w / 2, z + w / 2, self.hmat, skip="BLR", tint=self.mtint, lod=FINE)
            if w > .045: p.quad((-a, d - .06, z - w / 2), (a, d - .06, z - w / 2), (a, d - .06, z + w / 2), (-a, d - .06, z + w / 2), self.hmat, tint=self.mtint, lod=(1,))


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


def simple(ring, tol): """The ring with fewer points."""; return [tuple(q) for q in np.array(Polygon(ring).simplify(tol).exterior.coords)[:-1]]


def round_post(b, x, y, z0, z1, r, mat, n=(18, 9, 4), collar=None, collide=True, lod=ALL, tint=None, joints=(), seam=None):
    """Round steel column. collar: (z, dr): the casing below z is thicker by dr. joints: heights of the joints of the casing; seam: angle of its upright joint."""
    plain = Profile(r, z0).to(r, z1); pr = plain if collar is None else Profile(r + collar[1], z0).to(r + collar[1], collar[0]).to(r, collar[0]).to(r, z1); q = b.at(x, y, 0) if tint is None else b.at(x, y, 0, tint=tint)
    with q as p:
        p.revolve(pr, mat, n=(n[0], 0, 0), caps=False, lod=FINE); p.revolve(plain, mat, n=(0, *n[1:]), caps=False, lod=COARSE if n[2] else (1,))
        for z in joints: e = r + (collar[1] if collar and z < collar[0] else 0) + .004; p.revolve(Profile(e, z - .008).to(e, z + .008), "metal_panel_dark", n=(n[0], 0, 0), caps=False, lod=FINE)
        if seam is not None:
            for a, c, e in ((z0, collar[0], r + collar[1] + .004), (collar[0], z1, r + .004)) if collar else ((z0, z1, r + .004),): t = np.radians(seam); u = np.array([np.cos(t), np.sin(t)]) * e; v = np.array([-np.sin(t), np.cos(t)]) * .007; p.quad((*(u - v), a), (*(u + v), a), (*(u + v), c), (*(u - v), c), "metal_panel_dark", lod=FINE)
        if collide: p.collide_box(-r * .85, r * .85, -r * .85, r * .85, z0, min(z1, z0 + 3.0))


def skirt(b, line, z, mat, out=.4, down=.35):
    """Edge of a paved floor that goes on under the drawn ground: nobody looks through the joint. The outside lies on the right of the line. z: height or one per point."""
    q = np.array(line, float)[:, :2]; z = np.broadcast_to(z, len(q)); o = shift(q, -out)
    for i in range(len(q) - 1): b.quad((*q[i], z[i]), (*o[i], z[i] - down), (*o[i + 1], z[i + 1] - down), (*q[i + 1], z[i + 1]), mat, lod=MID)


def pictures(f, u0, u1, zs, glass, *, use="office", back=None, y=-.14):
    """Far stage by hand: one sheet of glass per storey on a closed wall. zs: (foot, head) of the glass of every storey; back: colour of a sheet behind them from the lowest to the highest."""
    q = lambda p, z0, z1, yy, m: p.quad((u0, yy, z0), (u1, yy, z0), (u1, yy, z1), (u0, yy, z1), m, lod=FAR)
    with f.on() as p:
        if back: q(p, zs[0][0], zs[-1][1], y / 2, back)
        for k, (a, c) in enumerate(zs):
            with p.at(room=(f.i * 37 + k * 91 + int(u0 * 10)) % 251, use=use, floor=a - .9) as g: q(g, a, c, y, glass)


def landing(b, x, y, rot, w, z, mat, deep=1.6, slope=1.4, z1=None):
    """Level landing before a door, then a gentle slope down to the drawn ground. rot: direction of the wall (its outside at the right)."""
    with b.at(x, y, 0, rot=rot) as p:
        h = w / 2; c, s_ = np.cos(np.radians(rot)), np.sin(np.radians(rot)); at = lambda u, v: float(b.ground(x + u * c - v * s_, y + u * s_ + v * c)); e = -deep - slope
        g = [min(z, (at(u, e) if z1 is None else z1) + .012) for u in (-h, h)]; V = [(-h, 0, z), (-h, -deep, z), (h, -deep, z), (h, 0, z)]; p.quad(*V, mat, lod=MID); p.collide_quad(*V)
        V = [(-h, -deep, z), (-h, e, g[0]), (h, e, g[1]), (h, -deep, z)]; p.quad(*V, mat, lod=MID); p.collide_quad(*V)
        for s, k in ((-1, 0), (1, 1)):
            q = [(s * h, 0, z), (s * h, -deep, z), (s * h, e, g[k])]; o = [(s * (h + .25), 0, z - .3), (s * (h + .25), -deep, z - .3), (s * (h + .25), e - .1, g[k] - .3)]
            for i in (0, 1): r = (q[i], o[i], o[i + 1], q[i + 1]); p.quad(*(r if s < 0 else r[::-1]), mat, lod=MID)
        p.quad((-h, e, g[0]), (-h - .25, e - .3, g[0] - .3), (h + .25, e - .3, g[1] - .3), (h, e, g[1]), mat, lod=MID)
