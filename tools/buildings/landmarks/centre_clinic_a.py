"""Emory Clinic, Building A, on Clifton Road: a long white house with thin tiled eaves round flat roofs, a bay with a balustrade in the middle of its street front, a taller
middle block behind it and, on the east, a glass lobby bent round a turning circle under white sails. Way 51302619.

Frame: x to the east, y to the north (0.9 degrees off the compass), z height minus 280 m. The street front looks to -x.
MEASURED: all roofs, eaves, the lobby and the sails from the lidar of 2018 (+-.1 m); windows of the street front from the orthophoto of 2025 and a photograph of 1959 (+-.2 m), of the
north and east sides from three aerial photographs of June 2024 (+-.3 m); lift tower, south front of the middle block and lobby from the design picture clinic/003.
The glass bridge on the south side of the lobby (everything between 13.7 and 19.2 m there) belongs to `clinic-skyway`."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.mesh import prism_mesh, unit
from centre_hospital import MEMB, level, rect, run
import numpy as np

W, BASE, TILE, SOFF, FR, GREY = "stucco_bright", "concrete_white", "roof_tile", "paint_umber", "paint_white", "aluminium"
EAVE, FLAT, F = 22.35, 23.95, (8.05, 11.55, 14.95, 18.35)       # eave and flat roof of the wings; their floors
XW, XE, YS, YN = 6.83, 28.07, 7.38, 96.72                      # walls of the wings
SASH = Window(.9, 1.6, Sash(1, 1, 1), depth=.13, frame=.06, mat=FR, sill=dict(h=.07, out=.04, mat=W), use="office")
SILLS = (9.5, 12.7, 16.2, 19.6)
N_PAIRS = (65.75, 71.25, 76.7, 82.2, 87.75, 93.3)              # middles of the pairs, the two windows stand .95 m to the left and right
S_PAIRS = (38.05, 32.6, 27.05, 21.6, 16.15, 10.6)
C, G, R0 = np.array([78.63, 26.47]), np.array([78.5, 26.35]), 23.15   # middle of the sails; middle and radius of the curved glass front
PAVE, YARD = 10.40, 13.92                                      # threshold of the lobby; yard behind the building
EDGE, PARA = 46.05, 11.64                                      # north edge of the walk under the sails, a wall above the garden of the Winship Institute; top of its parapet
SKY = [(48.9, 9.58), (48.73, -1.37), (50.16, -2.89), (55.56, -3.42), (73.55, 2.3)]   # where the roof of the glass bridge begins
arc = lambda r, a: (C[0] + r * np.cos(np.radians(a)), C[1] + r * np.sin(np.radians(a)))
cur = lambda r, a: (G[0] + r * np.cos(np.radians(a)), G[1] + r * np.sin(np.radians(a)))


def pairs(f, ys, rows, axis=1, gap=.95, win=SASH, skip=lambda y, k: False, floors=F):
    """Pairs of windows at coordinates ys along a wall, in the given storeys."""
    for k in rows:
        for y in ys:
            for s in (-gap, gap):
                if skip(y + s, k): continue
                u = f.u_of(*((f.a[0], y + s) if axis else (y + s, f.a[1]))); f.put(win, u, SILLS[k], use="office", floor=floors[k], room=int(y * 3) + 50 * k)


def tiled(b, ring, z, pitch, to, w, gables=(), name=None):
    """Thin eave, strip of tiles, flat roof behind it."""
    r = b.roof(ring, z=z, stages=[stage(pitch=pitch, to=to)], deck=MEMB, gables=gables, mat=TILE, name=name, tiles=dict(on=True, seg=3)); r.eaves(w, slope=False, mat=SOFF, drop=.17, far_mat=SOFF); r.gutter(P.gutter(.11, .11), "copper_brown", edges=[k for k in range(len(ring)) if k not in gables]); return r


def wings(b):
    """The two wings, the raised block between them and the bay in front."""
    s = run(b, [(XW, YS), (XE, YS), (XE, 44.6), (XW, 44.6)], EAVE - .17, mat=W, name="south wing"); n = run(b, [(XW, 52.2), (XE, 52.2), (XE, YN), (XW, YN)], EAVE - .17, mat=W, name="north wing")
    tiled(b, [(5.63, 6.18), (29.27, 6.18), (29.27, 44.6), (5.63, 44.6)], EAVE, 33, FLAT, s, gables=[2], name="south wing"); tiled(b, [(5.63, 52.2), (29.27, 52.2), (29.27, 97.92), (5.63, 97.92)], EAVE, 33, FLAT, n, gables=[0], name="north wing")
    m = run(b, [(16.7, 52.3), (5.55, 52.3), (5.55, 43.7), (16.7, 43.7)], 26.45, mat=W, closed=False, name="raised block", shadow=False, collide=False); run(b, [(16.7, 43.7), (16.7, 52.3)], 26.45, 23.0, mat=W, closed=False, shadow=False, collide=False, name="raised block, back")
    k = b.walls(rect(5.55, 16.7, 43.7, 52.3), 26.45, 26.3, W, name="under the raised roof", shadow=False, collide=False); tiled(b, rect(4.35, 17.9, 42.5, 53.5), 26.6, 29.5, 28.2, k, name="raised roof"); b.shadow(*prism_mesh(np.array(rect(4.35, 17.9, 42.5, 53.5)), 22, 27.6))
    # street front
    for f, P_, one in ((s[3], S_PAIRS, 42.6), (n[3], N_PAIRS, None)):
        pairs(f, P_, (0, 1, 2, 3), skip=lambda y, q: q == 0 and y > 80 or 44 < y < 61.5)
        if one: [f.put(SASH, f.u_of(f.a[0], one), v, use="stair", floor=F[q]) for q, v in enumerate(SILLS)]
    for f in (s[0], n[2]): pairs(f, (11.4, 21.2) if f is s[0] else (12.2, 22.6), (1, 2, 3), axis=0)
    pairs(s[0], (11.4,), (0,), axis=0)
    # toward the yard and the lobby
    pairs(n[1], (70.35, 75.95, 81.45, 86.95, 92.55), (0, 1, 2, 3)); pairs(s[1], (9.75, 15.25, 20.8), (2, 3))
    belt = P.belt(.6, .035); [w.band(11.8, belt, W, sides=sd, lod=MID) for w, sd in ((s, [s[0], s[3]]), (n, [n[2], n[3]]))]
    for f, a in ((s[3], .3), (n[3], .3), (s[0], .3)):
        for u in ((.35, f.L - .35) if f is s[0] else (.35,) if f is n[3] else (f.L - .35,)):
            with f.on(u, 0) as p: x = float(b.ground(*f.point(u, .2))); p.pipe([(0, -.95, EAVE - .3), (0, -.1, EAVE - 1.2), (0, -.1, x + .25), (0, -.22, x + .1)], .045, FR, lod=MID)
    return s, n


def bay(b):
    """Projecting bay: four storeys, corner strips, cornice, balustrade with short panels, the door under its blue awning."""
    x0, y0, y1 = .5, 45.98, 60.32; w = run(b, [(XW + .1, y1), (x0, y1), (x0, y0), (XW + .1, y0)], 22.1, mat=W, closed=False, name="bay"); f = w[1]; o = .12
    b.shadow(*prism_mesh(np.array(rect(x0, XW, y0, y1)), 6, 22.4))
    B = Window(1.1, 1.6, Sash(1, 1, 1), depth=.16, frame=.06, mat=FR, sill=dict(h=.08, out=.05, mat=W), use="office")
    for k in (1, 2, 3):
        for y in (48.6, 52.0, 55.8): f.put(B, f.u_of(x0, y), SILLS[k], use="office", floor=F[k], room=700 + k)
        for g in (w[0], w[2]): g.put(B, g.u_of(2.2, g.a[1]), SILLS[k], use="office", floor=F[k], room=710 + k)
    f.put(B, f.u_of(x0, 48.6), SILLS[0], use="lobby", floor=F[0])
    z = 7.937; f.put(Door(2.0, 2.45, leaves=2, leaf=Leaf("g", (), stile=.08, handle="long"), side=0, transom=.3, mat=GREY, depth=.2, use="lobby", button=True), f.u_of(x0, 54.1), z); f.put(Window(1.5, 1.85, Fixed(2, 1), depth=.18, frame=.06, mat=GREY, use="lobby"), f.u_of(x0, 57.4), z + .62)
    b.box(-2.6, x0, 52.6, 55.6, z - .5, z, "walk_concrete", skip="DB", collide=True); b.paving.append(np.round(b.campus(np.array([(-2.6, 53.0), (-2.6, 55.2), (-8.6, 55.2), (-8.6, 53.0)], float)), 2).tolist())
    e = run(b, [(XW + .1, y0), (XW + .1, 52.2)], 22.42, mat=W, closed=False, name="bay, side of the court", shadow=False)[0]; [e.put(SASH, 3.1, SILLS[k], use="stair", floor=F[k]) for k in (0, 1, 2, 3)]
    # corner strips, string lines, cornice
    for g, us in ((f, (.55, f.L - .55)), (w[0], (w[0].L - .55,)), (w[2], (.55,))):
        for u in us:
            with g.on(u, 0, lod=MID) as p: p.box(-.4, .4, -.05, 0, 12.4, 21.55, W, skip="DB")
    for v, h, out in ((11.8, .6, .05), (15.05, .16, .035), (18.45, .16, .035)): w.band(v, P.belt(h, out), W, lod=MID)
    w.band(21.6, Profile(0, 0).to(.05, 0).to(.05, .12).to(.16, .2).to(.30, .26).to(.34, .3).to(.34, .44).to(0, .5), W)
    # balustrade: low wall with piers and open panels
    path = np.array([(XW - .1, y1 + .02), (x0 - .02, y1 + .02), (x0 - .02, y0 - .02), (XW - .1, y0 - .02)]); inner = np.array([(XW - .1, y1 - .28), (x0 + .28, y1 - .28), (x0 + .28, y0 + .28), (XW - .1, y0 + .28)]); level(b, [inner[i] for i in (0, 1, 2, 3)], 21.44, MEMB)
    for (z0_, z1_, mat) in ((22.1, 22.42, W), (23.08, 23.28, W)):
        for i in range(3):
            a, c, d, e = path[i], path[i + 1], inner[i + 1], inner[i]; b.quad((*a, z0_), (*c, z0_), (*c, z1_), (*a, z1_), mat); b.quad((*d, z0_ - (.7 if z0_ < 22.2 else 0)), (*e, z0_ - (.7 if z0_ < 22.2 else 0)), (*e, z1_), (*d, z1_), mat); b.quad((*a, z1_), (*c, z1_), (*d, z1_), (*e, z1_), mat)
            if z0_ > 23: b.quad((*c, z0_), (*a, z0_), (*e, z0_), (*d, z0_), mat, lod=MID)
    for i, n_ in ((0, 3), (1, 5), (2, 3)):
        a, c = path[i], path[i + 1]; L = np.hypot(*(c - a)); d = (c - a) / L; ang = float(np.degrees(np.arctan2(d[1], d[0])))
        for j in range(n_ + 1):
            u = L * j / n_; g0, g1 = max(u - .3, 0), min(u + .3, L)
            with b.at(*(a + d * (g0 + g1) / 2), 22.42, rot=ang) as p: p.box(-(g1 - g0) / 2, (g1 - g0) / 2, 0, .28, 0, .66, W, skip="DT")
        with b.at(*((a + c) / 2), 22.42, rot=ang, lod=MID) as p:  # vertical bars between the piers
            for j in range(n_):
                m = -L / 2 + L * (j + .5) / n_; k = int((L / n_ - .6) / .32)
                for q in range(k): u = m + (q - (k - 1) / 2) * .32; p.box(u - .055, u + .055, .08, .2, 0, .66, W, skip="DT")
    # blue awning over the door
    with f.on(f.u_of(x0, 55.3), 10.35) as p:
        a, d, h = 2.6, 1.7, 1.05; p.quad((-a, -d, .28), (a, -d, .28), (a, 0, h), (-a, 0, h), "paint_hospital"); p.quad((a, -d, .26), (-a, -d, .26), (-a, 0, h - .03), (a, 0, h - .03), "paint_hospital", lod=MID); p.quad((-a, -d, 0), (a, -d, 0), (a, -d, .28), (-a, -d, .28), "paint_hospital"); p.quad((a, -d + .01, 0), (-a, -d + .01, 0), (-a, -d + .01, .28), (a, -d + .01, .28), "paint_hospital", lod=MID)
        for sx in (-1, 1): t = [(sx * a, 0, 0), (sx * a, -d, 0), (sx * a, -d, .28), (sx * a, 0, h)]; p.poly(t if sx < 0 else t[::-1], "paint_hospital"); p.poly([(x - sx * .01, y, z_) for x, y, z_ in (t[::-1] if sx < 0 else t)], "paint_hospital", lod=MID); p.pipe([(sx * (a - .06), -d + .05, .05), (sx * (a - .06), 0, .05)], .02, GREY, lod=FINE)
        p.mark("light", 0, -.9, .1, light="spot")


def top(b, ring, z, rim=.15, mat=MEMB, edge=GREY, back=W):
    """Flat roof behind a low edge: the edge lies at z, the roof `rim` lower."""
    q = offset_ring(np.array(ring, float), -.22); n = len(ring); level(b, q, z - rim, mat, lod=FINE); level(b, ring, z, mat, lod=COARSE)
    for i in range(n): j = (i + 1) % n; b.quad((*ring[i], z), (*ring[j], z), (*q[j], z), (*q[i], z), edge, lod=FINE); b.quad((*q[j], z - rim), (*q[i], z - rim), (*q[i], z), (*q[j], z), back, lod=FINE)


def side(w, axis, v):
    """The longest wall of a run that lies on x = v or y = v."""
    return max((f for f in w.sides if abs(f.a[axis] - v) < .02 and abs(f.e[axis] - v) < .02), key=lambda f: f.L)


def middle(b):
    """Taller middle block with wide windows in its top storey, plant storey, lift tower with its half-round bay, stair head, the little tiled pyramid and the glass dome."""
    z = 25.84; 
    P1 = [(31.0, 28.05), (31.0, 24.7), (46.9, 24.7)]; P2 = [(46.9, 34.6), (44.9, 34.6), (44.9, 41.04), (47.9, 44.04), (64.13, 44.04), (64.13, 48.48), (73.72, 48.48), (73.72, 66.34), (27.85, 66.34)]; up = [(27.85, 66.34), (27.85, 55.4), (17.1, 55.4), (17.1, 28.05), (31.0, 28.05)]
    lo = run(b, P1, z, mat=W, closed=False, name="middle block, south"); m = run(b, P2, z, mat=W, closed=False, name="middle block"); run(b, up, z, 23.3, mat=W, closed=False, name="middle block above the wings", shadow=False, collide=False); ring = P1 + P2 + up[1:-1]; top(b, ring, z); b.shadow(*prism_mesh(np.array(ring), 6, z))
    TOP = Window(1.7, 1.75, Fixed(2, 1, .05), depth=.16, frame=.06, mullion=.06, mat=GREY, use="office"); fl = (14.6, 18.0, 21.95); hz = (15.5, 18.9, 22.85); row = lambda f, xs, k, v=None: [f.put(SASH, f.u_of(x, f.a[1]) if abs(f.dir[0]) > .5 else f.u_of(f.a[0], x), hz[k] if v is None else v, use="office", floor=fl[k], room=int(x * 3)) for x in xs]; wide = lambda f, xs: [f.put(TOP, f.u_of(x, f.a[1]) if abs(f.dir[0]) > .5 else f.u_of(f.a[0], x), hz[2], use="office", floor=fl[2]) for x in xs]
    north, east, corner, south, court, high = side(m, 1, 66.34), side(m, 0, 73.72), side(m, 1, 48.48), side(m, 1, 44.04), side(m, 0, 44.9), side(lo, 1, 24.7)
    wide(north, [31.55 + 2.72 * k for k in range(16)]); wide(east, [50.6 + 2.75 * k for k in range(6)]); wide(south, (50.0, 52.75, 55.5, 58.25, 61.0)); wide(corner, (68.9, 71.6)); row(corner, (66.0,), 2, 23.0); row(corner, (66.0,), 1)
    for k in range(7): x = 33.0 + 5.45 * k; row(north, (x - .98, x + .98), 1); x > 43.5 and row(north, (x - .98, x + .98), 0)
    for y in (53.0, 58.0, 63.0): row(east, (y - .98, y + .98), 1); row(east, (y - .98, y + .98), 0)
    for x in (50.4, 55.2, 60.0): row(south, (x - .8, x + .8), 1)
    row(corner, (70.0, 71.6), 1); [row(court, (37.6, 39.4), k) for k in (0, 1)]; row(court, (38.6,), 2, 23.3); [row(high, (39.6, 41.5, 44.0), k) for k in (0, 1)]; row(high, (41.5, 44.0), 2, 23.1)
    for v, h, out in ((22.3, .3, .07), (24.86, .3, .09), (25.5, .34, .12)): m.band(v, P.belt(h, out), W, sides=[north, east, corner, south], lod=MID)
    # east end of the narrow court between the two wings, and the underside of the storey that bridges it
    e = run(b, [(XE, 52.2), (XE, 44.6)], 23.32, mat=W, closed=False, name="end of the west court", shadow=False)[0]; [e.put(SASH, u, h, use="stair", floor=g, room=int(u)) for u in (2.3, 5.3) for h, g in zip(SILLS, F)]; b.quad((17.1, 52.2, 23.3), (XE, 52.2, 23.3), (XE, 44.6, 23.3), (17.1, 44.6, 23.3), W, lod=MID)
    # plant storey, one step lower in its south-west corner
    ring = [(35.45, 54.7), (57.35, 54.7), (57.35, 48.53), (66.6, 48.53), (66.6, 64.35), (35.45, 64.35)]; w = run(b, ring, 30.48, z - .3, mat=W, name="plant storey", collide=False); top(b, ring, 30.48); s = rect(52.6, 57.35, 52.8, 54.7); run(b, s, 28.45, z - .3, mat=W, name="step of the plant storey", collide=False, shadow=False); level(b, s, 28.45, MEMB)
    w[0].row(Window(2.2, 1.6, Louver(.11), depth=.08, mat=GREY), 27.4, [4.0, 9.0, 14.0], use="stair"); w[5].put(Window(1.6, 1.3, Louver(.11), depth=.08, mat=GREY), 5.0, 27.4, use="stair"); w[1].put(Door(1.0, 2.1, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="service", mark=False), 3.6, z - .1)
    # lift tower and the half-round bay on its east side
    T2 = rect(46.8, 53.4, 24.85, 34.6); hi = run(b, T2, 30.2, 13.6, mat=W, name="lift tower", collide=False); top(b, T2, 30.2, .28); south, east = side(hi, 1, 24.85), side(hi, 0, 53.4)
    a = np.radians(np.linspace(-90, 90, 13))
    with b.at(53.3, 29.65, 0) as p: p.revolve(Profile(1.65, 17.2).to(1.65, 25.12).to(1.45, 25.12).to(1.45, 24.92), W, n=(24, 12, 8), arc=(-90, 90), caps=False)
    level(b, [(53.3, 28.1), *[(53.3 + 1.5 * np.cos(q), 29.65 + 1.5 * np.sin(q)) for q in a], (53.3, 31.2)], 24.93, MEMB, lod=MID); level(b, [(53.3, 28.0), *[(53.3 + 1.65 * np.cos(q), 29.65 + 1.65 * np.sin(q)) for q in a[::4]], (53.3, 31.3)], 25.12, MEMB, lod=FAR)
    for v in (20.25, 23.85):  # single windows, a little turned to the south
        with b.at(53.3, 29.65, v, rot=82) as p:
            with p.at(0, -1.63, 0) as q: q.box(-.5, .5, -.05, 0, 0, 1.05, FR, skip="B"); q.box(-.42, .42, -.062, -.05, .08, .97, "glass_dark", skip="B")
    for f, us in ((east, (1.4, 8.6)), (south, (1.5, 5.1)), (high, (1.6, 4.4))):  # round plaques between the mouldings
        for u in us:
            for v in (20.7, 24.0):
                with f.on(u, v, lod=MID) as p: p.poly([(.24 * np.cos(q), -.03, .24 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 12, endpoint=False)], "stucco_grey")
    for v, h in ((21.85, .22), (22.45, .22), (25.7, .3)): hi.band(v, P.belt(h, .07), W, sides=[east, south], lod=MID)
    [east.put(SASH, u, 26.6, use="stair", floor=25.6) for u in (2.2, 3.5)]
    T1 = rect(31.9, 38.0, 24.75, 31.35); v = run(b, T1, 30.2, z - .3, mat=W, name="stair head", collide=False); top(b, T1, 30.2, .28); v[0].put(SASH, 3.0, 27.2, use="stair", floor=26)
    with b.at(35.0, 28.0, 29.92, lod=MID) as p: p.box(-1.1, 1.1, -.9, .9, 0, .55, "metal_panel_light", skip="D")
    b.box(44.4, 46.8, 33.9, 34.3, z - .1, 26.7, W, skip="D", lod=MID)
    # tiled pyramid on a lantern, set across the corner
    D = lambda r: [(37.5, 34.95 - r), (37.5 + r, 34.95), (37.5, 34.95 + r), (37.5 - r, 34.95)]; y = run(b, D(2.55), 28.35, z - .3, mat=W, name="lantern", collide=False, shadow=False); r = b.roof(D(3.15), z=28.45, pitch=30.5, mat=TILE, name="pyramid", tiles=dict(on=True, seg=3)); r.eaves(y, slope=False, mat=SOFF, drop=.12); [g.put(Window(.8, .9, Fixed(1, 1), depth=.1, mat=FR, use="stair"), 1.8, 26.8) for g in y]
    # round glass dome over the inner stair
    with b.at(44.2, 43.9, z - .14) as p: p.revolve(Profile(1.75, 0).to(1.75, .35).to(1.65, .35), W, n=(24, 12, 8), caps=False); p.dome(1.65, 1.3, "glass_frosted", z=.32, n=(24, 12, 8), ribs=12, rib_mat=GREY, rib=.05, seg=6)
    # penthouse and a low plant room on the south wing, joint in the roof of the north wing
    b.box(15.55, 15.95, 54.6, 95.4, FLAT - .05, FLAT + .16, "copper_brown", skip="D", lod=MID); b.box(6.9, 26.9, 71.9, 72.2, FLAT - .05, FLAT + .1, MEMB, skip="D", lod=FINE)
    X = rect(10.3, 15.85, 23.85, 30.0); x = run(b, X, 29.25, FLAT - .3, mat=W, name="penthouse", collide=False); top(b, X, 29.25, .1); x[2].put(Door(1.0, 2.1, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="service", mark=False), 1.0, 25.2); x[1].put(Window(1.6, 1.2, Louver(.11), depth=.08, mat=GREY), 3.2, 26.2, use="stair")
    b.box(11.0, 15.2, 30.0, 40.8, FLAT - .1, 25.15, W, skip="DT", lod=ALL); level(b, rect(11.0, 15.2, 30.0, 40.8), 25.15, MEMB)
    for q in ([(12.0, 31.2, 25.75), (12.0, 36.0, 25.75), (14.2, 36.0, 25.75), (14.2, 39.6, 25.75)], [(13.6, 31.0, 25.6), (13.6, 34.4, 25.6), (16.2, 34.4, 25.6)]): b.duct(q, .55, .45)
    for xx, yy, zz, w_, d, h in ((20.45, 68.5, FLAT, 3.1, 5.1, 1.6), (11.8, 72.5, FLAT, 1.9, 1.0, .85), (22.6, 32.45, z - .14, 6.2, 2.7, 2.6), (29.2, 56.5, z - .14, 1.8, 1.0, .55), (37.4, 62.4, 30.33, 1.5, 1.2, .7), (45.0, 60.2, 30.33, 1.4, 1.4, .45), (69.6, 57.0, z - .14, 2.2, 1.8, 1.1), (18.6, 13.0, FLAT, 2.6, 1.8, 1.2), (51.9, 3.4, 17.42, 2.7, 6.4, 2.25), (49.9, 4.0, 17.42, 1.1, 7.6, 1.15), (54.2, 2.4, 17.42, 1.2, 4.4, 1.1)):
        with b.at(xx, yy, zz, lod=MID) as p: p.equipment(w_, d, h) if w_ >= d else p.at(0, 0, 0, rot=90).__enter__().equipment(d, w_, h)
    b.box(21.5, 24.1, 39.3, 41.8, z - .16, 26.85, "copper_brown", skip="D", lod=MID, top="roof_metal_dark")
    for xx, yy, zz in ((12.0, 18.0, FLAT), (22.5, 21.5, FLAT), (15.0, 63.5, FLAT), (18.4, 84.0, FLAT), (12.2, 80.5, FLAT), (25.0, 90.0, FLAT), (60.5, 61.3, 30.33), (35.0, 48.0, z - .14), (38.9, 46.2, z - .14), (30.2, 62.6, z - .14)):
        with b.at(xx, yy, zz, lod=MID) as p: p.exhaust_fan(.42, .7)
    b.box(7.4, 10.0, 86.0, 89.6, FLAT - .1, FLAT + .28, GREY, skip="DT", lod=MID); b.box(7.5, 9.9, 86.1, 89.5, FLAT + .28, FLAT + .36, "glass_frosted", skip="D", lod=MID)
    # low annex in the yard with one long dark window
    A = rect(27.9, 43.3, 66.34, 68.85); a = run(b, [(43.3, 66.4), (43.3, 68.85), (28.1, 68.85)], 17.3, mat=W, closed=False, name="annex"); level(b, A, 17.15, "roof_gravel", lod=FINE); level(b, A, 17.3, "roof_gravel", lod=COARSE); a[1].put(Window(11.6, 1.75, Fixed(8, 1, .05), depth=.18, frame=.06, mat="bronze_dark", use="lab"), 7.0, 14.35, floor=13.9)
    d = YARD + .03; north.put(Door(1.9, 2.25, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service"), north.u_of(46.6, 66.34), d); north.put(Door(3.2, 3.0, leaves=1, leaf=Leaf("p" * 9, tuple((i + 1) / 9 for i in range(8)), handle=None, hardware=False, stile=.04, kick=.0), mat="metal_panel_light", frame=.08, depth=.18, kind="dock", reader=False), north.u_of(69.4, 66.34), d)


def court(b):
    """Low parts round the planted court between the south wing and the lobby."""
    zs = 14.95; p = [(XE, 6.9), (32.4, 6.9), (32.4, 21.0), (44.2, 21.0), (46.7, 16.9), (46.7, 9.7), (40.9, 9.7), (40.9, -8.9)]; w = run(b, p, 13.72, mat=W, closed=False, name="round the court"); up = run(b, p[:5] + [(46.7, 15.6)], zs, 13.72, mat=W, closed=False, name="round the court, top", collide=False, shadow=False)
    if YS > 6.9: run(b, [(XE, YS + .02), (XE, 6.9)], zs, mat=W, closed=False, name="corner at the south wing", shadow=False)
    level(b, [(XE, 6.9), (32.4, 6.9), (32.4, 21.0), (44.2, 21.0), (46.7, 16.9), (46.7, 15.6), (52.7, 15.6), (52.7, 24.95), (XE, 24.95)], 14.68, MEMB, lod=FINE); level(b, [(XE, 6.9), (32.4, 6.9), (32.4, 21.0), (44.2, 21.0), (46.7, 16.9), (46.7, 15.6), (52.7, 15.6), (52.7, 24.95), (XE, 24.95)], zs, MEMB, lod=COARSE)
    i = np.array([(XE, 7.12), (32.18, 7.12), (32.18, 21.22), (44.33, 21.22), (46.92, 16.96), (46.92, 15.6)]); o = np.array(p[:5] + [(46.7, 15.6)])
    for a in range(5): b.quad((*o[a], zs), (*o[a + 1], zs), (*i[a + 1], zs), (*i[a], zs), GREY, lod=FINE); b.quad((*i[a + 1], 14.68), (*i[a], 14.68), (*i[a], zs), (*i[a + 1], zs), W, lod=FINE)
    b.shadow(*prism_mesh(np.array([(XE, 6.9), (32.4, 6.9), (32.4, 21.0), (44.2, 21.0), (46.7, 16.9), (46.7, 15.6), (52.7, 15.6), (52.7, 24.95), (XE, 24.95)], float), 6, 14.9))
    level(b, [(44.7, 34.4), (52.7, 34.4), (52.7, 44.2), (44.7, 44.2)], 14.66, MEMB)
    pairs(w[1], (10.6, 17.2), (0,)); [w[1].put(SASH, w[1].u_of(32.4, y), 11.9, use="office", floor=11.2) for y in (9.65, 11.55, 16.25, 18.15)]
    big = Window(2.6, 2.3, Fixed(3, 2, .05), depth=.16, frame=.06, mat=GREY, use="lobby"); w[2].row(big, 8.75, [2.4, 5.9, 9.4], use="lobby"); w[2].row(Window(2.6, 1.7, Fixed(3, 1, .05), depth=.16, frame=.06, mat=GREY, use="office"), 11.75, [2.4, 5.9, 9.4])
    w[3].put(Curtain(3.6, 4.8, cols=3, rows=[.5], mat=GREY, use="lobby"), w[3].L / 2, 8.6); w[4].put(Curtain(5.6, 4.8, cols=4, rows=[.5], mat=GREY, use="lobby"), w[4].L / 2, 8.6)
    # skylight on the low roof north of the court
    with b.at(49.3, 19.0, 14.68, lod=MID) as q: q.skylight(2.2, 3.4, .35, kind="flat")
    return w


def lobby(b, w):
    """Glass front on the curve, thin white roof, the beige pier in the south-east corner, the storey under the glass bridge."""
    zr = 17.42; E = np.linspace(257.5, 130.3, 17); f = run(b, [cur(R0, a) for a in E], 16.75, 9.6, mat=FR, closed=False, name="glass front", shadow=False, collide=True, below=.2)
    for i, s in enumerate(f):
        if i in (7, 8): s.put(Curtain(s.L - .10, 6.05, cols=2, rows=[.40, .72], cap=(.07, .12), hcap=(.06, .05), mat=FR, use="lobby", depth=.05, doors={0: Leaf("g", (), stile=.07, handle=None), 1: Leaf("g", (), stile=.07, handle=None)}), s.L / 2, PAVE + .02)
        else: s.put(Curtain(s.L - .10, 5.62, cols=2, rows=[.33, .70], cap=(.06, .10), hcap=(.05, .04), mat=FR, use="lobby", depth=.05), s.L / 2, 10.85, floor=PAVE)
    # roof with a thin raised edge
    back = [(63.5, 44.04), (52.6, 44.04), (52.6, 34.6), (53.4, 34.6), (53.4, 24.85), (52.6, 24.85), (52.6, 15.6), (47.4, 15.6), (47.4, 9.7), *SKY, (73.5, 3.6)]; A = np.linspace(257.4, 130.4, 25); e1, e2, e3 = [cur(R0 - .14, a) for a in A], [cur(R0 + .22, a) for a in A], [cur(R0 + .05, a) for a in A]; level(b, e1 + back, zr, MEMB)
    for i in range(24):
        p, q, r, s = e1[i], e1[i + 1], e2[i], e2[i + 1]; b.quad((*p, 16.95), (*q, 16.95), (*q, 17.62), (*p, 17.62), FR); b.quad((*p, 17.62), (*q, 17.62), (*s, 17.62), (*r, 17.62), FR, lod=MID); b.quad((*s, zr), (*r, zr), (*r, 17.62), (*s, 17.62), FR, lod=MID); b.quad((*q, 16.95), (*p, 16.95), (*e3[i], 16.75), (*e3[i + 1], 16.75), FR, lod=MID)
        if i % 3 == 1: b.mark("light", *cur(R0 - .6, (A[i] + A[i + 1]) / 2), 16.6, light="spot")
    r1, r2 = [cur(R0 + 1.15, a) for a in A], [cur(R0 + 1.45, a) for a in A]; [b.quad((*r1[i], zr + .02), (*r1[i + 1], zr + .02), (*r2[i + 1], zr + .02), (*r2[i], zr + .02), "roof_metal_dark", lod=FINE) for i in range(1, 23)]     # gutter along the edge
    level(b, rect(46.7, 47.4, 9.7, 15.6), 13.72, MEMB, lod=MID); run(b, [(46.7, 15.6), (47.45, 15.6)], 14.95, 13.7, mat=W, closed=False, name="round the court, corner", collide=False, shadow=False)
    run(b, [(47.4, 15.6), (47.4, 9.7)], 17.45, 13.7, mat=W, closed=False, name="lobby toward the court", collide=False, shadow=False)[0].put(Window(4.8, 1.9, Fixed(4, 1, .05), depth=.12, frame=.06, mat=GREY, use="lobby"), 2.95, 15.0)
    run(b, [(52.6, 44.04), (52.6, 34.6)], 17.45, 14.6, mat=W, closed=False, name="lobby toward the small court", collide=False, shadow=False)[0].put(Window(8.0, 1.8, Fixed(6, 1, .05), depth=.12, frame=.06, mat=GREY, use="lobby"), 4.7, 15.1); run(b, [(52.6, 24.85), (52.6, 15.6), (47.4, 15.6)], 17.45, 14.6, mat=W, closed=False, name="lobby toward the low roof", collide=False, shadow=False)
    run(b, [(47.4, 9.7), *SKY], 17.45, 13.6, mat=W, closed=False, name="lobby behind the bridge", collide=False, shadow=False)
    b.shadow(*prism_mesh(np.array([*[cur(R0, a) for a in np.linspace(257, 131, 9)], (63.5, 44.04), (52.6, 44.04), (52.6, 15.6), (47.4, 9.7), *SKY[1:]]), 6, 17.4))
    # storey under the bridge: beige base, glass above it
    g0 = w[6]; P_ = [(40.9, -8.9), (48.3, -8.9), (52.15, -7.74), (73.5, -.6), (73.5, 1.9)]; u = run(b, P_, 13.72, mat="cast_stone", closed=False, name="under the bridge"); s = u[2]; z = 10.0
    n = 9; s.row(Curtain(2.15, 3.1, cols=2, rows=[.62], mat=GREY, use="lobby", depth=.1), z + .35, [1.55 + k * (s.L - 3.1) / (n - 1) for k in range(n)], use="lobby")
    d = u[0]; zz = 7.759; d.put(Curtain(5.6, 5.1, cols=4, rows=[.47], mat=GREY, use="lobby", depth=.1, doors={1: Leaf("g", (), stile=.07, handle="long"), 2: Leaf("g", (), stile=.07, handle="long")}), 3.7, zz); b.box(41.4, 47.8, -10.6, -8.9, zz - .6, zz, "walk_concrete", skip="DB", collide=True); b.paving.append(np.round(b.campus(np.array([(42.6, -10.6), (46.6, -10.6), (46.6, -13.5), (42.6, -13.5)], float)), 2).tolist())
    [g0.put(Curtain(3.6, 4.6, cols=3, rows=[.5], mat=GREY, use="lobby", depth=.1), x, 8.6) for x in (3.4, 9.3, 15.2)]
    run(b, rect(73.5, 75.6, 1.9, 5.9), 19.3, mat="cast_stone", name="pier"); level(b, rect(73.5, 75.6, 1.9, 5.9), 19.3, "cast_stone")


def sheet(b, ring, z, mat, **kw):
    """Level across, rising to the north: a flat polygon with z = z(y), walkable."""
    q = np.array(ring, float); ring = q if ((q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()) > 0 else q[::-1]
    b.poly([(x, y, z(y)) for x, y in ring], mat, **kw); [b.collide(np.array([(*p, z(p[1])) for p in t]), np.array([[0, 1, 2]])) for t in earcut_quads(ring)]


def skirt(b, line, z, mat, out=.4, down=.35):
    """Edge of a paved floor that goes on under the drawn ground: nobody looks through the joint. Points of the line run round the floor with the outside on the right."""
    q = np.array(line, float); t = np.diff(q, axis=0); n = np.stack([t[:, 1], -t[:, 0]], 1) / np.linalg.norm(t, axis=1)[:, None]; m = unit(np.r_[n[:1], n[:-1] + n[1:], n[-1:]]) * out
    for i in range(len(q) - 1): (p0, p1), (o0, o1) = q[i:i + 2], (q + m)[i:i + 2]; b.quad((*p0, z(p0[1])), (*o0, z(p0[1]) - down), (*o1, z(p1[1]) - down), (*p1, z(p1[1])), mat, lod=MID)


def lit_cloth(b, G, lod):
    """Lower side of a white membrane. It lets a tenth of the daylight through, so its normals look to the northern sky instead of down to the shaded floor."""
    a, c = G.shape[:2]; k = np.arange(a * c).reshape(a, c); q = np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4); I = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; P = G.reshape(-1, 3); n = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); I = np.where(n[:, 2:] > 0, I[:, ::-1], I)
    gu, gv = np.gradient(G, axis=0), np.gradient(G, axis=1); N = np.cross(gu, gv).reshape(-1, 3); N *= np.sign(N[:, 2:]); N = unit(N) * .8 + [0, .77, 0]; b.emit(P, I, unit(N), P[:, :2], "paint_white", lod=lod)


def parapet(b, line, top, floor, foot, th, name):
    """Retaining wall that ends in a parapet above the floor behind it, with a coping. The outside lies on the right of the line."""
    run(b, line, top, foot, mat=BASE, closed=False, name=name, shadow=False); q = np.array(line, float); t = np.diff(q, axis=0); n = np.stack([t[:, 1], -t[:, 0]], 1) / np.linalg.norm(t, axis=1)[:, None]
    m = np.array([n[0], *[(n[j] + n[j + 1]) / (1 + n[j] @ n[j + 1]) for j in range(len(n) - 1)], n[-1]]); In, a, c = q - m * th, q + m * .03, q - m * (th + .03)
    for j in range(len(q) - 1):
        b.quad((*In[j + 1], floor), (*In[j], floor), (*In[j], top), (*In[j + 1], top), BASE, lod=MID); b.collide_quad((*In[j + 1], floor), (*In[j], floor), (*In[j], top + .1), (*In[j + 1], top + .1)); z0, z1 = top - .02, top + .05
        b.quad((*a[j], z0), (*a[j + 1], z0), (*a[j + 1], z1), (*a[j], z1), BASE, lod=FINE); b.quad((*c[j + 1], z0), (*c[j], z0), (*c[j], z1), (*c[j + 1], z1), BASE, lod=FINE); b.quad((*a[j], z1), (*a[j + 1], z1), (*c[j + 1], z1), (*c[j], z1), BASE, lod=FINE); b.quad((*q[j], top), (*q[j + 1], top), (*In[j + 1], top), (*In[j], top), BASE, lod=COARSE)
    for p, o in ((In[0], q[0]), (q[-1], In[-1])): b.quad((*p, floor), (*o, floor), (*o, top + .05), (*p, top + .05), BASE, lod=MID)      # its two ends


def garden_edge(b, walk):
    """Wall between the walk and the lower garden with its parapet, on to the glazed link of the Winship Institute and beyond it round the platform; the low annex at the corner of the middle block; the passage before it."""
    foot = 7.4; w0, w1 = 102.69, 108.39                                                         # the link stands between w0 and w1, half a metre behind the edge: there the walk runs on to its south wall
    parapet(b, [(w0, 46.52), (w0, EDGE), (69.5, EDGE)], PARA, 10.3, foot, .30, "wall toward the garden"); parapet(b, [(113.6, 36.8), (111.0, EDGE), (w1, EDGE), (w1, 46.68)], PARA, 10.3, foot, .30, "wall round the platform")
    q = [(w0 - .3, 45.3, 10.80), (w1 + .3, 45.3, 10.80), (w1 + .3, 46.0, 10.80), (w1, 46.68, 10.80), (w0, 46.52, 10.80), (w0 - .3, 46.0, 10.80)]; b.poly(q, "walk_concrete"); [b.collide(np.array([(*p, 10.80) for p in t]), np.array([[0, 1, 2]])) for t in earcut_quads([p[:2] for p in q])]; skirt(b, [(w0 - .3, 46.0), (w0 - .3, 45.3), (w1 + .3, 45.3), (w1 + .3, 46.0)], lambda y: 10.80, "walk_concrete", out=.005, down=.7)      # upright: the ground takes a sloping edge for a floor
    # low annex (lidar: roof 13.4 from campus y 186.3 on, x up to 399): its roof shelters the end of the walk, its east side closes the passage below the wall
    x0, x1, y1, top_ = 64.13, 69.5, 48.48, 13.42; s = run(b, [(x0, EDGE - .1), (x1, EDGE - .1), (x1, y1)], top_ - .22, foot, mat=W, closed=False, name="annex", shadow=False)
    b.box(x0, x1 + .12, EDGE - .95, y1, top_ - .22, top_, W, skip="BLD", top="roof_gravel", bevel=0, lod=ALL); b.quad((x0, EDGE - .95, top_ - .22), (x0, y1, top_ - .22), (x1 + .12, y1, top_ - .22), (x1 + .12, EDGE - .95, top_ - .22), "plaster_ceiling", lod=MID)
    s[0].put(Door(1.0, 2.1, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="service", mark=False), s[0].u_of(67.6, EDGE - .1), walk(EDGE)); s[1].put(Door(1.7, 2.15, leaves=2, leaf=Leaf("p", ()), mat="paint_umber", kind="service", mark=False), 1.35, 8.06)


def covered_walk(b):
    """White roof on posts along the parapet, from the sails to the end of the platform, below the skyway (lidar: ridge 14.03 at campus y 185.85, eaves 13.60 and 13.77 at 183.65 and 187.9, x 420.8 to 440.1; white in the aerials)."""
    x0, x1 = 91.3, 110.75; Y = (42.12, 44.33, 46.42); Z = (13.60, 14.03, 13.77)
    for l, xs in ((FINE, np.linspace(x0, x1, 6)), (COARSE, (x0, x1))):
        for u, v in zip(xs[:-1], xs[1:]): b.quad((u, Y[0], Z[0]), (v, Y[0], Z[0]), (v, Y[1], Z[1]), (u, Y[1], Z[1]), "paint_white", lod=l); b.quad((u, Y[1], Z[1]), (v, Y[1], Z[1]), (v, Y[2], Z[2]), (u, Y[2], Z[2]), "paint_white", lod=l)
    for y, z, s in ((Y[0], Z[0], 1), (Y[2], Z[2], -1)): p, q = ((x0, y), (x1, y))[::s]; b.quad((*p, z - .20), (*q, z - .20), (*q, z), (*p, z), "paint_white", lod=ALL)
    for x, s in ((x0, 1), (x1, -1)): P_ = [(x, Y[0], Z[0] - .2), (x, Y[0], Z[0]), (x, Y[1], Z[1]), (x, Y[2], Z[2]), (x, Y[2], Z[2] - .2)]; b.poly(P_[::-1] if s < 0 else P_, "paint_white", lod=ALL)
    u = [(x, y, z - .2) for x, y, z in ((x0, Y[2], Z[2]), (x1, Y[2], Z[2]), (x1, Y[0], Z[0]), (x0, Y[0], Z[0]))]; b.quad(*u, "plaster_ceiling", lod=MID)
    for x in np.linspace(x0 + .9, x1 - .9, 6):
        if 102.9 < x < 108.5: continue
        for y in (43.35, 45.35): b.pipe([(x, y, 10.45), (x, y, 13.5)], .065, "paint_white", n=(8, 5, 0), caps=False); b.collide_box(x - .08, x + .08, y - .08, y + .08, 10.4, 13.0)
    b.shadow(*prism_mesh(np.array([(x0, Y[0]), (x1, Y[0]), (x1, Y[2]), (x0, Y[2])]), 13.4, 13.9))


def circle(b):
    """Drive and walk under the sails, the wall toward the garden with its parapet, columns and the ring of white sails, the covered walk to the skyway.

    North edge from the lidar of 2018: the garden lies at 8.0 to 8.6 from campus y 187.35 (x 401) and 187.65 (x 430) on, the parapet stands at y 186.8 to 187.4 with its top at 11.60 to 11.72 (photograph
    winship/016 shows it closed, pale, its top level at 11.6), the walk before the lobby ends there too. Toward the north the sails and the kerb keep a shorter distance from the middle than on the ring."""
    lane = lambda y: 10.355 + .0145 * (y - C[1]); walk = lambda y: lane(y) + .115; rk = 18.7; soft = lambda a, a0, a1: (lambda t: t * t * (3 - 2 * t))(np.clip((a0 - a) / (a0 - a1), 0, 1))
    kr = lambda a: rk - 2.07 * soft(a, 130, 90); A = np.linspace(262, 90, 24); kerb = [arc(kr(a), a) for a in A] + [(96.0, C[1] + kr(90))]; back = [cur(R0 + .1, a) for a in np.linspace(130.3, 256.5, 17)]
    sheet(b, [*kerb, (96.0, 13.0), (91.0, 9.0), (84.0, 7.7)], lane, "asphalt"); sheet(b, [*kerb, (96.0, EDGE - .1), (64.1, EDGE - .1), (64.1, 44.04), *back, (73.5, 5.9), (75.6, 5.9), (75.6, 4.4), (80.0, 4.4), (80.0, 7.85)], walk, "walk_concrete")
    skirt(b, [(80.0, 7.83), (84.0, 7.7), (91.0, 9.0), (96.0, 13.0), (96.0, kerb[-1][1])], lane, "asphalt", down=.6); skirt(b, [(75.6, 4.4), (80.0, 4.4), (80.0, 7.85), (76.03, 7.95)], walk, "concrete_smooth", out=.01)      # the second one: kerb round the corner piece of the walk
    for p, q in zip(kerb[:-1], kerb[1:]): b.quad((*p, lane(p[1]) - .02), (*q, lane(q[1]) - .02), (*q, walk(q[1])), (*p, walk(p[1])), "concrete_smooth", lod=MID)
    k2 = [arc(kr(a) + .16, a) for a in A] + [(96.0, kerb[-1][1] + .16)]; [b.quad((*kerb[i], walk(kerb[i][1]) + .009), (*kerb[i + 1], walk(kerb[i + 1][1]) + .009), (*k2[i + 1], walk(k2[i + 1][1]) + .009), (*k2[i], walk(k2[i][1]) + .009), "concrete_smooth", lod=FINE) for i in range(len(k2) - 1)]
    garden_edge(b, walk); covered_walk(b)
    # sails: ten on the half circle, three on the straight arm to the north-east
    ri, ro = 9.5, 21.2; nt, ns = 6, 4; ridge = lambda t: 15.27 + 1.27 * np.sin(np.pi * t) ** .75; near = lambda a: 1.35 * soft(a, 124, 90)     # lidar: on the straight arm the sails reach from local y 34.6 to 46.3
    def sail(at0, at1, last):
        """Between two radial ridges: at(t) gives plan points from the inside (0) to the outside (1)."""
        G = np.zeros((ns + 1, nt + 1, 3))
        for i in range(ns + 1):
            s = i / ns; k = 1 - (2 * s - 1) ** 2                     # 0 on the ridges, 1 in the middle of the sail
            for j in range(nt + 1): t = j / nt; tt = t * (1 - .045 * k) + .02 * k * (1 - t); p = (1 - s) * np.array(at0(tt)) + s * np.array(at1(tt)); G[i, j] = (*p, 15.25 + 1.15 * np.sin(np.pi * t) ** .75 * (1 - .28 * k) + .12 * (1 - k))
        for l, si, sj in ((FINE, 1, 1), ((1,), 2, 2), (FAR, 4, 3)): g = G[::si, ::sj]; b.grid(g, "paint_white", lod=l); lit_cloth(b, g - [0, 0, .02], l)
        for at in (at0, at1)[:2 if last else 1]:
            b.pipe([(*at(t), ridge(t) - .07) for t in np.linspace(0, 1, 9)], .05, GREY, n=(6, 4, 0), lod=MID, caps=False); t = .83; x, y = at(t); h = ridge(t)
            b.pipe([(x, y, walk(y)), (x, y, h + 1.1)], .09, GREY, n=(10, 6, 4), caps=False); b.collide_box(x - .12, x + .12, y - .12, y + .12, walk(y), 13.0)
            for o in (1, .5): b.pipe([(x, y, h + 1.05), (*at(o), ridge(o) + .02)], .014, "bronze_dark", n=(4, 0, 0), lod=FINE, caps=False)
    rad = lambda a: (lambda t: arc(ri - near(a) + (ro - ri) * t, a)); st = lambda x: (lambda t: (x, C[1] + ri - near(90) + (ro - ri) * t)); D = np.linspace(262, 90, 11); X = np.linspace(C[0], 91.6, 4)
    for i in range(10): sail(rad(D[i]), rad(D[i + 1]), False)
    for i in range(3): sail(st(X[i]), st(X[i + 1]), i == 2)
    b.shadow(*prism_mesh(np.array([*[arc(ri - near(a), a) for a in np.linspace(262, 90, 9)], (91.6, C[1] + ri - near(90)), (91.6, C[1] + ro - near(90)), *[arc(ro - near(a), a) for a in np.linspace(90, 262, 9)]]), 15.0, 15.2))
    for a in (184, 189, 199, 204):  # posts that keep the cars away from the doors
        x, y = arc(rk + .55, a)
        with b.at(x, y, walk(y)) as p: p.bollard(.95, .08, GREY)
    for a in (150, 210, 232):
        x, y = cur(R0 - 1.25, a)
        with b.at(x, y, walk(y), rot=a - 90, lod=MID) as p: p.box(-.95, .95, -.24, .24, .40, .46, "wood_door"); [p.box(q - .04, q + .04, -.2, .2, 0, .40, "bronze_dark", skip="DT") for q in (-.75, .75)]
    # valet parking, two rows as on the orthophoto of 2025
    for ys, xs in ((169.6, (404.6, 407.6, 410.7, 413.7, 416.7, 419.7, 422.4)), (164.2, (404.3, 407.4, 410.6, 413.8, 416.9, 420.1))):
        for x in xs: q = b.local([(x, ys)])[0]; b.cars.append([x, ys, round(float(lane(q[1])), 2), 359.1 if ys > 167 else 179.1])
    for x in np.arange(72.9, 95, 3.05): b.quad((x - .05, 22.0, lane(22.0) + .006), (x + .05, 22.0, lane(22.0) + .006), (x + .05, 32.2, lane(32.2) + .006), (x - .05, 32.2, lane(32.2) + .006), "paint_white", lod=FINE)


def earcut_quads(ring):
    """Triangles of a plan polygon."""
    from kit.mesh import earcut2
    q = np.array(ring, float); return [q[t] for t in np.asarray(earcut2([q])).reshape(-1, 3)]


def yard(b):
    """Areaway along the north wing, walls of the machine yard behind it, transformers south of the south wing."""
    x0, x1, y0, y1 = XE, 30.95, 68.85, 96.4; z = 8.0; b.pit(rect(x0 - .12, x1 + .12, y0 - .12, y1 + .12), z)  # it reaches to the wall of the annex; its rim runs inside the walls, because the ground draws an edge of its own along it
    w = run(b, [(x1, y1), (x1, y0)], 14.05, z - .3, mat=BASE, closed=False, name="areaway", shadow=False)
    # its floor: the ground leaves out the half that lies inside the outline of the map, so the whole width is a slab, 3 cm above the ground, with a strip of gravel along the house; its rims run into the walls
    f, g = z + .03, x0 + .48; b.quad((g + .06, y0 - .06, f), (x1 + .04, y0 - .06, f), (x1 + .04, y1 + .04, f), (g + .06, y1 + .04, f), "walk_concrete", lod=MID); b.quad((x0 - .06, y0 - .06, f - .015), (g, y0 - .06, f - .015), (g, y1 + .04, f - .015), (x0 - .06, y1 + .04, f - .015), "roof_gravel", tint=112, lod=MID)
    b.box(g, g + .06, y0 - .06, y1 + .04, z - .12, f + .02, "walk_concrete", skip="DFB", tint=140, bevel=0, lod=MID); b.quad((x0 - .06, y0 - .06, z - .2), (x1 + .04, y0 - .06, z - .2), (x1 + .04, y0 - .06, f), (x0 - .06, y0 - .06, f), "walk_concrete", lod=MID)
    b.collide_quad((x0 - .06, y0 - .06, f), (x1 + .04, y0 - .06, f), (x1 + .04, y1 + .04, f), (x0 - .06, y1 + .04, f))
    y2 = y1 + .3; b.quad((x1, y0, 14.05), (x1 + .3, y0, 14.05), (x1 + .3, y2, 14.05), (x1, y2, 14.05), BASE, lod=MID); b.quad((x1 + .3, y0, 8.6), (x1 + .3, y2, 8.6), (x1 + .3, y2, 14.05), (x1 + .3, y0, 14.05), BASE, lod=MID); b.quad((x1 + .3, y2, 8.6), (x1, y2, 8.6), (x1, y2, 14.05), (x1 + .3, y2, 14.05), BASE, lod=MID)
    # the wall across its north end, as thick as the one with the rail; its top climbs with the bank behind it
    b.quad((x1, y2, z - .3), (x0, y2, z - .3), (x0, y2, 12.2), (x1, y2, 14.05), BASE); b.quad((x0, y1, z - .3), (x1, y1, z - .3), (x1, y1, 14.05), (x0, y1, 12.2), BASE, lod=MID); b.quad((x0, y1, 12.2), (x1, y1, 14.05), (x1, y2, 14.05), (x0, y2, 12.2), BASE, lod=MID); b.collide_quad((x0, y1 + .15, z), (x1 + .15, y1 + .15, z), (x1 + .15, y1 + .15, 14.05), (x0, y1 + .15, 12.2))
    b.handrail([(x1 + .15, y0 + .2, 14.05), (x1 + .15, y1, 14.05)], h=.95, mat="paint_grey", kind="pipe", rails=2, post=2.2, collide=True)
    # enclosure with a machine
    R = rect(33.2, 38.3, 84.8, 95.7); e = run(b, R, 17.0, mat=W, name="machine yard"); q = offset_ring(np.array(R), -.25)
    for i in range(4): j = (i + 1) % 4; b.quad((*R[i], 17.0), (*R[j], 17.0), (*q[j], 17.0), (*q[i], 17.0), W, lod=MID); b.quad((*q[j], 14.3), (*q[i], 14.3), (*q[i], 17.0), (*q[j], 17.0), W, lod=MID)
    level(b, q, 14.3, "asphalt", lod=MID); level(b, R, 17.0, "roof_gravel", lod=FAR); e[1].put(Door(1.8, 2.2, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service"), 2.4, 13.72); b.box(38.3, 40.9, 85.8, 88.6, 11.6, 13.70, "walk_concrete", skip="DW", collide=True)
    with b.at(35.6, 90.6, 14.3, lod=MID) as p: p.box(-1.45, 1.45, -4.2, 4.2, 0, 3.2, "metal_panel_light", skip="D")
    # the yard is a deck: it ends in a wall above the lower passage on the east (lidar: 13.8 to 14.0 as far as campus x 398.9 south of y 212.6, x 396.8 north of it)
    E_ = [(70.2, 66.3), (70.2, 71.5), (68.0, 71.5), (68.0, 76.0)]; Y = [(43.4, 66.36), (70.2, 66.36), *E_[1:], (43.4, 76.0)]; level(b, Y, YARD, "walk_concrete"); [b.collide(np.array([(*p, YARD) for p in t]), np.array([[0, 1, 2]])) for t in earcut_quads(Y)]
    run(b, [(68.0, 76.0), (43.4, 76.0)], YARD, mat=BASE, closed=False, name="edge of the yard", shadow=False); parapet(b, E_, YARD + .35, YARD, None, .25, "wall of the yard")
    b.handrail([(70.07, 66.5, YARD + .40), (70.07, 71.37, YARD + .40), (67.87, 71.37, YARD + .40), (67.87, 75.85, YARD + .40)], h=.70, mat="paint_grey", kind="pipe", rails=2, post=1.6, collide=True)
    # low wall round the transformers by Lowergate Drive
    b.garden_wall([(17.6, 5.6), (17.6, -3.4), (31.6, -3.4), (31.6, 2.6)], 8.35, W, thick=.3, coping=.08, coping_mat=BASE, base=5.2)
    for x in (20.6, 24.4, 28.2):
        g = float(b.ground(x, .6))
        with b.at(x, .6, g) as p: p.box(-1.1, 1.1, -.95, .95, -1.4, .12, BASE, skip="D"); p.box(-.95, .95, -.8, .8, .12, 1.7, "paint_green", collide=True, skip="D"); p.box(-.93, .93, -.84, -.8, .3, 1.55, "paint_green", lod=FINE)


def build():
    # Floors at doors have fixed heights: the ground under them is already cut for this model, a height read there would sink with every new export.
    b = Building("emory-clinic-a", "Emory Clinic, Building A", osm=["way/51302619"], origin=(330, 140), angle=.9, floors=F + (21.4,)); b.thrift = "far"
    wings(b); bay(b); middle(b); w = court(b); lobby(b, w); circle(b); yard(b)
    b.note("emory-clinic-a: windows of the south and north ends of the wings, of the court and of the storey under the glass bridge are not on any photograph that shows them; they follow the visible sides.")
    b.note("emory-clinic-a: the white sails over the turning circle have the size and height of the lidar; their number (13) and the masts are counted on aerial photographs from half a kilometre away.")
    return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 1650), check="--check" in sys.argv)
