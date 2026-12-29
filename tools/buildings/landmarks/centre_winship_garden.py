"""Healing garden of the Winship Cancer Institute (2004), in the court between its south wall and the clinic buildings: S-shaped fountain with a fall, terrace of engraved pavers, walks of washed concrete, walls of brown
ledge stone, the curved stair down from the garden door.

Frame of centre_winship.py: x to the WEST along the house, y to the SOUTH, z up, all heights game heights (NAVD88 - 280). MEASURED: photograph 016 (about 2016, solved to 4 px), 013 (2004 to 2006, from above,
2.4 px) and 014 (1.3 px), the landscape plan of the building time laid over them, and the raw lidar of 2018: outlines of fountain and walls (3 to 8 cm), tops of all walls (3 cm), the ground (2 cm), both water levels,
the lip of the fall, the bands of the terrace, the benches. SEEN in one photograph only or GUESSED: see remarks().
The ground outside the paving, the beds and the walks to the clinic belong to the terrain (.cache/shots/winship-garden/winship_garden_terrain.json); plants are not part of the model."""
import os, sys

sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box as rect
from shapely.ops import unary_union
from kit import *
from kit.mesh import earcut2
from _winship_garden_parts import BLUE, FAR_T, FARSTONE, Line, bench, block, face, floor, parasol, pave, pick, pieces, plate, pool, ribbon, ring_of, rubble, slabs, wall

# mixtures: material, share, middle and spread of the tint, how much finer than elsewhere its texture lies
PALE = (("limestone_dressed", .50, 12, 12, 1.0), ("cast_stone_rose", .28, 80, 45, 1.0), ("walk_concrete", .22, 230, 20, 1.0))        # pale engraved pavers
FRAME = (("terracotta_red", 1, 24, 24, 1.5),)                              # large red pavers round the panels, in photograph 016 a dusty red (.31, .18, .14)
FIELD = (("brick_brown", .72, 118, 110, "brick"), ("paver_brick", .28, 50, 50, "brick"))        # small pavers inside: plum, dusky red and slate grey
TAN, GREY, DARK = ("aggregate_tan", 128, 3.0, 35), ("roof_gravel", 110, 3.0, 20), ("mulch_pine", 0)      # washed concrete: material, tint, how much finer than the pattern of the material, its direction
RAIL, FARBLUE = "aluminium", ("concrete_formed", 42)

# ---------------------------------------------------------------------------------------------- the ground: lidar 2018, one height per metre, 2 cm
GX, GY = np.arange(70, 93), np.arange(34, 47)
GZ = np.array([[9.48, 9.48, 9.47, 9.46, 9.44, 9.43, 9.43, 9.41, 9.36, 9.29, 9.20, 9.10, 8.98, 8.87, 8.77, 8.67, 8.57, 8.49, 8.41, 8.34, 8.26, 8.19, 8.12], [9.41, 9.41, 9.41, 9.41, 9.41, 9.42, 9.41, 9.38, 9.31, 9.23, 9.13, 9.02, 8.92, 8.81, 8.72, 8.62, 8.54, 8.45, 8.38, 8.30, 8.23, 8.16, 8.09],
               [9.33, 9.34, 9.34, 9.36, 9.38, 9.40, 9.40, 9.34, 9.26, 9.16, 9.05, 8.95, 8.85, 8.76, 8.67, 8.58, 8.50, 8.42, 8.35, 8.27, 8.20, 8.12, 8.05], [9.27, 9.27, 9.27, 9.29, 9.33, 9.37, 9.36, 9.28, 9.18, 9.08, 8.98, 8.88, 8.79, 8.70, 8.62, 8.54, 8.47, 8.39, 8.31, 8.24, 8.16, 8.09, 8.02],
               [9.21, 9.21, 9.20, 9.21, 9.24, 9.26, 9.24, 9.18, 9.10, 9.01, 8.92, 8.82, 8.73, 8.66, 8.59, 8.51, 8.44, 8.36, 8.28, 8.20, 8.13, 8.05, 7.98], [9.16, 9.15, 9.14, 9.13, 9.13, 9.12, 9.10, 9.06, 9.01, 8.94, 8.86, 8.78, 8.69, 8.63, 8.56, 8.49, 8.41, 8.33, 8.25, 8.16, 8.09, 8.01, 7.94],
               [9.10, 9.09, 9.07, 9.06, 9.03, 8.99, 8.97, 8.95, 8.93, 8.90, 8.83, 8.75, 8.68, 8.61, 8.55, 8.47, 8.39, 8.30, 8.21, 8.13, 8.04, 7.97, 7.90], [9.04, 9.03, 9.02, 9.00, 8.96, 8.91, 8.88, 8.87, 8.88, 8.87, 8.81, 8.74, 8.68, 8.62, 8.54, 8.45, 8.36, 8.27, 8.18, 8.09, 8.00, 7.92, 7.84],
               [8.98, 8.97, 8.96, 8.94, 8.92, 8.89, 8.87, 8.86, 8.86, 8.85, 8.80, 8.72, 8.66, 8.60, 8.52, 8.44, 8.34, 8.25, 8.16, 8.06, 7.97, 7.88, 7.79], [8.90, 8.90, 8.89, 8.89, 8.90, 8.89, 8.88, 8.88, 8.87, 8.84, 8.78, 8.72, 8.65, 8.58, 8.50, 8.42, 8.32, 8.23, 8.13, 8.03, 7.93, 7.83, 7.74],
               [8.83, 8.84, 8.85, 8.86, 8.88, 8.89, 8.91, 8.91, 8.88, 8.84, 8.78, 8.72, 8.65, 8.57, 8.49, 8.40, 8.30, 8.20, 8.10, 8.00, 7.90, 7.79, 7.69], [8.75, 8.77, 8.81, 8.84, 8.87, 8.90, 8.92, 8.92, 8.89, 8.85, 8.79, 8.72, 8.64, 8.56, 8.47, 8.38, 8.28, 8.18, 8.08, 7.97, 7.86, 7.75, 7.64],
               [8.66, 8.71, 8.77, 8.82, 8.87, 8.91, 8.93, 8.93, 8.91, 8.86, 8.79, 8.72, 8.64, 8.55, 8.46, 8.36, 8.26, 8.16, 8.05, 7.94, 7.83, 7.71, 7.60]]).T


def walk(x, y):
    """Height of the walks."""
    x, y = np.clip(np.asarray(x, float), GX[0], GX[-1] - 1e-6), np.clip(np.asarray(y, float), GY[0], GY[-1] - 1e-6); i, j = (np.floor(x) - GX[0]).astype(int), (np.floor(y) - GY[0]).astype(int); u, v = x - GX[i], y - GY[j]
    return (GZ[i, j] * (1 - u) + GZ[i + 1, j] * u) * (1 - v) + (GZ[i, j + 1] * (1 - u) + GZ[i + 1, j + 1] * u) * v


def plaza(x, y): """The terrace is a plane that falls to the south-east."""; return 9.447 + .0171 * (np.asarray(x, float) - 78) - .0287 * (np.asarray(y, float) - 36)
def on(f, line, off=0.0): """Ground along a line."""; return lambda s: f(*np.moveaxis(line(s, off), -1, 0))


