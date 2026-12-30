"""Hospital Annex, 531 Asbury Circle: smooth white walls at many angles, dark glass only in the slots between them, an open stair to the door one floor up and a
parapet that climbs like a spiral to the stair tower. Relation 1583249, with the service yard behind it (ways 51314329 and 51314173).

Frame as in centre_hospital.py: x along Clifton Road to the south-south-east, y toward the street, z height minus 280 m; the entrance looks to -y.
MEASURED: outline, roofs, every parapet, stair, landing and areaway from the lidar of 2018 (+-.1 m); bands of windows toward the hospital from three aerial photographs of
June 2024 (+-.3 m); glass slots and stair from the small picture of the campus map (emap/1990); blank walls toward Asbury Circle from the orthophoto of 2025."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.mesh import prism_mesh
from _hospital_gravel import GREY, Shade, gravel, paint
from centre_hospital import GRAV, MEMB, level, mass, rect, run
from centre_hospital_west import joints
import numpy as np

W, DARK, RAIL = "stucco_bright", "bronze_dark", "paint_black"
OLD, PALE = dict(tint=0), dict(tint=0)                             # weathered gravel (129 125 124) and dull membrane (168 163 161), daylight colours of the aerial of 2025
# brightness of the two gravel roofs, read off the same aerial (see _hospital_gravel.py), with the dark places where water stands
UPPER = Shade(126, -98, 4, ("qoqvrpr...ji", "wnuunpprtllm", "qrqqqqpqtsp.", "rqsp..oqott.", "q.......pqws", "nqp.....qxs.", "mmot...qtqr.", "mkmurnq..po.", "mo..vqtp...."), spots=[(144.6, -102.6, 4.6, 2.6, -28, 104), (126.6, -128.6, 3.6, 3.0, 15, 100)], gravels=GREY)
LOWER = Shade(146, -131, 4, ("trq....", "srqqqq.", "rroosqq", "ssqqsqq", ".rrqqq."), spots=[(156.2, -139.6, 3.9, 1.5, 60, 84)], gravels=GREY)
F = (-.1, 4.0, 8.1)                                            # floors
ROOF, LOW = 12.2, 9.9
BAND = Window(5.15, 1.5, Fixed(4, 1, .05), depth=.32, frame=.05, mullion=.05, mat=DARK, use="office")
T0, T1, S1 = (157.48, -121.08), (155.95, -124.29), (168.30, -131.45)   # stair tower: ends of its west side, end of its south side
FRONT = [(123.3, -104.6), (123.3, -132.5), (133.35, -132.8), (133.35, -130.75)]
EAST = [(166.17, -125.04), (167.0, -123.0), (168.85, -123.0), (174.3, -113.55), (168.3, -108.2), (168.3, -106.0), (146.2, -93.7), (138.5, -93.7), (138.4, -94.85), (135.6, -94.8), (135.5, -96.05), (133.5, -96.2)]
WING = [(144.4, -144.9), (149.1, -148.9), (160.05, -149.1), (162.2, -146.9), (162.15, -145.1), (160.3, -145.0), (160.25, -143.45), (166.8, -143.6)]
STEP = [(144.2, -134.8), (153.6, -134.8), (159.4, -126.3)]     # edge between the two roofs
COURT = [(144.8, -107.0), (159.85, -116.25), (158.75, -118.65), (155.2, -118.75), (148.07, -126.05), (145.1, -125.9), (143.0, -123.2), (136.0, -123.4), (136.1, -115.55), (140.2, -115.55), (140.2, -109.65), (136.1, -109.5), (136.1, -106.85), (140.1, -107.0)]


def ribbon(b, path, tops, z0, thick=.7, mat=W, outer=True, inner=None, lod=ALL, far=None):
    """Parapet whose top follows `tops` (one height per point, or one number); the outside lies on the right-hand side of the path. inner: height where its back ends. far: height at which the furthest stage shows its top as a white band."""
    P = np.array(path, float); n = len(P); Z = np.broadcast_to(np.asarray(tops, float), n); d = np.diff(P, axis=0); d /= np.hypot(*d.T)[:, None]; L = np.c_[-d[:, 1], d[:, 0]]; Q = np.empty_like(P); zi = z0 if inner is None else inner
    for i in range(n):
        a, c = L[max(i - 1, 0)], L[min(i, n - 2)]; m = a + c; Q[i] = P[i] + m * thick * 2 / max(m @ m, .5)
    for i in range(n - 1):
        p, q, r, s = P[i], P[i + 1], Q[i], Q[i + 1]; e, g = Z[i], Z[i + 1]
        if outer: b.quad((*p, z0), (*q, z0), (*q, g), (*p, e), mat, lod=lod)
        b.quad((*s, zi), (*r, zi), (*r, e), (*s, g), mat, lod=lod); b.quad((*p, e), (*q, g), (*s, g), (*r, e), mat, lod=lod)
        if far: b.quad((*p, far), (*q, far), (*s, far), (*r, far), mat, lod=FAR)
    if outer:
        b.quad((*Q[0], z0), (*P[0], z0), (*P[0], Z[0]), (*Q[0], Z[0]), mat, lod=lod); b.quad((*P[-1], z0), (*Q[-1], z0), (*Q[-1], Z[-1]), (*P[-1], Z[-1]), mat, lod=lod)


def ends(p, t):
    """The two end faces of a parapet along p: pairs of plan points, seen from outside the wall."""
    a, c, d, e = (np.array(q, float) for q in (p[0], p[1], p[-2], p[-1])); u, v = (c - a) / np.hypot(*(c - a)), (e - d) / np.hypot(*(e - d)); l = lambda w: np.array([-w[1], w[0]]) * t
    return [(tuple(a + l(u)), tuple(a)), (tuple(e), tuple(e + l(v)))]


def kerb(b, path, z, w=.42, h=.27):
    """Low white cover of an expansion joint, or the edge of a roof without a parapet (lidar: .27 high)."""
    b.bar([(*p, z + h / 2) for p in path], w, h, W, lod=MID)


# edge of the court: a parapet only on these two stretches, elsewhere a kerb (lidar of 2018, metre by metre)
HIGH = [[(153.2, -112.16), (159.85, -116.25), (158.75, -118.65), (155.35, -118.75)], [(149.55, -124.54), (148.07, -126.05), (145.1, -125.9), (143.0, -123.2)]]
JOINTS = [[(136.0, -99.4), (136.0, -107.05)], [(136.1, -109.4), (136.1, -107.05), (144.8, -107.15), (153.1, -112.25)], [(155.3, -118.95), (149.6, -124.75)], [(143.0, -123.45), (135.9, -123.6), (135.9, -115.6)], [(167.35, -108.9), (162.85, -117.2), (160.4, -116.6)]]


def body(b):
    """Walls, roofs and parapets. The parapets are thick: .7 to .8 m (number of laser points on them, white bands in the aerials)."""
    n = run(b, [(133.5, -96.2), (133.5, -90.2), (123.3, -90.2), (123.3, -104.6)], 14.62, mat=W, closed=False, name="north block"); run(b, [(123.3, -104.6), (133.5, -104.6), (133.5, -96.2)], 14.62, 12.0, mat=W, closed=False, collide=False, shadow=False, name="north block above the roof")
    ribbon(b, [(133.5, -96.2), (133.5, -90.2), (123.3, -90.2), (123.3, -104.6), (133.5, -104.6), (133.5, -96.2)], 14.62, 12.3, .74, outer=False, lod=MID, far=14.72); level(b, rect(123.3, 133.5, -104.6, -90.2), 12.3, MEMB, lod=MID, **PALE); level(b, rect(123.3, 133.5, -104.6, -90.2), 14.62, MEMB, lod=FAR, **PALE)
    f = run(b, FRONT, 13.4, mat=W, closed=False, name="lane side and front"); e = run(b, EAST[:-1], 13.4, mat=W, closed=False, name="north and east sides"); run(b, EAST[-2:], 12.46, mat=W, closed=False, name="gap beside the north block")
    ribbon(b, FRONT, 13.4, ROOF, .8, outer=False, lod=MID, far=13.5); ribbon(b, [*EAST[:-1], (135.4, -99.4)], 13.4, ROOF, .8, outer=False, lod=MID, far=13.5)
    run(b, [(135.5, -96.05), (135.4, -99.4), (136.2, -99.42)], 13.4, ROOF - .1, mat=W, closed=False, collide=False, shadow=False, name="end of the parapet on the roof"); ribbon(b, EAST[-2:], 12.46, ROOF, .4, outer=False, lod=MID)
    # box beside the stair, open at the top
    x = run(b, [(135.85, -130.75), (135.85, -134.95), (139.5, -135.05), (139.5, -130.65)], 14.58, -.9, mat=W, closed=False, name="box"); k = [(139.5, -130.65), (139.5, -127.5), (135.85, -127.5), (135.85, -130.75)]; run(b, k, 14.58, 12.0, mat=W, closed=False, collide=False, shadow=False, name="box above the roof")
    ribbon(b, [(135.85, -130.75), (135.85, -134.95), (139.5, -135.05), (139.5, -130.65), (139.5, -127.5), (135.85, -127.5), (135.85, -130.75)], 14.58, 12.24, .7, outer=False, lod=MID, far=14.68); level(b, [(135.85, -134.95), (139.5, -135.05), (139.5, -127.5), (135.85, -127.5)], 12.24, GRAV, lod=MID, **OLD); level(b, [(135.85, -134.95), (139.5, -135.05), (139.5, -127.5), (135.85, -127.5)], 14.58, GRAV, lod=FAR, **OLD)
    slot = [run(b, p, 12.5, -.9, mat=W, closed=False, name="glass slot", shadow=False)[0] for p in ([(133.35, -130.75), (135.85, -130.75)], [(139.5, -130.65), (144.15, -130.75)])]
    for p in ([(133.35, -130.75), (135.85, -130.75)], [(139.5, -130.65), (144.15, -130.75)]): ribbon(b, p, 12.5, ROOF, .4, outer=False, lod=MID)
    # low wing: its parapet falls from the slot to the corner and climbs again on the other side
    lo = run(b, [(144.15, -130.75), (144.2, -134.8), (144.4, -144.9)], LOW, mat=W, closed=False, name="wall beside the stair"); ribbon(b, [(144.15, -130.75), (144.2, -134.8), (144.4, -144.9)], [12.5, 12.5, 10.95], LOW, .8)
    s = run(b, WING, 10.88, mat=W, closed=False, name="low wing"); ribbon(b, WING, 10.88, LOW, .65, outer=False, lod=MID)
    run(b, [(166.8, -143.6), (171.2, -139.2), (171.25, -133.7), (168.5, -131.6), S1], LOW, mat=W, closed=False, name="low wing, east")
    ribbon(b, [(166.8, -143.6), (168.6, -141.8), (171.2, -139.2), (171.22, -136.4), (171.25, -133.7), (169.85, -132.6), (168.5, -131.6), (166.0, -130.6)], [10.88, 11.2, 11.65, 12.2, 12.65, 13.25, 13.8, 14.5], LOW, .75)
    run(b, STEP, 12.5, LOW - .2, mat=W, closed=False, name="step between the roofs", collide=False, shadow=False); ribbon(b, STEP, 12.5, ROOF, .5, outer=False, lod=MID)
    # stair tower and the end of the spiral
    run(b, [S1, (167.6, -129.7), (168.7, -127.9), (168.64, -126.13), (166.17, -125.04)], 16.3, mat=W, closed=False, name="stair tower"); run(b, [(166.17, -125.04), T0, T1, S1], 16.3, LOW - .2, mat=W, closed=False, name="stair tower above the roofs", collide=False)
    level(b, [T1, S1, (167.6, -129.7), (168.7, -127.9), (168.64, -126.13), T0], 16.3, GRAV, **OLD); ribbon(b, [(165.47, -128.61), (166.8, -128.05), (168.7, -127.9), (168.64, -126.13), (166.17, -125.04), T0, T1, S1], [20.1, 19.5, 18.75, 18.5, 18.1, 17.0, 17.0, 17.75], 16.3, .45)
    # court and roofs
    c = run(b, COURT + COURT[:1], 12.46, mat=W, closed=False, name="court", collide=False, shadow=False)
    for p in HIGH: run(b, p, 13.4, 12.46, mat=W, closed=False, name="parapet of the court", collide=False, shadow=False); ribbon(b, p, 13.4, ROOF, .7, outer=False, lod=MID, far=13.5); [b.quad((*u, ROOF), (*v, ROOF), (*v, 13.4), (*u, 13.4), W, lod=MID) for u, v in ends(p, .7)]
    for p in JOINTS: kerb(b, p, ROOF)
    up = [(123.3, -104.6), (123.3, -132.5), (133.35, -132.8), (133.35, -130.75), (144.15, -130.75), *STEP, T1, T0, *EAST, (133.5, -104.6)]
    gravel(b, up, ROOF, UPPER, holes=[COURT], far=0); b.poly([(*p, 13.4) for p in up], holes=[[(*p, 13.4) for p in COURT]], lod=FAR, **paint(121, GREY))
    gravel(b, [*STEP[::-1], *WING, (171.2, -139.2), (171.25, -133.7), (168.5, -131.6)], LOW, LOWER)
    mass(b, rect(133.0, 140.2, -115.55, -109.65), 17.85, W, GRAV, z0=12.0, rim=.5, name="stair head", inner=True, rtint=0, edge=W)
    for ring, z in (([(123.3, -104.6), (123.3, -132.5), (133.35, -132.8), (135.85, -134.95), (139.5, -135.05), (144.15, -130.75), *STEP[:2], T1, *COURT[3:9], (123.4, -104.5)], 13.4), ([T1, S1, (168.64, -126.13), (174.3, -113.55), (168.3, -107), (146.2, -93.7), (133.5, -95), (123.4, -104.5), (136.0, -106.9), *COURT[:4]], 13.4), (rect(123.3, 133.5, -104.6, -90.2), 14.62),
                    ([(144.2, -134.8), (144.4, -144.9), (149.1, -148.9), (160.05, -149.1), (166.8, -143.6), (171.2, -139.2), (171.25, -133.7), S1, (153.6, -134.8)], 11.2), (rect(133.0, 140.2, -115.55, -109.65), 18.2), ([T0, T1, S1, (168.7, -127.9)], 17.4), ([(135.85, -127.5), (135.85, -134.95), (139.5, -135.05), (139.5, -127.5)], 14.58)):
        b.shadow(*prism_mesh(np.array(ring, float), -.5 if z < 14.6 else 12.0 if z > 14.62 else 0.0, z))
    # joints of the plaster: at the floors and between the bays, near the camera only
    lev = [F[1] - .06, F[2] - .06]
    for q, us in ((f[0], (4.1, 12.0, 19.6, 27.0)), (f[1], (5.0,)), (n[1], (5.1,)), (n[2], (4.2, 12.1)), (e[2], (1.9, 9.0)), (e[3], (4.0,)), (e[5], (.6, 7.9, 15.3, 22.6)), (e[6], (3.85,)), (lo[0], ()), (lo[1], (5.0,)), (s[0], ()), (s[1], (3.65, 7.3)), (s[7 - 1], (4.2,)), (x[1], ())): joints(q, us, lev, lo=-1.2, hi=min(w_.z1 for w_ in [q]) - .02)
    return n, f, e, x, slot, s, c


def glass(b, n, f, e, x, slot, s, c):
    """Windows and doors."""
    n[2].grid(BAND, (4.95, 9.05), [8.15], rooms=2); f[0].grid(BAND, (4.95, 9.05), [8.1, 15.6, 23.4], rooms=2); e[5].grid(BAND, (.85, 4.95, 9.05), [4.2, 11.6, 19.0], rooms=2); e[2].grid(BAND, (.85, 4.95, 9.05), [5.45], rooms=2)
    c[3].grid(Window(7.5, 2.85, Fixed(5, 1, .05), depth=.3, frame=.05, mullion=.05, mat=DARK, use="office"), (.9, 5.0, 9.02), [3.85], rooms=2); c[0].grid(BAND, (4.95, 9.05), [3.4, 9.0, 14.6], rooms=2)
    a = slot[0]; [a.put(Window(2.3, 3.35, Fixed(2, 1, .05), depth=.12, frame=.05, mullion=.05, mat=DARK), a.L / 2, z + .04, use="office", floor=z) for z in F]
    g = slot[1]; g.put(Window(4.4, 3.35, Fixed(4, 1, .05), depth=.12, frame=.05, mullion=.05, mat=DARK), g.L / 2, F[2] + .04, use="office", floor=F[2])
    g.put(Window(2.3, 3.3, Fixed(2, 1, .05), depth=.12, frame=.05, mullion=.05, mat=DARK), 1.33, F[1] + .04, use="lobby", floor=F[1]); g.put(Door(1.95, 3.3, leaves=2, leaf=Leaf("g", (), stile=.09), transom=.95, mat=DARK, depth=.12, use="lobby"), 3.6, F[1] + .02)
    s[6].put(Window(2.6, 3.35, Fixed(2, 1, .05), depth=.12, frame=.05, mullion=.05, mat=DARK), 1.5, F[1] + .04, use="office", floor=F[1]); s[6].put(Window(2.6, 1.4, Fixed(2, 1, .05), depth=.12, frame=.05, mullion=.05, mat=DARK), 1.5, F[2] + .04, use="office", floor=F[2])
    d = f[0]; z = float(b.ground(122.4, -116.4)) + .03; d.put(Door(1.0, 2.15, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", use="stair"), 11.8, z)
    q = e[0]; z = max(float(b.ground(168.0, -124.4)), -.3) + .03; q.put(Door(1.1, 2.35, leaves=1, leaf=Leaf("g", (), stile=.09), mat=DARK, depth=.12, use="stair"), q.L / 2, z)
    with q.on(q.L / 2, z + 2.75) as p: p.box(-.85, .85, -1.0, 0, 0, .14, W, skip="B", lod=MID)
    # the blue panel beside the stair; the letters on the photograph cannot be read, so it carries the address
    with x[1].on(x[1].L / 2, 4.6) as p: p.box(-1.55, 1.55, -.045, 0, 0, .46, "paint_navy", skip="B", lod=MID); p.letters("531 ASBURY CIRCLE", .17, "paint_white", z=.145, y=-.05, font="DejaVu Sans")
    b.box(139.5, 144.15, -131.6, -130.7, 7.72, 8.06, W, skip="BR")


def entrance(b):
    """Open stair between a slanting balustrade and the wall of the low wing, landing, slab over the areaway. 14 steps in the lidar (plaza at 1.9); a fifteenth meets the drawn
    ground, which lies a little lower."""
    z1, z0, m = 4.0, 1.75, 15; r, t = (z1 - z0) / m, .30; top, xr = -141.05, 144.36; left = lambda y: 139.8 + (y - top) * .975   # left edge runs at 45 degrees
    for k in range(m):                                          # k = 0: the uppermost riser
        y, z = top - k * t, z1 - k * r; a = left(y); lo = z - r - (.6 if k == m - 1 else 0); b.quad((a, y, lo), (xr, y, lo), (xr, y, z), (a, y, z), "step_concrete", lod=MID)
        if k < m - 1: y2 = y - t; b.quad((left(y2), y2, z - r), (xr, y2, z - r), (xr, y, z - r), (a, y, z - r), "step_concrete", lod=MID)
    yb = top - (m - 1) * t; b.quad((left(yb), yb, z0), (xr, yb, z0), (xr, top, z1), (left(top), top, z1), "step_concrete", lod=FAR); b.collide_quad((left(yb), yb - t, z0), (xr, yb - t, z0), (xr, top, z1), (left(top), top, z1))
    L = [(140.5, -133.35), (140.5, -140.35), (139.8, top)]; land = [(139.5, -130.65), (139.5, -133.35), *L, (xr, top), (144.15, -130.75)]; level(b, land, z1, "step_concrete"); b.collide_quad((139.8, top, z1), (xr, top, z1), (144.15, -130.75, z1), (139.8, -130.7, z1))
    level(b, land, z1 - .3, "concrete_smooth", down=True, lod=MID); b.quad((139.5, -133.35, z1 - .3), (140.5, -133.35, z1 - .3), (140.5, -133.35, z1), (139.5, -133.35, z1), W, lod=MID)
    b.quad((left(top), top, z1 - .3), (xr, top, z1 - .3), (xr, yb - t, z0 - .5), (left(yb), yb - t, z0 - .5), "concrete_smooth", lod=MID)    # underside, seen from the areaway
    # balustrade: along the landing, then down beside the steps; its back faces the areaway
    P = np.array([(139.62, -133.35), (140.5, -133.35), (140.5, -140.35), (139.8, top), (left(yb) - .1, yb - .1)]); Z = np.array([4.85, 4.85, 4.85, 4.62, 2.62]); B = [z1 - .3, z1 - .3, z1 - .3, z1 - .35, z0 - .5]; th = .24
    d = np.diff(P, axis=0); d /= np.hypot(*d.T)[:, None]; N = np.c_[d[:, 1], -d[:, 0]]; Q = np.array([P[i] + (lambda m_: m_ * th * 2 / max(m_ @ m_, .5))(N[max(i - 1, 0)] + N[min(i, 3)]) for i in range(5)])
    for i in range(4):
        p, q, r_, s = P[i], P[i + 1], Q[i], Q[i + 1]
        b.quad((*q, z0 - .5 if i == 3 else z1 - .02), (*p, z1 - 1.2 if i == 3 else z1 - .02), (*p, Z[i]), (*q, Z[i + 1]), W); b.quad((*r_, B[i]), (*s, B[i + 1]), (*s, Z[i + 1]), (*r_, Z[i]), W); b.quad((*r_, Z[i]), (*s, Z[i + 1]), (*q, Z[i + 1]), (*p, Z[i]), W, lod=MID)
        b.collide_quad((*r_, B[i]), (*s, B[i + 1]), (*s, Z[i + 1] + .3), (*r_, Z[i] + .3)); b.collide_quad((*q, B[i + 1]), (*p, B[i]), (*p, Z[i] + .3), (*q, Z[i + 1] + .3))
    b.quad((*Q[4], B[4]), (*P[4], B[4]), (*P[4], Z[4]), (*Q[4], Z[4]), W, lod=MID); b.quad((*P[0], z1), (*Q[0], z1 - .3), (*Q[0], Z[0]), (*P[0], Z[0]), W, lod=MID)
    M = (P + Q) / 2; b.handrail([(*M[i], Z[i]) for i in range(1, 5)], h=.13, mat=RAIL, kind="pipe", rails=0, post=1.6, r=.024, flange=False)
    # wall under the landing and the stair toward the areaway
    for i in (2, 3): b.quad((*Q[i], -.6), (*Q[i + 1], .2 if i == 3 else -.6), (*Q[i + 1], B[i + 1] + .02), (*Q[i], B[i] + .02), W, lod=MID)
    # slab over the way down, on two posts, and the rail at the edge of the areaway
    b.box(135.3, 140.5, -137.35, -135.0, 3.74, 4.06, W, collide=False); [b.box(x - .15, x + .15, -137.2, -136.9, .2, 3.74, W, skip="TD", lod=MID, collide=True) for x in (135.55, 138.9)]
    r = [(133.42, -133.0), (133.42, -137.0), (135.3, -137.05)]; b.handrail([(*p, max(float(b.ground(*p)), 1.7)) for p in r], h=.98, mat=RAIL, kind="pipe", rails=2, post=1.5, collide=True)
    b.garden_wall([(132.0, -136.6), (132.0, -141.4)], 2.32, W, thick=.35, coping=.05, over=.02)
    # flood lamp on the wall beside the stair
    with b.at(144.32, -142.2, 9.3, rot=-90) as p: p.pipe([(0, 0, .5), (0, -.55, .62)], .022, RAIL, lod=MID); p.box(-.17, .17, -.75, -.5, .5, .66, DARK, lod=MID); p.quad((-.13, -.72, .495), (-.13, -.53, .495), (.13, -.53, .495), (.13, -.72, .495), "lamp_glow", lod=FINE); p.mark("light", 0, -.62, .45, light="wall")
    b.mark("view", 137.0, -150.5, float(b.ground(137.0, -150.5)))
    # plaza between the areaway, the stair and the sidewalk
    for q in ([(133.0, -137.3), (133.0, -145.6), (136.2, -145.6), (136.2, -144.6), (139.9, -140.6), (139.9, -137.3)], [(133.0, -145.6), (133.0, -151.0), (143.5, -151.6), (148.5, -150.4), (144.4, -146.4), (144.4, -145.2), (136.2, -145.2), (136.2, -145.6)]): b.paving.append(np.round(b.campus(np.array(q, float)), 2).tolist())


def yard(b):
    """Service yard behind the Annex: slab over a lower floor, retaining wall toward Harris Hall, low plant room with three fans.  The slab ends at the
    straight wall under the deck to the east (tools/ground/edits.py, "upper deck behind the yard", lidar: along y = -50.4)."""
    z = 1.455; q = [(127.2, -75.9), (131.0, -75.9), (131.0, -90.1), (135.95, -90.1), (135.95, -50.7), (127.2, -50.7)]; level(b, q, z, "asphalt"); [b.collide_quad((x0, y0, z), (135.95, y0, z), (135.95, y1, z), (x0, y1, z)) for x0, y0, y1 in ((131.0, -90.1, -75.9), (127.2, -75.9, -50.7))]
    run(b, [(136.2, -82.8), (136.2, -50.55), (127.2, -50.55)], z + .22, -4.3, mat="concrete_formed", closed=False, name="retaining wall of the yard", shadow=False); b.quad((135.95, -50.7, z + .22), (135.95, -90.1, z + .22), (136.2, -90.1, z + .22), (136.2, -50.55, z + .22), "concrete_smooth", lod=MID); b.quad((135.95, -50.7, z), (135.95, -90.1, z), (135.95, -90.1, z + .22), (135.95, -50.7, z + .22), "concrete_smooth", lod=MID)
    b.quad((127.2, -50.8, z + .22), (136.2, -50.8, z + .22), (136.2, -50.55, z + .22), (127.2, -50.55, z + .22), "concrete_smooth", lod=MID); b.quad((127.2, -50.8, z), (135.95, -50.8, z), (135.95, -50.8, z + .22), (127.2, -50.8, z + .22), "concrete_smooth", lod=MID)
    level(b, q, z - .35, "concrete_smooth", down=True, lod=MID); b.quad((131.0, -75.9, z - .35), (131.0, -90.1, z - .35), (131.0, -90.1, z), (131.0, -75.9, z), "concrete_smooth", lod=MID); b.quad((127.2, -75.9, z - .35), (131.0, -75.9, z - .35), (131.0, -75.9, z), (127.2, -75.9, z), "concrete_smooth", lod=MID)
    b.handrail([(136.07, -50.85, z + .2), (136.07, -90.0, z + .2)], h=1.0, mat=RAIL, kind="pipe", rails=2, post=2.4, collide=True)
    p = run(b, [(136.2, -89.05), (144.95, -89.05), (144.95, -82.8), (136.2, -82.8)], 1.42, -4.3, mat="concrete_smooth", name="plant room", shadow=False); r = rect(136.2, 144.95, -89.05, -82.8); i = rect(136.45, 144.7, -88.8, -83.05); level(b, i, 1.15, "roof_gravel_tan")
    for a in range(4): c = (a + 1) % 4; b.quad((*r[a], 1.42), (*r[c], 1.42), (*i[c], 1.42), (*i[a], 1.42), "concrete_smooth", lod=MID); b.quad((*i[c], 1.15), (*i[a], 1.15), (*i[a], 1.42), (*i[c], 1.42), "concrete_smooth", lod=MID)
    p[1].put(Door(1.9, 2.2, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service", use="stair"), 1.6, max(float(b.ground(145.6, -87.4)), -3.4) + .03); p[1].row(Window(1.4, 1.1, Louver(.1), depth=.1, mat="aluminium"), -1.2, [3.6, 5.3], use="stair")
    for x, y, h, r in ((141.2, -87.8, 1.6, .62), (143.6, -87.8, 1.6, .62), (139.8, -86.3, 1.3, .42)):          # lidar 2018 and the oblique photographs of 2024
        with b.at(x, y, 1.15, lod=MID) as g: g.exhaust_fan(r, h)


def build():
    b = Building("hospital-annex", "Hospital Annex", osm=["relation/1583249", "way/51314329", "way/51314173"], origin=(234.3, 233.1), angle=-63.83, floors=F); b.paving = getattr(b, "paving", []); b.thrift = "far"
    glass(b, *body(b)); entrance(b); yard(b)
    b.foot_ok(4, "glass slot over the areaway, its floor lies below the plaza", 134.6, -130.8, 1.6); b.foot_ok(12, "service room in the yard", 145.0, -86.0, 5.0)
    b.note("hospital-annex: walls toward the court, the walls beside Harris Hall and the two doors at the lane and beside the stair tower are not on any photograph; their windows and doors follow the visible sides.")
    b.note("hospital-annex: the letters on the blue panel beside the stair are not readable on the only photograph; it carries the address 531 Asbury Circle.")
    return b


if __name__ == "__main__": build().save(budget=(30000, 3500, 900), check="--check" in sys.argv)
