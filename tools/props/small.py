"""Small things that make a place look used: covers, vents, cabinets, repair stands, boards, leaf piles, things left on benches. Same rules as furniture.py."""
import functools, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from materials import ID as I
from furniture import L, B, T, thin, slat, R, INST, _post
import sculpt as C
REG = {}


def prop(name, lods, **kw):
    def deco(f): REG[name] = dict(fn=f, lods=lods, **kw); return f
    return deco


def wavy(r, n, y0, y1, seed, mat, amp=.16, inner=0.):
    """Flat irregular patch with a sunken rim: soil, bark or leaves that lie on the lawn."""
    g = np.random.default_rng(seed); a = np.arange(n) / n * 2 * np.pi; w = 1 + amp * (np.sin(a * 2 + g.random() * 6) * .5 + np.sin(a * 3 + g.random() * 6) * .5 + np.sin(a * 5 + g.random() * 6) * .35); P = lambda k, y: np.c_[np.cos(a) * r * w * k, np.full(n, y), -np.sin(a) * r * w * k]
    A, M_, Z = P(inner, y1) if inner else np.tile([0., y1, 0.], (n, 1)), P(.72, y1 * .75 + y0 * .25), P(1., y0); q = []
    for i in range(n):
        j = (i + 1) % n; q += [[Z[i], Z[j], M_[j], M_[i]], [M_[i], M_[j], A[j], A[i]]] if inner else [[Z[i], Z[j], M_[j], M_[i]], [M_[i], M_[j], A[i], A[i]]]
    q = np.array(q); return Mesh(q, q[:, :, [0, 2]], mat, 0, 60.)


@prop("footing", (9, 28, 60), slope=1)
def footing(q): return wavy(.5, (16, 10, 6)[q], -.03, .022, 3, I["soil"])
@prop("mulchring", (12, 34, 80), slope=1)
def mulchring(q): return wavy(.5, (18, 12, 7)[q], -.03, .035, 5, I["mulch"])


@prop("manhole", (7, 22, 50))
def manhole(q):
    k = I["castiron"]; n = (28, 14, 8)[q]; m = [lathe([(.345, -.01), (.345, .007), (.312, .008), (.310, .002), (.300, .002), (.299, .006), (0, .006)] if q == 0 else [(.345, -.01), (.345, .007), (0, .007)], n, k, cap=False)]
    if q == 0:
        for i in range(-4, 5):
            for j in range(-4, 5):
                x, z = i * .062, j * .062
                if np.hypot(x, z) < .272 and (i + j) % 1 == 0: m.append(box(.046, .005, .016, 0, k, (0, .006, 0), foot=True).ry(0 if (i + j) % 2 else 90).move(x, 0, z))
        m += [lathe([(.016, .0065), (0, .0065)], 6, I["under"], cap=False).move(x, .0002, 0) for x in (-.245, .245)]
    return join(m)


@prop("handhole", (6, 20, 42), slope=1)
def handhole(q):
    k = I["polyconcrete"]; m = [box(.52, .05, .35, .006 if q == 0 else 0, k, (0, -.032, 0), foot=True)]
    if q < 2: m += [box(.45, .006, .28, .002 if q == 0 else 0, k, (0, .016, 0), foot=True)] + ([box(.455, .001, .285, 0, I["under"], (0, .0175, 0), foot=True)] if q == 0 else [])
    if q == 0: e = R["electric"]; m += [quad((.09, .0232, .03), (-.09, .0232, .03), (-.09, .0232, -.03), (.09, .0232, -.03), I["signblack"], ((e[2], e[3]), (e[0], e[3]), (e[0], e[1]), (e[2], e[1])))] + [lathe([(.014, .0225), (.009, .0225), (.009, .019), (0, .019)], 8, I["zinc"], cap=False).move(x, 0, z) for x, z in ((-.19, .10), (.19, -.10))]
    return join(m)


