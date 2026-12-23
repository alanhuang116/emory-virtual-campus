"""A wheelchair, of the light rigid kind that people drive with their own hands → added to .cache/work/characters/bags/things/ (things.bin and its pictures).

  python -I -X utf8 build_chair.py [--in folder] [--out folder]          (after build_things.py)

chair: frame, seat, back, footrest; origin on the ground midway between the wheels, Z forward, X left      wheel: tyre, rim, spokes and handrim; origin RISE below its middle, X outwards
caster: fork and small wheel; origin on the ground under the pin it swivels about, the wheel behind it.     Metres.  Every level of detail is a mesh of its own.
Sizes are those of usual chairs (24 inch wheels, seat 40 x 40 cm, the seat 5 cm lower behind than in front); the shape follows no maker's model.  Made for this project (CC0).
"""
import os, sys
sys.path.insert(0, os.environ.get('CH_TOOLS') or os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from common import *
from build_people import ao_bake

A = 2048; ACCENT = 5; KIND_CLOTH, KIND_HARD = 0, 5; unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
# pictures of the things' atlas that are used here (build_things.py), and new ones in its empty corner
BOX = dict(metal=[1456, 1762, 1700, 1900], steel=[736, 1516, 1096, 1660], black=[1112, 1486, 1240, 1614], nylon=[736, 1684, 1090, 2032], tyre=[1112, 1684, 1440, 1840], paint=[1112, 1860, 1440, 2032], fibre=[1456, 1916, 1700, 2032])

# --- sizes: src/characters/chair.ts knows the first line too ------------------------------------------------------------------------------------
WHEEL, HANDRIM, OUT, CAMBER, HALF = 0.305, 0.262, 0.032, np.radians(3.0), 0.281      # radius of the wheel and of the handrim's middle line, how far that is outside of the wheel, the wheel's lean, half the distance of the contact points
RISE = 0.31                                                                             # so much higher than its middle is the wheel written down (chair.ts takes it off again)
PIN, TRAIL, SMALL = (0.207, 0.335), 0.048, 0.0635                                    # the casters' pins (x, z), how far their wheels trail, radius
RAIL = [(0.203, 0.388, -0.105), (0.203, 0.456, 0.385), (0.150, 0.092, 0.462)]        # one side of the frame: behind, the knee, the footrest
rail = lambda z: 0.388 + (np.asarray(z) + 0.105) / 0.49 * 0.068                      # height of the seat's tubes
hub = (HALF - WHEEL * np.sin(CAMBER), WHEEL * np.cos(CAMBER))

# how fine: sides of a thick and of a thin tube, points of a bend, sides of a wheel, points across the tyre, sides of the handrim, of a spoke, steps of a rounded edge, sides of a small wheel
FINE = [dict(t=8, s=6, b=5, w=40, y=6, h=6, k=4, r=2, small=16), dict(t=6, s=4, b=3, w=30, y=4, h=4, k=3, r=1, small=12), dict(t=3, s=3, b=1, w=18, y=3, h=3, k=0, r=0, small=7), dict(t=3, s=0, b=1, w=11, y=2, h=0, k=0, r=0, small=0)]


class Mesh:
    def __init__(self): self.p, self.n, self.uv, self.t, self.s, self.k, self.c = [], [], [], [], [], [], 0
    def add(self, P, uv, tri, N, box, slot=0, kind=KIND_HARD):
        P, N = np.asarray(P, float), unit(np.asarray(N, float)); f = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]); ok = np.linalg.norm(f, axis=1) > 1e-11; tri, f = tri[ok], f[ok]; bad = (f * N[tri].sum(1)).sum(1) < 0; tri = tri.copy(); tri[bad] = tri[bad][:, [0, 2, 1]]
        b = np.array(BOX[box], float); m = 6; self.p.append(P); self.n.append(N); self.uv.append((b[:2] + m + np.clip(uv, 0, 1) * (b[2:] - b[:2] - 2 * m)) / A); self.t.append(tri + self.c); self.s.append(np.full(len(P), slot)); self.k.append(np.full(len(P), kind)); self.c += len(P)
    def arrays(self): return dict(pos=np.concatenate(self.p), nrm=np.concatenate(self.n), uv=np.concatenate(self.uv), tri=np.concatenate(self.t), slot=np.concatenate(self.s), kind=np.concatenate(self.k))
    def both(self, P, uv, tri, N, box, slot=0, kind=KIND_HARD):   # and the same on the other side
        self.add(P, uv, tri, N, box, slot, kind); self.add(P * [-1, 1, 1], uv, tri, N * [-1, 1, 1], box, slot, kind)


