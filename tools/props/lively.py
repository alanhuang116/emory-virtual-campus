"""What people bring out and what stands about where they meet: mats, balls and blankets, lawn games, a table with flyers, a pop-up tent, a picnic, a coffee cart, a laptop on a café table.
Our own models in the usual sizes, without a maker's name or the name of a club. Same rules as furniture.py: q = level of detail, front toward -Z, metres, origin on the ground in the middle; balls turn
about their middle, so theirs is there. Everything also works as a single thing that moves (`PropSystem.thing` in src/world/props.ts): no text of an instance, no wind.
`press` = half width and half length of the grass that lies flat under a thing (src/world/lawn.ts). The colour of an instance dyes what the descriptions call "coloured"."""
import functools, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from materials import ID as I
from furniture import L, B, T, thin, slat, R
from small import cup
from daily import bottle
import sculpt as C
REG = {}


def prop(name, lods, **kw):
    def deco(f): REG[name] = dict(fn=f, lods=lods, late=True, **kw); return f
    return deco


# ---------------------------------------------------------------- tools
def field(f, U, V, mat=0, S=60., uv=(1, 1), paint=None):
    """Like grid(), but at the given steps of u and v; paint(i, j) may choose the material of a mesh."""
    P = np.array([[f(a, b) for a in U] for b in V], float); q, t, m = [], [], []
    for j in range(len(V) - 1):
        for i in range(len(U) - 1): c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; q.append([P[b, a] for a, b in c]); t.append([(U[a] * uv[0], V[b] * uv[1]) for a, b in c]); m.append(mat if paint is None else paint(i, j))
    return Mesh(q, t, m, 0, S)


def slab(f, t, U, V, mat, uv=(1, 1), under=True):
    """A sheet of thickness t; f(u, v) is its upper side, u to the right and v away to the front (-Z)."""
    d = lambda u, v: np.asarray(f(u, v), float) - [0, t, 0]; mix = lambda u, v, h: d(u, v) + [0, t * h, 0]; W = [1 - v for v in V[::-1]]; O = [1 - u for u in U[::-1]]; E = (0, 1)
    m = [field(f, U, V, mat, uv=uv), field(lambda s, h: mix(0, 1 - s, h), W, E, mat, uv=(uv[1], t)), field(lambda s, h: mix(1, s, h), V, E, mat, uv=(uv[1], t)), field(lambda s, h: mix(s, 0, h), U, E, mat, uv=(uv[0], t)), field(lambda s, h: mix(1 - s, 1, h), O, E, mat, uv=(uv[0], t))]
    return join(m + ([field(lambda u, v: d(1 - u, v), O, V, mat, uv=uv)] if under else []))


def rrect(w, d, r, n, y=0.):
    """Rectangle w x d with round corners at height y, counter-clockwise seen from above, n steps in every corner."""
    a = np.concatenate([np.linspace(k, k + np.pi / 2, n + 1) for k in np.arange(4) * np.pi / 2]); c = np.repeat([(1, -1), (-1, -1), (-1, 1), (1, 1)], n + 1, 0) * [w / 2 - r, d / 2 - r]; return np.c_[c[:, 0] + r * np.cos(a), np.full(len(a), y), c[:, 1] - r * np.sin(a)]


def lid(p, mat):
    """Flat cover on a convex ring, looking up."""
    a, b = 0, len(p) - 1; q = []
    while b - a >= 2: q.append((a, a + 1, b, b) if b - a == 2 else (a, a + 1, b - 1, b)); a += 1; b -= 1
    P = np.asarray(p, float)[np.array(q)]; return Mesh(P, P[:, :, [0, 2]], mat, 0, 30.)


def loft(rings, mat, S=40., top=False, bottom=False):
    """Skin through rings of equally many points, the lowest ring first, each counter-clockwise seen from above."""
    V = np.asarray(rings, float); k = V.shape[1]; run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(V, axis=0), axis=2).mean(1))]; q, t = [], []
    for i in range(len(V) - 1):
        e = np.r_[0, np.cumsum(np.linalg.norm(np.roll(V[i], -1, 0) - V[i], axis=1))]
        for j in range(k): n = (j + 1) % k; q.append([V[i, j], V[i, n], V[i + 1, n], V[i + 1, j]]); t.append([(e[j], run[i]), (e[j + 1], run[i]), (e[j + 1], run[i + 1]), (e[j], run[i + 1])])
    return join([Mesh(q, t, mat, 0, S)] + ([lid(V[-1], mat)] if top else []) + ([lid(V[0], mat).flipped()] if bottom else []))


def ribbon(p, w, mat):
    """A line drawn on a board: flat stroke of width w through the points (x, y), looking to -Z at z = 0."""
    p = np.asarray(p, float); d = np.diff(p, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]; n = np.r_[d[:1], d[1:] + d[:-1], d[-1:]]; n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; s = np.c_[-n[:, 1], n[:, 0]] * w / 2; a, b = p + s, p - s; f = lambda v: (*v, 0.)
    m = join([quad(f(a[i]), f(b[i]), f(b[i + 1]), f(a[i + 1]), mat) for i in range(len(p) - 1)]); k = face_normals(m.P)[0][:, 2] > 0; m.P[k] = m.P[k][:, [1, 0, 3, 2]]; return m


def leaflet(w, h, band, word, share=.16):
    """A printed sheet that lies on a table, readable from the front: a coloured band with a word, a picture, lines."""
    b, P = R["blank"], I["signpaper"]; hb = h * share; u0, v0, u1, v1 = R[word]; asp = {"joinus": 120 / 30, "welcome": 230 / 34, "hvol": 104 / 30}[word]; ww = min(w * .82, hb * .62 * asp); hw = ww / asp; s = (w - ww) / 2; y = h - hb; k = I[band]
    return join([panel(w, h * .44, P, (0, 0, 0), R["lines"]), panel(w, h - hb - h * .44, P, (0, h * .44, 0), R["map"]), panel(ww, hw, k, (0, y + (hb - hw) / 2, 0), R[word]), *[panel(s, hb, k, (e * (w - s) / 2, y, 0), b) for e in (-1, 1)], *[panel(ww, (hb - hw) / 2, k, (0, v, 0), b) for v in (y, y + (hb + hw) / 2)]])


def fruit(r, q, mat, seed=0): return L([(0, -.94 * r), (.55 * r, -.82 * r), (r, -.06 * r), (.80 * r, .62 * r), (.30 * r, .86 * r), (0, .74 * r)] if q < 1 else [(0, -r), (r, 0), (0, .8 * r)], q, 9 if q < 1 else 8, mat, cap=False, ph=seed)


# ---------------------------------------------------------------- sport
@prop("yogamat", (6, 18, 45, 110), near=1, press=(.29, .85))
def yogamat(q):
    """Exercise mat of foam, 61 x 173 cm and 5 mm, coloured. Whoever lies on it looks or kneels to the front; that end still remembers the roll."""
    V = ((0, .02, .05, .2, .4, .6, .8, .875, .91, .94, .965, .985, 1.), (0, .05, .5, .88, .95, 1.), (0, .9, 1.), (0, 1.))[q]; y = lambda v: .0062 + .030 * max(0., (v - .885) / .115) ** 1.8 + .008 * max(0., (.05 - v) / .05) ** 1.6 + .0012 * np.sin(v * 11)
    return slab(lambda u, v: ((u - .5) * .61, y(v), (.5 - v) * 1.73 + .020 * max(0., (v - .93) / .07) ** 2), .005, (0, 1), V, I["foam"], (.61, 1.73), under=q < 2) if q < 3 else field(lambda u, v: ((u - .5) * .61, .008, (.5 - v) * 1.73), (0, 1), (0, 1), I["foam"], uv=(.61, 1.73))


