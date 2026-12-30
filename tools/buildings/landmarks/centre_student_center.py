"""Emory Student Center (2019): white north and south halls on limestone bases, a glass hall with a lantern, the stair street between them under one red eave with slats, a glass
bridge, terraces, and the stage on McDonough Field.

Frame: x to the south, y into the building (east), z = world height: the west plaza is at +0.78, the terraces at +8.28, the plaza behind at +8.2. All curved fronts lie on circles
about one point C; pol(r, t) gives places by radius and angle. Walls from Emory's own outline, moved by 0.70 m south and 0.43 m east onto the lidar (17 walls, residual 6 cm);
heights from the lidar; facades, eave, stair and stage from fourteen photographs with solved cameras (poses/student-center.json), 2 to 10 cm."""
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
import numpy as np
from kit import *
from kit.mesh import earcut2
from kit.mesh import MAT
from _centre_parts import rail as tube_rail

have = lambda *names: next(m for m in names if m in MAT)          # the first of these materials that exists
W, WH, RED, CAP, MARB = "stucco_bright", "paint_white", have("paint_brickred", "paint_signal_red"), "limestone_plain", "marble_plain"
LIME, COURSE = "limestone_long", .62                               # pieces 1.21 m long, half bond
GL, CLEAR, DK, TEAL, SEE, NIGHT = "glass_curtain", "glass_window", "glass_dark", "spandrel_teal", have("glass_clear", "glass_curtain"), "granite_black"     # NIGHT: the nearly black row under the ceiling of the glass hall
PLINTH, GREY, CURB, STEEL, PAVE, ROOF, BLK, JOINT = "granite", "paint_grey", "paint_charcoal", "aluminium", "walk_concrete", "roof_membrane", "paint_black", "stucco_grey"
STEP, SHADE = have("step_granite_dark", "step_granite"), 128 if "step_granite_dark" in MAT else 50     # dark blue-grey granite of the stair
GROUND, TERR, COPE = .78, 8.28, 8.41                                # west plaza; terraces; top of the limestone walls
FOOT, B1, B2, J1, J2, GT, HT = 8.50, 11.61, 12.91, 10.76, 13.72, 15.70, 16.04      # all upper windows: foot, two white bars, two butt joints, bar under the head, top of the dark head
H1, H2, H3 = 11.70, 13.06, 16.33                                   # bars of the glass hall and of the glass fronts of the terraces
SOF, EAVE, TOP, BOX = 17.15, 17.50, 19.0, 21.17                    # soffit and top of the red eave, white parapets, high boxes and lantern
SOG = SOF + .03                                                    # glass below the eave runs a little into it


def prof(*p): q = Profile(*p[0]); [q.to(*t) for t in p[1:]]; return q
def arc(r, *xs): return [(x, 155.5 - float(np.sqrt(r * r - (x - 42.7) ** 2))) for x in xs]          # points of a front with radius r
def pol(r, t, *z): return (42.7 + r * float(np.sin(t)), 155.5 - r * float(np.cos(t)), *z)            # the same by its angle t
def ux(f, x): return float((x - f.a[0]) / f.dir[0])                                                  # place on a front by its x


NORTH = [(-.10, 3.35), (6.62, 1.61), (13.40, .17), *arc(154.8, 14.1, 19.9, 25.1, 29.26), (29.67, 6.38), (43.45, 5.95), (43.45, 2.07), (51.50, 2.30), (50.05, 30.30), (49.49, 40.72),
         (44.2, 40.72), (44.2, 42.7), (33.2, 43.2), (33.5, 47.46), (15.66, 50.52), (14.6, 46.62), (12.79, 46.94), (10.34, 38.52), (5.38, 20.28), (3.64, 13.32), (2.63, 13.59), (2.21, 11.78)]
SOUTH = [(64.91, 11.52), *arc(145.63, 70.9, 77.8, 84.92), (89.99, 17.70), (83.43, 37.06), (84.56, 37.44), (81.14, 47.41), (69.19, 44.46), (69.50, 43.21), (60.18, 41.55)]
RING = [(-1.68, 2.61), (6.37, .46), (14.57, -1.27), *arc(156.3, 14.98, 19.5, 24, 28.5, 33, 37.5, 42.5, 47.5), (52.93, -.64), *arc(149.45, 52.45, 57, 61.5, 66, 70.5, 75, 79, 83, 87, 91, 94.62),
        (82.44, 49.12), (74.91, 47.34), (68.29, 45.74), (68.61, 43.70), (59.87, 42.11), (51.99, 41.08), (44.8, 40.9), (44.8, 43.97), (34.58, 44.41), (35.09, 48.79), (14.5, 52.35), (13.6, 48.23),
        (11.76, 48.54), (9.08, 38.76), (4.56, 21.95), (2.53, 14.24), (1.63, 14.43), (.91, 12.05)]                                                                         # outer edge of the red eave
HALL = lambda y: 51.50 - .0518 * (y - 2.30)                        # x of the glass wall beside the stair
SIDE = lambda y: 60.08 - .1266 * (y - 6.9)                         # x of the limestone wall on its other side
RAMP = 78.77                                                       # x of the retaining wall that runs on behind the south-east corner, beside the ramp
NW = lambda s, t, *z: (.968 * s + .2504 * t, .968 * t - .2504 * s, *z)      # frame of the closed house on the north roof: s to the south along it, t into the building
SE = lambda a, c, *z: (.9709 * a - .2397 * c, .2397 * a + .9709 * c, *z)    # frame of the machine room on the south block: a to the south, c into the building
NROOF, SROOF, LINING = 17.9, 17.8, "metal_panel_dark"              # the two main roofs; dark metal on the inside of parapets and screens


# ---------------------------------------------------------------------------------------------- glass walls, doors, ledges
def glass(f, us, zs, dark=(), smat=DK, g=GL, depth=.12, cap=(.07, .12), hcap=(.07, .09), use="lobby", **kw):
    """Curtain wall on a facade between measured lines: us = mullions from the first to the last edge, zs = bars from foot to head; dark = numbers of closed rows."""
    a, c, z0, z1 = us[0], us[-1], zs[0], zs[-1]
    f.put(Curtain(c - a, z1 - z0, cols=[(u - a) / (c - a) for u in us[1:-1]] or 1, rows=[(z - z0) / (z1 - z0) for z in zs[1:-1]] or 1, cap=cap, hcap=hcap, mat=WH, glass=g, spandrel=dark, spandrel_mat=smat, depth=depth, **kw), (a + c) / 2, z0, use=use)


def fill(f, u0, u1, z0, z1, mat, y=.05, lod=FINE, **k):
    """Closed panel in front of the glass."""
    with f.on() as p: p.quad((u0, y, z0), (u1, y, z0), (u1, y, z1), (u0, y, z1), mat, lod=lod, **k)


def bar(f, u0, u1, z0, z1, out, mat=WH, back=.12, lod=FINE):
    """Bar, shelf or curb on a front, from `back` behind the wall to `out` before it. Farther away only the wide shelves remain (lod=MID)."""
    with f.on() as p: p.box(u0, u1, -out, back, z0, z1, mat, skip="B", lod=lod, bevel=0 if lod == FINE else None)


def ledge(b, path, z, out, h=.14): b.sweep(path, prof((-.1, -h), (out, -h), (out, 0), (-.1, 0)), WH, z=z, lod=MID)


def doors(f, u0, u1, z, top, n=2, y=.12, mat=WH, t=.095):
    """White glazed door leaves in front of the glass: stiles 0.115, foot 0.26, a push bar at 1 m, a steel pull; the opening is reported to the game. Farther away a flat lattice."""
    w = (u1 - u0) / n; h = top - z
    with f.on(0, z) as p:
        p.mark("door", (u0 + u1) / 2, 0, 0, w=u1 - u0)
        for x in (u0, u1): p.box(x - .035, x + .035, y - t - .02, y, 0, h + .09, mat, skip="BD", lod=FINE)
        p.box(u0, u1, y - t - .02, y, h + .01, h + .10, mat, skip="BLR", lod=FINE)
        for i in range(n):
            a, c = u0 + i * w + (.04 if i == 0 else .004), u0 + (i + 1) * w - (.04 if i == n - 1 else .004); s = 1 if n == 2 and i == 0 else -1; m = c - .055 if s > 0 else a + .055
            p.frame(a, c, .012, h, (.115, .115, .26, .10), y - t, y, mat, lod=FINE); p.quad((a + .1, y - .004, 1.0), (c - .1, y - .004, 1.0), (c - .1, y - .004, 1.055), (a + .1, y - .004, 1.055), STEEL, lod=FINE)      # push bar behind the glass
            p.pipe([(m, y - t - .06, .75), (m, y - t - .06, 1.21)], .013, STEEL, n=(6, 0, 0), lod=FINE)
            for v in (.84, 1.12): p.pipe([(m, y - t, v), (m, y - t - .06, v)], .011, STEEL, n=(4, 0, 0), lod=FINE, caps=False)
            p.quad((a, y - t - .0045, .02), (c, y - t - .0045, .02), (c, y - t - .0045, .05), (a, y - t - .0045, .05), STEEL, lod=FINE)
        q = lambda x0, x1, z0, z1: p.quad((x0, -.112, z0), (x1, -.112, z0), (x1, -.112, z1), (x0, -.112, z1), mat, lod=(1,)); q(u0, u1, 0, .25); q(u0, u1, h - .1, h + .1); q(u0 - .03, u0 + .13, .25, h - .1); q(u1 - .13, u1 + .03, .25, h - .1)
        for i in range(1, n): q(u0 + i * w - .11, u0 + i * w + .11, .25, h - .1)


def seams(f, u0, u1, y, zs=(J1, J2)):
    for z in zs: fill(f, u0 + .05, u1 - .05, z - .007, z + .007, BLK, y)


def fin(f, u, z0, z1, front, back, w=.07, mat=WH):
    """Upright white blade of a window, `front` behind the wall face (negative: before it)."""
    with f.on() as p: p.box(u - w / 2, u + w / 2, front, back, z0, z1, mat, skip="BDT", lod=FINE)


def gaskets(f, us, zs, depth, w=.07, h=.07):
    """Black seals between the glass and the white bars, seen from the side and from below: along both sides of each mullion and under each transom."""
    with f.on() as p, p.lod(FINE):
        a, c, y0, y1 = zs[0] + h, zs[-1] - h, depth - .016, depth
        for u in us[1:-1]:
            x = u + w / 2 + .004; p.quad((x, y0, a), (x, y1, a), (x, y1, c), (x, y0, c), BLK); x = u - w / 2 - .004; p.quad((x, y1, a), (x, y0, a), (x, y0, c), (x, y1, c), BLK)
        for i, z in enumerate(zs[1:]): z -= h * (1 if i == len(zs) - 2 else .5) + .004; p.quad((us[0] + w, y1, z), (us[-1] - w, y1, z), (us[-1] - w, y0, z), (us[0] + w, y0, z), BLK)


def tall(f, u0, u1, fins=(), foot=FOOT, bars=(B1, B2), depth=.20, head=.14, front=.04, use="office"):
    """Tall window of the upper floors: white bars on the glass, white fins almost flush with the wall, a dark plate over the uppermost bar, two dark butt joints."""
    glass(f, [u0, *fins, u1], [foot, *bars, GT, HT], dark=(len(bars) + 1,), depth=depth, cap=(.07, .03), hcap=(.06, .05), use=use); fill(f, u0, u1, GT + .03, HT, DK, head); seams(f, u0, u1, depth - .01)
    for u in fins: fin(f, u, foot, GT + .03, front, depth)


def grooves(f, gaps=(), zs=(HT, 12.93, 12.62), us=(), tops=(), z0=TERR, z1=TOP - .15):
    """Joints of the white stucco: thin lines that stop at the windows (gaps in u). us: upright ones, tops: those that begin over a window."""
    ends = [0, *[u for g in sorted(gaps) for u in g], f.L]
    with f.on() as p, p.lod(FINE):
        for z in zs:
            for a, c in (zip(ends[::2], ends[1::2]) if z <= HT else [(0, f.L)]):
                if c - a > .15: p.quad((a, -.0045, z - .008), (c, -.0045, z - .008), (c, -.0045, z + .008), (a, -.0045, z + .008), JOINT, tint=20)
        for u, z in [(u, z0) for u in us] + [(u, HT) for u in tops]: p.quad((u - .008, -.0045, z), (u + .008, -.0045, z), (u + .008, -.0045, z1), (u - .008, -.0045, z1), JOINT, tint=20)


def railing(b, path, h=1.07, z=TERR, step=1.24, collide=True):
    """Stainless railing of the terraces along a foot line with the drop on its right: flat posts, nine cables, a round rail. Farther away flat posts and the rail."""
    q = np.array([(*p[:2], p[2] if len(p) > 2 else z) for p in path], float); b.pipe(q + [0, 0, h], .025, STEEL, n=(7, 3, 0), caps=False)
    for k in range(9): b.pipe(q + [0, 0, .20 + k * .094], .004, STEEL, n=(3, 0, 0), lod=FINE, caps=False)
    for i, (a, c) in enumerate(zip(q, q[1:])):
        L = np.hypot(*(c - a)[:2]); n = max(1, int(round(L / step))); rot = float(np.degrees(np.arctan2(c[1] - a[1], c[0] - a[0])))
        if collide: b._fence_collide(a, c, h)
        for k in range(0 if i == 0 else 1, n + 1):
            with b.at(*(a + (c - a) * k / n), rot=rot) as p: p.box(-.006, .006, -.045, .045, -.05, h - .02, STEEL, skip="DT", lod=FINE); p.quad((-.035, 0, 0), (.035, 0, 0), (.035, 0, h), (-.035, 0, h), STEEL, lod=(1,)) if k % 2 == 0 else None


def beam(b, p, q, z0, z1, w=.31, ends=False, lod=MID, mat=RED, top=False):
    """Beam seen from below, from p to q in plan: its underside and its two sides; top: in an open field, seen from the air as well."""
    p, q = np.array(p[:2], float), np.array(q[:2], float); d = (q - p) / np.hypot(*(q - p)); s = np.array([-d[1], d[0]]) * w / 2; v = lambda a, k, z: (*(a + s * k), z)
    b.quad(v(p, 1, z0), v(q, 1, z0), v(q, -1, z0), v(p, -1, z0), mat, lod=lod); b.quad(v(q, 1, z0), v(p, 1, z0), v(p, 1, z1), v(q, 1, z1), mat, lod=lod); b.quad(v(p, -1, z0), v(q, -1, z0), v(q, -1, z1), v(p, -1, z1), mat, lod=lod)
    if top: b.quad(v(p, -1, z1), v(q, -1, z1), v(q, 1, z1), v(p, 1, z1), mat, lod=lod)
    if ends: b.quad(v(p, 1, z0), v(p, -1, z0), v(p, -1, z1), v(p, 1, z1), mat, lod=lod); b.quad(v(q, -1, z0), v(q, 1, z0), v(q, 1, z1), v(q, -1, z1), mat, lod=lod)


