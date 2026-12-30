"""Old gravel roofs of the hospital whose colour changes from place to place: pale where the sun dries the stones, brown and nearly black where water stands and moss and algae grow.

The brightness was measured every few metres on the aerial photograph of 2025 (what lies in shadow and what machines cover was left out) and is written down here as rows of letters; between the points it runs on
smoothly. A roof is then cut along lines of equal brightness, so that the shade is right on every line and even between two of them, and each part gets that gravel of the kit whose range holds its brightness.
Nothing lies on top of anything else (what lies a finger above a roof flickers from afar)."""
import os
import numpy as np, shapely
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, unary_union
from contourpy import contour_generator

# gravel, green channel of its daylight colour at tint 128, darkest and brightest value it is used for. The dark parts have the same warm hue as the pale ones (100/90/77 beside 157/140/127); only the Annex is grey (94/90/84 to 115/110/104 beside 138/132/127: small dark stones, which the kit has under the name asphalt).
# A third of these roofs lies between the two, where the tint of neither gravel reaches (109 to 129). On the grey roofs the even worn concrete of the kit (117 to 140, the same hue) stands there and the brightness runs on without a step; beside brown gravel it looks blue:
# there the two gravels mix in blotches
_known = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "materials.json"), encoding="utf8").read()
OLD = ("roof_gravel_brown", 100.0, 90.5, 118.0) if '"roof_gravel_brown"' in _known else ("roof_gravel_dark", 109.0, 98.5, 118.0)
TAN, GREY, DARK = (OLD, ("roof_gravel_tan", 143.0, 118.0, 155.0)), (("asphalt", 108.0, 97.5, 117.0), ("road_concrete", 129.0, 117.0, 134.0), ("roof_gravel", 145.0, 134.0, 157.0)), (OLD,)
# lines of equal brightness, near and middle stage
LEVELS = {TAN: ((91, 97, 103, 109, 118, 130, 140, 150), (100, 118, 140)), GREY: ((100, 108, 117, 125, 134, 142, 150), (106, 117, 125, 134, 146)), DARK: ((91, 96, 102, 109), (91, 100, 109))}
# how far a line may be off (where two gravels meet, elsewhere) and the shortest one that is kept (the same), near and middle stage
EASE = {TAN: ((.12, .22, 2.5, 2.5), (.36, 1.1, 5, 10)), GREY: ((.18, .22, 2.5, 2.5), (.5, .6, 5, 6)), DARK: ((.22, .22, 2.5, 2.5), (1.2, 1.2, 12, 12))}


def _cloud(P, w):
    """Even noise from -1 to 1 with patches about w metres wide, the same at every run."""
    out = 0
    for w, k in ((w, .7), (w / 2.3, .3)):
        q = P / w; i = np.floor(q); f = q - i; f = f * f * (3 - 2 * f); h = lambda a, c: (np.sin((i[:, 0] + a) * 12.9898 + (i[:, 1] + c) * 78.233) * 43758.5453) % 1 * 2 - 1
        out = out + k * ((h(0, 0) * (1 - f[:, 0]) + h(1, 0) * f[:, 0]) * (1 - f[:, 1]) + (h(0, 1) * (1 - f[:, 0]) + h(1, 1) * f[:, 0]) * f[:, 1])
    return out


def daylight(g):
    """Brightness that a value read off the aerial stands for. The calibration of roofmap.py is a straight line; it fits pale and middle roofs and makes dark ones too dark: the slab of the ribbon tower gets 91, while the
    three obliques of June 2024, fixed at their deepest shadows and at white membrane, give 118, 96 and 103. A curve through nought, middle gravel and white sheet gives 106; taken is the mean of line and curve
    (60 becomes 76, 90 becomes 98, 110 becomes 114, from 130 on nothing changes)."""
    g = np.asarray(g, float); return .5 * g + .5 * 255 * (.767 * ((g / 255) ** 2.2 * 1.025 + .214) ** 1.459) ** (1 / 2.2)


def paint(g, gravels=TAN):
    """Gravel and tint for one brightness as read off the aerial, for a roof of one shade."""
    return _paint(float(daylight(g)), [q for q in gravels if q[0] != "road_concrete"])


def _paint(g, gravels):
    m, g0, lo, hi = min(gravels, key=lambda q: max(q[1] * .9036 - g, g - q[1] * 1.0864, 0)); return dict(mat=m, tint=int(round(float(_tint(g, g0)))))


def _tint(g, g0): return np.clip(128 + 640 * ((g / g0) ** 2.2 - 1), 0, 255)