@prop("vent", (8, 26, 60, 120), post=(.28, .8), near=2, shade=.8)
def vent(q):
    """Mushroom ventilator of the steam tunnels."""
    z = I["aluminium"]; m = [L([(.26, 0), (.26, .06), (.20, .07), (.19, .09), (.19, .46)], q, 20, I["concrete"] if False else z, cap=False), L([(.19, .46), (.33, .45), (.36, .47), (.355, .52), (.30, .60), (.19, .66), (.08, .685), (0, .69)], q, 24, z, cap=False)]
    if q == 0: m += [around(box(.012, .07, .012, 0, I["steel"], (0, .39, -.24)), 8), tube([(.24 * np.cos(a), .42, .24 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 21)[:-1]], .006, 5, I["steel"], closed=True), around(L([(.012, 0), (.012, .008), (0, .012)], 0, 6, I["zinc"]).move(0, .06, .235), 6), L([(.33, .44), (.352, .452)], 0, 24, z, cap=False).flipped()]
    return join(m)


@prop("utilbox", (9, 28, 70, 150), near=2, shade=.95, box=(.72, 1.15, .42))
def utilbox(q):
    """Service cabinet on a concrete pad: two doors, handle, rain lip, a meter and its conduits."""
    g = I["foliagegreen"]; b = .012 if q == 0 else 0; m = [box(.86, .07, .56, .01 if q == 0 else 0, I["concrete"], (0, -.01, 0), foot=True), box(.70, 1.02, .38, b, g, (0, .06, 0)), box(.76, .035, .46, .01 if q == 0 else 0, g, (0, 1.08, -.01)), box(.62, .03, .30, 0, g, (0, 1.11, 0))]
    if q < 2: m += [box(.325, .92, .012, .003 if q == 0 else 0, g, (s * .166, .11, -.194)) for s in (-1, 1)] + [box(.022, .15, .022, .004 if q == 0 else 0, I["zinc"], (.028, .58, -.208)), panel(.11, .11, I["signyellow"], (-.17, .80, -.2015), R["hazard"])]
    if q == 0: m += [box(.018, .05, .012, .002, g, (s * .335, y, -.196)) for s in (-1, 1) for y in (.22, .55, .90)] + [L([(.018, 0), (.018, .014), (.012, .018), (0, .018)], 0, 10, I["steel"]).rx(-90).move(.028, .50, -.199)] + [box(.20, .010, .004, 0, I["under"], (.17, .84 + i * .028, -.2015)) for i in range(4)]
    if q < 3: m += [L([(.075, 0), (.075, .05), (.085, .055), (.085, .075)], q, 16, I["zinc"]).rx(-90).rz(0).move(0, 0, 0).ry(-90).move(.350, .78, 0), L([(.070, .07), (.066, .13), (.045, .155), (0, .16)], q, 14, I["screen"] if False else I["gloss"], cap=False).rx(-90).ry(-90).move(.350, .78, 0), T([(.395, .0, .05), (.395, .60, .05), (.380, .66, .03)], .021, q, I["zinc"], 8), B(.09, .17, .13, q, I["zinc"], (.392, .62, 0), .008)]
    return join(m)


