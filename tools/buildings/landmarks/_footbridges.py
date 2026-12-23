"""Footbridges and cart bridges of wood and light steel: deck boards, beams, posts and rails along any line (used by the *_footbridge.py and drive_*_bridge.py scripts beside this file;
build_all.py skips names that begin with _).

s = metres along the middle of the deck, o = metres to the left of it, z = metres above the deck (or absolute with on=False). The model's own frame begins at the first point of the line."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _bridges import *

WOOD, DECK, CONC = "wood_weathered", "wood_deck", "concrete_smooth"


class Walk:
    def __init__(self, slug, name, pts, hs, hz):
        from scipy.interpolate import CubicSpline, PchipInterpolator
        P = np.asarray(pts, float); u = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; v = np.linspace(0, u[-1], 400); Q = CubicSpline(u, P)(v) if len(P) > 2 else P[0] + (P[1] - P[0]) * (v / u[-1])[:, None]
        d = Q[-1] - Q[0]; self.b = b = Building(slug, name, osm=(), origin=Q[0], angle=float(np.degrees(np.arctan2(d[1], d[0])))); b.services = None; stand(b)
        self.q = b.local(Q); self.s = np.r_[0, np.cumsum(np.hypot(*np.diff(self.q, axis=0).T))]; self.L = float(self.s[-1]); t = np.gradient(self.q, self.s, axis=0); self.t = t / np.linalg.norm(t, axis=1)[:, None]
        self.bent = len(P) > 2; self.f, self.h0, self.h1 = PchipInterpolator(hs, hz), hs[0], hs[-1]

    def H(self, s): return self.f(np.clip(np.asarray(s, float), self.h0, self.h1))
    def P(self, s, o, z=0.0, on=True):
        s, o = np.broadcast_arrays(np.asarray(s, float), np.asarray(o, float)); f = lambda v: np.interp(s, self.s, v); x, y, tx, ty = f(self.q[:, 0]), f(self.q[:, 1]), f(self.t[:, 0]), f(self.t[:, 1]); e = np.minimum(s, 0) + np.maximum(s - self.L, 0)
        return np.stack([x + tx * e - ty * o, y + ty * e + tx * o, (self.H(s) if on else 0) + z + np.zeros_like(s)], -1)
    def g(self, s, o): p = self.P(s, o); return np.asarray(self.b.ground(p[..., 0], p[..., 1]))
    def low(self, s, o, r=.5): """Lowest ground within r metres."""; return min(float(self.g(s + a, o + c)) for a in (-r, 0, r) for c in (-r, 0, r))
    def ang(self, s): return float(np.degrees(np.arctan2(np.interp(s, self.s, self.t[:, 1]), np.interp(s, self.s, self.t[:, 0]))))
    def st(self, a, c, step): return np.array([a, c]) if not self.bent and np.ptp(np.diff(self.H(np.linspace(a, c, 9)))) < .004 else np.linspace(a, c, max(2, int(round((c - a) / step)) + 1))

    # -------------------------------------------------------- pieces along the line
    def run(self, ring, S, mat, lod=ALL, caps=True, tint=None, skip=(), on=True, seed=0.0):
        """Cross section (o, z) drawn along the walk, its grain lengthwise; every edge of it is a strip of its own."""
        r = np.asarray(ring, float); q = np.roll(r, -1, 0); r = r[::-1] if (r[:, 0] * q[:, 1] - q[:, 0] * r[:, 1]).sum() > 0 else r; n = len(r); S = np.asarray(S, float)
        for i in range(n):
            if i in skip: continue
            j = (i + 1) % n; w = float(np.hypot(*(r[j] - r[i]))); uv = np.stack([np.c_[np.full(len(S), seed), S + seed * 7], np.c_[np.full(len(S), seed + w), S + seed * 7]], 1); self.b.grid(np.stack([self.P(S, r[i, 0], r[i, 1], on), self.P(S, r[j, 0], r[j, 1], on)], 1), mat, uv=uv, lod=lod, tint=tint)
        if caps: self.b.poly(self.P(S[0], r[:, 0], r[:, 1], on), mat, lod=lod, tint=tint); self.b.poly(self.P(S[-1], r[:, 0], r[:, 1], on)[::-1], mat, lod=lod, tint=tint)

    def beam(self, o, w, z0, z1, S, mat=WOOD, **kw):
        """Square timber along the walk; faces for skip: 0 top, 1 left side (+o), 2 bottom, 3 right side."""
        self.run([(o - w / 2, z1), (o + w / 2, z1), (o + w / 2, z0), (o - w / 2, z0)], S, mat, seed=abs(o) * 1.7 + z1, **kw)

    def block(self, s, o, w, d, z0, z1, mat=WOOD, skip="", lod=ALL, tint=None, bevel=0, ab=False):
        """Upright box, w along the walk and d across it, from z0 to z1 above the deck (ab: absolute heights)."""
        x, y, z = self.P(s, o); z = 0 if ab else z
        with self.b.at(x, y, z, rot=self.ang(s)) as p: p.box(-w / 2, w / 2, -d / 2, d / 2, z0, z1, mat, skip=skip, lod=lod, tint=tint, bevel=bevel)

    def deck(self, W, s0, s1, *, mat=DECK, along=False, t=.04, step=2.5, tint=None, sag=.0):
        """Boards from -W to W: across the walk, or lengthwise with along=True; faces, underside and the floor to walk on."""
        for l, k in ((0, step), (1, step * 2), (2, step * 4)):
            S = self.st(s0, s1, k); uv = np.stack([np.c_[np.full(len(S), 0.0), S], np.c_[np.full(len(S), 2 * W), S]], 1) if along else None; G = np.stack([self.P(S, -W), self.P(S, W)], 1); self.b.grid(G, mat, uv=uv, lod=(l,), tint=tint)
            if l < 2: self.b.grid(np.stack([self.P(S, -W + .02, -t), self.P(S, W - .02, -t)], 1), mat, uv=uv, flip=True, lod=(l,), tint=74)
            for o in (-W, W): self.b.grid(np.stack([self.P(S, o, -t), self.P(S, o, 0)], 1), WOOD if mat == DECK else mat, flip=o > 0, lod=(l,), tint=136) if l < 2 else None
        for s in (s0, s1): c = self.P(s, np.array([-W, W, W, -W]), np.array([-t, -t, 0, 0])); self.b.poly(c[::-1] if s == s0 else c, WOOD if mat == DECK else mat, lod=FINE, tint=136)
        self.floor(W, s0, s1, step)

    def floor(self, W, s0, s1, step=2.5, reach=.35):
        S = self.st(s0, s1, step); S = np.r_[s0 - reach, S, s1 + reach]; z = np.r_[-.06, np.full(len(S) - 2, -.012), -.06]
        for i in range(len(S) - 1): a, c, d, e = self.P(S[i], -W, z[i]), self.P(S[i + 1], -W, z[i + 1]), self.P(S[i + 1], W, z[i + 1]), self.P(S[i], W, z[i]); self.b.collide([a, c, d, e], [[0, 1, 2], [0, 2, 3]])

    def bent_(self, s, W, zb, *, w=.14, brace=True, posts=None, foot=True, cap=.24):
        """A trestle across the walk: posts into the ground, double cap beam under the stringers (their underside lies at zb), crossed boards when it is high."""
        x, y, z = self.P(s, 0); O = [-W + .16, W - .16] if posts is None else posts; G = [self.low(s, o, .25) for o in O]
        with self.b.at(x, y, z, rot=self.ang(s)) as p:
            for k in (-1, 1): p.box(k * (w / 2 + .024) - .024, k * (w / 2 + .024) + .024, -W - .02, W + .02, zb - cap, zb, WOOD, bevel=0, lod=FINE, tint=140)
            p.box(-w / 2 - .04, w / 2 + .04, -W - .02, W + .02, zb - cap, zb, WOOD, bevel=0, lod=(1,), tint=140)
            for o, g in zip(O, G):
                p.box(-w / 2, w / 2, o - w / 2, o + w / 2, g - .65 - z, zb - .02, WOOD, skip="TD", bevel=0, lod=ALL, tint=144); p.collide_box(-w / 2, w / 2, o - w / 2, o + w / 2, g - z - .4, zb)
                if foot: c = np.linspace(0, 2 * np.pi, 8, endpoint=False) + .39; R = lambda r, v: np.c_[r * np.cos(c), o + r * np.sin(c), np.full(8, v)]; p.loft([R(.21, g - .5 - z), R(.21, g + .05 - z), R(.17, g + .08 - z)], CONC, smooth_v=False, caps=True, lod=FINE)
            H = zb - cap - max(G) + z
            if brace and H > 1.3:
                a, c = zb - cap - .05, max(max(G) - z + .30, zb - cap - 2.4)
                for k, (u, v) in ((-1, (O[0], O[-1])), (1, (O[-1], O[0]))):
                    d = np.array([v - u, a - c]); m = np.array([-d[1], d[0]]) / np.hypot(*d) * .07; q = [(u - m[0], c - m[1]), (v - m[0], a - m[1]), (v + m[0], a + m[1]), (u + m[0], c + m[1])]; x0 = k * (w / 2 + .02); p.solid(prism_x(q, x0 - .02, x0 + .02), WOOD, crease=10, lod=MID, tint=134)
        return O, G

    def sill(self, s, W, zb, k, *, mat="concrete_stained", t=.30, foot=.7, back=.0):
        """End support: a wall under the last beam ends, its foot in the ground; k = +1 at the first end, -1 at the last (the side that shows)."""
        O = np.linspace(-W - .06, W + .06, 5); g = np.array([min(self.low(s, o, .3), self.low(s + .7 * k, o, .3)) for o in O]); z = float(self.H(s)); a, c = sorted((s - t / 2, s + t / 2)); lo = np.minimum(g - foot, z + zb - .5)
        f = self.P(np.full(5, s + t / 2 * k), O, 0, False); h = self.P(np.full(5, s - t / 2 * k), O, 0, False); up = lambda q, v: np.c_[q[:, :2], v if np.ndim(v) else np.full(5, v)]; top = z + zb + back
        self.b.grid(np.stack([up(f, lo), up(f, z + zb)], 1), mat, flip=k < 0); self.b.grid(np.stack([up(f, z + zb), up(h, z + zb)], 1), mat, flip=k < 0, lod=MID)
        for i, fl in ((0, k < 0), (4, k > 0)): self.b.grid(np.stack([np.array([up(h, lo)[i], up(h, z + zb)[i]]), np.array([up(f, lo)[i], up(f, z + zb)[i]])]), mat, flip=fl, lod=MID)
        if back: self.b.grid(np.stack([up(h, z + zb), up(h, top)], 1), mat, flip=k < 0, lod=MID)
        self.b.grid(np.stack([up(h, lo)[[0, 4]], up(h, top)[[0, 4]]], 1), mat, flip=k > 0, lod=MID)      # its back, in the bank
        self.b.collide([up(f, lo)[0], up(f, lo)[-1], up(f, z + zb)[-1], up(f, z + zb)[0]], [[0, 1, 2], [0, 2, 3]])

    # -------------------------------------------------------- rails
    def rail(self, o, s0, s1, *, h=1.07, every=1.9, low=-.30, kind="pickets", gap=.125, boards=3, tint=None, ends=True):
        """Wooden rail at offset o: posts bolted to the outside of the deck, flat cap, two rails with square pickets between them, or boards lengthwise (kind="boards")."""
        b = self.b; n = max(1, int(round((s1 - s0) / every))); S = np.linspace(s0, s1, n + 1); R = lambda l: self.st(s0 - .06, s1 + .06, every * (1, 2, 4)[l])
        for i, s in enumerate(S): self.block(s, o, .09, .09, low, h - .04, skip="T", lod=MID if i % 2 == 0 or i == n else FINE, tint=152)
        for l in ALL: self.beam(o, .14, h - .04, h, R(l), lod=(l,), tint=tint or 150)
        for l in MID: self.beam(o, .042, h - .13, h - .042, R(l), lod=(l,), tint=142, caps=False, skip=(0,))
        if kind == "pickets":
            for l in ALL: self.beam(o, .042, .07, .16, R(l), lod=(l,), tint=142, caps=False)
            m = int(round((s1 - s0) / gap)); T = s0 + (np.arange(m) + .5) * (s1 - s0) / m; T = T[np.abs(T[:, None] - S[None]).min(1) > .06]
            for l, w, T_ in ((0, .036, T), (1, .075, T[::4])):
                r = [(-w / 2, -.018), (w / 2, -.018), (w / 2, .018), (-w / 2, .018)]; V, I = [], []
                for k, s in enumerate(T_):
                    c = np.array([self.P(s, o, z) for z in (.10, h - .06)]); a = np.radians(self.ang(s)); t = np.array([np.cos(a), np.sin(a)]); m_ = np.array([-t[1], t[0]])
                    V += [[*(p[:2] + t * x + m_ * y), p[2]] for p in c for x, y in r]; I += [[k * 8 + v for v in q] for e in ((0, 2) if l else range(4)) for q in ((e, (e + 1) % 4, 4 + (e + 1) % 4), (e, 4 + (e + 1) % 4, 4 + e))]
                b.tris(np.array(V), np.array(I), WOOD, crease=10, lod=(l,), tint=148)
        else:
            for z in np.linspace(.16, h - .30, boards):
                for l in ALL: self.beam(o - np.sign(o) * .065, .04, z - .07, z + .07, R(l), lod=(l,), tint=148, caps=False)
        self.guard(o, s0, s1, h)

    def guard(self, o, s0, s1, h, step=4.0):
        S = self.st(s0, s1, step)
        for a, c in zip(S[:-1], S[1:]): self.b.collide([self.P(a, o, -.3), self.P(c, o, -.3), self.P(c, o, h), self.P(a, o, h)], [[0, 1, 2], [0, 2, 3]])

    def cables(self, o, s0, s1, *, h=1.07, every=1.6, n=9, mat="aluminium", low=-.18):
        """Light metal rail: flat posts, round top rail, thin horizontal wires."""
        b = self.b; m = max(1, int(round((s1 - s0) / every))); S = np.linspace(s0, s1, m + 1)
        for i, s in enumerate(S): self.block(s, o, .012, .06, low, h - .02, mat, lod=MID if i % 2 == 0 else FINE); self.block(s, o - np.sign(o) * .035, .10, .012, low, -.02, mat, lod=FINE)
        for l, k, sides in ((0, every * 2, 6), (1, every * 4, 3)): b.pipe(self.P(self.st(s0 - .05, s1 + .05, k), o, h), .024, mat, n=(sides if l == 0 else 0, sides if l == 1 else 0, 0), lod=(l,))
        for l in (0, 1):
            T = self.st(s0, s1, every * (2, 4)[l])
            for z in np.linspace(.10, h - .10, n)[::(1, 2)[l]]:
                for f in (False, True): b.grid(np.stack([self.P(T, o + (.004 if f else -.004), z - (.004, .008)[l]), self.P(T, o + (.004 if f else -.004), z + (.004, .008)[l])], 1), mat, flip=f, lod=(l,))
        self.beam(o, .05, h - .05, h, self.st(s0, s1, every * 6), mat, lod=FAR); self.guard(o, s0, s1, h)

    # -------------------------------------------------------- shadow, last words
    def shade(self, W, s0, s1, thick, step=5.0, rails=(), h=1.07, deep=True):
        """Shadow solids: the deck as a slab, the caps of the rails, and the two ends, which go down far so that nothing takes the open space under the deck for a solid block."""
        F = [[0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7], [0, 3, 2], [0, 2, 1], [4, 5, 6], [4, 6, 7]]; S = self.st(s0, s1, step)
        def box(a, c, o0, o1, z0, z1): self.b.shadow(np.array([self.P(s, o, z) for s in (a, c) for o, z in ((o1, z0), (o0, z0), (o0, z1), (o1, z1))]), np.array(F)[:, ::-1] if False else np.array(F))
        for a, c in zip(S[:-1], S[1:]): box(a, c, -W, W, -thick, -.05)
        for o in rails:
            for a, c in zip(S[:-1], S[1:]): box(a, c, o - .07, o + .07, h - .06, h - .01); box(a, c, o - .02, o + .02, .08, .34)
        if deep: box(s0 - .3, s0 + .12, -W, W, -7.0, -.08); box(s1 - .12, s1 + .3, -W, W, -7.0, -.08)

    def done(self, *notes):
        for n in notes: self.b.note(n)
        self.b.foot_ok(7, "a bridge: its slab hangs free"); self.b.foot_ok(12, "a bridge has no door"); return self.b


def ibeam(w, o, S, zt, h, fl=.09, mat="paint_umber", tint=150):
    """Rolled steel beam under a deck: its top at zt, h deep; beyond 60 m a plain bar."""
    r = [(-fl, zt - h), (fl, zt - h), (fl, zt - h + .022), (.008, zt - h + .022), (.008, zt - .022), (fl, zt - .022), (fl, zt), (-fl, zt), (-fl, zt - .022), (-.008, zt - .022), (-.008, zt - h + .022), (-fl, zt - h + .022)]
    w.run([(o + a, z) for a, z in r], S, mat, lod=FINE, tint=tint, skip=(4,)); w.run([(o - .06, zt - h), (o + .06, zt - h), (o + .06, zt), (o - .06, zt)], S, mat, lod=COARSE, tint=tint - 14, caps=False)


def cart(slug, name, pts, hs, hz, W, pier=()):
    """Bridge for golf carts: boards across two steel beams, lengthwise boards for the wheels, low timber kerbs on blocks, no rail."""
    w = Walk(slug, name, pts, hs, hz); L = w.L; step = 2.6; n = int(round(L / step)); T = np.linspace(0, L, n + 1)
    w.deck(W, 0, L, tint=150, t=.07, step=step); zt = -.07; h = .46
    for o in (-.62, .62):                                      # the wheel tracks
        S = np.linspace(.05, L - .05, n + 1); uv = np.stack([np.c_[np.full(n + 1, 0.0), S], np.c_[np.full(n + 1, .584), S]], 1); w.b.grid(np.stack([w.P(S, o - .29, .03), w.P(S, o + .29, .03)], 1), DECK, uv=uv, lod=MID, tint=164)
        for e, f in ((o - .29, False), (o + .29, True)): w.b.grid(np.stack([w.P(S, e, 0), w.P(S, e, .03)], 1), WOOD, flip=f, lod=FINE, tint=130)
    for o in (-W + .08, W - .08):
        for l, k in ((0, 1), (1, 2), (2, 4)): w.beam(o, .14, .08, .21, T[::k] if (n % k) == 0 else np.linspace(0, L, max(2, n // k + 1)), lod=(l,), tint=140, caps=l == 0)
        for s in np.arange(.4, L, 1.5): w.block(s, o, .24, .13, -.005, .085, skip="TD", lod=FINE, tint=124)
        A, B = w.P(T, o, 0), w.P(T, o, .5)
        for i in range(n): w.b.collide([A[i], A[i + 1], B[i + 1], B[i]], [[0, 1, 2], [0, 2, 3]])
    for o in (-.82, .82): ibeam(w, o, T, zt, h)
    for s in np.linspace(1.2, L - 1.2, max(3, int(L / 3.4))): w.block(s, 0, .05, 1.60, zt - h + .08, zt - .10, "paint_umber", lod=FINE, tint=140)
    for s, k in ((.22, 1), (L - .22, -1)): w.sill(s, W + .15, zt - h, k, mat="concrete_stained", t=.44, foot=.8, back=h)
    w.shade(W, 0, L, .5, step=6)
    return w.done(f"{name}: position, width, height, camber and the missing rail are measured (lidar 2018), boards and wheel tracks are seen on the aerial of 2021; beams, kerbs and abutments are guessed")


def pad(b, ring, z0, mat="walk_concrete", lift=.03, cell=.8, deep=.30, tint=None):
    """A concrete slab on the ground, for example between two bridges: ring in campus metres, z0 its least height; where the ground is higher the slab lies `lift` above it. Its edges go into the ground."""
    from shapely.geometry import Polygon, box as sbox
    from shapely.geometry.polygon import orient
    R = np.array(orient(Polygon(b.local(np.asarray(ring, float)))).exterior.coords)[:-1]; whole = Polygon(R); up = np.array([0, 0, 1.0]); z = lambda p: np.maximum(z0, b.high(p[:, 0], p[:, 1], .6) + lift); V, I, m = [], [], 0; x0, y0, x1, y1 = whole.bounds
    for x in np.arange(np.floor(x0 / cell), np.ceil(x1 / cell)) * cell:
        for y in np.arange(np.floor(y0 / cell), np.ceil(y1 / cell)) * cell:
            q = whole.intersection(sbox(x, y, x + cell, y + cell))
            for g in getattr(q, "geoms", [q]):
                if g.geom_type != "Polygon" or g.area < 1e-4: continue
                r = np.array(orient(g).exterior.coords)[:-1]; V.append(np.c_[r, z(r)]); I.append(earcut2([r]) + m); m += len(r)
    V, I = np.vstack(V), np.vstack(I); b.emit(V, I, np.tile(up, (len(V), 1)), V[:, :2], mat, tint=tint, lod=FINE)
    T = earcut2([R]); C = np.c_[R, z(R)]; b.emit(C, T, np.tile(up, (len(C), 1)), C[:, :2], mat, tint=tint, lod=COARSE); b.collide(C - [0, 0, .012], T)
    for a, c in zip(R, np.roll(R, -1, 0)):                     # the edge of the slab
        n = max(1, int(round(np.hypot(*(c - a)) / cell))); e = a + (c - a) * np.linspace(0, 1, n + 1)[:, None]; t = z(e); g = np.asarray(b.ground(e[:, 0], e[:, 1])); b.grid(np.stack([np.c_[e, np.minimum(g, t) - deep], np.c_[e, t]], 1), "concrete_stained", lod=MID)
