"""Former children's hospital, west block: brown brick wings of six storeys round open courts, cream cornice in two steps, steep rims of rose metal above it, low roofs at the
foot. It looks to Clifton Road; the visitors' deck beside it is `g-51313248-deck`, the block of 2007 `egleston-south`. Closed since September 2024: no name, no sign on it.

Frame: origin (340, 345), x to the east, y to the north (1.6 degrees), z height minus 280 m. The west wing has a frame of its own, B(x, y): x along the wing to the south-east.
MEASURED: every wall line, parapet, rim, inner roof and low roof from the lidar of 2018 (+-.1 m); windows, cornice and gables of the north, east and west sides from two calibrated
aerials of June 2024 and the orthophoto of 2025, which leans to the east and shows the sides that look west (+-.3 m). GUESSED: windows of the sides that look south, everything below 19 m, all doors (the hospital's own map of 2003
puts the entrance at the north end of the west wing and the emergency entrance at the north projection)."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.mesh import prism_mesh
from centre_hospital import level, pad, rect, run
from centre_clinic_b import rim
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

BRICK, BT, CREAM, ROSE, RT, DARK, GRAV, GT = "brick_brown", 255, "stucco_cream", "roof_metal_red", 255, "bronze_dark", "roof_gravel", 25
TOP, WALK, CURB, HEAD = 40.15, 39.07, 40.95, 43.3                  # parapet, gutter walk and wells behind it, cream curb of the rose slopes, their head and the high flat roofs
ROWS = (34.25, 30.45, 26.6, 22.9, 18.8)                            # sills, storeys of 3.85 m
AB = np.radians(-59.5); A0 = np.radians(1.6)


def B(x, y):
    """Point of the west wing's own frame."""
    p = np.array([327.8 + x * np.cos(AB) - y * np.sin(AB) - 340, 391.2 + x * np.sin(AB) + y * np.cos(AB) - 345]); return float(p[0] * np.cos(A0) + p[1] * np.sin(A0)), float(-p[0] * np.sin(A0) + p[1] * np.cos(A0))


RING = [(6.9, 4.39), (25.36, 4.39), (25.36, 24.9), (35.52, 24.9), (35.52, 11.2), (39.7, 11.2), (39.7, 4.69), (68.6, 4.69), (68.6, 8.99), (50.8, 8.99), (50.8, 12.4), (48.73, 12.4),
        (48.73, 32.91), (70.6, 32.91), (70.6, 37.0), (73.0, 37.0), (73.0, 43.6), (70.6, 43.6), (70.6, 49.96), (56.4, 49.96), (48.31, 57.6), (48.31, 67.62), (45.8, 67.62), (45.8, 70.62),
        (38.4, 70.62), (38.4, 67.62), (31.84, 67.62), (31.84, 55.4), (27.65, 55.4), (27.65, 34.8), B(26.9, 24.55), B(6.2, 24.55), B(6.2, 25.4), B(-.9, 25.4), B(-.9, 27.06), B(-11.4, 27.06),
        B(-11.4, 23.1), B(-15, 23.1), B(-15, 21.1), B(-17.3, 21.1), B(-17.3, 17.8), B(-17.9, 17.8), B(-17.9, 10.1), B(-17.3, 10.1), B(-17.3, 7.0), B(-14.8, 7.0), B(-14.8, 5.1), B(-11.3, 5.1),
        B(-11.3, .15), B(0, .15), B(0, 2.08), B(20.95, 2.08), (1.04, 16.5), (3.6, 16.5), (3.6, 10.0), (6.9, 9.0)]
CORE = [(6.9, 4.39), (25.36, 4.39), (25.36, 24.9), (35.52, 24.9), (35.52, 8.99), (48.73, 8.99), (48.73, 32.91), (70.6, 32.91), (70.6, 49.96), (56.4, 49.96), (48.31, 57.6), (48.31, 67.62),
        (31.84, 67.62), (31.84, 55.4), (27.65, 55.4), (27.65, 34.8), B(26.9, 24.55), B(-11.4, 24.55), B(-17.3, 19.5), B(-17.3, 7.5), B(-11.3, 2.08), B(20.95, 2.08), (1.04, 14.0), (6.9, 14.0)]
SINGLE = Window(1.0, 1.9, Sash(1, 1, 1, stile=.05, rail=.05), depth=.13, frame=.06, mat=DARK, sill=dict(h=.12, out=.05, ext=.06, mat="cast_stone"), use="bedroom")
WIDE = Window(2.9, 2.1, Fixed(3, 1, .05), depth=.13, frame=.06, mat=DARK, sill=dict(h=.12, out=.05, ext=.06, mat="cast_stone"), use="hall")
LOW = Window(1.0, 1.35, Sash(1, 1, 1, stile=.05, rail=.05), depth=.13, frame=.06, mat=DARK, sill=dict(h=.12, out=.05, ext=.06, mat="cast_stone"), use="office")


