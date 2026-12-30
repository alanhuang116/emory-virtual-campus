"""Small things of daily life, close to the eye: kiosks and their paper, valves and hoses at walls, a helmet on a rack, bottles, newspaper boxes, chalk and paint on
the paving. Seen on photographs of the campus unless place.py says `inferred`. Same rules as furniture.py: q = level of detail, front toward -Z, metres."""
import functools, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from materials import ID as I
from furniture import L, B, T, thin, slat, simp, rough, R
import sculpt as C
REG = {}


def prop(name, lods, **kw):
    def deco(f): REG[name] = dict(fn=f, lods=lods, **kw); return f
    return deco


# ---------------------------------------------------------------- paper
def sheet(q, i, curl=0.):
    """A letter-size page looking to -Z, lower edge at y = 0. i chooses the design: a heading, a band of colour or a small picture, lines of text."""
    w, h = .216, .279; bl, ln = R["blank"], R["lines"]; P = "signpaper"
    D = [[(.062, "signblue", "hstudy"), (.187, P, "lines"), (.030, "signblue", "blank")], [(.052, P, "hroom"), (.135, "signcream", "map"), (.092, P, "lines")], [(.090, "signblack", "blank"), (.056, "signblack", "hchess"), (.133, P, "lines")], [(.070, "signyellow", "hlost"), (.209, "signyellow", "lines")],
         [(.075, "signred", "blank"), (.066, "signred", "hmic"), (.050, "signamber", "blank"), (.088, P, "lines")], [(.054, P, "hbike"), (.165, P, "lines"), (.060, P, "tabs")], [(.034, "signgreen", "blank"), (.060, "signgreen", "hvol"), (.185, P, "lines")], [(.050, "signcream", "hlang"), (.150, "signcream", "coffee"), (.079, "signcream", "lines")]][i % 8]
    if q >= 2: return panel(w, h, I[("signblue", "signcream", P, "signyellow", "signred", P, "signgreen", "signcream")[i % 8] if q > 2 or i % 8 in (3,) else P], rect=ln if q == 2 else bl)
    m, y = [], h
    for n, (d, mat, r) in enumerate(D):
        y -= d; k = I[mat]
        if r == "tabs": m += [panel(w / 8 - .003, d, k, ((j - 3.5) * w / 8, y, 0), bl).move(0, 0, -.004 * ((j * 5) % 3 == 0)) for j in range(8) if j not in (2, 5)] if q == 0 else [panel(w, d, k, (0, y, 0), bl)]; continue
        u0, v0, u1, v1 = R[r]
        if r == "coffee" and q < 2: a = (w - .1) / 2; m += [panel(a, d, k, (s * (.05 + a / 2), y, 0), bl) for s in (-1, 1)] + [panel(.1, d, k, (0, y, 0), R[r])]; continue
        if curl and n == len(D) - 1 and q == 0:                                     # a corner that has come loose
            lift = lambda u, v: -curl * max(0., u + (1 - v) - .75) ** 1.6; f = lambda u, v: (w / 2 - u * w, y + v * d, lift(u, v)); g = grid(f, 3, 3, k, S=70.); g.T = np.array([[(u0 + (u1 - u0) * a, v0 + (v1 - v0) * b) for a, b in t] for t in g.T]); e = grid(lambda u, v: f(1 - u, v), 3, 3, I["paper"], S=70.); m += [g, e.move(0, 0, .0006)]; continue
        m.append(panel(w, d, k, (0, y, 0), (u0, v0, u1, v1)))
    return join(m)


def word(cell, w, h, mat, frac):
    """A panel w x h looking to -Z with one word running up its middle, letters turned to the left; frac = share of the width taken by the letters."""
    k = I[mat]; u0, v0, u1, v1 = R[cell]; b = w * frac; asp = {"welcome": 230 / 34, "campus": 204 / 34}[cell]; l = b * asp; y0 = (h - l) / 2; s = (w - b) / 2
    return join([quad((b / 2, y0, 0), (-b / 2, y0, 0), (-b / 2, y0 + l, 0), (b / 2, y0 + l, 0), k, ((u0, v1), (u0, v0), (u1, v0), (u1, v1)))] + [panel(s, h, k, (e * (w - s) / 2, 0, 0), R["blank"]) for e in (-1, 1)] + [panel(b, y0, k, (0, y, 0), R["blank"]) for y in (0, y0 + l)])


@prop("kiosk", (12, 35, 90, 260), near=2, shade=1.35, solid=[(0, 0, 0, 1.3, .45, 1.3), (0, .45, 0, .96, 2.25, .96)])
def kiosk(q):
    """Square kiosk on a concrete seat: four round posts, a framed panel on each side, a low pyramid of sheet metal with a copper ball."""
    d = 2 ** .5; f4 = np.pi / 4; con, cr, br = I["concrete"], I["cream"], I["bronzepaint"]; pr = [(.50, 0), (.50, .19), (.63, .315), (.65, .335), (.65, .438), (.638, .45), (.30, .45)]; pr = pr if q == 0 else [(.50, 0), (.50, .19), (.65, .33), (.65, .45), (.30, .45)]
    m = [lathe([(r * d, y) for r, y in pr], 4, con, cap=False, ph=f4), lathe([(r * d, y) for r, y in [(.36, 2.665), (.685, 2.665), (.69, 2.672), (.69, 2.705), (0, 2.955)]], 4, br, cap=False, ph=f4)]
    if q < 3: m += [L([(.0475, .45), (.0475, 2.67)], q, 14, cr, cap=False).move(a * .41, 0, b * .41) for a in (-1, 1) for b in (-1, 1)]
    if q < 2:
        m.append(L([(.022, 2.94), (.020, 2.985), (.034, 3.0), (.041, 3.03), (.034, 3.06), (.012, 3.074), (0, 3.075)], q, 14, I["copper"], cap=False)); top = lambda a: 2.705 + (.69 - a) / .69 * .25
        for k in range(4):                                                          # standing seams: up the slope as far as the hip
            s = [T([(x, top(.70) + .008, -.70), (x, top(max(abs(x), .02)) + .008, -max(abs(x), .02))], .010, 1 if q == 0 else 2, br, 5, cap=False, ph=f4) for x in ((-.46, -.23, 0, .23, .46) if q == 0 else (-.35, 0, .35))]; s.append(T([(-.70, top(.70) + .010, -.70), (-.02, top(.02) + .010, -.02)], .013, 1 if q == 0 else 2, br, 5, cap=False, ph=f4)); m.append(join(s).ry(90 * k))
    for k in range(4):
        g = np.random.default_rng(40 + k); amber = k % 2 == 0; W, y0, y1 = .69, .47, 2.63; e = .045; p = [word("campus" if amber else "welcome", W - 2 * e, y1 - y0 - 2 * e, "signamber" if amber else "signpaper", .48 if amber else .455).move(0, y0 + e, -.413)]
        if q < 3: p += [B(e, y1 - y0, .036, q, cr, (s * (W - e) / 2, y0, -.415), .005) for s in (-1, 1)] + [B(W - 2 * e, e, .036, q, cr, (0, y, -.415), .005) for y in (y0, y1 - e)]
        if q < 3:
            n = 0; rows = 4 if amber else 3
            for r in range(rows):
                for c in range(3):
                    if g.random() < (.22 if amber else .38): continue
                    x = (c - 1) * (.188 if amber else .175) + g.uniform(-.012, .012); y = .83 + .295 * r + g.uniform(-.05, .05) + .05 * (c % 2); s = sheet(q, int(g.integers(8)), .05 if g.random() < .3 else 0.); p.append(s.move(0, -.14, 0).rz(g.normal(0, 2.4)).move(x, y + .14, -.4155 - .0022 * n)); n += 1
        m.append(join(p).ry(90 * k))
    return join(m)


@prop("paper_loose", (6, 16, 34), near=1)
def paper_loose(q):
    """A sheet that has blown off: it lies on the ground with one corner up."""
    w, h, k = .216, .279, I["signpaper"]; n = (4, 2, 1)[q]; y = lambda u, v: .003 + .034 * max(0., u + v - 1.1) ** 1.5 + .010 * np.sin(np.pi * v) * (1 - u) + .006 * (q > 0); f = lambda u, v: ((u - .5) * w, y(u, v), (.5 - v) * h); m = []
    for a, b, cell in ((.80, 1., "hvol"), (0., .80, "lines")):
        u0, v0, u1, v1 = R[cell]; g = grid(lambda u, v: f(u, a + (b - a) * v), n, max(1, n if a == 0 else 1), k, S=70.); g.T = np.array([[(u0 + (u1 - u0) * i, v0 + (v1 - v0) * j) for i, j in t] for t in g.T]); m.append(g)
    if q == 0: m.append(grid(lambda u, v: (lambda p: (p[0], p[1] - .0006, p[2]))(f(1 - u, v)), n, n, I["paper"], S=70.))
    return join(m)


@prop("yardsign", (7, 22, 55, 110), near=2)
def yardsign(q):
    """Corrugated plastic sheet on a wire stake."""
    w, h, y0 = .61, .46, .27; k = "signorange"; r = R["market"]; b = w * 30 / 172; bl = R["blank"]; st = [(.050, bl), (b, R["plaza"]), (.075, bl), (b, r)]; st.append((h - sum(a for a, _ in st), bl)); f, y = [], y0
    for d, c in st: f.append(panel(w, d, I[k], (0, y, -.006), c)); y += d
    f = join(f); m = [f, f.ry(180)] + ([box(w, h, .0039, 0, I["paper"], (0, y0, 0))] if q < 2 else [])
    if q < 2: m += [thin(T([(x, -.03, 0), (x, y0 + .28, 0)], .0024, q, I["zinc"], 5, cap=False), .0024) for x in (-.125, .125)] + [thin(T([(-.125, y, 0), (.125, y, 0)], .0024, q, I["zinc"], 5, cap=False), .0024) for y in (.06, .23)]
    return join(m)