@functools.lru_cache(1)
def _panels():
    """Corners of the twelve five-sided and twenty six-sided panels of a ball, on the unit sphere, counter-clockwise from outside."""
    g = (1 + 5 ** .5) / 2; V = np.array([np.roll((0, a, b * g), k) for k in range(3) for a in (-1, 1) for b in (-1, 1)], float); near = np.abs(np.linalg.norm(V[:, None] - V[None], axis=2) - 2) < 1e-6; o = []
    def turn(P): c = P.mean(0); n = c / np.linalg.norm(c); a = np.cross([.3, .9, .2], n); a /= np.linalg.norm(a); b = np.cross(n, a); return P[np.argsort(np.arctan2(P @ b, P @ a))]
    cut = lambda i, j: V[i] + (V[j] - V[i]) / 3; o += [turn(np.array([cut(i, j) for j in np.flatnonzero(near[i])])) for i in range(12)]
    o += [turn(np.array([cut(a, b) for a in t for b in t if a != b])) for t in [(i, j, k) for i in range(12) for j in range(i) for k in range(j) if near[i, j] and near[j, k] and near[i, k]]]; return [p / np.linalg.norm(p, axis=1, keepdims=True) for p in o]


@prop("soccerball", (3.5, 14, 90), near=1, ground=False, ao=.10)
def soccerball(q):
    """Ball of 22 cm, sewn of twelve dark and twenty white panels. It turns about its middle."""
    r, w, k = .110, I["ballwhite"], I["liner"]; m = []
    if q > 1: b = lathe([(0, -r), (.7071 * r, -.7071 * r), (r, 0), (.7071 * r, .7071 * r), (0, r)], 8, w, cap=False); b.M[[2, 5, 9, 12, 15, 19, 22, 25, 29]] = k; return b
    for p in _panels():
        n = len(p); mat = k if n == 5 else w; c = p.mean(0); c /= np.linalg.norm(c); on = lambda v, a=1.: v / np.linalg.norm(v, axis=1, keepdims=True) * r * a
        if q: P = on(p); f = [(0, 1, 2, 3), (0, 3, 4, 4)] if n == 5 else [(0, 1, 2, 3), (0, 3, 4, 5)]; h = Mesh(P[np.array(f)], None, mat, 0, 60.); h.N = h.P / r; m.append(h); continue
        e = np.empty((2 * n, 3)); e[::2] = p; e[1::2] = (p + np.roll(p, -1, 0)) / 2; A, D, E = on(c + (e - c) * .60, 1.003), on(c + (e - c) * .925, .9985), on(e, .983); z = [(0, 1, 2 * n - 2, 2 * n - 1)] + [(i, i + 1, 2 * n - 2 - i, 2 * n - 1 - i) for i in range(1, n - 1)]
        Q = [A[list(f)] for f in z] + [np.array([a[i], b[i], b[(i + 1) % (2 * n)], a[(i + 1) % (2 * n)]]) for a, b in ((A, D), (D, E)) for i in range(2 * n)]; Q = np.array(Q); t = np.cross([.3, .9, .2], c); t /= np.linalg.norm(t); s = np.cross(c, t); m.append(Mesh(Q, np.stack([Q @ t, Q @ s], -1), mat, 0, 70.))
    return join(m)


@prop("football", (3.5, 12, 90), near=1, ground=False, ao=.10)
def football(q):
    """American football, 28 cm from tip to tip along Z: four panels of pebbled leather, laces on top, two half rings of white. It turns about its middle."""
    a, r = .1405, .0855; Z = (-1., -.985, -.94, -.86, -.735, -.545, -.36, -.18, 0., .18, .36, .545, .735, .86, .94, .985, 1.) if q == 0 else (-1., -.93, -.735, -.545, 0., .545, .735, .93, 1.) if q == 1 else (-1., -.7, 0., .7, 1.); R_ = lambda t: r * (1 - t * t) ** .62
    b = lathe([(R_(t), t * a) for t in Z], (24, 12, 7)[q], I["leather"], cap=False, S=70.).rx(90); c = b.P.mean(1); ring_ = (np.abs(c[:, 2]) > .545 * a) & (np.abs(c[:, 2]) < .735 * a) & (c[:, 1] > .0); b.M[ring_ & (q < 2)] = I["ballwhite"]; m = [b]; w = I["paper"]
    if q < 2: m.append(T([(0, R_(z / a) + .0012, z) for z in (-.054, -.027, 0, .027, .054)], .0030, q, w, 6))
    if q == 0:
        m += [T([(-.0125, R_(z / a) * np.cos(.146) + .0002, z), (-.0070, R_(z / a) + .0010, z), (.0070, R_(z / a) + .0010, z), (.0125, R_(z / a) * np.cos(.146) + .0002, z)], .0026, 0, w, 6) for z in np.linspace(-.049, .049, 8)]
        for k in range(4): s = [(np.array([np.sin(h) * (R_(t) + .0003), np.cos(h) * (R_(t) + .0003), t * a])) for t in Z[1:-1] for h in (np.pi / 2 * k - .008, np.pi / 2 * k + .008)]; g = Mesh([[s[2 * i], s[2 * i + 1], s[2 * i + 3], s[2 * i + 2]] for i in range(len(Z) - 3)], None, I["under"], 0, 60.); g = g if (face_normals(g.P)[0] * g.P.mean(1)).sum(1).mean() > 0 else g.flipped(); m.append(g)
    return join(m)


@prop("trainingcone", (5, 16, 40, 100), near=1, shade=.8)
def trainingcone(q):
    """Marker cone of soft plastic for the lawn, 23 cm high."""
    k = I["pvcorange"]; m = [L([(.066, .007), (.060, .012), (.0215, .218), (.0195, .226), (.0165, .228), (.0150, .225)], q, 20, k, cap=False), loft([rrect(.150, .150, .022, (3, 1, 1, 1)[q], y) for y in (0, .006)] + [rrect(.140, .140, .018, (3, 1, 1, 1)[q], .009)], k, top=True) if q < 3 else box(.15, .012, .15, 0, k)]
    if q < 2: m.append(L([(.0150, .225), (.0160, .205), (0, .200)][::-1], q, 12, I["under"], cap=False).flipped())
    return join(m)


@prop("minigoal", (9, 28, 70, 160), near=1, box=(1.24, .80, .68))
def minigoal(q):
    """Folding goal for a game on the lawn, 1.2 x 0.8 m; its mouth looks to the front."""
    w, n = I["ballwhite"], I["net"]; X, H, a, b = .60, .80, -.32, .32; r = .0135; k = lambda s: thin(s, r); m = [k(T(fillet([(-X, .014, a), (-X, H, a), (X, H, a), (X, .014, a)], .06, (4, 2, 1, 1)[q]), r, q, w, 9)), k(T(fillet([(-X, .014, a), (-X, .014, b), (X, .014, b), (X, .014, a)], .06, (4, 2, 1, 1)[q]), r, q, w, 9))]
    m += [k(T([(s * X, H - .10, a + .012), (s * X, .03, b - .02)], .009, q, w, 7)) for s in (-1, 1)]
    if q == 0: m += [L([(.019, -.022), (.021, -.018), (.021, .018), (.019, .022)], 0, 10, I["webbing"], cap=True).move(s * X, .05, a) for s in (-1, 1)] + [L([(.017, -.02), (.017, .02)], 0, 8, I["webbing"]).rx(90).move(s * X, .014, a + .05) for s in (-1, 1)]
    def net(p, uv): g = quad(*p, n, uv); return [g, g.flipped()]
    bow = lambda u, v: ((u - .5) * 2 * X, .02 + (H - .03) * v, b - .015 - (b - a - .03) * v ** 1.15 + .05 * np.sin(np.pi * u) * np.sin(np.pi * v)); g = grid(bow, (6, 3, 1, 1)[q], (6, 3, 1, 1)[q], n, uv=(3.4 * X, 1.80)); m += [g, g.flipped()]
    for s in (-1, 1): m += net([(s * X, .02, a), (s * X, .02, b - .02), (s * X, H - .10, a + .01), (s * X, H - .10, a + .01)], ((0, 0), (1.05, 0), (0, 1.16), (0, 1.16)))
    return join(m)


