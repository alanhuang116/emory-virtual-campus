"""Parts of the Winship Cancer Institute (centre_winship.py): windows, joints, down pipes and boxed eaves; the glass canopy, the vestibule and the sign of the entrance; the skyway at the back.
Frame as in centre_winship.py: x to the west along the north front, y into the house, z height minus 280 m."""
from kit import *
from kit import bake
from kit.openings import _Leaves
from kit.mesh import prism_mesh
from kit.roofs import offset_ring
import numpy as np
from shapely.geometry import Polygon, box as _box
from shapely.ops import unary_union

CREAM, BASE, TRIM, WHITE, TILE, PIPE, SOF, JOINT, STEEL = "stucco_ivory", "stucco_taupe", "paint_ivory", "paint_white", "roof_tile_red", "paint_umber", "stucco_taupe", "sign_dark", "paint_ivory"
LIGHT, TRIML, TILET, BASET, SOFT = 140, 150, 98, 132, 84
OFF = (-.004, -.016)                                                              # painted joints lie this far in front of the wall: more in the middle stage, so that they do not flicker from afar
BELT1 = Profile().by(.055).by(0, .28).by(.05, .03).by(0, .28).to(0, .62)
BELT2 = Profile().by(.055).by(0, .36).by(.05, .03).by(0, .10).to(0, .52)
CAP = Profile().by(.10).by(0, .22).to(0, .26)
SILL = dict(h=.13, out=.07, ext=.15, mat=TRIM)
BLUE = "glass_blue"                                                               # coated glass: blue in every photograph
LEAF = Leaf("gg", (.52,), stile=.09, kick=.17, handle="long")


EVEN = np.array((3.1, 1.7))                                                                                                     # the point of the picture of concrete that the plaster in the low link takes its one tone from


class Airy(Building):
    """The ambient occlusion of the kit counts every triangle as a wall and every point of a long bar smears a dark spot along it: under a glass roof that makes dirty steel. Panes count a
    quarter here, and what belongs to the canopy (box `airy`: x, y, z from and to) or to the room in the low link (box `room`) stays above a lowest value."""
    airy = room = ()

    def save(self, *a, **k):
        plain, rays, mend, box, room = bake.ambient, bake.Rays, bake.mend_uv, self.airy, self.room

        def still(*a):
            P, N, T, E, I = mend(*a); T = T.copy(); T[np.isin(E[:, 0], [MAT["cloth_blue"], MAT[STEEL]])] *= .05               # the folds of the cloth (sign) and the grain under the paint of the steel drawn out to twenty times their width
            if len(room): m = (E[:, 0] == MAT["concrete_lit"]) & (N[:, 2] < .5) & within(P); T[m] = EVEN + T[m] * .002                      # walls and ceiling of the room: even plaster in place of concrete, for its picture, clouds and rain runs all hang on uv
            return P, N, T, E, I
        within = lambda P: np.all((P >= np.array(room[0::2])) & (P <= np.array(room[1::2])), axis=1)

        def ambient(P, N, E, I, ground=None, **kw):
            clear = E[I[:, 0], 0] == MAT["glass_clear"]; w = np.where(clear, .25, 1.0); bake.Rays = lambda tris, weight=None: rays(tris, np.r_[w, np.ones(len(tris) - len(w))] * (1 if weight is None else weight))
            try: out = plain(P, N, E, I, ground, **kw)
            finally: bake.Rays = rays
            if len(box):
                m = np.all((P >= np.array(box[0::2])) & (P <= np.array(box[1::2])), axis=1); low = np.where(N[:, 2] < -.5, 150, 188); out[m] = np.maximum(out[m], low[m]).astype(out.dtype)
            if len(room): m = within(P); low = np.select([N[:, 2] > .5, N[:, 2] < -.5], [118, 190], 176); out[m] = np.maximum(out[m], low[m]).astype(out.dtype)
            return out
        bake.ambient, bake.mend_uv = ambient, still
        try: return super().save(*a, **k)
        finally: bake.ambient, bake.mend_uv = plain, mend


class Pair(Fixed):
    """n lights side by side without a frame of their own."""
    def __init__(self, n=2, m=.042): super().__init__(n, 1, 0, muntin=m)


class Framed(_Leaves):
    """Door leaves in a frame of their own inside a light of a glass wall."""
    def __init__(self, n, leaf, jamb, head): super().__init__(n, leaf); self.jamb, self.head = jamb, head
    def fine(self, p, x0, x1, z0, z1, y, c): p.frame(x0, x1, z0, z1, (self.jamb, self.jamb, 0, self.head), y - .012, y + .04, c.mat, lod=FINE); super().fine(p, x0 + self.jamb, x1 - self.jamb, z0, z1 - self.head, y, c)
    def coarse(self, p, x0, x1, z0, z1, y, c): super().coarse(p, x0 + self.jamb, x1 - self.jamb, z0, z1 - self.head, y, c)


def window(h, bar, **kw): return Window(1.12, h, Pair(2), div_z=[bar], frame=.05, mullion=.055, mat=WHITE, depth=.24, sill=SILL, glass=BLUE, **kw)
WA, WB, WD = window(1.60, .80), window(2.08, 1.50), window(2.03, 1.44)
# south side: glass, white panel, glass, white panel in one upright opening
TALL = Window(1.12, 6.80, Pair(2), div_z=[.88, 2.51, 3.40, 4.03, 4.81, 6.00], lights={(0, 0): Solid(WHITE), (0, 3): Solid(WHITE)}, frame=.05, mullion=.06, mat=WHITE, depth=.24, sill=SILL, glass=BLUE, extra=lambda p: p.box(-.51, .51, .215, .30, 5.85, 6.16, WHITE, skip="BLR", bevel=0, lod=FINE))


# ------------------------------------------------------------------------------------------------ joints
def levels(f, zs, gaps=(), lod=FINE, h=.022, mat=JOINT, tint=120):
    """Level joints of a wall as thin lines on it. They stop at every opening that they meet and between the pairs of `gaps`."""
    with f.on(0, 0) as p:
        for z in zs:
            cut = [0.0]
            for a, c in sorted([(min(g), max(g)) for g in gaps] + [(o["u"] - o["op"].w / 2, o["u"] + o["op"].w / 2) for o in f.ops if o["v"] < z < o["v"] + o["op"].h]):
                if len(cut) > 1 and a < cut[-1] + .02: cut[-1] = max(cut[-1], c)
                else: cut += [a, c]
            cut.append(f.L)
            for a, c in zip(cut[0::2], cut[1::2]):
                if c - a > .05:
                    for l in lod: y, k = OFF[l], h / 2 * (1 + .6 * l); p.quad((a, y, z - k), (c, y, z - k), (c, y, z + k), (a, y, z + k), mat, tint=tint, lod=(l,))


def uprights(f, us, spans, w=.018, mat=JOINT, tint=120):
    """Upright joints at the places `us`, each over the heights `spans`."""
    with f.on(0, 0) as p:
        for u in us:
            for a, c in spans: p.quad((u - w / 2, OFF[0], a), (u + w / 2, OFF[0], a), (u + w / 2, OFF[0], c), (u - w / 2, OFF[0], c), mat, tint=tint, lod=FINE)


# the filled joints of the cream panels, hardly darker than the wall: upright ones on the axis of every window, level ones at the sills and half-way to the window above (photographs 003 to 005)
def axes(f, us, spans): uprights(f, us, spans, .016, CREAM, 96)
def faint(f, zs, gaps=()): levels(f, zs, gaps, h=.018, mat=CREAM, tint=96)