# ---------------------------------------------------------------------------------------------- lines of the fountain (plan and photograph 016)
CAP, RIM, HIGH, LOW, LIPZ, CRESTZ = 10.36, 9.38, 10.15, 9.14, 10.02, 10.138        # tops of both copings, both water levels, the slabs of the fall at the front and at the back
UN = Line([(81.09, 37.29), (80.87, 37.41), (80.49, 37.69), (80.08, 37.91), (79.67, 38.07), (79.18, 38.17), (78.70, 38.18), (78.22, 38.17), (77.73, 38.09), (77.25, 37.93), (76.77, 37.70), (76.29, 37.41), (75.87, 37.10), (75.53, 36.82), (75.22, 36.69), (74.84, 36.69), (74.42, 36.80), (74.08, 37.00), (73.80, 37.20), (73.67, 37.41)], .0002)   # high wall, terrace side
US = Line([(80.94, 37.79), (80.56, 38.03), (80.15, 38.24), (79.67, 38.41), (79.11, 38.49), (78.56, 38.49), (78.15, 38.47), (77.67, 38.38), (77.18, 38.24), (76.70, 38.03), (76.22, 37.76), (75.80, 37.44), (75.46, 37.17), (75.22, 37.03), (74.91, 37.01), (74.56, 37.07), (74.32, 37.17)], .0002)      # its water side
WO, WI = Line([(81.60, 38.39), (81.54, 38.24), (81.46, 38.00), (81.29, 37.69), (81.09, 37.29)]), Line([(81.22, 38.39), (81.11, 38.07), (80.94, 37.79)])                      # its west leg, to the pier, outside and inside
PIER = (81.22, 81.67, 38.39, 38.87)
EO = [(73.67, 37.41), (73.49, 37.76), (73.39, 38.17), (73.39, 38.51), (73.49, 38.86), (73.70, 39.20), (73.98, 39.51), (74.32, 39.72), (74.70, 39.82), (75.18, 39.88), (75.80, 39.95), (76.29, 40.02), (76.70, 40.11), (77.11, 40.31), (77.53, 40.58), (77.87, 40.89), (78.15, 41.20), (78.29, 41.29)]
LE = Line(EO, .0003).back()                                               # low rim outside: from its sharp corner to the east pier
LW = Line([(81.60, 38.86), (81.60, 38.93), (81.53, 39.41), (81.39, 39.82), (81.18, 40.20), (80.91, 40.55), (80.56, 40.82), (80.15, 41.05), (79.73, 41.20), (79.25, 41.27), (78.84, 41.29), (78.29, 41.29)], .0003)          # from the west pier to the corner
IE = Line([(73.84, 37.58), (73.73, 37.89), (73.68, 38.24), (73.73, 38.58), (73.87, 38.89), (74.08, 39.17), (74.39, 39.41), (74.70, 39.51), (75.18, 39.58), (75.80, 39.65), (76.36, 39.72), (76.77, 39.82), (77.18, 40.00), (77.60, 40.24), (77.94, 40.51), (78.22, 40.79), (78.37, 40.95)], .0003).back()
IW = Line([(81.22, 38.86), (81.22, 38.93), (81.18, 39.34), (81.04, 39.76), (80.77, 40.17), (80.42, 40.48), (80.01, 40.72), (79.67, 40.86), (79.25, 40.93), (78.84, 40.95), (78.37, 40.95)], .0003)
CREST = Line([(80.7, 38.78), (80.3, 38.89), (79.7, 38.96), (79.1, 39.0), (78.6, 39.0), (78.3, 38.97), (77.95, 38.89), (77.5, 38.75), (77.05, 38.58), (76.7, 38.4), (76.36, 38.23), (76.1, 38.07), (75.9, 37.93), (75.7, 37.8), (75.57, 37.68), (75.47, 37.57)], .0003)
LIP = Line([(80.60, 39.00), (79.9, 39.22), (79.4, 39.31), (78.9, 39.34), (78.41, 39.33), (77.64, 39.23), (77.3, 39.13), (76.83, 38.98), (76.51, 38.84), (76.28, 38.71), (76.06, 38.59), (75.88, 38.48), (75.77, 38.41), (75.49, 38.21), (75.23, 38.03), (74.98, 37.85), (74.77, 37.69)], .0003)
rimz = lambda s: np.interp(LE.L - np.asarray(s, float), [0, .6, 1.2, 1.9, 2.7], [9.80, 9.63, 9.54, 9.45, RIM])     # the low rim climbs to the east pier
FOOT = np.vstack([LW(np.linspace(0, LW.L, 30))[:-1], LE(np.linspace(0, LE.L, 50))[:-1], UN.back()(np.linspace(0, UN.L, 50)), WO.back().P[1:], [(81.67, 38.39), (81.67, 38.87)]])      # foot of the whole fountain, counter-clockwise


# ---------------------------------------------------------------------------------------------- lines of the garden
PLASTER = [(77.57, 34.40), (68.98, 34.40)]
EASTW = [(68.81, 34.23), (68.81, 43.62)]
SW = Line([(72.23, 34.56), (72.23, 34.88), (72.01, 35.42), (71.61, 35.85), (71.07, 36.22), (70.75, 36.90), (70.53, 37.57), (70.53, 38.37), (70.67, 39.18), (71.07, 40.12), (71.47, 40.79), (71.69, 41.46), (71.74, 42.14), (71.53, 42.73), (71.07, 43.21), (70.27, 43.53), (68.98, 43.61)], .0003)       # bed wall, then inner wall of the stair
SO = Line([(72.68, 43.21), (72.55, 43.75), (72.28, 44.23), (71.74, 44.69), (71.07, 44.96), (70.27, 45.09), (69.06, 45.15), (67.85, 45.23), (66.91, 45.28), (65.5, 45.31), (64.06, 45.32)], .0003)     # outer wall of the stair and of the landing (lidar: top 11.74 as far as the house)
RB = Line([(78.60, 43.48), (78.33, 43.96), (77.79, 44.61), (77.12, 45.09), (76.31, 45.36), (75.64, 45.44), (74.83, 45.31), (74.03, 44.96), (73.44, 44.45), (73.09, 43.80), (72.95, 43.21)], .0003)                                                                                                     # seat wall round the round bed
_WW = Line([(82.49, 32.46), (82.49, 34.07), (82.30, 35.15), (82.09, 36.01), (82.01, 36.28)], .0002); _WS = Line([(82.01, 36.28), (82.49, 37.03), (82.73, 37.84), (82.84, 38.37)], .0002)             
WW, WC = Line(np.vstack([_WW.P, _WS.P[1:]])), _WW.L                       # west wall of the terrace; from its corner (at WC) on it goes along the steps
CURVE = Line([(84.86, 37.45), (85.58, 37.35), (86.39, 37.35), (87.20, 37.62), (88.00, 38.16), (88.81, 38.78), (89.61, 39.18), (90.42, 39.31), (90.96, 39.37)], .0004)
CW = Line(np.vstack([CURVE.P, [(91.09, 39.37), (91.09, 32.21), (88.15, 32.21)]]))      # the curving wall runs on along the walk beside the clinic and back to the house (plan of the garden; lidar: bed 8.65, walk 7.95)
KERB = Line([(82.72, 41.92), (82.0, 42.33), (80.75, 42.8), (79.0, 43.4), (78.62, 43.46)], .0002)
STEPS = [[(82.02, 36.30), (81.90, 36.72), (81.55, 37.08), (81.12, 37.36)], [(82.33, 36.78), (82.02, 37.24), (81.60, 37.56), (81.22, 37.70)], [(82.68, 37.45), (82.25, 37.76), (81.80, 37.94), (81.38, 38.02)], [(82.86, 38.12), (82.35, 38.24), (81.85, 38.31), (81.50, 38.33)]]     # risers of the four west steps, west to east
STAIR = [((71.533, 42.867), (72.383, 43.417)), ((71.333, 43.10), (72.133, 43.817)), ((71.05, 43.267), (71.783, 44.133)), ((70.817, 43.467), (71.40, 44.433)), ((70.55, 43.617), (70.967, 44.633)), ((70.25, 43.717), (70.50, 44.85)), ((69.933, 43.75), (70.04, 44.933)), ((69.617, 43.767), (69.617, 44.95)), ((69.333, 43.767), (69.327, 44.95)), ((69.017, 43.767), (69.007, 44.967))]     # risers of the curved stair, from below
BED = (75.8, 42.6); BR = 1.14                                             # round bed
circle = lambda r, a=0, c=360, n=40: np.c_[BED[0] + r * np.cos(np.radians(np.linspace(a, c, n))), BED[1] + r * np.sin(np.radians(np.linspace(a, c, n)))]
ARC_O = Line([(74.18, 34.50), (74.27, 35.05), (74.4, 35.5), (74.6, 35.85), (74.85, 36.2), (75.1, 36.5), (75.42, 36.86)], .0001); ARC_I = Line([(74.55, 34.50), (74.65, 35.15), (74.75, 35.5), (74.95, 35.85), (75.15, 36.15), (75.4, 36.45), (75.82, 36.90)], .0001)     # pale band along the east edge of the terrace
PAVED = np.vstack([[(82.49, 32.62), (78.72, 32.62), (78.72, 34.28), (77.60, 34.28), (77.60, 34.40), (72.23, 34.40)], SW(SW.knots(.02)), [(68.9, 43.70), (68.9, 45.15)], SO.back()(SO.back().knots(.02, SO.back().near((68.9, 45.16)) + .1)), RB.back()(RB.back().knots(.02)), KERB.back()(KERB.back().knots(.02))[1:], [(82.72, 41.65), (91.2, 41.65), (91.2, 39.37)], CURVE.back()(CURVE.back().knots(.02)), [(84.80, 38.55), (82.84, 38.55)], WW.back()(WW.back().knots(.02))[:-1]])      # everything the model paves
G_PAVED, G_FOUNT, G_BED = Polygon(PAVED).buffer(0), Polygon(FOOT).buffer(0), Polygon(circle(BR)[:-1])