def wings(b):
    w = run(b, RING, TOP, mat=BRICK, tint=BT, name="wings", shadow=False); b.shadow(*prism_mesh(np.array(CORE), 12, TOP)); STREET = range(30, 54)
    for i in STREET: w[i].zone(-9, 22.72, "cast_stone", tint=134)      # pale base only round the west wing; the other walls are brick down to the ground in both aerials
    two = lambda f, us, rows, d=.875: [f.grid(SINGLE, rows, [u + s * d for u in us for s in (-1, 1)], rooms=1)]
    A, S = ROWS, ROWS[:3]; U = ROWS[:2]
    two(w[0], (3.1, 9.2, 15.3), S); two(w[1], (4.4, 10.6, 16.6), U); two(w[2], (5.08,), U); two(w[3], (2.55,), U, 1.05); w[3].grid(SINGLE, U, [9.05]); two(w[6], (4.0, 11.3, 18.6), S); two(w[8], (4.6, 12.0), S)
    two(w[11], (4.0, 10.3, 16.4), S); two(w[12], (4.0, 11.0, 18.0), S); w[13].grid(SINGLE, A[:3], [2.0]);
    w[18].grid(SINGLE, A[:4], [2.0, 7.3, 9.25], rooms=1); w[19].grid(SINGLE, A[:4], [2.3, 6.5, 9.75]); two(w[20], (2.5,), A[:4], 1.0); w[20].grid(SINGLE, A[:4], [8.8]); w[18].row(LOW, 19.32, [7.3, 9.25]); w[19].row(LOW, 19.32, [2.3, 6.5, 9.75]); w[20].row(LOW, 19.32, [1.5, 3.5, 8.8]); w[25].grid(SINGLE, A, [3.3]); two(w[26], (7.1,), A, .9); two(w[28], (7.0,), S, .9); two(w[28], (14.15,), S)
    two(w[30], (5.3,), S); two(w[30], (11.4, 18.85), A, .85); w[34].grid(WIDE, A, [1.55, 5.25, 8.95]); w[36].grid(SINGLE, A, [2.6]); w[48].grid(WIDE, A, [2.1, 5.6, 9.3]); two(w[50], (7.1, 14.4), A)
    for f, us in ((w[34], (1.55, 5.25, 8.95)), (w[48], (2.1, 5.6, 9.3)), (w[50], (6.2, 8.0, 13.5, 15.3)), (w[26], (6.2, 8.0)), (w[36], (2.6,)), (w[41], (1.8, 5.9))): f.row(LOW, 15.75, us)
    # centre of the west front: two bands of glass per storey, spandrels between them, a pale fin
    f = w[51]
    for u in (2.45, 8.8):
        [f.put(Curtain(4.4, 2.1, 3, 1, mat=DARK, glass="glass_window", cap=(.06, .05), hcap=(.06, .05), depth=.16, use="lobby"), u, z) for z in S + (22.85,)]
        for z0, z1 in ((25.0, 26.55), (28.75, 30.4), (32.6, 34.2)): f.put(Panel(4.4, z1 - z0, "paint_bluegrey", .05), u, z0)
    with f.on(5.7, 23.2) as p: p.box(-.35, .35, -.75, .02, 0, 17.6, CREAM, skip="B", lod=ALL)
    for x in (12.75, 17.7):                                        # ducts on the court side; hoods() leads them over the parapet
        with w[30].on(26.9 - x, 23.0) as p: p.box(-.55, .55, -.66, .02, 0, 17.3, "stucco_tan", skip="BD", tint=60, lod=ALL)
    # cornice in two steps, belt over the base
    w.band(36.45, Profile(0, 0).to(.12, .04).to(.22, .16).to(.22, 1.2).to(.30, 1.28).to(.30, 1.45).to(0, 1.47), CREAM, lod=FINE); w.band(37.92, P.band(.18, .05), "paint_umber", lod=FINE)
    w.band(38.1, Profile(0, 0).to(.30, .03).to(.42, .20).to(.42, 1.35).to(.55, 1.5).to(.62, 1.75).to(.62, 2.05).to(0, 2.05), CREAM, lod=FINE); w.band(22.46, P.belt(.3, .10), "cast_stone", tint=140, lod=MID, sides=STREET)
    w.band(36.45, Profile(0, 0).to(.22, .16).to(.30, 1.45).to(0, 1.47), CREAM, lod=(1,)); w.band(38.1, Profile(0, 0).to(.42, .20).to(.62, 2.05).to(0, 2.05), CREAM, lod=(1,)); w.band(36.45, Profile(0, 0).to(.62, 3.68).to(0, 3.7), CREAM, lod=FAR)
    for i, u, a, h0, h in ((34, 4.85, 4.0, .8, 2.95), (48, 5.65, 4.0, .8, 2.95), (41, 4.1, 2.3, 1.35, 3.2), (23, 3.8, 3.8, 1.05, 3.0), (15, 3.0, 3.5, 1.15, 2.9)): pediment(b, w[i], u, a, h0, h)
    return w


def mitre(ring, d):
    """Ring moved inward by d with the same number of corners, also where the kit's offset would drop some."""
    p = np.array(ring, float); e = np.roll(p, -1, 0) - p; e /= np.hypot(*e.T)[:, None]; n = np.c_[-e[:, 1], e[:, 0]]; m = n + np.roll(n, 1, 0); return p + m * (d / (m * n).sum(1))[:, None]


def sheet(b, area, z, mat, tint, lod):
    """Flat areas of any outline, with holes, at one height."""
    for g in getattr(area, "geoms", [area]):
        if g.area > .3: level(b, np.array(g.exterior.coords)[:-1], z, mat, tint=tint, lod=lod, holes=[[(*p, z) for p in np.array(h.coords)[:-1]] for h in g.interiors])


