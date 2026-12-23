"""Lawley Fountain and its court between the School of Medicine and the Woodruff Health Sciences Center Administration Building.

x runs along the fountain (0.67 degrees north of east), y north, all heights are game heights (NAVD88 - 280). MEASURED: three photographs solved together (whscab/001 and both
halves of medicine/037, poses/lawley-fountain.json, 1 to 3 px) and the raw lidar of 2018: every wall, coping, step and water level of the fountain (2 cm), the big stair (27 risers in three
flights), the curved wall beside it, the walls of the beds, both flights of the walk to the east (7 and 6 risers), the paving. GUESSED: see build().
The low round wall that once stood north of the fountain (photographs of 2007 and about 2011) is missing in the lidar of 2018 and is left out."""
import os, sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")]
import numpy as np
from shapely.geometry import Polygon, box as rect
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from kit import *
from kit.mesh import earcut2
from centre_school_of_medicine import RC, RCT, RW, RWT, ccw, flight, length, paved, ring_of, shift, split_stone, stone_wall

ORIGIN, ANGLE = np.array([191.75, 375.0]), .67
WALL, WT, COP, CT_ = RW, RWT, RC, RCT                                      # split stone of the walls and gneiss of the coping stones, as at the School of Medicine
RING, FLAG = "granite_mahogany", "paver_granite"                          # dark red-brown granite round the fountain; blue-grey granite flags of the plaza
WET, STEP, RAIL = "granite_wet", "step_granite", "aluminium"
CO, RO, RI = (0.0, -1.416), 5.648, 5.18                                    # high round wall: centre, outer and inner radius of its coping
RY, RR, RW_ = 37.61, 38.20, .439                                          # low rim in the south: centre (0, RY), outer radius, width
T1, T2, T3, T4, TH = 10.68, 10.47, 10.265, 10.04, .125                    # tops of the round wall, of the two slabs at each end and of the rim; thickness of the coping
UP, LOW, DEEP = 10.452, 9.91, 9.25                                        # both water levels; how far the inner faces of the walls go down
ROWS = ((1.333, 10.44), (1.127, 10.30), (.949, 10.155), (.776, 10.0))     # nosings of the cascade in the middle: y, height; all of them bend: y + BEND x^2
BEND = .018
JETS = ((-1.96, 2.72, .69), (-.85, 2.92, 1.22), (.24, 3.03, 1.38), (1.37, 2.94, 1.30), (2.56, 2.70, .93))

# ---------------------------------------------------------------------------------------------- places and levels
_c, _s = np.cos(np.radians(ANGLE)), np.sin(np.radians(ANGLE))
def L(x, y): """Campus metres to the frame of the fountain."""; x, y = x - ORIGIN[0], y - ORIGIN[1]; return x * _c + y * _s, y * _c - x * _s


STAIR = 47.0                                                              # direction in which the big stair climbs, degrees from east
_d = np.array([np.cos(np.radians(STAIR)), np.sin(np.radians(STAIR))])
def S(s, t): """Frame of the big stair: s metres up the run, t to the right as one looks up."""; return L(205.0 + s * _d[0] + t * _d[1], 387.0 + s * _d[1] - t * _d[0])


RUN, RISE, FOOT = .3175, .153, 10.50
F = ((-5.79, 10.50), (-1.29, 11.877), (3.16, 13.254))                      # lowest riser and level at its foot, three flights of nine risers
CS, CT, CR = -.75, 12.74, 10.61                                           # curved wall right of the stair: centre in the frame of the stair, radius of the stair side
TOP = 13.254 + 9 * RISE
arc = lambda s, r=CR: CT - np.sqrt(r * r - (np.asarray(s, float) - CS) ** 2)   # t of the curved wall
nose = lambda s: np.interp(s, [v for a, _ in F for v in (a, a + 8 * RUN)], [v for _, z in F for v in (z + RISE, z + 9 * RISE)])
CORNER = L(203.17, 377.83)                                                # sharp corner of the bed between curved wall and the wall to the tower
SS, SU = np.array([197.3, 377.6]), np.array([np.cos(np.radians(16.5)), np.sin(np.radians(16.5))])       # short steps: a point of the top riser, direction of the risers
SRUN, SRISE, SFOOT = .513, .1425, 9.93
X1, X2, YS, YN, R1, R2, CRUN = 206.85, 217.20, 368.10, 372.56, 1.16 / 7, .95 / 6, .36       # walk to the east: first risers of both flights, their south and north ends, rises, run (campus metres)
Z1, Z2 = 9.80, 11.21


def circ(r, a, c=CO): a = np.radians(np.asarray(a, float)); return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]
def rim(r, x): x = np.asarray(x, float); return np.c_[x, RY - np.sqrt(r * r - x * x)]
def bend(y, x): x = np.asarray(x, float); return np.c_[x, y + BEND * x * x]


GX = np.array([-11.5, -10, -8.5, -7, -5.5, -4, -2.5, -1, .5, 2, 3.5, 5, 6.5, 8, 9.5, 11, 14])
GZ = np.array([[9.57, 9.61, 9.64, 9.67, 9.71, 9.77, 9.81, 9.86, 9.87, 9.85, 9.82, 9.80, 9.78, 9.76, 9.75, 9.75, 9.75], [9.59, 9.63, 9.68, 9.71, 9.735, 9.77, 9.82, 9.85, 9.87, 9.86, 9.835, 9.825, 9.80, 9.78, 9.78, 9.79, 9.79],
               [9.61, 9.65, 9.68, 9.73, 9.785, 9.82, 9.865, 9.88, 9.88, 9.88, 9.865, 9.855, 9.85, 9.84, 9.84, 9.84, 9.85], [9.62, 9.645, 9.71, 9.78, 9.83, 9.86, 9.89, 9.90, 9.90, 9.91, 9.91, 9.91, 9.91, 9.90, 9.89, 9.88, 9.87]])
def low(x, y):
    """Lower level of the court (plaza), from the lidar: rows at y = -9, -5, -1 and 1."""
    y = np.clip(np.asarray(y, float), -9, 1); v = np.stack([np.interp(x, GX, r) for r in GZ]); k = np.clip(np.searchsorted([-5, -1], y, "right"), 0, 2); o = np.array([-9., -5., -1., 1.]); t = (y - o[k]) / (o[k + 1] - o[k]); i = np.arange(len(np.atleast_1d(y))); v = v.reshape(4, -1); k, t = np.atleast_1d(k), np.atleast_1d(t); return v[k, i] * (1 - t) + v[k + 1, i] * t


