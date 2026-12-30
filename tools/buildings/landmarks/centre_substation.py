"""Electrical substation north of the North Decatur Building: a gravel yard behind high stucco walls with two transformers and three rows of bus bars.

x runs along the rows (13.0 degrees north of east), y across them, origin (585, 60), heights = NAVD88 - 280. The yard lies at 15.0 to 15.35.
MEASURED (raw lidar of 2018, 2 points per square foot at best, tubes fitted to 2 cm): both levels of bus bars (21.87 and 20.03) with their phases 2.13 m apart, where they begin and end, the steel under the
switches (20.32 and 18.50), circuit breaker, voltage transformers and cable ends, tank, radiators and conservator of both transformers, the frames west of them (beam at 6.65 m, arms at 6.95 m, rack at 1.9, 3.5 and 4.7 m), every length of wall with
its top and the raised piers between them, both piers of the gate. The spot of the laser makes thin things about 1 m too wide (a tube of 11 cm returns points over 1.2 m), so about 0.45 m was taken off every edge: walls of 1.6 m in the points are 0.55 m thick, as
both kinds of photographs show. The width of the tanks, 2.2 m, lies between the lidar (2.8 m) and the oblique photographs (1.8 m). OpenStreetMap agrees: 115 kV, both transformers, the line of the bars, two places where cables go underground.
SEEN (aerial photograph of 2025, which leans 0.326 m to the east per metre of height, two oblique photographs of June 2024, 20 cm per pixel): white tubes in groups of three, cream walls with pale tops, pale
tanks with dark radiators on the east side, dark trench covers, white box beside the control house; newer than the lidar: white cabinet beside
the breaker and pale box of 2.7 x 2.2 m, both sized by their solid shadows of 2025, two small cabinets that are only bright spots.
GUESSED: everything smaller than about 30 cm. Switches, insulators, breaker, transformers and cable ends have the shape that is usual for this voltage in Georgia; colours of insulators and cabinets, bushings,
leads, spikes against lightning (nothing thick is higher than 7 m) and the bars of the gate, of which only the gap between the piers is known. No lettering, no warning signs, nobody can walk in."""
import os, sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")]
import numpy as np
from kit import *
from kit.mesh import box_mesh
from _bridges import stand

b = Building("substation", None, osm=[], origin=(585.0, 60.0), angle=13.0, floors=(15.25,)); b.services = None; stand(b)
b.foot_ok(12, "a fenced yard of the power company: closed on purpose, no door"); b.foot_ok(8, "no house: walls and steel stand directly in gravel, lawn and beds"); b.foot_ok(7, "no house: posts, tubes and cabinets of a substation")

STEEL, TUBE, SHED, TANK, FIN, CAB, CONC, DARK, SLAB = "galvanized", "aluminium", "paint_bluegrey", "paint_white", "paint_grey", "metal_pewter", "concrete_smooth", "paint_charcoal", "concrete_mossy"
FACE, CAP, FT = "stucco_ivory", "concrete_smooth", 150
UP, LOW, SU, SL = 21.87, 20.03, 20.32, 18.50                              # middle of the upper and lower tubes, top of the steel under their switches
D = 2.134                                                                  # from phase to phase
VN, VM, VS = 15.59, -1.385, -12.66                                         # middle phase of the three rows
UB = -.406                                                                 # middle phase of the bar that joins them
YN, YS = 10.95, 3.17                                                       # and in that bar
WEST, EAST = -5.35, 4.45                                                   # middles of the switches in the rows
P3 = (-D, 0.0, D)
HALF = .95                                                                 # half the length of a switch along its bar
COARSE1, FAR2 = (1,), (2,)
SPIN = 3.0                                                                 # posts are turned by this much: the packer takes tall upright faces of one plane for the wall of a house (see centre_decatur_footbridge.py)


# ---------------------------------------------------------------------------------------------- pieces that are built once
def stack(h, r=.125, core=.06, k=4, n=6, taper=0.0, lod1=.17):
    """Insulator of porcelain: k sheds and a metal fitting at each end."""
    q = Part(); e = .07; s = (h - 2 * e) / k; t = lambda z: 1 - taper * z / h; pr = Profile(core * 1.25, 0).to(core * 1.25, e)
    for i in range(k): z = e + i * s; pr.to(r * t(z), z + .30 * s).to(core * t(z + s), z + s)
    pr.to(core * 1.25, h); q.revolve(pr, SHED, n=(n, 0, 0), lod=FINE, tol=(0, 0, 0), caps=False); w = lod1 / 2; q.box(-w, w, -w, w, 0, h, SHED, skip="TD", lod=COARSE1); return q


POST, ARREST, HV, LV, VTS, BRK, CAB_END = stack(1.32), stack(1.35, .14, .085, 5), stack(1.45, .18, .085, 5, 7, .4, .24), stack(.45, .08, .04, 2, 5, 0, .12), stack(1.35, .14, .07, 5), stack(1.45, .15, .075, 5, 6, .3, .2), stack(1.55, .16, .075, 5, 6, .25, .2)


