"""Michael C. Carlos Hall (Henry Hornbostel 1916, altered by Michael Graves 1985), the old School of Law on the Quad. Emory no. 1570, OSM way/288252107.

Frame: x runs to the right (south-west) along the Quad front, y into the building (south-east), z = world height. Plan and roof from the 2018 lidar; Quad front and south-west
end from photographs solved together (poses/carlos-hall*.json): 1-5 cm. The rear is pieced together from photographs of 1960 and 2008 and the lidar, see the notes."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from shapely.geometry import LineString, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import polygonize, unary_union
from kit import *
from kit.openings import _inset

MB, WH, GR, PK, ST, TC, CR, BZ = "marble_calico", "marble_white", "marble_grey", "marble_pink", "stucco_tan", "terracotta_cream", "paint_cream", "bronze_dark"
X0, X1, Y0, Y1, AX, MY = -.11, 43.91, -.11, 16.75, 21.825, 8.32          # wall faces, axis of the entrance, middle of the narrow ends
EAVE, OV, SOF = 11.27, 1.24, 11.18                                        # covering at the eave line, overhang, underside of the eaves
RN, SPR, BACK, LAND = 2.208, 8.05, 2.24, 1.56                             # entrance niche: radius, springing line, plane of the screen, landing
UP = (3.56, 6.44, 9.33, 12.18, 16.57, 27.08, 31.50, 34.38, 37.33, 40.25)  # windows of the upper floor
ARC = (31.98, 35.85, 39.75); LO, HI = .623, 1.553                         # great arches; foot of the base moulding on the two halves

# ---- mouldings, (out, up)
BASE = Profile().by(.10).by(0, .324).by(.04).by(0, .04).by(-.03).torus(.248, .125, 5).by(-.01).cavetto(-.035, .07, 3).by(-.005).by(0, .015).to(0, .707)
PBASE = Profile().by(.045).by(0, .045).torus(.075, .035).by(-.02).by(0, .02).to(0, .15)
PCAP = Profile().by(.012).torus(.045, .016).back(.006).by(0, .055).by(.012).cyma(.05, .085, True).by(.018).by(0, .075).to(0, .27)
BED0 = Profile().by(.05).by(0, .06).by(-.025).cavetto(.085, .21, 4).by(.03).cyma(.14, .12, n=4).by(.03).by(0, .05).to(0, .45)
BED1 = Profile().by(.05).by(0, .06).to(.19, .12).to(.19, .26).to(.31, .40).to(.31, .45).back()


# ================================================================ glazing bars
def panes_of(region, segs):
    """Outlines of the panes when a glazed field is cut along its bars. Bars may run on beyond the edge."""
    out = []
    for q in polygonize(unary_union([region.exterior] + [LineString(s) for s in segs])):
        if q.area > .0015 and region.contains(q.representative_point()): c = np.array(orient(q).exterior.coords)[:-1]; out.append(c[np.linalg.norm(c - np.roll(c, 1, 0), axis=1) > .008])
    return out


def glaze(p, cells, prof, mat, glass="glass_window", lod=FINE):
    """Bars and panes in one go. Every pane carries its half of the bars round it as steps (distance from the middle of the bar, depth), so all joints are mitred like cast metal."""
    V, N = [], []
    for k, c in enumerate(cells):
        R = [c if a == 0 else _inset(c, a) for a, _ in prof]
        if ((np.roll(c, -1, 0) - c) * (np.roll(R[-1], -1, 0) - R[-1])).sum(1).min() <= 0:                                    # a corner too tight for whole bars
            q = Polygon(c).buffer(-prof[-1][0], join_style=2, mitre_limit=2); q = max(getattr(q, "geoms", [q]), key=lambda g: g.area); at = lambda r, y: np.c_[r[:, 0], np.full(len(r), y), r[:, 1]]
            if q.is_empty: p.poly(at(c, prof[0][1]), mat, lod=lod); continue
            r = np.array(orient(q).exterior.coords)[:-1]; p.poly(at(c, prof[0][1]), mat, holes=[at(r, prof[0][1])[::-1]], lod=lod); p.pane(r, prof[-1][1] - .004, glass, lod=lod, k=k * 2.3); continue
        for r0, r1, (_, y0), (_, y1) in zip(R, R[1:], prof, prof[1:]):
            A, B = (np.c_[r[:, 0], np.full(len(r), y), r[:, 1]] for r, y in ((r0, y0), (r1, y1))); Q = np.stack([A, np.roll(A, -1, 0), np.roll(B, -1, 0), B], 1); V.append(Q.reshape(-1, 3)); N.append(np.repeat(np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1]), 4, 0))
        p.pane(R[-1], prof[-1][1], glass, lod=lod, k=k * 2.3)
    V = np.vstack(V); p.emit(V, (np.array([[0, 1, 2], [0, 2, 3]])[None] + np.arange(len(V) // 4)[:, None, None] * 4).reshape(-1, 3), np.vstack(N), V[:, [0, 2]], mat, lod=lod)


def comb(pitch, z0, peaks, drop, half, top, start):
    """Bars of a honeycomb: uprights on whole and half pitches in turn, joined by pointed bars. start: does the lowest row stand on whole (0) or half (1) pitches?"""
    n = int(half / pitch) + 2; seg = []; lo = z0 - .05
    for r, z in enumerate(peaks):
        h = .5 * ((r + start) % 2)
        for i in range(-n, n + 1): x = (i + h) * pitch; seg += [((x, lo), (x, z - drop)), ((x, z - drop), (x - pitch / 2, z)), ((x, z - drop), (x + pitch / 2, z))]
        lo = z
    h = .5 * ((len(peaks) + start) % 2); return seg + [(((i + h) * pitch, lo), ((i + h) * pitch, top)) for i in range(-n, n + 1)]


def lip(p, ring, y0, y1, mat, lod=FINE):
    """Edge of a sunk field: from the frame's face at y0 back to y1, seen from inside the ring."""
    r = np.asarray(ring); r = np.r_[r, r[:1]]; d = np.diff(r, axis=0); a = np.abs((np.roll(d, 1, 0) * d).sum(1) / np.maximum(np.linalg.norm(d, axis=1) * np.linalg.norm(np.roll(d, 1, 0), axis=1), 1e-9))
    p.grid(np.stack([np.c_[r[:, 0], np.full(len(r), y0), r[:, 1]], np.c_[r[:, 0], np.full(len(r), y1), r[:, 1]]], 1), mat, sharp_u=[k for k in range(1, len(d)) if a[k] < .9], lod=lod)


def face(p, region, y, mat, lod=FINE):
    """A flat face of any shape with holes."""
    for q in getattr(region, "geoms", [region]): q = orient(q); at = lambda r: np.c_[np.array(r.coords)[:-1, 0], np.full(len(r.coords) - 1, y), np.array(r.coords)[:-1, 1]]; p.poly(at(q.exterior), mat, holes=[at(i) for i in q.interiors], lod=lod)


arc = lambda r, z, a0, a1, n: np.c_[np.cos(np.radians(np.linspace(a0, a1, n + 1))) * r, z + np.sin(np.radians(np.linspace(a0, a1, n + 1))) * r]


