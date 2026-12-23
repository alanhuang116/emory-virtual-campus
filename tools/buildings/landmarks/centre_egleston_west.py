"""Former children's hospital, west block: brown brick wings of six storeys round open courts, cream cornice in two steps, steep rims of rose metal above it, low roofs at the
foot. It looks to Clifton Road; the visitors' deck beside it is `g-51313248-deck`, the block of 2007 `egleston-south`. Closed since September 2024: no name, no sign on it.

Frame: origin (340, 345), x to the east, y to the north (1.6 degrees), z height minus 280 m. The west wing has a frame of its own, B(x, y): x along the wing to the south-east.
MEASURED: every wall line, parapet, rim, inner roof and low roof from the lidar of 2018 (+-.1 m); windows, cornice and gables of the north, east and west sides from two calibrated
aerials of June 2024 and the orthophoto of 2025 (+-.3 m). GUESSED: windows of the sides that look south, everything below 19 m, all doors (the hospital's own map of 2003
puts the entrance at the north end of the west wing and the emergency entrance at the north projection)."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.mesh import prism_mesh
from centre_hospital import level, pad, rect, run
from centre_clinic_b import rim
import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union

BRICK, BT, CREAM, ROSE, RT, DARK, GRAV = "brick_buff", 104, "stucco_cream", "roof_metal_red", 160, "bronze_dark", "roof_gravel"
TOP, WALK, EAVE, RIDGE, DECK = 40.15, 39.1, 40.0, 43.0, 43.2       # parapet, gutter walk behind it, foot and head of the rose rims, high flat roofs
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
    w = run(b, RING, TOP, mat=BRICK, tint=BT, name="wings", shadow=False); b.shadow(*prism_mesh(np.array(CORE), 12, TOP)); w.zone(-9, 22.72, "cast_stone", tint=134)
    two = lambda f, us, rows, d=.875: [f.grid(SINGLE, rows, [u + s * d for u in us for s in (-1, 1)], rooms=1)]
    A, S = ROWS, ROWS[:3]; U = ROWS[:2]
    two(w[0], (3.1, 9.2, 15.3), S); two(w[1], (4.4, 10.6, 16.6), U); two(w[2], (5.08,), U); two(w[3], (2.55, 10.1), U, 1.05); two(w[5], (3.25,), S); two(w[6], (4.0, 11.3, 18.6), S); two(w[8], (4.6, 12.0), S)
    two(w[11], (4.0, 10.3, 16.4), S); two(w[12], (4.0, 11.0, 18.0), S); w[13].grid(SINGLE, A[:3], [2.0]); w[15].grid(Window(2.1, 2.1, Fixed(2, 1, .05), depth=.13, frame=.06, mat=DARK, sill=dict(h=.12, out=.05, ext=.06, mat="cast_stone"), use="hall"), A, [1.85, 4.75])
    two(w[17], (3.2,), A[:4]); two(w[18], (7.45,), A[:4]); w[19].grid(SINGLE, A[:4], [1.6, 5.9]); two(w[20], (1.55,), A[:4], .9); w[20].grid(SINGLE, A[:4], [7.9]); w[25].grid(SINGLE, A, [3.3]); two(w[26], (7.1,), A, .9); two(w[28], (6.5,), S, .9); two(w[28], (14.15,), S)
    two(w[30], (5.3,), S); two(w[30], (12.5, 19.8 - .6), A); w[34].grid(WIDE, A, [1.55, 5.25, 8.95]); w[36].grid(SINGLE, A, [1.9]); w[48].grid(WIDE, A, [2.1, 5.6, 9.3]); two(w[50], (7.1, 14.4), A); two(w[53], (3.25,), S)
    for f, us in ((w[34], (1.55, 5.25, 8.95)), (w[48], (2.1, 5.6, 9.3)), (w[50], (6.2, 8.0, 13.5, 15.3)), (w[26], (6.2, 8.0)), (w[36], (1.9,)), (w[41], (1.8, 5.9))): f.row(LOW, 15.75, us)
    # centre of the west front: two bands of glass per storey, spandrels between them, a pale fin
    f = w[51]
    for u in (2.45, 8.8):
        [f.put(Curtain(4.4, 2.1, 3, 1, mat=DARK, glass="glass_window", cap=(.06, .05), hcap=(.06, .05), depth=.16, use="lobby"), u, z) for z in S + (22.85,)]
        for z0, z1 in ((25.0, 26.55), (28.75, 30.4), (32.6, 34.2)): f.put(Panel(4.4, z1 - z0, "paint_bluegrey", .05), u, z0)
    with f.on(5.7, 23.2) as p: p.box(-.35, .35, -.75, .02, 0, 17.6, CREAM, skip="B", lod=ALL)
    for x in (13.0, 18.0):                                         # ducts on the court side with white caps
        with w[30].on(26.9 - x, 23.0) as p: p.box(-.55, .55, -.62, .02, 0, 17.9, BRICK, skip="BD", tint=BT, lod=ALL); p.box(-.68, .68, -.75, .02, 17.9, 18.3, "paint_white", skip="B", lod=MID)
    # cornice in two steps, belt over the base
    w.band(36.45, Profile(0, 0).to(.12, .04).to(.22, .16).to(.22, 1.2).to(.30, 1.28).to(.30, 1.45).to(0, 1.47), CREAM); w.band(37.92, P.band(.18, .05), "paint_umber", lod=FINE)
    w.band(38.1, Profile(0, 0).to(.30, .03).to(.42, .20).to(.42, 1.35).to(.55, 1.5).to(.62, 1.75).to(.62, 2.05).to(0, 2.05), CREAM); w.band(22.72, P.belt(.32, .10), "cast_stone", tint=140)
    for i, wd in ((34, 10.5), (15, 6.6), (23, 7.4), (9, 3.4)): pediment(b, w[i], wd)
    return w


def mitre(ring, d):
    """Ring moved inward by d with the same number of corners, also where the kit's offset would drop some."""
    p = np.array(ring, float); e = np.roll(p, -1, 0) - p; e /= np.hypot(*e.T)[:, None]; n = np.c_[-e[:, 1], e[:, 0]]; m = n + np.roll(n, 1, 0); return p + m * (d / (m * n).sum(1))[:, None]