# ------------------------------------------------------------------------------------------------ down pipes and eaves
def leader(f, u, foot, reach, base=True, low=False):
    """A down pipe 12 cm thick, its axis 0.27 m before the wall, held by collars (photographs 003, 004 and 006). Above it runs through the slot of the eaves to the gutter. Between two collars under the soffit a
    plate of the same metal lies on the wall behind it; where it passes the belt it runs through a solid box."""
    y, r = -.27, .062; z2 = (17.17, 19.13) if low else (21.53, 23.47); rings = [z for z in ((32.68, 28.38, 24.04, 19.70, 17.05, 14.20) if low else (32.68, 28.38, 24.06, 21.42, 18.55)) if z > foot + .5]
    with f.on(u, 0) as p:
        p.pipe([(0, reach + .10, 35.70), (0, y - .10, 34.98), (0, y, 34.80), (0, y, foot)], r, PIPE, n=(6, 0, 0), caps=False, lod=FINE); p.box(-.066, .066, y - .066, y + .066, foot, 35.0, PIPE, skip="BTD", bevel=0, lod=(1,))
        p.box(-.125, .125, -.03, 0, 32.72, 34.44, PIPE, skip="BTD", bevel=0, lod=FINE, tint=140); p.quad((-.125, -.05, 32.72), (.125, -.05, 32.72), (.125, -.05, 34.44), (-.125, -.05, 34.44), PIPE, tint=140, lod=(1,))
        if z2[0] > foot: p.box(-.135, .135, -.37, 0, *z2, PIPE, skip="B", bevel=0, lod=FINE, tint=140); p.box(-.135, .135, -.37, 0, *z2, PIPE, skip="BD", bevel=0, lod=(1,), tint=140)
        for z in (34.43, *rings): p.box(-.125, .125, -.335, 0, z, z + .045, PIPE, skip="B", bevel=0, lod=FINE)
        if base: p.box(-.13, .13, -.36, -.06, foot - .5, foot + .10, PIPE, skip="BD", bevel=0, lod=FINE)


def capped(r):
    """Ridge and hip tiles, a metre a piece: nobody is nearer than fifteen metres to them."""
    L = r.lines(tiled=True)
    for a, c in L["ridge"] + L["hip"]: r._cap(a, c, r=.12, piece=1.15, seg=2)


GUT = Profile(-.06, 0).to(.06, 0).to(.085, .05).to(.085, .25).to(.105, .30).to(.105, .33).to(.03, .33)


