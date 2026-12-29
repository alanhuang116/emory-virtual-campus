"""Parts of centre_randall_rollins.py: the arc of its hall, and what one sees through the tall glass of the hall by day and at night.

The hall is two storeys high. In it stands an oval drum (a room for lectures and dinners) of timber panels over a mural, with a glass front and a timber portal towards the lounge at the
south-east corner; ten tubes of light hang over the lounge, a stair of glass climbs along the west side of the drum to a gallery. Outline of the drum and the stair: ground-floor plan of the
architects; heights, lamps, columns and colours: a photograph through the glass at dusk whose camera was solved, one from inside the lounge, one from the west lobby
(docs/buildings/centre-randall-rollins.md)."""
from _rsph_parts import *
from kit import bake
from kit.mesh import MAT
from scipy.interpolate import CubicSpline, LinearNDInterpolator
import json, os
import shapely

C, R = (36.1, 43.1), 61.9                                                  # hall: centre of the arc, face of its piers
hp = lambda a, r=R: (float(C[0] + r * np.sin(np.radians(a))), float(C[1] - r * np.cos(np.radians(a))))
BAYS, HALF, A0, A1, PR = (-12.2, -5.32, 1.50, 8.33, 15.13), 2.83, -15.98, 19.05, .20   # middles of its bays, half their width, its two corners (degrees), how far the bays stand proud
Z0, ZI, RI, ZG, ZE_ = 15.66, 23.65, 60.95, 24.10, 23.60                    # floor, ceiling, inner face of the piers, top of the slot between ceiling and glass, lower edge of the ceiling's border
XI = 54.6                                                                  # inner face of the south-east wall
WOOD, WTINT = "wood_ceiling_red", 165
OVAL = [(29.14, -.34), (28.17, -3.31), (27.67, -5.94), (27.72, -8.27), (28.78, -11.11), (30.76, -13.14), (32.30, -14.26), (33.94, -15.00), (35.75, -15.13), (37.45, -14.86), (39.24, -14.25), (41.31, -12.61),
        (43.01, -10.67), (44.12, -8.67), (44.89, -6.57), (45.44, -4.41), (45.85, -1.29), (45.92, 1.47), (45.33, 3.48), (44.13, 4.97), (42.40, 6.24), (39.76, 7.58), (37.10, 7.99), (34.98, 7.84), (31.6, 5.2)]
PENDANTS = [(52.38, -8.05, 20.58, 21.87), (51.68, -9.12, 21.17, 22.47), (53.11, -8.78, 19.33, 21.92), (51.69, -10.10, 19.95, 22.51), (52.61, -10.28, 20.57, 21.28),
            (49.94, -14.23, 20.56, 21.27), (50.84, -14.47, 19.83, 22.38), (50.02, -15.09, 19.29, 21.88), (52.00, -15.16, 21.12, 22.44), (51.01, -15.78, 20.55, 21.25)]
FLOOR = [hp(a, 61.62) for a in np.linspace(A0 + .6, 17.96, 19)] + [(XI + .3, -14.6), (XI + .3, -3.4), (49.4, 9), (22.35, 9), (22.35, -2.61), (22.14, -6.72), (19.76, -8.60), (6.0, -7.0), (6.0, -12.1), (19.6, -13.7)]


class Airy(Building):
    """Light bake of a house one looks into: panes let the light through, and points indoors (plan polygon `indoors`, below the ceiling) look farther for what covers them than the 5 m of the kit."""
    indoors, low, dim, upper = None, 40, {}, 28.0

    # dim: {glass: share}: above the height `upper` this kind of glass mirrors less than the kit's (the mirror image is scaled with the ambient light of the pane). The shader hangs a blind before
    # everything that is more than 2.32 m above the floor of a room; these windows reach 3.75 m, so their rooms are drawn higher than they are (squash).
    squash = .62
    plans = ".cache/work/centre/randall-rollins_terrain.json"

    def ground(self, x, y):
        """The ground as the terrain file of this house asks for it: the lidar of 2018 shows the place before the house was built."""
        g = np.array(super().ground(x, y), float)
        if not hasattr(self, "_own"):
            f = os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 3, self.plans); D = json.load(open(f, encoding="utf8"))["set"] if os.path.exists(f) else []; self._own = [LinearNDInterpolator(np.array(d["points"])[:, :2], np.array(d["points"])[:, 2]) for d in D]
        p = self.campus(np.c_[np.atleast_1d(x), np.atleast_1d(y)])
        for q in self._own: h = (q(p) - self.datum).reshape(g.shape); g = np.where(np.isnan(h), g, h)
        return g if g.ndim else float(g)

    def _stretch(self):
        for g in self.geo:
            for j, (P, T, E) in enumerate(zip(g.P, g.T, g.E)):
                i = np.isin(E[:, 0], [MAT[m] for m in self.dim]) & (E[:, 1] < 200) & (P[:, 2] > self.upper)
                if i.any(): g.T[j] = T.copy(); g.T[j][i, 1] *= self.squash

    def save(self, *a, **k):
        self._stretch()
        plain, rays, area, low = bake.ambient, bake.Rays, self.indoors, self.low; inside_ = lambda P: shapely.contains_xy(area, P[:, 0], P[:, 1]) & (P[:, 2] < 24.05) & (P[:, 2] > Z0 - .05)

        class Far(rays):
            def ao(self, P, N, rays=64, radius=bake.AO_RADIUS):
                out = super().ao(P, N, rays, radius); i = inside_(P)
                if i.any(): out[i] = super().ao(P[i], N[i], rays, 45.0)
                return out

        def ambient(P, N, E, I, ground=None, **kw):
            clear = E[I[:, 0], 0] == MAT["glass_clear"]; bake.Rays = Far
            try: out = plain(P, N, E, I[~clear], ground, **kw)
            finally: bake.Rays = rays
            i = inside_(P); out[i] = np.maximum(out[i], low); out[np.unique(I[clear])] = 255
            for m, k in self.dim.items(): i = (E[:, 0] == MAT[m]) & (P[:, 2] > self.upper); out[i] = (out[i] * k).astype(out.dtype)
            return out
        bake.ambient = ambient
        try: return super().save(*a, **k)
        finally: bake.ambient = plain


