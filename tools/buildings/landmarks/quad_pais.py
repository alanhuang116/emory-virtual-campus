"""PAIS, Psychology and Interdisciplinary Sciences, 36 Eagle Row (HOK 2009). Emory no. 2045, OSM way/167837153. A bar with a bend: tiled roof and stone windows to the west, glass and grey metal over an
arcade to the court it shares with Atwood.

Frame: x runs to the right (north-north-east) along the court side of the north arm, y into the building (west), z = world height; origin (-316.8, 30.7) = outer bend of the eaves, angle 66.7. The south arm is turned
by 29.1 degrees: B(u, v). Roofs from the 2018 lidar; north end and court side from seven photographs solved together (poses/pais.json, rms 1 to 3 px): 2 to 5 cm on the north end, 5 to 15 cm on the court.
West side from the leaning aerial of 2025 (rows and pitch of the windows), south end mostly guessed (notes)."""
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
import numpy as np
import shapely
from kit import *
from kit.mesh import earcut2
from scipy.interpolate import LinearNDInterpolator
from _quad_four import Glaz, frugal, layout, leaf, line, rebate, rise, skirts

ST, LS, GR, PK, PS, MT, MD, WH, SO, DK, FL_, CON, RF = "stucco_bright", "limestone_dressed", "granite_umber", "cast_stone", "marble_rosa", "metal_panel_gloss", "paint_charcoal", "paint_white", "paint_ivory", "bronze_dark", "flags_trio", "step_concrete", "roof_tpo"
RO, IR = "marble_rose", "paint_black"                                                       # the redder stones of the courses; rails, fences and hoops
GA, GC = "granite_ashlar", "step_granite"                                                  # coursed granite of the garden walls and its coping
WT, LT, KT, GT, CT, ET, YT, RT = 128, 128, 36, 110, 118, 128, 190, 96                      # tints: stucco, limestone, pink marble, metal, columns, ceilings, garden walls, white membrane
JO, JK = np.array([0, .0504]), np.array([1., 1.])                                          # joints of the limestone: 4 by 2 feet, a course ends at -15.90
SN, CS = .48634, .87377
B = lambda u, v: (CS * u - SN * v, SN * u + CS * v); B_u = lambda p: CS * p[0] + SN * p[1]   # south arm to base frame; u of a point
GF, FC, STR, SOF = -16.55, -12.585, -10.765, 7.0                                           # floors of the north entrance and of the arcade, stone string, soffit of the eaves
GRT, WS, FB = -15.90, -11.98, -13.79                                                       # top of the granite foot, sill of the strip windows, underside of the glass tower
BAND = (-6.86, -2.96, .94, 4.84)                                                           # tops of the pink courses
ROWS = ((-7.66, -6.90, -4.96), (-3.76, -3.00, -1.06), (.14, .90, 2.84))                    # curtain walls: sill, transom, head
FF, FT, TP, PR, SR = -8.95, -7.66, 4.04, 5.45, 4.35                                        # fascia foot and top, foot and top of the parapet, roof behind it
YA, VB = -26.40, -25.90                                                                    # metal fronts of the two arms
VS, VR, CAP, UM, UE, UD, TRZ, ZB = -23.66, -21.90, -10.92, -24.25, -31.87, -36.2, -9.82, 3.76    # south arcade: front of the flat block, back of the recess, cap of the stone front, its two ends, side door; transoms; soffit of the slot = top of the white bay
XN, XK = 52.03, 10.0                                                                       # north end of the strip, corner at the slot
PA = [11.3 + 8.644 * k for k in range(5)]; PB = [-18.5 - 7.8 * k for k in range(3)]        # pilasters
CA = [11.18 + 8.643 * k for k in range(5)]; CB = [-10.7, -18.5, -26.3, -34.1]              # round columns
GY, GV = -23.70, -23.285                                                                   # glass behind the arcades
R0, C0 = 11.95, (8.93, -38.35)                                                             # curve of the parapet
ARC = [(C0[0] + R0 * np.cos(np.radians(a)), C0[1] + R0 * np.sin(np.radians(a))) for a in np.linspace(119.1, 90, 9)]
P2 = np.array([2.56, -30.84]); D2, E2 = np.array([.5270, .8499]), np.array([-.8499, .5270])   # white bay: outer corner, direction of its front, of its sides (inward)
LB = 6.69; P1 = P2 + E2 * 2.62; NB = P2 + D2 * LB                                           # its south and north corner
XC = np.array([XK, YA]); S2 = XC + E2 * 4.37; S1 = S2 - D2 * ((XC - NB) @ D2); S0 = S1 - D2 * .24; J = tuple(S2 + D2 * ((GY - S2[1]) / D2[1]))      # slot: outer corner, its glazed screen S1 to S2 that runs on to S0 under the bay and to J at the arcade glass
EW = NB + E2 * 4.34 - D2 * .24                                                              # inner end of the white wall
KF = np.array([-7.516, -30.835]); DF = np.array([.5235, .8520]); MF = [KF + DF * (0 if k == 0 else .431 + 1.178 * (k - 1)) for k in range(8)]    # glass facet of the lobby: mullions
DN = np.array([-2.60, -22.80])                                                              # north post of the court entrance
CN = [tuple(S2), (XK, YA), (XN, YA), (XN, -24.31)]; CS_ = [B(-40.05, VB), tuple(P1)]        # edges of the arcade ceilings, the arcade on their left
BEND = (1.718, -8.6); H1 = 11.78                                                          # edge of the upper flat roof
HV, HE, HF, HS, WP = 11.45, 11.69, 11.57, 11.53, .88                                        # upper flat roof: valley with the drains, open edge above the tiles, foot of the parapet, south block; breadth of the lower parapet
zt = lambda y: 4.31 + (y + 25) * .019                                                      # terrace beside the upper storey: it falls to the court
ZC, ZP = -8.95, -9.175                                                                      # ceilings: of the arcades, under the white bay
STEP = lambda t: tuple(P1 - D2 * .19 + E2 * t)                                              # edge between the two; it meets the glass at the fifth mullion of the lobby
xn = lambda y: 55.14 - .111 * (y + 24)                                                     # wall plane of the north end
TOP = Profile(0, 0).to(.025, 0).to(.025, .16).to(0, .17); THIN = Profile(0, 0).to(.02, 0).to(.02, .07).to(0, .075)
RNG = np.random.default_rng(36)
SIDE, FRAME = (MD, 70), (.13, .115, .13)                                                   # cheeks of the uprights in every curtain wall; frame round the bays of the glass box: sides, foot, head
flat = lambda R, z: [(x, y, z) for x, y in R]; down = lambda R, z: flat(R, z)[::-1]


# ================================================================================================ openings
class Bay(Opening):
    """Curtain wall over several storeys, seen flush with the metal round it. fins: x of the deep caps; thin: x of the butt joints between two panes; rows: (sill, transom, head) above the foot, metal between them. dark: half the width of the butt joints; light: tint of the level bars; border: True = a frame round every closed panel and round the whole bay, "line" = only fine lines in the panels."""
    eased = False; slack = .04
    def __init__(s, w, h, fins, thin, rows, *, d=.095, cap=.06, foot=.045, edge=.06, spandrel=None, bar=.05, border=False, dark=.008, light=None, **k):
        s.fins, s.thin, s.rows, s.d, s.cap, s.foot, s.edge, s.sp, s.bar, s.border, s.dark, s.light = fins, thin, rows, d, cap, foot, edge, spandrel, bar, border, dark, GT + 40 if light is None else light; super().__init__(w, h, **{"depth": .03, "use": "office", **k})
    def closed(s):
        z = [0, *[q for r in s.rows for q in (r[0], r[2])], s.h]; return [(a, c) for a, c in zip(z[::2], z[1::2]) if c - a > .02]
    def fill(s, p, mat):
        a, h, g, m = s.w / 2, s.h, s.depth, MT; keep, p._tint = p._tint, GT; X = [-a, *s.fins, a]; G = "glass_curtain"
        for x0, x1 in zip(X, X[1:]):
            T = [t for t in s.thin if x0 < t < x1]
            for z0, zt, z1 in s.rows:
                p.panes((x0, *T, x1), [z0, zt, z1] if zt else [z0, z1], g, G)
                for t in T: p.quad((t - s.dark, g - .008, z0), (t + s.dark, g - .008, z0), (t + s.dark, g - .008, z1), (t - s.dark, g - .008, z1), DK, lod=FINE)
                for z, e0, e1, o in ((z0, .03, .035, .05), (zt, s.bar / 2, s.bar / 2, .045), (z1, .03, .02, .045)):
                    if z: p.box(x0, x1, -o, g, z - e0, z + e1, m, skip="BLR", tint=s.light, bevel=0, lod=FINE)
            for z0, z1 in s.closed():
                e0, e1 = z0 + (.02 if z0 > .01 else 0), z1 - (.03 if z1 < h - .01 else 0)
                if s.sp: p.panes((x0, *T, x1), (e0, e1), g, s.sp)
                else:
                    p.quad((x0, .012, e0), (x1, .012, e0), (x1, .012, e1), (x0, .012, e1), m, lod=FINE)
                    for t in T: rise(p, t, e0, e1, .006, .004)
                    if s.border and e1 - e0 > .3:
                        A, C, j, o = (.105, .105, .05, .07) if s.border == "line" else (FRAME[0] + .07 if x0 == -a else s.cap / 2 + .07, FRAME[0] + .07 if x1 == a else s.cap / 2 + .07, .13, .13)
                        for t0, t1 in zip((x0, *T), (*T, x1)): i0, i1 = t0 + (A if t0 == x0 else j), t1 - (C if t1 == x1 else j); line(p, i0, i1, e1 - o, y=.007, h=.0035); [rise(p, i, e0 + (.02 if o < .1 else .16), e1 - o, y=.007, w=.0035) for i in (i0, i1)]
        def cap(x0, x1, y, no, l): p.quad((x0, y, 0), (x1, y, 0), (x1, y, h), (x0, y, h), m, lod=l); p.box(x0, x1, y, g, 0, h, *SIDE[:1], tint=SIDE[1], skip="BTDF" + no, bevel=0, lod=l)      # bright front, dark cheeks
        for x in s.fins: cap(x - s.cap / 2, x + s.cap / 2, -s.d, "", MID)
        if s.border is True:
            e, f0, f1 = FRAME
            for q in ((-a, -a + e, 0, h, "B"), (a - e, a, 0, h, "B"), (-a + e, a - e, 0, f0, "BLR"), (-a + e, a - e, h - f1, h, "BLR")): p.box(*q[:2], -.05, g, *q[2:4], m, skip=q[4], tint=GT + 50, bevel=0, lod=FINE)
        else:
            for x0, x1, q in ((-a, -a + s.edge, "L"), (a - s.edge, a, "R")): cap(x0, x1, -s.foot, q, FINE)
        for z0, zt, z1 in s.rows: p.quad((-a, g, z0), (a, g, z0), (a, g, z1), (-a, g, z1), G, lod=(1,)); p.quad((-a, 0, z0), (a, 0, z0), (a, 0, z1), (-a, 0, z1), G, lod=FAR)
        for z0, z1 in s.closed(): p.quad((-a, g, z0), (a, g, z0), (a, g, z1), (-a, g, z1), s.sp or m, lod=(1,)); p.quad((-a, 0, z0), (a, 0, z0), (a, 0, z1), (-a, 0, z1), s.sp or m, lod=FAR)
        p._tint = keep


def hole(h, wide=1.20, mid=.65, lintel=True, **k):
    """Window in the stucco: four panes in grey metal, lintel of pink marble."""
    return Window(wide, h, div_x=[0], div_z=[h * mid], mat=MT, frame=.055, mullion=.05, **{"depth": .15, "use": "office", "reveal": MT, "lintel": dict(h=.24, ext=.13, out=.035, mat=PK) if lintel else None, **k})


def stones(p, a, c, z, rng):
    """The single stones of a pink course between a and c, its top at z: some redder, some nearly beige."""
    n = max(1, round((c - a) / 1.27)); X = np.linspace(a, c, n + 1); X[1:-1] += rng.uniform(-.09, .09, n - 1)
    for x0, x1 in zip(X, X[1:]):
        m, t = (RO, int(rng.integers(95, 165))) if rng.random() < .55 else (PK, int(rng.integers(0, 80)))
        p.quad((x0 + .002, -.040, z - .197), (x1 - .002, -.040, z - .197), (x1 - .002, -.040, z - .003), (x0 + .002, -.040, z - .003), m, tint=t, seed=int(rng.integers(255)), lod=FINE)
        if x1 < c - .01: p.quad((x1 - .003, -.046, z - .199), (x1 + .003, -.046, z - .199), (x1 + .003, -.046, z - .001), (x1 - .003, -.046, z - .001), "granite_brown", tint=60, lod=FINE)


