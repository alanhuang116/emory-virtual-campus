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

ST, TAN, ASH, PK, MW, CU, WH, DK, GM = "stucco_cream", "limestone", "limestone", "marble_pink", "marble_white", "copper_brown", "paint_white", "bronze_dark", "metal_panel_light"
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
    def __init__(self, w, h, sashes, rail, foot=.05, head=.12, **k): self.sashes, self.rail, self.ft, self.hd = sashes, rail, foot, head; super().__init__(w, h, **{"depth": .145, "mat": WH, "use": "office", **k})
    def _cells(self): return [(a, b) for a, b, _ in self.sashes], [(self.ft, self.h - self.hd)]
    def inset2(self): return .05
    def fill(self, p, mat):
        S, (r0, r1), m, g, a, y = self.sashes, self.rail, self.mat, self.glass, self.w / 2, self.depth; z0, z1 = self.ft, self.h - self.hd; yl = y + .035; yb = y + .06
        p.frame(-a, a, 0, self.h, (S[0][0] + a, a - S[-1][1], z0, self.hd), y, yb, m, lod=FINE)
        for (_, l, _), (r, _, _) in zip(S, S[1:]): p.mbar((l + r) / 2, z0, (l + r) / 2, z1, r - l, y, yb, m); p.mbar((l + r) / 2, 0, (l + r) / 2, self.h, .10, y - .022, y, m)
        for x0, x1, n in S:
            c = (x0 + x1) / 2; p.mbar(x0, (r0 + r1) / 2 + .015, x1, (r0 + r1) / 2 + .015, r1 - r0 - .03, y + .008, yb, m); p.quad((x0, yl, r0), (x1, yl, r0), (x1, yl, r0 + .035), (x0, yl, r0 + .035), m, lod=FINE)
            cut = np.linspace(x0, x1, n + 1)
            for i, x in enumerate(cut[1:-1]): p.mbar(x, r1, x, z1, .095 if n == 4 and i == 1 else .055, y + .012, yb - .02, m)
            p.panes(cut, (r1, z1), yb - .02, g); low = [x0, c, x1] if n > 2 else [x0, x1]
            if n > 2: p.mbar(c, z0, c, r0, .095, yl, yb, m)
            p.panes(low, (z0, r0), yb, g)
            for q0, q1 in ((z0, r0), (r1, z1)): p.quad((x0 + .02, y, q0), (x1 - .02, y, q0), (x1 - .02, y, q1), (x0 + .02, y, q1), g, lod=(1,))
        p.quad((-a, y + .055, 0), (a, y + .055, 0), (a, y + .055, self.h), (-a, y + .055, self.h), m, lod=(1,)); c = self.cell(2)
        if c: p.quad((c[0], 0, c[2]), (c[1], 0, c[2]), (c[1], 0, c[3]), (c[0], 0, c[3]), g, lod=FAR)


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


def jambs(p):
    """Flat strips of stucco beside the opening."""
    for s in (-1, 1): p.plate([(s * .71 - .11, 0), (s * .71 + .11, 0), (s * .71 + .11, 2.09), (s * .71 - .11, 2.09)], .014, ST, lod=FINE)


GROUP = Slim(2.74, 1.97, [(-1.29, -.805, 2), (-.58, .58, 4), (.805, 1.29, 2)], (.75, .86), foot=.03, head=.20, lintel=dict(h=.235, ext=0, out=.012, mat=ST))
ONE = Slim(1.20, 2.09, [(-.515, .515, 4)], (.95, 1.045), lintel=dict(h=.22, ext=.225, out=.055, mat=TAN), sill=dict(h=.125, out=.07, ext=.22, mat=TAN), extra=jambs, head=.145)
TOP = Slim(1.02, 1.94, [(-.44, .44, 4)], (.97, 1.06), lintel=dict(h=.25, ext=.18, out=.055, mat=TAN), sill=dict(h=.11, out=.07, ext=.16, mat=TAN), head=.12)
LOW = Slim(1.20, 1.63, [(-.515, .515, 4)], (.77, .86), lintel=dict(h=.20, ext=.225, out=.055, mat=TAN), sill=dict(h=.11, out=.07, ext=.22, mat=TAN), head=.12, use="lab")


