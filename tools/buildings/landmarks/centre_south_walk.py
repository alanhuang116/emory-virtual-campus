"""South walk of the Rollins School of Public Health: the paved way between 1462 Clifton Road and the O. Wayne Rollins Research Center, from the plaza of the school to the terrace of 1462, and the brick passage below it
as far as the Bio Bridge. No house: seat walls of precast concrete on both sides of the walk, skylights in the lawn, lamp poles, the walls round the maple beside the stairs, the kerb of the tree pit in the passage, the
trench drain and the railings at the head of the bridge.

Numbers and sources: docs/buildings/centre-south-walk.md. The frame is that of 1462 Clifton Road (way 43318134): x along its west front to the south-east, y into that house; heights are game heights.
MEASURED: every line and top of a wall in the raw lidar of 2018 (5 cm), the section of the seat walls in rsph/047 (2022) and 1462clifton/009, the skylights in rsph/047 and the aerial of October 2025, everything in the
passage in 1462clifton/010, whose cameras are solved. The terrace, its granite walls and the stairs belong to the house (tools/buildings/gen/special.py); paving, soil and lawns to the ground
(.cache/work/centre/south-walk_terrain.json); trees, benches, bins and banners to the game."""
import os, sys

sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from shapely.geometry import LineString
from kit import *
from kit.mesh import earcut2, unit

CAP, CT, BODY, BT = "cast_stone", 15, "cast_stone_tan", 118                 # washed concrete of the caps, the browner base
RED, RT = "granite_pink", 200                                              # granite of the terrace: material and tint as in tools/buildings/gen/special.py
W = .78                                                                    # width of the seat walls: all points of the lidar across the walls laid over one another
NOSE = [(-.13, -1), (-.10, -1), (-.045, -.262), (-.010, -.218), (0, -.165), (-.008, -.115), (-.035, -.072), (-.095, -.033), (-.17, -.010), (-.26, 0)]      # section of the cap toward the walk: (outward, up) from the edge of the walk and the top; -1: its underside
right = lambda d: np.array([d[1], -d[0]])


# ---------------------------------------------------------------------------------------------- seat walls
def rounded(q, r, n):
    """The line with its corners rounded off; r: radius, n: pieces of an arc."""
    q = np.asarray(q, float); out = [q[0]]
    for i in range(1, len(q) - 1):
        u, v = unit(q[i - 1] - q[i]), unit(q[i + 1] - q[i]); a = np.arccos(np.clip(u @ v, -1, 1)); t = r / np.tan(a / 2); c = q[i] + unit(u + v) * r / np.sin(a / 2); p0, p1 = q[i] + u * t - c, q[i] + v * t - c; w = np.pi - a
        out += [c + (p0 * np.sin((1 - s) * w) + p1 * np.sin(s * w)) / np.sin(w) for s in np.linspace(0, 1, n + 1)]
    return np.array(out + [q[-1]])


def normals(q):
    """Outward normal (to the right of the way) at every point of a line, longer at the corners, so that offsets keep their distance."""
    d = unit(np.diff(q, axis=0)); a, c = np.vstack([d[:1], d]), np.vstack([d, d[-1:]]); m = unit(a + c); return np.c_[m[:, 1], -m[:, 0]] / np.maximum((m * a).sum(1), .3)[:, None]


def face(p, z, poly, mat, way, **k):
    """An upright polygon [(point, height)] turned so that it looks along `way`."""
    q = np.array([(*a, h) for a, h in poly], float); n = np.zeros(3)
    for i in range(len(q)): n += np.cross(q[i], q[(i + 1) % len(q)])
    p.poly(q if n[:2] @ np.asarray(way, float) > 0 else q[::-1], mat, **k)