@prop("repair", (8, 26, 65, 150), near=2, shade=1., solid=[(0, 0, 0, .3, 1.45, .3), (.78, 0, 0, .2, 1.1, .2)])
def repair(q):
    """Repair stand: arms to hang a bicycle by its saddle, tools on steel cables, and a floor pump on its own post."""
    k, b = I["black"], I["bluepaint"]; m = [B(.34, .012, .30, q, k, b=.003, foot=True), box(.17, 1.30, .10, .016 if q == 0 else 0, b, (0, .012, 0), foot=True), B(.19, .03, .12, q, k, (0, 1.31, 0), .008)]
    for s in (-1, 1): m += [T(fillet([(s * .055, 1.26, -.04), (s * .055, 1.40, -.10), (s * .085, 1.44, -.46)], .05, 4), .016, q, I["steel"], 9), T([(s * .075, 1.432, -.30), (s * .085, 1.44, -.47)], .021, q, I["rubber"], 9)]
    if q < 2:
        m += [panel(.155, .038, I["signnavy"], (0, 1.17, -.0512), R["repairtxt"])]; g = np.random.default_rng(4)
        for i, (x, l) in enumerate(((-.060, .19), (-.036, .15), (-.012, .21), (.012, .17), (.036, .20), (.060, .16))):
            y = 1.02 - .05 * (i % 2); m.append(thin(tube(spline([(x, 1.13, -.052), (x + g.normal(0, .004), (1.13 + y) / 2, -.062), (x, y, -.058)], 2), .0014, 3, I["steel"], cap=False), .0014)); m += [tube([(x, y, -.058), (x, y - l * .45, -.059)], .0085, 6 if q == 0 else 4, I["yellow"] if i % 3 == 0 else I["rubber"]), tube([(x, y - l * .45, -.059), (x, y - l, -.058)], .0042, 5 if q == 0 else 3, I["steel"])]
        if q == 0: m += [L([(.010, 0), (.010, .007), (0, .010)], 0, 6, I["zinc"]).move(x, .012, z) for x in (-.135, .135) for z in (-.115, .115)]
    p = [L([(.095, 0), (.095, .012), (.055, .018), (.048, .03), (.048, .88), (.052, .885), (.052, .915), (.02, .925), (0, .925)], q, 16, b, cap=False)]; p += [T([(0, .92, 0), (0, 1.03, 0)], .008, q, I["steel"], 7), T([(-.13, 1.035, 0), (.13, 1.035, 0)], .014, q, I["rubber"], 8)] if q < 3 else []
    if q < 2: p += [T(spline([(0, .16, -.05), (.03, .10, -.13), (.13, .20, -.16), (.12, .58, -.12), (.06, .80, -.06)], 5), .0065, q, I["rubber"], 6), L([(.040, 0), (.040, .022), (.034, .026), (0, .026)], q, 14, k).rx(-90).move(0, .70, -.046), L([(.033, .0265), (0, .0265)], q, 14, I["paper"], cap=False).rx(-90).move(0, .70, -.0465)]
    return join(m + [join(p).move(.78, 0, 0)])


@prop("mailbox", (9, 28, 75, 170), near=2, shade=.95, box=(.55, 1.3, .56))
def mailbox(q):
    """Collection box with a barrel top, pull-down hatch and collection door; plain lettering."""
    b = I["bluepaint"]; n = (14, 8, 5, 3)[q]; w = .51; r = .262; a = np.linspace(0, np.pi, n + 1); prof = [(-r, .14), (r, .14)] + [(r * np.cos(t), .98 + r * np.sin(t)) for t in a]; m = [prism(prof, w, b, .008 if q == 0 else 0).ry(90)]
    m += [B(.045, .16, .045, q, b, (x, 0, z), .004, foot=True) for x in (-.22, .22) for z in (-.225, .225)]
    if q < 2:
        h = np.linspace(np.radians(8), np.radians(62), 7 if q == 0 else 4); hat = [((r + .012) * np.cos(t), .98 + (r + .012) * np.sin(t)) for t in h]; inn = [((r - .004) * np.cos(t), .98 + (r - .004) * np.sin(t)) for t in h[::-1]]; m += [prism(hat + inn, w - .06, b, .003 if q == 0 else 0).ry(90), T(fillet([(-.10, 1.075, -.258), (-.10, 1.080, -.300), (.10, 1.080, -.300), (.10, 1.075, -.258)], .02, 3), .008, q, b, 6)]
        m += [box(.40, .50, .012, .004 if q == 0 else 0, b, (0, .26, -r - .010)), L([(.017, 0), (.017, .010), (0, .012)], q, 10, I["steel"]).rx(-90).move(.15, .56, -r - .021)]
    e = R["mail"]; m += [panel(.30, .1125, I["signblue"], (0, .83 if q > 1 else .845, -r - .0015), e), panel(.17, .115, I["signwhite"], (0, .62, -r - .0235 if q < 2 else -r - .002), R["lines"])] if q < 3 else []
    for s in (-1, 1): m += [panel(.34, .1275, I["signblue"], (0, 0, 0), e).ry(-90 * s).move(s * (w / 2 + .0015), .80, 0)] if q < 3 else []
    return join(m)