# ================================================================================================ eaves
def soffit_bay():
    """One half bay of the boxed eaves, seen from below: bracket at x = 0, sunk panel up to the next one. Origin on the wall, z = 0 the soffit."""
    p = Part(); q = P0 / 2; p.box(-.10, .10, -1.21, 0, -.25, 0, ST, skip="BT", lod=FINE, bevel=0)
    X, x, Y, y = (.10, q - .10), (.30, q - .28), (-1.46, 0), (-1.16, -.33); o = lambda a, b, c, d: p.quad((a, c, 0), (a, d, 0), (b, d, 0), (b, c, 0), ST, lod=FINE)
    o(X[0] - .2, X[1], Y[0], y[0]); o(X[0], X[1], y[1], Y[1]); o(X[0], x[0], *y); o(x[1], X[1], *y); d = .035
    p.quad((x[0], y[0], 0), (x[1], y[0], 0), (x[1], y[0], d), (x[0], y[0], d), ST, lod=FINE); p.quad((x[1], y[1], 0), (x[0], y[1], 0), (x[0], y[1], d), (x[1], y[1], d), ST, lod=FINE); p.quad((x[0], y[1], 0), (x[0], y[0], 0), (x[0], y[0], d), (x[0], y[1], d), ST, lod=FINE); p.quad((x[1], y[0], 0), (x[1], y[1], 0), (x[1], y[1], d), (x[1], y[0], d), ST, lod=FINE)
    return p


def eaves(b, ring, path, z, runs):
    """Fascia in two bands, box gutter, soffit with a bracket on every half bay. z: edge of the gutter; runs: (facade, first bracket, number)."""
    f = offset_ring(ring, -.24); s = z - .52; b.sweep(f, FASCIA, WH, z=s, closed=True, tol=(0, .03, .1), min_out=(0, 0, 0)); b.sweep(f, GUTTER, CU, z=s, closed=True, tol=(0, .05, .1), min_out=(0, 0, 0))
    g = Polygon(f).difference(Polygon(path)); g = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
    b.poly([(x, y, s + .035) for x, y in list(g.exterior.coords)[:-1]][::(-1 if g.exterior.is_ccw else 1)], ST, holes=[[(x, y, s + .035) for x, y in list(i.coords)[:-1]][::(1 if not i.is_ccw else -1)] for i in g.interiors])
    bay = soffit_bay()
    for f, u0, n in runs:
        for k in range(n):
            with f.on(u0 + k * P0 / 2, s) as p: p.put(bay)


def spout(f, u, z, foot):
    """Round downspout: down the fascia, back under the soffit, down the wall."""
    with f.on(u) as p:
        r = .05; p.pipe([(0, -1.56, z - .10), (0, -1.56, z - .56), (0, -1.46, z - .68), (0, -.22, z - .98), (0, -.10, z - 1.12), (0, -.10, foot)], r, CU, n=(8, 4, 0), caps=False)
        for q in np.arange(foot + 1.2, z - 1.3, 2.286): p.box(-.075, .075, -.165, 0, q, q + .05, CU, skip="B", lod=FINE)


# ================================================================================================ bar and arm
def main_block(b):
    w = b.walls(MAIN, z1=GZ - .49, mat=ST, name="main"); F, RT, BK, N1, N2, CT, SW, SE, N3, N4, N5, SB = w
    u = lambda x: x - XL
    # street front: groups above, single windows below, wider steps beside the arch
    for k in range(12): F.put(GROUP, u(K(k)), G3)
    singles = [K(k) for k in range(7)] + [ARCH - 3.78, ARCH + 3.78, -1.55]
    for x in singles: F.put(ONE, u(x), S2, use="classroom"); F.put(ONE, u(x), S1, use="classroom")
    # right end above the drum, back wall over the courtyard
    for j in range(2, 6): RT.put(GROUP, 2.03 + P0 * j, G3)
    # south-east side
    side = lambda y: YB - y
    for j in range(6): y = 2.03 + P0 * j; SB.put(GROUP, side(y), G3); SB.put(ONE, side(y), S2); SB.put(ONE, side(y), S1)
    # arm
    arm = [53.84 - P0 * j for j in range(9)]
    for y in arm:
        for f, uu in ((SE, AE - y), (CT, y - AY)): f.put(GROUP, uu, G3); [f.put(ONE, uu, s, use="lab") for s in (S2, S1, S0)]
        SE.put(ONE, AE - y, S0 - H, use="lab")
    for j in range(6):
        c = SW.L / 2 + (j - 2.5) * P0; SW.put(GROUP, c, G3)
        for s in (S2, S1, S0, S0 - H): SW.put(ONE, c, s, use="lab")
    w.band(8.145, BELT, TAN, tol=(0, .03, .2)); w.band(GZ - .52 - .31, BED, ST, tol=(0, .04, .2), min_out=(0, .05, .3))
    b.note("Mathematics and Science Center: the south-west end, the courtyard and the back of the bar have no photographs; windows continue the measured rhythm of the other sides.")
    # joints in the stucco of the front
    with F.on() as p:
        J = lambda x0, x1, z0, z1: p.quad((x0, -.003, z0), (x1, -.003, z0), (x1, -.003, z1), (x0, -.003, z1), ST, tint=70, lod=FINE)
        for z in (10.82, 7.04, 6.255, 3.915, 2.48, 1.65, -.665): J(.02, u(.03) if z < 8 else F.L - .02, z - .007, z + .007)
        for s in (-1, 1): J(u(ARCH + s * 1.69) - .007, u(ARCH + s * 1.69) + .007, 6.26, 8.14)
    eaves(b, EAVE, MAIN, GZ, [(F, u(K(0)) - P0 / 2, 25), (RT, 2.03 - P0 / 2, 12), (SB, side(2.03 + P0 * 5) - P0 / 2, 13), (SE, AE - arm[0] - P0 / 2, 18), (CT, arm[-1] - AY, 18), (SW, SW.L / 2 - 3 * P0, 13), (BK, 1.4, 11), (N5, .8, 5)])
    for x in (-33.05, -23.0, -12.94, -2.68): spout(F, u(x), GZ, -1.7)
    for f, uu, ft in ((RT, 20.45, 7.9), (RT, .32, 7.9), (SB, side(7.06), -6), (SE, AE - 45.4, -13), (SE, AE - 32.0, -13), (CT, 45.4 - AY, -6.4), (CT, 32.0 - AY, -6.4)): spout(f, uu, GZ, ft)
    return w