def seat(b, edge, back, top, foot, *, under=.28, r=.34, free=(True, True), cuts=(), plinth=None, name=""):
    """Seat wall of washed concrete. edge: line of its nose toward the walk, with the walk on the right hand; back: the line behind it, in the same sense; foot: how far down it goes; free: ends that show;
    cuts: joints of the cap, distances along the nose; plinth: height of a foot that stands out under the base."""
    edge, back = np.asarray(edge, float), np.asarray(back, float); lo = foot
    for lod, sec, arcs in ((FINE, NOSE, 6), ((1,), [(-.11, -1), (0, -.17), (-.05, -.045), (-.20, 0)], 2), (FAR, [(-.03, -1), (-.03, 0)], 0)):
        q = rounded(edge, r, arcs) if arcs and len(edge) > 2 else edge; n = normals(q); sec = [(a, -under if h == -1 else h * under / .28) for a, h in sec]; at = lambda a, h: np.c_[q + n * a, np.full(len(q), top + h)]
        if lod == FAR: b.grid(np.stack([at(-.03, 0) - [0, 0, top - lo], at(-.03, 0)], 1), CAP, tint=CT, lod=lod)
        else:
            b.grid(np.stack([at(a, h) for a, h in sec], 1), CAP, sharp_v=[1] if lod == FINE else None, tint=CT, lod=lod)
            b.grid(np.stack([at(-.12, lo - top), at(-.12, -under)], 1), BODY, tint=BT, lod=lod)
            if plinth: b.grid(np.stack([at(-.045, lo - top), at(-.045, plinth - top), at(-.125, plinth - top)], 1), BODY, sharp_v=[1], tint=BT + 20, lod=lod)
        ring = np.vstack([(q + n * sec[-1][0]), back[::-1]]); b.poly(np.c_[ring, np.full(len(ring), top)], CAP, tint=CT, lod=lod)
        for i in range(len(back) - 1): b.quad((*back[i + 1], lo), (*back[i], lo), (*back[i], top), (*back[i + 1], top), CAP, tint=CT - 10, lod=lod)
        for show, i, j, s in ((free[0], 0, 1, -1), (free[1], -1, -2, 1)):
            if show:
                way = unit(q[i] - q[j]); p = lambda a: q[i] + n[i] * a; w = -float((back[i] - q[i]) @ n[i])
                if lod == FAR: face(b, 0, [(p(-w), lo), (p(-.03), lo), (p(-.03), top), (p(-w), top)], CAP, way, tint=CT, lod=lod); continue
                face(b, 0, [(p(-w), top - under)] + [(p(a), top + h) for a, h in sec[(1 if lod == FINE else 0):]] + [(p(-w), top)], CAP, way, tint=CT, lod=lod); m = way * -.05
                face(b, 0, [(p(-w), lo), (p(-.12), lo), (p(-.12), top - under), (p(-w), top - under)], BODY, way, tint=BT, lod=lod)
    # ---- joints of the cap and of the base, which lie a hand's breadth apart
    q = rounded(edge, r, 6) if len(edge) > 2 else edge; L = LineString(q); sec = [(a, -under if h == -1 else h * under / .28) for a, h in NOSE]
    for s in cuts:
        if s <= .1 or s >= L.length - .1: continue
        m = np.array(L.interpolate(s).coords[0]); d = unit(np.array(L.interpolate(s + .02).coords[0]) - np.array(L.interpolate(s - .02).coords[0])); o = right(d); pr = np.array(sec[1:]); e = unit(np.gradient(pr, axis=0)); pr = pr + np.c_[e[:, 1], -e[:, 0]] * .004
        for (a0, h0), (a1, h1) in zip(pr[:-1], pr[1:]): b.quad((*(m + o * a0 - d * .006), top + h0), (*(m + o * a0 + d * .006), top + h0), (*(m + o * a1 + d * .006), top + h1), (*(m + o * a1 - d * .006), top + h1), "paint_umber", lod=FINE)
        w = W - .005; b.quad((*(m - o * .26 - d * .006), top + .004), (*(m - o * .26 + d * .006), top + .004), (*(m - o * w + d * .006), top + .004), (*(m - o * w - d * .006), top + .004), "paint_umber", lod=FINE)
        m = np.array(L.interpolate(min(s + .25, L.length - .05)).coords[0]) - o * .111; z = plinth or lo; b.quad((*(m - d * .005), z), (*(m + d * .005), z), (*(m + d * .005), top - under), (*(m - d * .005), top - under), "paint_umber", lod=FINE)
    # ---- to walk against and to sit on
    ring = np.vstack([edge, back[::-1]]); n = len(ring); b.collide(np.c_[ring, np.full(n, top)], earcut2([ring], np.full(n, top)))
    for i in range(n): a, c = ring[i], ring[(i + 1) % n]; b.collide_quad((*a, lo), (*c, lo), (*c, top), (*a, top))
    return L