def eaves(b, ring, slots, z0, z1, zt, W, joints=()):
    """Boxed eaves in plan: the eave line less a notch 0.6 m wide at every down pipe, white round its edge, taupe panels below, a dark gutter above. W: outline of the walls (polygon)."""
    out = Polygon(offset_ring(ring, -.04)); cut = []
    for q in slots: x0, y0, x1, y1 = q; cut.append(_box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
    body = out.difference(unary_union(cut)) if cut else out; ccw = lambda g: np.array(g.exterior.coords)[:-1] if g.exterior.is_ccw else np.array(g.exterior.coords)[:-1][::-1]
    down = lambda g, z, mat, tint=None, lod=FINE: [b.poly(np.c_[ccw(q), np.full(len(ccw(q)), z)][::-1], mat, tint=tint, lod=lod) for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 2e-4]
    for g, lod in ((body, FINE), (out, COARSE)):
        r = ccw(g); b.sweep(r, Profile(0, 0).to(0, z1 - z0), WHITE, z=z0, closed=True, lod=lod, min_out=(0, 0, 0), tol=(0, 0, 0), caps=False); g = g.difference(W.buffer(-.1))
        for q in getattr(g, "geoms", [g]): b.poly(np.c_[ccw(q), np.full(len(ccw(q)), z0)][::-1], SOF, tint=SOFT, holes=[np.c_[(h := np.array(i.coords)[:-1]) if i.is_ccw else np.array(i.coords)[:-1][::-1], np.full(len(i.coords) - 1, z0)][::-1] for i in q.interiors], lod=FINE if lod == FINE else (1,))
    b.sweep(ring, GUT, PIPE, z=zt - .30, closed=True, lod=MID, min_out=(0, .04, .3)); b.sweep(ring, Profile(0, .33).to(0, 0), PIPE, z=zt - .30, closed=True, lod=MID, min_out=(0, 0, 0), caps=False)
    b.sweep(ring, Profile(0, 0).to(0, .30), PIPE, z=zt - .30, closed=True, lod=FAR, min_out=(0, 0, 0), tol=(0, 0, 0), caps=False)                                       # from afar only its dark face, which closes the gap under the tiles
    for q in cut: down(q.intersection(out), z1 + .02, "shadow_void", lod=FINE)
    under = body.difference(W); e = .007
    for ax, lo, hi, step in joints:
        for v in np.arange(lo, hi, step):
            g = under.intersection(_box(v - e, -99, v + e, 199) if ax == "x" else _box(-99, v - e, 199, v + e))
            down(type(g)([q for q in g.geoms if q.length < 6]) if hasattr(g, "geoms") else g, z0 - .008, JOINT, 120)
    m = Polygon(offset_ring(ring, -1.02)).difference(Polygon(offset_ring(ring, -1.10))).intersection(under)
    down(m, z0 - .013, WHITE, 96) if m.geom_type != "Polygon" or not m.interiors else [b.poly(np.c_[ccw(m), np.full(len(ccw(m)), z0 - .013)][::-1], WHITE, holes=[np.c_[np.array(i.coords)[:-1], np.full(len(i.coords) - 1, z0 - .013)][::(-1 if i.is_ccw else 1)][::-1] for i in m.interiors], tint=96, lod=FINE)]


# ------------------------------------------------------------------------------------------------ glass of the entrance storey
def storefront(f, u, door=False, plain=False):
    """Two storeys of glass 7.24 m wide in a white frame: narrow, wide, wide on either side of a broad post, a white panel with a ledge between the storeys. plain: the bay behind the vestibule, its white panel is higher.
    Heights: photographs 004 and 005 agree within 5 cm."""
    n = f.recess(Opening(7.24, 21.98 - 14.30, depth=.26, reveal=WHITE), u, 14.30, mat=WHITE); m = n.L / 2; kw = dict(frame=.05, mullion=.055, mat=WHITE, depth=.07, glass=BLUE, use="lobby")
    for s in (-1, 1):
        n.put(Window(3.48, 2.62, Fixed(1, 1, 0), div_x=[-.31 * s, 1.20 * s], div_z=[.69, 2.07], lights={(i, 0): Solid(WHITE) for i in range(3)} if plain else {}, extra=lambda p: p.box(-1.72, 1.72, .045, .14, 1.90, 2.24, WHITE, skip="BLR", bevel=0, lod=FINE), **kw), m + 1.84 * s, 19.31)
        if plain: continue
        low = [.33, .93, 2.99]; foot = lambda k: {(i, 0): Solid(WHITE) for i in range(k)}                               # white foot panel, low bar, transom
        if door and s > 0:
            n.put(Window(1.33, 3.63, Fixed(1, 1, 0), div_z=low, lights=foot(1), **kw), m + .855, 14.84); n.put(Window(.53, 3.63, Fixed(1, 1, 0), div_z=low, lights=foot(1), **kw), m + 3.315, 14.84)
            n.put(Window(1.49, 3.63, Fixed(1, 1, 0), div_z=[2.15, 2.99], lights={(0, 0): Framed(1, LEAF, .05, .05)}, **kw), m + 2.285, 14.84)
            with n.on(m + 2.285, 14.84) as p: p.mark("door", 0, 0, 0, w=1.0, glass=True, h=2.1)
        else: n.put(Window(3.39, 3.63, Fixed(1, 1, 0), div_x=[-.355 * s, 1.155 * s], div_z=low, lights=foot(3), **kw), m + 1.885 * s, 14.84)
    with n.on(m, 0) as p:
        p.box(-3.61, 3.61, -.05, 0, 18.48, 19.07, WHITE, skip="B", bevel=0, lod=MID); p.box(-3.61, 3.61, -.11, 0, 19.07, 19.13, WHITE, skip="B", bevel=0, lod=FINE)
        for x in (-3.04, -1.53, 0, 1.53, 3.04): p.quad((x - .006, -.054, 18.50), (x + .006, -.054, 18.50), (x + .006, -.054, 19.05), (x - .006, -.054, 19.05), JOINT, lod=FINE)
    uprights(f, (u - 3.05, u, u + 3.05), ((21.99, 22.87),), .014)


def service(b, F, u):
    """White steel doors in the west bay, a lamp over them."""
    F.put(Door(1.95, 2.45, leaves=2, leaf=Leaf("p", (), stile=.11, handle="lever"), mat=WHITE, kind="service", depth=.12, use="lobby"), u, 14.33)
    with F.on(u + .25, 18.05) as p: p.wall_light("sconce")


# ------------------------------------------------------------------------------------------------ the glass canopy
BARS = [29.92, 31.46, 33.0, 34.54, 36.08, 37.62, 39.155, 39.525, 41.07, 42.61, 44.15, 45.69, 47.23, 48.765, 49.135, 50.68, 52.22, 53.76, 55.30, 56.84, 58.38]      # glazing bars under the glass
BEAMS = [29.9, 32.8, 36.1, 39.175, 39.505, 42.6, 45.65, 48.785, 49.115, 52.0, 55.3, 58.5]; GX, GY = (29.14, 59.14), (-9.1, -.37)                                  # beams below them; edges of the glass
FROST = 176                                                                                                                                                      # milky glass: what lies behind it hardly shows
pane = lambda x, y: 20.364 - .0368 * (y + 9.05) - .0017 * (x - 44)                                                                                               # top of the glass: it falls toward the house


def slope(b, x0, x1, y0, y1, h, d, mat, *, skip="", lod=FINE, tint=None):
    """A bar of height h along y, its top d below the glass."""
    t = lambda x, y: pane(x, y) - d; P = lambda x, y, k: (x, y, t(x, y) - h * k); Q = {"D": [P(x0, y1, 1), P(x1, y1, 1), P(x1, y0, 1), P(x0, y0, 1)], "L": [P(x0, y1, 1), P(x0, y0, 1), P(x0, y0, 0), P(x0, y1, 0)], "R": [P(x1, y0, 1), P(x1, y1, 1), P(x1, y1, 0), P(x1, y0, 0)],
                                                                     "T": [P(x0, y0, 0), P(x1, y0, 0), P(x1, y1, 0), P(x0, y1, 0)], "F": [P(x0, y0, 1), P(x1, y0, 1), P(x1, y0, 0), P(x0, y0, 0)], "B": [P(x1, y1, 1), P(x0, y1, 1), P(x0, y1, 0), P(x1, y1, 0)]}
    for k, q in Q.items():
        if k not in skip: b.quad(*q, mat, lod=lod, tint=tint)


def girder(b, x0, x1, y0, y1, z0, z1, mat=STEEL, *, w=.17, plate=True):
    """Rolled steel beam from (x0, y0) to (x1, y1), seen up close as an I, from afar as a box; an end plate at its start."""
    al = abs(x1 - x0) > abs(y1 - y0); L = abs(x1 - x0) if al else abs(y1 - y0); tf, e = .022, w / 2
    with b.at(x0, y0, rot=0 if al else 90) as p:                                                                      # x along the beam, seen from its right side
        for s in (-1, 1):
            p.quad(*[(x, s * .008, z) for x, z in ((0, z0 + tf), (L, z0 + tf), (L, z1 - tf), (0, z1 - tf))][::-s], mat, lod=FINE)
            for a in (z0, z1 - tf): p.quad(*[(x, s * e, z) for x, z in ((0, a), (L, a), (L, a + tf), (0, a + tf))][::-s], mat, lod=FINE)
            for z, up in ((z0 + tf, 1), (z1 - tf, -1)): p.quad(*[(x, s * y, z) for x, y in ((0, .008), (L, .008), (L, e), (0, e))][::s * up], mat, lod=FINE)
        for z, up in ((z0, -1), (z1, 1)): p.quad(*[(x, y, z) for x, y in ((0, -e), (L, -e), (L, e), (0, e))][::up], mat, lod=FINE)
        if plate: p.box(-.016, 0, -e, e, z0, z1, mat, bevel=0, lod=FINE)
        p.box(0, L, -e, e, z0, z1, mat, bevel=0, lod=(1,))


def canopy(b, tx0, tx1, ty0):
    """Flat glass roof before the entrance, 30 m long: glass on slim bars, purlins, beams of rolled steel on a girder with three posts. The tower (tx0..tx1, front ty0) stands in its western third."""
    y0, y1 = GY; X = [GX[0], *[(BARS[i] + BARS[i + 1]) / 2 if i in (6, 13) else BARS[i] for i in range(len(BARS)) if i not in (7, 14)], GX[1]]; Y = [y0, -6.9, -4.73, -2.55, y1]
    for a, c in zip(X[:-1], X[1:]):
        free = [q for q in ((a, min(c, tx0)), (max(a, tx1), c)) if q[1] - q[0] > .03]; behind = (max(a, tx0), min(c, tx1))
        cells = [(a, c, Y[0], Y[1]), (a, c, Y[1], Y[2])] + [(*q, u, v) for q in free for u, v in ((Y[2], Y[3]), (Y[3], Y[4]))] + ([(*behind, Y[2], ty0)] if behind[1] > behind[0] else [])
        for a1, c1, u, v in cells: b.poly([(a1 + .006, u, pane(a1, u)), (c1 - .006, u, pane(c1, u)), (c1 - .006, v, pane(c1, v)), (a1 + .006, v, pane(a1, v))], "glass_clear", tint=FROST, lod=FINE)
    S = (GX[0], tx0, tx1, GX[1])
    for a, c, v in ((S[0], S[1], y1), (S[1], S[2], ty0), (S[2], S[3], y1)): b.poly([(a, y0, pane(a, y0)), (c, y0, pane(c, y0)), (c, v, pane(c, v)), (a, v, pane(a, v))], "glass_clear", tint=FROST, lod=COARSE)
    edge = lambda p, q: b.quad((*p, pane(*p) - .02), (*q, pane(*q) - .02), (*q, pane(*q)), (*p, pane(*p)), "spandrel_mint", lod=FINE, tint=150)
    edge((GX[0], y0), (GX[1], y0)); edge((GX[1], y0), (GX[1], y1)); edge((GX[0], y1), (GX[0], y0))
    inside = lambda x: tx0 - .05 < x < tx1 + .05
    for x in BARS: slope(b, x - .04, x + .04, -8.84, ty0 if inside(x) else y1, .12, .012, STEEL, skip="B")
    for i in (6, 13): a, c = BARS[i] + .04, BARS[i + 1] - .04; b.poly([(a, -8.84, pane(a, -8.84) - .03), (c, -8.84, pane(c, -8.84) - .03), (c, y1, pane(c, y1) - .03), (a, y1, pane(a, y1) - .03)][::-1], WHITE, lod=FINE)
    for y in Y[1:3]: b.bar([(GX[0] + .1, y, pane(GX[0], y) - .04), (GX[1] - .1, y, pane(GX[1], y) - .04)], .05, .045, STEEL, lod=FINE)
    b.box(29.3, 59.02, -8.04, -7.92, 19.88, 20.08, STEEL, bevel=0, lod=MID); b.box(29.3, 59.02, -8.1, -7.9, 19.5, 20.1, STEEL, skip="LR", bevel=0, lod=FAR)
    for y in (-6.89, -5.70, -4.50, -3.29): b.box(29.9, 58.5, y - .035, y + .035, 19.66, 19.832, STEEL, skip="LR", bevel=0, lod=FINE)
    for y in (-1.15,): b.box(29.9, tx0, y - .035, y + .035, 19.66, 19.832, STEEL, skip="LR", bevel=0, lod=FINE); b.box(tx1, 58.5, y - .035, y + .035, 19.66, 19.832, STEEL, skip="LR", bevel=0, lod=FINE)
    for y, z in ((-7.98, 20.08), (-6.89, 19.832), (-5.70, 19.832), (-4.50, 19.832)):                                 # short plates that carry the bars
        for x in BARS:
            t = pane(x, y) - .13
            for s in (-1, 1): b.quad(*[(x + v, y - .006 * s, w) for v, w in ((-.045, z), (.045, z), (.045, t), (-.045, t))][::s], STEEL, lod=FINE)
    for x in BEAMS:
        far = ty0 if tx0 < x < tx1 else .55 if x > tx1 else -.45; girder(b, x, x, -8.09, far, 19.41, 19.86); b.box(x - .06, x + .06, -8.06, -7.90, 19.86, 19.88, STEEL, skip="TD", bevel=0, lod=FINE)
    girder(b, 29.62, tx0, -2.15, -2.15, 18.97, 19.41, w=.21)
    for x in (29.8, 39.3, 48.8):
        b.box(x - .165, x + .165, -2.315, -1.985, 13.5, 18.97, STEEL, skip="D", bevel=0, lod=(0, 1)); b.collide_box(x - .17, x + .17, -2.32, -1.98, 13.5, 18.9)
    b.box(tx1, 58.62, -1.32, -1.08, 19.15, 19.41, STEEL, skip="L", bevel=0, lod=MID); b.box(tx1, tx1 + .03, -1.5, -.9, 19.0, 20.1, STEEL, skip="L", bevel=0, lod=FINE)
    # rods crossed in every bay, lamps beside the beams
    ends = [x for i, x in enumerate(BEAMS) if i not in (4, 8)]
    for a, c in zip(ends[:-1], ends[1:]):
        a, c = a + (.33 if a in (39.175, 48.785) else 0) + .01, c - .01; v = -3.05 if a > tx0 - .4 else -2.4
        for p, q in (((a, -6.72), (c, v)), ((c, -6.72), (a, v))):
            b.pipe([(*p, 19.6), (*q, 19.6)], .009, STEEL, n=(4, 0, 0), caps=False, lod=FINE); m = [((p[0] * k + q[0] * (1 - k)), (p[1] * k + q[1] * (1 - k)), 19.6) for k in (.66, .60)]; b.pipe(m, .022, STEEL, n=(5, 0, 0), caps=False, lod=FINE)
    for i, x in enumerate(BEAMS):
        if i in (4, 8): continue
        for y in (-6.27, -3.92):
            b.pipe([(x - .25, y, 19.48), (x - .25, y, 19.78)], .10, WHITE, n=(8, 0, 0), caps=False, lod=FINE); b.box(x - .16, x - .08, y - .03, y + .03, 19.6, 19.66, STEEL, skip="LR", bevel=0, lod=FINE)
            t = np.arange(8) * np.pi / 4; ring = np.c_[x - .25 + .1 * np.cos(t), y + .1 * np.sin(t)]; b.poly(np.c_[ring, np.full(8, 19.483)][::-1], "lamp_glow", lod=FINE); b.poly(np.c_[ring, np.full(8, 19.78)], WHITE, lod=FINE)
        if i in (0, 2, 5, 6, 9, 11): b.mark("light", x - .25, -5.1, 19.4, d=(0, 0, -1), light="spot")


# ------------------------------------------------------------------------------------------------ the entrance: vestibule, stone, sign
class Auto(Fixed):
    """One light or leaf of the automatic doors; rail: height of a middle rail, out: how far the leaf stands before the others."""
    def __init__(self, rail=None, out=0.0): super().__init__(1, 1, 0); self.rail, self.out = rail, out
    def bars(self, w, h, c): return .12 * h + .28 * w
    def fine(self, p, x0, x1, z0, z1, y, c):
        y -= self.out; p.frame(x0, x1, z0, z1, (.058, .058, .20, .085), y, y + .03 + self.out, c.mat, lod=FINE)
        if self.rail: p.box(x0 + .05, x1 - .05, y, y + .03, z0 + self.rail - .035, z0 + self.rail + .035, c.mat, skip="LRB", bevel=0, lod=FINE)
        p.panes(np.array([x0 + .055, x1 - .055]), np.array([z0 + .195, *([z0 + self.rail] if self.rail else []), z1 - .08]), y + .028, c.glass)


def vestibule(b, back):
    """The automatic doors stand in a white box before the front (its face at `back`); two black spots hang from the girder over it."""
    x0, x1, y0, zf = 40.97, 47.20, -1.62, 14.84; w = b.walls([(x0, back), (x0, y0), (x1, y0), (x1, back)], 18.60, 13.5, STEEL, closed=False, name="vestibule", tint=150); L, f, R = w; u = lambda x: x - x0
    kw = dict(frame=.03, mullion=.10, mat=STEEL, glass="glass_window", use="lobby")
    f.put(Window(5.46, .56, Fixed(1, 1, 0), div_x=[u(q) - u(44.03) for q in (41.625, 42.855, 43.995, 45.15, 46.385)], depth=.07, **kw), u(44.03), 17.165)
    f.put(Window(.32, 1.80, Fixed(1, 1, 0), depth=.07, **kw), u(41.445), 15.12); f.put(Window(.32, 1.80, Fixed(1, 1, 0), depth=.07, **kw), u(46.585), 15.12)
    A, B = Auto(), Auto(1.06, .03); f.put(Window(4.66, 2.04, A, div_x=[-1.17, .02, 1.17], lights={(1, 0): B, (2, 0): B}, frame=.012, mullion=.024, depth=.10, mat=STEEL, glass="glass_window", use="lobby"), u(44.0), zf + .01)
    for g, q in ((L, L.L / 2 + .12), (R, R.L / 2 - .12)): g.put(Window(1.72, 2.70, Fixed(1, 1, 0), div_z=[2.05], div_x=[0], depth=.06, **{**kw, "mullion": .06}), q, 14.98)
    with f.on(0, 0) as p:
        p.mark("door", u(44.0), 0, zf, w=2.2, glass=True, h=2.0)
        for a, c, z, t in ((0, f.L, 18.34, 0), *[(u(q), 0, 0, 1) for q in (41.28, 42.89, 45.22, 46.86)]):
            if t: p.quad((a - .006, OFF[0], 17.82), (a + .006, OFF[0], 17.82), (a + .006, OFF[0], 18.60), (a - .006, OFF[0], 18.60), JOINT, lod=FINE)
            else: p.quad((a, OFF[0], z - .006), (c, OFF[0], z - .006), (c, OFF[0], z + .006), (a, OFF[0], z + .006), JOINT, lod=FINE)
        p.box(-.03, f.L + .03, -.045, 0, 17.80, 17.86, STEEL, bevel=0, skip="B", lod=FINE)                          # drip edge under the fascia
        p.box(u(43.72), u(44.0), -.07, 0, 16.92, 16.98, "sign_dark", bevel=0, skip="B", lod=FINE)                   # eye of the doors
        p.box(u(46.80), u(47.04), -.09, 0, 16.15, 16.50, "aluminium", bevel=0, skip="B", lod=FINE); p.box(u(46.86), u(46.96), -.05, 0, 15.86, 16.00, "sign_dark", bevel=0, skip="B", lod=FINE)
        p.quad((u(45.36), .055, 15.12), (u(46.05), .055, 15.12), (u(46.05), .055, 15.98), (u(45.36), .055, 15.98), "paint_navy", tint=150, lod=FINE)          # poster on the last pane
    b.quad((x0, y0, 18.60), (x1, y0, 18.60), (x1, back, 18.60), (x0, back, 18.60), "roof_membrane")
    b.pipe([(x0 - .10, y0 + .32, 18.35), (x0 - .10, y0 + .32, 14.7)], .055, PIPE, n=(8, 4, 0), caps=False, lod=FINE); b.box(x0 - .24, x0, y0 + .2, y0 + .46, 18.16, 18.46, PIPE, skip="R", bevel=0, lod=FINE)
    for x in (41.55, 44.05): b.box(x - .10, x + .10, -2.20, -2.10, 18.90, 18.97, "sign_dark", skip="T", bevel=0, lod=FINE); b.pipe([(x, -2.15, 18.90), (x, -2.15, 18.70)], .05, "sign_dark", n=(6, 0, 0), lod=FINE); b.mark("light", x, -2.15, 18.66, d=(0, 0, -1), light="spot")


def forecourt(b):
    """Granite posts along the kerb, stone blocks before the feet of the two down pipes beside the tower."""
    for k in range(13):
        x = 26.89 + 3.16 * k; b.box(x - .15, x + .15, -3.45, -3.15, 13.6, 15.85, "granite", skip="D", bevel=.012, lod=FINE); b.box(x - .15, x + .15, -3.45, -3.15, 13.6, 15.85, "granite", skip="D", bevel=0, lod=(1,)); b.collide_box(x - .15, x + .15, -3.45, -3.15, 13.6, 15.85)
    for x0, x1, y0, z in ((48.45, 49.38, -.92, 15.78), (57.66, 58.87, -.65, 15.62)): b.box(x0, x1, y0, .05, 13.5, z, CREAM, skip="D" + ("R" if x1 < 50 else "L"), tint=176, bevel=.012, lod=MID); b.collide_box(x0, x1, y0, .05, 13.5, z)


NAVY, NAVY2, INK, BRONZE = "cloth_blue", "paint_hospital", "paint_navy", "metal_khaki"                # cloth_blue: the one deep blue of the list, its folds are taken out in Airy.save


def sign(b):
    """The blue sign at the drive: a slab 1.8 m wide with bronze caps and white letters on both faces."""
    x0, x1, ys, yn = 40.90, 41.40, -11.70, -13.65; m = -12.575
    b.box(x0, x1, -13.47, ys, 13.7, 18.68, NAVY, skip="D", bevel=0); b.box(x0 + .03, x1 - .03, yn, -13.47, 13.7, 18.68, NAVY2, skip="DB", tint=20, bevel=0, lod=MID)
    b.box(x0 + .03, x1 - .03, yn, ys, 18.68, 19.28, NAVY, skip="D", bevel=0, lod=MID)
    for a, c in ((18.68, 18.735), (18.78, 18.835)): b.box(x0 - .15, x1 + .15, -13.72, -11.65, a, c, BRONZE, bevel=0, lod=MID)
    # the cap is a plate that runs out to a thin edge over the north end
    cap = [(-11.645, 19.275), (-11.645, 19.365), (-14.02, 19.365), (-14.02, 19.35), (-13.64, 19.275)]
    for (y0, z0), (y1, z1) in zip(cap, cap[1:] + cap[:1]): b.quad((x0 - .15, y0, z0), (x0 - .15, y1, z1), (x1 + .15, y1, z1), (x1 + .15, y0, z0), BRONZE, lod=MID)
    b.poly([(x0 - .15, *q) for q in cap[::-1]], BRONZE, lod=MID); b.poly([(x1 + .15, *q) for q in cap], BRONZE, lod=MID)
    b.collide_box(x0, x1, yn, ys, 13.7, 19.3); b.shadow_box(x0, x1, yn, ys, 13.7, 19.35)
    for x, rot in ((x0, -90), (x1, 90)):
        with b.at(x, m, rot=rot) as p:
            k = 1 if rot > 0 else -1; q = lambda y: (y - m) * k                                                        # to the right along the face
            for t, h, z, wd, gap in (("WINSHIP", .155, 18.195, 1.265, .34), ("CANCER", .15, 17.97, 1.265, .52), ("INSTITUTE", .145, 17.74, 1.26, .24), ("OF", .09, 17.51, None, 0), ("EMORY UNIVERSITY", .10, 17.37, 1.34, .03)): p.letters(t, h, WHITE, x=q(-12.58), z=z, width=wd, tracking=gap)
            p.letters("365", .243, WHITE, x=-.204, z=18.955, y=.026, font="DejaVu Sans", weight="bold", width=.624, align="left")            # the 1 has no foot
            p.poly([(-.395 + u, .026, 18.955 + .243 * v) for u, v in ((.055, 0), (.117, 0), (.120, 1), (.069, 1), (0, .865), (.021, .68), (.058, .745))], WHITE, lod=FINE)
            p.quad((q(-12.575) - .78, -.004, 17.010), (q(-12.575) + .78, -.004, 17.010), (q(-12.575) + .78, -.004, 17.022), (q(-12.575) - .78, -.004, 17.022), WHITE, lod=FINE)
            p.quad((-.77, -.006, 16.34), (.77, -.006, 16.34), (.77, -.006, 16.74), (-.77, -.006, 16.74), WHITE, lod=MID)
            with p.at(tint=128) as g: [g.letters(t, .095, INK, z=z, y=-.010, font="DejaVu Sans", weight="bold", width=wd) for t, z, wd in (("Comprehensive", 16.575, 1.02), ("Cancer Center", 16.41, .98))]


def screens(b):
    """Two curved free-standing walls that hide the service door from the drive; one walks between them. Lidar: tops at 16.1."""
    one = [(67.85, -1.45), (68.25, -2.6), (68.62, -3.7), (69.0, -4.9), (69.45, -6.1), (69.98, -7.3), (70.62, -8.5), (71.45, -9.7), (71.95, -10.25)]; two = [(79.3, -3.3), (70.75, -3.3), (70.82, -4.2), (71.08, -5.05), (71.55, -5.9)]
    for path, top in ((one, 16.12), (two, 16.04)):
        q = np.array(path)
        with b.at(lod=MID) as p: p.garden_wall(q, top, CREAM, thick=.24, base=13.6, coping=.05, over=.004, coping_mat=TRIM)
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        for i in range(len(q) - 1):
            d = (q[i + 1] - q[i]) / (L[i + 1] - L[i]); n = np.array([d[1], -d[0]])
            for s in np.clip(np.arange(np.ceil(L[i] / 1.22) * 1.22, L[i + 1], 1.22), L[i] + .09, L[i + 1] - .09):
                p = q[i] + d * (s - L[i])
                for g in (1, -1): a, c = p + n * g * .134 - d * .008 * g, p + n * g * .134 + d * .008 * g; b.quad((*a, 13.8), (*c, 13.8), (*c, top - .05), (*a, top - .05), JOINT, tint=120, lod=FINE)


# ------------------------------------------------------------------------------------------------ the back: skyway, old passage, garden wall
def skyway(b, ys):
    """The arm of the glazed skyway (centre_clinic_skyway.py ends in campus y = 188.3) runs on to the south front with the same glass, posts, tubes and edges."""
    import _skyways as sk
    n = 15; W = sk.Front(b, np.linspace((63.33, ys), (63.711, 46.022), n)); E = sk.Front(b, np.linspace((59.836, 46.184), (59.57, ys), n)); RIM, MID_, CEIL = .30, 16.58, 17.85
    edge = {0: sk.ROOF_EDGE[0] + [(-.25, -.36)], 1: [(-.02, -.27), (.27, -.18), (.27, 0), (-.25, 0), (-.25, -.36)], 2: sk.ROOF_EDGE[2]}; roof = np.full(n, 18.80); feet = []
    for F in (W, E):
        foot = np.interp(F.P[:, 1], (ys, 46.0), (14.43, 14.481)); feet.append(foot); f = foot + .80; e = roof + RIM; k = max(2, 2 * int(round(F.s[-1] / 4.1))); nd = np.linspace(0, F.s[-1], k + 1)
        F.glaze([foot, f, np.full(n, MID_), np.full(n, CEIL), e - .92, e - .27], "bvubb", [f - 1.8, f, f, f, f], 128, 0, n - 1, use=sk.SKY, bays=nd[0::2], plain=(3,))
        F.zigzag(nd, f - .02, e - .60, w=.27, top=CEIL); F.bands([(0, F.s[-1])], f + .86, .035, "aluminium"); F.bands([(s, s + .03) for s in np.arange(1.1, F.s[-1] - .2, 2.35)], f + .1, .76, "aluminium")
        F.edge(edge, e, every={1: 16.0}); F.edge(sk.FOOT, foot, every={1: 16.0}); wall = 0 if F is W else n - 1
        F.fins(foot, e - .27, [i for i in range(1, n - 1)], far=3); F.fins(foot, e - .27, [wall], w=.22, a0=-.05, a1=.18, flange=0, lod=MID)
    ring = lambda d: np.vstack([F.P - F.m * d for F in (W, E)]); z = np.concatenate(feet)
    sk.lid(b, ring(.2), np.full(2 * n, 18.77), "roof_membrane", tint=150); sk.soffit(b, ring(.36), z - .24, "plaster_ceiling", cell=4.4); sk.mass(b, ring(0), z - .24, np.full(2 * n, 19.05))


ZF, ZC, DEEP, SEEN = 10.78, 13.72, .25, 104                                      # low link: floor, ceiling, thickness of the walls, tint of the clear glass


class See(Opening):
    """An opening of the low link, through which one looks from both sides: white frames with backs, one clear sheet per light; the reveal runs through to the room.
    way: half width of the way through. The two leaves of the automatic doors stand slid aside behind the lights beside it, `clear` metres stay free above the sill."""
    def __init__(self, w, h, div_x=(), div_z=(), way=0.0, clear=2.29, **kw): super().__init__(w, h, depth=DEEP, **kw); self.div_x, self.div_z, self.way, self.clear, self.passage = sorted(div_x), sorted(div_z), way, clear, way > 0

    def fill(self, p, mat):
        f, m, a, h, y0, y1, g = .055, .0275, self.w / 2, self.h, .12, .20, .155; way = self.way; bar = lambda x0, x1, z0, z1, skip="", u=y0, v=y1: p.box(x0, x1, u, v, z0, z1, WHITE, skip=skip, bevel=0, lod=FINE)
        pane = lambda x0, x1, z0, z1, y=g: p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), "glass_clear", tint=SEEN, lod=FINE)
        X = [-a + f] + [q for x in self.div_x for q in (x - m, x + m)] + [a - f]; Z = [f] + [q for z in self.div_z for q in (z - m, z + m)] + [h - f]
        bar(-a, -a + f, 0, h, "LTD"); bar(a - f, a, 0, h, "RTD"); bar(-a + f, a - f, h - f, h, "TLR"); [bar(x - m, x + m, 0 if way else f, h - f, "T" if way else "TD") for x in self.div_x]
        for x0, x1 in zip(X[0::2], X[1::2]):
            door = way and x0 > -way - .01 and x1 < way + .01
            if not door: bar(x0, x1, 0, f + (.09 if way else 0), "DLR")
            for z in self.div_z: bar(x0, x1, z - m, z + m, "LR")
            for k, (z0, z1) in enumerate(zip(Z[0::2], Z[1::2])):
                if not (door and k == 0): pane(x0, x1, z0 + (.09 if way and k == 0 else 0), z1)
        if not way: p.box(-a - .04, a + .04, DEEP - .04, DEEP + .07, -.035, 0, WHITE, skip="FD", bevel=0, lod=FINE); return      # window board inside
        H = self.clear; w = min(way, a - way - .04)
        for s in (-1, 1):                                                                                                # the leaves, open
            x0, x1 = sorted((s * (way + .015), s * (way + .015 + w))); u, v = .212, .248
            bar(x0, x0 + .058, .03, H, "D", u, v); bar(x1 - .058, x1, .03, H, "D", u, v); bar(x0 + .058, x1 - .058, .03, .23, "LR", u, v); bar(x0 + .058, x1 - .058, H - .085, H, "TLR", u, v); pane(x0 + .058, x1 - .058, .23, H - .085, .23)
            p.collide_box(*sorted((s * (way - .02), s * a)), .12, DEEP, 0, h)
        p.box(-a, a, y1, .36, H, H + .17, "aluminium", bevel=0, lod=FINE)                                                 # drive of the doors and its two eyes
        for u, v in ((.36, .41), (.06, .12)): p.box(-.14, .14, u, v, H + .02, H + .085, "sign_dark", bevel=0, lod=FINE)
        p.collide_box(-way, way, .12, DEEP, H, h)