# ---------------------------------------------------------------------------------------------------------------------- surfaces
def plaster(b, P, k=1.0, lod=FINE):
    """White wall or ceiling indoors: the shader paints a frosted pane like the white tubes in a footbridge (use 250), so it takes the daylight and the patches of sun by day and shines in the light
    of the lamps at night. P: corners, counter-clockwise seen from the room; k: share of the lamp light that falls on it (.2 to 1)."""
    P = np.array(P, float); r = float(np.clip((k * .74 - .15) / .6, .02, .985)); a = (1 - r * r) ** .5; b.poly(P, "glass_frosted", uv=np.c_[(P[:, 0] + P[:, 1]) * .01, 10 + a + (P[:, 2] - Z0) * .002], tint=250, seed=40, lod=lod)


def up(P, Q, z0, z1): """Upright rectangle from P to Q in plan, seen from the right of that way."""; return [(*P, z0), (*Q, z0), (*Q, z1), (*P, z1)]
def flat(ring, z, down=False): r = ccw(ring); return [(x, y, z) for x, y in (r[::-1] if down else r)]


class Drum:
    """The oval room: c(s, d) is the point s metres along its outline (from the head of the stair by the west and the south to the lounge), d metres outside of it."""
    def __init__(self, pts):
        q = np.array(pts + pts[:1], float); self.S = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; self.f = CubicSpline(self.S, q, bc_type="periodic"); self.t = np.linspace(0, self.S[-1], 4000); self.q = self.f(self.t)
    def c(self, s, d=0.0): p, t = self.f(s), self.f(s, 1); t = t / np.hypot(*t.T)[..., None] if np.ndim(s) else t / np.hypot(*t); n = np.stack([t[..., 1], -t[..., 0]], -1); return p + n * np.asarray(d)[..., None] if np.ndim(d) else p + n * d
    def at(self, x, y): """Length along the outline of its point nearest to (x, y)."""; return float(self.t[np.argmin(np.hypot(*(self.q - [x, y]).T))])
    def sheet(self, s0, s1, z0, z1, d, n): """Grid of points: heights may depend on s."""; s = np.linspace(s0, s1, n + 1); p = self.c(s, d); v = lambda z: z(s) if callable(z) else np.full(len(s), float(z)); return np.stack([np.c_[p, v(z)] for z in (z0, z1)], 1)


D = Drum(OVAL)
SG, SP0, SP1, SM, SE_ = D.at(39.2, -14.27), D.at(43.0, -10.7), D.at(44.2, -8.6), D.at(44.62, -7.4), D.at(45.72, -2.95)     # where the glass front, the portal, the red mural begin and end
_x = lambda *P: (np.array([D.at(x, y) for x, y, z in P]), np.array([z for x, y, z in P]))
_low = _x((29.14, -.34, 20.9), (28.17, -3.31, 20.45), (27.67, -5.94, 20.0), (27.72, -8.27, 19.55), (28.78, -11.11, 19.05), (30.76, -13.14, 18.6), (32.25, -14.24, 18.36), (33.77, -14.94, 18.18), (35.31, -15.13, 18.39), (37.07, -14.94, 18.61), (39.24, -14.25, 18.85))
_top = _x((29.14, -.34, 22.99), (33.84, -14.97, 22.99), (39.24, -14.25, 22.68))
low, top = lambda s: np.interp(s, *_low), lambda s: np.interp(s, *_top)    # lower and upper edge of the timber


def ripple(seed, k):
    """Smooth waves in every direction, about -2 to 2; k: how many a metre."""
    g = np.random.default_rng(seed); a, w, p = g.uniform(0, np.pi, 7), k * g.uniform(.55, 1.7, 7), g.uniform(0, 6.283, 7); return lambda s, z: sum(np.sin((np.cos(q) * s + 1.25 * np.sin(q) * z) * u + v) / u ** .5 for q, u, v in zip(a, w, p)) * k ** .5 * .55


