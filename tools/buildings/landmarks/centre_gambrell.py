"""Gambrell Hall (1972) and the Hugh F. MacMillan Law Library (1995), School of Law. Emory no. 2030, OSM way/51300212.

Frame: x runs to the right (east) along the south front, x = 0 is the axis of its entrance, y goes north through the hall, the sunken court and the library, z = world height.
Sources: roofs, parapets, court and ramp from the 2018 lidar (0.05 to 0.1 m); south front from law/012 and 009, solved together (0.5 px, 3 cm); parapets, slate and north-west stair from w_hero
(0.5 px); west side and ramp from 001 (mirrored back, 1.5 px, 0.1 m); library front and link from 002 (0.8 px, 5 to 10 cm) and w_plaza (1.6 px, 0.1 m); entrance of the link from w_link, east entrance
from w_directions (proportions only); north side of the library from w_north and the lidar (0.3 m)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union
from kit import *

WC, PC, SL, BZ, GL, GD, PW, BR, SV, RM = "stucco_smooth", "stucco_smooth", "slate_slab", "bronze_dark", "glass_window", "glass_dark", "paint_white", "paver_brick_maroon", "shadow_void", "roof_membrane"
JT, JG = "metal_taupe_light", "paint_grey"                                 # caulk in the joints of the white panels, fine grooves in stucco
G, X0, Y0, Y1, SB = 1.30, 34.80, 2.82, 58.21, .85                         # window grid; faces of the box; how far its ribbon of glass lies back
TOP, HEAD, SILL, LOW = 26.35, 23.37, 21.17, 18.75                         # box: parapet, head and sill of the ribbon, lower edge
PIERS = (-28.6, -13.0, -7.8, 7.8, 13.0, 28.6)                             # piers of the south and north side; the round columns stand under them
CX, CY0, CY1, CS = 30.05, 10.40, 50.20, 10.50                             # glass of the terrace storey; south glass of the court storey
YN, YB, YG = 51.90, 50.80, 49.10                                          # north court: middle of its round columns, front of the beam, glass
FL, TF, PT = 6.35, 13.46, 14.53                                           # floor of the courts, of the terrace, upper edge of its parapets
BD, SLOT = .79, 1.16                                                      # height of the parapet band; from its upper edge down to the slate
XC, XE, YS, YNE, YNW, XW, XR = 21.90, 39.33, -.42, 61.44, 61.44, -44.48, -41.90   # end of the south court; outer faces of the terrace: east, south, north-east, north-west, west; west wall beside the ramp
STAIR = ((4.70, 7.38), (5.53, 7.38), (12.79, 11.03), (14.54, 11.03), (21.66, PT))  # upper edge of the parapets of the two south stairs

BAND = Profile(-.15, -BD).to(.15, -BD).to(.15, -.025).to(.13, 0).to(-.13, 0).to(-.15, -.025).to(-.15, -BD)
KERB = Profile(.156, -SLOT).to(.156, -SLOT + .06).to(.07, -SLOT + .125).to(-.07, -SLOT + .125).to(-.156, -SLOT + .06).to(-.156, -SLOT)
SOLID = Profile(.156, -SLOT).to(.156, 0).to(-.156, 0).to(-.156, -SLOT)
BAR1, BAR2 = Profile(-.15, -BD).to(.15, -BD).to(.15, 0).to(-.15, 0).to(-.15, -BD), Profile(.156, -SLOT).to(.156, -SLOT + .125).to(-.156, -SLOT + .125).to(-.156, -SLOT)


# ------------------------------------------------------------------------------------------------ small helpers
def cw(q): return [tuple(v) for v in q][::-1]


def flat(b, poly, z, mat, up=True, **kw):
    """Level polygon (shapely, holes included) at height z, seen from above or from below."""
    for g in getattr(poly, "geoms", [poly]):
        if g.area < 1e-3: continue
        ring = lambda r, ccw: [(x, y, z) for x, y in (list(r.coords)[:-1] if r.is_ccw == ccw else list(r.coords)[:-1][::-1])]
        b.poly(ring(g.exterior, up), mat, holes=[ring(h, not up) for h in g.interiors], **kw)


class Front(Curtain):
    """Glazed metal front. us: mullions (centres, from its left edge); vs: transoms (centre, or (centre, width), from its foot). ends: '|' a post of its own at that end, '+' the post on the joint
    with the next front, '-' nothing (the neighbour draws it). solid: {row from below: material}; doors: {column: leaf} in the lowest row, one door point for neighbouring leaves."""
    def __init__(self, w, h, us=(), vs=(), *, m=.06, t=None, out=.07, ends="||", foot=None, top=None, solid=None, doors=None, mat=BZ, glass=GL, **kw):
        t = t or m; v = [(float(q), t) if np.isscalar(q) else q for q in vs]; s = solid or {}
        super().__init__(w, h, cols=[u / w for u in us] or 1, rows=[q / h for q, _ in v] or 1, cap=(m, out), hcap=(t, out * .9), mat=mat, glass=glass, spandrel=tuple(s), spandrel_mat=next(iter(s.values()), GD), doors=doors, **{"depth": out + .01, **kw})
        self.ends, self.bars, self.us, self.rim, self.solid = ends, v, [0, *us, w], (t if foot is None else foot, t if top is None else top), s
    def fill(self, p, mat):
        a, H, d = self.w / 2, self.h, self.depth; m, o = self.cap; X = [u - a for u in self.us]; Z = [0, *(q for q, _ in self.bars), H]; n = len(X) - 1
        for j in range(len(Z) - 1):
            g = self.solid.get(j, self.glass); D = self.doors if j == 0 else {}; i = 0
            while i < n:
                if i in D: self.doors[i].fine(p, X[i] + (m / 2 if i else m), X[i + 1] - (m / 2 if i < n - 1 else m), 0, Z[1] - (self.bars[0][1] / 2 if self.bars else self.rim[1]), d, self); i += 1; continue
                k = i
                while k + 1 < n and k + 1 not in D: k += 1
                p.panes(X[i:k + 2], Z[j:j + 2], d, g, lod=FINE, under=False); i = k + 1
        if self.doors:
            k = sorted(self.doors); p.mark("door", (X[k[0]] + X[k[-1] + 1]) / 2, 0, 0, w=round(X[k[-1] + 1] - X[k[0]], 2), h=round(Z[1], 2), glass=True, reader=True, button=len(k) > 1)
        post = lambda x0, x1: p.box(x0, x1, d - o, d, 0, H, self.mat, skip="BTD", lod=FINE)
        for x in X[1:-1]: post(x - m / 2, x + m / 2)
        for s, e, c in ((-1, self.ends[0], -a), (1, self.ends[1], a)):
            if e == "|": post(*sorted((c, c - s * m)))
            elif e == "+": post(c - m / 2, c + m / 2)
        lo, hi = self.rim; free = [x for i, x in enumerate(X[:-1]) if i not in self.doors]
        for z, w in [*self.bars, *([(lo / 2, lo)] if lo and not self.doors else []), (H - hi / 2, hi)]: p.box(-a, a, d - o * .9, d, z - w / 2, z + w / 2, self.mat, skip="BLR", lod=FINE)
        if self.doors and lo:
            for i in range(n):
                if i not in self.doors: p.box(X[i], X[i + 1], d - o * .9, d, 0, lo, self.mat, skip="BLR", lod=FINE)
        self.middle(p, X, Z)
    def _rim(self, p, o, d, rv, lods, *a):
        if tuple(lods) != (1,): super()._rim(p, o, d, rv, lods, *a)                                # middle stage: glass flush with the wall, bars painted on it
    def middle(self, p, X, Z):
        a, H, m = self.w / 2, self.h, self.cap[0]; lo, hi = self.rim; g = [self.solid.get(j, self.glass) for j in range(len(Z) - 1)]; e = {"|": m, "+": m / 2, "-": 0}; l, r = e[self.ends[0]], e[self.ends[1]]
        q = lambda x0, x1, z0, z1, mat, y=0.0: p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), mat, lod=(1,))
        W = [(lo / 2, lo), *self.bars, (H - hi / 2, hi)]; V = [(W[j][0] + W[j][1] / 2, W[j + 1][0] - W[j + 1][1] / 2) for j in range(len(g))]; n = len(X) - 1; mg = 1 + sum(p_ != q_ for p_, q_ in zip(g, g[1:]))
        dark = self.mat == BZ
        if not dark and 1 + n * len(g) <= mg + n - 1 + (l > 0) + (r > 0) + len(W):                 # light frames: a sheet in their colour with the panes on it, where that is cheaper
            q(-a, a, 0, H, self.mat)
            for j, (z0, z1) in enumerate(V):
                for i in range(n): q(X[i] + (m / 2 if i else l), X[i + 1] - (m / 2 if i < n - 1 else r), z0, z1, g[j], -.045)
            return
        j = 0
        while j < len(g):
            k = j
            while k + 1 < len(g) and g[k + 1] == g[j]: k += 1
            q(-a, a, Z[j], Z[k + 1], g[j]); j = k + 1
        if not dark:
            for x in X[1:-1]: q(x - m / 2, x + m / 2, 0, H, self.mat, -.045)
            if l: q(-a, -a + l, 0, H, self.mat, -.045)
            if r: q(a - r, a, 0, H, self.mat, -.045)
        for z, w in W:
            if w > (.15 if dark else .01): q(-a, a, z - w / 2, z + w / 2, self.mat, -.055)


USES = ("hall", "hall", "office", "hall", "library", "hall", "classroom", "hall")


def grid(u0, u1, step=G, at=0.0, free=.30):
    """Multiples of the step between u0 and u1 (counted from `at`), none closer to an end than `free`."""
    return [float(v) for v in np.arange(np.ceil((u0 + free - at) / step), np.floor((u1 - free - at) / step + 1e-6) + 1) * step + at]


def glaze(f, u0, u1, v, h, ms, vs=(), *, group=5, uses=USES, k0=0, ends="||", **kw):
    """Glazed fronts side by side on wall f from u0 to u1, foot at v: mullions at ms; another room behind every `group` lights."""
    cuts = [u0, *list(ms)[group - 1::group], u1]
    if len(cuts) > 2 and cuts[-1] - cuts[-2] < 1.5: cuts.pop(-2)
    for i, (a, c) in enumerate(zip(cuts, cuts[1:])): f.put(Front(c - a, h, [m - a for m in ms if a + .01 < m < c - .01], vs, ends=(ends[0] if i == 0 else "-") + (ends[1] if i == len(cuts) - 2 else "+"), use=uses[(k0 + i) % len(uses)], **kw), (a + c) / 2, v)


def under(path, d):
    """Line at the distance d below the upper edge of a parapet, square to it, in the unrolled wall: (distance along the plan, height)."""
    P = np.asarray(path, float); Q = np.c_[np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))], P[:, 2]]; D = np.diff(Q, axis=0); D /= np.linalg.norm(D, axis=1)[:, None]; n = np.c_[D[:, 1], -D[:, 0]]
    a, c = np.r_[n[:1], n], np.r_[n, n[-1:]]; return Q + d * (a + c) / (1 + (a * c).sum(1))[:, None]


def crown(f, line, axis, at=0.0, s=1):
    """Upper edge of wall f after a line of (distance, height); the distance counts from the plan coordinate `at` along x (axis 0) or y (axis 1), in the direction s."""
    q = np.asarray(line, float); c = at + s * q[:, 0]; a, e = f.point(0)[axis], f.point(f.L)[axis]; k = np.argsort(c); c, z = c[k], q[k, 1]; g = lambda v: float(np.interp(v, c, z)); lo, hi = sorted((a, e))
    f.gable(*sorted((abs(v - a), g(v)) for v in [a, *[v for v in c if lo + .01 < v < hi - .01], e]))


def skirt(b, path, z, deep, mat="walk_concrete", **kw):
    """Vertical faces under the edge of a slab, down into the ground; the slab lies to the left of the path."""
    for a, c in zip(path, path[1:]): b.quad((*a, z - deep), (*c, z - deep), (*c, z), (*a, z), mat, **kw)


def line(p, a, c, w, mat=JG, n=None, **kw):
    """Thin dark joint from a to c (3-D points) w wide, on a plane that faces n."""
    a, c, n = (np.asarray(v, float) for v in (a, c, n)); s = np.cross(n, c - a); s = s / np.linalg.norm(s) * w / 2; p.quad(a - s, c - s, c + s, a + s, mat, lod=FINE, **kw)


# ------------------------------------------------------------------------------------------------ slotted parapet
def parapet(b, path, us=None, *, step=2.1, first=.18, last=None, w=.40, mat=PC, over=(0, 0)):
    """Kerb, blocks and band along the centre line `path` = (x, y, height of the upper edge). us: centres of the blocks along the plan; else about every `step` metres.
    over: how far the band runs on freely at its two ends, without kerb."""
    P = np.asarray(path, float); d = np.hypot(*np.diff(P[:, :2], axis=0).T); U = np.r_[0, np.cumsum(d)]; free = dict(tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, 0, .05), curve=0)
    K = P.copy(); e0, e1 = (P[1] - P[0]) / d[0], (P[-1] - P[-2]) / d[-1]; K[0] += e0 * over[0]; K[-1] -= e1 * over[1]
    for q, prof, l in ((P, BAND, FINE), (K, KERB, FINE), (P, BAR1, (1,)), (K, BAR2, (1,)), (K, SOLID, FAR)): b.sweep(q, prof, mat, lod=l, bevel=0, **free)
    if us is None: last = first if last is None else last; n = max(1, int(round((U[-1] - first - last) / step))); us = np.linspace(first, U[-1] - last, n + 1)
    low = [np.asarray(under(P, v)) for v in (BD, SLOT)]                                                # lower edge of the band and of the slot
    for u in us:
        k = int(np.clip(np.searchsorted(U, u, side="right") - 1, 0, len(d) - 1)); e = (P[k + 1] - P[k]) / d[k]; c = P[k] + e * (u - U[k]); s = e[2]; q = np.hypot(1, s)
        with b.at(c[0], c[1], c[2], rot=np.degrees(np.arctan2(e[1], e[0]))) as p:
            a, y, f = w / 2, .148, .014; zt, zb = lambda x: s * x - BD * q + .01, lambda x: s * x - SLOT * q - .004; bends = [float(v) - u for L in low for v in L[1:-1, 0] if abs(v - u) < a]
            if bends: zt, zb = lambda x: float(np.interp(u + x, *low[0].T)) - c[2] + .01, lambda x: float(np.interp(u + x, *low[1].T)) - c[2] - .004      # a block under a bend follows both slopes, else it stays open at the top
            for g, l in ((f, FINE), (0, (1,))):
                ring = [(-a, -y + g), (-a + g, -y), (a - g, -y), (a, -y + g), (a, y - g), (a - g, y), (-a + g, y), (-a, y - g)] if g else [(-a, -y), (a, -y), (a, y), (-a, y)]
                for i in range(0, len(ring), 1 if g else 2):
                    (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % len(ring)]; X = [x0, *sorted((v for v in bends if min(x0, x1) + .004 < v < max(x0, x1) - .004), reverse=x1 < x0), x1]; Y = [y0 + (y1 - y0) * (v - x0) / (x1 - x0) if len(X) > 2 else 0 for v in X]; Y[0], Y[-1] = y0, y1
                    for j in range(len(X) - 1): p.quad((X[j], Y[j], zb(X[j])), (X[j + 1], Y[j + 1], zb(X[j + 1])), (X[j + 1], Y[j + 1], zt(X[j + 1])), (X[j], Y[j], zt(X[j])), mat, lod=l)
            if .3 < u < U[-1] - .3:                                                                # joint of the band: a dark line between two light arrises
                j, o = .007, .1535
                for h, m, dy in ((.017, PC, 0), (j, JG, .008)):
                    t = 150 if m == PC else None; F = lambda x, z: s * x + z
                    p.quad((-h, -o - dy, F(-h, -BD * q)), (h, -o - dy, F(h, -BD * q)), (h, -o - dy, F(h, -.02 * q)), (-h, -o - dy, F(-h, -.02 * q)), m, lod=FINE, tint=t); p.quad((h, o + dy, F(h, -BD * q)), (-h, o + dy, F(-h, -BD * q)), (-h, o + dy, F(-h, -.02 * q)), (h, o + dy, F(h, -.02 * q)), m, lod=FINE, tint=t)
                    p.quad((-h, -.13, F(-h, .0035 + dy)), (h, -.13, F(h, .0035 + dy)), (h, .13, F(h, .0035 + dy)), (-h, .13, F(-h, .0035 + dy)), m, lod=FINE, tint=t)
    for k in range(len(d)):
        a, c = P[k], P[k + 1]; n = np.array([a[1] - c[1], c[0] - a[0], 0]) / d[k] * .15; z = np.array([0, 0, 1.0])
        b.collide_quad(a - n - z * 1.3, c - n - z * 1.3, c - n, a - n); b.collide_quad(c + n - z * 1.3, a + n - z * 1.3, a + n, c + n)


# ------------------------------------------------------------------------------------------------ brick stairs
def flight(b, x, y, z, rot, w, n, rise, run, below=.35, mat=BR):
    """Flight of n risers going down toward the local front from the upper level z; bull-nosed bricks stand upright in every riser. mat: another material for a plain flight."""
    if mat != BR:
        with b.at(x, y, z, rot=rot) as p:
            for k in range(n):
                y0, z0 = -k * run, -k * rise; p.quad((-w / 2, y0, z0 - rise - (below if k == n - 1 else 0)), (w / 2, y0, z0 - rise - (below if k == n - 1 else 0)), (w / 2, y0, z0 - .05), (-w / 2, y0, z0 - .05), mat, tint=0, lod=FINE)
                p.box(-w / 2, w / 2, y0 - .015, y0 + run if k else y0 + .02, z0 - .05, z0, mat, skip="BLR", lod=FINE, bevel=0, tint=60)
            q = [(-w / 2, -n * run, -n * rise), (w / 2, -n * run, -n * rise), (w / 2, 0, 0), (-w / 2, 0, 0)]; p.quad(*q, mat, tint=30, lod=COARSE); p.collide_quad(*q)
        return
    Y, Z = -np.arange(n) * run, -np.arange(n + 1) * rise; a = w / 2
    with b.at(x, y, z, rot=rot) as p:
        for k in range(n):
            lo = Z[k + 1] - (below if k == n - 1 else 0); U = lambda q: np.array([(v, u) for u, v in q]); r = .024
            p.quad((-a, Y[k], lo), (a, Y[k], lo), (a, Y[k], Z[k] - r), (-a, Y[k], Z[k] - r), BR, uv=U([(-a, .004), (a, .004), (a, .080), (-a, .080)]), tint=TB, lod=FINE)
            p.quad((-a, Y[k], Z[k] - r), (a, Y[k], Z[k] - r), (a, Y[k] + r, Z[k]), (-a, Y[k] + r, Z[k]), BR, uv=U([(-a, .080), (a, .080), (a, .097), (-a, .097)]), tint=TB + 16, lod=FINE)
            if k: p.quad((-a, Y[k] + r, Z[k]), (a, Y[k] + r, Z[k]), (a, Y[k - 1], Z[k]), (-a, Y[k - 1], Z[k]), BR, uv=U([(-a, .097), (a, .097), (a, .097 + run), (-a, .097 + run)]), tint=TB + 10, lod=FINE)
        p.quad((-a, Y[-1] - run, Z[-1]), (a, Y[-1] - run, Z[-1]), (a, 0, 0), (-a, 0, 0), BR, tint=TB, lod=COARSE); p.collide_quad((-a, Y[-1] - run, Z[-1]), (a, Y[-1] - run, Z[-1]), (a, 0, 0), (-a, 0, 0))


SC = "step_concrete"
TB = 112                                                                   # tint of the dark brown bricks


# ------------------------------------------------------------------------------------------------ the hall: floating box, terrace storey, court storey
def rim(b, ring, z, zt, t, mat, rmat, tint=None):
    """Flat roof at z behind a parapet t thick with its upper edge at zt."""
    q, i = [tuple(v) for v in ring], [tuple(v) for v in offset_ring(ring, -t)]; b.poly([(*v, z) for v in i], rmat, lod=MID); b.poly([(*v, zt) for v in q], mat, holes=[[(*v, zt) for v in i[::-1]]], lod=MID, tint=tint); b.poly([(*v, zt) for v in q], rmat, lod=FAR)
    for k in range(len(i)): a, c = i[k], i[(k + 1) % len(i)]; b.quad((*c, z), (*a, z), (*a, zt), (*c, zt), mat, lod=MID, tint=tint)


def hall(b):
    R = [(-X0, Y0), (X0, Y0), (X0, Y1), (-X0, Y1)]; I = [tuple(v) for v in offset_ring(R, -SB)]; a = X0 - SB; zg = HEAD - .25
    b.walls(R, z1=TOP, z0=HEAD, mat=WC, name="upper band"); lo = b.walls(R, z1=SILL, z0=LOW, mat=WC, name="lower band"); rim(b, R, 25.80, TOP, .30, WC, RM)
    for k in range(4):                                                                             # sloping head and sill of the ribbon
        p, q, r, s = R[k], R[(k + 1) % 4], I[(k + 1) % 4], I[k]; b.quad((*p, HEAD), (*s, zg), (*r, zg), (*q, HEAD), WC); b.quad((*p, SILL), (*q, SILL), (*r, SILL + .02), (*s, SILL + .02), WC)
    w = b.walls(I, z1=zg + .06, z0=SILL - .06, mat=BZ, name="ribbon", collide=False, shadow=False); h, v = zg - SILL - .02, SILL + .02
    cuts = [-a, *(e for x in PIERS for e in (x - .5, x + .5)), a]
    for j, f in ((0, w[0]), (1, w[2])):                                                            # south and north: bays between piers
        for i, (x0, x1) in enumerate(zip(cuts[::2], cuts[1::2])): glaze(f, x0 + a, x1 + a, v, h, [m + a for m in grid(x0, x1)], m=.055, out=.05, k0=i * 3 + j, foot=.05)
        for x in PIERS: b.box(x - .5, x + .5, *((Y0, Y0 + SB + .02) if j == 0 else (Y1 - SB - .02, Y1)), SILL - .001, HEAD + .001, WC, skip=("BTD" if j == 0 else "FTD"), lod=MID); y = Y0 if j == 0 else Y1; b.quad(*[(x + k * o * (1 - 2 * j), y, z) for k, z in ((-1, SILL), (1, SILL), (1, HEAD), (-1, HEAD)) for o in (.5,)], WC, lod=FAR)
    for f, k in ((w[1], 2), (w[3], 5)): glaze(f, 0, f.L, v, h, [m + f.L / 2 for m in grid(-f.L / 2, f.L / 2)], m=.055, out=.05, k0=k, foot=.05)
    # groove that draws a panel under every bay; joint along the lower edge
    for f, sides in ((lo[0], cuts), (lo[2], cuts), (lo[1], None), (lo[3], None)):
        with f.on() as p:
            for x0, x1 in (zip(cuts[::2], cuts[1::2]) if sides else [(-f.L / 2, f.L / 2)]):
                u0, u1 = x0 + f.L / 2, x1 + f.L / 2; u0, u1 = (0 if x0 == -a else u0), (f.L if x1 == a else u1); line(p, (u0, -.008, 20.59), (u1, -.008, 20.59), .012, n=(0, -1, 0))
                for u in (u0, u1):
                    if .01 < u < f.L - .01: line(p, (u, -.008, 20.59), (u, -.008, SILL), .012, n=(0, -1, 0))
    # soffit with its drip groove, joints to the columns and round lights
    flat(b, sbox(-X0, Y0, X0, Y1).difference(sbox(-CX + .05, CY0 + .05, CX - .05, CY1 - .05)), LOW, WC, up=False)
    for (x0, y0), (x1, y1) in zip(offset_ring(R, -.16), np.roll(offset_ring(R, -.16), -1, 0)): line(b, (x0, y0, LOW - .005), (x1, y1, LOW - .005), .03, SV, n=(0, 0, -1))
    for x in PIERS:
        for s in (-.62, .62): line(b, (x + s, Y0 + .16, LOW - .005), (x + s, CY0, LOW - .005), .014, n=(0, 0, -1)); line(b, (x + s, CY1, LOW - .005), (x + s, Y1 - .16, LOW - .005), .014, n=(0, 0, -1))
    for y in (4.4, 9.2, CY1 + 1.2, Y1 - 1.6):
        for x in np.arange(-31.85, 32, 2 * G):
            if min(abs(x - c) for c in PIERS) > .3: b.poly([(x + .10 * np.cos(t), y + .10 * np.sin(t), LOW - .004) for t in np.radians(np.arange(360, 0, -45))], SV, lod=FINE)
    # round columns: the inner four of each side come up from the court, the outer ones stand on the terrace
    for x in PIERS:
        for y in (8.0, 52.70 if abs(x) > 20 else YN):
            z = TF if abs(x) > 20 else FL
            with b.at(x, y, z) as p: p.column(.61, LOW - z, "plain", WC, n=(24, 8, 4)); p.revolve(Profile(.635, -.12).to(.635, .06).to(.61, .075), WC, n=(24, 0, 0), caps=False, lod=FINE); p.revolve(Profile(.613, .072).to(.613, .088), SV, n=(24, 0, 0), caps=False, lod=FINE)
    # terrace storey: glass all round, a field of slate over the entrance
    c = b.walls([(-CX, CY0), (CX, CY0), (CX, CY1), (-CX, CY1)], z1=LOW + .02, z0=TF - .06, mat=BZ, name="terrace storey"); h, v, bar = LOW - TF - .10, TF + .04, [(15.89 - TF - .04, .34)]
    for f, k, spans in ((c[0], 0, [(-CX, -6.5), (6.5, CX)]), (c[2], 3, [(-CX, CX)])):
        for x0, x1 in spans: glaze(f, x0 + CX, x1 + CX, v, h, [m + CX for m in grid(x0, x1)], bar, m=.07, out=.08, k0=k + int(x0 > 0) * 2, group=6, glass=GD)
    for f, k in ((c[1], 1), (c[3], 4)): glaze(f, 0, f.L, v, h, [m + f.L / 2 for m in grid(-f.L / 2, f.L / 2)], bar, m=.07, out=.08, k0=k, group=6, glass=GD)
    with b.at(0, CY0, 0) as p: p.box(-6.5, 6.5, -.05, 0, TF, LOW, SL, skip="BTD", lod=ALL)
    for x in (2.75, -8.1): b.box(x - .17, x + .17, YB, YB + .24, 11.24, 11.50, "paint_black", skip="F", lod=FINE)   # loudspeakers under the edge of the north beam
    # court storey: beam with the name, glass and doors under it
    for y0, y1, x0, x1, z, sk in ((9.0, CS, -XC, XC, 11.10, "BLRT"), (YG, YB, -21.81, 15.3, 11.20, "FLRT")): b.box(x0, x1, y0, y1, z, TF, WC, skip=sk)
    with b.at(-.15, 9.0, 0) as p: p.letters("SCHOOL  OF  LAW", .65, "metal_taupe", z=12.0, y=-.006, width=7.9, lod=(0, 1))
    # the glass stands a hand's breadth outside the edge of the ground, which rises again inside the building, and flush with its wall: nothing of the ground shows in front of it
    s = b.walls([(-XC, CS - .07), (XC, CS - .07)], z1=11.12, z0=5.9, mat=BZ, closed=False, name="south glass"); entrance(b, s[0], lambda x: x + XC, -XC, XC, FL)
    n = b.walls([(15.3, YG + .17), (-21.81, YG + .17)], z1=11.22, z0=5.9, mat=BZ, closed=False, name="north glass"); entrance(b, n[0], lambda x: 15.3 - x, -21.81, 15.3, FL + .03, x=2.20, w=.92, top=11.16)


def entrance(b, f, U, x0, x1, z, x=0.0, w=G, top=11.06):
    """Glass of the court storey with a pair of doors about `x`: thick transom at 9.12, white kerb beside the doors. U: plan x to distance along the wall."""
    d0, d1 = x - w, x + w; r = lambda a, c: sorted((U(a), U(c)))
    for a, c, k in ((x0, d0, 1), (d1, x1, 4)):
        u0, u1 = r(a, c); glaze(f, u0, u1, z + .18, top - z - .18, sorted(U(m) for m in grid(a, c)), [(9.12 - z - .18, .24)], m=.09, out=.08, depth=.0, k0=k, uses=("lobby", "hall", "hall", "lobby", "hall"), group=4)
        with f.on(0, z) as p: p.box(u0, u1, -.12, 0, -.35, .175, PW, skip="BD")
    u0, u1 = r(d0, d1); f.put(Front(u1 - u0, top - z - .01, [w], [(9.12 - z - .01, .24)], m=.13, t=.07, out=.09, depth=.0, doors={0: Leaf("g", (), handle="long", hand="right"), 1: Leaf("g", (), handle="long", hand="left")}, use="lobby", mat=BZ), (u0 + u1) / 2, z + .01)


# ------------------------------------------------------------------------------------------------ slate terrace, stairs, ramp
JO = (5.58, 8.05, 10.60, 13.14, 14.70, 17.0, 19.42, 21.86, 24.3, 26.7, 29.1, 31.52, 33.95, 36.4, 38.99)   # joints of the south parapets
RAMP = ((60.55, 11.04), (59.82, 11.04), (23.0, PT), (-.27, PT))           # (y, upper edge) of the parapet along the west ramp
NWS = ((YB - .1, PT), (55.10, PT), (60.35, 11.80), (62.20, 11.80), (63.62, 11.04), (63.98, 11.04))   # the same along the upper flight of the north-west stair
SU = dict(mat=SL, closed=False, uvk=(1.069, 1.0265), uv0=(0, .118), below=.8)       # slate: courses of 0.604 m, a bed joint at 13.17


def terrace(b):
    # outer walls
    line_ = under([(x, 0, z) for x, z in STAIR] + [(39.33, 0, PT)], SLOT)
    e = b.walls([(5.39, -.12), (5.39, YS), (XE, YS), (XE, YNE), (24.0, YNE)], z1=[6.1, 6.1, 13.37, 13.37], name="terrace east", **SU); crown(e[1], line_, 0, 4.70)
    w = b.walls([(-44.18, 60.55), (XW, 60.55), (XW, YS), (-5.39, YS), (-5.39, -.12)], z1=[9.88, 9.88, 6.1, 6.1], name="terrace west", **SU); crown(w[2], line_, 0, -4.70, -1); crown(w[1], under([(0, 60.55 - y, z) for y, z in RAMP], SLOT), 1, 60.55, -1)
    n = b.walls([(-24.38, 54.2), (-24.38, YNW), (XR, YNW), (XR, 23.0)], z1=13.37, name="terrace north-west", **SU)
    s = b.walls([(-21.81, YG), (-21.81, 63.98), (-22.11, 63.98), (-22.11, YB - .1)], z1=[9.88, 9.88, 9.88], name="north-west stair", **SU); q = under([(0, y - NWS[0][0], z) for y, z in NWS], SLOT); crown(s[0], [(YG - NWS[0][0], q[0][1]), *q[1:]], 1, NWS[0][0]); crown(s[2], q, 1, NWS[0][0])
    # inner walls of the south court under the inner parapets
    up_ = [(x, 0, z) for x, z in STAIR]; low = under(up_[:3] + [(13.45, 0, STAIR[2][1])], SLOT); upp = under([(12.85, 0, 11.03), *up_[3:], (22.05, 0, PT)], SLOT)
    for k in (1, -1):
        P = [(XC, CS), (XC, 2.50), (13.45, 2.50), (13.45, 2.75), (5.39, 2.75), (5.39, 2.45)]; P = P if k > 0 else [(-x, y) for x, y in P[::-1]]; v = b.walls(P, z1=[13.37, 9.8, 9.8, 6.1, 6.1][::k], name="south court", **SU); i, j = (1, 3) if k > 0 else (3, 1)
        crown(v[i], upp, 0, k * 12.85, k); crown(v[j], low, 0, k * 4.70, k)
    # parapets
    J = lambda q, x0: [abs(v) - x0 for v in q]
    for k in (1, -1):
        P = [(k * x, -.27, z) for x, z in STAIR]
        if k > 0: P += [(39.18, -.27, PT), (39.18, 61.29, PT), (24.0, 61.29, PT)]; us = [x - 4.70 for x in JO] + [34.48 + v for v in np.linspace(2.4, 59.16, 24)] + [34.48 + 61.56] + [34.48 + 61.56 + v for v in np.linspace(2.4, 14.9, 6)]
        else: P += [(-44.33, -.27, PT), (-44.33, 23.0, PT), (-44.33, 59.82, 11.04), (-44.33, 60.55, 11.04)]; us = [x - 4.70 for x in JO[:-1]] + [36.7, 39.63] + [39.63 + v for v in np.linspace(2.45, 58.0, 24)] + [39.63 + 60.05, 39.63 + 60.65]
        parapet(b, P, us, w=.45, over=(.69, 0))
        parapet(b, [(k * x, 2.60, z) for x, z in STAIR[:3]] + [(k * 13.45, 2.60, STAIR[2][1])], [x - 4.70 for x in JO[:4]], w=.45, over=(.69, 0)); parapet(b, [(k * 12.85, 2.35, 11.03)] + [(k * x, 2.35, z) for x, z in STAIR[3:]] + [(k * 22.05, 2.35, PT), (k * 22.05, CY0 - .05, PT)], [x - 12.85 for x in JO[4:8]] + [9.2 + v for v in (2.55, 4.95, 7.3)], w=.45)
    L = 38.29; parapet(b, [(-41.75, 23.0, PT), (-41.75, 61.29, PT), (-24.53, 61.29, PT), (-24.53, 54.2, PT)], [*np.linspace(.2, 35.9, 16), L, L + 3.0, *(L + np.linspace(5.1, 15.1, 6)), *(L + 17.22 + v for v in (0, 2.27, 4.38, 6.58))], w=.42)
    parapet(b, [(-21.96, y, z) for y, z in NWS], [v - NWS[0][0] for v in (50.98, 52.85, 54.72, 56.585, 58.36, 60.21, 61.69, 63.75)], w=.37)
    # floors
    T = sbox(-44.2, -.15, 39.2, 61.3)
    for q in ((-XC, -1, XC, 9.0), (-22.0, YB, 24.0, 70), (-24.40, 54.55, -21.9, 70), (-45, 23.0, XR + .1, 70), (-CX + .05, CY0 + .05, CX - .05, CY1 - .05)): T = T.difference(sbox(*q))
    flat(b, T, TF, BR, tint=TB + 20)
    for x0, y0, x1, y1 in ((XC, -.2, XE - .1, CY0), (CX, CY0, XE - .1, CY1), (24.0, CY1, XE - .1, YNE - .1), (XW + .2, -.2, -XC, CY0), (XW + .2, CY0, -CX, 23.0), (XR, 23.0, -CX, CY1), (XR, CY1, -24.4, YNW - .1), (-24.4, CY1, -21.9, 54.55)): b.collide_quad((x0, y0, TF), (x1, y0, TF), (x1, y1, TF), (x0, y1, TF))
    # south stairs
    for k in (1, -1):
        r = -90 * k; flight(b, k * 12.96, 1.165, 9.97, r, 2.57, 24, .1517, .3004); flight(b, k * 21.88, 1.04, TF, r, 2.32, 23, .1517, .311); q = [(k * 12.96, -.12, 9.97), (k * 15.04, -.12, 9.97), (k * 15.04, 2.45, 9.97), (k * 12.96, 2.45, 9.97)][::k]; b.quad(*q, BR, tint=TB + 10); b.collide_quad(*q)
    # north-west stair: two half flights along the white wall, the upper flight back along the terrace
    flight(b, -23.245, 54.55, TF, 180, 2.27, 18, .1511, .287); flight(b, -23.245, 61.70, 10.74, 180, 2.27, 5, .154, .30); flight(b, -20.805, 63.79, 9.97, 0, 2.01, 11, .159, .27, mat=SC); flight(b, -20.805, 59.9, 8.22, 0, 2.01, 12, .1533, .307, mat=SC)
    for x0, x1, y0, y1, z in ((-24.38, -22.11, 59.42, 61.71, 10.74), (-24.38, -19.8, 63.82, 65.95, 9.97), (-24.38, -22.11, 62.92, 63.82, 9.97), (-21.81, -19.8, 59.9, 61.10, 8.22)): q = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]; b.quad(*q, *((BR, TB + 10) if z == 10.74 else (SC, 60) if z == 8.22 else ("walk_concrete", 128))[:1], tint=TB + 10 if z == 10.74 else 60 if z == 8.22 else 128); b.collide_quad(*q)
    for x, o in ((-21.73, 1), (-19.88, -1)):                                                       # dark pipe rails on the two walls, their lower ends turned to the wall
        q = [(x - o * .07, 55.62, 7.32), (x, 55.66, 7.32), (x, 56.4, 7.36), (x, 59.9, 9.12), (x, 61.10, 9.12), (x, 63.76, 10.85), (x, 63.92, 10.85), (x - o * .07, 63.95, 10.85)]; b.pipe(q, .021, "paint_black", n=(8, 0, 0), lod=FINE)
        for y, h in ((56.6, 7.46), (58.2, 8.26), (60.5, 9.12), (62.3, 9.90), (63.8, 10.85)): b.pipe([(x, y, h - .015), (x, y, h - .07), (x - o * .08, y, h - .07)], .009, "paint_black", n=(5, 0, 0), lod=FINE)
    skirt(b, [(-24.38, 61.71), (-24.38, 59.42)], 10.74, .9, BR, tint=TB + 10); skirt(b, [(-24.38, 65.95), (-24.38, 62.92)], 9.97, .4); [skirt(b, [(-24.38, 61.98 + .3 * i), (-24.38, 61.68 + .3 * i)], 10.59 - .155 * i, 1.0, BR, tint=TB + 10) for i in range(4)]; skirt(b, [(XR, 60.6), (-44.2, 60.6)], 9.96, .5, BR, tint=TB + 20)      # their edges toward the ground
    b.quad((15.57, 49.1, 13.2), (14.60, 57.2, 13.2), (14.60, 57.2, 18.51), (15.57, 49.1, 18.51), PW, lod=FINE)      # inner face of the link's west wall, seen from the east terrace
    # ramp along the west wall
    for y0, z0, y1, z1 in ((60.6, 9.96, 59.82, 9.97), (59.82, 9.97, 23.0, TF)): q = [(-44.2, y1, z1), (XR, y1, z1), (XR, y0, z0), (-44.2, y0, z0)]; b.quad(*q, BR, tint=TB + 20); b.collide_quad(*q)
    return e, w, n


# ------------------------------------------------------------------------------------------------ lamps
def marine(b, x, y, z, rot, R=.325, down=.91, wall=False):
    """White ship's lamp on a goose-neck. (x, y, z): upper end of its straight pipe, which runs `down` metres down; the arm reaches 2 R toward the local front. wall: back plates on a wall 9 cm behind the pipe."""
    with b.at(x, y, z, rot=rot) as p:
        arm = lambda st: [(0, 0, -down), *[(0, -R + R * np.cos(t), R * np.sin(t)) for t in np.radians(np.arange(0, 181, st))], (0, -2 * R, -.145)]; p.pipe(arm(22.5), .022, PW, n=(8, 0, 0), lod=FINE); p.pipe(arm(60), .024, PW, n=(0, 3, 0), lod=(1,))
        if wall:
            for z0, z1 in ((-.30, .02), (-.88, -.55)): p.box(-.04, .04, .055, .09, z0, z1, PW, skip="B", lod=FINE, bevel=0)
        for z0, z1 in ((-.25, -.20), (-.645, -.605)) if wall else (): p.box(-.03, .03, -.03, .055, z0, z1, PW, skip="B", lod=FINE, bevel=0)
        with p.at(0, -2 * R, 0) as q:
            q.revolve(Profile(.151, -.366).to(.151, -.354).to(.101, -.354).to(.101, -.335).to(.088, -.290).to(.058, -.255).to(.0285, -.244).to(.0285, -.143).to(.022, -.142), PW, n=(12, 0, 0), caps=False, lod=FINE)
            q.revolve(Profile(.097, -.722).to(.097, -.362), "glass_frosted", n=(12, 0, 0), caps=False, lod=FINE); q.revolve(Profile(.03, -.85).to(.070, -.825).to(.092, -.775).to(.097, -.722), PW, n=(12, 0, 0), lod=FINE)
            for h, c in ((-.506, .225), (-.611, .20), (-.731, .15)): q.revolve(Profile(.097, h).to(c, h).to(c, h + .012).to(.097, h + .012), PW, n=(12, 0, 0), caps=False, lod=FINE, tint=40)
            for t in np.radians((45, 135, 225, 315)): q.bar([(.128 * np.cos(t), .128 * np.sin(t), -.725), (.128 * np.cos(t), .128 * np.sin(t), -.36)], .012, .012, PW, caps=False, lod=FINE)
            q.revolve(Profile(.04, -.84).to(.17, -.62).to(.03, -.24), PW, n=(0, 4, 0), caps=False, lod=(1,)); q.mark("light", 0, 0, -.55, light="wall")


