"""Woodruff Health Sciences Center Administration Building (1976), 1440 Clifton Road. Way 40859913. A concrete triangle: two blank legs along the School of Medicine
and Clifton Road, between them a glass front of 55 m to the medical plaza under three stepped roofs with strips of red tile.

Frame: x along the plaza front to the south-west, y into the building, z height minus 280 m. L(x, y) takes points of the frame of the legs (x east along the south side,
y north along Clifton Road). MEASURED: lidar of 2018 (legs, shelves, roofs, auditorium, round tower); cameras of whscab/001, 005 and 006 solved together (poses/whscab.points.json,
0.4 to 2.3 px): glass line, soffits, rows of glass, down lights, panel joints; corner loggia from the aerial of June 2024 (one plan fits all edges to about 0.4 m)."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kit import *
from kit.mesh import prism_mesh
import numpy as np

CONC = "concrete_panel" if "concrete_panel" in MAT else "concrete_smooth"
TRIM, SOFF, TILE, FLAT, DARK, LIGHT, GUT = "concrete_white", "plaster_ceiling", "roof_tile", "roof_membrane", "bronze_dark", "aluminium", "metal_panel_dark"
A = np.radians(.78 - 225.62); CA, SA = np.cos(A), np.sin(A)
L = lambda x, y: (x * CA - y * SA, x * SA + y * CA)           # leg frame -> frame of the front
XR = lambda y: -6.662 - 1.0056 * y                            # inner face of the south leg along the front
XL = lambda y: -75.73 + .995 * y                              # inner face of the east leg
PLAZA = SILL = 14.79                                          # paving under the overhang, 2 cm above the highest point of the drawn ground
J0 = -15.094 % 1.55                                           # panel joints lie at 15.09 + 1.55 k in all photographs
YG, S1 = 6.75, 23.17                                          # glass of the lobby, soffit above it


def joints(w):
    """Panel joints start at the left end of every wall."""
    for f in w: f.uv0 = np.array([-f.u0, J0])
    return w


def level(b, pts, z, mat, down=False, **kw):
    """Flat polygon at height z that looks up, or down."""
    q = np.array(pts, float); x, y = q.T; up = (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0; b.poly([(*p, z) for p in (q if up != down else q[::-1])], mat, **kw)


def coping(b, ring, lo, hi, w, floors):
    """Top of the high walls: slopes inward from lo to hi, w wide; floors: (ring, height) of the roofs between them."""
    q = np.array(ring, float); i = offset_ring(q, -w); n = len(q); fl = min(z for _, z in floors)
    for k in range(n):
        m = (k + 1) % n; b.quad((*q[k], lo), (*q[m], lo), (*i[m], hi), (*i[k], hi), TRIM, tint=112); b.quad((*i[m], fl), (*i[k], fl), (*i[k], hi), (*i[m], hi), CONC)
    for r, z in floors: level(b, r, z, FLAT)


def strips(b):
    """The plaza front above the lobby: soffits, fascias, ledges and tile, as strips between the two legs."""
    def run(P, mat, **kw):
        for (y0, z0), (y1, z1) in zip(P[:-1], P[1:]): b.quad((XL(y0), y0, z0), (XR(y0), y0, z0), (XR(y1), y1, z1), (XL(y1), y1, z1), mat, **kw)
    run([(YG, S1), (1.83, S1)], SOFF, tint=140); run([(1.83, S1), (1.80, 23.32)], TRIM, tint=150); run([(1.80, 23.32), (1.52, 23.50)], TRIM, tint=112); run([(1.52, 23.50), (1.41, 23.50), (1.41, 23.66)], GUT); run([(2.95, 24.80), (5.9, 24.82)], FLAT)
    run([(5.9, 28.58), (4.20, 28.62)], SOFF, tint=140); run([(4.20, 28.62), (4.17, 28.76)], TRIM, tint=150); run([(4.17, 28.76), (3.90, 28.94)], TRIM, tint=112); run([(3.90, 28.94), (3.79, 28.94), (3.79, 29.07)], GUT); run([(4.50, 29.68), (7.57, 29.71)], FLAT)
    run([(7.57, 33.34), (5.87, 33.28)], SOFF, tint=140); run([(5.87, 33.28), (5.84, 33.42)], TRIM, tint=150); run([(5.84, 33.42), (5.57, 33.50)], TRIM, tint=112); run([(5.57, 33.50), (5.46, 33.50), (5.46, 33.70)], GUT)
    run([(12.13, 38.55), (13.1, 38.55)], "copper_brown"); run([(13.1, 38.55), (13.1, 35.25)], CONC)
    for y0, y1, z0, z1 in ((1.39, 2.95, 23.73, 24.80), (3.77, 4.50, 29.13, 29.68), (5.44, 12.13, 33.75, 38.55)):  # the tiles begin right above the gutters
        b.roof([(XL(y0), y0), (XR(y0), y0), (XR(y1), y1), (XL(y1), y1)], z=z0, pitch=float(np.degrees(np.arctan2(z1 - z0, y1 - y0))), gables=[1, 2, 3], mat=TILE, caps=False, shadow=False)
    for y, z0, z1, n, use in ((5.9, 24.80, 28.58, 29, "office"), (7.57, 29.70, 33.34, 29, "office")):  # ribbon windows: the soffit makes their upper part dark
        w = b.walls([(XL(y), y), (XR(y), y)], z1, z0, CONC, closed=False, name=f"ribbon {z0:.0f}", shadow=False, collide=False)[0]
        w.put(Curtain(w.L - .02, z1 - z0 - .01, cols=n, rows=[.74], cap=(.13, .06), hcap=(.05, .05), mat=DARK, glass="glass_window", spandrel=(1,), depth=.06), w.L / 2, z0, use=use)


def lobby(b):
    """Two storeys of dark bronze glass 5 m behind the edge of the soffit, two pairs of doors, 26 down lights, pale stone paving."""
    f = b.walls([(XL(YG), YG), (XR(YG), YG)], S1, PLAZA - .5, CONC, closed=False, name="lobby", shadow=False)[0]; x0 = -49.1; w = XR(YG) - x0 - .02; h = S1 - SILL - .01; st = 1.828; x1 = XR(YG) - .30
    cuts = [x1 - st * k for k in range(20)][::-1]; cols = [(x - x0) / w for x in cuts if x - x0 > .5]; rows = [(z - SILL) / h for z in (17.12, 17.48, 19.38, 21.36)]
    door = lambda x: next(i for i in range(len(cols)) if x0 + cols[i] * w > x)
    f.put(Curtain(w, h, cols=cols, rows=rows, cap=(.07, .11), hcap=(.07, .09), mat=DARK, glass="glass_dark", spandrel=(1,), spandrel_mat=DARK, depth=.10,
                  doors={door(-18.2): Leaf("g", (), stile=.07, handle="long"), door(-32.9): Leaf("g", (), stile=.07, handle="long")}), f.u_of(x0 + w / 2, YG), SILL, use="lobby", floor=PLAZA)
    f.put(Curtain(19.7, S1 - 21.35, cols=11, rows=1, cap=(.07, .11), mat=DARK, glass="glass_dark", depth=.10), f.u_of(-59.1, YG), 21.34, use="lobby", floor=PLAZA)
    spots = [(-10.12 - .63 * k, 2.16 + .63 * k) for k in range(6)] + [(-10.75 - .63 * k, 2.16 + .63 * k) for k in range(6)] + [(-15.25 - 3.77 * k, 2.78) for k in range(9)] + [(-17.83 - 7.53 * k, 5.87) for k in range(4)]
    for i, (x, y) in enumerate(spots):
        with b.at(x, y, S1, tilt=(180, 0)) as p: p.revolve(Profile(.115, .0).to(.115, .004).to(0, .004), "paint_black", n=(10, 0, 0), caps=False)
        if i % 3 == 0: b.mark("light", x, y, S1 - .05, d=(0, 0, -1), light="spot")
    zs = lambda x: float(np.interp(x, [-62, -48, -36, 0], [14.5, 14.66, PLAZA, PLAZA]))
    X = np.r_[np.linspace(x0, -10, 14), XR(1.0)]; ys = (.96, 1.92, YG)          # paving: a pale strip along the drip line, then darker slabs up to the glass
    for a, c, m, t in ((ys[0], ys[1], "paver_pale", 140), (ys[1], ys[2], "paver_pale", 104)):
        P = np.array([[(min(x, XR(y)), y, zs(x)) for y in (a, c)] for x in X]); b.grid(P, m, tint=t)
        for q, r in zip(P[:-1], P[1:]): b.collide_quad(q[0], r[0], r[1], q[1])
    P = np.array([[(x, .96, zs(x) - .4), (x, .96, zs(x))] for x in (*X[:-1], XR(.96))]); b.grid(P, "paver_pale", tint=140)
    for x in (-18.2, -32.9): b.box(x - 1.0, x + 1.0, 3.95, 5.75, PLAZA, PLAZA + .012, "paint_black", skip="D", lod=MID)     # door mats
    b.paving.append(np.round(b.campus(np.array([(x0, .96), (XR(.96), .96), (XR(YG), YG), (x0, YG)])), 2).tolist())


def legs(b):
    so = [L(1.11, -.8), L(32.05, -.8), L(32.05, 4.7), L(6.64, 4.7)]; ea = [L(59.35, 26.5), (-82.31, 1.4), (-74.34, 1.4), L(53.7, 26.5)]
    joints(b.walls(so, 38.85, mat=CONC, name="south leg")); joints(b.walls(ea, 38.85, mat=CONC, name="east leg"))
    coping(b, so, 38.85, 39.2, .95, [([L(2.6, .15), L(22, .15), L(22, 3.75), L(6.2, 3.75)], 34.05), ([L(22, .15), L(31.1, .15), L(31.1, 3.75), L(22, 3.75)], 38.24)])
    b.quad((*L(22, 3.75), 34.05), (*L(22, .15), 34.05), (*L(22, .15), 38.24), (*L(22, 3.75), 38.24), CONC); coping(b, ea, 38.85, 39.2, .95, [(offset_ring(np.array(ea), -.9), 38.24)])
    # flat main roof with its plant room
    r = [(XR(13.1), 13.1), L(32.05, 4.7), L(32.05, 3.4), L(57.0, 3.4), L(57.0, .15), L(58.4, .15), L(58.4, 26.5), L(53.7, 26.5), (XL(13.1), 13.1)]
    level(b, r, 35.25, FLAT)
    with b.at(*L(48.5, 14.0), 35.25, rot=float(np.degrees(A))) as p:
        with p.shell([(-3.6, -4.1), (3.6, -4.1), (3.6, 4.1), (-3.6, 4.1)], 3.35, 0, mat=CONC) as s: s.front.put(Door(.95, 2.1, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", mark=False), 5.6, .1)
        level(p, [(-3.6, -4.1), (3.6, -4.1), (3.6, 4.1), (-3.6, 4.1)], 3.35, FLAT)
    for q in b.survey.bumps(lambda x, y: np.full(np.shape(x), 35.25)):
        u, v = q["x"] * CA + q["y"] * SA, -q["x"] * SA + q["y"] * CA
        if 34 < u < 57 and 5 < v < 52 and q["y"] > 14.5 and .5 < q["h"] < 3 and q["w"] * q["d"] < 40 and not (43 < u < 54 and 8 < v < 20):
            with b.at(q["x"], q["y"], 35.25, rot=q["rot"]) as p: p.equipment(max(.8, q["w"]), max(.8, q["d"]), min(q["h"], 2.4))


def loggia(b):
    """The corner at Clifton Road: two beams 27 m long meet over a slab wall on the axis of the triangle; behind them the main entrance."""
    zt = 31.3; out = [(32.05, -.8), (59.35, -.8), (59.35, 26.5), (58.4, 26.5), (58.4, .15), (32.05, .15)]
    b.extrude([L(*p) for p in out], zt, 38.85, CONC, bottom=True, top=False, crease=5); q = [L(*p) for p in out]
    for a, c, d, e in ((0, 1, 4, 5), (1, 2, 3, 4)): b.quad((*q[a], 38.85), (*q[c], 38.85), (*q[d], 39.2), (*q[e], 39.2), TRIM, tint=112)
    for a, c in ((3, 4), (4, 5)): b.quad((*q[a], 38.85), (*q[c], 38.85), (*q[c], 39.2), (*q[a], 39.2), CONC)
    P = [(32.05, .15), (32.05, 17.15), (42.25, 6.95), (45.95, 6.95), (51.6, 12.6), (51.6, 16.3), (41.4, 26.5), (58.4, 26.5)]
    w = joints(b.walls([L(*p) for p in P], zt, mat=CONC, closed=False, name="loggia")); fl = PLAZA
    rows = lambda h: [(z - fl) / h for z in (17.12, 17.48, 19.38, 21.36)]; h = S1 - fl
    for k in (1, 5):                                          # dark glass that runs back along the axis
        f = w[k]; W = f.L - .5; f.put(Curtain(W, h, cols=8, rows=rows(h), cap=(.07, .10), hcap=(.07, .09), mat=DARK, glass="glass_dark", spandrel=(1,), spandrel_mat=DARK, depth=.10), f.L / 2, fl, use="lobby", floor=fl)
        f.put(Curtain(W, 3.7, cols=8, rows=[.74], cap=(.13, .06), hcap=(.05, .05), mat=DARK, glass="glass_window", spandrel=(1,), depth=.10), f.L / 2, 24.8, use="office")
    f = w[3]; W = f.L - .1; dr = Leaf("g", (), stile=.09, handle="long")
    f.put(Curtain(W, h, cols=[.10, .33, .45, .55, .67, .90], rows=rows(h), cap=(.08, .11), hcap=(.08, .10), mat=DARK, spandrel=(1,), spandrel_mat=LIGHT, depth=.12, doors={2: dr, 4: dr}), f.L / 2, fl, use="lobby", floor=fl)
    f.put(Curtain(W, 3.7, cols=6, rows=[.74], cap=(.13, .06), hcap=(.05, .05), mat=DARK, glass="glass_window", spandrel=(1,), depth=.12), f.L / 2, 24.8, use="office")
    with w[4].on(1.85, 0) as p:
        for z, t, s in ((17.42, "ROBERT W. WOODRUFF", .19), (17.06, "HEALTH SCIENCES CENTER", .19), (16.52, "Administration Building", .16)): p.letters(t, s, "sign_dark", z=z, raised=.02, y=-.02)
    # soffit, with the open slot behind the south beam
    S = [(32.05, 3.4), (57.0, 3.4), (57.0, .15), (58.4, .15), (58.4, 26.5), (41.4, 26.5), (51.6, 16.3), (51.6, 12.6), (45.95, 6.95), (42.25, 6.95), (32.05, 17.15)]
    level(b, [L(*p) for p in S], zt, CONC, down=True)
    b.quad((*L(32.05, 3.4), zt), (*L(57.0, 3.4), zt), (*L(57.0, 3.4), 35.7), (*L(32.05, 3.4), 35.7), CONC)
    b.quad((*L(57.0, 3.4), zt), (*L(57.0, .15), zt), (*L(57.0, .15), 35.7), (*L(57.0, 3.4), 35.7), CONC)
    # the slab wall under the corner
    fin = [(58.643, -.8), (59.35, -.8), (59.35, -.093), (54.754, 4.504), (54.047, 3.796)]; joints(b.walls([L(*p) for p in fin], zt, mat=CONC, name="corner slab", shadow=False))
    # brown pavers from the doors to the pavement of Clifton Road, bollards
    R = [(39.5, -.75), (59.9, -.75), (59.9, 26.4), (41.45, 26.4), (51.6, 16.25), (51.6, 12.6), (45.95, 6.95), (42.25, 6.95), (39.5, 9.7)]; q = [L(*p) for p in R]; zf = fl - .015
    level(b, q, zf, "paver_brick", tint=92); T = [(0, 1, 7, 8), (1, 6, 7), (1, 5, 6), (1, 2, 4, 5), (2, 3, 4)]
    for t in T: b.collide([(*q[i], zf) for i in t], [[0, k, k + 1] for k in range(1, len(t) - 1)])
    b.paving.append(np.round(b.campus(np.array(q)), 2).tolist())
    for y in np.arange(4.4, 26, 2.6):
        x, v = L(61.0, y); z = float(b.ground(x, v))
        with b.at(x, v, z) as p: p.bollard(1.0, .065, "paint_black")


def low_block(b):
    """Block of one tall storey that sticks out under the lowest soffit at the far end, with two broad dark openings toward the plaza."""
    r = [(-61.2, -1.9), (-49.1, -1.9), (-49.1, YG + .05), (-61.2, YG + .05)]; w = joints(b.walls(r, 21.2, mat=CONC, name="low block")); i = offset_ring(np.array(r), -.75)
    for k in (0, 1, 3): m = (k + 1) % 4; b.quad((*r[k], 21.2), (*r[m], 21.2), (*i[m], 20.8), (*i[k], 20.8), TRIM, tint=116); b.quad((*i[m], 20.6), (*i[k], 20.6), (*i[k], 20.8), (*i[m], 20.8), CONC)
    level(b, i, 20.6, FLAT)
    win = Window(3.3, 2.1, Fixed(3, 1), depth=.35, frame=.07, mullion=.07, mat=DARK, glass="glass_dark", use="office"); w[0].put(win, 4.6, 14.98); w[0].put(win, 9.3, 14.98)
    for y in (-.87, 3.24):                                    # concrete spouts of the roof
        with b.at(-49.1, y, 18.1, rot=90) as p: p.box(-.34, .34, -.52, 0, 0, .70, CONC, skip="B", lod=MID); p.box(-.24, .24, -.53, -.5, .10, .60, "sign_dark", skip="BD", bevel=0, lod=MID)


def auditorium(b):
    r = [(-39.2, -20.4), (-18.7, -20.4), (-18.7, -8.1), (-39.2, -8.1)]; w = joints(b.walls(r, 20.56, mat=CONC, name="auditorium")); w.band(20.18, P.band(.05, .38), TRIM, tint=104)
    level(b, r, 20.5, FLAT)
    n, d, h = 14, 1.0, .438; O = [(-20.4, 11.6)]; y, z = -20.4, 18.62            # the seats inside show outside as fourteen steps of concrete
    for k in range(n): O += [(y, z), (y - d, z)]; y -= d; z -= h
    O.append((y, 11.6)); O = O[::-1]
    b.slab(O, -38.3, -20.4, "concrete_white", tint=112, tol=(0, 0, .3)); b.collide_box(-38.3, -20.4, y + .2, -20.4, 11.6, 17)
    for x0, x1 in ((-39.1, -38.3), (-20.4, -19.6)): b.box(x0, x1, -35.4, -20.4, 11.6, 15.42, CONC, skip="BD", collide=True)


def tower(b):
    """Round glass stair tower at the fountain court with a flat door front between two concrete walls."""
    cx, cy, r, z0 = 1.67, -7.0, 2.2, 9.95; Z = [z0, 12.72, 13.80, 14.02, 15.08, 16.16, 17.02]; M = "metal_panel_light"; N = 24; th = np.radians(np.arange(N + 1) * 360 / N); G = np.c_[cx + r * np.cos(th), cy + r * np.sin(th)]
    vis = lambda k, z: z >= 14.6 or abs((k + .5) * 360 / N - 180) > 75
    for k in range(N):
        for i, (a, c) in enumerate(zip(Z[:-1], Z[1:])):
            if not vis(k, c) or (k in (0, 1, N - 1, N - 2) and i == 0): continue
            m = "metal_panel_light" if i == 2 else "glass_dark"; b.quad((*G[k], a), (*G[k + 1], a), (*G[k + 1], c), (*G[k], c), m, lod=MID)
    with b.at(cx, cy, 0) as p:
        p.revolve(Profile(r - .02, z0).to(r - .02, 17.02), "glass_dark", n=(0, 0, 10), caps=False)
        for z in Z[1:-1]: p.revolve(Profile(r, z - .04).to(r + .045, z - .04).to(r + .045, z + .04).to(r, z + .04), M, n=(24, 12, 0), caps=False)
        p.revolve(Profile(r, 17.0).to(r + .12, 17.02).to(r + .12, 17.44).to(r - .02, 17.48).to(r - .10, 17.10).to(0, 17.04), M, n=(24, 16, 10), caps=False)
        for k in range(0, 24, 2):
            a = k * 15.0; w = .20 if k in (4, 20) else .05
            with p.at(rot=a + 90) as q: q.box(-w, w, -r - .07, -r + .03, (14.4 if 105 < a < 255 else z0), 17.02, M, skip="BTD", lod=MID)
    with b.at(cx + r * .985, cy, z0, rot=90) as p:                                # the door front, flat
        w = 2.24; p.box(-w / 2, -.98, -.10, .35, 0, 2.77, M, skip="BD", lod=MID); p.box(.98, w / 2, -.10, .35, 0, 2.77, M, skip="BD", lod=MID); p.box(-.98, .98, -.10, .35, 2.5, 2.77, M, skip="B", lod=MID)
        p.put(Door(1.96, 2.5, leaves=2, leaf=Leaf("gg", (.70,), stile=.14, kick=.2, handle="pull"), mat=M, frame=.05, depth=.04, use="stair").part(M, 128), 0, 0, 0)
        p.mark("door", 0, -.1, 0); p.collide_box(-w / 2, w / 2, 0, .2, 0, 2.77)
    b.collide(*prism_mesh(G[:-1] * [1, 1], z0 - 1, 17.4))
    for y0, y1, x0 in ((-9.72, -9.36, .6), (-4.64, -4.28, -.6)): b.box(x0, 4.15, y0, y1, 9.0, 15.1, CONC, skip="D", collide=True, tint=124)
    q = [(3.2, -9.36), (6.6, -9.36), (6.6, -4.64), (3.2, -4.64)]; z = z0 - .015; b.pit(q, z); level(b, q, z, "paver_pale", tint=104); b.collide_quad(*[(*p, z) for p in q])     # level place in front of the doors
    for (x0, y0), (x1, y1) in (((4.15, -9.36), (6.6, -9.36)), ((6.6, -4.64), (4.15, -4.64))):      # low walls where the slope is cut
        t = max(float(b.ground(x0, y0)), float(b.ground(x1, y1)), z + .15) + .1; b.box(min(x0, x1), max(x0, x1), y0 - (.3 if y0 < -7 else 0), y0 + (0 if y0 < -7 else .3), z - .5, t, "granite_ashlar", skip="D", collide=True, lod=MID)
    b.paving.append(np.round(b.campus(np.array(q)), 2).tolist())


def build():
    b = Building("whscab", "Woodruff Health Sciences Center Administration Building", osm=["way/40859913"], origin=(217.73, 376.59), angle=225.62, floors=(9.95, 14.74, 24.0, 28.9, 33.6)); b.paving = getattr(b, "paving", [])
    legs(b); strips(b); lobby(b); loggia(b); low_block(b); auditorium(b); tower(b)
    b.note("whscab: the loggia at the corner of Clifton Road is read from one aerial (plan +-0.4 m) and a very small photograph; rows of glass, the upper band and the letters there follow the plaza front.")
    b.note("whscab: the slot-like openings in the low block at the plaza and the plant room on the roof are simplified; the large stair from the fountain court to the plaza belongs to the ground.")
    return b


if __name__ == "__main__": build().save(budget=(45000, 7000, 1500), check="--check" in sys.argv)