def roofs(b):
    kerb = lambda top, sink: [stage(pitch=26.25, to=top), stage(run=.02, rise=.21, mat=GM), stage(run=.25, rise=.0, mat=GM), stage(run=.02, rise=-sink, mat=GM)]
    ring = offset_ring([(XL - OV, -OV), (XR + OV, -OV), (XR + OV, 22.42), (XL - OV, 22.42)], -.08)
    r = b.roof(ring, z=GZ + .04, stages=kerb(16.25, .9), deck="roof_membrane", name="bar")
    a = b.roof(offset_ring([(AL - OV, 23.82), (AR + OV, 23.82), (AR + OV, AE + OV), (AL - OV, AE + OV)], -.08), z=GZ + .04, stages=kerb(16.95, .16), deck="roof_membrane", name="arm")
    b.roof([(NL - OV, 14.24), (NR + OV, 14.24), (NR + OV, 31.5), (NL - OV, 31.5)], z=GZ + .04, pitch=26.25, gables=[0, 2], tiles=False, name="neck")
    return r


def dome(b):
    """Observatory of the physics department on the roof."""
    with b.at(-8.1, 10.5, 15.5) as p:
        p.box(-4.8, -1.7, 1.0, 3.7, 0, 1.3, "roof_membrane", skip="D")
        p.revolve(Profile(2.62, 0).to(2.62, 2.62), GM, n=(32, 16, 8), caps=False); p.revolve(Profile(2.62, 2.60).to(2.80, 2.62).to(2.80, 3.02).to(2.62, 3.04), GM, n=(32, 16, 8), caps=False)
        with p.at(0, 0, 3.0) as q: q.dome(2.74, 2.50, GM, n=(32, 16, 8), ribs=24, rib=.05, seg=9)


# ================================================================================================ main entrance
def entrance(b, w):
    F = w.front; u = ARCH - XL; f0 = -1.54; zc = 4.63; r = 1.198
    n = F.recess(Void(2 * r, zc - f0 + r, shape="round", depth=.50, reveal=TAN, surround=(RING, PK), segs=(28, 12, 6)), u, f0, mat=TAN); c = n.L / 2
    D = Door(1.99, 6.165 + 1.0, shape="round", leaves=2, leaf=Leaf("gg", (.716,), cols=2, stile=.11, kick=.27, handle="long", plate=False), fan=Fan(rings=((.515, .075),), spokes=((0, 1, 2, .075),), n=20), frame=.07, mullion=.075, mat=WH, depth=.12, use="lobby", segs=(28, 12, 6), reveal=TAN,
             extra=lambda p: [p.box(-.93, .93, .11, .18, 3.06, 3.19, WH, skip="B", lod=FINE), p.letters("400", .10, "aluminium", z=3.075, y=.105, font="DejaVu Sans")])
    D.div_z = [3.125, 3.99, 4.73, 5.45]
    for j in range(1, 5): D.lights[(0, j)] = Fixed(4, 1, stile=0, muntin=.075)
    n.put(D, c, f0)
    with F.on(u) as p:
        o = [(np.cos(t) * (r + .43), zc + np.sin(t) * (r + .43)) for t in np.linspace(0, np.pi, 29)]; p.surround([(r + .43, f0)] + o + [(-r - .43, f0)], Profile(.095, 0).to(.095, .02).to(0, .02).to(0, 0), MW, lod=MID, y=.0, min_out=(0, 0, 0))
        for t in np.radians([30, 60, 90, 120, 150]): c0, s0 = np.cos(t), np.sin(t); e = .005; q = lambda rr, k: (c0 * rr - s0 * k * e, -.0765, zc + s0 * rr + c0 * k * e); p.quad(q(r + .05, -1), q(r + .385, -1), q(r + .385, 1), q(r + .05, 1), CU, tint=90, lod=FINE)
        for z in (4.70, 3.52, 2.34, 1.16, -.01, -1.18):
            for s in (-1, 1): x0, x1 = sorted((s * (r + .05), s * (r + .385))); p.quad((x0, -.0765, z - .005), (x1, -.0765, z - .005), (x1, -.0765, z + .005), (x0, -.0765, z + .005), CU, tint=90, lod=FINE)
        # tablet with the name
        for k in range(5): x = -3.048 + k * 1.2192; p.box(x + .002, x + 1.2172, -.035, 0, 7.0, 7.46, MW, skip="B", lod=FINE)
        p.box(-3.048, 3.048, -.035, 0, 7.0, 7.46, MW, skip="B", lod=(1,))
        p.letters("MATHEMATICS & SCIENCE CENTER", .165, "sign_dark", z=7.125, width=4.40, y=-.039)
        # marble plaques with half-round lamps
        for s in (-1, 1):
            with p.at(s * 2.29, 0) as q:
                q.box(-.22, .22, -.03, 0, -.40, .72, MW, skip="B", lod=MID); q.revolve(Profile(.10, .62).to(.195, .72).to(.20, .84).to(.17, .84), WH, n=(16, 8, 0), arc=(180, 360), lod=MID); q.poly([(np.cos(t) * .17, np.sin(t) * .17, .83) for t in np.radians(np.linspace(180, 360, 9))], "lamp_glow", lod=FINE); q.mark("light", 0, -.15, .95, light="spot")
        with p.at(-2.13, 0, -.54) as q: q.disc(0, 0, 0, .075, .02, "aluminium", 12)