def bend(path, radii, n):
    """Corners of a tube, rounded: n points on each arc (1: the corner itself)."""
    P = np.asarray(path, float); out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]; u, v = unit(a - b), unit(c - b); half = np.arccos(np.clip(u @ v, -1, 1)) / 2; r = radii[i - 1]
        if n < 2 or r <= 0: out.append(b); continue
        l = min(r / np.tan(half), 0.49 * np.linalg.norm(a - b), 0.49 * np.linalg.norm(c - b)); r = l * np.tan(half); m = b + unit(u + v) * r / np.sin(half); p, q = b + u * l - m, b + v * l - m; w = np.arccos(np.clip(unit(p) @ unit(q), -1, 1))
        out += [m + (np.sin((1 - s) * w) * p + np.sin(s * w) * q) / np.sin(w) for s in np.linspace(0, 1, n)]
    return np.array(out + [P[-1]])


def tube(path, r, sides, cap=(True, True), flat=1.0, up=(0.13, 0.21, 0.97), turn=0.0):
    """Round tube along a path. flat: narrower across `up` × path."""
    p = np.asarray(path, float); n = len(p); d = unit(np.diff(p, axis=0)); T = unit(np.concatenate([d[:1], d[:-1] + d[1:], d[-1:]])); r = np.broadcast_to(r, n).astype(float); a = np.zeros((n, 3)); a[0] = unit(np.cross(T[0], up))
    for i in range(1, n): v = a[i - 1]; a[i] = unit(v - T[i] * (v @ T[i]))
    b = np.cross(T, a); th = turn + np.arange(sides + 1) / sides * 2 * np.pi; N = a[:, None] * np.cos(th)[None, :, None] + b[:, None] * np.sin(th)[None, :, None]; O = N.copy(); O[..., :] = a[:, None] * np.cos(th)[None, :, None] + b[:, None] * np.sin(th)[None, :, None] * flat
    for i in range(1, n - 1):   # keep its width in a corner
        k = unit(d[i] - d[i - 1]) if np.linalg.norm(d[i] - d[i - 1]) > 1e-6 else None
        if k is not None: s = 1 / max(0.5, np.sqrt((1 + d[i] @ d[i - 1]) / 2)); O[i] += (O[i] @ k)[:, None] * (s - 1) * k
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); u, v = np.meshgrid(np.arange(sides + 1) / sides, s / s[-1]); P = p[:, None] + O * r[:, None, None]; i = (np.arange(n - 1)[:, None] * (sides + 1) + np.arange(sides)).ravel(); k = sides + 1; tri = np.concatenate([np.stack([i, i + 1, i + k], 1), np.stack([i + 1, i + k + 1, i + k], 1)])
    P, N, uv = P.reshape(-1, 3), N.reshape(-1, 3), np.stack([u.ravel(), v.ravel()], 1)
    for e, on in ((0, cap[0]), (n - 1, cap[1])):
        if not on: continue
        c = len(P); ring = P[e * k:e * k + sides]; nn = -T[0] if e == 0 else T[-1]; P = np.concatenate([P, ring]); N = np.concatenate([N, np.repeat(nn[None], sides, 0)]); uv = np.concatenate([uv, np.stack([0.5 + 0.2 * np.cos(th[:-1]), 0.5 + 0.2 * np.sin(th[:-1])], 1)]); tri = np.concatenate([tri, np.stack([np.full(sides - 2, c), c + np.arange(1, sides - 1), c + np.arange(2, sides)], 1)])
    return P, uv, tri, N


def lathe(prof, segs, side=1, turn=0.0, axis=0):
    """Turned about an axis (0: X, 1: Y). prof: (along the axis, radius); side 1: the surface looks to the left of the direction in which the profile runs."""
    q = np.asarray(prof, float); m = len(q); d = np.diff(q, axis=0); n = np.stack([-d[:, 1], d[:, 0]], 1); n = unit(n) * side; n = unit(np.concatenate([n[:1], n[:-1] + n[1:], n[-1:]])); th = turn + np.arange(segs + 1) / segs * 2 * np.pi; c, s = np.cos(th), np.sin(th)
    P = np.stack([np.repeat(q[:, :1], segs + 1, 1), q[:, 1:] * c, q[:, 1:] * s], -1); N = np.stack([np.repeat(n[:, :1], segs + 1, 1), n[:, 1:] * c, n[:, 1:] * s], -1); l = np.concatenate([[0], np.cumsum(np.linalg.norm(d, axis=1))]); u, v = np.meshgrid(np.arange(segs + 1) / segs, l / l[-1]); i = (np.arange(m - 1)[:, None] * (segs + 1) + np.arange(segs)).ravel(); k = segs + 1
    P, N = P.reshape(-1, 3), N.reshape(-1, 3); sw = (lambda x: x[:, [1, 0, 2]] * [-1, 1, 1]) if axis == 1 else (lambda x: x); return sw(P), np.stack([u.ravel(), v.ravel()], 1), np.concatenate([np.stack([i, i + 1, i + k], 1), np.stack([i + 1, i + k + 1, i + k], 1)]), sw(N)