def coat(b, ring, holes=(), tint=250):
    """White wall or ceiling of the link: "concrete_lit", bright after dusk in the light of its lamps, without the picture of concrete (`Airy.save`). ring: counter-clockwise seen from the room."""
    b.poly(ring, "concrete_lit", holes=holes, tint=tint, lod=FINE)


def link(b, ys, end, G, S, Q, H):
    """The room inside the low link, only drawn close by: one walks from the covered walk of the clinic (south door) to the garden (west door). No photograph shows it: floor, ceiling, lamps, skirting and the closed doors to the
    institute are a plain guess in the manner of the house. G, S, Q, H: its walls to the garden, to the clinic and to the east with their openings."""
    x0, x1, x2, yn, y1, y2 = 60.05, 63.75, 58.55, ys + .26, 39.85, end - DEEP; ring = [(x0, yn), (x1, yn), (x1, y2), (x2, y2), (x2, y1), (x0, y1)]; CO, FL = "concrete_lit", 150
    def side(P, R, f=None, doors=()):
        """One wall of the room from P to R (the room on the right hand) with the holes of the outer wall f, its skirting and what stops a visitor. doors: more holes, (from, to, foot, head)."""
        P, R = np.array(P, float), np.array(R, float); d = (R - P) / np.linalg.norm(R - P); n = np.array([d[1], -d[0]]); L = np.linalg.norm(R - P); at = lambda u, z, o=0.0: (*(P + d * u + n * o), z); holes = list(doors)
        for o in f.ops if f is not None else ():
            c = float((f.point(o["u"]) - P) @ d); w, z0, z1 = o["op"].w / 2, o["v"], o["v"] + o["op"].h; holes.append((c - w, c + w, z0, z1))
        low = sorted(q for q in holes if q[2] < ZF + .1); high = [[at(q[0], q[2]), at(q[1], q[2]), at(q[1], q[3]), at(q[0], q[3])] for q in holes if q[2] >= ZF + .1]
        out = [(0.0, ZF)]
        for a, c, _, z in low: out += [(a, ZF), (a, z), (c, z), (c, ZF)]
        coat(b, [at(u, z) for u, z in [*out, (L, ZF), (L, ZC), (0.0, ZC)]], high)
        for a, c in zip([0.0] + [q[1] for q in low], [q[0] for q in low] + [L]):
            if c - a < .02: continue
            b.quad(at(a, ZF, .008), at(c, ZF, .008), at(c, ZF + .10, .008), at(a, ZF + .10, .008), "sign_dark", tint=150, lod=FINE); b.quad(at(a, ZF + .10, .008), at(c, ZF + .10, .008), at(c, ZF + .10), at(a, ZF + .10), "sign_dark", tint=150, lod=FINE)
            b.collide_quad(at(a, ZF - .3), at(c, ZF - .3), at(c, ZC), at(a, ZC))
        for a, c, _, z in low: b.collide_quad(at(a, z), at(c, z), at(c, ZC), at(a, ZC))
    side((x1, y2), (x1, yn), G); side((x2, y2), (x1, y2), S); side((x2, y1), (x2, y2), Q); side((x0, y1), (x2, y1)); side((x0, yn), (x0, y1), H)
    m = (x0 + x1) / 2; side((x1, yn), (x0, yn), doors=((x1 - m - .98, x1 - m + .98, ZF, ZF + 2.2),)); b.collide_quad((x1, yn, ZF - .3), (x0, yn, ZF - .3), (x0, yn, ZC), (x1, yn, ZC))
    with b.at(m, yn, ZF, rot=180) as p: p.put(INNER.part("wood_door"), use="lobby"); p.mark("door", 0, 0, 0, w=1.9, h=2.15)      # the way into the house; what stands open is no door for the game
    strip = lambda a, c, u, v, z, mat, t, up=1: b.quad(*[(a, u, z), (c, u, z), (c, v, z), (a, v, z)][::up], mat, tint=t, lod=FINE)
    # floor: grey and polished; a mat inside either door; sills of the doors that fall to the slab of the clinic and to the landing by less than 2 cm
    b.poly([(*q, ZF) for q in ring], CO, tint=FL, lod=FINE); b.collide([(*q, ZF) for q in ((x0, yn), (x1, yn), (x1, y1), (x0, y1), (x1, y2), (x2, y2), (x2, y1))], [[0, 1, 2], [0, 2, 3], [6, 2, 4], [6, 4, 5]])
    west = lambda y: x0 if y < y1 else x2
    for a, c, u, v in ((60.05, 62.25, y2 - 1.75, y2 - .20), (x1 - 1.75, x1 - .20, 42.0, 44.3)): strip(a, c, u, v, ZF + .004, "sign_dark", 120)
    for f, u, w, zo in ((S, S.u_of(61.15, end), 1.8, 10.803), (G, G.u_of(64.0, 43.15), 2.5, 10.756)):
        with f.on(u, 0) as p:
            zi = ZF + .004; p.quad((-w, -.02, zo), (w, -.02, zo), (w, DEEP + .02, zi), (-w, DEEP + .02, zi), "aluminium", lod=FINE); p.quad((-w, -.02, zo - .06), (w, -.02, zo - .06), (w, -.02, zo), (-w, -.02, zo), "aluminium", lod=FINE)
            p.quad((w, DEEP + .02, ZF - .01), (-w, DEEP + .02, ZF - .01), (-w, DEEP + .02, zi), (w, DEEP + .02, zi), "aluminium", lod=FINE); p.collide_quad((-w, 0, zo), (w, 0, zo), (w, DEEP, ZF), (-w, DEEP, ZF))
    # ceiling: white panels in a grid of 61 cm, flat lamps in it
    coat(b, [(*q, ZC) for q in ring[::-1]], tint=255); b.collide([(*q, ZC) for q in ((x0, yn), (x1, yn), (x1, y1), (x0, y1), (x1, y2), (x2, y2), (x2, y1))], [[0, 2, 1], [0, 3, 2], [6, 4, 2], [6, 5, 4]]); X, Y = m - .305 + .61 * np.arange(-5, 4), 34.60 + .61 * np.arange(-9, 20)
    for y in Y:
        if yn + .1 < y < y2 - .1: strip(west(y), x1, y - .011, y + .011, ZC - .004, CO, 120, -1)
    for x in X:
        if x2 + .1 < x < x1 - .05: strip(x - .011, x + .011, yn if x > x0 else y1, y2, ZC - .005, CO, 120, -1)
    for i, j, on in ((5, 3, 1), (5, 10, 1), (2, 18, 0), (6, 18, 1), (2, 23, 1), (6, 23, 0)):
        a, c = X[0] + .61 * i, Y[0] + .61 * j; strip(a + .03, a + .58, c + .03, c + 1.19, ZC - .018, "lamp_glow", 128, -1)
        if on: b.mark("light", a + .305, c + .61, ZC - .1, d=(0, 0, -1), light="spot")
    b.mark("light", 64.9, 43.15, 12.9, light="walk")                                                                     # the glow on the landing: clear panes give no light of their own
    with b.at(61.15, 45.50, 13.40) as p:
        p.box(-.17, .17, -.02, .02, 0, .20, WHITE, bevel=0, lod=FINE); p.letters("EXIT", .12, "paint_signal_red", y=-.024, z=.045, width=.25, font="DejaVu Sans", weight="bold")
        for x in (-.1, .1): p.box(x - .005, x + .005, -.005, .005, .20, ZC - 13.40, WHITE, skip="TD", bevel=0, lod=FINE)
    # what keeps the sun out: roof, piers, parapets under the windows
    V, T = [], []
    def sheet(f, u0, u1, z0, z1): k = len(V); V.extend([(*f.point(u), z) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))]); T.extend([(k, k + 1, k + 2), (k, k + 2, k + 3)])
    for f in (G, S, Q, H):
        o = sorted((o["u"] - o["op"].w / 2, o["u"] + o["op"].w / 2, o["v"], o["v"] + o["op"].h) for o in f.ops)
        for a, c in zip([0.0] + [q[1] for q in o], [q[0] for q in o] + [f.L]): sheet(f, a, c, 8.4, 14.1)
        for a, c, z0, z1 in o: sheet(f, a, c, 8.4, z0); sheet(f, a, c, z1, 14.1)
    b.shadow(np.array(V), np.array(T)); b.shadow(*prism_mesh([(59.8, ys), (64.0, ys), (64.0, end), (58.3, end), (58.3, 39.6), (59.8, 39.6)], 14.0, 14.14))