def steplight(b, m, d, z0, z1):
    """Little louvred box low on the base of the west wall, one beside every joint of the cap (1462clifton/009)."""
    rot = float(np.degrees(np.arctan2(d[1], d[0])))
    with b.at(*m, 0, rot=rot) as c:
        c.box(-.16, .16, -.055, .01, z0, z1, "concrete_smooth", skip="B", tint=150, bevel=0, lod=MID)
        for k in range(4): z = z0 + .035 + k * (z1 - z0 - .06) / 4; c.quad((-.13, -.058, z), (.13, -.058, z), (.13, -.058, z + .026), (-.13, -.058, z + .026), "metal_panel_dark", tint=60, lod=FINE)


def seat_walls(b):
    e = lambda x: -5.595 - (31.64 - x) * .10534; w = lambda x: -10.245 - (29.93 - x) * .09857; nw = lambda x: -15.005 - (-17.65 - x) * .0872; k = W * 1.0055
    # east side, with its return toward 1462: joints every 6 feet, the first .8 m from the corner (rsph/047)
    edge = [(-8.76, -3.91), (-9.01, e(-9.01)), (31.70, e(31.70))]; back = [(-7.98, -3.91), (-8.215, e(-8.2) + k), (31.70, e(31.70) + k)]; s0 = np.hypot(*(np.array(edge[1]) - edge[0])) - .15; seat(b, edge, back, 15.78, 14.2, free=(True, False), cuts=[s0 - 3.3, s0 - 1.5, *(s0 + .8 + 1.83 * np.arange(23))])
    # west side from the way to the O. Wayne Rollins building to the gap at the bicycles: joints every 10 feet, a louvred box beside each
    edge = [(30.10, -19.42), (30.10, w(30.1)), (-8.90, w(-8.9)), (-8.90, -19.42)]; back = [(29.32, -19.42), (29.32, w(29.32) - k), (-8.12, w(-8.12) - k), (-8.12, -19.42)]; s0 = -19.42 - w(30.1); s0 = abs(s0) - .1; cuts = [s0 - 6.1, s0 - 3.05, *(s0 + 1.05 + 3.014 * np.arange(13)), s0 + 39.2 + 2.2]
    seat(b, edge, back, 15.90, 13.7, under=.27, free=(False, False), cuts=cuts, plinth=15.46); d = unit(np.array([-39.0, w(-8.9) - w(30.1)])); o = right(d)
    for i in range(13): p = np.array([29.93, w(29.93)]) + d * (1.33 + 3.014 * i) - o * .12; steplight(b, p, d, 15.38, 15.64)
    # the wall south of the way to that house
    seat(b, [(31.21, -12.10), (31.21, -19.42)], [(31.99, -12.10), (31.99, -19.42)], 15.80, 13.7, free=(True, False), cuts=[1.4, 4.45])
    # the corner north of the gap; the wall itself goes on as a part of the R. Randall Rollins Building
    seat(b, [(-17.65, -19.42), (-17.65, nw(-17.65)), (-22.42, nw(-22.42))], [(-18.43, -19.42), (-18.43, nw(-18.43) - k), (-22.42, nw(-22.42) - k)], 15.93, 14.2, under=.27, free=(False, True), cuts=[1.3, 3.3, 5.4, 8.4], plinth=15.55)
    # low plain walls along the house, the west edge of the beds on both sides of the gap
    with b.at(tint=CT): b.garden_wall([(-8.9, -19.72), (30.1, -19.72)], 16.10, CAP, thick=.60, coping=.12, over=.02, base=13.7); b.garden_wall([(-25.9, -19.72), (-17.65, -19.72)], 16.15, CAP, thick=.60, coping=.12, over=.02, base=13.7)