def pad(size, r, nr, cells):
    """A box with rounded edges: r radius, nr steps of the rounding (0: sharp), cells: how often each axis is divided."""
    S = np.array(size, float) / 2; out = []
    def line(h, n):
        c = np.linspace(-(h - r), h - r, n + 1) if nr else np.linspace(-h, h, n + 1); return np.concatenate([-(h - r) - r * np.tan(np.radians(np.linspace(45, 0, nr + 1)[:-1])), c, (h - r) + r * np.tan(np.radians(np.linspace(0, 45, nr + 1)[1:]))]) if nr else c
    for ax in range(3):
        i, j = (ax + 1) % 3, (ax + 2) % 3; a, b = line(S[i], cells[i]), line(S[j], cells[j]); u, v = np.meshgrid(a, b); n, m = len(a), len(b); q = np.arange((m - 1) * n).reshape(m - 1, n)[:, :-1].ravel(); t = np.concatenate([np.stack([q, q + 1, q + n], 1), np.stack([q + 1, q + n + 1, q + n], 1)])
        for sg in (-1, 1):
            P = np.zeros((n * m, 3)); P[:, ax] = sg * S[ax]; P[:, i] = u.ravel(); P[:, j] = v.ravel(); I = np.clip(P, -(S - r), S - r) if nr else P * 0; N = unit(P - I) if nr else np.eye(3)[ax][None].repeat(len(P), 0) * sg
            if nr: P = I + N * r
            out.append((P, np.stack([(u.ravel() / S[i] + 1) / 2, (v.ravel() / S[j] + 1) / 2], 1), t, N))
    c = np.cumsum([0] + [len(o[0]) for o in out]); return np.concatenate([o[0] for o in out]), np.concatenate([o[1] for o in out]), np.concatenate([o[2] + k for o, k in zip(out, c)]), np.concatenate([o[3] for o in out])


def bent(g, f):
    """The same mesh after a map of space, with normals to match."""
    P, uv, t, N = g; h = 1e-4; Q = f(P); a = unit(np.cross(N, np.where(np.abs(N[:, :1]) < 0.8, [[1.0, 0, 0]], [[0, 1.0, 0]]))); b = np.cross(N, a); return Q, uv, t, unit(np.cross(f(P + a * h) - Q, f(P + b * h) - Q))