# ================================================================================================ terrace on the street
T_FRONT, T_PIER, T_Z = -6.49, -9.18, lambda y: -1.54 + .0148 * y
RAIL = -.44


def tblock():
    """Solid baluster of cast stone, a T standing out of a sunk strip on either side."""
    p = Part(); p.box(-.3035, .3035, 0, .46, 0, .59, ASH, skip="DT", lod=MID); return p


def terrace(b, w):
    x0, x1 = -36.4, 3.3; stone = "step_stone"
    right, left = ARCH + 2.355, ARCH - 2.355
    def base(xa, xb, y):  # retaining wall under a balustrade, with its two grooves
        b.box(xa, xb, y, y + .48, -7.5, -1.47, ASH, skip="D", collide=True)
        b.sweep([(xa, y), (xb, y)], Profile().by(.018).by(0, .19).back(), ASH, z=-1.665, lod=FINE)
    # paving
    ring = [(x0, 0), (x0, T_FRONT + .48), (left, T_FRONT + .48), (left, -8.3), (right, -8.3), (right, T_FRONT + .48), (x1, T_FRONT + .48), (x1, 0)]
    b.poly([(x, y, T_Z(y)) for x, y in ring], stone, tint=140)
    for a, c, y0, y1 in ((x0, x1, T_FRONT + .48, 0), (left, right, -8.3, T_FRONT + .48)): b.collide_quad((a, y0, T_Z(y0)), (c, y0, T_Z(y0)), (c, y1, T_Z(y1)), (a, y1, T_Z(y1)))
    # balustrades: a T block on every quarter of a bay
    T = tblock()
    for xa, xb, n, d in ((ARCH + 2.9, x1, 10, 1), (x0, ARCH - 3.5, 34, -1)):
        base(xa, xb, T_FRONT)
        for k in range(n):
            x = (ARCH + P0 + P0 / 4 * k) if d > 0 else (ARCH - P0 - P0 / 4 * k - P0 / 4)
            if xa + .3 < x < xb - .3:
                with b.at(x, T_FRONT, -1.47) as p: p.put(T)
        b.box(xa, xb, T_FRONT - .06, T_FRONT + .54, -.88, -.76, ASH, collide=False); b.collide_box(xa, xb, T_FRONT, T_FRONT + .48, -1.6, -.4)
        rail = [ARCH + P0 + k * P0 / 2 for k in range(5)] if d > 0 else [ARCH - P0 - k * P0 / 2 for k in range(16)]
        b.pipe([(min(rail) - .3, T_FRONT + .24, RAIL), (max(rail) + .3, T_FRONT + .24, RAIL)], .022, "aluminium", n=(8, 4, 0)); [b.pipe([(x, T_FRONT + .24, -.78), (x, T_FRONT + .24, RAIL)], .017, "aluminium", n=(6, 3, 0), caps=False) for x in rail]
    for x in (x0, x1 - .48): b.box(x, x + .48, T_FRONT, 0, -7.5, -.88, ASH, skip="D", collide=True); b.box(x - .06, x + .54, T_FRONT, 0, -.88, -.76, ASH)
    # the two piers beside the steps
    for a in (right, left - 2.07):
        b.box(a, a + 2.07, T_PIER, T_PIER + 1.12, -3.2, -.88, ASH, skip="D", collide=True); b.box(a - .06, a + 2.13, T_PIER - .06, T_PIER + 1.18, -.88, -.76, ASH)
        b.sweep([(a, T_PIER + 1.12), (a, T_PIER), (a + 2.07, T_PIER), (a + 2.07, T_PIER + 1.12)], Profile().by(.014).by(0, .19).back(), ASH, z=-1.655, lod=FINE)
    b.box(right + .10, right + .60, T_PIER + 1.12, T_FRONT, -3.2, -.88, ASH, skip="D", collide=True); b.box(right + .04, right + .66, T_PIER + 1.18, T_FRONT, -.88, -.76, ASH)
    # planters
    for a, c, y0, y1 in ((right + 2.07, right + 3.9, T_PIER, T_FRONT), (left - 4.35, left - 2.07, T_PIER, -8.1)):
        b.box(a, c, y0, y1, -3.4, -1.66, ASH, skip="D", collide=True); b.box(a, c + .06 if a > left else c, y0 - .06, y1, -1.66, -1.54, ASH); b.quad((a + .3, y0 + .3, -1.535), (c - .3, y0 + .3, -1.535), (c - .3, y1 - .2, -1.535), (a + .3, y1 - .2, -1.535), "step_concrete", tint=60, lod=FINE)
    # two granite steps, brick apron down to the drawn ground, ramp
    b.box(left, right, -8.32, -7.9, -2.4, T_Z(-8.3), "granite", skip="DB"); b.box(left, right, -8.72, -8.32, -2.4, -1.835, "granite", skip="DB")
    b.quad((left - .2, -11.6, -2.16), (right + .2, -11.6, -2.16), (right + .2, -8.72, -2.01), (left - .2, -8.72, -2.01), "paver_brick")
    b.collide_quad((left, -11.6, -2.16), (right, -11.6, -2.16), (right, -8.72, -2.01), (left, -8.72, -2.01)); b.collide_quad((left, -8.9, -2.03), (right, -8.9, -2.03), (right, -8.28, T_Z(-8.3)), (left, -8.28, T_Z(-8.3)))
    for s in (-.74, .74):
        x = ARCH + s; b.pipe([(x, -8.2, -1.7), (x, -8.2, -.78), (x, -9.9, -1.14), (x, -9.9, -2.2)], .021, "paint_black", n=(8, 4, 0)); b.collide_box(x - .03, x + .03, -9.9, -8.2, -2, -.9)
    b.ramp((left - .35, -7.3, -1.655), (left - 5.9, -7.3, -1.97), 1.45, "paver_brick", curb=0, rail=dict(kind="pipe", rails=2, mat="paint_black", h=.9))