# ---------------------------------------------------------------------------------------------- north block
def north(b):
    n = len(NORTH); z1 = [TOP] * n; z0 = [7.4] * n
    for i in (0, 1, 22, 23, 24): z1[i] = BOX
    for i in (8, 9, 10, 11, 12): z1[i] = 17.40
    for i in (0, 1, 2, 23, 24): z0[i] = -.2
    for i in (3, 4, 5, 6, 7, 8): z0[i] = TERR - .2
    z0[21] = z0[22] = 6.8; z0[9] = z0[10] = .3; z0[12] = z0[13] = z0[14] = 11.5
    w = b.walls(NORTH, z1, z0, W, name="north", thrift=True); C = w[24].L; high = dict(zs=(TOP + .05, HT, 12.93, 12.62, 8.35, 8.0), z1=BOX - .15)
    f = w[0]; glass(f, [.06, 1.95, 2.50, 4.45, 4.99, 6.28], [FOOT, B1, B2, GT, HT], dark=(3,), use="stair"); fill(f, .06, 6.28, GT + .03, HT, DK, .015); seams(f, .06, 6.28, .11); bar(f, .0, 6.34, 8.39, FOOT + .006, .05)      # north-west corner
    f = w[24]; glass(f, [.22, .62, 1.61, 1.95, 2.91, 3.24, 4.18, 4.47], [8.30, 10.83, 11.64], use="stair"); glass(f, [4.54, 6.32, 6.97, C - .06], [FOOT, B1, B2, GT, HT], dark=(3,), use="stair")
    glass(f, [.22, 1.52, 2.15, 3.95, 4.50], [11.77, B2, GT, HT], dark=(2,), use="stair"); fill(f, .22, C - .06, GT + .03, HT, DK, .015); seams(f, .22, C - .06, .11, (J2,)); bar(f, .07, 4.50, 11.635, 11.775, .35, lod=MID)
    ledge(b, [f.point(4.55), NORTH[0], w[0].point(6.25)], 13.05, .50, h=.13)
    for a, c in ((.62, 1.61), (1.95, 2.91), (3.24, 4.18)): doors(f, a, c, TERR, 10.76, n=1)
    for a, c in ((.22, .60), (1.63, 1.93), (2.93, 3.22), (4.20, 4.47)): bar(f, a, c, 8.30, FOOT, -.02, CURB)
    grooves(f, [(.2, C)], zs=(TOP + .05, HT)); grooves(w[0], [(0, 6.32)], zs=(TOP + .05, HT, 8.35, 8.0))
    f = w[1]; tall(f, 1.18, 2.77, foot=7.16, bars=(8.45, B1, B2), use="stair"); f.put(Panel(1.59, 2.05, W, .03), 1.975, 4.95); grooves(f, [(1.18, 2.77)], us=(5.24,), z0=.5, **high)
    for f, a, c, us in ((w[3], 15.81, 18.16, (14.85,)), (w[4], 20.94, 23.34, (19.96,))): a, c = ux(f, a), ux(f, c); tall(f, a, c, (a + 1.78,)); grooves(f, [(a, c)], us=[ux(f, u) for u in us], tops=(c - .01,))
    tall(w[6], 1.34, 3.72, (3.12,)); grooves(w[6], [(1.34, 3.72)]); grooves(w[2]); grooves(w[5], us=(.04, ux(w[5], 27.6), ux(w[5], 28.2)))
    f = w[7]; us = [.02, *[f.u_of(x, 6.2) for x in (31.45, 32.07, 33.93, 34.52, 36.4, 37.0, 38.87, 39.47, 41.35, 41.95)], f.L - .08]                                         # glass wall of the north terrace
    glass(f, us, [8.30, H1, H2, H3, SOG], dark=(3,), smat=NIGHT)
    for i in (3, 7): fill(f, us[i], us[i + 1], 16.36, SOF, WH, .02)
    for a, c, l in ((us[1] - .87, us[1], us[0]), (us[9] - .87, us[9], us[8])): doors(f, a, c, TERR, 10.78, n=1); bar(f, l, c, 10.86, 10.93, -.02)
    f = w[8]; glass(f, [.08, .75, 3.2, f.L - .08], [8.30, H1, H2, H3, SOG], dark=(3,), smat=NIGHT)
    hall(b, w); w[9].zone(-9, .80, CURB); w[10].zone(-9, .80, CURB)
    f = w[13]; glass(f, [.06, f.L - .06], [11.63, 12.95, 16.26, SOG], dark=(0, 2)); glass(f, [.06, f.L - .06], [17.62, 18.66], use="office")                                # conference room above the doors
    f = w[14]; us = [.06, *[f.u_of(x, 43) for x in (43.41, 41.69, 41.05, 39.22, 38.6, 36.79, 36.2, 34.35, 33.7)], f.L - .08]; glass(f, us, [11.63, 12.95, 16.26, SOG], dark=(0, 2)); glass(f, us, [17.62, 18.66], use="office")
    f = w[16]
    for a in (2.05, 6.85): tall(f, a, a + 2.41, (a + 1.78,))
    grooves(f, [(2.05, 4.46), (6.85, 9.26)], us=(5.0, 9.85, 13.9)); grooves(w[15]); grooves(w[17]); grooves(w[18]); grooves(w[19], us=(2.9, 5.9)); f = w[20]
    for i in range(4): big_north(f, f.L - .26 - 4.82 * i - 3.55, i == 3)
    grooves(f, [(f.L - .26 - 4.82 * i - 3.55, f.L - .26 - 4.82 * i) for i in range(4)]); f = w[21]; tall(f, 3.37, 5.14); grooves(f, [(3.37, 5.14)], us=(5.85,))
    for i in (3, 4, 5, 6, 15, 16, 17, 18, 19, 20, 21): w[i].zone(7.0, FOOT, GREY)
    north_roof(b)


def rim(b, path, z, top=TOP, t=.3, band=.55, ends=(0, 0)):
    """Parapet or screen along `path` (the roof on the left of the way) without its outer face: inside the membrane turned up by `band`, dark metal panels above it, a white coping. ends: which of its two ends are free."""
    at = lambda q, h: np.c_[np.array(q, float), np.full(len(q), h)]; c = P.coping(.05, .1); h = top + c.height; I = mitre(path, t); k = [len(path) - 1 - i for i in corners(at(path, 0))]
    up = lambda z0, z1, m, **q: b.grid(np.stack([at(I, z0), at(I, z1)], 1)[::-1], m, sharp_u=k, **q)
    if top - z < band + .15: up(z, h, W, tint=90)
    elif 1 < top - z < 2: up(z, z + band, W, lod=MID, tint=90); up(z + band, h, LINING, lod=MID, tint=150); up(z, h, "roof_membrane_grey", lod=FAR)
    else: up(z, z + band, W, lod=FINE, tint=90); up(z + band, h, LINING, lod=FINE, tint=150); up(z, h, LINING, lod=(1,), tint=170); up(z, h, "roof_membrane_grey", lod=FAR)
    k = corners(at(path, 0)); b.sweep(path, c, WH, z=top, lod=(0, 2)); b.grid(np.stack([at(path, top), at(path, h)], 1), WH, sharp_u=k, lod=(1,)); b.grid(np.stack([at(path, h), at(I, h)], 1), WH, sharp_u=k)
    for i, on in zip((0, -1), ends):
        if on: p, q = (I[0], path[0]) if i == 0 else (path[-1], I[-1]); b.quad((*p, z), (*q, z), (*q, h), (*p, h), WH, lod=MID)


def slab_roof(b, ring, z, mat=ROOF, tint=40): b.poly([(*q[:2], z) for q in ring], mat, tint=tint)


def slot(f, u0, u1, z, h=.25):
    """Dark slot under a screen that begins `h` above the roof."""
    with f.on() as p: p.quad((u0, .1, z), (u1, .1, z), (u1, .1, z + h + .06), (u0, .1, z + h + .06), BLK, lod=MID)


def fans(b, z, Q):
    """Exhaust fans on a kerb: x, y, width, height, kerb, 1 = blows upward through an open drum (the kitchens), 0 = down under a hood. Places and heights from the laser survey of 2018, photograph 138 and the aerials of 2024 and 2025.
    They stand here and not in the roof file because "up" lifts a thing there; the dark neck fills the gap that the kit leaves between kerb and hood."""
    for x, y, w, h, c, up in Q:
        with b.at(x, y, z) as o:
            o.mushroom_fan(w, h, up=bool(up), curb=c)
            if not up: o.pipe([(0, 0, c), (0, 0, c + (h - c) * .22 + .03)], w * .36, "shadow_void", n=(8, 0, 0), lod=FINE, caps=False)


def north_roof(b):
    """Roof of the north block: the machine room over the north-west corner, behind a high screen and open to the roof beside the closed white house; the parapets stand on the outer walls only (laser, photograph 138, oblique and vertical aerials of 2024 and 2025)."""
    k = dict(closed=False, collide=False, shadow=False, thrift=True); S = [NORTH[2], (13.75, 8.35)]; E = (8.1, 12.2); a, c = HALL(11.95) - 1.15, HALL(33.75) - 1.15; H = [NW(4.55, 13.7), NW(17.9, 13.7), NW(17.9, 20.1), NW(4.55, 20.1)]
    slab_roof(b, [*NORTH[:9], (43.45, 11.95), (a, 11.95), (c, 33.75), (43.45, 33.75), (43.45, 40.72), *NORTH[13:]], NROOF); rim(b, NORTH[2:9], NROOF); rim(b, NORTH[13:23], NROOF)
    fans(b, NROOF, ((24.7, 45.0, .65, 1.15, .53, 1), (26.5, 44.5, .70, 1.20, .58, 1), (27.75, 44.5, .55, .95, .33, 0), (28.65, 44.65, .60, 1.05, .43, 1), (27.4, 43.0, .65, 1.15, .53, 1), (30.8, 41.1, .60, .85, .30, 0), (30.9, 43.4, .50, .75, .30, 0), (31.5, 45.65, .60, 1.15, .53, 1), (32.35, 44.5, .60, 1.15, .53, 1)))
    f = b.walls(S, BOX, NROOF + .25, W, name="north-west screen", **k)[0]; slot(f, .2, f.L, NROOF); b.walls([E, NORTH[22]], BOX, NROOF, W, name="north-west screen, back", **k); rim(b, [E, *NORTH[23:], *NORTH[:2], *S], NROOF, BOX, .4, .5, (1, 1))
    for p, q, n in ((NORTH[23], NORTH[24], 1), (NORTH[24], NORTH[0], 2), (NORTH[0], NORTH[1], 1), (NORTH[1], NORTH[2], 1), (S[0], S[1], 1)):                      # posts of the lining
        p, q = np.array(p), np.array(q); d = (q - p) / np.hypot(*(q - p)); rot = float(np.degrees(np.arctan2(d[1], d[0])))
        for i in range(n):
            with b.at(*(p + (q - p) * (i + .5) / n + np.array([-d[1], d[0]]) * .4), rot=rot, lod=FINE) as o: o.box(-.08, .08, 0, .07, NROOF, BOX, WH, skip="FDT", bevel=0)
    with f.on(7.35, 20.35) as o: o.wall_light("pack")
    # the closed house: its north end a sunken strip behind parapets, the rest closed at the top; against it a casing with a ladder, a flue with a leaning top, a white box
    w = b.walls(H, BOX, NROOF, W, name="house on the north roof", collide=False, thrift=True); m = 7.4; ring = [NW(s, t) for s, t in ((m, 13.7), (17.9, 13.7), (17.9, 20.1), (m, 20.1))]; slab_roof(b, ring, BOX + .03, "roof_tpo", 140); b.sweep(ring, P.coping(.05, .1), WH, z=BOX - .06)            # its top is a quarter brighter than the roofs round it, as white as the machines (2025)
    slab_roof(b, [NW(s, t) for s, t in ((4.55, 13.7), (m, 13.7), (m, 20.1), (4.55, 20.1))], 20.45); rim(b, [NW(m, 20.1), NW(4.55, 20.1), NW(4.55, 13.7), NW(m, 13.7)], 20.45, BOX, band=1, ends=(1, 1)); b.quad(NW(m, 19.8, 20.45), NW(m, 14.0, 20.45), NW(m, 14.0, BOX), NW(m, 19.8, BOX), W, lod=MID)
    for f, us in ((w[0], (8.9,)), (w[1], (3.1,)), (w[2], (4.45, 8.9)), (w[3], (3.2,))): grooves(f, zs=(19.55,), us=us, z0=NROOF, z1=BOX - .1)
    for s0, s1, t0, t1, z in ((9.3, 11.6, 13.0, 13.7, 21.0), (15.0, 17.2, 20.1, 21.1, 20.4)): b.extrude([NW(*p) for p in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))], NROOF, z, WH, bevel=0, lod=MID, collide=True)
    with b.at(0, 0, NROOF, rot=255.495) as o: o.slab([(17.9, 0), (18.85, 0), (18.85, 1.4), (17.9, 2.4)], -16.65, -13.85, W, lod=MID)
    with w[1].on(4.65, 19.6) as o: o.wall_light("pack")


def big_north(f, a, door):
    """One of the four big windows of the north wall: a wide, a middle and a narrow light, between the last two a blue-grey fin 0.45 m deep."""
    glass(f, [a, a + 1.78, a + 3.05, a + 3.55], [FOOT, B1, B2, GT, HT], dark=(3,), depth=.20, cap=(.07, .16), hcap=(.06, .07), use="hall"); fill(f, a, a + 3.55, GT + .03, HT, DK, .03); seams(f, a, a + 3.55, .19)
    bar(f, a + 3.0, a + 3.1, FOOT, GT, .28, "paint_bluegrey", back=.2, lod=MID)
    if door:
        doors(f, a + .86, a + 1.76, 8.40, 10.82, n=1, y=.18)
        with f.on() as p: p.box(a + .7, a + 2.1, -1.3, 0, 7.9, 8.388, "step_concrete", skip="BD", lod=MID); p.collide_box(a + .7, a + 2.1, -1.3, 0, 7.9, 8.388)                  # landing of the exit door, level with the end of the path (no photograph)