def terrace_outline():
    """The terrace: from the house wall to the fountain, between its west wall and the pale band in the east; runs a little way under all walls."""
    p = [(82.45, 32.62), (78.72, 32.62), (78.72, 34.28), (77.52, 34.28), (77.52, 34.52), *ARC_O.P[ARC_O.P[:, 1] > 34.52][::6].tolist(), tuple(ARC_O.P[-1]), *UN.back()(np.linspace(2.25, UN.L - .02, 26), -.05).tolist(), *STEPS[0][::-1], *[tuple(q) for q in _WW.back()(np.linspace(0, _WW.L, 9))[1:]]]
    return Polygon(p).buffer(0)


# ---------------------------------------------------------------------------------------------- the fountain
def fixed(v): return lambda s: np.full(np.shape(s), float(v))
def unit_(v): return v / np.linalg.norm(v, axis=-1, keepdims=True)


TH = .055                                                                 # thickness of the smooth copings
HO = Line(np.vstack([UN.back().P, [(81.29, 37.69), (81.46, 38.00), (81.60, 38.37)]]))       # high wall and its west leg outside, from the east end round the corner to the pier
HI = Line(np.vstack([[(74.02, 37.62)], US.back().P, [(81.11, 38.07), (81.22, 38.37)]]))        # and inside
EAST_END = Line([(74.02, 37.62), (73.67, 37.41)]); BACK = LIP.moved(-.17)


def fountain(b):
    rng = np.random.default_rng(2004); un = UN.L; o = dict(cut=.22, size=1.16, long=(.85, 2.1)); e = dict(cut=.2, size=1.3, long=(.85, 2.0))
    # ---- high wall: terrace side, its east end, the leg and the pier in the west
    lo = lambda s: np.where(np.asarray(s) < un, on(plaza, HO)(s), np.interp(s, [un, un + .10, un + .50, un + .85, un + 1.2], [9.42, 9.40, 9.24, 9.06, 8.80])); pier = Line([(81.60, 38.39), (81.67, 38.39), (81.67, 38.87), (81.22, 38.87), (81.22, 38.39)]); lap = Line([(74.32, 37.17), (74.02, 37.62)])
    turn = Line(np.vstack([LE.P, HO.P[1:]])); step = 9.80 - TH; rubble(b, turn, lambda s: np.where(np.asarray(s) < LE.L, on(walk, LE, .1)(np.minimum(s, LE.L)), lo(np.maximum(np.asarray(s, float) - LE.L, 0))), lambda s: np.where(np.asarray(s) < LE.L, rimz(np.minimum(s, LE.L)) - TH, step), rng, **o); rubble(b, HO, step + .004, CAP - TH, rng, **o, foot=.02)
    rubble(b, EAST_END, 9.30, CAP - TH, rng, **e); rubble(b, pier, [(0, 8.72), (.55, 8.72), (.56, RIM - .06), (1.0, RIM - .06), (1.01, LOW), (1.5, LOW)], CAP - TH, rng, **e, foot=.1); rubble(b, lap, LOW - .06, CAP - TH, rng, **e, foot=.05)
    for l, t in (((1,), .06), (FAR, .25)):
        for ln, g in ((HO, 8.6), (EAST_END, 9.0), (pier, 8.5), (lap, 9.0)): face(b, ln, g, CAP - (TH if l == (1,) else 0), FARSTONE, FAR_T, l, t)
    c = np.r_[0, np.cumsum(rng.uniform(.62, .88, 11))]; c = [*(c / c[-1] * un), HO.L]; slabs(b, HO, HI, c, CAP, rng, close=(True, False)); x0, x1, y0, y1 = PIER; plate(b, [(x0 - .05, y0 - .015), (x1 + .055, y0 - .015), (x1 + .055, y1 + .055), (x0 - .05, y1 + .055)], CAP + .001, TH, rng)
    hi = Line(HI.back().P); s1 = hi.L - lap.L                                   # black tiles on the water side of the high wall, down into the lower pool where that reaches back to it, between the small slab and the east end
    for l, t in ((FINE, .025), (COARSE, .1)): face(b, hi, HIGH - .3, CAP - TH, "granite_black", None, l, t, 0, 0, s1); face(b, hi, LOW - .15, HIGH - .3, "granite_black", None, l, t, 0, hi.near((75.08, 37.02)), s1)
    # ---- low rim: two pieces that meet in a sharp corner
    ce = np.r_[0, np.cumsum(rng.uniform(.85, 1.05, 7))]
    for ln, inn, z, cuts in ((LW, IW, fixed(RIM), np.linspace(0, LW.L, 6)), (LE, IE, rimz, ce / ce[-1] * LE.L)):
        slabs(b, ln, inn, cuts, z, rng); lo = on(walk, ln, .1); k = ln.L / inn.L; ln is LW and rubble(b, ln, lo, lambda s, z=z: z(s) - TH, rng, **o)
        for l, t in (((1,), .06), (FAR, .25)): face(b, ln, lambda s, lo=lo: lo(s) - .3, lambda s, z=z, l=l: z(s) - (TH if l == (1,) else 0), FARSTONE, FAR_T, l, t)
        for l, t in ((FINE, .02), (COARSE, .1)): face(b, inn.back(), LOW - .12, lambda s, z=z, k=k, L=ln.L: z(L - s * k) - TH, "granite_black", None, l, t)
    p, q0, q1 = LW.P[-1], LW.normal(LW.L), LE.normal(0); d0, d1 = unit_(LW.P[-1] - LW.P[-3]), unit_(LE.P[2] - LE.P[0]); plate(b, ring_of(Polygon([p - (q0 + q1) * .06, p - d0 * .10 + q0 * .053, p + (q0 + q1) / (1 + q0 @ q1) * .055, p + d1 * .10 + q1 * .053]).convex_hull), RIM - .0015, TH, rng, bev=.003, lod=FINE)
    # ---- the fall: a wall of ledge stone 17 cm behind the lip, black tiles at its foot; the edge of the slabs over which the water comes
    a, c = BACK.near((80.55, 38.82)), BACK.near((74.965, 37.615)); rubble(b, BACK, 9.25, LIPZ - .045, rng, s0=a, s1=c, size=1.5, foot=.02, dark=-20); face(b, BACK, LOW - .15, 9.26, "granite_black", None, FINE, .02, .004, a, c); face(b, BACK, LOW - .15, LIPZ, FARSTONE, 0, COARSE, .1, 0, a)
    s = LIP.knots(.012, step=.6); f = lambda o, z: np.c_[LIP(s, o), np.full(len(s), z)]; b.grid(np.stack([f(-.17, LIPZ - .052), f(0, LIPZ - .052), f(0, LIPZ - .004)], 1), "granite_wet", sharp_v=[1], tint=60, lod=FINE)
    s = np.linspace(0, 1, 5); b.grid(np.stack([np.c_[LIP(s * LIP.L), np.full(5, LIPZ)], np.c_[CREST(s * CREST.L, -.03), np.full(5, CRESTZ)]], 1), "granite_wet", lod=FAR)
    b.poly([(74.955, 37.665, LIPZ + .034), (74.955, 37.60, LIPZ + .036), (75.19, 37.32, HIGH + .001), (75.47, 37.56, HIGH + .001)], "granite_wet", tint=60, lod=MID); face(b, Line([(75.03, 37.09), (75.05, 36.98)]), LOW - .1, HIGH + .004, "granite_black", None, MID)      # the last slab of the fall reaches the small pier; the upper pool ends between that and the high wall
    # ---- a small lower slab on ledge stone at either end of the fall
    for ring, z, sides in (([(74.65, 37.23), (75.01, 37.08), (75.21, 37.34), (74.97, 37.61)], 10.28, ((3, 0, LOW - .06), (2, 3, 9.98), (1, 2, HIGH - .1))), ([(80.60, 38.60), (81.24, 38.37), (81.24, 38.87), (80.57, 39.02)], 10.285, ((3, 0, LOW - .06), (2, 3, LOW - .06), (0, 1, HIGH - .1)))):
        r = np.array(ring); m = r.mean(0); plate(b, ring_of(Polygon(r + (r - m) * .06)), z, .05, rng)
        for i, j, g0 in sides: rubble(b, Line([r[i], r[j]]), g0, z - .05, rng, **e, foot=0.0); face(b, Line([r[i], r[j]]), g0, z - .05, FARSTONE, FAR_T, COARSE)
    water(b)
    # ---- to bump into, and for the shadows
    for ln, z in ((HO, fixed(CAP)), (EAST_END, fixed(CAP)), (LW, fixed(RIM)), (LE, rimz), (Line([(81.60, 38.37), (81.67, 38.39), (81.67, 38.87), (81.60, 38.93)]), fixed(CAP))): face_col(b, ln, 8.2, z)
    mid = lambda o, i, t=np.linspace(0, 1, 60): Line((o(t * o.L) + i(t * i.L)) / 2); block(b, mid(UN, US), .16, 8.9, CAP, .18); block(b, mid(LW, IW), .17, 8.3, RIM, .16); block(b, mid(LE, IE), .17, 8.5, RIM, .16); block(b, LIP.moved(-.18), .18, 8.9, LIPZ, .2)