# ================================================================================================ stone and stucco: north, west, south
def shell(b):
    path = [(45.5, -24.31), (xn(-24.31), -24.31), (xn(-11.2), -11.2), (xn(-11.2) - .08, -11.209), (52.78, -3.45)]
    for xc in (52.78, 35.58, 18.38): path += [(xc, -3.45)] * (xc < 50) + [(xc - 16.994, -5.302) if xc > 20 else (.467, -5.403)]
    path += [B(-2.22, -3.1), B(-42.45, -3.1), B(-42.45, -13.9), B(-44.85, -13.9), B(-44.85, VS), B(-40.05, VS)]
    w = b.walls(path, z1=SOF, mat=ST, tint=WT, closed=False, below=.7, name="shell", shadow=False); n = len(path) - 1
    E, N, _, NR = w[0], w[1], w[2], w[3]; Wa = [w.near(xc - 8, -4.3) for xc in (52.78, 35.58, 18.38)]; Wb = w.near(*B(-22, -3.1)); SW, SS, SE = w.near(*B(-42.45, -8)), w.near(*B(-44.85, -19)), w.near(*B(-42.4, VS)); ST_ = w.near(*B(-43.6, -13.9)); SB = (SS, SE, ST_)
    E.gable((0, 11.9), (E.L, 11.9)); q = N.u_of(xn(-15.9), -15.9); N.gable((0, 11.9), (q, 11.9), (q + .001, SOF)); [f.gable((0, H1), (f.L, H1)) for f in SB]
    w.zone(-20, STR, LS, LT); w.zone(-20, GRT, GR)
    for f in w: f.uv0, f.uvk = JO, JK
    for f in SB: f.zone(CAP, STR, ST, WT)
    vis = [f for f in w if f is not E and f is not SE]
    for z in BAND: w.band(z - .20, Profile(0, 0).to(.03, 0).to(.03, .20).to(0, .20), PK, sides=vis, tint=KT, tol=(0, .02, .3), min_out=(0, .02, .3))
    w.band(STR, Profile(0, 0).to(.085, .0).curve(.03, .045).curve(-.03, .045, False).to(0, .10), LS, sides=[f for f in vis[1:] if f not in SB], tint=LT, tol=(0, .03, .3), min_out=(0, .02, .3))
    north(b, w, E, N, NR)
    # west side: four windows in every block of the north arm, twelve and a glass bay in the south arm
    H = {.94: 2.36, -2.96: 1.95, -6.86: 1.95, -12.0: 2.8, -15.7: 1.8}; W = {v: hole(h, use="office" if v > -14 else "lab") for v, h in H.items()}
    for f, xc in zip(Wa, (52.78, 35.58, 18.38)):
        us = [(2.68 + 4.267 * i) / .9941 for i in range(4)]
        for v, o in W.items(): f.row(o, v, us)
    L = lambda u: Wb.u_of(*B(u, -3.1)); us = [L(u) for u in (-3.95, -6.45, -8.85, -11.95, -14.35, -16.85, -27.85, -30.25, -32.75, -35.65, -38.15, -40.65)]
    for v, o in W.items(): Wb.row(o, v, us)
    tower(b, (*B(-22.4, -3.1), 0, 29.1 + 180), "west glass bay", 6.20, 1.70); Wb.put(Doors(4.66, FB - GF - .03, 0, 2.265, kind="exit"), L(-22.4), GF)
    with b.at(*B(-22.4, -3.1), 0, rot=29.1 + 180) as p: p.terrace([(-1.70, -1.90), (1.70, -1.90), (1.70, .02), (-1.70, .02)], GF - .010, "walk_concrete", wall_mat=CON, below=.5, coping=False, edges=(0, 1, 3))
    for u in (-10.4, -34.3): spout(b, Wb, L(u), 6.9)
    for f, u in zip(Wa, (.35, .35, .35)): spout(b, f, u, 6.9)
    for f in (*Wa, Wb, SW, SS):
        with f.on() as p:
            for z in BAND:
                line(p, .01, f.L - .01, z - .20 - .577, h=.011, mat=ST, tint=24)
                for a, c in {id(Wb): ((.01, L(-22.4 + 2.82)), (L(-22.4 - 2.82), f.L - .01)), id(SS): ((.01, SS.L / 2 - .82), (SS.L / 2 + .82, f.L - .01))}.get(id(f), ((.01, f.L - .01),)): stones(p, a, c, z, RNG)
    # south end
    k = [2.6, 8.2]
    for v, o in W.items():
        if v > -13: SW.row(o, v, k)
    SW.put(hole(1.9, 1.9), 8.2, -15.8)
    SW.put(Door(1.1, 2.25, leaves=1, leaf=Leaf("p", ()), mat=MT, depth=.15, use="stair", kind="exit", extra=lambda p: rebate(p, (-.48, .48), .203, 2.18), lintel=dict(h=.24, ext=.13, out=.035, mat=PK)), 2.6, GF + .04)
    with SW.on(2.6, 0) as p: p.terrace([(-.85, -1.65), (.85, -1.65), (.85, .02), (-.85, .02)], GF + .030, "walk_concrete", wall_mat=CON, below=.5, coping=False, edges=(0, 1, 3))
    SS.put(Tall(1.62, 19.97), SS.L / 2, WS); base(b, SS); frugal((*Wa, Wb, SW))
    return w


def base(b, SS):
    """Low limestone course with a rounded ledge round the flat south block, on into the arcade and along the ribbon window there."""
    g = GV - .15; m = VS + SS.L / 2; a, c = m + .81, m - .81; r = [B(-42.45, -13.825), B(-44.925, -13.825), B(-44.925, a), B(-44.925, c), B(-44.925, VS - .075), B(-39.975, VS - .075), B(-39.975, VR - .075), B(UE - .075, VR - .075), B(UE - .075, g), B(UM, g), B(UM, GV - .005)]
    w = b.walls(r, z1=[CAP, CAP, WS, *[CAP] * 7], mat=LS, tint=LT, closed=False, below=.7, name="south base", shadow=False); w.zone(-20, GRT, GR); mid = w[2]
    for f in w: f.uv0 = np.array([.45, .15])
    w.band(CAP, Profile(0, 0).curve(.05, .055).curve(-.05, .055, False).to(-.17, .115), LS, sides=[f for f in w if f is not mid], tint=LT, tol=(0, .03, .3), min_out=(0, .02, .3))
    for v, u0, u1 in ((a, -44.925, -44.85), (c, -44.85, -44.925)): b.quad((*B(u0, v), WS), (*B(u1, v), WS), (*B(u1, v), CAP + .11), (*B(u0, v), CAP + .11), LS, tint=LT, lod=MID)
    ledge(mid, mid.L / 2, WS)
    k = w.near(*B(-36, VR - .075)); c = k.u_of(*B(UD, VR)); k.put(Void(3.60, CAP - FC + .17, depth=.075), c, FC - .05)
    with w.near(*B(-39.975, -23)).on(.335, -12.16) as p: p.box(-.07, .07, -.035, 0, -.08, .08, "bronze_dark", skip="B", bevel=0, lod=FINE); p.box(-.05, .05, -.045, -.035, -.06, .06, "metal_panel_dark", skip="B", bevel=0, lod=FINE)
    return w


class Tall(Opening):
    """Strip window of a stair: dark glass from storey to storey, bars in pairs at every floor; its sill stands at WS."""
    eased = False
    def __init__(s, w, h, flight=False, **k): s.flight = flight; super().__init__(w, h, **{"depth": .11, "use": "stair", **k})
    def fill(s, p, mat):
        a, h, y, yb = s.w / 2, s.h, s.depth, s.depth + .05; Z = [z - WS for z in (-8.87, -7.64, -6.88, -4.96, -3.73, -2.98, -1.06, .17, .92, 2.84, 4.07, 4.82)]; keep, p._tint = p._tint, GT
        p.frame(-a, a, 0, h, .065, y - .05, yb, MT, lod=FINE)
        for z in Z: p.box(-a + .06, a - .06, y - .045, yb, z - .032, z + .032, MT, skip="BLR", bevel=0, lod=FINE)
        p.panes((-a + .05, a - .05), [.05, *Z, h - .05], y + .012, "glass_curtain")
        for z0, z1 in zip([0, *Z[1::2]], [*Z[1::2], h]): p.quad((-a, y, z0 + .04), (a, y, z0 + .04), (a, y, z1 - .04), (-a, y, z1 - .04), "glass_curtain", lod=(1,))
        if s.flight:                                                                     # the lowest flight of the stairs shows through the glass
            for x0, x1, o, l in ((-a + .067, a - .067, .003, FINE), (-a, a, -.012, (1,))): p.quad((x0, y + o, 1.21), (x1, y + o, .52), (x1, y + o, .80), (x0, y + o, 1.70), "spandrel_olive", tint=0, lod=l)
            for x0, x1, z0, z1 in ((-.744, -.20, 5.95, 5.95), (-.20, .744, 5.95, 5.50), (-.744, .744, 3.07, 3.07)): p.quad((x0, y + .003, z0 - .38 + .13 * (z0 < 4)), (x1, y + .003, z1 - .38 + .13 * (z0 < 4)), (x1, y + .003, z1), (x0, y + .003, z0), "spandrel_olive", tint=0, lod=FINE)
            for z0, z1, w in ((1.80, .92, .022), (2.62, 1.74, .022)): p.quad((-a + .067, y + .003, z0 - w), (a - .067, y + .003, z1 - w), (a - .067, y + .003, z1 + w), (-a + .067, y + .003, z0 + w), DK, lod=FINE)
        p.quad((-a, yb, 0), (a, yb, 0), (a, yb, h), (-a, yb, h), MT, lod=(1,)); p.quad((-a, 0, 0), (a, 0, 0), (a, 0, h), (-a, 0, h), "glass_curtain", lod=FAR); p._tint = keep


def spout(b, f, u, z1, z0=None):
    """Grey downspout of the west side."""
    g = (b.ground(*f.point(u, .2)) if z0 is None else z0) - .05
    with f.on(u) as q, q.at(tint=225) as p: p.pipe([(0, -.10, z1), (0, -.10, g)], .052, MT, n=(10, 4, 0), caps=False)


def taper(p, z0, w0, d0, z1, w1, d1, y, mat, lod=MID):
    """Box that grows from w0 by d0 at z0 to w1 by d1 at z1, its back at y."""
    A, C = [[(-w / 2, y, z), (-w / 2, y - d, z), (w / 2, y - d, z), (w / 2, y, z)] for z, w, d in ((z0, w0, d0), (z1, w1, d1))]
    for i in range(3): p.quad(A[i], A[i + 1], C[i + 1], C[i], mat, lod=lod)


def drain(b, f, u, top, g, out=.085):
    """Round downspout of the north end: it bends outward over the string course into a tapered leader box and ends in a cast-iron boot with a cleanout."""
    y = -out - .02; c = -out - .135
    with f.on(u) as q, q.at(tint=225) as p:
        p.pipe([(0, -.10, top), (0, -.10, STR + .46), (0, c, STR + .14), (0, c, -10.97)], .054, MT, n=(10, 5, 0), caps=False)
        taper(p, -11.06, .355, .25, -10.98, .355, .25, y, MT); p.quad((-.1775, y - .25, -10.98), (.1775, y - .25, -10.98), (.1775, y, -10.98), (-.1775, y, -10.98), "shadow_void", lod=MID)
        taper(p, -11.41, .17, .16, -11.06, .315, .225, y, MT); taper(p, -11.075, .355, .25, -11.06, .355, .25, y, MT, FINE)
        p.pipe([(0, c, -11.40), (0, c, -15.64)], .054, MT, n=(10, 5, 0), caps=False)
        taper(p, -15.885, .255, .205, -15.62, .120, .120, y, MT); p.box(-.15, .15, y - .22, -out, -16.01, -15.885, MT, skip="B", bevel=0, lod=MID); p.box(-.108, .108, y - .18, -out, g - .15, -16.01, MT, skip="BTD", bevel=0, lod=MID)
        p.pipe([(.01, y - .17, -16.22), (.01, y - .215, -16.22)], .055, MT, n=(14, 0, 0), lod=FINE); p.box(-.012, .032, y - .235, y - .21, -16.242, -16.198, MT, skip="B", bevel=0, lod=FINE)
        for z in (-16.12, -16.38): p.box(-.138, -.108, y - .10, -out, z - .035, z + .035, MT, skip="BR", bevel=0, lod=FINE)


def ledge(f, u, z, w=1.86):
    """Sill of a strip window: two stones of the darker pink marble."""
    with f.on(u, z) as p:
        for a, c in ((-w / 2, -.004), (.004, w / 2)): p.box(a, c, -.055, .02, -.21, .005, PS, skip="B", seed=int(40 + 9 * a), lod=MID)


class Blades(Opening):
    """Band of louvres in n lights between upright frames: one sloping face per blade before a dark back."""
    eased = False
    def __init__(s, w, h, n, **k): s.n = n; super().__init__(w, h, **{"depth": .10, "use": "hall", **k})
    def fill(s, p, mat):
        a, h, y, m = s.w / 2, s.h, s.depth, "metal_panel_light"; X = np.linspace(-a, a, s.n + 1); N = max(1, round(h / .168)); t = h / N      # from the ground light blades before dark gaps, from the air a dark band: the tops of the blades lie in the shade of the head
        p.quad((-a, y, 0), (a, y, 0), (a, y, h), (-a, y, h), "shadow_void", lod=FINE)
        for x0, x1 in zip(X, X[1:]):
            for k in range(N): p.quad((x0 + .04, .012, k * t + .012), (x1 - .04, .012, k * t + .012), (x1 - .04, .07, (k + .78) * t), (x0 + .04, .07, (k + .62) * t), "louver", tint=40, lod=FINE)
        for i, x in enumerate(X): p.box(x - .04 * (i > 0), x + .04 * (i < s.n), -.004, y, 0, h, m, skip="BTD", bevel=0, lod=FINE)
        p.quad((-a, y, 0), (a, y, 0), (a, y, h), (-a, y, h), "louver", tint=0, lod=(1,)); p.quad((-a, 0, 0), (a, 0, 0), (a, 0, h), (-a, 0, h), "louver", tint=0, lod=FAR)


