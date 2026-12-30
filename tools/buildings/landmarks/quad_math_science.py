"""Mathematics and Science Center (Cooper Carry 2002), 400 Dowman Drive. Emory no. 1131, OSM way/41109068.

Frame: x runs to the right (north-west) along the front on Dowman Drive, y into the building (south-west), z = world height; y = 0 is the face of the front wall.
Three bodies: the bar on the street with the planetarium drum at its right end, the arm behind it, the lower west wing turned by 50.87 degrees; a glazed atrium joins them.
Roofs from the 2018 lidar; facades from five photographs solved together (poses/math-science.json, 1 to 3 px): 2 to 5 cm on the front, about 10 cm at the wing and the atrium.
The building is planned on a grid of 11 feet (P), storeys of 15 feet (H)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from shapely.geometry import Polygon
from kit import *
from _quad_four import frugal, rebate, skirts

ST, TAN, ASH, PK, MW, CU, WH, DK, GM, SF = "stucco_smooth", "stucco_cream", "cast_stone", "marble_pale_rose", "marble_plain", "copper_brown", "paint_white", "bronze_dark", "metal_panel_light", "metal_taupe"
WT, TT, DT, CT, CUT, SFT, RT_ = 158, 112, 150, 112, 60, 230, 45                                 # tints: stucco, lintels and belts, stone of the drum and of the terrace, copper, soffit, tiles
P0, H = 3.3528, 4.572
K = lambda k: -34.609 + P0 * k                                                             # window axes of the front, k = 0..11
ARCH = K(8)
XL, XR, YB, OV = -36.92, 4.47, 20.85, 1.70                                                 # walls of the bar, overhang
AL, AR, AY, AE = -35.52, -12.40, 25.5, 56.13                                               # walls of the arm
NL, NR = -27.97, -14.83                                                                    # the neck between them
CX, CY, R, RA = 5.50, 5.80, 7.925, 8.38                                                    # drum: centre, stucco, ashlar
GZ = 12.07                                                                                 # edge of the gutter on bar and arm; the wing lies DW lower
DW = 4.28
EAVE = [(XL - OV, -OV), (XR + OV, -OV), (XR + OV, 22.42), (NR + OV, 22.42), (NR + OV, 23.82), (AR + OV, 23.82), (AR + OV, AE + OV), (AL - OV, AE + OV), (AL - OV, 23.82), (NL - OV, 23.82), (NL - OV, 22.42), (XL - OV, 22.42)]
MAIN = [(XL, 0), (XR, 0), (XR, YB), (NR, YB), (NR, AY), (AR, AY), (AR, AE), (AL, AE), (AL, AY), (NL, AY), (NL, YB), (XL, YB)]
WO, WR = (17.85, 24.731), 50.87                                                            # frame of the wing: x runs west along its north side, y into it
W2B = lambda x, y: (WO[0] + .63108 * x - .77571 * y, WO[1] + .77571 * x + .63108 * y)
WX0, WX1, WY0, WY1 = 1.64, 39.74, 2.06, 25.15
W = lambda k: 3.929 + P0 * k                                                               # window axes of the wing's north side, k = 0..10
S1, S2, S0 = -.66, 3.91, -5.23                                                             # sills of the single windows, storey by storey; the row under the terrace
G3 = 8.59                                                                                  # sill of the window groups

# ---- mouldings, (out, up) from the wall
BELT = Profile().by(.05).by(0, .045).by(-.012).by(0, .015).by(.012).cavetto(.055, .15, 4).by(.02).by(0, .03).back(.045).by(0, .06).by(.125).by(0, .11).to(0, .445)
STRING = Profile().by(.035).by(0, .10).back(.012).by(0, .015).by(.045).by(0, .10).to(0, .26)
BED = Profile().by(.05).by(0, .05).cavetto(.10, .12, 3).by(.03).by(0, .09).back()
FASCIA = Profile(0, 0).to(0, .135).to(-.018, .145).to(-.018, .165).to(.014, .175).to(.014, .42)
GUTTER = Profile(0, .39).to(.17, .39).to(.195, .405).to(.215, .47).to(.24, .50).to(.24, .53).to(.215, .53).to(.20, .47).to(0, .47)
RING = Profile(.385, 0).to(.385, .075).to(.05, .075).to(.02, .06).to(0, .04).to(0, 0)


# ================================================================================================ windows
class Slim(Window):
    """The building's sash windows: slim upright panes above, square ones below, broad flat bars. sashes: (x0, x1, panes above) of the glass; rail: (z0, z1) of the meeting rail."""
    def __init__(self, w, h, sashes, rail, foot=.05, head=.12, up=False, **k): self.sashes, self.rail, self.ft, self.hd, self.up = sashes, rail, foot, head, up; super().__init__(w, h, **{"depth": .145, "mat": WH, "use": "office", **k})
    def _cells(self): return [(a, b) for a, b, _ in self.sashes], [(self.ft, self.h - self.hd)]
    def inset2(self): return .05
    def _paint_fill(self, p, l, y):
        """On a closed wall (frugal sides, middle stage): the white frame, its sashes in two halves, lintel and sill."""
        if l != 1: return super()._paint_fill(p, l, y)
        a, (r0, r1), z1 = self.w / 2, self.rail, self.h - self.hd; q = lambda x0, x1, z0, z1, m, y, **k: p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), m, lod=(1,), **k); q(-a, a, 0, self.h, self.mat, y, tint=112)
        for x0, x1, _ in self.sashes: q(x0 + .02, x1 - .02, self.ft, r0, self.glass, y - .045); q(x0 + .02, x1 - .02, r1, z1, self.glass, y - .045)
        if self.extra: self.extra(p)
    def fill(self, p, mat):
        S, (r0, r1), m, g, a, y = self.sashes, self.rail, self.mat, self.glass, self.w / 2, self.depth; keep, p._tint = p._tint, 112; z0, z1 = self.ft, self.h - self.hd; yl = y + .035; yb = y + .06
        p.frame(-a, a, 0, self.h, (S[0][0] + a, a - S[-1][1], z0, self.hd), y, yb, m, lod=FINE)
        for (_, l, _), (r, _, _) in zip(S, S[1:]): p.mbar((l + r) / 2, z0, (l + r) / 2, z1, r - l, y, yb, m); c = (l + r) / 2; p.quad((c - .05, y - .022, 0), (c + .05, y - .022, 0), (c + .05, y - .022, self.h), (c - .05, y - .022, self.h), m, lod=FINE)
        for x0, x1, n in S:
            c = (x0 + x1) / 2; p.box(x0, x1, y + .008, yb, r0 + .03, r1, m, skip="BLRT" if self.up else "BLR", bevel=0, lod=FINE); p.quad((x0, yl, r0), (x1, yl, r0), (x1, yl, r0 + .035), (x0, yl, r0 + .035), m, lod=FINE)
            cut = np.linspace(x0, x1, n + 1)
            for i, x in enumerate(cut[1:-1]):  # thin bars high on the wall are flat, as in the kit's own windows
                if self.up and not (n == 4 and i == 1): p.quad((x - .0275, y + .012, r1), (x + .0275, y + .012, r1), (x + .0275, y + .012, z1), (x - .0275, y + .012, z1), m, lod=FINE)
                else: p.mbar(x, r1, x, z1, .095 if n == 4 and i == 1 else .055, y + .012, yb - .02, m)
            p.panes(cut[::2] if self.up else cut, (r1, z1), yb - .02, g); low = [x0, c, x1] if n > 2 else [x0, x1]
            if n > 2: p.mbar(c, z0, c, r0, .095, yl, yb, m)
            p.panes(low, (z0, r0 + .032), yb, g)
            for q0, q1 in ((z0, r0), (r1, z1)): p.quad((x0 + .02, y, q0), (x1 - .02, y, q0), (x1 - .02, y, q1), (x0 + .02, y, q1), g, lod=(1,))
        p.quad((-a, y + .055, 0), (a, y + .055, 0), (a, y + .055, self.h), (-a, y + .055, self.h), m, lod=(1,)); c = self.cell(2)
        if c: p.quad((c[0], 0, c[2]), (c[1], 0, c[2]), (c[1], 0, c[3]), (c[0], 0, c[3]), g, lod=FAR)
        p._tint = keep


class Grid(Opening):
    """Glazing with unequal lights: zs = lines from the bottom to the top, cols = for every row the lines between its lights, solid = rows closed with a panel."""
    eased = False; slack = .05
    def __init__(self, w, h, zs, cols, solid=(), bar=.07, mat=WH, glass="glass_curtain", **k): self.zs, self.cols, self.solid, self.bar, self.mat, self.glass = zs, cols if isinstance(cols[0], (list, tuple)) else [cols] * (len(zs) - 1), solid, bar, mat, glass; super().__init__(w, h, **{"depth": .06, "use": "atrium", **k})
    def fill(self, p, mat):
        a, w, y = self.w / 2, self.bar, self.depth; Z = self.zs; m = self.mat
        for z in Z: q = min(max(z, w / 2), self.h - w / 2); p.box(-a, a, y - .05, y + .04, q - w / 2, q + w / 2, m, skip="BLR", lod=FINE)
        for j, (z0, z1) in enumerate(zip(Z, Z[1:])):
            X = [-a, *self.cols[j], a]
            if j in self.solid: p.quad((-a, y - .01, z0), (a, y - .01, z0), (a, y - .01, z1), (-a, y - .01, z1), m, lod=FINE); p.quad((-a, y, z0), (a, y, z0), (a, y, z1), (-a, y, z1), m, lod=(1,)); continue
            for x in X: q = min(max(x, w / 2 - a), a - w / 2); p.box(q - w / 2, q + w / 2, y - .048, y + .04, z0, z1, m, skip="BTD", lod=FINE)
            p.panes(X, (z0, z1), y + .02, self.glass)
            for x0, x1 in zip(X, X[1:]): p.quad((x0 + .04, y, z0 + .04), (x1 - .04, y, z0 + .04), (x1 - .04, y, z1 - .04), (x0 + .04, y, z1 - .04), self.glass, lod=(1,))
        p.quad((-a, y + .05, 0), (a, y + .05, 0), (a, y + .05, self.h), (-a, y + .05, self.h), m, lod=(1,)); p.quad((-a, 0, 0), (a, 0, 0), (a, 0, self.h), (-a, 0, self.h), self.glass, lod=FAR)
        for j in self.solid:
            if Z[j + 1] - Z[j] > 1: p.quad((-a, -.05, Z[j]), (a, -.05, Z[j]), (a, -.05, Z[j + 1]), (-a, -.05, Z[j + 1]), m, lod=FAR)


