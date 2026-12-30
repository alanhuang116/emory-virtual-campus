"""Parts of the WaterHub (centre_waterhub.py): a house one looks into, and the plants that stand in it.

* `Glasshouse`: a Building whose panes let the light through when the ambient occlusion is baked. The kit counts every triangle as a wall; behind glass that would leave the plants black.
* `Green`: collects leaves and stems and writes them in one go in `leaf_green`. Every leaf says how bright it is (0 dark and bluish ... 1 pale and yellowish): the shader takes the tone
  of a leaf from its seed with a hash, so the seeds are sorted here by the tone they will give.
* The species of the photographs: banana, taro (elephant ear), canna and ginger, umbrella papyrus, split-leaf philodendron, angel's trumpet, horsetail, fan palm, floating leaves.

Shapes and sizes after the photographs of 2015 to 2023 (docs/buildings/centre-waterhub.md); the places of the single plants are free, those of the kinds are not."""
import numpy as np
from kit import *
from kit import bake
from kit.mesh import unit

GLOWING = 40   # seed that marks what is lit from behind: such points are baked fully open
LEAF = "leaf_bright" if "leaf_bright" in MAT else "leaf_green"; TAU = 2 * np.pi


def skyward(N, most=42.0):
    """A leaf lets about as much light through as it throws back, the material knows only the second half: the normals of both its faces are turned towards the sky, but by no more than 42 degrees
    (beyond 60 the shader takes a normal for a mistake and falls back on the triangle)."""
    h = N[:, :2] + 1e-4; h = h / np.maximum(np.linalg.norm(h, axis=1), 1e-9)[:, None]; t = np.arccos(np.clip(N[:, 2], -1, 1)); t = t - np.minimum(np.radians(most), .6 * t); return np.c_[h * np.sin(t)[:, None], np.cos(t)]


class Glasshouse(Building):
    """Light bake of a house one looks into: panes are left out, cloth and leaves count in part. The visibility of the sky over the campus knows nothing of this house (it is not in the map),
    so points indoors look farther for what covers them than the 5 m of the kit."""
    through = {"glass_clear": .0, "cloth_white": .45, "paint_lime": .42, LEAF: .42}; reach = 13.0; indoors = staticmethod(lambda P: np.zeros(len(P), bool)); deep = None

    def save(self, *a, **k):
        plain, rays = bake.ambient, bake.Rays; part = {MAT[m]: w for m, w in self.through.items()}; reach, indoors, deep = self.reach, self.indoors, self.deep

        class Far(rays):
            def ao(self, P, N, rays=64):
                out = super().ao(P, N, rays); i = indoors(P)
                if i.any(): out[i] = super().ao(P[i], N[i], rays, reach)
                return out

        def ambient(P, N, E, I, ground=None, **kw):
            m = E[I[:, 0], 0]; clear = m == MAT["glass_clear"]; J = I[~clear]; w = np.ones(len(J))
            for i, v in part.items(): w[m[~clear] == i] = v
            bake.Rays = lambda tris, weight=None: Far(tris, np.r_[w, np.ones(len(tris) - len(w))] * (1 if weight is None else weight))
            try: out = plain(P, N, E, J, ground, **kw)
            finally: bake.Rays = rays
            out[np.unique(I[clear])] = 255; i = np.unique(I[m == MAT["cloth_white"]]); out[i] = np.maximum(out[i], 215); out[E[:, 2] == GLOWING] = 255
            if deep is not None: i = np.unique(I[m == MAT["asphalt"]]); out[i] = np.clip(out[i] * deep(P[i]), 0, 255).astype(out.dtype)
            return out   # shade cloth, film on the glass: the light in them comes from behind

        bake.ambient = ambient
        try: return super().save(*a, **k)
        finally: bake.ambient = plain


# ---------------------------------------------------------------------------------------------- tones
def _tones():
    """Seeds 0 to 255 from the darkest to the palest leaf: emHash12 of globals.ts and the tone of the grid "leaf" in table.ts."""
    f = lambda x: x - np.floor(x); s = np.arange(256) / 255 * 91.7; q = f(s * .1031); d = q * (q + 33.33) * 3; q = q + d; h = f((q + q) * q); warm = (f(h * 41.3) - .5) * .33; return np.argsort((h - .5) + warm * .35)


TONES = _tones()