# ================================================================================================ drum of the planetarium
COURSE = .4375


def arc_wall(b, a0, a1, r, z0, z1, mat, step=3.0, tint=None, lod=ALL):
    """Piece of a cylinder round the drum's axis; ashlar gets its real courses."""
    for l, st in ((0, step), (1, step * 2.5), (2, 14)):
        if l not in lod: continue
        n = max(1, int(np.ceil((a1 - a0) / st))); t = np.radians(np.linspace(a0, a1, n + 1)); zz = np.array([z0, z1]); G = np.stack([np.stack([CX + r * np.cos(t), CY + r * np.sin(t), np.full(n + 1, z)], -1) for z in zz], 1)
        uv = np.stack([np.stack([t * r + 40, np.full(n + 1, (z - .27) / COURSE * .6 + 60)], -1) for z in zz], 1) if mat == ASH else None
        b.grid(G, mat, uv=uv, uv_done=uv is not None, tint=tint, lod=(l,))


def jamb(b, a, r0, r1, z0, z1, mat, face):
    """Radial face at angle a between two radii; face = +1 looks toward larger angles."""
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); p, q = (CX + r0 * c, CY + r0 * s), (CX + r1 * c, CY + r1 * s); p, q = (p, q) if face < 0 else (q, p)
    b.quad((*p, z0), (*q, z0), (*q, z1), (*p, z1), mat)


def ledge(b, a0, a1, r0, r1, z, mat, up=True):
    """Level ring sector between two radii."""
    n = max(1, int((a1 - a0) / 4)); t = np.radians(np.linspace(a0, a1, n + 1)); o = np.c_[CX + r1 * np.cos(t), CY + r1 * np.sin(t)]; i = np.c_[CX + r0 * np.cos(t), CY + r0 * np.sin(t)]
    for k in range(n): q = [(*o[k], z), (*o[k + 1], z), (*i[k + 1], z), (*i[k], z)]; b.quad(*(q if up else q[::-1]), mat, lod=MID)


def ringband(b, a0, a1, prof, mat, lod=ALL, n=(60, 24, 10)):
    """Moulding round the drum; prof = (radius, height)."""
    f = (a1 - a0) / 180
    with b.at(CX, CY) as p: p.revolve(prof, mat, n=tuple(max(3, int(round(v * f))) for v in n), arc=(a0, a1), lod=lod, caps=True)