@prop("cornhole", (7, 22, 55, 130), near=2, shade=.9, box=(.61, .24, 1.20))
def cornhole(q):
    """Board of the game with the bean bags, 61 x 122 cm, coloured, on a frame of timber: the low edge looks to the player, the hole of 15 cm lies near the high one."""
    k, w, t = I["tintpaint"], I["teaknew"], I["teaknewdark"]; W, D, s0, r = .61, 1.22, .991, .076; e = .15; z = lambda s: -D / 2 + s; F = lambda x0, x1, a, b, mat=k, y=0.: quad((x0, y, z(a)), (x0, y, z(b)), (x1, y, z(b)), (x1, y, z(a)), mat, ((a, x0), (b, x0), (b, x1), (a, x1)))
    m = [F(-W / 2, W / 2, 0, s0 - e), F(-W / 2, W / 2, s0 + e, D), F(-W / 2, -e, s0 - e, s0 + e), F(e, W / 2, s0 - e, s0 + e)] if q < 3 else [F(-W / 2, W / 2, 0, D)]
    if q < 3:
        n = (32, 16, 8)[q]; a = np.arange(n) / n * 2 * np.pi; c = np.c_[np.cos(a), np.sin(a)]; o = c * (e / np.abs(c).max(1))[:, None]; P = lambda v, y=0.: (v[0], y, z(s0 + v[1])); g = [quad(P(c[i] * r), P(o[i]), P(o[(i + 1) % n]), P(c[(i + 1) % n] * r), k, tuple((v[1], v[0]) for v in (c[i] * r, o[i], o[(i + 1) % n], c[(i + 1) % n] * r))) for i in range(n)]; g = join(g); m.append(g if face_normals(g.P)[0][0, 1] > 0 else g.flipped())
        inn = lathe([(r, -.018), (r, 0)], n, w, cap=False).flipped().move(0, 0, z(s0)); m += [inn, lathe([(r + .02, -.10), (0, -.10)], 8, I["under"], cap=False).move(0, 0, z(s0))]
    if q < 2: m += [F(s * .155 - .013, s * .155 + .013, .0, s0 - e, I["white"], .0006) for s in (-1, 1)] + [F(s * (W / 2 - .012) - .006, s * (W / 2 - .012) + .006, .012, D - .012, I["white"], .0006) for s in (-1, 1)]
    m += [box(W, .010, D, 0, w, (0, -.0188, 0))] if q > 1 else [x for x in (box(.003, .018, D, 0, w, (s * (W / 2 - .0014), -.0182, 0)) for s in (-1, 1))] + [box(W, .018, .003, 0, w, (0, -.0182, s * (D / 2 - .0014))) for s in (-1, 1)] + [quad((-W / 2, -.0184, -D / 2), (W / 2, -.0184, -D / 2), (W / 2, -.0184, D / 2), (-W / 2, -.0184, D / 2), w)]
    m += [B(.038, .086, D - .004, q, w if s < 0 else t, (s * (W / 2 - .021), -.1045, 0), .003) for s in (-1, 1)] + [B(W - .08, .086, .038, q, w, (0, -.1045, s * (D / 2 - .021)), .003) for s in (-1, 1)]; th = 9.7; top = .106; o = [join(m).rx(-th).move(0, top + np.sin(np.radians(th)) * D / 2, 0)]
    zl, h = D / 2 - .10, .255; o += [B(.036, h, .085, q, t, (s * (W / 2 - .062), 0, zl), .003, foot=True) for s in (-1, 1)] + ([rod((-W / 2 + .05, .19, zl), (W / 2 - .05, .19, zl), .006, 6, I["zinc"])] if q == 0 else [])
    return join(o)


@prop("beanbag", (4, 13, 34, 70), near=1, shade=.5)
def beanbag(q):
    """Bag of stout canvas for that game, 15 cm square, coloured; the corn in it has settled to one side."""
    n = (8, 4, 2, 1)[q]; a = .076; g = lambda s: np.sign(s) * np.abs(s) ** .82
    def f(u, v, side): x, z = g(2 * u - 1), g(1 - 2 * v); e = max(0., (1 - x ** 4) * (1 - z ** 4)) ** .55; h = e * (.0165 + .0045 * x * .7 + .0030 * np.sin(5 * x + 2) * np.cos(4 * z)); k = 1 - .055 * (1 - e) * (abs(x * z) < .55); return (x * a * k, .0165 + h if side else .0165 - e * .0155, z * a * k)
    U = np.linspace(0, 1, n + 1); return join([field(lambda u, v: f(u, v, 1), U, U, I["tintfabric"], 70., (.15, .15)), field(lambda u, v: f(1 - u, v, 0), U, U, I["tintfabric"], 70., (.15, .15))])


# ---------------------------------------------------------------- bags and boxes
@functools.lru_cache(1)
def _duffel():
    def f(x, y, z):
        w = 1 + .16 * np.clip((.16 - y) / .16, 0, 1) - .10 * np.clip((y - .20) / .08, 0, 1); b = C.rbox(x, y + .012 * np.cos(x * 9), z / w, (0, .140, 0), (.272, .134, .132), .100); e = C.rbox(np.abs(x), y, z, (.262, .125, 0), (.030, .075, .085), .028); p = C.rbox(x, y, z, (0, .118, -.142), (.135, .070, .022), .020); return C.smin(C.smin(b, e, .012), p, .010) + .0022 * np.sin(x * 31 + 3 * np.sin(y * 19)) * np.sin(y * 23 + z * 17)
    return C.levels(f, (-.34, -.02, -.20), (.34, .32, .20), .010, [(1100, .003), (340, .008), (100, .02)], I["tintfabric"], uv=1.)
@prop("gymbag", (6, 18, 45), near=1, shade=.9)
def gymbag(q):
    """Sports bag, 57 x 29 x 28 cm, coloured, its two handles held together, the shoulder strap on the ground."""
    k = I["webbing"]; m = [_duffel()[min(q, 2)]]; flat = lambda p, r, n: tube(p, r, n, k, flat=(1., .17), cap=False)
    if q < 2: m += [flat(spline([(-.135, .015, s * .137), (-.137, .13, s * .153), (-.130, .235, s * .113), (-.095, .335, s * .030), (0, .362, s * .010), (.095, .335, s * .030), (.130, .235, s * .113), (.137, .13, s * .153), (.135, .015, s * .137)], 4 if q == 0 else 1), .019, 8 if q == 0 else 4) for s in (-1, 1)]
    if q == 0: m += [T([(0, .335, 0), (0, .388, 0)], .024, 0, k, 10).rz(90).move(.36, .358, 0), T(spline([(-.235, .262, .004), (-.12, .2795, .004), (0, .2815, .004), (.12, .2795, .004), (.235, .262, .004)], 4), .0032, 0, I["under"], 5, cap=False), B(.012, .007, .030, 0, I["steel"], (.20, .270, .004), .002), T(spline([(.285, .16, .03), (.335, .10, .06), (.350, .010, .11), (.22, .006, .235), (.02, .006, .262), (-.20, .006, .238), (-.338, .010, .13), (-.330, .10, .06), (-.285, .16, .03)], 5), .015, 0, k, 6, flat=(.22, 1.), cap=False)]
    return join(m)


@prop("cooler", (6, 20, 50, 110), near=2, shade=1., box=(.62, .40, .38))
def cooler(q):
    """Box that keeps drinks cold, 62 x 37 x 40 cm, coloured, with a pale lid and two handles."""
    t, w, k = I["tintplastic"], I["ballwhite"], I["rubber"]; n = (4, 2, 1, 1)[q]; O = lambda e, y, r=.035: rrect(.60 - 2 * e, .355 - 2 * e, max(.008, r - e), n, y); m = [loft([O(.030, .012), O(.022, .020), O(.004, .285), O(.0, .310), O(.010, .312)] if q == 0 else [O(.026, .012), O(0, .312)], t), loft([O(-.010, .310), O(-.012, .322), O(-.012, .368), O(-.004, .380), O(.020, .384)] if q == 0 else [O(-.011, .310), O(-.011, .372), O(.012, .384)], w, top=True)]
    if q < 3: m += [B(.03, .013, .30, q, k, (s * .20, 0, 0), .003) for s in (-1, 1)]
    if q < 2: m += [T(fillet([(s * .302, .225, -.075), (s * .345, .215, -.080), (s * .345, .215, .080), (s * .302, .225, .075)], .025, 4), .0105, q, k, 8) for s in (-1, 1)] + [B(.075, .055, .016, q, k, (0, .285, -.186), .005), B(.45, .006, .006, q, t, (0, .24, -.1785), .002)]
    if q == 0: m += [L([(.020, 0), (.020, .010), (.012, .014), (.012, .022), (0, .022)], 0, 12, k, cap=False).rz(-90).move(.292, .050, .07)] + [L([(.045, .3842), (.045, .3850), (.038, .3795), (0, .3790)], 0, 18, w, cap=False).move(x, 0, .0) for x in (-.17, .17)]
    return join(m)


