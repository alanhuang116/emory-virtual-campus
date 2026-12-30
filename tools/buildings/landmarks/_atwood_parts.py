"""Atwood Chemistry Center: what stands on its roofs and is part of the house: machine rooms, screens, the two walled yards on the stair towers, the fan deck of the addition, the glass roof of the atrium.

Ducts, air handlers, fans and everything small are in tools/buildings/roofs/atwood.json. Measured with the lidar of 2018 (edges by the last high and the first low return, 0.3 m taken off for the width of
the beam) and looked at in the oblique photograph of June 2024, where every wall of these rooms can be seen from the north-east; the aerial photograph of October 2025 shows that nothing has been moved since."""
import numpy as np
from kit import *

CO, LT, OT, ZR = "concrete_beige", "metal_panel_light", 186, 17.15                      # concrete of the tower and its tint, white panels, roof of the tower
FLASH = Profile(0, 0).to(.012, 0).to(.012, .055).to(0, .06)
EDGE = Profile(0, -.14).to(.03, -.14).to(.03, .03).to(-.10, .03).to(-.10, 0)                         # metal edge of the machine rooms
YARDS = (lambda x: x, lambda x: 26.75 - x)                                               # the west stair is the north stair in a mirror


def joints(b, x0, x1, y0, y1, z0, z1, sides="FBLR", step=1.76, w=.008, d=.004, mat="bronze_dark"):
    """Upright joints of panels on the sides of a box, near only."""
    for s in sides:
        a, c = (x0, x1) if s in "FB" else (y0, y1); n = max(1, int(round((c - a) / step)))
        for q in np.linspace(a, c, n + 1)[1:-1]:
            A, B = {"F": ((q - w, y0 - d), (q + w, y0 - d)), "B": ((q + w, y1 + d), (q - w, y1 + d)), "L": ((x0 - d, q + w), (x0 - d, q - w)), "R": ((x1 + d, q - w), (x1 + d, q + w))}[s]
            b.quad((*A, z0), (*B, z0), (*B, z1), (*A, z1), mat, lod=FINE)


def fields(b, x0, y0, x1, y1, z0, z1, n, w, tint=150, d=.02):
    """n louvre fields on the wall from (x0, y0) to (x1, y1), left to right seen from outside."""
    v = np.array([x1 - x0, y1 - y0]); l = np.hypot(*v); v /= l; o = np.array([v[1], -v[0]]) * d
    for i in range(n):
        c = np.array([x0, y0]) + v * l * (i + .5) / n + o; A, B = c - v * w / 2, c + v * w / 2; b.quad((*A, z0), (*B, z0), (*B, z1), (*A, z1), "louver", tint=tint, lod=MID); A, B = A + o * 2, B + o * 2; b.quad((*A, z0), (*B, z0), (*B, z1), (*A, z1), "louver", tint=tint, lod=FAR); A, B = A - o * 2, B - o * 2
        for z in (z0, z1): b.bar([(*A, z), (*B, z)], .06, .05, "aluminium", lod=FINE)


def room(b, x0, x1, y0, y1, z1, z0=ZR - .05, tint=235, top=118, skip="", sides="FBLR", lod=ALL):
    """Machine room of white panels with a white roof that lies flush with its walls."""
    b.box(x0, x1, y0, y1, z0, z1, LT, skip="DT" + skip, tint=tint, bevel=0, lod=lod); b.quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), "roof_tpo", tint=top, lod=lod)
    b.sweep([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], EDGE, "metal_panel_light", z=z1, closed=True, lod=FINE); joints(b, x0, x1, y0, y1, z0, z1 - .15, sides)


def pen(b, x0, x1, y0, y1, z0, z1, t=.24, sides="FBLR", tint=235, step=1.76):
    """White panel walls round a yard on the roof, drawn inside and outside."""
    for s in sides:
        q = {"F": (x0, x1, y0, y0 + t), "B": (x0, x1, y1 - t, y1), "L": (x0, x0 + t, y0 + (t if "F" in sides else 0), y1 - (t if "B" in sides else 0)), "R": (x1 - t, x1, y0 + (t if "F" in sides else 0), y1 - (t if "B" in sides else 0))}[s]
        b.box(*q, z0, z1, LT, skip="D" + ("FB" if s in "LR" and "F" in sides and "B" in sides else ""), tint=tint, bevel=0)
    joints(b, x0, x1, y0, y1, z0, z1, sides, step)