def face_col(b, ln, lo, hi, tol=.08):
    """Nobody walks through this line."""
    s = ln.knots(tol); q = ln(s); z = hi(s); [b.collide_quad((*q[i], lo), (*q[i + 1], lo), (*q[i + 1], z[i + 1]), (*q[i], z[i])) for i in range(len(s) - 1)]


def beds(b, up, low):
    """What carries somebody who steps into a pool: its bottom, 0.35 m below the water (the depth is a guess, the bottom is not seen), so that he can climb out over the rim."""
    for r, z in ((up, HIGH - .35), (low, LOW - .35)): r = ring_of(Polygon(r).buffer(.12).simplify(.04)); b.collide(np.c_[r, np.full(len(r), z)], earcut2([r]))


def water(b):
    """Upper pool; a film over the slabs that mirrors the sky; the fall in sheets, which part where two slabs meet and narrow as they fall, with bright beads along their edges (photographs 014 and 016); foam; the lower pool."""
    rng = np.random.default_rng(16); far = lambda x, y, L: np.hypot(*(np.c_[x, y][:, None] - L[None]).transpose(2, 0, 1)).min(1); back, front = CREST(np.linspace(0, CREST.L, 14)), LIP(np.linspace(0, LIP.L, 60), .13)
    up = np.vstack([US(np.linspace(0, US.near((75.05, 37.0)), 20), -.02), [(75.02, 37.06), (75.22, 37.33), (75.42, 37.55)], CREST.back()(np.linspace(0, CREST.L, 14), .02), [(80.60, 38.62), (81.25, 38.38), (81.13, 38.07)]]); pool(b, up, HIGH, lambda x, y: np.interp(far(x, y, back), [0, .25, .6], [84, 72, 52]), .7, 1.8)
    low = np.vstack([IW(np.linspace(0, IW.L, 12), .02)[:-1], IE(np.linspace(0, IE.L, 22), .02), [(74.02, 37.60), (74.30, 37.15), (74.64, 37.22), (74.96, 37.60)], BACK.back()(np.linspace(0, BACK.L - .4, 14), .01), [(80.60, 39.00), (81.24, 38.85)]]); beds(b, up, low); pool(b, low, LOW, lambda x, y: np.interp(far(x, y, front), [0, .3, .6, 1.0, 1.7], [170, 150, 118, 92, 66]), .46, 1.2)
    # ---- film from the crest over the edge of the slabs. u: metres along the lip
    m = 17; u = np.linspace(.03, LIP.L - .01, m); h = lambda q, z: np.c_[q, np.full(len(q), z)]; b.grid(np.stack([h(LIP(u, .014), LIPZ - .034), h(LIP(u), LIPZ + .006), h(CREST(u / LIP.L * CREST.L, -.02), HIGH + .003)], 1), "water_pool", uv=np.dstack([np.repeat(u[:, None], 3, 1), np.tile([0, .04, .46], (m, 1))]), tint=np.tile([124, 112, 60], m), lod=MID); b.grid(np.stack([h(LIP(u, .017), LIPZ - .034), h(LIP(u, .003), LIPZ + .009), h(CREST(u / LIP.L * CREST.L, -.02), HIGH + .006)], 1), "water_fall", uv=np.dstack([np.repeat(u[:, None] * 1.8, 3, 1), np.tile([0, .03, .30], (m, 1))]), tint=np.tile([96, 86, 40], m), lod=FINE, seed=140)
    cut = [.10, 1.02, 1.98, 2.93, 3.72, 4.50, 5.30, 6.03, LIP.L - .05]; levels = ((.150, .24, LOW + .004), (.100, .11, 9.66), (.040, .02, LIPZ - .055), (.015, 0, LIPZ - .024))       # out from the lip, narrower by, height
    for i, (c0, c1) in enumerate(zip(cut[:-1], cut[1:])):
        c, w = (c0 + c1) / 2, rng.uniform(.013, .026, 2); e = np.array([c0 + .010, c0 + .010 + w[0], c0 + .02 + 2.4 * w[0], c, c1 - .02 - 2.4 * w[1], c1 - .010 - w[1], c1 - .010]); f = rng.uniform(.86, 1.12, 7); T = np.array([(50, 128, 58, 66, 58, 128, 50), (59, 142, 76, 88, 76, 142, 59), (60, 128, 88, 98, 88, 128, 60), (50, 108, 84, 90, 84, 108, 50)]) * f + np.array([0, 0, 1, 1, 1, 0, 0]) * np.interp(i, [0, 4, 7], [14, 18, 30])
        b.grid(np.stack([h(LIP(e + (c - e) * k, o), z) for o, k, z in levels], 1), "water_fall", uv=np.dstack([np.repeat(e[:, None], 4, 1) * 1.8, np.tile([z * .8 for *_, z in levels], (7, 1))]), tint=np.clip(T.T, 0, 255).ravel(), lod=FINE, seed=5 + 13 * i)
        # from afar falling water is drawn as opaque white paint: only its brightest threads, and along the foot a line of foam
        for s, v, l in (*((s, v, (1,)) for s, v in ((c0 + .035, .055), (c + rng.uniform(-.15, .15), .035), (c1 - .035, .055))), *(((c1, .26, FAR),) if i % 2 == 0 else ())): p, q = (LIP(np.array([s - v / 2, s + v / 2]) * (1 - k) + c * k, o) for k, o in ((.2 if l == (1,) else 0, .15), (0, .02))); b.quad((*p[0], LOW), (*p[1], LOW), (*q[1], LIPZ - .02), (*q[0], LIPZ - .02), "water_fall", tint=112, lod=l)
    w = LIP.knots(.03); b.grid(np.stack([h(LIP(w, o), LOW + .006) for o in (.22, .09)], 1), "water_fall", tint=104, lod=(1,))
    # ---- foam where it lands, and a little spray above it
    w = np.linspace(.02, LIP.L, m); f = rng.uniform(.84, 1.10, (m, 5)); f[0], f[-1] = f[0] * .8, f[-1] * .8; b.grid(np.stack([h(LIP(w, o), LOW + .008) for o in (.62, .36, .20, .08, -.06)], 1), "water_pool", tint=np.clip(np.array([104, 178, 240, 232, 150]) * f, 0, 255).ravel(), lod=FINE)
    b.grid(np.stack([h(LIP(w, o), LOW + z) for o, z in ((.18, .004), (.14, .085))], 1), "water_fall", uv=np.dstack([np.repeat(w[:, None] * 2.6, 2, 1), np.tile([0, .12], (m, 1))]), tint=np.clip(np.array([130, 60]) * f[:, :2], 0, 255).ravel(), lod=FINE, seed=77)


