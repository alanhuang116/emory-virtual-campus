"""Donna and Marvin Schwartz Center for Performing Arts (Michael Dennis & Associates, 2003). Emory no. 3261, OSM way/51313299.

Frame: x runs to the right (east) along the stone front on North Decatur Road, x = 0 is its axis, y = 0 its wall face, y goes north through the two halls to the
colonnade on the Goizueta lawn, z = world height. Roof planes from the 2018 lidar; facades from ten bundle-adjusted photographs (poses/schwartz*.json), good to 1-3 cm on
the south front, 2-5 cm on the concert hall and the colonnade, about 10 cm on the west loggias; the wall behind the trees on the east side from one picture taken at night."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from kit import *

ST, SC, GR, MT, RF, WH, GL, SO = "limestone_large", "stucco_sand", "granite_brown", "bronze_dark", "roof_metal_dark", "paint_white", "glass_window", "paint_grey"
F0, F1 = 8.55, 12.50                                                     # floors
XW, XE, YB = -19.03, 19.10, 6.84                                         # south block
HX0, HX1, HY0, HY1, HA = -11.05, 11.17, 6.15, 54.20, .055                # concert hall: faces of its pilasters and its axis
WX, NY, AX = -31.65, 84.92, -12.567                                      # west wall, north wall, axis of the north entrance
ROWS = ((12.70, 13.165), (13.24, 16.02), (16.10, 16.81), (16.89, 17.29)) # rows of glass on the upper floor
HROW = ((21.34, 22.787), (22.852, 23.337), (23.402, 24.03))              # rows of glass in the hall
BASE = Profile(.035, -1.3).to(.035, -.025).to(.012, 0).to(0, 0)          # granite base, hung from its upper edge
FASCIA = Profile(-.10, -.34).to(0, -.34).to(0, -.075).to(.025, -.06).to(.025, .004).to(-.08, .014)
COPING = Profile(0, 0).to(.045, 0).to(.045, .125).to(-.30, .14)


# ------------------------------------------------------------------------------------------------ glazing
def rect(q, y): return [(q[0], y, q[2]), (q[1], y, q[2]), (q[1], y, q[3]), (q[0], y, q[3])]


def plate(p, out, y, holes, back, mat, glass=None, side=None, lod=FINE):
    """Board in the plane y with rectangular holes whose sides run `back` deep, glass at their bottom. side: depth to which its outer edges run back."""
    p.poly(rect(out, y), mat, holes=[rect(q, y)[::-1] for q in holes], lod=lod)
    for q in holes:
        I, B = rect(q, y), rect(q, y + back)
        for k in range(4): j = (k + 1) % 4; p.quad(I[k], I[j], B[j], B[k], mat, lod=lod)
        if glass: p.panes(q[:2], q[2:], y + back, glass, lod=lod)
    if side is not None: O, B = rect(out, y), rect(out, side); [p.quad(O[(k + 1) % 4], O[k], B[k], B[(k + 1) % 4], mat, lod=lod) for k in range(4)]


def merged(holes, gap=.13):
    """The lights of a window run together over thin bars and shrunk to the area of their glass: what one sees of them from afar."""
    from shapely.geometry import box
    from shapely.ops import unary_union
    g = unary_union([box(a - gap / 2, c - gap / 2, b + gap / 2, d + gap / 2) for a, b, c, d in holes]); out = []
    for q in getattr(g, "geoms", [g]):
        a, c, b, d = q.bounds; a, b, c, d = a + gap / 2, b - gap / 2, c + gap / 2, d - gap / 2; w, h = b - a, d - c; k = min(1, sum((q1 - q0) * (r1 - r0) for q0, q1, r0, r1 in holes if q0 > a - .01 and q1 < b + .01 and r0 > c - .01 and r1 < d + .01) / (w * h))
        i = (w + h - np.sqrt((w + h) ** 2 - 4 * w * h * (1 - k))) / 4; out.append((a + i, b - i, c + i, d - i))
    return out


class Lights(Window):
    """White metal glazing: one plate with any rectangular lights cut out, (x0, x1, z0, z1) from the middle and the sill."""
    eased = False
    def __init__(self, w, h, lights, *, back=.07, **kw): super().__init__(w, h, **kw); self.q, self.back = [tuple(q) for q in lights], back
    def _cells(self): a = np.array(self.q); return [(a[:, 0].min(), a[:, 1].max())], [(a[:, 2].min(), a[:, 3].max())]
    def inset2(self): return min((self.w * self.h - sum((b - a) * (d - c) for a, b, c, d in self.q)) * .5 / (2 * (self.w + self.h)), .16 * min(self.w, self.h))
    def fill(self, p, mat):
        o = (-self.w / 2, self.w / 2, 0, self.h); y = self.depth; plate(p, o, y, self.q, self.back, self.mat, self.glass); p.quad(*rect(o, y + .055), self.mat, lod=(1,)); [p.quad(*rect(q, y), self.glass, lod=(1,)) for q in (self.q if len(self.q) <= 24 else merged(self.q))]; self.far(p)     # the middle stage keeps the bars: they are seen from 60 m
    def far(self, p):
        c = self.cell(2)
        if c: p.quad(*rect(c, 0), self.glass, lod=FAR)


def cols(*xs, rows): """Lights from pairs of x, mirrored about the middle, for every row."""; return [(min(s * a, s * b), max(s * a, s * b), c, d) for a, b in xs for s in (-1, 1) for c, d in rows]


class Entry(Lights):
    """Glass doors in the same white frames. leaves: half width of the pair, post: where the side lights begin."""
    foot = foot_edge = False
    def __init__(self, w, h, leaf, *, head=2.36, side=(), trans=(), button=False, **kw):
        g = [(.27, .385), (.415, .965), (.995, head - .09)]; q = cols((.105, .195), (.225, leaf - .11), rows=g) + cols(*side, rows=[(.10, .385), (.415, .965), (.995, head - .02)]) + cols(*trans, rows=[(head + .10, h - .05)]); super().__init__(w, h, q, **{"depth": .16, "use": "lobby", **kw}); self.leaf_w, self.door_h, self.button = leaf, head, button
    def fill(self, p, mat):
        super().fill(p, mat); y, a, h = self.depth, self.leaf_w, self.door_h
        for x in (-a, 0, a): p.quad(*rect((x - .004, x + .004, 0, h), y - .002), "shadow_void", lod=FINE)
        p.quad(*rect((-a, a, h, h + .008), y - .002), "shadow_void", lod=FINE); p.box(-a - .04, a + .04, y - .05, y + .10, 0, .012, MT, skip="BD", lod=FINE)
        for s in (-1, 1):
            p.pipe([(s * .05, y, .84), (s * .05, y - .065, .84), (s * .05, y - .065, 1.29), (s * .05, y, 1.29)], .012, "aluminium", n=(6, 0, 0), caps=False, lod=FINE); [p.box(s * a - .010, s * a + .010, y - .016, y, z, z + .1, "aluminium", skip="B", lod=FINE) for z in (.2, 1.1, h - .3)]
        p.mark("door", 0, 0, 0, w=round(2 * a, 2), button=self.button, reader=True, glass=True, h=self.h)


class Bay(Lights):
    """Upper window of the stone front, heights from the foot of its field at 12.51: a white window standing forward in a deep slot, dark slits on both sides, a white
    board on top. The middle one has no board, the field with the name rests on it."""
    def __init__(self, half=1.47, hole=1.32, top=5.80, board=True): self.half, self.hole, self.board = half, hole, board; super().__init__(2 * half, top, cols((.0375, .9025), rows=[(a - 12.51, b - 12.51) for a, b in ROWS]), depth=.045, use="lobby")
    def cell(self, l): return super().cell(l) if l < 2 else (-1.12, 1.12, .3, 5.25 if self.board else 4.7)
    def fill(self, p, mat):
        H, a, e, T = self.h, self.half, self.hole, 5.43 if self.board else self.h; y, d = .045, .285; sl = [(1.10, e - .03, c, f) for *_, c, f in self.q[:4]]
        for s in (-1, 1):
            q = sorted((s * e, s * a)); p.quad(*rect((*q, 0, H), y), mat, lod=FINE); c = [(s * e, y, .11), (s * e, y, T), (s * e, d, T), (s * e, d, .11)]; p.quad(*(c if s > 0 else c[::-1]), mat, lod=FINE)
            out = (e, 1.07) if s > 0 else (-1.07, -e); plate(p, (min(out), max(out), .11, 4.92), d - .03, [(*sorted((s * u, s * v)), c, f) for u, v, c, f in sl], .03, WH, GL)
            c = [(s * 1.07, .03, .11), (s * 1.07, .03, 4.89), (s * 1.07, d, 4.89), (s * 1.07, d, .11)]; p.quad(*(c if s < 0 else c[::-1]), WH, lod=FINE)
        plate(p, (-1.07, 1.07, .11, 4.89), .03, self.q, .06, WH, GL); [p.quad(*rect((x - .003, x + .003, .11, 4.89), .028), "shadow_void", tint=128, lod=FINE) for x in (-.985, .985)]
        p.box(-a, a, -.03, d, 0, .11, mat, skip="B", lod=FINE)
        if self.board: p.quad(*rect((-e, e, T, H), y), mat, lod=FINE); p.box(-e, e, .015, d, 4.86, T, WH, skip="B", lod=FINE); p.box(-e, e, -.03, .015, 5.335, T, WH, skip="B", lod=FINE); p.box(-e, e, -.005, .015, 4.86, 4.915, WH, skip="B", lod=FINE)
        else: p.quad((-e, 0, T - .02), (-e, d, T - .02), (e, d, T - .02), (e, 0, T - .02), "shadow_void", lod=FINE)
        l = (1,); p.quad(*rect((-a, a, 0, H), .10), mat, lod=l); p.quad(*rect((-1.07, 1.07, .11, 4.89), .07), WH, lod=l); [p.quad(*rect(q, .05), GL, lod=l) for q in ((-.87, -.06, .24, 3.5), (.06, .87, .24, 3.5), (-.87, -.06, 3.62, 4.75), (.06, .87, 3.62, 4.75))]
        for s in (-1, 1): p.quad(*rect((*sorted((s * 1.09, s * (e - .02))), .19, 4.8), .09), GL, lod=l)
        if self.board: p.quad(*rect((-e, e, 4.89, T), .02), WH, lod=l); p.quad(*rect((-1.12, 1.12, 4.86, 5.25), 0), WH, lod=FAR)
        p.quad(*rect((-1.12, 1.12, .3, 4.86 if self.board else 4.7), 0), GL, lod=FAR)


def smallcaps(p, text, h, z, x0, x1, mat, y):
    """A line in small capitals between x0 and x1: h = height of the large letters."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    fp = FontProperties(family="STIXGeneral"); adv = lambda s, k: (TextPath((0, 0), s + "I", 100, prop=fp).get_extents().x1 - TextPath((0, 0), "I", 100, prop=fp).get_extents().x1) * k; runs, x = [], 0.0; big, small = 1.0, .78
    for ch in text: k = big if ch.isupper() or ch == "&" else small; c = ch.upper(); runs.append((c, k, x)); x += adv(c, k) if c != " " else 26
    s = (x1 - x0) / x
    for c, k, u in runs:
        if c != " ": w = TextPath((0, 0), c, 100, prop=fp).get_extents(); p.letters(c, h * k, mat, x=x0 + (u + w.x0 * k) * s, z=z, y=y, align="left", width=max(.004, (w.x1 - w.x0) * k * s))


