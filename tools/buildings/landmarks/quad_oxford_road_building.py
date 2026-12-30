"""Oxford Road Building (Ayers Saint Gross 2010): bookstore, coffee shop, Undergraduate Admission; the visitors' deck under its plaza. 1390 Oxford Road, OSM way/167837142.

Frame: x runs to the right along the campus front, y into the building toward the street, z = world height; origin (-222, -152). The street wing is turned by 8.85 degrees:
st(U, V) is a plan point of its frame (U to the left as you face the street front, V toward the street). Heights are written as elevations, h(275.62) is the campus floor.
Campus front from four photographs solved together (1 to 3 cm), street side from three (2 to 6 cm), roofs from the 2018 lidar; the north-west side is known from the air only."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import numpy as np
from kit import *
from kit.mesh import prism_mesh
from kit.openings import Light, Opening

h = lambda z: z - 280.0
C, S = np.cos(np.radians(8.85)), np.sin(np.radians(8.85)); st = lambda U, V: (U * C - V * S, U * S + V * C)
WH, CR, TAN, MV, KB = "stucco_bright", "stucco_ivory", "stucco_taupe", "marble_ashlar", "cast_stone"
SOF, FRM, BRK, FAS, PIPE, PW, GR, DK, AL, IRON, ZN = "metal_taupe_light", "metal_taupe", "bronze_dark", "metal_taupe_light", "metal_khaki", "paint_white", "paint_grey", "sign_dark", "aluminium", "paint_black", "paint_grey"
XA, XB, YF, YB = -21.85, 25.3, -12.26, -2.7                                               # campus wing
MA, ME = -17.65, -7.23                                                                    # its marble field
F0, F1, F2 = h(264.72), h(270.15), h(275.62)                                              # floors: street, middle, campus
SC = st(-21.476, 25.22); TW = [st(-21.48, 17.74), st(-24.73, 17.74), st(-24.73, 13.60), st(-21.48, 13.60)]
BEND, NWC = (26.60, 29.67), (44.1, 29.67)
BX, BY = 33.6, 17.8                                                                      # corner of the higher part of the flat roof at the north-west end (lidar)
AX, AZ, AR, AI = 1.765, h(279.22), 2.24, 2.165                                            # arch: middle, springing line, outer and inner radius of its marble lining


# ---------------------------------------------------------------------------------------------- small things
class Quarry:
    """Pieces of pale marble: q(w, h, x, z) gives a function that maps points of a face to one stone of the coursed marble (cells of 1.2 x 0.438 m, every other row), so that its own joints never show."""
    K, C = np.array((1.0, 1.0)), np.array((1.2, .438))
    def __init__(self, seed=2010): self.r = np.random.default_rng(seed)
    def __call__(self, w, h, x=0.0, z=0.0):
        k = self.K * min(1, .97 * self.C[1] / (self.K[1] * h), .985 * self.C[0] / (self.K[0] * w)); a = np.array((w, h)) * k; o = np.array((self.r.integers(14) * self.C[0], self.r.integers(16) * 2 * self.C[1])) + (self.C - a) * (.1 + .8 * self.r.random(2)); return lambda e: (np.asarray(e, float) - (x, z)) * k + o
    def tone(self, mid=128, spread=9): return int(np.clip(mid + self.r.normal() * spread, 4, 250))


def porch(b, f, u0, u1, d, z0, z1, out=.25):
    """Floor and side walls of a porch in the collision mesh: the kit gives a recess a back wall only, and without these a visitor falls or slips past it into the hollow house."""
    P = lambda u, o, z: (*f.point(u, o), z)
    b.collide_quad(P(u0, out, z0), P(u1, out, z0), P(u1, -d - .05, z0), P(u0, -d - .05, z0)); lo = z0 - .25
    b.collide_quad(P(u0, .02, lo), P(u0, -d - .05, lo), P(u0, -d - .05, z1), P(u0, .02, z1)); b.collide_quad(P(u1, -d - .05, lo), P(u1, .02, lo), P(u1, .02, z1), P(u1, -d - .05, z1))


def groove(f, z=None, u=None, a=None, c=None, w=.013, mat="stucco_grey", tint=40, y=-.004):
    """Joint in the stucco: along the wall at height z from u = a to c, or upright at u from z = a to c; it stops at the openings."""
    lo, hi = (0 if a is None else a, f.L if c is None else c) if z is not None else (a, c); cut = []
    for o in f.ops:
        x0, x1, z0, z1 = o["op"].bounds(); x0, x1, z0, z1 = x0 + o["u"], x1 + o["u"], z0 + o["v"], z1 + o["v"]; k = o["op"].lintel or {}; z1 += k.get("h", 0); e = k.get("ext", 0)
        if z is not None and z0 < z < z1 - (k.get("h", 0) if False else 0): cut.append((x0 - (e if z > z1 - k.get("h", 0) else 0), x1 + (e if z > z1 - k.get("h", 0) else 0)))
        if u is not None and x0 - e < u < x1 + e: cut.append((z0 - (.14 if o["op"].sill else 0), z1))
    with f.on() as p:
        for q0, q1 in sorted(cut) + [(hi, hi)]:
            if q0 - lo > .02: p.quad(*([(lo, y, z - w / 2), (q0, y, z - w / 2), (q0, y, z + w / 2), (lo, y, z + w / 2)] if z is not None else [(u - w / 2, y, lo), (u + w / 2, y, lo), (u + w / 2, y, q0), (u - w / 2, y, q0)]), mat, tint=tint, lod=FINE)
            lo = max(lo, q1)


def ashlar(p, q, u0, u1, courses, joint, holes=(), y=-.012, gap=.008, tone=(104, 15), back="sign_dark"):
    """Veined marble in thin blocks on a plane: courses = [z0, z1, ...] from below, joint(k) = positions of the upright joints of course k. Every block is its own piece of stone."""
    from shapely.geometry import MultiPolygon, Polygon, box
    H = [box(*a) for a in holes]; g = box(u0, courses[0], u1, courses[-1])
    for a in H: g = g.difference(a.buffer(.004, join_style=2))
    for r in getattr(g, "geoms", [g]): e = np.array(r.exterior.coords)[:-1]; e = e if r.exterior.is_ccw else e[::-1]; p.poly(np.c_[e[:, 0], np.full(len(e), y + .006), e[:, 1]], back, tint=112, holes=[np.c_[np.array(i.coords)[:-1][::(1 if not i.is_ccw else -1), 0], np.full(len(i.coords) - 1, y + .006), np.array(i.coords)[:-1][::(1 if not i.is_ccw else -1), 1]] for i in r.interiors], lod=FINE)
    for k, (a, c) in enumerate(zip(courses, courses[1:])):
        X = [u0] + sorted(x for x in joint(k) if u0 + .09 < x < u1 - .09) + [u1]
        for x0, x1 in zip(X, X[1:]):
            s = box(x0 + gap / 2, a + gap / 2, x1 - gap / 2, c - gap / 2)
            for o in H: s = s.difference(o)
            uv = q(x1 - x0, c - a, x0, a); t = q.tone(*tone)
            for r in getattr(s, "geoms", [s]):
                if r.geom_type != "Polygon" or r.area < .002: continue
                e = np.array(r.exterior.coords)[:-1]; e = e if r.exterior.is_ccw else e[::-1]; p.poly(np.c_[e[:, 0], np.full(len(e), y), e[:, 1]], MV, uv=uv(e), tint=t, lod=FINE)


def tube(p):
    """White glass cylinder 1.03 m high in a cage of three rings and four rods, metal caps; foot in the origin."""
    H, r = 1.03, .118; p.revolve(Profile(r, .012).to(r, H - .012), "lamp_glow", n=(16, 5, 0), caps=False); p.mark("light", 0, 0, H / 2, light="wall")
    for a, c in ((0, .022), (H - .022, H)): p.revolve(Profile(0, a).to(r + .018, a).to(r + .018, c).to(0, c), AL, n=(16, 0, 0), lod=FINE)
    for t in (.19, .52, .83): p.revolve(Profile(r, H - t - .009).to(r + .013, H - t - .009).to(r + .013, H - t + .009).to(r, H - t + .009), AL, n=(16, 0, 0), caps=False, lod=FINE)
    for a in np.radians((225, 270, 315, 180, 0)): p.pipe([(np.cos(a) * (r + .008), np.sin(a) * (r + .008), .02), (np.cos(a) * (r + .008), np.sin(a) * (r + .008), H - .02)], .005, AL, n=(4, 0, 0), caps=False, lod=FINE)


def cylinder_lamp(f, u, z):
    """The same lamp on a back plate on the wall."""
    with f.on(u, z) as w:
        w.box(-.05, .05, -.05, 0, .12, .91, AL, skip="B", lod=FINE)
        with w.at(0, -.18, 0) as p: tube(p)


class Pane(Light):
    """One sheet of glass set straight into the frame; up: the floor of its storey lies this much above the one the window was put on."""
    def __init__(self, up=0.0, glass=None): self.up, self.glass = up, glass
    def fine(self, p, x0, x1, z0, z1, y, c):
        with p.at(floor=self.up): p.panes([x0, x1], [z0, z1], y + (.012 if p.flat else .03), self.glass or c.glass)
    def coarse(self, p, x0, x1, z0, z1, y, c):
        with p.at(floor=self.up): p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), self.glass or c.glass, lod=(1,))


def two_lights(w, z0, z1, zt, *, sill=True, lintel=None, m=.08, **k):
    """White metal window with a mullion and one or more transoms, stone sill and lintel."""
    return Window(w, z1 - z0, Fixed(1, 1, 0), div_x=[0], div_z=[z - z0 for z in (zt if hasattr(zt, "__len__") else [zt])], frame=.065, mullion=m, mat=PW, **{"depth": .12, "glass": "glass_window", "sill": dict(h=.14, out=.025, ext=.08, mat=TAN) if sill else None, "lintel": lintel, **k})


# ---------------------------------------------------------------------------------------------- campus wing
class ArchDoors(Opening):
    """Four white glass doors under a half-round window, 0.66 m behind the wall face."""
    glazed = True; eased = False
    def __init__(self): super().__init__(2 * AI, AZ + AI - F2, shape="round", depth=.02, reveal=PW, use="lobby", segs=(40, 14, 8))
    def cell(self, l): return super().cell(l) if l < 2 else (-2.0, 2.0, .3, self.h - .55)
    def fill(self, p, mat):
        from shapely.geometry import LineString, Polygon, box
        R, zs, t0, t1, t2, t3 = AI, AZ - F2, h(277.95) - F2, h(278.10) - F2, h(278.78) - F2, h(278.85) - F2; M = (-.965, .95); y = .02; yb = y + .07; D = h(277.94) - F2
        a = np.linspace(0, np.pi, 41); arc = lambda r: np.c_[np.cos(a) * r, zs + np.sin(a) * r]; ring = np.r_[[(-R, 0), (R, 0)], arc(R)]; inn = np.r_[[(-R + .08, t1), (R - .08, t1)], arc(R - .08)]; g = Polygon(inn); keep, p._tint = p._tint, 124
        for l, n in ((0, 1), (1, 3)):                                                                    # frame: legs and arch
            s = slice(None, None, n); o, i = arc(R)[s], arc(R - .08)[s]; o, i = np.r_[[(R, 0)], o, [(-R, 0)]], np.r_[[(R - .08, 0)], i, [(-R + .08, 0)]]
            p.grid(np.stack([np.c_[o[:, 0], np.full(len(o), y), o[:, 1]], np.c_[i[:, 0], np.full(len(i), y), i[:, 1]]], 1), PW, lod=(l,))
            if l == 0: p.grid(np.stack([np.c_[i[:, 0], np.full(len(i), y), i[:, 1]], np.c_[i[:, 0], np.full(len(i), yb), i[:, 1]]], 1), PW, lod=(l,))
        for x in M:
            zz = zs + np.sqrt((R - .05) ** 2 - x * x); p.mbar(x, 0, x, zz, .075, y - .012, yb, PW, lod=MID)
        p.mbar(-R + .08, (t0 + t1) / 2, R - .08, (t0 + t1) / 2, t1 - t0, y + .001, yb, PW, lod=MID); p.mbar(-R + .08, (t2 + t3) / 2, R - .08, (t2 + t3) / 2, t3 - t2, y + .002, yb, PW, lod=MID)
        X = (-R, *M, R)
        for i, (x0, x1) in enumerate(zip(X, X[1:])):
            for j, (z0, z1) in enumerate(((t1, t2), (t3, self.h))):
                r = np.array(g.intersection(box(x0 + .035, z0, x1 - .035, z1)).exterior.coords)[:-1]; r = r if (np.roll(r[:, 1], -1) * r[:, 0] - np.roll(r[:, 0], -1) * r[:, 1]).sum() > 0 else r[::-1]; p.pane(r, yb - .02, "glass_window", k=i * 3.1 + j * 7.7, lod=MID)
        for x0, x1, s in ((-2.075, -1.015, 1), (-.925, -.025, 1), (.005, .905, -1), (1.015, 2.075, -1)):  # the leaves; s: side of the handle
            z0, z1 = .012, D; p.frame(x0, x1, z0, z1, .02, y + .004, yb, GR, lod=FINE); a0, a1 = x0 + .008, x1 - .008
            gl, gr = {(-2.075): (-1.925, -1.155), (-.925): (-.775, -.155), .005: (.145, .765), 1.015: (1.165, 1.925)}[x0]; zb, zk, zh = h(275.93) - F2, h(276.64) - F2, h(277.80) - F2
            p.frame(a0, a1, z0, z1, (gl - a0, a1 - gr, zb - z0, z1 - zh), y - .012, y + .02, PW, lod=FINE); p.mbar(gl, zk, gr, zk, .06, y - .006, y + .02, PW); p.panes((gl, gr), (zb, zk, zh), y + .012, "glass_window")
            p.quad((x0 + .02, y + .001, z0), (x1 - .02, y + .001, z0), (x1 - .02, y + .001, z1), (x0 + .02, y + .001, z1), PW, lod=(1,)); p.quad((gl, y - .004, zb), (gr, y - .004, zb), (gr, y - .004, zh), (gl, y - .004, zh), "glass_window", lod=(1,))
            xh = {(-2.075): -1.125, (-.925): -.105, .005: .075, 1.015: 1.095}[x0]; p.pipe([(xh, y - .075, h(275.69) - F2), (xh, y - .075, h(277.89) - F2)], .016, AL, n=(8, 0, 0), lod=FINE)
            for z in (.16, 1.17, 2.18): p.pipe([(xh, y - .075, z), (xh, y - .012, z)], .008, AL, n=(5, 0, 0), caps=False, lod=FINE)
            p.disc(xh - s * .0 + s * .055, y - .012, 1.02, .017, .008, AL, 8)
        p.box(-R + .06, R - .06, y - .06, yb, 0, .012, AL, skip="BD", lod=FINE); p._tint = keep
        for i, (x, w) in enumerate(((-1.545, 1.06), (-.01, 1.83), (1.545, 1.06))): p.mark("door", x, 0, 0, w=w, button=False, reader=False, glass=True, h=round(D, 2))
        for s, z, k, w in (("OXFORD ROAD BUILDING", 278.55, .10, 1.53), ("UNDERGRADUATE ADMISSION", 278.36, .09, 1.53), ("BOOKSTORE", 278.22, .09, .52)): p.letters(s, k, PW, x=0, z=h(z) - F2, y=yb - .026, width=w)
        p.quad((-2.0, 0, .3), (2.0, 0, .3), (2.0, 0, self.h - .55), (-2.0, 0, self.h - .55), "glass_window", lod=FAR)


def lining(b, f, u, q):
    """Marble lining of the arch: a ring of thin stones whose edge shows in the wall face, 7 cm wide."""
    d, zs = .66, AZ; th = lambda z: z - F2
    with f.on(u) as p:
        L = [(s, F2 + a, F2 + c) for s in (-1, 1) for a, c in zip(np.linspace(0, zs - F2, 10), np.linspace(0, zs - F2, 10)[1:])]
        for k, (s, a, c) in enumerate(L):                                                                # the legs
            t = q.tone(100, 13); split = (0, d) if k % 2 else (0, .34, d); a, c = a + .003, c - .003
            uv = q(AR - AI, c - a, 0, a); x = sorted((s * AI, s * AR)); p.quad((x[0], -.006, a), (x[1], -.006, a), (x[1], -.006, c), (x[0], -.006, c), MV, uv=uv([(0, a), (.075, a), (.075, c), (0, c)]), tint=t + 16, lod=FINE)
            for y0, y1 in zip(split, split[1:]):
                uv = q(y1 - y0, c - a, y0, a); y0 -= .006 * (y0 == 0); y1 -= .003; e = [(s * AI, y0, a), (s * AI, y1, a), (s * AI, y1, c), (s * AI, y0, c)]; p.quad(*(e if s < 0 else [e[1], e[0], e[3], e[2]]), MV, uv=uv([r[1:] for r in (e if s < 0 else [e[1], e[0], e[3], e[2]])]), tint=t, lod=FINE)
        n = 17; A = np.linspace(0, np.pi, n + 1)
        for k, (a0, a1) in enumerate(zip(A, A[1:])):                                                     # the arch
            t = q.tone(100, 13); v = np.linspace(a0 + .003 / AI, a1 - .003 / AI, 4); ln = (v - v[0]) * AI; split = (0, d) if k % 2 else (0, .34, d); P = lambda r, y: np.c_[np.cos(v) * r, np.full(4, y), zs + np.sin(v) * r]
            uv = q(.075, ln[-1], 0, 0); p.grid(np.stack([P(AR, -.006), P(AI, -.006)], 1), MV, uv=uv(np.stack([np.c_[np.zeros(4), ln], np.c_[np.full(4, .075), ln]], 1)), tint=t + 16, lod=FINE)
            for y0, y1 in zip(split, split[1:]): uv = q(y1 - y0, ln[-1], y0, 0); p.grid(np.stack([P(AI, y0 - .006 * (y0 == 0)), P(AI, y1 - .003)], 1), MV, uv=uv(np.stack([np.c_[np.full(4, y0), ln], np.c_[np.full(4, y1), ln]], 1)), tint=t, lod=FINE)


def campus_front(b, q):
    """Plaza side: stucco with a field of marble, the arch with the doors, clerestory under the eaves."""
    w = b.walls([(XA, YB), (XA, YF), (MA, YF), (ME, YF), (XB, YF), (XB, YB)], closed=False, z1=h(282.15), z0=[h(267.8), h(267.8), h(272.8), h(267.0), h(267.0)], mat=WH, name="campus"); left, field, right = w[1], w[2], w[3]; f = lambda u: (left, u - XA) if u < MA else (field, u - MA) if u < ME else (right, u - ME)
    field.zone(-20, h(280.17), MV, 100); low = dict(h=.24, ext=.14, out=.015, mat=TAN); two = two_lights(1.56, h(276.25), h(278.88), h(278.05), lintel=low)
    hi = lambda s: Window(.77, 1.20, Fixed(1, 1, 0), frame=.065, mat=PW, depth=.12, sill=dict(h=.12, out=.025, ext=.075, mat=TAN) if s else None, use="lobby")
    A, B = hi(False), hi(True)
    for u in (-19.12, -15.30, -12.30, -9.30): g, s = f(u); g.put(A, s, h(280.53))
    for u in (-5.48, -2.45, 6.00, 9.07, 12.93, 15.99, 19.08, 22.90): right.put(B, u - ME, h(280.52))
    left.put(two, -19.19 - XA, h(276.25), use="office")
    for u, k in ((-5.48, "lobby"), (-2.48, "lobby"), (6.00, "library"), (9.07, "library"), (22.90, "library")): right.put(two, u - ME, h(276.25), use=k)
    big = two_lights(2.0, h(276.24), h(279.90), h(278.84), lintel=dict(h=.23, ext=.13, out=.015, mat=TAN))
    right.row(big, h(276.24), [u - ME for u in (12.92, 15.98, 19.07)], rooms=3, use="library")
    leaf = lambda s: Leaf("gg", (.63,), handle="long", hand=s, stile=.10, kick=.24, hardware=False); jamb = dict(depth=.14, sill=False, use="lobby")
    fr = two_lights(1.98, h(275.62), h(278.90), h(278.10), **jamb); fl, fd = (two_lights(1.98, h(275.62), h(278.90), h(278.10), extra=lambda p, x=x: p.mark("door", x, 0, 0, w=.9, button=False, reader=False, glass=True, h=2.2), **jamb) for x in (-.47, .47))
    fl.lights[(0, 0)] = leaf("right"); fd.lights[(1, 0)] = leaf("left")
    for u, o in ((-15.36, fl), (-12.35, fr), (-9.38, fd)): field.put(o, u - MA, h(275.62))
    z = [275.62, 275.70, 276.09, 276.30, 276.70, 276.80, 277.11, 277.31, 277.72, 277.92, 278.02, 278.35, 278.54, 278.95, 279.04, 279.25, 279.55, 279.76, 280.08, 280.17]; holes = [(u - .99 - .075, h(275.6), u + .99 + .075, h(278.975)) for u in (-15.36, -12.35, -9.38)]
    with field.on() as p: ashlar(p, q, .07, field.L - .07, [h(a) for a in z], lambda k: [(-7.59 if k % 2 else -7.89) - i * .6095 - MA for i in range(18)], [(a - MA, c, e - MA, g) for a, c, e, g in holes])
    with field.on() as p:                                                                              # narrow stones along the edges of the field and round the glass doors
        J = lambda x0, x1, z0, z1, n, up=True: [ashlar(p, q, x0, x1, [z0, z1], lambda k: [])] if n == 1 else [ashlar(p, q, x0, x1, list(np.linspace(z0, z1, n + 1)), lambda k: [])] if up else [ashlar(p, q, x0, x1, [z0, z1], lambda k: np.linspace(x0, x1, n + 1)[1:-1])]
        for x in (0, field.L - .07): J(x, x + .07, h(275.62), h(280.17), 8)
        for a, c, e, g in holes: J(a - MA, a - MA + .063, h(275.62), g - .063, 6); J(e - MA - .063, e - MA, h(275.62), g - .063, 6); J(a - MA, e - MA, g - .063, g, 3, False)
    band = Profile(0, 0).to(.02, 0).to(.02, .205).to(.012, .21).to(.02, .215).to(.02, .355).to(0, .365); w.band(h(280.17), band, TAN, sides=[0, 1, 2], tint=112, lod=ALL)
    for u in np.r_[np.arange(-21.2, -13.5, 1.02), -12.90, -11.98, -10.57, -9.85, -8.94, -8.05]: g, s = f(u); groove(g, u=s, a=h(280.17), c=h(280.53), w=.007, mat=TAN, tint=30, y=-.0245)
    base = Profile(0, 0).to(.03, 0).to(.03, 1.0).to(.026, 1.006).to(0, 1.01)
    for s in ([1], [3]): w.band(h(275.10), base, TAN, sides=s, tint=112)
    left.zone(h(274.9), h(276.108), TAN, 108); right.zone(-20, h(276.108), TAN, 108)
    for u in np.r_[np.arange(-21.2, -17.7, .9), np.arange(-6.64, -.6, .9), np.arange(4.66, 25.2, .9)]: g, s = f(u); groove(g, u=s, a=h(275.4), c=h(276.10), w=.007, mat=TAN, tint=30, y=-.0345)
    campus_end(w[0], True); campus_end(w[4], False)
    # the arch
    r = right.recess(Void(2 * AR, AZ + AR - F2, shape="round", depth=.66, reveal=MV, segs=(40, 14, 8)), AX - ME, F2, mat=WH); r.put(ArchDoors(), r.L / 2, F2); lining(b, right, AX - ME, q); porch(b, right, AX - AR - ME, AX + AR - ME, .66, F2, F2 + 5.9)
    for s in (-1, 1): cylinder_lamp(right, AX + s * 2.76 - ME, h(277.77))
    with right.on(-.99 - ME, h(276.8)) as p: p.disc(0, 0, 0, .062, .03, AL, 14)
    with right.on(4.43 - ME, h(276.8)) as p: p.disc(0, 0, 0, .062, .03, AL, 14); p.box(.16, .29, -.03, 0, -.065, .065, DK, skip="B", lod=FINE)
    b.quad(*[(AX + x, YF + y, F2 + .016) for x, y in ((-1.8, -1.3), (1.8, -1.3), (1.8, .55), (-1.8, .55))], "paint_charcoal", tint=70, lod=FINE)                                # door mat
    b.poly([(AX + x, YF + y, F2 + .010) for x, y in ((-AI, -.02), (AI, -.02), (AI, .80), (-AI, .80))], "limestone_plain", tint=96)
    b.box(AX - AR - .02, AX + AR + .02, YF - .035, YF + .05, F2 - .25, F2 + .009, "limestone_plain", tint=104, skip="DB", lod=MID, bevel=0)                                             # sill: the plaza may lie a little lower
    groove(right, z=h(280.38))
    groove(right, z=h(278.87)); groove(left, z=h(278.87))
    for u, a in ((-6.87, 276.11), (-.99, 276.11), (4.50, 276.11), (11.19, 276.11), (11.89, 280.13), (21.0, 276.11)): groove(right, u=u - ME, a=h(a), c=h(280.38 if u == 11.89 else 281.73))
    return w


def campus_end(f, near):
    """End walls: the south-east one from photographs, white down to the ground; the other one is taken for its mirror image."""
    u = (lambda v: YB - v) if near else (lambda v: v - YF); s = 1 if near else -1; v = lambda x: x if near else YF + YB - x
    small = Window(.77, 1.20, Fixed(1, 1, 0), frame=.065, mat=PW, depth=.12); big = Window(2.77, 3.33, Fixed(1, 1, 0), div_x=[s * -.955, s * .285], div_z=[2.46], frame=.065, mullion=.08, mat=PW, depth=.12, sill=dict(h=.15, out=.03, ext=.08, mat=TAN), lintel=dict(h=.21, ext=.10, out=.015, mat=TAN))
    for x in (-5.87, -7.56, -9.25): f.put(small, u(v(x)), h(280.53), use="office")
    f.put(big, u(v(-7.315)), h(275.45), use="library")
    if near: f.put(Window(1.35, 2.18, Fixed(1, 1, 0), frame=.05, mat="metal_panel_dark", glass="glass_dark", depth=.14, sill=dict(h=.13, out=.03, ext=.08, mat=TAN)), u(-7.78), h(271.65))
    for z in ((278.87, 275.35, 274.2, 270.7) if near else (280.38, 278.87, 275.35, 274.2)): groove(f, z=h(z), tint=52)
    for x in (-4.33, -11.75): pipe_down(f, u(v(x)), h(282.12), h(268.9 if near else 267.8), mat="hvac", tint=70, out=.70 if near else .84)
    if near:
        with f.on(u(-6.6), h(273.8)) as p: p.wall_light("flood", mat="hvac")


def under_eaves(f, u0, u1, *, edge, z, step, first, bw, slope, panel, frieze, groove_z, ends=(0, 0)):
    """Soffit with sunk panels between brackets, a dark board on the wall, frieze and groove. edge = distance to the fascia; z = level of the frame; slope = height of a bracket at the wall."""
    n = int(np.floor((u1 - first) / step + 1e-6)) + 1; US = [first + k * step for k in range(n) if u0 < first + k * step < u1]
    with f.on() as p:
        X = [u0 - ends[0]] + US + [u1 + ends[1]]; pw, pd, y0 = panel
        for a, c in zip(X, X[1:]):
            m = (a + c) / 2; wd = min(pw, c - a - .34)
            hole = [(m - wd / 2, -y0, z), (m - wd / 2, -y0 - pd, z), (m + wd / 2, -y0 - pd, z), (m + wd / 2, -y0, z)] if wd > .2 else None
            p.poly([(a, -edge, z), (a, 0, z), (c, 0, z), (c, -edge, z)], FRM, holes=[hole] if hole else (), tint=70, lod=FINE)
            if hole:
                for s, t in zip(hole, hole[1:] + hole[:1]): p.quad(s, t, (*t[:2], z + .04), (*s[:2], z + .04), FRM, tint=40, lod=FINE)
                p.quad(*[(x, y, z + .038) for x, y, _ in hole], SOF, tint=250, lod=FINE)
        for u in US:
            with p.at(u, 0, z) as s: s.slab([(0, 0), (0, -slope), (-edge + .10, -.045), (-edge + .055, -.032), (-edge + .035, 0)], -bw / 2, bw / 2, BRK, tint=210, lod=FINE)
        p.box(u0, u1, -.03, 0, z - .13, z, FRM, skip="BLRT", tint=40, lod=MID, bevel=0)
    f.zone(z - .13 - frieze, z + .3, CR, 72); groove(f, z=groove_z, w=.03, mat=DK, tint=150)


def campus_eaves(b, w):
    r = b.roof([(-22.72, -13.35), (26.32, -13.35), (26.32, -1.95), (-22.72, -1.95)], z=2.495, pitch=26.4, name="campus wing", tiles=dict(skip=(2,)))       # nobody sees the eave between the two wings
    ring = [(XA, YF), (XB, YF), (XB, YB), (XA, YB)]
    r.eaves(ring, drop=.315, slope=False, mat=SOF, fascia=Profile(-.15, -.355).to(-.15, -.395).to(-.11, -.395).to(.03, -.10).to(.03, -.05).to(-.04, -.05).to(-.04, .02), fascia_mat=FAS); b.sweep(r.rim(), Profile(0, -.313).to(-.14, -.313), FAS, closed=True, min_out=(0, 0, 0))      # last: upper side of the edge of the soffit outside the gutter
    k = dict(z=h(282.14), step=1.2192, bw=.17, slope=.16, panel=(.79, .52, .14), frieze=.21, groove_z=h(281.76), edge=.98)
    for f, x0, L in ((w[1], XA, w[1].L), (w[2], MA, w[2].L), (w[3], ME, w[3].L)): under_eaves(f, 0, L, first=(6.02 - x0) % 1.2192, **k)
    for f, e in ((w[0], .75), (w[4], .90)): under_eaves(f, 0, f.L, first=.51, **{**k, "edge": e, "panel": (.79, .38, .14)})     # the hips come down closer to the walls than the front (planes of the lidar)
    g = b.walls([(XB, YB), (XA, YB)], closed=False, z0=h(280.5), z1=h(282.15), mat=WH, name="campus back")[0]; under_eaves(g, g.L - 9.0, g.L, first=.6, **{**k, "edge": .64, "panel": (.79, .30, .14)}); groove(g, z=h(281.76), a=0, c=g.L - 9.0, w=.03, mat=DK, tint=150)
    return r


def pipe_down(f, u, top, foot, *, out=.90, r=.052, mat=PIPE, tint=128, bend=(.30, .44), shoe=0):
    """Round downpipe that comes out of the gutter, swings back to the wall under the eaves and runs down with straps."""
    a, c = bend
    with f.on(u) as p:
        q = [(0, -out, top + .06), (0, -out, top - .06), (0, -out + .10, top - .06 - a * .35), (0, -.26, top - a), (0, -.09, top - c), (0, -.08, top - c - .12)]; e = [(0, -.08, foot)] if not shoe else [(0, -.08, foot + .30), (shoe * .10, -.10, foot + .14), (shoe * .12, -.11, foot + .02)]
        p.pipe(q + e, r, mat, n=(8, 0, 0), lod=FINE); p.quad((-r, -.13, foot), (r, -.13, foot), (r, -.13, top - c), (-r, -.13, top - c), mat, tint=tint, lod=(1,))
        for z in np.arange(foot + .5, top - c - .3, 2.4): p.box(-r - .02, r + .02, -.08 - r * .4, 0, z, z + .035, mat, tint=tint, skip="B", lod=FINE, bevel=0)


# ---------------------------------------------------------------------------------------------- street wing
P0, P1, G0 = 9.4, -.2, -13.26                                                              # marble portal from U = 9.4 to -0.2; the glass corner begins at G0
RS = [st(-23.31, 17.1), (31.0, 22.03), (45.94, 21.6), (45.94, 31.5), (26.42, 31.5), st(-23.31, 27.06)]   # eaves of the street wing; the first two edges are its white rear wall
UPPER = [(-20.71, -19.34), (-16.94, -15.57), (-14.91, -13.54), (-10.85, -9.48), (-8.81, -7.44), (-4.73, -3.37), (-2.71, -1.38), (10.36, 11.59), (12.19, 13.55), (16.75, 18.11), (18.71, 20.12), (23.23, 24.65), (25.17, 26.61)]
UPPER_BEND = [(1.28, 2.38), (3.30, 4.50), (6.76, 8.06), (8.84, 10.15), (12.39, 13.66), (14.54, 15.79)]   # metres from the bend


def sun_shelf(p, w, z):
    """White shelf of three broad slats in a frame on brackets, a metre deep, in front of a tall window."""
    a, d = w / 2 + .04, 1.02
    for x0, x1, y0, y1 in ((-a, a, -d, -d + .06), (-a, a, -.06, -.005), (-a, -a + .05, -d + .06, -.06), (a - .05, a, -d + .06, -.06)): p.box(x0, x1, y0, y1, z - .045, z + .045, PW, lod=FINE, bevel=0)
    for k in range(3): y = -d + .14 + k * .29; p.box(-a + .05, a - .05, y, y + .20, z - .012, z + .012, PW, skip="LR", lod=FINE, bevel=0)
    p.box(-.03, .03, -d + .06, -.06, z - .04, z + .02, PW, skip="FBT", lod=FINE, bevel=0); p.quad((-a, -d, z), (a, -d, z), (a, 0, z), (-a, 0, z), PW, lod=(1,)); p.quad((-a, 0, z), (a, 0, z), (a, -d, z), (-a, -d, z), PW, lod=(1,))


class Bay(Opening):
    """The glass bay over the entrance: three groups of lights between strips of pink marble, grey metal between the storeys, white mullions."""
    X = (3.055, 1.62, 1.01, -.145, -1.335, -1.97, -3.055); KIND = "gmggmg"; Z = (270.12, 272.41, 273.36, 274.32, 276.41, 277.95, 278.78)
    glazed = True
    def __init__(self): super().__init__(6.11, 8.66, depth=.10, reveal=PW, use="library")
    def fill(self, p, mat):
        Z = [h(z) - h(270.12) for z in self.Z]; X = [-x for x in self.X]; y, yb, a = .055, .10, self.w / 2                       # X runs to the right, U to the left
        p.frame(-a, a, 0, self.h, .055, y - .01, yb + .02, PW, lod=FINE)
        for x in X[1:-1]: p.mbar(x, .055, x, self.h - .055, .058, y, yb + .02, PW, lod=MID)
        for i, (x0, x1) in enumerate(zip(X, X[1:])):
            g = self.KIND[i] == "g"
            for j, (z0, z1) in enumerate(((Z[0], Z[3]), (Z[4], Z[6]))):
                if g:
                    q = Z[:4] if j == 0 else Z[4:]
                    with p.at(floor=j * (F2 - F1)): p.panes((x0, x1), q, yb, "glass_window")
                    [p.mbar(x0, z, x1, z, .05, y + .002, yb + .02, PW) for z in q[1:-1]]
                else:                                                                                   # strips of pink marble with upright grain, pieces 0.76 m high
                    p.quad((x0, yb - .014, z0), (x1, yb - .014, z0), (x1, yb - .014, z1), (x0, yb - .014, z1), "paint_grey", tint=60, lod=FINE); r = np.random.default_rng(i * 7 + j); e = [z0, *np.arange(z1 - (.76, .55)[j], z0 + .2, -.76)[::-1], z1]
                    for a0, a1 in zip(e, e[1:]): o = r.random(2) * 9; p.poly([(x0, yb - .02, a0 + .003), (x1, yb - .02, a0 + .003), (x1, yb - .02, a1 - .003), (x0, yb - .02, a1 - .003)], "marble_pale_rose", uv=[(a0 + o[0], x0 + o[1]), (a0 + o[0], x1 + o[1]), (a1 + o[0], x1 + o[1]), (a1 + o[0], x0 + o[1])], tint=int((20, 12)[j] + r.integers(-10, 11)), lod=FINE)
                p.quad((x0 + .03, y + .004, z0 + .03), (x1 - .03, y + .004, z0 + .03), (x1 - .03, y + .004, z1 - .03), (x0 + .03, y + .004, z1 - .03), "glass_window" if g else "marble_pale_rose", tint=None if g else 16, lod=(1,))
            p.quad((x0, yb - .02, Z[3]), (x1, yb - .02, Z[3]), (x1, yb - .02, Z[4]), (x0, yb - .02, Z[4]), "hvac", tint=24, lod=MID)
        for z in (Z[3], Z[4]): p.mbar(-a + .05, z, a - .05, z, .07, y + .001, yb + .02, PW, lod=MID)
        p.quad((-a, yb + .03, 0), (a, yb + .03, 0), (a, yb + .03, self.h), (-a, yb + .03, self.h), PW, lod=(1,))
        for z0, z1, m in ((0, Z[3], "glass_window"), (Z[3], Z[4], "hvac"), (Z[4], self.h, "glass_window")): p.quad((-a, 0, z0), (a, 0, z0), (a, 0, z1), (-a, 0, z1), m, tint=24 if m[0] == "h" else None, lod=FAR)


def portal(b, f, q):
    """Bookstore entrance: a frame of grey marble, a porch one metre deep, a double and a single glass door, lamps, canopy with the sign."""
    X = lambda U: P0 - U; w, d = 6.52, 1.02; um = X(4.61); z0, z1 = h(264.56), h(268.15)
    r = f.recess(Void(w, z1 - z0, depth=d, reveal=MV), um, z0, mat=MV); off = r.L / 2 - um; f.zone(-20, h(268.80), MV, 100)
    L2 = lambda s: Leaf("gg", (.62,), handle="long", hand=s, stile=.115, kick=.307, hardware=False)
    for a, c, n in ((3.44, 5.71, 2), (6.34, 7.51, 1)):
        k = Window(c - a, h(268.06) - z0, Fixed(1, 1, 0), div_x=[(5.71 + 3.44) / 2 - 4.62] if n == 2 else [], div_z=[h(267.13) - z0], frame=.055, mullion=.075, mat=PW, depth=.05, use="lobby", glass="glass_window",
                   extra=lambda p, n=n, w=c - a: (p.mark("door", 0, 0, 0, w=round(w - .1, 2), button=n == 1, reader=False, glass=True, h=2.5), p.box(-w / 2 + .03, w / 2 - .03, .01, .14, 0, .014, "aluminium", tint=110, skip="BD", lod=FINE)))
        k.foot = False; xs, zs = k._cells(); k._cells = lambda c=(xs, [(.008, zs[0][1]), *zs[1:]]): c      # the leaves stand on the threshold, not on a frame bar
        k.lights = {(0, 0): L2("right" if n == 2 else "left"), **({(1, 0): L2("left")} if n == 2 else {})}; r.put(k, X((a + c) / 2) + off, z0)
    courses = [h(264.60) + k * .42 for k in range(10)] + [h(268.80)]; pat = lambda k: (.37 if k % 2 else .95) + np.arange(12) * 1.22; T = dict(tone=(100, 13))
    with f.on() as p: ashlar(p, q, 0, f.L, courses, pat, [(X(7.87) , z0 - 1, X(1.35), z1)], **T)
    with r.on() as p: ashlar(p, q, .12, r.L - .12, [c for c in courses if c < z1 - .1] + [z1], pat, [(X(5.71) + off, z0 - 1, X(3.44) + off, h(268.06)), (X(7.51) + off, z0 - 1, X(6.34) + off, h(268.06))], **T)
    with f.on(X(7.87)) as p:                                                                      # the two sides of the porch, seen from inside
        with p.at(0, 0, 0, rot=90) as s: ashlar(s, q, .01, d, [c for c in courses if c < z1 - .1] + [z1], lambda k: [], **T)
    with f.on(X(1.35)) as p:
        with p.at(0, d, 0, rot=-90) as s: ashlar(s, q, 0, d - .01, [c for c in courses if c < z1 - .1] + [z1], lambda k: [], **T)
    b.poly([(*f.point(X(7.87), .02), z0 + .005), (*f.point(X(1.35), .02), z0 + .005), (*f.point(X(1.35), -d - .1), z0 + .005), (*f.point(X(7.87), -d - .1), z0 + .005)], "paver_brick"); porch(b, f, X(7.87), X(1.35), d, z0, z1 + .1, out=.3)
    with f.on(X(4.6), z0 + .012) as p: p.quad((-1.5, .1, 0), (1.5, .1, 0), (1.5, d - .06, 0), (-1.5, d - .06, 0), "paint_charcoal", tint=70, lod=FINE)
    for U in (8.66, .56): cylinder_lamp(f, X(U), h(266.70))
    with f.on(X(8.62), h(265.9)) as p: p.box(-.045, .045, -.03, 0, -.06, .06, DK, skip="B", lod=FINE); p.disc(.18, 0, 0, .055, .03, AL, 12)
    with f.on(X(.92), h(265.75)) as p: p.disc(0, 0, 0, .055, .03, AL, 12)
    canopy(b, f, X)


def canopy(b, f, X):
    """Metal canopy: a slab that rises from the wall to its front edge, a two-step gutter round it, a wedge of plain sheet above that, hung on four rods; the shop's name stands on it."""
    x0, x1, D = X(9.3), X(-.15), 3.18; zw, zf, zt = h(268.80), h(269.23), h(269.53); GM, DS = "hvac", "metal_taupe"
    with f.on() as p:
        at = lambda y: zw + (zf - zw) * y / D                                                     # underside y metres in front of the wall
        p.quad((x0 + .03, 0, at(0)), (x1 - .03, 0, at(0)), (x1 - .03, -D + .03, at(D)), (x0 + .03, -D + .03, at(D)), DS, tint=100); p.quad((x0, -D, zt - .02), (x1, -D, zt - .02), (x1, 0, zt - .02), (x0, 0, zt - .02), "roof_metal", tint=150)
        path = [(x0, 0, at(0)), (x0, -D, at(D)), (x1, -D, at(D)), (x1, 0, at(0))]
        p.sweep(path, Profile(-.03, 0).to(.02, 0).to(.02, .17).to(.05, .19).to(.05, .345).to(.03, .36).to(-.02, .36).to(-.02, .20), GM, tint=92, lod=MID, tol=(0, 0, 0), min_out=(0, 0, 0), bevel=0)
        p.sweep(path, Profile(.02, 0).to(.02, .36), GM, tint=92, lod=FAR, min_out=(0, 0, 0), tol=(0, 0, 0))
        for x, s in ((x0, -1), (x1, 1)): e = [(x + s * .008, -D, at(D) + .33), (x + s * .008, 0, at(0) + .33), (x + s * .008, 0, zt)]; p.poly(e[::-1] if s < 0 else e, GM, tint=60, lod=MID)
        p.box(x0 - .02, x1 + .02, -D - .06, -D, zt - .03, zt, GM, tint=92, skip="B", lod=FINE, bevel=0); [p.box(*sorted((x, x + s * .06)), -D, 0, zt - .03, zt, GM, tint=92, skip="B", lod=FINE, bevel=0) for x, s in ((x0, -1), (x1, 1))]
        for i in range(1, 8): x = x0 + (x1 - x0) * i / 8; p.quad((x - .006, -.02, at(.02) - .004), (x + .006, -.02, at(.02) - .004), (x + .006, -D + .05, at(D - .05) - .004), (x - .006, -D + .05, at(D - .05) - .004), DK, lod=FINE)
        for i in (1, 3, 5): x = x0 + (x1 - x0) * i / 6; a = np.arange(10) * np.pi / 5; z = at(1.7) - .006; p.poly(np.c_[x + np.cos(a) * .08, -1.7 + np.sin(a) * .08, z - np.sin(a) * .011][::-1], "lamp_glow", lod=FINE); p.mark("light", x, -1.7, z - .05, d=(0, 0, -1), light="canopy")
        p.pipe([(x1 + .04, -.16, h(269.02)), (x1 + .14, -.16, h(268.98)), (x1 + .16, -.16, h(268.88))], .04, PW, n=(8, 0, 0), lod=FINE)
        for U in (9.17, .02):
            x = X(U); z = h(270.83); p.box(x - .05, x + .05, -.02, 0, z - .09, z + .09, AL, skip="B", lod=FINE, bevel=0); p.box(x - .008, x + .008, -.07, -.02, z - .05, z + .05, AL, skip="B", lod=FINE)
            for y in (.76, 2.95): p.pipe([(x, -.04, z), (x, -y, zt - .02)], .012, AL, n=(6, 3, 0), lod=MID); p.box(x - .012, x + .012, -y - .06, -y + .06, zt - .03, zt + .06, AL, skip="D", lod=FINE)
        # sign: a navy box with plain white letters, big letters standing on it
        a, c, y0, y1 = X(7.6), X(1.5), -3.43, -3.20; p.box(a, c, y0, y1, h(268.97), h(269.55), "paint_navy", lod=MID, bevel=0); m = (a + c) / 2
        p.letters("EMORY UNIVERSITY", .27, PW, x=m, z=h(269.12), y=y0 - .012, raised=.011, width=4.3); p.box(a, c, y0, y1, h(268.97), h(269.55), "paint_navy", lod=FAR, bevel=0)
        with p.at(m, y0 + .20, h(269.58)) as t: t.letters("BOOKSTORE", .82, DK, x=0, z=0, y=0, raised=.14, width=5.4, font="DejaVu Sans", weight="bold"); t.letters("BOOKSTORE", .82, PW, x=0, z=0, y=-.146, width=5.4, font="DejaVu Sans", weight="bold"); t.box(-2.7, 2.7, -.15, 0, .06, .76, PW, lod=(1,)); [t.box(x - .02, x + .02, -.10, -.05, -.04, .12, AL, lod=FINE, bevel=0) for x in np.linspace(-2.55, 2.55, 9)]


