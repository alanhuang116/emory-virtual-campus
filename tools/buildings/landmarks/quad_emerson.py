"""Cherry Logan Emerson Hall (Cooper Carry 2001), laboratories of the chemistry department, 1515 Dickey Drive. Emory no. 2041, OSM way/51295534.

Frame: x runs to the right (south-east) along the entrance front on the court, y into the building (north-east), z = world height; origin (-188, 70).
Roofs from the 2018 lidar. Facades from three photographs solved together (poses/emerson.json): 1 to 3 cm on the entrance front, 3 to 8 cm on the glass gallery and
the bridge; the north-east front and the stair tower from a small old picture (0.15 m) that shows them free of the neighbour. Grid of 11 feet (P0), storeys of 13 feet 6 (H)."""
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
import numpy as np
from kit import *
from _quad_four import rosy, skirts

ST, PEN, PK, MW, WH, CR, COL, BAND, TEAL, SL, DK, GUT, MET, EDG = "stucco_ivory", "stucco_smooth", "marble_pink", "marble_plain", "paint_white", "paint_cream", "paint_bluegrey", "paint_bluegrey", "spandrel_teal", "step_stone", "bronze_dark", "paint_umber", "metal_panel_gloss", "metal_panel_light"
WT, PT, CLT, BDT, SLT, KT, RT_, MT = 140, 215, 168, 140, 20, 62, 22, 45                      # tints: stucco, penthouse, columns and bands, slabs of the bridge, slate kerb, marble, tiles, slate-blue metal
P0, H = 3.3528, 4.1148
F0 = -7.756; FL = lambda k: F0 + H * k                                                     # floors: court, second, third, penthouse
AX, X0, X1, YF, YB, XN = 23.83, 16.70, 30.88, -17.72, 15.44, -14.10                        # axis of the entrance; walls of the tiled block
OV, GZ = 1.867, 6.53                                                                       # overhang, edge of the gutter
EAVE = [(14.83, -19.59), (32.75, -19.59), (32.75, 17.31), (-14.21, 17.31), (-14.21, -8.44), (14.83, -8.44)]
RING = [(X0, YF), (X1, YF), (X1, YB), (XN, YB), (XN, -8.0), (X0, -8.0)]                    # wall line below that eave, side by side with it
SLOPE = {0: .3327, 1: .4606, 2: .336, 5: .4428}                                            # rise of the roof over its four eaves
PX0, PX1, PY0, PY1, PZ, PE = -17.87, 24.55, -8.60, 6.30, 14.17, 14.50                      # penthouse, its roof and the raised edge of it
TX0, TX1, TY0, TY1, TX = -23.70, -14.10, 2.0, 13.2, -18.90                                 # stair tower, its axis
TW0, TS0, TE1, TL = -24.65, 1.50, -13.55, 10.60                                            # its stucco above the low roofs beside it: north-west, south-west and south-east face, ledge below the metal
GX0, GX1, GY = -20.15, -17.55, -10.0                                                       # glass of the bridge (outer and court side) and of the gallery
VW = (-6.77, -2.65, 1.48)                                                                  # sills
NE_ = lambda k: 28.06 - P0 * k                                                             # window axes of the north-east front, k = 0..12
CX = lambda k: -17.38 + P0 * k                                                             # columns of the gallery
JOINTS = (-6.80, -4.425, -3.68, -2.68, -.30, .455, 1.41, 3.82, 4.57)


# ================================================================================================ windows
class Twin(Window):
    """Two sash windows side by side in a shallow recess between strips of stucco: two slim upright panes above, one below."""
    def __init__(self, h=2.18, low=True, **k): self.low = low; super().__init__(1.70, h, **{"depth": .03, "mat": WH, "use": "lab", **k})
    def _cells(self): return [(-.505, .505)], [(.09, self.h - .075)]
    def cell(self, l): return super().cell(l) if l < 2 else (-.54, .54, .06, self.h - .04) if self.lod2 else None
    def fill(self, p, mat):
        m, g, h, y0, y, q, a = self.mat, self.glass, self.h, self.depth, .125, .61, .85; keep, z0, z1 = p._tint, .09, self.h - .075
        for x0, x1 in ((-a, -q), (q, a)): p.quad((x0, y0, 0), (x1, y0, 0), (x1, y0, h), (x0, y0, h), mat, lod=MID)
        p.quad((-q, y0, 0), (-q, y, 0), (-q, y, h), (-q, y0, h), mat, lod=FINE); p.quad((q, y, 0), (q, y0, 0), (q, y0, h), (q, y, h), mat, lod=FINE); p.quad((-q, y0, h), (-q, y, h), (q, y, h), (q, y0, h), mat, lod=FINE)
        p._tint = 122; p.quad((-q, y0 - .03, .006), (q, y0 - .03, .006), (q, y, .02), (-q, y, .02), m, lod=FINE); yb = y + .055
        p.frame(-q, q, 0, h, (q - .505, q - .505, z0, h - z1), y, yb, m, lod=FINE); p.mbar(0, z0, 0, z1, .085, y - .004, yb, m); p.quad((-.003, y - .010, z0), (.003, y - .010, z0), (.003, y - .010, z1), (-.003, y - .010, z1), DK, lod=FINE)
        for s in (-1, 1):
            x0, x1 = sorted((s * .0425, s * .505)); xc = (x0 + x1) / 2
            if self.low: p.mbar(x0, 1.133, x1, 1.133, .095, y + .004, yb, m); p.mbar(xc, 1.18, xc, z1, .038, y + .012, yb, m); p.panes((x0, xc, x1), (1.18, z1), yb - .008, g); p.panes((x0, x1), (z0, 1.085), yb, g); R = ((z0, 1.085), (1.18, z1))
            else: p.mbar(xc, z0, xc, z1, .038, y + .012, yb, m); p.panes((x0, xc, x1), (z0, z1), yb - .008, g); R = ((z0, z1),)
            for r0, r1 in R: p.quad((x0, y0 - .018, r0), (x1, y0 - .018, r0), (x1, y0 - .018, r1), (x0, y0 - .018, r1), g, lod=(1,))      # farther away flush with the strips: with depth and no reveal one looks past its edge into the hollow house
        p.quad((-q, y0, 0), (q, y0, 0), (q, y0, h), (-q, y0, h), m, lod=(1,)); c = self.cell(2)
        if c: p.quad((c[0], 0, c[2]), (c[1], 0, c[2]), (c[1], 0, c[3]), (c[0], 0, c[3]), g, lod=FAR)
        p._tint = keep


def dress(h=2.18):
    """Flat lintel and thin sill of pink marble."""
    def draw(p):
        p.box(-.905, .905, -.04, 0, h, h + .16, PK, skip="B", tint=KT, lod=FINE); p.quad((-.85, 0, h - .009), (-.85, .03, h - .009), (.85, .03, h - .009), (.85, 0, h - .009), PK, tint=KT, lod=FINE); p.box(-.855, .855, -.04, 0, -.06, 0, PK, skip="B", tint=KT, lod=FINE, fall=.008)
        for a, z0, z1 in ((.905, h, h + .16), (.855, -.06, 0)): p.quad((-a, -.04, z0), (a, -.04, z0), (a, -.04, z1), (-a, -.04, z1), PK, tint=KT, lod=(1,))
    return draw


TW = Twin(extra=dress()); TO = Twin(use="office", extra=dress()); TP = Twin(use="lab"); TB = Twin(1.55, low=False, use="lab", extra=dress(1.55))