class Green:
    """Leaves for one stage of detail. put(): any piece; blade(): a leaf along a middle line; stem(); draw(p) writes them. hold: moves points that would stick out of the house back inside.
    young, share: a second collector in a paler paint and how many of the bright leaves go there: the one green of the kit is that of a hedge, and in the photographs some leaves have the sun in them.
    dim: one tint for everything in this collector."""
    def __init__(self, seed, mat=LEAF, hold=None, young=None, share=.0, dim=None): self.hold = hold; self.r = np.random.default_rng(seed); self.mat = mat; self.L = []; self.n = 0; self.count = 0; self.young = young; self.share = share; self.dim = dim; self.husk = None

    def pick(self, bright): return self.young if self.young is not None and self.r.uniform() < self.share * np.clip((bright - .45) * 2.5, 0, 1) else self

    def put(self, V, F, N, bright=.5, back=True, tint=128):
        V, N, F = np.asarray(V, float), unit(np.asarray(N, float)), np.asarray(F, np.int64); V = self.hold(V) if self.hold else V; a = V[F]; F = F[np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1) > 2e-6]; k = int(np.clip(bright * 255 + self.r.normal(0, 9), 0, 255)); t = np.broadcast_to(np.asarray(tint if self.dim is None else self.dim, float), len(V)); d = V - V.mean(0); uv = np.c_[d[:, 0] + d[:, 1] * .6, d[:, 2] + d[:, 1] * .8] + self.r.uniform(12, 34, 2)
        for s in ((1, -1) if back else (1,)):
            self.L.append((V, F[:, ::s] + self.n, skyward(N * s), uv, np.full(len(V), TONES[k if s > 0 else min(255, k + 22)]), t)); self.n += len(V); self.count += len(F)

    def draw(self, p, lod):
        if self.L: V, F, N, U, S, T = (np.concatenate(q) for q in zip(*self.L)); p.emit(V, F, N, U, self.mat, T, S, lod)

    def blade(self, C, W, left, fold=.25, bright=.5, back=True, tint=128, up=.0, halves=True):
        """Leaf along the points C (n, 3) with half widths W; left: direction of its left edge; fold: both halves rise (or hang, < 0) by this slope; up: how much the normals turn to the sky."""
        C, W = np.asarray(C, float), np.asarray(W, float); T = np.gradient(C, axis=0); s = unit(np.broadcast_to(np.asarray(left, float), C.shape) - T * ((T * left).sum(1) / np.maximum((T * T).sum(1), 1e-9))[:, None]); n = unit(np.cross(T, s)); k = len(C); i = np.arange(k - 1)
        L, R = C + (s + n * fold) * W[:, None], C + (-s + n * fold) * W[:, None]; q = np.concatenate([np.c_[i, i + k, i + k + 1], np.c_[i, i + k + 1, i + 1]]); z = np.array([0, 0, up])
        if halves:
            nl, nr = unit(n - s * fold) + z, unit(n + s * fold) + z; b = np.clip(bright + self.r.normal(0, .03), 0, 1); self.put(np.r_[C, R], q, np.r_[nr, nr], b, back, tint); self.put(np.r_[L, C], q, np.r_[nl, nl], min(1, b + .05), back, tint)
        else: self.put(np.r_[L, R], q, np.r_[unit(n - s * .5) + z, unit(n + s * .5) + z], bright, back, tint)

    def stem(self, A, B, r0, r1=None, bright=.45, n=3, bow=(0, 0, 0), steps=1, tint=128, only=None):
        """Round stem from A to B, bow: how far its middle leans aside. only: numbers of the faces round it that are drawn (a trunk of two colours)."""
        A, B, bow = (np.asarray(v, float) for v in (A, B, bow)); r1 = r0 if r1 is None else r1; t = np.linspace(0, 1, steps + 1)[:, None]; C = A + (B - A) * t + bow * 4 * t * (1 - t); d = unit(B - A); x = unit(np.cross(d, [.31, .95, .02])); y = np.cross(d, x); a = np.arange(n) / n * TAU
        ring = x * np.cos(a)[:, None] + y * np.sin(a)[:, None]; V = (C[:, None] + ring[None] * (r0 + (r1 - r0) * t)[:, None]).reshape(-1, 3); N = np.tile(ring, (steps + 1, 1)); F = []
        for i in range(steps):
            for j in range(n) if only is None else only: k = (j + 1) % n; a0, b0 = i * n + j, i * n + k; F += [(a0, b0, b0 + n), (a0, b0 + n, a0 + n)]
        self.put(V, F, N, bright, False, tint); return C


def lean(b, n, lod, draw):
    """What `draw` puts into a frame of its own, with the normals n instead of the true ones: for thin things that are lit from behind (film on the glass, banners)."""
    t = Building("_thin", "", osm=[]); draw(t)
    for l in lod:
        P, N, T, E, I = t.geo[l].arrays()
        for m in np.unique(E[:, 0]): i = I[E[I[:, 0], 0] == m]; v, k = np.unique(i, return_inverse=True); b.emit(P[v], k.reshape(-1, 3), np.tile(unit(np.array(n, float)), (len(v), 1)), T[v], next(a for a, c in MAT.items() if c == m), np.where(E[v, 1] == 128, 255, E[v, 1]), GLOWING, (l,))


