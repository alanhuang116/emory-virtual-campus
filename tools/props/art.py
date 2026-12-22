"""Outdoor works of art that are not figures. Simplified own models after the general idea of each work (materials, main dimensions from photographs and lidar), made as
markers for the real thing, never as copies; the artists are named in docs/credits/props.md and data/content/art.json. Front toward -Z."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from materials import ID as I
import sculpt as C
from solid import smin, smax, step
from statues import _Bones
REG = {}


def prop(name, lods, **kw):
    def deco(f): REG[name] = dict(fn=f, lods=lods, **kw); return f
    return deco


class Cast(dict):
    """Bodies made from a signed field, reduced once for all levels of detail."""
    def __init__(s, f, lo, hi, res, targets, mat, wrap=None): s.a = (f, lo, hi, res, targets, I[mat]); s.w = wrap
    def __missing__(s, k): [s.__setitem__(i, g) for i, g in enumerate(C.levels(*s.a, wrap=s.w))]; return s[k]


def noise(x, y, z, k=1., s=0.):
    """Uneven split stone: a few crossing waves."""
    return (np.sin(x * 9 * k + 2.1 * np.sin(y * 7 * k + s) + s) * np.sin(z * 8 * k + 1.7 * np.sin(x * 6 * k)) + .6 * np.sin(y * 13 * k + 2 * np.sin(z * 11 * k + s)) + .35 * np.sin(x * 23 * k + y * 19 * k + 2 * np.sin(z * 21 * k + s)) + .25 * np.sin(y * 41 * k - x * 33 * k + z * 37 * k))


# ---- Stone Grove: chairs of split granite ------------------------------------------------------------------------------------------------------------------------------------
def _grove(x, y, z):
    back = C.rbox(x, y, z, (0, .84, .20), (.285, .90, .185), .012) - .0115 * noise(x, y, z, 1., 1); beam = C.rbox(x, y, z, (.01, .355, -.53), (.255, .155, .56), .012) - .010 * noise(x, y, z, 1.1, 2); foot = C.rbox(x, y, z, (-.01, .06, -.84), (.245, .16, .21), .012) - .009 * noise(x, y, z, 1.2, 3); d = np.minimum(np.minimum(back, beam), foot)
    for i in range(10): d = np.maximum(d, -C.rbox(x, y, z, (.285, .62 + .115 * i, .02), (.034, .011, .055), .006))                                # half drill holes along one edge
    return d
GROVE_CHAIR = Cast(_grove, (-.36, -.03, -1.16), (.36, 1.80, .44), .022, ((820, .004), (260, .012), (70, .04), (24, .1)), "granite")
GROVE_BLOCK = Cast(lambda x, y, z: C.rbox(x, y, z, (0, .20, 0), (.31, .25, .25), .015) - .013 * noise(x, y, z, 1., 5), (-.38, -.02, -.32), (.38, .50, .32), .020, ((300, .004), (110, .012), (36, .04), (12, .1)), "granite")
def hewn(m): m = m.copy(); m.N = None; m.S = np.full(len(m.P), 34.); return m                    # split faces keep their edges
@prop("art_grove", (18, 55, 140, 300), near=2, proxy=1, solid=[(0, 0, .20, .60, 1.74, .40), (0, 0, -.53, .54, .52, 1.1)], shade=1.3, seat="stone", seats=[(0, .52, -.30, 0)])
def art_grove(q): return hewn(GROVE_CHAIR[q])
@prop("art_groveblock", (16, 50, 120, 260), near=2, box=(.64, .46, .52), shade=.9, seat="stone", seats=[(0, .46, 0, 0)])
def art_groveblock(q): return hewn(GROVE_BLOCK[q])


# ---- Tower One: four modules high in each step, 3, 2 and 1 modules wide (the steps show in the 2018 lidar at 1.36 and 2.6 m) ----------------------------------------------
@prop("art_tower", (22, 70, 170, 460), near=2, proxy=1, solid=[(0, 0, 0, .97, 1.29, .97), (0, 1.29, 0, .65, 1.29, .65), (0, 2.58, 0, .33, 1.29, .33)], shade=1.4)
def art_tower(q):
    k = I["caststone"]; u = .323; m = []; y = 0.
    for n in (3, 2, 1):
        w = n * u; h = 4 * u
        if q: m.append(box(w, h, w, 0, k, (0, y, 0), foot=y == 0)); y += h; continue
        g = .0045; b = .006                                                           # blocks with open joints: panels a little in front of a darker core
        m.append(box(w - .024, h - .002, w - .024, 0, I["concrete"], (0, y, 0), foot=True)); face = []
        for i in range(n):
            for j in range(4):
                x0, x1, y0, y1 = -w / 2 + i * u + g * .5, -w / 2 + (i + 1) * u - g * .5, y + j * u + g * .5, y + (j + 1) * u - g * .5; z = -w / 2; O = [(x1, y0), (x0, y0), (x0, y1), (x1, y1)]; N = [(x1 - b, y0 + b), (x0 + b, y0 + b), (x0 + b, y1 - b), (x1 - b, y1 - b)]
                P = [[(a, c, z) for a, c in N]] + [[(*O[e], z + b), (*O[(e + 1) % 4], z + b), (*N[(e + 1) % 4], z), (*N[e], z)] for e in range(4)]; face.append(Mesh(P, [[(p[0] + j * .37, p[1] + i * .61) for p in f] for f in P], k, 0, 20.))
        m.append(around(join(face), 4)); t = box(w - .010, .010, w - .010, .004, k, (0, y + h - .010, 0)); m.append(t); y += h
    return join(m)


# ---- Emory Bench: Georgia marble, a straight beam with two globes, then a long slab that swings up --------------------------------------------------------------------------
@prop("art_benchmarble", (16, 50, 120, 300), near=2, solid=[(-1.55, 0, 0, 2.9, .62, .60), (.85, 0, 0, 1.9, .55, .55), (2.35, .2, 0, 1.2, .72, .55)], shade=2.4, seat="stone", seats=[(-1.9, .62, -.05, 0), (-1.0, .62, -.05, 0), (.7, .545, 0, 0), (1.5, .60, 0, 0), (2.4, .78, 0, 0)])
def art_benchmarble(q):
    k = I["marble"]; b = .014 if q == 0 else 0; n = (22, 12, 6, 3)[q]; m = [prism([(-3.02, .62), (-2.88, .32), (-.28, .32), (-.14, .62)], .60, k, b)]
    m += [prism([(x - w, 0), (x + w, 0), (x + w * .90, h), (x - w * .90, h)], d, k, b) for x, w, h, d in ((-2.42, .46, .32, .56), (-.62, .27, .32, .56), (-.02, .25, .42, .52), (1.95, .30, .47, .52))]
    x = np.linspace(-.16, 3.05, n + 1); top = .545 + .020 * np.clip(x, 0, 9) + .043 * np.clip(x - .4, 0, 9) ** 2.05; th = .115 - .010 * np.clip(x, 0, 3); m.append(prism(np.r_[np.c_[x, top - th], np.c_[x, top][::-1]], .56, k, b)); a = np.radians(np.linspace(-90, 90, (13, 8, 5, 4)[q]))
    return join(m + [lathe(np.c_[r * np.cos(a), r * np.sin(a)], (24, 14, 8, 5)[q], k, S=70.).move(x, y + r - .012, z) for x, y, z, r in ((-2.62, .62, .04, .235), (-.10, .62, .10, .185))])


# ---- Rittenberry's bench: weathering steel, posts, a back with cut-out figures (our own picture) -------------------------------------------------------------------------------
def cutout(poly, t, mat, wall=True):
    """Plate from a shapely polygon with holes, front at -t/2."""
    import mapbox_earcut as ec
    o = []; f = []
    for g in (poly.geoms if hasattr(poly, "geoms") else [poly]):
        if g.area < 1e-5: continue
        rings = [np.array(r.coords)[:-1] for r in [g.exterior, *g.interiors]]; v = np.concatenate(rings); tri = ec.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
        for a, bb, c in merge_tris(v, tri): h = [a, *bb, c]; w = [h[1], h[0], h[3], h[2]] if h[2] != h[3] else [h[1], h[0], h[2], h[2]]; f.append([(*v[i], t / 2) for i in h]); o.append([v[i] for i in h]); f.append([(*v[i], -t / 2) for i in w]); o.append([v[i] for i in w])
        for r in rings if wall else []:
            ar = (r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1]).sum(); r = r if (ar > 0) == (r is rings[0]) else r[::-1]
            for a, b in zip(r, np.roll(r, -1, 0)): f.append([(*a, -t / 2), (*b, -t / 2), (*b, t / 2), (*a, t / 2)]); o.append([(a[0], 0), (b[0], 0), (b[0], t), (a[0], t)])
    return Mesh(f, o, mat, 0, 25.)


def _scene():
    """Trees, animals, dancers, birds and a line of music."""
    from shapely.geometry import LineString as Ls, Point as Pt, box as bx
    from shapely.ops import unary_union as U
    from shapely import affinity as A
    r = np.random.default_rng(8); ell = lambda x, y, a, b, t=0: A.rotate(A.scale(Pt(x, y).buffer(1, 5), a, b), t); o = [bx(-.65, 0, .65, .80).difference(bx(-.625, .025, .625, .775)), Ls([(x, .045 + .012 * np.sin(x * 11)) for x in np.linspace(-.64, .64, 16)]).buffer(.030, 2)]
    def tree(x, h, w, s):
        t = [Ls([(x, .03), (x + .012, h * .45), (x - .008, h)]).buffer(.021, 2), Ls([(x + .008, h * .55), (x + w * .45, h * 1.08)]).buffer(.012, 2), Ls([(x, h * .62), (x - w * .5, h * 1.1)]).buffer(.012, 2)]; c = U([ell(x + dx * w, h * 1.22 + dy * w, w * a, w * a * .82) for dx, dy, a in ((0, .12, .62), (-.55, -.02, .48), (.55, 0, .50), (-.25, .38, .42), (.30, .40, .42))])
        return U(t + [c.difference(U([ell(x + a, h * 1.22 + b, .010 + .008 * k, .007 + .007 * k, d) for a, b, k, d in zip(r.normal(0, w * .42, 26), r.normal(.03, w * .30, 26), r.random(26), r.random(26) * 180)]))])
    def beast(x, y, s, f=1, neck=.55): L = lambda *p, w=.010: Ls([(x + f * a * s, y + b * s) for a, b in p]).buffer(w, 2); return U([ell(x, y + .115 * s, .098 * s, .046 * s), *[L((a, .10), (a + d, .05), (a + e, -.045)) for a, d, e in ((-.075, -.012, .0), (-.045, .012, .008), (.055, .008, .02), (.080, .014, -.005))], L((.075, .135), (.115, .135 + .10 * neck * 2), w=.018 * s + .004), ell(x + f * .143 * s, y + (.142 + .20 * neck) * s, .036 * s, .017 * s, -28 * f), L((-.092, .14), (-.135, .09), w=.007)])
    def dancer(x, y, s, f=1): L = lambda *p, w=.011: Ls([(x + f * a * s, y + b * s) for a, b in p]).buffer(w, 2); return U([L((0, .16), (.012, .25), (-.004, .315), w=.021), Pt(x + f * .010 * s, y + .372 * s).buffer(.026 * s, 4), L((0, .30), (.075, .335), (.130, .42)), L((0, .30), (-.070, .27), (-.105, .345)), L((0, .165), (.055, .09), (.020, .0), (.052, -.012)), L((0, .165), (-.060, .115), (-.125, .13), (-.140, .10))])
    o += [tree(-.27, .33, .17, 1), tree(.045, .36, .19, 2), beast(-.47, .115, 1.05, 1, .30), beast(-.115, .100, .85, -1, .75), dancer(.33, .060, .98, 1), dancer(.525, .065, .92, -1)]; wave = lambda x, k: .672 + .017 * k + .020 * np.sin(x * 7 + .6)
    o += [Ls([(x, wave(x, k)) for x in np.linspace(-.63, .63, 22)]).buffer(.0036, 1) for k in range(4)]
    for i, x in enumerate((-.50, -.36, -.20, .02, .17, .36, .52)): y = wave(x, i % 3 + .4); o += [ell(x, y, .017, .012, 25), Ls([(x + .014, y), (x + .014, y + .062)]).buffer(.0038, 1), Ls([(x + .014, y + .060), (x + .036, y + .036)]).buffer(.0042, 1)]
    for s in (-1, 1): o += [Ls([(s * (.60 + .016 * np.sin(y * 21)), y) for y in np.linspace(.03, .77, 14)]).buffer(.0055, 1)] + [ell(s * (.60 + .016 * np.sin(y * 21) + (.018 if j % 2 else -.020)), y, .021, .009, s * (40 if j % 2 else -40)) for j, y in enumerate(np.arange(.10, .66, .058))]
    for x, y in ((.40, .575), (.27, .535), (.50, .555)): o.append(Ls([(x - .040, y + .022), (x, y), (x + .042, y + .026)]).buffer(.0065, 1)); o.append(Ls([(x, y), (x + .02, y - .05), (x + .015, .49)]).buffer(.003, 1))
    return U(o)
_SCENE = {}
def scene(q):
    if q not in _SCENE:
        s = _SCENE.setdefault("s", _scene()); from shapely.geometry import Polygon, MultiPolygon
        g = s.simplify((.0030, .010, .03, .06)[q]); g = g.buffer((0, .003, .012, .05)[q], join_style=2).simplify((.001, .006, .03, .08)[q]) if q else g; a = (.00006, .0006, .004, .02)[q]; g = g.geoms if hasattr(g, "geoms") else [g]; _SCENE[q] = MultiPolygon([Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area > a]) for p in g if p.area > a])
    return _SCENE[q]
@prop("art_benchsteel", (10, 30, 80, 200), near=2, solid=[(0, 0, -.02, 1.56, .47, .62), (0, .47, .27, 1.62, 1.18, .08)], shade=1.4, seat="bench", seats=[(-.40, .46, -.05, 0), (.40, .46, -.05, 0)])
def art_benchsteel(q):
    k = I["corten"]; b = .005 if q == 0 else 0; bar = lambda w, h, d, at: box(w, h, d, b, k, at); m = [bar(.085, 1.66, .085, (s * .775, 0, .27)) for s in (-1, 1)] + [bar(.085, .70, .085, (s * .775, 0, -.30)) for s in (-1, 1)]
    m += [box(.105, .012, .68, .003 if q == 0 else 0, k, (s * .775, .70, -.02)) for s in (-1, 1)] + [bar(1.47, .05, .05, (0, .41, z)) for z in (-.30, .27)] + [bar(.05, .05, .52, (s * .72, .41, -.015)) for s in (-1, 1)] + [bar(1.47, .05, .045, (0, y, .27)) for y in (.62, 1.50)]
    if q < 2: m += [bar(.03, .83, .03, (s * .655, .67, .27)) for s in (-1, 1)]
    seat = box(1.42, .008, .50, 0, I["perfcorten"], (0, .452, -.015)); return join(m + [seat, cutout(scene(q), .006, k, wall=q == 0).move(0, .685, .27) if q < 3 else box(1.30, .80, .01, 0, k, (0, .68, .27))])


# ---- Construction #200: a ribbon of polished steel on a tapering pillar of black granite ---------------------------------------------------------------------------------------
@prop("art_loop", (18, 55, 140, 360), near=2, proxy=1, solid=[(0, 0, 0, .56, 2.08, .56)], shade=1.2)
def art_loop(q):
    n = (4, 2, 1, 1)[q]; p = np.array([(-.447, .733, -.02), (-.20, .86, .20), (.20, .90, .38), (.73, .79, .46), (1.05, .56, .22), (1.02, .33, -.14), (.72, .19, -.38), (.33, .15, -.46), (-.08, .19, -.36), (-.40, .28, -.16), (-.485, .27, -.03), (-.36, .150, .03), (0, .046, .04), (.27, .125, .02), (.385, .37, 0), (.27, .61, -.02), (-.03, .735, -.04), (-.30, .765, -.05)]); r = np.array([.026, .030, .032, .032, .032, .031, .030, .029, .028, .027, .028, .040, .052, .056, .054, .046, .036, .028])
    c = spline(np.c_[p, r], n, True) if q < 3 else np.c_[p, r][::3]; c = c[::2] if q == 2 else c; t = tube(c[:, :3], c[:, 3], (10, 7, 4, 3)[q], I["chrome"], closed=True, S=70.); return join([lathe([(.395, 0), (.395, .03), (.318, 2.05), (.306, 2.08), (0, 2.08)] if q < 2 else [(.395, 0), (.306, 2.08), (0, 2.08)], 4, I["granitedark"], ph=np.pi / 4, S=5., cap=False), t.move(0, 2.075, 0)])


# ---- Whisper Chair: blue tubes, an oval seat, a pipe with a funnel at each end to talk through ------------------------------------------------------------------------------------
@prop("art_whisper", (16, 50, 120, 280), near=2, solid=[(0, 0, 0, 1.9, .48, .5), (0, .48, .26, 1.0, .5, .07)], shade=1.6, seat="bench", seats=[(-.48, .475, -.04, 0), (.48, .475, -.04, 0)])
def art_whisper(q):
    b = I["artblue"]; k = (10, 6, 4, 3)[q]; f = (5, 3, 2, 1)[q]; t = np.linspace(0, 2 * np.pi, (40, 22, 12, 8)[q] + 1)[:-1]; e = lambda a, p: np.sign(a) * np.abs(a) ** p; rim = np.c_[.96 * e(np.cos(t), .80), np.full(len(t), .45), .275 * e(np.sin(t), .90)]; m = [tube(rim, .034, k, b, closed=True)]
    g = grid(lambda u, v: ((u * 2 - 1) * .95, .458, (v * 2 - 1) * .262 * max(0, 1 - abs(u * 2 - 1) ** 3.2) ** .45), (18, 10, 6, 3)[q], 1, I["perfblue"], uv=(1.9, .52)); m += [g, g.flipped()] if q < 3 else [g.flipped()]; T = lambda p, r=.034: tube(spline(p, f), r, k, b)
    m.append(T([(-.60, .03, .24), (-.56, .34, .30), (-.36, .74, .33), (0, .93, .34), (.36, .74, .33), (.56, .34, .30), (.60, .03, .24)]))
    for s in (-1, 1): a = np.linspace(0, 2 * np.pi, (26, 14, 8, 6)[q] + 1)[:-1]; m.append(tube(np.c_[s * (.68 + .13 * np.sin(a)), .43 - .40 * np.cos(a), .31 * np.sin(a)], .034, k, b, closed=True))
    m += [T([(-.60, .02, -.40), (-.66, .34, -.26), (-.62, .70, -.20), (-.50, .96, -.14), (-.38, 1.06, -.10)]), T([(.60, .02, -.38), (.68, .34, -.22), (.665, .70, -.14), (.64, .98, -.10)])]; h = lathe([(.034, 0), (.040, .030), (.075, .062), (.118, .080), (.120, .086), (.074, .070), (.030, .040)] if q < 2 else [(.034, 0), (.120, .083)], (18, 12, 6, 4)[q], b, cap=False)
    return join(m + [h.rz(-62).move(-.40, 1.045, -.105), h.move(.638, .97, -.10)] + ([h.flipped().rz(-62).move(-.40, 1.045, -.105), h.flipped().move(.638, .97, -.10)] if q > 1 else []))


# ---- Director's Chair, larger than life, in dark steel and bronze ------------------------------------------------------------------------------------------------------------------
@prop("art_chair", (14, 45, 110, 260), near=2, solid=[(0, 0, 0, .80, .76, .62), (0, .76, .29, .80, .82, .06)], shade=1.3, seat="chair", seats=[(0, .72, -.02, 0)])
def art_chair(q):
    k, c = I["darkbronze"], I["bronze"]; b = .004 if q == 0 else 0; m = []; bar = lambda p0, p1, w, d: _bar(p0, p1, w, d, b, k)
    for z in (-.25, .25): m += [bar((-.35, .02, z), (.35, .73, z + .016), .050, .020), bar((.35, .02, z), (-.35, .73, z - .016), .050, .020)]
    for s in (-1, 1):
        m += [box(.055, .035, .60, b, k, (s * .36, 0, 0)), box(.055, .035, .60, b, k, (s * .36, .725, 0)), box(.075, .026, .62, .006 if q == 0 else 0, k, (s * .37, 1.035, -.02)), box(.038, .29, .030, b, k, (s * .37, .75, -.24)), box(.038, .86, .030, b, k, (s * .37, .75, .27))]
    if q == 0: m += [lathe([(.016, 0), (.016, .010), (0, .012)], 10, k).rx(-90).move(0, .375, z - .02) for z in (-.25, .25)] + [box(.024, .024, .5, .003, k, (0, .363, 0))]
    n = (10, 5, 2, 1)[q]; seat = grid(lambda u, v: ((u - .5) * .74, .755 - .055 * np.sin(np.pi * u) ** .8 + .006 * np.sin(v * 9 + u * 4), -.27 + .52 * v), n, (3, 1, 1, 1)[q], c, uv=(.7, .5)); bk = grid(lambda u, v: ((u - .5) * .79, 1.27 + .30 * v, .262 + .020 * np.sin(np.pi * u)), n, 1, c, uv=(.7, .3)); return join(m + [seat, seat.flipped().move(0, -.008, 0), bk.flipped(), bk.move(0, 0, .030)] + ([box(.79, .004, .030, 0, c, (0, 1.568, .275)), box(.05, .30, .036, .004, c, (.37, 1.27, .275)), box(.05, .30, .036, .004, c, (-.37, 1.27, .275))] if q == 0 else []))


def _bar(a, b, w, d, bev, mat):
    """Flat bar from a to b, w wide in the plane of the bar and Y, d thick along Z."""
    a, b = np.asarray(a, float), np.asarray(b, float); v = b - a; l = np.linalg.norm(v); v /= l; m = box(w, l, d, bev, mat); u = np.cross(v, [0, 0, 1.]); u /= np.linalg.norm(u); w_ = np.cross(u, v); r = m.copy(); r.P = m.P @ np.stack([u, v, w_]) + a; return r


# ---- Gravity Monument: a tablet of pink marble ---------------------------------------------------------------------------------------------------------------------------------------
@prop("art_gravity", (16, 50, 120, 260), near=2, box=(1.0, 1.02, .36), shade=1.2)
def art_gravity(q):
    k = I["pinkmarble"]; b = .012 if q == 0 else 0; m = [box(1.10, .16, .46, b, k, foot=True), prism([(-.43, 0), (.43, 0), (.43, .80), (.36, .87), (-.36, .87), (-.43, .80)], .20, k, b).move(0, .16, 0)]
    if q < 2: import furniture as F; m.append(panel(.70, .62, I["signpink"], (0, .27, -.1005), F.R["lines"]))
    return join(m)


# ---- Resting Figure: two dark plates that lean into each other on low round stones --------------------------------------------------------------------------------------------------
def _leaf(p, n):
    from shapely.geometry import Polygon
    return Polygon(spline(np.c_[np.array(p, float), np.zeros(len(p))], n, True)[:, :2]).buffer(0)
@prop("art_resting", (20, 60, 150, 420), near=2, proxy=1, solid=[(.12, 0, 0, .5, 3.3, .10), (.62, 0, .62, 1.3, 2.2, .1)], shade=2.4)
def art_resting(q):
    k = I["darkbronze"]; n = (5, 3, 2, 1)[q]; A = _leaf([(-.02, 3.62), (-.34, 3.34), (-.66, 2.84), (-.84, 2.24), (-.80, 1.66), (-.56, 1.18), (-.22, .90), (.00, .72), (.06, .36), (.08, .10), (.24, .10), (.27, .50), (.27, 1.20), (.22, 1.95), (.14, 2.70), (.08, 3.25)], n)
    B_ = _leaf([(.0, 3.00), (.26, 2.92), (.60, 2.62), (.90, 2.18), (1.04, 1.74), (1.10, 1.38), (1.32, 1.02), (1.64, .72), (1.82, .38), (1.84, .10), (1.58, .10), (1.42, .30), (1.02, .50), (.52, .66), (.0, .74)], n)
    if q < 2: s = _leaf([(-.10, 2.62), (-.16, 2.36), (-.16, 2.02), (-.10, 1.80), (-.05, 2.02), (-.045, 2.36)], 2); A = A.difference(s)
    m = [cutout(A, .032, k, wall=q < 2), cutout(B_, .032, k, wall=q < 2).ry(-52).move(.17, 0, .0)]; st = [(.30, 0), (.30, .085), (.285, .10), (0, .10)]; r = lathe(st if q < 2 else [(.30, 0), (.30, .10), (0, .10)], (28, 14, 8, 5)[q], I["caststone"], cap=False); c, s = np.cos(np.radians(-52)), np.sin(np.radians(-52)); return join(m + [r.move(.16, 0, 0), r.move(.17 + 1.70 * c, 0, -1.70 * s)])
@prop("mulchbed", (30, 80, 160, 260), near=2, shade=2.6)
def mulchbed(q):
    """Planting bed of pine bark with a black steel edge, 5 x 3.6 m; it reaches below the lawn so that a slope does not lift it."""
    n = (10, 5, 2, 1)[q]; top = grid(lambda u, v: ((u - .5) * 4.96, .035 + (.022 * np.sin(u * 17 + 2 * np.sin(v * 9)) * np.sin(v * 13 + u * 5) if q < 2 else 0), (.5 - v) * 3.56), n, max(1, n * 7 // 10), I["mulch"], uv=(5., 3.6)); return join([top] + [box(w, .32, d, 0, I["black"], (x, -.24, z)) for x, z, w, d in ((-2.49, 0, .012, 3.6), (2.49, 0, .012, 3.6), (0, -1.79, 5., .012), (0, 1.79, 5., .012))])


# ---- a bronze chair that has grown: back of small trees, legs that end in claws -----------------------------------------------------------------------------------------------------
def _twigs(q):
    r = np.random.default_rng(12); o = []; top = (5, 4, 3, 2)[q]
    def grow(p, d, l, w, g):
        e = p + d * l; mid = (p + e) / 2 + r.normal(0, l * .07, 3) * [1, 1, .5]; o.append(tube([p, mid, e], [w, w * .86, w * .74], (5, 4, 3, 3)[q] if g < 2 else 3, I["bronzedark"], cap=g == top - 1))
        if g + 1 >= top: return
        for i in range(2 if g else 3): a = (i - (.5 if g else 1)) * r.uniform(.75, 1.15); s, c = np.sin(a), np.cos(a); n = np.array([d[0] * c + d[1] * s, d[1] * c - d[0] * s, d[2] + r.normal(0, .16)]); n = n + [0, .12, 0]; n /= np.linalg.norm(n); grow(e, n, l * r.uniform(.68, .84), w * .70, g + 1)
    for x, l in ((-.135, .20), (.02, .24), (.15, .19)): grow(np.array([x, .47, .17]), np.array([x * .5, 1., .06]) / np.linalg.norm([x * .5, 1., .06]), l, .024, 0)
    return o
@prop("art_treechair", (10, 28, 70, 180), near=2, box=(.46, 1.3, .46), shade=.9, seat="chair", seats=[(0, .47, -.03, 0)])
def art_treechair(q):
    k = I["bronzedark"]; r = np.random.default_rng(4); n = (7, 5, 3, 3)[q]; m = _twigs(q)
    for x, z in ((-.18, -.17), (.18, -.17), (-.17, .17), (.17, .17)):
        p = np.array([(x * .92, .46, z * .92), (x * 1.02, .36, z * 1.04), (x * .94, .24, z * .98), (x * 1.06, .12, z * 1.08), (x * 1.08, .035, z * 1.12)]); p[1:4] += r.normal(0, .006, (3, 3)); m.append(tube(spline(p, (3, 2, 1, 1)[q]) if q < 2 else p[[0, 2, 4]], .023, n, k))
        if q < 2: m += [tube([(x * 1.08, .040, z * 1.12), (x * 1.08 + .038 * np.sin(a), .032, z * 1.12 - .038 * np.cos(a)), (x * 1.08 + .070 * np.sin(a), .004, z * 1.12 - .070 * np.cos(a))], [.017, .013, .004], (5, 3)[q], k) for a in np.radians((-48, 0, 48, 180))]
    s = grid(lambda u, v: ((u - .5) * (.42 + .05 * np.sin(v * 7)), .470 + .012 * np.sin(u * 13 + v * 5) - .016 * np.sin(np.pi * u) * np.sin(np.pi * v), .22 - .44 * v + .010 * np.sin(u * 15)), (6, 3, 1, 1)[q], (6, 3, 1, 1)[q], k, uv=(.4, .4)); rim = [((a - .5) * (.42 + .05 * np.sin(b * 7)), .458, .22 - .44 * b) for a, b in ((0, 0), (.5, 0), (1, 0), (1, .5), (1, 1), (.5, 1), (0, 1), (0, .5))]; return join(m + [s, s.flipped().move(0, -.024, 0), tube(rim, .018, (6, 4, 3, 3)[q], k, closed=True)])


# ---- Source Route: weathered planks on steel, laid down the slope (one length of 1.5 m along X; place.py gives each the slope between its joints) ----------------------------------------
@prop("art_route", (18, 50, 110, 240), near=2, slope=1, box=(1.5, .12, .40), shade=(1.5, .5))
def art_route(q):
    w, s = I["teak"], I["corten"]; b = .004 if q == 0 else 0; m = [box(1.494, .042, .17, b, w, (0, .078, z), grain=0) for z in (-.088, .088)] if q < 2 else [box(1.5, .042, .35, 0, w, (0, .078, 0), grain=0)]; m += [box(1.5, .10, .012, 0, s, (0, .015, z)) for z in (-.182, .182)]
    if q == 0: m += [lathe([(.009, 0), (.009, .004), (0, .006)], 6, s, cap=False).move(x, .120, z) for z in (-.13, -.045, .045, .13) for x in (-.68, 0, .68)] + [box(.05, .05, .35, .003, s, (x, .02, 0)) for x in (-.68, .68)]
    return join(m)
