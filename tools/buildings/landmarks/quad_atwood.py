"""Atwood Chemistry Center, 1521 Dickey Drive. Emory no. 2040, OSM way/167837145. Concrete laboratory tower and low block of 1974, addition with tiled roof, glass corner and atrium of 2015 (Cooper Carry).

Frame: x runs to the right (north-east) along the entrance front, y into the building (north-west), z = world height; origin (-241, 37).
Roofs from the 2018 lidar. Fronts from eight photographs solved together (poses/atwood.json): 1 to 3 cm on the entrance front, 3 to 8 cm on the glass corner, the wing, the tower's
south-east side and the glass box at the south corner. Everything new stands on a grid of 11 feet (P0), the tower on 22 feet; storeys of 13 feet 6 (H), the same floors as Emerson Hall."""
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
import numpy as np
from kit import *
from quad_atwood_court import seat_wall
import _atwood_parts as parts

ST, BS, PK, WH, BG, SF, TE, MI, CO, CB, GR, DK, MET, LT = "stucco_smooth", "stucco_taupe", "marble_pale_rose", "paint_white", "paint_bluegrey", "paint_charcoal", "spandrel_teal", "spandrel_mint", "concrete_beige", "concrete_beige", "granite_brown", "bronze_dark", "roof_metal", "metal_panel_light"
WT, KT, BT, CT, SOF, GT, OT = 104, 150, 4, 10, 60, 60, 186                               # tints from photographs A, C, G, H (ratio to the stucco or concrete beside): stucco, marble, metal bands, columns, soffits, granite, tower concrete
TOP = Profile(0, 0).to(.012, 0).to(.012, .055).to(0, .06)                                    # flashing on the plain parapets
P0, P1, H = 3.3528, 6.7056, 4.1148
FL = lambda k: -7.756 + H * k                                                               # floors: court, entrance, second, third, roof
XW, XE, YS, YB = -19.357, 8.065, -42.403, -28.19                                            # stucco part: south-west and south-east walls, their ends
AX = lambda k: -17.357 + P0 * k                                                             # window axes of the front, k = 0..7
AY = lambda k: -40.250 + P0 * k                                                             # window axes of the south-west side, k = 0..3
GX0, GX1, GY0, GY1 = 9.295, 18.051, -40.927, -29.563                                        # glass corner
SY, NX = -39.93, 17.30                                                                      # set-back glass of the two slots
WX, WY0, WY1 = 17.975, -27.377, .66                                                         # glass wing on the court
RIM = [(-21.25, -44.38), (21.75, -44.38), (21.75, -26.28), (-21.25, -26.28)]                # outermost line of the eaves
WELL = (-11.54, 12.44, -34.85)                                                              # plant well in the roof
COLS = [(10.792, -42.006), (19.452, -42.006), (19.452, -28.497)]                            # round columns under the eaves
CY, CX, CNE = -42.95, 20.42, -27.40                                                         # canopy: front, north-east side, its end
BX0, BY0, BYN = -26.447, -34.59, -22.97                                                     # glass box at the south corner
PX = (-1.915, 4.104, -1.314, 3.470); PY = -43.067                                           # portal: outer and inner edges, front
FC = -7.81                                                                                  # paving of the court
K = (-6.720, -5.224, -3.543, -2.695, -1.099, .606, 1.500, 3.014, 4.722, 5.607, 7.173, 8.819, 9.702, 11.331)   # bars across the tower's glazing
CLEAR = (0, 3, 6, 9, 12)                                                                    # clear strips begin at these bars


# ================================================================================================ openings
class Glaz(Opening):
    """Storey-high glazing. cols: uprights as x or (x, width); rows: bars across; pale: rows closed with pale glass (0 = at the foot, -1 = at the head); extra: {column: [heights]} further bars."""
    eased = False; slack = .04; paintable = True
    def __init__(self, w, h, cols=(), rows=(), pale=(0, -1), extra=None, edge=(.045, .045), rail=(.05, .05), bar=.075, frame=None, glass="glass_curtain", gone=(), strip=(TE, 10), **k):
        self.strip = strip; self.cols, self.rows, self.pale, self.xb, self.edge, self.rail, self.bar, self.fm, self.glass, self.gone = cols, rows, pale, extra or {}, edge, rail, bar, frame or WH, glass, gone; super().__init__(w, h, **{"depth": .07, "use": "lab", **k})
    def cells(self):
        a, h = self.w / 2, self.h; X = [-a, *[c[0] if isinstance(c, tuple) else c for c in self.cols], a]; Z = [0, *self.rows, h]; n = len(Z) - 1; pale = {q % n for q in self.pale}
        for i, (x0, x1) in enumerate(zip(X, X[1:])):
            for j, (z0, z1) in enumerate(zip(Z, Z[1:])):
                if (i, j) in self.gone: continue
                q = [z0, *[z for z in self.xb.get(i, ()) if z0 < z < z1], z1]
                for r0, r1 in zip(q, q[1:]): yield x0, x1, r0, r1, j in pale
    def fill(self, p, mat):
        a, h, y, m = self.w / 2, self.h, self.depth, self.fm; yb = y + .035; keep, p._tint = p._tint, 122; X = [(-a, 2 * self.edge[0]), *[c if isinstance(c, tuple) else (c, self.bar) for c in self.cols], (a, 2 * self.edge[1])]; n = len(X) - 1; hole = [(X[i][0], X[i + 1][0]) for i, j in self.gone if j == 0]
        for i, (x, w) in enumerate(X):
            if w > .004: p.box(*((x, x + w / 2) if i == 0 else (x - w / 2, x) if i == n else (x - w / 2, x + w / 2)), y - .055, yb, 0, h, m, skip="BTD" + ("L" if i == 0 else "R" if i == n else ""), lod=FINE)
        for z0, z1 in [(0, self.rail[0]), *[(z - .03, z + .03) for z in self.rows], (h - self.rail[1], h)]:
            if z1 - z0 < .01: continue
            R = [(-a, a)] if z0 > .01 or not hole else [(u, v) for u, v in ((-a, hole[0][0]), (hole[-1][1], a)) if v - u > .02]
            for u, v in R: p.box(u, v, y - .035, yb, z0, z1, m, skip="BLR" + ("D" if z0 < .01 else "") + ("T" if z1 > h - .01 else ""), lod=FINE)
        for c, zs in self.xb.items():
            for z in zs: p.box(X[c][0], X[c + 1][0], y - .035, yb, z - .03, z + .03, m, skip="BLR", lod=FINE)
        for x0, x1, z0, z1, pale in self.cells():
            if pale: p.quad((x0, y + .006, z0), (x1, y + .006, z0), (x1, y + .006, z1), (x0, y + .006, z1), self.strip[0], tint=self.strip[1], lod=FINE)
            else: p.panes((x0, x1), (z0, z1), y + .012, self.glass)
            p.quad((x0 + .035, y, z0 + .03), (x1 - .035, y, z0 + .03), (x1 - .035, y, z1 - .03), (x0 + .035, y, z1 - .03), self.strip[0] if pale else self.glass, tint=self.strip[1] if pale else None, lod=(1,))
        p.quad((-a, yb, 0), (a, yb, 0), (a, yb, h), (-a, yb, h), m, lod=(1,)); p.quad((-a, 0, 0), (a, 0, 0), (a, 0, h), (-a, 0, h), self.glass, lod=FAR); self.more(p); p._tint = keep
    def more(self, p): pass
    def _paint_fill(self, p, l, y):
        """As a picture on the closed wall: the glass is nearly flush with it anyhow."""
        a, h = self.w / 2, self.h; q = lambda x0, x1, z0, z1, yy, m, t=None: p.quad((x0, yy, z0), (x1, yy, z0), (x1, yy, z1), (x0, yy, z1), m, tint=t, lod=(min(l, 2),))
        if l > 1:
            q(-a, a, 0, h, y, self.glass); Z = [0, *self.rows, h]; n = len(Z) - 1
            for j in {k % n for k in self.pale}:                                                   # from afar the closed rows of the longest front and of the two upright strips are one piece each; for the others there are no triangles
                if self.w > 20 or Z[j + 1] - Z[j] > 2: q(-a, a, Z[j], Z[j + 1], y - .04, *self.strip)
            return
        q(-a, a, 0, h, y + .02, self.fm, 122); [q(x0 + .035, x1 - .035, z0 + .03, z1 - .03, y, self.strip[0] if pale else self.glass, self.strip[1] if pale else None) for x0, x1, z0, z1, pale in self.cells()]


def leaf(p, x0, x1, z0, z1, y, mat=WH, mid=None, stile=.11, foot=.25, pull=None, g="glass_window"):
    """One glazed door leaf between x0 and x1; mid: height of a rail; pull: side (-1, 1) of a long upright handle."""
    yb = y + .045; p.frame(x0 + .004, x1 - .004, z0 + .01, z1 - .004, (stile, stile, foot, stile), y - .012, yb, mat, lod=FINE); zs = [z0 + foot + .01, z1 - stile - .004]; Z = [zs[0], *([mid - .04, mid + .04] if mid else []), zs[1]]
    if mid: p.mbar(x0 + stile, mid, x1 - stile, mid, .08, y - .010, yb, mat)
    p.quad((x0 - .03, yb + .004, z0), (x1 + .03, yb + .004, z0), (x1 + .03, yb + .004, z1 + .02), (x0 - .03, yb + .004, z1 + .02), DK, lod=MID)      # nobody looks past the leaf
    for a, c in zip(Z[::2], Z[1::2]): p.panes((x0 + stile, x1 - stile), (a, c), y + .02, g)
    p.quad((x0 + .02, y - .004, z0 + .02), (x1 - .02, y - .004, z0 + .02), (x1 - .02, y - .004, z1 - .02), (x0 + .02, y - .004, z1 - .02), mat, lod=(1,)); p.quad((x0 + stile, y - .012, zs[0]), (x1 - stile, y - .012, zs[0]), (x1 - stile, y - .012, zs[1]), (x0 + stile, y - .012, zs[1]), g, lod=(1,))
    if pull:
        x = x1 - .055 if pull > 0 else x0 + .055; p.pipe([(x, y - .075, z0 + .75), (x, y - .075, z0 + 1.45)], .014, "aluminium", n=(8, 0, 0), lod=FINE)
        for z in (.85, 1.35): p.pipe([(x, y - .012, z0 + z), (x, y - .075, z0 + z)], .009, "aluminium", n=(6, 0, 0), caps=False, lod=FINE)


class Punch(Opening):
    """White window of four panes. The stucco round it lies one step back, a flat lintel and a slim sill of pink marble hold it. top, mid, foot: edges and transom of the white frame above the opening's foot."""
    eased = False; paintable = True
    def __init__(self, h=2.16, mid=1.092, **k): self.mid = mid; super().__init__(1.549, h, **{"depth": .045, "use": "office", "extra": self.trim, **k})
    def trim(self, p):
        h = self.h
        for a, z0, z1, d in ((.889, h, h + .165, .042), (.817, -.093, 0, .058)): p.box(-a, a, -d, 0, z0, z1, PK, skip="B", tint=KT, lod=FINE, fall=.0 if z0 > 0 else .012); p.quad((-a, -d, z0), (a, -d, z0), (a, -d, z1), (-a, -d, z1), PK, tint=KT, lod=(1,))
        p.quad((-.7745, 0, h - .007), (-.7745, .045, h - .007), (.7745, .045, h - .007), (.7745, 0, h - .007), PK, tint=KT, lod=FINE); p.quad((-.7745, 0, .008), (.7745, 0, .008), (.7745, .15, .055), (-.7745, .15, .055), PK, tint=KT, lod=FINE)
    def fill(self, p, mat):
        h, s, y0, y, a, b_ = self.h, .547, .045, .153, .547, .7745; z0, z1, zm = .069, h - .042, self.mid; g, yb = "glass_window", y + .055; keep = p._tint
        for x0, x1 in ((-b_, -a), (a, b_)): p.quad((x0, y0, 0), (x1, y0, 0), (x1, y0, h), (x0, y0, h), mat, lod=MID)
        p.quad((-a, y0, z1), (a, y0, z1), (a, y0, h), (-a, y0, h), mat, lod=FINE); p.quad((-a, y0, 0), (-a, y, 0), (-a, y, z1), (-a, y0, z1), mat, lod=FINE); p.quad((a, y, 0), (a, y0, 0), (a, y0, z1), (a, y, z1), mat, lod=FINE); p.quad((-a, y0, z1), (-a, y, z1), (a, y, z1), (a, y0, z1), mat, lod=FINE)
        p._tint = 124; p.frame(-a, a, 0, z1, (.04, .04, z0 + .03, .04), y, yb, WH, lod=FINE); p.frame(-a + .04, a - .04, z0 + .03, z1 - .04, .03, y + .014, yb, WH, lod=FINE); p.mbar(0, z0 + .03, 0, z1 - .04, .085, y + .004, yb, WH); p.mbar(-a + .07, zm, a - .07, zm, .055, y + .008, yb, WH)
        q = a - .07; p.panes((-q, 0, q), (z0 + .06, zm, z1 - .07), yb - .008, g)
        for x0, x1 in ((-q, -.042), (.042, q)):
            for r0, r1 in ((z0 + .06, zm - .03), (zm + .03, z1 - .07)): p.quad((x0, y, r0), (x1, y, r0), (x1, y, r1), (x0, y, r1), g, lod=(1,))
        p.quad((-b_, y + .05, 0), (b_, y + .05, 0), (b_, y + .05, h), (-b_, y + .05, h), WH, lod=(1,)); p.quad((-a, 0, z0), (a, 0, z0), (a, 0, z1), (-a, 0, z1), g, lod=FAR); p._tint = keep
        p.quad((-b_, y0, 0), (b_, y0, 0), (b_, y0, h), (-b_, y0, h), mat, lod=FAR)               # from far away: stucco behind the narrower glass, no hole beside it
    def _paint_fill(self, p, l, y):
        h, a = self.h, .547; z0, z1, zm = .069, h - .042, self.mid; c = a - .07; q = lambda x0, x1, u0, u1, yy, m, t=None: p.quad((x0, yy, u0), (x1, yy, u0), (x1, yy, u1), (x0, yy, u1), m, tint=t, lod=(min(l, 2),))
        if l > 1: q(-a, a, z0, z1, y, "glass_window"); return
        q(-.889, .889, h, h + .165, y, PK, KT); q(-.817, .817, -.093, 0, y, PK, KT); q(-a, a, 0, z1, y + .02, WH, 124); [q(x0, x1, r0, r1, y, "glass_window") for x0, x1 in ((-c, -.042), (.042, c)) for r0, r1 in ((z0 + .06, zm - .03), (zm + .03, z1 - .07))]