def twin(b, x, y, z0=6.2):
    """Post with two ship's lamps, arms along the direction of the link."""
    b.pipe([(x, y, z0), (x, y, 10.15)], .058, PW, n=(12, 6, 0), lod=MID); b.collide_box(x - .08, x + .08, y - .08, y + .08, z0, 9.0)
    for s, r in ((1, 186.81), (-1, 6.81)): marine(b, x - s * .10 * np.sin(LK), y + s * .10 * np.cos(LK), 10.78, r, R=.35, down=.90)
    with b.at(x, y, 0, rot=6.81) as p:
        for z in (9.92, 10.06): p.box(-.03, .03, -.125, .125, z, z + .035, PW, lod=FINE, bevel=0)


def globes(b):
    """Four clear globes on short black arms at the south wall, east half."""
    t = np.radians(np.linspace(-68, 90, 8)); g = Profile(.26 * np.cos(t[0]), .36 + .26 * np.sin(t[0]))
    for v in t[1:-1]: g = g.to(.26 * np.cos(v), .36 + .26 * np.sin(v))
    g = g.to(.01, .62)
    for x in (17.0, 23.6, 30.4, 37.1):
        with b.at(x, YS, 9.45) as p:
            p.box(-.09, .09, -.05, 0, -.12, .12, "paint_black", skip="B", lod=FINE, bevel=0); p.box(-.045, .045, -.56, -.05, -.05, .045, "paint_black", skip="B", lod=MID, bevel=0); p.box(-.09, .09, -.62, -.44, .045, .13, "paint_black", skip="D", lod=FINE, bevel=0)
            with p.at(0, -.53, 0) as q: q.revolve(g, "glass_frosted", n=(14, 0, 0), lod=FINE); q.revolve(Profile(.12, .10).to(.27, .36).to(.02, .62), "glass_frosted", n=(0, 5, 0), caps=False, lod=(1,)); q.mark("light", 0, 0, .36, light="wall")


