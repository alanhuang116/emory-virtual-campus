"""Michael C. Carlos Hall (Henry Hornbostel 1916, altered by Michael Graves 1985), the old School of Law on the Quad. Emory no. 1570, OSM way/288252107.

Frame: x runs to the right (south-west) along the Quad front, y into the building (south-east), z = world height. Outline and roof from the 2018 lidar (its points reach .25 to .44 m beyond the
real eaves, by the direction of flight, as calibrated on the Administration Building); Quad front and south-west end from seven photographs solved together with that outline
(poses/carlos-hall*.json): 2 to 4 cm. The rear is pieced together: stair window from an interior photograph and one of 1960, door and terrace of 1960, the rest lidar and aerial photographs; see the notes.
The ornament is drawn in the units of a first solution that was 1.2 % too large; old(b) is the frame that brings it to its real size and place."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from shapely.geometry import LineString, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import polygonize, unary_union
from kit import *
from kit.mesh import earcut2, unit
from kit.openings import _inset
from kit.walls import Facade

MB, WH, GR, PK, ST, TC, CR, BZ, TI = "marble_calico", "marble_white", "marble_grey", "marble_pink", "stucco_greige", "terracotta_cream", "paint_cream", "bronze_dark", "roof_tile_flat_brown"
BL, LN, CC, JT, SL, CO = "marble_block", "stucco_cream", "walk_concrete", "paint_umber", "cast_stone_tan", "marble_coursed"       # calm marble of steps, cheeks and base; terracotta in the niche, paler than under the eaves; walk; open joints; slabs of brown marble in the soffit
X0, X1, Y0, Y1, AX, MY = .125, 43.605, .31, 16.375, 21.865, 8.3425        # wall faces, axis of the entrance, middle of the narrow ends
RIM, OV, SOF, GUT = 11.315, 1.19, 11.181, .615                            # top of the lowest tiles, overhang of the steel edge (the tiles reach .035 further), underside of the eaves, distance of the standing gutter from the edge
K, PX, PY, PZ = .9877, .3084, .4186, .1386                                # size and place of the first solution
A_, R_, S_, B_, L_ = 21.825, 2.208, 8.05, 2.24, 1.56                      # in its units: axis, radius, springing line and back of the entrance niche, landing
RN, SPR, BACK, LAND = R_ * K, PZ + S_ * K, PY + B_ * K, PZ + L_ * K       # the same for real: 2.181, 8.090, 2.631, 1.679
LI, ET, PE = "limestone_plain", "marble_etowah", "marble_peach"      # edges of the window linings; rose slabs with bold veins across; tan slabs with soft streaks along them
ROSE = [(4.8, 3.2), (22.3, 3.2), (8.5, 6.4), (7.2, 4.8), (14.3, 8.0), (38.3, 1.6), (48.8, 4.8), (9.2, 4.8), (.4, 3.2), (20.3, 3.2), (43.9, 6.4), (6.5, 6.4), (11.6, 1.6), (7.6, 1.6), (45.9, 6.4), (43.5, 0)]      # slabs of 2 x 1.6 m in the pattern of marble_pink (lower left corners): tan-rose with dark veins ...
PALE = [(44.5, 3.2), (19.4, 9.6), (24.6, 4.8), (27.7, 11.2), (21.1, 11.2), (12.3, 24.0), (17.8, 11.2), (44.8, 11.2)]                    # ... and cream with grey feathers (both lists from the twin building, Convocation Hall)
TWIN = 89                                                                  # every building sees the patterns shifted by its own number: with this one the slabs look as they do there
BOLD = [(9, 15), (14, 22), (15, 8), (9, 16), (22, 6), (21, 16), (20, 15), (12, 5), (4, 5), (3, 8), (7, 13), (22, 21)]                   # light cells of 1.90 x .98 m of marble_etowah
FRJ = [1.10, 2.42, 3.74, 5.06, 6.38, 7.70, 9.05, 10.37, 11.39, 13.25, 14.48, 15.72, 17.58, 18.90, 20.22, 21.56, 21.94, 23.51, 24.82, 26.14, 28.0, 29.32, 30.64, 31.96, 33.28, 34.6, 35.92, 37.24, 38.56, 39.88, 41.2, 42.5]     # joints of the frieze: x 10 to 28 from tour_8566 and 8138, the rest in the same step
ERJ = [1.78, 3.32, 5.12, 5.99, 7.89, 8.77, 10.42, 10.65, 11.5, 13.39, 14.97]                                                            # the same on the south-west end (fl_83063485)
UP = [AX + s * d for s, D in ((-1, (18.09, 15.23, 12.355, 9.53, 5.185)), (1, (5.185, 9.53, 12.355, 15.23, 18.09))) for d in D]   # windows of the upper floor
ARC = [AX + d for d in (9.985, 13.795, 17.64)]; LO, HI = .754, 1.6725     # great arches; foot of the base moulding on the two halves


def old(b): return b.at(PX, PY, PZ, scale=K)


# ---- mouldings, (out, up)
BASE = Profile().by(.10).by(0, .324).by(.04).by(0, .04).by(-.03).torus(.248, .125, 5).by(-.01).cavetto(-.035, .07, 3).by(-.005).by(0, .015).to(0, .707)
PBASE = Profile().by(.045).by(0, .045).torus(.075, .035).by(-.02).by(0, .02).to(0, .15)
PCAP = Profile().by(.012).torus(.045, .016).back(.006).by(0, .055).by(.012).cyma(.05, .085, True).by(.018).by(0, .075).to(0, .27)
BED0 = Profile().by(.05).by(0, .06).by(-.025).cavetto(.085, .21, 4).by(.03).cyma(.14, .12, n=4).by(.03).by(0, .05).to(0, .45)
BED1 = Profile().by(.05).by(0, .06).to(.19, .12).to(.19, .26).to(.31, .40).to(.31, .45).back()


BASE, PBASE, PCAP, BED0, BED1 = (q.scaled(K, K) for q in (BASE, PBASE, PCAP, BED0, BED1))


# ================================================================ glazing bars
def panes_of(region, segs):
    """Outlines of the panes when a glazed field is cut along its bars. Bars may run on beyond the edge."""
    out = []
    for q in polygonize(unary_union([region.exterior] + [LineString(np.round(s, 6)) for s in segs])):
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
            r = np.array(orient(q).exterior.coords)[:-1]; p.poly(at(c, prof[0][1]), mat, holes=[at(r, prof[0][1])[::-1]], lod=lod); w = np.array(orient(q.buffer(.012, join_style=2, mitre_limit=2)).exterior.coords)[:-1]; p.pane(w, prof[0][1] + .006, glass, lod=lod, k=k * 2.3); continue      # right behind the flat front: further back one would see past its edges from below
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


class Lined(Window):
    """Window whose stone lining, 5 mm proud of the wall, is drawn only near the camera."""
    def _build(self, p, mat):
        put = p.surround; p.surround = lambda *a, lod=ALL, **k: put(*a, lod=lod, **k) if 0 in lod else None
        try: super()._build(p, mat)
        finally: del p.surround


class Comb(Lined):
    """Great arch with hexagon glazing bars and a plain pane two meshes wide in its lower middle."""
    PEAKS, PITCH, DROP, PANE = (.85, 1.74, 2.63, 3.52, 4.42), .40, .12, 1.79
    def __init__(self, blind=None, plain=False, **kw):
        """blind: height over the sill of the lower edge of the white blind that hangs from the rail of the big pane. plain: fewer steps in the bars, for the rear."""
        super().__init__(2.51 * K, 4.675 * K, shape="round", frame=.087 * K, depth=.30 * K, mat=CR, segs=(24, 10, 4), **kw); self.blind, self.plain = blind, plain
    def region(self, l): o = _inset(self.outline(l) / K, self.frame / K); o[:2, 1] = .06; return o
    def inset2(self): return .12
    def _paint_fill(self, p, l, y): o = _inset(self.outline(2), .10); p.pane(np.c_[o[:, 0], np.maximum(o[:, 1], .10)], y, self.glass, lod=(l,))
    def fill(self, p, mat):
        with p.at(scale=K) as q: self.draw(q)
        x0, x1, z0, z1 = self.cell(2); p.quad((x0, -.05, z0), (x1, -.05, z0), (x1, -.05, z1), (x0, -.05, z1), self.glass, lod=FAR)
    def draw(self, p):
        y = self.depth / K; m = self.mat; q = self.region(0); reg = Polygon(q); S = self.PITCH; z = self.PANE
        mid = lambda s: (abs(s[0][0] + s[1][0]) / 2, (s[0][1] + s[1][1]) / 2); seg = [s for s in comb(S, 0, self.PEAKS, self.DROP, 1.2, 4.8, 0) if not (mid(s)[0] < S * 1.01 and mid(s)[1] < z)] + [((e * S, -.05), (e * S, z)) for e in (-1, 1)] + [((-S - .002, z), (S + .002, z))]
        face(p, Polygon(self.outline(0) / K).difference(reg), y, m); lip(p, q, y, y + .01, m); glaze(p, panes_of(reg, seg), ((0, .01 + y), (.020, y + .036)) if self.plain else ((0, .01 + y), (.012, .01 + y), (.024, y + .036)), m)
        o = self.outline(1) / K; p.poly(np.c_[o[:, 0], np.full(len(o), y + .055), o[:, 1]], m, lod=(1,)); r = Polygon(self.region(1)); a = r.bounds; cut = lambda z0, z1: np.array(orient(r.intersection(box(-9, z0, 9, z1))).exterior.coords)[:-1]
        if self.blind is None: p.pane(self.region(1), y, self.glass, lod=(1,))
        else:
            q = self.blind / K; p.quad((a[0], y + .032, q), (a[2], y + .032, q), (a[2], y + .032, z), (a[0], y + .032, z), "glass_frosted", lod=FINE)
            for z0, z1, g in ((a[1], q, self.glass), (q, z, "glass_frosted"), (z, a[3], self.glass)): p.pane(cut(z0, z1), y, g, lod=(1,))
        for s in seg[::2] if self.plain else seg:                                                                                                          # from 60 m: uprights, and the zigzags as level lines
            if abs(s[0][0] - s[1][0]) < 1e-6:
                g = LineString(s).intersection(r)
                if g.length > .2: (x, a), (_, c) = g.coords[0], g.coords[-1]; p.quad((x - .022, y - .006, min(a, c)), (x + .022, y - .006, min(a, c)), (x + .022, y - .006, max(a, c)), (x - .022, y - .006, max(a, c)), m, lod=(1,))
        for h in self.PEAKS[:-1:2 if self.plain else 1]: g = LineString([(-3, h - .06), (3, h - .06)]).intersection(r).bounds; [p.quad((a, y - .005, h - .085), (c, y - .005, h - .085), (c, y - .005, h - .035), (a, y - .005, h - .035), m, lod=(1,)) for a, c in ([(g[0], -S), (S, g[2])] if h < z else [(g[0], g[2])])]


class Screen(Window):
    """Metal and glass screen in the entrance niche. x from the axis, heights absolute in the numbers below, z = 0 at the landing."""
    R, RI, RP, RF, RM = 2.18, 2.075, 1.51, 1.395, 1.79                                                                         # radii: outside, border glass, post, field glass, bar in the middle of the border
    FOOT, SILL, PEAKS, DROP = L_, 5.145, (5.765, 6.885, 8.005, 9.125), .165                                                    # foot of the opening, foot of the honeycomb, its upper points and how far the lower points hang below them
    LIGHTS = (2.335, 2.495, 3.59, 3.916, 5.01, 5.337, 6.416, 6.72, 7.845, 8.045)                                               # levels in the legs: pane with a star, long lights, star ...
    BAR, NQ, STAR = ((0, .012), (.017, .012), (.022, .026), (.035, .045)), 5, (-.013, .013)                                    # section of the glazing bars; points of a quarter ellipse; flat front of the bars of the stars
    def __init__(self, **kw): super().__init__(2 * self.R * K, SPR + self.R * K - LAND, shape="round", depth=0.0, mat=CR, segs=(36, 14, 6), **kw)
    def inset2(self): return .16
    def fill(self, p, mat):
        with p.at(scale=K) as q: self.draw(q)
        x0, x1, z0, z1 = self.cell(2); p.quad((x0, -.05, z0), (x1, -.05, z0), (x1, -.05, z1), (x0, -.05, z1), self.glass, lod=FAR)
    def lattice(self, p, holes=()):
        """Frame with its holes, honeycomb in the middle, round it a border of long lights in pairs, between them panes with a star of four curved bars."""
        m, g, Z, c = self.mat, self.glass, lambda z: z - self.FOOT, S_ - self.FOOT; R, RI, RP, RF, RM = self.R, self.RI, self.RP, self.RF, self.RM; (_, B0), (_, B1) = self.BAR[0], self.BAR[-1]; BAR, z0 = self.BAR, Z(self.LIGHTS[0])
        leg = lambda s: box(min(s * RP, s * RI), z0, max(s * RP, s * RI), c); half = lambda r, n: Polygon(np.r_[[(r, c - .01)], arc(r, c, 0, 180, n), [(-r, c - .01)]]); ringof = lambda q: np.array(orient(q).exterior.coords)[:-1]
        border = unary_union([half(RI, 36).difference(half(RP, 28)), leg(-1), leg(1)]).buffer(0); field = unary_union([half(RF, 28), box(-RF, Z(self.SILL), RF, c)]).buffer(0)
        face(p, Polygon(self.outline(0) / K).difference(unary_union([border, field, *holes])), 0, m); lip(p, ringof(border), 0, B0, m); lip(p, ringof(field), 0, B0, m)
        glaze(p, panes_of(field, comb(.577, Z(self.SILL), [Z(v) for v in self.PEAKS], self.DROP, RF, c + RF + .1, 1)), BAR, m, g)
        zs = [Z(v) for v in self.LIGHTS]; cells = []; star = []; last = len(zs) - 2
        for s in (-1, 1):
            for k, (a, d) in enumerate(zip(zs, zs[1:])):
                for r0, r1 in ((RP, RI),) if k % 2 == 0 else ((RP, RM), (RM, RI)): cells.append(np.array([(min(s * r0, s * r1), a), (max(s * r0, s * r1), a), (max(s * r0, s * r1), d), (min(s * r0, s * r1), d)]))
                if k % 2 == 0: star.append((lambda u, r, s=s, a=a, d=d: (s * r, a + (d - a) * u), [(1, 0)] if k == 0 else [(0, 1)] if k == last else [(0, .5), (1, .5)]))
            A = (0, 6.5, 39, 51.3, 82.95, 90); f = (lambda t: t) if s > 0 else (lambda t: 180 - t)
            for k, (a, d) in enumerate(zip(A, A[1:])):
                n = 2 if k % 2 == 0 else 6
                for r0, r1 in ((RP, RI),) if k % 2 == 0 else ((RP, RM), (RM, RI)): cells.append(sector(0, c, r0, r1, min(f(a), f(d)), max(f(a), f(d)), n))
                if k % 2 == 0: star.append((lambda u, r, f=f, a=a, d=d: (r * np.cos(np.radians(f(a + (d - a) * u))), c + r * np.sin(np.radians(f(a + (d - a) * u)))), [(1, 0)] if k == 0 else [(0, 1)] if k == 4 else [(0, .5), (1, .5)]))
        glaze(p, cells, BAR, m, g); t = np.radians(np.linspace(4, 88, self.NQ)); ray = Profile(-.03, -B1)
        for x in self.STAR: ray.to(x, -B0)
        ray.to(.03, -B1)
        for F, runs in star:                                                                                                   # quarter ellipses round the corners of the pane
            for h0, h1 in runs:
                for r1 in (RP, RI): p.surround([F(h0 + (h1 - h0) * np.sin(w), r1 + (RM - r1) * np.cos(w)) for w in t], ray, m, lod=FINE, bevel=0, caps=False)
        for s in (-1, 1): p.mbar(s * RP, Z(8.04), s * RI, Z(8.04), .08, .004, B1, m)
        p.mbar(0, c + RP, 0, c + RI, .085, .004, B1, m)
        for s in (-1, 1): p.mbar(s * 1.4525, z0, s * 1.4525, c, .062, -.014, 0, m); p.mbar(s * 2.135, z0 - .065, s * 2.135, c, .06, -.018, 0, m)            # posts and rings stand a little proud
        p.marc(0, c, 1.4525, .062, 0, 180, -.014, 0, m, 28); p.marc(0, c, 2.135, .06, 0, 180, -.018, 0, m, 32)
    def draw(self, p):
        m, g, Z, c = self.mat, self.glass, lambda z: z - L_, S_ - L_; R, RI, RP, RF, RM = self.R, self.RI, self.RP, self.RF, self.RM; B0, B1 = .012, .045; BAR = self.BAR
        slab = [box(min(s * 1.51, s * 2.16), 0, max(s * 1.51, s * 2.16), Z(2.27)) for s in (-1, 1)]; X = (-1.392, -.942, -.82, -.32, -.252, .252, .32, .82, .942, 1.392)
        trans = [box(X[k], Z(4.143), X[k + 1], Z(4.65)) for k in range(0, 10, 2)]; side = [box(min(s * .942, s * 1.392), Z(1.90), max(s * .942, s * 1.392), Z(4.017)) for s in (-1, 1)]; door = box(-.85, -.05, .85, Z(4.05))
        self.lattice(p, [door] + slab + trans + side); ringof = lambda q: np.array(orient(q).exterior.coords)[:-1]
        for q in slab: x0, z0, x1, z1 = q.bounds; p.quad((x0, .012, z0), (x1, .012, z0), (x1, .012, z1), (x0, .012, z1), WH, lod=FINE); lip(p, ringof(q), 0, .012, m)
        lip(p, ringof(door), 0, .035, m)
        for s in (-1, 1): p.mbar(s * 1.4525, 0, s * 1.4525, Z(self.LIGHTS[0]), .062, -.014, 0, m)
        # name panel, lights over the door, side lights
        p.frame(-RF, RF, Z(4.70), Z(5.10), .035, -.012, 0, m, lod=FINE, outer=0); p.letters("MICHAEL C. CARLOS HALL", .16, "sign_dark", z=Z(4.823), width=2.68)
        for q in trans + side: r = ringof(q); lip(p, r, 0, .01, m); glaze(p, [r], ((0, .01), (.016, .022), (.02, B1)), m, g)
        # door
        L = Leaf("g", (), stile=.178, kick=.344, handle=None, hmat=BZ, plate=False); y = .035
        for a, d, hand in ((-.847, -.002, "right"), (.002, .847, "left")):
            L.hand = hand; L.fine(p, a, d, .012, Z(4.047), y, self); p.frame(a + .150, d - .150, Z(1.892), Z(3.898), .02, y - .008, y, m, lod=FINE, outer=y)
            x = d - .068 if a < 0 else a + .068; p.pipe([(x, y, Z(2.47)), (x, y - .045, Z(2.50)), (x, y - .055, Z(2.595)), (x, y - .045, Z(2.69)), (x, y, Z(2.72))], .011, BZ, n=(6,), caps=False, lod=FINE)
        p.quad((-.012, y + .006, .012), (.012, y + .006, .012), (.012, y + .006, Z(4.047)), (-.012, y + .006, Z(4.047)), BZ, lod=FINE)                       # the rebate behind the seam of the leaves
        p.box(-.110, -.003, y - .022, y, Z(2.93), Z(3.04), BZ, skip="B", lod=FINE); p.disc(-.075, y - .022, Z(2.985), .024, .012, "aluminium", 10); p.disc(-.075, y, Z(2.83), .024, .012, BZ, 10)
        p.box(-.85, .85, .0, .12, 0, .014, BZ, skip="BD", lod=FINE); p.mark("door", 0, 0, 0, w=1.7, button=False, reader=False, glass=True, h=2.5)
        # from 60 m
        o = self.outline(1) / K; p.poly(np.c_[o[:, 0], np.full(len(o), .06), o[:, 1]], m, lod=(1,)); Q = lambda x0, x1, z0, z1, mat, y=0: p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), mat, lod=(1,))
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


class StairLight(Screen):
    """The stair window at the back: the pattern of the entrance screen without a door. Levels solved on the interior photograph tour_8189; its foot stands on the lintel as in 1960. Its bars have fewer steps than at the entrance."""
    FOOT, SILL, PEAKS, DROP = 3.355, 3.42, (3.66, 4.765, 5.87, 6.975, 8.08, 9.185), .185
    LIGHTS, BAR, NQ, STAR = (3.42, 3.58, 4.78, 5.11, 6.31, 6.64, 7.845, 8.045), ((0, .012), (.012, .012), (.028, .045)), 4, (0,)
    def __init__(self, **kw): Window.__init__(self, 2 * self.R * K, (S_ + self.R - self.FOOT) * K, shape="round", depth=.22 * K, mat=CR, segs=(32, 12, 6), **kw)
    def fill(self, p, mat):
        with p.at(0, self.depth, 0, scale=K) as q: self.draw(q)
        x0, x1, z0, z1 = self.cell(2); p.quad((x0, -.05, z0), (x1, -.05, z0), (x1, -.05, z1), (x0, -.05, z1), self.glass, lod=FAR)
    def draw(self, p):
        self.lattice(p); m, g, Z, c = self.mat, self.glass, lambda z: z - self.FOOT, S_ - self.FOOT; o = self.outline(1) / K; p.poly(np.c_[o[:, 0], np.full(len(o), .06), o[:, 1]], m, lod=(1,)); Q = lambda x0, x1, z0, z1, mat, y=0: p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), mat, lod=(1,))
        for s in (-1, 1):
            for r0, r1 in ((1.55, 1.77), (1.81, 2.04)):
                for a, d in ((3.61, 4.75), (5.14, 6.28), (6.67, 7.81)): Q(min(s * r0, s * r1), max(s * r0, s * r1), Z(a), Z(d), g)
                for a, d in ((9, 37), (53, 81)): p.pane(sector(0, c, r0, r1, *((a, d) if s > 0 else (180 - d, 180 - a)), 3), 0, g, lod=(1,))
        p.pane(np.r_[[(-1.36, Z(3.46)), (1.36, Z(3.46))], arc(1.36, c, 0, 180, 12)], 0, g, lod=(1,)); lo = 3.42
        for r, h in enumerate(self.PEAKS):
            for i in range(-2, 3): x = (i + .5 * ((r + 1) % 2)) * .577; Q(x - .03, x + .03, Z(lo + .02), min(Z(h - .16), c + np.sqrt(max(0, 1.36 ** 2 - x * x))), m, -.006) if r and abs(x) < 1.3 else None
            w = min(1.34, np.sqrt(1.36 ** 2 - max(0, h - S_) ** 2)); Q(-w, w, Z(h - .13), Z(h - .05), m, -.005); lo = h


class Steel(Casement):
    """Pair of steel casements as measured: broad meeting stile, higher foot."""
    def __init__(self, rows, foot=.12, head=.078): super().__init__(2, 2, rows, .062, .037); self.foot, self.head = foot, head
    def fine(self, p, x0, x1, z0, z1, y, c):
        yb = y + (.012 if p.flat else .028)
        for a, d, l, r in ((x0, 0, .062, .0685), (0, x1, .0685, .062)):
            p.frame(a, d, z0, z1, (l, r, self.foot, self.head), y, yb, c.mat, lod=FINE); X, Z = np.linspace(a + l, d - r, 3), np.linspace(z0 + self.foot, z1 - self.head, self.rows + 1); p.mbar(X[1], Z[0], X[1], Z[-1], self.m, y + .006, yb, c.mat); [p.mbar(X[0], z, X[-1], z, self.m, y + .007, yb, c.mat) for z in Z[1:-1]]; p.panes(X, Z, yb, c.glass)
        p.quad((-.004, y - .002, z0 + .01), (.004, y - .002, z0 + .01), (.004, y - .002, z1 - .01), (-.004, y - .002, z1 - .01), BZ, lod=FINE)
        if not p.flat:
            for h in (z0 + .24, z1 - .24):
                for x in (x0 + .004, x1 - .016): p.quad((x, y - .003, h - .055), (x + .012, y - .003, h - .055), (x + .012, y - .003, h + .055), (x, y - .003, h + .055), "paint_umber", lod=FINE)


class Arch(Void):
    """The entrance niche. Its lining is drawn stone by stone near the camera (function lining)."""
    def _rim(self, p, o, d, mat, lod, *a, **k):
        if lod != (0,): super()._rim(p, o, d, mat, lod, *a, **k)
    def _build(self, p, mat):                                                                                                  # from afar the lining is one tone
        quad = p.quad; p.quad = lambda *a, lod=ALL, **k: quad(*a[:4], LN if lod == FAR else a[4], *a[5:], lod=lod, **k)
        try: super()._build(p, mat)
        finally: del p.quad


def grille(p):
    with p.at(-.521, .259, 1.941) as q: q.vent(.27, .54, mat=CR)


kw = dict(frame=.05, depth=.232, reveal=PK, mat=CR, surround=(P.flat(.03, .005), LI, "all"))
W1, W2 = Lined(1.54, 2.607, Steel(4), use="office", **kw), Lined(1.54, 2.153, Steel(3, .127, .084), use="office", **kw)
WV = Lined(1.54, 2.607, Steel(4), use="office", extra=grille, **kw)
WT = Lined(1.54, 3.017, Steel(3), div_z=[2.287], mullion=.10, lights={(0, 1): Fixed(1, 1, .05)}, use="office", **kw)
WS = Lined(.628, 1.511, Fixed(1, 1, .1), use="stair", **{**kw, "frame": .068, "depth": .2})
W0 = Window(.94, .84, Fixed(2, 1, .04), depth=.2, mat=CR, use="office", lod2=False)
comb_ = lambda **k: Comb(reveal=PK, surround=(P.flat(.045, .005), ET), use="hall", **k)
COMB, REAR, BLINDS = comb_(), comb_(plain=True), [comb_(blind=z - 1.818) for z in (2.41, 2.46, 2.97)]                                          # blinds as in tour_8138


# ================================================================ terracotta lining of the niche
S1 = S_ - 2.25; S = 2 * S1 + np.pi * R_; YC, HW = 1.1875, .8325         # modelled flat: x across the jamb, z along it from 2.25 m up the left side over the crown and down the right side, out = -y


def bend(b, t):
    """Put what was drawn flat onto the inside of the arch."""
    for l in ALL:
        P_, N, T, E, I = t.geo[l].arrays()
        if not len(P_): continue
        s, r = P_[:, 2], R_ + P_[:, 1]; f = np.clip((s - S1) / R_, 0, np.pi); c, q = np.cos(f), np.sin(f); o = -N[:, 1]; z = S_ + r * q + np.minimum(s, S1) - S1 - np.maximum(s - S1 - np.pi * R_, 0)
        with old(b) as p: p.emit(np.c_[A_ - r * c, P_[:, 0] + YC, z], I, np.c_[c * o + q * N[:, 2], N[:, 0], c * N[:, 2] - q * o], T, E[:, 0], tint=E[:, 1], seed=E[:, 2], lod=(l,), uv_done=True)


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
    side((HW, B_ - YC), (0, 0), WH)
    cut = np.linspace(-.1, S + .1, 12); x0, x1 = -.104 - YC, -HW                                                              # the rose band in front: eleven slabs, their veins along the arch (tour_8183)
    for k, (a, e) in enumerate(zip(cut, cut[1:])): q = np.r_[a, st[(st > a + .02) & (st < e - .02)], e]; w = (q - a) * 1.55 / (e - a); G = np.stack([np.c_[np.full(len(q), x), np.zeros(len(q)), q] for x in (x0, x1)]); c = 1.6 * (k * 7 % 23) + .025; t.grid(G, PE, uv=np.stack([np.c_[c + w, np.full(len(q), k * 1.37 + g)] for g in (0, (x0 - x1) * -.92)]), tint=(0, 22, 9)[k % 3], seed=TWIN, lod=FINE, uv_done=True); st2 = np.r_[.62, st[1:-1], S - .62]
    for z0, z1 in ((-.1, .62), (S - .62, S + .1)): side((-HW, HW), (0, 0), PE, np.array([z0, z1]), tint=6)
    e = ((HW, 0), (HW, .035), (.815, .045), (.645, .045), (.625, .062), (.60, .062), (.585, .012)); side([-a for a, _ in e], [c for _, c in e], LN, st2, sharp_u=range(1, 6)); side([a for a, _ in e][::-1], [c for _, c in e][::-1], LN, st2, sharp_u=range(1, 6))
    ov = 2.375 + 1.97 * np.arange(8); st3 = np.unique(np.round(np.r_[st2, np.arange(.86, S - .62, .24)], 4)); st3 = st3[np.r_[True, np.diff(st3) > .05]]; st3[-1] = S - .62; pipes = unary_union([Polygon(stadium(ov[k], .6, .225)) for k in (2, 5)])
    for z0, z1 in zip(st3, st3[1:]): face(t, box(-.585, z0, .585, z1).difference(pipes), -.012, LN)
    side((-HW, HW), (.03, .03), LN, np.r_[.62, np.linspace(S1, S - S1, 11), S - .62], (1,))
    for k in (2, 5): lip(t, stadium(ov[k], .6, .225), -.012, .42, LN); q = stadium(ov[k], .6, .225); t.poly(np.c_[q[:, 0], np.full(len(q), .42), q[:, 1]], "shadow_void", lod=FINE)                          # two of the ovals are openings
    # rope borders: overlapping discs with an eye
    z = np.arange(1.10, S - 1.08, .0855)
    for x in (-.73, .73): at = np.c_[np.full(len(z), x), z]; cones(t, at, .080, .062, 6, .056, .076, LN, .016, np.pi / 6); cones(t, at + [0, .012], .021, .021, 4, .070, .092, LN)
    # eight ovals with a gadrooned rim, eared frames between them
    rim = Profile(.115, .010).to(.115, .040).to(.060, .070).to(0, .036).to(0, 0); ear = [(-.33, -.30), (-.20, -.30), (-.20, -.205), (.20, -.205), (.20, -.30), (.33, -.30), (.33, .30), (.20, .30), (.20, .205), (-.20, .205), (-.20, .30), (-.33, .30)]; hole = [(-.2, -.135), (.2, -.135), (.2, .135), (-.2, .135)]
    for k, s in enumerate(ov):
        t.surround(stadium(s, .6, .225), rim, LN, closed=True, lod=FINE, bevel=0); q = stadium(s, .6 + .06, .225 + .06, 11); d = np.roll(q, -1, 0) - q; L = np.r_[0, np.cumsum(np.linalg.norm(d, axis=1))]; g = np.linspace(0, L[-1], 35)[:-1]; i = np.clip(np.searchsorted(L, g, "right") - 1, 0, len(q) - 1); u = d[i] / np.maximum(np.linalg.norm(d[i], axis=1), 1e-9)[:, None]; pt = q[i] + u * (g - L[i])[:, None]
        nrm = np.c_[u[:, 1], -u[:, 0]]; leaves(t, pt - nrm * .055, np.arctan2(nrm[:, 1], nrm[:, 0]), .115, .052, LN, .46, .040)
        if k not in (2, 5): inner = Polygon(stadium(s, .56, .185)); g = np.array([(x, s + j * .12) for x in (-.12, 0, .12) for j in range(-4, 5) if inner.contains(LineString([(x, s + j * .12), (x + .001, s + j * .12)]))]); cones(t, g, .017, .034, 4, .012, .027, LN)
        for x in (-1, 1):
            for j in (-1, 1): t.box(x * .45, x * .60, -.072, -.012, s + j * .45 - .024, s + j * .45 + .024, LN, skip="B", lod=FINE, bevel=0); leaves(t, [(x * .60, s + j * .45 + .03), (x * .46, s + j * .45 + .035)], [np.pi - .3 if x > 0 else .3, 1.2 if x > 0 else 1.9], .11, .05, LN)
            t.disc(x * .515, -.012, s, .088, .026, LN, 10, r1=.076); a = np.arange(5) * 2 * np.pi / 5 + k; leaves(t, np.c_[x * .515 + np.cos(a) * .012, s + np.sin(a) * .012], a, .066, .040, LN, .8, .022); cones(t, [(x * .515, s)], .022, .022, 5, .050, .082, LN)
            for j in (-1, 1): cones(t, [(x * .085, s + j * .73)], .052, .052, 7, .040, .082, LN); a = np.linspace(.15, 1.4, 4); leaves(t, np.tile([x * .13, s + j * .72], (4, 1)), (a if x > 0 else np.pi - a) * j, .12, .030, LN)
    for s in 1.39 + 1.97 * np.arange(9):
        with t.at(0, -.012, s, tilt=(90, 0)) as q: q.extrude(ear, 0, .046, LN, holes=[hole], lod=FINE, bevel=0)
        cones(t, [(x, s + j) for x in (-.12, 0, .12) for j in (-.06, .06)], .017, .034, 4, .012, .027, LN)
    # garlands of leaves and fruit on both sides
    for x in (-1, 1):
        n = 250; z = np.linspace(1.12, S - 1.12, n) + rng.normal(0, .012, n); near = np.abs(z[:, None] - ov).min(1); c = .405 - .075 * np.clip((near - .58) / .12, 0, 1) * np.clip((.86 - near) / .10, 0, 1); at = np.c_[x * (c + rng.normal(0, .018, n)), z]
        leaves(t, at, np.pi / 2 + rng.normal(0, .95, n), rng.uniform(.085, .135, n), rng.uniform(.03, .062, n), LN, .5, .034); q = at[::4] + rng.normal(0, .02, (len(at[::4]), 2)); cones(t, q, .025, .025, 5, .05, .088, LN, phase=.4)
    # the foot on each side: leaf band on a small bracket, a shallow bowl, a broken scroll pediment
    for far in (0, 1):
        with t.at(0, 0, S if far else 0, tilt=(0, 180 if far else 0)) as p:
            p.slab([(0, .47), (-.045, .47), (-.095, .62), (-.095, .65), (0, .65)], -HW - .02, HW + .02, LN, lod=FINE); x = np.linspace(-.76, .76, 11); leaves(p, np.c_[x, np.full(11, .478)], np.pi / 2 - .12, .15, .062, LN, .80, .045)
            with p.at(0, 0, .655) as q: q.bracket(.40, .17, .255, LN, kind="scroll", lod=FINE)
            p.box(-HW, HW, -.135, 0, .65, .70, LN, skip="B", lod=FINE, bevel=0); a = np.radians(np.linspace(180, 0, 15)); R = ((.22, .655), (.38, .685), (.475, .735), (.50, .785), (.44, .800)); p.grid(np.stack([np.stack([np.cos(a) * r, -np.sin(a) * r * .42 - .02, np.full(15, z)], -1) for r, z in R], 1), LN, sharp_v=[3], sharp_u=range(15), lod=FINE)
            for x in (-1, 1):
                q = np.array(spiral(.105, 1.4, 16, start=60 if x > 0 else 120, ccw=x > 0)); p.pipe(np.c_[x * .20 + q[:, 0], np.full(len(q), -.075), .985 + q[:, 1]], .024, LN, n=(5,), lod=FINE); cones(p, [(x * .20, .985)], .07, .07, 8, .02, .085, LN)
                p.pipe([(x * .24, -.06, .90), (x * .42, -.055, .825), (x * .58, -.05, .805)], .022, LN, n=(5,), lod=FINE); a = np.array([1.45, 1.0, .5]); leaves(p, [(x * .05, .85), (x * .30, .90), (x * .44, .85)], a if x > 0 else np.pi - a, .17, .03, LN, .6, .04); leaves(p, [(x * .73, .80)] * 3, np.pi / 2 + np.array([-.45, 0, .45]), .26, .045, LN, .42, .05)
    prof = [(HW, 0), (HW, .035), (.815, .045), (.645, .045), (.625, .062), (.60, .062), (.585, .012)]; s = .62                                                 # joints of the blocks: a dark line over the field, the lath and the fillets
    while s < S - .95:
        s += float(rng.uniform(.235, .27)); hole = any(abs(s - ov[k]) < .6 for k in (2, 5)); q = lambda x0, h0, x1, h1: t.quad((x0, -h0 - .002, s - .0028), (x1, -h1 - .002, s - .0028), (x1, -h1 - .002, s + .0028), (x0, -h0 - .002, s + .0028), JT, lod=FINE)
        for a, c in ((-.585, -.23), (.23, .585)) if hole else ((-.585, .585),): q(a, .012, c, .012)
        for (x0, h0), (x1, h1) in zip(prof[1:], prof[2:]):
            if abs(x0 - x1) > .05: q(x1, h1, x0, h0); q(-x0, h0, -x1, h1)
    bend(b, t)


# ================================================================ rose stones of the walls
# Where they are: every tan and rose stone of the Quad front (x 1 to 28 from tour_8566, up to 41 from tour_8138, behind the big tree invented) and of the south-west end (fl_83063485), in steps of 5 cm:
# distance from the start of the wall, height, width, height of the stone, then p = marble_peach or e = marble_etowah with half its tint, chosen by the colour on the photograph.
STONES_F = """30,154,11,7,e44 32,107,3,4,p0 32,125,11,9,e88 33,166,15,10,p0 35,114,12,5,e60 36,74,6,3,e28 37,57,11,10,e36 40,85,8,7,e8 40,138,9,8,p0 58,128,6,5,e64 62,117,12,9,e56 67,134,5,3,p0 76,148,6,4,e36 93,150,8,5,e0 93,169,14,16,p0
94,75,8,7,e60 94,98,4,4,e52 96,60,9,6,e30 96,124,4,3,p0 96,158,9,6,e0 99,107,5,3,p32 101,133,6,7,p0 102,85,5,6,e0 113,151,22,8,e48 119,124,13,5,e32 123,134,6,11,e36 138,145,11,2,p0 141,147,17,7,p0 148,113,5,4,e40 148,196,22,8,p0
149,47,9,4,p0 149,193,4,3,p20 150,84,18,8,p0 150,124,11,5,e36 151,166,5,2,p4 152,170,12,10,e52 154,105,8,5,e40 154,131,21,10,e68 155,61,10,8,e99 158,187,6,6,p0 169,93,14,7,e48 171,53,7,3,e0 171,148,19,10,p36 176,73,10,7,e84
177,107,15,12,e32 190,87,15,9,e68 194,62,15,8,e52 203,128,21,13,e44 209,83,14,6,e40 214,71,6,4,e0 214,96,5,3,e0 215,47,4,4,e44 215,60,5,2,p32 215,154,10,8,e4 216,112,9,4,e60 220,188,7,7,p32 231,146,23,13,p0 233,120,25,13,e56
246,133,7,4,p40 250,110,12,4,e52 264,74,11,6,e64 264,199,15,5,p0 266,94,4,5,e8 266,118,11,5,e60 270,53,6,4,e0 270,137,9,7,e0 270,153,8,4,p4 274,128,6,2,e0 274,165,15,12,e8 286,94,10,9,e56 286,112,8,9,e36 286,181,15,5,p0
290,124,17,9,e36 292,153,6,4,e48 294,189,14,9,p0 300,89,8,8,e36 300,105,11,8,e56 302,72,6,2,e0 305,148,15,11,e16 317,110,26,12,e76 322,130,11,6,e56 322,154,6,3,p36 327,140,12,10,e52 339,124,14,10,e76 346,150,4,4,e80
348,166,14,12,e12 348,196,11,8,p0 351,92,12,13,e80 354,56,12,8,e0 354,78,5,4,e36 358,134,4,2,e44 362,149,19,8,p0 362,186,5,3,e20 366,170,3,4,p36 367,185,6,4,p40 368,100,8,11,e0 368,136,7,3,e84 371,82,4,3,e0 371,114,12,12,e20
375,69,9,4,e36 376,183,3,6,p0 385,198,12,8,p10 398,200,10,5,p35 458,198,13,6,p52 479,194,9,8,e75 485,84,12,7,p0 486,108,12,8,e0 487,132,5,6,p0 488,159,5,2,e48 488,196,16,8,p30 490,119,15,11,e48 490,171,18,18,p28 497,84,8,10,e0
497,149,14,10,p0 505,162,10,3,e64 505,196,12,8,e85 507,130,12,10,e56 508,94,5,2,p0 514,112,24,12,e52 524,145,5,4,e48 535,134,14,11,p0 544,122,13,8,e60 545,151,14,9,p0 567,73,7,3,p8 567,108,12,11,e44 567,127,13,8,e72 567,201,5,3,e0
570,174,17,17,p30 571,61,6,2,p0 577,133,12,14,e52 578,70,7,3,e44 580,154,11,8,e103 583,166,9,5,e68 584,197,8,7,e4 592,59,10,7,e44 594,129,14,10,e24 594,197,8,7,p0 597,114,3,3,e56 599,144,18,6,e44 614,136,10,5,e99 629,150,10,8,e12
641,160,18,8,e88 647,182,8,7,e60 650,139,15,7,e99 653,150,6,4,e52 664,61,9,5,e4 664,97,6,6,e32 667,45,9,3,e88 668,83,8,6,e24 669,114,10,8,e56 673,70,7,6,p0 675,130,15,12,e64 677,94,3,3,e28 684,145,13,7,e60 698,186,19,5,e56
714,198,10,4,e16 715,154,13,7,p0 732,171,8,4,p0 735,147,9,6,e84 742,92,10,5,e56 744,62,10,3,e56 745,77,3,3,e76 745,126,11,8,e12 748,45,8,7,e28 752,84,4,5,e64 761,186,21,5,e48 765,149,8,8,e84 768,167,6,4,e99 770,136,7,5,e68
773,149,19,5,e56 799,136,13,10,e40 807,153,11,5,e60 819,140,9,12,e68 820,173,6,2,e16 823,75,6,4,e16 823,114,9,7,e12 830,52,8,6,e44 832,94,10,7,e88 833,160,12,5,e60 835,187,10,6,e48 836,128,10,8,e44 838,66,8,5,e36"""
STONES_E = """22,201,3,3,p0 23,84,17,7,e60 23,177,12,6,p24 24,119,8,10,e0 24,144,6,5,e68 26,168,5,2,e0 30,101,14,6,e0 31,190,14,6,e52 39,179,11,5,e0 40,44,6,4,e36 40,164,17,6,e44 49,136,16,13,e68 49,196,6,4,e68 54,154,15,6,e99 73,149,12,5,e40
83,141,14,6,e16 88,154,15,6,e92 96,184,13,4,p0 96,196,16,5,p64 100,171,9,6,e4 104,201,12,3,p0 109,126,12,7,e0 113,139,9,4,e64 117,113,10,8,p0 118,43,10,4,e68 124,70,5,3,e64 126,133,12,8,p0 151,185,14,6,p36 151,201,6,3,p64
180,152,12,8,e68 184,139,6,8,e92 187,74,6,5,e0 193,96,13,6,e72 193,113,10,9,p0 200,126,12,5,e40 204,143,18,6,e0 205,201,20,3,p56 206,44,5,12,e48 210,198,10,3,p12 211,167,5,5,e28 211,179,9,2,p0 211,188,6,3,p0 224,137,4,4,p0
227,147,15,7,e36 249,135,8,7,e28 251,151,19,5,e0 265,167,18,6,e24 265,180,22,6,e76 266,132,6,3,e16 266,195,4,5,e56 273,119,8,6,p0 273,139,8,9,e36 274,66,7,5,e0 275,156,10,6,e60 278,42,13,10,e0 284,88,9,4,p0 284,105,11,7,e16
285,63,6,2,e40 287,129,11,8,e24 289,192,10,5,e56 297,199,4,5,p40"""


PALE_F = """81,247,27,20 137,479,17,100 139,937,147,70 151,597,37,44 187,651,59,37 309,781,84,17 407,581,72,59 417,474,32,27 452,499,32,37 459,399,54,20 661,714,50,24 757,267,87,72
    759,967,64,20 761,814,67,34 792,377,44,64 792,739,92,44 929,547,64,24 974,277,44,32 1121,361,30,27 1144,264,67,14 1281,664,34,40 1314,479,80,37 1334,294,47,37
    1361,737,47,47 1371,619,34,47 1377,239,34,24 1419,297,17,134 1437,297,27,20 1459,684,50,37 1459,844,70,59 1464,291,22,154 1487,291,24,24 1534,424,42,27 1634,842,17,50
    1639,707,50,40 1672,617,127,17 1757,667,42,70 1774,904,57,24 1779,797,37,47 1794,274,72,50 1817,737,82,40 1829,942,117,42 1844,239,57,37 1849,861,87,42 2397,349,70,37
    2459,844,30,50 2469,671,44,22 2489,981,54,40 2491,419,37,37 2494,809,64,84 2514,199,37,17 2531,561,94,20 2681,684,44,92 2689,547,20,92 2779,377,37,22 2827,637,32,67
    2857,837,50,32 2861,459,52,37 2914,937,59,84 2931,297,64,17 2999,704,30,14 3109,754,57,44 3221,994,37,14 3314,367,37,20 3337,411,57,34 3439,699,112,50 3504,232,57,22
    3504,394,37,20 3516,364,27,22 3619,677,42,40 3694,597,37,44 3729,651,57,37 3969,404,54,20 4066,789,72,32 4147,377,42,22 4151,297,37,30 4159,564,30,24"""
PALE_E = """105,811,47,22 105,969,32,14 135,349,59,22 168,311,44,40 195,471,42,37 195,547,44,67 195,687,44,87 195,994,107,17 283,804,87,22 321,649,52,54 331,261,37,87 511,704,37,40
    625,757,57,42 708,264,34,87 728,187,34,77 753,797,40,32 961,704,112,47 978,614,32,22 1011,554,20,82 1013,389,40,42 1128,661,70,62 1133,806,52,14 1250,649,59,40
    1355,331,72,40 1391,627,32,14"""


class Ashlar(Facade):
    """Wall whose rose stones are laid on one by one (rose_stones): its pattern shows the other stones only."""
    def _mat_at(self, z, l): m, t = super()._mat_at(z, l); return ("marble_broken" if m == MB and l < 2 else m), t


def rose_stones(f, text, least=.07):
    """Lay the rose stones on a wall, cut at the windows; each is a piece of one slab of its marble, the veins along it."""
    rng = np.random.default_rng(f.i + 1916); cut = unary_union([Polygon(o["op"].outline(0) + [o["u"], o["v"]]).buffer(.035, join_style=2) for o in f.ops])
    with f.on() as p:
        for q in text.split():
            x, z, w, h, t = q.split(","); x, z, w, h = (int(v) * .05 for v in (x, z, w, h)); mat, t = {"p": PE, "e": ET}[t[0]], int(t[1:]) * 2; g = box(x, z, x + w, min(z + h, 10.249)).difference(cut); du, dv = rng.random(2); m = rng.random() < .5
            if mat == PE: k = min(1.0, 1.54 / w); u0, v0, kv = 1.6 * rng.integers(0, 30) + .03 + du * (1.54 - w * k), rng.uniform(0, 40), 1.0
            else: i, j = BOLD[rng.integers(0, 12)]; k = min(1.0, 1.84 / w); kv = min(1.5, .94 / h); u0, v0 = i * 1.9 + .03 + du * (1.84 - w * k), j * .98 + .02 + dv * (.94 - h * kv)      # their veins are steeper than here: squeezed a little
            for s in getattr(g, "geoms", [g]):
                if s.geom_type != "Polygon" or s.area < .008: continue
                r = [np.array(orient(s).exterior.coords)[:-1]] + [np.array(e.coords)[:-1] for e in s.interiors]; V = np.vstack(r); a = V[:, 0] - x; T = np.c_[u0 + (w - a if m else a) * k, v0 + (V[:, 1] - z) * kv]
                for l, y in ((0, -.004), (1, -.025)):
                    if l == 0 or w * h > least: p.emit(np.c_[V[:, 0], np.full(len(V), y), V[:, 1]], earcut2(r), np.broadcast_to([0, -1.0, 0], (len(V), 3)), T, mat, tint=t, seed=TWIN, lod=(l,), uv_done=True)


def back_stones(text, L):
    """No photograph shows the stones of the rear: three quarters of those of the front, from right to left, so that the share is the same (the pattern has a few of its own)."""
    out = []
    for i, q in enumerate(text.split()):
        x, z, w, h, t = q.split(","); x = round(L / .05) - int(x) - int(w)
        a = X1 - (x + int(w) / 2) * .05; hid = 24.9 < a < 29.5 or abs(a - AX) < 3.5 and int(z) < 68            # behind the tower, or in the lintel of the door
        if i % 4 and x > 18 and x + int(w) < L / .05 - 18 and not hid: out.append(f"{x},{z},{w},{h},{t}")
    return " ".join(out)


def pale_stones(f, text, rose):
    """Where the pattern shows a pink stone and the photographs do not: a streaked or cloudy grey one instead (x, z, w, h in cm)."""
    rng = np.random.default_rng(f.i + 77); cut = unary_union([Polygon(o["op"].outline(0) + [o["u"], o["v"]]).buffer(.035, join_style=2) for o in f.ops] + [box(x, z, x + w, z + h) for x, z, w, h in ([int(v) * .05 for v in q.split(",")[:4]] for q in rose.split())])
    with f.on() as p:
        for q in text.split():
            x, z, w, h = (int(v) * .01 for v in q.split(",")); du, dv, c = rng.random(3); mat, t = ("marble_veined", rng.integers(136, 172)) if c < .62 else ("marble_cloud", rng.integers(156, 186)); u0, v0 = 1.75 * rng.integers(0, 24) + .03 + du * max(0, 1.69 - w), .9733 * rng.integers(0, 24) + .02 + dv * max(0, .93 - h); g = box(x, z, x + w, min(z + h, 10.249)).difference(cut)
            for s in getattr(g, "geoms", [g]):
                if s.geom_type != "Polygon" or s.area < .012: continue
                r = [np.array(orient(s).exterior.coords)[:-1]] + [np.array(e.coords)[:-1] for e in s.interiors]; V = np.vstack(r)
                for l, y in ((0, -.004), (1, -.025)):
                    if l == 0 or s.area > .2: p.emit(np.c_[V[:, 0], np.full(len(V), y), V[:, 1]], earcut2(r), np.broadcast_to([0, -1.0, 0], (len(V), 3)), np.c_[u0 + V[:, 0] - x, v0 + V[:, 1] - z], mat, tint=int(t), seed=TWIN, lod=(l,), uv_done=True)


# ================================================================ rose slabs
class Upright(Facade):
    """Pilaster of four tall slabs, each cut out of one slab of a marble pattern and turned so that its veins run up. stones: (top, material, corner of the slab in the pattern)."""
    stones, lean = (), 1
    def build(self, l):
        put = self.b.emit
        def cut(P_, I, N, UV, mat, *q, **w):
            if mat not in (PK, ET, PE): return put(P_, I, N, UV, mat, *q, **w)
            z = np.asarray(P_, float)[:, 2]; m = z.mean(); k = next((k for k, s in enumerate(self.stones) if m < s[0]), len(self.stones) - 1); _, _, (u, v) = self.stones[k]; a, c = (z.min(), z.max()) if l else (self.stones[k - 1][0] if k else z.min(), self.stones[k][0]); h = np.clip((z - a) / (c - a), 0, 1); x = np.asarray(UV)[:, 0] - self.L / 2
            put(P_, I, N, np.c_[u * 1.9 + .015 + h * 1.87, v * .98 + .49 + self.lean * x * min(1.0, .94 / self.L)] if mat == ET else np.c_[u * 1.6 + .02 + h * 1.56, v + self.lean * x * .78] if mat == PE else np.c_[u + .01 + h * 1.98, v + .8 + self.lean * x], mat, *q, **{**w, "uv_done": True, "seed": TWIN})
        self.b.emit = cut
        try: super().build(l)
        finally: del self.b.emit


def upright(q, foot, turn):
    """Dress a pilaster: joints at 3.90, 5.90 and 7.92 (fl_83063485), below slabs with swirls, above such with bold veins that rise to the right; the foot is pale."""
    cuts = [foot + .34, 3.90, 5.90, 7.92]
    for i, f in enumerate(q):
        f.__class__ = Upright; f.stones = [(cuts[0], PK, PALE[(turn * 3 + i) % 8]), *(((cuts[1], PK, ROSE[(turn * 3 + i * 5) % 16]), (cuts[2], PK, ROSE[(turn * 3 + i * 5 + 7) % 16])) if turn < 2 else ((cuts[1], PE, (turn * 5 + i * 3 + 1, turn * 7 + i * 2)), (cuts[2], PE, (turn * 5 + i * 3 + 2, turn * 7 + i * 2 + 3)))), (cuts[3], ET, BOLD[(turn * 4 + i) % 12]), (11, ET, BOLD[(turn * 4 + i + 6) % 12])]; f.lines += cuts; f.zone(foot, cuts[0], PK, 225); f.zone(cuts[0], 5.90, *((PK, 246) if turn < 2 else (PE, 4))); f.zone(5.90, 11, ET, 190)
    return q


def one_stone(b, q, prof, z, cell, mat=PK, tint=225):
    """Base or cap of a pilaster, all of it out of one slab."""
    (path, _), = q.route(); long = float(np.linalg.norm(np.diff(path, axis=0), axis=1).sum()) + .5; put = b.emit
    b.emit = lambda P_, I, N, UV, mat, tint=None, seed=None, lod=ALL, uv_done=False: put(P_, I, N, (np.asarray(UV) + [.25, .35]) * [min(1.0, (1.96 if mat == PK else 1.55) / long), 1] + [cell[0] + .02, cell[1]], mat, tint, TWIN, lod, True)
    try: b.sweep(path, prof, mat, z=z, tint=tint, lod=MID)
    finally: del b.emit


def stone(p, x0, x1, z0, z1, mat, cell, tint, y=-.004):
    """One slab that lies: its veins run along it."""
    X = np.array([(x0, z0), (x1, z0), (x1, z1), (x0, z1)]); s = min(1.0, (1.95 if mat == PK else 1.55) / (x1 - x0)); p.emit(np.c_[X[:, 0], np.full(4, y), X[:, 1]], [[0, 1, 2], [0, 2, 3]], np.broadcast_to([0, -1.0, 0], (4, 3)), (X - [x0, z0]) * s + cell, mat, tint=tint, seed=TWIN, lod=FINE, uv_done=True)


def frieze(f, joints):
    """Frieze slab by slab, a thin joint between them."""
    rng = np.random.default_rng(f.i + 5); J = [0.0, *joints, f.L]
    with f.on() as p:
        for k, (a, c) in enumerate(zip(J, J[1:])):
            stone(p, a + .003, c - .003, 10.249, 10.7465, PE, (1.6 * rng.integers(0, 30) + .02, rng.uniform(0, 40)), int(rng.integers(20, 100)), -.0095)


def panels(f, mid, x0, x1):
    """The course under the great arches: one slab under each arch and one between two of them, cut into sunk panels (a long, a short and a long one; short, long, short) under a darker rim."""
    H = (mid[1] - mid[0]) / 2; c = [mid[0] - H, mid[0] + H, mid[2] - (mid[2] - mid[1]) / 2, mid[2] + H]; Q = [x0, *sorted(m + s * 1.275 for m in mid for s in (-1, 1)), x1]; rng = np.random.default_rng(f.i + 11); z0, z1 = 1.452, 1.8165; BR = "bronze_brown"
    while Q[1] - Q[0] > 1.9: Q.insert(1, Q[1] - min(1.6, (Q[1] - Q[0]) / 2))
    if Q[-1] - Q[-2] > 1.9: Q.insert(-1, Q[-1] - .35)
    R = [(m + a, m + g) for m in mid for a, g in ((-1.23, -.19), (-.125, .145), (.215, 1.23))] + [(m + a, m + g) for m in c[1:3] for a, g in ((-.62, -.39), (-.305, .305), (.39, .62))] + [(a + .05, e - .05) for a, e in zip(Q, Q[1:]) if e < mid[0] - 1.2 or a > mid[2] + 1.2]
    with f.on() as p:
        for k, (a, e) in enumerate(zip(Q, Q[1:])):
            g = (1.6 * rng.integers(0, 30) + .02, rng.uniform(0, 40)); tn = int(rng.integers(0, 24)); stone(p, a, e, z0, z1, PE, g, tn)
            if k: p.quad((a - .003, -.005, z0), (a + .003, -.005, z0), (a + .003, -.005, z1), (a - .003, -.005, z1), JT, lod=FINE)
        for a, e in R:
            for u0, u1, v0, v1, m, tn in ((a, e, 1.714, 1.726, BR, 0), (a, a + .009, 1.4935, 1.714, BR, 150), (e - .007, e, 1.4935, 1.714, BR, 250), (a, e, 1.4835, 1.4935, BL, 150)): p.quad((u0, -.0065, v0), (u1, -.0065, v0), (u1, -.0065, v1), (u0, -.0065, v1), m, tint=tn, lod=FINE)


# ================================================================ the building
def low(f, q, op, x, y, z):
    """A small opening low down, where the foot of the wall stands proud: cut through the foot q and the wall f."""
    q.put(op, q.u_of(x, y), z); f.put(Opening(op.w + .04, op.h + .04, depth=.30, reveal=ST, lod2=False), f.u_of(x, y), z - .02)


def afar(w):
    """What the far stage keeps of pilasters, frieze and downpipes: flat pictures a hand before the wall."""
    for f in w:
        with f.on() as p:
            q = lambda a, c, z0, z1, m, t, y=-.13: p.quad((a, y, z0), (c, y, z0), (c, y, z1), (a, y, z1), m, tint=t, lod=FAR)
            q(-.13, f.L + .13, 10.0, 10.7465, PE, 55)
            for a, c, front, z in (((-.13, .988, 1, HI), (f.L - .988, f.L + .13, 1, LO)), ((-.13, .988, 1, LO), (f.L - .988, f.L + .13, 0, LO)), ((-.13, .988, 0, LO), (f.L - .988, f.L + .13, 0, HI)), ((-.13, .988, 0, HI), (f.L - .988, f.L + .13, 1, HI)))[f.i]: q(a, c, z + .7, 10.0, *((ET, 140) if front else (PE, 4)))
            if f.i == 0: [q(x - X0 - .06, x - X0 + .06, .6, 11.1, BZ, 128, -.36) for x in (1.373, 14.294, 28.339, 42.483)]


def main_block(b):
    w = b.walls([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], z1=SOF, z0=(-1, -3.6, -3.6, -3.6), mat=MB, name="main", uvk=(.72, .72)); F, E, R, N = w; u, v = (lambda x: x - X0), (lambda y: y - Y0)
    w.zone(-9, 1.625, ST); E.zone(-9, LO, "stucco_ivory"); w.zone(10.248, 10.7465, PE, 55); w.zone(10.7465, 12, TC); frieze(F, [x - X0 for x in FRJ]); frieze(E, [y - Y0 for y in ERJ]); F.__class__ = E.__class__ = R.__class__ = N.__class__ = Ashlar

    # -------- Quad front
    for x in UP: F.put(W2, u(x), 8.095)
    for x, m in zip(UP[3:5], (GR, WH)): F.put(W1, u(x), 2.583); F.put(Panel(1.847, .267, m, 0), u(x), 5.225)
    for x in UP[:2]: F.put(WT, u(x), 2.583); F.put(Panel(1.847, .168, WH, 0), u(x), 5.65)
    F.put(WV, u(UP[5]), 2.583); F.put(Panel(1.847, .247, LI, 0), u(UP[5]), 5.196); F.put(WS, u(14.719), 2.934)
    for x, o in zip(ARC, BLINDS): F.put(o, u(x), 1.818)
    F.put(Panel(X1 - .988 - 24.991, .3645, PE, 0), u((X1 - .988 + 24.991) / 2), 1.452, tint=0); panels(F, [u(x) for x in ARC], u(24.991), u(X1 - .988))
    k = F.recess(Arch(2 * RN, SPR + RN - .731, shape="round", depth=BACK - Y0, reveal=ET, surround=(Profile(.065, 0).to(.065, .005).to(.012, .005).to(0, -.006), ET), segs=(36, 12, 6)), u(AX), .731, mat=WH); k.put(Screen(use="lobby"), k.L / 2, LAND)
    with F.on(u(18.778), 9.985) as p: p.slab([(0, .0), (-.24, .0), (-.31, .15), (-.31, .27), (0, .27)], -.20, .20, "paint_black", lod=MID); p.quad((-.175, -.246, .006), (.175, -.246, .006), (.175, -.313, .148), (-.175, -.313, .148), "glass_frosted", tint=60, lod=FINE)

    # -------- south-west end
    for d in (-3.815, 0, 3.815): E.put(COMB, v(MY + d), 1.818)
    for d in (-4.107, -1.37, 1.37, 4.107): E.put(W2, v(MY + d), 8.095)
    E.put(Panel(E.L - 1.976, .3645, PE, 0), E.L / 2, 1.452, tint=0); panels(E, [v(MY + d) for d in (-3.815, 0, 3.815)], .988, E.L - .988)
    with E.on(v(MY), 6.4205) as q, q.at(tint=168) as p: cartouche(p)

    rose_stones(F, STONES_F); rose_stones(E, STONES_E); pale_stones(F, PALE_F, STONES_F); pale_stones(E, PALE_E, STONES_E)

    # -------- pilasters on the corners, foot, base moulding with its drop beside the steps
    for k, (f, a, z, wr) in enumerate(((F, 0, HI, (.988, 0)), (F, F.L - .988, LO, (0, .988)), (R, 0, LO, (.988, 0)), (R, R.L - .988, HI, (0, .988)))): q = upright(f.pier(a, a + .988, z + .691, 10.248, .05, wrap=wr, mat=PK), z + .6, k); one_stone(b, q, PBASE, z + .869, PALE[k + 1]); one_stone(b, q, PCAP, 9.981, (1.6 * k, k), PE, 10)
    q = F.pier(0, u(19.44), None, HI, .08, wrap=(3.16, 0), mat=ST).front_side
    for x, z, a, h in ((2.269, 1.176, .622, .444), (9.578, 1.047, 1.156, .405)): low(F, q, Window(a, h, Louver(.09, "louver"), depth=.10, frame=.03, mat=ST, lod2=False), x, Y0, z)
    low(F, q, Panel(1.225, .435, ST, .27), 18.462, Y0, .995)              # walled up inside, in a frame of smooth stucco (tour_8177)
    with q.on(q.u_of(18.462, Y0), .995) as p: p.frame(-.7325, .7325, -.12, .555, .12, -.008, 0, "cast_stone", lod=FINE, outer=0)
    q = F.pier(u(24.293), F.L, None, LO, .08, wrap=(0, E.L), mat=ST); q[2].zone(-9, 9, "stucco_ivory"); low(E, q[2], W0, X1, 14.3, -.948)
    T = dict(tol=(0, .02, .2)); b.sweep([(X0, 3.47), (X0, Y0), (AX - RN, Y0), (AX - RN, BACK)], BASE, BL, z=HI, **T); b.sweep([(AX + RN, BACK), (AX + RN, Y0), (24.231, Y0)], BASE, BL, z=HI, **T); b.sweep([(25.199, Y0), (X1, Y0), (X1, Y1), (29.35, Y1)], BASE, BL, z=LO, **T); joints(F, E)
    turn = Profile(); turn.p = [(z, a) for a, z in BASE.p]; turn.s = list(BASE.s)
    with F.on() as p: p.surround([(u(25.199), LO), (u(24.293), LO), (u(24.293), HI), (u(24.231), HI)], turn, BL, caps=False)
    for x in (AX - RN, AX + RN): q = [(x, Y0, .534), (x, BACK, .534), (x, BACK, 2.27), (x, Y0, 2.27)]; b.quad(*(q if x < AX else q[::-1]), WH, lod=FINE)

    # -------- bed mould of terracotta: a garland between small shields
    w.band(10.7465, BED0, TC, lod=FINE, tol=(.006, .02, .15)); w.band(10.7465, BED1, TC, lod=COARSE)
    for f in w: garland(f, near=f in (F, E))
    afar(w); return w


def joints(F, E):
    """Open joints between the blocks of the base moulding, every 1.28 m, on the plinth between those of the torus. Quad front up to the steps from tour_8566 and 8177, south-west end from fl_83063485, the rest in the same step."""
    c = len(BASE.p) - 1; k = next(i for i, (o, z) in enumerate(BASE.p) if z > .30); step = lambda a, e, d: list(np.arange(a, e, 1.28) + np.random.default_rng(d).normal(0, .06, len(np.arange(a, e, 1.28))))
    for f, o, z, TJ, PJ in ((F, X0, HI, [.62, 1.85, 3.11, 4.22, 5.54, 6.83, 8.14, 9.36, 10.66, 11.92, 13.17, 14.45, 15.75, 17.05, 18.35], [1.25, 2.52, 3.79, 5.03, 6.32, 7.66, 8.9, 10.12, 11.42, 12.7, 14.0, 15.3, 16.6, 17.9, 19.52]),
                            (F, X0, LO, step(26.1, 43.2, 1), step(25.5, 43.2, 2)), (E, Y0, LO, [.82, 2.33, 3.85, 5.12, 6.40, 7.69, 8.99, 10.29, 11.55, 12.81, 14.35, 15.27, 15.86], [1.64, 3.25, 4.52, 5.79, 7.05, 8.35, 9.64, 10.92, 12.17, 13.44, 15.33])):
        for part, J in ((BASE.p[:k + 1], PJ), (BASE.p[k:], TJ)):
            for x in J:
                with f.on(x - o) as p:
                    for (o0, z0), (o1, z1) in zip(part, part[1:]):
                        if np.hypot(o1 - o0, z1 - z0) > .012: n = unit(np.array([z1 - z0, o0 - o1])) * .002; p.quad((-.0025, -o0 - n[0], z + z0 + n[1]), (.0025, -o0 - n[0], z + z0 + n[1]), (.0025, -o1 - n[0], z + z1 + n[1]), (-.0025, -o1 - n[0], z + z1 + n[1]), JT, tint=150, lod=FINE)


def cartouche(p):
    """Carved panel over the middle arch, drawn after fl_83063485: a blank bulging shield between two volutes, a hanging term with husks under it, laurel branches and rosettes at both sides. z = 0 at its lower corners, its foot follows the arch."""
    y = -.030; arch = [(x, np.sqrt(1.33 ** 2 - x * x) - 1.2245) for x in np.linspace(-.50, .50, 7)]; p.plate(arch + [(.67, .50), (.70, 1.18), (-.70, 1.18), (-.67, .50)], -y, TC)
    G = np.array([[(x * (.19 + .15 * t ** 1.6), y - .075 * (1 - x ** 4) * np.sin(np.pi * min(1, .12 + t * .80)), .722 + .458 * t) for t in np.linspace(0, 1, 5)] for x in np.linspace(-1, 1, 7)]); p.grid(G, TC, tint=138, lod=FINE)
    p.box(-.215, .215, y - .045, y, .688, .716, TC, skip="B", lod=FINE); p.disc(0, y - .034, 1.13, .034, .012, TC, 9, r1=.02); q = [(-.155, .43), (.155, .43), (.135, .125), (-.135, .125)]
    with p.at(0, y, 0) as r: r.plate(q[::-1], .035, TC, lod=FINE)
    cones(p, [(0, .395), (0, .275), (0, .19)], .065, .035, 6, .068, .105, TC)
    for s in (-1, 1):
        q = np.array(spiral(.075, 1.4, 14, start=90, ccw=s > 0)); at = lambda P_, o=.03: [(s * x, y - o, z) for x, z in P_]; p.pipe(np.c_[s * .235 + q[:, 0], np.full(len(q), y - .045), .79 + q[:, 1]], .021, TC, n=(5,), lod=FINE)
        p.pipe(at([(.335, .80), (.265, .70), (.195, .60), (.165, .50), (.158, .42)], .04), .030, TC, n=(5,), lod=FINE); p.pipe(at([(.135, .60), (.11, .53), (.065, .51), (.02, .535), (.0, .59)], .035), .020, TC, n=(4,), lod=FINE)
        p.pipe(at([(.29, .62), (.40, .60), (.47, .50), (.45, .40), (.37, .35)], .02), .020, TC, n=(4,), lod=FINE); g = np.arange(5) * 1.2566 + .3
        for (x, z), r0 in (((.36, .47), .085), ((.40, .245), .10)): leaves(p, np.c_[s * x + np.cos(g) * .012, z + np.sin(g) * .012], g, r0, .055, TC, .8, .03); cones(p, [(s * x, z)], .026, .026, 5, .06, .10, TC)
        k = np.linspace(0, 1, 9); stem = np.c_[np.interp(k, (0, .22, .42, .62, 1), (.43, .50, .545, .54, .605)), np.interp(k, (0, .22, .42, .62, 1), (.22, .36, .56, .74, 1.07))]; up = np.arctan2(np.gradient(stem[:, 1]), np.gradient(stem[:, 0]) * s); rng = np.random.default_rng(12 + s)
        for e in (-1, 1): leaves(p, stem * [s, 1] + [0, .012 * e], up + e * rng.uniform(.75, 1.0, 9), rng.uniform(.125, .155, 9), .048, TC, .42, .045)


def mids(f, half=1.0):
    """Where the modillions stand along a side (half=.5: also half way between them)."""
    c = AX - X0 if f.i == 0 else X1 - AX if f.i == 2 else f.L / 2; k = np.arange(-60, 61); x = c + (k + (.5 if f.i % 2 == 0 and half == 1.0 else 0)) * 1.5754 * half; return x[(x > .10) & (x < f.L - .10)]


def garland(f, near):
    """Roll of slanted leaves on the bed mould between two beads, a rounded shield every 0.8 m. The leaves are single facets, each with one edge standing out of the darker roll behind them."""
    roll = Profile(.05, .062).to(.112, .070).to(.142, .112).to(.142, .180).to(.112, .232).to(.05, .240); at = mids(f, .5)
    with f.on() as p:
        p.sweep([(-.1, 0), (f.L + .1, 0)], roll, TC, z=10.7465, caps=False, lod=FINE, tint=88 if near else None, min_out=(0, 0, 0))
        if near:
            u = np.arange(-.08, f.L + .08, .092); u = u[np.abs(u[:, None] + .03 - at).min(1) > .115]; n = len(u); z = 10.7465 + np.random.default_rng(f.i + 3).normal(0, .006, n)
            r = np.random.default_rng(f.i + 8); u = u + r.normal(0, .012, n); q = lambda x, o, h: np.c_[u + x + r.normal(0, .013, n), -o + r.normal(0, .005, n), z + h + r.normal(0, .010, n)]; V = np.stack([q(-.050, .146, .072), q(.044, .172, .080), q(.094, .164, .222), q(.004, .142, .232)], 1); T = V.reshape(-1, 3)
            p.emit(T, (np.array([[0, 1, 2], [0, 2, 3]])[None] + 4 * np.arange(n)[:, None, None]).reshape(-1, 3), np.repeat(unit(np.cross(V[:, 2] - V[:, 0], V[:, 3] - V[:, 1])), 4, 0), T[:, [0, 2]], TC, np.repeat(np.random.default_rng(5).normal(176, 14, n), 4), lod=FINE)
    edge = [(-.098, .185), (-.098, .055), (-.058, .0), (.058, .0), (.098, .055), (.098, .185)]
    for x in at:
        with f.on(x, 10.812) as p:
            if not near: p.box(-.098, .098, -.190, -.05, .0, .185, TC, skip="BT", lod=FINE, bevel=0, tint=150); continue
            p.poly([(a, -.190, c) for a, c in edge], TC, tint=150, lod=FINE); [p.quad((*(a, -.06), c), (*(d, -.06), e), (d, -.190, e), (a, -.190, c), TC, tint=140, lod=FINE) for (a, c), (d, e) in zip(edge, edge[1:])]
    if near:                                                                                                                   # rows of beads, .075 m apart: weatherboards turned upright and drawn at half size
        with f.on() as p:
            for z0, z1, y, tn in ((10.750, 10.800, -.054, 70), (11.128, 11.172, -.345, 84)): V = np.array([(-.05, z0), (f.L + .05, z0), (f.L + .05, z1), (-.05, z1)]); p.emit(np.c_[V[:, 0], np.full(4, y), V[:, 1]], [[0, 1, 2], [0, 2, 3]], np.broadcast_to([0, -1.0, 0], (4, 3)), np.c_[V[:, 1], V[:, 0] * 2.0], "siding_white", tint=tn, lod=FINE, uv_done=True)


def eaves(b, w, r):
    for m, l in ((BZ, FINE), (SL, COARSE)): r.eaves(w, drop=RIM - SOF, slope=False, mat=m, fascia=Profile(-.04, -.18).to(0, -.18).to(0, -.10).to(-.03, -.10).to(-.03, -.035), fascia_mat="metal_taupe", lod=l)      # steel channel, over it a dark gap
    b.sweep(r.rim(), Profile(-.03, -.040).to(.035, -.040).to(.035, -.004).to(0, 0), TI, closed=True, lod=MID, tint=84, tol=(0, .02, .1), min_out=(0, 0, 9))                 # butt ends of the lowest tiles
    for f in w:
        x = mids(f); near = f.i < 2
        for q in x:
            with f.on(q, SOF) as p:
                p.box(-.205, .205, -.95, -.30, -.06, .0, TC, skip="TBLRF", lod=(1,)); p.box(-.205, .205, -.95, -.30, -.06, .0, TC, skip="TBD", lod=FINE, bevel=0); a, c, e, g = -.16, .16, -.905, -.36; O, J = [(-.205, -.95), (-.205, -.30), (.205, -.30), (.205, -.95)], [(a, e), (a, g), (c, g), (c, e)]
                for i in range(4): j = (i + 1) % 4; p.quad((*O[i], -.06), (*O[j], -.06), (*J[j], -.06), (*J[i], -.06), TC, lod=FINE); p.quad((*J[i], -.06), (*J[j], -.06), (*J[j], -.045), (*J[i], -.045), TC, lod=FINE)
                p.quad((a, e, -.045), (a, g, -.045), (c, g, -.045), (c, e, -.045), TC, lod=FINE)
                if near:
                    for s in (-1, 1): V = [(s * .075 + np.cos(t) * .045, -.83 + np.sin(t) * .045, -.045) for t in np.arange(7) * 2 * np.pi / 7]; m = (s * .075, -.83, -.066); [p.poly([V[(i + 1) % 7], m, V[i]], TC, lod=FINE) for i in range(7)]
        vent = {0: (13, 7, 19, 1, 25), 1: (2, 7), 2: (13, 7, 19), 3: ()}[f.i]                                                    # between the modillions slabs of brown marble, some openings with wire mesh
        for k, (a, c) in enumerate(zip(x, x[1:])):
            with f.on(0, SOF) as p: p.quad((a + .305, -.94, -.008), (a + .305, -.31, -.008), (c - .305, -.31, -.008), (c - .305, -.94, -.008), "shadow_void" if k in vent else SL, tint=None if k in vent else 16 + 9 * (k % 4), lod=MID if k in vent else FINE)
            if k in vent and near:                                                                                                  # wire mesh, coarser than it is
                with f.on(0, SOF) as p:
                    for y in np.linspace(-.94, -.31, 7)[1:-1]: p.quad((a + .305, y - .006, -.013), (a + .305, y + .006, -.013), (c - .305, y + .006, -.013), (c - .305, y - .006, -.013), "paint_charcoal", tint=200, lod=FINE)
                    for u in np.linspace(a + .305, c - .305, 6)[1:-1]: p.quad((u - .006, -.94, -.012), (u - .006, -.31, -.012), (u + .006, -.31, -.012), (u + .006, -.94, -.012), "paint_charcoal", tint=200, lod=FINE)
    def pipe(f, u, z):                                                                                                         # square bronze downpipes: out of the soffit, back to the wall, round the base
        g = float(b.ground(*f.point(u, .35)))
        with f.on(u) as p:
            path = [(0, -.61, SOF), (0, -.61, 10.80), (0, -.105, 10.45), (0, -.105, z + 1.02), (0, -.31, z + .74), (0, -.31, g + .16), (0, -.44, g + .03)]
            for q, l, e in ((Profile(-.05, -.075).to(.05, -.075).to(.05, .075).to(-.05, .075), MID, path), (Profile(-.05, .075).to(-.05, -.075), FINE, path[3:])): p.sweep(e, q, BZ, up=(1, 0, 0), lod=l, caps=False, tol=(0, 0, 0), min_out=(0, 0, 9), path_tol=(0, 0, 0))      # the second: the side toward the wall, seen where the pipe steps out
            for h in (10.40, 8.5, 5.4, z + 1.10): p.box(-.10, .10, -.17, 0, h - .018, h + .018, BZ, skip="B", lod=FINE)
    F, E, R, N = w
    for x, z in ((1.373, HI), (14.294, HI), (28.339, LO), (42.483, LO)): pipe(F, x - X0, z)
    for x, z in ((42.483, LO), (33.80, LO), (14.294, HI), (1.373, HI)): pipe(R, X1 - x, z)


def worn(e, x, y):
    """Material and mean tint of the tiles at a place of slope e (0 Quad, 1 south-west, 2 rear, 3 north-east): dark with algae toward the Quad and low down, paler along the ridge; between the tower and x 34.6
    the rear slope was laid anew, with a sharp edge (aerial photograph of 2025, oblique ones of 2024)."""
    up = min(1.0, {0: y, 1: 43.96 - x, 2: 16.73 - y, 3: x + .23}[e] / 8.38); at = lambda *t: float(np.interp(up, (0, .55, .8, 1), t))
    if e == 2 and NEW[0] < x < NEW[1]: return "roof_tile_flat_pale", at(55, 62, 70, 75)
    return TI, {0: at(10, 18, 58, 84), 1: at(214, 222, 236, 244), 2: at(48, 58, 96, 124), 3: at(56, 66, 100, 118)}[e]


NEW = (24.75, 34.6)


def shingles(b, r):
    """Flat clay tiles .21 m wide in rows of .27 m (the library draws them .28 x .36). Up close every row is a strip of its own, 16 mm higher at its lower edge than the row under it: the
    light on these edges draws the lines that are seen from the ground. Further off the slopes are flat, in a few pieces by their weathering."""
    cut = unary_union([Polygon(h) for h in r.holes]); h, row = .016, .27
    def flat(f, g, mat, tint):
        k, e = f["k"], f["e"]; d, n = r.F.d[e], r.F.n[e]; sl = r.S[k] / r.F.s[e]
        for q in getattr(g, "geoms", [g]):
            if q.geom_type != "Polygon" or q.area < 1e-4: continue
            V = np.array(orient(q).exterior.coords)[:-1]; t = (V @ n - r.F.c[e]) / r.F.s[e]
            b.emit(np.c_[V, r._z(k, e, V)], earcut2([V]), np.broadcast_to(unit(np.r_[-n * sl, 1.0]), (len(V), 3)), np.c_[(V - r.ring[e]) @ d, r.v0[k] + (t - r.T[k]) * r.F.s[e] * np.hypot(1, sl)] * 1.33, mat, tint, uv_done=True)
    def surface():
        keep = b._levels; rng = np.random.default_rng(16)
        for l in keep:
            b._levels = (l,)
            for f in r.facets:
                k, e = f["k"], f["e"]; g = Polygon(f["ring"]).difference(cut)
                if k in (1, 2): flat(f, g, r.stages[k]["mat"], 128); continue
                if l == 0: continue
                if k == 0 or l == 2: flat(f, g, *worn(e, 15, {0: 0, 2: 16.7}.get(e, 8)) if k == 0 else (TI, {0: 30, 1: 226, 2: 110, 3: 80}[e])); continue
                a = (4.4, 6.7) if e == 0 else (12.4, 10.0) if e == 2 else (); ys = sorted((-9, *a, 99)); xs = (-9, *NEW, 99) if e == 2 else (-9, 99)
                for u, v in zip(xs, xs[1:]):
                    for y0, y1 in zip(ys, ys[1:]):
                        p = g.intersection(box(u, y0, v, y1))
                        if p.area > .01: c = p.representative_point(); flat(f, p, *worn(e, c.x, p.centroid.y))
        b._levels = tuple(l for l in keep if not l)
        for f in r.facets if b._levels else ():
            k, e = f["k"], f["e"]; d, n = r.F.d[e], r.F.n[e]; o = r.ring[e]; uv = lambda p: np.c_[(p - o) @ d, (p - o) @ n]
            if k in (1, 2): continue
            q = uv(f["ring"]); g = Polygon(q).difference(Polygon(uv(np.array(TOWER))).union(Polygon(uv(np.array(LOW)))) if e == 2 else Polygon()); a0, a1 = q[:, 1].min(), q[:, 1].max(); sl = r.S[k]; cs = 1 / np.hypot(1, sl); m, dp = (3, (a1 - a0) / 3) if k == 0 else (int(np.ceil((a1 - a0) / (row * cs) - .02)), row * cs)
            for j in range(m):
                a, c = a0 + j * dp, min(a0 + (j + 1) * dp, a1); u = sorted(r.ring[e][0] + d[0] * np.array([-99, 99])) if e != 2 else (-99, *NEW, 99); u = [(v - o[0]) * d[0] for v in u] if e in (0, 2) else [-99, 99]
                for u0, u1 in zip(sorted(u), sorted(u)[1:]):
                    s = g.intersection(box(u0, a, u1, c))
                    for s in getattr(s, "geoms", [s]):
                        if s.geom_type != "Polygon" or s.area < 1e-4: continue
                        V = np.array(orient(s).exterior.coords)[:-1]; p = o + V[:, :1] * d + V[:, 1:] * n; z = r._z(k, e, p); mt, t = worn(e, *p.mean(0)); t0, t1 = rng.normal(t, 22, 2); x = V[:, 0]; tint = np.clip(t0 + (t1 - t0) * (x - x.min()) / max(np.ptp(x), 1e-6), 0, 250)
                        b.emit(np.c_[p, z + h * (1 - (V[:, 1] - a) / dp)], earcut2([V]), np.broadcast_to(unit(np.r_[-n * (sl - h / dp), 1.0]), (len(V), 3)), np.c_[x, (j + (V[:, 1] - a) / dp) * row] * 1.33, mt, tint, uv_done=True)
                        E = V[np.abs(V[:, 1] - a) < 1e-4]
                        if len(E) > 1 and not (k == 3 and j == 0): x0, x1 = E[:, 0].min(), E[:, 0].max(); A = np.array([o + d * x + n * a for x in (x0, x1)]); zz = r._z(k, e, A); b.quad((*A[0], zz[0]), (*A[1], zz[1]), (*A[1], zz[1] + h), (*A[0], zz[0] + h), "terracotta_red", tint=60 if e == 0 else 110)
        b._levels = keep
    r._surface = surface


def roof(b, w):
    """Low hip roof of flat tiles. Three rows of tiles form the edge, behind them stands a gutter: a dark board from the ground (tour_8138), its pale lining a line on the aerial photograph of 2025."""
    r = b.roof(walls=w, overhang=OV, z=RIM, stages=[stage(run=GUT, rise=.075), stage(run=.20, rise=.002, mat="metal_taupe_light"), stage(run=.02, rise=.06, mat="metal_taupe"), stage(pitch=18.2)], holes=[TOWER, LOW], mat=TI, tiles=False, caps=False); shingles(b, r)
    q = np.array(r.ring); c = q.mean(0); Z = lambda k: float(r.Z[k]); at = lambda i, s: q[i] - np.sign(q[i] - c) * s; top = 11.58                  # height of the board on the photograph
    for i in range(4):
        A, B = at(i, GUT), at((i + 1) % 4, GUT); L = np.linalg.norm(B - A); d = (B - A) / L
        with b.at(*A, 0, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as p: p.box(.15, L - .15, -.02, 0, Z(1) - .01, top, BZ, skip="D", bevel=0, tint=100, lod=FINE); p.quad((.15, -.01, Z(1)), (L - .15, -.01, Z(1)), (L - .15, -.01, top), (.15, -.01, top), BZ, tint=100, lod=(1,)); p.quad((L - .15, -.01, Z(1)), (.15, -.01, Z(1)), (.15, -.01, top), (L - .15, -.01, top), BZ, tint=100, lod=(1,))
    half = c[1] - q[0][1]; J = [((*at(i, half), r.top), (*at(j, half), r.top)) for i, j in ((0, 1),)] + [((*at(i, GUT + .22), Z(3)), (*at(i, half), r.top)) for i in range(4)] + [((*q[i], RIM), (*at(i, GUT), Z(1))) for i in range(4)]
    for a, e in J:                                                                                                             # ridge and hip tiles: paler than the slopes from above (2024, 2025)
        a, e = np.array(a), np.array(e); d = unit(e - a); s = unit(np.cross(d, [0, 0, 1.0])); v = np.cross(s, d)
        for l, X in ((0, [(.16, -.045), (.055, .044), (-.055, .044), (-.16, -.045)]), (1, [(.16, -.04), (0, .055), (-.16, -.04)])):
            for (x0, z0), (x1, z1) in zip(X[:-1], X[1:]): b.quad(a + s * x0 + v * z0, e + s * x0 + v * z0, e + s * x1 + v * z1, a + s * x1 + v * z1, "roof_tile_flat_pale", tint=16, lod=(l,))
    with b.at(18.76, 5.75, r.height(18.76, 5.75)) as p: p.pipe([(0, 0, -.03), (0, 0, .25)], .055, "paint_cream", n=(8, 0, 0))
    z = r.height(33.7, 9.6) + .30; b.box(33.1, 34.3, 9.0, 10.2, z - .7, z, "bronze_dark", skip="DT", lod=MID, bevel=0); b.box(33.1, 34.3, 9.0, 10.2, z - .1, z, "bronze_dark", skip="D", lod=MID, tint=200); b.box(33.24, 34.16, 9.14, 10.06, z - .05, z + .05, "metal_panel_light", skip="D", lod=MID, tint=90)   # low skylight or hatch behind the ridge: pale middle, dark frame (2025), .3 m high (lidar)
    return r


def entrance(b):
    """Five marble steps between cheek blocks: slabs with a worn nose on risers of two stones, the lowest one on a foot of stucco. In the units of the first solution."""
    rng = np.random.default_rng(1570); BACK, x0, x1 = B_, 20.443, 23.206; ys, zs = (.70, .36, .044, -.239, -.565), (L_, 1.403, 1.246, 1.089, .932); ends = ((x0, x1), (x0, x1), (x0, x1), (20.345, 23.313), (20.018, 23.613)); wd = lambda a, c, n: np.linspace(a, c, n + 1) + np.r_[0, rng.uniform(-.25, .25, n - 1), 0]
    with old(b) as p:
        def piece(u, v, y0, y1, z0, z1, skip, mat=BL, lod=FINE, bevel=None, t=112):                                               # one stone with a cut of its own
            with p.at(u, y0, z0, uv=rng.uniform(0, 9, 2)) as q: q.box(0, v - u, 0, y1 - y0, 0, z1 - z0, mat, skip=skip, lod=lod, tint=int(rng.normal(t, 6)), **({} if bevel is None else dict(bevel=bevel)))
        for i, (u, v) in enumerate(zip((19.60, 21.2, 22.6), (21.2, 22.6, 24.05))): piece(u, v, .70 if i else .70, BACK, L_ - .055, L_, "DBLR")
        for k in range(5):
            a, c = ends[k]; low = k == 4; X = wd(a, c, 3 if low else 2)
            if low: X = np.array([a, a + .72, a + 2.61, c])
            for i, (u, v) in enumerate(zip(X, X[1:])): e = ("" if (i == 0 and k > 2) else "L") + ("" if (i == len(X) - 2 and k > 2) else "R"); g = .004 if low and i else 0; piece(u + g, v, ys[k], ys[k] + .05 if k == 0 else ys[k - 1] + .06, zs[k] - .055, zs[k], "BT" + e if k == 0 else "B" + e, bevel=.012)
            r = zs[k] - (.16 if not low else .62); R = [a + .02, c - .02] if low else np.r_[a + .02 * (k > 2), a + (c - a) * (.36 + .1 * (k % 3)), c - .02 * (k > 2)]
            for i, (u, v) in enumerate(zip(R, R[1:])): piece(u, v, ys[k] + .02, ys[k] + .10, r, zs[k] - .055, "BTD" + ("" if i == 0 and k > 2 else "L") + ("" if i == len(R) - 2 and k > 2 else "R"), ST if low else BL, t=138 if low else 124)
            if k: p.box(a, c, ys[k] + .01, ys[k - 1] + .06, zs[k] - (.6 if low else .2), zs[k], BL, skip="B" + ("LR" if k < 3 else ""), tint=112, lod=COARSE)
        p.box(19.60, 24.05, .71, BACK, 1.38, L_, BL, skip="DBLR", tint=112, lod=COARSE)
        for a, c, e in ((19.37, x0, 1), (x1, 24.283, -1)):
            p.box(a, c, -.18, .9, .0, 1.49, BL, skip="DBT", tint=116); m = (a + c) / 2 + e * .07
            for u, v in ((a - (.02 if e > 0 else 0), m), (m + .003, c + (0 if e > 0 else .02))): piece(u, v, -.206, 1.2, 1.49, L_ - .004, "B" + ("R" if v == m else "L"), lod=MID, t=114)
            p.collide_box(a, c, -.18, .9, .0, L_)
        p.collide_quad((x0, -.90, .776), (x1, -.90, .776), (x1, .70, L_), (x0, .70, L_)); p.collide_quad((19.6, .70, L_), (24.05, .70, L_), (24.05, BACK, L_), (19.6, BACK, L_))
        for x in (A_ - R_ + .22, A_ + R_ - .22): q = [(x, .0, 1.5), (x, BACK, 1.5), (x, BACK, 6), (x, .0, 6)]; p.collide_quad(*(q if x < A_ else q[::-1]))
    # the walk before them, .01 under its real height: seen where the drawn ground is still too low
    X, Y = np.linspace(18.6, 25.2, 6), np.linspace(-3.0, Y0 - .11, 5); g = lambda x, y: float(b.ground(x, y)); H = np.array([[max(g(x, y) + .032, (g(x, -3.0) + .032) * (1 - k) + .86 * k) for y, k in zip(Y, np.linspace(0, 1, 5) ** .6)] for x in X]); G = np.dstack([*np.meshgrid(X, Y, indexing="ij"), H])
    b.grid(G, CC, G[:, :, :2], lod=MID); b.grid(G[::5, ::4], CC, G[::5, ::4, :2], lod=FAR); i = np.arange(30).reshape(6, 5); b.collide(G.reshape(-1, 3), np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)]))
    for e in (np.c_[np.full(5, X[-1]), Y, H[-1]], np.c_[np.full(5, X[0]), Y, H[0]][::-1]): b.grid(np.stack([e - [0, 0, .5], e], 1), CC, lod=MID)
    b.note("Carlos Hall: at the entrance the drawn ground lies up to .3 m lower than the lidar (.87 there); until it is raised (.cache/work/quad/carlos-hall_terrain.json) a concrete apron carries the walk up to the steps.")


def link(b):
    """The museum's flat link runs up to the pilaster (tour_8138); its own model stops 1.2 m before. Same slabs, same heights as there."""
    x0, y0, y1 = -1.17, 1.862, 15.775; w = b.walls([(x0, y0), (X0, y0), (X0, y1), (x0, y1)], z1=11.12, z0=(-.4, -.4, -3.6, -3.6), mat="stone_panel", name="link"); f, r = w[0], w[2]; w[1].skip = w[3].skip = True; f.zone(-9, .80, "marble_etowah")
    for g in (f, r):
        with g.on() as p: p.quad((0, -.065, 10.85), (g.L, -.065, 10.85), (g.L, -.065, 11.13), (0, -.065, 11.13), CR, lod=MID); p.quad((0, 0, 10.85), (g.L, 0, 10.85), (g.L, -.065, 10.85), (0, -.065, 10.85), CR, lod=FINE); p.quad((0, -.085, 11.13), (g.L, -.085, 11.13), (g.L, -.085, 11.155), (0, -.085, 11.155), "paint_charcoal", lod=FINE)
    b.quad((x0, y0 - .085, 11.155), (X0 - .2, y0 - .085, 11.155), (X0 - .2, y1 + .085, 11.155), (x0, y1 + .085, 11.155), "roof_membrane", lod=MID)
    b.note("Carlos Hall: the last 1.2 m of the museum's link, up to the pilaster, belong to this building's file.")


