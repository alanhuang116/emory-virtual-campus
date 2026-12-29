"""Emory Village, the shops opposite the main gate: its street lamp with the bent arm, its stone sign, the flowers in front of it, the yield signs of its roundabout; and a board on Clifton Road. Sizes read off photographs, the lamp with a solved camera
(tools/buildings/poses/village-row.json); plain capitals, no emblem. Same rules as furniture.py: q = level of detail, front toward -Z, metres."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from materials import ID as I
from furniture import L, B, T, thin
REG = {}


def prop(name, lods, **kw):
    def deco(f): REG[name] = dict(fn=f, lods=lods, **kw); return f
    return deco


# ---------------------------------------------------------------- street lamp: cast base, tapered shaft, an arm that bends over, a bell with a glass acorn
REACH = 1.10; HEAD = [(.022, 7.085), (.022, 7.050), (.034, 7.045), (.095, 7.022), (.122, 6.995), (.126, 6.975), (.120, 6.958), (.108, 6.945), (.103, 6.90), (.098, 6.80)]
@prop("lamp_crook", (12, 40, 100, 360), post=(.16, 6.1), shade=1, near=2, lamp=(0, 6.50, -REACH, "road"))
def lamp_crook(q):
    k = I["black"]; arc = np.r_[[(0, 6.19, 0)], bezier((0, 6.24, 0), (0, 6.92, 0), (0, 7.15, -.40), (0, 7.15, -REACH + .13), (14, 7, 4, 2)[q])]; w = np.linspace(.046, .033, len(arc)); at = lambda m: m.move(0, 0, -REACH)
    if q >= 2:
        n = (4, 3)[q - 2]; e = (6, 4)[q - 2]; m = [thin(lathe([(.066, .3), (.044, 6.2)], n, k, cap=False), .05), thin(T(arc, w, q, k, cap=False), .036)]
        if q == 2: m += [lathe([(.195, 0), (.178, .18), (.105, .33), (.075, .72)], 6, k, cap=False), lathe([(.045, 6.0), (.085, 6.08), (.045, 6.18)], 5, k, cap=False)]
        return join(m + [at(lathe([(.20, 6.65), (.10, 6.81), (.124, 6.97), (.03, 7.05), (.03, 7.28)] if q == 2 else [(.20, 6.65), (.03, 7.25)], e, k, cap=False)), at(lathe([(0, 6.32), (.13, 6.42), (.165, 6.64)] if q == 2 else [(0, 6.32), (.165, 6.65)], e, I["globe"], cap=False))])
    m = [L([(.198, 0), (.198, .035), (.190, .050), (.190, .100), (.178, .115), (.181, .165), (.173, .185), (.150, .205), (.125, .260), (.106, .350), (.093, .460), (.084, .600), (.080, .700), (.088, .712), (.091, .735), (.085, .755), (.070, .770)], q, 20, k, cap=False), L([(.070, .77), (.043, 5.935)], q, 14, k, cap=False),
         L([(.043, 5.93), (.056, 5.942), (.057, 5.985), (.066, 6.00), (.081, 6.04), (.085, 6.085), (.079, 6.13), (.062, 6.155), (.056, 6.165), (.056, 6.195), (.046, 6.21)], q, 16, k, cap=False), T(arc, w, q, k, 10, cap=False)]
    ring = lambda z, r, d: L([(.030, -d / 2), (r, -d / 2 + .002), (r, d / 2 - .002), (.030, d / 2)], q, 12, k, cap=False).rx(-90).move(0, 7.15, z)
    m += [ring(-REACH + .165, .047, .020), ring(-REACH + .128, .047, .018), T([(0, 7.15, -REACH + .14), (0, 7.15, -REACH)], .034, q, k, 10, cap=False)]
    m += [at(L([(.030, 7.080), (.044, 7.088), (.046, 7.110), (.046, 7.225), (.041, 7.245), (.024, 7.258), (.018, 7.268), (.026, 7.286), (.018, 7.304), (0, 7.310)], q, 12, k, cap=False)), at(L(HEAD[::-1], q, 18, k, cap=False)), at(L([(.150, 6.655), (.093, 6.805)], q, 14, I["zinc"], cap=False))]
    rib = [(0, 6.815, -.097), (0, 6.765, -.122), (0, 6.715, -.153), (0, 6.655, -.176)]; m.append(at(around(T(rib if q == 0 else rib[::3], .0085, q, k, 6, cap=False), 6)))
    m += [at(L([(.158, 6.622), (.198, 6.624), (.206, 6.634), (.206, 6.652), (.198, 6.664), (.158, 6.668)], q, 22, k, cap=False)), at(L([(0, 6.318), (.036, 6.322), (.076, 6.341), (.113, 6.386), (.140, 6.450), (.155, 6.520), (.162, 6.585), (.162, 6.640)], q, 22, I["globe"], cap=False))]
    if q == 0: m += [at(around(box(.030, .046, .034, .005, k, (0, 6.622, -.214)), 2, a0=90)), at(L([(0, 6.306), (.011, 6.309), (.012, 6.322)], 0, 8, k, cap=False)), box(.085, .17, .012, .004, k, (0, .37, -.107)).rx(4), *[lathe([(.010, 0), (.010, .010), (0, .013)], 6, I["zinc"]).move(np.sin(a) * .150, .195, np.cos(a) * .150) for a in np.radians((45, 135, 225, 315))]]
    return join(m)


# ---------------------------------------------------------------- the stone sign: a wall of split granite bent toward the street, slabs on top, bronze capitals
RAD, HALF, DEEP = 5.7, 3.0, .43
crown = lambda s: 1.47 - .33 * (np.abs(s) / HALF) ** 1.9                                    # upper edge of the slabs
def bend(p):
    """Straight wall (along x, face at z = 0) to the curved one; seen from the street its middle stands forward."""
    a = p[:, 0] / RAD; r = RAD - p[:, 2]; return np.c_[r * np.sin(a), p[:, 1], RAD - r * np.cos(a)]


def ashlar(n, m, g):
    """Stones of n x m cells, no courses: (left, bottom, right, top) in cells."""
    free = np.ones((n, m), bool); o = []
    for j in range(m):
        for i in range(n):
            if not free[i, j]: continue
            w, h = ((1, 2), (2, 1), (2, 2), (2, 3), (3, 2), (1, 1), (3, 3), (2, 2))[int(g.integers(8))]
            while i + w > n or not free[i:i + w, j].all(): w -= 1
            h = min(h, m - j); free[i:i + w, j:j + h] = False; o.append((i, j, i + w, j + h))
    return o


STONES = ["granite"] * 4 + ["concrete"] * 4 + ["polyconcrete", "caststone"]
def stones(u0, u1, y0, top, f, q, seed, cell=.148, joint=.005):
    """Face of split stones between u0 and u1: f(u, y, out) -> point of the straight wall. A stone is a rough plate with worn edges."""
    g = np.random.default_rng(seed); n = max(1, round((u1 - u0) / cell)); m = int(np.ceil((max(top(u0), top(u1), top((u0 + u1) / 2)) - y0) / cell)); U = np.linspace(u0, u1, n + 1); U[1:-1] += g.uniform(-.026, .026, n - 1); Y = y0 + np.arange(m + 1) * cell; Y[1:] += g.uniform(-.024, .024, m); P, X, M_ = [], [], []
    def put(p, k, t):
        p = [f(*v) for v in p]; o = np.subtract(f(*(0, 0, 1)), f(*(0, 0, 0))); c = np.cross(np.subtract(p[2], p[0]), np.subtract(p[3], p[1])); i = (0, 1, 2, 3) if c @ o > 0 else (1, 0, 3, 2); P.append([p[j] for j in i]); X.append([t[j] for j in i]); M_.append(k)
    for a, b, c, d in ashlar(n, m, g):
        x0, x1, z0 = U[a], U[c], Y[b]; t0, t1 = min(Y[d], top(x0)), min(Y[d], top(x1))
        if min(t0, t1) - z0 < .02: continue
        k = I[STONES[int(g.integers(len(STONES)))]]; j = joint if q == 0 else 0.; s = g.uniform(0, 9, 2); turn = g.random() < .5; w = lambda x, y: (y + s[0], x + s[1]) if turn else (x + s[0], y + s[1]); O = [(x0 + j, z0 + j), (x1 - j, z0 + j), (x1 - j, t1 - j), (x0 + j, t0 - j)]
        if q: put([(*v, .016) for v in O], k, [w(*v) for v in O]); continue
        e = g.uniform(.010, .020); r = g.uniform(.012, .034); N = [(x + sx * e, y + sy * e) for (x, y), sx, sy in zip(O, (1, -1, -1, 1), (1, 1, -1, -1))]; h = r + g.uniform(-.009, .009, 4)
        put([(*v, z) for v, z in zip(N, h)], k, [w(*v) for v in N])
        for i in range(4): l = (i + 1) % 4; put([(*O[i], 0.), (*O[l], 0.), (*N[l], h[l]), (*N[i], h[i])], k, [w(*O[i]), w(*O[l]), w(*N[l]), w(*N[i])])
    return Mesh(np.array(P), np.array(X), np.array(M_), 0, 24.)


def capitals(t, h, eps, face="serif", wght=600):
    """Outlines of a line of capitals as polygons, read from -Z, centred, foot at y = 0."""
    import cv2
    from atlas import font
    from PIL import Image, ImageDraw
    from shapely import affinity as A
    from shapely.geometry import MultiPolygon, Polygon
    f = font(face, 320, wght); cap = -f.getbbox("H", anchor="ls")[1]; g, x = [], 0.
    for c in t:
        b = f.getbbox(c, anchor="ls"); w, v = int(b[2] - b[0]) + 16, int(b[3] - b[1]) + 16
        if c != " ":
            im = Image.new("L", (w, v), 0); ImageDraw.Draw(im).text((8 - b[0], 8 - b[1]), c, font=f, fill=255, anchor="ls"); cs, hi = cv2.findContours((np.asarray(im) > 127).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); P = [cv2.approxPolyDP(k, eps, True)[:, 0].astype(float) for k in cs]
            for i, p in enumerate(P):
                if hi[0, i, 3] < 0 and len(p) > 2: p = Polygon(p, [P[j] for j in range(len(P)) if hi[0, j, 3] == i and len(P[j]) > 2]).buffer(0); g += [A.translate(k, x + b[0] - 8, b[1] - 8) for k in getattr(p, "geoms", [p]) if k.area > 30]
        x += f.getlength(c) * (1. if c != " " else 1.3) + 22
    return MultiPolygon([A.scale(A.translate(k, -x / 2, 0), -h / cap, -h / cap, origin=(0, 0)) for k in g])


def boulder(w, h, d, q, seed, mat):
    """A big stone: a ball cut by planes, wide at its foot."""
    n, k = ((18, 9), (10, 5), (6, 3), (5, 2))[q]; g = np.random.default_rng(seed); N = g.normal(size=(13, 3)); N[:, 1] = np.abs(N[:, 1]) * .7; N /= np.linalg.norm(N, axis=1)[:, None]; c = g.uniform(.70, .96, 13)
    def f(u, v):
        a, b = -u * 2 * np.pi, (v * 1.12 - .12) * np.pi / 2; p = np.array([np.cos(a) * np.cos(b), np.sin(b), np.sin(a) * np.cos(b)]); s = N @ p; r = (1 + (np.clip(s / c, 0, 9) ** 16).sum()) ** (-1 / 16); r *= 1 + .035 * np.sin(p @ [7, 5, 9] + seed) + .025 * np.sin(p @ [-13, 11, 8]); return p * r * [w / 2, h, d / 2]
    return grid(f, n, k, mat, S=30., uv=(w * 2.2, h * 1.3))


def field_stone(size, seed): return lambda q: boulder(*size, q, seed, I["granite"])
for _k, _s in dict(a=((1., .56, .78), 21), b=((1., .44, .86), 34), c=((.92, .66, .74), 58)).items(): prop(f"stone_{_k}", (12, 36, 90, 200), near=2, box=(_s[0][0] * .8, _s[0][1] * .85, _s[0][2] * .8), shade=1.2)(field_stone(*_s))


@prop("sign_village", (14, 45, 130, 330), near=2, solid=[(x, 0, RAD * (1 - np.cos(x / RAD)) + DEEP / 2, 1.24, 1.25, DEEP + .10) for x in (-2.4, -1.2, 0., 1.2, 2.4)] + [(-2.42, 0, -.40, 1.0, .6, .7)])
def sign_village(q):
    """EMORY VILLAGE in capitals on a bent wall of split granite, a pale boulder at its right end."""
    from art import cutout
    g = np.random.default_rng(11); m = []; under = lambda s: crown(s) - .075; low = -.35
    if q < 2:
        m += [stones(-HALF, HALF, low, under, lambda u, y, o: (u, y, -o), q, 3, .165), stones(-HALF, HALF, low, under, lambda u, y, o: (u, y, DEEP + o), q, 4, .21), *[stones(.0, DEEP, low, lambda z: under(HALF), lambda u, y, o, s=s: (s * (HALF + o), y, u), q, 6 + s) for s in (-1, 1)]]
        x = np.linspace(-HALF, HALF, 13)
        for a, b in zip(x[:-1], x[1:]):                                                     # mortar behind the joints
            for z, s in ((.004, 1), (DEEP - .004, -1)): p = [(b, low, z), (a, low, z), (a, under(a), z), (b, under(b), z)]; m.append(quad(*(p if s > 0 else [p[1], p[0], p[3], p[2]]), I["pole"]))
        cut = np.cumsum(np.r_[0, g.uniform(.52, .92, 9)]); cut = -HALF - .05 + cut / cut[-1] * (2 * HALF + .10)
        for i, (a, b) in enumerate(zip(cut[:-1], cut[1:])):                                 # slabs of uneven thickness, broken edges
            t = g.uniform(.105, .150); l = b - a - .008; d = DEEP + .075 + g.uniform(-.015, .02); e = .016 if q == 0 else 0; s = box(l, t, d, e, I[("granite", "concrete", "granite", "polyconcrete")[i % 4]], (0, 0, 0)); y0, y1 = crown(a) + g.uniform(-.012, .012), crown(b) + g.uniform(-.012, .012); s.T = s.T + g.uniform(0, 9, 2); h = g.uniform(-.014, .014, (3, 3)); c = (a + b) / 2
            if q == 0: s = subdivide(s, .36)
            def shape(p, l=l, t=t, d=d, y0=y0, y1=y1, h=h, c=c):
                u, v = p[:, 0] / l + .5, p[:, 2] / d + .5; r = lambda k: .009 * np.sin(p[:, 0] * 17 + c * 5 + k) * np.sin(p[:, 2] * 13 + p[:, 1] * 19 + k * 2 + c); iu, iv = np.clip(np.rint(u * 2), 0, 2).astype(int), np.clip(np.rint(v * 2), 0, 2).astype(int); up = p[:, 1] / t
                return np.c_[p[:, 0] + c, p[:, 1] - t + y0 * (1 - u) + y1 * u + h[iu, iv] * up + r(1) * up, p[:, 2] + DEEP / 2 + h[iv, iu] * .8 + r(4)]
            m.append(s.warp(shape))
    else:
        x = np.linspace(-HALF, HALF, (7, 4)[q - 2]); k = I["granite"]
        for a, b in zip(x[:-1], x[1:]):
            ya, yb = crown(a), crown(b); m += [quad((b, low, 0), (a, low, 0), (a, ya, 0), (b, yb, 0), k, ((b, 0), (a, 0), (a, 1.8), (b, 1.8))), quad((a, low, DEEP), (b, low, DEEP), (b, yb, DEEP), (a, ya, DEEP), k, ((a, 0), (b, 0), (b, 1.8), (a, 1.8))), quad((a, ya, DEEP + .03), (b, yb, DEEP + .03), (b, yb, -.03), (a, ya, -.03), I["concrete"], ((a, 0), (b, 0), (b, .5), (a, .5)))]
        m += [quad((s * HALF, low, DEEP * (s > 0)), (s * HALF, low, DEEP * (s < 0)), (s * HALF, crown(HALF), DEEP * (s < 0)), (s * HALF, crown(HALF), DEEP * (s > 0)), k) for s in (-1, 1)]
    if q < 3:
        w = cutout(capitals("EMORY VILLAGE", .30, (1.7, 3.2, 8.)[q]), .024, I["black"], wall=q == 0); w = _some(w, face_normals(w.P)[0][:, 2] < .5); m.append(w.move(.14, .60, (-.056, -.040, -.030)[q]))
    r = join(m).warp(bend); r.S[:] = np.where(np.isin(r.M, [I["black"]]), 25., 24.); m = [r, boulder(1.16, .66, .82, q, 5, I["caststone"]).ry(25).move(-2.42, 0, -.40)]; return join(m + ([boulder(.44, .33, .40, q, 9, I["granite"]).move(-1.66, 0, -.42)] if q < 3 else []))


def _some(m, k): r = Mesh(m.P[k], m.T[k], m.M[k]); r.X, r.S = m.X[k], m.S[k]; return r
def subdivide(m, step):
    """Cut long quads so that the wall can bend them (corners in between stay on the edges)."""
    P, X, M_ = [], [], []
    for p, t, k in zip(m.P, m.T, m.M):
        if np.all(p[2] == p[3]): P.append(p); X.append(t); M_.append(k); continue
        a, b = (max(1, int(np.ceil(max(np.linalg.norm(p[i] - p[j]), np.linalg.norm(p[l] - p[n])) / step))) for i, j, l, n in ((0, 1, 3, 2), (0, 3, 1, 2))); f = lambda c, u, v: (c[0] * (1 - u) + c[1] * u) * (1 - v) + (c[3] * (1 - u) + c[2] * u) * v
        for i in range(a):
            for j in range(b): e = [(i / a, j / b), ((i + 1) / a, j / b), ((i + 1) / a, (j + 1) / b), (i / a, (j + 1) / b)]; P.append([f(p, *v) for v in e]); X.append([f(t, *v) for v in e]); M_.append(k)
    return Mesh(np.array(P), np.array(X), np.array(M_), 0, float(m.S[0]))


# ---------------------------------------------------------------- yield sign of the roundabout: a red triangle with a white field and one word
@prop("sign_yield", (10, 32, 90, 220), post=(.05, 2.8), near=2)
def sign_yield(q):
    from art import cutout
    from furniture import R, _post
    from shapely.geometry import Polygon
    def tri(a, r):                                                                          # point down, side a, rounded corners; its middle at y = 0
        h = a * 3 ** .5 / 2; p = Polygon([(-a / 2, h / 3), (a / 2, h / 3), (0, -2 * h / 3)]); return p if q > 1 else p.buffer(-r).buffer(r, 3 if q == 0 else 1)
    out, field = tri(.914, .045), tri(.54, .02); word = capitals("YIELD", .078, (2.4, 6.)[q], "cond", 700) if q < 2 else None
    if word is not None: from shapely import affinity as A; word = A.translate(word, 0, .045)
    def face(g, mat, d=0.): m = cutout(g, 0., I[mat], wall=False); m = _some(m, face_normals(m.P)[0][:, 2] < 0); m.T[:] = ((R["blank"][0] + R["blank"][2]) / 2, (R["blank"][1] + R["blank"][3]) / 2); return m.move(0, 2.52, -.0315 - d)
    m = [_post(q, 2.95, .025, I["zinc"]), face(out.difference(field) if q < 2 else out, "signred"), face(field.difference(word) if word is not None else field, "signwhite", 0. if q < 2 else .006)]
    b = cutout(out, .004, I["signback"]); m.append(_some(b, face_normals(b.P)[0][:, 2] > -.5).move(0, 2.52, -.0285)); return join(m + ([face(word, "signred")] if word is not None else []))


# ---------------------------------------------------------------- a dark teal board on stays, at the porch of the health sciences administration building (oblique aerial photograph centre/medicine/044: 2.6 m long, 1.2 to 1.5 m high, bright upper edge, stays on the back)
@prop("sign_teal", (16, 34, 90, 220), box=(2.68, 1.32, .12), near=2)
def sign_teal(q):
    from art import cutout
    W, y, h = 2.57, .07, 1.20; e = W / 2 + .02; k = I["zinc"]; m = [box(W, h, .03, 0, I["tintpaint"], (0, y, 0)), B(W + .08, .04, .04, q, k, (0, y + h, 0), .005)] + [B(.04, y + h, .04, q, k, (s * e, 0, 0), .005, foot=True) for s in (-1, 1)]
    if q < 3: m += [T([(s * e, y + h - .06, .02), (s * e, .02, .70)], .017, q, k, 8, cap=False) for s in (-1, 1)]
    if q < 2: m += [box(.05, .03, .74, 0, k, (s * e, 0, .37)) for s in (-1, 1)] + [B(W, .03, .035, q, k, (0, y - .03, 0), .004)]
    for t, c, at, face, w in (("Woodruff Health Sciences Center", .098, .86, "serif", 600), ("Administration Building", .098, .66, "serif", 600), ("1440 Clifton Road", .064, .36, "sans", 500)):
        if q < 2: g = cutout(capitals(t, c, (2.2, 4.2)[q], face, w), 0., I["signwhite"], wall=False); m.append(_some(g, face_normals(g.P)[0][:, 2] < 0).move(0, at, -.0195))
        elif q == 2: m.append(panel(len(t) * c * .66, c * .8, I["signback"], (0, at, -.021)))
    return join(m)


# ---------------------------------------------------------------- a clump of bedding flowers, half a metre wide, blossoms in the colour of the instance
@prop("flowers", (6, 18, 55), near=1)
def flowers(q):
    g = np.random.default_rng(21); P, M_, X = [], [], []; big = (1., 1.7, 3.2)[q]; n = (9, 7, 4)[q]
    def leaf(c, d, l, w, mat, x):
        d = d / np.linalg.norm(d); t = np.cross(d, [np.cos(c[0] * 91 + c[2] * 57), .13, np.sin(c[0] * 91 + c[2] * 57)]); t /= max(np.linalg.norm(t), 1e-6); b = np.cross(d, t); P.append([c - t * l, c - b * w, c + t * l, c + b * w]); M_.append(I[mat]); X.append(x)
    for i in range(n):
        a, r = i * 2.4 + g.uniform(-.3, .3), .27 * np.sqrt((i + .4) / n); o = np.array([np.cos(a) * r * 1.15, 0, np.sin(a) * r * .8]); h = g.uniform(.10, .17); bare = i % 4 == 3
        for _ in range((16, 6, 2)[q]): b = g.uniform(0, 2 * np.pi); d = g.uniform(.01, .085); leaf(o + [np.cos(b) * d, h * g.uniform(.25, .95), np.sin(b) * d], np.array([np.cos(b) * .9, .75, np.sin(b) * .9]) + g.normal(0, .25, 3), .030 * big * g.uniform(.8, 1.3), .014 * big, "leaf", int(25 + 60 * g.random()))
        for _ in range(0 if bare else (5, 3, 2)[q]):
            b = g.uniform(0, 2 * np.pi); d = g.uniform(0, .085); e = np.array([np.cos(b) * .5, .9, np.sin(b) * .5]) + g.normal(0, .2, 3); c = o + [np.cos(b) * d, h + g.uniform(.0, .035), np.sin(b) * d]; leaf(c, e, .021 * big, .021 * big, "petal", int(40 + 60 * g.random()))
            if q == 0: leaf(c + e / np.linalg.norm(e) * .004, e, .008, .008, "petaleye", 60)
    m = Mesh(P, [[(0, 0), (.05, 0), (.05, .05), (0, .05)]] * len(P), M_, 0, 5.); m.X = np.repeat(np.array(X)[:, None], 4, 1).astype(np.int32); m = shade(m); dn = m.N[..., 1] < 0; m.N[dn] *= -1; h = m.flipped(); h.N = m.N[:, [1, 0, 3, 2]]; return join([m, h])


# ---------------------------------------------------------------- black iron benches of the brick square behind the sign: upright straps bent from the front edge over the seat into the back; one goes round a tree
STRAP = [(-.255, .392), (-.247, .424), (-.215, .438), (-.02, .420), (.120, .420), (.178, .446), (.214, .510), (.272, .842), (.296, .872), (.322, .862)]     # z, y of the straps, front at -z
def _straps(q, n, at, wide, few=0):
    """n straps; at(i, z, y, s) = point of strap i, s = -1 or 1 its two edges."""
    p = [STRAP[i] for i in [range(10), (0, 2, 4, 6, 8), (1, 4, 8), (1, 4, 8), (0, 2, 3, 5, 7, 9)][4 if few else q]]; P, X = [], []; t = .007 if q == 0 else 0
    for i in range(n):
        for a, b in zip(p[:-1], p[1:]):
            d = np.array([b[0] - a[0], b[1] - a[1]]); d /= np.hypot(*d); o = np.array([-d[1], d[0]]); f = lambda e, s, k: at(i, e[0] - o[0] * k, e[1] - o[1] * k, s * wide)
            for k, r in ((0., 1), (t, -1)): c = [f(a, -1, k), f(a, 1, k), f(b, 1, k), f(b, -1, k)]; P.append(c if r > 0 else c[::-1]); X.append([(0, 0), (.04, 0), (.04, .1), (0, .1)])
    return Mesh(np.array(P), np.array(X), I["black"], 0, 40.)


def _iron_end(q, x, arm=True):
    k = I["black"]; f = lambda p, r: fillet(p, r, (5, 3, 1, 1)[q]) if q < 2 else p; r = .0165; u = lambda p: T(f(p, .075), r, q, k, 8, cap=False)
    m = [u([(x, 0, -.235), (x, .60, -.275), (x, .665, -.205), (x, .645, .238)] if arm else [(x, 0, -.215), (x, .405, -.215), (x, .392, .15)]), u([(x, 0, .335), (x, .395, .165), (x, .85, .285)])]; m = [thin(v, r) if q > 1 else v for v in m]
    if q < 2: m += [T([(x, .404, -.24), (x, .392, .16)], .013, q, k, 6, cap=False)] + [L([(.034, 0), (.034, .006), (.017, .010)], q, 10, k, cap=False).move(x, 0, z) for z in (-.235, .335)]
    return m


@prop("bench_iron", (8, 24, 65, 150), box=(1.80, .87, .62), near=2, shade=1.1, seat="bench", seats=[(-.56, .43, -.03, 0), (0, .43, -.03, 0), (.56, .43, -.03, 0)])
def bench_iron(q):
    W, k = 1.78, I["black"]; n = (30, 15, 6, 3)[q]; g = (W - .08) / n; m = [_straps(q, n, lambda i, z, y, s: ((i - (n - 1) / 2) * g + s, y, z), g * (.33 if q < 2 else .40))]
    m += [T([(-W / 2, y, z), (W / 2, y, z)], .0165, q, k, 8, cap=False) for y, z in (((.408, -.232), (.398, .150), (.858, .292)) if q < 2 else ((.858, .292),))]
    for s in (-1, 1): m += _iron_end(q, s * W / 2) if q < 3 else []
    if q < 2: m += _iron_end(q, 0., False)
    return join(m)


@prop("bench_ring", (10, 30, 75, 160), near=2, shade=1.9, solid=[(0, 0, s * 1.06, 1.3, .87, .60) for s in (-1, 1)] + [(s * 1.06, 0, 0, .60, .87, 1.3) for s in (-1, 1)] + [(a * .78, 0, b * .78, .46, .87, .46) for a in (-1, 1) for b in (-1, 1)], seat="bench", seats=[(1.13 * np.sin(np.radians(a)), .43, -1.13 * np.cos(np.radians(a)), a) for a in range(0, 360, 45)])
def bench_ring(q):
    """The same bench bent to a ring, 2.7 m across, for the tree in its middle; people sit facing outward."""
    k = I["black"]; n = (92, 40, 14, 9)[q]; R0 = 1.10; w = np.pi / n * (.62 if q < 2 else .86)
    def at(i, z, y, s): r, a = R0 - z, 2 * np.pi * (i + .5) / n + s; return (r * np.sin(a), y, -r * np.cos(a))
    m = [_straps(q, n, at, w, q == 0)]; c = lambda r, y, h: T([(r * np.sin(a), y, -r * np.cos(a)) for a in np.arange(h) / h * 2 * np.pi], .0165, max(q, 1), k, 8, closed=True)
    if q < 3: m += [c(R0 + .232, .408, (40, 20, 12)[q]), c(R0 - .292, .858, (32, 16, 10)[q])]
    e = (8, 8, 4, 0)[q]
    for i in range(e): m += [v.move(0, 0, -R0).ry(360 * i / e) for v in _iron_end(max(q, 1), 0., i % 2 == 0)]
    return join(m)


if __name__ == "__main__":
    for n, d in REG.items(): print(f"{n:16s} quads {[len(shade(d['fn'](q))) for q in range(len(d['lods']))]}  lods {d['lods']}")
