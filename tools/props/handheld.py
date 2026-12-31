"""Things one holds in the hand and sees from an arm's length or nearer: a folding camera drone and its controller, darts and their board, soap bubbles, a laser hypsometer.
Our own shapes in the usual sizes; no maker's name, no copy of a certain model. What moves is a part of its own with the origin on its axle, hinge or guide (as in cycle.py).

Everything here is written in millimetres of the real thing. The library keeps whole millimetres of its own, which is coarse for a screw, so these parts are stored ten times too large: a type with
`unit` .1 gets that scale when it is put into a scene (node.scale), and nothing may hang under such a node but another frame that knows it.
Frames: +Y up, +Z ahead (nose of the drone, away from whoever holds the controller), +X to the left, as in src/play/contracts.ts. q = level of detail: 0 in the hand, 1 some steps away and all that
telephones get, 2 far."""
import functools, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from materials import ID as I, _M
REG = {}
UNIT = .1; MM = .001 / UNIT                                                     # a millimetre in the units of the library
OWNUV = {I[k] for k in ("carbon", "uavblur")}; BARE = {i for i, m in enumerate(_M) if not m[4]} - OWNUV        # their map coordinates are meant as they are; and those without a detail texture need none


def P(q, *v): return v[min(q, len(v) - 1)]


def out(m, k=MM):
    """Millimetres to the units of the library. Grain runs by the side a face looks to; its tiles are counted per unit, that is for ten centimetres of the real thing."""
    if len(m): m = _keep(m, face_normals(m.P)[1] > 1e-4)
    r = m.copy(); a = np.argmax(np.abs(face_normals(r.P)[0]), 1); u = np.array([[2, 1], [0, 2], [0, 1]])[a]; T = np.stack([np.take_along_axis(r.P, u[:, None, i:i + 1].repeat(4, 1), 2)[..., 0] for i in (0, 1)], 2) * k
    own, bare = np.isin(r.M, list(OWNUV)), np.isin(r.M, list(BARE)); r.T = np.where(own[:, None, None], r.T, np.where(bare[:, None, None], 0., T)); r.P = r.P * k; return r


def _keep(m, k): r = Mesh(m.P[k], m.T[k], m.M[k], m.X[k], m.S[k]); r.N = None if m.N is None else m.N[k]; return r


def part(name, lods, unit=UNIT, **kw):
    """lods = metres at which the next level starts, last = no longer drawn."""
    def deco(f): REG[name] = dict(fn=lambda q: out(f(q), .001 / unit), lods=lods, late=True, **{"near": 1, "ground": False, "ao": .4, **({"unit": unit} if unit != 1 else {}), **kw}); return f
    return deco


# ---------------------------------------------------------------- outlines and skins
def arcs(ctrl, n):
    """Closed or open outline with round corners: ctrl = (a, b, radius) or (a, b); a corner with a radius always becomes n + 1 points, so that outlines of the same recipe fit together. Returns points and where each corner begins."""
    c = [(*p, 0.)[:3] for p in ctrl]; k = len(c); o, at = [], []
    for i, (x, y, r) in enumerate(c):
        at.append(len(o)); b = np.array([x, y], float)
        if r <= 0: o.append(b); continue
        a, e = np.array(c[i - 1][:2], float), np.array(c[(i + 1) % k][:2], float); u, v = a - b, e - b; lu, lv = np.hypot(*u), np.hypot(*v); u, v = u / lu, v / lv; g = np.arccos(np.clip(u @ v, -1, 1)); t = min(r / np.tan(g / 2), lu * .495, lv * .495); r = t * np.tan(g / 2); m = u + v; m /= np.hypot(*m); m = b + m * r / np.sin(g / 2); p, s = (b + u * t - m) / r, (b + v * t - m) / r; w = np.arccos(np.clip(p @ s, -1, 1))
        for h in np.linspace(0, 1, n + 1): o.append(m + r * ((np.sin((1 - h) * w) * p + np.sin(h * w) * s) / np.sin(w) if w > 1e-4 else p))
    return np.array(o), at


def both(half):
    """Half an outline from the middle of the front to the middle of the back along +X, completed on the other side."""
    h = np.asarray(half, float); return np.r_[h, h[-2:0:-1] * [-1, 1]]


def rrect(w, d, r, n, at=(0, 0)):
    """Rectangle with round corners in x, z, counter-clockwise seen from above."""
    a = np.concatenate([np.linspace(k, k + np.pi / 2, n + 1) for k in np.arange(4) * np.pi / 2]); c = np.repeat([(1, -1), (-1, -1), (-1, 1), (1, 1)], n + 1, 0) * [w / 2 - r, d / 2 - r]; return np.c_[c[:, 0] + r * np.cos(a) + at[0], c[:, 1] - r * np.sin(a) + at[1]]
def circle(r, n, at=(0, 0), ph=0.): a = np.arange(n) / n * 2 * np.pi + ph; return np.c_[r * np.cos(a) + at[0], -r * np.sin(a) + at[1]]
def pill(l, w, n, at=(0, 0)): return rrect(l, w, w / 2 - 1e-4, n, at)


def inset(p, d):
    """Outline moved inward by d (counter-clockwise seen from above)."""
    p = np.asarray(p, float); e = np.roll(p, -1, 0) - p; e /= np.maximum(np.hypot(*e.T), 1e-9)[:, None]; n = np.c_[e[:, 1], -e[:, 0]]; m = n + np.roll(n, 1, 0); m /= np.maximum((m * n).sum(1), .3)[:, None]; return p + m * d


def at_y(p, y): p = np.asarray(p, float); return np.c_[p[:, 0], np.broadcast_to(np.asarray(y, float), (len(p),)), p[:, 1]]


def skin(V, mat, S=40., closed=True, skip=None):
    """Quads through rings of equally many points, the lowest ring first, each counter-clockwise seen from above. mat: a number or mat(ring, point); cells for which it says None stay open."""
    V = np.asarray(V, float); k = V.shape[1]; q, m = [], []
    for i in range(len(V) - 1):
        for j in range(k if closed else k - 1):
            c = mat(i, j) if callable(mat) else mat
            if c is None or skip and skip(i, j): continue
            n = (j + 1) % k; q.append([V[i, j], V[i, n], V[i + 1, n], V[i + 1, j]]); m.append(c)
    return Mesh(np.array(q).reshape(-1, 4, 3), None, np.array(m, np.int32), 0, S)


def lid(p, mat, up=True):
    """Flat cover on a convex ring."""
    a, b = 0, len(p) - 1; q = []
    while b - a >= 2: q.append((a, a + 1, b, b) if b - a == 2 else (a, a + 1, b - 1, b)); a += 1; b -= 1
    m = Mesh(np.asarray(p, float)[np.array(q)], None, mat, 0, 30.); return m if up else m.flipped()


def ccw(c): c = np.asarray(c, float); return c if (c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1]).sum() < 0 else c[::-1]
def hull(*p):
    """Convex outline round points or outlines (x, z)."""
    import shapely; return ccw(np.array(shapely.convex_hull(shapely.MultiPoint(np.concatenate([np.asarray(q, float).reshape(-1, 2) for q in p]))).exterior.coords)[:-1])


def trace(a, b, r, e):
    """Outline of what two outlines have in common, its corners rounded by r, drawn to within e."""
    import shapely; return ccw(np.array(shapely.Polygon(a).intersection(shapely.Polygon(b)).buffer(-r).buffer(r, quad_segs=8).simplify(e).exterior.coords)[:-1])


def plate(outer, holes, y, mat, up=True):
    """Flat sheet with holes at height y; outlines in x, z."""
    import mapbox_earcut as ec
    R_ = [np.asarray(outer, float)] + [np.asarray(h, float) for h in holes]; p = np.concatenate(R_); f = np.c_[p[:, 0], -p[:, 1]]; t = ec.triangulate_float64(f, np.cumsum([len(r) for r in R_]).astype(np.uint32)).reshape(-1, 3); q = []
    for a, b, c in merge_tris(f, t): i = [a, *b, c]; q.append([(p[v, 0], y, p[v, 1]) for v in i])
    m = Mesh(q, None, mat, 0, 30.); return m if up else m.flipped()


def collar(p, e, y, mat):
    """Flat ring of width e round an opening, so that the shade in its corners does not run over the whole sheet."""
    return skin([at_y(inset(p, -e), y), at_y(p, y)], mat, 30.)


def pad(p, h, b, mat, seg=1, y=0., top=None, foot=0., S=40., flat=False):
    """Raised plate over an outline: walls and a bevel of seg steps round its upper edge. No underside. flat: the outline is not convex."""
    p = np.asarray(p, float); a = np.linspace(0, np.pi / 2, seg + 1); R_ = [at_y(p, y - foot)] + [at_y(inset(p, b * (1 - np.cos(t))), y + h - b + b * np.sin(t)) for t in a] if b else [at_y(p, y - foot), at_y(p, y + h)]
    return join([skin(R_, mat, S), plate(np.c_[R_[-1][:, 0], R_[-1][:, 2]], [], y + h, mat if top is None else top) if flat else lid(R_[-1], mat if top is None else top)])


def well(p, depth, mat, floor=None, y=0., b=0., S=40.):
    """What one sees in an opening: walls that go down, and a floor."""
    p = np.asarray(p, float); m = skin([at_y(inset(p, b), y - depth), at_y(p, y)], mat, S).flipped(); return join([m] + ([lid(at_y(inset(p, b), y - depth), floor)] if floor is not None else []))


def turn(prof, n, mat, S=35., **k): return lathe(prof, n, mat, cap=False, S=S, **k)
def lying(m): return m.rx(90)                                                    # what was turned round Y then turns round Z, its top ahead
def aside(m, s=1): return m.rz(-90 * s)                                           # … round X, its top toward s


def bolt(r, q=0, mat=None, kind=6, depth=.35):
    """Head of a sunk screw on the plane y = 0, seen from above: with a hexagon in it (kind 6), or a small one with a cross (kind 4)."""
    k = I["under"]; s = I["stainless"] if mat is None else mat
    if q: return turn([(r, .1), (0, .1)], 6, s)
    if kind == 4: n = 9; return join([turn([(r, 0.), (r * .86, .24)], n, s), lid(at_y(circle(r * .86, n), .24), s)] + [quad((-a, .28, b), (a, .28, b), (a, .28, -b), (-a, .28, -b), k) for a, b in ((r * .56, r * .14), (r * .14, r * .56))])
    n = 12; a = np.arange(n) / n * 2 * np.pi; e = r * .5 / np.cos((a + np.pi / 6) % (np.pi / 3) - np.pi / 6) * np.cos(np.pi / 6); h = np.c_[np.cos(a) * e, -np.sin(a) * e]; o = circle(r * .88, n)
    return join([turn([(r, 0.), (r * .88, .3)], n, s), skin([at_y(o, .3), at_y(h, .3)], s, 30.), skin([at_y(h * .94, -depth), at_y(h, .3)], k, 30.).flipped(), lid(at_y(h * .94, -depth), k)])


def limb(st, mat, n=3, S=40., ends=(0, 0)):
    """Bar along +Z whose section, a rectangle with round corners, changes on the way: (z, width, height, corner radius, height of its middle)."""
    R_ = [at_y(rrect(w, h, min(r, w * .499, h * .499), n, (0, -y)), z) for z, w, h, r, y in st]; m = [skin(R_, mat, S)] + ([lid(R_[0], mat, False)] if ends[0] else []) + ([lid(R_[-1], mat)] if ends[1] else []); return lying(join(m))


def lifted(m, f, e=.05):
    """A flat sheet laid over a gentle surface y = f(x, z), with the normals of the surface itself."""
    m = m.copy(); x, z = m.P[..., 0], m.P[..., 2]; m.P[..., 1] = f(x, z); n = np.stack([-(f(x + e, z) - f(x - e, z)) / (2 * e), np.ones_like(x), -(f(x, z + e) - f(x, z - e)) / (2 * e)], 2); m.N = n / np.linalg.norm(n, axis=2, keepdims=True); return m


def slat(a, b, n, e, d, mat, S=30.):
    """A bar in an opening: its face from line a up to line b lies e behind the surface, and it is d deep."""
    a, b, i, j = a - n * e, b - n * e, a - n * (e + d), b - n * (e + d); return join([skin([i, a, b, j], mat, S, False)])