# --- the wheel ------------------------------------------------------------------------------------------------------------------------------------
def wheel(l):
    q, m, w = FINE[l], Mesh(), FINE[l]['w']; R = WHEEL; th = np.linspace(0, 2 * np.pi, w + 1); T = {6: [(-.0114, .2832), (-.0130, .2900), (-.0095, .3010), (0, .3050), (.0095, .3010), (.0130, .2900), (.0114, .2832)], 4: [(-.0125, .2835), (-.0105, .3000), (0, .3052), (.0105, .3000), (.0125, .2835)], 3: [(-.0125, .284), (-.009, .304), (.009, .304), (.0125, .284)], 2: [(-.0125, .283), (0, .306), (.0125, .283)]}[q['y']]
    m.add(*lathe(T, w), 'tyre'); inner = [(.0118, .284), (.0095, .268), (0, .2635), (-.0095, .268), (-.0118, .284)] if l == 0 else [(.0125, .284), (0, .264), (-.0125, .284)]; m.add(*lathe(inner, w), 'black')   # the inside of the rim looks to the hub
    if q['h']:
        c = np.stack([0 * th + OUT, HANDRIM * np.cos(th), HANDRIM * np.sin(th)], 1); s = q['h']; ph = np.arange(s + 1) / s * 2 * np.pi; O = np.stack([np.sin(ph)[None].repeat(w + 1, 0), np.cos(ph)[None] * np.cos(th)[:, None], np.cos(ph)[None] * np.sin(th)[:, None]], -1); P = c[:, None] + O * 0.0095; i = (np.arange(w)[:, None] * (s + 1) + np.arange(s)).ravel(); u, v = np.meshgrid(np.arange(s + 1) / s, th / 2 / np.pi); m.add(P.reshape(-1, 3), np.stack([u.ravel(), v.ravel()], 1), np.concatenate([np.stack([i, i + 1, i + s + 1], 1), np.stack([i + 1, i + s + 2, i + s + 1], 1)]), O.reshape(-1, 3), 'metal')
    if l < 2:   # what holds the handrim
        for k in range(6): a = (k + 0.5) / 6 * 2 * np.pi; d = np.array([0, np.cos(a), np.sin(a)]); m.add(*tube([d * .2705 + [.0090, 0, 0], d * .2655 + [.0205, 0, 0], d * HANDRIM + [OUT - .004, 0, 0]] if l == 0 else [d * .270 + [.0095, 0, 0], d * HANDRIM + [OUT - .004, 0, 0]], .0045, 4 if l == 0 else 3, (False, False)), 'metal')
        n = 11 if l == 0 else 7; m.add(*lathe([(-.034, .008), (-.033, .0245), (-.024, .0245), (-.019, .0165), (.019, .0165), (.024, .0245), (.033, .0245), (.036, .012)] if l == 0 else [(-.034, .010), (-.030, .0245), (-.018, .0190), (.018, .0190), (.030, .0245), (.036, .010)], n), 'black'); m.add(*lathe([(.035, .0115), (.045, .0110), (.047, .0005)], n), 'metal')
    elif l == 2: m.add(*lathe([(-.034, .004), (-.026, .024), (.026, .024), (.040, .004)], 6), 'black')
    # twelve stout fibre spokes, crossing in pairs
    if l < 3:
        for k in range(12):
            a, sg = k / 12 * 2 * np.pi, 1 if k % 2 else -1; h = a - sg * np.radians(48); p = np.array([sg * .023, .0215 * np.cos(h), .0215 * np.sin(h)]); e = np.array([0, .2665 * np.cos(a), .2665 * np.sin(a)])
            if q['k']: m.add(*tube([p, e], .0026 if l == 0 else .0028, q['k'], (False, False)), 'fibre')
            else:
                t = unit(np.cross(e - p, [1.0, 0, 0])) * .0032
                for sd in (-1, 1): m.add(np.array([p - t, p + t, e + t, e - t]), np.array([[0, 0], [1, 0], [1, 1], [0, 1.0]]), np.array([[0, 1, 2], [0, 2, 3]]), np.tile([sd, 0.05, 0.05], (4, 1)), 'fibre')
    return m.arrays()


# --- the small wheel in its fork --------------------------------------------------------------------------------------------------------------------
def caster(l):
    q, m = FINE[l], Mesh(); R, n = SMALL, q['small']; at = np.array([0, R, -TRAIL])
    def put(g, *a): P, uv, t, N = g; m.add(P + at, uv, t, N, *a)
    if l == 3: m.add(*tube([(0, 0.004, -TRAIL), (0, 2 * R, -TRAIL)], .058, 4, (False, False), 0.27, (1, 0, 0), np.pi / 4), 'black'); return m.arrays()
    if l == 2: put(lathe([(-.013, .030), (-.013, .055), (0, R + .001), (.013, .055), (.013, .030)], n), 'tyre'); put(lathe([(-.013, .032), (-.013, .0005)], n, -1), 'metal'); put(lathe([(.013, .0005), (.013, .032)], n, -1), 'metal'); m.both(*tube([(.0185, .172, -.004), (.0185, R, -TRAIL)], .0085, 3, (False, False), 0.4, (1, 0, 0)), 'black'); return m.arrays()
    put(lathe([(-.0125, .042), (-.0155, .053), (-.0085, .0630), (.0085, .0630), (.0155, .053), (.0125, .042)] if l == 0 else [(-.0135, .042), (-.0110, .0625), (.0110, .0625), (.0135, .042)], n), 'tyre')
    for s in (1, -1): put(lathe([(s * .0125, .0425), (s * .0080, .038), (s * .0085, .017), (s * .0140, .0005)] if l == 0 else [(s * .0130, .0425), (s * .0120, .0005)], n, -s), 'metal')
    # fork: crown and two blades, and the pin in its cap
    m.add(*bent(pad((.046, .013, .034), 0, 0, (1, 1, 1)), lambda P: P + [0, .1585, -.004]), 'black')
    for s in (1, -1): m.add(*tube(bend([(s * .0205, .160, -.004), (s * .0205, .138, -.010), (s * .0195, R + .002, -TRAIL)], [.03], 3 if l == 0 else 1), .0115, 6 if l == 0 else 4, (False, True), 0.26, (1, 0, 0)), 'black')
    put(lathe([(-.0245, .0005), (-.0235, .0060), (-.0205, .0060)], 5, 1), 'metal'); put(lathe([(.0205, .0060), (.0235, .0060), (.0245, .0005)], 5, 1), 'metal'); m.add(*lathe([(.163, .0125), (.1775, .0125)], 8 if l == 0 else 5, axis=1), 'metal'); return m.arrays()