class Glaz(Opening):
    """Storey-high glazing of the gallery: rows from the floor up, the top one closed with teal glass; cols = lines between the lights; doors = {column: True}."""
    eased = False
    Z = (.0, .651, 2.2955, 3.0175, 3.623); slack = .04
    def __init__(self, w, cols, door=None, bar=.062, edge=.03, solid=(3,), h=3.623, zs=None, **k): self.cols, self.door, self.bar, self.edge, self.solid, self.zs = cols, door, bar, edge, solid, zs or self.Z; super().__init__(w, h, **{"depth": .07, "use": "lobby", **k})
    def fill(self, p, mat):
        a, w, y, Z, m = self.w / 2, self.bar, self.depth, self.zs, WH; X = [-a, *self.cols, a]; keep, p._tint = p._tint, 120; d = self.door
        for j, z in enumerate(Z):
            q = min(max(z, .0375), self.h - .025) if j in (0, len(Z) - 1) else z; t = .0375 if j == 0 else .025 if j == len(Z) - 1 else .034
            for u0, u1 in ([(-a, a)] if d is None or j > 1 else [(-a, X[d]), (X[d + 1], a)]): p.box(u0, u1, y - .05, y + .03, q - t, q + t, m, skip="BLR", lod=FINE)
        for i, x in enumerate(X): e = i in (0, len(X) - 1); p.box(*((x, x + self.edge) if i == 0 else (x - self.edge, x) if e else (x - w / 2, x + w / 2)), y - .055, y + .03, 0, self.h, m, skip="BTD", lod=FINE)
        for j, (z0, z1) in enumerate(zip(Z, Z[1:])):
            for i, (x0, x1) in enumerate(zip(X, X[1:])):
                if d == i and j == 0: continue
                g = TEAL if j in self.solid else "glass_curtain"
                if d == i and j == 1: z0, z1 = 0, z1; self._leaf(p, x0 + w / 2, x1 - w / 2, z1 - .034, y); p.quad((x0 + .14, y, .3), (x1 - .14, y, .3), (x1 - .14, y, z1 - .14), (x0 + .14, y, z1 - .14), g, lod=(1,)); z0 = Z[1]; continue
                if g == TEAL: p.quad((x0, y + .021, z0), (x1, y + .021, z0), (x1, y + .021, z1), (x0, y + .021, z1), g, tint=20, lod=FINE)
                else: p.panes((x0, x1), (z0, z1), y + .015, g)
                p.quad((x0 + .03, y, z0 + .03), (x1 - .03, y, z0 + .03), (x1 - .03, y, z1 - .03), (x0 + .03, y, z1 - .03), g, lod=(1,))
        p.quad((-a, y + .035, 0), (a, y + .035, 0), (a, y + .035, self.h), (-a, y + .035, self.h), m, lod=(1,)); p.quad((-a, 0, 0), (a, 0, 0), (a, 0, self.h), (-a, 0, self.h), "glass_curtain", lod=FAR); p._tint = keep
    def _leaf(self, p, x0, x1, z1, y):
        """White door with one large pane, lever handle."""
        z0 = -.10; yb = y + .03; p.frame(x0, x1, z0, z1, (.035, .035, 0, .035), y - .045, yb, WH, lod=FINE); [p.quad((a, yb + .003, z0), (c, yb + .003, z0), (c, yb + .003, z1), (a, yb + .003, z1), "paint_charcoal", lod=FINE) for a, c in ((x0 + .01, x0 + .07), (x1 - .07, x1 - .01))]; x0, x1, z1 = x0 + .04, x1 - .04, z1 - .04; p.frame(x0, x1, z0 + .012, z1, (.125, .125, .27, .125), y - .03, yb, WH, lod=FINE); p.panes((x0 + .125, x1 - .125), (z0 + .282, z1 - .125), y + .01, "glass_curtain")
        p.box(x0 + .035, x0 + .085, y - .04, y - .03, 1.02, 1.25, "aluminium", skip="B", lod=FINE); p.pipe([(x0 + .06, y - .03, 1.10), (x0 + .06, y - .09, 1.10), (x0 + .18, y - .09, 1.10)], .010, "aluminium", n=(6, 0, 0), lod=FINE); p.mark("door", (x0 + x1) / 2, 0, z0, w=1.0, button=False, reader=True, glass=True, h=2.3)


class Portal(Opening):
    """Glazing of the two arched entrances: pair of tall glass doors, board, two frosted lights, half-round head in two lights. zs, above the threshold: door, board, lights, transom."""
    eased = False
    def __init__(self, h, zs=(2.722, (2.782, 2.965), (3.176, 4.139), 4.294), solid=True, **k): self.zs, self.solid = zs, solid; super().__init__(1.98, h, **{"shape": "round", "depth": .09, "reveal": WH, "use": "lobby", "segs": (28, 12, 6), **k})
    def cell(self, l): return super().cell(l) if l < 2 else (-.9, .9, .1, self.h - .25)
    def fill(self, p, mat):
        keep, p._tint = p._tint, 124; y, yb, R, r, zc, g = self.depth, self.depth + .05, .99, .945, self.h - .99, "glass_window"; zd, (b0, b1), (l0, l1), tr = self.zs
        # frame, mullion, transoms
        t = np.linspace(0, np.pi, 29); o, i = np.c_[np.cos(t) * R, zc + np.sin(t) * R], np.c_[np.cos(t) * r, zc + np.sin(t) * r]
        for k in range(28): p.quad((*o[k + 1][:1], y, o[k + 1][1]), (i[k + 1][0], y, i[k + 1][1]), (i[k][0], y, i[k][1]), (o[k][0], y, o[k][1]), WH, lod=FINE); p.quad((i[k + 1][0], y, i[k + 1][1]), (i[k + 1][0], yb, i[k + 1][1]), (i[k][0], yb, i[k][1]), (i[k][0], y, i[k][1]), WH, lod=FINE)
        for s in (-1, 1): x0, x1 = sorted((s * r, s * R)); p.box(x0, x1, y, yb, 0, zc, WH, skip="BTD" + ("L" if s < 0 else "R"), lod=FINE)
        p.box(-.067, .067, y - .012, yb, l0, self.h - .05, WH, skip="BTD", lod=FINE); p.box(-r, r, y - .008, yb, l1, tr, WH, skip="BLR", lod=FINE); p.box(-r, r, y - .02, yb, b1 + .008, l0, WH, skip="BLR", lod=FINE); p.box(-r, r, y - .006, yb, b0, b1, WH, skip="BLR", lod=FINE); p.box(-r, r, y + .012, yb, zd, b1 + .008, "paint_grey", skip="BLRTD", lod=FINE)
        # panes
        for s in (-1, 1):
            x0, x1 = sorted((s * .067, s * r)); p.quad((x0, yb, l0), (x1, yb, l0), (x1, yb, l1), (x0, yb, l1), "paint_charcoal", tint=196, lod=FINE); q = np.linspace(np.arccos(.067 / r), 0, 13); A = [(np.cos(v) * r, zc + np.sin(v) * r) for v in q]; ring = [(.067, tr), (r, tr)] + A[::-1]; ring = ring if s > 0 else [(-x, z) for x, z in ring][::-1]; p.pane(ring, yb, g)
            for l0_, l1_, m in ((l0, l1, "paint_charcoal"),): p.quad((x0, y, l0_), (x1, y, l0_), (x1, y, l1_), (x0, y, l1_), m, lod=(1,))
            q = np.linspace(np.arccos(.067 / r), 0, 5); ring = [(.067, tr), (r, tr)] + [(np.cos(v) * r, zc + np.sin(v) * r) for v in q][::-1]; ring = ring if s > 0 else [(-x, z) for x, z in ring][::-1]; p.pane(ring, y, g, lod=(1,))
        # leaves: stiles, a rail at 0.87 m, bent tubes as handles
        for s in (-1, 1):
            e, c, gi, go = s * .929, s * .004, s * .145, s * .757; x0, x1 = sorted((e, c)); u0, u1 = sorted((gi, go)); p.frame(x0, x1, .012, zd, (u0 - x0, x1 - u1, .262, .103), y + .008, yb, WH, lod=FINE); p.mbar(u0, .871, u1, .871, .085, y + .012, yb, WH); p.panes((u0, u1), (.274, .8285), yb - .008, g); p.panes((u0, u1), (.9135, zd - .103), yb - .008, g)
            for z0, z1 in ((.274, .8285), (.9135, zd - .103)): p.quad((u0, y, z0), (u1, y, z0), (u1, y, z1), (u0, y, z1), g, lod=(1,))
            h, k = s * .19, s * .085; yy = y - .075; p.pipe([(k, y + .008, 1.31), (k, yy, 1.31), (h - s * .02, yy, 1.31), (h, yy, 1.285), (h, yy, .625), (h - s * .02, yy, .60), (k, yy, .60), (k, y + .008, .60)], .0155, "aluminium", n=(8, 0, 0), lod=FINE)
            for z in (.25, 1.35, zd - .35): p.box(min(e, e - s * .02), max(e, e - s * .02), y - .012, y + .008, z, z + .11, "aluminium", skip="B", lod=FINE)
        for x0, x1 in ((-r - .01, -.905), (-.03, .03), (.905, r + .01)): p.quad((x0, yb + .003, 0), (x1, yb + .003, 0), (x1, yb + .003, zd + .02), (x0, yb + .003, zd + .02), "paint_charcoal", lod=FINE)     # rebates: dark, so that no daylight shines through the building beside the leaves
        p.disc(.045, y + .008, 1.42, .02, .012, "aluminium", 8); p.box(-r, r, y - .06, y + .05, -.004, .012, "aluminium", skip="BD", lod=FINE)
        o = self.outline(1); p.poly(np.c_[o[:, 0], np.full(len(o), y + .045), o[:, 1]], WH, lod=(1,)); c = self.cell(2); p.quad((c[0], 0, c[2]), (c[1], 0, c[2]), (c[1], 0, c[3]), (c[0], 0, c[3]), g, lod=FAR)
        p.mark("door", 0, 0, 0, w=1.88, button=True, reader=True, glass=True, h=zd); p._tint = keep