def wordmark(h, t):
    """The letters WATERHUB as on the gable: even strokes, pointed W and A, round bowls. Outlines (shapely), h: their height, t: width of a stroke."""
    from shapely.geometry import LineString
    from shapely.geometry.polygon import orient
    from shapely.ops import unary_union
    from shapely.affinity import translate, scale
    s = t / h; d = s / 2; c = lambda x, y, rx, ry, a, b, n=9: [(x + rx * np.cos(q), y + ry * np.sin(q)) for q in np.linspace(np.radians(a), np.radians(b), n)]
    L = {"W": (.90, [[(d * 1.1, 1.0), (.235, 0), (.45, .99), (.665, 0), (.90 - d * 1.1, 1.0)]]), "A": (.56, [[(d, 0), (.28, 1.0), (.56 - d, 0)], [(.13, .27), (.43, .27)]]), "T": (.47, [[(0, 1 - d), (.47, 1 - d)], [(.235, 1 - d), (.235, 0)]]), "E": (.36, [[(.36, 1 - d), (d, 1 - d), (d, d), (.36, d)], [(d, .52), (.33, .52)]]),
         "R": (.47, [[(d, 0), (d, 1 - d), (.20, 1 - d), *c(.20, .72, .27 - d, .28 - d, 90, -90), (d, .44 + d)], [(.23, .46), (.44, 0)]]), "H": (.53, [[(d, 0), (d, 1)], [(.53 - d, 0), (.53 - d, 1)], [(d, .52), (.53 - d, .52)]]), "U": (.52, [[(d, 1), (d, .27), *c(.26, .27, .26 - d, .27 - d, 180, 360), (.52 - d, 1)]]), "B": (.47, [[(d, d), (d, 1 - d), (.19, 1 - d), *c(.19, .745, .235 - d, .255 - d, 90, -90), (.20, .49 + d), *c(.20, .27, .27 - d, .27 - d, 90, -90), (d, d)], [(d, .52), (.2, .52)]])}
    gap = dict(zip("WATERHU", (.035, .02, .14, .12, .11, .10, .11))); x = 0; out = []
    for k in "WATERHUB":
        w, S = L[k]; g = unary_union([LineString(q).buffer(d, cap_style="flat", join_style="mitre", mitre_limit=1.6) for q in S]).intersection(LineString([(-.2, .5), (1.2, .5)]).buffer(.5, cap_style="flat")); out.append(orient(translate(g.simplify(.004), x, 0))); x += w + gap.get(k, 0)
    return [scale(translate(g, -x / 2, 0), h, h, origin=(0, 0)) for g in out], x * h


def arc(A, az, L, e0, e1, n, bend=1.2):
    """Middle line of an arching leaf: from A toward the compass-free angle az, length L, rising at e0 and ending at e1 (radians)."""
    t = (np.arange(n) + .5) / n; e = e0 + (e1 - e0) * t ** bend; return np.asarray(A, float) + np.r_[[[0, 0, 0]], np.cumsum(np.c_[np.cos(e) * np.cos(az), np.cos(e) * np.sin(az), np.sin(e)] * L / n, 0)]


def lefthand(az): return np.array([-np.sin(az), np.cos(az), 0.0])


# ---------------------------------------------------------------------------------------------- the kinds
def banana(g, x, y, z, h, leaf=1.6, n=8, lod=0, bright=.75, az=None, spear=True):
    """Trunk of leaf sheaths, a crown of long paddles that arch and hang."""
    r = g.r; lean = r.normal(0, .05, 2) * h; top = np.array([x + lean[0], y + lean[1], z + h]); [c.stem((x, y, z - .1), top, .045 + .014 * h, .030 + .006 * h, bright, 6 if lod == 0 else 4, steps=2 if lod == 0 else 1, tint=165, only=o) for c, o in ((g.young or g, (0, 3) if lod == 0 else (0,)), (g.husk or g, (1, 2, 4, 5) if lod == 0 else (1, 2, 3)))]; a0 = r.uniform(0, TAU) if az is None else az
    for i in range(n):
        a = a0 + i * 2.4 + r.normal(0, .15); q = i / max(1, n - 1); L = leaf * (.78 + .30 * q) * r.uniform(.9, 1.1); e0 = np.radians(48 + 32 * q + r.normal(0, 4)); e1 = np.radians(-52 + 78 * q + r.normal(0, 10)); w = L * r.uniform(.135, .165); b = np.clip(bright - .28 + .4 * q + r.normal(0, .08), 0, 1)
        if lod == 0: C = arc(top - (0, 0, .12 * (1 - q)), a, L * 1.22, e0, e1, 8, 1.35); W = w * np.array([.07, .06, .50, .90, 1, 1, .95, .74, .20]) * np.r_[1, 1, r.uniform(.84, 1.05, 6), 1]; g.blade(C, W, lefthand(a), .32 - .5 * (1 - q), b, tint=np.r_[np.linspace(120, 165, 9), np.linspace(120, 165, 9)], up=.25)
        else: C = arc(top, a, L * 1.22, e0, e1, 3, 1.35)[[0, 1, 2, 3]]; g.blade(C, w * np.array([.1, .95, 1, 0]), lefthand(a), .1, b, tint=145, up=.3, halves=False)
    if spear: a = r.uniform(0, TAU); g.blade(arc(top, a, leaf * .62, 1.52, 1.40, 3 if lod == 0 else 2), leaf * np.array([.02, .05, .04, 0] if lod == 0 else [.02, .05, 0]), lefthand(a), .9, .98, tint=190, halves=False)


HEART = np.array([(0, 1.0), (.20, .74), (.335, .46), (.385, .17), (.345, -.10), (.235, -.29), (.10, -.30), (.008, -.05)])


ARROW = np.array([(0, 1.0), (.150, .66), (.235, .28), (.275, -.06), (.300, -.42), (.075, -.10)])      # arrow arum: two pointed lobes that look back