def pediment(b, f, u, a, h0, h, r=.55):
    """Cream gable over the cornice: the parapet stands h0 higher along the whole front, the gable a to each side of u reaches h; a small round dark opening."""
    with f.on(u, TOP) as p:
        e = [(-u, -.02), (f.L - u, -.02), (f.L - u, h0), (min(a, f.L - u), h0), (0, h), (-min(a, u), h0), (-u, h0)]
        e = [q for k, q in enumerate(e) if k == 0 or np.hypot(*np.subtract(q, e[k - 1])) > .01]; p.plate(e, .5, CREAM, lod=MID); p.poly([(x, -.3, z) for x, z in e], CREAM, lod=FAR); p.poly([(x, .02, z) for x, z in e][::-1], CREAM)
        for x, s in ((-u, 1), (f.L - u, -1)): k = [(x, -.5, 0), (x, .02, 0), (x, .02, h0), (x, -.5, h0)]; p.quad(*(k[::-1] if s > 0 else k), CREAM, lod=(1,))
        for x0, x1 in ((-u, -a), (a, f.L - u)):
            if x1 - x0 > .03: p.quad((x0, -.5, h0), (x1, -.5, h0), (x1, .02, h0), (x0, .02, h0), CREAM, lod=(1,))
        t = np.linspace(0, 2 * np.pi, 13)[:-1]
        p.plate([(r * np.cos(x), r * np.sin(x) + .42) for x in t], .66, "paint_umber", lod=MID); p.plate([(r * .74 * np.cos(x), r * .74 * np.sin(x) + .42) for x in t], .70, "glass_dark", lod=FINE)
        for s in (-1, 1):
            q = [(s * a, -.72, h0 - .16), (0, -.72, h - .14), (0, -.72, h + .12), (s * a, -.72, h0 + .1)]; k = [(x, .1, z) for x, _, z in q]; p.poly(q if s < 0 else q[::-1], CREAM, lod=MID)
            p.quad(*([q[3], q[2], k[2], k[3]] if s < 0 else [q[2], q[3], k[3], k[2]]), CREAM, lod=MID); p.quad(*([k[0], k[1], q[1], q[0]] if s < 0 else [k[1], k[0], q[0], q[1]]), CREAM, lod=FINE)


def shift(path, d):
    """Open line moved to its right-hand side by d, corners kept; that is outward for a line that runs counter-clockwise."""
    p = np.array(path, float); e = p[1:] - p[:-1]; e /= np.hypot(*e.T)[:, None]; n = np.c_[e[:, 1], -e[:, 0]]; m = [n[0], *[(n[k - 1] + n[k]) / (1 + n[k - 1] @ n[k]) for k in range(1, len(n))], n[-1]]; return p + d * np.array(m)


# Rose slopes: line of the curb and line of the head, corner by corner, counter-clockwise, open at both ends (lidar of 2018, +-.15 m)
SLOPES = [([(23.7, 26.6), (36.7, 26.6), (36.7, 12.1), (47.5, 12.1), (47.5, 34.0), (49.7, 36.2), (59.7, 36.2), (59.7, 34.9), (68.2, 34.9), (68.2, 48.7), (60.3, 48.7), (60.3, 47.0), (49.9, 47.0), (47.0, 49.9), (47.0, 65.9), (33.6, 65.9), (33.6, 53.8), (29.3, 53.8),
            (29.3, 31.9), (23.7, 31.9)],
           [(23.7, 29.7), (39.6, 29.7), (39.6, 15.0), (44.8, 15.0), (44.8, 35.3), (48.5, 39.0), (62.5, 39.0), (62.5, 37.6), (65.4, 37.6), (65.4, 46.0), (62.6, 46.0), (62.6, 44.1), (48.6, 44.1), (43.5, 49.3), (43.5, 63.2), (36.6, 63.2), (36.6, 51.2), (32.3, 51.2),
            (32.3, 29.7), (23.7, 29.7)]),                          # centre, south-east and north-east wings
          ([(5.3, 16.9), (5.3, 12.0), (8.0, 12.0), (8.0, 5.6), (24.2, 5.6), (24.2, 16.9)], [(8.5, 16.9), (8.5, 15.1), (11.2, 15.1), (11.2, 8.9), (21.2, 8.9), (21.2, 16.9)]),      # south-west wing
          ([B(26.2, 22.15), B(-11.9, 22.15), B(-11.9, 5.35), B(22.28, 5.35)], [B(26.2, 19.5), B(-10.5, 19.5), B(-10.5, 8.5), B(24.02, 8.5)])]                                # west wing; its south side runs against the penthouse
HOUSE = rect(3.8, 20.3, 17.0, 29.6)                                # penthouse with the rose tent roof
LINK = [(20.3, 28.5), (23.7, 28.5), (23.7, 31.9), (22.6, 33.4), B(26.2, 22.15), B(26.2, 19.5), (20.3, 30.4)]


def slopes(b):
    for E, H in SLOPES:
        o = shift(E, .3)
        for i in range(len(E) - 1):
            b.quad((*o[i], WALK), (*o[i + 1], WALK), (*o[i + 1], CURB), (*o[i], CURB), CREAM); b.quad((*o[i], CURB), (*o[i + 1], CURB), (*E[i + 1], CURB), (*E[i], CURB), CREAM, lod=MID)
            b.quad((*E[i], CURB), (*E[i + 1], CURB), (*H[i + 1], HEAD), (*H[i], HEAD), ROSE, tint=RT)
    E, H = SLOPES[0]; end = [(23.7, 26.3, WALK), (23.7, 26.3, CURB), (*E[0], CURB), (*H[0], HEAD), (*E[-1], CURB), (23.7, 32.2, CURB), (23.7, 32.2, WALK)]; b.poly(end, CREAM, lod=MID)
    E, H = SLOPES[1]; b.poly([(24.5, 16.9, WALK), (H[-1][0], 16.9, WALK), (*H[-1], HEAD), (*E[-1], CURB), (24.5, 16.9, CURB)], CREAM, lod=MID)
    E, H = SLOPES[2]; b.poly([(*B(26.2, 22.45), 41.9), (*B(26.2, 22.45), 41.9), (*E[0], 41.9), (*H[0], 41.9), (*H[0], HEAD)][1:], CREAM, lod=MID)


def gable(b, o, d, half, zr, zf, back, foot):
    """Rose roof behind a gable front: ridge from the front point o inward along d as far as `back`, eaves `half` to both sides at height zf as far as `foot`; cream sides under the eaves."""
    o, d = np.array(o, float), np.array(d, float); d /= np.hypot(*d); n = np.array([-d[1], d[0]]); q = lambda l, s, z: (*(o + d * l + n * s), z)
    for s in (-1, 1):
        e = [q(.45, s * half, zf), q(.45, 0, zr), q(back, 0, zr), q(foot, s * half, zf)]; b.poly(e if s > 0 else e[::-1], ROSE, tint=RT)
        if zf > CURB - .2: e = [q(.45, s * half, WALK), q(foot, s * half, WALK), q(foot, s * half, zf), q(.45, s * half, zf)]; b.poly(e if s < 0 else e[::-1], CREAM, lod=MID)


