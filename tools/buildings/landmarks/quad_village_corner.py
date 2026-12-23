"""The corner building of Emory Village, 1593 North Decatur Road (1920s), OSM way/51294612, with its patio and the edge of the raised plaza in front of it.

Frame: x runs west along the gabled front from its east corner, y into the building, z = world height; origin (-124.2, -305.1), angle 155.
Fronts from three photographs of 2022 to 2025 solved together (rms 2.7 px), the east part, the glass roof and the granite walls from a wide picture of March 2017
(rms 3.0 px), roofs, parapets and ground from the 2018 lidar.  Painted white as in the newest picture.  Signs are blank on purpose; the house number is the real one."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import numpy as np
from kit import *
from kit.mesh import prism_mesh
from _quad_village import *

WB, BR, RED, MEM, BLK, WHT, GRA, CON = "brick_whitewash", "brick_red", "brick_oxblood", "roof_membrane", "paint_black", "paint_white", "granite_ashlar", "walk_concrete"
F0, F1, R1, W1 = (.09, .52), (7.03, .52), (15.96, 4.83), (4.30, 25.45)                  # gabled front, end of the front that turns back, west wall
G0, G1, G2, H1 = (-13.46, 6.55), (-7.98, 3.76), (-6.10, 7.46), (-2.55, .62)             # brick gable of the east part, its side wall, bend of the glazed room
RING = [F0, F1, R1, W1, (5.5, 27.5), (.15, 30.85), (-.9, 29.33), (-2.5, 29.8), (-9.6, 17.65), (-7.26, 16.37), G0, G1, H1]
FLOOR, PATIO, BEAM = -9.34, -9.36, -6.95
Y3 = lambda q, z: (*q, z)


def row(x, y):
    """A point of the frame of quad_village_row.py in this one."""
    a, b = np.radians(198.37), np.radians(155); X, Y = -146.53 + x * np.cos(a) - y * np.sin(a) + 124.2, -301.61 + x * np.sin(a) + y * np.cos(a) + 305.1; return (float(X * np.cos(b) + Y * np.sin(b)), float(-X * np.sin(b) + Y * np.cos(b)))


def front_line():
    """Upper edge of the street gable, distances from its middle."""
    a = [(0, -2.87), (.13, -2.88), (.27, -2.925), (.40, -2.99), (.40, -2.89), (.57, -2.89), (.57, -3.12), (.685, -3.12), (.685, -3.347), (1.23, -3.347)] + [(1.45 - .22 * np.cos(t), -3.60 - .184 * np.sin(t)) for t in np.radians((0, 25, 50, 72, 90))]
    a += [(2.70 + .20 * t, -3.784 + .149 * (3 * t * t - 2 * t ** 3)) for t in np.linspace(0, 1, 7)] + [(3.45, -3.635)]; return [(-x, z) for x, z in a[::-1][:-1]] + a


def east_line(L=6.15):
    """Upper edge of the plain brick gable of the east part, measured along the wall from its left end (picture of 2017 and lidar)."""
    hollow = [(1.0 + .60 * np.sin(t), -3.72 - .65 * np.cos(t)) for t in np.radians((0, 25, 50, 72, 90))]; a = [(0, -4.12), (1.0, -4.12)] + hollow + [(1.93, -3.72)] + [(L / 2 - (L / 2 - 1.93) * np.cos(t), -3.72 + .44 * np.sin(t)) for t in np.radians((20, 45, 68))]
    return a + [(L / 2, -3.28)] + [(L - x, z) for x, z in a[::-1]]


def build():
    b = Building("village-corner", "Emory Village, 1593 North Decatur Road", osm=["way/51294612"], origin=(-124.2, -305.1), angle=155, floors=(FLOOR,)); b.services = "house"
    w = b.walls(RING, [-4.74, -4.60, -5.50, -5.20, -5.55, -5.8, -5.7, -5.20, -5.20, -5.45, -4.38, -6.64, -6.64], mat=BR, name="body"); f, r = w[0], w[1]
    for g in (f, r, w[11], w[12]): g.zone(-12, 0, WB)
    street_gable(b); shop(f); side_front(r); east(b, w); glass_room(b, w); roofs(b); others(b, w)
    canopy(b); garden(b); rack(b); plaza(b)
    for x, y, z in ((.55, -5.05, -9.44), (6.45, -5.20, -9.52), (1.95, -1.15, -9.37), (5.14, -1.0, -9.37)):
        with b.at(x, y, z) as p: acorn_lamp(p)
    for t in ("Emory Village corner building: street fronts painted white as in the newest photograph (it was taken while the painters were at work); signs are blank on purpose, the bell-shaped fixture on top of the gable is left out.",
              "Emory Village corner building: the east part, its awnings and the glass roof follow a picture of 2017, their colours may have changed; west, south and south-east walls with their windows and doors are guesses, only their heights are measured.",
              "Emory Village corner building: the east one of the three crested gables is only known from the lidar and drawn like the west one, which two pictures show; the strings of lamps on the steel frame over the terrace, tables and tubs are left out.",
              "Emory Village corner building: two of the four plaza lamps had lost their globes in the pictures of 2022 to 2025, all are drawn complete; furniture on the patio is left out; the floor of the patio is taken as level."): b.note(t)
    why = "a shop window seen in %s with its foot hidden: sill taken level with the photographed one of the shop front beside it (.5 m)"
    for x, y, t in ((14.76, 4.44, "Savi_whitewasned.png"), (11.81, 3.02, "Savi_whitewasned.png"), (-9.68, 4.86, "a picture of March 2017")): b.foot_ok(4, why % t, x=x, y=y, r=1.5)
    return b


# ---------------------------------------------------------------------------------------------- the gabled block: three crested fronts of the same design
SW, SE = [(6.96, .56), (7.19, 7.25)], [(.02, 7.25), (.16, .56)]                            # side gables toward the west and the east (lidar; the western one also in two pictures)


def crest(b, path, name, *, k=1.0, m=None, z0=-4.95, lo=None, hi=None, rich=True, ends=(), seed=8):
    """Brick field under a stepped cream crest with its plaques. path: foot of the wall, outside on the right; k: half length by 3.45; m: middle along the wall; lo, hi: where the coping of the
    neighbour round the corner takes over; ends: sides (-1, 1) whose narrow end is seen; rich: all small beads."""
    L = np.asarray(front_line()) * (k, 1); g = b.walls(path, -3.95, z0, mat=RED, closed=False, name=name)[0]; m = g.L / 2 if m is None else m; low = lowered(L, .07); g.gable(*[(float(np.clip(m + x, 0, g.L)), float(z)) for x, z in low]); e = L[0, 1]
    C = np.vstack([[(lo, e)] if lo is not None else np.zeros((0, 2)), L[(L[:, 0] > (lo if lo is not None else -9)) & (L[:, 0] < (hi if hi is not None else 9))], [(hi, e)] if hi is not None else np.zeros((0, 2))]); w = g.L / 2 - .001
    with g.on(m, 0) as p:
        coping(p, C, -.05, .42, h=.145, cuts=[s * v * k for v in (.13, .40, .57, .685, 1.23, 1.45, 2.70, 2.90) for s in (-1, 1) if C[0, 0] + .05 < s * v * k < C[-1, 0] - .05], block=.42 if rich else .8, seed=seed); p.poly([(x, .40, z) for x, z in [(low[-1, 0], z0 + .05), (low[0, 0], z0 + .05)] + [tuple(v) for v in low]], BR, lod=MID)
        for s in ends: q = [(s * w, 0, z0 + .05), (s * w, .40, z0 + .05), (s * w, .40, -3.72), (s * w, 0, -3.72)]; p.poly(q if s > 0 else q[::-1], RED, lod=MID)
        for s in (-1, 1):
            u = s * 3.19 * k; p.plate([(u - .205, -4.04), (u + .205, -4.04), (u + .205, -3.79), (u - .205, -3.79)], .045, TC, lod=MID); p.plate([(u - .135, -4.305), (u + .135, -4.305), (u + .135, -4.045), (u - .135, -4.045)], .035, TC, lod=MID); p.plate([(u - .08, -4.44), (u + .08, -4.44), (u + .08, -4.31), (u - .08, -4.31)], .03, TC, lod=FINE); p.disc(u, -.045, -3.92, .095, .028, TC, n=12 if rich else 8, r1=.075)
            p.plate([(min(s * .55, s * 1.07), -3.61), (max(s * .55, s * 1.07), -3.61), (max(s * .55, s * 1.07), -3.505), (min(s * .55, s * 1.07), -3.505)], .03, TC, lod=MID); p.box(min(s * .43, s * .55), max(s * .43, s * .55), -.06, 0, -3.36, -3.24, TC, skip="B", lod=FINE)
            if rich: p.disc(u, -.073, -3.92, .05, .012, TC, n=8, r1=.03); [p.disc(u + q, -.035, z, .034, .014, TC, n=6, r1=.02) for q, z in ((-.07, -4.11), (.07, -4.11), (0, -4.17), (-.07, -4.23), (.07, -4.23))]; [p.disc(s * (.60 + .087 * j), -.03, -3.557, .032, .012, TC, n=6, r1=.02) for j in range(6)]
        p.plate([(-.53, -3.71), (.53, -3.71), (.53, -3.28), (-.53, -3.28)], .035, TC, lod=MID)
        if rich: medallion(p, 0, -3.51, r=.305, y=-.035)
        else: p.disc(0, -.035, -3.51, .305, .07, TC, n=16, lod=MID, r1=.29); p.disc(0, -.105, -3.51, .19, .03, TC, n=8, r1=.05)
        for a, z0_, z1 in ((.205, -4.04, -3.745), (.17, -4.41, -4.045), (.055, -4.63, -4.505)): p.plate([(-a, z0_), (a, z0_), (a, z1), (-a, z1)], .035, TC, lod=MID if a > .1 else FINE)
        for z in (-4.13, -4.23, -4.33) if rich else (): [p.box(x - .03, x + .03, -.052, -.034, z - .035, z + .035, TC, skip="B", lod=FINE) for x in (-.1, 0, .1)]
    A, B = np.array(path[0]), np.array(path[1]); d = (B - A) / g.L; n = np.array([-d[1], d[0]]); M = A + d * m; b.shadow(*prism_mesh(np.array([A, B, B + n * .4, A + n * .4]), -5, -3.7)); b.shadow(*prism_mesh(np.array([M - d * 1.2, M + d * 1.2, M + d * 1.2 + n * .4, M - d * 1.2 + n * .4]), -3.8, -3.2)); return g


def street_gable(b):
    crest(b, [(.17, .555), (6.95, .555)], "gable", m=3.41); crest(b, SW, "gable west", k=.974, z0=-6.3, lo=-2.93, rich=False, ends=(1,), seed=3); crest(b, SE, "gable east", k=.974, z0=-6.9, hi=2.93, rich=False, ends=(-1,), seed=5)
    b.poly([(*F0, -6.95), (.09, .60, -6.95), (.09, .60, -4.9), (*F0, -4.9)][::-1], RED, lod=FINE); b.poly([(.09, .60, -6.95), (.17, .60, -6.95), (.17, .60, -4.9), (.09, .60, -4.9)], RED, lod=FINE)
    for x, y in ((.353, .74), (6.73, .74), (6.99, 7.0), (.215, 7.0)):
        with b.at(x, y, -3.635) as p: urn(p, h=.83, plinth=0)
    # cornice with its short returns, dentils and sixteen lion heads
    b.sweep([(.09, .95), F0, F1, (7.03, .95)], lion_profile(.78), TC, z=-5.10)
    fr = b.walls([F0, F1], -4.9, -5.0, mat=WB, closed=False, shadow=False, collide=False, name="cornice", lod=FINE)[0]; lion_cornice(fr, -5.10, .0, fr.L, step=.433, k=.78)
    # behind the side gables the parapet runs on level to the end of the block
    for path, z0 in (([SW[1], (7.35, 12.4)], -6.3), ([(-.02, 12.4), SE[0]], -6.9)):
        b.walls(path, -4.14, z0, mat=BR, closed=False, thick=.3, inner=MEM, name="parapet"); d = np.array(path[1]) - path[0]; n = np.array([-d[1], d[0]]) / np.hypot(*d) * .14; b.bar([(*(np.array(q) + n), -4.12) for q in path], .38, .05, "aluminium")


def shop(f):
    """Shop front of no. 1593: two windows of two lights each over a brick base, glazed door, blank sign and a spot lamp."""
    x0, w, h = .653, 5.907, 2.62; z = lambda q: q - FLOOR; X = lambda x: x - x0; c = Leaf("g", (), stile=.075, kick=.12, handle="pull", hand="right")
    f.put(Front(w, h, [(X(.73), X(3.07), z(-8.78), z(-6.80), 2, 1), (X(4.14), X(6.49), z(-8.78), z(-6.80), 2, 1), (X(3.18), X(4.06), z(-7.14), z(-6.80))], doors=[(X(3.14), X(4.10), z(-7.19), 1, c, "1593")], fills=[(0, X(3.09), 0, z(-8.98), WB, .12), (X(4.115), w, 0, z(-8.98), WB, .12), (0, X(3.12), z(-8.98), z(-8.85), WB, .165), (X(4.09), w, z(-8.98), z(-8.85), WB, .165)], mat=BLK, depth=.12, muntin=.035), x0 - .09 + w / 2, FLOOR, use="lobby")
    with f.on(3.585 - .09, 0) as p:
        o = [(-.665, -5.93), (-.60, -5.985), (0, -6.11), (.60, -5.985), (.665, -5.93), (.665, -5.35), (.60, -5.295), (0, -5.17), (-.60, -5.295), (-.665, -5.35)]; p.plate(o, .055, BLK, lod=MID); p.plate([(x * .94, -5.64 + (q + 5.64) * .915) for x, q in o], .068, "paint_bluegrey", tint=30, lod=FINE)
        p.box(-.10, .10, -.10, 0, -6.23, -6.19, WHT, skip="B", lod=FINE)
        for s in (-1, 1):
            with p.at(s * .06, -.09, -6.27, tilt=(35, 0)) as q: q.revolve(Profile(.03, .06).to(.055, -.03).to(.05, -.05), WHT, n=(7, 0, 0), lod=FINE)


def side_front(r):
    """The part that turns back by 25.8 degrees: glazed door, a narrow and a wide window, metal parapet with battens."""
    c = Leaf("g", (), stile=.075, kick=.14, handle="pull", hand="left"); r.zone(-5.62, 0, WHT)
    r.put(Front(2.34, 2.48, [(.07, 1.13, .12, 2.41), (1.26, 2.27, 2.11, 2.41)], doors=[(1.22, 2.31, 2.05, 1, c, None)], mat=BLK, depth=.12), 2.57, -9.34, use="lobby")
    for s, w, h, n in ((5.075, 1.09, 2.0, 1), (7.595, 2.31, 2.10, 2)):
        r.put(Window(w, h, Fixed(n, 1), mat=BLK, depth=.12, use="lobby"), s, -8.93, floor=-9.34)
        with r.on(s, -8.93) as p: p.box(-w / 2 - .04, w / 2 + .04, -.045, .04, -.13, 0, WB, skip="B", lod=MID)
    with r.on() as p:
        p.box(-.02, r.L, -.045, 0, -5.64, -5.57, WHT, skip="BR", lod=MID); p.box(-.02, r.L + .03, -.05, .30, -4.62, -4.56, WHT, skip="", lod=MID); [p.box(s - .02, s + .02, -.022, 0, -5.57, -4.62, WHT, skip="BTD", lod=FINE) for s in (.65, 1.1, 3.5, 6.1, 8.6)]
        for s in (3.1, 6.0):
            with p.at(s, 0, -6.12) as q: q.wall_light("flood", mat=BLK, mark=False)


# ---------------------------------------------------------------------------------------------- the east part
def east(b, w):
    """Plain brick gable toward the walk between the granite walls, its side wall over the glass roof, two cream awnings."""
    f, L = w[10], np.asarray(east_line(w[10].L)); low = lowered(L, .045); f.gable(*[(float(np.clip(x, 0, f.L)), float(z)) for x, z in low]); b.shadow(*prism_mesh(np.array([G0, G1, (G1[0] + .18, G1[1] + .36), (G0[0] + .18, G0[1] + .36)]), -5.5, -4.1))
    with f.on() as p: coping(p, L, -.02, .40, "concrete_cast", h=.07, block=.9, seed=5); p.poly([(x, .38, z) for x, z in [(f.L, -5.5), (0, -5.5)] + [tuple(v) for v in low]], BR, lod=MID); p.poly([(0, .38, -5.5), (0, 0, -5.5), (0, 0, -4.16), (0, .38, -4.16)], BR, lod=MID)
    s = b.walls([G1, G2], -4.56, -7.0, mat=BR, closed=False, thick=.3, inner=MEM, name="east side")[0]; T = [(0, -4.12), (.92, -4.12), (.95, -4.27), (1.05, -4.41), (1.28, -4.5), (s.L, -4.56)]; s.gable(*T); b.sweep([(*s.point(u, -.13), z) for u, z in [(-.12, -4.12)] + T], Profile(-.19, 0).to(.19, 0).to(.19, .05).to(-.19, .05).to(-.19, 0), "aluminium", closed=False, lod=MID)
    # front below the awning: dark opening with the door, a window over a brick base
    z0 = -8.28; c = Leaf("g", (), stile=.09, kick=.2, handle="pull"); f.put(Front(2.3, 2.15, [(.08, .52, .5, 2.05), (1.78, 2.22, .5, 2.05)], doors=[(.62, 1.68, 2.1, 1, c, None)], mat="paint_umber", depth=.16), 1.85, z0, use="lobby")
    f.put(Window(1.95, 1.62, Fixed(2, 1), mat="paint_umber", depth=.14, use="lobby"), 4.25, -7.96, floor=z0)
    with f.on(4.25, -7.96) as p: p.box(-1.03, 1.03, -.05, .03, -.08, 0, BR, skip="B", lod=MID)
    with f.on(f.L / 2 - .25, -5.38) as p: p.awning(5.65, 1.15, .78, "paint_cream", valance=.0)
    with f.on() as p: p.downpipe(-8.35, -5.9, x=.98, mat=WHT, r=.05, head=False)
    # toward the car park: the awning is measured, windows and door are guesses
    g = w[9]; W = Window(2.25, 1.62, Fixed(2, 1), mat="paint_umber", depth=.14, use="lobby"); us = (2.0, 5.1, 9.6); sill = -7.67  # .6 m above the planting
    for u in us:
        g.put(W, u, sill, floor=-8.2)
        with g.on(u, sill) as p: p.box(-1.18, 1.18, -.05, .03, -.08, 0, BR, skip="B", lod=MID)
    g.put(Front(1.35, 2.4, [(.14, 1.21, 2.14, 2.34)], doors=[(.08, 1.27, 2.08, 1, c, None)], mat="paint_umber", depth=.16), 7.35, -8.19, use="lobby")
    with g.on(g.L / 2 + .1, -5.72) as p: p.awning(g.L - .9, 1.2, .5, "paint_cream", valance=.0)
    with g.on() as p: p.box(0, g.L, -.03, .35, -5.47, -5.40, "aluminium", skip="", lod=MID)


def glass_room(b, w):
    """Glazed room between both gables: black front on a white brick base, dark glass roof with a hip at the bend, black fascia of the roof behind it."""
    f, s = w[12], w[11]; z = lambda q: q - PATIO; h = z(BEAM); c = Leaf("g", (), stile=.08, kick=.16, handle="pull", hand="left"); u = f.L - .10 - 2.44
    f.put(Front(2.44, h, [(.06, .74, .95, h - .08), (.80, 1.48, .95, h - .08), (1.60, 2.36, 2.22, h - .05)], doors=[(1.54, 2.42, 2.17, 1, c, None)], fills=[(0, 1.52, 0, .87, WB, .10)], mat=BLK, depth=.12), u + 1.22, PATIO, use="lobby")
    n = 6; d = (s.L - .5) / n; s.put(Front(s.L - .4, h, [(.05 + d * k + .03, .05 + d * (k + 1) - .03, .95, h - .08) for k in range(n)], fills=[(0, s.L - .4, 0, .87, WB, .10)], mat=BLK, depth=.12), s.L / 2, PATIO, use="lobby")
    for g in (f, s): g.zone(BEAM, 0, BLK)
    with s.on() as p: p.box(0, s.L, -.085, 0, -9.5, -8.80, WB, skip="B", lod=MID)          # plinth: the drawn ground stands 6 cm wide before this wall
    P = [np.array(q) for q in ((.09, 1.2), (-2.40, 1.2), (-7.72, 4.26))]; Q = [np.array(q) for q in ((.09, 3.9), (-1.80, 3.9), (-6.51, 6.66))]; z0, z1 = -6.60, -5.19
    b.poly([Y3(q, z0 - .02) for q in (F0, P[0], P[1], P[2], G1, H1)], BLK, lod=ALL)
    for i, m in ((0, 3), (1, 6)):
        for k in range(m):
            a, c = k / m, (k + 1) / m; A, B = P[i] + (P[i + 1] - P[i]) * a, P[i] + (P[i + 1] - P[i]) * c; C, D = Q[i] + (Q[i + 1] - Q[i]) * c, Q[i] + (Q[i + 1] - Q[i]) * a; b.quad(Y3(B, z0), Y3(A, z0), Y3(D, z1), Y3(C, z1), "glass_dark", lod=(0,)); b.bar([(*A, z0 + .02), (*D, z1 + .02)], .06, .08, BLK, lod=(0,))
        b.quad(Y3(P[i + 1], z0), Y3(P[i], z0), Y3(Q[i], z1), Y3(Q[i + 1], z1), "glass_dark", lod=(1, 2)); b.bar([(*P[i + 1], z0 + .02), (*P[i], z0 + .02)], .08, .08, BLK, lod=FINE)
    b.bar([(*P[2], z0 + .03), (*Q[2], z1 + .03)], .14, .12, BLK, lod=MID); b.collide([(*P[2], z0), (*P[1], z0), (*Q[1], z1), (*Q[2], z1), (*P[0], z0), (*Q[0], z1)], [[0, 1, 2], [0, 2, 3], [1, 4, 5], [1, 5, 2]])
    b.walls([tuple(Q[2]), tuple(Q[1]), tuple(Q[0])], -4.74, z1 - .1, mat=BLK, closed=False, thick=.25, inner=MEM, shadow=False, name="fascia"); b.bar([(-6.448, 6.768, -4.72), (-1.766, 4.025, -4.72), (.09, 4.025, -4.72)], .29, .05, BLK, lod=MID)


def roofs(b):
    """White membranes; the middle part is raised by a metre; units on the roof."""
    pl = lambda R, z, **k: b.poly([(x, y, z(y) if callable(z) else z) for x, y in R], MEM, **k); mid = [(.12, 12.0), (7.3, 12.0), (4.72, 24.5), (2.25, 24.5)]
    pl([(.35, .95), (6.75, .95), (7.1, 12.0), (.2, 12.0)], lambda y: -4.40 - .06 * (y - 1)); b.extrude(mid, -5.4, -4.2, BR, cap_mat=MEM); pl([(7.05, .60), (15.75, 4.85), (11.71, 12.0), (7.3, 12.0)], -6.0); pl([(7.3, 12.0), (11.71, 12.0), (4.6, 24.9), (4.72, 24.5)], -5.65); b.quad((7.3, 12, -6.02), (11.71, 12, -6.02), (11.71, 12, -5.65), (7.3, 12, -5.65), MEM, lod=MID)
    high = [(-13.25, 6.65), (-8.05, 4.0), (-6.45, 7.3), (-6.42, 6.85), (-1.85, 4.05), (.1, 4.05), (.12, 12.0), (2.25, 24.5), (4.6, 24.9), (4.25, 25.4), (-5.0, 25.4), (-9.4, 17.6), (-7.1, 16.4)]; b.extrude(high, -6.1, -5.18, MEM, cap_mat=MEM); pl([(-5.0, 25.4), (4.25, 25.4), (5.3, 27.5), (.15, 30.6), (-.9, 29.2), (-2.5, 29.6)], lambda y: -5.32 - .145 * (y - 25.4))
    for x, y, z, w, d, h in ((-1.9, 12.3, -5.18, 1.7, 1.2, .9), (-9.2, 9.6, -5.18, 1.7, 1.6, .9), (8.3, 7.3, -6.0, 1.4, 1.4, .9), (4.2, 19.5, -4.2, 1.7, 1.2, .9), (-4.3, 24.4, -5.18, 1.4, 1.2, .9), (2.8, 5.5, -4.67, 1.2, 1.0, .7)):
        with b.lod(MID), b.at(x, y, z, rot=20) as p: p.equipment(w, d, h)


def others(b, w):
    """Alley and rear (no photograph): copings, service doors with lamps, a few high windows."""
    D = Door(1.02, 2.15, leaves=1, leaf=Leaf("p", (), handle="lever"), mat="paint_grey", kind="service", depth=.12, reader=False); H = Window(1.1, .7, Fixed(2, 1), mat="paint_grey", depth=.1, use="lobby")
    for i, z in ((2, -5.50), (3, -5.20), (4, -5.55), (5, -5.8), (6, -5.7), (7, -5.20), (8, -5.20)):
        with w[i].on() as p: p.box(-.03, w[i].L + .03, -.03, .32, z - .01, z + .055, "aluminium", lod=MID)
    for i, z in ((1, -4.6), (2, -5.50), (3, -5.20), (4, -5.55), (5, -5.8), (6, -5.7), (7, -5.20)):  # backs of the parapets
        with w[i].on() as p: p.quad((w[i].L, .28, -6.1), (0, .28, -6.1), (0, .28, z), (w[i].L, .28, z), MEM, lod=MID)
    top = (-4.74, -4.60, -5.50, -5.20, -5.55, -5.8, -5.7, -5.20, -5.20)
    for i in range(1, 8):                                                                           # end of the higher parapet at every step
        k, u, lo = (i, w[i].L, top[i + 1]) if top[i] > top[i + 1] else (i + 1, 0, top[i])
        if top[k] - lo > .02:
            with w[k].on() as p: q = [(u, 0, lo - .05), (u, .28, lo - .05), (u, .28, top[k]), (u, 0, top[k])]; p.poly(q if u else q[::-1], BR, lod=FINE)
    for i, u in ((2, 9.0), (2, 19.0), (7, 3.5), (7, 10.0)):
        g = w[i]; x, y = g.point(u, .5); g.put(D, u, round(float(b.ground(x, y)), 2) + .03)
    for i, us in ((2, (4.5, 13.5)), (7, (6.8,)), (4, (3.0,))): [w[i].put(H, u, -7.5) for u in us]


# ---------------------------------------------------------------------------------------------- patio
def canopy(b):
    """Milky vinyl barrel on black lattice arches; at the east end it dies down in a half dome. Rear foot, front foot and height of the crown for each arch."""
    S = [((.16, .50), (.4, -6.3), .63), ((-.85, .54), (-.9, -6.27), .63), ((-1.8, .575), (-1.9, -6.22), .63), ((-2.7, .69), (-2.95, -6.13), .62), ((-3.6, 1.21), (-4.0, -6.03), .61), ((-4.5, 1.73), (-5.1, -5.65), .58), ((-5.4, 2.25), (-6.4, -4.85), .55), ((-6.3, 2.77), (-7.6, -4.05), .49), ((-7.2, 3.29), (-8.45, -3.35), .40), ((-7.94, 3.72), (-8.85, -1.5), .26), ((-8.6, 3.25), (-9.15, .2), .12), ((-8.87, 2.95), (-9.3, 1.55), .02)]
    zb, zf = -6.65, -6.72; T = np.linspace(0, 1, 11); P = np.array([[(*(np.array(E) + (np.array(B) - E) * t), zf + (zb - zf) * t + c * 4 * t * (1 - t)) for t in T] for B, E, c in S]); cl = "cloth_white"
    vinyl(b, P[::-1], cl, (0,)); vinyl(b, P[::-1][:, ::2], cl, (1,)); vinyl(b, P[::-1][[0, 3, 6, 8, 11]][:, [0, 5, 10]], cl, FAR)
    sh = [tuple(e) for _, e, _ in S[::-1]] + [tuple(q) for q, _, _ in S[:3]] + [(-2.7, .69), (-7.94, 3.72)]; b.shadow(*prism_mesh(np.array(sh), -6.75, -6.3))
    for i, ((B, E, c), q) in enumerate(zip(S, P)):                                                     # arches: two chords and a zigzag between them
        if i > 9: continue
        lo = q - (0, 0, .30); lo[[0, -1]] = q[[0, -1]] - (0, 0, .02); lo[1:-1, 2] = np.maximum(lo[1:-1, 2], zf - .02); up = q - (0, 0, .045); b.bar(up[::2 if i else 1], .045, .045, BLK, lod=(0,)); b.bar(lo[::2 if i else 1], .04, .04, BLK, lod=(0,)); z = np.array([(up if k % 2 else lo)[k] for k in range(len(T))])
        if i < 9: b.bar(z, .022, .022, BLK, lod=(0,), caps=False)
    fr = np.array([(*e, zf - .07) for _, e, _ in S]); b.bar(fr, .09, .14, BLK, lod=MID); b.bar(np.array([(.16, .50, -6.72), (.4, -6.3, -6.79)]), .05, .06, BLK, lod=(0,))
    for i in (0, 2, 4, 5, 6, 7, 8, 9, 11):
        x, y = S[i][1]; z = float(b.ground(x, y)); b.box(x - .045, x + .045, y - .045, y + .045, min(z, PATIO) - .3, zf - .1, BLK, skip="TD", lod=MID); b.collide_box(x - .05, x + .05, y - .05, y + .05, min(z, PATIO) - .3, -7)
    for i in range(0, 9, 2):                                                                          # strings of bulbs across the patio
        a, c = P[i, 5] - (0, 0, .38), P[min(i + 2, 9), 5] - (0, 0, .38); m = [a + (c - a) * t - np.array((0, 0, .22 * 4 * t * (1 - t))) for t in np.linspace(0, 1, 6)]; b.pipe(m, .006, BLK, n=(3, 0, 0), lod=FINE)
        for q in m[1:-1]:
            with b.at(*(q - (0, 0, .07))) as p: p.revolve(Profile(.0, -.03).to(.03, 0).to(.022, .04).to(.0, .06), "lamp_glow", n=(5, 0, 0), lod=FINE)
        if i % 4 == 0: b.mark("light", *(m[3] - (0, 0, .1)), light="spot")


def vinyl(b, P, mat, lod):
    """Translucent sheet over the grid P[i, j]: seen from below it is as bright as from above, because both faces carry the upper normal."""
    n, m = P.shape[:2]; du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1); N = np.cross(du, dv); N /= np.linalg.norm(N, axis=2)[..., None] + 1e-12; N *= np.sign(N[..., 2:]); i = np.arange(n * m).reshape(n, m); a, c, d, e = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel(); I = np.r_[np.c_[a, c, d], np.c_[a, d, e]]
    V = P.reshape(-1, 3); q = np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]])[:, 2] < 0; I[q] = I[q][:, ::-1]; uv = V[:, :2]
    b.emit(V, I, N.reshape(-1, 3), uv, mat, 96, lod=lod); b.emit(V, I[:, ::-1], N.reshape(-1, 3), uv, mat, 20, lod=lod)


def garden(b):
    """Floor of the patio, the fence round it and the granite wall that holds the planting bed in front of it."""
    line = [(.10, .30), (.42, -6.35), (-1.9, -6.27), (-4.0, -6.08), (-5.1, -5.70), (-6.4, -4.90), (-7.6, -4.10), (-8.5, -3.38), (-8.9, -1.5), (-9.2, .2), (-9.36, 1.6), (-8.95, 3.0)]; top = [-9.30, -9.28, -9.12, -8.98, -8.90, -8.80, -8.70, -8.58, -8.50, -8.44, -8.40, -8.36]
    ring = [line[0]] + [F0, H1, G1, line[-1]] + line[1:-1][::-1]; ring = ring[::-1]; platform(b, ring, PATIO, CON); pave(b, ring, -9.9)
    # granite walls with their rough light cap
    A = [(-.13, -7.35), (-.98, -9.80), (-2.35, -9.36), (-3.2, -9.0), (-4.1, -8.58), (-5.0, -8.25), (-6.0, -7.62), (-7.1, -6.97), (-7.75, -6.55), (-8.3, -6.0), (-8.75, -5.25), (-9.15, -4.3), (-9.6, -3.2), (-10.15, -1.6), (-10.7, .3)]; za = [-8.98, -9.02, -8.89, -8.84, -8.78, -8.71, -8.66, -8.62, -8.59, -8.54, -8.47, -8.37, -8.27, -8.20, -8.14]
    # black iron fence: pickets under a flat rail, small pointed arches above it. Its last field, from the end that the pictures show to the corner of the house, is a guess
    rim, foot = line[1:] + [(-8.02, 3.78)], top[1:] + [-8.34]; kerb = bed(b, rim, foot, A)
    with b.lod(MID): b.garden_wall(rim, kerb, "concrete_cast", thick=.16, base=-9.75, coping=.05, coping_mat="concrete_cast", over=.01)
    fence = [(*q, z) for q, z in zip(rim, foot)][::-1]; iron(b, fence); iron(b, [(.42, -6.35, -9.40), (.19, -5.0, -9.40), (.02, -3.2, -9.38), (.0, -1.62, -9.37)], fine=True); iron(b, [(.02, -.40, -9.33), (.66, -1.25, -9.33)], fine=True)      # the gate stands open
    B = [(-6.62, -9.24), (-7.3, -8.84), (-8.0, -8.42), (-8.8, -7.78), (-9.5, -7.02), (-10.2, -6.05), (-10.75, -5.2), (-11.15, -4.3), (-11.33, -3.3), (-11.38, -2.8)]; zb = [-8.72, -8.70, -8.66, -8.60, -8.53, -8.44, -8.35, -8.25, -8.16, -8.12]
    with b.lod(MID):
        for q, z in ((A, za), (B, zb)): b.garden_wall(q, z, GRA, thick=.36, coping=.11, coping_mat="granite", over=.045)


def bed(b, rim, foot, wall):
    """Mulch between the fence, the granite wall and the pavement: one even cover over the drawn ground, which stands up to 17 cm higher than the measured foot of the fence and falls into the pit of the
    patio at three places. Returns the height of the kerb under the fence at the points of `rim`: 8 cm above the mulch, the fence itself stays where the pictures have it."""
    from kit.mesh import earcut2
    from scipy.spatial import Delaunay
    from shapely.geometry import LineString, Point, Polygon
    from _bridges import _drawn
    G = _drawn(); g = lambda q: G.height(*b.campus(np.asarray(q, float).reshape(-1, 2)).T); f = LineString(rim); south = [(-10.2, .45), (-10.36, 1.6), (-10.05, 3.0), (-9.6, 3.9), (-9.35, 4.43)]; P = Polygon(rim + south[::-1] + wall[::-1]); o = LineString(south); side = LineString(wall)
    def level(q):          # beds are drawn 5 cm above the measured ground; beside the fence the ground further out counts, because of the pit
        e = f.interpolate(f.project(Point(q))); u = np.array(q) - (e.x, e.y); d = np.hypot(*u); n = u / d if d > .02 else None
        if n is None or d < .6:
            t = f.project(e); a, c = (np.array(f.interpolate(v).coords[0]) for v in (max(t - .2, 0), min(t + .2, f.length))); n = np.array([(a - c)[1], (c - a)[0]]) / np.hypot(*(c - a)); n = n if P.buffer(.01).contains(Point(e.x + n[0] * .3, e.y + n[1] * .3)) else -n
        ring = [np.array(q) + .16 * np.array((np.cos(v), np.sin(v))) for v in np.arange(8) * np.pi / 4] + [np.array(q)] + ([np.array((e.x, e.y)) + n * v for v in (.45, .6, .75)] if d < .6 else [])
        return max(float(max(g(ring))) + (.022 if o.distance(Point(q)) < .02 else .065), -8.33 if q[1] > 2.4 else -99)
    ln = LineString(P.exterior.coords); m = int(ln.length / .45); B = [ln.interpolate(k / m, normalized=True).coords[0] for k in range(m)] + list(P.exterior.coords[:-1]); x0, y0, x1, y1 = P.bounds; C = P.buffer(-.3); I = [(x + .27 * (j % 2), y) for j, y in enumerate(np.arange(y0 + .2, y1, .47)) for x in np.arange(x0 + .2, x1, .54) if C.contains(Point(x + .27 * (j % 2), y))]
    V = np.unique(np.round(B + I, 3), axis=0); T = Delaunay(V).simplices; T = np.array([t if np.cross(V[t[1]] - V[t[0]], V[t[2]] - V[t[0]]) > 0 else t[::-1] for t in T if P.buffer(.004).contains(Point(V[t].mean(0))) and Polygon(V[t]).area > 1e-4]); z = np.array([level(q) for q in V]); b.tris(np.c_[V, z], T, "mulch_pine", crease=60, uv=V, lod=FINE)
    r = np.array(P.segmentize(2.2).exterior.coords[:-1]); r = r if P.exterior.is_ccw else r[::-1]; z = np.array([level(q) for q in r]); T = earcut2([r]); b.tris(np.c_[r, z], T, "mulch_pine", crease=60, uv=r, lod=(1,)); b.collide(np.c_[r, z], T)
    for a, c in zip(south[:-1], south[1:]): b.poly([(*c, level(c) - .3), (*a, level(a) - .3), (*a, level(a)), (*c, level(c))], "mulch_pine", lod=FINE)          # its edge along the pavement
    a, c = rim[0], wall[0]; b.poly([(*a, level(a) - .3), (*c, level(c) - .3), (*c, level(c)), (*a, level(a))], "mulch_pine", lod=FINE)
    S = np.arange(0, f.length + .01, .1); h = np.array([level(f.interpolate(s).coords[0]) for s in S]); at = [f.project(Point(q)) for q in rim]; return [max(z0, float(h[(S > a - w) & (S < a + w)].max()) + .08) for a, z0, w in zip(at, foot, [1.2] * len(at))]


def iron(b, path, fine=False):
    """Old iron fence: thick posts, pickets under a flat rail, above it pointed arches that end in pairs of scrolls. fine: the scrolls are drawn."""
    q = np.asarray(path, float)
    for a, c in zip(q[:-1], q[1:]):
        L = float(np.hypot(*(c - a)[:2])); rot = float(np.degrees(np.arctan2(c[1] - a[1], c[0] - a[0]))); k = max(1, int(round(L / 1.6))); up = lambda z: np.stack([a, c]) + [0, 0, z]; b.bar(up(.90), .035, .03, BLK); b.bar(up(.10), .035, .03, BLK, lod=FINE); n = max(2, int(round(L / .125))); b._pickets(a + (c - a) * ((np.arange(n) + .5) / n)[:, None], .009, .10, .90, rot, BLK)
        for t in np.linspace(0, 1, k + 1)[(0 if np.allclose(a, q[0]) else 1):]:
            with b.at(*(a + (c - a) * t), rot=rot) as p: p.box(-.04, .04, -.04, .04, -.25, 1.15, BLK, skip="D", lod=MID)
        m = max(1, int(round(L / .25))); w = L / m
        with b.at(*a, rot=rot) as p:
            for j in range(m):
                u = (j + .5) * w; z = (c[2] - a[2]) * u / L + .90; h = w * .36; A = [(u - h, z), (u - h * .8, z + .075), (u, z + .16)]; A += [(2 * u - x, v) for x, v in A[1::-1]]
                for (x0, v0), (x1, v1) in [q if q[0][1] < q[1][1] else q[::-1] for q in zip(A, A[1:])]: p.quad((x0 - .008, 0, v0), (x0 + .008, 0, v0), (x1 + .008, 0, v1), (x1 - .008, 0, v1), BLK, lod=FINE); p.quad((x0 + .008, 0, v0), (x0 - .008, 0, v0), (x1 - .008, 0, v1), (x1 + .008, 0, v1), BLK, lod=FINE)
                if fine:
                    t = np.linspace(0, 2 * np.pi, 7); I = np.arange(6)[:, None]; F = np.vstack([np.c_[I + 7, I, I + 1], np.c_[I + 7, I + 1, I + 8]])
                    for s in (-1, 1):
                        R = [np.c_[u + s * .047 + r * np.cos(t), np.zeros(7), z + .195 + r * np.sin(t)] for r in (.05, .034)]; Q = np.vstack(R); p.tris(Q, F, BLK, crease=1, lod=FINE); p.tris(Q, F[:, ::-1], BLK, crease=1, lod=FINE)
        b._fence_collide(a, c, 1.15)


def acorn_lamp(p):
    """Black fluted post with a bell-shaped collar and a white acorn globe, 3.1 m in all."""
    q = Profile(.255, 0)
    for v in ((.262, .04), (.255, .11), (.212, .135), (.19, .20), (.182, .235), (.135, .29), (.095, .39), (.072, .455), (.084, .475), (.084, .525), (.062, .545)): q.to(*v)
    p.revolve(q, BLK, n=(10, 5, 0), tol=(0, .02, .1)); p.revolve(Profile(.062, .0).to(.054, 1.98), BLK, n=(8, 4, 3), tol=(0, .02, .1)); q = Profile(.056, 1.97)
    for v in ((.072, 2.02), (.10, 2.10), (.148, 2.165), (.148, 2.19), (.10, 2.21), (.078, 2.28), (.105, 2.34), (.135, 2.37), (.135, 2.41), (.11, 2.42)): q.to(*v)
    p.revolve(q, BLK, n=(9, 4, 0), tol=(.004, .02, .1)); q = Profile(.118, 2.415)
    for v in ((.165, 2.50), (.20, 2.60), (.208, 2.68), (.20, 2.77), (.165, 2.835), (.14, 2.85), (.138, 2.875), (.088, 2.90), (.073, 2.93), (.086, 2.965), (.076, 3.0), (.035, 3.04), (0, 3.05)): q.to(*v)
    p.revolve(q, "lamp_glow", n=(12, 6, 4), tol=(.002, .02, .1)); p.revolve(Profile(.012, 3.04).to(.022, 3.07).to(.0, 3.125), BLK, n=(5, 0, 0), lod=FINE); p.mark("light", 0, 0, 2.68, light="globe"); p.collide_box(-.1, .1, -.1, .1, 0, 2.5)


def rack(b):
    """Wave-shaped bicycle rack of black pipe beside the lamp."""
    x, y, z, s, r = 1.12, -4.94, -9.45, .54, .20; P = [(x, y, z - .1), (x, y, z + .70)]; lo, hi = z + .27, z + .70
    for k in range(3): a = y - s * k; P += [(x, a - s / 2 + s / 2 * np.cos(t), (hi if k % 2 == 0 else lo) + (1 if k % 2 == 0 else -1) * r * np.sin(t)) for t in np.linspace(0, np.pi, 7)[1:]]
    P.append((x, y - 3 * s, z - .1)); b.pipe(P, .032, BLK, n=(6, 3, 0), lod=MID); b.collide_box(x - .05, x + .05, y - 3 * s, y, z, z + .9); [b.box(x - .07, x + .07, v - .07, v + .07, z - .02, z + .012, BLK, skip="D", lod=FINE) for v in (y, y - 3 * s)]


# ---------------------------------------------------------------------------------------------- plaza (lines in the frame of the row)
STEP = [(-20.6, -2.15), (-19.4, -2.72), (-18.15, -3.25), (-16.8, -3.75), (-15.3, -4.18), (-13.8, -4.52), (-12.3, -4.68), (-10.8, -4.62), (-9.3, -4.42), (-8.0, -4.18), (-6.95, -3.92), (-6.1, -3.67)]      # edge of the plaza
KERB = [(-15.75, -1.72), (-14.65, -1.84), (-13.3, -1.98), (-11.5, -2.1), (-9.6, -2.38), (-8.3, -2.5), (-6.3, -2.6)]                              # edge of the terrace in front of the side front
TREE = [(-6.5, -5.9), (-5.3, -5.5), (-4.2, -5.05), (-3.4, -4.55), (-3.25, -2.4), (-6.2, -2.4)]                                                 # planter, outer faces
WEST = [(-5.25, 4.4), (-5.2, 1.2), (-4.85, .2), (-4.35, -.7), (-3.75, -2.0)]                                                                     # wall between the terrace and the lower walk


def light(b, c, d, z):
    """Louvred step light on a riser at the plan point c, d = direction of the step."""
    with b.at(*c, z, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as p: p.box(-.15, .15, -.012, 0, 0, .085, "sign_dark", skip="B", lod=FINE)


def away(q, c):
    """Corners of a flat face in the order that lets it look away from the point c."""
    q = np.asarray(q, float); return q if np.cross(q[1] - q[0], q[2] - q[0]) @ (q.mean(0) - c) > 0 else q[::-1]


def plaza(b):
    """Five shallow steps from the plaza down to the pavement along the road, the terrace with its granite kerb, planter and retaining wall at the walk below."""
    from shapely.geometry import LineString, Point, Polygon
    from shapely.ops import unary_union
    treads = []; line = LineString(STEP); z0, rise, go = -9.74, .148, .38; starts = (-20.6, -19.0, -16.9, -13.4, -9.95); ends = (-6.22, -6.26, -6.30, -6.34, -6.38); rowp = lambda q: np.array([row(*v) for v in q])
    N = []
    for k in range(5):
        o = line if k == 0 else line.parallel_offset(go * k, "right", join_style=2); c = np.array(o.coords); c = c if c[0, 0] < c[-1, 0] else c[::-1]; X = np.unique(np.r_[starts[k], c[(c[:, 0] > starts[k] + .25) & (c[:, 0] < ends[k] - .2), 0], ends[k]]); N.append(np.c_[X, np.interp(X, c[:, 0], c[:, 1])])
    for k, n in enumerate(N):                                                                         # treads of light concrete behind each edge, risers below it
        z = z0 - rise * k; t = np.gradient(n, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; back = n + np.c_[-t[:, 1], t[:, 0]] * (go + .02 if k else .42); f3 = rowp(n); b3 = rowp(back); treads.append(np.vstack([f3, b3[::-1]])); f, a = np.c_[f3, np.full(len(n), z)], np.c_[b3, np.full(len(n), z)]
        b.grid(np.stack([f, a], 1), "step_concrete", lod=ALL if k == 0 else MID); lo = f - (0, 0, rise + .30); b.grid(np.stack([lo, f], 1), "step_concrete", lod=MID); m = len(n); V = np.vstack([a, f, lo]); I = [[i, i + m, i + m + 1] for i in range(m - 1)] + [[i, i + m + 1, i + 1] for i in range(m - 1)] + [[i + m, i + 2 * m, i + 2 * m + 1] for i in range(m - 1)] + [[i + m, i + 2 * m + 1, i + m + 1] for i in range(m - 1)]; b.collide(V, I)
        c = f.mean(0) - (0, 0, .2); down = lambda q: q - (0, 0, .34)
        for e in (0, -1): b.poly(away([down(f[e]), down(a[e]), a[e], f[e]], c), "step_concrete", lod=FINE)
        if k == 0: [b.poly(away([down(p), down(q), q, p], c), "step_concrete", lod=FINE) for p, q in zip(a, a[1:])]
    for i, u0 in ((0, .28), (2, .14), (4, .0)):                                                       # louvred step lights in the first, third and fifth riser, in line with each other
        q = N[i]
        for u in np.arange(-7.25 - u0, q[0, 0] + .5, -2.15):
            y, y1 = np.interp((u, u + .1), q[:, 0], q[:, 1]); c0 = np.array(row(u, y)); d = np.array(row(u + .1, y1)) - c0; low = z0 - rise * (i + 1) + .035
            if (i < 4 and u > starts[i + 1] + .3) or b.ground(*row(u, y - go * (4 - i) - .5)) < low + .01: light(b, c0, d, low)              # none where the pavement still covers the foot of the riser
    r = np.vstack([N[0] + (0, .30), (N[4] + (0, -.1))[::-1], [(-13.4, N[3][0, 1] - .05), (-16.9, N[2][0, 1] - .05), (-19.0, N[1][0, 1] - .05)]]); g = Polygon(rowp(r)).buffer(0); g = max(getattr(g, "geoms", [g]), key=lambda q: q.area); q = np.array(g.exterior.coords[:-1]); b.pit(q.tolist(), -10.95); b.paving = getattr(b, "paving", []); b.paving.append(np.round(b.campus(q), 2).tolist())
    left = g.buffer(.07, join_style=2).difference(unary_union([Polygon(t).buffer(.004) for t in treads]).buffer(.0))                 # where the ground is cut and no step lies (wedges at the beginning of each step): concrete at the height of the pavement
    for t in getattr(left, "geoms", [left]):
        if t.area < .004 or not isinstance(t, Polygon): continue
        v = np.array(t.exterior.coords[:-1])[:: 1 if t.exterior.is_ccw else -1]; e = g.buffer(.4, join_style=2).exterior; o = np.array([e.interpolate(e.project(Point(*c))).coords[0] for c in v]); b.poly(np.c_[v, b.ground(o[:, 0], o[:, 1]) - .015].tolist(), "walk_concrete", holes=[list(h.coords[:-1]) for h in t.interiors], lod=FINE)
    # stainless handrails, one over every change of the number of steps (picture of August 2022): upper and lower end along the edge, number of risers
    for u, v, n in ((-18.75, -18.8, 2), (-15.3, -15.4, 3), (-12.92, -12.95, 4), (-9.6, -9.25, 5), (-6.6, -6.75, 5)):
        y = lambda x: float(np.interp(x, N[0][:, 0], N[0][:, 1])); a, c = np.array(row(u, y(u) + .12)), np.array(row(v, y(v) - go * (n - 1) - .32)); d = (c - a) / np.hypot(*(c - a)) * .28; P = np.array([(*a, z0 - .03), (*a, z0 + .93), (*(a + d), z0 + .93), (*(c - d), z0 - rise * n + .90), (*c, z0 - rise * n + .90), (*c, z0 - rise * n - .15)]); b.pipe(P, .021, "aluminium", n=(8, 3, 0)); b.collide([P[0], P[5], P[4], P[1]], [[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]])
    # terrace: a block of light concrete at its east corner, then a kerb of rough granite
    edge = rowp(KERB); b.sweep(np.vstack([row(-15.35, -.6), edge[:2]]), Profile(0, 0).to(0, .56).to(-.32, .56).to(-.32, .3), "concrete_cast", z=-9.92); b.garden_wall([tuple(v) for v in rowp(np.array(LineString(KERB[1:]).parallel_offset(.13, "left", join_style=2).coords))], -9.38, GRA, thick=.26, base=-10.1, coping=.06, coping_mat="granite", over=.0, collide=False)
    # planter with a small tree (ivy and tree come from the planting) and the wall between the terrace and the lower walk with the old iron fence on it
    q = np.array(Polygon(TREE).buffer(-.18, join_style=2).exterior.coords)[:-1]; q = q if Polygon(q).exterior.is_ccw else q[::-1]; b.garden_wall(rowp(q).tolist(), -9.46, GRA, thick=.36, base=-11.2, coping=.12, coping_mat="granite", over=.04, closed=True); b.poly([(*v, -9.62) for v in rowp(np.array(Polygon(TREE).buffer(-.34, join_style=2).exterior.coords)[:-1])][::1 if Polygon(TREE).buffer(-.34, join_style=2).exterior.is_ccw else -1], "mulch_pine", lod=MID)
    P = rowp(WEST).tolist(); b.garden_wall(P, -9.32, GRA, thick=.34, base=-11.2, coping=.09, coping_mat="granite", over=.03); iron(b, [(*q, -9.32) for q in P], fine=True)
    # black steel frame over the terrace (its strings of lamps are left out) and the tall steel pole before the wall
    fr = [(-16.6, -1.05), (-6.6, -2.26)]; at = lambda u: row(u, np.interp(u, [q[0] for q in fr], [q[1] for q in fr])); b.bar([(*row(*q), -6.93) for q in fr], .07, .07, BLK)
    for u in (-16.1, -12.35, -8.6, -6.75):
        with b.at(*at(u), -9.9, rot=43.4) as p: p.box(-.04, .04, -.04, .04, 0, 2.95, BLK, skip="TD", lod=MID); p.collide_box(-.05, .05, -.05, .05, 0, 2.6)
    with b.at(15.45, 3.7, -9.9) as p: p.revolve(Profile(.165, 0).to(.165, 6.95).to(0, 6.95), "paint_umber", n=(12, 8, 4)); p.collide_box(-.14, .14, -.14, .14, 0, 3)
    with b.at(10.0, -4.6, -9.55, rot=-37) as p: p.box(-.45, .45, -.25, .25, 0, 1.13, "paint_bluegrey", tint=196, skip="D", lod=MID, collide=True); p.box(-.47, .47, -.27, .27, 1.07, 1.12, "paint_bluegrey", tint=196, lod=FINE)      # pale green cabinet


if __name__ == "__main__": build().save(budget=(31000, 5000, 900), check="--check" in sys.argv)