# --- frame, seat and back --------------------------------------------------------------------------------------------------------------------------
def frame(l):
    q, m = FINE[l], Mesh(); t, s, n = q['t'], q['s'], q['b']; P3 = [np.array(p) for p in RAIL]; mir = lambda p: np.array(p) * [-1, 1, 1]; paint = lambda g, both=False: (m.both if both else m.add)(*g, 'paint', ACCENT)
    if l < 3:   # one long tube: from behind along the seat, down to the footrest, across and back
        low = np.array([.137, .070, .467]); paint(tube(bend([P3[0], P3[1], P3[2], low * [0.78, 1, 1], mir(low * [0.78, 1, 1]), mir(P3[2]), mir(P3[1]), mir(P3[0])], [.075, .03, .03, .03, .03, .075], n), .0143, t))
        paint(tube(bend([(.203, .298, -.004), (.2065, .216, .335), (.1700, .206, .4375)], [.03], 2 if l < 2 else 1), .0125, max(3, t - 2), (l < 2, False)), True)
        m.add(*tube([(-.2255, hub[1], 0), (.2255, hub[1], 0)], .0175, t), 'paint', ACCENT)
        g = lathe([(.171, .0165), (.174, .0185), (.250, .0185), (.253, .0165), (.254, .0005)] if l == 0 else [(.172, .0185), (.253, .0185), (.254, .0005)] if l == 1 else [(.172, .019), (.253, .019)], 10 if l == 0 else 6 if l == 1 else 4, axis=1); m.both(g[0] + [PIN[0], 0, PIN[1]], g[1], g[2], g[3], 'paint', ACCENT)
        m.both(*bent(pad((.013, .118, .046), 0, 0, (1, 1, 1)), lambda P: P + [.203, .352, 0]), 'metal')   # what holds the axle under the seat
        m.add(*tube([(-.200, .418, .300), (.200, .418, .300)], .0115, s, (False, False)), 'paint', ACCENT)
    # the back: two upright tubes, a padded cloth between them, and its straps behind
    cane = [(.198, .392, -.094), (.198, .600, -.119), (.198, .802, -.150)]; back = lambda y: np.interp(y, [.392, .600, .802], [-.094, -.119, -.150])
    if l < 2: m.both(*tube(cane, .0118, 7 if l == 0 else 4), 'black')
    elif l == 2: m.both(*tube(cane[::2], .0125, 3), 'black')
    w, h = .415, .318; mid = .640
    def hang(P):   # sags backwards in the middle
        y = P[:, 1] + mid; x = P[:, 0] / (w / 2); sag = .036 * (1 - np.clip(np.abs(x), 0, 1) ** 2.2) * (0.72 + 0.28 * np.cos((P[:, 1] / h) * np.pi)); return np.stack([P[:, 0], y, back(y) - sag + P[:, 2] + 0.004], 1)
    m.add(*bent(pad((w, h, .030 if l < 3 else .03), .0145, q['r'], (6 if l == 0 else 3 if l == 1 else 2, 3 if l == 0 else 1, 1)), hang), 'nylon', 0, KIND_CLOTH)
    if l == 0:
        for y in (-.105, 0.0, .105): m.add(*bent(pad((.372, .048, .005), 0, 0, (6, 1, 1)), lambda P, y=y: hang(P + [0, y, -.0165])), 'black', 0, KIND_CLOTH)
        paint(tube(bend([(-.198, .455, -.101), (-.198, .455, -.128), (.198, .455, -.128), (.198, .455, -.101)], [.02, .02], 3), .009, 6, (False, False)))
    elif l == 1: paint(tube([(-.198, .455, -.115), (.198, .455, -.115)], .009, 4, (False, False)))
    # the seat: cloth between the tubes and a cushion on it that gives way under the legs
    c = (.396, .058, .425); zc = .110
    def lie(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2] + zc; top = np.clip(y / c[1] + 0.5, 0, 1); dip = .011 * (np.exp(-((np.abs(x) - .088) / .058) ** 2)) * np.clip((.36 - z) / .12, 0, 1) + .010 * np.exp(-((z - .02) / .13) ** 2 - (x / .15) ** 2); return np.stack([x, rail(z) + .006 + c[1] / 2 + y - dip * top + .006 * np.clip((z - .22) / .1, 0, 1) * top, z], 1)
    if l < 3: m.add(*bent(pad(c, .017, q['r'], (6 if l == 0 else 4 if l == 1 else 1, 1, 5 if l == 0 else 3 if l == 1 else 1)), lie), 'nylon', 0, KIND_CLOTH)
    if l == 0: m.add(*bent(pad((.392, .006, .400), 0, 0, (4, 1, 2)), lambda P: np.stack([P[:, 0], rail(P[:, 2] + zc) - .008 - .012 * (1 - (P[:, 0] / .196) ** 2) + P[:, 1], P[:, 2] + zc - .006], 1)), 'black', 0, KIND_CLOTH)
    # what keeps the clothes off the wheels
    if l < 3:
        k = 9 if l == 0 else 5 if l == 1 else 3; z = np.linspace(-.115, .175, k); top = np.sqrt(np.maximum(0, .243 ** 2 - (z - .012) ** 2)) + hub[1] - .035 - .030 * np.clip((z - .05) / .13, 0, 1); low = rail(z) - .012; top = np.maximum(top, low + .02); u = (z - z[0]) / (z[-1] - z[0])
        for sd in (1, -1): x = np.full(k, .2225 + .0011 * sd); m.both(np.concatenate([np.stack([x, low, z], 1), np.stack([x, top, z], 1)]), np.concatenate([np.stack([u, 0 * u], 1), np.stack([u, 0 * u + 1], 1)]), np.concatenate([np.stack([np.arange(k - 1), np.arange(1, k), np.arange(k - 1) + k], 1), np.stack([np.arange(1, k), np.arange(1, k) + k, np.arange(k - 1) + k], 1)]), np.tile([float(sd), 0.02, 0], (2 * k, 1)), 'black')
    # footrest, a strap behind the calves, brakes
    if l < 3:
        tilt = np.radians(6); foot = lambda P: np.stack([P[:, 0] * (1 - 0.10 * np.clip(P[:, 2] / .07, -1, 1)), .0885 + P[:, 1] + np.sin(tilt) * P[:, 2], .478 + np.cos(tilt) * P[:, 2]], 1); m.add(*bent(pad((.262, .007, .142), .0025, 1 if l == 0 else 0, (1, 1, 1)), foot), 'black')
        a = np.linspace(-1, 1, 9 if l == 0 else 5 if l == 1 else 3); p = np.stack([.178 * a, 0 * a + .305, .424 - .034 * (1 - a ** 2)], 1); hw = .026
        for sd in (1, -1): d = np.stack([0 * a, 0 * a, 0 * a + sd], 1); m.add(np.concatenate([p - [0, hw, -.0012 * sd], p + [0, hw, .0012 * sd]]), np.concatenate([np.stack([(a + 1) / 2, 0 * a], 1), np.stack([(a + 1) / 2, 0 * a + 1], 1)]), np.concatenate([np.stack([np.arange(len(a) - 1), np.arange(1, len(a)), np.arange(len(a) - 1) + len(a)], 1), np.stack([np.arange(1, len(a)), np.arange(1, len(a)) + len(a), np.arange(len(a) - 1) + len(a)], 1)]), np.concatenate([d, d]), 'nylon', 0, KIND_CLOTH)
    if l < 2:
        m.both(*bent(pad((.022, .030, .046), 0, 0, (1, 1, 1)), lambda P: P + [.2265, .398, .292]), 'metal')
        if l == 0: m.both(*tube(bend([(.236, .402, .300), (.240, .418, .335), (.240, .424, .385)], [.02], 3), .0042, 6), 'metal'); m.both(*tube([(.240, .4235, .372), (.240, .4250, .412)], .0072, 7), 'black'); m.both(*tube([(.2375, .385, .286), (.268, .383, .283)], .0065, 7), 'metal')
        else: m.both(*tube([(.238, .404, .300), (.240, .425, .410)], .0055, 3), 'black')
    if l == 3:   # far away: the seat, two legs of the frame and the footrest
        m.add(*bent(pad((.40, .075, .44), 0, 0, (1, 1, 1)), lambda P: np.stack([P[:, 0], rail(P[:, 2] + .11) + .018 + P[:, 1], P[:, 2] + .11], 1)), 'nylon', 0, KIND_CLOTH); m.both(*tube([(.203, .400, .355), (.135, .078, .470)], .0165, 3, (False, False)), 'paint', ACCENT); m.both(*tube([(.203, .300, 0), (.200, .205, .420)], .0145, 3, (False, False)), 'paint', ACCENT); m.add(*bent(pad((.262, .014, .13), 0, 0, (1, 1, 1)), lambda P: P + [0, .082, .475]), 'black')
    return m.arrays()