# ---------------------------------------------------------------- blankets
def _tartan(w, l, q):
    """Steps across a woven check of 25 cm and what stands in each: 2 dark band, 0 field, 1 pale line."""
    s = ((.085, 2), (.066, 0), (.011, 1), (.088, 0)) if q == 0 else ((.085, 2), (.165, 0)); return [([0.] + list(np.cumsum([d for _ in range(int(round(n / .25))) for d, _ in s]) / n), [c for _ in range(int(round(n / .25))) for _, c in s]) for n in (w, l)]


@prop("blanket", (7, 24, 60, 130), near=1, press=(.72, .96))
def blanket(q):
    """Woven blanket for a picnic, 1.5 x 2 m, in a check of its colour with pale lines, spread by hand: it lies in soft folds, its fringe toward the front and the back."""
    W, D = 1.5, 2.; g = np.random.default_rng(8); F = [(g.uniform(-.55, .55), g.uniform(-.75, .75), g.uniform(0, np.pi), g.uniform(.012, .024), g.uniform(.060, .095), g.uniform(.25, .55)) for _ in range(7)]
    def f(u, v):
        x, z = (u - .5) * W, (.5 - v) * D; e = min(u, 1 - u) * W, min(v, 1 - v) * D; h = .0100 + .0035 * np.sin(4.1 * x + 1) * np.cos(3.3 * z) + .0025 * np.sin(8.3 * z + 2 * x)
        for a, b, t, k, s, l in F: p, r = (x - a) * np.cos(t) + (z - b) * np.sin(t), (z - b) * np.cos(t) - (x - a) * np.sin(t); h += k * np.exp(-(p / s) ** 2 - (r / l) ** 2)
        return x + .014 * np.sin(2.3 * z + 1.2) * (abs(2 * u - 1) ** 2), .002 + (h - .002) * min(1., min(e) / .07), z + .012 * np.sin(2.9 * x + .4) * (abs(2 * v - 1) ** 2)
    if q > 1: n = (4, 1)[q - 2]; return grid(lambda u, v: np.array(f(u, v)) + [0, .006, 0], n, n + (n > 1) * 2, I["tintmid"], uv=(W, D))
    (U, cu), (V, cv) = _tartan(W, D, q); K = [[I["tintfabric"], I["woolcream"], I["tintmid"]], [I["woolcream"], I["woolcream"], I["tintfabric"]], [I["tintmid"], I["tintfabric"], I["tintdark"]]]; m = [field(f, U, V, 0, 70., (W, D), lambda i, j: K[cu[i]][cv[j]])]
    if q == 0:
        P, M_ = [], []                                                                # fringe
        for e in (0, 1):
            for i in range(66): u = (i + .5) / 66; a = np.array(f(u, e)); s = 1 if e == 0 else -1; t = np.array([g.normal(0, .009), 0, s * g.uniform(.036, .048)]); b = np.array([.0042, 0, 0]); p = [a - b + [0, .001, 0], a + b + [0, .001, 0], a + t + b * .7 + [0, .0015 - a[1] * .5, 0], a + t - b * .7 + [0, .0015 - a[1] * .5, 0]]; P.append(p if s < 0 else p[::-1]); M_.append(I["woolcream"] if i % 5 in (1, 2) else I["tintmid"])
        r = Mesh(P, None, M_, 0, 30.); up = face_normals(r.P)[0][:, 1] < 0; r.P[up] = r.P[up][:, [1, 0, 3, 2]]; m.append(r)
    return join(m)


@prop("picnic", (4.5, 14, 40, 90), near=1, shade=.6)
def picnic(q):
    """What stands in the middle of a picnic blanket, on 95 x 75 cm: a wicker basket with bread and a coloured cloth, a crate of fruit, lemonade, a flask, paper cups, a board with sandwiches."""
    wk, tl = I["wicker"], I["teaknew"]; n = (5, 2, 1, 1)[q]; m = []; b = []
    ring_ = lambda w, d, y, e=0.: rrect(w - 2 * e, d - 2 * e, .07, n, y); O = [(.315, .215, 0), (.355, .250, .06), (.385, .275, .14), (.395, .285, .205)] if q < 2 else [(.33, .23, 0), (.395, .285, .205)]
    b.append(loft([ring_(*o) for o in O], wk, S=70.))
    if q < 2: b += [loft([ring_(w, d, y, .012) for w, d, y in O[1:]], wk, S=70.).flipped(), lid(ring_(.355, .250, .062, .012), I["cardboard"]), T(ring_(.395, .285, .207, .004), .0105, q, wk, 6, closed=True), T(spline([(-.190, .19, 0), (-.186, .30, 0), (-.110, .395, 0), (0, .420, 0), (.110, .395, 0), (.186, .30, 0), (.190, .19, 0)], 4 if q == 0 else 1), .0115, q, wk, 6)]
    else: b.append(lid(ring_(.395, .285, .20, .0), I["cardboard"]))
    if q == 0:
        b += [T(ring_(.365, .260, .085, -.004), .0065, 0, wk, 5, closed=True), join([T([(0, -.19, 0), (0, -.17, 0), (0, 0, 0), (0, .17, 0), (0, .19, 0)], (.012, .027, .032, .027, .010), 0, I["bread"], 10)]).rx(64).ry(38).move(.03, .215, .02)]
        b += [field(lambda u, v: ((u - .5) * .25 * (1 + .1 * np.sin(5 * v)), .222 + .018 * np.sin(np.pi * min(v * 1.6, 1.)) - max(0., .58 - v) * .30 + .006 * np.sin(u * 17), -.160 + .02 * np.sin(u * 15 + 1) * max(0., .7 - v) + max(0., v - .52) * .33), np.linspace(0, 1, 11), (0, .15, .3, .45, .58, .72, .86, 1.), I["tintfabric"], 60., (.25, .3), lambda i, j: I["tintfabric"] if (i + j) % 2 else I["woolcream"])]; b.append(b[-1].flipped().move(0, -.0015, .001))
    m.append(join(b).ry(-24).move(-.255, 0, -.13)); c = []; g = np.random.default_rng(6)            # the basket; then the crate of fruit
    if q < 2: c += [B(.34, .040, .010, q, tl, (0, y, s * .115), .002) for s in (-1, 1) for y in (.012, .062)] + [B(.010, .040, .22, q, tl, (s * .165, y, 0), .002) for s in (-1, 1) for y in (.012, .062)] + [B(.024, .105, .024, q, I["teaknewdark"], (s * .150, 0, r * .100), .002) for s in (-1, 1) for r in (-1, 1)] + [box(.33, .008, .23, 0, I["teaknewdark"], (0, .008, 0))]
    else: c.append(box(.34, .10, .24, 0, tl))
    if q < 2: c += [fruit(r, q, I[k], i).rx(g.uniform(-25, 25)).rz(g.uniform(-25, 25)).move(x + g.uniform(-.006, .006), y, z + g.uniform(-.006, .006)) for i, (x, z, y, k, r) in enumerate([(-.118, -.068, .062, "fruitred", .038), (-.040, -.070, .060, "fruitred", .037), (.040, -.066, .062, "fruitorange", .039), (.118, -.068, .062, "fruitorange", .038), (-.118, .010, .062, "fruitgreen", .037), (-.040, .008, .060, "fruitred", .037), (.040, .010, .062, "fruitorange", .038), (.118, .010, .062, "fruitgreen", .037), (-.080, .076, .061, "fruitgreen", .036), (0, .076, .062, "fruitgreen", .037), (.082, .076, .062, "fruitorange", .038), (-.078, -.028, .118, "fruitred", .037), (.004, -.030, .117, "fruitgreen", .036), (.080, -.028, .119, "fruitorange", .038)])]
    else: c.append(box(.31, .035, .21, 0, I["fruitorange"], (0, .10, 0)))
    m.append(join(c).ry(17).move(.235, 0, -.215)); gl = lambda q_: join([L([(.030, 0), (.034, .004), (.034, .135), (.030, .160), (.0145, .195), (.0135, .225)], q_, 16, I["drink"], cap=False), L([(.0150, .224), (.0158, .227), (.0158, .240), (.0130, .243), (0, .243)], q_, 12, I["fruitred"], cap=False), L([(.0345, .045), (.0345, .115)], q_, 16, I["paper"], cap=False)])
    if q < 3: m += [gl(q).move(.02, 0, -.275), gl(q).ry(50).move(-.055, 0, -.330), bottle(min(q, 2)).mat(I["steel"]).move(.435, 0, .02)]
    if q < 2: m += [cup(q).ry(40 * i).move(x, 0, z) for i, (x, z) in enumerate(((.07, .05), (.16, .105), (-.02, .17)))]
    s = [prism([(-.075, -.055), (.075, -.055), (0, .062)], .014, I["bread"], .003 if q == 0 else 0).rx(90).move(0, .007 + .021 * i, 0) for i in (0, 1)] + [prism([(-.078, -.057), (.078, -.057), (0, .066)], .008, I["leaf"], 0).rx(90).move(0, .0175, 0)] if q < 2 else [box(.13, .035, .10, 0, I["bread"])]; s = join(s)
    if q < 3: m.append(join([B(.33, .014, .20, q, I["teaknew"], (0, 0, 0), .004)] + [s.ry(a).move(x, .014, z) for a, x, z in ((20, -.085, -.025), (185, .005, .035), (30, .095, -.02))]).ry(8).move(.31, 0, .245))
    if q == 0: m += [box(.115, .012, .115, .001, I["paper"], (0, 0, 0)).ry(12 + 3 * i).move(-.33, .012 * i, .20) for i in range(2)]
    return join(m)


