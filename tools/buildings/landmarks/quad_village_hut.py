"""The small brick shop with the tall pointed metal roof, 1405 Oxford Road, Emory Village, OSM way/51298368.

Frame: x runs along the narrow street front from left to right, y into the building, z = world height; origin (-188.7, -260.7), front facing 52 degrees.
MEASURED: one undated picture solved together with the lidar of 2018 (seams of the pyramid within 1 px, other lines within 4 px, about 5 cm; courses of the side wall level): width, piers, window, sign, awning,
side window, gutter and the pyramid; lidar: roof, parapets, fans, rear end, shed, ground.  The aerial of October 2025 still shows the pyramid, its metal now nearly white, and a white membrane on the flat roof.  GUESSED: see build()."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import numpy as np
from kit import *
from _quad_village import *

BRK, UMB, CRM, WHT, METAL, MEM = "brick_brown", "paint_umber", "paint_cream", "paint_white", "metal_seam_white", "roof_tpo"
XL, XR, YB, FL = -2.21, 2.64, 15.45, -13.27                                                # walls and floor of the shop
CAP, ROOF = -9.10, -9.55                                                                   # coping of the long sides, roof at its high end


def pyramid(b):
    """Steep roof over the street end, straight up to a small flat top; on three sides its foot bends out over the wall, the rear face stands on the flat roof."""
    x0, x1, y0, y1 = (lambda d: -.228 - .2425 * d), (lambda d: .438 + .2425 * d), (lambda d: 2.249 - .2425 * d), (lambda d: 2.822 + .23 * d); level = lambda z: (z, x0(-2.25 - z), x1(-2.25 - z), y0(-2.25 - z), y1(-2.25 - z))
    R = [(-8.92, -2.27, 2.74, -.09, 5.10), (-8.86, -2.13, 2.45, .18, 4.86), (-8.76, -1.98, 2.24, .43, 4.62), (-8.60, -1.82, 2.03, .655, 4.37), level(-8.47), level(-8.2), level(-2.25)]
    K = [np.array([(a, c, z), (e, c, z), (e, d, z), (a, d, z)]) for z, a, e, c, d in R]     # corners of each level
    for k, s0 in ((0, .105 - .202), (1, 1.028), (3, 1.028)):                                 # seams every 40 cm as in the picture
        for l, rows in (((0,), K), ((1,), [K[0], K[2], K[4], K[6]]), (FAR, [K[0], K[6]])):
            P = np.array([[q[k] for q in rows], [q[(k + 1) % 4] for q in rows]]); a = k % 2; v = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P.mean(0), axis=0), axis=1))]; b.grid(P, METAL, uv=np.stack([(P[..., a] - s0) * (-1 if k == 3 else 1) * .41 / .402, np.broadcast_to(v, P.shape[:2])], 2), tint=132, lod=l)
    (xl, _, _), (xr, yk, zk) = K[4][0], K[4][2]; zr = -9.62; yr = y1(-2.25 - zr); P = np.array([[(xr, yr, zr), (xr, yk, zk), K[6][2]], [(xl, yr, zr), (xl, yk, zk), K[6][3]]])
    Q = np.array([[(*K[0][j][:2], zr), K[0][j], K[6][j]] for j in (2, 3)])      # farther away the bent foot is a straight one: the rear face goes out to its edges
    for q, l in ((P, (0, 1)), (Q, FAR)): b.grid(q, METAL, uv=np.stack([-q[..., 0], q[..., 2]], 2), tint=132, lod=l)
    for s, x, w, j in ((1, xr, XR - .2, 2), (-1, xl, XL + .2, 3)):                            # the bent foot ends beside the rear face: corner, end and inner cheek
        row = [K[i][j] for i in (4, 3, 2, 1, 0)]; A = [np.array((x, q[1], q[2])) for q in row]; o = row[-1]; put = lambda *q: b.poly([tuple(v) for v in q][::s], METAL, lod=MID)
        put(A[0], row[1], A[1]); [put(A[i], row[i], row[i + 1], A[i + 1]) for i in (1, 2, 3)]
        put((o[0], o[1], -9.12), (w, o[1], -9.12), (w, o[1], zr), (x, o[1], zr), A[-1], o); put((x, yr, zr), *A, (x, o[1], zr))
    (x0, y0, z0), (x1, y1, _) = K[0][0], K[0][2]                                              # underside of the bent foot
    for a, c, d, e in ((x0, XL + .04, y0, y1), (XR - .04, x1, y0, y1), (XL + .04, XR - .04, y0, .04)): b.quad((a, e, z0), (c, e, z0), (c, d, z0), (a, d, z0), METAL, tint=70, lod=MID)
    a, c, d = K[6][0], K[6][2], .04; b.box(a[0] - d, c[0] + d, a[1] - d, c[1] + d, -2.26, -2.18, METAL, lod=MID); b.quad(*map(tuple, K[6]), METAL, lod=FAR)
    b.shadow([*map(tuple, K[4]), (.105, 2.535, -1.4)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 2, 1), (0, 3, 2)])


def front(b, f, s):
    """Cream lattice piers, recessed window and door under a red awning, blank sign board, gutter; f: street front, s: long side toward the car park."""
    X = lambda x: x - XL; z = lambda q: q - FL; x0, x1 = -1.556, 2.212; w = x1 - x0; L = lambda x: x - x0; f.zone(-20, -9.242, UMB); a, m0, m1, e = L(-1.466), L(-.058), L(.002), L(1.342); lo, up = (z(-12.77), z(-12.24)), (z(-12.17), z(-10.60))
    f.put(Front(w, 2.80, [(a, m0, *lo), (m1, e, *lo), (a, m0, *up), (m1, e, *up)], doors=[(L(1.405), w, 2.15, 1, Leaf("g", (), stile=.06, kick=.10, handle="pull", hand="right"), "1405")],
                fills=[(0, L(1.39), 0, .42, UMB, .014), (0, L(-1.49), .42, 2.80, UMB, .014), (L(-1.42), L(1.28), .10, .32, CRM, .03), (L(-1.49), L(1.38), .42, .47, CRM, .05)], mat=CRM, door_mat=CRM, depth=.40, muntin=.045), X((x0 + x1) / 2), FL, use="lobby")
    with f.on(-XL, 0) as p:                                                                 # from here on x of the frame of the building
        for a, c in ((XL + .015, x0), (2.17, XR - .06)): p.box(a, c, -.03, 0, FL - .02, -9.78, CRM, tint=96, skip="BD", lod=ALL)
        p.box(XL + .015, XR - .06, -.03, 0, -9.78, -9.242, CRM, tint=96, skip="BT", lod=ALL); p.box(x0, 2.17, -.03, 0, -10.08, -9.78, CRM, tint=96, skip="BT", lod=MID); p.box(XL, XR, -.045, 0, -9.27, -8.93, UMB, skip="B", lod=MID)
        p.box(-1.62, 1.92, -.09, -.03, -9.99, -9.36, CRM, skip="B", lod=ALL); p.frame(-1.64, 1.94, -10.01, -9.34, .075, -.11, -.09, "paint_signal_red", lod=FINE, outer=-.03)      # sign board, blank
        with p.at(.36, -.03, -10.03) as q: q.awning(3.88, 1.22, .94, "cloth_red", valance=.155)
        with p.at(.02, -.045, -9.21) as q: q.wall_light("flood", mat=WHT, mark=False)
        p.box(XL - .10, XR + .12, -.10, 0, -9.15, -9.06, CRM, skip="B", lod=MID); p.pipe([(-1.80, -.13, -8.89), (2.27, -.13, -8.89)], .072, METAL, n=(8, 4, 0)); [p.box(x - .02, x + .02, -.15, 0, -9.0, -8.95, CRM, skip="B", lod=FINE) for x in (-1.72, .22, 2.05)]
    with s.on() as p:                                                                       # lattice return, downpipe, gutter along the foot of the pyramid
        p.box(.02, .35, -.03, 0, FL - .25, -9.242, CRM, tint=96, skip="BD", lod=MID); p.box(.0, 5.10, -.12, 0, -9.15, -9.06, CRM, skip="B", lod=MID); p.pipe([(.20, -.13, -8.89), (4.30, -.13, -8.89)], .072, METAL, n=(8, 4, 0)); p.downpipe(-13.62, -9.0, x=.50, mat=WHT, r=.055, head=False); p.box(.40, .60, -.24, 0, -13.75, -13.36, "step_concrete", skip="BD", lod=FINE)


def build():
    b = Building("village-hut", "Emory Village, 1405 Oxford Road", osm=["way/51298368"], origin=(-188.7, -260.7), angle=128, floors=(FL,)); b.services = "house"
    w = b.walls([(XL, 0), (XR, 0), (XR, YB), (XL, YB)], [-8.94, CAP - .07, -9.92, CAP - .07], mat=BRK, name="body", below=.6, tint=70); f, s, r, g = w; front(b, f, s)
    # flat roof behind the pyramid, falling to the rear; parapets with a white metal coping
    z = lambda y: ROOF - .034 * (y - 5); b.poly([(XL + .2, 4.1, z(4.1)), (XR - .2, 4.1, z(4.1)), (XR - .2, YB, z(YB)), (XL + .2, YB, z(YB))], MEM, tint=106)
    for q, y in ((s, 0), (g, 0)):
        with q.on() as p: p.box(-.012, q.L + .012, -.14, .21, CAP - .07, CAP, WHT, lod=MID); p.box(-.012, q.L + .012, -.14, .21, CAP - .07, CAP, WHT, skip="D", bevel=0, lod=FAR); p.quad((q.L, .2, -9.95), (0, .2, -9.95), (0, .2, CAP), (q.L, .2, CAP), MEM)
    for q, u in ((s, s.L), (g, 0)):                                                          # ends of the parapets above the lower rear wall
        with q.on() as p: Q = [(u, 0, -9.95), (u, .2, -9.95), (u, .2, CAP - .03), (u, 0, CAP - .03)]; p.poly(Q if u else Q[::-1], BRK, tint=70)
    with r.on() as p:                                                                       # eave of the rear, 0.35 m deep (the lidar has the roof 0.7 m longer than the wall drawn here), gutter and downpipe
        p.box(.2, r.L - .2, -.35, .02, -10.02, z(YB) - .004, WHT, skip="B", top=MEM, bevel=0, lod=MID); p.pipe([(.35, -.40, -9.96), (.35, -.10, -10.35)], .045, WHT, n=(6, 0, 0), lod=FINE); p.downpipe(-14.85, -10.3, x=.35, mat=WHT, r=.045, head=False)
    b.sweep([r.point(.2, .35), r.point(r.L - .2, .35)], GUTTER, "aluminium", z=-10.01, closed=False, lod=MID)
    pyramid(b)
    for q, a in ((s, 0), (g, g.L - 5.10)):                                                    # dark board between the walls and the metal
        with q.on() as p: p.box(a, a + 5.10, -.03, 0, CAP - .02, -8.90, UMB, skip="BT", lod=MID)
    # window of the long side in its white frame (it held a poster: left plain)
    s.put(Window(1.646, 1.80, Fixed(1, 1), mat=WHT, depth=.08, use="lobby"), 1.873, -12.81, floor=FL)
    with s.on(1.873, -12.81) as p: p.frame(-.883, .883, -.06, 1.86, .062, -.035, .0, WHT, lod=MID, outer=0)
    # rear half of the long side and the wall over the shed (no photograph): two small windows, louvres, a gas meter; the front half is plain brick in the picture
    kw = dict(mat="paint_grey", depth=.1, use="lobby"); S = Window(.62, .55, Fixed(1, 1), lod2=False, **kw); V = lambda a, c: Window(a, c, Louver(pitch=.10, mat="louver"), frame=.05, mat="paint_grey", depth=.08, lod2=False)
    s.put(V(.9, .6), 8.3, -11.0); s.put(S, 10.2, -11.7); s.put(S, 11.5, -11.7); r.put(V(.8, .6), 2.6, -11.5); r.put(S, .95, -11.6)
    with s.on() as p:
        gas_meter(p, 14.35, round(float(b.ground(*s.point(14.35, .3))), 2), -9.4)
        with p.at(12.35, 0, -10.75) as q: q.vent(.35, .25)
    # storage shed against the rear wall
    h = b.walls([(-2.45, YB - .02), (-2.45, 18.4), (1.0, 18.4), (1.0, YB - .02)][::-1], -12.36, mat="metal_panel_light", name="shed", closed=False, below=.6); q = [(-2.53, YB), (1.08, YB), (1.08, 18.48), (-2.53, 18.48)]; b.extrude(q, -12.38, -12.28, "roof_metal", bottom=True, lod=ALL); b.shadow_box(-2.45, 1.0, YB, 18.4, -15.3, -12.3); b.collide([(*v, -12.28) for v in q], [(0, 1, 2), (0, 2, 3)])
    D = Door(.95, 2.05, leaves=1, leaf=Leaf("p", (), handle="lever"), mat="paint_grey", kind="service", depth=.06, reader=False); u = 1.45; x, y = h[0].point(u, .5); h[0].put(D, u, round(float(b.ground(x, y)), 2) + .03)
    # the walk of the shop next door lies half a metre higher
    with b.lod(MID): b.garden_wall([(-2.42, .1), (-2.42, -2.85)], -12.34, "concrete_cast", thick=.2, coping=.06, coping_mat="concrete_cast", over=.02)
    b.foot_ok(4, "window sill .42 m above the floor of the shop as in the picture; the drawn ground at its left end is up to .3 m too high until village_hut_terrain.json is built in", x=-1.5, y=.4, r=3)
    for t in ("1405 Oxford Road: a restaurant in the only picture (before 2022), closed since; sign board, side window and the red panel that hung on the pyramid are left plain or out, awning and colours may have changed.",
              "1405 Oxford Road: the cream lattice in front of the piers is drawn as a closed board; the rear half of the long side with its small windows, louvres and meters, the rear wall, the shed with its door (size from the lidar) and the low wall to the neighbour are guesses."): b.note(t)
    return b


if __name__ == "__main__": build().save(budget=(4000, 700, 150), check="--check" in sys.argv)