def grounds(b):
    """Grating over the areaway of the south-west half, and the pipe railing along it."""
    y, y0, y1 = -.648, Y0 - .90, Y0 - .08; g = lambda x, y: float(b.ground(x, y)); X = np.linspace(30.93, 44.30, 9); top = lambda x: np.interp(x, (30.73, 42.78), (1.59, 1.304))
    for a, c in zip(X, X[1:]):
        z = [max(g(x, y0), g(x, 0), g(x, y1)) + .03 for x in (a, c)]; b.poly([(a, y0, z[0]), (c, y0, z[1]), (c, y1, z[1]), (a, y1, z[0])], "louver"); b.quad((a, y0, z[0] - .3), (c, y0, z[1] - .3), (c, y0, z[1]), (a, y0, z[0]), "step_concrete", lod=MID)
        for q in np.arange(a, c, .14): h = np.interp(q, (a, c), z); b.box(q - .010, q + .010, y0, y1, h + .002, h + .014, BZ, skip="BD", lod=FINE)
    path = [(30.505, y), (44.70, y), (44.70, 5.975)]; h = lambda p: float(top(p[0]) if p[1] < 0 else np.interp(p[1], (-.65, 5.95), (1.275, .553)))
    for d in (0, -.47): b.pipe([(*p, h(p) + d) for p in path], .024, "paint_black", n=(7, 4, 0))
    A, B_, C = (h(p) for p in path); rail = lambda p: float(np.interp(p[0], (30.505, 44.70), (A, B_)) if p[1] < 0 else np.interp(p[1], (y, 5.975), (B_, C)))      # middle of the rail as it is drawn, straight from corner to corner
    for p in [(x, y) for x in np.arange(30.79, 44.0, 1.824)] + [(44.70, q) for q in (-.648, 1.26, 3.135, 5.01, 5.95)]: b.pipe([(*p, g(*p) - .2), (*p, rail(p))], .0205, "paint_black", n=(7, 3, 0), caps=False)                                  # thinner than the rail: their open heads stay inside it
    b.pipe([(30.53, y, .90), (30.53, y, h(path[0]))], .0205, "paint_black", n=(7, 3, 0), caps=False)                             # its end comes down only as far as the lower rail (tour_8138)
    for p, q in zip(path, path[1:]): b.collide_quad((*p, h(p) - 1.2), (*q, h(q) - 1.2), (*q, h(q)), (*p, h(p))); b.collide_quad((*q, h(q) - 1.2), (*p, h(p) - 1.2), (*p, h(p)), (*q, h(q)))
    b.note("Carlos Hall: the south-west half stands behind an areaway 1.7 m deep under a steel grating; the grating lies on the drawn ground, the pit is not there.")