@prop("tennislight", (22, 70, 160, 700), near=1, post=(.12, 10), lamp=(0, 10.3, -.35, "stadium"))
def tennislight(q):
    k = I["bronzepaint"]; m = [L([(.20, 0), (.20, .025), (.105, .03), (.10, .30), (.055, 10.35), (0, 10.37)], q, 12, k, cap=False)] if q < 2 else [thin(lathe([(.10, 0), (.055, 10.3)], 4 if q == 2 else 3, k, cap=False), .06)]; m.append(B(1.62, .08, .08, q, k, (0, 10.18, 0), .006))
    for s in (-1, 1): h = [box(.46, .15, .56, .03 if q == 0 else 0, k), quad((-.19, -.002, -.24), (.19, -.002, -.24), (.19, -.002, .24), (-.19, -.002, .24), I["aluminium"])]; m.append(join(h).rx(12).move(s * .62, 10.22, -.34)); m.append(B(.07, .07, .16, q, k, (s * .62, 10.2, -.08), .004) if q < 2 else None)
    return join(m)


@prop("aboard", (7, 22, 60, 130), near=2, shade=.95, box=(.62, 1.05, .6))
def aboard(q):
    """Folding pavement sign; the text of the instance stands on both faces."""
    k = I["black"]; h = 1.02; p = [B(.62, .035, .028, q, k, (0, h - .035, 0), .004), B(.62, .035, .028, q, k, (0, .10, 0), .004), box(.56, h - .16, .010, 0, I["trim"], (0, .13, 0))] + [B(.034, h, .028, q, k, (s * .293, 0, 0), .004) for s in (-1, 1)] + [panel(.545, .8175, I["chalk"], (0, .145, -.0058), (0, 0, 1, 1)).ex(INST)]
    if q == 0: p += [box(.05, .02, .03, .004, I["zinc"], (s * .2, h - .02, .016)) for s in (-1, 1)]
    s = join(p).rx(14.5).move(0, .0, -.268); m = [s, s.ry(180)]
    if q < 2: m += [thin(tube([(x, .42, -.145), (x, .395, 0), (x, .42, .145)], .0022, 3, I["zinc"], cap=False), .002) for x in (-.27, .27)]
    return join(m)


LEAF = ("leafbrown", "leaforange", "leafyellow", "leafred", "leafbrown")
@prop("leafpile", (9, 26, 60, 110), slope=1)
def leafpile(q):
    """Raked leaves, about 1.6 m across and knee-low."""
    g = np.random.default_rng(11); top = lambda x, z: .27 * np.exp(-((x / .52) ** 2 + (z / .46) ** 2)) + .03 * np.sin(x * 9 + 1) * np.cos(z * 8) * np.exp(-(x * x + z * z) * 2); nu, nv = (16, 10, 7, 5)[q], (5, 4, 2, 1)[q]; w = lambda a: 1 + .13 * np.sin(2 * a + 1) + .08 * np.sin(3 * a + 4)
    f = grid(lambda u, v: (lambda a, r: (r * np.cos(-a), top(r * np.cos(-a), r * np.sin(-a)) + (-.03 if v == 0 else 0), r * np.sin(-a)))(u * 2 * np.pi, (1 - v) * .86 * w(u * 2 * np.pi)), nu, nv, I["leafheap"], uv=(5, .9)); m = [shade(f)]
    P, M_ = [], []
    for i in range((460, 150, 36, 0)[q]):
        a = g.random() * 2 * np.pi; r = (.80 * g.random() ** .6 if g.random() < .84 else g.uniform(.8, 1.35)) * w(a); x, z = r * np.cos(a), r * np.sin(a); s = g.uniform(.024, .042) * (1, 1.6, 2.6, 1)[q]; y = max(top(x, z), 0) + .006 + .02 * g.random() * (r < .8); n = np.array([x * .9 + g.normal(0, .45), 1., z * .9 + g.normal(0, .45)]); n /= np.linalg.norm(n); t = np.cross(n, [np.cos(a * 5 + i), .1, np.sin(a * 5 + i)]); t /= np.linalg.norm(t); b = np.cross(n, t); c = np.array([x, y, z]); lift = n * s * g.uniform(0, .5)
        P.append([c - t * s * 1.25, c - b * s * .85 + lift, c + t * s * 1.35, c + b * s * .85 + lift]); M_.append(I[LEAF[int(g.integers(5))]])
    if P: e = shade(Mesh(P, [[(0, 0), (.05, 0), (.05, .05), (0, .05)]] * len(P), M_, 0, 10.)); dn = e.N[..., 1] < 0; e.N[dn] *= -1; h = e.flipped(); h.N = e.N[:, [1, 0, 3, 2]]; m.append(e)
    return join(m)