WU, WG, WB = Punch(), Punch(2.843, 1.80, use="classroom"), Punch(2.125, 1.13, use="lab", lod2=False)      # upper storeys, tall ones beside the entrance, basement


def line(p, x0, x1, z, y=-.005, h=.006, mat=DK, tint=None): p.quad((x0, y, z - h), (x1, y, z - h), (x1, y, z + h), (x0, y, z + h), mat, tint=tint, lod=FINE)
def rise(p, x, z0, z1, y=-.0055, w=.006, mat=DK, tint=None): p.quad((x - w, y, z0), (x + w, y, z0), (x + w, y, z1), (x - w, y, z1), mat, tint=tint, lod=FINE)


# ================================================================================================ stucco part
def joints(f, zs, us, spans, cut=()):
    """Fine pale joints: level ones at zs, short upright ones below the window jambs (us) within spans."""
    with f.on() as p:
        for z in zs:
            e = [.01] + [q for a, c, z0, z1 in cut if z0 < z < z1 for q in (a, c)] + [f.L - .01]
            for a, c in zip(e[::2], e[1::2]): line(p, a, c, z, mat=ST, tint=192 if z != 4.365 else 14)
        for u in us:
            for z0, z1 in spans: rise(p, u, z0, z1, mat=ST, tint=192)


def stucco(b):
    w = b.walls([(XW, YB), (XW, YS), (XE, YS), (XE, SY + .02)], z1=9.32, mat=ST, tint=WT, closed=False, below=.7, name="stucco", thrift=True); W, F, R = w; u = lambda x: x - XW; v = lambda y: YB - y
    w.zone(-16, -3.59, BS, 128); ax = [u(AX(k)) for k in range(8)]; ay = [v(AY(k)) for k in range(4)]
    F.grid(WU, (5.755, 1.646), ax); W.grid(WU, (5.755, 1.646), ay)
    for k in (0, 1, 2, 3, 4, 7): F.put(WG, ax[k], -3.114)
    for k in range(4): W.put(WG, ay[k], -3.114) if k < 2 else None
    for k in (0, 1): W.put(WB, ay[k], -6.588)
    zs = (8.09, 5.675, 5.01, 4.365, 3.965, 1.565, .93, -.095, -1.01, -2.05); spans = ((3.99, 5.65), (.82, 1.55)); cut = [(u(PX[0]), u(PX[1]), -9, 1.46)]
    joints(F, zs, [a + s * .7745 for a in ax for s in (-1, 1)], spans, cut); joints(W, zs, [a + s * .7745 for a in ay for s in (-1, 1)], spans); joints(R, zs[:6], [], ())
    # drip course over the basement
    w.band(-3.60, Profile(0, 0).to(.055, 0).to(.055, .035).to(0, .15), ST, sides=[0, 1], tint=WT, gaps=[(1, u(PX[0]) - .3, F.L)], tol=(0, .02, .2), min_out=(0, 0, .3))
    portal(b, F, u); j = b.walls([(-18.75, YB), (XW, YB)], z1=9.32, z0=.3, mat=ST, tint=WT, closed=False, name="jamb at the link", shadow=False)
    # slanted downspouts from the soffit, one more straight down to the ground at the corner
    for x, foot in ((-18.77, -7.7), (AX(3) + P0 / 2, None), (7.05, None)):
        g = b.ground(x, YS - .3) if foot is None else foot
        with F.on(u(x)) as q, q.at(tint=190) as p:
            p.pipe([(0, -1.62, 9.26), (0, -1.55, 9.02), (0, -.13, 7.02), (0, -.11, 6.94), (0, -.11, g - .1)], .055, "paint_grey", n=(8, 0, 0), caps=False); p.box(-.05, .05, -.16, -.06, g, 7.0, "paint_grey", skip="BTD", bevel=0, lod=(1,)); 
            for z in (6.6, 4.4, 2.2, -1.2, -3.0): p.box(-.07, .07, -.17, 0, z, z + .05, "paint_grey", skip="B", lod=FINE, bevel=0) if z > g + .3 else None
    return w


def portal(b, F, u):
    """Entrance on Dowman Drive: frame of pink marble slabs before the wall, white glazing with a double door 1.4 m behind it, two brick steps."""
    MB, MT = "marble_rose", 190; x0, x1, i0, i1 = PX; zu, zt, zd, d = .449, 1.457, -3.413, YS - PY; c = (i0 + i1) / 2; yg = -41.675 - YS
    n = F.recess(Void(i1 - i0, zu - zd + .06, depth=yg - .07, reveal=MB), u(c), zd - .06, mat=WH)
    X = [-1.254, .102, 2.029, 3.394]; m = (X[0] + X[-1]) / 2; w = X[-1] - X[0] + .12

    class Screen(Glaz):
        def more(s, p):
            a, e = X[1] - m + .045, X[2] - m - .045; k = (a + e) / 2; t = -.924 - zd; y = s.depth
            for q0, q1, side in ((a, k, 1), (k, e, -1)): leaf(p, q0, q1, 0, t - .04, y, mid=.92, pull=side)
            for q, ln in ((.362, (("S", .165, -.895, -.805), ("ANFORD", .125, -.780, -.060), ("S.", .165, .025, .150), ("A", .165, .240, .372), ("TWOOD", .125, .388, .895))), (.168, (("C", .165, -.844, -.726), ("HEMISTRY", .125, -.700, .050), ("C", .165, .132, .250), ("ENTER", .125, .276, .844)))):
                for s_, h_, q0, q1 in ln: p.letters(s_, h_, WH, x=k + (q0 + q1) / 2, z=t + q, width=q1 - q0, y=y - .004)       # places and sizes from tour_9920
            p.mark("door", k, 0, 0, w=e - a, button=True, reader=True, glass=True, h=t)
    zg = .03; scr = Screen(w, zg - zd, cols=[(X[1] - m, .09), (X[2] - m, .09)], rows=(-.924 - zd, -.285 - zd), pale=(), extra={0: [-2.514 - zd], 2: [-2.514 - zd]}, gone=((1, 0),), depth=.04, use="lobby"); n.put(scr, n.L / 2 + m - c, zd); n.zone(zg, 9, MB, MT)
    # the middle stage closes the stucco wall (thrift), too: there the glazing, the two leaves of the door and the marble over them are pictures on it, and nothing is drawn behind it
    n.run.levels = (0, 2)
    o = n.ops[-1]; o = {q: o[q] for q in ("room", "use", "floor")}
    with F.on(u(m), zd) as p, p.at(**o) as p:
        p.put(scr.painted(ST, WT, 1), **o, lod=(1,), col=False, marks=False); a, e = X[1] - m + .045, X[2] - m - .045; k = (a + e) / 2
        for q0, q1 in ((a, k), (k, e)): p.quad((q0 + .11, -.07, .27), (q1 - .11, -.07, .27), (q1 - .11, -.07, -1.08 - zd), (q0 + .11, -.07, -1.08 - zd), "glass_window", lod=(1,))
        p.quad((i0 - m, -.05, zg - zd), (i1 - m, -.05, zg - zd), (i1 - m, -.05, zu - zd), (i0 - m, -.05, zu - zd), MB, tint=MT, lod=(1,))
    with F.on(u(0), 0) as p:
        for a, e in ((x0, i0), (i1, x1)): p.box(a, e, -d, 0, -4.6, zu, MB, skip="BTD", tint=MT)
        p.box(x0, x1, -d, 0, zu, zt, MB, skip="B", tint=MT); y = -d - .005
        for z in (zu, -.93, -2.31): line(p, x0, i0, z, y); line(p, i1, x1, z, y)
        for x in np.linspace(i0, i1, 4): rise(p, x, zu, zt, y)
        # ceiling lights of the porch
        for x in (c - 1.2, c + 1.2): p.mark("light", x, -.1, zu - .05, light="spot")
        p.collide_box(x0, i0, -d, 0, -4.6, zu); p.collide_box(i1, x1, -d, 0, -4.6, zu)
    # floor of the porch and two broad brick steps with stone nosings
    g = -3.72; yf = PY - .35
    b.poly([(i0, yf, zd), (i1, yf, zd), (i1, -41.745, zd), (i0, -41.745, zd)], "paver_herring"); b.box(i0, i1, yf - .10, yf + .22, zd - .155, zd + .004, "limestone_plain", skip="B", lod=MID); b.box(x0 - .2, x1 + .2, yf - .50, yf - .10, -4.6, zd - .155, "paver_herring", skip="D", lod=MID); b.box(x0 - .22, x1 + .22, yf - .52, yf - .36, zd - .22, zd - .151, "limestone_plain", skip="BD", lod=MID)
    b.collide_quad((i0, yf - .1, zd), (i1, yf - .1, zd), (i1, -41.7, zd), (i0, -41.7, zd)); b.collide_quad((x0 - .2, yf - 1.05, g - .02), (x1 + .2, yf - 1.05, g - .02), (x1 + .2, yf - .1, zd), (x0 - .2, yf - .1, zd))


# ================================================================================================ glass corner, slots, wing
S3, S2, S1 = (5.120, 8.55, (5.682, 7.969), 7.206), (.985, 4.50, (1.571, 3.867), 3.083), (-3.075, .33, (-2.486, -.209), -.985)      # storeys: foot, head, two bars across, third one in the broad panes


def storey(f, s, us, uprights, broad, w0, w1, **k):
    """One storey of glass on facade f between w0 and w1. us -> facade coordinates; uprights: [(coordinate, width)]; broad: columns with a third bar."""
    z0, z1, rows, t = s; a, c = sorted((us(w0), us(w1))); m = (a + c) / 2; cols = sorted((us(x) - m, q) for x, q in uprights); f.put(Glaz(c - a - .01, z1 - z0, cols=cols, rows=[z - z0 for z in rows], extra={i: [t - z0] for i in broad}, **k), m, z0)


def courses(w, z, sides, gaps=(), ends=None, d=.24):
    """Metal courses between two storeys, z = foot of the upper glass: cream head of the lower window, dark slot, proud course, flush course, white sill."""
    k = dict(sides=sides, gaps=gaps, tol=(0, .03, .3), across=True)
    w.band(z - .575, Profile(0, 0).to(d, 0).to(d, .345).to(.02, .345).to(.02, .49), BG, tint=BT, min_out=(0, 0, .3), **k); w.band(z - .085, Profile(0, 0).to(.07, 0).to(.07, .11).to(0, .11), WH, tint=122, min_out=(0, 0, .3), **k); w.band(z - .675, Profile(0, 0).to(.03, 0).to(.03, .085).to(0, .085), "paint_cream", tint=120, min_out=(0, .05, .3), **k)


def seams(f, us, z0, z1, d):
    with f.on() as p:
        for u in us: rise(p, u, z0, z1, -d - .005, .005)


def post(b, x, y, ix, iy, z0, z1, mat, **k):
    """Corner post just behind two wall planes that meet at (x, y): nobody looks past the frames of the glass into the house. ix, iy point inward."""
    x0, x1 = sorted((x + ix * .004, x + ix * .07)); y0, y1 = sorted((y + iy * .004, y + iy * .07)); b.box(x0, x1, y0, y1, z0, z1, mat, skip="TD" + ("R" if ix > 0 else "L") + ("B" if iy > 0 else "F"), lod=MID, **k)