def attic(b, path, z):
    """Corner roofs that lie higher than the gutter walk: a low cream wall on the parapet along the path, a flat roof behind it. Where the wall does not stand on the wall of the house but crosses the walk, it goes
    down to the floor there."""
    p = np.array(path, float); near = Polygon(RING).exterior.buffer(.05, cap_style=2)
    for i in range(len(p)):
        s = LineString([p[i], p[(i + 1) % len(p)]]); d = p[(i + 1) % len(p)] - p[i]
        for g, lo in ((s.intersection(near), TOP), (s.difference(near), WALK)):
            for e in getattr(g, "geoms", [g]):
                if e.geom_type != "LineString" or e.length < .06: continue
                a, c = np.array(e.coords)[[0, -1]]; a, c = (a, c) if (c - a) @ d > 0 else (c, a); b.quad((*a, lo), (*c, lo), (*c, z + .15), (*a, z + .15), CREAM, lod=ALL if i < len(p) - 1 else MID)
    rim(b, [*path, path[0]], z + .15, z, .3, CREAM); level(b, path, z, GRAV, tint=GT)


def roofs(b):
    """Gutter walk behind the parapet, cream curb, steep rose slopes, flat roofs inside them: deep wells with the plant, two of them high."""
    q = np.array(RING); i = mitre(q, .35); n = len(q); full = Polygon(RING).buffer(0)
    for a in range(n): c = (a + 1) % n; b.quad((*q[a], TOP), (*q[c], TOP), (*i[c], TOP), (*i[a], TOP), CREAM, lod=MID); b.quad((*i[c], WALK), (*i[a], WALK), (*i[a], TOP), (*i[c], TOP), CREAM, lod=MID)
    slopes(b); under = unary_union([Polygon([*shift(E, .3), *H[::-1]]).buffer(0) for E, H in SLOPES])
    end = Polygon([B(-11.6, 21.1), B(-17.3, 21.1), B(-17.3, 17.8), B(-17.9, 17.8), B(-17.9, 10.1), B(-17.3, 10.1), B(-17.3, 7.0), B(-11.6, 7.0)]); east = Polygon([(68.5, 32.91), (70.6, 32.91), (70.6, 37.0), (73.0, 37.0), (73.0, 43.6), (70.6, 43.6), (70.6, 44.4), (68.5, 44.4)])
    west = Polygon([B(-10.5, 8.5), B(8.2, 8.5), B(8.2, 19.5), B(-10.5, 19.5)]); slot = Polygon(rect(63.2, 65.3, 38.3, 45.8))
    high = unary_union([west, Polygon([(49.5, 39.0), (62.5, 39.0), (62.5, 37.6), (65.4, 37.6), (65.4, 46.0), (62.6, 46.0), (62.6, 44.1), (49.5, 44.1)]).difference(slot)])
    inside = [Polygon(SLOPES[0][1][1:19]), Polygon([B(-10.5, 8.5), B(24.02, 8.5), (20.3, 29.6), (20.3, 30.4), B(26.2, 19.5), B(-10.5, 19.5)])]                          # what the slopes stand round
    walk = full.buffer(-.34).difference(unary_union([under, end, east, Polygon(HOUSE), Polygon(LINK).buffer(0), *inside]).buffer(.02)); sheet(b, walk, WALK, GRAV, 118, MID); sheet(b, full, TOP - .05, GRAV, 104, FAR)
    sheet(b, west, HEAD, "roof_gravel_dark", 120, ALL); sheet(b, high.difference(west.buffer(.1)), HEAD, "roof_gravel_dark", 110, ALL)
    solid = unary_union([Polygon(HOUSE), Polygon(LINK)])
    for g in inside:
        wells = g.difference(high.buffer(.01)).difference(Polygon(LINK).buffer(.01)); sheet(b, wells, WALK, GRAV, GT, MID)
        for w in getattr(wells, "geoms", [wells]):                 # faces of the slopes and of the high roofs toward the wells
            r = np.array(w.exterior.simplify(.03).coords)[:-1]; r = r if Polygon(r).exterior.is_ccw else r[::-1]
            for a in range(len(r)):
                c = (a + 1) % len(r)
                if solid.distance(Point(*(r[a] + r[c]) / 2)) > .06: b.quad((*r[c], WALK), (*r[a], WALK), (*r[a], HEAD), (*r[c], HEAD), "stucco_tan", lod=MID)
    # south-west wing: well with the plant, open to the wall of the penthouse
    level(b, rect(11.2, 21.2, 8.9, 17.0), WALK, GRAV, tint=GT, lod=MID)
    for a, c in (((11.2, 15.1), (11.2, 8.9)), ((11.2, 8.9), (21.2, 8.9)), ((21.2, 8.9), (21.2, 16.9)), ((8.5, 16.9), (8.5, 15.1)), ((8.5, 15.1), (11.2, 15.1))): b.quad((*c, WALK), (*a, WALK), (*a, HEAD), (*c, HEAD), "stucco_tan", lod=MID)
    # roofs behind the gables, corner roofs on both ends
    e = B(1, 0); o = B(0, 0); dx = np.subtract(e, o); dy = np.array([-dx[1], dx[0]])
    gable(b, B(-5.65, 27.06), -dy, 3.75, 42.85, CURB, 7.0, 4.86); gable(b, B(-5.65, .15), dy, 3.75, 42.85, CURB, 7.75, 5.2); gable(b, B(-17.9, 13.7), dx, 1.9, 42.85, 41.4, 7.13, 6.27)
    gable(b, (42.0, 70.62), (0, -1), 3.75, 42.9, 41.2, 6.96, 5.0); gable(b, (73.0, 40.0), (-1, 0), 3.35, 42.75, 41.32, 6.9, 5.2)
    attic(b, np.array(end.exterior.coords)[:-1], 41.35); attic(b, [(68.5, 32.91), (70.6, 32.91), (70.6, 37.0), (73.0, 37.0), (73.0, 43.6), (70.6, 43.6), (70.6, 44.4), (68.5, 44.4)], 41.3)
    # penthouse: cream walls with a parapet, a gutter behind it, the rose tent with a dark louvred gablet near its point
    h = run(b, HOUSE, 44.45, WALK, mat=CREAM, name="penthouse", shadow=False, collide=False); rim(b, [*HOUSE, HOUSE[0]], 44.45, 43.38, .4, CREAM); level(b, rect(4.2, 19.9, 17.4, 29.2), 43.38, GRAV, tint=GT, lod=MID); h.band(43.7, P.belt(.75, .12), CREAM, lod=MID)
    x0, x1, y0, y1, z, t = 5.1, 18.7, 17.9, 28.4, 44.5, (11.9, 23.1, 47.7); r = rect(x0, x1, y0, y1)
    for a in range(4): c = (a + 1) % 4; b.quad((*r[a], 43.38), (*r[c], 43.38), (*r[c], z), (*r[a], z), "stucco_tan", tint=0, lod=MID); b.poly([(*r[a], z), (*r[c], z), t], ROSE, tint=RT)
    g = lambda x, dy_: (x, 23.1 + dy_, t[2] - (t[2] - z) * (x - t[0]) / (x1 - t[0]) + .03); q = [g(12.5, -.35), g(14.6, -1.15), g(14.6, 1.15), g(12.5, .35)]; b.poly(q, "paint_umber", lod=MID); b.bar([*q, q[0]], .1, .12, "bronze_dark", lod=FINE)      # dark in all three aerials, from the west and from the north-east: it lies in the slope
    b.box(4.9, 20.3, 16.1, 17.0, WALK, 41.7, CREAM, skip="DB", lod=MID)          # ledge along its south wall
    for k, u in ((0, 5.0), (0, 11.5), (1, 4.0), (1, 8.4)): h[k].put(Panel(2.4, 1.4, "louver", .06), u, 41.9 if k == 0 else 40.4)
    p = np.array(LINK); level(b, p, 42.0, "roof_membrane", tint=120)
    for a in range(len(p)): c = (a + 1) % len(p); b.quad((*p[a], WALK), (*p[c], WALK), (*p[c], 42.0), (*p[a], 42.0), CREAM, lod=MID)
    # strip along the court side of the south-west wing, a step higher than the walk
    b.box(23.9, 25.05, 17.0, 26.2, WALK, 39.72, GRAV, skip="D", tint=118, lod=MID); b.box(23.65, 23.9, 17.05, 26.15, WALK, 40.0, CREAM, skip="D", lod=MID)
    # stair head on the south end of the south-east wing: cream walls, a rose gable roof between two gable fronts
    x0, x1, y0, y1 = 42.7, 51.0, 8.75, 13.0; k = run(b, rect(x0, x1, y0, y1), 42.4, WALK, mat=CREAM, name="stair head", shadow=False, collide=False); rim(b, [*rect(x0, x1, y0, y1), (x0, y0)], 42.4, 42.1, .35, CREAM); level(b, rect(x0 + .35, x1 - .35, y0 + .35, y1 - .35), 42.1, GRAV, tint=GT, lod=MID)
    for f, u in ((k[0], 4.3), (k[2], 4.0)):
        with f.on(u, 42.4) as p:
            p.poly([(-3.4, 0, 0), (3.4, 0, 0), (0, 0, 1.95)], CREAM); p.poly([(0, .4, 1.95), (3.4, .4, 0), (-3.4, .4, 0)], CREAM); p.quad((3.4, 0, 0), (3.4, .4, 0), (0, .4, 1.95), (0, 0, 1.95), CREAM, lod=MID); p.quad((-3.4, .4, 0), (-3.4, 0, 0), (0, 0, 1.95), (0, .4, 1.95), CREAM, lod=MID)
    for s in (-1, 1): e = [(47.0 + s * 3.1, y0 + .4, 42.12), (47.0, y0 + .4, 43.95), (47.0, y1 - .4, 43.95), (47.0 + s * 3.1, y1 - .4, 42.12)]; b.poly(e if s < 0 else e[::-1], ROSE, tint=RT)
    # lift shaft in the well of the west wing: outline and heights from the lidar (0.2 m); a joint across its roof in the aerial
    s = [B(13.2, 13.0), B(17.5, 13.0), B(17.5, 18.9), B(13.2, 18.9)]; w = run(b, s, 42.85, WALK, mat="concrete_white", tint=96, name="lift", shadow=False, collide=False); rim(b, [*s, s[0]], 42.85, 42.68, .22, "concrete_white", tint=110); level(b, s, 42.68, "roof_membrane", tint=110)
    q = np.array([B(13.42, 14.7), B(17.28, 14.7), B(17.28, 14.95), B(13.42, 14.95)]); level(b, q, 42.74, "concrete_white", tint=110, lod=MID)
    for x, y0, y1 in ((8.05, 8.5, 19.5),):                         # pale kerb along the edge of the high roof
        p = np.array([B(x - .3, y0), B(x + .15, y0), B(x + .15, y1), B(x - .3, y1)]); level(b, p, HEAD + .14, CREAM, lod=MID); [b.quad((*p[a], HEAD - .02), (*p[(a + 1) % 4], HEAD - .02), (*p[(a + 1) % 4], HEAD + .14), (*p[a], HEAD + .14), CREAM, lod=MID) for a in (1, 3)]
    for x0, x1 in ((49.5, 49.8), (62.6, 62.9)): b.box(x0, x1, 39.0 if x0 < 50 else 37.6, 44.1 if x0 < 50 else 46.0, HEAD, HEAD + .16, CREAM, skip="D", lod=MID)
    # white flashing beside the two gables of the west wing, on their sunny side
    for y0, y1 in ((20.6, 26.4), (.8, 7.4)):
        p = np.array([B(-1.88, y0), B(-.85, y0), B(-.85, y1), B(-1.88, y1)]); level(b, p, CURB + .02, "metal_seam_white", lod=MID); [b.quad((*p[a], WALK), (*p[(a + 1) % 4], WALK), (*p[(a + 1) % 4], CURB + .02), (*p[a], CURB + .02), "metal_seam_white", lod=MID) for a in (0, 1, 2)]