def grille(lo, hi, depth, bars, mat, back, wall=None, across=0, w=.42, e=.25, d=None):
    """A barred opening. lo, hi = its lower and upper edge, from left to right as one sees it from outside. bars lie along it, `across` of them stand; w = share of the pitch that a bar takes."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); t = np.gradient(lo, axis=0) + np.gradient(hi, axis=0); n = np.cross(t, hi - lo); n /= np.linalg.norm(n, axis=1, keepdims=True); k = mat if wall is None else wall; i, j = lo - n * depth, hi - n * depth; d = depth * .7 if d is None else d
    m = [skin([i, j], back, 30., False), Mesh([[lo[v], lo[v + 1], i[v + 1], i[v]] for v in range(len(lo) - 1)] + [[j[v], j[v + 1], hi[v + 1], hi[v]] for v in range(len(lo) - 1)] + [[lo[0], i[0], j[0], hi[0]], [i[-1], lo[-1], hi[-1], j[-1]]], None, k, 0, 30.)]
    for v in range(bars): c = (v + 1) / (bars + 1); g = w / (bars + 1) / 2; m.append(slat(lo + (hi - lo) * (c - g), lo + (hi - lo) * (c + g), n, e, d, mat))
    if across:
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(lo, axis=0), axis=1))]; f = lambda p, u: np.array([np.interp(u * run[-1], run, p[:, x]) for x in range(3)])
        for v in range(across):
            c = (v + 1) / (across + 1); g = w / (across + 1) / 2; A, B, N = [f(lo, c - g), f(hi, c - g)], [f(lo, c + g), f(hi, c + g)], f(n, c); m.append(Mesh([[A[0] - N * e, B[0] - N * e, B[1] - N * e, A[1] - N * e], [A[0] - N * (e + d), A[0] - N * e, A[1] - N * e, A[1] - N * (e + d)], [B[0] - N * e, B[0] - N * (e + d), B[1] - N * (e + d), B[1] - N * e]], None, mat, 0, 30.))
    return join(m)


def eye_(r, q, ring=None, glass="lensviolet", h=1., deep=3.):
    """A lens seen along -Y: ring, coated front glass, behind it the dark tube with its steps, a second glass and the stop."""
    a, k, g = I["gunmetal"] if ring is None else ring, I["under"], I["darkglass"]; n = P(q, 20, 12, 6); d = deep
    if q: return join([turn([(r, -.2), (r * .95, h), (r * .82, h)], n, a), turn([(r * .82, h * .8), (0, h)], n, g)])
    return join([turn([(r, -.3), (r, h * .7), (r * .93, h), (r * .84, h), (r * .82, h * .5)], n, a, 30.), turn([(r * .82, h * .5), (r * .74, -d * .35), (r * .56, -d * .4), (r * .52, -d * .8)], n, k, 30.), turn([(r * .53, -d * .8), (r * .25, -d * .62), (0, -d * .58)], n, g, 50.), turn([(r * .82, h * .5), (r * .5, h * .86), (0, h)], n, I[glass], 60.)])


# ---------------------------------------------------------------- printed signs: strokes of ink, no texture
GLYPH = {k: [[tuple(map(float, p.split(","))) for p in s.split()] for s in v.split("|")] for k, v in {
    "A": "0,0 2,6 4,0|.7,2 3.3,2", "B": "0,0 0,6 2.6,6 3.6,5.2 3.6,3.9 2.7,3.2 0,3.2|2.7,3.2 4,2.3 4,1 2.9,0 0,0", "C": "4,4.7 3,6 1,6 0,4.7 0,1.3 1,0 3,0 4,1.3", "D": "0,0 0,6 2.4,6 4,4.6 4,1.4 2.4,0 0,0", "E": "4,0 0,0 0,6 4,6|0,3.1 3.2,3.1", "F": "0,0 0,6 4,6|0,3.1 3.2,3.1",
    "G": "4,4.8 3,6 1,6 0,4.7 0,1.3 1,0 3,0 4,1.2 4,2.8 2.3,2.8", "H": "0,0 0,6|4,0 4,6|0,3.1 4,3.1", "I": "2,0 2,6", "J": "3.4,6 3.4,1.4 2.4,0 1.2,0 .2,1.2", "K": "0,0 0,6|3.8,6 0,2.4|1.4,3.7 4,0", "L": "0,6 0,0 3.7,0", "M": "0,0 0,6 2,2.4 4,6 4,0", "N": "0,0 0,6 4,0 4,6", "O": "1,0 0,1.3 0,4.7 1,6 3,6 4,4.7 4,1.3 3,0 1,0",
    "P": "0,0 0,6 2.8,6 4,5 4,3.7 2.8,2.7 0,2.7", "R": "0,0 0,6 2.8,6 4,5 4,3.8 2.8,2.9 0,2.9|2,2.9 4,0", "S": "3.9,4.9 3,6 1,6 .1,5 .1,3.9 1,3.2 3,2.8 3.9,2.1 3.9,1 3,0 1,0 .1,1.1", "T": "0,6 4,6|2,6 2,0", "U": "0,6 0,1.3 1,0 3,0 4,1.3 4,6", "V": "0,6 2,0 4,6", "W": "0,6 1,0 2,4 3,0 4,6", "X": "0,0 4,6|0,6 4,0", "Y": "0,6 2,3 4,6|2,3 2,0", "Z": "0,6 4,6 0,0 4,0",
    "0": "1,0 0,1.3 0,4.7 1,6 3,6 4,4.7 4,1.3 3,0 1,0", "1": ".9,4.9 2.4,6 2.4,0", "2": ".1,4.8 1,6 3,6 3.9,4.9 3.9,3.8 0,0 4,0", "3": ".1,5 1,6 3,6 3.9,5 3.9,4 3,3.2 1.6,3.2|3,3.2 4,2.3 4,1.1 3,0 1,0 0,1", "4": "3,0 3,6 0,1.8 4,1.8", "5": "3.7,6 .5,6 .2,3.3 1.2,3.9 2.9,3.9 4,2.8 4,1.2 2.9,0 1,0 0,1", "6": "3.5,5.6 2.6,6 1.2,5.6 .1,3.6 0,1.4 1,0 3,0 4,1.2 4,2.5 3,3.6 1,3.6 0,2.4", "7": "0,6 4,6 1.5,0",
    "8": "1,3.3 .2,4.1 .2,5.1 1,6 3,6 3.8,5.1 3.8,4.1 3,3.3 1,3.3 0,2.3 0,1 1,0 3,0 4,1 4,2.3 3,3.3", "9": "4,3.6 3,2.4 1,2.4 0,3.5 0,4.8 1,6 3,6 4,4.6 3.9,2.4 2.8,.4 1.4,0 .5,.4", "/": "0,-.6 4,6.6", ".": "1.8,0 2.2,0", "-": ".7,3 3.3,3", "+": "2,1 2,5|0,3 4,3", ":": "1.8,1 2.2,1|1.8,4.4 2.2,4.4", "%": "0,0 4,6|.4,5.4 1,5.4|3,.6 3.6,.6"}.items()}


def ink(p, w, mat, closed=False):
    """A stroke of width w through points (x, y), looking to +Z at z = 0."""
    p = np.asarray(p, float); p = np.r_[p, p[:1]] if closed else p; d = np.diff(p, axis=0); l = np.hypot(*d.T); p = p[np.r_[True, l > 1e-6]]; d = np.diff(p, axis=0); d /= np.hypot(*d.T)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]; m = np.r_[n[-1:] + n[:1] if closed else n[:1], n[1:] + n[:-1], n[:1] + n[-1:] if closed else n[-1:]]; m /= np.hypot(*m.T)[:, None]; k = np.r_[n, n[-1:]]; m /= np.maximum((m * k).sum(1), .5)[:, None]
    if not closed: p = p.copy(); p[0] -= d[0] * w * .5; p[-1] += d[-1] * w * .5
    a, b = p + m * w / 2, p - m * w / 2; return Mesh([[(*b[i], 0), (*b[i + 1], 0), (*a[i + 1], 0), (*a[i], 0)] for i in range(len(p) - 1)], None, mat, 0, 20.)


def word(t, h, mat, w=.17, anchor=.5, gap=1.7):
    """A line of capitals of height h, looking to +Z, its base at y = 0; anchor 0 begins, .5 centres, 1 ends at x = 0."""
    s = h / 6; x = 0; o = []
    for c in t:
        if c == " ": x += 3.2; continue
        g = GLYPH[c]; l = min(p[0] for r in g for p in r); r = max(p[0] for r in g for p in r); o += [ink([((a - l + x) * s, b * s) for a, b in r_], w * h, mat) for r_ in g]; x += r - l + gap
    return join(o).move(-(x - gap) * s * anchor, 0, 0)
PRINT = .16                                                                       # what is printed on a surface lies this much above it: two steps of the library
def onto(m, up=.2): return m.rx(-90).move(0, up, 0)                                # looking to +Z -> lying, looking up, its head toward -Z




# ================================================================ the drone
# Millimetres from the middle of the body. FH, RH: hinges of the left arms, at the height of the arm's axis; OPEN and SHUT: where an arm points, degrees from ahead toward the left; the right side is the mirror image.
# A front arm swings outward about an upright pin. A rear arm lies lower, with its motor upside down, and turns over by half a turn about a level pin that halves the angle between its two directions:
# it rises over the back of the drone and never comes below the belly, where the hand is. The four arms are level, so both ends of the turn are exact.
FH, FL, FOPEN, FSHUT = np.array([35.5, 5., 55.]), 95., 65., 174.; RH, RL, ROPEN, RSHUT = np.array([35., -8., -62.]), 90., 112., 7.; RAXIS = (ROPEN + RSHUT) / 2
BELLY = -28.; GROUND = -29.2; ROTOR = 15.4; PIN = 7.5; BLADE = 84.5              # the flat underside; what it stands on; middle of a blade above the axis of its arm; pin of a blade from the axis of the motor; blade from its pin
YAW, ROLL, PITCH = np.array([0., -1., 52.]), np.array([0., -14.5, 52.5]), np.array([0., -14.5, 67.5])
def way(d): return np.array([np.sin(np.radians(d)), 0., np.cos(np.radians(d))])
def smooth(*p):
    from scipy.interpolate import PchipInterpolator
    p = np.array(sorted(p), float); f = PchipInterpolator(p[:, 0], p[:, 1]); return lambda z: f(np.clip(z, p[0, 0], p[-1, 0]))


def mount(q, L):
    """End of an arm: base of the motor with its ring for the lamp, and the stator with twelve copper coils. Axis of the motor at z = L."""
    sh, dk, me, n = I["uavshell"], I["uavdark"], I["gunmetal"], P(q, 28, 14, 6, 4); m = []
    if q >= 2: return turn([(12.4, -6.), (12.4, 5.), (0, 5.)] if q == 2 else [(12.4, -6.), (12.4, 14.), (0, 14.)], n, sh, S=50.).move(0, 0, L)
    m.append(turn([(0, -6.4), (8.7, -6.4), (9., -6.1), (11.2, -6.3), (12.1, -5.8), (12.4, -4.8), (12.4, -1.5)] if q == 0 else [(0, -6.4), (11.3, -6.4), (12.4, -5.), (12.4, -1.5)], n, sh)); m.append(turn([(12.4, -1.5), (11.9, -1.45), (11.9, 1.45), (12.4, 1.5)], n, I["lampdark"], 30.)); m.append(turn([(12.4, 1.5), (12.4, 4.2), (12., 5.0), (11.2, 5.1)] if q == 0 else [(12.4, 1.5), (12.4, 4.4), (11.2, 5.1)], n, sh))
    m.append(turn([(11.2, 5.1), (10.8, 5.7), (4., 5.7)] if q == 0 else [(11.2, 5.1), (4, 5.7)], n, me, 30.)); m.append(turn([(4.2, 5.7), (4.2, 12.)], P(q, 12, 8), dk))
    c = rrect(3.1, 4., 1.1, 1)
    for v in range(12 if q == 0 else 6):                                          # the stator: teeth, each with its winding
        w = 12 if q == 0 else 6; a = 360 / w * v; k = 1. if q == 0 else 1.9
        m.append((skin([at_y(c * k_, y_) for y_, k_ in ((6., .82), (7., 1.), (9.9, 1.), (10.9, .72))], I["coil"], 70.) + lid(at_y(c * .72, 10.9), I["coil"]) if q == 0 else box(3.1 * k, 4.9, 4., 0, I["coil"], foot=True).move(0, 6., 0)).move(0, 0, 6.8).ry(a))
        if q == 0: m.append(Mesh([[(-1.8, 6.6, 9.6), (1.8, 6.6, 9.6), (1.8, 10.3, 9.6), (-1.8, 10.3, 9.6)], [(-1.8, 10.3, 9.6), (1.8, 10.3, 9.6), (1.8, 10.3, 8.8), (-1.8, 10.3, 8.8)]], None, me, 0, 30.).ry(a))
    if q == 0: m += [bolt(1.3, 0, kind=4).rz(180).move(5.6 * np.sin(b), -6.4, 5.6 * np.cos(b)) for b in np.radians((60, 180, 300))]
    return join(m).move(0, 0, L)


def tubing(q, z0, z1, w=11., h=8.6):
    """The carbon part of an arm; the weave runs along it."""
    n = P(q, 3, 2, 1, 0); r = rrect(w, h, 2.9, n) if n else rrect(w, h, 0, 0); r = np.r_[r, r[:1]]; run = np.r_[0, np.cumsum(np.hypot(*np.diff(r, axis=0).T))]; k = len(r) - 1; S_ = [z0, z1]
    m = Mesh([[(r[j, 0], -r[j, 1], a), (r[j + 1, 0], -r[j + 1, 1], a), (r[j + 1, 0], -r[j + 1, 1], b), (r[j, 0], -r[j, 1], b)] for a, b in zip(S_[:-1], S_[1:]) for j in range(k)], [[(a * MM, run[j] * MM), (a * MM, run[j + 1] * MM), (b * MM, run[j + 1] * MM), (b * MM, run[j] * MM)] for a, b in zip(S_[:-1], S_[1:]) for j in range(k)], I["carbon"] if q < 2 else I["uavdark"], 0, 50.); return m


def sleeves(q, L, z0, first):
    """What both kinds of arm have in common, from the hinge to the motor: moulded root, collar, carbon tube, moulded end."""
    sh, dk = I["uavshell"], I["uavdark"]
    if q >= 2: return join([limb([(z0, 12., 9.6, 0, 0), (L - 9, 11., 8.6, 0, 0)], sh, 0), mount(q, L)])
    a, b = first, L - 17.; n = P(q, 3, 2); m = [limb([(z0, 13.6, 10.6, 3.4, 0), (a - .5, 12.7, 10.2, 3.4, 0), (a, 12.1, 9.6, 3.1, 0), (a, 11., 8.6, 2.9, 0)] if q == 0 else [(z0, 13.6, 10.6, 3.4, 0), (a, 12.6, 10., 3.2, 0), (a, 11., 8.6, 2.9, 0)], sh, n), tubing(q, a, b)]
    m.append(limb([(b, 11., 8.6, 2.9, 0), (b, 12.1, 9.6, 3.1, 0), (b + .5, 12.7, 10.2, 3.3, 0), (b + 5, 13.6, 10.7, 3.4, 0), (L - 7., 17., 11., 3.6, -.3)] if q == 0 else [(b, 11., 8.6, 2.9, 0), (b, 12.6, 10.1, 3.2, 0), (L - 7., 17., 11., 3.4, -.3)], sh, n))
    if q == 0:
        for z in (a + 1.6, b - 1.6): m.append(limb([(z - .8, 11.0, 8.6, 2.9, 0), (z - .7, 11.7, 9.3, 3.1, 0), (z + .7, 11.7, 9.3, 3.1, 0), (z + .8, 11., 8.6, 2.9, 0)], I["anodised"], n, 30.))
        m += [bolt(1.4, 0).move(0, 5.05, a - 4.6), bolt(1.4, 0, kind=4).rz(180).move(0, -5.05, a - 4.6), bolt(1.2, 0, kind=4).move(0, 5.15, b + 4.)]
    m.append(mount(q, L)); return join(m)


LOD = (3., 9., 30., 260.); SMALL = (3., 9., 30.)
@part("uav_arm_f", LOD)
def arm_front(q):
    """Both front arms are the same piece. Origin on the pin, at the height of the arm's axis; +Z to the motor, +Y up."""
    n = P(q, 24, 14, 6, 4); sh, dk = I["uavshell"], I["uavdark"]
    if q >= 2: return join(([turn([(8.5, -5.5), (8.5, 5.5), (0, 5.5)], n, sh)] if q == 2 else []) + [sleeves(q, FL, 6. if q == 2 else 0., 0)])
    return join([turn([(4.4, -5.6), (7.9, -5.6), (8.5, -5.1), (8.5, 5.1), (7.9, 5.6), (4.4, 5.6)] if q == 0 else [(4.4, -5.6), (8.5, -5.3), (8.5, 5.3), (4.4, 5.6)], n, dk), sleeves(q, FL, 4., 21.)])


def arm_rear(q, s):
    """Left (s = 1) and right rear arm. Origin on the pin at the height of the arm's axis; +Z to the motor, +Y up the axis of the motor, as it is when the arm is out."""
    n = P(q, 24, 14, 6, 4); dk = I["uavdark"]; a = (RAXIS - ROPEN) * s
    if q >= 2: return join(([lying(turn([(8.2, -5.8), (8.2, 5.8), (0, 5.8)], n, dk)).ry(a)] if q == 2 else []) + [sleeves(q, RL, 5. if q == 2 else 0., 0)])
    return join([lying(turn([(5., -5.8), (7.6, -5.8), (8.2, -5.2), (8.2, 5.2), (7.6, 5.8), (6.8, 5.9), (6.6, 5.5), (0, 5.5)] if q == 0 else [(5, -5.8), (8.2, -5.5), (8.2, 5.4), (7.6, 5.8), (0, 5.8)], n, dk)).ry(a), sleeves(q, RL, 4., 21.)])
part("uav_arm_rl", LOD)(lambda q: arm_rear(q, 1)); part("uav_arm_rr", LOD)(lambda q: arm_rear(q, -1))


@part("uav_hub", LOD)
def hub(q):
    """What turns: the bell of the motor and the clamp of the blades. Origin on the axis of the motor at the height of the arm's axis; pins of the blades at z = +-PIN."""
    me, al, dk, bk = I["gunmetal"], I["anodised"], I["uavdark"], I["liner"]; n = P(q, 30, 12, 6)
    if q >= 2: return join([turn([(11.2, 6.9), (11.2, 12.7), (0, 12.7)], n, me), box(9.5, 4.6, 24., 0, dk, foot=True).move(0, 13., 0)])
    m = [turn([(10.2, 6.9), (11., 6.9), (11.2, 7.1), (11.2, 9.0)] if q == 0 else [(10.2, 6.9), (11.2, 6.9), (11.2, 9.)], n, al, 30.), turn([(11.2, 9.), (11.05, 9.15), (11.05, 11.9), (10.5, 12.7), (9.0, 12.8)] if q == 0 else [(11.2, 9.), (11.05, 11.9), (9.7, 12.8), (9., 12.8)], n, me, 30.), turn([(4.4, 12.8), (3.2, 12.8)], n, me), turn([(9.6, 11.8), (10.2, 11.4), (10.2, 6.9)], n, I["under"])]
    r0, r1, w = 4.4, 9.0, 6; k = n // w; A = lambda j, r, y: (r * np.cos(j / n * 2 * np.pi), y, -r * np.sin(j / n * 2 * np.pi))           # six spokes, open between them down to the coils
    for v in range(w):
        a, b = v * k - (.9 if q == 0 else .5), v * k + (.9 if q == 0 else .5); a1, b1 = v * k - (.62 if q == 0 else .4), v * k + (.62 if q == 0 else .4); m.append(Mesh([[A(a, r0, 12.8), A(a1, r1, 12.8), A(b1, r1, 12.8), A(b, r0, 12.8)], [A(a, r0, 11.6), A(a1, r1, 11.6), A(a1, r1, 12.8), A(a, r0, 12.8)], [A(b1, r1, 11.6), A(b, r0, 11.6), A(b, r0, 12.8), A(b1, r1, 12.8)]], None, me, 0, 30.))
    m += [turn([(9.0, 12.8), (9.0, 11.6)], n, me), turn([(4.4, 11.6), (4.4, 12.8)], n, me)]
    e = pill(24.4, 9.6, P(q, 4, 2)).dot([[0, 1], [-1, 0]]); waist = lambda p: np.c_[p[:, 0] * (1 - .13 * np.exp(-(p[:, 1] / 3.2) ** 2)), p[:, 1]]; e = waist(e); s = 1 if q else 2           # clamp: two plates that hold the roots of the blades between them
    m += [pad(e, 1.3, .35, bk, s, 13.), skin([at_y(e * .9, 13.), at_y(e, 13.05)], bk), pad(e, 1.35, .5, bk, s, 16.5), skin([at_y(e, 16.5), at_y(e * .99, 16.5)], bk) if q else plate(e, [], 16.5, bk, False), turn([(3.6, 14.3), (3.6, 16.5)], P(q, 14, 8), bk)]
    for z in (0, PIN, -PIN): m.append((join([turn([(2.35, 17.75), (2.2, 18.15), (1.6, 18.2), (1.5, 17.95), (0, 17.95)], 12, al, 30.), quad((-1.2, 17.97, .22), (1.2, 17.97, .22), (1.2, 17.97, -.22), (-1.2, 17.97, -.22), I["under"]).ry(35 + 50 * (z != 0))]) if z else join([turn([(2.7, 17.75), (2.5, 18.25), (1.4, 18.3)], 12, al, 30.), bolt(1.6, 0).move(0, 18.2, 0)]) if q == 0 else turn([(2.3, 17.8), (2.1, 18.2), (0, 18.2)], 6, al)).move(0, 0, z)); m += [turn([(1.5, 14.3), (1.5, 16.5)], 8, al).move(0, 0, z) for z in (PIN, -PIN)] if q == 0 else []
    return join(m)


