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

W, T, RED, DARK, GREY, PALE, GRAV = "precast_panel", 44, "copper_brown", "metal_panel_dark", "aluminium", "metal_panel_light", "roof_gravel"   # the last: old gravel roof, grey brown with paler spots
TINT = 84                                                       # of the gravel: 138/137/143 in the photograph of October 2025
ROOF, TOP, PAR = 35.8, 27.85, 38.33                             # roof; upper edge of the solid walls in north and west; parapet in the east
XW, XE, YS, YN = 1.55, 61.35, -2.9, 76.15
COURT = (28.46, 49.42, 30.0, 40.85)
WG = (57.0, 5.0)                                                # west side: glass storey north of the first and south of the second y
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
    P_ = [(17.8, YN), (17.8, 80.9), (8.0, 80.9), (-1.5, 71.4), (-1.5, 69.0), (XW, 65.95)]; w = wall(b, P_, 28.0, name="north-west block"); e, n, d, s, c = w; rim(b, P_, 28.0, 27.2, .35); level(b, P_ + [(3.0, 65.95), (3.0, 76.3), (17.2, 76.3), (17.2, YN)], 27.2, GRAV, tint=TINT)
    b.shadow(*prism_mesh(np.array(P_ + [(3.0, 65.95), (3.0, 75.9)]), 6, 28.0))
    for k, z in enumerate((9.9, 14.25, 18.6, 22.95)):           # slots, one a storey, as high as the openings round the corner (photographs of March 2017)
        n.put(Window(.72, 2.6, Fixed(1, 2, .05), depth=.45, frame=.05, mat=GREY, use="stair"), n.u_of(13.6, 80.9), z, floor=z - .5)
        with n.on(n.u_of(13.6, 80.9), 0, lod=COARSE) as p: p.quad((-.4, -.012, z), (.4, -.012, z), (.4, -.012, z + 2.6), (-.4, -.012, z + 2.6), "glass_dark")
    e.put(Window(.8, 1.3, Fixed(1, 1), depth=.2, mat=GREY, use="stair"), 2.6, 20.0); zd = float(b.ground(18.4, 78.4)) + .03
    e.put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 2.3, zd); b.garden_wall([(20.2, 79.6), (20.0, 84.2), (17.4, 84.2)], zd + .85, W, thick=.25, coping=.06, coping_mat="concrete_white")
    for k, z in enumerate((9.95, 14.25, 18.6, 22.95)):          # deep openings: seven bays between fins, over them a pale shelf that throws the light in and a row of small panes
        l, h, q = 11.2, 2.62 if k else 2.3, .62; r = d.recess(Void(l, h, depth=q, passage=False), 6.95, z, mat=W); sh = h - .9
        r.put(Curtain(l - .06, h - .06, 7, [sh / h], mat=GREY, glass="glass_window", cap=(.06, .05), hcap=(.06, .05), depth=.05, use="office"), r.L / 2, z + .03, floor=z - .5, room=500 + 20 * k)
        with d.on(6.95, z, lod=MID) as p:
            p.box(-l / 2, l / 2, -.03, q - .06, sh, sh + .28, "concrete_white", tint=96, skip="B", bevel=0)
            for i in range(1, 7): p.box(-l / 2 + l * i / 7 - .09, -l / 2 + l * i / 7 + .09, -.02, q - .06, 0, sh, W, tint=T + 40, skip="BTD", bevel=0)
    for z in (27.05, 25.6, 22.95, 21.22, 18.6, 16.87, 14.25):   # open joints of the panels, they show as fine pale lines
        for f in (n, d, s):
            for u0, u1 in ((0, f.L),) if f is not d or z > 26 else ((0, 1.35), (12.55, f.L)):
                with f.on(u0, z, lod=FINE) as p: p.box(0, u1 - u0, -.012, .0, -.025, .025, W, tint=120, skip="BLR", bevel=0)
    z = float(b.ground(-2.3, 70.2)) + .03; s.put(Door(1.9, 2.35, leaves=2, leaf=Leaf("g", (), stile=.08, handle="long"), transom=.45, mat=GREY, depth=.2, use="lobby", button=True), s.L / 2, z)
    with s.on(s.L / 2, z + 2.95) as p: p.canopy(2.3, 1.2, .14, DARK, rods=0)
    b.box(-3.6, -1.5, 69.0, 71.4, z - .5, z, "walk_concrete", skip="DR", collide=True); b.paving.append(np.round(b.campus(np.array([(-3.6, 69.1), (-3.6, 71.3), (-7.4, 71.3), (-7.4, 69.1)], float)), 2).tolist())