INNER = Door(1.96, 2.2, leaves=2, leaf=Leaf("g", (), stile=.33, kick=1.02, handle="lever", closer=True), mat="wood_door", frame=.05, depth=.06, mark=False)                # closed doors to the institute


def passage(b, ys):
    """Under the skyway the older link of 2003: one storey, a narrow and two wide windows toward the garden (photographs 010 and 011, solved with the south wall), white pipes between them. About 2013 the tiled porch at its
    end gave way to a flat roof with a porch of beams over the garden door (lidar and aerial; its glass is guessed); a paved landing lies before it, 0.4 m above the garden walk. The east side is guessed as a mirror, the glass door in the south end too.
    Close by the glass is clear, both doors stand open and one walks through (`link`); the middle and far stage show closed walls with pictures of the windows."""
    top, end, door = 14.15, 46.2, 10.76; path = [(64.0, ys), (64.0, end), (58.3, end), (58.3, 39.6), (59.8, 39.6), (59.8, ys)]
    kw = dict(frame=.055, mullion=.055, mat=WHITE, depth=.12, use="lobby"); sill = dict(h=.12, out=.05, ext=.04, mat=WHITE); two = lambda: Framed(2, LEAF, .05, .05)
    near = dict(wide=See(2.47, 2.47, [0], [1.90], sill=sill), slim=See(1.27, 2.47, [], [1.90], sill=sill), garden=See(5.0, 2.88, [-1.05, 1.05], [2.32], way=1.05), south=See(3.6, 2.88, [-.92, .92], [2.32], way=.92))
    far = dict(wide=Window(2.47, 2.47, Fixed(1, 1, 0), div_x=[0], div_z=[1.90], sill=sill, **kw), slim=Window(1.27, 2.47, Fixed(1, 1, 0), div_z=[1.90], sill=sill, **kw),
               garden=Window(5.0, 2.86, Fixed(1, 1, 0), div_x=[-1.05, 1.05], div_z=[2.24], lights={(1, 0): two()}, **kw), south=Window(3.6, 2.86, Fixed(1, 1, 0), div_x=[-1.0, 1.0], div_z=[2.24], lights={(1, 0): two()}, **kw))
    for lod, set_ in ((FINE, near), (COARSE, far)):
        w = b.walls(path, top, 8.0, BASE, closed=False, name="passage", tint=BASET, thrift=True, lod=lod, collide=lod is FINE); G, S, Q, _, H = w; dz = .02 if lod is FINE else 0
        for f, x, dy in ((G, 64.0, 0), (H, 59.8, -.85)):
            f.put(set_["slim"], f.u_of(x, 33.0 + dy), 11.05); [f.put(set_["wide"], f.u_of(x, y + dy), 11.05) for y in (35.75, 38.78)]
        G.put(set_["garden"], G.u_of(64.0, 43.15), door - dz); [Q.put(set_["wide"], Q.u_of(58.3, y), 11.05) for y in (41.4, 44.4)]
        S.put(set_["south"], S.u_of(61.15, end), 10.80 - dz)      # it opens on the covered walk to the clinic (centre_clinic_a.py); guessed
        w.band(top - .24, Profile().by(.05).by(0, .24).to(0, .24), WHITE, lod=lod)
        if lod is not FINE: continue
        link(b, ys, end, G, S, Q, H)
        for f, x, dy in ((G, 64.0, 0), (H, 59.8, -.85)):
            u = lambda y: f.u_of(x, y + dy)
            for y in (33.99, *((40.23,) if f is G else ())):
                with f.on(u(y), 0) as p: p.pipe([(0, -.07, 14.0), (0, -.07, 10.3)], .05, WHITE, n=(6, 3, 0), caps=False); p.box(-.09, .09, -.16, 0, 13.80, 13.98, WHITE, skip="B", bevel=0, lod=FINE)
            levels(f, (12.95,), [(u(33.0) - .64, u(33.0) + .64), *[(u(y) - 1.24, u(y) + 1.24) for y in (35.75, 38.78)]] + ([(u(40.55), u(45.75))] if f is G else []))
    b.poly([(59.8, ys, top), (64.0, ys, top), (64.0, end, top), (58.3, end, top), (58.3, 39.6, top), (59.8, 39.6, top)], "roof_membrane")
    b.box(59.95, 63.3, ys, 46.15, 14.12, 14.30, WHITE, skip="TD", bevel=0, lod=FINE)                                  # closes the slit of 4 to 9 cm between this roof and the soffit of the skyway
    for y in np.arange(40.05, 46.2, 1.0): b.box(64.0, 65.30, y - .07, y + .07, 13.98, 14.26, STEEL, bevel=0, lod=MID)      # porch of beams on three posts (their ends stand 11 cm above the roof and are seen from behind)
    b.box(65.20, 65.38, 39.95, 46.15, 13.94, 14.30, STEEL, bevel=0, lod=MID)
    for y in (40.5, 42.7, 44.9): b.box(65.22, 65.36, y - .07, y + .07, 10.7, 13.96, STEEL, skip="TD", bevel=0, lod=MID); b.collide_box(65.2, 65.4, y - .08, y + .08, 10.7, 13.9)
    b.box(64.0, 68.9, 40.30, 45.1, 7.8, 10.74, "rubble_stone", skip="DL", top="paver_bluestone", bevel=0, lod=MID)                    # landing; the stair down from it belongs to the model of the garden (centre_winship_garden.py)
    # the bed beside it: the drawn ground dives under the landing within its last metre, and whoever cut the corner of the garden wall stepped into a ditch 1 m deep. A sheet of mulch bridges it.
    X = (64.0, 64.7, 65.4, 65.95, 66.5); far = [b.ground(x, 38.75) for x in X]; R = [[(x, y, z if y > 39.5 else g + o) for x, g in zip(X, far)] for y, z, o in ((40.30, 10.66, 0), (39.75, 10.61, 0), (39.15, 0, .035), (38.75, 0, -.03))]
    for r, s in zip(R, R[1:]):
        for k in range(len(X) - 1): q = (r[k], s[k], s[k + 1], r[k + 1]); b.quad(*q, "mulch_pine", lod=MID); b.collide_quad(*q)
    with b.at(lod=MID) as p: p.garden_wall([(88.2, 32.3), (66.63, 32.3), (66.63, 40.3)], 10.65, CREAM, thick=.30, base=8.2, coping=.25, over=.04, coping_mat=TRIM)
    for x in (71.75, 74.98, 78.47, 81.7, 84.9): b.quad((x + .008, 32.454, 8.4), (x - .008, 32.454, 8.4), (x - .008, 32.454, 10.38), (x + .008, 32.454, 10.38), JOINT, tint=120, lod=FINE)