class Comb(Window):
    """Great arch with hexagon glazing bars and a plain pane two meshes wide in its lower middle."""
    PEAKS, PITCH, DROP, PANE = (.85, 1.74, 2.63, 3.52, 4.42), .40, .12, 1.79
    def __init__(self, **kw): super().__init__(2.51, 4.675, shape="round", frame=.087, depth=.30, mat=CR, segs=(24, 10, 4), **kw)
    def region(self, l): o = _inset(self.outline(l), self.frame); o[:2, 1] = .06; return o
    def inset2(self): return .12
    def fill(self, p, mat):
        y = self.depth; m = self.mat; q = self.region(0); reg = Polygon(q); S = self.PITCH; z = self.PANE
        mid = lambda s: (abs(s[0][0] + s[1][0]) / 2, (s[0][1] + s[1][1]) / 2); seg = [s for s in comb(S, 0, self.PEAKS, self.DROP, 1.2, 4.8, 0) if not (mid(s)[0] < S * 1.01 and mid(s)[1] < z)] + [((e * S, -.05), (e * S, z)) for e in (-1, 1)] + [((-S - .002, z), (S + .002, z))]
        face(p, Polygon(self.outline(0)).difference(reg), y, m); lip(p, q, y, y + .01, m); glaze(p, panes_of(reg, seg), ((0, .01 + y), (.012, .01 + y), (.024, y + .036)), m)
        o = self.outline(1); p.poly(np.c_[o[:, 0], np.full(len(o), y + .055), o[:, 1]], m, lod=(1,)); r = Polygon(self.region(1)); p.pane(self.region(1), y, self.glass, lod=(1,))
        for s in seg:                                                                                                          # from 60 m: uprights, and the zigzags as level lines
            if abs(s[0][0] - s[1][0]) < 1e-6:
                g = LineString(s).intersection(r)
                if g.length > .2: (x, a), (_, c) = g.coords[0], g.coords[-1]; p.quad((x - .022, y - .006, min(a, c)), (x + .022, y - .006, min(a, c)), (x + .022, y - .006, max(a, c)), (x - .022, y - .006, max(a, c)), m, lod=(1,))
        for h in self.PEAKS[:-1]: g = LineString([(-3, h - .06), (3, h - .06)]).intersection(r).bounds; [p.quad((a, y - .005, h - .085), (c, y - .005, h - .085), (c, y - .005, h - .035), (a, y - .005, h - .035), m, lod=(1,)) for a, c in ([(g[0], -S), (S, g[2])] if h < z else [(g[0], g[2])])]
        x0, x1, z0, z1 = self.cell(2); p.quad((x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1), self.glass, lod=FAR)


class Screen(Window):
    """Metal and glass screen in the entrance niche. x from the axis, heights absolute in the numbers below, z = 0 at the landing."""
    R, RI, RP, RF, RM = 2.18, 2.075, 1.51, 1.395, 1.79                                                                         # radii: outside, border glass, post, field glass, bar in the middle of the border
    def __init__(self, **kw): super().__init__(2 * self.R, SPR + self.R - LAND, shape="round", depth=0.0, mat=CR, segs=(36, 14, 6), **kw)
    def inset2(self): return .16
    def fill(self, p, mat):
        m, g, Z, c = self.mat, self.glass, lambda z: z - LAND, SPR - LAND; R, RI, RP, RF, RM = self.R, self.RI, self.RP, self.RF, self.RM; B0, B1 = .012, .045; BAR = ((0, B0), (.017, B0), (.022, .026), (.035, B1))
        leg = lambda s: box(min(s * RP, s * RI), Z(2.335), max(s * RP, s * RI), c); half = lambda r, n: Polygon(np.r_[[(r, c - .01)], arc(r, c, 0, 180, n), [(-r, c - .01)]])
        border = unary_union([half(RI, 36).difference(half(RP, 28)), leg(-1), leg(1)]).buffer(0); field = unary_union([half(RF, 28), box(-RF, Z(5.145), RF, c)]).buffer(0)
        slab = [box(min(s * 1.51, s * 2.16), 0, max(s * 1.51, s * 2.16), Z(2.27)) for s in (-1, 1)]; X = (-1.392, -.942, -.82, -.32, -.252, .252, .32, .82, .942, 1.392)
        trans = [box(X[k], Z(4.143), X[k + 1], Z(4.65)) for k in range(0, 10, 2)]; side = [box(min(s * .942, s * 1.392), Z(1.90), max(s * .942, s * 1.392), Z(4.017)) for s in (-1, 1)]; door = box(-.85, -.05, .85, Z(4.05))
        face(p, Polygon(self.outline(0)).difference(unary_union([border, field, door] + slab + trans + side)), 0, m); ringof = lambda q: np.array(orient(q).exterior.coords)[:-1]
        for q in slab: x0, z0, x1, z1 = q.bounds; p.quad((x0, .012, z0), (x1, .012, z0), (x1, .012, z1), (x0, .012, z1), WH, lod=FINE); lip(p, ringof(q), 0, .012, m)
        lip(p, ringof(border), 0, B0, m); lip(p, ringof(field), 0, B0, m); lip(p, ringof(door), 0, .035, m)
        # the honeycomb
        glaze(p, panes_of(field, comb(.577, Z(5.145), [Z(v) for v in (5.765, 6.885, 8.005, 9.125)], .165, RF, c + RF + .1, 1)), BAR, m, g)
        # the border: long lights in pairs, between them panes with a star of four curved bars
        zs = [Z(v) for v in (2.335, 2.495, 3.59, 3.916, 5.01, 5.337, 6.416, 6.72, 7.845, 8.045)]; cells = []; H = lambda s, z, r: (s * r, z); star = []
        for s in (-1, 1):
            for k, (a, d) in enumerate(zip(zs, zs[1:])):
                for r0, r1 in ((RP, RI),) if k % 2 == 0 else ((RP, RM), (RM, RI)): cells.append(np.array([(min(s * r0, s * r1), a), (max(s * r0, s * r1), a), (max(s * r0, s * r1), d), (min(s * r0, s * r1), d)]))
                if k % 2 == 0: star.append((lambda u, r, s=s, a=a, d=d: (s * r, a + (d - a) * u), [(1, 0)] if k == 0 else [(0, 1)] if k == 8 else [(0, .5), (1, .5)]))
            A = (0, 6.5, 39, 51.3, 82.95, 90); f = (lambda t: t) if s > 0 else (lambda t: 180 - t)
            for k, (a, d) in enumerate(zip(A, A[1:])):
                n = 2 if k % 2 == 0 else 6
                for r0, r1 in ((RP, RI),) if k % 2 == 0 else ((RP, RM), (RM, RI)): cells.append(sector(0, c, r0, r1, min(f(a), f(d)), max(f(a), f(d)), n))
                if k % 2 == 0: star.append((lambda u, r, f=f, a=a, d=d: (r * np.cos(np.radians(f(a + (d - a) * u))), c + r * np.sin(np.radians(f(a + (d - a) * u)))), [(1, 0)] if k == 0 else [(0, 1)] if k == 4 else [(0, .5), (1, .5)]))
        glaze(p, cells, BAR, m, g); t = np.radians(np.linspace(4, 88, 5))
        for F, runs in star:                                                                                                   # quarter ellipses round the corners of the pane
            for h0, h1 in runs:
                for r1 in (RP, RI): p.surround([F(h0 + (h1 - h0) * np.sin(w), r1 + (RM - r1) * np.cos(w)) for w in t], Profile(-.03, -B1).to(-.013, -B0).to(.013, -B0).to(.03, -B1), m, lod=FINE, bevel=0, caps=False)
        for s in (-1, 1): p.mbar(s * RP, Z(8.04), s * RI, Z(8.04), .08, .004, B1, m)
        p.mbar(0, c + RP, 0, c + RI, .085, .004, B1, m)
        # posts, inner ring and sill stand a little proud
        for s in (-1, 1): p.mbar(s * 1.4525, 0, s * 1.4525, c, .062, -.014, 0, m)
        p.marc(0, c, 1.4525, .062, 0, 180, -.014, 0, m, 28); p.marc(0, c, 2.135, .06, 0, 180, -.018, 0, m, 32); [p.mbar(s * 2.135, Z(2.27), s * 2.135, c, .06, -.018, 0, m) for s in (-1, 1)]
        # name panel, lights over the door, side lights
        p.frame(-RF, RF, Z(4.70), Z(5.10), .035, -.012, 0, m, lod=FINE, outer=0); p.letters("MICHAEL C. CARLOS HALL", .16, "sign_dark", z=Z(4.823), width=2.68)
        for q in trans + side: r = ringof(q); lip(p, r, 0, .01, m); glaze(p, [r], ((0, .01), (.016, .022), (.02, B1)), m, g)
        # door
        L = Leaf("g", (), stile=.178, kick=.344, handle=None, hmat=BZ, plate=False); y = .035
        for a, d, hand in ((-.847, -.002, "right"), (.002, .847, "left")):
            L.hand = hand; L.fine(p, a, d, .012, Z(4.047), y, self); p.frame(a + .150, d - .150, Z(1.892), Z(3.898), .02, y - .008, y, m, lod=FINE, outer=y)
            x = d - .068 if a < 0 else a + .068; p.pipe([(x, y, Z(2.47)), (x, y - .045, Z(2.50)), (x, y - .055, Z(2.595)), (x, y - .045, Z(2.69)), (x, y, Z(2.72))], .011, BZ, n=(6,), caps=False, lod=FINE)
        p.box(-.110, -.003, y - .022, y, Z(2.93), Z(3.04), BZ, skip="B", lod=FINE); p.disc(-.075, y - .022, Z(2.985), .024, .012, "aluminium", 10); p.disc(-.075, y, Z(2.83), .024, .012, BZ, 10)
        p.box(-.85, .85, .0, .12, 0, .014, BZ, skip="BD", lod=FINE); p.mark("door", 0, 0, 0, w=1.7, button=False, reader=False, glass=True, h=2.5)
        # from 60 m
        o = self.outline(1); p.poly(np.c_[o[:, 0], np.full(len(o), .06), o[:, 1]], m, lod=(1,)); Q = lambda x0, x1, z0, z1, mat, y=0: p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), mat, lod=(1,))
        for s in (-1, 1):
            u = lambda a, d: (min(s * a, s * d), max(s * a, s * d)); Q(*u(1.54, 2.13), 0, Z(2.27), WH)
            for a, d in ((2.52, 3.56), (3.95, 4.98), (5.37, 6.38), (6.75, 7.81)): Q(*u(1.55, 1.77), Z(a), Z(d), g); Q(*u(1.81, 2.04), Z(a), Z(d), g)
            for a, d in ((9, 37), (53, 81)): e = (a, d) if s > 0 else (180 - d, 180 - a); [p.pane(sector(0, c, r0, r1, *e, 3), 0, g, lod=(1,)) for r0, r1 in ((1.55, 1.77), (1.81, 2.04))]
            Q(*u(.96, 1.375), Z(1.92), Z(4.0), g); Q(*u(.18, .67), Z(1.92), Z(3.87), g)
        for k in range(0, 10, 2): Q(X[k] + .015, X[k + 1] - .015, Z(4.16), Z(4.63), g)
        p.pane(np.r_[[(-1.36, Z(5.18)), (1.36, Z(5.18))], arc(1.36, c, 0, 180, 12)], 0, g, lod=(1,)); Q(-1.34, 1.34, Z(4.835), Z(4.975), BZ, -.004)
        for r, (lo, hi, h) in enumerate(((5.18, 5.62, .5), (5.74, 6.74, 0), (6.86, 7.86, .5), (7.98, 8.98, 0))):
            for i in range(-2, 3): x = (i + h) * .577; Q(x - .033, x + .033, Z(lo), min(Z(hi), c + np.sqrt(max(0, 1.36 ** 2 - x * x))), m, -.006) if abs(x) < 1.3 else None
            Q(-1.33 if r < 3 else -.95, 1.33 if r < 3 else .95, Z(hi) + .02, Z(hi) + .10, m, -.005)
        x0, x1, z0, z1 = self.cell(2); p.quad((x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1), g, lod=FAR)