def sheet(b, area, z, mat, tint, lod):
    """Flat areas of any outline, with holes, at one height."""
    for g in getattr(area, "geoms", [area]):
        if g.area > .3: level(b, np.array(g.exterior.coords)[:-1], z, mat, tint=tint, lod=lod, holes=[[(*p, z) for p in np.array(h.coords)[:-1]] for h in g.interiors])


def pediment(b, f, L):
    """Low cream gable over the cornice with a round dark opening, a small rose roof behind it."""
    h = 2.15 if L > 5 else 1.5; a = L / 2 + .62
    with f.on(f.L / 2, TOP) as p:
        p.plate([(-a, -.02), (a, -.02), (a, .22), (0, h), (-a, .22)], .5, CREAM, lod=ALL)
        t = np.linspace(0, 2 * np.pi, 13)[:-1]; r = .62 if L > 5 else .42; p.plate([(r * np.cos(x), r * np.sin(x) - .28) for x in t], .66, "paint_umber", lod=MID); p.plate([(r * .74 * np.cos(x), r * .74 * np.sin(x) - .28) for x in t], .70, "glass_dark", lod=FINE)
        for s in (-1, 1): q = [(s * (a + .1), -.72, .16), (0, -.72, h + .02), (0, -.72, h + .26), (s * (a + .1), -.72, .40)]; k = [(x, .1, z) for x, _, z in q]; p.poly(q if s < 0 else q[::-1], CREAM, lod=MID); p.quad(*([q[3], q[2], k[2], k[3]] if s < 0 else [q[2], q[3], k[3], k[2]]), CREAM, lod=MID); p.quad(*([k[0], k[1], q[1], q[0]] if s < 0 else [k[1], k[0], q[0], q[1]]), CREAM, lod=FINE)
        d = min(4.5, L * .7)
        for s in (-1, 1): q = [(s * a, 0, .2), (0, 0, h), (0, d, h), (s * a, d, .2)]; p.poly(q if s < 0 else q[::-1], ROSE, tint=RT)


