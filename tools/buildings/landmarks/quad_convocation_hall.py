"""Convocation Hall (Henry Hornbostel 1916, the old Theology Building, restored 2018) on the north-west side of the Quad. OSM way/41109070.

Frame: x runs to the right (north-east) along the Quad front, y into the building (north-west), z = world height. Roof and eaves from the 2018 lidar; everything on the
walls from nine photographs solved together (poses/convocation-hall.json, 1916 to 2019): 1-5 cm on the front, about 10 cm at the back.

The numbers in this file are read in the frame of the first solution, which had come out 1.5 to 2 % too large (it was tied to the edges of the lidar cloud, and those lie one
beam, .38 m, too far out). Hall turns them into true metres when it is written; T() brings a place that is known in true metres into the frame of the file."""
import os, sys
from contextlib import contextmanager
from itertools import cycle
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union
from kit import *
from kit.mesh import MAT, earcut2, unit
from kit.openings import Light, _cuts
from kit.walls import Facade

CA, PK, OR, TO, W = "marble_broken", "marble_pink", "marble_etowah", "marble_ashlar", "marble_white"      # broken ashlar; cream slabs of the pilasters and rim of the base; slabs with bold veins; course over the foot; steps
PE, BL, TR = "marble_peach", "marble_blush", "marble_ashlar_calm"      # tan-orange marble of frieze, windows and porch; the same with less orange; torus
ST, PA, TC, PT, DK, BK, PI, CU, PV, SF = "stucco_ivory", "cast_stone_tan", "terracotta_cream", "paint_white", "bronze_dark", "paint_black", "paint_umber", "copper_dark", "step_concrete", "stucco_tan"
# One slab here is cut out of one slab of a pattern. "marble_pink": slabs of 2 x 1.6 m that are cream with grey feathers as this building sees them (lower left corners). "marble_peach" and "marble_blush" are strips
# 1.6 m wide and 50 m high: number of the strip, and by how many degrees a slab is turned in it so that its veins fall softly to the right; CALM: strips almost without veins, the second one is the lightest.
PALE = [(44.5, 3.2), (19.4, 9.6), (24.6, 4.8), (27.7, 11.2), (21.1, 11.2), (12.3, 24.0), (17.8, 11.2), (44.8, 11.2), (29.8, 17.6), (50.2, 9.6), (14.8, 0), (30.2, 6.4), (40.0, 17.6), (37.4, 20.8), (26.5, 17.6)]
STREAK = {8: (.99, 15), 3: (1.0, 10), 5: (.95, 10), 7: (.91, 8), 0: (.77, 24)}      # "marble_peach" under the eaves: brightness of a strip against the wall, turn
VEINED, CALM = [(3, 10), (0, 24), (5, 10), (2, 22), (7, 8), (6, 24), (10, 22), (11, 20)], [8, 1, 4, 9]
X0, X1, Y0, Y1 = -22.54, 21.64, -18.21, -1.92                  # walls of the main block
WX0, WX1, WY = -6.52, 5.66, 20.61                              # walls of the chapel wing
AX, HW, FLOOR, SPRING, DEEP = -.48, 2.178, 1.546, 8.10, 2.40    # entrance: axis, half width, floor, springing of the vault, depth
XP = -3.70                                                     # left end of the pedestal beside the entrance, where the lower base level begins
PROUD = .064                                                   # the base stands this far out from the wall
NE, SW, WG = 1.836, .903, .60                                  # lower edge of the torus on the three base levels
OUT = 1.17                                                      # the tiles end this far out from the walls, on all sides
EAVE = [(X0 - OUT, Y0 - OUT), (X1 + OUT, Y0 - OUT), (X1 + OUT, Y1 + OUT), (WX1 + OUT, Y1 + OUT), (WX1 + OUT, WY + OUT), (WX0 - OUT, WY + OUT), (WX0 - OUT, Y1 + OUT), (X0 - OUT, Y1 + OUT)]
SOFFIT, RIM, GUTTER, FIELD = 11.22, 11.335, 11.559, 11.460     # underside of the eaves, lowest edge of the tiles, foot of the standing gutter, bottom of the main slopes behind it

M0, M1, MK = np.array([-.47, -18.21, 1.716]), np.array([-.472, -17.907, 1.867]), np.array([.9847, .982, .9808])      # frame of this file -> true metres
def T(*p): """A place in true metres (x, y or x, y, z) in the frame of this file."""; k = len(p); return M0[:k] + (np.array(p, float) - M1[:k]) / MK[:k]


class Hall(Building):
    """Turns the frame of this file into true metres on the way out."""
    def campus(self, p): return super().campus(M1[:2] + (np.asarray(p, float) - M0[:2]) * MK[:2])
    def local(self, p): return T(*np.asarray(super().local(p), float).T).T if np.ndim(p) == 1 else M0[:2] + (super().local(p) - M1[:2]) / MK[:2]
    def ground(self, x, y): return M0[2] + (super().ground(x, y) - M1[2]) / MK[2]
    def to_world(self, P): p = self.campus(P[:, :2]); return np.c_[p[:, 0], M1[2] + (P[:, 2] - M0[2]) * MK[2] + self.datum, -p[:, 1]]
    def foot_ok(self, rule, why, x=None, y=None, r=3.0): super().foot_ok(rule, why, None if x is None else round(M1[0] + (x - M0[0]) * MK[0], 2), None if y is None else round(M1[1] + (y - M0[1]) * MK[1], 2), r)
    def finish(self):
        super().finish(); self.floors = [round(float(M1[2] + (f - M0[2]) * MK[2]), 3) for f in self.floors]
        for g in self.geo:                                                                                                         # the rooms behind the glass are found by its coordinates: metres along the wall and above the floor
            for i, (N, E) in enumerate(zip(g.N, g.E)):
                m = np.isin(E[:, 0], GLASS)
                if m.any(): k = np.c_[np.where(np.abs(N[:, 1]) > np.abs(N[:, 0]), MK[0], MK[1]), np.full(len(N), MK[2])]; g.T[i] = np.where(m[:, None], g.T[i] * k, g.T[i])


# ---- mouldings, (out, up); the torus is drawn from the face of the base
def drawn(*q): """A profile through measured points; a third number 1 marks those where the surface runs on smoothly."""; p = Profile(); p.p = [(float(a[0]), float(a[1])) for a in q]; p.s = [len(a) > 2 for a in q]; return p


# measured on the outlines at the corners of the building (photographs of 2017 and 2019): fillet, slanting underside, roll, a sharp groove, then a hollow that runs back to the wall
TORUS = drawn((0, 0), (.020, .006), (.020, .030), (.010, .036), (.010, .050), (.037, .0586), (.0715, .0717, 1), (.1026, .0978, 1), (.123, .133, 1), (.130, .173, 1), (.1255, .211, 1), (.113, .245, 1), (.096, .270, 1), (.074, .291), (.035, .305, 1), (.008, .322, 1), (-.014, .343, 1), (-.030, .366, 1), (-.042, .396), (-.064, .396))
SHOE = drawn((.106, -.1005), (.089, -.090, 1), (.068, -.073, 1), (.054, -.050, 1), (.047, -.028, 1), (.044, 0), (0, 0))      # under the pilasters the hollow ends farther out, flush with their plinth
PBASE = drawn((.045, 0), (.045, .095), (.0445, .108, 1), (.042, .133, 1), (.031, .155, 1), (.020, .174, 1), (.017, .190), (.026, .210, 1), (.042, .223, 1), (.066, .238, 1), (.083, .257, 1), (.092, .281, 1), (.081, .302), (.060, .310), (.037, .329, 1), (.015, .352, 1), (.005, .381, 1), (0, .410))
PCAP = Profile().by(.015).by(0, .035).by(.012).cavetto(.065, .10, 3).by(.012).by(0, .022).by(.008).by(0, .035).back()
GLASS = [MAT[m] for m in ("glass_window", "glass_dark", "glass_frosted")]
CORN = [(Profile().by(.010).torus(.046, .024, 3).by(.005), TC, None, MID), (Profile(.015, .046).cavetto(.045, .082, 3).by(.007).back(), "bronze_brown", 128, MID), (Profile(.067, .128).to(.128, .209).to(.205, .312), PA, 0, FINE), (Profile(.067, .128).to(.205, .312), PA, 110, COARSE), (Profile(.200, .289).to(.219, .312).by(-.012), TC, 60, FINE), (Profile(.205, .312).by(-.035).by(0, .013), PI, None, MID),
        (Profile(.170, .325).cavetto(.095, .115, 4).to(.287, .430).to(.305, .438).to(.305, .45).back(), TC, 60, ALL)]   # bead, dark hollow, ground of the leaf band, its bead, gap, cove up to the soffit
MEMBER = dict(reveal=PE, surround=(P.flat(.045, .006), PE, "all"))      # tan marble lines the windows and shows as a narrow member in the wall face; round the lower windows it is paler
REVEAL = dict(depth=.21, use="library", reveal=PA, surround=(P.flat(.045, .006), PA, "all"))
LOW = dict(depth=.21, use="library", reveal=PA, surround=(P.flat(.045, .006), BL, "all"))


STONE = 1.30, 1.2, .438                                       # length of the stones of torus and base course; length and height of the stones in the pattern of "marble_ashlar", which is stretched to fit


@contextmanager
def laid(b, joint, low, high, row=0, along=None):
    """The white marble that is drawn inside lies in one row of stones, with a joint at the place `joint` of the wall; low, high: what a stone covers across (height, or length over the moulding)."""
    put = b.emit; L, w, h = STONE
    def cut(P, I, N, UV, mat, tint=None, seed=None, lod=ALL, uv_done=False):
        if not isinstance(mat, str) or mat not in (TO, TR): return put(P, I, N, UV, mat, tint, seed, lod, uv_done)
        P, N, UV = np.asarray(P, float), np.asarray(N, float), np.asarray(UV, float); x = along(UV[:, 0]) if along else np.where(np.abs(N[:, 1]) >= np.abs(N[:, 0]) - 1e-6, P[:, 0], P[:, 1])
        put(P, I, N, np.c_[(x - joint) * w / L, row * h + .004 + np.clip((UV[:, 1] - low) / (high - low), 0, 1) * (h - .008)], mat, tint, seed, lod, True)
    b.emit = cut
    try: yield
    finally: del b.emit


def lay(a, h, place, turn, L, H):
    """Texture of a slab of L x H metres; a, h: places on it from its middle, along and up. place: (strip, height) in the long marbles, (column, row, 0) in "marble_etowah". turn: how much more its veins fall to the right than in the pattern, in degrees."""
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn)); e1, e2 = abs(L * c) + abs(H * s), abs(L * s) + abs(H * c)
    if len(place) == 2: k, o = min(1, 1.54 / e1), (place[0] * 1.6 + .8, place[1])
    else: k, o = min(1, 1.87 / e1, .95 / e2), (place[0] * 1.9 + .95, place[1] * .98 + .49)
    return np.c_[o[0] + (a * c - h * s) * k, o[1] + (a * s + h * c) * k]


def swap(pr): """The same moulding for surround(): height becomes the distance from the opening."""; q = Profile(); q.p = [(b, a) for a, b in pr.p]; q.s = list(pr.s); return q


def arcs(n, R):
    """Interlaced tracery: every mullion splits at the springing into two arcs that repeat the outer arch. (centre x, from, to) in degrees."""
    s = 2 * R / n
    for i in range(1, n):
        x = -R + i * s
        for c, k in ((x + R, 1), (x - R, -1)): e = np.degrees(np.arccos(-c / (2 * R))); yield (c, e, 180.0) if k > 0 else (c, 0.0, e)


def lights(p, region, lines, y, glass, k=0.0, least=2e-3, head=None):
    """Cut a glazed field along the bars and draw every piece as a pane of its own. head=(height, glass): other glass in the pieces above this height."""
    for j, g in enumerate(polygonize(unary_union([region.exterior] + lines))):
        if g.area > least and region.contains(g.representative_point()): r = np.array(g.exterior.coords)[:-1]; p.pane(r if g.exterior.is_ccw else r[::-1], y, head[1] if head and g.bounds[1] > head[0] else glass, k=k + j * 2.7)


def arc_pts(cx, cz, r, a0, a1, n): t = np.radians(np.linspace(a0, a1, n + 1)); return np.c_[cx + np.cos(t) * r, cz + np.sin(t) * r]


class Tracery(Window):
    """The arched windows of the great hall: six milky lights whose mullions interlace in the head, where the panes are clear; a hopper pane over two lights at the bottom. The casing goes back in two steps to deep bars."""
    def __init__(self, w, h, n=6, bar=.075, hopper=1.79, fine=True, **kw): self.n, self.bar, self.hopper, self.fine = n, bar, hopper, fine; super().__init__(w, h, shape="round", frame=.09, mat=PT, glass="glass_frosted", **kw)
    def _cells(self): return [], [(0, 1)]
    def fill(self, p, mat):
        super().fill(p, mat); y = self.depth; m, zs, R, f = self.mat, self.spring, self.w / 2 - self.frame / 2, .03; g = y + .08; s = 2 * R / self.n; b = self.bar; k = 7 if self.fine else 4; yb = g if self.fine else y + .028
        reg = Polygon(np.r_[[(-R, f), (R, f)], arc_pts(0, zs, R, 0, 180, 12)]); L = [LineString([(-R - 1, f), (R + 1, f)])]
        o = self.outline(0); q = _in(o, .045); n = len(o); at = lambda v, d: np.c_[v[:, 0], np.full(len(v), d), v[:, 1]]                                                           # outer step of the casing
        for i in range(n if self.fine else 0): e = [i, (i + 1) % n]; A, B, C = at(o[e], y - .045), at(q[e], y - .045), at(q[e], y); p.quad(A[0], A[1], B[1], B[0], m, lod=FINE); p.quad(B[0], B[1], C[1], C[0], m, lod=FINE)
        for i in range(1, self.n):
            x = -R + i * s; mid = self.hopper and abs(x) < .01; lo = self.hopper if mid else f; p.mbar(x, lo, x, zs, b, y + .022, g, m); L.append(LineString([(x, lo), (x, zs + 1e-4)]))
        for c, a0, a1 in arcs(self.n, R): p.marc(c, zs, R, b * .9, a0, a1, y + .024, yb, m, n=k); L.append(LineString(arc_pts(c, zs, R, a0 - (.5 if a0 else 0), a1 + (0 if a1 > 179 else .5), 4)))
        if self.hopper: p.mbar(-s, self.hopper, s, self.hopper, .08, y + .012, g, m); L.append(LineString([(-s, self.hopper), (s, self.hopper)]))
        lights(p, reg, L, g, self.glass, head=(zs - .02, "glass_window"))
        r = self.w / 2 - self.frame - .02; p.quad((-r, y, .09), (r, y, .09), (r, y, zs), (-r, y, zs), self.glass, lod=(1,)); p.pane(arc_pts(0, zs, r, 0, 180, 6), y, "glass_window", lod=(1,))
        for i in range(1, self.n): x = -R + i * s; p.quad((x - b / 2, y - .012, .09), (x + b / 2, y - .012, .09), (x + b / 2, y - .012, zs + .1), (x - b / 2, y - .012, zs + .1), m, lod=(1,))


def _in(o, w): from kit.openings import _inset; return _inset(o, w)


