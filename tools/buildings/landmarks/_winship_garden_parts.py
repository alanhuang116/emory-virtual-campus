"""Pieces of the healing garden beside the Winship Cancer Institute (centre_winship_garden.py): lines in plan, brown ledge stone laid stone by stone, slabs along a curve, water, teak benches, parasols.

Everywhere: a line has its outside on the right of its direction; heights are numbers, lists of (length, height) or functions of the length."""
import numpy as np
from shapely.geometry import Polygon, box as rect
from shapely.prepared import prep
from kit import *
from kit.mesh import earcut2, mat_id, unit
from kit.shapes import simplify

Z3 = np.array([0, 0, 1.0])
#: stones of the garden walls: material, share, middle and spread of the tint, and how its texture lies: so much finer than elsewhere (negative: turned, its grain level), or each stone as one sett of the pattern ("sett": round corners, dark edges, a tone of its own)
#: or in one brick of the picture ("brick": a rough natural face). Albedo in photographs 014 and 016: mean (.31, .23, .15), a tenth pale (.45, .37, .25), a tenth nearly black-brown
LEDGE = (("paver_cobble_tan", .36, 118, 100, "sett"), ("cast_stone_tan", .17, 15, 15, 2.2), ("paver_cobble_brown", .12, 110, 110, "sett"), ("stucco_brown", .12, 10, 10, 3.0), ("brick_buff", .11, 35, 35, "brick"), ("granite_mahogany", .012, 200, 55, 1.6), ("concrete_mauve", .012, 5, 5, 2.0), ("rubble_stone", .05, 20, 20, .7), ("wood_weathered", .04, 110, 90, -1.2))
FLAGS_ = (("road_concrete", .50, 120, 90, 2.0), ("stucco_taupe", .30, 25, 25, 2.5), ("cast_stone_tan", .20, 12, 12, 2.5))    # rough coping stones
BLUE = (("concrete_formed", 1.0, 16, 16),)                                # sawn bluestone, albedo in photograph 014 (.28, .27, .25)
MORTAR, MORTAR_T = "granite_umber", 0
FARSTONE, FAR_T = "paver_cobble_tan", 30


def pick(mix, rng):
    """One of a mixture: its number and a tint."""
    p = np.array([m[1] for m in mix]); i = int(rng.choice(len(mix), p=p / p.sum())); return i, float(np.clip(mix[i][2] + rng.uniform(-1, 1) * mix[i][3], 0, 255))


def level(v):
    """A height as a function of the length along a line."""
    if callable(v): return v
    if np.ndim(v): a = np.asarray(v, float); return lambda s: np.interp(s, a[:, 0], a[:, 1])
    return lambda s: np.full(np.shape(s), float(v))


class Line:
    """A line in plan as a function of its length. smooth: a soft curve through the points that may miss them by about sqrt(smooth) metres."""
    def __init__(self, P, smooth=None):
        P = np.asarray(P, float)[:, :2]
        if smooth is not None:
            from scipy.interpolate import splev, splprep
            u = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; k, _ = splprep(P.T, u=u, s=smooth * len(P), k=3); Q = np.array(splev(np.linspace(0, u[-1], int(u[-1] / .03) + 2), k)).T; Q[0], Q[-1] = P[0], P[-1]; P = Q
        P = P[np.r_[True, np.hypot(*np.diff(P, axis=0).T) > 1e-5]]; d = unit(np.diff(P, axis=0)); n = np.c_[d[:, 1], -d[:, 0]]; a, c = np.vstack([n[:1], n]), np.vstack([n, n[-1:]])
        self.P, self.N, self.M = P, n, (a + c) / np.maximum(1 + (a * c).sum(1), .35)[:, None]; self.S = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; self.L = float(self.S[-1])

    def __call__(self, s, off=0.0):
        """Plan points at the lengths s, moved `off` to the right."""
        f = lambda A: np.stack([np.interp(s, self.S, A[:, k]) for k in (0, 1)], -1); return f(self.P) + np.asarray(off, float)[..., None] * f(self.M)

    def normal(self, s): """Direction to the right."""; return self.N[np.clip(np.searchsorted(self.S, s, "right") - 1, 0, len(self.N) - 1)]
    def moved(self, off): return Line(self.P + off * self.M)
    def back(self): return Line(self.P[::-1])
    def square(self, r=.16):
        """The same line with straight ends: a soft curve is put back on its first and last point, and the tiny piece in between may turn away by 40 degrees, and with it the end of a wall."""
        k = (self.S < 1e-9) | (self.S > self.L - 1e-9) | ((self.S > r) & (self.S < self.L - r)); return Line(self.P[k])

    def near(self, q): """Length at which the line comes closest to a point."""; s = np.linspace(0, self.L, int(self.L / .01) + 2); return float(s[np.hypot(*(self(s) - np.asarray(q, float)[:2]).T).argmin()])

    def knots(self, tol, s0=0.0, s1=None, step=None):
        """Lengths at which it has to bend so that it is drawn within tol; step: and not farther apart than this."""
        s1 = self.L if s1 is None else s1; k = self.S[simplify(self.P, tol)]; k = [s0, *[v for v in k if s0 + .06 < v < s1 - .06], s1]
        return np.array(k) if step is None else np.unique(np.concatenate([np.linspace(a, c, max(1, int(np.ceil((c - a) / step - 1e-6))) + 1) for a, c in zip(k[:-1], k[1:])]))