def hall(b, w):
    """Glass hall: west front with the main doors, the long side along the stair, the doors to the upper plaza, the lantern above the roof."""
    Z, lan = [4.05, 7.11, 8.38, H1, H2, H3, SOG], [17.56, 19.48, 20.85]; SIGN = dict(font="DejaVu Sans", y=.112)
    D = .095; blades = lambda f, us, a, c: [fin(f, u, a, c, 0, D) for u in us]              # every second mullion is a deeper blade, flush with the wall
    def pane(f, us, zs, **k): glass(f, us, zs, depth=D, cap=(.07, .034), hcap=(.07, .036), use="atrium", **k); gaskets(f, us, zs, D)
    f = w[9]; us = [.09, 1.20, 1.80, 3.71, 4.35, 6.32, 6.95, f.L - .07]; pane(f, us, [.80, 3.98], g=CLEAR); pane(f, us, Z, dark=(1, 5)); fill(f, us[0], us[-1], 16.36, SOF, NIGHT, .07)
    bar(f, -.02, f.L, 3.925, 4.105, .45, lod=MID); b.entrance = f.point(us[2] + .98, .5); blades(f, us[2:7:2], .80, 3.92); blades(f, us[2:7:2], 4.11, SOF)
    for a, c in ((us[0], us[2]), (us[3], us[4]), (us[5], us[-1])): bar(f, a, c, .80, .935, -.01, CURB); bar(f, a, c, .935, 1.00, -.05)
    for a, c in (us[2:4], us[4:6]):
        doors(f, a + .03, c - .03, GROUND, 3.22, y=D, t=.075); bar(f, a, c, 3.23, 3.41, -.02)
        with f.on((a + c) / 2, 0) as p:
            for t, h, z, l in (("STUDENT CENTER", .105, 3.785, 1.33), ("NORTH", .125, 3.62, .72), ("605", .105, 3.472, .26)): p.letters(t, h, WH, z=z, width=l, **SIGN)
    for a, c in ((us[0], us[1]), (us[6], us[7])): fill(f, a, c, 16.36, SOF, WH, .02)
    f = w[10]; ks = [u + 2.445 * k for k in range(11) for u in (.65, 1.25)] + [27.50]; pane(f, [.07, *ks[:14]], [.80, 3.98], g=CLEAR); pane(f, [.07, *ks, f.L - .06], Z, dark=(1, 5)); fill(f, .07, f.L - .06, 16.36, SOF, NIGHT, .07)
    bar(f, 0, ks[13] + .035, 3.925, 4.105, -.02); bar(f, .07, ks[7], .80, .935, -.01, CURB); bar(f, .07, ks[7], .935, 1.00, -.05); fill(f, .07, ks[0], 16.36, SOF, WH, .02)
    step = [.935] * 4 + [2.08, 3.30, 3.30, 4.58, 5.82, 5.82, 7.08, 8.30]                        # the foot of the glass climbs with the stair, field by field: a dark panel under a white bar
    for k in range(3, 11):
        u0, u1, z, lo = ks[2 * k + 1], ks[2 * k + 3] if k < 10 else f.L, step[k + 1], step[k] - .45; fill(f, u0, u1, lo, z + .01, CURB, .02); fill(f, u0, u1, lo, z + .05, CURB, -.112, (1,)); bar(f, u0 + .03, u1 - .03 if k < 10 else u1, z, z + .07, -.045, back=D)
    for k in range(11): z = step[k]; blades(f, (ks[2 * k + 1],), z, 3.92 if z < 3.9 else SOF); blades(f, (ks[2 * k + 1],), 4.11, SOF) if z < 3.9 else None
    f = w[11]; pane(f, [.05, 1.90, 2.46, 4.33, 4.92, 6.79, 7.37, 9.23, 9.84, f.L - .05], [8.30, H1], g=CLEAR); f.zone(7, 8.30, WH)
    up = [4.42, 4.98, 6.86, 7.46, 9.31, 9.92]; pane(f, [*up, f.L - .05], [11.76, H2, H3, SOG], dark=(0, 2)); blades(f, up[1::2], 11.77, SOF); fill(f, up[0], up[1], 16.37, SOF, WH, .02); fill(f, up[4], up[5], 16.37, SOF, WH, .02)
    f = w[12]; glass(f, [.05, 1.09, 2.98, 3.59, f.L - .05], [11.63, H2, H3, SOG], dark=(0, 2), use="atrium")
    e, side = b.walls([NORTH[12], (33.15, 40.9), (33.23, 43.3)], 11.3, 7.4, WH, closed=False, name="north-east glass", thrift=True)                             # below the canopy: two pairs of doors, then a long glass wall down to the paving
    pane(e, [.12, 1.04, 2.96, 3.32, 5.20, 5.88, 7.66, 8.26, 10.02, 10.61, 12.37, 12.94, 14.68, 15.25, 16.10], [8.30, 11.18], g=CLEAR); e.zone(7, 8.30, WH); side.zone(7, 11.3, W); side.zone(7, FOOT, GREY)
    for a, c in ((1.04, 2.96), (3.32, 5.20)):
        doors(e, a + .04, c - .04, TERR, 10.67, y=D, t=.075); bar(e, a, c, 10.69, 10.88, -.02)
        with e.on((a + c) / 2, 0) as p: p.letters("STUDENT CENTER NORTH", .11, WH, z=10.945, width=1.62, **SIGN)
    with side.on(1.35, 10.25) as p: p.wall_light("sconce")
    b.deck([(33.3, 40.85), (49.41, 40.7), (49.2, 42.45), (44.25, 42.75), (33.3, 43.25)], 11.22, 11.60, WH, collide=False)
    lantern(b, us, up, lan)


def lantern(b, us, up, lan):
    """Row of glass over the hall: along the stair all of it, but the machines of the hall stand in a notch behind it, open to the north, so that between them only a strip of 1.15 m with a closed white top is left; on its two ends lie sunken roofs."""
    y0, y1 = 11.95, 33.75; a, c = HALL(y0) - 1.15, HALL(y1) - 1.15; X = 43.45; ring = [(X, 2.07), (51.50, 2.30), (49.49, 40.72), (X, 40.72), (X, y1), (c, y1), (a, y0), (X, y0)]
    l = b.walls(ring, [BOX] * 4 + [20.5, BOX, 20.5, BOX], 17.42, WH, name="lantern", thrift=True); g = lambda f, u, **k: glass(f, u, lan, use="atrium", **k); g(l[0], us); g(l[2], [.05, 1.09, 2.98, 3.59, l[2].L - .05])
    f = l[1]; g(f, [.07, *[u + 2.445 * k for k in range(11) for u in (.65, 1.25)], 27.55, 28.15, 29.4]); g(f, [31.2, 32.42, 33.02, 34.87, 35.5, 37.32, 37.93, f.L - .06]); g(l[7], [.08, 1.6, 2.2, 4.1, 4.7, 6.6, 7.2, l[7].L - .08]); g(l[3], [.08, 2.0, 2.6, l[3].L - .08])
    fill(f, 29.46, 30.28, 17.86, 20.1, "metal_panel_light", -.02, MID, tint=90); fill(f, 29.4, 29.46, 17.8, 20.16, GREY, -.03); fill(f, 30.28, 30.34, 17.8, 20.16, GREY, -.03); fill(f, 29.4, 30.34, 20.1, 20.16, GREY, -.031)          # closed field with a door to the roof of the bridge
    west, east = [(X, y0), *ring[:2], (HALL(y0), y0)], [(HALL(y1), y1), *ring[2:4], (X, y1)]; slab_roof(b, west, 20.45); rim(b, west, 20.45, BOX, .2, ends=(1, 0)); slab_roof(b, east, 20.48); rim(b, east, 20.48, BOX, .2, ends=(0, 1))
    b.poly([(*q, BOX + .1) for q in ((HALL(y0), y0), (HALL(y1), y1), (c, y1), (a, y0))], WH); b.sweep([(HALL(y0), y0), (HALL(y1), y1)], P.coping(.05, .1), WH, z=BOX); b.sweep([(c, y1), (a, y0)], P.coping(.05, .1), WH, z=BOX)
    l[5].zone(NROOF + .5, BOX, LINING)
    for p, q in (((HALL(y1) - .16, y1), (c, y1)), ((a, y0), (HALL(y0) - .16, y0))): b.quad((*p, 20.45), (*q, 20.45), (*q, BOX + .1), (*p, BOX + .1), WH, lod=MID)               # ends of the strip above the sunken roofs


# ---------------------------------------------------------------------------------------------- south block
def glassbox(b, a, c, m, door=False, name=None):
    """Glass box standing out of the white wall (a, c = its front corners in plan, m = way back to the wall): a slim blade and a deep one before the front, a light shelf over eye height, a dark head."""
    r = b.walls([a + m, a, c, c + m], HT + .012, TERR - .1, CURB, closed=False, name=name, shadow=False, thrift=True); f = r[1]; L = f.L; m1, m2 = .507 * L, .866 * L; g = CLEAR if door else GL; k = dict(depth=.08, cap=(.06, .06), hcap=(.06, .06))
    if door: glass(f, [.03, .75, m1, m2, L - .03], [8.30, 10.75], g=g, **k); glass(f, [.03, m1, m2, L - .03], [10.78, B1, B2, GT, HT], dark=(3,), **k); doors(f, .77, m1 - .03, TERR, 10.62, n=1, y=.08); [bar(f, *q, 8.30, FOOT, -.004, CURB) for q in ((.05, .72), (m1 + .04, m2), (m2, L - .05))]
    else: glass(f, [.03, m1, m2, L - .03], [FOOT, 10.82, B1, B2, GT, HT], dark=(4,), g=g, **k)
    for z0, z1 in ((8.4, 10.76), (10.88, GT + .03)): fin(f, m1, z0, z1, -.07, .03); fin(f, m2, z0, z1, -.18, .03)
    for s in (r[0], r[2]): glass(s, [.03, s.L - .02], [FOOT, B1, B2, GT, HT], dark=(3,), **k); seams(s, 0, s.L, .07)
    for s in r: fill(s, 0, s.L, GT + .03, HT, DK, -.004)
    bar(f, 0, L + .1, 10.745, 10.88, .45, back=.08, lod=MID); seams(f, .03, L - .03, .07, (J2,)); b.poly([(*q, HT + .012) for q in (a, c, c + m, a + m)], DK)


def south(b):
    z1 = [TOP] * 5 + [BOX] * 4 + [TOP, SROOF]; w = b.walls(SOUTH, z1, 7.4, W, name="south", thrift=True); P = lambda q: np.array(q, float)
    for f, a, c, m, us in ((w[0], 67.30, 69.71, 69.10, (66.09,)), (w[1], 72.16, 74.56, 73.95, (70.96,))): a, c, m = (ux(f, x) for x in (a, c, m)); tall(f, a, c, (m,)); grooves(f, [(a, c)], us=[ux(f, u) for u in us])
    grooves(w[2]); grooves(w[3])
    for i, (a, c) in enumerate((((80.93, 14.34), (84.43, 15.36)), ((85.60, 15.70), (89.01, 16.77)))): a, c = P(a), P(c); t = (c - a) / np.hypot(*(c - a)); glassbox(b, a, c, P((-t[1], t[0])) * .85, name=f"west box {i}")
    f = w[4]; q = P(f.point(0)) - P(f.point(0, 1.0)); at = (1.17, 6.00, 10.82, 15.55)
    for i, u in enumerate(at): glassbox(b, P(f.point(u, .6)), P(f.point(u + 3.56, .6)), q * .7, door=i in (1, 2), name=f"south box {i}")
    grooves(f, [(u, u + 3.56) for u in at]); z = [FOOT, B1, B2, GT, HT]
    with f.on() as p: [p.box(u - .15, u + .15, -.03, 0, 17.88, 18.0, BLK, skip="B", lod=FINE) for u in (7.95, 19.55)]                      # overflows of the low roof (photograph 138)
    f, e = w[6], w[7]; glass(f, [4.5, 6.26, 6.85, 8.70, 9.30, f.L - .06], z, dark=(3,)); glass(e, [.06, 1.22, 1.84, 3.67, 4.30, 6.14, 6.74, 8.6], z, dark=(3,)); fill(f, 4.5, f.L - .06, GT + .03, HT, DK, .015); fill(e, .06, 8.6, GT + .03, HT, DK, .015)      # south-east corner
    ledge(b, [f.point(4.46), SOUTH[7], e.point(8.64)], 13.05, .50, h=.13); grooves(f, [(4.5, f.L)], zs=(TOP - .05, HT, 12.93, 12.62)); grooves(e, [(0, 8.6)], zs=(TOP - .05, HT, 12.93, 12.62))
    with f.on() as p: p.box(8.07, 8.37, -.03, 0, 17.99, 18.10, BLK, skip="B", lod=FINE)                                         # overflow of the low roof
    grooves(w[8]); f = w[9]; glass(f, [5.5, 7.25, 7.85], [8.30, 10.78, B1, B2, GT, HT], dark=(4,), depth=.18, cap=(.07, .16)); fill(f, 5.5, 7.85, GT + .03, HT, DK, .015); doors(f, 5.56, 7.22, TERR, 10.70, y=.18); bar(f, 7.3, 7.82, 8.30, FOOT, -.05, CURB, back=.18)
    bar(f, 5.42, 7.93, 11.55, 11.66, .35, lod=MID); grooves(f, [(5.5, 7.85)], us=(3.4, 8.6))
    f = w[10]; wide = dict(depth=.28, head=.24, front=.11, use="lobby"); tall(f, 15.6, 19.44, (17.03,), **wide); tall(f, 20.75, 24.44, (22.04,), **wide); bar(f, 21.57, 24.63, 11.54, 11.61, .58, back=.28, lod=MID); grooves(f, [(15.6, 19.44), (20.75, 24.44)], us=(6.0, 11.0, 14.8, 20.1, 27.0))      # over the stair
    for i in range(11): w[i].zone(7.0, FOOT, GREY)
    south_roof(b)


def south_roof(b):
    """Roof of the south block: one floor, a parapet with a gap where the bridge comes in, and in the south-east a machine room between high screens, open to the north; its west end is a closed box (photograph 138, oblique and vertical aerials)."""
    k = dict(closed=False, collide=False, shadow=False, thrift=True); gap = (61.14, 35.45), (61.68, 32.0); slab_roof(b, SOUTH, SROOF)
    for q, on in (([SOUTH[10], gap[0]], (0, 1)), ([gap[1], SOUTH[0]], (1, 0))): b.walls(q, TOP, SROOF, W, name="parapet at the bridge", **k)
    rim(b, [*SOUTH[9:], gap[0]], SROOF, ends=(0, 1)); rim(b, [gap[1], *SOUTH[:6]], SROOF, ends=(1, 0))
    fans(b, SROOF, ((67.95, 38.55, .55, 1.05, .43, 0), (69.2, 36.8, .65, 1.70, .85, 1), (69.5, 38.05, .60, 1.15, .53, 1), (68.8, 33.45, .65, 1.50, .75, 1), (69.0, 28.5, .65, 1.15, .53, 1), (69.6, 27.1, .70, 1.30, .65, 1), (66.7, 26.8, .70, 1.45, .72, 1), (69.95, 23.5, .65, 1.25, .62, 1), (67.0, 23.9, .55, .80, .30, 0)))
    S = [SE(85.85, 6.2), (79.5, 35.72), SOUTH[5]]; N = [SOUTH[9], (72.2, 32.8)]; w = b.walls(S, BOX, SROOF + .25, W, name="south-east screen", **k); b.walls(N, BOX, SROOF, W, name="south-east screen, north side", **k); rim(b, [*S, *SOUTH[6:9], *N], SROOF, BOX, .4, .5, (0, 1))
    for f in w: slot(f, 0, f.L, SROOF)
    grooves(w[0], zs=(19.55,), us=(4.7,), z0=SROOF + .3, z1=BOX - .1)
    Q = [SE(*q) for q in ((78.6, 3.3), (85.85, 3.3), (85.85, 6.2), (78.6, 6.2))]; w = b.walls(Q, BOX, SROOF, W, name="box at the screen", collide=False, thrift=True); slab_roof(b, Q, 20.85); rim(b, [*Q[1:], Q[0], Q[1]], 20.85, BOX, .25)
    grooves(w[0], zs=(19.55,), us=(3.6,), z0=SROOF, z1=BOX - .1); grooves(w[1], zs=(19.55,), us=(2.1,), z0=SROOF, z1=BOX - .1); fill(w[1], 2.1, w[1].L, SROOF, SROOF + .25, BLK, -.02, MID)
    with w[1].on(.85, 20.3) as o: o.wall_light("pack"); o.pipe([(0, -.03, 0), (0, -.03, 17.85 - 20.3)], .014, STEEL, n=(4, 0, 0), lod=FINE, caps=False)
    b.extrude([SE(*q) for q in ((83.6, 6.2), (85.45, 6.2), (85.45, 9.6), (83.6, 9.6))], SROOF, 21.15, WH, bevel=0, lod=MID)


