"""Former children's hospital, south block of 2007: a wide box of cream precast panels with tan brick at its foot, a glass drum of four storeys under a broad pale eave at the
entrance off Uppergate Drive, a white steel canopy on six ochre columns beside it, a higher part with two landing pads in the north, a brick tower and a low wing with cooling
towers. Way 122487428. Closed since September 2024: no name, no sign on it.

Frame: origin (409.9, 284.2), x to the east, y to the north (.35 degrees), z height minus 280 m.
MEASURED: walls, parapets, drum, porch, canopy, pads and cooling towers from the lidar of 2018 (+-.1 m); windows of the east and north sides from calibrated aerials of June 2024
(+-.3 m). READ OFF a photograph of the south entrance: panels, ledges, frieze, window bars, brick infill, drum, canopy. GUESSED: the west side, which repeats the bays of the
others, and the service doors."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.mesh import prism_mesh
from centre_hospital import level, rect, run
from centre_clinic_b import rim
import numpy as np

W, T, STONE, GREY, GRAV, FL = "precast_panel", 205, "cast_stone", "aluminium", "roof_gravel", 15.22
XW, XE, YS, YN, NE, NN = -1.5, 67.05, -.5, 66.7, 75.2, 84.6
MT, MR, NT, NR, TT = 35.45, 34.73, 42.2, 41.72, 53.2              # parapets and roofs of the south part, the north part, the brick tower
BAY = 9.1
SOUTH, EAST = [3.3 + BAY * k for k in range(6)], [18.7 + BAY * k for k in range(4)]
WEST = [4.95 + BAY * k for k in range(7)]
LEDGE = dict(h=.16, out=.07, ext=.10, mat=STONE)
four = lambda w, h=2.5: Curtain(w, h, 4, [.36], mat=GREY, glass="glass_window", cap=(.07, .05), hcap=(.07, .05), depth=.12, use="hall")
TALL = Curtain(3.4, 6.0, 3, [.2, .4, .6, .8], mat=GREY, glass="glass_window", cap=(.07, .06), hcap=(.07, .06), depth=.14, use="lobby")


def ledge(f, u, w, z):
    with f.on(u, z) as p: p.box(-w / 2 - .18, w / 2 + .18, -.14, .02, 0, .17, STONE, skip="B", lod=MID)


def bays(b, f, us, ground, top=True):
    """The pattern of the photograph: wide window on top, a narrower one below it, tall glass between stone piers at the ground, tan brick at the joint of two bays."""
    for u in us:
        if top: f.put(four(6.3), u, 28.85, floor=27.9); ledge(f, u, 6.3, 31.42)
        if ground is None: continue
        f.put(four(4.2), u, 24.0, floor=23.05); ledge(f, u, 4.2, 26.57); z = max(ground, float(max(b.ground(*f.point(u + d, .4)) for d in (-1.6, 0, 1.6))) + .06); f.put(Curtain(3.4, 21.4 - z, 3, [.2, .4, .6, .8], mat=GREY, glass="glass_window", cap=(.07, .06), hcap=(.07, .06), depth=.14, use="lobby"), u, z, floor=ground); ledge(f, u, 3.4, 21.46)
        for s in (-1, 1):
            c = u + s * BAY / 2
            if 1.3 < c < f.L - 1.3 and not (s < 0 and any(abs(v + BAY / 2 - c) < .1 for v in us)):
                zb = float(min(b.ground(*f.point(c + d, .4)) for d in (-1.3, 1.3))) - .4; f.put(Window(.42, 1.7, Fixed(1, 1), depth=.10, frame=.05, mat="bronze_dark", use="hall"), c, 16.7)
                with f.on(c, 0) as p: [p.box(a, e, -.05, .02, z0, z1, "brick_buff", skip="B", tint=112, lod=MID) for a, e, z0, z1 in ((-1.35, -.24, zb, 19.0), (.24, 1.35, zb, 19.0), (-.24, .24, zb, 16.68), (-.24, .24, 18.42, 19.0))]; p.quad((-1.35, -.05, zb), (1.35, -.05, zb), (1.35, -.05, 19.0), (-1.35, -.05, 19.0), "brick_buff", tint=112, lod=FAR)
                with f.on(c, 0, lod=FINE) as p: [p.quad((-1.35, -.056, z), (1.35, -.056, z), (1.35, -.056, z + .3), (-1.35, -.056, z + .3), "brick_red") for z in (16.15, 18.62)]; p.box(-1.4, 1.4, -.1, .02, 19.0, 19.14, STONE, skip="B")
                f.put(Window(.45, .45, Fixed(1, 1), depth=.08, frame=.05, mat="spandrel_teal", use="hall"), c, 24.9)


def crown(w, top, sides=None):
    """Three lines, a frieze of darker panels with small pale squares, a plain top edge."""
    kw = dict(sides=sides) if sides else {}
    for z in (top - 2.25, top - 2.0, top - 1.75): w.band(z, P.band(.05, .09), STONE, lod=MID, **kw)
    w.band(top - 1.5, P.band(.03, .8), STONE, tint=104, **kw); w.band(top - .5, Profile(0, 0).to(.10, .03).to(.16, .14).to(.16, .5).to(0, .5), W, tint=T, **kw)


def south_part(b):
    p = [(-.8, 65.0), (XW, 65.0), (XW, YS), (53.9, YS), (53.9, 3.65), (XE, 3.65), (XE, YN)]; w = run(b, p, MT, mat=W, tint=T, closed=False, name="south part", shadow=False); rim(b, p[1:], MT, MR, .3, W, tint=T)
    r = [*p[1:], (14.6, YN), (14.6, 65.0)]; level(b, r, MR, GRAV, tint=104); b.shadow(*prism_mesh(np.array(r), 10, MT)); crown(w, MT); ws, s, n, s2, e = w[1], w[2], w[3], w[4], w[5]
    w.zone(-9, 22.0, W, tint=T - 26); w.band(22.0, P.belt(.30, .08), STONE)
    u = lambda x: x - XW; bays(b, s, [u(x) for x in SOUTH[3:]], FL); bays(b, s, [u(x) for x in SOUTH[:3]], None); bays(b, ws, [65.0 - y for y in WEST], FL); bays(b, e, [y - 3.65 for y in EAST], FL)
    for f, us in ((s, [u(x) for x in SOUTH[3:]]), (ws, [65.0 - y for y in WEST]), (e, [y - 3.65 for y in EAST])):     # frieze: small pale squares over the joints
        for v in us:
            for c in (v - BAY / 2, v):
                if .6 < c < f.L - .6:
                    with f.on(c, MT - 1.28, lod=FINE) as q: q.box(-.2, .2, -.07, .02, 0, .4, "concrete_white", skip="B")
    e.pier(7.0, 10.3, 14, 33.0, .06, mat="brick_buff", name="brick field"); g = float(b.ground(XE + .7, 11.6)) + .03; e.put(Door(1.9, 2.3, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 8.65, g); e.put(Curtain(4.4, 11.4, 4, [.09, .18, .27, .36, .45, .54, .63, .72, .81, .90], mat=GREY, glass="glass_window", cap=(.07, .06), hcap=(.07, .06), depth=.14, use="lobby"), 4.3, 15.35, floor=FL); e.put(four(4.4), 4.3, 28.85); [e.put(four(6.3 if z > 27 else 4.2), 55.0 - 3.65, z) for z in (28.85, 24.0)]; q = run(b, [(XE, 63.6), (NE + .05, 63.6), (NE + .05, 67.9), (NE - .1, 67.9)], 42.8, mat="brick_buff", tint=112, closed=False, name="brick shaft", shadow=False); level(b, rect(XE, NE + .05, 63.6, 67.9), 42.78, GRAV, tint=104); q.band(42.4, P.belt(.4, .10), STONE); s2.put(four(4.2), 6.8, 24.0); s2.put(four(6.3), 6.8, 28.85)
    with e.on(8.65, g + 2.8) as q: q.wall_light("pack")
    for q, z in ((rect(28.4, 38.8, 19.0, 28.8), 40.7),):          # penthouse
        k = run(b, q, z, MR, mat=W, tint=T, name="penthouse", shadow=False, collide=False); level(b, q, z - .02, GRAV, tint=104); k.band(z - .3, P.belt(.3, .08), GREY); k[0].put(Panel(3.0, 1.8, "louver", .06), 5.2, 36.6)
    for x0, x1, y0, y1, h in ((18.6, 21.0, 16.0, 25.2, 1.6), (21.0, 28.4, 22.6, 24.6, 1.2), (47.0, 53.6, 27.0, 29.0, 1.3), (56.2, 58.4, 13.0, 15.0, 1.1), (6.6, 8.8, 53.0, 56.0, 1.4), (13.6, 20.6, 57.6, 60.6, 1.5), (24.6, 26.0, 48.0, 50.6, 1.0)): b.box(x0, x1, y0, y1, MR, MR + h, "hvac", skip="D", lod=MID); b.box(x0 - .01, x1 + .01, y0 - .01, y1 + .01, MR + .3, MR + .7, "louver", skip="TD", lod=FINE)
    return w


def north_part(b):
    """Higher part with the landing pads, brick tower beside it."""
    a = run(b, [(XE, YN), (NE, YN), (NE, NN), (14.6, NN)], NT, mat=W, tint=T, closed=False, name="north part", shadow=False); so, e, n = a; c = run(b, [(14.6, YN), (XE, YN)], NT, MR, mat=W, tint=T, closed=False, name="north part above the roof", shadow=False, collide=False)
    R = rect(14.6, NE, YN, NN); level(b, R, NR, GRAV, tint=104); b.shadow(*prism_mesh(np.array(R), 10, NT)); [rim(b, q, NT, NR, .3, W, tint=T) for q in ([(14.6, YN), (NE, YN), (NE, NN), (14.6, NN)],)]
    a.band(34.1, P.belt(.36, .12), STONE); a.band(NT - .5, P.belt(.5, .14), W, tint=T, sides=[so, e]); b.slab([(NN + 1.9, 41.85), (NN + 1.9, 42.32), (NN, 41.95), (NN, 41.1)], 14.6, NE + .1, W, tint=T); a.zone(-9, 22.0, W, tint=T - 26); a.band(22.0, P.belt(.30, .08), STONE)
    us = [7.6 + BAY * k for k in range(6)]; ground = lambda f, u: float(b.ground(*f.point(u, .7))) + .03
    for u in us:
        n.put(four(6.0, 2.1), u, 28.9, floor=27.9); [n.put(four(3.9, 2.1), u, z, floor=z - 1.1) for z in (24.0, 19.15)]
        if u + BAY / 2 < n.L - 1: n.put(Window(1.4, 1.9, Fixed(1, 1), depth=.12, mat=GREY, use="hall"), u + BAY / 2, 19.15)
    for u in (8.2, 15.1): [e.put(four(3.9, 2.1), u, z, floor=z - 1.1) for z in (28.9, 24.0, 19.15)]
    lf = Leaf("g", (), stile=.08, handle="long"); z = ground(e, 10.0); e.put(Curtain(8.4, 2.7, [.25, .42, .58, .75], [.78], mat=GREY, glass="glass_curtain", cap=(.07, .08), hcap=(.07, .06), depth=.16, use="lobby", doors={2: lf}), 10.0, z, floor=z)
    shut = lambda wd, h: Door(wd, h, leaves=1, leaf=Leaf("p" * 9, tuple((k + 1) / 9 for k in range(8)), handle=None, hardware=False, stile=.04, kick=.0), mat="metal_panel_light", frame=.08, depth=.2, kind="dock", reader=False)
    for u in (us[0], us[0] + 6.0, us[2]): n.put(shut(3.4, 3.2), u, ground(n, u))
    for u in (us[1] + 2.0, us[4]): n.put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="service", use="stair"), u, ground(n, u))
    for f, u in ((n, us[0]), (n, us[1] + 2.0), (n, us[2]), (n, us[4]), (e, 10.0)):
        with f.on(u, ground(f, u) + 3.7) as p: p.wall_light("pack")
    # landing pads on low walls, walkway to the south, nets toward the north
    for x in (33.4, 61.2):
        b.box(x - 7.1, x + 7.1, 71.6, 84.4, NR, 43.05, W, skip="TD", tint=T, lod=MID); b.box(x - 7.7, x + 7.7, 71.0, 86.9, 43.05, 43.36, "concrete_white", tint=118)
        with b.at(x, 79.0, 43.37, lod=MID) as p:
            for t in (45, 135): c_, s_ = np.cos(np.radians(t)), np.sin(np.radians(t)); q = [(-6.9 * c_ + .28 * s_, -6.9 * s_ - .28 * c_, .0), (6.9 * c_ + .28 * s_, 6.9 * s_ - .28 * c_, .0), (6.9 * c_ - .28 * s_, 6.9 * s_ + .28 * c_, .0), (-6.9 * c_ - .28 * s_, -6.9 * s_ + .28 * c_, .0)]; p.poly(q, "stucco_ochre", lod=MID)
            p.poly([(-1.4, -4.4, .006), (1.4, -4.4, .006), (1.4, -1.4, .006), (4.4, -1.4, .006), (4.4, 1.4, .006), (1.4, 1.4, .006), (1.4, 4.4, .006), (-1.4, 4.4, .006), (-1.4, 1.4, .006), (-4.4, 1.4, .006), (-4.4, -1.4, .006), (-1.4, -1.4, .006)], "paint_white", lod=MID)
        for k in range(8): b.bar([(x - 6.6 + k * 1.886, 86.9, 43.15), (x - 6.6 + k * 1.886, 88.7, 43.35)], .06, .08, GREY, lod=FINE)
        b.bar([(x - 6.6, 88.7, 43.35), (x + 6.6, 88.7, 43.35)], .06, .06, GREY, lod=MID)
    b.box(45.4, 47.9, 60.6, 79.0, 43.0, 43.3, "concrete_white", lod=MID); b.box(41.0, 53.6, 77.0, 80.0, 43.0, 43.3, "concrete_white", lod=MID); b.box(15.0, 45.4, 64.9, 67.9, 43.0, 43.3, "concrete_white", lod=MID); [b.box(x - .1, x + .1, 65.2, 65.4, MR, 43.0, GREY, skip="TD", lod=FINE) for x in (18, 24, 30, 36, 42, 46.6)]
    for x0, x1, y0, y1, h in ((17.0, 21.0, 77.0, 80.4, 1.4), (45.0, 50.0, 82.0, 85.4, 1.3), (69.8, 74.4, 79.0, 84.6, 1.6), (69.8, 74.6, 68.0, 74.0, 1.7)): b.box(x0, x1, y0, y1, NR, NR + h, "hvac", skip="D", lod=MID)
    t = [(-.8, 65.0), (14.6, 65.0), (14.6, 89.1), (4.4, 89.1), (4.4, 83.0), (-.8, 78.6)]; k = run(b, t, TT, mat="brick_buff", tint=112, name="brick tower"); k.zone(-9, 18.6, STONE, tint=118); k.band(18.6, P.belt(.3, .08), STONE); k.band(TT - .5, P.belt(.5, .10), STONE); rim(b, t + t[:1], TT, 52.45, .3, "brick_buff", cope=STONE, tint=112); level(b, t, 52.45, GRAV, tint=104)
    b.box(6.0, 8.6, 76.0, 78.4, 52.45, 53.9, "hvac", skip="D", lod=MID); f = k[2]; z = ground(f, 5.0); f.put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 5.0, z)
    with f.on(5.0, z + 2.8) as p: p.wall_light("pack")


def drum(b):
    """Glass drum in the south-west: bars in tall and short rows, a band, a lower row of glass above it, a broad pale eave."""
    arc = lambda r, x0, x1, n: [(x, 22.19 - np.sqrt(r * r - (x - 9.9) ** 2)) for x in np.linspace(x0, x1, n)]; A = arc(33.6, -4.2, 23.8, 13); fine = np.array([(XW, YS), *A, (23.0, YS)]); G = {0: fine, 1: fine[[0, 1, 4, 7, 10, 13, 14]], 2: fine[[0, 1, 7, 13, 14]]}
    rows = [15.22, 16.05, 17.35, 18.15, 19.9, 20.75, 22.5, 23.3, 25.0, 25.55, 27.3]; z0 = 14.7; b.shadow(*prism_mesh(G[1], 13, 29.6))
    for l, q in G.items():
        c = run(b, [tuple(p) for p in q], 29.0, z0, mat="metal_panel_light", closed=False, name="drum", shadow=False, collide=l == 0, lod=(l,))
        for i, f in enumerate(c):
            n = {0: (4, 2, 5), 1: (4, 6, 5), 2: (4, 8, 5)}[l][0 if i == 0 else 2 if i == len(c) - 1 else 1]; w = f.L - .04; bars = [(z - 15.3) / (27.35 - 15.3) for z in rows[1:-1]] if l < 2 else [.25, .5, .75]
            f.put(Curtain(w, 12.05, n if l < 2 else 2, bars, mat=GREY, glass="glass_curtain", cap=(.06, .10), hcap=(.06, .10), depth=.05, use="lobby"), f.L / 2, 15.3, floor=FL); f.put(Curtain(w, 1.2, n if l < 2 else 2, 1, mat=GREY, glass="glass_dark", cap=(.06, .06), hcap=(.05, .05), depth=.10, use="lobby"), f.L / 2, 27.72, floor=27.3)
    # eave: flat pale underside, face that leans outward, roof
    E = [(-2.3, YS), *[(x, y) for x, y in arc(35.0, -5.75, 25.2, 15)], (24.3, YS)]; I = [(XW, YS), *arc(33.6, -4.2, 23.8, 15), (23.0, YS)]; E, I = np.array(E), np.array(I)
    for l, k in ((0, 1), (1, 3), (2, 7)):
        j = [0, *range(1, 16, k)]; j = j + [15] * (j[-1] != 15) + [16]; e, i = E[j], I[j]; m = e + (i - e) * .22; sm = dict(lod=(l,))
        for a in range(len(j) - 1): c = a + 1; b.quad((*e[c], 28.95), (*e[a], 28.95), (*i[a], 28.75), (*i[c], 28.75), "metal_panel_light", **sm); b.quad((*e[a], 28.95), (*e[c], 28.95), (*e[c], 29.62), (*e[a], 29.62), "metal_panel_light", tint=140, **sm)
        level(b, e, 29.62, "roof_membrane", tint=112, **sm)
    # ring of planting-high wall under the glass
    # porch between drum and block, sliding doors toward the drive
    V = [(23.7, -6.5), (30.0, -6.5), (30.0, YS)]; v = run(b, V, 19.05, mat=STONE, tint=120, closed=False, name="porch", shadow=False); level(b, [*V, (23.0, YS)], 19.0, "roof_membrane", tint=112); lf = Leaf("g", (), stile=.08, handle=None); f = v[0]
    f.put(Curtain(5.3, 3.0, [.17, .335, .5, .665, .83], [.76], mat=GREY, glass="glass_curtain", cap=(.07, .08), hcap=(.07, .06), depth=.14, use="lobby", doors={2: lf, 3: lf}), f.L / 2, 15.08, floor=15.08); v[1].put(Curtain(5.0, 3.0, 4, [.76], mat=GREY, glass="glass_curtain", cap=(.07, .08), hcap=(.07, .06), depth=.14, use="lobby"), v[1].L / 2, 15.2, floor=15.08)
    v.band(18.45, P.belt(.6, .16), "metal_panel_light"); b.mark("light", 28.9, -7.0, 18.6, light="spot")


def canopy(b):
    """White steel roof over the drive: six ochre columns in one row, beams that curve up toward the south, panes that let light through."""
    X = [26.6 + 4.05 * k for k in range(6)]; Y = np.array([-6.0, -7.3, -8.8, -10.2, -11.6, -12.9, -13.95]); Z = np.array([19.9, 20.08, 20.30, 20.47, 20.63, 20.71, 20.74]); D = np.array([.42, .66, .95, .80, .58, .40, .26]); x0, x1 = 25.5, 48.2; WH = "metal_seam_white"
    for l, k in ((0, [0, 1, 2, 3, 4, 5, 6]), (1, [0, 1, 3, 6]), (2, [0, 6])):
        y, z, d = Y[k], Z[k], D[k]; n = len(k)
        for i in range(n - 1):
            if l: b.quad((x0, y[i + 1], z[i + 1]), (x1, y[i + 1], z[i + 1]), (x1, y[i], z[i]), (x0, y[i], z[i]), "paint_white", lod=(l,)); b.quad((x0, y[i], z[i] - .1), (x1, y[i], z[i] - .1), (x1, y[i + 1], z[i + 1] - .1), (x0, y[i + 1], z[i + 1] - .1), "paint_white", tint=112, lod=(l,))
            for x in ([x0 + .1, *X, x1 - .1] if l < 2 else [x0 + .1, x1 - .1]):
                for s in (-1, 1): q = [(x + s * .1, y[i + 1], z[i + 1] - d[i + 1]), (x + s * .1, y[i], z[i] - d[i]), (x + s * .1, y[i], z[i]), (x + s * .1, y[i + 1], z[i + 1])]; b.poly(q if s > 0 else q[::-1], "paint_white", lod=(l,))
                if l == 0: b.quad((x - .1, y[i], z[i] - d[i]), (x + .1, y[i], z[i] - d[i]), (x + .1, y[i + 1], z[i + 1] - d[i + 1]), (x - .1, y[i + 1], z[i + 1] - d[i + 1]), "paint_white", tint=116, lod=FINE)
    for i in range(6):                                             # near stage: frame strips and translucent panes
        a = (Y[i], Z[i]); c = (Y[i + 1], Z[i + 1]); mt = "paint_cream" if i in (1, 2, 4, 5) else "paint_white"
        for up in (1, 0): q = [(x0, c[0], c[1] + .02 * up - .06 * (1 - up)), (x1, c[0], c[1] + .02 * up - .06 * (1 - up)), (x1, a[0], a[1] + .02 * up - .06 * (1 - up)), (x0, a[0], a[1] + .02 * up - .06 * (1 - up))]; b.poly(q if up else q[::-1], mt, tint=128 if mt == "paint_white" else 150, lod=FINE)
    for y, z in zip(Y[[0, 3, 6]], Z[[0, 3, 6]]): b.bar([(x0, y, z - .02), (x1, y, z - .02)], .16, .26, "paint_white", lod=MID)
    for x in X:
        g = float(b.ground(x, -8.8)); b.box(x - .36, x + .36, -9.16, -8.44, g - .4, 19.35, "stucco_ochre", skip="D", lod=ALL, collide=True); b.box(x - .16, x + .16, -8.96, -8.64, 19.35, 19.9, "paint_white", skip="TD", lod=MID)
    for x in (30.65, 38.75, 46.85): b.mark("light", x - 2.0, -10.4, 20.2, light="spot")
    for k in range(9):
        x = 31.6 + 2.2 * k
        with b.at(x, -5.0, float(b.ground(x, -5.0))) as p: p.bollard(.95, .08, "paint_black")
    b.shadow(*prism_mesh(np.array(rect(x0, x1, -13.95, -6.0)), 20.4, 20.7))


def low_wing(b):
    """Low wing in the east: yard roof with cooling towers behind a pale screen, open for deliveries underneath on the north side."""
    x0, x1, y0, y1 = 75.4, 95.2, 50.6, 65.2; p = [(x0, y1), (x0, y0), (x1, y0), (x1, y1), (x0, y1)]; w = run(b, p, 27.5, mat=W, tint=T, closed=False, name="low wing", shadow=False); rim(b, p, 27.5, 20.05, .3, W, tint=T); R = rect(x0, x1, y0, y1); level(b, R, 20.05, GRAV, tint=104); l = run(b, [(XE, y0), (x0, y0)], 20.35, mat=W, tint=T - 26, closed=False, name="link", shadow=False, collide=True); rim(b, [(XE, y0), (x0, y0)], 20.35, 20.05, .3, W, tint=T); level(b, rect(XE, x0, y0, 63.6), 20.05, GRAV, tint=104); b.shadow(*prism_mesh(np.array(R), 10, 27.5)); w.band(27.1, P.belt(.4, .10), STONE); w.band(20.0, P.belt(.3, .08), STONE)
    n = w[3]; ground = lambda f, u: float(b.ground(*f.point(u, .7))) + .03; shut = lambda wd, h: Door(wd, h, leaves=1, leaf=Leaf("p" * 9, tuple((k + 1) / 9 for k in range(8)), handle=None, hardware=False, stile=.04, kick=.0), mat="metal_panel_light", frame=.08, depth=.45, kind="dock", reader=False)
    z = max(ground(n, u) for u in (1.5, 6.0, 10.5, 13.5, 16.5, 19.0)); R = [n.recess(Void(wd, 17.55 - z, depth=2.6, passage=False), u, z, mat=W) for u, wd in ((5.9, 9.8), (15.9, 6.6))]; [r.put(shut(3.6, 2.7), u, z) for r, u in ((R[0], 2.6), (R[0], 7.2), (R[1], 3.3))]
    e, s = w[2], w[1]; e.put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 4.0, ground(e, 4.0)); [q.put(Panel(3.0, 1.2, "louver", .06), u, 17.6) for q, u in ((e, 9.4), (s, 4.0), (s, 10.0), (s, 16.0))]
    for f, u in ((n, 11.7), (e, 4.0)):
        with f.on(u, ground(f, u) + 4.0) as q: q.wall_light("pack")
    b.box(77.4, 92.4, 54.4, 61.2, 20.05, 28.7, "metal_panel_light", skip="D", lod=ALL); b.box(77.39, 92.41, 54.39, 61.21, 24.0, 27.6, "louver", skip="TD", lod=MID)
    for k in range(4):
        with b.at(79.35 + 3.7 * k, 57.8, 28.7) as q: q.revolve(Profile(1.62, 0).to(1.62, .38).to(1.45, .38).to(1.45, .05), "hvac", n=(18, 0, 0), caps=False, lod=FINE); q.poly([(1.45 * np.cos(t), 1.45 * np.sin(t), .06) for t in np.linspace(0, 2 * np.pi, 17)[:-1]], "sign_dark", lod=MID); [q.box(-1.4 if a else -.12, 1.4 if a else .12, -.12 if a else -1.4, .12 if a else 1.4, .10, .16, "aluminium", skip="D", bevel=0, lod=FINE) for a in (0, 1)]


def build():
    b = Building("egleston-south", "Former children's hospital, south block", osm=["way/122487428"], origin=(409.9, 284.2), angle=.35, floors=(FL, 20.1, 23.05, 27.9, 32.7, 37.5)); b.thrift = "far"; b.paving = getattr(b, "paving", [])
    south_part(b); north_part(b); drum(b); canopy(b); low_wing(b)
    b.note("egleston-south: the entrance side follows one photograph of about 2007; the coloured welcome sign on it is left out, the house has been closed since September 2024. The west side repeats the bays of the other sides, service doors in the north and east are guesses.")
    return b


if __name__ == "__main__": build().save(budget=(50000, 8500, 1500), check="--check" in sys.argv)