class Chapel(Window):
    """Round-headed chapel window: a strip of panes runs round an inner arch, two bars cross both (measured from inside, 2019)."""
    def __init__(self, w, h, **kw): super().__init__(w, h, shape="round", frame=.06, mat=PT, **kw)
    def _cells(self): return [], [(0, 1)]
    def fill(self, p, mat):
        super().fill(p, mat); y = self.depth; m, zs, R = self.mat, self.spring, self.w / 2 - .03; g = y + .045; r = .68; f = .03
        reg = Polygon(np.r_[[(-R, f), (R, f)], arc_pts(0, zs, R, 0, 180, 10)]); L = [LineString(np.r_[[(r, 0)], arc_pts(0, zs, r, 0, 180, 8), [(-r, 0)]])]
        for s in (-1, 1): p.mbar(s * r, f, s * r, zs, .07, y + .004, g, m)
        p.marc(0, zs, r, .07, 0, 180, y + .004, g, m, n=8)
        for z in (.49, 1.70): p.mbar(-R, z, R, z, .05, y + .008, g, m); L.append(LineString([(-R - 1, z), (R + 1, z)]))
        for z in (2.92, zs - .01):
            for s in (-1, 1): c = sorted((s * (r + .03), s * R)); p.mbar(c[0], z, c[1], z, .044, y + .008, g, m); L.append(LineString([(s * r, z), (s * (R + 1), z)]))
        p.mbar(0, zs + r + .03, 0, zs + R, .044, y + .008, g, m); L.append(LineString([(0, zs + r), (0, zs + R + .1)]))
        lights(p, reg, L, g, self.glass); p.pane(_in(self.outline(1), .13), y, self.glass, lod=(1,))
        for s in (-1, 1): p.quad((s * r - .04, y - .012, .07), (s * r + .04, y - .012, .07), (s * r + .04, y - .012, zs), (s * r - .04, y - .012, zs), m, lod=(1,))


class Leaves(Light):
    """Leaves side by side with uneven rims. rim: width at the sides, at the bottom, at the top."""
    def __init__(self, leaves, cols, rows, rim, muntin=.028): self.leaves, self.cols, self.rows, self.rim, self.m = leaves, cols, rows, rim, muntin
    def bars(self, w, h, c): s, a, t = self.rim; return 2 * self.leaves * h * s + w * (a + t) + self.m * (h * (self.cols - 1) * self.leaves + w * (self.rows - 1))
    def fine(self, p, x0, x1, z0, z1, y, c):
        s, a, t = self.rim; yb = y + (.012 if p.flat else .03); o = .001 if p.flat else .008; E = np.linspace(x0, x1, self.leaves + 1)
        for e0, e1 in zip(E[:-1], E[1:]):
            p.frame(e0, e1, z0, z1, (s, s, a, t), y, yb, c.mat, lod=FINE); X, Z = _cuts(e0 + s, e1 - s, self.cols), _cuts(z0 + a, z1 - t, self.rows)
            for x in X[1:-1]: p.mbar(x, Z[0], x, Z[-1], self.m, y + o, yb, c.mat)
            for z in Z[1:-1]: p.mbar(X[0], z, X[-1], z, self.m, y + o + .001, yb, c.mat)
            p.panes(X, Z, yb, c.glass)


def rim(w, h): """Outer step of the frame of the windows near the ground."""; return lambda p: p.frame(-w / 2, w / 2, 0, h, .026, REVEAL["depth"] - .020, REVEAL["depth"], PT, lod=FINE)
def tall(p): """The same, and the ledge on the transom that catches the light."""; rim(1.556, 3.40)(p); p.box(-.723, .723, .165, .22, 2.612, 2.70, PT, skip="BLR", bevel=0, lod=FINE)


cas = Casement(2, 2, 3, stile=.075, muntin=.028)
W2 = Window(1.556, 2.13, cas, frame=.055, mat=PT, **REVEAL)
W1 = Window(1.556, 2.58, cas, frame=.055, mat=PT, extra=rim(1.556, 2.58), **LOW)
WT = Window(1.556, 3.40, Leaves(2, 2, 3, (.075, .07, .045)), div_z=[2.6475], mullion=.075, lights={(0, 1): Leaves(1, 1, 1, (.075, .02, .09))}, frame=.055, mat=PT, extra=tall, **LOW)
NARROW = Window(.87, 3.40, Leaves(1, 2, 3, (.06, .07, .045)), div_z=[2.6475], mullion=.075, lights={(0, 1): Leaves(1, 2, 1, (.06, .02, .09))}, frame=.055, mat=PT, **LOW)
SLIT = Window(.616, 1.54, Fixed(1, 1, .045), frame=.055, mat=PT, **LOW)
ARCH = Tracery(2.475, 4.664, depth=.33, use="hall", segs=(16, 6, 4), **MEMBER)
ARCB = Tracery(2.475, 4.664, fine=False, depth=.33, use="hall", segs=(10, 6, 4), **MEMBER)
CHAP = Chapel(2.14, 5.226, depth=.25, use="church", segs=(10, 6, 4), **MEMBER)
BOLD = [(9, 15), (14, 22), (15, 8), (9, 16), (22, 6), (21, 16), (20, 15), (12, 5), (4, 5), (3, 8), (7, 13), (22, 21), (6, 3), (7, 22)]      # cells of 1.90 x .98 m of "marble_etowah" that are light pink here, their veins nearly along the long side


def trim(op, P, key):
    """Where the marble round a window lies in its pattern: each of its sides is a piece of its own, cut along the height of one calm strip. Also: is it the sill, which is paler?"""
    D = np.ptp(P, 0); q = np.random.default_rng([int(abs(k) * 100) for k in key]); v = q.uniform(1, 40)
    if op.shape == "round" and D[0] > 1 and D[2] > 1: x, z = P[:, 0], P[:, 2] - op.spring; R = op.w / 2; s = np.where(z > 1e-6, op.spring + R * np.arctan2(np.maximum(z, 0), x), np.where(x > 0, P[:, 2], 2 * op.spring + np.pi * R - P[:, 2])); a = P[:, 1] + np.where(P[:, 1] <= 1e-6, np.hypot(x, np.maximum(z, 0)) - R, 0)
    else: j = 2 if D[2] > D[0] else 0; s = P[:, j]; a = P[:, 1] + P[:, 2 - j]
    sill = P[:, 2].max() < 1e-3; return np.c_[(8 if sill else CALM[q.integers(0, 4)]) * 1.6 + .5 + a - a.min(), v + s - s.min()], sill


# ---------------------------------------------------------------------------------------------- carved work
class Relief:
    """Low relief as a height field in the unrolled lining: convex pieces with corners (x along the arch, y across it, height, shade, slope of the normal in x and y)."""
    def __init__(self, seed=1): self.q, self.c, self.r = [], [], np.random.default_rng(seed)
    def add(self, tris, x=None): self.q += tris; self.c += [x] * len(tris)                                                 # x: a leaf or bud stays whole and belongs to the block at x
    def fan(self, c, ring, x=None): n = len(ring); self.add([(c, ring[i], ring[(i + 1) % n]) for i in range(n)], x)
    def quad(self, a, b, c, d, x=None): self.add([(a, b, c, d)], x)
    def flat(self, pts, h, t):
        for g in getattr(pts, "geoms", [Polygon(pts) if isinstance(pts, (list, np.ndarray)) else pts]):
            R = [np.array(k.coords)[:-1] for k in (g.exterior, *g.interiors)]; V = np.vstack(R); K = [range(len(V))] if g.convex_hull.area - g.area < 1e-9 else np.asarray(earcut2(R)).reshape(-1, 3); self.add([tuple((*V[i], h, t, 0, 0) for i in k) for k in K])
    def ridge(self, path, w, h0=.006, h1=.030, t0=75, t1=175, closed=False, k=1.1, x=None):
        """A roll, rope or ribbon of width w: two slopes that meet on the line."""
        P = np.asarray(path, float); n = len(P); Q = np.roll(P, -1, 0) - P; Q /= np.maximum(np.linalg.norm(Q, axis=1), 1e-9)[:, None]; N = np.c_[-Q[:, 1], Q[:, 0]]; A = np.roll(N, 1, 0); B = N.copy()
        if not closed: A[0] = B[0]; B[-1] = A[-1]
        M = A + B; M /= np.maximum((M * M).sum(1), .8)[:, None]; L, R = P + M * w, P - M * w; U = M / np.linalg.norm(M, axis=1)[:, None] * k
        for i in range(n if closed else n - 1): j = (i + 1) % n; l0, l1, m0, m1, r0, r1 = (*L[i], h0, t0, *U[i]), (*L[j], h0, t0, *U[j]), (*P[i], h1, t1, 0, 0), (*P[j], h1, t1, 0, 0), (*R[i], h0, t0, *-U[i]), (*R[j], h0, t0, *-U[j]); self.quad(l0, l1, m1, m0, x); self.quad(m0, m1, r1, r0, x)
    def step(self, x0, x1, y0, y1, h0, h1, t0, t1): k = (h0 - h1) / max(y1 - y0, 1e-6); self.quad((x0, y0, h0, t0, 0, k), (x1, y0, h0, t0, 0, k), (x1, y1, h1, t1, 0, k), (x0, y1, h1, t1, 0, k))
    def boss(self, x, y, r, n=6, h=.034, h0=.008, turn=0.0, t=185, low=75): self.fan((x, y, h, t, 0, 0), [(x + np.cos(q) * r, y + np.sin(q) * r, h0, low, 1.4 * np.cos(q), 1.4 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, n + 1)[:-1] + turn], x)
    def leaf(self, x, y, a, l=.072, w=.046, h=.034, h0=.008, lobes=False, t=1.0):
        """A leaf folded along its rib, plain or with lobes like vine."""
        c, s = np.cos(a), np.sin(a); w = w / l / 2; k = lambda u, v, z, q, i, j: (x + (c * u - s * v) * l, y + (s * u + c * v) * l, z, 128 + (q - 128) * t, c * i - s * j, s * i + c * j)
        for e in (-1, 1):
            m, b, q = k(-.06, 0, h, 188, .1, e * .45), k(-.5, 0, h0 + .010, 100, -.7, e * .5), k(.5, 0, h0 + .006, 92, .6, e * .5); r = [k(-.34, e * w * 1.15, h0 + .006, 96, -.4, e * .9), k(-.06, e * w * .70, h0, 52, .3, e * 1.0), k(.10, e * w * 1.15, h0 + .006, 100, .2, e * .9)] if lobes else [k(-.05, e * w, h0, 72, 0, e * 1.2)]; r = [b, *r, q]; self.add([(m, r[i], r[i + 1]) for i in range(len(r) - 1)], x)
    def plate(self, pts, h, t=134, h0=.004, w=.006, shut=()):
        """A raised field with steep sides. Sides on the lines where the pattern is mirrored, and those that end in one of the points in `shut`, are left out."""
        g = Polygon(pts); r = np.array(g.exterior.coords)[:-1]; r = r if g.exterior.is_ccw else r[::-1]; n = len(r); d = np.roll(r, -1, 0) - r; N = np.c_[d[:, 1], -d[:, 0]] / np.linalg.norm(d, axis=1)[:, None]; near = lambda a, c, i, v: abs(a[i] - v) < 1e-6 and abs(c[i] - v) < 1e-6
        W = np.array([0.0 if any(near(a, c, i, v) for i, v in ((0, 0), (1, 0), (0, HALF))) or any(np.allclose((a + c) / 2, q) for q in shut) else w for a, c in zip(r, np.roll(r, -1, 0))]); q = r.copy()
        for i in range(n):
            M = np.array([N[i - 1], N[i]]); k = np.array([N[i - 1] @ r[i] - W[i - 1], N[i] @ r[i] - W[i]]); q[i] = np.linalg.solve(M, k) if abs(np.linalg.det(M)) > .05 else r[i] - N[i] * max(W[i], W[i - 1])
        self.flat(q, h, t)
        for i in range(n):
            if W[i]: j = (i + 1) % n; v = tuple(N[i] * 4); self.quad((*r[i], h0, 128, *v), (*r[j], h0, 128, *v), (*q[j], h, 128, *v), (*q[i], h, 128, *v))
    def foliage(self, region, along=0.0, size=.072, gap=.050, flowers=.28, h=.034, h0=.008, lobes=False, t=1.0):
        """Leaves, buds and fruit strewn over a region, denser than they are large, so that they grow into each other."""
        x0, y0, x1, y1 = region.bounds; g = region.buffer(-.010); r = self.r; k = 0; tone = lambda v: 128 + (v - 128) * t; [self.flat(region.simplify(.004), h0 + .001, tone(90)) for _ in range(lobes)]
        for j, y in enumerate(np.arange(y0 + gap * .45, y1, gap * .86)):
            for x in np.arange(x0 + gap * (.35 + .5 * (j % 2)), x1, gap):
                q = x + r.normal() * .006, y + r.normal() * .005; k += 1
                if not g.contains(Point(q)): continue
                z = h0 + (h - h0) * r.uniform(.85, 1.15)
                if r.random() < flowers: self.boss(*q, size * r.uniform(.36, .46), 5, z, h0, turn=r.uniform(0, 6), t=tone(185), low=tone(75))
                else: self.leaf(*q, along + r.normal() * .75 + np.pi * (k % 2), size * r.uniform(.95, 1.25), size * r.uniform(.60, .78), z, h0, lobes=lobes, t=t)
    def volute(self, x, y, r, turn=0.0, hand=1, n=7, out=1.15, h=.024): """A scroll: its line winds in to a round eye."""; a = turn + hand * np.linspace(0, out * 2 * np.pi, n); R = np.linspace(r, r * .42, n); self.ridge(np.c_[x + np.cos(a) * R, y + np.sin(a) * R], r * .50, .006, h, 112, 150, x=x); self.boss(x, y, r * .30, 4, h + .004, turn=turn, t=155, low=110)
    def cut(self, a=-9, b=9, g=0.0):
        """The piece between two joints, g = half their width."""
        out = []
        for T, x in zip(self.q, self.c):
            if x is not None and not a <= x < b: continue
            P = [np.array(c, float) for c in T]
            for lim, sg in ((a + g, 1), (b - g, -1)) if x is None else ():
                n = []
                for i, c in enumerate(P):
                    d = P[(i + 1) % len(P)]; u, v = sg * (c[0] - lim), sg * (d[0] - lim)
                    if u >= 0: n.append(c)
                    if (u > 1e-9 and v < -1e-9) or (u < -1e-9 and v > 1e-9): n.append(c + (d - c) * (u / (u - v)))
                P = n
                if len(P) < 3: break
            out += [(P[0], P[i], P[i + 1]) for i in range(1, len(P) - 1)]
        A = np.array(out, float).reshape(-1, 3, 6); e = A[:, 1, :2] - A[:, 0, :2]; f = A[:, 2, :2] - A[:, 0, :2]; z = e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]; A[z < 0] = A[z < 0][:, ::-1]; return A[abs(z) > 2e-7]


def vine(kind=0):
    """The leaf band between two clasps, read off the mean of five panels of the photograph of 2017: a broad fan whose foot rises in a flat arch, leaves over its ends, a cap in the middle, a round bud and a stalk on either side. x from its middle, z = 0 the foot of the band, which leans out by 45 degrees.
    kind 1: plain, for the far sides; 2 and 3: the short piece between the last clasp and a corner on the right or on the left, x from the corner."""
    p = Part(); mir = lambda q: [(-x, z, t) for x, z, t in q[::-1]]; Z = lambda z: ((z - 10.747) / .9808 - .0271) / .8515 - .130                    # the heights were read on an upright plane
    def piece(q, h): V = np.array([(x / .9847, Z(10 + z), t) for x, z, t in q]); m = V[:, 1].mean(); N = np.c_[np.zeros(len(V)), -np.ones(len(V)), -.62 + np.clip((V[:, 1] - m) * 14, -.5, .5)]; p.emit(np.c_[V[:, 0], -.0685 - .75 * V[:, 1] - h, V[:, 1]], earcut2([V[:, :2]]), N, V[:, :2], TC, V[:, 2], None, FINE)
    if kind > 1:
        for q in ([(-.06, .872, 150), (.045, .880, 165), (.10, .938, 170), (-.06, .925, 140)], [(-.05, .962, 130), (.125, .968, 150), (.145, 1.004, 175), (-.03, 1.006, 165)]): piece(q if kind == 2 else mir(q), .016)
        return p
    if kind: piece([(-.28, .873, 150), (0, .905, 170), (.28, .873, 150), (.15, .945, 150), (-.15, .945, 150)], .014); piece([(-.22, .968, 130), (.22, .968, 130), (.2, 1.004, 170), (-.2, 1.004, 170)], .012); return p
    half = [(.13, .902, 175), (.215, .888, 170), (.287, .870, 150), (.20, .918, 150), (.145, .942, 165), (.07, .953, 170)]; piece([(0, .905, 180), *half, *mir(half)], .018)
    for q in ([(.292, .878, 90), (.292, .925, 95), (.235, .965, 115), (.163, .945, 130), (.21, .922, 110)], [(.112, .974, 120), (.215, .968, 120), (.228, .984, 150), (.185, 1.004, 180), (.135, 1.006, 180)], [(.262, .945, 120), (.276, .950, 120), (.245, 1.004, 135), (.228, 1.002, 135)]): piece(q, .015); piece(mir(q), .015)
    piece([(-.078, .966, 130), (.078, .966, 130), (.064, .998, 185), (-.064, .998, 185)], .016); return p