def grid(f, us, zs, z0, z1, mat, line, rise):
    """Joints of cast concrete on one wall, continued from the wall below."""
    with f.on() as p:
        for z in zs: line(p, 0, f.L, z, -.009, .007, mat)
        for u in us: rise(p, u, z0, z1, -.0088, .006, mat)


def stairs(b, xs, x1, yn, concrete, JA, JW, JM, line, rise, Glaz, crest):
    """The two stair towers: concrete up to a ledge at 20.58, a yard with white walls on top; the strip between tower and yard is as low as the roof beside it. Returns the walls of both."""
    e = concrete(b, [(xs, 14.2), (x1 + .02, 14.2), (x1 + .02, yn), (xs, yn), (xs, 16.6)], [ZR, 18.52, 18.52, 18.52, ZR], None, "north stair", cap=False, gap=(1, .22, 2.32, 4.4, 14.85), skip=(0, 4), thrift=True); slot(e[1], Glaz, 1.27, 4.45, 2.10)
    e2 = concrete(b, [(-15.64, 14.4), (-8.88, 14.4), (-8.88, 16.5), (-8.88, yn), (-15.64, yn)], [ZR, ZR, 18.12, 18.12, 18.12], None, "west stair", zs=JW, first=1.75, cap=False, gap=(4, 7.28, 9.42, 4.9, 14.85), skip=(0, 1), thrift=True); slot(e2[4], Glaz, 8.33, 4.98, 2.06); e2 = [e2[0], e2[2], e2[3], e2[4]]
    for (x0, xe, y0, y1, zl), J, out, us in (((xs, x1 + .02, 16.6, yn, 18.52), JA, (1, 2), {1: (.63, 2.41, 4.19, 5.97), 2: (1.565, 3.345, 5.125)}), ((-15.64, -8.88, 16.5, yn, 18.12), JW, (2, 3), {2: (1.45, 3.23, 5.01), 3: (.23, 2.01, 3.79, 5.57)})):
        R = [(x0, y0), (xe, y0), (xe, y1), (x0, y1)]; w = b.walls(R, z1=20.58, z0=zl, mat=CO, tint=OT, name="head of a stair", shadow=False); b.flat_roof(R, 20.12, "roof_membrane", parapet=.46, wall_mat=CO, coping=FLASH, tint=60)
        b.quad((x0, y0, ZR), (xe, y0, ZR), (xe, y0, zl), (x0, y0, zl), CO, tint=OT)            # its front stands on the low strip
        for i in out: grid(w[i], us[i], [z for z in J if zl + .1 < z < 20.3], zl, 20.5, JM, line, rise); crest(w[i], 20.57, 19.36 if i == 1 else max(q for q in J if q < 20), 7 + i, black=i == 1)
    # low strips in front of the heads: roof, parapet on the outer side
    for x0, xe, y0, y1, zt, X in ((xs, x1 + .02, 14.2, 16.6, 18.52, 1), (-15.64, -8.88, 14.4, 16.5, 18.12, -1)):
        a = xe - .32 if X > 0 else x0; b.quad((x0, y0, ZR), (xe, y0, ZR), (xe, y1, ZR), (x0, y1, ZR), "roof_membrane", tint=20); b.box(a, a + .32, y0, y1, ZR, zt, CO, skip="FBD" + ("R" if X > 0 else "L"), tint=OT, bevel=0)
    return e, e2


def slot(f, Glaz, u, z, w):
    """Upright strip of glass between the tower and a stair, over the roof of the bridge to Emerson Hall and over the old low roof: dark panes from the floor to eye level, blue-green panels between them.
    The one on the north-east end is measured in the oblique photograph, the one on the south-west end shows as a dark line of the same place and width in the leaning walls of the photograph of 2025."""
    f.put(Glaz(w, 14.85 - z, cols=[(-.05, .06)], rows=[q - z for q in (6.37, 8.65, 10.49, 13.60)], pale=(1, 3), strip=("spandrel_teal", 74), frame="aluminium", edge=(.03, .03), rail=(.04, .04), depth=.36, use="lab", lod2=True), u, z)