# ------------------------------------------------------------------------------------------------ the roof and the yard at the west end
def well(b):
    """Behind the ridge the roof is cut open: a flat floor with two raised roofs, between them a deep yard with coolers, fans at the east end. Heights: lidar; sizes of the machines: aerial of 2025."""
    x0, x1, y0, y1 = 10.3, 77.5, 10.75, 18.87; d0, d1 = 30.4, 48.9; zf, zd, zt = 40.9, 36.55, 44.10; GREY = "metal_panel_light"; r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    b.sweep(r, Profile(-.02, -.10).to(.06, -.10).to(.06, .06).to(-.34, .06).to(-.34, -.10), GREY, z=zt, closed=True, lod=MID, min_out=(0, 0, 0), bevel=0)
    for a, c in zip(r, r[1:] + r[:1]): b.quad((*c, zf), (*a, zf), (*a, zt), (*c, zt), GREY, tint=112)
    for a, c in ((x0, d0), (d1, x1)): b.quad((a, y0, zf), (c, y0, zf), (c, y1, zf), (a, y1, zf), "roof_membrane", tint=84, lod=MID)
    b.quad((x0, y0, 41.3), (x1, y0, 41.3), (x1, y1, 41.3), (x0, y1, 41.3), "roof_membrane", tint=110, lod=FAR)
    q = [(d0, y0), (d1, y0), (d1, y1), (d0, y1)]; b.quad(*[(*p, zd) for p in q], "roof_gravel", tint=96, lod=MID)
    for a, c in zip(q, q[1:] + q[:1]): b.quad((*c, zd), (*a, zd), (*a, zf + .5), (*c, zf + .5), GREY, tint=96, lod=MID)
    for a, c in ((d0 - .3, d0), (d1, d1 + .3)): b.box(a, c, y0, y1, zf, zf + .5, GREY, skip="DFB", bevel=0, lod=MID)
    for a, c in ((16.4, 29.6), (50.6, 76.2)): b.box(a, c, 12.0, 17.3, zf, 41.62, GREY, skip="D", top="roof_membrane", bevel=0, lod=MID)
    for i, x in enumerate((37.3, 39.7, 42.1, 44.5)):                                                          # coolers in V form, two rows of machines beside them
        b.box(x - 1.05, x + 1.05, 14.5, 17.3, zd + .3, zd + 2.2, "hvac", skip="D", bevel=0, lod=MID); b.poly([(x + q * .85, y, zd + 2.21) for q, y in ((-1, 14.7), (0, 14.7), (0, 17.1), (-1, 17.1))], "shadow_void", lod=FINE)
    for x, y, w, d, h in ((34.0, 15.6, 2.2, 3.2, 2.4), (46.9, 15.0, 2.0, 5.0, 2.0), (40.6, 12.4, 9.0, 1.3, 1.5), (34.6, 12.3, 1.8, 1.6, 4.3)): b.box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, zd, zd + h, "hvac", skip="D", bevel=0, lod=FINE)
    for x, y in ((12.3, 12.7), (12.4, 14.9), (13.9, 13.6), (12.3, 17.2)):
        with b.at(x, y, zf) as p: p.exhaust_fan(.62, 1.5, WHITE)