def north_foot(b):
    """Low wall of plain concrete along the north side of 1462 Clifton Road, .24 m wide, in two lengths with a step of a hand's breadth between them; behind it a strip of slabs .35 m lower (rsph/047, lidar). In the model
    the house stands 1.3 m farther back than it does in truth, so the strip is wider here."""
    x0, x1 = -.565, 2.3
    with b.at(tint=95, lod=MID):
        for y0, y1, top in ((0, 5.45, 16.03), (5.45, 28.0, 16.16)): b.garden_wall([(x0, y0), (x0, y1)], top, BODY, thick=.24, coping=.10, over=0, base=15.1)
        for y, top in ((.12, 16.03), (5.57, 16.16), (27.88, 16.16)): b.garden_wall([(x0 + .12, y), (x1, y)], top, BODY, thick=.24, coping=.10, over=0, base=15.1, ends=False)
    b.quad((x0 + .1, .2, 15.70), (x1, .2, 15.70), (x1, 27.8, 15.70), (x0 + .1, 27.8, 15.70), "step_concrete", tint=60, lod=MID); b.collide_quad((x0, .2, 15.70), (x1, .2, 15.70), (x1, 27.8, 15.70), (x0, 27.8, 15.70))
    for k in range(41): y = .75 + k * .66; b.quad((x0 + .12, y - .012, 15.706), (x1, y - .012, 15.706), (x1, y + .012, 15.706), (x0 + .12, y + .012, 15.706), "paint_umber", lod=FINE)


# ---------------------------------------------------------------------------------------------- skylights
def offset(r, d):
    """Convex ring moved outward by d."""
    r = np.asarray(r, float); s = np.sign(np.sum(r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1])); e = unit(np.roll(r, -1, 0) - r); n = np.c_[e[:, 1], -e[:, 0]] * s; return np.array([r[k] + np.linalg.solve(np.array([n[k - 1], n[k]]), [d, d]) for k in range(len(r))])


def wedge(b, x, y, zh, foot):
    """Skylight over the rooms below the lawn: a body of blue-grey stone with leaning sides, on it, set back by a hand's breadth, an upright rim that holds one pane. Highest toward the walk, falling by 15 degrees, wider on the
    way. The shape is that of its three brothers in the beds of the plaza (wedge() in centre_randall_rollins.py, taken from two photographs); it covers the one beside the walk in rsph/047 to 5 px of 2000."""
    M = "granite"; L, wh = 1.55, .60; wl = wh + L * np.tan(np.radians(16)); fall = np.tan(np.radians(15)); on = lambda q, dz: np.c_[q, zh - q[:, 0] * fall + dz]; rim = np.array([(0, wh), (0, -wh), (L, -wl), (L, wl)])
    body, base, top, inn, pane = on(offset(rim, .13), -.17), on(rim, -.17), on(rim, 0), on(offset(rim, -.06), 0), on(offset(rim, -.06), -.035); N = []
    for k in range(4): u = body[(k + 1) % 4] - body[k]; m = np.array([u[1], -u[0]]) / np.hypot(*u[:2]); N.append(np.cross(u, [*(m * (.30 if k % 2 == 0 else .55)), -1]))
    ft = np.array([np.linalg.solve(np.array([N[k - 1], N[k], [0, 0, 1]]), [N[k - 1] @ body[k], N[k] @ body[k], foot]) for k in range(4)])
    with b.at(x, y, 0, rot=90) as c:                                       # u of the drawing points into the lawn (+y), v to the north-west
        for k in range(4):
            q = (k + 1) % 4; f = lambda i, j, tint, lod: c.quad(i[k], i[q], j[q], j[k], M, tint=tint, lod=lod); f(ft, body, 62, ALL); f(body, base, 100, MID); f(base, top, 62, MID); f(top, inn, 100, MID); c.quad(pane[q], pane[k], inn[k], inn[q], M, tint=50, lod=FINE); c.collide_quad(ft[k], ft[q], top[q], top[k])
        c.quad(*pane, "glass_petrol", lod=FINE); c.quad(*on(offset(rim, -.06), 0), "glass_petrol", lod=(1,)); c.quad(*(body + [0, 0, .1]), "glass_petrol", lod=FAR); c.collide_quad(*top)
    b.paving.append([np.round(b.campus((x - v, y + u)), 2).tolist() for u, v in offset(ft[:, :2], -.05)])         # no soil and no grass inside