@prop("newsbox", (8, 25, 65, 140), box=(.48, 1.2, .40), near=2, shade=.75)
def newsbox(q):
    """Newspaper box on a pedestal: a door with a window, the front page behind it."""
    t, k = I["tintpaint"], I["black"]; w, y0, h, d = .47, .50, .66, .39; z = d / 2; o = fillet([(-z, 0), (z, 0), (z, h), (-z, h)], [.03, .03, .05, .05], (4, 2, 1, 1)[q], closed=True) if q < 2 else [(-z, 0), (z, 0), (z, h), (-z, h)]
    m = [prism(o, w, t, .008 if q == 0 else 0).ry(90).move(0, y0, 0), B(.09, y0, .09, q, k, (0, 0, .03), .006, foot=True), B(.40, .018, .36, q, k, (0, 0, 0), .005, foot=True)]
    if q < 3:
        a, b, wy = .34, .30, y0 + .20; m += [panel(a, b * .24, I["signpaper"], (0, wy + b * .76, -z - .002), R["news"]), panel(a / 2, b * .76, I["signpaper"], (a / 4, wy, -z - .002), R["lines"]), panel(a / 2, b * .38, I["signblue"], (-a / 4, wy + b * .38, -z - .002), R["map"]), panel(a / 2, b * .38, I["signpaper"], (-a / 4, wy, -z - .002), R["lines"])]
        if q < 2: m += [B(.030, b + .06, .016, q, t, (s * (a / 2 + .015), wy - .03, -z - .008), .004) for s in (-1, 1)] + [B(a, .030, .016, q, t, (0, y, -z - .008), .004) for y in (wy - .03, wy + b)] + [T(fillet([(-.13, wy + b + .055, -z), (-.13, wy + b + .055, -z - .045), (.13, wy + b + .055, -z - .045), (.13, wy + b + .055, -z)], .015, 3), .0075, q, k, 7)]
        m += [panel(.30, .10, I["signpaper"], (0, y0 + .055, -z - .002), R["news"])] + [panel(.27, .09, I["signpaper"], (0, 0, 0), R["news"]).ry(-90 * s).move(s * (w / 2 + .002), y0 + .30, 0) for s in (-1, 1)]
    if q == 0: m += [L([(.011, .018), (.011, .026), (0, .028)], 0, 6, I["zinc"], cap=False).move(x, 0, zz) for x in (-.16, .16) for zz in (-.14, .14)] + [L([(.012, 0), (.012, .006), (0, .008)], 0, 10, I["steel"]).rx(-90).move(.13, y0 + .16, -z)]
    return join(m)


# ---------------------------------------------------------------- valves at walls and in lawns
@prop("piv", (7, 22, 60, 120), post=(.12, .92), near=2, shade=.55)
def piv(q):
    """Post of the buried valve of a sprinkler main, with its folded wrench and a padlock."""
    r = I["redpaint"]; m = [L([(.150, -.02), (.150, .018), (.140, .024), (.100, .030), (.085, .050), (.081, .60), (.090, .612), (.096, .622), (.096, .650), (.088, .662), (.088, .785), (.096, .795), (.096, .825), (.074, .850), (.040, .862), (.032, .872), (.030, .915), (0, .918)], q, 18, r, cap=False)]
    if q < 2: m += [B(.075, .085, .020, q, r, (0, .675, -.088), .006), panel(.046, .050, I["signwhite"], (0, .692, -.0985), R["blank"]), T(fillet([(.112, .86, 0), (.120, .80, -.012), (.122, .33, -.012), (.112, .28, -.012)], .03, 3), .0105, q, I["castiron"], 7), L([(.022, .855), (.030, .857), (.030, .885), (.022, .887)], q, 8, I["castiron"], cap=False).move(.090, 0, 0)]
    if q == 0: m += [B(.018, .040, .036, 0, I["brass"], (.110, .235, -.012), .004), T(fillet([(.110, .272, -.024), (.110, .300, -.024), (.110, .300, 0), (.110, .272, 0)], .012, 3), .0032, 0, I["steel"], 6), around(L([(.013, 0), (.013, .010), (0, .012)], 0, 6, I["castiron"], cap=False).move(0, .018, .122), 6), box(.010, .5, .004, 0, I["castiron"], (.086, .30, -.006))]
    return join(m)


@prop("fdc", (6, 20, 50), near=1)
def fdc(q):
    """Twin inlet for the fire engine in a wall (the wall is the plane z = 0, y = 0 the middle of the inlets)."""
    b, r = I["brass"], I["redpaint"]; m = [L([(.175, 0), (.175, .008), (.165, .014), (.060, .018), (0, .018)], q, 24, b, cap=False).rx(-90)]
    for s in (-1, 1): m.append(join([L([(.052, 0), (.044, .02), (.044, .085), (.056, .088), (.056, .112)], q, 16, b, cap=False), L([(.058, .104), (.061, .108), (.061, .140), (.054, .148), (.012, .150), (.010, .158), (0, .159)], q, 16, r, cap=False)] + ([box(.020, .030, .014, .003, r, (e * .064, .110, 0)) for e in (-1, 1)] if q == 0 else [])).rx(-90).ry(-26 * s).move(s * .075, 0, -.010))
    m += [box(.300, .150, .003, .001 if q == 0 else 0, I["signback"], (0, .235, -.0025)), panel(.300, .150, I["signred"], (0, .235, -.008), R["fdc"])] + ([L([(.006, 0), (.006, .003), (0, .004)], 0, 8, I["zinc"], cap=False).rx(-90).move(x, y, -.008) for x in (-.138, .138) for y in (.247, .373)] if q == 0 else [])
    return join(m)


@prop("hosebib", (6, 18, 45), near=1)
def hosebib(q):
    """Garden tap on a wall (plane z = 0) and the coiled hose of the gardeners on its bracket."""
    b, h, k = I["brass"], I["hose"], I["black"]; cx, cy, rh = .36, .80, .0112; m = [T([(0, .56, .01), (0, .56, -.075)], .013, q, b, 8), L([(.017, 0), (.021, .008), (.021, .040), (.014, .050)], q, 10, b, cap=False).move(0, .535, -.075), T(fillet([(0, .56, -.075), (0, .555, -.135), (0, .495, -.150)], .03, 4), .012, q, b, 8)]
    if q < 2: m += [L([(.034, 0), (.034, .004), (0, .005)], q, 12, b, cap=False).rx(-90).move(0, .56, 0), T([(.030 * np.cos(a), .612, -.075 + .030 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 13)[:-1]], .0052, q, I["redpaint"], 6, closed=True), T([(-.028, .612, -.075), (.028, .612, -.075)], .004, q, I["redpaint"], 5), T([(0, .58, -.075), (0, .616, -.075)], .005, q, b, 6)]
    m += [B(.16, .10, .006, q, k, (cx, cy + .12, -.004), .002)] + ([join([slat((cx - .10 * np.cos(a), cy + .155 + .055 * np.sin(a), -.09), (cx - .10 * np.cos(a + .52), cy + .155 + .055 * np.sin(a + .52), -.09), .17, .004, q, k, (0, 1, 0), .001) for a in np.linspace(0, np.pi, 7)[:-1]])] if q < 2 else [])
    if q == 0:
        n = 15; loops = 7; p = [(0, .495, -.150), (.005, .44, -.158), (.06, .30, -.15), (.15, .36, -.10)]; a = np.linspace(np.pi * 1.08, np.pi * (1.08 - 2 * loops), n * loops + 1)
        for i, t in enumerate(a): l = i / n; w = .5 - .5 * np.cos(2 * np.pi * l / loops * 2.5); p.append((cx + (.185 + .012 * np.sin(l * 2.3)) * np.cos(t), cy - .03 + (.245 + .018 * np.sin(l * 1.7 + 1)) * np.sin(t) - .02 * (np.sin(t) < 0), -.035 - .125 * w - .012 * np.sin(l * 5)))
        p += [(cx - .22, .50, -.17), (cx - .20, .20, -.20), (cx - .12, .03, -.24), (cx + .05, .013, -.30), (cx + .22, .013, -.27)]; m += [T(spline(p[:4], 4), rh, 0, h, 5), T(np.array(p[3:-5]), rh, 0, h, 5), T(spline(p[-6:], 5), rh, 0, h, 5), T([p[-1], (cx + .29, .015, -.25)], .013, 0, b, 7)]
    else: n = 12 if q == 1 else 7; m.append(tube([(cx + .19 * np.cos(t), cy - .035 + .25 * np.sin(t), -.10) for t in np.linspace(0, 2 * np.pi, n + 1)[:-1]], .045, 5 if q == 1 else 3, h, closed=True)); m.append(T(spline([(0, .495, -.150), (.06, .30, -.15), (.17, .50, -.12)], 3), rh, q, h, 5)); m.append(T([(cx - .22, .55, -.15), (cx - .12, .03, -.22), (cx + .2, .013, -.27)], rh, q, h, 5) if q == 1 else None)
    return join(m)