# ================================================================================================ north end
def north(b, w, E, N, NR):
    y2u = lambda y: N.u_of(xn(y), y); q = y2u(-15.9)
    lo = N.pier(0, N.L, -17.4, STR, .085, wrap=(9.0, 0), mat=LS, tint=LT, name="north base"); lo.zone(-20, GRT, GR); F = lo.front_side; m = lambda y: F.u_of(xn(y), y)
    for f in lo: f.uv0, f.uvk = JO + (.41, 0), JK
    F.uv0 = JO + (.6096 - m(-16.45), 0)                                                    # upright joints where the photographs show them
    lo.band(STR - .001, Profile(0, 0).curve(.035, .045).curve(-.035, .045, False).to(-.085, .10), LS, tint=LT, tol=(0, .03, .3), min_out=(0, .02, .3))
    s = y2u(-21.23); N.put(Tall(1.62, 19.98, flight=True), s, WS); F.put(Void(1.62, STR - WS + .02, depth=.085, passage=False), m(-21.23), WS); ledge(F, m(-21.23), WS)
    for f, cut in ((N, (y2u(-22.05), y2u(-20.41))), (NR, None)):
        with f.on() as p:
            for z in BAND:
                for a, c in (((.01, cut[0]), (cut[1], y2u(-16.4))) if cut else ((.01, f.L - .01),)): line(p, a, c, z - .20 - .577, h=.011, mat=ST, tint=24); stones(p, a, c, z, RNG)
            if cut:
                for a, c in ((.01, cut[0]), (cut[1], q)): line(p, a, c, 8.18, h=.011, mat=ST, tint=24)
            else: rise(p, f.u_of(52.78 + .111 * (-3.45 + 9.6), -9.6), STR + .1, SOF, w=.008, mat=ST, tint=40)
    # entrance under the glass box: double door between two side lights, nearly flush with the stone
    y0, y1, yd = -15.78, -12.145, -14.01; W, ym, H = m(y1) - m(y0), (m(y0) + m(y1)) / 2, FB - GF; N.put(Void(W + .02, H + .08, depth=.01), (y2u(y0) + y2u(y1)) / 2, GF - .03)
    with N.on((y2u(y0) + y2u(y1)) / 2, GF) as p: p.quad((-W / 2 - .01, -.01, -.03), (W / 2 + .01, -.01, -.03), (W / 2 + .01, -.01, H + .05), (-W / 2 - .01, -.01, H + .05), "glass_window", lod=FAR)
    t = -14.285 - GF; xd = yd - (y0 + y1) / 2
    F.put(Doors(W, H + .03, xd, t, (("36 EAGLE ROW", .100, -14.00 - GF), ("NORTH ENTRANCE", .083, -14.185 - GF)), depth=.165, reveal=MT), ym, GF)
    X = lambda y, o: xn(y) + o; b.poly([(X(y0, -.12), y0, GF + .007), (X(y0, .10), y0, GF + .007), (X(y1, .10), y1, GF + .007), (X(y1, -.12), y1, GF + .007)], CON, lod=FINE); b.collide_quad((X(y0, -.12), y0, GF), (X(y0, .4), y0, GF), (X(y1, .4), y1, GF), (X(y1, -.12), y1, GF))
    for y in (-16.33, -11.70):
        with F.on(m(y), -14.715) as p: torch(p)
    with b.at(55.30, -12.78, GF, rot=-6.4, tint=215) as p: p.box(-.05, .05, -.065, .065, -.12, 1.05, MT, skip="D", bevel=.006, collide=True); p.box(-.04, .04, -.068, -.06, .72, .98, DK, skip="B", bevel=0, lod=FINE); p.box(-.028, .028, -.072, -.06, .82, .90, "aluminium", skip="B", bevel=0, lod=FINE)
    with F.on(m(-19.75), -16.18) as p: p.pipe([(0, 0, 0), (0, -.05, 0)], .032, "aluminium", n=(10, 0, 0), lod=FINE)
    drain(b, F, m(-17.155), 6.9, -16.50); tower(b)
    # right of the tower: two windows on their courses, a broad one above, a tall one below; glass down to the paving beside the entrance, its head on a course of the stone
    e = lambda y: 52.78 + .111 * (-3.45 - y); v = lambda y: NR.u_of(e(y), y); nb = NR.pier(0, NR.L, -17.6, STR, .085, mat=LS, tint=LT, name="north base right"); nb.zone(-20, GRT, GR); G = nb.front_side; g = lambda y: G.u_of(e(y), y)
    for f in nb: f.uv0, f.uvk = JO, JK
    G.uv0 = JO + (.6096 - g(-10.385), 0)
    nb.band(STR - .001, Profile(0, 0).curve(.035, .045).curve(-.035, .045, False).to(-.085, .10), LS, tint=LT, tol=(0, .03, .3), min_out=(0, .02, .3))
    for z in (-6.86, -2.96): NR.put(hole(1.95, 1.17), v(-6.115), z)
    NR.put(hole(2.46, 2.30), v(-6.05), .94); NR.put(hole(2.83, 1.06), v(-6.5), -12.07); G.put(Void(1.06, STR + 12.07 + .02, depth=.085, passage=False), g(-6.5), -12.07)
    y0, y1 = -9.56, -6.05; W = y1 - y0; ym = (y0 + y1) / 2; H = -13.46 - GF; G.put(Void(W, H + .02, depth=.085, passage=False), g(ym), GF - .02)
    NR.put(Glaz(W + .02, H, cols=[-8.445 - ym, (-7.23 - ym, .28)], rows=(-13.955 - GF,), edge=(.05, .05), rail=(.09, .06), bar=.055, d=.06, depth=.04, mat=MT, tint=GT + 40, use="lobby", glass="glass_window", side=SIDE), v(ym), GF)
    drain(b, NR, v(-10.855), 6.9, -16.60, out=.085)


class Doors(Glaz):
    """Glazed screen with a pair of doors, xd their middle, t the height of their heads; words: (text, height, z) over them; kind: "door", or "exit" for a way out only."""
    def __init__(s, w, h, xd, t, words=(), kind="door", **k):
        s.xd, s.t, s.words, s.kind = xd, t, words, kind; super().__init__(w, h, cols=[(xd - 1.03, .26), (xd + 1.03, .26)], rows=(t,), gone=((1, 0),), d=.04, tint=GT, mat=MT, edge=(.04, .04), rail=(.05, .05), bar=.05, glass="glass_window", side=SIDE, **{"depth": .045, **k})
    def more(s, p):
        xd, t, y = s.xd, s.t, s.depth
        for k, (a, c) in enumerate(((-.90, -.002), (.002, .90))): leaf(p, xd + a, xd + c, 0, t - .028, y, MT, mid=1.015, stile=.125, foot=.26, pull=-1 if k and s.kind == "door" else None, bar=.20, grip=(.93, 1.13), pm="bronze_dark"); p.quad((xd + a + .01, y - .016, .013), (xd + c - .01, y - .016, .013), (xd + c - .01, y - .016, .040), (xd + a + .01, y - .016, .040), "aluminium", lod=FINE)
        if s.kind == "door": p.mark("door", xd, 0, 0, w=1.8, button=False, reader=True, glass=True, h=t)
        else: p.mark(s.kind, xd, 0, 0, w=1.8, glass=True, h=t)
        p.box(xd - .90, xd + .90, y - .05, y + .03, 0, .015, "aluminium", skip="DB", bevel=0, lod=FINE)
        for a in (-.9225, .9225): p.box(xd + a - .0225, xd + a + .0225, y - .062, y - .04, 0, t, MT, skip="BD", bevel=0, lod=FINE)
        for k, h, z in s.words: p.letters(k, h, "metal_panel_light", x=xd, z=z, y=y + .004)


def torch(p):
    """Wall torch: frosted bowl on a slender metal cone; origin in the wall at the height of the rim."""
    with p.at(0, -.17, 0) as q:
        with q.at(tint=70) as e: e.revolve(Profile(.052, -.22).curve(.048, .13).to(.120, 0).to(.111, 0).to(.05, -.17), "glass_frosted", n=(16, 8, 0), caps=False, lod=MID)
        q.poly([(.110 * np.cos(a), .110 * np.sin(a), -.012) for a in np.linspace(0, 2 * np.pi, 15)[:-1]], "lamp_glow", lod=FINE)
        with q.at(tint=200) as e: e.revolve(Profile(.004, -.645).to(.030, -.42).to(.058, -.235).to(.058, -.215), MT, n=(12, 5, 0), lod=MID)
        q.mark("light", 0, 0, .1, light="sconce")
    p.box(-.045, .045, -.135, 0, -.34, -.20, MT, tint=170, skip="B", bevel=0, lod=FINE)


def prism(b, path, z0, z1, name): return b.walls(path, z1=z1, z0=z0, mat=MT, tint=GT, closed=False, name=name, shadow=False)


def tower(b, at=None, name="glass tower", wide=5.71, deep=1.63, foot=FB):
    """Glass box over the entrance: three broad lights, each of two panes, closed courses between the storeys. The framed bays stand proud of the corner posts, a dark groove between them; the posts run down into the closed foot without a joint. at: frame with its origin in the wall, in the middle of the box."""
    if at is None: at = (xn(-13.969), -13.969, 0, np.degrees(np.arctan2(.9939, -.1103)))
    with b.at(*at) as q:
        a = wide / 2; z0, top = -12.61, 4.33; R = ((-12.485, -11.80, -8.92), *ROWS); rows = [tuple(z - z0 for z in r) for r in R]; W, D, H = wide - .29, deep - .20, top - z0 - .14; k = (W - 2 * FRAME[0]) / 6; ring = [(-a, .3), (-a, -deep), (a, -deep), (a, .3)]
        with q.shell(ring, top, foot, mat=MT, tint=GT, closed=False, name=name, shadow=False) as w:
            L, F, Q = w; F.put(Bay(W, H, [-k, k], [-2 * k, 0, 2 * k], rows, d=.09, cap=.075, use="lobby", border=True), F.L / 2, z0)
            for f, u in ((L, .37 + D / 2), (Q, deep - .07 - D / 2)): f.put(Bay(D, H, [], [0], rows, use="lobby", border=True), u, z0)
            for f, U in ((L, ((.37 + D, .06),)), (F, ((F.L / 2 - W / 2 - .075, .075), (F.L / 2 + W / 2, .075))), (Q, ((.07, .06),))):
                with f.on() as p:
                    for u, c in U: p.quad((u, -.009, z0), (u + c, -.009, z0), (u + c, -.009, top - .12), (u, -.009, top - .12), *SIDE[:1], tint=SIDE[1], lod=FINE)
                    for z in (-7.81, -6.495, -3.46):
                        for u0, u1 in {id(L): ((f.L - .07, f.L),), id(F): ((0, .07), (f.L - .07, f.L)), id(Q): ((0, .07),)}[id(f)]: line(p, u0, u1, z, y=-.009, h=.004, mat=MD, tint=160)
            with F.on() as p:
                for x in (-.916, -.30, .30, .916): rise(p, F.L / 2 + x * a, foot, z0 - .01, y=-.009, w=.004, mat=MD, tint=200)
        c = .07; inner = [(-a + c, .02), (-a + c, -deep + c), (a - c, -deep + c), (a - c, .02)]; q.poly(down(ring, foot), MT, tint=GT + 20, lod=COARSE); q.poly(down(inner, foot), SO, tint=ET, lod=FINE)
        q.poly([(*p, foot) for p in [ring[0], inner[0], inner[1], inner[2], inner[3], ring[3], ring[2], ring[1]]], MT, tint=GT + 20, lod=FINE); q.poly(flat(ring, top), MT, tint=GT)
        q.sweep(ring, Profile(0, top - .10).to(.06, top - .10).to(.06, top + .03).to(-.10, top + .05), MT, tint=GT, caps=False, tol=(0, .03, .3), min_out=(0, 0, .3))
        for x in (-a * .5, a * .5):
            q.mark("light", x, -deep * .5, foot - .05, light="spot"); q.poly([(x + .08 * np.cos(t), -deep * .5 - .08 * np.sin(t), foot - .006) for t in np.linspace(0, 2 * np.pi, 13)[:-1]], "lamp_glow", lod=FINE)
        q.shadow_box(-a, a, -deep, .3, foot, top)


# ================================================================================================ metal and glass over the arcade
def lights(L, w=2.631): return [w * (i - 1) for i in range(3)]