TOWER, LOW = [(25.05, 14.85), (29.35, 14.85), (29.35, 18.45), (25.05, 18.45)], [(24.95, 12.25), (26.55, 10.70), (29.50, 11.20), (29.50, 14.85), (24.95, 14.85)]   # lift tower of 1985 and the lower part before it, askew toward the ridge (lidar 2018, photograph of 2025)


def swag(p, x, z, mat):
    """Two horns of plenty hanging from the tablets, fruit and a few leaves between them (photograph of 1960). x, z: its upper middle."""
    t = np.linspace(0, 1, 5); r = .016 + .058 * t
    for e in (-1, 1):
        c = np.c_[x + e * (.37 - .25 * t), z - .16 * t ** 1.5]; d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; m = np.c_[-d[:, 1], d[:, 0]]
        p.grid(np.stack([np.c_[c[:, 0] + m[:, 0] * r * np.sin(q), -.75 * r * np.cos(q) - .002, c[:, 1] + m[:, 1] * r * np.sin(q)] for q in np.linspace(-np.pi / 2, np.pi / 2, 6)]), mat, flip=True, lod=FINE)
    at = np.array([(-.15, -.20), (-.06, -.15), (.04, -.17), (.14, -.19), (-.10, -.27), (.0, -.25), (.09, -.27), (-.04, -.345), (.05, -.335)]) + [x, z]
    for k, q in enumerate(at): cones(p, [q], .046 + .012 * (k % 3), .046 + .012 * (k % 3), 7, .012, .066 + .01 * (k % 2), mat, phase=k)
    leaves(p, at[[0, 3, 4, 6, 7, 8]], [3.4, -.3, 3.9, -.8, 4.3, -1.1], .115, .006, mat, .75, .016)