@prop("grate", (6, 18, 45))
def grate(q):
    """Rusty grating of a drain in the brick paving: broad bars with narrow slots, a rib in the middle."""
    k = I["rustbar"]; w, d = .92, .42; m = [box(w, .012, .035, .002 if q == 0 else 0, k, (0, -.004, s * (d - .035) / 2), foot=True) for s in (-1, 1)] + [box(.035, .012, d - .07, .002 if q == 0 else 0, k, (s * (w - .035) / 2, -.004, 0), foot=True) for s in (-1, 1)]; m.append(quad((-w / 2 + .03, .0022, d / 2 - .03), (w / 2 - .03, .0022, d / 2 - .03), (w / 2 - .03, .0022, -d / 2 + .03), (-w / 2 + .03, .0022, -d / 2 + .03), I["under" if q < 2 else "rustbar"]))
    if q < 2: n = 21 if q == 0 else 11; m += [box(.029 if q == 0 else .056, .009, d - .07, 0, k, ((i - (n - 1) / 2) * (w - .07) / n, -.002, 0), foot=True) for i in range(n)] + [box(w - .07, .009, .045, 0, k, (0, -.0015, 0), foot=True)]
    return join(m)


# ---------------------------------------------------------------- things people bring
@functools.lru_cache(1)
def _helmet():
    def f(x, y, z):
        o = C.ell(x, y, z, (0, 0, 0), (.108, .092, .146)); i = C.ell(x, y, z, (0, -.012, .002), (.088, .078, .122)); s = C.smax(C.smax(o, -i, .006), -(y + .012 + .035 * np.clip(z / .146, -1, 0) ** 2), .008)
        for a, z0, z1, r in ((0, -.095, -.030, .0125), (0, .015, .080, .0125), (27, -.088, -.018, .0115), (27, .025, .092, .0115), (52, -.070, -.005, .0100), (52, .035, .090, .0100)):
            for e in ((1, -1) if a else (1,)): t = np.radians(a) * e; c = lambda zz: (.112 * np.sin(t) * np.sqrt(max(0, 1 - (zz / .146) ** 2)), .098 * np.cos(t) * np.sqrt(max(0, 1 - (zz / .146) ** 2)), zz); s = C.smax(s, -C.chain(x, y, z, [c(z0), c((z0 + z1) / 2), c(z1)], r, .004), .004)
        return s
    ins = lambda c, n: np.where((c ** 2 / np.array([.097, .084, .133]) ** 2).sum(1) < 1., I["trim"], I["tintplastic"]); return C.levels(f, (-.125, -.06, -.165), (.125, .11, .165), .0052, [(1500, .0018), (420, .005), (110, .014)], I["tintplastic"], paint=ins, uv=1.)
@prop("helmet", (5, 16, 40), near=1)
def helmet(q):
    """Bicycle helmet hung on a rack by its strap (y = 0 is the bar), crown down."""
    m = [_helmet()[q].rx(180).ry(20).move(0, -.315, 0)]; k = I["trim"]
    if q < 2: m += [thin(tube(np.array([(s * .094, -.305, z), (s * .050, -.14, z * .35), (s * .014, .016, 0)]), .0075, 4, k, cap=False, flat=(1., .22)).ry(20), .003) for s in (-1, 1) for z in (-.055, .055)] + [T([(-.016, .016, 0), (.016, .016, 0)], .006, q, k, 5).ry(20)]
    return join(m)


@prop("bottle", (4, 12, 30), near=1)
def bottle(q):
    m = [L([(.0325, 0), (.0365, .004), (.0365, .172), (.0350, .186), (.0265, .202), (.0245, .206), (.0245, .212)], q, 20, I["tintpaint"], cap=False), L([(.0262, .208), (.0275, .211), (.0275, .238), (.0245, .245), (0, .246)], q, 16, I["trim"], cap=False)]
    if q == 0: m.append(T([(.027 * np.cos(a), .236 + .026 * np.sin(a), 0) for a in np.linspace(0, np.pi, 9)], .0042, 0, I["trim"], 6))
    return join(m)


@prop("scooter", (7, 22, 60, 120), near=2, shade=.7, box=(.2, 1., 1.05))
def scooter(q):
    """Electric kick scooter on its stand."""
    t, k, r, s = I["tintpaint"], I["trim"], I["rubber"], I["steel"]; zf, zr, wr = -.47, .43, .118; p0, p1 = np.array([0, .24, -.445]), np.array([0, 1.075, -.330])
    wh = [L([(.070, -.018), (.074, -.020), (.112, -.022), (wr, -.010), (wr, .010), (.112, .022), (.074, .020), (.070, .018)], q, 24, r, cap=False), L([(.071, -.016), (.030, -.026), (.026, -.030), (0, -.030)], q, 14, k, cap=False).flipped(), L([(.071, .016), (.030, .026), (.026, .030), (0, .030)], q, 14, k, cap=False)]; w = join(wh).rz(90); m = [w.move(0, wr, z) for z in (zf, zr)]
    o = [(-.078, -.30), (-.060, -.34), (.060, -.34), (.078, -.30), (.078, .25), (.060, .29), (-.060, .29), (-.078, .25)]; m += [prism(o, .052, t, .010 if q == 0 else 0).rx(-90).move(0, .118, 0), prism([(x * .86, z * .96) for x, z in o], .004, r, 0).rx(-90).move(0, .147, 0)] if q < 3 else [box(.15, .05, .6, 0, t, (0, .1, 0))]
    m += [T([p0, p1], .023, q, t, 12), T(fillet([(0, .125, -.32), (0, .175, -.40), (0, .30, -.437)], .05, 3), .026, q, t, 10), T([(-.215, 1.085, -.315), (-.10, 1.080, -.332), (.10, 1.080, -.332), (.215, 1.085, -.315)], .011, q, k, 8)] + [T([(e * .115, 1.0815, -.330), (e * .222, 1.0855, -.314)], .0165, q, r, 9) for e in (-1, 1)]
    if q < 3: m += [T([(e * .036, wr, zf), (e * .036, .215, -.455), (0, .245, -.446)], .009, q, k, 6) for e in (-1, 1)] + [grid(lambda u, v: ((u - .5) * .062, wr + .135 * np.sin(a0 + v * da), zc + .135 * np.cos(a0 + v * da)), 1, (6, 4, 2)[q], k, two=True) for zc, a0, da in ((zf, .75, 1.5), (zr, .05, 1.7))]
    if q < 2: m += [B(.075, .030, .055, q, k, (0, 1.078, -.350), .008), B(.036, .040, .034, q, k, (0, .985, -.375), .008), panel(.028, .026, I["signwhite"], (0, .992, -.3925), R["blank"]), T(fillet([(.055, .105, .02), (.125, .040, .045), (.150, .006, .085)], .02, 2), .007, q, s, 6), box(.050, .026, .010, .003 if q == 0 else 0, I["redpaint"], (0, .215, .551))]
    if q == 0: m += [T(spline([(.09, 1.075, -.336), (.06, 1.02, -.39), (.012, .93, -.378), (.010, .55, -.428)], 4), .003, 0, k, 4, cap=False), T([(-.10, 1.083, -.338), (-.17, 1.078, -.372)], .0048, 0, s, 5), L([(.010, 0), (.010, .006), (0, .007)], 0, 8, s).rz(-90).move(.032, wr, zf), L([(.010, 0), (.010, .006), (0, .007)], 0, 8, s).rz(-90).move(.032, wr, zr)]
    return join(m).rz(-4.5)


def plank(l, w0, w1, t, mat, q, top=0.):
    """Board that widens from w0 at its foot (y = 0) to w1 at its head (y = l), head rounded; it stands upright in the plane z = 0."""
    o = [(-w0 / 2, 0), (w0 / 2, 0), (w1 / 2, l - top)] + ([(w1 * .30, l - top * .22), (0, l), (-w1 * .30, l - top * .22)] if top and q < 2 else []) + [(-w1 / 2, l - top)]; return prism(o, t, mat, .003 if q == 0 else 0)


@prop("adirondack", (8, 24, 65, 140), box=(.74, .5, .75), near=2, shade=1.05, seat="chair", seats=[(0, .33, .02, 0)])
def adirondack(q):
    """Garden chair of recycled plastic boards: sloping seat, fan-shaped back, broad arms."""
    k = I["tintplastic"]; t = .021; m = []; sy = lambda z: .355 - .115 * np.clip((z + .36) / .50, 0, 1) - .012 * np.sin(np.pi * np.clip((z + .36) / .5, 0, 1)); lean = 24.
    if q < 3: n = 6 if q < 2 else 3; m += [slat((-.265, sy(z), z), (.265, sy(z), z), .50 / n - .010, t, q, k, (0, 1, .2)) for z in (-.36 + .50 * (i + .5) / n for i in range(n))]; m.append(slat((-.265, .325, -.375), (.265, .325, -.375), .075, t, q, k, (0, 0, 1)) if q < 2 else None)
    nb = 5 if q < 2 else 3 if q == 2 else 1; L_ = [.73, .775, .79, .775, .73] if nb == 5 else [.73, .79, .73] if nb == 3 else [.78]
    for i in range(nb): u = i - (nb - 1) / 2; f = 5 / nb; m.append(plank(L_[i], .086 * f, .112 * f, t, k, q, .045).rz(-u * f * 2.0).move(u * .092 * f, 0, 0).rx(lean).move(0, .245, .135))
    if q < 2: m += [slat((-.27, .52, .275), (.27, .52, .275), .06, t, q, k, (0, 0, 1)), slat((-.24, .84, .420), (.24, .84, .420), .055, t, q, k, (0, 0, 1))]
    for s in (-1, 1):
        m += [slat((s * .335, 0, -.33), (s * .335, .555, -.33), .100, t, q, k, (1, 0, 0)), slat((s * .285, .325, -.37), (s * .285, .015, .47), .105, t, q, k, (1, 0, 0)), prism([(s * .27, .42), (s * .405, .40), (s * .405, .05), (s * .345, -.36), (s * .285, -.36), (s * .27, 0)], t, k, .003 if q == 0 else 0).rx(-90).move(0, .565, 0) if q < 3 else box(.12, .02, .75, 0, k, (s * .33, .555, -.03))]
        if q < 2: m.append(slat((s * .335, .555, .30), (s * .300, .16, .24), .07, t, q, k, (1, 0, 0)))
    return join(m)