# ---------------------------------------------------------------- where people come together
def tablecloth(w, d, h, q, mat, seed=5):
    """Cloth over a table w x d x h down to the ground: folds that grow toward the hem and a soft horn at every corner."""
    g = np.random.default_rng(seed); nl, nd, nc = ((24, 10, 5), (12, 5, 3), (4, 2, 1), (1, 1, 1))[q]; V = ((0, .035, .14, .34, .60, .83, 1.), (0, .05, .45, 1.), (0, 1.), (0, 1.))[q]; r = .016; X, Z = w / 2, d / 2; st = []; run = 0.
    for i, (l, n, k) in enumerate(((d, (1, 0), nd), (w, (0, -1), nl), (d, (-1, 0), nd), (w, (0, 1), nl))):   # +X, front, -X, back; each followed by the corner behind it
        t = (n[1], -n[0]); a0 = np.arctan2(-n[1], n[0]); s = np.linspace(-l / 2 + r, l / 2 - r, k + 1); base = np.array([n[0] * X, n[1] * Z])
        for j, v in enumerate(s): st.append((base + np.array(t) * v, n, 0., run + v + l / 2))
        run += l; c = base - np.array(n) * r + np.array(t) * (l / 2 - r)
        for a in np.linspace(0, np.pi / 2, nc + 2)[1:-1]: u = (np.cos(a0 + a), -np.sin(a0 + a)); st.append((c + np.array(u) * r, u, np.sin(2 * a) ** 1.5, run))
    lam, ph, am = g.uniform(.16, .46, 5), g.uniform(0, 6.28, 5), (.0055, .0060, .0045, .0050, .0040); fold = np.array([sum(a * np.sin(6.283 * s / l + p) for a, l, p in zip(am, lam, ph)) for *_, s in st]); O = []
    if q > 1: fold = fold * 0
    for v in V: O.append([(b[0] + n[0] * (.004 + .030 * v ** 1.4 + (fold[i] * 1.7 - .004) * v ** 1.2 + .030 * c * v ** .8), h - .006 * (v > 0) - (h - .005) * v, b[1] + n[1] * (.004 + .030 * v ** 1.4 + (fold[i] * 1.7 - .004) * v ** 1.2 + .030 * c * v ** .8)) for i, (b, n, c, _) in enumerate(st)])
    t = [(b[0] - n[0] * .010, h + .003, b[1] - n[1] * .010) for b, n, *_ in st]; return join([loft([*O[::-1], t], mat, S=75.), lid(t, mat)])


@prop("clubtable", (8, 25, 65, 150), near=2, shade=1.1, box=(1.90, .75, .84))
def clubtable(q):
    """Folding table 183 x 76 x 74 cm under a coloured cloth that reaches the ground; on it leaflets, a clipboard with a pen, a bowl of sweets and a card WELCOME · JOIN US. Whoever comes up stands at the front, whoever gives information behind it."""
    y = .749; m = [tablecloth(1.83, .76, .742, q, I["tintfabric"])]
    if q > 2: return join(m + [box(1.2, .03, .3, 0, I["paper"], (0, .745, 0))])
    flat = lambda s, x, z, a, up=0.: s.rx(90).move(0, 0, -.14).ry(a).move(x, y + up, z); pap = lambda h: B(.214, h, .277, q, I["paper"], (0, 0, 0), .0006); lay = lambda h, x, z, a: pap(h).ry(a).move(x, y, z)
    for x, z, a, h, band, w in ((-.70, -.10, 6, .016, "signgreen", "hvol"), (-.43, -.13, -4, .010, "signblue", "joinus")): m += [lay(h, x, z, a), flat(leaflet(.216, .279, band, w), x, z, a, h + .0006)]
    if q < 2: m += [flat(leaflet(.216, .279, "signblue", "joinus"), -.40, .16, 24, .0012), lay(.0008, -.40, .16, 24)]
    c = [B(.228, .004, .318, q, I["cardboard"], (0, 0, 0), .001)] + ([box(.212, .0012, .276, 0, I["paper"], (0, .004, -.012 + .02)), panel(.205, .26, I["signpaper"], (0, 0, 0), R["lines"]).rx(90).move(0, .0056, -.122), B(.095, .010, .022, q, I["steel"], (0, .004, .140), .003), T([(-.03, .0165, .150), (.03, .0165, .150)], .0035, q, I["steel"], 6)] if q < 2 else []); m.append(join(c).ry(-9).move(.28, y, -.13))
    if q == 0: m += [T([(0, 0, -.068), (0, 0, .060)], .0042, 0, I["bookblue"], 7).ry(38).move(.375, y + .010, -.10), T([(0, 0, -.074), (0, 0, -.068)], .0024, 0, I["liner"], 6).ry(38).move(.375, y + .010, -.10)]
    b = [L([(.040, 0), (.046, .003), (.078, .030), (.098, .062), (.102, .074), (.098, .075), (.093, .062), (.072, .034), (0, .026)], q, 24, I["ceramic"], cap=False)]; g = np.random.default_rng(3); cols = ("fruitred", "bookblue", "fruitorange", "bookgreen", "drink", "ceramic")
    for i in range((26, 9, 0)[q]): a, r = i * 2.4, .076 * ((i + .5) / 26) ** .5 if q == 0 else .06 * ((i + .5) / 9) ** .5; s = (1, 1.7)[q]; b.append(box(.030 * s, .013 * s, .015 * s, .004 if q == 0 else 0, I[cols[i % 6]]).rx(g.uniform(-30, 30)).rz(g.uniform(-30, 30)).ry(g.uniform(0, 360)).move(r * np.cos(a), .052 + .016 * (1 - r / .08) + g.uniform(0, .010), r * np.sin(a)))
    if q > 1: b.append(lathe([(.09, .060), (0, .075)], 6, I["fruitorange"], cap=False))
    m.append(join(b).move(.66, y, -.06)); W, H = .30, .215; f = R["blank"]; u = lambda k, w, h, at, mat="signnavy": panel(w, h, I[mat], (0, at, 0), R[k])
    p = [panel(W, .076, I["signpaper"], (0, 0, 0), f), panel(W, H - .076, I["signnavy"], (0, .076, 0), f), panel(.272, .272 * 34 / 230, I["signnavy"], (0, .124, -.0006), R["welcome"]), panel(.186, .186 * 30 / 120, I["signpaper"], (0, .015, -.0006), R["joinus"])] if q < 2 else [panel(W, .076, I["signpaper"], (0, 0, 0), f), panel(W, H - .076, I["signnavy"], (0, .076, 0), R["welcome"])]
    p = join(p); s = join([p, box(W, H, .0015, 0, I["paper"], (0, 0, .0012))]).rx(13).move(0, 0, -.052); m.append(join([s, box(W, H, .0015, 0, I["paper"], (0, 0, 0)).rx(-13).move(0, 0, .052)]).ry(-5).move(-.06, y, .10))
    return join(m)