# ---------------------------------------------------------------------------------------------- eaves
def modillion(fine=True):
    """Flat terracotta plate under the eave: a dark groove and a slanting moulding round its field, which runs on into the cove; y = 0 lies .31 m out of the wall, z = 0 is the soffit. In the cove hangs a small drop under a dark hood."""
    p = Part(); a, l, w, t, e = .2153, .653, .1879, .0418, .10; s = a - w; p.quad((-a, -l, -t), (-a, 0, -t), (a, 0, -t), (a, -l, -t), TC, lod=(1,)); p.quad((-w, s - l, -t), (-w, e, -t), (w, e, -t), (w, s - l, -t), TC, tint=140, lod=FINE)
    R = [(0, 0, .005), (.008, -.017, .045), (s, -t, e)] if fine else [(0, 0, .005), (s, -t, e)]
    for (d0, z0, e0), (d1, z1, e1), (m, k) in zip(R[:-1], R[1:], ((PI, 200), (TC, 45)) if fine else ((TC, 90),)):
        A, B = ([(-a + d, y, z), (-a + d, d - l, z), (a - d, d - l, z), (a - d, y, z)] for d, z, y in ((d0, z0, e0), (d1, z1, e1)))
        for i in range(3): p.quad(B[i], B[i + 1], A[i + 1], A[i], m, tint=k, lod=FINE)
    if not fine: return p
    for x in (-w + .022, w - .022): p.quad((x - .0035, -.29, -t - .002), (x - .0035, -.01, -t - .002), (x + .0035, -.01, -t - .002), (x + .0035, -.29, -t - .002), PI, tint=200, lod=FINE)
    o = np.array([0, .136, -.080]); u = np.array([0, -.60, .80]); H = [o + u * np.sin(q) * .052 + [np.cos(q) * .052, 0, 0] for q in np.linspace(0, np.pi, 5)]; p.poly(H, PI, tint=160, lod=FINE)                          # its hood, on the slope of the cove
    c = o + u * .010 + [0, -.014, -.008]; p.quad(c + [-.026, 0, -.016], c + [.026, 0, -.016], c + [.020, 0, .020], c + [-.020, 0, .020], TC, tint=190, lod=FINE)
    return p


def clasp(kind):
    """Block that grips the leaf band: its lower corners cut, its face leaning out to the top, with a flower (0) or a palmette (1) on it; 2 is the plain one of the far sides."""
    p = Part(); O = [(.085, .096, .078), (.105, .134, .112), (.168, .225, .112), (.242, .322, .112)]; V = lambda s, o, z, h: (s * h, -o, z)      # out of the wall, height above the moulding, half width
    if kind == 2:
        p.quad(V(-1, .085, .096, .1), V(1, .085, .096, .1), V(1, .242, .322, .112), V(-1, .242, .322, .112), TC, tint=100, lod=FINE)
        for s in (-1, 1): q = [V(s, .045, .096, .1), V(s, .085, .096, .1), V(s, .242, .322, .112), V(s, .17, .322, .112)]; p.poly(q[::-1] if s > 0 else q, TC, tint=60, lod=FINE)
        return p
    for (o0, z0, h0), (o1, z1, h1), t in zip(O[:-1], O[1:], ((140, 140, 150, 150), (150, 150, 110, 110), (100, 100, 60, 60))): p.quad(V(-1, o0, z0, h0), V(1, o0, z0, h0), V(1, o1, z1, h1), V(-1, o1, z1, h1), TC, tint=np.array(t), lod=FINE)
    f = lambda x, z, d=.004: (x, -np.interp(z, [q[1] for q in O], [q[0] for q in O]) - d, z)
    if kind == 0: p.tris(np.array([f(0, .190, .014), *(f(np.cos(q) * .055, .190 + np.sin(q) * .055, .003) for q in np.arange(4) * np.pi / 2 + .5)]), [(0, 1 + i, 1 + (i + 1) % 4) for i in range(4)], TC, crease=5, tint=np.array([210, 120, 165] * 4), lod=FINE)
    else: p.quad(f(-.09, .232), f(.09, .232), f(.09, .242), f(-.09, .242), PA, tint=30, lod=FINE); [p.quad(f(s * .050 - .006, .250), f(s * .050 + .006, .250), f(s * .016 + .006, .292), f(s * .016 - .006, .292), PA, tint=30, lod=FINE) for s in (-1, 1)]
    b = .045; p.quad(V(-1, b, .096, .078), V(1, b, .096, .078), V(1, .085, .096, .078), V(-1, .085, .096, .078), TC, tint=40, lod=FINE)
    for s in (-1, 1):
        F = [V(s, b, .134, .112), *[V(s, *q) for q in O[1:]], V(s, .17, .322, .112)]; p.poly(F[::-1] if s > 0 else F, TC, tint=60, lod=FINE); G = [V(s, b, .096, .078), V(s, .085, .096, .078), V(s, .105, .134, .112), V(s, b, .134, .112)]; p.poly(G[::-1] if s > 0 else G, TC, tint=50, lod=FINE)
    return p


def eaves(b, w, r):
    """Level soffit: terracotta plates and tan panels in dark metal frames; the running leaf frieze with its clasps and the cove under it. The lowest tiles stand 4 cm out over a dark board."""
    e, lip, rim, far = SOFFIT - RIM, -.024, r.rim(), dict(min_out=(0, 0, 0), tol=(0, .02, .1), closed=True); b.sweep(rim, Profile(-OUT - .01, e).to(-.043, e), PI, lod=MID, **far); b.sweep(rim, Profile(-OUT - .01, e).to(-.02, e), PA, lod=FAR, **far); b.sweep(rim, Profile(-.043, e).to(-.043, lip), BK, lod=MID, **far); b.sweep(rim, Profile(-.02, e).to(-.02, 0), BK, lod=FAR, **far)
    b.sweep(rim, Profile(-.043, lip).to(0, lip).to(0, 0), TILES, tint=150, lod=MID, **far)                                                                                                       # butt ends of the lowest tiles
    main = [f for f in w]; [w.band(10.77, q, m, sides=main, tint=t, tol=(0, .02, .1), min_out=(0, 0, .2), across=True, lod=l) for q, m, t, l in CORN]
    V = vine(), vine(1)
    runs = [((X0, Y0), 0, X1 - X0, -.043, .188, 27), ((X1, Y0), 90, Y1 - Y0, .162, .162, 10), ((X1, Y1), 180, X1 - WX1, .162, 1.45, 9), ((WX1, Y1), 90, WY - Y1, 1.45, .15, 13), ((WX1, WY), 180, WX1 - WX0, .15, .15, 7), ((WX0, WY), 270, WY - Y1, .15, 1.45, 13), ((WX0, Y1), 180, WX0 - X0, 1.45, .162, 9), ((X0, Y1), 270, Y1 - Y0, .162, .162, 10)]
    vents = {0: (7, 13, 19), 1: (2, 7), 2: (4,), 3: (5, 10), 4: (3,), 5: (4, 9), 6: (4,), 7: (3, 7)}; tone = np.random.default_rng(11); i0, i1, h = .31, 1.01, SOFFIT - .004
    for k, ((x, y), rot, L, a, c, n) in enumerate(runs):
        U = np.linspace(a, L - c, n + 1); st = U[1] - U[0]; near = k in (0, 1, 7); M, A, B = modillion(near), clasp(0 if near else 2), clasp(1 if near else 2)
        with b.at(x, y, 0, rot=rot) as p:
            panel = lambda x0, x1, o0=i0, o1=i1, mat=SF: p.quad((x0, -o1, h), (x0, -o0, h), (x1, -o0, h), (x1, -o1, h), mat, tint=int(tone.integers(0, 60)) if mat == SF else None, lod=MID)
            if a < 1: panel(-i1, a - .30, .14)
            if c > 1: panel(L - 1.15, L - i0)
            for i, u in enumerate(U):
                p.put(M, u, -.31, SOFFIT, col=False); p.put(A, u, 0, 10.77, col=False)
                if i == n: break
                p.put(B, u + st / 2, 0, 10.77, col=False); panel(u + .30, u + st - .30, mat="shadow_void" if i in vents.get(k, ()) else SF)
                for v in (u + .2056, u + .617, u + st - .617, u + st - .2056) if near else ():                                        # joints between the terracotta blocks of the cove
                    for (o0, z0), (o1, z1) in (((.173, .325), (.200, .404)), ((.200, .404), (.265, .436))): p.quad((v - .004, -o0, 10.77 + z0), (v + .004, -o0, 10.77 + z0), (v + .004, -o1, 10.77 + z1), (v - .004, -o1, 10.77 + z1), PI, lod=FINE)
                for half in (.25, .75): p.put(V[not near], u + half * st, 0, 10.900, col=False)
    for f, at, k in ((w[1], w[1].L, 2), (w[2], 0, 3), (w[2], w[2].L, 2), (w[3], 0, 3), (w[7], w[7].L, 2), (w[8], 0, 3), (w[8], w[8].L, 2)):          # leaves up to the mitre of the outer corners
        with f.on() as p: p.put(vine(k), at, 0, 10.900, col=False)
    b.note("Convocation Hall: the open vent panels in the soffit are certain on the Quad front and the north-east end; at the back only one is seen, the others repeat the rhythm.")


# ---------------------------------------------------------------------------------------------- walls
class Upright(Facade):
    """Pilaster of tall slabs. Each lies in one slab of a marble pattern, turned so that its veins run up. slabs: (foot, top, r = bold veins, b or s = soft broad streaks in pink or in tan, p = pale, corner of the slab in the pattern); lean: the veins fall to the right (-1) or to the left (1)."""
    slabs, lean = (), -1
    def build(self, l):
        put = self.b.emit; k = min(1.0, .94 / self.L)
        def cut(P, I, N, UV, mat, *q, **w):
            if mat not in (PK, OR, BL, PE): return put(P, I, N, UV, mat, *q, **w)
            z = np.asarray(P, float)[:, 2]; m = z.mean(); a, c, kind, (u, v) = next((s for s in self.slabs if m < s[1]), self.slabs[-1]); a, c = (z.min(), z.max()) if l else (a, c); t = (z - a) / (c - a); x = np.asarray(UV)[:, 0] - self.L / 2
            if kind in "bs": e = np.radians(u % 1 * 100); i, h, j = int(u), (z - (a + c) / 2) * .69, -self.lean * x * .69; return put(P, I, N, np.c_[i * 1.6 + .8 + j * np.cos(e) - h * np.sin(e), v + j * np.sin(e) + h * np.cos(e)], mat, *q, **{**w, "uv_done": True})
            put(P, I, N, np.c_[u * 1.9 + .015 + t * 1.87, v * .98 + .49 + self.lean * k * x] if kind == "r" else np.c_[u + .0005 + t * 1.999, v + .8 - x], mat, *q, **{**w, "uv_done": True})
        self.b.emit = cut
        try: super().build(l)
        finally: del self.b.emit


SOFT = [(7.52, 6.0), (3.55, 21.0), (5.52, 13.0), (6.66, 30.0), (0.66, 9.0), (2.66, 38.0)]                                          # "marble_blush": cell of 1.6 m, behind the point how far it is turned (.52 = 52 degrees); height in the pattern
BOLDS, SOFTS, PALES, FEET = cycle(BOLD), cycle(SOFT), cycle(PALE), cycle([(8, 3), (4, 17), (9, 29), (8, 11), (4, 36), (9, 8)])


def slabs(q, foot, cuts, kinds, turn=(), top=10.305, tol=0):
    """Lay the slabs of a pilaster between the joints `cuts`: r = pink with bold veins, b = pink and s = tan with soft streaks, p = pale; base and cap. kinds: one word for all sides, or one for each. turn: sides on which the veins fall to the left."""
    z = [foot, *cuts, top + 1e-3]
    for i, f in enumerate(q):
        K = kinds if isinstance(kinds, str) else kinds[i]; f.__class__ = Upright; f.slabs = [(a, c, k, next({"r": BOLDS, "b": SOFTS, "s": SOFTS, "p": PALES}[k])) for a, c, k in zip(z[:-1], z[1:], K)]; f.lines += cuts; f.lean = 1 if i in turn else -1; n = max(1, len(K) - len(K.lstrip("rbs"))); f.zone(foot, z[n], *{"b": (BL, 100), "s": (PE, 105)}.get(K[0], (OR, 236))); f.zone(z[n], top + .1, PK, 232)
    b = q.b; put = b.emit; (path, _), = q.route()
    for z0, pr, t, (u, v) in ((foot, PBASE, 150, next(FEET)), (top - .185, PCAP, 120, next(FEET))):                                      # each is one piece of stone, cut along the height of one calm strip
        b.emit = lambda P, I, N, UV, mat, tint=None, seed=None, lod=ALL, uv_done=False: put(P, I, N, np.asarray(UV)[:, ::-1] + [u * 1.6 + .5, v], mat, tint, seed, lod, True)
        try: b.sweep(path, pr.simplified(tol), PE, z=z0, tint=t, lod=MID)
        finally: del b.emit
    with laid(b, 0, 0, .3, 4): b.sweep(path, SHOE, TR, z=foot, caps=False, lod=FINE, bevel=0)
    return q


JOINTS, JSOUTH, JWING = [4.50, 6.32, 8.16, 9.99], [3.82, 5.87, 7.93, 9.99], [3.66, 5.78, 7.90, 9.975]      # joints between the slabs of the pilasters: north end, south end (photograph of 2019), chapel wing (old photograph of its end wall)


def corner(w, f, end, foot, cuts=JOINTS, kinds="rpppp", around="rrppp", out=.02, width=.895, top=10.305, flip=False, tol=0):
    """Pilaster that wraps an outer corner of the building; f is the wall whose start (0) or end (1) is the corner. around: slabs on the neighbouring wall, whose veins fall the other way."""
    L = f.L; K = [kinds, kinds, around, around] if end else [around, around, kinds, kinds]; return slabs(f.pier(*((0, width) if end == 0 else (L - width, L)), foot, top, out, wrap=(width, 0) if end == 0 else (0, width), mat=PK), foot, cuts, K, (2, 3) if bool(end) != flip else (0, 1), tol=tol)


def strip(f, u, foot, cuts=JOINTS, kinds="rpppp", width=.95, out=.02, top=10.305, turn=(), tol=.007): return slabs(f.pier(u - width / 2, u + width / 2, foot, top, out, mat=PK), foot, cuts, kinds, turn, tol=tol)


SHADE = {MAT[PA]: (128, 250), MAT[PE]: (0, 60), MAT[BL]: (20, 60)}      # tint of the narrow member in the wall face and of the reveal


