"""Michael C. Carlos Museum (Michael Graves 1993) on the south-east side of the Quad. OSM way/51284602, with the flat link to Carlos Hall.

Frame: x runs to the right (south-west) along the Quad front, y into the building (south-east), z = world height. The building is symmetrical about x = AX; `d` below is the
distance from that axis, `s` the side: -1 north-east (left on the Quad), 1 south-west. Roof, eaves, terrace and all stairs from the 2018 lidar; the rest from photographs solved
together with it (poses/carlos-museum.json): 1-3 cm on the Quad front, about 5 cm on the plaza front. Everything hangs on pink bands with upper edges at 7.40, 5.20, 3.00 and 0.80;
two rows of slabs lie between them. People walk through both corner pavilions, up the two long stairs to the terrace over the entrance, and down the pergola stair to the plaza."""
import json, os, sys, zlib
from contextlib import contextmanager
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from kit import *
from kit.classical import _glyphs
from kit.mesh import earcut2, prism_mesh, unit
from kit.walls import Facade

NAMES = {m["name"] for m in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "materials.json"), encoding="utf8"))}
first = lambda *n: next(q for q in n if q in NAMES)
W, ST, PK, SC = first("marble_panel_calm", "marble_panel"), "stone_panel", first("marble_etowah", "marble_pink"), "step_concrete"          # white marble slabs, warm grey stone slabs, pink bands
TE, CO, PL, GU, SS, CAP = "paint_teal", "concrete_stained", first("stucco_ivory", "stucco_white"), "paint_cream", "aluminium", "marble_plain"  # window metal, cast slabs, plaster, gutters, handrails, copings
TR, FL, TB, DK = "step_stone", "paver_pale", first("wood_silver", "step_concrete"), "paint_charcoal"      # treads of the long stairs, floor slabs, pergola timber, dark metal
SHADE = first("stucco_taupe", "stucco_grey")                                                                # plaster of the recess that never sees the sky
COL = "stucco_smooth"                                                                                 # round columns of the terrace, cleaner than the slabs they carry
TT, CT = 128, 235                                                                                  # tint of the teal metal
TI, TITINT, TP = "roof_tile_pale", 128, "roof_tpo"                                                     # barrel tiles laid anew in 2024-25 (pale salmon from above), white sheet of the link

AX = .75; X = lambda d: AX + d
YW, YP, YR, YS, YB = -5.565, -8.13, -2.90, -7.615, -10.26       # Quad side: main wall, pavilions (front, back), parapet of the stairs, entrance block
PI, PO, MX, BH = 15.56, 20.78, 16.65, 4.21                      # pavilions (inner and outer wall), main block, entrance block: distances from the axis
YM, YV, WX, YC, BX = 10.97, 19.50, 8.44, 21.43, 4.16            # plaza side: main wall, wing (end, half width), centre bay (front, half width)
SOFFIT, TOP, EAVE = 11.18, 10.89, 11.49                         # underside of the eaves, upper edge of the marble, tiles at the eave
BANDS = (7.40, 5.20, 3.00, .80); BT, ROW, SLAB, PS = .265, .9675, 1.7095, .8545  # upper edges of the bands, their height, height of a row, lengths of white and pink slabs
FLOOR, TERR, HALL, PLAZA = .83, 7.38, .56, -3.25                # floors: entrance, terrace, pavilions, plaza
YT, WELL = .34, 2.17                                            # thickness of the walls along the stairs; upper end of the stairs in the terrace
BQ, BP = .745, (-2.975, -3.04)                                  # base courses: top of the proud part on the Quad; on the plaza top of the pink stone and of its proud part
TUN = (2.875, .214)                                             # triangular tunnel: half width at the floor, height of the apex
rake = lambda d: 7.135 - (d - BH) / 2                           # top of the walls along the stairs
QUAD, REAR = "NF NI MAIN SI SF SO SR NR NO".split(), "MS RS WS WE WN RN MN".split()


# ---------------------------------------------------------------------------------------------- stone, slab by slab
GRID = {PK: (1.90, .98, 0.0), W: (1.75, .9733, .5), ST: (1.75, .9733, .5), CAP: (1.75, .9733, .5)}  # cells of the patterns: length, height, shift of every other row