def tube(a, c, r=.066, mid=.18):
    """Aluminium pipe between two points: round, square, and from very far away a bar thick enough not to flicker."""
    with b.at(tint=215): b.pipe([a, c], r, TUBE, n=(7, 0, 0), lod=FINE); b.bar([a, c], mid, mid, TUBE, lod=COARSE1)


def lead(*P, r=.017, sag=.0):
    """Bare cable, only drawn near by."""
    P = [np.asarray(p, float) for p in P]
    if sag and len(P) == 2: P = [P[0] + (P[1] - P[0]) * t - [0, 0, sag * 4 * t * (1 - t)] for t in (0, .25, .5, .75, 1)]
    b.pipe(P, r, TUBE, n=(3, 0, 0), caps=False, lod=FINE)


def post(x, y, z1, w=.2, far=0.0, base=True):
    """Square steel post on a concrete footing."""
    g = b.ground(x, y); h = w / 2
    with b.at(x, y, 0, rot=SPIN) as p:
        p.box(-h, h, -h, h, g, z1, STEEL, skip="TD", lod=MID)
        if far: p.box(-far / 2, far / 2, -far / 2, far / 2, g - .1, z1, STEEL, skip="TD", lod=FAR2)
        if base: p.box(-.3, .3, -.3, .3, g - .3, g + .12, CONC, skip="D", bevel=0, lod=FINE)


def beam(x0, x1, y0, y1, z0, z1, lod=MID, skip="", mat=STEEL): b.box(x0, x1, y0, y1, z0, z1, mat, skip=skip, bevel=0, lod=lod)
def low(p, *a, mat=STEEL, **kw): p.box(*a, mat, bevel=0, **kw)
def sbox(*a): b.shadow(*box_mesh(*a, bottom=False))
def leg(p, x, y, z0, z1, r=.13): a = np.radians([20, 140, 260]); P = np.array([(x + r * np.cos(t), y + r * np.sin(t), z) for z in (z0, z1) for t in a]); p.shadow(P, [q for i in range(3) for q in ((i, (i + 1) % 3, 3 + (i + 1) % 3), (i, 3 + (i + 1) % 3, 3 + i))])      # shadow of a post, three sides are enough


# ---------------------------------------------------------------------------------------------- switches on their steel tables
def phase(p, S, live):
    """One pole of a disconnect switch, x along the bar: channel, two insulators at the hinge, one at the jaw, the blade between them."""
    low(p, -HALF, HALF, -.09, .09, S - .14, S, lod=MID, skip="D")
    for x in (-.78, -.34, .78): p.put(POST, x, 0, S)
    t = S + 1.32; low(p, -HALF, -.24, -.09, .09, t, t + .10, mat=TUBE, lod=FINE); low(p, -.44, -.24, -.06, .06, t + .10, live + .07, mat=TUBE, lod=FINE); low(p, .64, HALF, -.09, .09, t, t + .10, mat=TUBE, lod=FINE); low(p, .68, .86, -.10, .10, t + .10, live + .06, mat=TUBE, lod=FINE)
    p.pipe([(-.34, 0, live), (.8, 0, live)], .036, TUBE, n=(6, 0, 0), lod=FINE); p.bar([(-HALF, 0, live - .05), (HALF, 0, live - .05)], .13, .13, TUBE, lod=COARSE1)


def table(x, y, S, live, along=0.0):
    """Three poles side by side on a steel table with four legs. along = 0: the bar runs along x, 90: along y."""
    a = np.radians(along); at = lambda u, v: (x + u * np.cos(a) - v * np.sin(a), y + u * np.sin(a) + v * np.cos(a)); L, q = D + .28, D - .2
    with b.at(x, y, 0, rot=along) as p:
        for v in P3:
            with p.at(0, v): phase(p, S, live)
        for u in (-.62, .62): low(p, u - .1, u + .1, -L, L, S - .40, S - .14, lod=MID)
        for v in (-q, q): low(p, -.52, .52, v - .06, v + .06, S - .36, S - .2, skip="LR", lod=FINE)
        g = b.ground(*at(.62, -q)); p.pipe([(.84, -q, g + 1.2), (.84, -q, S - .1), (.84, D, S - .1)], .025, STEEL, n=(5, 0, 0), lod=FINE); low(p, .76, .98, -q - .16, -q + .16, g + 1.0, g + 1.45, mat=CAB, lod=FINE)      # rod and handle that move the blades
        low(p, -HALF, HALF, -L, L, S - .42, S, lod=FAR2, skip="D"); p.shadow(*box_mesh(-.85, .85, -L, L, S - .4, S, bottom=False)); leg(p, 0, -q, 15, S - .3); leg(p, 0, q, 15, S - .3)
    for u in (-.62, .62):
        for v in (-q, q): post(*at(u, v), S - .40, far=.3 if u < 0 else 0)


