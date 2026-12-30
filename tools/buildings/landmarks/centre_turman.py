"""Turman Hall (2007), first-year hall south of Eagle Hall: one block of five storeys under a hipped tiled roof with exposed rafters; belts of white marble with grey veins, zinc bays at both
northern corners, glass round the south-east corner without a post, a steel canopy on rods over the marble front of the lobby. brim() and the windows also suit Few and Evans.

Frame: x to the east, y to the north, z = world height; the south wall is the front. Roof from the lidar of 2018 (3 cm). East end and south side from photographs dorms/092 and 101 (2 to 5 cm),
north side from 116 and a picture of the housing office solved together (.1 to .3 m), west end and lantern from the drone picture studentcenter/138 (.2 m)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from centre_firstyear import *
from centre_raoul import half_lamp, flag, GLASS_DOOR, DT

SLUG = "turman"
F = 9.14                                                                 # floor of the lobby, level with the plaza in the north and the walk in the south
HZ = (19.72, 16.50, 13.26)                                               # sills of the fourth, third and second storey
XW, XE, YS, YN = -29.40, 31.68, -7.53, 4.88
ZN, GUT, PIPE, MB, MW = "metal_pewter", "metal_pewter", "metal_pewter", "marble_cloud", "marble_panel"      # belts; wall of the lobby
SOFF = "paint_umber"
RS = dict(h=.055, out=.05, ext=.08, mat="metal_taupe"); SCR_ = SCR; SCREEN = ScreenPanel(recess=.012)
D6 = dict(depth=.06)                                                     # the windows stand almost flush with the stucco (photograph 092)
S1, S1C = Window(1.16, 1.69, Screened(2, 1.12, scr=SCR_), sill=RS, use="bedroom", **{**JOIN, **D6}), single(1.69, clear=True, w=1.16, sill=RS, **D6)
SL = Window(.60, 1.69, Fixed(1, [.64], .04), sill=RS, use="stair", lod2=False, **{**JOIN, **D6})


def top(w, xs=(), dark=(), **k):
    """Window of the top storey: closed white panels below, glass up to the soffit. dark: numbers of the lights behind insect screens."""
    n = len(xs) + 1; L = {(i, 0): Solid(WH, recess=.012) for i in range(n)}; L.update({(i, 1): SCREEN for i in dark})
    return Window(w, 1.83, Fixed(1, 1, .03), div_x=list(xs), div_z=[.48], lights=L, frame=.05, mullion=.07, depth=.06, mat=WH, sill=RS, use="bedroom", **k)


T3, T4, T1, T1S, TS = top(2.10, (-.54, .54), (1,)), top(2.28, (-.57, 0, .57)), top(1.10, (0,)), top(1.08, (), (0,)), top(.60, lod2=False)
GF = Window(1.36, 1.92, Fixed(2, 1, .03), div_z=[1.20, 1.73], lights={(0, 0): SCREEN, (0, 2): Solid(WH, recess=.012)}, frame=.045, mullion=.06, depth=.07, mat=WH, sill=RS, use="bedroom")
GF4 = Window(2.20, 1.92, Fixed(1, 1, .03), div_x=[-.55, 0, .55], div_z=[1.20, 1.73], lights={(i, 2): Solid(WH, recess=.012) for i in range(4)}, frame=.045, mullion=.06, depth=.07, mat=WH, sill=RS, use="lobby")
LOUV = Window(2.20, 1.80, Louver(.12), mat="metal_pewter", frame=.05, depth=.06, sill=RS)
BELT_ = Profile().to(.033, 0).to(.033, .39).to(0, .40)


# ---------------------------------------------------------------------------------------------- parts
def zinc(f, u0, u1, zs, seed, w=.934, joints_=None):
    """Zinc sheets in courses: every sheet a plate of its own with a dark joint round it. zs: heights of the course lines; joints_: places of the upright joints per course (else one every .934 m)."""
    rng = np.random.default_rng(seed); g = .0045
    with f.on() as p:
        p.quad((u0, -.010, zs[0]), (u1, -.010, zs[0]), (u1, -.010, zs[-1]), (u0, -.010, zs[-1]), ZN, tint=170, lod=(1,)); p.quad((u0, -.004, zs[0]), (u1, -.004, zs[0]), (u1, -.004, zs[-1]), (u0, -.004, zs[-1]), "paint_charcoal", tint=90, lod=FINE)
        for j, (z0, z1) in enumerate(zip(zs[:-1], zs[1:])):
            J = sorted(joints_[j]) if joints_ else np.arange(u0 + w * (.18 + .5 * (j % 2) + .25 * rng.random()), u1 - .12, w); X = [u0, *[x for x in J if u0 + .05 < x < u1 - .05], u1]
            for a, c in zip(X[:-1], X[1:]):
                p.quad((a + g, -.011, z0 + g), (c - g, -.011, z0 + g), (c - g, -.011, z1 - g), (a + g, -.011, z1 - g), ZN, tint=int(rng.integers(150, 190)), lod=FINE)


def brim(b, r, w, zs=24.70, mat=SOFF, gut=GUT):
    """Level soffit between the walls and a light fascia, gutter with a shaped front, its joints."""
    from shapely.geometry import Polygon
    gap = Polygon(offset_ring(r.ring, -.10)).difference(Polygon(w.pts))
    for f in r.facets:
        g = Polygon(f["ring"]).intersection(gap)
        for q in getattr(g, "geoms", [g]):
            if q.geom_type != "Polygon" or q.area < 1e-3: continue
            c = np.array(q.exterior.coords)[:-1]; c = c if q.exterior.is_ccw else c[::-1]; b.poly(np.c_[c, np.full(len(c), zs)][::-1], mat, tint=128)
    z = r.z - .08; h = z - zs + .005; k = dict(closed=True, z=z, bevel=0, tol=(0, 0, 0), min_out=(0, 0, 0))
    b.sweep(r.ring, Profile(-.12, -h).to(-.10, -h).to(-.10, -.20).to(.055, -.20).to(.07, -.165).to(.115, -.09).to(.12, 0).to(.10, 0).to(.10, -.05).to(0, -.05), gut, lod=FINE, **k); b.sweep(r.ring, Profile(-.10, -h).to(-.10, -.20).to(.07, -.20).to(.12, 0).to(0, -.02), gut, lod=(1,), **k); b.sweep(r.ring, Profile(.10, -.24).to(0, .08), gut, lod=FAR, **k); tile_ends(b, r.ring, r.z, .13, FINE, True); tile_ends(b, r.ring, r.z, .10, (1,), True)
    n = len(r.ring)
    for e in range(n):
        a, c = r.ring[e], r.ring[(e + 1) % n]; L = float(np.linalg.norm(c - a)); d = (c - a) / L; o = np.array([d[1], -d[0]])
        for u in np.arange(.457, L, .914): p0, p1 = a + d * (u - .006), a + d * (u + .006); b.quad((*(p0 + o * .1195), z - .085), (*(p1 + o * .1195), z - .085), (*(p1 + o * .1245), z - .004), (*(p0 + o * .1245), z - .004), gut, tint=60, lod=FINE)


def rafters(b, f, ov, us, zw=24.52, zf=24.60, zs=24.70, w=.20, mat=SOFF, lou=1):
    """Exposed rafters under the level soffit and the sunk panels between them, every fourth with louvres. f: wall; ov: how far the soffit stands out."""
    y0 = -(ov - .10); us = list(us)
    with f.on() as p:
        for u in us:
            a, c = u - w / 2, u + w / 2; p.quad((a, y0, zf), (a, 0, zw), (c, 0, zw), (c, y0, zf), mat, tint=200, lod=FINE); p.quad((a, 0, zw), (a, y0, zf), (a, y0, zs), (a, 0, zs), mat, tint=180, lod=FINE); p.quad((c, y0, zf), (c, 0, zw), (c, 0, zs), (c, y0, zs), mat, tint=180, lod=FINE)
        for i, (a, c) in enumerate(zip(us[:-1], us[1:])):
            m = (a + c) / 2; yy = y0 / 2 - .02; R = lambda h, k, z, t: p.quad((m - h, yy - k, z), (m - h, yy + k, z), (m + h, yy + k, z), (m + h, yy - k, z), mat, tint=t, lod=FINE); R(.30, .32, zs - .005, 20)
            if i % 4 == lou: [p.quad((m - .27, yy - .27 + .09 * j, zs - .011), (m - .27, yy - .215 + .09 * j, zs - .011), (m + .27, yy - .215 + .09 * j, zs - .011), (m + .27, yy - .27 + .09 * j, zs - .011), mat, tint=200, lod=FINE) for j in range(6)]
            else: R(.268, .288, zs - .011, 124)


def stack(f, u, w, xs, units, seed, extra=(), **k):
    """Glass on several storeys with zinc sheets between. units: (foot, head, height of the cross bar or None) from below; extra: more fields of sheets (z0, z1)."""
    for z0, z1, zc in units: f.put(Bay(w, z1 - z0, xs, () if zc is None else (zc - z0,), cap=(.06, .05), glass="glass_curtain", use="lobby", **{"depth": .07, **k}), u, z0)
    for i, (z0, z1) in enumerate([(a[1], c[0]) for a, c in zip(units[:-1], units[1:])] + list(extra)): zinc(f, u - w / 2, u + w / 2, (z0, (z0 + z1) / 2, z1) if z1 - z0 > .7 else (z0, z1), seed + i)


# ---------------------------------------------------------------------------------------------- the hall
def turman():
    b = Building(SLUG, "Turman Hall", osm=["way/216261215"], origin=(126, 358), angle=.85, floors=(5.7, F, 12.60, 15.85, 19.05, 22.3)); b.services = None; b.thrift = "far"
    s = run(b, [(XW, YS), (XE, YS), (XE, YN), (-6.15, YN), (-20.62, YN), (XW, YN)], 24.72, None, ST, name="main block"); S, E, W = s[0], s[1], s[5]
    rg = ring(-30.74, -8.73, 32.87, 6.10); r = b.roof(rg, 25.00, 18.4, mat=TILE, tint=RED, tiles=dict(seg=3), name="roof"); brim(b, r, s); [frieze(f, zs=24.70, h=.31, mat=SOFF) for f in s]
    def north(x): f, x0 = (s[2], XE) if x > -6.15 else (s[3], -6.15) if x > -20.62 else (s[4], -20.62); return f, x0 - x
    def N(op, xs, zs): [north(x)[0].put(op, north(x)[1], z) for x in np.atleast_1d(xs) for z in np.atleast_1d(zs)]
    ax, ay, aw = (lambda x: x - XW), (lambda y: y - YS), (lambda y: YN - y)
    # ---- south side: triples on top, singles below; the staircase in the west, the lounge in the middle
    X = (-27.5, -16.3, -12.8, -9.2, 10.0, 16.45, 19.9, 23.33); f = S
    cols(f, ax, X, T3, 22.56); cols(f, ax, X + (-5.7,), S1, HZ); f.put(T1S, ax(-5.7), 22.56); f.put(T4, ax(-20.75), 22.56); f.put(T4, ax(30.28), 22.56); f.put(LOUV, ax(1.15), 22.56); cols(f, ax, (-25.0, 13.3, 26.9), TS, 22.56); cols(f, ax, (-25.0, 13.3, 26.9), SL, HZ)
    cols(f, ax, (-27.5, -16.3, -12.8, -9.2, -5.7, 10.0, 16.45, 19.9, 23.33), GF, 10.0); f.put(Window(.80, 1.92, Fixed(1, [.64], .04), div_z=[1.73], lights={(0, 1): Solid(WH, recess=.012)}, sill=RS, use="stair", lod2=False, **{**JOIN, **D6}), ax(-25.0), 10.0)
    U = [(13.25, 14.90, None), (15.96, 18.12, 16.50), (19.19, 21.42, 19.73)]; stack(f, ax(1.15), 2.10, (.45, 1.65), U, 11, sill=RS); stack(f, ax(-20.75), 2.10, (.45, 1.65), U, 21, sill=RS)
    [spout(f, ax(x), 24.75, z0, eave=1.24, neck=0, funnel=None, mat=PIPE, fall=.58) for x, z0 in ((-23.1, 5.9), (-14.7, 8.2), (-3.7, 8.95), (6.2, 9.2), (14.5, 9.15), (25.3, 9.15))]
    with f.on() as p: [p.pipe([(ax(x) + .17, -.03, 22.6), (ax(x) + .17, -.03, z0)], .013, ST, n=(5, 0, 0), caps=False, lod=FINE) for x, z0 in ((-3.7, 9.0), (6.2, 9.2), (14.5, 9.2), (25.3, 9.2))]
    # ---- the glass corner in the south-east
    G = dict(zs=(.70,), mat=WH, cap=(.065, .05), use="lobby", depth=.06)
    for z0, z1 in ((11.30, 13.652), (14.715, 17.07), (18.02, 20.454)): S.put(Bay(1.88, z1 - z0, (1.244,), open="R", **G), S.L - .94, z0); E.put(Bay(1.93, z1 - z0, (.636,), open="L", **G), .965, z0)
    for i, (za, zc, zb) in enumerate(((13.652, 14.19, 14.715), (17.07, 17.56, 18.02))):
        zinc(E, 0, 1.93, (za, zc, zb), 31, joints_=((.647, 1.59), (.354, 1.287)) if i else ((.65, 1.58), (.36, 1.29))); zinc(S, S.L - 1.88, S.L, (za, zc, zb), 32, joints_=((S.L - 1.24, S.L - .55), (S.L - 1.55, S.L - .80)))
    for k, u0, u1 in ((S, S.L - 1.92, S.L + .05), (E, -.05, 1.97)):
        with k.on() as p: p.box(u0, u1, -.05, 0, 11.21, 11.29, "metal_taupe_light", skip="B", lod=MID, bevel=0)
    # ---- east end above the zinc bay
    f = E; cols(f, ay, (-5.75, -1.565, 3.006), T4, 22.56); spout(f, ay(-3.78), 24.75, 9.15, eave=1.21, neck=0, funnel=None, mat=PIPE, fall=.58)
    # ---- north side
    N(T3, (26.35, 23.0, 19.45, 15.9, 12.35, -8.1, -11.85, -15.5, -19.35, -22.8, -27.25), 22.56); N(T1, (8.6, 5.03, -.83, -4.45), 22.56); N(T4, 2.08, 22.56); N(top(1.75, (-.45, .45)), 30.05, 22.56)
    N(S1, (22.95, 19.5, 15.95, 12.37), HZ); N(SL, 26.65, HZ); N(S1C, 8.67, HZ); N(S1C, -4.4, HZ[:2]); N(S1, (-8.15, -11.7, -15.3, -23.2), HZ[:2]); N(S1, -23.2, HZ[2]); N(GF, (-4.4, -8.15, -11.7, -15.3, -18.9), 13.24)
    N(GF, (22.95, 19.5, 15.95, 12.37, 8.67, 5.04, -.83, -4.4, -23.2), 10.0); N(GF4, 2.1, 10.0)
    f, u = north(2.1); stack(f, u, 2.20, (.45, 1.75), U, 41, sill=RS)
    for x, sd in ((5.04, 51), (-.83, 61)): f, u = north(x); f.put(S1C, u, HZ[2]); stack(f, u, 1.08, (.54,), [(16.58, 18.13, None), (19.19, 21.42, 19.72)], sd, extra=[(15.85, 16.58)]); sill(f, u, 1.24, 15.85)
    f, u = north(-18.9); N(S1, -18.9, HZ[:2]); [zinc(f, u - .58, u + .58, z, 71 + i) for i, z in enumerate(((15.85, 16.445), (18.19, 18.96, 19.665)))]; sill(f, u, 1.32, 15.85)
    for x in (-8.15, -11.7, -15.3):                                      # shallow fields in the stucco round the two windows above each other
        f, u = north(x); sill(f, u, 1.36, 15.85); joints(f, [(u - .63, (15.86, 22.13)), (u + .63, (15.86, 22.13))], tint=40)
    for x, z0 in ((24.95, 9.15), (10.65, 9.1), (-6.15, 9.05), (-20.60, 8.9)): f, u = (s[2], XE - x) if x > -7 else (s[3], -6.15 - x); spout(f, u, 24.75, z0, eave=1.26, neck=0, funnel=None, mat=PIPE, fall=.58)
    # ---- west end
    f = W; cols(f, aw, (2.9, -5.7), T4, 22.56); cols(f, aw, (-.15, -2.6), T1S, 22.56); cols(f, aw, (-.15, -2.6, -5.7), S1, HZ); cols(f, aw, (-.15, -5.7, 2.9), GF, 10.0); spout(f, aw(-3.6), 24.75, 9.2, eave=1.40, neck=0, funnel=None, mat=PIPE, fall=.58)
    f.put(Door(.98, 2.45, leaves=1, leaf=GLASS_DOOR, transom=.36, mat=WH, frame=.05, depth=.14, use="stair", kind="service", reader=False), aw(-2.6), 9.24)
    # ---- marble belts and the marble front of the lobby
    s.band(22.15, BELT_, MB, lod=ALL, tint=240); s.band(12.855, BELT_, MB, tint=240, gaps=[(0, S.L - 1.88, S.L), (1, 0, 1.93), (1, 3.9, E.L), (5, 0, 2.08)], lod=MID); s[3].zone(-9, 12.38, MW)
    zinc_bays(b, s); lobby(b, s, north); south_doors(b, s); lantern_(b, r); canopy(b, s); west_yard(b)
    # ---- eaves
    for f, ov, n in ((S, 1.20, 51), (E, 1.19, 11), (W, 1.34, 11)): rafters(b, f, ov, np.linspace(.05, f.L - .05, n))
    xs = np.linspace(XE - .05, XW + .05, 51)
    for f, x0, x1 in ((s[2], XE, -6.15), (s[3], -6.15, -20.62), (s[4], -20.62, XW)): rafters(b, f, 1.22, [x0 - x for x in xs if x1 - .62 < x < x0 + .62])
    for x, y in ((32.2, 5.4), (32.2, -8.0)):
        with b.at(x, y, 24.69) as p: p.revolve(Profile(.02, -.11).to(.075, -.09).to(.10, -.04).to(.10, 0), WH, n=(10, 0, 0), lod=FINE)
    late(b); boots(b); return b


def sill(f, u, w, z):
    """Dark projecting sill under a field."""
    with f.on() as p: p.box(u - w / 2, u + w / 2, -.06, 0, z - .06, z, "metal_taupe_light", skip="B", lod=MID, bevel=0)


ROWS = (15.917, 16.399, 16.974, 17.398, 17.976, 18.398, 18.969, 19.402, 19.972, 20.402, 21.07)
JO = ((.682,), (.188, 1.121), (.512,), (.948,), (.307,), (.698,), (.186, 1.128), (.511,), (.922,), (.299,))          # upright joints of the strip between the glass, photograph 101


def zinc_bays(b, s):
    """Bay of zinc sheets round the north-east corner, on two double storeys, and the smaller one at the north-west corner, three storeys above the ground floor."""
    k = dict(closed=False, tint=170)
    q = run(b, [(XE, -3.63), (33.20, -3.63), (33.20, 5.57), (29.80, 5.57), (29.80, YN)], 21.59, None, ZN, name="zinc bay, north-east", **k); a, f, g, c = q[0], q[1], q[2], q[3]
    up, lo = (15.94, 5.04, (.655, 2.23, 3.26)), (9.45, 5.45, (2.295, 3.335, 3.90)); G = dict(mat=WH, cap=(.06, .05), glass="glass_curtain", use="lobby", depth=.065)
    for z0, h, zs in (up, lo):
        a.put(Bay(1.36, h, (), zs, open="R", **G), a.L - .68, z0); f.put(Bay(1.38, h, (), zs, open="L", **G), .69, z0); f.put(Bay(3.836, h, (1.279, 2.55), zs, **G), 4.618, z0); f.put(Bay(1.356, h, (), zs, open="R", **G), f.L - .678, z0)
        g.put(Bay(1.05, h, (), zs, open="L", **G), .525, z0); g.put(Bay(1.20, h, (), zs, open="R", **G), g.L - .60, z0); c.put(Bay(.60, h, (), zs, open="L", **G), .30, z0)
    LOW_ = (9.0, 9.42, 9.99, 10.42, 10.99, 11.42, 11.99, 12.42, 12.99, 13.42, 13.98, 14.41, 14.98)
    for w, u0, u1, sh in ((f, 1.38, 2.70, 0), (f, 6.536, 7.844, .35), (g, 1.05, 2.20, .6)):
        zinc(w, u0, u1, ROWS, 81 + int(u0 * 7), joints_=[[u0 + (x + sh) % 1.32 for x in J] for J in JO]); zinc(w, u0, u1, LOW_, 91 + int(u0 * 7), joints_=[[u0 + (x + sh + .2) % 1.32 for x in J] for J in (*JO, *JO[:2])])
    for w in (a, f, g, c): zinc(w, 0, w.L, (21.07, 21.572), 101 + int(w.L * 9)); zinc(w, 0, w.L, (14.98, 15.488, 15.90), 111 + int(w.L * 9)); zinc(w, 0, w.L, (9.0, 9.43), 121)
    for z in (21.07, 21.57, 15.90, 14.96): q.band(z, Profile().to(.045, 0).to(.045, .02).to(0, .035), ZN, lod=MID if z > 21 else FINE, tint=140)
    for w in (f, a):                                                     # the middle bar of the upper glass is nearly twice as thick
        for u0, u1 in (((0, 1.38), (2.70, 6.536), (7.844, w.L)) if w is f else ((.16, w.L),)):
            with w.on() as p: p.box(u0, u1, .006, .065, 19.15, 19.25, WH, skip="B", lod=FINE, bevel=0); p.box(u0, u1, .006, .065, 12.735, 12.83, WH, skip="B", lod=FINE, bevel=0)
    b.poly([(x, y, 21.60) for x, y in ((XE, -3.63), (33.20, -3.63), (33.20, 5.57), (29.80, 5.57), (29.80, YN), (XE, YN))], "hvac")
    # north-west: glass at the corner, sheets beside it, open below
    x0, x1, z0, z1 = -29.46, -26.45, 11.90, 21.60; q = run(b, [(x1, YN), (x1, 5.57), (x0, 5.57), (x0, 2.80), (XW, 2.80)], z1, z0, ZN, name="zinc bay, north-west", below=0, **k); f, g = q[1], q[2]
    for zz in (12.25, 15.55, 18.88): f.put(Bay(1.36, 2.42, (), (.70,), open="R", **G), f.L - .68, zz); g.put(Bay(1.36, 2.42, (), (.70,), open="L", **{**G, "depth": .02}), .68, zz)
    R_ = (11.90, 12.25, 12.82, 13.25, 13.82, 14.24, 14.67, 15.11, 15.55, 16.12, 16.55, 17.12, 17.54, 17.97, 18.42, 18.88, 19.45, 19.88, 20.45, 20.87, 21.30, 21.60)
    zinc(f, 0, f.L - 1.36, R_, 131); zinc(g, 1.36, g.L, R_, 141); zinc(q[0], 0, q[0].L, (11.90, 14.67, 17.97, 21.60), 151)
    for i, (za, zb) in enumerate(((14.67, 15.55), (17.97, 18.88), (21.30, 21.60), (11.90, 12.25))): zs = (za, (za + zb) / 2, zb) if zb - za > .6 else (za, zb); zinc(f, f.L - 1.36, f.L, zs, 161 + i); zinc(g, 0, 1.36, zs, 171 + i)
    q.band(21.57, Profile().to(.045, 0).to(.045, .02).to(0, .035), ZN, lod=MID, tint=140); rg = [(x1, YN), (x1, 5.57), (x0, 5.57), (x0, 2.80), (XW, 2.80), (XW, YN)]; b.poly([(x, y, 21.60) for x, y in rg], "hvac"); b.poly([(x, y, z0) for x, y in rg][::-1], "metal_panel_dark")
    b.foot_ok(4, "glass of the lounge goes down to the floor (photograph dorms/092), a hedge stands before it", x=31.8, y=1.0, r=6.5)
    b.note("Turman, north-west bay: outline and storeys from the drone picture (5 px per metre), its sheets and bars after the north-east bay")


def lobby(b, s, north):
    """Marble front of the lobby: three wide windows, a deep entrance lined with marble at its west end, card reader and intercom."""
    f = s[3]; u = lambda x: -6.15 - x
    for x in (-8.05, -11.65, -15.25): f.put(Bay(2.60, 2.32, (.38, 1.48), (1.89,), mat=WH, cap=(.065, .055), glass="glass_window", use="lobby", depth=.12), u(x), 9.55)
    xe, xw, yb = -17.40, -20.10, 2.95; f.put(Void(xe - xw, 11.89 - F + .3, passage=True, depth=.25, reveal=MW), u((xe + xw) / 2), F - .3)
    q = run(b, [(xe, YN - .20), (xe, yb), (xw, yb), (xw, YN - .20)], 11.95, F - .3, MW, closed=False, below=0, name="entrance recess", shadow=False)
    q[1].put(Bay(2.66, 2.74, (.45, 2.33), (2.33,), doors={1: (2.33, 2, GLASS_DOOR)}, mat=WH, cap=(.065, .05), glass="glass_window"), q[1].L / 2, F); b.poly([(x, y, 11.88) for x, y in ((xw, yb), (xe, yb), (xe, YN), (xw, YN))][::-1], "plaster_ceiling", tint=90)
    flag(b, [(xw, yb), (xe, yb), (xe, YN + .004), (xe + .35, YN + .004), (xe + .35, YN + 1.7), (xw - .30, YN + 1.7), (xw - .30, YN + .004), (xw, YN + .004)], F, "walk_concrete", d=.8, side="concrete_smooth")
    with q[0].on() as p: p.box(.42, .52, -.035, 0, 10.22, 10.42, "paint_black", skip="B", lod=FINE, bevel=0); p.box(.72, .87, -.03, 0, 10.20, 10.48, "metal_taupe_light", skip="B", lod=FINE, bevel=0)
    with f.on() as p:
        for x0, x1 in ((-6.32, -6.35), (-6.66, -6.69), (-17.28, -17.31)): p.quad((u(x0), -.004, 9.0), (u(x1), -.004, 9.0), (u(x1), -.004, 12.37), (u(x0), -.004, 12.37), MW, tint=20, lod=FINE)
        p.box(.02, f.L - .02, -.03, 0, 12.385, 12.51, "paint_grey", skip="B", lod=MID, bevel=0); p.box(u(-16.63), u(-17.18), -.02, 0, 11.57, 11.82, "paint_grey", skip="B", lod=FINE, bevel=0)
    for x in (-8.05, -11.65, -15.25, -18.75): b.mark("light", x, YN + 1.4, 12.4, light="spot")
    b.entrance = (-18.75, yb + .1)
    b.note("Turman, lobby front: heights, piers and the entrance recess measured in the picture of the housing office; half hidden by a tree there: division of the middle and western window after the visible eastern one, doors in the recess partly guessed")


def canopy(b, s):
    """Boat-shaped steel canopy with a stepped edge, hung on five pairs of rods."""
    from shapely.geometry import Polygon, box
    P_ = [(-3.05, YN), (-3.45, 5.70), (-4.15, 6.50), (-5.0, 7.05), (-6.1, 7.38), (-7.6, 7.50), (-19.9, 7.80), (-20.75, 7.76), (-21.25, 7.48), (-21.42, 7.0), (-21.25, 6.1), (-20.98, YN)]; M = "paint_charcoal"
    b.extrude(P_, 12.63, 12.88, M, cap_mat="hvac", bottom=True, tol=(0, 0, 0), bevel=0, lod=MID, tint=150); b.extrude(P_, 12.57, 12.88, M, cap_mat="hvac", bottom=True, tol=(0, 0, 0), bevel=0, lod=FAR, tint=150)
    g = Polygon([(-3.05, 2.0)] + P_ + [(-20.98, 2.0)]).buffer(-.27, join_style=2).intersection(box(-40, YN, 40, 20)); c = np.array(g.exterior.coords)[:-1]; c = c if g.exterior.is_ccw else c[::-1]; b.extrude([tuple(q) for q in c], 12.51, 12.635, M, top=False, bottom=True, tol=(0, 0, 0), bevel=0, lod=MID, tint=70)
    for x in (-6.28, -9.92, -13.50, -17.08, -20.60):
        for d in (-.23, .23):
            with b.at(x + d, YN, 0) as p: p.pipe([(0, .06, 15.07), (0, 2.42, 12.89)], .017, "paint_grey", n=(6, 0, 0), caps=False, lod=FINE); p.bar([(0, .06, 15.07), (0, 2.42, 12.89)], .03, .03, "paint_grey", lod=(1,)); p.box(-.055, .055, 0, .035, 14.99, 15.17, "paint_grey", skip="F", lod=FINE, bevel=0); p.box(-.03, .03, .03, .11, 15.03, 15.11, "paint_grey", skip="F", lod=FINE, bevel=0); p.box(-.045, .045, 2.36, 2.47, 12.88, 12.95, "paint_grey", skip="D", lod=FINE, bevel=0)
    b.note("Turman, canopy: plan from its outline in one photograph and two aerial pictures (.4 m); three of the five pairs of rods stand behind trees and follow the spacing of the others")


def south_doors(b, s):
    """South side: open recess under the lounge, exit beside the glass corner, door of the western staircase with landing, steps and railing, half-round lights, basement in the south-west."""
    f = s[0]; ax = lambda x: x - XW; a, c, yb = -.50, 2.16, -5.95
    f.put(Void(c - a, 11.91 - F + .3, passage=True, depth=.25, reveal=ST), ax((a + c) / 2), F - .3); q = run(b, [(a, YS + .20), (a, yb), (c, yb), (c, YS + .20)], 11.97, F - .3, ST, closed=False, below=0, name="south recess", shadow=False)
    q[1].put(Bay(2.62, 2.74, (.40, 2.22), (2.33,), doors={1: (2.33, 2, GLASS_DOOR)}, mat=WH, cap=(.065, .05), glass="glass_window"), q[1].L / 2, F); b.poly([(x, y, 11.90) for x, y in ((a, YS), (c, YS), (c, yb), (a, yb))][::-1], "plaster_ceiling", tint=110); b.mark("light", .83, -6.8, 11.85, light="spot")
    flag(b, [(a - .2, YS - 1.7), (c + .2, YS - 1.7), (c + .2, YS - .004), (c, YS - .004), (c, yb), (a, yb), (a, YS - .004), (a - .2, YS - .004)], F, "walk_concrete", d=.8, side="concrete_smooth")
    D_ = dict(leaves=1, mat=WH, frame=.05, depth=.16, use="stair", kind="service", reader=False)
    f.put(Door(.95, 2.72, leaf=GLASS_DOOR, transom=.50, **D_), ax(26.92), F + .06); flag(b, [(26.1, YS - 1.6), (27.75, YS - 1.6), (27.75, YS - .004), (26.1, YS - .004)], F + .06, "walk_concrete", d=.7, side="concrete_smooth")
    for x, z in ((26.92, 11.98), (-21.60, 11.98), (-27.5, 12.02), (-12.8, 12.02), (-10.55, 12.02)):
        with f.on(ax(x), z) as p: p.revolve(Profile(.20, 0).to(.20, .10).to(.17, .24).to(.10, .33).to(0, .36), WH, n=(12, 0, 0), arc=(180, 360), caps=False, lod=FINE); p.mark("light", 0, -.12, -.02, light="wall")
    # door of the staircase: landing 1.2 m above the yard, eight steps down to the east
    zl, x0, x1 = 9.30, -22.70, -20.55; f.put(Door(.98, 2.48, leaf=GLASS_DOOR, transom=.36, **D_), ax(-21.60), zl); C = "walk_concrete"
    flag(b, [(x0, YS - 1.55), (x1, YS - 1.55), (x1, YS - .004), (x0, YS - .004)], zl, C, d=4.1, side=ST, lod=ALL)
    with b.at(x1 + .008, YS - .78, zl, rot=90) as p: p.steps(1.40, 8, .152, .30, C, cheeks=None)
    b.extrude([(x1 + .012, YS - 1.62), (x1 + 2.5, YS - 1.62), (x1 + 2.5, YS - 1.47), (x1 + .012, YS - 1.47)], 7.6, 8.05, ST, tol=(0, 0, 0), bevel=0, lod=MID); y = YS - 1.48
    with b.at(lod=MID) as p: p.handrail([(x0 + .06, YS - .05, zl), (x0 + .06, y, zl), (x1 - .05, y, zl), (x1 + 2.30, y, zl - 1.17)], h=1.05, r=.021, mat="paint_black", kind="pickets", post=1.5, spacing=.12, collide=True)
    # the piece of the yard's wall between this landing and the granite wall of the ground: without it one looks under the lawn
    b.extrude([(-22.405, -10.97), (-22.10, -10.97), (-22.10, YS - 1.54), (-22.405, YS - 1.54)], 5.3, 7.94, "granite_ashlar", bevel=0, collide=False); b.extrude([(-22.44, -10.90), (-22.06, -10.90), (-22.06, YS - 1.54), (-22.44, YS - 1.54)], 7.94, 8.02, "concrete_smooth", bottom=True, bevel=0, collide=False)
    # basement in the south-west: louvred double door and a machine in the yard
    f.put(Window(2.30, 2.40, Louver(.11), div_x=[0], mat="metal_taupe_light", frame=.06, mullion=.08, depth=.12, use="stair"), ax(-26.75), 5.95)
    with b.at(-24.0, YS - 1.7, 5.72, lod=MID) as p: p.box(-1.45, 1.45, -.75, .75, -.2, 1.62, "metal_khaki", skip="D", bevel=0); p.box(-1.5, 1.5, -.8, .8, 1.62, 1.68, "metal_taupe", skip="D", bevel=0)
    b.collide_box(-25.45, -22.75, YS - 2.45, YS - .95, 5.5, 7.4)
    b.note("Turman, south side: the doors in the recess and their depth, the louvred door in the basement and the machine before it are guessed after shapes in photographs 092 and 138")


def lantern_(b, r):
    """Glazed lantern on the south slope: flat metal roof, front with six square windows between grey posts, sheet-metal apron down to the eave."""
    x0, x1, yf, yr = -2.73, 5.18, -7.40, -1.45; zr = lambda y: 25.00 + SLP_ * (y + 8.73); G = "metal_panel_dark"
    w = run(b, [(x0, yr), (x0, yf), (x1, yf), (x1, yr)], 26.68, 25.2, PIPE, closed=False, below=0, name="lantern", tint=84, collide=False); f = w[1]; W1, W2 = (Window(q, .67, Fixed(1, 1, .03), mat=PIPE, glass="glass_frosted", frame=.03, depth=.07, use="stair", lod2=False) for q in (.70, 1.13))
    for x, o in ((-2.235, W1), (-1.0, W2), (.47, W2), (1.94, W2), (3.44, W2), (4.71, W1)): f.put(o, x - x0, 25.50)      # the feet just above the apron
    e = .28; rg = [(x0 - e, yf - .26), (x1 + e, yf - .26), (x1 + e, yr), (x0 - e, yr)]; zt = lambda y: 26.76 + (y - yf + .26) * .085; T_ = [(x, y, zt(y)) for x, y in rg]; b.poly(T_, "hvac"); b.poly([(x, y, z - .10) for x, y, z in T_][::-1], "hvac", tint=80, lod=MID)
    for (a0, c0) in zip(T_, T_[1:] + T_[:1]): b.quad((*a0[:2], a0[2] - .10), (*c0[:2], c0[2] - .10), c0, a0, "hvac", tint=110)
    face(b, [(x0 - .15, yf + .05, zr(yf + .05) + .035), (x1 + .15, yf + .05, zr(yf + .05) + .035), (x1 + .05, -8.70, zr(-8.70) + .035), (x0 - .05, -8.70, zr(-8.70) + .035)], (0, 0, 1), "hvac")
    b.box(.95, 2.55, -4.85, -3.60, 26.9, 27.50, "metal_pewter", skip="DT", lod=MID, bevel=0); b.box(.90, 2.60, -4.90, -3.55, 27.50, 27.59, "paint_white", skip="D", lod=MID, bevel=0)      # skylight: white dome on a grey kerb (lidar, photograph 138)


SLP_ = float(np.tan(np.radians(18.4)))


YARD = (-43.95, -39.95, -17.25, -9.75)                                   # the white house at the sunken yard: x0, x1, y0, y1; .3 m


def west_yard(b):
    """West of the house: terrace before the door with its retaining wall, a brick walk between two low white walls, the tall white house at the sunken yard (flat roof 1.3 m below its walls)
    and the low shed with a red metal roof beside it. Places from four pictures together (.3 m): drone picture 138, both slanting views of 2024, aerial of 2025; colours from photograph 033 too."""
    W_, H_, K = "stucco_smooth", "stucco_bright", "concrete_smooth"; x0, x1, y0, y1 = YARD
    with b.at(lod=MID) as p:
        p.garden_wall([(XW, -5.0), (-34.6, -5.95), (-40.75, -5.95)], [9.44, 9.42, 9.24], W_, thick=.30, base=4.8, coping=.08, coping_mat=K, over=.03)
        p.handrail([(XW - .1, -4.99, 9.50), (-34.6, -5.93, 9.48), (-39.0, -5.93, 9.36)], h=.90, r=.021, mat="paint_black", kind="pickets", post=1.6, spacing=.12)
        for x, y in ((-39.0, 6.0), (-36.45, 5.4)): p.garden_wall([(x, -5.82), (x, y)], 9.55, W_, thick=.34, base=5.2, coping=.08, coping_mat=W_, over=.0)
    # brick walk between the white walls, beds of bark beside them: they lie over a dip that the ground has here behind the retaining wall
    for m, a, c, Y in (("paver_brick", -38.85, -36.60, ((-5.82, 9.0), (3.7, 8.96), (6.2, 8.72))), ("mulch_bark", -36.30, -34.45, ((-5.82, 9.08), (2.0, 9.04), (3.9, 8.56)))):
        for (v0, z0), (v1, z1) in zip(Y[:-1], Y[1:]): q = [(a, v0, z0), (c, v0, z0), (c, v1, z1), (a, v1, z1)]; b.poly(q, m, lod=MID); b.collide_quad(*q)
    flag(b, [(-41.25, -5.95), (-39.15, -5.95), (-39.15, 1.5), (-39.6, 1.5), (-40.1, -.3), (-41.1, -1.2), (-41.9, -1.6), (-41.9, -3.7), (-41.6, -4.5)], 8.98, "mulch_bark", d=.5, side="mulch_bark")
    flag(b, [(-31.0, -3.6), (XW - .004, -3.6), (XW - .004, -1.6), (-31.0, -1.6)], 9.22, "walk_concrete", d=1.6, side=K)
    flag(b, [(-29.41, -1.6), (-31.0, -1.6), (-31.0, -2.2), (-34.5, -2.2), (-34.55, -5.82), (-29.41, -4.88)], 9.20, "walk_concrete", d=1.6, side=K)
    # white house: walls, coping, roof of white membrane with a hood at its north end, dark sheet on the inside of the walls, steel door in the south
    w = b.walls([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 11.52, 4.9, H_, name="white house at the yard", below=0, thrift=True, tint=96); t = .34; i = [(x0 + t, y0 + t), (x1 - t, y0 + t), (x1 - t, y1 - t), (x0 + t, y1 - t)]
    b.extrude([(x0 - .03, y0 - .03), (x1 + .03, y0 - .03), (x1 + .03, y1 + .03), (x0 - .03, y1 + .03)], 11.52, 11.62, H_, holes=[i[::-1]], bottom=True, tint=165, tol=(0, 0, 0), bevel=0)
    b.poly([(*q, 10.30) for q in i], "roof_membrane")
    for a, c in zip(i, i[1:] + i[:1]): b.quad((*c, 10.30), (*a, 10.30), (*a, 10.62), (*c, 10.62), "roof_membrane", lod=MID); b.quad((*c, 10.62), (*a, 10.62), (*a, 11.52), (*c, 11.52), "metal_panel_dark", tint=110, lod=MID); b.quad((*c, 10.30), (*a, 10.30), (*a, 11.52), (*c, 11.52), "metal_panel_dark", tint=110, lod=(2,))
    b.box(-42.55, -41.25, -11.75, -10.35, 10.30, 11.12, "paint_white", skip="D", lod=MID, bevel=0)
    f = w[0]; f.put(Door(1.0, 2.08, leaves=1, leaf=Leaf("p", (), stile=.10, kick=.10, handle="lever", hardware=False), mat="paint_white", frame=.05, depth=.10, use="stair", kind="service", reader=False), -41.65 - x0, 7.44)
    flag(b, [(-42.45, y0 - 1.15), (-40.92, y0 - 1.15), (-40.92, y0 - .004), (-42.45, y0 - .004)], 7.43, "walk_concrete", d=.5, side=K)
    # low shed: white walls, red metal roof that rises to the yard, a rib every .42 m
    a, c, s, n = -40.9, -29.7, -20.2, -17.45; zr = lambda y: 9.02 + (y - s) * .125; T = [(a, s), (c, s), (c, n), (a, n)]
    for (xa, ya), (xc, yc), z0 in zip(T, T[1:] + T[:1], (6.7, 5.0, 5.0, 5.0)): b.quad((xa, ya, z0), (xc, yc, z0), (xc, yc, zr(yc)), (xa, ya, zr(ya)), H_, tint=96); b.collide_quad((xa, ya, z0), (xc, yc, z0), (xc, yc, zr(yc)), (xa, ya, zr(ya)))
    e = .07; R_ = [(a - e, s - e), (c + e, s - e), (c + e, n + e), (a - e, n + e)]; b.poly([(x, y, zr(y) + .05) for x, y in R_], "paint_brickred")
    for (xa, ya), (xc, yc) in zip(R_, R_[1:] + R_[:1]): b.quad((xa, ya, zr(ya) - .10), (xc, yc, zr(yc) - .10), (xc, yc, zr(yc) + .05), (xa, ya, zr(ya) + .05), "paint_brickred", tint=100)
    b.poly([(x, y, zr(y) - .10) for x, y in R_][::-1], "paint_brickred", tint=60, lod=MID)
    for k in range(1, 27):
        x = a - e + k * .42; u = zr(s - e) + .05, zr(n + e) + .05; b.quad((x, n + e, u[1]), (x, s - e, u[0]), (x, s - e, u[0] + .035), (x, n + e, u[1] + .035), "paint_brickred", tint=90, lod=FINE); b.quad((x + .03, s - e, u[0]), (x + .03, n + e, u[1]), (x + .03, n + e, u[1] + .035), (x + .03, s - e, u[0] + .035), "paint_brickred", tint=90, lod=FINE)
        b.quad((x, s - e, u[0] + .035), (x + .03, s - e, u[0] + .035), (x + .03, n + e, u[1] + .035), (x, n + e, u[1] + .035), "paint_brickred", tint=165, lod=FINE)
    b.note("Turman, west yard: white house and shed from four pictures (.3 m); their sides to the sunken yard, the steel door's fittings and the railing over the brick walk guessed")


HALLS = (turman,)
def build(): return [f() for f in HALLS]


if __name__ == "__main__":
    for f in HALLS: f().save(budget=(60000, 9000, 1500), check="--check" in sys.argv)