def corner(b):
    path = [(XE, SY), (GX0, SY), (GX0, GY0), (GX1, GY0), (GX1, GY1), (NX, GY1), (NX, WY0), (WX, WY0)]
    w = b.walls(path, z1=9.32, z0=-4.2, mat=BG, tint=BT, closed=False, name="glass corner", thrift=True, shadow=False); A, B, F, N, C, D, E = w
    fx, ny = lambda x: x - GX0, lambda y: y - GY0
    U = [(10.200, .07), (11.411, .09), (13.553, .07), (14.764, .09), (16.906, .07)]; V = [(-39.719, .07), (-37.482, .09), (-36.366, .07), (-34.129, .09), (-33.013, .07), (-30.777, .09)]
    for i, s in enumerate((S3, S2, S1)):
        use = ("lab", "lab", "lobby")[i]
        storey(F, s, fx, U, (2, 4), GX0 + .02, GX1 - .02, edge=(.05, .001), use=use); storey(N, s, ny, V, (1, 3, 5), GY0 + .02, GY1 - .02, edge=(.001, .05), use=use)
        storey(A, s, lambda x: x - XE, [], (), XE + .02, GX0 - .02, use=use); storey(D, s, lambda y: y - GY1, [], (), GY1 + .02, WY0 - .02, use=use)
        for f in (B, C, E): storey(f, s, lambda q: q, [], (), .02, f.L - .02, use=use, lod2=False)
    # black strips at the glass corner itself
    for x, y, ix, iy in ((GX0, GY0, 1, 1), (GX1, GY0, -1, 1), (GX1, GY1, -1, -1)): post(b, x, y, ix, iy, -4.1, 9.3, DK)
    for f, u in ((F, F.L - .03), (N, .03)):
        with f.on(u) as p:
            for s in (S3, S2, S1): p.box(-.03, .03, -.009, .03, s[0], s[1], DK, skip="BTD" + ("R" if f is F else "L"), lod=MID)
    for z in (S3[0], S2[0], S1[0]): courses(w, z, [0, 1, 2, 3, 4, 5, 6]) if z > 0 else None
    # white cap over the third storey, two friezes under the soffit
    w.band(8.55, Profile(0, 0).to(.13, .0).to(.13, .115).to(0, .115), WH, tint=122, tol=(0, .03, .3), min_out=(0, 0, .3), across=True); w.band(8.668, Profile(0, 0).to(.25, 0).to(.25, .262).to(.09, .262).to(.09, .66), SF, tint=0, tol=(0, .03, .3), min_out=(0, 0, .3))
    seams(F, [fx(x) for x, _ in U], 4.55, 4.88, .24); seams(N, [ny(y) for y, _ in V], 4.55, 4.88, .24); seams(F, [fx(x) for x, _ in U[2:]], 8.67, 8.93, .25); seams(N, [ny(y) for y, _ in V], 8.67, 8.93, .25)
    # polished granite under the glass: a ledge that carries the round columns
    x0, x1, y0, y1, zt = XE + .02, 20.75, -43.10, -27.47, -3.28
    g = b.walls([(x0, YS + .1), (x0, y0), (x1, y0), (x1, y1), (15.5, y1)], z1=zt, mat=GR, tint=GT, closed=False, below=.6, name="granite base"); b.poly([(x0, y0, zt), (x1, y0, zt), (x1, y1, zt), (x0, y1, zt)], GR, tint=GT)
    for f in g[1:4]:
        with f.on() as p:
            for z in (-3.42, -4.37, -5.18): line(p, .01, f.L - .01, z, h=.004, mat="limestone_plain", tint=60)
            for i in range(1, int(f.L / 1.676)): rise(p, f.L - i * 1.676 if f is g[1] else i * 1.676, -7.6, -3.42, w=.004, mat="limestone_plain", tint=60)
    b.collide_quad((x0, y0, zt), (x1, y0, zt), (x1, y1, zt), (x0, y1, zt))
    # round columns: thick up to the friezes, slimmer above, seam, joint, dark ring
    for x, y in COLS:
        with b.at(x, y, 0, tint=CT) as p:
            for z0, z1, r, n1 in ((zt, .30, .33, 0), (.78, 8.03, .33, 0), (8.03, 9.19, .235, 8)): p.revolve(Profile(r, z0).to(r, z1), BG, n=(28, n1, 0), caps=False, lod=MID if n1 else FINE)
            p.revolve(Profile(.32, zt).to(.32, 8.03), BG, n=(0, 8, 4), caps=False, lod=COARSE); p.revolve(Profile(.33, 8.03).to(.235, 8.03), BG, n=(28, 0, 0), caps=False, lod=FINE); p.revolve(Profile(.26, 9.19).to(.26, 9.24), DK, n=(20, 0, 0), caps=False, lod=FINE)
            for z in (4.56, .42 - 2.4): p.revolve(Profile(.332, z).to(.332, z + .010), DK, n=(28, 0, 0), caps=False, lod=FINE)
            t = np.radians(-60 if y < -40 else 20); q = lambda e, z, r=.332: (r * np.cos(t + e), r * np.sin(t + e), z); p.quad(q(-.010, zt), q(.010, zt), q(.010, .30), q(-.010, .30), DK, lod=FINE); p.quad(q(-.010, .78), q(.010, .78), q(.010, 8.03), q(-.010, 8.03), DK, lod=FINE); p.collide_box(-.3, .3, -.3, .3, zt, 0)
    return w


def wing(b):
    """Glass wing on the court: three storeys over an arcade with round columns and a glazed vestibule."""
    w = b.walls([(WX, WY0), (WX, WY1), (13.9, WY1)], z1=8.98, z0=-3.70, mat=BG, tint=BT, closed=False, name="wing", shadow=False); F, B = w; v = lambda y: y - WY0
    Y = [(WY0 + P0 * i + e, q) for i in range(9) for e, q in ((0, .13), (1.2, .08)) if 0 < i * P0 + e < WY1 - WY0 - .1]; n = len(Y)
    for i, s in enumerate((S3, S2, S1)): storey(F, s, v, Y, [2 * j + 1 for j in range(8)], WY0 + .03, WY1 - .03, use=("lab", "office", "lab")[i], edge=(.065, .05), strip=(TE, 180))
    for z in (S3[0], S2[0], S1[0]): courses(w, z, [0])
    w.band(8.55, Profile(0, 0).to(.13, 0).to(.13, .10).to(0, .10), WH, tint=122, sides=[0], tol=(0, .03, .3), min_out=(0, 0, .3), across=True); w.band(8.62, Profile(0, 0).to(.252, 0).to(.252, .33).to(-.1, .345), BG, tint=BT, tol=(0, .03, .3), min_out=(0, 0, .3), across=True)
    for z0, z1, d in ((4.55, 4.88, .24), (.42, .75, .24), (-3.64, -3.31, .24), (8.63, 8.94, .252)): seams(F, [v(y) for y, _ in Y], z0, z1, d)
    # third course over the arcade, soffit
    b.box(15.2, 17.69, WY0, WY1, -4.45, -3.70, BG, skip="TLD", tint=BT, bevel=0); b.poly([(15.2, WY0, -4.45), (15.2, WY1, -4.45), (17.69, WY1, -4.45), (17.69, WY0, -4.45)], BG, tint=60); b.poly([(17.60, WY0, -3.65), (17.60, WY1, -3.65), (17.98, WY1, -3.65), (17.98, WY0, -3.65)], BG, tint=0, lod=MID)
    # glass behind the columns and south of the vestibule
    zf = FC; YG = [(-17.32, .07), (-16.12, .13), (-13.97, .07), (-12.77, .13), (-10.61, .07), (-9.41, .13), (-7.26, .07), (-6.06, .13), (-3.91, .07), (-2.71, .13)]; VS, VN = -24.15, -19.52
    a = b.walls([(15.65, WY0 - .1), (15.65, VS)], z1=-4.40, z0=-8.6, mat=WH, tint=122, closed=False, name="arcade south", shadow=False)[0]; c = b.walls([(15.65, VN), (15.65, WY1)], z1=-4.40, z0=-8.6, mat=WH, tint=122, closed=False, name="arcade", shadow=False)[0]
    r = dict(rows=(-6.79 - zf - .02, -5.17 - zf - .02), pale=(), use="lobby", rail=(.07, .06)); h = -4.46 - zf - .02
    c.put(Glaz(-.555 - VN - .04, h, cols=[(y - (VN - .555) / 2, q) for y, q in YG], **r), (-.555 - VN) / 2, zf + .02); a.put(Glaz(a.L - .06, h, cols=[(-.35, .08)], **r), a.L / 2, zf + .02)
    b.box(15.62, 17.9, -.50, WY1, -8.6, -4.45, CO, skip="DL", lod=MID, bevel=0, collide=True)
    # niche between the wing and the tower: plain concrete below the wing's end and the lift shaft; the paving of the court runs on into it (no photograph shows it)
    b.walls([(15.64, WY1 - .004), (13.85, WY1 - .004)], z1=-3.69, z0=-8.6, mat=CO, tint=OT, closed=False, name="niche, wing", shadow=False); b.walls([(13.85, WY1 - .1), (13.85, 3.61)], z1=4.05, z0=-8.6, mat=CO, tint=OT, closed=False, name="niche, lift", shadow=False)
    q = [(13.85, WY1 - .02), (18.35, WY1 - .02), (18.35, 3.76), (17.58, 3.76), (17.58, 3.09), (14.86, 3.09), (14.86, 3.61), (13.85, 3.61)]; b.poly([(x, y, zf) for x, y in q], "slate_paving", lod=MID); b.collide_quad((13.85, WY1 - .02, zf), (18.35, WY1 - .02, zf), (18.35, 3.76, zf), (13.85, 3.76, zf)); b.box(13.85, 18.35, WY1, 3.76, -9.9, zf - .001, "slate_paving", skip="FBTDL", lod=MID, bevel=0)
    # paving of the arcade, meets the court
    b.poly([(15.65, WY0, zf), (18.35, WY0, zf), (18.35, WY1, zf), (15.65, WY1, zf)], "slate_paving", lod=MID); b.collide_quad((15.65, WY0, zf), (18.35, WY0, zf), (18.35, WY1, zf), (15.65, WY1, zf)); b.box(15.65, 18.35, WY0, WY1, -8.6, zf - .001, "slate_paving", skip="TBDL", lod=FINE, bevel=0)
    for j in range(6):
        with b.at(17.45, -16.78 + P0 * j, 0, tint=CT) as p:
            p.revolve(Profile(.26, zf).to(.26, -4.50), BG, n=(24, 8, 3), caps=False); p.revolve(Profile(.235, -4.50).to(.235, -4.45), DK, n=(16, 0, 0), caps=False, lod=FINE); t = .5; q = lambda e, z: (.262 * np.cos(t + e), .262 * np.sin(t + e), z); p.quad(q(-.012, zf), q(.012, zf), q(.012, -4.5), q(-.012, -4.5), DK, lod=FINE); p.collide_box(-.24, .24, -.24, .24, zf, zf + 3)
            p.mark("light", -.9, P0 / 2, -4.5, light="spot")
    vestibule(b, VS, VN, zf)
    return w


def vestibule(b, y0, y1, zf):
    x = 18.0; w = b.walls([(15.65, y0), (x, y0), (x, y1), (15.65, y1)], z1=-4.10, z0=-8.6, mat=WH, tint=122, closed=False, name="vestibule", shadow=False); S, F, N = w; h = -4.37 - zf - .01; m = (y0 + y1) / 2
    for y, i in ((y0, 1), (y1, -1)): post(b, x, y, -1, i, zf, -4.12, WH, tint=122)
    for f in (S, N): f.put(Glaz(f.L - .05, h, cols=[(0, .07)], rows=(-6.63 - zf, -5.19 - zf), pale=(), use="lobby", rail=(.09, .06)), f.L / 2, zf + .01)

    class Doors(Glaz):
        def more(s, p):
            u = lambda y: y - m; Y = (-23.15, -22.45, -21.86, -21.25, -20.50); t = -5.45 - zf; y = s.depth; p.box(u(Y[0]) - .04, u(Y[-1]) + .04, y - .06, y + .03, t, -5.13 - zf, WH, skip="BLR", lod=FINE); p.box(-.16, .16, y - .13, y - .06, t + .03, t + .12, "bronze_dark", skip="B", lod=FINE)
            for i, (a, c) in enumerate(zip(Y, Y[1:])): leaf(p, u(a), u(c), 0, t, y + (.0 if i in (1, 2) else .03), mid=-6.635 - zf, stile=.07, foot=.29)
            p.mark("door", u((Y[1] + Y[3]) / 2), 0, 0, w=2.6, button=False, reader=True, glass=True, h=t)
    F.put(Doors(F.L - .05, h, cols=[(-23.22 - m, .10), (-20.41 - m, .10)], rows=(-5.19 - zf,), extra={0: [-6.79 - zf], 2: [-6.79 - zf]}, pale=(), gone=((1, 0),), use="lobby", rail=(.09, .06)), F.L / 2, zf + .01)
    b.sweep([(15.65, y0 - .3), (x + .31, y0 - .3), (x + .31, y1 + .3), (15.65, y1 + .3)], Profile(-.4, -4.36).to(0, -4.36).to(0, -4.23).to(.0, -4.225).to(0, -4.09).to(-.35, -4.07), BG, tint=BT, caps=False, tol=(0, .03, .3), min_out=(0, 0, .5))
    b.poly([(15.65, y0, zf + .004), (x + .5, y0, zf + .004), (x + .5, y1, zf + .004), (15.65, y1, zf + .004)], "slate_paving", tint=150, lod=FINE)