CHORD = smooth((0, 8.6), (6, 8.2), (12, 11.6), (20, 16.4), (27, 18.), (40, 17.), (56, 14.), (70, 11.), (79, 8.4), (83, 5.4), (BLADE, 2.)); TWIST = smooth((0, 0), (5, 3), (12, 17), (20, 21.5), (30, 19.5), (45, 15.), (62, 11.), (BLADE, 7.5)); THICK = smooth((0, 2.0), (6, 2.0), (14, 1.9), (25, 1.45), (45, 1.05), (70, .75), (BLADE, .45)); SWEEP = smooth((0, 0), (8, .1), (22, -1.3), (40, -1.5), (60, -.5), (76, 1.0), (BLADE, 4.2))
def blade(q, s):
    """One blade of a propeller that turns to the left (s = 1: its front edge leads toward +X) or to the right. Origin on its pin, in the middle of its thickness; +Z outward, +Y up."""
    st = [0, 4, 7, 9.5, 12, 15, 18.5, 22.5, 27, 33, 40, 48, 57, 66, 75, 79, 82, 83.7, BLADE] if q == 0 else [0, 6, 12, 20, 30, 46, 62, 76, 82, BLADE] if q == 1 else [6, 24, 62, BLADE] if q == 2 else [6, BLADE]; X = [(0, 0), (.06, .62), (.28, 1.), (.62, .72), (1, .06)] if q == 0 else [(0, 0), (.3, 1.), (1, .06)]; dk, pale = I["propblade"], I["proptip"]
    if q >= 2: V = np.array([[(s * (SWEEP(z) + CHORD(z) * (.42 - u)) * np.cos(np.radians(TWIST(z))), CHORD(z) * (.42 - u) * np.sin(np.radians(TWIST(z))), z) for u in (0, 1)] for z in st]); g = Mesh([[V[i, 0], V[i + 1, 0], V[i + 1, 1], V[i, 1]] for i in range(len(st) - 1)], None, dk, 0, 60.); g = g if face_normals(g.P)[0][0, 1] > 0 else g.flipped(); return join([g, g.flipped()])
    def section(z):
        c, h, a = CHORD(z), THICK(z), np.radians(TWIST(z)); k = np.clip((z - 5) / 12., 0, 1); up = [(u, .5 * h * v * (1 + .5 * k) + c * .055 * k * 4 * u * (1 - u) * 1.) for u, v in X]; lo = [(u, -.5 * h * v * (1 - .55 * k) + c * .055 * k * 4 * u * (1 - u)) for u, v in X[-2 if q == 0 else -2:0:-1]]; p = np.array(up + lo); x, y = c * (.42 - p[:, 0]), p[:, 1]
        return np.c_[s * (SWEEP(z) + x * np.cos(a) - y * np.sin(a)), x * np.sin(a) + y * np.cos(a), np.full(len(p), z)]
    V = np.array([section(z) for z in st]); k = V.shape[1]; q_, mt = [], []
    for i in range(len(st) - 1):
        for j in range(k): n = (j + 1) % k; q_.append([V[i, j], V[i, n], V[i + 1, n], V[i + 1, j]]); mt.append(pale if st[i] >= 75 else dk)
    g = Mesh(q_, None, np.array(mt), 0, 42.); c = V.mean(1); f = face_normals(g.P)[0]; o = g.P.mean(1) - np.repeat(c[:-1], k, 0); g = g if (f * o).sum(1).mean() > 0 else g.flipped()
    e = Mesh([[V[-1, 0], V[-1, 1], V[-1, 2], V[-1, k - 1]]] if q else [[V[-1, 0], V[-1, 1], V[-1, 7], V[-1, 7]], [V[-1, 1], V[-1, 2], V[-1, 6], V[-1, 7]], [V[-1, 2], V[-1, 3], V[-1, 5], V[-1, 6]], [V[-1, 3], V[-1, 4], V[-1, 5], V[-1, 5]]], None, pale, 0, 30.); e = e if face_normals(e.P)[0][:, 2].sum() > 0 else e.flipped()
    return join([g, e, turn([(0, -1.02), (4.4, -.9), (4.4, .9), (0, 1.02)], P(q, 14, 8), dk)])        # the eye that sits on the pin
part("uav_blade_l", LOD)(lambda q: blade(q, 1)); part("uav_blade_r", LOD)(lambda q: blade(q, -1))


TOPLINE = smooth((90, 14.5), (77, 17.6), (60, 20.), (30, 22.9), (0, 24.1), (-30, 24.), (-60, 21.8), (-84, 18.2)); SHOULDER = smooth((90, 12.), (70, 12.6), (30, 13.8), (-10, 14.4), (-50, 13.4), (-84, 10.8)); SEAM = 25.
def deck(x, z): return TOPLINE(z) + .5 - .5 * (np.asarray(x) / 21.) ** 2
BUTTON = np.array([0., float(deck(0., -36.)), -36.]); LEDS = [np.array([x, float(deck(x, -19.)), -19.]) for x in (-10.5, -3.5, 3.5, 10.5)]
NOSE = ([(0, 88), (16, 88), (25, 84, 6), (28.2, 62, 16), (29.5, 42, 8), (29.5, SEAM + .35, .7), (0, SEAM + .35)], [(0, 77), (10, 77), (15, 74.5, 4), (18.5, 58, 12), (20.5, 42, 8), (20.9, SEAM + .35, .7), (0, SEAM + .35)])
PACK = ([(0, SEAM - .35), (29.5, SEAM - .35, .7), (29.5, -48), (28, -70, 12), (21.5, -84, 6), (14, -84), (0, -84)], [(0, SEAM - .35), (20.9, SEAM - .35, .7), (21, -48), (19.5, -64, 10), (13.5, -75, 5), (9, -75), (0, -75)])


def shell(q, W, D, open_, holes, mat):
    """One of the two mouldings of the upper side: walls from the outline W up to the shoulder, slanting faces to the outline D of the deck, the deck with its holes. open_(at, n) = runs of cells of the wall that stay free. Returns the mesh and the lower and upper edge of each opening."""
    n = P(q, 5, 2, 1, 1); a, at = arcs(W, n); d, _ = arcs(D, n); A, C = both(a), both(d); N = len(A); z = A[:, 1]; SH, Y = SHOULDER(z), deck(C[:, 0], C[:, 1]); B = inset(A, 1.); mix = lambda t: B + (C - B) * t
    lo, hi = np.full(N, 1.6), SH - 2.2; R_ = [(inset(A, 1.15), 0.), (inset(A, .35), 0.), (A, .45), (A, lo), (A, hi), (inset(A, .3), SH - .7), (B, SH), (mix(.90), SH + (Y - SH) * .88), (mix(.965), Y - .32), (C, Y)] if q == 0 else [(inset(A, .3), 0.), (A, lo), (A, hi), (B, SH), (mix(.93), SH + (Y - SH) * .9), (C, Y)] if q == 1 else [(A, 0.), (B, SH), (C, Y)]
    V = np.array([at_y(p, y) for p, y in R_]); row = 3 if q == 0 else 1; free = set(); edges = []
    for i, j in open_(at, n, N) if q < 2 else ():
        k = np.arange(i, j + 1) % N; free |= set(k[:-1]); edges.append((V[row][k], V[row + 1][k]))
    m = [skin(V, lambda i, j: None if i == row and j in free else mat, 38.), lifted(plate(V[-1][:, [0, 2]], holes, 0, mat), deck)]; m[0].M[m[0].P[:, :, 1].max(1) < .1] = I["uavdark"]; return join(m), edges


def lower(z, y):
    """How the outline of the lower shell moves with the height: a slanting front, and a tail that rises."""
    t = np.clip((-15. - y) / 13., 0, 1); f = np.clip((z - 20) / 22, 0, 1); f = f * f * (3 - 2 * f); return np.where(z < -56, -56 + (z + 56) * (1 - .34 * t), z + f * (y + 15) / 13 * 2)
KEEL = [(0, 42), (20, 42), (29.5, 42, 5), (29.5, 11), (29.5, -15), (29.5, -44), (27.5, -66, 20), (22, -84, 6), (12, -84), (0, -84)]


@part("uav_body", LOD, near=1)
def body(q):
    """The drone without what moves and shines. The hand belongs under the flat of the belly, y = BELLY, between z = -42 and 36."""
    sh, dk, bk, rub, gl, me = (I[k] for k in ("uavshell", "uavdark", "under", "softrubber", "darkglass", "gunmetal")); m = []
    if q >= 2:
        for W, D in (NOSE, PACK): m.append(shell(q, W, D, None, [], sh)[0])
        a = both(arcs(KEEL, 1)[0]) if q == 2 else both([(0, 42), (29.5, 42), (29.5, -44), (22, -84), (0, -84)]); r = [np.c_[p[:, 0], np.full(len(p), y), lower(p[:, 1], y)] for p, y in ((inset(a, 1.5), BELLY), (a, -26.), (a, 0.))]; m += [skin(r, dk), lid(r[0], dk, False), plate(inset(both(arcs(NOSE[0], 1)[0]), 1), [], 0, dk, False)]
        if q == 2: m += [quad((-16, 2, 88.4), (16, 2, 88.4), (16, 10, 88.4), (-16, 10, 88.4), gl)] + [turn([(9, -3.9), (9, 13.7), (0, 13.7)], 6, sh).move(s * FH[0], 0, FH[2]) for s in (1, -1)]
        return join(m)
    # ---- the nose, with the glass of its two eyes, and the battery with its vents, button and lamps
    slots = [pill(10, 2.1, P(q, 3, 1), (x, z)) for x in (-9, 9) for z in (33.5, 38, 42.5, 47)]; top, e = shell(q, *NOSE, lambda at, n, N: [(N - at[2] - n, N + at[2] + n)], slots, sh); m.append(top); m.append(grille(*e[0], .5, 0, sh, gl, dk))
    for x in (-10.4, 10.4): m.append(lying(eye_(3.7, q)).move(x, 5.9, 87.6))
    if q == 0: m += [lying(turn([(1.3, 0), (1.2, .25), (0, .25)], 10, I["lampdark"])).move(x, 5.9, 87.5) for x in (-3., 3.)]
    for s in slots: y = float(deck(s[:, 0].mean(), s[:, 1].mean())); m.append(well(s, 3., dk, bk, y - .02, .2))
    but, leds = circle(6.7, P(q, 28, 12), BUTTON[[0, 2]]), [pill(4.4, 1.9, P(q, 3, 1), p[[0, 2]]) for p in LEDS]
    top, e = shell(q, *PACK, lambda at, n, N: [(at[2], at[3] + n), (N - at[3] - n, N - at[2]), (at[5], N - at[5])], [but] + leds, sh); m.append(top); m.append(well(but, 2.2, dk, bk, BUTTON[1] - .03)); m += [well(l, .8, dk, I["lampdark"], p[1] - .02) for l, p in zip(leds, LEDS)]
    for k in (0, 1): m.append(grille(*e[k], 3.2, 0, sh, bk, dk, P(q, 9, 5), .46, .3))
    m.append(grille(*e[2], 3.5, P(q, 3, 2), sh, bk, dk, 0, .42, .3))
    a = [(29.5 - .9, .2), (29.5 - .9, SHOULDER(SEAM) - .6), (20.6, TOPLINE(SEAM) - 1.), (0, TOPLINE(SEAM) - .5)]; a = a + [(-x, y) for x, y in a[-2::-1]]; m.append(Mesh([[(x0, y0, SEAM + .8), (x0, y0, SEAM - .8), (x1, y1, SEAM - .8), (x1, y1, SEAM + .8)] for (x0, y0), (x1, y1) in zip(a[:-1], a[1:])], None, bk, 0, 40.))
    if q == 0:
        for s in (1, -1): m.append(aside(join([pad(rrect(6.4, 17, 1.8, 2), .9, .35, dk, 1, foot=.2)] + [box(4.6, .45, .8, 0, dk, foot=True).move(0, .85, z) for z in np.arange(-5, 5.1, 2.)]), s).move(s * 29.5, 7.2, -14))
        m += [lifted(onto(word("ON/OFF", 2.0, I["ink"]), 0).ry(180).move(0, 0, -46.8), lambda x, z: deck(x, z) + PRINT), lifted(onto(word("PUSH TO RELEASE", 1.3, I["inkdim"], .16), 0).ry(180).move(0, 0, 18.5), lambda x, z: deck(x, z) + PRINT)]
        m += [bolt(1.4, 0).move(x, float(deck(x, 68.)) - .05, 68) for x in (-11, 11)]
    # ---- the lower shell and its flat belly
    n = P(q, 5, 2); a, at = arcs(KEEL, n); a = both(a); N = len(a); lv = [(1.9, BELLY), (.55, BELLY + .55), (0, BELLY + 1.8), (0, -21.), (0, -9.5), (0, -2.9), (.35, -2.4), (1.2, -2.4)] if q == 0 else [(1.9, BELLY), (0, BELLY + 1.6), (0, -21.), (0, -9.5), (0, -2.5), (1.2, -2.4)]
    V = np.array([np.c_[p[:, 0], np.full(N, y), lower(p[:, 1], y)] for p, y in ((inset(a, i), y) for i, y in lv)]); row = 3 if q == 0 else 2; L, R_ = at[3], N - at[4]; side = lambda j: min(j, N - 1 - j); tail = at[8]
    m.append(skin(V, lambda i, j: None if i == row and (j in (L, R_) or side(j) >= tail) else dk if i < row else sh, 38.)); m += [grille(V[row][[j, j + 1]], V[row + 1][[j, j + 1]], 4., 0, sh, I["uavdark"], dk, P(q, 9, 5), .40, .3) for j in (L, R_)]
    k = np.arange(tail, N - tail + 1); lo, hi = V[row][k], V[row + 1][k]; h = circle(1, 1); usb = pill(9.4, 3.4, P(q, 4, 2), (0, -15.)); fr = np.r_[lo[:, [0, 1]], hi[::-1][:, [0, 1]]]; zz = lambda y: np.interp(y, [-21., -15.], [lo[0, 2], -84.])         # the port in the tail
    m.append(plate(ccw(np.c_[fr[:, 0], fr[:, 1]]), [usb], 0, sh).rx(-90).warp(lambda p: np.c_[p[:, :2], np.interp(p[:, 1], [-21., -9.5], [lo[0, 2], hi[0, 2]])])); m.append(join([skin([at_y(usb, -4.), at_y(usb, .35), at_y(inset(usb, -.55), .35), at_y(inset(usb, -.55), -.4)], I["anodised"]).flipped(), plate(usb, [], -4., bk), box(6.4, 3.2, .75, 0, bk).move(0, -4, -15.)]).rx(-90).move(0, 0, np.interp(-15., [-21., -9.5], [lo[0, 2], hi[0, 2]])))
    win, sink = rrect(47, 17, 3, P(q, 4, 2), (0, 21)), rrect(38, 14, 2, P(q, 3, 1), (0, -57)); screws = [(x, z) for x in (-24, 24) for z in (33.6,)] + [(x, z) for x in (-22, 22) for z in (-45.5,)]; holes = [win, sink] + ([circle(1.9, 12, c) for c in screws] if q == 0 else [])
    f = lambda m_: m_.rz(180).move(0, BELLY, 0); fl = lambda p: ccw(np.c_[-p[:, 0], p[:, 1]]); B = [m_ for m_ in (plate(fl(V[0][:, [0, 2]]), [fl(h) for h in holes], 0, dk), well(fl(win), .3, bk, gl), well(fl(sink), 4.2, dk, bk))]                       # built looking up, then turned over
    B += [box(1.1, 3.4, 13.4, 0, me, foot=True).move(x, -4.2, -57) for x in np.linspace(-15.5, 15.5, P(q, 11, 6))]; B += [join([turn([(3.5, -.3), (3.4, -.02), (2.7, -.02), (2.5, -.2)], P(q, 18, 8), me), turn([(2.5, -.2), (1.2, -.1), (0, -.08)], P(q, 18, 8), I["lampdark"], 60.)]).move(x, 0, 21) for x in (-15.5, 15.5)]
    B += [pad(pill(52, 5, P(q, 5, 2)).dot([[0, 1], [-1, 0]]) + [x, -13], 1.2, .5, rub, P(q, 2, 1)) for x in (-22.6, 22.6)]
    if q == 0:
        B += [join([well(circle(1.9, 12), .9, bk), bolt(1.75, 0, kind=4).move(0, -.95, 0)]).move(x, 0, z) for x, z in screws] + [turn([(1.7, -.3), (1.7, -.05), (1.35, -.05), (1.3, -.22), (0, -.22)], 14, I["uavdark"]).move(x, 0, 21) for x in (-5.2, 5.2)] + [turn([(2.3, -.3), (2.3, -.02), (1.9, -.02), (1.5, -.15), (0, -.12)], 16, I["uavpale"]).move(0, 0, 21)]
        B += [onto(word(t, h_, I["inkdim"], w_), PRINT).move(0, 0, z) for t, h_, z, w_ in (("KEEP HANDS CLEAR", 1.7, -17.4, .15), ("OF PROPELLERS", 1.7, -14.4, .15), ("15.4 V 3500 MAH", 1.7, -8.5, .15))]
    m.append(f(join(B))); band = V[-1][:, [0, 2]]; m.append(skin([at_y(band, -2.6), at_y(band, .2)], lambda i, j: I["lampdark"] if band[j][1] < 40 else dk, 40.))
    # ---- underside of the nose, seats of the hinges
    lip = inset(both(arcs(NOSE[0], n)[0]), 1.15); m.append(plate(lip, [], .02, dk, False)); m.append(turn([(6.5, -.9), (8.1, -.9), (8.6, .1)], P(q, 24, 12), dk).move(YAW[0], 0, YAW[2])); m += [turn([(0, -1.5), (1.9, -1.5), (2.3, -.9), (2.3, .1)], P(q, 12, 6), rub).move(x, 0, z) for x in (-12.8, 12.8) for z in ((48, 66) if q == 0 else (57,))]
    for s in (1, -1):
        c = circle(9.2, P(q, 24, 12), (s * FH[0], FH[2])); up = hull(c, [(s * 19, 69), (s * 19, 41)]); dn = hull(c, [(s * 18, 66), (s * 18, 44)])
        m += [pad(up, 2.9, .8, sh, P(q, 2, 1), 10.8), lid(at_y(up, 10.8), dk, False), pad(dn, 3.1, .01, dk, 1, -3.9), lid(at_y(inset(dn, .6), -4.4), dk, False), skin([at_y(inset(dn, .6), -4.4), at_y(dn, -3.9)], dk)]
        pin = [turn([(4.2, 0), (3.9, .5), (3.0, .5), (2.9, .2)], P(q, 18, 10), I["anodised"])] + ([bolt(2.8, 0)] if q == 0 else [turn([(2.9, .3), (0, .3)], 10, me)]); m += [join(pin).move(s * FH[0], 13.65, FH[2]), join(pin).rz(180).move(s * FH[0], -4.35, FH[2])]
        m.append(lying(turn([(9.4, -15), (9.4, -7.2), (8.7, -6.3), (0, -6.4)] if q == 0 else [(9.4, -15), (9.4, -7), (8.6, -6.3), (0, -6.3)], P(q, 26, 14), sh)).ry(s * RAXIS).move(s * RH[0], RH[1], RH[2])); m.append(lying(turn([(8.55, -6.4), (8.55, -5.9), (7.6, -5.9)], P(q, 26, 14), I["anodised"])).ry(s * RAXIS).move(s * RH[0], RH[1], RH[2]))
    return join(m)