class Storeys(Curtain):
    """Curtain wall in front of two storeys: from row k on the rooms behind it stand on the upper floor, `up` metres higher. clear: near by one looks through the panes at what inside() has built;
    from afar they are ordinary glass with the olive floor edge between z0 and z1."""
    def __init__(self, *a, k=3, up=0.0, clear=None, **kw): super().__init__(*a, **kw); self.k, self.up, self.clear = k, up, clear
    def fill(self, p, mat):
        a = self.w / 2; X, Z = [[lo] + [lo + (hi - lo) * f for f in v] + [hi] if hasattr(v, "__len__") else list(np.linspace(lo, hi, v + 1)) for lo, hi, v in ((-a, a, self.cols), (0, self.h, self.rows))]; d = self.depth; w, o = self.cap; wh, oh = self.hcap
        if self.clear: [p.quad((u, d, 0), (v, d, 0), (v, d, self.h), (u, d, self.h), "glass_clear", tint=120, lod=FINE) for u, v in zip(X[:-1], X[1:])]; c0, c1 = self.clear; p.quad((-a, d, c0), (a, d, c0), (a, d, c1), (-a, d, c1), LIME, tint=165, lod=(1,))
        for j0, j1, f in ((0, self.k, 0), (self.k, len(Z) - 1, self.up)):
            with p.at(floor=f):
                if not self.clear: p.panes(X, Z[j0:j1 + 1], d, self.glass, lod=FINE)
                for l, y in ((1, d), (2, 0)): u, v = (Z[j0], self.clear[0]) if self.clear and l == 1 and j0 == 0 else (self.clear[1], Z[j1]) if self.clear and l == 1 else (Z[j0], Z[j1]); p.quad((-a, y, u), (a, y, u), (a, y, v), (-a, y, v), self.glass, lod=(l,))
        for x in X: x = np.clip(x, -a + w / 2, a - w / 2); p.box(x - w / 2, x + w / 2, d - o, d, 0, self.h, self.mat, skip="BTD" if o <= d else "B", lod=FINE); p.quad((x - w / 2, d - .01, 0), (x + w / 2, d - .01, 0), (x + w / 2, d - .01, self.h), (x - w / 2, d - .01, self.h), self.mat, lod=(1,))
        for z in Z: z = np.clip(z, wh / 2, self.h - wh / 2); p.box(-a, a, d - oh * .98, d, z - wh / 2, z + wh / 2, self.mat, skip="BLR", lod=FINE); p.quad((-a, d - .012, z - wh / 2), (a, d - .012, z - wh / 2), (a, d - .012, z + wh / 2), (-a, d - .012, z + wh / 2), self.mat, lod=(1,))