# ================================================================================================ canopy band, eaves, tiled roof
def canopy(b):
    zt, zj, zb = .78, .59, .40; prof = lambda z: Profile(-.55, z).to(0, z).to(0, zj - .012).to(-.012, zj - .012).to(-.012, zj + .004).to(0, zj + .004).to(0, zt).to(-.55, zt + .02); k = dict(mat=BG, tint=BT, tol=(0, .03, .2), min_out=(0, 0, .3))
    x = XW - .547; b.sweep([(BX0 - .70, BYN), (BX0 - .70, -35.45), (x, -35.45), (x, CY), (PX[0], CY)], prof(zb), caps=True, **k); b.sweep([(PX[1], CY), (8.03, CY)], prof(zb), **k)
    b.sweep([(8.03, CY), (CX, CY), (CX, CNE), (WX, CNE)], prof(.46), **k)
    # the deep roof round the glass corner: set-back third course, dark gap, soffit with coffers under glass, metal on top
    e = .07; q = [(8.03, YS), (8.03, CY + e), (CX - e, CY + e), (CX - e, CNE - e), (WX, CNE - e)]; b.sweep(q, Profile(0, .30).to(0, .44).to(-.05, .44).to(-.05, .47), SF, tint=SOF, tol=(0, .05, .3), min_out=(0, .2, .5))
    H_ = [(8.6, 10.3, -42.4, -41.4), (11.55, 17.5, -42.4, -41.4), (18.42, 20.0, -40.5, -37.48), (18.42, 20.0, -37.1, -34.13), (18.42, 20.0, -33.75, -30.78)]
    ring = [(8.03, SY), (8.03, CY + e), (CX - e, CY + e), (CX - e, CNE - e), (GX1 - .05, CNE - e), (GX1 - .05, GY0 - .02), (GX0, GY0 - .02), (GX0, SY)]
    dn = lambda R, z: [(x, y, z) for x, y in R][::-1]; up = lambda R, z: [(x, y, z) for x, y in R]
    b.poly(dn(ring, .30), SF, holes=[[(x0, y0, .30), (x1, y0, .30), (x1, y1, .30), (x0, y1, .30)] for x0, x1, y0, y1 in H_], tint=SOF, lod=FINE); b.poly(dn(ring, .48), SF, tint=SOF, lod=(1,)); b.poly(up(ring, .785), MET, holes=[[(x0, y1, .785), (x1, y1, .785), (x1, y0, .785), (x0, y0, .785)] for x0, x1, y0, y1 in H_], tint=150, lod=FINE); b.poly(up(ring, .785), MET, tint=150, lod=COARSE)
    for x0, x1, y0, y1 in H_:
        for A, B in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            b.quad((*B, .30), (*A, .30), (*A, .76), (*B, .76), "glass_frosted", lod=FINE); L = np.hypot(B[0] - A[0], B[1] - A[1]); n = max(1, round(L / 1.6)); t = np.array(B) - A; o = np.array([-t[1], t[0]]) / L * .004
            for i in range(1, n): c = np.array(A) + t * i / n + o; s = t / L * .012; b.quad((*(c + s), .30), (*(c - s), .30), (*(c - s), .76), (*(c + s), .76), DK, lod=FINE)
        b.quad((x0, y1, .75), (x1, y1, .75), (x1, y0, .75), (x0, y0, .75), "glass_frosted", lod=FINE); b.quad((x0, y0, .76), (x1, y0, .76), (x1, y1, .76), (x0, y1, .76), "glass_frosted", lod=FINE)
    for x, y in [(x, CY + .02 - .023) for x in (*np.arange(-17.32, -2.2, 1.6764), 5.2, 6.88, 8.03, 10.2, 11.411, 13.553, 14.764, 16.906, 18.6)]: b.quad((x - .005, y, .41 if x < 8 else .47), (x + .005, y, .41 if x < 8 else .47), (x + .005, y, .775), (x - .005, y, .775), DK, lod=FINE)
    for y in (-41.2, -39.719, -37.482, -36.366, -34.129, -33.013, -30.777, -29.1): b.quad((CX + .003, y - .005, .47), (CX + .003, y + .005, .47), (CX + .003, y + .005, .775), (CX + .003, y - .005, .775), DK, lod=FINE)
    for y in np.arange(-41.6, -36, 1.6764): b.quad((XW - .550, y + .005, .41), (XW - .550, y - .005, .41), (XW - .550, y - .005, .775), (XW - .550, y + .005, .775), DK, lod=FINE)


def eaves(b, w):
    x0, x1, y0, y1 = RIM[0][0], RIM[1][0], RIM[0][1], RIM[2][1]; e = .42; pt = np.degrees(np.arctan(.415)); a, c, wy = WELL
    ring = [(x0 + e, y0 + e), (x1 - e, y0 + e), (x1 - e, y1 - e), (x0 + e, y1 - e)]; r = b.roof(ring, z=9.70, pitch=pt, mat="roof_tile", tint=22, holes=[[(a, wy), (c, wy), (c, y1 + 1), (a, y1 + 1)]], name="tiles")
    path = [(a, y1), (x0, y1), (x0, y0), (x1, y0), (x1, y1), (c, y1)]      # open towards the plant well
    b.sweep(path, Profile(-1.02, 9.15).to(-1.02, 9.265).to(-.06, 9.267).to(0, 9.46), SF, tint=20, tol=(0, .03, .2), min_out=(0, 0, 0)); b.sweep(path, Profile(0, 9.46).to(-.42, 9.785).to(-.46, 9.72), BG, tint=BT, tol=(0, .03, .2), min_out=(0, 0, 0))
    # soffit nearer to the wall, a little higher towards it
    z = lambda d: 9.21 + .05 * d; S = lambda P: b.poly([(x, y, z(q)) for x, y, q in P][::-1], SF, tint=SOF); i, j = 1.02, 1.43
    S([(x0 + i, y0 + i, 0), (8.1, y0 + i, 0), (8.1, y0 + j, j - i), (x0 + j, y0 + j, j - i)]); S([(x0 + i, y0 + i, 0), (x0 + j, y0 + j, j - i), (x0 + j, y1 - i, j - i), (x0 + i, y1 - i, 0)])
    gx, gy = GX1 + .31, GY0 - .31; S([(8.1, y0 + i, 0), (x1 - i, y0 + i, 0), (gx, gy, 2.1), (8.1, gy, 2.1)]); S([(x1 - i, y0 + i, 0), (x1 - i, y1 - i, 0), (gx, y1 - i, 2.1), (gx, gy, 2.1)]); S([(XE - .2, gy, 2.1), (GX0 + .3, gy, 2.1), (GX0 + .3, SY - .1, 2.1), (XE - .2, SY - .1, 2.1)])
    b.poly([(x0 + .3, y0 + .3, 9.36), (x1 - .3, y0 + .3, 9.36), (x1 - .3, y1 - .3, 9.36), (c, y1 - .3, 9.36), (c, y0 + 4, 9.36), (XW + .3, y0 + 4, 9.36), (XW + .3, y1 - .1, 9.36), (x0 + .3, y1 - .1, 9.36)][::-1], DK, tint=60, lod=MID)
    b.poly([(NX - .5, GY1, 9.31), (NX - .5, y1 - i, 9.31), (gx, y1 - i, 9.31), (gx, GY1, 9.31)], SF, tint=SOF, lod=MID)
    # dark gap behind it, friezes on the stucco
    F, W = w[1], w[0]; w.band(8.555, Profile(0, 0).to(.02, 0).to(.02, .03).to(0, .03), DK, sides=[0, 1, 2], lod=FINE); w.band(8.585, Profile(0, 0).to(.247, 0).to(.247, .315).to(.087, .315).to(.087, .72), SF, sides=[0, 1, 2], tint=0, tol=(0, .03, .3), min_out=(0, 0, .3))
    seams(F, [q for q in np.arange(2.037, F.L, 1.6764)], 8.59, 8.90, .247); seams(F, [q for q in np.arange(2.037, F.L, 1.6764)], 8.905, 9.29, .087); seams(W, [q for q in np.arange(.9, W.L, 1.6764)], 8.59, 8.90, .247)
    for x in np.arange(-17.32, 21, 1.6764): b.quad((x - .005, y0 + .045, 9.262), (x - .005, y0 + 1.0, 9.262), (x + .005, y0 + 1.0, 9.262), (x + .005, y0 + .045, 9.262), DK, lod=FINE); b.quad((x - .005, y0 - .003, 9.45), (x + .005, y0 - .003, 9.45), (x + .005, y0 + .418, 9.789), (x - .005, y0 + .418, 9.789), DK, lod=FINE); b.quad((x - .005, y0 + .055, 9.27), (x + .005, y0 + .055, 9.27), (x + .005, y0 - .003, 9.456), (x - .005, y0 - .003, 9.456), DK, lod=FINE)
    for y in np.arange(-42.7, -27, 1.6764):
        for s, X in ((1, x1), (-1, x0)): A, B = (y - .005, y + .005)[::s], None; b.quad((X - s * .045, A[0], 9.262), (X - s * .045, A[1], 9.262), (X - s * 1.0, A[1], 9.262), (X - s * 1.0, A[0], 9.262), DK, lod=FINE); b.quad((X + s * .003, A[0], 9.45), (X + s * .003, A[1], 9.45), (X - s * .418, A[1], 9.789), (X - s * .418, A[0], 9.789), DK, lod=FINE); b.quad((X - s * .055, A[0], 9.27), (X - s * .055, A[1], 9.27), (X + s * .003, A[1], 9.456), (X + s * .003, A[0], 9.456), DK, lod=FINE)
    # lightning rods
    for x in np.arange(-20.6, 21.5, 5.27): b.pipe([(x, y0 + .35, 9.72), (x, y0 + .35, 10.15)], .008, "aluminium", n=(5, 0, 0), lod=FINE)
    # walls of the plant well, flat roof behind the slopes with its units
    zr = 8.95; hz = lambda y: 9.70 + .415 * min(y - ring[0][1], ring[2][1] - y)
    b.poly([(a, wy, zr), (c, wy, zr), (c, wy, hz(wy)), (a, wy, hz(wy))][::-1], "stucco_grey", lod=ALL)
    for X, s in ((a + .008, 1), (c - .008, -1)): R = [(X, wy, zr), (X, ring[2][1], zr), (X, ring[2][1], 9.7), (X, wy, hz(wy))]; b.poly(R if s > 0 else R[::-1], "stucco_grey")
    roof = [(a, wy), (c, wy), (c, -27.4), (WX + .2, -27.4), (WX + .2, WY1), (14.0, WY1), (14.0, 8.7), (-4.5, 8.7), (-4.5, -16.4), (-19.4, -16.4), (-19.4, -22.6), (-18.9, -22.6), (-18.9, -27.6), (a, -27.6)]; b.poly([(x, y, zr) for x, y in roof], "roof_membrane_grey", tint=122); b.quad((a, y1 - .32, zr - .1), (x0 + 1.4, y1 - .32, zr - .1), (x0 + 1.4, y1 - .32, 9.4), (a, y1 - .32, 9.4), BG, lod=MID)
    b.poly([(-5.75, -16.4, 8.66), (-4.5, -16.4, 8.66), (-4.5, 8.7, 8.66), (-5.75, 8.7, 8.66)], "roof_membrane_grey", tint=60); [b.quad((*A, z0), (*B, z0), (*B, z1), (*A, z1), ST, tint=110) for A, B, z0, z1 in (((-5.75, -16.4), (-19.4, -16.4), 4.0, zr), ((-5.75, 8.7), (-5.75, -16.4), 4.0, 8.66), ((-4.5, 8.7), (-4.5, -16.4), 8.6, zr), ((-4.5, -16.4), (-5.75, -16.4), 8.6, zr))]; [b.box(*q, zr - .06, zr + .22, LT, skip="D", tint=120, lod=MID, bevel=0) for q in ((-19.4, -4.3, -16.6, -16.37), (-4.53, -4.3, -16.37, 8.7))]
    parts.deck(b, zr); parts.atrium(b, zr, BG, BT); parts.hoods(b, 4.72)
    # the three broad white ducts of roofs/atwood.json at the far stage: one plain run each, tops as measured there
    for (xa, ya, ta), (xc, yc, tc), sides in (((-10.55, -33.4, 11.63), (-10.55, -21.6, 11.63), 3), ((-10.55, -21.6, 11.63), (-12.85, -13.6, 11.63), 1), ((7.5, -33.4, 11.3), (7.5, -6.5, 10.75), 3), ((-12.9, -14.0, 9.3), (-12.9, 8.1, 8.2), 3)):
        b.quad(*[((xc if y == yc else xa) + e, y, z) for e, y, z in ((-1, ya, ta), (1, ya, ta), (1, yc, tc), (-1, yc, tc))], "paint_white", tint=235, lod=FAR)
        b.quad(*[((xc if y == yc else xa) - 1, y, z) for y, z in ((yc, tc - 1.3), (ya, ta - 1.3), (ya, ta), (yc, tc))], "paint_white", tint=235, lod=FAR)
        if sides > 2: b.quad(*[((xc if y == yc else xa) + 1, y, z) for y, z in ((ya, ta - 1.3), (yc, tc - 1.3), (yc, tc), (ya, ta))], "paint_white", tint=235, lod=FAR); b.quad((xa - 1, ya, ta - 1.3), (xa + 1, ya, ta - 1.3), (xa + 1, ya, ta), (xa - 1, ya, ta), "paint_white", tint=235, lod=FAR)
    return r