# ---------------------------------------------------------------------------------------------- beside the stairs
def red_wall(b, x, y0, y1, top, foot, joints, seen, thick=.42):
    """Low wall of dusky red granite like those of the terrace, along y; joints: distances from y1; seen: lowest height one sees on its +x and on its -x side. The material draws a joint every .9 x .6 m by itself, which these
    stones do not have: the near stage is built of pieces that each stay inside one field of that pattern (as in granite() of tools/buildings/gen/special.py)."""
    h = thick / 2
    with b.at(tint=RT, lod=(1, 2)): b.garden_wall([(x, y1), (x, y0)], top, RED, thick=thick, coping=.13, over=0, base=foot)
    cut = sorted({y0, y1, *(y1 - s for s in joints)}); P = lambda p, q, lo, hi, sx: [(p[0], p[1], lo), (q[0], q[1], lo), (q[0], q[1], hi), (p[0], p[1], hi)]
    for k, (a, c) in enumerate(zip(cut[:-1], cut[1:])):
        at = np.array([.9 * k, 1.8 * (k % 3)]) + .0075; n = int(np.ceil((c - a) / .885))
        for v0, v1 in zip(np.linspace(a, c, n + 1)[:-1], np.linspace(a, c, n + 1)[1:]):
            d = v1 - v0
            for s, lo in zip((1, -1), seen):
                m = int(np.ceil((top - .13 - lo) / .585)); e = (top - .13 - lo) / m; p, q = ((x + s * h, v0), (x + s * h, v1))[::s]
                for z, dz in [(foot, lo - foot)] + [(lo + r * e, e) for r in range(m)] + [(top - .13, .13)]: b.quad((*p, z), (*q, z), (*q, z + dz), (*p, z + dz), RED, uv=np.array([(0, 0), (d, 0), (d, dz), (0, dz)]) + at, tint=RT, lod=FINE)
            b.quad((x - h, v0, top), (x + h, v0, top), (x + h, v1, top), (x - h, v1, top), RED, uv=np.array([(0, 0), (0, thick), (d, thick), (d, 0)]) + at, tint=RT, lod=FINE)
    b.quad((x - h, y0, foot), (x + h, y0, foot), (x + h, y0, top), (x - h, y0, top), RED, tint=RT, lod=FINE)
    for s in (1, -1): p, q = ((x + s * (h + .002), y0), (x + s * (h + .002), y1))[::s]; b.quad((*p, top - .137), (*q, top - .137), (*q, top - .122), (*p, top - .122), "cast_stone", tint=60, lod=FINE)


def maple_bed(b):
    """What holds the earth beside the stairs: the wall between the upper bed and the maple, the low wall in front of the maple."""
    red_wall(b, 51.15, -21.5, -8.93, 15.62, 11.2, (2.4, 4.8, 7.2, 9.6), (12.0, 15.2))
    for s in (2.4, 4.8, 7.2, 9.6): b.quad((51.363, -8.93 - s - .005, 11.6), (51.363, -8.93 - s + .005, 11.6), (51.363, -8.93 - s + .005, 15.49), (51.363, -8.93 - s - .005, 15.49), "cast_stone", tint=60, lod=FINE)
    with b.at(tint=60): b.garden_wall([(59.72, -12.15), (59.72, -14.6), (59.45, -15.1), (58.9, -15.35), (56.5, -15.45), (54.0, -15.4), (51.36, -15.35)], [11.88, 11.88, 11.88, 11.92, 12.10, 12.35, 12.75], "granite", thick=.30, coping=.10, over=.02, base=10.7)
    # the door the lower path leads up to: photographs do not show it, the lidar shows the path going in under the upper bed
    with b.at(51.36, -16.95, 0, rot=90) as c:
        c.box(-1.05, 1.05, -.02, .05, 12.2, 14.62, "metal_panel_dark", skip="BD", tint=60, bevel=0, lod=MID); c.box(-.98, -.02, -.045, -.02, 12.24, 14.52, "metal_taupe", skip="B", tint=60, bevel=0, lod=FINE); c.box(.02, .98, -.045, -.02, 12.24, 14.52, "metal_taupe", skip="B", tint=60, bevel=0, lod=FINE); c.pipe([(.09, -.045, 13.25), (.09, -.10, 13.25), (.09, -.10, 13.55), (.09, -.045, 13.55)], .011, "aluminium", n=(5, 0, 0), lod=FINE)