for v in (VN, VM, VS): table(WEST, v, SU, UP); table(EAST, v, SU, UP)
for v in (YN, YS): table(UB, v, SL, LOW, 90)


# ---------------------------------------------------------------------------------------------- stands with one insulator under every tube
def rest(x, y, S, across="y", legs=1.9, w=.2):
    """Two posts, a beam and three insulators; across: the direction of the beam."""
    d = np.array([0, 1.]) if across == "y" else np.array([1., 0]); p0, p1 = np.array([x, y]) - d * (D + .3), np.array([x, y]) + d * (D + .3); h = np.array([1 - d[0], 1 - d[1]]) * w / 2
    beam(*sorted((p0[0] - h[0], p1[0] + h[0])), *sorted((p0[1] - h[1], p1[1] + h[1])), S - .24, S)
    for s in (-legs, legs): post(*(np.array([x, y]) + d * s), S - .24, w)
    for s in P3: q = np.array([x, y]) + d * s; b.put(POST, *q, S); beam(q[0] - .07, q[0] + .07, q[1] - .07, q[1] + .07, S + 1.30, S + 1.38, FINE, "", TUBE)


for v in (-5.72, -14.8): rest(UB, v, LOW - 1.39, "x")
rest(-12.2, VS, UP - 1.39, "y", 1.2)                                  # its feet: dark dots in the photograph, 2.3 m apart
for v in (VN, VS):                                                        # east ends: ends of the cables on a lower stand, then a stand under the tubes
    for x, S, top in ((7.85, 20.15, CAB_END), (8.9, UP - 1.39, POST)):
        beam(x - .1, x + .1, v - D - .28, v + D + .28, S - .26, S)
        for s in (-D + .3, D - .3): post(x, v + s, S - .26, far=.3)
        for s in P3: b.put(top, x, v + s, S); beam(x - .07, x + .07, v + s - .07, v + s + .07, S + (1.53 if top is CAB_END else 1.30), UP, FINE, "", TUBE)
    for s in P3: g = b.ground(7.85, v + s); b.pipe([(7.85, v + s, g - .2), (7.85, v + s, 20.0)], .065, DARK, n=(6, 0, 0), caps=False, lod=FINE)
    beam(7.7, 9.05, v - D - .28, v + D + .28, 19.95, 20.4, FAR2, "D"); sbox(7.75, 9.0, v - D - .28, v + D + .28, 20.0, 20.4)

# ---------------------------------------------------------------------------------------------- bus bars
for v, x0, x1 in ((VN, WEST - HALF, 9.15), (VM, WEST - HALF, EAST + HALF), (VS, -12.35, 9.15)):
    for s in P3:
        y = v + s; runs = [(WEST + HALF, EAST - HALF), (EAST + HALF, x1)] + ([(x0, WEST - HALF)])
        for a, c in runs:
            if c - a > .1: tube((a, y, UP), (c, y, UP))
        beam(x0, x1, y - .15, y + .15, UP - .1, UP + .1, FAR2, "LRD", TUBE)
        i = P3.index(s); x = UB + P3[2 - i]; tube((x, y, LOW), (x, y, UP), .04, mid=.12)      # drop to the lower bar
for s in P3:
    x = UB + s; tube((x, YN + HALF, LOW), (x, 18.35, LOW)); tube((x, -15.45, LOW), (x, YS - HALF, LOW)); beam(x - .15, x + .15, -15.45, 18.35, LOW - .1, LOW + .1, FAR2, "FBD", TUBE)


# ---------------------------------------------------------------------------------------------- circuit breaker: three tanks with two bushings each
def breaker(x, y):
    g = b.ground(x, y); tips = {}
    with b.at(x, y, g) as p:
        for u in (-1.35, 1.35):
            for v in (-.55, .55):
                with p.at(u, v, rot=SPIN): low(p, -.08, .08, -.08, .08, -.1, 1.62, skip="TD", lod=MID); low(p, -.25, .25, -.25, .25, -.3, .1, mat=CONC, skip="D", lod=FINE)
        for v in (-.55, .55): low(p, -1.5, 1.5, v - .08, v + .08, 1.62, 1.80, lod=MID)
        for u in (-1.0, 0, 1.0):
            p.pipe([(u, -1.0, 2.1), (u, 1.0, 2.1)], .29, TANK, n=(12, 6, 0), lod=MID); low(p, u - .33, u + .33, -.09, .09, 1.76, 2.44, lod=FINE)
            for s in (-1, 1):
                with p.at(u, s * .62, 2.28, tilt=(-s * 17, u * 19)): tips[u, s] = (p._M @ [0, 0, 1.78, 1])[:3]; p.revolve(Profile(.2, 0).to(.2, .3), TANK, n=(8, 0, 0), lod=FINE); p.put(BRK, 0, 0, .28); low(p, -.09, .09, -.09, .09, 1.71, 1.80, mat=TUBE, lod=FINE)
        low(p, -1.5, 1.5, -1.0, 1.0, 1.6, 2.4, mat=TANK, lod=FAR2, skip="D"); p.shadow(*box_mesh(-1.4, 1.4, -.9, .9, 1.7, 2.4, bottom=False)); p.collide_box(-1.5, 1.5, -.75, .75, -.1, 2.4)
    for (u, s), q in tips.items(): lead(q, (UB + u * D, YS + HALF if s < 0 else YN - HALF, LOW), sag=.12)