ORDER = Profile(0, 0).to(0, .024).to(.207, .024).to(.207, .08).to(.30, .08).to(.30, 0)     # face of the marble arch, from the opening outward


def portal(f, u, z0, zc, **k):
    """Arched entrance in a wall: two orders of pink marble, white jamb in two steps, glazing 0.42 m behind the wall. z0: threshold, zc: centre of the arch."""
    seg = dict(segs=(28, 12, 6)); foot = z0 - .10
    a = f.recess(Void(2.406, zc - foot + 1.203, shape="round", depth=.236, reveal=PK, surround=(ORDER, PK), **seg), u, foot, mat=WH); c = a.recess(Void(2.20, zc - foot + 1.10, shape="round", depth=.094, reveal=WH, **seg), a.L / 2, foot, mat=WH)
    c.put(Portal(zc - z0 + .99, **k), c.L / 2, z0)
    with f.on(u) as p, p.at(use="lobby", room=46, floor=z0) as p:  # from afar the recess is closed: the arch and its glazing as two flat pieces on the wall
        for r, y, z, mat, t in ((1.50, -.04, foot, PK, None), (.96, -.08, z0, "glass_curtain", None)): p.poly([(-r, y, z), (r, y, z), *[(r * np.cos(q), y, zc + r * np.sin(q)) for q in np.linspace(0, np.pi, 7)]], mat, tint=t, lod=FAR)
    with f.on(u) as p:  # joints of the marble
        for z in np.arange(z0 + 1.18, zc, 1.18):
            for s in (-1, 1): x0, x1 = sorted((s * 1.41, s * 1.50)); p.quad((x0, -.0812, z - .004), (x1, -.0812, z - .004), (x1, -.0812, z + .004), (x0, -.0812, z + .004), DK, lod=FINE); x0, x1 = sorted((s * 1.203, s * 1.41)); p.quad((x0, -.0252, z - .004), (x1, -.0252, z - .004), (x1, -.0252, z + .004), (x0, -.0252, z + .004), DK, lod=FINE)
        for t in np.radians((0, 45, 90, 135, 180)):
            cs, sn = np.cos(t), np.sin(t); q = lambda r, e, y: (cs * r - sn * e, y, zc + sn * r + cs * e)
            for r0, r1, y in ((1.203, 1.41, -.0252), (1.41, 1.50, -.0812)): p.quad(q(r0, -.004, y), q(r1, -.004, y), q(r1, .004, y), q(r0, .004, y), DK, lod=FINE)


# ================================================================================================ main block
def joints(f, zs, u0=.0, u1=None, cut=()):
    """Fine joints in the stucco."""
    u1 = f.L if u1 is None else u1
    with f.on() as p:
        for z in zs:
            e = [u0 + .01] + [q for a, c, z0, z1 in cut if z0 < z < z1 for q in (a, c)] + [u1 - .01]
            for a, c in zip(e[::2], e[1::2]): p.quad((a, -.007, z - .006), (c, -.007, z - .006), (c, -.007, z + .006), (a, -.007, z + .006), ST, tint=52, lod=FINE)


def upright(f, u, z0, z1):
    with f.on(u) as p: p.quad((-.006, -.007, z0), (.006, -.007, z0), (.006, -.007, z1), (-.006, -.007, z1), ST, tint=52, lod=FINE)


def main_block(b):
    w = b.walls([(X0, GY - .02), (X0, YF), (X1, YF), (X1, YB), (XN, YB), (XN, TY1 - .1)], z1=6.2, mat=ST, tint=WT, closed=False, below=.6, name="main"); NW, F, SE, NE, E = w; u = lambda x: x - X0
    for v, use in zip(VW, ("office", "office", "lab")):
        for d in (-5.029, 5.029): F.put(TO, u(AX + d), v, use=use)
    for d in (-1.676, 1.676): F.put(TO, u(AX + d), VW[2])
    portal(F, u(AX), -7.782, -2.475)
    NE.grid(TW, VW, [X1 - NE_(k) for k in range(13)]); [NE.put(TB, X1 - NE_(k), -11.80) for k in range(9, 13)]
    ys = [SE.L / 2 + (k - 4) * P0 for k in range(9)]; SE.grid(TW, VW, ys)
    for v in VW: NW.put(TO, GY - .02 + 14.90, v)
    b.note("Emerson Hall: the south-east side has no photograph; nine windows a storey on the 11-foot grid, like the measured north-east front. One row of windows on the short side of the wing is a guess too.")
    # half-round string over the plinth, marble line under the eaves, joints
    w.band(-7.16, Profile().torus(.13, .09), ST, sides=[0, 1, 2], gaps=[(1, u(AX) - 1.5, u(AX) + 1.5)], tint=WT + 24, tol=(0, .02, .1)); w.band(6.10, Profile().by(.03).by(0, .10).back(), PK, sides=[0, 1, 2, 3, 4], tint=KT, tol=(0, .02, .1), min_out=(0, 0, .3))
    joints(F, JOINTS, cut=[(u(AX) - 1.5, u(AX) + 1.5, -9, -2.2)]); joints(SE, JOINTS); joints(NE, JOINTS); joints(NW, JOINTS)
    upright(F, u(17.10), -7.0, 6.08); upright(F, u(30.51), -7.0, 6.08); upright(F, u(AX), .42, 6.08); upright(F, u(AX), -.97, -.29)
    return w