def bends(s, tol, *heights):
    """The lengths s and those at which one of the heights (functions of the length) bends, so that it is drawn within tol."""
    v = np.linspace(s[0], s[-1], max(9, int((s[-1] - s[0]) / .05))); more = [v[simplify(np.c_[v, h(v)], tol)] for h in heights]; more = np.unique(np.concatenate(more)); return np.sort(np.r_[s, [q for q in more if np.abs(s - q).min() > .06]])


def face(b, line, lo, hi, mat, tint=None, lod=FINE, tol=.01, off=0.0, s0=0.0, s1=None, smooth=True, k=1.0):
    """Upright face along a line, seen from its right."""
    lo, hi = level(lo), level(hi); s = bends(line.knots(tol, s0, s1), max(tol, .02), hi); q = line(s, off); lo, hi = lo(s), hi(s); G = np.stack([np.c_[q, lo], np.c_[q, hi]], 1); uv = np.dstack([np.repeat(s[:, None], 2, 1), np.c_[lo, hi]]) * k; t = np.diff(line.P, axis=0)[:1]
    d = unit(np.diff(q, axis=0)); turn = np.degrees(np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1))) if len(d) > 1 else np.zeros(0); b.grid(G, mat, uv=uv, sharp_u=[i + 1 for i, v in enumerate(turn) if v > 28 or not smooth], tint=tint, lod=lod)


# ------------------------------------------------------------------------------------------------ stones
def skin(c, how, rng):
    """Texture coordinates of a stone with the corners c (metres): see LEDGE."""
    lo, hi = c.min(0), c.max(0)
    if how == "sett": return (rng.integers(0, 60, 2) * (1, 2) + (c - lo) / (hi - lo) * np.maximum(1, np.round((hi - lo) / rng.uniform((.15, .060), (.27, .105))))) * (.21, .16)      # as many flat stones as fit
    if how == "brick": return (rng.integers(0, 60, 2) * (1, 2) + (.06, .12) + (c - lo) / (hi - lo) * (.88, .76)) * (.2032, .067733)
    c = c - (lo + hi) / 2; return (c[:, ::-1] if how < 0 else c) * abs(how) + rng.uniform(1, 28, 2)


def tiles(L, H, rng, size=1.0, long=(1.0, 2.6)):
    """Stones (u0, u1, z0, z1) that fill a strip L long and H high without a gap: each takes the lowest free place on a net of small cells and is as high as one to five of them. long: length in heights."""
    du, dz = .05 * size, .041 * size; nu, nz = max(1, int(round(L / du))), max(1, int(np.ceil(H / dz))); du = L / nu; used = np.zeros((nu, nz), bool); out = []
    for j in range(nz):
        i = 0
        while i < nu:
            if used[i, j]: i += 1; continue
            run = 1
            while i + run < nu and run < 10 and not used[i + run, j]: run += 1
            h = min(int(rng.choice([1, 2, 3, 4, 5], p=[.08, .36, .32, .17, .07])), nz - j); w = int(round((h * dz * rng.uniform(*long) + rng.uniform(.03, .10) * size) / du)); w = min(max(w, 2), 8, run); w = run if run - w == 1 else w
            used[i:i + w, j:j + h] = True; out.append((i * du, (i + w) * du, j * dz, (j + h) * dz)); i += w
    return out


