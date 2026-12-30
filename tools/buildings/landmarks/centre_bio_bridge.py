"""Bio Bridge: concrete footbridge from Eagle Hall over Eagle Row and the CSX railway to the Whitehead building. Way 40503669. x along the bridge to the north, y to the left (west), axis from (165.65, 431).

MEASURED in the lidar of 2018: deck height (straight between the piers), parapets (tops 1.02 above the deck, middle 2.2 m beside the axis), the five pairs of round posts beside the deck and with
them the piers, tops of the corbels 0.9 below the deck, where the solid parapets begin and end (3.07 m from the piers), the banks.
SEEN on photographs 007, 008 of the depot set (2008 and 2012, from the south-west): beige panels in two rows with a gently peaked middle panel, pink haunches at the piers, corbels with round
posts and lattice lanterns, black railing, flared round columns, light girders below the panels.
GUESSED: number of girders, the abutments, the span nearest to Eagle Hall (only its railing is certain)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _bridges import *

PIER = (20.0, 44.6, 63.1, 86.9, 105.7); END = 116.0           # distances from the south abutment
SZ, ZZ = [-6, 0, 44.6, 63.1, 86.9, 105.7, 116.0, 119.5, 124, 134], [9.92, 10.18, 12.40, 12.80, 13.22, 12.87, 12.29, 12.10, 11.86, 11.30]
W, IN, OUT = 1.97, 2.03, 2.42                                  # half width between the railings; inner and outer face of the panels
GAP = 3.07                                                     # half length of a pink haunch
SLAB, DEPTH, BOT = .20, 1.40, -.95                             # slab, underside of the girders, lower edge of the panels
BEIGE, PINK, POST, COL, IRON, DECK = "stucco_tan", "concrete_mauve", "stucco_cream", "cast_stone", "paint_black", "walk_concrete"


def build():
    b = Building("bio-bridge", "Bio Bridge", osm=(), origin=(165.65, 431.0), angle=90.67); b.services = None; stand(b)
    h = lambda s: np.interp(s, SZ, ZZ); g = lambda s, o: np.asarray(b.ground(np.asarray(s, float), np.asarray(o, float)))
    P = lambda s, o, dz=0.0: np.stack(np.broadcast_arrays(np.asarray(s, float), np.asarray(o, float), h(s) + dz), -1).astype(float)
    nodes = lambda s0, s1: np.unique(np.r_[s0, [v for v in SZ if s0 + .05 < v < s1 - .05], s1])
    slope = lambda s: float(h(s + .5) - h(s - .5))

    # ------------------------------------------------------------ deck: from half a metre before the south abutment to a foot behind the north one, where the brick ramp of the passage begins (tools/buildings/landmarks/centre_south_walk.py)
    S = np.unique(np.r_[-.6, -.3, nodes(0, END), 111, END + .15, END + .3]); G = np.stack([P(S, o) for o in (-W - .07, 0, W + .07)], 1)
    for i, s in enumerate(S):
        if s < .1 or s > END + .1: gg = g(G[i, :, 0], G[i, :, 1]); G[i, :, 2] = gg - .04 if i in (0, len(S) - 1) else np.maximum(G[i, :, 2], gg + .012)
    b.grid(G, DECK, lod=(0, 1)); b.grid(G[[0, 1, 2, *range(3, len(S))]][:, [0, 2]], DECK, lod=FAR)
    for i in range(len(S) - 1): q = G[i:i + 2, [0, 2]] - [0, 0, .012]; b.collide([q[0, 0], q[1, 0], q[1, 1], q[0, 1]], [[0, 1, 2], [0, 2, 3]])
    u = nodes(0, END); b.grid(np.stack([P(u, -OUT + .1, -SLAB), P(u, OUT - .1, -SLAB)], 1), "concrete_smooth", flip=True, tint=70)

    # ------------------------------------------------------------ panels between the piers: a core and two rows of plates in front of it, the middle one with a soft peak
    def fascia(s0, s1, side, peak=True):
        L = s1 - s0; n = max(1, int(round((L - 3.54) / 2.4 / 2))) * 2 + 1 if peak else max(1, int(round(L / 2.45))); m = 3.54 if peak else 0; p = (L - m) / (n - 1) if peak else L / n
        e = np.r_[s0, s0 + np.cumsum([m if peak and k == n // 2 else p for k in range(n)])]; mid = n // 2 if peak else -1; pk = [(0, 0), (.25, 0), (.62, .035), (1.05, .12), (1.45, .21), (1.77, .24), (2.09, .21), (2.49, .12), (2.92, .035), (3.29, 0), (3.54, 0)]
        y = lambda v: side * v; T, B = 1.02, BOT
        for l in ALL:
            if l == 2: b.solid(prism_y([(s0, float(h(s0)) + B), (s1, float(h(s1)) + B), (s1, float(h(s1)) + T), (s0, float(h(s0)) + T)], *sorted((y(IN), y(OUT)))), BEIGE, lod=(2,), tint=190); continue
            top = [(s0, T)] + ([(e[mid] + a, T + dz) for a, dz in (pk if l == 0 else pk[1::4] if l == 1 else [])] if peak else []) + [(s1, T)]
            r = [(s0, B), (s1, B)] + top[::-1]; ring = [(s, float(h(s)) + z) for s, z in r]; c = OUT - (.03 if l == 0 else 0)
            b.solid(prism_y([(s0, float(h(s0)) + .0), (s1, float(h(s1)) + .0)] + ring[2:], *sorted((y(IN), y(c)))), BEIGE, crease=24, lod=(l,), tint=130 if l == 0 else 190)                       # above the deck
            b.solid(prism_y([ring[0], ring[1], (s1, float(h(s1)) - .0), (s0, float(h(s0)) - .0)], *sorted((y(OUT - .16), y(c)))), BEIGE, crease=24, lod=(l,), tint=130 if l == 0 else 190)       # below it
        for k in range(n):                                     # plates, 2.5 cm apart
            a, c = e[k] + .0125, e[k + 1] - .0125; H = lambda s, z: (s, float(h(s)) + z)
            up = [H(a, .06), H(c, .06), H(c, T - .005)] + ([H(e[mid] + q, T + dz - .005) for q, dz in pk[-2:0:-1]] if k == mid else []) + [H(a, T - .005)]
            for r, rim in (([H(a, B), H(c, B), H(c, .035), H(a, .035)], 0), (up, len(up) - 3)): b.solid(_plate(r, y(OUT - .035), y(OUT), rim), BEIGE, crease=24, lod=FINE, tint=190)
        b.collide_box(s0, s1, *sorted((y(IN - .03), y(OUT))), min(h(s0), h(s1)) + BOT, max(h(s0), h(s1)) + 1.1)
    for s0, s1, pk in ((PIER[0] + GAP, PIER[1] - GAP, True), (PIER[1] + GAP, PIER[2] - GAP, True), (PIER[2] + GAP, PIER[3] - GAP, True), (PIER[3] + GAP, PIER[4] - GAP, True), (PIER[4] + GAP, END + .3, False)):
        for side in (-1, 1): fascia(s0, s1, side, pk)
    for side in (-1, 1):                                       # edge of the first span and of the haunches
        b.grid(np.stack([P([.0, PIER[0] - GAP], side * (OUT - .1), -.45), P([.0, PIER[0] - GAP], side * (OUT - .1), 0)], 1), "concrete_smooth", flip=side > 0); b.grid(np.stack([P([.0, PIER[0] - GAP], side * (W + .03), 0), P([.0, PIER[0] - GAP], side * (OUT - .1), 0)], 1), DECK, flip=side < 0)

    # ------------------------------------------------------------ girders with a wide lower flange
    sec = [(-.33, -DEPTH), (.33, -DEPTH), (.33, -DEPTH + .16), (.10, -DEPTH + .36), (.10, -SLAB - .24), (.40, -SLAB - .10), (.40, -SLAB)]; sec = sec + [(-a, z) for a, z in sec[::-1][:-1]]
    ends = [.45, *PIER, END - .45]
    for o in (-1.62, 0, 1.62):
        for s0, s1 in zip(ends[:-1], ends[1:]):
            a, c = s0 + (.06 if s0 > 1 else 0), s1 - .06; b.solid(_hang([(o + q, z) for q, z in sec], a, c, h), "concrete_smooth", crease=20, lod=FINE, tint=132)
            b.solid(_hang([(o - .3, -DEPTH), (o + .3, -DEPTH), (o + .15, -SLAB), (o - .15, -SLAB)], a, c, h), "concrete_smooth", crease=20, lod=(1,), tint=110)
    for s0, s1 in zip(ends[:-1], ends[1:]): b.solid(_hang([(-1.95, -DEPTH), (1.95, -DEPTH), (1.95, -SLAB), (-1.95, -SLAB)], s0, s1, h), "concrete_smooth", crease=20, lod=(2,), tint=100)

    # ------------------------------------------------------------ piers
    lantern = _lantern()
    for i, s in enumerate(PIER):
        z = float(h(s)); k = slope(s); zz = lambda x: float(h(s + x)) - z
        with b.at(s, 0, z) as p:
            for side in (-1, 1):
                y0, y1 = sorted((side * (W + .06), side * OUT)); yb = sorted((side * (OUT - .5), side * 3.36))
                for sg in (-1, 1):                             # haunch: deck level above, slanting below, both sides of the corbel
                    r = [(sg * .85, -1.55), (sg * .85, zz(sg * .85)), (sg * GAP, zz(sg * GAP)), (sg * GAP, zz(sg * GAP) - .93), (sg * 2.9, zz(sg * 2.9) - .95)]
                    p.solid(prism_y(r, y0, y1), PINK, crease=20, lod=FINE)
                p.box(-.86, .86, yb[0], yb[1], -2.45, -.90, PINK, skip="T", lod=FINE); p.box(-.86, .86, yb[0], yb[1], -.90, -.88, PINK, skip="D", bevel=0, lod=FINE)
                p.box(-.86, .86, min(side * (OUT - .02), side * (OUT - .5)), max(side * (OUT - .02), side * (OUT - .5)), -.9, -.02, PINK, skip="TD", bevel=0, lod=FINE)
                for l, n in ((0, 14), (1, 7), (2, 3)): p.solid(_drum(.36, n, -.90, 1.36, (0, side * 2.87), l == 0), POST, crease=50, lod=(l,))
                p.collide_box(-.36, .36, *sorted((side * 2.5, side * 3.2)), -2.4, 1.36)
                p.put(lantern, 0, side * 2.87, 1.36, col=False)
            p.solid(prism_y([(-GAP, zz(-GAP) - .93), (-.86, -1.5), (.86, -1.5), (GAP, zz(GAP) - .93), (GAP, zz(GAP) - .05), (-GAP, zz(-GAP) - .05)], -OUT, OUT), PINK, crease=20, lod=(1,)); p.box(-GAP, GAP, -OUT, OUT, -1.3, -.05, PINK, skip="TD", bevel=0, lod=FAR); p.box(-.86, .86, -3.36, 3.36, -2.45, -.9, PINK, bevel=0, lod=COARSE)
            gz = float(min(b.ground(s, 0), b.ground(s - .5, .5), b.ground(s + .5, -.5))) - z
            p.solid(_hang([(-1.95, -2.45), (1.95, -2.45), (1.95, -DEPTH - .02), (-1.95, -DEPTH - .02)], -.80, .80, None), COL, crease=20, tint=150, lod=FINE)                                                          # cross beam below the girders
            for l, n in ((0, 18), (1, 8), (2, 4)):            # round column, widening into the cross beam
                t = np.linspace(0, 2 * np.pi, n, endpoint=False); R = [np.c_[np.cos(t) * a, np.sin(t) * c, np.full(n, v)] for a, c, v in ((.5, .5, gz - .8), (.5, .5, -4.35), (.53, .58, -4.0), (.62, .85, -3.4), (.74, 1.35, -2.75), (.80, 1.75, -2.45))]
                p.loft(R if l == 0 else [R[0], R[1], R[3], R[5]] if l == 1 else [R[0], R[4]], COL, caps=False, smooth_v=l == 0, lod=(l,), tint=150)
            p.collide(*_open6(.5, gz - .8, -2.45)); p.shadow_box(-.45, .45, -.45, .45, gz - 1.5, -2.5); p.shadow_box(-.8, .8, -3.3, 3.3, -2.45, -.1)

    # ------------------------------------------------------------ railing: posts, two rails above the panels, seven bars where there are none
    for side in (-1, 1):
        o = side * W
        for s0, s1, full in ((-.2, PIER[0] + GAP, True), (PIER[0] + GAP, PIER[1] - GAP, False), (PIER[1] - GAP, PIER[1] + GAP, True), (PIER[1] + GAP, PIER[2] - GAP, False), (PIER[2] - GAP, PIER[2] + GAP, True), (PIER[2] + GAP, PIER[3] - GAP, False), (PIER[3] - GAP, PIER[3] + GAP, True), (PIER[3] + GAP, PIER[4] - GAP, False), (PIER[4] - GAP, PIER[4] + GAP, True), (PIER[4] + GAP, END + .3, False)):
            n = max(1, int(round((s1 - s0) / (2.05 if full else 2.6)))); X = np.linspace(s0, s1, n + 1)
            for dz, r, k in ((1.27, .028, (5, 3, 0)), (1.12, .018, (4, 0, 0))): b.pipe(P(nodes(s0, s1), o, dz), r, IRON, n=k, caps=False, lod=MID if k[1] else FINE)
            if full:
                for dz in np.linspace(.12, .96, 6): b.pipe(P(nodes(s0, s1), o, dz), .013, IRON, n=(3, 0, 0), caps=False, lod=FINE)
                q = nodes(s0, s1); b.collide(*_wall(P(q, o, -.3), P(q, o, 1.25)))
            for x in X[:-1] if s1 < END else X: z = float(h(x)); b.box(x - .022, x + .022, o - .022, o + .022, z, z + 1.26, IRON, skip="TD", bevel=0, lod=FINE)

    # ------------------------------------------------------------ abutments with wing walls
    for s, k, back in ((0.0, 1, 5.0), (END, -1, .5)):
        f = s + .55 * k; zt = float(h(s)); o = np.linspace(-OUT, OUT, 7); low = np.array([min(float(g(f + .4 * k, v)), float(g(f + 1.4 * k, v)), zt - DEPTH - .3) for v in o]) - .8
        F = lambda x, z_: np.stack([np.full(len(o), x), o, z_ if np.ndim(z_) else np.full(len(o), z_)], -1)
        b.grid(np.stack([F(f, low), F(f, zt - DEPTH - .02)], 1), "concrete_stained", flip=k < 0); b.grid(np.stack([F(f, zt - DEPTH - .02), F(s + .1 * k, zt - DEPTH - .02)], 1), COL, flip=k < 0, lod=MID); b.grid(np.stack([F(s + .1 * k, zt - DEPTH - .02), F(s + .1 * k, zt - SLAB)], 1), COL, flip=k < 0, lod=MID)
        b.collide([F(f, low)[0], F(f, low)[-1], F(f, zt - SLAB)[-1], F(f, zt - SLAB)[0]], [[0, 1, 2], [0, 2, 3]])
        for side in (-1, 1):
            a, c = sorted((f - .02 * k, s - back * k)); x = np.linspace(a, c, 6); gl = np.array([min(float(g(v, side * (OUT + q))) for q in (.1, .6, 1.3)) for v in x]); zt2 = h(x) + (.12 if k < 0 else .02); y0, y1 = sorted((side * (OUT - .32), side * (OUT - .012)))
            b.solid(prism_y([*zip(x, np.minimum(gl, zt2 - .5) - .7), *zip(x[::-1], zt2[::-1])], y0, y1), "concrete_stained", crease=20, lod=MID); b.solid(prism_y([(a, float(gl.min()) - .6), (c, float(gl.min()) - .6), (c, float(zt2[-1])), (a, float(zt2[0]))], y0, y1), "concrete_stained", lod=FAR); b.collide_box(a, c, y0, y1, float(gl.min()) - .5, float(zt2.max()))

    # ------------------------------------------------------------ shadow
    for s0, s1 in zip([0, *PIER], [*PIER, END]):
        b.shadow(*_hang([(-1.95, -DEPTH), (1.95, -DEPTH), (1.95, -.05), (-1.95, -.05)], s0, s1, h))
        if s0:
            for side in (-1, 1): b.shadow(*_hang([(q, z) for q, z in ([(side * 2.05, BOT), (side * 2.4, BOT), (side * 2.4, 1.0), (side * 2.05, 1.0)][::side])], s0 + GAP, s1 - (GAP if s1 < END else 0), h))
    b.shadow_box(-4.5, .5, -2.3, 2.3, 3.5, 10.0); b.shadow_box(END - .5, END + 6, -2.3, 2.3, 5.5, 11.6)

    # the slit of 20 cm between this abutment and the sloping wall of the steps beside it: a strip of concrete just below the coping of that wall, closed toward the brick paving (measured on the two models)
    F = lambda x, y, z: (*b.local(np.array([(x, y)]))[0], z); xs, xe = (163.09, 163.36), (163.03, 163.36); y0, y1 = 430.96, 435.30; top = lambda y: 10.25 - .4151 * (y - 430.07) - .05
    b.quad(F(xs[0], y0, top(y0)), F(xs[1], y0, top(y0)), F(xe[1], y1, top(y1)), F(xe[0], y1, top(y1)), "concrete_smooth", lod=MID)
    A = [(162.63, 430.02), (163.36, 430.03), (163.35, 431.02), (162.62, 431.01)]; zt, zb = 10.262, 9.55          # block of granite at the head of that wall: the paving of the map stands out beside it there
    b.quad(*[F(*q, zt) for q in A], "granite", lod=MID)
    for m in range(4): P0, P1 = A[m], A[(m + 1) % 4]; b.quad(F(*P0, zb), F(*P1, zb), F(*P1, zt), F(*P0, zt), "granite", lod=MID)
    b.note("Bio Bridge: the span nearest to Eagle Hall and both abutments are not on any photograph; their form is a guess, position and height are from the lidar")
    b.foot_ok(7, "a bridge: its slab hangs free"); b.foot_ok(12, "a bridge has no door")
    return b


# ---------------------------------------------------------------------------------------------- small solids
def _plate(ring, y0, y1, rim):
    """Thin plate in front of a wall: its face looks away from the bridge; of its edges only the upper one (`rim` pieces after the third corner) is drawn."""
    r = np.asarray(ring, float); n = len(r); T = earcut2([r]); i = np.arange(n); j = (i + 1) % n; P = np.vstack([np.c_[r[:, 0], np.full(n, y0), r[:, 1]], np.c_[r[:, 0], np.full(n, y1), r[:, 1]]]); out = y1 < y0
    k = slice(2, 2 + rim); i, j = i[k], j[k]; R = np.vstack([np.c_[i, i + n, j + n], np.c_[i, j + n, j]]) if rim else np.zeros((0, 3), int); return P, np.vstack([T + n if out else T[:, ::-1] + n, R[:, ::-1] if out else R])


def _hang(ring, s0, s1, h):
    """Cross section (y, z below the deck) drawn along the deck from s0 to s1; it follows the slope."""
    P, I = prism_x(ring, s0, s1); P = np.array(P); P[:, 2] += h(P[:, 0]) if h else 0; return P, I


def _drum(r, n, z0, z1, at, edge=True):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False); x, y = at; c = np.c_[np.cos(t), np.sin(t)]; R = [(r, z0), (r, z1 - .05), (r - .05, z1)] if edge else [(r, z0), (r, z1)]; m = len(R) - 1; P = np.vstack([np.c_[c * q + [x, y], np.full(n, z)] for q, z in R]); i = np.arange(n); j = (i + 1) % n
    I = [np.c_[i + k * n, j + k * n, j + (k + 1) * n] for k in range(m)] + [np.c_[i + k * n, j + (k + 1) * n, i + (k + 1) * n] for k in range(m)]; return P, np.vstack([*I, np.c_[np.full(n - 2, m * n), np.arange(m * n + 1, m * n + n - 1), np.arange(m * n + 2, m * n + n)]])


def _open6(r, z0, z1): t = np.linspace(0, 2 * np.pi, 6, endpoint=False); R = np.c_[np.cos(t), np.sin(t)] * r; i = np.arange(6); j = (i + 1) % 6; return np.vstack([np.c_[R, np.full(6, z0)], np.c_[R, np.full(6, z1)]]), np.vstack([np.c_[i, j, j + 6], np.c_[i, j + 6, i + 6]])


def _wall(A, B): n = len(A); k = np.arange(n - 1); return np.vstack([A, B]), np.vstack([np.c_[k, k + 1, k + n + 1], np.c_[k, k + n + 1, k + n]])


def _lantern():
    """Square lattice post of black steel with a small glazed lantern, 2.35 m high."""
    p = Part(); w = .13
    for x in (-w, w):
        for y in (-w, w): p.box(x - .018, x + .018, y - .018, y + .018, 0, 1.78, IRON, skip="TD", bevel=0, lod=FINE)
    for z in (.05, .39, .73, 1.07, 1.41, 1.75):
        for y in (-w, w): p.box(-w + .018, w - .018, y - .012, y + .012, z - .016, z + .016, IRON, skip="LRTD", bevel=0, lod=FINE); p.box(y - .012, y + .012, -w + .018, w - .018, z - .016, z + .016, IRON, skip="FBTD", bevel=0, lod=FINE)
    p.box(-w * .8, w * .8, -w * .8, w * .8, 0, 1.78, IRON, skip="TD", bevel=0, lod=(1,)); sq = lambda a, z: [(-a, -a, z), (a, -a, z), (a, a, z), (-a, a, z)]; q = [sq(.155, 1.78), sq(.155, 1.83), sq(.115, 1.83), sq(.15, 2.16), sq(.20, 2.15), sq(.19, 2.18), sq(.02, 2.34)]
    for i in range(4):
        j = (i + 1) % 4; p.quad(q[2][i], q[2][j], q[3][j], q[3][i], "lamp_glow", lod=MID); p.quad(q[5][i], q[5][j], q[6][j], q[6][i], IRON, lod=MID); p.quad(q[0][i], q[0][j], q[1][j], q[1][i], IRON, lod=FINE); p.quad(q[4][i], q[4][j], q[5][j], q[5][i], IRON, lod=FINE)
        p.bar([q[2][i], q[3][i]], .02, .02, IRON, caps=False, lod=FINE)
    p.quad(*q[1], IRON, lod=FINE); p.quad(*q[4][::-1], IRON, lod=FINE); p.mark("light", 0, 0, 2.0, light="lantern"); return p


if __name__ == "__main__": build().save(budget=(8000, 2000, 600), check="--check" in sys.argv)