# ---- three axes for the camera, each frame hanging in the one before: yaw about Y (origin YAW), roll about Z (origin ROLL), pitch about X (origin PITCH)
@part("uav_gim_yaw", LOD)
def gim_yaw(q):
    """Fixed to the nose by the yaw motor; carries the roll motor behind the camera. Origin on the yaw axis at the underside of the nose."""
    me, al, dk = I["gunmetal"], I["anodised"], I["uavdark"]; n = P(q, 24, 12, 6); r = ROLL - YAW
    if q >= 2: return join([box(9, 14, 2.4, 0, me).move(0, -16, -6.2)])
    m = [turn([(0, -3.), (5.6, -3.), (6.1, -2.5), (6.1, 0.)], n, al)]; a = fillet([(0, -3.6, 3.), (0, -3.6, -6.), (0, -16.5, -6.)], 2.6, P(q, 5, 2)); d = np.gradient(a, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); up = np.cross(d, [1, 0, 0]); w = 4.4
    R_ = [np.array([p + u * t + np.array([x, 0, 0]) for x, t in ((-w, -.9), (w, -.9), (w, .9), (-w, .9))]) for p, u in zip(a, up)]; g = skin(R_, me, 35.); m += [g if (face_normals(g.P)[0] * (g.P.mean(1) - np.repeat(a[:-1] + np.diff(a, axis=0) / 2, 4, 0))).sum(1).mean() > 0 else g.flipped()]
    e = [lid(np.array(R_[0]), me), lid(np.array(R_[-1]), me)]; m += [x if (face_normals(x.P)[0][0] @ v) > 0 else x.flipped() for x, v in zip(e, ((0, 0, 1), (0, -1, 0)))]
    m.append(lying(turn([(0, -7.2), (6.4, -7.2), (6.8, -6.8), (6.8, -3.4), (6.2, -3.1), (0, -3.1)] if q == 0 else [(0, -7.2), (6.8, -7), (6.8, -3.3), (0, -3.1)], n, al, 30.)).move(0, r[1], r[2] - 0.))
    if q == 0: m += [bolt(1.1, 0, kind=4).rz(180).move(x, -4.5, 0) for x in (-2.6, 2.6)] + [bolt(1.1, 0, kind=4).rx(-90).move(x, -9., -6.95) for x in (-2.6, 2.6)] + [tube(spline([(4., -1.2, -3.), (6.2, -5., -5.), (6., -10, -5.2), (4., -13, -4.6)], 4), .55, 5, I["under"], cap=False)]
    return join(m)


@part("uav_gim_roll", LOD)
def gim_roll(q):
    """Turned by the roll motor; one arm goes round the right side of the camera to the pitch motor. Origin on the roll axis."""
    me, al = I["gunmetal"], I["anodised"]; n = P(q, 24, 12, 6); f = PITCH[2] - ROLL[2]
    if q >= 2: return join([box(2.6, 8, 19, 0, me).move(-14.4, -4, 7)])
    m = [lying(turn([(6.5, -2.9), (6.5, -1.4), (6., -1.), (0, -1.)] if q == 0 else [(6.5, -2.9), (6.5, -1.2), (0, -1.)], n, me))]
    a = fillet([(3., 0, -1.4), (-14.6, 0, -1.4), (-14.6, 0, f)], 4., P(q, 6, 3)); d = np.gradient(a, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); si = np.cross(d, [0, 1, 0]); h = np.interp(np.linspace(0, 1, len(a)), [0, .5, 1], [4.6, 3.6, 4.4]); b = .5 if q == 0 else 0
    R_ = [np.array([p + s_ * x + np.array([0, y * k / 4., 0]) for x, y in (((-1.2 + b, -4), (1.2 - b, -4), (1.2, -4 + b), (1.2, 4 - b), (1.2 - b, 4), (-1.2 + b, 4), (-1.2, 4 - b), (-1.2, -4 + b)) if b else ((-1.2, -4), (1.2, -4), (1.2, 4), (-1.2, 4)))]) for p, s_, k in zip(a, si, h)]; k = len(R_[0]); g = skin(R_, me, 35.)
    m += [g if (face_normals(g.P)[0] * (g.P.mean(1) - np.repeat((a[:-1] + a[1:]) / 2, k, 0))).sum(1).mean() > 0 else g.flipped()]; e = lid(R_[0], me); m.append(e if face_normals(e.P)[0][0, 0] > 0 else e.flipped())
    m.append(aside(turn([(0, 12.4), (6.5, 12.5), (6.6, 16.3), (6., 17.), (4.2, 17.15), (4., 16.8), (0, 16.8)] if q == 0 else [(0, 12.4), (6.6, 12.5), (6.6, 16.6), (0, 17.)], n, al, 30.), -1).move(0, 0, f))
    if q == 0: m += [aside(bolt(1.2, 0, kind=4).move(0, 16.8, 0), -1).move(0, 0, f)]
    return join(m)


CAM = (22.5, 19.4)                                                                # width and height of the camera
@part("uav_gimbal", LOD)
def camera(q):
    """The camera itself, on the pitch axis (origin in its middle), looking along +Z. Lens on the axis, its front glass at z = 13.2."""
    sh, dk, bk, gl, al, me = (I[k] for k in ("uavshell", "uavdark", "under", "darkglass", "anodised", "gunmetal")); w, h = CAM; n = P(q, 5, 2, 0)
    if q >= 2: return join([box(w, h, 18, 0, sh).move(0, -h / 2, 0), lying(turn([(7.4, 8.8), (7., 13.), (0, 13.)], 8 if q == 2 else 5, gl))])
    s = lambda z, d, r: (z, w - 2 * d, h - 2 * d, r, 0.); m = [limb([s(-8.6, 1.4, 3.6), s(-8.2, .5, 4.4), s(-7.4, 0, 4.8), s(6.2, 0, 4.8), s(6.9, .25, 4.6), s(6.9, .75, 4.2)] if q == 0 else [s(-8.6, 1.2, 3.6), s(-7.6, 0, 4.8), s(6.9, .1, 4.6)], sh, n), limb([s(6.9, .75, 4.2), s(8.6, .75, 4.2), s(9., 1.2, 3.8)] if q == 0 else [s(6.9, .75, 4.2), s(9., 1., 4.)], dk, n), lying(plate(rrect(w - 2.4, h - 2.4, 3.8, n) if q == 0 else rrect(w - 2., h - 2., 4., n), [circle(7.6, P(q, 28, 14))], 9., gl)), lying(lid(at_y(rrect(w - 2.8, h - 2.8, 3.6, n), -8.6), dk, False))]
    z = 13.2
    if q == 0:
        m.append(lying(join([turn([(7.6, 9.), (7.6, 9.6), (7.35, 9.9), (7.35, 11.)], 28, al, 30.), turn([(7.35, 11.), (7.1, 11.1), (7.1, 12.6), (6.8, 12.9), (6.3, 12.9), (6.0, 12.3)], 28, me, 30.), turn([(6.0, 12.3), (5.5, 11.0), (4.7, 10.9), (4.65, 10.1), (3.8, 10.), (3.75, 9.3)], 28, bk, 30.), turn([(3.75, 9.3), (2.2, 9.9), (0, 10.1)], 28, gl, 60.), turn([(5.2, 11.05), (4.9, 11.05)], 28, al), turn([(6.05, 12.3), (4.2, 12.95), (2., 13.2), (0, 13.25)], 28, I["lensviolet"], 60.)])))
        m += [lying(box(1., 1.4, .5, 0, me, foot=True).move(0, 9.2, 7.5)).rz(a) for a in range(0, 360, 24)]
        m += [aside(join([turn([(6.2, 0), (6.1, .6), (3., .8), (2.8, .5), (0, .5)], 24, dk, 30.), bolt(1.2, 0, kind=4).move(0, .5, 0)]), 1).move(w / 2 - .1, 0, 0)]
        m += [Mesh([[(-6.7, y, -9.7), (6.7, y, -9.7), (6.7, y - .3, -8.5), (-6.7, y - .3, -8.5)], [(-6.7, y + 1.2, -8.5), (6.7, y + 1.2, -8.5), (6.7, y + .9, -9.7), (-6.7, y + .9, -9.7)], [(6.7, y, -9.7), (-6.7, y, -9.7), (-6.7, y + .9, -9.7), (6.7, y + .9, -9.7)]], None, dk, 0, 30.) for y in (-6.6, -4.2, -1.8, .6, 3., 5.4)]; m += [word("4K", 1.7, I["inkdim"]).move(7.4, -7.3, 9.05).ry(0)]
        m.append(lying(turn([(1.1, 0), (1.1, .12), (.95, .12), (.9, 0), (0, 0)], 12, dk)).move(*DOT))
    else: m += [lying(join([turn([(7.6, 9.), (7.35, 11.), (7.1, 12.8), (6.2, 12.9)], 18, me, 30.), turn([(6.2, 12.6), (3.6, 13.1), (0, 13.2)], 18, gl, 50.)]))]
    return join(m)
DOT = np.array([-8.3, 6.6, 9.])                                                   # the little lamp beside the lens


@part("uav_dot", SMALL)
def dot(q): return lying(turn([(.88, .02), (.8, .22), (.45, .34), (0, .38)] if q == 0 else [(.9, .02), (.6, .3), (0, .3)], P(q, 12, 6, 4), I["glowwhite"]))


@part("uav_cap", LOD)
def cap(q):
    """The smoked cover that keeps the camera safe in a bag: a tub under the nose, open above and behind, where the body closes it. Same frame as the body; it comes off forward and down."""
    n = P(q, 5, 3, 1); g, dk = I["smoke"], I["uavdark"]; z0, z1 = 45.8, 84.6
    o = lambda h, d, i=0.: arcs([(-h + i, z0), (-h + i, z1 - d - i, max(9. - d * .4 - i, 1.)), (h - i, z1 - d - i, max(9. - d * .4 - i, 1.)), (h - i, z0)], n)[0]
    lv = [(9.5, 8.5, -27.4), (13.5, 5., -27.), (17., 2.2, -25.2), (19., .8, -22.), (20., .1, -17.), (20.2, 0, -11.), (19.6, 0, -6.6), (17.4, 0, -4.7), (17.2, 0, -2.6)] if q == 0 else [(10, 8., -27.4), (17., 2.2, -25.2), (20., 0, -16.), (19.8, 0, -6.6), (17.2, 0, -4.6), (17.2, 0, -.6)] if q == 1 else [(14, 4, -27), (20, 0, -16), (17.2, 0, -.6)]
    m = [skin([at_y(o(h, d), y) for h, d, y in lv], g, 60., False), plate(ccw(o(*lv[0][:2])), [], lv[0][2], g, False)]
    if q < 2: m += [skin([at_y(o(h, d, .9), y + (.8 if y < -20 else 0)) for h, d, y in lv], g, 60., False).flipped(), plate(ccw(o(*lv[0][:2], .9)), [], lv[0][2] + .8, g)]
    if q == 0: m += [skin([at_y(o(17.2, 0, i), y) for i, y in ((1., -.6), (1., -2.9), (-.35, -2.9), (-.35, -.6), (1., -.6))], dk, 30., False), box(12, 2.2, 1.6, .5, I["softrubber"]).move(0, -2.9, z1 + .8)] + [box(1.2, 1.4, .5, 0, I["softrubber"]).move(x, -2.5, z1 + 1.7) for x in (-3.6, -1.8, 0, 1.8, 3.6)]
    return join(m)


# ---- button and lamps: each a part, so that it can be pressed or lit
@part("uav_power", SMALL)
def power(q):
    """Origin in the middle of its top face, which lies level with the deck at BUTTON; it goes down by 1 mm."""
    dk = I["uavdark"]; n = P(q, 28, 12, 6); m = [turn([(6.35, -2.2), (6.35, -.5), (5.9, 0.), (0, .12)] if q == 0 else [(6.35, -2), (6., 0), (0, .1)], n, dk, 30.)]
    if q == 0: a = np.radians(np.linspace(35, 325, 17)); m += [onto(ink(np.c_[np.sin(a), np.cos(a)] * 2.6, .42, I["ink"]), .16).ry(180), onto(ink([(0, 1.1), (0, 3.2)], .42, I["ink"]), .17).ry(180)]
    return join(m)


@part("uav_led", SMALL)
def led(q):
    """One of the four lamps in a row, on the battery and on the controller. Origin in the middle of its slot, level with the face."""
    return pad(pill(4., 1.5, P(q, 4, 2, 1)), .55, .25, I["glowwhite"], 1, -.55)


@part("uav_strip", LOD)
def strip(q):
    """A line of light 84 mm long in the joint between the two shells, looking to +X. Origin in its middle on the face of the joint; for the right side turned by half a turn."""
    y = [(-.8, 0), (-.55, .55), (.55, .55), (.8, 0)] if q == 0 else [(-.8, .4), (.8, .4)]; z = [42, 41, -41, -42] if q == 0 else [42, -42]; f = lambda a: 1. if abs(a) < 41.5 else .25
    return Mesh([[(y[i][1] * f(z[k]), y[i][0], z[k]), (y[i][1] * f(z[k + 1]), y[i][0], z[k + 1]), (y[i + 1][1] * f(z[k + 1]), y[i + 1][0], z[k + 1]), (y[i + 1][1] * f(z[k]), y[i + 1][0], z[k])] for k in range(len(z) - 1) for i in range(len(y) - 1)], None, I["glowcyan"], 0, 40.)


def lamp(q, mat):
    """The lit ring segment on the end of an arm. Origin on the axis of the motor at the height of the arm's axis; its middle looks along +Z, away from the body."""
    n = P(q, 22, 10, 5); a = np.radians(np.linspace(-104, 104, n + 1)); y = [(-1.25, 11.95), (-1., 12.32), (1., 12.32), (1.25, 11.95)] if q == 0 else [(-1.2, 12.3), (1.2, 12.3)]; A = lambda i, t: (y[i][1] * np.sin(t), y[i][0], y[i][1] * np.cos(t))
    return Mesh([[A(i, a[k]), A(i, a[k + 1]), A(i + 1, a[k + 1]), A(i + 1, a[k])] for k in range(n) for i in range(len(y) - 1)], None, mat, 0, 50.)
part("uav_lamp_f", LOD)(lambda q: lamp(q, I["glowwhite"])); part("uav_lamp_r", LOD)(lambda q: lamp(q, I["glowred"]))


