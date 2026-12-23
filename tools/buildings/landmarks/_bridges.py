"""Shared pieces of the campus bridges (used by the *_bridge.py and *_footbridge.py scripts beside this file; build_all.py skips names that begin with _).

The centre line, the width and the height of every deck come from the lidar: .cache/ground/bridges.pkl, written by tools/ground/bridges.py. tools/ground/walk.py makes the
floor people walk on from the same numbers; `Bridge.top` thins the line in exactly the same way, so the visible paving lies on that floor to the millimetre.

Frame of a bridge: x along the deck from its first sample, y to the left of it, z = height above 280 m as everywhere. s = metres along the centre line, o = metres to the left."""
import functools, os, pickle, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
from kit.mesh import earcut2
from kit.survey import ROOT


@functools.lru_cache(None)
def data(): return {w["id"]: w for w in pickle.load(open(os.path.join(ROOT, ".cache", "ground", "bridges.pkl"), "rb"))}


@functools.lru_cache(None)
def _drawn():
    sys.path.insert(0, os.path.join(ROOT, "tools", "ground"))
    from cut import Ground
    return Ground(stage=os.environ.get("BRIDGES_STAGE") == "1")


def stand(b):
    """Let a building ask the drawn ground with its upright steps (tools/ground/cut.py) instead of the smooth metre grid."""
    G = _drawn()
    def ground(x, y): p = b.campus(np.c_[np.atleast_1d(np.asarray(x, float)).ravel(), np.atleast_1d(np.asarray(y, float)).ravel()]); g = G.height(p[:, 0], p[:, 1]) - b.datum; return float(g[0]) if np.ndim(x) == 0 else g.reshape(np.shape(x))
    ring = [(0, 0), *[(np.cos(a), np.sin(a)) for a in np.arange(8) * np.pi / 4]]
    def high(x, y, r=.14): """The highest ground within r metres."""; x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); return np.max([ground(np.atleast_1d(x + r * i), np.atleast_1d(y + r * j)) for i, j in ring], 0).reshape(x.shape)
    b.ground, b.high = ground, high; return b