def roofs(b):
    """Gutter walk behind the parapet, steep rose rims, flat roofs inside them, two of them high."""
    q = np.array(RING); i = mitre(q, .35); n = len(q)
    for a in range(n): c = (a + 1) % n; b.quad((*q[a], TOP), (*q[c], TOP), (*i[c], TOP), (*i[a], TOP), CREAM, lod=MID); b.quad((*i[c], WALK), (*i[a], WALK), (*i[a], TOP), (*i[c], TOP), CREAM, lod=MID)
    C = np.array(CORE); o, m = mitre(C, 2.3), mitre(C, 5.8); skip = CORE.index((27.65, 34.8)); outer, inner = Polygon(o).buffer(0), Polygon(m).buffer(0); full = Polygon(RING).buffer(0)
    sheet(b, full.buffer(-.34).difference(outer.buffer(-.2)), WALK, GRAV, 104, MID); sheet(b, full, TOP - .05, GRAV, 104, FAR)
    for a in range(len(C)):
        c = (a + 1) % len(C)
        if a == skip: continue
        b.quad((*o[a], WALK), (*o[c], WALK), (*o[c], EAVE), (*o[a], EAVE), CREAM, lod=MID); b.quad((*o[a], EAVE), (*o[c], EAVE), (*m[c], RIDGE), (*m[a], RIDGE), ROSE, tint=RT)
        for v, w_ in ((c, (a + 1) % len(C) == skip), (a, a == (skip + 1) % len(C))):       # open ends of the rims at the inner corner of the court
            if w_: e = [(*o[v], WALK), (*o[v], EAVE), (*m[v], RIDGE), (*m[v], WALK)]; b.poly(e, CREAM, lod=MID); b.poly(e[::-1], CREAM, lod=MID)
    high = unary_union([Polygon([B(-14, 3), B(9, 3), B(9, 23.5), B(-14, 23.5)]), Polygon(rect(36, 48, 14, 31.5)), Polygon(rect(43.2, 72, 31.5, 48))]).intersection(inner); low = inner.difference(high.buffer(.01))
    sheet(b, high, DECK - .25, GRAV, 104, ALL); sheet(b, low, WALK, GRAV, 104, MID)
    for g in getattr(low, "geoms", [low]):                         # inner faces of the rims toward the low roofs
        r = np.array(g.exterior.coords)[:-1]; r = r if Polygon(r).exterior.is_ccw else r[::-1]
        for a in range(len(r)): c = (a + 1) % len(r); b.quad((*r[c], WALK), (*r[a], WALK), (*r[a], RIDGE), (*r[c], RIDGE), "stucco_tan", lod=MID)
    # penthouse with a rose tent roof, ventilators and other plant
    p = rect(3.6, 20.4, 16.2, 29.6); h = run(b, p, 43.4, WALK, mat=CREAM, name="penthouse", shadow=False, collide=False); h.band(42.75, P.belt(.65, .14), CREAM); b.roof(p, z=43.4, pitch=24.5, mat=ROSE, overhang=.45, tint=RT, tiles=False, caps=False, walls=h).eaves(h, mat="paint_cream", drop=.18)
    for k, u in ((0, 5.0), (0, 11.5), (3, 6.7)): h[k].put(Panel(2.4, 1.4, "louver", .06), u, 40.4)
    for x0, x1, y0, y1, z0, z1, mt in ((12.6, 19.4, 11.6, 14.4, WALK, 41.6, "metal_panel_light"), (36.4, 40.6, 36.0, 39.6, WALK, 41.0, "hvac"), (35.0, 37.4, 47.0, 50.4, WALK, 40.7, "hvac"), (38.6, 41.4, 53.0, 56.2, WALK, 40.9, "hvac"), (8.0, 12.0, 34.0, 38.0, WALK, 41.8, "metal_panel_light"), (14.5, 17.0, 36.5, 39.0, WALK, 40.6, "hvac"), (52.0, 54.6, 40.0, 42.6, DECK - .25, 44.3, "hvac"), (58.6, 60.4, 40.4, 42.2, DECK - .25, 44.0, "hvac"), (57.0, 61.0, 5.6, 8.0, WALK, 40.6, "hvac")):
        b.box(x0, x1, y0, y1, z0, z1, mt, skip="D", lod=ALL if (x1 - x0) * (y1 - y0) > 10 else MID)
        if mt == "hvac": b.box(x0 - .01, x1 + .01, y0 - .01, y1 + .01, z0 + .35, z0 + .9, "louver", skip="TD", lod=FINE)