@prop("popup", (12, 38, 95, 260), near=2, proxy=1, solid=[(s * 1.475, 0, r * 1.475, .10, 2.05, .10) for s in (-1, 1) for r in (-1, 1)])
def popup(q):
    """Pop-up tent, 3.05 m square: coloured roof of cloth with a valance, eaves at 2.1 m, top at 3.15 m, folding frame of light metal; weights on its feet."""
    al, k = I["aluminium"], I["tintcloth"]; a, y0, y1, x = 1.525, 2.10, 3.15, 1.475; m = []; nu, nv = ((8, 6), (4, 3), (2, 1), (1, 1))[q]; ys = lambda v: y0 + (y1 - y0) * (.94 * v + .06 * v * v); sag = lambda u, v: .040 * np.sin(np.pi * u) * (1 - v) + .045 * np.sin(np.pi * u) * np.sin(np.pi * v)
    roof = lambda u, v, d=0.: ((.5 - u) * 2 * a * (1 - v), ys(v) - sag(u, v) + d, -a * (1 - v)); val = lambda u, w: ((.5 - u) * 2 * a * 1.004, y0 - sag(u, 0) - .27 * (1 - w) + (.012 * np.cos(u * 6.283 * 6) if w == 0 else 0), -a - .006 - .010 * (1 - w) * np.sin(u * 40)); U = np.linspace(0, 1, nu + 1); V = np.linspace(0, 1, nv + 1); W = np.linspace(0, 1, (25, 9, 3, 2)[q]); up = lambda i: 1. if i < 3 else 0
    f = [field(roof, U, V, k, 25., (3., 1.8)), field(lambda u, v: roof(1 - u, v, -.006), U, V, k, 25., (3., 1.8))]; e = field(val, W, (0, 1), k, 40., (3.05, .27)); f += [e, e.flipped().move(0, 0, .002)]
    if q < 2:                                                                       # the folding lattice under the eaves of one side, and the arm to the top
        for s in (0, 1):
            for p, r in (((x - x * s, 1.62), (x - x * (s + 1), 2.00)), ((x - x * s, 2.00), (x - x * (s + 1), 1.62))): f.append(slat((p[0], p[1], -x + .012 * (1 if p[1] > 1.8 else -1)), (r[0], r[1], -x + .012 * (1 if p[1] > 1.8 else -1)), .012, .024, q, al, (0, 1, 0), .002))
    if q < 3: f += [thin(T([(x, 2.05, -x), (x * .5, 2.60, -x * .5), (.02, y1 - .16, -.02)], .011, q, al, 5), .011)] if q < 2 else []
    m += [join(f).ry(90 * i) for i in range(4)]
    for s in (-1, 1):
        for r in (-1, 1):
            if q > 1: m.append(thin(box(.045, 2.08, .045, 0, al, (s * x, 0, r * x)), .022)); continue
            m += [B(.028, 1.10, .028, q, al, (s * x, .0, r * x), .003), B(.040, 1.12, .040, q, al, (s * x, .98, r * x), .004), B(.13, .006, .13, q, al, (s * x, 0, r * x), .001), B(.052, .07, .052, q, I["rubber"], (s * x, .97, r * x), .006), B(.054, .06, .054, q, I["rubber"], (s * x, 1.99, r * x), .006), B(.052, .06, .052, q, I["rubber"], (s * x, 1.60, r * x), .006)]
            m.append(L([(.045, .007), (.128, .007), (.138, .015), (.138, .055), (.128, .064), (.030, .064)], q, 20, I["rubber"], cap=False).move(s * x, 0, r * x) if q == 0 else lathe([(.135, 0), (.135, .06), (0, .064)], 8, I["rubber"], cap=False).move(s * x, 0, r * x))
    if q < 2: m += [L([(.020, y1 - .34), (.020, y1 - .03)], q, 10, al), L([(.045, y1 - .012), (.040, y1 + .012), (.012, y1 + .020), (0, y1 + .020)], q, 12, I["rubber"], cap=False)]
    return join(m)


@prop("speaker", (5, 16, 45, 110), near=2, shade=.75, box=(.35, .64, .33))
def speaker(q):
    """Portable loudspeaker, 35 x 33 x 65 cm: moulded cabinet that narrows toward its back, steel grille, a handle on top, knobs behind."""
    k, g = I["rubber"], I["perfblack"]; n = (4, 2, 1, 1)[q]
    def ring_(e, y): p = rrect(.35 - 2 * e, .33 - 2 * e, .042, n, y); p[:, 0] *= np.interp(p[:, 2], [-.165, .165], [1., .72]); return p
    m = [loft([ring_(.012, .014), ring_(0, .028), ring_(0, .612), ring_(.010, .630), ring_(.030, .638)] if q == 0 else [ring_(0, .012 if q < 2 else 0), ring_(0, .615), ring_(.025, .638)], k, top=True)]
    if q < 3: w, h, y = .300, .565, .036; m.append(grid(lambda u, v: ((.5 - u) * w, y + h * v, -.1655 - .013 * np.sin(np.pi * u) * min(1., 5 * v, 5 * (1 - v)) - .002), (8, 3, 1)[q], (4, 2, 1)[q] if q else 6, g, uv=(w, h)))
    if q < 2: m += [T(fillet([(-w / 2, y, -.166), (w / 2, y, -.166), (w / 2, y + h, -.166), (-w / 2, y + h, -.166)], .02, 3, closed=True), .0062, q, k, 6, closed=True), box(.150, .003, .060, 0, I["under"], (0, .6365, 0)), T(fillet([(-.066, .632, 0), (-.060, .664, 0), (.060, .664, 0), (.066, .632, 0)], .018, 3), .0115, q, k, 8), box(.165, .21, .006, .002 if q == 0 else 0, I["liner"], (0, .37, .165)), panel(.052, .012, I["signblack"], (0, .085, -.1815), R["blank"])]
    if q == 0:
        m += [L([(.0125, 0), (.0125, .010), (.010, .014), (0, .014)], 0, 12, I["ballwhite" if i == 0 else "rubber"], cap=False).rx(90).move(x, .535, .171) for i, x in enumerate((-.050, 0, .050))] + [L([(.012, 0), (.012, .003), (.007, .003), (.007, .001), (0, .001)], 0, 12, I["steel"], cap=False).rx(90).move(x, .425, .171) for x in (-.045, 0, .045)] + [panel(.12, .035, I["signblack"], (0, .465, .1718), R["lines"], back=True)]
        m += [L([(.016, 0), (.014, .014), (.0, .014)], 0, 8, I["under"], cap=False).move(x, .0, z) for x, z in ((-.12, -.11), (.12, -.11), (-.08, .11), (.08, .11))] + [box(.004, .08, .11, .0, I["under"], (s * .148, .34, .02)).ry(s * -8.5) for s in (-1, 1)]
    return join(m)