def strips(b):
    """The two metal fronts between arcade and parapet."""
    R = [(s - FT, t - FT, h - FT) for s, t, h in ROWS]; H = TP - FT; k = dict(border="line", dark=.021)
    a = prism(b, [(XK, YA), (XN, YA), (XN, -24.31)], FF, TP + .06, "north strip"); F, Q = a; u = lambda x: x - XK; w = 8.644 - .75
    for x in PA[:-1]: F.put(Bay(w, H, [-w / 6, w / 6], [-w / 3, 0, w / 3], R, **k), u(x + 4.322), FT)
    e = XN - PA[-1] - .375 - .12; F.put(Bay(e, H, [-e / 6, e / 6], [-e / 3, 0, e / 3], R, **k), u(PA[-1] + .375 + e / 2), FT); Q.put(Bay(1.80, H, [0], [], R, **k), Q.L / 2, FT)
    c = prism(b, [B(-41.1, VS), B(-41.1, VB), P1], FF, TP + .06, "south strip"); S, G = c; v = lambda x: x + 41.1; w2 = 7.8 - .75
    for x in PB[:-1]: G.put(Bay(w2, H, [-w2 / 6, w2 / 6], [-w2 / 3, 0, w2 / 3], R, **k), v(x - 3.9), FT)
    e = PB[-1] - .375 + 40.90; G.put(Bay(e, H, [-e / 6, e / 6], [-e / 3, 0, e / 3], R, **k), v(-40.90 + e / 2), FT)
    e = -14.30 - PB[0] - .375; G.put(Bay(e, H, [], [-e / 6, e / 6], R, use="lobby", **k), v(PB[0] + .375 + e / 2), FT); S.put(Bay(1.94, H, [0], [], R, **k), S.L / 2, FT)
    for f, U, ends, step in ((F, [u(x) for x in PA], (u(XK), F.L), 2.881), (G, [v(x) for x in PB][::-1], (0, G.L), 2.6)):
        with f.on() as p, p.at(tint=GT) as q:
            for x in U:
                for s in (-1, 1): q.box(x + s * .335 - .04, x + s * .335 + .04, -.095, 0, FT, TP + .06, MT, skip="BTD", bevel=0, lod=MID)
                q.quad((x - .12, -.008, FT), (x + .12, -.008, FT), (x + .12, -.008, TP), (x - .12, -.008, TP), MT, tint=215, lod=FINE)
                for s in (-.055, .055): rise(q, x + s, FF, FT - .10, w=.008, mat=MT, tint=40)
                overflow(q, x)
            for x in U:
                for i in (1, 2):
                    if x + step * i < f.L - .3: rise(q, x + step * i, FF, FT - .10, w=.008, mat=MT, tint=40)
            z = [ends[0], *[e for x in U for e in (x - .375, x + .375)], ends[1]]
            for x0, x1 in zip(z[::2], z[1::2]):
                if x1 - x0 > .3: q.box(x0, x1, -.10, 0, FT - .10, FT + .015, MT, skip="B", tint=185, fall=.03, bevel=0, lod=MID); q.quad((x0, -.030, 4.035), (x1, -.030, 4.035), (x1, -.030, TP + .06), (x0, -.030, TP + .06), "shadow_void", lod=FINE)
    for f in (Q, S):
        with f.on() as p: p.box(.0, f.L, -.10, 0, FT - .10, FT + .015, MT, skip="B", tint=185, fall=.03, bevel=0, lod=MID)
    # plain parapet over both, with its curve in the bend; over the slot and the white bay its panels hang lower
    path = [B(-41.1, VS + .26), B(-41.1, VB), *ARC, (XN, YA), (XN, -24.31)]; o = .06; k = dict(caps=False, path_tol=(0, .02, .15)); low = [tuple(P1), *ARC, (XK + .01, YA)]
    b.sweep(path, Profile(-.35, TP + .06).to(o, TP + .06).to(o, PR).to(o + .025, PR).to(o + .025, PR + .06), MT, tint=GT, tol=(0, .03, .2), min_out=(0, 0, .2), **k)
    b.sweep(path, Profile(o + .025, PR + .06).to(-WP, PR + .02), "paint_bluegrey", tint=132, tol=(0, 0, 0), min_out=(0, 0, 0), **k); b.sweep(path, Profile(-WP, PR + .02).to(-WP, SR - .16), RF, tint=RT, tol=(0, 0, 0), min_out=(0, 0, 0), **k)
    b.sweep(low, Profile(o, ZB - .02).to(o, TP + .061), MT, tint=GT, **k); b.sweep(low, Profile(o + .006, 4.034).to(o + .006, 4.048), DK, lod=FINE, **k)
    def joint(x, y, t, z=ZB, w=.006): d = np.array([np.cos(t), np.sin(t)]); m = np.array([d[1], -d[0]]) * (o + .007) + (x, y); b.quad((*(m - d * w), z), (*(m + d * w), z), (*(m + d * w), PR), (*(m - d * w), PR), DK, lod=FINE)
    for x in np.arange(11.04, XN, 1.36): joint(x, YA, 0, TP + .07)
    for x in np.arange(-14.10, -41, -1.42): joint(*B(x, VB), np.radians(29.1), TP + .07)
    joint(*B(-12.40, VB), np.radians(29.1))
    for x in (3.38, 4.76, 5.82, 7.26, 8.57, 9.82): y = C0[1] + np.sqrt(R0 ** 2 - (x - C0[0]) ** 2) if x < C0[0] else YA; joint(x, y, np.arctan2(-(x - C0[0]), y - C0[1]) if x < C0[0] else 0)
    return a, c


def overflow(p, x, y=-.06):
    """Overflow scupper of the roof above a pilaster: dark slot over a rusty lip."""
    p.box(x - .24, x + .24, y - .05, y, 4.36, 4.56, MT, skip="B", tint=GT + 40, bevel=0, lod=FINE); p.quad((x - .21, y - .054, 4.45), (x + .21, y - .054, 4.45), (x + .21, y - .054, 4.54), (x - .21, y - .054, 4.54), "shadow_void", lod=FINE)
    p.quad((x - .08, y - .054, 4.375), (x + .08, y - .054, 4.375), (x + .05, y - .054, 4.445), (x - .05, y - .054, 4.445), "copper_brown", lod=FINE)


def bay(b):
    """White bay in the bend: a stucco frame round four lights, deep reveals, columns below."""
    w = b.walls([P1, P2, NB, NB + E2 * .55], z1=ZB, z0=ZP, mat=ST, tint=WT, closed=False, name="white bay", shadow=False); S, F, N = w; d = .42; x0, x1 = .28, LB - .21; zb, zt = -7.64, 2.80
    n = F.recess(Void(x1 - x0, zt - zb, depth=d, passage=False), (x0 + x1) / 2, zb, mat=MT); W = x1 - x0; c = n.L / 2; q = lambda t: t - (x0 + x1) / 2; z0 = -7.40
    R = [(max(s - z0, .03), t - z0, min(h, 2.76) - z0) for s, t, h in ROWS]
    n.put(Bay(W - .02, 2.78 - z0, [q(3.42)], [q(1.95), q(4.92)], R, d=.08, cap=.11, foot=.04, edge=.10, spandrel="glass_dark", use="lobby", dark=.024, light=GT + 90), c, z0)
    with n.on(c, 0) as p: p.quad((-W / 2, -d, zb), (W / 2, -d, zb), (W / 2, 0, z0), (-W / 2, 0, z0), MT, tint=235, lod=MID)
    with F.on() as p:                                                                    # from afar the recess is closed: its glass lies on the wall, dark bands between the three storeys
        p.quad((x0, -.04, zb + .2), (x1, -.04, zb + .2), (x1, -.04, zt), (x0, -.04, zt), "glass_dark", tint=90, lod=FAR)
        for s0, _, s1 in ROWS:
            with p.at(use="lobby", room=29, floor=s0 - .1) as q_: q_.quad((x0 + .1, -.08, s0 + .3), (x1 - .1, -.08, s0 + .3), (x1 - .1, -.08, s1 - .1), (x0 + .1, -.08, s1 - .1), "glass_curtain", lod=FAR)
    k = next(t for t in np.linspace(3, LB, 400) if np.hypot(*(P2 + D2 * t - C0)) > R0 + .10); b.sweep([tuple(P1), tuple(P2), tuple(P2 + D2 * k)], Profile(-.30, ZB + .004).to(.035, ZB + .004).to(.035, ZB + .14).to(-.30, ZB + .15).to(-.30, 3.6), MT, tint=GT, tol=(0, .03, .3), min_out=(0, 0, .3))
    with S.on(S.L - 1.316) as p:
        p.box(-.30, .30, -.07, 0, 3.46, 3.80, MT, skip="B", tint=GT + 40, bevel=0, lod=MID)
        for z, h in ((3.66, .11), (3.505, .045)): p.quad((-.26, -.075, z), (.26, -.075, z), (.26, -.075, z + h), (-.26, -.075, z + h), "shadow_void", lod=FINE)
        rise(p, 0, 2.7, 3.46, w=.004, mat=ST, tint=20); p.quad((.215, -.009, -8.9), (.265, -.009, -8.9), (.265, -.009, 3.46), (.215, -.009, 3.46), ST, tint=30, lod=FINE); rise(p, .235, -9.05, 3.46, y=-.017, w=.006)
    with S.on() as p: line(p, .02, S.L - .02, -1.0, h=.004)
    # the bay behind the line of the parapet carries a small roof
    b.poly(flat([tuple(P1), tuple(P2), tuple(P2 + D2 * 4.7), B(-10.9, VB)], 3.63), RF, tint=RT, lod=ALL)
    return w


def slot(b):
    """Open slot between the north strip and the white bay: metal wall toward the strip, glazed screen at its inner end from the paving to the soffit under the curve."""
    F = prism(b, [tuple(S2), (XK, YA)], FF, ZB, "slot")[0]
    with F.on() as p:
        for t in (.29, 1.795, 3.30): rise(p, F.L - t, FF + .02, ZB - .02, w=.005)
        for z in (-7.66, -6.90, -4.96, -3.76, -3.0, -1.06, .14, .90, 2.84): line(p, .02, F.L - .02, z, h=.005)
    A, C, J_ = b.walls([tuple(S0), tuple(S1), tuple(S2), J], z1=[ZP, ZB, ZC], z0=-13.4, mat=MT, tint=GT + 60, closed=False, name="slot screen", shadow=False); k = dict(mat=MT, tint=GT + 60, side=SIDE, use="lobby")
    C.put(Glaz(C.L - .01, ZB - FC - .03, rows=[z - FC - .01 for z in (TRZ, ZP, *[q for r in ROWS for q in r])], edge=(.12, .11), rail=(.09, .06), d=.06, rd=.9, **k), C.L / 2, FC + .01)
    A.put(Glaz(A.L - .02, ZP - FC - .03, rows=(TRZ - FC - .01,), edge=(.03, .0), rail=(.09, .06), d=.04, **k), A.L / 2, FC + .01)
    with J_.on() as p: rise(p, .035, FC, -8.96, w=.03, mat="shadow_void")
    # soffit under the curve: a dark strip along the parapet, then plaster
    t = next(t for t in np.linspace(3, LB, 800) if np.hypot(*(P2 + D2 * t - C0)) > R0 - .06); X = P2 + D2 * t; e = next(t for t in np.linspace(3, LB, 800) if np.hypot(*(P2 + D2 * t - C0)) > R0 + .23); Y = P2 + D2 * e
    arc = lambda r: [(C0[0] + r * np.cos(a), C0[1] + r * np.sin(a)) for a in np.radians(np.linspace(119.1, 90, 17))]; O = [p for p in arc(R0 - .06) if p[0] > X[0] + .05]; I = [p for p in arc(R0 + .23) if p[0] > Y[0] + .05]; yi = C0[1] + R0 + .23; h = (XK + E2[0] * (yi - YA) / E2[1], yi)
    b.poly(down([tuple(X), *O, (XK, C0[1] + R0 - .06), (XK, YA), h, *I[::-1], tuple(Y)], ZB - .02), MD, lod=MID); b.poly(down([tuple(Y), *I, h, tuple(S2), tuple(S1), tuple(NB)], ZB), SO, tint=ET)


# ================================================================================================ arcade and porch
def arcade(b):
    zc, zp = ZC, ZP; c1 = offset(CN, -.60); c2 = offset(CS_, -.60)
    ceiling(b, CN, zc, [((x, YA), (1, 0), (0, 1)) for x in CA if x > XK + .5], (0,), 2.881)
    b.poly(down([tuple(c1[1]), tuple(c1[2]), (c1[3][0], -24.31), (45.5, -24.31), (45.5, GY), hit(c1[0], c1[1], (0, GY), (1, GY))], zc), SO, tint=ET)
    un, nv = np.array([CS, SN]), np.array([-SN, CS]); ceiling(b, CS_, zc, [(B(u, VB), un, nv) for u in CB[1:]], (0, -.315, -.64), 2.6); q1 = tuple(c2[1]); qs, M5 = hit(STEP(0), STEP(1), c2[0], c2[1]), hit(STEP(0), STEP(1), MF[0], MF[7])
    b.poly(down([tuple(c2[0]), qs, M5, tuple(KF), B(UE, GV), B(UE, VR), B(-40.05, VR)], zc), SO, tint=ET)
    b.poly(down([B(-41.1, VB), B(-40.05, VB), B(-40.05, VS), B(-41.1, VS)], zc), MT, tint=GT + 20)
    b.poly(down([tuple(P1), tuple(P2), tuple(NB), tuple(S1), tuple(S0), tuple(EW), tuple(DN), tuple(MF[7]), M5, qs, q1], zp), SO, tint=ET)
    for a, c in ((M5, qs), (qs, q1), (q1, tuple(P1))): b.quad((*a, zp), (*c, zp), (*c, zc), (*a, zc), SO, tint=ET, lod=MID)
    e = lambda t, o: (*(np.array(STEP(t)) + D2 * o), zp - .006); T = float((np.array(M5) - STEP(0)) @ E2)
    for (t0, o0), (t1, o1) in (((.75, .09), (T, .096)), ((5.07, .096), (5.076, 1.6))): b.quad(e(t0, o0), e(t0, o1), e(t1, o1), e(t1, o0), "shadow_void", lod=FINE)
    for x, w, m in [(x, .003, "shadow_void") for x in CA] + [(x + 4.32, .0025, "paint_grey") for x in CA[:-1]]: b.quad((x - w, GY, zc - .008), (x + w, GY, zc - .008), (x + w, YA + .62, zc - .008), (x - w, YA + .62, zc - .008), m, lod=FINE)
    for u in np.arange(-38, -17, 3.9): q = [B(u - .004, GV), B(u + .004, GV), B(u + .004, VB + .62), B(u - .004, VB + .62)]; b.quad(*[(*e, zc - .008) for e in q], "shadow_void", lod=FINE)
    # columns
    for (x, y), z in [((x, -25.86), zc) for x in CA] + [(B(u, -25.36), zp if u > -12 else zc) for u in CB]:
        with b.at(x, y, 0, tint=CT) as p: p.revolve(Profile(.325, -13.1).to(.325, z), WH, n=(40, 12, 5), caps=False); p.collide_box(-.26, .26, -.26, .26, -13, -10)
    # down lights
    for i, x in enumerate(np.arange(13.26, 51, 4.478)): lamp(b, x, -24.93, zc, i % 4 == 1)
    for i, u in enumerate(np.arange(-39.7, -16, 3.9)): lamp(b, *B(u, -24.65), zc, i % 3 == 1)
    for i, q in enumerate(((.6, -27.6), (-1.2, -25.6), (2.6, -25.9), (3.2, -28.6))): lamp(b, *q, zp, i == 2)
    # glass of the north arm: a mullion stands at every column, seven lights from column to column
    w = b.walls([J, (45.5, GY), (45.5, -24.31)], z1=zc, z0=-13.2, mat=MD, closed=False, name="arcade glass", shadow=False); F = w[0]; m = J[0] + F.L / 2; al = ("paint_bluegrey", 100)
    F.put(Glaz(F.L - .02, zc - FC - .034, cols=[x - m for x in CA[0] + 8.643 / 7 * np.arange(-4, 29) if J[0] + .5 < x < 45.1], rows=(TRZ - FC - .01,), mat=al[0], tint=al[1], d=.05, depth=.02, bar=.05, rail=(.065, .06), rd=.94, side=SIDE, use="hall"), F.L / 2, FC + .01)
    with b.at(lod=FINE) as p: p.quad((J[0], GY - .012, zc - .024), (45.5, GY - .012, zc - .024), (45.5, GY - .012, zc), (J[0], GY - .012, zc), "paint_cream", tint=160)
    porch(b, zc, zp)