def bracket(t):
    """Double bracket under the sloping soffit: a rafter tail, below it a short level block. Origin on the wall, z = world height; t = rise of this slope."""
    p = Part(); s = GZ + OV * t - .49; q = lambda d: s - t * d
    p.slab([(0, s - .19), (0, q(0) + .01), (-1.47, q(1.47) + .01), (-1.47, q(1.47) - .165), (-1.44, q(1.44) - .19)][::-1], -.07, .07, CR, lod=FINE, skip=""); p.slab([(0, s - .50), (0, s - .15), (-.72, q(.72) - .15), (-.75, q(.75) - .17), (-.75, s - .47), (-.72, s - .50)][::-1], -.071, .071, CR, lod=FINE)
    for x in (-.07, .07): e = [(x, 0, s - .5), (x, -.75, s - .5), (x, -1.47, q(1.47) - .18), (x, -1.47, q(1.47)), (x, 0, s)]; p.poly(e if x < 0 else e[::-1], CR, lod=(1,))
    return p


def spout(f, u, foot, front=False):
    """Round grey downspout: outlet at the gutter, slanting arm back to the wall, thin stay up to the soffit, straps."""
    with f.on(u) as q, q.at(tint=76) as p:
        p.pipe([(0, -1.83, 6.37), (0, -1.83, 6.08), (0, -.12, 4.70), (0, -.10, 4.62), (0, -.10, foot)], .052, "zinc_panel", n=(8, 0, 0), caps=False); p.box(-.05, .05, -.15, -.05, foot, 4.7, "zinc_panel", skip="BTD", bevel=0, lod=(1,)); p.pipe([(0, -.12, 4.70), (0, -.82, 6.40)], .028, GUT, n=(6, 0, 0), caps=False)
        for z in (4.6, 2.35, .2, -1.95, -4.1, -6.25, -8.4, -10.5):
            if z > foot + .4: p.box(-.066, .066, -.162, -.04, z, z + .05, "zinc_panel", skip="B", lod=FINE, bevel=0)


def eaves(b, w):
    r = b.roof(offset_ring(EAVE, -.15), z=GZ + .05, pitch=np.degrees(np.arctan(SLOPE[0])), pitches={k: np.degrees(np.arctan(SLOPE[k])) for k in (1, 2, 5)}, gables=[3, 4], to=10.32, deck="roof_membrane", tint=RT_, name="tiles")
    with b.at(tint=128): r.eaves(RING, drop=.49, slope=True, mat=CR, fascia=Profile(-.03, -.20).to(-.004, -.20).to(-.004, -.003).to(-.03, -.003))      # up to the tiles: farther away their ends are missing
    r.carry(w, .49)
    # gutter, crown moulding, fascia along the free edges
    i = lambda d: offset_ring(EAVE, -d); q = i(.14); path = [tuple(q[5] + (0, -.02)), *map(tuple, q[:3]), (XN - .02, q[2][1])]
    b.sweep(path, Profile(-.05, 6.125).to(-.05, 5.94).to(0, 5.94).to(0, 6.19).to(.014, 6.195).to(.014, 6.215).cyma(.05, .11).to(.064, 6.40).to(-.02, 6.40), WH, tint=126, tol=(0, .03, .1), min_out=(0, 0, 0)); b.sweep(path, Profile(.0, 6.335).to(.10, 6.335).to(.135, 6.375).to(.14, 6.52).to(.12, 6.52).to(.115, 6.44).to(0, 6.44), GUT, tint=170, tol=(0, .05, .1), min_out=(0, 0, 0))
    # the eave ends beside the stair tower: a boarded cheek between soffit and tiles, and the wall drawn up to the soffit
    zr = lambda y: GZ + .05 + (17.16 - y) * SLOPE[2]; y0, y1 = TY1 - .2, 17.15; x = XN + .045
    b.poly([(XN, YB, 6.19), (XN, y0, 6.19), (XN, y0, zr(y0) - .40), (XN, YB, zr(YB) - .40)], ST, tint=WT); b.poly([(x, y1, zr(y1) - .49), (x, y0, zr(y0) - .49), (x, y0, zr(y0) - .03), (x, y1, zr(y1) - .03)], CR, tint=128)
    # brackets on the grid
    N, F, SE, NE, E = w; B = {k: bracket(SLOPE[k]) for k in SLOPE}
    for f, k, us in ((F, 0, [AX - X0 + 1.757 * j for j in range(-4, 5)]), (NE, 2, [X1 - NE_(j / 2 - .5) for j in range(26)]), (SE, 1, [SE.L / 2 + 1.6764 * j for j in range(-9, 10)]), (N, 5, [N.L - .07 - 1.757 * j for j in range(6)])):
        for uu in us:
            with f.on(uu, 0) as p: p.put(B[k])
    for x in (20.52, 27.16): spout(F, x - X0, -7.9)
    for k in (2.5, 5.5, 8.5, 11.5): x = NE_(k); spout(NE, X1 - x, b.ground(x, YB + .3) - .1)
    for k in (1.5, 6.5): u = SE.L / 2 + (k - 4) * P0; spout(SE, u, b.ground(X1 + .3, YF + u) - .1)
    return r


def front(b, w):
    """Name, lamps, plate and the strip of pale stone along the entrance front."""
    F = w[1]; u = AX - X0
    with F.on(u) as p:
        for x0, x1 in ((-3.19, 0), (0, 3.19)): p.box(x0 + .002, x1 - .002, -.03, 0, -.29, .415, MW, skip="B", tint=126, lod=FINE)
        p.box(-3.19, 3.19, -.03, 0, -.29, .415, MW, skip="B", tint=126, lod=(1,)); p.quad((-3.19, -.04, -.29), (3.19, -.04, -.29), (3.19, -.04, .415), (-3.19, -.04, .415), MW, tint=126, lod=FAR)
        # small capitals, word by word as measured on the photograph
        for t, h, x0, x1 in (("C", .235, -2.985, -2.765), ("HERRY", .195, -2.725, -1.545), ("L", .235, -1.360, -1.215), ("OGAN", .195, -1.180, -.045), ("E", .235, .150, .295), ("MERSON", .195, .335, 1.820), ("H", .235, 2.030, 2.235), ("ALL", .195, 2.275, 2.970)): p.letters(t, h, "sign_dark", x=(x0 + x1) / 2, z=-.045, width=x1 - x0, y=-.034)
        # marble plate on four screws
        with p.at(2.634, 0, -6.345) as q:
            q.box(-.537, .537, -.035, 0, -.305, .305, MW, skip="B", tint=112, lod=MID); [q.disc(a, -.035, z, .016, .008, "bronze_dark", 8) for a in (-.475, .475) for z in (-.245, .245)]
            for ln, z in (((("C", .098, -.405, -.325), ("HERRY", .076, -.315, -.040), ("L", .098, .040, .095), ("OGAN", .076, .105, .405)), .045), ((("E", .098, -.405, -.340), ("MERSON", .076, -.330, .035), ("H", .098, .105, .185), ("ALL", .076, .195, .405)), -.095)):
                for t, h, x0, x1 in ln: q.letters(t, h, "sign_dark", x=(x0 + x1) / 2, z=z, width=x1 - x0, y=-.039)
        # half-round lamps with louvres, small fittings on the plinth
        for s in (-1, 1):
            with p.at(s * 1.888, 0, -5.94) as q:
                n = 7; q.revolve(Profile(.118, .015).to(.112, .05).to(.085, .092).to(.045, .115).to(.0, .122), WH, n=(16, 8, 0), arc=(180, 360), caps=False, lod=MID); q.poly([(np.cos(t) * .118, np.sin(t) * .118, .015) for t in np.radians(np.linspace(180, 360, 9))][::-1], WH, lod=FINE)
                q.revolve(Profile(.085, -.115).to(.085, .015), "lamp_glow", n=(12, 6, 0), arc=(180, 360), caps=False, lod=MID)
                for z in (-.035, -.075, -.118): q.revolve(Profile(.095, z).to(.120, z - .006).to(.120, z + .006).to(.095, z + .012), WH, n=(16, 0, 0), arc=(180, 360), caps=False, lod=FINE)
                q.mark("light", 0, -.12, -.10, light="spot")
            with p.at(s * 1.875, 0, -7.37) as q: q.box(-.035, .035, -.05, 0, -.045, .045, "bronze_dark", skip="B", lod=FINE); q.disc(0, -.05, 0, .022, .02, "aluminium", 8)
    # pale stone strip, a little broader before the door. Its heights are fixed: the ground is cut to it, so it must not be read from the ground again
    xs = np.linspace(16.3, 31.3, 11); Z = ((-7.875, -7.850, -7.831, -7.801, -7.770, -7.764, -7.742, -7.740, -7.738, -7.733, -7.726), (-7.873, -7.853, -7.840, -7.807, -7.780, -7.767, -7.734, -7.701, -7.693, -7.695, -7.700))
    # beside the door the last hand's breadth is canted up against the wall, over the edge of the earth that the ground leaves there
    xs = np.sort(np.r_[xs, 22.36, 22.40, 25.26, 25.30]); Z = [np.interp(xs, np.linspace(16.3, 31.3, 11), z) for z in Z]; up = np.where((xs < 22.38) | (xs > 25.28), .035, 0)
    b.grid(np.array([[(x, -18.27, Z[0][i]), (x, -17.86, Z[0][i] + (Z[1][i] - Z[0][i]) * .72 + up[i] * .35), (x, -17.70, Z[1][i] + up[i])] for i, x in enumerate(xs)]), "limestone_plain", tint=140, lod=MID)
    b.grid(np.array([[(x, -17.71, np.interp(x, xs, Z[1])), (x, -17.40, -7.774)] for x in (22.55, 23.2, 23.8, 24.4, 25.11)]), "limestone_plain", tint=140, lod=MID)     # the same stone in the recess, up to the threshold