def yard(b, f):
    """Exhaust plant in a yard on a stair tower: an L-shaped plenum, three fans with white wind bands that show above the walls, a tall cabinet at the outer wall. f: x of the north stair to x here."""
    z = 20.12; q = lambda x0, x1, y0, y1, z0, z1, mat="hvac", t=128, skip="D", lod=MID: b.box(*sorted((f(x0), f(x1))), y0, y1, z + z0, z + z1, mat, skip=skip, tint=t, lod=lod, bevel=0)
    x0, x1 = sorted((f(35.85), f(42.15))); pen(b, x0, x1, 16.95, 23.64, 20.50, 23.72)
    q(36.5, 41.7, 20.45, 23.05, .18, 1.95, t=180); q(36.45, 38.0, 17.9, 20.45, .18, 1.85, t=160, skip="DB"); q(38.0, 39.35, 18.3, 20.45, .12, 1.43, t=140, skip="DB", lod=FINE); q(41.05, 41.8, 18.8, 20.2, .10, 2.55, "paint_ivory", 128); q(40.5, 41.45, 17.75, 18.65, .10, 1.17, t=90, lod=FINE)
    for x in (37.8, 39.1, 40.4): q(x - .03, x + .03, 20.40, 23.10, .16, 1.99, "galvanized", 110, lod=FINE)
    for x, y in ((37.2, 21.7), (39.5, 21.75), (37.2, 19.15)):
        with b.at(f(x), y, z) as p:
            p.revolve(Profile(.60, 1.85).to(.60, 2.95).to(.78, 2.98).to(.78, 3.09).to(.5, 3.09), "hvac", n=(18, 0, 0), lod=FINE, caps=False, tint=200); p.revolve(Profile(.60, 3.42).to(.44, 4.58).to(.40, 4.58).to(.52, 3.42), "paint_white", n=(18, 0, 0), lod=FINE, caps=False, tint=190)
            p.revolve(Profile(.50, 3.09).to(.47, 3.30), "shadow_void", n=(10, 0, 0), lod=FINE, caps=False); p.revolve(Profile(.47, 3.30).to(0, 3.30), "shadow_void", n=(18, 0, 0), lod=FINE, caps=False); p.revolve(Profile(.66, 1.85).to(.42, 4.58), "paint_white", n=(0, 7, 0), lod=(1,), caps=False, tint=180); p.revolve(Profile(.42, 4.578).to(0, 4.40), "shadow_void", n=(0, 7, 0), lod=(1,), caps=False)
            for a in (30, 150, 270): c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); p.bar([(.62 * c, .62 * s, 3.05), (.585 * c, .585 * s, 3.55)], .05, .05, "galvanized", lod=FINE)


