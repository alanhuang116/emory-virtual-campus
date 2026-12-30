"""Former children's hospital, south block of 2007: a wide box of cream precast panels with tan brick at its foot, a glass drum of four storeys under a broad pale eave at the
entrance off Uppergate Drive, a white steel canopy on six ochre columns beside it, a higher part with two landing pads in the north, a brick tower and a low wing with cooling
towers. Way 122487428. Closed since September 2024: no name, no sign on it.

Frame: origin (409.9, 284.2), x to the east, y to the north (.35 degrees), z height minus 280 m.
MEASURED: walls, parapets, drum, porch, canopy, pads and cooling towers from the lidar of 2018 (+-.1 m); windows of the east and north sides from calibrated aerials of June 2024
(+-.3 m); place and width of the windows of the west side from the aerial of October 2025, which leans to the east (+-.5 m). READ OFF a photograph of the south entrance: panels, ledges, frieze,
window bars, brick infill, drum, canopy. GUESSED: the foot of the west side and the service doors."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.mesh import prism_mesh
from centre_hospital import level, rect, run
from centre_clinic_b import rim
import numpy as np

W, T, STONE, GREY, CAP, FL = "precast_panel", 205, "cast_stone", "aluminium", "roof_capsheet", 15.22
BRICK, BT = "brick_buff", 20
XW, XE, YS, YN, NE, NN = -1.5, 67.05, -.5, 66.7, 75.2, 84.6
MT, MR, NT, NR, TT = 35.55, 34.73, 42.2, 41.6, 53.2               # parapets and roofs of the south part, the north part, the brick tower
YU, TE, TN, BN = 63.9, 12.05, 86.6, 69.1                          # over the roofs: south wall of the higher part, east face of the brick tower and its step in the north, north end of the brick corner
BAY = 9.1
SOUTH, EAST = [3.3 + BAY * k for k in range(6)], [18.7 + BAY * k for k in range(4)]
WEST = [9.6 + BAY * k for k in range(6)]                           # in line with the bays of the east side
LEDGE = dict(h=.16, out=.07, ext=.10, mat=STONE)
four = lambda w, h=2.5: Curtain(w, h, 4, [.36], mat="metal_pewter", glass="glass_window", cap=(.07, .05), hcap=(.07, .05), depth=.12, use="hall")
TALL = Curtain(3.4, 6.0, 3, [.2, .4, .6, .8], mat=GREY, glass="glass_window", cap=(.07, .06), hcap=(.07, .06), depth=.14, use="lobby")


def sheet(b, pts, z, tint, **kw):
    """Flat roof of rolled bitumen, its strips along x as in the photographs."""
    q = np.array(pts, float); x, y = q.T; q = q if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0 else q[::-1]; h = np.broadcast_to(z, len(q)); b.poly([(*p, v) for p, v in zip(q, h)], CAP, uv=np.c_[q[:, 1], -q[:, 0]], tint=tint, **kw)


def ledge(f, u, w, z):
    with f.on(u, z) as p: p.box(-w / 2 - .18, w / 2 + .18, -.14, .02, 0, .17, STONE, skip="B", lod=MID)


def bays(b, f, us, ground, top=True):
    """The pattern of the photograph: wide window on top, a narrower one below it, tall glass between stone piers at the ground, tan brick at the joint of two bays."""
    for u in us:
        if top: f.put(four(6.3), u, 28.85, floor=27.9); ledge(f, u, 6.3, 31.42)
        if ground is None: continue
        f.put(four(4.2), u, 24.0, floor=23.05); ledge(f, u, 4.2, 26.57); z = max(ground, float(max(b.ground(*f.point(u + d, .4)) for d in (-1.6, 0, 1.6))) + .06); f.put(Curtain(3.4, 21.4 - z, 3, [.2, .4, .6, .8], mat=GREY, glass="glass_window", cap=(.07, .06), hcap=(.07, .06), depth=.14, use="lobby"), u, z, floor=ground); ledge(f, u, 3.4, 21.46)
        for s in (-1, 1):
            c = u + s * BAY / 2
            if 1.3 < c < f.L - 1.3 and not (s < 0 and any(abs(v + BAY / 2 - c) < .1 for v in us)):
                zb = float(min(b.ground(*f.point(c + d, .4)) for d in (-1.3, 1.3))) - .4; f.put(Window(.42, 1.7, Fixed(1, 1), depth=.10, frame=.05, mat="bronze_dark", use="hall"), c, 16.7)
                with f.on(c, 0) as p: [p.box(a, e, -.05, .02, z0, z1, "brick_buff", skip="B", tint=112, lod=MID) for a, e, z0, z1 in ((-1.35, -.24, zb, 19.0), (.24, 1.35, zb, 19.0), (-.24, .24, zb, 16.68), (-.24, .24, 18.42, 19.0))]; p.quad((-1.35, -.05, zb), (1.35, -.05, zb), (1.35, -.05, 19.0), (-1.35, -.05, 19.0), "brick_buff", tint=112, lod=FAR)
                with f.on(c, 0, lod=FINE) as p: [p.quad((-1.35, -.056, z), (1.35, -.056, z), (1.35, -.056, z + .3), (-1.35, -.056, z + .3), "brick_red") for z in (16.15, 18.62)]; p.box(-1.4, 1.4, -.1, .02, 19.0, 19.14, STONE, skip="B")
                f.put(Window(.45, .45, Fixed(1, 1), depth=.08, frame=.05, mat="spandrel_teal", use="hall"), c, 24.9)


def ends(f):
    """The two ends of the west side: windows that run as far as the glass drum in the south, narrow ones in the corner of the brick tower in the north."""
    for z in (28.85, 24.0): f.put(Curtain(3.1, 2.5, 2, [.36], mat="metal_pewter", glass="glass_window", cap=(.07, .05), hcap=(.07, .05), depth=.12, use="hall"), 63.75, z); ledge(f, 63.7, 3.1, z + 2.57)
    for z in (28.85, 24.0, 18.9): f.put(Curtain(1.5, 2.5, 1, [.36], mat="metal_pewter", glass="glass_window", cap=(.07, .05), hcap=(.07, .05), depth=.40, use="stair"), 1.2, z)


def crown(w, top, sides=None):
    """Three lines, a frieze of darker panels with small pale squares, a plain top edge."""
    kw = dict(sides=sides) if sides else {}
    for z in (top - 2.25, top - 2.0, top - 1.75): w.band(z, P.band(.05, .09), STONE, lod=MID, **kw)
    w.band(top - 1.5, P.band(.03, .8), STONE, tint=104, **kw); w.band(top - .5, Profile(0, 0).to(.10, .03).to(.16, .14).to(.16, .5).to(0, .5), W, tint=T, **kw)


def south_part(b):
    p = [(-.8, 65.0), (XW, 65.0), (XW, YS), (53.9, YS), (53.9, 3.65), (XE, 3.65), (XE, YU)]; w = run(b, p, MT, mat=W, tint=T, closed=False, name="south part", shadow=False); rim(b, p[1:], MT, MR, .3, W, tint=T)
    r = [*p[1:], (-.8, YU), (-.8, 65.0)]; sheet(b, r, MR, 150); b.shadow(*prism_mesh(np.array(r), 10, MT)); crown(w, MT); ws, s, n, s2, e = w[1], w[2], w[3], w[4], w[5]
    w.zone(-9, 22.0, W, tint=T - 26); w.band(22.0, P.belt(.30, .08), STONE)
    u = lambda x: x - XW; bays(b, s, [u(x) for x in SOUTH[3:]], FL); bays(b, s, [u(x) for x in SOUTH[:3]], None); bays(b, ws, [65.0 - y for y in WEST], FL); ends(ws); bays(b, e, [y - 3.65 for y in EAST], FL)
    for f, us in ((s, [u(x) for x in SOUTH[3:]]), (ws, [65.0 - y for y in WEST]), (e, [y - 3.65 for y in EAST])):     # frieze: small pale squares over the joints
        for v in us:
            for c in (v - BAY / 2, v):
                if .6 < c < f.L - .6:
                    with f.on(c, MT - 1.28, lod=FINE) as q: q.box(-.2, .2, -.07, .02, 0, .4, "concrete_white", skip="B")
    e.pier(6.9, 11.4, 14, 33.0, .06, mat=BRICK, tint=BT, name="brick field"); g = float(b.ground(XE + .7, 11.6)) + .03; e.put(Door(1.9, 2.3, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 8.65, g); e.put(Curtain(4.4, 11.4, 4, [.09, .18, .27, .36, .45, .54, .63, .72, .81, .90], mat=GREY, glass="glass_window", cap=(.07, .06), hcap=(.07, .06), depth=.14, use="lobby"), 4.3, 15.35, floor=FL); e.put(four(4.4), 4.3, 28.85); s2.put(four(4.2), 6.8, 24.0); s2.put(four(6.3), 6.8, 28.85)
    with e.on(8.65, g + 2.8) as q: q.wall_light("pack")
    u5 = 55.1 - 3.65                                               # the last bay in the north: its foot is the roof of the link
    e.put(four(6.3), u5, 28.85, floor=27.9); ledge(e, u5, 6.3, 31.42); e.put(four(4.2), u5, 24.0, floor=23.05); ledge(e, u5, 4.2, 26.57); e.put(Curtain(3.4, 1.0, 3, mat=GREY, glass="glass_window", cap=(.07, .06), hcap=(.07, .06), depth=.14, use="lobby"), u5, 20.4, floor=20.1)
    q = rect(27.5, 39.1, 18.5, 29.1); k = run(b, q, 41.38, MR, mat=W, tint=T, name="penthouse", shadow=False, collide=False); rim(b, [*q, q[0]], 41.38, 40.68, .3, W, tint=T); sheet(b, q, 40.68, 70); k.band(41.18, P.belt(.2, .05), W, tint=T)
    k[2].pier(4.85, 5.0, MR, 41.18, .05, mat=STONE, name="joint"); k[0].put(Panel(3.0, 1.8, "louver", .06), 3.4, 37.4); k[0].put(Panel(1.8, 1.2, "louver", .06), 8.6, 38.0); k[0].put(Door(1.0, 2.1, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="service", use="stair", reader=False), 6.2, MR + .15)
    with k[0].on(6.2, MR + 2.75) as f: f.wall_light("pack")
    b.shadow(*prism_mesh(np.array(q), MR, 41.38))
    return w


def north_part(b):
    """Higher part with the landing pads, brick corner in the south-east, brick tower beside it. Its south wall stands on the roof of the south part."""
    bk = run(b, [(XE, YU), (NE, YU), (NE, BN)], 42.78, mat=BRICK, tint=BT, closed=False, name="brick corner", shadow=False); a = run(b, [(NE, BN), (NE, NN), (14.6, NN)], NT, mat=W, tint=T, closed=False, name="north part", shadow=False); e, n = a
    c = run(b, [(TE, YU), (XE, YU)], 42.7, MR, mat=W, tint=T, closed=False, name="north part above the roof", shadow=False, collide=False); R = rect(TE, NE, YU, NN); z4 = (41.78, 41.78, 41.42, 41.42); sheet(b, R, z4, 92); b.shadow(*prism_mesh(np.array(R), 10, NT))
    rim(b, [(TE, YU), (XE, YU)], 42.7, 41.7, .3, W, tint=T); rim(b, [(XE, YU), (NE, YU), (NE, BN)], 42.78, 41.7, .3, BRICK, cope=STONE, tint=BT); rim(b, [(NE, BN), (NE, NN), (14.6, NN)], NT, 41.4, .3, W, tint=T); b.quad((NE, BN, NT), (NE - .3, BN, NT), (NE - .3, BN, 42.78), (NE, BN, 42.78), BRICK, tint=BT, lod=MID)
    c.band(42.45, P.belt(.25, .06), STONE, lod=MID); a.band(34.0, P.belt(.40, .24), STONE); a.band(35.3, P.belt(.18, .10), STONE, lod=MID); a.band(NT - .5, P.belt(.5, .14), W, tint=T, sides=[e]); a.band(39.0, P.belt(.22, .10), STONE, lod=MID, sides=[n])
    b.slab([(NN - .05, 40.3), (NN + 1.7, 41.72), (NN + 1.7, 42.28), (NN + .75, 42.28), (NN - .05, 41.45)], TE, NE + .1, W, tint=T); a.zone(-9, 22.0, W, tint=T - 26); a.band(22.0, P.belt(.30, .08), STONE)
    old = [7.6 + BAY * k for k in range(6)]; us = [8.95 + BAY * k for k in range(6)]; ground = lambda f, u: float(b.ground(*f.point(u, .7))) + .03
    for u in us:
        n.put(four(6.2, 2.3), u, 28.85, floor=27.9); [n.put(four(4.1, 2.2), u, z, floor=z - 1.1) for z in (24.0, 19.15)]
    for u in (us[0] - BAY / 2, *(u + BAY / 2 for u in us)): n.put(Window(2.0, 2.2, Fixed(2, 1), depth=.12, mat="metal_pewter", use="hall"), u, 19.15)
    X = [0.15, *us, n.L - .2]                                         # frieze: long pale panels between short posts that stand over the windows
    for i in range(7):
        u0, u1 = X[i] + (.5 if i else 0), X[i + 1] - (.5 if i < 6 else 1.4)
        with n.on((u0 + u1) / 2, 0) as p: p.quad((-(u1 - u0) / 2, -.03, 35.75), ((u1 - u0) / 2, -.03, 35.75), ((u1 - u0) / 2, -.03, 38.6), (-(u1 - u0) / 2, -.03, 38.6), "marble_plain", tint=170)
    for u in (5.8, 12.7): [e.put(four(3.9, 2.2), u, z, floor=z - 1.1) for z in (28.85, 24.0, 19.15)]
    for z in (28.85, 24.0, 19.15): e.put(Window(1.1, 2.2, Fixed(1, 1), depth=.12, mat="metal_pewter", use="stair"), .85, z)
    lf = Leaf("g", (), stile=.08, handle="long"); z = ground(e, 7.6); e.put(Curtain(8.4, 2.7, [.25, .42, .58, .75], [.78], mat=GREY, glass="glass_curtain", cap=(.07, .08), hcap=(.07, .06), depth=.16, use="lobby", doors={2: lf}), 7.6, z, floor=z)
    shut = lambda wd, h: Door(wd, h, leaves=1, leaf=Leaf("p" * 9, tuple((k + 1) / 9 for k in range(8)), handle=None, hardware=False, stile=.04, kick=.0), mat="metal_panel_light", frame=.08, depth=.2, kind="dock", reader=False)
    for u in (old[0], old[0] + 6.0, old[2]): n.put(shut(3.4, 3.2), u, ground(n, u))
    for u in (old[1] + 2.0, old[4]): n.put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="service", use="stair"), u, ground(n, u))
    for f, u in ((n, old[0]), (n, old[1] + 2.0), (n, old[2]), (n, old[4]), (e, 7.6)):
        with f.on(u, ground(f, u) + 3.7) as p: p.wall_light("pack")
    pads(b); tower(b, ground)


def pads(b):
    """Two landing pads on low walls: grey deck with a pale edge, white cross, red letter, a cross of yellow bars since the place was closed, safety nets all round; walkways to them on posts."""
    DECK = 43.36
    for x0, x1 in ((27.0, 41.0), (54.75, 68.65)):
        y0, y1 = 72.8, 87.0; x, y, ny = (x0 + x1) / 2, (y0 + y1) / 2, 88.7
        b.box(x0 + .9, x1 - .9, y0 + .9, NN - .4, 41.3, 43.0, W, skip="TD", tint=T - 40, lod=MID); b.box(x0, x1, y0, y1, 43.0, DECK, "paint_bluegrey", tint=110, skip="D")
        for k in range(4): b.box(*((x0 + .2 + k * (x1 - x0 - .8) / 3), (x0 + .6 + k * (x1 - x0 - .8) / 3)), NN - .4, y1 - .2, 42.3, 43.0, "galvanized", skip="TD", lod=FINE)
        with b.at(x, y, DECK) as p:
            a, w, c = 4.57, 1.52, .012; h = (x1 - x0) / 2; v = (y1 - y0) / 2
            for q in ((-h, h, -v, -v + .28), (-h, h, v - .28, v), (-h, -h + .28, -v + .28, v - .28), (h - .28, h, -v + .28, v - .28)): p.poly([(q[0], q[2], c), (q[1], q[2], c), (q[1], q[3], c), (q[0], q[3], c)], "paint_white", lod=MID)
            p.poly([(-w, -a, c), (w, -a, c), (w, -w, c), (a, -w, c), (a, w, c), (w, w, c), (w, a, c), (-w, a, c), (-w, w, c), (-a, w, c), (-a, -w, c), (-w, -w, c)], "paint_white", tint=235)
            for q in ((-.75, -.5, -.95, .95), (.5, .75, -.95, .95), (-.5, .5, -.13, .13)): p.poly([(q[0], q[2], 2 * c), (q[1], q[2], 2 * c), (q[1], q[3], 2 * c), (q[0], q[3], 2 * c)], "paint_red", lod=FINE)
            p.poly([(h - 3.1, -v + .9, 2 * c), (h - .8, -v + .9, 2 * c), (h - .8, -v + 3.1, 2 * c), (h - 3.1, -v + 3.1, 2 * c)], "paint_white", tint=235, lod=MID)
            n_ = np.array([-(y1 - y0), x1 - x0]) / np.hypot(x1 - x0, y1 - y0) * .22                  # the bars of the closed pad
            for s in (1, -1): m = np.array([n_[0] * s, n_[1]]); q = [(-h * .97 * s, -v * .97), (h * .97 * s, v * .97)]; r = [(*(np.array(q[0]) + m), 3 * c), (*(np.array(q[0]) - m), 3 * c), (*(np.array(q[1]) - m), 3 * c), (*(np.array(q[1]) + m), 3 * c)]; p.poly(r if (np.cross(np.subtract(r[1], r[0])[:2], np.subtract(r[2], r[1])[:2]) > 0) else r[::-1], "paint_safety_yellow", tint=170)
        # nets: frames that slope up a little outward, corners cut
        O = [(x0 - .2, y0 - 1.7), (x1 + .2, y0 - 1.7), (x1 + 1.6, y0 - .3), (x1 + 1.6, ny - 1.4), (x1 + .2, ny), (x0 - .2, ny), (x0 - 1.6, ny - 1.4), (x0 - 1.6, y0 - .3)]; I = [(x0, y0), (x1, y0), (x1, y0), (x1, y1), (x1, y1), (x0, y1), (x0, y1), (x0, y0)]
        for i in range(8):
            j = (i + 1) % 8; q = [(*O[i], 43.46), (*O[j], 43.46), (*I[j], 43.2), (*I[i], 43.2)]; q = q[:3] if I[i] == I[j] else q
            b.poly(q, "hvac", tint=0, lod=MID); b.poly(q[::-1], "metal_pewter", tint=60, lod=MID); b.bar([(*O[i], 43.46), (*O[j], 43.46)], .07, .07, "galvanized", lod=FINE)
            if I[i] != I[j]:
                m = max(2, int(np.hypot(*np.subtract(O[j], O[i])) / 1.9))
                for k in range(m + 1): t = k / m; o, c_ = np.array(O[i]) + (np.array(O[j]) - O[i]) * t, np.array(I[i], float) + (np.array(I[j]) - I[i]) * t; b.bar([(*c_, 43.16), (*o, 43.44)], .05, .06, "galvanized", lod=FINE)
    Z = lambda x: 42.9 + (43.32 - 42.9) * (x - TE) / (45.0 - TE)              # the long walkway rises toward the pads
    def deck(q, z, **k): b.poly([(*p, z(p[0]) if callable(z) else z) for p in q], "concrete_white", tint=150, **k); b.poly([(*p, (z(p[0]) if callable(z) else z) - .3) for p in q[::-1]], "concrete_white", tint=70, lod=MID); n = len(q); [b.quad((*q[i], (z(q[i][0]) if callable(z) else z) - .3), (*q[(i + 1) % n], (z(q[(i + 1) % n][0]) if callable(z) else z) - .3), (*q[(i + 1) % n], z(q[(i + 1) % n][0]) if callable(z) else z), (*q[i], z(q[i][0]) if callable(z) else z), "concrete_white", tint=118, lod=MID) for i in range(n)]
    deck(rect(TE, 45.0, 65.2, 68.0), Z); deck(rect(45.0, 47.9, 61.3, 74.9), 43.34); deck(rect(41.0, 45.0, 74.9, 77.4), 43.34); deck(rect(45.0, 54.75, 74.9, 77.4), 43.34)
    for x in np.arange(15.0, 45.1, 5.0): b.box(x - .1, x + .1, 67.3, 67.5, 41.5, Z(x) - .3, "galvanized", skip="TD", lod=FINE)
    for q in ([(45.1, 68.2), (45.1, 74.7)], [(47.8, 74.7), (47.8, 61.4), (45.1, 61.4), (45.1, 65.0)], [(44.9, 65.3), (TE + .2, 65.3)], [(TE + .2, 67.9), (44.9, 67.9)]):          # low rails: kerbs seen from the air as thin pale lines
        for i in range(len(q) - 1): b.bar([(*q[i], (Z(q[i][0]) if q[i][0] < 45 else 43.34) + .1), (*q[i + 1], (Z(q[i + 1][0]) if q[i + 1][0] < 45 else 43.34) + .1)], .1, .12, "galvanized", lod=MID)
    # landing over the main roof with a rail and a caged ladder down to a pale patch
    b.box(45.3, 45.5, 61.5, 61.7, MR, 43.04, "galvanized", skip="TD", lod=MID); b.box(47.4, 47.6, 61.5, 61.7, MR, 43.04, "galvanized", skip="TD", lod=MID)


def tower(b, ground):
    """Brick tower in the north-west corner. Over the roofs its east face stands further west than at the ground, in the lidar straight on to the north end with a step of .7 m; what is broader at the ground ends under a small roof."""
    t = [(-.8, YU), (TE, YU), (TE, 85.0), (12.75, 85.0), (12.75, 89.1), (4.4, 89.1), (4.4, 83.0), (-.8, 78.6)]; k = run(b, t, TT, mat=BRICK, tint=BT, name="brick tower"); TB = 42.28
    low = run(b, [(14.6, NN), (14.6, 89.1), (12.75, 89.1)], TB, mat=BRICK, tint=BT, closed=False, name="foot of the tower"); sheet(b, [(12.75, NN + 1.7), (14.6, NN + 1.7), (14.6, 89.1), (12.75, 89.1)], TB, 40)
    for r, q in ((k, [k[i] for i in (4, 5, 6, 7)]), (low, list(low))): r.zone(-9, 18.6, STONE, tint=118); r.band(18.6, P.belt(.3, .08), STONE, sides=q)
    k.band(TT - .5, P.belt(.5, .10), STONE); rim(b, t + t[:1], TT, 52.45, .3, BRICK, cope=STONE, tint=BT); sheet(b, t, 52.45, 40)
    f = k[4]; z = ground(f, 3.15); f.put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 3.15, z)
    with f.on(3.15, z + 2.8) as p: p.wall_light("pack")
    d = k[1]; d.put(Door(1.1, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="service", use="stair", reader=False), 66.6 - YU, 42.95)          # from the walkway into the lift tower
    with d.on(66.6 - YU, 45.7) as p: p.wall_light("pack")


def drum(b):
    """Glass drum in the south-west: bars in tall and short rows, a band, a lower row of glass above it, a broad pale eave."""
    arc = lambda r, x0, x1, n: [(x, 22.19 - np.sqrt(r * r - (x - 9.9) ** 2)) for x in np.linspace(x0, x1, n)]; A = arc(33.6, -4.2, 23.8, 13); fine = np.array([(XW, YS), *A, (23.0, YS)]); G = {0: fine, 1: fine[[0, 1, 4, 7, 10, 13, 14]], 2: fine[[0, 1, 7, 13, 14]]}
    rows = [15.22, 16.05, 17.35, 18.15, 19.9, 20.75, 22.5, 23.3, 25.0, 25.55, 27.3]; z0 = 14.7; b.shadow(*prism_mesh(G[1], 13, 29.6))
    for l, q in G.items():
        c = run(b, [tuple(p) for p in q], 29.0, z0, mat="metal_panel_light", closed=False, name="drum", shadow=False, collide=l == 0, lod=(l,))
        for i, f in enumerate(c):
            n = {0: (4, 2, 5), 1: (4, 6, 5), 2: (4, 8, 5)}[l][0 if i == 0 else 2 if i == len(c) - 1 else 1]; w = f.L - .04; bars = [(z - 15.3) / (27.35 - 15.3) for z in rows[1:-1]] if l < 2 else [.25, .5, .75]
            f.put(Curtain(w, 12.05, n if l < 2 else 2, bars, mat=GREY, glass="glass_curtain", cap=(.06, .10), hcap=(.06, .10), depth=.05, use="lobby"), f.L / 2, 15.3, floor=FL); f.put(Curtain(w, 1.2, n if l < 2 else 2, 1, mat=GREY, glass="glass_dark", cap=(.06, .06), hcap=(.05, .05), depth=.10, use="lobby"), f.L / 2, 27.72, floor=27.3)
    # eave: flat pale underside, face that leans outward, roof
    E = [(-2.3, YS), *[(x, y) for x, y in arc(35.0, -5.75, 25.2, 15)], (24.3, YS)]; I = [(XW, YS), *arc(33.6, -4.2, 23.8, 15), (23.0, YS)]; E, I = np.array(E), np.array(I)
    for l, k in ((0, 1), (1, 3), (2, 7)):
        j = [0, *range(1, 16, k)]; j = j + [15] * (j[-1] != 15) + [16]; e, i = E[j], I[j]; m = e + (i - e) * .22; sm = dict(lod=(l,))
        for a in range(len(j) - 1): c = a + 1; b.quad((*e[c], 28.95), (*e[a], 28.95), (*i[a], 28.75), (*i[c], 28.75), "metal_panel_light", **sm); b.quad((*e[a], 28.95), (*e[c], 28.95), (*e[c], 29.62), (*e[a], 29.62), "metal_panel_light", tint=140, **sm)
        sheet(b, e, 29.62, 160, **sm)
    # ring of planting-high wall under the glass
    # porch between drum and block, sliding doors toward the drive
    V = [(23.7, -6.5), (30.0, -6.5), (30.0, YS)]; v = run(b, V, 19.05, mat=STONE, tint=120, closed=False, name="porch", shadow=False); level(b, [*V, (23.0, YS)], 19.0, "roof_membrane", tint=112); lf = Leaf("g", (), stile=.08, handle=None); f = v[0]
    f.put(Curtain(5.3, 3.0, [.17, .335, .5, .665, .83], [.76], mat=GREY, glass="glass_curtain", cap=(.07, .08), hcap=(.07, .06), depth=.14, use="lobby", doors={2: lf, 3: lf}), f.L / 2, 15.08, floor=15.08); v[1].put(Curtain(5.0, 3.0, 4, [.76], mat=GREY, glass="glass_curtain", cap=(.07, .08), hcap=(.07, .06), depth=.14, use="lobby"), v[1].L / 2, 15.2, floor=15.08)
    v.band(18.45, P.belt(.6, .16), "metal_panel_light"); b.mark("light", 28.9, -7.0, 18.6, light="spot")


def canopy(b):
    """White steel roof over the drive: six ochre columns in one row, beams that curve up toward the south, panes that let light through."""
    X = [26.6 + 4.05 * k for k in range(6)]; Y = np.array([-6.0, -7.3, -8.8, -10.2, -11.6, -12.9, -13.95]); Z = np.array([19.9, 20.08, 20.30, 20.47, 20.63, 20.71, 20.74]); D = np.array([.42, .66, .95, .80, .58, .40, .26]); x0, x1 = 25.5, 48.2
    BAYS = [(25.5, 27.55), (28.6, 32.1), (33.15, 36.65), (37.75, 41.2), (42.25, 45.85), (46.9, 48.2)]         # white panels; between them the strips are open: the aerial of October 2025 shows the ground there
    for l, k in ((0, [0, 1, 2, 3, 4, 5, 6]), (1, [0, 1, 3, 6]), (2, [0, 6])):
        y, z, d = Y[k], Z[k], D[k]; n = len(k)
        for i in range(n - 1):
            for u, v in BAYS if l else (): b.quad((u, y[i + 1], z[i + 1]), (v, y[i + 1], z[i + 1]), (v, y[i], z[i]), (u, y[i], z[i]), "paint_white", lod=(l,)); b.quad((u, y[i], z[i] - .1), (v, y[i], z[i] - .1), (v, y[i + 1], z[i + 1] - .1), (u, y[i + 1], z[i + 1] - .1), "paint_white", tint=112, lod=(l,))
            for x in ([x0 + .1, *X, x1 - .1] if l < 2 else [x0 + .1, x1 - .1]):
                for s in (-1, 1): q = [(x + s * .1, y[i + 1], z[i + 1] - d[i + 1]), (x + s * .1, y[i], z[i] - d[i]), (x + s * .1, y[i], z[i]), (x + s * .1, y[i + 1], z[i + 1])]; b.poly(q if s > 0 else q[::-1], "paint_white", lod=(l,))
                if l == 0: b.quad((x - .1, y[i], z[i] - d[i]), (x + .1, y[i], z[i] - d[i]), (x + .1, y[i + 1], z[i + 1] - d[i + 1]), (x - .1, y[i + 1], z[i + 1] - d[i + 1]), "paint_white", tint=116, lod=FINE)
    for i in range(6):                                             # near stage: frame strips and translucent panes
        a = (Y[i], Z[i]); c = (Y[i + 1], Z[i + 1]); mt = "paint_cream" if i in (1, 2, 4, 5) else "paint_white"
        for u, v in BAYS:
            for up in (1, 0): q = [(u, c[0], c[1] + .02 * up - .06 * (1 - up)), (v, c[0], c[1] + .02 * up - .06 * (1 - up)), (v, a[0], a[1] + .02 * up - .06 * (1 - up)), (u, a[0], a[1] + .02 * up - .06 * (1 - up))]; b.poly(q if up else q[::-1], mt, tint=128 if mt == "paint_white" else 150, lod=FINE)
    for y, z in zip(Y[[0, 3, 6]], Z[[0, 3, 6]]): b.bar([(x0, y, z - .02), (x1, y, z - .02)], .16, .26, "paint_white", lod=MID)
    for x in X:
        g = float(b.ground(x, -8.8)); b.box(x - .36, x + .36, -9.16, -8.44, g - .4, 19.35, "stucco_ochre", skip="D", lod=ALL, collide=True); b.box(x - .16, x + .16, -8.96, -8.64, 19.35, 19.9, "paint_white", skip="TD", lod=MID)
    for x in (30.65, 38.75, 46.85): b.mark("light", x - 2.0, -10.4, 20.2, light="spot")
    for k in range(9):
        x = 31.6 + 2.2 * k
        with b.at(x, -5.0, float(b.ground(x, -5.0))) as p: p.bollard(.95, .08, "paint_black")
    for u, v in BAYS: b.shadow(np.array([(u, -13.95, 20.6), (v, -13.95, 20.6), (v, -6.0, 20.3), (u, -6.0, 20.3)]), np.array([[0, 1, 2], [0, 2, 3]]))


def low_wing(b):
    """Low wing in the east: yard roof with cooling towers behind a pale screen, open for deliveries underneath on the north side."""
    x0, x1, y0, y1 = 75.4, 95.2, 50.6, 65.2; p = [(x0, y1), (x0, y0), (x1, y0), (x1, y1), (x0, y1)]; w = run(b, p, 27.5, mat=W, tint=T, closed=False, name="low wing", shadow=False); rim(b, p, 27.5, 20.05, 1.0, W, cope=STONE, tint=T); R = rect(x0, x1, y0, y1); sheet(b, R, 20.05, 120); l = run(b, [(XE, y0), (x0, y0)], 20.35, mat=W, tint=T - 26, closed=False, name="link", shadow=False, collide=True); rim(b, [(XE, y0), (x0, y0)], 20.35, 20.05, .3, W, tint=T); sheet(b, rect(XE, x0, y0, YU), 20.05, 190); b.shadow(*prism_mesh(np.array(R), 10, 27.5)); w.band(27.1, P.belt(.4, .10), STONE); w.band(20.0, P.belt(.3, .08), STONE)
    n = w[3]; ground = lambda f, u: float(b.ground(*f.point(u, .7))) + .03; shut = lambda wd, h: Door(wd, h, leaves=1, leaf=Leaf("p" * 9, tuple((k + 1) / 9 for k in range(8)), handle=None, hardware=False, stile=.04, kick=.0), mat="metal_panel_light", frame=.08, depth=.45, kind="dock", reader=False)
    z = max(ground(n, u) for u in (1.5, 6.0, 10.5, 13.5, 16.5, 19.0)); R = [n.recess(Void(wd, 17.55 - z, depth=2.6, passage=False), u, z, mat=W) for u, wd in ((5.9, 9.8), (15.9, 6.6))]; [r.put(shut(3.6, 2.7), u, z) for r, u in ((R[0], 2.6), (R[0], 7.2), (R[1], 3.3))]
    e, s = w[2], w[1]; e.put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 4.0, ground(e, 4.0)); [q.put(Panel(3.0, 1.2, "louver", .06), u, 17.6) for q, u in ((e, 9.4), (s, 4.0), (s, 10.0), (s, 16.0))]
    for f, u in ((n, 11.7), (e, 4.0)):
        with f.on(u, ground(f, u) + 4.0) as q: q.wall_light("pack")
    # one long cooling tower of four cells: louvres at its foot on both long sides, a pale deck, four wide fans in low rings
    X0, X1, Y0, Y1, D = 76.4, 93.6, 54.4, 62.3, 28.45; b.box(X0, X1, Y0, Y1, 20.05, D, "metal_panel_light", skip="D", lod=ALL); b.box(X0 - .02, X1 + .02, Y0 - .02, Y1 + .02, 20.7, 24.6, "louver", skip="TD", lod=MID)
    for x in np.linspace(X0, X1, 5): b.box(x - .09, x + .09, Y0 - .09, Y1 + .09, 20.05, D + .06, "galvanized", skip="D", lod=FINE)
    for k in range(4):
        with b.at(X0 + 2.15 + 4.3 * k, 58.35, D) as q:
            q.revolve(Profile(2.0, 0).to(1.92, .55).to(1.82, .55).to(1.82, .06), "metal_panel_light", tint=150, n=(20, 10, 0), caps=False); q.poly([(1.84 * np.cos(t), 1.84 * np.sin(t), .05) for t in np.linspace(0, 2 * np.pi, 15)[:-1]], "shadow_void"); q.poly([(.32 * np.cos(t), .32 * np.sin(t), .42) for t in np.linspace(0, 2 * np.pi, 9)[:-1]], "hvac", lod=MID)
            for a in range(8):
                t = np.radians(45 * a + 11 * k); c, e_ = np.array([np.cos(t), np.sin(t)]), np.array([-np.sin(t), np.cos(t)]); v = lambda r, h, z: (*(c * r + e_ * h), z); q.poly([v(.25, -.13, .36), v(1.74, -.25, .30), v(1.74, .25, .42), v(.25, .13, .40)], "hvac", tint=118, lod=MID)
    b.bar([(X0 + .1, Y0 + .1, D + 1.05), (X1 - .1, Y0 + .1, D + 1.05), (X1 - .1, Y1 - .1, D + 1.05), (X0 + .1, Y1 - .1, D + 1.05), (X0 + .1, Y0 + .1, D + 1.05)], .05, .05, "galvanized", lod=FINE)


def build():
    b = Building("egleston-south", "Former children's hospital, south block", osm=["way/122487428"], origin=(409.9, 284.2), angle=.35, floors=(FL, 20.1, 23.05, 27.9, 32.7, 37.5)); b.thrift = "far"; b.paving = getattr(b, "paving", [])
    south_part(b); north_part(b); drum(b); canopy(b); low_wing(b)
    b.note("egleston-south: the entrance side follows one photograph of about 2007; the coloured welcome sign on it is left out, the house has been closed since September 2024. On the west side the places of the windows come from an aerial that leans to the east, their bars and the ground floor repeat the other sides; service doors in the north and east are guesses.")
    return b


if __name__ == "__main__": build().save(budget=(50000, 8500, 1500), check="--check" in sys.argv)