@prop("umbrella_shut", (12, 35, 90, 220), post=(.09, 2.), near=2, proxy=1, shade=.7)
def umbrella_shut(q):
    """The market umbrella of the cafe tables, folded and strapped."""
    k = I["tintcloth"]; m = [B(.74, .055, .74, q, I["black"], b=.006, foot=True), L([(.040, .055), (.040, .30)], q, 14, I["aluminium"], cap=False), L([(.022, .3), (.022, 2.86), (.03, 2.87), (.02, 2.91), (0, 2.915)], q, 10, I["aluminium"], cap=False)]; n = (32, 16, 8, 5)[q]
    pr = [(.070, 1.34), (.112, 1.36), (.118, 1.50), (.098, 1.78), (.072, 1.90), (.078, 1.98), (.092, 2.14), (.076, 2.45), (.046, 2.74), (.028, 2.84)] if q < 2 else [(.09, 1.34), (.115, 1.5), (.076, 1.92), (.090, 2.14), (.028, 2.84)]; m.append(lathe(pr, n, k, cap=False, S=80., flute=(8, .032, 0, 2.7)) if q < 2 else L(pr, 1, n * 2, k, cap=False))
    if q < 2: m.append(L([(.070, 1.875), (.074, 1.88), (.074, 1.92), (.070, 1.925)], 0, 16, k, cap=False))
    return join(m)


@prop("waterbag", (8, 24, 60), near=1, shade=.5, slope=1)
def waterbag(q):
    """Watering bag zipped round the stem of a young tree."""
    n = (18, 10, 6)[q]; g = np.random.default_rng(3); a = np.arange(n) / n * 2 * np.pi; w = g.uniform(-1, 1, (7, n)); pr = [(.225, -.03), (.250, .06), (.240, .18), (.200, .34), (.150, .48), (.105, .56), (.060, .555)] if q < 2 else [(.24, -.03), (.24, .14), (.10, .56)]; V = [np.c_[(r + .014 * w[i % 7] * (q < 2)) * np.cos(a) * 1.05, np.full(n, y) + .008 * w[(i + 3) % 7] * (0 < i), -(r + .014 * w[i % 7] * (q < 2)) * np.sin(a)] for i, (r, y) in enumerate(pr)]
    P = np.array([[V[i][j], V[i][(j + 1) % n], V[i + 1][(j + 1) % n], V[i + 1][j]] for i in range(len(V) - 1) for j in range(n)]); m = [Mesh(P, np.stack([P[..., 0] + P[..., 2], P[..., 1]], -1), I["tintplastic"], 0, 60.)]
    if q == 0: m.append(T([(x, y, -.262 + .44 * max(0, y - .10) ** 1.12) for x, y in ((0, .02), (.002, .18), (0, .34), (.002, .50))], .006, 0, I["trim"], 5))
    return join(m)


@prop("hurdles", (12, 36, 90, 180), box=(1.2, 1., 1.7), near=2)
def hurdles(q):
    """A row of track hurdles pushed into one another beside the lane."""
    z, wt, bk = I["zinc"], I["white"], I["black"]; n = (10, 10, 6, 1)[q]; m = []
    if q == 3: return join([box(1.04, .07, 1.2, 0, wt, (0, .84, 0)), box(1.1, .04, 1.6, 0, z, (0, .02, 0))])
    for i in range(n):
        c = (i - (n - 1) / 2) * 1.25 / n; h = [B(1.04, .07, .022, 1 if q == 0 else q, wt, (0, .845, 0), 0)] + [box(.15, .076, .030, 0, bk, (s * .30, .842, 0)) for s in (-1, 1)] * (q < 2)
        for s in (-1, 1): h += [T([(s * .48, .02, .02), (s * .48, .86, .016)], .013, q, z, 6, cap=False), T([(s * .48, .02, -.02), (s * .48, .02, .60)] if q else fillet([(s * .48, .06, -.03), (s * .48, .02, 0), (s * .48, .02, .60)], .02, 2), .015, q, z, 6)]
        if q < 2: h.append(T([(-.48, .02, .58), (.48, .02, .58)], .013, q, z, 5, cap=False))
        m.append(join(h).move(0, 0, c - .28))
    return join(m)


@prop("vaultpit", (14, 40, 120, 340), box=(6.6, .84, 4.25), near=2)
def vaultpit(q):
    """Foam of the pole vault under its weather cover, 6.6 by 4.25 m: the cover is pulled over the edges, sinks in a little between them and is held by straps."""
    k, bk = I["tintplastic"], I["black"]; W, H, D, r = 6.6, .84, 4.25, .11; m = [box(W - .25, .10, D - .25, 0, bk)]
    if q > 1: return join(m + [box(W, H - .05, D, 0, k, (0, .05, 0))])
    n, l = ((22, 14), (10, 6))[q]; g = np.random.default_rng(5); a = g.uniform(0, 6.28, 6)
    def top(u, v): x, z = (.5 - u) * (W - 2 * r), (v - .5) * (D - 2 * r); e = np.clip(4 * u * (1 - u), 0, 1) ** .5 * np.clip(4 * v * (1 - v), 0, 1) ** .5; return (x, H - .035 * e - .010 * e * (np.sin(2.1 * x + a[0]) * np.sin(3.3 * z + a[1]) + .6 * np.sin(4.7 * x + 2.9 * z + a[2])), z)
    m.append(grid(top, n, l, k, S=70.)); x, z = W / 2, D / 2
    for w, d, turn, c in ((W, z, 0, n), (W, z, 180, n), (D, x, 90, l), (D, x, 270, l)):   # the four sides, with the round edge between them and the top
        rows = [(.05, .012), (.28, .0), (H - r, .0), (H - r * .45, .16 * r), (H - r * .12, .5 * r), (H, r)] if q == 0 else [(.05, 0), (H - r, 0), (H, r)]
        P = np.array([[(((.5 - i / c) * (w - 2 * o)), y, -(d - o) + (.012 * np.sin(5.1 * i + a[3]) * (1 - y / H) if q == 0 else 0)) for i in range(c + 1)] for y, o in rows]); F = np.array([[P[j, i], P[j, i + 1], P[j + 1, i + 1], P[j + 1, i]] for j in range(len(rows) - 1) for i in range(c)]); m.append(Mesh(F, np.stack([F[..., 0], F[..., 1]], -1), k, 0, 60.).ry(turn))
    if q == 0:
        for s in (-1, 1): m += [box(.05, .46, .012, 0, bk, (t, .10, s * (z + .004))) for t in (-2.6, -1.3, 0, 1.3, 2.6)] + [box(.012, .46, .05, 0, bk, (s * (x + .004), .10, t)) for t in (-1.4, 0, 1.4)]
    return join(m)


@prop("plaque_stone", (10, 30, 80, 160), near=2, box=(.8, .5, .55), shade=.9)
def plaque_stone(q):
    """Low rough granite block with a small bronze tablet on its sloping face."""
    m = [rough(.80, .52, .55, q, 13).warp(lambda p: p + np.array([0, 0, 1]) * (.16 * np.clip(p[:, 1:2] / .52, 0, 1) * (p[:, 2:3] < 0)))]
    if q < 3: m.append(box(.34, .22, .014, .003 if q == 0 else 0, I["bronze"]).rx(17).move(0, .19, -.246))
    return join(m)


# ---------------------------------------------------------------- terrace in front of the Pitts library
@prop("chair_slat", (6, 18, 45, 90), post=(.27, .8), near=1, shade=.62, seat="chair", seats=[(0, .44, 0, 0)])
def chair_slat(q):
    """Steel armchair with a slatted back and seat; its back and rear legs meet in a chevron."""
    k = I["tintpaint"]; r = .0118; x = .262; m = []; f = (4, 2, 1, 1)[q]
    for s in (-1, 1): m += [T(fillet([(s * x, .845, .305), (s * x, .425, .165), (s * x, 0, .315)], .035, f), r, q, k, 7), T(fillet([(s * x * 1.02, 0, -.275), (s * x * 1.02, .575, -.225), (s * x * 1.02, .662, -.125), (s * x * 1.01, .655, .240)], .03, f), r, q, k, 7)]
    if q == 3: return thin(join(m + [box(.50, .40, .02, 0, k).rx(18).move(0, .43, .17), box(.50, .02, .42, 0, k, (0, .42, -.03))]), .016)
    m += [T([(-x, y, z), (x, y, z)], r, q, k, 7) for y, z in ((.842, .304), (.470, .180), (.425, -.215))]; n = (7, 7, 4)[q]; w = (.026, .026, .055)[q]
    for i in range(n): u = (i - (n - 1) / 2) * .485 / n; m += [slat((u, .470, .180), (u, .842, .304), w, .006, q, k, (0, 0, 1)), slat((u, .428, -.215), (u, .428, .170), w, .006, q, k)]
    return thin(join(m), .014) if q == 2 else join(m)