LIME = "spandrel_olive"


def inside(b, f, g, fins, zk):
    """What one sees through the clear glass of the prow (photograph 1_Emory_OxfordRoad-Ext, its camera solved): the glass stands round the corner of the building, and behind it a strip as high as two storeys is open. At the wall line
    the edge of the middle floor runs across, painted olive, between a dark room below and the shelves above; an olive pier at the corner, olive end walls, a pale fin behind every mullion, lamps on long cords. Floor and ceiling are guesses."""
    lo, hi, z0, z1 = h(268.05), h(269.75), F0, h(273.28); W, P0_, P1_ = 25.30, -20.5, -21.56; olive = lambda p, x0, x1, u, v, t=235: p.quad((x0, 0, u), (x1, 0, u), (x1, 0, v), (x0, 0, v), LIME, tint=t, lod=FINE)
    def wall(at, turn, L, pier, seed):                                                              # rooms and floor edge from x = 0 to L, the pier at one end
        with b.at(*at, 0, rot=turn) as p:
            a, c = pier; n = max(1, round(L / 3.6)); X = np.linspace(0, L, n + 1)
            for u, v, use, fl in ((z0, lo, "lobby", F0), (hi, z1, "library", F1)):
                for i in range(n):
                    with p.at(room=(seed + 7 * i) % 251, use=use, floor=fl) as q: q.panes([X[i], X[i + 1]], [u, v], .02, "glass_curtain", under=False)
            olive(p, 0, L, lo, hi); olive(p, a, c, z0, z1, 240)
    wall(st(-13.26, W), 188.85, -P0_ - 13.26, (-P0_ - 13.26, -P1_ - 13.26), 11); wall(st(P1_, W - .85), -81.15, W - .85 - 21.96, (-.85, 0), 29)
    for a, turn, L in ((st(-13.40, 26.2), -81.15, 1.1), (st(P1_, 22.10), 188.85, .95)):             # end walls
        with b.at(*a, 0, rot=turn) as p: olive(p, 0, L, z0, z1, 220)
    ring = [st(-13.26, 26.26), st(-23.23, 27.71), st(-22.54, 21.96), st(P1_, 21.96), st(P1_, W), st(-13.26, W)]
    up = [(*q, z0 + .01) for q in ring]; area = sum(a[0] * c[1] - a[1] * c[0] for a, c in zip(up, up[1:] + up[:1])); up = up if area > 0 else up[::-1]; b.poly(up, "wood_ipe", tint=90, lod=FINE); b.poly([(x, y, z1) for x, y, _ in up[::-1]], "paint_white", tint=104, lod=FINE)
    for w, xs in ((f, fins[0]), (g, fins[1])):
        with w.on(0, 0) as p:
            for x in xs: x = min(max(x, .08), w.L - .08); p.box(x - .035, x + .035, .07, .33, zk, z1, "spandrel_mint", tint=170, skip="FBTD", lod=FINE)
    t = np.array((-.9896, .1439)); n = np.array((-.1439, -.9896)); lamp = [np.array((-13.26, 26.26)) + t * u + n * d for u, d in ((.55, .9), (1.46, .9), (2.71, .9), (3.23, .9), (3.70, .9), (4.41, 1.0), (4.68, 1.0), (5.21, 1.2), (5.73, .8), (6.36, 1.4), (7.01, .7), (7.62, 1.2), (7.94, 1.0), (8.73, 1.2), (9.02, 2.0))] + [np.array((-22.2, 23.52))]
    for (U, V), z in zip(lamp, (267.36, 267.59, 267.13, 267.95, 267.27, 267.17, 267.48, 267.78, 267.61, 267.16, 267.32, 267.91, 267.45, 266.93, 267.19, 267.83)):
        with b.at(*st(U, V), h(z)) as p:
            p.revolve(Profile(0, -.052).to(.037, -.036).to(.05, 0).to(.036, .034).to(.014, .056), "lamp_glow", n=(6, 0, 0), caps=False, tol=(0, 0, 0)); p.pipe([(0, 0, .045), (0, 0, .16)], .016, PW, n=(4, 0, 0), caps=False, lod=FINE); p.pipe([(0, 0, .16), (0, 0, z1 - h(z))], .005, DK, n=(3, 0, 0), caps=False, lod=FINE)