def heart(g, A, az, dip, s, bright, lod=0, roll=.0, cup=.18, wave=.03, tint=128, arrow=False):
    """Heart-shaped leaf hanging from the end of its stalk in A, tip toward az and down by the angle dip; s: its length. arrow: shaped like an arrowhead."""
    H = ARROW if arrow else HEART if lod == 0 else HEART[[0, 2, 4, 7]]; X = np.r_[H, [(0, .02), (0, .5)]] if lod == 0 else np.r_[H, [(0, .02), (0, .5)]]; m = len(H); d = np.array([np.cos(dip) * np.cos(az), np.cos(dip) * np.sin(az), -np.sin(dip)]); l = lefthand(az); l = l * np.cos(roll) + np.cross(d, l) * np.sin(roll); u = np.cross(d, l)
    for side in (-1, 1):
        x, y = X[:, 0] * side, X[:, 1]; zz = cup * np.abs(x) - .24 * np.maximum(y, 0) ** 2 + wave * np.sin(y * 9 + side) * (np.abs(x) > .1); V = np.asarray(A, float) + s * (-l * x[:, None] + d * y[:, None] + u * zz[:, None]); o, c = m, m + 1
        F = [(c, 1, 0), (c, 2, 1), (c, 3, 2), (o, 3, c), (o, 4, 3), (o, 5, 4), (o, 6, 5), (o, 7, 6)][:6 if arrow else 8] if lod == 0 else [(c, 1, 0), (o, 1, c), (o, 2, 1), (o, 3, 2)]; F = np.array(F)[:, ::-1] if side > 0 else np.array(F); F = F[:, ::-1]
        N = u + (.42 * side) * l * (np.abs(x) > 0)[:, None] * .5 + d * .25 * np.maximum(y, 0)[:, None] + (0, 0, .15); g.put(V, F, N, np.clip(bright + .04 * side, 0, 1), True, tint)


def taro(g, x, y, z, h, s=.55, n=7, lod=0, bright=.55, lean=.45):
    """Elephant ear: bare stalks from one point, each with one large hanging heart."""
    r = g.r; a0 = r.uniform(0, TAU)
    for i in range(n):
        a = a0 + i * 2.4 + r.normal(0, .2); H = h * r.uniform(.62, 1.0); o = H * lean * r.uniform(.5, 1.1); B = np.array([x + o * np.cos(a), y + o * np.sin(a), z + H])
        if lod == 0: g.stem((x + .05 * np.cos(a), y + .05 * np.sin(a), z), B, .016, .008, bright, bow=(-.10 * o * np.cos(a), -.10 * o * np.sin(a), 0), steps=2)
        heart(g, B, a + r.normal(0, .25), r.uniform(.45, 1.15), s * r.uniform(.72, 1.12), np.clip(bright + r.normal(0, .14), 0, 1), lod, r.normal(0, .2), tint=140)


def canna(g, x, y, z, h, n=7, L=.42, w=.075, lod=0, bright=.6, droop=(.95, -.35)):
    """Upright stem with lance-shaped leaves on alternate sides (canna, ginger, heliconia)."""
    r = g.r; lean = r.normal(0, .09, 2) * h; top = np.array([x + lean[0], y + lean[1], z + h]); A = np.array([x, y, z]); a0 = r.uniform(0, TAU)
    if lod == 0: g.stem(A, top, .011, .006, bright - .1)
    for i in range(n):
        q = (i + .6) / n; a = a0 + (i % 2) * np.pi + i * .22 + r.normal(0, .25); l = L * (1.05 - .35 * abs(q - .45)) * r.uniform(.85, 1.15); k = 3 if lod == 0 else 2; C = arc(A + (top - A) * (.22 + .78 * q), a, l, droop[0] + .35 * q + r.normal(0, .12), droop[1] + .75 * q + r.normal(0, .15), k)
        c = np.clip(bright + r.normal(0, .15), 0, 1); g.pick(c * (.75 + .25 * q)).blade(C, w * r.uniform(.85, 1.15) * np.array([.12, .95, .85, 0] if lod == 0 else [.3, 1.1, 0]), lefthand(a), .2, c, up=.25, halves=False, tint=135)


