"""Clifton Road over the CSX railway beside the depot. Way 40547249. x along the road to the north-north-west, y to the left (west).

MEASURED in the lidar of 2018: road height along the bridge, kerbs at y = -7.35 and 7.85, walks 0.33 m above the road, outer kerbs 0.10 higher, tops of the railings 1.20 above the road
at y = -8.85 and 10.05, track bed and banks. The bridge is straight; the curve on aerial photographs comes from their correction for the ground 7.6 m below.
FROM THE PUBLIC BRIDGE INVENTORY (structure 089-0017-0): built 1962, steel beams, 3 spans, longest 14.3 m, 30.2 m in all, 19.0 m wide, 5 lanes.
SEEN on the aerials of 2021 to 2025: light concrete deck with two mended places and yellow lines nearly worn away, joints parallel to the track (11 degrees askew), pale walks with a narrow kerb and a thin railing.
GUESSED: number and depth of the beams, the shape of the piers and of the railing (common Georgia practice of about 1960)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _bridges import *

K, T0, T1 = .20, -.2, 30.2                                    # a line across the bridge runs along x = t + K y; joints at both ends
BENT = (7.8, 22.1)                                             # the two piers
E0, E1, EK, WK, W1, W0 = -9.0, -8.7, -7.35, 7.85, 9.9, 10.2    # outer edge, outer kerb, street kerb, east (-) and west (+)
S_, Z_ = [-8, -6, -4, -2, 0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 38], [12.09, 12.11, 12.13, 12.16, 12.20, 12.28, 12.35, 12.41, 12.47, 12.53, 12.57, 12.61, 12.65, 12.695, 12.74, 12.78, 12.81, 12.813, 12.818, 12.822, 12.83, 12.86, 12.90]
UP = lambda s: np.interp(s, [-1.5, 0, 5, 9, 24, 29, 32], [.13, .17, .28, .33, .33, .26, .17])   # walk above road
LIFT = lambda t: np.clip((np.asarray(t, float) - .35) / .5, 0, 1)   # outer kerb: at the south end it begins behind the joint, because the sidewalk comes round the corner there
R0 = 1.0                                                       # first post of the railing at the south end, so that the way round the corner stays free
SLAB, BEAM = .22, .70                                          # deck slab, steel beams
ROAD, WALK, KERB, CONC, STEEL = "road_concrete", "walk_concrete", "step_concrete", "concrete_cast", "paint_grey"


def build():
    D = Bridge(40547249, "clifton-bridge", "Clifton Road Bridge", a=7, b=36); b = D.b
    zr = lambda s, o: np.interp(s, S_, Z_) - .004 * np.asarray(o, float)                        # the road, falling a little to the west
    def P(t, o, dz=0.0, up=0.0): s = np.asarray(t, float) + K * np.asarray(o, float); return np.stack(np.broadcast_arrays(s, o, zr(s, o) + dz + up * UP(s)), -1).astype(float)
    g = lambda t, o: np.asarray(b.ground(np.asarray(t, float) + K * np.asarray(o, float), np.asarray(o, float)))

    # ------------------------------------------------------------ paving: rows across the bridge, from 2.5 m before the first joint to 2.6 m behind the last: the drawn asphalt begins only there, askew, with a wedge of grass before it
    J = (T0, *BENT, T1); cut = [v for j in J for v in (j - .03, j + .03)]
    MEND = [(x - K * y - w / 2, x - K * y + w / 2, o0, o1) for x, y, w, o0, o1 in ((12.25, -5.85, 3.0, -6.65, -4.95), (21.65, 5.95, 3.0, 5.15, 6.75))]; DASH = (3.0, 12.0, 24.5)      # two mended places (from and to along the road, across it), dashes of the northbound lane line: aerials of 2024 and 2025
    ST = {0: sorted([-.9, -.55, .1, .35, .6, .85, 1.25, 1.7, 3, 5.4, 10.5, 13, 15, 17, 19.5, 24.5, 27, 28.5, 29, 29.3, 29.55, 29.8, 30, 30.4, 30.62, 30.9, *cut]), 1: sorted([-.9, .4, 1.2, 3, 15, 27, 29, 29.7, 30.5, 30.9, *cut]), 2: [-.9, T0, 1, 15, 29.2, T1, 30.9]}
    TA, TE = -2.75, 32.9; MORE = {0: [v for t0, t1, *_ in MEND for v in (t0, t0 + .14, t1 - .14, t1)] + [v for u in DASH for v in (u, u + 3)], 1: [v for m in MEND for v in m[:2]], 2: []}
    ROADS = {l: sorted({*a, *ST[l], *MORE[l], *c}) for l, a, c in ((0, [TA, -2.3, -1.85, -1.4], [31.35, 31.85, 32.4, TE]), (1, [TA, -1.8], [31.9, TE]), (2, [TA], [TE]))}
    Y, V, R, D_ = ("aggregate_tan", 235), ("paint_white", 90), ("step_concrete", 24), (ROAD, 175)          # the aerial of 2025: clean pale deck 167 162 160, its yellow lines worn to 190 178 168; dirt along both kerbs
    TAIL = {0: [31.2, 31.9, 32.4], 1: [32.4], 2: [32.4]}       # the walks go on over the corner of the bank behind the north joint, where the ground dips
    WALKS = {l: [v for v in ST[l] if v < 30.9] + TAIL[l] for l in ALL}
    lanes = [(EK, -.185, *R, 0, 0), (-.185, -.075, *Y, 0, 0), (-.075, .075, *R, 0, 0), (.075, .185, *Y, 0, 0), (.185, 3.945, *R, 0, 0), (3.945, 4.055, *V, 0, 0), (4.055, 5.15, *R, 0, 0), (5.15, 6.75, *R, 0, 0), (6.75, WK - .4, *R, 0, 0), (WK - .4, WK, *D_, 0, 0)]
    edge0 = [(E0, E1, KERB, 128, .10, 1), (E1, EK - .15, WALK, 235, 0, 1), (EK - .15, EK, KERB, 140, 0, 1)]; edge1 = [(WK, WK + .15, KERB, 140, 0, 1), (WK + .15, W1, WALK, 255, 0, 1), (W1, W0, KERB, 128, .10, 1)]
    GUT = -6.65; lanes = [(EK, EK + .4, *D_, 0, 0), (EK + .4, GUT, *R, 0, 0), (GUT, -4.95, *R, 0, 0), (-4.95, -.185, *R, 0, 0), *lanes[1:]]; near_lanes = []
    for o0, o1, *q in lanes:                                    # near by the seams round the mended places and the dashes have strips of their own: nothing lies on top of the deck
        c = sorted([o0, o1] + [v for m in MEND if (o0, o1) == m[2:] for v in (o0 + .14, o1 - .14)] + [v for v in (-3.805, -3.695) if o0 < v < o1]); near_lanes += [(u, v, *q) for u, v in zip(c, c[1:])]
    bands = [*edge0, (EK, GUT, *R, 0, 0), (GUT, WK, *R, 0, 0), *edge1]; ROW = {0: near_lanes, 1: lanes, 2: bands[3:5]}      # the gutter apart: at the north end the drawn ground rises 11 cm along the kerb
    def skin(l, t, o, mat, tint):
        """What the road shows at a place: the lane's own surface, a mended place, its dark seam, or a dash."""
        for t0, t1, o0, o1 in MEND if l < 2 else ():
            if t0 < t < t1 and o0 < o < o1: return ("asphalt", 60) if l == 0 and min(t - t0, t1 - t, o - o0, o1 - o) < .14 else (ROAD, 200)
        return ("paint_white", 90) if l == 0 and -3.805 < o < -3.695 and any(u < t < u + 3 for u in DASH) else (mat, tint)
    def height(l):
        """The road near both ends: rows (their t) with (o, z) of the points, evenly above the drawn ground, at the outermost row flush with it."""
        c = np.unique(np.round(np.concatenate([np.linspace(o0, o1, (max(1, int(round(o1 - o0))) if l == 0 else 1) + 1) for o0, o1, *_ in ROW[l]] + [[EK + .35] if l == 0 else [], [8.35, 8.85, 9.35] if l == 0 else [9.35]]), 6)); r = {}
        for t in ([v for v in ROADS[l] if v <= T0 + 1.6], [v for v in ROADS[l] if v >= T1 - 1.6]):
            t = np.array(t); G = np.stack([P(t, np.full(len(t), o)) for o in c], 1); rim = np.isin(t, (TA, TE)); z = np.where(rim[:, None], b.high(G[..., 0], G[..., 1], .06) + .004, np.maximum(G[..., 2], b.high(G[..., 0], G[..., 1]) + .012)); w = np.linspace(0, 1, 7); u, v = [a.ravel() for a in np.meshgrid(w, w, indexing="ij")]; B = np.stack([1 - np.maximum(u, v), np.maximum(v - u, 0), np.maximum(u - v, 0), np.minimum(u, v)])
            Q = np.einsum("kq,kijx->ijqx", B, np.stack([G[:-1, :-1], G[:-1, 1:], G[1:, :-1], G[1:, 1:]])[..., :2]); g = np.asarray(b.ground(Q[..., 0], Q[..., 1])); e = np.where(rim[:-1][:, None, None], 1 - u, 0) + np.where(rim[1:][:, None, None], u, 0); g = g + .009 - .008 * np.broadcast_to(e, g.shape)
            for _ in range(40):
                d = g - np.einsum("kq,kij->ijq", B, np.stack([z[:-1, :-1], z[:-1, 1:], z[1:, :-1], z[1:, 1:]])); m = np.maximum(d.max(2), 0)
                if m.max() < 5e-4: break
                a = np.zeros_like(z); [np.maximum.at(a, (slice(i, i + m.shape[0]), slice(j, j + m.shape[1])), m) for i in (0, 1) for j in (0, 1)]; z = z + a * np.where(rim[:, None], .35, .8)
            r.update({float(a): (c, q) for a, q in zip(t, z)})
        return r
    NEAR = {l: height(l) for l in ALL}; near = NEAR[0]
    def sheet(t, o0, o1, dz, up, n):
        t = np.asarray(t, float); G = np.stack([P(t, np.full(len(t), o), dz * LIFT(t) if dz > .05 else dz, up) for o in np.linspace(o0, o1, n + 1)], 1)
        for i in range(len(t)):                                # near the joints and beyond them the paving stays above the ground, the last row dives into it
            if not up and t[i] in near: c, z = near[t[i]]; G[i, :, 2] = np.interp(np.linspace(o0, o1, n + 1), c, z) + dz
            elif not T0 + 1.6 < t[i] < T1 - 1.6: gg = np.asarray(b.ground(G[i, :, 0], G[i, :, 1])); G[i, :, 2] = gg - .04 if up and t[i] in (-.9, 32.4) else np.maximum(G[i, :, 2], b.high(G[i, :, 0], G[i, :, 1]) + .014)
        return G
    for l in ALL:
        near = NEAR[l]
        for o0, o1, mat, tint, dz, up in ([*edge0, *ROW[l], *edge1] if l < 2 else bands):
            t = WALKS[l] if up else ROADS[l]; k = [i for i in range(len(t) - 1) if l < 2 and t[i] in cut[::2]]; runs = [q for a, c in zip([0] + [i + 1 for i in k], k + [len(t) - 1]) for q in ([(a, c, 0)] if c > a else [])] + [(i, i + 1, 1) for i in k]
            for a, c, joint in runs:
                G = sheet(t[a:c + 1], o0, o1, dz, up, max(1, int(round(o1 - o0))) if l == 0 else 1)
                S = [("asphalt", 60)] * (c - a) if joint else [skin(l, (t[i] + t[i + 1]) / 2, (o0 + o1) / 2, mat, tint) for i in range(a, c)]; e = [0] + [i for i in range(1, c - a) if S[i] != S[i - 1]] + [c - a]
                for i, j in zip(e, e[1:]): b.grid(G[i:j + 1], S[i][0], tint=S[i][1], lod=(l,))
        for o, (d0, u0), (d1, u1), left in ((E1, (0, 1), (.10, 1), 1), (EK, (0, 0), (0, 1), 1), (WK, (0, 0), (0, 1), 0), (W1, (0, 1), (.10, 1), 0)):   # faces of the kerbs
            if l == 2 and o in (E1, W1): continue
            t = WALKS[l] if o in (E1, W1) else [v for v in ROADS[l] if ST[l][0] <= v <= ST[l][-1]]; b.grid(np.stack([sheet(t, o, o + 1e-3, d0, u0, 1)[:, 0], sheet(t, o, o + 1e-3, d1, u1, 1)[:, 0]], 1)[1:-1], KERB, flip=bool(left), tint=126, lod=(l,))
        if l == 2: continue
        for o, left in ((EK, 1), (WK, 0)):                       # the street side of the walks where they go on behind the north joint
            t = np.array([v for v in WALKS[l] if v > 30.3] if l == 0 else [T1 + .03, 31.2, 32.4]); e = sheet(t, o, o + 1e-3, 0, 1, 1)[:, 0]; e[-1, 2] = float(b.ground(e[-1, 0], e[-1, 1])) + .01; f = e.copy(); f[:, 2] = np.minimum(np.asarray(b.ground(e[:, 0], e[:, 1] + (.1 if left else -.1))) - .05, e[:, 2] - .02); b.grid(np.stack([f, e], 1), KERB, flip=bool(left), tint=126, lod=(l,))
        for o, left in ((E0, 0), (W0, 1)):                       # the outer edges of the walks before the first and behind the last joint go down into the bank
            for t in ([v for v in WALKS[l] if v < T0], [v for v in WALKS[l] if v > T1]):
                e = sheet(t, o, o + 1e-3, .10, 1, 1)[:, 0]; gr = np.min([b.ground(e[:, 0] + u, e[:, 1] + w) for u in (-.15, 0, .15) for w in (-.15, 0, .15)], 0); f = np.c_[e[:, :2], np.minimum(e[:, 2] - .02, gr - .25)]; b.grid(np.stack([f, e], 1), CONC, flip=bool(left), tint=116, lod=(l,))
    for l in ALL:
        near = NEAR[l]
        for t, flip in ((TA, False), (TE, True)): e = np.concatenate([sheet([t], o0, o1, 0, 0, max(1, int(round(o1 - o0))))[0][(1 if i else 0):] for i, (o0, o1, *_) in enumerate(ROW[l])]); b.grid(np.stack([e - [0, 0, .12], e], 1), ROAD, flip=not flip, lod=(l,))     # its end face
        q = sheet([v for v in ROADS[l] if v < (-.5 if l == 0 else -.8)], WK, 9.35, 0, 0, 3 if l == 0 else 1); b.grid(q, R[0], tint=R[1], lod=(l,)); b.grid(np.stack([q[:, -1] - [0, 0, .12], q[:, -1]], 1), ROAD, flip=True, lod=(l,)); b.grid(np.stack([q[0] - [0, 0, .12], q[0]], 1), ROAD, lod=(l,))        # and before the end of the west walk
    for (o0, o1, mat, tint, dz, up) in bands:                  # floor to walk on
        if o1 - o0 < .5 or not up: continue
        t = np.array([-.9, -.2, 4, 9, 15, 21, 27, 30.2, 32.4]); a, c = (E0, EK) if o0 == E1 else (WK, W0) if o1 == W1 else (o0, o1); G = np.stack([P(t, a, -.012, up), P(t, c, -.012, up)], 1)
        for i in range(len(t) - 1): b.collide([G[i, 0], G[i + 1, 0], G[i + 1, 1], G[i, 1]], [[0, 1, 2], [0, 2, 3]])
    near = NEAR[0]; c = np.array([EK, GUT, 0, WK]); rows = [TA, -1.85, -.9, -.55, 4, 9, 15, 21, 27, 30.62, 31.35, 31.85, TE]; F = [np.c_[P(np.full(4, t), c)[:, :2], np.interp(c, *near[t]) if t in near else P(np.full(4, t), c)[:, 2]] - [0, 0, .014] for t in rows]
    F = np.array(F); e = np.array([WK, 9.35]); K_ = np.array([np.c_[P(np.full(2, t), e)[:, :2], np.interp(e, *near[t])] - [0, 0, .014] for t in rows[:3]])
    for A in (F, K_): n, m = A.shape[:2]; i = np.arange(n * m).reshape(n, m); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); b.collide(A.reshape(-1, 3), np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))

    # ------------------------------------------------------------ slab: edges, ceiling, beams
    for l in ALL:
        u = np.array([[T0, .35, .85, 3, BENT[0], 13, 18, BENT[1], 27, T1], [T0, 3, BENT[0], 13, 18, BENT[1], 27, T1], [T0, 13, T1]][l]); up = .10 * LIFT(u)
        b.grid(np.stack([P(u, E0, -SLAB), P(u, E0, -.02), P(u, E0, up, 1)], 1), CONC, lod=(l,), tint=116); b.grid(np.stack([P(u, W0, -SLAB), P(u, W0, -.02), P(u, W0, up, 1)], 1), CONC, flip=True, lod=(l,), tint=116)
        b.grid(np.stack([P(u, E0, -SLAB), P(u, W0, -SLAB)], 1), "concrete_smooth", flip=True, lod=(l,), tint=70)
    B = np.linspace(E0 + .85, W0 - .85, 10); fl, w = .13, .012
    for i, o in enumerate(B):
        out = i in (0, 9); u = np.array([T0 + .15, BENT[0], 15, BENT[1], T1 - .15])
        top = P(u, o, -SLAB); H = BEAM
        sec = [(-fl, -H), (fl, -H), (fl, -H + .03), (w, -H + .03), (w, -.03), (fl, -.03), (fl, 0), (-fl, 0), (-fl, -.03), (-w, -.03), (-w, -H + .03), (-fl, -H + .03)]
        for a, c in zip([(0, 1), (2, 3), (3, 4), (4, 5), (8, 9), (9, 10), (10, 11), (1, 2), (11, 0)], range(9)):    # the top of the beam is hidden
            p, q = sec[a[0]], sec[a[1]]; b.grid(np.stack([top + [0, p[0], p[1]], top + [0, q[0], q[1]]], 1), STEEL, tint=96, lod=FINE)
        for y, f in ((-.10, False), (.10, True)): b.grid(np.stack([top[[0, 1, 3, 4]] + [0, y, -H], top[[0, 1, 3, 4]] + [0, y, 0]], 1), STEEL, tint=88, flip=f, lod=(1,))
        b.grid(np.stack([top[[0, 1, 3, 4]] + [0, -.10, -H], top[[0, 1, 3, 4]] + [0, .10, -H]], 1), STEEL, tint=88, flip=True, lod=(1,))
        if out: b.grid(np.stack([top[[0, 4]] + [0, -.1 if i == 0 else .1, -H], top[[0, 4]] + [0, -.1 if i == 0 else .1, 0]], 1), STEEL, tint=88, flip=i > 0, lod=(2,))
    for tt in (T0 + .45, 4.0, *BENT, 12.6, 17.4, 26.0, T1 - .45):                               # channels between the beams
        for o0, o1 in zip(B[:-1], B[1:]):
            m = (o0 + o1) / 2; p = P(tt, m); b.box(p[0] - .03, p[0] + .03, o0 + .012, o1 - .012, p[2] - SLAB - .60, p[2] - SLAB - .18, STEEL, skip="FB", bevel=0, tint=84, lod=FINE)

    # ------------------------------------------------------------ piers: five round columns under a beam, parallel to the track
    rot = -np.degrees(np.arctan(K)); mid = (B[0] + B[-1]) / 2; half = (B[-1] - B[0]) / 2 / np.cos(np.arctan(K)) + .55
    for tb in BENT:
        c = P(tb, mid); zt = min(P(tb, E0)[2], P(tb, W0)[2]) - SLAB - BEAM - .05
        with b.at(c[0], c[1], 0, rot=rot + 90) as p:
            p.solid(prism_y([(-half, zt), (-half, zt - .55), (-half + .9, zt - .95), (half - .9, zt - .95), (half, zt - .55), (half, zt)], -.48, .48), CONC, crease=20); p.collide_box(-half, half, -.48, .48, zt - .95, zt)
            for x in np.linspace(-half + 1.1, half - 1.1, 5):
                q = p.at(x, 0, 0)
                with q as v:
                    gx = float(b.ground(c[0] - x * np.sin(np.radians(rot + 90)) * 0 + x * np.cos(np.radians(rot + 90)), c[1] + x * np.sin(np.radians(rot + 90)))); z0 = min(gx, 6.5) - .8
                    for l, n in ((0, 16), (1, 8), (2, 4)): r = polygon(.41 if l < 2 else .36, n); v.solid(_open(r, z0, zt - .93), "concrete_smooth", crease=50, lod=(l,), tint=96)
                    v.collide(*_open(polygon(.42, 6), z0, zt - .9)); v.shadow_box(-.36, .36, -.36, .36, z0 - 1.5, zt - .5)
                    v.solid(_open(polygon(.62, 12), z0, gx + .10, cap=True), "concrete_smooth", crease=50, lod=FINE, tint=96)

    # ------------------------------------------------------------ abutments: breast wall under the beam ends, wing walls along the road
    zc = lambda tt: float(np.interp(tt, S_, Z_))
    for tt, k in ((T0, 1), (T1, -1)):
        o = np.linspace(E0 + .02, W0 - .02, 11); zb = zc(tt) - SLAB - BEAM - .03; f = tt + .62 * k; low = np.array([min(float(g(f + .4 * k, v)), float(g(f + 1.2 * k, v)), zb - .4) for v in o]) - .7
        s = np.sign(k); F = lambda t_, z_: np.stack([t_ + K * o, o, z_ if np.ndim(z_) else np.full(len(o), z_)], -1)
        G = np.stack([F(f, low), F(f, zb)], 1); b.grid(G, "concrete_stained", flip=k < 0, lod=ALL)                  # breast wall: its front looks along the bridge
        w = tt + (.12 if k > 0 else .38) * k; b.grid(np.stack([F(f, zb), F(w, zb)], 1), CONC, flip=k < 0, lod=MID); b.grid(np.stack([F(w, zb), F(w, zc(tt) - SLAB)], 1), CONC, flip=k < 0, lod=MID)     # seat and back wall; in the north in front of the step of the drawn ground
        lo = float(low.min()); b.collide([F(f, low)[0], F(f, low)[-1], F(f, zb)[-1], F(f, zb)[0]], [[0, 1, 2], [0, 2, 3]])
        for o0, o1, out in ((E0, E0 + .30, E0), (W0 - .30, W0, W0)):                            # wing walls: 4.2 m back from the joint (south: under the paving), 0.7 m into the bank
            a, e = sorted((f - .02 * k, tt - (.6 if k > 0 else 4.2) * k)); u = np.linspace(a, e, 7); sg = np.sign(out); oo = out + sg * .5
            zt = np.array([zc(v + K * out) + (UP(v + K * out) + .10) for v in u]); zt = zt if k < 0 else np.minimum(zt - .13, g(u, np.full(7, out)) - .03); gl = np.array([min(float(g(v, out + sg * q)) for q in (.1, .5, 1.1)) for v in u]); zz = np.minimum(gl, zt - .5) - .7
            ring = [*zip(u + K * out, zz), *zip(u[::-1] + K * out, zt[::-1])]; b.solid(prism_y(ring, o0 + .015, o1 - .015), "concrete_stained", crease=20)
            if k < 0: q = u[[0, -1]] + K * out; b.collide([(q[0], out, zz.min()), (q[1], out, zz.min()), (q[1], out, zt[-1]), (q[0], out, zt[0])], [[0, 1, 2], [0, 2, 3]])          # behind it the abutment is hollow

    # ------------------------------------------------------------ railing: aluminium posts and two tubes on the outer kerb, 1.20 m above the road
    for o in (E0 + .15, W0 - .15):
        u = np.linspace(R0, T1 + 3.9, 15); base = P(u, o, .10, 1); top = P(u, o, 0)[:, 2] + 1.22
        for i in range(len(u)):
            x, y, z = base[i]; b.box(x - .05, x + .05, y - .04, y + .04, z, top[i], "aluminium", skip="D", bevel=0, lod=FINE); b.box(x - .11, x + .11, y - .08, y + .08, z, z + .03, "aluminium", skip="D", bevel=0, lod=FINE)
        for dz, r in ((0, .045), (-.36, .035)): L = np.c_[base[:, :2], top + dz]; b.pipe(L, r, "aluminium", n=(6, 4, 0), lod=MID)
        b.pipe(np.c_[base[[0, -1], :2], top[[0, -1]] - .12], .10, "aluminium", n=(0, 0, 4), lod=FAR)
        for i in range(0, len(u) - 1, 3): j = min(i + 3, len(u) - 1); b.collide([base[i] - [0, 0, .4], base[j] - [0, 0, .4], [*base[j][:2], top[j]], [*base[i][:2], top[i]]], [[0, 1, 2], [0, 2, 3]])

    # ------------------------------------------------------------ shadow
    for a, e in ((T0, 10), (10, 20), (20, T1)):
        for o0, o1 in ((E0, .6), (.6, W0)): c = [P(a, o0), P(e, o0), P(e, o1), P(a, o1)]; zt = min(q[2] for q in c) - .06; b.shadow(*prism([(q[0], q[1]) for q in c], zt - .5, zt))
    for tt, k in ((T0, 1), (T1, -1)): c = [P(tt - 3.0 * k, E0), P(tt + .55 * k, E0), P(tt + .55 * k, W0), P(tt - 3.0 * k, W0)]; zt = min(q[2] for q in c) - .5; c = c if k > 0 else c[::-1]; b.shadow(*prism([(q[0], q[1]) for q in c], zt - 6.5, zt))

    b.note("Clifton Road Bridge: beams, piers and railing after common Georgia practice of about 1960; only span lengths, widths, heights and the year are known (bridge inventory, lidar)")
    b.foot_ok(7, "a bridge: its slab hangs free"); b.foot_ok(12, "a bridge has no door")
    return b


def prism(ring, z0, z1):
    from kit.mesh import prism_mesh
    from shapely.geometry import Polygon
    from shapely.geometry.polygon import orient
    return prism_mesh(np.array(orient(Polygon(ring)).exterior.coords[:-1]), z0, z1)


def _open(ring, z0, z1, cap=False):
    """Side of a column, with a lid if asked for."""
    r = np.asarray(ring, float); n = len(r); i = np.arange(n); j = (i + 1) % n; P = np.vstack([np.c_[r, np.full(n, z0)], np.c_[r, np.full(n, z1)]]); I = np.vstack([np.c_[i, j, j + n], np.c_[i, j + n, i + n]])
    return P, np.vstack([I, np.c_[np.full(n - 2, n), np.arange(n + 1, 2 * n - 1), np.arange(n + 2, 2 * n)]]) if cap else I


if __name__ == "__main__": build().save(budget=(8000, 2500, 600), check="--check" in sys.argv)