# ------------------------------------------------------------------------------------------------ courts, path, east side, roofs
ARC = (9.49, 245.65, 174.35)                                               # centre and radius of the curved front of the library
arc = lambda x, out=0.0: ARC[1] - np.sqrt((ARC[2] + out) ** 2 - (x - ARC[0]) ** 2)   # y of the front, or of a line `out` in front of it, over x
DECK = 9.95                                                                # path along the library, entrance of the link
LK = np.radians(6.81)                                                      # direction of the link and of the slab wall
LP = lambda s, t: (16.61 + s * np.cos(LK) - t * np.sin(LK), 68.55 + s * np.sin(LK) + t * np.cos(LK))   # along the slab wall (east), across it (north)
T1, T2, T3 = -.53, .25, .49                                                # south and north face of the slab wall, north face of its thicker inner part
TS = lambda s: (58.15 - 68.55 - s * np.sin(LK)) / np.cos(LK)              # where the link, which stands at an angle to it, meets the north face of the hall
WF = dict(mat=PW, m=.075, out=.06, depth=.13, glass="glass_teal")                              # white window frames of link and library
CO, CB = "paver_cobble", "paver_cobble_brown"                                # grey and brown pavers of the plaza


def courts(b):
    # south court: brown bricks from the feet of the stairs to the doors (009.jpg; the pale paving with its dark bands begins before the stairs), two round beds with a ring of pebbles on either side
    y1 = CS; free = sbox(-XC, 2.6, XC, y1).union(sbox(-5.39, -.45, 5.39, y1)); beds = [(k * x, 5.6) for k in (1, -1) for x in (9.0, 15.6)]
    from shapely.geometry import Point
    disc = lambda c, r: Point(c).buffer(r, quad_segs=6)
    rest = free
    for c in beds: rest = rest.difference(disc(c, 1.35)); flat(b, disc(c, 1.35).difference(disc(c, .78)), 6.345, "roof_gravel", tint=150, lod=FINE); flat(b, disc(c, .78), 6.32, "mulch_pine", lod=FINE)
    flat(b, rest, 6.335, BR, tint=TB + 24, lod=FINE); flat(b, free, 6.335, BR, tint=TB + 24, lod=COARSE)
    for a, c in (((-5.39, -.45), (5.39, -.45)), ((-5.39, 2.6), (-5.39, -.45)), ((5.39, -.45), (5.39, 2.6))): b.quad((*a, 5.7), (*c, 5.7), (*c, 6.335), (*a, 6.335), BR, lod=MID, tint=TB + 24)      # edge of the bricks toward the walk, which lies a little lower
    for k in (1, -1): q = [(k * 5.385, -.13, 6.335), (k * 6.25, -.13, 6.335), (k * 6.25, 2.66, 6.335), (k * 5.385, 2.66, 6.335)][::k]; b.quad(*q, BR, tint=TB + 24); b.collide_quad(*q)      # and on to the lowest step of either stair
    b.pit([(-XC, 2.7), (XC, 2.7), (XC, y1 + 2), (-XC, y1 + 2)], 6.15); b.collide_quad((-XC, 2.6, 6.335), (XC, 2.6, 6.335), (XC, y1, 6.335), (-XC, y1, 6.335)); b.collide_quad((-5.39, -.45, 6.335), (5.39, -.45, 6.335), (5.39, 2.6, 6.335), (-5.39, 2.6, 6.335))
    # north court: pale strip under the building, dark band, brown pavers, grey ones round the bed, whose edge is three rows of upright bricks
    from shapely.geometry import LineString
    ex = lambda y: 16.61 - 3.6 * np.cos(LK) - ((y - 68.55 + 3.6 * np.sin(LK)) / np.cos(LK)) * np.sin(LK); z = 6.38   # x of the link's west wall over y
    edge = [(-19.7, 57.2), (-18.4, 58.6), (-16.8, 59.8), (-14.8, 60.8), (-12.6, 61.6), (-10.4, 62.2), (-8.4, 62.58), (-6.4, 62.68), (-4.4, 62.58), (-2.4, 62.2), (-.4, 61.55), (1.4, 60.95), (3.4, 60.65), (5.6, 60.6), (8.0, 60.8), (10.6, 61.2), (ex(61.8), 61.8)]
    e = np.array(edge); n_ = np.gradient(e, axis=0); n_ = np.c_[n_[:, 1], -n_[:, 0]] / np.hypot(*n_.T)[:, None]; i_ = e + n_ * .63; i_[0, 0] = -19.7; i_[-1] = (ex(61.16), 61.16); s_ = np.r_[0, np.cumsum(np.hypot(*np.diff(e, axis=0).T))]
    for k in range(len(e) - 1): b.quad((*i_[k], z), (*i_[k + 1], z), (*e[k + 1], z), (*e[k], z), CO, lod=FINE, uv=np.array([(0, s_[k]), (0, s_[k + 1]), (.63, s_[k + 1]), (.63, s_[k])]), tint=20)
    skirt(b, [tuple(v) for v in e[::-1]], z, .3, CO, lod=FINE, tint=20)
    field = Polygon([(-21.81, YG), (ex(YG), YG), *[tuple(v) for v in i_[::-1]], (-19.7, 56.6), (-21.81, 56.6)]); south = Polygon([(-30, YG - 1), (30, YG - 1), (30, 56.6), (14, 56.2), (6, 55.7), (0, 55.8), (-5.66, 56.45), (-8.4, 57.5), (-10.3, 58.3), (-13, 59.2), (-17, 60.4), (-30, 62)])
    for q, m, t in ((field.intersection(sbox(-30, 40, 30, 52.85)), "paver_cobble_tan", 128), (field.intersection(sbox(-30, 52.85, 30, 53.55)), CB, 0), (field.intersection(sbox(-30, 53.55, 30, 70)).intersection(south), CB, 128), (field.intersection(sbox(-30, 53.55, 30, 70)).difference(south), CO, 135)): flat(b, q, z, m, tint=t, lod=FINE)
    flat(b, Polygon([(-21.81, YG), (ex(YG), YG), (ex(61.6), 61.6), (3.4, 60.7), (-5.6, 62.6), (-14.8, 60.8), (-19.7, 57.2), (-19.7, 56.6), (-21.81, 56.6)]), z, CO, tint=100, lod=COARSE)
    b.pit([(-21.75, YG - 2), (ex(YG - 2) - .05, YG - 2), (ex(61.75) - .05, 61.75), *edge[-2::-1], (-19.55, 57.4), (-19.55, 66.0), (-21.9, 66.0), (-21.9, 60.0), (-21.75, 56.0)], 6.2)
    b.collide_quad((-21.8, YG, z), (15.3, YG, z), (13.2, 65.6, z), (-21.8, 65.6, z)); twin(b, -15.0, 61.03); twin(b, 1.4, 61.2)
    # white wall round the lower flights, with a fine groove 0.79 m under its edge
    W1 = [(-19.65, 55.8, 7.42), (-19.65, 56.2, 7.42), (-19.65, 59.80, 9.31), (-19.65, 60.87, 9.31), (-19.65, 63.66, 11.04), (-19.65, 66.10, 11.04), (-22.0, 66.10, 11.04), (-22.0, 70.33, 11.04)]; q = np.array(W1); free = dict(tol=(0, 0, 0), min_out=(0, 0, 0))
    b.garden_wall(q[:, :2], q[:, 2], PC, thick=.30, base=5.9, coping=.06, over=0); b.sweep(q[:-1], Profile(.150, -.81).to(.158, -.81).to(.158, -.772).to(.150, -.772), JG, lod=FINE, caps=False, **free)
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]
    for u in (7.08,):                                                                              # upright joint on both faces
        k = int(np.searchsorted(L, u)) - 1; e = (q[k + 1] - q[k]) / (L[k + 1] - L[k]); c = q[k] + e * (u - L[k]); m_ = np.array([e[1], -e[0], 0])
        for sg in (1, -1): line(b, (*(c[:2] + sg * m_[:2] * .158), 6.3 if sg > 0 else DECK), (*(c[:2] + sg * m_[:2] * .158), c[2] - .04), .03, n=sg * m_)
    # path along the library: a bridge over the bed. Its parapet, a concrete band 1.44 m high, ends at the slab wall; slab with crossing joints, kerb at the foot of the parapet
    X = np.linspace(-22.0, 8.45, 14); P3 = np.array([(x, arc(x, 3.8), 11.04) for x in X]); b.sweep(P3, Profile(-.15, -1.44).to(.15, -1.44).to(.15, -.02).to(.13, 0).to(-.13, 0).to(-.15, -.02).to(-.15, -1.44), PC, bevel=0, **free)
    b.sweep(P3, Profile(.150, -.81).to(.158, -.81).to(.158, -.772).to(.150, -.772), JG, lod=FINE, caps=False, **free)
    for k in range(0, 13, 2): i, j = P3[k], P3[min(k + 2, 13)]; b.collide_quad((*i[:2], 9.6), (*j[:2], 9.6), (*j[:2], 11.04), (*i[:2], 11.04)); b.collide_quad((*j[:2], 9.6), (*i[:2], 9.6), (*i[:2], 11.04), (*j[:2], 11.04))
    ang = lambda x: np.arcsin((x - ARC[0]) / (ARC[2] + 3.8)); a1 = ang(8.45)
    for k in range(12):                                                                            # upright joints every 8 ft, counted from the slab wall
        g = a1 - (k + 1) * 2.4384 / (ARC[2] + 3.8); u = np.array([np.sin(g), -np.cos(g)]); c = np.array(ARC[:2]) + (ARC[2] + 3.8) * u
        for sg in (1, -1): line(b, (*(c + sg * u * .160), 9.61 if sg > 0 else DECK), (*(c + sg * u * .160), 11.0), .03, n=(*(sg * u), 0))
    Y = np.linspace(-22.05, 7.7, 14); inner, outer = [(x, arc(x, 3.65)) for x in Y], [(x, arc(x, -.1)) for x in Y]; flat(b, Polygon(inner + outer[::-1]), DECK, "walk_concrete")
    for k in range(13): b.collide_quad((*inner[k], DECK), (*inner[k + 1], DECK), (*outer[k + 1], DECK), (*outer[k], DECK))
    b.sweep([(x, arc(x, 3.65)) for x in Y[::-1]], Profile(0, -.05).to(.27, -.05).to(.27, .12).to(.23, .15).to(0, .15), "step_concrete", z=DECK, lod=MID)
    # landing at its western end: the ground at the head of the stair stops .4 m before the slab and falls away along the wall of the library
    x0, x1, ys, yn = -23.10, -21.95, 70.20, arc(-22.6, -.12); q = [(x0, ys), (x1, ys), (x1, yn), (x0, yn)]; b.poly([(*v, DECK + .006) for v in q], "walk_concrete"); b.collide_quad(*[(*v, DECK + .004) for v in q])
    b.quad((x0, yn, 8.6), (x0, ys, 8.6), (x0, ys, DECK + .006), (x0, yn, DECK + .006), "step_concrete", tint=110); b.quad((x0, 72.3, DECK + .007), (x1, 72.3, DECK + .007), (x1, 72.312, DECK + .007), (x0, 72.312, DECK + .007), JG, lod=FINE)
    J = np.linspace(-21, 7.2, 13)
    for k in range(12):
        for a, c in (((J[k], 3.4), (J[k + 1], .05)), ((J[k], .05), (J[k + 1], 3.4)), ((J[k], 3.4), (J[k], .05))): line(b, (a[0], arc(*a), DECK + .005), (c[0], arc(*c), DECK + .005), .010, n=(0, 0, 1))
    # under it: soffit, lower storey of the library with its glass, side walls
    Z = np.linspace(-21.65, 10.4, 8); flat(b, Polygon([(x, arc(x, 3.66)) for x in Z if x < 8.4] + [LP(-8.17, T2), LP(-6.0, T2), (10.4, arc(10.4, 0))] + [(x, arc(x, 0)) for x in Z[::-1]][1:]), 9.6, PC, up=False)
    V = (-21.65, -17.0, -12.9, -8.0, -3.1, 1.8, 6.6, 10.4); g = b.walls([(-21.6, 70.2), *[(x, arc(x, 0)) for x in V], (10.4, 68.6)], z1=9.62, z0=5.9, mat=PW, closed=False, name="lower storey", shadow=False)
    for i, u in zip(range(3, 7), ("hall", "library", "hall", "hall")): f = g[i]; glaze(f, 0, f.L, 6.75, 2.75, [f.L * j / 4 for j in (1, 2, 3)], [2.05], group=9, uses=(u,), ends=("|" if i == 3 else "-") + ("|" if i == 6 else "+"), **WF)
    [seams(g[i], [g[i].L / 2], (8.8,), (6.4, 9.6)) for i in (1, 2, 7)]
    marine(b, -25.91, YNW + .09, 13.16, 180, R=.305, wall=True); marine(b, -21.72, 56.46, 9.21, 90, R=.38, wall=True)
    b.note("Bacardi Plaza: course of the planting bed, second lamp post and the pattern of the paving read off three photographs (0.3 m near the stair, 1 m toward the link); tables, umbrellas and banners are left out"); b.note("Lower storey of the library under the path: that it is glass with light mullions between white walls is seen in a photograph, their places are good to 1 m")