def hoods(b):
    """The two white ducts that climb the court side, bend over the parapet with a round back and end in the rose slope: 2 m wide, tops 40.3 at the slope and 40.95 over the parapet in the lidar"""
    for x in (12.75, 17.7):
        with b.at(*B(x, 0), 0, rot=float(np.degrees(AB - A0))) as p:
            for l, S in ((FINE, ((22.1, .62, 40.22), (22.7, .75, 40.42), (23.35, .98, 40.68), (24.0, 1.06, 40.86), (24.9, 1.08, 40.97), (25.55, .98, 40.90), (25.85, .66, 40.70))), ((1,), ((22.1, .65, 40.22), (23.6, 1.04, 40.76), (25.1, 1.06, 40.96), (25.85, .75, 40.70))), (FAR, ((22.2, .9, 40.4), (25.7, .95, 40.9)))):
                low_ = lambda y: WALK - .02 if y < 24.2 else 39.5; c = .24 if l == FINE else 0; G = [[(-w, y, low_(y)), *([(-w, y, z - c), (-w + c, y, z), (w - c, y, z), (w, y, z - c)] if c else [(-w, y, z), (w, y, z)]), (w, y, low_(y))] for y, w, z in S]
                p.loft(G, "insulation_white", closed=False, caps=False, smooth_u=l == FINE, smooth_v=l != FAR, lod=l); p.poly(G[-1], "insulation_white", lod=l)
            p.quad((-1.0, 25.1, 39.5), (-.66, 25.85, 39.5), (.66, 25.85, 39.5), (1.0, 25.1, 39.5), "insulation_white", lod=FINE)
        b.shadow(*prism_mesh(np.array([B(x - 1, 22.3), B(x + 1, 22.3), B(x + 1, 25.7), B(x - 1, 25.7)]), WALK, 40.75))