def thin(P, tol):
    """Douglas-Peucker in all columns at once, the same as in tools/ground/walk.py; returns the kept indices."""
    keep = np.zeros(len(P), bool); keep[[0, -1]] = True; todo = [(0, len(P) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        l = np.linalg.norm(P[b, :2] - P[a, :2]); t = np.linspace(0, 1, b - a + 1)[1:-1] if l < 1e-6 else np.clip(((P[a + 1:b, :2] - P[a, :2]) @ (P[b, :2] - P[a, :2])) / l ** 2, 0, 1)
        e = (np.abs(P[a + 1:b] - (P[a] + t[:, None] * (P[b] - P[a]))) / tol).max(1); k = int(np.argmax(e))
        if e[k] > 1: keep[a + 1 + k] = True; todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return np.flatnonzero(keep)


# ---------------------------------------------------------------------------------------------- solids
def _ccw(r): r = np.asarray(r, float); q = np.roll(r, -1, 0); return r if (r[:, 0] * q[:, 1] - q[:, 0] * r[:, 1]).sum() > 0 else r[::-1]


def prism_y(ring, y0, y1, caps=True):
    """Side view (x, z) of something, drawn out from y0 to y1."""
    r = _ccw(ring); n = len(r); P = np.vstack([np.c_[r[:, 0], np.full(n, y0), r[:, 1]], np.c_[r[:, 0], np.full(n, y1), r[:, 1]]]); i = np.arange(n); j = (i + 1) % n; T = earcut2([r])
    return P, np.vstack([np.c_[i, i + n, j + n], np.c_[i, j + n, j]] + ([T, T[:, ::-1] + n] if caps else []))


def prism_x(ring, x0, x1, caps=True):
    """Cross section (y, z) of something, drawn out from x0 to x1."""
    r = _ccw(ring); n = len(r); P = np.vstack([np.c_[np.full(n, x0), r], np.c_[np.full(n, x1), r]]); i = np.arange(n); j = (i + 1) % n; T = earcut2([r])
    return P, np.vstack([np.c_[i + n, i, j], np.c_[i + n, j, j + n]] + ([T + n, T[:, ::-1]] if caps else []))


def join(parts):
    P, I, n = [], [], 0
    for p, i in parts: P.append(np.asarray(p, float)); I.append(np.asarray(i) + n); n += len(p)
    return np.vstack(P), np.vstack(I)


def arch(x0, x1, zs, zc, dc, ds, n=24, flare=.0):
    """Side view of an arch rib: soffit springing at (x0, zs) and (x1, zs), its crown at zc; dc thick at the crown, ds at the springing. Returns (soffit, back), left to right."""
    m, a = (x0 + x1) / 2, (x1 - x0) / 2; t = np.linspace(0, np.pi, n + 1); c, s = np.cos(t), np.sin(t); S = np.c_[m - a * c, zs + (zc - zs) * s]
    N = np.c_[-(zc - zs) * c, a * s]; N /= np.linalg.norm(N, axis=1)[:, None]; d = dc + (ds - dc) * np.abs(c) ** 3 + flare * np.abs(c) ** 14
    return S, S + N * d[:, None]


def back_height(back, x):
    """Height of the back (extrados) of an arch over x."""
    o = np.argsort(back[:, 0]); return np.interp(x, back[o, 0], back[o, 1])


# ---------------------------------------------------------------------------------------------- the bridge
class Bridge:
    def __init__(self, ID, slug, name, a=None, b=None):
        w = data()[ID]; self.w = w; k = np.arange(w["a"] if a is None else a, (w["b"] if b is None else b) + 1); q = w["q"][k]; d = q[1] - q[0]
        self.b = B = Building(slug, name, osm=(), origin=q[0], angle=float(np.degrees(np.arctan2(d[1], d[0])))); B.services = None; stand(B)
        self.q = B.local(q); self.n = w["n"][k] @ B.R.T; self.z = w["z"][k].astype(float); self.left, self.right = w["left"][k].astype(float), w["right"][k].astype(float); self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.q, axis=0), axis=1))]; self.L = float(self.s[-1])
        l, r = self.q + self.n * self.left[:, None], self.q + self.n * self.right[:, None]; self.k = thin(np.c_[l, self.z, r], np.array([.08, .08, .015, .08, .08]))

    def h(self, s): """Height of the deck."""; return np.interp(s, self.s[self.k], self.z[self.k])
    def pt(self, s, o=0.0, dz=0.0):
        """Point (or points) at s metres along and o metres to the left, dz above the deck."""
        s = np.asarray(s, float); K = self.k; f = lambda v: np.interp(s, self.s[K], v[K]); x0 = np.minimum(s - self.s[K[0]], 0) + np.maximum(s - self.s[K[-1]], 0)  # beyond the ends: straight on
        x, y, nx, ny = f(self.q[:, 0]), f(self.q[:, 1]), f(self.n[:, 0]), f(self.n[:, 1]); return np.stack([x + ny * x0 + nx * o, y - nx * x0 + ny * o, self.h(s) + dz + np.zeros_like(s)], -1)
    def ground(self, s, o=0.0): p = self.pt(s, o); return self.b.ground(p[..., 0], p[..., 1])

    def top(self, o0, o1, mat, dz=0.0, lod=ALL, tint=None, down=False, s0=None, s1=None, nu=1):
        """A strip of paving (or, with down=True, of ceiling) between two offsets; the same stations as the floor of the game."""
        a0, a1 = 0.0 if s0 is None else s0, self.L if s1 is None else s1
        for l in lod:
            S = self.s[self.k] if l < 2 else self.s[thin(np.c_[self.q, self.z, self.z, self.z], np.array([.3, .3, .12, .12, .12]))]; S = np.unique(np.r_[a0, S[(S > a0 + .02) & (S < a1 - .02)], a1])
            f = lambda o: np.interp(S, self.s, o) if np.ndim(o) else np.full(len(S), float(o)); a, c = f(o0), f(o1)
            P = np.stack([self.pt(S, a + (c - a) * t, dz) for t in np.linspace(0, 1, nu + 1)], 1); self.b.grid(P, mat, flip=down, tint=tint, lod=(l,))

    def poke(self, o0, o1, clear=.02):
        """How far from both ends the drawn ground still stands above (or within 2 cm of) the deck: metres from the start, metres from the end."""
        s = np.arange(0, self.L + .01, .25); O = np.arange(o0, o1 + .01, .5); g = np.stack([np.asarray(self.ground(s, o)) for o in O]).max(0) > self.h(s) - clear; half = s < self.L / 2; a = s[half & g]; c = s[~half & g]
        return (float(a.max()) + .6 if len(a) else 0.0), (self.L - float(c.min()) + .6 if len(c) else 0.0)

    def reach(self, o0, o1, end, least=.5, far=3.5, low=.12):
        """How far beyond the first (end=0) or last (end=1) sample the paving must go until the drawn ground carries it over the whole width."""
        T = np.arange(0, far + .01, .1); O = np.linspace(o0 + .2, o1 - .2, 13); s = -T if end == 0 else self.L + T; g = np.stack([np.asarray(self.ground(s, o)) for o in O]).min(0) > float(self.h(0 if end == 0 else self.L)) - low
        for i, t in enumerate(T):
            if g[i:i + 5].all(): return max(least, float(t) + .4)
        return least

    def cover(self, bands, s0, s1, *, prof=None, dive0=False, dive1=False, step=.5, floor=False, lod=ALL):
        """Paving that lies on the deck or, where the ground is higher, 12 mm above the ground: what people really walk on near the ends of a bridge.
        bands: (o0, o1, material, tint). prof: heights over s in front of or behind the deck; None = only the ground. dive: the outermost row runs into the ground."""
        n = max(1, int(round((s1 - s0) / step))); S = np.linspace(s0, s1, n + 1)
        for o0, o1, mat, tint in bands:
            m = max(1, int(round((o1 - o0) / step))); O = np.linspace(o0, o1, m + 1); P = np.stack([self.pt(S, o) for o in O], 1); g = np.stack([np.asarray(self.ground(S, o)) for o in O], 1)
            z = P[:, :, 2]; out = (S < -1e-6) | (S > self.L + 1e-6); z[out] = np.asarray(prof(S[out]))[:, None] if prof is not None and out.any() else -99.0; z = np.maximum(z, g + .012)
            if dive0: z[0] = g[0] - .03
            if dive1: z[-1] = g[-1] - .03
            P[:, :, 2] = z; q = P[[0, *range(2, n - 1, 2), n] if n > 2 else [0, n]][:, [0, m]]
            for l, G in ((0, P), (1, q), (2, P[[0, n]][:, [0, m]])):
                if l in lod: self.b.grid(G, mat, tint=tint, lod=(l,))
            if floor:
                for i in range(len(q) - 1): self.b.collide([q[i, 0] - [0, 0, .02], q[i + 1, 0] - [0, 0, .02], q[i + 1, 1] - [0, 0, .02], q[i, 1] - [0, 0, .02]], [[0, 1, 2], [0, 2, 3]])

    def paving(self, bands, reach=.5, floor=False):
        """The whole walkable top: the middle on the stations of the floor of the game, the ends fitted to the ground."""
        a, c = self.poke(min(b[0] for b in bands), max(b[1] for b in bands)); a, c = max(a, .5), max(c, .5)
        for o0, o1, mat, tint in bands: self.top(o0, o1, mat, tint=tint, s0=a, s1=self.L - c)
        self.cover(bands, -reach, a, dive0=True, floor=floor); self.cover(bands, self.L - c, self.L + reach, dive1=True, floor=floor); return a, c

    def street(self, bands, ramp=1.2, ends=(None, None)):
        """The whole top of a road bridge with raised walks. bands from right to left: (o0, o1, material, tint, height above the road). Toward both ends the walks sink to the road within `ramp` metres,
        because the kerbs of the drawn ground do the same; the height may also be a function of s. ends: s where the paving stops, a hand's breadth beyond the outline in which the ground draws no paving of its own; near them it stays above the ground everywhere."""
        r0, r1 = (self.reach(bands[0][0], bands[-1][1], e) if v is None else abs(v - (0, self.L)[e]) for e, v in enumerate(ends)); a, c = self.poke(bands[0][0], bands[-1][1]); a, c = max(a, .5, ramp), max(c, .5, ramp); rise = lambda s: np.clip(np.minimum(s, self.L - s) / ramp, 0, 1)
        n = lambda u, v: max(1, int(round((v - u) / .36))); W = np.linspace(bands[0][0] + .1, bands[-1][1] - .1, 17)
        level = lambda s: float(np.median(self.b.high(*np.moveaxis(self.pt(np.full(17, s), W), -1, 0)[:2]))) + .014; zs = level(-r0), level(self.L + r1)
        mid = lambda l: np.unique(np.r_[a, (lambda S: S[(S > a + .02) & (S < self.L - c - .02)])(self.s[self.k if l < 2 else thin(np.c_[self.q, self.z, self.z, self.z], np.array([.3, .3, .12, .12, .12]))]), self.L - c])
        up = lambda dz: dz if callable(dz) else (lambda s: dz * rise(s))
        def height(S, o0, o1, dz, m):
            O = np.linspace(o0, o1, m + 1); P = np.stack([self.pt(S, o) for o in O], 1); g = self.b.high(P[:, :, 0], P[:, :, 1]) + .014; z = P[:, :, 2]; end = (S <= a + 1e-6) | (S >= self.L - c - 1e-6)
            for i, k, r, u in ((0, S < -1e-6, r0, -S), (-1, S > self.L + 1e-6, r1, S - self.L)): z[k] += (np.clip(g[i], zs[i] - .03, zs[i] + .03) - z[k]) * (u[k] / r)[:, None]  # beyond the deck: evenly down (or up) to the ground
            P[:, :, 2] = np.where(end[:, None], np.maximum(z, g), z) + up(dz)(S)[:, None]; return P
        for l in ALL:
            S = np.r_[np.linspace(-r0, a, n(-r0, a) + 1), mid(l)[1:-1], np.linspace(self.L - c, self.L + r1, n(-r1, c) + 1)] if l == 0 else np.unique(np.r_[-r0, 0, ramp, a, mid(l)[1:-1], self.L - c, self.L - ramp, self.L, self.L + r1])
            for i, (o0, o1, mat, tint, dz) in enumerate(bands):
                P = height(S, o0, o1, dz if l < 2 else 0, max(1, int(round(o1 - o0))) if l == 0 else 1); self.b.grid(P, mat, tint=tint, lod=(l,))
                if i in (0, len(bands) - 1): self.__dict__.setdefault('sides', {})[l, i > 0] = S, P[:, -1 if i else 0]                  # the two outer edges, for a skirt where they are free
                if l < 2: self.b.grid(np.stack([P[0] - [0, 0, .08], P[0]], 0), mat, tint=tint, lod=(l,)); self.b.grid(np.stack([P[-1], P[-1] - [0, 0, .08]], 0), mat, tint=tint, lod=(l,))   # the edges of the paving at both ends
                if l < 2 and i and bands[i - 1][4] is not dz and bands[i - 1][4] != dz:   # the face of the kerb
                    A, B = (height(S, o0, o0 + 1e-3, v, 1)[:, 0] for v in (bands[i - 1][4], dz)); d = B[:, 2] - A[:, 2]; k = np.flatnonzero(np.abs(d) > 1e-4); k = np.arange(max(k[0] - 1, 0), min(k[-1] + 2, len(S))); left = d[len(d) // 2] > 0; G = np.stack([A[k], B[k]] if left else [B[k], A[k]], 1); self.b.grid(G, "step_concrete", flip=not left, lod=(l,))
            if l == 1:                                           # the floor to walk and drive on, bands of one height in one piece; tools/ground/walk.py leaves out the decks of modelled bridges
                for run in np.split(np.arange(len(bands)), [i for i in range(1, len(bands)) if bands[i][4] != bands[i - 1][4]]):
                        F = height(S, bands[run[0]][0], bands[run[-1]][1], bands[run[0]][4], 1) - [0, 0, .012]
                        for j in range(len(S) - 1): self.b.collide([F[j, 0], F[j + 1, 0], F[j + 1, -1], F[j, -1]], [[0, 1, 2], [0, 2, 3]])
        return a, c

    def line(self, o, dz=0.0, s0=None, s1=None, step=None):
        """3-D line along the deck, for sweep, bar and pipe."""
        s0, s1 = 0 if s0 is None else s0, self.L if s1 is None else s1; S = self.s[self.k]; S = np.unique(np.r_[s0, S[(S > s0 + .05) & (S < s1 - .05)], s1]) if step is None else np.linspace(s0, s1, max(2, int(round((s1 - s0) / step)) + 1))
        return self.pt(S, np.interp(S, self.s, o) if np.ndim(o) else o, dz)

    def edge(self, profile, mat, o, side, s0=None, s1=None, dz=0.0, **kw):
        """A moulding along the deck: side +1 stands out to the left (y+), -1 to the right."""
        p = self.line(o, dz, s0, s1); self.b.sweep(p[::-1] if side > 0 else p, profile, mat, **kw)


# ---------------------------------------------------------------------------------------------- pierced parapet
def bars(segs, w, t):
    """Flat bars in the plane y = 0 between points (x, z): front, back and the two long edges."""
    P, I = [], []
    for k, (p, q, *e) in enumerate(segs):
        p, q = np.array(p, float), np.array(q, float); d = (q - p) / np.linalg.norm(q - p); m = np.array([-d[1], d[0]]) * (e[0] if e else w) / 2; y = t / 2 - .0015 * (k % 2)
        c = [p - m, q - m, q + m, p + m]; n = len(P) * 8; P.append([(v[0], s, v[1]) for s in (-y, y) for v in c]); I += [[n + a for a in f] for f in ((0, 1, 2), (0, 2, 3), (5, 4, 7), (5, 7, 6), (0, 4, 5), (0, 5, 1), (2, 6, 7), (2, 7, 3))]
    return np.array(P).reshape(-1, 3), np.array(I)


def stars(L, h, n, mat, *, t=.11, w=.055, z=0.0):
    """Pierced field L long and h high: n eight-pointed stars side by side, that is two rows of squares with one diagonal in each."""
    p = Part(); c = L / n; X = [((i * c, z), ((i + 1) * c, z + h)) for i in range(n)]; Y = [((i * c, z + h), ((i + 1) * c, z)) for i in range(n)]; V = [((i * c, z), (i * c, z + h), w * 1.1) for i in range(1, n)] + [(((i + .5) * c, z), ((i + .5) * c, z + h), w * .7) for i in range(n)]
    p.tris(*bars([v for q in zip(X, Y) for v in q] + [((0, z + h / 2), (L, z + h / 2), w * 1.1)], w, t), mat, crease=10, lod=FINE); p.tris(*bars(V, w, t - .008), mat, crease=10, lod=FINE)
    P, I = bars(X + Y + [((0, z + h / 2), (L, z + h / 2), w * 1.5)], w * 1.6, t); p.tris(P, I[np.arange(len(I)) % 8 < 4], mat, crease=10, lod=(1,)); return p


def parapet_unit(L, mat, *, h=.60, foot=.13, top=.17, post=.29, n=4, t=.20, over=.13, back=.08, tall=.0, out=.0):
    """One cast panel of the parapet, x from 0 to L, standing on z = 0 with its middle in y = 0: foot moulding, half a post at each end, star lattice, coping.
    The posts are flush with the panel on the side y+ and lie `back` metres deeper on the side y-. tall, out: the post stands so much above the coping and in front of it."""
    p = Part(); f, z1 = foot, h - top; a = t / 2; q = post / 2
    p.box(0, L, -a - .035, a + .035, 0, f * .62, mat, skip="DLR", lod=FINE); p.box(0, L, -a, a, f * .62, f, mat, skip="DLR", bevel=0, lod=FINE); p.box(0, L, -a, a, z1, z1 + .05, mat, skip="TLR", bevel=0, lod=FINE)
    for x0, x1, k in ((0, q, "L"), (L - q, L, "R")): p.box(x0, x1, -a + back, a + out, f, h + tall if tall else z1, mat, skip=("" if tall else "T") + "D" + k, bevel=0, lod=FINE)
    for x in (q, L - q - .05): p.box(x, x + .05, -a, a, f, z1, mat, skip="TD", bevel=0, lod=FINE)
    with p.at(q + .05, -.01) as s: s.put(stars(L - 2 * q - .10, z1 - f, n, mat, t=t * .55, z=f))
    c = a + over; e = q if tall else .005; p.solid(prism_x([(-c, z1 + .05), (c, z1 + .05), (c, z1 + top * .70), (a * .7, h), (-a * .7, h), (-c, z1 + top * .70)], e, L - e), mat, crease=12, lod=FINE)
    p.box(-q, q, -a, a + out, f, h + tall if tall else z1, mat, skip="D" if tall else "TD", bevel=0, lod=(1,)); return p


def far_rails(b, p0, p1, mat, *, h, foot, top, t, over, tint2=112):
    """The parapet between two points (x, y, z of its foot) beyond 60 m: coping and foot in one piece, beyond 200 m one closed band."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); d = p1 - p0; L = np.hypot(d[0], d[1])
    with b.at(*p0, rot=np.degrees(np.arctan2(d[1], d[0]))) as q:
        def bar(y, z0, z1, lod, tint=None): P = np.array([(x, s * y, zz + (d[2] if x else 0)) for x in (0, L) for s in (-1, 1) for zz in (z0, z1)]); q.tris(P, [[0, 4, 5], [0, 5, 1], [6, 2, 3], [6, 3, 7], [1, 5, 7], [1, 7, 3], [0, 2, 6], [0, 6, 4]], mat, crease=10, lod=lod, tint=tint)
        bar(t / 2 + over, h - top, h, (1,)); bar(t / 2, -.02, foot, (1,)); bar(t / 2, -.02, h, (2,), tint2)


def foliage(p, r, h, seed=7, leaves=210, flowers=(), size=(.075, .125)):
    """A low mound of single leaves, r wide and h high, on z = 0; flowers: materials of the few small blossoms between them. Beyond 60 m a flat dome."""
    g = np.random.default_rng(seed); up = np.array([0, 0, 1.0]); P, N, I, C = [], [], [], []
    def frame(d): s = np.cross(d, up); s /= np.linalg.norm(s) + 1e-9; return s, np.cross(s, d)
    for i in range(leaves):
        a, q = g.uniform(0, 2 * np.pi), np.sqrt((i + g.uniform(0, 1)) / leaves); e = np.radians(62 * (1 - q) - 12 * q + g.uniform(-14, 14)); w = a + g.uniform(-.9, .9); d = np.array([np.cos(w) * np.cos(e), np.sin(w) * np.cos(e), np.sin(e)]); s, n = frame(d)
        l, m, f = g.uniform(*size), g.uniform(.30, .42), .45 + .2 * (i % 3); b0 = np.array([q * r * .92 * np.cos(a), q * r * .92 * np.sin(a), h * (1 - .8 * q ** 2) * f]); k = len(P)
        P += [b0, b0 + d * l * .5 + s * l * m + n * l * .13, b0 + d * l - up * l * .22, b0 + d * l * .5 - s * l * m + n * l * .13, b0 + d * l * .5]; v = up * 1.1 + n * .5 + d * .25; N += [v + s * .35, v + s * .5, v, v - s * .5, v]; C += [int(np.clip(g.normal(60 + 75 * f, 42), 0, 255))] * 5
        for T in ([k, k + 4, k + 1], [k + 1, k + 4, k + 2], [k, k + 3, k + 4], [k + 3, k + 2, k + 4]): I.append(T if np.cross(P[T[1]] - P[T[0]], P[T[2]] - P[T[0]])[2] > 0 else T[::-1])
    P = np.array(P); p.emit(P, np.array(I), np.array(N), P[:, :2], "leaf_green", None, np.array(C), FINE)
    for i in range(16 if flowers else 0):
        a, q = 2.4 * i, np.sqrt((i + .5) / 16) * .92; o = np.array([q * r * np.cos(a), q * r * np.sin(a), h * (1.12 - .72 * q ** 2) + .02]); d = np.array([np.cos(a) * q * .7, np.sin(a) * q * .7, 1.0]); d /= np.linalg.norm(d); s, n = frame(d); w = g.uniform(.026, .036); t = np.linspace(0, 2 * np.pi, 8, endpoint=False)
        R = o + (np.cos(t)[:, None] * s + np.sin(t)[:, None] * n) * w * np.where(np.arange(8) % 2, .72, 1.0)[:, None] + d * .008; T = np.array([[8, j, (j + 1) % 8] for j in range(8)]); V = np.vstack([R, o])
        if np.cross(V[T[0, 1]] - V[T[0, 0]], V[T[0, 2]] - V[T[0, 0]])[2] < 0: T = T[:, ::-1]
        p.tris(V, T, flowers[i % len(flowers)], crease=70, lod=FINE)
    t = np.linspace(0, 2 * np.pi, 8, endpoint=False)
    for l, k, sd in ((0, .78, 0), (1, 1.0, 110)): V = np.vstack([np.c_[r * np.cos(t), r * np.sin(t), np.full(8, h * .12 * k)], np.c_[r * .55 * np.cos(t), r * .55 * np.sin(t), np.full(8, h * .72 * k)], [[0, 0, h * k]]]); p.tris(V, [[j, (j + 1) % 8, 8 + (j + 1) % 8] for j in range(8)] + [[j, 8 + (j + 1) % 8, 8 + j] for j in range(8)] + [[16, 8 + j, 8 + (j + 1) % 8] for j in range(8)], "leaf_green", crease=70, seed=sd, lod=(l,))


def planter(p, r=.86, h=1.40, mat="concrete_white", flowers=(), below=.5, seed=7, leaves=210):
    """Octagonal planter with a round-edged rim, standing on the origin, with soil and a low mound of leaves."""
    R = lambda k, z: np.c_[polygon(k, 8), np.full(8, z)]
    S = [(r, -below), (r, .24), (r - .03, .27), (r - .09, .29), (r - .13, h * .70), (r - .07, h * .73), (r - .07, h * .79), (r - .12, h * .80), (r - .10, h * .86), (r + .02, h * .90), (r + .05, h * .945), (r + .02, h * .985), (r - .05, h), (r - .16, h)]
    p.loft([R(*v) for v in S], mat, smooth_u=False, smooth_v=False, caps=False, lod=FINE); p.loft([R(*S[i]) for i in (0, 1, 3, 4, 8, 10, 12)], mat, smooth_u=False, smooth_v=False, caps=True, lod=(1,)); p.box(-r * .8, r * .8, -r * .8, r * .8, -below, h, mat, skip="D", lod=FAR)
    p.loft([R(r - .16, h), R(r - .16, h - .07)], mat, smooth_u=False, smooth_v=False, caps=False, lod=FINE); p.poly(R(r - .16, h - .07), "wood_door", tint=20, lod=FINE)
    with p.at(0, 0, h - .07) as c: foliage(c, r - .20, .22, seed, leaves, flowers=flowers)
    p.collide(*_prism(polygon(r * .93, 8), -below, h))


def _prism(ring, z0, z1):
    from kit.mesh import prism_mesh
    return prism_mesh(np.asarray(ring, float), z0, z1)


# ---------------------------------------------------------------------------------------------- the ribbed arch of 1915-1920
def ribs(b, x0, x1, zs, zc, ys, mat, *, w=.42, dc=.42, ds=.62, flare=.5, n=(22, 10, 6)):
    """Parallel arch ribs at the offsets ys. Returns the back of the arch for the columns that stand on it."""
    for i, y in enumerate(ys):
        for l in ALL:
            if l == 2 and i not in (0, len(ys) - 1): continue
            S, E = arch(x0, x1, zs, zc, dc, ds, n[l], flare); b.solid(prism_y(np.vstack([S, E[::-1]]), y - w / 2, y + w / 2), mat, crease=32, lod=(l,))
    return arch(x0, x1, zs, zc, dc, ds, 60, flare)[1]


def bracket(b, x, y0, y1, zt, h, mat, w=.26, lod=FINE):
    """Bracket under the overhanging edge of a deck: from y0 (at the column) out to y1, its top at zt, with the small pointed corbel at its tip."""
    s = np.sign(y1 - y0); r = [(y0, zt), (y0, zt - h), (y1 - s * .22, zt - .16), (y1 - s * .16, zt - .24), (y1 - s * .06, zt - .16), (y1 - s * .06, zt)]
    b.solid(prism_x(r, x - w / 2, x + w / 2), mat, crease=20, lod=lod)


# ---------------------------------------------------------------------------------------------- paving that meets the drawn ground
import shapely


class Skin:
    """Paving that carries a floor on to the drawn ground (the class Apron of centre_asbury_bridge.py for the other bridges): V outline in plan, counter-clockwise; one word per side: deck (height given by z(point)),
    rim (flush with the drawn ground), lawn and wall (over the ground, never lower than floor[word]), side (free). Between them the surface is as even as a stretched skin and stays above the drawn ground.
    draw: parts of (material, tone, polygon or None); uv: texture coordinates for (material, points), None = metres in plan."""
    def __init__(s, b, V, sides, z, step, like=None, floor=None):
        """like: the fine skin that a coarser one follows."""
        s.b, s.V, s.sides, s.step, s.like, s.floor = b, np.array(V, float), sides.split(), step, like, floor or {}; from shapely.geometry import Polygon; s.poly = Polygon(s.V); n = len(V); s.more = []; s.cut = []
        for i in range(n): L = np.hypot(*(s.V[(i + 1) % n] - s.V[i])); m = max(1, int(np.ceil(L / (step if s.sides[i] in ("rim", "lawn", "wall") else step * 1.25) - .01))); s.cut.append(list(np.arange(m) / m))
        for s.rounds in range(30):                             # finer where a straight piece stands more than 9 mm over the ground at the seam, or where the ground comes too near inside
            s.net(); s.high() if like else s.skin(z); again = False
            if not like:
                for w, i, j, t, g in s.seam:
                    if w == "rim" and (s.h[i] * (1 - t) + s.h[j] * t - g).max() > .009 and np.hypot(*(s.P[j] - s.P[i])) > .3: k = s.S[i][1]; c = s.cut[k]; u = c.index(s.par[i]); c.insert(u + 1, (c[u] + (c[u + 1] if u + 1 < len(c) else 1)) / 2); again = True
            q, v = s.worst
            if v > (.0012 if not like else .003) and len(s.more) < 14 and np.hypot(*(s.P - q).T).min() > .12: s.more.append(q); again = True
            if not again: break

    def net(s):
        """Points along the sides and in between, and the triangles that fill the outline."""
        from scipy.spatial import Delaunay
        V, step, n = s.V, s.step, len(s.V); P, S, s.par = [], [], []
        for i in range(n): p, q = V[i], V[(i + 1) % n]; P += [p + (q - p) * k for k in s.cut[i]]; S += [[(i - 1) % n if k == 0 else i, i] for k in s.cut[i]]; s.par += s.cut[i]
        s.nb, s.S = len(P), S; x0, y0, x1, y1 = s.poly.bounds; h = step * .87; G = np.array([(x + step * .5 * (k % 2), y) for k, y in enumerate(np.arange(y0, y1 + h, h)) for x in np.arange(x0 - step, x1 + step, step)]); G = G[shapely.contains_xy(s.poly.buffer(-.42 * step), G[:, 0], G[:, 1])]
        if s.more: M = np.array(s.more); G = np.vstack([G[np.array([np.hypot(*(M - g).T).min() > .3 * step for g in G], bool)], M])
        s.P = P = np.vstack([P, G]); T = Delaunay(P).simplices; A = lambda T: .5 * np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); a = A(T); T[a < 0] = T[a < 0][:, ::-1]; c = P[T].mean(1); s.T = T = T[(np.abs(a) > 1e-6) & shapely.contains_xy(s.poly, c[:, 0], c[:, 1])]
        assert abs(A(T).sum() - s.poly.area) < 1e-6, ("the triangles do not fill the outline", A(T).sum(), s.poly.area)
        K = 9; s.B = B = np.array([(i, j, K - i - j) for i in range(K + 1) for j in range(K + 1 - i)], float) / K; s.Q = Q = np.einsum("kv,tvx->tkx", B, P[T]); g = s.b.ground(Q[..., 0].ravel(), Q[..., 1].ravel()).reshape(Q.shape[:2])
        edge = shapely.union_all([shapely.LineString([V[i], V[(i + 1) % n]]) for i in range(n) if s.sides[i] in ("rim", "lawn", "wall")]); s.g = g + (.001 + .007 * np.clip(shapely.distance(shapely.points(Q), edge) / .35, 0, 1) if s.like is None else .004 * np.clip(shapely.distance(shapely.points(Q), edge) / .35, 0, 1))

    def high(s): s.h = s.like.z(s.P); s.done()

    def done(s):
        P, T, N = s.P, s.T, len(s.P); need = s.g - np.einsum("kv,tv->tk", s.B, s.h[T]); t, k = np.unravel_index(need.argmax(), need.shape); s.worst = s.Q[t, k].copy(), float(need[t, k]); X = np.dstack([P[T], s.h[T][..., None]]); c = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]); s.n = np.zeros((N, 3)); [np.add.at(s.n, T[:, k], c) for k in range(3)]; s.n /= np.linalg.norm(s.n, axis=1)[:, None]

    def skin(s, z):
        P, T, N, B = s.P, s.T, len(s.P), s.B; fix = np.full(N, np.nan)
        for i in range(s.nb):
            if any(s.sides[k] == "deck" for k in s.S[i]): fix[i] = z(P[i])
        s.fit(fix, z); W = np.zeros((N, N)); free = np.isnan(s.h); act = np.zeros(N, bool); h = s.h.copy(); low = np.full(N, -np.inf)
        for t in T:
            for k in range(3): i, j, o = t[k], t[(k + 1) % 3], t[(k + 2) % 3]; u, v = P[i] - P[o], P[j] - P[o]; w = max(.02, (u @ v) / abs(np.cross(u, v))); W[i, j] += w; W[j, i] += w
        W = np.diag(W.sum(1)) - W
        for it in range(40):
            f = np.flatnonzero(free & ~act); r = np.flatnonzero(~(free & ~act)); h[r] = np.where(act[r], low[r], h[r]); h[f] = np.linalg.solve(W[np.ix_(f, f)], -W[np.ix_(f, r)] @ h[r]) if len(f) else []; up = 0
            need = s.g - np.einsum("kv,tv->tk", B, h[T]); m = need.max(1)
            for t in np.flatnonzero(m > 3e-4):
                k = need[t].argmax(); v = [i for i in range(3) if free[T[t, i]] and B[k, i] > .15]
                if v: w = B[k][v]; v_ = T[t][v]; low[v_] = np.maximum(low[v_], h[v_] + m[t] * np.minimum(1.6, w / (w * w).sum())); act[v_] = True; up += 1
            if not up: break
        s.h = h; s.done()

    def fit(s, fix, z):
        """Heights along the outer sides: on the ground, at most as far above it as the straight pieces between two points need."""
        from scipy.optimize import linprog
        P, nb = s.P, s.nb; s.h = fix; c = [i for i in range(nb) if any(s.sides[k] in ("rim", "lawn", "wall") for k in s.S[i]) and np.isnan(fix[i])]; at = {i: k for k, i in enumerate(c)}; A, u, m = [], [], len(c); s.seam = []
        for i in range(nb):
            j = (i + 1) % nb; k = s.S[i][1]; w = s.sides[k]
            if w not in ("rim", "lawn", "wall"): continue
            d = P[j] - P[i]; L = np.hypot(*d); o = np.array([d[1], -d[0]]) / L; t = np.linspace(0, 1, int(L / .03) + 2); q = P[i] + d * t[:, None]; g = np.max([s.b.ground(*(q + o * v).T) for v in ((0, .04) if w != "wall" else (0, -.12, -.18, -.25))], 0); s.seam.append((w, i, j, t, g))
            for t_, g_ in zip(t, g):
                r = np.zeros(m + 1); e = 0.0
                for v, x in ((i, 1 - t_), (j, t_)):
                    if v in at: r[at[v]] += x
                    else: e += fix[v] * x
                A.append(-r); u.append(e - g_ - .002)
                if w == "rim": r = r.copy(); r[m] = -1; A.append(r); u.append(g_ - e)
        level = [max([s.floor.get(s.sides[k], -99.) for k in s.S[i]]) for i in c]; res = linprog(np.r_[np.full(m, 2e-3), 1], A_ub=np.array(A), b_ub=np.array(u), bounds=[(v, None) for v in level] + [(0, None)]); assert res.success, res.message
        for i, v in zip(c, res.x): s.h[i] = v
        s.gap = float(res.x[m])

    def find(s, P):
        P = np.asarray(P, float); q = P.reshape(-1, P.shape[-1])[:, :2]; T = s.P[s.T]; u, v = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; d = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]; w = q[:, None] - T[:, 0]; a = (w[..., 0] * v[:, 1] - w[..., 1] * v[:, 0]) / d; c = (u[:, 0] * w[..., 1] - u[:, 1] * w[..., 0]) / d
        i = np.maximum(np.maximum(-a, -c), a + c - 1).argmin(1); j = np.arange(len(i)); return i, np.stack([1 - a[j, i] - c[j, i], a[j, i], c[j, i]], 1)

    def z(s, P): i, w = s.find(P); return (s.h[s.T[i]] * w).sum(1).reshape(np.shape(P)[:-1])

    def draw(s, parts, lod, uv=None):
        """parts: (material, tone, polygon in plan). Every triangle is cut along their borders; all pieces share the even shading of the skin."""
        tri = shapely.polygons(s.P[s.T])
        for m, tone, area in parts:
            area = s.poly if area is None else area
            V, N, I, n = [], [], [], 0; hit = np.flatnonzero(shapely.intersects(tri, area)); cut = shapely.intersection(tri[hit], area)
            for t, c in zip(hit, cut):
                for q in (c.geoms if hasattr(c, "geoms") else [c]):
                    if q.geom_type != "Polygon" or q.area < 1e-5: continue
                    p = np.array(shapely.geometry.polygon.orient(q).exterior.coords[:-1]); X = s.P[s.T[t]]; M = np.linalg.solve(np.vstack([X.T, np.ones(3)]), np.vstack([p.T, np.ones(len(p))])).T; f = earcut2([p]); V.append(np.c_[p, M @ s.h[s.T[t]]]); N.append(M @ s.n[s.T[t]]); I.append(np.asarray(f) + n); n += len(p)
            if n: V = np.vstack(V); s.b.emit(V, np.vstack(I), np.vstack(N), V[:, :2] if uv is None else uv(m, V), m, tone, lod=lod)

    def chain(s, *kinds):
        """The points along the outer sides, in order, with their heights."""
        k = [i for i in range(s.nb) if s.sides[s.S[i][1]] in kinds]; a = next(i for i in k if (i - 1) % s.nb not in k); r = [a]
        while r[-1] in k: r.append((r[-1] + 1) % s.nb)
        return np.c_[s.P[r], s.h[r]]

    def collide(s, dz=-.014):
        """The floor to walk on, in under the deck by 5 cm."""
        C = np.c_[s.P, s.h + dz]; V = s.V
        for k in range(s.nb):
            for i in set(s.S[k]):
                if s.sides[i] == "deck": d = V[(i + 1) % len(V)] - V[i]; d = d / np.hypot(*d); C[k, :2] += np.array([d[1], -d[0]]) * .05
        s.b.collide(C, s.T)

    def edge(s, mat, *kinds, tint=None, lod=FINE, depth=.12):
        """The upright face under the outer sides, down into the ground."""
        E = s.chain(*kinds); g = np.min([s.b.ground(E[:, 0] + u, E[:, 1] + v) for u in (-.15, 0, .15) for v in (-.15, 0, .15)], 0); s.b.grid(np.stack([np.c_[E[:, :2], np.minimum(E[:, 2] - depth, g - .1)], E], 1), mat, tint=tint, lod=lod)


def lay(b, V, sides, z, step, **kw):
    """A Skin with this distance between its points, or the nearest one whose triangles fill the outline: whether they do depends on the heights of the ground."""
    for f in (1, .93, 1.07, .86, 1.15, .8, .7):
        try: return Skin(b, V, sides, z, step * f, **kw)
        except AssertionError as e: why = e
    raise why