high = lambda a: np.interp(a, [23.3, 39.6, 50, 60, 70, 80, 90, 100, 110, 120, 130, 140, 150, 160, 167], [10.50, 10.49, 10.455, 10.42, 10.37, 10.31, 10.26, 10.21, 10.15, 10.09, 10.02, 9.95, 9.88, 9.82, 9.80])      # walk round the high wall, by the angle seen from its centre


# ---------------------------------------------------------------------------------------------- masonry
def coping(b, outer, inner, z, rng, cuts=(), gap=.010):
    """Row of split stones between two lines of equal length (both from right to left seen from outside, counter-clockwise round the fountain). cuts: parts of the length where two stones meet."""
    o, i = np.asarray(outer, float), np.asarray(inner, float); s = np.linspace(0, 1, len(o)); at = lambda q, v: np.array([np.interp(v, s, q[:, 0]), np.interp(v, s, q[:, 1])]); W = np.hypot(*np.diff(o, axis=0).T).sum(); e = gap / W / 2; c = [0, *cuts, 1]
    for a, d in zip(c[:-1], c[1:]):
        a, d = a + (e if a > 0 else 0), d - (e if d < 1 else 0); v = [a, *[t for t in s if a + .02 < t < d - .02], d]; split_stone(b, [at(o, t) for t in v] + [at(i, t) for t in v[::-1]], z, TH, rng)
    for k in range(len(o) - 1): b.quad((*o[k] * .997, z - .02), (*o[k + 1] * .997, z - .02), (*i[k + 1], z - .02), (*i[k], z - .02), "step_stone", tint=60, lod=FINE)      # mortar in the joints


def course(b, outer, inner, z, foot, water, lod, k=1):
    """Everything below (at LOD0) or including (further away) the coping: outer face down into the ground, inner face down to the floor of the basin."""
    o, i = np.asarray(outer, float), np.asarray(inner, float); n = len(o); keep = sorted({*range(0, n, k), n - 1}); fine = lod == FINE; top = z - TH if fine else z; d = .022 if fine else 0
    m = lambda q, e: shift(q, e) if d else q; oo, ii = m(o, d), m(i, -d); S_ = np.r_[0, np.cumsum(np.hypot(*np.diff(o, axis=0).T))]; f = np.broadcast_to(foot, n)
    for a, c in zip(keep[:-1], keep[1:]):
        b.quad((*oo[a], f[a]), (*oo[c], f[c]), (*oo[c], top), (*oo[a], top), WALL, uv=[(S_[a], f[a]), (S_[c], f[c]), (S_[c], top), (S_[a], top)], tint=WT, lod=lod)
        b.quad((*ii[c], water), (*ii[a], water), (*ii[a], top), (*ii[c], top), WALL, uv=[(-S_[c], water), (-S_[a], water), (-S_[a], top), (-S_[c], top)], tint=WT - 60, lod=lod)
        if not fine: b.quad((*o[a], z), (*o[c], z), (*i[c], z), (*i[a], z), COP, tint=CT_, lod=lod)


def end_face(b, q, z0, z1, to, tint=WT, lod=None):
    """Upright face of a step in the coping between two plan points; it looks towards the point `to`."""
    a, c = [np.array(v, float) for v in q]; d = c - a; a, c = (c, a) if np.array([d[1], -d[0]]) @ (np.array(to) - a) < 0 else (a, c); w = np.hypot(*(c - a))
    b.quad((*a, z0), (*c, z0), (*c, z1), (*a, z1), WALL, tint=tint, uv=[(0, z0), (w, z0), (w, z1), (0, z1)], lod=lod or ALL)


# ---------------------------------------------------------------------------------------------- the fountain
A0 = float(np.degrees(np.arctan2(1.262 - CO[1], 4.973)))                   # where the round wall ends: 28.3 degrees
EAST = ([(5.348, -.214), (5.794, -.148), (5.353, .579), (4.973, 1.262)], [(5.22, -.03), (4.815, .579), (4.435, 1.262)])     # end slabs, east: outer line from the rim to the round wall, inner line
WEST = ([(-x, y) for x, y in EAST[0][::-1]], [(-x, y) for x, y in EAST[1][::-1]])
OUTLINE = np.vstack([rim(RR, np.linspace(-5.348, 5.348, 13)), EAST[0][1:3], circ(RO, np.linspace(A0, 180 - A0, 25)), WEST[0][1:3]])      # foot of the whole fountain, counter-clockwise from the south-west