breaker(.05, 7.1)


# ---------------------------------------------------------------------------------------------- voltage transformers at both ends of the lower bar, cable ends in the east
def vt(x, y, top, s):
    g = b.ground(x, y); post(x, y, g + top - 2.05, .16)
    with b.at(x, y, g + top - 2.05) as p: low(p, -.3, .3, -.3, .3, 0, .07, lod=FINE); p.box(-.25, .25, -.25, .25, .07, .62, TANK, tint=100, bevel=.04, lod=FINE); low(p, -.27, .27, -.27, .27, 0, .62, mat=TANK, tint=100, lod=COARSE1); p.put(VTS, 0, 0, .62); low(p, -.06, .06, -.06, .06, 1.97, 2.08, mat=TUBE, lod=FINE); low(p, -.13, .13, .25 * s, .42 * s, .1, .5, mat=CAB, lod=FINE)
    lead((x, y, g + top), (x, y - s * .9, LOW - .1), (x, y - s * 1.3, LOW))


for y, top, s in ((19.6, 4.25, 1), (-16.75, 4.5, -1)):
    for k in P3: vt(UB + k, y, top, s)
    g = b.ground(.75, y); beam(UB - D, UB + D, y - .04 - s * .12, y + .04 - s * .12, g + top - 1.82, g + top - 1.72); post(.75, y - s * .12, g + top - 1.8, .1, base=False)      # tie between the posts, terminal box on it
    beam(.5, 1.0, *sorted((y - s * .17, y - s * .42)), g + .72, g + top - 2.92, MID, "", CAB)
for x, w in ((11.5, CAB_END), (12.2, ARREST)):                           # second set of cable ends, behind the north row
    g = b.ground(x, VN); beam(x - .1, x + .1, VN - D - .25, VN + D + .25, g + 2.58, g + 2.78)
    for s in (-D * .75, D * .75): post(x, VN + s, g + 2.58, .18)
    for s in P3: b.put(w, x, VN + s, g + 2.78); beam(x - .11, x + .11, VN + s - .11, VN + s + .11, g + 2.78 + (1.55 if w is CAB_END else 1.35), g + 4.42, FINE, "", TUBE)
for s in P3: g = b.ground(11.5, VN + s); tube((11.35, VN + s, g + 4.44), (12.35, VN + s, g + 4.44), .035, mid=.1); lead((9.15, VN + s, UP), (11.4, VN + s, g + 4.44), sag=.1); b.pipe([(11.5, VN + s, g - .2), (11.5, VN + s, g + 2.6)], .065, DARK, n=(6, 0, 0), caps=False, lod=FINE)