def drum(b):
    A0, A1 = -133.0, 100.0; H0 = -132.0
    # upper cylinder, coping, copper edge, roof
    arc_wall(b, A0, A1, R, 2.40, 7.66, ST); ringband(b, A0, A1, Profile(R, 7.66).to(R + .05, 7.66).to(R + .05, 7.82).to(R + .015, 7.84), TAN); ringband(b, A0, A1, Profile(R + .015, 7.84).to(R + .02, 7.96).to(R + .06, 7.98).to(R + .06, 8.03).to(R - .25, 8.05).to(R - .25, 7.8), CU)
    with b.at(CX, CY) as p: p.poly([(np.cos(t) * (R - .2), np.sin(t) * (R - .2), 7.82) for t in np.radians(np.linspace(0, 360, 33)[:-1])], "roof_membrane")
    for z in (6.27, 4.10): arc_wall(b, A0, A1, R + .003, z - .007, z + .007, ST, tint=70, lod=FINE)
    for a in (-118.7, -63.7, -58.3): arc_wall(b, a - .05, a + .05, R + .003, 4.1, 7.6, ST, tint=70, lod=FINE)
    # canopy ring of copper on the wall, its frieze, parapet over the closed ashlar
    can = Profile(R + .01, 2.46).to(R + .03, 2.46).to(R + .03, 2.74).to(8.72, 2.76).to(8.80, 2.76).to(8.80, 3.02).to(8.70, 3.05).to(8.70, 3.09).to(8.45, 3.16).to(8.45, 3.20).to(8.19, 3.27).to(8.19, 3.31).to(R + .01, 3.38)
    ringband(b, H0, 58, can, CU)
    par = lambda a0, a1: (ringband(b, a0, a1, Profile(R, 3.22).to(RA, 3.22).to(RA, 3.96).to(RA + .05, 3.96).to(RA + .05, 4.06).to(R, 4.08), ASH))
    par(H0, -88.8); par(-63.4, -57.2)
    # closed ashlar on the left, piers, recesses above the ledge
    arc_wall(b, H0, -88.7, RA, -2.66, 2.76, ASH); jamb(b, -88.7, R, RA, -1.35, 2.76, ASH, 1); jamb(b, H0, R - 2, RA, -7.5, 4.0, ASH, -1)
    arc_wall(b, -63.1, -57.1, RA, -1.35, 2.76, ASH); jamb(b, -63.1, R, RA, -1.35, 2.76, ASH, -1); jamb(b, -57.1, R, RA, -1.35, 2.76, ASH, 1)
    arc_wall(b, -88.7, 58, R, -1.40, 2.46, ST)
    # ledge and band run round everything down to the lower openings
    ringband(b, -88.7, 34.9, Profile(R, -1.35).to(RA + .08, -1.36).to(RA + .08, -1.49).to(RA, -1.50).to(RA, -2.66).to(R - .7, -2.66), ASH)
    arc_wall(b, H0, -57.1, RA, -8, -2.66, ASH)
    ringband(b, H0, -64.0, Profile(RA, -4.09).to(RA + .05, -4.07).to(RA + .06, -4.0).to(RA + .04, -3.94).to(RA, -3.93), ASH, lod=MID)
    # lower storey: a pier every 30 degrees, between them a column, a window and a splayed wall
    for c in (-30, 0, 30): arc_wall(b, c - 3.4, c + 2.9 + (2 if c == 30 else 0), RA, -8, -2.66, ASH)
    for c in (-60, -30, 0, 30):
        l, r = c + 2.9 + (2 if c == 30 else 0), c + 26.6; back = R - .65; jamb(b, l, back, RA, -8, -2.66, ASH, 1); jamb(b, r, back, RA, -8, -2.66, ASH, -1) if c < 30 else None
        a, d, e = c + 12.6, c + 20.7, c + 25.3 if c < 30 else c + 27.5; pt = lambda g, rr: (CX + rr * np.cos(np.radians(g)), CY + rr * np.sin(np.radians(g)))
        g = b.walls([pt(l - 1, back), pt(a - .4, back), pt(d + .2, back), pt(e, R + (.0 if c < 30 else 0))], z1=-2.60, z0=-9, mat=ST, closed=False, name="drum foot", shadow=False); win = g[1]
        win.put(Window(win.L - .10, 2.43, div_z=[.36], frame=.07, mullion=.05, mat=WH, depth=.05, use="lab", lod2=False), win.L / 2, -5.52)
        q = pt(c + 8.8, 8.17)
        with b.at(*q) as p: post(p, -9, 2.74, r=.25)


def post(p, z0, z1, r=.285):
    """Round column clad in copper sheets: seams, a collar at the top."""
    p.revolve(Profile(r, z0).to(r, z1 - .10), CU, n=(20, 10, 5), caps=False); p.revolve(Profile(r, z1 - .10).to(r + .03, z1 - .09).to(r + .03, z1), CU, n=(20, 8, 0), caps=False, lod=MID)
    z = z1 - 3.05
    while z > z0 + .5 and z > -6.0: p.revolve(Profile(r + .002, z - .006).to(r + .002, z + .006), DK, n=(20, 0, 0), caps=False, lod=FINE); z -= 3.05
    p.collide_box(-r, r, -r, r, max(z0, -7), max(z0, -7) + 3)