def glass_corner(b):
    """Two-storey glass prow of the coffee shop with a crown of zinc in two steps."""
    K = [st(-13.26, 25.22), st(-13.26, 26.26), st(-23.23, 27.71), st(-22.54, 21.96), st(-21.48, 21.96)]; zk, zh, zz = h(264.83), h(273.30), h(273.95)
    w = b.walls(K, closed=False, z0=h(263.7), z1=zz, mat=ZN, name="glass corner", tint=240); w.zone(-20, zk, "cast_stone", 150); H = zh - zk; R = [(h(z) - zk) / H for z in (267.04, 268.67, 269.61, 272.35)]
    k = dict(cap=(.065, .10), hcap=(.07, .085), mat=PW, glass="glass_curtain", use="lobby", depth=.045, k=3, up=F1 - F0); f, g = w[1], w[2]; n = .03; see = dict(clear=(h(268.05) - zk, h(269.70) - zk))
    f.put(Storeys(f.L - 2 * n, H, cols=[(f.L - n - x) / (f.L - 2 * n) - n / (f.L - 2 * n) for x in (9.94, 9.39, 7.91, 7.30, 5.78, 4.27, 2.76, 2.16, .74)], rows=R, **k, **see), f.L / 2, zk, floor=F0)
    c = [(x - n) / (g.L - 2 * n) for x in (.73, 2.16, 2.67, 4.08, 5.11)]; g.put(Storeys(g.L - 2 * n, H, cols=c, rows=R, **k, **see), g.L / 2, zk, floor=F0); inside(b, f, g, ([0, *(f.L - n - x for x in (9.94, 9.39, 7.91, 7.30, 5.78, 4.27, 2.76, 2.16, .74)), f.L], [0, .73, 2.16, 2.67, 4.08, 5.11, g.L]), zk)
    for e in (w[0], w[3]): e.put(Storeys(e.L - 2 * n, H, cols=1, rows=R, **k), e.L / 2, zk, floor=F0)
    w.band(h(264.3), Profile(0, 0).to(.05, 0).to(.05, .50).to(.04, .515).to(0, .53), "cast_stone", tint=150)
    with g.on((4.08 + 5.11) / 2, zk) as p:                                                       # glass door to the terrace
        x = .47; p.box(-x - .03, x + .03, -.075, -.02, 0, .10, PW, skip="B", lod=FINE); p.frame(-x, x, .012, 2.17, (.09, .09, .2, .09), -.085, -.03, PW, lod=FINE, outer=-.03); p.pipe([(x - .045, -.14, .75), (x - .045, -.14, 1.65)], .014, AL, n=(8, 0, 0), lod=FINE); [p.pipe([(x - .045, -.14, z), (x - .045, -.085, z)], .008, AL, n=(5, 0, 0), caps=False, lod=FINE) for z in (.88, 1.52)]
        p.mark("door", 0, 0, F0 + .0 - zk, w=.95, button=False, reader=False, glass=True, h=2.2)
    for z0, z1, o, trim in ((h(273.30), h(273.95), 0, 0), (h(273.95), h(274.48), -.34, .72)):       # the crown: flat sheets with open joints, the upper row set back and shorter
        P = [np.array(p) for p in K]
        if o:
            d1 = (P[2] - P[1]) / np.linalg.norm(P[2] - P[1]); d2 = (P[3] - P[2]) / np.linalg.norm(P[3] - P[2]); n1, n2 = np.array((-d1[1], d1[0])), np.array((-d2[1], d2[0])); c = P[2] + (n1 + n2) * .34 / (1 + n1 @ n2); a, e = P[1] + n1 * .34 + d1 * trim, P[3] + n2 * .34 - d2 * trim
            back = lambda q, n: q + n * 1.6; Q = [back(a, n1), a, c, e, back(e, n2)]; u = b.walls(Q, closed=False, z0=z0 - .02, z1=z1, mat=ZN, name="crown", tint=246, collide=False); b.poly([(*q, z1) for q in Q], ZN, tint=230); sides = u
        else: sides = w
        for s in list(sides)[1:3]:
            m = max(1, round(s.L / 2.05))
            for i in range(m + 1): groove(s, u=min(max(s.L * i / m, .012), s.L - .012), a=z0 + .01, c=z1 - .01, w=.012, mat=DK, tint=128) if 0 < i < m else None
        for s in sides:
            with s.on() as p: p.box(-.0, s.L, -.012, 0, z1 - .02, z1 + .004, ZN, skip="B", tint=255, lod=FINE, bevel=0); p.box(0, s.L, -.014, 0, z0 - .004, z0 + .018, ZN, skip="B", tint=120, lod=FINE, bevel=0)
    b.poly([(*q, zz) for q in K], ZN, tint=230); b.shadow(*prism_mesh(np.array(K + [st(-13.4, 25.0)])[[0, 1, 2, 3, 4]], h(273.0), zz))      # the sun shines in


def street(b, q):
    s = b.walls([(44.1, 21.6), NWC, BEND, st(P0, 25.22), st(P1, 25.22), SC, st(-21.48, 17.74)], closed=False, z1=h(279.55), mat=WH, name="street"); end, far, A, por, B, se = s; U0 = 30.848; run = lambda U: (A, U0 - U) if U > P0 else (por, P0 - U) if U > P1 else (B, P1 - U)
    s.zone(h(276.17), h(279.6), CR, 66); up = lambda w: two_lights(w, h(276.49), h(278.77), h(277.95), sill=False, depth=.10, m=.07)
    for i, (a, c) in enumerate(UPPER): g, u = run((a + c) / 2); g.put(up(1.37), u, h(276.49), use="office")
    for a, c in UPPER_BEND: far.put(up(1.24), far.L - (a + c) / 2, h(276.49), use="office")
    for V in (23.885, 19.305): se.put(up(1.31), 25.22 - V, h(276.49), use="office")
    shelf = lambda w, z0: dict(extra=lambda p: sun_shelf(p, w, h(272.50) - z0), lights={(c, k): Pane(*a) for c in (0, 1) for k, a in ((0, ()), (1, ()), (2, (0, "paint_navy")), (3, (F1 - F0,)), (4, (F1 - F0,)))})
    for U, z in ((-9.14, 264.74), (-3.06, 264.74), (11.93, 265.53), (18.55, 265.53), (25.0, 265.53)): g, u = run(U); g.put(two_lights(2.55, h(z), h(273.39), [h(x) for x in (267.10, 268.15, 270.15, 272.50)], m=.09, sill=z < 265, depth=.13, use="library", **shelf(2.55, h(z))), u, h(z), floor=F0)
    for m in (3.26, 8.68, 14.27): far.put(two_lights(2.30, h(265.60), h(273.39), [h(x) for x in (267.10, 268.15, 270.15, 272.50)], m=.09, sill=False, depth=.13, use="library", **shelf(2.30, h(265.60))), far.L - m, h(265.60), floor=F0)
    por.put(Bay(), P0 - 4.415, h(270.12), floor=F1); portal(b, por, q)
    with por.on(P0 - 4.53) as p: p.box(-3.26, 3.26, -.045, 0, h(269.84), h(270.12), TAN, tint=176, skip="B", lod=MID, fall=.01)
    band = Profile(0, 0).to(.022, 0).to(.022, .168).to(.010, .176).to(.010, .188).to(.034, .194).to(.034, .305).to(0, .32); s.band(h(276.17), band, TAN, tint=160, gaps=[(por, P0 - 7.47, P0 - 1.36)])
    base = Profile(0, 0).to(.035, 0).to(.035, 1.0).to(.03, 1.008).to(0, 1.014)
    for g, z in ((far, 265.60), (A, 265.48), (B, 265.24)):
        g.zone(-20, h(z) - .1, TAN, 160); L0, L1 = (0, P1 - G0) if g is B else (0, g.L); s.band(h(z) - 1.008, base, TAN, sides=[g], tint=160, gaps=[(g, L1, g.L)] if L1 < g.L else [])
        groove(g, z=h(z) - .42, a=L0, c=L1, w=.007, mat=TAN, tint=70, y=-.0395); [groove(g, u=x, a=h(z) - 1.0, c=h(z), w=.007, mat=TAN, tint=70, y=-.0395) for x in np.arange(.9, L1 - .3, 1.22)]
    for g in (far, A, por, B, se):
        L1 = P1 - G0 if g is B else g.L; n = max(1, int(g.L / 1.35))
        for z in (269.68, 273.39, 275.69):
            if g is por and z < 270: continue
            groove(g, z=h(z), c=L1 if z < 274.4 else g.L, tint=52, w=.011)
        for i in range(1, n): u = g.L * i / n; g is por and P0 - 7.5 < u < P0 - 1.3 or groove(g, u=u, a=h(276.18), c=h(276.35), w=.006, mat=TAN, tint=70, y=-.026)
    s.band(h(278.785), Profile(0, 0).to(.018, 0).to(.018, .075).to(0, .085), CR, tint=84, lod=FINE)
    for U in (-11.98, -1.05, 10.2, 21.2): g, u = run(U); pipe_down(g, u, h(279.60), h(264.55), out=1.62, mat="hvac", tint=100, bend=(.42, .62))
    pipe_down(far, far.L - .20, h(279.60), h(264.55), out=1.62, mat="hvac", tint=100, bend=(.42, .62)); pipe_down(se, 7.33, h(279.60), h(264.60), out=1.62, mat="hvac", tint=100, bend=(.42, .62)); pipe_down(far, .22, h(279.60), h(264.40), out=1.62, mat="hvac", tint=100, bend=(.42, .62))
    s.band(h(264.02), HIGH, TAN, sides=[se], tint=160, gaps=[(se, 0, 25.22 - 21.90)]); glass_corner(b); return s


def street_eaves(b, r, s):
    end, far, A, por, B, se = s; ring = [(44.1, 22.0), NWC, BEND, SC, st(-21.476, 17.1), (31.0, 22.03)]; Zf = 279.66
    r.eaves([*map(tuple, ring)], drop=.09, slope=False, mat=FAS, fascia=Profile(-.17, -.12).to(-.17, -.165).to(-.13, -.165).to(-.005, .035).to(-.005, .07).to(-.06, .07), fascia_mat=FAS); b.sweep(r.rim(), Profile(0, -.088).to(-.11, -.088), FAS, closed=True, min_out=(0, 0, 0))
    k = dict(z=h(279.54), bw=.16, slope=.20, frieze=.31, groove_z=h(278.895), edge=1.67)
    under_eaves(A, 0, A.L, first=(U0S + 3.08) % 1.8288, step=1.8288, panel=(1.31, .95, .28), **k); under_eaves(por, 0, por.L, first=(P0 + 3.08) % 1.8288, step=1.8288, panel=(1.31, .95, .28), **k)
    under_eaves(B, 0, B.L, first=(P1 + 3.08) % 1.8288, step=1.8288, panel=(1.31, .95, .28), ends=(0, 1.67), **k); under_eaves(se, 0, 7.45, first=.19, step=1.77, panel=(1.05, 1.05, .28), **k)
    under_eaves(far, 0, far.L, first=(far.L - .8) % 1.8288, step=1.8288, panel=(1.31, .95, .28), ends=(1.67, 0), **k); under_eaves(end, .4, end.L, first=1.0, step=1.8288, panel=(1.31, .95, .28), **k)


U0S = 30.848
FT = h(263.7)                                                                              # foot of the walls at the stair