class RearLight(Window):
    """The stair window at the back since 1985: broad painted bars, a half circle over two rails, four rays."""
    def __init__(self, **kw): super().__init__(4.36, SPR + 2.18 - 3.40, shape="round", depth=.22, mat=CR, segs=(30, 12, 6), **kw)
    def inset2(self): return .16
    def fill(self, p, mat):
        c = SPR - 3.40; r = 1.465; y = self.depth; reg = Polygon(_inset(self.outline(0), .105)); ray = lambda a: tuple((np.cos(np.radians(a)) * q, c + np.sin(np.radians(a)) * q) for q in (r * .98, 2.2))
        seg = [((0, c - .002), (0, c + r + .002))] + [ray(a) for a in (22.5, 67.5, 112.5, 157.5)] + [((s * r, -.05), (s * r, c + .002)) for s in (-1, 1)] + [((-2.3, z - 3.40), (2.3, z - 3.40)) for z in (SPR, 6.19, 5.42)]
        face(p, Polygon(self.outline(0)).difference(reg), y, self.mat); glaze(p, panes_of(reg, [arc(r, c, 0, 180, 24)] + seg), ((0, y), (.058, y), (.074, y + .07)), self.mat, "glass_curtain")
        q = self.outline(1); p.poly(np.c_[q[:, 0], np.full(len(q), y + .055), q[:, 1]], self.mat, lod=(1,))
        for g in panes_of(Polygon(_inset(q, .06)), [arc(r, c, 0, 180, 10)] + seg):
            h = Polygon(g).buffer(-.075, join_style=2); h = max(getattr(h, "geoms", [h]), key=lambda k: k.area)
            if h.area > .03: p.pane(np.array(orient(h).exterior.coords)[:-1], y, "glass_curtain", lod=(1,))
        x0, x1, z0, z1 = self.cell(2); p.quad((x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1), "glass_curtain", lod=FAR)


class Steel(Casement):
    """Pair of steel casements as measured: broad meeting stile, higher foot."""
    def __init__(self, rows, foot=.12, head=.078): super().__init__(2, 2, rows, .062, .037); self.foot, self.head = foot, head
    def fine(self, p, x0, x1, z0, z1, y, c):
        yb = y + (.012 if p.flat else .028)
        for a, d, l, r in ((x0, 0, .062, .0685), (0, x1, .0685, .062)):
            p.frame(a, d, z0, z1, (l, r, self.foot, self.head), y, yb, c.mat, lod=FINE); X, Z = np.linspace(a + l, d - r, 3), np.linspace(z0 + self.foot, z1 - self.head, self.rows + 1); p.mbar(X[1], Z[0], X[1], Z[-1], self.m, y + .006, yb, c.mat); [p.mbar(X[0], z, X[-1], z, self.m, y + .007, yb, c.mat) for z in Z[1:-1]]; p.panes(X, Z, yb, c.glass)
        p.quad((-.004, y - .002, z0 + .01), (.004, y - .002, z0 + .01), (.004, y - .002, z1 - .01), (-.004, y - .002, z1 - .01), BZ, lod=FINE)