def hit(a, b_, c, d):
    """Where the plan lines a-b and c-d meet."""
    a, b_, c, d = (np.array(q[:2], float) for q in (a, b_, c, d)); r, s = b_ - a, d - c; return tuple(a + r * ((c - a)[0] * s[1] - (c - a)[1] * s[0]) / (r[0] * s[1] - r[1] * s[0]))


def ceiling(b, path, z, cols, gaps, step):
    """Edge of an arcade ceiling from outside inward: metal soffit, dark reveal, plaster, slot, perforated strip. path: edge of the building, the arcade on its left; cols: (point on the edge, along, inward) of every column; gaps: joints of the metal beside it; step: width of a panel, a joint at each."""
    def strip(a, c, mat, tint=None, h=z, lod=FINE):
        O, I = offset(path, -a), offset(path, -c)
        for i in range(len(O) - 1): b.poly(down([tuple(O[i]), tuple(O[i + 1]), tuple(I[i + 1]), tuple(I[i])], h), mat, tint=tint, lod=lod)
    strip(0, .225, MT, GT + 110); strip(.225, .29, MD, 0); strip(.29, .335, "paint_grey", 120); strip(.335, .385, "stucco_grey", 0); strip(.385, .495, SO, ET); strip(.495, .53, MD, 0); strip(.53, .60, "stucco_grey", 0); strip(0, .25, MT, GT + 80, lod=COARSE); strip(.25, .60, SO, ET, lod=COARSE)
    def gap(p, e, n, g, w, a, c): b.poly(down([tuple(p + e * (g + s * w) + n * d) for s, d in ((-1, a), (1, a), (1, c), (-1, c))], z - .008), "shadow_void", lod=FINE)
    q = np.array(path, float); L = [(A, C - A) for A, C in zip(q, q[1:])]
    for p, e, n in cols:
        p, e, n = (np.array(k, float) for k in (p, e, n)); b.poly(down([tuple(p + e * s + n * d) for s, d in ((-.36, .485), (.36, .485), (.36, .605), (-.36, .605))], z - .016), SO, tint=ET, lod=FINE)
        for g in gaps: gap(p, e, n, g, .024 if -.5 < g < 0 else .004, .004, .224)
        for g in (step, 2 * step):
            if any(0 < (p + e * g - A) @ D / (D @ D) < 1 and abs((p + e * g - A) @ (-D[1], D[0])) < .5 for A, D in L): gap(p, e, n, g, .004, .004, .224); gap(p, e, n, g, .003, .53, .60)


def lamp(b, x, y, z, lit=False):
    """Recessed down light: a round opening almost without a rim, its reflector golden when lit, silver between dark flanks when not."""
    c = lambda r, h, x=0: [(x + r * np.cos(t), -r * np.sin(t), h) for t in np.linspace(0, 2 * np.pi, 17)[:-1]]
    with b.at(x, y, z) as p:
        p.poly(c(.108, -.005), WH, tint=0, lod=FINE); p.poly(c(.099, -.010), MD, tint=60, lod=FINE); p.mark("light", 0, 0, -.05, light="spot")
        if lit: p.poly(c(.092, -.016), "bronze_ochre", tint=255, lod=FINE); p.poly(c(.066, -.022, .012), "lamp_glow", tint=128, lod=FINE)
        else: p.poly(c(.055, -.016), "aluminium", tint=90, lod=FINE)


def porch(b, zc, zp):
    """Behind the arcade of the south arm and under the white bay: recess with a side entrance, ribbon window over the stone front, glass front of the lobby, court entrance, white wall that ends at the screen of the slot."""
    w = b.walls([B(-40.05, VS), B(-40.05, VR), B(UE, VR), B(UE, GV), tuple(KF)], z1=zc, z0=-13.4, mat=ST, tint=WT, closed=False, name="south arcade", shadow=False); S, K, R_, F = w; U = lambda u: F.u_of(*B(u, GV)); g = dict(mat=MT, tint=GT + 20, bar=.055, d=.045, depth=.03, rd=.93, rh=.075, side=SIDE, glass="glass_window", reveal=MD)
    z0 = CAP + .155; k0 = B_u(KF); F.put(Glaz(UM - UE - .03, zc - z0 - .01, cols=[k0 - 1.178 * k - (UM + UE) / 2 for k in range(8, 2, -1)], rows=(TRZ - z0,), edge=(.035, .0), rail=(.055, .06), use="classroom", **g), (U(UM) + U(UE)) / 2, z0)
    R_.put(Glaz(R_.L - .03, zc - z0 - .01, rows=(TRZ - z0,), edge=(.035, .035), rail=(.055, .06), use="classroom", **g), R_.L / 2, z0)
    W = F.L - U(UM) - .02; F.put(Glaz(W, zc - FC - .02, cols=[W / 2 + .01 - 1.178 * k for k in (2, 1)], rows=(TRZ - FC - .01,), rail=(.055, .06), edge=(.0, .0275), use="lobby", **g), U(UM) + .01 + W / 2, FC + .01)
    with S.on(.595, -10.55) as p: p.box(-.082, .082, -.045, 0, -.085, .085, "cast_stone_tan", tint=20, skip="B", bevel=0, lod=FINE); p.box(-.055, .055, -.056, -.045, -.055, .055, "paint_cream", tint=40, skip="B", bevel=0, lod=FINE)
    # side entrance in the recess
    t = 2.20

    class Side(Glaz):
        def more(s, p):
            for a, c, q in ((-.90, -.002, 1), (.002, .90, -1)): leaf(p, a, c, 0, t - .03, s.depth, MT, mid=.98, pull=q, foot=.24)
            p.mark("door", 0, 0, 0, w=1.8, button=True, reader=True, glass=True, h=t)
    K.put(Side(3.56, zc - FC - .02, cols=(-.93, .93), rows=(t, TRZ - FC - .01), gone=((1, 0),), edge=(.05, .05), rail=(.09, .06), use="hall", **g), K.u_of(*B(UD, VR)), FC + .01)
    with b.at(*B(UE - .075, GV - .15), FC, rot=29.1) as p:                                # stone seat against the end of the stone front: a block in line with it, a thin slab that runs out over it
        p.box(-1.04, 0, 0, .42, 0, .375, LS, tint=LT, skip="TDR", bevel=0, lod=MID); p.box(-1.06, 0, -.165, .44, .375, .445, LS, tint=170, skip="R", bevel=.008, collide=True)
        p.mark("seat", -.52, .1, .445)
    # facet
    f = b.walls([tuple(KF), tuple(MF[7]), tuple(DN)], z1=zc, z0=-13.4, mat=MT, tint=GT, closed=False, name="lobby front", shadow=False); G, D = f; m = G.L / 2; H = zp - FC - .02; ha = zc - FC - .02
    G.put(Glaz(G.L - .02, ha, extra={k: (zp - FC - .045,) for k in (5, 6)}, cols=[.431 + 1.178 * (k - 1) - m for k in range(1, 7)], rows=(TRZ - FC - .01,), rail=(.055, .06), edge=(.0275, .05), use="lobby", **g), m, FC + .01)
    for a, c in ((F, F.L), (G, 5.12)):                                                    # bright gap between the head of the glass and the ceiling
        with a.on() as p: p.quad((.03, -.03, zc - .013), (c - .01, -.03, zc - .013), (c - .01, -.03, zc), (.03, -.03, zc), "paint_cream", tint=160, lod=FINE)
    W = D.L - .06; t = -10.20 - FC

    class Doors(Glaz):
        def more(s, p):
            for k, (a, c) in enumerate(((-W / 2 + .06, 0), (0, W / 2 - .06))): leaf(p, a, c, 0, t - .03, s.depth, DK, mid=.98, pull=1 - 2 * k, foot=.24)
            p.mark("door", 0, 0, 0, w=W - .1, button=True, reader=True, glass=True, h=t)
    D.put(Doors(W, H, cols=[], rows=(t,), gone=((0, 0),), mat=DK, tint=128, d=.05, edge=(.06, .06), use="lobby", glass="glass_window"), D.L / 2, FC + .01)
    # glass between the entrance and the white wall; white wall with a granite foot
    q = b.walls([tuple(DN), tuple(EW)], z1=zp, z0=-13.4, mat=MT, tint=GT, closed=False, name="corridor glass", shadow=False)[0]
    q.put(Glaz(q.L - .04, H, cols=[-q.L / 6, q.L / 6], rows=(TRZ - FC - .01,), rail=(.055, .06), use="lobby", **g), q.L / 2, FC + .01)
    v = b.walls([tuple(EW), tuple(S0)], z1=zp, z0=-13.4, mat=ST, tint=WT, closed=False, name="white wall", shadow=False); v.zone(-14, FC + .47, GR)
    with v[0].on(v[0].L * .38, FC + 1.45) as p: p.junction_box(0, 0, .10, .10, mat="paint_cream"); p.junction_box(-.35, -.55, .09, .12); p.junction_box(.2, -1.0, .08, .10)


# ================================================================================================ set-back storey, roofs
def upper(b):
    """Set-back storey: plain stucco with one band of louvres between flat piers, and the flat roofs."""
    va = -19.33; p1 = (3.903, -19.95); w = b.walls([B(-40.05, VS), B(-40.05, va), p1, (22, -19.95), (22, -9.0), (46.96, -9.0), (47.9, -15.9), (45.5, -15.9), (45.5, -24.31)], z1=[H1] * 6 + [11.9] * 2, z0=SR - .2, mat=ST, tint=WT, closed=False, name="upper storey", shadow=False)
    C, D = w.near(10, -19.95), w.near(*B(-22, va)); cu, dv = lambda x: C.u_of(x, -19.95), lambda u: D.u_of(*B(u, va)); PC, PD = (8.055, 16.64), (-10.5, -18.3, -26.1, -33.9)      # piers; the oblique photograph of 2024 shows them and five groups of louvres on the south arm, two on the north arm
    for f, G in ((C, [(cu(a), cu(c), n) for a, c, n in ((4.25, 7.70, 2), (8.41, 16.31, 5))]), (D, [(dv(a), dv(c), n) for a, c, n in ((-10.15, -6.60, 2), (-17.95, -10.85, 5), (-25.75, -18.65, 5), (-33.55, -26.45, 5), (-39.85, -34.25, 4))])):
        for a, c, n in G: f.put(Blades(c - a, 1.05, n), (a + c) / 2, 8.0)
    for f, U, J_ in ((C, [cu(x) for x in PC], [cu(12.35)]), (D, [dv(u) for u in PD], [dv(u) for u in (-14.4, -22.2, -30.0, -37.1)])):
        for u in U: f.pier(u - .316, u + .316, SR - .1, 10.9, .04)
        with f.on() as p:
            for u in U: line(p, u - .33, u + .33, 10.915, h=.011, mat=ST, tint=24); [rise(p, u + s * .316, 10.93, H1 - .02, w=.009, mat=ST, tint=24) for s in (-1, 1)]
            for u in J_: rise(p, u, 9.07, H1 - .02, w=.009, mat=ST, tint=24)
    # faces above the tiles: behind the terrace and at the south block a low white wall; the long roof runs out to its edge without one, only a flashing covers the last tiles
    S_ = lambda u, v, z: (*B(u, v), z); vk = -13.9; W = dict(mat=ST, tint=WT, closed=False, shadow=False, collide=False)
    b.walls([(48.30, -15.9), (47.36, -8.6), (22, -8.6)], z1=H1, z0=11.2, name="upper west", **W); b.walls([B(-36.85, vk), B(-42.45, vk)], z1=H1, z0=9.0, name="south block west", **W); b.walls([(xn(-15.9), -15.9), (48.3, -15.9)], z1=11.9, z0=8.0, name="stair block west", **W)
    b.sweep([(22, -8.6), BEND, B(-36.85, -8.35), B(-36.85, vk)], Profile(.15, HE - .16).to(.15, HE - .08).to(0, HE + .035).to(-.12, HE + .035).to(-.12, HE - .02), "metal_panel_light", tint=190, caps=False, tol=(0, .05, .3), min_out=(0, 0, 0))
    # long roof: both halves fall to a valley with the drains, in front of it a narrow counter slope up to the parapet of the court
    v1, e1 = (3.798, -18.2), (3.825, -19.65)
    for q in ([(21.7, -18.2, HV), (21.7, -8.6, HE), (*BEND, HE), (*v1, HV)], [(*v1, HV), (*BEND, HE), S_(-36.85, -8.35, HE), S_(-36.85, -17.75, HV)], [(*e1, HF), (21.7, -19.65, HF), (21.7, -18.2, HV), (*v1, HV)], [S_(-36.85, -19.03, HF), (*e1, HF), (*v1, HV), S_(-36.85, -17.75, HV)],
              [S_(-44.55, VS + .3, HS), S_(-40.35, VS + .3, HS), S_(-40.35, -19.03, HS), S_(-36.85, -19.03, HF), S_(-36.85, -17.75, HV), S_(-36.85, vk - .3, HS), S_(-44.55, vk - .3, HS)]): b.poly(q, RF, tint=RT)
    # dark pads round its four drains, bent along the valley: the first thing one sees on this white roof
    for at, c, v0, up, dn in ((lambda *p: p, 6.9, -18.2, 9.6, 1.45), (lambda *p: p, 17.8, -18.2, 9.6, 1.45), (S_, -17.93, -17.75, 9.4, 1.28), (S_, -33.69, -17.75, 9.4, 1.28)):
        z = lambda v: HV + ((v - v0) * (HE - HV) / up if v > v0 else (v0 - v) * (HF - HV) / dn)
        for l, h in ((FINE, .015), ((1,), .05)):
            for y0, y1 in ((v0 - .75, v0), (v0, v0 + .75)): b.quad(at(c - .75, y0, z(y0) + h), at(c + .75, y0, z(y0) + h), at(c + .75, y1, z(y1) + h), at(c - .75, y1, z(y1) + h), "roof_walkpad", tint=80, lod=l)
    # parapet on the other sides: a grey band .17 high in front, white on top and behind
    h = [B(-36.85, vk), B(-44.85, vk), B(-44.85, VS), B(-40.05, VS), B(-40.05, va), p1, (22, -19.95), (22, -8.6)]; k = dict(z=H1, caps=False, path_tol=(0, 0, 0))
    b.sweep(h, TOP, "paint_grey", min_out=(0, 0, 0), tol=(0, .02, .3), **k); b.sweep(h, Profile(0, .17).to(-.30, .17).to(-.30, -.36), RF, tint=RT, min_out=(0, 0, 0), tol=(0, 0, 0), **k)
    b.quad((22, -8.6, HE - .2), (21.7, -8.6, HE - .2), (21.7, -8.6, H1 + .17), (22, -8.6, H1 + .17), ST, tint=WT); b.quad(S_(-36.85, vk - .3, HS - .1), S_(-36.85, vk, HS - .1), S_(-36.85, vk, H1 + .17), S_(-36.85, vk - .3, H1 + .17), ST, tint=WT)
    b.flat_roof([(45.5, -24.31), (xn(-24.31), -24.31), (xn(-15.9), -15.9), (45.5, -15.9)], 11.55, RF, parapet=.35, wall_mat=ST, coping=THIN, coping_mat="metal_panel_light", tint=RT)
    r = [(22, -9.0), (46.96, -9.0), (47.9, -15.9), (48.30, -15.9), (47.36, -8.6), (22, -8.6)]; b.extrude(r, H1, H1 + .17, RF, tint=RT, bevel=0)
    # terrace beside the upper storey and the strip along it
    T = lambda *P: [(x, y, zt(y)) for x, y in P]; b.poly(T((22, YA), (XN, YA), (XN, -24.31), (45.5, -24.31), (45.5, -15.9), (47.9, -15.9), (46.96, -9.0), (22, -9.0)), RF, tint=RT); b.quad((19.5, YA, SR), (22, YA, zt(YA)), (22, -19.95, zt(-19.95)), (19.5, -19.95, SR), RF, tint=RT)
    b.poly(flat([B(-41.1, VS), B(-41.1, VB), *ARC, (19.5, YA), (19.5, -19.95), p1, B(-40.05, va), B(-40.05, VS)], SR), RF, tint=RT)
    for x in (6.03, 11.36, 16.4, 21.6): b.pipe([(x, -19.80, H1 + .16), (x, -19.80, H1 + .60)], .010, "aluminium", n=(5, 0, 0), lod=FINE)