# ---------------------------------------------------------------------------------------------- railings, tower, stair
def railing(b, pos, posts, *, ht=1.04, inset=.115, step=.108, grab=None, seg=.5, ties=2):
    """Black steel railing along pos(s) = (x, y, z of the foot): square posts, a flat rail, in every field a frame of thin bars with pickets, tied to posts and rail. grab: side (+1 left, -1 right) of a second, round rail."""
    up = np.array((0, 0, 1.0)); a, c = posts[0], posts[-1]; S = np.linspace(a, c, max(2, int(np.ceil((c - a) / seg)) + 1)); P = np.array([pos(s) for s in S]); T = lambda s: unit2(np.asarray(pos(min(s + .05, c))) - pos(max(s - .05, a)))
    b.bar(P + up * ht, .05, .014, IRON, lod=FINE); k = np.unique(np.r_[np.arange(0, len(P), 6), len(P) - 1]); b.bar(P[k] + up * (ht - .03), .05, .07, IRON, lod=(1,), caps=False); b.bar(P[k] + up * .12, .02, .03, IRON, lod=(1,), caps=False)
    if grab: G = np.array([np.array(pos(s)) + np.array((-T(s)[1], T(s)[0], 0)) * .075 * grab + up * (ht - .13) for s in S]); b.pipe(G, .019, IRON, n=(6, 0, 0), lod=FINE)
    for s in posts:
        q = np.array(pos(s)); t = T(s); rot = float(np.degrees(np.arctan2(t[1], t[0])))
        with b.at(*q, rot=rot) as p:
            p.box(-.021, .021, -.021, .021, -.06, ht, IRON, skip="TD", lod=FINE, bevel=0); p.quad((-.03, 0, 0), (.03, 0, 0), (.03, 0, ht), (-.03, 0, ht), IRON, lod=(1,)); p.quad((.03, 0, 0), (-.03, 0, 0), (-.03, 0, ht), (.03, 0, ht), IRON, lod=(1,))
            if grab: p.box(-.006, .006, *sorted((0, .075 * grab)), ht - .155, ht - .143, IRON, lod=FINE, bevel=0)
    for s0, s1 in zip(posts, posts[1:]):
        x0, x1 = s0 + inset, s1 - inset; n = max(2, int(round((x1 - x0) / step))); Q = np.array([pos(x) for x in np.linspace(x0, x1, n + 1)]); t = T((s0 + s1) / 2); rot = float(np.degrees(np.arctan2(t[1], t[0]))); m = Q[[0, n // 2, n]]
        b._pickets(Q, .0065, .13, ht - .12, rot, IRON); b.bar(m + up * (ht - .12), .013, .013, IRON, lod=FINE, caps=False); b.bar(m + up * .13, .013, .013, IRON, lod=FINE, caps=False)
        for e, r in ((s0, Q[0]), (s1, Q[-1])):
            for z in (.30, ht - .27)[:ties]: b.bar([np.array(pos(e)) + up * z, r + up * z], .012, .012, IRON, lod=FINE, caps=False)
        b._pickets(m[1:2], .006, ht - .12, ht, rot, IRON)


def plaza_rail(b, a, c, ht=1.05):
    """Railing at the edge of the plaza: the panels of the stair railing, posts every 1.22 m (photos 1_Emory_OxfordRoad-Ext, wpm_0040, tour_7691)."""
    a, c = np.array(a, float), np.array(c, float); L = np.linalg.norm(c - a); e = (c - a) / L; railing(b, lambda s: a + e * s, list(np.linspace(0, L, max(1, int(round(L / 1.22))) + 1)), ht=ht, step=.122, seg=7.0, ties=1)
    b.collide([tuple(p) for p in (a, c, c + (0, 0, ht), a + (0, 0, ht))], [[0, 1, 2], [0, 2, 3], [2, 1, 0], [3, 2, 0]])


class near:
    """near(b).anything(...): drawn in the near and middle stage only."""
    def __init__(self, b): self.b = b
    def __getattr__(self, name):
        def call(*a, **k):
            with self.b.at(lod=MID) as p: return getattr(p, name)(*a, **k)
        return call


def fence(b, path, *, h=1.05, closed=False, **k):
    """The kit's handrail near by, two bars from farther away."""
    with b.at(lod=FINE) as p: p.handrail(path, h=h, mat=IRON, closed=closed, collide=True, **k)
    P = np.array(path, float); P = np.r_[P, P[:1]] if closed else P; [b.bar(P + (0, 0, z), .05, w, IRON, lod=(1,), caps=False) for z, w in ((h - .03, .07), (.12, .03))]


def unit2(v): v = np.asarray(v, float)[:2]; return v / max(np.hypot(*v), 1e-9)


HIGH = Profile(0, 0).to(.035, 0).to(.035, 1.45).to(.03, 1.458).to(0, 1.464)                  # plinth of the walls round the coffee terrace, 0.78 m above it: as high as the tables in front of it


def tower(b):
    """Stair tower: open loggia at the head of the curved stair, two windows, a slot of glass and a glass lantern."""
    P = [st(-21.48, 17.74), st(-24.73, 17.74), st(-24.73, 13.60), st(-21.48, 13.60)]; cut, fl, X = h(273.40), h(267.95), lambda *q: (*st(*q[:2]), q[2])
    lo = b.walls(P, closed=False, z1=cut, z0=h(263.5), mat=WH, name="loggia", thick=.30, inner=WH); up = b.walls(P, z1=h(282.02), z0=[cut, cut, cut, h(279.5)], mat=WH, name="tower"); f, g, r = lo; F, G, R, _ = up      # the fourth side stands free over the low roof between tower and hip
    f.put(Void(1.43, h(273.36) - fl, passage=False, depth=.30, reveal=WH), 1.735, fl); g.put(Void(1.83, h(273.29) - fl, depth=.30, reveal=WH), 2.165, fl); r.put(Void(1.0, h(272.10) - fl, depth=.30, reveal=WH), 1.28, fl)
    q = [(-21.50, 13.60), (-21.50, 17.72), (-24.73, 17.72), (-24.73, 13.60)]; b.poly([X(*p, fl + .008) for p in q], "stucco_tan", tint=30); b.collide_quad(*[X(*p, fl) for p in q]); b.poly([X(*p, h(273.37)) for p in q[::-1]], WH, tint=120)
    b.quad(X(-21.5, 17.5, fl), X(-21.5, 13.8, fl), X(-21.5, 13.8, h(273.37)), X(-21.5, 17.5, h(273.37)), WH); b.collide_quad(X(-21.5, 17.5, fl), X(-21.5, 13.8, fl), X(-21.5, 13.8, fl + 2.5), X(-21.5, 17.5, fl + 2.5))
    with b.at(*st(-22.9, 15.7), h(271.17)) as p: tube(p); p.pipe([(0, 0, 1.03), (0, 0, 2.19)], .012, AL, n=(6, 0, 0)); p.box(-.06, .06, -.06, .06, 2.17, 2.2, AL, skip="T", lod=FINE)
    with f.on(1.735, h(267.90)) as p: p.box(-.775, .775, -.03, .27, 0, .22, TAN, tint=176, skip="D", fall=.008)                                    # balcony
    a, e = np.array(X(-22.55, 17.67, h(268.12))), np.array(X(-23.88, 17.67, h(268.12))); L = np.linalg.norm(e - a); railing(b, lambda s: a + (e - a) * s / L, [0, L / 2, L], ht=.98, step=.10)
    with f.on(1.74, h(267.58)) as p: p.box(-.07, .07, -.10, 0, 0, .22, AL, skip="B", lod=FINE); p.mark("light", 0, -.2, 0, d=(0, 0, -1), light="wall")
    with f.on(2.32, h(267.68)) as p: p.camera("dome")
    F.put(two_lights(1.36, h(276.47), h(278.68), h(277.98), sill=False), 1.61, h(276.47), use="office"); G.put(Window(1.86, 2.21, Fixed(1, 1, 0), div_x=[-.16], div_z=[1.38], frame=.065, mullion=.08, mat=PW, depth=.12), 1.95, h(276.47), use="office")
    for s, u, w in ((F, 1.61, 1.36), (G, 1.95, 1.86)):
        with s.on(u, h(276.31)) as p: p.box(-w / 2 - .09, w / 2 + .09, -.03, .02, 0, .16, TAN, tint=140, skip="B", lod=MID, fall=.006)
    G.put(Window(1.77, h(282.02) - h(280.05), Fixed(1, 1, 0), div_x=[-.365, .575], div_z=[1.32], frame=.055, mullion=.08, mat=PW, depth=.18, glass="glass_curtain", sill=dict(h=.13, out=.03, ext=.08, mat=TAN)), 1.905, h(280.05), use="lobby")
    up.band(h(282.0), Profile(0, 0).to(.05, 0).to(.05, .125).to(-.2, .14), TAN, tint=150, gaps=[(G, 1.02, 2.79)]); b.poly([X(*p, h(282.105)) for p in ((-21.48, 13.6), (-21.48, 17.74), (-24.73, 17.74), (-24.73, 13.6))], "roof_membrane")
    for s in (f, g, r): groove(s, z=h(273.375), tint=52); groove(s, z=h(267.92), tint=52)
    for s in (F, G, R): groove(s, z=h(278.74), tint=52); groove(s, z=h(275.56), tint=52)
    groove(F, u=1.62, a=h(278.74), c=h(282.0), w=.009, tint=70)
    lo.band(h(264.02), HIGH, TAN, sides=[0], tint=160)
    # lantern
    Q = [st(-21.68, 17.54), st(-24.53, 17.54), st(-24.53, 13.85), st(-21.68, 13.85)]; w = b.walls(Q, z0=h(282.1), z1=h(284.14), mat=PW, name="lantern", shadow=False, collide=False)
    mid = lambda k: Fixed(1, [k], 0, muntin=.07); front = lambda s: Window(2.81, 2.0, Fixed(1, 1, 0), div_x=[s * -.685, s * .765], lights={(1, 0): mid(.74)}, frame=.05, mullion=.11, mat=PW, glass="glass_curtain", depth=.06, use="lobby")
    side = lambda gl: Window(3.65, 2.0, Fixed(1, 1, 0), div_x=[-.955, -.505, .435, .905], lights={(k, 0): mid(.80) for k in (1, 2, 3)}, frame=.05, mullion=.08, mat=PW, glass=gl, depth=.06, use="lobby")
    for s, o in zip(w, (front(1), side("glass_curtain"), front(-1), side("glass_curtain"))): s.put(o, s.L / 2, h(282.12), use="lobby")
    for d, z0, z1 in ((.07, 284.13, 284.28), (-.06, 284.28, 284.45)): b.extrude(offset_ring(np.array(Q), d), h(z0), h(z1), "hvac", tint=100, bottom=d > 0, bevel=0)
    for U, V in ((-22.0, 17.3), (-24.1, 17.3), (-24.1, 14.1)): b.pipe([X(U, V, h(284.4)), X(U, V, h(284.95))], .008, AL, n=(4, 0, 0), lod=FINE)


OUTER = [(-24.76, 13.84, 269.27), (-25.91, 14.35, 269.13), (-27.08, 14.78, 268.96), (-28.23, 15.26, 268.78), (-29.34, 15.84, 268.55), (-30.36, 16.55, 268.30), (-31.29, 17.39, 268.00), (-32.06, 18.37, 267.65), (-32.62, 19.49, 267.24), (-32.96, 20.69, 266.90), (-33.11, 21.93, 266.57),
         (-33.08, 23.18, 266.24), (-32.92, 24.42, 265.94), (-32.66, 25.64, 265.76), (-32.28, 26.83, 265.60), (-31.77, 27.97, 265.42), (-31.22, 29.09, 265.27), (-31.15, 29.81, 265.09), (-31.25, 30.14, 265.06), (-31.40, 30.56, 265.05), (-31.61, 30.97, 265.05), (-31.79, 31.36, 265.05), (-32.01, 31.78, 265.05)]   # inner top edge of the wall outside the stair: U, V, elevation; it runs out a third of a metre above the pavement
RAIL = [(-24.71, 16.54), (-25.51, 16.52), (-26.31, 16.59), (-27.09, 16.75), (-27.85, 17.02), (-28.55, 17.40), (-29.19, 17.88), (-29.75, 18.44), (-30.22, 19.09), (-30.57, 19.81), (-30.82, 20.57), (-30.96, 21.36), (-31.01, 22.16), (-30.99, 22.96), (-30.89, 23.75), (-30.73, 24.53), (-30.42, 25.30)]


def curve(P):
    """Smooth line through plan points: function of the distance along it, and its length."""
    from scipy.interpolate import CubicSpline
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]; return CubicSpline(s, P), s[-1]


def ribbon(b, A, z0, z1, mat, lod=ALL, tint=None, uv=None):
    """Upright strip over plan points A, seen from the right-hand side of the way."""
    A = np.asarray(A, float)[:, :2]; n = len(A); g = np.stack([np.c_[A, np.broadcast_to(z0, n)], np.c_[A, np.broadcast_to(z1, n)]], 1); s = np.r_[0, np.cumsum(np.hypot(*np.diff(A, axis=0).T))]; b.grid(g, mat, tint=tint, lod=lod, uv=np.stack([np.c_[s, g[:, k, 2]] for k in (0, 1)], 1) if uv is None else uv)


def stair(b, q):
    """Curved stair from the coffee terrace up to the loggia: 25 risers between a white wall with a marble coping and a black railing."""
    N, rise, fl, s0 = 25, .129, h(267.95), 1.20; O, LO = curve([(*st(u, v), h(z)) for u, v, z in OUTER]); R, LR = curve([st(u, v) for u, v in RAIL]); s1 = 11.99; g = (s1 - s0) / (N - 1); down = lambda s: fl - np.clip((s - s0) / g + 1e-9, 0, N) * rise   # nosing line
    T = lambda s: unit2(R(s, 1)); right = lambda s: np.array((T(s)[1], -T(s)[0])); D = O(np.linspace(0, LO, 1500)); at = lambda s: np.argmin(np.abs((D[:1060, :2] - R(s)) @ T(s)) + 50 * ((D[:1060, :2] - R(s)) @ right(s) > 0)); W = lambda s: D[at(s)][:2]
    left = lambda t: np.array((-O(t, 1)[1], O(t, 1)[0])) / np.hypot(*O(t, 1)[:2]); tread, KW = "stucco_tan", dict(bevel=0)
    S = [0.0] + [s0 + k * g for k in range(N)]; I = [R(s) + right(s) * .09 for s in S]; E = [R(s) + right(s) * .115 for s in S]; out = lambda s: W(s) - right(s) * .10; Ou = [out(s) for s in S]; Z = [fl - rise * k for k in range(N + 1)]                       # Z[k]: level above riser k
    up3 = lambda p, z: (p[0], p[1], z)
    for k in range(N):
        a, c = E[k], E[k + 1]; oa, oc = Ou[k], Ou[k + 1]; z = Z[k]; tn = 40 + (k * 37) % 19; bk = T(S[k]) * (.034 if k else 0.); b.quad(up3(a - bk, z), up3(c, z), up3(oc, z), up3(oa - bk, z), tread, tint=tn, lod=FINE)      # each tread reaches below the nosing above it, up to the riser
        e = [up3(p, zz) for p, zz in ((c, z - .05), (oc, z - .05), (oc, z), (c, z))]; b.quad(*e, tread, tint=tn - 16, lod=FINE); back = -np.array((*T(S[k + 1]), 0)) * .028; b.quad(*[np.array(up3(p, zz)) + back for p, zz in ((I[k + 1], z - rise), (oc, z - rise), (oc, z - .045), (I[k + 1], z - .045))], tread, tint=6, lod=FINE)
        b.quad(up3(a, z - .05), up3(c, z - .05), up3(c, z), up3(a, z), tread, tint=tn - 10, lod=FINE)                                                                            # end of the slab over the stringer
    fine = np.linspace(0, s1 + .05, 27); low = lambda s: np.maximum(down(s) - (.33 if s < s0 - .3 else .45), FT)
    for lv, X in (((0,), S), ((1,), [0, s0, s0 + 8 * g, s0 + 16 * g, S[-1]]), ((2,), [0, s0 + 10 * g, S[-1]])):                                                             # stringer and the wall under it
        i, w = np.array([R(s) + right(s) * .09 for s in X]), np.array([R(s) + right(s) * .04 for s in X]); zl = np.array([low(s) for s in X])
        if lv == (0,):
            for k in range(N): b.quad(up3(i[k], zl[k]), up3(i[k + 1], zl[k + 1]), up3(i[k + 1], Z[k] - .05), up3(i[k], Z[k] - .05), WH, tint=136, lod=lv)
            ribbon(b, w, FT, zl, WH, lod=lv); b.grid(np.stack([np.c_[w, zl], np.c_[i, zl]], 1), WH, lod=lv)
        else:
            top = np.array([down(s) for s in X]) - .03; ribbon(b, i, FT, top, WH, lod=lv); o = np.array([out(s) for s in X]); b.grid(np.stack([np.c_[i, top], np.c_[o, top]], 1), tread, tint=40, lod=lv)
    for a, c in zip([0, s0, s0 + 6 * g, s0 + 12 * g, s0 + 18 * g], [s0, s0 + 6 * g, s0 + 12 * g, s0 + 18 * g, s1 + g]):
        za, zc = float(down(a)), max(float(down(c)), h(264.70)); b.collide_quad(up3(R(a) + right(a) * .09, za), up3(R(min(c, LR)) + right(min(c, LR)) * .09, zc), up3(out(min(c, LR)), zc), up3(out(a), za))
        A, B = R(a), R(min(c, LR)); b.collide([up3(A, FT - .1), up3(B, FT - .1), up3(B, zc + 1.05), up3(A, za + 1.05)], [[0, 1, 2], [0, 2, 3], [2, 1, 0], [3, 2, 0]])
    b.collide([up3(R(LR), h(264.4)), up3(R(s1), h(264.4)), up3(R(s1), h(265.75)), up3(R(LR), h(265.75))], [[0, 1, 2], [0, 2, 3], [2, 1, 0], [3, 2, 0]])
    # the wall outside, its marble coping and the rounded end by the pavement
    m = LO - 4.6
    for lv, n in (((0,), 46), ((1,), 11), ((2,), 4)):
        t = np.linspace(0, LO, n); t[np.argmin(np.abs(t - m))] = m; k = int(np.argmin(np.abs(t - m))); A = np.array([O(x)[:2] + left(x) * .04 for x in t]); B = np.array([O(x)[:2] + left(x) * .39 for x in t]); z = O(t)[:, 2] - .10; lo = np.where(np.arange(n) < k, FT, FT)
        ribbon(b, A[:k + 1], lo[:k + 1], z[:k + 1], WH, lod=lv); ribbon(b, A[k:], lo[k:], z[k:], "marble_cloud", lod=lv, tint=150); ribbon(b, B[:k + 1][::-1], lo[:k + 1][::-1], z[:k + 1][::-1], WH, lod=lv); ribbon(b, B[k:][::-1], lo[k:][::-1], z[k:][::-1], "marble_cloud", lod=lv, tint=150)
        b.quad((*A[-1], lo[-1]), (*B[-1], lo[-1]), (*B[-1], z[-1]), (*A[-1], z[-1]), "marble_cloud", tint=150, lod=lv)
    t = np.linspace(0, LO, 47); b.sweep(O(t), Profile(-.43, -.10).to(0, -.10).to(0, 0).to(-.43, 0).to(-.43, -.10), "marble_cloud", tint=150, tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, .05, .5), bevel=0, lod=MID)
    with b.at(lod=FINE) as p:                                                                                                                                                     # joints of the coping and of the marble at the end
        for x in np.arange(1.2, LO - .3, 1.55): a, c = O(x), O(x) + np.r_[left(x) * .43, 0]; d = np.r_[unit2(O(x, 1)), 0] * .005; p.quad(a - d + (0, 0, .002), a + d + (0, 0, .002), c + d + (0, 0, .002), c - d + (0, 0, .002), GR, tint=60)
    for a, c in zip(np.linspace(0, LO, 13), np.linspace(0, LO, 13)[1:]):
        pa, pc = O(a), O(c); b.collide([(*pa[:2], FT), (*pc[:2], FT), tuple(pc), tuple(pa)], [[0, 1, 2], [0, 2, 3]]); qa, qc = pa[:2] + left(a) * .43, pc[:2] + left(c) * .43; b.collide([(*qc, FT), (*qa, FT), (*qa, pa[2]), (*qc, pc[2])], [[0, 1, 2], [0, 2, 3]]); b.collide([tuple(pa), tuple(pc), (*qc, pc[2]), (*qa, pa[2])], [[0, 1, 2], [0, 2, 3]])
    b.shadow(*strip_mesh([O(x)[:2] for x in np.linspace(0, LO, 9)], [O(x)[:2] + left(x) * .43 for x in np.linspace(0, LO, 9)], FT, [O(x)[2] for x in np.linspace(0, LO, 9)]))
    # handrail on the wall, railing on the open side
    hs = np.linspace(s0 - .5, s1 + .3, 20); H = np.array([(*(W(s) + right(s) * .075), down(s) + .92) for s in hs]); b.pipe(H, .019, IRON, n=(6, 0, 0), lod=FINE); b.pipe(H[::4], .02, IRON, n=(0, 3, 0), lod=(1,))
    for s in np.arange(s0 - .2, s1 + .2, 1.3):
        a, z = W(s), float(down(s)) + .92; t = T(s)
        with b.at(*a, z, rot=float(np.degrees(np.arctan2(-t[1], -t[0])))) as p: p.pipe([(0, -.075, -.015), (0, -.06, -.07), (0, .05, -.07)], .008, IRON, n=(4, 0, 0), caps=False, lod=FINE); p.disc(0, .0, -.07, .032, .008, IRON, 8)
    posts = [.03] + list(np.linspace(s0 + .02, s1 - .1, 9)) + [LR]; railing(b, lambda s: (*R(s), float(down(s)) if s < s1 else h(264.70)), posts, grab=1, ht=1.03)
    e = s1 - .03; ring = [tuple(R(s)) for s in np.linspace(0, e, 14)] + [tuple(O(t)[:2] + left(t) * .2) for t in np.linspace(np.linspace(0, LO, 1500)[at(e)], 0, 16)]; b.pit(ring, h(264.1), open=False)    # it ends behind the lowest riser, the terrace runs up to it