# ================================================================================================ glass box at the south corner, link, concrete block
def box(b):
    w = b.walls([(BX0, BYN + .1), (BX0, BY0), (XW + .05, BY0)], z1=.40, z0=None, mat=WH, tint=122, closed=False, below=.6, name="glass box", shadow=False); W, F = w; v = lambda y: BYN + .1 - y; u = lambda x: x - BX0
    w.zone(-16, -7.47, BS, 140); w.zone(-3.76, -3.40, BG, BT)
    Y = [(-23.93, .26), (-25.174, .10), (-27.319, .08), (-28.527, .10), (-30.672, .08), (-31.880, .10), (-34.025, .08)]; X = [(-25.558, .09), (-23.746, .09), (-21.865, .09), (-20.048, .09)]; hs = dict(strip=(MI, 100)); hi, lo, mi = (-3.364, .38, (-2.530, -.217), -1.000), (-7.355, -4.50, (-6.641,), -5.124), (-4.12, -3.78, (), 0)
    for f, uu, U, br, e0, e1, a, c in ((W, v, Y, (2, 4, 6), .02, .001, BYN + .08, BY0 + .02), (F, u, X, (1, 3), .001, .05, BX0 + .02, XW - .02)):
        for s, k in ((hi, dict(pale=(-1,), **hs)), (mi, dict(pale=(), rail=(.03, .03))), (lo, dict(pale=()))):
            if s is lo and f is F: continue
            z0, z1, rows, t = s; p0, p1 = sorted((uu(a), uu(c))); m = (p0 + p1) / 2; cols = sorted((uu(x) - m, q) for x, q in U); f.put(Glaz(p1 - p0, z1 - z0, cols=cols, rows=[z - z0 for z in rows], extra={i: [t - z0] for i in br} if rows else {}, edge=(e0, e1), use="lobby", **k), m, z0)

    class Doors(Glaz):
        def more(s, p):
            q = [-24.143, -23.21, -22.62, -21.90, -21.24, -21.353]; m = (BX0 + XW) / 2; y = s.depth; t = -5.36 + 7.45; a, c = -24.143 - m, -21.353 - m; p.box(a, c, y - .06, y + .03, t, -5.09 + 7.45, WH, skip="BLR", lod=FINE); p.box((a + c) / 2 - .15, (a + c) / 2 + .15, y - .13, y - .06, t + .08, t + .17, "bronze_dark", skip="B", lod=FINE); d = (c - a - .09) / 4
            for i in range(4): leaf(p, a + .045 + i * d, a + .045 + (i + 1) * d, 0, t, y + (.0 if i in (1, 2) else .03), mid=.96, stile=.075, foot=.27)
            p.mark("door", (a + c) / 2, 0, 0, w=2.6, button=False, reader=True, glass=True, h=t)
    m = (BX0 + XW) / 2; z0 = -7.45; F.put(Doors(XW - BX0 - .04, -4.50 - z0, cols=[(x - m, q) for x, q in ((-25.558, .09), (-24.143, .09), (-21.353, .09), (-20.048, .09))], rows=(-5.09 - z0,), extra={0: [-6.641 - z0], 1: [-6.641 - z0], 3: [-6.641 - z0], 4: [-6.641 - z0]}, pale=(), edge=(.001, .05), gone=((2, 0),), use="lobby"), F.L / 2 - .025, z0)
    post(b, BX0, BY0, 1, 1, -7.4, .38, DK)
    for f, uu in ((W, W.L - .03), (F, .03)):
        with f.on(uu) as p:
            for a, c in ((-3.364, .38), (-4.12, -3.78), (-7.355, -4.5)): p.box(-.03, .03, -.009, .03, a, c, DK, skip="BTD" + ("R" if f is W else "L"), lod=MID)
    w.band(-3.76, Profile(0, 0).to(.12, 0).to(.12, .36).to(0, .36), BG, tint=BT, tol=(0, .03, .3), min_out=(0, 0, .3), across=True); w.band(-7.47, Profile(0, 0).to(.05, 0).to(.05, .10).to(0, .12), WH, tint=122, sides=[0], min_out=(0, .06, .3))
    # roof slab, the lower canopy round the box
    ox, oy = BX0 - .70, -35.45; b.poly([(ox + .1, oy + .1, .79), (XW, oy + .1, .79), (XW, BYN, .79), (ox + .1, BYN, .79)], "roof_membrane_grey", tint=165); b.poly([(ox + .5, BYN, .405), (XW, BYN, .405), (XW, oy + .5, .405), (ox + .5, oy + .5, .405)], SF, tint=SOF, lod=MID)
    y2 = -35.90; k = dict(tol=(0, .03, .2), min_out=(0, 0, .3)); b.sweep([(ox, BYN), (ox, y2), (XW, y2)], Profile(-.7, -4.62).to(-.06, -4.62).to(-.06, -4.545).to(0, -4.53).to(0, -4.30).to(-.7, -4.16), BG, tint=BT, caps=False, **k); b.poly([(ox + .5, BYN, -4.615), (XW, BYN, -4.615), (XW, y2 + .5, -4.615), (ox + .5, y2 + .5, -4.615)], SF, tint=SOF, lod=MID); b.poly([(ox + .5, y2 + .5, -4.20), (XW, y2 + .5, -4.17), (XW, BY0, -4.13), (ox + .5, BY0, -4.17)], BG, tint=BT, lod=MID)
    for z0, z1, z2, d in ((-4.62, -4.30, -4.16, .06), (.40, .80, .80, 0)): b.poly([(-26.33, BYN + .002, z0), (ox + d, BYN + .002, z0), (ox, BYN + .002, z1), (-26.33, BYN + .002, z2)], BG, tint=BT)      # both slabs end beside the canted corner of the concrete
    for y in (-25.174, -27.319, -28.527, -30.672, -31.88, -34.025):
        for z0, z1, d in ((-3.75, -3.41, BX0 - .123), (-4.52, -4.31, ox - .003), (.41, .775, ox - .003)): b.quad((d, y + .005, z0), (d, y - .005, z0), (d, y - .005, z1), (d, y + .005, z1), DK, lod=FINE)
    for x in (-25.558, -23.746, -21.865, -20.048):
        for z0, z1, d in ((-3.75, -3.41, BY0 - .123), (-4.52, -4.31, y2 - .003), (.41, .775, oy - .003)): b.quad((x - .005, d, z0), (x + .005, d, z0), (x + .005, d, z1), (x - .005, d, z1), DK, lod=FINE)
    b.shadow_box(BX0, XW, BY0, BYN, -8, .7)
    return w


def terrace(b):
    """Raised brick terrace before the doors of the glass box: a round seat wall of split granite, three low steps with pipe rails at its open end, a small wall that holds the bank before the stucco.
    The plan was read from the lidar of 2018 (17 points on the cap, 4 to 25 cm off the arc) and moved by (.35, .25) onto the lines of sight of film 02 and fl_22993914226; heights as the ground was measured (fixed numbers)."""
    c, r, top = np.array([-25.64, -38.2]), 4.74, -7.15; t = np.radians(np.linspace(99.9, 268.0, 41)); at = lambda q, a: c + q * np.array([np.cos(a), np.sin(a)])
    seat_wall(b, np.array([at(r, a) for a in t]), top, -9.4, top - .14, seed=5, flat=1.45, inner=-7.95)
    # floor: level at the doors, falls away from them and meets the walk before it
    edge = lambda x: np.interp(x, [-30.2, -27, -26, -25, -24, -23, -22, -21, -19.3], [-7.80, -7.80, -7.80, -7.815, -7.79, -7.75, -7.725, -7.70, -7.66]); z = lambda x, y: -7.47 + (edge(x) + 7.47) * np.clip((-34.6 - y) / 8.0, 0, 1); ri = r - .30
    def field(X, y0, y1, k):
        X = np.asarray(X, float); v = np.linspace(0, 1, k + 1); Y = np.array([y0(x) for x in X])[:, None] * (1 - v) + np.array([y1(x) for x in X])[:, None] * v; G = np.dstack([np.repeat(X[:, None], k + 1, 1), Y, z(X[:, None], Y)])
        b.grid(G[:, ::-1], "paver_herring", uv=G[:, ::-1, :2], lod=MID)
        for i in range(0, len(X) - 1):
            for j in range(k): b.collide_quad(G[i, j + 1], G[i + 1, j + 1], G[i + 1, j], G[i, j])
    lo = lambda x: c[1] - np.sqrt(max(ri ** 2 - (x - c[0]) ** 2, 0)); X1 = c[0] + ri * np.cos(np.radians(np.linspace(180, 100.5, 8)))
    field(X1, lambda x: c[1] + np.sqrt(max(ri ** 2 - (x - c[0]) ** 2, 0)), lo, 4); field([-26.447, -25.64], lambda x: BY0 + .02, lo, 4); field([-25.64, -24, -22.4, -21, -19.38], lambda x: BY0 + .02, lambda x: -42.6, 4)
    b.poly([(x, y, float(z(x, y)) + .03) for x, y in ((-26.4, BY0 + .02), (-28.9, -35.3), (-30.05, -38.2), (-28.8, -41.3), (-25.64, -42.6), (-19.38, -42.6), (-19.38, BY0 + .02))], "paver_herring", lod=FAR)
    X = np.array([-25.7, -24, -22.4, -21, -20.35]); b.grid(np.stack([np.c_[X, np.full(5, y), edge(X) + d] for y, d in ((-43.0, -.10), (-42.99, .004), (-42.6, .004))], 1), "walk_concrete", lod=MID, sharp_v=[1])
    # steps from the walk below up to the terrace, two pipe rails
    zs = (-8.095, -8.005, -7.915, -7.845); xs = (-27.75, -27.25, -26.75, -26.25)
    for x0, zt in zip(xs, zs): b.box(x0, -25.55, -45.05, -43.2, -8.7, zt, "step_granite", skip="BD", tint=170, bevel=.012, lod=MID, collide=True)
    with b.lod(FINE): [b.handrail([(-27.95, y, zs[0] - .02), (-27.45, y, zs[0]), (-26.0, y, zs[3]), (-25.65, y, zs[3])], h=.88, r=.022, mat="paint_black", kind="pipe", posts=(.12, 2.0)) for y in (-43.42, -44.92)]
    # low wall between the stucco and the stair, holds the bank; it climbs with it. Front wall of the stair: straight cap from the walk up to the terrace of the upper entrance
    P = np.array([(-19.42, -35.7), (-19.80, -37.6), (-20.18, -39.6), (-20.45, -41.5), (-20.52, -42.7), (-20.25, -43.4), (-19.5, -43.62), (-18.5, -43.66), (-17.46, -43.86)]); s0 = np.cumsum(np.r_[0, np.hypot(*np.diff(P, axis=0).T)])
    seat_wall(b, P, lambda q: np.interp(q, [0, s0[5], s0[-1]], [-7.12, -7.12, -6.60]), -9.2, .14, seed=8, flat=1.45, inner=-8.4)
    P = np.array([(-7.10, -48.58), (-9.62, -48.22), (-14.5, -47.37), (-18.05, -46.65), (-19.80, -46.29)])[::-1]; n = np.array([(.0, -.47)]); s0 = np.cumsum(np.r_[0, np.hypot(*np.diff(P, axis=0).T)])
    seat_wall(b, P + n, lambda q: np.interp(q, [0, .6, s0[-1]], [-7.29, -7.22, -3.36]), -9.0, .14, seed=11, flat=1.45, inner=-9.0)
    b.note("Atwood Chemistry Center: the granite walls of the lower entrance were read from the lidar of 2018 and two photographs (10 to 20 cm); joints of the stones and the number of steps at the end of the round wall are guessed.")


def link(b):
    """Three glazed storeys between the stucco and the concrete block, set back half a metre."""
    x = -18.85; w = b.walls([(x, BYN + .3), (x, YB - .05)], z1=9.0, z0=.3, mat=BG, tint=BT, closed=False, name="link", shadow=False); f = w[0]; v = lambda y: BYN + .3 - y; Y = [(-23.40, .08), (-24.60, .09), (-26.71, .08), (-27.93, .09)]
    for s in (S3, S2): storey(f, (s[0], min(s[1], 8.45), s[2], s[3]), v, Y, (2,), BYN + .27, YB, use="lab")
    courses(w, S3[0], [0]); b.box(XW - .06, x + .2, YB - .02, BYN, 8.11, 8.69, BG, skip="BR", tint=BT, bevel=0, lod=ALL); b.box(XW - .02, x + .2, YB, BYN, 8.69, 9.16, BG, skip="BRDT", tint=BT, bevel=0, lod=ALL)
    for y in (-24.6, -26.71): b.quad((XW - .064, y + .005, 8.12), (XW - .064, y - .005, 8.12), (XW - .064, y - .005, 8.68), (XW - .064, y + .005, 8.68), DK, lod=FINE)
    b.poly([(XW, BYN, 9.16), (XW, YB, 9.16), (-17.9, YB, 9.16), (-17.9, BYN, 9.16)], "roof_membrane")