def fountain(b):
    rng = np.random.default_rng(761822115); a = np.linspace(A0, 180 - A0, 25); O, I = circ(RO, a), circ(RI, a); foot = high(a) - .45
    # ---- round wall
    cuts = np.cumsum(rng.uniform(.82, 1.15, 40)); W = RO * np.radians(180 - 2 * A0); cuts = cuts[cuts < W - .5] / W; coping(b, O, I, T1, rng, cuts); course(b, O, I, T1, foot, DEEP, FINE); course(b, O, I, T1, foot, DEEP, (1,), 3); course(b, O, I, T1, foot, DEEP, FAR, 6)
    # ---- two slabs at each end, going down in steps; joints as on the photograph
    for e, (o, i) in ((1, EAST), (-1, WEST)):
        o, i = [np.array(q, float) for q in (o, i)]
        if e > 0: hi, lo = (o[[2, 3]], i[[1, 2]]), (o[[0, 1, 2]], i[[0, 0, 1]]); front = (o[2], i[1]); step1 = (o[3], i[2]); tip = (o[0], i[0])
        else: hi, lo = (o[[0, 1]], i[[0, 1]]), (o[[1, 2, 3]], i[[1, 2, 2]]); front = (i[1], o[1]); step1 = (i[0], o[0]); tip = (i[2], o[3])
        m = lambda q, t: q[0] + (q[1] - q[0]) * t; h0, h1 = hi
        for c0, c1 in ((0, .497), (.503, 1)): split_stone(b, ccw([m(h0, c0), m(h0, c1), m(h1, c1), m(h1, c0)]), T2, TH, rng)
        q = np.vstack([lo[0], lo[1][::-1][:-1] if e > 0 else lo[1][::-1][1:]]); g = Polygon(q); y = .335; cut = lambda y0, y1: ring_of(g.intersection(rect(-9, y0, 9, y1)))
        split_stone(b, cut(y + .005, 2), T3, TH, rng); split_stone(b, cut(-2, y - .005), T3, TH, rng); b.poly([(x, v, T3 - .02) for x, v in q], "step_stone", tint=60, lod=FINE); b.poly([(*m(h0, 0), T2 - .02), (*m(h0, 1), T2 - .02), (*m(h1, 1), T2 - .02), (*m(h1, 0), T2 - .02)], "step_stone", tint=60, lod=FINE)
        for l in (FINE, (1,), FAR):
            f = l == FINE; t2, t3 = (T2 - TH, T3 - TH) if f else (T2, T3); zf = 9.35
            oo = shift(o, .02) if f else o; k0 = 0 if e > 0 else 1
            for k, t in ((2 if e > 0 else 0, t2), (k0, t3), (k0 + 1, t3)): p0, p1 = oo[k], oo[k + 1]; u = np.hypot(*(p1 - p0)); b.quad((*p0, zf), (*p1, zf), (*p1, t), (*p0, t), WALL, uv=[(0, zf), (u, zf), (u, t), (0, t)], tint=WT, lod=l)
            inner = [(hi[1][1], hi[1][0], t2), *[(lo[1][k + 1], lo[1][k], t3) for k in range(2) if np.hypot(*(lo[1][k + 1] - lo[1][k])) > .01]]
            for p0, p1, t in inner: b.quad((*p0, DEEP), (*p1, DEEP), (*p1, t), (*p0, t), WALL, tint=WT - 70, lod=l)
            if not f: b.quad((*h0[0], T2), (*h0[1], T2), (*h1[1], T2), (*h1[0], T2), COP, tint=CT_, lod=l); b.poly([(x, v, T3) for x, v in q], COP, tint=CT_, lod=l)
        to = ((sum(hi[0]) + sum(hi[1])) / 4, (lo[0][0] + lo[0][1] + lo[0][2]) / 3, np.array([0, -9.0]))
        for l, up in ((FINE, .03 - TH), (COARSE, 0)): end_face(b, step1, T2 - .02, T1 + up, to[0], lod=l); end_face(b, front, T3 - .02, T2 + up, to[1], lod=l); end_face(b, tip, T4 - .3, T3 + up, to[2], lod=l)
    # ---- low rim in the south: long stones
    X = np.linspace(-5.33, 5.33, 19); o, i = rim(RR, X), rim(RR - RW_, X * .986); cuts = np.cumsum(rng.uniform(1.05, 1.5, 20)); cuts = cuts[cuts < 10.0] / 10.7; f = low(X, o[:, 1]) - .35
    coping(b, o, i, T4, rng, cuts); course(b, o, i, T4, f, DEEP, FINE); course(b, o, i, T4, f, DEEP, (1,), 3); course(b, o, i, T4, f, DEEP, FAR, 9)
    # ---- cascade
    ends = []
    for k, (y0, z) in enumerate(ROWS):
        x1 = 4.30 if k == 0 else (4.52, 4.62, 4.72)[k - 1]; zl = ROWS[k + 1][1] if k < 3 else DEEP; yb = ROWS[k - 1][0] if k else y0 + .20; ends.append(x1); c = np.cumsum(rng.uniform(.85, 1.2, 16)) - x1; c = [-x1, *c[c < x1 - .45], x1]
        for u, v in zip(c[:-1], c[1:]):
            n = max(2, int((v - u) / .15)); x = np.linspace(u + .004, v - .004, n + 1); dz = rng.uniform(-.006, .004); y = y0 + BEND * x * x + rng.uniform(-.008, .008) + np.r_[0, rng.uniform(-.013, .013, n - 1), 0]; zt = np.full(n + 1, z + dz) - .004; zs = zt - rng.uniform(.008, .022, n + 1); ym = y + rng.uniform(-.012, .010, n + 1); t = int(rng.normal(70, 26)); zm = (zs + zl) / 2
            for j in range(n):
                p0 = (x[j], y[j], zs[j]); p1 = (x[j + 1], y[j + 1], zs[j + 1]); m0 = (x[j], ym[j], zm[j]); m1 = (x[j + 1], ym[j + 1], zm[j + 1]); b.quad((x[j], y[j] + .006, zl - .02), (x[j + 1], y[j + 1] + .006, zl - .02), m1, m0, WET, tint=t, lod=FINE); b.quad(m0, m1, p1, p0, WET, tint=t, lod=FINE)
                b.quad(p0, p1, (x[j + 1], y[j + 1] + .02, zt[j + 1]), (x[j], y[j] + .02, zt[j]), COP, tint=70, lod=FINE); e = lambda q: yb + BEND * q * q + .03; b.quad((x[j], y[j] + .02, zt[j]), (x[j + 1], y[j + 1] + .02, zt[j + 1]), (x[j + 1], e(x[j + 1]), zt[j + 1]), (x[j], e(x[j]), zt[j]), COP, tint=int(40 + .4 * t), lod=FINE)
        for l, n in (((1,), 6), (FAR, 3)):
            x = np.linspace(-x1, x1, n + 1); q, r = bend(y0, x), bend(yb, x)
            for j in range(n): b.quad((*q[j], zl), (*q[j + 1], zl), (*q[j + 1], z), (*q[j], z), WET, tint=70, lod=l); b.quad((*q[j], z), (*q[j + 1], z), (*r[j + 1], z), (*r[j], z), COP, tint=60, lod=l)


def pool(b, ring, z, much, cell):
    """Water level: a net of small cells; the tint of every point says how restless the water is there."""
    g = Polygon(ring).buffer(0); x0, y0, x1, y1 = g.bounds
    for l, c in ((FINE, cell), ((1,), .9), (FAR, 99)):
        P, I, n = [], [], 0
        for x in np.arange(x0, x1, c):
            for y in np.arange(y0, y1, c):
                q = g.intersection(rect(x, y, x + c, y + c))
                for q in getattr(q, "geoms", [q]):
                    if q.geom_type == "Polygon" and q.area > 1e-5: r = np.array(q.exterior.coords)[:-1]; P.append(r); I.append(earcut2([r]) + n); n += len(r)
        V = np.vstack(P); b.emit(np.c_[V, np.full(n, z)], np.vstack(I), np.broadcast_to([0, 0, 1.0], (n, 3)), V, "water_pool", tint=much(V[:, 0], V[:, 1]), lod=l)


