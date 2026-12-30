"""Modern Languages Building (Emory no. 1680, OSM way/41109064; 532 Kilgo Circle), stucco block of 1951 by Ivey & Crook; the Psychology building until about 2010.

Frame: x runs to the right (north-east) along the front on the brick circle, y into the building toward Tull Plaza, z = elevation - 280 m.
MEASURED in the lidar of 2018: roof, dormers, sunk area, ground. MEASURED on seven photographs solved together with that roof (poses/modern-languages.json): the front with its entrance to 1-3 cm, the
north-east end and the plaza side as far as the trees let them be seen to 5 cm. The front is symmetrical about x = A. GUESSED (b.note): south-west end, windows of the basement, doors behind the portico."""
import os, sys
from contextlib import contextmanager
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from scipy.spatial import cKDTree
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from kit import *
from kit.mesh import Geo, earcut2, mat_id, prism_mesh
from kit.roofjson import _pieces
from quad_energy_plant import arched, flight        # the railing panels and stairs of the plaza next to it, which this portico shares

ST, TS, SL, WP, WN, BK, GT, DK, RT = "stucco_ivory", "cast_stone_rose", "stucco_white", "paint_white", "plaster_ceiling", "paint_black", "paint_umber", "sign_dark", "roof_tile"      # plaster, tan stone, sills, woodwork, windows (brighter than the plaster on all photographs), railings, gutters, letters, tiles
EC, MB = "stucco_greige", "marble_pale_rose"                                                             # woodwork of the eaves, warmer than the plaster on all photographs; pink marble
X0, X1, Y0, Y1, A = -23.04, 19.76, -9.78, 6.49, -1.623                                          # walls, axis
RING = [(-23.91, -10.65), (20.66, -10.65), (20.66, 7.36), (-23.91, 7.36)]; ZE, SOF, PITCH = 4.29, 4.08, 26.1; SLOPE = float(np.tan(np.radians(PITCH)))         # edge of the tiles, soffit
FL = (-7.38, -3.65, .40)                                                                         # floors
AGED = {144: (RT, 225), 54: (RT, 10), 324: (RT, 0), 234: (RT, 180)}                              # tone of the tiles by the direction of the slope: every slope beside the same slope of Tarbutton Hall in the aerial of 2025; the photograph of June 2024 agrees
FRONT = sorted(A + s * (2.932 + 2.76 * k) for s in (-1, 1) for k in range(7)); REAR = [2.87 - 3.07 * k for k in range(7)] + [-20.5]; EAST = [10.6, 13.7, 16.75]; ENDS = [-7.86, -4.77, -1.68, 1.41, 4.50]      # axes of the windows


class Languages(Building):
    thrift = True

    @contextmanager
    def own(self):
        """Walls as thrifty from afar as the kit draws them, but the parts drawn by hand in here keep their own middle and far form."""
        keep, self.geo[1], self.geo[2] = self.geo[1:], *self.exact[1:]
        try: yield self
        finally: self.geo[1], self.geo[2] = keep

    def finish(self): super().finish(); weathered(self, [RT], AGED)


# ================================================================ helpers
def weathered(b, tiles, tone):
    """Clay tiles age by the side of the sky to which they look: algae darken those away from the sun. tone: {campus direction in degrees: (material, tint)}. At every level each slope, those of dormers too,
    takes the tone of the nearest direction; caps, edges and rolls go with the slope next to them. To be called after the roofs have become triangles (Building.finish)."""
    M = [mat_id(t) for t in tiles]; way = np.array(list(tone), float); look = [(mat_id(m), t) for m, t in tone.values()]
    for L, l in ((b.geo, 0), (b.geo, 1), (b.geo, 2), (b.exact, 1), (b.exact, 2)):
        S, K, F = [], [], []
        for P, N, T, E, I in _pieces(L[l]):
            t = P[I]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.maximum(np.linalg.norm(n, axis=1), 1e-12); n = n / a[:, None]; c = np.isin(E[I[:, 0], 0], M); w = n[:, :2] @ b.R; az = np.degrees(np.arctan2(w[:, 0], w[:, 1])); d = np.abs((az[:, None] - way + 180) % 360 - 180); k = d.argmin(1)
            slope = c & (n[:, 2] < .995) & (n[:, 2] > .6); F.append((P, N, T, E, I, c, np.where(slope & ((a > .3) | (d.min(1) < 6)), k, -1))); slope &= a > .3
            for q, j, s in zip(t[slope], k[slope], a[slope]): m = int(min(12, np.ceil(np.sqrt(s)))) + 1; u, v = np.meshgrid(np.linspace(0, 1, m + 1), np.linspace(0, 1, m + 1)); o = u + v < 1.001; u, v = u[o], v[o]; S.append(q[0] + np.outer(u, q[1] - q[0]) + np.outer(v, q[2] - q[0])); K.append(np.full(len(u), j))
        if not S: continue
        near = cKDTree(np.vstack(S)); K = np.concatenate(K); g = Geo()
        for P, N, T, E, I, c, k in F:
            small = c & (k < 0)
            if small.any(): k[small] = K[near.query(P[I[small]].mean(1))[1]]
            for v in np.unique(k):
                j, i = np.unique(I[k == v], return_inverse=True); e = E[j]
                if v >= 0: e[:, 0], e[:, 1] = look[v]
                g.add(P[j], N[j], T[j], e, i.reshape(-1, 3))
        L[l] = g


def ring_of(g): return np.array(orient(g, 1.0).exterior.coords)[:-1]


def face(p, region, y, mat, lod=FINE, tint=None):
    """Flat face of any shape with holes in the plane y."""
    for q in getattr(region, "geoms", [region]): q = orient(q); at = lambda r: np.c_[np.array(r.coords)[:-1, 0], np.full(len(r.coords) - 1, y), np.array(r.coords)[:-1, 1]]; p.poly(at(q.exterior), mat, holes=[at(i) for i in q.interiors], lod=lod, tint=tint)


def lip(p, ring, y0, y1, mat, lod=FINE, tint=None):
    """Edge of a sunk field: from the face at y0 back to y1, seen from inside the ring."""
    r = np.asarray(ring, float); r = np.r_[r, r[:1]]; d = np.diff(r, axis=0); a = np.abs((np.roll(d, 1, 0) * d).sum(1) / np.maximum(np.linalg.norm(d, axis=1) * np.linalg.norm(np.roll(d, 1, 0), axis=1), 1e-9))
    p.grid(np.stack([np.c_[r[:, 0], np.full(len(r), y0), r[:, 1]], np.c_[r[:, 0], np.full(len(r), y1), r[:, 1]]], 1), mat, sharp_u=[k for k in range(1, len(d)) if a[k] < .9], lod=lod, tint=tint)


def under(p, G, d, lod, tint=205, mat=EC):
    """Underside of the eaves (points along the wall x points outward). Its shading looks a little outward: what the wall and the low sky throw onto it is not part of the bake."""
    n, m = G.shape[:2]; k = np.arange((n - 1) * m).reshape(n - 1, m)[:, :-1].ravel(); N = np.array([d[1] * .45, -d[0] * .45, -.893]); p.emit(G.reshape(-1, 3), np.r_[np.c_[k, k + m, k + m + 1], np.c_[k, k + m + 1, k + 1]], np.broadcast_to(N, (n * m, 3)), G.reshape(-1, 3)[:, :2], mat, tint, lod=lod)


def rect(x0, x1, z0, z1): return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
def sheet(p, x0, x1, z0, z1, y, mat, lod=ALL, tint=None): p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), mat, lod=lod, tint=tint)


# ================================================================ windows
class Old(Window):
    """White double-hung window: casing at the sides, head and weathered sub-sill each of their own width, the sashes behind it."""
    foot = False
    def __init__(self, w, h, light, head=.055, base=.085, **kw): super().__init__(w, h, light, **{"frame": .085, "depth": .11, "muntin": .020, "mat": WN, "reveal": WN, **kw}); self.hd, self.bs = head, base
    def _cells(self): xs, _ = super()._cells(); return xs, [(self.bs, self.h - self.hd)]
    def fill(self, p, mat):
        d, f, a, h, m = self.depth, self.frame, self.w / 2, self.h, self.mullion; yb = d + .02; xs, ((z0, z1),) = self._cells()
        p.frame(-a, a, 0, h, (f, f, 0, self.hd), d, yb + .06, self.mat, lod=FINE); p.box(-a, a, d - .035, yb + .07, 0, z0, self.mat, skip="BLRD", lod=FINE, fall=.022); p.quad((-a, d + .055, 0), (a, d + .055, 0), (a, d + .055, h), (-a, d + .055, h), self.mat, lod=(1,))
        for x in self.div_x:
            p.mbar(x, z0, x, z1, m, d + .001, yb + .06, self.mat)
            if m > .2: p.box(x - .048, x + .048, d - .022, d + .001, z0, z1, self.mat, skip="BTD", lod=FINE)      # covering strip of a double window
        for i, (x0, x1) in enumerate(xs): L = self.lights.get((i, 0), self.light); L.fine(p, x0, x1, z0, z1, yb, self); L.coarse(p, x0, x1, z0, z1, d, self)
        c = self.cell(2)
        if c: x0, x1, a0, a1 = c; p.quad((x0, 0, a0), (x1, 0, a0), (x1, 0, a1), (x0, 0, a1), self.glass, lod=FAR)


kw = dict(stile=.042, rail=.058); UPS, LOS = Sash(4, 3, 2, split=.579, foot=.095, **kw), Sash(4, 3, 3, split=.4864, foot=.13, **kw); slab_ = dict(h=.16, out=.05, ext=.045, mat=SL)
UP, LO = Old(1.198, 2.076, UPS, sill=slab_, use="classroom"), Old(1.198, 2.488, LOS, base=.09, sill={**slab_, "h": .15}, use="classroom")                              # 12 over 8 and 12 over 12
BF = Old(1.198, 1.72, Sash(4, 2, 2, split=.5, foot=.09, **kw), sill=slab_, use="lab", lod2=False)
MIDDLE = Old(1.234, 2.12, UPS, use="office")
EXIT = Door(1.04, 2.12, leaves=1, leaf=Leaf("gp", (.45,), handle="lever"), mat=WN, reveal=WN, depth=.10, use="hall", kind="exit", lod2=False)
PORCH = Door(1.30, 2.46, leaves=1, leaf=Leaf("gggggggg", (.25, .5, .75), cols=2, stile=.13, kick=.24, handle="pull"), transom=.27, transom_cols=2, mat=WN, reveal=WN, depth=.12, use="stair")
STAIR = Old(2.92, 2.076, UPS, frame=.10, div_x=[-.575, .575], mullion=.27, lights={(i, 0): Sash(2, 3, 2, split=.579, stile=.035, rail=.058, foot=.095) for i in (0, 2)}, sill=slab_, use="stair")
PAIR = Old(2.535, 1.20, Sash(2, 1, 1, split=.4904, stile=.045, rail=.075, foot=.085, muntin=.045), head=.10, base=.055, frame=.1035, div_x=[0], mullion=.256, depth=.12, use="office")
ONE = Old(1.15, 1.10, Sash(2, 1, 1, split=.49, stile=.045, rail=.075, foot=.085, muntin=.045), head=.09, base=.055, frame=.095, depth=.12, use="office")