# ------------------------------------------------------------------------------------------------ small parts
def spout(z0, z1, top=True):
    """Square brown downpipe in front of a wall, kinked back from the gutter at its head."""
    p = Part(); r = .07; y = -.10; pts = ([(0, -.20, z1), (0, -.20, z1 - .22), (0, y, z1 - .46)] if top else [(0, y, z1)]) + [(0, y, z0)]
    p.sweep(pts, Profile(-r, -r).to(r, -r).to(r, r).to(-r, r).to(-r, -r), MT, up=(0, -1, 0), lod=FINE, tol=(0, 0, 0), min_out=(0, 0, 0), caps=False); p.box(-r, r, y - r, 0, z0, z1, MT, skip="TDB", lod=(1,))
    for z in np.arange(z0 + 1.6, z1 - .8, 3.05): p.box(-r - .02, r + .02, y - r - .008, 0, z, z + .05, MT, skip="B", lod=FINE)
    return p


def sconce():
    """Wall lamp of the front: frosted cylinder under a flat hat."""
    p = Part(); p.box(-.09, .09, -.03, 0, .0, .30, "metal_panel_light", skip="B", lod=FINE)
    with p.at(0, -.16, 0, lod=FINE) as q: q.revolve(Profile(.075, -.10).to(.075, .16), "lamp_glow", n=(10, 0, 0), caps=True); q.revolve(Profile(.078, .16).to(.078, .28).to(.155, .29).to(.155, .315).to(0, .33), "metal_panel_light", n=(12, 0, 0), caps=False); q.poly([(np.cos(t) * .155, np.sin(t) * .155, .29) for t in np.linspace(0, 2 * np.pi, 13)[:-1]][::-1], "metal_panel_light")
    p.mark("light", 0, -.3, .05, light="wall"); return p


def slab(b, ring, z0, z1, mat, **kw): b.extrude(ring, z0, z1, mat, bottom=True, **{"tol": (0, 0, .1), **kw})


def facing_down(p, pts, mat, **kw):
    """A flat piece seen from below: turns the points the right way round by itself."""
    q = np.asarray(pts, float); a = (np.roll(q[:, 1], -1) * q[:, 0] - np.roll(q[:, 0], -1) * q[:, 1]).sum(); p.poly(q[::-1] if a > 0 else q, mat, **kw)