def papyrus(g, x, y, z, h, n=15, R=.24, lod=0, bright=.7):
    """Umbrella papyrus: a bare stalk that carries a wheel of narrow leaves."""
    r = g.r; lean = r.normal(0, .10, 2) * h; top = np.array([x + lean[0], y + lean[1], z + h]); d = unit(top - (x, y, z) + r.normal(0, .12, 3)); u = unit(np.cross(d, [.2, .97, .1])); v = np.cross(d, u)
    if lod == 0: g.stem((x, y, z), top, .0055, .004, bright - .1)
    a = (np.arange(n) + r.uniform(0, 1)) / n * TAU + r.normal(0, .12, n); L = R * r.uniform(.75, 1.15, n); fall = r.uniform(-.50, .10, n); o = u * np.cos(a)[:, None] + v * np.sin(a)[:, None]; t = -u * np.sin(a)[:, None] + v * np.cos(a)[:, None]; w = .013 if lod == 0 else R * .30
    tip = top + o * L[:, None] + d * (fall * L)[:, None]; V = np.stack([top + o * .015 - t * w, top + o * .015 + t * w, tip], 1); V[:, 0] += o * (.35 * L)[:, None] * (lod > 0); V[:, 1] += o * (.35 * L)[:, None] * (lod > 0)
    if lod: V = np.stack([np.broadcast_to(top, tip.shape), top + o * (.62 * L)[:, None] - t * w, tip, top + o * (.62 * L)[:, None] + t * w], 1); F = np.concatenate([[(4 * i, 4 * i + 1, 4 * i + 2), (4 * i, 4 * i + 2, 4 * i + 3)] for i in range(n)]); g.put(V.reshape(-1, 3), F, np.repeat(d + o * .55, 4, 0), np.clip(bright + r.normal(0, .12), 0, 1), True)
    else: g.put(V.reshape(-1, 3), np.arange(3 * n).reshape(-1, 3)[:, ::-1], np.repeat(d + o * .55, 3, 0), np.clip(bright + r.normal(0, .14), 0, 1), True, 135)


def lobed(g, A, az, dip, s, bright, lod=0, lobes=6, open_=.55, tint=125):
    """Deeply cut leaf (split-leaf philodendron, Swiss cheese plant): fingers from the middle rib, longest in the lower third."""
    d = np.array([np.cos(dip) * np.cos(az), np.cos(dip) * np.sin(az), -np.sin(dip)]); l = lefthand(az); u = np.cross(d, l); A = np.asarray(A, float); r = g.r
    if lod: V = np.array([A, A + s * (.45 * d + .42 * l - .05 * u), A + s * (d - .22 * u), A + s * (.45 * d - .42 * l - .05 * u)]); g.put(V, [(0, 2, 1), (0, 3, 2)], np.array([u, u + l * .4, u + d * .3, u - l * .4]) + (0, 0, .15), bright, True); return
    V, F, N = [], [], []; rib = lambda t: A + s * (d * t - u * .22 * t * t)
    for side in (-1, 1):
        for i in range(lobes):
            t = (i + .15) / lobes * .92; L = s * .52 * np.sin(np.pi * (.22 + .72 * (1 - t))) ** .8 * r.uniform(.88, 1.1); a = 1.75 - 1.35 * (i / (lobes - 1)); o = d * np.cos(a) + l * side * np.sin(a) - u * .22; w = s * .92 / lobes * (.5 + .5 * open_); c = d * np.sin(a) - l * side * np.cos(a); B = rib(t); k = len(V)
            V += [B - d * w * .15, B + d * w * .95, B + o * L * .55 + c * w * .52, B + o * L, B + o * L * .55 - c * w * .48]; n = u + l * side * .35 + o * .2; N += [u, u, n, n, n]; q = [(0, 4, 3), (0, 3, 2), (0, 2, 1)]; F += [tuple(k + j for j in (f if side < 0 else f[::-1])) for f in q]
    g.put(V, F, np.array(N) + (0, 0, .15), bright, True, tint)


def philodendron(g, x, y, z, h, s=.55, n=9, lod=0, bright=.42, open_=.55, lobes=6):
    r = g.r; a0 = r.uniform(0, TAU)
    for i in range(n):
        a = a0 + i * 2.4 + r.normal(0, .2); q = i / n; H = h * (.45 + .6 * q) * r.uniform(.85, 1.1); o = h * (.75 - .55 * q) * r.uniform(.7, 1.1); B = np.array([x + o * np.cos(a), y + o * np.sin(a), z + H])
        if lod == 0: g.stem((x + .04 * np.cos(a), y + .04 * np.sin(a), z + .12 * h), B, .012, .008, bright, bow=(0, 0, .10 * h))
        lobed(g, B, a + r.normal(0, .2), r.uniform(.15, .95), s * r.uniform(.8, 1.15), np.clip(bright + r.normal(0, .13), 0, 1), lod, lobes, open_)


def shrub(g, x, y, z, h, R, n=46, L=.24, w=.055, lod=0, bright=.9, pale=None, share=.0):
    """Bushy plant: pointed leaves on a cloud of twigs, hanging a little (angel's trumpet, mallow). pale: second collector for the cream coloured leaves of the variegated kind."""
    r = g.r; m = n if lod == 0 else n // 4; k = 1 if lod == 0 else 2.1
    if lod == 0: [g.stem((x, y, z), (x + R * .6 * np.cos(a), y + R * .6 * np.sin(a), z + h * .85), .014, .006, .3) for a in r.uniform(0, TAU, 5)]
    for i in range(m):
        a = r.uniform(0, TAU); q = r.uniform(0, 1) ** .55; e = r.uniform(.15, 1); A = np.array([x + R * q * np.cos(a), y + R * q * np.sin(a), z + h * (.25 + .75 * e * np.sqrt(1 - .55 * q * q))]); o = a + r.normal(0, .5); c = pale if pale is not None and r.uniform() < share else g.pick(bright * (.5 + .5 * e))
        c.blade(arc(A, o, L * k * r.uniform(.8, 1.2), r.uniform(-.1, .5), r.uniform(-1.3, -.5), 2), w * k * np.array([.3, 1, 0]), lefthand(o), .25, np.clip(bright + r.normal(0, .1), 0, 1), up=.3, halves=False, tint=150)


