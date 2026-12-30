"""The service side of the Health Sciences Research Building I as it is since 2023/24: the levels of the drive, the curved wall with its planted strip, the terrace with its stairs, the walled yard with the machines.

Plan: vertical aerial photograph of October 2025 (every edge moved back by the lean of what stands up) and the two solved aerials of June 2024, +-.3 m; heights of walls and machines from the
lengths of leaning edges and shadows, +-.4 m. Photograph enr3 (October 2023) shows the same walls from the north-west, plain, without an opening, and the yard still empty.
Seen: outlines and heights of the walls and of every machine, the pairs of round outlets, the hatches, the dark opening on the cooling unit, the pale roof of the corner room, the grey one of the addition.
Guessed: what the machines are (generators in sound-proof housings, a cooling unit, transformers), their doors, louvres, feet and pipes, the stairs with the gate, the doors of the small rooms.
Same frame as the houses; z = elevation - 280."""
from kit import *
from _hsrb_parts import *
from _hsrb_parts import _tris

ROSE, SHADE, FORMED, CAP, FLOOR = "cast_stone_rose", 70, "concrete_formed", "concrete_smooth", "concrete_walk"
# centre line and top of the curved wall, from the loading court to the pavement
DRIVE = [(31.25, 79.6, 18.79), (31.05, 80.75, 18.85), (30.55, 81.85, 18.95), (29.7, 82.9, 19.05), (28.4, 84.0, 19.15), (26.4, 85.2, 19.2), (24.5, 86.1, 19.1), (22.6, 86.9, 18.95), (20.6, 87.75, 18.65), (18.7, 88.55, 18.3), (16.7, 89.45, 17.95), (15.2, 90.1, 17.75)]
# outer edge of the planted strip at its foot, from the pavement to the loading court
EDGE = [(15.6, 90.65), (16.95, 90.05), (18.95, 89.15), (20.85, 88.35), (22.85, 87.5), (24.75, 86.7), (26.65, 85.85), (28.6, 84.85), (30.3, 83.8), (31.4, 82.9), (32.35, 81.8), (33.1, 80.7), (33.4, 79.6), (33.2, 79.05), (32.5, 78.75), (31.45, 78.7)]
# middle of the walls round the machines: from the terrace round to the small room in the east
WALL = [(44.1, 94.9), (44.1, 90.5), (38.5, 90.45), (34.4, 90.65), (32.2, 91.15), (30.25, 92.2), (28.85, 93.15), (28.85, 102.2), (38.35, 106.88), (51.94, 106.88), (51.94, 100.2)]
TOP_, YF, TERR = 20.80, 17.55, 15.90                          # top of these walls, floor between them, terrace north of the rolling doors
K = (51.5, 54.8, 94.75, 100.35)                               # small room in the corner
XE = 56.02                                                    # east end of the addition to the foot of the house; its north face stands at y = 90.6
# the floor of the drive: a smooth surface through the mouth, the foot of the walls, the terrace and the floor before the rolling doors. The ground order (set of hsrb-2_terrain.json) holds the same surface
LEVEL = [(12, 93, 17.15), (14.5, 91.4, 17.13), (17, 95.2, 17.08), (20, 97.2, 17.05), (16.8, 90.0, 17.0), (20.6, 88.4, 16.72), (24.5, 86.6, 16.22), (28.5, 84.5, 15.62), (30.6, 82.4, 15.22), (23.5, 94.8, 16.72), (28.2, 92.9, 16.25), (32.2, 90.8, 15.95), (35, 90.2, 15.82), (39, 90.1, 15.8), (43.5, 90.2, 15.88), (49.9, 90.4, 15.9), (43.5, 87.0, 15.86), (46.5, 87.0, 15.9), (49.9, 87.0, 15.9), (45, 95, 15.9), (55, 95, 15.9), (55, 91, 15.9), (33, 86.9, 15.32), (37, 86.9, 15.38), (41, 86.9, 15.62)]
court = lambda x, y: 14.842 - .0279 * (x - 32) + .005 * (y - 72)                                              # floor before the rolling doors: lidar of 2018, 8 cm