@functools.lru_cache(1)
def _bag():
    box_ = C.rbox; f = lambda x, y, z: C.smin(C.smin(C.smax(box_(x, y, z, (0, .215, .005 + .02 * 0), (.150 - .000, .213, .085), .055), -(.62 - y * 1.2 - np.abs(x) * .5 - .0), .05) if False else box_(x * (1 + .35 * np.clip(y - .25, 0, 1)), y, z + .10 * np.clip(y - .2, 0, 1) ** 1.3, (0, .215, 0), (.150, .213, .083), .055), box_(x, y, z, (0, .125, -.083), (.112, .092, .038), .028), .012), C.smin(box_(x, y, z, (.150, .10, .0), (.018, .075, .045), .016), box_(x, y, z, (-.150, .10, .0), (.018, .075, .045), .016), .001), .012)
    g = lambda x, y, z: C.smin(f(x, y, z), C.chain(x, y, z, [(-.035, .40, .045), (-.035, .455, .055), (.035, .455, .055), (.035, .40, .045)], .008, .008), .006); s = lambda x, y, z: np.minimum(g(x, y, z), np.minimum(*[C.chain(x, y, z, spline([(e * .055, .40, .075), (e * .075, .33, .108), (e * .092, .20, .118), (e * .105, .08, .098), (e * .11, .045, .07)], 4), .011, .004) for e in (-1, 1)])); return C.levels(s, (-.2, -.02, -.15), (.2, .48, .15), .008, [(1000, .003), (340, .008), (110, .02)], I["tintcloth"], uv=1.)
@prop("bag", (5, 15, 36), near=1)
def bag(q):
    """Backpack leaning on the back of a bench."""
    m = [_bag()[q]]; k = I["zinc"]
    if q == 0: m += [T(spline([(-.105, .20, -.1235), (-.06, .222, -.1255), (.06, .222, -.1255), (.105, .20, -.1235)], 3), .0022, 0, I["trim"], 4, cap=False), T(spline([(-.137, .30, -.075), (-.12, .385, -.075), (0, .418, -.072), (.12, .385, -.075), (.137, .30, -.075)], 4), .0026, 0, I["trim"], 4, cap=False), B(.006, .022, .004, 0, k, (.10, .185, -.128), .001)]
    return join(m)


@prop("cup", (4, 12, 30), near=1)
def cup(q):
    w = I["paper"]; n = (22, 11, 6)[q]; m = [L([(.028, 0), (.0395, .108), (.0415, .109), (.0415, .112), (.0395, .113)], q, 22, w, cap=False), lathe([(.0412, .108), (.0420, .111), (.0415, .116), (.0375, .118), (.0360, .124), (.0335, .125), (.0325, .1215), (0, .1215)] if q == 0 else [(.0412, .108), (.036, .123), (0, .123)], n, I["liner"], cap=False)]
    if q < 2: m.append(lathe([(.0322, .032), (.0324, .032), (.0375, .080), (.0373, .080)], n, I["cardboard"], cap=False))
    return join(m)


@prop("books", (5, 15, 36), near=1)
def books(q):
    """Three textbooks left behind, the top one a paperback."""
    m = []; y = 0.
    for w, d, h, c, a in ((.200, .260, .034, "bookblue", 4), (.185, .245, .026, "bookred", -9), (.150, .215, .017, "bookgreen", 13)):
        k = I[c]; t = .0025 if h > .02 else .0008; b = [box(w, t, d, .0008 if q == 0 else 0, k, (0, y, 0)), box(w, t, d, .0008 if q == 0 else 0, k, (0, y + h - t, 0)), box(.004, h - t, d, 0, k, (-w / 2 + .002, y + t / 2, 0)), box(w - .009, h - 2 * t, d - .010, 0, I["paper"], (-.0015, y + t, 0))] if q < 2 else [box(w, h, d, 0, k, (0, y, 0))]; m.append(join(b).ry(a)); y += h
    return join(m)


if __name__ == "__main__":
    for n, d in REG.items(): c = [len(shade(d["fn"](q))) * 2 for q in range(len(d["lods"]))]; print(f"{n:12s} triangles {c}")