def plant(b):
    """Roof of the tower: screens, machine rooms, the duct to the north stair, the tan house in the west bay, seven fan units behind the south screen."""
    zr = ZR; S = dict(tint=235, bevel=0)
    # parapets of the concrete, 0.95 m above the roof, and the smooth white screens behind them
    for q, zt in (((-15.62, -15.32, 8.62, 14.4), 18.12), ((-15.32, 8.95, 8.62, 8.92), 17.70), ((22.70, 23.0, 21.92, 28.57), 18.12), ((20.70, 22.70, 28.27, 28.57), 18.12), ((-4.85, -4.55, 21.5, 26.88), 18.12)): b.box(*q, zr, zt, CO, skip="D", tint=OT, bevel=0, lod=MID); b.box(*q, zr, zt, CO, skip="D" + ("FB" if q[3] - q[2] > q[1] - q[0] else "LR"), tint=OT, bevel=0, lod=FAR)
    x0, x1 = 15.6, 41.0
    for a0, a1, c0, c1, zb, z1 in ((x0, 40.7, 10.3, 10.62, zr, 20.7), (40.4, 40.7, 10.62, 15.2, zr, 20.7), (22.5, 35.66, 21.66, 21.88, 17.2, 20.7), (22.28, 22.5, 21.62, 27.68, zr, 20.7), (-4.5, 21.0, 27.94, 28.16, 17.81, 20.7), (21.0, 22.5, 27.68, 27.88, zr, 20.7), (-4.5, -4.3, 21.45, 27.94, zr, 20.7), (-8.88, -4.3, 21.25, 21.45, zr, 20.7)): b.box(a0, a1, c0, c1, zb, z1, LT, skip="D", **S)
    P0 = 3.3528; xs = [17.21 + P0 * i for i in range(8)]
    for x in xs[1:]: b.bar([(x, 10.7, 20.2), (x, 12.2, zr)], .10, .10, "galvanized", lod=FINE)
    # machine rooms, the box on the east room and the tapering duct to the yard on the north stair
    room(b, -3.5, 6.45, 14.95, 26.25, 23.60); room(b, 11.75, 20.63, 14.85, 26.2, 23.60); room(b, -5.65, -3.5, 16.75, 21.2, 23.10, skip="R", sides="FBL", lod=MID); room(b, -8.5, -5.65, 16.4, 21.2, 19.91, sides="FL", lod=MID)
    fields(b, 6.45, 15.3, 6.45, 19.75, 19.6, 23.3, 1, 4.1); fields(b, 6.45, 21.45, 6.45, 26.2, 19.6, 23.3, 1, 4.4); fields(b, -3.38, 14.95, 6.11, 14.95, 18.0, 20.4, 3, 2.1, 110); fields(b, 12.33, 14.85, 20.2, 14.85, 19.7, 22.4, 2, 2.4, 110)
    a, c, d, e = (20.63, 16.6), (24.1, 16.6), (24.1, 21.5), (20.63, 21.5); b.quad((*a, 23.45), (*c, 23.2), (*d, 23.2), (*e, 23.45), "roof_tpo", tint=70)
    for A, B, t0, t1 in ((a, c, 23.45, 23.2), (c, d, 23.2, 23.2), (d, e, 23.2, 23.45)): b.quad((*A, zr), (*B, zr), (*B, t1), (*A, t0), LT, tint=215)
    b.box(20.63, 24.13, 16.57, 21.53, 23.06, 23.12, "galvanized", skip="LTD", lod=FINE, bevel=0); joints(b, 20.63, 24.1, 16.6, 21.5, zr, 23.1, "FBR", 1.7)
    T = [(24.1, 17.35, 20.55), (31.0, 17.7, 20.5), (35.85, 18.2, 20.35)]; zb = zr + .85
    for (u, s, n), (u1, s1, n1), t0, t1 in zip(T, T[1:], (20.10, 19.95), (20.04, 19.88)):
        b.quad((u, s, t0), (u1, s1, t1), (u1, n1, t1), (u, n, t0), "paint_white", tint=200); b.quad((u, s, zb), (u1, s1, zb), (u1, s1, t1), (u, s, t0), LT, tint=215); b.quad((u1, n1, zb), (u, n, zb), (u, n, t0), (u1, n1, t1), LT, tint=215)
        b.quad((u1, s1, zb), (u, s, zb), (u, n, zb), (u1, n1, zb), LT, tint=60, lod=MID)
    for u in (24.6, 26.4, 28.2, 30.0, 31.9, 33.8, 35.4):
        k = (u - 24.1) / 6.9 if u < 31 else (u - 31) / 4.85; (s0, n0), (s1, n1) = ((17.35, 20.55), (17.7, 20.5)) if u < 31 else ((17.7, 20.5), (18.2, 20.35)); s, n = s0 + (s1 - s0) * k, n0 + (n1 - n0) * k; t = (20.10 - .06 * k if u < 31 else 19.95 - .07 * k)
        b.box(u - .03, u + .03, s - .035, n + .035, zb - .03, t + .035, "galvanized", skip="", tint=180, lod=FINE, bevel=0)
        if u in (26.4, 30.0, 33.8): [b.box(u - .05, u + .05, y - .05, y + .05, zr, zb - .03, "galvanized", skip="TD", lod=FINE, bevel=0) for y in (s + .15, n - .15)]
    b.box(31.1, 35.6, 16.9, 17.68, zr + .3, 19.8, "hvac", skip="D", tint=70, lod=MID, bevel=0)
    # between the two rooms: a tall duct high up, two flat ones low down
    b.box(6.45, 11.75, 20.05, 21.2, 21.5, 23.17, LT, skip="LR", tint=235, lod=ALL, bevel=0); b.box(6.45, 11.75, 16.35, 18.75, 17.9, 19.40, LT, skip="LR", tint=170, lod=MID, bevel=0); b.box(6.45, 11.75, 14.9, 16.2, 17.9, 19.16, "hvac", skip="LR", tint=170, lod=MID, bevel=0)
    for u in (7.6, 9.1, 10.6):
        for y0, y1, z0, z1 in ((20.0, 21.25, 21.45, 23.22), (16.3, 18.8, 17.86, 19.44), (14.85, 16.25, 17.86, 19.2)): b.box(u - .03, u + .03, y0, y1, z0, z1, "galvanized", skip="", tint=170, lod=FINE, bevel=0)
    b.box(-4.2, 20.6, 26.45, 27.65, 19.05, 19.5, "grating", skip="", tint=150, bevel=0, lod=MID); [b.box(x - .06, x + .06, y - .06, y + .06, zr, 19.05, "galvanized", skip="TD", lod=FINE, bevel=0) for x in np.arange(-3.9, 20.6, 3.35) for y in (26.6, 27.5)]
    # seven fan units behind the south screen, the duct that collects them, their pipes toward the screen
    for x in (36.0, 32.57, 29.14, 25.71, 22.28, 18.85, 15.95):
        w = 1.35 if x > 16 else .85; b.box(x - w, x + w, 12.85, 14.1, zr + .25, 19.39, LT, skip="D", tint=200, lod=MID, bevel=0); b.box(x - w + .15, x + w - .15, 12.2, 12.85, zr + .35, 18.55, "hvac", skip="BD", tint=60, lod=MID, bevel=0)
        for u in (-w * .33, w * .33): b.quad((x + u - .008, 12.846, zr + .3), (x + u + .008, 12.846, zr + .3), (x + u + .008, 12.846, 19.36), (x + u - .008, 12.846, 19.36), "bronze_dark", lod=FINE)
        for y in (13.0, 13.95): b.box(x - w, x + w, y - .06, y + .06, zr, zr + .25, "galvanized", skip="TD", lod=FINE, bevel=0)
    b.box(37.9, 39.25, 10.75, 15.7, zr + .3, 20.07, LT, skip="D", tint=170, bevel=0, lod=MID); joints(b, 37.9, 39.25, 10.75, 15.7, zr + .3, 20.07, "R", 1.6)
    # west bay: low white walls round a tan house
    pen(b, -15.3, -4.45, 9.42, 16.4, zr, 21.70, sides="F"); b.box(-15.3, -15.06, 9.66, 16.4, zr, 21.70, LT, skip="FD", tint=235, bevel=0); joints(b, -15.3, -4.45, 9.42, 16.4, zr, 21.7, "L")
    b.box(-12.4, -8.35, 10.9, 15.85, zr, 21.41, "cast_stone_rose", skip="DT", tint=200, bevel=0); b.quad((-12.4, 10.9, 21.41), (-8.35, 10.9, 21.41), (-8.35, 15.85, 21.41), (-12.4, 15.85, 21.41), "cast_stone_rose", tint=150); b.sweep([(-12.4, 10.9), (-8.35, 10.9), (-8.35, 15.85), (-12.4, 15.85)], EDGE, "metal_taupe_light", z=21.41, closed=True, lod=FINE); joints(b, -12.4, -8.35, 10.9, 15.85, zr, 21.3, "FBLR", 1.35)
    b.box(-8.0, -5.65, 14.6, 16.4, zr, 18.27, "hvac", skip="BD", tint=120, lod=MID, bevel=0); b.box(-7.85, -6.75, 12.3, 14.2, zr + .15, 19.32, LT, skip="D", tint=235, lod=MID, bevel=0)
    # parapet of the yard towards the west room: the stair heads
    for f in YARDS: yard(b, f)
    # small house of the lift: door to the roof
    with b.at(13.87, 9.1, zr, rot=90) as p: p.roof_door()