class Arch(Void):
    """The entrance niche. Its lining is drawn stone by stone near the camera (function lining)."""
    def _rim(self, p, o, d, mat, lod, *a, **k):
        if lod != (0,): super()._rim(p, o, d, mat, lod, *a, **k)


def grille(p):
    with p.at(-.528, .262, 1.965) as q: q.vent(.27, .54, mat=CR)


kw = dict(frame=.05, depth=.235, reveal=PK, mat=CR, surround=(P.flat(.03, .005), PK, "all"))
W1, W2 = Window(1.56, 2.64, Steel(4), use="office", **kw), Window(1.56, 2.18, Steel(3, .129, .085), use="office", **kw)
WV = Window(1.56, 2.64, Steel(4), use="office", extra=grille, **kw)
WT = Window(1.56, 3.055, Steel(3), div_z=[2.315], mullion=.10, lights={(0, 1): Fixed(1, 1, .05)}, use="office", **kw)
WS = Window(.636, 1.53, Fixed(1, 1, .1), use="stair", **{**kw, "frame": .068, "depth": .2})
W0 = Window(.95, .85, Fixed(2, 1, .04), depth=.2, mat=CR, use="office", lod2=False)
COMB = Comb(reveal=PK, surround=(P.flat(.03, .005), PK), use="library")


# ================================================================ terracotta lining of the niche
S1 = SPR - 2.25; S = 2 * S1 + np.pi * RN; YC, HW = 1.1875, .8325         # modelled flat: x across the jamb, z along it from 2.25 m up the left side over the crown and down the right side, out = -y


def bend(b, t):
    """Put what was drawn flat onto the inside of the arch."""
    for l in ALL:
        P_, N, T, E, I = t.geo[l].arrays()
        if not len(P_): continue
        s, r = P_[:, 2], RN + P_[:, 1]; f = np.clip((s - S1) / RN, 0, np.pi); c, q = np.cos(f), np.sin(f); o = -N[:, 1]; z = SPR + r * q + np.minimum(s, S1) - S1 - np.maximum(s - S1 - np.pi * RN, 0)
        b.emit(np.c_[AX - r * c, P_[:, 0] + YC, z], I, np.c_[c * o + q * N[:, 2], N[:, 0], c * N[:, 2] - q * o], T, E[:, 0], tint=E[:, 1], seed=E[:, 2], lod=(l,), uv_done=True)


def facets(p, T, mat, lod=FINE):
    """Loose flat triangles that face the viewer: leaves, petals, beads."""
    T = np.array(T, float).reshape(-1, 3, 3); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); f = n[:, 1] > 0; T[f] = T[f][:, ::-1]; n[f] *= -1; V = T.reshape(-1, 3); p.emit(V, np.arange(len(V)).reshape(-1, 3), np.repeat(n, 3, 0), V[:, [0, 2]], mat, lod=lod)


def leaves(p, at, ang, size, h, mat, w=.42, rise=.028):
    """Pointed leaves with a raised rib, base at `at` (n, 2), pointing toward ang (radians, 0 = right), foot h above the ground plane."""
    at = np.asarray(at, float).reshape(-1, 2); n = len(at); ang, size, h = (np.broadcast_to(v, n)[:, None] for v in (ang, size, h)); d = np.c_[np.cos(ang), np.sin(ang)]; e = np.c_[-d[:, 1], d[:, 0]]; f = lambda a, c, z: (lambda q: np.c_[q[:, :1], -(h + z), q[:, 1:]])(at + d * size * a + e * size * c)
    B, T, L, R, M = f(0, 0, 0), f(1, 0, .006), f(.42, w / 2, .002), f(.42, -w / 2, .002), f(.45, 0, rise); facets(p, np.concatenate([np.stack(q, 1) for q in ((B, R, M), (R, T, M), (T, L, M), (L, B, M))]), mat)


def cones(p, at, rx, rz, n, h0, h1, mat, lean=0.0, phase=0.0):
    """Low cones or tilted shingles on an n-sided foot: h0 at the rim (lean: the upper edge stands this much higher), h1 in the middle."""
    at = np.asarray(at, float).reshape(-1, 2); t = np.arange(n) * 2 * np.pi / n + phase; q = np.stack([at[:, :1] + np.cos(t) * rx, -(h0 + lean * np.sin(t)) * np.ones((len(at), 1)), at[:, 1:] + np.sin(t) * rz], -1); m = np.stack([at[:, 0], np.full(len(at), -h1), at[:, 1]], -1)[:, None]; facets(p, np.stack([np.broadcast_to(m, q.shape), q, np.roll(q, -1, 1)], 2), mat)


def stadium(s, a, r, n=8): t = np.radians(np.linspace(0, 180, n + 1)); return np.r_[np.c_[-np.cos(t) * r, s - a + r - np.sin(t) * r], np.c_[np.cos(t) * r, s + a - r + np.sin(t) * r]]