class Shade:
    """Brightness over a roof. x, y: place of the first letter, step: metres between two letters, rows from the greatest y down; a = 45 and five more with every further letter, a dot = not known.
    also: single points (x, y, brightness). spots: dark places smaller than the step (x, y, length, width, angle, brightness). top: for a roof of one gravel, the brightness its palest place gets; what is above 100 is pressed
    together below it, so that the soft changes stay."""
    def __init__(self, x, y, step, rows, also=(), spots=(), gravels=TAN, top=None):
        q = [(x + i * step, y - j * step, 45 + 5 * (ord(c) - 97)) for j, r in enumerate(rows) for i, c in enumerate(r) if c != "."] + list(also); self.p = np.array(q, float); self.p[:, 2] = daylight(self.p[:, 2]); v = self.p[:, 2]; self.p[:, 2] = np.where(v > 100, 100 + (v - 100) * (top - 100) / (v.max() - 100), v) if top else v; self.s = step * .60; self.spots = [(*t[:5], float(daylight(t[5]))) for t in spots]; self.gravels = gravels

    def __call__(self, P, grain=0):
        """grain: width of the blotches in the middle range of brightness, strongest where two gravels meet (there they mix). The aerial shows blotches of half a metre to four metres everywhere; without them the places where
        one gravel gives way to the other look like painted shapes."""
        P = np.asarray(P, float).reshape(-1, 2); d = ((P[:, None] - self.p[None, :, :2]) ** 2).sum(2); w = np.exp(-(d - d.min(1)[:, None]) / (2 * self.s ** 2)); g = (w * self.p[:, 2]).sum(1) / w.sum(1)
        for x, y, a, c, t, v in self.spots:
            t = np.radians(t); q = P - [x, y]; r = ((q @ [np.cos(t), np.sin(t)]) / a * 2) ** 2 + ((q @ [-np.sin(t), np.cos(t)]) / c * 2) ** 2; k = np.exp(-.7 * r ** 2); g = g + (np.minimum(v, g) - g) * k
        if grain and self.gravels[1:]: g = g + (20 if self.gravels is TAN else 11) * np.max([np.exp(-((g - q[2]) / 13) ** 2) for q in self.gravels[1:]], 0) * _cloud(P, grain)
        return g


def gravel(b, ring, z, shade, holes=(), rim=(0,), far=None):
    """Flat roof in the ring (any direction), its brightness from `shade`. rim: the stages at which the shade at the foot of walls and parapets is kept near them by lines along the edge.
    far: brightness of the farthest stage (as `shade` gives it), as a rule the mean; 0 = the caller draws it."""
    P = Polygon(ring, holes); x0, y0, x1, y1 = P.bounds; kinds = shade.gravels; levels = LEVELS[kinds]; lo, hi = kinds[0][2], kinds[-1][3]; n = lambda a, c: max(4, int((c - a) / .6) + 1)
    wide = P.buffer(.06, join_style="mitre"); X, Y = np.meshgrid(np.linspace(x0 - .5, x1 + .5, n(x0, x1)), np.linspace(y0 - .5, y1 + .5, n(y0, y1))); change = [q[2] for q in kinds[1:]]
    for l, inset, grain in ((0, (.7, 2.2), 2.4), (1, (1.1,), 2.4)):
        C = contour_generator(X, Y, shade(np.c_[X.ravel(), Y.ravel()], grain).reshape(X.shape)); lines = [P.boundary]; q = P
        for d in inset if l in rim else ():
            q = P.buffer(-d, join_style="mitre", mitre_limit=2).simplify(.1)
            if q.area > 12: lines.append(q.boundary)
        for v in levels[l]:
            tol, least = (EASE[kinds][l][::2] if v in change else EASE[kinds][l][1::2])
            for c in C.lines(v):
                c = LineString(c).simplify(tol).intersection(wide)                    # a little past the edge, so that it meets it
                for k in getattr(c, "geoms", [c]):
                    if k.geom_type == "LineString" and k.length > least: lines.append(k)
        out = {}
        for f in polygonize(unary_union(lines)):
            q = f.representative_point()
            if f.area < 1e-4 or not P.contains(q): continue
            T = [np.array(t.exterior.coords)[:3] for t in shapely.constrained_delaunay_triangles(f).geoms]; T = [t if np.cross(t[1] - t[0], t[2] - t[0]) > 0 else t[::-1] for t in T]
            w = np.array([np.cross(t[1] - t[0], t[2] - t[0]) for t in T]); g = float(np.clip((shade(np.array([t.mean(0) for t in T]), grain) * w).sum() / w.sum(), lo, hi - 1e-6)); m, g0, a, c = next(k for k in kinds if g < k[3])
            for t in T: out.setdefault(m, []).append((t, _tint(np.clip(shade(t, grain), a, c), g0)))
        for m, T in out.items():
            V = np.vstack([t for t, _ in T]); k = np.concatenate([c for _, c in T]).round(); u, j = np.unique(np.c_[V.round(5), k], axis=0, return_inverse=True); Q = np.c_[u[:, :2], np.full(len(u), z)]; up = np.broadcast_to([0, 0, 1.0], Q.shape)
            b.emit(Q, j.reshape(-1, 3), up, b._plane_uv(Q, up[0]), m, tint=u[:, 2], lod=(l,))
    if far == 0: return
    if far is None: far = float(np.mean(shade([(x, y) for x in np.linspace(x0, x1, 24) for y in np.linspace(y0, y1, 24) if P.contains(shapely.Point(x, y))])))
    turn = lambda q, way: np.c_[q if Polygon(q).exterior.is_ccw == way else q[::-1], np.full(len(q), z)]; b.poly(turn(np.array(P.exterior.coords)[:-1], True), holes=[turn(np.array(h, float), False) for h in holes], lod=(2,), **_paint(far, kinds))