@part("uav_blur", (400.,), near=0)
def blur(q):
    """A fast propeller: a thin veil with two soft bows of shadow, seen from above and below. Origin on the axis of the motor at the height of the blades. The first map coordinate says how much one sees through (materials.py uavblur, FRAG_THIN: the veil is as dense as 1 - smoothstep(1, 1.02))."""
    n, R = 40, PIN + BLADE; rr = [4., 14., 34., 60., 80., R - 3., R]; ring_ = [0., .055, .075, .06, .055, .07, 0.]; t = np.linspace(0, 1, 200); al = 1 - t * t * (3 - 2 * t); u = lambda d: 1. + .02 * np.interp(-d, -al, t); q_, w = [], []
    def dens(i, a): b = np.cos(2 * a - rr[i] / R * 1.1) ** 2; return ring_[i] * (.65 + 1.5 * b ** 4)
    for i in range(len(rr) - 1):
        for k in range(n):
            a = np.array([k, k + 1]) / n * 2 * np.pi; c = [(i, a[0]), (i, a[1]), (i + 1, a[1]), (i + 1, a[0])]; q_.append([(rr[v] * np.sin(x), 0, rr[v] * np.cos(x)) for v, x in c]); w.append([(u(dens(v, x)), 0.) for v, x in c])
    m = Mesh(q_, w, I["uavblur"], 0, 30.); m = m if face_normals(m.P)[0][0, 1] > 0 else m.flipped(); return join([m, m.flipped()])


# ================================================================ its controller
# Millimetres from the middle of the case, which lies flat: the screen looks up (+Y), the aerials are on the far edge (+Z), whoever holds it is on the side of -Z and has the left hand at +X.
FACE = 11.; DISPLAY = (114., 64.1, 0., -8.); STICK = np.array([75., 0., 15.]); ROUND = np.array([75., FACE, -13.]); LIGHTS = np.array([73.6, FACE, -27.]); DIAL = np.array([66., 2.4, 44.2]); AERIAL = np.array([44.5, 2.6, 45.4]); NOTCH = 12.5
def rim(n, d=0.): return arcs([(0, 51.4 - d), (50.4, 51.4 - d, 2.4), (51.6, 52, 5.), (84, 48.5, 17), (94.5, 10, 45), (91, -30, 30), (75, -58, 22), (28, -58), (0, -58)], n)[0]
def shoulder(deg=40.):
    """Where the far left corner of the case looks `deg` to the left of ahead: the place of a release button and the way it looks."""
    p = rim(24); e = np.diff(p, axis=0); a = np.degrees(np.arctan2(-e[:, 1], e[:, 0])); k = np.flatnonzero((p[:-1, 0] > 60) & (p[:-1, 1] > 20)); i = k[np.argmin(np.abs(a[k] - deg))]; c = (p[i] + p[i + 1]) / 2; return np.array([c[0], 2.4, c[1]]), way(deg)
def facing(m, d, at): return m.rx(90).ry(np.degrees(np.arctan2(d[0], d[2]))).move(*at)             # what looks up -> looks along the level direction d
def label(t, h, x, z, mat, w=.16, up=FACE): return onto(word(t, h, mat, w), 0).ry(180).move(x, up + PRINT, z)                        # to be read by whoever holds it


@part("uav_remote", LOD, near=1)
def remote(q):
    """Case of the controller. Free places for what moves: sticks, two round buttons, two dials, two releases, two aerials, four lamps. The picture of its screen: see DISPLAY."""
    sh, dk, bk, rub, gl, al, me, iw, idim = (I[k] for k in ("uavshell", "uavdark", "under", "softrubber", "darkglass", "anodised", "gunmetal", "ink", "inkdim")); m = []
    if q >= 2:
        a = both(rim(1)); w, h, cx, cz = DISPLAY; g = rrect(w + 7, h + 9.6, 5, 1, (cx, cz)); m = [skin([at_y(inset(a, i), y) for i, y in ((5, -15), (0, -4), (0, 7), (4, FACE))] if q == 2 else [at_y(inset(a, i), y) for i, y in ((3, -15), (0, FACE))], sh), lid(at_y(inset(a, 5 if q == 2 else 3), -15), dk, False), plate(inset(a, 4) if q == 2 else a, [g], FACE, sh), lid(at_y(inset(g, -3), FACE - 1.4), gl)]                # the picture lies in the opening, whatever the distance
        return join(m + ([box(30, 13, 66, 0, rub).move(s * 74, -26, -14) for s in (1, -1)] if q == 2 else []))
    n = P(q, 5, 2); a0, a1 = both(rim(n)), both(rim(n, NOTCH)); r = lambda a, i, y: at_y(inset(a, i) if i else a, y)
    lo = [(11, -15.6), (6.5, -15.1), (3., -13.2), (1., -9.6), (.1, -5.4), (0, -3.4)] if q == 0 else [(9, -15.6), (3., -13.4), (0, -5.)]; m.append(skin([r(a0, *v) for v in lo], dk, 45.)); vents = [pill(44, 2.1, P(q, 3, 1), (0, z)) for z in (-9, -4.8, -.6, 3.6)]
    fl = lambda p: ccw(np.c_[-p[:, 0], p[:, 1]]); m.append(join([plate(fl(r(a0, *lo[0])[:, [0, 2]]), vents, 0, dk)] + [well(v, 2.6, bk, bk) for v in vents]).rz(180).move(0, lo[0][1], 0))
    m.append(skin([r(a0, *lo[-1]), r(a0, .8, -3.2), r(a0, .8, -2.4), r(a0, 0, -2.2)], bk, 30.) if q == 0 else skin([r(a0, *lo[-1]), r(a0, 0, -2.2)], dk)); hi = [(0, 6.), (.35, 8.2), (1.5, 10.), (2.9, 10.8), (4.4, FACE)] if q == 0 else [(0, 7.), (1.5, 10.), (4.4, FACE)]
    m += [skin([r(a0, 0, -2.2), r(a0, 0, -1.4)], sh), skin([r(a0, 0, -1.4), r(a1, 0, -1.4)], dk, 30.), skin([r(a1, 0, -1.4)] + [r(a1, *v) for v in hi], sh, 45.)]
    # ---- the face: glass of the screen, bowls of the sticks, round buttons, lamps, slits of the loudspeakers
    w, h, cx, cz = DISPLAY; g = rrect(w + 7, h + 9.6, 5, P(q, 6, 2), (cx, cz)); holes = [g]; X = (1, -1)
    for s in X:
        for c, e in ((circle(11.8, P(q, 32, 14), (s * STICK[0], STICK[2])), 1.1), (circle(5.7, P(q, 24, 12), (s * ROUND[0], ROUND[2])), 1.3)): holes.append(inset(c, -e)); m.append(collar(c, e, FACE, sh))
    lamps = [pill(4.4, 1.9, P(q, 3, 1), (-LIGHTS[0] + k * 2.7, LIGHTS[2])) for k in (-3, -1, 1, 3)]; slits = [pill(l, 1.7, P(q, 3, 1), (s * x, z)) for s in X for l, x, z in ((16, 73, -35.4), (13.6, 71.8, -39.), (10.6, 70.3, -42.6))]; m.append(plate(r(a1, *hi[-1])[:, [0, 2]], holes + lamps + slits, FACE, sh))
    m.append(well(g, .35, bk, gl, FACE)); m += [well(l, .8, dk, I["lampdark"], FACE) for l in lamps] + [well(l, 2.4, dk, bk, FACE) for l in slits]
    for s in X:
        m.append(well(circle(5.7, P(q, 24, 12), (s * ROUND[0], ROUND[2])), 2.2, dk, bk, FACE)); b = [(11.9, FACE), (11.6, 11.75), (10.9, 12.), (10.3, 11.3), (9.3, 7.5), (8.4, 4.4), (8.1, 1.)] if q == 0 else [(11.8, FACE), (11.3, 11.9), (10.2, 11.2), (8.4, 4.)]; m.append(turn(b, P(q, 36, 16), dk).move(s * STICK[0], 0, STICK[2]))
        if q == 0: m.append(turn([(12., 10.98), (11.8, 11.3)], 36, al).move(s * STICK[0], 0, STICK[2]))
        # slot of the dial, frame of the release, and the soft grip underneath
        c, d = np.array([s * DIAL[0], 2.4, 50.35]), way(s * 6.); m.append(facing(lid(at_y(rrect(25, 7., 1.6, P(q, 3, 1)), .12), bk), d, c)); at, d = shoulder(); at, d = at * [s, 1, 1], d * [s, 1, 1]
        fr = pill(11.4, 7., P(q, 5, 2)); m.append(facing(join([skin([at_y(fr, -1.4), at_y(fr, .5), at_y(inset(fr, .5), .75), at_y(inset(fr, .8), .75), at_y(inset(fr, .8), -.6)], al, 30.), lid(at_y(inset(fr, .8), -.6), bk)]), d, at))
        k = trace(inset(both(rim(12)), 1.6), rrect(36, 76, 15, 8, (s * 74, -14)), 9., P(q, .1, .6)); lv = [(0, -8), (0, -17.5), (1.2, -21.5), (4.5, -25), (9., -26.6)] if q == 0 else [(0, -8), (0, -18), (3., -24.5), (9., -26.6)]; v = [at_y(inset(k, i), y) for i, y in lv[::-1]]; m += [skin(v, rub, 60.), lid(v[0], rub, False)]
    if q: return join(m)
    # ---- what is written on it
    m += [label("RETURN", 1.7, ROUND[0], ROUND[2] - 9., idim), label("ON/OFF", 1.7, -ROUND[0], ROUND[2] - 9., idim), label("REC", 1.9, 69.6, 36, iw)]
    c = np.radians(np.linspace(0, 330, 12)); m.append(onto(ink(np.c_[np.cos(c), np.sin(c)] * 1.0, .3, iw, True), 0).ry(180).move(-69.6, FACE + PRINT, 36.9)); m.append(onto(ink([(-2.5, -1.6), (2.5, -1.6), (2.5, 1.3), (1.2, 1.3), (.8, 1.9), (-.8, 1.9), (-1.2, 1.3), (-2.5, 1.3)], .32, iw, True), 0).ry(180).move(-69.6, FACE + PRINT, 36.9))
    f = lambda e: e.rz(180).move(0, -15.6, 0); B = [bolt(1.7, 0, kind=4).move(x, 0, z) for x in (-46, 46) for z in (34, -8, -44)] + [turn([(3.8, 0), (3.6, .35), (2.9, .4), (2.8, -2.2), (0, -2.2)], 18, al, 30.).move(0, 0, -30)]
    for x in (-34, 34): e = circle(4.6, 20, (x, 24)); B += [pad(e, .8, .3, sh, 1), onto(word("C1" if x < 0 else "C2", 2.2, idim), .8 + PRINT).move(x, 0, 25.1)]
    B += [onto(word(t, 1.7, idim, .15), PRINT).move(0, 0, z) for t, z in (("REMOTE CONTROLLER", 14.6), ("2.4 / 5.8 GHZ   5 V 3 A", 18.4))]; m += [f(e) for e in B]
    p = pill(9.6, 3.6, 4); m.append(facing(join([skin([at_y(p, 0), at_y(p, .4), at_y(inset(p, .5), .4), at_y(inset(p, .5), .05)], al, 30.), lid(at_y(inset(p, .5), .05), bk), box(5.8, .2, .8, 0, dk, foot=True).move(0, .05, 0)]), (0, 0, -1), (0, 2.2, -58))); return join(m)


@part("uav_stick", LOD)
def stick(q):
    """One of the two sticks, with the dome that closes the bowl. Origin on its ball joint; it leans up to 20 degrees to any side."""
    al, me, rub, dk = I["anodised"], I["gunmetal"], I["softrubber"], I["uavdark"]; n = P(q, 36, 16, 6)
    if q >= 2: return join([turn([(2.3, 8), (2.3, 15), (7., 15), (7., 18.6), (0, 18.6)], n, al)])
    a = np.radians(P(q, (88, 74, 60, 46, 32, 18), (85, 50, 18))); m = [turn([(9.5 * np.sin(t), 9.5 * np.cos(t)) for t in a] + [(2.6, 9.6)], P(q, 28, 14), rub, S=60.)]
    m.append(turn([(2.9, 9.), (2.9, 10.2), (2.3, 10.5), (2.2, 14.)] if q == 0 else [(2.4, 9), (2.3, 14)], P(q, 14, 8), me, 30.))
    if q: return join(m + [turn([(3, 14), (7., 14.8), (7.2, 18.2), (6.4, 19.), (4.6, 18.5), (0, 18.1)], n, al, 30.)])
    m += [turn([(2.2, 13.6), (5.6, 14.0), (6.7, 14.8)], 40, me, 30.), lathe([(6.7, 14.8), (7.3, 15.2), (7.3, 17.9), (6.9, 18.6)], 40, al, cap=False, S=25., flute=(20, .55, 15.1, 18.)), turn([(6.9, 18.6), (6.2, 19.0), (5.3, 19.0), (4.6, 18.5), (2.2, 18.2), (0, 18.15)], 40, al, 30.)]
    m += [box(.5, .45, 1.7, 0, al, foot=True).move(0, 18.5, 5.2).ry(i * 30) for i in range(12)]; return join(m)


@part("uav_dial", SMALL)
def dial(q):
    """Knurled wheel on the far edge, turned by the index finger. Origin in its middle, axle along Y."""
    n = P(q, 48, 20, 8); al, dk = I["anodised"], I["uavdark"]; return join([lathe([(8., -3.1), (10.4, -3.0), (10.9, -2.5), (10.9, 2.5), (10.4, 3.0), (8., 3.1)] if q < 2 else [(10.8, -3), (10.8, 3)], n, dk, cap=False, S=25., flute=(24, .6, -2.6, 2.6) if q == 0 else None)] + ([turn([(9.6, y - .02), (8.8, y)][::k], 24, al) for y, k in ((3.12, 1), (-3.12, -1))] if q == 0 else []))


def release(q, red):
    """Button on the far corner of the case. Origin in the middle of its frame, it looks along +Z and goes in by 1 mm; the left one with a red dot is for films, the right one for pictures."""
    e = pill(9.4, 5., P(q, 5, 2, 1)); return lying(join([pad(e, 2.2, .7, I["anodised"], P(q, 3, 1), foot=2.)] + ([turn([(1.5, 2.2), (1.4, 2.32), (0, 2.34)], 14, I["fruitred"])] if red else [])))
part("uav_rec", SMALL)(lambda q: release(q, True)); part("uav_photo", SMALL)(lambda q: release(q, False))


def button(q, icon):
    n = P(q, 24, 12, 6); m = [turn([(5.35, -2.), (5.35, -.4), (4.9, .25), (3.6, .3), (0, .12)] if q == 0 else [(5.35, -2.), (5., .2), (0, .2)], n, I["uavdark"], 40.)]
    if q == 0: m.append(onto(icon(), .24).ry(180))
    return join(m)
def _power(): a = np.radians(np.linspace(35, 325, 15)); return join([ink(np.c_[np.sin(a), np.cos(a)] * 1.9, .36, I["ink"]), ink([(0, .8), (0, 2.5)], .36, I["ink"])])
# Round buttons on the face, origin in the middle of the top, level with the face; they go down by 1 mm.
part("uav_home", SMALL)(lambda q: button(q, lambda: word("H", 3.4, I["ink"], .13).move(0, -1.7, 0))); part("uav_onoff", SMALL)(lambda q: button(q, _power))


@part("uav_antenna", LOD)
def aerial(q):
    """One of the two aerials. Origin on its pin (axle along Y), it points along +Z when it is out; folded it lies across the far edge."""
    dk, sh, al = I["uavdark"], I["uavshell"], I["anodised"]; n = P(q, 24, 12, 6)
    if q >= 2: return limb([(-4, 9, 7, 0, 0), (41, 11, 7, 0, 0)], dk, 0, 30., (1, 1))
    m = [turn([(0, -3.6), (5.4, -3.6), (5.8, -3.2), (5.8, 3.2), (5.4, 3.6), (3., 3.6)], n, dk), turn([(3., 3.6), (2.8, 3.8), (0, 3.8)], n, al)]
    m.append(limb([(3., 8.6, 6., 1.6, 0), (7., 9.4, 6.4, 1.8, 0), (8., 11.2, 7., 2., 0), (36., 11.2, 7., 2., 0), (39.8, 10.2, 6.4, 2.6, 0), (41.4, 7.6, 4.8, 2.3, 0)] if q == 0 else [(3., 8.6, 6., 1.6, 0), (8., 11.2, 7., 2., 0), (38., 11., 7., 2., 0), (41.4, 7.6, 5., 2.2, 0)], dk, P(q, 4, 2), 40., (0, 1)))
    if q == 0: m += [bolt(1.5, 0).move(0, 3.75, 0)] + [Mesh([[(-3.6, y, z), (3.6, y, z), (3.6, y, z + .7), (-3.6, y, z + .7)]], None, I["under"], 0, 30.) if y < 0 else Mesh([[(-3.6, y, z + .7), (3.6, y, z + .7), (3.6, y, z), (-3.6, y, z)]], None, I["under"], 0, 30.) for z in (11., 34.) for y in (3.53, -3.53)]
    return join(m)