class Side(Facade):
    """A wall whose windows are flat pictures on it in the far stage. The marble round them is laid piece by piece."""
    def build(self, l):
        b = self.b; put = b.put; ops = {(o["u"], o["v"]): o["op"] for o in self.ops}
        def placed(part, u, y, v, **k):
            g, h = b.geo[l], part.geo[l]; n = len(g.T); put(part, u, y, v, **k); op = ops.get((u, v)); i = 0
            if op is None or len(g.T) == n: return
            T, E = g.T[-1].copy(), g.E[-1].copy(); assert len(T) == sum(len(P) for P in h.P)
            for j, (P, e) in enumerate(zip(h.P, h.E)):
                m = slice(i, i + len(P)); i += len(P)
                if len(P) and e[0, 0] in SHADE:
                    T[m], sill = trim(op, np.asarray(P, float), (self.u0 + u, v, j))
                    E[m, 1] = 90 if sill else SHADE[e[0, 0]][int(np.ptp(np.asarray(P)[:, 1]) > .1)]
                    if sill: E[m, 0] = MAT[BL]
            g.T[-1], g.E[-1] = T, E
        b.put, self.run.thrift = placed, l == 2
        try: super().build(l)
        finally: self.run.thrift = False; del b.put


JOINT_F = (-22.56, -20.75, -18.6, -17.2, -15.6, -13.95, -12.6, -11.06, -9.9, -8.74, -6.72, -4.85, -3.5, -2.18, -.78, .13, 1.12, 2.46, 3.79, 4.72, 5.65, 6.91, 8.16, 10.0, 11.06, 12.94, 13.98, 15.85, 16.88, 18.75, 20.16, 21.62)      # joints of the frieze on the Quad front (photograph of 2017)
TONE_F = dict(enumerate((.66, .58, .57, .66, .60, .68, .70, .60, .66, .62, .58, .72, .70, .80, .66, .71, .71, .69, .66, .77, .74, .60, .59, .67, .56, .65, .56, .64, .51, .55, .64)))      # brightness of its slabs against the wall; the left third is estimated behind branches


def frieze(p, x0, x1, tone, rng):
    """One slab of the frieze: calm where it is light, with soft streaks where it is darker; they fall to the right."""
    L, H = x1 - x0 - .004, .463; X = np.array([(x0 + .002, 10.312), (x1 - .002, 10.312), (x1 - .002, 10.775), (x0 + .002, 10.775)]); a, h = (X - X.mean(0)).T; j = int(rng.integers(0, 99))
    s = 8 if tone > .77 else (7, 5)[j % 2] if tone > .70 else 0; k, turn = STREAK[s]; uv = lay(a, h, (s, rng.uniform(2, 40)), turn + rng.uniform(-3, 8), L, H)
    p.emit(np.c_[X[:, 0], np.full(4, -.004), X[:, 1]], [[0, 1, 2], [0, 2, 3]], np.broadcast_to([0, -1.0, 0], (4, 3)), uv, PE, int(np.clip(128 + 640 * (1.1 * tone / k - 1), 0, 255)), lod=FINE, uv_done=True)


def walls(b):
    w = b.walls([(X0, Y0), (XP, Y0), (X1, Y0), (X1, Y1), (WX1, Y1), (WX1, WY), (WX0, WY), (WX0, Y1), (X0, Y1)], z1=SOFFIT + .01, z0=[SW + .2, NE + .2, NE + .2, NE + .2, WG + .2, WG + .32, WG + .2, SW + .2, SW + .2], mat=CA, name="main")
    FL, FR, EN, RN, WN, WE, WS, RS, ES = w; low = (FL, RS, ES)
    for f in w: f.__class__ = Side
    for f in w: f.zone(10.30, 10.79, PE, 0); f.zone(10.79, 11.28, PE, 0)     # two thin bands: the far stage leaves them out
    for f in low: f.zone(SW + .36, 1.702, PK)
    tone = np.random.default_rng(21)
    for f in w:
        J = np.array(JOINT_F) - f.a[0] if f in (FL, FR) else np.array([0, *np.cumsum(tone.uniform(1.15, 1.7, 21))]); q = sorted({0.0, *(float(v) for v in J if .4 < v < f.L - .4), f.L})
        with f.on() as p:
            p.quad((0, -.002, 10.300), (f.L, -.002, 10.300), (f.L, -.002, 10.311), (0, -.002, 10.311), PI, lod=FINE)
            for a, c in zip(q[:-1], q[1:]): frieze(p, a, c, TONE_F.get(int(np.searchsorted(J, (a + c) / 2)) - 1, .65) if f in (FL, FR) else float(np.clip(tone.normal(.64, .075), .5, .8)), tone)
    NEU = (12.055, 14.955, 17.855); ux = lambda f, x: f.u_of(x, f.a[1]); uy = lambda f, y: f.u_of(f.a[0], y)
    # ---- the Quad front
    for x in (-18.815, -15.915, -13.015, -10.115, -5.74): FL.put(W2, ux(FL, x), 8.12)
    for x in (4.78, 9.155, *NEU): FR.put(W2, ux(FR, x), 8.12)
    for x in (-18.38, -14.47, -10.57): FL.put(ARCH, ux(FL, x), 1.716, room=11, floor=1.0)
    FL.put(W1, ux(FL, -5.74), 2.49); FR.put(W1, ux(FR, 4.78), 2.49); FR.put(W1, ux(FR, 9.155), 2.49); FR.put(WT, ux(FR, 13.53), 2.49); FR.put(WT, ux(FR, 17.905), 2.49); FR.put(SLIT, ux(FR, 6.717), 2.80)
    # ---- the two ends
    for y in (-14.14, -11.41, -8.67, -5.94): EN.put(W2, uy(EN, y), 8.12); EN.put(WT, uy(EN, y), 2.49)
    for d in (-4.083, -1.361, 1.361, 4.083): ES.put(W2, uy(ES, -10.05 + d), 8.12)
    for d in (-3.882, 0, 3.882): ES.put(ARCH, uy(ES, -10.05 + d), 1.716, room=11, floor=1.0)
    with ES.on(uy(ES, -10.05)) as p: ivy_corbel(p)
    # ---- the back, both sides of the chapel wing
    for x in (-10.58, -13.16, -15.74, -18.32): RS.put(W2, ux(RS, x), 8.12)
    for x in (-10.556, -14.427, -18.298): RS.put(ARCB, ux(RS, x), 1.716, room=11, floor=1.0)
    for x in NEU: RN.put(W2, ux(RN, x), 8.12)                                                                                       # these mirror the Quad front (photograph taken from the chapel, 2019)
    for x in (13.53, 17.905): RN.put(WT, ux(RN, x), 2.49)
    RN.put(NARROW, ux(RN, 9.93), 2.49)
    b.note("Convocation Hall: at the back, right of the chapel wing (seen from the Quad), the wall between the wing and x = 9.3 is hidden in every photograph and drawn without windows; the sill of the narrow window is a guess.")
    b.note("Convocation Hall: the white steel stair and the upper doorway at the back, seen in older photographs, are gone since the restoration of 2017-19.")
    # ---- the chapel wing
    for y in (17.72, 11.25, 6.96, 2.68): WS.put(CHAP, uy(WS, y), 3.56, room=21); WN.put(CHAP, uy(WN, y), 3.56, room=21)
    b.note("Convocation Hall: the four chapel windows on the north-east side of the wing repeat the measured ones on the south-west side.")
    # ---- pilasters
    corner(w, FL, 0, SW + .396, JSOUTH, "bbppp", "bbppp"); corner(w, FR, 1, NE + .396, kinds="spppp"); corner(w, RN, 0, NE + .396); corner(w, RS, 1, SW + .396, JSOUTH, "bbppp", "bbppp"); low = WG + .396; [corner(w, WE, e, low, JWING, "rrppp", width=.945, flip=True, tol=.007) for e in (0, 1)]
    for x in (1.935, -2.775): strip(WE, ux(WE, x), low, JWING, "rrppp", turn=(0, 1, 2))
    strip(WS, uy(WS, 15.40), low, JWING, "rrppp"); strip(WN, uy(WN, 15.40), low, JWING, "rrppp")
    # ---- downpipes: out of the soffit, back to the wall, over the torus, a bend at the foot
    for f, x, T, end in ((FL, -21.266, SW, "bend"), (FL, -8.20, SW, "bend"), (FR, 7.847, NE, "short"), (FR, 19.207, NE, "down"), (WS, .446, WG, "down"), (WN, .446, WG, "down")):
        u = ux(f, x) if f in (FL, FR) else uy(f, x); g = float(b.ground(*f.point(u, .5))); new = x in (-8.20, 7.847); q = [(.38, SOFFIT + .02), (.38, 10.885), (.056, 10.685), *[(.056, 2.46)] * new, (.056, T + .44), (.30, T + .28), (.30, T + .11), (.116, T - .035)]
        with f.on(u) as p: spout(p, q + {"bend": [(.116, g + .27), (.46, g + .12), (.48, g - .1)], "short": [(.116, 1.30), (.17, 1.13)], "down": [(.116, g - .1)]}[end], shut=end == "short", new=2.47 if new else -9.0)
    b.note("Convocation Hall: the bend at the foot of the downpipe is certain at the south end of the Quad front and repeated at the pipe left of the entrance.")
    with EN.on(uy(EN, -15.52), 2.25) as p: p.vent(.17, .16, "copper_brown")
    with FR.on(ux(FR, 20.255), 10.175) as p: [p.poly([(x + np.cos(t) * .015, -.004, z + np.sin(t) * .015) for t in np.arange(6) * np.pi / 3], "shadow_void", lod=FINE) for x, z in ((0, 0), (-.063, -.05), (.063, -.05), (.063, .05), (-.063, .05))]   # air holes drilled through a slab
    # ---- the pink course over the low base: one slab under each arch and one between two of them, cut into sunk panels (a long, a short and a long one; short, long, short)
    BR = "bronze_brown"; rows = [(SW + .36, 1.606, 0), (1.606, 1.702, -100)]                                                       # its upper rim is a shade darker than the panels
    panel = lambda p, x0, x1: [p.quad((a, -.004, c), (e, -.004, c), (e, -.004, g), (a, -.004, g), m, tint=t, lod=FINE) for a, e, c, g, m, t in ((x0, x1, 1.600, 1.612, BR, 0), (x0, x0 + .009, 1.3875, 1.600, BR, 150), (x1 - .007, x1, 1.3875, 1.600, BR, 250), (x0, x1, 1.3775, 1.3875, TO, 150))]
    for f, mid, L0, L1 in ((FL, [ux(FL, x) for x in (-18.38, -14.47, -10.57)], .95, ux(FL, XP)), (ES, [uy(ES, -10.05 + d) for d in (-3.882, 0, 3.882)], .95, ES.L - .95), (RS, [ux(RS, x) for x in (-10.556, -14.427, -18.298)], 0, RS.L - .95)):
        mid = sorted(mid); H = (mid[1] - mid[0]) / 2; c = [mid[0] - H, (mid[0] + mid[1]) / 2, (mid[1] + mid[2]) / 2, mid[2] + H]; end = f is FL                                                                                      # the last slabs of the Quad front, beside the pipe, are cut in another way
        Q = [L0, *(m + s * 1.31 for m in mid for s in (-1, 1)), *((c[3] + .755, c[3] + 2.08, c[3] + 3.40) if end else ()), L1]; Q = [q for q in Q if L0 <= q <= L1]
        R = [(m + a, m + g) for m in mid for a, g in ((-1.23, -.19), (-.125, .145), (.215, 1.23))] + [(m + a, m + g) for m in c[:3 if end else 4] for a, g in ((-.62, -.39), (-.305, .305), (.39, .62))] + [(c[3] + a, c[3] + g) for a, g in ((-.62, -.29), (-.205, .40), (.48, .70), (.83, 1.07), (1.165, 2.03), (2.16, 2.40), (2.49, 3.32)) if end]
        with f.on() as p:
            for x0, x1 in zip(Q[:-1], Q[1:]):
                k = min(1.0, 1.96 / (x1 - x0)); g = np.array(PALE[tone.integers(0, len(PALE))]) + [.02, tone.uniform(.03, 1.1)]; t = int(tone.integers(150, 215))
                for z0, z1, d in rows: X = np.array([(x0, z0), (x1, z0), (x1, z1), (x0, z1)]); p.emit(np.c_[X[:, 0], np.full(4, -.002), X[:, 1]], [[0, 1, 2], [0, 2, 3]], np.broadcast_to([0, -1.0, 0], (4, 3)), (X - [x0, SW + .36]) * [k, 1] + g, PK, t + d, lod=FINE, uv_done=True)
                if x0 > L0: p.quad((x0 - .003, -.003, rows[0][0]), (x0 + .003, -.003, rows[0][0]), (x0 + .003, -.003, rows[1][1]), (x0 - .003, -.003, rows[1][1]), BR, tint=0, lod=FINE)
            if f is not RS: [panel(p, max(x0, L0), x1) for x0, x1 in R if x1 > L0 + .15 and x1 < L1 and x0 < L1]
    return w


def spout(p, P, w=.12, t=.10, shut=False, new=-9.0):
    """Square downpipe along points (distance of its middle from the wall, height), from the top down, with mitred bends. From the bend over the torus down it is browner; below `new` it has been renewed and still shines orange."""
    P = np.asarray(P, float); d = unit(np.diff(P, axis=0)); n = np.c_[-d[:, 1], d[:, 0]]; a = np.r_[n[:1], n]; c = np.r_[n, n[-1:]]; m = (a + c) / (1 + (a * c).sum(1))[:, None] * t / 2; F, B = P + m, P - m; h = w / 2; V = lambda x, q: (x, -q[0], q[1]); out = next(i for i in range(len(d)) if d[i, 0] > .1)
    for i in range(len(P) - 1):
        f0, f1, b0, b1 = F[i], F[i + 1], B[i], B[i + 1]; k = 112 if d[i, 0] < -.1 else 128; m, k = ("terracotta_red", k + 100) if P[i, 1] <= new else (CU, k) if i >= out else (PI, k); p.quad(V(-h, f1), V(h, f1), V(h, f0), V(-h, f0), m, tint=k, lod=FINE); p.quad(V(h, f1), V(h, b1), V(h, b0), V(h, f0), m, tint=k, lod=FINE); p.quad(V(-h, b1), V(-h, f1), V(-h, f0), V(-h, b0), m, tint=k, lod=FINE)
        if max(P[i, 0], P[i + 1, 0]) > .2: p.quad(V(h, b1), V(-h, b1), V(-h, b0), V(h, b0), m, tint=k, lod=FINE)
    if shut: p.quad(V(-h, B[-1]), V(h, B[-1]), V(h, F[-1]), V(-h, F[-1]), "shadow_void", lod=FINE)
    p.box(-h, h, -.115, -.02, P[-1, 1], 10.7, PI, skip="TDB", lod=(1,))


def ivy_corbel(p):
    """Two scrolled leaf brackets over the middle arch of the south-west end (1.4 m wide, photographs of 1926 and 1958)."""
    for s in (-1, 1):
        with p.at(s * .465, 0, 0) as q:
            q.box(-.235, .235, -.20, 0, 7.46, 7.55, W, skip="B", lod=FINE); q.slab([(0, 7.46), (0, 6.45), (-.05, 6.47), (-.11, 6.62), (-.09, 6.85), (-.13, 7.15), (-.175, 7.46)], -.20, .20, W, lod=MID)
            for z, r in ((6.62, .10), (7.32, .12)):
                with q.at(0, -.145 if z > 7 else -.10, z) as t: t.put(_star(r))
    p.box(-.23, .23, -.07, 0, 6.95, 7.12, W, skip="B", lod=FINE); p.plate([(-.09, 6.45), (.09, 6.45), (.15, 6.95), (-.15, 6.95)], .06, W, lod=FINE); p.box(-.23, .23, -.12, 0, 7.30, 7.42, W, skip="B", lod=FINE)