def strip_mesh(A, B, z0, z1):
    """Closed solid over the strip between two lines of plan points (A on the right of the way, B on the left), top at z1 (one height per point)."""
    A, B = np.asarray(A), np.asarray(B); n = len(A); z1 = np.broadcast_to(z1, n); P = np.r_[np.c_[A, np.full(n, z0)], np.c_[A, z1], np.c_[B, np.full(n, z0)], np.c_[B, z1]]; I = []
    q = lambda a, b, c, d: I.extend(([a, b, c], [a, c, d]))
    for i in range(n - 1): q(i, i + 1, n + i + 1, n + i); q(2 * n + i + 1, 2 * n + i, 3 * n + i, 3 * n + i + 1); q(n + i, n + i + 1, 3 * n + i + 1, 3 * n + i); q(2 * n + i, 2 * n + i + 1, i + 1, i)
    q(2 * n, 0, n, 3 * n); q(n - 1, 3 * n - 1, 4 * n - 1, 2 * n - 1); return P, np.array(I)


def forecourt(b, q):
    """Seat wall of cream stone in front of the coffee terrace, low wall of white stone along the pavement beyond the stair."""
    a, c = st(-22.0, 29.82), st(-28.34, 29.82); P = np.array([a, c]); top, foot = h(265.25), h(264.2)
    w = b.walls([st(-22.0, 30.0), st(-28.34, 30.0), st(-28.34, 29.62), st(-22.0, 29.62)], z0=foot, z1=top - .12, mat="cast_stone", name="seat wall", tint=150)
    ring = np.array([st(-22.0, 30.0), st(-28.34, 30.0), st(-28.34, 29.62), st(-22.0, 29.62)]); b.sweep(ring, Profile(0, -.12).to(.035, -.115).to(.04, -.09).to(.04, -.02).to(.03, 0), "cast_stone", z=top, closed=True, tint=162, lod=MID); o = offset_ring(ring, .03); b.poly(np.c_[o, np.full(4, top)], "cast_stone", tint=166)
    for s in (w[0], w[2]): [groove(s, u=u, a=h(264.4), c=top - .12, w=.009, tint=60) for u in np.arange(1.63, 6.4, 1.63)]
    # planted bed between the terrace and the white wall of the stair, from the corner of the tower to the foot of the railing: pale kerb, flush but for a few centimetres (photo 1_Emory_OxfordRoad-Ext)
    a = np.radians(124.85); L = lambda P: (np.array(P) - (-222, -152)) @ np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    b.sweep(L([(-217.80, -182.24), (-217.88, -183.60), (-217.94, -185.00), (-217.95, -186.90), (-217.90, -188.60), (-217.99, -189.25), (-218.15, -189.80), (-218.38, -190.45), (-218.66, -191.12)]), Profile(-.08, -.4).to(-.08, .05).to(-.07, .06).to(.07, .06).to(.08, .05).to(.08, -.4), "cast_stone", z=h(264.72), tint=170, bevel=0, lod=MID)
    near(b).garden_wall([st(-32.9, 33.05), st(-36.5, 33.05), st(-41.0, 33.05)], [h(265.20), h(265.17), h(265.14)], "marble_ashlar_calm", thick=.36, base=h(264.0), coping=.12, coping_mat="marble_cloud")


# ---------------------------------------------------------------------------------------------- the sides that face the deck
def middle(b):
    """Wall between tower and campus wing: a flat arch in front of the parking deck, two windows."""
    m = b.walls([st(-21.48, 13.60), (-21.45, 10.42), (-21.45, YB), (XA, YB)], closed=False, z1=[h(281.05), h(281.05), h(280.52)], z0=[h(263.6), h(264.0), h(267.0)], mat=WH, name="middle"); a, f, _ = m; u = lambda v: 10.42 - v; zb = h(269.25)
    f.put(Void(12.88, h(273.96) - zb, shape="segment", rise=1.16, passage=False, depth=.45, reveal=WH, segs=(24, 10, 4)), u(3.93), zb)
    for v in (0.0, 2.8): f.put(Window(1.05, 3.35, Fixed(1, 1, 0), div_z=[2.45], frame=.065, mullion=.08, mat=PW, depth=.12, sill=dict(h=.14, out=.03, ext=.08, mat=TAN)), u(v), h(275.50), use="office")
    with f.on(u(3.93)) as p:                                                                             # the deck behind it: floor slab, columns, dark depth
        zt, y1 = h(274.0), 6.0; p.quad((-6.44, y1, zb - .6), (6.44, y1, zb - .6), (6.44, y1, zt), (-6.44, y1, zt), "shadow_void"); p.quad((-6.44, .45, zb), (6.44, .45, zb), (6.44, y1, zb), (-6.44, y1, zb), "concrete_stained", tint=20)
        p.quad((-6.44, y1, zt), (6.44, y1, zt), (6.44, .45, zt), (-6.44, .45, zt), "concrete_smooth", tint=10); p.quad((-6.44, .45, zb), (-6.44, y1, zb), (-6.44, y1, zt), (-6.44, .45, zt), "concrete_smooth", tint=10); p.quad((6.44, y1, zb), (6.44, .45, zb), (6.44, .45, zt), (6.44, y1, zt), "concrete_smooth", tint=10)
        p.box(-6.44, 6.44, 1.1, y1, h(270.85), h(271.2), "concrete_smooth", tint=60, skip="BLR", lod=MID); p.box(-6.44, 6.44, 1.15, 1.25, h(271.2), h(271.95), "concrete_smooth", tint=70, skip="BLRD", lod=MID)
        for x in (-3.2, 3.2): p.box(x - .3, x + .3, 1.3, 1.9, zb, zt, "concrete_smooth", tint=60, skip="BTD", lod=MID)
        for x in np.arange(-6.2, 6.3, .62): p.quad((x - .005, .30, zb), (x + .005, .30, zb), (x + .005, .30, zt), (x - .005, .30, zt), "metal_panel_dark", lod=FINE)
        for z in np.arange(zb + .3, zt, .5): p.quad((-6.44, .305, z - .005), (6.44, .305, z - .005), (6.44, .305, z + .005), (-6.44, .305, z + .005), "metal_panel_dark", lod=FINE)
        for x in (-1.0, 4.4): p.box(x - .3, x + .3, 3.0, 3.2, h(270.72), h(270.84), "lamp_amber", lod=FINE, skip="TB"); p.mark("light", x, 2.6, h(270.6), d=(0, -1, -1), light="wall")
    b.pit([(-21.42, -2.5), (-15.4, -2.5), (-15.4, 10.3), (-21.42, 10.3)], h(268.2), open=False)
    for z in (275.35, 274.28): groove(f, z=h(z), tint=52); groove(a, z=h(z), tint=52)
    band = Profile(0, 0).to(.02, 0).to(.02, .205).to(.012, .21).to(.02, .215).to(.02, .355).to(0, .365); m.band(h(280.17), band, TAN, tint=112)
    with f.on(12.75, h(273.75)) as p: p.wall_light("flood", mat="hvac")
    return m


def block(b):
    """North-west end: cream stucco with white panels, tall windows, the service court with its dock."""
    m = b.walls([(XB, YB), (XB, -1.45), (44.1, -1.45), (44.1, BY), (44.1, 21.6)], closed=False, z1=[h(281.05)] * 3 + [h(283.27)], mat=CR, name="block", tint=80); e, n, w, k = m; band = Profile(0, 0).to(.022, 0).to(.022, .205).to(.012, .21).to(.022, .215).to(.022, .355).to(0, .365); m.band(h(280.07), band, TAN, tint=140)
    for x, c in ((32.2, 1.0), (36.80, 1.21), (41.39, 1.22)): n.put(Panel(c, 2.88, WH, depth=.03, reveal=CR), x - XB, h(275.70))
    # no windows below the white fields: on the oblique photograph of 2024 this wall is plain down to 9 m under the flat roof
    r = n.recess(Void(6.4, h(271.0) - h(268.25), depth=1.6, reveal="concrete_smooth", passage=False), 29.6 - XB, h(268.25), mat="concrete_smooth")
    r.put(Door(3.0, 2.55, leaves=1, leaf=Leaf("p", (), handle=None, hardware=False), mat="metal_panel_light", kind="service", reader=False), r.L / 2 - 1.2, h(268.25)); r.put(Door(1.0, 2.15, leaves=1, leaf=Leaf("p", (), handle="lever"), mat="paint_grey", kind="service", reader=True), r.L / 2 + 1.9, h(268.25))
    b.quad(*[(x, y, h(268.262)) for x, y in ((26.4, -1.55), (32.8, -1.55), (32.8, .2), (26.4, .2))], "step_concrete"); b.collide_quad(*[(x, y, h(268.25)) for x, y in ((26.4, -1.55), (32.8, -1.55), (32.8, .2), (26.4, .2))])
    tall = lambda: two_lights(1.60, h(271.30), h(279.0), [h(x) for x in (273.40, 275.15, 277.0)], depth=.14, use="office", lights={(c, j): Pane(*a) for c in (0, 1) for j, a in ((0, ()), (1, (0, "glass_dark")), (2, (F2 - F1,)), (3, (F2 - F1,)))})
    for v in (2.8, 7.4, 11.8, 16.4): w.put(tall(), v + 1.45, h(271.30), floor=F1)
    for s in (n, w, k): groove(s, z=h(275.35), tint=52); groove(s, z=h(270.7), tint=52)
    return m


def dock(b, end):
    """Service court under the north-west end: two roller doors, a door with steps, retaining walls and a railing (seen from the air only)."""
    fl = h(263.45); roll = lambda: Door(3.0, 3.0, leaves=1, leaf=Leaf("p", (), handle=None, hardware=False), mat="metal_panel_light", kind="service", reader=False)
    for y in (24.0, 27.6): end.put(roll(), y - 21.6, fl + 1.15)
    with end.on(0, 0) as p:
        for y in (24.0, 27.6):
            for s in (-1, 1): p.box(y - 21.6 + s * 1.25 - .12, y - 21.6 + s * 1.25 + .12, -.14, 0, fl + .72, fl + 1.12, "paint_black", skip="B", lod=FINE, bevel=0)
            p.box(y - 21.6 - 1.7, y - 21.6 + 1.7, -.9, 0, fl + 4.35, fl + 4.5, "metal_panel_light", skip="B", lod=MID, bevel=0)
    near(b).garden_wall([(54.0, 35.5), (54.0, 26.5), (54.0, 17.6)], [h(264.3), h(265.35), h(266.6)], "concrete_formed", thick=.35, base=h(262.9), coping=.1, coping_mat="step_concrete"); near(b).garden_wall([(54.0, 17.6), (44.2, 17.6)], h(266.7), "concrete_formed", thick=.35, base=h(262.9), coping=.1, coping_mat="step_concrete")
    near(b).garden_wall([(44.25, 29.7), (44.25, 33.4)], h(264.62), "concrete_formed", thick=.3, base=h(262.9), coping=.1, coping_mat="step_concrete"); fence(b, [(44.25, 29.9, h(264.62)), (44.25, 33.3, h(264.62))], kind="pickets", h=1.05)
    for x in (45.0, 53.2):
        with b.at(x, 28.6, h(263.45)) as p: p.bollard(h=1.0, r=.075, mat="bronze_ochre")
    court_roof(b)


def court_roof(b):
    """Flat roof over the south end of the service court: a clean plane in the lidar of 2018, 268.30 at y 14.0 to 268.60 at y 19.05, from the wall of the block to x 54.95, and a pale rectangle in the shade of the aerial of 2025.
    A wall 1 m high above the ground runs along its south and east side (lidar, 267.6). What carries the roof and what it covers is not known: posts, and dark under it."""
    X0, X1, Y0, Y1, D, V = 44.1, 54.95, 14.0, 19.05, .28, "shadow_void"; z = lambda y: h(268.30) + .0594 * (y - Y0); u = lambda y: z(y) - D; q = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
    b.poly([(*p, z(p[1])) for p in q], "roof_membrane_grey", tint=140); b.poly([(*p, u(p[1])) for p in q[::-1]], "metal_panel_light", lod=MID)
    for p, r in zip(q, q[1:]): b.quad((*p, u(p[1])), (*r, u(r[1])), (*r, z(r[1])), (*p, z(p[1])), "metal_panel_light")
    b.box(X0, 55.75, 13.5, 14.1, h(266.0), h(267.6), "concrete_formed", skip="DBL", bevel=0, collide=True); b.box(X1, 55.75, 14.1, 18.2, h(265.4), h(267.55), "concrete_formed", skip="DF", bevel=0, collide=True)
    b.quad((X0, 14.2, h(267.4)), (54.6, 14.2, h(267.4)), (54.6, 14.2, u(14.2)), (X0, 14.2, u(14.2)), V); b.quad((54.6, 14.2, h(265.9)), (54.6, 17.72, h(265.9)), (54.6, 17.72, u(17.72)), (54.6, 14.2, u(14.2)), V)
    b.quad((54.6, 17.72, h(266.65)), (X0, 17.72, h(266.65)), (X0, 17.72, u(17.72)), (54.6, 17.72, u(17.72)), V)
    for x, g in ((47.35, 262.9), (50.7, 262.9), (54.0, 266.0)): b.box(x - .14, x + .14, 18.61, 18.89, h(g), u(18.61), "concrete_smooth", skip="DT", bevel=0, lod=MID, collide=True)
    b.box(X0, 54.3, 18.6, 18.9, u(18.6) - .24, u(18.6), "metal_panel_light", skip="TL", bevel=0, lod=MID)


