"""Street furniture of the Emory campus, modelled in code from the types named in the university's design guidelines (2012, 2024) and from photographs
used for looking only. Each function takes the level of detail q (0 near, 1 mid, 2 far, 3 very far) and returns a kit.Mesh, front toward -Z."""
import json, os
import numpy as np
from kit import *
from materials import ID as I
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); ATLAS = json.load(open(os.path.join(ROOT, ".cache", "props", "atlas.json"))); R = {k: tuple(v) for k, v in ATLAS["rects"].items()}
INST = 255; INST2 = 254                     # extra byte on atlas quads: take the rectangle from the instance (first or second text)
REG = {}


def prop(name, lods, **kw):
    """lods = distances (m) at which level 1, 2, 3 … start, last = no longer drawn."""
    def deco(f): REG[name] = dict(fn=f, lods=lods, **kw); return f
    return deco


def simp(p, tol):
    p = np.asarray(p, float); keep = np.zeros(len(p), bool); keep[[0, -1]] = True; st = [(0, len(p) - 1)]
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        d = p[b] - p[a]; l = np.hypot(*d); q = p[a + 1:b] - p[a]; e = np.abs(q[:, 0] * d[1] - q[:, 1] * d[0]) / l if l > 1e-9 else np.hypot(*q.T); i = int(np.argmax(e))
        if e[i] > tol: keep[a + 1 + i] = True; st += [(a, a + 1 + i), (a + 1 + i, b)]
    return p[keep]