@prop("table_x", (8, 24, 65, 140), box=(.8, .74, .8), near=2, shade=.95)
def table_x(q):
    """Square steel table on two crossed frames."""
    k = I["tintpaint"]; w = .80; m = [B(w, .022, w, q, k, (0, .713, 0), .004)]
    if q < 2: m += [box(w - .06, .018, .02, 0, k, (0, .695, s * (w / 2 - .06))) for s in (-1, 1)]
    for s in (-1, 1): m += [T([(s * (.30 - .02 * (e > 0)), 0, e * .33), (s * (.30 - .02 * (e > 0)), .70, -e * .27)], .013, q, k, 7) for e in (-1, 1)] if q < 3 else [box(.02, .7, .5, 0, k, (s * .29, 0, 0))]
    if q < 2: m.append(T([(-.29, .362, .01), (.29, .362, .01)], .010, q, k, 6))
    return thin(join(m), .016) if q == 2 else join(m)


def _wrap(q, n, prof, mat, S=70.):
    """Skin of a tub: prof(t) gives (x, z) of the inner line, height of its foot and of its rim for t = -1 … 1 round the back."""
    m = []; t = np.linspace(-1, 1, n + 1); rows = (5, 3, 2, 1)[q]
    for off, flip in ((.026, False), (-.026, True)):
        def f(u, v):
            a = -1 + 2 * u; x, z, y0, y1, nx, nz = prof(a); o = off * (1 - .25 * v) + .055 * v ** 1.5; y = y0 + (y1 - y0) * v; return (x + nx * o, y, z + nz * o)
        g = grid(f, n, rows, mat, S, uv=(1.5, .6)); m.append(g.flipped() if flip else g)
    e = []
    for a, b in zip(t[:-1], t[1:]):                                                 # the rolled rim
        c = []
        for u in (a, b): x, z, y0, y1, nx, nz = prof(u); c.append([(x + nx * (o * .75 + .055), y1, z + nz * (o * .75 + .055)) for o in (.026, -.026)])
        e.append([c[0][0], c[1][0], c[1][1], c[0][1]])
    m.append(Mesh(e, [[(0, 0), (.1, 0), (.1, .05), (0, .05)]] * len(e), mat, 0, S)); return join(m)


@prop("chair_wicker", (8, 24, 65, 140), box=(.78, .62, .76), near=2, shade=1., seat="chair", seats=[(0, .40, -.04, 0)])
def chair_wicker(q):
    """Woven tub chair: the high back runs down into the arms."""
    k = I["wicker"]; n = (22, 12, 7, 5)[q]
    def prof(a):
        s = np.sign(a); b = abs(a); th = np.radians(90 - 90 * min(b / .62, 1.)); f = max(0., b - .62) / .38                 # half round behind, straight arms in front
        x, z = s * .315 * np.cos(th), .02 + .30 * np.sin(th) - .36 * f; nx, nz = (s * np.cos(th), np.sin(th)) if f == 0 else (s, 0.); h = .86 - .24 * np.clip((b - .22) / .5, 0, 1) ** 1.2 - .02 * f; return x, z, .13, h, nx, nz
    m = [_wrap(q, n, lambda a: (lambda r: (*r[:4], r[4], r[5]))(prof(a)), k)]; m.append(B(.60, .20, .60, q, k, (0, .13, -.03), .03)); m.append(B(.56, .085, .55, q, I["wicker"], (0, .33, -.05), .035))
    if q < 3: m += [L([(.016, 0), (.022, .14)], q, 8, I["pole"], cap=False).move(x, 0, z) for x in (-.29, .29) for z in (-.30, .24)]
    for s in (-1, 1): m.append(B(.055, .46, .04, q, k, (s * .325, .13, -.345), .015))
    return join(m)


@prop("table_wicker", (8, 24, 65, 140), post=(.33, .42), near=2, shade=1.)
def table_wicker(q):
    k = I["wicker"]; return join([L([(.27, .03), (.30, .10), (.31, .20), (.30, .32), (.29, .385), (.335, .392), (.335, .415), (.325, .42), (0, .42)], q, 24, k, cap=False)] + [L([(.014, 0), (.018, .05)], q, 6, I["pole"], cap=False).move(.22 * np.cos(a), 0, .22 * np.sin(a)) for a in (.8, 2.4, 3.9, 5.5)] * (q < 2))


@prop("pedestal", (12, 40, 120), box=(.64, .45, .64), near=2, shade=1.2)
def pedestal(q):
    """Stone block under a lamp post."""
    s = I["caststone"]; return join([B(.70, .07, .70, q, s, b=.008, foot=True), B(.60, .30, .60, q, s, (0, .07, 0), .006, foot=True)] + ([box(.66, .08, .66, .012 if q == 0 else 0, s, (0, .37, 0))]))


def _bush(q, plants, seed, leaf="leaf", tilt=1.):
    """Planting of a pot (leaf: material of the leaves; tilt: how far the blossoms look to the side): leaves and blossoms of several kinds, each (angle, width, reach, foot height, top height, how far it hangs over, blossom material, blossoms, leaves, optionally how high the blossoms stand over the leaves: 1 = 2 to 5 cm)."""
    g = np.random.default_rng(seed); P, M_, X = [], [], []; k = (1., 1.7, 2.7, 4.2)[q]; share = (1., .30, .11, .035)[q]; heads = []
    def put(c, n, s, mat, x, long=1., roll=None):
        n = n / np.linalg.norm(n); t = np.cross(n, [np.cos(c[0] * 91 + c[2] * 57), .13, np.sin(c[0] * 91 + c[2] * 57)]) if roll is None else np.cross(n, roll); t = t / max(np.linalg.norm(t), 1e-6); b = np.cross(n, t); return [c - t * s * long, c - b * s, c + t * s * long, c + b * s], mat, x
    out = []; fl = []
    for a0, wide, reach, y0, y1, hang, mat, nf, nl, *lift in plants:
        for i in range(max(3, int(nl * share)) if nl else 0):
            a, d = np.radians(a0 + g.uniform(-wide, wide)), reach * g.random() ** .6; over = max(0., d - .46); y = y0 + (y1 - y0) * (1 - (d / reach) ** 2) * g.uniform(.55, 1.02) - hang * over * g.uniform(.4, 1.8); c = np.array([d * np.cos(a), y, d * np.sin(a)]); n = np.array([np.cos(a) * (.3 + d * 1.6) + g.normal() * .40, 1. - over * 2, np.sin(a) * (.3 + d * 1.6) + g.normal() * .40]); out.append(put(c, n, .0175 * k * g.uniform(.8, 1.3), I[leaf], int(20 + 60 * g.random()), 1.9))
        for i in range(max(2, int(nf * share * (1.6 if q else 1)))):
            a, d = np.radians(a0 + g.uniform(-wide, wide) * .92), reach * (.18 + .86 * g.random() ** .55); over = max(0., d - .46); y = y0 + (y1 - y0) * (1 - (d / reach) ** 2) + (.035 * g.random() + .02) * (lift or [1.])[0] - hang * over * g.uniform(.5, 2.); c = np.array([d * np.cos(a), y, d * np.sin(a)]); n = np.array([np.cos(a) * (.35 + d * 1.5) * tilt + g.normal() * .25 * tilt, .9 - over * 1.5, np.sin(a) * (.35 + d * 1.5) * tilt + g.normal() * .25 * tilt]); n /= np.linalg.norm(n); s = .0235 * k * g.uniform(.85, 1.2); x = int(30 + 60 * g.random())
            if q == 0:
                t = np.cross(n, [.3, .2, .9]); t /= np.linalg.norm(t); b = np.cross(n, t)
                for w in (0., np.pi / 4): u, v = t * np.cos(w) + b * np.sin(w), b * np.cos(w) - t * np.sin(w); fl.append(([c - u * s, c - v * s * .92, c + u * s, c + v * s * .92], I[mat], x))
                e = c + n * .004; fl.append(([e - t * s * .27, e - b * s * .27, e + t * s * .27, e + b * s * .27], I["petaleye"], x))
            else: fl.append(put(c, n, s * .85, I[mat], x))
    def mesh(L_, both): m = Mesh([a for a, _, _ in L_], [[(0, 0), (.05, 0), (.05, .05), (0, .05)]] * len(L_), [b for _, b, _ in L_], 0, 5.); m.X = np.repeat(np.array([x for _, _, x in L_])[:, None], 4, 1).astype(np.int32); m = shade(m); dn = m.N[..., 1] < 0; m.N[dn] *= -1; h = m.flipped(); h.N = m.N[:, [1, 0, 3, 2]]; return join([m, h]) if both else m
    return join([mesh(out, q > 1), mesh(fl, q > 0)])