def low(b, path, close, top, name, mat=CREAM, roof=GRAV, tint=None, par=.3):
    """Low flat-roofed piece at the foot of the wings: walls along the open path, roof up to the wings behind it."""
    w = run(b, path, top + par, mat=mat, tint=tint, closed=False, name=name, shadow=False); rim(b, path, top + par, top, .3, mat, tint=tint if tint is not None else 128); r = [*path, *close]; level(b, r, top, roof, tint=104); b.shadow(*prism_mesh(np.array(r), 9, top + par)); return w


def foot(b, w):
    """Low roofs: terrace in the south, porch at Clifton Road, court between the wings, emergency yard, inner court in the east."""
    g = lambda f, u, d=.7: float(b.ground(*f.point(u, d))) + .03
    sq = Window(1.6, 1.9, Fixed(2, 1, .05), depth=.15, frame=.06, mat=DARK, sill=dict(h=.12, out=.05, ext=.06, mat="cast_stone"), use="office"); steel = lambda k="exit": Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind=k, use="stair")
    # terrace
    t = low(b, [(1.04, 22.6), (-1.1, 22.6), (-6.6, 14.0), (-6.6, -1.3), (60.0, -1.3), (60.0, 4.69)], [(39.7, 4.69), (39.7, 4.0), (25.36, 4.0), (25.36, 4.39), (6.9, 4.39), (6.9, 9.0), (3.6, 10.0), (3.6, 16.5), (1.04, 16.5)], 23.0, "terrace"); s, ws, dg = t[3], t[2], t[1]; t.band(23.0, P.belt(.32, .12), CREAM); t.zone(-9, 14.0, "cast_stone", tint=118)
    us = [3.3 + 4.62 * k for k in range(14)]; s.grid(sq, (18.8,), us, rooms=1); s.grid(sq, (14.95,), [u for u in us if g(s, u) < 13.9], rooms=1); ws.grid(sq, (18.8, 15.4), [3.0, 7.65, 12.3], rooms=1); dg.grid(sq, (18.8,), [2.6, 7.4])
    for u in (10.4, 33.3, 56.6): s.put(steel(), u, g(s, u)); [p.wall_light("pack") for p in [s.on(u, g(s, u) + 2.75).__enter__()]]
    # raised court between two wings in the south
    c = run(b, [(25.36, 4.0), (35.52, 4.0)], 27.2, 22.9, mat=CREAM, closed=False, name="court wall", shadow=False, collide=False); rim(b, [(25.36, 4.0), (35.52, 4.0)], 27.2, 26.9, .3, CREAM); level(b, [(25.36, 4.0), (35.52, 4.0), (35.52, 24.9), (25.36, 24.9)], 26.9, GRAV, tint=104); c[0].grid(sq, (24.2,), [2.2, 5.08, 7.9])
    # porch at Clifton Road, its door where the footway arrives
    r = low(b, [(-.4, 31.8), (-11.5, 32.7), (-11.6, 22.8), (1.04, 22.6)], [(1.04, 29.2)], 19.16, "porch"); f = r[1]; r.band(18.55, P.belt(.62, .16), CREAM); lf = Leaf("g", (), stile=.08, handle="long"); u = f.u_of(-11.55, 27.80); FL = 15.02
    f.put(Curtain(5.6, 2.9, [.27, .5, .73], [.76], mat=DARK, glass="glass_curtain", cap=(.07, .08), hcap=(.07, .06), depth=.14, use="lobby", doors={1: lf, 2: lf}), u, FL, floor=FL)
    with f.on(u, 18.2) as p: p.canopy(6.4, 2.2, .24, CREAM, rods=0)
    for q, v in ((r[0], 3.0), (r[0], 7.6), (r[2], 3.0), (r[2], 7.6)): q.put(sq, v, 16.05, floor=FL)
    # court between the west and the centre wing, the old entrance on the north drive
    n = low(b, [(27.65, 55.2), (18.5, 55.2), (18.5, 44.05)], [B(26.9, 24.55), (27.65, 34.8)], 22.85, "north court"); f = n[0]; n.band(22.3, P.belt(.6, .16), CREAM); u = f.u_of(24.35, 55.2)
    f.put(Curtain(6.0, 3.1, [.2, .4, .6, .8], [.74], mat=DARK, glass="glass_curtain", cap=(.07, .08), hcap=(.07, .06), depth=.14, use="lobby", doors={2: lf}), u, 15.08, floor=15.08); f.put(Curtain(6.0, 1.9, 5, 1, mat=DARK, glass="glass_window", cap=(.06, .05), hcap=(.06, .05), depth=.14, use="lobby"), u, 18.95); n[1].grid(sq, (18.8, 15.9), [2.8, 7.2])
    with f.on(u, 18.3) as p: p.canopy(6.8, 2.6, .24, CREAM, rods=0)
    # emergency yard in the north-east, shutters on the north drive
    y = low(b, [(70.6, 49.96), (73.6, 49.96), (73.6, 66.5), (48.31, 69.0), (48.31, 67.62)], [(48.31, 57.6), (56.4, 49.96)], 19.16, "emergency yard"); f = y[2]; y.band(18.55, P.belt(.62, .16), CREAM)
    shut = lambda wd, h: Door(wd, h, leaves=1, leaf=Leaf("p" * 9, tuple((k + 1) / 9 for k in range(8)), handle=None, hardware=False, stile=.04, kick=.0), mat="metal_panel_light", frame=.08, depth=.2, kind="dock", reader=False)
    zg = max(g(f, u) for u in (5.0, 20.0)); [f.put(shut(3.4, 2.95), u, g(f, u)) for u in (4.4, 9.2, 14.0)]; f.put(steel("service"), 18.2, g(f, 18.2)); f.put(sq, 21.6, zg + .95)
    for u in (6.8, 11.6, 18.2):
        with f.on(u, g(f, u) + 3.05) as p: p.wall_light("pack")
    # emergency entrance in the foot of the north projection
    e = w[23]; z = g(e, 3.7); e.put(Curtain(4.6, 2.9, [.27, .5, .73], [.76], mat=DARK, glass="glass_curtain", cap=(.07, .08), hcap=(.07, .06), depth=.14, use="lobby", doors={1: lf, 2: lf}), 3.7, z, floor=z)
    with e.on(3.7, z + 3.1) as p: p.canopy(6.2, 3.2, .3, CREAM, rods=0)
    x0, x1, y0, y1 = 39.2, 45.0, 70.6, 73.6; pad(b, [(x, y, float(b.ground(x, y)) + .035) for x, y in ((x0, y0), (x0, y1), (x1, y1), (x1, y0))][::-1], "walk_concrete", .4)
    # inner court in the east
    low(b, [(68.6, 8.99), (68.6, 32.91)], [(48.73, 32.91), (48.73, 12.4), (50.8, 12.4), (50.8, 8.99)], 23.1, "east court")
    for ring in PAVING: b.paving.append(ring)
    for x, y_, z_ in ((*B(-5, -.6), 18.4), (42.1, 72.4, 17.9)): b.mark("light", x, y_, z_, light="spot")