# ================================================================================================ gallery on the court, bridge to Atwood
def gallery(b):
    g = b.walls([(GX1, -19.5), (GX1, GY), (X0, GY)], z1=(4.16, 4.32), z0=-9.0, mat=WH, tint=120, closed=False, name="gallery", shadow=False); C, F = g; u = lambda x: x - GX1
    n = b.walls([(GX0, TY0 + .1), (GX0, -19.5)], z1=4.16, mat=WH, tint=120, closed=False, below=.6, name="outer side of the bridge", shadow=False)[0]
    for k in range(4):
        z = FL(k) - .55 if k else -14.5; F.zone(z, FL(k) + .117, COL, CLT); C.zone(FL(k) - .42 if k else -9, FL(k) + .055, BAND, BDT) if k < 3 else None; n.zone(FL(k) - .42 if k else -9, FL(k) + .055, BAND, BDT) if k < 3 else None
    C.zone(3.70 + .474 - .10, 9, BAND, BDT); n.zone(3.70 + .474 - .10, 9, BAND, BDT); n.zone(-16, F0 - .42, ST, WT)
    # low storey under the overhang of the roof: the strip lies inside the outline of OSM, so the ground there climbs from the lawn to the court (2.5 m); nobody has photographed this corner
    b.box(-23.05, GX0 + .03, -12.15, TY0 + .05, -14.0, F0 - .62, ST, skip="DR", tint=WT, collide=True); b.box(-23.10, GX0 + .03, -12.20, TY0 + .05, F0 - .62, F0 - .52, COL, skip="RT", tint=CLT); b.quad((-23.10, -12.20, F0 - .52), (GX0 + .03, -12.20, F0 - .52), (GX0 + .03, TY0 + .05, F0 - .52), (-23.10, TY0 + .05, F0 - .52), "roof_membrane_grey", tint=128)
    even = lambda w: [-w / 2 + .84]
    for k in range(3):
        for j in range(10): w = P0 - .022; F.put(Glaz(w, [-w / 2 + .84] if j % 2 == 0 else [0.0]), u((CX(j) + CX(j + 1)) / 2), FL(k) + .117)
        a, c = CX(10), X0 - .02; F.put(Glaz(c - a - .022, []), u((a + c) / 2), FL(k) + .117)
    # the bridge: the same rows between slabs of grey metal; a white door on the court
    y0, y1 = -19.40, -10.62; w = y1 - y0; at = lambda *ys: [y - (y0 + y1) / 2 for y in ys]; zb = (0, .651 + .062, 2.2955 + .062, 3.0175 + .062, 3.623)
    for k in range(3):
        cols = at(-18.65, -16.81, -15.82, -15.41, -14.27, -13.86, -12.90, -11.02) if k == 0 else at(-18.65, -16.81, -13.86, -12.90, -11.02); C.put(Glaz(w, cols, door=4 if k == 0 else None, zs=zb), (y0 + y1) / 2 + 19.5, FL(k) + .055)
        L = n.L; m = 6; s = (L - .3) / m
        for j in range(m): n.put(Glaz(s - .02, [-s / 4 + .4] if j % 2 else [0.0], zs=zb), .15 + (j + .5) * s, FL(k) + .055)
    with C.on() as p:  # joints of the slabs
        for k in range(1, 4):
            z0, z1 = (FL(k) - .42, FL(k) + .055) if k < 3 else (4.074, 4.05); L = [y + 19.5 for y in np.arange(-19.38, -10.6, 1.22)]
            if k < 3: [p.quad((v - .005, -.002, z0), (v + .005, -.002, z0), (v + .005, -.002, z1), (v - .005, -.002, z1), DK, lod=FINE) for v in L]
    # floors between the storeys: pale metal edge, dark recess, slab edge
    x0, x1 = GX1 + .02, X0
    for k in (1, 2):
        z = FL(k); b.slab([(GY + .02, z - .385), (-11.10, z - .385), (-11.10, z - .26), (GY + .02, z - .26)][::-1], x0 - .45, x1, COL, tint=CLT, ends=True); b.slab([(GY + .06, z - .262), (-10.97, z - .262), (-10.97, z - .108), (GY + .06, z - .108)][::-1], x0 - .43, x1, DK, lod=MID); b.slab([(GY + .02, z - .11), (-10.91, z - .11), (-10.91, z), (GY + .02, z)][::-1], x0 - .45, x1, COL, tint=CLT + 20)
        for x in np.arange(x0 + .8, x1, 1.219): b.quad((x, -10.913, z - .11), (x + .008, -10.913, z - .11), (x + .008, -10.913, z), (x, -10.913, z), DK, lod=FINE)
    # round steel columns, one length a storey, seam, joint, dark ring at the head
    r = .205; z0s = (F0, FL(1), FL(2)); z1s = (FL(1) - .385, FL(2) - .385, 4.36)
    for j in range(10):
        with b.at(CX(j), -10.53, 0, tint=CLT) as p:
            for a, c in zip(z0s, z1s):
                p.revolve(Profile(r, a).to(r, c - .02), COL, n=(18, 0, 0), caps=False, lod=FINE); p.revolve(Profile(r - .015, c - .02).to(r - .015, c), DK, n=(18, 0, 0), caps=False, lod=FINE); p.revolve(Profile(r + .002, a + 2.40).to(r + .002, a + 2.408), DK, n=(18, 0, 0), caps=False, lod=FINE)
                t = np.radians(-62); q = lambda e, z: ((r + .002) * np.cos(t + e), (r + .002) * np.sin(t + e), z); p.quad(q(-.012, a), q(.012, a), q(.012, c - .02), q(-.012, c - .02), DK, lod=FINE)
            p.revolve(Profile(r, F0).to(r, 4.3), COL, n=(0, 7, 4), caps=False, lod=COARSE); p.collide_box(-r, r, -r, r, F0, F0 + 3)
    # metal roof: two strips at the edge, boarded soffit rising outward
    e0, ye, zs, zi = -23.09, -12.60, 4.60, 4.24; path = [(e0, TY0), (e0, ye), (X0, ye)]
    b.sweep(path, Profile(-.10, 4.60).to(-.045, 4.60).to(-.045, 4.76).to(-.10, 4.765).to(-.10, 4.855).to(0, 4.86).to(0, 4.965).to(-.2, 4.975), COL, tint=CLT + 14, caps=False, tol=(0, .03, .2), min_out=(0, 0, 0)); b.poly([(e0 + .1, ye + .1, 4.97), (X0, ye + .1, 4.97), (X0, PY0, 4.97), (PX0, PY0, 4.97), (PX0, TY0, 4.97), (e0 + .1, TY0, 4.97)], "roof_membrane", tint=20)
    a, c, d = (e0 + .05, ye + .05), (GX0, GY), (X0, GY); q = lambda A, B_, C_, D_: b.quad(A, B_, C_, D_, COL, tint=CLT + 10)
    b.quad((GX0, GY, zi), (X0, GY, zi), (X0, ye + .05, zs), (e0 + .05, ye + .05, zs), COL, tint=6); b.quad((GX0, TY0, zi), (GX0, GY, zi), (e0 + .05, ye + .05, zs), (e0 + .05, TY0, zs), COL, tint=6)
    b.quad((GX0, TY0, 4.10), (GX0, GY, 4.10), (GX0, GY, 4.26), (GX0, TY0, 4.26), COL, tint=6)      # from the head of the glass to the soffit
    b.quad((X0, PY0 + .05, 4.9), (X0, GY - .03, 4.9), (X0, GY - .03, 6.8), (X0, PY0 + .05, 6.8), ST, tint=WT)      # wall of the tiled block over the roof of the gallery
    for x in np.arange(-19.2, X0, .838): t = (zs - zi) / (GY - ye); b.quad((x, GY, zi - .008), (x + .012, GY, zi - .008), (x + .012, ye + .08, zs - .008 - .03 * t), (x, ye + .08, zs - .008 - .03 * t), DK, lod=FINE)
    # roof of the bridge, its edge; closed end at Atwood
    b.quad((GX0, -19.5, -13.4), (GX1, -19.5, -13.4), (GX1, -19.5, 4.16), (GX0, -19.5, 4.16), ST, tint=WT)
    b.poly([(GX0, -19.6, 4.17), (GX1, -19.6, 4.17), (GX1, GY, 4.17), (GX0, GY, 4.17)], "roof_membrane_grey", tint=110)
    for x, rot in ((GX1, 90), (GX0, -90)):
        y = -19.6 if rot > 0 else ye + 2.0
        with b.at(x, y, 0, rot=rot) as p: p.box(0, 9.0, -.05, .1, 4.04, 4.20, COL, tint=CLT, lod=MID)
    b.quad((X0 - .001, GY + .03, -8.4), (X0 - .001, GY - .03, -8.4), (X0 - .001, GY - .03, 4.3), (X0 - .001, GY + .03, 4.3), ST, tint=WT)      # the stucco runs on behind the last upright of the glass
    # joint between the bridge and Atwood: a set-back metal cover closes it
    b.box(GX0 + .05, GX1 - .05, -20.0, -19.49, -13.4, 4.15, COL, skip="FBD", tint=CLT - 30, bevel=0)
    # tall column and rain pipe before the bridge
    with b.at(-17.16, -13.30, 0, tint=CLT) as p:
        p.revolve(Profile(.25, -8.3).to(.25, 4.42), COL, n=(20, 8, 4), caps=False); p.collide_box(-.25, .25, -.25, .25, F0, F0 + 3)
        for z in (-5.36, -2.96, -.56, 1.84): p.revolve(Profile(.252, z).to(.252, z + .008), DK, n=(20, 0, 0), caps=False, lod=FINE)
    b.pipe([(-17.32, -12.80, -8.3), (-17.32, -12.80, 4.45)], .05, "zinc_panel", n=(8, 4, 0), caps=False)
    # kerb of blue-grey slate before the glass, brown setting bed, pale border
    b.box(GX1 + .02, X0, -11.37, GY, F0 - .117, F0, SL, tint=SLT, skip="BLRD", bevel=.008); b.box(GX1 + .02, X0, -11.335, GY, -8.05, F0 - .117, "concrete_smooth", tint=30, skip="BTLRD", bevel=0); b.box(GX1 + .3, X0, -11.66, -11.335, -8.3, -7.925, "limestone_plain", tint=140, skip="BD", lod=MID, bevel=0)
    b.collide_quad((GX1, -11.37, F0), (X0, -11.37, F0), (X0, GY, F0), (GX1, GY, F0)); b.collide_box(GX1, X0, -11.4, -11.3, -8.2, F0)
    b.shadow_box(GX0, X0, GY - .5, PY0, -8, 4.9); b.shadow_box(GX0, GX1, -19.5, GY, -8, 4.0); b.shadow_box(e0, X0, ye, GY, 4.6, 4.95)
    b.note("Emerson Hall: the outer (north-west) side of the bridge and of the gallery's end is glazed like the measured court side above a stucco storey; no photograph shows it. The low storey under the overhang beside the stair tower is invented.")
    return g, n