def attic(b):
    """Glass storey under the brown roof edge. North: glazed flush with the edge, two storeys behind one grid (photographs of March 2017). West: set back behind a ledge, brown posts and a brown
    beam, slanting struts; the aerial photograph shows this only at the two ends of the west side, between them the concrete goes up to the roof."""
    N, E = [(54.4, 75.8), (17.25, 75.8), (17.25, 77.45), (5.0, 77.45)], [(54.4, 76.0), (17.2, 76.0), (17.2, 77.67), (XW, 77.67), (XW, YS)]
    w = run(b, N + [(5.0, 76.6), (3.0, 74.6), (3.0, WG[0]), (XW, WG[0])], 34.5, 27.2, mat=DARK, closed=False, name="glass storey", shadow=False, collide=False); v = run(b, [(XW, WG[1]), (3.0, WG[1]), (3.0, YS)], 34.5, 27.2, mat=DARK, closed=False, name="glass storey, south", shadow=False, collide=False)
    for f in (w[0], w[2]):
        n = round(f.L / 4.6); f.put(Curtain(f.L - .1, 7.0, 4 * n, [.16, .335, .50, .56, .72, .885], mat=GREY, glass="glass_window", cap=(.035, .03), hcap=(.05, .04), depth=.05, use="office"), f.L / 2, 27.35, floor=26.9)
        for i in range(n + 1):
            with f.on(.1 + (f.L - .2) * i / n, 0, lod=MID) as p: p.box(-.11, .11, -.07, .02, 27.3, 34.4, GREY, tint=70, skip="BTD", bevel=0)
        with f.on(0, 0, lod=MID) as p: p.box(0, f.L, -.06, .02, 30.83, 31.15, GREY, tint=80, skip="BLR", bevel=0)
    for f in (w[4], w[5], v[1]):
        f.put(Curtain(f.L - .2, 7.0, max(1, round(f.L / 2.4)), [.45, .52], mat="copper_dark", glass="glass_dark", cap=(.07, .09), hcap=(.08, .06), depth=.06, use="office"), f.L / 2, 27.35, floor=26.9)
        with f.on(0, 0, lod=MID) as p: p.box(0, f.L, -.16, .02, 31.0, 31.38, "copper_dark", skip="BLR", bevel=0)
    for x, y in ((5.0, 77.03), (3.0, 70.5), (3.0, 57.45), (3.0, 4.55), (3.0, -2.3)):    # brown posts
        with b.at(x, y, 0, lod=MID) as p: p.box(-.42, .02, -.4, .4, 27.2, 34.5, "copper_dark", skip="TDR", bevel=0)
    for i in (0, 2): p, q = N[i], N[i + 1]; b.quad((*q, 34.5), (*p, 34.5), (*E[i], 34.5), (*E[i + 1], 34.5), "paint_umber", lod=MID)
    for y0, y1 in ((WG[0], 77.45), (YS, WG[1])): b.poly([(3.0, 74.6 if y1 > 60 else y1, 34.5), (3.0, y0, 34.5), (XW, y0, 34.5), (XW, y1, 34.5)] + ([(5.0, 77.45, 34.5), (5.0, 76.6, 34.5)] if y1 > 60 else []), "copper_dark", lod=MID); level(b, [(XW, y0), (3.0, y0), (3.0, min(y1, 65.95)), (XW, min(y1, 65.95))], 27.2, GRAV, tint=TINT, lod=MID)
    run(b, E, 35.98, 34.5, mat=RED, closed=False, name="roof edge", shadow=False, collide=False); rim(b, E, 35.98, ROOF, .22, RED, tint=128, lod=FINE)
    q = inner(E, .04); [b.quad((*q[i + 1], ROOF), (*q[i], ROOF), (*q[i], 35.98), (*q[i + 1], 35.98), RED, tint=128, lod=(1,)) for i in range(len(E) - 1)]      # its back in the middle stage
    b.quad((3.0, YS + .02, 27.2), (XW, YS + .02, 27.2), (XW, YS + .02, 34.5), (3.0, YS + .02, 34.5), W, tint=T)      # inner side of the south wall, the end of the ledge
    for y, arms in ((70.6, (3.6, -3.6)), (58.1, (3.6,)), (3.9, (-3.6,))):   # struts from the ledge out to the roof edge
        for k in arms:
            A, C = np.array((XW + .45, y + .12 * np.sign(k), 27.2)), np.array((XW + .3, y + k, 34.5)); b.pipe([tuple(A), tuple(C)], .16, "concrete_white", n=(6, 4, 0), lod=MID, caps=False)