def east(b, f, ne):
    """East side: recess with the entrance, white canopy on four posts, area way of the basement, low wing in the north-east."""
    y0, y1 = 22.7, 38.3; n = f.recess(Void(y1 - y0, 11.2 - 4.7, depth=1.10, passage=False, reveal=SL), (y0 + y1) / 2 - YS, 4.7, mat=SL); L = n.L; m0 = (L - (y1 - y0)) / 2; U = lambda y: y - y0 + m0
    glaze(n, U(y0) + .05, U(33.75), 8.95, 2.15, [U(v) for v in grid(y0, 33.75, 1.27, y0 + .05)], m=.08, out=.07, uses=("hall", "library", "hall"), k0=1); glaze(n, U(36.65), U(y1) - .05, 8.95, 2.15, [], m=.08, out=.07, uses=("hall",))
    n.put(Door(2.05, 2.56, leaves=2, leaf=Leaf("g", (), handle="long"), transom=.33, mat=PW, frame=.09, mullion=.08, button=True, use="lobby"), U(35.2), FL); n.put(Front(2.9, 2.0, [1.45], m=.08, out=.07, use="hall"), U(35.2), 9.10)
    with n.on(0, 0) as p:
        p.box(U(y0) + .02, U(33.6), -.42, 0, 4.7, 8.86, SL, skip="BD"); p.box(U(y0) + .02, U(33.6), -.44, 0, 8.86, 8.92, "granite_black", skip="BD", lod=MID, bevel=0)
        g = np.random.default_rng(5)                                                               # creepers on the ledge
        for u in np.arange(U(y0) + .2, U(33.4), .16):
            for _ in range(2): h, w, d, a = g.uniform(.10, .26), g.uniform(.10, .18), g.uniform(-.40, -.06), g.uniform(-.6, .6); p.quad((u - w, d - .05, 8.92), (u + w, d - .05 + a * .1, 8.92), (u + w + a * .1, d + .06, 8.92 + h), (u - w + a * .1, d + .06, 8.92 + h), "leaf_green", seed=int(g.integers(0, 255)), lod=FINE)
    G = [(20.9, 6.17), (22.0, 6.25), (23.0, 6.14), (25.0, 6.15), (27.0, 6.155), (28.0, 6.13), (30.0, 6.10), (31.0, 6.07), (31.7, 6.20), (32.7, 6.31)]      # bed in front of the ledge: the measured ground has a trench along the wall, .9 m deep
    for (ya, za), (yb, zb) in zip(G, G[1:]): q = [(XE - .06, ya, min(za + .05, 6.24)), (40.60, ya, za - .05), (40.60, yb, zb - .05), (XE - .06, yb, min(zb + .05, 6.24))]; b.quad(*q, "mulch_pine", lod=MID); b.collide_quad(*q)
    with b.at(XE, 35.2, 0, rot=90) as p:                                                              # canopy: local front = east
        w, d = 1.13, 1.55; p.box(-w, w, -d, 1.05, 9.0, 9.42, PW, skip="B"); p.box(-w - .02, w + .02, -d - .02, 1.05, 9.42, 9.46, PW, skip="B", lod=MID); p.box(-w + .06, w - .06, -d + .06, 1.0, 8.992, 9.0, WC, skip="BLRTF", lod=FINE, bevel=0)
        for x in (-w + .16, w - .16): p.pipe([(x, -d + .2, 6.1), (x, -d + .2, 9.0)], .06, BZ, n=(10, 5, 0), lod=MID); p.box(x - .07, x + .07, .12, .26, 6.1, 9.0, BZ, skip="TD", lod=MID, bevel=0); p.collide_box(x - .07, x + .07, -d + .13, -d + .27, 6.1, 9.0)
        with p.at(0, 0, 0, lod=MID) as q: [q.lantern(x, -.35, 8.55, .16, .34) for x in (-.62, .62)]
        with p.at(0, -d, 0) as q: q.letters("School of Law", .165, "paint_black", z=9.135, raised=.02, width=1.36)
        z = FL + .008; q = [(-2.2, -2.4, z), (2.2, -2.4, z), (2.2, 1.1, z), (-2.2, 1.1, z)]; p.quad(*q, "walk_concrete"); p.collide_quad(*q); [p.quad((*a, 5.8), (*c, 5.8), (*c, z), (*a, z), "walk_concrete") for a, c in (((-2.2, .02), (-2.2, -2.4)), ((-2.2, -2.4), (2.2, -2.4)), ((2.2, -2.4), (2.2, .02)))]; p.quad((-12.5, .02, 4.9), (3.1, .02, 4.9), (3.1, .02, z - .004), (-12.5, .02, z - .004), "walk_concrete"); q = [(-12.5, .02, z - .004), (3.1, .02, z - .004), (3.1, 1.1, z - .004), (-12.5, 1.1, z - .004)]; p.quad(*q, "walk_concrete"); p.collide_quad(*q)
    # area way of the basement
    A = [(39.36, 39.0), (43.75, 39.0), (43.75, 51.5), (39.36, 51.5)]; b.pit(A, 2.15); zt = 6.55
    k = b.walls([(39.49, 51.6), (39.49, 38.9)][::-1], z1=6.32, z0=1.9, mat="concrete_smooth", closed=False, name="area way west", shadow=False); [k[0].put(Front(2.4, 1.9, [1.2], [.6], m=.06, mat=BZ, use="office", depth=.0), u, 3.0) for u in (2.2, 5.0, 10.6)]; k[0].put(Door(.95, 2.1, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="exit", depth=.03), 7.8, 2.2)
    b.walls([(39.36, 39.0), (43.75, 39.0)][::-1], z1=zt, z0=1.9, mat="concrete_smooth", closed=False, name="area way south", shadow=False); b.walls([(43.75, 39.0), (43.75, 51.5)][::-1], z1=zt, z0=1.9, mat="concrete_smooth", closed=False, name="area way east", shadow=False); b.walls([(43.75, 51.5), (39.36, 51.5)][::-1], z1=zt, z0=1.9, mat="concrete_smooth", closed=False, name="area way north", shadow=False)
    b.garden_wall([(39.4, 38.85), (43.9, 38.85), (43.9, 51.65), (39.4, 51.65)], zt, "concrete_smooth", thick=.3, base=5.9, coping=.05, over=.01); flat(b, sbox(39.36, 39.0, 43.75, 51.5), 2.2, "walk_concrete"); b.handrail([(39.5, 38.85, zt), (43.9, 38.85, zt), (43.9, 51.65, zt), (39.5, 51.65, zt)], h=.85, r=.021, rails=2, post=1.9, n=(5, 4, 4), flange=False)
    b.collide_quad((39.36, 39, 2.2), (43.75, 39, 2.2), (43.75, 51.5, 2.2), (39.36, 51.5, 2.2))
    # low wing with a flat roof under the north-east terrace
    R = [(22.6, YNE - .2), (33.3, YNE - .2), (33.3, 69.6), (22.6, 69.6)]; w = b.walls(R, z1=11.42, mat=PC, name="low wing"); rim(b, R, 11.17, 11.42, .25, PC, RM); e = w[1]
    e.put(Door(3.0, 3.0, leaves=1, leaf=Leaf("pppp", (.25, .5, .75), hardware=False), mat="paint_grey", kind="garage", reader=False, depth=.10), 3.05, 6.50); e.put(Door(1.0, 2.15, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="service", depth=.08), .72, 6.66); e.put(Window(1.6, .8, Louver()), 6.2, 9.4)
    y0 = YNE - .2; b.box(33.3, 34.9, y0 + 1.35, y0 + 4.8, 5.8, 6.50, "walk_concrete", skip="DL", lod=MID); b.box(33.3, 34.35, y0 + .02, y0 + 1.35, 5.8, 6.66, "walk_concrete", skip="DL", lod=MID)      # aprons in front of the two doors, level with their thresholds
    for q, z in (((33.3, y0 + 1.35, 34.9, y0 + 4.8), 6.50), ((33.3, y0 + .02, 34.35, y0 + 1.35), 6.66)): b.collide_quad((q[0], q[1], z), (q[2], q[1], z), (q[2], q[3], z), (q[0], q[3], z))
    b.note("East entrance: height and proportions from one photograph, its place along the wall (y 22.7 to 38.3) is a guess; area way and low wing in the north-east: size from the lidar, their windows and doors are guesses")