def deck(b, zr):
    """Behind the tiled roof: the plenum behind the two air handlers and the deck of four laboratory fans; the fourth carries a tall wind band, the other three open in the deck."""
    b.box(-6.9, 5.5, -27.95, -24.15, zr + .2, 11.08, "hvac", skip="D", tint=70, lod=ALL, bevel=0); joints(b, -6.9, 5.5, -27.95, -24.15, zr + .2, 11.08, "LR", 1.3)
    for x in (-3.8, -.7, 2.4): b.box(x - .03, x + .03, -27.99, -24.15, zr + .25, 11.12, "galvanized", skip="DB", lod=FINE, bevel=0)
    b.box(-5.25, 5.75, -24.15, -21.75, zr + .35, 12.70, "hvac", skip="D", tint=215, lod=ALL, bevel=0); joints(b, -5.25, 5.75, -24.15, -21.75, zr + .35, 12.7, "FBLR", 1.38)
    for i, (x, u) in enumerate(((-3.8, -4.84), (-1.1, -1.95), (1.65, .95), (4.5, 3.83))):
        with b.at(x, -22.95, 0) as p:
            zt = 14.5 if i == 3 else 12.92; p.revolve(Profile(.80, 12.70).to(.80 if i < 3 else .84, zt).to(.74, zt).to(.66, 12.72), "hvac", n=(20, 0, 0), lod=FINE, caps=False, tint=225); p.revolve(Profile(.72, 12.73).to(.16, 12.75).to(0, 12.80), "shadow_void", n=(20, 0, 0), lod=FINE, caps=False)
            p.revolve(Profile(.82, 12.70).to(.82, zt).to(.72, zt), "hvac", n=(0, 8, 0), lod=(1,), caps=False, tint=225); p.revolve(Profile(.72, zt - .002).to(0, zt - .06), "shadow_void", n=(0, 8, 0), lod=(1,), caps=False)
            for a in range(0, 180, 45): c, s = .70 * np.cos(np.radians(a)), .70 * np.sin(np.radians(a)); p.bar([(-c, -s, zt - .10), (c, s, zt - .10)], .035, .03, "galvanized", lod=FINE)
        # white hood that lets fresh air into the fan, its top slopes to the north-west
        x0, x1, y0, y1, zb, zs, zn = u - .92, u + .92, -21.75, -19.85, zr + .3, 10.97, 10.33; W = dict(mat=LT, tint=255, lod=MID)
        b.quad((x0, y0, zs), (x1, y0, zs), (x1, y1, zn), (x0, y1, zn), "paint_white", tint=200, lod=MID); b.quad((x1, y1, zb), (x0, y1, zb), (x0, y1, zn), (x1, y1, zn), "louver", tint=200, lod=MID); b.quad((x0, y1, zb), (x0, y0, zb), (x0, y0, zs), (x0, y1, zn), **W); b.quad((x1, y0, zb), (x1, y1, zb), (x1, y1, zn), (x1, y0, zs), **W)
        if i == 0: b.quad((x0, y0, zb), (-5.25, y0, zb), (-5.25, y0, zs), (x0, y0, zs), **W)      # stands out beside the plenum
        for x_ in (x0 + .1, x1 - .1): b.box(x_ - .05, x_ + .05, y1 - .12, y1 - .02, zr, zb, "galvanized", skip="TD", lod=FINE, bevel=0)


