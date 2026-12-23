"""Emory Clinic, Building B, between the hospital tower and the Lowergate East deck: a broad block of beige concrete. North front toward the garden with two ribbons of windows, a glass
storey under the roof edge and a low gallery with a sloping roof of translucent panels; a stair block with a slanted front in the north-west; toward the deck a plain wall with narrow
slots, a rounded tower between two hollows, and a pergola over the walk. Way 41169860.

Frame: x to the east, y to the north (1.95 degrees off the compass), z height minus 280 m. The garden lies on +y, the deck on +x.
MEASURED: roofs, parapets, tower, court, pergola and roof plant from the lidar of 2018 (+-.1 m); windows, bands and slots of the north and east sides from three aerial photographs of
June 2024, calibrated on the lidar edges (+-.3 m); fins of the slanted front, struts and brown edge of the roof from an old picture on Emory's map (shape only).
The low link in the west (roof 18.2 to 20.5) and the pale block in the south belong to `hospital-tower`."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.mesh import prism_mesh
from centre_hospital import MEMB, level, rect, run
import numpy as np

W, T, RED, DARK, GREY, PALE, GRAV = "precast_panel", 44, "copper_brown", "metal_panel_dark", "aluminium", "metal_panel_light", "road_concrete"   # the last: dark roofing with soft stains
ROOF, TOP, PAR = 35.8, 27.85, 38.33                             # roof; upper edge of the solid walls in north and west; parapet in the east
XW, XE, YS, YN = 1.55, 61.35, -2.9, 76.15
COURT = (28.46, 49.42, 30.0, 40.85)
SCOOP = [(61.35, 26.4), (60.55, 27.1), (59.75, 27.95), (59.05, 28.8), (58.5, 29.7), (58.15, 30.7), (58.0, 31.8)]
TOWER = [(60.95, 31.8), (61.22, 33.4), (61.45, 35.0), (61.65, 36.4), (61.66, 37.4), (61.42, 38.2), (60.95, 38.75), (60.3, 38.95)]
RIBBON = lambda l, n, h=1.88: Curtain(l, h, n, 1, mat=GREY, glass="glass_window", cap=(.06, .05), hcap=(.06, .05), depth=.2, use="office")
wall = lambda b, path, z1, z0=None, **k: run(b, path, z1, z0, mat=k.pop("mat", W), tint=k.pop("tint", T), closed=False, **k)


def inner(path, t):
    """Open path moved to the left by t (inside of a wall whose outside is on the right)."""
    p = np.array(path, float); d = np.diff(p, axis=0); d /= np.hypot(*d.T)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]; q = [p[0] + n[0] * t]
    for i in range(1, len(p) - 1): m = n[i - 1] + n[i]; q.append(p[i] + m * t / max(m @ n[i], .3))
    return np.array(q + [p[-1] + n[-1] * t])


def rim(b, path, z, zr, t=.25, mat=W, cope=None, tint=T, lod=MID):
    """Top and inner face of a parapet along an open wall path: top at z, roof behind it at zr."""
    p, q = np.array(path, float), inner(path, t)
    for i in range(len(p) - 1):
        b.quad((*p[i], z), (*p[i + 1], z), (*q[i + 1], z), (*q[i], z), cope or mat, tint=tint, lod=lod); b.quad((*q[i + 1], zr), (*q[i], zr), (*q[i], z), (*q[i + 1], z), mat, tint=tint, lod=lod)


def curved(b, pts, z0, z1, mat=W, shadow=True):
    """Smooth curved wall along plan points, joints of the panels carried on at true heights."""
    p = np.array(pts, float); s = np.r_[0, np.hypot(*np.diff(p, axis=0).T).cumsum()]
    for l, k in ((0, 2), (1, 1), (2, 0)):
        if k == 2: t = np.linspace(0, s[-1], 2 * len(p) - 1); from scipy.interpolate import CubicSpline; c = CubicSpline(s, p)(t)
        elif k == 1: t, c = s[::2] if len(p) % 2 else np.r_[s[:-1:2], s[-1]], p[::2] if len(p) % 2 else np.r_[p[:-1:2], p[-1:]]
        else: m = len(p) // 2; t, c = s[[0, m, -1]], p[[0, m, -1]]
        G = np.stack([np.c_[c, np.full(len(c), z)] for z in (z0, z1)], 1); uv = np.stack([np.c_[t, np.full(len(t), z)] for z in (z0, z1)], 1); b.grid(G, mat, uv=uv, tint=T, lod=(l,))
    for i in range(len(p) - 1): b.collide_quad((*p[i], z0), (*p[i + 1], z0), (*p[i + 1], min(z1, z0 + 6)), (*p[i], min(z1, z0 + 6)))


# ---------------------------------------------------------------- north
def north(b):
    """Two ribbons between beige bands, the plain pillar at the corner, the gallery with its sloping roof and the entrance at the brick walk."""
    f = wall(b, [(60.9, YN), (17.8, YN)], TOP, name="north front")[0]; u = lambda x: 60.9 - x
    for k, v in enumerate((18.92, 23.27)): f.put(RIBBON(42.4, 28), u(39.5), v, floor=v - .85, room=300 + 40 * k)
    f.put(RIBBON(3.0, 2), u(19.8), 14.55, floor=13.65); f.zone(17.9, 18.72, "metal_taupe_light")
    wall(b, [(XE, 76.38), (60.9, 76.38), (60.9, YN)], 24.9, name="corner strip", shadow=False); wall(b, [(XE, 76.38), (54.4, 76.38), (54.4, 74.6)], PAR, 24.9, name="pillar", shadow=False, collide=False); rim(b, [(XE, 76.38), (54.4, 76.38), (54.4, 74.6)], PAR, ROOF)
    rim(b, [(54.4, YN), (17.8, YN)], TOP, 27.2, .3)
    # gallery
    x0, x1, y1 = 21.6, 60.5, 79.2; g = wall(b, [(x1, YN), (x1, y1), (x0, y1), (x0, YN)], 17.0, name="gallery"); n = g[1]; g.zone(11.9, 17.0, DARK, tint=128); v = lambda x: x1 - x; b.shadow(*prism_mesh(np.array(rect(x0, x1, YN - .5, y1)), 8, 17.0))
    G = lambda l, h, c: Curtain(l, h, c, [.52], mat=GREY, glass="glass_curtain", cap=(.06, .08), hcap=(.05, .05), depth=.1, use="lobby"); fl = 9.98
    n.put(G(8.0, 4.05, 5), v(56.2), 12.0, floor=fl); n.put(G(12.7, 5.1, 8), v(45.4), 10.95, floor=fl); n.put(G(12.0, 5.45, 8), v(27.95), 10.6, floor=fl); lf = Leaf("g", (), stile=.08, handle="long")
    n.put(Curtain(4.4, 6.05, 4, [.42, .71], mat=GREY, glass="glass_curtain", cap=(.07, .08), hcap=(.07, .06), depth=.12, use="lobby", doors={1: lf, 2: lf}), v(36.4), fl, floor=fl); [e.put(G(2.5, 4.6, 2), 1.5, 11.45 + s, floor=fl) for e, s in ((g[2], 0), (g[0], 1.0)) if s == 0]
    with n.on(v(36.4), 12.72) as p: p.canopy(4.3, 1.9, .16, DARK, rods=0)
    P_ = [(34.6, 79.2), (34.6, 81.2), (38.2, 81.2), (38.2, 79.2)]; level(b, P_, fl, "paver_brick"); b.collide(np.array([(*p, fl) for p in P_[::-1]]), np.array([[0, 1, 2], [0, 2, 3]])); b.paving.append(np.round(b.campus(np.array([(38.1, 81.2), (34.9, 81.2), (33.9, 88.7), (37.2, 88.9)], float)), 2).tolist())
    # roof: two rows of translucent panels between aluminium bars
    A, B, C_ = (y1 + .15, 17.0), ((YN + y1 + .15) / 2, 17.46), (YN, 17.92); q = lambda x, a, c, d: b.quad((x, a[0], a[1]), (x - d, a[0], a[1]), (x - d, c[0], c[1]), (x, c[0], c[1]), "paint_cream", tint=122, lod=FINE); m = 26; d = (x1 - x0) / m
    for i in range(m): q(x1 - i * d, A, B, d); q(x1 - i * d, B, C_, d)
    b.quad((x1, *A), (x0, *A), (x0, *C_), (x1, *C_), "paint_cream", tint=122, lod=COARSE)
    for i in range(m + 1): x = x1 - i * d; b.bar([(x, A[0], A[1] + .03), (x, C_[0], C_[1] + .03)], .07, .08, GREY, lod=FINE, caps=False)
    for a in (A, B): b.bar([(x1, a[0], a[1] + .03), (x0, a[0], a[1] + .03)], .08, .08, GREY, lod=FINE)
    b.box(x0 - .05, x1 + .05, y1, y1 + .2, 16.72, 17.0, DARK, lod=MID); [b.poly(t, DARK) for t in ([(x0, y1, 17.0), (x0, YN, 17.0), (x0, YN, 17.92)][::1], [(x1, YN, 17.0), (x1, y1, 17.0), (x1, YN, 17.92)])]
    for x in (56, 48, 40, 32, 25): b.mark("light", x, y1 + .4, 16.6, light="spot")


def corner(b):
    """Stair block and slanted front in the north-west, one storey lower than the roof."""
    P_ = [(17.8, YN), (17.8, 80.9), (8.0, 80.9), (-1.5, 71.4), (-1.5, 69.0), (XW, 65.95)]; w = wall(b, P_, 28.0, name="north-west block"); e, n, d, s, c = w; rim(b, P_, 28.0, 27.2, .35); level(b, P_ + [(3.0, 65.95), (3.0, 76.3), (17.2, 76.3), (17.2, YN)], 27.2, GRAV)
    b.shadow(*prism_mesh(np.array(P_ + [(3.0, 65.95), (3.0, 75.9)]), 6, 28.0))
    r = n.recess(Void(1.1, 15.1, depth=.45, passage=False), n.u_of(13.7, 80.9), 10.5, mat=W)
    with n.on(n.u_of(13.7, 80.9), 0, lod=COARSE) as p: p.quad((-.55, -.012, 10.5), (.55, -.012, 10.5), (.55, -.012, 25.6), (-.55, -.012, 25.6), "concrete_cast", tint=50)
    for k, z in enumerate((10.7, 14.4, 18.55, 22.7)): r.put(Window(.96, 2.7, Fixed(1, 2, .05), depth=.06, frame=.05, mat=GREY, use="stair"), r.L / 2, z, floor=z - .5)
    e.put(Window(.8, 1.3, Fixed(1, 1), depth=.2, mat=GREY, use="stair"), 2.6, 20.0); zd = float(b.ground(18.4, 78.4)) + .03
    e.put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 2.3, zd); b.garden_wall([(20.2, 79.6), (20.0, 84.2), (17.4, 84.2)], zd + .85, W, thick=.25, coping=.06, coping_mat="concrete_white")
    for k, z in enumerate((10.25, 14.55, 18.92, 23.27)):
        d.put(RIBBON(10.6, 7), d.L / 2, z, floor=z - .85, room=500 + 20 * k)
        for i in range(8):
            with d.on(d.L / 2 - 5.3 + 10.6 * i / 7, z, lod=MID) as p: p.at(tint=T).__enter__().box(-.07, .07, -.42, .02, -.12, 2.02, W, skip="B", bevel=0)
    z = float(b.ground(-2.3, 70.2)) + .03; s.put(Door(1.9, 2.35, leaves=2, leaf=Leaf("g", (), stile=.08, handle="long"), transom=.45, mat=GREY, depth=.2, use="lobby", button=True), s.L / 2, z)
    with s.on(s.L / 2, z + 2.95) as p: p.canopy(2.3, 1.2, .14, DARK, rods=0)
    b.box(-3.6, -1.5, 69.0, 71.4, z - .5, z, "walk_concrete", skip="DR", collide=True); b.paving.append(np.round(b.campus(np.array([(-3.6, 69.1), (-3.6, 71.3), (-7.4, 71.3), (-7.4, 69.1)], float)), 2).tolist())


def attic(b):
    """Glass storey set back behind the walls, struts, brown roof edge."""
    G = [(54.4, 74.7), (17.2, 74.7), (17.2, 76.3), (3.0, 76.3), (3.0, YS)]; E = [(54.4, 76.0), (17.2, 76.0), (17.2, 77.67), (XW, 77.67), (XW, YS)]; w = run(b, G, 34.5, 27.2, mat=DARK, closed=False, name="glass storey", shadow=False, collide=False)
    for f in w:
        if f.L > 3: f.put(Curtain(f.L - .3, 7.0, max(2, round(f.L / 2.25)), [.52, .62], mat=DARK, glass="glass_dark", cap=(.07, .09), hcap=(.08, .06), depth=.06, use="office"), f.L / 2, 27.35, floor=26.9)
    for p, q in zip(zip(G[:-1], G[1:]), zip(E[:-1], E[1:])): b.quad((*p[1], 34.5), (*p[0], 34.5), (*q[0], 34.5), (*q[1], 34.5), "paint_umber", lod=MID)
    run(b, E, 35.98, 34.5, mat=RED, closed=False, name="roof edge", shadow=False, collide=False); rim(b, E, 35.98, ROOF, .22, RED, tint=128, lod=FINE)
    level(b, [(17.8, 74.7), (54.4, 74.7), (54.4, 75.85), (17.8, 75.85)], 27.2, GRAV, lod=FINE); level(b, [(XW, YS), (3.0, YS), (3.0, 65.95), (XW, 65.95)], 27.2, GRAV, lod=MID)
    bars = [((x, 75.95), (1, 0)) for x in np.arange(20.0, 53, 4.4)] + [((x, 77.55), (1, 0)) for x in (4.0, 8.4, 12.8)] + [((XW + .12, y), (0, 1)) for y in np.arange(1.0, 64, 4.4)]
    for (x, y), (dx, dy) in bars:
        z = 27.85 if y < 76.5 else 27.2
        for s in (-1, 1): b.pipe([(x, y - .1 * dx, z), (x + s * 2.0 * dx, y - .1 * dx + s * 2.0 * dy, 34.5)], .065, GREY, n=(6, 0, 0), lod=FINE, caps=False)


# ---------------------------------------------------------------- west, south, court
def back(b):
    """Sides that only the air sees: west wall above the link of the tower, south wall, inner court."""
    f = wall(b, [(XW, 65.95), (XW, YS)], TOP, 7.0, name="west wall")[0]; rim(b, [(XW, 65.95), (XW, YS)], TOP, 27.2, .3); u = lambda y: 65.95 - y; r = f.recess(Void(11.2, 8.0, depth=1.8, passage=False), u(33.8), 18.9, mat=W); r.zone(25.9, 27.0, RED)
    for v in (19.3, 23.5): r.put(RIBBON(10.6, 7, 1.7), r.L / 2, v, floor=v - .85)
    for v in (14.55, 18.92, 23.27): [f.put(RIBBON(6.2, 4, 1.8), u(y), v, floor=v - .85) for y in (17.6, 8.4)]
    s = wall(b, [(XW, YS), (54.0, YS), (54.0, -.6)], 35.98, 7.5, name="south wall"); rim(b, [(XW, YS), (54.0, YS), (54.0, -.6)], 35.98, ROOF, .25)
    x0, x1, y0, y1 = COURT; C = [(x0, y0), (x0, y1), (x1, y1), (x1, y0), (x0, y0)]; c = wall(b, C, 36.25, 27.3, name="court", shadow=False, collide=False); level(b, rect(x0, x1, y0, y1), 27.3, MEMB)
    for g in c[1:4]: [g.put(RIBBON(g.L - 1.0, round((g.L - 1) / 1.5), 1.9), g.L / 2, v, floor=v - .85) for v in (28.6, 32.7)]
    o = [(x0 - .4, y0 - .4), (x1 + .4, y0 - .4), (x1 + .4, y1 + .4), (x0 - .4, y1 + .4)]; i = rect(x0, x1, y0, y1)
    for k in range(4): m = (k + 1) % 4; b.quad((*o[k], 36.25), (*o[m], 36.25), (*i[m], 36.25), (*i[k], 36.25), GREY, lod=MID); b.quad((*o[k], ROOF), (*o[m], ROOF), (*o[m], 36.25), (*o[k], 36.25), W, tint=T, lod=MID)
    with b.at(40.25, 35.3, 27.3) as p: p.skylight(7.2, 15.2, 1.6, kind="ridge", mat=GREY, glass="glass_dark", bays=8, curb=.3)


# ---------------------------------------------------------------- east
def east(b):
    """Plain wall with slots, hollow, rounded tower, second hollow with the tall glass, entrances at its foot."""
    a = wall(b, [(54.0, -.6), (XE, -.6), (XE, 22.3), (XE, 26.4)], [PAR, PAR, 36.0], name="east wall, south"); c = wall(b, [(58.35, 38.95), (58.35, 43.1), (XE, 43.1), (XE, 76.38)], PAR, name="east wall, north"); g1, g2, h, g3 = a[1], a[2], c[0], c[2]
    [rim(b, p, PAR, ROOF) for p in ([(54.0, -.6), (XE, -.6), (XE, 22.3)], [(58.35, 38.95), (58.35, 43.1), (XE, 43.1), (XE, 76.38)])]; rim(b, [(XE, 22.3), (XE, 26.4)], 36.0, ROOF)
    curved(b, SCOOP, 13.0, PAR); rim(b, SCOOP[2:], PAR, ROOF); rim(b, SCOOP[:3], PAR, ROOF)
    PAIR = Window(1.4, 2.6, Fixed(1, 2, .05), depth=.22, frame=.06, mat=GREY, use="office")
    for f, y in ((g1, 4.4), (g2, 24.7), (g3, 46.8), (g3, 71.8)):
        for k, v in enumerate((18.1, 22.5, 26.95, 31.25)): f.put(PAIR, f.u_of(XE, y), v, floor=v - .05, room=int(y) + 100 * k)
    for f, y, wd, zs in ((g1, 14.5, 1.15, (18.1, 22.5, 26.95, 31.9)), (g3, 57.4, 1.15, (18.1, 22.5, 26.95, 31.9)), (g1, 19.3, .55, ()), (g3, 62.0, .55, ())):
        z = float(b.ground(XE + .3, y)) + .35; r = f.recess(Void(wd, 34.9 - z, depth=.5, passage=False), f.u_of(XE, y), z, mat=W)
        with f.on(f.u_of(XE, y), 0, lod=COARSE) as p: p.quad((-wd / 2, -.012, z), (wd / 2, -.012, z), (wd / 2, -.012, 34.9), (-wd / 2, -.012, 34.9), "concrete_cast", tint=50)     # from afar the slot is a dark strip
        for v in zs: r.put(Window(wd - .1, 2.7, Fixed(1, 2, .05), depth=.05, frame=.05, mat=GREY, use="office"), r.L / 2, v, floor=v)
    for f, y in ((g1, 9.5), (g3, 66.6)):
        z = float(b.ground(XE + .4, y)) + .03; f.put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), f.u_of(XE, y), z)
        with f.on(f.u_of(XE, y), z + 2.75) as p: p.wall_light("pack")
    # rounded tower
    t = [(58.0, 31.8), TOWER[0]]; e = [TOWER[-1], (58.35, 38.95)]; wall(b, t, 39.1, name="tower, south", shadow=False); wall(b, e, 39.1, name="tower, north", shadow=False); curved(b, TOWER, 13.0, 39.1); K = t[:1] + TOWER + [(57.4, 38.95), (57.4, 31.8)]; wall(b, [(58.35, 38.95), (57.4, 38.95), (57.4, 31.8), (58.0, 31.8)], 39.1, 35.7, name="tower above the roof", shadow=False, collide=False)
    rim(b, K + K[:1], 39.1, 38.7, .22, lod=FINE); level(b, K, 38.7, GRAV, lod=FINE); level(b, K, 39.1, GRAV, lod=COARSE)
    # the two hollows: beams on the outer line, porch roofs, doors
    zp = float(b.ground(62.2, 41.0)) + .03; h.put(Curtain(2.6, 12.6, 2, 6, mat=GREY, glass="glass_curtain", cap=(.06, .08), hcap=(.06, .06), depth=.12, use="lobby"), 2.6, 18.35, floor=18.05); h.put(Window(2.6, 2.6, Fixed(2, 1), depth=.12, mat=GREY, use="lobby"), 2.6, 32.2, floor=31.3)
    lf = Leaf("g", (), stile=.08, handle=None); h.put(Curtain(3.7, 3.35, [.2, .5, .8], [.70], mat=GREY, glass="glass_curtain", cap=(.07, .08), hcap=(.07, .06), depth=.12, use="lobby", doors={1: lf, 2: lf}), h.L / 2, zp, floor=zp)
    with b.at(tint=T): b.box(60.95, XE, 38.7, 43.1, 21.5, 22.15, W, lod=ALL); b.slab([(27.05, 21.45), (31.85, 21.45), (31.85, 22.15), (27.05, 22.15)], 60.65, 61.2, W)
    N = [(58.35, 38.95), (60.3, 38.95), (60.95, 38.75), (61.25, 38.5), (XE, 43.1), (58.35, 43.1)]; S = [(58.0, 31.8), (58.15, 30.7), (58.5, 29.7), (59.05, 28.8), (59.75, 27.95), (60.55, 27.1), (61.2, 26.6), (61.0, 31.8)]
    for q in (N, S): level(b, q, 18.05, GRAV); level(b, q, 17.7, W, down=True, tint=T, lod=MID)
    b.quad((XE, 43.1, 17.7), (XE, 43.1, 18.1), (61.25, 38.5, 18.1), (61.25, 38.5, 17.7), GREY) if False else None
    with b.at(tint=T): b.box(61.0, XE + .02, 38.6, 43.1, 17.65, 18.1, W, lod=ALL); b.box(60.75, 61.22, 26.8, 31.8, 17.65, 18.1, W, lod=ALL)
    N2 = N[:3] + [(61.9, 38.4), (61.9, 43.1), (58.35, 43.1)]; level(b, N2, zp, "walk_concrete"); b.extrude(np.array(N2 if ring_up(N2) else N2[::-1]), zp - .6, zp - .005, "step_concrete", top=False, lod=MID); [b.collide(np.array([(*N2[0], zp), (*N2[i], zp), (*N2[i + 1], zp)]), np.array([[0, 1, 2]])) for i in range(1, len(N2) - 1)]
    b.paving.append(np.round(b.campus(np.array([(61.8, 38.4), (64.6, 38.4), (64.6, 43.0), (61.8, 43.0)], float)), 2).tolist())
    zs = float(b.ground(61.6, 29.3)) + .03; S2 = S[:-2] + [(61.7, 26.6), (61.7, 31.8)]; level(b, S2, zs, "walk_concrete"); b.extrude(np.array(S2 if ring_up(S2) else S2[::-1]), zs - .6, zs - .005, "step_concrete", top=False, lod=MID); [b.collide(np.array([(*S2[0], zs), (*S2[i], zs), (*S2[i + 1], zs)]), np.array([[0, 1, 2]])) for i in range(1, len(S2) - 1)]
    for x, y, z in ((59.9, 41.0, 17.6), (60.1, 29.6, 17.6)): b.mark("light", x, y, z, light="spot")


def ring_up(p):
    x, y = np.array(p, float).T; return (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0


def pergola(b):
    """Slatted roof over the walk along the building, and a second, higher one that leads across the lane to the deck."""
    M = "metal_taupe_light"; z = 18.0
    for x in (61.75, 65.0): b.box(x - .07, x + .07, 9.6, 46.0, z, z + .26, M, lod=MID)
    ys = np.arange(9.75, 45.95, .42)
    for k, y in enumerate(ys): b.box(61.45, 65.3, y - .035, y + .035, z + .26, z + .42, M, skip="", bevel=0, lod=FINE)
    for y in ys[::4]: b.box(61.45, 65.3, y - .12, y + .12, z + .26, z + .42, M, skip="LRD", lod=(1,))
    level(b, rect(61.45, 65.3, 9.6, 46.0), z + .3, M, tint=90, lod=FAR)
    post = lambda x, y, t: (lambda g: (b.box(x - .09, x + .09, y - .09, y + .09, g - .4, t, M, skip="TD", lod=MID, collide=True), b.box(x - .16, x + .16, y - .16, y + .16, g - .05, g + .025, M, skip="D", lod=FINE)))(float(b.ground(x, y)))
    for y in (10.0, 12.5, 16.9, 21.3, 25.7, 34.5, 43.3, 45.6): post(65.0, y, z)
    top = lambda x: 19.72 - .026 * (x - 63.4); X = np.arange(63.55, 71.2, .42)
    for y in (30.1, 34.5, 38.9): b.bar([(63.3, y, top(63.3) - .11), (71.25, y, top(71.25) - .11)], .12, .22, M, lod=MID)
    for x in X: b.box(x - .035, x + .035, 29.8, 39.2, top(x), top(x) + .15, M, bevel=0, lod=FINE)
    for x in X[::4]: b.box(x - .12, x + .12, 29.8, 39.2, top(x), top(x) + .15, M, skip="FBD", lod=(1,))
    [post(x, y, top(x) - .2) for x in (65.0, 70.9) for y in (30.1, 38.9)]


def wing(b):
    """Low delivery wing in the south-east, between the building and the pale block."""
    A, C = [(26.0, -6.9), (41.2, -6.9), (41.2, -5.9), (52.2, -5.9)], [(52.2, -5.75), (61.45, -5.75), (61.45, -.6)]; w = wall(b, A, 17.65, name="delivery wing"); rim(b, A, 17.65, 17.35); level(b, [*A, (52.2, YS), (26.0, YS)], 17.35, GRAV)
    s, (o, e) = w[2], wall(b, [(52.2, YS), *C], 18.95, name="delivery wing, east end")[1:]; rim(b, [(52.2, YS), *C], 18.95, 18.65); level(b, [*C, (54.0, -.6), (54.0, YS), (52.2, YS)], 18.65, GRAV); b.shadow(*prism_mesh(np.array(rect(26.0, 52.2, -5.9, YS)), 9, 17.6)); b.shadow(*prism_mesh(np.array(rect(52.2, 61.45, -5.75, -.6)), 9, 18.9))
    shut = lambda wd, h, n: Door(wd, h, leaves=1, leaf=Leaf("p" * n, tuple((i + 1) / n for i in range(n - 1)), handle=None, hardware=False, stile=.04, kick=.0), mat=PALE, frame=.08, depth=.2, kind="dock", reader=False); g = float(b.ground(46.5, -8.0)) + .03
    s.put(shut(3.4, 3.6, 10), 44.0 - 41.2, g); [s.put(shut(2.6, 2.7, 8), x - 41.2, g + 1.15) for x in (47.9, 50.7)]; o.put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="service"), 57.0 - 52.2, float(b.ground(57.0, -6.6)) + .03); e.put(Door(1.9, 2.3, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service"), 2.6, float(b.ground(62.0, -3.2)) + .03)
    for x in (47.9, 50.7):     # rubber bumpers under the two raised doors
        with s.on(x - 41.2, g + .75) as p: [p.box(c - .13, c + .13, -.14, 0, 0, .4, "paint_black", skip="B", lod=MID) for c in (-.95, .95)]
    for f, u, z in ((s, 2.8, g + 4.0), (s, 8.1, g + 4.3), (e, 2.6, 17.6)):
        with f.on(u, z) as p: p.wall_light("pack")
    for x in (41.9, 46.1):
        with b.at(x, -6.6, float(b.ground(x, -6.6))) as p: p.bollard(1.0, .08, "bronze_ochre")


# ---------------------------------------------------------------- roof
def roof(b):
    """Flat roof, penthouses, cooling towers, ducts and pipe runs at their measured places."""
    ring = [(XW, YS), (54.0, YS), (54.0, -.6), (XE, -.6), (XE, 26.4), (59.75, 27.95), (58.5, 29.7), (58.0, 31.8), (58.35, 38.95), (58.35, 43.1), (XE, 43.1), (XE, 76.0), (17.2, 76.0), (17.2, 77.67), (XW, 77.67)]; x0, x1, y0, y1 = COURT; h = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
    level(b, ring, ROOF, GRAV, tint=100, holes=[[(*p, ROOF) for p in h]]); b.shadow(*prism_mesh(np.array(ring), 6, 36.2)); b.shadow(*prism_mesh(np.array(rect(54.4, XE, 60, 76.3)), 30, PAR))
    B = lambda x0, x1, y0, y1, z, m=PALE, lod=ALL, z0=ROOF, **k: b.box(x0, x1, y0, y1, z0, z, m, skip="D", lod=lod, **k)
    for q, z in (((13.1, 21.9, 32.4, 38.3), 38.05), ((25.35, COURT[0] - .1, 32.2, 38.3), 37.8), ((49.65, 53.2, 32.6, 38.6), 37.75), ((57.7, 60.6, 72.9, 76.1), 37.72)): B(*q, z, W, top=GRAV, tint=T)
    B(14.4, 29.1, 9.7, 21.1, 37.3, "metal_taupe", top="metal_taupe_light"); B(15.1, 18.5, 10.4, 16.0, 40.6, PALE, z0=37.3)      # platform with the cooling towers
    for x in (20.0, 25.3):
        with b.at(x + 1.3, 15.3, 37.3) as p: p.box(-1.3, 1.3, -4.6, 4.6, 0, 2.5, "hvac", skip="D"); p.box(-1.31, 1.31, -4.61, 4.61, .3, 1.5, "louver", skip="TD", lod=MID); [p.revolve(Profile(.95, 2.5).to(.95, 2.85).to(.8, 2.85).to(.8, 2.55), "hvac", n=(14, 0, 0), caps=False) for _ in ()]; [p.at(0, y, 2.5).__enter__().revolve(Profile(.95, 0).to(.95, .35).to(.8, .35).to(.8, .05), "hvac", n=(14, 0, 0), caps=False, lod=FINE) for y in (-3.0, 0, 3.0)]
    B(18.9, 22.1, 5.2, 7.9, 37.7, "hvac"); B(16.4, 19.6, 59.4, 62.1, 37.8, "hvac")
    for q, z in (((39.9, 42.5, 62.7, 65.1), 36.7), ((39.9, 42.8, 60.2, 62.2), 37.2), ((39.9, 41.8, 54.9, 56.9), 36.7), ((42.9, 44.1, 57.3, 58.6), 36.7), ((42.0, 44.2, 12.1, 14.0), 37.0), ((32.3, 33.9, 11.6, 15.0), 37.1), ((21.0, 22.7, 27.3, 28.7), 36.8), ((13.9, 14.9, 25.7, 26.8), 36.6), ((8.4, 12.0, 41.8, 43.2), 36.7), ((21.0, 22.0, 42.4, 44.0), 36.7), ((19.2, 20.4, 73.8, 74.9), 36.7), ((52.2, 53.3, 40.2, 40.7), 36.5), ((58.2, 59.1, 2.4, 3.2), 36.6)): B(*q, z, "hvac" if (q[0] * 7) % 3 > 1 else PALE, MID)
    D = lambda *p, w=1.0, h=.9: b.duct(list(p), w, h, PALE)      # ducts: middle line
    D((12.6, 66.2, 38.0), (12.6, 74.2, 38.0), w=1.5); D((15.2, 66.2, 38.0), (15.2, 73.0, 38.0), w=1.1); D((17.6, 66.2, 37.5), (17.6, 73.0, 37.5)); D((21.4, 66.0, 38.1), (21.4, 72.4, 38.1), w=1.4); D((22.2, 51.9, 38.1), (22.2, 62.3, 38.1), w=1.4); D((25.4, 57.2, 37.4), (25.4, 61.6, 37.4)); D((28.4, 61.6, 38.4), (28.4, 58.0, 38.4), (32.0, 58.0, 38.4), (32.0, 62.4, 38.4))
    D((52.7, 53.9, 38.5), (52.7, 59.2, 38.5)); D((53.4, 56.4, 38.5), (58.9, 56.4, 38.5), (58.9, 62.6, 38.5)); D((52.9, 61.0, 38.0), (52.9, 68.4, 38.0)); D((53.6, 66.6, 38.0), (58.4, 66.6, 38.0), (58.4, 63.6, 38.0)); D((55.3, 69.6, 36.7), (55.3, 74.2, 36.7)); D((53.4, 62.0, 37.6), (57.6, 62.0, 37.6))
    D((41.6, 9.1, 37.8), (51.6, 9.1, 37.8), w=1.2); D((53.0, 5.6, 37.8), (53.0, 19.8, 37.8), (50.8, 19.8, 37.8), (50.8, 23.0, 37.8)); D((52.7, 24.2, 38.4), (52.7, 29.2, 38.4), (56.2, 29.2, 38.4), (56.2, 25.6, 38.4), (58.4, 25.6, 38.4), (58.4, 28.0, 38.0)); D((54.0, 13.8, 38.1), (57.0, 13.8, 38.1), (57.0, 9.0, 38.1), (54.0, 9.0, 38.1)); D((56.4, 15.6, 37.7), (56.4, 19.0, 37.7)); D((57.6, 11.6, 37.6), (60.2, 11.6, 37.6), (60.2, 7.2, 37.6))
    for (x, y), (x2, y2) in (((25.2, 29.4), (52.2, 29.4)), ((25.2, 44.6), (47.6, 44.6)), ((50.4, 44.6), (58.2, 44.6)), ((25.2, 24.6), (25.2, 44.6)), ((18.2, 42.4), (18.2, 54.0)), ((52.4, 44.6), (52.4, 53.4)), ((41.6, 54.4), (52.4, 54.4)), ((26.4, 65.6), (40.0, 65.6)), ((26.0, 65.6), (26.0, 75.6)), ((37.0, 14.2), (51.4, 14.2)), ((41.8, 5.6), (60.4, 5.6)), ((13.8, 28.0), (25.2, 28.0)), ((52.2, 24.6), (52.2, 32.0))):    # pipe trays on low feet
        B(min(x, x2) - .16, max(x, x2) + .16, min(y, y2) - .16, max(y, y2) + .16, ROOF + .32, "metal_taupe", FINE, z0=ROOF + .06, bevel=0)


def build():
    b = Building("emory-clinic-b", "Emory Clinic, Building B", osm=["way/41169860"], origin=(384, 38), angle=1.95, floors=(9.95, 13.65, 18.05, 22.47, 26.9, 31.3)); b.thrift = "far"
    north(b); corner(b); attic(b); back(b); east(b); pergola(b); wing(b); roof(b)
    b.note("emory-clinic-b: storey under the ribbons, doors and the wall behind the gallery's glass are not on any photograph; the entrance of the gallery stands where the brick walk of the garden arrives, the one in the north-west where Emory's map joins the building to the valet circle.")
    b.note("emory-clinic-b: foot of the east side under the pergola, delivery wing, south and west walls follow the lidar in outline; their doors and windows are guesses. Struts and fins are taken from a picture older than the hospital tower (2017).")
    return b


if __name__ == "__main__": build().save(budget=(50000, 8500, 1500), check="--check" in sys.argv)