flow = lambda x: np.interp(x, [-4.6, -3.4, -2.2, -.8, .6, 4.6], [.30, .56, .82, .97, 1.05, 1.0])       # how much water comes down the steps: little in the west (both photographs)


def water(b):
    """Falling and rising water; the tint of water_fall says how closed it is."""
    rng = np.random.default_rng(5); J = np.array(JETS)
    # ---- both levels: foam round the jets and where the last step meets the lower basin
    x = np.linspace(4.33, -4.33, 13); up = np.vstack([circ(RI + .03, np.linspace(A0 + 4.5, 175.5 - A0, 17)), bend(ROWS[0][0] + .05, x[::-1])])
    pool(b, up, UP, lambda x, y: np.interp(np.min([np.hypot(x - a, y - c) / (.75 + .25 * h) for a, c, h in J], axis=0), [0, .26, .42, .8, 1.5], [246, 232, 180, 118, 74]), .24)
    lo = np.vstack([rim(RR - RW_ - .02, np.linspace(-5.1, 5.1, 11)), [(5.2, -.03), (4.84, .56)], bend(ROWS[3][0] + .03, np.linspace(4.72, -4.72, 11)), [(-4.84, .56), (-5.2, -.03)]])
    pool(b, lo, LOW, lambda x, y: 72 + (np.interp(ROWS[3][0] + BEND * x * x - y, [0, .20, .42, .75, 1.25], [250, 240, 205, 140, 90]) - 72) * np.clip(flow(x), 0, 1), .2)
    # ---- cascade: a film on every tread, a torn curtain before every face, spray at its foot
    for k, (y0, z) in enumerate(ROWS):
        zl = ROWS[k + 1][1] if k < 3 else LOW; w = (4.25, 4.45, 4.55, 4.65)[k]; yb = ROWS[k - 1][0] if k else y0 + .16; m = 37; x = np.linspace(-w, w, m); s = x + 11 * k; f = flow(x) * rng.uniform(.82, 1.18, m); t = np.array([132, 178, 204, 222])[k]; c = BEND * x * x
        put = lambda rows, v, tint, lod=FINE: b.grid(np.array([[(x[i], y + c[i], h) for y, h in rows] for i in range(m)]), "water_fall", uv=np.array([[(s[i], q) for q in v] for i in range(m)]), tint=np.clip(np.array([[f[i] * q for q in tint] for i in range(m)]), 0, 245).ravel(), lod=lod, seed=17 * k + 5)
        put([(y0 - .018, z + .010), ((y0 + yb) / 2, z + .012), (yb - .030, z + .020)], [0, (yb - y0) / 2, yb - y0], [118, 128, 205] if k else [96, 80, 50])
        put([(y0 - .062 - .010 * k, zl + .012), (y0 - .050 - .004 * k, (z + zl) / 2), (y0 - .028, z - .012), (y0 - .004, z + .011)], [zl, (z + zl) / 2, z - .012, z + .012], [t * 1.15, t * 1.08, t, t * .95])
        put([(y0 - .150 - .025 * k, zl + .008), (y0 - .118 - .018 * k, zl + .050 + .012 * k), (y0 - .066, zl + .088 + .008 * k)], [0, .055, .10], [t * 1.05, t * .78, t * .42])
        if k == 3: put([(y0 - .34, zl + .006), (y0 - .27, zl + .055), (y0 - .19, zl + .085), (y0 - .11, zl + .02)], [0, .09, .18, .28], [80, 150, 165, 140])
        for j in range(0, m - 1, 2):                                       # from 60 m on: white pieces, as much of the width as there is water
            i, n = j, j + 2; h = float(f[j] * t) / 200
            if h > .45: b.quad((x[i] + .02, y0 - .03 + c[i], zl), (x[i] + (x[n] - x[i]) * min(h, .97), y0 - .03 + c[n], zl), (x[i] + (x[n] - x[i]) * min(h, .97), y0 - .02 + c[n], z), (x[i] + .02, y0 - .02 + c[i], z), "water_fall", tint=210, lod=(1,))
        q = bend(y0 - .03, np.array([-1.5, 4.2])); b.quad((*q[0], zl), (*q[1], zl), (*q[1], z), (*q[0], z), "water_fall", tint=210, lod=FAR) if k else None
    for n, (x, y, h) in enumerate(JETS): jet(b, x, y, h, n)


def jet(b, x, y, h, n):
    """Foaming jet: a thick core, narrow at the foot, that opens and tears into a few fingers under its crown; round it the water that falls back."""
    rng = np.random.default_rng(n + 1); m = 10; a = np.linspace(0, 2 * np.pi, m + 1); lean = rng.normal(0, .022, 2)
    def column(v, r, tint, z0=0.0, z1=1.0, off=(0, 0), rough=.12, seed=0, lod=FINE, m=m):
        a = np.linspace(0, 2 * np.pi, m + 1); v, r = np.asarray(v, float), np.asarray(r, float); w = 1 + rough * rng.normal(0, 1, (m + 1, len(v))); w[-1] = w[0]; w[:, 0] = 1; zz = h * (z0 + (z1 - z0) * v); G = np.array([[(off[0] + lean[0] * zz[j] / h + r[j] * w[i, j] * np.cos(a[i]), off[1] + lean[1] * zz[j] / h + r[j] * w[i, j] * np.sin(a[i]), zz[j]) for j in range(len(v))] for i in range(m + 1)])
        p.grid(G, "water_fall", uv=np.array([[(i * .6 / m, zz[j]) for j in range(len(v))] for i in range(m + 1)]), tint=np.tile(np.asarray(tint, float), m + 1), seed=40 * n + seed, lod=lod)
    with b.at(x, y, UP) as p:
        column([0, .12, .35, .6, .82, .94, 1], [.060, .055, .070, .094, .104, .080, .025], [252, 250, 244, 232, 214, 188, 128], seed=1)
        column([0, .10, .3, .55, .78, .93, 1], [.20, .14, .14, .175, .195, .14, .04], [160, 116, 100, 108, 118, 100, 64], z1=.96, seed=7)
        for k in range(5):                                                                                          # fingers of the crown
            w = rng.uniform(0, 2 * np.pi); d = rng.uniform(.03, .11); column([0, .4, .8, 1], [.050, .046, .030, .004], [150, 180, 156, 90], z0=.62, z1=rng.uniform(.88, 1.07), off=(d * np.cos(w), d * np.sin(w)), rough=.2, seed=11 + k, m=5)
        column([0, .45, .8, 1], [.075, .115, .12, .02], [215, 215, 215, 215], rough=0, lod=(1,), m=5); column([0, .7, 1], [.09, .14, .02], [215, 215, 215], rough=0, lod=FAR, m=3)