def low(b, path, close, top, name, mat=CREAM, roof=GRAV, tint=None, par=.3):
    """Low flat-roofed piece at the foot of the wings: walls along the open path, roof up to the wings behind it."""
    w = run(b, path, top + par, mat=mat, tint=tint, closed=False, name=name, shadow=False); rim(b, path, top + par, top, .3, mat, tint=tint if tint is not None else 128); r = [*path, *close]; level(b, r, top, roof, tint=104); b.shadow(*prism_mesh(np.array(r), 9, top + par)); return w


def foot(b, w):
    """Low roofs: terrace in the south, porch at Clifton Road, court between the wings, emergency yard, inner court in the east."""
    g = lambda f, u, d=.7: float(b.ground(*f.point(u, d))) + .03
    sq = Window(1.6, 1.9, Fixed(2, 1, .05), depth=.15, frame=.06, mat=DARK, sill=dict(h=.12, out=.05, ext=.06, mat="cast_stone"), use="office"); steel = lambda k="exit": Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind=k, use="stair")
    # terrace
    t = low(b, [(1.04, 22.6), (-1.1, 22.6), (-6.6, 14.0), (-6.6, -1.3), (60.0, -1.3), (60.0, 4.69)], [(39.7, 4.69), (39.7, 4.0), (25.36, 4.0), (25.36, 4.39), (6.9, 4.39), (6.9, 9.0), (3.6, 10.0), (3.6, 16.5), (1.04, 16.5)], 23.0, "terrace"); s, ws, dg = t[3], t[2], t[1]; t.band(23.0, P.belt(.32, .12), CREAM, lod=MID); t.zone(-9, 14.0, "cast_stone", tint=118)
    us = [3.3 + 4.62 * k for k in range(14)]; s.grid(sq, (18.8,), us, rooms=1); s.grid(sq, (14.95,), [u for u in us if g(s, u) < 13.9], rooms=1); ws.grid(sq, (18.8, 15.4), [3.0, 7.65, 12.3], rooms=1); dg.grid(sq, (18.8,), [2.6, 7.4])
    for u in (10.4, 33.3, 56.6): s.put(steel(), u, g(s, u)); [p.wall_light("pack") for p in [s.on(u, g(s, u) + 2.75).__enter__()]]
    # its parapet along the south side is a metre high (lidar of 2018: 23.92), in the west only as far as y 3
    hp = [(-6.6, 3.0), (-6.6, -1.3), (60.0, -1.3), (60.0, 4.69)]; a = run(b, hp, 23.92, 23.3, mat=CREAM, closed=False, name="terrace parapet", shadow=False, collide=False); rim(b, hp, 23.92, 23.0, .45, CREAM); a.band(23.64, P.belt(.28, .16), CREAM, lod=MID)
    b.quad((-6.15, 3.0, 23.0), (-6.6, 3.0, 23.0), (-6.6, 3.0, 23.92), (-6.15, 3.0, 23.92), CREAM, lod=MID); b.shadow(*prism_mesh(np.array(rect(-6.6, 60.0, -1.3, -.85)), 22.5, 23.92))
    # raised court between two wings in the south
    c = run(b, [(25.36, 4.0), (35.52, 4.0)], 27.2, 22.9, mat=CREAM, closed=False, name="court wall", shadow=False, collide=False); rim(b, [(25.36, 4.0), (35.52, 4.0)], 27.2, 26.9, .3, CREAM); level(b, [(25.36, 4.0), (35.52, 4.0), (35.52, 24.9), (25.36, 24.9)], 26.9, GRAV, tint=104); c[0].grid(sq, (24.2,), [2.2, 5.08, 7.9])
    # porch at Clifton Road, its door where the footway arrives
    r = low(b, [(-.4, 31.8), (-11.5, 32.7), (-11.6, 22.8), (1.04, 22.6)], [(1.04, 29.2)], 19.16, "porch"); f = r[1]; r.band(18.55, P.belt(.62, .16), CREAM, lod=MID); lf = Leaf("g", (), stile=.08, handle="long"); u = f.u_of(-11.55, 27.80); FL = 15.02
    f.put(Curtain(5.6, 2.9, [.27, .5, .73], [.76], mat=DARK, glass="glass_curtain", cap=(.07, .08), hcap=(.07, .06), depth=.14, use="lobby", doors={1: lf, 2: lf}), u, FL, floor=FL)
    with f.on(u, 18.2) as p: p.canopy(6.4, 2.2, .24, CREAM, rods=0)
    for q, v in ((r[0], 3.0), (r[0], 7.6), (r[2], 3.0), (r[2], 7.6)): q.put(sq, v, 16.05, floor=FL)
    # court between the west and the centre wing, the old entrance on the north drive
    n = low(b, [(27.65, 55.2), (18.5, 55.2), (18.5, 44.05)], [B(26.9, 24.55), (27.65, 34.8)], 22.85, "north court"); f = n[0]; n.band(22.3, P.belt(.6, .16), CREAM, lod=MID); u = f.u_of(24.35, 55.2)
    f.put(Curtain(6.0, 3.1, [.2, .4, .6, .8], [.74], mat=DARK, glass="glass_curtain", cap=(.07, .08), hcap=(.07, .06), depth=.14, use="lobby", doors={2: lf}), u, 15.08, floor=15.08); f.put(Curtain(6.0, 1.9, 5, 1, mat=DARK, glass="glass_window", cap=(.06, .05), hcap=(.06, .05), depth=.14, use="lobby"), u, 18.95); n[1].grid(sq, (18.8, 15.9), [2.8, 7.2])
    with f.on(u, 18.3) as p: p.canopy(6.8, 2.6, .24, CREAM, rods=0)
    # emergency yard in the north-east, shutters on the north drive
    y = low(b, [(70.6, 49.96), (73.6, 49.96), (73.6, 66.5), (48.31, 69.0), (48.31, 67.62)], [(48.31, 57.6), (56.4, 49.96)], 19.16, "emergency yard"); f = y[2]; y.band(18.55, P.belt(.62, .16), CREAM, lod=MID)
    # stair and lift tower of the parking deck next door, which stands in this corner of the yard (lidar of 2018: roof 36.8, parapet 37.3): brown brick and a pale roof in the photographs of June 2024, its walls are not seen
    t = rect(67.55, 71.8, 58.6, 65.8); run(b, t, 37.3, 19.1, mat=BRICK, tint=BT, name="tower at the deck", shadow=False, collide=False); rim(b, [*t, t[0]], 37.3, 36.8, .35, BRICK, tint=BT); level(b, rect(67.9, 71.45, 58.95, 65.45), 36.8, "roof_membrane", tint=110)
    b.shadow(*prism_mesh(np.array(t), 19, 37.3))
    shut = lambda wd, h: Door(wd, h, leaves=1, leaf=Leaf("p" * 9, tuple((k + 1) / 9 for k in range(8)), handle=None, hardware=False, stile=.04, kick=.0), mat="metal_panel_light", frame=.08, depth=.2, kind="dock", reader=False)
    zg = max(g(f, u) for u in (5.0, 20.0)); [f.put(shut(3.4, 2.95), u, g(f, u)) for u in (4.4, 9.2, 14.0)]; f.put(steel("service"), 18.2, g(f, 18.2)); f.put(sq, 21.6, zg + .95)
    for u in (6.8, 11.6, 18.2):
        with f.on(u, g(f, u) + 3.05) as p: p.wall_light("pack")
    # emergency entrance in the foot of the north projection
    x0, x1, y0, y1 = 39.2, 45.0, 70.6, 73.6; lie = lambda x, y: float(b.ground(x, y)) + .035; e = w[23]; z = max(g(e, 3.7), (lie(x0, y0) + lie(x1, y0)) / 2)      # level with the slab before it
    e.put(Curtain(4.6, 2.9, [.27, .5, .73], [.76], mat=DARK, glass="glass_curtain", cap=(.07, .08), hcap=(.07, .06), depth=.14, use="lobby", doors={1: lf, 2: lf}), 3.7, z, floor=z)
    with e.on(3.7, z + 3.1) as p: p.canopy(6.2, 3.2, .3, CREAM, rods=0)
    pad(b, [(x, y, lie(x, y)) for x, y in ((x0, y0), (x0, y1), (x1, y1), (x1, y0))][::-1], "walk_concrete", .4)
    # inner court in the east
    low(b, [(68.6, 8.99), (68.6, 32.91)], [(48.73, 32.91), (48.73, 12.4), (50.8, 12.4), (50.8, 8.99)], 23.1, "east court")
    for ring in PAVING: b.paving.append(ring)
    for x, y_, z_ in ((*B(-5, -.6), 18.4), (42.1, 72.4, 17.9)): b.mark("light", x, y_, z_, light="spot")