def names(b, w, n):
    """Building name cut into the slate: south wall near the east corner, terrace wall above the path, west wall."""
    for x, y, r in ((35.05, YS, 0), (-29.43, YNW, 180), (XW, 4.2, -90)):                          # sunk letters: the stone itself, a line of shadow along their upper left edges
        with b.at(x, y, 0, rot=r) as p: p.letters("GAMBRELL HALL", .355, "sign_dark", x=-.007, z=12.107, y=-.005, width=4.70); p.letters("GAMBRELL HALL", .355, SL, z=12.10, y=-.009, width=4.70)
    b.note("Name on the west wall: seen in a photograph (law/w_framed) by its ground 1.9 m under the letters, its place along the wall (y 1.9 to 6.5) is a guess after the south wall")


# Solar modules on the hall after the aerial photograph of 2025 (0.2 m): middle of the first row, number of rows, stretches in x. The modules, 2.07 by 1.0 m, lie lengthwise and look ten degrees to the south.
MODULE, ROW = 2.07, 1.502
SUN = ((4.13, 5, (8.40, 33.15)), (11.64, 6, (8.40, 14.60), (22.80, 33.15)), (20.65, 7, (16.65, 33.15)), (32.15, 9, (16.65, 33.15)), (45.65, 4, (-9.50, -1.10), (2.40, 6.50)), (47.15, 1, (16.65, 33.15)), (48.65, 1, (14.60, 33.15)), (50.15, 1, (8.40, 33.15)),
       (51.65, 3, (-9.70, 33.15)), (4.10, 9, (-8.95, 5.50)), (17.62, 2, (-6.90, 5.50)), (4.20, 4, (-31.50, -10.60)), (10.21, 2, (-31.50, -21.10)), (10.21, 7, (-14.70, -10.60)), (13.21, 5, (-31.50, -23.20)), (20.72, 5, (-31.50, -18.90)),
       (29.55, 9, (-31.50, -18.90)), (43.07, 1, (-33.40, -20.80)), (45.65, 2, (-33.40, -20.90)), (48.65, 5, (-33.40, -18.90)))