def roofs(b):
    """What lies behind the tiled wings: the flat roof with its dark flashing, the rear slope of the street wing, bulkhead, penthouse, chimney."""
    zr = h(280.6); ring = [(-21.45, -2.7), (25.3, -2.7), (25.3, -1.45), (44.1, -1.45), (44.1, BY), (BX, BY), (BX, 21.96), (31.0, 22.03), st(-6, 17.1), st(-6, 12.4), st(-19.1, 12.4), st(-19.1, 13.6), st(-21.48, 13.6), (-21.45, 10.42)]
    b.poly([(*p, zr) for p in ring], "roof_tpo", tint=24); X = lambda U, V, z: (*st(U, V), h(z))
    for path in ([st(-21.48, 13.60), (-21.45, 10.42), (-21.45, YB)], [(XB, YB), (XB, -1.45), (44.1, -1.45), (44.1, BY)]):                                                         # parapets: inner face and dark flashing
        b.sweep(path, Profile(-.30, -.45).to(-.30, .02).to(-.33, .02).to(-.33, .11).to(.03, .11).to(.03, 0).to(0, 0), "paint_charcoal", z=h(281.05), tint=110, bevel=0, lod=MID)
        b.sweep(path, Profile(-.30, -.45).to(-.30, .11).to(.03, .11), "paint_charcoal", z=h(281.05), tint=110, bevel=0, lod=FAR, min_out=(0, 0, 0), tol=(0, 0, 0))
    # rear side of the street wing: white wall, at its south-east end a hip that comes down behind the tower
    q = b.walls([st(-6.0, 17.1), (31.0, 22.03), (44.1, 21.9)], closed=False, z0=zr - .1, z1=h(282.88), mat=WH, name="street rear", shadow=False, thrift=True)
    b.quad((44.1, 21.97, h(279.7)), (31.0, 22.08, h(279.7)), (31.0, 22.08, h(282.88)), (44.1, 21.97, h(282.88)), WH); b.quad((44.1, 21.58, h(279.4)), (44.1, 22.03, h(279.4)), (44.1, 22.03, h(283.27)), (44.1, 21.58, h(283.27)), CR, tint=80)      # its street side above the hip of the tiled roof, and the gap to the block beside it
    T = "roof_tile"; b.poly([X(-6, 12.4, 281.43), X(-6, 17.1, 282.95), X(-13.35, 17.1, 282.95), X(-18.05, 12.4, 281.43)], T); b.poly([X(-18.05, 12.4, 281.43), X(-13.35, 17.1, 282.95), X(-19.1, 17.1, 281.05), X(-19.1, 12.4, 281.05)], T)
    w = b.walls([st(-19.1, 17.1), st(-19.1, 12.4), st(-6, 12.4), st(-6, 17.1)], closed=False, z0=[h(279.85), zr - .1, zr - .1], z1=[h(281.04), h(281.33), h(281.33)], mat=WH, name="hip walls", shadow=False); w[2].gable((0, h(281.33)), (w[2].L, h(282.88)))
    b.poly([X(-19.1, 13.6, 279.9), X(-19.1, 17.1, 279.9), X(-21.48, 17.1, 279.9), X(-21.48, 13.6, 279.9)], "roof_tpo", tint=24)
    b.quad(X(-21.48, 17.1, 279.85), X(-19.1, 17.1, 279.85), X(-19.1, 17.1, 281.04), X(-21.48, 17.1, 280.25), WH); b.quad(X(-19.1, 13.9, 279.85), X(-21.48, 13.9, 279.85), X(-21.48, 13.9, 280.62), X(-19.1, 13.9, 280.62), WH)      # under the edge of the hip, and the inner side of the outer wall
    # higher part at the north-west end: sunk roof behind a low parapet, open at the back where the tiles reach its level
    zb = h(282.85); zp = h(283.27); b.poly([(BX + .3, BY + .3, zb), (43.8, BY + .3, zb), (43.8, 21.95, zb), (BX + .3, 21.95, zb)], "roof_tpo", tint=24)
    b.walls([(BX, 22.0), (BX, BY), (44.1, BY)], closed=False, z0=zr - .1, z1=zp, mat=WH, name="bulkhead", shadow=False)
    for x0, x1, y0, y1, sk in ((BX, 44.1, BY, BY + .3, "DFLR"), (BX, BX + .3, BY + .3, 22.0, "DLF"), (43.8, 44.1, BY + .3, 22.03, "DRF"), (37.4, 43.8, 21.73, 22.03, "DR")):
        b.box(x0, x1, y0, y1, zb - .02, zp, WH, skip=sk, bevel=0); b.box(x0 - .03, x1 + .03, y0 - .03, y1 + .03, zp, zp + .07, "metal_seam_white", skip="D", lod=FINE, bevel=0)
    louvres(b, q[0]); slatted(b, zr)
    # chimney of the campus wing with two flues, lightning rods on the ridge
    b.box(-7.50, -6.27, -9.67, -6.14, h(283.2), h(286.24), WH, skip="D", tint=120); b.box(-7.55, -6.22, -9.72, -6.09, h(286.24), h(286.36), "paint_charcoal", bevel=0, lod=MID)
    b.box(-7.42, -6.35, -9.58, -6.23, h(286.36), h(286.42), "metal_panel_light", skip="D", bevel=0, lod=MID); zt = lambda y: 2.495 + (min(y, -15.3 - y) + 13.35) * .4964                 # cap plate; zt: tiles beside the chimney
    for y in (-9.0, -6.9):
        with b.at(-6.85, y, h(286.42), lod=MID) as p:
            p.revolve(Profile(.145, 0).to(.145, .43).to(.205, .44).to(.205, .465).to(.10, .47).to(.10, .60).to(.205, .605).to(.205, .635).to(0, .65), AL, n=(14, 5, 0), tol=(0, .3, .5), tint=112); p.pipe([(0, 0, .64), (0, 0, .92)], .007, AL, n=(4, 0, 0), lod=FINE)
    for x in (-7.2, -6.45): [b.pipe([(x, y, h(286.4)), (x, y, h(286.66))], .006, AL, n=(4, 0, 0), lod=FINE) for y in (-9.45, -6.35)]
    CB, k = "copper_brown", .16; b.quad((-7.52, -9.70, zt(-9.7) - .05), (-6.25, -9.70, zt(-9.7) - .05), (-6.25, -9.70, zt(-9.7) + k), (-7.52, -9.70, zt(-9.7) + k), CB, lod=FINE)      # copper flashing
    for x, ys in ((-6.25, (-9.70, -7.65, -6.1)), (-7.52, (-6.1, -7.65, -9.70))): [b.quad((x, a, zt(a) - .05), (x, c, zt(c) - .05), (x, c, zt(c) + k), (x, a, zt(a) + k), CB, lod=FINE) for a, c in zip(ys, ys[1:])]
    for x in np.arange(-17.2, 21.5, 5.34): b.pipe([(x, -7.65, h(285.2)), (x, -7.65, h(285.95))], .008, AL, n=(4, 0, 0), lod=FINE)


def louvres(b, f):
    """Three dark air grilles in the white wall behind the street wing (oblique photograph of 2024)."""
    for u, w in ((8.1, 1.2), (10.45, 1.25), (13.0, 1.5)): f.put(Window(w, .75, Louver(pitch=.11, mat="louver"), frame=.05, mat="metal_panel_dark", depth=.10, lod2=False), u, h(280.78))


def slatted(b, zr):
    """Enclosure of the air handlers: louvred walls, over them a roof of broad slats 0.7 m wider on every side that lets light through (lidar 2018: double returns, edges +-0.1 m; aerial of 2025: pale, dark lines every 0.95 m)."""
    X0, X1, Y0, Y1, z0, z1, MT = -2.42, 5.47, .22, 8.06, h(283.26), h(283.50), "metal_panel_light"
    w = b.walls([(-1.75, .9), (4.65, .9), (4.65, 7.35), (-1.75, 7.35)], z0=zr, z1=z0, mat=MT, name="penthouse", thrift=True)
    for f in w:
        n = 2; s = f.L / n
        for k in range(n): f.put(Window(s - .5, 1.9, Louver(pitch=.16, mat="louver", blade=.12), frame=.05, mat=MT, depth=.13, lod2=False), (k + .5) * s, zr + .42)
    for a in ((X0, X1, Y0, Y0 + .16, "DB"), (X0, X1, Y1 - .16, Y1, "DF"), (X0, X0 + .16, Y0 + .16, Y1 - .16, "DFB"), (X1 - .16, X1, Y0 + .16, Y1 - .16, "DFB")): b.box(*a[:4], z0, z1, MT, skip=a[4].replace("D", ""), bevel=0, lod=MID)
    b.box(X0, X1, Y0, Y1, z0, z1 - .03, MT, bevel=0, lod=FAR)
    b.quad((X0 + .16, Y0 + .16, z0 + .02), (X1 - .16, Y0 + .16, z0 + .02), (X1 - .16, Y1 - .16, z0 + .02), (X0 + .16, Y1 - .16, z0 + .02), "metal_panel_dark", lod=MID); b.quad((X0 + .16, Y1 - .16, z0 + .01), (X1 - .16, Y1 - .16, z0 + .01), (X1 - .16, Y0 + .16, z0 + .01), (X0 + .16, Y0 + .16, z0 + .01), "metal_panel_dark", lod=MID)
    n = 8; s = (Y1 - Y0 - .32) / n
    for k in range(n):
        y = Y0 + .16 + k * s; m = 3
        b.quad((X0 + .16, y + .10, z1 - .05), (X1 - .16, y + .10, z1 - .05), (X1 - .16, y + s - .10, z1 - .05), (X0 + .16, y + s - .10, z1 - .05), MT, lod=(1,), tint=108)
        for j in range(m): a = y + .10 + j * (s - .20) / m; b.quad((X0 + .16, a, z1 - .13), (X1 - .16, a, z1 - .13), (X1 - .16, a + (s - .20) / m + .02, z1 - .02), (X0 + .16, a + (s - .20) / m + .02, z1 - .02), MT, lod=FINE); b.quad((X0 + .16, a + (s - .20) / m + .02, z1 - .025), (X1 - .16, a + (s - .20) / m + .02, z1 - .025), (X1 - .16, a, z1 - .135), (X0 + .16, a, z1 - .135), MT, lod=FINE)
    for x in (.9, 2.15): b.box(x - .05, x + .05, Y0 + .16, Y1 - .16, z1 - .02, z1 + .03, MT, skip="DFB", bevel=0, lod=MID)


def deck(b):
    """Edges of the visitors' parking deck under the plaza: open bays and the car entrance on the south-east side, a plain wall on the north-west side.
    The plaza itself is drawn ground; the model brings its edge, 1.05 m wide, and below that the first metre of the deck, dark behind."""
    x, z0, fl, zt, CO = -20.75, h(269.0), h(271.20), h(274.10), "concrete_stained"; f, = b.walls([(x, -12.27), (x, -48.75)], closed=False, z1=[h(275.53)], z0=[z0], mat=CO, name="deck", tint=100); s, r = b.walls([(-27.36, -48.75), (-30.05, -48.75), (-30.05, -43.5)], closed=False, z1=[h(275.2), h(271.6)], z0=[h(270.4), h(270.4)], mat=CO, name="yard wall", tint=100); r.gable((0, h(272.5))); u = lambda v: -12.27 - v
    bays = [(-12.75, -20.75), (-21.35, -29.35), (-29.95, -33.40), (-43.60, -48.20)]; gate = (-34.0, -43.0); y0, y1, L = .40, .98, f.L
    for a, c in bays: f.put(Void(a - c, zt - fl - .35, passage=False, depth=y0), u((a + c) / 2), fl + .35)
    f.put(Void(9.0, zt - fl, passage=False, depth=y0), u(-38.5), fl)
    with f.on() as p:
        lay = lambda *e, mat, tint=128, lod=ALL: p.quad(*e, mat, tint=tint, lod=lod); lay((.1, 0, fl), (L - .1, 0, fl), (L - .1, y1, fl), (.1, y1, fl), mat=CO, tint=30, lod=MID); lay((.1, y1, zt + .05), (L - .1, y1, zt + .05), (L - .1, y0 - .02, zt + .05), (.1, y0 - .02, zt + .05), mat="concrete_smooth", tint=6, lod=MID)
        lay((.1, y1, fl), (L - .1, y1, fl), (L - .1, y1, zt + .05), (.1, y1, zt + .05), mat="shadow_void"); [lay(*[(.1, 0, fl), (.1, y1, fl), (.1, y1, zt + .05), (.1, 0, zt + .05)][::1], mat="shadow_void"), lay(*[(L - .1, 0, fl), (L - .1, y1, fl), (L - .1, y1, zt + .05), (L - .1, 0, zt + .05)][::-1], mat="shadow_void")]      # its ends
        for v in (-16.7, -25.3, -31.7, -45.8): c = u(v); p.box(c - .5, c + .5, y1 - .1, y1, h(273.42), h(273.52), "lamp_amber", skip="BLR", lod=FINE, bevel=0); p.mark("light", c, .55, h(273.4), d=(0, -1, -1), light="wall")
        for a, c in bays:                                                                                # welded mesh with climbers
            A, B = u(a), u(c); n = int((B - A) / .4)
            for i in range(n + 1): X = A + (B - A) * i / n; p.quad((X - .004, .25, fl + .35), (X + .004, .25, fl + .35), (X + .004, .25, zt), (X - .004, .25, zt), "metal_panel_dark", lod=FINE)
            for z in np.arange(fl + .7, zt, .4): p.quad((A, .254, z - .004), (B, .254, z - .004), (B, .254, z + .004), (A, .254, z + .004), "metal_panel_dark", lod=FINE)
            climbers(p, A + .2, B - .2, fl + .35, .22, int((B - A) * 1.1), seed=int(-a * 10))
        c = u(-38.5)                                                                                    # car entrance: two rolling grilles, kerb with machine, barriers, height bar, name
        for sg in (-1, 1): p.quad((c + sg * 2.3 - 2.15, .72, fl), (c + sg * 2.3 + 2.15, .72, fl), (c + sg * 2.3 + 2.15, .72, zt), (c + sg * 2.3 - 2.15, .72, zt), "louver", tint=30, lod=MID)
        p.box(c - .16, c + .16, .30, .9, fl, zt, "concrete_smooth", tint=60, skip="BTD", lod=MID)
        p.box(c - .45, c + .45, -5.0, .3, fl - .3, fl + .15, "step_concrete", skip="DB", lod=MID); p.box(c - .16, c + .16, -3.0, -2.6, fl + .15, fl + 1.35, "paint_bluegrey", skip="D", lod=MID, collide=True); p.box(c - .14, c + .14, -1.6, -1.25, fl + .15, fl + 1.15, "paint_white", skip="D", lod=MID, collide=True)
        for sg in (-1, 1): p.box(*sorted((c + sg * .16, c + sg * 3.5)), -1.45, -1.41, fl + 1.0, fl + 1.09, PW, lod=MID, bevel=0); [p.box(*sorted((c + sg * k, c + sg * (k + .32))), -1.455, -1.405, fl + .998, fl + 1.092, "paint_signal_red", lod=FINE, bevel=0) for k in (.7, 1.45, 2.2, 2.95)]
        for y in np.linspace(-4.7, .1, 2): p.collide_box(c - .45, c + .45, y - .05, y + .05, fl, fl + .15)
        p.box(c - 4.2, c + 4.2, -.10, 0, fl + 2.24, fl + 2.38, "bronze_ochre", tint=250, lod=MID, bevel=0); [p.pipe([(c + k, -.05, fl + 2.38), (c + k, -.05, zt + .1)], .008, AL, n=(4, 0, 0), lod=FINE) for k in (-3.8, -.4, .4, 3.8)]
        p.letters("OXFORD ROAD PARKING DECK", .30, PW, x=c, z=h(274.55), y=-.012, raised=.01, width=6.4)
        for v in (-17.85, -21.68, -25.42, -29.26): p.pipe([(u(v), -.05, h(274.62)), (u(v), -.05, h(274.98))], .03, PW, n=(6, 0, 0), lod=FINE)
    zz = h(275.60); e = x + 1.05; b.poly([(x + .3, -12.3, zz), (x + .3, -48.75, zz), (e, -48.75, zz), (e, -12.3, zz)], "step_concrete", tint=110); b.quad((x + .3, -48.75, zz - .5), (e, -48.75, zz - .5), (e, -48.75, zz), (x + .3, -48.75, zz), "step_concrete", tint=100, lod=MID); b.quad((e, -48.75, zz - .5), (e, -12.3, zz - .5), (e, -12.3, zz), (e, -48.75, zz), "step_concrete", tint=100, lod=MID); b.collide_quad((x, -12.3, zz), (x, -48.75, zz), (e + .3, -48.75, zz), (e + .3, -12.3, zz))
    # yard wall: back, top and end of the part that comes down the bank, end of the high part
    X, Y0, Y1, lo, z0, z1 = -30.05, -48.75, -43.5, h(270.4), h(272.5), h(271.6); W = X - .2; k = dict(tint=100, lod=MID)
    b.quad((W, Y1, lo), (W, Y0, lo), (W, Y0, z0), (W, Y1, z1), CO, **k); b.quad((W, Y0, z0), (X, Y0, z0), (X, Y1, z1), (W, Y1, z1), CO, **k); b.quad((X, Y1, lo), (W, Y1, lo), (W, Y1, z1), (X, Y1, z1), CO, **k); b.quad((X, Y0, h(272.3)), (X, Y0 - .36, h(272.3)), (X, Y0 - .36, h(275.21)), (X, Y0, h(275.21)), CO, **k)
    b.pit([(x - .05, -48.80), (e - .02, -48.80), (e - .02, -12.30), (x - .05, -12.30)], h(269.4), open=False)
    wn = b.walls([(25.5, -37.2), (25.5, -12.27)], closed=False, z1=h(275.53), mat="concrete_smooth", name="deck wall", tint=150)[0]; [groove(wn, u=k, a=h(268.5), c=h(275.5), w=.02, mat="concrete_smooth", tint=10) for k in np.arange(3.1, 24.5, 3.1)]
    lo, hi = h(273.6), h(275.54); Y = np.r_[-37.2, np.linspace(-34.0, -12.27, 8)]                         # the side of this wall toward the lawn of the plaza, which lies up to .7 m below the coping
    for i, (p0, p1) in enumerate(zip(Y, Y[1:])): u = 25.08 if i else 25.16; b.quad((u, p1, lo), (u, p0, lo), (u, p0, hi), (u, p1, hi), "concrete_smooth", tint=150, lod=MID)
    b.quad((25.16, -37.2, lo), (25.5, -37.2, lo), (25.5, -37.2, hi), (25.16, -37.2, hi), "concrete_smooth", tint=150, lod=FINE)
    b.collide_quad((25.55, -12.265, h(267.0)), (25.25, -12.265, h(267.0)), (25.25, -12.265, h(275.7)), (25.55, -12.265, h(275.7))); b.collide_quad((25.06, -34.0, h(275.68)), (25.55, -34.0, h(275.68)), (25.55, -12.26, h(275.68)), (25.06, -12.26, h(275.68))); cp = Profile(-.38, 0).to(.05, 0).to(.05, .11).to(-.38, .12).to(-.38, 0); b.sweep([(x, -12.3), (x, -48.75)], cp, "cast_stone", z=h(275.53), tint=120, bevel=0, lod=MID); b.sweep([(-27.36, -48.75), (-30.05, -48.75)], cp, "cast_stone", z=h(275.2), tint=120, bevel=0, lod=MID); b.sweep([(25.5, -34.0), (25.5, -12.3)], Profile(-.44, 0).to(.05, 0).to(.05, .11).to(-.15, .118).to(-.15, .148).to(-.44, .152).to(-.44, 0), "cast_stone", z=h(275.53), tint=176, bevel=0, lod=MID); b.sweep([(25.5, -37.25), (25.5, -34.0)], Profile(-.36, 0).to(.05, 0).to(.05, .11).to(-.36, .12).to(-.36, 0), "cast_stone", z=h(275.53), tint=186, bevel=0, lod=MID)
    for x0, x1, y0, z in ((x - .05, x + .38, -48.75, h(275.65)), (25.06, 25.55, -37.25, h(275.66))): b.quad((x0, y0, z), (x1, y0, z), (x1, -12.3, z), (x0, -12.3, z), "cast_stone", tint=140, lod=FAR)      # tops of both walls in the far stage
    plaza_rail(b, (-20.25, -12.4, zz), (-20.25, -48.45, zz)); plaza_rail(b, (-27.45, -48.45, h(275.38)), (-29.8, -48.45, h(275.3))); plaza_rail(b, (24.98, -34.1, zz), (24.98, -12.4, zz), 1.06)
    # light shaft of the deck in the south corner of the plaza
    ring = [(20, -49), (24, -49), (24, -45), (20, -45)]; b.pit(ring, h(264.66)); zs = h(275.75)
    for i in range(4): a, c = ring[i], ring[(i + 1) % 4]; b.quad((*c, h(264.2)), (*a, h(264.2)), (*a, zs), (*c, zs), "concrete_smooth", tint=70)
    b.quad(*[(*p, h(264.68)) for p in ring], "step_concrete", tint=40); o = [np.array(p) + np.sign(np.array(p) - (22, -47)) * .22 for p in ring]; b.sweep(np.array(o), Profile(-.24, -.5).to(-.24, .10).to(0, .10).to(0, -.5), "cast_stone", z=zs, closed=True, bevel=0, tint=120, lod=MID)
    fence(b, [(*(np.array(p) + np.sign(np.array(p) - (22, -47)) * .10), zs + .1) for p in ring], kind="pickets", h=1.0, post=1.35, closed=True)