# ---------------------------------------------------------------------------------------------- transformers, with the arresters east and the frame for the cables west of them
def transformer(y):
    """Tank 2.2 x 4.5 m, radiators on its east side, conservator above them; in the west one frame with two posts and a rack that carries the cables down to a cabinet. North is the side that the photographs show."""
    x = -15.25; g = b.ground(x, y); W3 = (-1.25, 0, 1.3)
    with b.at(x, y, g) as p:
        for a in ((-2.35, 4.1, -3.3, -3.08), (-2.35, 4.1, 3.08, 3.3), (-2.35, -2.13, -3.08, 3.08), (3.88, 4.1, -3.08, 3.08)): low(p, *a, -.3, .26, mat=CONC, skip="D", lod=MID)      # kerb of the oil pit
        low(p, -1.45, 1.45, -2.65, 2.65, -.3, .2, mat=CONC, skip="D", lod=MID); [low(p, u - .12, u + .12, -2.25, 2.25, .2, .45, mat=DARK, skip="D", lod=FINE) for u in (-.75, .75)]
        p.box(-1.1, 1.1, -2.25, 2.25, .45, 3.9, TANK, tint=165, skip="", bevel=0, lod=FINE); low(p, -1.1, 1.1, -2.25, 2.25, .15, 4.05, mat=TANK, tint=165, skip="D", lod=(1, 2)); low(p, -1.2, 1.2, -2.35, 2.35, 3.9, 4.05, mat=TANK, tint=172, lod=FINE)
        for v in (-1.7, -.85, 0, .85, 1.7): low(p, -1.18, -1.1, v - .05, v + .05, .5, 3.9, mat=TANK, tint=160, skip="RTD", lod=FINE)
        for u in (-.7, 0, .7): low(p, u - .05, u + .05, 2.25, 2.33, .5, 3.9, mat=TANK, tint=160, skip="FTD", lod=FINE)
        for v in (-1.41, -.47, .47, 1.41):                                # radiators: six plates to a bank
            for k in range(6): low(p, 1.42, 2.9, v - .325 + k * .13 - .014, v - .325 + k * .13 + .014, .8, 3.7, mat=FIN, tint=100, skip="D", lod=FINE)
            low(p, 1.38, 2.9, v - .34, v + .34, .8, 3.7, mat=FIN, tint=50, skip="D", lod=COARSE1)
        low(p, 1.1, 2.9, -1.75, 1.75, .8, 3.7, mat=FIN, tint=50, skip="D", lod=FAR2)
        for z in (1.0, 3.5): p.pipe([(1.3, -1.75, z), (1.3, 1.75, z)], .08, TANK, n=(8, 0, 0), lod=FINE); [p.pipe([(1.08, v, z), (1.44, v, z)], .06, TANK, n=(6, 0, 0), caps=False, lod=FINE) for v in (-1.41, -.47, .47, 1.41)]
        for v in (-1.1, 0, 1.1): low(p, 2.92, 3.12, v - .45, v + .45, 1.1, 2.0, mat=FIN, tint=128, lod=FINE); p.quad((3.125, v - .43, 1.12), (3.125, v + .43, 1.12), (3.125, v + .43, 1.98), (3.125, v - .43, 1.98), "fan", uv=[(-1, -1), (1, -1), (1, 1), (-1, 1)], lod=FINE)
        p.pipe([(1.5, -1.6, 5.37), (1.5, 1.3, 5.37)], .34, TANK, n=(16, 7, 0), lod=MID); low(p, 1.18, 1.82, -1.6, 1.3, 5.05, 5.69, mat=TANK, skip="D", lod=FAR2)     # conservator
        for v in (-1.05, .75): low(p, .96, 1.1, v - .06, v + .06, 4.05, 4.98, mat=TANK, tint=160, skip="TD", lod=MID); low(p, .96, 1.86, v - .06, v + .06, 4.98, 5.07, mat=TANK, tint=160, lod=FINE)
        p.pipe([(1.2, .2, 5.25), (.7, .2, 5.1), (.7, .2, 4.05)], .055, TANK, n=(6, 0, 0), caps=False, lod=FINE)
        for v in (-1.5, 0, 1.5):                                          # high side
            with p.at(-.1, v, 4.02, tilt=(-np.sign(v) * 6, 0)): p.revolve(Profile(.25, 0).to(.25, .42).to(.19, .5), TANK, n=(10, 0, 0), lod=FINE); low(p, -.2, .2, -.2, .2, 0, .5, mat=TANK, skip="D", lod=COARSE1); p.put(HV, 0, 0, .48); low(p, -.09, .09, -.09, .09, 1.92, 2.02, mat=TUBE, lod=FINE)
        for v in W3:                                                      # low side: bushing, cable to the rack, up to the arm of the frame
            p.put(LV, -.82, v, 4.05); low(p, -.88, -.76, v - .06, v + .06, 4.46, 4.55, mat=TUBE, lod=FINE); p.pipe([(-.82, v, 4.5), (-1.3, v, 4.86), (-2.8, v, 4.74), (-4.3, v, 4.80)], .035, TUBE, n=(4, 0, 0), caps=False, lod=FINE); p.pipe([(-4.3, v, 6.21), (-4.3, v, 1.92)], .03, TUBE, n=(4, 0, 0), caps=False, lod=FINE); p.pipe([(-4.3, v + .4, 4.6), (-4.3, v + .4, 1.92)], .03, DARK, n=(4, 0, 0), caps=False, lod=FINE)
        low(p, -.95, -.15, -2.72, -2.33, .75, 2.55, mat=CAB, tint=150, lod=MID, skip="B"); low(p, .05, .95, -2.95, -2.33, 1.1, 3.2, mat=TANK, tint=150, lod=MID, skip="B"); p.pipe([(-.55, -2.5, 2.55), (-.55, -2.5, 4.3), (-.55, -1.6, 4.3)], .03, STEEL, n=(5, 0, 0), lod=FINE)
        p.collide_box(-1.3, 3.15, -2.95, 2.5, -.1, 4.0); p.shadow(*box_mesh(-1.15, 1.15, -2.3, 2.3, 0, 4.05, bottom=False)); p.shadow(*box_mesh(1.15, 2.9, -1.75, 1.75, .8, 3.7, bottom=False))
        # frame: beam at 6.65 m, three arms across it, rack 0.6 m further west at 1.9, 3.5 and 4.7 m
        low(p, -3.82, -3.58, -2.35, 2.15, 6.42, 6.66, lod=MID); p.shadow(*box_mesh(-3.8, -3.6, -2.35, 2.15, 6.4, 6.66, bottom=False)); [leg(p, -3.7, v, 0, 6.5) for v in (-2.15, 1.95)]
        for v in W3:
            low(p, -4.45, -3.05, v - .08, v + .08, 6.66, 6.92, lod=MID); [p.put(LV, u, v, 6.21, lod=FINE) for u in (-4.3, -3.2)]; p.pipe([(-4.42, v, 6.19), (-3.08, v, 6.19)], .04, TUBE, n=(6, 0, 0), lod=FINE); p.put(LV, -4.3, v, 4.05, lod=FINE)
        for z, v0, v1 in ((4.68, -2.2, 2.0), (3.52, -2.2, 2.0), (1.9, -2.35, 2.0)):
            low(p, -4.38, -4.22, v0, v1, z - .18, z, lod=MID); [low(p, -4.22, -3.7, v - .06, v + .06, z - .16, z - .02, skip="LR", lod=FINE) for v in (-2.15, 1.95)]
        for k in range(5): u = -4.14 + k * .17; p.pipe([(u, 1.7, 5.05), (u, 2.05, 5.35), (u, 2.4, 5.1), (u, 2.5, 1.9)], .04, DARK, n=(4, 0, 0), caps=False, lod=FINE)
        low(p, -4.2, -3.4, 1.66, 1.74, 4.95, 5.1, lod=FINE)
        low(p, -4.22, -3.34, 2.2, 3.72, -.1, 1.95, mat=CAB, tint=170, skip="D", lod=ALL); low(p, -4.28, -3.28, 2.14, 3.78, 1.95, 2.0, mat=CAB, tint=176, lod=FINE); low(p, -3.34, -3.325, 2.94, 2.97, .3, 1.85, mat=DARK, lod=FINE); p.collide_box(-4.22, -3.34, 2.2, 3.72, -.1, 1.95)
        low(p, -4.45, -3.05, -2.35, 2.15, 6.6, 6.92, lod=FAR2, skip="D"); low(p, -4.4, -4.2, -2.2, 2.0, 4.5, 4.75, lod=FAR2, skip="D")
        for v in (-2.15, 1.95): p.pipe([(-3.7, v, 6.6), (-3.7, v, 8.7)], .02, STEEL, n=(5, 0, 0), lod=FINE)
    for v in (-2.15, 1.95): post(x - 3.7, y + v, g + 6.42, .3, far=.3); b.collide_box(x - 3.85, x - 3.55, y + v - .15, y + v + .15, g, g + 6.4)
    # arresters between switch and transformer: one narrow beam at 4.04 m, a tie at 1.95 m
    X = -9.65; beam(X - .13, X + .13, y - 1.95, y + 1.95, g + 3.82, g + 4.04); beam(X - .06, X + .06, y - 1.3, y + 1.3, g + 1.8, g + 1.95, FINE); beam(X - .15, X + .15, y - 1.95, y + 1.95, g + 3.74, g + 4.04, FAR2, "D")
    for v in (-1.3, 1.3): post(X, y + v, g + 3.82, .2, .3)
    for s, v in zip(P3, (-1.65, 0, 1.65)):
        q = (X, y + v, g + 5.44); b.put(ARREST, X, y + v, g + 4.04); beam(X - .11, X + .11, y + v - .11, y + v + .11, g + 5.39, g + 5.49, FINE, "D", TUBE); tip = (x - .1, y + (v / 1.1) + np.sign(v) * .21, g + 6.03); start = np.array([WEST - HALF, y + s, UP]); m = start + (np.array(tip) - start) * .33; lead(start, tip, sag=.14); lead(q, (m[0], m[1], m[2] - .12))