def rubble(b, line, lo, hi, rng, *, s0=0.0, s1=None, off=0.0, size=1.0, mats=LEDGE, dark=0, gap=.009, deep=None, base=True, foot=.25, lod=FINE, cut=0.0, long=(1.0, 2.6), big=.065):
    """Face of ledge stone: every stone a plate of its own in front of dark mortar. Its corners look outward, so that light plays on it as on a stone and not as on a board. lo, hi: ground and upper edge; dark: added to all tints (wet stone);
    cut: share of the stones that have lost a corner; what is larger than `big` square metres shows several flat stones."""
    deep = .026 + .013 * max(size - 1, 0) if deep is None else deep; s1 = line.L if s1 is None else s1; lo, hi = level(lo), level(hi); q = line(line.knots(.02)); t = unit(np.diff(q, axis=0)); q = [line.near(c) for c, v in zip(q[1:-1], (t[1:] * t[:-1]).sum(1)) if v < .8]; q = [v for v in q if s0 + .05 < v < s1 - .05]      # no stone reaches round a corner
    if q:
        for a, c in zip([s0, *q], [*q, s1]): rubble(b, line, lo, hi, rng, s0=a, s1=c, off=off, size=size, mats=mats, dark=dark, gap=gap, deep=deep, base=False, lod=lod, cut=cut, long=long)
        return face(b, line, lambda s: lo(s) - foot, hi, MORTAR, MORTAR_T, lod, .018 if size < 1.5 else .025, off - deep, s0, s1) if base else None
    setts = tuple(m if m[4] == "sett" else (m[0], 0, *m[2:]) for m in mats); k = np.linspace(s0, s1, 60); z0, z1 = float(lo(k).min()) - .02, float(hi(k).max()); ids = np.array([mat_id(m[0]) for m in mats]); V, I, N, UV, M, T, m = [], [], [], [], [], [], 0; j = .0055 * size ** .5; w = np.array([(-.22, -.24), (.22, -.24), (.22, .24), (-.22, .24)])
    for u0, u1, v0, v1 in tiles(s1 - s0, z1 - z0, rng, size, long):
        c = np.array([(u0 + gap / 2, v0 + gap / 2), (u1 - gap / 2, v0 + gap / 2), (u1 - gap / 2, v1 - gap / 2), (u0 + gap / 2, v1 - gap / 2)]) + rng.uniform(-j, j, (4, 2)); c[:, 1] += (c[:, 0] - (u0 + u1) / 2) * rng.normal(0, .025); f = w
        if rng.random() < cut:                                            # one corner is gone
            i = int(rng.integers(4)); r = [c[i] + (c[(i + o) % 4] - c[i]) * min(.38, rng.uniform(.022, .050) / max(np.hypot(*(c[(i + o) % 4] - c[i])), .05)) for o in (-1, 1)]; o = [(i + 1) % 4, (i + 2) % 4, (i + 3) % 4]; c = np.array([*c[o], *r]); f = np.array([*w[o], w[i], w[i]])
        u = np.clip(s0 + c[:, 0], s0 + .003, s1 - .003); z = np.minimum(z0 + c[:, 1], hi(u) - .004); um = u.mean()
        if z.max() < float(lo(um)) + .01 or np.ptp(z) < .02 or abs((u * np.roll(z, -1) - z * np.roll(u, -1)).sum()) < .0016: continue
        n = line.normal(um); bow = (line(um) - (line(u.min()) + line(u.max())) / 2) @ n; d3, n3 = np.array([-n[1], n[0], 0]), np.array([n[0], n[1], 0]); a, e = rng.normal(0, .08, 2); i, t = pick(mats, rng); i, t = (i, t) if mats[i][4] == "sett" or np.ptp(u) * np.ptp(z) < big else pick(setts, rng); g = mats[i][4]; h = len(c)
        V.append(np.c_[line(u, off + bow / 2 + rng.uniform(-.006, .012) + rng.uniform(-.005, .005, h)), z]); N.append(n3 + a * d3 + e * Z3 + f @ np.array([d3, Z3])); UV.append(skin(np.c_[u, z], g, rng)); M += [ids[i]] * h; T += [min(max(t + dark, 0), 255)] * h; I += [(m, m + o, m + o + 1) for o in range(1, h - 1)]; m += h
    if V: b.emit(np.vstack(V), np.array(I), np.vstack(N), np.vstack(UV), np.array(M), np.array(T), lod=lod)
    if base: face(b, line, lambda s: lo(s) - foot, hi, MORTAR, MORTAR_T, lod, .018 if size < 1.5 else .025, off - deep, s0, s1)


def capstones(b, line, half, top, rng, *, th=.13, over=.05, size=(.34, .62), mats=FLAGS_, ends=(True, True), lod=FINE):
    """Rough coping: single stones across the wall, their sides falling back to it, so that nobody sees under them. line: middle of the wall; half: half its thickness."""
    top = level(top); s, k = 0.0, line.knots(.028); w = half + over
    while s < line.L - .04:
        e = s + rng.uniform(*size); e = line.L if line.L - e < size[0] * .75 else e; q = line(np.linspace(s, e, 9)); q -= q[0]; bow = np.abs(q @ np.array([-q[-1][1], q[-1][0]])).max() / np.hypot(*q[-1]); st = [s + .006, *([v for v in k if s + .06 < v < e - .06] if bow > .045 else []), e - .006];      # a stone is straight as long as the curve allows it
        i, t = pick(mats, rng); mat, sc = mats[i][0], mats[i][4]; t = int(t); g = rng.uniform(-.016, .010, 2); dz = rng.uniform(-.010, .008); o = rng.uniform(1, 30, 2); R = []
        for v in st: a, c = line(v, w + g[0] + rng.uniform(-.010, .010)), line(v, -w - g[1] + rng.uniform(-.010, .010)); z = float(top(v)) + dz; j = rng.uniform(-.007, .007, 2); R.append([(*line(v, half + .004), z - th), (*a, z - .006 + j[0]), (*c, z - .006 + j[1]), (*line(v, -half - .004), z - th)])
        for m, (A, C) in enumerate(zip(R[:-1], R[1:])):
            n = line.normal((st[m] + st[m + 1]) / 2); n3 = np.array([n[0], n[1], 0]); d3 = np.array([-n[1], n[0], 0]); f, l = -.20 if m == 0 else 0, .20 if m == len(R) - 2 else 0; L_ = st[m + 1] - st[m]
            for (x, y), nn in (((0, 1), (n3 - .35 * Z3, n3 + .45 * Z3)), ((1, 2), (Z3 + .26 * n3, Z3 - .26 * n3)), ((2, 3), (-n3 + .45 * Z3, -n3 - .35 * Z3))):
                b.emit([A[x], C[x], C[y], A[y]], [[0, 1, 2], [0, 2, 3]], np.array([nn[0] + f * d3, nn[0] + l * d3, nn[1] + l * d3, nn[1] + f * d3]), (np.array([(0, x * .3), (L_, x * .3), (L_, x * .3 + .3), (0, x * .3 + .3)]) + (st[m] - s, 0)) * sc + o, mat, t, lod=lod)
        if s == 0 and ends[0]: b.poly([R[0][3], R[0][0], R[0][1], R[0][2]], mat, tint=t, lod=lod)
        if e == line.L and ends[1]: b.poly([R[-1][0], R[-1][3], R[-1][2], R[-1][1]], mat, tint=t, lod=lod)
        s = e