# ---------------------------------------------------------------------------------------------- terrace
NS = ((76.26, 76.56), (78.53, 78.84), (80.68, 80.98)); EW = ((34.58, 34.89), (36.19, 36.50))        # bands of pale pavers
WEST = LineString([*UN.back()(np.linspace(UN.back().near((79.55, 38.10)), UN.L, 16)), *STEPS[0][::-1], *_WW.back()(np.linspace(.05, 2.4, 9), .16)])      # visible edge of the terrace in the west: fountain, first step, wall
WEST_M = Line([(79.62, 37.90), (79.98, 37.78), (80.38, 37.56), (80.72, 37.29), (81.03, 37.08), (81.34, 36.92), (81.60, 36.64), (81.75, 36.28), (81.86, 35.88), (82.01, 35.12), (82.16, 34.30)], .0004)      # middle of the pale band along it


def terrace(b):
    """Bands of pale engraved pavers, panels of small pavers with a frame of larger ones laid in rows, a pale band round the edge. Every paver is a piece of its own."""
    rng = np.random.default_rng(78); T = terrace_outline(); inside = T.buffer(-.004); arc = Polygon(np.vstack([ARC_O(np.linspace(0, ARC_O.L, 12)), ARC_I.back()(np.linspace(0, ARC_I.L, 12))])).buffer(0); west = WEST.buffer(.30, cap_style="flat").intersection(T); edge = unary_union([arc, west])
    floor(b, T, lambda x, y: plaza(x, y) - .007, *DARK, step=9)                                                                 # what shows in the joints
    def paver(g, turn=0.0, text=True, mix=PALE):
        for q in pieces(g.intersection(inside)):
            if q.area < .004: continue
            r = ring_of(q); i, t = pick(mix, rng); b.poly(np.c_[r, plaza(*r.T)], mix[i][0], uv=r - r.mean(0) + np.array([.62, .30]) + np.array([(1.2192, 1.2192), (1.5, 1.5)][i == 2]) * rng.integers(0, 20, 2), tint=int(t), lod=FINE)
            if text and q.area > .07: (letters if text is True else flower)(np.array(q.centroid.coords[0]), np.radians(turn), [.366, .357, .270][i] * (1 + (t / 128 - 1) * .2))
    def letters(m, a, y):
        """The text cut into a paver, three to five lines: illegible in the photographs, drawn as rows of broken grooves (the pattern of a tooled concrete as bright as the paver). a: direction of the lines."""
        d, n, k, w = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]), int(rng.integers(3, 6)), rng.uniform(.07, .115); c = np.array([(-w, 0), (w, 0), (w, k * .031), (-w, k * .031)]); P = m + c[:, :1] * d + (c[:, 1:] - k * .0155) * n
        b.poly(np.c_[P, plaza(*P.T) + .0015], "concrete_scored", uv=c[:, ::-1] + rng.integers(1, 900, 2) * (.031, .02), tint=int(np.clip(128 + (y / .297 - 1) * 640 - 40, 0, 255)), lod=FINE)
    def flower(m, a, y):
        """Some pavers of the arc carry the drawing of a plant."""
        for t, l in ((90, .10), (62, .085), (118, .085), (38, .06), (142, .06), (-90, .045)): t = np.radians(t) + a; d = np.array([np.cos(t), np.sin(t)]); n = np.array([-d[1], d[0]]) * .006; P = m - (0, 0) + np.array([d * .008 - n, d * l, d * .008 + n]); b.poly(np.c_[P, plaza(*P.T) + .0015], "road_concrete", tint=0, lod=FINE)
    free = edge.buffer(.003); bands = [rect(74.0, a, 82.4, c) for a, c in EW]
    for y0, y1 in EW:
        for x in np.arange(82.10, 74.4, -.3088):
            plate_ = y0 > 36 and 78.35 < x - .15 < 78.99; paver(rect(x - .306, y0 + .002, x - .003, y1 - .002).difference(free), 90 if y0 < 36 else 0, not plate_, (("step_granite_dark", 1, 60, 10),) if plate_ else PALE)
    for k, (x0, x1) in enumerate(NS):
        for a, c in ((32.62, 34.58), (34.89, 36.19), (36.50, (37.72, 38.3, 37.7)[k])):
            if a < 34 and k != 2: continue
            n = round((c - a) / .308); d = (c - a) / n; bands.append(rect(x0, a, x1, c)); [paver(rect(x0 + .002, a + i * d + .003, x1 - .002, a + (i + 1) * d - .002).difference(free)) for i in range(n)]
    for x in (77.60, 78.16): paver(rect(x + .003, 34.28, x + .557, 34.577), text=False)
    for g, ln in ((arc, Line((ARC_O(np.linspace(0, ARC_O.L, 30)) + ARC_I(np.linspace(0, ARC_I.L, 30))) / 2)), (west, WEST_M)):
        n = int(ln.L // .36)
        for i in range(n): s0, s1 = ln.L * i / n + .003, ln.L * (i + 1) / n - .003; s0, s1 = s0 - (.5 if i == 0 else 0), s1 + (.5 if i == n - 1 else 0); p = ln(s1) - ln(s0); f = lambda s, o: ln(np.clip(s, 0, ln.L), o) + unit_(p) * (s - np.clip(s, 0, ln.L)); paver(Polygon([f(s0, .42), f(s1, .42), f(s1, -.42), f(s0, -.42)]).buffer(0).intersection(g), float(np.degrees(np.arctan2(p[1], p[0]))), "flower" if g is arc and i in (1, 5) else True)
    # ---- panels between the bands. bw, bh: large pavers along x and y; w0, w1, h0, h1: rows of them at the four sides
    rest = T.difference(unary_union([*bands, free, rect(77.4, 34.2, 78.72, 34.58)])); bw, bh = .22, .147; even = lambda a, c, d: np.linspace(a, c, max(1, round((c - a) / d)) + 1)
    for x0, x1, y0, y1, w0, w1, h0, h1 in ((78.72, 80.68, 32.5, 34.58, 0, 1, 0, 1), (80.98, 82.6, 32.5, 34.58, 1, 0, 0, 1), *[(x0, x1, y0, y1, w0, w1, 1, h1) for y0, y1, h1 in ((34.89, 36.19, 1), (36.50, 38.6, 0)) for x0, x1, w0, w1 in ((74.2, 76.26, 0, 1), (76.56, 78.53, 1, 1), (78.84, 80.68, 1, 1), (80.98, 82.6, 1, 0))]):
        g = rest.intersection(rect(x0, y0, x1, y1)).intersection(inside); a, c = y0 + bh * h0, y1 - bh * h1; Y = even(a, c, bh) if h0 and h1 else np.arange(a, c + bh, bh) if h0 else np.arange(c, a - bh, -bh)[::-1]; X = even(x0, x1, bw)
        L = [(p, y, q, y + bh) for y, f in ((y0, h0), (y1 - bh, h1)) if f for p, q in zip(X[:-1], X[1:])] + [(x, p, x + bw, q) for x in ([x0, x0 + bw] if w0 else []) + ([x1 - 2 * bw, x1 - bw] if w1 else []) for p, q in zip(Y[:-1], Y[1:])]
        p, q, S = x0 + 2 * bw * w0, x1 - 2 * bw * w1, []; X, Y = even(p, q, .20), even(a, c, .105); d = X[1] - X[0]
        for i, (e, f) in enumerate(zip(Y[:-1], Y[1:])): S += [(max(x, p), e, min(x + d, q), f) for x in (X[:-1] if i % 2 == 0 else X - d / 2)]
        pave(b, L, g, plaza, rng, FRAME); pave(b, S, g, plaza, rng, FIELD, gap=.0035)
    pale = unary_union([*bands, edge]).intersection(T).simplify(.03); [floor(b, q, plaza, "cast_stone_rose", 70, step=9, lod=(1,)) for q in pieces(pale)]; [floor(b, q, plaza, "paver_brick", 60, step=9, lod=(1,)) for q in pieces(T.simplify(.03).difference(pale))]; floor(b, T.simplify(.2), plaza, "paver_brick", 200, step=9, lod=FAR)
    r = ring_of(T.simplify(.03)); b.collide(np.c_[r, plaza(*r.T)], earcut2([r]))


# ---------------------------------------------------------------------------------------------- walks, steps
def walks(b):
    """Washed concrete in two mixtures between dark expansion joints; round bed; four steps up to the terrace."""
    T = terrace_outline(); steps = Polygon([*STEPS[0], STEPS[1][-1], STEPS[2][-1], *Line(STEPS[3])(np.linspace(0, Line(STEPS[3]).L, 9), -.03)[::-1], STEPS[2][0], STEPS[1][0]]).buffer(0)
    G = G_PAVED.difference(unary_union([T, G_FOUNT.buffer(-.05), steps, Polygon([STAIR[0][0], STAIR[0][1], (72.6, 45.2), (68.8, 45.3), (68.8, 43.5), (71.2, 43.4)]), G_BED])); G = max(pieces(G), key=lambda g: g.area)
    J1 = [(78.27, 41.22), (78.75, 41.75), (79.0, 42.2), (79.3, 42.7), (79.52, 43.32)]; ring = circle(1.70); J3 = [(75.24, 39.80), (75.18, 40.35), (74.62, 41.38)]; J7 = [(74.20, 43.17), (73.6, 43.30), (72.9, 43.36)]; J8 = [(74.24, 39.66), (73.4, 39.72), (72.3, 39.62), (71.3, 39.44), (70.6, 39.34)]
    J5 = [(81.55, 38.86), (81.9, 38.98), (82.1, 39.0), (81.5, 39.6), (81.6, 40.3), (82.0, 40.8), (83.0, 41.0), (83.9, 41.2), (84.15, 41.6)]; J6 = [(84.9, 38.70), (85.0, 39.2), (86.3, 39.5), (87.0, 40.2), (87.5, 41.2), (87.6, 41.6)]
    # grey: the ring round the bed, the foot of the stair, the middle of the south-west; tan: all the rest
    foot = Polygon([*J7, (72.6, 43.5), (71.2, 42.8), (70.4, 41.2), *J8[::-1], (74.8, 39.6), *J3]).buffer(0); sw = Polygon([*J1, (79.4, 43.6), (82.7, 42.2), (82.7, 41.5), (84.2, 41.6), *J5[::-1][1:], (81.55, 39.4), (81.0, 40.3), (79.9, 41.1)]).buffer(0); grey = unary_union([Polygon(ring[:-1]), foot, sw])
    for l, step, tol in ((FINE, 2.0, .010), ((1,), 3.0, .04)):
        g = G.simplify(tol); h = grey if l == FINE else grey.simplify(.05)
        for q_, (m, t, k, turn) in ((g.intersection(h), GREY), (g.difference(h), TAN)): [floor(b, q, walk, m, t, step, k, l, turn=turn) for q in pieces(q_) if q.area > .02]
    floor(b, G.simplify(.2), walk, "walk_concrete", 255, 3.5, 1, FAR)
    for P in (J1, J3, J7, J8, J5, J6, ring): [ribbon(b, np.array(q.coords), .013, walk, *DARK, tol=.02) for q in lines_in(LineString(P), G)]
    for q in pieces(G.simplify(.05).intersection(rect(70, 30, 92, 47))):
        for x in np.arange(70, 92, 2.4):
            for r in pieces(q.intersection(rect(x, 30, x + 2.4, 47))): v = ring_of(r); b.collide(np.c_[v, walk(*v.T)], earcut2([v]))
    k = KERB; face(b, k, on(lambda x, y: walk(x, y) - .30, k), on(walk, k), "step_concrete", 90, MID)                        # south edge of the slab
    # ---- round bed: a granite kerb a finger high; the bed itself is ground
    n = 20; a = np.linspace(0, 2 * np.pi, n + 1); o, i = [np.c_[BED[0] + r * np.cos(a), BED[1] + r * np.sin(a)] for r in (BR + .01, BR - .115)]; z = walk(*o.T); K = np.stack([np.c_[o, z - .02], np.c_[o, z + .018], np.c_[i, z + .018], np.c_[i, z - .10]], 1); b.grid(K, "road_concrete", sharp_v=[1, 2], tint=60, lod=FINE); b.grid(K[:, 1:3], "road_concrete", tint=60, lod=(1,))
    # ---- four steps from the walk up to the terrace: bluestone treads on stone risers
    z = [9.43, 9.255, 9.085, 8.915, 8.745]; L = [Line(q) for q in STEPS]; rng = np.random.default_rng(4); s = np.linspace(0, 1, 5)
    for i, ln in enumerate(L):
        q = ln(s * ln.L); zi = plaza(*q.T) if i == 0 else np.full(5, z[i]); face_ = np.stack([np.c_[ln(s * ln.L, -.022), np.full(5, z[i + 1] - .02)], np.c_[ln(s * ln.L, -.022), zi - .05]], 1); b.grid(face_, "stucco_taupe", tint=60, lod=MID)
        if i: plate(b, np.vstack([q, L[i - 1](s * L[i - 1].L, -.03)[::-1]]), z[i], .05, rng, sides=range(4))
        else: face(b, ln, lambda v, ln=ln: plaza(*ln(v).T) - .05, lambda v, ln=ln: plaza(*ln(v).T), BLUE[0][0], 40, MID, .02)      # the uppermost step is the edge of the terrace
    q0, q1 = L[0](np.array([0, L[0].L])), L[3](np.array([0, L[3].L])); b.quad((*q1[0], 8.70), (*q1[1], 8.70), (*q0[1], 9.43), (*q0[0], 9.43), FARBLUE[0], tint=FARBLUE[1], lod=FAR); g = L[3](np.array([0, L[3].L]), .30); b.collide_quad((*g[0], 8.745), (*g[1], 8.745), (*q0[1], 9.43), (*q0[0], 9.43))
    b.handrail([(81.42, 37.38, 9.40), (81.66, 37.86, 9.12), (81.86, 38.55, 8.75)], h=.90, r=.024, mat=RAIL, posts=[.02, 1.35], end=.10, n=(6, 4, 4))


def lines_in(line, g): q = line.intersection(g); return [v for v in getattr(q, "geoms", [q]) if v.geom_type == "LineString" and v.length > .15]


def stair(b):
    """Ten steps that wind up between two walls to the landing before the garden door of the house."""
    rng = np.random.default_rng(10); Z = 8.90 + .184 * np.arange(11); A = [np.array(p) for p in STAIR] + [np.array([(68.88, 43.767), (68.88, 44.967)])]; ccw = lambda q: q if np.cross(np.subtract(q[1][:2], q[0][:2]), np.subtract(q[2][:2], q[1][:2])) > 0 else q[::-1]
    for i in range(10):
        (a, c), (a1, c1) = A[i], A[i + 1]; z0, z1 = Z[i] if i else 8.80, Z[i + 1]; d = unit_(c - a); a, c, a1, c1 = a - d * .16, c + d * .16, a1 - d * .16, c1 + d * .16; n = np.array([d[1], -d[0]]); n = n if n @ ((a1 + c1) / 2 - (a + c) / 2) < 0 else -n; f = n * .022
        P, Q = (a, c) if np.cross(c - a, n) < 0 else (c, a); P1, Q1 = (a1, c1) if P is a else (c1, a1)                                              # P to Q: from left to right as one climbs
        b.quad((*P, z0), (*Q, z0), (*Q, z1 - .05), (*P, z1 - .05), "stucco_taupe", tint=60, lod=MID); plate(b, [P + f, Q + f, Q1, P1], z1, .05, rng, sides=[0])
    for i, k in ((0, 3), (3, 6), (6, 10)): (a, c), (a1, c1) = A[i], A[k]; z0, z1 = Z[i], Z[k]; q = ccw([(*c, z0), (*a, z0), (*a1, z1), (*c1, z1)]); b.collide_quad(*q); b.poly(q, FARBLUE[0], tint=FARBLUE[1], lod=FAR)
    a, c = A[0]; g = 2 * a - A[1][0], 2 * c - A[1][1]; b.collide_quad(*ccw([(*c, 8.90), (*a, 8.90), (*g[0], 8.89), (*g[1], 8.89)]))
    r = SO.moved(.27 if np.hypot(*(SO(2.0, .27) - np.array([71.0, 44.0]))) < np.hypot(*(SO(2.0) - np.array([71.0, 44.0]))) else -.27); s = np.linspace(.10, r.near((69.0, 44.88)), 7); q = r(s); h = np.interp(q[:, 0], [a_[1][0] for a_ in A[::-1]], Z[::-1]); h = np.maximum(h, 8.90)
    b.handrail(np.c_[q, h + .02], h=.88, r=.021, mat=RAIL, posts=[.03, 1.45, 2.9, 4.2], end=.16, n=(6, 4, 4))


# ---------------------------------------------------------------------------------------------- walls
def walls(b):
    rng = np.random.default_rng(34); pt = 132
    # ---- plastered walls with a rough coping beside the ramp and before the landing
    ptop = [(0, 10.49), (8.6, 11.23)]; wall(b, PLASTER, .17, ptop, rng, right="plaster", left="plaster", lo=[(0, 9.36), (5.2, 9.36), (5.4, 9.85), (8.6, 9.85)], lo_left=[(0, 9.60), (8.6, 10.20)], ends=("plaster", None), capsize=(.34, .60)); top = lambda s: np.interp(s, *np.array(ptop).T) - .118
    for x in (74.6, 71.6): b.quad((x + .006, 34.5745, 9.2), (x - .006, 34.5745, 9.2), (x - .006, 34.5745, float(top(77.57 - x)) - .01), (x + .006, 34.5745, float(top(77.57 - x)) - .01), "road_concrete", tint=0, lod=FINE)
    tz = [(0, 11.24), (.17, 11.24), (1.27, 11.34), (3.27, 11.43), (3.8, 11.53), (6.8, 11.66), (7.5, 11.70), (8.8, 11.67), (9.39, 11.58)]; wall(b, EASTW, .16, tz, rng, right="plaster", left="plaster", lo=[(0, 9.9), (9.4, 9.9)], lo_left=[(0, 10.2), (6, 10.7), (9.4, 10.7)], ends=("plaster", None), shadow=False, capsize=(.5, .95))
    for y in (36.6, 38.6): b.box(68.63, 68.66, y - .10, y + .10, 10.96, 11.04, "bronze_dark", skip="R", lod=FINE, bevel=0); b.mark("light", 68.55, y, 10.98, d=(-1, 0, -.5), light="wall")
    # ---- ledge stone: bed wall, both walls of the stair, seat wall round the round bed
    e = SW.near((71.53, 42.80)); zt = [(0, 9.98), (8.75, 9.98), (9.1, 10.14), (9.6, 10.52), (10.4, 11.06), (11.2, 11.44), (11.7, 11.58)]
    face_up = lambda s: np.where(np.asarray(s) < e, walk(*np.moveaxis(SW(s, 0), -1, 0)), np.interp(s, [e, SW.L], [8.9, 10.70])); wall(b, SW, .165, zt, rng, **sides(SW, (73.0, 40.0), ("rubble", face_up, 1.75), ("low", 9.90, 2.0)), cut=.15, capsize=(.55, .95))
    climb = [*(SO.near(q[1]) for q in STAIR), SO.near((68.88, 45.1))]; wall(b, SO, .165, [(0, 10.05), (.3, 10.24), (1.4, 10.65), (2.2, 10.71), (3.0, 10.99), (3.3, 11.12), (4.2, 11.44), (4.7, 11.64), (6.4, 11.66), (SO.L, 11.76)], rng, **sides(SO, (71.0, 44.0), ("rubble", lambda s: np.interp(s, climb, 8.80 + .184 * np.arange(11)), 1.9), ("plaster", 8.55, 1.9)), ends=("rubble", None), capsize=(.6, 1.0))
    wall(b, RB, .20, 9.285, rng, **sides(RB, BED, ("rubble", on(lambda x, y: walk(x, y) - .02, RB), 1.35), ("rubble", 8.60, 2.3)), ends=("rubble", "rubble"), th=.07, over=.045, capsize=(.5, .8), flat=True)
    # ---- west: wall of the terrace and its end beside the steps, the block with the stone seat, the low walls along the west walk
    wall(b, WW, .16, [(0, 10.30), (WC, 10.30), (WW.L, 10.24)], rng, **sides(WW, (80.0, 34.0), ("rubble", lambda s: np.where(np.asarray(s) < WC, on(lambda x, y: plaza(np.minimum(x, 82), y), WW)(s), np.interp(s, [WC, WC + .55, WC + .57, WC + 1.27, WC + 1.29, WW.L], [9.40, 9.24, 9.07, 9.06, 8.89, 8.72])), 1.65), ("plaster", 9.74, 1.65)), cut=.15, capsize=(.55, .90))
    leg = [(82.66, 38.555), (84.87, 38.555), (84.87, 37.28)]; wall(b, leg, .19, 10.23, rng, **sides(Line(leg), (84.0, 37.5), ("low", 9.74, 2.3), ("rubble", [(0, 8.68), (2.2, 8.48), (3.5, 8.45)], 1.8)), ends=("rubble", "rubble"), flat=True, th=.08, over=.045, capsize=(.5, .8))
    c = CURVE.L; wall(b, CW, .19, [(0, 8.95), (3.5, 8.90), (c, 8.86), (c + 7.2, 8.90), (CW.L, 9.22)], rng, **sides(CW, (87.0, 40.0), ("rubble", lambda s: np.where(np.asarray(s) < c, on(walk, CW)(np.minimum(s, c)), np.interp(s, [c, c + 7.3, c + 7.6, CW.L], [7.98, 7.95, 8.35, 8.75])), 2.1), ("low", [(0, 8.95), (3.5, 8.84), (c, 8.80), (c + 2, 8.66), (c + 5.2, 8.62), (c + 7.2, 8.80), (CW.L, 9.10)], 2.4)), flat=True, th=.07, capsize=(.7, 1.1))
    straight = [(82.72, 41.65), (90.95, 41.65)]; wall(b, straight, .22, [(0, 8.93), (8.23, 8.90)], rng, **sides(Line(straight), (87.0, 40.0), ("rubble", [(0, 8.66), (4, 8.44), (8.23, 7.98)], 2.1), ("low", [(0, 8.74), (2.3, 8.70), (4.3, 8.60), (6.3, 8.42), (8.23, 8.05)], 2.5)), ends=("rubble", "rubble"), flat=True, th=.07, capsize=(.7, 1.1))
    # ---- stone seat: two sawn slabs on ledge stone before the south side of the block
    x0, x1, y0, y1, z = 82.92, 84.80, 38.745, 39.20, 9.05; xm = (x0 + x1) / 2; [plate(b, [(p, y0), (q, y0), (q, y1 + .03), (p, y1 + .03)], z, .06, rng, sides=d, lod=MID) for p, q, d in ((x0 - .02, xm - .003, (2, 3)), (xm + .003, x1 + .02, (1, 2)))]; b.box(x0, x1, y0, y1, z - .5, z, FARBLUE[0], skip="FD", tint=190, lod=FAR)
    seat = Line([(x0, y1), (x1, y1)]); seat = seat if seat.normal(0)[1] > 0 else seat.back(); ends = [Line([(x0, y0), (x0, y1)]), Line([(x1, y1), (x1, y0)])]
    for q in (seat, *[v if (v.normal(0)[0] < 0) == (v.P[0][0] < 84) else v.back() for v in ends]): rubble(b, q, on(walk, q), z - .06, rng, size=1.35); face(b, q, 8.2, z - .06, FARSTONE, FAR_T, (1,))
    b.collide_box(x0, x1, y0, y1, 8.2, z); [b.mark("seat", x, 38.98, z, d=(0, 1, 0)) for x in (83.35, 83.95, 84.5)]
    for (x, y), d in zip([RB(s, -.02 if RB(2.0, -.3)[1] < RB(2.0)[1] else .02) for s in (2.0, 4.1, 6.0)], (1, 1, 1)): b.mark("seat", x, y, 9.285, d=(75.8 - x, 42.6 - y, 0))
    ln = WW.moved(-.175); s = ln.near((82.1, 35.3)); q = ln(np.array([s - .10, s + .10])); slot(b, *q, 9.98, (80.0, 34.4))


def side(line, inner, a, c):
    """Which side of a wall looks towards the point `inner` gets a, the other one c."""
    s = line.near(inner); return dict(right=a, left=c) if np.hypot(*(line(s, .1) - np.array(inner))) < np.hypot(*(line(s, -.1) - np.array(inner))) else dict(right=c, left=a)


def sides(line, inner, a, c):
    """Both sides of a wall, each as (what it is made of, ground before it, size of the stones): a looks towards the point `inner`, c is the other one."""
    r, l = (a, c) if side(line, inner, 1, 0)["right"] else (c, a); return dict(right=r[0], lo=r[1], left=l[0], lo_left=l[1], size=(r[2], l[2]))


def slot(b, p, q, z, to):
    """Dark opening of a small lamp in a wall that lights the paving."""
    n = np.array([(q - p)[1], -(q - p)[0]]); p, q = (p, q) if n @ (np.array(to) - p) > 0 else (q, p); n = unit_(np.array([(q - p)[1], -(q - p)[0]])); f = n * .012
    b.quad((*(p + f), z - .04), (*(q + f), z - .04), (*(q + f), z + .04), (*(p + f), z + .04), "bronze_dark", lod=FINE); m = (p + q) / 2 + n * .10; b.mark("light", *m, z - .02, d=(*n, -.5), light="wall")


# ---------------------------------------------------------------------------------------------- what stands in it
def furniture(b):
    """Seven teak benches, two parasols, the blue panel."""
    B = bench(); put = lambda x, y, to, z: b.put(B, x, y, z, rot=float(np.degrees(np.arctan2(to[1], to[0]))) + 90)
    for y in (35.30, 33.98): put(81.72, y, (-1, 0), float(plaza(81.7, y)))
    for x in (79.42, 80.80): put(x, 32.86, (0, 1), float(plaza(x, 32.9)))
    for x, y, to in ((81.35, 42.30, (-.30, -1)), (80.02, 42.86, (-.34, -1))): put(x, y, to, float(walk(x, y)) + .005)
    parasol(b, 81.78, 32.90, float(plaza(81.8, 32.9)), 11.10, 11.58, 1.06, "cloth_white", 150); parasol(b, 85.42, 38.85, float(walk(85.42, 38.85)), 10.13, 11.02, .84, "cloth_blue", 128, n=6, droop=.5, turn=30, pole="paint_black", cap=False)
    with b.at(82.42, 43.45, 9.0, rot=-68) as p:                            # blue panel with the rules of the garden (its text is not legible), no emblem
        p.box(-.25, .25, -.02, .02, .42, 1.17, "paint_navy", bevel=0, lod=MID); p.box(.25, .29, -.03, .03, -.4, 1.19, "metal_pewter", skip="D", bevel=0, lod=MID); p.box(-.29, -.25, -.03, .03, -.4, 1.19, "metal_pewter", skip="D", bevel=0, lod=MID)
        for z, w in ((1.06, .17), (1.02, .19), (.95, .20), (.92, .19), (.89, .20), (.86, .14), (.76, .18), (.73, .20)): p.quad((-w, -.0235, z), (w, -.0235, z), (w, -.0235, z + .013), (-w, -.0235, z + .013), "flags_mauve", uv=np.array([(-w, 0), (w, 0), (w, .013), (-w, .013)]) * 5 + z * 7, tint=255, lod=FINE)
        p.collide_box(-.29, .29, -.03, .03, 0, 1.2)


def remarks(b):
    for q in halves(): b.paving.append(np.round(b.campus(q), 2).tolist()); b.pit(q, 7.6, open=True)
    b.foot_ok(12, "photographs 012 to 016 and the plan of the garden: it is reached on foot only, by the ramp and the stair of the Winship Building and by the walk beside the clinic (winship_garden_terrain.json)")
    b.foot_ok(8, "a garden, no house: walls of ledge stone stand directly in the paving (photographs 012 to 016)")
    for t in ("the texts on the pale pavers, on many red ones and on the blue panel cannot be read in any photograph: they are drawn as rows of small strokes, and the red ones are left plain.",
              "the pale band along the west wall of the terrace is hidden by the benches in every photograph; the same for the paving under them.",
              "treads and risers of the curved stair are taken to be like those of the four west steps; only its walls and its rail are seen (photographs 012 and 013). Number and place of its steps come from the plan, their height from lidar.",
              "the west end of the garden (stone seat, low curving wall, straight wall) is seen in photographs 012 and 013 only, 2004 to 2006; that it still stands is known from the lidar of 2018. The wall between the west bed and the walk beside the clinic is known from the plan and from the step in the lidar; its height is that of the curving wall.",
              "the half-closed blue parasol stands between stone seat and curving wall: its direction is measured, its distance is guessed to half a metre; the blue panel stands behind the southern benches, distance guessed to 0.4 m.",
              "where the two colours of the washed concrete meet west of the fountain is taken from the plan; photograph 013 shows the joints, not the colours.",
              "the seventh bench, by the clinic wall, stands on the terrain and is listed for the props.",
              "small lamps in the walls: their dark openings are photographed (two in the east wall, one in the west wall), that they shine at night is assumed."): b.note(t)


def halves():
    """The paving without the round bed, cut in two so that each part is a simple outline: the bed keeps its ground."""
    g = G_PAVED.difference(Polygon(circle(BR - .05)[:-1])); return [ring_of(max(pieces(g.intersection(rect(*r))), key=lambda q: q.area)) for r in ((60, 30, BED[0], 50), (BED[0], 30, 95, 50))]


def build():
    b = Building("winship-garden", "Winship healing garden", osm=[], origin=(493.95, 236.94), angle=-177.6, floors=(9.4,)); b.services = None; b.thrift = "far"
    fountain(b); terrace(b); walks(b); stair(b); walls(b); furniture(b); remarks(b); return b.save(budget=(10000, 2500, 400), check="--check" in sys.argv)


if __name__ == "__main__": build()