# ================================================================ darts
# Whoever throws stands on the side of -Z, looks along +Z and has +X on his left; a dart flies along +Z, so one that sits straight in the board has the directions of the stand.
FIN = [(0, -57.), (2., -57.6), (16.2, -67.4), (18.8, -70.2), (19.6, -73.6), (19.6, -90.4), (18.7, -92.8), (16.4, -94.), (6., -98.4), (0, -100.)]
def spun(prof, n, S=35.):
    """Turned piece whose material changes on the way up: (radius, height, material of the band that begins here)."""
    return skin([at_y(circle(r, n), y) for r, y, _ in prof], lambda i, j: prof[i][2], S)
def knurl(r, d, a, b, n, rows, mat):
    """Diamond knurl between the heights a and b: small pyramids; every second corner is a point, and each cell is folded between the two that lie deep."""
    w = np.arange(n) / n * 2 * np.pi; h = lambda i, j: r - d * (1 if i in (0, rows) else (i + j) % 2); V = np.array([[(h(i, j) * np.cos(w[j]), a + (b - a) * i / rows, -h(i, j) * np.sin(w[j])) for j in range(n)] for i in range(rows + 1)]); o = []
    for i in range(rows):
        for j in range(n): k = (j + 1) % n; A, B, C, D = V[i, j], V[i, k], V[i + 1, k], V[i + 1, j]; o += [[A, B, D, D], [C, D, B, B]] if (i + j) % 2 == 0 else [[B, C, A, A], [D, A, C, C]]
    return Mesh(o, None, mat, 0, 8.)


@part("dart", SMALL)
def dart(q):
    """Soft-tip dart, 155 mm. Origin in its middle of gravity, +Z to the tip (z = 55), tail at z = -100, flights 39 mm across. The colour of the flights is that of the instance."""
    al, dk, bk, me, fl, wh = (I[k] for k in ("anodised", "liner", "under", "gunmetal", "flight", "discwhite"))
    if q >= 2:
        w = Mesh([[(0, 0, -57), (0, 0, -100), (19.6, 0, -93), (19.6, 0, -72)]], None, fl, 0, 30.); w = join([w, w.flipped()]); return join([lying(turn([(2.4, -72), (3.4, -20), (3.2, 26), (.6, 55)], 4, al, 60.))] + [w.rz(45 + 90 * k) for k in range(4)])
    n = P(q, 18, 9); m = []
    # ---- barrel: a waist of diamond knurl between rings cut into the metal; shaft of nylon; soft tip
    def rings(z, k, pitch, r, d): return [v for i in range(k) for v in ((r, z + pitch * i, bk), (r - d, z + pitch * i + .42, bk), (r, z + pitch * i + .84, al))]
    if q == 0:
        m.append(spun([(2.2, -23., al), (2.75, -23., al), (3.2, -22.2, al)] + rings(-20.8, 3, 1.75, 3.28, .42) + [(3.3, -14.6, al), (3.1, -14.2, al)], n)); m.append(knurl(3.46, .36, -14.2, 5.2, n, 16, al)); m.append(spun([(3.1, 5.2, al), (3.32, 5.6, al)] + rings(6.6, 4, 2.1, 3.32, .42) + [(3.3, 17.4, al), (3.12, 21.5, al), (2.72, 25., al), (2.4, 26.6, al), (1.8, 27., al)], n))
        m.append(turn([(1.95, -72.), (2.02, -71.6), (2.02, -54.), (1.75, -52.4), (1.5, -50.), (1.5, -40.), (1.9, -38.4), (2.05, -35.), (1.9, -31.6), (1.6, -30.), (1.6, -26.4), (2.4, -25.6), (2.5, -23.)], 10, dk)); m += [turn([(2.12, z - .35), (2.22, z - .2), (2.22, z + .2), (2.12, z + .35)], 10, al, 30.) for z in (-54.6, -27.2)]
        m.append(turn([(1.8, 26.9), (2.45, 27.2), (2.45, 28.6), (1.75, 29.6), (1.5, 32.5), (1.18, 36.), (1.05, 45.), (.95, 51.), (.55, 53.8), (0, 55.)], 10, dk))
    else: m += [spun([(2.7, -23., al), (3.28, -21.5, me), (3.28, -15., al), (3.3, 5.4, me), (3.3, 16., al), (2.4, 26.8, dk), (1.4, 31., dk), (1., 47., dk), (.1, 55., dk)], n), spun([(1.9, -72., dk), (1.6, -50., dk), (1.9, -35., dk), (2.4, -23., dk)], 6)]
    # ---- four flights, crossed; a sheet of foil has two faces and an edge; printed bars slant like the front edge
    f = np.array(FIN) if q == 0 else np.array([FIN[i] for i in (0, 2, 4, 5, 7, 9)]); f = ccw(f); w = [plate(f, [], .2, fl), plate(f, [], -.2, fl, False)] + ([skin([at_y(f, -.2), at_y(f, .2)], fl, 30.)] if q == 0 else [])
    for z in (-68.2, -72.8, -77.4) if q == 0 else (-72.,):
        b = 1.7 if q == 0 else 4.; p = ccw([(5., z - 4.4), (17.9, z - 13.3), (17.9, z - 13.3 - b), (5., z - 4.4 - b)]); w += [lid(at_y(p, .2 + PRINT), wh), lid(at_y(p, -.2 - PRINT), wh, False)]
    w = join(w); return join([lying(join(m))] + [w.rz(45 + 90 * k) for k in range(4)])


# ---- the board: here it lies with its face up at y = 0 and its top toward +Z, so that one looks at it as the thrower does; then it is turned upright and looks to -Z
NUMBERS = (20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5); EDGE = 225.5; HEIGHT = 1.73
DIGIT = {0: [([(7, 0), (12., 2.8), (13.6, 12.5), (12., 22.2), (7, 25), (2., 22.2), (.4, 12.5), (2., 2.8)], 2, True)], 1: [([(1.6, 20.4), (6.4, 25), (6.4, 0)], 0, False)], 2: [([(.8, 19.4), (2.2, 23.6), (6.6, 25), (11.4, 22.8), (12.2, 17.8), (8.6, 10.6), (1., .4)], 2, False), ([(1., .4), (13., .4)], 0, False)],
         3: [([(1.4, 22.), (6., 25), (11.2, 22.8), (11.6, 17.6), (6., 13.3)], 2, False), ([(6., 13.3), (12.2, 10.6), (12.8, 4.6), (7., 0), (.8, 2.8)], 2, False)], 4: [([(9.6, 0), (9.6, 25), (.4, 7.6), (13.4, 7.6)], 0, False)], 5: [([(11.8, 25), (3.2, 25), (2., 14.4)], 0, False), ([(2., 14.4), (7., 16.), (12.2, 13.), (12.9, 7.4), (11., 1.8), (6., 0), (.8, 2.4)], 2, False)],
         6: [([(11.2, 24.6), (5.4, 19.8), (1.6, 12.4), (.8, 6.6), (2.8, 1.4), (7, 0), (11.4, 1.6), (13.2, 6.4), (11.2, 11.4), (7, 13.), (2.2, 10.4)], 2, False)], 7: [([(.8, 25), (13., 25), (5., 0)], 0, False)], 8: [([(7, 13.4), (2.4, 17.6), (2.6, 22.8), (7, 25), (11.4, 22.8), (11.6, 17.6), (7, 13.4), (1.4, 8.4), (1.6, 2.4), (7, 0), (12.4, 2.4), (12.6, 8.4)], 2, True)]}
DIGIT[9] = [([(14 - x, 25 - y) for x, y in p], n, c) for p, n, c in DIGIT[6]]


def wire(p, r, y, mat, k=4, closed=False, S=70.):
    """Round wire along a line p (x, z) at height y, without the side that lies on the board."""
    p = np.asarray(p, float); d = np.roll(p, -1, 0) - p if closed else np.r_[np.diff(p, axis=0), p[-1:] - p[-2:-1]]; b = np.roll(d, 1, 0) if closed else np.r_[d[:1], d[:-1]]; f = lambda v: v / np.maximum(np.hypot(*v.T), 1e-9)[:, None]; d, b = f(d), f(b); t = f(d + b); n = np.c_[-t[:, 1], t[:, 0]] / np.maximum((t * d).sum(1), .6)[:, None]
    a = np.radians(np.linspace(-25, 205, k + 1)); V = np.stack([p[:, None, 0] + n[:, None, 0] * np.cos(a) * r, y + np.tile(np.sin(a) * r, (len(p), 1)), p[:, None, 1] + n[:, None, 1] * np.cos(a) * r], 2); e = len(p)
    m = Mesh([[V[i, j], V[(i + 1) % e, j], V[(i + 1) % e, j + 1], V[i, j + 1]] for i in range(e if closed else e - 1) for j in range(k)], None, mat, 0, S); h = k // 2; return m if face_normals(m.P)[0][h - (k % 2 == 0), 1] > 0 else m.flipped()


def numeral(v, q):
    """A number bent from wire, as the lines of its strokes in millimetres: 0 … 25 high, centred."""
    o, x = [], 0
    for c in str(v):
        c = int(c); w = 8. if c == 1 else 14.
        for p, n, cl in DIGIT[c]:
            p = np.array(p, float); p = spline(np.c_[p, np.zeros(len(p))], n if q == 0 else 1, cl)[:, :2] if n else fillet(np.c_[p, np.zeros(len(p))], 1.6, 2)[:, :2] if len(p) > 2 and q == 0 else p; o.append((p + [x, 0], cl))
        x += w + 3.6
    return [(p - [(x - 3.6) / 2, 0], cl) for p, cl in o]


@part("dart_board", (3., 9., 30., 160.), near=2)
def board(q):
    """Bristle board, 451 mm across and 38 mm thick. Origin in the middle of its face, which is flat and looks to -Z; 20 is on top. Outer edge of the doubles 170 mm, of the trebles 107 mm, both 8 mm wide; bulls 15.9 and 6.35 mm."""
    bk, cr, rd, gn, st, wh, dk = (I[k] for k in ("sisalblack", "sisal", "sisalred", "sisalgreen", "stainless", "discwhite", "uavdark")); n = P(q, 80, 40, 20, 20); ph = np.pi / 20 if n == 20 else 0.
    w = lambda r, y=0., k=n: at_y(np.c_[r * np.sin(np.arange(k) / k * 2 * np.pi + ph), r * np.cos(np.arange(k) / k * 2 * np.pi + ph)], y)                     # counter-clockwise: angles from the top run to the left, that is to +X
    even = lambda j: int(round(-((j + .5) / n * 2 * np.pi + ph) / (np.pi / 10))) % 2 == 0; band = lambda a, b, c, d: skin([w(b), w(a)], lambda i, j: c if even(j) else d, 30.); turned = lambda ms: join(ms).rx(-90)
    m = [band(15.9, 99., bk, cr), band(107., 162., bk, cr), band(99., 107., rd, gn), band(162., 170., rd, gn)] if q < 3 else [band(15.9, 166., bk, cr)]; k = P(q, 40, 20, 10, 5); c = lambda r, y=0.: at_y(circle(r, k), y); inner = lid(c(6.35), rd)
    if q >= 2: return turned(m + [skin([w(EDGE, -38), w(EDGE), w(170. if q == 2 else 166.)], lambda i, j: dk if i == 0 else bk, 30.), lid(w(15.9), gn)] + ([inner.move(0, .8, 0), wire(w(219.)[:, [0, 2]], 1.8, 1.5, wh, 2, True)] if q == 2 else []))
    m += [skin([w(EDGE, -38), w(EDGE, -1.6), w(EDGE - 1.6), w(170.)], lambda i, j: dk if i == 0 else bk, 40.), inner, plate(w(15.9)[:, [0, 2]], [c(6.35)[:, [0, 2]]], 0, gn)]
    # ---- the spider: thin wire with an edge that turns a dart aside, and the ring of numbers on its clips
    e, h = P(q, .55, .8), P(q, 1.2, .9); roof = lambda g, r: skin([g(r + e), g(r, h), g(r - e)], st, 30.); m += [roof(w, r) for r in (99., 107., 162., 170.)] + [roof(c, r) for r in ((6.35, 15.9) if q == 0 else (15.9,))]
    x = [(15.4, 0.), (16.2, h), (172., h), (179., .3)] if q == 0 else [(15.9, h), (178., h)]; ray = Mesh([[(s * e, 0, a), (s * e, 0, b), (0, hb, b), (0, ha, a)][::s] for (a, ha), (b, hb) in zip(x[:-1], x[1:]) for s in (1, -1)], None, st, 0, 30.); ray = ray if face_normals(ray.P)[0][:, 1].mean() > 0 else ray.flipped(); m += [ray.ry(9 + 18 * i) for i in range(20)]
    m.append(wire(w(219.4)[:, [0, 2]], 1.35, 2., wh, P(q, 4, 2), True))
    for i, v in enumerate(NUMBERS):
        t = i * np.pi / 10; up = 1 if i <= 5 or i >= 15 else -1; u, r = np.array([np.sin(t), np.cos(t)]) * up, np.array([np.cos(t), -np.sin(t)]) * up; a = (196. if up > 0 else -221.)         # numbers of the upper half stand with their heads outward, those of the lower half inward
        for p, cl in numeral(v, q): s = u * (a + p[:, 1:]) + r * p[:, :1]; m.append(wire(s * [-1, 1], 1.25, 1.7, wh, P(q, 3, 2), cl))
    for i in range(4): m.append(join([pad(rrect(19, 7.5, 1.6, P(q, 2, 1)), 4., .8, I["liner"], 1)] + ([bolt(2., 0, kind=4).move(0, 4., 0)] if q == 0 else [])).move(0, 0, 220.).ry(27 + 90 * i))
    if q == 0:                                                                    # it has been thrown at: seams between the bundles of sisal, and small holes where one aims
        g = np.random.default_rng(7); f = lambda r, t: (-r * np.sin(t), r * np.cos(t))
        for i in range(20):
            t = i * np.pi / 10
            for lo, hi in ((24, 95), (110, 160)):
                a = g.uniform(lo, lo + 14); s = [(a, g.uniform(-.09, .09))]
                while s[-1][0] < hi - 5: s.append((min(s[-1][0] + g.uniform(4, 9), hi), np.clip(s[-1][1] + g.normal(0, 1.9) / s[-1][0], -.12, .12)))
                m.append(ink([f(r_, t + d) for r_, d in s], .3, I["sisalcrack"] if i % 2 else I["liner"]).rx(90).flipped().move(0, .1, 0))
        for r0, t0, sr, st_, c_ in ((103, 0, 7, .05, 34), (103, 11 * np.pi / 10, 8, .06, 18), (6, 0, 9, 3., 14), (166, 0, 7, .05, 8), (103, 9 * np.pi / 10, 9, .07, 8)):
            for _ in range(c_): r_, t = r0 + g.normal(0, sr), t0 + g.normal(0, st_); a = .42 + g.random() * .2; x_, z_ = f(max(r_, 1), t); m.append(quad((-a, .1, 0), (0, .1, a), (a, .1, 0), (0, .1, -a), I["under"]).move(x_, 0, z_))
    return turned(m)


# ---- what carries the board out of doors. These two are stored in metres as they are, and the grain of the wood is that of the boxes in kit.py
SHELF = 1.395; HOLES = (-.055, 0., .055); WING = (.397, -.037, 12.)                                               # top of the shelves; its holes from the middle of the wing; hinge of the left wing (x, z) and how far it is turned toward the thrower
def strut(a, b, w, d, mat, c=0.):
    """Board from a to b, which lie side by side in a plane of constant x; w = its measure along x, d = the other one."""
    a, b = np.array(a, float), np.array(b, float); v = b - a; return box(w, np.linalg.norm(v), d, c, mat).rx(np.degrees(np.arctan2(v[2], v[1]))).move(*a)
def stud(r, mat, n=10): return turn([(r, 0), (r * .92, r * .3), (r * .5, r * .55), (0, r * .62)], n, mat, 60.)        # domed head of a carriage bolt, looking up