transformer(VN); transformer(VM)

# ---------------------------------------------------------------------------------------------- things on the ground
def cabinet(x, y, w, d, h, mat=CAB, tint=150, rot=0.0, lod=MID):
    g = b.ground(x, y)
    with b.at(x, y, g, rot=rot) as p: low(p, -w / 2 - .12, w / 2 + .12, -d / 2 - .12, d / 2 + .12, -.3, .1, mat=CONC, skip="D", lod=FINE); low(p, -w / 2, w / 2, -d / 2, d / 2, .0, h, mat=mat, tint=tint, skip="D", lod=lod); low(p, -w / 2 - .04, w / 2 + .04, -d / 2 - .04, d / 2 + .04, h, h + .04, mat=mat, tint=tint, lod=FINE); low(p, -.012, .012, -d / 2 - .006, -d / 2, .15, h - .08, mat=DARK, skip="B", lod=FINE); p.collide_box(-w / 2, w / 2, -d / 2, d / 2, -.1, h)


# newer than the lidar: known only from their bright tops and from the solid shadows they throw north in the photograph of 2025 (0.9 m per metre of height, like the shadow of the transformers)
cabinet(4.8, 7.25, 1.7, .7, 2.05, TANK, 140); cabinet(7.2, -.65, 2.7, 2.2, 2.15, TANK, 118, 0, ALL); cabinet(10.0, -2.2, 1.0, 1.2, 1.1); cabinet(11.9, 7.1, .9, .6, 1.0, TANK, 140)
g = b.ground(7.2, -.65); b.box(8.55, 8.57, -1.25, -.25, g + .2, g + 1.95, DARK, skip="L", bevel=0, lod=MID)      # dark door in the east side, seen in June 2024
cabinet(*b.local((554.1, 75.95)), 2.4, 1.3, 2.3, TANK, 128, -5.0, ALL)