def block(b):
    """Board-marked concrete of 1974 with a louvred storey on top."""
    x0, x1, y0, y1 = -26.60, -18.80, BYN, -16.19; w = b.walls([(x0, y1), (x0, y0 + .25), (x0 + .25, y0), (x1, y0), (x1, y1)], z1=8.2, mat=CB, tint=BLT, below=.7, name="concrete block"); b.box(x0 - .08, x1, y0 - .08, y1 + .08, 8.2, 8.55, WH, tint=140, lod=ALL, bevel=0)
    b.box(x0 + .16, x1, y0 + .16, y1, 8.55, 10.12, "shadow_void", skip="DTRB", lod=MID, bevel=0); b.box(x0 - .04, x1, y0 - .04, y1 + .04, 10.12, 10.45, LT, tint=128, skip="T", bevel=0)
    b.box(x0 + .02, x1, y0 + .02, y1, 8.55, 10.12, LT, tint=150, skip="DTFL", bevel=0); parts.joints(b, x0 + .02, x1, y0 + .02, y1, 8.56, 10.11, "BR", 1.5)      # plain light panels towards the roofs: oblique photograph of 2024
    for rot, (cx, cy), n, d in ((0, (x0, y0), 8, x1 - x0), (-90, (x0, y1), 7, y1 - y0)):
        with b.at(cx, cy, 0, rot=rot) as p:
            for i in range(11): z = 8.62 + i * .138; p.quad((.03, .14, z), (d, .14, z), (d, .02, z + .078), (.03, .02, z + .078), LT, tint=0, lod=FINE); p.quad((.03, .02, z + .078), (d, .02, z + .078), (d, .02, z + .124), (.03, .02, z + .124), LT, tint=168, lod=FINE); p.quad((.03, .02, z + .124), (d, .02, z + .124), (d, .14, z + .046), (.03, .14, z + .046), LT, tint=110, lod=FINE)
            p.quad((.03, .03, 8.55), (d, .03, 8.55), (d, .03, 10.12), (.03, .03, 10.12), "louver", lod=COARSE)
            for q in np.arange(.52, d, 1.97): p.box(q - .035, q + .035, -.02, .15, 8.55, 10.12, WH, skip="BTD", tint=122, lod=MID, bevel=0)
    S, W = w[2], w[0]
    for f in (S, W):
        with f.on() as p:
            Z_ = [z for z in JW if -9 < z < 8]                                              # joints of the forms: film 02 shows three at 7.17, 4.66 and 3.06, uprights 1.79 m apart
            for z in Z_: line(p, 0, f.L, z, -.0135, .008, JM); stain(p, 0, f.L, z - .008, y=-.0036, h=.5, dark=70, tint=BLT)
            for q in np.arange(.13, f.L, 1.79): rise(p, q, -9, 8.15, -.0130, .006, JM)
            stain(p, 0, f.L, 8.19, y=-.0032, h=1.15, dark=4, tint=BLT, lod=MID); sd = 5 if f is S else 6
            runs(p, 0, f.L, 8.19, 1.4, 6.5, sd, .14, 52); [runs(p, 0, f.L, z - .01, .6, 2.3, sd + 10 * k, .30, 14 if k < 3 else 8) for k, z in enumerate(sorted(Z_)[::-1][:5], 1)]
    b.poly([(x0 - .04, y0 - .04, 10.45), (x1, y0 - .04, 10.45), (x1, y1 + .04, 10.45), (x0 - .04, y1 + .04, 10.45)], "roof_membrane_grey", tint=128)
    return w


# ================================================================================================ tower of 1974
def pylon(z0, seams_=()):
    """Slender concrete pylon: shaft 0.6 m before the glass, a quarter curve out to the head, which is two ribs with a channel. Origin on the glass plane."""
    p = Part(); h, r = .2955, .15; t = np.linspace(0, np.pi / 2, 7)[1:]; cu = [(-.598 - 1.152 * (1 - np.cos(q)), 10.31 + .79 * np.sin(q)) for q in t]; hd = lambda e: [(0.02, z0), (-.598, z0), (-.598, 10.31), *[(max(y, -1.75 + e), z) for y, z in cu], (-1.75 + e, 16.84), (-1.30, 16.90), (-1.30, 13.0), (0.02, 12.1)]
    for x0, x1, e in ((-h, -h + r, 0), (h - r, h, 0), (-h + r, h - r, .10)): p.slab(hd(e)[::-1], x0, x1, CO, lod=FINE, tint=OT, ends=e == 0)
    p.slab([(0.02, z0), (-.598, z0), (-.598, 10.31), (-1.75, 11.1), (-1.75, 16.84), (-1.30, 16.90), (-1.30, 13.0), (0.02, 12.1)][::-1], -h, h, CO, lod=(1,), tint=OT); p.box(-h, h, -.598, .02, z0, 11.8, CO, skip="BTD", lod=FAR, tint=OT, bevel=0); p.box(-h, h, -1.75, -1.30, 10.9, 16.87, CO, skip="BTD", lod=FAR, tint=OT, bevel=0)
    for z in (15.28, 12.81):
        for a, c in ((-h, -h + r), (h - r, h)): line(p, a, c, z, -1.755, .010, "shadow_void")
    for z in seams_: line(p, -h, h, z, -.603, .007, "paint_umber"); [p.quad((s * (h + .008), *(q if s > 0 else q[::-1])[:1], z - .01), (s * (h + .008), *(q if s > 0 else q[::-1])[1:], z - .01), (s * (h + .008), *(q if s > 0 else q[::-1])[1:], z + .01), (s * (h + .008), *(q if s > 0 else q[::-1])[:1], z + .01), "shadow_void", lod=FINE) for s in (-1, 1) for q in [(-.598, 0)]]
    return p


JT = [z for i in range(-1, 6) for z in (10.80 - H * i, 8.35 - H * i)]                       # joints of the concrete: 2.45 and 1.65 m in turn


def stain(p, x0, x1, z, y=-.004, h=.42, dark=62, tint=OT, lod=FINE): p.quad((x0, y, z - h), (x1, y, z - h), (x1, y, z), (x0, y, z), CO, tint=np.array([tint, tint, dark, dark]), lod=lod)


BLT = 156                                                                                    # concrete block at the south corner: greyer than the tower


def runs(p, x0, x1, z, h0, h1, seed, step, n):
    """Thin runs of dirt from an edge downward, darkest in the middle of the upper end, fading to the sides and to the foot; one in seven is pale lime."""
    r = np.random.default_rng(seed)
    for i in range(n):
        w = r.uniform(.06, .32); x = r.uniform(x0 + .02, x1 - w - .02); m = x + w * r.uniform(.3, .7); h = r.uniform(h0, h1) * (.5 + 1.6 * w); y = -.0042 - i * .00005; d = int(r.uniform(0, 45)) if i % 9 else 240; h = h if i % 9 else h * .35; t = BLT; k = FINE; e = int(d + (t - d) * .45); c = int(d + (t - d) * r.uniform(.15, .5)); g = r.uniform(.4, .65) * h
        for a, b, ta, tb, ca, cb in ((x, m, e, d, int((e + t) / 2), c), (m, x + w, d, e, c, int((e + t) / 2))):
            p.quad((a, y, z - g), (b, y, z - g), (b, y, z), (a, y, z), CO, tint=np.array([ca, cb, tb, ta]), lod=k); p.quad((a, y, z - h * (1 if a == m else .85)), (b, y, z - h * (1 if b == m else .85)), (b, y, z - g), (a, y, z - g), CO, tint=np.array([t, t, cb, ca]), lod=k)


def seam(p, u0, u1, z):
    """A level joint of the forms in the middle stage: a strip of darker concrete that looks as strong from 60 m as the fine line and its stain do near by."""
    if u1 - u0 > 5.4: p.quad((u0, -.03, z - .06), (u1, -.03, z - .06), (u1, -.03, z + .02), (u0, -.03, z + .02), CO, tint=0, lod=(1,))


def free(f, z0, z1, m=.03):
    """The stretches of a wall that no opening cuts between the heights z0 and z1: joints and dirt stay off the glass."""
    x = 0.0; out = []
    for a, c in sorted((o["u"] + q[0] - m, o["u"] + q[1] + m) for o in f.ops for q in (o["op"].bounds(),) if o["v"] + q[2] < z1 and o["v"] + q[3] > z0):
        if a > x + .05: out.append((x, a))
        x = max(x, c)
    return out + ([(x, f.L)] if x < f.L - .05 else [])


def streaks(p, x0, x1, z, y, h0, h1, seed, step=1.1, tint=OT, f=None):
    """Dark runs of rain water from a top edge downward, uneven in place, width and length; f: the wall, whose openings end them."""
    r = np.random.default_rng(seed); x = x0 + .1
    while x < x1 - .5:
        w = r.uniform(.18, .62); w = min(w, x1 - .05 - x); y_, h, d = y - r.uniform(0, .0015), r.uniform(h0, h1), int(r.uniform(-10, 60)) + 20
        if f is not None: h = min([h] + [z - o["v"] - q[3] - .04 for o in f.ops for q in (o["op"].bounds(),) if o["u"] + q[0] < x + w and o["u"] + q[1] > x and o["v"] + q[3] < z])
        stain(p, x, x + w, z, y_, h, d, tint); x += w + r.uniform(.15, 1.0) * step


def crest(f, z, foot, seed, u0=0.0, u1=None, black=False):
    """Fifty years of rain on the top of a cast wall: its uppermost course is darker than the rest. In two ground photographs (film_01, film_03) it is a grey course that ends at the first joint. On the
    north-east end (black) the oblique photograph of 2024 shows a band 1.1 to 1.3 m high with a third of the light of the wall below it: black algae, here in runs of uneven length."""
    r = np.random.default_rng(seed); u1 = f.L if u1 is None else u1
    with f.on() as p:
        if not black: p.quad((u0, -.0036, foot), (u1, -.0036, foot), (u1, -.0036, z), (u0, -.0036, z), CO, tint=np.array([34, 34, 4, 4]), lod=FINE); p.quad((u0, -.03, foot), (u1, -.03, foot), (u1, -.03, z), (u0, -.03, z), CO, tint=16, lod=(1,)); return
        x = u0
        while x < u1 - 1e-6:
            w = r.uniform(.12, .46); w = u1 - x if u1 - x < w + .12 else w; a = foot + float(np.clip(r.normal(0, .16), -.38, .30)); t = r.uniform(120, 190)
            p.quad((x, -.0036, a), (x + w, -.0036, a), (x + w, -.0036, z), (x, -.0036, z), "concrete_mossy", tint=np.array([t + 65, t + 65, t, t]), lod=FINE); stain(p, x, x + w, a, y=-.0036, h=r.uniform(.45, 1.5), dark=int(r.uniform(0, 50))); x += w
        p.quad((u0, -.03, foot), (u1, -.03, foot), (u1, -.03, z), (u0, -.03, z), "concrete_mossy", tint=185, lod=COARSE)


def fin(detail=True):
    p = Part(); p.slab([(-.55, 13.47), (-1.341, 13.47), (-1.341, 12.69), (-1.55, 12.88), (-1.55, 15.35), (-1.341, 15.53), (-1.341, 15.42), (-.55, 15.42)][::-1], -.055, .055, CO, lod=FINE, tint=OT); [p.quad((*a, 12.8), (*c, 12.8), (*c, 15.45), (*a, 15.45), CO, lod=(1,), tint=OT) for a, c in (((-.055, -.6), (0, -1.55)), ((0, -1.55), (.055, -.6)))]; return p