# ================================================================================================ west wing
def wing(b):
    path = [W2B(WX0, WY0), W2B(WX1, WY0), W2B(WX1, WY1), W2B(WX0, WY1)]; z = GZ - DW; w = b.walls(path, z1=z - .49, mat=ST, name="wing"); N, WE, S, E = w; u = lambda x: x - WX0
    rows = ((TOP, S2, "office"), (ONE, S1, "classroom"), (ONE, S0, "lab"))
    for k in range(11):
        for win, v, use in rows: N.put(win, u(W(k)), v, use=use); S.put(win, S.L - u(W(k)), v, use=use)
        if k >= 5: N.put(LOW, u(W(k)), -9.5)
        if k >= 5: S.put(LOW, S.L - u(W(k)), -9.5)
    for j in range(6):
        c = WE.L / 2 + (j - 2.5) * P0
        for win, v, use in rows: WE.put(win, c, v, use=use)
        WE.put(LOW, c, -9.5)
    for win, v, use in rows: E.put(win, WY1 - 3.71, v, use=use)
    w.band(2.69, STRING, TAN, tol=(0, .03, .2)); w.band(z - .52 - .31, BED, ST, tol=(0, .04, .2), min_out=(0, .05, .3))
    with N.on() as p:
        for v in (6.13, 3.91, 1.65, -.665, -2.92): p.quad((.02, -.003, v - .007), (N.L - .02, -.003, v - .007), (N.L - .02, -.003, v + .007), (.02, -.003, v + .007), ST, tint=70, lod=FINE)
        for v in (-5.49, -5.88): p.sweep([(0, 0), (7.2, 0)], Profile().by(.045).by(0, .07).to(0, .10), ASH, z=v, lod=MID)
    ring = [W2B(WX0 - OV, WY0 - OV), W2B(WX1 + OV, WY0 - OV), W2B(WX1 + OV, WY1 + OV), W2B(WX0 - OV, WY1 + OV)]
    eaves(b, ring, path, z, [(N, u(W(0)) - P0 / 2, 23), (S, S.L - u(W(10)) - P0 / 2, 23), (WE, WE.L / 2 - 3 * P0, 13), (E, E.L / 2 - 3 * P0, 13)])
    for x in (5.6, 15.66, 25.72, 35.77): spout(N, u(x), z, -8 if x < 9 else -13); spout(S, S.L - u(x), z, -8 if x < 9 else -13)
    pit = [[W2B(x0, y0), W2B(x1, y0), W2B(x1, y1), W2B(x0, y1)] for x0, x1, y0, y1 in ((9.2, 12.2, 10.3, 17.1), (27.8, 31.6, 10.0, 17.1))]
    b.roof(offset_ring(ring, -.08), z=z + .04, stages=[stage(pitch=26.49, to=12.5), stage(run=.02, rise=.21, mat=GM), stage(run=.25, rise=0, mat=GM), stage(run=.02, rise=-.2, mat=GM)], deck="roof_membrane", holes=pit, name="wing")
    for q in pit: b.poly([(*v, 8.13) for v in q], "roof_membrane", lod=MID); [b.quad((*q[(i + 1) % 4], 8.13), (*q[i], 8.13), (*q[i], 12.9), (*q[(i + 1) % 4], 12.9), ST, lod=MID) for i in range(4)]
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
        with b.at(*q) as p: post(p, -7.5, 2.31)
    # low copper roof: fascia, sloping underside, standing seams
    edge = low; b.sweep(edge, Profile(0, 2.76).to(0, 3.05).to(.03, 3.06).to(.03, 3.12).to(-.10, 3.16), CU, caps=False, min_out=(0, 0, 0))
    i1 = [(9.18, 13.0), (9.18, 20.40), W2B(WX0, 3.97)]; i2 = [(7.80, 13.0), (7.80, 20.95), W2B(WX0, 5.45)]
    for a, c0, za, zc in ((edge, i1, 2.76, 2.31), (i1, i2, 2.31, 2.31)):
        for k in (0, 1): b.quad((*a[k], za), (*c0[k], zc), (*c0[k + 1], zc), (*a[k + 1], za), CU, tint=165)
    top = [(10.80, 12.83), (10.80, 19.99), W2B(WX0, 2.5), W2B(WX0, 7.0), W2B(-12.75, 7.0), (XR, 19.7), (XR, 13.0)]; b.poly([(x, y, 3.15) for x, y in top], CU)
    # glass vestibule with the door
    v = b.walls([W2B(-6.22, 5.4), W2B(-6.22, 3.3), W2B(-1.51, 3.3), W2B(-1.51, 5.4)], z1=-3.14, z0=-7.5, mat=WH, closed=False, name="vestibule", shadow=False); A, F, B = v; hv = 2.84
    side = Grid(1.96, hv, [0, .27, 1.02, hv], [[], [], []], solid=(0,)); A.put(side, A.L / 2, f0); B.put(side, B.L / 2, f0)
    m = 2.385; F.put(Door(1.885, hv, leaves=2, leaf=Leaf("gg", (.62,), stile=.09, kick=.20, handle="long"), frame=.05, mat=WH, depth=.06, button=True, use="lobby"), m, f0)
    for x0, x1 in ((.05, m - .99), (m + .99, F.L - .05)): F.put(Grid(x1 - x0, hv, [0, .27, 1.02, hv], [[], [], []], solid=(0,)), (x0 + x1) / 2, f0)
    with b.at(*WO, 0, rot=WR) as p: p.box(-6.30, -1.43, 3.22, 5.4, -3.14, -2.73, WH, skip="B")
    # clerestory and upper roof
    hi = [W2B(-12.75, 7.0), W2B(WX0, 7.0)]; t = b.walls(hi, z1=7.15, z0=3.0, mat=CU, closed=False, name="clerestory", shadow=False)[0]
    for x in (-10.95, -7.48, -3.98, -.46): t.put(Grid(3.24, 2.80, [0, 2.80], [-1.02, 0, 1.02], bar=.09, mat=CU), x + 12.75, 3.22)
    with t.on() as p: p.box(-.2, t.L, -.22, 0, 6.05, 6.68, CU, skip="B"); p.handrail([(5.6, .5, 7.1), (11.7, .5, 7.1)], h=.6, r=.018, kind="bars", rails=3, mat="aluminium")
    roof = [W2B(WX0, 7.0), W2B(WX0, 19.8), (-3.0, 30.3), (AR, 30.3), (AR, 25.06), (2.5, 25.06), (2.5, YB), (XR, YB), (XR, 19.7), W2B(-12.75, 7.0)]; b.poly([(x, y, 7.12) for x, y in roof], "roof_membrane")
    # courtyard fronts
    q = b.walls([W2B(WX0, 19.8), (-3.0, 30.3), (AR, 30.3)], z1=7.45, z0=-7.5, mat=ST, closed=False, name="atrium back", shadow=False)
    for f in q:
        n = max(1, int(f.L / 3.6)); s = f.L / n
        for k in range(n): f.put(Grid(s - .5, 12.6, [0, 2.7, 3.1, 4.57, 7.0, 7.4, 9.8, 12.6], [-.8, .8], solid=(2, 5)), (k + .5) * s, f0)
    b.note("Mathematics and Science Center: courtyard side of the atrium is not on any photograph; a glass wall is assumed because the hall is lit from there.")
    # glass box behind the bar
    e = b.walls([(2.5, YB), (2.5, 25.06), (NR, 25.06)], z1=11.24, z0=7.0, mat=CU, closed=False, name="glass box", shadow=False); b.poly([(NR, YB, 11.2), (2.5, YB, 11.2), (2.5, 25.06, 11.2), (NR, 25.06, 11.2)], "roof_membrane")
    e[0].put(Grid(3.7, 2.9, [0, 1.45, 2.9], [-.62, .62], bar=.06, mat=CU), 2.1, 7.5); n = 5; s = e[1].L / n
    for k in range(n): e[1].put(Grid(s - .3, 2.9, [0, 1.45, 2.9], [-.6, .6], bar=.06, mat=CU), (k + .5) * s, 7.5)
    e.band(10.55, Profile().by(.12).by(0, .30).by(-.05).by(0, .30).back(), CU)
    # brick forecourt from the doors to the drawn ground
    with b.at(*WO, 0, rot=WR) as p:
        G = lambda x, y: b.ground(*W2B(x, y)); xs, ys = np.linspace(-8.4, .9, 6), np.array([-2.4, .4, 3.3, 5.5]); Z = np.array([[f0 if yy > 3 else f0 - .02 * (3.3 - yy) if yy > 0 else G(xx, yy) + .01 for yy in ys] for xx in xs]); D = np.stack([np.repeat(xs[:, None], 4, 1), np.repeat(ys[None], 6, 0), Z], -1); p.grid(D, "paver_brick"); [p.collide_quad(D[i, j], D[i + 1, j], D[i + 1, j + 1], D[i, j + 1]) for i in range(5) for j in range(3)]


def masses(b):
    """Solids for the far shadows."""
    b.shadow_box(XL, XR, 0, YB, -4, 12); b.shadow_box(AL, AR, AY, AE, -12, 12); b.shadow_box(NL, NR, YB, AY, -6, 12)


def build():
    b = Building("math-science", "Mathematics and Science Center", osm=["way/41109068"], origin=(-206.6276, -42.9238), angle=124.95, floors=(-10.68, -6.11, -1.54, 3.03, 7.60))
    w = main_block(b); roofs(b); dome(b); entrance(b, w); terrace(b, w); drum(b); wing(b); atrium(b); return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