# --- shade in the corners: from the chair as it stands ------------------------------------------------------------------------------------------------
def place(g, at, turn=0.0, lean=0.0):
    c, s = np.cos(lean), np.sin(lean); R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]); cy, sy = np.cos(turn), np.sin(turn); R = R @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); return g['pos'] @ R.T + at, g['nrm'] @ R.T


def shade(P):
    """P[part] = four levels → 'ao' in each of them."""
    f, w, c = (P[k][1] for k in ('chair', 'wheel', 'caster')); parts = [(f['pos'], f['tri'])]; spots = {'wheel': [((hub[0], hub[1], 0), 0.0, CAMBER), ((-hub[0], hub[1], 0), np.pi, -CAMBER)], 'caster': [((PIN[0], 0, PIN[1]), 0, 0), ((-PIN[0], 0, PIN[1]), 0, 0)]}
    for k, g in (('wheel', w), ('caster', c)):
        for a in spots[k]: parts.append((place(g, *a)[0], g['tri']))
    ground = np.array([[-2, 0, -2], [2, 0, -2], [2, 0, 2.0], [-2, 0, 2]]); parts.append((ground, np.array([[0, 2, 1], [0, 3, 2]]))); T = np.concatenate([p[t] for p, t in parts]); W = np.ones(len(T)); legs = []
    for x in (.09, -.09): b, _, bt, _ = pad((.13, .13, .42), 0, 0, (1, 1, 1)); legs.append((b + [x, .52, .20])[bt])   # whoever sits in it darkens the seat a little
    body = np.concatenate(legs); T, W = np.concatenate([T, body]), np.concatenate([W, np.full(len(body), 0.35)])
    for k in P:
        for g in P[k]:
            if k == 'chair': g['ao'] = ao_bake(g['pos'], g['nrm'], T, W, 0.30, 64)
            else:
                p, n = place(g, *spots[k][0]); a = ao_bake(p, n, T, W, 0.30, 64)
                if k == 'wheel': r = np.hypot(g['pos'][:, 1], g['pos'][:, 2]); key = np.round(np.stack([g['pos'][:, 0], r, g['nrm'][:, 0]], 1) * [400, 400, 3]).astype(int); _, i = np.unique(key, axis=0, return_inverse=True); i = i.ravel(); a = (np.bincount(i, a) / np.bincount(i))[i]   # it turns: the same all round
                g['ao'] = a
            g['ao'] = np.clip(0.12 + 0.93 * g['ao'], 0, 1)