def wing(q):
    """The left door of the cabinet, open: slate in a frame, below it the shelf in whose three holes the darts hang by their flights. Hinge at x = 0, it reaches to +X; its inner side is the plane z = 0 and looks to -Z."""
    a, b, sl, br = I["teaknew"], I["teaknewdark"], I["slate"], I["brass"]; c = P(q, .003, .002, 0); w, y0, y1 = .37, 1.28, 2.18
    if q >= 2: return join([box(w, y1 - y0, .02, 0, a).move(w / 2, y0, .01), quad((.325, SHELF + .05, -.004), (.045, SHELF + .05, -.004), (.045, 2.135, -.004), (.325, 2.135, -.004), sl)] + ([box(.28, .016, .05, 0, b).move(w / 2, SHELF - .016, -.025)] if q == 2 else []))
    m = [box(.045, y1 - y0, .02, c, a).move(x, y0, .01) for x in (.0225, w - .0225)] + [box(w - .09, h, .018, c, a, grain=0).move(w / 2, y, .01) for y, h in ((y0, .05), (SHELF, .05), (y1 - .045, .045))]
    m += [box(w - .088, 2.137 - SHELF - .048, .008, 0, sl).move(w / 2, SHELF + .049, .012), box(w - .088, SHELF - y0 - .048, .008, 0, b, grain=0).move(w / 2, y0 + .049, .012)]
    m += [box(.28, .016, .056, c, b).move(w / 2, SHELF - .016, -.028)] + [strut((w / 2 + x, SHELF - .07, -.001), (w / 2 + x, SHELF - .014, -.044), .014, .012, a) for x in (-.13, .13)]
    for x in HOLES:
        for y, up in ((SHELF + .0004, True), (SHELF - .0164, False)): m.append(lid(at_y(circle(.0052, P(q, 14, 8)), 0), I["under"], up).move(w / 2 + x, y, -.032))
        m.append(turn([(.0085, 0), (.0078, .0016), (.0054, .0016)], P(q, 14, 8), br, 40.).move(w / 2 + x, SHELF, -.032))
    if q == 0:
        for y in (y0 + .12, y1 - .16):                                                # hinges
            m.append(rod((-.004, y, -.003), (-.004, y + .07, -.003), .0052, 10, br)); m += [box(.034, .07, .0022, 0, br).move(x, y, -.0011) for x in (.019,)] + [stud(.0032, I["stainless"], 8).rx(-90).move(x, y + z, -.0022) for x in (.012, .027) for z in (.012, .058)]
        m += [stud(.0036, br, 8).rx(-90).move(x, y, 0) for x in (.022, w - .022) for y in (y0 + .025, SHELF + .025, y1 - .022)]
        m += [rod((.052, SHELF + .0052, -.016), (.098, SHELF + .0052, -.012), .0052, 8, I["discwhite"]), box(.052, .015, .032, .002, b).move(w / 2 + .108, SHELF + .008, -.018), box(.052, .008, .032, 0, I["softrubber"]).move(w / 2 + .108, SHELF, -.018)]              # chalk and eraser
    return join(m)


def raw(name, lods, **kw):
    """A part in metres, with the map coordinates it was made with."""
    def deco(f): REG[name] = dict(fn=f, lods=lods, late=True, **kw); return f
    return deco


# The easel folds flat: two front legs that lean back a little, two rear legs on a bolt near the top, a steel stay on either side.
LEGS = (.425, -.16, .165, 2.17); BACK = (.384, .80, .172, 2.13)                       # x; z on the ground; z at the top; height of the top
def leg(k, y): x, z0, z1, h = k; return z0 + (z1 - z0) * y / h
def slope(k): return np.degrees(np.arctan2(k[2] - k[1], k[3]))
def sandbag(q):
    """One half of a saddle bag, 26 cm long, along X."""
    return limb([(-.131, .012, .10, .005, 0), (-.122, .05, .142, .02, 0), (-.07, .084, .168, .036, -.004), (0, .09, .174, .04, -.006), (.07, .084, .168, .036, -.004), (.122, .05, .142, .02, 0), (.131, .012, .10, .005, 0)] if q == 0 else [(-.13, .03, .12, 0, 0), (-.07, .086, .168, 0, -.004), (.07, .086, .168, 0, -.004), (.13, .03, .12, 0, 0)], I["webbing"], P(q, 3, 1), 70., ends=(1, 1)).ry(90)


@raw("dart_stand", (5., 14., 45., 200.), near=2, shade=True)
def stand(q):
    """A dart cabinet one carries by its handle, open, on a folding easel. Origin on the ground below the face of the board, which hangs at (0, HEIGHT, 0) and looks to -Z. 1.55 m wide, 2.30 m high; feet from z = -0.18 to 0.82."""
    a, b, ck, fo, me, st, rb, pa = (I[k] for k in ("teaknew", "teaknewdark", "cork", "foamblue", "black", "stainless", "rubber", "navy")); c = P(q, .004, .003, 0); m = []; X = (1, -1); n = P(q, 48, 24, 12, 8); th, tb = slope(LEGS), slope(BACK)
    # ---- the easel
    for s in X:
        for (x, z0, z1, h), w, d in ((LEGS, .038, .062), (BACK, .034, .055)):
            m.append(strut((s * x, -.012, z0), (s * x, h, z1), w, d, a, c)); t = np.degrees(np.arctan2(z1 - z0, h))
            if q < 2: m.append(box(w + .010, .062, d + .010, P(q, .004, 0), rb, foot=True).move(0, -.02, 0).rx(t).move(s * x, 0, z0))
        if q < 2: m.append(strut((s * .4035, .78, leg(LEGS, .78)), (s * .4035, .78, leg(BACK, .78)), .003, .018, st, 0))
    for k, x, y, h in (((LEGS, .406, .34, .07), (LEGS, .406, 1.135, .075), (LEGS, .406, 1.93, .07), (BACK, .367, .42, .07)) if q < 2 else ((LEGS, .406, 1.135, .075),) if q == 2 else ()): m.append(box(2 * x, h, .022, c if q < 2 else 0, b).move(0, -h / 2, 0).rx(slope(k)).move(0, y, leg(k, y)))
    # ---- the cabinet: lined with cork, a ring of foam round the board, frame of boards
    m.append(box(.77, .89, .018, 0, ck if q < 3 else a).move(0, 1.285, .049)); r = turn([(.345, 0), (.345, .019), (.342, .025), (.335, .028), (.2312, .028), (.2272, .024), (.2262, 0)] if q == 0 else [(.345, 0), (.345, .022), (.338, .028), (.2285, .028), (.2262, 0)] if q == 1 else [(.345, 0), (.345, .028), (.226, .028)], n, fo, S=50.); m.append(r.rx(-90).move(0, HEIGHT, .040))
    if q < 3: m += [box(.02, .90, .095, c, a).move(s * .39, 1.28, .0105) for s in X] + [box(.80, .02, .095, c, a).move(0, y, .0105) for y in (1.26, 2.18)]
    w = wing(q).ry(WING[2]).move(WING[0], 0, WING[1]); m += [w, w.mirror(0)]
    # ---- a thin painted board keeps the rain off; it sits on two wedges and comes off with four screws
    m.append(box(.92, .012, .36, P(q, .003, 0), pa).move(0, -.006, 0).rx(-12).move(0, 2.262, -.05))
    if q < 2: m += [box(.018, .066, .088, 0, b).warp(lambda p: np.c_[p[:, 0], p[:, 1] + (p[:, 1] > .03) * p[:, 2] * .2126, p[:, 2]]).move(s * .33, 2.198, .010) for s in X]
    # ---- weight against the wind
    y = .42 + .035; z = leg(BACK, .42); bag = sandbag(q) if q < 2 else None
    if q < 2: m += [bag.move(.02, y - .125, z + e * .058) for e in X] + [box(.036, .006, .125, .002 if q == 0 else 0, I["webbing"]).move(.02 + e * .07, y - .006, z) for e in X]
    if q: return join(m)
    # ---- bolts with their nuts, screws, handle, the distance in white paint
    for s in X:
        m += [aside(stud(.010, st), s).move(s * .444, y_, leg(LEGS, y_)) for y_ in (.34, .78, 1.135, 1.36, 1.93, 2.09)] + [aside(stud(.009, st), s).move(s * .401, y_, leg(BACK, y_)) for y_ in (.42,)]
        m.append(join([turn([(.012, 0), (.011, .009), (.006, .010), (0, .010)], 10, me)] + [box(.005, .020, .012, .002, me).rx(24 * e).move(0, .004, e * .010) for e in X]).rz(90 * s).move(s * .367, 2.09, .176)); m.append(aside(stud(.007, st, 8), -s).move(s * .402, .78, .5 * (leg(LEGS, .78) + leg(BACK, .78))))
        m += [box(.05, .06, .062, .002, b).move(s * .25, 1.90, .088)] + [stud(.004, st, 8).rx(-12).move(s * .33, 2.262 + .0062 + (z_ + .05) * .2126, z_) for z_ in (-.012, .034)]
    g = fillet([(-.062, 0, 0), (-.052, -.040, -.010), (.052, -.040, -.010), (.062, 0, 0)], .022, 4); m.append(tube(g, .0065, 8, I["leather"], cap=False).move(0, 1.262, -.040)); m += [box(.026, .018, .005, .001, I["brass"]).move(x, 1.262, -.0395) for x in (-.062, .062)]
    m.append(word("2.37 M", .036, I["discwhite"], .17).ry(180).move(0, -.018, -.0118).rx(th).move(0, 1.135, leg(LEGS, 1.135)))
    return join(m)


@raw("dart_line", (4., 12., 40.), near=1, shade=True)
def toe_line(q):
    """The beam in front of which one stands. Origin on the ground in the middle of its edge on the side of whoever throws: it belongs at z = -2.37 from the face of the board. 61 cm long, 85 mm high, so that it shows above the grass."""
    a, me, wh, st = I["teaknew"], I["black"], I["discwhite"], I["stainless"]; c = P(q, .006, .004, 0); h = .085; m = [box(.61, h + .035, .09, c, a).move(0, -.035, .045)]
    if q >= 2: return join(m + [quad((-.24, h + .001, .012), (-.24, h + .001, .026), (.24, h + .001, .026), (.24, h + .001, .012), wh)])
    m += [box(.026, h + .037, .0935, .0015, me).move(x, -.035, .045) for x in (-.27, .27)]
    if q == 0: m += [stud(.005, st, 8).move(x, h + .002, .045) for x in (-.27, .27)] + [stud(.005, st, 8).rx(-90).move(x, .045, -.0018) for x in (-.27, .27)]
    y = h + .0008; m.append(word("2.37 M", .040, wh, .17).rx(-90).ry(180).move(0, y, .036)); m += [quad((x0, y, .013), (x0, y, .021), (x1, y, .021), (x1, y, .013), wh) for x0, x1 in ((-.245, .245),)]
    return join(m)


# ================================================================ soap bubbles
# The bottle stands on y = 0 with its axis along Y; label on both broad sides, to +Z and -Z. All fits together: the wand stands in the closed bottle, and its ring goes through the neck.
CAPSEAT, FLOOR, FULL = 103.5, 3., 73.; RINGAT, FILM = 78., 16.                      # where the cap rests on the bottle; inner bottom; height of the liquid above it; middle of the ring above the fingers; radius of the film of soap
def spread(p, l):
    """Points added on a line, so that no step goes further than l to the side."""
    p = np.asarray(p, float); o = [p[:1]]
    for a, b in zip(p[:-1], p[1:]): k = max(1, int(np.ceil(abs(b[0] - a[0]) / l - 1e-6))); o.append(a + (b - a) * (np.arange(1, k + 1) / k)[:, None])
    return np.concatenate(o)
def rolled(m, r):
    """A flat sheet that looks to +Z, laid round a cylinder of radius r about Y."""
    return m.warp(lambda p: np.c_[(r + p[:, 2]) * np.sin(p[:, 0] / r), p[:, 1], (r + p[:, 2]) * np.cos(p[:, 0] / r)])
def lettering(t, h, mat, w, step):
    """word(), with strokes in short steps that can follow a round wall."""
    k = h / 6; x = 0; o = []
    for c in t: g = GLYPH[c]; o += [ink(spread([((a + x) * k, b * k) for a, b in r], step), w * h, mat) for r in g]; x += 4 + 1.6
    return join(o).move(-(x - 1.6) * k / 2, 0, 0)