def atrium(b, zr, BG, BT):
    """Roof of the atrium: panes that let light through between 24 white ribs, a short slope to the west and a long one to the east. From above it is as light as the roofs beside it, and bluer."""
    xa, xr, xe, y0, y1 = -4.45, -2.95, 1.65, -17.7, 5.75; zw, zt, ze = 10.35, 11.04, 10.22; g, gt = "paint_bluegrey", 116
    b.quad((xa, y1, zw), (xa, y0, zw), (xr, y0, zt), (xr, y1, zt), g, tint=gt); b.quad((xr, y0, zt), (xe, y0, ze), (xe, y1, ze), (xr, y1, zt), g, tint=gt)
    b.quad((xa, y1, zr), (xa, y0, zr), (xa, y0, zw), (xa, y1, zw), BG, tint=BT); b.quad((xe, y0, zr), (xe, y1, zr), (xe, y1, ze), (xe, y0, ze), BG, tint=BT); b.poly([(xa, y0, zr), (xe, y0, zr), (xe, y0, ze), (xr, y0, zt), (xa, y0, zw)], BG, tint=BT); b.poly([(xe, y1, zr), (xa, y1, zr), (xa, y1, zw), (xr, y1, zt), (xe, y1, ze)], BG, tint=BT)
    ys = np.linspace(y0, y1, 25); up = .012; on = lambda x, z: z + up
    for s, n in zip(ys[:-1], ys[1:]):                                                       # clear glass at the foot of every bay: the dark dashes of the aerial photograph
        m = s + (n - s) * .3; b.quad((xr + .35, s + .05, zt + up - .35 * (zt - ze) / (xe - xr)), (xe - .25, s + .05, ze + up + .25 * (zt - ze) / (xe - xr)), (xe - .25, m, ze + up + .25 * (zt - ze) / (xe - xr)), (xr + .35, m, zt + up - .35 * (zt - ze) / (xe - xr)), "glass_frosted", lod=FINE)
        b.quad((xa + .2, m, zw + up + .2 * (zt - zw) / (xr - xa)), (xa + .2, s + .05, zw + up + .2 * (zt - zw) / (xr - xa)), (xr - .3, s + .05, zt + up - .3 * (zt - zw) / (xr - xa)), (xr - .3, m, zt + up - .3 * (zt - zw) / (xr - xa)), "glass_frosted", lod=FINE)
    for y in ys: b.bar([(xa, y, zw + .03), (xr, y, zt + .03), (xe, y, ze + .03)], .07, .06, "paint_white", lod=FINE)
    b.bar([(xr, y0, zt + .04), (xr, y1, zt + .04)], .34, .06, "paint_white", lod=MID)