SUN_FAR = ((22.80, 3.6, 33.15, 30.2), (8.40, 3.6, 22.80, 10.6), (8.40, 10.6, 14.60, 19.7), (16.65, 20.2, 22.80, 30.2), (16.65, 31.6, 33.15, 44.7), (8.40, 46.6, 33.15, 51.1), (-9.70, 51.1, 33.15, 55.2), (-9.50, 45.1, -1.10, 51.1), (2.40, 45.1, 6.50, 51.1),
           (-8.95, 3.6, 5.50, 19.7), (-31.50, 3.6, -10.60, 9.3), (-31.50, 9.3, -23.20, 19.7), (-14.70, 9.3, -10.60, 19.7), (-31.50, 20.2, -18.90, 27.3), (-31.50, 29.0, -18.90, 43.6), (-33.40, 45.1, -18.90, 55.2))
SUN_UP = ((24.00, 1, (-10.20, 10.50)), (25.50, 4, (-10.20, 6.36)), (31.51, 1, (-10.20, 4.29)), (33.01, 1, (-10.20, -3.99), (-1.92, 6.36)), (34.51, 2, (-10.20, 6.36)))   # on the penthouse: one module taken out, one left off


def solar(b, y0, n, *spans, z=25.80):
    """Rows of solar modules on low frames. North of every row the roof lies in shadow, crossed by the light trays of the ballast under each joint of the modules."""
    c, s = .5 * np.cos(np.radians(10)), np.sin(np.radians(10)); y1 = y0 + ROW * (n - 1); D = "roof_metal_dark"
    for x0, x1 in spans:
        k = round((x1 - x0) / MODULE); m = (x1 - x0) / k; uv = np.array([(0, 0), (2.1 * k, 0), (2.1 * k, 1.05), (0, 1.05)])
        for i in range(n):
            y = y0 + ROW * i; b.quad((x0, y - c, z + .10), (x1, y - c, z + .10), (x1, y + c, z + .10 + s), (x0, y + c, z + .10 + s), "solar_array", uv=uv, lod=MID, tint=235)
            b.quad((x1, y + c, z), (x0, y + c, z), (x0, y + c, z + .10 + s), (x1, y + c, z + .10 + s), "paint_grey", lod=FINE)
        sheet = lambda p, q, h, l, t: b.quad((p, y0, z + h), (q, y0, z + h), (q, y1 + c + .30, z + h), (p, y1 + c + .30, z + h), D, lod=(l,), tint=t)
        for i in range(k): sheet(x0 + (m * i + .22 if i else .04), x0 + (m * (i + 1) - .22 if i < k - 1 else m * k - .04), .05, 0, 10)
        sheet(x0, x1, .08, 1, 150)


def drop(b, ring, z0, z1, mat, **kw):
    """Vertical faces that look into the ring (counter-clockwise): inner side of a parapet, walls of a pit."""
    for a, c in zip(ring, [*ring[1:], ring[0]]): b.quad((*c, z0), (*a, z0), (*a, z1), (*c, z1), mat, **kw)