def dock(b):
    """Roof before the south wall, 12.8 by 10.5 m [lidar of 2018, aerial of October 2025]: a white deck that rises toward the east, an upstand behind it, a flat strip along the wall and a
    grey one in the west (its guard rail is in the roof file). What stands under it is in no picture: the posts are a guess, and no door is shown there."""
    wh, lo, hi, zu = "paint_white", 20.72, 20.95, 21.65; h = lambda x: 20.45 + .08 * (x - 38.3); side = lambda p, q, zp, zq, tp, tq, **k: b.quad((*p, zp), (*q, zq), (*q, tq), (*p, tp), wh, **k)
    level(b, rect(36.1, 38.3, -10.0, -1.3), hi, GRAV, tint=104); level(b, rect(38.3, 46.4, -3.1, -1.3), hi, wh)
    level(b, rect(36.1, 38.3, -10.0, -1.3), 20.45, wh, down=True, tint=108, lod=MID); level(b, rect(38.3, 46.4, -3.1, -1.3), lo, wh, down=True, tint=108, lod=MID); side((38.3, -3.1), (38.3, -1.3), 20.45, 20.45, lo, lo, lod=MID); b.box(36.1, 36.28, -10.0, -1.3, hi, hi + .1, wh, skip="D", bevel=0, lod=MID)
    deck = [(38.3, -10.0), (41.4, -10.0), (41.4, -11.8), (48.9, -11.8), (48.9, -3.1), (38.3, -3.1)]; b.poly([(x, y, h(x)) for x, y in deck], wh); b.poly([(x, y, h(x) - .4) for x, y in deck[::-1]], wh, tint=108, lod=MID)
    for p, q, z in (((36.1, -1.3), (36.1, -10.0), 20.45), ((36.1, -10.0), (38.3, -10.0), 20.45), ((46.4, -3.1), (46.4, -1.3), lo)): side(p, q, z, z, hi, hi)
    for p, q in zip(deck[:4], deck[1:5]): side(p, q, h(p[0]) - .4, h(q[0]) - .4, h(p[0]), h(q[0]))
    side((38.3, -10.0), (38.3, -3.22), h(38.3), h(38.3), hi, hi); side((38.3, -3.1), (38.3, -10.0), h(38.3) - .4, h(38.3) - .4, 20.45, 20.45, lod=MID)
    side((48.9, -3.1), (46.4, -3.1), h(48.9) - .4, h(46.4) - .4, zu, zu); side((46.4, -3.1), (38.3, -3.1), hi, hi, zu, zu); side((38.3, -3.22), (48.9, -3.22), h(38.3), h(48.9), zu, zu); level(b, rect(38.3, 48.9, -3.22, -3.1), zu, wh)
    side((38.3, -3.1), (38.3, -3.22), hi, hi, zu, zu, lod=MID); side((48.9, -3.22), (48.9, -3.1), h(48.9), h(48.9), zu, zu, lod=MID); side((46.4, -3.1), (38.3, -3.1), h(46.4) - .4, h(38.3) - .4, lo, lo, lod=MID)
    for x, y in ((36.35, -9.75), (36.35, -5.0), (41.7, -11.5), (45.15, -11.5), (48.6, -11.5), (48.6, -7.2), (48.6, -3.4)): b.box(x - .14, x + .14, y - .14, y + .14, float(b.ground(x, y)) - .3, 20.45 if x < 38 else h(x) - .4, wh, skip="TD", bevel=0, tint=112, lod=MID, collide=True)
    b.shadow(*prism_mesh(np.array([(36.1, -10.0), *deck[1:5], (46.4, -3.1), (46.4, -1.3), (36.1, -1.3)]), 20.4, 21.1))
    # small pale canopy at the car park, younger than the lidar: place after the aerial of 2025 (+-.4 m), its height and its two posts are guesses
    z = float(b.ground(2.2, -3.4)) + 3.1; b.box(.1, 4.3, -5.4, -1.3, z - .24, z, wh, skip="B", bevel=0); b.shadow(*prism_mesh(np.array(rect(.1, 4.3, -5.4, -1.3)), z - .24, z))
    for x in (.3, 4.1): b.box(x - .07, x + .07, -5.27, -5.13, float(b.ground(x, -5.2)) - .3, z - .24, wh, skip="TD", bevel=0, tint=112, lod=MID, collide=True)