def dress(w, h, lh=0, le=0, sh=0, se=0, strips=False, lout=.055, lmat=TAN, up=False):
    """Cast-stone lintel (height, overhang) and sill, flat strips of stucco beside the opening. Drawn here and not by the kit, because 270 windows need cheap ones from afar.
    up: the window sits more than 3 m above the ground; its strips have no sides."""
    a = w / 2; lt = TT if lmat == TAN else None
    def draw(p):
        if lh: p.box(-a - le, a + le, -lout, 0, h, h + lh, lmat, skip="B" if lout > .03 else "BT", tint=lt, lod=FINE, bevel=None if h > 2.5 else 0); p.quad((-a - le, -lout, h), (a + le, -lout, h), (a + le, -lout, h + lh), (-a - le, -lout, h + lh), lmat, tint=lt, lod=(1,)) if le else None
        if sh: p.box(-a - se, a + se, -.07, 0, -sh, 0, TAN, skip="B", tint=TT, lod=FINE, fall=.012, bevel=0); None if up else p.quad((-a, 0, .008), (a, 0, .008), (a, .145, .008), (-a, .145, .008), TAN, tint=TT, lod=FINE); p.quad((-a - se, -.07, -sh), (a + se, -.07, -sh), (a + se, -.07, 0), (-a - se, -.07, 0), TAN, tint=TT, lod=(1,))
        for q in (-1, 1) if strips else (): c = q * (a + .11); p.box(c - .11, c + .11, -.014, 0, 0, h, ST, skip="BTDLR" if up else "BTDL" if q > 0 else "BTDR", bevel=0, lod=FINE)
    return draw


GROUP = Slim(2.74, 1.97, [(-1.29, -.805, 2), (-.58, .58, 4), (.805, 1.29, 2)], (.75, .86), foot=.03, head=.20, up=True, extra=dress(2.74, 1.97, .235, 0, lout=.012, lmat=ST))
ONE, ONE_U = (Slim(1.20, 2.09, [(-.515, .515, 4)], (.95, 1.045), extra=dress(1.20, 2.09, .22, .225, .125, .22, True, up=q), head=.145, up=q) for q in (False, True))
TALL = Slim(1.20, 2.97, [(-.515, .515, 4)], (1.83, 1.925), foot=.075, extra=dress(1.20, 2.97, .22, .225, strips=True), head=.145)
TOP = Slim(1.02, 1.94, [(-.44, .44, 4)], (.97, 1.06), extra=dress(1.02, 1.94, .25, .18, .11, .16, up=True), head=.12, up=True)
LOW = Slim(1.20, 1.63, [(-.515, .515, 4)], (.77, .86), extra=dress(1.20, 1.63, .20, .225, .11, .22), head=.12, use="lab")


# ================================================================================================ eaves
def soffit_bay(panel):
    """One half bay of the boxed eaves, seen from below: bracket at x = 0, sunk panel up to the next one. Origin on the wall, z = 0 the soffit."""
    p = Part(); q = P0 / 2; p.box(-.10, .10, -1.21, 0, -.25, 0, SF, skip="BT", tint=255, lod=FINE, bevel=0)
    if not panel: return p
    X, x, Y, y = (.10, q - .10), (.30, q - .28), (-1.46, 0), (-1.16, -.33); o = lambda a, b, c, d: p.quad((a, c, 0), (a, d, 0), (b, d, 0), (b, c, 0), SF, tint=SFT + 22, lod=FINE); d = .035
    o(X[0] - .2, X[1], Y[0], y[0]); o(X[0], X[1], y[1], Y[1]); o(X[0], x[0], *y); o(x[1], X[1], *y); c = [(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])]
    for (ax, ay), (bx, by) in zip(c[1:], c[2:] + c[:1]): p.quad((ax, ay, 0), (bx, by, 0), (bx, by, d), (ax, ay, d), SF, tint=SFT - 30, lod=FINE)
    return p


def eaves(b, ring, path, z, runs):
    """Fascia in two bands, box gutter, soffit with a bracket on every half bay. z: edge of the gutter; runs: (facade, first bracket, number, panels)."""
    f = offset_ring(ring, -.24); s = z - .52; b.sweep(f, FASCIA, WH, z=s, closed=True, tint=120, tol=(0, .03, .1), min_out=(0, 0, 0)); b.sweep(f, GUTTER, CU, z=s, closed=True, tint=CUT, tol=(0, .05, .1), min_out=(0, 0, 0))
    b.sweep(offset_ring(ring, -.10), Profile(0, -.06).to(0, .049), "roof_tile", z=z, closed=True, tint=RT_, lod=MID, tol=(0, 0, 0), min_out=(0, 0, 0))      # closes the slit between gutter and tiles: one saw through the roof to the lit windows of the other side
    g = Polygon(f).difference(Polygon(path)); g = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
    b.poly([(x, y, s + .035) for x, y in list(g.exterior.coords)[:-1]][::(-1 if g.exterior.is_ccw else 1)], SF, tint=SFT, holes=[[(x, y, s + .035) for x, y in list(i.coords)[:-1]][::(1 if not i.is_ccw else -1)] for i in g.interiors])
    bay = [soffit_bay(False), soffit_bay(True)]
    for f, u0, n, panel in runs:
        for k in range(n):
            with f.on(u0 + k * P0 / 2, s) as p: p.put(bay[panel])


def spout(f, u, z, foot):
    """Round downspout: down the fascia, back under the soffit, down the wall."""
    with f.on(u) as q, q.at(tint=CUT) as p:
        p.pipe([(0, -1.56, z - .10), (0, -1.56, z - .56), (0, -1.46, z - .68), (0, -.22, z - .98), (0, -.10, z - 1.12), (0, -.10, foot)], .05, CU, n=(6, 0, 0), caps=False); p.box(-.05, .05, -.15, -.05, foot, z - 1.12, CU, skip="BTD", bevel=0, lod=(1,))
        for h in np.arange(foot + 1.2, min(z - 1.3, foot + 8), 2.286): p.box(-.075, .075, -.165, 0, h, h + .05, CU, skip="BT" if h > foot + 3 else "B", lod=FINE)


def bends(x, h, tol):
    """Numbers of the points of a line that must stay for it to keep within tol (Douglas and Peucker)."""
    keep = {0, len(x) - 1}; todo = [(0, len(x) - 1)]
    while todo:
        a, c = todo.pop(); d = np.abs(h[a:c + 1] - np.interp(x[a:c + 1], [x[a], x[c]], [h[a], h[c]])); k = int(d.argmax())
        if d[k] > tol: keep.add(a + k); todo += [(a, a + k), (a + k, c)]
    return sorted(keep)


def well(b, r, ring, floor):
    """Sunken well in a roof: floor and four walls up to the covering, whose slopes, kerb and deck the upper edge follows."""
    ring = ccw(ring); b.poly([(*v, floor) for v in ring], "roof_membrane")
    for p, q in zip(ring, np.roll(ring, -1, 0)):
        l = np.hypot(*(q - p)); t = np.linspace(0, 1, int(l / .05) + 2); o = np.array([q[1] - p[1], p[0] - q[0]]) / l * .03; c = p + (q - p) * t[:, None]; h = np.array([r.height(*(v + o)) for v in c]) + .01
        for lod, tol in ((FINE, .012), ((1,), .12), (FAR, .5)):
            k = bends(t * l, h, tol)
            for i, j in zip(k, k[1:]): b.quad((*c[j], floor), (*c[i], floor), (*c[i], h[i]), (*c[j], h[j]), ST, lod=lod)


def ccw(ring): r = np.array(ring, float); return r if Polygon(r).exterior.is_ccw else r[::-1]


# ================================================================================================ bar and arm
def above(b, f, win, u, v, **kw):
    """Set a window unless the ground outside comes nearer than 0.6 m to its sill."""
    e = v - max(b.ground(*f.point(u + d, .4)) for d in (-win.w / 2, 0, win.w / 2))
    if e > .6: f.put(ONE_U if win is ONE and e > 3 else win, u, v, **kw)