def roofs(b):
    """What stands on the roof of the hall: penthouse with a deep pit for the cooling tower at its east end, two stair heads, rows of solar modules. The devices are in roofs/gambrell.json."""
    P, zt, zd = [(-13.2, 23.1), (13.2, 23.1), (13.2, 37.9), (-13.2, 37.9)], 31.27, 31.08; w = b.walls(P, z1=zt, z0=25.7, mat=WC, name="penthouse", collide=False)
    w.back.put(Window(3.7, 1.6, Louver()), 2.75, 25.95); w.back.put(Window(.9, .5, Louver()), 12.5, 28.2); w.left.put(Door(1.0, 2.1, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", mark=False, reader=False), 12.4, 25.82)      # 2024 photographs from the north-east; the door is a guess
    pit = [(8.4, 28.2), (12.9, 28.2), (12.9, 37.0), (8.4, 37.0)]; deck = [(-12.85, 23.45), (12.85, 23.45), (12.85, 27.9), (8.1, 27.9), (8.1, 37.55), (-12.85, 37.55)]; whole, hole = Polygon(P), Polygon(pit)
    flat(b, Polygon(deck), zd, RM, lod=MID); flat(b, whole.difference(Polygon(deck)).difference(hole), zt, WC, lod=MID); drop(b, deck, zd, zt, WC, lod=MID); drop(b, pit, 25.87, zt, WC, lod=MID); flat(b, hole, 25.87, RM, lod=MID)     # 7 cm above the main roof, which runs on under the penthouse
    flat(b, whole.difference(hole), zt, RM, lod=FAR); flat(b, hole, zt - .3, "roof_metal_dark", lod=FAR)
    for x0, x1 in ((-20.0, -16.8), (16.2, 19.5)):
        R = [(x0, 12.9), (x1, 12.9), (x1, 18.2), (x0, 18.2)]; h = b.walls(R, z1=28.62, z0=25.7, mat=WC, name="stair head", collide=False); rim(b, R, 28.35, 28.62, .38, PW, RM); h.back.put(Door(1.0, 2.1, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", mark=False, reader=False), 1.6, 25.82)
    for y0, n, *q in SUN: solar(b, y0, n, *q)
    for y0, n, *q in SUN_UP: solar(b, y0, n, *q, z=zd)
    for x0, y0, x1, y1, z in (*((*q, 26.55) for q in SUN_FAR), (-10.20, 23.5, 6.36, 36.5, 31.5)): b.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), "solar_array", lod=FAR, tint=235)
    b.note("Roof of the hall: west and south wall of the penthouse and the doors of the stair heads are not in any photograph")


# ------------------------------------------------------------------------------------------------ link between hall and library, with the slab wall that crosses it
LG, LT_, LB, TL = "cast_stone", 24, "paint_grey", 150                       # precast panels of the main block, penthouses and slab wall, and their tint (0.8 of the white next to them in w_link.jpg); projecting bands and their tint
SEAM = (12.2, 13.55, 15.75, 17.1, 19.2, 20.6, 22.8, 24.1)                  # level joints of the precast panels


def seams(f, us=(), zs=(), z=(0, 0), u=None, w=.012, mat=JT):
    """Open joints between panels on wall f: upright ones at us over the heights z, level ones at zs over the stretch u."""
    u = u or (0, f.L)
    with f.on() as p:
        for v in us: line(p, (v, -.008, z[0]), (v, -.008, z[1]), w, mat, n=(0, -1, 0))
        for v in zs: line(p, (u[0], -.008, v), (u[1], -.008, v), w, mat, n=(0, -1, 0))


def link(b):
    # slab wall with its thicker inner part
    R = [LP(-8.17, T1), LP(8.71, T1), LP(8.71, T2), LP(-8.17, T2)]; w = b.walls(R, z1=26.44, z0=5.9, mat=LG, tint=LT_, name="slab wall"); b.poly([(*q, 26.44) for q in R], LG, tint=LT_)
    for f in w: seams(f, zs=[v for v in (8.6, *((9.95,) if f is w[0] else ()), *SEAM, 25.4) if v > (13 if f is w[1] else 0)])
    with b.at(16.61, 68.55, 0, rot=6.81) as p:
        p.box(-6.6, -3.5, T2, T3, 13.3, 26.2, LG, tint=LT_, skip="FRD", lod=ALL, bevel=0); p.quad((-3.5, T2, 18.7), (-3.5, T3, 18.7), (-3.5, T3, 26.2), (-3.5, T2, 26.2), LG, tint=LT_); line(p, (-6.604, T2 + .04, 13.3), (-6.604, T2 + .04, 26.2), .02, n=(-1, 0, 0))
        for z in (13.55, *SEAM[2:], 25.4): line(p, (-6.6, T3 + .004, z), (-3.6, T3 + .004, z), .012, JT, n=(0, 1, 0)); line(p, (-6.604, T2, z), (-6.604, T3, z), .012, JT, n=(-1, 0, 0))
    # lower block, west side: from the slab wall to the glass of the hall, below the hall as far as the glass of the court
    f = b.walls([LP(-3.6, T1), LP(-3.6, -19.16)], z1=18.76, z0=5.9, mat=PW, closed=False, name="link west")[0]; U = lambda t: T1 - t; lo, mi, hi = (10.35, 13.13), (11.22, 12.58), (14.76, 17.1); g0, g1 = FL + .06, 9.65
    def win(t0, t1, z0, z1, ts=(), vs=(), **kw): f.put(Front(t0 - t1, z1 - z0, [t0 - t for t in ts], [q - z0 for q in vs], **{**WF, **kw}), U((t0 + t1) / 2), z0)
    win(-1.62, -3.72, 13.81, 18.60, (-2.67,), hi, use="hall"); win(-3.72, -5.85, 17.1, 18.60, (-4.80,), use="hall"); win(-6.55, -7.72, 17.1, 18.60, use="hall"); win(-7.72, -11.0, 13.81, 18.60, (-8.82, -9.92), hi, use="hall"); win(-11.95, -16.3, 13.81, 17.6, (-13.05, -14.15, -15.25), hi[:1], use="stair")
    win(-1.62, -3.72, *lo, (-2.67,), mi, use="hall"); win(-6.55, -7.72, lo[0], mi[1], (), mi[:1], use="hall"); win(-7.72, -11.0, *lo, (-8.82, -9.92), mi, use="hall"); win(-14.1, -16.3, *lo, (-15.25,), mi, use="hall")
    win(-3.9, -5.8, g0, g1, (-4.85,), use="hall"); win(-6.55, -11.0, g0, g1, (-7.72, -8.82, -9.92), use="hall", foot=.1); win(-14.1, -16.3, g0, g1, (-15.25,), use="library", foot=.1); win(-.60, -.96, *lo, use="hall"); win(-.60, -.96, g0, g1, use="hall")
    seams(f, [U(-4.80)], (), (13.81, 17.05)); seams(f, zs=[15.85], u=(U(-3.74), U(-5.85))); seams(f, zs=[13.47, 9.95], u=(0, U(-17))); seams(f, [U(-13.05)], (), (9.65, 13.81)); seams(f, zs=[*lo, *mi], u=(U(-11.9), U(-14.06)))
    f.pier(U(-5.88), U(-6.50), 6.3, 18.76, .10, mat=PW, name="link pier"); f.pier(U(-11.29), U(-11.85), 6.3, 18.76, .12, mat=PW, name="link pier")
    with b.at(16.61, 68.55, 0, rot=6.81) as p: p.box(-3.62, -3.2, TS(-3.2), T1, 18.76, 19.10, PW, skip="BFR", lod=ALL, bevel=0); p.box(-3.62, -3.2, T3, 3.4, 18.76, 19.10, PW, skip="BFR", lod=ALL, bevel=0)
    for a, c in ((T1, TS(-3.2)), (3.4, T3)): b.walls([LP(-3.2, a), LP(-3.2, c)], z1=20.58, z0=18.9, mat=PW, closed=False, name="link parapet", collide=False)
    b.poly([(*LP(-2.95, TS(-2.95)), 20.30), (*LP(2.83, TS(2.83)), 20.30), (*LP(2.83, 2.9), 20.30), (*LP(-2.95, 3.3), 20.30)], RM); b.poly([(*LP(-3.2, TS(-3.2)), 20.58), (*LP(-2.95, TS(-2.95)), 20.58), (*LP(-2.95, 3.3), 20.58), (*LP(-3.2, 3.3), 20.58)], PW); b.quad((*LP(-2.95, TS(-2.95)), 20.30), (*LP(-2.95, 3.3), 20.30), (*LP(-2.95, 3.3), 20.58), (*LP(-2.95, TS(-2.95)), 20.58), PW)
    # high block
    h = b.walls([LP(2.83, 2.9), LP(2.83, TS(2.83))], z1=25.17, z0=20.25, mat=PW, closed=False, name="link high west", collide=False)[0]; V = lambda t: 2.9 - t
    for t0, t1 in ((-2.54, -5.81), (-6.47, -9.73)): h.put(Front(t0 - t1, 1.67, [(t0 - t1) / 3, (t0 - t1) * 2 / 3], **{**WF, "m": .12}, use="hall"), V((t0 + t1) / 2), 21.45)
    seams(h, [V(-6.14), V(-1.2)], (20.95, 23.6), (20.3, 25.1))
    e = b.walls([LP(6.9, -17.65), LP(6.9, 7.0)], z1=18.76, z0=9.4, mat=PW, closed=False, name="link east")[0]; e.gable((0, 18.76), (TS(6.9) + 17.65, 18.76), (TS(6.9) + 17.66, 25.17), (e.L, 25.17)); q = [(*LP(6.9, -19.42), 13.40), (*LP(6.9, -17.62), 13.40), (*LP(6.9, -17.62), 18.76), (*LP(6.9, -19.42), 18.76)]; b.quad(*q, PW); b.collide_quad(*q); T = lambda t: t + 17.65
    for t0, t1, z0, z1, ts, vs, us in ((-14.6, -10.2, TF + .05, 17.6, (-13.5, -12.4, -11.3), (TF + 2.6,), "lobby"), (-6.4, -3.0, 13.75, 19.2, (-5.27, -4.13), (14.9, 17.0), "lobby"), (-6.4, -3.0, 21.45, 23.12, (-5.27, -4.13), (), "office"), (1.4, 5.9, 15.0, 19.2, (2.9, 4.4), (17.0,), "library"), (1.4, 5.9, 21.45, 23.12, (2.9, 4.4), (), "library")):
        e.put(Front(t1 - t0, z1 - z0, [t - t0 for t in ts], [q - z0 for q in vs], **WF, use=us, doors={1: Leaf("g", (), handle="pull", hand="right"), 2: Leaf("g", (), handle="pull", hand="left")} if t0 == -14.6 else None), T((t0 + t1) / 2), z0)
    seams(e, [T(-9.0), T(-2.0), T(.9)], (), (13.6, 25.1)); seams(e, zs=(19.6, 21.0)); b.sweep([LP(6.9, TS(6.9) + .1), LP(6.9, 7.0)], Profile(0, 0).to(.27, 0).to(.27, .27).to(0, .27), LB, z=23.41, lod=MID, bevel=0, tint=TL)
    b.poly([(*LP(2.83, TS(2.83)), 24.84), (*LP(6.9, TS(6.9)), 24.84), (*LP(6.9, 7.0), 24.84), (*LP(2.83, 2.9), 24.84)], RM)
    for a, c, t1 in ((2.83, 1, 2.9), (6.9, -1, 7.0)):                                               # parapets: top and inner face
        i = a + c * .25; q = [LP(a, TS(a)), LP(i, TS(i)), LP(i, t1), LP(a, t1)]; b.poly([(*k, 25.17) for k in (q if c > 0 else q[::-1])], PW); b.quad(*[(*q[k], z) for k, z in ((1, 24.84), (2, 24.84), (2, 25.17), (1, 25.17))][::c], PW)
    # entrance at the end of the path: glass front between slab wall and library, white portal with the name, window over its roof
    n = b.walls([LP(-3.6, 3.75), LP(-3.6, T2)], z1=18.76, z0=13.2, mat=PW, closed=False, name="link north-west")[0]; n.put(Front(2.80, 4.8, [1.42], [1.06, 3.3], **WF, use="hall"), 1.67, 13.70)
    g = b.walls([LP(-7.55, 3.75), LP(-7.55, T2)], z1=13.1, z0=9.4, mat=PW, closed=False, name="entrance of the link")[0]
    g.put(Front(3.25, 3.02, [.66, 1.60, 2.55], [2.60], m=.085, out=.07, depth=.10, mat=PW, foot=.12, doors={1: Leaf("g", (), handle="pull", hand="right", hmat="aluminium"), 2: Leaf("g", (), handle="pull", hand="left", hmat="aluminium")}, use="lobby"), 1.875, DECK + .005)
    with b.at(16.61, 68.55, 0, rot=6.81) as p:
        p.box(-8.0, -3.6, T2, 3.63, 12.98, 13.56, PW, skip="BFR", lod=ALL, bevel=0); p.box(-8.05, -3.6, T2, 3.63, 13.56, 13.66, PW, skip="BFR", lod=MID, bevel=0); line(p, (-8.004, 3.0, 13.545), (-8.004, .95, 13.545), .025, SV, n=(-1, 0, 0))
        with p.at(-8.0, 1.94, 0, rot=-90) as q: q.letters("School of Law", .205, "paint_black", z=13.21, y=-.004, raised=.02, width=1.68)
        for t in (.95, 1.94, 2.93): p.box(-7.86, -7.70, t - .08, t + .08, 12.965, 12.98, "lamp_glow", skip="BLRTF", lod=FINE, bevel=0); p.mark("light", -7.78, t, 12.9, light="ceiling")
    q = [(7.7, arc(7.7, 3.65)), LP(-8.2, T2), LP(-7.45, T2), LP(-7.45, 3.85), (7.7, arc(7.7, -.1))]; flat(b, Polygon(q), DECK, "walk_concrete"); b.collide_quad(*[(*v, DECK) for v in (q[0], q[2], q[3], q[4])])
    for x, y in ((7.86, 68.18), (-10.1, 69.25), (-34.2, 73.55)):                                    # lamps along the path
        b.box(x - .185, x + .185, y - .185, y + .185, DECK - .2, DECK + .26, "step_concrete", skip="D", lod=MID); b.pipe([(x, y, DECK + .24), (x, y, 13.84)], .052, PW, n=(12, 5, 0), lod=MID); b.collide_box(x - .185, x + .185, y - .185, y + .185, DECK, 12.0)
        marine(b, x, y + .078, 14.455, 180, R=.345, down=.86)
        for z in (13.62, 13.76): b.box(x - .06, x + .06, y - .06, y + .105, z, z + .03, PW, lod=FINE, bevel=0)
    # glazed lobby on the east side
    k = b.walls([LP(6.9, T2), LP(9.6, T2), LP(9.6, 7.3)], z1=13.6, z0=9.3, mat=PW, closed=False, name="east lobby"); k[0].put(Front(2.5, 2.9, [1.25], [2.3], **WF, use="lobby"), 1.35, 10.07); k[1].put(Front(6.5, 2.9, [1.2, 2.3, 3.25, 4.2, 5.3], [2.3], **WF, use="lobby", doors={2: Leaf("g", (), handle="pull", hand="right"), 3: Leaf("g", (), handle="pull", hand="left")}), k[1].L / 2, 10.07)
    b.poly([(*LP(6.9, T2), 13.35), (*LP(9.4, T2), 13.35), (*LP(9.4, 7.3), 13.35), (*LP(6.9, 7.3), 13.35)], RM); b.poly([(*LP(9.4, T2), 13.6), (*LP(9.6, T2), 13.6), (*LP(9.6, 7.3), 13.6), (*LP(9.4, 7.3), 13.6)], PW, lod=MID)
    b.note("Link: west side and entrance from six photographs, its lowest windows next to the slab wall half hidden by a tree; its east side with the glazed lobby is only known from the lidar, windows and doors there are guesses")


# ------------------------------------------------------------------------------------------------ MacMillan law library
def ap(a, out=0.0):
    """Plan point at the arc length a on the curved front (0 where it runs exactly east), `out` metres in front of it."""
    t = a / ARC[2]; return (ARC[0] + (ARC[2] + out) * np.sin(t), ARC[1] - (ARC[2] + out) * np.cos(t))


BANDS = (12.54, 15.90, 19.24, 23.30)                                       # lower edges of the grey bands, 0.27 m high
LT, LR = 25.22, 24.85                                                      # library: parapet, roof
K = lambda k: -47.156 + 1.2192 * k                                         # mullions of the ribbons, 4 ft apart
ROWS = ((10.45, 12.54, (11.50,)), (12.81, 15.90, (13.90, 14.97)), (16.17, 19.24, (17.36, 18.42)), (19.51, 23.30, (20.80, 21.88)))   # full-height glazing by storeys


def library(b):
    A = [-53.75, *(K(k) for k in (0, 5, 10, 14, 18, 22, 26, 30, 35)), -3.05, -1.2, 3.3, 10.6]; P1 = (-42.60, 82.02); B3 = Profile(0, 0).to(.43, 0).to(.43, .27).to(0, .27)
    w = b.walls([P1, *(ap(a) for a in A)], z1=LT, z0=9.2, mat=PW, closed=False, name="library front"); tip = w[0]
    full = lambda f, u0, u1, us, uses: [f.put(Front(u1 - u0, z1 - z0, [u - u0 for u in us], [q - z0 for q in vs], **WF, solid={0: GD} if i else None, use=uses[i]), (u0 + u1) / 2, z0) for i, (z0, z1, vs) in enumerate(ROWS)]
    d = tip.L; full(tip, 0, d - .28, (d - 1.83, d - .69), ("hall", "hall", "library", "hall"))               # west end, square to the front
    f = w[1]; o = -A[0]; full(f, .22, 1.68, (.60,), ("hall", "hall", "library", "hall")); full(f, 5.55, f.L, (), ("hall", "hall", "hall", "library"))
    u0, u1 = 1.70, 5.53; seams(f, [2.97], (), (10.0, 24.9)); [seams(f, zs=[v], u=(u0, u1)) for v in (11.50, 13.90, 14.97, 17.36, 18.42, 20.80, 21.88)]
    for i, (k0, k1) in enumerate(((0, 5), (5, 10), (10, 14), (14, 18), (18, 22), (22, 26), (26, 30), (30, 35))):
        g = w[i + 2]; n = k1 - k0; ms = [g.L * j / n for j in range(1, n)]; e = ("-" if i else "|") + ("+" if k1 < 35 else "|"); us = ("hall", "hall", "library", "hall", "hall", "stair", "hall")
        for r, (z0, z1, vs) in enumerate(((11.17, 12.54, ()), (14.95, 15.90, ()), (18.45, 19.24, ()) if k0 < 10 else (16.17, 19.24, (17.28, 18.40)), (21.93, 23.30, ()))):
            glaze(g, 0, g.L, z0, z1 - z0, ms, [q - z0 for q in vs], group=9, uses=us, k0=i * 3 + r * 2, ends=e, **WF)
        J = [g.L * j / n for j in range(n) if (k0 + j) % 2 == 0 and (k0 + j) > 0]
        for a, c in ((9.95, 11.17), (12.81, 14.95), *(((16.17, 18.45),) if k0 < 10 else ()), (19.51, 21.93), (23.57, 25.0)): seams(g, J, (), (a, c))
    ZS = (11.50, 13.90, 14.97, 17.36, 18.42, 20.80, 21.88)
    for g in w[11:]: [g.zone(z, z + .27, LB, TL) for z in BANDS]
    p0 = w[10].pier(0, w[10].L, 9.3, LT, .43, mat=PW, name="library pier"); p1 = w[12].pier(0, w[12].L, 13.56, LT, .30, mat=PW, name="library over the entrance")   # pier in line with the bands; wall over the portal
    for q in (p0, p1): [q.zone(z, z + .27, LB, TL) for z in BANDS if z > 13 or q is p0]
    [seams(g, us, [z for z in ZS if z > z0], (z0, 25.0)) for g, us, z0 in ((p0.front_side, (), 9.95), (w[11], (), 9.95), (p1.front_side, (2.2,), 13.7), (w[13], (2.5, 4.9), 9.95))]; p1.front_side.put(Front(1.9, 1.75, [.95], **WF, use="hall"), 1.7, 13.95)
    for z in BANDS: b.sweep([(P1[0] - .03, P1[1] + .1), *(ap(a) for a in A[:10])], B3, LB, z=z, lod=MID, bevel=0, tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, .02, .1), tint=TL)
    # pier at the north-west corner and the narrow bay behind it
    R = [(-43.4, 81.66), (-42.2, 81.66), (-42.2, 82.72), (-43.4, 82.72)]; q = b.walls(R, z1=24.80, z0=8.6, mat=LG, tint=LT_, name="corner pier"); b.poly([(*v, 24.80) for v in R], LG, tint=LT_); [seams(g, zs=SEAM) for g in (q[0], q[2], q[3])]
    t = b.walls([(-35.4, 83.74), (-42.5, 83.74), (-42.5, 82.6)], z1=LT, z0=8.6, mat=PW, closed=False, name="library tip north")
    for (z0, z1, vs), us in zip(ROWS, ("hall", "library", "hall", "office")):
        t[1].put(Front(.34, z1 - z0, (), [vs[0] - z0], **{**WF, "m": .07}, use=us), .52, z0); t[0].put(Front(6.3, z1 - z0, [1.26, 2.52, 3.78, 5.04], [q - z0 for q in vs], **WF, solid={0: GD}, use=us), 3.40, z0)
    seams(t[1], [.12, .90], (), (9.95, 25.0)); [b.sweep([(-35.4, 83.74), (-42.5, 83.74), (-42.5, 82.72)], B3, LB, z=z, lod=MID, bevel=0, tint=TL) for z in BANDS]
    # main block: precast panels to the west and north, name of the library
    N = b.walls([(14.75, 87.5), (-30.6, 87.5), (-35.4, 87.5), (-35.4, 83.74)], z1=LT, z0=8.4, mat=LG, tint=LT_, closed=False, name="library north"); c, a, s = N; X = lambda x: 14.75 - x
    for g, us in ((a, (2.9,)), (s, (.2, 2.65))): seams(g, us, SEAM, (9.6, LT))
    seams(c, zs=(24.1,)); per = 5.45
    for i in range(8):                                                                             # ribbon of the top storey over the white bays
        x1 = -30.0 + per * i; g = Front(4.80, 1.0, [1.2, 3.6], **WF, use=("office", "library", "office", "hall")[i % 4]); c.put(g, X(x1 + 2.4), 22.30)
    b.sweep([(14.75, 87.5), (-30.6, 87.5)], B3, LB, z=23.30, lod=ALL, bevel=0, tint=TL)
    with b.at(-35.4, 87.18, 0, rot=-90) as p:
        p.letters("Hugh F. MacMillan", .27, "aluminium", x=1.44, z=12.76, y=-.02, width=2.80); p.letters("Law Library", .27, "aluminium", x=.90, z=12.36, y=-.02, width=1.72)
        p.box(2.42, 2.66, -.30, 0, 12.0, 12.24, BZ, skip="B", lod=FINE); p.mark("light", 2.54, -.2, 12.0, light="wall")
    # white bays of two storeys over a row of piers
    zb, zt = 12.45, 20.83; bay = [((-22.33, 88.8), (-30.6, 88.8), (-30.6, 87.5)), ((14.6, 90.1), (-22.33, 90.1), (-22.33, 88.8))]
    for path, W, side, x0 in ((bay[0], ((-29.73, 1.05), (-25.95, 1.08), (-23.05, .95)), .46, -22.33), (bay[1], ((-21.58, 1.02), (-18.6, 1.1), (-14.6, 1.1), (-10.6, 2.3), (-6.55, 1.1), (-2.35, 1.1), (1.9, 2.3), (6.1, 1.1), (10.2, 1.1), (13.5, 1.0)), .65, 14.6)):
        v = b.walls(list(path), z1=zt, z0=zb, mat=PW, closed=False, name="white bay")
        for z0, h, r in ((17.03, 2.82, 0), (13.32, 2.88, 1)):
            for i, (x, k) in enumerate(W): v[0].put(Front(k, h, [k / 2] if k > 2 else (), [h * .78], **{**WF, "m": .06}, use=("library", "office", "hall", "library", "classroom")[(i + r * 2) % 5]), x0 - x, z0)
            v[1].put(Front(.88 if side < .5 else .68, h, (), [h * .78], **{**WF, "m": .06}, use="library"), v[1].L - .5 if side < .5 else side, z0)
        cuts = [x0 - (W[i][0] + W[i + 1][0]) / 2 for i in range(len(W) - 1)]; seams(v[0], cuts, (13.27, 16.25, 16.98, 20.5), (zb, zt)); seams(v[1], zs=(13.27, 16.25, 16.98, 20.5))
        q = [path[0], path[1], (path[1][0], 87.5), (path[0][0], 87.5)]; flat(b, Polygon(q), 20.56, RM); flat(b, Polygon(q), zb, PW, up=False); i_ = [(path[0][0], path[0][1] - .25), (path[1][0] + .25, path[1][1] - .25), (path[2][0] + .25, path[2][1])]
        for m in range(2): o_, r_ = path[m], path[m + 1]; b.poly([(*o_, zt), (*r_, zt), (*i_[m + 1], zt), (*i_[m], zt)], PW); b.quad((*i_[m + 1], 20.56), (*i_[m], 20.56), (*i_[m], zt), (*i_[m + 1], zt), PW)
    PX = [-22.08 + (14.35 + 22.08) / 6 * i for i in range(7)]
    for x, y, z in ((-29.85, 90.45, 12.75), *((x, 90.09, zb + .01) for x in PX)): b.box(x - .25, x + .25, 87.45, y, 8.3, z, LG, tint=LT_, skip="FD" if z > 12.6 else "FTD", lod=ALL, collide=True, bevel=0)
    for i, x in enumerate([-26.0, *[(p + q) / 2 for p, q in zip(PX, PX[1:])]]):                      # wall behind the piers
        c.put(Front(3.9, 1.5, [1.0, 1.95, 2.9], **WF, use=("office", "library", "hall")[i % 3]), X(x), 10.75)
    # east part with the stair tower
    E = b.walls([(22.0, 75.9), (33.7, 75.9), (33.7, 88.3), (28.95, 88.3), (28.95, 89.7), (20.07, 89.7)], z1=LT, z0=8.6, mat=LG, tint=LT_, closed=False, name="library east")
    for u in (5.0, 8.6): [E[0].put(Front(2.3, z1 - z0, [1.15], **WF, use=s_), u, z0) for z0, z1, s_ in ((14.6, 15.90, "office"), (17.9, 19.24, "library"), (21.93, 23.30, "office"))]
    for (z0, z1, vs), s_ in zip(ROWS, ("hall", "office", "library", "office")): E[2].put(Front(2.4, z1 - z0, [1.2], [(z1 - z0) * .5], **WF, use=s_), 2.7, z0)                  # the only glass of the east and north side in the photographs of 2024: a strip near the corner
    for g, us in ((E[0], (3.3, 6.8)), (E[1], np.arange(1, 6) * E[1].L / 6), (E[2], (1.35, 4.05)), (E[3], ()), (E[4], np.arange(1, 6) * E[4].L / 6)): seams(g, us, SEAM, (9.6, LT))
    E[0].put(Door(1.9, 2.4, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service"), 8.6, 10.05); E[1].put(Front(3.4, 1.4, [1.13, 2.27], **WF, use="office"), 4.0, 11.0)
    S = [(20.07, 89.7), (20.07, 95.0), (14.75, 95.0), (14.75, 87.5)]; v = b.walls(S, z1=28.0, z0=8.6, mat=PW, closed=False, name="stair tower")
    for i, (z0, z1, vs) in enumerate(((9.99, 12.54, (10.80, 11.85)), *ROWS[1:], (23.57, 27.30, (24.70, 25.95)))):      # white frames round the stair, five and four lights wide
        v[0].put(Front(1.6, z1 - z0, [.8], [q - z0 for q in vs[-1:]], **WF, use="stair"), 4.4, z0)
        v[2].put(Front(4.72, z1 - z0, [.86, 2.0, 3.14, 4.28], [q - z0 for q in vs], **WF, use="stair"), 2.54, z0); v[1].put(Front(4.88, z1 - z0, [1.30, 2.44, 3.58], [q - z0 for q in vs], **WF, use="stair", doors={1: Leaf("g", (), handle="pull")} if i == 0 else None), 2.66, z0)
    z = 9.985; q = [(16.3, 95.0, z), (18.9, 95.0, z), (18.9, 97.0, z), (16.3, 97.0, z)]; b.quad(*q, "walk_concrete", lod=MID); b.collide_quad(*q); skirt(b, [(16.3, 95.0), (18.9, 95.0), (18.9, 97.0), (16.3, 97.0), (16.3, 95.0)][1:], z, .4, lod=MID)
    [b.sweep([(20.07, 95.0), (14.75, 95.0), (14.75, 90.2)], B3, LB, z=z, lod=MID, bevel=0, tint=TL) for z in BANDS]; b.walls([(14.75, 87.5), (20.07, 87.5), (20.07, 89.7)], z1=28.0, z0=24.7, mat=PW, closed=False, name="stair tower south", collide=False); rim(b, [*S[:3], (14.75, 87.5), (20.07, 87.5)][1:], 27.7, 28.0, .25, PW, RM)
    q = [LP(2.83, 2.9), LP(6.9, 6.5), (22.0, 75.9), (20.0, 75.9), ap(A[-1])]; b.poly([(*v, 24.845) for v in (q if Polygon(q).exterior.is_ccw else q[::-1])], RM)      # wedge of roof between the link and the curved front
    for P, Q in ((q[4], q[3]), (q[3], q[2])): b.quad((*P, 24.84), (*Q, 24.84), (*Q, LT), (*P, LT), PW)      # above it the parapet of the library shows its outer face
    # roof, two penthouses, equipment
    rim(b, [*(ap(a) for a in A), (20.0, 75.9), (33.7, 75.9), (33.7, 88.3), (28.95, 88.3), (28.95, 89.7), (20.07, 89.7), (20.07, 87.5), (-35.4, 87.5), (-35.4, 83.74), (-42.5, 83.74), (-42.62, 82.0)], LR, LT, .30, PW, RM)
    for x0, x1, y0, y1 in ((-35.38, -7.7, 78.6, 87.25), (13.4, 34.0 - .35, 78.9, 87.25)):
        R = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; q = b.walls(R, z1=30.24, z0=24.7, mat=LG, tint=LT_, name="library penthouse", collide=False); [seams(g, np.arange(2.45, g.L - .5, 2.45), (26.6, 28.4), (24.9, 30.1)) for g in q]
        if x0 < 0: rim(b, R, 29.95, 30.24, .35, PW, RM); q.front.put(Door(1.0, 2.1, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", mark=False, reader=False), 24.0, 24.9)
        else:                                                                                      # west half roofed, east half an open pit for the cooling tower (lidar, 2025 photograph)
            H, D = [(22.3, 80.3), (33.0, 80.3), (33.0, 85.6), (22.3, 85.6)], [(x0 + .35, y0 + .35), (21.95, y0 + .35), (21.95, y1 - .35), (x0 + .35, y1 - .35)]; q.front.put(Window(3.2, 2.4, Louver()), 13.0, 26.6)
            flat(b, Polygon(R).difference(Polygon(H)).difference(Polygon(D)), 30.24, PW, lod=MID); flat(b, Polygon(D), 29.95, RM, lod=MID); drop(b, D, 29.95, 30.24, PW, lod=MID); drop(b, H, 24.9, 30.24, LG, tint=LT_, lod=MID); flat(b, Polygon(H), 24.9, RM, lod=MID)
            flat(b, Polygon(R).difference(Polygon(H)), 30.24, RM, lod=FAR); flat(b, Polygon(H), 30.2, "roof_metal_dark", lod=FAR)
    b.note("Library: curved front measured in a solved photograph (5 to 10 cm); north side from one photograph and the lidar (0.3 m), size of its windows 0.1 m"); b.note("Library: windows of the south side of the part east of the link, and the wall behind the piers are guesses in the style of the rest")


def ground_floor(b):
    """What the photographs show although a rule of docs/buildings/GROUND_FLOOR.md says otherwise."""
    for x in (-5.2, 5.2): b.foot_ok(7, "the band of the parapet runs on freely past its last block (012.jpg, 009.jpg)", x=x, y=1.1, r=2.4)
    b.foot_ok(4, "glass of the court storey stands on a kerb 0.17 m high (009.jpg, w_plaza.jpg)", x=-3, y=YG, r=24); b.foot_ok(4, "windows of the link reach down to the paving (w_plaza.jpg)", x=13.5, y=64, r=5)
    b.foot_ok(4, "west end of the library: glass down to the mulch (002.jpg)", x=-38, y=76, r=9); b.foot_ok(4, "glass of the stair tower begins at the ground (w_north.jpg)", x=17, y=93, r=5); b.foot_ok(4, "the canopy stands before the glass over the door (w_directions.jpg)", x=38.2, y=35.2, r=9)
    b.foot_ok(7, "inner side of the wall beside the ramp: the ground meant here lies under the ramp", x=-44.2, y=42, r=22); [b.foot_ok(7, "inner side of the parapet of the stair: the ground meant here lies under the stair", x=k * 8, y=2.45, r=3) for k in (1, -1)]
    b.foot_ok(8, "the wall beside the ramp follows its slope (001.jpg, w_framed.jpg)", x=-43, y=42, r=22)
    for k in (11, 12): b.foot_ok(k, "entrance at the end of the raised walk along the library, which begins at the big stair of the plaza (w_plaza.jpg, w_hero.jpg)", x=8.9, y=69.5, r=2)
    b.foot_ok(4, "lower storey of the library under the walk: glass down to a low kerb behind the planting (w_plaza.jpg)", x=-12.9, y=73, r=12); b.foot_ok(11, "door of the glazed lobby, known from the lidar only: the path rises 5 cm along it", x=25.7, y=73.4, r=1.5)
    b.foot_ok(7, "foot of a round column on the bricks of the court, which lie 10 cm above the drawn ground", x=7.55, y=8.55, r=1); b.foot_ok(4, "strip of windows at the corner of the library's east part: its lowest pane begins at the floor like that of the stair tower beside it (aerial of 2024)", x=31, y=88.3, r=3)
    b.foot_ok(12, "way out of the stair onto a slab in the lawn: neither the photograph w_north.jpg nor the lidar shows a path", x=18, y=95, r=2.5)
    b.foot_ok(11, "terrace: its stairs are on the south side, 60 m round the hall", x=24.9, y=57, r=2); b.foot_ok(12, "terrace: its stairs are on the south side, 60 m round the hall", x=24.9, y=57, r=2)


def build():
    b = Building("gambrell", "Gambrell Hall and MacMillan Law Library", osm=["way/51300212"], origin=(385.40, -139.604), angle=.85, floors=(6.35, 9.95, 13.46, 17.4, 21.0)); b.thrift = "far"
    hall(b); e, w, n = terrace(b); courts(b); globes(b); east(b, e[2], e[3]); names(b, w, n); roofs(b); link(b); library(b); ground_floor(b)
    return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 1800), check="--check" in sys.argv)