# ---------------------------------------------------------------------------------------------- limestone bases with their shopfronts
def shop(f, us, zz, door=False, foot=1.03, shelf=None):
    """One shop window (us = left edge, two mullions, right edge; zz = shelf, foot of the marble, head): four pieces of white marble, a row of upper lights, the light shelf, tall
    lights, or a pair of doors in the middle one. Windows with doors and those with foot=GROUND stand on a dark curb on the paving."""
    zs, zp, zh = zz; u0, u1 = us[0], us[-1]; w = u1 - u0; low = door or foot <= GROUND
    f.put(Panel(w, zh - zp, MARB, .04), (u0 + u1) / 2, zp); glass(f, us, [.80 if low else foot, zs - .06, zp], g=CLEAR, depth=.26, cap=(.07, .08), hcap=(.08, .08), use="hall")
    with f.on() as p, p.lod(FINE):
        for k in (.25, .5, .75): x = u0 + w * k; p.quad((x - .004, .036, zp), (x + .004, .036, zp), (x + .004, .036, zh), (x - .004, .036, zh), JOINT, tint=20)
    a, c = shelf or (u0, u1); bar(f, a, c, zs - .13, zs, .41, back=.26, lod=MID)
    if door: doors(f, us[1], us[2], GROUND, 3.15, y=.26); bar(f, us[1], us[2], 3.24, 3.36, -.16, back=.26)
    for q in (((us[0], us[1]), (us[2], u1)) if door else ((u0, u1),)) if low else (): bar(f, *q, .80, .90, -.15, CURB, back=.26); bar(f, *q, .90, .98, -.17, back=.26)


def joints(f, foot, top, n=None, half=False):
    """Lay the courses of one side: top = a bed joint, n = whole stones along it, half = the lowest course begins with half a stone."""
    k = 1.21 * n / f.L if n else 1; f.uvk = np.array([k, 1.0]); f.uv0 = np.array([(.605 / k if half else 0), -(top % COURSE) + COURSE])


def pier(f, g, u0, u1, head, top, out=.21):
    """Pier between two shop windows, round the slight bend of the front: whole stones, their courses in line with the wall."""
    w = f.pier(u0, f.L, -.3, head, out, wrap=(0, u1)) if g is not None else f.pier(u0, u1, -.3, head, out)
    for q, t in zip(w.sides, (.04, .16, .35, .46) if g is not None else (.04, .10, .46)): q.uvk = np.array([.5, 1.0]); q.uv0 = np.array([(t - q.u0) / .5, -(top % COURSE) + COURSE])          # between two upright joints of the pattern
    w.zone(-9, .87, PLINTH)


def strip(f, s0, s1, foot, zz):
    """Dark blue-green glass between two white fins, where two shop windows meet."""
    f.put(Panel(s1 - s0, zz[2] - foot, TEAL, .05), (s0 + s1) / 2, foot); fill(f, s0, s1, zz[1] - .008, zz[1] + .008, BLK, .046)
    for a in (s0 - .066, s1 - .006): bar(f, a, a + .072, foot if foot > 1 else .6, zz[2], .10, back=.20)


def module(w, i, zz, top, doors_in=(), south=True):
    """One bay of a curved base, 9.8 m: pier, shop window, strip of dark glass between two white fins, shop window, pier. w[i] runs from pier to strip, w[i + 1] to the next pier."""
    f, g = w[i], w[i + 1]; L, M = f.L, g.L; h = .375
    m = ([h, 1.475, 3.43, L - .58], [.03, L - 5.05 + 1.25, L - 5.05 + 3.20, M - h]) if south else ([h, 1.495, 3.44, L - .60], [.03, 1.03, 2.98, M - h])
    s0, s1 = m[0][-1] + .06, L - .03; sh = ((h, s0), (.03, M - h)) if south else ((h, s0 - .06), (-.03, M - h))      # one shelf passes in front of its fin
    shop(f, m[0], zz, 0 in doors_in, shelf=sh[0]); shop(g, m[1], zz, 1 in doors_in, shelf=sh[1]); strip(f, s0, s1, .80 if doors_in else 1.03, zz)


def slim(f, u, v=4.03, depth=.2):
    """Narrow window of the lower rooms in the limestone: a wide and a narrow light."""
    f.put(Window(1.17, 2.39, Fixed(1, 1), div_x=(.2,), mat=WH, frame=.055, mullion=.06, glass=CLEAR, depth=depth, use="office"), u, v)


def bases(b):
    zz = (4.04, 5.20, 6.40); v = 8.24; hp = 6.50; S = lambda t: float(42.7 + 155.4 * np.sin(t)); t3 = -.02613; piers = [S(t3 - .0627 * k) for k in (2, 1, 0)]; fins = [S(t3 - .0627 * k + 5.26 / 155.4) for k in (2, 1)]                     # north base
    n = [(13.78, 2.75), *arc(155.4, piers[0], fins[0], piers[1], fins[1], piers[2]), (42.69, .20), (42.69, -.65), (43.48, -.65), (43.50, 2.2)]
    w = b.walls(n, COPE, -.3, LIME, closed=False, name="north base", thrift=True); w.zone(-9, .87, PLINTH); [joints(f, .87, v, 4 if 0 < i < 5 else None, True) for i, f in enumerate(w)]
    for i in (1, 3): module(w, i, zz, v, (0, 1), south=False)
    for i in (0, 2, 4): pier(w[i], w[i + 1], w[i].L - .375, .375, hp, v)
    edge = n[:-1]; inner = [(43.48, .75), (43.1, .75), *arc(154.78, 38.3, 33.4, 29.5), (29.4, 2.6), (13.95, 3.4)]
    b.poly([(*q, COPE) for q in edge + inner], CAP); b.sweep(edge, prof((0, 0), (.02, 0), (.02, .17), (0, .17)), CAP, z=v, lod=FINE)
    b.box(42.66, 43.51, -.68, .22, 8.38, 8.52, CAP, skip="D", lod=MID)
    b.poly([(*q, TERR) for q in [(29.4, 1.6), *arc(154.8, 33.4, 38.3), (43.5, .8), (43.5, 6.0), (29.6, 6.5)]], PAVE); b.collide_quad((29.3, .9, TERR), (43.5, .3, TERR), (43.5, 6.0, TERR), (29.6, 6.5, TERR))
    railing(b, [(29.45, 1.55), *arc(154.5, 33.4, 38.3, 43.02), (43.02, -.32), (43.42, -.32)])
    # south base: beside the stair, round the recess with the doors, along the curved west front and the straight south front, round the corner to the ramp
    S = lambda t: float(42.7 + 153.15 * np.sin(t)); piers = [S(.17086 + .0641 * k) for k in range(4)]; fins = [S(.17086 + .0641 * k + 5.05 / 153.15) for k in range(3)]
    s = [(56.95, 31.6), (60.08, 6.9), (60.92, 7.0), (60.75, 7.95), (65.47, 8.63), (66.12, 3.34), (66.95, 3.46), (66.85, 4.27), *arc(153.15, *sorted(piers + fins)), (98.97, 13.02), (99.22, 12.27), (100.0, 12.5), (99.55, 13.75), (84.17, 52.93), (RAMP, 51.7)]
    w = b.walls(s, COPE, -.3, LIME, closed=False, name="south base", thrift=True); w.zone(-9, .87, PLINTH); [joints(f, .87, v, 4 if 7 < i < 14 else None, True) for i, f in enumerate(w)]
    for p, q in ((s[1], s[2]), (s[5], s[6])): p, q = np.array(p), np.array(q); t = (q - p) / np.hypot(*(q - p)); b.quad((*(q - t * .1), -.28), (*(q + t * .4), -.28), (*(q + t * .4), -.2), (*(q - t * .1), -.2), PLINTH, lod=MID)     # under the ground: makes the two wall ends beside the recess wide enough to count as walls in the packer, else they stay dark in the sun
    f = w[3]; L = f.L                                              # recessed wall with the south doors
    us = [.17, .53, 1.57, 1.92, 2.96, 3.30, 4.34, L - .06]; glass(f, us, [.80, 3.96, 5.24], g=CLEAR, depth=.17, cap=(.07, .12), use="lobby"); bar(f, .05, L - .02, 3.955, 4.125, .30, back=.17, lod=MID)                      # narrow panes between and beside three doors
    for a, c, t, l in ((*us[1:3], "STUDENT", .66), (*us[3:5], "CENTER", .56), (*us[5:7], "SOUTH", .48)):
        doors(f, a + .03, c - .03, GROUND, 3.25, n=1, y=.17); bar(f, a, c, 3.27, 3.445, -.06, back=.17)
        with f.on((a + c) / 2, 0) as p: p.letters(t, .105, WH, z=3.75, font="DejaVu Sans", y=.162, width=l); p.letters("605", .085, WH, z=3.57, font="DejaVu Sans", y=.162, width=.2) if t == "CENTER" else None
    for a, c in zip(us[::2], us[1::2]): bar(f, a, c, .80, .935, -.044, CURB, back=.17); bar(f, a, c, .935, 1.00, -.065, back=.17)
    for i in (8, 10, 12): module(w, i, zz, v)
    for i in (7, 9, 11, 13): pier(w[i], w[i + 1], w[i].L - .375, .375, hp, v)
    f = w[18]; low = dict(foot=GROUND)                             # south front: windows down to the paving, one and two pairs, the last pair with doors; two piers; three slim windows
    shop(f, [2.89, 3.98, 5.96, 7.12], zz, **low)
    for us, s0, s1, vs, door in (((7.80, 8.99, 10.97), 12.10, 12.58, (13.77, 15.69, 16.76), False), ((17.55, 18.74, 20.69), 21.88, 22.31, (23.45, 25.36, 26.43), True)):
        shop(f, [*us, s0 - .06], zz, door, shelf=(us[0], s0), **low); shop(f, [s1 + .06, *vs], zz, door, **low); strip(f, s0, s1, .80, zz)
    for a, c in ((7.08, 7.85), (16.72, 17.58)): pier(f, None, a, c, hp, v)
    for u in (31.62, 33.40, 36.98): slim(f, u)
    floor = [(57.2, 31.6), (60.35, 7.3), (60.5, 7.3), (60.4, 8.25), (65.75, 9.0), (66.4, 3.75), (66.6, 3.8), (66.55, 4.6), *arc(152.8, 72, 78.32, 83, 87.88, 93), (98.7, 13.4), (99.15, 13.9), (83.95, 52.5), (78.6, 51.3), (68.0, 49.95), (68.0, 45.9), (59.9, 43.6), (56.9, 41.2)]
    b.poly([(*q, TERR) for q in floor], PAVE); b.collide(np.array([(*q, TERR) for q in floor]), earcut2([np.array(floor)]))
    # the paving runs down until it dips under the plaza, round the end of the granite wall as far as the head of the ramp and past the head of the big stair; the drawn ground sinks to 7.98 in a band along the terrace and comes up again a metre further out
    c = (68.0, 49.95, TERR); e = (49.4, 41.0, 8.23); dip(b, [c] * 7 + [(68.0, 45.9, TERR), (59.9, 43.6, TERR), (56.9, 41.2, TERR), e, e, e],
        [(70.6, 50.55, 7.70), (69.72, 51.74, 7.83), (68.82, 52.5, 7.89), (67.67, 52.54, 7.89), (66.62, 52.02, 7.97), (65.92, 51.04, 8.02), (65.75, 49.95, 8.07), (65.75, 47.6, 8.07), (58.835, 45.66, 8.07), (56.48, 43.94, 8.07), (49.4, 43.75, 8.08), (48.7, 43.75, 8.08), (48.7, 41.0, 8.17)])
    for q in (((56.9, 33.2), (60.35, 7.3), (65.8, 9.0), (64.5, 40)), ((66.45, 3.75), (77.2, 6.72), (77.2, 14), (65.8, 11.6)), ((77.2, 6.72), (88.13, 9.68), (88.13, 17.2), (77.2, 14)), ((88.13, 9.68), (99.6, 13.6), (92.4, 32.0), (83, 32)), ((83, 32), (92.4, 32.0), (84.2, 52.93), (78.6, 51.4)), ((78.6, 51.4), (68, 50), (68, 40), (83, 40)), ((68, 45.9), (59.9, 43.6), (56.9, 41.2), (68, 41.2))):
        b.collide_quad(*[(*c, TERR) for c in q])
    b.sweep([(57.05, 30.8), *s[1:]], prof((-.42, .0), (0, 0), (.02, .0), (.02, .15), (-.42, .15), (-.42, -.2)), CAP, z=v, lod=MID); q = [w[18].point(u, -d) for d, u in ((.40, .42), (.40, w[18].L), (.80, w[18].L), (.80, .80))]     # the slab is wider along the south front
    b.poly([(*c, COPE) for c in q], CAP, lod=MID); b.quad((*q[2], TERR), (*q[3], TERR), (*q[3], COPE), (*q[2], COPE), CAP, lod=FINE)
    railing(b, [(57.5, 30.6), (60.42, 7.45), (65.75, 9.05), (66.42, 3.86), (66.55, 4.7), *arc(152.7, 72.6, 78.32, 83.1, 87.88, 93.4), w[18].point(.95, -.92), w[18].point(20.4, -.92), w[18].point(41.5, -.92), (78.5, 51.3), (68.1, 49.9)])
    for u in (7.7, 17.5, 27.3, 37.1): lamp(b, *w[18].point(u, -1.05), TERR)
    ramp(b, v)
    b.foot_ok(4, "shop windows of the south base: sills 20 cm above the planted bed (photographs 058, 127, 136, 006)", 85, 8.4, 14); b.foot_ok(4, "south front: windows down to the paving, on a dark curb (photographs 138, 042)", 95, 24.5, 8)
    b.foot_ok(4, "side wall of the glass hall, cut by the stair beside it (photograph 129)", 49.96, 30.17); b.foot_ok(4, "glass wall of the hall on the upper plaza, down to the paving (photographs 134, 059)", 45.8, 40.6, 9)
    b.foot_ok(4, "tall windows of the north front begin half a metre above the grass (photograph 060)", 9.1, 33.2, 4); b.foot_ok(4, "tall windows as on the north front (photograph 060); this side is not in any photograph", 27, 48, 6)
    for rule in (11, 12): b.foot_ok(rule, "door to the terrace on the north base, which has a railing all round (photographs 058, 127)", 31.0, 6.3)


def dip(b, inner, outer, deep=.35):
    """Paving between the lines `inner` and `outer` (x, y, z; the paving lies on the left of their way). The outer edge lies a few centimetres under the drawn ground and has a leaning face below it, so that no light comes through whatever the ground does."""
    for a, c, p, q in zip(inner, inner[1:], outer, outer[1:]):
        r = [a, p, q] + ([c] if c != a else []); b.poly(r, PAVE); b.collide_quad(*r, *([q] if len(r) < 4 else []))
        d = np.subtract(q, p)[:2]; n = np.array([d[1], -d[0]]) / np.hypot(*d) * .05; b.quad((*(p[:2] + n), p[2] - deep), (*(q[:2] + n), q[2] - deep), q, p, PAVE, lod=MID)