def hip_house(b):
    """Flat-topped white box in the western hip, louvres to the west."""
    b.box(80.3, 85.6, 9.7, 19.6, 37.6, 42.25, "metal_panel_light", skip="D", top="roof_membrane", bevel=0)
    with b.at(85.6, 14.65, 0, rot=90) as p: p.quad((-4.4, -.02, 39.3), (4.4, -.02, 39.3), (4.4, -.02, 41.8), (-4.4, -.02, 41.8), "louver", lod=MID); p.frame(-4.5, 4.5, 39.2, 41.9, .1, -.05, -.0, "metal_panel_light", lod=FINE)


def annex(b, xw):
    """West end: a low house, on it a yard for the cooling towers behind a plain screen that steps down where the aerial of 2025 shows a jog. Outline, heights, floor, catwalk and fans: lidar and that aerial;
    photograph 006 shows the plain wall of the screen. The low fronts are guessed."""
    y0, y1, xs, xl, xr, yn = 1.47, 20.45, 97.57, 90.95, 98.95, -.07; t = .58
    g = b.walls([(xw, y0), (xl, y0), (xl, yn), (xr, yn), (xr, y1), (xw, y1)], (18.3, 18.5, 18.5, 18.5, 18.5), (13.2, 13.2, 13.2, 8.2, 8.2), BASE, closed=False, name="low house at the west end", tint=100, thrift=True); D, _, N, W, S = g
    g.band(18.28, Profile().by(.05).by(0, .22).to(0, .22), WHITE, sides=[g[1], N, W, S]); levels(N, (17.0, 15.5)); levels(W, (17.0, 15.5)); uprights(N, (4.4,), ((13.6, 18.28),)); uprights(W, (5.7, 11.4, 17.1), ((9.0, 18.28),))
    D.put(Door(1.95, 2.35, leaves=2, leaf=Leaf("p", (), stile=.11, handle="lever"), mat=PIPE, kind="service", depth=.12, use="lobby"), 1.7, 14.05)
    for f, a, c in ((N, .9, 3.3), (W, 12.2, 16.4)):
        with f.on(0, 0) as p: p.quad((a, -.02, 15.0), (c, -.02, 15.0), (c, -.02, 16.9), (a, -.02, 16.9), "louver", lod=MID); p.frame(a - .08, c + .08, 14.92, 16.98, .08, -.05, 0, "metal_taupe", lod=FINE)
    b.poly([(xl, yn, 18.495), (xr, yn, 18.495), (xr, y1, 18.495), (xw, y1, 18.495), (xw, y0, 18.495), (xl, y0, 18.495)], "roof_membrane", tint=100)
    # the screen: 27.3 to the north and south, 26.0 between; its broad cap; the floor behind it and a catwalk on the inside
    zs = (27.12, 27.12, 25.84, 27.12, 27.12); q = [(xw, y0), (xs, y0), (xs, 10.35), (xs, 19.3), (xs, y1), (xw, y1)]
    k = b.walls(q, zs, 18.3, BASE, closed=False, name="screen of the yard", tint=88, collide=False)
    for r, z0, z1 in (([(xw, y0 + t), (xs - t, y0 + t), (xs - t, y1 - t), (xw, y1 - t)], 19.25, 25.84), ([(xw, y0 + t), (xs - t, y0 + t), (xs - t, 10.35)], 25.84, 27.12), ([(xs - t, 19.3), (xs - t, y1 - t), (xw, y1 - t)], 25.84, 27.12)):
        for a, c in zip(r[:-1], r[1:]): b.quad((*c, z0), (*a, z0), (*a, z1), (*c, z1), BASE, tint=100, lod=MID)
    for x0, x1, v0, v1, z in ((xw, xs, y0, y0 + t, 27.12), (xs - t, xs, y0 + t, 10.35, 27.12), (xs - t, xs, 10.35, 19.3, 25.84), (xs - t, xs, 19.3, y1 - t, 27.12), (xw, xs, y1 - t, y1, 27.12)): b.box(x0 - (.04 if x0 > xw else 0), x1 + .05, v0 - .05, v1 + .05, z, z + .18, "metal_panel_light", skip="L" if x0 == xw else "", tint=170, bevel=0, lod=MID)
    for v, z in ((10.35, 27.12), (19.3, 27.12)): b.quad(*[(x, v, w) for x, w in ((xs - t, 25.84), (xs, 25.84), (xs, z), (xs - t, z))][::-1 if v < 12 else 1], BASE, tint=88, lod=MID)
    uprights(k[0], (3.4, 6.8), ((18.6, 27.1),)); uprights(k[1], (3.4, 6.8), ((18.6, 27.1),)); uprights(k[2], (2.6, 6.0), ((18.6, 25.8),)); uprights(k[4], (3.3, 6.5), ((18.6, 27.1),)); [levels(f, (22.9,)) for f in (k[0], k[1], k[2], k[4])]
    b.quad((xw, y0 + t, 19.25), (xs - t, y0 + t, 19.25), (xs - t, y1 - t, 19.25), (xw, y1 - t, 19.25), "roof_membrane", tint=84, lod=MID); b.quad((xw, .9, 25.8), (xs, .9, 25.8), (xs, y1, 25.8), (xw, y1, 25.8), "hvac", tint=90, lod=FAR)
    for x0, x1, v0, v1 in ((xw + 3.0, xs - t, y0 + t, y0 + t + .7), (xs - t - .7, xs - t, y0 + t + .7, y1 - t - .7), (xw + 3.0, xs - t, y1 - t - .7, y1 - t)): b.box(x0, x1, v0, v1, 23.33, 23.40, "aluminium", bevel=0, lod=FINE)
    for y in (5.6, 11.0, 16.4):
        with b.at(93.95, y, 19.25, lod=MID) as p: p.cooling_tower(4.0, 5.2, 6.75)
    b.box(91.0, 91.95, 3.0, 19.0, 22.9, 24.5, "hvac", bevel=0, lod=FINE)                                       # pipes and boxes along the towers