EAVE = [(56.45, -17.4), (54.72, -.74), (-.30, -.72), B(-44.75, -.45), B(-44.75, -13.9)]


def tiles(b):
    ring = [*EAVE, B(-36.85, -13.9), B(-36.85, -8.35), BEND, (47.36, -8.6), (48.30, -15.9), (xn(-15.9), -15.9), (xn(-17.4), -17.4)]
    r = b.roof(ring, 7.35, 28.6, gables=list(range(4, 12)), mat="roof_tile", shadow=False, tiles=dict(seg=2))      # the eaves are 23 m above the ground, a gutter before them
    r.gutter(P.gutter(.15, .15), "metal_panel_light", edges=[0, 1, 2, 3])
    b.sweep([ring[-1], *EAVE], Profile(-.05, SOF).to(-.05, SOF - .012).to(-.02, SOF - .012).to(-.02, 7.348), "metal_panel_light", caps=False, tol=(0, .02, .2), min_out=(0, 0, 0))
    zr = lambda x: 7.34 + (56.45 - x) * .5423; b.poly([(54.25, -17.385, SOF), (56.43, -17.385, SOF), (56.43, -17.385, zr(56.43)), (54.25, -17.385, zr(54.25))], "stucco_bright")      # the end of the eave over the corner of the wall is boxed in
    wall = [B(-42.45, -13.9), B(-42.45, -3.1), B(-2.22, -3.1), (.467, -5.403), (18.38, -3.45), (18.586, -5.302), (35.58, -3.45), (35.786, -5.302), (52.78, -3.45), (xn(-11.2) - .08, -11.209), (xn(-11.2), -11.2), (xn(-17.4), -17.4)]
    b.poly(down([*EAVE, *wall], SOF), "stucco_cream", tint=128)
    return r


# ================================================================================================ paving
def parts(g): return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 1e-3]


def ring_of(g): return list(shapely.geometry.polygon.orient(g).exterior.coords)[:-1]