def _fountain(q, n, r, h, at, seed, lean=(0., 0.)):
    """Tuft of fountain grass: blades that rise, bend over and hang."""
    g = np.random.default_rng(seed); m = []; seg = (3, 2, 2, 1)[q]; w = (.0038, .008, .018, .05)[q]
    for i in range(max(3, int(n * (1, .42, .16, .06)[q]))):
        a = g.uniform(0, 2 * np.pi); l = h * g.uniform(.7, 1.15); o = r * g.uniform(.45, 1.1); d = np.array([np.cos(a) + lean[0], 0, np.sin(a) + lean[1]]); t = np.linspace(0, 1, seg + 1); p = np.array(at) + d[None] * (o * t[:, None] ** 1.6) + np.c_[np.zeros(seg + 1), l * (t * 1.55 - t ** 2.6 * g.uniform(.75, 1.25)), np.zeros(seg + 1)] + np.array([np.cos(a * 3), 0, np.sin(a * 3)]) * .03; s = np.array([-np.sin(a), 0, np.cos(a)]) * w; ww = (1 - .75 * t)[:, None]; x = (20 + 200 * t).astype(np.int32)
        for j in range(seg): z = Mesh([[p[j] - s * ww[j], p[j] + s * ww[j], p[j + 1] + s * ww[j + 1], p[j + 1] - s * ww[j + 1]]], None, I["grasstan"], 0, 5.); z.X = np.array([[x[j], x[j], x[j + 1], x[j + 1]]], np.int32); m += [z]
    m = shade(join(m)); m.N = np.tile([0., .92, 0.], (len(m), 4, 1)) + .39 * m.N; m.N /= np.linalg.norm(m.N, axis=2, keepdims=True); h = m.flipped(); h.N = m.N[:, [1, 0, 3, 2]]; return join([m, h])


@prop("planter", (8, 24, 70, 160), post=(.47, .8), near=2, shade=1.25)
def planter(q):
    """Flower pot of cast stone with white summer flowers."""
    pr = [(.30, 0), (.32, .02), (.33, .05), (.36, .20), (.41, .45), (.425, .58), (.42, .62), (.45, .635), (.475, .66), (.478, .70), (.465, .73), (.44, .74), (.415, .735), (.405, .70), (.40, .66)]; pr = pr if q == 0 else [pr[i] for i in ((0, 2, 4, 6, 7, 9, 11, 13) if q == 1 else (0, 4, 6, 9, 11, 13) if q == 2 else (0, 5, 9, 12))]
    m = shade(join([lathe(pr, (26, 16, 10, 6)[q], I["caststone"], cap=False), lathe([(.405, .665), (0, .67)], (12, 8, 6, 4)[q], I["soil"], cap=False)]))
    green = shade(grid(lambda u, v: ((1 - v) * .45 * np.cos(-u * 2 * np.pi), .71 + .20 * (1 - (1 - v) ** 2) + .02 * np.sin(u * 44 + v * 9), (1 - v) * .45 * np.sin(-u * 2 * np.pi)), (12, 8, 6, 4)[q], (3, 2, 1, 1)[q], I["leaf"], uv=(2.6, .5)))
    return join([m, green, _bush(q, [(a, 70, .49, .72, .925, .8, "petal", 26, 130, .35) for a in (20, 140, 260)], 9)])


@prop("pot_stone", (8, 24, 70, 160), post=(.50, .95), near=2, shade=1.3)
def pot_stone(q):
    """Large flower pot of cast stone with summer flowers and fountain grass."""
    s = I["caststone"]; pr = [(.470, 0), (.482, .012), (.482, .048), (.462, .060), (.456, .066), (.470, .078), (.472, .100), (.452, .116), (.436, .124), (.443, .400), (.449, .612), (.462, .622), (.474, .640), (.474, .664), (.460, .682), (.452, .692), (.462, .735), (.485, .780), (.516, .815), (.530, .845), (.530, .880), (.515, .900), (.485, .903), (.470, .880), (.460, .850)]
    if q == 1: pr = [pr[i] for i in (0, 2, 4, 6, 8, 10, 12, 14, 15, 17, 19, 20, 21, 23, 24)]
    elif q == 2: pr = [pr[i] for i in (0, 8, 11, 13, 15, 19, 20, 22, 24)]
    elif q == 3: pr = [pr[i] for i in (0, 10, 20, 24)]
    m = shade(join([lathe(pr, (28, 16, 10, 6)[q], s, cap=False), lathe([(.462, .855), (0, .87)], (14, 8, 6, 4)[q], I["soil"], cap=False)]))
    green = shade(grid(lambda u, v: ((1 - v) * .53 * np.cos(-u * 2 * np.pi), .885 + .26 * (1 - (1 - v) ** 2) + .02 * np.sin(u * 37 + v * 9), (1 - v) * .53 * np.sin(-u * 2 * np.pi)), (14, 9, 6, 4)[q], (3, 2, 1, 1)[q], I["leaf"], uv=(2.6, .5)))
    b = _bush(q, [(340, 60, .62, .91, 1.42, .35, "petalorange", 46, 240), (278, 46, .60, .91, 1.30, .45, "petalyellow", 34, 170), (218, 46, .64, .90, 1.22, 1.35, "petalpink", 52, 200), (62, 66, .63, .91, 1.27, .7, "petalyellow", 16, 300)], 4)
    return join([m, green, b, _fountain(q, 105, .52, .60, (-.17, .95, .08), 5, (-.35, .1))])


def _bowl(q):
    """Low bowl of terracotta, 54 cm wide and 23 cm high, with two rolls round it; below the lower one it has grown green."""
    pr = [(.165, 0), (.172, .008), (.176, .03), (.200, .062), (.226, .098), (.240, .124), (.250, .130), (.254, .139), (.250, .148), (.247, .152), (.254, .178), (.268, .186), (.274, .198), (.273, .214), (.264, .226), (.250, .229), (.240, .222), (.236, .200)]
    lo, up = ((range(6), range(5, 18)), ((0, 2, 4, 5), (5, 7, 9, 10, 12, 14, 16, 17)), ((0, 4, 5), (5, 9, 12, 15, 17)), ((0, 5), (5, 13)))[q]; n = (30, 18, 10, 6)[q]
    return shade(join([lathe([pr[i] for i in lo], n, I["terramoss"], cap=False), lathe([pr[i] for i in up], n, I["terracotta"], cap=False), lathe([(.238, .205), (0, .212)], (14, 8, 6, 4)[q], I["soil"], cap=False)]))


def _pansies(q, kinds, seed):
    """Bowl with low plants: soil and small dark leaves, over them the flowers, which look to the side more than upward.  kinds: angle, half the width, material, flowers, leaves."""
    g = shade(grid(lambda u, v: ((1 - v) * .235 * np.cos(-u * 2 * np.pi), .212 + (.022 if q == 0 else .055) * (1 - (1 - v) ** 2) + .008 * np.sin(u * 37 + v * 9), (1 - v) * .235 * np.sin(-u * 2 * np.pi)), (12, 8, 6, 4)[q], (3, 2, 1, 1)[q], I["soil" if q == 0 else "leafdark"], uv=(1.4, .3)))
    return join([_bowl(q), g, _bush(q, [(a, w, .255, .232, .318, .4, m, nf, nl, .9) for a, w, m, nf, nl in kinds], seed, "leafdark", 1.5)])


@prop("bowl_pansy", (7, 20, 55, 130), post=(.27, .34), near=2, shade=1.25)
def bowl_pansy(q):
    """Bowl of terracotta with pansies, as in winter and spring; the instance colour is that of the flowers."""
    return _pansies(q, [(a, 66, "petal", 27, 120) for a in (30, 150, 270)], 31)


@prop("bowl_viola", (7, 20, 55, 130), post=(.27, .34), near=2, shade=1.25)
def bowl_viola(q):
    """The same bowl with pansies of a deep violet and of a dark wine red."""
    return _pansies(q, [(20, 70, "petalviola", 17, 120), (75, 60, "petalmaroon", 12, 0), (150, 70, "petalviola", 16, 120), (215, 60, "petalmaroon", 12, 0), (270, 70, "petalviola", 15, 120)], 33)


def _petals(c, n, s, long=1., roll=0., spin=None):
    """Small four-cornered faces: middles c, directions n, half widths s (long times that in length); spin: direction the long axis keeps to. Front side toward n."""
    n = n / np.linalg.norm(n, axis=1, keepdims=True); up = np.tile([0., 1., 0.], (len(n), 1)) if spin is None else spin; t = up - (up * n).sum(1, keepdims=True) * n; bad = np.linalg.norm(t, axis=1) < .05; t[bad] = np.cross(n[bad], [1., 0., 0.]); t /= np.linalg.norm(t, axis=1, keepdims=True)
    b = np.cross(n, t); r = np.broadcast_to(roll, len(n))[:, None]; t, b = t * np.cos(r) + b * np.sin(r), b * np.cos(r) - t * np.sin(r); s = np.broadcast_to(s, len(n))[:, None]; return np.stack([c - t * s * long, c - b * s, c + t * s * long, c + b * s], 1)