def wall(b, P, half, top, rng, *, right="rubble", left="rubble", lo=None, lo_left=None, th=.13, over=.05, size=1.0, ends=(None, None), cap=True, collide=True, shadow=True, tol=(.05, .30), far=True, capsize=(.34, .62), plaster="stucco_ivory", pt=96, flat=False, cut=0.0):
    """Garden wall along its middle line P (points or a Line) with a rough coping. right, left: "rubble", "plaster", "low" (stones, seen from near only) or None (nobody sees it). lo, lo_left: ground on either side. size: of the stones, one number or (right, left). ends: "rubble" or "plaster" where its end is seen.
    flat: a thinner coping."""
    m = P.square() if isinstance(P, Line) else Line(P); top = level(top); lo = level(lo); ll = lo if lo_left is None else level(lo_left); R, L_ = m.moved(half), m.moved(-half).back(); size = size if np.ndim(size) else (size, size); under = lambda s: top(s) - th + .03
    for ln, kind, f, rev in ((R, right, lo, False), (L_, left, ll, True)):
        if kind is None: continue
        at = (lambda s, k=m.L / ln.L: m.L - s * k) if rev else (lambda s, k=m.L / ln.L: s * k); g, h = (lambda s, at=at, f=f: f(at(s))), (lambda s, at=at: under(at(s)))
        if kind != "plaster": rubble(b, ln, g, h, rng, size=size[rev], cut=cut)
        else: face(b, ln, lambda s, g=g: g(s) - .3, h, plaster, pt, FINE, .012)
        face(b, ln, lambda s, g=g: g(s) - .3, h, plaster if kind == "plaster" else FARSTONE, pt if kind == "plaster" else FAR_T, (1,), tol[0]);
        if far and kind != "low": face(b, ln, lambda s, g=g: g(s) - .3, lambda s, at=at: top(at(s)), plaster if kind == "plaster" else FARSTONE, pt if kind == "plaster" else FAR_T, FAR, tol[1])
    k = bends(m.knots(.05), .03, top); z = np.min([top(np.clip(k + o, 0, m.L)) for o in np.linspace(-.55, .55, 9)], 0) - .042; b.grid(np.stack([np.c_[m(k, o), z] for o in (half - .02, .02 - half)], 1), MORTAR, tint=MORTAR_T, lod=FINE)      # what is seen through the joints of the coping
    if cap: capstones(b, m, half, top, rng, th=th, over=over, size=capsize, ends=(True, True), mats=FLAGS_)
    for k, (e, s) in enumerate(zip(ends, (0.0, m.L))):
        if e is None: continue
        a, c = (m(s, -half), m(s, half)) if k == 0 else (m(s, half), m(s, -half)); g = float(min(lo(s), ll(s))); ln = Line([a, c])
        if e == "rubble": rubble(b, ln, g, float(under(s)), rng, size=min(size), cut=cut)
        else: face(b, ln, g - .3, float(under(s)), plaster, pt)
        face(b, ln, g - .3, float(under(s)), plaster if e == "plaster" else FARSTONE, pt if e == "plaster" else FAR_T, (1,))
    for l, t in ((1, tol[0]), (2, tol[1])):
        if l == 2 and not far: continue
        w = half + (over if l == 1 else 0); s = bends(m.knots(t), t, top); z = top(s); A, C = np.c_[m(s, w), z], np.c_[m(s, -w), z]; b.grid(np.stack([A, C], 1), "stucco_taupe", tint=60, lod=(l,))
        if l == 1: b.grid(np.stack([A - [0, 0, th], A], 1), "stucco_taupe", tint=30, lod=(1,)); b.grid(np.stack([C, C - [0, 0, th]], 1), "stucco_taupe", tint=30, lod=(1,))
    s = bends(m.knots(.12), .06, top); q = m(s); z = top(s); g = np.minimum(lo(s), ll(s)) - .3
    if collide: [b.collide_quad((*q[i], g[i]), (*q[i + 1], g[i + 1]), (*q[i + 1], z[i + 1]), (*q[i], z[i])) for i in range(len(s) - 1)]
    if shadow: block(b, m, half, lambda v: np.minimum(lo(v), ll(v)) - .2, top)


def block(b, m, half, lo, hi, tol=.25):
    """A wall as a closed solid for the shadows far away."""
    s = m.knots(tol); A, C = m(s, half), m(s, -half); g, z = level(lo)(s), level(hi)(s); n = len(s); P = np.vstack([np.c_[A, g], np.c_[C, g], np.c_[C, z], np.c_[A, z]]); I = []
    for i in range(n - 1): I += [t for a, c in ((0, 3), (3, 2), (2, 1), (1, 0)) for t in ((a * n + i, a * n + i + 1, c * n + i + 1), (a * n + i, c * n + i + 1, c * n + i))]
    e = n - 1; I += [(0, 3 * n, 2 * n), (0, 2 * n, n), (e, n + e, 2 * n + e), (e, 2 * n + e, 3 * n + e)]; b.shadow(P, np.array(I))