# ---------------------------------------------------------------- west, south, court
def back(b):
    """Sides that only the air sees: west wall above the link of the tower, south wall, inner court."""
    w = wall(b, [(XW, 65.95), (XW, WG[0]), (XW, WG[1]), (XW, YS)], [TOP, 34.5, TOP], 7.0, name="west wall"); f = w[1]; [rim(b, q, TOP, 27.2, .3) for q in ([(XW, 65.95), (XW, WG[0])], [(XW, WG[1]), (XW, YS)])]; r = f.recess(Void(11.2, 8.0, depth=1.8, passage=False), f.u_of(XW, 33.8), 18.9, mat=W); r.zone(25.9, 27.0, RED)
    for v in (19.3, 23.5): r.put(RIBBON(10.6, 7, 1.7), r.L / 2, v, floor=v - .85)
    for y in (17.0, 8.4):                                        # window groups; the upper two rows show in the aerial photograph
        for v in (14.55, 18.92, 23.27, 27.6, 31.9): f.put(RIBBON(5.6, 4, 1.8 if v < 31 else 1.7), f.u_of(XW, y), v, floor=v - .85)
    s = wall(b, [(XW, YS), (54.0, YS), (54.0, -.6)], 35.98, 7.5, name="south wall"); q = s[0]; z = 18.6         # seen only over the delivery yard: carried on like the east wall, a guess
    for k, v in enumerate((18.9, 22.5, 26.95, 31.25)): q.put(Window(1.4, 2.6, Fixed(1, 2, .05), depth=.22, frame=.06, mat=GREY, use="office"), q.u_of(46.6, YS), v, floor=v - .05, room=300 + 100 * k)
    r = q.recess(Void(1.15, 34.9 - z, depth=.5, passage=False), q.u_of(50.6, YS), z, mat=W); [r.put(Window(1.05, 2.7, Fixed(1, 2, .05), depth=.05, frame=.05, mat=GREY, use="office"), r.L / 2, v, floor=v) for v in (22.5, 26.95, 31.9)]
    with q.on(q.u_of(50.6, YS), 0, lod=COARSE) as p: p.quad((-.575, -.012, z), (.575, -.012, z), (.575, -.012, 34.9), (-.575, -.012, 34.9), "concrete_cast", tint=50)
    rim(b, [(XW + .22, YS), (54.0, YS), (54.0, -.6)], 35.98, ROOF, .25)
    x0, x1, y0, y1 = COURT; C = [(x0, y0), (x0, y1), (x1, y1), (x1, y0), (x0, y0)]; c = wall(b, C, 36.25, 27.3, name="court", shadow=False, collide=False); level(b, rect(x0, x1, y0, y1), 27.3, "roof_membrane_grey", tint=40)
    for g in c[1:4]: [g.put(RIBBON(g.L - 1.0, round((g.L - 1) / 1.5), 1.9), g.L / 2, v, floor=v - .85) for v in (28.6, 32.7)]
    o = [(x0 - .4, y0 - .4), (x1 + .4, y0 - .4), (x1 + .4, y1 + .4), (x0 - .4, y1 + .4)]; i = rect(x0, x1, y0, y1)
    for k in range(4): m = (k + 1) % 4; b.quad((*o[k], 36.25), (*o[m], 36.25), (*i[m], 36.25), (*i[k], 36.25), W, tint=T + 40, lod=MID); b.quad((*o[k], ROOF), (*o[m], ROOF), (*o[m], 36.25), (*o[k], 36.25), W, tint=T, lod=MID)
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
    rim(b, K + K[:1], 39.1, 38.7, .22, lod=FINE); level(b, K, 38.7, GRAV, tint=TINT, lod=FINE); level(b, K, 39.1, GRAV, tint=TINT, lod=COARSE)
    # the two hollows: beams on the outer line, porch roofs, doors
    zp = float(b.ground(62.2, 41.0)) + .03; h.put(Curtain(2.6, 12.6, 2, 6, mat=GREY, glass="glass_curtain", cap=(.06, .08), hcap=(.06, .06), depth=.12, use="lobby"), 2.6, 18.35, floor=18.05); h.put(Window(2.6, 2.6, Fixed(2, 1), depth=.12, mat=GREY, use="lobby"), 2.6, 32.2, floor=31.3)
    lf = Leaf("g", (), stile=.08, handle=None); h.put(Curtain(3.7, 3.35, [.2, .5, .8], [.70], mat=GREY, glass="glass_curtain", cap=(.07, .08), hcap=(.07, .06), depth=.12, use="lobby", doors={1: lf, 2: lf}), h.L / 2, zp, floor=zp)
    with b.at(tint=T): b.box(60.95, XE, 38.7, 43.1, 21.5, 22.15, W, lod=ALL); b.slab([(27.05, 21.45), (31.85, 21.45), (31.85, 22.15), (27.05, 22.15)], 60.65, 61.2, W)
    N = [(58.35, 38.95), (60.3, 38.95), (60.95, 38.75), (61.25, 38.5), (XE, 43.1), (58.35, 43.1)]; S = [(58.0, 31.8), (58.15, 30.7), (58.5, 29.7), (59.05, 28.8), (59.75, 27.95), (60.55, 27.1), (61.2, 26.6), (61.0, 31.8)]
    for q in (N, S): level(b, q, 18.05, GRAV, tint=TINT); level(b, q, 17.7, W, down=True, tint=T, lod=MID)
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
    A, C = [(26.0, -6.9), (41.2, -6.9), (41.2, -5.9), (52.2, -5.9), (52.2, -5.75)], [(52.2, -5.75), (61.45, -5.75), (61.45, -.6)]; w = wall(b, A, 17.65, name="delivery wing"); rim(b, A, 17.65, 17.35); wall(b, [(26.0, YS), (26.0, -6.9)], 17.65, name="delivery wing, west end", shadow=False); rim(b, [(26.0, YS), (26.0, -6.9)], 17.65, 17.35); level(b, [*A, (52.2, YS), (26.0, YS)], 17.35, "roof_tpo", tint=100)
    s, (o, e) = w[2], wall(b, [(52.2, YS), *C], 18.95, name="delivery wing, east end")[1:]; rim(b, [(52.2, YS), *C], 18.95, 18.65); level(b, [*C, (54.0, -.6), (54.0, YS), (52.2, YS)], 18.65, GRAV, tint=TINT); b.shadow(*prism_mesh(np.array(rect(26.0, 52.2, -5.9, YS)), 9, 17.6)); b.shadow(*prism_mesh(np.array(rect(52.2, 61.45, -5.75, -.6)), 9, 18.9))
    shut = lambda wd, h, n: Door(wd, h, leaves=1, leaf=Leaf("p" * n, tuple((i + 1) / n for i in range(n - 1)), handle=None, hardware=False, stile=.04, kick=.0), mat=PALE, frame=.08, depth=.2, kind="dock", reader=False); g = float(b.ground(46.5, -8.0)) + .03
    s.put(shut(3.4, 3.6, 10), 44.0 - 41.2, g); [s.put(shut(2.6, 2.7, 8), x - 41.2, g + 1.15) for x in (47.9, 50.7)]; o.put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="service"), 57.0 - 52.2, float(b.ground(57.0, -6.6)) + .03); e.put(Door(1.9, 2.3, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service"), 2.6, float(b.ground(62.0, -3.2)) + .03)
    for x in (47.9, 50.7):     # rubber bumpers under the two raised doors
        with s.on(x - 41.2, g + .75) as p: [p.box(c - .13, c + .13, -.14, 0, 0, .4, "paint_black", skip="B", lod=MID) for c in (-.95, .95)]
    for f, u, z in ((s, 2.8, g + 4.0), (s, 8.1, g + 4.3), (e, 2.6, 17.6)):
        with f.on(u, z) as p: p.wall_light("pack")
    for x in (41.9, 46.1):
        with b.at(x, -6.6, float(b.ground(x, -6.6))) as p: p.bollard(1.0, .08, "bronze_ochre")


# ---------------------------------------------------------------- roof
def house(b, x0, x1, y0, y1, z, r=0, louver=()):
    """Low house on the roof: plastered walls, a thin pale edge, the roofing of the big roof on top. r: round corners; louver: side ("F" south, "B" north, "L" west, "R" east), place along it (0 to 1), width, height."""
    c = [(x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90)]
    arc = lambda n, q: [(q[0] + r * np.cos(np.radians(q[2] + 90 * k / n)), q[1] + r * np.sin(np.radians(q[2] + 90 * k / n))) for k in range(n + 1)]
    for lod, n in ((FINE, 5), ((1,), 2), (COARSE, 1)) if r else ((ALL, 0),):
        P = [p for q in c for p in arc(n, q)] if n else [(q[0], q[1]) for q in c]; m = len(P); s = np.r_[0, np.cumsum([np.hypot(P[(k + 1) % m][0] - P[k][0], P[(k + 1) % m][1] - P[k][1]) for k in range(m)])]
        for k in range(m):
            a, e = P[k], P[(k + 1) % m]; b.quad((*a, ROOF), (*e, ROOF), (*e, z), (*a, z), W, uv=[(s[k], ROOF), (s[k + 1], ROOF), (s[k + 1], z), (s[k], z)], tint=T + 30, lod=lod)
        level(b, P, z, GRAV, tint=TINT, lod=lod)
    P = [p for q in c for p in (arc(5, q) if r else [(q[0], q[1])])]; o = [(p[0] + .05 * np.sign(p[0] - (x0 + x1) / 2), p[1] + .05 * np.sign(p[1] - (y0 + y1) / 2)) for p in P]; n = [(p[0] - .1 * np.sign(p[0] - (x0 + x1) / 2), p[1] - .1 * np.sign(p[1] - (y0 + y1) / 2)) for p in P]; m = len(P)
    for k in range(m):                                          # pale edge: outside, top, inside
        l = (k + 1) % m; b.quad((*o[k], z - .14), (*o[l], z - .14), (*o[l], z + .07), (*o[k], z + .07), "concrete_white", tint=70, lod=FINE); b.quad((*o[k], z + .07), (*o[l], z + .07), (*n[l], z + .07), (*n[k], z + .07), "concrete_white", tint=70, lod=MID); b.quad((*n[l], z), (*n[k], z), (*n[k], z + .07), (*n[l], z + .07), "concrete_white", tint=60, lod=FINE)
    b.shadow(*prism_mesh(np.array(rect(x0, x1, y0, y1)), ROOF, z)); b.collide_box(x0, x1, y0, y1, ROOF, z)
    side = {"F": (x0, y0, 0, x1 - x0), "R": (x1, y0, 90, y1 - y0), "B": (x1, y1, 180, x1 - x0), "L": (x0, y1, 270, y1 - y0)}
    for d, u, w, h in louver:
        x, y, a, l = side[d]
        with b.at(x, y, ROOF, rot=a) as q:
            u0 = l * u - w / 2; q.box(u0 - .05, u0 + w + .05, -.05, .02, .5, .55 + h, GREY, tint=60, skip="B", lod=FINE); q.box(u0, u0 + w, -.07, .0, .55, .5 + h, "louver", skip="B", lod=MID)


def intake(b, x0, x1, y0, y1, z, hole):
    """Square housing with a big round dark mouth in its lid; hole: half axes of the mouth."""
    x, y = (x0 + x1) / 2, (y0 + y1) / 2; b.box(x0, x1, y0, y1, ROOF, z, "metal_panel_light", top=GRAV, tint=60, skip="D"); [b.box(*q, z - .1, z + .05, GREY, tint=60, lod=FINE) for q in ((x0 - .05, x1 + .05, y0 - .05, y0 + .06), (x0 - .05, x1 + .05, y1 - .06, y1 + .05), (x0 - .05, x0 + .06, y0 + .06, y1 - .06), (x1 - .06, x1 + .05, y0 + .06, y1 - .06))]
    for lod, n in ((FINE, 20), ((1,), 10)):
        e = lambda k, h: [(x + hole[0] * k * np.cos(t), y + hole[1] * k * np.sin(t), h) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)]; A, B, C = e(1.07, z + .2), e(1.0, z + .2), e(1.07, z + .01)
        for i in range(n):
            j = (i + 1) % n; b.quad(C[i], C[j], A[j], A[i], "hvac", lod=lod)
            if lod == FINE: b.quad(A[i], A[j], B[j], B[i], "hvac", lod=lod); b.quad(B[i], B[j], e(1.0, z + .06)[j], e(1.0, z + .06)[i], "roof_metal_dark", tint=40, lod=lod)
        b.poly(e(1.0, z + .06) if lod == FINE else e(1.07, z + .2), "roof_metal_dark", tint=30, lod=lod)
    for k in (-.5, 0, .5): b.box(x - hole[0] * (1 - k * k) ** .5, x + hole[0] * (1 - k * k) ** .5, y + hole[1] * k - .03, y + hole[1] * k + .03, z + .13, z + .18, "hvac", skip="D", lod=FINE)


J, P, G = "insulation_white", "paint_white", "galvanized"
DUCTS = [   # line of the middle (x, y, height above the roof), width, height (0: round, width = diameter), material, distance of the stands. Traced in the oblique photographs of 2024, heights from the lidar
    ([(15, 6, .75), (15.9, 6, .75), (15.9, 8.8, .75), (15.9, 8.8, 2.4), (15.9, 10.3, 2.4)], .7, .6, J, 2.6),  # pale line from this unit to the tall box
    ([(41.7, 9.1, 0), (41.7, 9.1, 1.95), (52, 9.1, 1.95)], 1.15, 1, J, 2.6),  # tops 2.4 to 2.5 m
    ([(52.7, 8.2, 2.3), (52.7, 14, 2.3), (52.7, 14, 0)], 1.2, 1, J, 2.6),  # tops 2.7 to 2.8 m
    ([(53.4, 12.3, 2.35), (57.2, 12.3, 2.35), (57.2, 12.3, 0)], 1, .95, J, 2.6),  # tops 2.8 to 2.9 m
    ([(51.8, 6.6, 0), (51.8, 6.6, 2), (56.2, 6.6, 2), (56.2, 9.8, 2), (60.1, 9.8, 2), (60.1, 12.8, 2.05), (58.6, 13.8, 2.1), (55.5, 14.3, 2.1), (55.5, 17.9, 2.1), (52, 17.9, 2.1), (52, 17.9, 0)], .9, 0, J, 2.6),  # tops 2.4 to 2.5 m
    ([(60, 15.1, 0), (60, 15.1, 1.85), (56.8, 15.1, 1.85), (56.4, 18.8, 1.8), (54.5, 19.3, 1.8)], .6, 0, J, 2.6),  # tops 2.1 to 2.2 m
    ([(54.6, 19.7, 2.1), (50.6, 19.7, 2.1), (50.6, 23.1, 2.1), (50.6, 23.1, 0)], 1, 0, J, 2.6),  # tops 2.5 to 2.6 m
    ([(54.7, 7.9, 1.8), (54.7, 10.7, 1.8), (57.6, 10.9, 1.8)], .8, .7, J, 2.6),  # tops 2.1 to 2.2 m
    ([(52, 16.2, 1.75), (54.5, 16.2, 1.75)], .8, .7, J, 2.6),  # tops 2.1 to 2.2 m
    ([(52.7, 22.9, 0), (52.7, 22.9, 2.2), (52.7, 29.2, 2.22), (56.6, 29.2, 2.22), (57.6, 27.2, 2.2), (55.4, 26.8, 2.2)], 1.25, 0, J, 2.6),  # tops 2.8 to 2.9 m
    ([(54.6, 24.7, 1.75), (58.4, 24.7, 1.75), (58.4, 29.6, 1.75)], .95, .8, J, 2.6),  # tops 2.1 to 2.2 m
    ([(54.4, 22.9, .85), (54.4, 26.3, .85)], .8, .7, G, 2.6),  # tops 1.2 to 1.3 m beside the big one
    ([(52.9, 60, 0), (52.9, 60, 2.32), (52.9, 56.5, 2.32), (58, 56.5, 2.32), (58.1, 60.3, 2.3), (58.6, 62.6, 1.95), (58.4, 66.9, 1.95), (52.6, 66.9, 1.93), (52.6, 68.9, 1.88), (52.6, 68.9, 0)], 1.45, 0, P, 2.3),  # tops 3.0 to 3.1 m in the south, 2.6 to 2.8 m in the north
    ([(52.6, 53.8, 2.4), (52.6, 55.8, 2.4)], 1.2, 1, P, 2.6),  # tops 2.9 to 3.0 m, bright block at its south end
    ([(52.2, 61.7, 1.85), (56.9, 61.7, 1.85), (56.9, 65.9, 2)], .85, .75, J, 2.6),  # tops 2.1 to 2.5 m, inside the big loop
    ([(52.4, 63.9, 1.8), (55.6, 63.9, 1.8), (55.6, 63.9, 0)], .8, .7, J, 2.6),  # tops 2.1 to 2.2 m
    ([(53.8, 60.5, 1.05), (57.6, 60.5, 1.05)], .8, .6, G, 2.6),  # tops 1.3 to 1.5 m
    ([(58.3, 70.9, 0), (58.3, 70.9, 2.95), (58.3, 75.8, 2.95)], .5, .5, J, 6),  # tops 3.1 to 3.2 m in one line over the corner house
    ([(12.7, 66.4, 0), (12.7, 66.4, 2.15), (12.7, 74.1, 2.15), (15, 74, 2.15)], 1.2, 1, J, 2.6),  # tops 2.6 to 2.7 m
    ([(15.2, 66.4, 0), (15.2, 66.4, 2.15), (15.2, 72.8, 2.15)], 1.05, 1, J, 2.6),  # tops 2.6 to 2.7 m
    ([(14.6, 73, 1.75), (18.4, 73, 1.75)], .95, .8, P, 2.6),  # bright bar at the north end of the four ducts, tops 2.1 to 2.2 m
    ([(17.8, 66.4, 0), (17.8, 66.4, 1.75), (17.8, 72.5, 1.75)], 1, .8, J, 2.6),  # tops 2.1 to 2.2 m
    ([(21.6, 66, 2.2), (21.6, 72.3, 2.2), (21.6, 72.3, 0)], 1.25, 1, J, 2.6),  # tops 2.7 to 2.8 m
    ([(22.06, 67.27, 2.29), (22.06, 69.17, 2.29)], 1.9, 1.1, P, 9),  # very bright block 2 m wide on this duct
    ([(11.6, 65.36, .95), (23, 65.36, .95)], .9, .65, J, 2.6),  # tops 1.2 to 1.4 m, pale band along the south ends of the four ducts
    ([(22.3, 51.8, 0), (22.3, 51.8, 2.2), (22.3, 62.6, 2.2)], 1.35, 1, J, 1.35),  # tops 2.7 to 2.8 m
    ([(21, 63, .95), (36, 63, .95)], .85, .65, J, 2.6),  # tops 1.2 to 1.4 m in one line along the north ends
    ([(25.3, 56.8, 1.75), (25.3, 62.2, 1.75)], .9, .8, J, 2.6),  # tops 2.1 to 2.2 m
    ([(27.2, 57.2, 1.75), (27.2, 62.2, 1.75)], .8, .8, J, 2.6),  # tops 2.1 to 2.2 m
    ([(26.1, 57, .95), (28.2, 57, .95)], .8, .8, P, 9),  # bright bar in front of the two ducts, tops 1.4 m
    ([(28.6, 61.8, 0), (28.6, 61.8, 2.55), (28.6, 57.9, 2.55), (32, 57.9, 2.55), (32, 62.3, 2.5), (32, 62.3, 0)], 1.05, 0, P, 2.6),  # tops 3.0 to 3.1 m
    ([(34.9, 57, 1.7), (34.9, 60.4, 1.8), (34, 62.6, 1.8)], .6, 0, J, 2.6),  # tops 2.1 to 2.2 m, thin bent line
]


def bend(path, r, n):
    """Line with its corners rounded: n pieces each."""
    q = [np.array(p, float) for p in path]; out = [q[0]]
    for a, m, c in zip(q, q[1:], q[2:]):
        u, v = a - m, c - m; lu, lv = np.linalg.norm(u), np.linalg.norm(v); t = min(r, .45 * lu, .45 * lv); A, C = m + u / lu * t, m + v / lv * t; out += [(1 - k) ** 2 * A + 2 * k * (1 - k) * (.36 * m + .32 * (A + C)) + k * k * C for k in np.linspace(0, 1, n + 1)]
    return [tuple(p) for p in out + [q[-1]]]


def ducts(b):
    """The white air ducts in four groups: loops that come out of the roof, run on low stands and go down again."""
    with b.at(0, 0, ROOF) as p:
        for path, w, h, mat, every in DUCTS:
            kw = dict(round=True) if not h else dict(h=h); kw["tint"] = 128 if mat == G else 205; big = w * (h or w) > 1.25
            p.duct_run(path if not h else bend(path, .75 * w, 3), w, mat=mat, every=every, lod=(0,), shadow=big, **kw); p.duct_run(path if not h else bend(path, .75 * w, 1), w, mat=mat, every=every, lod=(1,), solid=False, shadow=False, **kw)
            if big: p.duct_run(path, w, h=h or w, mat=mat, tint=205, lod=(2,), far=True, solid=False, shadow=False)


def roof(b):
    """Flat roof with its low houses and the ducts; machines, walkways and dirt stand in roofs/emory-clinic-b.json."""
    ring = [(XW, YS), (54.0, YS), (54.0, -.6), (XE, -.6), (XE, 26.4), (59.75, 27.95), (58.5, 29.7), (58.0, 31.8), (58.35, 38.95), (58.35, 43.1), (XE, 43.1), (XE, 76.0), (17.2, 76.0), (17.2, 77.67), (XW, 77.67)]; x0, x1, y0, y1 = COURT; h = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
    level(b, ring, ROOF, GRAV, tint=TINT, holes=[[(*p, ROOF) for p in h]]); b.shadow(*prism_mesh(np.array(ring), 6, 36.2)); b.shadow(*prism_mesh(np.array(rect(54.4, XE, 60, 76.3)), 30, PAR))
    house(b, 13.1, 21.9, 32.4, 38.3, 38.05, louver=[("B", .3, 1.6, .9), ("B", .62, 1.6, .9)])       # stairs and lifts beside the court
    house(b, 25.35, COURT[0] - .1, 32.2, 38.3, 37.8, louver=[("B", .5, 1.2, .8)]); house(b, 49.65, 53.2, 32.6, 38.6, 37.75, r=.8); house(b, 57.2, 60.6, 72.8, 76.1, 37.75)
    intake(b, 16.4, 19.7, 59.4, 62.1, 37.95, (1.3, .95)); intake(b, 18.9, 22.1, 5.2, 7.9, 37.88, (.7, .7)); ducts(b)


def build():
    b = Building("emory-clinic-b", "Emory Clinic, Building B", osm=["way/41169860"], origin=(384, 38), angle=1.95, floors=(9.95, 13.65, 18.05, 22.47, 26.9, 31.3)); b.thrift = "far"
    north(b); corner(b); attic(b); back(b); east(b); pergola(b); wing(b); roof(b)
    b.note("emory-clinic-b: storey under the ribbons, doors and the wall behind the gallery's glass are not on any photograph; the entrance of the gallery stands where the brick walk of the garden arrives, the one in the north-west where Emory's map joins the building to the valet circle.")
    b.note("emory-clinic-b: foot of the east side under the pergola, delivery wing, south and west walls follow the lidar in outline; their doors and windows are guesses. Glass storey, slanting struts and deep windows of the north-west corner after two photographs of March 2017 taken before the hospital tower was finished; the glass on the west side shows only at its two ends in the aerial photograph, the plain wall between them is an interpretation.")
    b.foot_ok(7, "reveals of the roller door: its floor is level, the yard in front of it slopes", x=44, y=-5.8, r=2.2)
    b.foot_ok(4, "the glass of the gallery runs down to the lawn on both sides of the landing at its door", x=36.44, y=79.1, r=1)
    return b


if __name__ == "__main__": build().save(budget=(50000, 8500, 1500), check="--check" in sys.argv)