def main_block(b):
    w = b.walls(MAIN, z1=GZ - .49, mat=ST, tint=WT, below=1.2, name="main"); F, RT, BK, N1, N2, CT_, SW, SE, N3, N4, N5, SB = w
    u = lambda x: x - XL
    # street front: groups above, single windows below, wider steps beside the arch; on the terrace the windows go down to the paving (tour_10002, both sides of the arch)
    for k in range(12): F.put(GROUP, u(K(k)), G3)
    singles = [K(k) for k in range(7)] + [ARCH - 3.78, ARCH + 3.78, -1.55]
    for x in singles: F.put(ONE_U, u(x), S2, use="classroom"); F.put(TALL, u(x), -1.54, use="classroom")
    b.foot_ok(4, "the windows on the terrace go down to the paving, photo tour_10002", x=-17, y=-.5, r=22)
    # right end above the drum
    for j in range(2, 6): RT.put(GROUP, 2.03 + P0 * j, G3)
    RT.put(ONE_U, 18.79, S2, use="office")
    # south-east side
    side = lambda y: YB - y
    for j in range(6): y = 2.03 + P0 * j; SB.put(GROUP, side(y), G3); SB.put(ONE_U, side(y), S2); above(b, SB, ONE, side(y), S1)
    # arm
    arm = [53.84 - P0 * j for j in range(9)]
    for y in arm:
        for f, uu in ((SE, AE - y), (CT_, y - AY)): f.put(GROUP, uu, G3); [above(b, f, ONE, uu, q, use="lab") for q in (S2, S1, S0)]
        above(b, SE, ONE, AE - y, S0 - H, use="lab")
    for j in range(6):
        c = SW.L / 2 + (j - 2.5) * P0; SW.put(GROUP, c, G3)
        for q in (S2, S1, S0, S0 - H): above(b, SW, ONE, c, q, use="lab")
    # recess between bar and arm on the south-east: the walk that runs into it at floor level needs a door at its end (assumed); the windows go on in the rhythm of bar and arm
    m = N4.L / 2; N4.put(GROUP, m, G3); N4.put(ONE_U, m, S2, use="lobby"); N4.put(ONE_U, m, S1, use="lobby")
    N4.put(Door(1.885, 2.50, leaves=2, leaf=Leaf("gg", (.62,), stile=.09, kick=.20, handle="long"), frame=.05, mat=WH, depth=.06, mark=False, reader=False, use="lobby", extra=lambda p: [dress(1.885, 2.50, .22, .225, lout=.125)(p), rebate(p, (-.8925, 0, .8925), .113, 2.45)]), m, max(b.ground(*N4.point(m + d, .15)) for d in (-.9, 0, .9)) + .01)
    for f, U in ((N5, (NL - K(1), NL - K(0))), (N3, (SW.L / 2 - 2.5 * P0,))):
        for uu in U: f.put(GROUP, uu, G3); [above(b, f, ONE, uu, q, use="lab") for q in (S2, S1, S0)]
    w.band(8.145, BELT, TAN, tint=TT, tol=(0, .03, .2), min_out=(0, .03, .3)); w.band(GZ - .52 - .31, BED, ST, tint=WT, tol=(0, .04, .2), min_out=(0, .05, .3))
    b.note("Mathematics and Science Center: the south-west end, the courtyard, the recess between bar and arm and the back of the bar have no photographs; windows continue the measured rhythm of the other sides. The door in the recess is assumed because a walk leads into it at floor level.")
    # joints in the stucco of the front
    with F.on() as p:
        J = lambda x0, x1, z0, z1: p.quad((x0, -.003, z0), (x1, -.003, z0), (x1, -.003, z1), (x0, -.003, z1), ST, tint=70, lod=FINE)
        for z in (10.82, 7.04, 6.255, 3.89, 2.48, 1.65):
            for x0, x1 in ((.02, u(.03) if z < 8 else F.L - .02),) if z > 6 else ((.02, u(ARCH) - 1.68), (u(ARCH) + 1.68, u(.03))): J(x0, x1, z - .006, z + .006)      # not across the arch
        cut = [.02] + [u(x) + d for x in sorted(singles + [ARCH]) for d in ((-.82, .82) if x != ARCH else (-1.68, 1.68))] + [u(.03)]
        for x0, x1 in zip(cut[::2], cut[1::2]): J(x0, x1, -.671, -.659)
        for q in (-1, 1): J(u(ARCH + q * 1.72) - .006, u(ARCH + q * 1.72) + .006, 6.26, 8.14)
        with p.at(u(-3.0), -.02, 10.55) as q: q.camera("dome")
    frugal((RT, CT_, SW, SE, SB, N3, N4, N5))
    eaves(b, EAVE, MAIN, GZ, [(F, u(K(0)) - P0 / 2, 25, 1), (RT, 2.03 - P0 / 2, 12, 0), (SB, side(2.03 + P0 * 5) - P0 / 2, 13, 0), (SE, AE - arm[0] - P0 / 2, 18, 0), (CT_, arm[-1] - AY, 18, 0), (SW, SW.L / 2 - 3 * P0, 13, 0), (BK, 1.4, 11, 0), (N5, .8, 5, 0)])
    for x in (-33.05, -23.0, -12.94, -2.68): spout(F, u(x), GZ, -1.7)
    for f, uu, ft in ((RT, 20.45, 7.9), (RT, .32, 7.9), (SB, side(7.06), -6), (SE, AE - 45.4, -13), (SE, AE - 32.0, -13), (CT_, 45.4 - AY, -6.4), (CT_, 32.0 - AY, -6.4)): spout(f, uu, GZ, ft)
    return w


def roofs(b):
    kerb = lambda top, sink: [stage(pitch=26.25, to=top), stage(run=.02, rise=.21, mat=GM), stage(run=.25, rise=.0, mat=GM), stage(run=.02, rise=-sink, mat=GM)]
    ring = offset_ring([(XL - OV, -OV), (XR + OV, -OV), (XR + OV, 22.42), (XL - OV, 22.42)], -.08)
    r = b.roof(ring, z=GZ + .04, stages=kerb(16.25, .9), deck="roof_membrane", tint=RT_, tiles=False, name="bar")      # the gutter hides the ends of the tiles from the street
    pits = [[(-28.5, 31.8), (-20.0, 31.8), (-20.0, 34.6), (-28.5, 34.6)], [(-28.6, 45.0), (-19.7, 45.0), (-19.7, 48.8), (-28.6, 48.8)]]
    a = b.roof(offset_ring([(AL - OV, 23.82), (AR + OV, 23.82), (AR + OV, AE + OV), (AL - OV, AE + OV)], -.08), z=GZ + .04, stages=[stage(pitch=26.25, to=16.95)], deck="roof_membrane", tint=RT_, holes=pits, tiles=False, caps=False, name="arm")
    for q in pits: well(b, a, q, 12.33)
    b.box(-25.4, -19.72, 46.1, 48.4, 12.33, 13.9, "hvac", skip="D", lod=MID); b.box(-28.0, -26.0, 39.6, 43.0, 16.95, 17.32, "roof_membrane", skip="D", lod=MID)
    b.roof([(NL - OV, 14.24), (NR + OV, 14.24), (NR + OV, 31.5), (NL - OV, 31.5)], z=GZ + .04, pitch=26.25, gables=[0, 2], tiles=False, tint=RT_, name="neck")
    # lightning rods along the kerb
    for x, y in [(x, y) for y in (7.3, 13.4) for x in (-29.9, -24.2, -18.5, -12.8, -2.75)]: b.pipe([(x, y, 16.4), (x, y, 16.92)], .009, "aluminium", n=(3, 0, 0), caps=False)
    return r