# ---------------------------------------------------------------------------------------------- the passage
def passage(b):
    # kerbs of blue-grey granite round the two tree pits in front of 1462 (1462clifton/006, 007, 010)
    y0, y1 = -4.97, -2.88
    for x0, x1 in ((73.08, 79.67), (81.68, 88.27)):
        with b.at(tint=105): b.garden_wall([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 11.46, "granite", thick=.16, coping=.05, over=0, base=10.8, closed=True)
    # trench drain across the passage, a dark slot flush with the bricks: 2 cm over the ground that is ordered there (11.31 to 11.33), so that nothing swallows it
    a, c = np.array([93.30, -12.75]), np.array([93.62, -5.45]); d = unit(c - a); o = right(d) * .055; z0, z1 = 11.330, 11.350; b.quad((*(a + o), z0), (*(c + o), z1), (*(c - o), z1), (*(a - o), z0), "paint_umber", lod=MID)
    for s in (1, -1): p, q, h0, h1 = (a, c, z0, z1) if s > 0 else (c, a, z1, z0); b.quad((*(p + o * s), 11.2), (*(q + o * s), 11.2), (*(q + o * s), h1), (*(p + o * s), h0), "paint_umber", lod=FINE)
    # head of the bridge: the way climbs between two stone kerbs with black railings, the passage goes on below on both sides
    up = lambda x: float(np.interp(x, [93.75, 96, 98, 100, 103, 106, 108, 109.4], [11.32, 11.45, 11.59, 11.71, 11.87, 12.05, 12.17, 12.28]))
    east = [(93.45, -5.35), (95.1, -5.18), (97.0, -5.08), (98.5, -5.10), (100.0, -5.20), (100.9, -5.42), (102.0, -5.90), (103.0, -6.42), (104.2, -6.88), (105.9, -7.68), (108.4, -8.95), (110.75, -10.15)]
    west = [(93.8, -12.60), (95.7, -12.12), (97.0, -11.95), (98.45, -11.82), (100.0, -11.78), (101.45, -11.85), (103.0, -12.00), (104.5, -12.30), (105.6, -12.72), (106.45, -13.02)]
    for q in (east, west):
        q = np.array(q); zt = [up(x) + .15 for x in q[:, 0]]; L = float(np.linalg.norm(np.diff(q, axis=0), axis=1).sum())
        with b.at(tint=150): b.garden_wall(q, zt, "granite", thick=.26, coping=.08, over=0, base=10.5)
        b.handrail(np.c_[q, zt], h=.70, r=.026, rails=2, posts=list(np.linspace(.12, L - .05, int(round(L / 1.27)) + 1)), mat="paint_black", flange=False)
        for i in range(len(q) - 1): b.collide_quad((*q[i], zt[i]), (*q[i + 1], zt[i + 1]), (*q[i + 1], zt[i + 1] + .72), (*q[i], zt[i] + .72)); b.collide_quad((*q[i + 1], zt[i + 1]), (*q[i], zt[i]), (*q[i], zt[i] + .72), (*q[i + 1], zt[i + 1] + .72))
    # west parapet of the bridge: its beige panels begin 2.6 m before the end of the deck (1462clifton/006)
    with b.at(tint=150): b.garden_wall([(106.44, -12.92), (108.62, -14.05)], [13.14, 13.29], "stucco_tan", thick=.39, coping=.10, over=0, base=10.4)
    # bed of the tall tree beside it: a kerb toward the passage, at the back a low wall of concrete with a drop behind it (006, 007, lidar)
    with b.at(tint=95): b.garden_wall([(100.2, -12.05), (99.6, -12.75), (98.6, -13.95), (97.3, -14.85), (96.9, -15.7), (96.9, -16.7), (97.5, -17.7), (98.7, -18.6), (100.2, -19.15), (102.5, -19.5), (105.2, -19.75)], 11.47, "granite", thick=.18, coping=.05, over=0, base=10.6)
    with b.at(tint=100): b.garden_wall([(106.52, -13.45), (104.9, -21.5)], 11.92, BODY, thick=.30, coping=.10, over=.02, base=10.2)


def pole(b, x, y, foot=16.1, lamp=True):
    """Lamp of the west side: a plain grey pole on a square block over a rough mass of concrete, on a black neck a clear ribbed cylinder under a flat lid (1462clifton/008 and 009, rsph2/008 and 009).
    The two rings hold a banner that hangs toward the walk; the banner and its rods come from the game (props_wanted.json)."""
    top = 19.18 if lamp else 18.95
    with b.at(x, y, 0, rot=5) as c:
        with c.at(lod=MID) as d: d.box(-.16, .16, -.16, .16, foot - .10, foot, "concrete_smooth", skip="D", tint=108, bevel=.01)
        P = [np.array([(-r, -r * .9, z), (r, -r, z), (r * .92, r, z), (-r * .95, r * .96, z)]) for r, z in ((.42, foot - 1.3), (.42, foot - .32), (.34, foot - .15), (.24, foot - .098))]
        for lo, hi in zip(P[:-1], P[1:]):
            for i in range(4): j = (i + 1) % 4; c.quad(lo[i], lo[j], hi[j], hi[i], "concrete_smooth", tint=84, lod=FINE)
        c.quad(*P[-1], "concrete_smooth", tint=84, lod=FINE)
        c.revolve(Profile(.057, foot - .01).to(.053, top), "aluminium", n=(12, 6, 3), caps=False, tint=110); c.collide_box(-.10, .10, -.10, .10, foot - 1.2, 18.5)
        for z in (17.49, 18.99 if lamp else 18.85): c.revolve(Profile(.0575, z - .035).to(.064, z - .035).to(.064, z + .035).to(.0575, z + .035), "aluminium", n=(12, 0, 0), caps=False)
        if not lamp: c.revolve(Profile(.053, top).to(0, top + .02), "aluminium", n=(12, 6, 3), caps=False, tint=110); return
        c.revolve(Profile(.045, 19.18).to(.045, 19.42).to(.07, 19.45), "paint_black", n=(12, 6, 0), caps=False); c.revolve(Profile(.07, 19.45).to(.19, 19.46).to(.20, 19.50).to(.20, 19.88).to(.19, 19.91), "lamp_glow", n=(18, 9, 4), caps=False)
        for k in range(18): a = np.radians(k * 20 + 10); u, v = .200 * np.cos(a), .200 * np.sin(a); c.box(u - .004, u + .004, v - .004, v + .004, 19.49, 19.89, "aluminium", skip="TD", bevel=0, lod=FINE)
        c.revolve(Profile(.205, 19.885).to(.205, 19.915).to(.06, 19.94).to(0, 19.942), "aluminium", n=(18, 9, 4), tint=70); c.mark("light", 0, 0, 19.7, light="globe")


def build():
    b = Building("south-walk", "Walk at the Rollins School of Public Health", osm=["way/775044182", "lidar/5453"], origin=(122.0, 649.29), angle=-61.2, floors=(15.2,)); b.services = None; b.thrift = "far"
    # way/775044182: the hall below the walk (layer -1), of which only these skylights show; lidar/5453: trees and the stairs, taken for a house. Both are in tools/ground/edits.py UNDERGROUND, so that the ground never takes
    # the seat walls round the bed for the walls of a house, and tools/vegetation/maps.py no longer fills the two outlines as houses without a model.
    seat_walls(b)
    for x, y, zh, foot in ((-5.45, -5.72, 16.38, 15.0), (6.90, -5.97, 16.42, 15.0), (18.90, -5.77, 16.47, 15.0)): wedge(b, x, y, zh, foot)
    b.box(12.9, 15.0, -2.2, -1.1, 15.2, 15.74, "concrete_smooth", skip="D", tint=170, collide=True, lod=MID); b.paving.append([np.round(b.campus(p), 2).tolist() for p in ((12.95, -2.15), (14.95, -2.15), (14.95, -1.15), (12.95, -1.15))])       # low pad in the lawn (aerial)
    north_foot(b); maple_bed(b); passage(b)
    for x, y, foot, on in POLES: pole(b, x, y, foot, on)
    b.foot_ok(12, "walls, lamps and railings beside public walks: reached on foot from every side"); b.foot_ok(8, "no house: the walls stand directly in paving, lawn and beds")
    b.note("South walk of the Rollins School: the walls, their section and joints, the skylights, the kerbs and the railings are measured; guesses are the door under the upper bed, the wall in front of the maple, the lamp poles after 2019 and the south part of the east wall's joints.")
    return b.save(budget=(12000, 3000, 700), check="--check" in sys.argv)


POLES = [(25.80, -13.68, 16.1, True), (12.19, -14.83, 16.1, True), (-1.05, -15.94, 16.1, True), (-14.64, -17.09, 15.5, False), (-27.60, -18.18, 16.1, True), (-40.24, -19.24, 16.3, True)]       # crossed lines of sight of 1462clifton/008 and 009: a row 13.4 m apart, heads at 19.94; the fourth had lost its lamp


if __name__ == "__main__": build()