def veil(b, s0, s1, lo, hi, f, mat, tint, *, seed=None, d=.012, n=20, m=8, over=None, under=None):
    """A field of colour on the drum: where f(s, z) lies over (and under) a value, its border cut through the triangles of a grid."""
    S, V = np.meshgrid(np.linspace(s0, s1, n + 1), np.linspace(0, 1, m + 1), indexing="ij"); W = lo(S) + (hi(S) - lo(S)) * V; H = f(S, W); P, I = [], []
    def cut(q, c, s):
        o = []
        for i in range(len(q)):
            a, e = q[i - 1], q[i]; u, v = s * (a[2] - c), s * (e[2] - c)
            if (u >= 0) != (v >= 0): k = u / (u - v); o.append(tuple(a[j] + (e[j] - a[j]) * k for j in range(3)))
            if v >= 0: o.append(e)
        return o
    for i in range(n):
        for j in range(m):
            c = [(S[x, y], W[x, y], H[x, y]) for x, y in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            for q in ((c[:3], [c[0], *c[2:]]) if (i + j) % 2 else ([c[0], c[1], c[3]], c[1:])):
                if over is not None: q = cut(q, over, 1)
                if under is not None and len(q) > 2: q = cut(q, under, -1)
                if len(q) > 2: k = len(P); P += [(v[0], v[1]) for v in q]; I += [(k, k + e, k + e + 1) for e in range(1, len(q) - 1)]
    if not I: return
    P = np.array(P); q = D.c(P[:, 0], d); t = D.f(P[:, 0], 1); t = t / np.hypot(*t.T)[:, None]; b.emit(np.c_[q, P[:, 1]], np.array(I), np.c_[t[:, 1], -t[:, 0], np.zeros(len(P))], P, mat, tint=tint, seed=seed, lod=FINE)


def reveals(b):
    """Piers and jambs between the bays, sills, slot under the head of the glass."""
    seen = [(A0 + .4, BAYS[0] - HALF)] + [(p + HALF, q - HALF) for p, q in zip(BAYS, BAYS[1:])]
    for a0, a1 in seen:                                                    # inner faces look towards the drum; the jambs of the bays run from the glass to them
        plaster(b, up(hp(a1, RI), hp(a0, RI), Z0, ZI), .85)
    for i, c in enumerate(BAYS):
        z = 21.6 if i == 0 else Z0
        for l in (FINE, (1,)): plaster(b, up(hp(c - HALF, RI), hp(c - HALF, 61.74), z, ZG), .95, l); plaster(b, up(hp(c + HALF, 61.74), hp(c + HALF, RI), z, ZG), .95, l)
        for z in (18.55, 21.25) if i else ():                              # thin open joints
            for s, q in ((-1, (RI, 61.74)), (1, (61.74, RI))): p0, p1 = hp(c + s * (HALF - .008), q[0]), hp(c + s * (HALF - .008), q[1]); b.quad((*p0, z), (*p1, z), (*p1, z + .02), (*p0, z + .02), "paint_charcoal", lod=FINE)
        A = np.linspace(c - HALF, c + HALF, 4)
        if i:                                                              # granite under the glass with a light cap, cut out behind the doors
            cut = [] if i < 3 else [(c - HALF + .50, c - HALF + 1.45), (c + HALF - 1.45, c + HALF - .50)]; e = [c - HALF, *[v for q in cut for v in q], c + HALF]
            for a, d in zip(e[0::2], e[1::2]): b.quad(*up(hp(d, 61.52), hp(a, 61.52), Z0, 16.39), "granite", lod=FINE); b.quad(*[(*q, 16.42) for q in (hp(a, 61.75), hp(d, 61.75), hp(d, 61.48), hp(a, 61.48))], "cast_stone", tint=190, lod=FINE); b.quad(*up(hp(d, 61.48), hp(a, 61.48), 16.37, 16.42), "cast_stone", tint=190, lod=FINE)
    # slot between the glass and the border of the ceiling
    A = np.linspace(A0 + .4, 17.96, 16); slot = [hp(a, 60.86) for a in A]
    for l, st in ((FINE, 1), ((1,), 3)):
        q, w = slot[::st], [hp(a, 61.76) for a in A[::st]]
        for i in range(len(q) - 1): plaster(b, up(q[i], q[i + 1], ZE_, ZG), .32, l); b.quad((*q[i], ZG), (*q[i + 1], ZG), (*w[i + 1], ZG), (*w[i], ZG), "metal_taupe", lod=l)
    # south-east window
    for l in (FINE, (1,)): plaster(b, up((XI, -6.2), (XI + .42, -6.2), Z0, ZG), .9, l); plaster(b, up((XI + .42, -12.3), (XI, -12.3), Z0, ZG), .95, l)
    b.quad(*up((XI + .12, -6.2), (XI + .12, -12.3), Z0, 16.39), "granite", lod=FINE); b.quad(*[(*q, 16.42) for q in ((XI + .08, -12.3), (XI + .42, -12.3), (XI + .42, -6.2), (XI + .08, -6.2))], "cast_stone", tint=190, lod=FINE)
    b.quad((XI - .1, -6.2, ZG), (XI - .1, -12.3, ZG), (XI + .5, -12.3, ZG), (XI + .5, -6.2, ZG), "metal_taupe", lod=MID); plaster(b, up((XI - .1, -12.3), (XI - .1, -6.2), ZE_, ZG), .32, MID)


def walls(b):
    """Floor, ceiling, white walls of the lounge and of the lobby."""
    N0, N1, NE = (45.75, -3.02), (46.0, -3.06), (XI, -3.9); y = lambda x: -3.06 - (x - 46.0) * .84 / 8.6; T = 19.25
    for l, step in ((FINE, 1), ((1,), 3)):
        plaster(b, flat(FLOOR, Z0), .55, l); plaster(b, flat([hp(a, 60.88) for a in np.linspace(A0 + .4, 17.96, 16)[::step]] + [(XI, -14.8), (XI, -3.4), (49.4, 9), (18.0, 9), (6.0, -7.0), (6.0, -12.1), (19.4, -13.6)], ZI, True), .97, l)
        plaster(b, up((XI, -3.7), (XI, -6.2), Z0, ZI), .92, l); plaster(b, up((XI, -12.3), (XI, -14.75), Z0, ZI), .95, l); plaster(b, up((XI, -14.75), hp(17.96, RI), Z0, ZI), .95, l)
        plaster(b, up(N0, NE, T, ZI), 1, l); plaster(b, up((48.6, y(48.6)), NE, Z0, T), 1, l)
    # timber portal of the corridor and timber niche with a panel of light
    def frame(x0, x1, w, depth, lod=FINE):
        p, q = np.array([x0, y(x0)]), np.array([x1, y(x1)])
        with b.at(*p, 0, rot=float(np.degrees(np.arctan2(*(q - p)[::-1]))), tint=WTINT) as g:
            L = float(np.hypot(*(q - p)))
            for a, c, z, h in ((0, w, Z0, T), (L - w, L, Z0, T), (w, L - w, T - w, T)): g.box(a, c, -depth, .02, z, h, WOOD, skip="BD", lod=lod, bevel=0)
            yield g, L
    for g, L in frame(46.0, 48.6, .48, .16): g.quad((.48, .3, Z0), (L - .48, .3, Z0), (L - .48, .3, T - .48), (.48, .3, T - .48), WOOD, tint=110, lod=FINE); [plaster(b, [(a, .28, Z0 + .28), (c, .28, Z0 + .28), (c, .28, Z0 + 2.2), (a, .28, Z0 + 2.2)], .6) for a, c in ((.62, .5 * L - .14), (.5 * L + .14, L - .62))]
    for g, L in frame(49.4, 53.0, .46, .25): plaster(b, [(.46, -.02, Z0 + .95), (L - .46, -.02, Z0 + .95), (L - .46, -.02, T - .46), (.46, -.02, T - .46)], 1); g.quad((.46, -.03, Z0), (L - .46, -.03, Z0), (L - .46, -.03, Z0 + .95), (.46, -.03, Z0 + .95), WOOD, lod=FINE)
    b.quad(*up((49.4, y(49.4) - .2), (53.0, y(53.0) - .2), Z0, T), WOOD, tint=WTINT, lod=(1,)); b.quad(*up((46.0, -3.2), (48.6, y(48.6) - .15), Z0, T), WOOD, tint=WTINT - 40, lod=(1,)); plaster(b, up((49.86, y(49.86) - .24), (52.54, y(52.54) - .24), Z0 + .95, T - .46), 1, (1,))
    # lobby in the west: a block of rooms with a cut corner that carries a screen in a timber frame, a gallery before it, the way to the link
    E = [(22.35, 3.0), (22.35, -2.61), (22.14, -6.72), (19.76, -8.60), (6.0, -7.0)]
    for l in (FINE, (1,)):
        for p, q in zip(E, E[1:]): plaster(b, up(q, p, Z0, ZI), .8, l)
        plaster(b, up((22.35, 3.0), (31.5, 3.0), Z0, ZI), .8, l); plaster(b, up((6.0, -12.1), (6.0, -7.0), Z0, ZI), .7, l)
    G = [(26.81, -.38), (24.6, -3.2), (22.4, -6.6), (20.3, -10.0), (19.5, -13.5)]                                                            # edge of the gallery
    for l in (FINE, (1,)):
        plaster(b, flat([*G, (6.0, -12.1), (6.0, -7.0), (19.76, -8.60), (22.14, -6.72), (22.35, -2.61), (22.35, 3.0), (27.5, 3.0)], 20.28, True), .8, l); [plaster(b, up(q, p, 20.28, 20.78), .85, l) for p, q in zip(G, G[1:])]
    b.poly(flat([*G, (6.0, -12.1), (6.0, -7.0), (19.76, -8.60), (22.14, -6.72), (22.35, -2.61), (22.35, 3.0), (27.5, 3.0)], 20.72), "concrete_lit", tint=150, lod=FINE)
    for p, q in zip(G, G[1:]): b.poly(up(q, p, 20.80, 21.78), "glass_clear", tint=112, lod=FINE)
    b.pipe([(*p, 21.80) for p in G], .025, "metal_pewter", n=(6, 0, 0), caps=False, lod=FINE)
    p, q = np.array(E[2]), np.array(E[3]); t = unit(q - p); m, n = (p + q) / 2, np.array([t[1], -t[0]]); w = lambda d, u0, u1, z0, z1: up(m + t * u0 + n * d, m + t * u1 + n * d, z0, z1); b.quad(*w(.14, -1.42, 1.42, Z0, 19.4), WOOD, tint=WTINT, lod=MID); b.quad(*w(.16, -1.15, 1.15, 16.5, 19.0), "paint_hospital", tint=150, lod=FINE)
    b.quad(*up((23.6, 2.9), (26.6, 2.9), Z0, 18.6), WOOD, tint=WTINT, lod=MID); plaster(b, up((24.1, 2.86), (26.1, 2.86), Z0 + .1, 18.2), .6)
    # vestibule behind the portal
    V = [(20.7, -17.0), (20.38, -13.54), (24.3, -14.4), (24.75, -17.7)]
    for l in (FINE, (1,)): plaster(b, up(V[0], V[1], Z0, 20.25), .85, l); plaster(b, up(V[2], V[3], Z0, 20.25), .85, l); plaster(b, flat(V, 20.25, True), .95, l)
    plaster(b, up(V[1], V[0], Z0, 20.25), .7); plaster(b, up(V[3], V[2], Z0, 20.25), .7); b.poly(flat(V, 20.30), "concrete_lit", tint=120, lod=FINE)
    b.poly([(*q, Z0 + .002) for q in ccw(V)], "paver_buff", tint=40, lod=FINE); P0, P1 = np.array(V[1]), np.array(V[2]); X = [0, .28, .46, .50, .54, .72, 1]
    for a in (0, .24, .5, .76, 1): c = P0 + (P1 - P0) * a; b.box(c[0] - .05, c[0] + .05, c[1] - .05, c[1] + .05, Z0, 20.2, "metal_taupe_light", skip="TD", tint=60, lod=FINE, bevel=0)
    with b.at(tint=60): [b.bar([(*P0, z), (*P1, z)], .06, .08, "metal_taupe_light", lod=FINE) for z in (17.95, 18.35)]
    plaster(b, up((26.3, -15.6), (24.9, -14.2), Z0, ZI), .8); plaster(b, up(hp(BAYS[1] - HALF, RI), (26.3, -15.6), Z0, ZI), .8)


def room(b):
    """The drum: timber over a mural in the west and south, a front of glass with its portal in the south-east, timber over a red mural towards the lounge."""
    n = 26; s = np.linspace(0, SG, n + 1)
    # --- timber panels: three rows, open joints, a lip below
    rows = [lambda t: np.maximum(low(t), top(t) - 1.48 * (3 - k)) for k in range(4)]
    G = np.stack([np.c_[D.c(s, .16), np.maximum(low(s), top(s) - v)] for v in (9, 0)], 1); L = np.c_[s]; uv = np.dstack([G[..., 2], np.repeat(s[:, None], 2, 1)]); b.grid(G, WOOD, uv=uv, tint=WTINT, lod=FINE)
    for v in (1.42, 2.84, 4.26):
        for i in range(n):
            z = top(s[i:i + 2]) - v
            if (z > low(s[i:i + 2]) + .1).all(): p, q = D.c(s[i], .168), D.c(s[i + 1], .168); b.quad((*p, z[0]), (*q, z[1]), (*q, z[1] + .022), (*p, z[0] + .022), "paint_black", lod=FINE)
    for t in np.arange(1.15, SG - .3, 1.32): p, q = D.c(t - .011, .168), D.c(t + .011, .168); z0, z1 = float(low(t)), float(top(t)); b.quad((*p, z0), (*q, z0), (*q, z1), (*p, z1), "paint_black", lod=FINE)
    lip = np.stack([np.c_[D.c(s, d), low(s)] for d in (-.02, .16)], 1); b.grid(lip, WOOD, tint=60, lod=FINE)
    cap = np.stack([np.c_[D.c(s, d), top(s)] for d in (.16, -.14)], 1); b.grid(cap, WOOD, tint=60, lod=FINE)
    # --- white band under the ceiling with small windows
    for i in range(0, n): plaster(b, [(*D.c(s[i], -.12), top(s[i]) - .02), (*D.c(s[i + 1], -.12), top(s[i + 1]) - .02), (*D.c(s[i + 1], -.12), ZI), (*D.c(s[i], -.12), ZI)], .9)
    with b.at(use="lobby", room=33, floor=20.72) as g:
        for x0, x1 in ((32.6, 33.2), (34.29, 34.99), (36.02, 36.70), (37.67, 38.40)):
            t0, t1 = (D.at(x, -14.9) for x in (x0, x1)); p, q, e, f = D.c(t0, -.10), D.c(t1, -.10), D.c(t0 - .05, -.105), D.c(t1 + .05, -.105); g.quad(*up(e, f, 22.86, ZI), "metal_taupe", lod=FINE); g.quad(*up(p, q, 22.92, 23.60), "glass_window", lod=FINE)
    # --- mural: a satellite picture of a coast; here only fields of its colours: blue water with a pale cloud of plankton in the west, brown land, a green bloom in dark water towards the plaza
    b.grid(D.sheet(0, SG, Z0, lambda t: low(t) + .03, .0, n), "paint_navy", tint=150, lod=FINE); sx = lambda x, y=-15: D.at(x, y); s0, s1 = sx(31.0, -13.4), SG; t0 = sx(33.6); z0_, top_ = (lambda t: 0 * t + Z0), (lambda t: low(t) - .005); far = lambda t, a, w: np.clip((t - a) / w, 0, 1)
    f = ripple(3, 1.5); g = lambda s, z: f(s, z) + .9 - 1.5 * np.abs(z - 18.3 - .16 * (s - 5)) - 1.2 * np.abs(s - 5.4) / 4.2; [veil(b, .3, 11.5, z0_, top_, g, m, tn, d=d, n=26, m=11, over=c) for m, tn, d, c in (("paint_teal", 200, .008, -.35), ("spandrel_teal", 170, .014, .15), ("spandrel_teal", 240, .020, .75))]
    f1 = ripple(5, 4.5); veil(b, 7.5, s0 + 2.2, z0_, top_, lambda s, z: f1(s, z) + 1.1 - 1.3 * np.abs(s - s0 + 1.6) / 2.6 - .5 * np.abs(z - 16.7), "metal_taupe", 150, d=.024, n=20, m=9, over=.45); veil(b, 7.5, s0 + 2.0, z0_, top_, lambda s, z: f1(s + 3.1, z) + .9 - 1.3 * np.abs(s - s0 + 1.8) / 2.6, "paint_umber", 230, d=.030, n=20, m=9, over=.75)
    veil(b, s0 - .6, s1 + .3, z0_, top_, lambda s, z: far(s, s0 - .6, 1.6) + .35 * f(s, z) - .3, "paint_teal", 60, d=.012, n=22, m=6, over=.2); f2 = ripple(8, 1.9)
    for m, tn, sd, d, c in (("paint_green", 240, None, .018, .10), ("leaf_bright", 40, 14, .024, .60), ("leaf_bright", 60, 34, .030, 1.15), ("leaf_bright", 90, 56, .036, 1.85)): veil(b, t0 - .8, s1 + .3, z0_, top_, lambda s, z: 1.6 * far(s, t0 - .8, 2.4) + .55 * f2(s, z) + .52 * (z - 16.9), m, tn, seed=None if sd is None else int(TONES[sd]), d=d, n=24, m=8, over=c)
    s = np.linspace(D.at(27.7, -6.5), s1, 19)                                                                                                       # light under the edge of the timber
    for z0, z1, v in ((.10, .02, 1.0), (.24, .10, .42)): [plaster(b, [(*D.c(p, .08), low(p) - z0), (*D.c(q, .08), low(q) - z0), (*D.c(q, .08), low(q) - z1), (*D.c(p, .08), low(p) - z1)], v) for p, q in zip(s, s[1:])]
    # --- front of glass: tall lights below and above a white band, thin uprights
    M = [SG + .02, *(D.at(*q) for q in ((40.0, -13.72), (40.67, -13.12), (41.34, -12.58), (41.90, -11.94), (42.45, -11.31))), SP0]; M2 = [SP1, SM]
    for a, low_ in ((M, True), (M2, True), ([SP0, (SP0 + SP1) / 2, SP1], False)):
        for i, (t0, t1) in enumerate(zip(a, a[1:])):
            p, q = D.c(t0), D.c(t1)
            if low_: plaster(b, up(D.c(t0, .03), D.c(t1, .03), 19.95, 20.62), .95)
            for z0, z1, fl, r in ((15.76, 19.95, Z0, 57), (20.62, 21.72, 20.72, 58), (21.78, ZI, 20.72, 58))[0 if low_ else 1:]:
                with b.at(use="classroom", room=r, floor=fl) as g: g.quad(*up(p, q, z0, z1), "glass_window", lod=FINE)
        for t in a if low_ else a[1:2]: c = D.c(t, .02); rot = float(np.degrees(np.arctan2(*D.f(t, 1)[::-1]))); _bar(b, c, rot, Z0 if low_ else 20.70)
        for z in (15.72, 17.85, 19.93, 20.64, 21.75)[0 if low_ else 4:]:
            for t0, t1 in zip(a, a[1:]): b.quad(*up(D.c(t0, .06), D.c(t1, .06), z - .03, z + .03), "metal_taupe_light", tint=40, lod=FINE)
    # --- portal: deep frame of timber, an open leaf, a small dark sign
    p, q = D.c(SP0, .0), D.c(SP1, .0); rot = float(np.degrees(np.arctan2(*(q - p)[::-1]))); W = float(np.hypot(*(q - p)))
    with b.at(*p, 0, rot=rot, tint=WTINT) as g:
        for a, c, z, h in ((-.05, .36, Z0, 20.7), (W - .36, W + .05, Z0, 20.7), (.36, W - .36, 20.0, 20.7)): g.box(a, c, -.42, .25, z, h, WOOD, skip="D" if z < 17 else "LR", lod=FINE, bevel=0)
        with b.at(use="classroom", room=57, floor=Z0): g.quad((.36, .2, 18.1), (W - .36, .2, 18.1), (W - .36, .2, 20.0), (.36, .2, 20.0), "glass_window", lod=FINE); g.quad((.36, .2, Z0), (.36 + .5 * (W - .72), .2, Z0), (.36 + .5 * (W - .72), .2, 18.05), (.36, .2, 18.05), "glass_window", lod=FINE)
        plaster(g, [(.2, 1.6, Z0), (W + .9, 1.6, Z0), (W + .9, 1.6, 20.0), (.2, 1.6, 20.0)], .7); g.box(.36, W - .36, .1, .2, 18.02, 18.12, WOOD, skip="BLR", lod=FINE, bevel=0); g.box(W - .42, W - .36, -.95, .2, Z0, 18.02, WOOD, skip="D", tint=120, lod=FINE, bevel=0); g.box(W + .02, W + .50, -.47, -.43, 18.75, 19.0, "paint_charcoal", skip="", lod=FINE, bevel=0)
    # --- timber over the red mural, up to the ceiling
    t = np.linspace(SM, SE_, 7); f = lambda v: np.interp(v, (SM, SE_), (20.19, 20.62)); a = np.stack([np.c_[D.c(t, .14), f(t)], np.c_[D.c(t, .14), np.full(7, ZI)]], 1); b.grid(a, WOOD, uv=np.dstack([a[..., 2], np.repeat(t[:, None], 2, 1)]), tint=WTINT, lod=FINE); b.grid(np.stack([np.c_[D.c(t, d), f(t)] for d in (-.02, .14)], 1), WOOD, tint=60, lod=FINE)
    for v in (21.9,): [b.quad(*up(D.c(t[i], .148), D.c(t[i + 1], .148), v, v + .022), "paint_black", lod=FINE) for i in range(6)]
    for v in (t[2], t[4]): b.quad(*up(D.c(v - .011, .148), D.c(v + .011, .148), 20.5, ZI), "paint_black", lod=FINE)
    b.quad(*up(D.c(SM - .02, .0), D.c(SM, .14), 20.19, ZI), WOOD, tint=WTINT, lod=FINE); g_ = D.sheet(SM, SE_, Z0, lambda v: f(v) + .02, 0, 6); b.grid(g_, "stucco_ochre", tint=200, lod=FINE)
    fr = ripple(11, 2.2); fv = ripple(17, 2.9); z0_, top_ = (lambda v: 0 * v + Z0), (lambda v: f(v) + .02)                                             # red desert with dry rivers
    veil(b, SM, SE_, z0_, top_, fr, "wood_ceiling_red", 225, d=.008, n=12, m=12, over=.15); veil(b, SM, SE_, z0_, top_, lambda s, z: fr(s, z) + .5 * fv(s, z), "copper_brown", 90, d=.014, n=12, m=12, over=1.0); veil(b, SM, SE_, z0_, top_, fv, "paint_umber", 230, d=.020, n=14, m=16, over=-.13, under=.13)
    # corridor behind the lounge: side of the drum
    plaster(b, up(D.c(SE_), D.c(D.at(45.92, 1.47)), Z0, ZI), .7)


def _bar(b, c, rot, z0):
    with b.at(*c, 0, rot=rot, tint=40) as g: g.box(-.035, .035, -.10, .02, z0, ZI, "metal_taupe_light", skip="BTD", lod=FINE, bevel=0)


def lamps(b):
    """Tubes of light over the lounge, small square lamps and dark air slots in the ceiling, columns of grey steel."""
    for x, y, z0, z1 in PENDANTS:
        with b.at(x, y, 0) as g: g.revolve(Profile(.095, z0).to(.095, z1), "lamp_glow", n=(8, 0, 0), caps=True, lod=FINE); g.box(-.008, .008, -.008, .008, z1, ZI, "paint_grey", skip="TD", lod=FINE, bevel=0); g.box(-.09, .09, -.09, .09, z0, z1, "lamp_glow", skip="T", lod=(1,), bevel=0); g.box(-.05, .05, -.05, .05, ZI - .03, ZI, "metal_pewter", skip="T", lod=FINE, bevel=0)
    spots = [(x, y) for x in (49.2, 51.05, 53.0) for y in (-6.9, -9.15, -11.5, -13.8)] + [(43.9, -16.24), (43.8, -15.07), (45.07, -15.04), (44.69, -13.53), (43.35, -13.5), (44.36, -12.15), (45.5, -9.26), (45.77, -16.24), (47.3, -9.2), (47.2, -6.4)]
    spots += [hp(a, r) for a, r in ((-9.5, 58.6), (-7.0, 59.4), (-5.2, 58.4), (-3.4, 59.7), (-1.5, 58.9), (.4, 59.9), (2.3, 59.1), (4.2, 60.0), (6.0, 59.3))] + [(24.2, -11.5), (25.6, -13.6), (23.0, -13.0), (25.0, -9.2), (24.6, -6.5)]
    for x, y in spots: b.quad((x - .07, y - .07, ZI - .006), (x - .07, y + .07, ZI - .006), (x + .07, y + .07, ZI - .006), (x + .07, y - .07, ZI - .006), "lamp_glow", lod=FINE)
    for x, y in [(x, y) for x in (21.0, 23.2) for y in (-9.0, -4.5, -.5)] + [(15.0, -10.3), (11.0, -10.0), (18.0, -11.0)]: b.quad(*[(x + u, y + v, 20.27) for u, v in ((-.07, -.07), (-.07, .07), (.07, .07), (.07, -.07))], "lamp_glow", lod=FINE)
    for y, X in ((-15.0, ((40.94, 43.52), (44.5, 46.6))), (-13.5, ((41.6, 43.6), (44.0, 46.6))), (-12.14, ((42.8, 44.4), (45.0, 46.5))), (-10.4, ((44.65, 46.43),)), (-9.0, ((44.7, 46.4),)), (-7.4, ((50.2, 52.0),)), (-12.6, ((49.0, 50.9),))):
        for x0, x1 in X: [b.quad((x0, y + v, ZI - .005), (x0, y + v + .05, ZI - .005), (x1, y + v + .05, ZI - .005), (x1, y + v, ZI - .005), "paint_black", lod=FINE) for v in (-.08, .03)]
    for x, y in ((46.35, -5.64), (48.42, -13.15), (19.57, -12.62), (25.15, .6)): round_post(b, x, y, Z0, ZI, .30, "metal_pewter", n=(14, 6, 0), collide=False, tint=40, joints=(18.35, 21.6))


def furniture(b):
    """Sofa, armchairs and tables of the lounge."""
    def seat(x, y, rot, mat, w, d, back, *, wing=0.0, tint=128, legs="wood_soffit"):
        with b.at(x, y, Z0, rot=rot, tint=tint) as g:                      # back at +y, one sits down towards -y
            g.box(-w / 2, w / 2, -d / 2, d / 2, .24, .46, mat, skip="", lod=MID, bevel=0); g.poly([(-w / 2, d / 2 - .10, .46), (w / 2, d / 2 - .10, .46), (w / 2 - .05, d / 2 + .06, back), (-w / 2 + .05, d / 2 + .06, back)], mat, lod=FINE); g.poly([(w / 2, d / 2 + .02, .24), (-w / 2, d / 2 + .02, .24), (-w / 2 + .05, d / 2 + .10, back), (w / 2 - .05, d / 2 + .10, back)], mat, lod=MID)
            for s in (-1, 1):
                x0, x1 = sorted((s * w / 2, s * (w / 2 + .10))); g.box(x0, x1, -d / 2 + .05, d / 2 + .02, .24, .62 if not wing else .60, mat, skip="", lod=FINE, bevel=0)
                if wing: V = [(s * w / 2, d / 2 + .08, .5), (s * w / 2, d / 2 - .36, .75), (s * (w / 2 - .03), d / 2 - .22, back), (s * (w / 2 - .05), d / 2 + .08, back)]; g.poly(V, mat, lod=FINE); g.poly(V[::-1], mat, lod=FINE)
                for v in (-d / 2 + .08, d / 2 - .08): g.box(s * (w / 2 - .06) - .02, s * (w / 2 - .06) + .02, v - .02, v + .02, 0, .24, legs, skip="TD", lod=FINE, bevel=0)
    seat(51.2, -4.62, 0, WOOD, 2.0, .80, .80, tint=235); seat(53.3, -6.2, 300, "cloth_red", .66, .66, 1.12, wing=1); seat(53.7, -7.6, 275, "cloth_red", .66, .66, 1.12, wing=1); seat(53.9, -9.5, 268, "cloth_white", .70, .66, 1.02); seat(53.7, -11.4, 250, "cloth_white", .70, .66, 1.02)
    with b.at(52.75, -5.2, Z0) as g: g.box(-.38, .38, -.30, .30, .40, .44, "wood_soffit", skip="", lod=FINE, bevel=0); [g.box(u - .02, u + .02, v - .02, v + .02, 0, .40, "wood_soffit", skip="TD", lod=FINE, bevel=0) for u in (-.33, .33) for v in (-.25, .25)]
    with b.at(52.85, -10.4, Z0) as g: g.revolve(Profile(.50, .40).to(.50, .44).to(0, .44), "paint_white", n=(12, 0, 0), caps=False, lod=FINE); [g.box(u - .015, u + .015, v - .015, v + .015, 0, .40, "paint_black", skip="TD", lod=FINE, bevel=0) for u in (-.3, .3) for v in (-.3, .3)]


def stair(b):
    """Stair of glass and white steel along the west side of the drum, a bench of granite beside it."""
    I, O = np.array([(28.40, -10.95), (27.72, -6.35), (27.60, -4.95), (27.76, -.55)]), np.array([(26.50, -10.65), (25.95, -6.15), (25.95, -4.85), (26.81, -.38)]); Zs = (Z0, 18.19, 18.19, 20.72)
    for a, e, z0, z1 in ((0, 1, Z0, 18.19), (2, 3, 18.19, 20.72)):
        n = 15; t = np.linspace(0, 1, n + 1); p, q = [I[a] + (I[e] - I[a]) * v for v in t], [O[a] + (O[e] - O[a]) * v for v in t]; h = (z1 - z0) / n
        for i in range(n): z = z0 + i * h; plaster(b, up(q[i], p[i], z, z + h), .75); b.quad(*[(*v, z + h) for v in (q[i], p[i], p[i + 1], q[i + 1])], "concrete_lit", tint=200, lod=FINE)
        plaster(b, [(*q[0], z0 - .25), (*q[0], z0 + .1), (*q[-1], z1 + .1), (*q[-1], z1 - .25)], .8); plaster(b, [(*q[0], z0 - .25), (*q[-1], z1 - .25), (*p[-1], z1 - .25), (*p[0], z0 - .25)][::-1], .5)
        for s in (I, O): V = [(*s[a], z0 + .1), (*s[e], z1 + .1), (*s[e], z1 + 1.05), (*s[a], z0 + 1.05)]; b.poly(V, "glass_clear", tint=112, lod=FINE); b.pipe([(*s[a], z0 + 1.0), (*s[e], z1 + 1.0)], .025, WOOD, n=(6, 0, 0), caps=False, lod=FINE)
        plaster(b, [(*q[0], z0), (*p[0], z0), (*p[-1], z1), (*q[-1], z1)], .8, (1,))
    V = [O[1], I[1], I[2], O[2]]; b.quad(*[(*v, 18.19) for v in V], "concrete_lit", tint=200, lod=FINE); plaster(b, up(V[3], V[0], 17.94, 18.29), .8); b.poly(up(V[3], V[0], 18.29, 19.24), "glass_clear", tint=112, lod=FINE); plaster(b, [(*v, 17.94) for v in V[::-1]], .5)
    r = [(25.6, -11.6), (26.35, -11.6), (26.2, -8.5), (25.85, -5.0), (26.6, -1.0), (25.7, -1.0), (25.0, -3.5), (24.85, -6.5), (25.1, -9.5)]; b.poly(flat(r, Z0 + .46), "granite", tint=100, lod=FINE); q = ccw(r); [b.quad(*up(p, c, Z0, Z0 + .46), "granite", lod=FINE) for p, c in zip(q, q[1:] + q[:1])]


def coarse(b):
    """The drum in the middle stage: a few flat fields."""
    l = (1,); s = np.linspace(0, SG, 9); P = D.c(s, .1)
    for i in range(8): p, q = P[i], P[i + 1]; z0, z1, t0, t1 = low(s[i]), low(s[i + 1]), top(s[i]), top(s[i + 1]); b.quad((*p, z0), (*q, z1), (*q, t1), (*p, t0), WOOD, tint=WTINT, lod=l); plaster(b, [(*p, t0), (*q, t1), (*q, ZI), (*p, ZI)], .9, l); b.quad((*p, Z0), (*q, Z0), (*q, z1), (*p, z0), "leaf_bright" if q[0] > 34.5 else "paint_navy" if q[0] < 31 else "paint_teal", tint=170, seed=int(TONES[150]), lod=l)
    M = np.linspace(SG, SP0, 4)
    for t0, t1 in [*zip(M, M[1:]), (SP1, SM)]:
        plaster(b, up(D.c(t0, .03), D.c(t1, .03), 19.95, 20.62), .95, l)
        for z0, z1, fl, r in ((Z0, 19.95, Z0, 57), (20.62, ZI, 20.72, 58)):
            with b.at(use="classroom", room=r, floor=fl) as g: g.quad(*up(D.c(t0), D.c(t1), z0, z1), "glass_window", lod=l)
        b.quad(*up(D.c(t0 - .05, .05), D.c(t0 + .05, .05), Z0, ZI), "metal_taupe_light", tint=40, lod=l)
    p, q = D.c(SP0, .3), D.c(SP1, .3); b.quad(*up(p, q, Z0, 20.7), WOOD, tint=WTINT - 30, lod=l); m = (SM + SE_) / 2
    for t0, t1 in ((SM, m), (m, SE_)): b.quad(*up(D.c(t0, .1), D.c(t1, .1), Z0, 20.4), "stucco_ochre", tint=160, lod=l); b.quad(*up(D.c(t0, .1), D.c(t1, .1), 20.4, ZI), WOOD, tint=WTINT, lod=l)


def shade(b, ring, z0, z1, thin=.0):
    """What the hall keeps from the sun: its roof, the piers between the bays, the thick bars of the glass."""
    b.shadow(*prism_mesh(ring, 24.12, z1)); g = [(A0, BAYS[0] - HALF)] + [(p + HALF, q - HALF) for p, q in zip(BAYS, BAYS[1:])] + [(BAYS[-1] + HALF, A1)]
    for a, c in g: b.shadow(*prism_mesh(ccw([hp(a, 61.85), hp(c, 61.85), hp(c, 61.0), hp(a, 61.0)]), z0, 24.2))
    V, T = [], []
    def sheet(p, q, a, c): k = len(V); V.extend([(*p, a), (*q, a), (*q, c), (*p, c)]); T.extend([(k, k + 1, k + 2), (k, k + 2, k + 3)])
    for i, c in enumerate(BAYS):
        sheet(hp(c - .13, 61.8), hp(c + .13, 61.8), z0, 24.2); sheet(hp(c - HALF, 61.8), hp(c + HALF, 61.8), z0, 21.5 if i == 0 else 16.42)
        if i: sheet(hp(c - HALF, 61.8), hp(c + HALF, 61.8), 20.72, 20.92)
    sheet((55.1, -6.2), (55.1, -12.3), z0, 16.42); sheet((55.1, -9.13), (55.1, -9.37), z0, 24.2); b.shadow(np.array(V), np.array(T))
    b.shadow(*prism_mesh(ccw([(55.12, -3.0), (55.12, -6.2), (54.7, -6.2), (54.7, -3.0)]), z0, 24.2)); b.shadow(*prism_mesh(ccw([(55.12, -12.3), (56.2, -13.85), hp(A1 - .1, 61.8), (54.7, -14.9), (54.7, -12.3)]), z0, 24.2))


def inside(b):
    b.indoors = Polygon(FLOOR + []).buffer(.35); reveals(b); walls(b); room(b); lamps(b); furniture(b); stair(b); coarse(b)
    down = lambda x, y, z=ZI - .12: b.mark("light", x, y, z, d=(0, 0, -1), light="spot")                                                      # lamps that light timber, mural and floor at night
    for q in ((51.0, -8.0), (51.0, -13.2), (46.6, -11.5), hp(3.8, 58.9), hp(-1.8, 59.3), hp(-6.2, 58.8), (24.6, -9.0)): down(*q)
    for c in BAYS[1:]: b.mark("light", *hp(c, 63.4), 18.6, light="walk")                                                                         # glow on the paving before the glass: clear panes give no light of their own
    b.note("Inside of the hall as far as one sees it through the glass: outline of the drum and stair after the ground-floor plan of the architects, heights, lamps and colours after three photographs; the mural is a play of its colours, not a copy. The way to the link and the gallery are simplified.")