# ---------------------------------------------------------------------------------------------- paving
def floor(b, ring, z, mat, lod=MID, edge=.25, holes=()):
    """Paving whose height is a function of the place: cut into strips along x, with a small edge into the ground and a floor to walk on. z(x, y) -> heights."""
    g = orient(Polygon(ring, holes).buffer(0)); cuts = [v for v in GX if g.bounds[0] + .05 < v < g.bounds[2] - .05]; X = [g.bounds[0] - 1, *cuts, g.bounds[2] + 1]
    for a, c in zip(X[:-1], X[1:]):
        for q in getattr(g.intersection(rect(a, -99, c, 99)), "geoms", [g.intersection(rect(a, -99, c, 99))]):
            if q.geom_type != "Polygon" or q.area < 1e-4: continue
            r = [np.array(h.coords)[:-1] for h in (q.exterior, *q.interiors)]; V = np.vstack(r); I = earcut2(r); P = np.c_[V, z(V[:, 0], V[:, 1])]; b.emit(P, I, np.broadcast_to([0, 0, 1.0], P.shape), P[:, :2], mat, lod=lod)
    for r in (g.exterior, *g.interiors):                                                                     # its corners also where the strips meet: the side follows the crown
        r = np.array(r.coords); r = np.vstack([p + (q - p) * np.array([0, *sorted((v - p[0]) / (q[0] - p[0]) for v in cuts if min(p[0], q[0]) + 1e-6 < v < max(p[0], q[0]) - 1e-6)])[:, None] for p, q in zip(r[:-1], r[1:])]); h = z(r[:, 0], r[:, 1])
        for i in range(len(r)): j = (i + 1) % len(r); b.quad((*r[i], h[i] - edge), (*r[j], h[j] - edge), (*r[j], h[j]), (*r[i], h[i]), mat, lod=FINE)
    s = Polygon(g.exterior).simplify(.12); X = [X[0], *cuts[1::2], X[-1]]                                      # the floor to walk on follows the crown of the paving too
    for a, c in zip(X[:-1], X[1:]):
        for q in getattr(s.intersection(rect(a, -99, c, 99)), "geoms", [s.intersection(rect(a, -99, c, 99))]):
            if q.geom_type == "Polygon" and q.area > 1e-3: r = np.array(orient(q).exterior.coords)[:-1]; b.collide(np.c_[r, z(r[:, 0], r[:, 1])], earcut2([r]))


BAND = .36                                                                # width of the dark ring; its slabs are .31 m long
def ring_lines(k):
    """Dark ring, piece k: inner and outer line, counter-clockwise, with heights: 0 round the high wall from the short steps to the west tip, 1 from the west tip along the rim, round the east tip and up to the foot of the steps."""
    if k == 0:
        a = np.linspace(39.6, 180 - A0, 24); o = np.vstack([circ(RO, a), WEST[0][1:3]]); z = high(np.degrees(np.arctan2(o[:, 1] - CO[1], o[:, 0])))
    else: x = np.linspace(-5.348, 5.348, 17); a = np.linspace(-3, 23.3, 2); o = np.vstack([WEST[0][2], rim(RR, x), [EAST[0][1], EAST[0][2]], ]); o = np.vstack([o, [(5.19, .872)]]); z = low(o[:, 0], o[:, 1])
    out = shift(o, -BAND)
    if k == 0: out[-1] = TIP
    else: out[0] = TIP
    return o, out, z


t_ = shift(np.vstack([WEST[0][1:3], rim(RR, [-5.348, -4.7])]), -BAND); TIP = t_[1]        # outer corner of the ring at the west tip