def _star(r, n=10):
    p = Part(); t = np.linspace(0, 2 * np.pi, n + 1)[:-1]; k = np.where(np.arange(n) % 2 == 0, 1.0, .55); R = np.c_[np.cos(t) * r * k * 1.5, np.zeros(n), np.sin(t) * r * k]
    for i in range(n): p.tris(np.array([[0, -.05, 0], R[i], R[(i + 1) % n]]), [(0, 1, 2)], W, crease=5, lod=FINE)
    return p


# ---------------------------------------------------------------------------------------------- base courses
class Foot(Facade):
    """Wall of the base: its uppermost course is one row of white marble stones. v: height of that row; joint: the place of one of its joints."""
    v, joint = (0, 1), 0.0
    def build(self, l):
        with laid(self.b, self.joint, *self.v, row=2): super().build(l)


def base(b):
    o = PROUD; J = HW - .06; xl, xr, yi = AX - J, AX + J, Y0 + DEEP
    gr = lambda *q: float(min(b.ground(x, y) for x, y in q)) - .45                                                                       # each wall goes well into the drawn ground
    lo = b.walls([(WX0 - o, Y1 + o), (X0 - o, Y1 + o), (X0 - o, Y0 - o), (XP, Y0 - o), (xl, Y0 - o), (xl, yi)], z1=[SW + .3, SW + .3, SW + .3, NE + .34, NE + .34], z0=[gr((-7, 0), (-15, 0), (-22.6, 0)), gr((-23, -2), (-23, -10), (-23, -18)), gr((-22.5, -19), (-12, -19), (-4, -19)), .2, FLOOR - .1], mat=ST, tint=175, closed=False, name="base sw", shadow=False)
    hi = b.walls([(xr, yi), (xr, Y0 - o), (X1 + o, Y0 - o), (X1 + o, Y1 + o), (WX1, Y1 + o)], z1=NE + .34, z0=[FLOOR - .1, .1, gr((22.2, -18), (22.2, -10), (22.2, -2)), gr((6.5, 0), (14, 0), (21.6, 0))], mat=ST, tint=175, closed=False, name="base ne", shadow=False)
    wg = b.walls([(WX1 + o, Y1 + o), (WX1 + o, WY + o), (WX0 - o, WY + o), (WX0 - o, Y1 + o)], z1=WG + .33, mat=ST, tint=175, closed=False, name="base wing", shadow=False)
    R, B, F, V, IN = lo.sides; X = lambda x: T(x, 0)[0]; TS, CS, TN, CN = X(-9.92), X(-11.72), X(10.607), X(10.013)                              # places of a joint in the torus and in the course under it, south and north of the entrance
    for f, a, h, j in ((R, SW, .321, 0), (B, SW, .321, 0), (F, SW, .321, CS), *((f, NE, NE - FLOOR, CN) for f in (V, IN, hi.sides[0])), *((f, NE, .326, CN) for f in hi.sides[1:]), *((f, WG, .303, 0) for f in wg.sides)):
        f.__class__ = Foot; f.zone(a - h, 9, TO, 128); f.v = a - h, a; f.joint = f.u_of(j, f.a[1]) if abs(f.dir[0]) > .5 else 0.0
    z0 = T(0, 0, .855)[2]                                                                                                            # the footing shows at the north corner, under a small drip edge of the plaster, which falls with the ground along the Quad front
    for f in hi.sides[1:3]: f.zone(-9, z0, PA, 60)
    hi.band(z0, Profile().by(.018).by(0, .02).back(), ST, sides=[hi.sides[2]], tint=150, lod=FINE)
    xe, xa, y = X1 + o, X(9.95), Y0 - o; za = T(0, 0, 1.003)[2]; [b.poly([(xa, y - k, z0), (xe, y - k, z0), (xa, y - k, za)], PA, tint=60, lod=l) for k, l in ((.002, FINE), (.016, (1,)))]; G = lambda x, z, k, h: (x + (k if x == xe else 0), y - k, z + h)
    for (k0, h0), (k1, h1), t in (((0, 0), (.018, 0), 40), ((.018, 0), (.018, .02), 150), ((.018, .02), (0, .02), 200)): b.quad(G(xa, za, k0, h0), G(xe, z0, k0, h0), G(xe, z0, k1, h1), G(xa, za, k1, h1), ST, tint=t, lod=FINE)
    # ---- the torus with its groove
    arc = float(np.linalg.norm(np.diff(TORUS.ab[:-1], axis=0), axis=1).sum()); end = X(-6.08); xs = xl - end + NE - SW; line = drawn((.0768, .2890), (.0712, .2937))
    for path, z, j in (([(WX0 - o, Y1 + o), (X0 - o, Y1 + o), (X0 - o, Y0 - o), (end, Y0 - o)], SW, TS), (hi.pts, NE, TN), (wg.pts, WG, 0)):
        with laid(b, j, 0, arc): b.sweep(path, TORUS, TR, z=z, tol=(0, .02, .2))
        b.sweep(path, line, PA, z=z, tint=20, caps=False, lod=FINE, bevel=0); b.sweep(path, Profile(.0015, -.020).to(.0015, -.001), "walk_concrete", z=z, tint=60, caps=False, lod=FINE, bevel=0)          # its groove, and the dark edge that shade and dirt leave under it
    with laid(b, TN, 0, arc): b.sweep([(xl, Y0 - o), (xl, yi)], TORUS, TR, z=NE, cut=((1, 1, 0), None), tol=(0, .02, .2))
    with laid(b, 0, 0, arc, along=lambda u: u - xs): b.surround([(xl, NE), (XP, NE), (XP, SW), (end, SW)], swap(TORUS), TR, y=Y0 - o, lod=ALL, cut=((1, 1, 0), None), tol=(0, .02, .2))         # left of the arch the torus steps down to the lower level
    b.surround([(xl, NE), (XP, NE), (XP, SW), (end, SW)], swap(line), PA, y=Y0 - o, lod=FINE, tint=20, caps=False, bevel=0)
    N = hi.sides[2]; E = wg.sides[1]                                                                                                 # grille, window and tap at the north-east end, back door under the arcade of Cannon Chapel
    N.put(Window(1.45, .40, Louver(.13, PT, .07), frame=.04, mat=PT, depth=.05, lod2=False), N.u_of(X1 + o, -14.62), .50); N.put(Window(1.42, .46, Fixed(1, 1, .04), div_x=[.05], lights={(1, 0): Solid("paint_cream", .06)}, frame=.05, mat=PT, depth=.28, lod2=False, use="office"), N.u_of(X1 + o, -12.12), .46)
    with N.on(N.u_of(X1 + o, -13.2), 1.08) as p: p.hose_bib()
    d = Door(1.90, 2.325, leaves=2, leaf=Leaf("gg", (.54,), stile=.11, kick=.2), transom=.17, transom_cols=1, frame=.055, mat="paint_cream", depth=.055, reveal=ST, use="lobby"); u = E.u_of(-1.27, WY + o); E.put(d, u, -2.053)
    with E.on(u, -2.053) as p: p.quad((-.02, .087, .06), (.02, .087, .06), (.02, .087, 2.1), (-.02, .087, 2.1), "shadow_void", lod=FINE)                       # behind the gap between the leaves
    b.foot_ok(12, "the arcade of Cannon Chapel with its brick floor lies in front of this door", x=-1.27, y=WY, r=3); b.foot_ok(11, "the floor of Cannon Chapel meets this threshold", x=-1.27, y=WY, r=3); b.foot_ok(4, "photo news19: grille and window just above the bed", x=X1, y=-13.4, r=3)
    b.note("Convocation Hall: the back door in the end wall of the chapel wing is placed from one photograph of Cannon Chapel, to about 10 cm.")
    # ---- sunk panels in the stucco foot of the south-west end
    for a, c in ((-1.99, -4.625), (-5.17, -6.725), (-7.275, -8.52), (-9.10, -10.63), (-11.18, -12.40), (-12.94, -14.49), (-15.15, -17.78)): B.put(Panel(a - c, 1.17, ST, .035), B.u_of(X0 - o, (a + c) / 2), -1.205)
    R.put(Panel(2.43, 1.17, ST, .035), R.u_of(-21.02, Y1), -1.205)
    b.note("Convocation Hall: the sunk panels in the foot of the south-west end are measured on photographs of 1926 and 1958; how much of them the ground covers today is not known.")
    return lo, hi, wg


# ---------------------------------------------------------------------------------------------- entrance
class Porch(Void):
    """The arch of the entrance porch; only its first marble strip is lined by the kit, the rest is drawn as relief."""
    first = .465
    def _build(self, p, mat): d = self.depth; self.depth = self.first; super()._build(p, mat); self.depth = d
    def _rim(self, p, o, d, rv, l, foot, *k):
        if l != (0,): super()._rim(p, o, d, rv, l, W, *k)                # up close porch() lays the slabs one by one


class Screen(Window):
    """The metal screen at the back of the porch: border of narrow panes with star-shaped ornaments round an arched field of five interlaced lights, double door."""
    def __init__(self): super().__init__(2 * HW, 10.28 - FLOOR, shape="round", frame=.116, mat=PT, depth=.05, use="lobby", segs=(28, 12, 6), reveal=PE)
    def _cells(self): return [], [(0, 1)]
    foot = False
    def fill(self, p, mat):
        z = lambda v: v - FLOOR; m = self.mat; y, g = 0.0, .05; S = z(SPRING); R1, RB, Ri = HW - .058, 1.4375, 1.79; G = self.glass
        self.depth, d = y, self.depth; super().fill(p, mat); self.depth = d
        bar = lambda x0, z0, x1, z1, w, dy=.006, dk=None: p.mbar(x0, z0, x1, z1, w, y + dy, g if dk is None else dk, m)
        # ---- border strip
        for s in (-1, 1):
            bar(s * RB, 0, s * RB, S, .12, .001); a, c = sorted((s * (RB + .06), s * (HW - .10))); mid = s * Ri; p.quad((a, y + .012, 0), (c, y + .012, 0), (c, y + .012, z(2.25)), (a, y + .012, z(2.25)), W, lod=MID); bar(a, z(2.285), c, z(2.285), .10)
            cuts = [2.335]
            for zc in (3.74, 5.17, 6.60):
                for e in (-1, 1): bar(a, z(zc) + e * .1625, c, z(zc) + e * .1625, .05)
                self._star(p, lambda u, v, zc=zc: (mid + u * (c - a) / 2, z(zc) + v * .1375), y + .012, g, m, (-1, 1)); cuts += [zc - .1625, zc + .1625]
            bar(a, z(8.08), c, z(8.08), .10); bar(a, z(8.29), c, z(8.29), .05); bar(a, z(7.87), c, z(7.87), .05); self._star(p, lambda u, v: (mid + u * (c - a) / 2, z(8.13) + v * .135), y + .012, g, m, (1,)); self._star(p, lambda u, v: (mid + u * (c - a) / 2, z(8.03) + v * .135), y + .012, g, m, (-1,))
            bar(a, z(2.485), c, z(2.485), .05); self._star(p, lambda u, v: (mid + u * (c - a) / 2, z(2.335) + v * .125), y + .012, g, m, (1,)); cuts += [7.87]; cuts[0] = 2.485
            for lo, hi in zip(cuts[0::2], cuts[1::2]): bar(mid, z(lo) + .025, mid, z(hi) - .025, .055, .010); p.panes((a, mid, c), (z(lo), z(hi)), g, G)
            for lo, hi in ((2.335, 2.485), (3.5775, 3.9025), (5.0075, 5.3325), (6.4375, 6.7625), (7.87, 8.29)): p.panes((a, c), (z(lo), z(hi)), g, G)
        p.marc(0, S, RB, .12, 0, 180, y + .001, g, m, n=24); K = [(5.5, 39.6), (51.4, 84.0), (96.0, 128.6), (140.4, 174.5)]; ri, ro = RB + .06, R1 - .058
        for t0, t1 in K: p.marc(0, S, Ri, .055, t0, t1, y + .010, g, m, n=8); [p.pane(sector(0, S, q0, q1, t0, t1, 6), g, G, k=t0 + q0) for q0, q1 in ((ri, Ri), (Ri, ro))]
        ray = lambda t, w: bar(np.cos(np.radians(t)) * ri, S + np.sin(np.radians(t)) * ri, np.cos(np.radians(t)) * (ro + .02), S + np.sin(np.radians(t)) * (ro + .02), w)
        for t in (39.6, 51.4, 128.6, 140.4, 84.0, 96.0): ray(t, .05)
        ray(90, .10)
        polar = lambda t0, t1: (lambda u, v: ((ri + ro) / 2 * np.cos(np.radians((t0 + t1) / 2 + v * (t1 - t0) / 2 * .85)) + u * (ro - ri) / 2 * np.cos(np.radians((t0 + t1) / 2 + v * (t1 - t0) / 2 * .85)), S + ((ri + ro) / 2 + u * (ro - ri) / 2) * np.sin(np.radians((t0 + t1) / 2 + v * (t1 - t0) / 2 * .85))))
        for t0, t1 in ((39.6, 51.4), (128.6, 140.4)): self._star(p, polar(t0, t1), y + .012, g, m, (-1, 1)); p.pane(sector(0, S, ri, ro, t0, t1, 3), g, G, k=t0)
        for t0, t1, e in ((84.0, 90, -1), (90, 96, 1)):
            q = (lambda t0, t1, e: (lambda u, v: (((ri + ro) / 2 + u * (ro - ri) / 2) * np.cos(np.radians(90 + v * 5.2)), S + ((ri + ro) / 2 + u * (ro - ri) / 2) * np.sin(np.radians(90 + v * 5.2)))))(t0, t1, e); self._star(p, q, y + .012, g, m, (e,)); p.pane(sector(0, S, ri, ro, t0, t1, 2), g, G, k=t0)
        # ---- field: interlaced lights, solid band, transom, door
        f = z(5.168); w5 = RB - .06; reg = Polygon(np.r_[[(-w5, f), (w5, f)], arc_pts(0, S, w5, 0, 180, 14)]); L = []
        for x in (-.8625, -.2875, .2875, .8625): bar(x, f, x, S, .06, .008); L.append(LineString([(x, f - .1), (x, S + 1e-4)]))
        for c, a0, a1 in arcs(5, RB): p.marc(c, S, RB, .055, a0, a1, y + .010, g, m, n=9); L.append(LineString(arc_pts(c, S, RB, a0, a1, 5)))
        lights(p, reg, L, g, G, 5.0)
        p.quad((-w5, y + .006, z(4.642)), (w5, y + .006, z(4.642)), (w5, y + .006, f), (-w5, y + .006, f), m, lod=MID); p.quad((-w5, g + .002, z(4.642)), (w5, g + .002, z(4.642)), (w5, y + .006, z(4.642)), (-w5, y + .006, z(4.642)), m, lod=FINE); p.quad((-.012, g - .004, .01), (.012, g - .004, .01), (.012, g - .004, z(4.03)), (-.012, g - .004, z(4.03)), BK, lod=FINE); p.box(-w5 + .06, w5 - .06, y - .025, y + .006, z(4.75), z(5.06), m, skip="B", lod=FINE); p.box(-w5, w5, y - .02, y + .006, z(5.13), z(5.168), m, skip="B", lod=FINE)
        bar(-w5, z(4.088), w5, z(4.088), .136, .003)
        X = [-w5, -.95, -.81, -.313, -.262, .262, .313, .81, .95, w5]
        for x, w in ((-.88, .14), (-.2875, .05), (.2875, .05), (.88, .14)): bar(x, z(4.156), x, z(4.642), w, .004)
        for i in range(0, 10, 2): p.panes(X[i:i + 2], (z(4.156), z(4.642)), g, G)
        for s in (-1, 1):
            a, c = sorted((s * .95, s * w5)); p.panes((a, c), (z(1.867), z(4.02)), g, G); p.quad((a, y + .012, 0), (c, y + .012, 0), (c, y + .012, z(1.867)), (a, y + .012, z(1.867)), m, lod=FINE); bar(s * .895, 0, s * .895, z(4.02), .11, .003)
            x0, x1 = sorted((s * .004, s * .84)); yd = y + .012; p.frame(x0, x1, .012, z(4.02), (.15 if s < 0 else .14, .14 if s < 0 else .15, .24, .13), yd, g, m, lod=FINE); xa, xb = x0 + (.15 if s < 0 else .14), x1 - (.14 if s < 0 else .15); p.mbar(xa, z(2.52), xb, z(2.52), .22, yd, g, m); p.panes((xa, xb), (z(2.63), z(3.89)), g, G); p.panes((xa, xb), (z(1.77), z(2.41)), g, G)
            hx = s * .075; p.pipe([(hx, yd, z(2.32)), (hx, yd - .06, z(2.32)), (hx, yd - .06, z(2.60)), (hx, yd, z(2.60))], .014, DK, n=(6,), caps=False, lod=FINE); p.disc(hx, yd, z(2.72), .02, .008, "aluminium", 8)
            for q in (.2, 1.2, 2.2): p.box(s * .84 - .011, s * .84 + .011, yd - .02, yd, q, q + .1, "aluminium", skip="B", lod=FINE)
        p.box(-.86, .86, -.05, .05, 0, .014, "bronze_dark", skip="BD", lod=FINE); p.mark("door", 0, 0, 0, w=1.68, button=True, reader=True, glass=True, h=2.49)
        # ---- from afar
        o = [(-w5, f), (w5, f)] + arc_pts(0, S, w5, 0, 180, 10).tolist(); p.pane(o, y - .004, G, lod=(1,))
        for i in (0, 2, 4, 6, 8): p.quad((X[i], y - .004, z(4.156)), (X[i + 1], y - .004, z(4.156)), (X[i + 1], y - .004, z(4.642)), (X[i], y - .004, z(4.642)), G, lod=(1,))
        for s in (-1, 1):
            for x0, x1, z0, z1 in ((.95, w5, 1.867, 4.02), (.16, .69, 1.78, 3.89), (1.51, 2.05, 2.5, 7.9)): a, c = sorted((s * x0, s * x1)); p.quad((a, y - .004, z(z0)), (c, y - .004, z(z0)), (c, y - .004, z(z1)), (a, y - .004, z(z1)), G, lod=(1,))
        p.pane(sector(0, S, ri, ro, 6, 174, 10), y - .004, G, lod=(1,))

    def _star(self, p, at, y, yb, m, halves):
        """Four quarter arcs from the corners of a box leave a star-shaped light; `halves` picks the upper (1) or lower (-1) pair."""
        t = np.linspace(0, np.pi / 2, 6); w = .10
        for e in halves:
            for s in (-1, 1):
                c0 = np.array([at(s * (1 - np.cos(q) * 1.0), e * (1 - np.sin(q) * 1.0)) if True else 0 for q in t]); c0 = np.array([at(s * (1 - np.cos(q)), e * (np.sin(q) * -1 + 1)) for q in t]); d = np.gradient(c0, axis=0); n = np.c_[-d[:, 1], d[:, 0]]; n /= np.linalg.norm(n, axis=1)[:, None]; A, B = c0 - n * .016, c0 + n * .016
                G = np.stack([np.c_[A[:, 0], np.full(6, y), A[:, 1]], np.c_[B[:, 0], np.full(6, y), B[:, 1]]], 1); u = np.cross(G[1, 0] - G[0, 0], G[0, 1] - G[0, 0]); p.grid(G if u[1] < 0 else G[::-1], m, lod=FINE)