def lining(b):
    t = Part(b._seed); rng = np.random.default_rng(1916); st = np.r_[-.1, S1 / 2, np.linspace(S1, S - S1, 29), S - S1 / 2, S + .1]; side = lambda x, h, mat, st=st, lod=FINE, **k: t.grid(np.stack([np.c_[np.full(len(st), a), np.full(len(st), -c), st] for a, c in zip(x, h)]), mat, lod=lod, **k)
    side((Y0 + .006 - YC, -HW), (0, 0), PK); side((HW, BACK - YC), (0, 0), WH); st2 = np.r_[.62, st[1:-1], S - .62]
    for z0, z1 in ((-.1, .62), (S - .62, S + .1)): side((-HW, HW), (0, 0), PK, np.array([z0, z1]))
    e = ((HW, 0), (HW, .035), (.815, .045), (.645, .045), (.625, .062), (.60, .062), (.585, .012)); side([-a for a, _ in e], [c for _, c in e], TC, st2, sharp_u=range(1, 6)); side([a for a, _ in e][::-1], [c for _, c in e][::-1], TC, st2, sharp_u=range(1, 6))
    ov = 2.375 + 1.97 * np.arange(8); st3 = np.unique(np.round(np.r_[st2, np.arange(.86, S - .62, .24)], 4)); st3 = st3[np.r_[True, np.diff(st3) > .05]]; st3[-1] = S - .62; pipes = unary_union([Polygon(stadium(ov[k], .6, .225)) for k in (2, 5)])
    for z0, z1 in zip(st3, st3[1:]): face(t, box(-.585, z0, .585, z1).difference(pipes), -.012, TC)
    side((-HW, HW), (.03, .03), TC, np.r_[.62, np.linspace(S1, S - S1, 11), S - .62], (1,))
    for k in (2, 5): lip(t, stadium(ov[k], .6, .225), -.012, .42, TC); q = stadium(ov[k], .6, .225); t.poly(np.c_[q[:, 0], np.full(len(q), .42), q[:, 1]], "shadow_void", lod=FINE)                          # two of the ovals are openings
    # rope borders: overlapping discs with an eye
    z = np.arange(1.10, S - 1.08, .0855)
    for x in (-.73, .73): at = np.c_[np.full(len(z), x), z]; cones(t, at, .080, .062, 6, .056, .076, TC, .016, np.pi / 6); cones(t, at + [0, .012], .021, .021, 4, .070, .092, TC)
    # eight ovals with a gadrooned rim, eared frames between them
    rim = Profile(.115, .010).to(.115, .040).to(.060, .070).to(0, .036).to(0, 0); ear = [(-.33, -.30), (-.20, -.30), (-.20, -.205), (.20, -.205), (.20, -.30), (.33, -.30), (.33, .30), (.20, .30), (.20, .205), (-.20, .205), (-.20, .30), (-.33, .30)]; hole = [(-.2, -.135), (.2, -.135), (.2, .135), (-.2, .135)]
    for k, s in enumerate(ov):
        t.surround(stadium(s, .6, .225), rim, TC, closed=True, lod=FINE, bevel=0); q = stadium(s, .6 + .06, .225 + .06, 11); d = np.roll(q, -1, 0) - q; L = np.r_[0, np.cumsum(np.linalg.norm(d, axis=1))]; g = np.linspace(0, L[-1], 35)[:-1]; i = np.clip(np.searchsorted(L, g, "right") - 1, 0, len(q) - 1); u = d[i] / np.maximum(np.linalg.norm(d[i], axis=1), 1e-9)[:, None]; pt = q[i] + u * (g - L[i])[:, None]
        nrm = np.c_[u[:, 1], -u[:, 0]]; leaves(t, pt - nrm * .055, np.arctan2(nrm[:, 1], nrm[:, 0]), .115, .052, TC, .46, .040)
        if k not in (2, 5): inner = Polygon(stadium(s, .56, .185)); g = np.array([(x, s + j * .12) for x in (-.12, 0, .12) for j in range(-4, 5) if inner.contains(LineString([(x, s + j * .12), (x + .001, s + j * .12)]))]); cones(t, g, .017, .034, 4, .012, .027, TC)
        for x in (-1, 1):
            for j in (-1, 1): t.box(x * .45, x * .60, -.072, -.012, s + j * .45 - .024, s + j * .45 + .024, TC, skip="B", lod=FINE, bevel=0); leaves(t, [(x * .60, s + j * .45 + .03), (x * .46, s + j * .45 + .035)], [np.pi - .3 if x > 0 else .3, 1.2 if x > 0 else 1.9], .11, .05, TC)
            t.disc(x * .515, -.012, s, .088, .026, TC, 10, r1=.076); a = np.arange(5) * 2 * np.pi / 5 + k; leaves(t, np.c_[x * .515 + np.cos(a) * .012, s + np.sin(a) * .012], a, .066, .040, TC, .8, .022); cones(t, [(x * .515, s)], .022, .022, 5, .050, .082, TC)
            for j in (-1, 1): cones(t, [(x * .085, s + j * .73)], .052, .052, 7, .040, .082, TC); a = np.linspace(.15, 1.4, 4); leaves(t, np.tile([x * .13, s + j * .72], (4, 1)), (a if x > 0 else np.pi - a) * j, .12, .030, TC)
    for s in 1.39 + 1.97 * np.arange(9):
        with t.at(0, -.012, s, tilt=(90, 0)) as q: q.extrude(ear, 0, .046, TC, holes=[hole], lod=FINE, bevel=0)
        cones(t, [(x, s + j) for x in (-.12, 0, .12) for j in (-.06, .06)], .017, .034, 4, .012, .027, TC)
    # garlands of leaves and fruit on both sides
    for x in (-1, 1):
        n = 250; z = np.linspace(1.12, S - 1.12, n) + rng.normal(0, .012, n); near = np.abs(z[:, None] - ov).min(1); c = .405 - .075 * np.clip((near - .58) / .12, 0, 1) * np.clip((.86 - near) / .10, 0, 1); at = np.c_[x * (c + rng.normal(0, .018, n)), z]
        leaves(t, at, np.pi / 2 + rng.normal(0, .95, n), rng.uniform(.085, .135, n), rng.uniform(.03, .062, n), TC, .5, .034); q = at[::4] + rng.normal(0, .02, (len(at[::4]), 2)); cones(t, q, .025, .025, 5, .05, .088, TC, phase=.4)
    # the foot on each side: leaf band on a small bracket, a shallow bowl, a broken scroll pediment
    for far in (0, 1):
        with t.at(0, 0, S if far else 0, tilt=(0, 180 if far else 0)) as p:
            p.slab([(0, .47), (-.045, .47), (-.095, .62), (-.095, .65), (0, .65)], -HW - .02, HW + .02, TC, lod=FINE); x = np.linspace(-.76, .76, 11); leaves(p, np.c_[x, np.full(11, .478)], np.pi / 2 - .12, .15, .062, TC, .80, .045)
            with p.at(0, 0, .655) as q: q.bracket(.40, .17, .255, TC, kind="scroll", lod=FINE)
            p.box(-HW, HW, -.135, 0, .65, .70, TC, skip="B", lod=FINE, bevel=0); a = np.radians(np.linspace(180, 0, 15)); R = ((.22, .655), (.38, .685), (.475, .735), (.50, .785), (.44, .800)); p.grid(np.stack([np.stack([np.cos(a) * r, -np.sin(a) * r * .42 - .02, np.full(15, z)], -1) for r, z in R], 1), TC, sharp_v=[3], sharp_u=range(15), lod=FINE)
            for x in (-1, 1):
                q = np.array(spiral(.105, 1.4, 16, start=60 if x > 0 else 120, ccw=x > 0)); p.pipe(np.c_[x * .20 + q[:, 0], np.full(len(q), -.075), .985 + q[:, 1]], .024, TC, n=(5,), lod=FINE); cones(p, [(x * .20, .985)], .07, .07, 8, .02, .085, TC)
                p.pipe([(x * .24, -.06, .90), (x * .42, -.055, .825), (x * .58, -.05, .805)], .022, TC, n=(5,), lod=FINE); a = np.array([1.45, 1.0, .5]); leaves(p, [(x * .05, .85), (x * .30, .90), (x * .44, .85)], a if x > 0 else np.pi - a, .17, .03, TC, .6, .04); leaves(p, [(x * .73, .80)] * 3, np.pi / 2 + np.array([-.45, 0, .45]), .26, .045, TC, .42, .05)
    bend(b, t)


# ================================================================ the building
def low(f, q, op, x, y, z):
    """A small opening low down, where the foot of the wall stands proud: cut through the foot q and the wall f."""
    q.put(op, q.u_of(x, y), z); f.put(Opening(op.w, op.h, depth=.30, reveal=ST, lod2=False), f.u_of(x, y), z)


