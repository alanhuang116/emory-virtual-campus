"""Emory Student Center (2019): white north and south halls on limestone bases, a glass atrium with a lantern, the stair street between them under one red eave with slats, a glass
bridge, terraces, and the stage on McDonough Field.

Frame: x to the south, y into the building (east), z = world height: the west plaza is at +0.8, the terraces and the plaza behind at +8.2. Walls from Emory's own outline, moved by
0.70 m south and 0.43 m east onto the lidar (17 walls, residual 6 cm); heights from the lidar; openings from the photographs of poses/student-center.json."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from kit import *
from kit.mesh import MAT

have = lambda *names: next(m for m in names if m in MAT)          # the first of these materials that exists
W, WH, RED, LIME, CAP = "stucco_bright", "paint_white", have("paint_brickred", "paint_signal_red"), "limestone", "limestone_plain"
GL, DK, MARB, SHELF, STRIP, STEEL, STEP, PAVE, ROOF = "glass_curtain", "glass_dark", "marble_plain", "paint_white", have("spandrel_teal", "glass_dark"), "aluminium", "step_granite", "walk_concrete", "roof_membrane"
GROUND, TERR, COPE, EAVE, TOP, BOX = .8, 8.25, 8.42, 17.42, 18.97, 21.13                                # levels: plaza, terraces, coping, red eave, white parapets, high boxes
SOF = EAVE - .35


def rect(x0, x1, y0, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def prof(*p): q = Profile(*p[0]); [q.to(*t) for t in p[1:]]; return q
def cuts(a, b, xs): return [(x - a) / (b - a) for x in xs]                                                  # cut positions for Curtain


NORTH = [(-.10, 3.35), (6.62, 1.61), (13.40, .17), (13.93, 3.10), (19.5, 2.22), (24.5, 1.54), (29.25, 1.10), (29.68, 6.45), (43.45, 5.95), (43.45, 2.07), (51.42, 2.30), (49.94, 30.86), (49.41, 40.72),
         (43.95, 40.72), (43.95, 43.05), (33.1, 43.5), (33.5, 47.46), (15.66, 50.52), (14.6, 46.62), (12.79, 46.94), (10.34, 38.52), (5.38, 20.28), (3.64, 13.32), (2.63, 13.59), (2.21, 11.78)]
SOUTH = [(64.91, 11.52), (72.87, 12.97), (80.74, 14.87), (89.99, 17.70), (83.43, 37.06), (84.56, 37.44), (81.14, 47.41), (69.19, 44.46), (69.50, 43.21), (60.18, 41.55)]
RING = [(-1.42, 2.62), (6.4, .60), (14.5, -1.05), (14.93, 2.02), (18.2, 1.45), (23.2, .76), (29.25, .13), (34.9, -.30), (39.0, -.52), (43.4, -.62), (52.93, -.50), (52.45, 6.47),
        (57.3, 6.95), (62.8, 7.7), (68.3, 8.5), (72.7, 9.35), (77.1, 10.3), (80.8, 11.2), (84.3, 12.2), (87.3, 13.05), (90.3, 14.1), (93.3, 15.2), (94.4, 15.6),
        (93.1, 18.9), (91.6, 23.6), (89.9, 28.6), (87.5, 34.6), (85.1, 41.0), (82.4, 48.7), (75.0, 46.95), (68.6, 45.4), (68.9, 43.5), (59.9, 41.9), (52.0, 41.0), (44.8, 40.9), (44.8, 43.85),
        (34.4, 44.3), (34.9, 48.6), (14.65, 52.1), (13.75, 48.0), (11.95, 48.3), (9.3, 38.7), (4.75, 21.9), (2.7, 14.1), (1.75, 14.3), (1.1, 12.0)]
line = lambda pts: (lambda x: float(np.interp(x, [p[0] for p in pts], [p[1] for p in pts])))
WEST_N, WEST_S = line(RING[3:11]), line(RING[11:23])


# ---------------------------------------------------------------------------------------------- white halls
def tall(w, h, m, head=.30, rows=(2.75, 4.05)):
    """Tall window of the upper floors: a wide and a narrow light, dark head, white bars; m = place of the mullion from the left."""
    return Window(w, h, Fixed(1, 1), div_x=[m - w / 2], div_z=[*rows, h - head], frame=.07, mullion=.07, mat=WH, glass=GL, depth=.30, lights={(0, len(rows)): Solid("glass_dark", .02), (1, len(rows)): Solid("glass_dark", .02)}, use="lobby")


def north(b):
    n = len(NORTH); z1 = [TOP] * n; z0 = [7.3] * n
    for i in (0, 1, 2, 22, 23, 24): z1[i] = BOX
    for i in (8, 9, 10, 11, 12): z1[i] = 17.30
    for i in (0, 1, 2, 23, 24): z0[i] = -.2
    for i in (3, 4, 5, 6, 7, 8): z0[i] = TERR - .15
    z0[9] = z0[10] = .2; z0[13] = z0[14] = 12.0
    w = b.walls(NORTH, z1, z0, W, name="north")
    f = w[0]; f.put(Curtain(6.0, 7.66, cols=cuts(0, 6.0, [1.35, 3.05, 3.65, 5.45]), rows=cuts(0, 7.66, [3.2, 4.2, 4.5, 7.35]), mat=WH, glass=GL, spandrel=(4,), cap=(.06, .06), depth=.12, use="stair"), 3.15, 8.05)
    f = w[24]; L = f.L; f.put(Curtain(8.1, 7.66, cols=cuts(0, 8.1, [1.0, 1.7, 3.6, 4.3, 6.2, 6.9]), rows=cuts(0, 7.66, [2.3, 4.2, 4.5, 7.35]), mat=WH, glass=GL, spandrel=(4,), cap=(.06, .06), depth=.12, doors={2: Leaf("g", ())}, use="stair"), L - 4.2, 8.15)
    w[1].put(Window(1.7, 8.97, Fixed(1, 1), div_z=[1.37, 4.65, 5.95, 8.65], frame=.07, mullion=.07, mat=WH, glass=GL, depth=.30, lights={(0, 4): Solid("glass_dark", .02)}, use="stair"), 1.46, 6.63)
    w[1].put(Panel(1.7, 2.0, W, .06), 1.46, 4.55)
    T = tall(2.35, 7.18, 1.83); w[3].put(T, 3.07, 8.42, use="office"); w[4].put(T, 2.68, 8.42, use="office"); w[6].put(tall(2.3, 7.1, 1.7), 2.6, 8.42, use="office")
    f = w[7]; xs = [31.45, 32.07, 33.93, 34.52, 36.4, 37.0, 38.87, 39.47, 41.35, 41.95]; a = 29.85; c = 43.35; H = 17.02 - TERR
    f.put(Curtain(c - a, H, cols=cuts(a, c, xs), rows=cuts(TERR, 17.02, [10.5, 11.45, 12.75, 16.15]), mat=WH, glass=GL, spandrel=(4,), cap=(.06, .08), depth=.10, use="lobby"), f.u_of((a + c) / 2, 6.2), TERR)
    hall(b, w)
    f = w[14]; f.put(Curtain(9.9, 3.5, cols=cuts(33.7, 43.6, [34.6, 35.2, 37.05, 37.65, 39.5, 40.1, 41.9, 42.5]), rows=[.3], mat=WH, glass=GL, cap=(.06, .08), depth=.10, use="office"), f.L / 2, 12.75)
    for y, wd in ((22.6, 3.2), (27.15, 3.5), (31.8, 3.6), (36.6, 3.4)): big_north(b, w, y, wd)
    f = w[21]; f.put(Window(2.0, 7.4, Fixed(1, 1), div_z=[2.75, 4.05, 7.1], frame=.07, mullion=.07, mat=WH, glass=GL, depth=.30, lights={(0, 3): Solid("glass_dark", .02)}, use="office"), f.L - 2.7, 8.2)
    f = w[16]
    for x0, x1 in ((24.1, 26.7), (29.1, 31.5)): f.put(tall(x1 - x0, 7.4, .6), f.u_of((x0 + x1) / 2, 48.6), 8.2, use="office")
    g = b.walls([(43.95, 40.72), (32.85, 40.72)], 12.0, 7.3, WH, closed=False, name="north-east glass")      # under the conference box: glass line, canopy
    g[0].put(Curtain(10.9, 3.7, cols=[.17, .23, .40, .46, .63, .69, .86, .92], rows=[.62], mat=WH, glass="glass_window", cap=(.06, .08), depth=.08, use="lobby"), g[0].L / 2, 8.2)
    b.deck([(32.9, 40.9), (49.6, 40.9), (49.6, 43.2), (33.1, 44.4)], 11.75, 12.02, WH, collide=False)
    b.flat_roof([NORTH[i] for i in (3, 4, 5, 6, 7)] + [(43.45, 5.95), (43.45, 40.72), (43.95, 40.72), *NORTH[14:23], (3.0, 11.9), (13.95, 11.9)], 17.95, ROOF, parapet=TOP - 17.95, thick=.3, wall_mat=W)
    b.walls([(13.93, 3.1), (15.1, 8.9), (21.3, 8.9), (21.3, 16.9), (8.7, 16.9), (8.7, 13.0), (2.63, 13.59)], BOX, 17.8, W, closed=False, name="north boxes", collide=False)
    b.poly([(x, y, 20.7) for x, y in [(-.05, 3.4), (6.62, 1.66), (13.35, .22), (15.05, 8.95), (21.25, 8.95), (21.25, 16.85), (8.75, 16.85), (8.75, 12.95), (2.63, 13.5), (2.25, 11.8)]], ROOF)


def big_north(b, w, y, wd):
    """One of the four big windows of the north wall with the dark fin beside it."""
    x = float(np.interp(y, [20.28, 38.52], [5.38, 10.34])); f = w.near(x, y); u = f.u_of(x, y)
    f.put(Window(wd, 7.4, Fixed(1, 1), div_x=[-wd / 2 + .75, wd / 2 - .75], div_z=[2.75, 4.05, 7.1], frame=.07, mullion=.07, mat=WH, glass=GL, depth=.30, lights={(i, 3): Solid("glass_dark", .02) for i in range(3)}, use="library"), u, 8.2)
    with f.on(u, 8.2) as p: p.box(-wd / 2 - .14, -wd / 2 - .01, -.45, 0, 0, 7.5, "paint_charcoal", skip="B", lod=MID)


def hall(b, w):
    """Glass atrium: west front with the main doors, long side along the stair, lantern above the roof."""
    Z = [3.25, 3.9, 6.9, 8.22, 11.52, 12.87, 16.2]; z0, z1 = .85, 17.03
    f = w[9]; a, c = .08, f.L - .08
    f.put(Curtain(c - a, z1 - z0, cols=cuts(a, c, [1.2, 1.8, 3.75, 4.3, 6.25, 6.85]), rows=cuts(z0, z1, Z), mat=WH, glass=GL, spandrel=(7,), cap=(.07, .10), depth=.08, doors={2: Leaf("g", ()), 4: Leaf("g", ())}, use="atrium"), (a + c) / 2, z0)
    with f.on(0, 3.9) as p: p.box(-.35, f.L + .35, -.42, 0, -.09, 0, WH, lod=MID)
    f = w[10]; a, c = .08, f.L - .08; ys = []; y = 1.15
    while y < c - .7: ys += [y, y + .6]; y += 2.45
    ys = [q for q in ys if q < c - .3]
    f.put(Curtain(c - a, z1 - z0, cols=cuts(a, c, ys), rows=cuts(z0, z1, Z), mat=WH, glass=GL, spandrel=(7,), cap=(.07, .10), depth=.08, use="atrium"), (a + c) / 2, z0)
    f = w[11]; a, c = 3.6, f.L - .08; f.put(Curtain(c - a, 17.03 - 8.2, cols=cuts(a, c, [4.35, 6.2, 6.8, 8.65, 9.25]), rows=cuts(8.2, 17.03, [11.52, 12.87, 16.2]), mat=WH, glass=GL, spandrel=(3,), cap=(.07, .10), depth=.08, use="atrium"), (a + c) / 2, 8.2)
    f = w[12]; a, c = .08, f.L - .08; f.put(Curtain(c - a, 17.03 - 8.2, cols=cuts(a, c, [.96, 2.88, 3.58, 5.1]), rows=cuts(8.2, 17.03, [10.6, 11.52, 12.87, 16.2]), mat=WH, glass=GL, spandrel=(4,), cap=(.07, .10), depth=.08, doors={1: Leaf("g", ()), 3: Leaf("g", ())}, use="atrium"), (a + c) / 2, 8.2)
    f = w[8]; a, c = .08, f.L - .08; f.put(Curtain(c - a, 17.03 - TERR, cols=cuts(a, c, [.75, 3.2]), rows=cuts(TERR, 17.03, [11.52, 12.87, 16.2]), mat=WH, glass=GL, spandrel=(3,), cap=(.07, .10), depth=.08, use="atrium"), (a + c) / 2, TERR)
    ring = [(43.45, 2.07), (51.42, 2.30), (49.41, 40.72), (43.45, 40.72)]; l = b.walls(ring, BOX, 17.3, WH, name="lantern")
    for f in l: n = max(3, int(round(f.L / 1.22))); f.put(Curtain(f.L - .16, 3.25, cols=n if n % 2 else n + 1, rows=[.6], mat=WH, glass=GL, cap=(.07, .08), depth=.06, use="atrium"), f.L / 2, 17.5)
    b.flat_roof(ring, 20.95, ROOF, parapet=BOX - 20.95, thick=.2, wall_mat=WH)


def south(b):
    z1 = [TOP] * 10; z1[5] = z1[6] = BOX; w = b.walls(SOUTH, z1, 7.3, W, name="south"); T = tall(2.45, 7.18, 1.85)
    w[0].put(T, w[0].u_of(68.5, 12.2), 8.42, use="office"); w[1].put(T, 1.75, 8.42, use="office")
    G = lambda L, n: Curtain(L - .1, 7.1, cols=n, rows=cuts(0, 7.1, [2.75, 4.05]), mat=WH, glass=GL, cap=(.07, .07), depth=.05, use="lobby")
    for i, (p, q) in enumerate((((80.93, 14.22), (84.25, 15.3)), ((85.6, 15.7), (89.08, 16.79)), ((90.28, 18.91), (89.1, 22.35)), ((88.6, 23.6), (87.41, 27.06)), ((87.17, 28.13), (85.96, 31.71)), ((85.61, 32.75), (84.39, 36.33)))):
        p, q = np.array(p, float), np.array(q, float); t = (q - p) / np.hypot(*(q - p)); m = np.array([-t[1], t[0]])          # glass box 0.65 m out of the wall, dark head, white shelf
        r = b.walls([p + m * .8, p, q, q + m * .8], 15.62, TERR - .1, "paint_charcoal", closed=False, name=f"bay {i}", shadow=False)
        for k, s in enumerate(r): s.put(G(s.L, 3 if k == 1 else 1), s.L / 2, TERR + .05)
        b.poly([(*c, 15.62) for c in (p, q, q + m * .8, p + m * .8)], "paint_charcoal")
        with r[1].on(0, 10.75) as f: f.box(-.1, r[1].L + .1, -.35, 0, 0, .09, WH, lod=MID)
    f = w[5]; f.put(Curtain(6.2, 7.45, cols=cuts(0, 6.2, [.6, 2.45, 3.05, 4.9, 5.5]), rows=cuts(0, 7.45, [3.6, 4.2, 4.5, 7.1]), mat=WH, glass=GL, spandrel=(4,), cap=(.07, .08), depth=.10, use="lobby"), f.L - 3.2, 8.2)
    f = w[6]; f.put(Curtain(8.5, 7.45, cols=cuts(0, 8.5, [.6, 2.45, 3.05, 4.9, 5.5, 7.35, 7.95]), rows=cuts(0, 7.45, [3.6, 4.2, 4.5, 7.1]), mat=WH, glass=GL, spandrel=(4,), cap=(.07, .08), depth=.10, use="lobby"), 4.35, 8.2)
    f = w[8]; f.put(tall(2.5, 7.4, .7), f.L - 2.9, 8.2, use="lobby")
    f = w[9]
    for ya, yb in ((25.2, 22.3), (20.4, 17.5)): m = (ya + yb) / 2; f.put(tall(2.9, 7.18, 1.85), f.u_of(float(np.interp(m, [11.52, 41.55], [64.91, 60.18])), m), 8.42, use="office")
    b.flat_roof(SOUTH, 17.95, ROOF, parapet=TOP - 17.95, thick=.3, wall_mat=W)
    b.walls([(80.9, 47.1), (71.2, 44.7), (72.0, 36.4), (84.2, 37.3)], BOX, 17.8, W, closed=False, name="south-east box", collide=False)
    b.poly([(x, y, 20.8) for x, y in ((72.0, 36.4), (84.4, 37.5), (81.1, 47.3), (71.2, 44.7))], ROOF)
    with b.at(78, 28, 17.95, rot=-18) as p: p.box(-4, 4, -5.5, 5.5, 0, 2.6, W, top=ROOF, skip="D")


# ---------------------------------------------------------------------------------------------- limestone bases with their shopfronts
def shop(w, doors=None, h=5.55, narrow=.24):
    """One half of a double bay: white marble panel, a row of upper lights, the light shelf, tall lights; narrow, wide, narrow."""
    return Curtain(w, h, cols=[narrow, 1 - narrow], rows=cuts(.8, .8 + h, [2.95, 4.05, 5.0]) if doors else cuts(.8, .8 + h, [4.05, 5.0]), mat=WH, glass="glass_window", spandrel=(3,) if doors else (2,), spandrel_mat=MARB, cap=(.07, .06), depth=.42, doors=doors, use="hall")


def shelf(f, u, w):
    with f.on(u, 4.1) as p: p.box(-w / 2 - .1, w / 2 + .1, -.42, 0, -.08, 0, SHELF, skip="B", lod=MID)


def bays(f, u0, u1, z=.8, doors=None):
    """A double bay between two piers with the green strip in its middle; f = the limestone wall."""
    m = (u0 + u1) / 2; s = .32
    for k, (a, c) in enumerate(((u0, m - s), (m + s, u1))): f.put(shop(c - a, doors if doors and k == 1 else None), (a + c) / 2, z); shelf(f, (a + c) / 2, c - a)
    f.put(Panel(2 * s - .10, 5.55, STRIP, .30), m, z)


def bases(b):
    n = [(13.78, 2.75), (20.0, 1.77), (28.8, .73), (38.4, .28), (42.69, .20), (42.69, -.65), (43.48, -.65), (43.50, 2.2)]; w = b.walls(n, COPE, -.2, LIME, closed=False, name="north base", uv0=(0, COPE % .6))
    bays(w[1], .45, 8.35); bays(w[2], .55, 9.05, doors={1: Leaf("g", ())})
    b.poly([(x, y, COPE) for x, y in [(13.8, 2.75), (20.0, 1.77), (28.8, .73), (38.4, .28), (42.69, .20), (42.69, -.65), (43.48, -.65), (43.48, .7), (38.4, .72), (29.5, 1.2), (29.4, 2.6), (13.95, 3.4)]], CAP)
    b.poly([(x, y, TERR + .02) for x, y in [(29.3, .9), (38.4, .6), (43.5, .5), (43.5, 6.0), (29.6, 6.5)]], PAVE); b.collide_quad((29.3, .7, TERR), (43.5, .3, TERR), (43.5, 6.0, TERR), (29.6, 6.5, TERR))
    b.handrail([(29.45, 1.0, COPE), (38.4, .52, COPE), (43.05, .44, COPE), (43.05, -.4, COPE), (43.4, -.4, COPE)], h=.98, mat=STEEL, kind="bars", rails=5, post=1.5, collide=True)
    s = [(57.95, 33.2), (60.0, 6.9), (60.84, 7.0), (60.75, 7.95), (65.47, 8.63), (66.12, 3.34), (66.95, 3.46), (66.85, 4.27), (77.31, 6.34), (88.27, 9.31), (98.97, 13.02), (99.22, 12.27), (100.0, 12.5), (99.55, 13.75), (84.17, 52.93), (78.9, 51.7), (62.0, 46.0)]
    w = b.walls(s, COPE, -1.3, LIME, name="south base", uv0=(0, COPE % .6)); f = w[3]; L = f.L          # w[3]: recessed wall with the south doors
    f.put(Curtain(L - .3, 4.85, cols=cuts(0, L - .3, [.45, 1.35, 1.75, 2.65, 3.05, 3.95]), rows=cuts(.8, 5.65, [2.95, 3.55, 4.1]), mat=WH, glass="glass_window", cap=(.07, .06), depth=.25, doors={1: Leaf("g", ()), 3: Leaf("g", ()), 5: Leaf("g", ())}, use="lobby"), L / 2, .8)
    with f.on(L / 2, 4.1) as p: p.box(-L / 2 + .02, L / 2 - .02, -.55, 0, -.09, 0, SHELF, skip="B", lod=MID)
    bays(w[7], 1.9, 10.4); bays(w[8], 1.1, 9.4); bays(w[9], .7, 8.1)
    f = w[13]; f.put(shop(3.3), 4.6, .8); shelf(f, 4.6, 3.3); bays(f, 8.1, 16.5); bays(f, 17.9, 26.6, doors={1: Leaf("g", ())})      # south front: one single bay, two double ones, then small windows
    for u in (32.4, 33.9, 37.6): f.put(Window(1.0, 2.0, Fixed(1, 1), mat=WH, frame=.06, glass="glass_window", depth=.25, use="office"), u, 4.2)
    ins = [(58.3, 33.2), (60.35, 7.3), (60.6, 7.35), (60.5, 8.25), (65.8, 9.0), (66.45, 3.75), (66.6, 3.8), (66.55, 4.6), (77.2, 6.72), (88.13, 9.68), (99.2, 13.5), (83.95, 52.55), (79.0, 51.35), (62.0, 45.7)]
    b.poly([(x, y, TERR) for x, y in ins], PAVE)
    for q in (((58.3, 33.2), (60.35, 7.3), (65.8, 9.0), (64.5, 40)), ((66.45, 3.75), (77.2, 6.72), (77.2, 14), (65.8, 11.6)), ((77.2, 6.72), (88.13, 9.68), (88.13, 17.2), (77.2, 14)), ((88.13, 9.68), (99.2, 13.5), (92.0, 32.0), (83, 32)), ((83, 32), (92.0, 32.0), (83.95, 52.55), (79.0, 51.35)), ((79.0, 51.35), (62, 45.7), (62, 40), (83, 40))):
        b.collide_quad(*[(*c, TERR) for c in q])
    rim = [(58.12, 33.2), (60.18, 7.1), (60.67, 7.17), (60.6, 8.1), (65.63, 8.82), (66.28, 3.55), (66.78, 3.62), (66.7, 4.42), (77.26, 6.53), (88.2, 9.5), (99.1, 13.25), (99.4, 12.45), (99.8, 12.58), (99.35, 13.75), (84.05, 52.75), (78.95, 51.5)]
    b.sweep(rim, prof((-.18, 0), (.20, 0), (.20, .03), (.17, .045), (-.17, .045)), CAP, z=COPE - .02, lod=MID)
    b.handrail([(x, y, COPE) for x, y in [(58.12, 31.5), (60.1, 7.3), (65.7, 8.95), (66.35, 4.5), (77.26, 6.6), (88.2, 9.55), (98.9, 13.3), (91.5, 33.0), (84.05, 52.4)]], h=.98, mat=STEEL, kind="bars", rails=5, post=1.5, collide=True)


# ---------------------------------------------------------------------------------------------- stair street and bridge
def stair(b):
    """Three flights with 42 risers in all; on the right wide granite blocks to sit on, two risers each."""
    rise = (8.17 - .8) / 42; z = .8; run = .345
    for n, y in ((13, 11.4), (14, 18.25), (15, 25.5)):
        zt = z + n * rise; yt = y + (n - 1) * run; dep = 2.75; x = 53.55 - (yt - 11.3) * .0523
        with b.at(x, yt, zt, rot=3) as p:
            p.steps(5.35, n, rise=rise, run=run, mat=STEP, landing=dep, below=.6)
            for x0 in (-2.55, 0.0, 2.62): p.handrail([(x0, .15, 0), (x0, -(n - 1) * run - .1, -n * rise)], h=.92, r=.021, mat=STEEL, end=.3)
        k = n // 2
        with b.at(x + 4.22, yt, zt, rot=3) as p: p.steps(3.1, k, rise=n * rise / k, run=(n - 1) * run / (k - .6), mat=STEP, landing=dep, below=.6)
        z = zt
    b.poly([(50.0, 30.3, 8.18), (58.4, 30.8, 8.18), (58.0, 41.0, 8.2), (49.5, 41.0, 8.2)], PAVE); b.collide_quad((49.9, 30.2, 8.17), (58.6, 30.7, 8.17), (58.0, 41.0, 8.2), (49.4, 41.0, 8.2))
    b.pit([(51.2, 11.9), (59.2, 12.4), (57.9, 31.0), (50.2, 30.6)], .2)


def bridge(b):
    lo, hi = 11.35, 17.25; ring = [(49.85, 31.02), (55.82, 31.27), (61.72, 32.06), (61.2, 35.36), (55.48, 34.60), (49.68, 34.21)]
    for name, run in (("bridge west", ring[:3]), ("bridge east", ring[3:])):
        for f in b.walls(run, hi, lo, W, closed=False, name=name): f.put(Curtain(f.L - .1, 3.55, cols=4, rows=1, mat="paint_black", glass=GL, cap=(.03, .02), hcap=(.05, .02), depth=.10, use="lobby"), f.L / 2, 12.45)
    b.poly([(x, y, lo) for x, y in ring[::-1]], WH); b.poly([(x, y, hi) for x, y in ring], ROOF)


# ---------------------------------------------------------------------------------------------- the red eave
def strip(f, x0, x1, a, c, n=10):
    """Open field between two lines parallel to the front edge f, a and c metres behind it."""
    xs = np.linspace(x0, x1, n); return [(x, f(x) + a) for x in xs] + [(x, f(x) + c) for x in xs[::-1]]


def fields():
    s = [(93.1, 18.9), (91.6, 23.6), (89.9, 28.6), (87.5, 34.6)]
    return [[(53.0, 7.75), (57.3, 8.1), (62.8, 8.85), (63.6, 9.0), (63.75, 11.4), (60.9, 30.2), (51.45, 30.2), (52.6, 7.7)], strip(WEST_N, 29.7, 51.9, .38, 1.45), strip(WEST_S, 65.0, 91.8, .38, 1.45, 14),
            [(51.2, 35.6), (59.5, 36.3), (59.0, 40.9), (50.9, 40.0)], [(x - .45, y) for x, y in s] + [(x - 1.5, y - .3) for x, y in s[::-1]]]


def clip(poly, x):
    """The stretches of the line x = const inside a plan polygon."""
    ys = sorted(ya + (yb - ya) * (x - xa) / (xb - xa) for (xa, ya), (xb, yb) in zip(poly, poly[1:] + poly[:1]) if (xa <= x) != (xb <= x)); return list(zip(ys[::2], ys[1::2]))


def eave(b):
    ccw = lambda r: r if sum(a[0] * c[1] - c[0] * a[1] for a, c in zip(r, r[1:] + r[:1])) > 0 else r[::-1]; F = [ccw(f) for f in fields()]
    b.extrude(RING, SOF, EAVE, RED, holes=F, bottom=True, lod=MID, bevel=0); b.extrude(RING, SOF, EAVE, RED, bottom=True, lod=FAR, bevel=0)
    b.sweep(RING, prof((0, -.095), (.06, -.095), (.06, 0), (0, 0)), RED, z=EAVE + .004, closed=True, lod=FINE)
    for f in F:
        x0, x1 = min(p[0] for p in f), max(p[0] for p in f)
        for lv, step, t in (((0,), .33, .05), ((1,), .66, .11)):
            for x in np.arange(x0 + step / 2, x1, step):
                for ya, yb in clip(f, x):
                    if yb - ya > .25: b.box(x - t / 2, x + t / 2, ya, yb, SOF + .06, EAVE - .03, RED, skip="FBT" if lv == (1,) else "FB", lod=lv, bevel=0)
    for y in (11.6, 15.6, 19.6, 23.6, 27.4, 30.2):                 # beams across the stair
        x0 = 51.42 - .0518 * (y - 2.3) + .02; x1 = 64.91 - (y - 11.52) * .1575 - .02 if y > 11.52 else 64.9; b.box(x0, x1, y - .14, y + .14, SOF - .30, SOF + .05, RED, skip="LRT", lod=MID, bevel=0)
    for k in (.33, .68): b.bar([(52.6 + 11 * k, 7.9 + 1.2 * k, SOF + .12), (51.45 + 9.45 * k, 30.2, SOF + .12)], .40, .34, RED, lod=MID)      # and two along it


# ---------------------------------------------------------------------------------------------- roof and stage
def roof_things(b):
    for x, y in ((12, 23.3), (17.4, 23.3), (22.9, 23.3), (22, 35.5)):
        with b.at(x, y, 18.0) as p: p.quad((-1.75, -5, .9), (1.75, -5, .35), (1.75, 5, .35), (-1.75, 5, .9), have("solar_array", "solar_panel")); p.quad((-1.75, 5, .85), (1.75, 5, .3), (1.75, -5, .3), (-1.75, -5, .85), "paint_grey", lod=MID)
    for y in (13.3, 28.9): b.duct([(28.5, y, 18.6), (43.4, y, 18.6)], w=1.0, h=.9, mat="hvac")


def stage(b):
    """Open-air stage on McDonough Field: dark standing-seam roof on four steel columns, a white platform."""
    c = np.array([(29.37, -42.93), (35.17, -31.73), (19.17, -21.73), (12.67, -33.23)]); z = (11.3, 9.7, 9.7, 11.3); top = [(*c[i], z[i]) for i in range(4)]; low = [(x, y, q - .28) for x, y, q in top]; m = c.mean(0)
    b.poly(top, "roof_metal_dark"); b.poly(low[::-1], "paint_black")
    for i in range(4): j = (i + 1) % 4; b.quad(low[i], low[j], top[j], top[i], "paint_black")
    for i in range(4): q = m + (c[i] - m) * .72; b.pipe([(*q, .4), (*q, 10.5 + (.55 if i in (0, 3) else -.55) - .25)], .14, "paint_black", n=(10, 6, 4)); b.collide_box(q[0] - .14, q[0] + .14, q[1] - .14, q[1] + .14, 0, 4)
    b.extrude([tuple(m + (p - m) * .8) for p in c], .2, 2.45, "concrete_white", cap_mat="walk_concrete", collide=True)


def build():
    b = Building("student-center", "Emory Student Center", osm=["way/761840928", "way/51301588"], origin=(7.23, 359.67), angle=-90, floors=(.8, 8.25, 12.4))
    north(b); south(b); bases(b); stair(b); bridge(b); eave(b); roof_things(b); stage(b)
    b.note("Student Center: first export with masses, glass and materials; walls and heights are measured, small parts follow.")
    return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 2000), check="--check" in sys.argv)
