"""Cox Hall (1960, rebuilt in the 1990s): glass dining hall on the sunken walk beside Cox Bridge, the Robinson clock tower, the big tiled block behind, the pergola and
the outside stair on the lawn side.

Frame: x along the hall to the right (south-east) as you stand on the plaza, y into the building (north-east), z = world height. The plaza is at -2.2, the walk before the
glass at -4.2, the terrace on the lawn side at +0.3. Tower and hall from seven photographs solved together (poses/cox-hall.json), 2 to 10 cm; roofs, stairs, ramp and
walls of the court from the lidar of 2018."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from kit import *
from kit.mesh import MAT

have = lambda *names: next(m for m in names if m in MAT)          # the first of these materials that exists
W, IV, TP, BUFF = "stucco_white", "stucco_ivory", "stucco_greige", "stucco_greige"      # white below, warm above, taupe under the eaves, bands
BLK, WH, ALU, BRZ, JOINT = "paint_black", "paint_white", "aluminium", have("paint_umber", "bronze_dark"), "stucco_grey"
RED, LIME = have("paint_signal_red", "cloth_red"), have("paint_lime", "cloth_gold")      # the two colours of the strips and banners in the big windows
TILE = "roof_tile"
CX, CY, S = 6.02, -.045, 1.757                                     # clock tower: middle and half its width
XM, LH, YP = 23.12, 11.99, 1.83                                   # glass hall: middle, half length, plane of the piers
X0, X1 = XM - LH, XM + LH
WALK, PLAZA, YARD = -4.2, -2.2, .28
FOOT = (1.12, 7.39, -1.42, 4.79)                                   # white block at the foot of the tower
HANDS = True                                                      # hands baked at ten past ten; switch off once the runtime turns them (mark "clock")


def line(x, d=.0): return -2.07 - (x - 7.23) * .11129 + d * 1.0062  # edge of the bridge deck (agreed with its modeller), d metres on our side of it
def ramp_z(x): return float(np.interp(x, (12.0, 38.5), (WALK, PLAZA)))


def joints(f, zs=(), us=(), z0=None, z1=None, u0=0, u1=None, w=.018, tint=10):
    """Open joints in smooth stucco: thin dark lines on a facade."""
    with f.on() as p, p.lod(FINE):
        for z in zs: p.quad((u0, -.004, z - w / 2), (f.L if u1 is None else u1, -.004, z - w / 2), (f.L if u1 is None else u1, -.004, z + w / 2), (u0, -.004, z + w / 2), JOINT, tint=tint)
        for u in us: p.quad((u - w / 2, -.004, z0), (u + w / 2, -.004, z0), (u + w / 2, -.004, z1), (u - w / 2, -.004, z1), JOINT, tint=tint)


# ---------------------------------------------------------------------------------------------- the clock tower
def dial():
    """Clock face, middle in the origin: thick black rim, white disc, minute squares, upright Roman numerals standing on the inner circle."""
    q = Part(); R, r = .84, .72; n = 48
    ring = lambda k, rr, y: [(rr * np.cos(t), y, rr * np.sin(t)) for t in np.linspace(0, 2 * np.pi, k, endpoint=False)]
    for lv, k in ((0, n), (1, 20), (2, 10)):
        a, b, c, d = (np.array(ring(k, *s)) for s in ((R, 0), (R, -.05), (r, -.05), (r, -.022)))
        for A, B in ((a, b), (b, c), (c, d)):
            for i in range(k): j = (i + 1) % k; q.quad(A[j], A[i], B[i], B[j], BLK, lod=(lv,))
        q.poly(d, WH, lod=(lv,))
    with q.lod(FINE):
        for m in range(60):
            t = np.radians(90 - 6 * m); s = .02 if m % 5 else .032
            with q.at(.692 * np.cos(t), -.024, .692 * np.sin(t), tilt=(0, 6 * m)) as f: f.quad((-s / 2, 0, -s / 2), (s / 2, 0, -s / 2), (s / 2, 0, s / 2), (-s / 2, 0, s / 2), BLK)
        for h, text in enumerate(("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")):
            with q.at(0, 0, 0, tilt=(0, 30 * h)) as f: f.letters(text, .235, BLK, z=.415, y=-.025, weight="bold", width=min(.36, .075 * len(text) + .07))
    with q.lod(COARSE):
        for h in range(12):
            with q.at(0, 0, 0, tilt=(0, 30 * h)) as f: f.quad((-.07, -.026, .43), (.07, -.026, .43), (.09, -.026, .64), (-.09, -.026, .64), BLK, tint=150)
    return q


def hands(p, hour=10, minute=10):
    """Black hands with a lily point. The only place where the time is baked in."""
    for a, L, tail, w in ((30 * hour + minute / 2, .48, .17, .034), (6 * minute, .635, .20, .026)):
        y = -.034 if L < .5 else -.044; k = .11 if L < .5 else .085
        o = [(-w * .6, -tail), (w * .6, -tail), (w, L - 2.1 * k), (k * .75, L - 1.55 * k), (k * .55, L - .95 * k), (w * .7, L - .85 * k), (0, L)]
        with p.at(0, y, 0, tilt=(0, a)) as f: f.poly([(x, 0, z) for x, z in o + [(-x, z) for x, z in o[1:-1][::-1]] + [(-w * .6, -tail)][:0]], BLK)
    p.disc(0, -.05, 0, .045, .015, BLK, lod=FINE)


def tower(b):
    s = S; ring = lambda h: [(CX - h, CY - h), (CX + h, CY - h), (CX + h, CY + h), (CX - h, CY + h)]
    t = b.walls(ring(s), 18.46, -4.75, IV, name="tower"); t.zone(-9, 8.95, W)
    t.band(8.90, P.flat(.21, .04) if False else Profile().by(.04).by(0, .21).by(-.04, .015), BUFF); t.band(2.60, Profile().by(.035).by(0, .2).by(-.035, .012), BUFF)
    hole = Panel(.40, .40, IV, depth=.12, sill=dict(h=.088, out=.05, ext=.03, mat=IV), lod2=False)
    for i in range(4):
        f = t[i]; m = f.L / 2; low = PLAZA if i in (0, 3) else -4.2
        for z in (14.0, 12.9, 11.8, 10.72): f.row(hole, z - .4, [m - 1.03, m, m + 1.03])
        joints(f, (18.10, 14.85, 7.96, 5.72, 3.43), (m - 1.235, m + 1.235), 14.85, 18.10); joints(f, (), (m - 1.235, m + 1.235), 9.13, 14.85); joints(f, (), (m - 1.235, m + 1.235), low, 8.9)
        with f.on(m, 0) as p:
            p.box(-1.317, 1.317, -.08, 0, 15.24, 15.40, IV, skip="B", lod=MID)
            with p.at(0, 0, 16.70) as c:
                c.put(DIAL)
                if HANDS: hands(c)
                c.mark("clock", 0, -.03, 0, r=.635)
    b.extrude(ring(s + .045), 18.45, 18.63, IV)                        # sill course and floor of the belfry
    for i in range(4):
        with t[i].on(t[i].L / 2, 0) as p, p.lod(FINE):
            for u in (-.6, .6): p.quad((u - .007, -.049, 18.45), (u + .007, -.049, 18.45), (u + .007, -.049, 18.63), (u - .007, -.049, 18.63), JOINT, tint=10)
    # belfry: four square piers a side, bells behind blue-grey crosses
    e = s - .11; pier = .37; gap = (2 * e - 4 * pier) / 3; bel = b.walls(ring(e), 21.95, 18.6, IV, thick=pier, inner=IV, name="belfry")
    for i in range(4):
        f = bel[i]; f.row(Void(gap, 2.295, passage=False, depth=pier), 18.63, [f.L / 2 + k * (gap + pier) for k in (-1, 0, 1)])
        with f.on(f.L / 2, 0) as p:
            p.box(-e - .03, e + .03, -.03, 0, 21.18, 21.24, IV, skip="B", lod=MID)
            for k in (-1, 0, 1):
                with p.at(k * (gap + pier), pier / 2, 18.63) as g, g.lod(FINE):
                    h = gap / 2
                    for z in (.05, .59): g.bar([(-h, 0, z), (h, 0, z)], .03, .03, "paint_grey", caps=False)
                    for sx in (-1, 1): g.bar([(-h * sx, 0, .06), (h * sx, 0, .58)], .024, .024, "paint_grey", caps=False)
                    g.pipe([(-h, 0, .85), (h, 0, .85)], .02, BLK, caps=False)
                    for z in (1.05, 1.25, 1.45): g.pipe([(-h, 0, z), (h, 0, z)], .005, "paint_grey", n=(3, 0, 0), caps=False)
    with b.at(CX, CY, 0) as p:
        p.quad((-e, -e, 21.0), (-e, e, 21.0), (e, e, 21.0), (e, -e, 21.0), "sign_dark")
        bell = [(.0, .62), (.10, .60), (.145, .52), (.16, .34), (.20, .14), (.29, .0), (.27, .0)]
        for x, y, k in ((-.62, -.55, 1.15), (.62, -.5, 1.0), (-.6, .6, .85), (.6, .62, .75), (0, .05, 1.3)):
            with p.at(x, y, 20.05 - .3 * k, scale=k) as g: g.revolve(bell[::-1], have("bronze_ochre", "bronze_dark"), n=(12, 6, 0), lod=MID); g.pipe([(0, 0, .6), (0, 0, 1.0 / k)], .03, BLK, n=(5, 0, 0), lod=FINE)
        for x, y in ((-.62, -.5), (.6, .6)): p.mark("light", x, y, 19.0, d=(0, 0, 1), light="spot")
        for y in (-.52, .6): p.bar([(-e, y, 20.95), (e, y, 20.95)], .1, .14, BLK, lod=MID)
    # roof with coffered soffit on sloping struts
    h = 2.655; r = b.roof(ring(h), z=21.93, pitch=26.5, mat=TILE, name="tower roof"); r.eaves(bel, slope=False, drop=.30, mat=IV, fascia=Profile().by(.02).by(0, .23).by(.03, .0).by(0, .06).by(-.05), fascia_mat=IV)
    r.gutter(Profile().by(.045).by(0, .05).by(-.02, .02), WH, drop=.05)
    for i in range(4):
        with b.at(CX, CY, 0, rot=90 * i) as p:
            z0, z1 = 21.56, 21.64
            for a0, a1, y0, y1 in ((-h, h, -h, -h + .17), (-e - .2, e + .2, -e - .16, -e)): p.box(a0 + (.0 if y0 < -2.6 else 0), a1, y0, y1, z0, z1, IV, skip="T", lod=FINE)
            for x in (-1.47, -.49, .49, 1.47):
                p.box(x - .10, x + .10, -h + .17, -e - .16, z0, z1, IV, skip="TFB", lod=FINE)
                p.slab([(-e, 21.24), (-e, z0), (-h + .1, z0), (-h + .1, 21.50)], x - .055, x + .055, IV, lod=MID)
            for x0, x1 in ((-h + .17, -1.57), (-1.37, -.59), (-.39, .39), (.59, 1.37), (1.57, h - .17)):
                a, c0, c1 = .05, -h + .17, -e - .16                            # a stepped frame in every coffer, louvres in the middle one
                for u0, u1, v0, v1 in ((x0, x1, c0, c0 + a), (x0, x1, c1 - a, c1), (x0, x0 + a, c0 + a, c1 - a), (x1 - a, x1, c0 + a, c1 - a)): p.box(u0, u1, v0, v1, z0 + .035, z1, IV, skip="T", lod=FINE, bevel=0)
                if x0 == -.39: p.quad((x0 + a, c1 - a, 21.625), (x1 - a, c1 - a, 21.625), (x1 - a, c0 + a, 21.625), (x0 + a, c0 + a, 21.625), "louver", lod=FINE)
    return t


# ---------------------------------------------------------------------------------------------- the glass hall
def strip(col, w):
    """A window light with the coloured film across it."""
    return Panel(w, .41, col, depth=.0)


def hall(b):
    z0 = -4.75; w = b.walls([(X0, 10.0), (X0, YP), (X1, YP), (X1, 7.12)], 4.47, z0, W, closed=False, name="hall")
    west, f, east = w[0], w[1], w[2]; w.zone(2.24, 9, TP, tint=92)
    pitch, half = 3.792, .611; us = [f.L / 2 + (k - 2.5) * pitch for k in range(6)]
    cols = [-.72, .72]; zz = (-3.65, -2.98, -2.24, -1.41, -.48, .445, .97, 1.29, 2.04)       # sill, bars and head of the big windows
    big = lambda c: Window(2.565, zz[-1] - zz[0], Fixed(1, 1, stile=.0), div_x=cols, div_z=[z - zz[0] for z in zz[1:-1]], frame=.055, mullion=.05, mat=ALU, glass="glass_curtain", depth=.18, use="lobby",
                           lights={(i, 5): Solid(c, recess=.01) for i in range(3)}, extra=heavy)
    def heavy(p):                                                          # the two double transoms
        for a, b_ in ((-1.52, -1.30), (.34, .56)): p.box(-1.28, 1.28, .10, .18, a - zz[0], b_ - zz[0], ALU, skip="B", lod=FINE, bevel=0)
    upper = Window(2.90, 1.45, Fixed(1, 1, stile=.0), div_x=[-1.2, -.7, .7, 1.2], div_z=[.70], frame=.05, mullion=.045, mat=ALU, glass="glass_curtain", depth=.12, use="lobby")
    A, B = big(RED), big(LIME)
    for k, u in enumerate(us): f.put(B if k % 2 else A, u, zz[0]); f.put(upper, u, 2.40)
    um = 2.58; east.put(Window(1.95, 1.27, Fixed(1, 1, stile=.0), div_x=[.42], frame=.05, mullion=.05, mat=ALU, glass="glass_curtain", depth=.18, use="lobby"), um, .77); east.put(upper, um, 2.40)
    west.put(Window(2.565, 3.4, Fixed(1, 1, stile=.0), div_x=cols, div_z=[1.05, 2.1], frame=.055, mullion=.05, mat=ALU, glass="glass_curtain", depth=.18, use="lobby"), west.L - 2.6, -1.41); west.put(upper, west.L - 2.6, 2.40)
    piers = [(0, us[0] - 1.2825)] + [(a + 1.2825, c - 1.2825) for a, c in zip(us, us[1:])] + [(us[-1] + 1.2825, f.L)]
    beam = Profile().by(.117).by(0, .18).by(-.117, .012); w.band(2.06, beam, W, lod=ALL)
    w.band(-1.555, Profile().by(.012).by(0, .22).by(-.012), have("terracotta_red", "brick_red"), sides=[f], lod=MID)
    for z in (3.96, 4.10, 4.24, 4.38): joints(f, (z,), w=.022, tint=30); joints(east, (z,), w=.022, tint=30); joints(west, (z,), w=.022, tint=30)
    # roof: low hips, half-round gutter, recessed soffit panels
    r = b.roof([(9.61, .28), (36.47, .28), (36.47, 10.1), (9.61, 10.1)], z=4.87, pitch=13.75, pitches={2: 12.9, 3: 12.5, 1: 13.8}, mat=TILE, name="hall roof")
    r.eaves(w, slope=False, drop=.42, mat=TP, fascia=Profile().by(.02).by(0, .1).by(.03, .02).by(0, .12).by(.02, .02).by(0, .13).by(-.07), fascia_mat=TP)
    r.gutter(Profile().curve(.07, -.05, True, 3).curve(.05, .05, True, 3).by(0, .055).by(-.12), "zinc_panel", drop=.075, edges=[0, 1, 3]) if False else r.gutter(P.gutter(.12, .13), "zinc_panel", drop=.06, edges=[0, 1, 3])
    soffit(b, w, r, us, piers)
    for k, (u0, u1) in enumerate(piers):
        end = k in (0, 6); m = (u0 + u1) / 2
        with f.on(m, 0) as p: knees(p, pipe=k % 2 == 0)
        if k % 2:                                                          # double banners
            with f.on(m, 0) as p:
                for sx, c in ((-1, RED), (1, LIME)): p.box(sx * .23 - .2, sx * .23 + .2, -.16, -.15, -1.0, 1.35, c, bevel=0, lod=MID)
                for z in (-1.02, 1.37): p.pipe([(-.46, -.155, z), (.46, -.155, z)], .012, ALU, n=(5, 0, 0)); p.pipe([(0, 0, z), (0, -.155, z)], .012, ALU, n=(5, 0, 0))
    for v in (.62, 4.55):
        with east.on(v, 0) as p: knees(p, pipe=True)
    for v in (west.L - .62, west.L - 4.6):
        with west.on(v, 0) as p: knees(p, pipe=False)
    b.box(X0 - .05, X1 + .05, YP - .22, YP, WALK - .4, WALK + .36, "stucco_grey", skip="BD", lod=MID)      # low kerb under the glass
    b.collide_box(X0, X1, YP - .22, YP, WALK - .4, WALK + .36)
    return w


def knees(p, pipe):
    """The pair of taupe plates that carry the eave at every pier, with the down pipe between them."""
    o = [(0, 2.25), (-.30, 2.25), (-.30, 2.72), (-.26, 2.76), (-.26, 3.02), (-.21, 3.07), (-.21, 3.66), (-.62, 3.94), (-.62, 4.0), (-1.18, 4.36), (-1.18, 4.44), (-.86, 4.44), (-.10, 3.90), (0, 3.90)]
    for x in (-.21, .21): p.slab(o, x - .055, x + .055, TP, tint=100, lod=MID)
    if pipe:
        p.pipe([(0, -1.46, 4.70), (0, -1.42, 4.52), (0, -1.22, 4.32), (0, -.24, 3.64), (0, -.17, 3.5), (0, -.17, -3.72), (0, -.26, -3.80)], .05, "zinc_panel", n=(8, 5, 0))
        with p.lod(FINE):
            for z in (2.7, .9, -.9, -2.7): p.box(-.075, .075, -.23, 0, z, z + .035, "zinc_panel", skip="B", bevel=0)


def soffit(b, w, r, us, piers):
    """Boards along wall, eave and brackets leave shallow panels in the ceiling of the overhang."""
    z0, z1 = 4.41, 4.455; ye, yw = .30, YP; X = [9.63] + [X0 + (a + c) / 2 for a, c in piers] + [36.45]
    with b.lod(FINE):
        for y0, y1 in ((ye, ye + .28), (yw - .30, yw)): b.box(9.63, 36.45, y0, y1, z0, z1, TP, skip="T", bevel=0)
        for x in X[1:-1]: b.box(x - .42, x + .42, ye + .28, yw - .30, z0, z1, TP, skip="TFB", bevel=0)
        for x0, x1, s in ((9.63, X0, -1), (X1, 36.45, 1)):
            e = (x0, x0 + .28) if s < 0 else (x1 - .28, x1); q = (x1 - .30, x1) if s < 0 else (x0, x0 + .30)
            for a0, a1 in (e, q): b.box(a0, a1, yw, 7.1, z0, z1, TP, skip="T", bevel=0)


# ---------------------------------------------------------------------------------------------- the block behind
def main(b):
    ex0, ex1, ey0, ey1 = 2.88, 39.64, 9.41, 63.44; ring = lambda d: [(ex0 + d, ey0 + d), (ex1 - d, ey0 + d), (ex1 - d, ey1 - d), (ex0 + d, ey1 - d)]
    up = b.walls(ring(.57), 8.45, 4.2, TP, name="frieze", tint=92)
    x0, x1, y0, y1 = ex0 + .17, ex1 - .17, ey0 + .57, ey1 - .17
    low = b.walls([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 7.36, None, W, name="block")
    b.poly([(x0, y0, 7.36), (x1, y0, 7.36), (x1, y1, 7.36), (x0, y1, 7.36)], W, holes=[[(x, y, 7.36) for x, y in ring(.57)][::-1]], lod=MID)
    r = b.roof(ring(0), z=8.71, pitch=26.36, to=11.55, deck="roof_membrane", mat=TILE, name="main roof")
    r.eaves(up, slope=False, drop=.52, mat=TP, fascia=Profile().by(.0).by(0, .2).by(.05, .01).by(0, .05).by(-.05), fascia_mat=TP)
    r.gutter(Profile().by(.1).by(.05, .05).by(0, .22).by(-.03, .02), BRZ, drop=.02)
    d = (11.55 - 8.71) / np.tan(np.radians(26.36)); a = ring(d)
    b.sweep(a, Profile().by(.05).by(0, .26).by(-.32).by(0, -.26), BRZ, z=11.52, closed=True)     # dark upstand round the flat roof
    return up, low, r


def white_volumes(b, r):
    """Lift and stair heads that cut through the north-west slope."""
    v = b.walls([(4.05, 32.3), (18.3, 32.3), (18.3, 39.5), (4.05, 39.5)], 12.5, 8.2, W, name="head"); b.flat_roof([(4.05, 32.3), (18.3, 32.3), (18.3, 39.5), (4.05, 39.5)], 12.36, parapet=.14, coping_mat=ALU)
    n = b.walls([(.45, 52.5), (5.1, 52.5), (5.1, 63.05), (.45, 63.05)], 12.1, None, W, name="north tower"); b.flat_roof([(.45, 52.5), (5.1, 52.5), (5.1, 63.05), (.45, 63.05)], 11.95, parapet=.15, coping_mat=ALU)
    joints(n[3], (9.6, 7.36, 5.1, 2.9), (3.5, 7.0), .3, 12.0); joints(n[0], (9.6, 7.36, 5.1, 2.9)); joints(v[3], (), (2.4, 4.8), 9.3, 12.4)
    n[3].put(SERVICE, 3.0, .32)
    return v, n


SERVICE = Door(1.0, 2.15, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", depth=.12, use="stair")
WINDOW = Window(.90, .95, Fixed(1, 1, stile=.02), frame=.06, mat=WH, depth=.10, glass="glass_dark", use="office")
BLIND = Panel(.90, .95, W, depth=.07)


def lawn_side(b, low):
    """North-west: pergola, small square windows, fans, the outside stair, the entrance with its balcony."""
    f = low.left; U = lambda y: f.u_of(3.05, y)
    for k in range(5): f.put(WINDOW if k in (0, 2) else BLIND, U(16.75 + 3.79 * k), 5.22)
    for k in range(5, 9): f.put(BLIND, U(16.75 + 3.79 * k), 5.22)
    f.put(Window(1.2, .40, Louver(pitch=.13), frame=.04, mat=ALU, depth=.05), U(25.2), 3.25)
    joints(f, (5.05, 3.2, 1.2), (U(15.1), U(38.0), U(45.6)), .3, 7.3, u0=U(52.4), u1=U(10.2))
    door = Door(1.95, 2.25, leaves=2, leaf=Leaf("gg", (.62,), hmat=ALU), mat="paint_cream", depth=.10, use="lobby", button=True)
    f.put(door, U(13.0), YARD); f.put(Window(1.95, 1.42, Fixed(1, 1, stile=.0), div_z=[.72], frame=.05, mullion=.05, mat="paint_cream", depth=.10, use="lobby"), U(13.0), 2.86)
    f.put(Door(1.95, 2.10, leaves=2, leaf=Leaf("gp", (.62,), hmat=ALU), mat="paint_cream", depth=.10, use="lobby", mark=True), U(13.0), 4.47)
    with f.on(U(30.05), 0) as p: p.pipe([(0, -.08, 6.98), (0, -.08, .1)], .045, W, n=(8, 4, 0))
    for y, h in ((30.95, 3.3), (29.55, 3.3)):                              # two big kitchen fans
        with f.on(U(y), h) as p:
            for k, prof in ((0, [(.46, .0), (.46, .52), (.40, .56), (.33, .56), (.33, .10), (0, .10)]),):
                with p.at(0, 0, 0, tilt=(90, 0)) as g: g.revolve(prof, "hvac", n=(20, 10, 0), lod=MID); g.revolve([(.0, .11), (.12, .16), (.12, .40), (.0, .42)][::-1] if False else [(.13, .10), (.13, .40), (0, .42)], "paint_charcoal", n=(10, 0, 0), lod=FINE)
    # pergola: seven posts, one beam, cross beams back to the wall
    ys = [11.11 + 3.79 * k for k in range(7)]
    for k, y in enumerate(ys):
        g0 = min(b.ground(.1, y), b.ground(-.3, y)) - .5
        b.box(-.12, .30, y - .21, y + .21, g0, 6.98, "concrete_white", skip="TD", tint=112); b.collide_box(-.12, .30, y - .21, y + .21, g0, 3)
        if k: b.box(.55, 3.05, y - .15, y + .15, 6.98, 7.32, "concrete_white", skip="LR", lod=MID)
    b.box(-.20, .55, 10.85, 34.10, 6.96, 7.38, "concrete_white", tint=104); b.shadow_box(-.2, .55, 10.85, 34.1, 6.96, 7.38)
    b.box(.55, 3.05, 10.85, 15.15, 7.02, 7.24, "concrete_white", skip="LR", lod=MID)
    # the outside stair: lower flight in front of the posts, landing, upper flight behind a white wall, balcony
    LAND, BAL = 2.44, 4.47
    with b.at(-1.68, 19.15, LAND, rot=0) as p: p.steps(2.7, 13, rise=(LAND - YARD) / 13, run=.34, mat="step_concrete", side_mat=W, below=.4)
    b.deck([(-3.1, 19.15), (3.05, 19.15), (3.05, 21.75), (-3.1, 21.75)], LAND - .25, LAND, "step_concrete", under=W, fascia=None)
    for y0, y1 in ((19.45, 19.7), (21.45, 21.7)): b.box(-3.05, -2.8, y0, y1, -.6, LAND - .25, W, skip="TD")
    b.box(-.35, 3.05, 19.2, 21.7, -.6, LAND - .25, W, skip="TDR")
    with b.at(1.95, 14.95, BAL) as p: p.steps(2.1, 12, rise=(BAL - LAND) / 12, run=.35, mat="step_concrete", side_mat=W, below=1.2)
    wall = [(19.15, LAND + .12), (14.95, BAL + .75), (14.95, 5.38), (11.3, 5.38)]
    b.slab([(11.3, BAL - .3), (15.0, BAL - .3), (15.0, -.4), (19.15, -.4), (19.15, LAND + .3), (18.8, LAND + .3), (14.95, BAL + .42), (14.95, 5.36), (11.3, 5.36)][::-1], .72, .90, W) if False else front_wall(b, LAND, BAL)
    b.deck([(.9, 11.3), (3.05, 11.3), (3.05, 14.95), (.9, 14.95)], BAL - .22, BAL, "step_concrete", under=W)
    b.box(.9, 3.05, 11.12, 11.3, BAL - .22, 5.36, W, skip="R")
    b.box(.9, 3.05, 14.2, 14.95, -.4, BAL - .22, W, skip="TDR"); b.collide_box(.72, 3.05, 14.2, 19.1, -.4, 3.2)
    with b.at(3.05, 12.25, 2.62, rot=270) as p: p.canopy(3.7, 2.15, .16, WH, rods=0)
    # rails, white pipes
    H = .95; z = lambda y: LAND - (19.15 - y) / .34 * (LAND - YARD) / 13
    for x in (-2.98, -.42):
        b.handrail([(x, 21.7, LAND), (x, 19.2, LAND), (x, 14.95, YARD)] if x < -1 else [(x, 19.2, LAND), (x, 14.95, YARD)], h=H, rails=2, mat=WH, r=.024, end=.3, collide=True)
    b.handrail([(-2.98, 21.7, LAND), (2.95, 21.7, LAND)], h=H, rails=2, mat=WH, r=.024, collide=True)
    b.handrail([(.81, 19.0, LAND + .62), (.81, 14.95, 5.12), (.81, 11.2, 5.36)][:2], h=.34, rails=1, mat=WH, r=.022, posts=None)
    b.handrail([(.81, 14.9, 5.36), (.81, 11.2, 5.36), (3.0, 11.2, 5.36)], h=.12, rails=1, mat=WH, r=.022)


def front_wall(b, LAND, BAL):
    """White wall in front of the upper flight and the balcony, sloping with the stair, open below the balcony before the doors."""
    pts = [(14.95, -.5), (19.1, -.5), (19.1, LAND + .62), (14.95, BAL + .62), (14.95, 5.36), (11.12, 5.36), (11.12, BAL - .22), (14.95, BAL - .22)]
    for x, s in ((.72, -1), (.90, 1)):
        ring = [(x, y, z) for y, z in pts]; b.poly(ring if s > 0 else ring[::-1], W)
    for (y0, z0), (y1, z1) in zip(pts, pts[1:] + pts[:1]):
        b.quad((.72, y0, z0), (.90, y0, z0), (.90, y1, z1), (.72, y1, z1), W)
    b.collide_box(.72, .90, 14.95, 19.1, -.5, LAND + .7)
    with b.at(.72, 0, 0, rot=270) as p, p.lod(FINE):                         # joints, x of this frame = -y
        for z, y0, y1 in ((3.95, 15.6, 14.2), (3.2, 17.0, 14.2), (2.33, 19.1, 14.2), (1.45, 19.1, 14.2)): p.quad((-y0, -.004, z - .009), (-y1, -.004, z - .009), (-y1, -.004, z + .009), (-y0, -.004, z + .009), JOINT, tint=10)


# ---------------------------------------------------------------------------------------------- foot of the tower and the glazed link
def foot(b):
    x0, x1, y0, y1 = FOOT; t = b.walls([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 8.80, -4.75, W, name="foot"); fr, se, ne, nw = t[0], t[1], t[2], t[3]
    b.flat_roof([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 8.45, parapet=.35, coping=Profile().by(.04).by(0, .14).by(-.04, .01), coping_mat=BUFF)
    t.band(2.60, Profile().by(.035).by(0, .2).by(-.035, .012), BUFF, sides=[fr, se, nw])
    for f in (fr, se, nw): joints(f, (7.96, 5.72, 3.43))
    sq = Window(1.15, 1.15, Fixed(1, 1, stile=.02), frame=.05, mat=ALU, depth=.16, glass="glass_dark", use="stair"); se.put(sq, se.u_of(x1, 2.85), 5.0); se.put(Window(1.12, 1.12, Fixed(1, 1, stile=.02), frame=.06, mat="paint_cream", depth=.12, glass="glass_dark", use="stair"), se.u_of(x1, 2.82), -1.15)
    joints(se, (), (se.u_of(x1, 2.9),), 6.15, 8.8); joints(nw, (), (nw.u_of(x0, 2.9),), 2.85, 4.7)
    nw.put(Window(1.1, 1.1, Fixed(1, 1, stile=.02), frame=.05, mat=ALU, depth=.16, glass="glass_dark", use="stair"), nw.u_of(x0, 2.9), 4.72)
    nw.put(Door(1.90, 2.15, leaves=2, leaf=Leaf("gg", (.62,), hmat=ALU), mat=WH, depth=.22, use="lobby", button=True), nw.u_of(x0, 3.15), PLAZA)
    with nw.on(nw.u_of(x0, 3.1), 0) as p:
        p.box(-1.55, 1.55, -1.75, 0, .36, .58, WH, skip="B"); p.box(1.17, 1.55, -1.6, 0, PLAZA - .4, .36, W, skip="BTD"); p.collide_box(1.17, 1.55, -1.6, 0, PLAZA - .4, .36); p.mark("light", 0, -.8, .33, d=(0, 0, -1), light="spot")
        p.box(-.12, .12, -.92, -.68, .335, .36, "lamp_glow", skip="T", lod=FINE)
    with se.on(se.u_of(x1, 1.75), 1.15) as p: p.camera("bullet")
    # glazed link to the main block, over a lower white part
    L = [(4.9, y1), (7.2, y1), (7.2, 9.98), (4.9, 9.98)]; g = b.walls(L, 7.72, 4.3, WH, name="link", mat=None) if False else b.walls(L, 7.72, 4.3, WH, name="link")
    b.flat_roof(L, 7.6, parapet=.12, coping_mat=ALU)
    for i in (1, 3): g[i].put(Curtain(5.0, 2.55, cols=4, rows=[.5, .5], mat=WH, glass="glass_curtain", use="stair", cap=(.05, .06)), g[i].L / 2, 4.5)
    q = b.walls([(7.2, y1), (7.2, 9.98)], 4.32, -4.75, W, closed=False, name="link base"); joints(q[0], (2.7, .5, -1.7))
    b.deck([(4.9, y1), (8.1, y1), (8.1, 9.98), (4.9, 9.98)], 4.08, 4.32, W, top="roof_membrane", under=W); b.box(7.2, 7.72, y1 + .1, 9.98, -4.7, -3.15, W, skip="LD", collide=True)
    # lawn side of the link: flat roof on two pairs of white piers, tall windows set back in the shade
    R = [(0, y1), (4.9, y1), (4.9, 10.12), (0, 10.12)]; b.deck(R, 3.82, 4.32, W, top="roof_membrane", under=W)
    for c0, c1 in ((9.62, .42), (8.80, .46), (5.72, .42), (5.12, .42)): b.box(.20, .62, c0 - c1 / 2, c0 + c1 / 2, -3.1, 3.82, "concrete_white", skip="TD", tint=118); b.collide_box(.2, .62, c0 - c1 / 2, c0 + c1 / 2, -3.1, 2)
    i = b.walls([(3.6, 10.0), (3.6, y1)], 3.84, None, W, closed=False, name="link window")
    tall = Window(2.55, 3.95, Fixed(1, 1, stile=.0), div_x=[-.42, .42], div_z=[.32, 1.35, 2.38], frame=.07, mullion=.06, mat="paint_cream", depth=.12, use="stair"); i[0].put(tall, i[0].L / 2, -.28)
    for y in (8.60, 5.92): b.box(.62, 3.6, y - .09, y + .09, -3.1, 3.82, W, skip="TDLR", lod=MID)
    return t


# ---------------------------------------------------------------------------------------------- south corner: the box, the food court entrance
def south_corner(b):
    ring = [(32.3, 9.98), (32.3, 7.12), (40.75, 7.12), (40.75, 16.2), (39.47, 16.2)]; w = b.walls(ring, 7.22, None, W, closed=False, name="box")
    b.flat_roof([(32.3, 7.12), (40.75, 7.12), (40.75, 16.2), (39.4, 16.2), (39.4, 9.98), (32.3, 9.98)], 7.0, parapet=.22, coping=Profile().by(.05).by(0, .2).by(-.05, .01), coping_mat=ALU)
    joints(w[1], (5.58, 3.39, 1.2), (2.2, 5.6), .4, 7.2); joints(w[2], (5.58, 3.39, 1.2, -.98), (3.0, 6.0), -1.6, 7.2)
    b.deck([(39.47, 7.0), (41.35, 7.0), (41.35, 20.5), (39.47, 20.5)], 2.62, 2.80, W, top="roof_membrane", under=W, collide=False)
    # canopy and glazed front of the food court, on the level of the sunken walk
    yd = 3.2; d = b.walls([(X1, yd), (39.35, yd)], .1, -4.75, ALU, closed=False, name="food court")
    front = Curtain(4.0, 3.62, cols=[.25, .5, .25], rows=[.60, .10, .30], cap=(.055, .07), mat=ALU, glass="glass_curtain", spandrel=(1,), spandrel_mat="metal_panel_light", use="lobby")
    front = Window(4.0, 3.62, Fixed(1, 1, stile=.0), div_x=[-1.03, 1.03], div_z=[2.18, 2.62], frame=.06, mullion=.07, mat=ALU, glass="glass_curtain", depth=.10, use="lobby",
                   lights={(0, 1): Solid("metal_panel_light", recess=.02), (1, 1): Solid("metal_panel_light", recess=.02), (2, 1): Solid("metal_panel_light", recess=.02), (1, 0): Solid(ALU, recess=.06)})
    d[0].put(Window(1.0, .95, Fixed(1, 1, stile=.0), frame=.05, mat=ALU, glass="glass_curtain", depth=.10, use="lobby"), .62, -1.50); d[0].put(Window(1.86, .95, Fixed(1, 1, stile=.0), frame=.05, mat=ALU, glass="glass_curtain", depth=.10, use="lobby"), 2.11, -1.50)
    d[0].put(Window(1.0, .95, Fixed(1, 1, stile=.0), frame=.05, mat=ALU, glass="glass_curtain", depth=.10, use="lobby"), 3.60, -1.50)
    side = Window(1.0, 2.15, Fixed(1, 1, stile=.0), frame=.05, mat=ALU, glass="glass_curtain", depth=.10, use="lobby"); d[0].put(side, .62, WALK + .02); d[0].put(side, 3.60, WALK + .02)
    d[0].put(Door(1.86, 2.17, leaves=2, leaf=Leaf("g", (), hmat=ALU, handle="long"), mat=ALU, depth=.10, use="lobby", button=True), 2.11, WALK)
    with d[0].on(2.11, -.95) as p: p.letters("COX HALL", .15, "paint_cream", z=.02, y=.085); p.letters("FOOD COURT", .15, "paint_cream", z=-.24, y=.085)
    with d[0].on(0, 0) as p, p.lod(FINE):
        for k in range(4): z = -1.98 + .11 * k; p.quad((.08, -.004, z), (4.12, -.004, z), (4.12, -.004, z + .012), (.08, -.004, z + .012), JOINT, tint=20)
    b.deck([(X1, 1.95), (39.42, 1.95), (39.42, 7.12), (X1, 7.12)], -.21, .08, ALU, top="roof_membrane", under=W, collide=False)
    b.sweep([(X1 - .02, 1.95), (39.42, 1.95), (39.42, 7.1)], Profile().by(.04).by(.06, .20).by(0, .02).by(.05).by(0, .15).by(-.12).by(0, -.3), ALU, z=-.21)
    b.box(39.35, 39.6, 3.0, 7.12, -4.7, -.21, W, skip="D")


# ---------------------------------------------------------------------------------------------- the sunken walk: ramp, walls, steps, rails
def court(b):
    c = "walk_concrete" if "walk_concrete" in MAT else "step_concrete"; xa, xb = 7.39, 39.35
    # the walk, from the passage beside the tower to the food court
    b.poly([(x, y, WALK) for x, y in [(xa, line(10.5, .0)), (10.5, line(10.5)), (36.0, line(36.0, 1.6)), (37.4, .2), (xb, .4), (xb, 3.3), (X1, 3.3), (X1, YP), (X0, YP), (X0, 10.0), (xa, 10.0)]], c)
    fl = [(7.39, 10.0), (7.39, -2.2), (X0, -2.4), (X0, 10.0)], [(X0, YP), (X0, -2.45), (24, -4.1), (36.6, -5.3), (36.6, YP)], [(36.6, 3.3), (36.6, -5.3), (39.35, -.3), (39.35, 3.3)]
    for q in fl: b.collide_quad(*[(x, y, WALK) for x, y in q])
    # ramp along the edge of the bridge
    xs = np.linspace(12.0, 38.5, 8); A = [(x, line(x, .2), ramp_z(x)) for x in xs]; B = [(x, line(x, 1.7), ramp_z(x)) for x in xs]
    b.grid(np.array([[p, q] for p, q in zip(A, B)]), c)
    for p, q, r, s in zip(A, A[1:], B[1:], B): b.collide_quad(p, q, r, s)
    b.garden_wall([(11.9, line(11.9, .125)), (39.35, line(39.35, .125))], -2.05, W, thick=.25, base=-4.75, coping=0)
    lo = [(x, line(x, 1.75)) for x in (13.5, 20, 26, 32, 38.4)]; b.garden_wall(lo, [ramp_z(x) + .22 for x, _ in lo], W, thick=.2, base=-4.7, coping=0)
    b.box(30.3, 31.25, line(30.8) - .3, line(30.8) + .32, -2.3, -1.06, W); b.box(30.24, 31.31, line(30.8) - .36, line(30.8) + .38, -1.06, -.98, W)
    top = lambda x: (x, line(x, .125), -2.05)
    for a, e in ((12.1, 30.2), (31.4, 39.2)): b.handrail([top(a), top(e)], h=.95, r=.022, mat=BLK, kind="pickets", post=1.9, spacing=.115, rails=2, collide=True)
    b.handrail([(x, line(x, 1.75), ramp_z(x) + .22) for x in (13.7, 38.3)], h=.80, r=.022, mat=BLK, kind="pickets", post=1.9, spacing=.115, rails=2, collide=True)
    # tall white walls: beside the stair before the tower, and the screen at the other end
    for x0, x1 in ((7.45, 7.70), (10.25, 10.5)): b.garden_wall([((x0 + x1) / 2, -6.6), ((x0 + x1) / 2, -1.8 if x0 < 9 else -2.43)], -1.05, W, thick=.25, base=-4.75, coping=0)
    b.garden_wall([(10.4, line(10.4, .125)), (11.95, line(11.95, .125))], -1.05, W, thick=.25, base=-4.75, coping=0)
    with b.at(8.975, -6.6, PLAZA) as p: pass
    with b.at(8.975, -2.76, 0, rot=180) as p: pass
    flight(b, (8.975, -6.6), 90, 2.55, 13, (PLAZA - WALK) / 13, .30)
    for x in (7.76, 10.19): b.handrail([(x, -6.45, PLAZA), (x, -2.85, WALK)], h=.9, r=.02, mat=BLK, end=.3)
    # steps up to the plaza at the food court end, turned with the screen wall
    t = np.radians(-13.5); o = (39.62, -4.02); flight(b, (39.78 * np.cos(t) + 2.0 * np.sin(t) * 0 + .55, 0), 0, 1, 1, .1, .1) if False else None
    ux, uy = np.cos(t), np.sin(t); S0 = lambda s, n: (s * ux - n * uy, s * uy + n * ux)
    for k in range(12):
        s0 = 36.15 + .33 * k; z = WALK + .16 * (k + 1); a, e = S0(s0, 4.55), S0(s0 + .33 if k < 11 else s0 + .62, 4.55); f0, f1 = S0(s0, 8.35 if k < 6 else 6.95), S0(s0 + .33 if k < 11 else s0 + .62, 8.35 if k < 6 else 6.95)
        b.quad((*a, z), (*e, z), (*f1, z), (*f0, z), "step_concrete"); b.quad((*f0, z - .16), (*a, z - .16), (*a, z), (*f0, z), "step_concrete")
    a, e, f1, f0 = S0(36.0, 4.55), S0(39.9, 4.55), S0(39.9, 8.35), S0(36.0, 8.35); b.collide_quad((*a, WALK), (*e, WALK + 1.92), (*f1, WALK + 1.92), (*f0, WALK))
    b.garden_wall([(38.72, -1.92), (43.6, -3.2)], [.2, .2] if False else -.2, W, thick=.22, base=-4.6, coping=0); b.garden_wall([(38.80, -1.9), (39.42, 3.1)], -1.25, W, thick=.24, base=-4.7, coping=0)
    for n in (4.70, 6.80): p0, p1 = S0(39.75, n), S0(36.2, n); b.handrail([(*p0, WALK + 1.92), (*p1, WALK + .05)], h=.9, r=.02, mat=BLK, end=.3)


def flight(b, top, rot, w, n, rise, run):
    """Steps going down into the building: top edge at `top`, direction of the way down."""
    x, y = top; d = np.array([np.cos(np.radians(rot)), np.sin(np.radians(rot))]); s = np.array([-d[1], d[0]]) * w / 2; z0 = PLAZA
    for k in range(n):
        a, e = np.array([x, y]) + d * run * (k - 0) + 0, np.array([x, y]) + d * run * (k + 1); z = z0 - rise * k
        if k: b.quad((*(a - s - d * run + d * run), z), (*(e - s - d * run + d * run), z), (*(e + s), z), (*(a + s), z), "step_concrete") if False else None
        p, q = np.array([x, y]) + d * run * k, np.array([x, y]) + d * run * (k + 1)
        b.quad((*(p + s), z - rise), (*(p - s), z - rise), (*(p - s), z), (*(p + s), z), "step_concrete") if False else b.quad((*(p - s), z - rise), (*(p + s), z - rise), (*(p + s), z), (*(p - s), z), "step_concrete")
        if k < n - 1: b.quad((*(p - s), z - rise), (*(q - s), z - rise), (*(q + s), z - rise), (*(p + s), z - rise), "step_concrete")
    p, q = np.array([x, y]), np.array([x, y]) + d * run * (n - 1); b.collide_quad((*(p - s), z0), (*(q - s), z0 - rise * n), (*(q + s), z0 - rise * n), (*(p + s), z0))


# ---------------------------------------------------------------------------------------------- the sides nobody photographs, roof plant
def rear(b, low):
    se, ne = low.right, low.back; G = b.ground
    for k, y in enumerate(np.arange(22.5, 60, 3.79)): se.put(WINDOW if k % 2 else BLIND, se.u_of(39.47, y), 5.22)
    for k, x in enumerate(np.arange(9.0, 30, 3.79)): ne.put(WINDOW if k % 2 else BLIND, ne.u_of(x, 63.27), 5.22)
    joints(se, (3.2,), (se.u_of(39.47, 28), se.u_of(39.47, 40), se.u_of(39.47, 52)), .3, 7.3); joints(ne, (3.2,), (ne.u_of(12, 63.27), ne.u_of(22, 63.27)), .3, 7.3)
    for y in (18.2, 41.0): u = se.u_of(39.47, y); se.put(Door(1.9, 2.2, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", depth=.12, use="office"), u, max(G(39.9, y), .2) + .03)
    ne.put(Door(1.9, 2.2, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", depth=.12, use="office"), ne.u_of(16.0, 63.27), G(16, 63.9) + .05)
    # flat-roofed service wing at the east corner
    R = [(29.6, 63.27), (39.47, 63.27), (39.47, 72.6), (29.6, 72.6)]; w = b.walls([(39.47, 63.2), (39.47, 72.6), (29.6, 72.6), (29.6, 63.2)], 8.75, None, W, closed=False, name="wing"); b.flat_roof(R, 8.45, parapet=.3, coping_mat=ALU)
    joints(w[0], (5.4, 3.2), (3.1, 6.2), .3, 8.6)
    b.note("Cox Hall: south-east and north-east side are not on any photograph; windows, doors and joints there repeat the lawn side")


def plant(b, r, heads):
    boxes = [(4.05, 18.3, 32.3, 39.5, 12.5), (.45, 5.1, 52.5, 63.05, 12.1)]
    def h(x, y): return max([r.height(x, y)] + [z for x0, x1, y0, y1, z in boxes if x0 - .5 < x < x1 + .5 and y0 - .5 < y < y1 + .5])
    for q in b.survey.bumps(h):
        if not (8 < q["x"] < 35 and 15 < q["y"] < 58) or q["w"] * q["d"] > 40: continue
        with b.at(q["x"], q["y"], h(q["x"], q["y"]), rot=q["rot"]) as p: p.equipment(max(.6, q["w"] - .5), max(.6, q["d"] - .5), min(3.4, q["h"]))


DIAL = None


def build():
    global DIAL
    DIAL = dial()
    b = Building("cox-hall", "Cox Hall", osm=["way/51305052"], origin=(63.03, 174.95), angle=-53.65, floors=(-4.2, .28, 4.47))
    up, low, r = main(b); heads = white_volumes(b, r); tower(b); hall(b); foot(b); lawn_side(b, low); south_corner(b); court(b); rear(b, low); plant(b, r, heads)
    return b


if __name__ == "__main__": build().save(budget=(60000, 7000, 1200), check="--check" in sys.argv)
