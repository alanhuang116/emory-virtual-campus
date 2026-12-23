"""Mizell Bridge: Mizell Drive over Baker Woodland. Way 41169870. x from the north-west end (Michael C. Carlos Museum) to the south-east, y to the left (north-east).

MEASURED in the lidar: deck height, parapet height 0.95 to 1.0 m, raised walks on both sides, the banks and the creek at x = 17 to 23.
SEEN on photographs of about 1920 of Hornbostel's bridges on the campus (digital collections of the library: 924wh70sjc, 112m63xt3t, 361rfj6qqm; .cache/ref/bridges/dl): five parallel arch ribs, square
columns under every post, brackets with pointed corbels, a two-step cornice, star panels between posts, closed panels and octagonal planters at the ends.
GUESSED: which of the sister bridges the pictures show, the span of the arch, today's state of repair."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _bridges import *
from kit.mesh import prism_mesh

N, S0, S1 = 16, .55, 47.75; B = (S1 - S0) / N               # sixteen panels
L, R = -3.90, 3.50                                             # inner faces of the parapets: exactly where the game stops you
T = .24                                                        # thickness of the parapet
UP = .08                                                       # the walks lie so much above the road (lidar 0.07 to 0.08)
CREAM, CONC, WALL, ROAD, WALK = "concrete_white", "concrete_cast", "concrete_stained", "asphalt", "walk_concrete"
RAIL = dict(h=.96, foot=.24, top=.16, t=T, over=.05)


def closed(g, W):
    """A closed panel, as the first and the last ones are."""
    g.box(0, W, -T / 2, T / 2, 0, .80, CREAM, skip="DLR", lod=(0, 1)); g.box(.24, W - .24, -T / 2 - .012, T / 2 + .012, .30, .70, CREAM, bevel=.01, lod=FINE); g.box(0, W, -T / 2 - .05, T / 2 + .05, .80, .96, CREAM, skip="LR", lod=FINE)
    for x in (0, W - .16): g.box(x, x + .16, -T / 2 - .05, T / 2 + .05, 0, 1.005, CREAM, skip="D", lod=(0, 1))


LIDAR = [-7, -6, -5, -4, -3, -2, -1, 0], [-3.48, -3.55, -3.64, -3.72, -3.79, -3.84, -3.89, -3.93]     # terrace and walk beside the road before the deck
EDGE = -6.74, -4.43, -2.12, 0.0                                # corners of the kerb there


def walk_line(D):
    """Height of the walk before the deck, on straight lines between the corners of EDGE, nowhere below the drawn ground."""
    b = D.b; K = np.array(EDGE); Z = np.interp(K, *LIDAR); Z[-1] = float(D.h(0)) + UP; S = np.linspace(K[0], K[2], 25)
    g = np.max([b.high(*np.moveaxis(D.pt(S, np.full(25, o)), -1, 0)[:2]) for o in (2.7, 3.1, 3.5)], 0) + .014; Z[:3] += max(0, float((g - np.interp(S, K, Z)).max())); return lambda s: np.interp(s, K, Z)


def terrace(D, W):
    """The paved terrace beside the road at the north-west end. MEASURED in the lidar: its height and its edge, which runs askew from the corner of the deck to the north, 3.5 m above the bank; nothing solid
    stands on that edge. GUESSED: the thin steel railing on it and the wall below."""
    b = D.b; high = lambda p: b.high(p[..., 0], p[..., 1]) + .014
    # The road before the deck: in the drawn ground a trench lies there and a strip of lawn. One even skin goes over both, flush with the street on the right and in front, level with the last row of the deck behind.
    o_ = np.linspace(-3.0, 2.6, 7)[3:]; g = high(D.pt(np.full(4, EDGE[2]), o_)); z_ = np.maximum(g, float(np.median(high(D.pt(np.full(17, EDGE[2]), np.linspace(-4.0, 3.6, 17))))) - .03)
    c0, c1 = D.pt(np.full(2, EDGE[2]), np.array([0., 1.]))[:, :2]; F, H = -6.45, .6; plan = D.pt(np.array([EDGE[0], *[EDGE[2]] * 4, F, F, EDGE[0]]), np.array([o_[0], *o_, 2.6, H, H]))[:, :2]
    new = lambda step, like=None: lay(b, plan, "rim deck deck deck side side side rim", lambda p: float(np.interp((p - c0) @ (c1 - c0), o_, z_)), step, like=like)
    A = new(.75); C1 = new(1.25, A); C2 = new(4.7, A); [K.draw([(ROAD, None, None)], (l,)) for l, K in enumerate((A, C1, C2))]; C1.collide(); A.edge(ROAD, "rim")
    print("road: edge over the ground cm", [round(float((A.h[i] * (1 - t) + A.h[j] * t - g).max() * 100), 1) for w, i, j, t, g in A.seam], "worst", A.worst, C1.worst, C2.worst, len(A.T), len(C1.T), len(C2.T))
    def road(s, o): p = D.pt(s, o); p[..., 2] = A.z(p[..., :2]) - .02; return p
    # GUESSED: in front the kerb turns the corner and runs down to the street
    N = np.array([2.6, 1.9, 1.45, 1.2, .9, H - .05]); s0, s1 = EDGE[0], F + .05; at = lambda s: D.pt(np.full(6, s), N); f_, r_ = at(s0), at(s1); under = np.max([b.high(*(D.pt(np.full(6, s), N)[:, :2]).T, r=.10) for s in np.linspace(s0, s1, 6)], 0) + .006
    lo = max(float(high(f_)[-1]), float(A.z(r_[-1, :2]))) - .008; e = np.maximum(under, np.interp(-N, -N[[0, 3, 4, 5]], [float(W(s0)), max(under[3], float(W(s0)) - .10), lo + .06, lo])); f_[:, 2] = e; r_[:, 2] = np.maximum(e - .012, A.z(r_[:, :2]) + .004); r_[0, 2] = W(s1); f_[0, 2] = W(s0)
    print("nose", ((e - float(D.h(0))) * 100).round(1), ((under - float(D.h(0))) * 100).round(1))
    for l, k in ((0, slice(None)), (1, [0, 2, 3, 5])):
        f, r = f_[k], r_[k]; b.grid(np.stack([f, r], 1), "step_concrete", lod=(l,)); b.grid(np.stack([f, np.c_[f[:, :2], np.minimum(b.ground(f[:, 0], f[:, 1]), b.ground(*D.pt(np.full(len(f), s0 - .1), N[k])[:, :2].T)) - .08]], 1), "step_concrete", flip=True, lod=(l,))
        b.grid(np.stack([np.c_[r[:, :2], A.z(D.pt(np.full(len(f), s1), N[k])[:, :2]) - .03], r], 1), "step_concrete", flip=True, lod=(l,))
        if l: [b.collide(np.array([f[i], f[i + 1], r[i + 1], r[i]]) - [0, 0, .012], [[0, 1, 2], [0, 2, 3]]) for i in range(3)]
    def top(s, o): p = D.pt(s, o); w = np.clip((np.asarray(o, float) - 3.52) / 1.3, 0, 1); w = w * w * (3 - 2 * w); p[..., 2] = np.where(w > 0, np.maximum(W(s) * (1 - w) + np.interp(s, *LIDAR) * w, high(p)), W(s)); return p
    # its walk between the drawn street and the deck
    S = np.linspace(EDGE[0], EDGE[2], 13)
    for f, o0, o1, m in ((top, 2.6, 2.74, "step_concrete"), (top, 2.74, 3.52, WALK)):
        for l, T, n in ((0, S, max(1, int(round((o1 - o0) / .5)))), (1, S[::4], 1), (2, S[[0, -1]], 1)): b.grid(np.stack([f(T, np.full(len(T), o)) for o in np.linspace(o0, o1, n + 1)], 1), m, lod=(l,))
        n = np.linspace(o0, o1, max(2, int(round((o1 - o0) / .5)) + 1)); e = f(np.full(len(n), S[0]), n); b.grid(np.stack([e - [0, 0, .30], e], 0), m, lod=FINE)
    for l, T in ((0, S), (1, S[::4])): b.grid(np.stack([road(T, np.full(len(T), 2.6)), top(T, np.full(len(T), 2.6))], 1), "step_concrete", lod=(l,))      # face of the kerb
    for f, o0, o1 in ((top, 2.6, 3.52),):
        q = np.stack([f(S[::4], np.full(4, o)) - [0, 0, .012] for o in (o0, o1)], 1)
        for i in range(3): b.collide([q[i, 0], q[i + 1, 0], q[i + 1, 1], q[i, 1]], [[0, 1, 2], [0, 2, 3]])
    # the terrace between the walk, the lawn and its edge
    OUT = np.array([(.05, 3.76), (-.55, 4.16), (-1.1, 4.55), (-1.45, 5.0), (-1.75, 5.45), (-2.0, 5.85), (-2.2, 6.2), (-2.6, 6.95), (-3.0, 7.7), (-3.45, 8.5), (-4.0, 9.5), (-4.5, 10.4), (-5.7, 10.55), (-6.9, 10.7)])
    INN = np.array([(-.5, 3.52), (-1.3, 3.52), (-2.12, 3.52), (-4.43, 3.52), (-6.74, 3.52), (-6.74, 5.98), (-4.7, 6.08), (-4.7, 7.0), (-4.95, 7.6), (-5.45, 8.3), (-5.8, 9.2), (-6.1, 9.8), (-6.45, 10.2), (-6.95, 10.5)])
    for l, k, m in ((0, np.arange(14), 6), (1, np.array([0, 2, 4, 5, 6, 9, 11, 13]), 2), (2, np.array([0, 4, 5, 6, 11, 13]), 1)):
        A, B = OUT[k], INN[k]; G = np.stack([top(*(A + (B - A) * t).T) for t in np.linspace(0, 1, m + 1)], 1); b.grid(G, WALK, lod=(l,), tint=122)
        if l == 0: K = G[4:, -1]; b.grid(np.stack([K, np.c_[K[:, :2], np.minimum(K[:, 2] - .10, b.ground(K[:, 0], K[:, 1]) - .2)]], 1), WALK, lod=(0,), tint=110)
        if l == 1:
            for i in range(len(k) - 1): b.collide(np.array([G[i, 0], G[i + 1, 0], G[i + 1, -1], G[i, -1]]) - [0, 0, .012], [[0, 1, 2], [0, 2, 3]])
    # the wall under the edge, its coping and the railing
    d = np.gradient(OUT, axis=0); n = np.c_[d[:, 1], -d[:, 0]]; n /= np.linalg.norm(n, axis=1)[:, None]                                     # outward: toward the bank
    e = top(*OUT.T); f = lambda off, z: np.c_[D.pt(*(OUT + n * off).T)[:, :2], z]; low = np.min([np.asarray(b.ground(*D.pt(*(OUT + n * r).T)[:, :2].T)) for r in (.1, .5, 1.0)], 0); base = np.minimum(low, e[:, 2] - .3); base = np.minimum(base, np.minimum(np.r_[base[1:], base[-1]], np.r_[base[0], base[:-1]])) - .5; cop = e[:, 2] + .10
    b.grid(np.stack([f(.14, base), f(.14, cop - .12)], 1), WALL); b.grid(np.stack([f(.19, cop - .12), f(.19, cop)], 1), "concrete_cast", lod=MID); b.grid(np.stack([f(.14, cop - .12), f(.19, cop - .12)], 1), "concrete_cast", lod=FINE)
    b.grid(np.stack([f(.19, cop), f(-.13, cop)], 1), "concrete_cast", lod=ALL); b.grid(np.stack([f(-.13, cop), f(-.13, e[:, 2] - .02)], 1), "concrete_cast", lod=MID)
    u, v = f(.19, base)[-1], f(-.13, base)[-1]; w = np.r_[D.pt(*INN[-1]).ravel()[:2], base[-1]]; up = lambda q, h: (q[0], q[1], h)                 # the end of wall, coping and paving on the lawn
    b.quad(u, v, up(v, cop[-1]), up(u, cop[-1]), "concrete_cast", lod=MID); b.quad(v, w, up(w, e[-1, 2]), up(v, e[-1, 2]), WALK, tint=110, lod=MID)
    L = f(.03, cop); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; at = lambda u: np.stack([np.interp(u, s, L[:, i]) for i in range(3)], -1); u = np.linspace(.55, s[-1] - .1, 11)
    for v in u: x, y, z = at(v); b.box(x - .022, x + .022, y - .022, y + .022, z, z + 1.0, "paint_black", skip="D", bevel=0, lod=FINE)
    R3 = at(np.unique(np.r_[u, s[(s > .7) & (s < s[-1] - .2)]]))
    for h, r, lod in ((1.0, .026, MID), (.80, .011, FINE), (.60, .011, FINE), (.40, .011, FINE), (.20, .011, FINE)): b.pipe(R3 + [0, 0, h], r, "paint_black", n=(5 if r > .02 else 3, 3, 0), lod=lod)
    for i, j in ((0, 2), (2, 4), (4, 6), (6, 9), (9, 11), (11, 13)): a, c = L[i], L[j]; b.collide([a - [0, 0, .5], c - [0, 0, .5], c + [0, 0, 1.0], a + [0, 0, 1.0]], [[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]]); g = f(.14, base); b.collide([g[i], g[j], c, a], [[0, 1, 2], [0, 2, 3]])
    r = np.vstack([D.pt(*OUT[[0, 4, 6, 9, 11, 13]].T)[:, :2], D.pt(*INN[[9, 6, 0]].T)[:, :2]]); b.shadow(*prism_mesh(r if ((r[:, 0] * np.roll(r[:, 1], -1) - r[:, 1] * np.roll(r[:, 0], -1)).sum() > 0) else r[::-1], -8.6, -4.3))


def build():
    D = Bridge(41169870, "mizell-bridge", "Mizell Bridge", a=7, b=55); b = D.b; h = D.h; z = lambda s: float(h(s))

    # ------------------------------------------------------------ road at the height of the floor of the game, walks raised as in the lidar
    # they run on under the foot of the parapet: strips less than 0.9 m wide count as sills for the packer and go dark with the wall beside them
    W = walk_line(D); r0 = float(np.median(b.high(*np.moveaxis(D.pt(np.full(17, -2.12), np.linspace(L, R, 17)), -1, 0)[:2]))) + .014
    north = lambda s: np.where(np.asarray(s) < 0, W(s) - np.interp(s, [-2.12, 0], [r0, z(0)]), UP * np.clip((D.L - np.asarray(s)) / 1.2, 0, 1))     # the walk on the left goes on along the terrace
    D.street([(L - .20, -3.14, WALK, None, UP), (-3.14, -3.0, "step_concrete", None, UP), (-3.0, 2.6, ROAD, None, 0), (2.6, 2.74, "step_concrete", None, north), (2.74, R + .20, WALK, None, north)], ends=(-2.12, 49.38))
    for (l, left), (s, e) in D.sides.items():                   # between the end of the paving and the planter the walk's outer edge is free: its slab goes down into the bank
        for k in (s < S0 - .45, s > S1 + .45) if l < 2 else ():
            e1 = e[k]; g = np.min([b.ground(e1[:, 0] + u, e1[:, 1] + v) for u in (-.15, 0, .15) for v in (-.15, 0, .15)], 0); e0 = np.c_[e1[:, :2], np.minimum(e1[:, 2] - .08, g - .3)]; b.grid(np.stack([e0, e1], 1), WALK, flip=left, lod=(l,))
            if l and not left and s[k][0] < 0: b.collide([e0[0], e0[-1], e1[-1], e1[0]], [[0, 1, 2], [0, 2, 3]])
    terrace(D, W)
    D.top(L - .35, R + .35, "concrete_cast", dz=-.30, down=True, tint=96, s0=1.0, s1=47.4)

    # ------------------------------------------------------------ parapets
    unit = parapet_unit(B, CREAM, h=.96, foot=.24, top=.16, post=.32, n=4, t=T, over=.05, back=.0, tall=.045, out=.05)
    for o, turn in ((L - T / 2, 180), (R + T / 2, 0)):
        for i in range(N):
            s = S0 + i * B; za, zb = z(s), z(s + B); shut = i in (0, N - 1); g = Part() if shut else unit
            if shut: closed(g, B)
            sl = np.degrees(np.arctan2(zb - za, B))
            with b.at(s if turn == 0 else s + B, o, za if turn == 0 else zb, rot=turn) as p:
                with p.at(tilt=(0, -sl if turn == 0 else sl)) as q: q.put(g, col=False)
        for i in range(0, N, 4): s = S0 + i * B; far_rails(b, (s, o, z(s)), (s + 4 * B, o, z(s + 4 * B)), CREAM, **RAIL); x0, x1, y0, y1, u, v = s, s + 4 * B, o - T / 2, o + T / 2, z(s + 2 * B) - .5, max(z(s), z(s + 4 * B)) + 1.0; b.collide([(x0, y0, u), (x1, y0, u), (x1, y0, v), (x0, y0, v), (x0, y1, v), (x1, y1, v), (x1, y1, u), (x0, y1, u)], [[0, 1, 2], [0, 2, 3], [3, 2, 5], [3, 5, 4], [4, 5, 6], [4, 6, 7]])          # both faces and the top
    for s, o in ((S0 - .62, L - .42), (S0 - .62, R + .42), (S1 + .62, L - .42), (S1 + .62, R + .42)):
        g = min(float(D.ground(s, o)), float(D.ground(s, o + np.sign(o) * .9)), z(s) - .3)
        zs = z(s)
        with b.at(s, o, zs) as p: planter(p, r=.66, h=1.18, below=zs - g + .6, seed=int(s + 9 * o) + 60, leaves=138)

    # ------------------------------------------------------------ slab edge: plinth, cornice in two steps, brackets with corbels
    cor = Profile(); cor.p = [(-.10, -.62), (.10, -.62), (.10, -.46), (.18, -.42), (.18, -.26), (.28, -.22), (.28, -.04), (.24, .0), (-.10, .0)]; cor.s = [False] * len(cor.p)
    for o, side in ((L - T, -1), (R + T, 1)): D.edge(cor, CONC, o - side * .02, side, s0=.2, s1=48.1, tol=(0, .05, .3), tint=112)

    # ------------------------------------------------------------ arch over the creek
    ys = [-3.45, -1.82, -.20, 1.42, 3.05]; c = S0 + 7 * B; x0, x1 = c - 10.6, c + 10.6; zb = z(c) - .92; back = ribs(b, x0, x1, -9.75, zb - .48, ys, CONC, w=.44, dc=.46, ds=.72, flare=.55)
    post = [S0 + i * B for i in range(1, N)]
    for y in ys: b.box(1.6, 45.2, y - .17, y + .17, zb, z(c) - .28, "concrete_cast", skip="TLR", bevel=0, lod=MID)
    for s in post:
        b.box(s - .15, s + .15, L - .1, R + .1, z(s) - .74, z(s) - .28, "concrete_cast", skip="TLR", bevel=0, lod=FINE)
        for y0, y1 in ((ys[0] - .2, L - T - .24), (ys[-1] + .2, R + T + .24)): bracket(b, s, y0, y1, z(s) - .60, .62, CONC)
        on = x0 + .4 < s < x1 - .4; zt = float(back_height(back, s)) if on else None
        for i, y in enumerate(ys):
            g = float(b.ground(s, y)); z0 = zt - .1 if on else g - .6
            if zb - z0 > .16 and g < zb - .1: b.box(s - .17, s + .17, y - .17, y + .17, z0, zb, CONC, skip="TD", bevel=None if i in (0, 4) else 0, lod=MID)
            if not on and i in (0, 4) and g < zb - .3: b.box(s - .32, s + .32, y - .32, y + .32, g - .6, g + .16, CONC, skip="D", bevel=0, lod=FINE)
    for x, k in ((x0, 1), (x1, -1)):                           # footings of the arch
        a, e = sorted((x - 1.0 * k, x + .85 * k)); g = max(float(b.ground(x, y)) for y in ys); b.box(a, e, ys[0] - .55, ys[-1] + .55, -11.6, min(g + .10, -8.35), CONC, skip="D")
        if k > 0: v = (ys[0] - .55, ys[-1] + .55); w = min(g + .10, -8.35); b.collide([(e, v[0], -11.6), (e, v[1], -11.6), (e, v[1], w), (e, v[0], w), (a, v[0], w), (a, v[1], w)], [[0, 1, 2], [0, 2, 3], [4, 3, 2], [4, 2, 5]])     # front and top: the path in the woods passes it

    # ------------------------------------------------------------ abutments with wing walls, at least 0.6 m into the bank
    for x, k in ((1.75, 1), (45.1, -1)):
        o = np.linspace(L - .15, R + .15, 9); g = np.array([min(float(b.ground(x + q * k, v)) for q in (-.2, .3, .9)) for v in o]) - .6; b.solid(prism_x([(o[0], z(x) - .29), *zip(o, np.minimum(g, z(x) - .8)), (o[-1], z(x) - .29)], x - .25, x + .25), WALL, crease=20, lod=MID); w = x + .25 * k; q = [(w, o[0], float(g.min())), (w, o[-1], float(g.min())), (w, o[-1], z(x) - .29), (w, o[0], z(x) - .29)]; b.poly(q if k > 0 else q[::-1], WALL, lod=FAR); b.collide_box(x - .25, x + .25, L - .15, R + .15, float(g.min()), z(x) - .3)
    for y0, y1 in ((L - T - .02, L + .16), (R - .16, R + T + .02)):
        for s0, s1 in ((-.9 if y0 < 0 else -.5, 1.9), (45.0, 50.2)):
            s = np.linspace(s0, s1, 8); y = y0 if y0 < 0 else y1; g = np.array([min(float(b.ground(u, y + np.sign(y) * q)) for q in (0, .6, 1.2)) for u in s]) - .6; e = [float(b.ground(u, y0 if y0 < 0 else y1 - .3)) + .06 for u in (s0, s1)]; zt = np.array([z(u) - .07 if 0 <= u <= 48.2 else (z(0) - .07 if y0 > 0 else np.interp(u, [s0, 0], [e[0], z(0) - .02])) if u < 0 else np.interp(u, [48.2, s1], [z(48.2) - .02, e[1]]) for u in s])
            if (zt - g).max() > .75: b.solid(prism_y([*zip(s, np.minimum(g, zt - .5)), *zip(s[::-1], zt[::-1])], y0, y1), WALL, crease=25, lod=MID); b.solid(prism_y([(s0, float(g.min())), (s1, float(g.min())), (s1, zt[-1]), (s0, zt[0])], y0, y1), WALL, crease=25, lod=FAR); b.collide_box(s0, s1, y0, y1, float(g.min()), float(zt.max()) - .1)
    for y in (ys[0], ys[-1]):
        for x, k in ((x0, 1), (x1, -1)): a, e = sorted((x - .5 * k, x + 1.2 * k)); b.collide_box(a, e, y - .25, y + .25, -11, -7.2)

    # ------------------------------------------------------------ shadow
    for s0, s1 in ((0, 16), (16, 32), (32, 48.2)):
        zm = z((s0 + s1) / 2); b.shadow_box(s0, s1, L - T, R + T, zm - .85, min(z(s0), z(s1), zm) - .04)
        for o in (L - T / 2, R + T / 2): b.shadow_box(s0, s1, o - .1, o + .1, zm - .8, zm + .9)
    P = [D.pt(np.array([s]), np.array([o]))[0, :2] for s, o in ((47.6, R + .1), (35.4, R + .1), (38.4, L - .1), (47.6, L - .1))]                      # invisible stops before the bank under the far end, where the head would go through the beams
    for p, q in zip(P[:-1], P[1:]): b.collide([(*p, float(b.ground(*p)) - .6), (*q, float(b.ground(*q)) - .6), (*q, z(44) - .4), (*p, z(44) - .4)], [[0, 1, 2], [0, 2, 3]])
    b.shadow_box(-4.0, 1.9, L, R, -13.0, z(1) - .5); b.shadow_box(45.0, 48.6, L, R, -13.0, z(46) - .5)
    for y in (ys[0], ys[2], ys[4]):
        S, E = arch(x0, x1, -9.75, zb - .48, .46, .72, 8); b.shadow(*prism_y(np.vstack([S, E[::-1]]), y - .2, y + .2))

    b.note("Mizell Bridge: arch span 21.2 m, columns and cornice are modelled after photographs of about 1920 of Hornbostel's campus bridges; it is not proven which of the sister bridges they show, and today's underside was not found on any picture")
    b.note("Mizell Bridge: the parapets stand on the edges of the walkable deck; in the lidar both lie 0.15 to 0.6 m further south-west and are turned by 1.1 degrees.")
    b.foot_ok(7, "a bridge: its slab hangs free"); b.foot_ok(12, "a bridge has no door")
    return b


if __name__ == "__main__": build().save(budget=(15000, 3000, 600), check="--check" in sys.argv)