class Lining:
    """Inner surface of the porch unrolled: s = arc length from the floor level zero (z on the jambs, then along the vault), d = depth from the wall face."""
    def __init__(self, p, side): self.p, self.side = p, side
    def at(self, s, d, h=0.0):
        s, d = np.asarray(s, float), np.asarray(d, float); a = np.maximum(s - SPRING, 0) / HW; r = HW - h
        x, z = np.where(s <= SPRING, r, np.cos(a) * r), np.where(s <= SPRING, s, SPRING + np.sin(a) * r); n = np.stack([-np.where(s <= SPRING, 1.0, np.cos(a)) * self.side, np.zeros_like(a), -np.where(s <= SPRING, 0.0, np.sin(a))], -1)
        return np.stack([AX + x * self.side, Y0 + d, z], -1), n
    def _cut(self, g, step):
        x0, y0, x1, y1 = g.bounds
        if x1 <= SPRING + 1e-6: return [g]
        c = [x0] + [q for q in np.arange(SPRING, x1 + step, step) if x0 + 1e-6 < q < x1 - 1e-6] + [x1]; out = []
        for a, e in zip(c[:-1], c[1:]): q = g.intersection(box(a, y0 - 1, e, y1 + 1)); out += [k for k in getattr(q, "geoms", [q]) if k.geom_type == "Polygon" and k.area > 1e-7]
        return out
    def skin(self, g, h, mat, lod=FINE, step=.19, tint=None, uv=None):
        """A flat field of the relief: polygon in (s, d) standing h proud. uv: its texture, as a function of s and d."""
        for k in getattr(g, "geoms", [g]):
            for q in self._cut(k, step):
                r = [np.array(q.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in q.interiors]; r[0] = r[0] if q.exterior.is_ccw else r[0][::-1]; V = np.vstack(r); I = np.asarray(earcut2(r)).reshape(-1, 3); X, N = self.at(V[:, 0], V[:, 1], h)
                t = I[0]; u = np.cross(X[t[1]] - X[t[0]], X[t[2]] - X[t[0]]); I = I if u @ N[t[0]] > 0 else I[:, ::-1]; self.p.emit(X, I, N, V[:, [1, 0]] if uv is None else uv(V[:, 0], V[:, 1]), mat, tint, None, lod, uv is not None)
    def slabs(self, joints, d0, d1, kinds, seed, mat):
        """A strip of marble slabs between the heights `joints`. kinds: r = with bold veins, p = plain, a figure = this strip of the pattern `mat`; the number behind it: tint."""
        q = np.random.default_rng(seed)
        for i, (a, c, k) in enumerate(zip(joints[:-1], joints[1:], kinds)):
            L, H, j = c - a, d1 - d0, int(q.integers(0, 99)); v = q.uniform(2, 40); place, turn, m = ((*BOLD[j % len(BOLD)], 0), q.uniform(12, 24), OR) if k[0] == "r" else ((8, v), 12, PA) if k[0] == "p" else ((int(k[0]), v), STREAK.get(int(k[0]), (0, 8))[1] + q.uniform(-2, 8), mat)
            self.skin(box(a, d0, c, d1), 0, m, FINE, .33, int(k[1:]), lambda s, d: lay(s - (a + c) / 2, (d0 + d1) / 2 - d, place, turn, L, H))
            if i: self.skin(box(a - .0016, d0, a + .0016, d1), .0012, PI, FINE, tint=60)
    def edge(self, g, h0, h1, mat, lod=FINE, step=.19, sunk=False):
        """Sides of a raised (h1 > h0) or sunk field."""
        for k in getattr(g, "geoms", [g]):
            for ring in [k.exterior] + list(k.interiors):
                r = np.array(ring.coords)
                for a, c in zip(r[:-1], r[1:]):
                    n = max(1, int(np.ceil(abs(c[0] - a[0]) / step))) if max(a[0], c[0]) > SPRING + .01 else 1; t = np.linspace(0, 1, n + 1)[:, None]; q = a + (c - a) * t; A, N = self.at(q[:, 0], q[:, 1], h0); B, _ = self.at(q[:, 0], q[:, 1], h1)
                    mid = (a + c) / 2; d = np.array([c[1] - a[1], a[0] - c[0]]) * 1e-3 / max(np.linalg.norm(c - a), 1e-9); inside = k.contains(Point(mid + d)); G = np.stack([A, B], 1); f = np.cross(G[1, 0] - G[0, 0], G[0, 1] - G[0, 0]); o3, _ = self.at(*(mid + d * 100), h0); m3, _ = self.at(*mid, h0); want = (o3 - m3) * (-1 if inside != sunk else 1)
                    self.p.grid(G if f @ want > 0 else G[::-1], mat, lod=lod)
    def raised(self, g, h, mat, h0=0.0, lod=FINE): self.skin(g, h, mat, lod); self.edge(g, h0, h, mat, lod)


def stadium(s, d, a, r, n=6): """Oblong with round ends, along s."""; return LineString([(s - a, d), (s + a, d)]).buffer(r, n)


SH, DARK = PA, 1000                                                  # shadow lines of the relief; a tone from DARK on puts a piece into them
BLOCK, HALF, MID_D, OVAL = 1.9775 / 8, .98875, 1.275, (.37, .235)     # length of a terracotta block, half a period of the pattern, middle of the band, half length and radius of the ovals


def border(g, eyes):
    """The mouldings along both edges of the band, one block long: rope, slot, cove, two ribbons that cross four times, plain edge."""
    q = Relief(); a = BLOCK / 2 - g; n = 4; u = 2 * a / n; q.ridge([(-a, .5822), (a, .5822)], .0336, .002, .024, 122, 150); q.quad((-a, .5985, .002, DARK, 0, 0), (a, .5985, .002, DARK, 0, 0), (a, .6045, .002, DARK, 0, 0), (-a, .6045, .002, DARK, 0, 0)); q.step(-a, a, .6045, .640, .002, .018, 124, 138); q.quad((-a, .640, .018, 120, 0, 3), (a, .640, .018, 120, 0, 3), (a, .6405, .010, 100, 0, 3), (-a, .6405, .010, 100, 0, 3)); q.flat(box(-a, .640, a, .764), .010, 112); q.step(-a, a, .764, .772, .010, .022, 128, 134); q.flat(box(-a, .772, a, .81), .022, 138)
    for i in range(n):
        x = -a + i * u; [q.ridge([(x + b * u, .646), (x + (1 - b) * u, .758)], .017, .010, .026, 122, 148) for b in (0, 1)]
        if eyes: q.boss(x + u / 2, .702, .013, 4, .034, .016, t=165, low=118)
    return q.cut(), q.cut(0)


def pattern(seed=1, window=False, foot=False, near=False, high=False):
    """A quarter of the pattern of the porch, read off two unrolled photographs: from the middle of a cross (x = 0) to the middle of an oval (x = HALF), from the axis of the band outwards.
    Plain plates with sharp edges stand 2 to 5 cm proud; leaves, buds and ropes fill the lower ground between them."""
    q = Relief(seed); C, (a, r) = HALF, OVAL; e = C - a; lim = box(0, 0, .33 if foot else 9, 1); some = dict(size=.070, gap=.052, lobes=True) if near else dict(size=.140, gap=.112) if high else dict(size=.112, gap=.086) if window else dict(size=.090, gap=.068)
    def leaves(region, along=0.0, h0=.007, **k):
        for g in getattr(region.intersection(lim), "geoms", [region.intersection(lim)]):
            if g.area > 1e-4: q.foliage(g, along, **{**some, **k}, h=h0 + .019, h0=h0, t=.45)
    arc = lambda R, t0=180, t1=90, n=6 if near else 5: [(e + np.cos(t) * R, np.sin(t) * R) for t in np.radians(np.linspace(t0, t1, n + 1))]
    rope = lambda P, w=.010, h0=.006, h1=.022, x=None, **k: q.ridge(P, w, h0, h1, 118, 152, x=x, **k)
    ground = box(0, 0, .62 if foot else C, .5685); q.flat(ground.difference(stadium(C, 0, a, r - .007)) if window else ground, .004, 104)
    # ---- the cross with its ropes, the leaf bar over its arm, the scrolls beside it
    q.plate([(0, 0), (.110, 0), (.110, .213), (0, .213)], .032); q.plate([(.104, 0), (.203, 0), (.203, .110), (.104, .110)], .020, 128, shut=[(.104, .055)]); rope([(0, .232), (.112, .232)]); rope([(.116, .124), (.230, .124)], h1=.026)
    q.plate([(0, .262), (.290, .262), (.290, .418), (0, .418)], .036, 124); rope([(0, .404), (.277, .404), (.277, .268)], .009, .036, .050); leaves(box(0, .266, .264, .390), h0=.036); leaves(Polygon([(.122, .140), (.330, .140), (.385, .190), (.345, .250), (.122, .250)]), .3)
    for y, k in ((.026, 1), (.092, -1)): q.volute(.262, y, .036, 1.2 * k, k, 8 if near else 5)
    # ---- plain field round the bar
    q.plate([(0, .430), (.306, .430), (.306, .338), (.385, .326), (.462, .362), (.462, .552), (0, .552)], .028)
    if foot:                                                                                                                       # the frame turns and runs into two scrolls that sweep down to the shelf
        rope([(.490, .582), (.490, .175)], .016, .006, .026); q.volute(.362, .105, .046, 2.8, -1, 9, 1.2, .034); q.ridge([(.318, .085), (.345, .032), (.395, .016), (.450, .038), (.498, .090), (.550, .180), (.592, .285), (.612, .400)], .024, .006, .046, 118, 160); q.plate([(.505, .30), (.545, .30), (.575, .40), (.590, .552), (.505, .552)], .012, 128); q.flat([(.47, 0), (.52, .075), (.575, .19), (.605, .30), (.618, .40), (.618, 0)], .007, 40); return q
    # ---- the oval: bead round its edge, garland, medallion between two plates, a sprig in a rope frame
    if not window: q.plate([*arc(r - .007), (C, r - .007), (C, 0)], .036, 136)
    q.ridge([*arc(r + .020), (C, r + .020)], .014, .006, .026, 118, 155); leaves(Polygon([*arc(r + .037, 165, 90), (C, r + .037), (C, .366), (.62, .366), (.60, .350), (.47, .350), (.40, .318), (.36, .24)]).buffer(0)); rope([(.628, .385), (C, .385)], .009)
    q.ridge([(C + np.cos(t) * .107, .475 + np.sin(t) * .107) for t in np.radians(np.linspace(90, 270, 9 if near else 7))], .018, .006, .042, 116, 158, x=C - .01); [q.leaf(C + np.cos(t) * .044, .475 + np.sin(t) * .044, t, .078, .050, .034, t=.5) for t in np.radians((108, 180, 252))]; q.boss(C - .001, .475, .019, 6, .042, t=165, low=110)
    q.plate([(.634, .402), (.858, .402), (.858, .552), (.634, .552)], .030)
    for x, y in ((.489, .372), (.597, .352)): rope([(x, y), (x, .560)], .011, x=x)
    leaves(box(.500, .375, .586, .562), 1.57, **(dict(size=.085, gap=.066) if high else dict(size=.066, gap=.050))); return q


class Lined:
    """Lays the blocks of the pattern on one side of the porch, each one flat, as the real ones are. Light comes from the front and a little from above: sides turned to it are lighter, the steep ones in the lee get the darker clay of a shadow line."""
    LIGHT = unit(np.array([0, -1.0, .35]))
    def __init__(self, lining): self.l, self.P, self.D = lining, [], []
    def block(self, A, k, mx, my, x0, shade):
        s = SPRING + HW * np.pi / 2 - k * BLOCK; O, n = self.l.at(s, MID_D); t = self.l.at(s + 1e-3, 0)[0] - self.l.at(s - 1e-3, 0)[0]; F = np.stack([-mx * t / np.linalg.norm(t), [0, my, 0], n]); B = A.copy(); B[..., 0] -= x0
        if np.linalg.det(F) < 0: B = B[:, ::-1]
        N = np.concatenate([B[..., 4:6], np.ones(B.shape[:2] + (1,))], -1) @ F; N /= np.linalg.norm(N, axis=-1, keepdims=True); d = N @ self.LIGHT; deep = B[..., 3].max(1) >= DARK; lee = deep | ((np.abs(B[..., 4:6]).sum(-1).mean(1) > 2) & (d.mean(1) < -.2)); T = np.clip(B[..., 3] + shade + 62 * (d - n @ self.LIGHT), 0, 255); T[lee] = np.where(deep[lee], 0, 40)[:, None]
        q = O + B[..., :3] @ F, N, np.stack([MID_D + my * B[..., 1], s - mx * B[..., 0]], -1), T[..., None]
        for to, m in ((self.P, ~lee), (self.D, lee)): to.append([a[m] for a in q])
    def done(self, p, mat, dark):
        for L, m in ((self.P, mat), (self.D, dark)): P, N, T, S = (np.concatenate([q[i] for q in L]).reshape(-1, c) for i, c in enumerate((3, 3, 2, 1))); p.emit(P, np.arange(len(P)).reshape(-1, 3), N, T, m, S[:, 0], None, FINE)


def relief(p, L, hole):
    """The terracotta of one side, from the crown down to the foot; the third oval from below is a real window."""
    J = [-1, BLOCK / 2, *(BLOCK * (i + .5) for i in range(1, 4)), 9]; out = Lined(L); tone = np.random.default_rng(4).normal(34, 8, 40); kinds = [pattern(3), pattern(8), pattern(5, True), pattern(6, True), pattern(9, foot=True, near=True), pattern(13, near=True), pattern(18, near=True), pattern(21, high=True), pattern(23, high=True)]; rows = {}
    for k in range(35):
        m = k % 8; i = min(m, 8 - m); mx = 1 if m <= 4 else -1; g = .0024 if k < 14 else .0017; n = k > 24; rows.setdefault((g, n), border(g, n))
        for my in (-1, 1):
            v = (4 if k == 34 else 2 if 10 <= k <= 14 else 5 if k > 27 else 7 if k < 10 else 0) + (my > 0 and k < 34); A = rows.setdefault((v, i, g), kinds[v].cut(J[i], J[i + 1], g)); out.block(A, k, mx, my, i * BLOCK, tone[k])
            if m in (0, 4) and k: out.block(A, k, -mx, my, i * BLOCK, tone[k])
            out.block(rows[g, n][k == 0], k, 1, my, 0, tone[k])
        if k < 34: s = SPRING + HW * np.pi / 2 - (k + .5) * BLOCK; L.skin(box(s - .005, MID_D - .81, s + .005, MID_D + .81).difference(hole), .0015, SH, FINE, tint=90)
    out.done(p, TC, SH)


def eye(L):
    """The oval window: a splay in three steps, two narrow lights between carved heads."""
    E = SPRING + HW * np.pi / 2 - 12 * BLOCK; a, r = OVAL; o = lambda k: stadium(E, MID_D, a, r - k); R = [o(k) for k in (.006, .036, .068)]; Y = (0.0, -.09, -.17, -.235)
    for i, h in enumerate(R): L.edge(h, .006 if i == 0 else Y[i], Y[i + 1], TC, sunk=True); L.skin(h.difference(R[i + 1]), Y[i + 1], TC, tint=(120, 100)[i]) if i < 2 else None
    c = E - .115; lights = [box(c - .30, MID_D + s * .078 - .064, c + .30, MID_D + s * .078 + .064) for s in (-1, 1)] + [Polygon([(c + .36, MID_D + s * .016), (c + .47, MID_D + s * .016), (c + .36, MID_D + s * .105)]) for s in (-1, 1)] + [Polygon([(c - .36, MID_D - .06), (c - .43, MID_D), (c - .36, MID_D + .06)])]; lights = [q.intersection(R[2].buffer(-.012)) for q in lights]
    L.skin(R[2].difference(unary_union(lights)), Y[3], TC, tint=110); [L.edge(q, Y[3], Y[3] - .03, TC, sunk=True) for q in lights]; L.skin(R[2], Y[3] - .03, "glass_dark")


def porch(b, w):
    """Vaulted porch, 2.4 m deep: pink marble, a broad band of terracotta strapwork with an oval window on each side, the glazed screen at its back."""
    FR = w[1]; u = FR.u_of(AX, Y0); op = Porch(2 * HW, 10.28 - FLOOR, shape="round", depth=DEEP, reveal=PA, segs=(28, 12, 6), surround=(P.flat(.02, .004), PE)); n = FR.recess(op, u, FLOOR); n.zone(0, 12, PE); n.put(SC, n.L / 2, FLOOR)
    top = SPRING + HW * np.pi / 2; d0, d1, foot = .465, 2.085, top - 34.5 * BLOCK; oval = stadium(top - 12 * BLOCK, MID_D, *OVAL)
    with b.at() as p:
        for side in (-1, 1):
            L = Lining(p, side); half = box(foot, d0, top, d1)
            # ---- marble strips, plain block and moulding under the band
            L.slabs((2.2, 3.67, 5.13, 6.57, 8.08, 8.70, 9.97, 10.57, top), 0, d0, ("3200", "8220", "7210", "560", "r60", "760", "040", "00"), 5 + side, PE); L.slabs((2.2, 3.67, 5.13, 6.58, 8.05, 9.35, 10.45, top), d1, DEEP, ("4100", "1100", "8128", "560", "720", "00", "00"), 15 + side, BL)
            [L.skin(box(2.2, e0, 2.70, e1), 0, PE, FINE, .33, t, lambda s, d: lay((e0 + e1) / 2 - d, s - 2.45, (c, 9.0 + side), 12, e1 - e0, .5)) for e0, e1, c, t in ((d0, 1.24, 0, 90), (1.24, d1, 3, 40))]
            L.skin(box(FLOOR, d0, 2.69, d1), 0, PE, (1,), tint=170); L.skin(box(FLOOR, d1, top, DEEP), 0, PE, (1,), .38, 40); L.skin(half, .004, TC, (1,), .57); L.skin(half, .004, TC, (2,), 1.8); L.skin(box(FLOOR, d1, top, DEEP), 0, PE, FAR, 1.8, 40); L.skin(box(FLOOR, d0, 2.69, d1), 0, PE, FAR, tint=170)
            L.raised(box(2.69, d0 - .02, 2.845, d1 + .02), .030, TC); xj = AX + side * HW                                                      # plain band, shelf over it, in the middle a fluted bowl on a block
            path = [(xj, Y0 + d0), (xj, Y0 + d1)] if side < 0 else [(xj, Y0 + d1), (xj, Y0 + d0)]; b.sweep(path, Profile(0, 0).to(.022, 0).curve(.046, .100, False, 3).by(.007).by(0, .012).by(-.006).by(0, .022).back(), TC, z=2.845, tint=140, lod=FINE)
            L.raised(box(2.62, MID_D - .14, 2.845, MID_D + .14), .056, TC, h0=.03); B = [(2.848, .20, .056), (2.872, .33, .072), (2.905, .43, .088), (2.950, .50, .098), (2.987, .51, .100)]
            for (s0, w0, o0), (s1, w1, o1) in zip(B[:-1], B[1:]):
                e = np.linspace(-1, 1, 9); lo, hi = L.at(np.full(9, s0), MID_D + e * w0, o0)[0], L.at(np.full(9, s1), MID_D + e * w1, o1)[0]
                for i in range(8): q = [lo[i], lo[i + 1], hi[i + 1], hi[i]]; p.quad(*(q if side < 0 else q[::-1]), TC, tint=(118, 150)[i % 2], lod=FINE)
                for i in (0, 8): f0, f1 = L.at([s0, s1], MID_D + e[i] * np.array([w0, w1]), .02)[0]; q = [f0, lo[i], hi[i], f1]; p.quad(*(q if (side < 0) == (i == 0) else q[::-1]), TC, tint=100, lod=FINE)
            q = [L.at(2.987, MID_D + e * .51, h)[0] for e, h in ((-1, .02), (-1, .100), (1, .100), (1, .02))]; p.quad(*(q if side < 0 else q[::-1]), TC, lod=FINE)
            L.skin(box(2.96, d0, foot + .03, d1), .001, TC, FINE, tint=70)                                                            # behind the slit between the shelf and the foot of the band
            relief(p, L, oval); eye(L); S = np.r_[foot, SPRING, [q for q in top - (np.arange(20, -1, -1) + .5) * BLOCK if q > SPRING + .01], top]
            for d, h in ((d0, -1), (d1, 1)):                                                                                          # the relief stands 2 cm proud of the marble on both sides of it
                A, B = L.at(S, np.full(len(S), d + h * .001), -.001)[0], L.at(S, np.full(len(S), d), .0225)[0]; G = np.stack([A, B], 1); f = np.cross(G[1, 0] - G[0, 0], G[0, 1] - G[0, 0]); p.grid(G if f[1] * h > 0 else G[::-1], TC, tint=110, lod=FINE)
    for l, y in ((0, -PROUD - .003), (1, Porch.first + op.slack), (2, 0)): b.poly([(AX - HW, Y0 + y, FLOOR), (AX + HW, Y0 + y, FLOOR), (AX + HW, Y0 + DEEP, FLOOR), (AX - HW, Y0 + DEEP, FLOOR)], W, lod=(l,))
    b.collide_quad((AX - HW, Y0 - .1, FLOOR), (AX + HW, Y0 - .1, FLOOR), (AX + HW, Y0 + DEEP, FLOOR), (AX - HW, Y0 + DEEP, FLOOR))
    b.note("Convocation Hall: the relief of the porch follows an unrolled photograph of the vault field by field; its leaves, buds and fruit are strewn freely inside the measured garlands.")


SC = Screen()


# ---------------------------------------------------------------------------------------------- steps, landing and ramp of 2018 (all places in true metres)
LAND = lambda y: 1.70 + .0184 * (y + 17.97)                            # the landing falls a little to the front
PLAT = lambda y: 1.142 + .0115 * (y + 17.97)                           # platform at the turn of the ramp
UP = lambda x, y: float(np.interp(x, (2.07, 8.3), (LAND(y), PLAT(y))))      # upper run, along the wall
DOWN = lambda x, y: float(np.interp(x, (3.4, 8.0), (.875, PLAT(y))))        # lower run back; its thin end lies under the paving
NOSE, RISER, TREAD, GROUND = (-20.14, 1.66), .165, .307, .845          # edge of the landing, five risers


def deck(b, top, mat, side=None, low=.45, edges=(), tint=None, lod=ALL):
    """A surface given by its corners (counter-clockwise), with walls down to the height `low` on the numbered sides."""
    P = [T(*q) for q in top]; z = T(0, 0, low)[2]; b.quad(*P, mat, lod=lod); b.collide_quad(*P)
    for i in edges: a, c = P[i], P[(i + 1) % 4]; b.quad((*a[:2], z), (*c[:2], z), c, a, side, tint=tint, lod=lod)


def rail(b, line, feet, low=.095, curl=(), h=.857, a=.019):
    """Black steel railing: a round rail over the points of `line`, a thin one close over the steps or the ramp, square posts on the points `feet`. curl: ends (0, -1) of the rail that swing down and back to their post."""
    L = np.array([T(*q) for q in line]); up = np.array([0, 0, h / MK[2]]); R = L + up; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L[:, :2], axis=0), axis=1))]; top = R
    for e in curl:
        p, q = (R[0], R[1]) if e == 0 else (R[-1], R[-2]); u = (p - q) / np.linalg.norm((p - q)[:2]); w = np.array([p + u * k + [0, 0, z] for k, z in ((.045, 0), (.078, -.018), (.088, -.045), (.075, -.072), (.045, -.085), (0, -.088))]); top = np.r_[w[::-1], top] if e == 0 else np.r_[top, w]
    b.pipe(top, .021, BK, n=(6, 0, 0)); b.pipe(R, .021, BK, n=(0, 3, 0), caps=False); b.pipe(L + [0, 0, low], .011, BK, n=(4, 0, 0), caps=False)
    for i, q in enumerate(feet):
        x, y, z = T(*q); t = [np.clip((np.array([x, y]) - m[:2]) @ (n - m)[:2] / ((n - m)[:2] @ (n - m)[:2]), 0, 1) for m, n in zip(L[:-1], L[1:])]; j = int(np.argmin([np.hypot(*(m + (n - m) * k)[:2] - (x, y)) for m, n, k in zip(L[:-1], L[1:], t)])); zt = (R[j] + (R[j + 1] - R[j]) * t[j])[2]
        b.box(x - a, x + a, y - a, y + a, z - .03, zt, BK, skip="D", bevel=0, lod=FINE)
        if i % 2 == 0: b.pipe([(x, y, z), (x, y, zt)], .024, BK, n=(0, 3, 0), caps=False)
    for p, q in zip(L[:-1], L[1:]): b.collide_quad(p, q, q + up, p + up); b.collide_quad(q, p, p + up, q + up)