def gable_roof(b, x0, x1, y0, y1, z, pitch, walls, name, step=0.0):
    """Metal roof with its ridge along y, dark fascia all round and a sloping soffit back to the walls (x0, x1, y0, y1). step: spacing of the rafters below the long eaves."""
    r = b.roof([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z=z, pitch=pitch, gables=[0, 2], mat=RF, name=name, caps=False); b.sweep(r.rim(), FASCIA, MT, closed=True, min_out=(0, 0, 0), tol=(0, .02, .05)); k = np.tan(np.radians(pitch)); xm = (x0 + x1) / 2; H = lambda x: z + min(x - x0, x1 - x) * k - .335; a, c, d, e = walls
    for xe, xw in ((x0, a), (x1, c)):
        facing_down(b, [(xe, y0, H(xe)), (xw, y0, H(xw)), (xw, y1, H(xw)), (xe, y1, H(xe))], SO, tint=150)
        for y in np.arange(d + .5, e - .3, step) if step else ():
            for yy, s in ((y - .045, -1), (y + .045, 1)): q = [(xe, yy, H(xe) - .02), (xw, yy, H(xw) - .02), (xw, yy, H(xw) - .16), (xe, yy, H(xe) - .13)]; b.quad(*(q if (s < 0) == (xw < xe) else q[::-1]), SO, tint=128, lod=FINE)
            facing_down(b, [(xe, y - .045, H(xe) - .13), (xw, y - .045, H(xw) - .16), (xw, y + .045, H(xw) - .16), (xe, y + .045, H(xe) - .13)], SO, tint=128, lod=FINE)
    for ya, yb in ((y0, d), (e, y1)):
        for u, v in ((a, xm), (xm, c)): facing_down(b, [(u, ya, H(u)), (v, ya, H(v)), (v, yb, H(v)), (u, yb, H(u))], SO, tint=150)
    return r, H


# ------------------------------------------------------------------------------------------------ the stone front and its two ends
def south(b):
    w = b.walls([(XW, 0), (XE, 0), (XE, YB), (XW, YB)], z1=18.93, mat=ST, name="south"); S, E, N, W = w; u = lambda x: x - XW
    for f in (E, W): f.gable((3.42, 19.80)); f.put(Panel(.07, .36, "shadow_void", .05, lod2=False), 3.42, 19.05)
    r = b.roof([(-19.12, -.30), (19.19, -.30), (19.19, 7.14), (-19.12, 7.14)], z=19.20, pitch=13.70, gables=[1, 3], mat=RF, name="south roof", caps=False); b.sweep(r.rim(), FASCIA, MT, closed=True, min_out=(0, 0, 0), tol=(0, .02, .05)); b.quad((HX0, 3.42, 20.10), (HX1, 3.42, 20.10), (HX1, HY0, 20.10), (HX0, HY0, 20.10), RF)
    facing_down(b, [(-19.12, -.25, 18.87), (19.19, -.25, 18.87), (19.19, .02, 18.87), (-19.12, .02, 18.87)], MT); facing_down(b, [(-19.12, YB, 18.87), (19.19, YB, 18.87), (19.19, 7.1, 18.87), (-19.12, 7.1, 18.87)], MT)
    S.put(Panel(37.93, .35, MT, .07, lod2=False), 19.065, 18.58)                                                          # dark metal frieze with standing seams
    with S.on(0) as p:
        for x in np.arange(.60, 38, .98): p.box(x - .012, x + .012, .035, .07, 18.58, 18.93, MT, skip="BTD", lod=FINE)
    bay, mid = Bay(), Bay(1.52, 1.355, 4.92, False); slit = Lights(.31, 4.81, [(-.125, .125, a - 12.62, b0 - 12.62) for a, b0 in ROWS], depth=.23, back=.03, use="lobby")
    for x in (-16.60, -12.675, -8.775, -4.875, 4.875, 8.775, 12.675, 16.60): S.put(bay, u(x), 12.51, floor=F1)
    S.put(mid, u(0), 12.51, floor=F1); S.put(Panel(4.86, .88, ST, .045, lod2=False), u(0), 17.43); [S.put(slit, u(s * 2.255), 12.62, floor=F1) for s in (-1, 1)]
    with S.on(u(0), 0) as p: smallcaps(p, "Donna & Marvin Schwartz", .185, 17.97, -1.54, 1.61, "stucco_tan", .041); smallcaps(p, "Center for Performing Arts", .205, 17.655, -1.90, 1.93, "stucco_tan", .041)

    # ground floor
    g = Lights(1.72, 2.36, cols((.10, .81), rows=[(1.85, 2.31)]) + cols((.0375, .575), (.65, .81), rows=[(.06, 1.775)]), depth=.15, use="lobby"); side = Entry(1.86, 2.96, .845, trans=((.0375, .88),)); main = Entry(2.71, 2.96, .875, side=((1.06, 1.27),), trans=((.0375, .875), (1.06, 1.27)), button=True)
    for x in (-12.675, -8.775, 8.775, 12.675): S.put(g, u(x), 9.17, floor=F0); S.put(Panel(2.10, .40, ST, .03, lod2=False), u(x), 11.53)
    for x in (-4.875, 4.875): S.put(side, u(x), 8.57, floor=F0); S.put(Panel(2.10, .40, ST, .03, lod2=False), u(x), 11.53)
    S.put(main, u(0), 8.57, floor=F0); S.put(Panel(2.95, .40, ST, .03, lod2=False), u(0), 11.53); [S.put(Panel(2.12, 2.90, ST, .045, lod2=False), u(x), 9.03) for x in (-16.60, 16.60)]
    with S.on(u(.03), 11.62) as p: p.letters("1700", .19, "aluminium", raised=.03, y=.03, font="DejaVu Sans")
    w.zone(0, 8.98, GR, 52); w.band(8.98, BASE, GR, tint=52)
    lamp, pipe = sconce(), spout(8.3, 18.95)
    for x in (-6.87, -1.80, 1.80, 6.87):
        with S.on(u(x), 11.02) as p: p.put(lamp)
    for x in (-14.66, -2.93, 2.93, 14.66):
        with S.on(u(x)) as p: p.put(pipe)
    b.terrace([(-19.4, -2.05), (14.4, -2.05), (14.4, -.02), (-19.4, -.02)], 8.555, "step_concrete", wall_mat="step_concrete", below=.6, coping=False); [b.box(x - w2, x + w2, -1.42, -.22, 8.55, 8.566, "sign_dark", skip="DB", bevel=0, lod=FINE) for x, w2 in ((-4.875, .95), (0, .95), (4.875, .95))]   # walk of concrete, black mats: photo 011
    canopy(b); return w


def canopy(b):
    """Thin metal roof over the three doors, hung on four stainless rods."""
    a, d = 7.15, 1.64; U = [(-a, 0), (-a, -d), (a, -d), (a, 0)]; b.sweep(U, Profile(0, 12.10).to(0, 12.255).to(.028, 12.275).to(.028, 12.31).to(.055, 12.325).to(.055, 12.37).to(-.25, 12.385), MT, caps=False, min_out=(0, 0, 0), tol=(0, .02, .1)); b.poly([(x, y, 12.38) for x, y in U[1:3] + [U[3], U[0]]], MT); facing_down(b, [(x, y, 12.10) for x, y in U], MT, tint=140)
    for x in np.linspace(-a, a, 25)[1:-1]: b.quad((x + .004, 0, 12.098), (x + .004, -d, 12.098), (x - .004, -d, 12.098), (x - .004, 0, 12.098), "shadow_void", lod=FINE)
    for x in (-5.7, -3.9, -1.0, 1.0, 3.9, 5.7): t = np.arange(8) * np.pi / 4; b.poly(np.c_[x + np.cos(t) * .07, -.85 + np.sin(t) * .07, np.full(8, 12.095)][::-1], "lamp_glow", lod=FINE); b.mark("light", x, -.85, 12.0, d=(0, 0, -1), light="canopy")
    for x in (-6.81, -1.82, 1.82, 6.81):
        b.box(x - .12, x + .12, -.03, 0, 16.66, 17.04, "aluminium", skip="B", lod=FINE); b.box(x - .035, x + .035, -.12, -.03, 16.80, 16.90, "aluminium", lod=FINE); b.box(x - .24, x + .24, -d + .02, -d + .24, 12.38, 12.41, MT, skip="D", lod=FINE); b.box(x - .03, x + .03, -d + .10, -d + .18, 12.41, 12.52, "aluminium", skip="D", lod=FINE)
        b.pipe([(x, -d + .14, 12.50), (x, -.085, 16.85)], .012, "aluminium", n=(6, 3, 0), caps=False)


def ends(b, w):
    """The white glass bays at both ends of the stone front."""
    S, E, N, W = w; rows = [(a, c) for a, c in ROWS[:3]] + [(16.89, 17.52)]
    # west: a box on a corbel over the side door
    x0, y0, y1 = -19.93, 1.48, 5.20; q = b.walls([(XW, y1), (x0, y1), (x0, y0), (XW, y0)], z1=17.62, z0=12.53, mat=WH, closed=False, name="west bay", collide=False); L = lambda c, rr=rows: [(y1 - e - (y1 - y0) / 2, y1 - a - (y1 - y0) / 2, r0 - 12.53, r1 - 12.53) for a, e in c for r0, r1 in rr]
    q[1].put(Lights(3.72, 5.09, L([(1.56, 1.84), (2.03, 2.88), (2.95, 3.08), (3.25, 3.40), (3.47, 4.41), (4.50, 4.88)]), depth=.0, use="lobby"), 1.86, 12.53, floor=F1)
    for f, u in ((q[2], .285), (q[0], .615)): f.put(Lights(.23, 4.90, [(-.095, .095, r0 - 12.63, r1 - 12.63) for r0, r1 in rows], depth=.0, use="lobby"), u, 12.63, floor=F1)
    for ring, a, c in (([(-20.0, .46), (XW, .46), (XW, 5.32), (-20.0, 5.32)], 12.10, 12.40), ([(-20.06, .40), (XW, .40), (XW, 5.38), (-20.06, 5.38)], 12.40, 12.53), ([(-20.77, 1.40), (XW, 1.40), (XW, 5.02), (-20.77, 5.02)], 17.62, 17.98), ([(-20.37, .47), (XW, .47), (XW, 1.40), (-20.37, 1.40)], 17.62, 17.98), ([(-20.40, 5.02), (XW, 5.02), (XW, 5.95), (-20.40, 5.95)], 17.62, 17.98)): slab(b, ring, a, c, WH)
    b.extrude([(-19.565, .53), (XW, .53), (XW, 1.38), (-19.565, 1.38)], 12.53, 17.62, ST, top=False); n = W.recess(Void(2.55, 2.93, depth=.80, passage=False), YB - 4.20, 8.55); m = n.L / 2; b.box(XW - .02, XW + .80, 2.925, 5.475, 7.9, 8.553, "step_concrete", skip="D", bevel=0)
    n.put(Entry(1.86, 2.93, .845, trans=((.0375, .88),)), m, 8.55, floor=F0)
    with W.on(YB - 4.20) as p: p.box(-1.27, 1.27, -.02, .30, 11.10, 11.60, ST, skip="B", lod=FINE); p.letters("BOX OFFICE LOBBY", .13, "stucco_tan", z=11.28, y=-.024)
    # east: pier, slit and a canted bay standing on stone
    A, B, C, D = (20.27, 1.40), (20.81, 3.59), (20.02, 5.0), (XE, 5.5); q = b.walls([(XE, .53), (20.12, .53), A, B, C, D], z1=17.63, mat=ST, closed=False, name="east bay"); b.shadow_box(XE, 20.3, .6, 5.0, 8, 17.6)
    q[0].put(Lights(.22, 4.60, [(-.085, .085, r0 - 12.67, r1 - 12.67) for r0, r1 in ROWS], depth=.10, use="lobby"), .32, 12.67, floor=F1); K = q[2].L; hi = rows; lo = [(11.42, 13.165)] + rows[1:]
    q[2].put(Lights(1.66, 6.30, [(.585 + .03 - 1.415, .944 - 1.415, *(c - 11.33 for c in r)) for r in hi] + [(1.127 - 1.415, 1.898 - 1.415, *(c - 11.33 for c in r)) for r in lo], depth=.04, use="lobby"), 1.415, 11.33, floor=F1)
    M = q[3].L; q[3].put(Lights(M - .16, 6.30, [(x0, x1, *(c - 11.33 for c in r)) for r in lo for x0, x1 in ((-M / 2 + .30, -.05), (.05, M / 2 - .30))], depth=.04, use="lobby"), M / 2, 11.33, floor=F1)
    slab(b, [(XE, .47), (20.32, .47), (20.32, 1.43), (21.47, 1.44), (22.0, 3.61), (20.75, 5.65), (XE, 6.1)], 17.63, 18.0, WH); b.box(XE, 20.18, .47, 1.3, 17.34, 17.63, ST, skip="BLTD", lod=MID); q.zone(0, 8.98, GR, 52); q.band(8.98, BASE, GR, tint=52)


# ------------------------------------------------------------------------------------------------ concert hall
def hall(b):
    d = .25; foot = b.walls([(HX0, HY0), (HX1, HY0), (HX1, HY1), (HX0, HY1)], z1=21.22, z0=17.3, mat=SC, name="hall foot", collide=False); w = b.walls([(HX0 + d, HY0 + d), (HX1 - d, HY0 + d), (HX1 - d, HY1 - d), (HX0 + d, HY1 - d)], z1=[25.30, 25.80, 25.30, 25.80], z0=21.10, mat=SC, name="hall", collide=False); S, E, N, W = w
    sill = dict(h=.085, out=.275, ext=.0, mat=WH); R = [(a - 21.30, c - 21.30) for a, c in HROW]; op = lambda width, q: Lights(width, 3.12, q, depth=.07, sill=sill, use="hall")
    long = op(2.81, cols((.0625, .205), (.235, 1.355), rows=R[:2]) + cols((.0415, 1.355), rows=R[2:])); two = op(1.95, cols((.0625, .925), rows=R[:2]) + cols((.0415, .925), rows=R[2:])); one = lambda width: op(width, [(-width / 2 + .20, width / 2 - .20, *r) for r in R]); mid = op(4.46, cols((.0625, .205), (.235, 1.19), (1.65, 2.17), rows=R[:2]) + cols((.0415, 1.19), (1.65, 2.17), rows=R[2:]))
    grooves = {}
    def side(f, c, wins, wrap):
        """Windows (centre, opening), piers between them from the foot to 24.42, then the white entablature that steps forward over the piers."""
        L = f.L; e = [0.0]
        for u, o in wins: f.put(o, u, 21.30, floor=17.6); e += [u - o.w / 2, u + o.w / 2]
        e.append(L); br = []
        for k, (u0, u1) in enumerate(zip(e[0::2], e[1::2])):
            wr = (d if u0 == 0 else 0, d if u1 == L else 0); wr = wr if wrap else (0, 0); q = f.pier(u0, u1, 21.22, 24.36, d, wrap=wr, top=True); br.append((f, u0, u1, .045)); v = (u0 + u1) / 2
            if wrap or 0 < k < len(e) // 2 - 1:
                if u1 - u0 > .7: g = q.front_side; g.put(Panel(.045, 2.83, "shadow_void", .05, lod2=False), g.u_of(*f.point(v + (-.2 if u0 == 0 else .2 if u1 == L else 0), d)), 21.30)
            with f.on(v) as p: h = (u1 - u0) / 2 + .03; x0, x1 = -h - (d if u0 == 0 else 0), h + (d if u1 == L else 0); p.box(x0, x1, -d - .03, 0, 24.36, 24.42, SC, skip="B", lod=FINE, bevel=0)
            if f is S:
                with f.on(v) as p:
                    for x in ((-.35, .35) if u1 - u0 > .9 else (0,)): p.box(x - .05, x + .05, -.22, -.10, 24.42, 24.56, MT, skip="D", lod=FINE); p.mark("light", x, -.2, 24.6, d=(0, -.4, 1), light="spot")
        return br
    c = HA - HX0 - d; X = lambda *xs: [(c + x, o) for x, o in xs]; br = side(S, c, X((-9.71, one(.96)), (-6.965, two), (-4.465, two), (0, mid), (4.465, two), (6.965, two), (9.71, one(.96))), True); br += side(N, c, X((-8.6, two), (-4.4, one(1.2)), (0, mid), (4.4, one(1.2)), (8.6, two)), True)
    y = [9.53 + 4.145 * k + 1.405 for k in range(10)]
    for f in (E, W): U = lambda v: f.u_of(0, v); br += side(f, 0, sorted([(U(v), long) for v in y] + [(U(7.75), one(1.10)), (U(51.65), one(1.10))], key=lambda t: t[0]), False); g = foot[f.i]; [g.put(Panel(2.25, 2.30, SC, .05, lod2=False), g.u_of(0, v), 18.25) for v in y]
    ent = Profile(0, 0).to(.05, 0).to(.05, .05).to(.02, .06).to(.02, .34).cyma(.05, .07, True, 2).to(.09, .43).to(.09, .50).to(0, .54); w.band(24.42, ent, WH, breaks=br, across=True, tol=(0, .03, .2))
    for f in (S, N): f.zone(24.94, 25.4, MT)
    r, H = gable_roof(b, -12.42, 12.60, 5.53, 55.10, 25.60, 14.57, (HX0 + d, HX1 - d, HY0 + d, HY1 - d), "hall roof", 1.036)
    k = np.tan(np.radians(14.57)); T = lambda x: 25.60 + (12.51 - abs(x)) * k - .335                                       # underside of the roof on both sides of the ridge
    for f in (S, N):
        with f.on(c + (.035 if f is S else -.035)) as p:
            y0, y1, a, e = -.32, -.20, 9.70, 11.0; p.poly([(-a, y0, 25.28), (a, y0, 25.28), (a, y0, T(a)), (0, y0, T(0)), (-a, y0, T(a))], SC); p.quad((-a, 0, 25.28), (a, 0, 25.28), (a, y0, 25.28), (-a, y0, 25.28), SO, tint=140)
            for s in (-1, 1): q = sorted((s * a, s * e)); p.poly([(q[0], y1, 25.14), (q[1], y1, 25.14), (q[1], y1, T(q[1])), (q[0], y1, T(q[0]))], SC); p.quad((q[0], 0, 25.14), (q[1], 0, 25.14), (q[1], y1, 25.14), (q[0], y1, 25.14), SO, tint=140); z = [(s * e, y1, 25.14), (s * e, .3, 25.14), (s * e, .3, T(e)), (s * e, y1, T(e))]; p.quad(*(z if s > 0 else z[::-1]), SC); z = [(s * a, y0, 25.28), (s * a, y1, 25.28), (s * a, y1, T(a)), (s * a, y0, T(a))]; p.quad(*(z if s > 0 else z[::-1]), SC, lod=FINE)
    pipe = spout(17.6, 25.2, False)
    for f in (E, W):
        for v in (21.0, 37.7):
            with foot[f.i].on(foot[f.i].u_of(0, v)) as p: p.put(pipe)
    return foot


# ------------------------------------------------------------------------------------------------ low block, its flat roof and the north hall
def low(b):
    # east: sunk fields with the windows of the practice rooms
    xe, yn = 19.05, 61.65; bx = [(21.32, 48.10), (24.10, 60.30)]; E = b.walls([(xe, YB), (xe, 48.10), *bx, (22.9, 60.30), (22.9, 62.50), (xe, 62.50), (xe, yn), (8.23, yn)], z1=17.85, mat=SC, closed=False, name="east"); f = E[0]
    win = Lights(2.21, 3.95, cols((.0375, .675), (.805, .995), rows=[(.42, .895), (.985, 3.19), (3.25, 3.70)]), depth=.10, use="classroom", extra=lambda p: p.box(-1.10, 1.10, .03, .10, 3.88, 3.95, WH, skip="B", lod=FINE))
    for k in range(-2, 9):
        y = 15.87 + 3.465 * k + 1.225; n = f.recess(Void(2.45, 5.25, depth=.10, passage=False), y - YB, 11.43)
        if k > 0: n.put(win, n.L / 2, 12.02, floor=11.6)
    E.zone(0, 11.43, ST); E.zone(0, 9.0, GR, 52); E.band(9.0, BASE, GR, tint=52); q = E[7]; up = Lights(1.10, 2.90, cols((.0375, .47), rows=[(.06, .55), (.62, 2.84)]), depth=.12, use="classroom")
    slim = Lights(.62, 2.90, [(-.27, .27, .06, .55), (-.27, .27, .62, 2.84)], depth=.12, use="classroom")
    for x, o in ((9.6, up), (11.15, slim), (12.75, slim), (14.35, up), (15.95, slim)): q.put(o, q.u_of(x, 0), 12.75, floor=F1)
    b.walls([(22.9, 60.30), (24.10, 60.30), (24.76, 63.20), (22.9, 63.20)], z1=16.1, mat=SC, name="north-east lobby"); b.box(22.86, 24.80, 60.2, 63.25, 16.1, 16.25, MT, skip="D")
    with b.at(23.85, 63.20, 8.80, rot=180) as p: door = Door(1.05, 2.20, leaves=1, leaf=Leaf("p", (), stile=.10, handle="lever", hmat="aluminium"), mat="paint_grey", depth=.08, use="office")
    b._walls[-1][2].put(door, b._walls[-1][2].u_of(23.85, 63.2), 8.82, floor=8.8)

    # west wall: stucco over stone, slots with lamps above them
    path = [(WX, NY), (WX, 64.0), (-33.0, 62.0), (-33.0, 59.0), (WX, 56.9), (WX, 32.90)]; W = b.walls(path, z1=[17.85, 17.85, 17.85, 17.85, 17.85], mat=SC, closed=False, name="west"); W.zone(0, 11.65, ST, 134); W.zone(0, 9.15, GR, 52); W.band(9.15, BASE, GR, tint=52); W.band(11.65, Profile(0, 0).to(.05, 0).to(.05, .12).to(0, .16), ST)
    slot = Lights(.25, 1.70, [(-.075, .075, .05, 1.65)], depth=.16, back=.03, use="office"); lamp = sconce()
    for y in (80.10, 76.20, 72.30, 68.40, 52.80, 48.90, 45.0, 37.20, 33.30):
        g = W[0] if y > 64 else W[4]; g.put(slot, g.u_of(0, y), 9.20, floor=F0)
        with g.on(g.u_of(0, y), 11.0) as p: p.put(lamp)
    g = W[0]; g.put(Panel(.42, 1.87, ST, .05, lod2=False), g.u_of(0, 83.76), 9.16); g.put(Panel(2.05, 6.05, SC, .05, lod2=False), g.u_of(0, 83.72), 11.84)
    with g.on(g.u_of(0, 83.72)) as p: p.box(-.175, .175, -.0, .05, 16.87, 17.89, SC, skip="B", lod=FINE)
    g = W[4]; g.put(Door(1.95, 2.20, leaves=2, leaf=Leaf("p", (), stile=.10, handle="lever", hmat="aluminium"), mat="paint_grey", depth=.10, use="office"), g.u_of(0, 41.5), 8.565, floor=F0)
    with g.on(g.u_of(0, 41.5), 11.0) as p: p.put(lamp)

    # joints of the stucco: one level line 0.9 m under the coping, upright ones between the lamps (photo 031: z 16.93, y 77.95; the others repeat it)
    def joint(q, u0, u1, z0, z1):
        with q.on(0, 0) as p: p.quad((u0, -.004, z0), (u1, -.004, z0), (u1, -.004, z1), (u0, -.004, z1), SC, tint=62, lod=MID)
    for k, q in enumerate(W): joint(q, 2.92 if k == 0 else 0, q.L, 16.918, 16.942)
    for y in (82.0, 77.95, 70.35, 50.85, 43.05, 35.25): q = W[0] if y > 64 else W[4]; u = q.u_of(0, y); joint(q, u - .011, u + .011, 11.82, 17.80)

    # upper walls behind the two loggias
    U = b.walls([(WX, 32.90), (-14.4, 32.90), (-14.4, YB)], z1=17.85, z0=13.1, mat=SC, closed=False, name="upper", collide=False); s, t = U
    win = Lights(1.62, 2.18, cols((.03, .52), (.60, .75), rows=[(.22, 1.64)]), depth=.12, use="office", extra=lambda p: p.box(-.81, .81, -.02, .12, 1.70, 2.18, WH, skip="B", lod=FINE), sill=dict(h=.07, out=.04, ext=.0, mat=WH))
    for x in (-19.06, -16.21): s.put(win, s.u_of(x, 0), 14.09, floor=13.5)
    for x in (-22.81, -26.25, -29.70): s.put(Panel(3.1, 2.28, SC, .05, lod2=False), s.u_of(x, 0), 14.06)
    with s.on(s.u_of(-20.58, 0)) as p: p.put(spout(13.6, 17.9, False))

    # flat roof, copings
    ring = [(-14.4, YB), (xe, YB), (xe, 48.10), *bx, (22.9, 60.30), (22.9, 62.50), (xe, 62.50), (xe, yn), (8.23, yn), (8.23, NY), *path[:5], (WX, 32.90), (-14.4, 32.90)]; m = 54.0
    b.poly([(x, y, 17.55) for x, y in [(-14.4, YB), (0, YB), (0, m), (8.23, m), (8.23, NY), *path[:5], (WX, 32.90), (-14.4, 32.90)]], "roof_gravel", tint=150)            # beige gravel in the west, a greyer sheet along the east side (photograph of 2025)
    b.poly([(x, y, 17.55) for x, y in [(0, YB), *ring[1:10], (8.23, m), (0, m)]], "roof_membrane_grey", tint=150)
    for q, m_ in ((ring[1:10] + [(8.23, 63.90)], "roof_membrane_grey"), ([(8.23, NY), *path[:5], (WX, 32.9), (-14.4, 32.9), (-14.4, YB)], "roof_gravel")): b.sweep(q, COPING, MT, z=17.85, tol=(0, 0, 0), min_out=(0, 0, 0)); b.sweep(q, Profile(-.29, .13).to(-.29, -.32), m_, z=17.85, tint=120, caps=False, bevel=0, tol=(0, 0, 0), min_out=(0, 0, 0))      # the second: the roofing turned up behind the coping
    for x0, x1, y0, y1 in ((-14.4, 19, YB, 60), (WX, 8, 33, NY)): b.shadow_box(x0, x1, y0, y1, 8, 17.8)

    # the two low gabled strips over the corners
    for x0, x1, y0, y1, nm in ((WX, -17.70, 82.05, NY, "nw"), (WX, -14.05, 32.90, 35.95, "sw")):
        q = b.walls([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z1=18.12, z0=17.4, mat=SC, name="strip " + nm, collide=False, shadow=False); e = .28; k = 11.4; [q[i].gable(((y1 - y0) / 2, 18.12 + np.tan(np.radians(k)) * (y1 - y0) / 2)) for i in (1, 3)]
        r = b.roof([(x0 - .12, y0 - e), (x1 + .12, y0 - e), (x1 + .12, y1 + e), (x0 - .12, y1 + e)], z=18.36, pitch=k, gables=[1, 3], mat=RF, name="strip roof " + nm, caps=False); b.sweep(r.rim(), Profile(-.06, -.26).to(0, -.26).to(0, -.03).to(.02, .0).to(-.05, .01), MT, closed=True, min_out=(0, 0, 0), tol=(0, .02, .05)); facing_down(b, [(x0 - .1, y0 - e, 18.11), (x1 + .1, y0 - e, 18.11), (x1 + .1, y1 + e, 18.11), (x0 - .1, y1 + e, 18.11)], MT)
        for x in np.linspace(x0 + .4, x1 - .4, 4): b.pipe([(x, (y0 + y1) / 2, r.top - .02), (x, (y0 + y1) / 2, r.top + .42)], .008, "aluminium", n=(3, 0, 0), caps=False, lod=FINE)
    return E


def north(b):
    x0, x1 = -8.08, 8.23; A = b.walls([(x1, 61.65), (x1, NY)], z1=17.85, mat=SC, closed=False, name="north hall east"); A[0].gable((2.25, 17.85), (2.25, 20.92), (A[0].L, 20.92)); G = b.walls([(x1, NY - .12), (x0, NY - .12), (x0, 63.90), (x1, 63.90)], z1=[20.72, 20.95, 20.72, 20.95], z0=17.4, mat=SC, name="north hall", collide=False)
    A.zone(0, 11.65, ST, 134); A.zone(0, 9.0, GR, 52); A.band(9.0, BASE, GR, tint=52); r, H = gable_roof(b, -9.41, 9.55, 63.50, 85.26, 20.70, 14.45, (x0, x1, 63.90, NY - .12), "north hall roof"); m = (x0 + x1) / 2
    for f in (G[0], G[2]): f.gable((0, H(x1) + .02), (f.L / 2, H(.07) + .02), (f.L, H(x0) + .02))
    with G[0].on(0) as p: [p.box(x1 - x - .008, x1 - x + .008, -.003, .0, 18.0, z, "sign_dark", skip="BTD", lod=FINE) for x, z in ((4.69, 21.6), (-4.55, 21.6))]
    for v in (3.45, A[0].L - .35):
        with A[0].on(v) as p: p.put(spout(8.2, 20.6, False))
    A[0].put(Lights(.85, 1.35, [(-.37, .37, .06, 1.29)], depth=.10, use="stair"), 1.95, 14.95)                                              # small window beside the corner, photograph of 2024

    # back wall of the colonnade
    N = b.walls([(x1, NY), (WX, NY)], z1=17.85, mat=ST, closed=False, name="north", tint=134)[0]; u = lambda x: x1 - x; N.zone(15.25, 18, SC); fl = 8.49
    w1 = Lights(1.40, 2.62, cols((.0375, .43), (.49, .65), rows=[(.08, .48), (.55, 2.10), (2.18, 2.57)]), depth=.12, use="classroom")
    for x in (3.46, -2.35, -19.87, -22.79, -25.70, -28.60): N.put(w1, u(x), 8.62 if x > -8 else 8.56, floor=fl)
    for x in (6.37, 3.46, .56, -2.35, -5.26, -8.20, -16.95, -19.87, -22.79, -25.70, -28.60): N.put(Panel(1.95, 2.60, SC, .02, lod2=False), u(x), 11.55)
    n = N.recess(Void(5.36, 3.0, depth=.65, passage=False), u(AX), 8.47); b.box(AX - 2.68, AX + 2.68, NY - .65, NY - .02, 7.8, 8.473, "paver_brick", skip="D", bevel=0); n.put(Entry(5.20, 2.95, 1.09, head=2.24, side=((1.45, 2.02), (2.09, 2.52)), trans=((.0375, 1.10), (1.45, 2.02), (2.09, 2.52)), button=True, depth=.05), n.L / 2, 8.47, floor=8.47)
    with N.on(u(AX)) as p: p.box(-2.70, 2.70, -.03, 0, 11.47, 12.60, ST, skip="B", tint=134, lod=MID); smallcaps(p, "Donna & Marvin Schwartz", .185, 12.10, -1.58, 1.58, "sign_dark", -.034); smallcaps(p, "Center for Performing Arts", .205, 11.77, -1.93, 1.93, "sign_dark", -.034)
    N.put(Lights(5.50, 2.62, [(a, e, c, d) for a, e in ((-2.62, -2.06), (-1.70, -.82), (-.74, .74), (.82, 1.70), (2.06, 2.62)) for c, d in ((.08, .42), (.50, 2.54))], depth=.18, use="lobby"), u(AX), 12.70, floor=F1); N.zone(0, 9.0, GR, 52); N.run.band(9.0, BASE, GR, tint=52)

    # piers, necks, trusses
    off = (-18.532, -17.471, -14.592, -11.669, -8.767, -5.840, -2.949, -1.741, 1.741, 2.949, 5.840, 8.767, 11.669, 14.592, 17.471, 20.412); yf = 88.056; hw, dp, nk = .472, .615, .225; P = Part(); P._tint = 134; P.box(-hw, hw, 0, dp, 7.2, 14.43, ST, skip="D"); P.box(-hw - .02, hw + .02, -.02, dp + .02, 14.43, 14.49, ST, skip="D", bevel=0, lod=FINE); P.box(-nk, nk, .08, dp - .08, 14.49, 15.26, ST, skip="TD"); P.sweep([(-hw, dp), (-hw, 0), (hw, 0), (hw, dp)], BASE, GR, z=9.0, closed=True, tint=52, lod=FINE); P.box(-hw - .035, hw + .035, -.035, dp + .035, 7.7, 9.0, GR, skip="TD", tint=52, bevel=0, lod=(1,)); P.collide_box(-hw, hw, 0, dp, 7.2, 12)
    for k in range(16):
        if k not in (1, 7, 9): b.shadow_box(AX + off[k] - hw, AX + off[k + (k in (0, 6, 8))] + hw, yf - dp, yf, 7.2, 14.4)      # three pairs stand close together
    pipe = spout(7.6, 15.4, False); gaps = list(zip(off[:-1], off[1:]))
    for k, o in enumerate(off):
        with b.at(AX + o, yf, 0, rot=180) as p:
            p.put(P)
            if k in (1, 4, 11, 15): p.put(pipe)
        if k in (1, 3, 5, 10, 12, 14): b.mark("light", AX + o, yf - dp - .2, 11.2, d=(0, -1, 0), light="wall")
        if k in (1, 3, 5, 10, 12, 14):
            with b.at(AX + o, yf - dp, 11.0) as p: p.put(sconce(), marks=False)
    for a, e in gaps:
        x0_, x1_ = AX + a + nk, AX + e - nk; ym = yf - dp / 2; L = x1_ - x0_; T = lambda pts, w=.05, h=.05: b.bar(pts, w, h, WH, caps=False, lod=FINE); T([(x0_, ym, 14.52), (x1_, ym, 14.52)], .09, .05)
        if L > 1.2: xm = (x0_ + x1_) / 2; T([(x0_, ym, 15.22), (xm, ym, 14.57)]); T([(xm, ym, 14.57), (x1_, ym, 15.22)]); T([(xm, ym, 14.55), (xm, ym, 15.25)], .04, .04); b.box(xm - .11, xm + .11, ym - .012, ym + .012, 14.50, 14.66, WH, lod=FINE)

    # pent roof with its fascia and soffit
    for x0, x1 in ((-31.86, -31.60), (8.20, 8.43)): b.quad((x0, NY, 15.25), (x1, NY, 15.25), (x1, NY, 16.74), (x0, NY, 16.74), MT)      # back of the roof where it stands out beside the wall
    a, c, ye = -31.86, 8.43, 88.48; zr, ze = 16.74, 15.93; b.quad((c, ye, ze), (a, ye, ze), (a, NY, zr), (c, NY, zr), RF, uv=np.array([(0, 0), (c - a, 0), (c - a, 3.7), (0, 3.7)])); facing_down(b, [(a, NY, 15.26), (c, NY, 15.26), (c, ye - .05, 15.26), (a, ye - .05, 15.26)], SC)
    b.sweep([(c, NY, 0), (c, ye, 0), (a, ye, 0), (a, NY, 0)][1:3], Profile(-.12, 15.25).to(0, 15.25).to(0, 15.78).to(.03, 15.80).to(.03, 15.935).to(-.06, 15.94), MT, tol=(0, .02, .05), min_out=(0, 0, 0))
    for x, s in ((a, -1), (c, 1)): q = [(x, NY, 15.25), (x, ye, 15.25), (x, ye, ze), (x, NY, zr)]; b.poly(q if s > 0 else q[::-1], MT)
    b.shadow_box(a, c, NY, ye, 15.3, 16.2)
    with N.on(0) as p: [p.box(x1 - x - .07, x1 - x + .07, -.14, 0, 16.7, 17.9, MT, skip="BTD", lod=MID) for x in (-10.74, -15.06, -21.69, -28.77)]
    # attic over the entrance, its raised copings and the little stair turret
    a, c, m, ya, z0, z1, z2 = -16.35, -9.5, -12.93, 82.5, 17.5, 18.10, 18.40
    b.poly([(a, ya, z0), (c, ya, z0), (c, ya, z1), (m, ya, z2), (a, ya, z1)], SC); b.poly([(c, NY - .02, z0), (a, NY - .02, z0), (a, NY - .02, z1), (m, NY - .02, z2), (c, NY - .02, z1)], SC)
    b.quad((a, NY, z0), (a, ya, z0), (a, ya, z1), (a, NY, z1), SC); b.quad((c, ya, z0), (c, NY, z0), (c, NY, z1), (c, ya, z1), SC); b.quad((a, ya, z1), (m, ya, z2), (m, NY, z2), (a, NY, z1), "roof_membrane"); b.quad((m, ya, z2), (c, ya, z1), (c, NY, z1), (m, NY, z2), "roof_membrane")
    for u0, u1, z in ((-12.16, -8.98, 18.13), (-16.35, -13.80, 18.13)): b.box(u0, u1, NY - .30, NY + .05, 17.80, z, MT, lod=MID)
    t = np.radians(np.linspace(-52, 52, 9)); R = 1.0; arc = np.c_[-12.98 + np.sin(t) * R, NY - np.cos(t[0]) * R + np.cos(t) * R]; body = np.r_[[arc[-1]], arc[::-1][1:], [(arc[0][0], NY - .4), (arc[-1][0], NY - .4)]]; b.extrude(body, 16.3, 18.12, SC, top=False); b.extrude(offset_ring(body, .05), 18.12, 18.27, WH, bottom=True)
    t = np.arange(16) * np.pi / 8; disc = lambda r, z: [(-12.98 + r * np.cos(a_), 84.20 + r * np.sin(a_), z) for a_ in t]
    for l, k in ((MID, 1), (FAR, 2)): O, I, B, J = disc(1.20, 18.50)[::k], disc(.66, 18.50)[::k], disc(1.20, 18.05)[::k], disc(.66, 18.43)[::k]; b.poly(O, WH, holes=[I[::-1]], lod=l); [b.quad(B[i], B[(i + 1) % len(B)], O[(i + 1) % len(B)], O[i], WH, lod=l) for i in range(len(B))]; b.poly(J, "roof_membrane_grey", lod=l)
    top = arc[:, 1].max(); b.quad((-12.78, top + .012, 16.83), (-13.18, top + .012, 16.83), (-13.18, top + .012, 17.36), (-12.78, top + .012, 17.36), WH, lod=FINE); b.quad((-12.82, top + .016, 16.87), (-13.14, top + .016, 16.87), (-13.14, top + .016, 17.32), (-12.82, top + .016, 17.32), "glass_dark", lod=FINE)

    # floor of the colonnade; five steps at its west end, where the drive is lower
    ys, yn = NY - .02, yf + .05; F = [(-30.0, 8.49), (-11.0, 8.49), (2.0, 8.655), (8.35, 8.655)]
    for (p0, z0), (p1, z1) in zip(F[:-1], F[1:]): q = [(p0, ys, z0), (p1, ys, z1), (p1, yn, z1), (p0, yn, z0)]; b.quad(*q, "paver_brick", uv=np.array([(p0, ys), (p1, ys), (p1, yn), (p0, yn)])); b.collide_quad(*q); q = [(p1, yn, z1), (p0, yn, z0), (p0, yn, 7.3), (p1, yn, 7.3)]; b.quad(q[3], q[2], q[1], q[0], GR, tint=52)
    b.quad((8.35, ys, 7.6), (8.35, yn, 7.6), (8.35, yn, 8.655), (8.35, ys, 8.655), GR, tint=52); y1 = yf - dp
    with b.at(-30.0, (NY + y1) / 2, 8.49, rot=-90) as p: p.steps(y1 - NY - .04, 5, .15, .33, "step_concrete", below=.6); p.handrail([(y1 - NY) / 2 * np.array([1, 0, 0]) + (-.12, -.1, 0), (y1 - NY) / 2 * np.array([1, 0, 0]) + (-.12, -1.42, -.60)], end=.3, mat="paint_black")
    return N


# ------------------------------------------------------------------------------------------------ the loggias round the terrace
def loggias(b):
    xf, yf = -17.90, 28.45; w = b.walls([(WX, 32.90), (WX, yf), (xf, yf), (xf, YB)], z1=13.10, mat=ST, closed=False, name="loggia", tint=134); V, S, W = w
    glass = Lights(2.0, 3.74, [(-.74, .74, 2.85, 3.69)] + cols((.80, .95), rows=[(2.85, 3.69)]) + cols((.10, .95), rows=[(2.35, 2.79)]) + cols((.0375, .64), (.70, .95), rows=[(.22, 2.29)]), depth=.30, use="lobby")
    def entry(e):                                                                    # e: how much further down it reaches than the windows (the ground falls to the west)
        q = Entry(2.0, 3.74 + e, .90, head=2.24 + e, trans=(), depth=.30); q.q += [(-.74, .74, 2.85 + e, 3.69 + e)] + cols((.80, .95), rows=[(2.85 + e, 3.69 + e)]) + cols((.10, .95), rows=[(2.35 + e, 2.79 + e)]); return q
    lamp = sconce(); xs = [-19.40 - 2.925 * k for k in range(4)]; ys = [26.95 - 2.925 * k for k in range(7)]
    for f, c, d in ((S, [f_ for f_ in xs], 2), (W, ys, 3)):
        for k, v in enumerate(c): u = f.u_of(v, 0) if f is S else f.u_of(0, v); e = .055 if f is S else 0; f.put(entry(e) if k == d else glass, u, 8.56 - (e if k == d else 0), floor=F0)
        u = (f.u_of(c[d], 0) if f is S else f.u_of(0, c[d]))
        with f.on(u - 1.46, 10.95) as p: p.put(lamp)
    w.zone(12.30, 13.2, MT); w.zone(0, 9.0, GR, 52); w.band(9.0, BASE, GR, tint=52); pipe = spout(8.3, 13.0, False)
    for v in (-20.87, -26.72):
        with S.on(S.u_of(v, 0)) as p: p.put(pipe)
    for v in (25.48, 13.78, 7.93):
        with W.on(W.u_of(0, v)) as p: p.put(pipe)
    e = [(-31.86, 32.9), (-31.86, 28.10), (-18.20, 28.10), (-18.20, YB)]; z0, z1 = 13.28, 13.80; b.quad((-31.60, 32.9, 12.95), (-31.86, 32.9, 12.95), (-31.86, 32.9, z1), (-31.60, 32.9, z1), MT); b.quad((-31.86, 28.10, z0), (-18.20, 28.10, z0), (-14.4, 32.9, z1), (-31.86, 32.9, z1), RF, uv=np.array([(0, 0), (13.66, 0), (17.46, 4.83), (0, 4.83)])); b.quad((-18.20, 28.10, z0), (-18.20, YB, z0), (-14.4, YB, z1), (-14.4, 32.9, z1), RF, uv=np.array([(0, 0), (21.26, 0), (21.26, 3.84), (-4.8, 3.84)]))
    b.sweep(e, Profile(-.14, z0 - .40).to(0, z0 - .40).to(0, z0 - .10).to(.03, z0 - .08).to(.03, z0 + .01).to(-.06, z0 + .02), MT, tol=(0, .02, .05), min_out=(0, 0, 0)); facing_down(b, [(-31.86, 28.12, z0 - .38), (-18.18, 28.12, z0 - .38), (-18.18, yf, z0 - .38), (-31.86, yf, z0 - .38)], MT); facing_down(b, [(-18.18, YB, z0 - .38), (xf, YB, z0 - .38), (xf, 28.45, z0 - .38), (-18.18, 28.45, z0 - .38)], MT)
    b.poly([(-31.86, 28.10, z0), (-31.86, 32.9, z1), (-31.86, 32.9, z0)], MT)
    # west entrance ("West Entrance" on the sign in photo 031): flat canopy measured by the lidar (y 29.4 to 32.5, 1.95 m deep, top 12.87); the door under it is taken from the other two
    ym, a, d = 30.95, 1.55, 1.95; V.put(entry(0), V.u_of(0, ym), 8.575, floor=F0); U = [(WX, ym + a), (WX - d, ym + a), (WX - d, ym - a), (WX, ym - a)]
    b.sweep(U, Profile(0, 12.59).to(0, 12.745).to(.028, 12.765).to(.028, 12.80).to(.055, 12.815).to(.055, 12.86).to(-.25, 12.875), MT, caps=False, min_out=(0, 0, 0), tol=(0, .02, .1)); b.poly([(x, y, 12.87) for x, y in U[::-1]][::-1], MT); facing_down(b, [(x, y, 12.59) for x, y in U], MT, tint=140)
    for y in (ym - .8, ym + .8): t = np.arange(8) * np.pi / 4; b.poly(np.c_[WX - 1.0 + np.cos(t) * .07, y + np.sin(t) * .07, np.full(8, 12.585)][::-1], "lamp_glow", lod=FINE); b.mark("light", WX - 1.0, y, 12.49, d=(0, 0, -1), light="canopy")
    b.shadow_box(-31.7, -14.4, 28.5, 32.9, 8, 13.3); b.shadow_box(-17.9, -14.4, YB, 32.9, 8, 13.3); return w


# ------------------------------------------------------------------------------------------------ the building
def build():
    b = Building("schwartz", "Donna and Marvin Schwartz Center for Performing Arts", osm=["way/51313299"], origin=(242.486, -215.050), angle=13.5, floors=(F0, F1)); b.thrift = "far"
    w = south(b); ends(b, w); hall(b); low(b); north(b); loggias(b)
    b.note("Schwartz Center: the wall behind the trees on the east side (window axes from a night photograph), and the yard at the north-east corner are partly guessed.")
    b.note("Schwartz Center: the shallow bulge of the west wall is measured from the lidar, its surface is guessed; the steel double door in that wall is a guess at the end of a mapped footpath.")
    b.note("Schwartz Center, west entrance: its canopy is measured by the lidar and a sign names the entrance; the glass door under it is copied from the other two doors of the terrace.")
    b.foot_ok(11, "the brick plaza itself falls by 5 % to the west here, lidar", x=-31.65, y=30.95, r=2)
    b.note("Schwartz Center: the banners in the sunk fields of the front change with the season and are left out.")
    b.foot_ok(4, "glass doors and windows down to the paving of the loggias round Allen Plaza, photo 007", x=-20, y=22, r=20); b.foot_ok(4, "windows down to the floor of the north colonnade, photo 033", x=-12, y=85, r=24)
    return b


if __name__ == "__main__": build().save(budget=(45000, 9000, 1800), check="--check" in sys.argv)