def cut(mat, key):
    """Lower left corner of one cell of the pattern and a shade: every slab is cut from another place of the quarry."""
    a, c, s = GRID[mat]; h = zlib.crc32(repr(key).encode()); r = h % 10
    return np.array([(h // 10 % 10 + (r % 2) * s) * a, r * c]) + .015, 114 + h // 100 % 29


def piece(p, Q, mat=PK, key=0, lod=MID, tint=0):
    """One slab: corners counter-clockwise from outside, its own cut, the long side along the veins."""
    Q = np.asarray(Q, float); R = np.roll(Q, -1, 0); n = unit(np.cross(Q, R).sum(0)); u = unit(Q[1] - Q[0]); v = np.cross(n, u); a = np.c_[(Q - Q[0]) @ u, (Q - Q[0]) @ v]
    if np.ptp(a[:, 1]) > np.ptp(a[:, 0]): a = np.c_[a[:, 1], -a[:, 0]]
    a -= a.min(0); o, t = cut(mat, key); k = min(1.0, *((np.array(GRID[mat][:2]) - .03) / np.maximum(a.max(0), 1e-6))); p.poly(Q, mat, uv=a * k + o - p._uv, tint=t + tint, lod=lod)


class Tri(Void):
    """The triangular portal: its wall is cut exactly (Slabs below), only the far stage uses the rectangular cut of the kit."""
    def _build(self, p, mat):
        keep = p._levels; p._levels = (2,)
        try: super()._build(p, mat)
        finally: p._levels = keep


def tunnel(h):
    """The triangle between the floor of the plaza and h above it, cut off flat where a ceiling is lower than its apex."""
    a, c = TUN[0], TUN[0] * (1 - h / (TUN[1] - PLAZA)); return Tri(2 * a, h, shape=[(-a, 0), (a, 0), (c, h), (-c, h)] if c > 1e-6 else [(-a, 0), (a, 0), (0, h)], depth=0, segs=(1, 1, 1))


def _ring(P):
    z = P[:, 1]; lo, hi = z.min(), z.max()
    if (np.minimum(z - lo, hi - z) > 1e-9).any(): return P
    a, b = P[z - lo < 1e-9], P[hi - z < 1e-9]; return np.r_[a[np.argsort(a[:, 0])], b[np.argsort(-b[:, 0])]]


def _parts(g): return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 1e-6]


class Slabs(Facade):
    """A wall whose joints fall where the photographs show them.
    fields: [(u0, u1, rows)], rows: [(z0, z1, height of a row, number of the lowest row, u of a joint in the even rows, length of a slab)], a negative height = one row of
    upright slabs, L wide; pink: joints of the pink courses;
    let: pieces of pink stone let into the wall flush, (u0, u1, z0, z1)."""
    live = None; keys = {}; shade = 0
    def build(self, l):
        self.live = l
        try: super().build(l)
        finally: self.live = None
    @contextmanager
    def on(self, u=0.0, z=0.0, y=0.0):
        with super().on(u, z, y) as p: yield _Skin(p, self) if self.live in (0, 1) and not u and not z and not y else p

    def slab_at(self, c):
        """The pink slab under a point of the wall: (key, u0, z0, width, height)."""
        for k, (a, b, z0, z1) in enumerate(self.let):
            if a < c[0] < b and z0 < c[1] < z1: return self.keys.get(k, ("let", k)), a, z0, b - a, z1 - z0
        j = np.r_[0.0, [q for q in self.pink if 0 < q < self.L], self.L]; i = int(np.clip(np.searchsorted(j, c[0]) - 1, 0, len(j) - 2)); t = min((t for t in BANDS if t > c[1]), default=BANDS[0]); return (t, i), j[i], t - BT, j[i + 1] - j[i], BT

    def lay(self, P, mat):
        """Place in the pattern for a piece of the surface, or None for the natural one."""
        c = P.mean(0)
        if mat == PK:
            if self.live: return np.c_[P[:, 0], (P[:, 1] - P[:, 1].min()) + .98 * (int(abs(c[1]) * 3) % 5) + .2]
            k, a, z0, w, h = self.slab_at(c); q = P - [a, z0]; return cut(PK, (self.run.name, self.i, *k))[0] + (np.c_[q[:, 1], w - q[:, 0]] if h > w else q)
        if mat in (W, ST):
            for a, b, rows in self.fields:
                if a <= c[0] <= b:
                    for z0, z1, h, r, u, L in rows:
                        if z0 - 1e-3 <= c[1] <= z1 + 1e-3: return np.c_[(P[:, 0] - u) * 1.75 / L, ((P[:, 1] - z0) / h + r) * .9733] if h > 0 else np.c_[(P[:, 1] - z0) / -h * 1.75 + (np.floor((c[0] - u) / L) % 2) * .875, (P[:, 0] - u) * .9733 / L]

    def surface(self, l, only=None, soft=False):
        walk = only is not None  # the collision mesh asks for the passages only
        if l == 2 and not walk: only = lambda o: not isinstance(o, Void) or isinstance(o, Tri)  # passages are closed and painted dark in the far stage
        tri = [Polygon([(o["u"] + x, o["v"] + z) for x, z in o["op"].outline(0)]) for o in self.ops if isinstance(o["op"], Tri)]
        src = super().surface(l, lambda o: not isinstance(o, Tri) and (only is None or only(o)), soft); let = [box(a, c, b, d) for a, b, c, d in self.let] if l < 2 else []; gone = unary_union(let + tri); out = []; mine = [[] for _ in let]
        for P, T, m, t in src:
            g = Polygon(_ring(P))
            if m in (W, ST):
                [mine[k].extend(_parts(g & q)) for k, q in enumerate(let)]; g = g - gone if let or tri else g
                if l == 0:
                    for a, b, rows in self.fields:
                        for r in rows:
                            q = box(a, r[0], b, r[1]); C = [q] if r[2] > 0 else [box(r[4] + k * r[5], r[0], r[4] + (k + 1) * r[5], r[1]) & q for k in range(int((max(a, 0) - r[4]) // r[5]), int((min(b, self.L) - r[4]) // r[5]) + 1)]
                            for c in C: out += [(h, m, t) for h in _parts(g & c)]
                            g = g - q
                out += [(h, m, t) for h in _parts(g)]
            elif m == PK and l == 0:
                j = [-99.0, *self.pink, 99.0]; g = g - unary_union(tri) if tri else g
                for a, c in zip(j[:-1], j[1:]): out += [(h, m, "slab") for h in _parts(g & box(a, -99, c, 99))]
            else: out += [(h, m, t) for h in _parts(g - gone if tri else g)]
        for q in mine: out += [(h, PK, "slab") for h in _parts(unary_union(q))]
        if l: out = self._melt(out, l == 2)
        else: V = np.unique(np.round(np.vstack([np.array(r.coords) for g, *_ in out for r in (g.exterior, *g.interiors)]), 6), axis=0)
        for g, m, t in out:
            R = [np.array(r.coords)[:-1] for r in (g.exterior, *g.interiors)]; R[0] = R[0] if g.exterior.is_ccw else R[0][::-1]
            if l == 0: R = [self._node(r, V) for r in R]
            P = np.vstack(R); t = cut(PK, (self.run.name, self.i, *self.slab_at(P.mean(0))[0]))[1] if t == "slab" and l == 0 else None if t == "slab" else t; yield P, earcut2(R), m, max(0, (128 if t is None else t) - self.shade) if self.shade and m in (W, ST, PK) else t

    @staticmethod
    def _melt(out, one):
        """Far and middle stage: neighbours of one stone joined, so that they need as few triangles as possible; one: a single stone for the whole wall."""
        G = {}; best = max({m for _, m, _ in out}, key=lambda q: sum(g.area for g, m, _ in out if m == q)) if out else None
        for g, m, _ in out: G.setdefault(best if one else m, []).append(g)
        G = {m: unary_union(q) for m, q in G.items()}; hull = unary_union(list(G.values()))
        return [(h, m, None) for m, q in G.items() for h in _parts((q if len(G) < 2 else q.buffer(.004, join_style=2) & hull).simplify(1e-4))]

    @staticmethod
    def _node(r, V):
        """Ring with the corners of its neighbours added, so that no cracks open between the slabs."""
        o = []
        for a, b in zip(r, np.roll(r, -1, 0)):
            d = b - a; L = np.hypot(*d); o.append(a)
            if L < 2e-3: continue
            q = V - a; t = q @ d / L; h = np.abs(q @ [-d[1], d[0]]) / L; t = np.unique(np.round(t[(h < 2e-5) & (t > 1e-3) & (t < L - 1e-3)], 5)); o += [a + d * s / L for s in t]
        return np.array(o)


class _Skin:
    """Stands in for the drawing frame while a wall builds its surface: the flat stone gets its own layout, everything else passes through."""
    def __init__(self, p, f): self.p, self.f = p, f
    def __getattr__(self, k): return getattr(self.p, k)
    def emit(self, xyz, T, N, uv, mat, tint=None, seed=None, lod=ALL):
        q = self.f.lay(np.asarray(uv, float), mat); return self.p.emit(xyz, T, N, uv if q is None else q, mat, tint, seed, lod, uv_done=q is not None)


def storeys(u, L=SLAB, rear=False, foot=None, tall=1.1617):
    """Rows of the building: two between the bands, three above the uppermost one; u = a joint of the row directly below a band."""
    r = [(BANDS[0], 13, tall, 0, u, L)] + [(b, a - BT, ROW, 1, u, L) for a, b in zip(BANDS[:-1], BANDS[1:])]
    return r + [(BANDS[-1] - BT - 4 * ROW, BANDS[-1] - BT, ROW, 1, u, L)] if rear else r


def slabs(f, *fields, pink=()):
    f.__class__ = Slabs; f.fields = [q if len(q) == 3 else (-99, 99, q[0]) for q in fields]; f.pink = sorted(q for q in pink if .06 < q < f.L - .06); f.let = []; return f


def course(f, u0, u1, z0, z1, out, e0=0, e1=0, deep=0.0, lod=FINE):
    """Pink slabs standing `out` proud between u0 and u1: base course, cap. e0, e1: 1 = runs round an outer corner, -1 = into an inner one, 0 = ends with a face. deep: how far the top reaches back."""
    a, c = u0 - e0 * out, u1 + e1 * out; j = [a] + [u for u in f.pink if a + .1 < u < c - .1] + [c]
    with f.on() as p:
        for s, t in zip(j[:-1], j[1:]): piece(p, [(s, -out, z0), (t, -out, z0), (t, -out, z1), (s, -out, z1)], PK, (f.run.name, f.i, "c", round(s, 1), round(z1, 1)), FINE)
        if 1 in lod: p.quad((a, -out, z0), (c, -out, z0), (c, -out, z1), (a, -out, z1), PK, lod=(1,))
        p.quad((a, -out, z1), (c, -out, z1), (u1 - e1 * deep, deep, z1), (u0 + e0 * deep, deep, z1), PK, uv=np.array([(a, 0), (c, 0), (u1, out + deep), (u0, out + deep)]) + [0, .3], lod=lod)
        if not e0: p.quad((u0, 0, z0), (u0, -out, z0), (u0, -out, z1), (u0, 0, z1), PK, lod=FINE)
        if not e1: p.quad((u1, -out, z0), (u1, 0, z0), (u1, 0, z1), (u1, -out, z1), PK, lod=FINE)


def strips(f, u0, u1, *tops, h=BT, out=.02, mat=PK):
    """The pink bands in the far stage: strips a little in front of the wall (the kit leaves bands under half a metre away there)."""
    with f.on() as p: [p.quad((u0, -out, t - h), (u1, -out, t - h), (u1, -out, t), (u0, -out, t), mat, lod=FAR) for t in tops]


def lining(p, x0, x1, zs, z1, y0, y1, mat=PK, key=0, mats=None):
    """Jambs and head of a passage in slabs, from y0 to y1 behind the wall face; zs: joints from the floor up, z1: height of the head (None: no head)."""
    z = [*zs, z1] if z1 is not None else list(zs)
    for k, (a, c) in enumerate(zip(z[:-1], z[1:])):
        m = mats[k] if mats else mat
        piece(p, [(x0, y0, a), (x0, y1, a), (x0, y1, c), (x0, y0, c)], m, (key, k, 0), FINE); piece(p, [(x1, y1, a), (x1, y0, a), (x1, y0, c), (x1, y1, c)], m, (key, k, 1), FINE)
    p.quad((x0, y0, z[0]), (x0, y1, z[0]), (x0, y1, z[-1]), (x0, y0, z[-1]), mat, lod=(1,)); p.quad((x1, y1, z[0]), (x1, y0, z[0]), (x1, y0, z[-1]), (x1, y1, z[-1]), mat, lod=(1,))
    if z1 is not None:
        m = (x0 + x1) / 2; p.quad((x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1), mat, lod=(1,))
        for k, (a, c) in enumerate(((x0, m), (m, x1))): piece(p, [(a, y1, z1), (c, y1, z1), (c, y0, z1), (a, y0, z1)], mat, (key, "h", k), FINE)


def portal(f, u, z1, w, deep, *, frame=.31, foot=None, walk=True, top=None, joints=(1.43, 2.39), far=True, low=HALL - .01):
    """An opening without doors in a pink frame: the cut, the frame let into the wall, the lining. z1: height of the head."""
    a = w / 2; z0 = low; f.put(Void(w, z1 - z0, walk, depth=0), u, z0); z = [f.z0 if foot is None else foot, *joints, z1]
    for c, d in zip(z[:-1], z[1:]): f.let += [(u - a - frame, u - a, c, d), (u + a, u + a + frame, c, d)]
    f.let += [(u - a - frame, u, z1, top or z1 + frame), (u, u + a + frame, z1, top or z1 + frame)]
    if deep:
        with f.on(u) as p: lining(p, -a, a, [z0, *joints], z1, 0, deep, key=(f.run.name, f.i, round(u, 1)))
    if far:
        with f.on(u) as p: p.quad((-a, -.08, z0), (a, -.08, z0), (a, -.08, z1), (-a, -.08, z1), "concrete_formed", tint=10, lod=FAR)  # not black: near by one sees the paving inside


def run(b, s, pts, z1, **kw):
    """Walls along points (d, y) on the side s of the axis, given for s = 1 and counter-clockwise there; the sides come back in the given order."""
    P = [(X(s * d), y) for d, y in pts]; w = b.walls(P if s > 0 else P[::-1], z1=z1, closed=False, shadow=False, **kw); return w, (w.sides if s > 0 else w.sides[::-1])


# ---------------------------------------------------------------------------------------------- windows
bars = dict(frame=.055, mat=TE, glass="glass_dark", use="hall")
BIG = Window(2.34, 3.475, Fixed(2, 3, stile=.03, muntin=.05), depth=.22, **bars)
TALL = Window(1.154, 3.475, Fixed(1, 3, stile=.03, muntin=.05), depth=.18, **bars)
SQ = Window(1.276, 1.29, Fixed(2, 2, stile=.025, muntin=.045), depth=.17, reveal=PK, lod2=False, **bars)
FOUR = Window(1.288, 1.29, Fixed(2, 2, stile=.025, muntin=.045), depth=.17, lod2=False, **bars)
def seal(d):
    """A dark strip behind the gap between the two leaves of a door: nobody looks through it into the house."""
    L = next(v for v in d.lights.values() if hasattr(v, "leaf") and v.n > 1); put = L.fine
    def fine(p, x0, x1, z0, z1, y, c): put(p, x0, x1, z0, z1, y, c); m = (x0 + x1) / 2; p.quad((m - .02, y + .012, z0), (m + .02, y + .012, z0), (m + .02, y + .012, z1), (m - .02, y + .012, z1), "shadow_void", lod=FINE)
    L.fine = fine; return d


GD = seal(Door(1.336, 2.98, leaves=2, leaf=Leaf("g", (), stile=.085, kick=.12, muntins=(2, 5), handle=None, hardware=False), frame=.05, muntin=.035, mat=TE, glass="glass_dark", depth=.24, use="hall", reveal=PK, reader=False, mark=False))


def framed(f, op, u, v, half, out, head, block=(4.935, 5.20)):
    """A window with its pink frame: jambs and head flush with the wall, the sill block 4.5 cm proud in front of the band."""
    f.put(op, u, v, tint=TT); z1 = v + op.h; f.let += [(u - out, u - half, v, z1), (u + half, u + out, v, z1), (u - out, u + out, z1, head)]
    if block:
        c, z, d, k = out, block, .045, (f.run.name, f.i, round(u, 1), "sill")
        with f.on(u) as p:
            piece(p, [(-c, -d, z[0]), (c, -d, z[0]), (c, -d, z[1]), (-c, -d, z[1])], PK, k, FINE); piece(p, [(-c, -d, z[1]), (c, -d, z[1]), (c, .02, z[1]), (-c, .02, z[1])], PK, k, FINE); piece(p, [(-c, 0, z[0]), (c, 0, z[0]), (c, -d, z[0]), (-c, -d, z[0])], PK, k, FINE)
            p.quad((-c, 0, z[0]), (-c, -d, z[0]), (-c, -d, z[1]), (-c, 0, z[1]), PK, lod=FINE); p.quad((c, -d, z[0]), (c, 0, z[0]), (c, 0, z[1]), (c, -d, z[1]), PK, lod=FINE)


def ring(f, u, z=9.15, r=1.33, w=.017, tint=115):
    """Circle cut into the marble of the pavilions, shaded like a groove: the outer flank looks toward the middle, the inner one away from it. Grey paint, because the marble draws its own joints."""
    n = 240 if f.i == 0 else 120; t = np.linspace(0, 2 * np.pi, n + 1); c, s = np.cos(t), np.sin(t); y = np.full(n + 1, -.003); i = np.arange(n); j = i + n + 1; I = np.r_[np.c_[i, i + 1, j + 1], np.c_[i, j + 1, j]]     # f.i == 0: the pavilion beside Carlos Hall, which the film shows from near
    with f.on(u, z) as p:
        for a, b, k in ((r, r - w / 2, -1), (r - w / 2, r - w, 1)): p.emit(np.r_[np.c_[c * a, y, s * a], np.c_[c * b, y, s * b]], I, np.tile(np.c_[k * c, y * 0 - 1, k * s], (2, 1)), np.c_[np.tile(t * r, 2), np.repeat([0, w / 2], n + 1)], "paint_grey", tint=tint, lod=FINE)


# ---------------------------------------------------------------------------------------------- the house
def hull(b):
    """Main block with its two pavilions and the wing toward the plaza: one run of walls."""
    ring_ = [(X(-PO), YP), (X(-PI), YP), (X(-PI), YW), (X(PI), YW), (X(PI), YP), (X(PO), YP), (X(PO), YR), (X(MX), YR), (X(MX), YM), (X(WX), YM), (X(WX), YV), (X(-WX), YV), (X(-WX), YM), (X(-MX), YM), (X(-MX), YR), (X(-PO), YR)]
    w = b.walls(ring_, z1=SOFFIT, mat=ST, name="main"); F = dict(zip("NF NI MAIN SI SF SO SR MS RS WS WE WN RN MN NR NO".split(), w)); u = lambda f, d: f.u_of(X(d), f.a[1])
    z = [.80] + [q for t in BANDS[::-1][1:] for q in (t - BT, t)] + [TOP]
    for k in QUAD:
        for a, c in zip(z[0::2], z[1::2]): F[k].zone(a, c, W)
    for t in BANDS: w.zone(t - BT, t, PK)
    for k, f in F.items(): f.zone(TOP, 12, PL); f.zone(-9, .80 if k in QUAD else BP[0], PK)
    m = F["MAIN"]; mid = u(m, 0); slabs(m, (-99, mid, storeys(u(m, -9.805))), (mid, 99, storeys(u(m, 9.805))), pink=[u(m, s * (8.53 + PS * n)) for s in (-1, 1) for n in range(-6, 9)])
    for k, f in F.items():
        if k == "MAIN": continue
        c = f.L / 2; L = {"NF": 1.35, "SF": 1.35}.get(k, f.L / max(1, round(f.L / (1.33 if k in QUAD else 1.6)))); slabs(f, (storeys(c, L, k in REAR),), pink=[c + PS * (n + .5) for n in range(-12, 12)])
    for s in (-1, 1):
        for d in (6.43, 9.84, 13.27): m.put(BIG, u(m, s * d), BANDS[0], tint=TT)
        for d in (9.84, 13.27): framed(m, SQ, u(m, s * d), BANDS[1], .638, .923, 6.75)
        q = "N" if s < 0 else "S"
        for k, c in ((q + "F", u(F[q + "F"], s * 18.17)), (q + "O", F[q + "O"].u_of(0, -5.515))): framed(F[k], SQ, c, BANDS[1], .638, .923, 6.75); ring(F[k], c)
    c = u(F["NR"], -18.17); framed(F["NR"], SQ, c, BANDS[1], .638, .923, 6.75); ring(F["NR"], c)
    m.put(seal(Door(1.92, 2.48, leaves=2, leaf=Leaf("gg", (.72,), stile=.11, kick=.2, handle="long", hmat=SS), frame=.05, mat=TE, glass="glass_dark", depth=.16, use="lobby", reader=False)), mid, TERR, tint=TT)
    # ---- plaza side
    for k in ("MAIN", "NF", "SF", "RS", "RN"): strips(F[k], 0, F[k].L, *BANDS[:2 if len(k) > 2 or k[0] == "R" else 3])
    for k, s in (("RS", 1), ("RN", -1)):
        f = F[k]
        for d in (9.95, 12.60, 15.25): c = u(f, s * d); f.put(TALL, c, BANDS[0], tint=TT); framed(f, SQ, c, BANDS[1], .627, .926, 6.75); framed(f, GD, c, -3.14, .668, .966, .14, None)
        for a, c, e0, e1 in ([(WX, 9.95 - .966, -1, 0), (9.95 + .966, 12.60 - .966, 0, 0), (12.60 + .966, 15.25 - .966, 0, 0), (15.25 + .966, MX, 0, 1)]):
            p, q = u(f, s * a), u(f, s * c); course(f, min(p, q), max(p, q), f.z0, BP[1], .04, *((e0, e1) if p < q else (e1, e0)))
    e = F["WE"]; e.put(tunnel(TUN[1] - PLAZA), u(e, 0), PLAZA)
    for s in (-1, 1):
        c = u(e, s * 6.31); framed(e, SQ, c, BANDS[1], .636, .914, 6.775)
        e.put(Panel(1.29, 3.132, "sign_dark", .20, reveal=PK, lod2=False), c, -3.28)
        with e.on(c) as p: poster(p, 1.16, -3.18, -.21, "bronze_ochre" if s < 0 else "cloth_red", (("CARLOS", .19, .13, .62), ("MUSEUM", .115, .13, .66)), d=-.185)
        e.let += [(q, r, a, d) for a, d in ((e.z0, -1.90), (-1.90, -.148)) for q, r in ((c - .967, c - .645), (c + .645, c + .967))] + [(c - .967, c + .967, -.148, .168)]
        p, q = sorted((u(e, s * BX), c - s * .967 * (1 if u(e, 1) > u(e, 0) else -1)))
        a0, a1 = sorted((c, u(e, s * WX))); course(e, a0 + (.967 if a0 == c else 0), a1 - (.967 if a1 == c else 0), e.z0, BP[1], .04, *((0, 1) if a0 == c else (1, 0)))
        a0, a1 = sorted((c, u(e, s * BX))); course(e, a0 + (.967 if a0 == c else 0), a1 - (.967 if a1 == c else 0), e.z0, BP[1], .04, *((0, -1) if a0 == c else (-1, 0)))
    for k in ("WS", "WN"): f = F[k]; course(f, 0, f.L, f.z0, BP[1], .04, *((-1, 1) if k == "WS" else (1, -1)))
    # ---- north-east side: four tall windows with small ones below
    n = F["MN"]
    for y in (7.9, 5.1, 2.3, -.5): c = n.u_of(n.a[0], y); n.put(TALL, c, BANDS[0], tint=TT); framed(n, SQ, c, BANDS[1], .638, .923, 6.75)
    return w, F


def pavilion(b, F, s):
    """Corner pavilion: an open room between the walk on the Quad, the long stair and, on the north-east side, the pergola stair."""
    q = "N" if s < 0 else "S"; front, inner, outer, back = (F[q + k] for k in "FIOR"); i0, o0, y0, y1, H, dh = PI + .75, PO - .75, YP + .75, YR - .72, 3.57, .56
    portal(front, front.u_of(X(s * 18.17), YP), 3.326, 2.62, .75); portal(outer, outer.u_of(X(s * PO), -5.515), 3.326, 2.62, .75, walk=False); portal(inner, inner.u_of(X(s * PI), -6.57), 3.31, 1.32, .39)
    if s < 0: portal(back, back.u_of(-17.45, YR), 3.33, 2.30, .72, low=.0)
    for f, c, h, e in ((front, front.u_of(X(s * 18.17), YP), 1.62, (1, 1)), (outer, outer.u_of(X(s * PO), -5.515), 1.62, (1, 1)), (inner, inner.u_of(X(s * PI), YS), 0, None), (back, None, 0, None)):
        if e: course(f, 0, c - h, f.z0, BQ, .045, 1, 0); course(f, c + h, f.L, f.z0, BQ, .045, 0, 1)
    r = inner; a, c = sorted((r.u_of(X(s * PI), YP), r.u_of(X(s * PI), YS))); course(r, a, c, r.z0, BQ, .045, *((1, -1) if a == 0 else (-1, 1)))
    if s < 0: r = back; a, c = sorted((r.u_of(-19.005, YR), r.u_of(X(-PO), YR))); course(r, a, c, r.z0, BQ, .045, *((0, 1) if c > r.L - .01 else (1, 0)))
    # ---- the room
    w, S = run(b, s, [(i0, y0), (i0, y1), (o0, y1), (o0, y0), (i0, y0)], H, z0=HALL - .06, mat=W, name="room" + q, lod=MID)
    for f in S: f.zone(BANDS[2] - BT, BANDS[2], PK); f.zone(-9, .80, PK); c = f.L / 2; slabs(f, (storeys(c, f.L / max(1, round(f.L / 1.35))),), pink=[c + PS * (n + .5) for n in range(-4, 4)])
    for f, c, d, wd, z1 in ((S[3], 18.17, y0, 2.62, 3.326), (S[2], o0, -5.515, 2.62, 3.326)) + (((S[1], 18.20, y1, 2.30, 3.33),) if s < 0 else ()): portal(f, f.u_of(X(s * c), d), z1, wd, 0, foot=HALL - .05, top=H, walk=f is not S[2], far=False)
    f = S[0]; c = f.u_of(X(s * i0), -6.57); f.put(Void(1.49, H - HALL + .01, depth=0), c, HALL - .01)
    with f.on(c) as p:
        z = [HALL - .01, .80, 1.7675, 2.735, 3.0, H]; lining(p, -.745, .745, z, None, 0, .36, key=(q, "door"), mats=[PK, W, W, PK, W])
        for k, (a, d) in enumerate(((-.745, -.66), (.66, .745))): [piece(p, [(a, .36, e), (d, .36, e), (d, .36, g), (a, .36, g)], PK, (q, "leg", k, e)) for e, g in ((HALL - .01, 1.43), (1.43, 2.39), (2.39, 3.31))]
        piece(p, [(-.745, .36, 3.31), (.745, .36, 3.31), (.745, .36, H), (-.745, .36, H)], PK, (q, "head"))
        p.quad((-.745, .36, H), (.745, .36, H), (.745, 0, H), (-.745, 0, H), "stucco_white", lod=MID)   # the ceiling goes on over the depth of this opening
    with b.at(X(s * (i0 + o0) / 2), (y0 + y1) / 2, 0, lod=FINE) as p:
        p.quad((-(o0 - i0) / 2, (y1 - y0) / 2, H), ((o0 - i0) / 2, (y1 - y0) / 2, H), ((o0 - i0) / 2, (y0 - y1) / 2, H), (-(o0 - i0) / 2, (y0 - y1) / 2, H), "stucco_white", lod=(1,)); hx, hy, t, up = (o0 - i0) / 2, (y1 - y0) / 2, .60, H + .10
        p.poly([(-hx, -hy, H), (-hx, hy, H), (hx, hy, H), (hx, -hy, H)], "stucco_white", holes=[[(-t, -t, H), (t, -t, H), (t, t, H), (-t, t, H)]]); p.quad((-t, -t, up), (-t, t, up), (t, t, up), (t, -t, up), "stucco_white")
        for k in range(4):
            with p.at(rot=90 * k): p.quad((-t, t, H), (t, t, H), (t, t, up), (-t, t, up), "stucco_white")
        a = np.radians(np.arange(16) * 22.5); c = np.c_[np.cos(a), np.sin(a)]; p.poly(np.c_[c * .21, np.full(16, up - .055)][::-1], "lamp_glow"); p.mark("light", 0, 0, up - .1, d=(0, 0, -1), light="canopy")
        p.grid(np.stack([np.c_[c * .26, np.full(16, up)][list(range(16)) + [0]], np.c_[c * .26, np.full(16, up - .06)][list(range(16)) + [0]], np.c_[c * .205, np.full(16, up - .06)][list(range(16)) + [0]]], 1)[::-1], DK, sharp_v=[1])
    # ---- floor: concrete slabs laid diagonally, a plain strip along the rear wall
    b.paving.append(np.round(b.campus(ccw([(X(s * PI), YP), (X(s * PO), YP), (X(s * PO), YR), (X(s * PI), YR)])), 2).tolist())
    pave(b, [(X(s * i0), y0), (X(s * o0), y0), (X(s * o0), -4.05), (X(s * i0), -4.05)], HALL, (-17.41 if s < 0 else 2 * AX + 17.41, -4.42), 45); pave(b, [(X(s * i0), -4.05), (X(s * o0), -4.05), (X(s * o0), y1), (X(s * i0), y1)], HALL, None)
    pave(b, [(X(s * 18.17) - 1.31, YP), (X(s * 18.17) + 1.31, YP), (X(s * 18.17) + 1.31, y0), (X(s * 18.17) - 1.31, y0)], HALL, (-17.41 if s < 0 else 2 * AX + 17.41, -4.42), 45); pave(b, [(X(s * o0), -6.825), (X(s * PO), -6.825), (X(s * PO), -4.205), (X(s * o0), -4.205)], HALL, None)
    pave(b, [(X(s * (PI + .39)), -7.315), (X(s * i0), -7.315), (X(s * i0), -5.825), (X(s * (PI + .39)), -5.825)], HALL, None); b.collide_quad(*[(x, y, HALL) for x, y in ccw([(X(s * PI), YP), (X(s * PO), YP), (X(s * PO), y1), (X(s * PI), y1)])])
    # ---- the grid in the outer opening
    with outer.on(outer.u_of(X(s * PO), -5.515)) as p:
        for k in range(-6, 7): p.box(k * .2 - .024, k * .2 + .024, .29, .31, HALL, 3.326, DK, skip="TD", lod=FINE)
        for z in np.arange(HALL + .22, 3.3, .30): p.box(-1.31, 1.31, .272, .29, z, z + .03, DK, skip="LR", lod=FINE)


def ccw(P): P = np.asarray(P, float); return P if (np.roll(P[:, 1], -1) * P[:, 0] - np.roll(P[:, 0], -1) * P[:, 1]).sum() > 0 else P[::-1]


def pave(b, P, z, joint=(0, 0), turn=0, tint=84, mat=None, collide=False, lod=MID):
    """Floor of concrete slabs 0.61 m square; joint: a crossing of joints, turn: how the pattern lies; joint None: one plain slab."""
    P = ccw(P); Q = np.c_[P, np.full(len(P), z)]
    if joint is None: b.poly(Q, mat or "step_concrete", tint=tint, lod=lod)
    else: a = np.radians(turn); q = (P - joint) @ np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]) * (.60 / .61); b.poly(Q, mat or FL, uv=q, tint=tint, lod=lod)
    if collide and len(P) == 4: b.collide_quad(*Q)


# ---------------------------------------------------------------------------------------------- stairs
def flight(p, w, n, rise, run, land=0.0, mat=TR, rmat=None, nose=.03, th=.045, tint=100, rt=60, mid=True):
    """Stairs between two walls: n risers going down toward -y from the edge at y = -land; the treads stand a little over the darker risers.
    mid: risers and treads in the middle stage too, a slope in the far one ("near": nothing there); False: a slope from the middle stage on."""
    a = w / 2; Y = [-land - k * run for k in range(n)]; rmat = rmat or mat
    for k, y in enumerate(Y):
        z, back = -k * rise, (Y[k - 1] if k else 0.0); q = lambda m, y0, z0, y1, z1, t, l: p.quad((-a, y0, z0), (a, y0, z0), (a, y1, z1), (-a, y1, z1), m, tint=t, lod=l)
        q(mat, y - nose, z, back, z, tint, FINE); q(mat, y - nose, z - th, y - nose, z, tint, FINE); q(rmat, y, z - rise, y, z, rt, FINE)
        if mid: q(rmat, y, z - rise, y, z, rt, (1,)); q(mat, y, z, back, z, tint, (1,)) if land or k else None
    far = {True: FAR, False: COARSE}.get(mid)
    if land:
        if far: p.quad((-a, -land, 0), (a, -land, 0), (a, 0, 0), (-a, 0, 0), mat, tint=tint, lod=far)
        p.collide_quad((-a, -land, 0), (a, -land, 0), (a, 0, 0), (-a, 0, 0))
    if far: p.quad((-a, Y[-1], -n * rise), (a, Y[-1], -n * rise), (a, Y[0], 0), (-a, Y[0], 0), mat, tint=tint, lod=far)
    p.collide_quad((-a, Y[-1] - run, -n * rise), (a, Y[-1] - run, -n * rise), (a, Y[0], 0), (-a, Y[0], 0))


def rail(p, path, wall, at=(), r=.023, off=.075):
    """Steel pipe along a wall: points of its centre line; wall: direction to the wall (unit vector in plan); at: points where a bracket with a round plate holds it."""
    p.pipe(path, r, SS, n=(8, 0, 0)); w = np.array([*wall, 0.0])
    for q in at:
        q = np.asarray(q, float); p.pipe([q - [0, 0, r], q + w * off * .55 - [0, 0, .075], q + w * off - [0, 0, .075]], .009, SS, n=(5,), caps=False, lod=FINE)
        with p.at(*(q + w * off - [0, 0, .075]), rot=float(np.degrees(np.arctan2(w[1], w[0]))) - 90, lod=FINE) as t: t.disc(0, 0, 0, .042, .008, SS, 10)


def teal(p, a, c, z0, z1, n, *, top=.05, lift=.09, first=0.0, post=.0145, lod=MID):
    """Railing of flat teal bars between two plan points, from z0 (floor) to z1; n uprights."""
    a, c = np.asarray(a, float), np.asarray(c, float); d = c - a; L = np.hypot(*d); rot = float(np.degrees(np.arctan2(d[1], d[0])))
    with p.at(a[0], a[1], z0, rot=rot, tint=TT, lod=lod) as q:
        q.box(0, L, -.022, .022, z1 - z0 - .03, z1 - z0, TE, skip="LR"); q.box(0, L, -.012, .012, lift, lift + .03, TE, skip="LR", lod=FINE)
        for x in np.linspace(first, L - first, n): q.box(x - post, x + post, -.012, .012, 0, z1 - z0 - .03, TE, skip="TD", lod=FINE)
        q.quad((0, 0, lift), (L, 0, lift), (L, 0, lift + .03), (0, 0, lift + .03), TE, lod=(1,))


def stair(b, F, s):
    """One of the two long stairs from a pavilion to the terrace: 21 and 20 risers between the marble ledge of the main wall and the parapet toward the Quad."""
    q = "N" if s < 0 else "S"; yo, yi = YS + YT, YW - YT; lo = rake(PI); mid = (yo + yi) / 2
    for name, pts, inside in (("parapet", [(BH, YS), (PI, YS)], False), ("stairs", [(PI, yo), (WELL, yo)], True), ("ledge", [(WELL, yi), (PI, yi)], True)):
        w, (f,) = run(b, s, pts, lo, z0=None if not inside else .3, mat=W, name=name + q, lod=MID if inside else ALL); u = lambda d: f.u_of(X(s * d), f.a[1]); T = [(BH, rake(BH)), (PI, lo)]
        T = [(WELL, TERR), (BH, TERR)] + T if inside else T; T = [(u(d), z) for d, z in T]; f.gable(*(T if u(1) > u(0) else T[::-1]))
        for t in BANDS: f.zone(t - BT, t, PK)
        f.zone(-9, .80, PK); slabs(f, (storeys(u(9.805)),), pink=[u(8.53 + PS * n) for n in range(-7, 9)])
        if not inside:
            a, c = sorted((u(BH), u(PI))); course(f, a, c, f.z0, BQ, .045, -1, -1)
            for t in BANDS[1:3]: strips(f, *sorted((u(BH), u(BH + 2 * (7.135 - t + BT / 2)))), t)
    P = np.array([(X(s * d), y) for d, y in ((BH, YS), (PI, YS), (PI, yo), (BH, yo))]); b.shadow(*wedge(P if s > 0 else P[::-1], .2, [rake(abs(x - AX)) for x, _ in (P if s > 0 else P[::-1])]))
    with b.at(AX, 0, 0, mirror=s < 0) as p:
        # ---- copings: stones of 0.45 m, pink where a band passes
        e = [BH] + [c for t in BANDS[1:3] for c in (BH + 2 * (7.135 - t), BH + 2 * (7.135 - t + BT))] + [PI]
        for ya, yb in ((YS, yo), (yi, YW)):
            for k, (a, c) in enumerate(zip(e[:-1], e[1:])):
                n = 1 if k % 2 else round((c - a) / .454); g = np.linspace(a, c, n + 1)
                for i, (g0, g1) in enumerate(zip(g[:-1], g[1:])): piece(p, [(g0, ya, rake(g0)), (g1, ya, rake(g1)), (g1, yb, rake(g1)), (g0, yb, rake(g0))], PK if k % 2 else CAP, (q, ya, k, i), FINE); p.quad((g1 - .004, ya, rake(g1) + .003), (g1 + .004, ya, rake(g1) - .001), (g1 + .004, yb, rake(g1) - .001), (g1 - .004, yb, rake(g1) + .003), "paint_grey", lod=FINE, tint=60)
            p.quad((BH, ya, rake(BH)), (PI, ya, lo), (PI, yb, lo), (BH, yb, rake(BH)), W, lod=COARSE); p.collide_quad((BH, ya, rake(BH)), (PI, ya, lo), (PI, yb, lo), (BH, yb, rake(BH)))
        # ---- cable along the parapet
        p.bar([(BH, YS - .012, rake(BH) - .12), (PI, YS - .012, lo - .12)], .012, .012, "paint_black", caps=False, lod=FINE)
        for d in np.arange(BH + .5, PI, 1.1): p.box(d - .02, d + .02, YS - .024, YS, rake(d) - .14, rake(d) - .10, SS, skip="B", lod=FINE)
        # ---- steps
        for d, z, n, ri, tr, la in ((WELL, TERR, 20, .165, .262, 0.0), (WELL + 19 * .262, 4.08, 21, (4.08 - HALL) / 21, .271, 8.38 - WELL - 19 * .262)):
            with p.at(d, mid, z, rot=90) as r: flight(r, yi - yo, n, ri, tr, la, mid=False)
        # ---- handrails, step lights
        nz = lambda d, d0, z0, t, r: z0 + (d0 - d) / t * r; bend = 7.42; hi = lambda d: 4.98 + (bend - d) * .165 / .262; lo_ = lambda d: 4.98 - (d - 8.38) * .1676 / .271
        for y, wy in ((yo + .075, -1), (yi - .075, 1)):
            rail(p, [(14.34, y + wy * .075, lo_(14.30)), (14.34, y + wy * .02, lo_(14.30)), (14.31, y, lo_(14.29)), (14.24, y, lo_(14.24)), (8.38, y, 4.98), (bend, y, 4.98), (WELL + .12, y, hi(WELL + .12))], (0, wy), [(d, y, lo_(d)) for d in (13.6, 12.2, 10.8, 9.4)] + [(7.9, y, 4.98)] + [(d, y, hi(d)) for d in (6.6, 5.3, 4.0)])
            for d, z in ((14.68, .98), (10.9, 3.06), (7.8, 4.50)): p.box(d - .115, d + .115, *sorted((y + wy * .072, y + wy * .08)), z - .04, z + .04, "louver", skip="B" if wy > 0 else "F", lod=FINE)
    pave(b, [(X(s * (PI + .39)), yo), (X(s * 13.80), yo), (X(s * 13.80), yi), (X(s * (PI + .39)), yi)], HALL, (X(s * 14.39), -6.29)); b.collide_quad(*[(x, y, HALL) for x, y in ccw([(X(s * (PI + .39)), yo), (X(s * 13.80), yo), (X(s * 13.80), yi), (X(s * (PI + .39)), yi)])])


def wedge(P, z0, z1):
    """Solid over a plan quadrilateral with its own height at every corner, for the shadow proxy."""
    V, I = prism_mesh(np.asarray(P, float), z0, 1.0); V = np.array(V, float); t = V[:, 2] > .5
    for k in np.flatnonzero(t): V[k, 2] = z1[int(np.argmin(np.hypot(*(np.asarray(P, float) - V[k, :2]).T)))]
    return V, I


# ---------------------------------------------------------------------------------------------- entrance and terrace
def carved(p, text, h, mat, z, y, width, slim=.88):
    """Roman capitals as on the building: narrow (slim: width of the letters against the type), set apart to fill `width`, the hairlines thick enough to be read from the lawn."""
    f = ("STIXGeneral", "normal"); _, (b0, b1), cap = _glyphs(text, *f); k = h / cap; G, (b0, b1), _ = _glyphs(text, *f, round((width / (slim * k) - b1 + b0) / (len(text) - 1) / cap, 4)); kx = width / (b1 - b0)
    for g in G:
        for q in _parts(g.buffer(cap * .006, join_style=2, mitre_limit=2).simplify(cap * .012)):
            R = [np.array(r.coords)[:-1] * [kx, k] + [-(b0 + b1) / 2 * kx, z] for r in (q.exterior, *q.interiors)]; ccw = lambda r: (r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1]).sum() > 0
            R = [r if ccw(r) == (i == 0) else r[::-1] for i, r in enumerate(R)]; V = np.vstack(R); p.emit(np.c_[V[:, 0], np.full(len(V), y), V[:, 1]], earcut2(R), np.broadcast_to([0, -1.0, 0], (len(V), 3)), V, mat, lod=FINE)


def seam(p, a, c, y, w=.013, mat=first("paint_grey", DK)):
    """A joint from a to c = (x, z), drawn on the plane y; grey and 13 mm wide, because a thin black one breaks into dots at eight metres."""
    a, c = np.array(a, float), np.array(c, float); d = c - a; n = np.array([d[1], -d[0]]) / np.hypot(*d) * w / 2
    p.quad(*[(q[0], y, q[1]) for q in (a + n, c + n, c - n, a - n)], mat, lod=FINE)


def tablet(f, u, half, z0, z1, side, foot, joints, lines, deep=.024):
    """The name: three slabs let 2.4 cm deep into a mitred frame of marble. lines: (text, foot, capital height, width)."""
    f.put(Void(2 * half, z1 - z0, False, depth=0), u, z0); a, i = half, half - side; o0, o1 = z0 + foot, z1 - foot; k = f.run.name
    with f.on(u) as p:
        j = [-joints, joints]; piece(p, [(-a, 0, z0), (-i, 0, o0), (-i, 0, o1), (-a, 0, z1)], W, (k, "l"), FINE); piece(p, [(i, 0, o0), (a, 0, z0), (a, 0, z1), (i, 0, o1)], W, (k, "r"), FINE)
        for n, (c, d, e, g) in enumerate(((-a, j[0], -i, j[0]), (j[0], j[1], j[0], j[1]), (j[1], a, j[1], i))): piece(p, [(c, 0, z0), (d, 0, z0), (g, 0, o0), (e, 0, o0)], W, (k, "b", n), FINE); piece(p, [(e, 0, o1), (g, 0, o1), (d, 0, z1), (c, 0, z1)], W, (k, "t", n), FINE)
        for n, (c, d) in enumerate(((-i, j[0]), (j[0], j[1]), (j[1], i))): piece(p, [(c, deep, o0), (d, deep, o0), (d, deep, o1), (c, deep, o1)], W, (k, "f", n), FINE)
        p.quad((-a, 0, z0), (a, 0, z0), (a, 0, z1), (-a, 0, z1), W, lod=(1,))
        with p.at(tint=60, lod=FINE) as t: t.quad((-i, 0, o0), (i, 0, o0), (i, deep, o0), (-i, deep, o0), CAP); t.quad((-i, deep, o1), (i, deep, o1), (i, 0, o1), (-i, 0, o1), CAP); t.quad((-i, 0, o0), (-i, deep, o0), (-i, deep, o1), (-i, 0, o1), CAP); t.quad((i, deep, o0), (i, 0, o0), (i, 0, o1), (i, deep, o1), CAP)
        with p.at(tint=40) as t: [carved(t, x, h, "bronze_brown", z, deep - .006, wd) for x, z, h, wd in lines]
        e = .0035
        for q in j: seam(p, (q, z0), (q, o0), -e); seam(p, (q, o0), (q, o1), deep - e); seam(p, (q, o1), (q, z1), -e)
        for q in (-1, 1): seam(p, (q * a, z0), (q * i, o0), -e, .011); seam(p, (q * a, z1), (q * i, o1), -e, .011); seam(p, (q * a, z0), (q * a, z1), -e); seam(p, (q * (i - .006), o0), (q * (i - .006), o1), deep - e, .012)
        seam(p, (-i, o1 - .008), (i, o1 - .008), deep - e, .016, DK)


def block(b, F):
    """Entrance block on the Quad: deep recess behind two thin piers, three steps, the name; on top the terrace with its pergola of three cast slabs."""
    w = b.walls([(X(-BH), YS + YT), (X(-BH), YB), (X(BH), YB), (X(BH), YS + YT)], z1=BANDS[0], mat=W, closed=False, name="block"); L, f, R = w; mid = f.L / 2; b.shadow(*prism_mesh(np.array([(X(-BH), YB), (X(BH), YB), (X(BH), YW), (X(-BH), YW)]), .2, 7.4))
    for t in BANDS: w.zone(t - BT, t, PK)
    w.zone(-9, .80, PK); J = [s * (.40 + .80 * k) for s in (-1, 1) for k in range(6)]
    slabs(f, (-99, mid, storeys(mid - 3.19, 1.395)), (mid, 99, storeys(mid + 3.19, 1.395)), pink=[mid + j for j in J])
    for g in (L, R): slabs(g, (storeys(g.L / 2, 1.38),), pink=[g.L / 2 + PS * (n + .5) for n in range(-3, 3)])
    course(L, 0, L.L, L.z0, BQ, .045, -1, 1); course(R, 0, R.L, R.z0, BQ, .045, 1, -1); course(f, 0, mid - 2.20, f.z0, BQ, .045, 1, 0); course(f, mid + 2.20, f.L, f.z0, BQ, .045, 0, 1)
    for g, e in ((L, (0, 1)), (f, (1, 1)), (R, (1, 0))):
        course(g, 0, g.L, BANDS[0] - BT, BANDS[0], .018, *e, deep=.34)
        with g.on(0, BANDS[0]) as p: p.box(-.018 * e[0], g.L + .018 * e[1], -.024, .03, -.004, .006, "bronze_brown", skip="LRBD", lod=FINE)
    f.put(Void(4.40, 5.20 - FLOOR + .01, depth=0), mid, FLOOR - .01); [strips(g, 0, g.L, BANDS[0]) for g in w]
    strips(f, mid - 2.2, mid + 2.2, 5.20, h=4.37, mat="concrete_formed"); strips(f, mid - 1, mid + 1, 4.254, h=3.42, out=.05, mat=TE)
    tablet(f, mid, 2.21, 5.20, 7.11, .18, .165, .885, (("MICHAEL C. CARLOS", 6.22, .226, 3.65), ("MUSEUM", 5.87, .226, 1.595)))
    # ---- the recess
    yp, yb, H = YB + .51, -7.79, 6.1; r = b.walls([(X(-2.20), YB), (X(-2.20), yp), (X(-3.30), yp), (X(-3.30), yb), (X(3.30), yb), (X(3.30), yp), (X(2.20), yp), (X(2.20), YB)], z1=[5.20, 5.20, H, H, H, 5.20, 5.20], z0=FLOOR - .05, mat=W, closed=False, shadow=False, name="recess", lod=MID)
    for t in BANDS[1:3]: r.zone(t - BT, t, PK)
    r.zone(5.20, 9, SHADE); back = r[3]; mb = back.L / 2; far = first("plaster_ceiling", "stucco_white")
    for g in r: slabs(g, (storeys(g.L / 2, 1.38),), pink=[g.L / 2 + .8 * (n + .5) for n in range(-4, 4)])
    for g in r[2:5]: g.shade = 105
    back.fields = [(-99, mb, storeys(mb - 1.70, 1.60)), (mb, 99, storeys(mb + 1.70, 1.60))]
    b.poly([(X(-3.30), yp, H), (X(-3.30), yb, H), (X(3.30), yb, H), (X(3.30), yp, H)], far, lod=MID); b.quad((X(-2.2), yp, 5.2), (X(2.2), yp, 5.2), (X(2.2), YB, 5.2), (X(-2.2), YB, 5.2), SHADE, tint=60, lod=MID); b.quad((X(3.3), yp, 5.2), (X(-3.3), yp, 5.2), (X(-3.3), yp, H), (X(3.3), yp, H), PL, lod=MID)
    D = Door(1.91, 4.254 - FLOOR, leaves=2, leaf=Leaf("ggg", (.3285, .673), stile=.165, kick=.33, handle="long", hmat="paint_black", plate=False), transom=.95, frame=.05, mullion=.03, mat=TE, glass="glass_window", depth=.10, use="lobby", reveal=PK, button=False, reader=False); D.lights[(0, 1)] = Fixed(2, 1, .17, muntin=.30); seal(D)
    back.put(D, mb, FLOOR, tint=TT); b.entrance = (X(0), yb); back.put(Panel(1.26, .24, "shadow_void", .05), mb, 5.20)
    back.let += [(mb + s * 1.285 if s < 0 else mb + .955, mb - .955 if s < 0 else mb + 1.285, a, c) for s in (-1, 1) for a, c in ((FLOOR - .05, 2.54), (2.54, 4.254))] + [(mb - 1.285, mb, 4.254, 4.935), (mb, mb + 1.285, 4.254, 4.935)]; back.keys = {4: ("over", 0), 5: ("over", 1)}
    g = r[4]; u = lambda y: g.u_of(X(3.3), y); g.put(Panel(.73, 3.60 - FLOOR, W, .03), u(-8.775), FLOOR); g.let += [(min(u(a), u(c)), max(u(a), u(c)), z0, z1) for a, c, z0, z1 in ((-7.99, -8.41, .78, 3.60), (-9.14, -9.55, .78, 3.60), (-7.99, -9.55, 3.60, 3.94))]
    for s in (-1, 1): lattice(b, X(s * 1.47), yb, 3.505)
    with f.on(f.u_of(X(-3.205), YB)) as p:
        poster(p, 1.70, .99, 5.07, "bronze_ochre", (("MICHAEL C.", .20, .12, .55), ("CARLOS", .135, .17, .62), ("MUSEUM", .07, .17, .66)), d=.055); p.quad((.85, -.053, .99), (-.85, -.053, .99), (-.85, -.053, 5.07), (.85, -.053, 5.07), "sign_dark", lod=FINE)
        for z in (.985, 5.075): p.bar([(-.885, -.055, z), (.885, -.055, z)], .018, .018, SS, lod=FINE); [p.box(x - .015, x + .015, -.065, 0, z - .015, z + .015, "paint_white", skip="B", lod=FINE) for x in (-.88, .88)]
    with back.on(mb + (-1.95 if back.u_of(X(1), yb) > mb else 1.95)) as p: p.box(-.10, .10, -.018, 0, 2.01, 2.27, "sign_dark", skip="B", lod=FINE)
    # ---- floor, steps, pedestals, railings
    T = 62; Q = [(-3.30, yb), (-3.30, yp), (-2.20, yp), (-2.20, YB), (-1.27, YB), (-1.27, -10.39), (1.27, -10.39), (1.27, YB), (2.20, YB), (2.20, yp), (3.30, yp), (3.30, yb)]; b.poly([(X(d), y, FLOOR) for d, y in Q], TR, tint=T, lod=MID)
    b.collide_quad((X(-3.3), yp, FLOOR), (X(3.3), yp, FLOOR), (X(3.3), yb, FLOOR), (X(-3.3), yb, FLOOR)); b.collide_quad((X(-2.2), -10.39, FLOOR), (X(2.2), -10.39, FLOOR), (X(2.2), yp, FLOOR), (X(-2.2), yp, FLOOR))
    with b.at(X(0), -10.39, FLOOR) as p:
        flight(p, 2.54, 3, .18, .295, nose=.05, th=.05, tint=T, rt=T - 14); p.quad((-1.27, -.59, -.9), (1.27, -.59, -.9), (1.27, -.59, -.54), (-1.27, -.59, -.54), TR, tint=T - 14, lod=MID); p.quad((-.60, -.02, .008), (.60, -.02, .008), (.60, .33, .008), (-.60, .33, .008), DK, lod=FINE)
        for x in (-.39, .39):
            for k in range(3): y, z = -.295 * k, -.18 * k; p.quad((x - .003, y - .004, z - .18), (x + .003, y - .004, z - .18), (x + .003, y - .004, z - .05), (x - .003, y - .004, z - .05), DK, lod=FINE); p.quad((x - .003, y - .054, z - .05), (x + .003, y - .054, z - .05), (x + .003, y - .054, z), (x - .003, y - .054, z), DK, lod=FINE)
    for s in (-1, 1):
        x0, x1 = sorted((X(s * 1.27), X(s * 2.03))); y0, z0 = -11.30, -.15
        for k, (a, c) in enumerate(((z0, .78), (.78, .83))):
            piece(b, [(x0, y0, a), (x1, y0, a), (x1, y0, c), (x0, y0, c)], PK, (s, k, "f")); piece(b, [(x0, YB, a), (x0, y0, a), (x0, y0, c), (x0, YB, c)], PK, (s, k, "l")); piece(b, [(x1, y0, a), (x1, YB, a), (x1, YB, c), (x1, y0, c)], PK, (s, k, "r"))
        piece(b, [(x0, y0, .83), (x1, y0, .83), (x1, YB, .83), (x0, YB, .83)], PK, (s, "t")); b.collide_box(x0, x1, y0, YB, z0, .83); b.box(x0 - .003, x1 + .003, y0 - .003, YB, .777, .782, DK, skip="TDB", lod=FINE)
        x = X(s * 1.22); up = [(x, -9.75, 1.66), (x, -10.09, 1.66), (x, -10.97, 1.126), (x, -11.31, 1.126)]
        with b.at(tint=TT) as p:
            p.bar(up, .045, .028, TE); p.bar([(a, c, z - .72) for a, c, z in up], .035, .028, TE); zt = lambda y: float(np.interp(-y, [9.75, 10.09, 10.97, 11.31], [1.66, 1.66, 1.126, 1.126]))
            for k, y in enumerate(np.linspace(-9.79, -11.28, 11)): p.pipe([(x, y, zt(y) - (.72 if 0 < k < 9 and k != 1 else .84)), (x, y, zt(y))], .0125, TE, n=(6, 0, 0), caps=False, lod=FINE)
        b.collide_quad((x, -9.75, .8), (x, -11.31, .2), (x, -11.31, 1.13), (x, -9.75, 1.66))
    terrace(b)
    return w


def lattice(b, x, y, z, h=.69):
    """Wall lantern: half round cage of nearly black bronze, caps with chamfered ends, five by six small panes with a light behind them."""
    r, D, cap = .1425, .85, .108; t = np.radians(np.linspace(-90, 90, 11)); c = np.c_[np.sin(t), -np.cos(t) * D]; n = int(round((h - 2 * cap - .054) / .0823)) + 1; M = "bronze_dark"
    with b.at(x, y, z, lod=MID) as p:
        p.grid(np.stack([np.c_[c * r * .90, np.full(11, a)] for a in (cap - h / 2, h / 2 - cap)], 1), "lamp_glow", lod=FINE, tint=10); p.box(-r, r, -r * D, 0, -h / 2, h / 2, M, skip="B", lod=(1,))
        ring = lambda q, a: np.c_[c * q, np.full(11, a)]
        for k in (-1, 1):
            L = [ring(r, k * (h / 2 - cap)), ring(r * 1.07, k * (h / 2 - .058)), ring(r * 1.07, k * (h / 2 - .045)), ring(r * .66, k * h / 2)]; L = L if k > 0 else L[::-1]
            p.grid(np.stack(L, 1), M, sharp_v=[1, 2], lod=FINE); q = L[-1] if k > 0 else L[0]; p.poly(q if k > 0 else q[::-1], M, lod=FINE)
        o = .0823 * (n - 1) / 2
        for k in range(n - 1): a = k * .0823 - o + .0412; p.grid(np.stack([ring(r, a - .0142), ring(r, a + .0142)], 1), M, lod=FINE)
        for d in (-84, -50.4, -16.8, 16.8, 50.4, 84): v = np.array([np.sin(np.radians(d)), -np.cos(np.radians(d)) * D]) * r * 1.02; m = unit(np.array([np.cos(np.radians(d)), np.sin(np.radians(d)) * D])) * .0142; p.quad((*(v - m), cap - h / 2), (*(v + m), cap - h / 2), (*(v + m), h / 2 - cap), (*(v - m), h / 2 - cap), M, lod=FINE)
        p.quad(*[(u, -r * D * 1.09, .058 - h / 2 + w) for u, w in ((-.006, -.006), (.006, -.006), (.006, .006), (-.006, .006))], SS, lod=FINE); p.mark("light", 0, -r, 0, light="wall")


def cast(b, P, z0, z1, skip=(), lod=MID, dry=0.0):
    """Slab of cast concrete; black streaks run down from its upper edge. dry: how many metres of them are cut off, so that only the longest ones show."""
    P = np.asarray(P, float); n = len(P); u = 0.0
    b.poly(np.c_[P, np.full(n, z1)], CO, uv=P + [0, 40], tint=CT, lod=lod); b.poly(np.c_[P, np.full(n, z0)][::-1], CO, uv=P[::-1] + [7, 60], tint=CT, lod=lod)
    for k in range(n):
        a, c = P[k], P[(k + 1) % n]; L = np.hypot(*(c - a))
        if k not in skip: b.quad((*a, z0), (*c, z0), (*c, z1), (*a, z1), CO, uv=np.array([(u, z1 - z0 + dry), (u + L, z1 - z0 + dry), (u + L, dry), (u, dry)]), tint=CT, lod=lod)
        u += L
    a, c = P.min(0), P.max(0); b.box(a[0], c[0], a[1], c[1], z0, z1, CO, skip="B", tint=CT, lod=FAR)


def terrace(b):
    """Terrace over the entrance: floor with two stair wells, round columns, three U-shaped slabs, flat teal railings."""
    a, yf, yb, yo, yi = 4.213, -10.28, -7.62, YS + YT, YW - YT
    P = [(-BH, YB), (BH, YB), (BH, yo), (WELL, yo), (WELL, yi), (BH, yi), (BH, YW), (-BH, YW), (-BH, yi), (-WELL, yi), (-WELL, yo), (-BH, yo)]; q = np.array([(X(d), y) for d, y in P]); b.poly(np.c_[q, np.full(len(q), TERR)], FL, uv=(q - (AX, YW)) * (.60 / .61), tint=96, lod=MID); b.quad((X(-BH), YB, TERR), (X(BH), YB, TERR), (X(BH), yo, TERR), (X(-BH), yo, TERR), FL, tint=96, lod=FAR)
    for d0, d1, y0, y1 in ((-BH, BH, YB, yo), (-WELL, WELL, yo, yi), (-BH, BH, yi, YW)): b.collide_quad((X(d0), y0, TERR), (X(d1), y0, TERR), (X(d1), y1, TERR), (X(d0), y1, TERR))
    for s in (-1, 1):  # end of the ledge at the block, with its pink cap
        x = X(s * BH); y = (yi, YW) if s > 0 else (YW, yi); piece(b, [(x, y[0], 7.135), (x, y[1], 7.135), (x, y[1], 7.40), (x, y[0], 7.40)], PK, ("cap", s)); x0, x1 = sorted((X(s * BH), X(s * (BH - .34)))); piece(b, [(x0, yi, 7.40), (x1, yi, 7.40), (x1, YW, 7.40), (x0, YW, 7.40)], PK, ("capt", s)); b.quad((x0, yi, 7.36), (x1, yi, 7.36), (x1, yi, 7.40), (x0, yi, 7.40), PK, lod=FINE)
    for z0, z1, dry in ((8.40, 8.645, .36), (9.64, 9.897, .21), (10.89, 11.133, 0)):                                              # the lower, the drier
        cast(b, [(X(-a), yf), (X(a), yf), (X(a), yb), (X(a - 1.53), yb), (X(a - 1.53), yf + 1.05), (X(1.53 - a), yf + 1.05), (X(1.53 - a), yb), (X(-a), yb)], z0, z1, dry=dry); b.shadow_box(X(-a), X(a), yf, yb, z0, z1)
    C = [(k * 1.605, -9.76) for k in range(-2, 3)] + [(s * 3.21, -8.155) for s in (-1, 1)]
    for z0, z1 in ((TERR, 8.40), (8.645, 9.64), (9.897, 10.89)):
        for d, y in C:
            with b.at(X(d), y, z0, uv=(d * 3, 5 + z0 * 2)) as p: p.revolve(Profile(.29, 0).to(.29, z1 - z0), COL, n=(24, 8, 0), caps=False)
    for d, y in C:
        with b.at(X(d), y, TERR, lod=FAR) as p: p.collide_box(-.25, .25, -.25, .25, 0, 1.0); p.box(-.26, .26, -.26, .26, 0, 3.5, CO, skip="TDB" + ("" if abs(d) > 3 else "LR")) if y < -9 else None
    for k in range(-2, 2): teal(b, (X(k * 1.605 + .30), -9.76), (X((k + 1) * 1.605 - .30), -9.76), TERR, 8.35, 7, first=.045)
    b.collide_quad((X(-3.9), -9.8, TERR), (X(3.9), -9.8, TERR), (X(3.9), -9.8, 8.4), (X(-3.9), -9.8, 8.4))
    for s in (-1, 1):
        x = X(s * 3.21); teal(b, (x, -9.46), (x, -8.455), TERR, 8.35, 7, first=.045); teal(b, (x, -7.855), (x, -7.60), TERR, 8.35, 2, first=.06); b.collide_quad((x, -9.76, TERR), (x, yo, TERR), (x, yo, 8.4), (x, -9.76, 8.4))
        teal(b, *[(X(s * d), yo - .05) for d in (WELL + .03, 3.21)], TERR, TERR + .97, 8, first=.02); teal(b, (x, -7.60), (x, yo - .05), TERR, TERR + .97, 3, first=.03); y = yo - .05; b.collide_quad((X(s * WELL), y, TERR), (x, y, TERR), (x, y, TERR + 1), (X(s * WELL), y, TERR + 1))
        lattice(b, X(s * 1.70), YW, 9.60, .76)


# ---------------------------------------------------------------------------------------------- plaza side
def bay(b):
    """Centre bay toward the plaza: triangular tunnel into an open lobby, tablet, four windows and the closed version of the pergola."""
    w = b.walls([(X(BX), YV), (X(BX), YC), (X(-BX), YC), (X(-BX), YV)], z1=BANDS[0] - .05, mat=W, closed=False, name="bay"); R, E, L = w; m = E.L / 2; b.shadow(*prism_mesh(np.array([(X(.08 - BX), YV - .5), (X(BX - .08), YV - .5), (X(BX - .08), YC - .1), (X(.08 - BX), YC - .1)]), PLAZA - .3, 11.1))
    for t in BANDS[1:]: w.zone(t - BT, t, PK)
    w.zone(7.08, 7.35, PK); w.zone(-9, BP[0], PK); slabs(E, (storeys(m, 1.62, True),), pink=[m + .81 * k for k in range(-5, 6)])
    for f in (L, R): slabs(f, (storeys(f.L / 2, 1.3, True),), pink=[f.L / 2 + .8 * k for k in (-1, 0, 1)])
    for d in (-2.417, -.807, .807, 2.417): E.put(FOUR, m + d, BANDS[1], tint=TT)
    tablet(E, m, 2.24, .80, 2.726, .18, .168, .93, (("MICHAEL C. CARLOS", 1.845, .226, 3.70), ("MUSEUM", 1.494, .226, 1.61)))
    # ---- triangular tunnel, 2.38 m deep, and the lobby behind it
    zf, (hb, za), y1, y2, H, hw = PLAZA, TUN, 19.05, 15.0, .09, 3.25; E.put(tunnel(za - zf), m, zf); dp = YC - y1; ht = hb * (za - BP[1]) / (za - zf)
    for f, e in ((R, (-1, 1)), (L, (1, -1))): course(f, 0, f.L, f.z0, BP[1], .04, *e)
    with E.on(m) as p:  # its base ends on the slope of the tunnel
        for s in (-1, 1):
            Q = [(s * (BX + .04), -.04, E.z0), (s * (hb + .1), -.04, E.z0), (s * hb, -.04, zf), (s * ht, -.04, BP[1]), (s * (BX + .04), -.04, BP[1])]; piece(p, Q if s < 0 else Q[::-1], PK, ("bay", s)); Q = [(s * hb, 0, zf), (s * hb, -.04, zf), (s * ht, -.04, BP[1]), (s * ht, 0, BP[1])]; p.quad(*(Q[::-1] if s < 0 else Q), PK, lod=FINE)
            a, c = sorted((s * (BX + .04), s * ht)); p.quad((a, -.04, BP[1]), (c, -.04, BP[1]), (c, 0, BP[1]), (a, 0, BP[1]), PK, lod=FINE)
    with E.on(m) as p:
        for s in (-1, 1):
            at = lambda t: (s * hb * (1 - t), zf + (za - zf) * t); g = [0, (BP[0] - zf) / (za - zf), .30, .52, .76, 1.0]
            for k, (t0, t1) in enumerate(zip(g[:-1], g[1:])):
                (x0, z0), (x1, z1) = at(t0), at(t1); c = [0, dp / 2, dp]
                for i in range(2): Q = [(x0, c[i], z0), (x0, c[i + 1], z0), (x1, c[i + 1], z1), (x1, c[i], z1)]; piece(p, Q if s < 0 else Q[::-1], PK if not k else (W, ST)[i], ("tun", s, k, i), tint=-112)
            xs, zs = s * .93, -.91; n = unit(np.array([-s * (za - zf), 0, -hb])); q = np.array([xs, YC - 20.2, zs]); e = unit(np.cross([0, 1.0, 0], n)); a = np.radians(np.arange(12) * 30)
            for rad, mt, off in ((.12, SS, .004), (.095, "lamp_glow", .008)): V = q + n * off + np.outer(np.cos(a) * rad, [0, 1, 0]) + np.outer(np.sin(a) * rad, e); V = V if np.cross(V[1] - V[0], V[2] - V[0]) @ n > 0 else V[::-1]; p.poly(V, mt, lod=FINE)
            p.collide_quad(*[(x, y, z) for x, y, z in ((s * hb, 0, zf), (s * hb, dp, zf), (0, dp, za), (0, 0, za))]); p.collide([(s * (hb + .06), 0, zf), (0, 0, za), (s * (hb + .06), 0, za)], [[0, 1, 2]])
        p.poly([(-hb, -.10, zf), (hb, -.10, zf), (0, -.10, za)], "concrete_formed", tint=10, lod=FAR)
        e = hb * (za - H) / (za - zf) + .01; p.poly([(-e, dp + .001, H - .004), (e, dp + .001, H - .004), (0, dp + .001, za + .008)], SHADE, tint=60, lod=MID)   # the tip of the tunnel above the ceiling of the lobby
    r = b.walls([(X(hw), y1), (X(-hw), y1), (X(-hw), y2), (X(hw), y2), (X(hw), y1)][::-1], z1=H, z0=zf - .8, mat=ST, closed=False, shadow=False, name="lobby", lod=MID)
    r.zone(-9, BP[0], PK); wall = {round(f.a[1] + f.e[1], 2) if abs(f.dir[0]) > .5 else f.a[0]: f for f in r}; back, inn = wall[round(2 * y2, 2)], wall[round(2 * y1, 2)]
    for f in r: slabs(f, (storeys(f.L / 2, 1.62, True),), pink=[f.L / 2 + PS * k for k in range(-4, 5)]).shade = 128
    inn.put(tunnel(H - .001 - zf), inn.L / 2, zf)
    with inn.on(inn.L / 2) as p: [p.collide([(s * (hb + .06), 0, zf), (0, 0, za), (s * (hb + .06), 0, za)], [[0, 1, 2]]) for s in (-1, 1)]
    c = back.L / 2; back.put(seal(Door(1.90, 2.04, leaves=2, leaf=Leaf("g", (), stile=.15, kick=.2, muntins=(2, 5), handle="bar", hmat=SS, plate=False), frame=.05, muntin=.07, mat="bronze_dark", depth=-.07, use="lobby", reveal="bronze_dark")), c, zf)
    for f in r:   # base course: the ground of the game rises behind it along the walls, and the door stands in front of the wall for the same reason
        if f is back: course(f, 0, c - .95, f.z0, BP[0], .06, -1, 0); course(f, c + .95, f.L, f.z0, BP[0], .06, 0, -1)
        elif f is not inn: k = abs(f.a[1] - y2) < .01; course(f, 0, f.L, f.z0, BP[0], .06, -1 if k else 0, 0 if k else -1)
    with back.on(c) as p:
        s = 1 if back.u_of(X(1), y2) > c else -1
        p.box(*sorted((s * 1.97, s * 2.58)), -.10, 0, zf + .02, -2.46, CAP, skip="B", lod=MID); p.box(*sorted((s * 1.44, s * 1.75)), -.03, 0, -2.05, -1.71, "metal_panel_light", skip="B", lod=FINE); p.disc(s * 1.2, 0, -2.0, .04, .02, SS)
    b.quad((X(-hw), y2, H), (X(-hw), y1, H), (X(hw), y1, H), (X(hw), y2, H), SHADE, tint=60, lod=MID)
    for y in (18.85, 15.65):
        with b.at(X(0), y, H, lod=FINE) as p: a = np.radians(np.arange(14) * 360 / 14); c = np.c_[np.cos(a), np.sin(a)]; p.poly(np.c_[c * .16, np.full(14, -.02)][::-1], "lamp_glow"); p.grid(np.stack([np.c_[c * k, np.full(14, z)][list(range(14)) + [0]] for k, z in ((.20, 0), (.19, -.022), (.158, -.022))], 1)[::-1], SS); p.mark("light", 0, 0, -.05, d=(0, 0, -1), light="canopy")
    q = [(X(-hb), YC), (X(-hb), y1), (X(-hw), y1), (X(-hw), y2), (X(hw), y2), (X(hw), y1), (X(hb), y1), (X(hb), YC)]; pave(b, q, zf, None); b.paving.append(np.round(b.campus(np.array(ccw(q))), 2).tolist()); b.pit(ccw(q + [])[::1].tolist(), zf - .12, open=True); b.collide_quad((X(-hb), YC, zf), (X(-hb), y2, zf), (X(hb), y2, zf), (X(hb), YC, zf)); b.collide_quad((X(-hw), y1, zf), (X(-hw), y2, zf), (X(hw), y2, zf), (X(hw), y1, zf))
    # ---- cap and the closed pergola above it: stone walls with four openings between cast slabs
    for f in (R, L): course(f, 0, f.L, 7.08, 7.35, .03, deep=.6)
    course(E, -.03, E.L + .03, 7.08, 7.35, .19, deep=.6, lod=MID); a = BX + .03
    with E.on(m) as p: p.quad((-a, 0, 7.08), (a, 0, 7.08), (a, -.19, 7.08), (-a, -.19, 7.08), PK, lod=FINE)
    strips(E, 0, E.L, 7.35, *BANDS[1:3]); b.box(X(-3.98), X(3.98), YV - .3, YC - .1, 7.33, 10.84, ST, skip="BTD", lod=FAR); y0 = YV - .3; LV = Window(.955, .96, Louver(.12, "louver", .10), frame=.045, mat=TE, depth=.16, use="hall", lod2=False)
    for i, (z0, z1) in enumerate(((7.35, 8.36), (8.62, 9.60), (9.86, 10.82))):
        v = b.walls([(X(3.98), y0), (X(3.98), YC - .36), (X(3.62), YC - .36), (X(3.62), YC - .10), (X(-3.62), YC - .10), (X(-3.62), YC - .36), (X(-3.98), YC - .36), (X(-3.98), y0)], z1=z1 + .02, z0=z0 - .02, mat=ST, closed=False, shadow=False, collide=False, name=f"grid{i}", lod=MID)
        g = v[3]; e = 0 if i else .012; op = LV if i == 2 else Window(.955, z1 - z0 - e, Fixed(1, 1, stile=.012), frame=.03, mat=TE, glass="glass_dark", depth=.18, use="hall", lod2=False)
        for f in v: f.uv0 = np.array([.4 * i, -z0 + .02])
        for d in (-2.41, -.803, .803, 2.41): g.put(op, g.L / 2 + d, z0 + e, tint=TT)
        strips(g, .4, g.L - .4, z1, h=z1 - z0, mat="glass_dark")
    for k, (z0, z1, e) in enumerate(((8.36, 8.62, .15), (9.60, 9.86, .15), (10.82, 11.17, .15))):
        with b.at(uv=(.3 * k, .34 - z0)) as p: p.box(X(-4.14), X(4.14), y0, YC + e, z0, z1, ST, lod=MID); p.box(X(-4.14), X(4.14), y0, YC + e, z0, z1, ST, skip="FD", lod=FAR)
        b.box(X(-4.16), X(4.16), YV + .02, YC + e + .02, z1 - .03, z1 + .012, "paint_white", skip="F", lod=FINE)


# ---------------------------------------------------------------------------------------------- pergola stair to the plaza
def pergola(b, F):
    """The stair along the north-east wall: five flights between two walls that step up with them, four timber pergolas on square piers."""
    A, B, C, D = X(-MX), -16.36, -18.56, -19.005; y0, ye = YR, 11.0; lz = [-1.55 + .7333 * k for k in range(4)] + [.84]; pt = [.43 + .7367 * k for k in range(4)]; LOW = -2.377; yc = lambda k: 9.30 - 2.68 * k
    J = [z - .11 for z in lz[:4]]; prof = [(ye, LOW), (yc(0), LOW)]   # joints of the stone; outline (y, z) of both walls without the copings
    for k in range(4): prof += [(yc(k), pt[k]), (yc(k) - .48, pt[k]), (yc(k) - .48, lz[k]), (yc(k) - 1.86, lz[k]), (yc(k) - 1.86, pt[k]), (yc(k) - 2.34, pt[k]), (yc(k) - 2.34, lz[k] if k < 3 else lz[4])] + ([(yc(k + 1), lz[k])] if k < 3 else [])
    prof += [(y0, lz[4])]; prof = [(y, z - .05) if z in lz or z == LOW else (y, z) for y, z in prof]
    def rows(f):
        n = lambda y: f.u_of(0, y); o = [(*sorted((n(ye), n(yc(0)))), [(BP[0], 0, .62, 0, n(10.0), 1.25)])]
        for k in range(4): j, L = (n(yc(k) - .48), 1.38) if k < 3 else (n(yc(3) - 1.86), 1.55); o.append((*sorted((n(yc(k)), n(yc(k + 1) if k < 3 else y0))), [(J[k], 4, -2.15, 0, j, 1.38), (J[k] - 4 * .7333, J[k], .7333, 0, j, L)]))
        return o
    b.pit([(D + .1, y0 + .02), (A - .02, y0 + .02), (A - .02, ye - .05), (D + .1, ye - .05)], PLAZA - .15, open=True)
    tops = [(-2.51, 7.42, 4), (-1.78, 4.775, 4), (-1.05, 2.13, 4), (-.32, -.515, 4), (HALL, -3.55, 5)]; T = .32; foot = lambda i: tops[i][1] + T * (tops[i][2] - 1); floor = lambda i: tops[i - 1][0] if i else -3.24
    for path, up in (([(D, ye), (D, y0)], 0), ([(C, y0), (C, ye)], 1), ([(B, ye), (B, y0)], 1)):
        w = b.walls(path, z1=LOW - .06, z0=-3.75, mat=ST, closed=False, shadow=False, name=f"pier{path[0][0]:.0f}", lod=MID); f = w[0]; f.zone(-9, BP[0], PK); P = [(f.u_of(path[0][0], y), z) for y, z in prof]; f.gable(*(P if P[0][0] < P[-1][0] else P[::-1])); slabs(f, *rows(f), pink=[f.u_of(path[0][0], ye - 1.2 * k) for k in range(1, 8)])
        n = lambda y: f.u_of(path[0][0], y); a, c = sorted((n(ye), n(8.2 if up else 5.6))); course(f, a, c, f.z0, BP[1], .04, *((1, 0) if a == n(ye) else (0, 1)))
        if up:  # white marble along the steps: it follows the nosings and runs level along the landings
            with f.on() as p:
                for i, (z, y, k) in enumerate(tops):
                    r = (z - floor(i)) / k; q = r / T; nose = lambda v: floor(i) + r + (foot(i) - v) * q; a, c = foot(i) + (nose(foot(i)) + .17 - floor(i) - .25) / q, y - .08 / q; a, c = min(a, 8.2), max(c, y0); up_ = [[(a, nose(a) - .22), (c, nose(c) - .22), (c, nose(c) + .17), (a, nose(a) + .17)]]
                    if i < 4: e = foot(i + 1) + ((z - floor(i)) / k + .17 - .25) / q; up_ += [[(c, z - .03), (e, z - .03), (e, z + .25), (c, z + .25)]]
                    for Q in up_: Q = [(n(v), -.012, h) for v, h in Q]; piece(p, Q if Q[0][0] < Q[1][0] else [Q[1], Q[0], Q[3], Q[2]], CAP, (path[0][0], i, len(Q)), FINE); p.quad(Q[3], Q[2], (Q[2][0], 0, Q[2][2]), (Q[3][0], 0, Q[3][2]), CAP, lod=FINE) if Q[0][0] < Q[1][0] else p.quad(Q[2], Q[3], (Q[3][0], 0, Q[3][2]), (Q[2][0], 0, Q[2][2]), CAP, lod=FINE)
    line = lambda x0, x1, y, z, o: b.quad(*((x1, y + .002 * o, z - .004), (x0, y + .002 * o, z - .004), (x0, y + .002 * o, z + .004), (x1, y + .002 * o, z + .004))[::o], "paint_grey", tint=50, lod=FINE)
    for x0, x1, m in ((D, C, "o"), (B, A, "i")):                                     # faces across the walls, copings
        piece(b, [(x1, ye, BP[0]), (x0, ye, BP[0]), (x0, ye, LOW - .05), (x1, ye, LOW - .05)], ST, ("end", m)); piece(b, [(x1, ye, BP[1]), (x0, ye, BP[1]), (x0, ye, BP[0]), (x1, ye, BP[0])], PK, ("e", m)); line(x0, x1, ye, BP[0], 1)
        g0, g1 = x0 - .04, x1 + (.04 if m == "o" else 0); piece(b, [(g1, ye + .04, -3.75), (g0, ye + .04, -3.75), (g0, ye + .04, BP[1]), (g1, ye + .04, BP[1])], PK, ("e2", m)); b.quad((g1, ye + .04, BP[1]), (g0, ye + .04, BP[1]), (g0, ye, BP[1]), (g1, ye, BP[1]), PK, lod=FINE)
        o = .012; cap = lambda ya, yb, z: (b.box(x0 - o, x1 + (o if m == "o" else 0), yb, ya, z - .055, z, CAP, tint=112, lod=FINE), b.quad((x0, yb, z), (x1, yb, z), (x1, ya, z), (x0, ya, z), CAP, tint=112, lod=(1,)))
        cap(ye + o, yc(0), LOW)
        if m == "i": [b.quad((A, ye - .06, z), (A, ye + e, z), (A, ye + e, t), (A, ye - .06, t), q, lod=FINE) for z, t, e, q in ((-3.75, BP[1], .04, PK), (BP[1], BP[0], 0, PK), (BP[0], LOW - .05, 0, ST))]   # the end stands 3 cm in front of the wall of the museum
        for i in range(4):
            y, t, l = yc(i), pt[i], lz[i] - .05; k = lz[i] - .05 if i < 3 else lz[4] - .05
            for c, z0, z1 in ((y, LOW - .05 if not i else lz[i - 1] - .05, l), (y - 1.86, l, k)):  # the two piers: faces toward the plaza and toward the Quad
                e = J[i] if J[i] > z0 + .02 else z0
                for a, d in ((z0, e), (e, t)):
                    if d > a + .01: piece(b, [(x1, c, a), (x0, c, a), (x0, c, d), (x1, c, d)], ST, (m, i, c > y - 1, a > z0))
                if e > z0: line(x0, x1, c, e, 1)
                piece(b, [(x0, c - .48, z1), (x1, c - .48, z1), (x1, c - .48, t), (x0, c - .48, t)], ST, (m, i, c > y - 1, "b")); cap(c + o, c - .48 - o, t + .05)
            cap(y - .48, y - 1.86, lz[i]); cap(y - 2.34, yc(i + 1) if i < 3 else y0, lz[i] if i < 3 else lz[4])
            b.collide_quad((x0, y - 2.68 if i < 3 else y0, lz[i]), (x1, y - 2.68 if i < 3 else y0, lz[i]), (x1, y, lz[i]), (x0, y, lz[i]))
        b.collide_quad((x0, yc(0), LOW), (x1, yc(0), LOW), (x1, ye, LOW), (x0, ye, LOW))
    for x0, x1 in ((-18.62, C), (B, -16.28)): b.quad((x0, y0 + .001, -.2), (x1, y0 + .001, -.2), (x1, y0 + .001, lz[4]), (x0, y0 + .001, lz[4]), ST, lod=FINE)
    for k in range(4):
        for ya, yb, z0, z1 in ((yc(k), yc(k) - 2.68 if k < 3 else y0, -3.75, lz[k]), (yc(k), yc(k) - .48, lz[k], pt[k]), (yc(k) - 1.86, yc(k) - 2.34, lz[k], pt[k])): b.quad((D, ya, z0), (D, yb, z0), (D, yb, z1), (D, ya, z1), ST, lod=FAR); b.quad((D, yb, z1), (B, yb, z1), (B, ya, z1), (D, ya, z1), TB if z1 == pt[k] else CAP, lod=FAR)
    # ---- timber
    dark = 128 if TB == "wood_silver" else 112
    for i in range(4):
        y, z = yc(i), pt[i] + .05
        for k in range(6): c = y - .12 - k * .42; b.box(-18.82, -16.05, c - .04, c + .04, z, z + .14, TB, lod=FINE, tint=dark - 9 + 4 * (k * 7 % 5), bevel=0)
        for k in range(6): c = -18.42 + k * .392; b.box(c - .04, c + .04, y - 2.46, y + .12, z + .14, z + .27, TB, lod=FINE, tint=dark - 9 + 4 * (k * 5 % 6), bevel=0)
        for k in range(3): c = y - .33 - k * .84; b.box(-18.82, -16.05, c - .08, c + .08, z, z + .14, TB, lod=(1,), tint=dark, bevel=0)
        for k in range(2): c = -18.0 + k * 1.13; b.box(c - .1, c + .1, y - 2.46, y + .12, z + .14, z + .27, TB, lod=(1,), tint=dark, bevel=0)
    # ---- steps: the uppermost flight begins inside the pavilion and passes the opening in its rear wall
    for i, (z, y, k) in enumerate(tops):
        land = y - foot(i + 1) if i < 4 else y - (YR - .72); wd = B - C if i < 4 else 2.30
        with b.at((B + C) / 2 if i < 4 else -17.45, y - land, z, rot=180) as p: flight(p, wd, k, (z - floor(i)) / k, T, land, SC, tint=112, rt=92, nose=.022, th=.04, mid="near")
    b.poly([(C, foot(0), -3.24), (B, foot(0), -3.24), (B, ye, -3.25), (C, ye, -3.25)], SC, tint=100); b.paving.append(np.round(b.campus(np.array([(C, y0), (B, y0), (B, ye), (C, ye)])), 2).tolist()); b.collide_quad((C, foot(0), -3.24), (B, foot(0), -3.24), (B, ye, -3.25), (C, ye, -3.25))
    # ---- handrails, step lights
    for x, wx in ((C + .075, -1), (B - .075, 1)):
        zl = [-2.42, -1.684, -.948, -.211, .525, 1.335]; P = [(x + wx * .075, 9.34, zl[0]), (x + wx * .02, 9.34, zl[0]), (x, 9.31, zl[0]), (x, 9.24, zl[0])]; Q = []
        for i, (z, y, k) in enumerate(tops): lo, hi = (foot(i) + .47, y + .32) if i < 4 else (-2.165, -3.60); P += [(x, lo, zl[i]), (x, hi, zl[i + 1])]; q = (zl[i + 1] - zl[i]) / (lo - hi); Q += [(x, lo - .3, zl[i] + .3 * q), (x, hi + .2, zl[i + 1] - .2 * q)]
        P += [(x, -3.70, zl[5]), (x + wx * .03, -3.73, zl[5]), (x + wx * .55, -3.73, zl[5]), (x + wx * .57, -3.64, zl[5])]; rail(b, P, (wx, 0), Q)
        for i in (1, 2, 3): c, z = foot(i) - .13, floor(i) + .776; q = sorted((x + wx * .073, x + wx * .081)); b.box(*q, c - .06, c + .06, z - .06, z + .06, "paint_white", skip="R" if wx > 0 else "L", lod=FINE); g = q[0] - .001 if wx > 0 else q[1] + .001; R = [(g, c - .042, z - .042), (g, c + .042, z - .042), (g, c + .042, z + .042), (g, c - .042, z + .042)]; b.quad(*(R[::-1] if wx > 0 else R), DK, lod=FINE)
    for x0, x1 in ((D, C), (B, A)): b.shadow(*prism_mesh(np.array([(x0, y0), (x1, y0), (x1, ye), (x0, ye)]), -3.6, -1.6))


# ---------------------------------------------------------------------------------------------- roof
def roof(b, w, F):
    """Low hipped tile roof that ends a hand above a broad white gutter (photograph of 2025, lidar); under it the edge in two steps; soffit with square fields sunk 2 cm, some of them vents.
    Toward the link the last tiles of the south-west pavilion run into a low white box."""
    o = .80; r = b.roof(walls=w, overhang=o, z=EAVE + .016, stages=[stage(run=.54, rise=.03, mat="paint_white"), stage(run=.015, rise=.19, mat="metal_taupe"), stage(pitch=20, ends=True)], mat=TI, tint=TITINT, tiles=dict(skip=(), seg=3), valley="paint_grey", holes=[[(17.35, -3.05), (21.35, -3.05), (21.35, -1.55), (17.35, -1.55)]]); edge = Profile(-.03, -.24).to(-.01, -.24).to(-.01, -.04).to(-.03, -.04)
    for p, q in r.lines()["valley"]:  # the kit draws the metal of the valleys near the camera only
        if np.linalg.norm(q - p) > 1: d = unit(q - p); s = unit(np.cross(d, [0, 0, 1.0])) * .10; h = np.array([0, 0, .06]); b.quad(p + s + h, q + s + h, q - s + h, p - s + h, "paint_grey", lod=(1,))
    r.eaves(w, slope=False, drop=r.z - SOFFIT, mat=PL, fascia=edge, fascia_mat=DK, lod=COARSE); b.sweep(r.rim(), edge, DK, closed=True, lod=FINE, min_out=(0, 0, 0))
    with b.at(tint=75): r.gutter(Profile().by(.06).by(0, .155).by(-.015).by(0, .015).by(.045).by(0, .08).by(-.012).by(0, -.07).by(-.05).by(0, -.06).back(), GU, drop=r.z - SOFFIT - .25, lod=FINE); r.gutter(Profile().by(.085).by(0, .25).back(), GU, drop=r.z - SOFFIT - .25, lod=(1,))
    S, hole, out, h = w.sides, [], .50, .19
    for i, f in enumerate(S):
        turn = lambda a, c: a.dir[0] * c.dir[1] - a.dir[1] * c.dir[0] > 0; a0 = -out if turn(S[i - 1], f) else out; a1 = f.L + out if turn(f, S[(i + 1) % len(S)]) else f.L - out
        n = max(1, round((a1 - a0) / .60)); vent = {n // 2 + s * k for k in (1, 5, 11, 16, 22) for s in (-1, 1)} if f.L > 20 else set(range(2, n, 5))
        for k, u in enumerate(np.linspace(a0, a1, n + 1)[:-1]):
            q = f.point(u, out); P = [f.point(u + x, out + y) for x, y in ((-h, -h), (h, -h), (h, h), (-h, h))]; hole.append([(*c, SOFFIT) for c in P])
            with b.at(q[0], q[1], SOFFIT, rot=f.rot, lod=FINE) as p:
                p.quad((-h, h, .022), (h, h, .022), (h, -h, .022), (-h, -h, .022), "louver" if k in vent else PL, tint=20 if k in vent else 122)
                for t in range(4):
                    with p.at(rot=90 * t) as e: e.quad((h, -h, 0), (-h, -h, 0), (-h, -h, .022), (h, -h, .022), PL, tint=70)
    gap = r.wall_gap(w); b.poly(np.c_[ring_of(gap.exterior)[::-1], np.full(len(gap.exterior.coords) - 1, SOFFIT)], PL, holes=[np.c_[ring_of(q), np.full(len(q.coords) - 1, SOFFIT)] for q in gap.interiors] + hole, lod=FINE)
    # ---- white downpipes in the inner corners, the flue
    for s in (-1, 1):
        x = lambda d: X(s * d); b.pipe([(x(14.72), -6.40, 11.22), (x(14.72), -6.40, 11.10), (x(15.40), -5.70, 10.72), (x(15.42), -5.675, 10.62), (x(15.42), -5.675, rake(15.42) + .02)], .072, "paint_white", n=(10, 4, 0), caps=False)
        for z in (3.4, 6.2, 9.0): b.box(*sorted((x(15.32), x(15.52))), -5.77, YW, z, z + .035, "paint_white", skip="B", lod=FINE)
        b.pipe([(x(4.36), 20.25, 11.22), (x(4.36), 20.25, 11.05), (x(4.30), 19.66, 10.72), (x(4.30), 19.62, 10.60), (x(4.30), 19.62, -3.3)], .072, "paint_white", n=(10, 4, 0), caps=False)
    x = X(-MX); b.pipe([(x - .62, YR + .62, 11.22), (x - .62, YR + .62, 11.08), (x - .16, YR + .16, 10.74), (x - .11, YR + .11, 10.62), (x - .11, YR + .11, .84)], .06, GU, n=(10, 4, 0), caps=False)
    z = float(r.height(-3.6, 15.5)); b.box(-3.9, -3.3, 15.45, 17.35, z - .5, 14.45, "paint_umber", skip="D")     # one flue seen from the plaza; laser points at 15.05 over 2 m and the shadow of 2025 speak for a second one behind it
    for y in (16.95, 15.85):
        with b.at(-3.6, y, 14.45) as p: p.revolve(Profile(.25, 0).to(.25, .30).to(.29, .30).to(.29, .42).to(.24, .44).to(.24, .54).to(.29, .56).to(.29, .60), SS, n=(18, 6, 0)); p.poly([(.29 * np.cos(a), .29 * np.sin(a), .60) for a in np.radians(np.arange(0, 360, 45))], SS, lod=(1,)); p.poly([(.24 * np.cos(a), .24 * np.sin(a), .56) for a in np.radians(np.arange(0, 360, 30))], "metal_panel_dark", lod=FINE)
    return r


def ring_of(r): P = np.array(r.coords)[:-1]; return P if r.is_ccw else P[::-1]


def link(b):
    """Flat link to Carlos Hall: large plain slabs, deep upright joints above, a service bay toward the plaza."""
    x0, x1, y0, y1 = AX + MX, 27.35, -3.95, 9.97; w = b.walls([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z1=11.12, mat=ST, name="link"); f, _, r, _ = w
    w[1].skip = w[3].skip = True; za, zb = 11.10, 10.89; z = lambda y: float(np.interp(y, (-3.75, 9.8), (za, zb))); xk, xl, ya, yb = 25.55, 25.90, -3.05, 9.05    # white deck, falling toward the plaza; a sunk strip 0.5 m lower along Carlos Hall behind a kerb
    b.poly([(x0, y0, za), (x1, y0, za), (x1, ya, z(ya)), (xk, ya, z(ya)), (xk, yb, z(yb)), (x1, yb, z(yb)), (x1, y1 - .15, zb), (x0, y1 - .15, zb)], TP, tint=120)
    b.quad((x0, y1 - .15, zb), (x1, y1 - .15, zb), (x1, y1 - .15, 11.13), (x0, y1 - .15, 11.13), TP, tint=110, lod=MID); b.quad((xk, yb, z(yb) + .10), (xk, ya, z(ya) + .10), (xl, ya, z(ya) + .10), (xl, yb, z(yb) + .10), TP, tint=200)
    b.quad((xk, yb, z(yb)), (xk, ya, z(ya)), (xk, ya, z(ya) + .10), (xk, yb, z(yb) + .10), TP, tint=120, lod=FINE); b.quad((xl, ya, 10.58), (xl, yb, 10.58), (xl, yb, z(yb) + .10), (xl, ya, z(ya) + .10), TP, tint=120)
    b.quad((xl, ya, 10.58), (x1, ya, 10.58), (x1, yb, 10.58), (xl, yb, 10.58), "roof_membrane_grey", tint=150); b.quad((x1, ya, 10.58), (xl, ya, 10.58), (xl, ya, z(ya)), (x1, ya, z(ya)), TP, tint=90, lod=MID); b.quad((xl, yb, 10.58), (x1, yb, 10.58), (x1, yb, z(yb)), (xl, yb, z(yb)), TP, tint=90, lod=MID)
    b.quad((x1 - .01, yb, 10.58), (x1 - .01, ya, 10.58), (x1 - .01, ya, 11.10), (x1 - .01, yb, 11.10), TP, tint=70, lod=MID)
    b.quad((18.33, -.95, 10.9), (18.33, y1, 10.9), (18.33, y1, 11.44), (18.33, -.95, 11.44), TP, tint=100); b.box(17.35, 21.35, -3.05, -.95, 10.9, 11.68, TP, skip="D", tint=90, lod=ALL, bevel=0); b.quad((17.36, -3.04, 11.5), (17.36, -.96, 11.5), (17.36, -.96, 11.84), (17.36, -3.04, 11.84), TP, tint=90, lod=MID)                  # sheet turned up under the tiles, white box behind the pavilion
    b.sweep([(17.35, -.95), (17.35, -3.05), (21.35, -3.05), (21.35, -.95)][::-1], Profile(0, 0).to(.0, .05).to(-.12, .05).to(-.12, 0), "metal_panel_light", z=11.68, closed=True, lod=FINE); f.zone(-9, .80, PK)
    slabs(f, ([(7.20, 12, .93, 0, f.u_of(22.4, y0), 1.9), (.80, 7.20, 1.0667, 0, f.u_of(23.35, y0), 1.9)],), pink=[f.u_of(21.6 + .95 * k, y0) for k in range(1, 7)]); slabs(r, ([(-9.6, 12, 1.1, 0, r.u_of(x0, y1), 1.6)],))
    course(f, 0, f.L, f.z0, BQ, .045)
    with f.on() as p:
        for x in (22.4, 24.3, 26.2): u = f.u_of(x, y0); p.quad((u - .022, -.004, 7.20), (u + .022, -.004, 7.20), (u + .022, -.004, 10.85), (u - .022, -.004, 10.85), DK, lod=FINE)
    f.put(Window(.52, .34, Louver(.07, "louver", .06), frame=.03, depth=.03, mat="metal_taupe", use="hall", lod2=False), f.u_of(25.9, y0), .30)
    for g in (f, r):
        with g.on() as p: p.box(0, g.L, -.065, 0, 10.85, 11.13, GU, skip="LRBT", lod=MID); p.box(0, g.L, -.085, .16, 11.13, 11.155, "metal_panel_light", skip="LR", lod=MID)
    a, c, h = r.u_of(22.4, y1), r.u_of(17.72, y1), .55 - PLAZA; m = (a + c) / 2; r.put(Panel(c - a, h + .3, "concrete_formed", 1.5, reveal=ST), m, PLAZA - .3)
    with r.on(m) as p:  # rolling door and a steel door at the back of the bay, light lintel in front
        p.box(-1.95, .85, 1.42, 1.5, PLAZA, .02, "metal_panel_light", skip="BD", lod=MID); p.box(-2.0, .9, 1.38, 1.5, .02, .34, "metal_panel_dark", skip="B", lod=MID); p.box(-(c - a) / 2 - .02, (c - a) / 2, -.03, 0, .55, .74, "concrete_smooth", skip="B", lod=MID)
        for k in range(14): z = PLAZA + .2 + .22 * k; p.quad((-1.93, 1.417, z), (.83, 1.417, z), (.83, 1.417, z + .012), (-1.93, 1.417, z + .012), DK, lod=FINE)


VASE = [(.0, .0), (.15, .0), (.14, .035), (.065, .07), (.085, .13), (.23, .42), (.285, .62), (.24, .78), (.10, .87), (.085, 1.0), (.145, 1.03), (.145, 1.07), (.0, 1.07)]


def poster(p, w, z0, z1, vase, text, d=0.0, lod=MID):
    """Banner or poster in the manner of the museum, without any of its pictures or marks: a vase and the name of the house."""
    h = z1 - z0; a = w / 2; p.quad((-a, -d, z0), (a, -d, z0), (a, -d, z1), (-a, -d, z1), "sign_dark", lod=lod)
    g = [(-a + .07, z0 + h * .30), (a - .07, z0 + h * .30), (a - .07, z1 - .07), (-a + .07, z1 - .07)]; p.poly([(x, -d - .004, z) for x, z in g], "paint_umber", lod=FINE)
    k = min(w * 1.25, h * .50); V = [(x * k, z0 + h * .36 + z * k) for x, z in VASE]; p.poly([(x, -d - .008, z) for x, z in V] + [(-x, -d - .008, z) for x, z in V[-2:0:-1]], vase, lod=FINE)
    if w > 1.5: p.poly([(x, -d - .016, z) for x, z in g], "paint_umber", lod=(1,)); p.poly([(x, -d - .035, z) for x, z in V] + [(-x, -d - .035, z) for x, z in V[-2:0:-1]], vase, lod=(1,))  # the big one at the entrance is seen across the Quad
    for s in (-1, 1):  # handles
        t = np.radians(np.linspace(-80, 95, 8)); c = np.c_[np.cos(t) * .16 + .10, np.sin(t) * .14 + .82]; o = np.c_[np.cos(t) * .13 + .10, np.sin(t) * .11 + .82]
        G = np.stack([np.c_[q[:, 0] * k * s, np.full(8, -d - .008), z0 + h * .36 + q[:, 1] * k] for q in (o, c)], 1); p.grid(G[:, ::-1] if s > 0 else G, vase, lod=FINE)
    for t, f, c, l in text: p.letters(t, c, "paint_cream", z=z0 + h * f, y=-d - .008, width=l * w)


GUESS = """Recess of the entrance: height of its ceiling (6.1); the inscription of the founders on its side wall is left out.
Terrace: slabs of the floor and height of the glazed door (2.48); both are hidden behind the pergola in every photograph.
South-west pavilion: outer side mirrored from the north-east one.
Soffit: field of vents outside the Quad front (there: tour_8312).
Lobby behind the triangular portal: half width 3.25; door, call panel and steel cabinet are copied from tour_8332, side walls and ceiling lamps are not visible.
Long stairs: places of the step lights; three per side as at the pergola stair.
Link to Carlos Hall, plaza side: trees hide it; only a dark opening under a light lintel can be made out, modelled as a service bay with a rolling door.
Banner and posters: changing exhibitions in reality, here a plain vase with the name of the museum; the monogram etched into the door panes is left out.
Pergola stair: undersides of the timbers."""


def build():
    b = Building("carlos-museum", "Michael C. Carlos Museum", osm=["way/51284602"], origin=(12, -34), angle=216.1, floors=(-3.25, .56, .83, 7.38)); b.services = None
    for q in GUESS.split("\n"): b.note(q)
    b.foot_ok(7, "the wall stands over the triangular tunnel, photo tour_8332", x=AX, y=19.05, r=3.5)
    for x in (13.1, -12.4): b.foot_ok(4, "glazed double doors in pink frames down to the bed, photo Michael_C_Carlos_Museum", x=x, y=10.7, r=4.5)
    w, F = hull(b); roof(b, w, F); block(b, F); bay(b); link(b); pergola(b, F)
    for s in (-1, 1): pavilion(b, F, s); stair(b, F, s)
    return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