def main_block(b):
    w = b.walls([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], z1=SOF, mat=MB, name="main"); F, E, R, N = w; u, v = (lambda x: x - X0), (lambda y: y - Y0)
    w.zone(-9, 1.5, ST); E.zone(-9, LO, WH); w.zone(10.235, 10.74, PK); w.zone(10.74, 12, TC)

    # -------- Quad front
    for x in UP: F.put(W2, u(x), 8.055)
    for x in (12.18, 16.57): F.put(W1, u(x), 2.475); F.put(Panel(1.87, .27, GR, 0), u(x), 5.15)
    for x in (3.56, 6.44): F.put(WT, u(x), 2.475); F.put(Panel(1.87, .17, WH, 0), u(x), 5.58)
    F.put(WV, u(27.08), 2.475); F.put(Panel(1.87, .25, WH, 0), u(27.08), 5.12); F.put(WS, u(14.59), 2.83)
    for x in ARC: F.put(COMB, u(x), 1.70)
    F.put(Panel(X1 - 1.0 - 24.99, .369, PK, 0), u((X1 - 1.0 + 24.99) / 2), 1.33)
    k = F.recess(Arch(2 * RN, SPR + RN - .60, shape="round", depth=BACK - Y0, reveal=PK, surround=(Profile(.065, 0).to(.065, .005).to(.012, .005).to(0, -.006), PK), segs=(36, 12, 6)), u(AX), .60, mat=WH); k.put(Screen(use="lobby"), k.L / 2, LAND)
    with F.on(u(18.7), 10.0) as p: p.slab([(0, .06), (-.10, .04), (-.30, .0), (-.33, .05), (-.33, .16), (-.05, .26), (0, .22)], -.20, .20, "paint_black", lod=MID); p.quad((-.17, -.334, .06), (.17, -.334, .06), (.17, -.334, .15), (-.17, -.334, .15), "lamp_glow", lod=FINE)

    # -------- south-west end
    for d in (-4.0, 0, 4.0): E.put(COMB, v(MY + d), 1.70)
    for d in (-4.27, -1.42, 1.42, 4.27): E.put(W2, v(MY + d), 8.055)
    E.put(Panel(E.L - 2.0, .369, PK, 0), E.L / 2, 1.33)
    with E.on(v(MY), 6.42) as p: cartouche(p)

    # -------- pilasters on the corners, foot, base moulding with its drop beside the steps
    for f, a, z, wr in ((F, 0, HI, (1.0, 0)), (F, F.L - 1.0, LO, (0, 1.0)), (R, 0, LO, (1.0, 0)), (R, R.L - 1.0, HI, (0, 1.0))): q = f.pier(a, a + 1.0, z + .70, 10.235, .05, wrap=wr, mat=PK); q.band(z + .88, PBASE, PK, lod=MID); q.band(9.965, PCAP, PK, lod=MID)
    q = F.pier(0, u(19.37), None, HI, .08, wrap=(3.2, 0), mat=ST).front_side
    for x, z, a, h in ((1.985, 1.05, .63, .45), (9.385, .92, 1.17, .41), (18.38, .867, 1.24, .44)): low(F, q, Window(a, h, Louver(.09, "louver"), depth=.10, frame=.03, mat=ST, lod2=False), x, Y0, z)
    q = F.pier(u(24.283), F.L, None, LO, .08, wrap=(0, E.L), mat=ST); q[2].zone(-9, 9, WH); low(E, q[2], W0, X1, 14.5, -1.10)
    T = dict(tol=(0, .02, .2)); b.sweep([(X0, 3.2), (X0, Y0), (AX - RN, Y0), (AX - RN, BACK)], BASE, WH, z=HI, **T); b.sweep([(AX + RN, BACK), (AX + RN, Y0), (24.22, Y0)], BASE, WH, z=HI, **T); b.sweep([(25.2, Y0), (X1, Y0), (X1, Y1), (29.35, Y1)], BASE, WH, z=LO, **T)
    turn = Profile(); turn.p = [(z, a) for a, z in BASE.p]; turn.s = list(BASE.s)
    with F.on() as p: p.surround([(u(25.2), LO), (u(24.283), LO), (u(24.283), HI), (u(24.22), HI)], turn, WH, caps=False)
    for x in (AX - RN, AX + RN): q = [(x, Y0, .4), (x, BACK, .4), (x, BACK, 2.27), (x, Y0, 2.27)]; b.quad(*(q if x < AX else q[::-1]), WH, lod=FINE)

    # -------- bed mould of terracotta: a garland between small shields
    w.band(10.74, BED0, TC, lod=FINE); w.band(10.74, BED1, TC, lod=COARSE)
    for f in w: garland(f, near=f in (F, E))
    return w


def cartouche(p):
    """Carved panel over the middle arch: plain shield between scrolls and leaves, no emblem."""
    rng = np.random.default_rng(5); p.plate([(-.30, .0), (.30, .0), (.36, .22), (.50, .45), (.52, .80), (.62, .98), (.62, 1.08), (-.62, 1.08), (-.62, .98), (-.52, .80), (-.50, .45), (-.36, .22)], .05, TC); p.box(-.66, .66, -.11, 0, 1.02, 1.09, TC, skip="B", lod=MID)
    t = np.radians(np.arange(16) * 22.5); f = lambda r, h, y: [(np.cos(a) * r * (1 - .10 * max(0, -np.sin(a))), -y, .55 + np.sin(a) * h) for a in t]; p.loft([f(.27, .36, .05), f(.25, .34, .10), f(.17, .24, .135), f(.02, .03, .145)], TC, caps=False, lod=FINE)
    for x in (-1, 1):
        q = np.array(spiral(.10, 1.5, 16, start=90, ccw=x > 0)); p.pipe(np.c_[x * .40 + q[:, 0], np.full(len(q), -.085), .86 + q[:, 1]], .026, TC, n=(5,), lod=FINE); a = np.linspace(.2, 1.9, 11); at = np.c_[x * (.33 + .06 * np.cos(a * 2)), np.linspace(.12, .86, 11)]; m = lambda g: g if x > 0 else np.pi - g
        leaves(p, at, m(np.linspace(-.7, .9, 11)), np.linspace(.30, .24, 11), .05, TC, .52, .05); leaves(p, at + [x * .04, .02], m(np.linspace(.5, 1.6, 11)), .17, .06, TC, .6, .05)
    cones(p, rng.normal(0, 1, (7, 2)) * [.07, .03] + [0, .12], .035, .035, 6, .06, .12, TC); leaves(p, [(0, .10)] * 5, np.linspace(3.7, 5.7, 5), .16, .05, TC, .6, .04)


def mids(f, half=1.0):
    """Where the modillions stand along a side (half=.5: also half way between them)."""
    c = AX - X0 if f.i == 0 else X1 - AX if f.i == 2 else f.L / 2; k = np.arange(-60, 61); x = c + (k + (.5 if f.i % 2 == 0 and half == 1.0 else 0)) * 1.595 * half; return x[(x > .25) & (x < f.L - .25)]


def garland(f, near):
    """Roll of leaves on the bed mould, a small shield every 0.8 m."""
    if near:
        U = np.linspace(-.12, f.L + .12, int(f.L / .085)); a = np.radians((-80, 0, 80)); G = np.stack([np.stack([U, -(.085 + (.075 + .022 * np.sin(U * 2 * np.pi / .27 + 2.4 * q)) * np.cos(q)), 10.905 + .095 * np.sin(q) + .010 * np.sin(U * 2 * np.pi / .27)], -1) for q in a], 1)
        with f.on() as p: p.grid(G, TC, lod=FINE)
    else:
        with f.on() as p: p.sweep([(-.1, 0), (f.L + .1, 0)], Profile(.05, .08).to(.15, .10).to(.18, .16).to(.15, .24).to(.05, .26), TC, z=10.74, caps=False, lod=FINE)
    for x in mids(f, .5):
        with f.on(x, 10.80) as p: p.box(-.085, .085, -.205, -.05, .005, .225, TC, skip="B", lod=FINE, bevel=.012 if near else 0)