# footways that already lead to the two old doors in the ground of the campus
PAVING = [[[325.56, 371.17], [323.59, 371.99], [321.56, 373.58], [319.61, 375.21], [317.7, 376.97], [316.49, 378.27], [315.4, 379.78], [314.27, 381.76], [313.27, 382.4], [314.34, 384.55], [316.07, 383.34], [317.46, 381.0], [318.86, 379.24], [320.58, 377.56], [322.45, 375.97], [324.36, 374.41], [325.44, 373.6], [327.9, 373.9], [327.9, 371.1]],
          [[361.6, 402.3], [361.26, 404.41], [360.13, 406.62], [358.98, 408.82], [357.82, 411.02], [356.66, 413.22], [355.5, 415.42], [356.56, 415.98], [357.72, 413.78], [358.88, 411.58], [360.04, 409.38], [361.2, 407.17], [362.33, 404.95], [363.9, 402.5], [364.0, 401.0], [361.7, 400.95]]]


def build():
    b = Building("egleston-west", "Former children's hospital, west block", osm=["way/51313248"], origin=(340, 345), angle=1.6, floors=(14.15, 18.0, 22.05, 25.75, 29.6, 33.4)); b.thrift = "far"; b.paving = getattr(b, "paving", [])
    w = wings(b); roofs(b); foot(b, w)
    b.note("egleston-west: windows of the sides that look south, all openings below 19 m and all doors are guesses; the two entrances stand where the hospital's own map of 2003 and the footways of the campus put them. The house has been closed since September 2024, so it carries no name.")
    b.note("egleston-west: the shape of the small roofs behind the gables and the plant on the flat roofs are simplified from two aerials.")
    return b


if __name__ == "__main__": build().save(budget=(50000, 8500, 1500), check="--check" in sys.argv)