@prop("flipchart", (8, 25, 60, 130), near=2, shade=.6, box=(.80, 1.8, .50))
def flipchart(q):
    """Easel with a pad of large paper for a class outdoors, 1.9 m high. Somebody has drawn how water goes round: sun, cloud, rain, hills, a river, and the arrows upward."""
    al = I["aluminium"]; tilt = 7.; s = np.sin(np.radians(tilt)); m = [thin(T([(e * .40, .0, -.235), (e * .235, 1.88, -.235 + 1.88 * s)], .0135, q, al, 7), .0135) for e in (-1, 1)] + [thin(T([(0, 0, .52), (0, 1.80, -.235 + 1.80 * s + .035)], .0135, q, al, 7), .0135)]; W, H, y = .70, .98, .84; b = [B(W, H, .018, q, I["ballwhite"], (0, 0, .004), .004), box(W - .05, H - .06, .010, 0, I["paper"], (0, .015, -.0065))]
    if q < 2: b += [B(W - .02, .042, .026, q, al, (0, H - .046, -.010), .004), B(.52, .010, .055, q, al, (0, -.006, -.030), .003), box(.52, .020, .004, 0, al, (0, -.006, -.058))] + [rod((x, .011, -.034), (x + .115, .011, -.036 - .008 * i), .0062, 7 if q == 0 else 4, I[c]) for i, (x, c) in enumerate(((-.22, "liner"), (-.07, "bookblue"), (.09, "fruitred")))]
    if q < 3:
        g = np.random.default_rng(2); X = lambda p: [(-u * .60 + .30, v * .80 + .06) for u, v in p]; w = (.0075, .010, .018)[q]; arc = lambda cx, cy, r, a0, a1, n: [(cx + r * np.cos(t), cy + r * np.sin(t) * .80) for t in np.linspace(a0, a1, n)]; J = lambda p: [(a + g.normal(0, .003), b_ + g.normal(0, .003)) for a, b_ in p]; n = (3, 1, 1)[q]; D = []
        D.append(("fruitorange", arc(.16, .84, .075, 0, 6.35, 5 * n + 4))); D += [("fruitorange", [(.16 + .10 * np.cos(t), .84 + .080 * np.sin(t)), (.16 + .145 * np.cos(t), .84 + .116 * np.sin(t))]) for t in np.arange(8) * np.pi / 4 + .2] if q < 2 else []
        D.append(("liner", J(arc(.62, .82, .055, 2.2, 4.9, 3 * n + 1) + arc(.70, .775, .001, 0, 1, 1) + arc(.86, .82, .055, -1.6, 1.0, 3 * n + 1) + arc(.77, .87, .070, .3, 2.6, 3 * n + 1) + arc(.67, .86, .055, .9, 2.6, 2 * n + 1)))); D += [("bookblue", [(.62 + .055 * i, .70 - .02 * (i % 2)), (.60 + .055 * i, .61 - .02 * (i % 2))]) for i in range(5 if q < 2 else 3)]
        D.append(("liner", J([(.98, .47), (.86, .60), (.78, .50), (.68, .585), (.55, .40), (.44, .34)]))); D.append(("bookgreen", J([(.02, .30), (.15, .325), (.30, .31), (.44, .34)]))); D.append(("bookblue", spline([(.74, .52), (.70, .45), (.76, .38), (.62, .30), (.55, .22), (.40, .17)], n)))
        D += [("bookblue", spline([(.04 + .02 * i, .17 - .05 * i), (.14 + .02 * i, .19 - .05 * i), (.24, .165 - .05 * i), (.36 - .01 * i, .185 - .05 * i), (.46 - .02 * i, .165 - .05 * i)], n)) for i in range(3 if q < 2 else 1)]; D += [("fruitred", spline([(x, .22), (x + .02, .30), (x - .015, .38), (x + .005, .46)], n)) for x in (.17, .30)] + [("fruitred", [(x - .028, .425), (x + .005, .47), (x + .034, .42)]) for x in (.17, .30)] if q < 2 else []
        b += [ribbon(X(p), w, I[c]).move(0, 0, -.0125 - .0001 * i) for i, (c, p) in enumerate(D)] + ([ribbon(X([(.62 + .07 * i, .955 - .0), (.665 + .07 * i, .955)]), .010, I["liner"]).move(0, 0, -.0125) for i in range(4)] if q == 0 else [])
    return join(m + [join(b).rx(tilt).move(0, y, -.262 + y * s)])