def carpet(g, ring, z, n, h=.35, L=.2, w=.045, lod=0, bright=.4):
    """Low leaves between the tall ones; they hide the ground of the bed."""
    from matplotlib.path import Path as Outline
    ring = np.asarray(ring, float); lo, hi = ring.min(0), ring.max(0); r = g.r; k = 1 if lod == 0 else 1.9; Q = r.uniform(lo, hi, (n * 4, 2)); Q = Q[Outline(ring).contains_points(Q)][:n if lod == 0 else n // 5]
    for q in Q: a = r.uniform(0, TAU); H = z + h * r.uniform(0, 1) ** 1.6; g.blade(arc((q[0], q[1], H), a, L * k * r.uniform(.7, 1.4), r.uniform(.2, 1.35), r.uniform(-.7, .3), 2), w * k * r.uniform(.7, 1.3) * np.array([.35, 1, 0]), lefthand(a), .3, np.clip(bright + r.normal(0, .2), 0, 1), up=.35, halves=False)


def thicket(g, ring, z, h, cell=.30, lod=0, bright=.25, seed=5):
    """What stands between the plants, as one rough dark surface: without it one looks through the leaves at the bare bed. ring: outline of the bed; h: its height in the middle."""
    from shapely.geometry import Polygon, Point
    ring = Polygon(ring); x0, y0, x1, y1 = ring.bounds; r = np.random.default_rng(seed); cell = cell * (1 if lod == 0 else 2); nx, ny = max(2, round((x1 - x0) / cell)), max(2, round((y1 - y0) / cell)); X, Y = np.meshgrid(np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1), indexing="ij")
    J = r.uniform(-.28, .28, (*X.shape, 2)) * cell; J[[0, -1], :, 0] = 0; J[:, [0, -1], 1] = 0; X, Y = X + J[..., 0], Y + J[..., 1]; d = np.array([[(ring.exterior.distance(Point(a, b)) if ring.buffer(.02).contains(Point(a, b)) else -1) for a, b in zip(u, v)] for u, v in zip(X, Y)]); Z = z - .04 + h * np.clip(d / .38, 0, 1) ** .7 * r.uniform(.45, 1.1, X.shape); V = np.stack([X, Y, Z], -1)
    for i in range(nx):
        for j in range(ny):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if min(d[a] for a in q) < 0: continue
            q = q if r.uniform() < .5 else q[1:] + q[:1]
            for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])): A = np.array([V[a] for a in t]); g.put(A, [(0, 1, 2)], np.tile(unit(np.cross(A[1] - A[0], A[2] - A[0])), (3, 1)), np.clip(bright + r.normal(0, .16), 0, 1), False, 110)