def covers(a, c, w=.55, mat=SLAB, tint=128, piece=1.6):
    """Covers of a cable trench, a little above the gravel and darker than it, as in all photographs."""
    a, c = np.asarray(a, float), np.asarray(c, float); L = np.hypot(*(c - a)); n = max(1, round(L / piece)); d = (c - a) / L; r = np.degrees(np.arctan2(d[1], d[0]))
    for k in range(n):
        m = a + d * L * (k + .5) / n; g = b.ground(*m)
        with b.at(*m, g, rot=r) as p: low(p, -L / n / 2 + .012, L / n / 2 - .012, -w / 2, w / 2, -.12, .05, mat=mat, tint=tint, skip="D", lod=FINE)
    o = np.array([-d[1], d[0]]) * w / 2; n = max(1, round(L / 2)); Q = [a + d * L * k / n for k in range(n + 1)]; Z = [max(b.ground(*(q + o * s)) for s in (-1, 0, 1)) + .06 for q in Q]      # follows the ground, which would swallow one long quad
    for k in range(n): b.quad((*(Q[k] - o), Z[k]), (*(Q[k + 1] - o), Z[k + 1]), (*(Q[k + 1] + o), Z[k + 1]), (*(Q[k] + o), Z[k]), mat, tint=tint, lod=COARSE1)


covers((-17.2, 1.95), (-17.2, 12.25)); covers((-16.9, 7.4), (-3.0, 7.4), .45)
for v in (VN, VS):
    for s in P3: covers((12.9, v + s - .4), (14.9, v + s - .4), .3, "concrete_walk", 80, 1.0)      # three pale dashes east of each row in the photograph of 2025
with b.at(-17.6, -16.8, b.ground(-17.6, -16.8)) as p: p.revolve(Profile(.5, -.1).to(.5, .06).to(0, .06), SLAB, n=(14, 0, 0), caps=False, lod=FINE)


# ---------------------------------------------------------------------------------------------- walls
def feet(P): return min(b.ground(*q) for q in P) - .45


def block(m, r, L, w, top, ends="", shade=True):
    """A straight piece of wall, or a pier, with its pale slab on top; m: middle, r: direction, L: length, w: thickness."""
    a = np.radians(r); d, o = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); z0 = feet([np.asarray(m) + d * s * L / 2 + o * t * (w / 2 + .15) for s in (-1, -.5, 0, .5, 1) for t in (-1, 1)])
    with b.at(*m, 0, rot=r) as p:
        x, y = L / 2, w / 2; p.box(-x, x, -y, y, z0, top - .13, FACE, tint=FT, skip="TD" + ends, bevel=0, lod=MID); p.box(-x, x, -y - .05, y + .05, top - .13, top, CAP, tint=165, skip=ends, bevel=0, lod=MID); p.box(-x, x, -y, y, z0, top, FACE, tint=FT, top=CAP, skip="D" + ends, bevel=0, lod=FAR2); p.collide_box(-x, x, -y, y, z0, top)
        if shade: p.shadow(*box_mesh(-x, x, -y, y, z0, top, bottom=False))


def run(a, c, w, top, shade=True): a, c = np.asarray(a, float), np.asarray(c, float); d = c - a; block((a + c) / 2, np.degrees(np.arctan2(d[1], d[0])), float(np.hypot(*d)), w, top, "LR", shade)
C = b.local
T, Q = .55, .80                                                          # thickness of the walls, side of the piers (the spot of the laser makes both look 1 m wider)
run((-23.6, 26.47), (2.9, 27.18), T, 21.23); run((2.9, 27.18), (18.5, 27.62), T, 21.87)                                                                 # north
run((18.55, 27.6), (18.55, 15.2), T, 21.87); run((18.55, 15.2), (18.58, 2.5), T, 21.25); run((18.6, 2.5), (18.63, -10.1), T, 20.65); run((18.63, -10.1), (18.68, -22.7), T, 20.04)      # east
run((18.6, -22.64), (2.75, -24.15), T, 20.05); run((2.75, -24.12), (-15.35, -25.77), T, 19.43); run((-15.35, -25.83), (-31.75, -27.12), T, 19.11)      # south, down to the small house
run(C((550.95, 37.2)), C((550.35, 42.95)), T, 19.62); run(C((548.6, 52.95)), C((548.32, 55.9)), T, 19.61, False)                                       # beside the gate
run(C((552.3, 76.85)), C((556.72, 77.52)), T, 20.40); run(C((556.46, 77.3)), C((556.0, 80.7)), T, 20.40, False)                                        # between control house and north wall
for m, r, z in (((-23.75, 26.47), 1.5, 21.47), ((2.9, 27.18), 1.5, 22.08), ((18.55, 27.75), 0, 22.13), ((18.55, 15.2), 0, 22.11), ((18.6, 2.5), 0, 21.48), ((18.63, -10.1), 0, 20.87), ((18.65, -22.75), 0, 20.47), ((2.75, -24.12), 5.3, 20.50), ((-15.35, -25.8), 5, 19.87),
                (C((550.30, 42.95)), 83.0, 20.10), (C((548.6, 52.95)), 83.0, 20.07)): block(m, r, Q, Q, z, shade=False)