def dome(b):
    """Observatory of the physics department: a sphere of 5.92 m by lidar and by its outline in the photographs (2 to 4 cm), 36 seams, shutter over the crown."""
    R0, th, w0 = 2.96, 8.0, .98; rad = np.radians
    b.box(-12.9, -9.8, 11.5, 14.2, 15.5, 16.8, "roof_membrane", skip="D")
    with b.at(-7.87, 10.61, 0, tint=122) as p:
        p.revolve(Profile(2.80, 15.4).to(2.97, 17.75).to(2.62, 19.25).to(1.60, 20.36).to(0, 20.83), GM, n=(0, 0, 7), caps=False, lod=FAR)      # drum and sphere in one from afar
        p.revolve(Profile(2.80, 15.4).to(2.80, 17.57), GM, n=(36, 18, 0), caps=False, lod=MID); p.revolve(Profile(2.80, 17.56).to(2.90, 17.57).to(2.90, 17.85).to(2.85, 17.88), GM, n=(36, 18, 0), caps=False, lod=MID)
        p.dome(R0, R0, GM, z=17.87, n=(36, 18, 8), seg=9, lod=MID)
        P = lambda a, e, r: (r * np.cos(e) * np.cos(a), r * np.cos(e) * np.sin(a), 17.87 + r * np.sin(e)); d = np.array([np.cos(rad(th)), np.sin(rad(th))]); el = rad(np.linspace(0, 84, 8))
        for k in range(36):
            a = rad(-91.4 + 10 * k); h = .026 / R0
            stop = next((e for e in el if abs(np.cos(e) * np.sin(a - rad(th))) * R0 < w0 - .1 and np.cos(a - rad(th)) > -.75 - e), el[-1]); E = np.linspace(0, stop, 7) if stop > .01 else ()
            for e0, e1 in zip(E, E[1:]):
                c0, c1 = h / max(np.cos(e0), .12), h / max(np.cos(e1), .12); p.quad(P(a - c0, e0, R0 - .01), P(a, e0, R0 + .045), P(a, e1, R0 + .045), P(a - c1, e1, R0 - .01), GM, tint=100, lod=FINE); p.quad(P(a, e0, R0 + .045), P(a + c0, e0, R0 - .01), P(a + c1, e1, R0 - .01), P(a, e1, R0 + .045), GM, tint=100, lod=FINE)
            for e0, e1 in zip(E[::3], E[3::3]): p.quad(P(a - h, e0, R0 + .02), P(a + h, e0, R0 + .02), P(a + h, e1, R0 + .02), P(a - h, e1, R0 + .02), GM, tint=60, lod=(1,))
            q = rad(k * 10 + 3); p.quad((2.803 * np.cos(q - .006), 2.803 * np.sin(q - .006), 15.6), (2.803 * np.cos(q + .006), 2.803 * np.sin(q + .006), 15.6), (2.803 * np.cos(q + .006), 2.803 * np.sin(q + .006), 17.56), (2.803 * np.cos(q - .006), 2.803 * np.sin(q - .006), 17.56), GM, tint=40, lod=FINE)
        # shutter: a band along the great circle toward the north, the upper half on rails, below it the drop door
        def band(e0, e1, r, w, n, mat, tint, lod=ALL, m=5):
            if lod is ALL: [band(e0, e1, r + (.06 if l == 2 else 0), w, max(1, n // k), mat, tint, (l,), m) for l, k, m in ((0, 1, 5), (1, 2, 3), (2, 3, 2))]; return
            E = rad(np.linspace(e0, e1, n + 1)); V = np.linspace(-w, w, m); G = np.array([[(d[0] * np.cos(e) * np.sqrt(r * r - v * v) - d[1] * v, d[1] * np.cos(e) * np.sqrt(r * r - v * v) + d[0] * v, 17.87 + np.sin(e) * np.sqrt(r * r - v * v)) for e in E] for v in V]); p.grid(G, mat, tint=tint, lod=lod)
            I = np.array([[(d[0] * np.cos(e) * np.sqrt(q * q - w * w) - d[1] * v, d[1] * np.cos(e) * np.sqrt(q * q - w * w) + d[0] * v, 17.87 + np.sin(e) * np.sqrt(q * q - w * w)) for e in E] for q in (R0 - .03, r) for v in (-w, w)]); L0, R1, L1, R2 = I
            if lod == (2,): return                                                       # the 5 to 15 cm of its edges do not show from afar
            for i in range(n): p.quad(L0[i], L1[i], L1[i + 1], L0[i + 1], mat, tint=tint, lod=lod); p.quad(R1[i + 1], R2[i + 1], R2[i], R1[i], mat, tint=tint, lod=lod)
            p.quad(L0[0], R1[0], R2[0], L1[0], mat, tint=tint, lod=lod); p.quad(L1[-1], R2[-1], R1[-1], L0[-1], mat, tint=tint, lod=lod)
        band(32, 127, R0 + .15, w0, 10, GM, 134); band(-2, 33, R0 + .05, w0 - .09, 4, GM, 118); band(-1, 40, R0 + .022, w0 + .02, 4, "paint_charcoal", 60, FINE)


# ================================================================================================ main entrance
def entrance(b, w):
    F = w.front; u = ARCH - XL; f0 = -1.54; zc = 4.63; r = 1.198
    n = F.recess(Void(2 * r, zc - f0 + r, shape="round", depth=.50, reveal=ASH, surround=(RING, PK), segs=(28, 12, 6)), u, f0, mat=ASH); c = n.L / 2
    D = Door(1.99, 6.165 + 1.0, shape="round", leaves=2, leaf=Leaf("gg", (.716,), cols=2, stile=.11, kick=.27, handle="long", plate=False), fan=Fan(rings=((.515, .075),), spokes=((0, 1, 2, .075),), n=20), frame=.07, mullion=.075, mat=WH, depth=.12, use="lobby", segs=(28, 12, 6), reveal=ASH,
             extra=lambda p: [rebate(p, (-.925, 0, .925), .173, 3.12), p.box(-.93, .93, .11, .18, 3.06, 3.19, WH, skip="B", lod=FINE), p.letters("400", .10, "paint_grey", z=3.075, y=.105, font="DejaVu Sans")])
    D.div_z = [3.125, 3.99, 4.73, 5.45]
    for j in range(1, 5): D.lights[(0, j)] = Fixed(4, 1, stile=0, muntin=.075)
    n.put(D, c, f0)
    with F.on(u) as p:
        o = [(np.cos(t) * (r + .43), zc + np.sin(t) * (r + .43)) for t in np.linspace(0, np.pi, 29)]; p.surround([(r + .43, f0)] + o + [(-r - .43, f0)], Profile(.095, 0).to(.095, .02).to(0, .02).to(0, 0), ASH, tint=DT, lod=FINE, y=.0, min_out=(0, 0, 0))
        for t in np.radians([30, 60, 90, 120, 150]): c0, s0 = np.cos(t), np.sin(t); e = .005; q = lambda rr, k: (c0 * rr - s0 * k * e, -.0765, zc + s0 * rr + c0 * k * e); p.quad(q(r + .05, -1), q(r + .385, -1), q(r + .385, 1), q(r + .05, 1), CU, tint=90, lod=FINE)
        for z in (4.70, 3.52, 2.34, 1.16, -.01, -1.18):
            for q in (-1, 1): x0, x1 = sorted((q * (r + .05), q * (r + .385))); p.quad((x0, -.0765, z - .005), (x1, -.0765, z - .005), (x1, -.0765, z + .005), (x0, -.0765, z + .005), CU, tint=90, lod=FINE)
        # tablet with the name in small capitals, spaced as on tour_10002
        for k in range(5): x = -3.048 + k * 1.2192; p.box(x + .002, x + 1.2172, -.035, 0, 7.0, 7.46, MW, skip="B", tint=(62, 76, 66, 80, 70)[k], lod=FINE)
        p.box(-3.048, 3.048, -.035, 0, 7.0, 7.46, MW, skip="B", tint=70, lod=(1,))
        for t, h, x0, x1 in (("M", .20, -2.272, -2.075), ("ATHEMATICS", .155, -2.052, -.511), ("&", .19, -.317, -.085), ("S", .20, .047, .165), ("CIENCE", .155, .192, 1.071), ("C", .20, 1.215, 1.366), ("ENTER", .155, 1.392, 2.188)): p.letters(t, h, "sign_dark", x=(x0 + x1) / 2, z=7.115, width=x1 - x0, y=-.039)
        # marble plaques with half-round lamps
        for q0 in (-1, 1):
            with p.at(q0 * 2.29, 0) as q:
                q.box(-.22, .22, -.03, 0, -.40, .72, MW, skip="B", tint=60, lod=MID); q.revolve(Profile(.06, .44).to(.13, .47).to(.175, .54).to(.19, .64).to(.16, .64), WH, n=(16, 8, 0), arc=(180, 360), lod=MID); q.poly([(np.cos(t) * .16, np.sin(t) * .16, .63) for t in np.radians(np.linspace(180, 360, 9))], "lamp_glow", lod=FINE); q.mark("light", 0, -.15, .75, light="spot")
        with p.at(-2.13, 0, -.54) as q: q.disc(0, 0, 0, .075, .02, "aluminium", 12)


# ================================================================================================ terrace on the street
T_FRONT, T_PIER, T_Z = -6.49, -9.18, lambda y: -1.54 + .0148 * y
RAIL, TP, TB, TC = -.455, .85, -1.473, -.88                                                # rail; pitch, foot and head of the balusters (tour_10008, tour_10014, Science-1: 2 cm)
BR, BL, X0, XC, X1 = 4.03, -11.275, -36.4, 4.37, 4.61                                      # middle of the first baluster right and left; left end, notch and corner at the right end


def tblock():
    """Solid baluster of cast stone: a T standing out of sunk strips on both faces. Origin at the foot of its front, 0.62 wide, 0.48 deep."""
    p = Part(); a, c, h, t, d = .31, .1435, TC - TB, .408, .03
    for y, k in ((0, 1), (.48, -1)):
        P = [(-c, 0), (c, 0), (c, t), (a, t), (a, h), (-a, h), (-a, t), (-c, t)]; p.poly([(k * x, y, z) for x, z in P], ASH, lod=FINE)
        for q in (-1, 1): x0, x1 = sorted((q * c, q * a)); yy = y + k * d; e = [(x0, yy, 0), (x1, yy, 0), (x1, yy, t), (x0, yy, t)]; p.quad(*(e if k > 0 else e[1::-1] + e[:1:-1]), ASH, tint=100, lod=FINE); A = [(q * c, y, 0), (q * c, y, t), (q * c, yy, t), (q * c, yy, 0)]; p.quad(*(A if q * k < 0 else A[::-1]), ASH, tint=60, lod=FINE); B = [(x0, y, t), (x0, yy, t), (x1, yy, t), (x1, y, t)]; p.quad(*(B if k > 0 else B[::-1]), ASH, tint=50, lod=FINE)
    for q in (-1, 1): e = [(q * a, 0, 0), (q * a, .48, 0), (q * a, .48, h), (q * a, 0, h)]; p.quad(*(e if q > 0 else e[::-1]), ASH, tint=96, lod=FINE)
    p.box(-a, a, 0, .48, 0, h, ASH, skip="DT", lod=(1,)); return p


COPING = Profile(.06, 0).to(.06, .08).to(.035, .10)


def coping(b, path, z, inner=.54, h=.10, closed=False):
    """Coping along a path on the outer face: dark weathered edge, light top."""
    k = h / .10; b.sweep(path, Profile(0, 0).to(.06, 0).to(.06, .078 * k), ASH, z=z, tint=62, closed=closed, caps=False, lod=MID, tol=(0, 0, .1), min_out=(0, 0, 0)); b.sweep(path, Profile(.06, .078 * k).to(.035, h).to(-inner + .025, h).to(-inner, .078 * k).to(-inner, 0), ASH, z=z, tint=150, closed=closed, caps=False, lod=MID, tol=(0, 0, .1), min_out=(0, 0, 0))


CORNER_WALL = False                                                                        # for a later version, together with the ground there


def terrace(b, w):
    pave = "step_stone"; right, left = ARCH + 2.355, ARCH - 2.355; yb = T_FRONT + .48; er, el = BR - 10 * TP - .31, BL + .345  # ends of the balustrades beside the steps
    with b.at(tint=CT):
        # retaining walls with their courses: base course, half-round, string
        R_ = [(er - .17, T_FRONT), (XC, T_FRONT), (XC, T_FRONT + .07), (X1, T_FRONT + .07), (X1, -2.4)]; L_ = [(X0, -.02), (X0, T_FRONT), (el + .17, T_FRONT)]
        b.box(er - .17, XC, T_FRONT, yb, -7.5, TB, ASH, skip="D", collide=True, bevel=0); b.box(XC - .24, X1, T_FRONT + .07, -2.4, -8.5, TC, ASH, skip="DB", collide=True, bevel=0); b.box(X0, el + .17, T_FRONT, yb, -7.5, TB, ASH, skip="D", collide=True, bevel=0); b.box(X0, X0 + .48, yb, 0, -7.5, TC, ASH, skip="D", collide=True, bevel=0)
        for P in (R_, L_):
            b.sweep(P, Profile().by(.02).by(0, .184).back(), ASH, z=-1.657, lod=FINE); b.sweep(P, Profile().torus(.168, .06), ASH, z=-1.825, lod=MID, tol=(0, .02, .1), min_out=(0, 0, 0)); b.sweep(P, Profile().by(.02).by(0, .10).back(), ASH, z=-2.23, lod=FINE)
            for k in range(1, 40):  # joints between the stones
                x = P[0][0] + .55 + 1.0 * k if P is R_ else P[-1][0] - .55 - 1.0 * k
                if x < min(XC, P[-1][0]) - .2 and x > X0 + .3: b.quad((x, T_FRONT - .003, -2.23), (x + .008, T_FRONT - .003, -2.23), (x + .008, T_FRONT - .003, -1.82), (x, T_FRONT - .003, -1.82), ASH, tint=20, lod=FINE)
        T = tblock(); xs = [BR - TP * k for k in range(11)] + [BL - TP * k for k in range(30)]
        for x in xs:
            with b.at(x, T_FRONT, TB) as p: p.put(T, tint=CT)
        for x0, x1 in ((er - .06, XC), (X0, el + .06)): b.quad((x0, T_FRONT - .06, TC), (x0, yb + .06, TC), (x1, yb + .06, TC), (x1, T_FRONT - .06, TC), ASH, tint=60, lod=MID)
        for x0, x1 in ((er, XC), (X0, el)):      # from afar the row closes to a parapet
            b.box(x0, x1, T_FRONT, yb, TB, TC, ASH, skip="DT", tint=92, lod=FAR, bevel=0); b.box(x0 - .06, x1 + .06, T_FRONT - .06, yb + .06, TC, TC + .1, ASH, skip="DB", tint=110, lod=FAR, bevel=0)
        coping(b, [(er - .06, T_FRONT), (XC + .001, T_FRONT), (XC + .001, T_FRONT + .06), (X1, T_FRONT + .06), (X1, -2.4)], TC); coping(b, [(X0, -.02), (X0, T_FRONT), (el + .06, T_FRONT)], TC)
        for x, e in ((er - .06, -1), (el + .06, 1)): b.quad(*[(x, yy, zz) for yy, zz in (((T_FRONT - .06, TC), (yb + .06, TC), (yb + .06, TC + .1), (T_FRONT - .06, TC + .1)) if e > 0 else ((yb + .06, TC), (T_FRONT - .06, TC), (T_FRONT - .06, TC + .1), (yb + .06, TC + .1)))], ASH, tint=80, lod=MID)
        b.collide_box(er, X1, T_FRONT, yb, -1.6, -.4); b.collide_box(X0, el, T_FRONT, yb, -1.6, -.4)
        # the two piers beside the steps: sunk strips at their ends, like the balusters
        for a in (right, left - 2.07):
            c, y0, y1, d = a + 2.07, T_PIER, T_PIER + 1.12, .03; b.box(a, c, y0 + d, y1, -4.2, -.92, ASH, skip="D", collide=True, bevel=0); b.box(a, c, y0, y0 + d, -1.07, -.92, ASH, skip="BT", lod=MID, bevel=0); b.box(a + .24, c - .24, y0, y0 + d, -1.465, -1.07, ASH, skip="BDT", lod=MID, bevel=0); b.box(a, c, y0, y0 + d, -4.2, -1.465, ASH, skip="BD", lod=MID, bevel=0)
            ring = [(a, y1), (a, y0), (c, y0), (c, y1)]; b.sweep(ring, Profile().by(.018).by(0, .175).back(), ASH, z=-1.64, lod=FINE); coping(b, ring, -.92, inner=.5, h=.155, closed=True); b.quad((a + .44, y0 + .44, -.766), (c - .44, y0 + .44, -.766), (c - .44, y1 - .44, -.766), (a + .44, y1 - .44, -.766), ASH, tint=150, lod=MID)
            for x, e in ((a - .002, -1), (c + .002, 1)):
                for z in (-1.07, -1.465): g = [(x, y0, z - .006), (x, y1, z - .006), (x, y1, z + .006), (x, y0, z + .006)]; b.quad(*(g if e > 0 else g[::-1]), ASH, tint=20, lod=FINE)
            x = (a + c) / 2; b.quad((x, y0 - .002, -3), (x + .008, y0 - .002, -3), (x + .008, y0 - .002, -.93), (x, y0 - .002, -.93), ASH, tint=30, lod=FINE)
        # right: closed cheek and a planter; left: planter in front of the ramp
        b.box(right + .10, right + .58, T_PIER + 1.12, T_FRONT, -3.4, TC, ASH, skip="DF", collide=True, bevel=0); coping(b, [(right + .10, T_FRONT), (right + .10, T_PIER + 1.18)], TC); b.quad((right + .64, T_FRONT, TC), (right + .04, T_FRONT, TC), (right + .04, T_FRONT, TC + .1), (right + .64, T_FRONT, TC + .1), ASH, tint=80, lod=MID); b.quad((right + .58, T_PIER + 1.12, TC + .0005), (right + .64, T_PIER + 1.12, TC + .0005), (right + .64, T_FRONT, TC + .0005), (right + .58, T_FRONT, TC + .0005), ASH, lod=FINE)
        for a, c, y0, y1, end in ((right + 2.07, right + 4.07, T_PIER, T_FRONT, 1), (left - 4.155, left - 2.07, T_PIER, -8.1, -1)):
            b.box(a, c, y0, y0 + .32, -3.9, -1.555, ASH, skip="D" + ("L" if end > 0 else "R"), collide=True, bevel=0); q = c - .32 if end > 0 else a; b.box(q, q + .32, y0 + .32, y1, -3.9, -1.555, ASH, skip="DFB", collide=True, bevel=0)
            P = [(a, y0), (c, y0), (c, y1)] if end > 0 else [(a, y1), (a, y0), (c, y0)]; b.sweep(P, Profile().by(.02).by(0, .10).back(), ASH, z=-1.655, tint=86, lod=FINE); b.sweep(P, Profile().by(.02).by(0, .104).back(), ASH, z=-2.36, lod=FINE)
            b.quad((a, y0 + .3, -1.60), (c, y0 + .3, -1.60), (c, y1, -1.60), (a, y1, -1.60), "step_concrete", tint=10, lod=MID)
            for x in ((a + .99,) if end > 0 else (c - 1.04,)): b.quad((x, y0 - .002, -3.4), (x + .008, y0 - .002, -3.4), (x + .008, y0 - .002, -1.66), (x, y0 - .002, -1.66), ASH, tint=20, lod=FINE)
        b.box(left - 4.155, left - 2.07, -8.35, -8.1, -3.4, -1.555, ASH, skip="D", bevel=0, lod=MID)
    # steel pickets between the balusters, one rod through them, rail and posts on every second baluster
    for xa, n, d in ((BR, 11, -1), (BL, 30, -1)):
        for k in range(n - 1): x = xa + d * TP * (k + .5); b.box(x - .023, x + .023, T_FRONT + .22, T_FRONT + .26, TB, TC, DK, skip="TD", lod=FINE, bevel=0)
    for x0, x1 in ((er, BR), (BL - 29 * TP, BL)): b.pipe([(x0, T_FRONT + .24, -1.20), (x1, T_FRONT + .24, -1.20)], .008, DK, n=(3, 0, 0), caps=False)
    y = T_FRONT + .24
    b.pipe([(BR - 10 * TP - .1, y, RAIL), (XC, y, RAIL), (XC, -2.6, RAIL)], .021, DK, n=(6, 3, 0)); b.pipe([(BL + .1, y, RAIL), (X0 + .24, y, RAIL), (X0 + .24, -.05, RAIL)], .021, DK, n=(6, 3, 0))
    for x, yy in [(BR - 2 * TP * k, y) for k in range(6)] + [(BL - 2 * TP * k, y) for k in range(15)] + [(XC, -4.6), (XC, -2.8), (X0 + .24, -4.4), (X0 + .24, -2.4), (X0 + .24, -.5)]: b.box(x - .023, x + .023, yy - .012, yy + .012, -.79, RAIL, DK, skip="TD", lod=FINE, bevel=0)
    # paving; on the right it runs under the drum
    ring = [(X0, 0), (X0, yb), (el + .12, yb), (el + .12, -8.04), (left, -8.04), (left, -7.9), (right, -7.9), (right, yb), (XC - .1, yb), (XC - .1, -2.2), (-.45, 0)]
    b.poly([(x, y, T_Z(y)) for x, y in ring], pave, tint=70)
    for a, c, y0, y1 in ((X0, XC, yb, 0), (el + .1, right, -8.3, yb)): b.collide_quad((a, y0, T_Z(y0)), (c, y0, T_Z(y0)), (c, y1, T_Z(y1)), (a, y1, T_Z(y1)))
    # two granite steps, brick apron (heights as the ground was measured, fixed: the ground is cut to it), handrails of flat bar, ramp behind the left planter
    b.box(left, right, -8.32, -7.9, -2.4, T_Z(-7.9), "granite", skip="DB"); b.box(left, right, -8.72, -8.32, -2.4, -1.835, "granite", skip="DB")
    xs, ys = np.linspace(left - .1, right + .1, 6), np.linspace(-12.2, -8.72, 5)
    Z = ((-2.078, -2.064, -2.055, -2.032, -1.991), (-2.111, -2.165, -2.167, -2.112, -2.001), (-2.141, -2.188, -2.220, -2.150, -1.979), (-2.159, -2.183, -2.207, -2.147, -1.996), (-2.172, -2.168, -2.144, -2.092, -1.986), (-2.180, -2.178, -2.071, -2.037, -1.930))
    D = np.array([[(x, yy, z) for yy, z in zip(ys, q)] for x, q in zip(xs, Z)]); b.grid(D, "paver_herring", uv=D[..., :2], lod=MID); b.poly([(xs[0], ys[0], Z[0][0]), (xs[-1], ys[0], Z[-1][0]), (xs[-1], ys[-1], Z[-1][-1]), (xs[0], ys[-1], Z[0][-1])], "paver_herring", lod=FAR)
    g = -2.0; b.collide_quad((left, -9.0, g), (right, -9.0, g), (right, -8.28, T_Z(-8.3)), (left, -8.28, T_Z(-8.3)))
    for q in (-.83, .74):
        x = ARCH + q; b.bar([(x, -8.12, -.775), (x, -8.28, -.775), (x, -9.74, -1.10), (x, -9.94, -1.10)], .055, .028, "paint_black"); b.collide_box(x - .03, x + .03, -9.9, -8.2, -2, -.9)
        for yy, z0, z1 in ((-8.2, -1.75, -.79), (-9.88, -2.3, -1.11)): b.box(x - .024, x + .024, yy - .024, yy + .024, z0, z1, "paint_black", skip="TD", bevel=0, lod=MID)
    # the garden wall that holds the lawn at the south-east corner is drawn by the ground and ends 1.2 m before the house; the ground closes the step with a bare face. True: its last piece in granite, and a broad pier over the corner of the lawn
    if CORNER_WALL: b.garden_wall([(-37.70, -6.171), (-36.62, -5.926)], -3.58, "granite_ashlar", thick=.35, base=-5.5, coping=.08, coping_mat=ASH, over=.04, ends=False)
    if CORNER_WALL: b.box(-36.97, X0 + .01, -6.13, -4.30, -5.5, -3.66, "granite_ashlar", skip="DRT", collide=True, bevel=0); b.box(-37.01, X0 + .01, -6.17, -4.26, -3.66, -3.575, ASH, skip="R", bevel=.012)
    e = -17.4; b.ramp((el + .12, -7.3, T_Z(-7.3) + .002), (e, -7.3, -2.25), 1.45, "paver_herring", curb=0, rail=dict(kind="pipe", rails=2, mat="paint_black", h=.9))


# ================================================================================================ drum of the planetarium
COURSE = .4375


def arc_wall(b, a0, a1, r, z0, z1, mat, step=4.0, tint=None, lod=ALL):
    """Piece of a cylinder round the drum's axis."""
    for l, st in ((0, step), (1, 9.0), (2, 20)):
        if l not in lod: continue
        n = max(1, int(np.ceil((a1 - a0) / st))); t = np.radians(np.linspace(a0, a1, n + 1)); b.grid(np.stack([np.stack([CX + r * np.cos(t), CY + r * np.sin(t), np.full(n + 1, z)], -1) for z in (z0, z1)], 1), mat, tint=tint, lod=(l,))


def courses(b, a0, a1, z0, z1, bond=8.3):
    """Joints of the ashlar: courses of 0.4375 m, blocks of 1.2 m in half bond, drawn on the facets of the wall itself."""
    k0, k1 = int(np.ceil((z0 - .27) / COURSE)), int(np.floor((z1 - .27) / COURSE)); q = 14
    for k in range(k0, k1 + 1): z = .27 + k * COURSE; arc_wall(b, a0, a1, RA + .003, max(z - .005, z0), min(z + .005, z1), ASH, tint=q, lod=FINE)
    for k in range(k0 - 1, k1 + 1):
        lo, hi = max(.27 + k * COURSE, z0), min(.27 + (k + 1) * COURSE, z1)
        for a in np.arange(np.ceil(a0 / bond) * bond + (k % 2) * bond / 2 - bond, a1, bond):
            if a > a0 + .6 and a < a1 - .6 and hi - lo > .05: c, e = np.radians(a), .005 / RA; b.quad(*[(CX + (RA + .004) * np.cos(t), CY + (RA + .004) * np.sin(t), z) for t, z in ((c - e, lo), (c + e, lo), (c + e, hi), (c - e, hi))], ASH, tint=q, lod=FINE)


def jamb(b, a, r0, r1, z0, z1, mat, face):
    """Radial face at angle a between two radii; face = +1 looks toward larger angles."""
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); p, q = (CX + r0 * c, CY + r0 * s), (CX + r1 * c, CY + r1 * s); p, q = (p, q) if face < 0 else (q, p)
    b.quad((*p, z0), (*q, z0), (*q, z1), (*p, z1), mat)


def ledge(b, a0, a1, r0, r1, z, mat, up=True):
    """Level ring sector between two radii."""
    n = max(1, int((a1 - a0) / 4)); t = np.radians(np.linspace(a0, a1, n + 1)); o = np.c_[CX + r1 * np.cos(t), CY + r1 * np.sin(t)]; i = np.c_[CX + r0 * np.cos(t), CY + r0 * np.sin(t)]
    for k in range(n): q = [(*o[k], z), (*o[k + 1], z), (*i[k + 1], z), (*i[k], z)]; b.quad(*(q if up else q[::-1]), mat, lod=MID)


def ringband(b, a0, a1, prof, mat, mid=None, far=None, n=(90, 40, 18), tint=None):
    """Moulding round the drum, with as many facets as its wall; prof = (radius, height), from the bottom up; mid, far: plainer ones for the other two stages (0: none)."""
    with b.at(CX, CY) as p:
        for l, q in enumerate((prof, prof if mid is None else mid, (mid or prof) if far is None else far)):
            if q: p.revolve(q, mat, n=n, arc=(a0, a1), lod=(l,), caps=False, tint=tint, tol=(0, 0, 0))


def drum(b):
    with b.at(tint=DT): _drum(b)


def _drum(b):
    A0, A1 = -133.0, 100.0; H0 = -132.0
    # upper cylinder, coping, copper edge, roof
    arc_wall(b, A0, A1, R, 2.40, 7.66, ST, tint=WT); ringband(b, A0, A1, Profile(R, 7.66).to(R + .05, 7.66).to(R + .05, 7.82).to(R + .015, 7.84), ASH, tint=DT, mid=Profile(R, 7.66).to(R + .05, 7.66).to(R + .05, 7.85), far=0)
    ringband(b, A0, A1, Profile(R + .015, 7.84).to(R + .02, 7.96).to(R + .06, 7.98).to(R + .06, 8.03).to(R - .25, 8.05).to(R - .25, 7.8), CU, tint=CUT, mid=Profile(R + .05, 7.85).to(R + .06, 8.03).to(R - .25, 8.05).to(R - .25, 7.8), far=Profile(R + .05, 7.66).to(R + .06, 8.03).to(R - .25, 8.05))
    with b.at(CX, CY) as p: [p.poly([(np.cos(t) * (R - .2), np.sin(t) * (R - .2), 7.82) for t in np.radians(np.linspace(0, 360, k + 1)[:-1])], "roof_membrane", lod=(l,)) for l, k in enumerate((32, 18, 14))]
    for z in (6.27, 4.10): arc_wall(b, A0, A1, R + .003, z - .007, z + .007, ST, tint=70, lod=FINE)
    for a in (-118.7, -63.7, -58.3): arc_wall(b, a - .05, a + .05, R + .003, 4.1, 7.6, ST, tint=70, lod=FINE)
    # canopy ring of copper on the wall, its frieze, parapet over the closed ashlar
    can = Profile(R + .03, 2.46).to(R + .03, 2.75).to(8.80, 2.76).to(8.80, 3.02).to(8.70, 3.05).to(8.70, 3.09).to(8.42, 3.17).to(8.42, 3.21).to(R + .01, 3.36)
    ringband(b, H0, 64, can, CU, tint=CUT, mid=Profile(R - .02, 2.46).to(8.80, 2.76).to(8.80, 3.02).to(8.42, 3.19).to(R - .02, 3.36), far=Profile(R - .02, 2.46).to(8.80, 2.76).to(8.80, 3.02).to(R - .02, 3.36))
    par = lambda a0, a1: (ringband(b, a0, a1, Profile(R, 3.22).to(RA, 3.22).to(RA, 3.96).to(RA + .05, 3.96).to(RA + .05, 4.06).to(R, 4.08), ASH, mid=Profile(R, 3.22).to(RA, 3.22).to(RA + .04, 4.06).to(R - .02, 4.08), far=Profile(RA, 3.1).to(RA + .04, 4.06).to(R - .02, 4.08)))
    par(H0, -88.8); par(-63.4, -57.2); [jamb(b, a, R, RA, 3.22, 4.06, ASH, e) for a, e in ((-88.8, 1), (-63.4, -1), (-57.2, 1))]
    # closed ashlar on the left, piers, recesses above the ledge
    arc_wall(b, H0, -88.7, RA, -2.66, 2.76, ASH); jamb(b, -88.7, R, RA, -1.35, 2.76, ASH, 1); jamb(b, H0, R - 2, RA, -7.5, 4.0, ASH, -1)
    arc_wall(b, -63.1, -57.1, RA, -1.35, 2.76, ASH); jamb(b, -63.1, R, RA, -1.35, 2.76, ASH, -1); jamb(b, -57.1, R, RA, -1.35, 2.76, ASH, 1)
    arc_wall(b, -88.7, 58, R, -1.40, 2.46, ST, tint=WT); arc_wall(b, 57.4, 73.4, R, -9, 2.46, ST, tint=WT); ledge(b, 33.5, 58, R - .75, R, -1.40, ST, up=False); jamb(b, 34.9, R - .7, RA, -2.66, -1.36, ASH, 1); courses(b, H0, -88.7, -2.66, 2.76); courses(b, -63.1, -57.1, -1.35, 2.76); courses(b, H0, -57.1, -8, -2.66)
    # ledge and band run round everything down to the lower openings
    ringband(b, -88.7, 34.9, Profile(R - .7, -2.66).to(RA, -2.66).to(RA, -1.50).to(RA + .08, -1.49).to(RA + .08, -1.36).to(R, -1.35), ASH, mid=Profile(R - .7, -2.66).to(RA + .01, -2.66).to(RA + .08, -1.36).to(R - .02, -1.35))
    arc_wall(b, H0, -57.1, RA, -8, -2.66, ASH)
    ringband(b, H0, -64.0, Profile(RA, -4.09).to(RA + .05, -4.07).to(RA + .06, -4.0).to(RA + .04, -3.94).to(RA, -3.93), ASH, mid=0, far=0)
    # lower storey: a pier every 30 degrees, between them a column, a window and a splayed wall
    for c in (-30, 0, 30): arc_wall(b, c - 3.4, c + 2.9 + (2 if c == 30 else 0), RA, -8, -2.66, ASH); courses(b, c - 3.4, c + 2.9 + (2 if c == 30 else 0), -8, -2.66)
    for c in (-60, -30, 0, 30):
        l, r = c + 2.9 + (2 if c == 30 else 0), c + 26.6; back = R - .65; jamb(b, l, back, RA, -8, -2.66, ASH, 1); jamb(b, r, back, RA, -8, -2.66, ASH, -1) if c < 30 else None
        a, d, e = c + 12.6, c + 20.7, c + 25.3 if c < 30 else c + 27.5; pt = lambda g, rr: (CX + rr * np.cos(np.radians(g)), CY + rr * np.sin(np.radians(g)))
        g = b.walls([pt(l - 1, back), pt(a - .4, back), pt(d + .2, back), pt(e, R + (.0 if c < 30 else 0))], z1=-2.60 if c < 30 else -1.39, z0=-9, mat=ST, tint=WT, closed=False, name="drum foot", shadow=False); win = g[1]
        if c < 30: A, B = pt(e - .05, R), pt(r + .1, R); b.quad((*A, -9), (*B, -9), (*B, -2.60), (*A, -2.60), ST, tint=WT)      # from the splayed wall to the next pier: a slit of 18 cm let the lawn through
        win.put(Window(win.L - .10, 2.43, div_z=[.36], frame=.07, mullion=.05, mat=WH, depth=.05, use="lab", lod2=False), win.L / 2, -5.52)
        q = pt(c + 8.8, 8.17)
        with b.at(*q, tint=CUT) as p: post(p, -9, 2.74, r=.25)
        post_far(b, *q, -9, 2.74, c + 8.8, .27)
    # what stops a visitor: the closed ashlar, the piers, the wall that runs on to the atrium
    at_ = lambda g, rr: (CX + rr * np.cos(np.radians(g)), CY + rr * np.sin(np.radians(g))); stop = lambda L: [b.collide_quad((*p, -9), (*q, -9), (*q, 2), (*p, 2)) for p, q in zip(L, L[1:])]
    stop([at_(H0, R - 2), *[at_(g, RA) for g in np.linspace(H0, -57.1, 7)], at_(-57.1, R - .65)]); stop([at_(g, R) for g in (57.5, 65.5, 73.4)])
    for c in (-30, 0, 30): r, l = c - 3.4, c + 2.9 + (2 if c == 30 else 0); stop([at_(r, R - .65), at_(r, RA), at_((r + l) / 2, RA), at_(l, RA), at_(l, R - .65)])


def post(p, z0, z1, r=.285):
    """Round column clad in copper sheets: seams, a collar at the top."""
    p.revolve(Profile(r, z0).to(r, z1 - .10), CU, n=(16, 6, 0), caps=False); p.revolve(Profile(r, z1 - .10).to(r + .03, z1 - .09).to(r + .03, z1), CU, n=(16, 0, 0), caps=False, lod=FINE)
    z = z1 - 3.05
    while z > z0 + .5 and z > -6.0: p.revolve(Profile(r + .004, z - .006).to(r + .004, z + .006), DK, n=(10, 0, 0), caps=False, lod=FINE); z -= 3.05
    p.collide_box(-r, r, -r, r, max(z0, -7), max(z0, -7) + 3)


def post_far(p, x, y, z0, z1, out, r):
    """The same column at the far stage: two faces that meet towards the outside (out: direction in degrees)."""
    a, e, c = (np.array([x, y]) + r * np.array([np.cos(q), np.sin(q)]) for q in np.radians([out - 90, out, out + 90]))
    for u, v in ((a, e), (e, c)): p.quad((*u, z0), (*v, z0), (*v, z1), (*u, z1), CU, tint=CUT, lod=FAR)


# ================================================================================================ west wing
def wing(b):
    path = [W2B(WX0, WY0), W2B(WX1, WY0), W2B(WX1, WY1), W2B(WX0, WY1)]; z = GZ - DW; w = b.walls(path, z1=z - .49, mat=ST, tint=WT, below=1.2, name="wing"); N, WE, S, E = w; u = lambda x: x - WX0
    rows = ((TOP, S2, "office"), (ONE, S1, "classroom"), (ONE, S0, "lab"))
    for k in range(11):
        for win, v, use in rows + ((LOW, -9.5, "lab"),) * (k >= 5): above(b, N, win, u(W(k)), v, use=use); above(b, S, win, S.L - u(W(k)), v, use=use)
    for j in range(6):
        for win, v, use in rows + ((LOW, -9.5, "lab"),): above(b, WE, win, WE.L / 2 + (j - 2.5) * P0, v, use=use)
    for win, v, use in rows: above(b, E, win, WY1 - 3.71, v, use=use)
    frugal((N, WE, S, E)); w.band(2.69, STRING, TAN, tint=TT, tol=(0, .03, .2)); w.band(z - .52 - .31, BED, ST, tint=WT, tol=(0, .04, .2), min_out=(0, .05, .3))
    with N.on() as p:
        for v in (6.13, 3.88, 1.65, -.69, -2.92): p.quad((.02, -.003, v - .006), (N.L - .02, -.003, v - .006), (N.L - .02, -.003, v + .006), (.02, -.003, v + .006), ST, tint=70, lod=FINE)
        for v in (-5.49, -5.88): p.sweep([(0, 0), (7.2, 0)], Profile().by(.045).by(0, .07).to(0, .10), ASH, tint=CT, z=v, lod=MID)
    ring = [W2B(WX0 - OV, WY0 - OV), W2B(WX1 + OV, WY0 - OV), W2B(WX1 + OV, WY1 + OV), W2B(WX0 - OV, WY1 + OV)]
    eaves(b, ring, path, z, [(N, u(W(0)) - P0 / 2, 23, 1), (S, S.L - u(W(10)) - P0 / 2, 23, 0), (WE, WE.L / 2 - 3 * P0, 13, 0), (E, E.L / 2 - 3 * P0, 13, 0)])
    for x in (5.6, 15.66, 25.72, 35.77): spout(N, u(x), z, -8 if x < 9 else -13); spout(S, S.L - u(x), z, -8 if x < 9 else -13)
    pit = [[W2B(x0, y0), W2B(x1, y0), W2B(x1, y1), W2B(x0, y1)] for x0, x1, y0, y1 in ((8.5, 13.2, 9.4, 18.0), (27.4, 32.3, 9.4, 18.0))]
    r = b.roof(offset_ring(ring, -.08), z=z + .04, stages=[stage(pitch=26.49, to=12.5), stage(run=.02, rise=.21, mat=GM), stage(run=.25, rise=0, mat=GM), stage(run=.02, rise=-.05, mat=GM)], deck="roof_membrane", tint=RT_, holes=pit, tiles=False, name="wing")
    for q in pit: well(b, r, q, 8.13)
    with b.at(*W2B(29.2, 15.9), 8.13, rot=WR) as p: p.equipment(1.7, 1.7, 1.5)
    b.note("Mathematics and Science Center: south side and west end of the wing are not on any photograph; they repeat the measured north side.")
    return w


# ================================================================================================ atrium
def atrium(b):
    f0 = -6.12; low = [(10.80, 12.83), (10.80, 19.99), W2B(WX0, 2.5)]; back = [W2B(WX0, 7.0), W2B(-12.75, 7.0)]
    rise = [-5.10, -3.03, -2.70, -2.22, -1.39, -.61, 1.25, 2.33]; zs = [.27] + [z - f0 for z in rise]; h = zs[-1]
    def bay(w, m=.995): return Grid(w, h, [0] + zs, [[-m, m]] * 6 + [[-m, 0, m]] * 3, solid=(0, 3))
    g = b.walls([(7.82, 13.30), (7.82, 20.96), W2B(WX0, 5.4)], z1=2.70, z0=-7.5, mat=WH, closed=False, name="atrium front", shadow=False); L, N = g; c = lambda x: x + 9.255
    for x in (-7.345, -.43): N.put(bay(3.36), c(x), f0)
    N.put(bay(3.36), c(-3.885), f0)
    for y in (15.08, 18.80): L.put(bay(3.55, 1.02), y - 13.30, f0)
    # columns
    cols = [(8.5, 13.22), (8.5, 16.93)] + [W2B(x, 4.72) for x in (-9.08, -5.61, -2.16, 1.30)]
    for q in cols:
        with b.at(*q, tint=CUT) as p: post(p, -7.5, 2.31)
        post_far(b, *q, -7.5, 2.31, 0 if q[0] == 8.5 else WR - 90, .30)
    # low copper roof: fascia, sloping underside, standing seams
    edge = low; b.sweep(edge, Profile(0, 2.76).to(0, 3.05).to(.03, 3.06).to(.03, 3.12).to(-.10, 3.16), CU, tint=CUT, caps=False, min_out=(0, 0, 0))
    i1 = [(9.18, 13.0), (9.18, 20.40), W2B(WX0, 3.97)]; i2 = [(7.80, 13.0), (7.80, 20.95), W2B(WX0, 5.45)]
    for a, c0, za, zc in ((edge, i1, 2.76, 2.31), (i1, i2, 2.31, 2.31)):
        for k in (0, 1): b.quad((*a[k], za), (*c0[k], zc), (*c0[k + 1], zc), (*a[k + 1], za), CU, tint=CUT)
    b.quad((7.80, 13.0, 2.31), (9.18, 13.0, 2.31), (9.18, 13.0, 3.12), (7.80, 13.0, 3.12), CU, tint=CUT); b.quad((9.18, 13.0, 2.31), (10.80, 12.83, 2.76), (10.80, 12.83, 3.12), (9.18, 13.0, 3.12), CU, tint=CUT)
    top = [(10.80, 12.83), (10.80, 19.99), W2B(WX0, 2.5), W2B(WX0, 7.0), W2B(-12.75, 7.0), (XR, 19.7), (XR, 13.0)]; b.poly([(x, y, 3.15) for x, y in top], CU, tint=CUT)
    # glass vestibule with the door
    v = b.walls([W2B(-6.22, 5.4), W2B(-6.22, 3.3), W2B(-1.51, 3.3), W2B(-1.51, 5.4)], z1=-3.14, z0=-7.5, mat=WH, closed=False, name="vestibule", shadow=False); A, F, B = v; hv = 2.84
    side = Grid(1.96, hv, [0, .27, 1.02, hv], [[], [], []], solid=(0,)); A.put(side, A.L / 2, f0); B.put(side, B.L / 2, f0)
    m = 2.385; F.put(Door(1.885, hv, leaves=2, leaf=Leaf("gg", (.62,), stile=.09, kick=.20, handle="long"), frame=.05, mat=WH, depth=.06, button=True, use="lobby", extra=lambda p: rebate(p, (-.8925, 0, .8925), .113, hv - .05)), m, f0)
    for x0, x1 in ((.05, m - .99), (m + .99, F.L - .05)): F.put(Grid(x1 - x0, hv, [0, .27, 1.02, hv], [[], [], []], solid=(0,)), (x0 + x1) / 2, f0)
    with b.at(*WO, 0, rot=WR) as p: p.box(-6.30, -1.43, 3.22, 5.4, -3.14, -2.73, WH, skip="B")
    # clerestory and upper roof
    hi = [W2B(-12.75, 7.0), W2B(WX0, 7.0)]; t = b.walls(hi, z1=7.15, z0=3.0, mat=CU, tint=CUT, closed=False, name="clerestory", shadow=False)[0]
    for x in (-10.95, -7.48, -3.98, -.46): t.put(Grid(3.24, 2.80, [0, 2.80], [-1.02, 0, 1.02], bar=.09, mat=CU), x + 12.75, 3.22)
    with t.on() as p: p.box(-.2, t.L, -.22, 0, 6.05, 6.68, CU, skip="B", tint=CUT); p.handrail([(5.6, .5, 7.1), (11.7, .5, 7.1)], h=.6, r=.018, kind="bars", rails=3, mat="aluminium") if False else [p.pipe([(5.6, .5, 7.1 + h), (11.7, .5, 7.1 + h)], .018, "aluminium", n=(6, 0, 0)) for h in (.2, .4, .6)] + [p.pipe([(x, .5, 7.0), (x, .5, 7.7)], .018, "aluminium", n=(6, 0, 0)) for x in np.linspace(5.6, 11.7, 5)]
    roof = [W2B(WX0, 7.0), W2B(WX0, 19.8), (-3.0, 30.3), (AR, 30.3), (AR, 25.06), (2.5, 25.06), (2.5, YB), (XR, YB), (XR, 19.7), W2B(-12.75, 7.0)]; b.poly([(x, y, 7.15) for x, y in roof], "roof_membrane")
    # courtyard fronts
    P = [W2B(WX0, 19.8), (-3.0, 30.3), (AR, 30.3)]; q = b.walls(P, z1=7.45, z0=-7.5, mat=ST, tint=WT, closed=False, name="atrium back", shadow=False); b.sweep(P, Profile(0, 0).to(-.25, 0).to(-.25, -.32), ASH, tint=DT, z=7.45, caps=False, tol=(0, 0, 0), min_out=(0, 0, 0))
    for f in q:
        n = max(1, int(f.L / 3.6)); s = f.L / n
        for k in range(n): f.put(Grid(s - .5, 12.6, [0, 2.7, 3.1, 4.57, 7.0, 7.4, 9.8, 12.6], [-.8, .8], solid=(2, 5)), (k + .5) * s, f0)
    b.note("Mathematics and Science Center: courtyard side of the atrium is not on any photograph; a glass wall is assumed because the hall is lit from there.")
    # glass box behind the bar
    e = b.walls([(2.5, YB), (2.5, 25.06), (NR, 25.06)], z1=11.24, z0=7.0, mat=CU, tint=CUT, closed=False, name="glass box", shadow=False); b.poly([(NR, YB, 11.24), (2.5, YB, 11.24), (2.5, 25.06, 11.24), (NR, 25.06, 11.24)], "roof_membrane")
    e[0].put(Grid(3.7, 2.9, [0, 1.45, 2.9], [-.62, .62], bar=.06, mat=CU), 2.1, 7.5); n = 5; s = e[1].L / n
    for k in range(n): e[1].put(Grid(s - .3, 2.9, [0, 1.45, 2.9], [-.6, .6], bar=.06, mat=CU), (k + .5) * s, 7.5)
    e.band(10.55, Profile().by(.12).by(0, .30).by(-.05).by(0, .30).back(), CU, tint=CUT)
    with b.at(*WO, 0, rot=WR) as p: forecourt(p, f0, b)


def forecourt(p, f0, b):
    """North entrance (tour_9996, the lidar shows the same heights): brick slopes down from the doors to six granite steps between two granite walls, a ramp passes them on the left. The brick between
    y = -2.4 and the steps is drawn by the ground (.cache/work/quadfour/math_terrain.json), and so is the walk in front."""
    xs = np.linspace(-7.75, -.5, 6); ys = np.array([-2.4, -1.0, 1.0, 3.3, 5.5]); Z = np.array([[z, -6.365, -6.24, f0 - .006, f0 - .006] for z in (-6.405, -6.425, -6.458, -6.463, -6.466, -6.478)]); D = np.stack([np.repeat(xs[:, None], 5, 1), np.repeat(ys[None], 6, 0), Z], -1)
    p.grid(D, "paver_herring", uv=D[..., :2], lod=MID); G = D[[0, -1]][:, [0, 2, 4]]; p.grid(G, "paver_herring", uv=G[..., :2], lod=FAR); [p.collide_quad(D[i, j], D[i + 1, j], D[i + 1, j + 1], D[i, j + 1]) for i in range(5) for j in range(4)]; d = np.array([0, 0, -.3])
    for j in range(3): p.quad(D[0, j + 1] + d, D[0, j] + d, D[0, j], D[0, j + 1], "paver_herring", lod=MID); p.quad(D[-1, j] + d, D[-1, j + 1] + d, D[-1, j + 1], D[-1, j], "paver_herring", lod=MID)
    # steps: risers of 6 inches, treads of 17; slabs of six feet in half bond
    x0, x1, y0, zt, r, t = -5.87, -.57, -11.588, -6.860, .1524, .436
    with p.at((x0 + x1) / 2, y0 + t, zt) as q: q.steps(x1 - x0, 6, rise=r, run=t, mat="step_granite", landing=t, below=.45)
    for k in range(6):
        for x in ((-4.13, -2.32) if k % 2 == 0 else (-5.03, -3.22, -1.42)): y, z = y0 - k * t, zt - k * r; p.quad((x - .004, y - .002, z - r), (x + .004, y - .002, z - r), (x + .004, y - .002, z - .045), (x - .004, y - .002, z - .045), "step_granite", tint=0, lod=FINE)
    # the walk rises to the left over the lower steps
    A = np.array([(-5.87, -12.024, -7.065), (-5.0, -12.024, -7.15), (-4.65, -12.024, -7.163), (-4.11, -12.46, -7.163), (-3.45, -12.46, -7.31), (-3.22, -12.896, -7.315), (-2.55, -12.896, -7.45), (-2.32, -13.332, -7.468), (-1.7, -13.332, -7.61), (-1.44, -13.768, -7.62), (-.99, -13.768, -7.69), (-.57, -13.768, -7.705)])
    F = np.array([(-5.87, -7.29), (-5.0, -7.44), (-4.65, -7.475), (-4.11, -7.52), (-3.45, -7.60), (-3.22, -7.62), (-2.55, -7.67), (-2.32, -7.685), (-1.7, -7.72), (-1.44, -7.735), (-.99, -7.77), (-.57, -7.84)]); F = np.c_[F[:, 0], np.full(len(F), -14.6), F[:, 1]]
    # one smooth slope through all these points (1.8 cm on average); it dips under the treads where it is lower than they are and hides them where it is higher
    q = np.r_[A, F]; T = lambda x, y: np.stack([np.ones_like(x), x + 3.2, y + 13, (x + 3.2) * (y + 13), (x + 3.2) ** 2, (y + 13) ** 2, (x + 3.2) ** 2 * (y + 13)], -1); k7 = np.linalg.lstsq(T(q[:, 0], q[:, 1]), q[:, 2], rcond=None)[0]
    fall = np.polyfit(A[:, 0], A[:, 1], 1); a = np.radians(WR); under = lambda x, y: b.ground(*(v.ravel() for v in (WO[0] + x * np.cos(a) - y * np.sin(a), WO[1] + x * np.sin(a) + y * np.cos(a)))).reshape(x.shape) - .035
    def slope(nx, ny):                                                                        # straight from just under the present walk (no lip) up to the line where the brick meets the treads
        x, y = np.meshgrid(np.linspace(-5.87, -.57, nx), np.linspace(-14.6, -12.0, ny), indexing="ij"); yl = np.polyval(fall, x); e = under(x, np.full_like(x, -14.6)); z = e + (T(x, yl) @ k7 - e) * (y + 14.6) / (yl + 14.6)
        nose = zt + .02 + (y - y0) * r / t; z = np.where(y < yl, np.maximum(z, np.maximum(nose, e)), z)
        z += np.clip((-5.25 - x) / .5, 0, 1) * np.clip(under(np.full_like(x, -5.80), y) + .039 - z[:1], 0, .06) * (y < -13.2); return np.dstack([x, y, z])      # at its left end it meets the walk, which lies 3 cm higher there      # and never lower than the treads it hides
    def flank(nx, ny):                                                                        # bank at the free end, against the end of the left wall
        s = slope(2, 9)[0]; x, y = np.meshgrid(np.linspace(-6.75, -5.87, nx), np.linspace(-14.6, -13.27, ny), indexing="ij"); g = under(x, y); k = (x + 6.75) / .88; return np.dstack([x, y, g + (np.interp(y, s[:, 1], s[:, 2]) - g) * k * (2 - k)])
    for G, l in ((flank(4, 5), FINE), (flank(2, 3), (1, 2))): p.grid(G, "paver_herring", uv=G[..., :2], tint=240, lod=l)
    G = flank(2, 3); [p.collide_quad(G[0, j], G[1, j], G[1, j + 1], G[0, j + 1]) for j in range(2)]
    for G, l in ((slope(14, 9), FINE), (slope(6, 4), (1,)), (slope(4, 3), FAR)): p.grid(G, "paver_herring", uv=G[..., :2], tint=240, lod=l)
    G = slope(6, 5); [p.collide_quad(G[i, j], G[i + 1, j], G[i + 1, j + 1], G[i, j + 1]) for i in range(5) for j in range(4)]
    # walls of granite blocks with a cap of the same stone, .58 m thick
    for x, a, c, top, foot in ((-.28, -14.33, -9.06, -6.38, -8.75), (-6.16, -13.27, -9.38, -6.415, -7.7)):
        with p.lod(MID): p.garden_wall([(x, a), (x, c)], top, "granite_ashlar", thick=.58, base=foot, coping=.10, coping_mat="granite", over=.012)
        p.box(x - .29, x + .29, a, c, foot, top, "granite_ashlar", skip="DT", bevel=0, lod=FAR); p.quad((x - .29, a, top), (x + .29, a, top), (x + .29, c, top), (x - .29, c, top), "granite", lod=FAR)
    # rails of flat bar: both sides of the ramp, both sides of the steps
    BK = "paint_black"
    for x, posts, rail in ((-7.80, ((-13.56, -7.2, -6.12), (-11.45, -7.1, -6.04), (-9.31, -7.0, -5.93)), ((-13.72, -6.125), (-13.56, -6.12), (-9.31, -5.93), (-9.15, -5.925))),
                           (-6.57, ((-13.20, -7.4, -6.207), (-11.13, -7.2, -6.09), (-9.01, -7.0, -5.94)), ((-13.36, -6.21), (-13.20, -6.207), (-9.01, -5.94), (-8.85, -5.935))),
                           (-5.77, ((-12.66, -7.3, -6.20), (-11.62, -6.86, -6.0)), ((-12.82, -6.205), (-12.66, -6.20), (-11.62, -6.0), (-11.46, -5.995))),
                           (-.67, ((-14.28, -8.0, -6.855), (-12.94, -7.32, -6.44), (-11.60, -6.86, -6.02)), ((-14.56, -6.86), (-14.28, -6.855), (-11.60, -6.02), (-11.44, -6.015)))):
        p.bar([(x, y, z) for y, z in rail], .05, .022, BK)
        for y, a, c in posts: p.box(x - .022, x + .022, y - .022, y + .022, a, c - .008, BK, skip="TD", bevel=0, lod=FINE)
    p.collide_box(-7.84, -7.76, -13.72, -9.15, -7.2, -6.0)
    # post with the switch of the door
    p.box(-2.24, -1.96, 1.14, 1.30, -6.5, -5.13, "paint_white", skip="D", bevel=.01, lod=MID); p.box(-2.16, -2.04, 1.132, 1.14, -5.40, -5.28, "bronze_dark", skip="BD", bevel=0, lod=FINE); p.collide_box(-2.24, -1.96, 1.14, 1.30, -6.5, -5.13)

def build():
    b = Building("math-science", "Mathematics and Science Center", osm=["way/41109068"], origin=(-206.6276, -42.9238), angle=124.95, floors=(-10.68, -6.11, -1.54, 3.03, 7.60)); b.thrift = "far"
    w = main_block(b); roofs(b); dome(b); entrance(b, w); terrace(b, w); drum(b); wing(b); atrium(b); return b


RIMS = [('paver_herring', -236.95, -6.13, 46.89, 2.2), ('paver_herring', -194.17, -2.18, 40.72, 10.7), ('step_granite', -233.54, -6.86, 31.54, 4.4), ('paver_herring', -234.07, -7.7, 28.04, 6.9), ('paver_herring', -233.44, -7.51, 30.7, 0.4), ('paver_herring', -234.66, -7.84, 30.61, 0.8), ('step_stone', -198.2, -1.64, 43.66, 1.2), ('paver_herring', -229.69, -6.13, 47.1, 1.6), ('paver_herring', -235.73, -6.47, 40.16, 0.9), ('paver_herring', -230.24, -7.13, 28.81, 2.1), ('step_stone', -198.85, -1.63, 43.56, 0.6)]      # free edges found by tools/buildings/holes.py (material, x, height, z, length): they get a side
if __name__ == "__main__": skirts(build(), RIMS).save(check="--check" in sys.argv)
