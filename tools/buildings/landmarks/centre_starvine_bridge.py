"""Starvine Way bridge over the CSX railway: concrete road bridge in an even bend, way 64626836. t = metres along the axis from its west end, o = metres to the left (north) of it.

MEASURED in the lidar of 2018: the bend is a circle of 182.6 m radius (axis within 5 cm over 140 m), road height, distance of the parapets (9.92 m), their height (1.2 m above the road), the raised
walk on the north side, the wide abutment at the west end whose parapets turn outward and back, the falling road east of it. SEEN on two aerial pictures: solid light parapets, pillars every 6.1 m
that stand a little higher, the whole top in pale concrete. GUESSED: beams, piers, the east abutment (no photograph from below exists); six spans that fit the pillars and leave the tracks free.

EAST OF THE BRIDGE the campus has no fine ground any more, so the road goes on in this model until it runs under the drawn ground 190 m farther on: its line is that of the map (asphalt, footway on the
north side), its height is measured in the lidar; kerbs, gutters, verges and the slopes of the bank are a guess, for the aerial pictures show only tree crowns there."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _bridges import *

CX, CY, R = 795.70, 315.87, 182.61; A0 = float(np.arctan2(463.23 - CY, 687.72 - CX))
T_ = [-30, -20, -12, -8, -4, 0, 4, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130, 138.5, 145, 151, 157, 163, 170, 176, 182, 188, 194, 200, 212, 224, 236, 248, 260, 272, 284, 296, 308, 320, 332, 345]
H_ = [18.27, 18.17, 17.99, 18.03, 18.15, 18.30, 18.41, 18.55, 18.86, 19.15, 19.35, 19.42, 19.35, 19.16, 18.84, 18.39, 17.80, 17.07, 16.28, 15.47, 14.81, 14.23, 13.70, 13.18, 12.72, 12.34, 11.96, 11.50, 11.10, 10.75, 10.44, 9.83, 9.21, 8.77, 8.41, 8.16, 7.99, 7.87, 7.79, 7.84, 8.01, 8.15, 8.28]
LINE = [(830.02, 495.23), (835.89, 494.00), (841.72, 492.57), (853.19, 489.05), (866.46, 484.59), (879.63, 479.84), (892.89, 475.34), (906.40, 471.71), (920.10, 468.79), (933.93, 466.67), (947.89, 465.58), (961.88, 465.17), (975.88, 465.03), (989.88, 464.91), (1003.88, 464.79), (1017.88, 464.68)]   # the axis from t = 150 on, campus metres
T0, BAY, N = 2.75, 6.1, 24; T1 = T0 + BAY * N; PIER = [T0 + BAY * k for k in (3, 8, 12, 16, 20)]                  # the pillars of the parapet; piers stand below some of them
IN, OUT, KERB, WALK = 4.81, 5.11, 2.45, .14                    # inner and outer face of the parapets, kerb of the walk (left), its height
SLAB, BEAM, PH = .22, 1.37, 1.13                               # slab, beams, parapet above the road
ROAD, FOOT, CONC, PAR = "road_concrete", "walk_concrete", "concrete_smooth", "concrete_white"


def build():
    from scipy.interpolate import CubicSpline, PchipInterpolator
    f = PchipInterpolator(T_, H_); b = Building("starvine-bridge", "Starvine Way Bridge", osm=(), origin=(687.72, 463.23), angle=0.0); b.services = None; stand(b)
    H = lambda t: f(np.asarray(t, float)); q = np.array(LINE); line = CubicSpline(150 + np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))], q)
    def P(t, o, z=0.0, on=True):
        """Point at t, o; z above the road, or absolute with on=False."""
        t, o = np.broadcast_arrays(np.asarray(t, float), np.asarray(o, float)); a = A0 - t / R; p = np.stack([CX - 687.72 + (R + o) * np.cos(a), CY - 463.23 + (R + o) * np.sin(a), (H(t) if on else 0) + z + np.zeros_like(t)], -1); e = t > 150
        if e.any(): c, d = line(t[e]), line(t[e], 1); d /= np.linalg.norm(d, axis=-1)[..., None]; p[e, :2] = c - [687.72, 463.23] + np.stack([-d[..., 1], d[..., 0]], -1) * o[e][..., None]
        return p
    g = lambda t, o: (lambda p: np.asarray(b.ground(p[..., 0], p[..., 1])))(P(t, o))
    def run(ring, T, mat, lod=ALL, caps=True, on=True, tint=None, skip=(), open_=False):
        """Cross section (o, z) drawn along the bend; every edge of it is a strip of its own."""
        r = np.asarray(ring, float); q = np.roll(r, -1, 0); r = r[::-1] if (r[:, 0] * q[:, 1] - q[:, 0] * r[:, 1]).sum() > 0 else r; n = len(r); skip = (n - 1,) if open_ else skip          # open_: without the edge from the last point back to the first
        for i in range(n):
            if i not in skip: j = (i + 1) % n; b.grid(np.stack([P(T, r[i, 0], r[i, 1], on), P(T, r[j, 0], r[j, 1], on)], 1), mat, lod=lod, tint=tint)
        if caps: b.poly(P(T[0], r[:, 0], r[:, 1], on), mat, lod=lod, tint=tint); b.poly(P(T[-1], r[:, 0], r[:, 1], on)[::-1], mat, lod=lod, tint=tint)
    grid = {0: [T0 + BAY * k for k in range(N + 1)], 1: [T0 + BAY * k for k in range(0, N + 1, 2)], 2: [T0 + BAY * k for k in range(0, N + 1, 4)]}
    def st(a, c, l=0): return np.unique(np.r_[a, [t for t in grid[l] if a + .3 < t < c - .3], c])

    # ------------------------------------------------------------ the top: road and walk between the joints over the piers, dark rubber in the joints
    HEAD = 4.6                                                  # up to here the paving is fitted to the ground, which has a lump of 0.2 m behind the abutment
    J = [HEAD, *PIER, T1 - .15]
    for l in ALL:
        for a, c in (list(zip(J[:-1], J[1:])) if l == 0 else [(J[0], J[-1])]):
            T = st(a + (.03 if l == 0 else 0), c - (.03 if l == 0 else 0), l)
            for o0, o1, m, z, t in ((-IN, KERB, ROAD, 0, None), (KERB, KERB + .15, "step_concrete", WALK, None), (KERB + .15, IN, FOOT, WALK, None)): b.grid(np.stack([P(T, o0, z), P(T, o1, z)], 1), m, lod=(l,), tint=t)
            if l < 2: b.grid(np.stack([P(T, KERB, 0), P(T, KERB, WALK)], 1), "step_concrete", lod=(l,))
    for t in J: b.grid(np.stack([P([t - .03, t + .03], -IN, -.015), P([t - .03, t + .03], KERB, -.015)], 1), "shadow_void", lod=FINE); b.grid(np.stack([P([t - .03, t + .03], KERB, WALK - .015), P([t - .03, t + .03], IN, WALK - .015)], 1), "shadow_void", lod=FINE)
    # ------------------------------------------------------------ approaches: they follow the road and run into the ground
    high = lambda p: b.high(p[..., 0], p[..., 1], .22)
    M0, M1 = np.array([.05, -10.66]), np.array([-10.42, 2.60]); mn = np.array([M1[1] - M0[1], M0[0] - M1[0]]); mn /= np.hypot(*mn)             # the line where the drawn street ends
    def front(o):
        """Where the paving begins at the west end: a hand's breadth beyond the end of the drawn street, which is a straight line across the bend."""
        t = np.linspace(-14, 3, 341); q = (P(t, np.full(341, float(o)))[:, :2] - M0) @ mn; return float(np.interp(-.12, *((q, t) if q[-1] > q[0] else (q[::-1], t[::-1]))))
    for a, c, wide in ((None, HEAD, 8.25),):
        west = a is None; top = lambda T: np.clip((T + 7) / 3, 0, 1) if west else np.clip((c - T) / 6, 0, 1)
        def sheet(o0, o1, z, l, kerb=False):
            """Rows along the road; at the west end each column starts at the end of the drawn street. The paving stays 25 mm above the ground."""
            O = [o0, o1] if kerb or l else np.linspace(o0, o1, max(1, int(round((o1 - o0) / .8))) + 1); G = []
            for o in O:
                T = np.linspace(front(o), c if max(abs(o0), abs(o1)) < IN + .01 else T0 + .15, (30, 10, 4)[l]) if west else np.unique(np.r_[np.arange(a, c, (1.5, 4.5, 9)[l]), c]); p = P(T, np.full(len(T), float(o))); r = p[:, 2] + 0
                if west: r = np.maximum(r, high(p) + .025)
                else: r[-1] -= .12
                p[:, 2] = r + z * top(T); G.append(p)
            return np.stack(G, 1)
        for o0, o1, m, z in ((-IN, KERB, ROAD, 0), (KERB, KERB + .15, "step_concrete", WALK), (KERB + .15, IN, FOOT, WALK)) + (((IN, wide, FOOT, WALK), (-wide, -IN - .15, FOOT, WALK), (-IN - .15, -IN, "step_concrete", WALK)) if west else ()):
            for l in ALL:
                G = sheet(o0, o1, z, l); b.grid(G, m, lod=(l,))
                if west and l < 2: b.grid(np.stack([G[0] - [0, 0, .09], G[0]], 0), m, lod=(l,))
                if west and l < 2 and wide in (o1, -o0):          # the free outer edge of the pavement: its slab goes down into the lawn
                    E = G[:, -1 if o1 == wide else 0]; gr = np.min([b.ground(E[:, 0] + u, E[:, 1] + v) for u, v in ((0, 0), (.15, 0), (-.15, 0), (0, .15), (0, -.15))], 0); D0 = np.c_[E[:, :2], np.minimum(E[:, 2] - .09, gr - .22)]; b.grid(np.stack([D0, E], 1), m, flip=o1 == wide, lod=(l,))
                    k = np.flatnonzero(E[:, 2] - gr > .25)
                    if l and len(k): i, j = max(k[0] - 1, 0), min(k[-1] + 1, len(E) - 1); up = [0, 0, .03]; print('skirt', round(float((E[:, 2] - gr).max()), 2)); b.collide([D0[i], D0[j], E[j] - up, E[i] - up], [[0, 2, 1], [0, 3, 2]] if o1 == wide else [[0, 1, 2], [0, 2, 3]])
        for o, up in ((KERB, False),) + (((-IN, True),) if west else ()):
            for l in MID: A, B = sheet(o, o + 1e-3, 0, l)[:, 0], sheet(o, o + 1e-3, WALK, l)[:, 0]; b.grid(np.stack([A, B + [0, 0, 1e-4]], 1), "step_concrete", lod=(l,), flip=up)
        for o0, o1, z in ((-wide, -IN, WALK), (-IN, KERB, 0), (KERB, IN, WALK), (IN, wide, WALK)) if west else ((-IN, IN, 0),):
            q = sheet(o0, o1, z, 1, True) - [0, 0, .012]
            for i in range(len(q) - 1): b.collide([q[i, 0], q[i + 1, 0], q[i + 1, 1], q[i, 1]], [[0, 1, 2], [0, 2, 3]])
    for t0, t1 in zip(grid[1][:-1], grid[1][1:]):
        for o0, o1, z in ((-IN, KERB, -.012), (KERB, IN, WALK - .012)): q = P([t0, t1], o0, z), P([t0, t1], o1, z); b.collide([q[0][0], q[0][1], q[1][1], q[1][0]], [[0, 1, 2], [0, 2, 3]])

    # ------------------------------------------------------------ slab edge, parapets, pillars
    for sd in (-1, 1):
        lip = 0.0 if sd < 0 else WALK - .01
        for l in ALL:
            T = st(T0 + .2, T1, l); top = PH if l == 2 else PH - .12
            run([(sd * IN, lip - .01), (sd * (IN + .02), top), (sd * (OUT - .02), top), (sd * (OUT - .02), -.02), (sd * OUT, -.04), (sd * OUT, -SLAB - .12), (sd * (OUT - .3), -SLAB - .12), (sd * (OUT - .3), -SLAB + .1)] if l == 0 else [(sd * IN, lip - .01), (sd * IN, top), (sd * OUT, top), (sd * OUT, -SLAB - .1), (sd * (OUT - .28), -SLAB - .1)][:5 if l == 1 else 4], T, PAR, lod=(l,), caps=l == 0, open_=l == 2)
        for l in MID: run([(sd * (IN - .05), PH - .12), (sd * (IN - .05), PH - .02), (sd * (IN - .02), PH), (sd * (OUT + .02), PH), (sd * (OUT + .05), PH - .02), (sd * (OUT + .05), PH - .12)] if l == 0 else [(sd * (IN - .05), PH - .12), (sd * (IN - .05), PH), (sd * (OUT + .05), PH), (sd * (OUT + .05), PH - .12)], st(T0, T1, l), PAR, lod=(l,), tint=140, caps=l == 0)
        for k in range(N + 1):
            t = T0 + BAY * k; x, y, z = P(t, sd * (IN + OUT) / 2)
            with b.at(x, y, z, rot=float(np.degrees(A0 - t / R)) - 90) as p:
                p.box(-.22, .22, -.22, .22, -SLAB - .16, 1.30, PAR, skip="T", bevel=0, lod=FINE); p.box(-.27, .27, -.27, .27, 1.30, 1.40, PAR, bevel=0, lod=FINE, tint=140); p.box(-.24, .24, -.24, .24, -SLAB - .16, 1.40, PAR, skip="D", bevel=0, lod=(1,))
        for t0, t1 in zip(grid[1][:-1], grid[1][1:]): A, B = P([t0, t1], sd * (IN - .04), -.1), P([t0, t1], sd * (IN - .04), 1.3); b.collide([A[0], A[1], B[1], B[0]], [[0, 1, 2], [0, 2, 3]])

    # ------------------------------------------------------------ slab and beams
    for l in MID: T = st(T0, T1, l); b.grid(np.stack([P(T, -OUT + .29, -SLAB), P(T, OUT - .29, -SLAB)], 1), CONC, flip=True, tint=80, lod=(l,))
    E = [T0 + 1.75, *PIER, T1 - .9]; sec = [(-.33, -BEAM), (.33, -BEAM), (.33, -BEAM + .20), (.135, -BEAM + .43), (.065, -.42), (.25, -.27), (.25, 0), (-.25, 0), (-.25, -.27), (-.065, -.42), (-.135, -BEAM + .43), (-.33, -BEAM + .20)]   # the web tapers: the packer counts upright faces 2.4 m high on a slope as house walls, and the walk above them would lie in their shade
    for a, c in zip(E[:-1], E[1:]):
        for o in (-4.0, -2.0, 0, 2.0, 4.0):
            p0, p1 = P(a + .05, o, -SLAB), P(c - .05, o, -SLAB); d = p1 - p0; m = np.array([-d[1], d[0]]) / np.hypot(*d[:2]); sag = max(0.0, float(H(np.linspace(a, c, 9)).max() - max(H(a), H(c))))
            for l, r in ((0, sec), (1, [(-.33, -BEAM), (.33, -BEAM), (.14, 0), (-.14, 0)])):
                n = len(r); q = np.array([[*(p[:2] + m * y), p[2] + z] for p in (p0, p1) for y, z in r]); i = np.arange(n) if l == 0 else np.array([0, 1, 3]); j = (i + 1) % n; b.solid((q, np.vstack([np.c_[i + n, i, j], np.c_[i + n, j, j + n]])), CONC, crease=20, lod=(l,), tint=136)
        run([(-4.2, -SLAB), (-4.2, -SLAB - BEAM), (4.2, -SLAB - BEAM), (4.2, -SLAB)], [a, c], CONC, lod=FAR, caps=False, open_=True, tint=110)

    # ------------------------------------------------------------ piers: cross beam on three round columns
    zb = -SLAB - BEAM
    for t in PIER:
        x, y, z = P(t, 0); low = [float(np.min(g([t - .6, t, t + .6], o))) - z for o in (-3.3, 0, 3.3)]
        with b.at(x, y, z, rot=float(np.degrees(A0 - t / R)) - 90) as p:
            p.box(-.6, .6, -4.6, 4.6, zb - 1.16, zb - .06, CONC, skip="T", bevel=0, lod=FAR)
            for l in MID: p.solid(prism_x([(-4.75, zb - .62), (-3.9, zb - 1.22), (3.9, zb - 1.22), (4.75, zb - .62), (4.75, zb - .06), (-4.75, zb - .06)], -.62, .62), "concrete_stained" if l == 0 else CONC, crease=20, lod=(l,))
            for o in (-4.0, -2.0, 0, 2.0, 4.0): p.box(-.5, .5, o - .28, o + .28, zb - .06, zb + .002, "shadow_void", skip="TD", bevel=0, lod=FINE)
            for o, gz in zip((-3.3, 0, 3.3), low):
                for l, n in ((0, 16), (1, 6), (2, 3)): c = np.linspace(0, 2 * np.pi, n, endpoint=False); p.loft([np.c_[np.cos(c) * .46, o + np.sin(c) * .46, np.full(n, v)] for v in (gz - 1.0, zb - 1.20)], CONC, caps=False, lod=(l,), tint=136)
                q = [(-.4, o - .4), (.4, o - .4), (.4, o + .4), (-.4, o + .4)]; p.collide([(*v, z_) for z_ in (gz - .5, zb - 1.2) for v in q], [v for i in range(4) for v in ((i, (i + 1) % 4, 4 + (i + 1) % 4), (i, 4 + (i + 1) % 4, 4 + i))])
            p.shadow_box(-.45, .45, -3.75, 3.75, min(low) - .5, zb - 1.2) if False else [p.shadow_box(-.4, .4, o - .4, o + .4, gz - 1.0, zb - 1.0) for o, gz in zip((-3.3, 0, 3.3), low)]; p.shadow_box(-.6, .6, -4.6, 4.6, zb - 1.2, zb + .3)

    # ------------------------------------------------------------ west abutment: breast wall under the deck, side walls that turn out and back, parapet on top
    W = 8.5; t3 = T0 + .15
    def wall(path, mat=PAR, top=PH, th=.3, foot=.8, post=()):
        """Wall with parapet along straight pieces of (t, o); it stands on the ground outside, the outer face lies on the path."""
        for (ta, oa), (tb, ob) in zip(path[:-1], path[1:]):
            n = max(2, int(round(np.hypot(tb - ta, ob - oa) / 1.5)) + 1); t = np.linspace(ta, tb, n); o = np.linspace(oa, ob, n); q = P(t, o); d = q[-1, :2] - q[0, :2]; d /= np.hypot(*d); nr = np.array([d[1], -d[0]]); zt = H(t) + top; zf = np.minimum(b.ground(q[:, 0] + nr[0] * .5, q[:, 1] + nr[1] * .5), b.ground(q[:, 0] + nr[0] * 1.6, q[:, 1] + nr[1] * 1.6)); zf = np.minimum(np.minimum(zf, H(t) - .1) - foot, zt - 1.3)
            A = lambda off, z: np.c_[q[:, :2] + nr * off, z]
            b.grid(np.stack([A(0, zf), A(0, H(t) - .25)], 1), "concrete_stained", lod=MID); b.grid(np.stack([A(0, H(t) - .25), A(0, zt - .12)], 1), mat, lod=MID); b.grid(np.stack([A(-th, H(t) - .3), A(-th, zt - .12)], 1), mat, flip=True, lod=MID); m = [0, n - 1]
            b.grid(np.stack([A(0, zf)[m], A(0, zt)[m]], 1), mat, lod=FAR); b.grid(np.stack([A(-th, H(t) - .3)[m], A(-th, zt)[m]], 1), mat, flip=True, lod=FAR); b.grid(np.stack([A(0, zt)[m], A(-th, zt)[m]], 1), mat, tint=140, lod=FAR)
            for u, v, zz in ((.05, -th - .05, 0), ): b.grid(np.stack([A(u, zt), A(v, zt)], 1), mat, flip=False, tint=140, lod=MID); b.grid(np.stack([A(u, zt - .12), A(u, zt)], 1), mat, lod=MID, tint=140); b.grid(np.stack([A(v, zt - .12), A(v, zt)], 1), mat, flip=True, lod=MID, tint=140); b.grid(np.stack([A(u, zt - .12), A(v, zt - .12)], 1), mat, flip=True, lod=FINE)
            m = [0, n - 1]; F, I_ = A(0, zf)[m], A(-th, zt)[m]; G, K = A(0, zt)[m], A(-th, H(t) - .3)[m]; b.collide([*F, *G, *I_, *K], [[0, 1, 3], [0, 3, 2], [2, 3, 5], [2, 5, 4], [4, 5, 7], [4, 7, 6]]); b.shadow([*F, *G, *I_, *K], [[0, 1, 3], [0, 3, 2], [2, 3, 5], [2, 5, 4], [4, 5, 7], [4, 7, 6]])
    wall([(-6.6, -W), (T0 + .2, -W), (T0 + .2, -OUT - .1)]); wall([(T0 + .2, OUT + .1), (T0 + .2, W), (-3.4, W)])
    for t, o in ((-6.6, -W + .15), (T0 + .05, -W + .15), (T0 + .05, W - .15), (-3.4, W - .15)):
        x, y, z = P(t, o)
        with b.at(x, y, z, rot=float(np.degrees(A0 - t / R)) - 90) as p: p.box(-.26, .26, -.26, .26, -.8, 1.30, PAR, skip="TD", bevel=0); p.box(-.31, .31, -.31, .31, 1.30, 1.40, PAR, bevel=0, tint=140)
    for t, k in ((T0 + 1.6, 1), (T1 - .75, -1)):                # breast walls with the seat of the beams and the back wall behind it
        o = np.linspace(-OUT, OUT, 8); z = float(H(t)); gz = np.minimum(np.minimum(g(t + .3 * k, o), g(t + 1.5 * k, o)), z + zb - .3) - .8; q = lambda tt, v: P(np.full(len(o), tt), o, v, False)
        b.grid(np.stack([q(t, gz), q(t, z + zb - .06)], 1), "concrete_stained", flip=k < 0); b.grid(np.stack([q(t, z + zb - .06), q(t - .85 * k, z + zb - .06)], 1), CONC, flip=k < 0, lod=MID); b.grid(np.stack([q(t - .85 * k, z + zb - .06), q(t - .85 * k, z - SLAB)], 1), CONC, flip=k < 0, lod=MID)
        for sd in (-1, 1):
            a, c = sorted((t, t - 1.6 * k)); T = [a, c]; G = np.minimum(g(T, sd * (OUT + .6)), z + zb) - .8; f0 = [P(a, sd * (OUT - .012), G[0], False), P(c, sd * (OUT - .012), G[1], False), P(c, sd * (OUT - .012), z - SLAB - .1, False), P(a, sd * (OUT - .012), z - SLAB - .1, False)]; b.poly(f0 if sd < 0 else f0[::-1], "concrete_stained"); b.collide(f0, [[0, 1, 2], [0, 2, 3]])   # behind it the abutment is hollow
        F = [q(t, gz)[0], q(t, gz)[-1], q(t, z - .3)[-1], q(t, z - .3)[0]]; b.collide(F, [[0, 1, 2], [0, 2, 3]])
    # ------------------------------------------------------------ the road east of the bridge: on its bank through the wood, until the drawn ground covers it
    SL, EN, WING = 157.0, 338.0, T1 + 5.4; UP = WALK; rng = np.random.default_rng(3)                       # end of the approach slab and of the road, wing walls beside the slab
    rows = {0: np.r_[np.linspace(T1 - .12, SL, 4), np.linspace(SL, EN, 43)[1:]], 1: np.r_[T1 - .12, SL, np.linspace(SL, EN, 15)[1:]], 2: np.r_[T1 - .12, SL, np.linspace(SL, EN, 8)[1:]]}
    for l in ALL:
        T = rows[l]; k = int(np.flatnonzero(np.isclose(T, SL))[0]); slab, far, kerb = T[:k + 1], T[k:], np.r_[WING, T[T > WING]]
        put = lambda T, o0, z0, o1, z1, m, **kw: b.grid(np.stack([P(T, o0, z0), P(T, o1, z1)], 1), m, lod=(l,), **kw)
        put(slab, -IN, 0, KERB, 0, ROAD)
        if l == 0: put(far, -IN, 0, -IN + .42, 0, ROAD, tint=136); put(far, -IN + .42, 0, KERB - .42, 0, "asphalt"); put(far, KERB - .42, 0, KERB, 0, ROAD, tint=136)
        else: put(far, -IN, 0, KERB, 0, "asphalt")
        if l < 2: put(T, KERB, UP, KERB + .15, UP, "step_concrete")
        put(T, KERB + (.15 if l < 2 else 0), UP, IN, UP, FOOT)
        if l < 2: put(T, KERB, 0, KERB, UP, "step_concrete"); put(T, -IN, 0, -IN, UP, "step_concrete", flip=True); put(kerb, -IN - .15, UP, -IN, UP, "step_concrete")
        if l == 0: b.grid(np.stack([P([SL - .02, SL + .02], -IN, .006), P([SL - .02, SL + .02], KERB, .006)], 1), "shadow_void", lod=FINE)
        for sd, e in ((-1, IN + .15), (1, IN)):                 # wing wall, verge, slope of the bank; beside the wing wall the bank climbs from the foot of the abutment to the road
            W_ = np.array([T1, T1 + 2.7, WING]) if l == 0 else np.array([T1, WING]); rise = lambda t: np.interp(t, [T1 - .8, WING - .1], [-2.75, UP - .04])
            b.grid(np.stack([P(W_, sd * OUT, rise(W_) - .5), P(W_, sd * OUT, UP)], 1), "concrete_stained", flip=sd > 0, lod=(l,)); b.grid(np.stack([P(W_, sd * OUT, UP), P(W_, sd * IN, UP)], 1), CONC, flip=sd > 0, tint=140, lod=(l,))
            if l < 2: b.poly([P(WING, sd * v, z) for v, z in ((IN, -.3), (OUT, -.3), (OUT, UP), (IN, UP))][::-sd], CONC, tint=140, lod=(l,))
            S = np.r_[[T1 - .8, T1 + .9, T1 + 2.6, T1 + 4.2, WING - .1], T[T > WING + .8]] if l == 0 else np.r_[T1 - .8, WING - .1, T[T > WING + .8]]; n = len(S); r = rise(S)
            v = .75 + (.6 * np.abs(np.sin(S * .31 + sd) * np.sin(S * .117)) if l == 0 else .3); inn = P(S, sd * e, r)
            if l == 0: n_ = lambda a: rng.normal(0, a, n); col = [inn] + [P(S, sd * (e + v + d + n_(s_)), r - z_ + n_(s_ / 4)) for d, z_, s_ in ((-.1, .03, .02), (.55, .20, .06), (1.7, .84, .12), (3.2, 1.72, .15), (5.0, 2.55, .15))]
            else: col = [inn, P(S, sd * (e + v + 4.6), r - .10 - 4.6 / 1.75)]
            b.grid(np.stack(col, 1), "mulch_pine", flip=sd < 0, lod=(l,))
    for t0, t1 in zip(*(lambda c: (c[:-1], c[1:]))([T1 - .15, SL, 170, 182, 194, 212, 236, 260, 296, EN])):
        for o0, o1, z in ((-IN, KERB, -.012), (KERB, IN, UP - .012)): q = P([t0, t1], o0, z), P([t0, t1], o1, z); b.collide([q[0][0], q[0][1], q[1][1], q[1][0]], [[0, 1, 2], [0, 2, 3]])
    for sd in (-1, 1):                                          # one may step off the road on to the bank
        S = np.array([T1 - .8, WING - .1, 170, 182, 200]); r = np.interp(S, [T1 - .8, WING - .1], [-2.75, UP - .04]) - .02; A, C = P(S, sd * IN, r), P(S, sd * (IN + 5.6), r - 2.6)
        for i in range(4): b.collide([A[i], A[i + 1], C[i + 1], C[i]], [[0, 1, 2], [0, 2, 3]])

    # ------------------------------------------------------------ shadow of the deck
    for t0, t1 in zip(grid[2][:-1], grid[2][1:]):
        A = [P(t, o, z) for t in (t0, t1) for o, z in ((-OUT, -SLAB - BEAM), (OUT, -SLAB - BEAM), (OUT, PH), (-OUT, PH))]; b.shadow(A, [[0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [3, 0, 4], [3, 4, 7]]); b.shadow([P(t, o, -.1) for t in (t0, t1) for o in (-OUT, OUT)], [[0, 2, 3], [0, 3, 1]])
    b.note("Starvine Way Bridge: beams, piers and the east abutment are a guess; there is no photograph from below. Bend, heights, parapets and the west abutment are measured")
    b.foot_ok(7, "a bridge: its slab hangs free"); b.foot_ok(12, "a bridge has no door")
    return b


if __name__ == "__main__": build().save(budget=(8000, 2000, 600), check="--check" in sys.argv)