# ================================================================ walls
AX, LAND, DX = 6.65, -4.87, 5.78                                                                  # portico on the plaza: axis, landing in front of its door, middle of the door
CORN = Profile().to(.035, 0).to(.035, .10).to(.055, .108).to(.055, .13).cavetto(.055, .095).to(.12, .235).to(.12, .29)


def shell(b):
    w = b.walls([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], SOF, [-8.2, -9.0, -9.4, -9.3], ST, name="house"); f, r, g, l = w.front, w.right, w.back, w.left; n = lambda i, k: (i * 29 + 83 * k + 5) % 251
    for i, x in enumerate(FRONT):
        f.put(UP, x - X0, 1.16, room=n(i // 2, 2), floor=FL[2]); f.put(LO, x - X0, -2.77, room=n(i // 2, 1), floor=FL[1]); f.put(BF, x - X0, -6.08, room=n(i // 2, 0), floor=FL[0])
    f.put(MIDDLE, A - X0, 1.16, floor=FL[2])
    for i, x in enumerate(REAR + EAST): g.put(UP, X1 - x, 1.16, room=n(i // 2, 3), floor=FL[2]); g.put(LO, X1 - x, -2.77, room=n(i // 2, 4), floor=FL[1])
    g.put(STAIR, X1 - 6.65, 1.16, floor=-1.6); g.put(PORCH, X1 - DX, LAND, floor=LAND); [g.put(BF, X1 - x, -6.08, room=n(i, 9), floor=FL[0]) for i, x in enumerate((-12.48, -15.55, -20.5))]
    for i, y in enumerate(ENDS):
        for k, q in enumerate((r, l)):
            u = q.u_of(X1 if k == 0 else X0, y); q.put(UP, u, 1.16, room=n(i // 2, 5 + k), floor=FL[2]); q.put(LO, u, -2.77, room=n(i // 2, 7 + k), floor=FL[1])
            if i == (2, 0)[k]:                                                                   # way out of the basement where the sunk walk lies level with its floor
                z = (-7.40, -7.44)[k]; q.put(EXIT, u, z, floor=FL[0])
                with q.on(u, z + 2.42) as p, p.at(lod=FINE) as t: t.wall_light("pack")
            else: q.put(BF, u, -6.08, room=n(i // 2, 11 + k), floor=FL[0])
    w.band(3.79, CORN, EC, tint=205, tol=(0, .012, .2), min_out=(0, .02, .3)); return w


def corners(b):
    """Smooth strips with level grooves round the four corners: front 0.80 m, ends 0.70 m wide."""
    o, h, z0, zt = .05, .045, -3.66, 3.80; G = [2.023 - .437 * k for k in range(-4, 13)]; W = {0: (.80, .075), 1: (.70, .04)}
    for cx, sx in ((X0, -1), (X1, 1)):
        for cy, sy in ((Y0, -1), (Y1, 1)):
            for ax in (0, 1):                                                                    # 0: the face along x, 1: the face along y
                w, e = W[ax]; rot = (0 if sy < 0 else 180) if ax == 0 else (90 if sx > 0 else -90); right = (sx > 0) == (sy < 0) if ax == 0 else (sy > 0) == (sx > 0)      # is the corner at the right end of the strip?
                with b.at(cx, cy, 0, rot=rot) as p:
                    s = -1 if right else 1; X = lambda a, c: tuple(sorted((s * a, s * c))); a, c = X(-o, w); i0, i1 = X(e, w); g = [z for z in G if z0 + .1 < z < zt - .06]
                    comb = box(a, z0, c, zt).difference(unary_union([box(i0, z - h / 2, i1, z + h / 2) for z in g])); face(p, comb, -o, ST, tint=118); sheet(p, a, c, z0, zt, -o, ST, COARSE if ax == 0 else (1,), tint=118)
                    for z in g:
                        v, t = z - h / 2, z + h / 2                                                 # the groove is open at its inner end
                        for A_, B_ in ([((i0, v), (i1, v)), ((i1, t), (i0, t))] + ([((i0, t), (i0, v))] if s > 0 else [((i1, v), (i1, t))])): p.quad((A_[0], -o, A_[1]), (B_[0], -o, B_[1]), (B_[0], -.012, B_[1]), (A_[0], -.012, A_[1]), ST, lod=FINE, tint=90)
                        sheet(p, i0, i1, v, t, -.012, ST, FINE, tint=60); sheet(p, i0, i1, v, t, -o - .02, "stucco_taupe", (1,), tint=90)
                    # inner edge in two steps
                    x = s * w
                    for y0, y1, xx in ((-o, -.022, x), (-.022, 0, x + s * .045)): k = [(xx, y0, z0), (xx, y1, z0), (xx, y1, zt), (xx, y0, zt)]; p.quad(*(k if s > 0 else k[::-1]), ST, lod=MID if xx == x else FINE, tint=110)
                    m0, m1 = X(w, w + .045); sheet(p, m0, m1, z0, zt, -.022, ST, FINE, tint=118)


def eave(b, w):
    """Closed white soffit in pieces of 2.4 m so that light and shade stay where they belong, flat blocks, black vents, gutter, downpipes."""
    I = np.array([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], float); O = np.array(offset_ring(RING, -.03), float)
    for i in range(4):
        j = (i + 1) % 4; L = float(np.hypot(*(I[j] - I[i])))
        for l, n, s in ((0, int(round(L / 2.4)), (0, .18, .5, 1)), (1, 4, (0, .5, 1)), (2, 1, (0, 1))): q = np.linspace(0, 1, n + 1)[:, None]; a, c = I[i] + (I[j] - I[i]) * q, O[i] + (O[j] - O[i]) * q; under(b, np.stack([np.c_[a + (c - a) * k, np.full(n + 1, SOF)] for k in s], 1), (I[j] - I[i]) / L, (l,))
    rim = Profile(0, SOF - ZE).to(0, -.03); b.sweep(O, rim, WP, z=ZE, closed=True, lod=FINE, min_out=(0, 0, 0)); b.sweep(O, rim, GT, z=ZE, closed=True, lod=COARSE, min_out=(0, 0, 0)); step = .845; t = 150
    def side(x, y, rot, L, c, vents, skip=()):
        with b.at(x, y, 0, rot=rot) as p:
            for u in np.arange(np.ceil((-.55 - c) / step), np.floor((L + .55 - c) / step) + 1) * step + c:
                if any(a < u < e for a, e in skip): continue
                p.box(u - .15, u + .15, -.79, -.50, SOF - .046, SOF, WP, skip="TBD", lod=FINE); under(p, np.array([[(u + s, y_, SOF - .046) for y_ in (-.50, -.79)] for s in (-.15, .15)]), (1, 0), FINE, tint=200, mat=WP)
                under(p, np.array([[(u + s, y_, SOF - .036) for y_ in (-.50, -.79)] for s in (-.15, .15)]), (1, 0), (1,), tint=200, mat=WP)
            for u in vents: [p.quad(*[(u + s, y_, SOF - d) for s, y_ in ((-.20, -.40), (.20, -.40), (.20, -.64), (-.20, -.64))], GT, lod=(l,), tint=60) for l, d in ((0, .004), (1, .036))]
    v = [(-2.5 + 5 * k) * step for k in range(-5, 7)]; L, D = X1 - X0, Y1 - Y0; ok = lambda c, M: [c + q for q in v if .3 < c + q < M - .3]
    side(X0, Y0, 0, L, A - X0, ok(A - X0, L)); side(X1, Y1, 180, L, X1 - A, [X1 - A - q for q in v if .3 < X1 - A - q < L - .3]); side(X1, Y0, 90, D, D / 2, [D / 2 - 2.5 * step, D / 2 + 2.5 * step]); side(X0, Y1, -90, D, D / 2, [D / 2 - 2.5 * step, D / 2 + 2.5 * step])
    def pipe(x, y, rot, foot):
        with b.at(x, y, 0, rot=rot) as p:
            p.pipe([(0, -.90, 4.16), (0, -.90, 4.01), (0, -.82, 3.93), (0, -.20, 3.70), (0, -.08, 3.60), (0, -.08, foot)], .05, GT, n=(8,), caps=False, lod=FINE); p.pipe([(0, -.85, 4.0), (0, -.08, 3.66), (0, -.08, foot)], .05, GT, n=(0, 3), caps=False, lod=(1,)); sheet(p, -.05, .05, foot, 3.9, -.10, GT, FAR)
            for z in (3.0, .75, -1.6, -3.4): p.box(-.075, .075, -.135, 0, z, z + .035, GT, skip="B", lod=FINE)
    for x in (-16.89, -6.36, 3.14, 13.74): pipe(x, Y0, 0, -7.4)
    for x, z in ((-5.6, -4.8), (-18.3, -9.0), (15.2, -4.8)): pipe(x, Y1, 180, z)
    pipe(4.45, Y1, 180, -.80)                                                                     # steps aside where it meets the roof of the portico
    with b.at(4.45, Y1, 0, rot=180) as p: J = [(0, -.08, -.78), (.08, -.08, -.88), (.47, -.08, -.96), (.55, -.08, -1.06), (.55, -.08, -4.8)]; p.pipe(J, .05, GT, n=(8, 0), caps=False, lod=FINE); p.pipe([J[0], J[3], J[4]], .05, GT, n=(0, 3), caps=False, lod=(1,)); sheet(p, .50, .60, -4.8, -.95, -.10, GT, FAR); [p.box(.475, .625, -.135, 0, z, z + .035, GT, skip="B", lod=FINE) for z in (-1.6, -3.4)]
    for x, y, rot, z in ((X1, -6.15, 90, -7.42), (X1, 3.2, 90, -7.92), (X0, -6.15, -90, -7.8), (X0, 3.2, -90, -8.5)): pipe(x, y, rot, z)


# ================================================================ roof
def dormer(b, o, rot, *, wall, hw, front, hr, ze, pitch, op, z, us=(0,), name="", tablets=None, room=0, corner=0):
    """Dormer with a hipped roof of its own. o: point of the main eave below its middle, rot: direction of that eave. wall, front: how far its face and the edge of its tiles stand up the slope from the eave;
    hw, hr: half widths of both; ze, pitch: its eave and slope; op at us, z: windows. corner: the side (-1, 1) where a hip of the main roof passes close by."""
    c, s = np.cos(np.radians(rot)), np.sin(np.radians(rot)); W = lambda x, y: (o[0] + c * x - s * y, o[1] + s * x + c * y); back = lambda h: (h - ZE) / SLOPE; t = np.tan(np.radians(pitch)); top = ze + hr * t; so = ze - .33; zw = ze - .405
    b.roof([W(-hr, front), W(hr, front), W(hr, back(ze)), W(0, back(top)), W(-hr, back(ze))], z=ze, pitch=pitch, mat=RT, gables=[2, 3], name=name, tiles=dict(skip=(2, 3)), shadow=False)
    q = b.walls([W(-hw, wall), W(hw, wall)], ze - .02, ZE + wall * SLOPE - .06, ST, closed=False, name=name, shadow=False, collide=False)
    for u in us: q[0].put(op, hw + u, z, room=room, floor=4.55)
    with b.at(o[0], o[1], 0, rot=rot) as p:
        y0, z0 = wall, ZE + wall * SLOPE; f = front + .02; hf = hr - .09
        for k in (-1, 1):
            T = [(k * hw, y0, z0), (k * hw, y0, zw), (k * hw, back(zw), zw)]; p.poly(T if k < 0 else T[::-1], ST); T = [(k * hw, y0, z0), (k * hw, y0, ze - .02), (k * hw, back(ze - .02), ze - .02)]
            e = k * (hw + .005); Q = [(e, y0 - .02, z0 - .05), (e, back(so), so - .05), (e, back(so) - .11, so + .03), (e, y0 - .02, z0 + .09)]; p.quad(*(Q if k > 0 else Q[::-1]), JT, lod=FINE, tint=150)      # flashing up the side, dull grey
            a, d = np.array([k * hr, back(ze), ze]), np.array([0, back(top), top]); m1, m2 = np.array([-k * .15, 0, .15 * t]), np.array([k * .15, 0, 0])      # valley: one strip on each slope, sheet metal long since dull (the photograph from the front: a little brighter than the tile)
            for m, h, l in ((m1, .045, FINE), (m2, .045, FINE), (m2 * 1.4, .09, (1,))): ax = np.array([0, 0, h]); Q = [a + ax, d + ax, d + ax + m, a + ax + m]; n = np.cross(Q[1] - Q[0], Q[2] - Q[0]); p.quad(*(Q if n[2] > 0 else Q[::-1]), "roof_epdm", lod=l, tint=190)
            on = lambda x, y, h: (x, y, ZE + y * SLOPE + h); x = np.linspace(*sorted((k * (hr - .16), k * (hr + (.05 if k == corner else .32)))), 5); v0, v1 = back(ze) - .32, back(ze)      # its lower end: a white apron on the rolls of the tiles, a white dot in the aerial at every valley
            for i in range(4): h0, h1 = (.05, .085) if i % 2 == 0 else (.085, .05); p.quad(on(x[i], v0, h0), on(x[i + 1], v0, h1), on(x[i + 1], v1, h1), on(x[i], v1, h0), WP, lod=FINE)
            p.quad(on(x[0], v0, .10), on(x[4], v0, .10), on(x[4], v1, .10), on(x[0], v1, .10), WP, lod=(1,))
        p.box(-hw, hw, y0 - .012, y0, z0 - .03, z0 + .07, JT, skip="BD", lod=FINE, tint=140)
        path = [(-hf, back(so) + .2), (-hf, f), (hf, f), (hf, back(so) + .2)]
        p.sweep(path, Profile(-.27, -.075).to(-.085, -.075).to(-.085, -.02).to(-.05, 0).to(0, 0), EC, z=so, caps=False, lod=FINE, tint=205); p.sweep(path, Profile(0, 0).to(0, .125).to(-.012, .135).to(-.012, .17).to(-.05, .17), WP, z=so, caps=False, lod=FINE); p.sweep(path, Profile(-.05, .17).to(-.05, .285), GT, z=so, caps=False, lod=FINE); p.sweep(path, Profile(-.05, .285).to(.09, .285), GT, z=so, caps=False, lod=FINE)      # board and underside of the tiles
        p.sweep(path, Profile(-.27, 0).to(0, 0).to(0, .17), WP, z=so, caps=False, lod=(1,), tol=(0, 0, 0), min_out=(0, 0, 0), tint=140)
        for q in (Profile(-.02, .17).to(-.02, .30), Profile(-.02, .30).to(.09, .30)): p.sweep(path, q, GT, z=so, caps=False, lod=(1,), tol=(0, 0, 0), min_out=(0, 0, 0))
        p.sweep(path, Profile(0, 0).to(0, .30), WP, z=so, caps=False, lod=FAR, tol=(0, 0, 0), min_out=(0, 0, 0), tint=130)
        if tablets:                                                                             # white marble with grey veins, on a dark ledge
            z1, z2 = tablets
            for k in (-1, 1):
                a, e = sorted((k * (hw - .30), k * (hw + .025))); X = k * (hw + .05); Q = [(X, y0 - .02, z1), (X, y0 + .30, z1), (X, y0 + .30, z2), (X, y0 - .02, z2)]
                with p.at(uv=(1.75 * (room % 5) + .4 + .5 * k, .9733 * (room % 3) + .2 - z1)): p.box(a, e, y0 - .025, y0 + .30, z1, z2, "marble_veined", lod=FINE); sheet(p, a, e, z1, z2, y0 - .05, "marble_veined", (1,)); p.quad(*(Q if k > 0 else Q[::-1]), "marble_veined", lod=(1,))
                a, e = sorted((k * (hw - .30), k * (hw + .006))); p.box(a, e, y0 - .006, y0 + .30, z1 - .06, z1, GT, skip="TD", lod=FINE)
    # a closed block for the far shadows
    V = np.array([(*W(-hr, front), ze), (*W(hr, front), ze), (*W(hr, back(ze)), ze), (*W(-hr, back(ze)), ze), (*W(0, front + hr), top), (*W(0, back(top)), top)]); b.shadow(V, np.array([[0, 1, 4], [1, 2, 5], [1, 5, 4], [3, 0, 4], [3, 4, 5], [2, 3, 5], [0, 2, 1], [0, 3, 2]])); a = [W(-hw, wall), W(hw, wall), W(hw, back(ze)), W(-hw, back(ze))]; b.shadow(*prism_mesh(np.array(a), ZE + .3, ze))


def roof(b, w):
    r = b.roof(RING, z=ZE, pitch=PITCH, mat=RT, name="main roof"); r.gutter(P.gutter(h=.155, out=.13), GT, drop=.012)
    for i, x in enumerate((-10.91, -4.74, 1.51, 7.80)): dormer(b, (x, -10.65), 0, wall=.91, hw=1.85, front=.66, hr=2.10, ze=6.69, pitch=25, op=PAIR, z=4.86, name=f"front dormer {i}", tablets=(5.19, 5.81), room=31 * i + 3)
    for i, x in enumerate((-7.5, 4.23)): dormer(b, (x, 7.36), 180, wall=3.06, hw=1.425, front=2.81, hr=1.72, ze=7.95, pitch=21, op=ONE, z=6.18, name=f"plaza dormer {i}", room=31 * i + 140)
    for i, y in enumerate((-4.25, .90)): dormer(b, (-23.91, y), -90, wall=1.27, hw=1.43, front=.98, hr=1.69, ze=6.62, pitch=24, op=ONE, z=5.02, name=f"end dormer {i}", room=31 * i + 205, corner=1 - 2 * i)
    for x in (-14.9, 11.7):
        with b.at(x, -1.71, 8.71) as p: p.revolve(Profile(.16, -.12).to(.16, .04).to(.10, .09).to(.11, .15).to(.055, .22).to(0, .24), RT, n=(8, 0, 0), tint=95)
    with b.at(-13.0, -4.4, float(r.height(-13.0, -4.4))) as p: p.revolve(Profile(.06, -.1).to(.06, .10).to(.11, .11).to(.11, .15).to(.06, .20).to(0, .21), WP, n=(8, 0, 0), lod=FINE); p.box(-.2, .2, -.24, .14, -.13, .035, WP, skip="D", lod=FINE, tint=112)
    return r


# ================================================================ entrance
class Unit(Window):
    """Door of the front: white frame with canted corners, one leaf with eight square panes, side lights and transom. Panes are outlines (x, z) from the middle of the sill."""
    foot = False
    def __init__(self, w, h, shape, panes, leaf, **kw): super().__init__(w, h, shape=shape, frame=.05, mat=WN, **kw); self.G, self.leaf = [np.array(q, float) for q in panes], leaf
    def inset2(self): return .25
    def _paint_fill(self, p, l, y):
        o = self.outline(1)
        if l == 1: p.poly(np.c_[o[:, 0], np.full(len(o), y), o[:, 1]], self.mat, lod=(1,)); [p.poly(np.c_[q[:, 0], np.full(len(q), y - .045), q[:, 1]], self.glass, lod=(1,)) for q in self.G]
        else: p.poly(np.c_[o[:, 0], np.full(len(o), y), o[:, 1]], self.mat, lod=(2,)); [p.quad((a, y - .10, 1.2), (c, y - .10, 1.2), (c, y - .10, e), (a, y - .10, e), self.glass, lod=(2,)) for a, c, e in ((-.80, -.60, 2.4), (.60, .80, 2.4))]; p.quad((-.52, y - .10, 2.24), (.49, y - .10, 2.24), (.49, y - .10, 2.68), (-.52, y - .10, 2.68), self.glass, lod=(2,))
    def fill(self, p, mat):
        d, m, g = self.depth, self.mat, self.glass; face(p, Polygon(self.outline(0)).difference(unary_union([Polygon(q) for q in self.G])), d, m)
        for k, q in enumerate(self.G): lip(p, q, d, d + .035, m); p.pane(q, d + .035, g, k=k * 2.3)
        x0, x1, z1 = self.leaf
        for a, c, e, f in ((x0 - .004, x0 + .004, 0, z1), (x1 - .004, x1 + .004, 0, z1), (x0, x1, z1 - .004, z1 + .004)): sheet(p, a, c, e, f, d - .003, DK, FINE)
        for z in (.25, 1.08, 1.95): p.box(x1 - .012, x1 + .012, d - .016, d, z, z + .11, "aluminium", skip="B", lod=FINE)
        p.pipe([(x0 + .085, d, .83), (x0 + .085, d - .055, .85), (x0 + .085, d - .055, 1.10), (x0 + .085, d, 1.12)], .013, "bronze_dark", n=(6,), caps=False, lod=FINE); p.disc(x0 + .085, d, 1.20, .022, .012, "aluminium", 8)
        p.box(x0, x1, d - .03, d + .04, 0, .012, "aluminium", skip="BD", lod=FINE); p.mark("door", (x0 + x1) / 2, 0, 0, w=round(x1 - x0, 2), h=round(z1, 2), glass=True, button=False, reader=False)


def _unit():
    X, box4 = -1.625, lambda a, c, e, f: [(a - X, e + 3.65), (c - X, e + 3.65), (c - X, f + 3.65), (a - X, f + 3.65)]; h = .845; panes = [box4(a, c, e, f) for a, c in ((-2.01, -1.72), (-1.56, -1.27)) for e, f in ((-1.981, -1.651), (-2.451, -2.127), (-2.976, -2.684), (-3.421, -3.129))]
    panes += [box4(a, c, e, f) for a, c in ((-2.44, -2.22), (-1.04, -.82)) for e, f in ((-1.786, -1.499), (-2.439, -1.865), (-3.092, -2.512), (-3.452, -3.177))] + [box4(-2.15, -1.69, -1.408, -.96), box4(-1.595, -1.13, -1.408, -.96)]
    c = [(-.815, 2.242), (-.595, 2.242), (-.595, 2.66), (-.815, 2.43)]; panes += [c, [(-x, z) for x, z in c[::-1]]]; return Unit(1.69, 2.70, [(-h, 0), (h, 0), (h, 2.465), (h - .235, 2.70), (.235 - h, 2.70), (-h, 2.465)], panes, (-.545, .525, 2.164), depth=.04, use="lobby")


DOOR = _unit()
ARCHI = Profile(.325, 0).to(.325, .125).to(.318, .135).to(.285, .135).to(.275, .125).to(.268, .108).to(.150, .104).to(.140, .092).to(.030, .088).to(.022, .078).to(0, .074).to(0, -.06)
CAPM = Profile().by(.012).by(0, .025).cyma(.05, .055, True).by(.012).by(0, .035).to(0, .14)
BEDM = Profile().by(.012).by(0, .02).cyma(.05, .055, True).by(.015).by(0, .045).to(0, .12)
HOOD = Profile().by(.008).by(0, .03).cyma(.078, .10, True).by(.012).by(0, .02).by(.05).by(0, .115); HTOP = Profile(.148, .265).by(.016, .012).by(0, .073).to(0, .36)


def pediment(p, s):
    """Half of the broken segmental pediment, s = -1 left, 1 right: a full-depth arc with a moulded edge, open at the inner end; the field behind it lies deep."""
    P3 = [(1.955, 1.075), (1.42, 1.63), (.855, 1.875)]; (a, u), (c, v), (e, w) = P3; M = np.array([[c - a, v - u], [e - a, w - u]]); r2 = lambda x, z: x * x + z * z; cx, cz = np.linalg.solve(2 * M, [r2(c, v) - r2(a, u), r2(e, w) - r2(a, u)]); R = float(np.hypot(a - cx, u - cz)); foot, inner = 1.078, .855
    S = [(0, 0), (0, .625), (-.012, .64), (-.045, .64), (-.055, .615), (-.075, .605), (-.115, .565), (-.125, .54), (-.245, .53), (-.25, .52), (-.25, .16)]                      # section: distance from the edge, out of the wall
    def line(r, n): t0, t1 = np.arcsin(np.clip((foot - cz) / r, -1, 1)), np.arccos(np.clip((inner - cx) / r, -1, 1)); t = np.linspace(t0, t1, n); return np.c_[cx + r * np.cos(t), cz + r * np.sin(t)]
    for l, n, sec in ((0, 11, S), (1, 5, [(0, 0), (0, .62), (-.25, .52), (-.25, .16)]), (2, 3, [(0, 0), (0, .60), (-.25, .60)])):
        G = np.stack([np.c_[A + s * q[:, 0], np.full(n, -o), q[:, 1]] for d, o in sec for q in (line(R + d, n),)], 1); p.grid(G, TS, sharp_v=range(1, len(sec) - 1), flip=s < 0, lod=(l,), tint=132)
        q = [(o, line(R + d, 2)[-1][1]) for d, o in sec]; x = A + s * inner; k = [(x, -o, z) for o, z in q]                                                                  # inner end of the arc
        if l < 2: k = k + [(x, 0, q[-1][1])]; p.poly(k if s < 0 else k[::-1], TS, lod=(l,), tint=132)
    q = line(R - .25, 9); z1 = float(q[-1][1]); fld = np.r_[[(inner + .115, foot)], q[:-1][q[:-1, 0] > inner + .115], [(inner + .115, float(np.interp(inner + .115, q[::-1, 0], q[::-1, 1])))]]; ring = np.c_[A + s * fld[:, 0], fld[:, 1]]
    ring = ring if Polygon(ring).exterior.is_ccw else ring[::-1]; p.poly(np.c_[ring[:, 0], np.full(len(ring), -.16), ring[:, 1]], TS, lod=MID, tint=110); r2_ = np.array(orient(Polygon(ring).buffer(-.075, join_style=2)).exterior.coords)[:-1]; p.plate(r2_, .20, TS, lod=FINE, tint=110)
    a, c = sorted((A + s * inner, A + s * (inner + .115))); y = -.50; sheet(p, a, c, foot, z1 + .012, y, TS, MID, tint=124); xi, xo = A + s * inner, A + s * (inner + .115)     # upright at the inner end
    for x, d in ((xi, -s), (xo, s)): k = [(x, y, foot), (x, 0, foot), (x, 0, z1 + .02), (x, y, z1 + .02)]; p.quad(*(k if d > 0 else k[::-1]), TS, lod=MID, tint=124)


FLUTE = [(-.153, 0), (-.142, 0), (-.133, .018), (-.114, .0), (-.081, -.013), (-.048, .0), (-.034, .020), (-.022, .018), (-.014, .0), (.014, .0), (.022, .018), (.034, .020), (.048, .0), (.081, -.013), (.114, .0), (.133, .018), (.142, 0), (.153, 0)]       # section of the consoles: across, depth


def console(p, x):
    """Console with two cushions and a bead between them and a roll of the same section at its foot."""
    h = .153; Y = np.array([(.205, -.06), (.206, .06), (.228, .22), (.272, .42), (.298, .60), (.296, .74)]); t = np.radians([122, 85, 45, 5, -40, -90]); K = [(.105 + .092 * np.cos(q), -.147 + .089 * np.sin(q)) for q in t]      # distance from the wall, height
    for Q, n in ((Y, 132), (np.array(K)[::-1], 140)): p.grid(np.stack([[(x + u, -(o - d), z) for o, z in Q] for u, d in FLUTE]), TS, sharp_u=(1, 6, 7, 10, 11, 16), lod=FINE, tint=n)
    side = [(-o, z) for o, z in Y[::-1]] + [(-o, z) for o, z in K] + [(-.05, -.236), (-.05, .74)]
    for k in (-1, 1): r = [(x + k * h, y, z) for y, z in side]; p.poly(r if k > 0 else r[::-1], TS, lod=FINE, tint=128)
    p.slab([(-.05, .74), (-.30, .74), (-.29, .40), (-.20, 0), (-.20, -.20), (-.05, -.235)], x - h, x + h, TS, lod=(1,), tint=128)
    p.sweep([(x - h, 0), (x - h, -.30), (x + h, -.30), (x + h, 0)], CAPM, TS, z=.74, lod=FINE, tint=128); p.box(x - h - .06, x + h + .06, -.36, 0, .75, .88, TS, skip="TB", lod=(1,), tint=120)


def bead(p, P, w, d, y, tint=140):
    """Raised round band along points (x, z) on a plate whose face stands at y."""
    q = np.asarray(P, float); g = np.gradient(q, axis=0); n = np.c_[-g[:, 1], g[:, 0]] / np.hypot(*g.T)[:, None] * w / 2; p.grid(np.stack([np.c_[(q + n * k)[:, 0], np.full(len(q), y - e * d), (q + n * k)[:, 1]] for k, e in ((1, 0), (.52, 1), (-.52, 1), (-1, 0))], 1), TS, sharp_v=(1, 2), flip=True, lod=FINE, tint=tint)


def scroll(p, s):
    """Great S-scroll beside the middle window and the leaf-shaped bracket over it that carries the hood; s = -1 left, 1 right. Drawn as (distance from the axis, height), measured on two photographs."""
    X = lambda q: np.c_[A + s * np.asarray(q, float)[:, 0], np.asarray(q, float)[:, 1]]; way = lambda q: X(q)[::s]; cx, cz, r = 1.243, 2.075, .252; arc = lambda a0, a1, n, r0, r1=None: np.c_[cx + np.linspace(r0, r0 if r1 is None else r1, n) * np.cos(np.radians(np.linspace(a0, a1, n))), cz + np.linspace(r0, r0 if r1 is None else r1, n) * np.sin(np.radians(np.linspace(a0, a1, n)))]
    stem = np.array([(1.032, 3.30), (1.036, 3.14), (1.046, 3.00), (1.075, 2.86), (1.122, 2.72), (1.19, 2.575), (1.262, 2.45), (1.302, 2.385)]); out = np.r_[stem, [(1.290, 2.345)], arc(74, -82, 11, r)]
    ring = X(np.r_[out, [(.855, 1.80), (.855, 3.30)]]); ring = ring if Polygon(ring).exterior.is_ccw else ring[::-1]; p.plate(ring, .075, TS, lod=FINE, tint=132)
    m = X([(1.03, 3.30), (1.05, 2.98), (1.19, 2.57), (1.44, 2.27), (1.495, 2.07), (1.40, 1.88), (.855, 1.80), (.855, 3.30)]); m = m if Polygon(m).exterior.is_ccw else m[::-1]; p.plate(m, .075, TS, lod=(1,), tint=130)
    bead(p, way(np.r_[arc(-200, 74, 20, r - .019)]), .036, .016, -.075); bead(p, way(arc(-880, 35, 40, .028, .172)), .040, .020, -.075); bead(p, way((stem - [.024, 0])[::-1]), .032, .014, -.075)
    for q in ([(1.044, 2.62), (1.044, 2.29)], [(.985, 2.62), (.862, 2.485)], [(.862, 2.485), (.972, 2.345)], [(.972, 2.345), (.862, 2.17)], [(.862, 2.17), (.985, 1.99)], [(.985, 3.22), (.985, 2.62)]): bead(p, way(q[::-1] if q[0][1] > q[1][1] else q), .018, .012, -.075)
    a, c = sorted((A + s * 1.18, A + s * 1.505)); p.box(a, c, -.10, 0, 1.815, 1.845, TS, skip="B", lod=FINE)
    # bracket: a leaf that hangs down, its tip curls forward; round eye at the outer upper corner
    U = [(-1, 0), (-1, .45), (-.80, .86), (-.46, .98), (-.20, .84), (0, 1.0), (.20, .84), (.46, .98), (.80, .86), (1, .45), (1, 0)]; L_ = [(3.18, .975, .022, .100), (3.195, .975, .040, .140), (3.235, .975, .058, .138), (3.30, .978, .080, .118), (3.39, .984, .108, .138), (3.48, .990, .128, .168), (3.56, .996, .136, .186), (3.66, .998, .138, .182), (3.76, .998, .138, .170)]
    G = np.stack([[(A + s * c_ + u * w, -.0 - f * o, z) for z, c_, w, o in L_] for u, f in U]); p.grid(G, TS, sharp_u=(1, 4, 6, 9), lod=FINE, tint=130)
    for a_, z, r_, o in ((1.150, 3.545, .044, .150), (.880, 3.565, .030, .165)):
        with p.at(A + s * a_, 0, z, tilt=(90, 0)) as q: q.revolve(Profile(r_, .02).to(r_, o).to(r_ * .8, o + r_ * .45).to(r_ * .38, o + r_ * .75).to(0, o + r_ * .82), TS, n=(9, 0, 0), lod=FINE, tint=140)


def lantern(p, x):
    """Black hexagonal carriage lamp on a curved arm."""
    y = -.33; lo, hi, r = polygon(.078, 6), polygon(.150, 6), polygon(.182, 6); z0, z1, z2 = -1.053, -.582, -.447
    with p.at(x, y, 0) as q:
        q.extrude(polygon(.088, 6), z0 - .02, z0 + .012, BK, bottom=True, lod=FINE); q.extrude(r, z1, z1 + .02, BK, bottom=True, top=False, lod=MID); q.revolve(Profile(.045, z2 - .02).to(.05, z2).to(.028, z2 + .02).to(.012, z2 + .045).to(.02, z2 + .07).to(.002, -.33), BK, n=(6, 0, 0), lod=FINE); q.revolve(Profile(.006, -1.16).to(.03, -1.145).to(.02, -1.12).to(.05, -1.095).to(.075, z0 - .02), BK, n=(8, 0, 0), lod=FINE)
        for i in range(6): j = (i + 1) % 6; q.quad((*lo[i], z0), (*lo[j], z0), (*hi[j], z1), (*hi[i], z1), "glass_clear", lod=MID, tint=60); q.bar([(*lo[i], z0), (*hi[i], z1)], .017, .017, BK, caps=False, lod=FINE); q.poly([(*r[i], z1 + .02), (*r[j], z1 + .02), (0, 0, z2 + .03)], BK, lod=MID)
        q.revolve(Profile(.022, z0).to(.022, z0 + .10).to(.036, z0 + .13).to(.036, z0 + .30).to(0, z0 + .33), "lamp_glow", n=(6, 4, 0)); sheet(q, -.13, .13, z0, z2, -.1, BK, FAR); q.mark("light", 0, 0, -.82, light="lantern")
    p.box(x - .085, x + .085, -.03, 0, -1.553, -1.23, BK, skip="B", lod=MID); p.pipe([(x, -.03, -1.44), (x, -.13, -1.47), (x, -.25, -1.42), (x, -.32, -1.30), (x, y, -1.15)], .018, BK, n=(6,), lod=FINE); arm = [(-.03, -1.44), (-.25, -1.43), (-.335, -1.15)]; [p.quad(*[(x, y_, z_ + e) for (y_, z_), e in zip((q0, q1, q1, q0), (-.02, -.02, .02, .02))][::k], BK, lod=(1,)) for q0, q1 in zip(arm, arm[1:]) for k in (1, -1)]; p.disc(x, -.03, -1.52, .03, .02, BK, 8); p.pipe([(x, -.03, -1.29), (x, -.09, -1.27), (x, -.13, -1.32), (x, -.10, -1.38)], .010, BK, n=(5,), lod=FINE)


def entrance(b, w):
    f = w.front; n = f.recess(Void(1.91, 3.42, depth=1.17, passage=False), -1.625 - X0, -3.65, mat=ST); n.put(DOOR, n.L / 2, -3.65, floor=FL[1])
    with b.at(0, Y0, 0) as p:
        a, c = -2.58, -.67
        p.quad((a, .055, -.865), (c, .055, -.865), (c, .055, -.29), (a, .055, -.29), MB, uv=[(.03, .06), (1.57, .06), (1.57, .52), (.03, .52)])                                  # name on pink marble over the door, ceiling behind it
        p.quad((a, 1.17, -.865), (c, 1.17, -.865), (c, .055, -.865), (a, .055, -.865), ST); p.letters("MODERN", .143, DK, x=-1.62, z=-.534, y=.0515, width=1.0); p.letters("LANGUAGES", .138, DK, x=-1.62, z=-.750, y=.0515, width=1.365)
        for x, k in ((a, 1), (c, -1)):                                                              # stone lining of the recess
            q = [(x + k * .012, 0, -3.65), (x + k * .012, .35, -3.65), (x + k * .012, .35, -.865), (x + k * .012, 0, -.865)]; p.quad(*(q if k > 0 else q[::-1]), TS, lod=FINE)
        p.box(c - .05, c - .004, .14, .20, -2.63, -2.51, BK, skip="R", lod=FINE)                      # card reader
        p.box(a, c, -.03, .055, -.29, .07, TS, skip="BLRT", lod=MID)                                  # plain panel over the marble
        p.surround([(c - .004, -3.32), (c - .004, .061), (a + .004, .061), (a + .004, -3.32)], ARCHI, TS, lod=FINE); p.surround([(c, -3.68), (c, .065), (a, .065), (a, -3.68)], Profile(.325, 0).to(.325, .125).to(0, .10).to(0, .03), TS, lod=(1,), tol=(0, 0, 0), min_out=(0, 0, 0))
        hole = box(a, -4, c, .07); body = box(-3.213, -3.70, -.033, .905).difference(hole); face(p, body, -.055, TS, FINE); face(p, body, -.06, TS, (1,)); face(p, body, -.14, TS, FAR)
        for x0, k in ((-3.213, 1), (-.033, -1)): q = [(x0, -.055, -3.70), (x0, 0, -3.70), (x0, 0, .905), (x0, -.055, .905)]; p.quad(*(q if k < 0 else q[::-1]), TS, lod=MID)
        for x0, x1, d in ((-3.228, -2.905, .092), (-.341, -.018, .092), (-2.918, -2.572, .150), (-.678, -.328, .150)): p.box(x0, x1, -d, 0, -3.70, -3.32, TS, skip="BD", lod=FINE)
        for x0, x1, y in ((-3.21, -2.91, -.0575), (-.34, -.036, -.0575), (-2.85, -2.73, -.108), (-.52, -.40, -.108)): sheet(p, x0, x1, -2.223, -2.217, y - .002, "stucco_taupe", FINE, tint=100)
        for x in (-3.060, -.186): console(p, x)
        p.sweep([(-2.75, -.055), (-.50, -.055)], BEDM, TS, z=.76, lod=FINE); p.letters("532", .13, DK, x=-1.63, z=.476, y=-.0585, width=.225)
        # cornice: over the consoles it stands farther out
        CORONA = Profile(-.50, 0).to(-.045, 0).to(-.045, .008).to(0, .008).to(0, .135).to(.012, .14).cavetto(.018, .022).to(.030, .172).to(-.03, .198).to(-.50, .20)
        for x0, x1 in ((-3.495, -2.592), (-.647, .262)): p.sweep([(x0, 0), (x0, -.575), (x1, -.575), (x1, 0)], CORONA, TS, z=.88, lod=FINE, caps=False, tint=136)
        p.sweep([(-2.60, -.51), (-.64, -.51)], CORONA, TS, z=.88, lod=FINE, caps=False, tint=136); p.box(-3.52, .285, -.60, 0, .88, 1.08, TS, skip="B", lod=(1,), tint=134); p.box(-3.52, .285, -.60, 0, .74, 1.08, TS, skip="B", lod=FAR)
        for s in (-1, 1): pediment(p, s); scroll(p, s); lantern(p, -1.625 + s * 1.945)
        # frame of the middle window: two steps, a rounded frieze and a hood between the brackets
        x0, x1, g0, g1 = -2.475, -.771, -2.24, -1.006; win = box(g0, 0, g1, 3.28); g = box(x0, 1.12, x1, 3.44).difference(win); i = box(g0 - .11, 0, g1 + .11, 3.36); face(p, i.intersection(box(x0, 1.12, x1, 9)).difference(win), -.085, TS, FINE); face(p, g.difference(i), -.115, TS, FINE); face(p, g, -.10, TS, (1,)); face(p, box(x0, 1.12, x1, 3.9).difference(win), -.14, TS, FAR)
        lip(p, [(g1 + .11, 1.0), (g1 + .11, 3.36), (g0 - .11, 3.36), (g0 - .11, 1.0)], -.115, -.085, TS); lip(p, [(g1, 1.0), (g1, 3.28), (g0, 3.28), (g0, 1.0)], -.085, 0, TS)
        for x, k in ((x0, -1), (x1, 1)): q = [(x, -.115, 1.12), (x, 0, 1.12), (x, 0, 3.62), (x, -.115, 3.62)]; p.quad(*(q if k > 0 else q[::-1]), TS, lod=FINE)
        p.box(g0, g1, -.115, .09, 1.115, 1.175, TS, skip="BD", lod=FINE); p.sweep([(x0 + .012, -.09), (x1 - .012, -.09)], Profile(0, 0).to(.018, 0).to(.018, .015).curve(.045, .065, True, 4).curve(-.045, .065, True, 4, join=True).to(.0, .165), TS, z=3.44, lod=FINE); p.box(x0, x1, -.12, 0, 3.44, 3.64, TS, skip="BTD", lod=(1,), tint=118)
        p.sweep([(-2.81, 0), (-2.81, -.10), (-.435, -.10), (-.435, 0)], HOOD, TS, z=3.62, lod=FINE); p.sweep([(-2.81, 0), (-2.81, -.10), (-.435, -.10), (-.435, 0)], HTOP, TS, z=3.62, lod=FINE, tint=104); p.box(-2.95, -.295, -.24, 0, 3.72, 3.98, TS, skip="B", lod=COARSE)
        for s in (-1, 1): a_, c_ = sorted((A + s * .855, A + s * 1.16)); p.box(a_, c_, -.15, 0, 3.24, 3.72, TS, skip="BT", lod=(1,))
    b.entrance = (-1.62, Y0)


# ================================================================ sunk areas round the house
RH = [1.02 - .135 * k for k in range(8)]; CK, RW, FLR = "step_concrete", "concrete_formed", "walk_concrete"          # heights of the rails above the kerb; kerbs, walls and floors of the sunk areas
NE = [(4.4, -7.86), (3.2, -7.15), (1.4, -6.20), (.5, -5.88), (-1.0, -5.50), (-2.7, -4.92), (-5.7, -3.74), (-9.92, -3.71)]                       # crest beside the north-east end: (y, top of the kerb), lidar
SWK = [(-9.92, -3.56), (-5.7, -3.72), (-2.5, -3.84)]; SWL = [(-2.5, -6.10), (-1.2, -6.32), (-.2, -7.06), (.8, -7.56), (1.8, -7.98), (3.0, -8.10), (4.6, -8.30), (6.2, -8.60)]      # the same at the south-west end, above and below the bank
WALK_NE = [(-9.92, -7.40), (-.5, -7.42), (5.0, -8.08), (7.2, -8.52)]; WALK_SW = [(-9.92, -7.44), (-7.2, -7.47), (-6.0, -7.75), (-3.0, -8.10), (0, -8.40), (4.5, -8.44), (6.49, -8.72)]
WING = [(-24.5, -2.5, -3.80, -6.6), (-25.6, -1.73, -3.80, -6.9), (-26.6, -1.03, -4.02, -6.95), (-27.5, -.40, -4.48, -6.6), (-28.4, .22, -4.85, -6.3)]                       # retaining wall that holds the upper bank: x, y, top, ground below


def left_of(q, t):
    """The line q moved to its left by t, with mitred corners."""
    q = np.asarray(q, float); d = np.diff(q, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]; m = np.vstack([n[:1], n[:-1] + n[1:], n[-1:]]); m[1:-1] *= (2 / np.maximum((m[1:-1] ** 2).sum(1), .4))[:, None]; return q + m * t


def few(P, tol):
    """Points of an open line that it needs to stay within tol of its full form (Douglas-Peucker in space)."""
    P = np.asarray(P, float); d = P[-1] - P[0]; L = max(float(np.linalg.norm(d)), 1e-9); h = np.linalg.norm(P - P[0] - ((P - P[0]) @ d / L ** 2)[:, None] * d, axis=1); k = int(h.argmax())
    return [0, len(P) - 1] if h[k] < tol else few(P[:k + 1], tol)[:-1] + [k + i for i in few(P[k:], tol)]


def rim(b, P, floor, t=.24, back=1.6, cap=.16, m=RW):
    """Retaining wall along points (x, y, top) with the low side on the right hand: face down to `floor` (one height, or one per point), a concrete kerb on it. back: how deep its outer face goes into the ground."""
    P = np.asarray(P, float); O = np.c_[left_of(P[:, :2], t), P[:, 2]]; lo = np.broadcast_to(np.asarray(floor, float), len(P)) - .12; at = lambda q, z: (q[0], q[1], z); S = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]
    b.sweep(P, Profile(0, -cap).to(0, 0).to(-t, 0).to(-t, -back), CK, lod=FINE, tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, 0, 0), caps=False)
    for i in range(len(P) - 1):
        a, c, e, g = P[i], P[i + 1], O[i + 1], O[i]; lean = float(np.linalg.norm(c - a) / max(np.hypot(*(c - a)[:2]), 1e-6))
        for top, l in ((cap * lean - .001, FINE), (0, (1,))): b.quad(at(a, lo[i]), at(c, lo[i + 1]), at(c, c[2] - top), at(a, a[2] - top), m, lod=l, uv=[(S[i], lo[i]), (S[i + 1], lo[i + 1]), (S[i + 1], c[2] - top), (S[i], a[2] - top)])
        b.quad(a, c, e, g, CK, lod=(1,)); b.quad(at(e, e[2] - back), at(g, g[2] - back), g, e, CK, lod=(1,)); r = np.array([a, c, e, g]); b.collide(*prism_mesh(r[:, :2], np.array([lo[i], lo[i + 1], lo[i + 1], lo[i]]), r[:, 2]))
    for p, q, z in ((P[-1], O[-1], lo[-1]), (O[0], P[0], lo[0])): b.quad(at(p, z), at(q, z), q, p, m, lod=(1,)); b.quad(at(p, z), at(q, z), at(q, q[2] - cap), at(p, p[2] - cap), m, lod=FINE); b.quad(at(p, p[2] - cap), at(q, q[2] - cap), q, p, CK, lod=FINE)   # its two ends
    k = few(P, .4); [b.quad(at(P[i], lo[i]), at(P[j], lo[j]), P[j], P[i], m, lod=FAR) for i, j in zip(k, k[1:]) if S[j] - S[i] > 1.5]


def trio(w=.038, d=.046):
    """Group of three uprights, 0.29 m wide, with two heavier cross pieces."""
    p = Part(); h = .145
    for x in (-h + w / 2, h - w / 2): p.box(x - w / 2, x + w / 2, -d / 2, d / 2, -.03, 1.003, BK, skip="TD", lod=FINE)
    p.box(-.012, .012, -.012, .012, RH[7], 1.003, BK, skip="TD", lod=FINE)
    for k in (2, 4): p.box(-h + w, h - w, -.02, .02, RH[k] - .018, RH[k] + .018, BK, skip="LR", lod=FINE)
    for y, s in ((-.03, 1), (.03, -1)): p.quad(*[(-.05, y, 0), (.05, y, 0), (.05, y, 1.0), (-.05, y, 1.0)][::s], BK, lod=(1,))
    return p


TRIO, STOUT = trio(), trio(.06, .06)


def railing(b, P, groups, out=1, stout=1.9):
    """Black railing of eight flat rails along points (x, y, height of the kerb), as measured on film_01 and on the photograph of 2005; groups: metres along the line at which three uprights stand together; out: 1 if the street lies to the right; stout: so far from the first end its uprights are thicker."""
    P = np.asarray(P, float); S = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]
    for k, h in enumerate(RH): b.bar(P + [0, 0, h], *((.05, .035) if k == 0 else (.03, .018)), BK, lod=FINE)
    for s in groups: i = min(np.searchsorted(S, s, "right") - 1, len(P) - 2); d = (P[i + 1] - P[i]) / (S[i + 1] - S[i]); b.put(STOUT if s < stout or (len(P) == 4 and s > S[-1] - stout) else TRIO, *(P[i] + d * (s - S[i])), rot=float(np.degrees(np.arctan2(d[1], d[0]))))
    for a, c in zip(P, P[1:]):
        d = (c - a)[:2] / np.hypot(*(c - a)[:2]); o = np.array([d[1], -d[0], 0]) * .012; up = lambda q, z: q + np.array([0, 0, z])
        for g in (1, -1):
            for z0, z1 in [(RH[k] - .02, RH[k] + .018) for k in (0, 2, 4, 7)]: b.quad(*[up(a + o * g, z0), up(c + o * g, z0), up(c + o * g, z1), up(a + o * g, z1)][::g], BK, lod=(1,))
        w = [a, c, up(c, 1.05), up(a, 1.05)]; b.collide_quad(*w); b.collide_quad(*w[::-1])
    k = [P[i] for i in few(P, .3)]; [b.quad(*[a + [0, 0, .93], c + [0, 0, .93], c + [0, 0, 1.04], a + [0, 0, 1.04]][::out], BK, lod=FAR) for a, c in zip(k, k[1:]) if np.hypot(*(c - a)[:2]) > 2]


def way(b, x0, x1, Z, m=FLR, far=None):
    """Floor between x0 and x1 that follows the heights Z = [(y, z), ...]; far: its points seen from afar."""
    for l, z in ((MID, Z), (FAR, far or [Z[0], Z[-1]])): [b.quad((x0, a, c), (x1, a, c), (x1, e, g), (x0, e, g), m, lod=l) for (a, c), (e, g) in zip(z, z[1:])]
    for (a, c), (e, g) in zip(Z, Z[1:]): b.collide_quad((x0, a, c), (x1, a, c), (x1, e, g), (x0, e, g))
    pave(b, [(x0, Z[0][0]), (x1, Z[0][0]), (x1, Z[-1][0]), (x0, Z[-1][0])])


def pave(b, ring): b.paving.append(np.round(b.campus(np.array(ring, float)), 2).tolist())


def areaway(b):
    # ---- light wells behind the railing of the front, left and right of the door; landing between them
    zk, yk = -3.695, -11.02
    for xa, xb, G in ((.37, 19.57, [.48] + [1.375 + 2.01 * k for k in range(9)]), (-22.67, -3.71, [1.65 + 2.01 * k for k in range(9)] + [18.65])):
        q = [(xa, Y0, -7.21), (xa, yk, -7.33), (xb, yk, -7.33), (xb, Y0, -7.21)]; b.quad(*q, FLR, tint=100); b.collide_quad(*q); T = [zk + .008 if abs(x + 1.67) < 2.5 else zk for x in (xb, xa)]
        rim(b, [(xb, Y0 - .02, T[0]), (xb, yk, T[0]), (xa, yk, T[1]), (xa, Y0 - .02, T[1])], -7.33); railing(b, [(xa - .08, Y0 - .08, zk), (xa - .08, yk - .08, zk), (xb + .08, yk - .08, zk), (xb + .08, Y0 - .08, zk)], [.09, 1.20] + [1.26 + g for g in G] + [1.26 + xb - xa + .16 + s for s in (.06, 1.17)])
        b.pit([(xa - .07, yk - .08), (xb + .07, yk - .08), (xb + .07, Y0 + .15), (xa - .07, Y0 + .15)], -7.55)
    r = [(-3.63, Y0), (-3.63, -11.36), (-2.9, -11.51), (-1.62, -11.60), (-.4, -11.51), (.29, -11.36), (.29, Y0)]; b.poly([(*q, -3.655) for q in r], FLR, tint=150); b.collide([(*q, -3.655) for q in r], earcut2([np.array(r)])); pave(b, r); b.sweep(r[1:6], Profile(0, -.25).to(0, 0), FLR, z=-3.655, lod=MID, caps=False, tint=150); [b.quad((*p, -3.905), (*q, -3.905), (*q, -3.655), (*p, -3.655), FLR, lod=MID, tint=150) for p, q in (r[5:7], r[0:2])]
    # ---- sunk walk at the north-east end; its outer wall runs out where the bank reaches the floor
    way(b, X1, 21.22, WALK_NE); e = [(21.22, 4.4, -8.008), (21.22, 5.0, -8.08), (21.22, 7.2, -8.52), (X1, 7.2, -8.52)]; [b.quad((*p[:2], p[2] - .4), (*q[:2], q[2] - .4), q, p, FLR, lod=MID) for p, q in zip(e, e[1:])]  # its free edges, where the bank lies a little lower
    N = [(21.22, y, z) for y, z in NE]; fl = [np.interp(y, *zip(*WALK_NE)) for y, _ in NE]; rim(b, N + [(X1 + .02, -9.92, NE[-1][1])], fl + [-7.40])
    railing(b, [(X1 + .19, -10.0, -3.71), (21.30, -10.0, -3.71)] + [(21.30, y, z) for y, z in NE[::-1][1:7]], [.10, 1.16, 1.42, 3.4, 5.4, 7.4, 9.4, 11.3, 12.4])
    for y0, y1, z in ((-10.0, .3, -7.62), (.3, 3.4, -8.02), (3.4, 7.2, -8.72)): b.pit([(X1 - .15, y0), (21.30 if y0 < 3 else 21.24, y0), (21.30 if y0 < 3 else 21.24, y1), (X1 - .15, y1)], z)
    # ---- the same at the south-west end, open to the bank below the wall that holds the upper one
    way(b, -24.5, X0, WALK_SW, far=[WALK_SW[0], WALK_SW[4], WALK_SW[-1]]); f = lambda y: float(np.interp(y, *zip(*WALK_SW))); rim(b, [(X0 - .02, -9.92, -3.56)] + [(-24.5, y, z) for y, z in SWK], [-7.44] + [f(y) for y, _ in SWK]); rim(b, [(-24.5, y, z) for y, z in SWL], [f(y) for y, _ in SWL], t=.16)
    W = np.array(WING); rim(b, W[:, :3], W[:, 3] - .9, back=1.2); railing(b, [(X0 - .25, -10.0, -3.56), (-24.62, -10.0, -3.56)] + [(-24.62, y, z) for y, z in SWK[1:]] + [(x - .03, y - .1, z) for x, y, z, _ in WING[1:4]], [.10, 1.20, 1.50, 3.5, 5.5, 7.4, 8.75, 10.1, 11.4, 12.3], out=-1)
    # ---- west corner: walk behind the wall above the drive, dead end between the house and the plaza
    C = [(-25.2, 6.49, -8.74), (-23.04, 6.49, -8.72), (-17.70, 6.49, -8.50), (-17.95, 7.87, -8.50), (-23.04, 7.87, -8.74), (-25.2, 7.87, -8.80)]; [b.quad(*q, FLR, lod=MID) for q in ([C[0], C[1], C[4], C[5]], [C[1], C[2], C[3], C[4]])]; b.quad(C[0], C[2], C[3], C[5], FLR, lod=FAR); [b.collide_quad(*q) for q in ([C[0], C[1], C[4], C[5]], [C[1], C[2], C[3], C[4]])]
    for e in ([C[4], C[5], C[0], (-24.5, 6.49, -8.72), (-24.5, 6.2, -8.68)], [(-11.81, 7.30, -8.44), (-17.76, 7.30, -8.50)]): [b.quad((*p[:2], p[2] - .35), (*q[:2], q[2] - .35), q, p, FLR, lod=MID) for p, q in zip(e, e[1:])]
    q = [(-17.76, 6.49, -8.50), (-11.81, 6.49, -8.44), (-11.81, 7.30, -8.44), (-17.76, 7.30, -8.50)]; b.quad(*q, FLR); b.collide_quad(*q); b.quad((-11.81, 7.30, -8.6), (-11.81, 6.49, -8.6), (-11.81, 6.49, -4.35), (-11.81, 7.30, -4.35), RW); b.collide_quad((-11.81, 7.30, -8.6), (-11.81, 6.49, -8.6), (-11.81, 6.49, -4.35), (-11.81, 7.30, -4.35)); b.box(-11.81, -11.6, 6.36, 7.30, -5.9, -4.35, RW, skip="DL", lod=MID); b.quad((-11.81, 6.49, -5.9), (-11.81, 6.36, -5.9), (-11.81, 6.36, -4.35), (-11.81, 6.49, -4.35), RW, lod=MID); pave(b, [(-25.2, 6.49), (-11.81, 6.49), (-11.81, 7.28), (-17.76, 7.28), (-17.97, 7.87), (-25.2, 7.87)])
    D = [(-18.06, 8.12, -8.36), (-23.0, 8.12, -8.58), (-25.3, 8.12, -8.66), (-26.1, 9.1, -9.05), (-26.1, 11.0, -9.62)]; rim(b, D, -10.95, t=.25, back=1.2); railing(b, [(x, 8.0, z) for x, _, z in ((-18.25, 0, -8.37), (-23.0, 0, -8.58), (-25.2, 0, -8.66))], [.10] + [1.0 + 1.98 * k for k in range(3)] + [6.85])
    for r, z in (([(-24.58, -10.0), (X0 + .15, -10.0), (X0 + .15, -6.4), (-24.58, -6.4)], -7.95), ([(-24.58, -6.4), (X0 + .15, -6.4), (X0 + .15, -3.2), (-24.58, -3.2)], -8.3), ([(-24.58, -3.2), (X0 + .15, -3.2), (X0 + .15, 6.4), (-24.58, 6.4)], -8.95), ([(-25.2, 6.4), (-17.8, 6.4), (-17.98, 7.95), (-25.2, 7.95)], -9.0), ([(-17.8, 6.4), (-11.75, 6.4), (-11.75, 7.4), (-17.8, 7.4)], -8.75)): b.pit(r, z)


# ================================================================ portico on Tull Plaza
PC, PR, F0, TH = (AX, -2.345), 14.353, 15.93, .28; ZS, ZD, ZJ, ZC, ZT = -2.40, -1.59, -1.145, -.745, -.67; GY, PK, MV, JT, CT = "stucco_bright", "marble_etowah", "marble_plain", "paint_grey", -5.34      # centre and radius of the curved screen, half its angle, its thickness; soffit, drip, joint, cap, top
def on(f, r=PR): f = np.radians(f); return PC[0] + r * np.sin(f), PC[1] + r * np.cos(f)
def S(f): return PR * np.radians(F0 - np.asarray(f, float))


def chop(P, N, T, E, I, step):
    """Cuts a mesh along the planes x = n * step, so that long flat pieces can follow a curve."""
    V = np.c_[P, N, T]; c = V[I, 0]; lo, hi = np.floor(c.min(1) / step + 1e-6), np.ceil(c.max(1) / step - 1e-6); far = hi - lo > 1; new, own, tri, n = [], [], [], len(V)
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
    if not new: return P, N, T, E, I
    V = np.concatenate([V] + new); E = np.concatenate([E, E[own]]); return V[:, :3], V[:, 3:6], V[:, 6:8], E, np.concatenate([I[~far], np.array(tri, np.int64)])


class Arc:
    """What is drawn flat here (x to the right as seen from the plaza, out = -y) is laid round the centre of the screen: y = 0 at its front, x = 0 at its left end."""
    def __init__(self, b): self.b, self.t = b, Part(b._seed)
    def __enter__(self): return self.t
    def __exit__(self, kind, *_):
        if kind: return
        L = float(S(-F0))
        for l, step in zip(ALL, (L / 12, L / 4, L / 2)):
            P, N, T, E, I = self.t.geo[l].arrays()
            if not len(I): continue
            P, N, T, E, I = chop(P, N, T, E, I, step); f, r = np.radians(F0) - P[:, 0] / PR, PR - P[:, 1]; s, c = np.sin(f), np.cos(f)
            self.b.emit(np.c_[PC[0] + r * s, PC[1] + r * c, P[:, 2]], I, np.c_[-N[:, 0] * c - N[:, 1] * s, N[:, 0] * s - N[:, 1] * c, N[:, 2]], T, E[:, 0], tint=E[:, 1], seed=E[:, 2], lod=(l,), uv_done=True)


def round_lamp():
    """Round white bulkhead lamp behind a cage."""
    p = Part(); a = np.linspace(0, 2 * np.pi, 17)[:-1]
    with p.at(tilt=(90, 0)) as q: q.revolve(Profile(.14, 0).to(.14, .05).to(.112, .05), WP, n=(14, 0, 0)); q.revolve(Profile(.112, .05).to(.112, .08).to(.095, .125).to(.056, .155).to(0, .165), "lamp_glow", n=(14, 0, 0))
    p.pipe(np.c_[np.cos(a) * .128, np.full(16, -.115), np.sin(a) * .128], .011, WP, n=(5,), closed=True, lod=FINE)
    for t in (np.pi / 6, np.pi / 2, 5 * np.pi / 6): c, s = np.cos(t), np.sin(t); p.pipe([(c * r, y, s * r) for r, y in ((.136, -.04), (.131, -.11), (.083, -.18), (0, -.198), (-.083, -.18), (-.131, -.11), (-.136, -.04))], .009, WP, n=(5,), caps=False, lod=FINE)
    p.box(-.11, .11, -.16, 0, -.11, .11, "lamp_glow", skip="B", lod=(1,)); p.mark("light", 0, -.25, 0, light="spot"); return p


def portico(b, w):
    g, pl = 100, 60; L = float(S(-F0)); xa, xb = AX - 2.20, AX + 2.20; ia, ib = xa + .62, xb - .62; row = lambda x0, x1: ((x0, x1), (2 * AX - x1, 2 * AX - x0))      # both rows of posts lie in line with the two middle piers
    seam = lambda p, x0, z0, x1, z1, y=-.003: (lambda d: p.quad(*[(x, y, z) for x, z in ((x0 - d[1], z0 + d[0]), (x0 + d[1], z0 - d[0]), (x1 + d[1], z1 - d[0]), (x1 - d[1], z1 + d[0]))], JT, lod=FINE))(np.array([x1 - x0, z1 - z0]) / np.hypot(x1 - x0, z1 - z0) * .005)
    with Arc(b) as t:
        for z0, z1, y in ((ZS, ZD, 0), (ZD + .07, ZJ - .02, 0), (ZJ - .02, ZJ + .02, .03), (ZJ + .02, ZC, 0)): t.quad((0, y, z0), (L, y, z0), (L, y, z1), (0, y, z1), GY, tint=g if y == 0 else 0, lod=FINE)
        t.quad((0, 0, ZJ - .02), (L, 0, ZJ - .02), (L, .03, ZJ - .02), (0, .03, ZJ - .02), GY, tint=g, lod=FINE); t.quad((0, .03, ZJ + .02), (L, .03, ZJ + .02), (L, 0, ZJ + .02), (0, 0, ZJ + .02), GY, tint=g, lod=FINE)
        t.box(-.028, L + .028, -.028, 0, ZD, ZD + .07, GY, skip="B", tint=30, lod=FINE); t.box(-.03, L + .03, -.03, TH + .03, ZC, ZT, GY, tint=30, lod=FINE)
        for l in COARSE: t.quad((0, 0, ZS), (L, 0, ZS), (L, 0, ZT), (0, 0, ZT), GY, tint=g, lod=(l,)); t.quad((0, 0, ZT), (L, 0, ZT), (L, TH, ZT), (0, TH, ZT), GY, tint=30, lod=(l,))
        t.quad((0, -.03, ZJ - .03), (L, -.03, ZJ - .03), (L, -.03, ZJ + .02), (0, -.03, ZJ + .02), JT, lod=(1,)); t.quad((0, TH, ZS), (L, TH, ZS), (L, 0, ZS), (0, 0, ZS), GY, tint=g); t.quad((L, TH, ZS), (0, TH, ZS), (0, TH, ZT), (L, TH, ZT), GY, tint=g)
        for f in (0, 11.3, -11.3): x = float(S(f)); t.box(x - .072, x + .072, -.006, 0, ZJ + .025, -.83, JT, skip="B", lod=FINE, tint=100); sheet(t, x - .072, x + .072, ZJ + .025, -.83, -.03, JT, (1,), tint=100)
        for a, c, uv in ((0, float(S(13.36)), (2.1, 2.62)), (float(S(-13.36)), L, (5.95 - float(S(-13.36)), 2.62))):      # pink marble over the outer piers
            with t.at(uv=uv) as p: p.box(a, c, -.012, 0, ZS + .004, ZD - .004, PK, skip="B", lod=FINE); sheet(p, a, c, ZS, ZD, -.04, PK, (1,)); sheet(p, a, c, ZS, ZD, -.10, PK, FAR)
        for s in (-1, 1): x0, x1 = sorted((float(S(0)), float(S(s * 5.0)))); q = [(x0, ZS), (x1, ZS), (x1, -1.756 if s < 0 else -1.756), (x0, -2.17)] if s > 0 else [(x0, ZS), (x1, ZS), (x1, -2.17), (x0, -1.756)]; t.plate(q, .085, GY, tint=30, lod=MID)      # gable of two slabs over the way in
        for x, z0, z1 in [(float(S(k * f)), ZS, ZD) for k in (-1, 1) for f in (6.38, 8.75)] + [(float(S(k * 11.3 + e)), ZJ + .02, ZC) for k in (-1, 0, 1) for e in (-.31, .31)]: seam(t, x, z0, x, z1)
        for k in (-1, 1): seam(t, *(lambda u, v: (u[0], u[1], v[0], v[1]))(*sorted([(float(S(k * 8.6)), ZD), (float(S(k * 6.38)), -2.12)])))
        for c, h, x0, x1 in (("M", .135, 2.65, 2.84), ("ODERN", .105, 2.90, 3.78), ("L", .135, 3.92, 4.08), ("ANGUAGES", .105, 4.14, 5.36)): t.letters(c, h, DK, x=(x0 + x1) / 2, z=-1.395, y=-.004, width=x1 - x0, tracking=.35 if len(c) > 1 else 0)
    for f, rot in ((F0, 90 - F0), (-F0, F0 - 90)):                                                  # both ends
        with b.at(*on(f), 0, rot=rot) as p: x0, x1 = (-TH, 0) if f > 0 else (0, TH); sheet(p, x0, x1, ZS, ZT, 0, GY, ALL, tint=g); p.box(x0 - (f < 0) * .028, x1 + (f > 0) * .028, -.028, 0, ZD, ZD + .07, GY, skip="B", lod=FINE, tint=30)
    lamp = round_lamp()
    for i, (f, hw, d) in enumerate(((14.64, .323, TH), (7.56, .31, .50), (-7.56, .31, .50), (-14.64, .323, TH))):
        with b.at(*on(f), 0, rot=180 - f) as p:
            p.box(-hw, hw, 0, d, -4.49, ZS, GY, skip="TD", tint=g, lod=MID); p.box(-hw, hw, 0, d, CT, ZS, GY, skip="TDB", tint=g, lod=FAR); p.box(-hw - .0015, hw + .0015, -.0015, d + .0015, -3.585, -3.576, JT, skip="TD", lod=FINE, bevel=0)
            with p.at(uv=(1.37 * i, .61 * i)) as q: q.box(-hw - .05, hw + .05, -.05, d + .05, CT - .35, -4.49, MV, skip="D", lod=MID, tint=pl)
            p.collide_box(-hw - .05, hw + .05, -.05, d + .05, CT - .1, ZS); p.shadow_box(-hw, hw, 0, d, CT, ZS)
            with p.at(0, 0, -2.625) as q: q.put(lamp)
    # ---- flat roof behind the screen, on a beam and a post at either side
    yi = lambda x: PC[1] + float(np.sqrt((PR - TH) ** 2 - (x - AX) ** 2)); X = np.linspace(xb, xa, 5); R = [(xa, Y1), (xb, Y1)] + [(x, yi(x)) for x in X]; zr, zu, zc = -1.28, -1.08, -1.95; yy = yi(xb); D = xb - ib      # the aerial and June 2024: a dark sheet between two broad white beams
    IN = [(ia, Y1), (ib, Y1)] + [(x, yi(x)) for x in np.linspace(ib, ia, 4)]; b.poly([(x, y, zr) for x, y in IN], "roof_epdm", lod=MID, tint=70); b.poly([(x, y, zu) for x, y in IN], "roof_epdm", lod=FAR, tint=70); b.quad((ib, Y1 + .02, zr), (ia, Y1 + .02, zr), (ia, Y1 + .02, zr + .2), (ib, Y1 + .02, zr + .2), "roof_epdm", lod=FINE, tint=60); b.poly([(x, y, zc) for x, y in [(ia, Y1), (ib, Y1)] + [(x, yi(x)) for x in np.linspace(ib, ia, 4)]][::-1], "plaster_ceiling", lod=MID)
    for (o, i), k in (((xb, ib), 1), ((xa, ia), -1)):
        side = lambda x, z0, z1, out, lod, y0=Y1, y1=yy, t_=g, m=GY: b.quad(*[(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)][:: 1 if out > 0 else -1], m, lod=lod, tint=t_)
        side(o, ZS, zu, k, ALL); side(i, ZS, zc, -k, MID, y1=yi(i)); side(o - k * D, zr, zu, -k, MID); q = [(o, Y1, ZS), (o, yy, ZS), (i, yi(i), ZS), (i, Y1, ZS)]; b.quad(*(q if k < 0 else q[::-1]), GY, tint=g); q = [(o, Y1, zu), (o, yy, zu), (o - k * D, yi(o - k * D), zu), (o - k * D, Y1, zu)]; b.quad(*(q if k > 0 else q[::-1]), GY, tint=60)
        x0, x1 = sorted((o, i)); b.box(x0, x1, Y1, Y1 + .08, LAND - .8, ZS, GY, skip="FTD", tint=g, lod=MID)                        # respond on the wall, post, both on plinths
        b.box(x0, x1, 7.87, 8.20, LAND - .3, ZS, GY, skip="TD", tint=g, lod=MID); b.box(x0, x1, 7.87, 8.20, CT, ZS, GY, skip="TDF", tint=g, lod=FAR); b.box(x0 - .05, x1 + .05, 7.82, 8.25, LAND - 1.05, LAND + .865, MV, skip="D", lod=MID, tint=pl); b.box(x0 - .0015, x1 + .0015, 7.8685, 8.2015, -3.585, -3.576, JT, skip="TD", lod=FINE, bevel=0); b.collide_box(x0 - .05, x1 + .05, 7.82, 8.25, CT, ZS); b.shadow_box(x0, x1, 7.87, 8.20, LAND, ZS)
        c0, c1 = sorted((i, i + k * .30)); b.box(c0, c1, Y1 + .08, 7.82, LAND - .8, -4.60, CK, skip="DFB", collide=True, lod=MID, tint=150); b.put(arched(1.17), (c0 + c1) / 2, 7.215, -4.60, rot=90)
        O = [(8.20, -3.90), (8.41, -3.90), (9.26, -4.40), (9.82, -4.40)]; b.slab([(9.82, CT - .55), (9.82, -4.40), (9.26, -4.40), (8.41, -3.90), (8.20, -3.90), (8.20, CT - .55)], c0, c1, GY, lod=MID, tint=g); b.box(c0, c1, 8.20, 9.6, CT, -4.0, GY, skip="FD", lod=FAR, tint=g); b.slab([(y, z) for y, z in O[:3]] + [(9.85, -4.40), (9.85, -4.33), (9.25, -4.33), (8.39, -3.83), (8.20, -3.83)], c0 - .02, c1 + .02, MV, lod=MID)
        for (y0, z0), (y1, z1) in (((8.2, -3.83), (8.40, -3.83)), ((8.40, -3.83), (9.25, -4.33)), ((9.25, -4.33), (9.84, -4.33))): b.collide(*prism_mesh(np.array([(c0, y0), (c1, y0), (c1, y1), (c0, y1)]), CT - .1, np.array([z0, z0, z1, z1])))
        # handrail inside: two uprights on the landing, rail down along the steps
        h = i - k * .17; T = [(h, 7.97, -3.97), (h, 8.40, -3.97), (h, 9.42, -4.54)]; b.bar(T, .045, .035, BK, lod=MID)
        for y, z0, z1 in ((7.97, LAND, -3.985), (8.37, LAND, -3.985), (9.40, CT, -4.55)): b.box(h - .0225, h + .0225, y - .0225, y + .0225, z0, z1, BK, skip="TD", lod=FINE)
        for z in (-4.22, -4.50): b.box(h - .012, h + .012, 7.99, 8.35, z - .012, z + .012, BK, skip="FB", lod=FINE)
        for A_, B_ in zip(T, T[1:]): c = [(h, A_[1], A_[2] - .85), (h, B_[1], B_[2] - .85), (h, B_[1], B_[2]), (h, A_[1], A_[2])]; b.collide_quad(*c); b.collide_quad(*c[::-1])
    q = [(ia, Y1, LAND), (ib, Y1, LAND), (ib, 8.45, LAND), (ia, 8.45, LAND)]; b.quad(*q, CK, tint=140); b.collide_quad(*q); pave(b, [(ia, Y1), (ib, Y1), (ib, 9.1), (ia, 9.1)])
    with b.at(AX, 8.45, LAND, rot=180) as p: flight(p, ib - ia, 3, (LAND - CT) / 3, .28)
    with b.at(7.19, Y1, 0, rot=180) as p: p.box(-.10, .10, -.05, 0, -2.92, -2.72, WP, skip="B", lod=FINE); sheet(p, -.085, .085, -2.905, -2.735, -.058, "lamp_glow", FINE)                                                        # small square lamp beside the door, lit on the photograph
    with b.at(AX, 9.4, zc) as p: p.box(-.30, .30, -.30, .30, -.05, 0, "lamp_glow", skip="T", lod=FINE); p.mark("light", 0, 0, -.15, d=(0, 0, -1), light="spot")
    b.shadow(*prism_mesh(np.array([(xa, Y1), (xb, Y1), (xb, yy), (AX, yi(AX)), (xa, yy)]), ZS, zu)); a = np.linspace(F0, -F0, 5); b.shadow(*prism_mesh(np.array([on(f) for f in a[::-1]] + [on(f, PR - TH) for f in a]), ZS, ZT)); b.collide([(x, y, zr) for x, y in R], earcut2([np.array(R)]))


def build():
    b = Languages("modern-languages", "Modern Languages Building", osm=["way/41109064"], origin=(-41, 104), angle=35.9, floors=(*FL, 4.55))
    w = shell(b)
    with b.own(): corners(b); eave(b, w); roof(b, w); entrance(b, w); areaway(b); portico(b, w)
    for t in ("windows of the basement: only one pane of them is to be seen behind the railing of the front; their size and place follow the windows above", "both ends: windows after the five axes of the north-east end (seen through trees), exits from the basement placed where the sunk walks reach its floor",
              "sunk walk at the north-east end: its railing is on two photographs, floor and heads of the walls from the lidar around it", "south-west end: no photograph; mirrored from the north-east end, sunk walk, wing wall and walls above the drive from the lidar",
              "plaza side north-east of the stair window and behind the trees: axes of the windows guessed, the stair window and those south-west of the portico are measured on the night photograph", "portico: screen, piers and roof measured on one night photograph and in the lidar; ceiling with its lamp, inner sides, the half away from the camera and the exact place of the door are guessed",
              "railings above the drive and on the bank: same design as in front, places guessed", "sills and frames of the dormers towards the plaza and at the south-west end: after those of the front"): b.note(t)
    b.foot_ok(11, "the steps of the portico end on the paving of Tull Plaza (-5.34), which the model energy-plant draws", x=DX, y=Y1, r=3)
    return b


if __name__ == "__main__": build().save(budget=(54000, 4500, 750), check="--check" in sys.argv)
