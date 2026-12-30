"""Woodruff Health Sciences Center Administration Building (1976), 1440 Clifton Road. Way 40859913. A concrete triangle: two blank legs along the School of Medicine
and Clifton Road, between them a glass front of 55 m to the medical plaza under three stepped roofs with strips of red tile. At the corner of Clifton Road the legs end on
one diagonal line; in front of it lies the main entrance, a porch 18 m high whose two beams meet over a single three-sided pier. A round glass tower at the fountain court.

Frame: x along the plaza front to the south-west, y into the building, z height minus 280 m. L(x, y) takes points of the frame of the legs (x east along the south side,
y north along Clifton Road); D(s, t) takes points of the porch: s along its wall from the south leg to the east leg, t out of it toward the corner.
MEASURED: lidar of 2018 (legs, shelves, roofs, auditorium, tower, floor and steps of the porch); cameras of whscab/001, 005 and 006 solved together (poses/whscab.points.json,
0.4 to 2.3 px): glass line, soffits, rows of glass, down lights, panel joints; porch: aerial medicine/044 (about 2008, from the architects of the medical school) fitted to the corners of the roof (2 px = 0.1 m), a very small
picture of Emory's map of the entrance and the view out of the hall (whscab/002); tower: whscab/001, medicine/_037 and whscab/006 (corners of the glass to about 5 cm)."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.mesh import earcut2, prism_mesh
from kit.openings import _Leaves
import numpy as np
from centre_school_of_medicine import stone_wall

CONC, TRIM, SOFF, TILE, FLAT, DARK, LIGHT, GUT = "concrete_panel", "concrete_white", "plaster_ceiling", "roof_tile", "roof_capsheet", "bronze_dark", "metal_panel_light", "metal_panel_dark"
MAIN, LEG, SHELF = dict(tint=192, turn=True), dict(tint=160), dict(tint=150, turn=True)     # shades of the grey cap sheet, by the aerials of 2024 and 2025
YB = 13.65                                                    # back of the ridge wall (lidar: returns from its top and from the roof overlap between 13.3 and 14.1)
A = np.radians(.78 - 225.62); CA, SA = np.cos(A), np.sin(A); TURN = float(np.degrees(A)); R2 = 2 ** .5
L = lambda x, y: (x * CA - y * SA, x * SA + y * CA)           # leg frame -> frame of the front
DL = lambda s, t=0.: (30.55 + (s + t) / R2, -.8 + (s - t) / R2)    # porch -> leg frame
D = lambda s, t=0.: L(*DL(s, t))
XR = lambda y: -6.662 - 1.0056 * y                            # inner face of the south leg along the front
XL = lambda y: -75.73 + .995 * y                              # inner face of the east leg
PLAZA = SILL = 14.79                                          # paving under the overhang, 2 cm above the highest point of the drawn ground
J0 = -15.094 % 1.55                                           # panel joints lie at 15.09 + 1.55 k in all photographs
YG, S1 = 6.75, 23.17                                          # glass of the lobby, soffit above it
PW, GW, BW, BE, GE, BF, BR, ZP, FP = 40.73, 6.64, 19.08, 26.4, 33.85, 5.12, 2.2, 33.0, 14.71   # porch: end of its wall, glass from GW to BW and BE to GE, between them a block BF deep, whose first BR are glass; soffit, floor
TOP, WD = 39.07, .38; RIM = 1.3435                            # top of the high walls and their thickness up there (medicine/044; in the lidar they look twice as thick); the beams are .95 m thick below, which is RIM along the diagonal
LEAVES = _Leaves(2, Leaf("g", (), stile=.08, kick=.16, handle="pull"))


def joints(w, *first):
    """Panel joints start at the left end of every wall, or `first` metres before it."""
    for i, f in enumerate(w): f.uv0 = np.array([-f.u0 + (first[i] if i < len(first) else 0), J0])
    return w


def level(b, pts, z, mat, down=False, turn=False, **kw):
    """Flat polygon at height z that looks up, or down. turn: the strips of the roofing run along x instead of y."""
    q = np.array(pts, float); x, y = q.T; up = (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0; q = q if up != down else q[::-1]; b.poly([(*p, z) for p in q], mat, uv=np.c_[q[:, 1], -q[:, 0]] if turn else None, **kw)


def inset(ring, w):
    """Ring moved inward, every side by its own width."""
    q = np.array(ring, float); d = np.roll(q, -1, 0) - q; d /= np.linalg.norm(d, axis=1)[:, None]; m = np.c_[-d[:, 1], d[:, 0]]; c = (q * m).sum(1) + np.broadcast_to(w, len(q))
    return [tuple(np.linalg.solve([m[k - 1], m[k]], [c[k - 1], c[k]])) for k in range(len(q))]


def coping(b, q, i, fl, open=False, end=None):
    """Flat light top of the high walls between the outline q and i, behind it the wall goes down to fl. end: the side on the diagonal, a thin white wall that the beams of the porch run against."""
    for k in range(len(q) - open):
        m = (k + 1) % len(q); white = dict(tint=140) if k == end else {}; b.quad((*q[k], TOP), (*q[m], TOP), (*i[m], TOP), (*i[k], TOP), TRIM, tint=140 if k == end else 120); b.quad((*i[m], fl), (*i[k], fl), (*i[k], TOP), (*i[m], TOP), TRIM if k == end else CONC, **white)


def floor(b, pts, mat, tint=None, edge=.4, side=CONC):
    """Paving that the model draws itself, points (x, y, z) in the frame of the legs: at every distance, because the earth below it is cut away; with its edge and a floor for walking."""
    q = np.array(pts, float); x, y = q[:, :2].T; q = q if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0 else q[::-1]
    with b.at(rot=TURN) as p:
        p.poly(q, mat, tint=tint); p.collide(q, earcut2([q[:, :2]]))
        for a, c in zip(q, np.roll(q, -1, 0)): p.quad(a - (0, 0, edge), c - (0, 0, edge), c, a, side, tint=110, lod=MID)
    b.paving.append(np.round(b.campus(np.array([L(*v) for v in q[:, :2]])), 2).tolist())


def strips(b):
    """The plaza front above the lobby: soffits, fascias, ledges and tile, as strips between the two legs."""
    def run(P, mat, **kw):
        t = kw.pop("turn", False)
        for (y0, z0), (y1, z1) in zip(P[:-1], P[1:]): b.quad((XL(y0), y0, z0), (XR(y0), y0, z0), (XR(y1), y1, z1), (XL(y1), y1, z1), mat, uv=[(y0, -XL(y0)), (y0, -XR(y0)), (y1, -XR(y1)), (y1, -XL(y1))] if t else None, **kw)
    run([(YG, S1), (1.83, S1)], SOFF, tint=140); run([(1.83, S1), (1.80, 23.32)], TRIM, tint=150); run([(1.80, 23.32), (1.52, 23.50)], TRIM, tint=112); run([(1.52, 23.50), (1.41, 23.50), (1.41, 23.66), (1.385, 23.73)], GUT); run([(3.30, 24.80), (5.9, 24.82)], FLAT, **SHELF)
    run([(5.9, 28.58), (4.20, 28.62)], SOFF, tint=140); run([(4.20, 28.62), (4.17, 28.76)], TRIM, tint=150); run([(4.17, 28.76), (3.90, 28.94)], TRIM, tint=112); run([(3.90, 28.94), (3.79, 28.94), (3.79, 29.07), (3.765, 29.14)], GUT); run([(4.95, 29.68), (7.57, 29.71)], FLAT, **SHELF)
    run([(7.57, 33.34), (5.87, 33.28)], SOFF, tint=140); run([(5.87, 33.28), (5.84, 33.42)], TRIM, tint=150); run([(5.84, 33.42), (5.57, 33.50)], TRIM, tint=112); run([(5.57, 33.50), (5.46, 33.50), (5.46, 33.66), (5.435, 33.73)], GUT)
    run([(12.60, 38.56), (YB, 38.50)], TRIM, tint=112); run([(YB, 38.50), (YB, 35.25)], "concrete_smooth", tint=124); run([(12.31, 38.42), (12.31, 38.62), (12.62, 38.62), (12.62, 38.56)], "terracotta_red", tint=190)      # light top of the ridge wall, red cap above the tiles
    ridge_back(b)
    # lidar: behind the first course of tiles, 0.5 m deep, lies a gutter, and only behind that rises the field, 0.697 to 1 in the topmost strip
    for y0, y1, z0, z1 in ((1.39, 2.0, 23.75, 23.93), (3.77, 4.40, 29.20, 29.42), (5.44, 5.95, 33.75, 33.90), (2.20, 3.30, 24.32, 24.80), (4.55, 4.95, 29.52, 29.68), (6.38, 12.45, 34.25, 38.49)):
        b.roof([(XL(y0), y0), (XR(y0), y0), (XR(y1), y1), (XL(y1), y1)], z=z0, pitch=float(np.degrees(np.arctan2(z1 - z0, y1 - y0))), gables=[1, 2, 3], mat=TILE, caps=False, shadow=False)
    for y0, za, y1, zb, d in ((2.0, 23.93, 2.20, 24.32, .1), (4.40, 29.42, 4.55, 29.52, .06), (5.95, 33.90, 6.38, 34.25, .1)): run([(y0 + .012, za - .01), (y0 + .012, za - d), (y1 + .03, za - d), (y1 + .03, zb - .03)], "roof_membrane_grey")
    for y, z0, z1, n, use in ((5.9, 24.80, 28.58, 29, "office"), (7.57, 29.70, 33.34, 29, "office")):  # ribbon windows: the soffit makes their upper part dark
        w = b.walls([(XL(y), y), (XR(y), y)], z1, z0, CONC, closed=False, name=f"ribbon {z0:.0f}", shadow=False, collide=False)[0]
        w.put(Curtain(w.L - .02, z1 - z0 - .01, cols=n, rows=[.74], cap=(.13, .06), hcap=(.05, .05), mat=DARK, glass="glass_window", spandrel=(1,), depth=.06), w.L / 2, z0, use=use)


def lobby(b):
    """Two storeys of dark bronze glass 5 m behind the edge of the soffit, two pairs of doors, 26 down lights, pale stone paving."""
    f = b.walls([(XL(YG), YG), (XR(YG), YG)], S1, 13.6, CONC, closed=False, name="lobby", shadow=False)[0]; x0 = -49.1; w = XR(YG) - x0 - .02; h = S1 - SILL - .01; st = 1.828; x1 = XR(YG) - .30
    cuts = [x1 - st * k for k in range(20)][::-1]; cols = [(x - x0) / w for x in cuts if x - x0 > .5]; rows = [(z - SILL) / h for z in (17.12, 17.48, 19.38, 21.36)]
    door = lambda x: next(i for i in range(len(cols)) if x0 + cols[i] * w > x)
    f.put(Curtain(w, h, cols=cols, rows=rows, cap=(.07, .11), hcap=(.07, .09), mat=DARK, glass="glass_dark", spandrel=(1,), spandrel_mat=DARK, depth=.10, doors={door(-18.2): LEAVES, door(-32.9): LEAVES}), f.u_of(x0 + w / 2, YG), SILL, use="lobby", floor=PLAZA)
    f.put(Curtain(19.7, S1 - 21.35, cols=11, rows=1, cap=(.07, .11), mat=DARK, glass="glass_dark", depth=.10), f.u_of(-59.1, YG), 21.34, use="lobby", floor=PLAZA)
    spots = [(-10.12 - .63 * k, 2.16 + .63 * k) for k in range(6)] + [(-10.75 - .63 * k, 2.16 + .63 * k) for k in range(6)] + [(-15.25 - 3.77 * k, 2.78) for k in range(9)] + [(-17.83 - 7.53 * k, 5.87) for k in range(4)]
    for i, (x, y) in enumerate(spots): spot(b, x, y, S1, i % 3 == 0)
    zs = lambda x: float(np.interp(x, [-62, -48, -36, 0], [14.5, 14.66, PLAZA, PLAZA]))
    X = np.r_[np.linspace(x0, -10, 14), XR(1.0)]; ys = (.96, 1.92, YG)          # paving: a pale strip along the drip line, then darker slabs up to the glass
    for a, c, m, t in ((ys[0], ys[1], "paver_pale", 140), (ys[1], ys[2], "paver_pale", 104)):
        P = np.array([[(min(x, XR(y)), y, zs(x)) for y in (a, c)] for x in X]); b.grid(P, m, tint=t)
        for q, r in zip(P[:-1], P[1:]): b.collide_quad(q[0], r[0], r[1], q[1])
    P = np.array([[(x, .96, zs(x) - .4), (x, .96, zs(x))] for x in (*X[:-1], XR(.96))]); b.grid(P, "paver_pale", tint=140)
    for x in (-18.2, -32.9): b.box(x - 1.0, x + 1.0, 3.95, 5.75, PLAZA, PLAZA + .012, "paint_black", skip="D", lod=MID)     # door mats
    b.paving.append(np.round(b.campus(np.array([(x0, .96), (XR(.96), .96), (XR(YG), YG), (x0, YG)])), 2).tolist())


def spot(b, x, y, z, lit):
    """Round down light, a dark hole in the soffit."""
    with b.at(x, y, z, tilt=(180, 0)) as p: p.revolve(Profile(.115, .0).to(.115, .004).to(0, .004), "paint_black", n=(10, 0, 0), caps=False)
    if lit: b.mark("light", x, y, z - .05, d=(0, 0, -1), light="spot")


TF = 34.22                                                    # floor of the trough in the south leg (lidar 34.21 to 34.35)


def ridge_back(b):
    """Back of the ridge wall: joints every 3.3 m, one pour line, a louver under a pale lintel, two pale plates where others were closed (044)."""
    q = lambda x0, x1, z0, z1, mat, lod=MID, y=YB + .045, **kw: b.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), mat, lod=lod, **kw); g = dict(mat="concrete_formed", tint=40)
    for x in (-24.2, -27.5, -30.9, -37.6, -40.85, -44.2, -47.4, -50.7, -54.0, -57.3, -60.5): q(x + .035, x - .035, 35.25, 37.5, **g)
    q(-20.6, -61.8, 37.47, 37.52, lod=FINE, **g)
    for x, w in ((-34.4, 2.0), (-38.1, 1.0), (-53.2, 1.1)): b.box(x - w / 2, x + w / 2, YB, YB + .05, 37.46, 37.58, "concrete_white", skip="F", lod=FINE, tint=170)
    q(-34.0, -34.85, 35.45, 37.44, "louver", y=YB + .07, tint=20); q(-33.9, -34.95, 35.26, 35.44, "concrete_formed", tint=30, lod=FINE)


def legs(b):
    """Two blank legs, 5.5 and 7 m wide. Both end on the diagonal of the porch; their flat roofs lie higher than the main roof, the first 20 m of the south leg are a deep trough."""
    so = [L(1.11, -.8), D(0), D(GW), L(24.5, 3.895), L(24.5, 4.7), L(6.64, 4.7)]; ea = [D(PW), (-82.31, 1.4), (-74.34, 1.4), L(53.7, 34.5), L(54.485, 34.5), D(GE)]
    w = joints(b.walls(so, TOP, mat=CONC, name="south leg")); v = joints(b.walls(ea, TOP, mat=CONC, name="east leg"), 28.8); w[1].zone(35.2, TOP + .01, "stucco_smooth", 140); v[5].zone(35.2, TOP + .01, "stucco_smooth", 140)      # painted white, twice as light as the plant room beside them
    i = inset(so, [WD, .12, WD, WD, WD, WD]); coping(b, so, i, TF, end=1); m, n = L(22, -.8 + WD), L(22, 4.7 - WD)
    level(b, [i[0], m, n, i[5]], TF, FLAT, tint=60); level(b, [m, *i[1:5], n], 38.24, FLAT, **LEG); b.quad((*n, TF), (*m, TF), (*m, 38.24), (*n, 38.24), CONC)
    i = inset(ea, [WD, WD, WD, WD, WD, .12]); coping(b, ea, i, 38.24, end=5); level(b, i, 38.24, FLAT, **LEG)
    with b.at(rot=TURN) as p:
        p.box(24.6, 33.1, 3.28, 3.36, 38.2, 38.42, TRIM, skip="D", lod=FINE); p.box(55.78, 55.86, 25.5, 53.1, 38.2, 38.42, TRIM, skip="D", lod=FINE)      # kerbs beside the gutters
        for x0, x1, y0, y1 in ((24.0, 33.1, 3.36, 4.30), (54.10, 55.78, 25.5, 53.1)): p.box(x0, x1, y0, y1, 38.2, 38.28, "roof_epdm", skip="D", lod=MID, tint=170)      # wet dark floor of the gutters
        p.box(21.45, 22.0, -.42, 4.32, TF, 37.62, CONC, skip="DR", lod=MID)                                                                                  # lower step at the head of the trough
        p.box(13.62, 13.78, 4.305, 4.33, TF, TOP, "sign_dark", skip="DTB", lod=FINE)                                                                                  # open joint of the wall
        p.pipe([(21.45, 4.18, 36.42), (17.95, 4.18, 36.36), (17.95, 4.18, TF)], .055, "paint_white", n=(7, 4, 0)); p.pipe([(17.95, 4.32, 36.36), (17.95, 4.1, 36.36)], .08, "paint_white", n=(7, 0, 0))


def strut(b, p, q, w, h, mat, **kw):
    """Straight beam from p to q (middle of its top), w wide and h deep."""
    p, q = np.array(p, float), np.array(q, float); d = (q - p)[:2]; n = np.array([-d[1], d[0]]) / np.hypot(*d) * w / 2; P = [[(*(e[:2] + s * n), e[2] - k) for e in (p, q)] for s, k in ((-1, h), (1, h), (1, 0), (-1, 0))]
    for (a0, a1), (c0, c1) in zip(P, P[1:] + P[:1]): b.quad(a1, a0, c0, c1, mat, **kw)
    r = [a[:2] for a in (P[0][0], P[0][1], P[1][1], P[1][0])]; b.shadow(*prism_mesh(np.array(r), p[2] - h, q[2]))


def roof(b):
    """Flat main roof, closed right up to the beams of the porch; the block with the letters goes on through it as the plant room, from whose corners two steel struts run to the beams."""
    level(b, [(XR(YB), YB), L(24.5, 4.7), L(24.5, 3.895), D(GW), D(WD * R2), L(59.35 - WD, -.8 + WD), D(PW - WD * R2), D(GE), L(54.485, 34.5), L(53.7, 34.5), (XL(YB), YB)], 35.25, FLAT, **MAIN)
    with b.at(*D(22.8), 35.25, rot=TURN + 45) as p:             # x along the diagonal, -y toward the corner; edges by the lidar: x -47.8 to -40.5, y 21.6 to 26.8
        r = [(-3.4, -4.75), (3.9, -4.75), (3.9, .45), (-3.4, .45)]
        with p.shell(r, 3.25, 0, mat="concrete_formed", tint=80) as s: s.front.put(Window(1.25, .67, Louver(), depth=.08, mat="metal_panel_dark"), 5.72, .2)
        i = inset(r, .16); level(p, i, 3.27, FLAT, **MAIN)
        for k in range(4): m = (k + 1) % 4; p.quad((*r[k], 3.27), (*r[m], 3.27), (*i[m], 3.27), (*i[k], 3.27), TRIM, tint=150)
    for a, c in (((-40.42, 26.72, 38.04), (-33.30, 33.80, 38.50)), ((-47.88, 26.72, 38.04), (-52.25, 31.12, 38.30))): strut(b, a, c, .28, .30, "terracotta_red", lod=MID, tint=60)      # lidar 38.01 to 38.15; in 044 red-brown steel with its shadow on the roof below
    with b.at(z=35.25, rot=TURN) as p:
        for u, v in ((27.6, 1.7), (55.9, 27.8), (56.7, 33.7)):     # white domes on the roofs of the legs
            with p.at(u, v, 2.99) as q: q.revolve(Profile(.42, 0).to(.42, .22).to(.60, .26).to(.60, .42).to(.38, .60).to(0, .66), "paint_white", n=(14, 8, 0), lod=MID)


def porch(b):
    """Main entrance at the corner of Clifton Road: glass wall on the diagonal between the ends of the legs, in its middle the block with the letters, two beams over a three-sided pier."""
    q, i = [D(0), L(59.35, -.8), D(PW)], [D(RIM), L(58.4, .15), D(PW - RIM)]; joints(b.walls(q, TOP, ZP, CONC, closed=False, name="beams", collide=False, shadow=False), 29.44 % 1.3)
    coping(b, q, [D(WD * R2), L(59.35 - WD, -.8 + WD), D(PW - WD * R2)], 35.25, open=True)
    level(b, [*q, *i[::-1]], ZP, CONC, down=True); level(b, i, ZP, SOFF, down=True, tint=112)
    pier = [L(54.12, -.8), L(59.35, -.8), L(54.12, 4.43)]; joints(b.walls(pier, ZP, mat=CONC, name="corner pier", shadow=False, collide=False), 23.57 % 1.3); b.collide(*prism_mesh(np.array(pier), 13.5, 19))     # no taps and vents on free-standing walls
    w = joints(b.walls([D(GW), D(BW), D(BW, BF), D(BE, BF), D(BE), D(GE)], ZP, FP - .6, CONC, closed=False, name="porch", shadow=False)); zr = (17.12, 17.48, 19.38, 21.36)
    def glass(f, u0, u1, cuts, doors=None):
        """Lobby glass over 8.6 m, two rows of offices, a concrete band, dark glass up to the soffit."""
        W = u1 - u0 - .02; c = [(x - u0 - .01) / W for x in cuts]; m = (u0 + u1) / 2; k = dict(cols=c, cap=(.07, .10), mat=DARK, depth=.10)
        f.put(Curtain(W, 23.36 - FP, rows=[(z - FP) / (23.36 - FP) for z in zr], hcap=(.07, .09), glass="glass_dark", spandrel=(1,), spandrel_mat=DARK, doors=doors, **k), m, FP, use="lobby", floor=FP)
        f.put(Curtain(W, 28.10 - 23.38, rows=[(z - 23.38) / 4.72 for z in (24.9, 26.2)], hcap=(.07, .09), glass="glass_window", **k), m, 23.38, use="office"); f.put(Curtain(W, ZP - 29.87, rows=1, glass="glass_window", **k), m, 29.85, use="office")
    glass(w[0], 0, BW - GW, [s - GW for s in (8.30, 10.12, 11.95, 13.77, 15.60, 17.42)], {3: LEAVES, 4: LEAVES}); glass(w[4], 0, GE - BE, [s - BE for s in (28.54, 30.365, 32.19)])
    glass(w[1], 0, BR, [BR / 2]); glass(w[3], BF - BR, BF, [BF - BR / 2])
    with w[2].on(w[2].L / 2, 0) as p:
        for z, t, x in ((19.17, "ROBERT W. WOODRUFF", 4.75), (18.69, "HEALTH SCIENCES CENTER", 5.96), (17.69, "Administration Building", 3.84)): p.letters(t, .28, "sign_dark", z=z - .14, width=x, raised=.03, y=-.015)
    for k, (s, t) in enumerate([(8.5, 3), (12.86, 3), (17.2, 3), (28.5, 3), (32, 3), (20.5, 8.2), (25, 8.2), (12.86, 7), (22.8, 13)]): spot(b, *D(s, t), ZP, k in (1, 3, 5, 6))
    # brown pavers from the doors to the pavement of Clifton Road and to the head of the steps, a white kerb along the bed
    floor(b, [(30.8, -.55, FP), (38.45, -.55, FP), (38.35, -.652, FP), (42.6, -4.9, FP), (46.95, -.55, FP), (54.12, -.55, FP), (54.12, 4.43, FP), (56, 2.55, FP), (56, 24.65, FP), (*DL(BE), FP), (*DL(BE, BF), FP), (*DL(BW, BF), FP), (*DL(BW), FP)], "paver_brick", 92)
    floor(b, [(59.35, -.8, 14.53), (59.35, 28.0, 14.53), (56, 24.65, FP), (56, 2.55, FP)], "paver_brick", 92)
    with b.at(rot=TURN) as p: p.box(46.96, 54.10, -.75, -.39, 14.0, FP + .012, TRIM, skip="BD", lod=MID)
    with b.at(*D(5.62, 11.42), 0, rot=TURN + 45) as p: p.box(.01, 6.14, -.2, .16, 13.9, FP + .012, TRIM, skip="BD", lod=MID)


def corner(b):
    """South of the porch, all on its diagonal grid: five steps to the walk of the School of Medicine, a planter, a stone wall that holds the lawn."""
    with b.at(*D(5.605, 7.99), FP - .008, rot=TURN - 45) as p:           # x away from the glass, y up the steps
        p.steps(5.16, 5, rise=.18, run=.495, mat="step_concrete", lod=ALL); p.box(2.58, 3.43, -2.05, 0, -1.4, .012, CONC, skip="D", collide=True, tint=124)
        for x in (-2.40, 2.40): p.handrail([(x, 0, 0), (x, -1.98, -.72)], end=.3, posts=(.02, 2.08), rails=2, n=(7, 4, 0), collide=True)
    r = [(31.75, -2.75), (36.25, -2.75), (38.45, -.55), (31.75, -.55)]; i = inset(r, .3)
    joints(b.walls([L(*p) for p in r], 14.78, 13.2, mat=CONC, name="planter", shadow=False, collide=False, tint=124)); 
    out, inn = ([L(*p) for p in q] for q in (r, i))
    for k in range(4): m = (k + 1) % 4; b.collide_quad((*out[k], 13.2), (*out[m], 13.2), (*out[m], 14.78), (*out[k], 14.78)); b.collide_quad((*inn[m], 14.0), (*inn[k], 14.0), (*inn[k], 14.78), (*inn[m], 14.78))
    b.collide_quad(*[(*q, 14.2) for q in inn])                 # one sinks to the mulch, as it is drawn
    with b.at(rot=TURN, lod=MID) as p:
        for k in range(4):
            m = (k + 1) % 4; p.quad((*r[k], 14.78), (*r[m], 14.78), (*i[m], 14.78), (*i[k], 14.78), CONC, tint=140); p.quad((*i[m], 14.1), (*i[k], 14.1), (*i[k], 14.78), (*i[m], 14.78), CONC)
    with b.at(rot=TURN) as p: p.poly([(*q, 14.2) for q in i], "mulch_pine")
    stone_wall(b, [L(40.75, -6.05), L(59.45, -6.05)], 14.72, thick=.40, cap=.12, over=.03, seed=31)
    for v in np.arange(.9, 20, 1.55):                          # bollards between the brick and the street
        x, y = L(62.5, v)
        with b.at(x, y, float(b.ground(x, y))) as p: p.bollard(1.0, .065, "paint_black")


def low_block(b):
    """Block of one tall storey that sticks out under the lowest soffit at the far end, with two broad dark openings toward the plaza."""
    r = [(-61.2, -1.9), (-49.1, -1.9), (-49.1, YG + .05), (-61.2, YG + .05)]; w = joints(b.walls(r, 21.2, mat=CONC, name="low block")); i = inset(r, .75)
    for k in (0, 1, 3): m = (k + 1) % 4; b.quad((*r[k], 21.2), (*r[m], 21.2), (*i[m], 20.8), (*i[k], 20.8), TRIM, tint=116); b.quad((*i[m], 20.6), (*i[k], 20.6), (*i[k], 20.8), (*i[m], 20.8), CONC)
    level(b, i, 20.6, FLAT, **SHELF)
    win = Window(3.3, 2.1, Fixed(3, 1), depth=.35, frame=.07, mullion=.07, mat=DARK, glass="glass_dark", use="office"); w[0].put(win, 4.6, 14.98); w[0].put(win, 9.3, 14.98)
    for y in (-.87, 3.24):                                    # concrete spouts of the roof
        with b.at(-49.1, y, 18.1, rot=90) as p: p.box(-.34, .34, -.52, 0, 0, .70, CONC, skip="B", lod=MID); p.box(-.24, .24, -.53, -.5, .10, .60, "sign_dark", skip="BD", bevel=0, lod=MID)


def auditorium(b):
    """Blind block with a smooth pale roof. The seats inside show outside as thirteen steps of concrete; from the eighth on they lie between two flat blocks (all by the lidar)."""
    r = [(-39.2, -20.4), (-18.7, -20.4), (-18.7, -8.1), (-39.2, -8.1)]; w = joints(b.walls(r, 20.56, mat=CONC, name="auditorium")); w.band(20.18, P.band(.05, .38), TRIM, tint=104)
    level(b, r, 20.5, "roof_membrane_grey", tint=130)
    for x0, x1, y0, y1, h in ((-39.16, -38.88, -20.36, -8.14, .13), (-19.02, -18.74, -20.36, -8.14, .13), (-38.88, -19.02, -8.42, -8.14, .13), (-38.88, -19.02, -20.36, -20.24, .07)): b.box(x0, x1, y0, y1, 20.5, 20.5 + h, TRIM, skip="D", lod=MID, tint=130)
    y, z, d, h, mat, kw = -20.4, 18.60, 1.0346, .451, "concrete_white", dict(tint=112, tol=(0, 0, .3)); O = [(y, 11.6)]
    for k in range(13):
        if k == 8: O.append((y, 11.6)); b.slab(O[::-1], -39.1, -18.8, mat, **kw); b.collide_box(-39.1, -18.8, y, -20.4, 11.6, 17); y8 = y; O = [(y, 11.6)]
        O += [(y, z), (y - d, z)]; y -= d; z -= h
    O += [(y, 12.72), (-34.4, 12.72), (-34.4, 11.6)]; b.slab(O[::-1], -37.1, -20.5, mat, **kw); b.collide_box(-37.1, -20.5, y, y8, 11.6, 14.3)
    for x0, x1, m in ((-39.1, -37.1, -38.1), (-20.5, -18.8, -19.65)):
        b.box(x0, x1, -35.4, y8, 11.6, 15.443, mat, skip="BD", collide=True, tint=112)
        for x in (m - .5, m + .5): b.pipe([(x - .35, -27.2, 15.89), (x - .35, -27.2, 16.8), (x - .2, -27.2, 16.98), (x + .2, -27.2, 16.98), (x + .35, -27.2, 16.8), (x + .35, -27.2, 15.89)], .024, "bronze_brown", n=(6, 0, 0), caps=False)      # hoops above the blocks (044)


def tower(b):
    """Round stair tower at the fountain court: sixteen flat sides of glass between eight upright metal plates, on a ring wall of concrete that holds the slope of the plaza, under a
    round drum with a sunken roof. Toward the court the ring is open; there stand two single doors side by side, each in a flat side of its own, and left of them a strip of glass down to the ground."""
    cx, cy, z0, R, Q = 1.73, -6.92, 9.96, 2.42, 2.69; M, RC_ = "aluminium", 15.06; V = lambda a, r=R: (r * np.cos(np.radians(a)), r * np.sin(np.radians(a)))
    T = [12.81, 13.89, 14.10, 15.16, 16.22, 17.01]; HEAD = 17.16; plates = (-32, 22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5); EL, ER = 314.5, 26.0     # transoms; ends of the ring wall left and right of the doors
    K = [-32, -4.5, 22.5, 45, 67.5, 90, 112.5, 135, 157.5, 180, 202.5, 225, 247.5, 270, 292.5, 313.5, 328]
    with b.at(cx, cy, 0) as p:
        for a, c in zip(K[:-1], K[1:]):
            low = a in (-32, -4.5); strip = a > 313; h = R * np.sin(np.radians((c - a) / 2)); z = ([z0] if strip else []) + (T if low or strip else T[3:]); m = (a + c) / 2
            with p.at(*V(m, R * np.cos(np.radians((c - a) / 2))), rot=m + 90, use="stair") as q:          # one flat side: x along it, -y outward
                for k, (u, v) in enumerate(zip(z[:-1], z[1:])): q.quad((-h, 0, u), (h, 0, u), (h, 0, v), (-h, 0, v), "spandrel_olive" if v == T[-1] else "glass_dark", lod=MID)
                for v in z[1 if strip else 0:]: q.box(-h, h, -.05, 0, v - .03, v + .03, M, skip="BLR", lod=FINE); q.quad((-h, -.03, v - .03), (h, -.03, v - .03), (h, -.03, v + .03), (-h, -.03, v + .03), M, lod=(1,))
                q.quad((-h, -.02, T[-1]), (h, -.02, T[-1]), (h, -.02, HEAD), (-h, -.02, HEAD), M, lod=MID)
                if low: door(q, h, .04 if a == -32 else -.04, z0, T[0])
                elif not strip: q.quad((-h, 0, RC_ - .06), (h, 0, RC_ - .06), (h, 0, T[3]), (-h, 0, T[3]), M, lod=MID)                 # sill between coping and glass
        for a in K[:-1]:                                       # posts at the corners of the glass, at every second one a plate that stands out by .37 m
            z = z0 - .3 if a in plates[:2] or a in (-4.5, 313.5) else RC_ - .1; low = a == -4.5
            with p.at(*V(a), rot=a + 90) as q:
                if a in plates:
                    q.box(-.04, .04, -.37, 0, z, HEAD, M, skip="BD", lod=MID, tint=140); q.box(-.115, .115, -.055, .02, z, HEAD, M, skip="BTD", lod=FINE, tint=112)
                else: q.box(-.035, .035, -.06, .03, z, T[-1], M, skip="BTD", lod=FINE); q.quad((-.035, -.06, z), (.035, -.06, z), (.035, -.06, T[-1]), (-.035, -.06, T[-1]), M, lod=(1,))
        # ring wall, coping
        for l, n in ((0, 38), (1, 13), (2, 7)):
            t = np.linspace(ER, EL, n + 1); G = np.array([[(*V(a, Q), 9.3), (*V(a, Q), 14.84)] for a in t]); u = (t - EL) * np.radians(Q) * 1.19; UV = np.dstack([np.repeat(u[:, None], 2, 1), np.repeat(np.array([[(9.3 - 12.77) * 1.435, (14.84 - 12.77) * 1.435]]), n + 1, 0)])
            p.grid(G, CONC, UV, lod=(l,)); C = np.array([[(*V(a, r), z) for r, z in ((Q, 14.84), (2.74, 14.84), (2.74, RC_), (R - .02, RC_ + .02))] for a in t]); p.grid(C, TRIM, sharp_v=[1, 2], lod=(l,), tint=132)
        for a, e in ((ER, -1), (EL, 1)):
            q0, q1 = V(a, R - .02), V(a, Q); q0, q1 = (q1, q0) if e > 0 else (q0, q1); c0, c1 = V(a, R - .02), V(a, 2.74); c0, c1 = (c1, c0) if e > 0 else (c0, c1)
            p.quad((*q0, 9.3), (*q1, 9.3), (*q1, 14.84), (*q0, 14.84), CONC, lod=MID, tint=124); p.quad((*c0, 14.84), (*c1, 14.84), (*c1, RC_), (*c0, RC_), TRIM, lod=MID, tint=132)
        # drum and roof
        p.poly([(*V(a), HEAD) for a in K[:-1]], M, lod=MID, tint=110); p.revolve(Profile(2.22, HEAD).to(2.22, 17.50).to(2.255, 17.50).to(2.255, 17.55).to(2.12, 17.55).to(2.12, 16.97), LIGHT, n=(48, 16, 0), caps=False, lod=MID)
        p.poly([(*V(a, 2.13), 16.97 + .2) for a in np.arange(0, 360, 22.5)], "roof_membrane", lod=MID)
        for x, y in ((.5, 0), (-.35, .2)): p.revolve(Profile(.13, 17.16).to(.13, 17.26).to(0, 17.27), "paint_black", n=(8, 0, 0), caps=False, lod=FINE)
        S = [-32, 22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5]                                                  # far stage: eight sides
        for a, c in zip(S, S[1:] + [328]): p.quad((*V(a), z0 if a == -32 else 14.9), (*V(c), z0 if a == -32 else 14.9), (*V(c), 17.5), (*V(a), 17.5), "glass_dark", lod=FAR)
        p.poly([(*V(a), 17.5) for a in S], "roof_membrane", lod=FAR); t = np.arange(12) * 30.; G = np.array([V(a, 2.5) for a in t]); p.collide(*prism_mesh(G, 9.0, 17.4)); p.shadow(*prism_mesh(G[::2], 9.0, 17.4))
        with p.at(*V(-4.5, R), z0, rot=85.5) as q: q.mark("door", 0, -.1, 0)
    for (x0, y0), (x1, y1), z in (((-.50, -8.48), (-4.2, -8.85), 12.9), ((-.55, -5.50), (-4.6, -5.40), 12.3)):      # two low walls hold the flat bed between tower and plaza against the slope
        with b.at(x0, y0, 0, rot=float(np.degrees(np.arctan2(y1 - y0, x1 - x0)))) as p: p.box(0, np.hypot(x1 - x0, y1 - y0), -.1, .1, z, 14.55, CONC, skip="DL", lod=MID, tint=132, collide=True)


def door(q, h, x, z0, z1):
    """One of the two doors of the tower: a wide metal frame round a tall and a low pane. q: the flat side it stands in, h: half its width, x: middle of the door."""
    w, y, M = .47, -.012, "paint_grey"; q.quad((-h, 0, z0 - .3), (h, 0, z0 - .3), (h, 0, z1), (-h, 0, z1), M, lod=(1,)); holes = [(z0 + .31, z0 + .74), (z0 + 1.06, z0 + 2.48)]; g = .25
    for a, c in ((-h, x - w), (x + w, h)): q.quad((a, y - .02, z0 - .3), (c, y - .02, z0 - .3), (c, y - .02, z1), (a, y - .02, z1), M, lod=FINE, tint=112)
    q.quad((x - w, y - .02, z0 + 2.74), (x + w, y - .02, z0 + 2.74), (x + w, y - .02, z1), (x - w, y - .02, z1), M, lod=FINE, tint=112); q.quad((x - w, 0, z0 - .3), (x + w, 0, z0 - .3), (x + w, 0, z0 + .015), (x - w, 0, z0 + .015), "bronze_dark", lod=FINE)
    O = [(x - w + .006, y, z0 + .015), (x + w - .006, y, z0 + .015), (x + w - .006, y, z0 + 2.735), (x - w + .006, y, z0 + 2.735)]; q.poly(O, M, holes=[[(x - g, y, a), (x - g, y, c), (x + g, y, c), (x + g, y, a)] for a, c in holes], lod=FINE)
    for a, c in holes:
        q.quad((x - g, .02, a), (x + g, .02, a), (x + g, .02, c), (x - g, .02, c), "glass_dark", lod=FINE); q.quad((x - g, -.014, a), (x + g, -.014, a), (x + g, -.014, c), (x - g, -.014, c), "glass_dark", lod=(1,))
        for (x0, za), (x1, zb) in (((x - g, a), (x + g, a)), ((x + g, a), (x + g, c)), ((x + g, c), (x - g, c)), ((x - g, c), (x - g, a))): q.quad((x0, y, za), (x1, y, zb), (x1, .02, zb), (x0, .02, za), M, lod=FINE, tint=150)
    e = -1 if x > 0 else 1; q.pipe([(x - e * .36, y, z0 + .95), (x - e * .36, y - .07, z0 + .95), (x - e * .36, y - .07, z0 + 1.35), (x - e * .36, y, z0 + 1.35)], .012, "aluminium", n=(6,), caps=False, lod=FINE)
    q.box(x + e * .47 - .012, x + e * .47 + .012, y - .025, y, z0 + .02, z0 + 2.73, "aluminium", skip="BTD", lod=FINE)      # hinge along the whole height


def masses(b):
    """Closed solids for the shadow of the far distance: overhangs, main body, roof with the beams, pier."""
    block = lambda ring, z0, z1: b.shadow(*prism_mesh(np.array(ring), z0, z1)); f = lambda y: [(XL(y), y), (XR(y), y)]
    block([*f(1.41), *f(13)[::-1]], S1, 28.6); block([*f(3.79), *f(13)[::-1]], 28.6, 33.4); block([*f(9), D(0), L(59.35, -.8), D(PW)], 33.4, 38); block([*f(YG), D(GW), D(GE)], 13.5, 33.4); block([L(54.12, -.8), L(59.35, -.8), L(54.12, 4.43)], 13.5, 33.4)


def build():
    b = Building("whscab", "Woodruff Health Sciences Center Administration Building", osm=["way/40859913"], origin=(217.73, 376.59), angle=225.62, floors=(9.95, 14.74, 24.0, 28.9, 33.6)); b.paving = getattr(b, "paving", []); b.thrift = "far"
    legs(b); strips(b); lobby(b); roof(b); porch(b); corner(b); low_block(b); auditorium(b); tower(b); masses(b); b.entrance = D(13.77, -.1)
    b.note("whscab: the corner porch is measured on one aerial (+-0.1 m) and one very small photograph; guessed: the down lights of its soffit, the font of the letters, that the glass right of the letters has no doors, the row of bollards; Emory's shield above the letters is left out.")
    b.note("whscab: the low block at the plaza and the upper part of the porch glass are simplified; guessed on the roof: the section of the two struts from the plant room, the four round rims on the auditorium, some of the drains; stairs and garden walls of the fountain court belong to the model of the Lawley Fountain.")
    b.foot_ok(4, "glass wall of the porch down to its floor, photo of the entrance on Emory's map", *D(20, 0), r=16); b.foot_ok(4, "glass front of the lobby down to the paving, whscab/005", -28, YG, r=24); b.foot_ok(4, "two broad openings of the low block, whscab/005", -55.2, -1.9, r=8); b.foot_ok(4, "strip of glass down to the ground beside the doors, whscab/001", 3.6, -8.4, r=1.2)
    return b


if __name__ == "__main__": build().save(budget=(45000, 7000, 700), check="--check" in sys.argv)