def eaves(b, w, r):
    r.eaves(w, drop=EAVE - SOF, slope=False, mat=BZ, fascia=Profile(-.03, -.15).to(.012, -.15).to(.030, -.03).to(.0, -.02).to(-.03, -.02), fascia_mat=BZ)
    for f in w:
        x = mids(f); near = f.i < 2
        for q in x:
            with f.on(q, SOF) as p:
                p.box(-.205, .205, -.95, -.30, -.06, .0, TC, skip="TB", lod=(1,)); p.box(-.205, .205, -.95, -.30, -.06, .0, TC, skip="TBD", lod=FINE, bevel=0); a, c, e, g = -.16, .16, -.905, -.36; O, J = [(-.205, -.95), (-.205, -.30), (.205, -.30), (.205, -.95)], [(a, e), (a, g), (c, g), (c, e)]
                for i in range(4): j = (i + 1) % 4; p.quad((*O[i], -.06), (*O[j], -.06), (*J[j], -.06), (*J[i], -.06), TC, lod=FINE); p.quad((*J[i], -.06), (*J[j], -.06), (*J[j], -.045), (*J[i], -.045), TC, lod=FINE)
                p.quad((a, e, -.045), (a, g, -.045), (c, g, -.045), (c, e, -.045), TC, lod=FINE)
                if near:
                    for s in (-1, 1): V = [(s * .075 + np.cos(t) * .045, -.83 + np.sin(t) * .045, -.045) for t in np.arange(7) * 2 * np.pi / 7]; m = (s * .075, -.83, -.066); [p.poly([V[(i + 1) % 7], m, V[i]], TC, lod=FINE) for i in range(7)]
        vent = {0: (13, 7, 19, 1, 25), 1: (2, 7), 2: (13, 7, 19), 3: ()}[f.i]                                                    # between the modillions slabs of brown marble, some openings with wire mesh
        for k, (a, c) in enumerate(zip(x, x[1:])):
            with f.on(0, SOF) as p: p.quad((a + .305, -.94, -.008), (a + .305, -.31, -.008), (c - .305, -.31, -.008), (c - .305, -.94, -.008), "shadow_void" if k in vent else PK, tint=None if k in vent else 108, lod=MID)
    def pipe(f, u, z):                                                                                                         # square bronze downpipes: out of the soffit, back to the wall, round the base
        g = float(b.ground(*f.point(u, .35)))
        with f.on(u) as p:
            p.sweep([(0, -.61, SOF), (0, -.61, 10.80), (0, -.105, 10.45), (0, -.105, z + 1.02), (0, -.31, z + .74), (0, -.31, g + .16), (0, -.44, g + .03)], Profile(-.05, -.075).to(.05, -.075).to(.05, .075).to(-.05, .075).to(-.05, -.075), BZ, up=(1, 0, 0), lod=MID, caps=False, tol=(0, 0, 0), min_out=(0, 0, 9), path_tol=(0, 0, 0))
            for h in (10.40, 8.5, 5.4, z + 1.10): p.box(-.10, .10, -.17, 0, h - .018, h + .018, BZ, skip="B", lod=FINE)
    F, E, R, N = w
    for x, z in ((1.08, HI), (14.16, HI), (28.38, LO), (42.70, LO)): pipe(F, x - X0, z)
    for x, z in ((42.7, LO), (33.92, LO), (14.16, HI), (1.08, HI)): pipe(R, X1 - x, z)


def entrance(b):
    """Five marble steps between cheek blocks and the walk in front of them."""
    M = dict(tint=120); x0, x1 = 20.443, 23.206; b.box(19.60, 24.05, .76, BACK, 1.45, LAND, WH, skip="DBLRF", **M); ys, zs = (.70, .36, .044, -.239, -.565), (LAND, 1.403, 1.246, 1.089, .932)
    for k in range(1, 5):
        a, c = ((x0, x1), (x0, x1), (x0, x1), (20.345, 23.313), (20.018, 23.613))[k]; b.box(a, c, ys[k], ys[k - 1] + .06, zs[k] - .055, zs[k], WH, skip="B" if k > 2 else "BLR", **M); b.box(a + .02, c - .02, ys[k] + .02, ys[k - 1] + .06, zs[k] - (.16 if k < 4 else .6), zs[k] - .055, WH if k < 4 else "step_concrete", skip="BTD" if k > 2 else "BLRTD", **M)
    b.box(x0, x1, .70, .76, LAND - .055, LAND, WH, skip="BLR", **M); b.quad((x0, .72, 1.39), (x1, .72, 1.39), (x1, .72, 1.51), (x0, .72, 1.51), WH, **M)
    for a, c, s in ((19.37, x0, 1), (x1, 24.283, -1)):
        b.box(a, c, -.18, .9, .0, 1.49, WH, skip="DBT", **M); b.box(a - (.02 if s > 0 else 0), c + (0 if s > 0 else .02), -.206, 1.2, 1.49, LAND - .004, WH, skip="B", **M); b.collide_box(a, c, -.18, .9, .0, LAND)
    b.collide_quad((x0, -.90, .776), (x1, -.90, .776), (x1, .70, LAND), (x0, .70, LAND)); b.collide_quad((19.6, .70, LAND), (24.05, .70, LAND), (24.05, BACK, LAND), (19.6, BACK, LAND))
    for x in (AX - RN + .22, AX + RN - .22): q = [(x, .0, 1.5), (x, BACK, 1.5), (x, BACK, 6), (x, .0, 6)]; b.collide_quad(*(q if x < AX else q[::-1]))
    X, Y = np.linspace(18.4, 25.5, 6), np.linspace(-3.4, -.20, 5); g = lambda x, y: float(b.ground(x, y)); H = np.array([[max(g(x, y) + .012, (g(x, -3.4) + .012) * (1 - k) + .775 * k) for y, k in zip(Y, np.linspace(0, 1, 5) ** .6)] for x in X]); G = np.dstack([*np.meshgrid(X, Y, indexing="ij"), H])
    b.grid(G, "step_concrete", G[:, :, :2]); i = np.arange(30).reshape(6, 5); b.collide(G.reshape(-1, 3), np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)]))
    for e in (np.c_[np.full(5, X[-1]), Y, H[-1]], np.c_[np.full(5, X[0]), Y, H[0]][::-1]): b.grid(np.stack([e - [0, 0, .5], e], 1), "step_concrete")
    b.note("Carlos Hall: the drawn ground along the Quad front lies 0.2 to 0.35 m lower than the real one, so a concrete apron carries the walk up to the entrance steps.")


def grounds(b):
    """Grating over the areaway of the south-west half, and the pipe railing along it."""
    y = -1.08; g = lambda x, y: float(b.ground(x, y)); X = np.linspace(31.0, 44.6, 9); top = lambda x: np.interp(x, (30.8, 43.0), (1.47, 1.18))
    for a, c in zip(X, X[1:]):
        z = [max(g(x, -1.0), g(x, -.4), g(x, -.2)) + .03 for x in (a, c)]; b.poly([(a, -1.02, z[0]), (c, -1.02, z[1]), (c, -.19, z[1]), (a, -.19, z[0])], "louver"); b.quad((a, -1.02, z[0] - .3), (c, -1.02, z[1] - .3), (c, -1.02, z[1]), (a, -1.02, z[0]), "step_concrete", lod=MID)
        for q in np.arange(a, c, .14): h = np.interp(q, (a, c), z); b.box(q - .010, q + .010, -1.02, -.19, h + .002, h + .014, BZ, skip="BD", lod=FINE)
    path = [(30.8, y), (44.95, y), (44.95, 5.6)]; h = lambda p: float(top(p[0]) if p[1] < 0 else np.interp(p[1], (-1.08, 5.6), (1.15, .42)))
    for d in (0, -.47): b.pipe([(*p, h(p) + d) for p in path], .024, "paint_black", n=(7, 4, 0))
    for p in [(x, y) for x in np.arange(30.8, 44.9, 1.9)] + [(44.95, q) for q in (-1.08, .85, 2.75, 4.65, 5.6)]: b.pipe([(*p, g(*p) - .2), (*p, h(p))], .024, "paint_black", n=(7, 3, 0), caps=False)
    for p, q in zip(path, path[1:]): b.collide_quad((*p, h(p) - 1.2), (*q, h(q) - 1.2), (*q, h(q)), (*p, h(p))); b.collide_quad((*q, h(q) - 1.2), (*p, h(p) - 1.2), (*p, h(p)), (*q, h(q)))
    b.note("Carlos Hall: the south-west half stands behind an areaway 1.7 m deep under a steel grating; the grating lies on the drawn ground, the pit is not there.")