def rear(b, w):
    F, E, R, N = w; r = lambda x: X1 - x
    for x in UP:
        if not 24 < x < 30.4: R.put(W2, r(x), 8.095)
    R.pier(r(25.05), r(AX + 1.80), None, HI, .08, mat=ST); ne = R.pier(r(AX - 1.80), R.L, None, HI, .08, wrap=(0, 3.16), mat=ST).front_side; sw = R.pier(0, r(29.30), None, LO, .08, mat=ST).front_side
    for x in ARC:
        R.put(REAR, r(x), 1.818); R.put(REAR, r(2 * AX - x), 2.44); low(R, ne, W0, 2 * AX - x, Y1, -.95)
        if x > 33: low(R, sw, W0, x, Y1, -.95)
    R.put(Panel(X1 - .988 - 29.35, .3645, PE, 0), r((X1 - .988 + 29.35) / 2), 1.452, tint=0); R.put(W1, r(UP[4]), 2.583); R.put(StairLight(reveal=PK, use="stair"), r(AX), PZ + StairLight.FOOT * K)
    b.note("Carlos Hall, rear: the stair window is measured on an interior photograph (tour_8189) and one of 1960, door, lintel and terrace are as in 1960; the other windows repeat the Quad front, after a small aerial view of the 1960s.")
    # the door of 1916 under its carved lintel
    R.put(Door(2.914, 3.96, leaves=2, leaf=Leaf("gp", (.62,), stile=.12, kick=.25, hmat=BZ), side=.46, side_light=Fixed(1, [.36], .035), transom=.62, transom_cols=3, mat=BZ, frame=.07, mullion=.07, depth=.45, reveal=BL, use="lobby"), r(AX), -1.185)
    with R.on(r(AX)) as p: p.quad((-.014, .478, -1.16), (.014, .478, -1.16), (.014, .478, 2.05), (-.014, .478, 2.05), BZ, lod=FINE)                       # the rebate behind the seam of its leaves
    R.put(Panel(6.42, .565, BL, 0), r(AX), 2.7955)
    with R.on(r(AX), PZ) as q, q.at(scale=K) as p:
        p.letters("SCHOOL OF LAW", .275, GR, z=2.90, width=2.93); p.box(-3.3, 3.3, -.07, 0, 3.265, 3.352, BL, skip="B", lod=MID)
        for s in (-1, 1):
            with p.at(s * 1.64, 0, -1.34) as q: q.pilaster(.32, 4.01, .06, BL, base=False, cap=Profile().by(.015).by(0, .05).by(-.01).by(0, .07).by(.02).cyma(.03, .06, True).by(0, .05).back())
            for d in (1.67, 2.78): c = np.radians(np.linspace(0, 180, 6)); p.plate([(s * d - .165, 2.88), (s * d + .165, 2.88)] + [(s * d + e + np.cos(a) * .0825, 3.17 + np.sin(a) * .0825) for e in (.0825, -.0825) for a in c], .022, BL, lod=FINE)      # the tablets of the law
            swag(p, s * 2.225, 3.22, BL)
    T = dict(tol=(0, .02, .2)); b.sweep([(25.05, Y1), (AX + 1.837, Y1), (AX + 1.837, Y1 - .04)], BASE, BL, z=HI, **T); b.sweep([(AX - 1.837, Y1 - .04), (AX - 1.837, Y1), (X0, Y1), (X0, 13.2)], BASE, BL, z=HI, **T)
    # terrace before it with a stucco parapet, steps down to the north-east (lidar 2018)
    z, y0, y1 = -1.20, Y1, 18.62; b.terrace([(19.165, y0), (25.04, y0), (25.04, y1 + .14), (19.165, y1 + .14)], z, "step_concrete", wall_mat=ST, coping=False, below=2.2, edges=(0, 1, 2))
    with b.at(19.165, (y0 + y1) / 2, z, rot=-90) as p: p.steps(y1 - y0, 9, rise=.165, run=.27, mat="step_concrete"); p.handrail([(.80, 0, 0), (.80, -2.43, -1.485)], end=.3)
    b.slab([(y1, -3.4), (y1 + .28, -3.4), (y1 + .28, -.45), (y1, -.45)], 19.4, 25.0, ST); b.slab([(y1 - .04, -.45), (y1 + .32, -.45), (y1 + .32, -.36), (y1 - .04, -.36)], 19.36, 25.0, BL)
    q = [(19.4, -.45), (16.8, -1.95), (16.8, -3.4), (19.4, -3.4)]; b.poly([(x, y1 + .28, h) for x, h in q[::-1]], ST); b.poly([(x, y1, h) for x, h in q], ST)
    c, e = y1 - .04, y1 + .32; b.quad((19.4, c, -.45), (19.4, c, -.36), (16.8, c, -1.86), (16.8, c, -1.95), BL, lod=MID); b.quad((16.8, e, -1.95), (16.8, e, -1.86), (19.4, e, -.36), (19.4, e, -.45), BL, lod=MID); b.quad((16.8, c, -1.95), (16.8, c, -1.86), (16.8, e, -1.86), (16.8, e, -1.95), BL, lod=MID); b.poly([(16.8, e, -1.95), (19.4, e, -.45), (19.4, c, -.45), (16.8, c, -1.95)], BL, lod=MID)      # the coping goes on down the slope with the same thickness
    b.poly([(16.8, y1 - .04, -1.86), (19.4, y1 - .04, -.36), (19.4, y1 + .32, -.36), (16.8, y1 + .32, -1.86)], BL); b.quad((16.8, y1 + .28, -3.4), (16.8, y1, -3.4), (16.8, y1, -1.95), (16.8, y1 + .28, -1.95), ST); b.collide_box(16.8, 25.0, y1, y1 + .28, -3.4, -.4)
    b.paving.append(np.round(b.campus(np.array([(14.5, 16.95), (16.75, 16.95), (16.75, 18.60), (16.2, 22.8), (14.3, 22.8)])), 2).tolist())          # a walk from its foot to the road behind the house
    # stair and lift tower of 1985, faced with smooth slabs, and the low entrance beside it
    t, l = TOWER, LOW; b.walls(t, z1=14.25, mat=CO, name="tower"); b.deck(offset_ring(t, .70), 14.25, 14.47, "concrete_smooth", top="roof_tpo", collide=False)
    b.walls(l, z1=13.90, z0=12.0, mat=CO, name="tower-low", shadow=False, collide=False); b.flat_roof(l, 13.90, "roof_tpo", tint=120); edge = Profile(-.10, .0).to(-.10, .055).to(.025, .055).to(.025, -.09)
    b.sweep([l[4], *l[:4]], edge, "metal_taupe", z=13.90, lod=MID, tol=(0, 0, 0), min_out=(0, 0, 9)); b.sweep(offset_ring(t, .70), Profile(-.12, .0).to(-.12, .13).to(.025, .13).to(.025, -.10), "metal_taupe", z=14.47, closed=True, lod=MID, tol=(0, 0, 0), min_out=(0, 0, 9))
    b.box(26.5, 28.4, 14.3, 16.5, 14.40, 14.78, "metal_panel_light", skip="D", tint=170, lod=ALL, bevel=0); b.box(27.35, 28.45, 15.35, 16.45, 14.78, 15.22, "metal_panel_light", skip="D", tint=235, lod=MID); b.box(27.30, 28.50, 15.30, 16.50, 14.78, 14.86, "bronze_dark", skip="D", lod=FINE)      # flat kerb of the laser survey, on it a small white housing (oblique photographs of 2024)
    a = [(29.35, Y1 - .05), (32.35, Y1 - .05), (32.35, 18.75), (29.35, 18.75)]; q = b.walls(a, z1=.41, mat=CO, name="annex", shadow=False); b.flat_roof(a, .41); g = max(float(b.ground(x, 19.4)) for x in (30, 31, 32))
    q.back.put(Door(1.9, 2.35, leaves=2, leaf=Leaf("g", (), stile=.09), mat=BZ, depth=.3, use="lobby"), q.back.L / 2, g + .02); b.box(29.7, 32.0, 18.75, 20.5, g - .4, g + .02, "step_concrete", skip="D", collide=True)
    b.foot_ok(7, "the back door lies .45 m behind the face of the wall, in the foot of 1916 (photograph of 1960)", x=22.99, y=16.37)
    rose_stones(R, back_stones(STONES_F, R.L), .28)
    b.note("Carlos Hall, rear: the tower of 1985 is known only from above (lidar 2018, aerial photographs); its smooth slabs and the door in the low annex beside it are guesses.")


def build():
    b = Building("carlos-hall", "Michael C. Carlos Hall", osm=["way/288252107"], origin=(-14.45, -46.11), angle=-143.8, floors=(-2.53, LAND, 7.15)); b.thrift = "far"
    w = main_block(b); r = roof(b, w); eaves(b, w, r); lining(b); entrance(b); grounds(b); link(b); rear(b, w); return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
