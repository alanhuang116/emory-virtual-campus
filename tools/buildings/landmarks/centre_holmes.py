"""Hamilton Holmes Hall (2013), first-year hall on the south side of James W. Wagner Quadrangle: one long block of five storeys with a tiled roof, a copper box over the main entrance,
a second one at the north-east corner on a storey of granite, a white bay at the north-west corner. Shared parts come from centre_firstyear.py.

Frame: x to the east, y to the north, z = world height; the south wall is the front. Roof from the lidar of 2018 (3 cm). South and east side from photographs dorms/059, 095, 114, the
north side from 103, the west side from 106 (2012, under construction) and studentcenter/138 (drone), each solved together with the lidar edges (5 to 15 cm)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from centre_firstyear import *
from centre_raoul import plinth, flag, DT, GLASS_DOOR, BG

F = 9.48                                                                 # floor of the entrance (lidar 9.46 to 9.50)
HZ, GZ = (20.63, 17.30, 14.05), 10.30                                    # sills of the fourth, third and second storey; ground floor
TOP = ("stucco_taupe", 190)                                                # the top storey is painted a darker, yellower tone (photographs 114, 095, 138)
BELT2 = BELT.scaled(1, .87); BS = dict(mat="cast_stone_rose", tint=20)                 # belts and sills of the same tan stone (photographs 059 and 114)
D_ = dict(depth=.10); T3, S1, T3T, S1T, S1B = triple(**D_), single(**D_), triple(1.58, sill=None, **D_), single(1.58, sill=None, **D_), single(sill=None, **D_)      # the windows stand nearer to the face than at Eagle Hall
SLOT, SLOT_T, SLOT_B = [Window(.50, h, Fixed(1, [.64], .04, muntin=.05), sill=q, use="stair", lod2=False, **{**JOIN, **D_}) for h, q in ((1.60, SILL), (1.58, None), (1.60, None))]
S1X = Window(1.18, 1.60, Screened(2), use="bedroom", frame=.03, mullion=.10, depth=.14, mat=BZ)          # in the copper: dark frames, no sill
LOWT = Window(1.79, 1.45, Fixed(1, [.64], .04), div_x=[-.30, .30], surround=(P.flat(.18, .03), CS), use="bedroom", **JOIN)       # basement, in the granite
GRW = Window(1.08, 1.62, Fixed(1, [.66], .05), frame=.05, mullion=.08, depth=.20, mat=BZ, use="lobby", lintel=dict(h=.24, ext=.13, out=.02, mat=LT), sill=dict(h=.12, out=.05, ext=.08, mat=LT))
COP = "copper_slate"; COPU = dict(mat=COP, closed=False, uv0=(0, .141), below=0); SHEET = dict(course=.311, phase=.17, mat=COP, drawn=.311)      # copper sheets of .311 m, joints as in photograph 095
PH = 2.46                                                                # height of the storefront


def bracket_lamp(p):
    """Wall light: bronze plate with a cap above and below, between them a cylinder of white glass (photographs 059 and 114)."""
    p.box(-.08, .08, -.055, 0, -.25, .25, BZ, skip="B", lod=FINE, bevel=0)
    for z0, z1 in ((-.25, -.165), (.165, .25)): p.box(-.088, .088, -.265, -.055, z0, z1, BZ, skip="B", lod=FINE, bevel=0)
    with p.at(0, -.17, 0) as q: q.revolve(Profile(.083, -.165).to(.083, .165), "lamp_glow", n=(14, 0, 0), caps=False, lod=FINE); q.mark("light", 0, -.05, 0, light="wall")


def holmes():
    b = Building("holmes", "Hamilton Holmes Hall", osm=["way/51301581"], origin=(80, 390), angle=.85, floors=(6.1, 9.5, 12.85, 13.16, 16.2, 16.5, 19.55, 19.86, 23.2)); b.services = None; b.thrift = "far"
    s = run(b, ring(-19.0, -6.78, 20.49, 8.34), 26.06, None, ST, name="main block")
    tiled(b, ring(-19.47, -8.20, 21.21, 9.76), 25.86, s, gables=[1, 3], name="roof", soffit=(DT, 140), trim=BG)
    hood(b, 7.8, 13.4, 6.8, 1.0, 29.40, 29.82, lambda y: 25.86 + .4575 * (9.76 - y), mat=ST)
    pipe = dict(funnel=(23.27, 22.72), box=True, fall=.24)
    # ---- south side: triples on top, singles below
    f = s[0]; ax = lambda x: x + 19.0; X = (-13.85, -9.25, -5.6, -1.85, 1.84, 5.65)
    cols(f, ax, (-17.3,) + X + (14.05,), T3T, 23.99); cols(f, ax, X, S1, HZ[:2]); cols(f, ax, X, S1B, HZ[2]); cols(f, ax, X, S1, GZ); f.put(S1T, ax(18.27), 23.99); cols(f, ax, 18.27, S1, HZ[:2] + (GZ,)); f.put(S1B, ax(18.27), HZ[2])
    f.put(SLOT_T, ax(9.2), 23.99); cols(f, ax, 9.2, SLOT, HZ[:2] + (GZ,)); f.put(SLOT_B, ax(9.2), HZ[2])
    mid = (-11.4, -7.35, -3.72, 0.0, 3.75, 8.05, 10.45, 17.2); joints(f, [(ax(x), q) for x in mid for q in ((9.85, 13.66), (14.06, 23.54))] + [(ax(x), (24.0, 25.7)) for x in (-15.4, -11.4, -7.35, -3.72, 0.0, 3.75, 8.05, 10.45, 17.2)], ((20.47, (2.2, f.L)), (17.22, (2.2, f.L)), (12.25, (2.2, f.L))))
    [spout(f, ax(x), 25.50, z0, neck=.6, **pipe) for x, z0 in ((-15.7, 8.4), (-3.8, 9.0), (7.3, 9.25), (19.97, 9.55))]; [panel(f, ax(x), w=1.43, z1=12.20) for x in X + (18.27,)]; panel(f, ax(9.2), w=.76, z1=12.20)
    # ---- east gable: singles on three axes, the northern one goes through the copper
    f = s[1]; ay = lambda y: y + 6.78; Y = (-3.60, .72)
    cols(f, ay, Y + (5.07,), S1T, 23.99); cols(f, ay, Y, S1, HZ[:2] + (GZ,)); cols(f, ay, Y, S1B, HZ[2]); [panel(f, ay(y), w=1.43, z1=12.20) for y in Y]
    joints(f, [(ay(y), q) for y in (-5.6, -1.45) for q in ((9.85, 13.66), (14.06, 23.54))] + [(ay(-1.45), (24.0, 28.5)), (ay(3.0), (24.0, 28.5))], ((20.47, (0, 9.5)), (17.22, (0, 9.5)), (12.25, (0, 9.5)), 25.88))
    for y in (-5.35, -1.07):
        with f.on(ay(y), 11.90) as p: bracket_lamp(p)
    # ---- north side: singles on top, triples below; the staircase east of them
    f = s[2]; ax = lambda x: 20.49 - x; X = (0.0, -4.2, -8.2)
    cols(f, ax, (3.9,) + X + (-12.65, -17.1), S1T, 23.99); cols(f, ax, X, T3, HZ + (GZ,)); cols(f, ax, 3.9, S1, HZ + (GZ,)); f.put(LOWT, ax(-8.2), 7.15); f.put(LOWT, ax(-4.2), 7.15)
    f.put(glazing(1.10, 8.70, (.55,), (1.40, 1.90, 3.25, 4.75, 5.25, 6.60, 8.10), (2, 5), mat=WH), ax(7.9), 13.36); f.put(S1T, ax(17.6), 23.99)
    joints(f, [(ax(x), (9.6, 23.54)) for x in (1.95, -2.1, -6.2, 6.0)] + [(ax(x), (24.0, 25.7)) for x in (1.95, -2.1, -6.2, -10.6, -14.45, 6.0, 12.1)], ((20.47, (8.4, 30.9)), (17.22, (8.4, 30.9)), (13.92, (8.4, 30.9)), (12.25, (8.4, 30.9))))
    spout(f, ax(-10.0), 25.50, 5.6, neck=-.1, funnel=None, fall=.24); spout(f, ax(6.35), 25.50, 9.95, neck=-.2, **pipe)
    f.put(Bay(1.30, 2.60, (), (2.18,), doors={0: (2.18, 1, GLASS_DOOR)}, cap=(.06, .05), use="stair"), ax(10.45), F)
    with f.on(ax(11.50), 11.90) as p: bracket_lamp(p)
    # ---- west gable: triples and a single on top, the glass of the western staircase, dark glass round the south corner
    f = s[3]; ay = lambda y: 8.34 - y
    cols(f, ay, (5.48, -3.92), T3T, 23.99); f.put(S1T, ay(.78), 23.99)
    f.put(glazing(2.50, 11.95, (1.25,), (1.75, 2.05, 3.40, 5.15, 5.50, 6.80, 8.55, 8.85, 10.10, 11.70), (2, 5, 8), mat=WH), ay(1.20), 10.20)
    joints(f, [(ay(-.35), (9.85, 23.54)), (ay(3.1), (24.0, 28.5)), (ay(-1.55), (24.0, 28.5))], ((20.47, (8.7, 12.7)), (17.22, (8.7, 12.7)), (12.25, (8.7, 12.7)), 25.88))
    G = dict(zs=(1.70, 3.20, 5.05, 6.75), dark=[(1.70, 3.20), (5.05, 6.75)], mat=BZ, cap=(.05, .04), glass="glass_window", use="lobby")
    s[3].put(Bay(1.72, 8.50, open="R", **G), s[3].L - .86, 12.0); s[0].put(Bay(1.56, 8.50, open="L", **G), .78, 12.0)
    for f, S in ((s[0], ((0, 2.16, 20.50, 21.80), (1.56, 2.16, 12.0, 20.50), (0, 2.16, 10.9, 12.0))), (s[3], ((12.74, 15.12, 20.50, 21.80), (12.74, 13.40, 12.0, 20.50), (12.74, 15.12, 10.9, 12.0)))):
        with f.on() as p: [p.quad((u0, -.012, z0), (u1, -.012, z0), (u1, -.012, z1), (u0, -.012, z1), ST, tint=100, lod=MID) for u0, u1, z0, z1 in S]
    # ---- belts, top storey, foot
    s.band(23.54, BELT, lod=ALL, **BS); s.band(13.66, BELT2, **BS, sides=[0, 1, 3], gaps=[(0, 0, 2.16), (0, 30.2, 35.58), (1, 9.53, 15.12), (3, 0, 8.44), (3, 12.74, 15.12)], lod=MID)
    belt_joints(s[0], 23.54, BELT, skip=(3.3, 15.2, 26.3, 38.97)); belt_joints(s[1], 23.54, BELT); belt_joints(s[2], 23.54, BELT, skip=(14.14, 30.49)); belt_joints(s[3], 23.54, BELT); belt_joints(s[0], 13.66, BELT2, u0=2.16, u1=30.2, skip=(3.3, 15.2, 26.3)); belt_joints(s[0], 13.66, BELT2, u0=35.58, skip=(38.97,)); belt_joints(s[1], 13.66, BELT2, u1=9.53); belt_joints(s[3], 13.66, BELT2, u0=8.44, u1=12.74)
    s.zone(24.0, 40, *TOP); frieze(s[0]); frieze(s[2]); gable_trim(s[1]); gable_trim(s[3])
    plinth(s[0], 9.80, [(0, 30.83), (34.95, s[0].L)]); plinth(s[1], 9.80, [(0, 9.53)]); plinth(s[3], 9.80, [(5.64, 15.12)]); plinth(s[2], 8.90, [(22.2, 30.94)])
    holmes_porch(b, s); holmes_corner(b); holmes_bay(b)
    b.note("Holmes, west side: the staircase, the corner glass and the doors of the service yard are read from an aerial photograph of 2012 and a drone picture (5 px per metre); bars of the corner glass guessed")
    b.note("Holmes, north side: windows west of x 4 from photograph 103; staircase glass, its door, the wall behind the lawn and the north face of the copper box guessed (hidden by trees and by Raoul Hall)")
    rods(b, (((-19.1, .78), (18.2, .78)), ((20.9, .78),) * 2), step=5.33); stubs(b, ((-16.5, -2.6), (-5.1, -1.3), (-1.2, -2.1), (13.6, -1.1)))      # stubs: where dark streaks begin on the tiles in the aerial photograph of 2025
    late(b); boots(b); return b


def copper_top(b, rg, z, mat="roof_capsheet", tint=50):
    """Flat roof of a copper box with an edge of copper. Mid grey (113 to 120 in the oblique views of 2024 and in photograph 138, with the lantern of Turman and the tower of Raoul as a scale)."""
    b.extrude(rg, z, z + .10, COP, top=False, tol=(0, 0, 0), bevel=0); b.poly([(*q, z + .10) for q in rg], mat, tint=tint)


def holmes_porch(b, s):
    """The copper box over the main entrance, the porch under it, platform and steps."""
    x0, x1, y0, yw = 11.20, 16.58, -8.16, -6.78; q = run(b, [(x0, yw), (x0, y0), (x1, y0), (x1, yw)], 23.36, 12.37, name="copper box, south", **COPU); f, g = q[1], q[2]
    up, lo = dict(zs=(1.38, 1.83, 3.27, 4.73), dark=[(1.83, 3.27)], mat=BZ, cap=(.07, .06)), dict(zs=(1.42,), mat=BZ, cap=(.07, .06))
    for h, z, k in ((5.17, 17.03, up), (1.91, 13.67, lo)): f.put(Bay(5.28, h, (1.60, 2.05, 4.02), open="R", **k), f.L - 2.64, z); g.put(Bay(1.04, h, open="L", **k), .52, z)
    patches(f, 5, 12.4, 23.3, 9, ((.1, 5.38, 13.6, 15.6), (.1, 5.38, 17.0, 22.2)), **SHEET); patches(g, 6, 12.4, 23.3, 9, ((0, 1.04, 13.6, 15.6), (0, 1.04, 17.0, 22.2)), **SHEET); copper_top(b, [(x0 - .03, y0 - .03), (x1 + .03, y0 - .03), (x1 + .03, yw), (x0 - .03, yw)], 23.36)
    # porch: a wide opening between two piers, the storefront 1.2 m behind the wall, its door leaves of brown wood (photograph 059)
    a, c, yb = 11.83, 15.95, -5.58; s[0].put(Void(c - a, 12.40 - F + .3, passage=True, depth=.20, reveal=ST), (a + c) / 2 + 19.0, F - .3)
    r = run(b, [(a, yw + .20), (a, yb), (c, yb), (c, yw + .20)], 12.40, F - .3, "stucco_greige", closed=False, below=0, name="porch", shadow=False)
    r[1].put(Bay(2.95, PH, (.50, 2.45), (2.06,), doors={1: (2.06, 2, Leaf("g", (1,), stile=.13, kick=.24, handle="long", hmat="aluminium"))}, dmat="wood_door", cap=(.07, .05), glass="glass_window"), 14.175 - a, F)
    for u0, u1 in ((a - .005, a + .35), (c - .35, c + .005)): b.extrude([(u0, yw - .15), (u1, yw - .15), (u1, yb + .02), (u0, yb + .02)], F - .4, 12.38, "stucco_greige", top=False, tol=(0, 0, 0), bevel=0, collide=True)
    b.poly([(x, y, 12.37) for x, y in ((x0, yw), (x0, y0), (x1, y0), (x1, yw), (c, yw), (c, yb), (a, yb), (a, yw))][::-1], COP, tint=70); b.box(12.58, 12.70, yb - .05, yb, 11.76, 11.98, BZ, skip="B", lod=FINE, bevel=0)
    for x in (12.9, 14.9): b.mark("light", x, -6.6, 12.3, light="spot")
    for x in (11.49, 16.26):
        with s[0].on(x + 19.0, 11.90) as p: bracket_lamp(p)
    b.entrance = (14.2, yb - .1)
    # brick platform level with the floor, five steps down to a slab on the plaza between granite cheeks, two rails
    S = "step_granite"; flag(b, [(12.0, -9.33), (15.4, -9.33), (15.4, -8.62), (16.7, -8.62), (16.7, yw - .004), (c, yw - .004), (c, yb), (a, yb), (a, yw - .004), (11.46, yw - .004), (11.46, -8.62), (12.0, -8.62)], F, BRICK, d=1.0, side="granite"); flag(b, ring(12.0, -11.30, 15.4, -10.60), 8.69, S, d=.6, side=S)
    with b.at(13.70, -9.35, F, lod=MID) as p:
        p.steps(3.39, 5, .158, .33, S, landing=0)
        for x in (-1.35, .55): p.handrail([(x, .10, 0), (x, -1.45, -.72)], h=.90, r=.021, mat="paint_black", post=2.0, end=.28)
    with b.at(lod=MID) as p:
        for x, T in ((11.725, 9.48), (15.675, 9.50)): p.garden_wall([(x, -8.60), (x, -9.42), (x, -10.48), (x, -11.30)], [T, T, T - .5 - (x < 12) * .08, T - .5 - (x < 12) * .08], thick=.55, base=7.9, mat=GR, coping=.13, coping_mat="granite", over=.03)
    b.note("Holmes, porch: storefront half hidden by people in photograph 059 and cut off in 114; the way its doors are divided is guessed")


def holmes_corner(b):
    """North-east corner: copper box on three storeys over a storey of granite that stands back; glass round the corner without a post."""
    x0, x1, y0, y1, z0, z1 = 20.49, 21.70, 2.75, 11.58, 12.30, 23.28; q = run(b, [(x0, y0), (x1, y0), (x1, y1), (12.1, y1), (12.1, 8.34)], z1, z0, name="copper box, north-east", **COPU); f, g = q[1], q[2]
    up, lo = dict(zs=(1.39, 1.91, 3.33, 4.72), dark=[(1.91, 3.33)], mat=BZ, cap=(.08, .06), depth=.16), dict(zs=(1.40,), mat=BZ, cap=(.08, .06), depth=.16)
    for h, z, k in ((5.21, 16.96, up), (1.97, 13.60, lo)): f.put(Bay(4.65, h, (1.04, 2.04, 2.78), open="R", **k), f.L - 2.325, z); g.put(Bay(4.30, h, (1.55, 2.30, 3.30), open="L", **k), 2.15, z)
    cols(f, lambda y: y - y0, 5.07, S1X, (20.65, 17.30, 14.03)); cols(g, lambda x: x1 - x, 14.7, S1X, (20.65, 17.30, 14.03))
    patches(f, 7, z0, z1, 12, ((1.6, 3.0, 13.9, 22.3), (4.1, 9.0, 13.5, 15.6), (4.1, 9.0, 16.9, 22.2)), **SHEET); patches(q[0], 8, z0, z1, 7, **SHEET); patches(g, 9, z0, z1, 10, ((0, 4.4, 13.5, 15.6), (0, 4.4, 16.9, 22.2), (6.3, 7.7, 13.9, 22.3)), **SHEET)
    copper_top(b, [(x0, y0 - .04), (x1 + .04, y0 - .04), (x1 + .04, y1 + .04), (12.06, y1 + .04), (12.06, 8.34), (x0, 8.34)], z1); b.sweep([(x0, y0 - .04), (x1 + .04, y0 - .04), (x1 + .04, y1 + .04), (12.06, y1 + .04)], Profile(-.20, 0).to(.015, 0).to(.015, .045).to(-.20, .045).to(-.20, 0), "metal_panel_light", z=z1 + .10, closed=False, lod=MID, bevel=0); b.poly([(x, y, z0) for x, y in ((x0, y0), (x1, y0), (x1, y1), (12.1, y1), (12.1, 8.34), (x0, 8.34))][::-1], "metal_panel_dark")
    w = run(b, [(20.53, y0), (20.53, 11.0), (21.52, 11.0), (21.52, 11.31), (12.1, 11.31), (12.1, 8.34)], z0, None, GR, closed=False, name="granite storey"); e, n = w[0], w[3]
    e.put(GRW, 7.24 - y0, 10.20); e.put(Bay(1.40, z0 - F - .04, (), (2.40,), doors={0: (2.40, 1, GLASS_DOOR)}, mat=BZ, cap=(.07, .06), use="lobby"), 10.24 - y0, F)
    for x in (18.9, 15.6): n.put(GRW, 21.52 - x, 10.20)
    flag(b, [(20.53, 8.9), (22.7, 8.9), (22.7, 11.0), (20.53, 11.0)], F, CON, d=.8)
    for y in (4.6, 9.9): b.mark("light", 21.1, y, 12.2, light="spot")
    b.note("Holmes, north-east corner: glass door beside the granite wall end seen in photographs 095 and 114 between shrubs, its leaf and the way to it guessed")


def holmes_bay(b):
    """White bay at the north-west corner, five storeys on the side of the service yard, with a projecting roof shelf."""
    x0, x1, y0, y1, zt = -19.40, -10.45, 2.70, 9.00, 23.08; q = run(b, [(x1, 8.34), (x1, y1), (x0, y1), (x0, y0), (-19.0, y0)], zt, None, ST, closed=False, name="north-west bay"); f, g = q[1], q[2]; ax, ay = (lambda x: x1 - x), (lambda y: y1 - y)
    cols(f, ax, (-12.65, -17.1), T3, HZ + (GZ,)); cols(f, ax, (-12.65, -17.1), LOWT, 7.15); joints(f, [(ax(-14.45), (9.0, zt))], (20.47, 17.22, 13.92, 12.25))
    cols(g, ay, 6.72, T3, HZ + (GZ,)); joints(g, [], (20.47, 17.22, 13.92, 12.25)); STL = dict(mat="metal_taupe", frame=.06, depth=.12, kind="service", reader=False)
    zg = 6.08; g.put(Door(1.86, 2.25, leaves=2, leaf=Leaf("p", (1,), handle="lever"), **STL), ay(6.45), zg); g.put(Door(1.0, 2.25, leaves=1, leaf=Leaf("p", (1,), handle="lever"), **STL), ay(4.40), zg)
    for k, sp in ((f, None), (g, None)): plinth(k, 8.90, sp)
    q[0].zone(-9, 8.8, GR); q[3].zone(-9, 8.8, GR)
    slab(b, [(-19.85, 2.30), (-19.0, 2.30), (-19.0, 8.34), (-9.95, 8.34), (-9.95, 9.45), (-19.85, 9.45)], 23.08, 23.40, tint=168)
    face(b, [(-9.95, 9.45, 23.40), (-19.85, 9.45, 23.40), (-19.0, 8.34, 23.58), (-9.95, 8.34, 23.58)], (0, 0, 1), "roof_metal_dark"); face(b, [(-19.85, 9.45, 23.40), (-19.85, 2.30, 23.40), (-19.0, 2.30, 23.58), (-19.0, 8.34, 23.58)], (0, 0, 1), "roof_metal_dark")
    b.note("Holmes, north-west bay: basement windows on the axis x -17.1 and the two steel doors to the service yard guessed after openings in the aerial photograph of 2012")


HALLS = (holmes,)
def build(): return [f() for f in HALLS]


if __name__ == "__main__":
    for f in HALLS: f().save(budget=(60000, 9000, 1500), check="--check" in sys.argv)