def rear(b, w):
    F, E, R, N = w; r = lambda x: X1 - x
    for x in UP:
        if not 24 < x < 30.4: R.put(W2, r(x), 8.055)
    R.pier(r(25.0), r(AX + 1.82), None, HI, .08, mat=ST); ne = R.pier(r(AX - 1.82), R.L, None, HI, .08, wrap=(0, 3.3), mat=ST).front_side; sw = R.pier(0, r(29.35), None, LO, .08, mat=ST).front_side
    for x in ARC:
        R.put(COMB, r(x), 1.70); R.put(COMB, r(2 * AX - x), 2.33); low(R, ne, W0, 2 * AX - x, Y1, -1.1)
        if x > 33: low(R, sw, W0, x, Y1, -1.1)
    R.put(Panel(X1 - 1.0 - 29.35, .369, PK, 0), r((X1 - 1.0 + 29.35) / 2), 1.33); R.put(W1, r(16.57), 2.475); R.put(RearLight(reveal=PK, use="stair"), r(AX), 3.40)
    b.note("Carlos Hall, rear: great stair window as in a photograph of the 2000s taken through it, door and lintel as in a photograph of 1960; the other windows repeat the Quad front, after a small aerial view of the 1960s.")
    # the door of 1916 under its carved lintel
    R.put(Door(2.95, 3.84, leaves=2, leaf=Leaf("gp", (.62,), stile=.12, kick=.25, hmat=BZ), side=.46, side_light=Fixed(1, [.36], .035), transom=.62, transom_cols=3, mat=BZ, frame=.07, mullion=.07, depth=.45, reveal=WH, use="lobby"), r(AX), -1.17)
    R.put(Panel(6.5, .62, WH, 0), r(AX), 2.69)
    with R.on(r(AX)) as p:
        p.letters("SCHOOL OF LAW", .275, GR, z=2.90, width=2.93); p.box(-3.3, 3.3, -.07, 0, 3.31, 3.40, WH, skip="B", lod=MID)
        for s in (-1, 1):
            with p.at(s * 1.64, 0, -1.17) as q: q.pilaster(.32, 3.84, .06, WH, base=False, cap=Profile().by(.015).by(0, .05).by(-.01).by(0, .07).by(.02).cyma(.03, .06, True).by(0, .05).back())
            for d in (1.67, 2.78): c = np.radians(np.linspace(0, 180, 9)); p.plate([(s * d - .17, 2.86), (s * d + .17, 2.86)] + [(s * d + np.cos(a) * .17, 3.07 + np.sin(a) * .17) for a in c], .022, WH, lod=FINE)
            rng = np.random.default_rng(7); at = np.c_[s * np.linspace(1.92, 2.53, 22), 3.02 - .10 * np.sin(np.linspace(0, np.pi, 22)) + rng.normal(0, .03, 22)]; leaves(p, at, rng.uniform(0, 6.3, 22), .13, .012, WH, .55, .04); cones(p, at[::2] + rng.normal(0, .02, (11, 2)), .035, .035, 6, .02, .075, WH)
    T = dict(tol=(0, .02, .2)); b.sweep([(25.0, Y1), (AX + 1.86, Y1), (AX + 1.86, Y1 - .04)], BASE, WH, z=HI, **T); b.sweep([(AX - 1.86, Y1 - .04), (AX - 1.86, Y1), (X0, Y1), (X0, 13.4)], BASE, WH, z=HI, **T)
    # terrace before it with a stucco parapet, steps down to the north-east (lidar 2018)
    z, y0, y1 = -1.20, Y1, 18.62; b.terrace([(19.15, y0), (25.0, y0), (25.0, y1 + .3), (19.15, y1 + .3)], z, "step_concrete", wall_mat=ST, coping=False)
    with b.at(19.15, (y0 + y1) / 2, z, rot=-90) as p: p.steps(y1 - y0, 9, rise=.165, run=.27, mat="step_concrete"); p.handrail([(.80, 0, 0), (.80, -2.43, -1.485)], end=.3)
    b.slab([(y1, -3.4), (y1 + .28, -3.4), (y1 + .28, -.45), (y1, -.45)], 19.4, 25.0, ST); b.slab([(y1 - .04, -.45), (y1 + .32, -.45), (y1 + .32, -.36), (y1 - .04, -.36)], 19.36, 25.0, WH)
    q = [(19.4, -.45), (16.8, -1.95), (16.8, -3.4), (19.4, -3.4)]; b.poly([(x, y1 + .28, h) for x, h in q[::-1]], ST); b.poly([(x, y1, h) for x, h in q], ST)
    b.poly([(16.8, y1 - .04, -1.86), (19.4, y1 - .04, -.36), (19.4, y1 + .32, -.36), (16.8, y1 + .32, -1.86)], WH); b.quad((16.8, y1 + .28, -3.4), (16.8, y1, -3.4), (16.8, y1, -1.95), (16.8, y1 + .28, -1.95), ST); b.collide_box(16.8, 25.0, y1, y1 + .28, -3.4, -.4)
    # stair and lift tower of 1985, faced with smooth slabs, and the low entrance beside it
    t = [(25.0, 14.45), (29.35, 14.45), (29.35, 18.68), (25.0, 18.68)]; l = [(24.75, 10.45), (29.45, 10.45), (29.45, 14.45), (24.75, 14.45)]; b.walls(t, z1=14.25, mat=WH, name="tower"); b.deck(offset_ring(t, .95), 14.25, 14.52, "concrete_smooth", top="roof_membrane", collide=False)
    b.walls(l, z1=13.88, z0=12.0, mat=WH, name="tower-low", shadow=False, collide=False); b.flat_roof(l, 13.88)
    with b.at(25.25, 10.9, 13.88) as p: p.equipment(.9, 1.0, .85)
    a = [(29.35, 16.70), (32.35, 16.70), (32.35, 18.95), (29.35, 18.95)]; q = b.walls(a, z1=.41, mat=WH, name="annex", shadow=False); b.flat_roof(a, .41); g = max(float(b.ground(x, 19.4)) for x in (30, 31, 32))
    q.back.put(Door(1.9, 2.35, leaves=2, leaf=Leaf("g", (), stile=.09), mat=BZ, depth=.3, use="lobby"), q.back.L / 2, g + .02); b.box(29.7, 32.0, 18.95, 20.5, g - .4, g + .02, "step_concrete", skip="D", collide=True)
    b.note("Carlos Hall, rear: the tower of 1985 is measured (lidar, photograph of the 2000s), its windows and the door in the low annex beside it are guesses.")


def build():
    b = Building("carlos-hall", "Michael C. Carlos Hall", osm=["way/288252107"], origin=(-14.45, -46.11), angle=-143.8, floors=(-2.7, 1.56, 7.1))
    w = main_block(b); r = b.roof(walls=w, overhang=OV, z=EAVE, stages=[stage(run=.95, rise=.085), stage(pitch=18.3)], holes=[[(25.0, 14.45), (29.35, 14.45), (29.35, 18.68), (25.0, 18.68)], [(24.75, 10.45), (29.45, 10.45), (29.45, 14.45), (24.75, 14.45)]])
    eaves(b, w, r); lining(b); entrance(b); grounds(b); rear(b, w); return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
