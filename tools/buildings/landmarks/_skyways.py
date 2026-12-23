"""Glass bridges and galleries of the hospital: glass between white fins, white edges above and below, tubes of the trusses behind the glass, round white columns
(used by the *_skyway.py and *_gallery.py scripts beside this file; build_all.py skips names that begin with _).

A Front is one glass wall: its points stand at the fins, from left to right as seen from outside. Every height is an array with one value per point.
The glass of the game is not transparent. The glass shader has three uses for bridges (src/world/buildings/uses.ts, bBridge() in glass.glsl.ts): SKY shows floor, ceiling, lamps, the truss
and the glass of the other side with the trees and the sky behind it, HOUSE the same with a wall instead of the far glass, PIPE a painted steel tube close behind the pane. Without them (SEE is
False) the panes show an ordinary room, and tubes and lamps are drawn in front of the glass."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _bridges import *
from kit.mesh import prism_mesh, unit
from shapely.geometry import Polygon, box as _box

GLASS, DARK, WHITE, LINE, TUBE, LIGHT = "glass_curtain", "glass_dark", "paint_white", "metal_panel_dark", "spandrel_teal", "lamp_glow"      # the tubes are painted pale mint; behind the glass they look like spandrel_teal (measured on a photograph against the white fins)
SEE = "skyway:" in open(os.path.join(ROOT, "src", "world", "buildings", "uses.ts"), encoding="utf8").read()
SKY, HOUSE, PIPE = (210, 230, 250) if SEE else (90, 90, None)   # room uses as tints of the kit; 90 = lobby: lit until late, no blinds
# profiles (distance out from the glass, height above the line they follow), from below over the front to the top
ROOF_EDGE = {0: [(-.02, -.27), (.17, -.27), (.17, -.165), (.20, -.15), (.27, -.14), (.27, 0), (-.25, 0)], 1: [(-.02, -.27), (.17, -.27), (.27, -.14), (.27, 0), (-.25, 0)], 2: [(.27, -.27), (.27, 0), (-.25, 0)]}
FOOT = {0: [(-.36, -.24), (.19, -.24), (.22, -.21), (.22, -.10), (.19, -.085), (.19, -.03), (-.02, .01)], 1: [(-.36, -.24), (.22, -.24), (.22, -.03), (-.02, .01)], 2: [(.22, -.24), (.22, -.01)]}


def arc(c, r, a0, a1, n):
    """Points on a circle; angles in degrees, counter-clockwise from the east."""
    t = np.radians(np.linspace(a0, a1, n + 1)); return np.c_[c[0] + r * np.cos(t), c[1] + r * np.sin(t)]


def space(P, n):
    """n equal steps along a line."""
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; t = np.linspace(0, s[-1], n + 1); return np.c_[np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])]


class Front:
    def __init__(self, b, P, u0=0.0):
        self.b, self.P = b, np.asarray(P, float); d = np.diff(self.P, axis=0); L = np.hypot(*d.T); t = d / L[:, None]; self.n = np.c_[t[:, 1], -t[:, 0]]; self.s = u0 + np.r_[0, np.cumsum(L)]; N = len(self.P)
        c = np.clip((self.n[:-1] * self.n[1:]).sum(1), -1, 1); self.m = np.vstack([self.n[:1], (self.n[:-1] + self.n[1:]) / (1 + c)[:, None], self.n[-1:]]); self.turn = np.r_[0, np.degrees(np.arccos(c)), 0]; self.N = N

    def at(self, i, a, z):
        """Point i, a metres out from the glass, at height z (arrays broadcast)."""
        i, a, z = np.broadcast_arrays(np.asarray(i), np.asarray(a, float), np.asarray(z, float)); return np.concatenate([self.P[i] + self.m[i] * a[..., None], z[..., None]], -1)
    def x(self, s, Z): """A height at any place s."""; return np.interp(s, self.s, Z)

    def keep(self, l, *Z, every=None):
        """The points that a level of detail needs: where the line or a height bends, and not too far apart."""
        tol, far = ((.003, 99), (.05, 7.0), (.28, 18.0))[l]; far = every or far; Q = np.column_stack([self.P, *Z]) if Z else np.column_stack([self.P, np.zeros(self.N)])
        k = np.unique(np.r_[thin(Q, np.full(Q.shape[1], tol)), np.flatnonzero(self.turn > (.6, 14, 40)[l])]); out = [int(k[0])]
        for j in k[1:]:
            n = int(np.ceil((self.s[j] - self.s[out[-1]]) / far - 1e-6)); a = out[-1]
            for q in range(1, n): i = int(np.argmin(np.abs(self.s - (self.s[a] + (self.s[j] - self.s[a]) * q / n)))); out += [i] if i > out[-1] and i < j else []
            out.append(int(j))
        return np.array(out)

    # ------------------------------------------------------------ glass
    def panes(self, I, za, zb, mat, floor, room, lod, use=SKY, bays=None):
        """One pane from every kept point to the next. bays: distances along the front where one field of the truss ends and the next one begins; every field is a room for the shader."""
        a, c = I[:-1], I[1:]; ok = np.maximum(zb[a] - za[a], zb[c] - za[c]) > .05; a, c = a[ok], c[ok]
        if not len(a): return
        zb = np.maximum(zb, za + 1e-3); V = np.stack([self.at(a, 0, za[a]), self.at(c, 0, za[c]), self.at(c, 0, zb[c]), self.at(a, 0, zb[a])], 1); d = unit(self.P[c] - self.P[a]); n = np.c_[d[:, 1], -d[:, 0], np.zeros(len(a))]
        h = np.modf(np.sin((a * 7.3 + za[a] * 3.1 + self.s[a] * 1.7)[:, None] * [12.9898, 78.233]) * 43758.5453)[0] * .010; n = unit(n + np.c_[d * h[:, :1], h[:, 1:]])
        q = np.zeros(len(a), int) if bays is None else np.clip(np.searchsorted(bays, (self.s[a] + self.s[c]) / 2) - 1, 0, len(bays) - 2); mid = 0.0 if bays is None else (np.asarray(bays)[q] + np.asarray(bays)[q + 1]) / 2
        uv = np.stack([np.stack([self.s[i] - mid, z[i] - floor[i]], -1) for i, z in ((a, za), (c, za), (c, zb), (a, zb))], 1); k = np.arange(len(a))[:, None, None] * 4
        self.b.emit(V.reshape(-1, 3), (np.array([[0, 1, 2], [0, 2, 3]])[None] + k).reshape(-1, 3), np.repeat(n, 4, 0), uv.reshape(-1, 2), mat, tint=use, seed=room if bays is None else np.repeat(room + q % 32, 4), lod=(lod,), uv_done=True)

    def glaze(self, Z, kinds, floors, room, i0=0, i1=None, g=.018, use=SKY, bays=None, plain=()):
        """Glass between the heights Z[0] < Z[1] < ..., one kind per zone from below, dark lines between the zones: 'v' clear, 'u' the same room above a transom, 'b' dark in front of a floor,
        'd' in front of a pale floor beam. floors: one level per zone.
        room: number of the first room, 0 ... 31; + 64: a white partition runs along the middle, + 128: lamps close under the ceiling.
        plain: numbers of those heights where no dark line is drawn (the edge of a ceiling behind the pane, not a transom)."""
        J = np.arange(i0, self.N if i1 is None else i1 + 1); Z = [np.asarray(z, float) for z in Z]; cut = lambda I: I[(I >= J[0]) & (I <= J[-1])]; ends = lambda I: np.unique(np.r_[J[0], cut(I), J[-1]]); n = len(kinds); one = lambda k: room; gap = lambda k, l: g if 0 < k < n and l == 0 and k not in plain else 0
        for l in ALL:
            I = J if l == 0 else ends(self.keep(l, Z[0], Z[-1]))
            if l == 2:                                          # one pane per storey
                for k in (k for k in range(n) if kinds[k] == 'v'): a, c = k - (k > 0 and kinds[k - 1] in "bd"), k + 1 + (k + 1 < n and (kinds[k + 1] == 'u' or k + 2 == n)); self.panes(I, Z[a], Z[c if 'v' in kinds[k + 1:] else n], GLASS, floors[k], one(k), 2, use, bays)
                continue
            for k, kind in enumerate(kinds):
                if l and k and kind == 'b' == kinds[k - 1]: continue
                j = k + 1
                while l and j < n and kind == 'b' == kinds[j]: j += 1                      # at a distance two dark zones one above the other are one pane
                lo, hi = Z[k] + gap(k, l), Z[j] - gap(j, l)
                if kind == 'd' and SEE: self.panes(I, lo, hi, GLASS, Z[k] - 9.15, 128, l, PIPE)
                else: self.panes(I, lo, hi, *((GLASS, floors[k - (kind == 'u')], one(k), l, use, bays) if kind in "vu" else (DARK, floors[k], one(k), l, use)))
        I = ends(self.keep(0, *Z[1:-1])) if len(Z) > 2 else J
        for z in (z for k, z in enumerate(Z[1:-1], 1) if k not in plain):
            ok = [(a, c) for a, c in zip(I[:-1], I[1:]) if z[a] < Z[-1][a] - .03 or z[c] < Z[-1][c] - .03]
            for a, c in ok: self.b.quad(*[self.at(i, 0, z[i] + s * g) for i, s in ((a, -1), (c, -1), (c, 1), (a, 1))], LINE, lod=FINE)

    # ------------------------------------------------------------ metal
    def fins(self, z0, z1, idx=None, w=.045, a0=.0, a1=.16, flange=.11, lod=ALL, far=2):
        """White blades that stand out from the glass at the points."""
        I = np.arange(self.N) if idx is None else np.asarray(idx); M = unit(self.m[I]); T = np.c_[-M[:, 1], M[:, 0]]; P = self.P[I]; za, zb = z0[I], z1[I]; k = len(I)
        def strips(E, lod, J=slice(None)):                      # E: (along, out) of the corners from left to right, one quad per step
            E = np.asarray(E, float); C = P[J][:, None] + T[J][:, None] * E[None, :, :1] + M[J][:, None] * E[None, :, 1:]
            for q in range(len(E) - 1):
                A, B = C[:, q], C[:, q + 1]; V = np.stack([np.c_[A, za[J]], np.c_[B, za[J]], np.c_[B, zb[J]], np.c_[A, zb[J]]], 1); d = unit(B - A); n = np.repeat(np.c_[d[:, 1], -d[:, 0], np.zeros(len(A))], 4, 0); r = np.hypot(*(E[q + 1] - E[q])); m = len(A)
                uv = np.stack([np.c_[np.zeros(m), za[J]], np.c_[np.full(m, r), za[J]], np.c_[np.full(m, r), zb[J]], np.c_[np.zeros(m), zb[J]]], 1).reshape(-1, 2) + np.repeat(I[J][:, None] * [.37, 0], 4, 0)
                self.b.emit(V.reshape(-1, 3), (np.array([[0, 1, 2], [0, 2, 3]])[None] + np.arange(m)[:, None, None] * 4).reshape(-1, 3), n, uv, WHITE, lod=lod)
        if 0 in lod: strips([(-w / 2, a0), (-w / 2, a1), (w / 2, a1), (w / 2, a0)], (0,)); strips([(-flange / 2, .052), (flange / 2, .052)], (0,)) if flange else None
        if 1 in lod: q = max(w, .10) / 2; strips([(-q, a0), (0, a1), (q, a0)] if w < .1 else [(-q, a0), (-q, a1), (q, a1), (q, a0)], (1,))
        if 2 in lod: strips([(-.055 * far, a0 + .06), (.055 * far, a0 + .06)], (2,), slice(0, None, far))      # every second (third) one, but as white as all together

    def edge(self, profile, z, *, mat=WHITE, tint=None, i0=0, i1=None, ends=(True, True), lod=ALL, dz=None, every=None):
        """A moulding along the front. profile: {level: [(out, height)]}; dz(profile, i): further change of the points; every: {level: longest piece}."""
        i1 = self.N - 1 if i1 is None else i1; z = np.asarray(z, float)
        for l in lod:
            K = self.keep(l, z, every=(every or {}).get(l)); K = np.unique(np.r_[i0, K[(K > i0) & (K < i1)], i1]); r = np.array(profile[l] if isinstance(profile, dict) else profile, float); A, H = np.broadcast_to(r[:, 0], (len(K), len(r))).copy(), np.broadcast_to(r[:, 1], (len(K), len(r))).copy()
            if dz is not None: A, H = dz(A, H, K)
            G = self.at(K[:, None], A, z[K][:, None] + H); sharp = [i for i, k in enumerate(K) if self.turn[k] > 2 and 0 < i < len(K) - 1]
            self.b.grid(G, mat, sharp_u=sharp, sharp_v=range(1, len(r) - 1), tint=tint, lod=(l,))
            if l < 2 and ends[0]: self.b.poly(G[0], mat, tint=tint, lod=(l,))
            if l < 2 and ends[1]: self.b.poly(G[-1][::-1], mat, tint=tint, lod=(l,))

    # ------------------------------------------------------------ what one sees behind the glass
    def _flat(self, I, poly, a, mat, lod, nrm=None, tint=None, across=None):
        """A flat piece given in (s, height), laid in front of the glass; it bends with the front. across: for a tube of the shader, -1 ... 1 from its lower to its upper edge."""
        for i, j in zip(I[:-1], I[1:]):
            q = poly.intersection(_box(self.s[i], -99, self.s[j], 99))
            for g in getattr(q, "geoms", [q]):
                if g.is_empty or g.geom_type != "Polygon" or g.area < 1e-4: continue
                r = np.array(g.exterior.coords)[:-1]; r = r if g.exterior.is_ccw else r[::-1]; f = (r[:, 0] - self.s[i]) / (self.s[j] - self.s[i]); d = unit(self.P[j] - self.P[i]); n = np.array([d[1], -d[0]]); aa = a(r) if callable(a) else np.full(len(r), a)
                V = np.c_[self.P[i] + (self.P[j] - self.P[i]) * f[:, None] + n * aa[:, None], r[:, 1]]; N = np.tile([*n, 0.0], (len(r), 1))
                if nrm is not None: k = nrm(r); N = N * np.cos(k[:, :1]) + (np.r_[d, 0][None] * k[:, 1:2] + np.array([0, 0, 1.0])[None] * k[:, 2:3]) * np.sin(k[:, :1])
                m = len(r); T = [(0, q, q + 1) for q in range(1, m - 1)]; self.b.emit(V, T, N, r, mat, tint=tint, lod=(lod,)) if across is None else self.b.emit(V, T, N, np.c_[r[:, 0], 10 + across(r)], GLASS, tint=PIPE, seed=0, lod=(lod,), uv_done=True)

    def tube(self, s0, z0, s1, z1, w=.30, mat=TUBE, a=.020, lod=MID, tint=None, top=99.0):
        """A round tube between two places (s, height): a flat strip that the shader paints, or else two halves with bent normals, so that it looks round. top: height of the ceiling that hides the rest."""
        p, q = np.array([s0, z0], float), np.array([s1, z1], float); u = unit(q - p); v = np.array([-u[1], u[0]]); c = lambda r: ((r - p) @ v) / (w / 2)
        for l in lod:
            I = self.keep(l); up = a if l == 0 else .07; cut = lambda *r: Polygon(r) if top > 90 else Polygon(r).intersection(_box(-1e4, -99, 1e4, top))
            if SEE and mat == TUBE: self._flat(I, cut(p - v * w / 2, q - v * w / 2, q + v * w / 2, p + v * w / 2), up, mat, l, across=lambda r: np.clip(c(r), -1, 1) * (1 if v[1] >= 0 else -1)); continue
            for k0, k1 in (((-1, 0), (0, 1)) if l == 0 else ((-1, 1),)): self._flat(I, cut(p + v * k0 * w / 2, q + v * k0 * w / 2, q + v * k1 * w / 2, p + v * k1 * w / 2), lambda r: up + .025 * (1 - np.abs(c(r))), mat, l, (lambda r: np.c_[c(r) * 1.0, np.full(len(r), v[0]), np.full(len(r), v[1])]) if l == 0 else None, tint)

    def bands(self, S, Z, h, mat, a=.008, lod=FINE, tint=None):
        """Flat strips h high whose lower edge follows the heights Z, over the stretches S [(s0, s1)]."""
        for l in lod:
            I = self.keep(l, Z)
            for s0, s1 in S: k = np.unique(np.r_[s0, self.s[I][(self.s[I] > s0) & (self.s[I] < s1)], s1]); z = self.x(k, Z); self._flat(I, Polygon([*zip(k, z), *zip(k[::-1], z[::-1] + h)]), a if l == 0 else .06, mat, l, tint=tint, across=(lambda r: np.clip((r[:, 1] - self.x(r[:, 0], Z)) / h * 2 - 1, -1, 1)) if SEE and mat in (TUBE, "aluminium") else None)

    def lamps(self, S, Z, h=.06):
        """Long lamps under a ceiling; the shader draws them by itself."""
        if not SEE: self.bands(S, Z, h, LIGHT, a=.006)

    def zigzag(self, S, lo, hi, w=.30, first="lo", **kw):
        """Tubes from chord to chord through the places S; lo, hi: heights of the chords over the whole front."""
        up = first != "lo"
        for a, c in zip(S[:-1], S[1:]): self.tube(a, self.x(a, hi if up else lo), c, self.x(c, lo if up else hi), w, **kw); up = not up


def lid(b, ring, z, mat, down=False, lod=ALL, tint=None, tol=(0, .08, .4)):
    """A roof or a ceiling over a plan polygon (counter-clockwise), one height per corner. Returns its height as a function of a place (first level of detail)."""
    def mesh(l):
        R = np.c_[np.asarray(ring, float), np.asarray(z, float)]
        if tol[l]: k = Polygon(R[:, :2]).simplify(tol[l]); r = np.array(k.exterior.coords)[:-1]; R = np.array([R[np.argmin(((R[:, :2] - p) ** 2).sum(1))] for p in r])
        a = (R[:, 0] * np.roll(R[:, 1], -1) - np.roll(R[:, 0], -1) * R[:, 1]).sum(); R = R if a > 0 else R[::-1]; return R, earcut2([R[:, :2]])
    for l in lod: R, I = mesh(l); b.tris(R, I[:, ::-1] if down else I, mat, crease=30, tint=tint, lod=(l,), uv=R[:, :2] * [1, -1 if down else 1])
    R, I = mesh(lod[0] if lod else 0); T = R[I]
    def height(p):
        a, u, v = T[:, 0, :2], T[:, 1, :2] - T[:, 0, :2], T[:, 2, :2] - T[:, 0, :2]; d = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]; d = np.where(np.abs(d) < 1e-9, 1e-9, d); q = np.asarray(p, float) - a; s, t = (q[:, 0] * v[:, 1] - q[:, 1] * v[:, 0]) / d, (u[:, 0] * q[:, 1] - u[:, 1] * q[:, 0]) / d; m = np.minimum(np.minimum(s, t), 1 - s - t); k = int(np.argmax(m))
        return float(T[k, 0, 2] + s[k] * (T[k, 1, 2] - T[k, 0, 2]) + t[k] * (T[k, 2, 2] - T[k, 0, 2]))
    height.mesh = mesh; return height


def soffit(b, ring, z, mat, cell=2.2, lod=ALL, tint=None):
    """A ceiling like lid(..., down=True), but at LOD0 in small pieces of a regular net and everywhere with one normal: long thin triangles between uneven heights would show as light and dark lines."""
    ring = np.asarray(ring, float); h = lid(b, ring, z, mat, down=True, lod=()); down = np.array([0, 0, -1.0]); V, I, m = [], [], 0; whole = Polygon(ring); x0, y0, x1, y1 = whole.bounds
    if 0 in lod:
        for x in np.arange(np.floor(x0 / cell), np.ceil(x1 / cell)) * cell:
            for y in np.arange(np.floor(y0 / cell), np.ceil(y1 / cell)) * cell:
                q = whole.intersection(_box(x, y, x + cell, y + cell))
                for g in getattr(q, "geoms", [q]):
                    if g.geom_type != "Polygon" or g.area < 1e-4: continue
                    r = np.array(g.exterior.coords)[:-1]; r = r if g.exterior.is_ccw else r[::-1]; V.append(np.c_[r, [h(p) for p in r]]); I.append(earcut2([r])[:, ::-1] + m); m += len(r)
        V, I = np.vstack(V), np.vstack(I); b.emit(V, I, np.tile(down, (len(V), 1)), V[:, :2] * [1, -1], mat, tint=tint, lod=(0,))
    for l in (l for l in lod if l): R, I = h.mesh(l); b.emit(R, I[:, ::-1], np.tile(down, (len(R), 1)), R[:, :2] * [1, -1], mat, tint=tint, lod=(l,))


def deck(b, P, Q, mat, down=False, lods=None, tint=None):
    """A roof or a ceiling between two lines of equally many points (x, y, z): P on the right-hand side of Q when one walks along them."""
    P, Q = np.asarray(P, float), np.asarray(Q, float); n = len(P)
    for l in ALL: k = np.arange(n) if l == 0 else np.unique(np.r_[0, thin(np.c_[P, Q], np.full(6, (.02, .15)[l - 1])), n - 1]); b.grid(np.stack([P[k], Q[k]], 1), mat, flip=down, tint=tint, lod=(l,))


def column(b, foot, head, r=.29, n=(16, 8, 3), sink=.6, up=.06, mat=WHITE, ground=None, low=None):
    """A round steel column, also a leaning one: foot (x, y), head (x, y, z). It goes into the ground and into the ceiling. low: height to which foot refers (the axis is
    drawn on from there to the ground or, with ground=, to the top of a plinth)."""
    f = np.asarray(foot, float); h = np.asarray(head, float); g0 = float(np.min(b.ground(f[0] + np.array([-.35, 0, .35, 0]), f[1] + np.array([0, -.35, 0, .35])))) if ground is None else ground; f = f if low is None else h[:2] + (f - h[:2]) * (h[2] - g0) / (h[2] - low); g = g0; f3 = np.array([f[0], f[1], g]); d = unit(h - f3); a, c = f3 - d * sink, h + d * up
    b.pipe([a, c], r, mat, n=n, lod=ALL, caps=False); t = np.radians(np.arange(6) * 60); ring = np.c_[np.cos(t), np.sin(t)] * r; k = np.arange(6); j = (k + 1) % 6
    for lo, hi, put in ((f3 - d * .4, f3 + d * 2.9 / max(d[2], .5), b.collide), (a, c, b.shadow)):
        P = np.vstack([np.c_[ring + lo[:2], np.full(6, lo[2])], np.c_[ring + hi[:2], np.full(6, hi[2])]]); put(P, np.vstack([np.c_[k, j, j + 6], np.c_[k, j + 6, k + 6], [[6, 6 + i, 7 + i] for i in range(1, 5)], [[0, i + 1, i] for i in range(1, 5)]]))
    return g


def plinth(b, c, az, size, top, ends=.15, flat=.62, mat="concrete_smooth", deep=1.0):
    """Concrete block under a pair of columns: middle c, long side toward az (degrees clockwise from north), size (length, width); its top falls by `ends` metres toward both ends."""
    L, w = size[0] / 2, size[1] / 2; lo = float(np.min(b.ground(c[0] + np.array([-1, 0, 1, 0, 0]) * L * .8, c[1] + np.array([0, -1, 0, 1, 0]) * L * .8))) - deep
    with b.at(c[0], c[1], 0, rot=90 - az) as p:
        r = [(-L, lo), (L, lo), (L, top - ends), (L * flat, top), (-L * flat, top), (-L, top - ends)]; p.solid(prism_y(r, -w, w), mat, crease=8, lod=MID); p.collide(*prism_y([(-L, lo + deep * .6), (L, lo + deep * .6), (L, top), (-L, top)], -w, w))


def fillet(A, B, C, r, n):
    """The corner B of the line A-B-C rounded with radius r: n + 1 points."""
    A, B, C = (np.asarray(p, float) for p in (A, B, C)); a, c = unit(A - B), unit(C - B); h = np.arccos(np.clip(a @ c, -1, 1)) / 2; M = B + unit(a + c) * r / np.sin(h); t = r / np.tan(h); p, q = B + a * t - M, B + c * t - M; w = np.linspace(0, np.arctan2(p[0] * q[1] - p[1] * q[0], p @ q), n + 1)
    return M + np.c_[p[0] * np.cos(w) - p[1] * np.sin(w), p[0] * np.sin(w) + p[1] * np.cos(w)]


def mass(b, R, z0, z1, tol=.35):
    """Body for the shadow over a plan polygon, one lower and one upper height per corner."""
    R = np.asarray(R, float); k = np.array(Polygon(R).simplify(tol).exterior.coords)[:-1]; j = np.array([int(np.argmin(((R - p) ** 2).sum(1))) for p in k]); a = np.roll(R[j], -1, 0); j = j if (R[j][:, 0] * a[:, 1] - a[:, 0] * R[j][:, 1]).sum() > 0 else j[::-1]
    r, n = R[j], len(j); i = np.arange(n); q = (i + 1) % n; T = earcut2([r]); b.shadow(np.vstack([np.c_[r, np.broadcast_to(z0, len(R))[j]], np.c_[r, np.broadcast_to(z1, len(R))[j]]]), np.vstack([np.c_[i, q, q + n], np.c_[i, q + n, i + n], T + n, T[:, ::-1]]))