def system(f, ua, ub, pyl, sa, sb, fins, bot, root, top=17.80, use="lab", mirror=False):
    """The tower's front on a glass wall f: ua, ub ends of the glass, pyl centres of the pylons, sa, sb ends of the screen, fins their places, bot foot of the panels below the first bar (K[0] = none), root foot of the pylons."""
    foot = K[0]; CM = (1.1875, 3.1255, 5.0275) if mirror else (1.0875, 2.9895, 4.9275); B = sorted([ua, *[q + s * .2955 for q in pyl for s in (-1, 1)], ub]); bays = list(zip(B[::2], B[1::2])); mid = {}
    for (a, c) in bays:
        W = c - a; full = 6.0 < W < 6.3
        if full: cols = [a + q for q in CM]
        elif a == ua: cols = [q for q in (c - 4.98, c - 3.024, c - 1.124) if q > a + .3]
        else: cols = [q for q in (a + 1.0875, a + 2.9895, a + 4.9275) if q < c - .3]
        m = (a + c) / 2; zs = [z for z in K if z >= foot - .01]
        for k in CLEAR:
            if K[k] < foot - .01: continue
            f.put(Glaz(W - .02, K[k + 1] - K[k], cols=[(q - m, .06) for q in cols], pale=(), rail=(.03, .03), edge=(.03, .03), frame="aluminium", depth=.03, use=use), m, K[k])
        f.put(Glaz(W - .02, 11.97 - K[13], cols=[(q - m, .06) for q in cols], pale=(), rail=(.03, .03), edge=(.03, .03), frame="aluminium", depth=.03, use=use, lod2=False), m, K[13])   # short row up to the soffit
        with f.on(0) as p:
            with p.at(tint=104) as p_:
                for j, (z0, z1) in enumerate(zip([bot, *zs], zs)):   # panels between: bars across and uprights
                    if any(abs(K[k] - z0) < .01 for k in CLEAR) or z1 - z0 < .05: continue
                    for q in cols: p_.box(q - .03, q + .03, -.025, .0, z0, z1, "aluminium", skip="BTD", lod=FINE, bevel=0);
                for q in cols: p_.quad((q - .03, -.02, bot), (q + .03, -.02, bot), (q + .03, -.02, K[13]), (q - .03, -.02, K[13]), "aluminium", lod=(1,))
                for z in zs: p_.box(a, c, -.022, .0, z - .03, z + .03, "aluminium", skip="BLR", lod=FINE, bevel=0); p_.quad((a, -.02, z - .03), (c, -.02, z - .03), (c, -.02, z + .03), (a, -.02, z + .03), "aluminium", lod=(1,)) if K.index(z) % 3 == 2 else None
    P = pylon(root, [z for z in JT if foot < z < 10.4]); Q = fin()
    for q in pyl:
        with f.on(q) as p: p.put(P); p.collide_box(-.2955, .2955, -.598, 0, root, root + 4)
    # screen: beam, open row with fins and small windows behind, parapet
    k = dict(tint=OT)
    with f.on(0) as p:
        ey = -1.341; p.slab([(ey, 11.734), (0, 11.94), (0, 12.4), (-.55, 13.47), (ey, 13.47)], sa, sb, CO, lod=MID, **k); p.slab([(ey, 15.42), (-.55, 15.42), (-.55, 15.6), (-1.04, 15.9), (-1.04, top), (ey, top)], sa, sb, CO, lod=MID, **k)
        with p.at(lod=FAR, **k) as q:                                                       # far stage: only the faces that show, plain ends
            h_ = lambda y0, z0, y1, z1: q.quad((sa, y0, z0), (sb, y0, z0), (sb, y1, z1), (sa, y1, z1), CO)
            h_(ey, 11.734, ey, 13.47); h_(ey, 15.42, ey, top); h_(0, 11.94, ey, 11.734); h_(ey, 13.47, -.55, 13.47); h_(-.55, 15.42, ey, 15.42); h_(ey, top, -1.04, top); q.quad((sb, -1.04, 17.15), (sa, -1.04, 17.15), (sa, -1.04, top), (sb, -1.04, top), CO)
            for e, s_ in ((sa, -1), (sb, 1)): q.poly([(e, y, z) for y, z in ((ey, 11.734), (0, 11.94), (0, 17.15), (-1.04, 17.15), (-1.04, top), (ey, top))[::s_]], CO)
        p.quad((sa, -1.04, 17.15), (sb, -1.04, 17.15), (sb, 0, 17.15), (sa, 0, 17.15), "roof_membrane", tint=20)
        p.quad((sa, -.55, 13.47), (sb, -.55, 13.47), (sb, -.55, 15.42), (sa, -.55, 15.42), "glass_window", lod=COARSE); p.quad((sa, -.53, 13.4), (sb, -.53, 13.4), (sb, -.53, 15.5), (sa, -.53, 15.5), WH, tint=60, lod=FINE)
        ck = [(ey, 13.465), (-.56, 13.465), (0, 12.38), (0, 17.16), (-1.03, 17.16), (-1.03, 15.43), (ey, 15.43)]                                  # the open row, and the space behind it, end in a cheek
        for q0, q1, s_ in ((sa - .002, sa + .06, -1), (sb - .06, sb + .002, 1)): p.slab(ck, q0, q1, CO, lod=FINE, **k); p.poly([(q1 if s_ > 0 else q0, *v) for v in ck[::s_]], CO, lod=(1,), **k)
        line(p, sa, sb, 13.20, ey - .005, .010, "shadow_void")
        for q in fins: p.put(Q, q)
        J_ = [sa, *sorted(fins), sb]                                                         # the windows fill the space from fin to fin; beside a pylon there are two
        for i, (a, c) in enumerate(zip(J_, J_[1:])):
            a, c = a + (.05 if i == 0 else .095), c - (.05 if i == len(J_) - 2 else .095); h = min(pyl, key=lambda q: abs(q - (a + c) / 2))
            for q0, q1 in ((a, h - .355), (h + .355, c)) if a < h < c else ((a, c),): p.panes((q0, q1), (13.62, 15.34), -.536, "glass_window") if q1 - q0 > .15 else None
        for (a, c) in bays:
            m = (a + c) / 2
            for q in ((m - 1.09, m + 1.09) if c - a > 5 else ()): rise(p, q, 11.74, 13.19, ey - .005, .007, "shadow_void"); rise(p, q, 15.43, top, ey - .005, .007, "shadow_void")


JA = [z for i in range(-3, 6) for z in (10.80 - H * i, 8.35 - H * i)]; JM, JW = "paint_umber", [z + .45 for z in JA]                                           # joints: dark brown lines; those of the north-west side and of the low block lie 0.45 m higher (tour_9866)


def grid(w, z0, z1, zs=JA, step=1.78, first=None, skip=(), gap=None):
    """Joints of a wall of cast concrete at the near stage: level ones at zs with a faint stain under each, upright ones every step (first: distance of the first from the end of the side)."""
    for i, f in enumerate(w):
        if i in skip or f.L < .5: continue
        with f.on() as p:
            for z in zs:
                if z0 + .1 < z < z1 - .3:
                    for u0, u1 in ((0, gap[1]), (gap[2], f.L)) if gap and gap[0] == i and gap[3] - .1 < z < gap[4] + .5 else ((0, f.L),):
                        if u1 - u0 > .05: line(p, u0, u1, z, -.009, .007, JM); stain(p, u0, u1, z - .008, h=.36, dark=88); seam(p, u0, u1, z)
            n = int((f.L - .4) / step); a = f.L - first if first else (f.L + (n - 1) * step) / 2
            for q in range(n + 1):
                u = a - q * step
                if .2 < u < f.L - .2 and not (gap and gap[0] == i and gap[1] < u < gap[2]): rise(p, u, z0, z1 - .12, -.0088, .006, JM)


def concrete(b, ring, z1, z0=None, name=None, roof=None, tint=OT, zs=JA, first=None, cap=True, gap=None, skip=(), **k):
    w = b.walls(ring, z1=z1, z0=z0, mat=CO, tint=tint, name=name, **k); b.flat_roof(ring, roof, "roof_membrane", parapet=z1 - roof, wall_mat=CO, coping=TOP, tint=20) if roof else b.poly([(x, y, z1) for x, y in ring], "roof_membrane", tint=20) if cap else None
    grid(w, -14.5 if z0 is None else z0, max(z1) if isinstance(z1, list) else z1, zs, first=first, gap=gap, skip=skip); return w


def tower(b):
    x1, xs, yn, ym, yr = 42.35, 35.68, 23.82, 28.22, 21.92            # north-east face, stair, its north-west face, front of the middle part, of the recess (screens)
    gs, gr, gm = 3.751, yr - 1.341, ym - 1.341; zr = 17.15
    ring = [(17.60, gs), (40.35, gs), (40.35, 2.90), (x1, 2.90), (x1, 14.3), (36.2, 14.3), (36.2, gr), (23.0, gr), (23.0, ym + .35), (20.70, ym + .35), (20.70, gm), (-4.85, gm), (-4.85, 21.5), (-9.3, 21.5), (-9.3, 14.5), (-15.62, 14.5), (-15.62, 8.62), (9.4, 8.62), (9.4, 5.0), (14.6, 5.0), (14.6, 3.10), (17.60, 3.10)]
    w = b.walls(ring, z1=[zr if i != 2 and i != 3 and i != 1 else 18.52 for i in range(len(ring))], mat=CO, tint=OT, below=1.6, name="tower", thrift=True); [b.box(*q, 17.1, 18.52, CO, skip=t, tint=OT, bevel=0) for q, t in (((40.35, x1, 2.90, 3.22), "FLRD"), ((x1 - .32, x1, 3.22, 14.3), "FBRD"), ((40.35, 40.67, 3.22, 3.751), "FLD"))]; b.poly([(x, y, zr) for x, y in ring], "roof_membrane", tint=20)
    S, NW1, NW2 = w[0], w[6], w[10]; S.zone(-7.40, 12.4, TE, 74); NW1.zone(-7.50, 12.4, TE, 74); NW2.zone(-6.75, 12.4, TE, 74)
    for i in (1, 2, 3, 7, 8, 9, 14, 15, 11, 20, 19):
        with w[i].on() as p:
            for z in JW if i in (7, 8, 9, 11, 14) else JA:
                if -14 < z < 17 and not (i in (7, 8, 9) and z < -7): line(p, 0, w[i].L, z, -.009, h=.007, mat=JM); stain(p, 0, w[i].L, z - .008); seam(p, 0, w[i].L, z)
            for z in (-7.9, -10.25, -12.65) if i in (7, 8, 9) else (): line(p, 0, w[i].L, z, -.009, h=.007, mat=JM)
    c = [22.239 + P1 * j for j in range(3)]; u = lambda x: x - 17.60; fs = [22.239 - P1 / 2 + .74 * j for j in range(4)] + [m + .74 * j for m in ((c[0] + c[1]) / 2, (c[1] + c[2]) / 2) for j in range(-3, 4)] + [39.003 - .74 * j for j in range(4)]
    system(S, .02, 40.35 - 17.60 - .02, [u(x) for x in c], 17.88 - 17.60, 40.01 - 17.60, [u(x) for x in sorted(fs)], -7.40, -9.3)
    p1 = [36.2 - 32.585, 36.2 - 25.885]; m = sum(p1) / 2; system(NW1, 36.2 - xs, 36.2 - 23.02, p1, 36.2 - xs, 36.2 - 23.02, [36.2 - xs + .45 + .74 * j for j in range(3)] + [m + .74 * j for j in range(-3, 4)] + [p1[1] + .75 + .74 * j for j in range(3)], -7.50, -12.6, top=17.25, use="office", mirror=True)
    p2 = [20.70 - x for x in (16.90, 10.19, 3.49, -3.22)]; mm = [(a + c_) / 2 for a, c_ in zip(p2, p2[1:])]; system(NW2, .02, 25.55 - .02, p2, .02, 25.55 - .02, [p2[0] - .75 - .74 * j for j in range(4)][::-1] + [q + .74 * j for q in mm for j in range(-3, 4)] + [p2[3] + .75], -6.75, -14.6, use="lab", mirror=True)
    # lift shaft, lift block, short wall beside the glass
    concrete(b, [(10.53, .46), (13.85, .46), (13.85, 4.0), (10.53, 4.0)], 22.08, 4.0, "lift shaft"); concrete(b, [(8.95, 3.9), (13.87, 3.9), (13.87, 14.2), (8.95, 14.2)], 23.68, 4.0, "lift block", roof=22.72); concrete(b, [(8.40, 1.62), (10.6, 1.62), (10.6, 4.1), (8.40, 4.1)], 19.75, 4.0, "low step", shadow=False); concrete(b, [(14.88, 3.08), (17.62, 3.08), (17.62, 5.4), (14.88, 5.4)], 18.45, None, "wall beside the glass", shadow=False)
    v = b.walls([(13.8, 3.60), (14.95, 3.60)], z1=17.9, z0=-9, mat="paint_grey", closed=False, name="stair window", shadow=False, thrift=True)[0]; b.box(13.85, 14.9, 3.60, 5.0, 17.1, 17.9, CO, skip="FLRD", tint=OT, bevel=0)
    for k in range(6): v.put(Glaz(.95, 3.1, rows=(.75, 1.9), pale=(), frame="aluminium", use="stair", edge=(.04, .04), lod2=False), v.L / 2, FL(k) + .55) if FL(k) + 3.7 < 17.9 else None
    # stair towers with their plant on top
    e, e2 = parts.stairs(b, xs, x1, yn, concrete, JA, JW, JM, line, rise, Glaz, crest)
    crest(w[3], 18.30, 17.0, 41, black=True); crest(e[1], 18.30, 17.0, 42, 0, 2.4, black=True); crest(w[16], 17.69, 16.58, 43, .3, 24.57); crest(w[15], 18.11, 16.58, 44)
    with w[3].on() as p: p.quad((0, -.012, 18.29), (w[3].L, -.012, 18.29), (w[3].L, -.012, 18.52), (0, -.012, 18.52), "roof_membrane", tint=70, lod=FINE)      # the light edge of the roofing comes down over the coping there
    with e[1].on() as p: p.quad((0, -.012, 18.29), (2.4, -.012, 18.29), (2.4, -.012, 18.52), (0, -.012, 18.52), "roof_membrane", tint=70, lod=FINE)
    with e2[2].on() as p:                                                                    # name on the wall toward PAIS: its right half seen on tour_9866
        for s_, x, z_, w_ in (("SANFORD S. ATWOOD", 3.20, -6.39, 4.20), ("CHEMISTRY CENTER", 3.13, -6.79, 4.06)): p.letters(s_, .28, "bronze_dark", x=x, z=z_, y=-.012, width=w_, font="DejaVu Sans", weight="bold")
    dock(b, w[6], NW2); parts.plant(b)
    b.shadow_box(14, x1, 4, 20, -9, 17.7); b.shadow_box(-15, 20, 9, 27, -13, 17.7)
    b.note("Atwood Chemistry Center: the north-west side stands on the grid measured from three photographs of 2008; depth of the glazing and heights are taken from the measured south-east side.")
    return w


class Roller(Opening):
    """Ribbed roller door in its guides."""
    eased = False
    def fill(self, p, mat):
        a, h, y = self.w / 2, self.h, self.depth; n = int(h / .118); keep, p._tint = p._tint, 116; z = np.linspace(.09, h, n + 1)
        for i in range(n): p.quad((-a, y - .012, z[i]), (a, y - .012, z[i]), (a, y - .002, z[i + 1] - .014), (-a, y - .002, z[i + 1] - .014), WH, lod=FINE); p.quad((-a, y - .002, z[i + 1] - .014), (a, y - .002, z[i + 1] - .014), (a, y - .012, z[i + 1]), (-a, y - .012, z[i + 1]), WH, tint=50, lod=FINE)
        for s in (-1, 1): p.box(*sorted((s * a, s * (a - .085))), y - .07, y, 0, h, "aluminium", skip="BTD", tint=90, lod=FINE, bevel=0)
        p.box(-a, a, y - .03, y, 0, .09, "paint_black", skip="BLRD", lod=FINE, bevel=0); p.quad((-a, y - .01, 0), (a, y - .01, 0), (a, y - .01, h), (-a, y - .01, h), WH, lod=(1,)); p.quad((-a, 0, 0), (a, 0, 0), (a, 0, h), (-a, 0, h), WH, lod=FAR); p._tint = keep; p.mark("door", 0, 0, 0, w=self.w, button=False, reader=False, glass=False, h=h, dock=True)