def ramp(b, v):
    """What stands beside the ramp behind the terrace: the limestone wall that runs on from the south-east corner with two rooms below, the low granite wall under the terrace, the railing."""
    Y = (51.7, 65.96, 68.6); X = RAMP - .5; T = (7.73, 6.80)
    for i, z in enumerate(T):
        f = b.walls([(RAMP, Y[i]), (RAMP, Y[i + 1])], z, 2.6, LIME, closed=False, name=f"ramp wall {i}", thrift=True, collide=False)[0]; joints(f, .87, v, None, True); lo = 2.6 if i else T[1]
        for u in (5.02, 6.85) if not i else (): slim(f, u, depth=.11)          # the bank of the ramp stands 24 cm behind the face of this wall
        b.quad((X, Y[i + 1], 5.6), (X, Y[i], 5.6), (X, Y[i], z), (X, Y[i + 1], z), LIME); b.quad((RAMP, Y[i + 1], lo), (X, Y[i + 1], lo), (X, Y[i + 1], z), (RAMP, Y[i + 1], z), LIME)
        b.sweep([(RAMP, Y[i]), (RAMP, Y[i + 1])], prof((-.52, 0), (.02, 0), (.02, .14), (-.52, .14), (-.52, 0)), CAP, z=z, lod=MID); b.collide_box(X, RAMP, Y[i], Y[i + 1], 2.6, z + .14)
    g = b.walls([(RAMP + .03, 51.65), (68.0, 50.2), (68.0, 45.9)], [v, TERR], [6.4, 7.7], "granite_ashlar", closed=False, name="terrace wall", thrift=True); b.sweep([g[0].point(0), g[0].point(g[0].L)], prof((-.3, 0), (.03, 0), (.03, .15), (-.3, .15), (-.3, 0)), "step_stone", z=v, lod=MID)
    railing(b, [(X - .12, Y[2], 6.57), (X - .12, 64.3, 6.76), (X - .12, 60.2, 7.05), (X - .12, 56.0, 7.28), (X - .12, 52.0, 7.36)][::-1], collide=False)


# ---------------------------------------------------------------------------------------------- forecourt
BED = [(37.3, -4.82), (36, -4.68), (34, -4.52), (31, -4.32), (28, -4.15), (25, -4.03), (23, -4.05), (21.3, -4.25), (19.7, -4.7), (18.1, -5.45), (16.6, -6.5), (15.3, -7.7), (14.3, -8.9), (13.7, -9.7)]     # wall of the raised bed, its face toward the building
SLOPE = [(9.7, -9.5), (13.33, .25)]                                # wall between the stair and the slope north of it, its face toward the stair
SEAT = [(48.1 + t, -12.35 + .02 * t + t * t / 84) for t in np.linspace(0, 9.72, 7)]    # wall to sit on, its slightly curved face toward the road (photographs 127 and 058, two centimetres apart)
LOW = [(43.62, -9.25, 1.6, 1.2), (43.62, -4.03, 1.6, .7), (42.4, -4.1, 1.6, .74), (41.0, -4.3, 1.6, .76), (39.3, -4.6, 1.6, .77), (37.32, -4.95, 1.6, .78)]                    # low wall round the south end of the raised bed: beside the steps and along the walk
KERB = [(13.8, -9.95, 3.36, 3.12), (13.95, -10.5, 3.36, 3.11), (14.45, -10.85, 3.33, 3.09), (18, -10.95, 3.13, 2.88), (22, -11.05, 2.92, 2.67), (26, -11.35, 2.73, 2.48), (30, -11.65, 2.52, 2.28), (34, -11.85, 2.31, 2.07), (36, -11.6, 2.18, 1.93), (36.95, -11.3, 2.14, 1.85),
        (37.45, -10.85, 2.14, 1.81), (38.3, -9.15, 2.11, 1.79), (39.7, -9.12, 1.97, 1.70), (41.25, -9.12, 1.82, 1.59), (42.7, -9.12, 1.67, 1.50), (43.15, -9.12, 1.63, 1.48)]                                                                    # low concrete wall between the brick road and the bed
NOSE = [(49.70, -8.42, 1.42), (50.08, -8.04, 1.29), (50.46, -7.66, 1.16)], [(55.85, -4.32, .92), (56.23, -3.94, .815)]                                                              # corner of each step before the main doors, height of its tread; 3 risers, brick terrace, 2 risers


def beside(L, d):
    """The line L moved by d to its left."""
    q = np.array(L, float); t = np.gradient(q, axis=0); t /= np.hypot(*t.T)[:, None]; return q + np.c_[-t[:, 1], t[:, 0]] * d


def freewall(b, L, t, z0, z1, few=1):
    """Free-standing wall of split granite with a slab on top: L = its face, the body on the left-hand side of the way."""
    ring = lambda L, r, l: [tuple(q) for q in (*beside(L, -r), *beside(L, l)[::-1])]
    for lod, K in ((FINE, L), ((1,), [q[:2] for q in close_to([(*q, 0, 0) for q in L], .06)])):
        b.extrude(ring(K, 0, t), z0, z1 - .13, "granite_ashlar", top=False, collide=lod == FINE, lod=lod); b.extrude(ring(K, .03, t + .03), z1 - .13, z1, "step_stone", bottom=lod == FINE, lod=lod)
    K = [*L[:-1:few], L[-1]]; b.extrude(ring(K, 0, t), z0, z1, "granite_ashlar", lod=FAR)


def court(b):
    """The walk below the road before the north base with the wall of the raised bed and the stair at its north end; before the hall the wall to sit on, behind it a brick terrace with two steps and the steps from the road."""
    from shapely.geometry import LineString
    freewall(b, BED, .42, .3, 3.24, 3); freewall(b, SLOPE, .42, .3, 4.60); freewall(b, SEAT, 1.0, .2, 1.68)
    with b.at(36.62, -5.2, 2.31, rot=5) as p: p.box(-.27, .27, -.24, 0, 0, .8, "metal_panel_light", skip="B", lod=FINE); p.box(-.12, .12, -.16, 0, -.6, 0, STEEL, skip="BT", lod=FINE); p.box(.33, .52, -.16, 0, -.6, .37, STEEL, skip="B", lod=FINE)      # cabinets on the end of the wall
    sitewall(b, LOW, .55); sitewall(b, KERB, .2, "step_concrete", "step_concrete", over=0., back=.12, far=False)
    o, d, r = np.array([9.92, -8.9]), np.array([.16, .987]), np.array([.987, -.16]); A, B = LineString([*BED, (12.9, -10.9)]), LineString([(9.18, -10.9), (14.2, 2.6)])                                                  # stair: 7 and 9 risers, as wide as the walls leave
    def ends(s, inn=0.): q = o + d * s; l = LineString([q - r * 2, q + r * 16]); a, c = (np.array(l.intersection(w).coords[0]) for w in (B, A)); return a + r * inn, c - r * inn
    S = [.38 * i for i in range(7)] + [3.55 + .33 * i for i in range(9)]; z = lambda i: 3.18 - .15 * i; E = [ends(s, -.2) for s in S] + [ends(6.5, -.2)]
    for i, (a, c) in enumerate(E[:-1]):
        b.quad((*c, z(i + 1)), (*a, z(i + 1)), (*a, z(i)), (*c, z(i)), "step_stone", lod=MID); a1, c1 = E[i + 1]; b.quad((*a, z(i + 1)), (*c, z(i + 1)), (*c1, z(i + 1)), (*a1, z(i + 1)), "step_stone", lod=MID) if i < 15 else None
    a, c = ends(-.7, -.2); b.quad((*a, z(0)), (*c, z(0)), (*E[0][1], z(0)), (*E[0][0], z(0)), "step_stone", lod=MID); K = [(-.7, 3.18), (0, 3.18), (2.66, 2.13), (3.55, 2.13), (6.52, .78)]
    for (s0, z0), (s1, z1) in zip(K, K[1:]): (a, c), (a1, c1) = ends(s0), ends(s1); b.collide_quad((*a, z0), (*c, z0), (*c1, z1), (*a1, z1)); b.quad((*a, z0), (*c, z0), (*c1, z1), (*a1, z1), "step_stone", lod=FAR)
    K = [(-.3, 3.18), *K[1:], (6.8, .78)]; m = o + r * 2.2
    for path in ([(*ends(s, .35)[0], h) for s, h in K], [(*(m + d * s), h) for s, h in K], [(*ends(s, .35)[1], h) for s, h in K]): tube_rail(b, path, h=.9, r=.021, mat=BLK)
    forecourt(b)


def forecourt(b):
    """Before the main doors, all of it derived from the photographs 127, 058 and 061: from the brick landing at the road three steps go down round a corner to a brick terrace that falls a little, two more to the walk; low walls at both ends, six handrails."""
    from shapely.geometry import LineString, Polygon
    from shapely.ops import split
    X, U, D = 43.62, NOSE[0], NOSE[1]; rear = lambda x: float(np.interp(x, *beside(SEAT, .97).T)); zu, zd = 1.03, .71
    ring = lambda a, c: [(X, a[1]), (a[0], a[1]), (a[0], rear(a[0])), (c[0], rear(c[0])), (c[0], c[1]), (X, c[1])]
    def risers(c, z0, z1):
        """The two upright faces under the edge of a step, leaning by 8 degrees: the packer takes upright ones for part of a wall and leaves the treads beside them without sun."""
        k = .14 * (z1 - z0); r = rear(c[0]); b.quad((c[0] + k, r, z0), (c[0] + k, c[1] + k, z0), (c[0], c[1], z1), (c[0], r, z1), "step_concrete", lod=MID); b.quad((c[0] + k, c[1] + k, z0), (X, c[1] + k, z0), (X, c[1], z1), (c[0], c[1], z1), "step_concrete", lod=MID)
    b.extrude(ring((U[0][0] - .45, U[0][1] - .45), U[0]), 1.1, U[0][2], "step_concrete", skip=(2, 3, 4, 5), lod=MID); risers(U[0], 1.1, U[0][2])
    for a, c, z in ((U[0], U[1], U[1][2]), (U[1], U[2], U[2][2]), (D[0], D[1], D[1][2])): b.extrude(ring(a, c), z - .16, z, "step_concrete", skip=(0, 1, 2, 3, 4, 5), lod=MID); risers(c, zd - .4 if c is D[1] else z - .16, z)
    # the terrace: two planes that fall from the upper steps to the lower ones, brick in a border of concrete
    (xi, yi, _), (xo, yo, zo) = U[2], D[0]; h = np.array([xo - xi, yo - yi]); hip = LineString([np.array([xi, yi]) - h * .2, np.array([xo, yo]) + h * .2]); all_ = Polygon(ring(U[2], D[0])); brick = Polygon([(X + .3, yi + .4), (xi + .4, yi + .4), (xi + .4, rear(xi) + .3), (xo - .5, rear(xo) + .3), (xo - .5, yo - .5), (X + .3, yo - .5)])
    fall = lambda x, y, n: zu + (zo - zu) * ((y - yi) / (yo - yi) if n else (x - xi) / (xo - xi))
    for part in split(all_, hip).geoms:
        n = part.representative_point().y > yi + (part.representative_point().x - xi) * h[1] / h[0]
        for g, m in ((part.intersection(brick), "paver_brick"), (part.difference(brick), "step_concrete")):
            for q in getattr(g, "geoms", [g]):
                if q.area > .01: q = q.simplify(.001); q = q if q.exterior.is_ccw else q.reverse(); b.poly([(x, y, fall(x, y, n)) for x, y in list(q.exterior.coords)[:-1]], m, lod=MID)
        q = part if part.exterior.is_ccw else part.reverse(); b.poly([(x, y, fall(x, y, n)) for x, y in list(q.exterior.coords)[:-1]], "paver_brick", lod=FAR); P = np.array([(x, y, fall(x, y, n)) for x, y in list(q.exterior.coords)[:-1]]); b.collide(P, [[0, i, i + 1] for i in range(1, len(P) - 1)])
    risers(D[0], zd - .3, zo - .004)
    for (x0, y0, z0), (x1, y1, _), z1 in ((U[0], (U[2][0] + .3, U[2][1] + .3, 0), zu), (D[0], (D[1][0] + .3, D[1][1] + .3, 0), zd)):         # slopes to walk on, and seen from afar
        for q in ([(X, y0, z0), (x0, y0, z0), (x1, y1, z1), (X, y1, z1)], [(x0, y0, z0), (x0, rear(x0), z0), (x1, rear(x1), z1), (x1, y1, z1)]): b.collide_quad(*q); b.quad(*q, "step_concrete", lod=FAR)
    a = U[0]; q = ring((a[0] - .45, a[1] - .45), a); P = np.array([(x, y, a[2]) for x, y in (q[0], q[1], q[4], q[5], q[2], q[3])]); b.collide(P, [[0, 1, 2], [0, 2, 3], [1, 4, 5], [1, 5, 2]])
    for path in ([(x, y0 + .03, z0) if k == 0 else (x, y0 + d, z) for k, (d, z) in enumerate(((0, z0), (.36, z0), (.36 + run, z1), (.72 + run, z1)))] for x, y0, z0, z1, run in ((43.74, -8.8, 1.42, 1.02, 1.08), (46.66, -8.8, 1.42, 1.02, 1.08), (43.76, -4.84, .93, zd, .74), (46.71, -4.84, .93, zd, .74))): tube_rail(b, path, h=.87, r=.021, mat=BLK, post=1.2)
    with b.at(44.94, .79, .78, lod=FINE) as p: p.box(-.065, .065, -.065, .065, -.05, .98, STEEL, skip="BT"); p.box(-.075, .075, -.075, .075, .98, 1.02, BLK, skip="B"); p.box(.065, .085, -.04, .04, .7, .86, BLK, skip="L")                    # post with the button that opens the doors
    for y, x0, z0, z1, run in ((-11.08, 49.29, 1.42, 1.02, 1.05), (-10.0, 55.49, .925, zd, .74)): tube_rail(b, [(x0, y, z0), (x0 + .38, y, z0), (x0 + .38 + run, y, z1), (x0 + .74 + run, y, z1)], h=.87, r=.021, mat=BLK, post=1.2)


# ---------------------------------------------------------------------------------------------- walls, steps and rails of the grounds
# faces of the granite walls (x, y, top, foot), the higher ground on the left-hand side of the way; lidar, checked in the photographs 042, 057, 136, 137, 138
TERRACE = [(99.45, 10.6, .84, .55), (101.6, 4.1, .87, -.28), (108.9, 7.25, .79, .05), (116.8, 10.98, .68, -.08), (114.7, 15.0, .68, .28), (112.7, 18.9, .72, .69)]
BRICKW = [(102.15, 4.45, -.18, -.9), (102.3, 2.6, -.18, -.93), (102.9, 1.3, -.18, -1.0), (103.9, .5, -.19, -1.06), (105.4, .1, -.2, -1.09), (107.0, .17, -.21, -1.13), (108.5, .56, -.22, -1.15), (110.2, 1.28, -.24, -1.12), (112.2, 2.22, -.26, -1.13), (114.2, 3.17, -.27, -1.16),
        (116.3, 4.12, -.29, -1.16), (118.4, 5.12, -.32, -1.18), (120.7, 6.2, -.36, -1.2), (122.9, 7.62, -.40, -1.2), (124.75, 9.25, -.42, -1.2), (126.15, 11.1, -.43, -1.2), (127.15, 13.0, -.43, -1.2), (127.7, 15.0, -.43, -1.15), (127.95, 17.0, -.42, -1.06), (127.9, 19.0, -.40, -1.0),
        (127.5, 20.9, -.40, -.88), (126.75, 22.7, -.41, -.78), (125.85, 24.65, -.42, -.74)]