# ================================================================================================ penthouse and what stands on it
def penthouse(b):
    ring = [(PX0, PY0), (PX1, PY0), (PX1, PY1), (PX0, PY1)]; w = b.walls(ring, z1=PE, z0=4.6, mat=PEN, tint=PT, name="penthouse", collide=False); F = w.front
    for c in (-14.1, -7.4, -.7, 6.0, 12.7):
        for d in (-1.17, 1.17): F.put(TP, c + d - PX0, 5.60)
    S, E, N, W = w; joints(S, (8.62,)); joints(W, (8.62,))
    for f, z0 in ((E, 10.1), (N, 10.2), (W, 5.1)):
        for q in np.linspace(0, f.L, max(2, int(round(f.L / 7))) + 1)[1:-1]: upright(f, q, z0, PE - .14)
    hole = [(-17.2, -3.62), (-17.2, 1.62), (-15.48, 1.62), (-15.48, -3.62)]
    # no parapet: the membrane climbs 0.33 m over the last metre to a thin metal edge
    i = [(PX0 + .55, PY0 + .95), (PX1 - .95, PY0 + .95), (PX1 - .95, PY1 - .95), (PX0 + .55, PY1 - .95)]; M = dict(mat="roof_membrane", tint=14)
    b.poly([(*q, PZ) for q in i], M["mat"], holes=[[(*q, PZ) for q in hole]], tint=M["tint"])
    for k in range(4): m = (k + 1) % 4; b.quad((*ring[k], PE), (*ring[m], PE), (*i[m], PZ), (*i[k], PZ), M["mat"], tint=M["tint"])
    b.sweep(ring, Profile(0, -.13).to(.035, -.13).to(.035, .05).to(-.08, .05).to(-.08, -.02), EDG, z=PE, closed=True, tint=60, min_out=(0, 0, .3))
    # air shaft beside the stair, black in every photograph: louvres on all its sides
    x0, x1, y0, y1 = -17.2, -15.48, -3.62, 1.62; b.poly([(x0, y0, 8.8), (x1, y0, 8.8), (x1, y1, 8.8), (x0, y1, 8.8)], "roof_membrane_grey", tint=60)
    for A, B_ in (((x0, y0), (x0, y1)), ((x0, y1), (x1, y1)), ((x1, y1), (x1, y0)), ((x1, y0), (x0, y0))): b.quad((*A, 13.55), (*B_, 13.55), (*B_, PZ), (*A, PZ), PEN, tint=PT); b.quad((*A, 8.8), (*B_, 8.8), (*B_, 13.55), (*A, 13.55), "louver", tint=60)
    enclosure(b)
    return w