def climbers(p, x0, x1, z0, y, n, seed=1, top=2.4):
    """Stems of a climbing plant on a wall or mesh, with leaves in loose pairs; y: depth of the plane they hold on to."""
    g = np.random.default_rng(seed)
    for X in np.sort(g.uniform(x0, x1, n)):
        x, z, a, t = X, z0, g.normal() * .25, g.uniform(.45, 1) * top
        while z - z0 < t:
            a = np.clip(a + g.normal() * .28, -.7, .7); d = .13; xx, zz = x + np.sin(a) * d, z + np.cos(a) * d; p.quad((x - .006, y - .004, z), (x + .006, y - .004, z), (xx + .005, y - .004, zz), (xx - .005, y - .004, zz), "wood_weathered", tint=30, lod=FINE)
            for sg in (-1, 1):
                if g.random() < .72:
                    r = g.uniform(.045, .095) * (1.25 - .5 * (z - z0) / t); b_ = a + sg * g.uniform(.8, 1.7); c = np.array((x + np.sin(b_) * r * 1.25, z + np.cos(b_) * r * 1.25)); e = np.array((np.sin(b_), np.cos(b_))) * r; q = np.array((e[1], -e[0])) * .8; o = g.uniform(.02, .06)
                    P = [(*(c - e), y - .01), (*(c + q), y - o), (*(c + e), y - o * .6), (*(c - q), y - o * .8)]; P = [(k[0], k[2], k[1]) for k in P]; P = P if (P[1][0] - P[0][0]) * (P[2][2] - P[0][2]) - (P[2][0] - P[0][0]) * (P[1][2] - P[0][2]) > 0 else P[::-1]; p.quad(*P, "leaf_green", tint=int(g.integers(120, 255)), lod=FINE)
            x, z = xx, zz


BRICK = np.array([(-51, 275.26), (-49, 275.27), (-43, 275.32), (-38, 275.35), (-33, 275.40), (-28, 275.46), (-24, 275.51), (-18, 275.55), (-15, 275.59), (-12, 275.60)])   # height of the brick plaza over y (lidar)
RIGHT = [(7.12, -12.42), (7.14, -14.82), (7.18, -17.21), (7.31, -19.61), (7.58, -22.00), (8.06, -24.34), (8.78, -26.62), (9.76, -28.81), (10.98, -30.86), (12.42, -32.75), (14.08, -34.43), (15.94, -35.90), (17.94, -37.20), (20.01, -38.41), (22.11, -39.60), (24.16, -40.84), (26.12, -42.18), (27.99, -43.64), (29.78, -45.21), (31.52, -46.87)]
LEFT = [(-2.15, -18.60), (-1.47, -20.82), (-1.03, -23.09), (-.76, -25.40), (-.61, -27.73), (-.51, -30.08), (-.51, -32.41), (-.66, -34.73), (-1.04, -37.00), (-1.71, -39.20), (-2.68, -41.32), (-3.91, -43.32), (-5.37, -45.17), (-7.01, -46.83), (-8.82, -48.28), (-10.78, -49.51), (-12.89, -50.51)][::-1]
ISLAND = [(3.62, -48.12), (5.90, -46.85), (8.01, -45.78), (10.17, -44.81), (12.38, -43.99), (14.63, -43.39), (16.94, -43.07), (19.28, -43.07), (21.60, -43.41), (23.84, -44.08), (25.95, -45.10), (27.91, -46.40), (29.74, -47.86)][::-1]
BAND = [(-1.03, -22.70), (-0.09, -24.44), (0.91, -26.63), (1.93, -28.81), (3.13, -30.90), (4.53, -32.86), (6.10, -34.68), (7.85, -36.33), (9.74, -37.83), (11.74, -39.16), (13.84, -40.36), (15.98, -41.48), (18.07, -42.70)]


def plaza(b):
    """Pale kerbs of the visitors' plaza, blocks of about 0.40 x 0.34 m, lawn on the left of each line (aerial of 2025 and lidar intensity, +-0.1 m; block size and height from photo tour_7684), and the flush band of the same stone in the brick."""
    brick = lambda y: h(np.interp(y, BRICK[:, 0], BRICK[:, 1])); g = np.random.default_rng(84); w = .17; e = .012; up = lambda p, z: (*p, z)
    for line, rise in ((RIGHT, .155), (LEFT, .155), (ISLAND, .10), ([(3.62, -48.30), (3.62, -51.0)][::-1], .10)):
        P, L = curve(line) if len(line) > 2 else (lambda s, d=0, a=np.array(line[0], float), t=unit2(np.subtract(line[1], line[0])): np.squeeze(t if d else a + np.asarray(s)[..., None] * t), float(np.hypot(*np.subtract(line[1], line[0]))))
        nl = lambda s: np.array((-P(s, 1)[1], P(s, 1)[0])) / np.hypot(*P(s, 1)); at = lambda s, o, dz=0.0: up(P(s) + nl(s) * o, float(brick(P(s)[1])) + rise + dz); m = max(2, round(L / .40)); S = np.linspace(0, L, m + 1) + np.r_[0, g.normal(0, .02, m - 1), 0]
        for a, c in zip(S, S[1:]):
            a, c, t = a + .003, c - .003, int(np.clip(158 + g.normal() * 13, 120, 200)); q = lambda *v, dt=0: b.quad(*v, KB, tint=t + dt, lod=FINE)
            q(at(a, e - w), at(c, e - w), at(c, w), at(a, w)); q(at(a, -w, -e), at(c, -w, -e), at(c, e - w), at(a, e - w), dt=10); q(at(a, -w, -.42), at(c, -w, -.42), at(c, -w, -e), at(a, -w, -e), dt=-6); q(at(c, w, -.30), at(a, w, -.30), at(a, w), at(c, w), dt=-6)
        for s, k in ((0, 1), (L, -1)): b.quad(*[at(s, k * w, -.42), at(s, -k * w, -.42), at(s, -k * w, -e), at(s, k * w, -e)][::1 if k < 0 else -1], KB, tint=150, lod=FINE)
        for lv, step, d, mt in ((FINE, 1.0, .007, "sign_dark"), ((1,), 3.2, 0, KB)):                       # what shows in the joints; the whole kerb further away
            S = np.linspace(0, L, max(2, round(L / step)) + 1); b.grid([[at(s, -w + d, -d), at(s, w - d, -d)] for s in S], mt, tint=60 if d else 158, lod=lv); b.grid([[at(s, -w + d, -.42), at(s, -w + d, -d)] for s in S], mt, tint=60 if d else 150, lod=lv)
        S = np.linspace(0, L, max(1, round(L / 4)) + 1); [b.collide_quad(at(a, -w), at(c, -w), at(c, w), at(a, w)) for a, c in zip(S, S[1:])]
        for a, c in zip(np.linspace(0, L, max(1, round(L / 2)) + 1), np.linspace(0, L, max(1, round(L / 2)) + 1)[1:]): b.paving.append(np.round(b.campus(np.array([at(a, -w)[:2], at(c, -w)[:2], at(c, w)[:2], at(a, w)[:2]])), 2).tolist())
    P, L = curve(BAND); nl = lambda s: np.array((-P(s, 1)[1], P(s, 1)[0])) / np.hypot(*P(s, 1)); at = lambda s, o, z: up(P(s) + nl(s) * o, float(brick(P(s)[1])) + z)
    for lv, step in ((FINE, .9), ((1,), 3.6)):
        S = np.linspace(0, L, round(L / step) + 1); b.grid([[at(s, -.15, .012), at(s, .15, .012)] for s in S], KB, tint=166, lod=lv)
        if lv == FINE: [b.grid([[at(s, k * .15, -.10 if k < 0 else .012), at(s, k * .15, .012 if k < 0 else -.10)] for s in S], KB, tint=140, lod=lv) for k in (-1, 1)]
    for x, y in ((7.45, -14.9), (7.55, -16.6)):                                                                        # two short square path lights in the bed behind the right-hand kerb (photo tour_7684)
        with b.at(x, y, brick(y) + .08) as p: p.box(-.06, .06, -.06, .06, -.12, .43, "paint_black", skip="DT", lod=FINE); p.box(-.063, .063, -.063, .063, .43, .54, "aluminium", skip="D", lod=FINE); p.quad((-.045, -.066, .435), (.058, -.066, .435), (.058, -.066, .53), (-.045, -.066, .53), "bronze_ochre", lod=FINE); p.mark("light", 0, -.2, .48, light="wall")


def walk_rail(b):
    """Two-rail pipe railing on the open side of the walk behind the stair, which climbs from the loggia to the level of the deck."""
    P = [(-26.2, 9.3, 267.98), (-26.15, 6.0, 268.32), (-26.05, 0.0, 268.85), (-25.85, -6.0, 269.45), (-25.15, -11.5, 270.0), (-24.65, -17.0, 270.5), (-24.55, -25.0, 271.3), (-24.75, -33.6, 271.25)]; P = [(x, y, max(b.ground(x, y) if b.ground(x, y) is not None else -99, h(z))) for x, y, z in P]
    fence(b, P, kind="pipe", h=1.0, rails=2, r=.02, post=1.35)


def far_stage(b):
    """Far stage: the walls closed, every window, door and opening one plain picture on them."""
    for w in b._walls:
        if tuple(w.levels) != tuple(ALL): continue
        w.levels = MID
        for q in w._bands: q["lod"] = tuple(l for l in q["lod"] if l < 2)
        if "-recess" in w.name or w.name == "seat wall": continue
        for f in w:
            if f.L * (f.z1 - f.z0) < (2 if w.name in ("hip walls", "bulkhead") else 7): continue
            Z = sorted({f.z0, f.z1} | {z for a, c, *_ in w._zones + f._zones if c - a > .9 for z in (a, c) if f.z0 + .3 < z < f.z1 - .3})
            with f.on() as p:
                for a, c in zip(Z, Z[1:]): m, t = f._mat_at((a + c) / 2, 2); p.quad((0, 0, a), (f.L, 0, a), (f.L, 0, c), (0, 0, c), m, tint=t, lod=FAR)
                if f.outline: m, t = f._mat_at(f.z1 - .01, 2); p.poly([(0, 0, f.z1), (f.L, 0, f.z1)] + [(u, 0, z) for u, z in f.outline][::-1], m, tint=t, lod=FAR)
                for o in f.ops:
                    k = o["op"]; x0, x1, z0, z1 = k.bounds(); i = .07
                    if (x1 - x0) * (z1 - z0) < 1.5: continue
                    with p.at(o["u"], 0, o["v"], room=o["room"], use=o["use"], floor=o["floor"]) as q:
                        g = "glass_dark" if (z1 - z0 > 5 and w.name in ("campus", "street")) else getattr(k, "glass", None) or ("glass_window" if k.glazed else "shadow_void"); e = k.outline(2) if not k.flat_head else [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; e = np.asarray(e); q.poly(np.c_[e[:, 0], np.full(len(e), -.10), e[:, 1]], g, lod=FAR)


def shadows(b):
    """Closed solids for the far shadow cascades: wings, block, tower, edge of the deck, canopy."""
    P = lambda ring, z0, z1: b.shadow(*prism_mesh(np.array([tuple(p) for p in ring], float), h(z0), h(z1)))
    P([(XA, YF), (XB, YF), (XB, YB), (XA, YB)], 267, 282.1); P([(44.1, 21.6), NWC, BEND, SC, st(-21.48, 17.1), (31.0, 22.03)], 263.5, 279.6)
    P([(-21.45, YB), (XB, YB), (XB, -1.45), (44.1, -1.45), (44.1, 21.7), (31.0, 22.03), st(-21.48, 17.1), st(-21.48, 13.6), (-21.45, 10.42)], 264, 281.05); P([(BX, BY), (44.1, BY), (44.1, 21.9), (BX, 21.9)], 280.9, 283.27)
    P(TW[::-1] if sum(a[0] * c[1] - a[1] * c[0] for a, c in zip(TW, TW[1:] + TW[:1])) < 0 else TW, 263.6, 284.3); P([(-20.75, -48.75), (-19.7, -48.75), (-19.7, -12.3), (-20.75, -12.3)], 269.2, 275.6); P([(-7.5, -9.67), (-6.27, -9.67), (-6.27, -6.14), (-7.5, -6.14)], 283.0, 286.36)
    P([(44.1, 14.0), (54.95, 14.0), (54.95, 19.05), (44.1, 19.05)], 268.02, 268.28)
    P([st(9.3, 25.22), st(-.15, 25.22), st(-.15, 28.45), st(9.3, 28.45)][::-1], 268.9, 269.55); P([(-30.05, -48.75), (-27.36, -48.75), (-27.36, -48.45), (-30.05, -48.45)], 270.5, 275.2)


NOTES = ("Seven photographs show the campus front, the street front, the glass corner, the tower and the curved stair; the north-west side, the service court with its two docks and doors, and the north-west end of the campus wing (taken as a mirror image of the other end) are known from the air only.",
         "Car entrance of the visitors' deck: that it lies on the south-east side is seen on the aerial; its two grilles, barriers, height bar and letters are guesses. The inside of the deck is not modelled, a dark wall stands 1 m behind the openings.",
         "Flat roof: what stands inside the enclosure with the slatted roof, its louvred walls and its door are guessed; the three grilles behind it are seen on one oblique photograph; drains lie where the lidar has the lowest places.",
         "Service court: the low flat roof over its south end is measured from the air, its posts, the wall beside it and the dark space under it are guesses.",
         "Curved stair: plan fitted to one photograph, good to about 0.4 m. The passage behind the loggia and the course of the walk to the campus are estimated from one photograph.",
         "Canopy: plain letters BOOKSTORE stand where the real sign carries the name of the bookseller. What one sees behind the glass is invented.",
         "Left out: the olive panelled parapet of the mezzanine behind the glass corner; umbrellas and tables of the coffee terrace.",
         "Light shaft in the south corner of the plaza: outline from the aerial, railing and depth guessed.",
         "Depth of the campus front: photographs and lidar disagree, the lidar puts the front eave 0.3 to 0.4 m further out; the overhang of 1.0 m is measured on the brackets in a photograph.")


def build():
    b = Building("oxford-road-building", "Oxford Road Building", osm=["way/167837142"], origin=(-222, -152), angle=124.85, floors=(F0, F1, F2)); q = Quarry()
    c = campus_front(b, q); campus_eaves(b, c)
    for u, s in ((-20.6, 0), (-1.35, -1), (4.82, 0), (24.1, 0)): f = c[1] if u < MA else c[3]; pipe_down(f, u - (XA if u < MA else ME), h(282.12), h(275.55), shoe=s)
    r = b.roof(RS, z=-.34, pitch=18.3, gables=[0, 1], to=2.9, deck="roof_membrane", name="street wing", tiles=dict(seg=2)); s = street(b, q); street_eaves(b, r, s)
    tower(b); stair(b, q); forecourt(b, q); middle(b); block(b); dock(b, s[0]); roofs(b); deck(b); plaza(b); walk_rail(b); far_stage(b); shadows(b)
    for t in NOTES: b.note(t)
    b.foot_ok(8, "white stucco runs down to the ground at the south-east end, the tower and the stair (photo 1_Emory_OxfordRoad-Ext); tan base on the street and campus fronts only")
    for x in (-26.0, -22.0, -18.0): b.foot_ok(4, "glass corner of the coffee shop: a shopfront, glazed down to the pavement (photos tour_7697, news13_ox)", x=x, y=23.82, r=2.5)
    for x in (-11.71, -5.70): b.foot_ok(4, "the tall shop windows right of the entrance begin just above the walk (photo tour_7697)", x=x, y=24.0, r=2)
    b.foot_ok(7, "loading dock: the doors stand 1.15 m above the court", x=44, y=25.5, r=5); return b


if __name__ == "__main__": build().save(budget=(60000, 6000, 900), check="--check" in sys.argv)
