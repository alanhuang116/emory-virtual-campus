"""Skyway over Clifton Road (OSM ways 40543943 and 1081976392): the glass bridge between Emory University Hospital and the hospital tower of 2017.

Over the road it is one box of two storeys. At its west end they part: the lower storey bends north into the glass gallery along the hospital's driveway (a model of its own,
hospital-gallery), the upper one swings on in a free curve to the hospital's lift block, which belongs to this file.

MEASURED. Plan and roof heights: lidar of 2023 (roof edges, columns, block). Rhythm of the glass, floors, ledges, soffits, columns, signs: worked out from five photographs of the building's
opening (from the south, south-west, north-east, at dusk) with cameras fitted to the lidar; two photographs agree within 10 to 20 cm. SEEN: tubes of the trusses, form of the white edges and
of the fins, joints of the soffit, signs, louvres and window band of the block. The north side has a rhythm of its own, measured on the picture taken at dusk from x = 312 to the tower; GUESSED:
its western part (equal steps up to the corner), the block's sides that no photograph shows and
the left half of its south front, depth of the sign boxes. The shield between the two signs is left out on purpose (no emblems in this project).
Roofs: heights from the lidar, colours from the aerial of 2025; joints, dirt and drains stand in tools/buildings/roofs/clifton-skyway.json.

Frame: metres east and north of the campus point (300, 100), heights above 280 m as everywhere. The panes of the game are opaque: the tubes of the truss (0.6 m behind the glass), handrails and floor
edges are drawn a few centimetres in front of them, at the height where one sees them from the road; the rest of the inside is painted by the glass shader (see _skyways.py)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _skyways import *

O = np.array([300.0, 100.0]); TOWER = os.path.exists(os.path.join(ROOT, ".cache", "buildings", "hospital-tower.npz"))   # without the tower's model the plain stand-in begins 9 m farther east
line = lambda *v: (lambda x: np.interp(x, v[0::2], v[1::2])); BLOCK, CEIL = "stucco_greige", "plaster_ceiling"; TOP = dict(mat="roof_tpo", tint=140)      # white membrane, 221 215 202 to 227 219 203 in the aerial of 2025
b = Building("clifton-skyway", "Skyway over Clifton Road", osm=("way/40543943", "way/1081976392"), origin=O, angle=0.0); b.services = None; stand(b)
b.foot_ok(7, "a bridge: its floors hang over the road"); b.foot_ok(12, "a bridge: its walls end over the road")

# ---------------------------------------------------------------------------------------------- heights over x (campus metres)
ROOF = line(270, 20.50, 284, 20.52, 289, 20.58, 295, 20.67, 301, 20.72, 307, 20.79, 313, 20.84, 319, 20.90, 325, 20.96, 331, 21.05, 336, 21.15, 345, 21.30)
UT = line(271.6, 19.10, 274, 19.14, 276.7, 19.25, 281.6, 19.35, 286.2, 19.39, 289.7, 19.44, 294.3, 19.51, 296.9, 19.57, 302.2, 19.63, 308, 19.68, 314, 19.76, 320.5, 19.83, 327.5, 19.88, 333.5, 19.94, 344.3, 20.05)       # dark transoms of the upper storey, below the roof ...
LT = line(271.6, 15.03, 274, 15.09, 276.7, 15.22, 280.5, 15.30, 283.9, 15.40, 287.4, 15.53, 289.7, 15.63, 293.2, 15.79, 295.5, 15.88, 298.8, 16.02, 305.5, 16.24, 308, 16.33, 314, 16.52, 321, 16.76, 327.5, 17.00, 333.5, 17.24, 344.3, 17.62)   # ... and at its floor
SHELF = line(271.6, 14.35, 275, 14.40, 278.5, 14.47, 281, 14.55, 285, 14.65, 287.5, 14.75, 291, 14.90, 293.7, 15.02, 296.5, 15.10, 302.2, 15.28, 308, 15.45, 314, 15.64, 321, 15.90, 326.3, 16.06, 332.3, 16.27, 344.3, 16.68)   # ledge under the upper storey; in the box the joint between the storeys
FLOOR1 = line(296.6, 11.69, 301, 11.80, 320.9, 12.36, 328.5, 12.50, 344.3, 12.62); FOOT1 = line(294.6, 10.99, 297, 11.07, 300, 11.20, 303, 11.30, 306, 11.42, 309, 11.53, 311, 11.60)                                       # transom at the floor of the lower storey, foot of the glass
UNDER = line(296.6, 10.816, 297.7, 10.85, 303, 10.98, 309, 11.06, 311, 11.08, 344.3, 11.12)                                                       # flat part of the ceiling over the road
ARM = line(0, 11.056, 2.2, 10.98, 10.1, 10.57, 12.3, 10.45, 20.5, 10.17)                                                                          # foot of the glass of the lower arm, by metres from the box
EDGE1, EDGE2 = 15.88, .05                                                                                                                         # white edge of the lower arm; of the main roof above ROOF

# ---------------------------------------------------------------------------------------------- the four glass fronts, points at the fins
mx = np.r_[296.61 + 1.1115 * np.arange(14), 311.06 + 1.1726 * np.arange(1, 17), 331.06, 332.29, 333.52, 335.12]; post = len(mx) - 1
mx = mx if TOWER else np.r_[mx, 336.27, 337.42, 338.57, 339.72, 340.87, 342.02, 343.17, 344.24]
mn = np.r_[np.linspace(296.61, 311.99, 13), 313.23, 314.48, 315.72, 316.97, 318.22, 319.46, 320.71, 322.03, 323.28, 324.51, 325.76, 326.99, 328.22, 329.46, 330.78, 332.11, 333.45, 335.12]; postn = len(mn) - 1      # the north side has wider panes
mn = mn if TOWER else np.r_[mn, mx[post + 1:]]
ys = lambda x: 101.22 - .0187 * (x - 311); MS, MN = np.c_[mx, ys(mx)], np.c_[mn, np.full(len(mn), 106.32)]
CU = [(271.61, 108.55), (272.02, 107.66), (272.58, 106.70), (273.23, 105.76), (273.82, 105.05), (274.44, 104.44), (275.13, 103.84), (275.89, 103.33), (276.67, 102.86), (277.50, 102.48), (278.35, 102.18), (279.23, 101.95), (280.32, 101.78),
      (281.45, 101.73), (282.62, 101.70), (283.76, 101.68), (284.92, 101.67), (286.09, 101.66), (287.26, 101.65), (288.44, 101.63), (289.55, 101.60), (290.71, 101.58), (291.95, 101.56), (293.18, 101.55), (294.29, 101.53), (295.47, 101.51)]
CL = [(283.95, 116.00), (284.31, 115.11), (284.73, 114.04), (285.16, 112.98), (285.57, 111.92), (285.99, 110.82), (286.41, 109.74), (286.89, 108.73), (287.32, 107.66), (287.81, 106.69), (288.17, 106.13), (288.54, 105.61), (288.97, 105.08),
      (289.55, 104.47), (290.19, 103.89), (290.88, 103.37), (291.57, 102.93), (292.34, 102.52), (293.14, 102.18), (293.96, 101.91), (294.87, 101.69), (295.68, 101.57)]
n0 = arc((281.36, 112.32), 6.0, -90, -153.83, 6); m0 = arc((297.0, 111.27), 4.95, -90, -157.5, 8); EAST = (288.51, 118.83)
S = Front(b, np.vstack([CU, MS]) - O); s0 = len(CU)                                                                                               # south: the curve, then the box
N = Front(b, np.vstack([MN[::-1], np.c_[np.linspace(296.61, 281.36, 14)[1:], np.full(13, 106.32)], n0[1:], space([n0[-1], (270.0, 122.1)], 12)[1:]]) - O); n1 = len(mn) - 1   # north: the box from east to west, then the curve
L = Front(b, np.vstack([CL, MS[:1]]) - O); M = Front(b, np.vstack([[(MN[1, 0], 106.32)], m0, space([m0[-1], EAST], 9)[1:]]) - O)                    # lower arm: south-west side, north-east side
xs, xn, xl, xm = (f.P[:, 0] + O[0] for f in (S, N, L, M)); lz = ARM(L.s[-1] - L.s); mz = ARM((M.s - M.s[0]) * 20.5 / (M.s[-1] - M.s[0])); mz[0] = FOOT1(xm[0])
kl = int(np.argmax(L.P[:, 1] < 6.32)) + 1                                                                                                          # from here on the lower arm runs under the upper storey

# ------------------------------------------------ glass
# nodes of the trusses, below and above in turn, found on two photographs (they agree when the truss stands 0.6 m behind the glass): x of the box, distances along the south curve
X = [296.7, 299.95, 303.3, 306.7, 310.0, 313.2, 316.5, 319.8, 323.1, 326.4, 329.6, 332.2, 334.6] + ([] if TOWER else [337.7, 341.0, 343.9]); CURVE = [.3, 1.9, 4.1, 5.9, 8.0, 9.8, 11.8, 13.5, 15.4, 17.2, 19.0, 20.8, 22.7, 24.3, 26.1, 27.7]
node = lambda F, x, v: np.interp(v, x[np.argsort(x)], F.s[np.argsort(x)]); nb_curve = np.linspace(N.s[n1], N.s[-1], 15); arm = {id(F): np.linspace(F.s[0], F.s[-1], 2 * int(round((F.s[-1] - F.s[0]) / 3.4)) + 1) for F in (L, M)}
top = lambda x: ROOF(x) + EDGE2 - .27; e1 = EDGE1 - .27; BIG, LOW, ARM_ROOM = 64, 128, 0                                                            # rooms for the shader: upper storey with its white partition, lower storey of the box, lower arm
for F, x, i0, i1, c0, c1, nodes in ((S, xs, s0, S.N - 1, 0, s0, CURVE), (N, xn, 0, n1 - 1, n1 - 1, N.N - 1, nb_curve)):
    f2, f1 = LT(x), FLOOR1(x); box = np.sort(node(F, x, X[0::2])); F.glaze([FOOT1(x), f1, SHELF(x)], "bv", [f1 - 2.6, f1], LOW, i0, i1, bays=box); F.glaze([SHELF(x), f2, UT(x), top(x)], "dvu", [f2 - 2.6, f2, f2], BIG, i0, i1, bays=box); F.glaze([SHELF(x), f2, UT(x), top(x)], "dvu", [f2 - 2.6, f2, f2], BIG, c0, c1, bays=nodes[0::2])
tl = np.where(np.arange(L.N) < kl, e1, SHELF(xl) - .20); tl[-1] = SHELF(296.6)
for F, f, t in ((L, lz, tl), (M, mz, np.full(M.N, e1))): F.glaze([f, f + .78, np.minimum(e1 - .75, t), t], "bvu", [f - 1.8, f + .78, f + .78], ARM_ROOM, bays=arm[id(F)][0::2])

# ------------------------------------------------ white fins, edges, ledges
W = lambda F, i, z0, z1, w, a0=0.0, a1=.17: F.b.box(-w / 2, w / 2, 0, 1, 0, 1, WHITE)
S.fins(FOOT1(xs), top(xs), np.setdiff1d(np.arange(s0, S.N), [s0 + post]), far=3); S.fins(SHELF(xs), top(xs), np.arange(1, s0), far=3); N.fins(FOOT1(xn), top(xn), np.setdiff1d(np.arange(0, n1), [n1 - postn]), far=3); N.fins(np.where(xn > 287.5, EDGE1 - .1, SHELF(xn)), top(xn), np.arange(n1, N.N - 1), far=3)
L.fins(lz, tl, np.arange(1, L.N - 1), far=3); M.fins(mz, np.full(M.N, e1), np.arange(1, M.N - 1), far=3)
for F, i, f, t, w in ((S, 0, SHELF(xs), top(xs), .16), (S, s0 + post, FOOT1(xs), top(xs), .22), (N, n1 - postn, FOOT1(xn), top(xn), .22), (L, 0, lz, tl, .20), (M, M.N - 1, mz, np.full(M.N, e1), .20)):   # broad posts: at the block, at the joint with the tower, at the gallery
    F.fins(f, t, [i], w=w, a0=-.05, a1=.18, flange=0, lod=MID)
for F, x, i0, i1, c0, c1 in ((S, xs, s0, S.N - 1, 0, s0), (N, xn, 0, n1 - 1, int(np.argmax(xn < 287.0)), N.N - 1)):
    F.edge(ROOF_EDGE, ROOF(x) + EDGE2); F.edge(FOOT, FOOT1(x), i0=i0, i1=i1, ends=(F is N, F is S)); F.edge(FOOT, SHELF(x), i0=c0, i1=c1)
    F.edge([(-.50, 0), (-.02, 0)], FOOT1(x), mat=CEIL, i0=i0, i1=i1, ends=(False, False), dz=lambda A, H, K, x=x: (A, np.c_[UNDER(x[K]) - FOOT1(x[K]), np.full(len(K), -.235)]))
b.quad([*L.P[0], lz[0] - .2], [*L.P[0], EDGE1 - .1], [*M.P[-1], EDGE1 - .1], [*M.P[-1], mz[-1] - .2], CEIL, lod=ALL)                                      # end wall towards the gallery, hidden when the gallery stands
L.edge(ROOF_EDGE, np.full(L.N, EDGE1), i1=kl); M.edge(ROOF_EDGE, np.full(M.N, EDGE1)); L.edge(FOOT, lz, ends=(True, False)); M.edge(FOOT, mz, ends=(False, True))

# ------------------------------------------------ roofs and ceilings
inner = lambda F, d, I: F.P[I] - F.m[I] * d
iS, iN, iL, iM = np.arange(S.N), np.arange(N.N), np.arange(L.N), np.arange(M.N); loc = lambda *p: np.array(p, float) - O
A = lambda u, v: np.array([234.3, 233.1]) + u * np.array([.44104, -.89749]) + v * np.array([.89749, .44104]) - O                                     # frame of the hospital: u along the street, v towards it
back = [A(115.35, -17.0), A(115.35, -21.7), A(127.9, -21.7)]
up = lambda P, f, d=0.0: np.c_[P, f(P[:, 0] + O[0]) + d]; nb = N.P[:n1 + 1][::-1]; nm = N.m[:n1 + 1][::-1]; nx = np.c_[mx, np.full(len(mx), 106.32)] - O                  # north front of the box, from west to east like the south front; nx: its line opposite the points of the south front
deck(b, up(inner(S, .2, iS[s0:]), ROOF, -.03), up(nx - [0, .2], ROOF, -.03), **TOP)
R = np.vstack([inner(S, .2, iS[:s0 + 1]), inner(N, .2, iN[n1:]), back]); lid(b, R, ROOF(R[:, 0] + O[0]) - .03, **TOP)
R = np.vstack([inner(L, .2, iL[:kl]), [loc(288.1, 106.2), loc(297.7, 106.2)], inner(M, .2, iM[1:])]); lid(b, R, np.full(len(R), 15.78), **TOP)
def ruled(F, i, G, j, d=.36):
    """The strip between the points i of one front and the opposite line of another one: the same share of both lengths. Returns the points on both sides."""
    P, Q = inner(F, d, i), inner(G, d, j); f = lambda R: np.r_[0, np.cumsum(np.hypot(*np.diff(R, axis=0).T))]; s, t = f(P), f(Q); s = s / s[-1] * t[-1]; return P, np.c_[np.interp(s, t, Q[:, 0]), np.interp(s, t, Q[:, 1])]


low = lambda P: up(P, lambda x: SHELF(np.minimum(x, 296.5)), -.24); q = N.N - 1 - int(np.argmax((np.hypot(*(N.P - A(127.9, -17.05)).T) < .62)[::-1]))        # the point of the north front opposite the corner of the block
high_ceiling = tuple(map(low, ruled(S, iS[:s0 + 1], N, iN[n1:q + 1][::-1]))); deck(b, high_ceiling[0], high_ceiling[1], CEIL, down=True)
R = np.vstack([low(inner(N, .36, iN[q:])), low(np.array([*back, inner(S, .36, 0)]))]); lid(b, R[:, :2], R[:, 2], CEIL, down=True)                      # over the louvres
deck(b, up(inner(S, .5, iS[s0:]), UNDER), up(nx - [0, .5], UNDER), CEIL, down=True)
R = np.vstack([inner(L, .36, iL), nb[:2] - nm[:2] * .5, inner(M, .36, iM)]); arm_ceiling = lid(b, R, np.r_[lz - .24, UNDER(mn[:2]), mz - .24], CEIL, down=True)


def seam(p, q, height, w=.022, d=.012):
    """Open joint of a ceiling: a dark line a little below it, from p to q; height: the ceiling."""
    p, q = np.asarray(p, float), np.asarray(q, float); L = np.hypot(*(q - p)); t = (q - p) / L; m = np.array([-t[1], t[0]]) * w / 2; T = np.linspace(0, 1, max(2, int(L / .6) + 1)); C = p + (q - p) * T[:, None]; z = np.array([height(c) for c in C]) - d
    k = thin(np.c_[T * L, np.zeros(len(T)), z], np.array([99, 99, .004])); b.grid(np.stack([np.c_[C[k] + m, z[k]], np.c_[C[k] - m, z[k]]], 1), LINE, lod=FINE)


from shapely.geometry import LineString
flat = lambda p: float(UNDER(p[0] + O[0]))
for i in range(s0 + 2, S.N - 1, 2): x = S.P[i, 0]; seam((x, S.P[i, 1] + .5), (x, 5.82), flat)                                                        # ceiling of the box: across at every second fin and once lengthwise
for a, c in zip((296.9, 303, 309, 311), (303, 309, 311, mx[-1])): seam((a - 300, 3.9), (c - 300, 3.9), flat)
for i in range(2, s0 - 8, 2): p, c = high_ceiling[0][i], high_ceiling[1][i]; seam(p[:2], c[:2], lambda k, p=p, c=c: p[2] + (c[2] - p[2]) * np.hypot(*(k - p[:2])) / np.hypot(*(c - p)[:2]))       # of the curve
f = LineString(M.P - M.m * .36)
for i in range(3, kl + 3, 3):                                                                                                                      # of the lower arm
    p = inner(L, .36, i); c = LineString([p, L.P[i] - L.m[i] * 12]).intersection(f)
    if not c.is_empty: g = [np.array(k.coords)[0] for k in getattr(c, "geoms", [c])]; seam(p, min(g, key=lambda k: np.hypot(*(k - p))), arm_ceiling)

# ------------------------------------------------ what one sees through the glass: tubes of the trusses, floors, handrails, lamps
rail = lambda F, a, c, f: (F.bands([(a, c)], f + .86, .035, "aluminium"), F.bands([(s, s + .03) for s in np.arange(a + 1.1, c - .2, 2.35)], f + .1, .76, "aluminium"))
rows = lambda S: [(a - 1.15, a + 1.15) for a in S[2:-1:2]]                                                                                         # lamps hang where the truss comes down
for F, x, I in ((S, xs, np.arange(s0, S.N)), (N, xn, np.arange(0, n1))):                                                                           # the box
    nd = node(F, x, X); hi = UT(x) + .33; F.zigzag(nd, FLOOR1(x) + .06, hi, w=.25); a, c = sorted((float(node(F, x, 296.61)), float(node(F, x, mx[-1])))); w = [(a, c)]; k = np.sort(nd)
    e = float(node(F, x, 296.80)); F.tube(e, F.x(e, FLOOR1(x)), e, F.x(e, hi), w=.25)                                                                  # upright at the west end of the box
    F.tube(a, F.x(a, hi), c, F.x(c, hi), w=.30); F.bands(w, FLOOR1(x) + .01, .09, TUBE, lod=MID); rail(F, a, c, FLOOR1(x)); F.bands([(s, s + .03) for s in np.arange(a + 1.1, c - .2, 2.35)], LT(x) + .02, .70, "aluminium"); F.bands(w, (SHELF(x) + LT(x)) / 2, .035, LINE)
    F.lamps([(s - 2.2, s + 2.2) for s in k[2:-1:2]], UT(x) - .10); F.lamps([(s - 2.2, s + 2.2) for s in k[2:-1:2]], SHELF(x) - .10)
for F, x, nd in ((S, xs, CURVE), (N, xn, nb_curve)):                                                                                               # the curves
    hi = UT(x) + .28; w = [(nd[0], nd[-1])]; F.zigzag(nd, LT(x) - .08, hi, w=.25); F.bands(w, hi - .15, .30, TUBE, a=.012, lod=MID); F.bands(w, (SHELF(x) + LT(x)) / 2, .035, LINE); F.bands([(s, s + .03) for s in np.arange(nd[0] + .9, nd[-1], 2.35)], LT(x) + .02, .70, "aluminium"); F.lamps(rows(nd), UT(x) - .10)
for F, f in ((L, lz), (M, mz)):                                                                                                                    # the lower arm
    nd = arm[id(F)]; w = [(nd[0], nd[-1])]; F.zigzag(nd, f + .84, np.full(F.N, e1 - .45), w=.24); F.bands(w, np.full(F.N, e1 - .60), .30, TUBE, a=.012, lod=MID); F.bands(w, f + .79, .09, TUBE, lod=MID); rail(F, *w[0], f + .78); F.lamps(rows(nd), np.full(F.N, e1 - .85))

# ------------------------------------------------ columns
# axes fitted to two or three photographs each: (foot, its height, head, height of the head, top of the plinth)
for f, zf, h, zh, zt in (((329.68, 103.95), 7.0, (329.62, 105.28), 11.10, 7.40), ((329.72, 103.05), 7.0, (329.78, 101.71), 11.10, 7.40), ((296.72, 104.25), 5.2, (296.72, 105.62), 10.53, 6.60), ((296.71, 103.74), 5.2, (296.65, 102.27), 10.53, 6.60),
                         ((287.75, 117.29), 5.9, (288.68, 117.80), 9.95, 6.60), ((286.71, 116.81), 5.9, (285.41, 116.23), 9.95, 6.60), ((275.24, 107.80), 3.3, (273.36, 107.30), 14.12, 3.70), ((275.87, 108.53), 3.3, (276.24, 108.69), 14.15, 3.70)):
    column(b, loc(*f), [*loc(*h), zh], ground=zt - .05, low=zf, sink=.25)
for c, az, size, zt, e in (((329.70, 103.50), 0, (2.35, 1.10), 7.40, .14), ((296.70, 103.95), 0, (2.40, 1.10), 6.60, .30), ((287.20, 117.04), 65, (2.40, 1.10), 6.60, .02), ((275.55, 108.15), 45, (2.10, 1.10), 3.70, .02)): plinth(b, loc(*c), az, size, zt, e)
plinth(b, loc(287.20, 117.04), 65, (3.10, 1.80), 6.22, .02)                                                                                         # lower step of the plinth at the gallery
b.box(-3.68, -2.92, 1.66, 6.14, 10.51, 10.95, "paint_white", tint=112, skip="T", bevel=0, lod=MID)                                                               # beam between the western pair and the ceiling

# ------------------------------------------------ signs
def disc(p, x, z, r, mat, y, n=24, lod=FINE):
    t = np.radians(np.arange(n) * 360 / n); p.poly(np.c_[x + r * np.cos(t), np.full(n, y), z + r * np.sin(t)], mat, lod=lod)
def arrow(p, x, z, r, way, mat, y, w=.055):
    """Arrow in a disc: shaft and two barbs."""
    for q in ([(-.62, -.5 * w / r), (.58, -.5 * w / r), (.58, .5 * w / r), (-.62, .5 * w / r)], [(.70, 0), (.12, .58), (.12 - 1.0 * w / r, .58 - .35 * w / r), (.70 - 1.45 * w / r, 0)], [(.70, 0), (.70 - 1.45 * w / r, 0), (.12 - 1.0 * w / r, -.58 + .35 * w / r), (.12, -.58)]):
        q = np.array(q) * [way * r, r]; q = q if way > 0 else q[::-1]; p.poly(np.c_[x + q[:, 0], np.full(4, y), z + q[:, 1]], mat, lod=FINE)
def sign(p, fields):
    """Blue box 18.35 m long and .85 m high, its front in the plane y = 0, with fields standing 10 cm proud."""
    p.box(0, 18.35, 0, .16, 0, .82, "paint_hospital", bevel=0, lod=MID); p.quad((0, 0, 0), (18.35, 0, 0), (18.35, 0, .82), (0, 0, .82), "paint_hospital", lod=FAR); p.box(-.03, 18.38, -.13, .19, .82, .86, "paint_cream", bevel=0, lod=MID)
    for x in np.arange(.7, 18, 2.35): p.box(x, x + .06, .16, .44, .10, .18, "metal_panel_dark", bevel=0, lod=FINE); p.box(x, x + .06, .16, .44, .62, .70, "metal_panel_dark", bevel=0, lod=FINE)
    for x0, x1, mat, tint, text, a, c, h, marks in fields:
        p.box(x0, x1, -.10, 0, 0, .82, mat, tint=tint, skip="B", bevel=0, lod=MID); p.quad((x0, -.10, 0), (x1, -.10, 0), (x1, -.10, .82), (x0, -.10, .82), mat, tint=tint, lod=FAR); p.letters(text, h, WHITE, x=(a + c) / 2, z=.41 - h / 2, y=-.112, font="DejaVu Sans", weight="bold", width=c - a)
        for kind, x in marks:
            disc(p, x, .41, .277, "spandrel_teal" if kind == "P" else WHITE, -.108)
            if kind == "P": p.letters("P", .30, WHITE, x=x + .01, z=.26, y=-.122, font="DejaVu Sans", weight="bold")
            else: arrow(p, x, .41, .277, 1 if kind == ">" else -1, "paint_hospital", -.120)
RED, BLUE = ("paint_signal_red", None), ("paint_hospital", None)
with b.at(2.0, ys(302.0) - 100 - .45, 11.93, rot=np.degrees(np.arctan(-.0187))) as p: sign(p, [(0, 5.80, *RED, "ADULT EMERGENCY", 1.09, 4.90, .29, [("<", .63)]), (12.60, 18.35, *BLUE, "Clinic & Hospital Parking", 13.01, 16.55, .27, [("P", 17.01), (">", 17.75)])])
with b.at(20.35, 6.32 + .45, 11.93, rot=180) as p: sign(p, [(0, 5.75, *BLUE, "Clinic & Hospital Parking", 1.80, 5.34, .27, [("<", .60), ("P", 1.34)]), (12.55, 18.35, *RED, "ADULT EMERGENCY", 13.45, 17.26, .29, [(">", 17.72)])])

def name():
    """The word EMORY in pale film on the glass of the upper storey, north side: 19 m long and as high as the storey, read from the photographs taken from the air in June 2024 (not yet there in 2017; the south side is not
    known). Plain letters of the kit, one even grey instead of the film one half sees through."""
    from kit.classical import _glyphs
    G, (b0, b1), cap = _glyphs("EMORY", "STIXGeneral", "normal"); k = np.array([19.2 / (b1 - b0), 4.0 / cap]); turn = lambda q, way: q if (Polygon(q[:, [0, 2]]).exterior.is_ccw) == way else q[::-1]
    with b.at(21.05, 6.32, 0, rot=180) as p:
        for eps, tint, lod in ((.012, 255, FINE), (.05, 215, COARSE)):                                                                             # from farther away the same letters with fewer corners; near by the fins take light from them, so the paint is paler
            for g in G:
                r = [np.array(q.coords)[:-1] for q in (lambda h: [h.exterior, *h.interiors])(g.simplify(cap * eps))]; r = [(q - [b0, 0]) * k + [0, 15.72] for q in r]; on = [np.c_[q[:, 0], np.full(len(q), -.10), q[:, 1]] for q in r]
                p.poly(turn(on[0], True), "paint_white", tint=tint, holes=[turn(q, False) for q in on[1:]], lod=lod)


name()

# ------------------------------------------------ the lift block of the hospital at the west end
PL = [A(128.3, -29.9), A(127.75, -15.9), A(115.35, -15.9), A(115.35, -24.45), A(121.4, -24.45), A(121.4, -29.9)]; PH = [A(128.3, -29.9), A(127.97, -21.5), A(115.35, -21.5), A(115.35, -24.45), A(121.4, -24.45), A(121.4, -29.9)]
low = b.walls(PL, 14.125, mat=BLOCK, name="louvre block"); high = b.walls(PH, 22.90, 14.125, mat=BLOCK, name="lift block"); f = low[0]; v0 = f.u_of(*loc(264.50, 104.99))    # distances along the south front are counted from that point
pale = dict(mat=BLOCK, frame=.02, depth=.10, use="office", lod2=False); louvre = Window(2.58, 2.90, Louver(pitch=.115, mat=BLOCK), **pale); end = f.L - .03; c = v0 + 12.67
f.put(Window(end - c - .02, 2.90, Louver(pitch=.115, mat=BLOCK), **pale), (c + .02 + end) / 2, 10.97)
for k in range(4): f.put(louvre, c - 1.31 - 2.60 * k, 10.97)
glass = dict(mat="paint_white", frame=.035, depth=.08, glass="glass_curtain", use="lobby"); m0 = v0 + 12.46; u0 = m0 - 1.223 * 8 - .04
f.put(Window(end - u0, 1.62, Fixed(1, 1, stile=.012), div_x=[m0 - 1.223 * k - (u0 + end) / 2 for k in range(7, -1, -1)], mullion=.075, **glass), (u0 + end) / 2, 8.43)
with f.on(0, 0) as p:                                                                                                                               # thin transom, metal strips above and below the band of windows; two drain pipes and the dark strip beside the glass
    p.box(u0, end, .045, .075, 9.455, 9.485, LINE, skip="LR", bevel=0, lod=FINE); p.box(u0 - .1, f.L + .06, -.07, .0, 10.05, 10.09, "aluminium", skip="B", bevel=0, lod=FINE); p.box(u0 - .1, f.L + .06, -.09, .0, 8.36, 8.42, "aluminium", skip="B", bevel=0, lod=FINE)
    for u in (v0 + 7.35, v0 + 7.62): p.pipe([(u, .05, 14.75), (u, -.22, 14.70)], .028, "paint_grey", n=(8, 0, 0), lod=FINE)
    p.box(v0 + 7.80, v0 + 8.02, -.06, .0, 14.13, 20.55, "metal_panel_dark", skip="B", bevel=0, lod=MID)
def joints(F, zs, us=(), z0=0.0, z1=99.0):
    """Joints of the plaster panels: dark lines 2 cm wide, lying on the wall."""
    with F.on(0, 0) as p:
        for z in zs: p.quad((.02, -.012, z), (F.L - .02, -.012, z), (F.L - .02, -.012, z + .02), (.02, -.012, z + .02), "stucco_greige", tint=20, lod=FINE)
        for u in us: p.quad((u, -.012, z0), (u + .02, -.012, z0), (u + .02, -.012, z1), (u, -.012, z1), "stucco_greige", tint=20, lod=FINE)
for F in high: joints(F, (15.13, 19.07, 20.40), [u for u in np.arange(4.3, F.L - 1.5, 4.3)], 14.2, 22.8)
joints(f, (7.10,)); joints(f, (), (v0 + 8.64, v0 + 3.75), 10.10, 10.96); joints(f, (), (v0 + 8.86, v0 + 3.97), 7.12, 8.35)
for F in low[1], low[2]: joints(F, (7.10, 10.60), [u for u in np.arange(4.1, F.L - 1.5, 4.1)], 3.0, 14.0)
b.flat_roof(np.array(PL), 14.10, parapet=.0); high.band(22.84, P.flat(.08, .03), "aluminium")


def lift_top():
    """Top of the lift block in the frame u, v of the hospital (lidar of 2018, aerials of 2024 and 2025): white parapets .85 to 1.4 m wide with their tops at 22.9, a white roof at 22.15 over the lifts, beside
    the bridge a well under a grating at 22.1 (the laser goes through it down to 20.4) and from it a slot 0.75 m wide along the leg. A round white lid lies on the grating."""
    at = lambda q, z: [(*A(u, v), z) for u, v in q]; u0, u1, v0, v1, v2, v3 = 122.45, 127.25, -29.05, -25.30, -22.90, -23.65; u2 = 115.45
    hole = [(u0, v0), (u1, v0), (u1, v2), (u2, v2), (u2, v3), (u0, v3)]; b.poly([(*p, 22.92) for p in PH], TOP["mat"], tint=120, holes=[at(hole[::-1], 22.92)])
    side = lambda q, z0, z1, mat, **k: [b.quad(*at([p], z0), *at([c], z0), *at([c], z1), *at([p], z1), mat, **k) for p, c in zip(q[:-1], q[1:])]
    side([(u1, v1), (u1, v0), (u0, v0), (u0, v1)], 22.15, 22.92, TOP["mat"], tint=110); side([(u0, v2), (u1, v2), (u1, v1)], 22.08, 22.92, BLOCK); side([(u0, v3), (u2, v3), (u2, v2), (u0, v2)], 20.45, 22.92, BLOCK); side([(u0, v1), (u0, v3)], 22.08, 22.92, BLOCK)
    b.poly(at([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], 22.15), **TOP); b.poly(at([(u0, v1), (u1, v1), (u1, v2), (u0, v2)], 22.08), "grating", tint=0); b.poly(at([(u2, v3), (u0, v3), (u0, v2), (u2, v2)], 20.45), "roof_membrane_grey", tint=0); side([(u0, v3), (u0, v2)][::-1], 20.45, 22.08, BLOCK)
    t = np.radians(np.arange(12) * 30); b.poly(at(np.c_[126.2 + .4 * np.cos(t), -24.7 + .4 * np.sin(t)], 22.13), "paint_white", lod=MID)


lift_top()

# ------------------------------------------------ shadow
def mass(R, z0, z1):
    R = np.asarray(R, float); k = np.array(Polygon(R).simplify(.35).exterior.coords)[:-1]; j = [int(np.argmin(((R - p) ** 2).sum(1))) for p in k]; j = np.array(j); a = np.roll(R[j], -1, 0); j = j if (R[j][:, 0] * a[:, 1] - a[:, 0] * R[j][:, 1]).sum() > 0 else j[::-1]
    r, n = R[j], len(j); i = np.arange(n); q = (i + 1) % n; T = earcut2([r]); b.shadow(np.vstack([np.c_[r, np.broadcast_to(z0, len(R))[j]], np.c_[r, np.broadcast_to(z1, len(R))[j]]]), np.vstack([np.c_[i, q, q + n], np.c_[i, q + n, i + n], T + n, T[:, ::-1]]))
R = np.vstack([S.P[s0:], N.P[:n1]]); mass(R, UNDER(R[:, 0] + 300), ROOF(R[:, 0] + 300)); R = np.vstack([S.P[:s0 + 1], N.P[n1:], back]); mass(R, SHELF(np.minimum(R[:, 0] + 300, 296.5)) - .24, ROOF(R[:, 0] + 300)); mass(np.vstack([L.P, M.P]), np.r_[lz, mz] - .24, 15.85)

b.note("Skyway over Clifton Road: western third of the north side's rhythm; left half of the south front and the hidden sides of the lift block, depth of the sign boxes are guessed; the shield between the signs is left out")
if "--hold" in sys.argv: b.slug = "_" + b.slug
b.save(budget=(15000, 3000, 700), check="--check" in sys.argv)