def enclosure(b):
    """Stucco screen round the exhaust plant, as high as a storey; its broad top falls inward and is covered with the membrane of the roof."""
    o = [(-11.35, -5.2), (10.2, -5.2), (10.2, 3.0), (-11.35, 3.0)]; t = .82; i = [(o[0][0] + t, o[0][1] + t), (o[1][0] - t, o[1][1] + t), (o[2][0] - t, o[2][1] - t), (o[3][0] + t, o[3][1] - t)]; zo, zi = 17.62, 17.33
    for k in range(4):
        m = (k + 1) % 4; b.quad((*o[k], PZ - .02), (*o[m], PZ - .02), (*o[m], zo), (*o[k], zo), PEN, tint=PT); b.quad((*i[m], PZ), (*i[k], PZ), (*i[k], zi), (*i[m], zi), PEN, tint=PT - 40); b.quad((*o[k], zo), (*o[m], zo), (*i[m], zi), (*i[k], zi), "roof_membrane", tint=30)
    b.sweep(o, Profile(0, -.10).to(.03, -.10).to(.03, .035).to(-.06, .035).to(-.06, -.03), EDG, z=zo, closed=True, tint=90, lod=MID)
    for y, n in ((o[0][1] - .004, -1), (o[2][1] + .004, 1)):                                # control joints in the long sides
        for x in np.linspace(o[0][0], o[1][0], 6)[1:-1]: e = (x - .007 * -n, x + .007 * -n); b.quad((e[0], y, PZ + .05), (e[1], y, PZ + .05), (e[1], y, zo - .12), (e[0], y, zo - .12), PEN, tint=20, lod=FINE)
    fans(b)


def fans(b):
    """Four exhaust units of the laboratories, 2.8 m apart: on the north-east side a flat plenum, then a gap with a flexible sleeve, on the south-west side the fan housing with a sloping top and a white stack that
    shows half a metre above the screen. Places and heights from the lidar of 2018, still the same in the photographs of 2024 and 2025."""
    z = PZ; yb, y0, y1, ye, zn, zs = -3.68, -1.32, -.88, 1.72, 16.15, 15.80
    for x, w, sx, sy, zt in ((-1.25, 2.30, -1.35, -2.15, 18.0), (1.30, 2.40, 1.30, -2.45, 18.25), (3.95, 2.30, 4.15, -2.25, 18.1), (6.80, 2.40, 7.10, -2.0, 18.15)):
        a, c = x - w / 2, x + w / 2; xm = a + .42 * w; H = dict(mat="hvac", lod=MID)
        b.box(a, c, y1, ye, z + .16, zn, "hvac", skip="DT", tint=190, lod=MID, bevel=0); b.quad((a, y1, zn), (xm, y1, zn), (xm, ye, zn), (a, ye, zn), "paint_white", tint=150, lod=MID); b.quad((xm, y1, zn), (c, y1, zn), (c, ye, zn), (xm, ye, zn), tint=170, **H)
        b.quad((a, yb, z + .16), (c, yb, z + .16), (c, yb, zs), (a, yb, zs), tint=190, **H); b.quad((c, y0, z + .16), (a, y0, z + .16), (a, y0, zn), (c, y0, zn), tint=190, **H)
        for u, s_ in ((a, 1), (c, -1)): q = [(u, y0, z + .16), (u, yb, z + .16), (u, yb, zs), (u, y0, zn)]; b.quad(*(q if s_ > 0 else q[::-1]), tint=190, **H)
        b.quad((a, yb, zs), (c, yb, zs), (c, y0, zn), (a, y0, zn), "paint_white", tint=170, lod=MID)
        b.box(x - .5, x + .5, y0, y1, z + .5, z + 1.55, DK, skip="FB", tint=128, lod=MID, bevel=0)
        for y in (yb + .12, y0 - .12, y1 + .12, ye - .12): b.box(a, c, y - .06, y + .06, z, z + .16, "galvanized", skip="TD", lod=FINE, bevel=0)
        for q in (a + w / 3, a + 2 * w / 3):                                                # joints of the panels
            b.quad((q - .008, yb - .004, z + .2), (q + .008, yb - .004, z + .2), (q + .008, yb - .004, zs - .04), (q - .008, yb - .004, zs - .04), DK, lod=FINE); b.quad((q + .008, ye + .004, z + .2), (q - .008, ye + .004, z + .2), (q - .008, ye + .004, zn - .04), (q + .008, ye + .004, zn - .04), DK, lod=FINE)
        for u, s_ in ((a - .004, 1), (c + .004, -1)):
            for y in (-2.5, .42): q = [(u, y + .008, z + .2), (u, y - .008, z + .2), (u, y - .008, zs - .02), (u, y + .008, zs - .02)]; b.quad(*(q if s_ > 0 else q[::-1]), DK, lod=FINE)
        with b.at(sx, sy, 0) as p:                                                           # square curb, cone, wind band
            zb = zs + (zn - zs) * (sy - yb) / (y0 - yb); p.box(-.62, .62, -.62, .62, zb - .12, zb + .16, "galvanized", skip="D", tint=150, lod=FINE, bevel=0)
            p.revolve(Profile(.56, zb + .16).to(.56, zb + .55).to(.42, zt - .75).to(.42, zt - .5), "paint_white", n=(18, 0, 0), lod=FINE, caps=False, tint=190); p.revolve(Profile(.62, zt - .95).to(.62, zt - .6).to(.52, zt).to(.47, zt).to(.47, zt - .3), "paint_white", n=(18, 0, 0), lod=FINE, caps=False, tint=200)
            p.revolve(Profile(.47, zt - .28).to(0, zt - .28), "shadow_void", n=(18, 0, 0), lod=FINE, caps=False)
            p.revolve(Profile(.60, zb - .05).to(.50, zt), "paint_white", n=(0, 7, 4), lod=COARSE, caps=False, tint=190); p.revolve(Profile(.50, zt).to(0, zt), "shadow_void", n=(0, 7, 4), lod=COARSE, caps=False)
            for k in (40, 160, 280): u, v = np.cos(np.radians(k)), np.sin(np.radians(k)); p.bar([(.50 * u, .50 * v, zt - 1.05), (.60 * u, .60 * v, zt - .9)], .05, .04, "galvanized", lod=FINE)
    b.box(-2.4, 8.0, yb, ye, z, 16.05, "hvac", skip="D", tint=200, lod=FAR, bevel=0)


# ================================================================================================ stair tower
class Strip(Opening):
    """Tall window of the stairs: two lights side by side, a bar every 1.37 m, a closed panel at each floor."""
    eased = False; slack = .04
    def fill(self, p, mat):
        a, h, y = self.w / 2, self.h, self.depth; keep, p._tint = p._tint, 124; Z = [z for z in np.arange(-3.641 - 10 * H / 3, 9, H / 3) - self.z0 if .15 < z < h - .15]; Z = [0, *Z, h]; p.frame(-a, a, 0, h, .06, y, y + .05, WH, lod=FINE); p.box(-.045, .045, y - .01, y + .05, .06, h - .06, WH, skip="BTD", lod=FINE)
        for z in Z[1:-1]: p.box(-a + .06, a - .06, y, y + .05, z - .035, z + .035, WH, skip="BLR", lod=FINE)
        for z0, z1 in zip(Z, Z[1:]):
            p.panes((-a + .06, 0, a - .06), (z0, z1), y + .045, "glass_window")
            for x0, x1 in ((-a + .07, -.05), (.05, a - .07)): p.quad((x0, y, z0 + .05), (x1, y, z0 + .05), (x1, y, z1 - .05), (x0, y, z1 - .05), "glass_window", lod=(1,))
        p.quad((-a, y + .035, 0), (a, y + .035, 0), (a, y + .035, h), (-a, y + .035, h), WH, lod=(1,)); p.quad((-a, 0, 0), (a, 0, 0), (a, 0, h), (-a, 0, h), "glass_window", lod=FAR); p._tint = keep


