"""Anthropology Building (Emory no. 1460, OSM way/41109063): stucco science block of 1951 on Dickey Drive, with the entrance wing of the 1990s on Tull Plaza.

Frame: x runs to the right (south-west) along the street front, y into the building toward the plaza, z = world height. Eaves, ridge, tower and flat roofs from the 2018 lidar; street front
from the photograph of 24 April 2011; wing and tower from three photographs of 2005 and 2009 solved together (poses/anthropology.json): 1 to 5 cm. The plaza itself, its fences, the birch
planter and the covered stair with the link at the south-west end belong to quad_energy_plant.py."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from kit import *
from kit.mesh import GLASS, prism_mesh
from _quad_five import bond
from quad_carlos_hall import face, lip
from quad_modern_languages import weathered
from quad_white_hall import Store, level

SLUG = "anthropology" if not os.path.basename(__file__).startswith("_") else "_anthropology"
CR, TS, WP, BK, DK = "stucco_cream", "cast_stone_tan", "paint_white", "paint_black", "sign_dark"  # plaster, tan stone, white wood, railings, letters
TL = "roof_tile"                                                                                   # tiles; the tone of every slope: AGED
SP, GY, MV, PK, VN, FL_ = "stucco_ivory", "stucco_bright", "marble_plain", "marble_tull", "slate_slab", "marble_plain"   # slabs of the wing, porch, plinths, accents, light grey sheet metal without joints
ST, GT, JT, CO, PV = "concrete_stained", "paint_umber", "paint_grey", "walk_concrete", "step_concrete"
X0, X1, D, AX = .45, 42.60, 16.43, 21.38                                                          # walls of the old block, axis of the street front
BAYS = sorted(AX + s * (6.68 + 2.44 * k) for s in (-1, 1) for k in range(6)); ENDS = (2.60, 5.78, 8.215, 10.66, 13.83)
NE, SW = (2.44, 4.88, 7.32, 12.46), (30.46, 32.90, 35.35, 37.80, 40.26)                            # windows of the plaza side, left and right of the wing
FL = (-8.10, -4.37, -.45)                                                                        # floors
RING = [(-.82, -.82), (43.58, -.82), (43.58, 17.25), (-.82, 17.25)]; ZE, SOF = 3.205, 3.03         # edge of the tiles, soffit
AGED = {324: ("roof_tile_flat_brown", 30), 234: (TL, 245), 144: (TL, 215), 54: (TL, 45)}          # tone of the tiles by the direction of the slope: algae have darkened those away from the sun, the front is nearly black-brown; every slope beside the same slope of Tarbutton Hall in the aerial of 2025
SB = 235                                                                                          # tint of the slabs of the wing: 0.914 x 0.457 m, half bond
T4 = [(22.751, 17.467), (25.960, 17.467), (25.960, 20.676), (22.751, 20.676)]                      # stair tower
CX, CY, RB, RI, RW, RG = 24.588, 9.187, 16.64, 16.23, 15.44, 15.15                                 # centre of the porch; radius of its beam (front and back), of the wall behind it, of the glazing
PS, PE, FS, FR, FE = .148, -.5625, np.arcsin((25.96 - CX) / RW), -.3755, -.706                      # angles: ends of the beam, start of the wall, upper storey, end of the wall
PIER = (2.06, .203, -1.654, -5.246, -7.10, -8.96)                                                  # piers, metres along the beam from the angle 0
on = lambda f, r: (CX + r * np.sin(f), CY + r * np.cos(f))
CORN = Profile().to(.025, 0).to(.025, .055).to(.045, .062).to(.045, .10).to(.03, .105).cavetto(.12, .225).to(0, .33)
BELT = Profile().by(.02).by(.012, .012).by(0, .03).by(-.012).by(0, .20).cyma(.022, .05, n=3).by(0, .02).to(0, .33)


# ================================================================ helpers
class Old(Window):
    """White wooden sash window; the lower sash stands on the sill."""
    foot = False
    def _cells(self): xs, zs = super()._cells(); zs[0] = (0.0, zs[0][1]); return xs, zs
    def fill(self, p, mat):
        super().fill(p, mat); a, y = self.w / 2, self.depth; p.quad((-a, y, 0), (a, y, 0), (a, y + .08, 0), (-a, y + .08, 0), self.sill.get("mat") or self.mat, lod=FINE)   # the sill runs on under the lower sash
        for x in self.div_x: p.mbar(x, 0, x, self.frame, self.mullion, y + .001, y + .08, self.mat, lod=FINE)                                                       # and the uprights stand on it


class Lights(Store):
    """Frame of flat members with lights of any size, painted."""
    def __init__(self, w, h, lights, leaves=(), pairs=(), mat=WP, **kw): super().__init__(w, h, lights, leaves, pairs, **kw); self.mat = mat


def cells(xs, zs): return [(a, c, d, e) for a, c in xs for d, e in zs]


def seams(p, V=(), H=(), w=.010, y=-.006, mat=JT, tint=None):
    """Thin joints: uprights (x, z0, z1) and level ones (z, x0, x1)."""
    for x, a, c in V: p.quad((x - w / 2, y, a), (x + w / 2, y, a), (x + w / 2, y, c), (x - w / 2, y, c), mat, lod=FINE, tint=tint)
    for z, a, c in H: p.quad((a, y, z - w / 2), (c, y, z - w / 2), (c, y, z + w / 2), (a, y, z + w / 2), mat, lod=FINE, tint=tint)


def slant(p, a, c, w=.010, y=-.0035, mat=JT):
    """Oblique joint between two points of the wall plane."""
    a, c = np.array(a, float), np.array(c, float); d = c - a; n = np.array([-d[1], d[0]]) / np.hypot(*d) * w / 2; q = [a - n, c - n, c + n, a + n]; p.quad(*[(u, y, v) for u, v in q], mat, lod=FINE)


def relief(p, g, out, mat, field=None, lod=MID, tint=None):
    """Flat piece of stone of any outline standing `out` proud, with a raised field on it: (margin, height). What the field covers is left out, so that light and shade are measured on the margin."""
    for q in getattr(g, "geoms", [g]):
        r = np.array(orient(q).exterior.coords)[:-1]
        if not field: p.plate(r, out, mat, lod=lod, tint=tint); continue
        i = q.buffer(-field[0], join_style=2); I = [np.array(orient(k).exterior.coords)[:-1] for k in getattr(i, "geoms", [i])]; f = lambda s: np.c_[s[:, 0], np.full(len(s), -out), s[:, 1]]
        if 1 in lod: p.plate(r, out, mat, lod=(1,), tint=tint)
        p.poly(f(r), mat, holes=[f(k[::-1]) for k in I], lod=FINE, tint=tint)
        for a, c in zip(r, np.roll(r, -1, 0)): p.quad((c[0], -out, c[1]), (a[0], -out, a[1]), (a[0], 0, a[1]), (c[0], 0, c[1]), mat, lod=FINE, tint=tint)
        with p.at(0, -out, 0) as s:
            for k in I: s.plate(k, field[1], mat, lod=FINE, bevel=field[1] * .8, tint=tint)


def under(p, G, d, lod, tint=150):
    """Underside of the eaves (points along the wall x points outward). Its shading looks outward, because the light that the street throws up to it is not part of the bake."""
    n, m = G.shape[:2]; k = np.arange((n - 1) * m).reshape(n - 1, m)[:, :-1].ravel(); N = np.array([d[1] * .8, -d[0] * .8, -.6]); p.emit(G.reshape(-1, 3), np.r_[np.c_[k, k + m, k + m + 1], np.c_[k, k + m + 1, k + 1]], np.broadcast_to(N, (n * m, 3)), G.reshape(-1, 3)[:, :2], WP, tint, lod=lod)


def closed(b, zlo=SOF):
    """White boards between the wall and the gutter, in pieces of about 2.4 m so that light and shade stay where they belong, and the board behind the gutter."""
    I = np.array([(X0, 0), (X1, 0), (X1, D), (X0, D)], float); O = np.array(RING, float)
    for i in range(4):
        j = (i + 1) % 4; L = float(np.hypot(*(I[j] - I[i])))
        for l, n, s in ((0, int(round(L / 2.4)), (0, .18, .5, 1)), (1, 3, (0, .5, 1)), (2, 1, (0, 1))):
            q = np.linspace(0, 1, n + 1)[:, None]; a, c = I[i] + (I[j] - I[i]) * q, O[i] + (O[j] - O[i]) * q; G = np.stack([np.c_[a + (c - a) * k, np.full(n + 1, zlo)] for k in s], 1); under(b, G, (I[j] - I[i]) / L, (l,))
    for m, h, lv in ((WP, -.045, FINE), (WP, -.002, (1,)), (GT, -.002, FAR)): b.sweep(RING, Profile(-.02, zlo - ZE).to(0, zlo - ZE).to(0, h).to(-.02, h), m, z=ZE, closed=True, lod=lv, min_out=(0, 0, 0))      # farther away it reaches up to the tiles, whose thick edge is missing there


def turn(g): return Polygon([(2 * AX - x, z) for x, z in g.exterior.coords])                       # mirror image about the axis of the entrance


def sheet(p, g, mat, wins=(), y=0.0, lod=ALL, tint=None, floor=-4.365):
    """Flat wall of any outline (x, z) with finished windows (part, x, foot, use) set into it."""
    for l in lod:
        q = g
        for w, x, z, *_ in wins:
            c = w.cell(l) if l < 2 else None
            if c: q = q.difference(box(x + c[0], z + c[2], x + c[1], z + c[3]))
        for k in getattr(q, "geoms", [q]):
            k = orient(k); at = lambda r: np.c_[np.array(r.coords)[:-1, 0], np.full(len(r.coords) - 1, y), np.array(r.coords)[:-1, 1]]; p.poly(at(k.exterior), mat, holes=[at(i) for i in k.interiors], lod=(l,), tint=tint)
    for i, (w, x, z, use, *fl) in enumerate(wins):
        kw = dict(use=use, floor=fl[0] if fl else floor, room=37 * i + 11); p.put(w.part(mat), x, y, z, lod=MID, **kw)
        if 2 in lod: p.put(w.painted(mat, 128, 2), x, y, z, lod=FAR, **kw)


def chop(P, N, T, E, I, k, step):
    """Cuts a mesh along the planes x = n * step, so that long flat pieces can follow a curve."""
    V = np.c_[P, N, T, k]; c = V[I, 0]; lo, hi = np.floor(c.min(1) / step + 1e-6), np.ceil(c.max(1) / step - 1e-6); far = hi - lo > 1; new, own, tri, n = [], [], [], len(V)
    def half(q, x, s):
        out = []
        for a, e in zip(q, np.roll(q, -1, 0)):
            u, v = s * (a[0] - x), s * (e[0] - x)
            if u >= -1e-9: out.append(a)
            if (u > 1e-9 and v < -1e-9) or (u < -1e-9 and v > 1e-9): out.append(a + (e - a) * u / (u - v))
        return np.array(out)
    for t, a, e in zip(I[far], lo[far], hi[far]):
        for j in range(int(a), int(e)):
            s = half(V[t], j * step, 1); s = half(s, (j + 1) * step, -1) if len(s) > 2 else s
            if len(s) > 2: tri += [(n, n + m, n + m + 1) for m in range(1, len(s) - 1)]; new.append(s); own += [t[0]] * len(s); n += len(s)
    if not new: return P, N, T, E, I, k
    V = np.concatenate([V] + new); E = np.concatenate([E, E[own]]); return V[:, :3], V[:, 3:6], V[:, 6:8], E, np.concatenate([I[~far], np.array(tri, np.int64)]), V[:, 8]


class Arc:
    """What is drawn flat here (x to the right as seen from the plaza, out = -y) is laid round the centre of the porch: y = 0 at the radius R, x = 0 at the angle f0. Panes stay flat."""
    def __init__(self, b, R, f0, step=(.75, 3.2, 6.0)): self.b, self.R, self.f0, self.step, self.t = b, R, f0, step, Part(b._seed)
    def __enter__(self): return self.t
    def __exit__(self, kind, *_):
        if kind: return
        for l in ALL:
            P, N, T, E, I = self.t.geo[l].arrays()
            if not len(I): continue
            k = P[:, 0].copy(); g = np.isin(E[:, 0], sorted(GLASS))
            if g.any():
                J = I[g[I[:, 0]]]; n = len(P); _, c = connected_components(coo_matrix((np.ones(2 * len(J)), (np.r_[J[:, 0], J[:, 1]], np.r_[J[:, 1], J[:, 2]])), (n, n)), directed=False); m = np.bincount(c, P[:, 0]) / np.bincount(c); k[g] = m[c[g]]
            P, N, T, E, I, k = chop(P, N, T, E, I, k, self.step[l]); f, k, r = self.f0 - P[:, 0] / self.R, self.f0 - k / self.R, self.R - P[:, 1]
            self.b.emit(np.c_[CX + r * np.sin(f), CY + r * np.cos(f), P[:, 2]], I, np.c_[-N[:, 0] * np.cos(k) - N[:, 1] * np.sin(k), N[:, 0] * np.sin(k) - N[:, 1] * np.cos(k), N[:, 2]], T, E[:, 0], tint=E[:, 1], seed=E[:, 2], lod=(l,), uv_done=True)


def rim(r, a, e, n): return [on(f, r) for f in np.linspace(a, e, n)]


# ================================================================ windows of the old block
kw = dict(stile=.065, rail=.05, foot=.08); UPS, LOS = Sash(4, 3, 2, split=.586, **kw), Sash(4, 3, 3, split=.491, **kw); wood = dict(h=.08, out=.039, ext=0, mat=WP); slab_ = dict(h=.12, out=.039, ext=.08, mat=TS)
UP, LO = Old(1.21, 1.99, UPS, depth=.02, frame=.07, sill=wood, use="office"), Old(1.21, 2.37, LOS, depth=.02, frame=.07, sill=wood, use="office")                       # in the recessed strips
UC, LC = Old(1.21, 1.99, UPS, depth=.06, frame=.07, sill=wood, use="office"), Old(1.21, 2.37, LOS, depth=.06, frame=.07, sill=wood, use="office")                       # in stone frames
UR, LR = Old(1.21, 1.99, UPS, depth=.15, frame=.07, sill=slab_, use="lab"), Old(1.21, 2.37, LOS, depth=.15, frame=.07, sill=slab_, use="office")                        # plaza side and ends: straight in the wall
BR, BF = Old(1.21, 1.99, UPS, depth=.15, frame=.07, sill=slab_, use="lab", lod2=False), Old(1.215, 1.72, Sash(4, 2, 2, **kw), depth=.15, frame=.07, sill=slab_, use="lab", lod2=False)
W3 = Old(2.39, 1.99, UPS, div_x=[-.825, .825], lights={(i, 0): Sash(1, 3, 2, split=.586, stile=.04, rail=.05, foot=.08) for i in (0, 2)}, depth=.15, frame=.07, mullion=.16, sill=slab_, use="stair")
LAND = Old(1.10, 1.99, UPS, depth=.05, frame=.06, sill=dict(h=.10, out=.04, ext=.05, mat=TS), use="stair", lod2=False)
VENT = Window(1.0, .27, Louver(pitch=.09), depth=.06, frame=.04, mat=WP, lod2=False)
YARD = Door(1.30, 2.15, leaves=2, leaf=Leaf("gp", (.45,)), mat="paint_charcoal", depth=.06, use="stair", kind="service", lod2=False)


def main_block(b):
    w = b.walls([(X0, 0), (X1, 0), (X1, D), (X0, D)], SOF, [-8.6, -9.4, -9.4, -7.8], CR, name="old block"); f = w.front
    for i, x in enumerate(BAYS):
        n = f.recess(Void(1.215, 5.88, depth=.115, passage=False), x - X0, -3.57); r = (i // 2) * 29 % 251
        n.put(LO, n.L / 2, -3.47, room=r + 3, floor=FL[1]); n.put(UP, n.L / 2, .32, room=r + 101, floor=FL[2])
        if x > 27: f.put(BF, x - X0, -6.80, room=r + 57, floor=FL[0])
    for x in (AX - 3.09, AX, AX + 3.09): f.put(UC, x - X0, .32, floor=FL[2])
    for x in (AX - 3.09, AX + 3.09): f.put(LC, x - X0, -3.47, floor=FL[1])
    # plaza side: seen on pictures of 1951, the part beside the tower and the north-east end also today
    g = w.back; U = lambda x: X1 - x
    for x, yard in ((9.89, -8.05), (27.65, -8.36)):
        g.put(W3, U(x), .32, floor=FL[2]); n = g.recess(Void(1.80, -1.05 - yard, depth=.115, passage=False), U(x), yard - .02); n.put(LAND, n.L / 2, -4.81, floor=-6.2); n.put(YARD, n.L / 2 + (.25 if x < 20 else -.1), yard, floor=FL[0])
        with g.on(U(x)) as p:
            for s in (-1, 1): p.put(LAMP, s * 1.12, 0, -5.75)
    for x in NE + SW:
        g.put(LR, U(x), -3.47, floor=FL[1]); g.put(BR, U(x), -6.96, floor=FL[0])
        if x < 20 or x in (30.46, 40.26): g.put(UR, U(x), .32, floor=FL[2])
        if x in (30.46, 40.26): g.put(VENT, U(x), -.42)
    for f2, s in ((w.right, 1), (w.left, -1)):
        for y in ENDS:
            u = y if s > 0 else D - y
            if s > 0 and y == ENDS[-1]: f2.put(LINK, u, -.49, floor=-.49)
            else: f2.put(UR, u, .32, floor=FL[2])
            f2.put(LR, u, -3.47, floor=FL[1])                                                                              # below them the plaza of the energy plant lies against the wall
    b.sweep([(AX - 5.23, 0), (X0 + .76, 0)][::-1], BELT, TS, z=-3.90, lod=MID); b.sweep([(AX + 5.23, 0), (X1 - .76, 0)], BELT, TS, z=-3.90, lod=MID)
    for a, c in ((AX - 4.52, 19.62), (23.14, AX + 4.52)): b.sweep([(a, 0), (c, 0)], BELT, TS, z=-3.90, lod=MID)
    strips(b); eave(b, w); w.band(2.70, CORN, WP, tint=150); return w


LAMP = Part()
LAMP.box(-.045, .045, -.02, 0, -.10, .10, BK, skip="B", lod=FINE); LAMP.pipe([(0, 0, .04), (0, -.12, .07), (0, -.16, .0)], .012, BK, n=(6,), lod=FINE); LAMP.revolve(Profile(.10, -.09).to(.085, -.03).to(.02, .01), BK, n=(8,), lod=FINE)
LINK = Door(1.21, 2.79, leaves=1, leaf=Leaf("g", ()), transom=.55, mat="bronze_dark", depth=.15, use="stair")


def strips(b):
    """Smooth raised strips with short level grooves: beside the entrance and round all corners."""
    o, m, h, dz = .045, .055, .035, .4157
    def leg(a, c, z0):                                                                             # one face between two plan points, stone on the left
        L = float(np.hypot(c[0] - a[0], c[1] - a[1]))
        with b.at(a[0], a[1], 0, rot=float(np.degrees(np.arctan2(c[1] - a[1], c[0] - a[0])))) as p:
            g = [2.715 - dz * k for k in range(1, int((2.715 - z0) / dz))]; H = [[(m, z), (L - m, z), (L - m, z + h), (m, z + h)] for z in g]
            p.poly([(0, 0, z0), (L, 0, z0), (L, 0, 2.72), (0, 0, 2.72)], TS, holes=[[(x, 0, z) for x, z in q[::-1]] for q in H], lod=FINE); p.quad((0, 0, z0), (L, 0, z0), (L, 0, 2.72), (0, 0, 2.72), TS, lod=COARSE if abs(L - .71) < .01 else (1,))
            for q in H: lip(p, q, 0, .028, TS); p.quad(*[(x, .028, z) for x, z in q], TS, lod=FINE, tint=20)
            [p.quad((m, -.02, z), (L - m, -.02, z), (L - m, -.02, z + h), (m, -.02, z + h), "stucco_taupe", lod=(1,), tint=90) for z in g if abs(L - .71) < .01]
    w = .76
    for x in (AX - 5.23, AX + 4.52): zf = -7.2 if x < AX else -7.8; leg((x, -o), (x + .71, -o), zf); [b.quad((e, -c, zf), (e, -d, zf), (e, -d, 2.72), (e, -c, 2.72), TS, lod=MID) for e, c, d in ((x, 0, o), (x + .71, o, 0))]
    for (x, y), z in (((X0, 0), -5.6), ((X1, 0), -8.3), ((X1, D), -9.2), ((X0, D), -8.0)):
        sx, sy = (-1 if x == X0 else 1), (-1 if y == 0 else 1); c = (x + sx * o, y + sy * o); a, e = (x - sx * w, c[1]), (c[0], y - sy * w)      # along x, along y
        for q, r in ((a, c), (c, e)) if sx == -sy else ((e, c), (c, a)): leg(q, r, z)
        for (px, py), (qx, qy) in (((a[0], y), a), ((x, e[1]), e)):
            q = [(px, py, z), (qx, qy, z), (qx, qy, 2.72), (px, py, 2.72)]; n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])); away = np.array([px - x, py - y, 0]) * (1 if (px, py) == (a[0], y) else 1); b.quad(*(q if n @ away > 0 else q[::-1]), TS, lod=MID)


def eave(b, w):
    """White soffit with flat brackets and dark louvres, brown gutter, downpipes with a swan neck."""
    step = .842
    def side(x, y, rot, L, c, vents, skip=()):                                                     # c: position of a bracket
        with b.at(x, y, 0, rot=rot) as p:
            ks = np.arange(np.ceil((.25 - c) / step), np.floor((L - .25 - c) / step) + 1) * step + c
            for u in ks:
                if any(a < u < e for a, e in skip): continue
                p.box(u - .15, u + .15, -.66, -.14, SOF - .058, SOF, WP, skip="TBD", lod=FINE, tint=150); under(p, np.array([[(u + s, y, SOF - .058) for y in (-.14, -.66)] for s in (-.15, .15)]), (1, 0), FINE)
            for u in vents:
                if not any(a < u < e for a, e in skip): p.quad((u - .21, -.29, SOF - .004), (u + .21, -.29, SOF - .004), (u + .21, -.66, SOF - .004), (u - .21, -.66, SOF - .004), "louver", lod=FINE, tint=70)
    v = [s * k * step for k in (2.5, 7.5, 12.5, 17.5, 22.5) for s in (-1, 1)]
    side(X0, 0, 0, X1 - X0, AX - X0, [AX - X0 + u for u in v]); side(X1, D, 180, X1 - X0, X1 - AX, [X1 - AX + u for u in v], [(X1 - 26.7, X1 - 22.0)]); side(X1, 0, 90, D, D / 2, [D / 2 - 2.5 * step, D / 2 + 2.5 * step]); side(X0, D, -90, D, D / 2, [D / 2 - 2.5 * step, D / 2 + 2.5 * step])
    def pipe(x, y, rot, foot, neck=True):
        with b.at(x, y, 0, rot=rot) as p:
            p.pipe([(0, -.86, 3.03), (0, -.86, 2.93), (0, -.70, 2.80), (0, -.24, 2.66), (0, -.10, 2.55), (0, -.10, foot)], .0425, GT, n=(8,), caps=False, lod=FINE); p.pipe([(0, -.80, 2.94), (0, -.10, 2.60), (0, -.10, foot)], .0425, GT, n=(0, 3), caps=False, lod=(1,))
            for z in (2.25, -.77, -3.2): p.box(-.06, .06, -.16, 0, z, z + .035, GT, skip="B", lod=FINE)
    pipe(15.73, 0, 0, -5.6); pipe(27.05, 0, 0, -7.5); pipe(13.95, D, 180, -8.2); pipe(36.70, D, 180, -8.5); pipe(1.45, D, 180, -7.4)
    with b.at(26.05, D, 0, rot=180) as p: p.box(-.16, .16, -1.05, -.17, 2.86, 3.02, GT, lod=MID); p.pipe([(0, -.35, 2.9), (0, -.12, 2.6), (0, -.12, -8.45)], .05, GT, n=(8, 4, 0), caps=False)


def roof(b, w):
    NW, SE = (9.9, 19.1, .62, 2.72), (13.3, 23.1, 13.3, 15.6); hole = lambda q: [(q[0], q[2]), (q[1], q[2]), (q[1], q[3]), (q[0], q[3])]
    r = b.roof(RING, z=ZE, pitch=26.5, mat=TL, holes=[hole(NW), hole(SE)]); closed(b); r.gutter(P.gutter(h=.15, out=.13), GT, drop=.055)
    for (xa, xb, ya, yb), m, tm in ((NW, "roof_membrane", 118), (SE, "copper_brown", 80)):        # sunk troughs, open to the sky; the machines in them are in roofs/anthropology.json
        zf, h = 3.05, lambda y: float(r.height((xa + xb) / 2, y)); a, c = h(ya), h(yb); g = .09; b.quad((xa, ya, zf), (xb, ya, zf), (xb, yb, zf), (xa, yb, zf), "roof_tpo", lod=MID, tint=110); b.quad((xa, ya, a), (xb, ya, a), (xb, yb, c), (xa, yb, c), TL, lod=FAR)
        b.quad((xa, yb, zf), (xb, yb, zf), (xb, yb, c - g), (xa, yb, c - g), m, lod=MID, tint=tm); b.quad((xa, yb, c - g), (xb, yb, c - g), (xb, yb, c), (xa, yb, c), DK, lod=MID); b.quad((xb, ya, zf), (xa, ya, zf), (xa, ya, a), (xb, ya, a), m, lod=MID, tint=tm)      # under the upper tiles it is dark
        b.quad((xa, ya, zf), (xa, yb, zf), (xa, yb, c), (xa, ya, a), "roof_membrane", lod=MID, tint=100); b.quad((xb, yb, zf), (xb, ya, zf), (xb, ya, a), (xb, yb, c), "roof_membrane", lod=MID, tint=128)
        if ya > 8:
            for x, s in ((xa, -1), (xb, 1)): b.quad(*[(x + s * q, y, h(y) + .035) for q, y in ((.10, ya - .12), (.10, yb + .1), (-.02, yb + .1), (-.02, ya - .12))][::s], "terracotta_red", lod=MID, tint=0)
            b.box(xa - .02, xb + .02, ya - .02, ya + .09, a - .36, a + .03, "terracotta_red", lod=MID, tint=0); b.quad(*[(x, ya + .02, z) for x, z in ((xb, a - 1.05), (xa, a - 1.05), (xa, a - .36), (xb, a - .36))], "paint_umber", lod=MID); [b.quad((xb, ya + .05, a - .42 - .13 * k), (xa, ya + .05, a - .42 - .13 * k), (xa, ya + .024, a - .36 - .13 * k), (xb, ya + .024, a - .36 - .13 * k), "metal_taupe", lod=FINE) for k in range(1, 5)]
            n = 2 * round((xb - xa) / .30); q = [(xa + (xb - xa) * k / n, a - .52 + (.045 if k % 2 else 0)) for k in range(n + 1)]; b.poly([(x, ya + .16, z + .09) for x, z in q] + [(x, ya + .16, z) for x, z in q[::-1]], FL_, lod=FINE)
        lo, sg = (ya, -1) if ya < 8 else (yb, 1); zl = min(a, c); b.box(xa - .03, xb + .03, min(lo - sg * .006, lo + sg * .05), max(lo - sg * .006, lo + sg * .05), zl - .03, zl + .022, FL_, skip="D", lod=FINE)
    for x in (8.12, 34.59):
        with b.at(x, 8.23, 7.78) as p: p.revolve(Profile(.16, -.12).to(.16, .02).to(.09, .07).to(.10, .14).to(.05, .20).to(.0, .22), "roof_tile", n=(8, 0, 0), tint=70)
    # chimney of the laboratories: plastered block, rusty cap, six steel flues
    IV, zt = "stucco_ivory", 9.37; b.box(8.32, 11.45, 8.05, 8.76, 7.0, zt, IV, skip="D", tint=150); b.box(8.26, 11.51, 7.99, 8.82, zt, zt + .04, "copper_brown", tint=84); b.box(8.30, 11.47, 8.03, 8.78, zt + .04, zt + .09, "copper_brown", skip="D", lod=MID, tint=84); b.box(8.29, 11.48, 8.02, 8.79, 7.0, 7.96, IV, skip="D", lod=FINE, tint=140)
    for y, s in ((8.05, -1), (8.76, 1)):
        for x, w in ((8.355, .07), (9.45, .10), (10.03, .10), (11.415, .07)): b.box(x - w / 2, x + w / 2, min(y, y + s * .035), max(y, y + s * .035), 7.4, zt, IV, skip="TD", lod=FINE, tint=160)
        rng = np.random.default_rng(3); streak = lambda x, w, h, k, c, t: b.tris([(x - w / 2, y + s * k, zt), (x + w / 2, y + s * k, zt), (x + rng.uniform(.0, .3) * w, y + s * k, zt - h), (x - rng.uniform(.0, .3) * w, y + s * k, zt - h * .96)], [[0, 2, 1], [0, 3, 2]] if s < 0 else [[0, 1, 2], [0, 2, 3]], c, tint=t, lod=FINE)
        streak(11.30, .17, 1.38, .0035, "stucco_tan", 60); streak(11.32, .055, 1.25, .007, "copper_brown", 230)
        for x in np.r_[np.linspace(8.5, 9.34, 6), np.linspace(9.55, 9.95, 3), np.linspace(10.15, 11.1, 7)] + rng.uniform(-.05, .05, 16): h = rng.uniform(.12, .42); streak(x, rng.uniform(.04, .08), h, .0035, "stucco_tan", 70); streak(x, .014, h * .6, .007, "copper_brown", 230)
    for i, x in enumerate((11.27, 10.76, 10.23, 9.74, 9.23, 8.74)):
        with b.at(x, 8.40, zt + .09) as p:
            m, h, r0 = ("metal_taupe_light" if i in (0, 2) else "aluminium"), .87 + .02 * (i % 3), .092 if i == 2 else .115; t = np.linspace(0, 2 * np.pi, 13)[:-1]
            p.revolve(Profile(r0 - .02, 0).to(r0 - .02, .09).to(r0 + .012, .10).to(r0 + .012, .14), "copper_brown", n=(10, 0, 0), tint=170); p.revolve(Profile(r0, .14).to(r0, h).to(r0 - .008, h).to(r0 - .008, h - .10), m, n=(12, 0, 0), tint=140, caps=False); p.poly(np.c_[np.cos(t) * r0, np.sin(t) * r0, np.full(12, h - .10)], DK, lod=FINE); p.box(-r0 * .9, r0 * .9, -r0 * .9, r0 * .9, 0, h, m, skip="D", lod=(1,))
    for x, y in ((17.48, 4.36), (24.37, 7.54), (28.87, 1.12), (8.03, 1.59)):
        with b.at(x, y, float(r.height(x, y))) as p: p.revolve(Profile(.055, -.1).to(.055, .16).to(.11, .17).to(.10, .22).to(.0, .25), WP, n=(8, 0, 0)); p.box(-.16, .16, -.16, .12, -.09, .03, WP, skip="D", lod=FINE)
    return r


# ================================================================ entrance on the street
CAPP = Profile().by(.012).torus(.05, .018).by(-.006).by(0, .06).by(.012).cyma(.045, .085, True).by(.012).by(0, .06).to(0, .29)
ENT = Profile().by(.018).by(0, .03).cyma(.075, .115, True).by(.03).by(0, .02).by(.075).by(0, .16).by(.012).cyma(.07, .085).by(0, .04).to(0, .45)
HOOD = Profile().by(.012).by(0, .02).cyma(.04, .05, True).by(.035).by(0, .055).by(.01).cyma(.035, .05).by(0, .025).to(0, .20)
ARCHI = Profile(.20, 0).to(.20, .085).to(.165, .10).to(.150, .10).to(.140, .07).to(.090, .055).to(.080, .035).to(.030, .025).to(.018, .012).to(0, .012).to(0, -.02)


def entrance(b, w):
    f = w.front; PO = .10; both = lambda g: (g, turn(g))
    n = f.recess(Void(1.78, 3.11, depth=1.05, passage=False, reveal=TS), AX - X0, -4.38, mat=TS)
    side = [(20.58, 20.80), (21.96, 22.18)]; rows = [(-2.58, -2.30), (-3.23, -2.66), (-3.88, -3.30), (-4.23, -3.94)]; leaf = [(-2.77, -2.45), (-3.25, -2.93), (-3.73, -3.49), (-4.21, -3.96)]; o = lambda q: [(a - AX, c - AX, d + 4.38, e + 4.38) for a, c, d, e in q]
    door = Lights(1.78, 2.74, o(cells(side, rows) + cells([(21.02, 21.30), (21.47, 21.75)], leaf) + cells([(21.12, 21.355), (21.405, 21.64)], [(-2.17, -1.955), (-1.90, -1.69)])), [(20.85 - AX, 21.91 - AX, 0, 2.11, 1)], [(20.85 - AX, 21.91 - AX, 0, 2.11)], mat=WP, depth=.036, use="lobby")
    n.put(door, n.L / 2, -4.38, floor=FL[1]); level(b, [(20.53, -.02), (22.23, -.02), (22.23, 1.04), (20.53, 1.04)], -4.374, CO, lod=MID)
    with b.at() as p:
        for a, c in ((20.49, 20.98), (21.78, 22.27)): p.box(a, c, .25, 1.06, -2.27, -1.60, TS, skip="B", lod=MID); m = (a + c) / 2; seams(p, [(m - .10, -2.11, -1.91), (m + .10, -2.11, -1.91)], [(-2.11, m - .1, m + .1), (-1.91, m - .1, m + .1)], w=.007, y=.248)
        with p.at(uv=(1.3, .4)) as q: q.box(20.48, 22.28, .02, .32, -1.68, -1.25, PK, skip="BT")
        p.letters("ANTHROPOLOGY", .118, DK, x=21.425, z=-1.54, y=.017, width=1.39)
        # body of the frame, architrave round the opening
        p.surround([(22.28, -4.38), (22.28, -1.27), (20.50, -1.27), (20.50, -4.38)], ARCHI, TS); 
        big = Polygon([(20.30, -.86), (20.66, -.86), (20.855, -1.245), (20.965, -1.25), (20.755, -.47), (20.30, -.47)]); mid = Polygon([(20.80, -.47), (21.01, -1.25), (21.18, -1.25), (21.10, -.47)])
        for g in both(big) + both(mid): relief(p, g, PO, TS, (.028, .012))
        key = Polygon([(21.25, -1.27), (21.51, -1.27), (21.60, -.42), (21.16, -.42)]); relief(p, box(20.30, -1.25, 22.46, -.44).difference(unary_union([*both(big), *both(mid), key]).buffer(-.004)), .035, TS)
        for g in both(box(19.70, -.80, 20.26, -.47)): relief(p, g, PO + .03, TS, (.035, .012))
        for x0, x1 in ((19.70, 20.26), (22.50, 23.06)):                                              # rusticated pilasters
            p.box(x0 + .008, x1 - .008, -PO, 0, -4.90, -.45, TS, skip="BT", lod=MID); p.sweep([(x0, 0), (x0, -PO - .02), (x1, -PO - .02), (x1, 0)], CAPP, TS, z=-1.15, lod=MID, tol=(0, .05, .3))
            for k in range(8): z = -1.17 - .402 * k - .365; relief(p, box(x0, z, x1, z + .365), PO + .03, TS, (.05, .014), lod=FINE); p.quad((x0, -PO - .02, z - .037), (x1, -PO - .02, z - .037), (x1, -PO - .02, z), (x0, -PO - .02, z), "stucco_taupe", lod=(1,), tint=90)
        # keystone with reeds, broader and further out at the top
        S = np.array([(-1, 0), (-1, .62), (-.84, .84), (-.34, .52), (-.30, 1.0), (-.12, 1.0), (-.08, .66), (.08, .66), (.12, 1.0), (.30, 1.0), (.34, .52), (.84, .84), (1, .62), (1, 0)]); ring = lambda z, a, o: np.c_[AX + S[:, 0] * a, -o * S[:, 1], np.full(len(S), z)]
        p.grid(np.stack([ring(-1.262, .13, .135), ring(-.36, .235, .20), ring(-.27, .245, .21)], 1), TS, sharp_u=range(1, 13), lod=FINE); p.poly(ring(-1.262, .13, .135)[::-1], TS, lod=FINE); p.plate([(21.25, -1.26), (21.51, -1.26), (21.62, -.30), (21.14, -.30)], .16, TS, lod=(1,))
        p.sweep([(19.70, 0), (19.70, -PO - .03), (23.06, -PO - .03), (23.06, 0)], ENT, TS, z=-.45); seams(p, [(x, -.20, -.06) for x in (20.62, 21.52, 22.42)], w=.008, y=-PO - .03 - .225)
        # flared foot of the middle window and its frame
        t = np.linspace(0, 1, 9); cur = lambda s, xa, xb: [(xa + (xb - xa) * (1 - np.cos(q * np.pi / 2)) ** 1.15, 1.15 - .82 * np.sin(q * np.pi / 2) ** 1.05) for q in t]; L, R = cur(0, 20.50, 19.80), cur(0, 22.26, 22.96)
        relief(p, Polygon([(19.72, 0), (23.04, 0), (23.04, .25), (22.96, .25)] + R[::-1] + [(22.0, 1.15), (22.0, .3), (20.76, .3), (20.76, 1.15)] + L + [(19.80, .25), (19.72, .25)]), .035, TS)
        out, ear = box(20.555, .25, 22.205, 2.50), unary_union([box(20.555, .25, 22.205, 2.50), box(20.50, 2.18, 22.26, 2.50)]); hole = box(AX - .605, .2, AX + .605, 2.31); relief(p, ear.difference(hole), .075, TS); relief(p, ear.difference(ear.buffer(-.045, join_style=2)).difference(box(20.56, .2, 22.20, .30)), .095, TS, lod=FINE)
        p.sweep([(20.50, 0), (20.50, -.08), (22.26, -.08), (22.26, 0)], HOOD, TS, z=2.50, lod=MID); p.sweep([(20.54, 0), (20.54, -.05), (22.22, -.05), (22.22, 0)], P.sill(.12, .07), TS, z=.13, lod=MID)
        # frames of the other four windows of the middle part
        for x in (AX - 3.09, AX + 3.09):
            hole = box(x - .605, -9, x + .605, 2.31); g = box(x - .80, .24, x + .80, 2.53); relief(p, g.difference(hole), .045, TS); relief(p, g.difference(g.buffer(-.035, join_style=2)).difference(box(x - .765, .2, x + .765, .28)), .065, TS, lod=FINE); p.sweep([(x - .815, 0), (x - .815, -.03), (x + .815, -.03), (x + .815, 0)], P.sill(.11, .06), TS, z=.13, lod=MID)
            hole = box(x - .605, -9, x + .605, -1.10); g = unary_union([box(x - .78, -3.57, x + .78, -.92), box(x - .845, -1.30, x + .845, -.92)]); relief(p, g.difference(hole), .045, TS); relief(p, g.difference(g.buffer(-.035, join_style=2)).difference(box(x - .745, -3.6, x + .745, -3.50)), .065, TS, lod=FINE)
        for s in (-1, 1): lantern(p, AX + s * 1.97)


def lantern(p, x):
    """Black carriage lamp on a scrolled bracket."""
    with p.at(x, 0, 0) as q:
        with q.at(lod=MID) as s: s.lantern(0, -.30, -2.17, .115, .62, BK)
        q.box(-.05, .05, -.025, 0, -2.62, -2.20, BK, skip="B", lod=FINE); q.pipe([(0, -.02, -2.55), (0, -.12, -2.57), (0, -.24, -2.48), (0, -.30, -2.34), (0, -.30, -2.16)], .016, BK, n=(6, 0, 0)); q.pipe([(0, -.02, -2.27), (0, -.10, -2.24), (0, -.16, -2.31), (0, -.13, -2.40), (0, -.08, -2.36)], .010, BK, n=(5,), lod=FINE)
        q.pipe([(0, -.30, -1.58), (0, -.30, -1.40)], .010, BK, n=(5,), lod=FINE); q.mark("light", 0, -.30, -1.92, light="lantern")


# ================================================================ steps, ramp and fence on the street
def panel(p, h=.97, w=.27, lod=MID):
    """Upright of the railing: two posts with a thin bar between them and cross bars, two of them heavy."""
    for x in (-w / 2, w / 2): p.box(x - .022, x + .022, -.022, .022, -.05, h, BK, skip="D", lod=FINE)
    if 1 in lod: flat_post(p, 0, 0, .05, 0, 0, h)
    p.box(-.008, .008, -.008, .008, .12, h, BK, skip="TD", lod=FINE)
    for z, t in ((h - .022, .022), (h - .15, .007), (h - .255, .018), (h - .43, .007), (h - .57, .018), (.12, .007)): p.box(-w / 2 + .02, w / 2 - .02, -t, t, z - t, z + t, BK, skip="LR", lod=FINE)


def flat_post(p, x, y, dx, dy, z0, z1):
    """Post of a fence in the middle distance: one flat bar, drawn from both sides."""
    a, c, d, e = (x - dx, y - dy, z0), (x + dx, y + dy, z0), (x + dx, y + dy, z1), (x - dx, y - dy, z1); p.quad(a, c, d, e, BK, lod=(1,)); p.quad(d, c, a, e, BK, lod=(1,))


def fence(b, path, h=1.10, k=8, posts=(), mid=True):
    """Fence of eight level bars; posts: (metres along the path, True for a pair of posts with a thin bar between them). mid: draw the posts in the middle distance, too, a pair as one."""
    q = np.asarray(path, float); S = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]; at = lambda s: np.array([np.interp(s, S, q[:, i]) for i in range(3)])
    flat = (.022, 0) if np.ptp(q[:, 0]) > np.ptp(q[:, 1]) else (0, .022)
    for i in range(k): b.bar(q + [0, 0, h * (1 - i / k)], .045 if i in (0, 2) else .012, .035 if i in (0, 2) else .022, BK, lod=MID if i in (0, 2) else FINE)
    for s, two in posts:
        for d in (-.15, .15) if two else (0,): x, y, z = at(s + d); b.box(x - .022, x + .022, y - .022, y + .022, z - .1, z + h, BK, skip="D", lod=FINE)
        if mid: x, y, z = at(s); flat_post(b, x, y, *(v * (1.8 if two else 1) for v in flat), z - .1, z + h)
        if two: x, y, z = at(s); b.box(x - .008, x + .008, y - .008, y + .008, z + .08, z + h, BK, skip="TD", lod=FINE)
    for a, c in zip(q, q[1:]):
        w = [tuple(a), tuple(c), (*c[:2], c[2] + h), (*a[:2], a[2] + h)]; b.collide_quad(*w); b.collide_quad(*w[::-1])


def approach(b):
    Z = -4.38; g = [(19.20, -.04), (19.20, -3.20), (23.03, -3.20), (23.82, -1.30), (23.82, -.04)]; CK = "road_concrete"
    b.extrude(g, -7.9, Z - .17, "stucco_ivory", top=False, tint=140); level(b, [(19.48, -.04), (19.48, -2.92), (23.146, -2.92), (23.82, -1.30), (23.54, -1.30), (23.54, -.04)], Z, CO, collide=False); b.poly([(23.03, -3.20, Z), (23.146, -2.92, Z), (23.03, -2.92, Z)], TS, tint=100, lod=MID); lipp = Profile(-.28, 0).to(.03, 0).to(.03, .17).to(-.28, .17); b.sweep(g[:3], lipp, TS, z=Z - .17, lod=MID, tint=100); b.sweep(g[3:], lipp, TS, z=Z - .17, lod=MID, tint=100)
    with b.at(0, -3.23, 0) as p: seams(p, [(x, Z - .165, Z - .004) for x in (19.60, 19.91, 20.41, 20.72, 21.22, 21.53, 22.03, 22.34, 22.84)], w=.012)      # edge of stone blocks over a whitish wall with a ledge
    b.box(19.2, 23.05, -3.255, -3.19, -5.12, -5.01, CO, skip="B", lod=MID, tint=100)
    b.collide(*(lambda V, I: (V, I))(*prism_mesh(np.array(g), -8.4, Z)))
    for x in (19.92, 20.63, 21.34, 22.13, 22.96):
        with b.at(x, -3.05, Z) as p: panel(p)
    for x, y, r in ((19.56, -3.12, 0), (19.48, -1.33, 90), (19.48, -.33, 90), (23.50, -.95, 90), (23.50, -.32, 90)):                                # end of the ramp and both sides of the landing
        with b.at(x, y, Z, rot=r) as p: panel(p)
    b.pipe([(19.43, -3.12, -3.50), (19.60, -3.05, -3.65), (22.96, -3.05, -3.65)], .021, BK, n=(8, 3, 0))
    for x, z in ((19.48, -3.65), (23.50, -3.65)): b.pipe([(x, -1.33 if x < 20 else -.95, z), (x, -.06, z)], .021, BK, n=(8, 3, 0)); b.collide_quad((x, -1.4, Z), (x, 0, Z), (x, 0, Z + .95), (x, -1.4, Z + .95)); b.collide_quad((x, 0, Z), (x, -1.4, Z), (x, -1.4, Z + .95), (x, 0, Z + .95))
    b.collide_quad((19.3, -3.05, Z), (23.0, -3.05, Z), (23.0, -3.05, Z + .95), (19.3, -3.05, Z + .95)); b.collide_quad((23.0, -3.05, Z), (19.3, -3.05, Z), (19.3, -3.05, Z + .95), (23.0, -3.05, Z + .95))
    with b.at(23.433, -2.253, Z, rot=67.5) as p:                                                    # flight turned away from the front, down toward the south-west; rails and side walls as measured on the photograph
        n, rise, run, a = 7, .205, .325, 1.025; E = -n * run
        with p.at(tint=24) as q: q.steps(2 * a, n, rise=rise, run=run, mat=CO, landing=0, below=.45)
        for x0, x1, o in ((-a - .28, -a, [(0, 0), (-.20, 0), (-2.34, -1.44), (-2.42, -1.52)]), (a, a + .28, [(0, 0), (-.08, 0), (-.12, -.10), (-.75, -.44), (-1.63, -.87), (-2.47, -1.33), (-3.05, -1.55)])): p.slab([(0, -2.2)] + o + [(o[-1][0], -2.2)], x0, x1, CK, tint=90, lod=MID); p.collide_box(x0, x1, E - .1, 0, -2, -.35)
        x = -a - .14; p.pipe([(-.917, .123, .73), (x, -.06, .73), (x, -.25, .73), (x, -1.14, .15), (x, -2.39, -.75)], .021, BK, n=(8, 3, 0)); p.box(x - .022, x + .022, -1.232, -1.188, -.80, .10, BK, skip="D", lod=MID)
        with p.at(x, -2.50, -1.46, rot=90) as q: panel(q, 1.02, .225)
        x = a + .14; T = np.array([(x, .34, .98), (x, .05, .98), (x, -1.29, .23), (x, -2.52, -.42), (x, -2.71, -.44), (x, -3.0, -.44)])
        for k, h in enumerate((0, .14, .26, .41, .54, .67, .81)):
            p.bar(T - [0, 0, h], .045 if k in (0, 2) else .014, .035 if k == 0 else .05 if k == 2 else .02, BK, lod=FINE)
            if k == 0: p.bar(T[[0, 1, 3, 5]] - [0, 0, h], .045, .035, BK, lod=(1,))
        for y, z0, z1 in ((.32, -.05, .98), (.05, -.05, .98), (-1.29, -.75, .23), (-2.71, -1.55, -.44), (-2.98, -1.60, -.44)): p.box(x - .022, x + .022, y - .022, y + .022, z0, z1, BK, skip="D", lod=FINE); flat_post(p, x, y, 0, .022, z0, z1)
        for y, z0, z1 in ((.185, .17, .98), (-2.845, -1.25, -.44)): p.box(x - .008, x + .008, y - .008, y + .008, z0, z1, BK, skip="TD", lod=FINE)
        for (y0, z0), (y1, z1) in (((.3, .98), (.05, .98)), ((.05, .98), (-2.52, -.42)), ((-2.52, -.42), (-3.0, -.44))): w = [(x, y0, z0 - 1.05), (x, y1, z1 - 1.05), (x, y1, z1), (x, y0, z0)]; p.collide_quad(*w); p.collide_quad(*w[::-1])
        x = -a - .14; w = [(x, 0, -.3), (x, -2.4, -1.75), (x, -2.4, -.72), (x, 0, .75)]; p.collide_quad(*w); p.collide_quad(*w[::-1])
    b.ramp((19.20, -2.33, Z - .02), (13.90, -2.33, -4.93), 1.75, CO, curb=.10, below=1.1)
    for y in (-3.13, -1.53): fence(b, [(13.95, y, -4.92), (19.20, y, Z - .02)], h=.92, k=6, posts=[(.05, 0), (1.35, 0), (2.65, 0), (3.95, 0), (5.2, 0)], mid=False)
    b.quad((13.90, -3.20, -4.93), (13.90, -1.45, -4.93), (12.55, -1.45, -4.90), (12.55, -3.20, -4.90), CO); b.collide_quad((13.90, -3.20, -4.93), (13.90, -1.45, -4.93), (12.55, -1.45, -4.90), (12.55, -3.20, -4.90))
    # sunk area with the basement windows behind a fence that follows the slope
    xa, xb, y, zf = 23.84, 41.05, -1.06, -7.62; b.pit([(xa, y), (xb, y), (xb, -.03), (xa, -.03)], zf, open=True); level(b, [(xa, y - .02), (xb, y - .02), (xb, 0), (xa, 0)], zf, PV, lod=MID)
    st = np.array([xa, 26.9, 31.0, 34.9, xb]); top = np.interp(st, [24.17, 26.63, 27.0, 29.39, 33.68, 36.63, 41.05], np.array([-4.54, -4.75, -4.79, -4.98, -5.39, -5.66, -6.08])) - 1.10; top = np.maximum(top, [float(b.ground(x, y - .3)) + .03 for x in st])
    for (x, z), (u, v) in zip(zip(st, top), zip(st[1:], top[1:])): b.quad((u, y - .03, zf - .1), (x, y - .03, zf - .1), (x, y - .03, z - .28), (u, y - .03, v - .28), ST, lod=MID); b.collide_quad((x, y - .16, z - .9), (u, y - .16, v - .9), (u, y - .16, v), (x, y - .16, z)); b.collide_quad((x, y - .16, z), (u, y - .16, v), (u, y, v), (x, y, z))
    b.sweep(np.c_[st, np.full(len(st), y - .08), top - .3], Profile(-.08, 0).to(.08, 0).to(.08, .3).to(-.08, .3).to(-.08, 0), CK, lod=MID, tol=(0, 0, 0), min_out=(0, 0, 0)); x0 = st[0] + .30
    fence(b, [(x0, y - .08, float(np.interp(x0, st, top)))] + [(x, y - .08, z) for x, z in zip(st[1:], top[1:])], posts=[(x - x0, two) for x, two in ((25.33, 1), (26.83, 1), (28.12, 0), (29.42, 0), (31.05, 1), (32.75, 0), (34.42, 0), (36.06, 1), (37.7, 0), (39.35, 0), (40.88, 1))])
    b.quad((xb, 0, zf), (xb, y, zf), (xb, y, top[-1]), (xb, 0, top[-1]), ST, lod=MID); b.quad((xb + .16, y - .1, zf), (xb + .16, 0, zf), (xb + .16, 0, top[-1]), (xb + .16, y - .1, top[-1]), ST, lod=MID); b.quad((xb, y - .1, top[-1]), (xb + .16, y - .1, top[-1]), (xb + .16, 0, top[-1]), (xb, 0, top[-1]), CK, lod=MID); fence(b, [(xb, y - .08, top[-1]), (xb, -.06, top[-1])], posts=[(.95, 0)])


# ================================================================ porch on the plaza
def cage(p):
    a = np.linspace(0, 2 * np.pi, 17)[:-1]; p.pipe(np.c_[np.cos(a) * .115, np.full(16, -.115), np.sin(a) * .115], .011, WP, n=(5,), closed=True, lod=FINE)
    for t in (np.pi / 6, np.pi / 2, 5 * np.pi / 6): c, s = np.cos(t), np.sin(t); p.pipe([(c * r, y, s * r) for r, y in ((.122, -.04), (.118, -.11), (.075, -.18), (0, -.198), (-.075, -.18), (-.118, -.11), (-.122, -.04))], .009, WP, n=(5,), caps=False, lod=FINE)


def porch(b):
    S = lambda s: PS * RB - s; L = S(PE * RB); m = -3.45; both = lambda q: sorted({round(v, 3) for s in q for v in (S(s), S(2 * m - s))}); rng = np.random.default_rng(4); G, g, pg = GY, 12, 0
    with Arc(b, RB, PS, (.75, 4.5, 6.0)) as t:
        t.quad((0, 0, -1.433), (L, 0, -1.433), (L, 0, -.42), (0, 0, -.42), G, tint=g, lod=MID); t.quad((0, 0, -.42), (L, 0, -.42), (L, .018, -.40), (0, .018, -.40), G, tint=140, lod=FINE); t.quad((0, .018, -.42), (L, .018, -.42), (L, .018, -.13), (0, .018, -.13), G, tint=g, lod=MID)
        t.quad((0, .41, -1.433), (L, .41, -1.433), (L, 0, -1.433), (0, 0, -1.433), G, tint=g, lod=MID); t.quad((L, .41, -1.433), (0, .41, -1.433), (0, .41, -.05), (L, .41, -.05), G, tint=g, lod=MID); t.quad((1.06, 1.24, -1.0), (L, 1.24, -1.0), (L, .41, -1.0), (1.06, .41, -1.0), "plaster_ceiling", lod=MID)
        t.quad((0, 0, -1.433), (L, 0, -1.433), (L, 0, -.02), (0, 0, -.02), G, tint=g, lod=FAR); t.quad((0, 1.2, -1.433), (L, 1.2, -1.433), (L, 0, -1.433), (0, 0, -1.433), G, tint=80, lod=FAR); t.quad((0, 0, -.02), (L, 0, -.02), (L, .45, -.02), (0, .45, -.02), FL_, lod=FAR, tint=50)
        t.box(-.04, L + .04, -.04, .45, -.13, -.042, FL_, tint=50, lod=MID); [t.box(S(-.19 - .69 * k) - .02, S(-.19 - .69 * k) + .02, -.045, .455, -.135, -.036, FL_, tint=80, lod=FINE, skip="D") for k in range(-3, 14) if .1 < S(-.19 - .69 * k) < L - .1]
        t.box(L - .36, L, .40, 1.26, -1.433, -.05, G, skip="F", tint=g, lod=MID)
        # joints
        ends = both([-1.654 + .402, .203 + .402, .203 - .402, 2.06 + .402, 2.06 - .402, -1.654 - .402]); seams(t, [(x, -.72, -.42) for x in both([1.606, 1.064, .542, -.206, -.726, -1.251, -2.063, -2.757, -3.15])], [(-.715, 0, L)]); seams(t, [(x, -.40, -.13) for x in both([1.61, .55, -.21, -1.255, -2.06, -3.45])], y=.016)
        for a, c in (((-2.063, -.72), (-2.278, -1.19)), ((-2.757, -.72), (-2.857, -.955)), ((-4.143, -.72), (-4.043, -.955)), ((-4.837, -.72), (-4.622, -1.19))): slant(t, (S(a[0]), a[1]), (S(c[0]), c[1]))
        for s in PIER:
            with t.at(S(s), 0, 0, uv=tuple(rng.uniform(0, 9, 2))) as p: p.box(-.402, .402, -.078, 0, -1.433, -.724, PK, skip="B", lod=MID); p.quad((-.402, -.078, -1.433), (.402, -.078, -1.433), (.402, -.078, -.724), (-.402, -.078, -.724), PK, lod=FAR)
        for s in (1.13, -.73, -2.755, -4.145, -6.17, -8.03):
            rng.uniform(0, 9, 2)
            with t.at(S(s), 0, 0, uv=(.31, .57), tint=230) as p: p.box(-.075, .075, -.010, .018, -.393, -.136, VN, skip="B", lod=FINE); p.quad((-.075, -.010, -.393), (.075, -.010, -.393), (.075, -.010, -.136), (-.075, -.010, -.136), VN, lod=(1,))
        for a, c, k in ((S(-2.278), S(m), 0), (S(m), S(-4.622), 1)):                                  # gable of two slabs over the entrance
            with t.at(uv=(3.1 + 2.7 * k, 1.7)) as p: p.plate([(a, -1.433), (c, -1.433), (c, -.716 if k == 0 else -1.193), (a, -1.193 if k == 0 else -.716)], .082, PK, lod=MID)
        t.letters("ANTHROPOLOGY", .115, DK, x=S(-3.42), z=-1.30, y=-.085, width=1.42)
    for e, (f, rot) in enumerate(((PS, 90 - np.degrees(PS)), (PE, -90 - np.degrees(PE)))):            # end faces of the beam
        with b.at(*on(f, RB), 0, rot=rot) as p:
            x0, x1 = (-.41, 0) if e == 0 else (0, 1.2); p.quad((x0, 0, -1.433), (x1, 0, -1.433), (x1, 0, -.13), (x0, 0, -.13), GY, tint=g); lo, hi = (-.41, .035) if e == 0 else (-.035, .41); seams(p, H=[(-.715, x0, x1), (-.41, x0, x1)])
            with p.at(uv=(5.5 + e, 2.2)) as q: q.box(lo, hi, -.078, 0, -1.433, -.724, PK, skip="B", lod=MID)
    for i, s in enumerate(PIER):
        f = s / RB
        with b.at(*on(f, RB), 0, rot=180 - np.degrees(f)) as p:
            p.box(-.398, .398, 0, .328, -3.52, -1.433, GY, skip="TD", tint=pg, lod=MID); p.box(-.398, .398, 0, .328, -4.5, -1.433, GY, skip="TDB", tint=pg, lod=FAR)
            for z0 in (-2.609,): p.box(-.3995, .3995, -.0015, .3295, z0, z0 + .009, JT, skip="TD", lod=FINE, bevel=0)
            with p.at(uv=(1.37 * i, .61 * i)) as q: q.box(-.45, .45, -.06, .384, -4.95, -3.517, MV, skip="D", lod=MID)
            p.collide_box(-.45, .45, -.06, .384, -4.5, -1.4)
            with p.at(0, 0, -.58) as q: q.put(ROUND)
            p.mark("light", 0, -.2, -.58, light="spot")
    b.shadow(*prism_mesh(np.array(rim(RI, PS, PE, 7)[::-1] + rim(RB, PS, PE, 7)), -1.433, -.02))


ROUND = Part()
with ROUND.at() as _p:
    with _p.at(tilt=(90, 0)) as _q: _q.revolve(Profile(.125, 0).to(.125, .05).to(.10, .05).to(.10, .08).to(.085, .125).to(.05, .155).to(.0, .165), WP, n=(14, 0, 0))
    cage(_p); _p.box(-.11, .11, -.16, 0, -.11, .11, WP, skip="BD", lod=(1,))


# ================================================================ entrance wing
def small(w, cols, h, big=1):
    """White window of the upper storey: two rows of small lights over tall ones."""
    e, m = .03, .065; a = (w - 2 * e - (cols - 1) * m) / cols; xs = [(-w / 2 + e + k * (a + m), -w / 2 + e + k * (a + m) + a) for k in range(cols)]; t = h - 1.66
    bg = [(xs[0][0], xs[-1][1])] if big == 1 else [(xs[0][0], xs[cols // 2 - 1][1]), (xs[cols // 2][0], xs[-1][1])]
    return Lights(w, h, cells(xs, [(1.367 + t, 1.587 + t), (1.07 + t, 1.283 + t)]) + cells(bg, [(.055, .983 + t)]), depth=.21, use="office")


def bow(w, cols, z1, z0=-.05):
    """Window of the curved wall: one light wide panes, head 1.06."""
    e, m = .035, .065; a = (w - 2 * e - (cols - 1) * m) / cols; xs = [(-w / 2 + e + k * (a + m), -w / 2 + e + k * (a + m) + a) for k in range(cols)]; return Lights(w, z1 - z0, cells(xs, [(.603 - z0, .966 - z0), (.163 - z0, .532 - z0), (.055, .092 - z0)]), depth=.21, use="office")


STRING = Profile().by(.075).by(.015, .03).by(0, .05).to(0, .10)
LEDGE = Profile().by(.105).by(.015, .02).by(0, .045).to(0, .085)
CUSHION = Profile().by(.10).by(0, .13).by(-.035, .012).curve(.05, .22, True, 4).curve(-.055, .40, True, 5).to(.05, .81).to(0, .81)


def wing(b):
    G4 = -4.365; F0 = float(FS); X = lambda f: (F0 - f) * RW; XR, XP, XE = X(FR), X(PE), X(FE); s2 = lambda s: F0 * RW - s                              # s2: from the arc length of the measurements
    xo, x1, d0, d1 = X(-.0375), X(-.376), X(-2.149 / RG), X(-4.103 / RG); hole = Polygon([(xo, -3.517), (d0, -3.517), (d0, G4), (d1, G4), (d1, -3.517), (x1, -3.517), (x1, -1.585), (xo, -1.585)])
    wins = [(bow(.78, 1, 1.06), s2(-6.69), -.05, "office", FL[2]), (bow(1.40, 2, 1.06), s2(-8.35), -.05, "office", FL[2]), (bow(.80, 1, 1.06), s2(-10.0), -.05, "office", FL[2])]
    slot = Lights(.78, .91, [(-.355, .355, .055, .43), (-.355, .355, .495, .875)], depth=.21, use="lobby")
    with Arc(b, RW, F0, (.75, 4.6, 6.0)) as t:
        sheet(t, box(0, G4 - .3, XR, -.98).difference(hole), SP, tint=SB); sheet(t, box(XR, G4 - .3, XP, 2.0), SP, [(slot, s2(-6.69), -2.495, "lobby")] + wins[:2], tint=SB); sheet(t, box(XP, -9.2, XE, 2.0), SP, wins[2:], tint=SB)
        lip(t, np.array(orient(hole).exterior.coords)[:-1], 0, .36, SP, MID)
        for a, c in ((0, xo - .07), (x1 + .07, XE)): t.sweep([(a, 0), (c, 0)], STRING, SP, z=-2.595, tint=96, lod=MID, tol=(0, .07, .3))
        for a, c in ((0, d0 - .0), (d1 + .0, XE)): t.sweep([(a, 0), (c, 0)], LEDGE, SP, z=-3.60, tint=112, lod=MID, tol=(0, .07, .3)); t.sweep([(a, 0), (c, 0)], CUSHION, SP, z=-4.41, tint=104, lod=MID, tol=(0, .07, .3))
        for a, c in ((xo, d0), (d1, x1)): t.quad((a, -.0, -3.517), (c, 0, -3.517), (c, .36, -3.517), (a, .36, -3.517), SP, lod=MID, tint=112)
        # joints of the slabs under the ceiling and over the string
        lv = (-1.585, -2.045, -2.905, -3.21); seams(t, H=[(z, a, c) for z in lv for a, c in ((0, xo), (x1, XE))] + [(z, XR, XE) for z in (2.0, 1.671, 1.368, 1.066, .239)])
        for i, (z0, z1) in enumerate(((-1.585, -1.0), (-2.045, -1.585), (-2.495, -2.045), (-2.905, -2.595), (-3.21, -2.905), (-3.515, -3.21))):
            for x in np.arange(.55 + .5 * (i % 2), XE, 1.0):
                if (x < xo - .1 or x > x1 + .1 or z0 > -1.6) and not (abs(x - s2(-6.69)) < .5 and -2.5 < z0 < -1.6): seams(t, [(x, z0, z1)])
        up = [s2(-6.28), s2(-7.70)] + [s2(-7.70) + 1.4 * k for k in (1, 2, 3) if s2(-7.70) + 1.4 * k < XE]; seams(t, [(x, 1.671, 2.0) for x in up] + [(x + .7, 1.368, 1.671) for x in up if x + .7 < XE - .2] + [(x, 1.066, 1.368) for x in up])
        for w, x, *_ in wins:
            with t.at(x, 0, 0, uv=(x * 1.7, .3)) as p: p.box(-.155, .155, -.025, 0, 1.365, 1.675, PK, skip="B", lod=MID)
        # the wall leans outward at the top like a lip
        t.quad((XR, 0, 2.0), (XE, 0, 2.0), (XE, -.41, 2.60), (XR, -.41, 2.60), SP, tint=SB); t.box(XR, XE, -.45, -.12, 2.60, 2.71, FL_, tint=50, skip="LR"); t.quad((XE, -.12, 2.45), (XR, -.12, 2.45), (XR, -.12, 2.71), (XE, -.12, 2.71), FL_, tint=50, lod=MID)
        for x in up: t.quad((x - .005, -.0035, 2.0), (x + .005, -.0035, 2.0), (x + .005, -.4135, 2.60), (x - .005, -.4135, 2.60), JT, lod=FINE)
    glazing(b)
    # radial wall between terrace and curved wall, seen as a sharp prow
    ri = float(np.hypot(19.61 - CX, 21.682 - CY))
    with b.at(CX, CY, 0, rot=90 - np.degrees(FR)) as p: p.poly([(ri, 0, -.62), (RW, 0, -.62), (RW, 0, 2.0), (RW + .41, 0, 2.60), (ri, 0, 2.60)], SP, tint=SB); seams(p, [(ri + .885, 1.085, 2.0)], [(2.0, ri, RW), (1.085, ri, RW)]); p.box(ri, RW + .45, -.035, .30, 2.60, 2.71, FL_, tint=50)
    with b.at(CX, CY, 0, rot=-90 - np.degrees(FE)) as p: p.poly([(-RW - .41, 0, 2.60), (-RW, 0, 2.0), (-RW, 0, 2.60)], SP, tint=SB)
    # straight walls of the upper storey
    w = b.walls([(23.124, 20.676), (23.124, 21.682), (19.61, 21.682)], 2.583, -.62, SP, closed=False, name="upper storey", tint=SB); f = w[1]; u = lambda x: 23.124 - x
    f.put(small(.62, 2, 1.71), u(22.58), -.05, floor=FL[2], room=21); f.put(small(1.26, 4, 1.71, 2), u(21.397), -.05, floor=FL[2], room=21); f.put(small(.65, 2, 1.71), u(20.202), -.05, floor=FL[2], room=77); w[0].put(small(.58, 2, 1.71), .344, -.05, floor=FL[2], room=21)
    with f.on() as p:
        c = [u(x) for x in (22.907, 22.267, 22.057, 20.767, 20.54, 19.857)]; seams(p, [(x, 1.66, 2.583) for x in c] + [(u(x), a, e) for x in (22.573, 21.407) for a, e in ((2.293, 2.583), (1.66, 1.977))] + [(u(20.20), 1.66, 1.977)], [(z, 0, f.L) for z in (2.293, 1.977, 1.66)] + [(.687, a, e) for a, e in ((0, u(22.89)), (u(22.27), u(22.027)), (u(20.767), u(20.527)), (u(19.877), f.L))])
        for i, x in enumerate((22.568, 21.4035, 20.20)):
            with p.at(u(x), 0, 0, uv=((0, 0), (1.3, .7), (4.4, .6))[i]) as q: q.box(-.155, .155, -.025, 0, 1.977, 2.293, PK, skip="B", lod=MID)
    with w[0].on() as p: seams(p, H=[(z, 0, 1.006) for z in (2.293, 1.977, 1.66)])
    b.sweep([(23.124, 20.60), (23.124, 21.682), (19.61, 21.682)], Profile(-.30, 0).to(.03, 0).to(.03, .11).to(-.30, .11).to(-.30, -.10), FL_, z=2.583, tint=50, tol=(0, 0, 0), min_out=(0, 0, 0), lod=MID)
    # walls toward the light well (in one plane with the tower) and toward the north-east
    sw = b.walls([(25.96, D), (25.96, 24.57)], -.25, -9.4, SP, closed=False, name="well side", tint=SB); P2 = Panel(.22, .235, SP, depth=.10); u = 19.16 - D; [sw[0].put(P2, u, z, use=None) for z in (-.82, -2.43)]; bond(sw[0], 25.96, 20.2, 2.527 - .4572 * 7, -5.3, -.25, [(u - .11, u + .11, z, z + .235) for z in (-.82, -2.43)])
    t0 = b.walls([(25.96, D), (25.96, T4[0][1])], 3.04, -.25, SP, closed=False, name="tower foot", tint=SB); bond(t0[0], 25.96, 20.2, 2.527 - .4572 * 6, -.25, 3.04)
    b.box(25.60, 25.96, 24.50, 25.40, -1.427, -.25, SP, tint=SB); b.sweep([(25.96, 20.70), (25.96, 25.42)], Profile(-.32, 0).to(.03, 0).to(.03, .06).to(-.32, .06).to(-.32, -.24), FL_, z=-.25, tint=50, tol=(0, 0, 0), min_out=(0, 0, 0), lod=MID)
    with b.at(25.96, 22.6, 0, rot=90) as p: p.slab([(0, -.42), (-.35, -.42), (-.35, -.36), (0, -.36)], -.30, .30, SP, lod=MID, tint=SB); [p.box(a, a + .06, -.35, 0, -.36, -.19, SP, skip="B", lod=MID, tint=SB) for a in (-.30, .24)]
    ne = b.walls([on(FE, RW), (on(FE, RW)[0], D)], 2.60, -9.2, SP, closed=False, name="north-east side", tint=SB); bond(ne[0], *on(FE, RW), 2.527, -9.2, 2.60); b.sweep([on(FE, RW), (on(FE, RW)[0], D + .85)], Profile(-.30, 0).to(.03, 0).to(.03, .11).to(-.30, .11).to(-.30, -.10), FL_, z=2.60, tint=50, tol=(0, 0, 0), min_out=(0, 0, 0), lod=MID)
    # flat roofs
    xn = on(FE, RW)[0]; arc = lambda a, e, n=9: rim(RW - .02, a, e, n); b.flat_roof([(xn + .02, D), (22.76, D), (22.76, 20.69), (23.11, 20.69), (23.11, 21.66), (19.62, 21.66)] + arc(FR - .001, FE, 7), 2.54, "roof_membrane"); b.flat_roof([(25.94, 20.67), (25.94, 25.37)] + rim(RI + .01, .083, PE, 9) + [on(PE, RW)] + arc(PE, FR, 5) + [(19.61, 21.68), (23.12, 21.68), (23.12, 20.67)], -.50, "roof_membrane")
    b.shadow(*prism_mesh(np.array([(xn, D - .5), (22.76, D - .5), (22.76, 20.69), (23.11, 20.69), (23.11, 21.66), (19.62, 21.66)] + arc(FR - .001, FE, 5)), -9.0, 2.6)); b.shadow(*prism_mesh(np.array([(25.94, D - .5), (25.94, 24.55)] + rim(RW, F0, FR, 5) + [(19.6, D - .5)]), -9.0, -.3))
    q = rim(RW, F0, FE, 7)
    for i, (a, c) in enumerate(zip(q, q[1:])): b.collide_quad((*a, -9.2), (*c, -9.2), (*c, 2.0), (*a, 2.0))


def glazing(b):
    """Doors and windows behind the porch, three flat bays."""
    F = [s / RG for s in (-.566, -2.149, -4.103, -5.711)]; Q = [np.array(on(f, RG)) for f in F]; z0 = -3.517; top = 1.932
    r = lambda a, c, k: (a - k, c - k); four = [(.043, .348), (.438, .743), (.833, 1.138), (1.218, 1.523)]; wide = [(.043, .743), (.833, 1.523)]; k = 1.583 / 2
    left = Lights(1.583, top, [(a - k, c - k, d - z0, e - z0) for a, c, d, e in cells(four, [(-1.97, -1.663)]) + cells(wide, [(-2.707, -2.044), (-3.42, -2.776)])], depth=0, use="office")
    k2 = 1.608 / 2; four2 = [(.06, .365), (.442, .747), (.842, 1.155), (1.235, 1.54)]; wide2 = [(.06, .747), (.842, 1.54)]; right = Lights(1.608, top, [(a - k2, c - k2, d - z0, e - z0) for a, c, d, e in cells(four2, [(-1.97, -1.663)]) + cells(wide2, [(-2.707, -2.044), (-3.42, -2.776)])], depth=0, use="lobby")
    g = -4.365; k3 = 1.954 / 2; rows = [(-2.383, -2.19), (-2.69, -2.503), (-3.0, -2.81), (-3.31, -3.12), (-3.617, -3.43), (-3.926, -3.743), (-4.234, -4.046)]; H = 2.04 + g
    door = Lights(1.954, 2.78, [(a - k3, c - k3, d - g, e - g) for a, c, d, e in cells([(.225, .460), (.585, .814), (1.14, 1.374), (1.494, 1.722)], rows) + cells([(.065, .477), (.534, .951), (1.002, 1.420), (1.471, 1.888)], [(-1.977, -1.65)])], [(.065 - k3, .974 - k3, 0, -H, -1), (.974 - k3, 1.894 - k3, 0, -H, 1)], [(.065 - k3, 1.894 - k3, 0, -H)], depth=0, use="lobby")
    for i, (w, z) in enumerate(((left, z0), (door, g), (right, z0))):
        a, c = Q[i], Q[i + 1]; d = c - a; m = (a + c) / 2
        with b.at(*m, 0, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as p: p.put(w.part(SP), 0, 0, z, use=w.use, floor=g, room=[90, 14, 15][i])
        b.collide_quad((*a, g - .2), (*c, g - .2), (*c, -1.5), (*a, -1.5))


# ================================================================ stair tower
TORUS = Profile().by(.01).by(0, .10).by(.004).torus(.285, .034, 5).back(.012).by(0, .065).to(-.12, .45)
TIP = Profile(.20, -.10).to(.21, .02).to(.15, .06).to(.115, .22).to(.10, .34).to(.075, .36).to(.07, .42).to(.0, .45)


def tower(b):
    w = b.walls(T4, 3.195, [2.3, -.25, -.62, 2.3], SP, name="tower", tint=SB); hole = Panel(.22, .235, SP, depth=.10)
    for i, (x, y) in enumerate(((22.9, 17.467), (25.96, 20.2), (25.81, 20.676), (22.751, 20.2))):
        u = w[i].L / 2 + (.03 if i == 2 else .09); H = [(u - .11, u + .11, z, z + .235) for z in (2.41, .795)] if i in (1, 2) else []; [w[i].put(hole, u, z) for *_, z, _ in H]; bond(w[i], x, y, 2.527, w[i].z0, 3.09, H)
    b.sweep(T4, TORUS, TS, z=3.095, closed=True, tol=(0, .006, .03), tint=130, lod=MID); top = offset_ring(T4, -.11); e = b.walls(top, 5.78, [3.50, 3.50, 3.50, 3.50], SP, name="belfry", tint=112)
    for (x, y), sx, sy in zip(top, (-1, 1, 1, -1), (-1, -1, 1, 1)):
        xa, xb = sorted((x + sx * .05, x - sx * .385)); ya, yb = sorted((y + sy * .05, y - sy * .385))
        with b.at(uv=(x * 1.3, y * .7)) as p: p.box(xa, xb, ya, yb, 3.695, 5.12, MV, lod=FINE); p.box(xa, xb, ya, yb, 3.695, 5.12, MV, skip="D", lod=(1,))
    for i, f in enumerate(e):
        c = f.L / 2; f.put(Panel(.44, 1.22, SP, depth=.10, lod2=False), c, 3.87)
        with f.on(c) as p:
            a = c - .385; seams(p, [(s * .69, 3.69, 5.10) for s in (-1, 1)], [(3.69, -a, a), (5.10, -a, a), (5.26, -c, c)]); p.box(-.24, .24, -.06, 0, 3.69, 3.845, SP, skip="B", lod=MID, tint=150)
            for x in (-.873, -.291, .291, .873): p.slab([(0, 5.285), (-.42, 5.775), (0, 5.775)], x - .055, x + .055, SP, lod=FINE, tint=SB)
            for x in (-.582, 0, .582): p.quad((x - .045, -.16, 5.766), (x + .045, -.16, 5.766), (x + .045, -.20, 5.766), (x - .045, -.20, 5.766), DK, lod=FINE)
    for i in (1, 2):
        with w[i].on() as p:
            for u in ((25.96 - 24.96, 25.96 - 23.80) if i == 2 else (1.0, 2.16)): p.sweep([(u - .004, 0), (u + .004, 0)], TORUS.scaled(1.06, 1.0), JT, z=3.095, lod=FINE, bevel=0)
    ring = offset_ring(T4, .50); r = b.roof(ring, z=6.05, pitch=26.5, mat=TL); r.eaves(e, drop=.25, slope=False, mat="paint_cream", fascia=Profile(-.026, -.254).to(-.006, -.254).to(-.006, -.004).to(-.026, -.004), fascia_mat="paint_cream", far_mat="copper_aged"); r.gutter(P.gutter(h=.10, out=.165), "copper_aged", drop=0.0); c = np.mean(T4, 0); h = float(r.height(*c))
    with b.at(*c, h) as p: p.revolve(TIP, TL, n=(12, 4, 0), tint=112)


def wells(b):
    """Light wells between the building and the plaza: floors and holes in the ground; their outer walls belong to the plaza."""
    z = -8.36; q = [(25.98, D + .02), (41.85, D + .02), (41.85, 17.08), (36.13, 17.30), (31.05, 17.38), (27.02, 17.43), (26.98, 20.80), (27.06, 21.98), (26.96, 23.95), (26.56, 24.06), (26.36, 20.75), (25.98, 20.75)]; b.pit(q, z, open=True)
    level(b, [(25.90, D - .05), (41.95, D - .05), (41.95, 17.12), (36.13, 17.34), (31.05, 17.42), (27.05, 17.47)], z, PV, lod=MID); level(b, [(25.90, 17.47), (27.05, 17.47), (27.0, 20.80), (27.08, 21.98), (26.98, 23.97), (26.54, 24.08), (26.34, 20.70), (25.90, 20.70)], z, PV, lod=MID)
    for x, y in ((29.0, 17.0), (38.9, 16.9), (26.5, 19.0)):
        with b.at(x, y, z + .004) as p: p.area_drain(.30)


class Anthropology(Building):
    thrift = "far"
    def finish(self): super().finish(); weathered(self, [TL], AGED)


def build():
    b = Anthropology(SLUG, "Anthropology Building", osm=["way/41109063"], origin=(1.027, 182.294), angle=206.6, floors=FL)
    w = main_block(b); roof(b, w); entrance(b, w); approach(b); porch(b); wing(b); tower(b); wells(b)
    b.note("both ends were never photographed closely: rows of five windows from two distant pictures of 1951, the north-east end mirrored from the other one")
    b.note("plaza side of the old block: its windows and the two yard entrances come from pictures of 1951; later changes behind the wing and in the sunk yards are unknown, apart from one glimpse of 2005")
    b.note("wing of 1990s: the north-east wall, the third curved window behind the parapet and the sills there are guessed; everything seen from the plaza is measured on photographs")
    b.note("sunk area and light wells between building and plaza: outline from the 2018 lidar and the fence on photographs, floors at -8.36 and their drains guessed")
    b.note("glass door at the south-west end, where the roofed passage of the Energy Plant plaza arrives: guessed")
    b.foot_ok(11, "the plaza in front of the wing (elevation 275.6) belongs to the model quad_energy_plant.py: the threshold lies 2 cm above its brick; photo anth_plaza.jpg", x=21.49, y=23.98, r=4)
    b.foot_ok(11, "this door leads into the covered stair of the model quad_energy_plant.py", x=42.60, y=13.83, r=3)
    b.foot_ok(4, "the yard windows of 1951 stand this low (photograph of 1951)", x=12.89, y=16.23, r=3)
    b.foot_ok(12, "the plaza in front of the wing belongs to the model quad_energy_plant.py", x=21.49, y=23.98, r=4)
    b.foot_ok(7, "this piece of wall stands behind the filled landing of the street entrance; photo anth_front.jpg", x=22.09, y=-.04, r=2.5)
    return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