def paving(b):
    # ---- dark granite ring: single slabs with light joints between them
    rng = np.random.default_rng(3)
    for k in (0, 1):
        o, out, z = ring_lines(k); s = np.r_[0, np.cumsum(np.hypot(*np.diff(o, axis=0).T))]; y = low(*out.T) if k else z; at = lambda q, v: np.array([np.interp(v, s, q[:, 0]), np.interp(v, s, q[:, 1]), np.interp(v, s, y if q is out else z)]); n = int(round(s[-1] / .31)); c = np.linspace(0, s[-1], n + 1)
        for u, v in zip(c[:-1], c[1:]):
            a = [u + .004, *[q for q in s if u + .03 < q < v - .03], v - .004]; t = int(np.clip(rng.normal(120, 26), 40, 210))
            for d, e in zip(a[:-1], a[1:]): i0, i1, o0, o1 = at(o, d), at(o, e), at(out, d), at(out, e); b.quad(o0, o1, i1, i0, RING, tint=t, lod=FINE)
        w, r = shift(o, -BAND - .012), shift(o, .04); mortar = lambda *p: b.quad(*p, "walk_concrete", tint=170, lod=FINE)              # light mortar between the slabs, along their outer edge and at the foot of the wall
        for v in c[1:-1]: i0, i1, o0, o1 = at(o, v - .004), at(o, v + .004), at(out, v - .004), at(out, v + .004); mortar(o0, o1, i1, i0)
        for i in range(len(o) - 1): mortar((*w[i], y[i]), (*w[i + 1], y[i + 1]), (*out[i + 1], y[i + 1]), (*out[i], y[i])); mortar((*o[i], z[i]), (*o[i + 1], z[i + 1]), (*r[i + 1], z[i + 1]), (*r[i], z[i]))
        for l, n in (((1,), 2), (FAR, 6)):
            j = sorted({*range(0, len(o), n), len(o) - 1, len(o) - 2, len(o) - 3})
            for d, e in zip(j[:-1], j[1:]): b.quad((*out[d], y[d]), (*out[e], y[e]), (*o[e], z[e]), (*o[d], z[d]), RING, lod=l)
        for d, e in zip(range(len(o) - 1), range(1, len(o))): (k == 0 or d > len(o) - 4) and b.quad((*w[d], y[d] - .12), (*w[e], y[e] - .12), (*w[e], y[e]), (*w[d], y[d]), RING, lod=FINE)
        j = sorted({*range(0, len(o), 3), len(o) - 1, len(o) - 2, len(o) - 3})
        for d, e in zip(j[:-1], j[1:]): b.collide_quad((*out[d], y[d]), (*out[e], y[e]), (*o[e], z[e]), (*o[d], z[d]))
        for q in getattr(u := unary_union([Polygon([out[i], out[i + 1], o[i + 1], o[i]]).buffer(.002) for i in range(len(o) - 1)]), "geoms", [u]): paved(b, np.array(q.exterior.coords)[:-1])
    # ---- blue-grey flags of the plaza, down to the forecourt of the north-west door of the School of Medicine
    rim = [(-6.142, .056, 9.777), (-6.189, -.105, 9.806), (-6.316, -.314, 9.802), (-6.084, -.415, 9.797)]     # side of the dark ring at its west tip, 7 cm over the walk
    for p, q in zip(rim, rim[1:]): b.quad((*p[:2], p[2] - .16), (*q[:2], q[2] - .16), q, p, RING, lod=MID)
    o, out, z = ring_lines(1); floor(b, PLAZA, lambda x, y: low(x, y), FLAG); paved(b, PLAZA); q = np.array(Polygon(PLAZA).simplify(.15).exterior.coords)[:-1]; b.emit(np.c_[q, low(*q.T) + .12], earcut2([q]), np.broadcast_to([0, 0, 1.0], (len(q), 3)), q, FLAG, lod=FAR)


def plaza():
    out = shift(ring_lines(1)[0], -BAND - .012); out[0] = TIP; j = range(len(out) - 2); C = lambda *q: [L(*p) for p in q]
    return ccw([*C((184.79, 371.62), (183.8, 369.4), (182.65, 366.3), (182.6, 365.65), (188.45, 365.65), (188.45, 363.62), (196.4, 363.62), (196.4, 366.05), (200.35, 366.85), (199.75, 369.5), (199.15, 372.0), (198.75, 373.6)), *[tuple(q) for q in out[j][::-1]]])


PLAZA = plaza(); assert Polygon(PLAZA).is_valid


# ---------------------------------------------------------------------------------------------- the big stair and the walls round the beds
def stairs(b):
    o = S(0, 0); rot = STAIR - ANGLE - 90; ends = ((-2.45, -2.80), (-1.04, -1.35), (.40, .06)); q = lambda pts: [S(s, t) for t, s in pts]
    for (s0, z0), (xl, _) in zip(F, ends):
        with b.at(*o, 0, rot=rot) as p: flight(p, [[(xl - .02, s0 + k * RUN), (float(arc(s0 + k * RUN, CR - .05)), s0 + k * RUN)] for k in range(8, -1, -1)], z0 + 9 * RISE, RISE, mat=STEP, tint=118)
    # ---- landings; the top one reaches to the plaza of the Administration Building
    for (s0, s1, xl, z) in ((F[0][0] + 8 * RUN, F[1][0], -2.80, F[1][1]), (F[1][0] + 8 * RUN, F[2][0], -1.35, F[2][1]), (F[2][0] + 8 * RUN, F[2][0] + 8 * RUN + .40, .06, TOP)):
        r = [(xl, s0), (float(arc(s0, CR - .05)), s0), *[(float(arc(v, CR - .05)), v) for v in (.5 * (s0 + s1),)], (float(arc(s1, CR - .05)), s1), (xl, s1)]
        with b.at(*o, 0, rot=rot) as p: p.poly([(x, y, z) for x, y in r], STEP, tint=118); p.collide(np.array([(x, y, z) for x, y in r]), earcut2([np.array(r)])); p.quad((xl, s1, z - .5), (xl, s0, z - .5), (xl, s0, z), (xl, s1, z), STEP, tint=118, lod=MID)
        paved(b, q(r))
    s0 = F[2][0] + 8 * RUN + .40; r = [(.06, s0), (float(arc(s0, CR - .05)), s0), (float(arc(s0, CR - .05)) + .25, s0 + 2.3), (.06, s0 + 2.3)]                  # from there a strip of walk until the plaza of the map is as high
    with b.at(*o, 0, rot=rot) as p: w = [(x, y, TOP) for x, y in r]; p.poly(w, "walk_concrete", lod=MID); p.collide(np.array(w), earcut2([np.array(r)])); [p.quad((*u[:2], TOP - .3), (*v[:2], TOP - .3), v, u, "walk_concrete", lod=MID) for u, v in zip(w, w[1:] + w[:1])]
    paved(b, q(r))
    for (s0, z0), (xl, _) in zip(F, ends): v = [s0 + k * RUN for k in (0, 4, 8)]; paved(b, q([(xl, v[0]), *[(float(arc(k, CR - .05)), k) for k in v], (xl, v[-1])]))
    # ---- sloping cheeks on the left; from the foot of each one a stone wall runs along the lawn terrace
    for n, ((s0, z0), t, z1, e, w) in enumerate(zip(F, (-2.625, -1.195, .23), ((10.98, 12.27), (12.33, 13.64), (13.69, 15.04)), (-7.6, -5.95, -4.6), (.30, .26, .29))):
        stone_wall(b, [S(s0, t), S(s0 + 8 * RUN, t)], list(z1), thick=w, cap=.12, over=.025, seed=40 + n, split=True); x = t - w / 2 - .025
        stone_wall(b, [S(s0 + .20, e), S(s0 + .20, x)], (10.98, 12.32, 13.70)[n], thick=.36, cap=.12, over=.025, seed=50 + n, split=True)
    # ---- curved wall on the right, down to the sharp corner of the bed, and from there to the glass tower
    k0 = float(np.degrees(np.arctan2(*(np.array(CORNER) - S(CS, CT))[::-1]))); c = S(CS, CT); u = np.radians(STAIR - ANGLE); s1 = F[2][0] + 8 * RUN + .10; e = np.array(S(s1, float(arc(s1)))) - c; k1 = float(np.degrees(np.arctan2(e[1], e[0]))); a = np.linspace(k0 % 360, k1 % 360, 25)
    line = circ(CR - .215, a, c); face = circ(CR, a, c); s = (face - S(0, 0)) @ [np.cos(u), np.sin(u)]; z = np.maximum(10.99, np.where(s < F[0][0] + .25, 10.99, nose(s) + .33)); stone_wall(b, line, z, thick=.38, cap=.13, over=.025, seed=61, tol=.06, split=True, foot=np.where(s < F[2][0] + 8 * RUN, np.where(s < F[0][0], F[0][1], nose(s)) - .75, 99))
    d = np.array(L(208.33, 379.99)) - CORNER; d /= np.hypot(*d); m = np.array([-d[1], d[0]]) * .215; stone_wall(b, [CORNER + m + d * .12, np.array(L(208.81, 380.20)) + m], 10.99, thick=.38, cap=.10, over=.012, seed=62, split=True)
    stone_wall(b, [np.array(L(212.27, 377.59)) + (.19, 0), np.array(L(210.0, 373.05)) + (.19, 0)], [11.14, 11.13], thick=.36, cap=.10, over=.012, seed=63, split=True)
    a, c = np.array(L(211.85, 376.75)), np.array(L(210.0, 373.05)); d = (c - a) / np.hypot(*(c - a)); m = np.array([d[1], -d[0]]); w = np.hypot(*(c - a)); e = lambda u, o=.007: a + d * u + m * o; g = lambda u: 9.86 - (0 if u < 1 else .02)
    b.quad((*e(0), 9.45), (*e(w), 9.45), (*e(w), 10.16), (*e(0), 10.16), "rubble_stone", tint=140, uv=[(0, 9.45 * 1.45), (w * 1.45, 9.45 * 1.45), (w * 1.45, 10.16 * 1.45), (0, 10.16 * 1.45)], lod=MID)      # stones at the foot, stained brown by the wet soil behind them
    for u in (.41, .64): p = [(*(e(u + .055 * np.cos(v), .009)), 10.73 + .055 * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 11)[:-1]]; n = np.cross(np.array(p[1]) - p[0], np.array(p[2]) - p[0]); b.poly(p if n[:2] @ m > 0 else p[::-1], "granite_black", lod=FINE)
    # ---- steel rails: left of each flight inside the cheek; right only beside the lowest and the highest flight, bent like the wall
    with b.at(*o, 0, rot=rot) as p:
        for (s0, z0), (xl, _) in zip(F, ends): p.handrail([(xl + .14, s0, z0 + RISE), (xl + .14, s0 + 8 * RUN, z0 + 9 * RISE)], h=.88, r=.021, mat=RAIL, posts=[.05, 1.4, 2.78], end=.28)
        for s0, z0 in (F[0], F[2]): v = np.linspace(s0, s0 + 8 * RUN, 5); p.handrail([(float(arc(w)) - .13, w, z0 + RISE + (w - s0) * RISE / RUN) for w in v], h=.88, r=.021, mat=RAIL, posts=[.05, 1.4, 2.7], end=.28)