@prop("bowl_summer", (9, 26, 70, 160), post=(.42, .62), near=2, shade=1.35)
def bowl_summer(q):
    """The same bowl in summer and autumn: a loose bush of lantana with lilac heads, spikes of violet sage between them; it hangs over the rim and hides most of the bowl."""
    g = np.random.default_rng(35); C_ = np.array([0., .30, 0.]); size = (1., 1.6, 2.6, 4.)[q]; pick = (1., .40, .115, .04)[q]
    def shell(a, e):                                                                # distance of the surface from the middle in a direction: some lobes, no two sides alike
        k = 1 + .10 * np.sin(2 * a + 1.3) + .08 * np.sin(3 * a - .7 + 2.1 * e) + .07 * np.sin(5 * a + 3 * e) + .05 * np.sin(9 * a - 5 * e + 2); return k / np.sqrt((np.cos(e) / .47) ** 2 + (np.sin(e) / (.33 + .06 * np.sin(a + .4))) ** 2) * np.where(e < 0, 1 - .15 * np.sin(-e), 1)
    di = lambda a, e: np.c_[np.cos(e) * np.cos(a), np.sin(e), np.cos(e) * np.sin(a)]
    parts = []
    def add(P, out, mat, sway, both=False):                                          # light falls on the bush as a whole and a little on each leaf
        m = Mesh(P, [[(0, 0), (.05, 0), (.05, .05), (0, .05)]] * len(P), mat, 0, 5.); m.X = np.repeat(sway[:, None], 4, 1).astype(np.int32); f = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]); f /= np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-9)
        n = f * .62 + out * .55 + [0., .16, 0.]; m.N = np.repeat((n / np.linalg.norm(n, axis=1, keepdims=True))[:, None], 4, 1); parts.append(m)
        if both: h = m.flipped(); h.N = m.N[:, [1, 0, 3, 2]]; parts.append(h)
    sw = lambda k: g.integers(20, 90, k); num = lambda k: max(3, int(round(k * pick)))
    # inside: dark, seen between the leaves
    nu, nv = ((18, 7), (12, 5), (8, 3), (6, 2))[q]; dome = shade(grid(lambda u, v: tuple(C_ + di(np.array([-u * 2 * np.pi]), np.array([-.72 + v * (.72 + np.pi / 2)]))[0] * shell(-u * 2 * np.pi, -.72 + v * (.72 + np.pi / 2)) * (.72 if q == 0 else .84)), nu, nv, I["leafshade" if q == 0 else "leafdark"], uv=(2.6, 1.))); parts.append(dome)
    k = (430, 120, 0, 0)[q]; a, e = g.uniform(0, 2 * np.pi, k), np.arcsin(g.uniform(-.6, 1., k)); d = di(a, e)
    if k: add(_petals(C_ + d * (shell(a, e) * g.uniform(.74, .88, k))[:, None], d + g.normal(0, .28, (k, 3)), .031 * (1., 1.7)[q] * g.uniform(.8, 1.2, k), 1.6, g.normal(0, .8, k)), d, np.where(g.random(k) < .8, I["leafdark"], I["leafmid"]), sw(k))
    k = num(1350); a, e = g.uniform(0, 2 * np.pi, k), np.arcsin(g.uniform(-.55, 1., k)); d = di(a, e); r = shell(a, e) * (.80 + .24 * g.random(k) ** .7); n = d + g.normal(0, .42, (k, 3)) + [0, .30, 0]; mat = np.where(g.random(k) < .50, I["leafmid"], np.where(g.random(k) < .75, I["leafdark"], I["leaf"]))
    add(_petals(C_ + d * r[:, None], n, .0152 * size * g.uniform(.75, 1.3, k), 1.75, g.normal(0, .7, k)), d, mat, sw(k))
    if q < 2:                                                                        # shoots that stand out of the surface or hang over the rim
        ks = (34, 14)[q]; a, e = g.uniform(0, 2 * np.pi, ks), np.arcsin(g.uniform(-.40, .95, ks)); d = di(a, e); o = C_ + d * (shell(a, e) * .90)[:, None]; go = d + [0, .45, 0] + g.normal(0, .25, (ks, 3)); go /= np.linalg.norm(go, axis=1, keepdims=True); L_ = g.uniform(.09, .17, ks); nn = (6, 3)[q]
        for i in range(nn):
            f = (i + .6) / nn; c = o + go * (L_ * f)[:, None] - np.c_[np.zeros(ks), .05 * f ** 2 * (1 - go[:, 1]), np.zeros(ks)]; side = np.cross(go, d + [.01, .02, .015]); side /= np.linalg.norm(side, axis=1, keepdims=True)
            for s in (-1, 1): ln = side * s + go * .7; add(_petals(c + ln * .014 * size, d * .8 + [0, .5, 0] + g.normal(0, .3, (ks, 3)), .0105 * size * (1.1 - .4 * f), 1.8, 0., ln), d, np.where(g.random(ks) < .6, I["leafmid"], I["leaf"]), sw(ks), q == 0)
    k = num(74) if q else 74; a, e = g.uniform(0, 2 * np.pi, k), np.arcsin(g.uniform(-.12, .97, k)); d = di(a, e); c = C_ + d * (shell(a, e) * g.uniform(1.0, 1.09, k))[:, None]; n = d + [0, .55, 0] + g.normal(0, .15, (k, 3)); s = .0215 * (1., 1.5, 2.3, 3.4)[q] * g.uniform(.8, 1.2, k); w = sw(k); m = np.where(g.random(k) < .86, I["petallilac"], I["petalpink"])
    for w_ in (0., np.pi / 4) if q == 0 else (0.,): add(_petals(c, n, s, 1., w_), d, m, w, q > 0)
    if q == 0: nn = n / np.linalg.norm(n, axis=1, keepdims=True); add(_petals(c + nn * .006, n, s * .55, 1., .4), d, np.full(k, I["petallilac"]), w)
    k = (17, 11, 5, 2)[q]; a = np.r_[g.normal(1.5, .45, k - k // 3), g.normal(4.3, .4, k // 3)]; e = g.uniform(.45, 1.35, k); d = di(a, e); o = C_ + d * shell(a, e)[:, None]; go = d * .35 + [0, 1., 0] + g.normal(0, .10, (k, 3)); nn = (7, 2, 1, 1)[q]
    for i in range(nn):
        f = (i + .5) / nn; c = o + go * (.13 * f); h = g.uniform(0, 2 * np.pi, k); out = np.c_[np.cos(h), np.full(k, .3), np.sin(h)]; add(_petals(c + out * .006, out, (.0135 - .006 * f) * (1., 1.9, 3.2, 4.4)[q], (1.1, 2.4, 2., 2.)[q]), d, np.full(k, I["petalviolet"]), sw(k), True)
        if q == 0: add(_petals(c - out * .006, -out, .0135 - .006 * f, 1.1), d, np.full(k, I["petalviola"]), sw(k), True)
    return join([_bowl(q), *parts])


@prop("tallgrass", (6, 18, 50, 130), near=1)
def tallgrass(q):
    """Clump of fountain grass as it grows at the pillars of the main gate: green blades, tan plumes."""
    return join([_fountain(q, 62, .60, .66, (0, 0, 0), 5).mat(I["leaf"]), _fountain(q, 40, .62, .84, (0, 0, 0), 6)])


# ---------------------------------------------------------------- marks on the paving. x to the right of the reader, y away from the reader, who looks along the heading
def stroke(p, w, mat, q=0, y=.004, wob=0., g=None):
    p = np.asarray(p, float); p = p if q == 0 else simp(p, (.004, .012, .035)[min(q, 2)])
    if wob and q == 0:                                                              # a hand is never quite straight
        o = [p[0]]
        for a, b in zip(p[:-1], p[1:]): n = max(1, int(np.hypot(*(b - a)) / .16)); o += [a + (b - a) * (i + 1) / n + (g.normal(0, wob, 2) if i < n - 1 else 0) for i in range(n)]
        p = np.array(o)
    d = np.gradient(p, axis=0) if len(p) > 2 else np.tile(p[-1] - p[0], (len(p), 1)); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); n = np.c_[-d[:, 1], d[:, 0]] * w / 2; run = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; l, r = p + n, p - n; f = lambda v: (v[0], y, -v[1])
    P = [[f(r[i]), f(r[i + 1]), f(l[i + 1]), f(l[i])] for i in range(len(p) - 1)]; return Mesh(P, [[(-1, run[i]), (-1, run[i + 1]), (1, run[i + 1]), (1, run[i])] for i in range(len(p) - 1)], I[mat], 0, 30.)


def arc(cx, cy, rx, ry, a0, a1, n=10): a = np.radians(np.linspace(a0, a1, n + 1)); return np.c_[cx + rx * np.cos(a), cy + ry * np.sin(a)]
HAND = {"W": (.86, [[(0, 1), (.2, 0), (.43, .72), (.64, 0), (.86, 1)]]), "E": (.56, [[(.55, .98), (0, 1), (.02, 0), (.56, .02)], [(.02, .52), (.45, .53)]]), "L": (.5, [[(0, 1), (.02, 0), (.5, .02)]]), "C": (.66, [arc(.36, .5, .36, .5, 48, 312)]), "O": (.76, [arc(.38, .5, .38, .5, 95, 455, 13)]), "M": (.84, [[(0, 0), (.10, 1), (.42, .32), (.73, 1), (.84, 0)]]),
        "H": (.64, [[(0, 1), (.02, 0)], [(.62, 1), (.64, 0)], [(.02, .5), (.63, .52)]]), "A": (.72, [[(0, 0), (.36, 1), (.72, 0)], [(.13, .36), (.60, .38)]]), "V": (.68, [[(0, 1), (.35, 0), (.68, 1)]]), "G": (.72, [np.r_[arc(.37, .5, .37, .5, 50, 340), [(.70, .46), (.44, .46)]]]), "R": (.60, [[(0, 0), (.02, 1)], np.r_[[(.02, .98)], arc(.26, .74, .30, .25, 80, -85, 7), [(.03, .48)]], [(.24, .48), (.60, 0)]]),
        "T": (.66, [[(0, .98), (.66, 1)], [(.33, .98), (.35, 0)]]), "D": (.66, [np.r_[[(.02, 0), (0, 1)], arc(.12, .5, .54, .5, 88, -88, 9), [(.02, .01)]]]), "Y": (.66, [[(0, 1), (.34, .48), (.66, 1)], [(.34, .48), (.32, 0)]]), "!": (.12, [[(.07, 1), (.05, .28)], [(.05, .10), (.055, .02)]]), " ": (.36, [])}


def chalk(t, h, w, mats, q, g, x0=None, y0=0.):
    """Hand-drawn capitals: h high, strokes w wide, one colour after the other."""
    tot = sum(HAND[c][0] * h + .16 * h for c in t) - .16 * h; x = -tot / 2 if x0 is None else x0; m = []; i = 0
    for c in t:
        k, dy, s = mats[i % len(mats)], g.normal(0, .025 * h), 1 + g.normal(0, .04); a = np.radians(g.normal(0, 2.)); i += c != " "
        for p in HAND[c][1]: p = np.asarray(p, float) * h * s; p = p @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) + [x, y0 + dy]; m.append(stroke(p, w, k, q, .004 + .0002 * (len(m) % 3), .004, g))
        x += (HAND[c][0] + .16) * h
    return join(m)