WEST = [(*p, z, f) for p, z, f in zip([(x, 155.5 - float(np.sqrt(162.05 ** 2 - (x - 42.7) ** 2))) for x in (78.6, 82, 85, 88, 91, 94, 97, 100, 101.75)], (.60, .57, .48, .36, .22, .10, -.02, -.15, -.18), (.2, -.07, -.23, -.35, -.45, -.56, -.74, -.88, -.92))]
BEDW = [(98.0, 29.85, 1.28, .8), (99.6, 30.78, 1.28, .8), (100.95, 28.4, 1.28, .8), (101.75, 27.0, 1.15, .78), (104.9, 21.6, 1.15, .75), (107.55, 16.95, 1.15, .71), (109.2, 17.55, 1.15, .71), (110.5, 18.1, 1.15, .7), (111.8, 18.8, 1.15, .69), (113.2, 19.6, 1.15, .66), (114.35, 20.6, 1.15, .6),
        (115.2, 21.8, 1.15, .52), (115.85, 23.2, 1.15, .45), (116.15, 24.7, 1.15, .4), (116.1, 26.2, 1.15, .37), (115.6, 28.0, 1.15, .42)]
UPPER = [(89.3, 39.5, 1.75, .85), (94.1, 41.15, 1.75, 1.02), (95.4, 37.95, 1.75, 1.05), (98.45, 30.55, 1.62, 1.1)]
EAST = [(75.2, 55.8, 7.70, 7.3), (75.18, 59.4, 7.70, 7.11), (75.17, 61.0, 7.45, 6.99), (75.14, 63.0, 7.24, 6.88), (75.11, 64.5, 7.19, 6.80), (75.05, 67.55, 7.19, 6.62), (67.4, 66.75, 7.17, 6.72), (59.8, 65.9, 7.15, 6.83), (59.8, 58.35, 7.16, 6.95), (59.8, 55.75, 8.16, 6.97), (59.8, 55.3, 8.16, 7.0)]
NORTHB = [(48.4, 55.3, 8.16, 7.0), (48.4, 55.75, 8.16, 6.97), (48.4, 58.35, 7.31, 6.95), (48.1, 61.0, 7.30, 6.92), (47.8, 62.8, 7.29, 6.88), (47.1, 64.8, 7.28, 6.86), (46.1, 66.7, 7.28, 6.88), (44.8, 67.9, 7.28, 6.95), (42.8, 68.6, 7.28, 7.0), (39.5, 68.9, 7.28, 7.12), (36.8, 69.0, 7.28, 7.19)]
DOWN = [(78.77, 68.1, 6.94, 3.5), (79.3, 68.1, 6.92, 3.5), (83.55, 68.1, 5.34, 3.5), (85.3, 68.1, 5.27, 3.5), (88.6, 68.1, 4.18, 3.6), (89.05, 68.1, 4.15, 3.6)]                    # limestone, beside the stair from the plaza down to the road
STEPS = [((98.80, 25.50), (102.55, 27.56)), ((99.06, 26.10), (102.25, 27.85)), ((99.40, 26.90), (101.75, 28.19))]                                                                 # nosings of the three steps at the south walk, from the free end into the wall


def mitre(L, d):
    """The broken line L moved by d to its left, its corners kept sharp."""
    q = np.array([p[:2] for p in L], float); t = np.diff(q, axis=0); t /= np.hypot(*t.T)[:, None]; n = np.c_[-t[:, 1], t[:, 0]]; a, c = np.vstack([n[:1], n]), np.vstack([n, n[-1:]]); return q + d * (a + c) / (1 + (a * c).sum(1))[:, None]


def corners(L):
    """Numbers of the points where a line (x, y, z) turns by more than 23 degrees or changes its slope."""
    q = np.array([p[:3] for p in L], float); d = np.diff(q, axis=0); turn = np.diff(np.arctan2(d[:, 1], d[:, 0])); k = np.diff(d[:, 2] / np.hypot(d[:, 0], d[:, 1])); return [i + 1 for i in np.flatnonzero((abs((turn + np.pi) % (2 * np.pi) - np.pi) > .4) | (abs(k) > .12))]


def thin(L, n):
    """Every n-th point of a line, and all its corners."""
    k = corners(L); return [p for i, p in enumerate(L) if i % n == 0 or i == len(L) - 1 or i in k]


def close_to(L, tol):
    """The fewest points of a line (x, y, z, foot), its corners among them, whose broken line stays within tol of it; the foot, which is under the ground, within four times that."""
    q = np.array([p[:4] for p in L], float); keep = {0, len(q) - 1, *corners(L)}
    def cut(a, c):
        if c - a < 2: return
        d = q[c, :2] - q[a, :2]; m = q[a + 1:c]; t = np.clip((m[:, :2] - q[a, :2]) @ d / (d @ d), 0, 1)[:, None]; e = (m - q[a] - (q[c] - q[a]) * t) / (1, 1, 1, 4); e = np.maximum(np.hypot(e[:, 0], e[:, 1]), np.abs(e[:, 2:]).max(1)); i = a + 1 + int(e.argmax())
        if e.max() > tol: keep.add(i); cut(a, i); cut(i, c)
    k = sorted(keep); [cut(a, c) for a, c in zip(k, k[1:])]; return [L[i] for i in sorted(keep)]


def sitewall(b, L, w=.45, mat="granite_ashlar", cap="step_stone", back=.3, dv=0., over=.03, far=True):
    """Retaining wall along its face L, with a slab on top that follows the slope and an edge of 13 cm; from afar only its face."""
    for lod, K in ((FINE, L), ((1,), close_to(L, .1)), (FAR, thin(L, 5)))[:3 if far else 2]:
        c = corners(K); z, f = np.array([p[2:4] for p in K], float).T; lo = f - .3; h = .13 if lod != FAR else 0; at = lambda d, h: np.c_[mitre(K, d), h]; s = np.r_[0, np.cumsum(np.hypot(*np.diff([p[:2] for p in K], axis=0).T))]
        b.grid(np.stack([at(0, lo), at(0, z - h)], 1), mat, uv=np.dstack([np.c_[s, s], np.c_[lo, z - h] + dv]), sharp_u=c, lod=lod)
        if lod == FAR: continue
        sec = [(-over, -.13), (-over, -.018), (.018 - over, 0), (w - .015, 0), (w, -.015), (w, -back)] if lod == FINE else [(-over, -.13), (-over, 0), (w, 0), (w, -back)]
        b.grid(np.stack([at(d, z + e) for d, e in sec], 1), cap, sharp_u=c, sharp_v=list(range(1, len(sec) - 1)), lod=lod)
        for i, d in ((0, 1), (-1, -1)):                                # ends
            o, k = (at(x, z)[i][:2] for x in (0, w)); o, k = (k, o) if d > 0 else (o, k); b.quad((*o, lo[i]), (*k, lo[i]), (*k, z[i]), (*o, z[i]), mat, lod=lod)
    K = thin(L, 2); o, k = mitre(K, 0), mitre(K, w)
    for i in range(len(K) - 1): (_, _, z0, f0), (_, _, z1, f1) = K[i], K[i + 1]; b.collide_quad((*o[i], f0 - .3), (*o[i + 1], f1 - .3), (*o[i + 1], z1), (*o[i], z0)); b.collide_quad((*o[i], z0), (*o[i + 1], z1), (*k[i + 1], z1), (*k[i], z0)); b.collide_quad((*k[i + 1], z1 - back), (*k[i], z0 - back), (*k[i], z0), (*k[i + 1], z1))


def lamp(b, x, y, z):
    """Light bollard of the terraces: a steel drum, two rods, a thin disc with the lamp under it."""
    with b.at(x, y, z, lod=FINE) as p:
        p.revolve(prof((.10, 0), (.10, .38), (.0, .38)), STEEL, n=(8, 0, 0)); p.revolve(prof((.0, 1.085), (.125, 1.085), (.125, 1.11), (.0, 1.11)), STEEL, n=(8, 0, 0)); p.revolve(prof((.0, 1.06), (.05, 1.06), (.05, 1.085)), "lamp_glow", n=(6, 0, 0))
        for s in (-1, 1): p.pipe([(s * .06, 0, .37), (s * .06, 0, 1.09)], .011, STEEL, n=(4, 0, 0), caps=False)
        p.mark("light", 0, 0, 1.05, light="spot")


def grounds(b):
    """South of the building the terrace with its railing, the ringed bed along the brick road and the raised bed before the south doors; behind it the bed between plaza, stair and ramp; the wide stair and the stair to the road."""
    for L, w in ((TERRACE, .45), (BRICKW, .45), (WEST, .45), (BEDW, .45), (UPPER, .45), (EAST, .85), (NORTHB, .45)): sitewall(b, L, w)
    in_ = lambda L, d, k: [(*q, p[2]) for q, p in zip(mitre(L, d)[k], L[k])]
    q = in_(TERRACE, .70, slice(0, 5)); e = np.array(q[4]) + (np.array(in_(TERRACE, .70, slice(5, 6))[0]) - q[4]) * .62; railing(b, [np.array(q[0]) + (np.array(q[1]) - q[0]) * .04, *q[1:], e])
    for x, y in ((104.6, 5.95), (110.0, 8.45), (115.5, 11.2), (101.97, 24.93)): lamp(b, x, y, .72 if x > 109 else .78)
    # three steps and a small brick landing before the raised bed
    z = [.93, 1.08, 1.23]
    for i, ((a, c), (a1, c1)) in enumerate(zip(STEPS, [*STEPS[1:], ((97.97, 29.9), (99.66, 30.88))])):      # the last pair lies 6 cm inside the bed's wall: no slit before it
        b.quad((*a, .5), (*c, .5), (*c, z[i]), (*a, z[i]), "step_stone", lod=MID); b.quad((*a1, .5), (*a, .5), (*a, z[i]), (*a1, z[i]), "step_stone", lod=MID); b.poly([(*q, z[i]) for q in (a, c, c1, a1)], "step_stone"); b.collide_quad(*[(*q, z[i]) for q in (a, c, c1, a1)])
    (a, c), (a1, c1) = STEPS[0], STEPS[2]; b.collide_quad((*(np.array(a) + (.17, -.31)), .78), (*(np.array(c) + (.17, -.31)), .78), (*c1, 1.23), (*a1, 1.23)); b.collide_quad((97.97, 29.9, .5), (99.4, 26.9, .5), (99.4, 26.9, 1.23), (97.97, 29.9, 1.23))
    b.poly([(*q, 1.234) for q in ((99.62, 27.38), (101.05, 28.17), (99.52, 30.42), (98.36, 29.78))], "paver_brick", lod=MID)
    # the wide stair of the plaza and the two flights down to the road, both with stone cheeks
    with b.at(54.1, 55.85, 8.02, rot=180) as p: p.steps(11.4, 7, rise=.149, run=.375, mat="step_stone", landing=.5, below=.4)
    for x in (59.45, 57.1, 51.5, 48.75): tube_rail(b, [(x, 55.5, 8.02), (x, 55.85, 8.02), (x, 58.1, 6.975), (x, 58.75, 6.975)], h=.9, r=.021, mat=STEEL, posts=(0, .75, 2.1, 3.48))
    for q in (((48.4, 54.4, 7.985), (60.7, 54.4, 7.985), (60.7, 55.87, 8.018), (48.4, 55.87, 8.018)), ((77.7, 68.2, 6.55), (79.27, 68.2, 6.578), (79.27, 72.5, 6.578), (77.7, 72.5, 6.55))): b.poly(q, PAVE); b.collide_quad(*q)       # paving at the head of both stairs, all round it dips under the ground
    dip(b, [(48.4, 55.4, 8.007), (48.4, 54.4, 7.985), (48.4, 54.4, 7.985), (60.7, 54.4, 7.985), (60.7, 54.4, 7.985), (60.7, 55.87, 8.018)], [(47.6, 55.4, 7.82), (47.6, 54.4, 7.89), (48.0, 53.2, 7.95), (60.7, 53.2, 7.95), (61.4, 54.0, 7.95), (61.4, 55.87, 7.94)])
    dip(b, [(79.0, 72.5, 6.573), (78.3, 72.5, 6.561), (77.7, 72.5, 6.55), (77.7, 72.5, 6.55), (77.7, 68.2, 6.55), (77.7, 68.2, 6.55), (78.77, 68.2, 6.569)], [(78.95, 73.1, 6.27), (78.3, 73.1, 6.47), (77.5, 73.1, 6.49), (76.9, 72.5, 6.52), (76.9, 68.2, 6.52), (77.5, 67.6, 6.49), (78.4, 67.6, 6.50)])
    with b.at(79.25, 70.35, 6.58, rot=90) as p: p.steps(3.5, 10, rise=.146, run=.47, mat="step_stone", landing=.35, below=.5)
    with b.at(83.48, 70.35, 5.12, rot=90) as p: p.steps(3.5, 8, rise=.141, run=.47, mat="step_stone", landing=1.77, below=.5)
    dv = COURSE - 8.24 % COURSE; sitewall(b, DOWN, .5, LIME, CAP, dv=dv); sitewall(b, [(x, 72.6, z, f + .4) for x, y, z, f in DOWN[:0:-1]] + [(78.9, 72.6, 6.94, 6.0)], .5, LIME, CAP, dv=dv)
    run = [(79.25, 6.60), (83.48, 5.14), (85.25, 5.12), (88.54, 3.99), (88.95, 3.99)]; railing(b, [(78.15, 68.72, 6.60), *[(x, 68.72, z) for x, z in run]])
    for y in (69.02, 71.85): tube_rail(b, [(78.75, y, 6.58), *[(x, y, z) for x, z in run]], h=.9, r=.021, mat=STEEL)
    # black handrails of the ramp: along both sides of its two legs
    Z = lambda y: float(np.interp(y, (53.6, 55, 57, 60, 62, 64, 66, 68), (7.33, 7.33, 7.28, 7.08, 6.93, 6.80, 6.68, 6.62)))
    for x, ys in ((75.30, (67.9, 65.5, 63, 60.5, 57.4, 53.75)), (77.98, (67.9, 65.5, 63, 60.5, 57.4, 52.2))): tube_rail(b, [(x, y, Z(y)) for y in ys], h=.9, r=.024, mat=BLK, post=1.15)
    for L in ([(75.30, 53.75, 7.33), (72.0, 53.3, 7.61), (67.0, 52.65, 8.07)], [(77.98, 52.2, 7.33), (72.4, 51.45, 7.61), (67.0, 50.75, 8.07)]): tube_rail(b, L, h=.9, r=.024, mat=BLK, post=1.15, posts=None)