def short_steps(b):
    """Four broad risers between the fountain and the corner of the bed, where the walk drops to the plaza."""
    n = np.array([SU[1], -SU[0]]); O = np.array([191.766, 373.584]); C = np.array([213.81, 377.76]); lines = []
    for k in range(4):
        p = SS + n * SRUN * k; hit = lambda c, r, e: p + SU * ((c - p) @ SU + e * np.sqrt(max(r * r - (c - p) @ (c - p) + ((c - p) @ SU) ** 2, 0))); lines.append([L(*hit(O, RO - .05, 1)), L(*hit(C, CR - .05, -1))])
    flight(b, lines, SFOOT + 4 * SRISE, SRISE, mat=STEP, tint=118); a, c = np.array(lines[0]), np.array(lines[-1]); paved(b, [a[0], c[0], c[1], a[1]]); at = lambda u, d: L(*(SS + SU * u + n * d))
    top = [a[1], np.array(at(5.9, -1.4)), np.array(at(0, -1.4)), a[0]]; h = SFOOT + 4 * SRISE; [b.quad((*u, h - .3), (*v, h - .3), (*v, h), (*u, h), STEP, tint=118, lod=MID) for u, v in zip(top[:-1], top[1:])]; b.poly([(*q, h) for q in top], STEP, tint=118, lod=MID); b.collide_quad(*[(*q, h) for q in top]); paved(b, top)
    for (u0, d0), (u1, d1) in (((-.80, -.02), (-.22, 1.54)), ((4.70, -.02), (4.70, 1.54))): b.handrail([(*at(u0, d0), SFOOT + 4 * SRISE), (*at(u1, d1), SFOOT + SRISE)], h=.87, r=.021, mat=RAIL, posts=[0, .85, 1.72], end=.28)