# footways that already lead to the two old doors in the ground of the campus
PAVING = [[[325.56, 371.17], [323.59, 371.99], [321.56, 373.58], [319.61, 375.21], [317.7, 376.97], [316.49, 378.27], [315.4, 379.78], [314.27, 381.76], [313.27, 382.4], [314.34, 384.55], [316.07, 383.34], [317.46, 381.0], [318.86, 379.24], [320.58, 377.56], [322.45, 375.97], [324.36, 374.41], [325.44, 373.6], [327.9, 373.9], [327.9, 371.1]],
          [[361.6, 402.3], [361.26, 404.41], [360.13, 406.62], [358.98, 408.82], [357.82, 411.02], [356.66, 413.22], [355.5, 415.42], [356.56, 415.98], [357.72, 413.78], [358.88, 411.58], [360.04, 409.38], [361.2, 407.17], [362.33, 404.95], [363.9, 402.5], [364.0, 401.0], [361.7, 400.95]]]


def build():
    b = Building("egleston-west", "Former children's hospital, west block", osm=["way/51313248"], origin=(340, 345), angle=1.6, floors=(14.15, 18.0, 22.05, 25.75, 29.6, 33.4)); b.thrift = "far"; b.paving = getattr(b, "paving", [])
    w = wings(b); roofs(b); hoods(b); foot(b, w); dock(b)
    b.note("egleston-west: windows of the sides that look south, all openings below 19 m and all doors are guesses; the two entrances stand where the hospital's own map of 2003 and the footways of the campus put them. The house has been closed since September 2024, so it carries no name.")
    b.note("egleston-west: the shape of the small roofs behind the gables and the plant on the flat roofs are simplified from two aerials.")
    return b


if __name__ == "__main__": build().save(budget=(52000, 8900, 1680), check="--check" in sys.argv)