# ---------------------------------------------------------------------------------------------- stair street and bridge
def stair(b):
    """Three flights of 15 risers beside the glass hall, on the right five wide granite steps to sit on in each flight, three handrails."""
    r, t = 7.5 / 45, .305; J = ((.50,), (.26,), (.53,), (.26, .80), (.555,)), ((.60,), (.30, .91), (.625,), (.32,), (.654,)), ((.72,), (.37,), (.75,), (.385,), (.83,))                   # joints of the blocks
    for k, y0 in enumerate((10.97, 18.29, 25.61)):
        z0 = GROUND + 2.5 * k; z1 = z0 + 2.5; y1 = y0 + 14 * t; ym = y0 + 7 * t; x0, x1 = HALL(y0 + 7.32) - .03, HALL(y0) + 4.90; deep = 7.32 - 14 * t if k < 2 else .35
        with b.at((x0 + x1) / 2, y1 + deep, z1, tint=SHADE) as p: p.steps(x1 - x0, 15, rise=r, run=t, mat=STEP, landing=deep, below=.5)
        for i in range(15):                                        # butt joints of the treads
            for d in (1.24, 3.09): x, y, z = HALL(ym) + d, y0 + i * t - .022, z0 + i * r; b.quad((x - .005, y, z + .01), (x + .005, y, z + .01), (x + .005, y, z + r), (x - .005, y, z + r), BLK, lod=FINE)
        for j in range(5):                                         # blocks to sit on
            ya, yb = y0 + 3 * j * t, y0 + 3 * (j + 1) * t + .05 if j < 4 else y1 + deep; xa, xb = HALL(ya) + 4.88, SIDE(ya) - .10; z = z0 + 3 * (j + 1) * r
            b.box(xa, xb, ya, yb, z - .9 if j == 0 else z - .62, z, STEP, skip="BD", bevel=.012, tint=SHADE, lod=MID); b.box(xa, xb, ya, yb, z - .9 if j == 0 else z - .62, z, STEP, skip="BDLR", tint=SHADE, lod=FAR); b.collide_quad((xa, ya, z - .5), (xb, ya, z - .5), (xb, ya, z), (xa, ya, z)); b.collide_quad((xa, ya, z), (xb, ya, z), (xb, yb, z), (xa, yb, z))
            b.quad((xb, ya, z - .5), (SIDE(ya), ya, z - .5), (SIDE(ya), ya, z - .04), (xb, ya, z - .04), GREY, lod=FINE); b.quad((xb, ya, z - .04), (SIDE(ya), ya, z - .04), (SIDE(yb), yb, z - .04), (xb, yb, z - .04), GREY, lod=FINE)
            for s in J[k][j]: x = xa + (xb - xa) * s; b.box(x - .006, x + .006, ya - .0045, ya + .4, z - .5, z + .004, BLK, skip="BDLR", lod=FINE, bevel=0)
        for d in (.42, 2.20, 3.97): tube_rail(b, [(HALL(y0) + d, y0 - .15, z0), (HALL(y1) + d, y1 + .10, z1), (HALL(y1) + d, y1 + .45, z1)], h=.90, r=.021, mat=STEEL, posts=(0, .694, 2.088, 3.483, 4.876, 5.165, 5.515))
    b.box(SIDE(12.0) - .10, SIDE(12.0) + .05, 11.9, 12.1, 1.9, 2.1, BLK, skip="R", lod=FINE)
    for q in (((50.1, 30.23, TERR), (57.2, 30.23, TERR), (57.2, 31.6, TERR), (56.9, 41.2, TERR)), ((50.1, 30.23, TERR), (56.9, 41.2, TERR), (49.4, 41.0, 8.23))): b.poly(q, PAVE)
    b.collide_quad((49.9, 30.2, TERR), (57.6, 30.2, TERR), (56.9, 41.2, TERR), (49.4, 41.0, 8.23))
    b.poly([(48.2, 40.71, 8.18), (49.52, 40.71, 8.245), (49.4, 41.0, 8.23), (48.7, 41.0, 8.17)], PAVE); b.collide_quad((48.2, 40.71, 8.18), (49.52, 40.71, 8.245), (49.4, 41.0, 8.23), (48.7, 41.0, 8.17))        # up to the glass beside the doors to the upper plaza
    x0, x1 = HALL(29.7) + 4.88, SIDE(29.7) - .1; railing(b, [(x0 + .02, 30.4), (x1 + .3, 30.4)])
    b.pit([(51.3, 11.5), (58.9, 11.5), (56.8, 29.6), (50.6, 29.6)], .2)


def bridge(b):
    """Glass bridge over the stair, seen through: on each side eight flush panes with thin black joints between white bands, a short white return at the ends; inside white posts, columns, a white ceiling, grey carpet."""
    lo, hi = 12.05, 17.75; ring = [(49.85, 31.02), (55.82, 31.27), (61.72, 32.06), (61.2, 35.36), (55.48, 34.60), (49.68, 34.21)]; z0, z1 = 12.95, 16.22; k = dict(closed=False, collide=False, thrift=True)
    for name, run in (("bridge west", ring[:3]), ("bridge east", ring[3:])):
        b.walls(run, hi, z1, WH, name=name + " head", **k)
        for i, f in enumerate(b.walls(run, z0, lo, WH, name=name, **k)):
            a, c = (0, f.L - .30) if i else (.30, f.L); X = np.linspace(a, c, 5); e = (c, f.L) if i else (0, a)
            with f.on() as p:
                p.quad((e[0], 0, z0), (e[1], 0, z0), (e[1], 0, z1), (e[0], 0, z1), WH); p.quad((e[1], .06, z0), (e[0], .06, z0), (e[0], .06, z1), (e[1], .06, z1), WH, lod=MID)
                with p.at(use="lobby", room=3 + i) as q:
                    for x0, x1 in zip(X, X[1:]): q.quad((x0, .02, z0), (x1, .02, z0), (x1, .02, z1), (x0, .02, z1), SEE, lod=FINE)
                    q.quad((a, 0, z0), (c, 0, z0), (c, 0, z1), (a, 0, z1), SEE, lod=(1,)); q.quad((a, 0, z0), (c, 0, z0), (c, 0, z1), (a, 0, z1), GL, lod=FAR)
                for n, x in enumerate(X if i == 0 else X[1:]):
                    p.quad((x - .012, .010, z0), (x + .012, .010, z0), (x + .012, .010, z1), (x - .012, .010, z1), BLK, lod=FINE); p.box(x - .04, x + .04, .035, .19, z0 - .2, z1, WH, skip="DT", lod=FINE, bevel=0)
                    if (n + i) % 2: p.box(x - .14, x + .14, .32, .60, 12.72, z1, WH, skip="DT", lod=MID, bevel=0)
                p.box(0, f.L, -.025, 0, z0 - .07, z0 + .004, WH, skip="BLR", lod=FINE, bevel=0); p.quad((f.L, .1, 12.7), (0, .1, 12.7), (0, .1, z0), (f.L, .1, z0), WH, lod=FINE)
                for z in (z0, z1 - .03): p.quad((a, .008, z), (c, .008, z), (c, .008, z + .03), (a, .008, z + .03), BLK, lod=FINE)
    b.poly([(x, y, lo) for x, y in ring[::-1]], WH); b.poly([(x, y, hi) for x, y in ring], ROOF); b.poly([(x, y, 12.72) for x, y in ring], "paint_grey", lod=MID, tint=60); b.poly([(x, y, z1 + .03) for x, y in ring[::-1]], WH, lod=MID)
    for x in (51.1, 53.3, 55.5, 57.7, 59.9):                       # lamps in its underside and in its ceiling
        y = 32.7 + max(0, x - 55.5) * .12
        for z, m in ((lo - .004, "lamp_glow"), (z1 + .022, "lamp_glow")):
            with b.at(x, y, z, rot=20 if z < 13 else 8) as p: p.quad((-.05, .55, 0), (.05, .55, 0), (.05, -.55, 0), (-.05, -.55, 0), m, lod=MID if z < 13 else FINE)
    for x in (53.3, 57.7): b.mark("light", x, 32.8, lo - .1, light="spot")
    for run in (ring[:3], ring[3:]): b.sweep(run, prof((0, 0), (0, .28), (-.3, .28), (-.3, 0)), WH, z=hi, lod=MID)                                                        # white kerbs of its roof


# ---------------------------------------------------------------------------------------------- the red eave
LONG = (.0881, .1223, .1550, .1896, .2233, .2568, .2903, .3246)       # angles of the beams that run away from the front over the stair and the west terrace
CROSS = (145.275, 140.325, 135.375, 130.425, 125.575)                 # radii of the beams across the stair
NBEAM = (.0541, .0110, -.0222, -.0545)                                # angles of the beams over the north terrace
LAMPS, NLAMP = (.0730, .0972, .1172, .1439), (.0600, .0328, -.0046, -.0390)


def turns(a, c, n): return [float(t) for t in np.linspace(a, c, n)]


CORNER = pol(147.0, .3381), pol(149.0, .3522)                         # inner and outer corner of the open field that turns round the south-west corner


def holes():
    """Open fields of the eave that only slats close: stair, west and south terrace in one, north terrace, east of the bridge."""
    return [[pol(149.0, t) for t in turns(.0655, .3522, 10)] + [(86.70, 36.35), (84.73, 36.27)] + [pol(147.0, t) for t in turns(.3381, .1453, 7)] + [pol(125.4, t) for t in turns(.1453, .0655, 4)],
            [pol(155.85, t) for t in turns(-.0805, .0632, 6)] + [pol(154.65, t) for t in turns(.0632, -.0805, 6)],
            [pol(120.35, .0708), pol(120.35, .1407), pol(115.9, .1407), pol(115.9, .0708)]]


def inset(ring, d):
    from shapely.geometry import Polygon
    from shapely.geometry.polygon import orient
    return list(orient(Polygon(ring).buffer(-d, join_style=2), 1).exterior.coords)[:-1]


def blade(p, q, w=.30, t=.028, n=6):
    """A slat from p to q in plan: an aerofoil leaning at 43 degrees, its lower edge toward the right-hand side of the way from q to p."""
    p, q = np.array(p, float), np.array(q, float); d = (q - p) / np.hypot(*(q - p)); s = np.array([d[1], -d[0]]); c, h = np.cos(np.radians(43)), np.sin(np.radians(43))
    sec = [(0, 0), (.24, -1), (.68, -.7), (1, 0), (.68, .7), (.24, 1)] if n == 6 else [(0, 0), (1, 0)]
    sec = [(w * (.367 - x * c) + y * t * h, SOF + .05 + w * x * h + y * t * c) for x, y in sec]; ring = lambda e: [(*(e + s * a), z) for a, z in sec]; return ring(p), ring(q)


def slats(b, p, q):
    A, Z = blade(p, q); b.loft([A, Z], RED, caps=False, lod=FINE)


def slat_far(b, p, q):
    (a, c), (d, e) = blade(p, q, .5, n=2); b.quad(a, d, e, c, RED, lod=(1,))


def eave(b):
    F = holes(); web = inset(RING, .105); H = EAVE - SOF
    b.extrude(web, SOF, EAVE, RED, holes=F, bottom=True, lod=FINE, bevel=0); b.extrude(RING, SOF, EAVE, RED, holes=F, bottom=True, lod=(1,), bevel=0); b.extrude(RING, SOF, EAVE, RED, bottom=True, lod=FAR, bevel=0)
    q = [(*pol(r, t), EAVE + .06) for r, T in ((148.9, (.0668, .105, .144)), (125.5, (.144, .105, .0668))) for t in T]; up = sum(p[0] * w[1] - w[0] * p[1] for p, w in zip(q, q[1:] + q[:1])) > 0; b.poly(q if up else q[::-1], RED, tint=0, lod=FAR)      # from afar the slats over the stair are a darker field
    b.sweep(RING, prof((-.105, 0), (-.055, 0), (-.055, .175), (-.105, .175)), RED, z=SOF, closed=True, lod=FINE); b.sweep(RING, prof((-.105, 0), (0, 0), (0, .075), (-.105, .075)), RED, z=EAVE - .075, closed=True, lod=FINE)      # face below, shadow gap, lip on top
    rad = lambda t, r0, r1, z0=SOF, z1=EAVE - .012, **k: beam(b, pol(r0, t), pol(r1, t), z0, z1, **k)
    for t in LONG[:2]: rad(t, 149.05, 146.92, top=True); rad(t, 146.92, 125.3, SOF - .11, ends=True, top=True)
    for t in LONG[2:]: rad(t, 149.0, 146.95, top=True); rad(t, 146.92, 145.6, SOF - .11, SOF + .05, ends=True)
    for t in NBEAM: rad(t, 155.9, 154.6, top=True); rad(t, 154.72, 153.42 if t > 0 else 152.70, SOF - .11, SOF + .02, ends=t > 0)
    b.sweep([pol(152.535, t) for t in turns(-.0873, .0024, 5)], prof((-.185, .56), (-.185, 0), (.185, 0), (.185, .56)), RED, z=16.59, lod=MID); [rad(t, 120.4, 115.8, top=True) for t in LONG[:2]]                             # deep beam before the recess of the north terrace
    for r in CROSS:                                                # beams across the stair, from wall to wall
        a = [pol(r, t) for t in turns(.0577, .1530, 5)]; b.sweep(a, prof((-.175, .56), (-.175, 0), (.175, 0), (.175, .56)), RED, z=16.94, lod=MID); b.sweep(a, prof((-.23, 0), (.23, 0), (.23, .075), (-.23, .075), (-.23, 0)), RED, z=EAVE - .07, lod=FINE)
    d = .0036; lines = [(t, 149.02, 125.3) for t in [LONG[0] - .00342 * k for k in range(1, 7)] + turns(LONG[0], LONG[1], 11)[1:-1] + turns(LONG[1], LONG[2], 11)[1:7]]
    lines += [(t, 149.0, 146.98) for t in turns(LONG[1], LONG[2], 11)[7:-1] + [t for a, c in zip(LONG[2:], LONG[3:]) for t in turns(a, c, 11)[1:-1]] + [LONG[-1] + .0034 * k for k in (1, 2, 3, 4)]]
    lines += [(t, 155.87, 154.63) for t in [.0541 + d, .0541 + 2 * d] + turns(.0541, .0110, 13)[1:-1] + turns(.0110, -.0222, 10)[1:-1] + turns(-.0222, -.0545, 10)[1:-1] + [-.0545 - d * k for k in range(1, 8)]]
    lines += [(t, 120.37, 115.88) for t in [LONG[0] - .0043 * k for k in range(1, 4)] + turns(LONG[0], LONG[1], 9)[1:-1] + [LONG[1] + .0043 * k for k in range(1, 5)]]
    for k, (t, r0, r1) in enumerate(lines):
        slats(b, pol(r0, t), pol(r1, t))
        if k % 2: slat_far(b, pol(r0, t), pol(r1, t))
    I, O = (np.array(q) for q in CORNER)                               # round the corner the slats of both sides end on its bisector
    for t in (.3415, .3449, .3483): k = (t - .3381) / .0141; slats(b, pol(149.0, t), tuple(I + (O - I) * k)); slat_far(b, pol(149.0, t), tuple(I + (O - I) * k)) if t == .3449 else None
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = tuple(O), (86.70, 36.35), (84.73, 36.27), tuple(I)      # south terrace: the slats run along the edge, the lower edge outside: open to the eye from the ground (006, 042), closed from above (138)
    for k in (.25, .5, .75): p, q = (ax + (dx - ax) * k, ay + (dy - ay) * k), (bx + (cx - bx) * k, by + (cy - by) * k); slats(b, p, q); slat_far(b, p, q)
    for y in (18.5, 23.2, 27.6, 32.3, 36.3):
        k = (y - 18.4) / 17.9; p, q = (90.88 - 6.15 * k - .75, 18.48 + 17.79 * k - .27), (93.13 - 6.43 * k + .05, 18.35 + 18.0 * k + .02); beam(b, p, q, SOF - .11, EAVE - .02, .3, ends=True, top=True)
    disc = lambda x, y, z, r, m, k=8: b.poly([(x + r * np.cos(a), y - r * np.sin(a), z) for a in np.linspace(0, 2 * np.pi, k, endpoint=False)], m, lod=FINE)
    with b.lod(FINE):
        for t in [.0882 + .01695 * k for k in range(-1, 16)] + [.0632] + [.0541 - .0169 * k for k in range(14)]:      # joints of the edge
            r = 149.395 if t > .066 else 156.245; (x, y), s, c = pol(r + .002, t), .006 * float(np.cos(t)), .006 * float(np.sin(t)); b.quad((x - s, y - c, SOF), (x + s, y + c, SOF), (x + s, y + c, SOF + .175), (x - s, y - c, SOF + .175), RED, tint=30)
        for r, ts in [(148.86, LAMPS)] + [(r + .32, LAMPS) for r in CROSS] + [(155.70, NLAMP)]:                                       # black spotlights between the slats
            for t in ts:
                with b.at(*pol(r, t, 17.16), rot=float(np.degrees(t))) as p: p.revolve(prof((.052, .012), (.072, .0), (.066, .26)), BLK, n=(7, 0, 0), caps=False); p.poly([(.055 * np.cos(a), .055 * np.sin(a), .012) for a in np.linspace(2 * np.pi, 0, 7, endpoint=False)], "lamp_glow")
        for r0, r1 in zip((149.0, *CROSS), CROSS):                     # tie rods between the slats
            for k in (.36, .68):
                r = r0 + (r1 - r0) * k; b.pipe([pol(r, t, SOF + .16) for t in turns(.0676, .1428, 5)], .006, BLK, n=(3, 0, 0), caps=False)
        for x, y in [(33.09, 2.71), (33.22, 5.46), (40.63, 2.37), (40.68, 5.09)] + [pol(155.1, t) for t in (-.1544, -.1311, -.1081, -.0847)]: disc(x, y, SOF - .004, .07, BLK); disc(x, y, SOF - .008, .045, "lamp_glow", 6)       # small lamps let into the solid soffit
        q = [pol(154.4, t) for t in turns(-.172, -.0835, 5)]
        for (x0, y0), (x1, y1) in zip(q, q[1:]): b.quad((x0, y0 + .012, SOF - .003), (x1, y1 + .012, SOF - .003), (x1, y1, SOF - .003), (x0, y0, SOF - .003), RED, tint=30)
    for t in (.0730, .1172): [b.mark("light", *pol(r, t, 17.1), light="spot") for r in (148.86, 135.7)]
    for t in NLAMP[1:3]: b.mark("light", *pol(155.7, t, 17.1), light="spot")
    for x, y in ((3.0, 1.9), (10, .4), (79.0, 47.2), (74.5, 46.1), (31.5, 45.2), (29, 48.9), (19, 50.6)): disc(x, y, SOF - .004, .07, BLK); b.mark("light", x, y, SOF - .1, light="spot")