# ------------------------------------------------------------------------------------------------ sawn slabs
def cell(L_, w, rng):
    """Texture coordinates for a sawn slab L_ long and w wide between the joints and the tie holes of its material: corner and scale."""
    return np.array([1.22, 2.44]) * rng.integers(0, 12, 2) + (.33, .20 + rng.uniform(0, 1.4)), min(1.0, .55 / max(L_, w))


def plate(b, ring, z, th, rng, *, mix=BLUE, bev=.007, bottom=False, sides=None, lod=MID, dz=None):
    """Sawn slab: ring counter-clockwise, z its top (number, or one height for each corner); sides: numbers of the edges that are seen, all if None."""
    r = np.asarray(ring, float); n = len(r); z = np.broadcast_to(np.asarray(z, float), (n,)); lo, hi = r.min(0), r.max(0); o, k = cell(*(hi - lo) + 2 * th, rng); i, t = pick(mix, rng); mat = mix[i][0]; m = r.mean(0); d = unit(np.roll(r, -1, 0) - r); q = np.c_[d[:, 1], -d[:, 0]]; h = (q + np.roll(q, 1, 0)) / (1 + (q * np.roll(q, 1, 0)).sum(1))[:, None]
    top = r - h * bev; f = lambda P: o + (P - lo + th) * k; b.poly(np.c_[top, z], mat, uv=f(top), tint=t, lod=lod)
    for i in range(n) if sides is None else sides:
        j = (i + 1) % n; L_ = np.hypot(*(r[j] - r[i])); uv = np.array([[(0, 0), (0, th - bev), (0, th)], [(L_, 0), (L_, th - bev), (L_, th)]]) * k + o; P = np.array([[(*r[v], z[v] - th), (*r[v], z[v] - bev), (*top[v], z[v])] for v in (i, j)]); b.grid(P, mat, uv=uv, tint=t, lod=lod)
    if bottom: b.poly(np.c_[r, z - th][::-1], mat, uv=f(r)[::-1], tint=40, lod=lod)


def slabs(b, out, inn, cuts, z, rng, *, th=.055, oo=.055, oi=.055, mix=BLUE, bev=.007, joint=.007, close=(False, False), lod=FINE, tol=.011):
    """Coping of sawn stone between an outer line (outside on its right) and an inner one in the same direction. cuts: lengths on the outer line where two slabs meet, ends included."""
    z = level(z); g = np.linspace(0, out.L, 160); m = np.maximum.accumulate([inn.near(p) for p in out(g)]); m[0], m[-1] = 0, inn.L; to = lambda s: np.interp(s, g, m)
    for a, c in zip(cuts[:-1], cuts[1:]):
        s = out.knots(tol, a, c, .55); s[0] += joint / 2 if a > 0 else 0; s[-1] -= joint / 2 if c < out.L else 0; O, I = out(s, oo), inn(to(s), -oi); h = z(s) + rng.uniform(-.0015, .0015); n = unit(I - O); w = np.hypot(*(I - O).T); i, t = pick(mix, rng); mat = mix[i][0]; uo, k = cell(c - a + .1, w.max() + 2 * th, rng); f = lambda q, dz: np.c_[q, h + dz]
        G = np.stack([f(O, -th), f(O, -bev), f(O + n * bev, 0), f(I, 0), f(I, -th)], 1); v = np.stack([0 * w, 0 * w + th - bev, 0 * w + th, th + w, 2 * th + w], 1); b.grid(G, mat, uv=np.dstack([np.repeat((s - s[0])[:, None], 5, 1), v]) * k + uo, sharp_v=[3], tint=t, lod=lod)
        for k_, e in ((0, a == 0 and close[0]), (-1, c == out.L and close[1])):
            if e: q = [f(I, -th)[k_], f(O, -th)[k_], f(O, 0)[k_], f(I, 0)[k_]]; b.poly(q if k_ == 0 else q[::-1], mat, uv=np.array([(0, 0), (w[k_], 0), (w[k_], th), (0, th)])[::1 if k_ == 0 else -1] * k + uo, tint=t, lod=lod)
        if c < out.L: d = out.normal(c); d = np.array([-d[1], d[0]]) * .006; p, q = out(c, oo - .004), inn(to(c), -oi + .004); e = float(z(c)) - .003; b.poly([(*(p - d), e), (*(p + d), e), (*(q + d), e), (*(q - d), e)], "cast_stone_tan", tint=90, lod=lod)      # pale mortar in the joint
    for l, t in (((1,), .05), (FAR, .25)):
        s = out.knots(t); p, q = out(s, oo), inn(to(s), -oi); h = z(s); b.grid(np.stack([np.c_[p, h], np.c_[q, h]], 1), "road_concrete", tint=190, lod=l)
        if l != FAR: b.grid(np.stack([np.c_[p, h - th], np.c_[p, h]], 1), "road_concrete", tint=90, lod=l); b.grid(np.stack([np.c_[q, h], np.c_[q, h - th]], 1), "road_concrete", tint=90, lod=l)
    return to