@prop("coffeecart", (9, 28, 75, 190), near=2, proxy=1, shade=1.7, box=(1.86, 1.02, .82), solid=[(-.02, 1.0, .19, .06, 1.1, .06)])
def coffeecart(q):
    """Coffee cart: a body of boards with a counter on two spoked wheels, espresso machine and grinder, cups, a dome with muffins, a coloured parasol, and the words COFFEE · TEA. Guests stand at the front, whoever makes the coffee behind it. 1.9 x 0.8 m, parasol 2.5 m wide."""
    st, wd, wa, bl = I["steel"], I["teaknew"], I["teaknewdark"], I["black"]; W, D = 1.56, .62; m = []; x0, x1 = -W / 2, W / 2; y0, y1 = .30, .90; g = np.random.default_rng(7)
    if q < 2:                                                                       # corner posts, frame, boards all round
        m += [B(.036, y1 - .02, .036, q, bl, (s * (W / 2 - .018), .02, r * (D / 2 - .018)), .003) for s in (1,) for r in (-1, 1)] + [B(.036, y1 - y0, .036, q, bl, (-W / 2 + .018, y0, r * (D / 2 - .018)), .003) for r in (-1, 1)] + [L([(.026, 0), (.026, .012), (.014, .020)], q, 10, I["rubber"]).move(W / 2 - .018, 0, r * (D / 2 - .018)) for r in (-1, 1)]
        m += [B(W, .036, .030, q, bl, (0, y, s * (D / 2 - .015)), .003) for s in (-1, 1) for y in (y0, y1 - .036)] + [B(.030, .036, D, q, bl, (s * (W / 2 - .015), y, 0), .003) for s in (-1, 1) for y in (y0, y1 - .036)]; n = 5 if q == 0 else 1; h = (y1 - y0 - .072) / n
        for i in range(n): c = I[("teaknew", "teakdark", "teaknew", "teaknewdark", "teaknew")[i]]; m += [B(W - .07, h - .004 * (q == 0), .016, q, c, (0, y0 + .036 + h * i, s * (D / 2 - .016)), .002) for s in (-1, 1)] + [B(.016, h - .004 * (q == 0), D - .06, q, c, (s * (W / 2 - .016), y0 + .036 + h * i, 0), .002) for s in (-1, 1)]
        m.append(box(W - .02, .004, D - .02, 0, I["under"], (0, y0 + .02, 0)))
    else: m += [box(W, y1 - y0, D, 0, wd, (0, y0, 0))] + [box(.04, y0, D * .9, 0, bl, (W / 2 - .02, 0, 0))]
    m += [B(W + .30, .038, D + .20, q, wd, (.06, y1, 0), .008), B(W + .27, .004, D + .17, q, wa, (.06, y1 - .004, 0), 0)] if q < 3 else [box(W + .30, .04, D + .20, 0, wd, (.06, y1, 0))]; ty = y1 + .038
    for s in (-1, 1):                                                               # wheels with wooden spokes
        c = np.array([-.42, .315, s * (D / 2 + .055)]); r = .315; w = [L([(r - .030, -.017), (r - .004, -.018), (r, -.012), (r, .012), (r - .004, .018), (r - .030, .017)], q, 28, bl, cap=False), L([(r - .030, .017), (r - .030, -.017)], q, 28, wa, cap=False), L([(.048, -.034), (.052, -.028), (.052, .028), (.048, .034), (.020, .042), (0, .042)], q, 14, bl)] if q < 3 else [L([(r, -.015), (r, .015), (0, .015)], 2, 8, bl)]; n = (12, 8, 6, 0)[q]; w += [thin(T([(.045 * np.cos(t), 0, .045 * np.sin(t)), ((r - .025) * np.cos(t), 0, (r - .025) * np.sin(t))], .0095, q, wa, 6, cap=False), .0095) for t in np.arange(n) * 2 * np.pi / max(1, n)]
        m.append(join(w).rx(90 * s).move(*c))
    if q < 2: m += [rod((-.42, .315, -D / 2 - .02), (-.42, .315, D / 2 + .02), .014, 8, bl), T(fillet([(W / 2 - .02, .80, -.22), (W / 2 + .30, .86, -.22), (W / 2 + .30, .86, .22), (W / 2 - .02, .80, .22)], .06, 4), .014, q, bl, 9)]
    b, u, v = R["blank"], .62, .62 * 30 / 190; m += [panel(u, v, I["signcream"], (.33, .60, -D / 2 - .0285), R["coffeetea"]), panel(u, .055, I["signcream"], (.33, .60 - .055, -D / 2 - .0285), b), panel(u, .055, I["signcream"], (.33, .60 + v, -D / 2 - .0285), b)] if q < 3 else []; m += [B(u + .03, v + .14, .018, q, bl, (.33, .60 - .070, -D / 2 - .018), .004)] if q < 2 else []
    # the machine: its steel back to the guests, the groups to the other side
    e = [B(.60, .30, .36, q, st, (0, .075, .0), .020), B(.58, .085, .34, q, bl, (0, .0, 0), .006), B(.62, .016, .38, q, bl, (0, .375, 0), .005)]
    if q < 2: e += [T(fillet([(-.29, .40, -.17), (.29, .40, -.17), (.29, .40, .17), (-.29, .40, .17)], .04, 3, closed=True), .006, q, st, 6, closed=True)] + [rod((x, .39, z), (x, .40, z), .005, 5, st) for x in (-.27, .27) for z in (-.16, .16)] + [B(.52, .05, .11, q, st, (0, .235, .215), .012), B(.54, .020, .15, q, bl, (0, .060, .235), .004)] + [L([(.036, 0), (.040, .010), (.040, .045), (.030, .055)], q, 14, st).move(x, .185, .235) for x in (-.15, .15)] + [T([(x, .20, .27), (x, .19, .40)], .013, q, bl, 7) for x in (-.15, .15)] + [T(spline([(s * .265, .25, .20), (s * .285, .24, .27), (s * .29, .10, .30)], 3), .0055, q, st, 6) for s in (-1, 1)]
    if q == 0: e += [grid(lambda a, c: ((.5 - a) * .46, .13 + .19 * c, -.1815 - .010 * np.sin(np.pi * a) * np.sin(np.pi * c)), 8, 4, I["chrome"], uv=(.46, .19))] + [join([lathe([(.030, 0), (.036, .052), (.028, .006), (0, .006)], 10, I["ceramic"], cap=False), T([(.034, .042, 0), (.052, .036, 0), (.050, .018, 0), (.031, .014, 0)], .0035, 0, I["ceramic"], 4)]).ry(g.uniform(0, 360)).move(x, .391, z) for x in (-.22, -.13, -.04, .05, .14, .23) for z in (-.09, .02)]
    m.append(join(e).move(.27, ty, .10)); k = [B(.17, .20, .22, q, bl, (0, 0, 0), .018), B(.12, .13, .13, q, bl, (0, .20, -.02), .02), L([(.045, .33), (.085, .43), (.088, .50), (.088, .505)], q, 16, I["bread"], cap=False), L([(.090, .505), (.090, .520), (0, .524)], q, 16, bl, cap=False), T([(0, .25, .05), (0, .235, .16)], .016, q, st, 8)] if q < 3 else [box(.17, .5, .2, 0, bl)]; m.append(join(k).move(.72, ty, .10))
    cups = lambda n, x, z: ([L([(.0300, 0), (.0415, .110)] + [(.0415, .110 + .012 * i) for i in (n - 1,)] + [(.040, .113 + .012 * (n - 1)), (0, .108 + .012 * (n - 1))], q, 18, I["paper"], cap=False)] + ([lathe([(.0416, .100 + .012 * i), (.0434, .111 + .012 * i)], 12, I["paper"], cap=False) for i in range(n)] if q == 0 else [])); m += [join(cups(n, 0, 0)).move(x, ty, z) for n, x, z in ((12, -.10, .17), (9, -.20, .20), (14, -.20, .08))] if q < 3 else []
    if q < 3:                                                                       # the dome with muffins, sugar and lids, a till
        d = [L([(.060, 0), (.030, .010), (.022, .050), (.145, .062), (.150, .070), (.0, .070)], q, 24, I["ceramic"], cap=False), L([(.140, .070), (.140, .150), (.115, .205), (.060, .235), (0, .242)], q, 22, I["glass"], cap=False), L([(.012, .240), (.018, .255), (.010, .268), (0, .270)], q, 10, st, cap=False)] + ([join([L([(.024, 0), (.032, .035)], q, 12, I["cardboard"], cap=False), L([(.036, .035), (.038, .045), (.026, .062), (0, .068)], q, 12, I["bread"], cap=False)]).move(x, .070, z) for x, z in ((-.062, -.045), (.020, -.075), (.075, 0), (.010, .070), (-.070, .045), (.0, .0))] if q < 2 else [box(.14, .06, .14, 0, I["bread"], (0, .07, 0))]); m.append(join(d).move(-.58, ty, -.13))
        m += [B(.20, .075, .13, q, wa, (-.28, ty, -.24), .004)] + [box(.05, .06, .09, 0, I[c], (-.28 + x, ty + .035, -.24)) for x, c in ((-.062, "paper"), (0, "cardboard"), (.062, "liner"))] if q < 2 else []
        m += [join([B(.24, .17, .008, q, bl, (0, 0, 0), .003), panel(.225, .15, I["screen"], (0, .010, -.0045), R["blank"])]).rx(24).ry(180).move(-.36, ty + .02, .20), B(.12, .02, .12, q, bl, (-.36, ty, .23), .004)] if q < 2 else []
    # the parasol stands in the counter
    k, r, h0, h1 = I["tintcloth"], 1.26, 2.16, 2.60; px, pz = -.02, .19; m.append(thin(L([(.021, ty - .02), (.021, h1 + .03), (.030, h1 + .04), (.018, h1 + .08), (0, h1 + .085)], q, 12, wd if q < 2 else wa, cap=False).move(px, 0, pz), .021)); m.append(L([(.045, ty), (.045, ty + .03), (.026, ty + .045)], q, 14, bl, cap=False).move(px, 0, pz) if q < 2 else None); c = ring(8, 1, np.pi / 8); su, sv = (3, 2, 1, 1)[q], (5, 3, 2, 1)[q]
    for i in range(8):
        a, b_ = c[i], c[(i + 1) % 8]
        def f(u, v, dy=0.): e_ = a * (1 - u) + b_ * u; return (px + e_[0] * r * v, h1 - (h1 - h0) * (.55 * v + .45 * v * v) - .026 * np.sin(np.pi * u) * v + dy, pz + e_[1] * r * v)
        def vl(u, w): p = f(u, 1.); return (px + (p[0] - px) * (1 + .008 * w), p[1] - .14 * (1 - w) + (.018 * np.sin(np.pi * u) if w == 0 else 0), pz + (p[2] - pz) * (1 + .008 * w))
        e = grid(vl, max(1, su), 1, k, uv=(1., .14)); m += [grid(lambda u, v: f(1 - u, 1 - v), su, sv, k, uv=(1., 1.3)), grid(lambda u, v: f(u, 1 - v, -.006), su, sv, k, uv=(1., 1.3)), e, e.flipped()]
        if q == 0: m += [tube([(px + a[0] * r * v, h1 - (h1 - h0) * (.55 * v + .45 * v * v) - .013, pz + a[1] * r * v) for v in (.03, .35, .7, .98)], .006, 4, wa, cap=False), rod((px + a[0] * .03, h0 - .02, pz + a[1] * .03), (px + a[0] * r * .52, h1 - (h1 - h0) * (.55 * .52 + .45 * .27) - .018, pz + a[1] * r * .52), .005, 4, wa, cap=False)]
    return join(m)


# ---------------------------------------------------------------- left on a table or a bench
@prop("laptop", (4, 12, 32), near=1)
def laptop(q):
    """Laptop of 14 inches, open, its screen asleep; whoever uses it sits at the front (-Z) and looks over the keys."""
    a, k = I["aluminium"], I["liner"]; w, d, t = .318, .222, .0125; m = [B(w, t, d, q, a, (0, 0, 0), .003)]
    if q < 2: m += [box(w - .040, .0008, .108, 0, k, (0, t - .0002, .030)), box(.105, .0006, .062, 0, I["steel"], (0, t - .0002, -.068))]
    if q == 0: m += [box((w - .046) / 13 - .0030, .0012, .0150, 0, I["trim"], (-(w - .046) / 2 + (w - .046) / 13 * (i + .5), t + .0004, -.013 + .0205 * j)) for j in range(1, 5) for i in range(13)] + [box(.10, .0012, .015, 0, I["trim"], (0, t + .0004, -.013))]
    m.append(join([B(w, .212, .0055, q, a, (0, 0, .0028), .002), panel(w - .010, .200, k, (0, .006, -.0006 if q < 2 else -.006))]).rx(19).move(0, t - .002, d / 2 - .006)); return join(m)


if __name__ == "__main__":
    for n, d in REG.items(): m = [shade(d["fn"](q)) for q in range(len(d["lods"]))]; p = m[0].P.reshape(-1, 3); print(f"{n:14s} triangles {[len(x) * 2 for x in m]}  x {p[:, 0].min():.3f}..{p[:, 0].max():.3f}  y {p[:, 1].min():.3f}..{p[:, 1].max():.3f}  z {p[:, 2].min():.3f}..{p[:, 2].max():.3f}")