def tower(b):
    ring = [(TX0, TY0), (TX1, TY0), (TX1, TY1), (TW0, TY1), (TW0, 4.4), (TX0, 4.4)]; w = b.walls(ring, z1=TL, z0=None, mat=ST, tint=WT, below=.7, name="tower"); S, E, N, W = list(w)[:4]; u = lambda x: TX1 - x; f0 = -13.42
    s = Strip(1.14, 11.12, depth=.12, use="stair"); s.z0 = -3.36; N.put(s, u(TX), -3.36)
    portal(N, u(TX), f0, -6.45, zs=(2.722, (2.782, 2.965), (3.42, 4.60), 4.76))
    joints(N, (7.93, 3.82, -.30, -4.425, -10.35), cut=[(u(TX) - 1.5, u(TX) + 1.5, -14, -5.0), (u(TX) - .57, u(TX) + .57, -3.4, 7.8)]); joints(W, (7.93, 3.82, -.30, -4.425))
    with N.on(u(TX)) as p:
        p.box(-.70, .70, -.04, 0, 7.77, 7.93, PK, skip="B", tint=KT, lod=MID); p.box(-.66, .66, -.04, 0, -3.42, -3.36, PK, skip="B", tint=KT, lod=MID)
        # flat canopy over the door on two brackets, lamps beside the arch
        p.box(-1.42, 1.42, -2.2, -.0, -10.50, -10.17, "metal_panel_dark", skip="B", lod=ALL); p.box(-1.46, 1.46, -2.24, 0, -10.24, -10.13, "metal_panel_dark", skip="B", tint=160, lod=MID)
        for q in (-1.1, 1.1): p.box(q - .04, q + .04, -2.0, 0, -10.60, -10.50, "metal_panel_dark", skip="BT", lod=FINE); p.mark("light", q, -1.1, -10.62, light="spot")
        for q in (-1.95, 1.95):
            with p.at(q, 0, -9.35) as l: l.wall_light("pack", mat="paint_white")
    # north-west side: the stairs show in two upright strips of glass, seen as dark lines in both aerial photographs
    for z0, h in ((-8.4, 10.0), (5.35, 4.5)):
        q = Strip(1.30, h, depth=.12, use="stair"); q.z0 = z0; W.put(q, 3.2, z0)
        with W.on(3.2) as p: p.box(-.78, .78, -.04, 0, z0 + h, z0 + h + .16, PK, skip="B", tint=KT, lod=MID); p.box(-.74, .74, -.04, 0, z0 - .06, z0, PK, skip="B", tint=KT, lod=MID)
    b.note("Emerson Hall: the two strips of glass on the north-west side of the stair tower are placed from two aerial photographs (0.7 m); their bars are copied from the measured strip on the north-east side.")
    # above the low roofs the stucco stands farther out: over the gallery to the south-west, over the tiles to the south-east
    b.walls([(TW0, 4.4), (TW0, TS0), (PX0, TS0)], z1=TL, z0=4.60, mat=ST, tint=WT, closed=False, name="tower over the gallery", collide=False); b.poly([(TW0, 4.4, 4.60), (TX0, 4.4, 4.60), (TX0, TY0, 4.60), (-23.0, TY0, 4.60), (-23.0, TS0, 4.60), (TW0, TS0, 4.60)], ST, tint=WT)
    b.box(TX1 - .1, TE1, PY1, TY1, 7.5, TL, ST, skip="DTL", tint=WT, bevel=0)
    # slate-blue metal box, set back behind a ledge on every side; smooth panels, louvres on its street side
    x0, x1, y0, y1 = -24.05, -13.95, 1.95, TY1 - .35; m = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; t = b.walls(m, z1=15.80, z0=TL, mat=MET, tint=MT, name="tower top", collide=False)
    b.poly([(TW0, TS0, TL), (PX0, TS0, TL), (PX0, TY0, TL), (TE1, TY0, TL), (TE1, TY1, TL), (TW0, TY1, TL)], EDG, tint=40); b.sweep([(PX0, TS0), (TW0, TS0), (TW0, TY1), (TE1, TY1), (TE1, PY1)][::-1], Profile(0, -.05).to(.03, -.05).to(.03, .02).to(-.05, .02), EDG, z=TL, tint=60, lod=FINE)
    b.flat_roof(m, 14.93, "roof_membrane", parapet=.87, wall_mat="roof_membrane", coping=Profile(0, 0).to(.035, 0).to(.035, .09).to(0, .10), coping_mat=EDG, tint=14)
    t[2].put(Panel(2.1, 3.5, "louver", .05, lod2=False), x1 + 18.5, 11.1)
    for f in t:                                                                             # joints of the panels
        with f.on() as p:
            for q in np.linspace(0, f.L, int(round(f.L / 1.55)) + 1)[1:-1]: p.quad((q - .008, -.004, TL + .06), (q + .008, -.004, TL + .06), (q + .008, -.004, 15.7), (q - .008, -.004, 15.7), DK, lod=FINE)
            for z in (12.35, 14.10): p.quad((.02, -.004, z - .008), (f.L - .02, -.004, z - .008), (f.L - .02, -.004, z + .008), (.02, -.004, z + .008), DK, lod=FINE)
    b.shadow_box(TW0 + .1, TE1 - .1, TS0 + .1, TY1 - .1, -14, TL); b.shadow_box(x0, x1, y0, y1, TL, 15.8)
    b.foot_ok(12, "paved apron before the tower's door, old picture emap_2041", x=TX, y=14.5, r=4)
    b.foot_ok(4, "basement windows a little above the lawn, old picture emap_2041", x=NE_(9), y=YB, r=3)
    b.foot_ok(8, "no plinth on the stucco: front with a half-round string over a flush foot (Emory-Emerson-2, -3), north-east front and tower plain down to the lawn (emap_2041)")
    # brick apron before the door: level at the door, then it follows the lawn as it was measured (fixed heights: the ground is cut to it)
    xs, ys = np.linspace(-20.9, -16.9, 4), np.array([TY1 - .02, 15.7, 17.2, 19.2]); Z = np.array([[f0 - .012] * 2 + [*z] for z in ((-13.556, -13.539), (-13.493, -13.472), (-13.429, -13.404), (-13.361, -13.336))]); D = np.stack([np.repeat(xs[:, None], 4, 1), np.repeat(ys[None], 4, 0), Z], -1); b.grid(D, "paver_herring", uv=D[..., :2], lod=MID); [b.collide_quad(D[i + 1, j + 1], D[i, j + 1], D[i, j], D[i + 1, j]) for i in range(3) for j in range(3)]
    return w


def build():
    b = Building("emerson", "Emerson Hall", osm=["way/51295534"], origin=(-188, 70), angle=-55, floors=(FL(-1), FL(0), FL(1), FL(2), FL(3))); b.thrift = "far"
    w = main_block(b); eaves(b, w); front(b, w); gallery(b); penthouse(b); tower(b); rosy(b); return b


RIMS = [('limestone_plain', -190.04, -7.77, -41.06, 12.5), ('paver_herring', -183.21, -13.45, -96.63, 15.4), ('limestone_plain', -185.1, -7.73, -34.0, 2.4)]      # free edges found by tools/buildings/holes.py (material, x, height, z, length): they get a side
if __name__ == "__main__": skirts(build(), RIMS).save(check="--check" in sys.argv)