def hoods(b, z):
    """Four low hoods against the wall of the atrium over the old roof; their tops rise towards it, the front is a louvre."""
    x0, x1, z0, z1 = -7.9, -5.75, 7.32, 7.76
    for y0, y1 in ((-14.2, -12.95), (-10.75, -8.45), (-4.25, -1.55), (2.1, 4.2)):
        b.quad((x0, y0, z0), (x1, y0, z1), (x1, y1, z1), (x0, y1, z0), "metal_panel_light", tint=215, lod=MID); b.quad((x0, y0, z), (x1, y0, z), (x1, y0, z1), (x0, y0, z0), LT, tint=140, lod=MID); b.quad((x1, y1, z), (x0, y1, z), (x0, y1, z0), (x1, y1, z1), LT, tint=140, lod=MID)
        b.quad((x0, y1, z), (x0, y0, z), (x0, y0, z0), (x0, y1, z0), LT, tint=140, lod=MID); b.quad((x0 - .01, y1 - .12, z + .5), (x0 - .01, y0 + .12, z + .5), (x0 - .01, y0 + .12, z0 - .15), (x0 - .01, y1 - .12, z0 - .15), "louver", tint=150, lod=FINE)


def screens(b, z):
    """Walls of plain panels, 3.6 m high, round the exhaust plant on the old low roof."""
    for q, hid in (((-23.3, -23.06, -7.35, 15.85), ""), ((-23.06, -17.5, 15.61, 15.85), "L"), ((-23.06, -17.62, -7.35, -7.11), "L"), ((-17.86, -17.62, -14.15, -7.35), "B"), ((-17.62, -14.6, -14.15, -13.91), "L")): b.box(*q, z, 8.31, LT, skip="D" + hid, tint=130, bevel=0); joints(b, *q, z, 8.31, "LR" if q[1] - q[0] < 1 else "FB", 1.8)
    # the far stage of roofs/atwood.json has no triangles left for the plant: there its ducts are one low box and its three stacks two tall ones
    for q, zt, mat, t in (((-22.6, -19.5, -2.2, 12.2), 7.42, "galvanized", 190), ((-20.85, -19.85, -4.0, -3.0), 12.95, "galvanized", 128), ((-15.25, -14.25, -2.9, -.7), 12.97, "paint_white", 128)): b.box(*q, z, zt, mat, skip="D", tint=t, bevel=0, lod=FAR)