# ---------------------------------------------------------------------------------------------- roof and stage
def collectors(b, x, ys, z=NROOF):
    """Row of solar water heaters on racks, facing south at 39 degrees: x = their upper edge, ys = the middle of each module of 1.22 x 3.05 m (aerials of 2024 and 2025)."""
    up, lo, run, h, t = 2.54, .62, 2.37, .61, .09; G, dx, dz = "metal_panel_gloss", .629 * t, .777 * t                          # dx, dz: thickness of a module, across it
    for y in ys:
        p = lambda k, s, d=0.: (x + run * k - d * dx, y + s, z + up + (lo - up) * k - d * dz); q = lambda k0, k1, s0, s1, m, d=0., **o: b.quad(p(k0, s0, d), p(k1, s0, d), p(k1, s1, d), p(k0, s1, d), m, **o)
        q(.0, 1, -h, h, "aluminium", lod=FINE); q(.013, .987, -h + .035, h - .035, G, -.09, lod=FINE, tint=150)
        b.quad(p(0, h, 1), p(1, h, 1), p(1, -h, 1), p(0, -h, 1), GREY, lod=FINE); b.quad(p(1, -h, 1), p(1, h, 1), p(1, h), p(1, -h), "aluminium", lod=FINE); b.quad(p(0, h, 1), p(0, -h, 1), p(0, -h), p(0, h), "aluminium", lod=FINE)
        for s in (-1, 1): o = [p(0, s * h, 1), p(1, s * h, 1), p(1, s * h), p(0, s * h)]; b.quad(*(o if s < 0 else o[::-1]), "aluminium", lod=FINE)
    y0, y1 = ys[0], ys[-1]; cut = [i for i, (c, d) in enumerate(zip(ys, ys[1:])) if d - c > 1.4]; groups = np.split(np.array(ys), [i + 1 for i in cut])
    for g in groups:
        c, d = g[0] - h, g[-1] + h; P4 = lambda k, y, o=0.: (x + run * k - o * dx, y, z + up + (lo - up) * k - o * dz); b.quad(P4(0, c), P4(1, c), P4(1, d), P4(0, d), G, lod=(1,), tint=150); b.quad(P4(0, d, 1), P4(1, d, 1), P4(1, c, 1), P4(0, c, 1), GREY, lod=(1,)); b.collide_quad(P4(0, c), P4(1, c), P4(1, d), P4(0, d)); b.collide_quad((x, d, z), (x, c, z), P4(0, c), P4(0, d))
        for k, r in ((.06, .045), (.94, .04)):                         # rails under the modules, posts
            u, v, w = P4(k, c + .1, 1.6); b.pipe([(u, v, w), (u, d - .1, w)], .035, STEEL, n=(4, 0, 0), lod=FINE)
            for yy in np.linspace(c + .5, d - .5, 4): b.pipe([(u, yy, z), (u, yy, w)], r, STEEL, n=(4, 0, 0), lod=FINE, caps=False); b.box(u - .16, u + .16, yy - .16, yy + .16, z, z + .1, "step_concrete", skip="D", lod=FINE, bevel=0)
        for yy in np.linspace(c + .5, d - .5, 4): b.pipe([P4(.94, yy, 2.0), (x + run * .06, yy, z + .15)], .03, STEEL, n=(4, 0, 0), lod=FINE, caps=False)
    b.quad((x, y0 - h, z + up), (x + run, y0 - h, z + lo), (x + run, y1 + h, z + lo), (x, y1 + h, z + up), G, lod=FAR, tint=150)
    b.pipe([(x - .12, y0 - h, z + up - .2), (x - .12, y1 + h, z + up - .2)], .05, "insulation_white", n=(5, 0, 0), lod=FINE)                         # manifold along the upper edge


def roof_things(b):
    """What belongs to the house itself: solar water heaters, the white kerb over the expansion joint. Machines, ducts, fans and drains: tools/buildings/roofs/student-center.json."""
    row = lambda y0, y1: [y0 + .61 + 1.27 * i for i in range(4)] + [y1 - .61 - 1.27 * i for i in range(4)][::-1]
    for x, y0, y1 in ((11.2, 19.65, 30.25), (16.55, 19.65, 30.25), (21.85, 19.65, 30.25), (20.9, 32.65, 43.1)): collectors(b, x, row(y0, y1))
    p, q = np.array([26.15, 6.6]), np.array([30.47, 47.3]); L = float(np.hypot(*(q - p)))
    with b.at(*(p + q) / 2, NROOF, rot=float(np.degrees(np.arctan2(*(q - p)[::-1])))) as o: o.box(-L / 2, L / 2, -.22, .22, 0, .34, WH, skip="D", lod=MID, bevel=0)


def stage(b):
    """Open-air stage on McDonough Field: a sloping roof plate that reaches 6 m over the field, four steel columns on two granite blocks, a white platform. Lidar and photograph 038."""
    R = lambda v: 11.60 - .1455 * v; M = 8.65; side = ((.8, 11.10), (1.2, 11.03), (2.35, 10.5), (4.0, 9.92), (6.3, 9.32), (8.4, 8.97), (10.6, 8.75), (12.4, 8.85), (13.97, 9.12)); half = lambda v: 9.88 - 1.32 * (v - .8) / 13.17; GR = "paint_charcoal"
    with b.at(12.67, -33.23, 0, rot=-30.15) as p:
        P = lambda s, v, z, i=0.: (M + s * (half(v) - i), v, z)
        p.quad(P(-1, .8, R(.8)), P(1, .8, R(.8)), P(1, 13.97, R(13.97)), P(-1, 13.97, R(13.97)), "metal_seam_white", tint=5); p.quad(P(-1, 13.97, R(13.97) - .3), P(1, 13.97, R(13.97) - .3), P(1, .8, R(.8) - .3), P(-1, .8, R(.8) - .3), GR)
        p.quad(P(-1, .8, R(.8) - .33), P(1, .8, R(.8) - .33), P(1, .8, R(.8)), P(-1, .8, R(.8)), GREY); p.quad(P(1, 13.97, 9.12), P(-1, 13.97, 9.12), P(-1, 13.97, R(13.97)), P(1, 13.97, R(13.97)), GR)
        for lod, S in ((MID, side), (FAR, (side[0], side[4], side[-1]))):                                          # side boards, deeper toward the back
            for (v0, a), (v1, c) in zip(S, S[1:]):
                p.quad(P(1, v0, a), P(1, v1, c), P(1, v1, R(v1)), P(1, v0, R(v0)), GR, lod=lod); p.quad(P(-1, v1, c), P(-1, v0, a), P(-1, v0, R(v0)), P(-1, v1, R(v1)), GR, lod=lod)
                for s, i in ((1, .16), (-1, .16)): q = [P(s, v0, a, i), P(s, v1, c, i), P(s, v1, c), P(s, v0, a)]; p.quad(*(q if s > 0 else q[::-1]), GR, lod=FINE); q = [P(s, v1, c, i), P(s, v0, a, i), P(s, v0, R(v0) - .3, i), P(s, v1, R(v1) - .3, i)]; (lod is MID and v0 < 1) or p.quad(*(q if s > 0 else q[::-1]), BLK, lod=lod)   # under 2.4 m tall: else the packer takes the inside for the wall and leaves half the outside unlit
        for k in range(7):                                         # rafters and purlins
            x = M - 8.3 + 2.72 * k; p.slab([(3.15, R(3.15) - .3), (3.15, 10.74), (6.9, 10.05), (13.8, 8.95), (13.8, R(13.8) - .3)], x - .06, x + .06, BLK, lod=MID)
        for v in (2.2, 4.4, 8.6, 10.2, 12.8): p.box(M - half(v) + .16, M + half(v) - .16, v - .05, v + .05, R(v) - .52, R(v) - .28, BLK, skip="LRT", lod=FINE)
        p.box(M - 8.0, M + 8.0, 6.78, 7.02, 9.10, 10.08, GR, skip="LR", lod=ALL, bevel=0); p.box(M - 8.0, M + 8.0, 11.48, 11.72, 8.54, 9.4, GR, skip="LR", lod=MID, bevel=0)
        with p.at(M + .33, 6.775, 9.36) as q: q.letters("EMORY", .45, STEEL, width=2.31)
        for s in (-1, 1):
            for v, zt in ((6.9, 10.3), (11.6, 9.7)): x = M + s * 8.0; p.box(x - .23, x + .23, v - .15, v + .15, 6.9, zt, GREY, skip="DT", bevel=0); p.collide_box(x - .23, x + .23, v - .15, v + .15, 6.9, 9.0)
            ring = [(M + s * a, v) for a, v in ((7.42, 6.5), (9.15, 6.5), (8.6, 12.0), (7.46, 12.0))]; ring = ring if s > 0 else ring[::-1]; p.extrude(ring, 1.0, 6.88, "granite_ashlar", collide=True, top=False)
            cap = [(M + s * a, v) for a, v in ((7.36, 6.42), (9.23, 6.42), (8.68, 12.08), (7.40, 12.08))]; p.extrude(cap if s > 0 else cap[::-1], 6.86, 6.98, "step_stone", lod=MID); x = M + s * 7.41
            q = [(x + s * -.0, 6.62, 3.12), (x + s * .03, 11.88, 3.12), (x + s * .03, 11.88, 6.8), (x, 6.62, 6.8)]; q = [(a - s * .012, v, z) for a, v, z in q]; p.quad(*(q[::-1] if s > 0 else q), "stucco_cream", lod=MID)                 # rendered inner faces
        with p.at(M - 7.4, 9.0, 3.15, rot=90) as q:                # electrical boxes on the left one
            for x, z, w, h, d, m in ((-1.3, 1.1, .28, .62, .16, "paint_red"), (-.55, .75, .62, 1.05, .24, "paint_cream"), (.55, .1, 1.05, 2.0, .34, "paint_cream"), (-.9, .1, .32, .45, .2, "paint_cream")): q.box(x - w / 2, x + w / 2, -d, 0, z, z + h, m, skip="B", lod=FINE)
            q.pipe([(-1.1, -.04, 1.8), (-1.1, -.04, 3.55)], .02, GREY, n=(5, 0, 0), lod=FINE); q.pipe([(1.35, -.04, .4), (1.35, -.04, 3.1)], .025, GREY, n=(5, 0, 0), lod=FINE)
        for x in (4.27, 6.85, 9.52, 12.19): p.box(x - .13, x + .13, 1.7, 1.95, R(1.8) - .62, R(1.8) - .3, GREY, skip="T", lod=FINE, bevel=0); p.mark("light", x, 1.8, R(1.8) - .7, light="spot")
        p.box(10.8, 11.45, 11.2, 11.5, 7.85, 8.32, BLK, lod=FINE, bevel=0); p.pipe([(11.12, 11.4, 8.3), (11.12, 11.55, 8.7)], .03, BLK, n=(5, 0, 0), lod=FINE)
        slab = [(M - 9.6, .9), (M + 9.6, .9), (M + 9.15, 13.4), (M - 9.15, 13.4)]; p.extrude(slab, .9, 3.10, "concrete_white", cap_mat="walk_concrete", collide=True); p.sweep(slab, prof((0, 0), (.015, 0), (.015, .24), (0, .24)), "concrete_white", z=2.86, closed=True, lod=FINE)


def build():
    b = Building("student-center", "Emory Student Center", osm=["way/761840928", "way/51301588"], origin=(7.23, 359.67), angle=-90, floors=(.78, TERR, 12.45)); b.thrift = "far"
    north(b); south(b); bases(b); court(b); grounds(b); stair(b); bridge(b); eave(b); roof_things(b); stage(b)
    b.note("Student Center: the raised bed hides the foot of the shop windows in the north base in every photograph; the doors in them are seen above it (127, 058), their lower half follows the south base.")
    b.note("Student Center: no photograph shows the east side of either block below the eave: windows and joints there follow the plan drawings and the lidar; what stands on the roofs comes from one photograph from the air (138), two oblique aerials of 2024 and the vertical one of 2025 (the laser of 2018 saw the building site).")
    b.note("Student Center, forecourt: shrubs hide the foot of the low granite wall along the walk (only its top is measured) and the inner border of the brick terrace.")
    b.note("Student Center, stair to the lower road: its east cheek and its second handrail are not seen and mirror the west side.")
    b.note("Student Center: the back of the stage (steps, railing) is not visible in any photograph and left plain. The shield on the south wall and beside the name on the stage is left out on purpose.")
    return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 2000), check="--check" in sys.argv)