def floating(g, ring, z, n, R=.052, lod=0, bright=.72, skip=()):
    """Round leaves that swim on a pond and push each other up."""
    r = g.r; ring = np.asarray(ring, float); lo, hi = ring.min(0), ring.max(0); m = 6 if lod == 0 else 4; k = 1 if lod == 0 else 2.6; Q = r.uniform(lo, hi, (n * 3, 2)); Q = np.array([q for q in Q if all(np.hypot(*(q - s[:2])) > s[2] for s in skip)])[:n if lod == 0 else n // 7]
    for q in Q:
        t = np.r_[r.normal(0, .42, 2), 1]; u = unit(t); x = unit(np.cross(u, [.3, .9, .1])); y = np.cross(u, x); a = np.arange(m) / m * TAU; s = R * k * r.uniform(.7, 1.25); V = np.r_[q, z + r.uniform(.0, .06)] + s * (x * np.cos(a)[:, None] + y * np.sin(a)[:, None]); g.put(V, [(0, i, i + 1) for i in range(1, m - 1)], np.tile(u, (m, 1)), np.clip(bright + r.normal(0, .15), 0, 1), False, 150)


def horsetail(g, ring, height, z, n, w=.022, lod=0, bright=.62, sides=1, keep=None, tip=None, back=False):
    """Stand of upright rushes: every stem a tall narrow spike with one face; which way it looks is chance, so from every side half of them are seen and the back ones close the gaps.
    height: function of the plan points. z: function too. keep: function that says where stems may stand. tip: collector for the brown cones on top of the stems. sides: 1 spike, 2 stem of even width, 3 spike that stands on its point (blunt on top like the real ones, and what is lost is lost in the dark at the foot). back: every stem has a second face (in the open air, where one walks all round it)."""
    from matplotlib.path import Path as Outline
    ring = np.asarray(ring, float); lo, hi = ring.min(0), ring.max(0); r = g.r; Q = r.uniform(lo, hi, (n * 6 + 40, 2)); Q = Q[Outline(ring).contains_points(Q)]; Q = Q if keep is None else Q[keep(Q)]; Q = Q[:n]; m = len(Q)
    if not m: return
    Z = z(Q); H = height(Q) * r.uniform(.62, 1.08, m); a = r.uniform(0, TAU, m); t = np.c_[np.cos(a), np.sin(a), np.zeros(m)] * (w * r.uniform(.75, 1.35, m))[:, None]; lean = np.c_[r.normal(0, .045, (m, 2)) * H[:, None], np.zeros(m)]; A = np.c_[Q, Z - .03]; B = np.c_[Q, Z + H] + lean; nn = np.c_[np.sin(a), -np.cos(a), np.full(m, .2)]
    k = r.integers(0, 8, m)
    for j in range(8):
        s = np.flatnonzero(k == j)
        if not len(s): continue
        V = np.stack([A[s] - t[s], A[s] + t[s], B[s] + t[s] * .32, B[s] - t[s] * .32], 1).reshape(-1, 3); i = np.arange(len(s))[:, None] * 4; F = np.concatenate([i + [0, 1, 2], i + [0, 2, 3]]) if sides == 2 else i + [0, 1, 2]
        if sides == 1: V = V.reshape(-1, 4, 3); V[:, 2] = B[s]; V = V.reshape(-1, 3)
        if sides == 3: V = np.stack([A[s], A[s], B[s] + t[s] * .75, B[s] - t[s] * .75], 1).reshape(-1, 3); F = i + [0, 2, 3]
        g.put(V, F, np.repeat(nn[s], 4, 0), np.clip(bright - .28 + .56 * j / 7, 0, 1), back, np.tile([95, 95, 170, 170], len(s)))
    if tip is not None: h = t * .55; V = np.stack([B - h, B + h, B + (0, 0, .032)], 1).reshape(-1, 3); tip.put(V, np.arange(3 * m).reshape(-1, 3), np.repeat(nn, 3, 0), .4, back)


def tuft(g, x, y, z, h, n=34, R=.45, w=.006, lod=0, bright=.6, rise=(1.0, 1.5), fall=(-1.0, .4)):
    """Clump of narrow leaves that rise from one point and arch over (rushes, sedges; with a wide w and hardly any arch: iris)."""
    r = g.r
    for a in r.uniform(0, TAU, n if lod == 0 else max(3, n // 9)): l = np.hypot(h, R) * r.uniform(.65, 1.12); g.blade(arc((x + .05 * np.cos(a), y + .05 * np.sin(a), z), a, l, r.uniform(*rise), r.uniform(*fall), 2, 1.6), w * (1 if lod == 0 else 5) * np.array([.75, 1, 0]), lefthand(a), .15, np.clip(bright + r.normal(0, .16), 0, 1), up=.25, halves=False, tint=140)


def arum(g, x, y, z, h, s=.26, n=5, lod=0, bright=.6):
    """Marsh plants with a heart- or arrow-shaped leaf on an upright stalk (arrow arum, pickerel weed, duck potato)."""
    r = g.r; a0 = r.uniform(0, TAU)
    for i in range(n if lod == 0 else 2):
        a = a0 + i * 2.4 + r.normal(0, .2); H = h * r.uniform(.65, 1.05); o = H * r.uniform(.12, .32); B = np.array([x + o * np.cos(a), y + o * np.sin(a), z + H])
        if lod == 0: t = lefthand(a + r.uniform(-1, 1)) * .009; F_ = np.array([x + .03 * np.cos(a), y + .03 * np.sin(a), z]); g.put([F_ - t, F_ + t, B], [(0, 1, 2)], np.tile([np.cos(a), np.sin(a), .3], (3, 1)), bright - .1, True, 120)
        heart(g, B, a + r.normal(0, .3), r.uniform(-.75, .35), s * r.uniform(.8, 1.2) * (1 if lod == 0 else 1.8), np.clip(bright + r.normal(0, .15), 0, 1), lod, r.normal(0, .3), tint=138, arrow=lod == 0)


def fanpalm(g, x, y, z, h, s=.62, n=11, lod=0, bright=.72, fingers=13, blunt=False):
    """Dwarf palmetto: stiff round fans on bare stalks."""
    r = g.r; a0 = r.uniform(0, TAU); m = fingers if lod == 0 else 5
    for i in range(n):
        a = a0 + i * 2.4; q = i / n; e = np.radians(28 + 52 * q); l = h * (.75 + .35 * q); B = np.array([x, y, z]) + l * np.array([np.cos(e) * np.cos(a) * .8, np.cos(e) * np.sin(a) * .8, np.sin(e)])
        if lod == 0: g.stem((x, y, z), B, .009, .006, bright - .1)
        d = np.array([np.cos(e * .8) * np.cos(a), np.cos(e * .8) * np.sin(a), np.sin(e * .8)]); t = lefthand(a); u = np.cross(d, t); f = np.linspace(-1.75, 1.75, m); o = d * np.cos(f)[:, None] + t * np.sin(f)[:, None] + u * .10; c = -d * np.sin(f)[:, None] + t * np.cos(f)[:, None]; L = s * r.uniform(.85, 1.05, m); w = s * (.045 if lod == 0 else .14)
        if blunt and lod == 0:                                                   # fingers cut off straight, widest beyond the middle, folded along the rib
            w = s * .036; k = L[:, None]; V = np.stack([np.broadcast_to(B, o.shape), B + o * k * .62 - c * w - u * w * .35, B + o * k - c * w * .42, B + o * k * 1.02 + c * w * .30, B + o * k * .62 + c * w - u * w * .35], 1).reshape(-1, 3); F = np.concatenate([[(5 * j, 5 * j + 1, 5 * j + 2), (5 * j, 5 * j + 2, 5 * j + 3), (5 * j, 5 * j + 3, 5 * j + 4)] for j in range(m)]); g.pick(bright).put(V, F, np.repeat(u + o * .2, 5, 0), np.clip(bright + r.normal(0, .12), 0, 1), True, np.tile([110, 140, 165, 165, 140], m)); continue
        V = np.stack([np.broadcast_to(B, o.shape), B + o * (L * .55)[:, None] - c * w, B + o * L[:, None], B + o * (L * .55)[:, None] + c * w], 1).reshape(-1, 3); F = np.concatenate([[(4 * j, 4 * j + 1, 4 * j + 2), (4 * j, 4 * j + 2, 4 * j + 3)] for j in range(m)]); g.pick(bright).put(V, F, np.repeat(u + o * .2, 4, 0), np.clip(bright + r.normal(0, .12), 0, 1), True, 140)


def hedge(g, ring, z, h, nx=5, ny=2, bright=.93, seed=1, top=None):
    """A stand of rushes from far away: a block with a rough top. top: a second collector for half of what looks up, where one sees as much gravel as green."""
    from shapely.geometry import Polygon
    r = np.random.default_rng(seed); q = np.asarray(ring, float); A, B, C, D = q[:4]; s, t = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1), indexing="ij"); P = ((1 - s)[..., None] * ((1 - t)[..., None] * A + t[..., None] * D) + s[..., None] * ((1 - t)[..., None] * B + t[..., None] * C)); H = z + h * r.uniform(.55, .85, s.shape); T = np.dstack([P, H]); F = np.dstack([P + (P - q.mean(0)) * (.012, .03), np.full_like(H, z)])          # the foot a hand wider than the top
    Q = [(T[i, j], T[i + 1, j], T[i + 1, j + 1], T[i, j + 1]) for i in range(nx) for j in range(ny)] + [(F[i, 0], F[i + 1, 0], T[i + 1, 0], T[i, 0]) for i in range(nx)] + [(F[i + 1, ny], F[i, ny], T[i, ny], T[i + 1, ny]) for i in range(nx)] + [(F[nx, j], F[nx, j + 1], T[nx, j + 1], T[nx, j]) for j in range(ny)] + [(F[0, j + 1], F[0, j], T[0, j], T[0, j + 1]) for j in range(ny)]
    for i, k in enumerate(Q): k = np.array(k); n = np.cross(k[1] - k[0], k[2] - k[0]); [(top if top is not None and i < nx * ny and (i + m) % 2 else g).put(k, [f], np.tile(n / np.linalg.norm(n), (4, 1)), np.clip(bright + r.normal(0, .07), 0, 1), False, 235) for m, f in enumerate(((0, 1, 2), (0, 2, 3)))]


def litter(g, ring, z, n, L=(.10, .34), w=.0035, bright=.6, tint=150, keep=None):
    """Dead stems (wide and short: leaves) that lie about on the gravel."""
    from matplotlib.path import Path as Outline
    r = g.r; ring = np.asarray(ring, float); Q = r.uniform(ring.min(0), ring.max(0), (n * 5 + 20, 2)); Q = Q[Outline(ring).contains_points(Q)]; Q = Q if keep is None else Q[keep(Q)]; Q = Q[:n]; m = len(Q); a = r.uniform(0, TAU, m); l = r.uniform(*L, m)[:, None] / 2; d = np.c_[np.cos(a), np.sin(a), r.normal(0, .05, m)]; t = np.c_[-np.sin(a), np.cos(a), np.zeros(m)] * w; C = np.c_[Q, z + r.uniform(.015, .019, m)]
    V = np.stack([C - d * l - t, C + t * .3 - d * l * .2 - t * 1.6, C + d * l, C + t * 1.4], 1).reshape(-1, 3); i = np.arange(m)[:, None] * 4; g.put(V, np.concatenate([i + [0, 1, 2], i + [0, 2, 3]]), np.tile([0, 0, 1.0], (4 * m, 1)), bright, False, tint)


def rock(p, x, y, z, s, mat, seed, lod=MID, flat=.7, tint=None):
    """Boulder: a cube-like ball of 20 faces pushed about, broken surfaces."""
    r = np.random.default_rng(seed); f = (1 + 5 ** .5) / 2; V = unit(np.array([(-1, f, 0), (1, f, 0), (-1, -f, 0), (1, -f, 0), (0, -1, f), (0, 1, f), (0, -1, -f), (0, 1, -f), (f, 0, -1), (f, 0, 1), (-f, 0, -1), (-f, 0, 1)], float)); V = np.sign(V) * np.abs(V) ** .72 * r.uniform(.78, 1.12, (12, 1)); a = r.uniform(0, TAU)
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]; M = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    s = np.broadcast_to(np.asarray(s, float), 3) if np.ndim(s) else np.array([s, s * r.uniform(.7, 1), s * flat]); p.tris((V * s) @ M.T + (x, y, z), F, mat, crease=22, lod=lod, tint=tint)