def L(prof, q, n, mat, **k):
    """Lathe whose outline and facet count follow the level of detail."""
    p = simp(prof, (.0012, .010, .03, .06)[q]); return lathe(p, (n, max(7, n // 2), 6, 4)[q], mat, **k)


def B(w, h, d, q, mat, at=(0, 0, 0), b=.006, **k): return box(w, h, d, b if q == 0 else 0, mat, at, **k)
def T(path, r, q, mat, n=8, **k): return tube(path, r, (n, max(4, n // 2 + 1), 3, 3)[q], mat, **k)
def thin(m, r): return m.ex(max(1, min(250, int(round(r * 500)))))             # far levels: the shader never lets this bar get thinner than a pixel
def base_post(q, r=.0625, mat=I["black"]):                                        # cast base of the campus lamp and directory posts
    m = [L([(.139, 0), (.139, .03), (.118, .045), (.11, .06), (.106, .24), (.098, .262), (.099, .285), (.084, .30), (.07, .316), (r, .33)], q, 16, mat, cap=False)]
    m.append(lathe([(r + .003, .33), (r + .001, .745)], 24, mat, flute=(12, .011, 0, 1), cap=False) if q == 0 else L([(r, .33), (r, .745)], q, 12, mat, cap=False))
    m += [box(.075, .15, .012, .004, mat, (0, .42, -r - .004)), *[lathe([(.006, 0), (.006, .004), (0, .005)], 6, I["zinc"]).rx(-90).move(0, y, -r - .010) for y in (.435, .555)]] if q == 0 else []
    m.append(L([(r, .742), (r + .011, .752), (r + .011, .775), (r + .004, .788), (r + .003, .80), (r - .005, .812)], q, 14, mat, cap=False)); return m


GLASS_TOP = [(.115, 3.89), (.15, 3.925), (.182, 3.98), (.207, 4.06), (.222, 4.15), (.224, 4.23), (.214, 4.30), (.193, 4.352), (.176, 4.372), (.17, 4.386), (.112, 4.396), (.098, 4.412), (.099, 4.44), (.104, 4.462), (.095, 4.495), (.072, 4.53), (.038, 4.556), (.012, 4.566)]
GLASS_CAP = [(.115, 3.89), (.15, 3.925), (.182, 3.98), (.207, 4.06), (.222, 4.15), (.227, 4.255)]
CAP = [(.222, 4.25), (.238, 4.258), (.238, 4.278), (.205, 4.325), (.172, 4.345), (.166, 4.362), (.15, 4.39), (.108, 4.43), (.082, 4.462), (.078, 4.485), (.055, 4.515), (.043, 4.54), (.018, 4.556)]
SPIKE = [(.010, 4.55), (.012, 4.57), (.024, 4.588), (.012, 4.606), (.007, 4.615), (0, 4.665)]


def _lamp(q, cap, tall=0.):
    k = I["black"]; up = lambda p: [(r, y + tall) for r, y in p]
    if q >= 2:
        s = lathe([(.06, 0), (.045, 3.7 + tall)], 4 if q == 2 else 3, k, cap=False); m = [thin(s, .05), lathe(up([(.05, 3.6), (.13, 3.70), (.09, 3.80), (.115, 3.89)]), 5, k, cap=False)] if q == 2 else [thin(s, .05)]
        if q == 2: m.append(lathe([(.13, 0), (.1, .28), (.06, .33)], 5, k, cap=False))
        g = [(.115, 3.89), (.225, 4.15), (.22, 4.27)] if cap else [(.115, 3.89), (.225, 4.17), (.18, 4.37), (.1, 4.42), (0, 4.57)]; m.append(lathe(up(g if q == 2 else [g[0], g[1], g[-1]]), 7 if q == 2 else 5, I["globe"], cap=False))
        if cap: m.append(lathe(up([(.23, 4.26), (.15, 4.38), (.0, 4.57)] if q == 2 else [(.225, 4.2), (0, 4.57)]), 7 if q == 2 else 5, k, cap=False))
        return join(m)
    m = base_post(q); m += [L([(.057, .81), (.042, 3.45 + tall)], q, 12, k, cap=False), L(up([(.043, 3.44), (.054, 3.452), (.054, 3.478), (.044, 3.49), (.047, 3.55), (.066, 3.61), (.10, 3.655), (.148, 3.683), (.152, 3.70), (.142, 3.712), (.09, 3.73), (.074, 3.77), (.076, 3.81), (.104, 3.852), (.118, 3.868), (.118, 3.892)]), q, 16, k)]
    m.append(L(up(GLASS_CAP if cap else GLASS_TOP), q, 20, I["globe"], cap=False)); m.append(L(up(SPIKE), q, 8, k, cap=False))
    if cap: m.append(L(up(CAP), q, 20, k, cap=False))
    if q == 0: m += [around(box(.03, .05, .012, .004, k).rx(-52), 8).move(0, 3.655 + tall, 0) if False else around(prism([(-.028, 0), (.028, 0), (.022, .032), (0, .045), (-.022, .032)], .012, k, .003).rx(28).move(0, 3.662 + tall, .128), 10), around(B(.03, .03, .022, 0, k, (0, .03, .122)), 4, a0=45)]
    return join(m)


LAMP = dict(lamp=(0, 4.12, 0, "walk"))
@prop("lamp", (9, 30, 75, 330), post=(.14, 4.6), shade=1, near=2, **LAMP)
def lamp(q): return _lamp(q, True)
@prop("lamp_glass", (9, 30, 75, 330), post=(.14, 4.6), shade=1, near=2, **LAMP)
def lamp_glass(q): return _lamp(q, False)
@prop("lamp_tall", (9, 30, 75, 330), post=(.14, 5.2), shade=1, near=2, lamp=(0, 4.72, 0, "walk"))
def lamp_tall(q): return _lamp(q, True, .6)
@prop("lamp_court", (9, 30, 75, 330), post=(.13, 4.4), shade=1, near=2, lamp=(0, 4.08, 0, "walk"))
def lamp_court(q):
    """Court of the chemistry building: a slender post, two rings of glass and a flat round hat 0.75 m across."""
    k, g = I["black"], I["globe"]
    if q >= 2: n = (6, 4)[q - 2]; return join([thin(lathe([(.058, 0), (.050, 3.86)], (4, 3)[q - 2], k, cap=False), .05), lathe([(.10, 3.86), (.10, 4.27)], n, g, cap=False), lathe([(.10, 4.27), (.375, 4.30), (0, 4.375)], n, k, cap=False)])
    m = [L([(.135, 0), (.135, .028), (.128, .036), (.080, .045), (.074, .10), (.058, .125), (.058, .16)], q, 16, k, cap=False), L([(.057, .16), (.050, 3.80), (.050, 3.835), (.108, 3.862), (.116, 3.872), (.116, 3.90)], q, 14, k, cap=False)]
    m += [L([(.104, 3.90), (.106, 4.035)], q, 16, g, cap=False), L([(.108, 4.035), (.114, 4.04), (.114, 4.075), (.092, 4.08)], q, 16, k, cap=False), L([(.090, 4.08), (.096, 4.262)], q, 16, g, cap=False)]
    m += [L([(.098, 4.262), (.130, 4.276), (.366, 4.300), (.375, 4.306), (.374, 4.316), (.120, 4.352), (.110, 4.374), (0, 4.38)], q, 26, k, cap=False)]
    if q == 0: m += [around(rod((.112, 3.90, 0), (.112, 4.27, 0), .0045, 5, k, cap=False), 4, a0=45), around(lathe([(.012, .036), (.012, .050), (0, .052)], 6, k, cap=False), 4, .108, 45)]
    return join(m)


@prop("banner", (12, 40, 90, 220))
def banner(q):
    """Vertical cloth on two rods, bolted to a lamp post at the origin; hangs to the right (+X). Text 1 of the instance on both faces."""
    k = I["black"]; w, h, y0, x0 = .60, 1.5, 1.75, .075; m = []
    for y in (y0, y0 + h): m.append(T([(.03, y, 0), (x0 + w + .03, y, 0)], .009, min(q, 2), k, 6)); 
    if q == 0: m += [L([(.052, y - .03), (.056, y - .028), (.056, y + .028), (.052, y + .03)], 0, 12, k) for y in (y0, y0 + h)]
    n = (8, 4, 1, 1)[q]; f = lambda s: grid(lambda u, v: ((x0 + u * w) if s < 0 else (x0 + w - u * w), y0 + v * h, .0025 * s), (3, 2, 1, 1)[q], n, I["bluecloth"], uv=(1, 1), ex=lambda u, v: 0)
    a = f(1); b = f(-1)
    for c in (a, b): c.X[:] = INST
    return join(m + [a if False else grid(lambda u, v: (x0 + u * w, y0 + v * h, .0025), (3, 2, 1, 1)[q], n, I["bluecloth"], ex=lambda u, v: INST), grid(lambda u, v: (x0 + w - u * w, y0 + v * h, -.0025), (3, 2, 1, 1)[q], n, I["bluecloth"], ex=lambda u, v: INST)])


def _cobra(q, arms, H=9.1, mat=None):
    k = mat or I["bronzepaint"]; m = []
    if q >= 2: m.append(thin(lathe([(.10, 0), (.055, H)], 4 if q == 2 else 3, k, cap=False), .06))
    else: m += [L([(.19, 0), (.19, .03), (.12, .05), (.105, .12), (.10, .3), (.055, H), (0, H + .02)], q, 14, k, cap=False)] + ([around(L([(.016, 0), (.016, .07), (0, .075)], 0, 6, I["zinc"]).move(0, .03, .155), 4, a0=45), B(.13, .2, .012, 0, k, (0, .5, -.1), .004)] if q == 0 else [])
    for s in ((-1,) if arms == 1 else (-1, 1)):
        a = bezier((0, H - .35, 0), (0, H + .15, .5 * s), (0, H + .32, 1.0 * s), (0, H + .34, 2.0 * s), (8, 4, 2, 1)[q]); m.append(thin(T(a, .032, q, k, 8, cap=False), .032) if q >= 2 else T(a, .032, q, k, 8))
        hd = [(-.06, -.05), (.06, -.05), (.13, .18), (.145, .45), (.11, .68), (-.11, .68), (-.145, .45), (-.13, .18)]
        h = prism(hd, .1, k, .03 if q == 0 else 0).rx(90).scale(1, 1, 1) if q < 2 else box(.26, .1, .66, 0, k, (0, -.05, .33)); h = h if q >= 2 else h.move(0, 0, 0)
        h = h.scale(1, 1, 1 if s > 0 else -1); m.append(h.move(0, H + .34, 2.0 * s)); m.append(grid(lambda u, v: ((.5 - u) * .18, H + .288 - (.03 * np.sin(np.pi * v) if q == 0 else 0), s * (2.18 + v * .36)), 1, 3 if q == 0 else 1, I["roadlens"]) if s < 0 else grid(lambda u, v: ((u - .5) * .18, H + .288, s * (2.18 + v * .36)), 1, 1, I["roadlens"]))
    return join(m)


@prop("cobra", (14, 45, 110, 420), post=(.12, 9), shade=1, near=1, lamp=(0, 9.38, -2.36, "road"))
def cobra(q): return _cobra(q, 1)
@prop("cobra2", (14, 45, 110, 420), post=(.12, 9), shade=1, near=1, lamp=(0, 9.38, 0, "road"))
def cobra2(q): return _cobra(q, 2)


def _field(q, H, rows, cols):
    k, z = I["zinc"], I["steel"]; m = [L([(.30, 0), (.30, .04), (.24, .06), (.235, 1.0), (.10, H), (0, H + .02)], q, 14, k, cap=False)] if q < 2 else [thin(lathe([(.24, 0), (.1, H)], 5 if q == 2 else 3, k, cap=False), .12)]
    for r in range(rows):
        y = H - .35 - r * 1.05; m.append(B(cols * .72 + .1, .1, .1, q, k, (0, y, 0), 0))
        for c in range(cols):
            x = (c - (cols - 1) / 2) * .74; p = [(.0, -.30), (.14, -.28), (.2, -.12), (.24, .10), (.25, .16), (.27, .16)]; n = (14, 8, 6, 5)[q]
            d = lathe([(a, b) for a, b in (p if q < 2 else [(.08, -.28), (.26, .16)])], n, z, cap=False).rx(-62); e = lathe([(.0, .13), (.24, .12)] if q == 2 else [(.0, .13), (.25, .15)], n, I["aluminium"], cap=False).rx(-62); m += [d.move(x, y - .16, -.28), e.move(x, y - .16, -.28)]
    return join(m)


@prop("fieldlight", (25, 80, 170, 900), post=(.3, 18), shade=1, lamp=(0, 17.4, 0, "stadium"))
def fieldlight(q): return _field(q, 18., 2, 3)
@prop("tracklight", (25, 80, 170, 900), post=(.3, 24), shade=1, lamp=(0, 23.2, 0, "stadium"))
def tracklight(q): return _field(q, 24., 3, 5)


BOL = [(.18, 0), (.18, .055), (.166, .075), (.162, .10), (.150, .115)]
@prop("bollard", (7, 22, 60, 140), post=(.18, .99), near=2, shade=.55)
def bollard(q):
    k = I["black"]
    if q >= 2: return join([lathe([(.18, 0), (.16, .1), (.09, .29), (.072, .35), (.07, .92), (0, .99)] if q == 2 else [(.13, 0), (.07, .3), (.06, .97)], 6 if q == 2 else 4, k, cap=q == 3)])
    m = [L(BOL, q, 20, k, cap=False), lathe([(.150, .115), (.135, .16), (.103, .22), (.088, .262)], 24, k, cap=False, flute=(12, .012, .12, .25)) if q == 0 else L([(.150, .115), (.103, .22), (.088, .262)], q, 14, k, cap=False), L([(.088, .262), (.103, .274), (.106, .292), (.097, .31), (.083, .325), (.076, .34)], q, 20, k, cap=False)]
    m.append(lathe([(.074, .34), (.072, .86)], 24, k, cap=False, flute=(12, .010, 0, 1)) if q == 0 else L([(.074, .34), (.072, .86)], q, 14, k, cap=False)); m.append(L([(.070, .855), (.081, .865), (.083, .885), (.075, .90), (.073, .925), (.062, .952), (.042, .975), (.02, .987), (0, .99)], q, 20, k, cap=False)); return join(m)


@prop("cpost", (6, 18, 45, 110), post=(.05, .95), near=2)
def cpost(q):
    k = I["black"]
    if q == 0: return join([B(.052, .87, .052, 0, k, b=.004, foot=True), B(.066, .02, .066, 0, k, (0, .865, 0), .004), L([(.014, .88), (.014, .893), (.03, .905), (.036, .925), (.03, .945), (.014, .957), (0, .96)], 0, 10, k, cap=False), tube([(0, .745 + .022 * np.sin(a), -.028 - .022 + .022 * np.cos(a)) for a in np.linspace(0, 2 * np.pi, 9)[:-1]], .0045, 4, k, closed=True), tube([(0, .745 + .022 * np.sin(a), .05 + .022 * np.cos(a)) for a in np.linspace(0, 2 * np.pi, 9)[:-1]], .0045, 4, k, closed=True)])
    if q == 1: return join([box(.052, .885, .052, 0, k, foot=True), lathe([(.018, .885), (.036, .925), (0, .96)], 6, k, cap=False)])
    return thin(box(.05, .95, .05, 0, k, foot=True), .025)


SAG = .22
@prop("chain", (5, 16, 40, 85), near=1)
def chain(q):
    """One span along X, 2.6 m long, hung between chain posts; the instance scale stretches it to the real spacing."""
    k = I["black"]; w = 2.6 - .1; y = lambda x: .735 - SAG * (1 - (2 * x / w) ** 2)
    if q == 0:
        n = 56; xs = np.linspace(-w / 2, w / 2, n + 1); m = []
        for i in range(n):                                                       # links, alternately upright and flat
            a, b = np.array([xs[i] - .008, y(xs[i] - .008), 0]), np.array([xs[i + 1] + .008, y(xs[i + 1] + .008), 0]); c = (a + b) / 2; m.append(tube([a, a * .75 + b * .25, b * .75 + a * .25, b], [.004, .011, .011, .004], 4, k, cap=False, flat=(1, .42) if i % 2 else (.42, 1), ph=np.pi / 4))
        return join(m)
    n = 10 if q == 1 else 5; return thin(tube([(x, y(x), 0) for x in np.linspace(-w / 2, w / 2, n + 1)], .010, 3, k, cap=False), .008 if q > 1 else .005)


@prop("granitepost", (10, 30, 80, 160), post=(.19, .9), near=2, shade=.6)
def granitepost(q):
    r = np.random.default_rng(3); m = box(.34, .92, .28, .03 if q < 2 else 0, I["granite"], foot=True)
    if q < 2: m = m.warp(lambda p: p + .012 * np.sin(p[:, [1, 2, 0]] * 23 + 1.7) * (p[:, 1:2] > .02))
    return m


def slat(a, b, w, t, q, mat, up=(0, 1, 0), bev=.004):
    """Wooden bar from a to b, w wide across and t thick along `up`."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; l = np.linalg.norm(d); d /= l; u = np.asarray(up, float); u = u - d * (u @ d); u /= np.linalg.norm(u); s = np.cross(d, u); m = box(l, t, w, bev if q == 0 else 0, mat).move(0, -t / 2, 0); return m.tf(np.c_[d, u, s]).move(*((a + b) / 2))


def _bench(q, mat):
    W, k = 1.52, mat; old = mat == I["teak"]; wear = lambda i: k if q > 1 else ((k, I["teakdark"], k, I["teakpale"], k, I["teakpale"], I["teakdark"]) if old else (k, k, I["teaknewdark"], k, k, I["teaknewdark"], k))[i % 7]; x = W / 2 - .035; m = []; seat = lambda z: .425 - .028 * np.sin(np.pi * np.clip((z + .27) / .5, 0, 1)); back = lambda y: .235 + (y - .43) * .20
    if q >= 2:
        n = 5 if q == 2 else 3; m += [box(W, .03, .48, 0, k, (0, .40, -.02)), slat((-x, .88, back(.88)), (x, .88, back(.88)), .03, .08, 2, k, (0, 1, .2)), slat((-x, .50, back(.50)), (x, .50, back(.50)), .03, .05, 2, k)] + [slat(((i - (n - 1) / 2) * W / n, .5, back(.5)), ((i - (n - 1) / 2) * W / n, .87, back(.87)), W / n * .5, .014, 2, k, (0, 0, 1)) for i in range(n)]
        for s in (-1, 1): m += [box(.06, .64 if q == 2 else .4, .06, 0, k, (s * x, 0, -.25)), box(.06, .43, .06, 0, k, (s * x, 0, .235))] + ([box(.07, .035, .54, 0, k, (s * x, .64, -.02))] if q == 2 else [])
        return join(m)
    for s in (-1, 1):
        m += [B(.058, .635, .058, q, k, (s * x, 0, -.25)), slat((s * x, 0, .235), (s * x, .44, .235), .058, .058, q, k, (0, 0, 1)), slat((s * x, .43, .235), (s * x, .90, back(.90)), .058, .05, q, k, (0, 0, 1)), B(.05, .075, .43, q, k, (s * x, .335, 0)), B(.04, .04, .43, q, k, (s * x, .13, 0))]
        z = np.linspace(.25, -.31, 9 if q == 0 else 4); arm = [(0, .655 + .014 * np.sin((t - .25) * -9) - (.03 * max(0, (-.25 - t) / .06) ** 2), t) for t in z]; m.append(join([slat(arm[i], arm[i + 1], .072, .032, 1, k) for i in range(len(arm) - 1)]).move(s * x, 0, 0))
        if q == 0: m.append(tube([(0, .628, -.302), (0, .612, -.312), (0, .60, -.298), (0, .612, -.286)], .012, 6, k, flat=(1, 2.6)).move(s * x, 0, 0))
    for i, z in enumerate(np.linspace(-.245, .20, 7 if q == 0 else 5)):
        m.append(slat((-W / 2 + .02, seat(z), z), (W / 2 - .02, seat(z), z), .058 if q == 0 else .075, .02, q, wear(i)))
        if q == 0: m += [lathe([(.0045, 0), (0, .0004)], 6, I["steel"], cap=False).move(s * (W / 2 - .055), seat(z) + .0101, z + e) for s in (-1, 1) for e in (-.014, .014)]
    m += [slat((-x, .365, -.25), (x, .365, -.25), .026, .085, q, k), slat((-x, .37, .235), (x, .37, .235), .026, .075, q, k), slat((-x, .875, back(.875)), (x, .875, back(.875)), .032, .075, q, k, (0, 1, .2)), slat((-x, .505, back(.505)), (x, .505, back(.505)), .03, .05, q, k, (0, 1, .2))]
    n = 15
    for i in range(n): px = (i - (n - 1) / 2) * (2 * x - .06) / n; b = slat((px, .525, back(.525)), (px, .845, back(.845)), .044, .013, q, wear(i * 3 + 1), (0, 0, 1), .003); m.append(b if q == 0 else Mesh(b.P[[0, 1]], b.T[[0, 1]], b.M[[0, 1]], 0, b.S[[0, 1]]))
    return join(m)


SEAT3 = [(-.48, .43, -.03, 0), (0, .43, -.03, 0), (.48, .43, -.03, 0)]
BENCH = dict(box=(1.52, .9, .60), near=2, shade=1., seat="bench")
@prop("bench", (7, 22, 60, 150), seats=SEAT3, **BENCH)
def bench(q): return _bench(q, I["teak"])
@prop("bench_new", (7, 22, 60, 150), seats=SEAT3, **BENCH)
def bench_new(q): return _bench(q, I["teaknew"])


@prop("bench_low", (7, 22, 60, 130), box=(1.5, .45, .4), near=2, shade=1., seat="bench", seats=[(-.45, .45, 0, 0), (.45, .45, 0, 0)])
def bench_low(q, W=1.5, mat=None):
    k = mat or I["teak"]; n = (6, 4, 1, 1)[q]; m = [slat((-W / 2, .44, z), (W / 2, .44, z), .36 / n - (.01 if n > 1 else 0), .022, q, k) for z in (np.arange(n) - (n - 1) / 2) * .36 / n]
    for s in (-1, 1): m += [B(.06, .43, .06, q, k, (s * (W / 2 - .1), 0, z)) for z in (-.14, .14)] + ([B(.05, .06, .3, q, k, (s * (W / 2 - .1), .33, 0))] if q < 2 else [])
    if q < 2: m.append(slat((-W / 2 + .1, .2, 0), (W / 2 - .1, .2, 0), .05, .05, q, k))
    return join(m)


@prop("bench_arm", (8, 24, 65, 140), box=(1.25, .46, .46), near=2, shade=1., seat="bench", seats=[(-.32, .45, 0, 0), (.32, .45, 0, 0)])
def bench_arm(q):
    """Black steel bench without a back; its legs run up into round arms at both ends."""
    k = I["black"]; n = (11, 6, 1, 1)[q]; m = [slat((-.56, .44, z), (.56, .44, z), .40 / n - (.012 if n > 1 else 0), .012, q, k) for z in (np.arange(n) - (n - 1) / 2) * .40 / n]
    for s in (-1, 1): p = [(s * .585, 0, -.25), (s * .585, .62, -.22), (s * .585, .62, .22), (s * .585, 0, .25)]; m += [T(fillet(p, .09, (5, 3, 2, 1)[q]), .02, q, k, 7), T([(s * .585, .425, -.228), (s * .585, .425, .228)], .017, q, k, 5, cap=False)]
    if q < 2: m += [T([(-.585, .41, z), (.585, .41, z)], .013, q, k, 5, cap=False) for z in (-.17, .17)]
    return join(m)


@prop("umpire", (10, 30, 80, 180), box=(.72, 2.2, 1.0), near=2, shade=1.)
def umpire(q):
    """High chair of the umpire beside a tennis net, with a drum of drinking water on its shelf."""
    a, w, k = I["aluminium"], I["white"], I["black"]; r = .02; m = []
    for s in (-1, 1):
        m += [T([(s * .30, 0, -.50), (s * .235, 1.50, -.17)], r, q, a, 7, cap=False), T([(s * .31, .06, .46), (s * .235, 1.50, .22), (s * .235, 2.18, .30)], r, q, a, 7, cap=False), T(fillet([(s * .27, 1.50, -.20), (s * .27, 1.80, -.23), (s * .27, 1.80, .24)], .08, (4, 2, 1, 1)[q]), .017, q, k, 6)]
        if q < 2: m.append(L([(.055, -.018), (.06, 0), (.055, .018)], q, 12, k).rz(90).move(s * .335, .06, .46))
    for i, y in enumerate((.28, .56, .84, 1.12)): t = y / 1.5; m.append(B(2 * (.30 - .065 * t), .022, .075, q, a, (0, y, -.50 + .33 * t), 0))
    m += [B(.50, .035, .42, q, w, (0, 1.50, .02), .008), B(.46, .16, .022, q, w, (0, 1.98, .275), .006), B(.46, .16, .022, q, w, (0, 1.72, .245), .006), B(.44, .025, .26, q, a, (0, 1.02, -.36), .004), B(.36, .022, .34, q, w, (.42, 1.80, -.02), .006)]
    if q < 3: m.append(L([(.14, 0), (.145, .02), (.145, .30), (.13, .32), (.135, .34), (.125, .355), (0, .36)], q, 18, w, cap=False).move(.42, 1.822, -.02))
    if q < 2: m.append(T([(.42, 1.86, -.165), (.42, 1.86, -.20)], .012, q, k, 6))
    return join(m)


@prop("table_picnic", (8, 25, 65, 140), box=(1.67, .74, .85), near=2, shade=1.2)
def table_picnic(q):
    k = I["teak"]; n = (9, 5, 1, 1)[q]; m = [slat((-.83, .73, z), (.83, .73, z), .84 / n - (.008 if n > 1 else 0), .024, q, k) for z in (np.arange(n) - (n - 1) / 2) * .84 / n]
    for s in (-1, 1): m += [B(.08, .70, .08, q, k, (s * .58, 0, z)) for z in (-.16, .16)] + ([B(.07, .07, .70, q, k, (s * .58, 0, 0)), B(.06, .07, .74, q, k, (s * .58, .64, 0))] if q < 2 else [])
    return join(m)


@prop("bench_stone", (10, 30, 80, 180), box=(1.5, .46, .42), near=2, shade=1., seat="bench", seats=[(-.4, .46, 0, 0), (.4, .46, 0, 0)])
def bench_stone(q): return join([box(1.5, .11, .42, .008 if q == 0 else 0, I["caststone"], (0, .35, 0))] + [box(.13, .35, .34, .01 if q == 0 else 0, I["caststone"], (s * .5, 0, 0), foot=True) for s in (-1, 1)])
@prop("bench_white", (10, 30, 80, 200), box=(2.4, .46, .5), near=2, shade=1.4, seat="bench", seats=[(-.8, .46, 0, 0), (0, .46, 0, 0), (.8, .46, 0, 0)])
def bench_white(q): return join([box(2.4, .10, .5, .012 if q == 0 else 0, I["white"], (0, .36, 0))] + [box(.09, .36, .42, .008 if q == 0 else 0, I["zinc"], (s * .85, 0, 0), foot=True) for s in (-1, 1)])


@prop("bin", (7, 22, 60, 150), post=(.33, 1.1), near=2, shade=.95)
def bin_(q):
    k, d = I["tintpaint"], I["under"]; m = []; W = lambda y: .285 + .055 * np.clip((y - .60) / .24, 0, 1) ** 1.8
    if q >= 2: n = 8 if q == 2 else 5; return join([lathe([(.27, .05), (.28, .6), (.33, .84)], n, k, cap=False), lathe([(.26, .80), (0, .80)], n, d, cap=False), lathe([(.34, 1.02), (.25, 1.08), (0, 1.12)], n, k, cap=False), lathe([(0, 1.02), (.34, 1.02)], n, d, cap=False)] + ([box(.02, .22, .02, 0, k, (s * .27, .82, 0)) for s in (-1, 1)] if q == 2 else []))
    n = 30 if q == 0 else 18; ys = [.075, .55, .68, .77, .84] if q == 0 else [.075, .62, .84]; w = .019 if q == 0 else .030; t = .009
    f = [(W(y), y) for y in ys]; s1 = []
    for (r0, y0), (r1, y1) in zip(f[:-1], f[1:]):
        s1.append([(-w, y0, -r0), (-w, y1, -r1), (w, y1, -r1), (w, y0, -r0)])
        if q == 0: s1 += [[(w, y0, -r0), (w, y1, -r1), (w, y1, -r1 + t), (w, y0, -r0 + t)], [(-w, y0, -r0 + t), (-w, y1, -r1 + t), (-w, y1, -r1), (-w, y0, -r0)]]
    s1.append([(-w, .84, -W(.84)), (-w, .84, -W(.84) + t), (w, .84, -W(.84) + t), (w, .84, -W(.84))]); m.append(around(Mesh(s1, None, k), n))
    sg = 24 if q == 0 else 10; hoop = lambda y, r, h, t: lathe([(r - t, y - h), (r, y - h), (r, y + h), (r - t, y + h)], sg, k, cap=False)
    m += [hoop(.10, .278, .019, .008), hoop(.80, W(.80) - .009, .016, .008), lathe([(.262, .06), (.262, .80), (.24, .81), (.235, .80), (.235, .55), (0, .55)], sg // 2 + 2, d, cap=False)] + ([lathe([(.268, .755), (.272, .80), (.268, .822), (.255, .826), (.242, .815), (.232, .70)], sg, I["liner"], cap=False).warp(lambda p: p * np.c_[1 + .018 * np.sin(np.arctan2(p[:, 2], p[:, 0]) * 9), 1 + .012 * np.sin(np.arctan2(p[:, 2], p[:, 0]) * 7 + 1), 1 + .018 * np.sin(np.arctan2(p[:, 2], p[:, 0]) * 9)])] if q == 0 else [])
    m += [L([(.345, 1.018), (.352, 1.024), (.350, 1.034), (.325, 1.052), (.26, 1.082), (.17, 1.105), (.08, 1.117), (0, 1.12)], q, 26, k, cap=False), lathe([(0, 1.092), (.24, 1.066), (.345, 1.018)], sg, k, cap=False)]
    m += [around(tube([(0, .80, -.315), (0, .90, -.318), (0, 1.0, -.29), (0, 1.045, -.28)], .009, 5 if q == 0 else 4, k, cap=False, flat=(1.6, .6)), 4, a0=45)]; m += [around(lathe([(.03, 0), (.03, .075), (.02, .075)], 6, k).move(0, 0, -.2), 3)] if q == 0 else []
    return join(m)


@prop("rack_wave", (7, 20, 55, 120), box=(2.6, 1.0, .12), near=2)
def rack_wave(q):
    """Bicycle rack of one thick black tube that goes up and down six times; its ends stand on two upright flat bars that lie across on the paving."""
    H, lo, w, N, n = .97, .15, .23, 12, (7, 4, 2, 1)[q]; r = w / 2; x0 = -(N - 1) * r; p = [(x0, .05, 0)]
    for i in range(N - 1): a = np.linspace(np.pi, 0, n + 1); s = 1 if i % 2 == 0 else -1; p += [(x0 + (i + .5) * w + r * np.cos(t), (H - r if s > 0 else lo + r) + s * r * np.sin(t), 0) for t in a]
    m = T([*p, (-x0, .05, 0)], .030, q, I["black"], 10, cap=False); return join([m] + [B(.045, .085, .88, q, I["black"], (s * x0, 0, 0), .003) for s in (-1, 1)]) if q < 2 else thin(m, .027)


@prop("hoop", (6, 18, 50, 110), box=(.62, .86, .06), near=2)
def hoop(q): p = fillet([(-.30, 0, 0), (-.30, .86, 0), (.30, .86, 0), (.30, 0, 0)], .16, (7, 3, 1, 1)[q]); m = T(p, .024, q, I["black"], 10, cap=False); return join([m] + [L([(.05, 0), (.05, .008), (.026, .012)], 0, 10, I["black"]).move(s * .30, 0, 0) for s in (-1, 1)]) if q == 0 else (thin(m, .022) if q > 1 else m)


@prop("boa", (7, 20, 55, 120), box=(1.5, .88, .7), near=2)
def boa(q):
    n = (26, 12, 7, 5)[q]; N = 4; t = np.linspace(0, N, N * n + 1); p = np.c_[(t / N - .5) * 1.5, .435 - .41 * np.cos(2 * np.pi * t), .41 * np.sin(2 * np.pi * t)]; m = T(p, .024, q, I["black"], 8); return thin(m, .022) if q > 1 else m


@prop("bike", (6, 18, 50, 110), near=2, shade=.9)
def bike(q):
    """City bicycle, 1.7 m long, wheels in the YZ plane, front toward -Z."""
    k, r, t = I["tintpaint"], I["black"], I["rubber"]; H = .345; zf, zr = -.53, .52; n = (20, 12, 8, 6)[q]; m = []
    w = lambda z: tube([(0, H + .335 * np.sin(a), z + .335 * np.cos(a)) for a in np.linspace(0, 2 * np.pi, n + 1)[:-1]], .017, (6, 4, 3, 3)[q], t, closed=True)
    for z in (zf, zr):
        m.append(w(z))
        if q == 0: m += [tube([(0, H + .312 * np.sin(a), z + .312 * np.cos(a)) for a in np.linspace(0, 2 * np.pi, n + 1)[:-1]], .009, 4, I["aluminium"], closed=True), rod((-.05, H, z), (.05, H, z), .018, 8, I["aluminium"])] + [rod((.02 * (-1) ** i, H + .02 * np.sin(a), z + .02 * np.cos(a)), (0, H + .31 * np.sin(a), z + .31 * np.cos(a)), .0014, 3, I["steel"], cap=False) for i, a in enumerate(np.linspace(0, 2 * np.pi, 19)[:-1])]
    S, HT, BB, HB = (0, .80, .20), (0, .86, -.34), (0, .29, .07), (0, .72, -.385); pr = (0, H, zr); pf = (0, H, zf); nn = (8, 5, 3, 3)[q]; F = lambda a, b, rr, mm=k: m.append(tube([a, b], rr if q < 2 else rr * 1.2, nn, mm, cap=False))
    F(BB, S, .016); F(S, (0, .80, -.355), .015); F(BB, HB, .018); F(HB, HT, .02)
    for s in (-1, 1): F((s * .015, .29, .09), (s * .05, H, zr), .009); F((s * .015, .77, .20), (s * .05, H, zr), .008); F((s * .02, .72, -.385), (s * .045, H, zf), .011)
    F(S, (0, .93, .235), .013, I["aluminium"]); m.append(prism([(-.02, -.15), (.02, -.15), (.07, .06), (.055, .12), (-.055, .12), (-.07, .06)], .045, r, .012 if q == 0 else 0).rx(-90).move(0, .955, .24)); F(HT, (0, .985, -.36), .013, I["aluminium"]); m.append(T([(-.29, 1.03, -.26), (-.22, 1.03, -.30), (-.05, .99, -.36), (.05, .99, -.36), (.22, 1.03, -.30), (.29, 1.03, -.26)], .012, q, r, 8))
    if q < 2: m += [lathe([(0, .012), (.092, .012), (.092, -.004), (0, -.004)], 16 if q == 0 else 8, r, cap=False).rz(-90).move(.045, .29, .07), rod((.05, .29, .07), (.06, .13, .02), .008, 5, r), rod((-.05, .29, .07), (-.06, .45, .12), .008, 5, r), B(.09, .02, .055, 0 if q == 0 else 1, r, (.11, .12, .02)), B(.09, .02, .055, 0 if q == 0 else 1, r, (-.11, .44, .12))]
    return join(m)


@prop("phone", (9, 28, 75, 260), post=(.16, 2.9), near=2, lamp=(0, 2.98, 0, "bollard"), shade=.6)
def phone(q):
    b, w = I["bluepaint"], I["signblue"]; m = [box(.24, 2.42, .19, .015 if q == 0 else 0, b, (0, .03, 0), foot=q > 0)]
    m += [panel(.15, 1.0, w, (0, 1.36, -.0965), R["police"]), quad((.1215, 1.36, .075), (.1215, 1.36, -.075), (.1215, 2.36, -.075), (.1215, 2.36, .075), w, ((R["police"][0], R["police"][1]), (R["police"][2], R["police"][1]), (R["police"][2], R["police"][3]), (R["police"][0], R["police"][3]))), quad((-.1215, 1.36, -.075), (-.1215, 1.36, .075), (-.1215, 2.36, .075), (-.1215, 2.36, -.075), w, ((R["police"][0], R["police"][1]), (R["police"][2], R["police"][1]), (R["police"][2], R["police"][3]), (R["police"][0], R["police"][3])))] if q < 3 else []
    if q < 2: m += [B(.30, .03, .26, q, I["concrete"], b=.006), B(.17, .27, .012, q, I["steel"], (0, .92, -.1), .004), L([(.022, 0), (.022, .012), (.018, .016), (0, .016)], q, 10, I["signred"] if False else I["yellow"]).rx(-90).move(-.03, 1.02, -.108), B(.07, .06, .006, q, I["perfblack"], (0, 1.10, -.108), .002)]
    a = [(0, 2.3, .11), (0, 2.62, .16), (0, 2.80, .12), (0, 2.82, 0)] ; p = bezier(*a, (10, 5, 2, 1)[q]); m.append(T(p, .026, q, b, 8)); m += [L([(.055, 2.80), (.06, 2.82), (.06, 2.86), (.05, 2.87)], q, 12, I["white"]), L([(.05, 2.865), (.058, 2.89), (.056, 2.95), (.042, 2.995), (.018, 3.015), (0, 3.018)], q, 12, I["bluelight"], cap=False)]
    if q < 2: m += [L([(.0, 2.60), (.045, 2.612), (.07, 2.64), (.072, 2.66)], q, 12, I["gloss"], cap=False), L([(.076, 2.655), (.078, 2.70), (.05, 2.74), (.02, 2.80)], q, 12, I["white"], cap=False)]
    return join(m)


def hexa(r, h, y, mat, q, b=.01, n=6): c = ring(n, r, np.pi / n); return prism(c, h, mat, b if q == 0 else 0).rx(-90).move(0, y + h / 2, 0)
@prop("kiosk", (12, 35, 90, 260), post=(.75, 2.6), near=2, shade=1.7)
def kiosk(q):
    m = [hexa(.98, .10, 0, I["concrete"], q), hexa(.86, .08, .10, I["concrete"], q), hexa(.98, .05, 2.52, I["bronzepaint"], q, .012)]; r = .70; c = ring(6, r, np.pi / 6); roof = lathe([(.98, 2.57), (.12, 2.72), (0, 2.73)], 6, I["bronzepaint"], cap=False, ph=np.pi / 6, S=5.); m.append(roof)
    if q < 2: m.append(L([(.05, 2.72), (.05, 2.76), (.07, 2.79), (.085, 2.83), (.07, 2.88), (.04, 2.90), (0, 2.91)], q, 12, I["copper"], cap=False))
    for i in range(6):
        a = 60 * i; m.append(B(.07, 2.36, .07, q, I["cream"], (0, .18, 0), .008).ry(30).move(c[i, 0] * 1.0, 0, c[i, 1]) if q < 3 else None)
        w = r - .05; pn = panel(w, 2.0, I["signnavy"], (0, .36, 0), R["map"] if i % 3 == 0 else R["way"] if i % 3 == 1 else R["blank"]) if q < 3 else None
        if i % 3 == 0 and pn: pn = join([panel(w, 1.24, I["signnavy"], (0, 1.12, 0), R["blank"]), panel(w, .76, I["signnavy"], (0, .36, 0), R["blank"]), panel(w * .92, w * .92, I["signbeige"], (0, 1.15, -.006), R["map"])])
        if i % 3 == 1 and pn: pn = join([panel(w, 2.0, I["signnavy"], (0, .36, 0), R["blank"]), panel(w * .92, w * 1.22, I["signnavy"], (0, 1.1, -.006), R["way"])])
        m.append(pn.move(0, 0, -r * np.cos(np.pi / 6) + .012).ry(a + 30) if pn else None)
    if q == 3: m.append(hexa(.70, 2.3, .18, I["navy"], 1))
    return join(m)


@prop("directory", (10, 30, 80, 200), post=(.14, 2.2), near=2, shade=.6)
def directory(q):
    k = I["black"]; m = base_post(q) if q < 2 else [lathe([(.13, 0), (.10, .28), (.062, .33)], 6, k, cap=False)]; m.append(L([(.062, .33 if q > 1 else .81), (.055, 1.12)], q, 12, k, cap=False)); m.append(box(.80, 1.06, .16, .012 if q == 0 else 0, I["navy"], (0, 1.10, 0)))
    for s in (0, 1): m += [panel(.66, .66, I["signbeige"], (0, 1.24, -.0815), R["map"], False).ry(180 * s), panel(.5, .1, I["signnavy"], (0, 1.97, -.0815), (R["visitor"][0], 0, 0, 0) if False else R["blank"]).ry(180 * s)]
    return join(m)


@prop("sign_building", (10, 30, 80, 200), box=(1.40, 1.36, .1), near=2)
def sign_building(q):
    """Campus sign: the name on a blue panel with a fine white border, the address on a second one below, black posts and a flat arch over them (the crest in the arch is left out)."""
    k = I["black"]; n = I["navy"]; m = []; W = 1.21; a = .80; h = .43; b = .26; y = a - .025 - b             # the name stands above a, the address below it
    for s in (-1, 1): m.append(B(.085, 1.35, .085, q, k, (s * (W / 2 + .045), 0, 0), .006, foot=True))
    m += [box(W, h + b + .025, .035, 0, k, (0, y, 0)), box(W, h, .05, .004 if q == 0 else 0, n, (0, a, 0)), box(W, b, .05, .004 if q == 0 else 0, n, (0, y, 0))] if q < 3 else [box(W, h + b, .05, 0, n, (0, y, 0))]
    if q < 3: m += [B(W, .028, .028, q, k, (0, 1.315, 0), .003), T([(-W / 2, 1.265, 0), (-W / 4, 1.292, 0), (0, 1.302, 0), (W / 4, 1.292, 0), (W / 2, 1.265, 0)] if q < 2 else [(-W / 2, 1.265, 0), (0, 1.30, 0), (W / 2, 1.265, 0)], .008, q, k, 6, cap=False)]
    f = [box(w_, h_, .0012, 0, I["white"], (x, y_, -.0255)) for w_, h_, x, y_ in ((W - .07, .009, 0, a + .035), (W - .07, .009, 0, a + h - .044), (.009, h - .07, -(W / 2 - .035), a + .035), (.009, h - .07, W / 2 - .035, a + .035))] if q < 2 else []
    e = (panel(W - .10, (W - .10) * .2148, I["signnavy"], (0, a + (h - (W - .10) * .2148) / 2, -.0258), (0, .3125, 1, 1)) + panel(W - .10, (W - .10) * .0977, I["signnavy"], (0, y + (b - (W - .10) * .0977) / 2, -.0258), (0, 0, 1, .3125))).ex(INST)
    return join(m + [t.ry(180 * s) for s in (0, 1) for t in [*f, e]])


@prop("sign_beige", (10, 30, 80, 200), box=(1., 1.45, .22), near=2, shade=1.1)
def sign_beige(q):
    m = [box(1.05, .20, .30, .015 if q == 0 else 0, I["concrete"], foot=True), box(.80, 1.12, .10, .006 if q == 0 else 0, I["cream"], (0, .24, 0)), box(.80, .16, .11, .004 if q == 0 else 0, I["black"], (0, 1.22, 0))]
    for s in (-1, 1): m.append(L([(.045, .18), (.045, 1.42), (.03, 1.44), (0, 1.445)], q, 12, I["cream"], cap=False).move(s * .44, 0, 0))
    return join(m + [panel(.74, .94, I["signcream"], (0, .26, -.0515), R["way"]).ry(180 * s) for s in (0, 1)])


@prop("sign_way", (10, 30, 80, 200), box=(.9, 2.2, .1), near=2)
def sign_way(q):
    k = I["black"]; m = [box(.78, 1.10, .04, .004 if q == 0 else 0, I["navy"], (0, 1.12, 0))] + [panel(.74, .986, I["signnavy"], (0, 1.18, -.0212), R["way"]).ry(180 * s) for s in (0, 1)]
    for s in (-1, 1): m += [L([(.03, 0), (.03, 2.28), (.04, 2.29), (.04, 2.31), (.02, 2.33), (.03, 2.36), (.02, 2.39), (0, 2.395)], q, 10, k, cap=False).move(s * .42, 0, 0)]
    return join(m)


def _post(q, h, r=.03, mat=None): m = L([(r, 0), (r, h)], q, 8, mat or I["black"]); return thin(m, r) if q > 1 else m
@prop("sign_street", (10, 32, 80, 180), post=(.05, 3.), near=2)
def sign_street(q):
    m = [_post(q, 3.0, .032)]; m.append(L([(.032, 3.0), (.045, 3.01), (.045, 3.03), (.02, 3.045), (.035, 3.075), (.02, 3.105), (0, 3.11)], q, 10, I["black"], cap=False) if q < 2 else None)
    for i, (y, a) in enumerate(((2.78, 0), (2.56, 90))): m.append(join([box(.80, .17, .012, .002 if q == 0 else 0, I["black"], (.44, y, 0))] + [panel(.78, .1625, I["signblack"], (.44, y + .004, -.0065), (0, 0, 1, 1)).ex(INST if i == 0 else INST2), panel(.78, .1625, I["signblack"], (-.44, y + .004, -.0065), (0, 0, 1, 1)).ry(180).ex(INST if i == 0 else INST2)]).ry(a))
    return join(m)


@prop("sign_stop", (10, 32, 90, 220), post=(.05, 2.8), near=2)
def sign_stop(q):
    c = ring(8, .381, np.pi / 8); m = [_post(q, 2.95, .025, I["zinc"]), prism(c, .004, I["signback"]).move(0, 2.52, -.028)] if q < 2 else [_post(q, 2.9, .025, I["zinc"]), prism(c, .004, I["signback"]).move(0, 2.52, -.028)]
    r = R["stop"]; f = disc(8, .379, I["signred"], ph=np.pi / 8).rx(-90); f.T = np.stack([r[0] + (r[2] - r[0]) * (.5 - f.P[..., 0] / .72), r[1] + (r[3] - r[1]) * (.5 + f.P[..., 1] / .72)], 2); m.append(f.move(0, 2.52, -.0315)); return join(m)


def _plate(q, w, h, y, mat, rect, turn=0., post=None, top=None, r=.025):
    m = [_post(q, top or y + h + .02, r, post or I["zinc"])]; p = join([box(w, h, .004, 0, I["signback"], (0, -h / 2, 0)), panel(w * .995, h * .995, mat, (0, -h / 2, -.0035), rect)]); m.append(p.rz(turn).move(0, y + h / 2, -r - .003)); return join(m)


@prop("sign_ped", (10, 32, 90, 220), post=(.05, 2.6), near=2)
def sign_ped(q):
    m = [_post(q, 3.05, .025, I["zinc"])]; r = R["ped"]; s = .38 * 2 ** .5; c = [(0, -s), (s, 0), (0, s), (-s, 0)]; m += [prism(c, .004, I["signback"]).move(0, 2.52, -.028), quad((0, 2.52 - s * .99, -.0315), (-s * .99, 2.52, -.0315), (0, 2.52 + s * .99, -.0315), (s * .99, 2.52, -.0315), I["signyellow"], (((r[0] + r[2]) / 2, r[1]), (r[2], (r[1] + r[3]) / 2), ((r[0] + r[2]) / 2, r[3]), (r[0], (r[1] + r[3]) / 2)))]
    return join(m + ([_plate(q, .6, .3, 1.62, I["signyellow"], R["arrow"], top=1.63)] if q < 3 else []))
@prop("sign_speed", (10, 32, 90, 200), post=(.05, 2.6), near=2)
def sign_speed(q): return _plate(q, .61, .76, 2.0, I["signwhite"], (0, 0, 1, 1)).ex(0) if False else join([_post(q, 2.78, .025, I["zinc"]), box(.61, .76, .004, 0, I["signback"], (0, 2.0, -.028)), panel(.605, .755, I["signwhite"], (0, 2.002, -.0315), (0, 0, 1, 1)).ex(INST)])
@prop("sign_permit", (9, 26, 70, 130), post=(.04, 2.), near=1)
def sign_permit(q): return join([_post(q, 2.1, .022), box(.31, .46, .004, 0, I["black"], (0, 1.62, -.025)), panel(.305, .38, I["signnavy"], (0, 1.665, -.0275), R["permit"]), panel(.305, .038, I["signnavy"], (0, 1.625, -.0275), R["blank"])])
@prop("sign_nopark", (9, 26, 70, 130), post=(.04, 2.), near=1)
def sign_nopark(q): return join([_post(q, 2.25, .022, I["zinc"]), box(.31, .40, .004, 0, I["signback"], (0, 1.82, -.025)), panel(.305, .385, I["signwhite"], (0, 1.827, -.0275), R["nopark"])])
@prop("sign_visitor", (10, 30, 80, 160), post=(.05, 2.4), near=1)
def sign_visitor(q): return join([_post(q, 2.5, .03), box(.62, .62, .03, .004 if q == 0 else 0, I["navy"], (0, 1.85, -.045))] + [panel(.6, .6, I["signnavy"], (0, 1.86, -.0615), R["visitor"])])


@prop("sign_shuttle", (10, 32, 80, 200), post=(.06, 3.), near=2)
def sign_shuttle(q):
    m = [_post(q, 3.05, .038), box(.50, .74, .03, .004 if q == 0 else 0, I["navy"], (.30, 2.24, 0)), box(.30, 1.56, .03, .004 if q == 0 else 0, I["cream"], (.20, .62, 0))]
    for s in (0, 1): x = .30 if s == 0 else -.30; m += [panel(.48, .72, I["signnavy"], (x, 2.25, -.0156), R["busstop"]).ry(180 * s), panel(.25, 1.5, I["signcream"], (.20 if s == 0 else -.20, .65, -.0156), R["shuttlev"]).ry(180 * s)]
    return join(m)


@prop("shelter", (16, 45, 110, 330), near=2, shade=4.2, proxy=1, solid=[(0, 0, .72, 3.7, 2.3, .06), (-1.85, 0, 0, .06, 2.3, 1.4), (1.85, 0, 0, .06, 2.3, 1.4), (0, 0, .38, 2.6, .45, .4)], seat="bench", seats=[(-.9, .46, .36, 0), (0, .46, .36, 0), (.9, .46, .36, 0)])
def shelter(q):
    k = I["black"]; g = I["glass"]; W, D, H = 3.8, 1.5, 2.35; m = []
    for x in (-W / 2, -W / 6, W / 6, W / 2): m += [B(.07, H, .07, q, k, (x, 0, D / 2 - .03), .006, foot=True), B(.05, .07, D + .35, q, k, (x, H, -.1), .005)]
    for x in (-W / 2, W / 2): m.append(B(.07, H, .07, q, k, (x, 0, -D / 2 + .03), .006, foot=True))
    for z in (-D / 2 + .03, D / 2 - .03): m.append(B(W + .07, .09, .06, q, k, (0, H, z), .006))
    n = (8, 4, 2, 1)[q]; arc = lambda u, v, o: ((u - .5) * (W + .5), H + .13 + .22 * np.sin(np.pi * v) + o, (.5 - v) * (D + .55) - .05); m += [grid(lambda u, v: arc(u, v, .03), 1, n, I["bronzepaint"]), grid(lambda u, v: arc(1 - u, v, 0.), 1, n, I["bronzepaint"]).mat(I["white"])]
    if q < 2: m += [grid(lambda u, v: ((u - .5) * (W + .5), H + .13 + v * .03, D / 2 + .225), 1, 1, k), grid(lambda u, v: ((.5 - u) * (W + .5), H + .13 + v * .03, -D / 2 - .325), 1, 1, k)]
    for i in range(3): x = (i - 1) * W / 3; m.append(join([box(W / 3 - .1, 1.75, .012, 0, g, (x, .30, D / 2 - .03))])); m.append(B(W / 3 - .07, .05, .05, q, k, (x, .25, D / 2 - .03))); m.append(B(W / 3 - .07, .05, .05, q, k, (x, 2.05, D / 2 - .03)))
    for x in (-W / 2, W / 2): m += [box(.012, 1.75, D - .14, 0, g, (x, .30, 0)), B(.05, .05, D - .1, q, k, (x, .25, 0)), B(.05, .05, D - .1, q, k, (x, 2.05, 0))]
    m += [slat((-1.3, .45, z), (1.3, .45, z), .085, .03, q, I["black"] if q > 1 else I["teak"]) for z in ((.24, .34, .44) if q < 2 else (.34,))] + [B(.05, .43, .3, q, k, (x, 0, .34)) for x in (-1.1, 0, 1.1)]; return join(m)


LONG = dict(W=6.2, D=1.62, seats=[(b + e, .43, .41, 0) for b in (1.1, -1.68) for e in (-.58, 0, .58)])
@prop("shelter_long", (16, 45, 110, 330), near=2, shade=5.2, proxy=1, solid=[(0, 0, .81, 6.35, 2.3, .13), (-3.1, 0, 0, .1, 2.3, 1.7), (3.1, 0, 0, .1, 2.3, 1.7), (0, 0, -.81, .1, 2.4, .1), (1.1, 0, .44, 1.85, .9, .56), (-1.68, 0, .44, 1.85, .9, .56)], seat="bench", seats=LONG["seats"])
def shelter_long(q):
    """The long shelter of the shuttle stops round Woodruff Circle: six posts, an arched roof of smoked plastic on seven curved ribs, lower behind than in front, glass behind and at both ends, two teak benches (photograph nelson_000;
    size, height and place of the roofs from the laser survey of 2018)."""
    k, g = I["black"], I["glass"]; W, D, R = LONG["W"], LONG["D"], 6.9; zb = D / 2; Y = lambda t: 2.34 + 1.02 * t - .80 * t * t; Z = lambda t: zb + .30 - t * (D + .50); n = (10, 5, 2, 1)[q]; m = []
    for x in (-W / 2, 0, W / 2):
        m += [B(.13, 2.25, .13, q, k, (x, 0, zb), .008, foot=True), B(.085, 2.48, .085, q, k, (x, 0, -zb), .006, foot=True)]
        if q < 2: m += [L([(.18, 0), (.18, .035), (.165, .05), (.08, .055)], q, 16, k, cap=False).move(x, 0, zb), B(.15, .022, .15, q, k, (x, 0, -zb), .003)]
    m += [B(W + .30, .10, .11, q, k, (0, 2.24, zb), .008), B(W + .22, .09, .075, q, k, (0, 2.47, -zb), .006)]
    if q < 3:
        t = np.linspace(.11, .93, n + 1); rib = [(-Z(v), Y(v) - .004) for v in t] + [(-Z(v), Y(v) - .10 + .035 * v) for v in t[::-1]]; m += [prism(rib, .055, k).ry(90).move((i - 3) * W / 6, 0, 0) for i in range(7)]
    m += [grid(lambda u, v: ((u - .5) * R, Y(v) + .018, Z(v)), 1, n, I["bronzepaint"]), grid(lambda u, v: ((.5 - u) * R, Y(v), Z(v)), 1, n, I["smokedroof"])]
    if q < 2:
        m += [grid(lambda u, v: ((u - .5) * R, Y(0) + v * .018, Z(0)), 1, 1, k), grid(lambda u, v: ((.5 - u) * R, Y(1) + v * .018, Z(1)), 1, 1, k)] + [grid(lambda u, v, s=s: (s * R / 2, Y(u if s > 0 else 1 - u) + v * .018, Z(u if s > 0 else 1 - u)), n, 1, k) for s in (-1, 1)]
    for s in (-1, 1): m += [box(W / 2 - .15, 1.98, .012, 0, g, (s * W / 4, .14, zb)), box(.012, 1.86, D - .14, 0, g, (s * W / 2, .14, 0)), B(.05, .17, D - .10, q, k, (s * W / 2, 2.03, 0), .004)]
    if q < 2:
        m += [disc(16, .095, I["signwhite"]).rz(-90 * s).move(W / 2 + s * .027, 2.115, z) for z in (-.36, -.60) for s in (-1, 1)] + [disc(12, .062, I["signnavy"]).rz(-90 * s).move(W / 2 + s * .029, 2.115, z) for z in (-.36, -.60) for s in (-1, 1)]
        m += [B(.085, .86, .06, q, I["gunmetal"], (-.56, 0, .50), .004, foot=True), B(.17, .30, .13, q, I["signwhite"], (-.56, .84, .49), .012), B(.10, .012, .012, q, k, (-.56, 1.0, .422), .002)]
    if q < 3: m += [_bench(q, I["teaknew"]).tf(np.diag([1.2, 1., 1.])).move(x, 0, .44) for x in (1.1, -1.68)]
    return join(m)


HYD = [(.13, 0), (.13, .05), (.10, .06), (.095, .09), (.095, .40), (.125, .41), (.125, .45), (.105, .46), (.105, .56), (.125, .565), (.125, .585), (.115, .60), (.095, .66), (.055, .70), (.03, .71), (.03, .755), (0, .76)]
@prop("hydrant", (7, 22, 60, 120), post=(.15, .75), near=2, shade=.5)
def hydrant(q):
    y = I["yellow"]; m = [L(HYD, q, 14, y, cap=False)]; n = lambda r, l: L([(r, 0), (r, l - .03), (r + .018, l - .028), (r + .018, l), (r * .5, l + .005), (r * .4, l + .03), (0, l + .03)], q, 10, y, cap=False)
    if q < 3: m += [n(.055, .17).rx(-90).move(0, .50, 0), n(.036, .15).rz(90).move(0, .50, 0), n(.036, .15).rz(-90).move(0, .50, 0)]
    if q == 0: m.append(around(L([(.012, 0), (.012, .02), (0, .024)], 0, 6, I["zinc"]).move(0, .45, .115), 8))
    return join(m)


@prop("gate", (12, 35, 90, 220), near=2, solid=[(0, 0, 0, .4, 1.1, .4)], shade=.9)
def gate(q):
    """Lift gate: cabinet at the origin, arm toward +X (3.4 m)."""
    m = [box(.36, 1.02, .36, .02 if q == 0 else 0, I["yellow"], (0, .06, 0)), box(.44, .06, .44, 0, I["concrete"], foot=True), box(.26, .04, .26, .01 if q == 0 else 0, I["black"], (0, 1.08, 0))]; n = 9
    for i in range(n if q < 2 else 3): w = 3.4 / (n if q < 2 else 3); m.append(box(w, .095, .035, 0, I["redcloth"] if False else (I["signred"] if i % 2 else I["white"]), (.25 + w * (i + .5), .92, -.22)))
    for e in m: e.X[:] = 0
    for e in m:
        s = e.M == I["signred"]; e.T[s] = (R["blank"][0] + .002, R["blank"][1] + .002)
    m.append(L([(.07, 0), (.07, .05), (.05, .06)], q, 12, I["black"]).rx(-90).move(.08, .965, -.18)); return join(m)


@prop("ticket", (10, 28, 70, 150), near=2, solid=[(0, 0, 0, .35, 1.3, .3)], shade=.7)
def ticket(q): return join([box(.32, 1.25, .28, .02 if q == 0 else 0, I["navy"], (0, .05, 0)), box(.40, .05, .36, 0, I["concrete"], foot=True), panel(.24, .16, I["signwhite"], (0, 1.02, -.1412), R["ticket"]), box(.20, .10, .01, 0, I["gloss"], (0, .86, -.142)), L([(.02, 0), (.02, .012), (0, .013)], min(q, 2), 8, I["steel"]).rx(-90).move(.05, .78, -.141)])


@prop("table_round", (8, 24, 65, 140), post=(.42, .74), near=2, shade=.9)
def table_round(q): k = I["perfgrey"]; m = [L([(.455, .715), (.46, .725), (.455, .737), (.44, .74), (0, .74)], q, 24, k, cap=False), lathe([(0, .722), (.45, .715)], (24, 12, 6, 4)[q], k, cap=False), L([(.028, .02), (.028, .72)], q, 10, I["zinc"], cap=False)]; m += [T([(0, .10, 0), (0, .06, .15), (0, .012, .30)], .016, q, I["zinc"], 6).ry(45 + 90 * i) for i in range(4)] if q < 3 else []; return join(m)
@prop("table_square", (8, 24, 65, 140), box=(.76, .74, .76), near=2, shade=.95)
def table_square(q): k = I["black"]; return join([box(.76, .03, .76, .006 if q == 0 else 0, k, (0, .715, 0)), L([(.035, .02), (.035, .715)], q, 10, k, cap=False), box(.56, .025, .56, .008 if q == 0 else 0, k)])


@prop("table_pale", (8, 24, 65, 140), box=(.76, .74, .76), near=2, shade=.95)
def table_pale(q): return table_square(q).mat(I["tintpaint"])


CHAIR = dict(post=(.27, .8), near=1, shade=.62, seat="chair", seats=[(0, .45, 0, 0)])
@prop("chair", (6, 18, 45, 90), **CHAIR)
def chair(q):
    """Metal cafe chair with arms: tube frame, perforated seat and back."""
    k, z = I["tintpaint"], I["perfgrey"]; m = []; x = .255
    for s in (-1, 1): m.append(T(fillet([(s * x, 0, -.24), (s * x, .65, -.22), (s * x, .67, .10), (s * x * .92, .82, .20)], .06, (5, 2, 1, 1)[q]), .0115, q, k, 7)); m.append(T([(s * x * .92, .82, .20), (s * x * .96, .44, .16), (s * x, 0, .28)], .0115, q, k, 7))
    if q < 3: m.append(T(fillet([(-x * .92, .82, .20), (-x * .7, .845, .215), (x * .7, .845, .215), (x * .92, .82, .20)], .05, 3), .0115, q, k, 7))
    n = (5, 3, 1, 1)[q]; f = lambda u, v: ((u - .5) * .47, .445 - .018 * np.sin(np.pi * v) + (.012 if v == 0 else 0), -.22 + .39 * v); g = lambda u, v: ((u - .5) * .45, .50 + .31 * v, .165 + .045 * v + .035 * (1 - (2 * u - 1) ** 2)); sm = k
    for h in (f, g): a = grid(h, n, max(1, n - 2), sm, uv=(.47, .4)); m += [a, a.flipped().move(0, -.002 if h is f else 0, 0 if h is f else .002)]
    return join(m)


@prop("chair_shell", (6, 18, 45, 90), **CHAIR)
def chair_shell(q):
    """Moulded plastic shell on a wire sled base."""
    k = I["tintplastic"]; n = (8, 4, 2, 2)[q]; prof = spline([(-.23, .435), (-.20, .448), (0, .432), (.13, .43), (.19, .47), (.215, .60), (.245, .80), (.255, .83)], 3) if q == 0 else np.array([(-.22, .445), (.12, .43), (.2, .5), (.25, .82)] if q == 1 else [(-.22, .445), (.18, .43), (.25, .82)]); t = np.linspace(0, 1, len(prof))
    V = lambda s, i: ((s - .5) * (.45 - .05 * max(0, t[i] - .6)), prof[i][1] + (.035 * (2 * s - 1) ** 2 if t[i] < .5 else 0), prof[i][0] - (.05 * (2 * s - 1) ** 2 if t[i] > .55 else 0)); a = Mesh([[V((j + a) / n, i + b) for a, b in ((0, 0), (0, 1), (1, 1), (1, 0))] for i in range(len(prof) - 1) for j in range(n)], None, k, 0, 60.); m = [a, a.flipped().move(0, -.004, .003)]
    for s in (-1, 1): m.append(T(fillet([(s * .17, .43, -.15), (s * .23, .008, -.21), (s * .23, .008, .22), (s * .17, .43, .12)], .04, (4, 2, 1, 1)[q]), .006, q, I["steel"], 6))
    return join(m)


@prop("chair_teak", (7, 20, 55, 110), post=(.32, .9), near=1, shade=.8, seat="chair", seats=[(0, .42, 0, 0)])
def chair_teak(q):
    k = I["teak"]; m = []; n = (6, 4, 2, 1)[q]
    for s in (-1, 1): m += [B(.05, .60, .05, q, k, (s * .29, 0, -.26)), slat((s * .27, 0, .30), (s * .27, .42, .24), .05, .05, q, k, (0, 0, 1)), slat((s * .30, .62, -.32), (s * .27, .60, .27), .085, .024, q, k)]
    m += [slat((-.27, .415 - .02 * np.sin(np.pi * i / max(1, n - 1)), -.25 + .46 * (i + .5) / n), (.27, .415 - .02 * np.sin(np.pi * i / max(1, n - 1)), -.25 + .46 * (i + .5) / n), .46 / n - .008, .02, q, k) for i in range(n)]; N = (7, 5, 3, 1)[q]
    for i in range(N): u = (i + .5) / N * 2 - 1; c = .055 * (1 - u * u); h = .97 - .09 * u * u; m.append(slat((u * .25, .40, .235 + c * .4), (u * .27, h, .37 + c), .54 / N - .010, .016, q, k, (0, 0, 1)))
    m.append(slat((-.27, .72, .335), (.27, .72, .335), .025, .06, q, k)); return join(m)
@prop("table_teak", (8, 24, 65, 130), post=(.45, .72), near=2, shade=1.)
def table_teak(q): k = I["teak"]; return join([L([(.49, .69), (.50, .70), (.50, .715), (.49, .725), (0, .725)], q, 24, k, cap=False), lathe([(0, .69), (.49, .69)], (20, 10, 6, 4)[q], k, cap=False)] + [B(.07, .69, .07, q, k, (x, 0, z)) for x, z in ((-.12, -.12), (.12, -.12), (-.12, .12), (.12, .12))] + ([B(.62, .06, .07, q, k, (0, 0, 0)), B(.07, .06, .62, q, k, (0, 0, 0))] if q < 2 else []))


@prop("umbrella_square", (12, 35, 90, 260), post=(.05, 2.), near=2, proxy=1, shade=.7)
def umbrella_square(q): return umbrella(q, 4, 1.8, 2.24, 2.78)
@prop("umbrella", (12, 35, 90, 260), post=(.05, 2.), near=2, proxy=1, shade=.7)
def umbrella(q, n=8, r=1.38, y0=2.18, y1=2.72):
    k = I["tintcloth"]; m = [L([(.30, 0), (.30, .05), (.27, .075), (.05, .09), (.035, .10), (.035, .28)], q, 18, I["white"], cap=False), L([(.022, .1), (.022, 2.78), (.03, 2.79), (.02, 2.83), (0, 2.835)], q, 10, I["aluminium"], cap=False)]; sub = (3, 2, 1, 1)[q] * 8 // n; nv = (5, 3, 2, 1)[q]; c = ring(n, 1, np.pi / n)
    for i in range(n):
        a, b = c[i], c[(i + 1) % n]
        def f(u, v, dy=0.): e = a * (1 - u) + b * u; k_ = r * v; y = y1 - (y1 - y0) * (.55 * v + .45 * v * v) - .028 * np.sin(np.pi * u) * v; return (e[0] * k_, y + dy, e[1] * k_)
        g = grid(lambda u, v: f(u, 1 - v, -.006), sub, nv, k, uv=(1., 1.4), ex=lambda u, v: int(14 * (1 - v) ** 2)); d = grid(lambda u, v: f(1 - u, 1 - v), sub, nv, k, uv=(1., 1.4), ex=lambda u, v: int(14 * (1 - v) ** 2)); vl = lambda u, v, s: (lambda p: (p[0] * (1 + .01 * v), p[1] - .13 * (1 - v), p[2] * (1 + .01 * v)))(f(u, 1)); w = grid(lambda u, v: vl(u, v, 1), sub, 1, k, ex=lambda u, v: int(14 + 16 * (1 - v))); m += [g if g.P[..., 1].size else g, d, w, w.flipped()]
        if q == 0: m.append(tube([(a[0] * r * v, y1 - (y1 - y0) * (.55 * v + .45 * v * v) - .015, a[1] * r * v) for v in (0.03, .35, .7, .98)], .006, 4, I["aluminium"], cap=False))
    return join(m)                                                                  # g is the lining and faces down, d the outside and faces up: the other way round both would be black in the shade


@prop("flagpole", (25, 70, 160, 700), post=(.25, 14), near=1)
def flagpole(q): k = I["aluminium"]; return join([L([(.26, 0), (.25, .03), (.20, .07), (.13, .12), (.085, .15), (.085, 3), (.04, 14.0), (.05, 14.02), (.05, 14.06), (.015, 14.08), (.02, 14.10)], q, 16, k, cap=False), L([(.015, 14.08), (.06, 14.11), (.085, 14.18), (.06, 14.25), (0, 14.27)], q, 12, I["gold"], cap=False)] if q < 2 else [thin(lathe([(.085, 0), (.04, 14.1)], 4, k, cap=False), .05), lathe([(0, 14.08), (.09, 14.18), (0, 14.27)], 5, I["gold"], cap=False)])


def cloth(w, h, nu, nv, mat, y, fix=0, u0=0., v0=0., W=None, uv=None):
    """Piece of a flag flying toward +X from the pole; the flex byte grows with the distance from the hoist."""
    W = W or w; f = lambda u, v: (.06 + u0 + u * w, y + v0 + v * h, 0); ex = lambda u, v: int(min(250, 8 + 240 * ((u0 + u * w) / W))); a = grid(f, nu, nv, mat, uv=(w, h), ex=ex)
    if uv is not None: a.T = np.stack([uv[0] + (uv[2] - uv[0]) * a.T[..., 0] / w, uv[1] + (uv[3] - uv[1]) * a.T[..., 1] / h], 2)
    return join([a, a.flipped()])


@prop("flag_us", (25, 70, 160, 500))
def flag_us(q):
    w, h, y = 2.44, 1.52, 11.9; n = (12, 8, 5, 3)[q]; m = []; s = h / 13; cw, ch = w * .4, 7 * s; stp = range(13)
    for i in stp:                                                                    # stripe 0 at the bottom, red
        x0 = cw if i >= 6 else 0; k = I["whitecloth"] if i % 2 else I["redcloth"]; nn = max(1, round(n * (w - x0) / w)); m.append(cloth(w - x0, s, nn, 1, k, y, u0=x0, v0=i * s, W=w))
    m.append(cloth(cw, ch, max(1, round(n * .4)), 2, I["bluecloth"], y, u0=0, v0=6 * s, W=w, uv=R["stars"])); return join(m)
@prop("flag_blue", (25, 70, 160, 500))
def flag_blue(q):
    w, h, y = 2.13, 1.32, 10.2; n = (12, 8, 5, 3)[q]; r = R["blank"]; return join([cloth(w, h, n, 5 if q < 2 else 2, I["bluecloth"], y, W=w, uv=(r[0] + .002, r[1] + .003, r[0] + .003, r[1] + .004)), cloth(.05, h, 1, 2, I["fringe"], y, u0=w, W=w + .05), cloth(w, .05, n, 1, I["fringe"], y - .05, W=w), cloth(w, .05, n, 1, I["fringe"], y + h, W=w)])


@prop("goal", (20, 60, 140, 420), near=2, solid=[(-3.66, 0, 0, .14, 2.4, .14), (3.66, 0, 0, .14, 2.4, .14), (0, 0, 2., 7.3, .1, .1)])
def goal(q):
    """Full-size football goal; the mouth looks toward -Z."""
    w = I["white"]; X, H, D = 3.72, 2.50, 2.0; m = [T([(-X, 0, 0), (-X, H, 0)], .06, q, w, 12), T([(X, 0, 0), (X, H, 0)], .06, q, w, 12), T([(-X - .05, H, 0), (X + .05, H, 0)], .06, q, w, 12), T([(-X, .03, D), (X, .03, D)], .03, q, w, 6)]; n = I["net"]
    for s in (-1, 1): m += [T([(s * X, H, 0), (s * X, H - .05, .8), (s * X, .03, D)], .025, q, w, 6), T([(s * X, .03, 0), (s * X, .03, D)], .03, q, w, 6)]
    def sheet(a, b, c, d, su, sv): g = quad(a, b, c, d, n, ((0, 0), (su, 0), (su, sv), (0, sv))); return [g, g.flipped()]
    m += sheet((-X, 0, D), (X, 0, D), (X, H - .05, .8), (-X, H - .05, .8), 2 * X, 2.7) + sheet((-X, H - .05, .8), (X, H - .05, .8), (X, H, 0), (-X, H, 0), 2 * X, .8)
    for s in (-1, 1): m += sheet((s * X, 0, 0), (s * X, 0, D), (s * X, H - .05, .8), (s * X, H, 0), 2, 2.4)
    return join(m)


@prop("tennisnet", (18, 50, 120, 220), near=1, solid=[(0, 0, 0, 12.8, 1.0, .06)])
def tennisnet(q):
    n = 8; xs = np.linspace(-6.4, 6.4, n + 1); y = lambda x: .914 + .156 * (abs(x) / 6.4) ** 1.6; m = [L([(.045, 0), (.045, 1.08), (.03, 1.10), (0, 1.105)], q, 10, I["foliagegreen"], cap=False).move(s * 6.42, 0, 0) for s in (-1, 1)]
    for a, b in zip(xs[:-1], xs[1:]):
        g = quad((a, .02, 0), (b, .02, 0), (b, y(b) - .05, 0), (a, y(a) - .05, 0), I["netblack"], ((a, 0), (b, 0), (b, y(b)), (a, y(a)))); t = quad((a, y(a) - .055, .006), (b, y(b) - .055, .006), (b, y(b), .006), (a, y(a), .006), I["white"]); m += [g, g.flipped(), t, t.ry(180)]
    return join(m)


@prop("bleacher", (22, 60, 150, 420), near=2, shade=5., proxy=1, box=(6.4, 1.2, 2.4), seat="bench", seats=[(x, .42 + .22 * r, .45 + .62 * r - 1.25, 0) for r in range(4) for x in (-2, -.7, .7, 2)])
def bleacher(q):
    a = I["aluminium"]; m = []
    for r in range(4): y, z = .42 + .22 * r, .45 + .62 * r - 1.25; m += [box(6.4, .04, .25, .004 if q == 0 else 0, a, (0, y - .04, z)), box(6.4, .03, .25, 0, a, (0, y - .28, z - .30))]
    for x in np.linspace(-2.9, 2.9, (5, 4, 3, 2)[q]): m += [box(.05, .05, 2.5, 0, a, (x, 0, 0))] + [box(.05, .40 + .22 * r, .05, 0, a, (x, 0, .45 + .62 * r - 1.25)) for r in range(4)]
    return join(m)


@prop("hoopball", (16, 50, 120, 260), post=(.12, 3.), near=1)
def hoopball(q):
    k = I["black"]; r = [(np.cos(a) * .225, 3.05, -1.52 + np.sin(a) * .225) for a in np.linspace(0, 2 * np.pi, (17, 11, 7, 6)[q])[:-1]]; m = [L([(.075, 0), (.075, 2.6)], q, 12, k), T([(0, 2.55, 0), (0, 3.15, -.55), (0, 3.2, -1.2)], .05, q, k, 8), box(1.83, 1.07, .04, .006 if q == 0 else 0, I["white"], (0, 2.9, -1.24)), T(r, .010, q, I["lensred"] if False else I["yellow"], 5, closed=True), B(.12, .1, .1, q, I["yellow"], (0, 2.99, -1.29))]; r2 = np.array(r) * [.6, 1, 1] + [0, -.42, 0]; r2[:, 2] = (np.array(r)[:, 2] + 1.52) * .6 - 1.52
    n = len(r); g = Mesh([[r[i], r[(i + 1) % n], r2[(i + 1) % n], r2[i]] for i in range(n)], [[(i * .1, .42), (i * .1 + .1, .42), (i * .1 + .1, 0), (i * .1, 0)] for i in range(n)], I["net"], 0, 60.); return join(m + [g, g.flipped()])


def _net(x0, x1, y0, y1, mat): return quad((x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), mat, ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))    # uv in metres; the shader draws mesh and cloth in one layer
def _wiref(q, W, H, post, top=True, barbed=False, screen=None):
    """Chain-link panel from post to post; screen = from which to which height dark cloth hangs behind the mesh."""
    z = I["zinc"] if post is None else post; n = I["chainlink" if post is None else "chainblack"]; m = [_net(0, W, .03, H, n)] if screen is None else [_net(0, W, .03, screen[0], n), _net(0, W, *screen, I["windscreen"]), _net(0, W, screen[1], H, n)]; m += [e.flipped() for e in m]; p = L([(.03, 0), (.03, H + .03), (.036, H + .035), (.02, H + .06), (0, H + .065)], q, 8, z, cap=False); m.append(thin(p, .03) if q > 1 else p)
    if top: t = T([(0, H, 0), (W, H, 0)], .021, q, z, 6, cap=False); m.append(thin(t, .02) if q > 1 else t)
    if barbed: m += [T([(0, H + .06, 0), (0, H + .36, -.26)], .012, q, z, 5)] + [thin(T([(0, H + .12 + i * .1, -.05 - i * .09), (W, H + .12 + i * .1, -.05 - i * .09)], .004, 2, z, 3, cap=False), .004) for i in range(3)] if q < 3 else []
    return join(m)
@prop("fence_tennis", (12, 40, 110, 260), near=1)
def fence_tennis(q): return join([_wiref(q, 3.05, 3.05, I["black"], screen=(.13, 2.38))] + ([T([(0, 1.5, .012), (3.05, 1.5, .012)], .017, q, I["black"], 6, cap=False)] if q < 2 else []))
def _tgate(q):
    """Bay of the tennis fence where one goes in: a fixed half, then a gate that stands open to -Z."""
    k = I["black"]; c, n = I["windscreen"], I["chainblack"]; m = []; leaf = []
    for a, b, y, o in ((0, 1.13, (.03, .13, 2.38, 3.05), m), (1.2, 2.26, (.09, .14, 2.02, 2.06), leaf), (1.13, 2.33, (2.14, 2.18, 2.84, 3.05), m)): o += [_net(a, b, y[0], y[1], n), _net(a, b, y[1], y[2], c), _net(a, b, y[2], y[3], n)]
    m += [e.flipped() for e in m]; leaf += [e.flipped() for e in leaf]; bar = lambda p, r, w: (lambda t: thin(t, r) if q > 1 else t)(T(p, r, q, k, 6, cap=False)); m += [bar([(x, 0, 0), (x, 3.06, 0)], .03, 1) for x in (0, 1.13)] + [bar([(0, 3.05, 0), (2.33, 3.05, 0)], .021, 1), bar([(1.13, 2.14, 0), (2.33, 2.14, 0)], .021, 1)]
    if q < 3: leaf += [bar([(1.2, y, 0), (2.26, y, 0)], .019, 1) for y in (.09, 1.05, 2.06)] + [bar([(x, .09, 0), (x, 2.06, 0)], .019, 1) for x in (1.2, 2.26)]; m += [bar([(0, 1.5, .012), (1.13, 1.5, .012)], .017, 1)]
    if q < 2: leaf += [box(.05, .10, .07, 0, k, (1.24, 1.0, -.01))]
    return join(m + [join(leaf).move(-2.28, 0, 0).ry(-68).move(2.28, 0, 0)])
@prop("fence_tgate", (12, 40, 110, 260), near=1)
def fence_tgate(q): return _tgate(q)
@prop("fence_tgateb", (12, 40, 110, 260), near=1)
def fence_tgateb(q): m = _tgate(q); m.P = m.P * [-1, 1, 1] + [2.33, 0, 0]; m.N = None; return m.flipped()
@prop("fence_screen", (12, 40, 110, 200), near=1)
def fence_screen(q):
    """Low barrier round the tennis courts, hung with dark cloth."""
    return _wiref(q, 3.05, 1.22, I["black"], screen=(.05, 1.17))
@prop("fence_sub", (12, 40, 110, 260), near=1)
def fence_sub(q): return _wiref(q, 3.05, 2.4, None, True, True)
@prop("fence_low", (12, 40, 110, 200), near=1)
def fence_low(q): return _wiref(q, 3.05, 1.22, I["black"])


@prop("fence_picket", (9, 28, 75, 160), near=2)
def fence_picket(q):
    """Black steel fence panel, 2.44 m from post to post along +X, 1.1 m high."""
    k = I["black"]; W, H = 2.44, 1.07; m = [B(.063, H + .04, .063, q, k, (0, 0, 0), .005, foot=True)] + [B(W, .035, .028, q, k, (W / 2, y, 0), .003) for y in (.10, H - .06)]; n = (19, 19, 9, 0)[q]
    m += [L([(.045, H + .04), (.045, H + .05), (.02, H + .062), (.036, H + .09), (.02, H + .118), (0, H + .12)], 0, 8, k, cap=False)] if q == 0 else []
    for i in range(n): x = W * (i + 1) / (n + 1); b = box(.017 if q < 2 else .028, H - .02, .017, 0, k, (x, .02, 0), foot=True); m.append(b if q == 0 else Mesh(b.P[[1, 2]], b.T[[1, 2]], b.M[[1, 2]], 0, 5.))
    return join(m)


@prop("rail", (9, 28, 75, 150), near=2)
def rail(q):
    """Black pipe handrail, 1.5 m along +X, one post; the instance shear follows stairs."""
    k = I["black"]; f = (lambda m: thin(m, .02)) if q > 1 else (lambda m: m); return join([f(T([(0, -.14, 0), (0, .90, 0)], .021, q, k, 8, cap=False)), f(T([(0, .91, 0), (1.5, .91, 0)], .021, q, k, 8, cap=False)), f(T([(0, .48, 0), (1.5, .48, 0)], .016, q, k, 6, cap=False))])


@prop("pier", (14, 40, 100, 300), box=(.75, 1.7, .75), near=2, proxy=1, shade=1.)
def pier(q):
    """Granite gate pier with a cap stone."""
    return join([box(.70, 1.45, .70, .012 if q == 0 else 0, I["granite"], foot=True), box(.84, .10, .84, .012 if q == 0 else 0, I["caststone"], (0, 1.45, 0)), lathe([(.36 * 2 ** .5, 1.55), (.06, 1.68), (0, 1.68)], 4, I["caststone"], cap=False, ph=np.pi / 4, S=10.)])


@prop("upole", (18, 55, 140, 620), post=(.17, 10), near=1)
def upole(q):
    """Wooden distribution pole, 11.3 m, one crossarm (across X) and a cable bracket."""
    w, k = I["pole"], I["porcelain"]; m = [L([(.17, 0), (.11, 11.3)], q, 12, w)] if q < 2 else [thin(lathe([(.17, 0), (.11, 11.3)], 5 if q == 2 else 3, w, cap=False), .1)]; m.append(B(2.44, .115, .09, q, w, (0, 10.45, -.14), .006))
    for x in (-1.1, .35, 1.1): m.append(L([(.02, 10.56), (.02, 10.62), (.05, 10.63), (.035, 10.66), (.055, 10.68), (.035, 10.71), (.045, 10.74), (0, 10.77)], min(q, 3), 10, k, cap=False).move(x, 0, -.14))
    if q < 2: m += [slat((s * .75, 10.46, -.17), (0, 9.85, -.15), .035, .008, q, I["zinc"], (0, 0, 1)) for s in (-1, 1)] + [L([(.02, 9.0), (.04, 9.01), (.04, 9.07), (.02, 9.08)], q, 8, k).move(0, 0, -.17), B(.10, .30, .05, q, I["zinc"], (0, 6.6, -.17), .004), B(.10, .20, .05, q, I["zinc"], (0, 7.2, -.17), .004), box(.16, .22, .004, 0, I["yellow"], (0, 2.0, -.165)), B(.05, 2.4, .035, q, I["zinc"], (.15, 0, .02))]
    return join(m)
@prop("transformer", (18, 55, 140, 420), near=1)
def transformer(q): g = I["zinc"]; m = [L([(.20, 8.1), (.215, 8.12), (.215, 8.86), (.225, 8.88), (.225, 8.91), (.12, 8.96), (0, 8.97)], q, 14, g).move(.18, 0, -.40)]; m += [L([(.03, 8.93), (.045, 8.97), (.03, 9.0), (.045, 9.03), (.03, 9.06), (0, 9.1)], q, 8, I["porcelain"], cap=False).move(.18, 0, -.40), B(.09, .8, .2, q, g, (.10, 8.1, -.2)), rod((-.35, 9.9, -.2), (-.35, 10.25, -.2), .03, 6, I["porcelain"])] if q < 2 else []; return join(m)


@prop("padbox", (14, 40, 100, 220), near=2, proxy=1, shade=1.6, box=(1.4, 1.25, 1.2))
def padbox(q): g = I["foliagegreen"]; return join([box(1.7, .10, 1.5, .01 if q == 0 else 0, I["concrete"], foot=True), box(1.36, 1.12, 1.16, .02 if q == 0 else 0, g, (0, .10, 0)), box(1.42, .05, 1.22, .015 if q == 0 else 0, g, (0, 1.22, 0))] + ([box(.66, 1.0, .012, .003, g, (s * .335, .14, -.585)) for s in (-1, 1)] + [box(.04, .16, .03, .005, I["black"], (.06, .62, -.60)), panel(.16, .2, I["signyellow"], (-.33, .75, -.5925), R["blank"])] if q == 0 else []))


@prop("sigpole", (18, 55, 140, 420), post=(.2, 8.5), shade=1, near=1)
def sigpole(q): k = I["zinc"]; return L([(.24, 0), (.24, .05), (.17, .08), (.16, .25), (.11, 8.6), (0, 8.64)], q, 14, k, cap=False) if q < 2 else thin(lathe([(.17, 0), (.11, 8.6)], 5 if q == 2 else 3, k, cap=False), .1)
@prop("sighead", (14, 45, 120, 420))
def sighead(q):
    """Three-lamp head hanging from a span wire at y = 0 (origin at the wire), facing -Z. Lenses follow the signal clock (variant = group)."""
    k = I["black"]; m = [box(.34, 1.05, .20, .02 if q == 0 else 0, k, (0, -1.20, 0)), B(.04, .16, .04, q, k, (0, -.15, 0))]
    for i, l in enumerate(("lensred", "lensamber", "lensgreen")):
        y = -.325 - i * .35; m.append(disc((16, 10, 6, 5)[q], .148, I[l]).rx(-90).move(0, y, -.103 - .001))
        if q < 2: v = lathe([(.158, 0), (.158, .24)], 12 if q == 0 else 7, k, cap=False, arc=250, ph=np.radians(-35)); v = v.rx(-90); m += [v.move(0, y, -.10), v.flipped().move(0, y, -.10)]
    return join(m)
@prop("pedhead", (12, 36, 90, 220), near=1, post=(.06, 2.8))
def pedhead(q): return join([_post(q, 2.9, .045, I["zinc"]), box(.40, .44, .16, .015 if q == 0 else 0, I["black"], (0, 2.45, -.14)), panel(.32, .32, I["screen"], (0, 2.51, -.2212), R["hand"]), box(.10, .16, .05, .006 if q == 0 else 0, I["yellow"], (0, 1.05, -.07)), L([(.025, 0), (.025, .012), (0, .015)], min(q, 2), 10, I["steel"]).rx(-90).move(0, 1.12, -.095)])
@prop("lanesign", (14, 45, 120, 260))
def lanesign(q): return join([box(.61, .76, .006, 0, I["signback"], (0, -.95, 0)), panel(.60, .75, I["signwhite"], (0, -.945, -.0045), R["arrow"]), B(.03, .2, .03, q, I["black"], (0, -.2, 0))])


@prop("pylon", (60, 160, 350, 2600), near=1, post=(.45, 25))
def pylon(q):
    """Steel transmission monopole, 27 m, three stand-off insulators each side."""
    k, p = I["zinc"], I["porcelain"]; m = [L([(.62, 0), (.62, .06), (.45, .08), (.42, .5), (.17, 27.), (0, 27.05)], q, 16, k, cap=False)] if q < 2 else [thin(lathe([(.44, 0), (.17, 27)], 6 if q == 2 else 3, k, cap=False), .2)]
    for i, (y, s) in enumerate(((25.2, 1), (23.0, -1), (20.8, 1))): m += [T([(0, y, 0), (s * 1.3, y + .3, 0)], .07, q, p, 8), B(.1, .1, .3, q, k, (s * 1.32, y + .27, 0))]
    return join(m)


# ---------------------------------------------------------------- works of art: simplified stand-ins, see docs/credits/props.md


def rough(w, h, d, q, seed, mat=I["granite"]):
    """Split-faced stone block."""
    n = (7, 4, 1, 1)[q]; m = box(w, h, d, .03 if q < 2 else 0, mat, foot=True)
    if q >= 2: return m
    r = np.random.default_rng(seed); ph = r.random((3, 4)) * 6.28; fr = r.uniform(5, 11, (3, 4)); q_ = []
    for f, t in zip(m.P, m.T):                                                       # subdivide and roughen
        k = max(1, int(round(np.linalg.norm(f[1] - f[0]) / (.14 if q == 0 else .3)))); l = max(1, int(round(np.linalg.norm(f[3] - f[0]) / (.14 if q == 0 else .3)))); S_ = lambda a, b, c=f: (c[0] * (1 - a) + c[1] * a) * (1 - b) + (c[3] * (1 - a) + c[2] * a) * b
        q_ += [([S_(i / k, j / l), S_((i + 1) / k, j / l), S_((i + 1) / k, (j + 1) / l), S_(i / k, (j + 1) / l)], [S_(i / k, j / l, t), S_((i + 1) / k, j / l, t), S_((i + 1) / k, (j + 1) / l, t), S_(i / k, (j + 1) / l, t)]) for i in range(k) for j in range(l)]
    m = Mesh([a for a, b in q_], [b for a, b in q_], mat, 0, 32.); return m.warp(lambda p: p + .016 * np.stack([sum(np.sin(p[:, (a + 1) % 3] * fr[a, i] * (1 + i * .7) + p[:, (a + 2) % 3] * fr[a, i] + ph[a, i]) / (1 + i * .6) for i in range(4)) for a in range(3)], 1) * np.array([1, .7, 1]))


@prop("rock", (14, 45, 110, 220), near=2, box=(1.1, .5, .7), shade=1.3)
def rock(q): return rough(1.1, .48, .7, q, 7).warp(lambda p: p * np.array([1, 1, 1]) * (1 - .22 * np.clip(p[:, 1:2] / .48, 0, 1) ** 2 * np.array([1, 0, 1])))


@prop("statue_plinth", (18, 55, 140, 300), near=2, box=(1.05, .4, 1.05), shade=1.4)
def statue_plinth(q): return join([box(1.05, .36, 1.05, .015 if q == 0 else 0, I["granite"], foot=True), box(.95, .05, .95, .008 if q == 0 else 0, I["granite"], (0, .36, 0)), box(.34, .16, .012, .002 if q == 0 else 0, I["bronze"], (0, .10, -.53))])


if __name__ == "__main__":
    for n, d in REG.items():
        c = [len(shade(d["fn"](q))) for q in range(4 if len(d["lods"]) > 3 else len(d["lods"]))]; print(f"{n:16s} quads {c}  lods {d['lods']}")
