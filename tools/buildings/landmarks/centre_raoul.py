"""Raoul Hall (2014), the newest of the six first-year halls: a west wing turned by 12 degrees, a link over the drive of the underground deck, the north block on Eagle Row and
the east block down to the south; lantern tower, two-storey lobby box and bays of blue-grey metal. Shared parts come from centre_firstyear.py.

Frame: x to the east, y to the north, z = world height. W(u, v): the west wing's own frame, u along its south eave, v into the building. Roofs from the lidar of 2018 (3 to 5 cm);
facades from photographs dorms/006, 087, 088, 095, 096, 103, each solved together with the lidar edges (5 to 15 cm)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from centre_firstyear import *

SID, PG, DT, BG, RM, BLU = "siding_zinc", "paint_grey", "paint_charcoal", "paint_bluegrey", "roof_metal_dark", "paver_bluestone"
BT, FL = "cast_stone_rose", "hvac"                                         # belts (darker and more mauve than the wall, photograph 103); flashings
C_, S_ = float(np.cos(np.radians(12.03))), float(np.sin(np.radians(12.03)))
def W(u, v): return (-61.07 + u * C_ - v * S_, -7.534 + u * S_ + v * C_)


H3 = (17.12, 13.82, 10.12)                                               # sills of the fourth, third and second storey; the top windows stand on the belt at 20.48
RS = dict(h=.10, out=.055, ext=.04, mat="stucco_taupe"); T3, S1, T3C, S1C = triple(sill=RS), single(sill=RS), triple(clear=True, use="lobby", sill=RS), single(clear=True, use="lobby", sill=RS)
T3R, S1R = triple(1.52, sill=None), single(1.52, sill=None)
F4 = Window(2.32, 1.52, Screened(1, .95), div_x=[-.58, 0, .58], lights={(k, 0): Screened(1, .95, True) for k in (1, 2)}, use="bedroom", **JOIN)   # four lights, the outer two behind screens
G185 = Window(1.18, 1.85, Fixed(2, [.64], .045, muntin=.045), surround=(P.flat(.15, .03), ST), sill=RS, use="bedroom", **JOIN)
LOW185 = Window(1.18, 1.85, Fixed(2, [.64], .045, muntin=.045), surround=(P.flat(.18, .03), CS), use="lobby", depth=.30, **{k: v for k, v in JOIN.items() if k != "depth"})
TALL = lambda flip=False: Bay(1.25, 2.89, (), (1.39, 1.69), bars=((.625, 1.69, 2.89), (.85 if flip else .40, 0, 1.39)), dark=[(1.39, 1.69)], cap=(.055, .05))
SLOT = Bay(1.22, 7.80, (), (.615, 3.45, 4.045, 7.205), bars=((.585, .615, 3.45), (.585, 4.045, 7.205)), cross=((.02, .585, 2.885), (.02, .585, 6.625), (.585, 1.20, 1.165), (.585, 1.20, 4.62)), dark=[(0, .615), (3.45, 4.045), (7.205, 7.80)], cap=(.075, .06), sill=RS, use="stair")   # staircase slot, photograph 095
TALL_S = Bay(2.06, 6.45, (), (1.60, 2.10, 3.40, 3.85, 5.84), bars=((.60, 0, 3.40), (.60, 3.85, 5.84)), cross=((.02, .60, 4.29), (.60, 2.04, 5.34)), dark=[(3.40, 3.85), (5.84, 6.45)], cap=(.075, .06), use="stair")   # end of the corridor, south gable
LOUNGE = Bay(2.30, 5.69, (.52, 1.78), (2.40, 3.32), own={0: (.67, 4.13), 1: (1.92, 5.26), 2: (.67, 4.13)}, dark=[(2.40, 3.32)], cap=(.075, .06), sill=RS)   # lounge on two storeys above the lawn, photograph 006
N1, N1R = [Window(.54, h, Fixed(1, [.64], .04), sill=q, use="bedroom", lod2=False, **JOIN) for h, q in ((1.60, RS), (1.52, None))]
F4R = Window(2.32, 1.52, Screened(1, .95, True), div_x=[-.58, 0, .58], use="bedroom", **JOIN)
VENT = Window(1.80, .22, Louver(.06), mat="louver", frame=.02, depth=.04, lod2=False)
GLASS_DOOR = Leaf("g", (1,), stile=.10, kick=.22, handle="long", hmat="aluminium")
FRENCH = Leaf("gg", (.74,), stile=.09, kick=.12, handle="lever", hmat="aluminium")
STEEL = Door(1.90, 2.15, leaves=2, leaf=Leaf("p", (1,), handle="lever"), mat="metal_taupe", frame=.06, depth=.10, kind="service")
WS = "limestone_plain"                                                   # white stone under the glass
RBELT = Profile().to(.028, 0).to(.028, .10).to(.046, .10).to(.046, .32).to(.066, .32).to(.066, .46).to(0, .47)   # photograph 103: three strips, each a little proud of the one below
CW = dict(mat=GR, coping=.15, coping_mat=WS, over=.04)


def plinth(f, zc, spans=None, mat=GR):
    """Stucco down to a thin light course (its top at zc), granite below. spans: pieces along the wall where the course runs."""
    f.zone(-9, zc - .10, mat)
    with f.on() as p:
        for u0, u1 in spans or [(0.0, f.L)]: p.box(u0, u1, -.04, 0, zc - .11, zc, CS, tint=150, skip="B", lod=FINE, bevel=0); p.quad((u0, -.012, zc - .11), (u1, -.012, zc - .11), (u1, -.012, zc), (u0, -.012, zc), CS, tint=150, lod=(1,))


def lid(b, rg, z0, z1, planes, mat=FL):
    """Sheet-metal roof of a bay: a thin edge all round and sloping planes on it."""
    b.extrude(rg, z0, z1, mat, top=False, bottom=True, tol=(0, 0, 0), bevel=0)
    for q in planes: face(b, q, (0, 0, 1), mat, tint=140)


def field(f, u0, u1, z1=7.95, z0=4.8, mat=ST):
    """Shallow sunk field round a door or a tall window: a shadow under its head, fine lines at its sides."""
    joints(f, [(u0, (z0, z1)), (u1, (z0, z1))]); f_ = lambda a, c, z, d: p.quad((a, -.007, z - d), (c, -.007, z - d), (c, -.007, z), (a, -.007, z), mat, tint=30, lod=FINE)
    with f.on() as p: f_(u0, u1, z1, .022)


def half_lamp(p, h=.50, r=.115):
    """Half-round wall light of white glass in grey brackets."""
    with p.at(0, 0, 0) as q:
        q.revolve(Profile(r, 0).to(r, h), "lamp_glow", n=(14, 0, 0), arc=(180, 360), caps=False, lod=FINE)
        for z0, z1 in ((-.05, .03), (h - .03, h + .05)): q.revolve(Profile(0, z0).to(r * 1.12, z0).to(r * 1.12, z1).to(0, z1), PG, n=(14, 0, 0), arc=(180, 360), caps=False, lod=FINE)
        q.mark("light", 0, -.06, h / 2, light="wall")


def slim_lamp(p, h=1.35, w=.15, d=.11):
    """Tall flat box light beside the storefront."""
    p.box(-w / 2, w / 2, -d, 0, 0, h, PG, skip="B", lod=FINE, bevel=0); p.quad((-w / 2 + .02, -d - .004, .05), (w / 2 - .02, -d - .004, .05), (w / 2 - .02, -d - .004, h - .05), (-w / 2 + .02, -d - .004, h - .05), "lamp_glow", lod=FINE); p.mark("light", 0, -d, h / 2, light="wall")


def flag(b, rg, z, mat, d=.6, side="concrete_smooth", lod=MID):
    """Paved platform people walk on: level top, skirt into the ground."""
    from shapely.geometry import Polygon
    b.extrude(rg if Polygon(rg).exterior.is_ccw else rg[::-1], z - d, z, side, cap_mat=mat, tol=(0, 0, 0), bevel=0, lod=lod, collide=True)


def raoul():
    from shapely.geometry import Polygon, box
    b = Building("raoul", "Raoul Hall", osm=["way/286360476"], origin=(60, 450), angle=.77, floors=(4.05, 5.05, 5.65, 9.27, 12.97, 16.27, 19.63)); b.services = None; b.thrift = "far"
    SO = dict(soffit=(DT, 150), trim=BG, gutter=PG, lip=WH); pipe = dict(mat=PG, funnel=(19.70, 19.23), fall=.52, box=True)
    # ---- west wing
    w = run(b, [W(.55, 1.42), W(43.55, 1.42), W(43.55, 18.0), W(.55, 18.0)], 22.81, None, ST, name="west wing")
    tiled(b, [W(-.17, 0), W(44.25, 0), W(44.25, 19.41), W(-.17, 19.41)], 22.61, w, gables=[1, 3], name="west roof", holes=[[W(39.3, 14.25), W(45, 14.25), W(45, 20), W(39.3, 20)]], spans={2: [(4.95, None)]}, **SO)
    f = w[0]; ax = lambda u: u - .55; U = (3.2, 7.5, 22.35, 27.25, 32.15, 37.05); V = (3.25, 7.55) + U[2:]
    cols(f, ax, U, F4, 20.48); cols(f, ax, (18.2, 41.45), T3R, 20.48); cols(f, ax, V, T3, H3[:2]); cols(f, ax, U[2:], T3, H3[2]); cols(f, ax, (18.2, 41.45), S1, H3); cols(f, ax, (12.03, 15.08), S1C, 13.82); cols(f, ax, (18.2, 22.35, 27.25, 32.15, 37.0), G185, 6.45)
    f.put(Bay(4.14, 5.66, (1.14, 2.34, 2.88), (1.88, 2.41, 3.28, 5.23), own={2: (.63, 3.98)}, dark=[(2.41, 3.28)], sill=dict(h=.42, out=.06, ext=.06, mat=BT)), ax(13.57), 16.32)
    joints(f, [(ax(u), (20.5, 22.3)) for u in (5.35, 10.0, 16.9, 20.3, 24.8, 29.7, 34.6, 39.3)] + [(ax(u), (9.5, 20.0)) for u in (20.1, 24.05, 25.55, 28.95, 30.45, 33.85, 35.35, 38.75, 40.2)] + [(ax(u), (6.3, 8.95)) for u in (20.1, 24.8, 29.7, 34.6, 39.3)] + [(ax(5.4), (13.6, 20.0)), (ax(16.9), (13.6, 20.0))],
           ((17.00, (0, 10.7)), (17.00, (15.4, f.L)), 13.70, (10.00, (16.4, f.L)), (7.95, (16.4, f.L))))
    spout(f, ax(10.0), 22.16, 13.22, neck=.12, **pipe); spout(f, ax(25.1), 22.16, 5.0, neck=.12, **pipe); spout(f, ax(39.6), 22.16, 4.12, neck=.12, **pipe)
    f = w[3]; av = lambda v: 18.0 - v                                                      # west gable: the staircase in the middle, above the lobby box
    cols(f, av, (3.4, 15.2), T3, H3[:2]); cols(f, av, (3.4, 15.2), F4, 20.48); cols(f, av, 15.2, T3, H3[2]); f.put(Bay(2.2, 7.3, (.72, 1.48), (1.45, 1.95, 3.25, 4.75, 5.25, 6.55), dark=[(1.95, 3.25), (5.25, 6.55)], use="stair"), av(8.6), 14.0); joints(f, [(av(v), (13.6, 20.0)) for v in (5.6, 11.3)], (23.45, (17.00, (0, 8.1)), (17.00, (10.7, f.L))))
    f = w[2]; ax = lambda u: 43.55 - u; U = (3.75, 7.3, 16.7, 19.9, 23.5, 27.15, 30.9, 34.4)     # north side: columns and the lounge window of two storeys from the aerial photographs of 2024 (.2 m)
    cols(f, ax, U + (13.1,), T3R, 20.48); cols(f, ax, U, S1, H3); cols(f, ax, U + (13.1,), G185, 6.45); f.put(S1, ax(13.1), H3[2]); f.put(Bay(2.70, 5.80, (.85, 1.85), (2.22, 3.50, 5.40), own={1: (1.73,), 2: (4.20, .56)}, dark=[(2.22, 3.50)], use="lobby"), ax(13.1), 12.9)
    joints(f, [(ax(u), (6.3, 20.0)) for u in (5.5, 9.5, 14.9, 18.3, 21.7, 28.95, 32.65, 36.3)] + [(ax(u), (20.5, 22.3)) for u in (5.5, 9.5, 11.3, 14.9, 18.3, 21.7, 28.95, 32.65)], ((17.00, (0, 28.9)), (17.00, (32.0, f.L)), (13.70, (0, 28.9)), (13.70, (32.0, f.L)), 10.00, 7.95)); [spout(f, ax(u), 22.16, 4.6, neck=-.12, **pipe) for u in (10.2, 25.3)]
    b.note("Raoul, west wing, north side: storeys three and four measured in the photographs of 2024; the second and the ground storey stand behind trees and repeat the same columns, the top storey is under the eave")
    f = w[1]; joints(f, [(3.0, (20.5, 24.5))], (23.45, (17.00, (0, 3.4)), (13.70, (0, 3.4)), (10.00, (0, 3.4))))
    w.band(20.0, RBELT, BT, tint=20, lod=ALL, gaps=[(1, 3.5, 16.58), (2, 0, 4.3)]); w.band(8.99, RBELT, BT, tint=20, lod=MID, gaps=[(0, 0, 16.2), (3, 6.7, 16.58), (1, 3.5, 16.58), (2, 0, 4.3)])
    # ---- north block
    n = run(b, [(-10.05, 4.31), (9.4, 4.31), (21.45, 4.31), (28.05, 4.31), (28.05, 19.5), (-10.05, 19.5)], 22.79, None, ST, name="north block"); n[1].skip = True
    tiled(b, ring(-10.72, 2.9, 28.85, 20.75), 22.595, n, gables=[1, 3], name="north roof", spans={0: [(0, 19.98), (33.06, None)]}, clip=box(-11.5, 2, 30, 22).difference(Polygon([(9.26, 2), (22.34, 2), (22.34, 2.95), (21.45, 4.31), (9.4, 4.31), (9.26, 2.95)])), **SO)
    f = n[0]; ax = lambda x: x + 10.05
    cols(f, ax, (-4.17, -.43, 3.40), F4, 20.48); cols(f, ax, (-7.98, 7.36), S1R, 20.48); cols(f, ax, -7.98, S1, H3); cols(f, ax, (-4.17, -.43, 3.40), T3, H3); cols(f, ax, 7.36, S1C, H3)
    joints(f, [(ax(x), (20.5, 22.3)) for x in (-6.2, -2.3, 1.5, 5.4)] + [(ax(x), (8.0, 20.0)) for x in (-6.2, -2.95, -1.65, .82, 2.15, 4.65, 6.4)], (17.00, 13.70, 10.00, 7.95)); spout(f, ax(-6.2), 22.16, 4.1, neck=.12, **pipe)
    f = n[4]; ax = lambda x: 28.05 - x; X = (18.3, 14.95, 11.33, 7.5, 3.86, .25, -3.46, -7.08)
    cols(f, ax, (26.1, 22.1) + X, T3R, 20.48); cols(f, ax, X, S1, H3); joints(f, [(ax(x), (4.6, 20.0)) for x in (16.6, 13.15, 9.4, 5.7, 2.05, -1.6, -5.3)] + [(ax(x), (20.5, 22.3)) for x in (24.1, 20.2, 16.6, 13.15, 9.4, 5.7, 2.05, -1.6, -5.3)], (17.00, 13.70, 10.00, 7.95)); [spout(f, ax(x), 22.16, 3.6, neck=.12, eave=1.25, **pipe) for x in (19.3, 4.86, -9.1)]
    f = n[3]; ay = lambda y: y - 4.31
    cols(f, ay, (7.75, 11.88, 16.87), T3R, 20.48); cols(f, ay, (7.75, 11.88), S1, H3); joints(f, [ay(9.8), (ay(13.9), (9.0, 26.0))], (23.45, 17.05, 13.73, 10.00))
    f = n[2]; ax = lambda x: x - 21.45; f.put(S1R, ax(25.80), 20.48); cols(f, ax, 25.75, N1, H3); joints(f, (), (17.02, 13.68, 9.98)); spout(f, ax(24.62), 22.16, 9.5, neck=0, **pipe)
    f = n[5]; ay = lambda y: 19.5 - y; cols(f, ay, 17.0, S1, H3); cols(f, ay, 17.0, S1R, 20.48); joints(f, (), (23.45,))
    n.band(20.0, RBELT, BT, tint=20, lod=ALL, gaps=[(5, 5.5, 13.15)]); n.band(8.99, RBELT, BT, tint=20, lod=MID, gaps=[(5, 5.5, 13.15)])
    # ---- east block: court side with triples, the metal corner to the north block, the south gable; street side with singles
    e = run(b, [(9.0, -36.67), (24.25, -36.67), (24.25, 1.2), (9.0, 1.2)], 22.80, None, ST, name="east block")
    tiled(b, ring(7.62, -37.42, 25.64, 1.68), 22.62, e, gables=[0, 2], name="east roof", **SO)
    tiled(b, ring(9.26, 1.2, 22.34, 9.1), 22.60, None, gables=[0, 2], rakes=[], pitch=23.76, name="roof between east and north block", spans={1: [(0, 1.75)], 3: [(6.15, None)]}, **SO); b.poly([(21.45, 1.2, 22.54), (21.45, 4.31, 22.54), (22.34, 2.95, 22.15), (22.34, 1.2, 22.15)], DT, tint=150)
    k = run(b, [(21.45, 1.2), (21.45, 4.31)], 22.54, None, SID, closed=False, name="east link"); k[0].zone(-9, 9.61, PG)
    flag(b, [(21.46, 1.81), (24.86, 1.81), (28.04, 1.95), (28.04, 4.30), (21.46, 4.30)], 9.45, "mulch_bark", d=3.4, side="mulch_bark")        # planting bed in the niche, level with the quadrangle: the ground of the game falls off here between the two sides of the house
    k[0].put(Bay(2.0, 1.25, (.44, 1.56), cap=(.06, .05), use="stair"), 1.83, 20.58)
    c = run(b, [(9.4, 4.31), (9.4, 1.215), (9.0, 1.215)], 22.24, None, SID, closed=False, name="inner corner")
    f = e[3]; ay = lambda y: 1.2 - y; Y = (-1.14, -4.61, -8.47, -12.18, -16.0, -19.53, -23.48, -27.2, -30.73, -34.15)
    cols(f, ay, Y, S1R, 20.48); cols(f, ay, Y[:4], T3, H3[:2]); cols(f, ay, (Y[0], Y[2], Y[3]), T3, H3[2]); f.put(T3C, ay(Y[1]), H3[2]); cols(f, ay, Y[4:6], S1C, H3); f.put(S1, ay(Y[6]), H3[0]); cols(f, ay, Y[7:], T3, H3[0]); [f.put(VENT, ay(y), 12.12) for y in Y[:2]]
    f.put(Bay(2.50, 5.80, (.85, 1.85), (2.22, 3.50, 5.40), own={1: (1.73,), 2: (4.20, .56)}, dark=[(2.22, 3.50)], use="stair"), ay(-24.10), 9.50)
    joints(f, [(ay(y), (9.5, 20.0)) for y in (.8, -2.35, -3.4, -5.85, -7.3, -9.7, -10.95, -13.4, -15.2, -16.8, -18.75, -20.3)] + [(ay(y), (16.7, 20.0)) for y in (-22.7, -24.3, -26.0, -28.4, -29.5, -31.95, -32.95)] + [((ay(a) + ay(c)) / 2, (20.5, 22.3)) for a, c in zip(Y[:-1], Y[1:])], (17.00, (13.70, (0, 23.75)), (10.00, (0, 23.75)), (7.95, (0, 26.65))))
    for y, z0 in ((.55, 4.1), (-14.26, 5.1), (-21.5, 5.1)): spout(f, ay(y), 22.17, z0, eave=1.38, neck=.12, **pipe)
    f = e[1]; ay = lambda y: y + 36.67; Y = (-30.95, -23.66, -19.6, -15.62, -12.1)            # photographs 095 and 006: staircase slot at the south corner, lounge at the third axis
    cols(f, ay, (-34.54,) + Y, T3R, 20.48); cols(f, ay, Y, S1, H3); f.put(SLOT, ay(-34.54), 10.68); f.put(LOUNGE, ay(-27.27), 16.38); cols(f, ay, -27.2, S1, H3[1:]); f.put(N1R, ay(-9.04), 20.48); cols(f, ay, -9.04, N1, H3); cols(f, ay, (-5.72, -2.05), F4R, 20.48)
    joints(f, [(ay(-32.72), (20.5, 22.3))] + [(ay(y), (9.6, 22.3)) for y in (-29.35, -25.35, -17.6, -13.9)], (17.02, (13.68, (0, 29.2)), (9.98, (0, 29.2)))); [spout(f, ay(y), 22.17, 9.5, eave=1.39, neck=0, **pipe) for y in (-32.65, -21.6, -10.15)]
    f = e[0]; ax = lambda x: x - 9.0                                                           # south gable: photograph 095 and the lidar points on its sills
    cols(f, ax, (12.33, 16.64, 20.88), S1R, 20.48); cols(f, ax, (12.33, 16.64, 20.91), S1, H3[0]); f.put(S1, ax(20.93), H3[1]); f.put(TALL_S, ax(16.63), 9.52)
    f.put(Bay(1.24, 2.17, doors={0: (2.11, 1, GLASS_DOOR)}), ax(20.96), 9.47); joints(f, [(ax(x), (9.6, 20.0)) for x in (14.45, 18.75)], (17.00, (13.64, (6.4, f.L)), (9.98, (6.4, f.L))))
    with f.on(ax(21.0), 11.74) as p: half_lamp(p)
    with f.on(ax(16.63)) as p:                                                                 # triangle of louvres under the ridge
        p.poly([(-3.02, -.012, 24.38), (3.02, -.012, 24.38), (0, -.012, 25.76)], "bronze_dark", lod=MID); W_ = lambda z: 3.02 * (25.76 - z) / 1.38
        for z in np.arange(24.38, 25.68, .092): p.quad((-W_(z), -.045, z), (W_(z), -.045, z), (W_(z + .07), -.014, z + .07), (-W_(z + .07), -.014, z + .07), FRZ, tint=96, lod=FINE)
    e.band(20.0, RBELT, BT, tint=20, lod=ALL, gaps=[(2, 2.8, 15.25)]); e.band(8.99, RBELT, BT, tint=20, lod=MID, sides=[3], gaps=[(3, 26.65, 37.87)])
    for f, sk in ((w[0], (9.45, 24.55, 39.05)), (w[2], (4.3, 18.25, 33.35)), (w[3], ()), (w[1], ()), (n[0], (3.85,)), (n[4], (8.75, 23.2, 37.15)), (n[3], ()), (n[2], (3.17,)), (e[1], (4.02, 15.07, 26.52)), (e[0], ()), (e[3], (.65, 15.46, 22.7))): belt_joints(f, 20.0, RBELT, skip=sk)
    belt_joints(w[0], 8.99, RBELT, u0=16.3, skip=(24.55, 39.05)); belt_joints(n[0], 8.99, RBELT, skip=(3.85,)); belt_joints(e[3], 8.99, RBELT, u1=26.55, skip=(.65, 15.46, 22.7)); belt_joints(n[4], 8.99, RBELT, u0=7.8, skip=(8.75, 23.2, 37.15))
    for q in (w, n, e): q.zone(20.47, 40, "stucco_taupe", 190)                                     # the top storey is painted a darker, yellower tone (photographs 103, 095, 138)
    for f in (w[0], w[2], n[0], n[4], e[1], e[3]): frieze(f, mat=DT)
    for f in (w[1], w[3], n[3], n[5], e[0]): gable_trim(f, mat=DT)
    apron(w[1], [(2.22, 22.57), (7.38, 24.876), (12.54, 22.57)]); apron(n[5], [(4.3, 22.57), (9.35, 24.876), (14.4, 22.57)]); apron(e[2], [(1.91, 22.60), (8.45, 25.479), (14.99, 22.60)])   # lower roofs against the gables
    raoul_corner(b, c); raoul_link(b); raoul_tower(b); raoul_lobby(b, w); raoul_bays(b); raoul_ground(b, w, n, e); raoul_court(b); raoul_forecourt(b); raoul_street(b); raoul_service(b)
    b.entrance = W(13.0, .1); late(b); boots(b)
    rods(b, ((W(.5, 9.705), W(43.6, 9.705)), ((-10.0, 11.825), (28.2, 11.825)), ((16.63, -36.8), (16.63, 1.0)), (W(.5, .55), W(43.6, .55)), (W(.5, 18.86), W(38.6, 18.86)), ((-10.0, 3.45), (8.6, 3.45)), ((-10.0, 20.2), (28.2, 20.2)), ((25.09, -36.8), (25.09, 1.0)), ((8.17, -36.8), (8.17, 1.0))), step=5.8)
    for x, y, r, t in ((9.1, -5.4, 2.5, "glass front of the lounge stands on its floor, photograph 103"), (9.1, -8.8, 1.5, "tall window with a low sill, photograph 103"), (-62.4, -2.1, 6, "glass of the lobby starts .6 m above its floor, photographs 087 and 088"), (24.8, -1.2, 4, "glass room beside the doors stands on a low base, photograph 006")): b.foot_ok(4, t, x=x, y=y, r=r)
    return b


def raoul_corner(b, c):
    """Blue-grey metal and glass in the inner corner between north and east block."""
    f = c[0]; at = lambda y: 4.31 - y
    f.put(Bay(2.70, 9.35, (1.17, 2.43), (1.60, 2.10, 2.60, 4.95, 5.45, 5.95, 8.95), dark=[(1.60, 2.10), (5.45, 5.95)]), at(2.84), 12.15)
    f.put(Window(1.54, 1.20, Fixed(2, 1, .045, muntin=.05), sill=None, use="lobby", **JOIN), at(2.17), 10.30)
    f.put(Bay(2.62, 3.38, (1.30,), (2.30, 2.75), dark=[(2.30, 2.75)], doors={1: (2.30, 1, GLASS_DOOR)}), at(2.83), 3.97)


def raoul_link(b):
    """The link over the drive of the deck: metal walls, tall windows, dark underside."""
    q = run(b, [(-19.6, 6.35), (-10.05, 6.35), (-10.05, 14.0), (-21.2, 14.0)], 22.69, 8.35, SID, name="link", below=0); q[1].skip = q[3].skip = True
    tiled(b, [(-19.6, 5.1), (-10.0, 5.1), (-10.0, 15.2), (-21.8, 15.2)], 22.57, q, gables=[1, 3], rakes=[], pitch=24.54, name="link roof", soffit=(DT, 150), trim=BG, gutter=PG, lip=WH)
    top = Bay(2.45, 2.0, (.55, 1.80), (), own={0: (.60,), 1: (1.78,), 2: (.60,)}, use="stair"); mid = Bay(2.45, 8.58, (.55, 1.80), (1.65, 3.07, 5.33, 6.37), own={0: (3.67, 6.97), 1: (1.15, 4.85, 8.15), 2: (3.67, 6.97)}, dark=[(1.65, 3.07), (5.33, 6.37)], use="stair"); K = dict(cap=(.05, .05), use="stair", lod2=False)
    for f, at, xs in ((q[0], lambda x: x + 19.6, (-14.875, -12.125, -17.535)), (q[2], lambda x: -10.05 - x, (-15.4, -12.6, -18.2))):
        f.put(top, at(xs[0]), 19.85); f.put(mid, at(xs[0]), 10.15)
        for x in xs[1:]: f.put(Bay(.55, 2.25, (), (.60,), **K), at(x), 19.85); f.put(Bay(.55, 2.25, (), (.62,), **K), at(x), 16.50); f.put(Bay(.55, 2.25, (), (.62,), **K), at(x), 13.20); f.put(Bay(.55, 1.57, **K), at(x), 10.20)
        frieze(f, mat=DT)
    b.poly([(-19.5, 6.35, 8.35), (-21.13, 14.0, 8.35), (-10.05, 14.0, 8.35), (-10.05, 6.35, 8.35)], DT)
    b.note("Raoul, link: north side guessed as a mirror image of the south side (photograph 087)")


def raoul_tower(b):
    """Lantern tower at the north-east corner of the west wing: siding, glass round the corner without a post, louvres and a thin flat roof, granite base."""
    q = run(b, [W(43.55, 14.25), W(44.7, 14.25), W(44.7, 19.2), W(39.3, 19.2), W(39.3, 18.0)], 25.03, 6.02, SID, closed=False, name="lantern tower", below=0)
    run(b, [W(39.3, 18.0), W(39.3, 14.25), W(43.55, 14.25)], 25.03, 22.6, SID, closed=False, name="lantern tower, top", below=0, shadow=False)
    up = dict(zs=(1.99, 3.29, 5.38, 6.68, 8.82, 9.34), dark=[(1.99, 3.29), (5.38, 6.68)], use="stair", cap=(.08, .06)); lo = dict(zs=(2.10, 3.40), dark=[(2.10, 3.40)], use="stair", cap=(.08, .06)); a, c, e, g = (1.44, 4.82, 8.30), (.43, 3.78, 7.10), (1.54, 4.90), (.36, 3.79)
    f = q[1]; f.put(Bay(3.33, 10.34, (1.31, 1.96), own={0: a, 1: c, 2: a}, open="R", **up), f.L - 1.665, 13.39); f.put(Bay(3.33, 5.43, (1.31, 1.96), own={0: e, 1: g, 2: e}, open="R", **lo), f.L - 1.665, 6.14)
    f = q[2]; f.put(Bay(3.33, 10.34, (1.37, 2.02), own={0: a, 1: c, 2: a}, open="L", **up), 1.665, 13.39); f.put(Bay(3.33, 5.43, (1.37, 2.02), own={0: e, 1: g, 2: e}, open="L", **lo), 1.665, 6.14)
    run(b, [W(43.55, 13.98), W(44.97, 13.98), W(44.97, 19.47), W(39.03, 19.47), W(39.03, 18.0)], 5.90, None, GR, closed=False, name="base of the tower"); r = [W(43.55, 13.90), W(45.05, 13.90), W(45.05, 19.55), W(38.95, 19.55), W(38.95, 18.0), W(43.55, 18.0)]; b.extrude(r, 5.88, 6.03, WS, tol=(0, 0, 0), bevel=0, lod=MID)
    rg = [W(39.3, 14.25), W(44.7, 14.25), W(44.7, 19.2), W(39.3, 19.2)]; b.sweep(rg, Profile(-.30, .02).to(.06, .02).to(.06, .09).to(-.30, .09), BG, z=24.98, closed=True, lod=MID, bevel=0); b.poly([(*r, 25.02) for r in rg], "roof_membrane_grey")
    v = b.walls([W(39.6, 14.56), W(44.4, 14.56), W(44.4, 18.8), W(39.6, 18.8)], 25.98, 25.02, "louver", name="lantern louvres", below=0, shadow=False, collide=False, tint=20)
    for f in v:
        with f.on() as p: [p.box(u - .04, u + .04, -.03, 0, 25.02, 25.98, PG, skip="BTD", lod=MID, bevel=0) for u in (.04, f.L / 2, f.L - .04)]
    c = [W(38.75, 13.70), W(45.25, 13.70), W(45.25, 19.75), W(38.75, 19.75)]; b.extrude(c, 25.98, 26.10, DT, cap_mat="roof_membrane_grey", tol=(0, 0, 0), bevel=0); b.poly([(*r, 25.975) for r in c][::-1], "wood_soffit"); b.extrude([W(39.6, 14.30), W(44.4, 14.30), W(44.4, 19.0), W(39.6, 19.0)], 26.10, 26.60, PG, cap_mat="roof_membrane_grey", tol=(0, 0, 0), bevel=0)
    for u, v in ((39.8, 14.5), (44.2, 14.5), (44.2, 18.8), (39.8, 18.8)):
        with b.at(*W(u, v), 26.6, lod=FINE) as p: p.box(-.008, .008, -.008, .008, 0, .45, PG, skip="D", bevel=0)
    b.note("Raoul, lantern tower: north side guessed after its east side (photographs 087 and 096)")


def raoul_lobby(b, w):
    """The two-storey lobby box round the south-west corner of the west wing with its glass and the main entrance."""
    F = 5.65; rg = [W(.55, 11.2), W(-.35, 11.2), W(-.35, .30), W(16.72, .30), W(16.72, 1.42)]; q = run(b, rg, 12.98, None, SID, closed=False, name="lobby")
    r = [W(-.55, .10), W(16.92, .10), W(16.92, 1.42), W(.55, 1.42), W(.55, 11.40), W(-.55, 11.40)]; lid(b, r, 12.98, 13.15, [[(*r[0], 13.15), (*r[1], 13.15), (*r[2], 13.19), (*r[3], 13.19)], [(*r[5], 13.15), (*r[0], 13.15), (*r[3], 13.19), (*r[4], 13.19)]], BG)
    f = q[2]; at = lambda u: u + .35; xs = (1.39, 2.74, 3.45, 5.25, 5.92, 7.05, 8.17); G = dict(zs=(2.83, 3.29, 5.04), skip={1: (2.83, 5.04), 4: (5.04,)}, dark=[(2.83, 3.29)], cap=(.08, .07))
    f.put(Bay(8.73, 5.56, xs, own={0: (.52,), 1: (2.23,), 3: (.60,), 4: (2.23,), 6: (2.19,), 7: (.56,)}, **G), .02 + 8.73 / 2, 6.26)
    g = q[1]; g.put(Bay(9.60, 5.56, (1.30, 2.65, 3.35, 5.15, 5.82, 6.95, 8.10), own={0: (.56,), 1: (2.19,), 3: (2.23,), 4: (.60,), 6: (2.23,), 7: (.52,)}, zs=(2.83, 3.29, 5.04), skip={3: (5.04,), 6: (2.83, 5.04)}, dark=[(2.83, 3.29)], cap=(.08, .07)), g.L - .02 - 4.80, 6.26)
    with b.at(*W(-.35, .30), 0, rot=12.03) as p: p.box(-.008, .10, -.008, .10, 6.26, 11.82, WH, skip="TD", bevel=0)
    for path in ([W(.55, 11.23), W(-.38, 11.23), W(-.38, .27), W(11.17, .27), W(11.17, .30)], [W(15.69, .30), W(15.69, .27), W(16.75, .27), W(16.75, 1.42)]): run(b, path, 5.97, None, GR, closed=False, name="base of the lobby", shadow=False, collide=False)
    q.band(5.95, Profile().to(.20, 0).to(.20, .17).to(0, .22), WS, sides=[2, 3], gaps=[(2, 11.52, 16.03)], lod=MID); q.band(5.95, Profile().to(.42, 0).to(.42, .17).to(0, .22), WS, sides=[0, 1], lod=MID)
    # entrance: a deep recess with a cast-stone frame, brick floor, white doors
    f.put(Void(4.13, 11.84 - F + .3, passage=True, depth=1.12, reveal=CS, surround=(P.flat(.17, .04), CS)), at(13.435), F - .3); w[0].put(Void(4.13, 11.84 - F + .3, passage=True, depth=.40, reveal=CS), 13.435 - .55, F - .3)
    r = run(b, [W(11.30, 1.80), W(15.57, 1.80)], 11.95, F - .3, CS, closed=False, name="entrance wall", below=0, shadow=False)[0]; r.zone(8.24, 9.32, CS, 140)
    r.put(Bay(4.09, 2.59, (.66, 2.37, 2.86, 3.51), own={0: (2.15,), 1: (2.33,), 2: (1.05,), 3: (2.20,), 4: (1.05,)}, doors={1: (2.15, 2, GLASS_DOOR)}, cap=(.06, .05), glass="glass_window"), 2.135, F); r.put(Bay(4.09, 2.23, (1.12, 2.35, 2.87), own={2: (.69,)}, cap=(.06, .05), glass="glass_window"), 2.135, 9.32)
    with b.at(*W(0, 0), 0, rot=12.03, lod=FINE) as p:                                        # joints of the cast-stone blocks: on the frame and in the reveals
        for z in np.arange(F + .46, 11.8, .46):
            for u, s in ((11.37, 1), (15.50, -1)): p.quad(*[(u + s * .003, v, z + d) for v, d in (((.30, -.006), (1.42, -.006), (1.42, .006), (.30, .006)) if s > 0 else ((1.42, -.006), (.30, -.006), (.30, .006), (1.42, .006)))], CS, tint=20)
            for a, c in ((11.20, 11.37), (15.50, 15.67)): p.quad((a, .257, z - .006), (c, .257, z - .006), (c, .257, z + .006), (a, .257, z + .006), CS, tint=20)
    fl = [W(11.37, .10), W(15.50, .10), W(15.50, 1.80), W(11.37, 1.80)]; b.poly([(*p, F) for p in fl], BRICK); b.collide_quad(*[(*p, F) for p in fl]); b.mark("light", *W(13.4, 1.0), 11.7, light="spot")
    b.note("Raoul, lobby box: west side guessed after the south side (photographs 087 and 088)")


def raoul_bays(b):
    """Bays that stand forward of the blocks: stucco bay at the south end of the court side, metal corner on Eagle Row, metal bay on the east side."""
    q = run(b, [(9.0, -25.55), (8.50, -25.55), (8.05, -37.30), (15.3, -37.575), (15.3, -36.67)], 16.28, None, ST, closed=False, name="south bay"); f = q[1]; ay = lambda y: (-25.55 - y) * 1.00073
    cols(f, ay, (-27.63, -31.37, -35.12), T3, H3[1:]); cols(f, ay, (-27.57, -31.17, -34.95), LOW185, 5.75); g = q[2]; cols(g, lambda x: x - 8.05, 11.0, T3, H3[1:])
    joints(f, [(ay(y), (9.5, 16.2)) for y in (-29.5, -33.25)], (13.70, 10.00)); joints(g, [(5.0, (9.5, 16.2))], (13.70, 10.00)); g.put(Door(3.0, 2.9, leaves=1, leaf=Leaf("pppp", (.25, .5, .75), hardware=False), mat=PG, kind="garage", reader=False), 11.9 - 8.05, 5.03)
    for s in q: s.zone(-9, 8.99, GR)
    q.band(8.99, RBELT, BT, tint=20, lod=MID)
    r = [(8.44, -25.50), (7.99, -37.36), (15.36, -37.635), (15.36, -36.67), (9.0, -36.67), (9.0, -25.50)]; lid(b, r, 16.28, 16.41, [[(*r[0], 16.41), (*r[1], 16.41), (*r[4], 16.62), (*r[5], 16.62)], [(*r[1], 16.41), (*r[2], 16.41), (*r[3], 16.62), (*r[4], 16.62)]])
    # north-east corner: glass round the corner without a post (photograph 096)
    rg = [(28.05, 15.37), (28.5, 15.37), (28.5, 19.9), (20.4, 19.9), (20.4, 19.5)]; q = run(b, rg, 19.74, 4.50, SID, closed=False, name="north-east bay", below=0); run(b, rg, 4.50, None, GR, closed=False, name="base of the north-east bay").band(4.26, Profile().to(.05, 0).to(.05, .24).to(0, .26), WS, lod=MID); f = q[1]; g = q[2]
    hi = dict(zs=(1.92, 3.26), dark=[(1.92, 3.26)]); lo = dict(zs=(2.30, 3.37, 4.70), dark=[(2.30, 3.37), (3.37, 4.70)]); a, c, d, e = (1.44, 4.75), (.40, 3.71), (1.86, 6.67), (.40, 5.19)
    f.put(Bay(3.10, 5.17, (1.20, 1.84), own={0: a, 1: c, 2: a}, open="R", **hi), f.L - 1.55, 13.55); f.put(Bay(3.10, 7.10, (1.20, 1.84), own={0: d, 1: e, 2: d}, open="R", **lo), f.L - 1.55, 4.55)
    g.put(Bay(3.60, 5.17, (1.20, 1.80, 3.00), own={0: a, 2: a, 3: c}, open="L", **hi), 1.80, 13.55); g.put(Bay(3.60, 7.10, (1.20, 1.80, 3.00), own={0: d, 2: d, 3: e}, open="L", **lo), 1.80, 4.55); g.put(Bay(.95, 5.17, own={0: (.39, 3.95)}, **hi), 6.195, 13.55); g.put(Bay(.95, 7.10, own={0: (5.05,)}, **lo), 6.195, 4.55)
    for r, k in (([(28.5, 15.37, 19.74), (28.5, 19.9, 19.74), (28.05, 19.5, 20.0), (28.05, 15.52, 20.0)], (1, 0, 1)), ([(28.5, 19.9, 19.74), (20.4, 19.9, 19.74), (20.55, 19.5, 20.0), (28.05, 19.5, 20.0)], (0, 1, 1)), ([(28.05, 15.37, 19.74), (28.5, 15.37, 19.74), (28.05, 15.52, 20.0)], (0, -1, 1)), ([(20.4, 19.9, 19.74), (20.4, 19.5, 19.74), (20.55, 19.5, 20.0)], (-1, 0, 1))): face(b, r, k, BG)
    # east side: lounge of two storeys in blue-grey metal above the door to the quadrangle, glass round its south corner without a post (photograph 006)
    q = run(b, [(24.25, -7.45), (24.9, -7.45), (24.9, 2.25), (21.45, 2.25)], 19.80, 11.90, SID, closed=False, name="east bay", below=0); K = dict(zs=(2.37, 3.23), dark=[(2.37, 3.23)]); lo, hi = (.53, 4.0), (1.82, 5.25)
    q[1].put(Bay(7.35, 5.76, (.70, 2.01, 3.32, 4.01, 5.32, 6.67), own={0: lo, 1: hi, 2: hi, 3: lo, 4: hi, 5: hi, 6: lo}, open="L", **K), 7.35 / 2, 13.0); q[0].put(Bay(.58, 5.76, own={0: lo}, open="R", **K), q[0].L - .29, 13.0)
    b.extrude([(24.25, -7.47), (24.92, -7.47), (24.92, 2.27), (21.45, 2.27), (21.45, 1.2), (24.25, 1.2)], 19.80, 19.88, FL, tol=(0, 0, 0), bevel=0); b.poly([(24.25, -7.45, 11.9), (24.25, 1.2, 11.9), (21.45, 1.2, 11.9), (21.45, 2.25, 11.9), (24.9, 2.25, 11.9), (24.9, -7.45, 11.9)], "metal_panel_light")
    q = run(b, [(24.25, -4.25), (24.85, -4.25), (24.85, 1.80), (21.45, 1.80)], 11.90, None, SID, closed=False, name="glass room under the bay"); G = dict(cap=(.06, .05)); lo, hi = (.46,), (1.70,)
    q[1].put(Bay(6.05, 2.27, (1.55, 2.88, 3.61, 4.95), own={0: lo, 1: hi, 2: lo, 3: hi, 4: lo}, open="L", **G), 6.05 / 2, 9.61); q[0].put(Bay(.54, 2.27, own={0: lo}, open="R", **G), q[0].L - .27, 9.61)
    for f in q: f.zone(-9, 9.61, PG)
    for y in (-6.3, -5.0): b.mark("light", 24.6, y, 11.8, light="spot")
    b.note("Raoul, east side: windows of the second and third storey below the tall lounge and at the narrow axis partly behind trees in photograph 006; north side of the metal bay and the niche beside it guessed")


def raoul_ground(b, w, n, e):
    """Ground storey: storefront, tall windows, doors, lights, granite foot."""
    F, T = 4.03, 5.05
    # north block, court side: storefront with a double door between tall windows
    f = n[0]; ax = lambda x: x + 10.05
    f.put(TALL(), ax(-8.19), 4.76); f.put(TALL(), ax(3.27), 4.76); f.put(TALL(True), ax(7.20), 4.76)
    f.put(Bay(6.38, 7.70 - F, (.63, 2.66, 3.28, 4.51, 5.76), (6.27 - F, 6.73 - F), skip={5: (6.27 - F, 6.73 - F)}, own={5: (5.88 - F, 7.25 - F)}, doors={1: (6.27 - F, 2, GLASS_DOOR)}), ax(-2.29), F)
    for x in (-5.89, 1.49):
        with f.on(ax(x), 5.30) as p: slim_lamp(p)
    plinth(f, 4.73, [(0, ax(-5.50)), (ax(.92), f.L)]); [field(f, ax(x) - .96, ax(x) + .96) for x in (-8.19, 3.27, 7.20)]; b.collide_quad((-5.5, 4.0, F), (.9, 4.0, F), (.9, 4.4, F), (-5.5, 4.4, F))
    f = n[5]; ay = lambda y: 19.5 - y; f.put(TALL(), ay(5.62), 4.76); f.put(Bay(.80, 2.70, (), (1.30, 1.58), dark=[(1.30, 1.58)], cap=(.055, .05)), ay(8.95), 4.62); f.put(Bay(.80, 2.70, (), (1.30, 1.58), dark=[(1.30, 1.58)], cap=(.055, .05)), ay(11.9), 4.62); plinth(f, 4.45)
    # north side on Eagle Row: entrance between two lanterns, tall windows, the glazed common room
    f = n[4]; ax = lambda x: 28.05 - x; E = 3.97
    for x in (18.2, 7.55, 3.97): f.put(TALL(), ax(x), 4.70)
    f.put(Bay(4.52, 3.05, (1.26, 1.62, 2.90, 3.26), (1.45, 1.78), dark=[(1.45, 1.78)]), ax(13.02), 4.55); f.put(Bay(5.0, 3.63, (1.00, 1.62, 3.38, 4.0), (2.30, 2.75), doors={2: (2.30, 2, GLASS_DOOR)}), ax(-3.10), E)
    for x in (.34, -6.59):
        with f.on(ax(x), 6.30) as p: can(p, h=.62, r=.11, mat=PG)
    plinth(f, 4.45, [(ax(19.6), ax(-.58)), (ax(-5.62), f.L)]); b.note("Raoul, street entrance: position from its two wall lanterns and the platform in photograph 096; storefront and doors guessed (behind trees)")
    f = n[3]; f.zone(-9, 8.99, GR); n[2].zone(-9, 9.72, CS, 112)
    # west wing: granite foot, the tall door beside the drive
    f = w[0]; at = lambda u: u - .55; plinth(f, 6.25, [(at(16.75), at(40.62))]); f.put(Bay(1.20, 3.95, (.60,), (2.20, 3.45), skip={0: (3.45,), 1: (3.45,)}, own={0: (2.20,), 1: (2.20,)}, doors={0: (2.20, 1, GLASS_DOOR)}, use="stair"), at(41.30), 4.15)
    with f.on(at(41.30), 8.38) as p: p.box(-.17, .17, -.13, 0, 0, .16, PG, skip="B", lod=FINE, bevel=0); p.quad((-.14, -.12, -.007), (-.14, -.01, -.007), (.14, -.01, -.007), (.14, -.12, -.007), "lamp_glow", lod=FINE); p.mark("light", 0, -.2, -.05, light="pack")
    plinth(w[1], 6.25); plinth(w[2], 6.25, [(4.3, w[2].L)]); plinth(w[3], 6.25, [(0, 6.7)])
    b.note("Raoul, door at the east end of the west wing: its lower part is hidden behind the drive's wall in photograph 087")
    # east block, court side: lounge window, doors to the raised terrace, the patio
    f = e[3]; ay = lambda y: 1.2 - y
    f.put(Bay(4.22, 7.70 - 4.12, (1.78, 2.45, 3.63), (2.18, 2.64), own={1: (1.80,), 2: (.60,), 3: (1.80,)}), ay(-3.46), 4.12); f.put(TALL(), ay(-8.28), 4.76)
    f.put(Bay(1.22, 2.62, (.92,), (2.09,), doors={0: (2.09, 1, GLASS_DOOR)}), ay(-12.36), T); f.put(Bay(1.41, 2.62, (1.02,), (2.09,), doors={0: (2.09, 1, GLASS_DOOR)}), ay(-24.36), T)
    for y in (-16.05, -19.55): f.put(Bay(1.30, 2.62, (), (2.09,), doors={0: (2.09, 2, FRENCH)}), ay(y), T)
    for a, c in ((-7.24, -9.32), (-11.42, -13.30), (-15.07, -17.03), (-18.57, -20.53), (-23.32, -25.39)): field(f, ay(a), ay(c), z0=5.2)
    for y in (-13.75, -22.05):
        with f.on(ay(y), 6.83) as p: half_lamp(p)
    f.zone(-9, 4.62, GR)
    with f.on() as p: p.box(ay(-5.60), ay(-10.0), -.04, 0, 4.62, 4.73, CS, tint=150, skip="B", lod=FINE, bevel=0); p.box(ay(1.2), ay(-1.33), -.04, 0, 4.62, 4.73, CS, tint=150, skip="B", lod=FINE, bevel=0)
    # east block, street side: low base; south gable: the way in from the service court
    f = e[1]; f.zone(-9, 9.54, CS, 112); f.put(Bay(2.72, 2.44, (.42, 2.24), own={0: (.50, 2.08), 1: (2.08,), 2: (.50, 2.08)}, doors={1: (2.08, 2, GLASS_DOOR)}, cap=(.06, .05)), 36.67 - 5.64, 9.45)
    f = e[0]; f.zone(-9, 8.99, GR); f.put(Void(2.30, 2.65 + .3, passage=True, depth=2.40, reveal=CON, lintel=dict(h=.35, ext=.25, out=.03, mat=LT)), 16.45 - 9.0, 5.02 - .3)
    r = run(b, [(15.2, -34.30), (17.7, -34.30)], 7.9, 4.7, CON, closed=False, name="service recess", below=0, shadow=False)[0]; r.put(STEEL, 1.25, 5.03); q = [(15.3, -36.95), (17.6, -36.95), (17.6, -34.3), (15.3, -34.3)]; b.poly([(x, y, 5.02) for x, y in q], CON); b.collide_quad(*[(x, y, 5.02) for x, y in q])
    b.note("Raoul, south gable: recess at the service court seen by the lidar (floor at 5.0), its door guessed")


def raoul_court(b):
    """Granite walls of the garden court: raised terrace before the lounge doors, bluestone patio, two garden walls with the pebble brook between them, round basin."""
    T = 5.05
    with b.at(lod=MID) as p:
        p.garden_wall([(9.0, -10.2), (5.5, -10.2), (5.5, -14.9), (6.65, -14.9), (6.65, -17.7), (7.6, -17.7)], 5.60, thick=.44, base=3.5, **CW); p.garden_wall([(9.0, -22.0), (6.3, -22.0), (6.3, -25.0), (4.9, -25.0), (4.9, -29.2), (6.8, -29.2)], 5.60, thick=.44, base=3.7, **CW)
        p.garden_wall([(-8.95, -12.05), (1.4, -12.05)], 4.80, thick=.90, base=3.2, **CW); p.garden_wall([(-9.0, -22.8), (1.6, -22.8)], 5.45, thick=.90, base=3.8, **CW); p.garden_wall([(-6.0, 4.31), (-6.0, 2.3)], 4.62, thick=.50, base=3.4, **CW)
        for x in (-6.79, -6.17, -5.54):
            for y, s in ((-12.508, 1), (-11.592, -1)): p.quad(*[(x + dx * s, y, z) for dx, z in ((-.10, 4.09), (.10, 4.09), (.10, 4.25), (-.10, 4.25))], "shadow_void")
    flag(b, [(9.004, -21.8), (9.004, -10.4), (5.7, -10.4), (5.7, -14.7), (6.85, -14.7), (6.85, -17.5), (7.6, -17.5), (7.6, -21.8)], T, BLU); flag(b, [(9.004, -25.55), (9.004, -22.2), (6.5, -22.2), (6.5, -25.2), (5.1, -25.2), (5.1, -29.0), (8.37, -29.0), (8.50, -25.55)], T, BLU)
    with b.at(-7.2, -5.2, 0) as p:
        p.revolve(Profile(1.62, 3.5).to(1.62, 4.47).to(1.58, 4.50).to(1.22, 4.50).to(1.18, 4.47).to(1.18, 4.30).to(.86, 4.30).to(.86, 4.12), "step_granite", n=(36, 18, 0), caps=False, lod=MID); p.poly([(np.cos(a) * .87, np.sin(a) * .87, 4.13) for a in np.linspace(0, 2 * np.pi, 19)[:-1]], "paver_cobble", lod=MID); p.collide_box(-.9, .9, -.9, .9, 3.6, 4.13)
    for k in range(8):
        with b.at(-7.2, -5.2, 0, rot=45 * k) as p: p.collide_box(-.65, .65, -1.56, -.90, 3.6, 4.50)


def raoul_forecourt(b):
    """Seat wall that holds the planted bed before the lobby; landing, steps and low walls before the door beside the drive."""
    with b.at(lod=MID) as p: p.garden_wall([(-62.64, -8.97), (-60.91, -9.94), (-60.11, -14.1), (-54.74, -12.75), (-54.09, -16.43), (-47.70, -15.2)], 6.60, thick=.40, base=4.6, **CW)
    L = lambda rg: [W(*q) for q in rg]; H, S = 4.13, "step_granite"; flag(b, L([(36.3, -.05), (39.4, -.05), (39.4, 1.45), (36.3, 1.45)]), H, BLU, d=1.0); flag(b, L([(39.4, -.05), (42.0, -.05), (42.0, 1.45), (39.4, 1.45)]), H, CON, d=1.0)
    with b.at(*W(40.05, -.05), H, rot=12.03, lod=MID) as p:
        p.steps(2.8, 2, .125, .36, S, landing=.45)
        for x in (-1.40, 1.40): p.handrail([(x, -.40, 0), (x, -1.65, -.25)], h=.86, r=.021, mat="paint_black", post=2.0, end=.28)
    flag(b, L([(38.5, -2.15), (41.9, -2.15), (41.9, -1.15), (38.5, -1.15)]), H - .25, S, d=.5)
    with b.at(lod=MID) as p: p.garden_wall(L([(35.8, -.57), (38.1, -.57)]), 4.62, thick=.42, base=3.2, **CW); p.garden_wall(L([(42.2, -1.45), (42.2, 1.44)]), 4.22, thick=.42, base=3.0, **CW)


def raoul_street(b):
    """Street entrance on Eagle Row: brick platform with a flight to the sidewalk, ramp and granite planters."""
    F = 3.95; flag(b, [(-7.6, 19.5), (5.2, 19.5), (5.2, 21.0), (5.0, 21.4), (5.0, 23.0), (-2.4, 23.0), (-2.4, 21.3), (-7.6, 21.3)], F, BRICK, d=1.2); S = "step_granite"
    with b.at(1.3, 23.0, F, rot=180, lod=MID) as p:
        p.steps(7.4, 5, .16, .33, S, landing=.35)
        for x in (-3.55, 0, 3.55): p.handrail([(x, -.32, 0), (x, -2.0, -.80)], h=.88, r=.021, mat="paint_black", post=2.3, end=.28)
    b.quad((5.2, 19.5, F), (10.8, 19.5, 3.55), (10.8, 21.0, 3.55), (5.2, 21.0, F), CON, lod=MID); b.collide_quad((5.2, 19.5, F), (10.8, 19.5, 3.55), (10.8, 21.0, 3.55), (5.2, 21.0, F))
    with b.at(lod=MID) as p:
        p.garden_wall([(10.2, 21.2), (5.2, 21.2), (5.2, 23.3), (5.2, 24.9), (10.3, 23.9)], [4.05, 4.40, 4.30, 3.85, 3.42], thick=.40, base=2.7, **CW); p.garden_wall([(-2.6, 24.8), (-2.6, 24.4), (-2.6, 22.9), (-2.6, 21.5), (-7.8, 21.5), (-7.8, 19.5)], [3.88, 3.88, 4.40, 4.40, 4.40, 4.40], thick=.40, base=2.6, **CW)


def raoul_service(b):
    """Service court south of the gable (floor at 5.0): canopy and roller door in the south bay, retaining wall up to the lawn on the street side, down to Holmes Hall."""
    A, C, D = 8.25, 14.4, .62; zt, zf, h = 9.74, 9.56, .15
    with b.at(0, -37.30, 0, lod=MID) as p:
        p.quad((A, -D, zf), (C, -D, zf), (C, 0, zt), (A, 0, zt), RM); p.quad((A, -D, zf - h), (C, -D, zf - h), (C, -D, zf), (A, -D, zf), DT); p.quad((A, 0, zf - h), (C, 0, zf - h), (C, -D, zf - h), (A, -D, zf - h), DT)
        p.poly([(A, 0, zf - h), (A, -D, zf - h), (A, -D, zf), (A, 0, zt)], DT); p.poly([(C, -D, zf - h), (C, 0, zf - h), (C, 0, zt), (C, -D, zf)], DT)
    b.mark("light", 11.9, -37.6, 9.3, light="pack")
    W3 = [(17.42, -36.9), (17.50, -43.0), (17.52, -51.85)]
    with b.at(lod=ALL) as p: p.garden_wall(W3, [9.45, 9.45, 9.45], thick=.45, base=4.2, **CW)
    with b.at(lod=MID) as p: spears(p, [(x, y, 9.45) for x, y in W3])                             # photograph 095: spear heads at 10.25
    b.note("Raoul, service court: heights, retaining wall and ledge from the lidar, fence from photograph 095; roller door under the ledge guessed")


HALLS = (raoul,)
def build(): return [f() for f in HALLS]


if __name__ == "__main__":
    for f in HALLS: f().save(budget=(60000, 9000, 1500), check="--check" in sys.argv)
