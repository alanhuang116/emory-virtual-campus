"""Glass gallery of Emory University Hospital on Clifton Road (2017): one glazed storey on round white columns above the covered driveway, in front of the south wing of 1922.
It carries on the lower arm of the skyway (centre_clifton_skyway.py) and ends at the centre block of 1945 (centre_hospital.py); both houses draw their own walls.

MEASURED. Roof edge, raised strip, flat roof, south end and skylight: lidar of 2023. Everything on the street side: photograph of the opening from the north-east (euhtower/027) with a camera
fitted to 71 points of hospital, eave and lidar outline (1 px); it gives one circular arc of about 415 m radius, 46 panes of 1.152 m, columns 0.9 m thick on a grid of 4.84 m, a second row of
0.4 m, wall with lamps 15.3 m behind the front, lobby across the driveway at its north end, signs, sliding door, white pier. SEEN: joints of the south end (euhtower/023), ceiling lamps, lamps
with their cones of light, tubes and lamps of the glazed storey (027 by day, 035 at dusk), granite walls beside the bank (their place: step in the lidar). GUESSED: pavement along the back wall, wall and doors inside the glazed storey.

Frame of the hospital: x along the street from its north corner (campus 234.3, 233.1), y towards the street, heights above 280 m. The driveway under the gallery is drawn here,
the ground of the map only begins at its edge."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _skyways import *
from _hospital_gravel import DARK, Shade, gravel

b = Building("hospital-gallery", "Glass gallery of Emory University Hospital", osm=(), origin=(234.3, 233.1), angle=-63.83); b.services = None; stand(b)
b.foot_ok(7, "a gallery on columns: its floor hangs over the driveway"); b.foot_ok(12, "the driveway under the gallery is part of this model")
CEIL, STEEL, MEMBRANE, TAN, GREIGE, PLASTER = "plaster_ceiling", "metal_panel_light", "roof_tpo", "stucco_tan", "stucco_greige", "stucco_white"      # roofing: daylight colours of the aerial of 2025, 224 216 200 for the sheet and 100 87 65 for the old gravel; its near infrared shows no plants
# brightness of the gravel (see _hospital_gravel.py): the aerial of 2025 up to y -9.5, behind that, where the eaves of the hospital cover it, the mean of the three obliques of 2024
OLD = Shade(80, -5.5, 2, ("mmlmmlklmoonnnoppolkln.", "kkiiiihijjkkkkkklkkiin.", "kiiikjjkklmmnnnnnnlkkmr", "ihiijkkkklmllmmmnonmkmq", "iiikkklmmllllmmnopomllp", "mooooopppqqqqqsssssnmkn"), gravels=DARK, top=108.6)
UNDER, F0, F1, TRANSOM, E1, EDGE, FLAT = 9.93, 10.17, 11.02, 14.79, 15.61, 15.88, 15.10            # underside, foot of the glass, line of the floor, upper transom, top of the glass, roof edge, gravel roof
grid = lambda k: 126.0 - 4.84 * k                                                                   # axes of the columns
line = lambda x: -.46 - (np.asarray(x, float) - 97.6) ** 2 / np.where(np.asarray(x, float) > 97.6, 648.0, 830.0)      # plan of the glass
WEST, EAST_IN, BACK, LOBBY_X, JOINT = -16.2, -4.36, -15.35, 87.28, 126.46                           # 10 cm before the brick wall of the south wing; inner edge of the raised roof; wall behind the driveway; front of the lobby; end of the skyway

# ------------------------------------------------ glazed storey
xs = np.r_[JOINT, 126.25, 125.10 - 1.1524 * np.arange(46)]; F = Front(b, np.c_[xs, line(xs)]); c = lambda z: np.full(F.N, float(z)); last = F.N - 1
S = lambda x: float(np.interp(-x, -xs, F.s)); low = 120.35 - 4.84 * np.arange(-1, 10)                 # where the tubes of the truss meet above the floor; lamps run over these places
F.glaze([c(F0), c(F1), c(TRANSOM), c(E1)], "bvb", [c(F0 - 1.8), c(F1), c(F1)], 128, use=HOUSE, bays=np.array([F.s[0], *map(S, low), F.s[-1]]))
for x in low:
    for s in (1, -1): F.tube(S(x + s * .08), F1 + .36, S(x + s * 2.17), TRANSOM - .06, .23) if SEE and 73.5 < x + s * 2.17 < JOINT - .1 else None
F.fins(c(F0), c(E1), np.arange(2, F.N)); F.fins(c(F0), c(E1), [1], w=.12, a0=-.05, a1=.18, flange=0, lod=MID)
F.edge(ROOF_EDGE, c(EDGE), ends=(False, True)); F.edge(FOOT, c(F0), ends=(False, True))
y0 = float(line(126.35)); b.box(126.33, 126.37, y0 - .02, y0 + .10, F0, E1, LINE, skip="TB", bevel=0, lod=FINE)                                                          # dark joint between skyway and gallery
with b.at(126.33, y0 + .29, 0, rot=-84.2) as p: p.box(0, .45, -.18, .18, 15.62, 15.98, WHITE, lod=FINE); p.box(.45, 5.6, -.16, .16, 15.76, 15.95, WHITE, skip="D", lod=FINE)      # its white cover, which runs back over the roof
F.lamps([(S(min(grid(k) + 1.15, 126.0)), S(grid(k) - 1.15)) for k in range(0, 11)], c(TRANSOM - .17))                                                 # tubes of light under the ceiling
b.box(71.55, 73.45, -1.78, -1.60, UNDER, 15.76, "paint_umber", skip="LFTD", bevel=0, lod=ALL)           # set-back piece between the last fin and the centre block
b.quad((xs[-1], float(line(xs[-1])), UNDER), (xs[-1], -1.60, UNDER), (xs[-1], -1.60, 15.76), (xs[-1], float(line(xs[-1])), 15.76), "paint_umber")          # and the end of the glazed storey beside it

for x0, x1 in ((71.4, 75.3), (75.3, 79.0)): y0_, y1_ = float(line(x0)), float(line(x1)); b.collide_quad((x0, y0_, 7.5), (x1, y1_, 7.5), (x1, y1_, 12.5), (x0, y0_, 12.5))          # nobody walks through the glass where the bank comes up to it

# ------------------------------------------------ south end: panel wall above the way out, from the skyway to the louvre block
P0, P1 = np.array([126.25, -15.86]), np.array([126.965, -7.14]); d = (P1 - P0) / np.hypot(*(P1 - P0)); L = float(np.hypot(*(P1 - P0))); up = 15.80
with b.at(P0[0], P0[1], 0, rot=np.degrees(np.arctan2(d[1], d[0]))) as p:                              # x along the wall, y = 0 its face, y < 0 outside
    p.quad((0, 0, UNDER), (L, 0, UNDER), (L, 0, up), (0, 0, up), GREIGE); p.quad((-.95, 0, 14.0), (0, 0, 14.0), (0, 0, up), (-.95, 0, up), GREIGE, lod=MID)
    p.box(-.95, L, -.05, .10, up - .02, up + .06, "aluminium", bevel=0, lod=MID); p.box(0, L, -.03, .06, UNDER - .05, UNDER + .02, "aluminium", bevel=0, lod=FINE)
    for z in (14.75, 10.90): p.quad((0, -.012, z), (L, -.012, z), (L, -.012, z + .02), (0, -.012, z + .02), GREIGE, tint=20, lod=FINE)
    for x in (L - 1.45, L - 3.85, L - 6.25): p.quad((x, -.012, UNDER + .02), (x + .02, -.012, UNDER + .02), (x + .02, -.012, up), (x, -.012, up), GREIGE, tint=20, lod=FINE)

# ------------------------------------------------ roofs
inner = lambda I, a: F.P[I] - F.m[I] * a
I = np.flatnonzero((xs < 122.1) & (xs > 78.4)); m = np.r_[122.1, xs[I], 78.4]; deck(b, np.c_[m, line(m) - .2, np.full(len(m), 15.85)], np.c_[m, np.full(len(m), EAST_IN), np.full(len(m), 15.72)], MEMBRANE, tint=136)
R = np.vstack([[(126.93, -7.14), (JOINT - .01, float(line(JOINT)) - .2)], inner(np.arange(1, I[0]), .2), [(122.1, float(line(122.1)) - .2), (122.1, EAST_IN), (123.6, -7.14)]]); lid(b, R, np.full(len(R), 15.82), MEMBRANE, tint=136)     # over the joint with the skyway
q = [(124.95, -16.75), (126.18, -16.75), (126.21, -15.86), (126.93, -7.14), (124.95, -7.14)]; lid(b, q, np.full(5, 15.78), MEMBRANE, tint=136)                              # parapet of the south end
R = np.vstack([[(78.4, float(line(78.4)) - .2)], inner(np.arange(I[-1] + 1, F.N), .2), [(72.9, -1.62), (72.3, -2.6), (78.4, -2.6)]]); lid(b, R, np.full(len(R), 15.76), MEMBRANE, tint=136)     # north end: a white strip along the edge
lid(b, [(78.4, -2.6), (72.3, -2.6), (72.9, -1.62), (71.55, -1.62), (71.55, WEST), (78.4, WEST)], np.full(6, 15.70), "roof_gravel_tan", tint=0); b.box(72.3, 78.4, -2.62, -2.58, 15.66, 15.78, MEMBRANE, bevel=0, lod=MID)          # and brown roofing round the skylight
R = [(78.4, WEST), (115.36, WEST), (115.36, -16.75), (124.95, -16.75), (124.95, -7.14), (123.6, -7.14), (122.1, EAST_IN), (78.4, EAST_IN)]; q = [(78.4, -14.1), (79.42, -14.1), (79.42, -5.1), (78.4, -5.1)]; gravel(b, R + q[::-1], FLAT, OLD); b.poly([(*r, FLAT) for r in q], "roof_membrane", tint=0)      # beside the skylight a pale flashing
for (xa, ya), (xe, ye), z in ((R[7], R[6], 15.72), (R[6], R[5], 15.82), (R[5], R[4], 15.82), (R[4], R[3], 15.78), (R[0], R[7], 15.76)):                               # upstands round the gravel
    b.quad((xa, ya, FLAT), (xe, ye, FLAT), (xe, ye, z), (xa, ya, z), STEEL)
b.box(78.4, 115.3, WEST - .04, WEST, FLAT, 15.42, STEEL, skip="FLRD", bevel=0, lod=FINE)
# skylight: a gable of glass, ridge across the building
xw, xr, xe, zr, ze, ya, ye = 71.75, 74.85, 78.05, 17.28, 15.98, -14.2, -5.0
b.box(xw - .06, xe + .12, ya - .10, ye + .10, 15.70, ze, WHITE, skip="D", bevel=0, lod=MID)
for (x0, z0), (x1, z1) in (((xe + .06, ze - .02), (xr, zr)), ((xr, zr), (xw - .06, ze - .02))): b.quad((x0, ya, z0), (x0, ye, z0), (x1, ye, z1), (x1, ya, z1), "glass_frosted")
for y, s in ((ye, 1), (ya, -1)):
    t = [(xe, y, ze), (xr, y, zr - .02), (xw, y, ze)]; b.poly(t[::-1] if s > 0 else t, "glass_frosted")
    for x in (xr, xr + 1.75, xr - 1.75): h = ze + (zr - ze) * (1 - abs(x - xr) / (xe - xr)) - .02; b.box(x - .035, x + .035, *sorted((y - s * .02, y + s * .04)), ze, h, WHITE, skip="B", bevel=0, lod=FINE)
    for g in ((xe + .06, xr), (xw - .06, xr)): b.pipe([(g[0], y + s * .02, ze), (g[1], y + s * .02, zr + .01)], .055, WHITE, n=(4, 3, 0), lod=MID)
b.pipe([(xr, ya, zr + .02), (xr, ye, zr + .02)], .06, WHITE, n=(5, 3, 0), lod=MID)
for y in np.linspace(ya, ye, 9)[1:-1]:
    for x, z in ((xe + .06, ze), (xw - .06, ze)): b.pipe([(x, y, z), (xr, y, zr + .01)], .035, WHITE, n=(4, 3, 0), lod=MID)

# ------------------------------------------------ driveway under the gallery
G = lambda x, y: b.ground(np.asarray(x, float), np.asarray(y, float)); us = np.r_[87.28, 89.9, np.arange(93, 125, 3.0), 126.2, 127.6, 127.95]; vs = np.array([BACK, -11.6, -7.0, -3.0, -.6, .70, .95])
WAY = np.r_[6.833, 6.714, 6.748, 6.672, 6.570, 6.407, 6.361, 6.343, 6.279, 6.225, 6.046, 5.833, 5.816, 5.742, np.minimum(G(us[-2:], [.9, .9]), 5.742)]      # height of the driveway along the building
way = lambda x: np.interp(x, us, WAY); Z = np.repeat(way(us)[:, None], len(vs), 1); X, Y = np.meshgrid(us, vs, indexing="ij"); T = G(X, Y)
Z[:, 4] = np.maximum(Z[:, 4], T[:, 4] + .03); Z[:, 5] = T[:, 5] + .03; Z[:, 6] = T[:, 6] - .04                                                                      # the last strip dives into the ground of the map
Z[-2, 1:6], Z[-1, 1:] = T[-2, 1:6] + .03, T[-1, 1:] - .04; Z[-2:, 0] = Z[-2, 1]
fx, fy = (q.ravel() for q in np.meshgrid(np.arange(87.4, 127.55, .25), np.r_[np.arange(-1.6, .66, .12), .69], indexing="ij")); ft = G(fx, fy) + .03; ci, cj = np.searchsorted(us, fx) - 1, np.searchsorted(vs, fy) - 1; wa, wb = (fx - us[ci]) / np.diff(us)[ci], (fy - vs[cj]) / np.diff(vs)[cj]
for _ in range(4):                                                                                  # the ground of the map must not come through between the rows
    low = ft - (np.where(wa > wb, Z[ci, cj] + wa * (Z[ci + 1, cj] - Z[ci, cj]) + wb * (Z[ci + 1, cj + 1] - Z[ci + 1, cj]), Z[ci, cj] + wb * (Z[ci, cj + 1] - Z[ci, cj]) + wa * (Z[ci + 1, cj + 1] - Z[ci, cj + 1])))
    up_ = np.zeros_like(Z); [np.maximum.at(up_, (ci + i, cj + j), np.maximum(low, 0)) for i in (0, 1) for j in (0, 1)]; up_[:, 6] = 0; up_[-1] = 0; Z += up_
LOW = -10.9                                                                                         # end of the low wall at the south-east corner: covers the pit in the drawn ground
# the same floor on a closer grid, at least 3 cm above the drawn ground everywhere: between the columns the ground has a ridge that is up to 9 cm higher than the driveway
u2 = np.unique(np.r_[us[:-1], (us[2:-3] + us[3:-2]) / 2, 125.3, 125.7, 126.6, 127.1, 127.66]); v2 = np.array([BACK, -12.6, LOW, -10.3, -9.6, -9.0, -8.3, -7.6, -6.4, -5.6, -4.8, -4.0, -3.0, -1.8, -.6, .70, .76]); jw = 2; r4 = int(np.flatnonzero(v2 == -.6)[0]); at_ = lambda A, x, y: (lambda i, j, p, q: (A[i, j] * (1 - p) + A[i + 1, j] * p) * (1 - q) + (A[i, j + 1] * (1 - p) + A[i + 1, j + 1] * p) * q)(*(lambda i, j: (i, j, (x - us[i]) / np.diff(us)[i], (y - vs[j]) / np.diff(vs)[j]))(np.clip(np.searchsorted(us, x, 'right') - 1, 0, len(us) - 2), np.clip(np.searchsorted(vs, y, 'right') - 1, 0, len(vs) - 2)))
X2, Y2 = np.meshgrid(u2, v2, indexing="ij"); Z2 = at_(Z, X2, Y2); Z2[:, -1] = G(u2, np.full(len(u2), .76)) - .10; Z2[-1] = G(np.full(len(v2), 127.66), v2) - .10; Z2[:-1, -2] = np.maximum(Z2[:-1, -2], G(u2[:-1], np.full(len(u2) - 1, .70)) + .03); start = Z2.copy()
fx, fy = (q.ravel() for q in np.meshgrid(np.r_[np.arange(87.30, 127.55, .2), 127.59], np.r_[np.arange(BACK + .02, .66, .17), .69], indexing="ij")); fe = np.stack(np.meshgrid(np.arange(124.5, 127.6, .07), np.arange(-12.5, -6.5, .07)), -1).reshape(-1, 2); fx, fy = np.r_[fx, fe[:, 0]], np.r_[fy, fe[:, 1]]; ft = G(fx, fy) + .03; ci, cj = np.searchsorted(u2, fx) - 1, np.searchsorted(v2, fy) - 1; wa, wb = (fx - u2[ci]) / np.diff(u2)[ci], (fy - v2[cj]) / np.diff(v2)[cj]
W4 = np.where(wa > wb, [1 - wa, wa - wb, wb, 0 * wa], [1 - wb, 0 * wa, wa, wb - wa]); N4 = np.array([(0, 0), (1, 0), (1, 1), (0, 1)])                                    # share of the four corners of its cell in the height of a point
for _ in range(60):                                                                                 # every corner rises by its share of what is missing, until nothing is
    low = np.maximum(ft - sum(W4[c] * Z2[ci + N4[c, 0], cj + N4[c, 1]] for c in range(4)), 0); up_ = np.zeros_like(Z2); [np.maximum.at(up_, (ci + N4[c, 0], cj + N4[c, 1]), low * W4[c] / np.maximum((W4 ** 2).sum(0), .25)) for c in range(4)]; up_[:, -1] = 0; up_[-1] = 0; Z2 += up_
    if low.max() < 5e-4: break
print("driveway: %d rounds, raised by up to %.3f m, still less than 3 cm above the ground by %.4f m" % (_ + 1, float((Z2 - start).max()), float(low.max())))
e = int(np.searchsorted(u2, 123.0))
for _ in range(3): P = Z2.copy(); Z2[e:-2, 1:-2] = np.maximum(P[e:-2, 1:-2], .4 * P[e:-2, 1:-2] + .15 * (P[e - 1:-3, 1:-2] + P[e + 1:-1, 1:-2] + P[e:-2, :-3] + P[e:-2, 2:-1]))      # at the south end the ground is uneven: fill the dents, no lumps in the asphalt
X2[-1, :jw + 1] = 127.80; Z2[-1, :jw + 1] = Z2[-2, :jw + 1]                                          # runs level into the low wall
Q = np.stack([X, Y, Z], -1); Q2 = np.stack([X2, Y2, Z2], -1); b.grid(Q2[1:], "asphalt", lod=FINE); b.grid(Q2[:2, r4:], "asphalt", lod=FINE); b.grid(Q2[:2, :r4 + 1], "walk_concrete", lod=FINE)      # pale strip before the lobby
# the edges toward the street and the south end go straight down into the drawn ground: a clean line where the asphalt ends
E = np.r_[Q2[:, -1], Q2[-1, -2:jw:-1]]; o = np.r_[np.repeat([[0, .5]], len(u2) - 1, 0), [[.5, .5]], np.repeat([[.5, 0]], len(v2) - 2 - jw, 0)]; O = np.c_[E[:, :2] + o * .06, E[:, 2] - .45]
b.grid(np.stack([E, O], 1), "asphalt", lod=MID)
k = np.flatnonzero(np.isin(u2, np.r_[us, 125.7, 127.66])); b.grid(Q2[np.ix_(k, np.searchsorted(v2, [BACK, -10.3, -9.0, -7.6, -4.8, -3.0, -.6, .70, .76]))], "asphalt", lod=(1,)); k = [0, 6, len(us) - 1]; b.grid(Q[np.ix_(k, [0, 4, 6])], "asphalt", lod=FAR)
k = np.searchsorted(u2, us[[0, 1, 2, 3, 4, 5, 7, 9, 11, 13, 14]]); j = np.searchsorted(v2, [BACK, -7.6, -4.8, -3.0, -.6, .70]); V = Q2[np.ix_(k, j)].copy(); V[..., 2] = np.minimum(V[..., 2], way(V[..., 0]) + .13); n, w = V.shape[:2]; b.collide(V.reshape(-1, 3), [t for i in range(n - 1) for q in range(w - 1) for t in ((i * w + q, (i + 1) * w + q, (i + 1) * w + q + 1), (i * w + q, (i + 1) * w + q + 1, i * w + q + 1))])
b.paving.append(np.round(b.campus(np.array([(87.3, BACK), (127.7, BACK), (127.7, .7), (87.3, .7)])), 2).tolist())
z = way(us[:-2]); m = us[:-2]; K = BACK + 1.45                                                       # pavement with a kerb along the wall
b.grid(np.stack([np.c_[m, np.full(len(m), K), z + .13], np.c_[m, np.full(len(m), BACK), z + .13]], 1), "walk_concrete", flip=True, lod=MID); b.grid(np.stack([np.c_[m, np.full(len(m), K), z - .05], np.c_[m, np.full(len(m), K), z + .13]], 1), "step_concrete", flip=True, lod=MID)
b.box(127.75, 128.02, -15.86, LOW, 3.0, 6.95, "concrete_smooth"); b.collide_box(127.7, 128.05, -15.9, LOW, 3.5, 7.0)                                    # low wall above the lower street

# ------------------------------------------------ ceiling with its lamps
R = np.vstack([inner(np.arange(0, F.N), .36), [(72.9, -1.62), (71.55, -1.62), (71.55, WEST), (115.3, WEST), (115.3, -15.86), (126.22, -15.86), (126.95, -7.14), (126.97, -6.74)]]); lid(b, R, np.full(len(R), UNDER), CEIL, down=True, lod=COARSE)
i = np.r_[0, np.arange(3, F.N, 3)]; i = np.r_[i[xs[i] > LOBBY_X + 1.5], 0]; v = np.array([BACK - .2, -12.5, -9.6, -7.0, -5.0, -3.4, 0]); m = np.r_[xs[i[:-1]], LOBBY_X]; X, Y = np.meshgrid(m, v, indexing="ij")      # from the skyway to the lobby, the light falls in from the front
X[0] = np.interp(v, [-15.86, -7.14, -6.74, -2.1], [126.22, 126.95, 126.97, JOINT]); Y[:, -1] = line(m) - .36; N_ = np.stack([X, Y, np.full(X.shape, UNDER)], -1); b.grid(N_, CEIL, uv=np.stack([X, -Y], -1), lod=FINE)
i = np.flatnonzero(xs < LOBBY_X)[::-1]; R = np.vstack([inner(i, .36), [(LOBBY_X, float(line(LOBBY_X)) - .36), (LOBBY_X, -2.7), (71.55, -2.7), (71.55, -1.62), (72.9, -1.62)]]); lid(b, R, np.full(len(R), UNDER), CEIL, down=True, lod=FINE)      # before the lobby
def seam(p, q, w=.022):
    p, q = np.asarray(p, float), np.asarray(q, float); t = (q - p) / np.hypot(*(q - p)); m = np.array([-t[1], t[0]]) * w / 2; z = UNDER - .012; b.quad((*(p + m), z), (*(q + m), z), (*(q - m), z), (*(p - m), z), LINE, lod=FINE)
for k in np.arange(.5, 11): x = grid(k); seam((x, float(line(x)) - .5), (x, BACK))
for y in (-4.45, -10.9): seam((126.1, y), (LOBBY_X, y))
for k in (1, 3, 5, 7):
    for y in (-4.45, -10.9):
        with b.at(grid(k), y, 0) as p: p.box(-.205, .205, -.205, .205, 9.67, UNDER, WHITE, skip="T", bevel=0, lod=FINE); p.box(-.20, .20, -.20, .20, 9.59, 9.67, LIGHT, skip="T", bevel=0, lod=FINE); p.mark("light", 0, 0, 9.5, d=(0, 0, -1), light="spot")

# ------------------------------------------------ columns
for x, y, r, n in [(grid(k), -2.0, .45, (22, 10, 3)) for k in (0, 2, 3, 4, 5, 6, 8)] + [(grid(0), -6.85, .45, (22, 10, 3))] + [(grid(k), -7.0, .20, (14, 6, 0)) for k in (2, 4, 6)]: column(b, (x, y), (x, y, UNDER), r=r, n=n, sink=.3, ground=float(way(x)))

# ------------------------------------------------ wall behind the driveway: tan panels; before each one a dark slot and a round pilaster; lamps, small plates, sign
z0 = 5.2; x1 = 126.24; WALL = dict(mat="stucco_taupe", tint=190)
b.quad((x1, BACK, z0), (LOBBY_X, BACK, z0), (LOBBY_X, BACK, UNDER + .01), (x1, BACK, UNDER + .01), **WALL, lod=COARSE); b.collide_box(LOBBY_X, x1, BACK - .5, BACK, 4.0, UNDER)
cuts = [x1] + [v for k in range(1, 9) for v in (grid(k) + .65, grid(k) + .15)] + [LOBBY_X]
for xa, xe_ in zip(cuts[0::2], cuts[1::2]): b.quad((xa, BACK, z0), (xe_, BACK, z0), (xe_, BACK, UNDER + .01), (xa, BACK, UNDER + .01), **WALL, lod=FINE)
b.quad((x1, BACK - .16, z0), (LOBBY_X, BACK - .16, z0), (LOBBY_X, BACK - .16, UNDER + .01), (x1, BACK - .16, UNDER + .01), "paint_umber", lod=FINE)
for k in range(1, 9): x = grid(k); b.pipe([(x + .31, BACK - .02, way(x) - .1), (x + .31, BACK - .02, UNDER + .02)], .165, "stucco_taupe", n=(12, 0, 0), lod=FINE, caps=False); b.quad(*[(x + .65, y, z) for y, z in ((BACK - .16, z0), (BACK, z0), (BACK, UNDER), (BACK - .16, UNDER))], "paint_umber", lod=FINE)
def cone(x):
    """Light of a lamp on the wall below it: paler plaster, brightest at the lamp, that fades into the wall at its sides and below."""
    q, t = np.array([-1.45, -1, -.5, 0, .5, 1, 1.45]), np.array([0, .22, .55, .80, 1.25]); Q, T = np.meshgrid(q, t, indexing="ij"); G_ = np.stack([x - Q * (.085 + .24 * T), np.full(Q.shape, BACK + .012), 9.03 - 1.30 * T], -1)
    for i in range(len(q) - 1):
        for j in range(len(t) - 1):
            I = [(i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j)]; core = 0 < i < 5 and j < 3; v = [((1 - .75 * abs(q[a]) ** 1.6) * (1 - t[c] / .80) * 255 if core else 190 + 65 * (abs(q[a]) < 1.2) * (t[c] < 1)) for a, c in I]
            b.emit([G_[a, c] for a, c in I], [(0, 1, 2), (0, 2, 3)], np.tile([0, 1.0, 0], (4, 1)), [(-G_[a, c, 0], G_[a, c, 2]) for a, c in I], "stucco_cream" if core else "stucco_taupe", tint=np.array(v), lod=FINE)
for k in range(0, 7):
    m = grid(k + .5) + .38
    for x in (m + 1.08, m - 1.08):
        with b.at(x, BACK, 0, rot=180) as p: p.box(-.13, .13, -.17, 0, 9.03, 9.34, "metal_taupe", skip="B", bevel=0, lod=FINE); p.quad((-.10, -.14, 9.025), (-.10, -.03, 9.025), (.10, -.03, 9.025), (.10, -.14, 9.025), LIGHT, lod=FINE)
        cone(x)
    b.quad((m + .14, BACK + .012, 8.42), (m - .14, BACK + .012, 8.42), (m - .14, BACK + .012, 8.70), (m + .14, BACK + .012, 8.70), "paint_charcoal", lod=FINE)
with b.at(89.91, BACK, 0, rot=180) as p:
    p.box(-1.65, 1.65, -.07, 0, 8.67, 9.27, "paint_red", tint=70, skip="B", bevel=0, lod=MID); p.letters("EMERGENCY", .32, LIGHT, x=0, z=8.81, y=-.085, font="DejaVu Sans", weight="bold", width=2.88)
    p.pipe([(-.05, 0, 9.46), (-.05, -.30, 9.64), (-.05, -.55, 9.56)], .018, "paint_charcoal", n=(6, 0, 0), lod=FINE); p.pipe([(-.05, -.55, 9.58), (-.05, -.60, 9.44)], .10, "paint_charcoal", n=(8, 0, 0), lod=FINE)

# ------------------------------------------------ lobby at the north end: glass across the driveway with the sliding door, glass toward the street
SIDE = -2.24; ring = [(78.9, BACK - .4), (LOBBY_X, BACK - .4), (LOBBY_X, SIDE), (83.25, SIDE), (78.9, SIDE)]; w = b.walls(ring, UNDER + .01, 6.3, mat="stucco_taupe", tint=90, name="lobby", shadow=False); f, g = w[1], w[2]; at = lambda y: y - ring[1][1]; fl = 7.13
frame = dict(mat="metal_panel_light", frame=.05, mullion=.055, depth=.05, use="lobby", glass="glass_window", lod2=False); a, e = at(-9.75), at(-3.84); mid = (a + e) / 2
f.put(Window(e - a, 2.50, Fixed(1, 1, stile=.012), div_x=[at(v) - mid for v in (-9.43, -8.30, -7.04, -5.77, -4.93)], div_z=[.74, 2.10], **frame), mid, fl + .06)
f.put(Door(1.44, 2.61, leaves=2, leaf=Leaf("g", (), stile=.06, kick=.10, handle=None, hardware=False), transom=.64, transom_cols=5, mat="paint_cream", kind="door", use="lobby", reader=False, depth=.05, glass="glass_window", lod2=False), at(-3.03), fl)
with f.on(at(-3.03), fl) as p: p.box(-.76, .76, -.10, .0, 1.92, 2.20, "paint_cream", skip="B", bevel=0, lod=FINE); p.box(-.78, .77, -.09, .0, 2.63, 2.79, "paint_cream", skip="B", bevel=0, lod=FINE)      # box of the door drive, upper moulding
with f.on(at(-4.375), 0) as p: p.box(-.505, .505, -.03, -.01, 8.69, 9.01, "paint_signal_red", bevel=0, lod=FINE); p.letters("EMERGENCY", .115, WHITE, x=0, z=8.83, y=-.045, font="DejaVu Sans", weight="bold", width=.88); p.letters("ENTRANCE", .07, WHITE, x=0, z=8.725, y=-.045, font="DejaVu Sans", weight="bold", width=.5)
with f.on(0, 0) as p: p.quad((at(BACK) + .01, -.015, 6.4), (at(-9.80), -.015, 6.4), (at(-9.80), -.015, UNDER), (at(BACK) + .01, -.015, UNDER), "wood_door", lod=FINE)          # dark brown wall beside the glass
g.put(Window(3.14, 2.56, Fixed(1, 1, stile=.012), div_x=[.42], div_z=[2.11], **frame), g.u_of(85.32, SIDE), fl + .06)
b.walls([(80.45, SIDE - .4), (83.3, SIDE - .4), (83.3, -1.5), (80.45, -1.5)], UNDER + .01, 6.3, mat=PLASTER, name="pier", shadow=False)
b.quad((80.55, -1.95, 6.0), (71.55, -1.95, 6.0), (71.55, -1.95, UNDER + .01), (80.55, -1.95, UNDER + .01), PLASTER, tint=112)                                       # wall above the bank
# niche beside the pier: level paved floor, granite walls that hold the bank (step and heights: lidar; stones and tops: photograph 027), the low one runs on along the walk
q = [(78.79, -1.9), (78.79, -.6), (78.79, .2), (78.79, 1.21), (83.52, 1.21), (82.88, 4.0), (82.74, 9.0), (82.74, 14.2)]; t = [9.33, 9.35, 9.55, 9.05, 7.85, 7.87, 7.96, 8.0]
with b.lod(MID): b.garden_wall(q, t, "granite_ashlar", thick=.42, coping=.08, coping_mat="granite", base=6.6)
for p, e, zp, ze in (((79.0, 1.0), (79.0, -1.95), 9.2, 9.33), ((83.7, 1.0), (79.0, 1.0), 7.85, 9.05), ((82.95, 14.2), (83.7, 1.0), 8.0, 7.85)): b.quad((*e, 6.6), (*p, 6.6), (*p, zp), (*e, ze), "granite_ashlar", lod=FAR)
FLOOR = 7.16; b.pit([(78.95, -2.3), (84.0, -2.3), (84.0, 1.02), (78.95, 1.02)], FLOOR - .05, open=False); b.quad((79.0, 1.0, FLOOR), (79.0, SIDE, FLOOR), (84.0, SIDE, FLOOR), (84.0, 1.0, FLOOR), "walk_concrete", lod=MID)
m = np.array([84.0, 85.6, LOBBY_X]); v = np.array([SIDE, -.6, .70, .95]); X, Y = np.meshgrid(m, v, indexing="ij"); T = G(X, Y); Z = np.maximum(T + .012, FLOOR); Z[:, 3] = T[:, 3] - .04; Z[0, :3] = FLOOR; Z[2] = [np.interp(SIDE, vs, Q[0, :, 2]), *Q[0, 4:, 2]]
b.grid(np.stack([X, Y, Z], -1)[:, ::-1], "walk_concrete", flip=True, lod=MID); b.collide_box(79.0, LOBBY_X, SIDE, 1.0, 6.6, FLOOR); b.paving.append(np.round(b.campus(np.array([(79.0, SIDE), (LOBBY_X, SIDE), (LOBBY_X, .7), (84.0, .98), (79.0, .98)])), 2).tolist())

# ------------------------------------------------ places for waiting cars, shadow
def floor_at(x, y):
    i, j = np.searchsorted(u2, x) - 1, np.searchsorted(v2, y) - 1; p, q = (x - u2[i]) / (u2[i + 1] - u2[i]), (y - v2[j]) / (v2[j + 1] - v2[j]); c = Z2[i, j]; e = Z2[i + 1, j + 1] - c
    return c + ((p - q) * (Z2[i + 1, j] - c) + q * e if p > q else (q - p) * (Z2[i, j + 1] - c) + p * e)
b.cars = [[*np.round(b.campus(np.array([[x, y]]))[0], 2).tolist(), round(float(np.mean([floor_at(x + p, y + q) for p in (-1.35, 1.35) for q in (-.78, .78)])), 3), 153.8] for x, y in ((121.6, -4.55), (115.5, -4.5), (109.2, -4.6), (103.1, -4.45), (97.2, -4.55), (118.2, -9.4), (111.9, -9.3), (105.6, -9.45))]
q = np.vstack([F.P[[0, 8, 16, 24, 32, 40, last]], [(71.6, -1.7), (71.6, WEST), (115.4, WEST), (115.4, -16.7), (126.2, -16.7), (126.95, -7.14)]]); n = len(q); i = np.arange(n); j = (i + 1) % n; T = earcut2([q[::-1]]); T = n - 1 - T; T = T[:, ::-1] if ((q[T[0, 1]] - q[T[0, 0]])[0] * (q[T[0, 2]] - q[T[0, 0]])[1] - (q[T[0, 1]] - q[T[0, 0]])[1] * (q[T[0, 2]] - q[T[0, 0]])[0]) < 0 else T
ar = float((q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()); side = np.vstack([np.c_[i, j, j + n], np.c_[i, j + n, i + n]]); side = side if ar > 0 else side[:, ::-1]
b.shadow(np.vstack([np.c_[q, np.full(n, UNDER)], np.c_[q, np.full(n, 15.85)]]), np.vstack([side, T + n, T[:, ::-1]]))

b.note("Glass gallery of the hospital: pavement along the back wall, wall and doors inside the glazed storey are guessed")
if "--hold" in sys.argv: b.slug = "_" + b.slug
b.save(budget=(15000, 3000, 700), check="--check" in sys.argv)