def approach(b):
    """White marble steps between two blocks, the two lowest running on in front of these; a concrete ramp in two runs with a platform at the turn."""
    y0, z0 = NOSE; yn = [y0 - i * TREAD for i in range(5)]; zn = [z0 - i * RISER for i in range(5)] + [GROUND]; AT = M1[0] + (AX - M0[0]) * MK[0]; c = .02; X, Y, Q = (lambda v: T(v, 0)[0]), (lambda v: T(0, v)[1]), (lambda v: T(0, 0, v)[2])
    ends = [(AT - 1.60, AT + 1.60)] * 3 + [(AT - 1.77, AT + 1.80), (AT - 2.07, AT + 2.075)]; xl, xr = ends[0]; xa, xb, yb, yf, yw = -2.83, 2.05, -20.70, -19.96, -17.97; tb = lambda x0, x1, y_0, y_1, z_0, z_1, *a, **k: b.box(X(x0), X(x1), Y(y_0), Y(y_1), Q(z_0), Q(z_1), *a, **k)
    # ---- landing and blocks: white marble under a slab of 5.5 cm
    deck(b, [(xa - c, y0, LAND(y0)), (xb + c, y0, LAND(y0)), (xb + c, yw, LAND(yw)), (xa - c, yw, LAND(yw))], W)
    for x0, x1 in ((xa - c, xl + c), (xr - c, xb + c)): deck(b, [(x0, yb - c, LAND(yb)), (x1, yb - c, LAND(yb)), (x1, y0, LAND(y0)), (x0, y0, LAND(y0))], W)
    for i, (x0, x1) in enumerate(((xa, xl), (xr, xb))):
        with b.at(uv=(1.3 + i * 2.9, .4)): tb(x0, x1, yb, yw, .4, 1.645, W, skip="DBT", lod=FINE); tb(x0, x1, yb, yw, .4, 1.655, W, skip="DBT", bevel=0, lod=COARSE)
        b.collide_box(X(x0), X(x1), Y(yb), Y(yw), Q(.4), Q(1.64))
    for p, q in (((xa - c, yw), (xa - c, yb - c)), ((xa - c, yb - c), (xl + c, yb - c)), ((xl + c, yb - c), (xl + c, y0)), ((xr - c, y0), (xr - c, yb - c)), ((xr - c, yb - c), (xb + c, yb - c)), ((xb + c, yb - c), (xb + c, yf))):
        zp, zq = LAND(p[1]), LAND(q[1]); m = np.array(q) - p; m = np.array([m[1], -m[0]]) / np.hypot(*m) * -(c - .0015); g = lambda v, z, k=0: T(v[0] + m[0] * k, v[1] + m[1] * k, z)
        b.quad(g(p, zp - .055), g(q, zq - .055), g(q, zq), g(p, zp), W, tint=140, lod=FINE); b.quad(g(p, zp - .064, 1), g(q, zq - .064, 1), g(q, zq - .053, 1), g(p, zp - .053, 1), PI, lod=FINE)
    # ---- steps: treads of the same thickness that stand out a little, each cut from its own slab
    for i, (y, z, zl, (x0, x1)) in enumerate(zip(yn, zn[:-1], zn[1:], ends)):
        lo = zl if i < 4 else .4; P = [(x0, y), (x1, y)] if i < 3 else [(x0, yb), (x0, y), (x1, y), (x1, yb)]; I = [(x0, y + c), (x1, y + c)] if i < 3 else [(x0 + c, yb), (x0 + c, y + c), (x1 - c, y + c), (x1 - c, yb)]
        with b.at(uv=(i * 1.37, i * .61 + .2)):
            for l, path in ((0, I), (1, P)): b.sweep([T(*q) for q in path], Profile(0, Q(lo)).to(0, Q(z - .055)).to(c, Q(z - .050)).to(c, Q(z)).to(0, Q(z)) if l == 0 else Profile(0, Q(lo)).to(0, Q(z)), W, caps=False, lod=(l,), tol=(0, 0, 0), min_out=(0, 0, 0))
            if i < 4:                                                                                                              # the tread below this riser
                e0, e1 = ends[i + 1]; yq = (y + .03) if i < 2 else yb; b.quad(*(T(*q) for q in ((e0, yn[i + 1] + .001, zl), (e1, yn[i + 1] + .001, zl), (e1, yq, zl), (e0, yq, zl))), W, lod=MID)
        if i == 2:                                                                                                                 # the third step stands out in front of the blocks and shows its ends
            for x, r in ((x0, 1), (x1, -1)): b.poly([T(x, *v) for v in ((yb + .01, lo), (y + c, lo), (y + c, z - .055), (y, z - .05), (y, z), (yb + .01, z))][::r], W, lod=FINE)
        for x in JOINT[i]:                                                                                                         # joints between the slabs of a step
            b.quad(T(x - .002, y - .001, z - .050), T(x + .002, y - .001, z - .050), T(x + .002, y - .001, z), T(x - .002, y - .001, z), PI, lod=FINE); b.quad(T(x - .002, y + c - .001, zl), T(x + .002, y + c - .001, zl), T(x + .002, y + c - .001, z - .055), T(x - .002, y + c - .001, z - .055), PI, lod=FINE)
    k = RISER / TREAD; foot = yn[4] - TREAD; e0, e1 = ends[4]
    b.quad(T(xl, foot, zn[4] - RISER), T(xr, foot, zn[4] - RISER), T(xr, y0, z0), T(xl, y0, z0), W, lod=FAR); b.collide_quad(T(e0, foot, zn[4] - RISER), T(e1, foot, zn[4] - RISER), T(e1, yb, z0 + k * (yb - y0)), T(e0, yb, z0 + k * (yb - y0))); b.collide_quad(T(xl, yb, z0 + k * (yb - y0)), T(xr, yb, z0 + k * (yb - y0)), T(xr, y0, z0), T(xl, y0, z0))
    # ---- ramp: marble to the lower run, tan concrete to the bed
    xt, xe, yo = 8.3, 9.88, -21.55
    deck(b, [(xb + c, yf, UP(2.07, yf)), (xt, yf, PLAT(yf)), (xt, yw, PLAT(yw)), (xb + c, yw, UP(2.07, yw))], PV, W, edges=(0,)); deck(b, [(3.4, yo, .875), (8.0, yo, PLAT(yo)), (8.0, yf, PLAT(yf)), (3.4, yf, .875)], PV, PA, edges=(0,), tint=96)
    b.quad(T(2.95, yo, .835), T(3.4, yo, .875), T(3.4, yf, .875), T(2.95, yf, .835), PV, lod=MID); b.quad(T(2.95, yo, .45), T(3.4, yo, .45), T(3.4, yo, .875), T(2.95, yo, .835), PA, lod=MID, tint=96)   # runs out into the walk, so that no slit stays open at its foot
    deck(b, [(8.0, yo, PLAT(yo)), (xe, yo, PLAT(yo)), (xe, yf, PLAT(yf)), (8.0, yf, PLAT(yf))], PV, PA, edges=(0, 1), tint=96); deck(b, [(xt, yf, PLAT(yf)), (xe, yf, PLAT(yf)), (xe, yw, PLAT(yw)), (xt, yw, PLAT(yw))], PV, PA, edges=(1,), tint=96)
    # ---- railings
    line = lambda y: z0 + k * (y - y0); yp, ym = -21.70, -20.85; gr = lambda y: M1[2] + (float(b.ground(*T(0, y))) - M0[2]) * MK[2]
    for x, yt, more in ((-2.0, -19.80, [(-2.0, -20.12, 1.66)]), (-.55, -19.88, [])): rail(b, [(x, yp, line(yp)), (x, y0, z0), (x, yt, z0)], [(x, yp, gr(yp)), (x, ym, zn[3]), (x, yt, LAND(yt)), *more], .135, (0,))
    x, yt = 1.0, -19.87; U = [(v, yt) for v in (1.94, 2.98, 4.02, 5.06, 6.10, 7.15, 8.19)]; D = [(v, -20.08) for v in (8.19, 7.19, 6.18, 5.17, 4.14)]                                          # the inner rail runs on round the turn
    rail(b, [(x, yp, line(yp)), (x, y0, z0), (x, yt, z0 + .004), (2.07, yt, UP(2.07, yt)), (8.19, yt, UP(8.19, yt)), (8.19, -20.08, PLAT(-20.08)), (8.0, -20.08, PLAT(-20.08)), (4.14, -20.08, DOWN(4.14, -20.08))], [(x, yp, gr(yp)), (x, ym, zn[3]), (1.13, yt, LAND(yt)), *((v, w, UP(v, w)) for v, w in U), *((v, w, DOWN(v, w)) for v, w in D)], .10, (0, -1))
    yi, ye, xc = -18.25, -21.45, 9.76
    rail(b, [(1.71, yi, UP(1.7, yi)), (2.07, yi, UP(2.07, yi)), (xt, yi, PLAT(yi)), (xc, yi, PLAT(yi)), (xc, ye, PLAT(ye)), (8.0, ye, PLAT(ye)), (4.23, ye, DOWN(4.23, ye))], [*((v, yi, UP(v, yi)) for v in (1.79, 2.83, 3.87, 4.92, 5.97, 7.02, 8.06, 8.9)), *((xc, v, PLAT(v)) for v in (yi, -19.41, -20.46, ye)), *((v, ye, DOWN(v, ye)) for v in (8.98, 8.23, 7.22, 6.23, 5.23, 4.23))], .09, (0, -1))
    b.note("Convocation Hall: steps, ramp and railings of 2018 are measured to 2-5 cm from one photograph of 2019 and the lidar; the joints of the steps are partly guessed.")