# ------------------------------------------------------------------------------------------------ floors
def pieces(g): return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 1e-4]
def ring_of(q): r = np.array(q.exterior.coords)[:-1]; return r if q.exterior.is_ccw else r[::-1]


PERIOD = 1 / (.078125 * .23)                                              # after so many units of the texture coordinates the clouds of a floor repeat


def floor(b, g, z, mat, tint=None, step=1.5, k=1.0, lod=FINE, tol=0.0, thin=.004, turn=0.0):
    """Paving with the height z(x, y): cut along a net so that it follows the slopes; neighbours share their corners. k: how much finer than usual the pattern lies, turn: its direction in degrees. The packed files hold no texture coordinates
    beyond 64: they begin anew where the clouds repeat, so that no edge is seen there."""
    P, I, U, n = [], [], [], 0; g = g.simplify(tol) if tol else g; a = np.radians(turn); R = np.array([(np.cos(a), -np.sin(a)), (np.sin(a), np.cos(a))]); big = PERIOD / k; d = big / max(1, int(np.ceil(big / step))); q = np.vstack([ring_of(p) for p in pieces(g)]) @ R; (x0, y0), (x1, y1) = q.min(0), q.max(0)      # @ R: plan to net, @ R.T: back
    for i in range(int(np.floor(x0 / d)), int(np.ceil(x1 / d))):
        for j in range(int(np.floor(y0 / d)), int(np.ceil(y1 / d))):
            for p in pieces(g.intersection(Polygon(np.array([(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]) * d @ R.T))):
                if p.area < thin: continue
                r = [np.array(c.coords)[:-1] for c in (p.exterior, *p.interiors)]; V = np.vstack(r); P.append(V); I.append(earcut2(r) + n); n += len(V); U.append((V @ R - np.floor((np.array([i, j]) + .5) * d / big) * big) * k)
    if not P: return
    V = np.vstack(P); W = np.c_[V, z(V[:, 0], V[:, 1])]; e = .05; N = np.c_[-(z(V[:, 0] + e, V[:, 1]) - z(V[:, 0] - e, V[:, 1])) / (2 * e), -(z(V[:, 0], V[:, 1] + e) - z(V[:, 0], V[:, 1] - e)) / (2 * e), np.ones(n)]; b.emit(W, np.vstack(I), N, np.vstack(U), mat, tint, lod=lod)


def pave(b, cells, region, z, rng, mix, gap=.003, lod=FINE):
    """Single pavers with open joints: cells (x0, y0, x1, y1), cut off where the region ends."""
    pr = prep(region); ids = [mat_id(m[0]) for m in mix]; V, N, I, U, M, T, n = [], [], [], [], [], [], 0
    for x0, y0, x1, y1 in cells:
        q = rect(x0 + gap, y0 + gap, x1 - gap, y1 - gap)
        if pr.contains(q): R = [np.array([(x0 + gap, y0 + gap), (x1 - gap, y0 + gap), (x1 - gap, y1 - gap), (x0 + gap, y1 - gap)])]
        elif pr.intersects(q): R = [ring_of(p) for p in pieces(q.intersection(region)) if p.area > .0025]
        else: continue
        i, t = pick(mix, rng); nn = np.array([*rng.normal(0, .012, 2), 1.0]); o = rng.integers(0, 20, 2) * 1.5 + .1; o0 = rng.integers(0, 60, 2) * (1, 2)
        for r in R: V.append(np.c_[r, z(*r.T)]); N.append(np.tile(nn, (len(r), 1))); I.append(earcut2([r]) + n); n += len(r); U.append((r - (x0, y0)) * mix[i][4] + o if mix[i][4] != "brick" else ((r - (x0, y0)) / (x1 - x0, y1 - y0) * (.84, .72) + (.08, .14) + o0) * (.2032, .067733)); M += [ids[i]] * len(r); T += [t] * len(r)
    if V: b.emit(np.vstack(V), np.vstack(I), np.vstack(N), np.vstack(U), np.array(M), np.array(T), lod=lod)


def ribbon(b, P, w, z, mat, tint=None, lift=.004, lod=FINE, tol=.012):
    """Narrow strip on a floor: an expansion joint."""
    m = Line(P) if not isinstance(P, Line) else P; s = m.knots(tol, step=1.2); A, C = m(s, w / 2), m(s, -w / 2); b.grid(np.stack([np.c_[A, z(A[:, 0], A[:, 1]) + lift], np.c_[C, z(C[:, 0], C[:, 1]) + lift]], 1), mat, tint=tint, lod=lod)


# ------------------------------------------------------------------------------------------------ water
def pool(b, ring, z, much, cell, mid=1.1):
    """Water level: a net of small cells; the tint of every point says how restless the water is there."""
    g = Polygon(ring).buffer(0)
    for l, c in ((FINE, cell), ((1,), mid), (FAR, 99)):
        P, I, n = [], [], 0; h = g if l == FINE else g.simplify(.05 if l == (1,) else .25); x0, y0, x1, y1 = h.bounds
        for x in np.arange(x0, x1, c):
            for y in np.arange(y0, y1, c):
                for q in pieces(h.intersection(rect(x, y, x + c, y + c))):
                    if q.area > 2e-4: r = ring_of(q); P.append(r); I.append(earcut2([r]) + n); n += len(r)
        V = np.vstack(P); b.emit(np.c_[V, np.full(n, z)], np.vstack(I), np.broadcast_to(Z3, (n, 3)), V, "water_pool", tint=much(V[:, 0], V[:, 1]), lod=l)


# ------------------------------------------------------------------------------------------------ furniture
def bench():
    """Teak armchair bench, 1.25 m wide, for two; faces -y, stands on z = 0. From photographs 013 and 016 and the plan ("Monarch" armchair bench): slats, a straight top rail with a small plate, arms with a round nose."""
    p = Part(); m = "wood_silver"; a = .595; rng = np.random.default_rng(3); t = lambda: int(rng.normal(172, 24)); yb = lambda z: .20 + max(0, z - .42) * .17           # the back leans
    with p.lod(FINE):
        for s in (-1, 1):
            x0, x1 = sorted((s * a, s * (a - .058))); p.box(x0, x1, -.30, -.242, 0, .615, m, skip="TD", tint=t(), bevel=0); q = [(yb(z), z) for z in (0, .42, .965)]
            for sx, f in ((x0, -1), (x1, 1)):
                for (y0, z0), (y1, z1) in zip(q[:-1], q[1:]): p.poly([(sx, y0, z0), (sx, y0 + .058, z0), (sx, y1 + .045, z1), (sx, y1, z1)][::f], m, tint=t())
            for o, f in ((0, 1), (.05, -1)):
                for (y0, z0), (y1, z1) in zip(q[:-1], q[1:]): p.poly([(x0, y0 + o, z0), (x1, y0 + o, z0), (x1, y1 + o, z1), (x0, y1 + o, z1)][::f], m, tint=t())
            p.quad((x0, yb(.965), .965), (x1, yb(.965), .965), (x1, yb(.965) + .05, .965), (x0, yb(.965) + .05, .965), m, tint=205); e0, e1 = x0 - .012, x1 + .012; A = [(-.375, .612), (-.375, .640), (-.355, .655), (-.10, .640), (.24, .628), (.24, .592), (-.33, .600)]
            for x, f in ((e0, -1), (e1, 1)): p.poly([(x, y, z) for y, z in A][::-f], m, tint=t())
            for (y0, z0), (y1, z1) in zip(A[:4], A[1:5]): p.quad((e0, y0, z0), (e1, y0, z0), (e1, y1, z1), (e0, y1, z1), m, tint=200)
            p.box(min(s * a, s * (a - .04)), max(s * a, s * (a - .04)), -.242, .205, .335, .405, m, skip="FBTD", tint=140, bevel=0)
        for k in range(6): y = -.305 + k * .087; z = .432 - .004 * k; p.box(-a + .002, a - .002, y, y + .074, z - .020, z, m, skip="LRD" if k in (0, 5) else "LRDB", tint=t(), bevel=0)
        p.box(-a + .058, a - .058, -.285, -.262, .325, .408, m, skip="LRTB", tint=t(), bevel=0)
        for z0, z1 in ((.525, .575), (.875, .955)): y0, y1 = yb(z0) + .008, yb(z1) + .008; p.quad((-a + .058, y0, z0), (a - .058, y0, z0), (a - .058, y1, z1), (-a + .058, y1, z1), m, tint=t()); p.quad((a - .058, y0 + .034, z0), (-a + .058, y0 + .034, z0), (-a + .058, y1 + .034, z1), (a - .058, y1 + .034, z1), m, tint=t()); p.quad((-a + .058, y1, z1), (a - .058, y1, z1), (a - .058, y1 + .034, z1), (-a + .058, y1 + .034, z1), m, tint=205)
        for x in np.linspace(-.472, .472, 10):
            k = t(); y0, y1 = yb(.575) + .014, yb(.875) + .014; h = .029
            for q in ([(x - h, y0, .575), (x + h, y0, .575), (x + h, y1, .875), (x - h, y1, .875)], [(x + h, y0 + .018, .575), (x - h, y0 + .018, .575), (x - h, y1 + .018, .875), (x + h, y1 + .018, .875)], [(x + h, y0, .575), (x + h, y0 + .018, .575), (x + h, y1 + .018, .875), (x + h, y1, .875)], [(x - h, y0 + .018, .575), (x - h, y0, .575), (x - h, y1, .875), (x - h, y1 + .018, .875)]): p.poly(q, m, tint=k)
        p.quad((-.085, yb(.89) + .004, .89), (.085, yb(.89) + .004, .89), (.085, yb(.935) + .004, .935), (-.085, yb(.935) + .004, .935), "bronze_dark")
    with p.lod((1,)):
        p.quad((-a, -.30, .43), (a, -.30, .43), (a, .20, .415), (-a, .20, .415), m, tint=185); p.quad((-a, -.30, .33), (a, -.30, .33), (a, -.30, .43), (-a, -.30, .43), m, tint=140)
        for z0, z1 in ((.52, .58), (.86, .96)): p.quad((-a, yb(z0), z0), (a, yb(z0), z0), (a, yb(z1), z1), (-a, yb(z1), z1), m, tint=165); p.quad((a, yb(z0) + .03, z0), (-a, yb(z0) + .03, z0), (-a, yb(z1) + .03, z1), (a, yb(z1) + .03, z1), m, tint=165)
        for x in np.linspace(-.45, .45, 5): h = .055; q = [(x - h, yb(.58), .58), (x + h, yb(.58), .58), (x + h, yb(.86), .86), (x - h, yb(.86), .86)]; p.poly(q, m, tint=150); p.poly(q[::-1], m, tint=150)
        for s in (-1, 1):
            for y0, y1, z in ((-.30, -.24, .62), (.20, .26, .62)): x0, x1 = sorted((s * a, s * (a - .06))); p.quad((x0, y0, 0), (x1, y0, 0), (x1, y0, z), (x0, y0, z), m, tint=200); p.quad((s * a, y0 if s > 0 else y1, 0), (s * a, y1 if s > 0 else y0, 0), (s * a, y1 if s > 0 else y0, z), (s * a, y0 if s > 0 else y1, z), m, tint=140)
            x0, x1 = sorted((s * (a + .01), s * (a - .07))); p.quad((x0, -.37, .65), (x1, -.37, .65), (x1, .24, .63), (x0, .24, .63), m, tint=140)
    with p.lod(FAR): p.quad((-a, -.30, .43), (a, -.30, .43), (a, .20, .43), (-a, .20, .43), m, tint=185); p.quad((-a, .21, .43), (a, .21, .43), (a, .29, .96), (-a, .29, .96), m, tint=140)
    p.collide_box(-a, a, -.30, .28, 0, .95)
    for x in (-.28, .28): p.mark("seat", x, 0, .43)
    return p


def parasol(b, x, y, z0, rim, apex, r, mat, tint=128, n=8, droop=.10, turn=22.5, pole="wood_ipe", rp=.024, cap=True):
    """Garden parasol: n panels between straight ribs, their edges hanging a little between the ribs. z0: ground; rim, apex: heights of the cloth; r: radius at the ribs."""
    a = np.radians(turn + np.arange(n) * 360 / n); c = np.r_[a, a + np.pi / n].reshape(2, -1).T.ravel(); f = np.tile([1, np.cos(np.pi / n) * .985], n); e = np.c_[x + r * f * np.cos(c), y + r * f * np.sin(c), np.full(2 * n, rim) + np.tile([0, droop * .25], n)]; top = np.array([x, y, apex]); mid = lambda P, t, s: top + (P - top) * t - [0, 0, s]
    b.pipe([(x, y, z0 - .02), (x, y, apex + .03)], rp, pole, n=(7, 3, 0), caps=False)
    with b.lod(FINE):
        for i in range(n):
            A, M, C = e[2 * i], e[(2 * i + 1) % (2 * n)], e[(2 * i + 2) % (2 * n)]; q0, q1 = mid(A, .5, -.012), mid(C, .5, -.012); k = lambda i: (i * .3 + .15, 0)
            for P in ([top, q0, q1], [q0, A, M], [q0, M, q1], [q1, M, C]): P = np.array(P); uv = np.c_[np.full(3, .3 * i + .15) + np.linspace(-.02, .02, 3), P[:, 2]]; b.poly(P, mat, tint=tint, uv=uv); b.poly(P[::-1] - [0, 0, .004], mat, tint=tint - 30, uv=uv[::-1])
            t = np.array([-(A - top)[1], (A - top)[0]]) / r * .008; q = [(*(top + (A - top) * f)[:2], h) for f, h in ((.03, apex - .035), (.985, rim - .012))]; b.quad(*[(x_ + e_ * t[0], y_ + e_ * t[1], z_) for (x_, y_, z_), e_ in ((q[0], 1), (q[1], 1), (q[1], -1), (q[0], -1))], pole)
            if rim - z0 > 1.6 and i % 2 == 0: g = top + (A - top) * .55; b.bar([(x, y, rim - .28), (g[0], g[1], g[2] - .025)], .012, .012, pole, caps=False)
        with b.at(x, y, 0) as q:
            if cap: q.revolve(Profile(.17, apex - .055).to(.10, apex + .012).to(.022, apex + .035).to(.022, apex + .075).to(.002, apex + .095), mat, n=(5, 0, 0), caps=False, tint=tint)
            q.revolve(Profile(.24, z0 - .01).to(.24, z0 + .055).to(.05, z0 + .075).to(.035, z0 + .30), "bronze_dark", n=(8, 0, 0), caps=False)
    s = e[::2] if n <= 8 else e[::4]; m = len(s)
    for i in range(m): b.poly([top, s[i], s[(i + 1) % m]], mat, tint=tint, lod=(1,)); b.poly([top - [0, 0, .01], s[(i + 1) % m], s[i]], mat, tint=tint - 40, lod=(1,))
    for i in range(0, m, 2): b.poly([top, s[i], s[(i + 2) % m]], mat, tint=tint, lod=FAR)
    b.collide_box(x - .05, x + .05, y - .05, y + .05, z0, z0 + 2.0); P = np.vstack([s[::2], [top], [[x, y, rim + .1]]]); k = len(s[::2]); b.shadow(P, np.array([t for i in range(k) for t in ((i, (i + 1) % k, k), ((i + 1) % k, i, k + 1))]))