def walk_east(b):
    """Walk between the two buildings: a flight of seven and one of six risers, a rising landing between them, a stone wall with a sloping top along the bed in the north."""
    P = lambda x, y: np.array(L(x, y)); zl = lambda x: Z1 + 7 * R1 + (Z2 - Z1 - 7 * R1) * (x - (X1 + 6 * CRUN)) / (X2 - X1 - 6 * CRUN)
    for x0, z0, n, r in ((X1, Z1, 7, R1), (X2, Z2, 6, R2)): flight(b, [[P(x0 + k * CRUN, YN), P(x0 + k * CRUN, YS)] for k in range(n - 1, -1, -1)], z0 + n * r, r, mat=STEP, tint=118); paved(b, [P(x0, YS), P(x0 + (n - 1) * CRUN, YS), P(x0 + (n - 1) * CRUN, YN), P(x0, YN)])
    x0, x1 = X1 + 6 * CRUN, X2
    for r, z in (([P(x0, YS), P(x1, YS), P(x1, YN), P(x0, YN)], (zl(x0), zl(x1))), ([P(X2 + 5 * CRUN, YS), P(X2 + 5 * CRUN + 2.4, YS), P(X2 + 5 * CRUN + 2.4, YN), P(X2 + 5 * CRUN, YN)], (Z2 + 6 * R2, Z2 + 6 * R2 + .03))):
        q = [(*r[0], z[0]), (*r[1], z[1]), (*r[2], z[1]), (*r[3], z[0])]; b.poly(q, "walk_concrete", lod=MID); b.collide_quad(*q); paved(b, r); [b.quad((*u[:2], u[2] - .3), (*v[:2], v[2] - .3), v, u, "walk_concrete", lod=MID) for u, v in ((q[0], q[1]), *(((q[1], q[2]), (q[2], q[3])) if r[1][0] > P(X2 + 3, 0)[0] else ()))]
    stone_wall(b, [P(x, YN + .20) for x in (206.55, 208.37, 210.2, 213.0, 215.0, 216.75)], [10.29, 11.12, 11.13, 11.25, 11.45, 11.66], thick=.36, cap=.13, over=.022, seed=71, tol=.02, split=True); stone_wall(b, [P(216.78, YN + .20), P(219.2, YN + .20)], [11.72, 12.62], thick=.36, cap=.13, over=.022, seed=72, split=True)
    for x0, z0, n, r in ((X1, Z1, 7, R1), (X2, Z2, 6, R2)):                                         # narrow kerb in the south, rails on both sides
        a, c = P(x0 - .1, YS - .09), P(x0 + (n - 1) * CRUN + .1, YS - .09); stone_wall(b, [a, c], [z0 + r + .08, z0 + n * r + .10], thick=.16, cap=.08, over=.01, seed=73 + n, split=True)
        for y in (YN - .16, YS + .16): q0, q1 = P(x0, y), P(x0 + (n - 1) * CRUN, y); b.handrail([(*q0, z0 + r), (*q1, z0 + n * r)], h=.88, r=.021, mat=RAIL, posts=[.05, (n - 1) * .2, (n - 1) * .395 - .05], end=.28)


def tree_bed(b):
    """Round bed of pine straw in the plaza, a tree stands in it."""
    x, y = L(203.1, 370.5); z = float(low(x, y)[0])
    with b.at(x, y, z) as p: p.revolve(Profile(1.27, -.30).to(1.25, -.02).to(1.20, .012).to(.95, .05).to(.5, .085).to(0, .10), "mulch_pine", n=(28, 12, 6), caps=False)
    paved(b, circ(1.22, np.arange(0, 360, 30), (x, y)))


def solid(b):
    """What stops the visitor: the walls of the fountain, their tops as places to sit and stand, and a floor in both basins a foot under water. One may climb in."""
    a = np.linspace(A0, 180 - A0, 9); O, I = circ(RO, a), circ(RI, a); wall = lambda q, z0, z1: [b.collide_quad((*u, z0), (*v, z0), (*v, z1), (*u, z1)) for u, v in zip(q[:-1], q[1:])]
    def piece(o, i, z, w): wall(o, 9.2, z); wall(i[::-1], w, z); [b.collide_quad((*o[k], z), (*o[k + 1], z), (*i[k + 1], z), (*i[k], z)) for k in range(len(o) - 1)]
    piece(O, I, T1, UP - .3); x = np.linspace(-5.33, 5.33, 5); piece(rim(RR, x), rim(RR - RW_, x * .986), T4, LOW - .3)
    for o, i, e in ((*EAST, 1), (*WEST, -1)):
        o, i = np.array(o), np.array(i)
        if e > 0: piece(o[[2, 3]], i[[1, 2]], T2, LOW - .3); piece(o[[1, 2]], i[[0, 1]], T3, LOW - .3)
        else: piece(o[[0, 1]], i[[0, 1]], T2, LOW - .3); piece(o[[1, 2]], i[[1, 2]], T3, LOW - .3)
    x = np.linspace(-4.3, 4.3, 5); w = bend(ROWS[0][0] + .1, x); wall(w, LOW - .3, UP - .02); q = np.vstack([circ(RI, np.linspace(A0 + 4, 176 - A0, 7)), w]); b.collide(np.c_[q, np.full(len(q), UP - .3)], earcut2([q]))
    q = np.vstack([rim(RR - RW_, np.linspace(-5.1, 5.1, 5)), [(4.8, .58)], w[::-1], [(-4.8, .58)]]); b.collide(np.c_[q, np.full(len(q), LOW - .3)], earcut2([q]))
    r = np.array(Polygon(OUTLINE).simplify(.08).exterior.coords)[:-1]; r = np.array(ccw(r)); n = len(r); P_ = np.vstack([np.c_[r, np.full(n, 9.2)], np.c_[r, np.full(n, 10.3)]]); t = earcut2([r]); b.shadow(P_, np.vstack([t + n, t[:, ::-1], *[[(k, (k + 1) % n, (k + 1) % n + n), (k, (k + 1) % n + n, k + n)] for k in range(n)]]))


def build(view=False):
    """view: a copy for dev/building.html (slug _lawley-fountain) with the drawn ground cut out below everything that the model paves."""
    b = Building("_" * view + "lawley-fountain", "Lawley Fountain", osm=[], origin=tuple(ORIGIN), angle=ANGLE, floors=(9.87,)); b.services = None
    fountain(b); water(b); paving(b); stairs(b); short_steps(b); walk_east(b); tree_bed(b); solid(b)
    b.pit(Polygon(OUTLINE).buffer(-.045).exterior.coords[:-1], 9.3)
    b.foot_ok(12, "a fountain, stairs and garden walls: there is no door")
    for t in ("Lawley Fountain: the low round seat wall north of the walk (photographs of 2007 and about 2011) does not appear in the lidar of 2018 and is left out.",
              "Lawley Fountain: the landings of the big stair, the kerbs and rails on the south side of the walk to the east and the west end of the short steps beside the basin are not visible on any photograph.",
              "Lawley Fountain: the names cut into the flags of the plaza are not drawn."): b.note(t)
    if view: [b.pit(b.local(np.array(r)), 5) for r in b.paving]
    return b


if __name__ == "__main__": build("--view" in sys.argv).save(budget=(30000, 5000, 1200), check="--check" in sys.argv)