class Grille(Opening):
    """Large weather louvre with wide blades."""
    eased = False
    def fill(self, p, mat):
        a, h, y = self.w / 2, self.h, self.depth; p.frame(-a, a, 0, h, .06, y - .10, y, "aluminium", lod=FINE); p.box(-.05, .05, y - .11, y, 0, h, "aluminium", skip="BTD", lod=FINE, bevel=0); p.quad((-a, y, 0), (a, y, 0), (a, y, h), (-a, y, h), "shadow_void", lod=FINE); q = "metal_panel_light"
        for z in np.arange(.12, h - .1, .165): p.quad((-a, y - .085, z), (a, y - .085, z), (a, y - .01, z + .085), (-a, y - .01, z + .085), q, tint=90, lod=FINE); p.quad((-a, y - .01, z - .012), (a, y - .01, z - .012), (a, y - .085, z), (-a, y - .085, z), q, tint=30, lod=FINE)
        for l, yy in (((1,), y), (FAR, 0)): p.quad((-a, yy, 0), (a, yy, 0), (a, yy, h), (-a, yy, h), "louver", tint=150, lod=l)


class Store(Glaz):
    """Aluminium front beside the dock: panes and one door, d = (left, right) edge of the door, side of the handle."""
    def __init__(self, w, h, d, side, **k): self.d, self.side = d, side; super().__init__(w, h, pale=(), frame="aluminium", depth=.30, use="stair", **k)
    def more(self, p):
        a, c = self.d; y = self.depth; t = 2.18; p.box(a, c, y - .055, y + .03, t, self.h, "aluminium", skip="BLR", lod=FINE, bevel=0); leaf(p, a + .03, c - .03, 0, t, y, "aluminium", stile=.12, foot=.22, pull=self.side); p.quad(((a + c) / 2 - .13, y - .002, 1.35), ((a + c) / 2 + .13, y - .002, 1.35), ((a + c) / 2 + .13, y - .002, 1.72), ((a + c) / 2 - .13, y - .002, 1.72), "paint_white", lod=FINE); p.mark("door", (a + c) / 2, 0, 0, w=c - a, button=False, reader=True, glass=True, h=t)


def dock(b, f, m):
    """Loading dock in the recess on the north-west side after photograph K (2008): roller door between the pylons, black bumpers on the dock's edge, two aluminium doors, pipe railings, steps at the south-west end."""
    zd, zh = -12.60, -10.08; u = lambda x: 36.2 - x; Y0, Y1 = 20.579, 21.62; g = -13.871; h = zh - zd
    f.put(Roller(26.18 - 32.29 + 12.22, h, depth=.30, use="stair"), u(29.235), zd)
    f.put(Store(2.74, h, (.17, 1.27), 1, cols=[(-.56, .06), (.14, .08), (1.30, .06)], gone=((2, 0),)), u(34.255), zd); f.put(Store(2.50, h, (-1.15, -.13), -1, cols=[(-1.18, .06), (-.10, .08), (.62, .06)], gone=((1, 0),)), u(24.30), zd)
    b.box(23.02, 35.66, Y0 - .02, Y1, g - .6, zd, CO, skip="FD", tint=100, collide=True, lod=ALL); b.box(23.9, 35.66, Y1 - .02, Y1 + .035, zd - .09, zd + .004, "aluminium", skip="FD", tint=110, lod=FINE, bevel=0)
    with b.at(29.235, Y1, 0, rot=180) as p:      # seen from the yard: x runs to the right (south-west)
        for x0, x1, d in ((-3.05, 3.2, .10), (3.22, 4.09, .16)): p.box(x0, x1, -d, 0, zd - .36, zd - .015, "paint_black", skip="B", lod=MID, bevel=.02)
        for x in (-2.55, -.9, .75, 2.4): p.box(x - .11, x + .11, -.20, 0, zd - .62, zd - .02, "paint_black", skip="B", lod=FINE, bevel=.02)
        for x, s in ((3.50, ("LOADING", "DOCK")), (3.83, ("NO", "PARKING"))):
            p.box(x - .145, x + .145, -.012, 0, zd - .84, zd - .42, "paint_white", skip="B", lod=FINE, bevel=0)
            for i, q in enumerate(s): p.letters(q, .038, "sign_dark" if x < 3.6 else "paint_red", x=x, z=zd - .58 - i * .085, y=-.016, width=.22 if len(q) > 3 else .13)
        k = dict(h=1.0, mat="aluminium", rails=3, r=.024, kind="pipe")
        with p.lod(FINE): p.handrail([(3.48, .05, zd), (4.40, .05, zd), (5.32, .05, zd)], posts=[0, .92, 1.84], collide=True, **k); p.handrail([(-6.32, .05, zd), (-5.2, .05, zd)], **k)
        p.box(3.24, 3.70, .39, .55, zd + 1.08, zd + 1.62, "paint_white", skip="B", lod=MID, bevel=0, tint=120)      # switch box on the pylon
        n = 8; rs = (zd - (g - .02)) / n; run = .33
        with p.at(5.83, 0, zd) as q: q.steps(.80, n, rise=rs, run=run, mat=CO, nosing=.0, lod=FINE); q.quad((-.40, -n * run, -n * rs), (.40, -n * run, -n * rs), (.40, 0, 0), (-.40, 0, 0), CO, tint=OT, lod=(1,))
        with p.lod(FINE): [p.handrail([(x, -.03, zd), (x, -n * run, zd - n * rs)], h=.92, mat="aluminium", rails=2, r=.021, posts=[.05, 1.35, 2.85]) for x in (5.42, 6.21)]
        with p.at(6.215, -.9, -9.87, rot=-90) as q: q.wall_light("pack")
        for x in (-4.0, 4.0):
            with p.at(x, Y1 - Y0, zh + .28) as q: q.wall_light("pack")
        p.box(6.10, 6.23, -5.4, -3.2, -8.36, -8.22, "paint_umber", skip="R", lod=FINE, bevel=0)
        with p.at(-6.15, -1.0, g) as q, q.lod(FINE): q.bollard(h=1.2, r=.09, mat="paint_cream")
    # roll-off container of the compactor, standing here in 2008 and in the lidar of 2018
    x0, x1, y0, y1, z0, z1 = 31.95, 34.35, 22.05, 28.6, g + .24, -11.33; b.box(x0, x1, y0, y1, z0, z1, "paint_umber", skip="D", tint=170, lod=ALL, bevel=0, collide=True)
    for y in np.arange(y0 + .5, y1 - .2, .62):
        for X, s in ((x0, -1), (x1, 1)): b.box(*sorted((X, X + s * .05)), y - .05, y + .05, z0, z1 - .06, "paint_umber", skip="D", tint=140, lod=FINE, bevel=0)
    for z in (z0, z0 + .42, z1 - .14): b.box(x0 - .02, x1 + .02, y1, y1 + .06, z, z + .10, "paint_umber", skip="FD", tint=110, lod=FINE, bevel=0)
    for x in (x0 + .35, x1 - .35): b.box(x - .09, x + .09, y0, y1 + .1, g + .08, z0, "paint_black", lod=FINE, bevel=0); [b.pipe([(x - .13, y, g + .10), (x + .13, y, g + .10)], .10, "bronze_dark", n=(10, 0, 0), lod=FINE) for y in (y0 + .6, y1 - .5)]
    for x, w, h_, c in ((32.75, .34, .42, "paint_white"), (33.35, .28, .50, "paint_white"), (32.12, .16, .16, "paint_white"), (34.16, .16, .16, "paint_white")): z = -12.5 if w > .2 else -12.25; b.quad((x + w / 2, y1 + .004, z), (x - w / 2, y1 + .004, z), (x - w / 2, y1 + .004, z + h_), (x + w / 2, y1 + .004, z + h_), c, lod=FINE)
    # walled yard with the emergency generator before the north stair
    G = -13.972; wl = dict(tint=150, bevel=0, lod=ALL, collide=True)
    for a0, a1, c0, c1, t in ((35.25, 35.55, 24.3, 29.55, "D"), (35.55, 43.35, 29.25, 29.55, "DL"), (43.05, 43.35, 24.6, 29.25, "DB")): b.box(a0, a1, c0, c1, G - .6, -11.12, "stucco_cream", skip=t, **wl); b.box(a0 - .05, a1 + .05, c0 - .05, c1 + .05, -11.12, -11.04, SF, tint=150, bevel=0, lod=MID)
    with b.at(40.6, 26.3, G) as p: p.box(-2.5, 2.5, -1.2, 1.2, .15, 2.55, "hvac", skip="D", lod=ALL, bevel=0, tint=110); [p.quad((x - .7, -1.205, .5), (x + .7, -1.205, .5), (x + .7, -1.205, 2.2), (x - .7, -1.205, 2.2), "louver", lod=MID) for x in (-1.5, .2)]; p.pipe([(-.75, 0, 2.5), (-.75, 0, 7.1)], .11, "paint_white", n=(12, 6, 0)); p.pipe([(-.75, 0, 7.1), (-.75, 0, 7.45)], .125, "paint_black", n=(12, 6, 0))
    m.put(Grille(3.20, 2.9, depth=.28, lod2=True), 1.76, -12.0)
    b.foot_ok(14, "photograph fl_2307904194 (K): the container of the compactor stands before this door", x=33.5, y=20.6, r=2.5); b.foot_ok(11, "photograph fl_2307904194 (K): shallow dock with railings, the steps at its south-west end", x=29.5, y=20.6, r=7.5)


# ================================================================================================ low block of 1974
def low(b):
    ring = [(-30.57, -13.0), (-20.6, -13.0), (-20.6, -16.2), (-5.4, -16.2), (-5.4, 8.8), (-15.4, 8.8), (-15.4, 17.9), (-19.3, 17.9), (-19.3, 20.72), (-30.57, 20.72)]
    w = b.walls(ring, z1=6.18, mat=CO, tint=OT, below=.7, name="low block"); b.flat_roof(ring, 4.72, "roof_membrane_grey", parapet=1.46, wall_mat=CO, coping=TOP, tint=225); parts.screens(b, 4.72); W, S, N = w[9], w[0], w[8]
    with N.on() as p:                                                                        # upright joints of the north wall as measured in the PAIS photographs C to E
        for x in (-24.13, -24.93, -25.73, -27.36, -28.97): rise(p, -19.3 - x, -12.7, 6.1, -.0130, .006, JM)
    # glass bays between piers on the court shared with PAIS
    v = lambda y: 20.72 - y
    for y0, y1 in ((-11.6, -6.3), (-4.9, .4), (1.8, 7.1)):
        W_ = y1 - y0
        for k in range(3):
            za = max(FL(k) + .95, -9) if k else -7.4; zb = FL(k) + 2.95 + .75
            if zb > 5: continue
            W.put(Glaz(W_, zb - za, cols=[(-W_ / 2 + 1.05, .06), (0, .07), (W_ / 2 - 1.05, .06)], rows=(.85,), pale=(), frame=WH, use="lab", depth=.35), v((y0 + y1) / 2), za)
    for f in (W, S, N, w[7]):
        with f.on() as p:
            for z in JW:
                if -13 < z < 5: [line(p, a, c, z, -.0135, h=.007, mat=JM) for a, c in free(f, z - .01, z + .01)]; [stain(p, a, c, z - .008) for a, c in free(f, z - .43, z)]; [seam(p, a, c, z) for a, c in free(f, z - .06, z + .02)]
            stain(p, 0, f.L, 6.17, h=1.42, dark=16); streaks(p, 0, f.L, 4.66, -.006, .5, 1.9, 9, f=f)
    b.note("Atwood Chemistry Center, low block: its glass bays between concrete piers are seen only through trees (PAIS photograph back_01); their number and division are a guess. The blank part to the north is as photographed.")
    return w


def build():
    b = Building("atwood", "Atwood Chemistry Center", osm=["way/167837145"], origin=(-241, 37), angle=35.0, floors=tuple(FL(k) for k in range(-1, 7))); b.thrift = "far"
    w = stucco(b); corner(b); wing(b); canopy(b); eaves(b, w); box(b); terrace(b); link(b); block(b); tower(b); low(b)
    b.shadow_box(XW, GX1, YS, -18, -8, 9.3); b.shadow_box(-5, WX, -28, 2, -4, 8.9)
    return b


RIMS = [('paver_herring', -212.89, -3.57, -3.56, 0.9), ('paver_herring', -217.4, -3.57, -0.4, 0.9), ('step_granite', -238.42, -8.01, 13.93, 3.3)]      # free edges found by tools/buildings/holes.py (material, x, height, z, length): they get a side
if __name__ == "__main__": from _quad_four import skirts; skirts(build(), RIMS).save(check="--check" in sys.argv)