def _plate(P):
    """Thin-plate spline through points (x, y, z)"""
    P = np.array(P, float); r2 = ((P[:, None, :2] - P[None, :, :2]) ** 2).sum(-1); G = np.where(r2 > 0, r2 * np.log(np.maximum(r2, 1e-12)), 0); n = len(P); Q = np.c_[np.ones(n), P[:, :2]]
    w = np.linalg.solve(np.block([[G + .02 * np.eye(n), Q], [Q.T, np.zeros((3, 3))]]), np.r_[P[:, 2], 0, 0, 0])
    def f(x, y): d = (x - P[:, 0]) ** 2 + (y - P[:, 1]) ** 2; return float((d * np.log(np.maximum(d, 1e-12))) @ w[:n] + w[n] + w[n + 1] * x + w[n + 2] * y)
    return f


level = _plate(LEVEL + [(x, y, court(x, y)) for y, xs in ((80.0, (31.4, 34, 37, 40.8)), (77.0, (31.4, 36, 40.8))) for x in xs])


def floor(x, y):
    """Finished floor inside the pit: the court is flat up to y = 80, then the drive climbs out in the west; before the northern door it stays low, under the edge of the terrace"""
    t = min(max((y - 80) / 2, 0), 1); u = 1 - min(max((x - 39) / 5.5, 0), 1) if y < 86.95 else 1; return court(x, y) + (level(x, y) + .027 - court(x, y)) * t * u