def edging(a, c, step=1.6):
    """The drawn ground jumps by up to 2.5 m beside the walls, not always exactly under them (0.8 m inside to 0.6 m outside of their middle): a flat strip of concrete closes the gap between wall and jump."""
    a, c = np.asarray(a, float), np.asarray(c, float); L = float(np.hypot(*(c - a))); d = (c - a) / L; o = np.array([-d[1], d[0]]); t = np.arange(-1.1, 1.101, .04); n = int(np.ceil(L / step)); N = []
    for k in range(n + 1):
        p = a + d * L * np.clip(k / n, .5 / L, 1 - .5 / L); P = p + o * t[:, None]; z = b.ground(P[:, 0], P[:, 1]); i = int(np.argmax(np.abs(np.diff(z)))); j = float(z[i + 1] - z[i]); w = float(t[i]) + .02; hi, lo = max(z[max(i - 2, 0)], z[min(i + 3, len(z) - 1)]), min(z[max(i - 2, 0)], z[min(i + 3, len(z) - 1)])
        N.append(None if abs(j) < .25 or abs(w) < T / 2 - .03 else (a + d * L * k / n, np.sign(w), abs(w) + .11, float(hi) + .035, float(lo) - .1))
    for lod, m in ((FINE, 1), (COARSE1, 2)):
        for u, v in zip(range(0, n, m), range(m, n + m, m)):
            A, B = N[u], N[min(v, n)]
            if A is None or B is None or A[1] != B[1]: continue
            f = lambda q, w, z: (*(q[0] + o * q[1] * w), z); top = [f(A, T / 2 - .02, A[3]), f(B, T / 2 - .02, B[3]), f(B, B[2], B[3]), f(A, A[2], A[3])]; side = [f(A, A[2], A[4]), f(A, A[2], A[3]), f(B, B[2], B[3]), f(B, B[2], B[4])]
            b.poly(top if A[1] > 0 else top[::-1], CAP, tint=140, lod=lod); b.poly(side if A[1] > 0 else side[::-1], CAP, tint=120, lod=lod)


for a_, c_ in (((-23.6, 26.47), (2.9, 27.18)), ((2.9, 27.18), (18.5, 27.62)), ((18.55, 27.6), (18.55, 15.2)), ((18.55, 15.2), (18.58, 2.5)), ((18.6, 2.5), (18.63, -10.1)), ((-15.35, -25.83), (-31.75, -27.12))): edging(a_, c_)


def gate(a, c, h=2.4):
    """Two leaves of upright bars between the piers."""
    a, c = np.asarray(a, float), np.asarray(c, float); d = c - a; L = float(np.hypot(*d)); g = max(b.ground(*(a + d * t)) for t in (.05, .3, .5, .7, .95)); k = 2; q = L / k
    with b.at(*a, g, rot=np.degrees(np.arctan2(d[1], d[0]))) as p:
        for i in range(k):
            x0, x1 = i * q + .06, (i + 1) * q - .03
            for z in (.12, 1.2, h - .06): low(p, x0, x1, -.03, .03, z, z + .06, mat=DARK, lod=MID, skip="LR")
            for x in (x0, x1 - .07): low(p, x, x + .07, -.035, .035, .1, h, mat=DARK, lod=MID, skip="D")
            n = int((x1 - x0 - .14) / .17); [low(p, x, x + .022, -.011, .011, .18, h - .06, mat=DARK, lod=FINE, skip="TD") for x in np.linspace(x0 + .12, x1 - .14, n)]; [low(p, x, x + .06, -.02, .02, .18, h - .06, mat=DARK, lod=COARSE1, skip="TD") for x in np.linspace(x0 + .5, x1 - .5, 7)]
        for z in (.12, h - .15): low(p, 0, L, -.05, .05, z, z + .2, mat=DARK, lod=FAR2, skip="LRD")
        p.collide_box(0, L, -.08, .08, -.3, h)


gate(C((550.25, 43.36)), C((548.66, 52.54)))
b.note("Substation: kind of every device, bushings, leads, lightning spikes and the bars of the gate are usual shapes, not seen; only their places, sizes and heights are measured")

if __name__ == "__main__": b.save(budget=(30000, 6000, 900), check="--check" in sys.argv)