@part("bub_bottle", SMALL)
def bottle(q):
    """Bottle of tinted plastic one sees through, 58 mm across, 118 mm high without its cap; the opening is 43 mm wide. The liquid is a part of its own (bub_soap), so that it can sink."""
    gl, lb, wh, sw, og = (I[k] for k in ("bottleblue", "discblue", "discwhite", "soapwater", "fruitorange")); n = P(q, 28, 16, 8)
    o = [(0, 2.), (22.5, 2.), (24.5, .2), (26.4, .2), (28.4, 1.6), (29., 4.2), (29., 85.), (28.3, 91.), (26.6, 95.6), (24.4, 99.), (23.5, 100.6), (25.2, 101.2), (25.2, 102.4), (23.5, 103.), (23.5, 117.4), (22.9, 118.), (21.5, 118.)] if q == 0 else [(0, 1), (27.6, .2), (29., 3.), (29., 86.), (26.6, 95.6), (23.5, 100.6), (23.5, 118.), (21.5, 118.)] if q == 1 else [(0, .4), (29., .4), (29., 90.), (23.5, 101.), (23.5, 118.)]
    m = [turn(o, n, gl, 40.)]
    if q >= 2: return join(m + [turn([(29.6, 16.), (29.6, 68.)], n, lb)])
    m.append(turn([(21.5, 118.), (21.5, 100.), (25., 95.), (27.5, 87.), (27.5, 5.), (24.5, FLOOR), (0, FLOOR)] if q == 0 else [(21.5, 118.), (21.5, 100.), (27.5, 88.), (27.5, 3.)], n // 2, gl, 60.))
    if q == 0: a = np.linspace(0, 2 * np.pi * 1.35, 24); m.append(tube(np.c_[24.1 * np.cos(a), 105.2 + 4. * a / (2 * np.pi), -24.1 * np.sin(a)], .85, 3, gl))
    e = (16., 17.8, 66.2, 68.) if q == 0 else (16., 68.); m.append(spun([(29.35, y, (wh, lb, wh, wh)[i] if q == 0 else lb) for i, y in enumerate(e)], n, 40.)); m.append(turn([(29.05, 68.), (29.05, 16.)], n // 2, wh))
    g = np.random.default_rng(3); sheet = [lettering("BUBBLES", 10.5, wh, .2, 3. if q == 0 else 9.).move(0, 37., PRINT)]
    for x, y, r, k in ((-29, 55.4, 5.2, sw), (-18, 58.4, 3., wh), (-7, 55.6, 4., sw), (6.5, 56.8, 4.4, og), (19, 58.4, 3., sw), (30, 55, 4.8, wh), (-26, 26.2, 4.8, wh), (-13, 28.6, 3., sw), (-1.5, 25.6, 4., sw), (11, 28.2, 3.2, og), (24, 26., 4.6, sw)) if q == 0 else ():
        a = np.arange(12) / 12 * 2 * np.pi; sheet.append(ink(np.c_[x + r * np.cos(a), y + r * np.sin(a)], .5, k, True).move(0, 0, PRINT)); a = np.radians(np.linspace(110, 165, 3)); sheet.append(ink(np.c_[x + r * .62 * np.cos(a), y + r * .62 * np.sin(a)], .45, k).move(0, 0, PRINT))
    f = rolled(join(sheet), 29.35); return join(m + [f, f.ry(180)])


@part("bub_soap", SMALL)
def soap(q):
    """The liquid of a full bottle, 73 mm high. Origin in the middle of the inner bottom of the bottle, at (0, FLOOR, 0); it is made lower by a smaller scale along Y."""
    n = P(q, 24, 14, 8); k = I["soapwater"]; m = [turn([(0, 0), (25., 0), (27.3, 2.2), (27.3, FULL + .7), (26.3, FULL), (0, FULL)] if q == 0 else [(0, 0), (27.3, 0), (27.3, FULL), (0, FULL)], n, k, 40.)]
    if q == 0: m += [turn([(r, 0), (r * .86, r * .5), (r * .5, r * .84), (0, r * .96)], 8, k, 70.).move(d * np.cos(a), FULL, d * np.sin(a)) for d, a, r in ((24.6, .4, 2.4), (21., .52, 1.8), (24.9, .72, 1.6), (24.8, 2.9, 2.2), (21.6, 3.02, 1.5))]
    return join(m)


@part("bub_cap", SMALL)
def lid_(q):
    """Screw cap with a ribbed edge; the dome on top takes the colour of the instance. Origin on the axis where it rests on the bottle, (0, CAPSEAT, 0). It turns to the left (seen from above) by 1 1/3 turns and rises 4 mm a turn; then it is free."""
    w, t = I["toywhite"], I["toy"]; n = P(q, 72, 24, 8)
    if q >= 2: return join([turn([(26.6, 0), (26.6, 16.4), (24, 16.8)], n, w), turn([(24, 16.4), (0, 18.4)], n, t)])
    m = [turn([(24.9, 0), (26.2, 0), (26.8, .7), (26.8, 14.2), (26.2, 15.6)] if q == 0 else [(24.9, 0), (26.7, .5), (26.4, 15.6)], n, w, 30., flute=(36, .75, .6, 14.4) if q == 0 else None)]; k = P(q, 36, 24)
    m.append(turn([(26.2, 15.6), (25.4, 16.6), (24.6, 16.9), (23.8, 16.6), (23.6, 15.9)] if q == 0 else [(26.4, 15.6), (24.6, 16.9), (23.6, 16.)], k, w)); m.append(turn([(23.6, 15.9), (22.6, 16.9), (19., 17.8), (12., 18.6), (0, 19.)] if q == 0 else [(23.6, 16.), (18., 18.), (0, 19.)], k, t, 50.))
    m.append(turn([(21.4, 14.8), (24.9, 14.8), (24.9, 0)][::-1], k // 2, w).flipped()); m.append(lid(at_y(circle(21.4, k // 2), 14.8), w, False))
    if q == 0:                                                                     # two bent arrows that say which way it opens
        for s in (0, 180):
            a = np.radians(np.linspace(20, 118, 9)); p = np.c_[13.4 * np.cos(a), 13.4 * np.sin(a)]; f = 18.5 + PRINT; h = 13.4 * np.array([np.cos(a[-1]), np.sin(a[-1])]); u, v = h / 13.4, np.array([-np.sin(a[-1]), np.cos(a[-1])]); m.append(onto(ink(p, 1.5, w), f).ry(s)); m.append(onto(Mesh([[(*(h - u * 2.6), 0), (*(h + u * 2.6), 0), (*(h + v * 4.4), 0), (*(h + v * 4.4), 0)]], None, w, 0, 30.), f).ry(s))
        a = np.linspace(0, 2 * np.pi * 1.1, 22); m.append(tube(np.c_[24.75 * np.cos(a), 3. + 4. * a / (2 * np.pi), -24.75 * np.sin(a)], .7, 3, w))
    return join(m)


@part("bub_wand", SMALL)
def wand(q):
    """Wand for blowing. Origin between thumb and finger, +Y along the stem; the ring lies in the plane z = 0 with its middle at (0, RINGAT, 0), one blows along Z. Inner diameter 32 mm: the film of soap is a disc of radius FILM in that plane. The colour is that of the instance."""
    t = I["toy"]; k = P(q, 48, 24, 10); at = lambda m: m.move(0, RINGAT, 0)
    if q >= 2: return join([at(lying(turn([(16., -2.4), (18.8, -2.4), (18.8, 2.4), (16., 2.4), (16., -2.4)], k, t))), box(4, 62, 3, 0, t).move(0, 0, 0), box(15, 25, 3.6, 0, t).move(0, -12.5, 0)])
    m = [at(lying(turn([(16., -1.2), (16.6, -2.2), (17.9, -2.2), (17.9, 2.2), (16.6, 2.2), (16., 1.2), (16., -1.2)] if q == 0 else [(16., -2.2), (18.4, -2.2), (18.4, 2.2), (16., 2.2), (16., -2.2)], k, t, 50.)))]
    m += [at(box(1.7, 2.8, 6.6, 0, t).move(0, 16.8, 0).rz(360 / P(q, 24, 12) * (i + .5))) for i in range(P(q, 24, 12))]                                   # ribs that hold the liquid between them
    m.append(limb([(9., 9., 3.4, 1.4, 0), (15., 5.4, 3.2, 1.3, 0), (22., 4.4, 3.1, 1.2, 0), (46., 4., 3., 1.2, 0), (56., 4.8, 3.2, 1.3, 0), (61.6, 9., 3.6, 1.5, 0)] if q == 0 else [(9., 8., 3.4, 0, 0), (18., 4.6, 3.1, 0, 0), (54., 4.4, 3.1, 0, 0), (61.6, 9., 3.6, 0, 0)], t, P(q, 2, 0)).rx(-90))
    a = np.arange(P(q, 28, 12)) / P(q, 28, 12) * 2 * np.pi; e = ccw(np.c_[(8.4 - .9 * np.sin(a)) * np.cos(a), 13.4 * np.sin(a)]); m += [pad(e, 1.9, .9, t, P(q, 3, 1)).rx(90 * s) for s in (1, -1)]           # the leaf one holds it by
    if q == 0: m += [box(w, .55, .9, .2, t, foot=True).move(0, 1.86, z).rx(90 * s) for s in (1, -1) for z, w in ((-7.6, 7.), (-5., 9.), (-2.4, 10.), (.2, 10.2), (2.8, 10.), (5.4, 9.), (8., 7.))]
    return join(m)


# ================================================================ laser hypsometer
# Built round the middle of its case, then moved so that the origin lies where the palm of the right hand is when it is held before the right eye. +Z = where it aims, +Y up. The eye looks through the upper lens; the laser comes back into the lower one.
PALM = np.array([-19.6, -5., -6.]); SIGHT = 15.; DECKTOP = 34.4; FIRE, MODE = np.array([0., DECKTOP, 13.]), np.array([0., DECKTOP, -11.]); LCD = (38., 25.4, 20.55, 3., -3.); LUG = np.array([-9., -28.6, -50.])
EYEPIECE = np.array([0., SIGHT, -63.])                                              # middle of the lens one looks into; the eye belongs 18 mm behind it
def held(m): return m.move(*-PALM)


@part("hypsometer", SMALL)
def hypsometer(q):
    """Case with everything that does not move: 132 mm long, 71 high, 41 wide. Its display, on the left side, is only a grey field; what stands on it is drawn over it (LCD)."""
    og, rb, dk, bk, gl, iw, idim, al, me = (I[k] for k in ("fieldorange", "softrubber", "uavdark", "under", "darkglass", "ink", "inkdim", "anodised", "gunmetal")); n = P(q, 5, 3, 1)
    if q >= 2: return held(join([limb([(-42, 38, 65, 10, .6), (37, 38, 65, 10, .6)], og, n), limb([(37, 41, 69, 11, 0), (61.6, 40, 68, 11, 0)], rb, n, ends=(1, 1)), limb([(-57, 36, 42, 9, 12.5), (-49, 40, 62, 10, 2.6), (-42, 40, 67, 10, 0)], rb, n, ends=(1, 1))] + [lying(lid(at_y(circle(11.6, 8, (0, -y)), 61.9), gl)) for y in (SIGHT, -16.)] + [turn([(16.4, 0), (16.4, 12.4), (0, 12.4)], 8, rb).rx(-90).move(0, SIGHT, -57), Mesh([[(20.2, -10, 16), (20.2, -10, -22), (20.2, 16, -22), (20.2, 16, 16)]], None, I["lcd"], 0, 30.)]))
    # ---- shell between two rubber boots; the front one has grooves, the rear one gives way to the cheek
    c = lambda z, w, h, r, y=.6: (z, w, h, r, y); m = [limb([c(-42.2, 36.8, 63.6, 10.8), c(-41.8, 38, 64.8, 11.4), c(36.8, 38, 64.8, 11.4), c(37.2, 36.8, 63.6, 10.8)] if q == 0 else [c(-42.2, 38, 64.8, 11.4), c(37.2, 38, 64.8, 11.4)], og, n)]
    g = [c(37.2, 36.8, 63.6, 10.8), c(37.3, 40.2, 67.8, 12.2, .2), c(38., 41., 68.8, 12.8, 0)]
    for z in (43.5, 48.9): g += [c(z, 41., 68.8, 12.8, 0), c(z + .5, 39.8, 67.6, 12.4, 0), c(z + 1.3, 39.8, 67.6, 12.4, 0), c(z + 1.8, 41., 68.8, 12.8, 0)]
    m.append(limb((g if q == 0 else [g[0], g[2]]) + ([c(57.6, 41., 68.8, 12.8, 0), c(60.2, 40.2, 68., 12.4, 0), c(61.6, 38., 65.8, 11.4, 0)] if q == 0 else [c(58, 41., 68.8, 12.8, 0), c(61.6, 38., 65.8, 11.4, 0)]), rb, n))
    b = [c(-57., 34., 40., 9.5, 13.), c(-56.2, 36.4, 42.6, 10.8, 12.6), c(-54., 38.2, 47.4, 11.4, 10.4), c(-49.5, 40., 58.6, 12., 5.), c(-45.5, 40.6, 66., 12.4, 1.2), c(-43., 40.6, 68., 12.4, .1), c(-42.3, 39.8, 67.2, 12., .4), c(-42.2, 36.8, 63.6, 10.8)]; m.append(limb(b if q == 0 else [b[0], b[2], b[3], b[5], b[7]], rb, n)); m.append(limb([b[0], c(-56.9, 34., 40., 9.5, 13.)], rb, n, ends=(1, 0)))
    # ---- front: two coated lenses in a sunk plate
    h = [circle(13.2, P(q, 32, 14), (0, -y)) for y in (SIGHT, -16.)]; F = [plate(rrect(38., 65.8, 11.4, n), [inset(v, -.9) for v in h], 0, rb)] + [collar(v, .9, 0, rb) for v in h] + [well(v, 2.4, dk, None) for v in h]; m.append(lying(join(F)).move(0, 0, 61.6))
    for y, k in ((SIGHT, "lensviolet"), (-16., "lensteal")): m.append(lying(eye_(13.1, q, me, k, 1., 9.)).move(0, y, 59.8))
    if q == 0: m.append(word("LASER APERTURE", 1.5, idim, .16).move(0, -32., 61.6 + PRINT))
    # ---- eyepiece: ring for the diopters, soft cup, lens
    E = lambda e: e.rx(-90).move(0, SIGHT, -57); m.append(E(turn([(15.2, -1.), (15.2, .8), (16.4, 1.2), (16.6, 1.6), (16.6, 5.2), (16.2, 5.8), (14.8, 6.)] if q == 0 else [(15.4, -1), (16.5, 1.4), (16.5, 5.6), (14.8, 6.)], P(q, 40, 16), dk, 30., flute=(20, .5, 1.5, 5.3) if q == 0 else None)))
    m.append(E(turn([(14.8, 6.), (15.6, 6.4), (16.8, 8.6), (17.2, 11.), (16.9, 12.2), (16., 12.8), (15., 12.5), (13.8, 10.4), (12., 8.), (11.4, 6.4), (11.2, 4.)] if q == 0 else [(14.8, 6.), (17., 9.), (17., 12.2), (15.4, 12.6), (11.4, 6.4), (11.2, 4.)], P(q, 28, 14), rb, 50.))); m.append(E(turn([(11.3, 4.6), (10.4, 5.1), (6., 5.9), (0, 6.2)], P(q, 28, 12), I["lensviolet"], 60.))); m.append(E(turn([(11.2, 4.), (8.2, 1.5), (7.6, -2.), (0, -2.)] if q == 0 else [(11.2, 4.), (0, 3.)], P(q, 28, 12), bk, 40.)))
    # ---- left side: the display under its glass, what the thing is called
    w, d, x, y, z = LCD; o = rrect(39., 53., 6., n, (-y, z)); v = rrect(d + 2.4, w + 2.4, 2., P(q, 3, 1), (-y, z)); m.append(aside(join([skin([at_y(o, 18.6), at_y(o, 20.4), at_y(inset(o, .5), 21.), at_y(inset(o, 1.2), 21.2)] if q == 0 else [at_y(o, 18.6), at_y(o, 20.6), at_y(inset(o, 1.2), 21.2)], dk), plate(inset(o, 1.2), [inset(v, -.6)], 21.2, dk), collar(v, .6, 21.2, dk), well(v, .75, bk, I["lcd"], 21.2)])))
    S_ = lambda e: e.ry(90); m.append(S_(word("LASER HYPSOMETER", 2., iw, .17).move(3., -14.7, 21.2 + PRINT))) if q == 0 else None
    if q == 0: m.append(S_(join([word("6X21", 2.2, iw, .16, 0.).move(-26., -20., 19. + PRINT), word("0.5-500 M", 1.6, iw, .16, 1.).move(33., -19.8, 19. + PRINT)]))); m += [aside(bolt(1.5, 0, kind=4)).move(18.95, yy, zz) for yy, zz in ((17.6, 31.), (17.6, -37.), (-17., 31.), (-17., -37.))]
    # ---- right side: a soft pad with ribs for the hand
    o = rrect(44., 60., 9., n, (0, -4.)); m.append(aside(join([pad(o, 1.3, .6, rb, P(q, 2, 1), 18.8)] + [pad(pill(33. - 5 * abs(i) ** 1.5 * .35, 2.6, P(q, 2, 1), (0, -4. + i * 6.)), .8, .4, rb, 1, 20.1) for i in range(-4, 5)]), -1))
    # ---- top: a deck with the two keys (parts of their own)
    o = rrect(25., 60., 8., n, (0, 1.)); k1, k2 = pill(20.4, 12.4, P(q, 6, 3)).dot([[0, 1], [-1, 0]]) + [0, FIRE[2]], circle(5.2, P(q, 24, 12), (0, MODE[2])); m += [skin([at_y(o, 32.), at_y(o, 33.6), at_y(inset(o, .35), 34.15), at_y(inset(o, 1.), DECKTOP)] if q == 0 else [at_y(o, 32.), at_y(o, 33.8), at_y(inset(o, 1.), DECKTOP)], rb), plate(inset(o, 1.), [inset(k, -.7) for k in (k1, k2)], DECKTOP, rb)] + [collar(k, .7, DECKTOP, rb) for k in (k1, k2)] + [well(k, 1.3, dk, bk, DECKTOP) for k in (k1, k2)]
    if q == 0: m += [label("MODE", 1.6, 0, -22.4, iw, .17, DECKTOP), label("MEASURE", 1.6, 0, 25.6, iw, .17, DECKTOP)]
    # ---- underneath: door of the battery, thread for a tripod, what the law wants to be written there
    B = [turn([(10.6, -.4), (10.6, .5), (10., .9), (8.6, 1.), (8., .6), (0, .6)] if q == 0 else [(10.6, -.4), (10.2, .9), (0, .9)], P(q, 32, 14), dk).move(0, 0, -19)] + ([box(11., .3, 2., 0, bk).move(0, .55, -19)] if q == 0 else [])
    B += [turn([(6.4, -.4), (6.4, .4), (5.8, .8), (3.5, .8), (3.2, .5), (3.2, .05)] if q == 0 else [(6.4, -.4), (6., .8), (3.2, .8), (3.2, .05)], P(q, 24, 10), al).move(0, 0, 25), lid(at_y(circle(3.25, 12, (0, 25)), .08), bk)]
    if q == 0: B += [onto(word(t_, 1.25, iw, .16), PRINT).ry(90).move(x_, 0, 5.) for t_, x_ in (("CLASS 1 LASER PRODUCT", -2.6), ("DO NOT STARE INTO BEAM", 0.), ("905 NM   3 V CR2", 2.6))] + [bolt(1.4, 0, kind=4).move(x_, 0, z_) for x_ in (-7.4, 7.4) for z_ in (-37, 34)]
    m.append(join(B).rz(180).move(0, -31.8, 0))
    if q == 0: a = np.radians(np.linspace(-20, 200, 9)); m.append(tube(np.c_[LUG[0] + 3.4 * np.cos(a), LUG[1] + 2.4 - 4.4 * np.sin(a), np.full(9, LUG[2])], .85, 6, I["stainless"]))
    return held(join(m))


@part("hypso_fire", SMALL)
def fire(q):
    """Key that measures. Origin in the middle of its opening, level with the deck; it goes down by 1 mm."""
    e = pill(19.6, 11.6, P(q, 6, 3, 1)).dot([[0, 1], [-1, 0]]); m = [pad(e, 2.6, 1., I["uavpale"], P(q, 2, 1), -1.2)]
    if q == 0: m += [onto(ink([(-2.6, -2.2), (2.6, -2.2), (0, 2.6)], .5, I["liner"], True), 1.4 + PRINT).ry(180).move(0, 0, .4)] + [box(6.6, .4, .7, .1, I["uavpale"], foot=True).move(0, 1.4, z) for z in (-7.4, -6., 6., 7.4)]
    return join(m)


@part("hypso_mode", SMALL)
def mode(q):
    """The small key behind it; the same."""
    m = [turn([(4.8, -1.8), (4.8, .3), (4.3, .9), (3.2, 1.), (0, .8)] if q == 0 else [(4.8, -1.8), (4.4, .9), (0, .9)], P(q, 24, 12, 6), I["uavdark"], 40.)]
    if q == 0: m.append(onto(word("M", 2.8, I["ink"], .15), .95 + PRINT).ry(180).move(0, 0, -1.4))
    return join(m)


@part("hypso_strap", SMALL)
def strap(q):
    """Loop for the wrist. Origin where it hangs in the steel eye of the case; it falls along -Y, 175 mm long, and can swing about the origin."""
    rb, cl = I["softrubber"], I["webbing"]; p = spline([(0, -30, 0), (13, -56, 0), (27, -104, 1), (20, -152, 0), (0, -172, 0), (-20, -152, 0), (-27, -104, -1), (-13, -56, 0)], P(q, 5, 2, 1), True); m = [tube(p, 1., 4, cl, True, ph=np.pi / 4, flat=(1.1, 4.4))]
    m.append(tube([(0, -30, 1.2), (0, -7, 1.7), (0, 0, 1.75), (0, 1.24, 1.24), (0, 1.75, 0), (0, 1.24, -1.24), (0, 0, -1.75), (0, -7, -1.7), (0, -30, -1.2)] if q == 0 else [(0, 0, 0), (0, -30, 0)], .9 if q == 0 else 1.5, P(q, 5, 4, 3), cl, cap=False)); return join(m + ([limb([(24., 6., 7., 2., 0), (25., 9.4, 8., 3., 0), (34., 9.4, 8., 3., 0), (35.4, 7., 6., 2., 0)], rb, 3, ends=(1, 1)).rx(90)] if q == 0 else [box(8.6, 10., 7., 0, rb).move(0, -35., 0)]))