def sheet(b, shape, f, mat, step=2.0, *, lod=ALL, tint=None, collide=True):
    """A curved floor over a shapely polygon: cells of a grid, every corner at its own height"""
    import shapely
    from shapely.geometry import box as cell_
    x0, y0, x1, y1 = shape.bounds; P, I = [], []
    for i in range(int(x0 // step), int(x1 // step) + 1):
        for j in range(int(y0 // step), int(y1 // step) + 1):
            g = shape.intersection(cell_(i * step, j * step, (i + 1) * step, (j + 1) * step))
            for q in getattr(g, "geoms", [g]):
                if q.geom_type == "Polygon" and q.area > 1e-3: a, t = _tris(q); I += [[k + len(P) for k in u] for u in t]; P += [(x, y, f(x, y)) for x, y in a]
    P = np.array(P); b.tris(P, I, mat, crease=60, uv=P[:, :2], lod=lod, tint=tint)
    if collide: b.collide(P, I)


def pit(b, y0=70.42):
    """One hole in the drawn ground for the loading court, the terrace and the yard with the machines: its rim runs inside the walls, or across the drive where the floor of the model meets the ground"""
    ring = [(31.42, y0), (50.5, y0), (50.5, 88.2), (56.15, 88.2), (56.15, 94.9), (54.65, 94.9), (54.65, 100.2), WALL[-1], *WALL[-2:0:-1], (44.1, 86.88), (31.42, 86.88)]; b.pit(ring, 14.4)
    from shapely.geometry import Polygon
    return Polygon(ring)


def drive_floor(b, hole):
    """The concrete of the court north of the first door and of the terrace; half a metre beyond the rim it ends on the drawn ground, with a bevel of 3 cm. The bevel is steep on purpose: the ground is
    pressed down wherever it comes closer than a centimetre to a level floor (below_floors in tools/ground/heights.py)"""
    from shapely.geometry import Point, Polygon, box as rect
    bed_ = Polygon([p[:2] for p in DRIVE] + EDGE).buffer(0).buffer(-.06); garden = Polygon([p[:2] for p in DRIVE] + [(15.2, 70), (31.25, 70)]); all_ = rect(30.0, 80.0, 50.24, 86.8).union(rect(30.0, 86.0, 39.0, 87.4)).union(Polygon([(43.6, 87.04), (49.92, 87.04), (49.92, 90.58), (56.0, 90.58), (56.0, 94.78), (44.33, 94.78), (44.33, 90.2), (43.6, 90.2)])).difference(bed_).difference(garden.buffer(0))
    over = all_.difference(hole).intersection(hole.buffer(.5)); sheet(b, all_.intersection(hole), floor, FLOOR, lod=MID); sheet(b, all_.intersection(hole).simplify(.2), floor, FLOOR, 6.0, lod=FAR, collide=False); sheet(b, over, floor, FLOOR, lod=MID)
    rest = over.boundary.difference(hole.buffer(.02)).difference(all_.boundary.buffer(.02))
    for l in getattr(rest, "geoms", [rest]):
        for a, c in zip(l.coords[:-1], l.coords[1:]):
            u = np.subtract(c, a); w = np.hypot(*u)
            if w < .02: continue
            m = np.array([u[1], -u[0]]) / w * .03; a, c, m = (c, a, -m) if over.contains(Point(*(np.add(a, c) / 2 + m * .3))) else (a, c, m); b.quad((*(a + m), floor(*a) - .05), (*(c + m), floor(*c) - .05), (*c, floor(*c)), (*a, floor(*a)), FLOOR, lod=MID)
    x0, x1 = 31.45, 50.24; q = [(x0, 71.6), (x1, 71.6), (x1, 80.0), (x0, 80.0)]; q = [(x, y, court(x, y)) for x, y in q]; b.poly(q, FLOOR); b.collide_quad(*q); joints(b, rect(31.5, 71.62, 49.9, 80.0), court, 0, 4.6)
    p = [(39.0, 86.92), (43.5, 86.92), (49.96, 86.92)]; b.garden_wall(p, [level(39, 86.9) + .42, 16.32, 16.32], FORMED, thick=.27, base=14.0, coping=.06, coping_mat=CAP, over=.02)                          # edge of the terrace over the court


def strip_bed(b):
    """Kerb and planting at the foot of the curved wall (photograph bg4 of 2013 shows the same strip along the old wall), wide in the bend"""
    from shapely.geometry import Polygon, LineString
    S = [EDGE[0]]
    for p in EDGE[1:]: n = max(1, round(math.hypot(p[0] - S[-1][0], p[1] - S[-1][1]) / 1.6)); a = S[-1]; S += [tuple(lerp(a, p, i / n)) for i in range(1, n + 1)]
    S = S[::-1]; I_ = off(S, -.13); h = lambda q: level(*q) + .13
    for p, q, u, v in zip(S[:-1], S[1:], I_[:-1], I_[1:]): b.quad((*p, level(*p) - .3), (*q, level(*q) - .3), (*q, h(q)), (*p, h(p)), CAP, lod=MID, tint=110); b.quad((*p, h(p)), (*q, h(q)), (*v, h(q)), (*u, h(p)), CAP, lod=MID, tint=120)
    e = S[-1]; k = I_[-1]; b.quad((*e, level(*e) - .3), (*k, level(*k) - .3), (*k, h(k)), (*e, h(e)), CAP, lod=MID, tint=110)
    g = Polygon([p[:2] for p in DRIVE] + EDGE).buffer(0).difference(LineString([p[:2] for p in DRIVE]).buffer(.14, cap_style="flat")).difference(LineString(S).buffer(.125)); g = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
    bed(b, list(g.exterior.coords)[:-1], lambda x, y: level(x, y) + .09, .12, tufts=46, seed=5, inset=.3, mat="mulch_bark", tall=1.4)


def addition(b):
    """Foot of the house, prolonged: a low room of the same rose stone before the north end, with a grey roof behind a pale coping"""
    path = [(57.08, 89.40), (XE, 89.40), (XE, 90.60), (49.90, 90.60)]; ring = [(57.08, 87.85), (57.08, 89.40), (XE, 89.40), (XE, 90.60), (49.90, 90.60), (49.90, 87.85)]; z = 21.30
    b.poly([(x, y, z - .28) for x, y in ring], "roof_membrane", tint=100); ribbon(b, path + [(49.90, 87.85)], (.04, z), (.04, z + .08), CAP, lod=MID); ribbon(b, path + [(49.90, 87.85)], (.04, z + .08), (-.32, z + .08), CAP); ribbon(b, (path + [(49.90, 87.85)])[::-1], (.32, z - .28), (.32, z + .08), CAP, lod=MID)
    ribbon(b, (path + [(49.90, 87.85)])[::-1], (-.04, z), (0, z), CAP, lod=FINE); b.shadow_box(49.90, 57.08, 87.85, 90.60, 14.4, z)


def housing(p, w, l, h, *, outlets=True, hatch=True, seed=0):
    """Sound-proof housing of a generator, standing on z = 0 with its length along y: tank as a foot, doors with louvres on both sides, a large louvre at y = 0, two round outlets side by side at the far end of the roof"""
    a = w / 2; W, z0 = "paint_white", .42; p.box(-a + .06, a - .06, .05, l - .05, 0, z0, "metal_panel_dark", skip="DT", lod=MID); p.box(-a, a, 0, l, z0, h, W, skip="D", tint=140); p.collide_box(-a, a, 0, l, 0, h)
    p.quad((-a + .16, -.012, z0 + .2), (a - .16, -.012, z0 + .2), (a - .16, -.012, h - .25), (-a + .16, -.012, h - .25), "louver", lod=MID)
    n = max(3, round(l / 1.15)); e = l / n
    for s in (-1, 1):                                                                                         # doors: a dark joint round every leaf, louvres in every other one, a handle
        with p.at(s * a, 0 if s > 0 else l, 0, rot=90 if s > 0 else -90, lod=FINE) as q:
            for i in range(n):
                u = i * e; q.quad((u - .008, -.004, z0 + .12), (u + .008, -.004, z0 + .12), (u + .008, -.004, h - .16), (u - .008, -.004, h - .16), "shadow_void")
                if i % 2 == seed % 2: q.quad((u + .16, -.008, z0 + .32), (u + e - .16, -.008, z0 + .32), (u + e - .16, -.008, h - .5), (u + .16, -.008, h - .5), "louver")
                q.quad((u + e - .13, -.03, z0 + 1.0), (u + e - .09, -.03, z0 + 1.0), (u + e - .09, -.03, z0 + 1.2), (u + e - .13, -.03, z0 + 1.2), "metal_panel_dark")
            for z in (z0 + .12, h - .16): q.quad((0, -.004, z - .008), (l, -.004, z - .008), (l, -.004, z + .008), (0, -.004, z + .008), "shadow_void")
    p.box(-a - .03, a + .03, -.03, l + .03, h, h + .06, W, skip="D", lod=MID, tint=150, bevel=0)
    if outlets:
        for x in (-.62, .62):
            with p.at(x, l - .95, h + .06) as q: q.revolve(turned((.43, 0), (.43, .2), (.36, .2), (.36, .02)), "metal_panel_light", n=(12, 6, 0), caps=False, lod=MID); q.poly([(.36 * math.cos(t), .36 * math.sin(t), .03) for t in np.linspace(0, 2 * math.pi, 13)[:-1]], "shadow_void", lod=MID)
    if hatch: p.box(-.42, .42, l * .47, l * .47 + .85, h + .06, h + .16, "metal_panel_light", skip="D", lod=MID, bevel=0)


def cooler(p, w, d, h):
    """Flat cooling unit, w along x: coils behind louvres all round, a pale deck with one long dark opening and two fans in it; its first part toward -x is a grey housing"""
    k = 1.8; p.box(.05, w - .05, .05, d - .05, 0, .16, "metal_panel_dark", skip="DT", lod=MID); p.box(0, k, 0, d, .16, h - .06, "hvac", skip="DR"); p.box(k, w, 0, d, .16, h, "paint_white", skip="DL", tint=130); p.collide_box(0, w, 0, d, 0, h)
    for u0, u1 in ((.12, k - .1), (k + .1, 4.0), (4.1, 6.05), (6.15, w - .12)):
        p.quad((u0, -.01, .34), (u1, -.01, .34), (u1, -.01, h - .28), (u0, -.01, h - .28), "louver", lod=MID); p.quad((u1, d + .01, .34), (u0, d + .01, .34), (u0, d + .01, h - .28), (u1, d + .01, h - .28), "louver", lod=MID)
    for x, m in ((-.01, "louver"), (w + .01, "metal_panel_light")): q = [(x, d - .2, .34), (x, .2, .34), (x, .2, h - .28), (x, d - .2, h - .28)]; p.poly(q if x < 0 else q[::-1], m, lod=MID)
    c = np.array([4.75, d / 2]); o = [(c[0] - 1.65, c[1] - .5), (c[0] - 1.2, c[1] - .88), (c[0] + 1.25, c[1] - .92), (c[0] + 1.7, c[1] - .5), (c[0] + 1.7, c[1] + .5), (c[0] + 1.25, c[1] + .92), (c[0] - 1.2, c[1] + .88), (c[0] - 1.65, c[1] + .5)]; p.poly([(x, y, h + .012) for x, y in o], "shadow_void")
    for x, r in ((c[0] - .78, .62), (c[0] + .68, .80)):
        with p.at(x, c[1], h + .02, lod=FINE) as q:
            q.revolve(turned((r + .05, 0), (r + .05, .09), (r, .09), (r, 0)), "metal_panel_light", n=(16, 0, 0), caps=False); q.revolve(turned((.15, .0), (.15, .07), (0, .08)), "metal_panel_dark", n=(8, 0, 0), caps=False)
            for i in range(5): a, e = math.radians(72 * i + 20), math.radians(72 * i + 58); q.poly([(.12 * math.cos(a), .12 * math.sin(a), .03), (r * .94 * math.cos(a), r * .94 * math.sin(a), .02), (r * .94 * math.cos(e), r * .94 * math.sin(e), .05), (.12 * math.cos(e), .12 * math.sin(e), .05)], "metal_pewter")


def transformer(p, w, d, h, mat):
    """Steel cabinet on a slab, with a sloping lid and two leaves in front (toward -y)"""
    p.box(-.1, w + .1, -.1, d + .1, -.05, .12, "concrete_smooth", skip="D", lod=MID, bevel=0); p.box(0, w, 0, d, .12, h - .1, mat, skip="DT", tint=150); p.poly([(-.03, -.04, h - .13), (w + .03, -.04, h - .13), (w + .03, d + .03, h), (-.03, d + .03, h)], mat, tint=165); p.collide_box(0, w, 0, d, 0, h)
    with p.at(0, 0, 0, lod=FINE) as q:
        for u in (.02, w / 2, w - .02): q.quad((u - .006, -.004, .2), (u + .006, -.004, .2), (u + .006, -.004, h - .16), (u - .006, -.004, h - .16), "shadow_void")
        q.box(w / 2 + .05, w / 2 + .09, -.035, 0, h * .5, h * .5 + .16, "metal_panel_dark", skip="BD", bevel=0); q.quad((.15, -.006, h * .32), (w / 2 - .15, -.006, h * .32), (w / 2 - .15, -.006, h * .6), (.15, -.006, h * .6), "louver")


def container(p, l, d, h):
    """Cream-coloured container on two beams, l along x: ribs, double door at the far end, louvres and a door toward the court"""
    M = "paint_ivory"
    for y in (.25, d - .45): p.box(.05, l - .05, y, y + .2, 0, .26, "metal_panel_dark", skip="DT", lod=MID, bevel=0)
    p.box(0, l, 0, d, .26, h, M, skip="", tint=140); p.collide_box(0, l, 0, d, 0, h); p.box(-.03, l + .03, -.03, d + .03, h - .16, h + .03, M, skip="D", lod=FINE, tint=130, bevel=0)
    with p.at(0, 0, 0, lod=FINE) as q:
        for i in range(1, 12): u = l * i / 12; q.quad((u - .035, -.012, .32), (u + .035, -.012, .32), (u + .035, -.012, h - .18), (u - .035, -.012, h - .18), M, tint=80)
        q.quad((.5, -.02, .5), (2.0, -.02, .5), (2.0, -.02, 1.7), (.5, -.02, 1.7), "louver")
        for u0, u1 in ((3.0, 3.95),): q.box(u0 - .06, u1 + .06, -.05, 0, .28, 2.55, "metal_panel_light", skip="BD", bevel=0); q.quad((u0, -.054, .32), (u1, -.054, .32), (u1, -.054, 2.48), (u0, -.054, 2.48), "paint_ivory", tint=170); q.box(u1 - .14, u1 - .1, -.09, -.054, 1.25, 1.42, "metal_panel_dark", skip="BD", bevel=0)
        q.box(l - 1.35, l - .55, -.34, 0, 1.1, 2.0, "hvac", skip="B", bevel=0); q.quad((l - 1.28, -.345, 1.17), (l - .62, -.345, 1.17), (l - .62, -.345, 1.93), (l - 1.28, -.345, 1.93), "louver")
        with q.at(0, d, 0, rot=-90) as e: [e.quad((u - .008, -.006, .34), (u + .008, -.006, .34), (u + .008, -.006, h - .2), (u - .008, -.006, h - .2), "shadow_void") for u in (.06, d / 2, d - .06)]; [e.pipe([(u, -.05, .36), (u, -.05, h - .22)], .018, "aluminium", n=(5, 0, 0)) for u in (d / 2 - .3, d / 2 + .3)]


def machine_yard(b):
    """Walls, floor, machines, terrace"""
    with b.at(0, 0, 0, tint=SHADE) as p: p.garden_wall(WALL, TOP_, ROSE, thick=.5, base=14.0, coping=.10, coping_mat=CAP, over=.06)
    fence(b, WALL, 14.6, TOP_)
    # --- floor: one plane a few centimetres above the ground of 2018, dry behind the retaining wall
    F = [(44.33, 95.02), (51.52, 95.02), (51.7, 106.65), (38.42, 106.65), (29.08, 102.05), (29.08, 93.3), (30.4, 92.42), (32.3, 91.4), (34.45, 90.9), (38.5, 90.7), (43.87, 90.75), (43.87, 95.02)]; q = [(x, y, YF) for x, y in F]; b.poly(q, FLOOR, tint=112); P, I = _tris([p[:2] for p in F]); b.collide(np.array([(*p, YF) for p in P]), I)
    # --- machines (left to right in the photographs)
    for i, (x0, x1, y0, y1, z) in enumerate(((29.9, 33.1, 97.2, 102.6, 20.2), (35.6, 38.4, 98.3, 104.0, 20.4), (39.4, 42.2, 100.3, 106.0, 20.4), (43.45, 46.25, 100.3, 106.0, 20.4), (47.4, 50.2, 100.3, 106.0, 20.4))):
        with b.at((x0 + x1) / 2, y0, YF) as p: housing(p, x1 - x0, y1 - y0, z - YF - .06, outlets=i > 0, hatch=i > 0, seed=i)
        b.shadow([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [[0, 1, 2], [0, 2, 3]])                      # from afar a sheet is enough: they stand behind a wall that is higher
    with b.at(35.4, 92.3, YF) as p: cooler(p, 8.2, 3.3, 1.75)
    with b.at(30.6, 93.4, YF) as p: transformer(p, 1.9, 1.9, .95, "paint_ivory")
    with b.at(33.0, 92.3, YF) as p: transformer(p, 2.0, 2.5, .95, "paint_bluegrey")
    for x0, x1, y0, y1 in ((45.9, 50.6, 95.2, 96.78), (45.9, 50.6, 96.82, 98.1)): b.box(x0, x1, y0, y1, YF, 18.28, "concrete_smooth", skip="D", lod=MID, tint=135, collide=True); [b.box(x - .07, x + .07, (y0 + y1) / 2 - .3, (y0 + y1) / 2 + .3, 18.28, 18.31, "metal_panel_dark", skip="D", lod=FINE, bevel=0) for x in (47.1, 49.4)]
    b.box(45.9, 50.6, 95.2, 98.1, YF, 18.28, "concrete_smooth", skip="D", lod=FAR, tint=135)
    # --- pipes: two insulated ones from the cooling unit to the small room, one conduit to every housing
    for o in (0, .34): b.pipe([(41.2 + o, 95.6, 18.15 + o), (41.2 + o, 96.35 + o, 18.15 + o), (44.6 + o, 96.35 + o, 18.15 + o), (44.6 + o, 98.55 + o, 18.15 + o), (51.5, 98.55 + o, 18.15 + o)], .11, "aluminium", n=(7, 4, 0), lod=MID)
    for x, y in ((42.9, 96.5), (44.77, 97.6), (47.3, 98.72), (50.2, 98.72)): b.box(x - .3, x + .3, y - .04, y + .04, YF, 18.03, "metal_panel_dark", skip="D", lod=FINE, bevel=0)
    for x, y in ((37.0, 98.3), (40.8, 100.3), (44.85, 100.3), (48.8, 100.3)): b.pipe([(x - .9, y - .02, 18.6), (x - .9, y - .2, 18.6), (x - .9, y - .2, YF)], .045, "aluminium", n=(5, 0, 0), lod=FINE)
    # --- the terrace: retaining wall with railing, stairs with a gate up to the machines, container
    b.garden_wall([(46.0, 94.9), (K[0] + .1, 94.9)], YF + .15, FORMED, thick=.3, base=14.0, coping=.06, coping_mat=CAP, over=.02); b.garden_wall([(K[1] - .1, 94.9), (56.15, 94.9)], 19.54, FORMED, thick=.3, base=14.0, coping=.08, coping_mat=CAP, over=.03)
    b.handrail([(46.1, 94.9, YF + .15), (K[0] - .03, 94.9, YF + .15)], h=1.0, kind="pickets", mat="paint_black", spacing=.14, collide=True)
    with b.at(45.18, 94.98, YF) as p: p.steps(1.62, 11, .15, .28, "concrete_formed")
    b.handrail([(45.93, 94.9, YF), (45.93, 92.18, TERR)], h=.92, mat="aluminium", rails=1, post=1.5, collide=True)
    with b.at(44.36, 95.0, YF, lod=FINE) as p:                                                                # gate at the head of the stairs, toward the terrace
        for x in (.03, 1.6): p.box(x - .03, x + .03, -.03, .03, 0, 2.15, "paint_black", skip="D", bevel=0)
        p.box(.07, 1.56, -.02, .02, .06, 2.1, "metal_panel_dark", skip="", bevel=0); p.box(1.4, 1.48, -.06, -.02, .95, 1.15, "aluminium", skip="B", bevel=0)
    b.collide_quad((44.33, 95.0, YF), (46.0, 95.0, YF), (46.0, 95.0, YF + 2.1), (44.33, 95.0, YF + 2.1))
    with b.at(47.6, 90.75, TERR) as p: container(p, 6.3, 2.9, 3.67)
    b.shadow_box(47.6, 53.9, 90.75, 93.65, TERR - .5, 19.6)
    # --- small room between terrace, yard and planting
    x0, x1, y0, y1 = K; w = b.walls([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], TOP_ - .1, 14.0, ROSE, tint=SHADE, shadow=False); r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; w[3].put(Door(1.0, 2.15, leaves=1, leaf=Leaf("p", ()), mat="metal_taupe", kind="service", depth=.2), y1 - 98.0, YF)
    ribbon(b, r, (.05, TOP_ - .1), (.05, TOP_), CAP, closed=True, lod=MID); ribbon(b, r, (.05, TOP_), (-.3, TOP_), CAP, closed=True); b.poly([(x, y, TOP_ - .3) for x, y in ((x0 + .3, y0 + .3), (x1 - .3, y0 + .3), (x1 - .3, y1 - .3), (x0 + .3, y1 - .3))], "roof_membrane", tint=200); ribbon(b, r[::-1], (.3, TOP_ - .3), (.3, TOP_), CAP, closed=True, lod=FINE)
    b.shadow_box(x0, x1, y0, y1, 14.6, TOP_ - .05)
    with b.at(x0, 98.0, YF + 2.45, rot=-90, lod=FINE) as p: p.wall_light("pack")
    b.box(56.6, 58.2, 98.5, 105.1, 17.4, 18.96, "concrete_smooth", skip="D", tint=135, collide=True)             # pale slab in the planting east of the yard, just above the highest ground beside it