def sun(cx, cy, r, w, mat, q, g, rays=11): return join([stroke(arc(cx, cy, r, r * .96, 10, 372, 14), w, mat, q)] + [stroke([(cx + r * 1.28 * np.cos(a), cy + r * 1.28 * np.sin(a)), (cx + r * k * np.cos(a + e), cy + r * k * np.sin(a + e))], w, mat, q) for a, k, e in ((2 * np.pi * i / rays, g.uniform(1.7, 2.0), g.normal(0, .06)) for i in range(rays))])
def flower(cx, cy, r, w, a, b, q):
    th = np.linspace(0, 2 * np.pi, 41 if q == 0 else 21); k = r * (.62 + .38 * np.abs(np.cos(2.5 * th))); return join([stroke(np.c_[cx + k * np.cos(th), cy + k * np.sin(th)], w, a, q), stroke(arc(cx, cy, r * .24, r * .24, 0, 360, 8), w * 1.2, b, q), stroke(spline([(cx, cy - r * .95), (cx + r * .15, cy - r * 1.7), (cx - r * .05, cy - r * 2.6)], 3), w, "chalkblue", q)])


@prop("chalk_welcome", (9, 26, 60))
def chalk_welcome(q): return chalk("WELCOME!", .36, .030, ("chalkwhite", "chalkyellow", "chalkpink", "chalkblue"), q, np.random.default_rng(2))
@prop("chalk_day", (9, 26, 60))
def chalk_day(q): g = np.random.default_rng(5); return join([chalk("HAVE A", .24, .024, ("chalkpink",), q, g, y0=.17), chalk("GREAT DAY", .24, .024, ("chalkwhite",), q, g, y0=-.19)])
@prop("chalk_sun", (9, 26, 60))
def chalk_sun(q):
    g = np.random.default_rng(7); e = [stroke(arc(0, -.02, .115, .10, 205, 335, 6), .022, "chalkyellow", q)] + [stroke(arc(x, .055, .012, .020, 0, 360, 5), .016, "chalkyellow", q) for x in (-.065, .065)]; return join([sun(0, 0, .21, .028, "chalkyellow", q, g)] + e)
@prop("chalk_flower", (9, 26, 60))
def chalk_flower(q): return join([flower(-.24, .20, .20, .026, "chalkpink", "chalkyellow", q), flower(.22, .06, .15, .024, "chalkwhite", "chalkyellow", q)])


@prop("dash_blue", (12, 40, 90))
def dash_blue(q): return stroke([(0, -.41), (0, 0), (0, .41)] if q == 0 else [(0, -.41), (0, .41)], .20, "wornblue", 0)


def arrow(x, y, a, l, w, mat, q): c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); P = lambda u, v: (x + u * c - v * s, y + u * s + v * c); return [stroke([P(0, 0), P(l, 0)], w, mat, q), stroke([P(l - .13, .10), P(l, 0), P(l - .13, -.10)], w, mat, q)]
@prop("spray_blue", (10, 30, 70))
def spray_blue(q): m = "sprayblue"; w = .042; return join([stroke([(0, -1.1), (.02, -.35)], w, m, q), stroke([(.02, .35), (0, 1.1)], w, m, q), stroke(np.array(HAND["W"][1][0]) * .26 + [-.10, -.13], w * .8, m, q)] + arrow(.0, 1.25, 90, .34, w, m, q))
@prop("spray_orange", (10, 30, 70))
def spray_orange(q): m = "sprayorange"; w = .040; return join([stroke([(-.9, 0), (-.3, .02)], w, m, q), stroke([(.25, .02), (.95, 0)], w, m, q)] + [stroke(np.array(p, float) * .24 + [-.06, -.10], w * .8, m, q) for p in HAND["E"][1]] + arrow(1.05, 0, 0, .30, w, m, q) + arrow(-1.0, 0, 180, .30, w, m, q))
@prop("spray_white", (10, 30, 70))
def spray_white(q): m = "spraywhite"; w = .045; c = lambda x, y, a, b: stroke([(x + .22 * a, y), (x, y), (x, y + .22 * b)], w, m, q); return join([c(-.6, -.45, 1, 1), c(.6, -.45, -1, 1), c(.6, .45, -1, -1), c(-.6, .45, 1, -1)])


def inlay(c):
    """One letter of the word set into the paving of McDonough Plaza, in a plain roman face; its middle at the origin, foot toward the reader."""
    def f(q): from shuttle import letters; m = letters(c, 1.72, "inlay", "serif", track=0., eps=(1.6, 7., 20.)[min(q, 2)], size=1400).rx(90).ry(180).move(0, .004, .86); m.T[:] = 0; return m
    return f
for _c in "emory": REG["inlay_" + _c] = dict(fn=inlay(_c.upper()), lods=(14, 45, 110), version="inlay4")


# ---------------------------------------------------------------- gardens and courts of the houses in the north
@prop("light_dish", (7, 22, 60, 140), post=(.07, 1.23), near=2, lamp=(0, 1.13, 0, "bollard"), shade=.55)
def light_dish(q):
    """Low light beside a garden walk: a grey steel post and on its head a shallow dish that keeps the light on the ground (School of Nursing, two photographs)."""
    k, g = I["zinc"], I["globe"]
    if q >= 2: return thin(join([lathe([(.06, 0), (.06, 1.1)], (0, 0, 6, 4)[q], k, cap=False), lathe([(.056, 1.1), (.056, 1.155)], (0, 0, 6, 4)[q], g, cap=False), lathe([(.056, 1.155), (.21, 1.18), (0, 1.23)], (0, 0, 9, 6)[q], k, cap=False)]), .05)
    m = [L([(.088, 0), (.088, .010), (.064, .014), (.060, .020), (.060, 1.062), (.057, 1.070), (.050, 1.074), (.050, 1.098)], q, 18, k, cap=False), L([(.050, 1.098), (.056, 1.103), (.056, 1.150), (.050, 1.155)], q, 16, g, cap=False)]
    m.append(L([(.050, 1.154), (.070, 1.157), (.150, 1.160), (.198, 1.171), (.208, 1.177), (.211, 1.184), (.208, 1.191), (.196, 1.198), (.140, 1.214), (.060, 1.227), (0, 1.231)], q, 30, k, cap=False)); m += [around(box(.007, .085, .012, 0, k, (0, 1.072, -.060)), 4, a0=45), around(L([(.009, .010), (.009, .018), (0, .021)], q, 6, k, cap=False).move(0, 0, -.076), 4)] if q == 0 else []
    return join(m)


@prop("sofa_low", (8, 24, 65, 130), box=(1.2, .74, .98), near=2, shade=.95, seat="bench", seats=[(-.28, .41, -.08, 0), (.28, .41, -.08, 0)])
def sofa_low(q):
    """One part of a low sofa for a court: seat and back of foam in weatherproof cloth on a dark plinth; several side by side make the long ones of The Ridge."""
    c, d = I["tintfabric"], I["black"]; w, t = 1.196, 1.0
    if q >= 2: return join([box(w - .1, .09, t - .12, 0, d, (0, 0, .01)), box(w, .32, t, 0, c, (0, .09, 0)), box(w, .33, .22, 0, c, (0, .41, .39))])
    b = (.045, .02)[q]; seat = box(w, .32, t, b, c, (0, .09, 0)); back = box(w, .36, .22, b, c, (0, .395, .385)).rx(-5).move(0, .034, .0); m = [box(w - .1, .10, t - .12, 0, d, (0, 0, .01)), seat, back]
    if q == 0:  # piping along the seams of seat and back
        e = I["tintdark"]; m += [tube([(-w / 2 + .03, .404, -t / 2 + .012), (w / 2 - .03, .404, -t / 2 + .012)], .0045, 5, e, cap=False), tube([(-w / 2 + .03, .098, -t / 2 + .012), (w / 2 - .03, .098, -t / 2 + .012)], .0045, 5, e, cap=False), box(.004, .30, .004, 0, e, (0, .10, -t / 2 - .001))]
    return join(m)


@prop("table_low", (7, 22, 60, 120), box=(.8, .40, .8), near=2, shade=.9)
def table_low(q):
    """Low white table beside those sofas: a rounded top on a broad foot."""
    k = I["white"]; return join([L([(.36, .362), (.395, .366), (.402, .376), (.402, .388), (.395, .398), (.38, .402), (0, .402)], q, 30, k, cap=False), lathe([(0, .362), (.36, .362)], (28, 14, 8, 6)[q], k, cap=False), L([(.23, 0), (.23, .012), (.215, .022), (.10, .05), (.062, .10), (.055, .20), (.07, .32), (.12, .362)], q, 22, k, cap=False)])


if __name__ == "__main__":
    for n, d in REG.items(): c = [len(shade(d["fn"](q))) * 2 for q in range(len(d["lods"]))]; print(f"{n:14s} triangles {c}")