def lay(b, ring, z, deg, mat=None, tint=None, step=4.0, off=(0, 0)):
    """Level paving with its courses in the direction deg. Near the camera it is cut into squares, so that the shade at walls and columns is drawn finely enough."""
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); S = shapely.Polygon([(x * c + y * s, y * c - x * s) for x, y in (ring_of(ring) if hasattr(ring, "exterior") else ring)]).buffer(0); x0, y0, x1, y1 = S.bounds
    with b.at(rot=deg) as p:
        put = lambda g, l: [p.poly([(*q, z) for q in ring_of(e)], mat or FL_, tint=tint, uv=np.array(ring_of(e)) + off, lod=l) for e in parts(g)]
        for i in range(int(x0 // step), int(x1 // step) + 1):
            for j in range(int(y0 // step), int(y1 // step) + 1): put(S.intersection(shapely.box(i * step, j * step, (i + 1) * step, (j + 1) * step)), FINE)
        put(S, COARSE)


PLAZA = [(54.80, -18.45), (60.02, -18.30), (62.60, -26.90), (67.20, -25.57), (67.77, -25.26), (68.36, -24.13), (68.09, -22.40), (67.98, -20.33), (64.61, -18.08), (63.05, -18.56), (60.28, -16.29), (57.77, -13.49), (56.6, -9.5), (56.3, -5.2), (53.3, -5.2), (54.75, -18.3)]
PZ = np.array([(54.9, -18.0, -16.50), (54.6, -16, -16.53), (54.35, -14, -16.56), (54.1, -12, -16.59), (53.9, -10, -16.62), (53.7, -8, -16.66), (53.5, -6, -16.70), (56.2, -17.9, -16.52), (58.0, -17.8, -16.53), (60.2, -17.7, -16.55),      # heights of the plaza, also asked of the ground
    (57.4, -16, -16.57), (57.3, -14, -16.61), (57.2, -12, -16.65), (57.0, -10, -16.71), (56.8, -8, -16.76), (56.6, -6, -16.80), (61.6, -16, -16.60), (61.0, -13.5, -16.64), (60.7, -18.9, -16.55), (61.7, -22, -16.55), (62.5, -25, -16.53), (63.0, -26.3, -16.47),
    (65, -25.4, -16.44), (65, -22, -16.52), (65, -19, -16.56), (67.6, -25, -16.37), (67.6, -22, -16.45), (67.5, -20.4, -16.52), (68.5, -25.6, -16.36), (68.5, -22.4, -16.45), (68.1, -20.2, -16.52), (64.7, -17.9, -16.58), (67.2, -25.8, -16.37), (62.5, -27.2, -16.44), (56.8, -5.0, -16.82), (53.0, -5.0, -16.72), (54.0, -18.8, -16.49), (57.0, -18.9, -16.52)])
plaza_z = LinearNDInterpolator(PZ[:, :2], PZ[:, 2])
A_ = lambda x, y: (30.236 + (x + 19.3) * .8509 + (y - 20.72) * .5255, -39.356 - (x + 19.3) * .5255 + (y - 20.72) * .8509)      # frame of Atwood
BED = [A_(-29.0, 23.65), A_(-15.48, 23.65), A_(-15.48, 25.95), A_(-29.0, 25.95)]


W_ = layout.broken(); W_.pack(); PIECES = [(x, y, w + 1, h + 1) for x, y, w, h, *_ in W_.rows if w > 6 and h > 6 and x + w < layout.NX and y + h < layout.NY]      # large pieces of the flag pattern


def paving(b):
    """Sandstone flags of the arcades, the porch, the court and the plaza before the north entrance, flush with the ground."""
    s = lambda t, o: tuple(P1 + E2 * t + D2 * o); sl = lambda y: (XC[0] + E2[0] * (y - YA) / E2[1], y); g = [tuple(MF[0]), tuple(MF[7])]; bv = lambda v: (B(-41.3, v), B(0, v)); v0, v1, y0, y1 = -25.89, -25.585, -26.395, -26.09
    so = lambda v: hit(*bv(v), s(0, -.3), s(1, -.3)); t0 = -9.0; NC = .405; k0, k1, k2 = hit(s(0, -.3), s(1, -.3), *g), hit(s(0, .3), s(1, .3), *g), hit(s(0, NC), s(1, NC), *g); t1 = float((np.array(k1) - P1) @ E2)
    south = [B(-41.3, v1), so(v1), k0, tuple(KF), B(UE, GV), B(UE, VR), B(-40.05, VR), B(-40.05, VS), B(-41.3, VS)]; north_ = [sl(y1), (48.6, y1), (48.6, -24.31), (45.5, -24.31), (45.5, GY), J, tuple(S2)]
    court = shapely.Polygon([s(t0, NC), (8.07, -35.35), (8.79, -36.12), (10.74, -36.48), (13.86, -36.75), (16.1, -36.1), A_(-30.57, 20.62), A_(-15.48, 20.62), A_(-15.48, 27.5), A_(-15.32, 27.5), A_(-15.32, 34.96), A_(-9.7, 34.96), A_(-9.7, 39.6), (48.3, -28.3), (48.6, -28.3), (48.6, y0), sl(y0), tuple(S2), tuple(S1), tuple(S0), tuple(EW), tuple(DN), g[1], k2]).buffer(0).difference(shapely.Polygon(BED))
    lay(b, south, FC, 29.1 + 90, off=(.2, .1)); lay(b, north_, FC, 90, off=(.35, .2)); [lay(b, q, FC, -31.8, off=(0, .12)) for q in parts(court)]
    # one course of grey stones, a foot square, along the columns of both arms; every joint is a gap over a dark ground
    rng = np.random.default_rng(7)
    def stone(p, q, z=FC):                                                                  # q: plan ring in the frame of p; the picture of each stone lies between the joints of the pattern
        q = np.array(q); u = q - q.min(0); x, y, w, h = PIECES[rng.integers(len(PIECES))]; k = min(1, min(w, h) * .055 - .03) / max(.30, u.max()); p.poly([(*c, z) for c in q], "paver_bluestone", tint=int(rng.integers(0, 70)), seed=0, uv=u * min(k, 1) + (x * .055 + .015, y * .055 + .015), lod=FINE)
    def course(e, a, c, w):                                                                  # e: turn, from a to c along it, w: its two edges
        R = [(a[0], w[0]), (c[0], w[0]), (c[1], w[1]), (a[1], w[1])]
        with b.at(rot=e) as p:
            p.poly([(*q, FC - .009) for q in R], "shadow_void", lod=FINE); p.poly([(*q, FC) for q in R], "paver_bluestone", tint=30, lod=COARSE); x = min(a) - .1; y = w[0] + .014
            p.quad((a[0], y, FC - .36), (c[0], y, FC - .36), (c[0], y, FC - .009), (a[0], y, FC - .009), "shadow_void", lod=FINE)      # behind the joints of the outer side
            while x < max(c):
                for q in parts(shapely.Polygon(R).intersection(shapely.box(x + .0035, w[0] + .002, x + .3015, w[1] - .008))): stone(p, ring_of(q))
                x += .305 + rng.uniform(-.004, .004)
    un = np.array([CS, SN]); course(29.1, (-41.3, -41.3), tuple(float(np.array(so(v)) @ un) for v in (v0, v1)), (v0, v1)); course(0, (sl(y0)[0], sl(y1)[0]), (48.6, 48.6), (y0, y1))
    # seam between the patterns, from the lawn to the glass of the lobby: beige slabs of 3 by 2 feet, beside them a narrow course of grey stones
    b.poly([(*s(t, o), FC - .009) for t, o in ((t0, NC), (t0, -.3), (t1, -.3), (t1, NC))][::-1], "shadow_void", lod=FINE); T = np.arange(t1, t0 + .3, -.914)[::-1]; T = [t0, *T]
    for a, c in zip(T, T[1:]):
        q = [s(t, o) for t, o in ((a + .0015, -.297), (c - .0015, -.297), (c - .0015, .297), (a + .0015, .297))][::-1]; l = np.array([(0, .57), (.57 * (c - a) / .914, .57), (.57 * (c - a) / .914, 0), (0, 0)])[::-1] + .015; b.poly([(*e, FC) for e in q], "paver_rose", tint=int(rng.integers(120, 235)), seed=int(rng.integers(255)), uv=l, lod=FINE)
    a = t0
    while a < t1 - .05: c = min(t1, a + rng.choice((.305, .457, .61, .914))); stone(b, [s(t, o) for t, o in ((a + .003, .304), (c - .003, .304), (c - .003, NC - .006), (a + .003, NC - .006))][::-1]); a = c
    b.poly([(*s(t, o), FC) for t, o in ((t0, -.3), (t1, -.3), (t1, NC), (t0, NC))][::-1], "paver_rose", tint=150, uv=np.array([(.02, .02), (.5, .02), (.5, .5), (.02, .5)]), lod=COARSE)
    disc = lambda x, y, r, m, z=FC: b.poly([(x + r * np.cos(a), y + r * np.sin(a), z + .004) for a in np.linspace(0, 2 * np.pi, 25)[:-1]], m, lod=FINE)
    disc(19.47, -32.95, .33, MD); disc(20.8, -29.87, .15, "bronze_dark"); b.poly([(x, y, FC) for x, y in ((-3.92, -32.69), (-3.29, -31.99), (-3.51, -31.59), (-4.28, -32.05))], "walk_concrete", tint=170, lod=MID)
    U = shapely.unary_union([shapely.Polygon(q).buffer(.004) for q in (south, north_, [B(-41.3, v0), so(v0), so(v1), B(-41.3, v1)], [sl(y0), (48.6, y0), (48.6, y1), sl(y1)], [s(t0, NC), s(t0, -.3), k0, k2])] + [q.buffer(.004) for q in parts(court)]).simplify(.01)
    for q in parts(U):
        H_ = [np.array(shapely.geometry.polygon.orient(q).exterior.coords)[:-1], *[np.array(i.coords)[:-1] for i in shapely.geometry.polygon.orient(q).interiors]]; V = np.vstack(H_); b.collide(np.c_[V, np.full(len(V), FC)], earcut2(H_)); b.paving.append(np.round(b.campus(H_[0]), 2).tolist())
    bed(b)
    # plaza before the north entrance
    S = shapely.Polygon(PLAZA).buffer(0)
    for step, l in ((2.0, FINE), (5.0, COARSE)):
        V, I = [], []; x0, y0_, x1, y1_ = S.bounds
        for i in range(int(x0 // step), int(x1 // step) + 1):
            for j in range(int(y0_ // step), int(y1_ // step) + 1):
                for q in parts(S.intersection(shapely.box(i * step, j * step, (i + 1) * step, (j + 1) * step))): R = np.array(ring_of(q)); I += [t + len(V) for t in np.asarray(earcut2([R])).reshape(-1, 3)]; V += [(x, y, z) for (x, y), z in zip(R, plaza_z(R[:, 0], R[:, 1]) + .010)]
        b.tris(np.array(V), np.array(I), FL_, crease=60, lod=l)
        if l is COARSE: b.collide(np.array(V), np.array(I))
    b.paving.append(np.round(b.campus(np.array(PLAZA)), 2).tolist())


def bed(b):
    """Iris bed before the concrete wall of Atwood: low kerb, four black iron hoops."""
    z = FC + .15; P_ = [BED[2], BED[3], BED[0], BED[1]]; b.sweep(P_, Profile(0, FC - .35).to(0, z).to(-.15, z).to(-.15, z - .13), "walk_concrete", tint=215, caps=False, tol=(0, 0, .3), min_out=(0, 0, .3))
    for x, y in ((-28.37, 24.50), (-25.88, 24.72), (-23.25, 24.62), (-20.77, 24.88)):                         # fitted to two photographs, like size and direction
        with b.at(*A_(x, y), FC + .122, rot=-31.7 + 98) as p: hoop(p)


def hoop(p, w=1.39, h=.833):
    """Iron hoop: half an oval of flat iron, inside it five petals: their edges bend over at the rim and roll up to two scrolls, with a leaf between them, like the tail of a peacock."""
    m = IR; E = lambda r, a: np.array([r * w / 2 * np.cos(a), 0, r * h * np.sin(a)]); A = np.linspace(0, np.pi, 21); d = np.array([0, .021, 0])
    for l, Q in ((FINE, [(w / 2, 0, -.2), *[E(1, a) for a in A], (-w / 2, 0, -.2)]),):
        O, I = (np.array(Q) + [(np.cos(t) * k, 0, np.sin(t) * k) for t in (0, *(A if l is FINE else A[::3]), np.pi)] for k in (.005, -.005))
        for i in range(len(Q) - 1):
            if l is FINE: p.quad(O[i] - d, O[i] + d, O[i + 1] + d, O[i + 1] - d, m, lod=l); p.quad(I[i + 1] - d, I[i + 1] + d, I[i] + d, I[i] - d, m, lod=l)
            if l is not FINE: p.quad(I[i], O[i], O[i + 1], I[i + 1], m, lod=l); p.quad(O[i], I[i], I[i + 1], O[i + 1], m, lod=l); continue
            p.quad(I[i] - d, O[i] - d, O[i + 1] - d, I[i + 1] - d, m, lod=l); p.quad(O[i] + d, I[i] + d, I[i + 1] + d, O[i + 1] + d, m, lod=l)
    def strip(Q, t):                                                                        # iron seen from both sides
        Q = np.array(Q); e = np.gradient(Q, axis=0); n = np.c_[-e[:, 2], 0 * e[:, 0], e[:, 0]]; n /= np.linalg.norm(n, axis=1)[:, None]; A, C = Q + n * t / 2, Q - n * t / 2
        for i in range(len(Q) - 1): p.quad(C[i], C[i + 1], A[i + 1], A[i], m, lod=FINE); p.quad(A[i], A[i + 1], C[i + 1], C[i], m, lod=FINE)
    for a in np.radians((0, 36, 72, 108, 144, 180)): strip([E(.08, a), E(.70, a)], .015)
    for a0 in np.radians((18, 54, 90, 126, 162)):
        for s in (-1, 1):
            c = E(.855, a0 + s * .150); g = lambda t: a0 + s * (1.75 - t * 7.6); e = E(.70, a0 + s * np.pi / 10)
            strip([e, *[c + .092 * (1 - .72 * t) * np.array([np.cos(g(t)), 0, np.sin(g(t))]) for t in np.linspace(0, 1, 10)]], .015)
        L = [E(.84, a0), E(.71, a0 - .085), E(.54, a0), E(.71, a0 + .085)]; p.quad(*L, m, lod=FINE); p.quad(*L[::-1], m, lod=FINE)
        for s in (-1, 1): strip([E(.20, a0 + s * .16), E(.60, a0 + s * .08)], .007)
    p.collide([(-w / 2, 0, -.2), (w / 2, 0, -.2), (w / 2, 0, h * .8), (-w / 2, 0, h * .8)], [[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]])


# ================================================================================================ stairs at the north end
def rail(b, top, posts, hooks=(1, 1), r=.0235):
    """Black pipe rail. top: points of the pipe; its ends run past the last posts and curl down; posts: (x, y, foot)."""
    q = [np.array(p, float) for p in top]
    def hook(a, c): d = (a - c) * (1, 1, 0); d /= np.hypot(d[0], d[1]); return [a + d * .10, a + d * .137 + (0, 0, -.018), a + d * .145 + (0, 0, -.055), a + d * .118 + (0, 0, -.092)]
    line_ = (hook(q[0], q[1])[::-1] if hooks[0] else []) + q + (hook(q[-1], q[-2]) if hooks[1] else []); b.pipe(line_, r, IR, n=(8, 0, 0), lod=FINE); b.pipe(q, r, IR, n=(4, 3, 0), lod=(1,), caps=False); Q = np.array(q); S = np.r_[0, np.cumsum(np.hypot(*np.diff(Q[:, :2], axis=0).T))]; d = Q[-1, :2] - Q[0, :2]; L = np.hypot(*d)
    for x, y, z in posts: t = np.interp(((np.array((x, y)) - Q[0, :2]) @ d) / L ** 2 * S[-1], S, Q[:, 2]); b.pipe([(x, y, z - .06), (x, y, t)], r * .95, IR, n=(8, 0, 0), caps=False, lod=FINE)


def palings(b, foot, top, step=.11, posts=(), end=True):
    """Picket railing whose foot and rail have their own slopes; foot and top: points with the same plan positions."""
    F, T = np.array(foot, float), np.array(top, float); b.bar(T, .045, .03, IR); b.bar(F + (0, 0, .09), .04, .02, IR)
    turn = lambda i: float(np.degrees(np.arctan2(F[i + 1][1] - F[i][1], F[i + 1][0] - F[i][0])))
    for i in range(len(F) - 1):
        n = max(1, int(np.hypot(*(F[i + 1] - F[i])[:2]) / step)); t = ((np.arange(n) + .5) / n)[:, None]; p, q = F[i] + (F[i + 1] - F[i]) * t, T[i] + (T[i + 1] - T[i]) * t
        b._pickets(p, .007, .09, q[:, 2] - p[:, 2], turn(i), IR); b._fence_collide(F[i], F[i + 1], float(T[i][2] - F[i][2]))
    for i in posts:
        with b.at(*F[i], rot=turn(min(i, len(F) - 2))) as p: p.box(-.021, .021, -.021, .021, -.04, float(T[i][2] - F[i][2]), IR, skip="DT", bevel=0, lod=MID)


CB_ = [(48.28, -11.835), (48.6, -11.835), (51.51, -13.42), (52.57, -13.42), (55.58, -14.92), (55.62, -14.92)]   # top of the cheek: x, z
WALL = [(56.6, -28.62), (56.9, -28.53), (67.2, -25.572), (67.9, -26.28), (68.0, -27.10)]    # face of the low granite wall, from the stairs to the high wall


def stairs(b):
    y0, y1 = -28.30, -24.40; m, W = (y0 + y1) / 2, y1 - y0; zm, zl, zb = -14.085, -15.54, -16.34; o = dict(mat=CON, below=.3)
    with b.at(48.6, m, FC, rot=90) as p: p.steps(W, 9, rise=(FC - zm) / 9, run=.30625, **o)
    b.box(51.05, 52.40, y0, y1, zm - .6, zm, CON, skip="DB", lod=MID); b.collide_quad((51.05, y0, zm), (52.4, y0, zm), (52.4, y1, zm), (51.05, y1, zm))
    with b.at(52.40, m, zm, rot=90) as p: p.steps(W, 9, rise=(zm - zl) / 9, run=.325, **o)
    # five steps round the corner of the building, the lower landing, one more riser that runs out toward the wall
    fx = lambda k, y: 56.60 + .335 * k - .272 * (y + 21.9); fy = lambda x: -28.10 + .287 * (x - 58.74); yk = lambda k: -21.83 + .33 * k; xw = lambda y: xn(y) + .075; ze = lambda k: zl - .16 * k
    def cut(k): y = -28.1; [y := fy(fx(k, y)) for _ in range(8)]; return fx(k, y), y
    for k in range(4, -1, -1): b.extrude([(54.95, -28.6), (56.0, -28.89), cut(k), (fx(k, yk(k)), yk(k)), (xw(yk(k)), yk(k))], ze(k + 1) - (.10 if k == 4 else .02), ze(k), CON, lod=MID, skip=(0, 1, 4), bevel=.008)
    fr = lambda y: 61.13 - .3 * (y + 22); c0, c1 = (fr(-26.86) + .03, -26.86), (fr(-18.3), -18.3); wa, wb, wf = (xw(-19.35), -19.35), (xw(-18.4), -18.4), -16.49
    b.poly([(*p, zb) for p in ((56.0, -28.89), c0, c1, wa)], CON); b.poly([(*wa, zb), (*c1, zb), (*wb, wf)], CON)
    for P_, Q_, zq in ((c0, c1, zb), (c1, wb, wf)): b.poly([(*P_, zb - .5), (*Q_, zb - .5), (*Q_, zq), (*P_, zb)], CON)
    for x, y in ((60.2, -22.1), (59.9, -26.8)): b.poly([(x + .33 * np.cos(t), y + .33 * np.sin(t), zb + .005) for t in np.linspace(0, 2 * np.pi, 25)[:-1]], MD, lod=MID)
    c = lambda *P: b.collide_quad(*P); k5 = lambda y: (fx(5, y), y); a0, a5 = (fx(0, -21.83), -21.83), (fx(5, -20.18), -20.18)
    for q_ in (((54.9, -28.6, zl), (*cut(0), zl), (*a0, zl), (54.9, -21.83, zl)), ((*cut(0), zl), (*cut(5), zb), (*a5, zb), (*a0, zl)), ((54.9, -21.83, zl), (*a0, zl), (*a5, zb), (54.9, -20.18, zb))): b.quad(*q_, CON, lod=FAR)
    c((54.9, -28.6, zl), (*cut(0), zl), (*a0, zl), (54.9, -21.83, zl)); c((*cut(0), zl), (*cut(5), zb), (*a5, zb), (*a0, zl)); c((54.4, -21.83, zl), (*a0, zl), (*a5, zb), (54.4, -20.18, zb))
    c((56.0, -28.89, zb), (*c0, zb), (*c1, zb), (*wa, zb)); b.collide(np.array([(*wa, zb), (*c1, zb), (*wb, wf)]), np.array([[0, 1, 2]])); c((*c0, zb), (c0[0] + .5, c0[1] + .1, -16.55), (c1[0] + .5, c1[1] + .4, -16.55), (*c1, zb)); c((*c1, zb), (c1[0] + .2, c1[1] + .6, -16.55), (wb[0], wb[1] + .6, -16.51), (*wb, wf))
    # cheek on the court side: a wall that follows the steps, .17 thick coping, picket rail
    q = CB_; yc = -28.70
    with b.at(48.6, y0, 0, rot=90) as p:
        p.slab([*[(48.6 - x, z - .17) for x, z in q], (48.6 - 55.62, -16.7), (48.6 - 48.28, -16.7)][::-1], yc - y0, 0, CON, tint=104)
        p.slab([*[(48.6 - x, z) for x, z in q], *[(48.6 - x, z - .17) for x, z in q[::-1]]][::-1], yc - y0 - .03, .03, CON, tint=136)
    b.collide([(48.28, y0, -13), (55.62, y0, -16), (55.62, y0, -14.92), (48.28, y0, -11.8)], [[0, 1, 2], [0, 2, 3]])
    ym = (y0 + yc) / 2; x_ = lambda x: next((za + (zb_ - za) * (x - xa) / (xb - xa) for (xa, za), (xb, zb_) in zip(q, q[1:]) if xa <= x <= xb), q[-1][1])
    X = [48.32, 48.6, 51.51, 52.57, 54.66, 55.58]; palings(b, [(x, ym, x_(x)) for x in X], [(x, ym, max(x_(x) + .56, -13.90)) for x in X], posts=(0, 1, 2, 3, 4))
    # black pipe rails: three on the flights, the short ones over the corner steps and over the last riser
    zf = lambda x: np.interp(x, [48.6, 51.05, 51.06, 52.4, 55.0, 55.01], [FC, FC - .1667 * 8, zm, zm, zm - .1617 * 8, zl])
    for y in (y0 + .10, m, y1 - .10): rail(b, [(48.12, y, FC + .93), (48.75, y, FC + .93), (51.15, y, zm + .96), (52.45, y, zm + .96), (55.05, y, zl + .93), (55.62, y, zl + .93)], [(x, y, zf(x)) for x in (48.2, 49.75, 51.2, 52.3, 53.75, 55.35)])
    H = .87
    def short(a, c_, za, zc, u0=.24, u1=.16): a, c_ = np.array(a), np.array(c_); d = (c_ - a) / np.hypot(*(c_ - a)); rail(b, [(*a, za + H), (*(a + d * u0), za + H), (*(c_ - d * u1), zc + H), (*c_, zc + H)], [(*a, za), (*c_, zc)])
    short((57.07, -23.94), (58.87, -23.40), zl, zb); short((57.60, -25.89), (59.40, -25.35), zl, zb); short((58.11, -27.70), (59.91, -27.16), zl, zb); short((56.58, -22.10), (57.75, -19.95), zl, zb); short((55.20, -22.26), (54.98, -20.26), zl, zb); short((54.86, -19.35), (54.76, -18.40), zb, -16.49)
    for a, c_ in (((61.05, -22.75), (61.86, -22.53)), ((61.5, -24.8), (62.4, -24.6)), ((59.4, -18.45), (60.8, -17.9))): short(a, c_, zb, -16.55)


def offset(path, d):
    """Parallel line to the right of a plan path."""
    q = np.array(path, float); e = np.diff(q, axis=0); e /= np.hypot(*e.T)[:, None]; n = np.c_[e[:, 1], -e[:, 0]]; a = np.vstack([n[:1], n]); c = np.vstack([n, n[-1:]]); m = a + c; return q + m * (2 * d / (m * m).sum(1))[:, None]


PAR = [(-15.11, 27.45), (-15.11, 34.77), (-9.5, 34.77), (-9.5, 39.85)]                     # parapet round the end of the service drive, frame of Atwood


def yard(b):
    """Granite walls between PAIS and Atwood: the low wall beside the stairs, the walled yard with piers behind it, the parapet round the end of the service drive, and the wall along the drive. From the lidar and four photographs."""
    # low wall: rough coursed granite, coping of half-metre stones, picket fence
    top = -14.92; L = [(55.63, -28.60), *map(tuple, offset(WALL, .21))]
    with b.at(lod=MID, tint=YT) as e: e.garden_wall(L, top, GA, thick=.42, base=-17.2, coping=.13, coping_mat=GC, over=.04, ends=False)
    def far(p, path, w, z0, z1):
        O, I = offset(path, w / 2), offset(path, -w / 2)
        for i in range(len(O) - 1): p.quad((*O[i], z0), (*O[i + 1], z0), (*O[i + 1], z1), (*O[i], z1), GA, lod=FAR); p.quad((*I[i + 1], z0), (*I[i], z0), (*I[i], z1), (*I[i + 1], z1), GA, lod=FAR); p.quad((*O[i], z1), (*O[i + 1], z1), (*I[i + 1], z1), (*I[i], z1), GC, lod=FAR)
    far(b, L, .46, -17.2, top)
    f = offset(WALL, -.045)
    for A, C in zip(f, f[1:]):
        n = max(1, int(np.hypot(*(C - A)) / .48)); d = (C - A) / np.hypot(*(C - A)); nn = np.array([d[1], -d[0]]) * -1
        for k in range(1, n): u = A + (C - A) * k / n; w = d * .005; b.quad((*(u + w), top - .125), (*(u - w), top - .125), (*(u - w), top - .012), (*(u + w), top - .012), "shadow_void", lod=FINE)
    P_ = [(55.60, -28.52), *map(tuple, offset(WALL, .20))]; palings(b, [(x, y, top) for x, y in P_], [(x, y, -13.90) for x, y in P_], posts=range(len(P_)))
    # everything else stands square to Atwood: local frame of that building
    with b.at(35.77, -67.128, 0, rot=-31.70, tint=YT) as q_:
        for path, w, z0, z1 in (([(1.64, 35.1), (1.64, 47.17), (5.32, 50.85), (12.25, 50.90), (12.35, 40.05)], .50, -16.9, -12.30), ([(-9.4, 35.1), (13.2, 35.1)], .44, -17.2, -13.40), ([(-14.95, 31.25), (13.2, 31.25)], .44, -17.2, -13.38), (PAR, .50, -17.2, -11.46)): far(q_, path, w, z0, z1)
        for x0, x1, y0, y1, z in ((2.7, 10.1, 35.75, 39.1, -11.36), (3.7, 8.9, 39.7, 41.9, -11.93)): q_.box(x0, x1, y0, y1, -15.05, z, "hvac", skip="D", bevel=0, tint=128, lod=FAR)
        q_.box(-15.48, -15.13, 20.60, 27.50, -13.95, -9.97, "concrete_beige", tint=190, skip="D", bevel=0, lod=FAR)      # the wall with the bronze plate, drawn in full below
    with b.at(35.77, -67.128, 0, rot=-31.70, lod=MID, tint=YT) as q:
        def pier(x, y, foot, w=.66, rot=0):
            with q.at(x, y, 0, rot=rot) as p: p.box(-w / 2, w / 2, -w / 2, w / 2, foot, -11.17, GA, skip="DT", collide=True); p.box(-w / 2 - .05, w / 2 + .05, -w / 2 - .05, w / 2 + .05, -11.17, -11.05, GC, lod=MID)
        def panel(A, C, foot, fence=True, da=.36, dc=.36):
            q.garden_wall([A, C], -12.30, GA, thick=.46, base=foot, coping=.13, coping_mat=GC, over=.05, ends=True)
            if fence: A, C = np.array(A), np.array(C); L = np.hypot(*(C - A)); d = (C - A) / L; q.handrail([(*(A + d * da), -12.30), (*(C - d * dc), -12.30)], h=1.07, kind="pickets", mat=IR, spacing=.20, posts=[(L - da - dc) / 2])
        W_ = [(1.64, y) for y in (37.0, 39.55, 42.1, 44.65, 47.17)]; D_ = [(1.64, 47.17), (3.48, 49.01), (5.14, 50.67)]; N_ = [(5.68, 50.90), (8.70, 50.90), (12.10, 50.90)]; E_ = [(12.35, y) for y in (47.65, 45.15, 42.6, 40.05)]
        panel((1.64, 35.1), W_[0], -15.7, False)
        for R, f0 in ((W_, -15.7), (D_, -15.7), (N_, -17.0), ([N_[-1], *E_], -16.6)):
            for A, C in zip(R, R[1:]): panel(A, C, f0, dc=.60 if C == D_[2] else .36)
        for x, y in W_[:-1]: pier(x, y, -15.7)
        pier(*W_[-1], -15.7, .74, 22.5); pier(*D_[1], -15.7, .66, 45); pier(*N_[1], -17.0); pier(*N_[2], -17.0, .74)
        for x, y in E_: pier(x, y, -16.6)
        k = [(5.98, 50.59), (5.98, 51.15), (5.25, 51.15), (4.80, 50.70), (5.20, 50.30), (5.49, 50.59)]; q.extrude(k, -17.0, -11.17, GA, bevel=0, skip=()); q.extrude([(6.03, 50.54), (6.03, 51.20), (5.23, 51.20), (4.73, 50.70), (5.20, 50.23), (5.51, 50.54)], -11.17, -11.05, GC, bevel=0, bottom=True)      # corner pier: a long face to the diagonal
        # what the lidar shows behind it: two flat housings, 3.6 and 3.1 m high
        for x0, x1, y0, y1, z in ((2.7, 10.1, 35.75, 39.1, -11.36), (3.7, 8.9, 39.7, 41.9, -11.93)):
            with q.at((x0 + x1) / 2, (y0 + y1) / 2, -15.05) as p: p.equipment(x1 - x0, y1 - y0, z + 15.05, mat="hvac")
        # wall along the drive with its fence; parapet of the court round the end of the drive; service door at its end
        q.garden_wall([(-9.4, 35.1), (13.2, 35.1)], -13.40, GA, thick=.40, base=-17.2, coping=.12, coping_mat=CON, over=.03); q.handrail([(-9.2, 35.1, -13.40), (13.0, 35.1, -13.40)], h=1.25, kind="pickets", mat=IR, spacing=.13, post=2.4)
        q.garden_wall([(-14.95, 31.25), (13.2, 31.25)], -13.38, GA, thick=.40, base=-17.2, coping=.12, coping_mat=CON, over=.03); q.handrail([(-14.8, 31.25, -13.38), (13.0, 31.25, -13.38)], h=1.07, kind="pickets", mat=IR, spacing=.13, post=2.4)
        q.garden_wall(PAR, -11.46, GA, thick=.40, base=-17.2, coping=.105, coping_mat=GC, over=.06)
        with q.at(-14.90, 33.1, -16.62, rot=90) as p:
            p.box(-1.55, 1.55, -.05, 0, 0, 3.25, MT, skip="BD", tint=GT, bevel=0, lod=MID)
            for k in range(24): p.quad((-1.45, -.056 - .008 * (k % 2), .06 + .13 * k), (1.45, -.056 - .008 * (k % 2), .06 + .13 * k), (1.45, -.064 + .008 * (k % 2), .185 + .13 * k), (-1.45, -.064 + .008 * (k % 2), .185 + .13 * k), MT, tint=GT + 60, lod=FINE)
        # concrete wall with a bronze plate between the court and the lower plaza, a stone seat beside it
        with q.at(tint=186, lod=ALL) as p:
            p.box(-15.48, -15.13, 20.60, 27.50, -13.95, -10.22, "concrete_beige", skip="DT", collide=True); p.box(-15.50, -15.11, 20.60, 27.52, -10.21, -9.97, "concrete_beige", tint=215, skip="")
            p.box(-15.80, -15.32, 27.75, 29.65, -12.65, -12.08, "concrete_smooth", tint=190, skip="DR", lod=MID, collide=True)
        with q.at(-15.48, 24.05, 0, rot=-90) as p:                                           # x toward the wall of Atwood, y into the wall
            line(p, -3.45, 3.42, -10.215, y=-.004, h=.006, mat="shadow_void"); line(p, -2.6, -.95, -11.35, y=-.008, h=.008, mat="concrete_beige", tint=0)
            p.box(-3.28, -2.87, -.02, 0, -10.89, -10.50, "bronze_dark", skip="B", tint=150, bevel=.004, lod=FINE)
            for z in (-10.58, -10.63, -10.68, -10.73, -10.78): p.quad((-3.22, -.022, z), (-2.93, -.022, z), (-2.93, -.022, z + .018), (-3.22, -.022, z + .018), "bronze_dark", tint=235, lod=FINE)


# ================================================================================================ the whole
def build():
    b = Building("pais", "Psychology and Interdisciplinary Sciences", osm=["way/167837153"], origin=(-316.8, 30.7), angle=66.7, floors=(-16.55, -12.6, -8.55, -4.65, -.75, 4.4)); b.thrift = "far"
    shell(b); strips(b); bay(b); slot(b); arcade(b); upper(b); tiles(b); stairs(b); paving(b); yard(b); masses(b); notes(b)
    return b


def masses(b):
    """Far shadows."""
    b.shadow_box(45.5, 54.6, -24.3, -15.9, -17, 11.9); b.shadow_box(0, 52.8, -19.9, -4.6, -17, 7.2); b.shadow_box(3.9, 22, -19.9, -8.6, 7, HV - .05); b.shadow_box(10, XN, YA, -19.9, FF, SR - .08); b.shadow_box(22, 47.4, -9.0, -6.0, 7, 10.4)
    with b.at(0, 0, 0, rot=29.1) as p: p.shadow_box(-42.4, 0, -19.33, -3.1, -17, 7.2); p.shadow_box(-41.1, -12.4, VB, -19.33, FF, SR - .08); p.shadow_box(-40, -6, -19.33, -8.35, 7, HV - .05); p.shadow_box(-44.85, -40.05, VS, -13.9, -17, HS - .05)


def notes(b):
    b.foot_ok(4, "The glazing beside the north entrance reaches the paving of the plaza: photograph pais_exterior_front_03.", x=53.42, y=-9.60, r=2.5)
    b.note("South end of PAIS: no photograph shows it. Outline and heights are measured (lidar); windows, the strip window in the flat block and the service door are guessed after the north end. The recess behind the south end of the arcade is seen in pais_exterior_side_04, its depth and its door are guessed.")
    b.note("West side of PAIS: number, width and place of the windows from the leaning aerial of 2025, their sills from the pink courses; ground-floor windows, the downspouts and the glazed way out under the glass bay (made like the north entrance) are guessed.")
    b.note("Underside of the tiled eaves of PAIS (level, plain stucco) is guessed; the overhang is measured.")
    b.note("Louvres of the set-back storey of PAIS: measured over the north arm (pais_exterior_back_01), their groups over the south arm from the oblique photograph of 2024; the upright bars between them are guessed there.")
    b.note("Between PAIS and Atwood: roller door at the end of the service drive, the two housings in the walled yard and the south wall of the drive with its fence are guessed; walls, piers and fences to the north are measured. The words 36 EAGLE ROW and NORTH ENTRANCE over the north door are read from a small photograph.")
    b.note("Court bed: place and number of the iron hoops from three photographs, their scrolls simplified. The stone seat before the wall with the plaque is guessed from a light strip in pais_exterior_side_03.")


RIMS = [('paver_bluestone', -287.15, -12.59, 4.98, 9.0), ('paver_bluestone', -289.41, -12.59, -17.18, 45.8), ('flags_trio', -282.34, -16.55, -74.97, 7.8), ('flags_trio', -289.12, -16.78, -80.13, 30.2), ('flags_trio', -267.01, -12.59, -43.96, 3.5), ('limestone_dressed', -290.25, -12.14, -1.29, 0.3), ('flags_trio', -277.72, -12.59, -35.02, 24.9), ('flags_trio', -267.03, -16.37, -83.24, 8.1), ('flags_trio', -287.65, -12.59, 7.85, 1.9), ('walk_concrete', -289.06, -12.59, -14.99, 2.7), ('paver_rose', -286.71, -12.59, -21.01, 9.7), ('flags_trio', -272.61, -16.53, -84.20, 1.8)]      # free edges found by tools/buildings/holes.py (material, x, height, z, length): they get a side
if __name__ == "__main__": skirts(build(), RIMS).save(check="--check" in sys.argv)