JOINT = [(-1.12, .31), (-.42, .66), (-1.31, .02), (-1.18, .23, 1.20), (-1.62, -.36, .72, 1.50)]      # places of the joints in the five steps, from the top


TILE = 1.333, .5185                                               # tiles .21 m wide in rows of .27 m, drawn .28 x .14 in the pattern


TILES = "roof_tile_flat_pale"                                                 # from above the roof is one even pale salmon, ridges and hips of the same clay (June 2024, October 2025)


def tiles(b, r, flat):
    """Up close every row of tiles is a strip of its own, 24 mm higher at its lower edge than the row under it; the light on these edges draws the lines that are seen from the ground. From afar the slopes are flat."""
    keep = b._levels; b._levels = tuple(l for l in keep if l); flat(); b._levels = tuple(l for l in keep if not l); tone = np.random.default_rng(5); h, row = .024, .27
    try:
        for f in r.facets:
            k, e = f["k"], f["e"]; d, n = r.F.d[e], r.F.n[e]; o = r.ring[e]; q = np.c_[(f["ring"] - o) @ d, (f["ring"] - o) @ n]; w0 = q[:, 1].min(); W1 = q[:, 1].max(); sl = r.S[k] / r.F.s[e]; cs = 1 / np.hypot(1, sl); g = Polygon(q); m = 1 if k == 1 else max(1, int(np.ceil((W1 - w0) / (row * cs) - .02))); dp = (W1 - w0) / m if k < 2 else row * cs
            for j, s in ((j, s) for j in range(m) for q in [g.intersection(box(-99, w0 + j * dp, 99, min(w0 + (j + 1) * dp, W1))) if m > 1 else g] for s in getattr(q, "geoms", [q])):      # on the back slope a row lies on both sides of the chapel roof
                a, c = w0 + j * dp, min(w0 + (j + 1) * dp, W1)
                if s.geom_type != "Polygon" or s.area < 1e-4: continue
                V = np.array(s.exterior.coords)[:-1]; V = V if s.exterior.is_ccw else V[::-1]; p = o + V[:, :1] * d + V[:, 1:] * n; z = r._z(k, e, p); up = 0 if k == 1 else h * (1 - (V[:, 1] - a) / dp); v = (j + (V[:, 1] - a) / dp) * row
                t0, t1 = tone.normal(205, 17, 2) if k != 1 else (128, 128); L = max(np.ptp(V[:, 0]), 1e-6); t = np.clip(t0 + (t1 - t0) * (V[:, 0] - V[:, 0].min()) / L + 44 * (.5 - (V[:, 1] - a) / dp), 0, 253); nz = unit(np.r_[-n * (sl - (h / dp if k != 1 else 0)), 1.0]); mt = r.stages[k]["mat"] or r.mat
                b.emit(np.c_[p, z + up], earcut2([V]), np.broadcast_to(nz, (len(V), 3)), np.c_[V[:, 0], v] * TILE, mt, t, uv_done=True)
                E = V[np.abs(V[:, 1] - a) < 1e-4]
                if k == 1 or len(E) < 2 or (k == 2 and j == 0): continue
                x0, x1 = E[:, 0].min(), E[:, 0].max(); A = np.array([o + d * x + n * a for x in (x0, x1)]); zz = r._z(k, e, A); b.emit([(*A[0], zz[0]), (*A[1], zz[1]), (*A[1], zz[1] + h), (*A[0], zz[0] + h)], [[0, 1, 2], [0, 2, 3]], np.broadcast_to(np.r_[-n, 0.0], (4, 3)), [(x0, 0), (x1, 0), (x1, h), (x0, h)], TILES, 40, uv_done=True)
    finally: b._levels = keep


def cage(p, a, c, foot, top, fine=False, lid="metal_taupe_light"):
    """Roof ventilator: a low sheet metal block, on it an open cage under a thin cap. a x c: the cage; foot: how far the block goes down."""
    m = "copper_brown"; s, k = .36, .045; p.box(-a / 2 - .07, a / 2 + .07, -c / 2 - .03, c / 2 + .03, foot, top - s, m, skip="D", lod=MID); p.box(-a / 2 - .07, a / 2 + .07, -c / 2 - .03, c / 2 + .03, foot, top, m, skip="DT", lod=FAR); p.box(-a / 2, a / 2, -c / 2, c / 2, top - .05, top, m, skip="T", lod=MID); p.quad((-a / 2, -c / 2, top), (a / 2, -c / 2, top), (a / 2, c / 2, top), (-a / 2, c / 2, top), lid, tint=235, lod=ALL)
    if not fine: p.box(-a / 2 + .03, a / 2 - .03, -c / 2 + .03, c / 2 - .03, top - s, top - .05, "shadow_void", skip="TD", lod=MID); return
    for x in (-a / 2, a / 2 - k):
        for y in (-c / 2, c / 2 - k): p.box(x, x + k, y, y + k, top - s, top - .05, m, skip="TD", bevel=0, lod=MID)


def roof(b, w):
    """Flat clay tiles behind a standing gutter: three rows of tiles form the edge, a dark metal board stands on them, the main slopes begin lower down behind it (photograph of 2017 in full size, lidar 2018)."""
    r = b.roof(EAVE, z=RIM, stages=[stage(run=.59, rise=GUTTER - RIM), stage(run=.02, rise=FIELD - GUTTER, mat=DK), stage(pitch=18.17)], tint=205, pitches={1: 18.22, 2: 18.04, 3: 17.82, 4: 22.44, 5: 17.72, 6: 18.04, 7: 17.9}, mat=TILES)
    def surface():
        put = b.emit; b.emit = lambda P, I, N, UV, *k, **q: put(P, I, N, np.asarray(UV) * TILE, *k, **q)
        try: Roof._surface(r)
        finally: del b.emit
    r._surface = lambda: tiles(b, r, surface); eaves(b, w, r); ZP = TILES
    # ---- the gutter: a board that runs round the whole roof, with a pale streak of solder and dirt at its foot
    g = (GUTTER - RIM) / .59; b.sweep(r.rim(), Profile(-.59, GUTTER - RIM).to(-.59, .325).to(-.61, .325).to(-.61, FIELD - RIM), BK, closed=True, tint=235, lod=MID, min_out=(0, 0, 0), tol=(0, .03, .1)); b.sweep(r.rim(), Profile(-.564, GUTTER - RIM - .026 * g + .008).to(-.588, GUTTER - RIM + .012), "paint_grey", closed=True, tint=0, lod=FINE)
    # ---- ridge and hip tiles
    J = r.lines(); C = [(np.r_[r.ring[i], RIM], np.r_[q, GUTTER]) for i, q in corners(r)]
    for i, (a, c) in enumerate([s for s in J["ridge"] + J["hip"] if np.linalg.norm(s[1] - s[0]) > 1.5] + C):
        d = unit(c - a); s = unit(np.cross(d, [0, 0, 1.0])); up = np.cross(s, d)
        for l, X in ((0, [(.125, -.03), (.105, .045), (-.105, .045), (-.125, -.03)]), (1, [(.10, -.02), (0, .055), (-.10, -.02)])):
            for (x0, z0), (x1, z1) in zip(X[:-1], X[1:]): b.quad(a + s * x0 + up * z0, c + s * x0 + up * z0, c + s * x1 + up * z1, a + s * x1 + up * z1, ZP, tint=232, lod=(l,))
    for i, q in corners(r):                                                                                                        # the metal of the hips ends in a small block over each corner of the eaves
        o = r.ring[i]; d = unit(q - o)
        with b.at(*o, RIM, rot=float(np.degrees(np.arctan2(d[1], d[0]))) - 90) as p: p.box(-.09, .09, .10, .22, -.03, .075, ZP, skip="BD", tint=200, bevel=0, lod=MID)
    for x, y in ((-4.67, -11.40), (2.0, -11.50)):
        with b.at(x, y, r.height(x, y)) as p: p.pipe([(0, 0, .03), (0, 0, .33)], .06, "terracotta_red", n=(8, 0, 0)); p.pipe([(0, 0, -.05), (0, 0, .03), (0, 0, .055)], .085, "terracotta_red", n=(8, 0, 0), lod=FINE)
    for x, y, a, c, top, fine, lid in ((-5.65, -9.08, 1.06, 1.0, 14.97, True, "metal_panel_light"), (-12.27, -8.16, 1.30, 1.34, 14.36, False, "metal_taupe_light"), (3.80, -6.41, 1.34, 1.60, 14.93, False, "metal_panel_light"), (11.56, -8.15, 1.34, 1.24, 14.42, False, "metal_taupe_light")):    # their lids from above in 2025: two white, two of old copper gone pale
        x, y, top = T(x, y, top)
        with b.at(x, y, 0) as p: cage(p, a, c, r.height(x, y) - .45, top, fine, lid)
    b.note("Convocation Hall: size, place and height of the four roof ventilators are from the lidar; the form of the one that is seen from the Quad (photograph 2017) is repeated for the other three.")
    return r


def corners(r):
    """Outer corners of the roof edge: number and the point of the hip where the gutter would meet."""
    n = len(r.ring); out = []
    for i in range(n):
        a, o, c = r.ring[i - 1], r.ring[i], r.ring[(i + 1) % n]
        if (o - a)[0] * (c - o)[1] - (o - a)[1] * (c - o)[0] < 0: continue
        q = [p for f in r.facets if f["k"] == 0 and f["e"] == i for p, z in zip(f["ring"], f["z"]) if abs(z - GUTTER) < 1e-3]; out.append((i, min(q, key=lambda p: np.linalg.norm(p - o))))
    return out


def build():
    b = Hall("convocation-hall", "Convocation Hall", osm=["way/41109070"], origin=(-83, 12), angle=36.15, floors=(-1.6, 1.53, 7.2))
    b.entrance = (AX, Y0); w = walls(b); base(b); porch(b, w); roof(b, w); approach(b); return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