# --- pictures ---------------------------------------------------------------------------------------------------------------------------------------
def pictures(folder):
    from PIL import Image
    col, nor, dat = (np.array(Image.open(os.path.join(folder, n + '.png')).convert('RGB')) for n in ('color', 'normal', 'data')); r = np.random.default_rng(9); noise = lambda h, w, s: (lambda q: (q - q.mean()) / q.std())(cv2.GaussianBlur(r.normal(0, 1, (h, w)).astype(np.float32), (0, 0), s))
    def put(name, c, rough, dye, H=None, amp=1.0):
        x0, y0, x1, y1 = BOX[name]; h, w = y1 - y0, x1 - x0; c = np.broadcast_to(np.asarray(c, np.float32), (h, w, 3)); e = 7; iy, ix = np.clip(np.arange(-e, h + e), 0, h - 1), np.clip(np.arange(-e, w + e), 0, w - 1); s = np.s_[y0 - e:y1 + e, x0 - e:x1 + e]; g = np.ix_(iy, ix)
        col[s] = np.clip(lin2srgb(np.clip(c, 0, 1))[g] * 255 + 0.5, 0, 255); dat[s] = np.clip(np.dstack([np.broadcast_to(np.float32(rough), (h, w)), np.full((h, w), dye), np.zeros((h, w))])[g] * 255 + 0.5, 0, 255); n = np.dstack([0 * c[..., 0], 0 * c[..., 0], 1 + 0 * c[..., 0]])
        if H is not None: H = np.asarray(H, np.float32); n = np.dstack([-cv2.Sobel(H, cv2.CV_32F, 1, 0) * amp, -cv2.Sobel(H, cv2.CV_32F, 0, 1) * amp, np.ones_like(H)])
        nor[s] = np.clip(unit(n)[g] * 127.5 + 128, 0, 255)
    size = lambda n: (BOX[n][3] - BOX[n][1], BOX[n][2] - BOX[n][0]); h, w = size('nylon'); yy, xx = np.mgrid[0:h, 0:w]; over = (xx // 5 + yy // 5) % 2; weave = np.where(over, np.sin((xx % 5 + 0.5) / 5 * np.pi), np.sin((yy % 5 + 0.5) / 5 * np.pi)); 
    put('nylon', (0.030 * (0.72 + 0.36 * weave))[..., None] * [1, 1.0, 1.04], np.clip(0.80 - 0.10 * weave, 0, 1), 0.0, weave, 0.10); h, w = size('tyre'); put('tyre', (0.034 * (1 + 0.10 * noise(h, w, 2)))[..., None] * [1.02, 1, 0.97], 0.80, 0.0, noise(h, w, 1.2), 0.03)
    h, w = size('paint'); put('paint', np.full((h, w, 3), 0.42) * (1 + 0.01 * noise(h, w, 2))[..., None], 0.30, 1.0); h, w = size('fibre'); put('fibre', np.full((h, w, 3), 0.026) * (1 + 0.06 * noise(h, w, 1))[..., None], 0.50, 0.0); return col, nor, dat


def main():
    o = {a: sys.argv[sys.argv.index(a) + 1] for a in ('--in', '--out') if a in sys.argv}; src = o.get('--in') or os.path.join(WORK, 'bags', 'things'); out = o.get('--out') or src; os.makedirs(out, exist_ok=True)
    P = {n: [f(l) for l in range(4)] for n, f in (('chair', frame), ('wheel', wheel), ('caster', caster))}; shade(P)
    for n, L in P.items(): print(f'{n:7s}', ' '.join(f"{len(g['pos'])}v/{len(g['tri'])}t" for g in L), ' ', L[0]['pos'].min(0).round(3), '…', L[0]['pos'].max(0).round(3))
    print('whole chair', [len(P['chair'][l]['tri']) + 2 * len(P['wheel'][l]['tri']) + 2 * len(P['caster'][l]['tri']) for l in range(4)], 'triangles; vertices of all levels', sum(len(g['pos']) for L in P.values() for g in L), 'indices', 3 * sum(len(g['tri']) for L in P.values() for g in L))
    h, b = load_pack(os.path.join(src, 'things.bin')); names = [n for n in h['parts'] if n not in P]; new = {k: v for k, v in b.items() if k.split('.')[0] not in P}
    for g in P['wheel']: g['pos'] = g['pos'] + [0, RISE, 0]   # encode.mjs packs every mesh in one box that ends 5 cm below its origin
    for n, L in P.items():
        c = np.cumsum([0] + [len(g['pos']) for g in L]); k = c[-1]; cat = lambda f: np.concatenate([g[f] for g in L])
        new.update({f'{n}.pos': cat('pos').astype('<f4'), f'{n}.nrm': unit(cat('nrm')).astype('<f4'), f'{n}.uv': cat('uv').astype('<f4'), f'{n}.joints': np.zeros((k, 4), 'u1'), f'{n}.weights': np.tile(np.array([255, 0, 0, 0], 'u1'), (k, 1)), f'{n}.ao': np.clip(cat('ao') * 255, 0, 255).astype('u1'), f'{n}.slot': cat('slot').astype('u1'), f'{n}.kind': cat('kind').astype('u1'), f'{n}.opaque': (L[0]['tri']).astype('<u4')}); new.update({f'{n}.lod{l}': (g['tri'] + c[l]).astype('<u4').ravel() for l, g in enumerate(L)})
    maps = pictures(src); from PIL import Image
    for n, a in zip(('color', 'normal', 'data'), maps): Image.fromarray(a).save(os.path.join(out, n + '.png'), compress_level=1)
    save_pack(os.path.join(out, 'things.bin'), {'parts': names + list(P)}, new); print('→', out)


if __name__ == '__main__': main()
