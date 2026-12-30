"""Goodrich C. White Hall (1977, Morris Hall and Peter Norris), lecture halls in smooth formed concrete at the west corner of the Quad. Emory no. 1380, OSM way/41109069.

Frame: x runs to the right (north-west) along the plaza front, y into the building (south-west, toward Dowman Drive), z = world height. Roofs, open slots, terraces and beds from
the 2018 lidar; both fronts and the arcade from seven photographs of 2008 to 2019 solved together (poses/white-hall.json): 1 to 5 cm. The two fronts mirror each other."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import numpy as np
from scipy.interpolate import CloughTocher2DInterpolator, LinearNDInterpolator
from scipy.spatial import Delaunay
from shapely.geometry import MultiPoint, Point, Polygon, box
from shapely.ops import nearest_points, unary_union
from kit import *
from kit.mesh import MAT, earcut2, prism_mesh, unit
from quad_carlos_hall import face, lip

CF, BH, BZ, BK, SO, GL, DK, EDGE = "concrete_formed", "paver_herring", "bronze_dark", "paint_black", "stucco_taupe", "glass_dark", "sign_dark", "paint_charcoal"
LET = "bronze_dark"                                                                               # raised letters
GR, GT = ("step_granite", 128) if "step_granite" in MAT else ("step_stone", 100)
PIERS = ((14.13, 14.43), (21.75, 22.05), (29.355, 29.664), (36.885, 37.198), (44.43, 44.76))      # structural lines, 7.6 m apart
ZT, ZH, ZS = 4.065, 2.49, 2.484                                                                   # top and underside of the long beams, soffit of the plaza entrance
UP = [(14.27, 1.85), (22.05, 1.85), (22.05, 4.10), (37.0, 4.10), (37.0, 1.85), (44.7, 1.85), (44.7, 7.95), (54.82, 7.95), (54.82, 38.8), (44.65, 38.8), (44.65, 45.1), (36.95, 45.1), (36.95, 38.8), (25.55, 38.8),
      (10.15, 38.8), (10.15, 19.55), (14.27, 19.55)]                                              # outline of the upper storey; at x 25.55 lies an expansion joint
SW = 42.6                                                                                         # front of the low wing toward Dowman Drive, the mirror image of 4.1
CAP = Profile(0, 0).to(.022, 0).to(.022, .075).to(-.13, .075).to(-.13, -.03)                      # thin metal edge of the flat roofs
LOW, LT = "roof_membrane_grey", 176                                                               # smooth pale roofs of the ground storey and of the arcade (photographs of 2024 and 2025)
DRAINS = ((15.7, 23.6, .90, .85, 7.76), (28.7, 23.7, .67, .65, 7.81), (20.9, 12.0, .80, .80, 7.84), (30.3, 11.95, .67, .67, 7.84), (45.3, 29.5, .67, .72, 7.84), (45.55, 17.65, .67, .60, 7.86), (41.1, 6.75, .70, .72, 7.97))
SAG = [(18.4, 19.1, 8.0), (25.9, 19.1, 8.0), (31.9, 22.1, 7.97), (22.9, 23.6, 7.88), (28.9, 32.6, 7.93), (30.4, 17.6, 7.98), (30.4, 29.6, 7.89)] + [(x + i * w, y + k * d, z) for x, y, w, d, z in DRAINS for i in (-1, 1) for k in (-1, 1)]  # the upper roof sinks toward its drains (lidar 2018); level round each one
RAMP = np.array([(29.7, -.60), (28, -.70), (25.6, -.88), (23, -1.0), (20, -1.15), (15, -1.35), (11, -1.60), (8.5, -1.73), (7, -1.86), (5.72, -2.08)])[::-1]
ramp_z = lambda x: np.interp(x, RAMP[:, 0], RAMP[:, 1])

# planted slopes between the walls: measured points (x, y, z) and outline; the terrain draws them (.cache/work/quad/white-hall_terrain.json), hedges come from the vegetation
BEDS = {
    "plaza-left": ([(29.4, -.35, -.70), (26, -.35, -.70), (22.05, -.35, -.70), (29.4, -3.2, -.74), (26, -3.2, -.74), (22.3, -3.0, -.78), (29.4, -5.2, -1.70), (26, -5.2, -1.72), (22.3, -5.2, -1.78),
        (29.4, -12.5, -1.80), (28.5, -13.2, -1.80), (24.5, -11.0, -1.82), (21.5, -9.4, -1.88), (18.9, -7.95, -2.05), (18.2, -7.85, -2.46), (21.0, -.3, -1.3), (21.0, -3, -1.45), (20.6, -5.5, -1.88),
        (19.6, -.3, -1.95), (19.4, -4, -2.08), (17.5, -5.6, -2.14), (16.5, -3, -2.10), (16.5, 0, -2.06), (16.6, -6.3, -2.40), (15, -4.2, -2.30), (13.8, -2, -2.24), (12.8, 0, -2.20), (12.4, 1.84, -2.18),
        (14.4, 1.84, -1.85), (18, 1.84, -1.6), (22.05, 1.84, -1.25), (22.05, .3, -.9), (14.6, .4, -1.95), (18, .4, -1.8)],
        [(29.45, -.3), (29.45, -12.6), (28.5, -13.3), (18, -7.7), (12.3, 1.9), (22.07, 1.9), (22.07, -.3)]),
    "plaza-right": ([(37.1, 1.84, -.86), (37.1, -3.2, -.93), (37.1, -5.0, -1.5), (37.5, -6, -1.75), (38.2, -7.6, -2.25), (42, -7.7, -2.25), (45.3, -7.8, -2.35), (41, 1.84, -1.3), (44.52, 1.84, -2.45),
        (44.52, .1, -2.75), (44.66, .1, -3.62), (44.66, 1.84, -3.8), (44.72, 4.1, -3.9), (44.5, -.8, -3.0), (45.4, -.8, -3.5), (41, -2, -1.5), (45, -2, -3.0), (41, -4.5, -1.9), (45, -4.5, -2.95),
        (46.5, -6.95, -2.6), (47.6, -5.95, -3.1), (49.8, -4.1, -3.85), (51.0, -3.0, -3.95), (53.05, -1.3, -4.0), (53.05, 4.1, -4.1), (47, 3, -4.0), (47, 0, -3.75), (49.8, 0, -4.0), (49.8, 4.1, -4.1)],
        [(37, 1.9), (37, -5), (38.1, -7.7), (45.3, -7.95), (46.4, -7.1), (51.1, -3.1), (53.1, -1.4), (53.1, 4.2), (44.7, 4.2), (44.7, 1.9)]),
    "street-left": ([(37.3, 45.1, -1.12), (40.2, 45.1, -1.40), (43.9, 45.1, -2.40), (44.7, 45.1, -3.0), (46.5, 45.1, -3.4), (37.3, 50, -1.10), (40, 50, -1.5), (37.3, 53, -1.3), (39.3, 55.25, -1.75),
        (41, 56.2, -1.9), (43.5, 56.85, -2.1), (46, 56.75, -2.5), (48.2, 55.8, -2.95), (42.3, 54, -2.15), (45, 50, -2.5), (48, 51.5, -2.35), (49.7, 54.4, -2.95), (50.5, 51.5, -3.0), (49.5, 48.5, -3.4),
        (51.8, 53.0, -4.1), (51.0, 48.0, -4.55), (48, 45.4, -4.35), (47.8, 42.7, -4.75), (45, 42.7, -3.8)],
        [(37.2, 45), (37.2, 53.2), (39.3, 55.4), (41, 56.3), (43.5, 57), (46, 56.9), (48.3, 55.9), (49.8, 54.5), (52, 53.1), (51.1, 47.9), (48, 42.6), (44.6, 42.6), (44.6, 45)]),
    "street-right": ([(x, 49.7, float(ramp_z(x)) - .10) for x in np.arange(6.6, 29.5, 1.0)] + [(29.3, 51.7, -.95), (29.3, 53.0, -1.05), (28.5, 53.9, -1.3), (27.3, 55.1, -1.68), (26.3, 55.9, -1.68),
        (24.5, 56.8, -1.70), (22.3, 57.3, -1.72), (20.2, 56.85, -1.78), (18.8, 55.75, -1.92), (17.9, 54.25, -2.12), (25.5, 52, -1.25), (22, 53, -1.45), (19.5, 53, -1.7), (17.2, 52.6, -2.36), (13, 52.0, -2.30),
        (9, 51.4, -2.22), (6.6, 50.8, -2.18), (12.5, 50.9, -1.95), (16, 51.2, -1.75), (8.5, 50.5, -2.02)],
        [(29.4, 49.6), (6.5, 49.6), (6.5, 50.9), (13, 52.1), (17.1, 52.7), (17.8, 54.3), (18.7, 55.9), (20.2, 57), (22.3, 57.5), (24.5, 57), (26.4, 56.1), (27.4, 55.3), (29.5, 53.1)]),
}


# ================================================================ helpers
def joints(f, x, y, z=1.57):
    """Lays an upright and a level joint of the form panels through a point of this wall."""
    f.uv0 = np.array([-(f.u0 + f.u_of(x, y)), -z])


def block(b, x0, x1, y0, y1, z0, z1, x=0.0, z=1.57, **kw):
    """Piece of concrete with a form joint at x and z."""
    with b.at(uv=(-x, -z)) as p: p.box(x0, x1, y0, y1, z0, z1, CF, **kw)


def level(b, ring, z, mat, tint=None, collide=True, lod=ALL):
    """Floor over a plan polygon, one height or one per point."""
    r = np.asarray(ring, float); P = np.c_[r, np.broadcast_to(z, len(r))]; T = earcut2([r]); b.tris(P, T, mat, crease=25, uv=r, tint=tint, lod=lod)
    if collide: b.collide(P, T)


def skirt(b, pts, z, mat=BH, out=.4, down=.5):
    """Free edge of a floor of the model: goes on under the ground outside, so that no gap shows where the ground lies a little lower. The outside is on the right hand of the way through the points."""
    z = np.broadcast_to(z, len(pts))
    for (x0, y0), (x1, y1), a, c in zip(pts, pts[1:], z, z[1:]):
        l = np.hypot(x1 - x0, y1 - y0); nx, ny = out * (y1 - y0) / l, out * (x0 - x1) / l; b.quad((x0, y0, a), (x0 + nx, y0 + ny, a - down), (x1 + nx, y1 + ny, c - down), (x1, y1, c), mat, lod=MID)


def lawn(b, pts, edge=None, mat="mulch_pine", tint=None, sink=.0):
    """Surface of a raised bed through measured points; edge: outline when it is not convex. Near by it is smooth and slightly heaped, far away only the points at its border count."""
    P = np.array(pts, float) - [0, 0, sink]; g = Polygon(edge) if edge is not None else MultiPoint(P[:, :2]).convex_hull
    def mesh(P):
        T = Delaunay(P[:, :2]).simplices; a, c, d = (P[T[:, k], :2] for k in range(3)); s = (c - a)[:, 0] * (d - a)[:, 1] - (c - a)[:, 1] * (d - a)[:, 0]; T[s < 0] = T[s < 0][:, ::-1]; T = T[np.abs(s) > 1e-3]
        return T[[g.contains(Point(*P[t, :2].mean(0))) for t in T]]
    T = mesh(P); b.collide(P, T); Q = P[[g.exterior.distance(Point(*p[:2])) < .5 for p in P]]; b.tris(Q, mesh(Q), mat, crease=60, uv=Q[:, :2], tint=tint, lod=FAR)
    if g.area < 25: b.tris(P, T, mat, crease=60, uv=P[:, :2], tint=tint, lod=MID); return
    b.tris(P, T, mat, crease=80, uv=P[:, :2], tint=tint, lod=(1,)); x0, y0, x1, y1 = g.bounds; x, y = np.meshgrid(np.arange(x0, x1, .8), np.arange(y0, y1, .8)); x = x + .4 * (np.arange(len(x)) % 2)[:, None]; q = np.c_[x.ravel(), y.ravel()]; q = q[[g.contains(Point(*p)) and g.exterior.distance(Point(*p)) > .35 for p in q]]
    rim = [g.exterior.interpolate(s).coords[0] for s in np.arange(0, g.length, .8)] + list(g.exterior.coords)[:-1]; q = np.r_[q, rim]; inner = MultiPoint(P[:, :2]).convex_hull.buffer(-.01); at = np.array([p if inner.contains(Point(*p)) else nearest_points(inner, Point(*p))[0].coords[0] for p in q])  # beyond the measured points the height of the nearest place
    line, soft = LinearNDInterpolator(P[:, :2], P[:, 2])(at), CloughTocher2DInterpolator(P[:, :2], P[:, 2])(at); h = np.clip(soft, line - .12, line + .12)
    away = np.clip([g.exterior.distance(Point(*p)) for p in q], 0, 1); h += away * (.035 * np.sin(q[:, 0] * 1.9 + 1.3 * np.sin(q[:, 1] * .8)) * np.sin(q[:, 1] * 2.3 + q[:, 0] * .4) + .02 * np.sin(q[:, 0] * 4.1) * np.sin(q[:, 1] * 3.7)); q = np.c_[q, h]; b.tris(q, mesh(q), mat, crease=80, uv=q[:, :2], tint=tint, lod=FINE)


def spans(edges, m=.08, e=.06):
    """Clear widths between the centre lines of the mullions; the first and last value are the outer edges of the frame."""
    q = sorted(edges); return [(a + (e if i == 0 else m / 2), c - (e if i == len(q) - 2 else m / 2)) for i, (a, c) in enumerate(zip(q, q[1:]))]


class Store(Window):
    """Shop front in dark bronze: glass as (x0, x1, z0, z1), door leaves as (x0, x1, z0, z1, hinge side), pairs of leaves share one entry for the game."""
    def __init__(self, w, h, lights, leaves=(), pairs=(), **kw): super().__init__(w, h, mat=BZ, frame=.06, **kw); self.G, self.leaves, self.pairs = lights, leaves, pairs
    def inset2(self): a = self.w * self.h - sum((c - a) * (e - d) for a, c, d, e in self.G); return min(a * .5 / (2 * (self.w + self.h)), .16 * min(self.w, self.h))
    def fill(self, p, mat):
        d, a, h, m, g = self.depth, self.w / 2, self.h, self.mat, self.glass
        face(p, box(-a, 0, a, h).difference(unary_union([box(x0, z0, x1, z1) for x0, x1, z0, z1 in self.G])), d, m); p.quad((-a, d + .055, 0), (a, d + .055, 0), (a, d + .055, h), (-a, d + .055, h), m, lod=(1,))
        for k, (x0, x1, z0, z1) in enumerate(self.G): q = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; lip(p, q, d, d + .055, m); p.pane(q, d + .055, g, k=k * 2.3); p.quad((x0, d, z0), (x1, d, z0), (x1, d, z1), (x0, d, z1), g, lod=(1,))
        for x0, x1, z0, z1, k in self.leaves:
            for u0, u1, v0, v1 in ((x0 - .004, x0 + .004, z0, z1), (x1 - .004, x1 + .004, z0, z1), (x0, x1, z1 - .004, z1 + .004)): p.quad((u0, d - .0035, v0), (u1, d - .0035, v0), (u1, d - .0035, v1), (u0, d - .0035, v1), DK, lod=FINE)
            s, r = (x0, x1) if k < 0 else (x1, x0); t = np.sign(s - r)
            for z in (z0 + .22, (z0 + z1) / 2, z1 - .30): p.box(s - .012, s + .012, d - .016, d, z, z + .11, m, skip="B", lod=FINE)
            q = r + t * .055; p.pipe([(q, d, z0 + .93), (q, d - .05, z0 + .95), (q, d - .05, z0 + 1.21), (q, d, z0 + 1.23)], .011, "aluminium", n=(6,), caps=False, lod=FINE); p.disc(q, d, z0 + 1.32, .018, .008, "aluminium", 8)
            p.box(x0, x1, d - .03, d + .06, z0 - .02, z0 + .012, "aluminium", skip="BD", lod=FINE)
        for x0, x1, z0, z1 in self.pairs: p.mark("door", (x0 + x1) / 2, 0, z0, w=round(x1 - x0, 2), h=round(z1 - z0, 2), glass=True, button=False, reader=False)
        c = self.cell(2); p.quad((c[0], 0, c[2]), (c[1], 0, c[2]), (c[1], 0, c[3]), (c[0], 0, c[3]), g, lod=FAR)


def store(f, lo, hi, z0, z1, lights, leaves=(), pairs=(), depth=.12, use="lobby", floor=-.5, glass=GL):
    """Sets a shop front into wall f; everything in coordinates of the building."""
    ax = int(abs(f.dir[1]) > .5); s = float(np.sign(f.dir[ax])); m = (lo + hi) / 2; X = lambda a, c: tuple(sorted((s * (a - m), s * (c - m)))); q = [f.a[0], f.a[1]]; q[ax] = m
    op = Store(hi - lo, z1 - z0, [(*X(a, c), d - z0, e - z0) for a, c, d, e in lights], [(*X(a, c), d - z0, e - z0, s * k) for a, c, d, e, k in leaves], [(*X(a, c), d - z0, e - z0) for a, c, d, e in pairs], depth=depth, use=use, glass=glass); f.put(op, f.u_of(*q), z0, floor=floor)


def ribbon(f, lo, hi, z0, z1, div, depth=.2, use="classroom", floor=None, bars=(), m=.075):
    """Ribbon window between two plan positions with its mullions."""
    ax = int(abs(f.dir[1]) > .5); s = float(np.sign(f.dir[ax])); c = (lo + hi) / 2; q = [f.a[0], f.a[1]]; q[ax] = c
    f.put(Window(hi - lo, z1 - z0, Fixed(1, 1, stile=.018), div_x=[s * (x - c) for x in div], div_z=[z - z0 for z in bars], depth=depth, frame=.05, mullion=m, mat=BZ, use=use, glass=GL), f.u_of(*q), z0, floor=floor)


def flight(b, L, R, tops, foot, o, lead=.36):
    """Granite steps between the left and right ends of every riser as you come up: tops of the treads, height in front of them, a joint between two blocks (2.42 m long)."""
    L, R = np.asarray(L, float), np.asarray(R, float); d = unit(R[0] - L[0]); n = np.array([d[1], -d[0]]); K = len(tops); z = list(tops) + [foot]; at = lambda P, k: (lambda q: np.c_[q @ d, -(q @ n)])(np.asarray(P, float)[:, :2] - np.asarray(o) - d * 1.21 * (k % 2)); free = dict(tol=(0, 0, 0), min_out=(0, 0, 0))
    for k in range(K):
        lo = z[k + 1] if k < K - 1 else foot - .4; T = z[k]
        b.sweep([L[k], R[k]], Profile(0, lo).to(0, T - .04).to(.012, T - .012).to(.004, T).to(0, T), GR, caps=False, lod=FINE, u0=float((L[k] - o - d * 1.21 * (k % 2)) @ d), tint=GT, **free)
        P = [(*L[k], lo), (*R[k], lo), (*R[k], T), (*L[k], T)]; b.quad(*P, GR, uv=np.c_[at(P, k)[:, 0], [lo, lo, T, T]], tint=GT, lod=(1,))
        e = n * .004; b.quad((*(L[k] + e), z[k + 1]), (*(R[k] + e), z[k + 1]), (*(R[k] + e), z[k + 1] + .014), (*(L[k] + e), z[k + 1] + .014), DK, lod=FINE)
        A, B = (L[k - 1], R[k - 1]) if k else (L[0] - n * lead, R[0] - n * lead); P = [(*L[k], T), (*R[k], T), (*B, T), (*A, T)]; b.poly(P, GR, uv=at(P, k), tint=GT, lod=MID)
    s = n * float((L[-1] - L[0]) @ n) / max(K - 1, 1); P = np.array([(*(L[-1] + s), foot), (*(R[-1] + s), foot), (*R[0], tops[0]), (*L[0], tops[0])]); b.collide(P, [[0, 1, 2], [0, 2, 3]]); e = n * (lead + .04); b.collide(np.array([(*L[0], tops[0]), (*R[0], tops[0]), (*(R[0] - e), tops[0]), (*(L[0] - e), tops[0])]), [[0, 1, 2], [0, 2, 3]]); Q = np.array([(*L[-1], foot), (*R[-1], foot), (*R[0], tops[0]), (*L[0], tops[0])]); b.tris(Q, [[0, 1, 2], [0, 2, 3]], GR, lod=FAR, tint=GT - 34)


def plate_rail(b, pts, posts, depth=.27, t=.012):
    """Handrail of the architects: a broad black steel plate on edge, stiffened along its upper edge, on flat posts. pts: upper edge (x, y, z) along one straight line; posts: distance from its start, foot."""
    q = np.asarray(pts, float); d = q[-1, :2] - q[0, :2]; L = float(np.hypot(*d)); s = (q[:, :2] - q[0, :2]) @ (d / L); up = lambda u: float(np.interp(u, s, q[:, 2])); w = .025
    with b.at(q[0, 0], q[0, 1], 0, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as p:
        r = np.r_[np.c_[s, q[:, 2] - depth], np.c_[s, q[:, 2]][::-1]]
        for y, f in ((-w, 1), (w, -1)): p.poly(np.c_[r[:, 0], np.full(len(r), y), r[:, 1]][::f], BK, lod=MID)
        for (a, c), (e, g) in zip(r, np.roll(r, -1, 0)): p.quad((a, -w, c), (a, w, c), (e, w, g), (e, -w, g), BK, lod=MID)
        for u, foot in posts: p.box(u - .019, u + .019, -.024, .024, foot - .03, up(u) - depth + .01, BK, skip="TD", lod=MID)
        foot = [np.interp(u, *zip(*[(a, c) for a, c in posts])) for u in s]
        for i in range(len(s) - 1): P = [(s[i], 0, foot[i]), (s[i + 1], 0, foot[i + 1]), (s[i + 1], 0, q[i + 1, 2]), (s[i], 0, q[i, 2])]; p.collide_quad(*P); p.collide_quad(*P[::-1])


def downlight(b, x, y, z, r=.10, mark=False):
    """Round lamp let into a soffit."""
    t = np.linspace(0, 2 * np.pi, 15)[:-1][::-1]; c, s = np.cos(t), np.sin(t); b.poly(np.c_[x + c * (r + .03), y + s * (r + .03), np.full(14, z - .006)], BZ, lod=FINE); b.poly(np.c_[x + c * r, y + s * r, np.full(14, z - .010)], "lamp_glow", lod=FINE)
    if mark: b.mark("light", x, y, z - .05, d=(0, 0, -1), light="spot")


def wall(b, path, top, thick=.30, base=None):
    """Concrete parapet beside steps or round a bed; far away two faces a stretch."""
    q = np.c_[np.asarray(path, float), top]
    with b.lod(FINE): b.garden_wall(path, top, CF, thick=thick, base=base, coping=.02, over=.003)
    with b.lod((1,)): b.garden_wall(path, top, CF, thick=thick, base=base, coping=.08, over=.0, collide=False)                    # a thinner top is lost at this stage and one looks into the wall from the air
    d = unit(np.roll(q[:, :2], -1, 0) - q[:, :2]); d[-1] = d[-2]; v = np.vstack([d[:1], d[:-1]]); m = np.c_[d[:, 1] + v[:, 1], -d[:, 0] - v[:, 0]]; m = m * (2 / np.maximum((m * m).sum(1), .4))[:, None] * (thick / 2 + .0015)
    for s in (1, -1):  # where the top slopes a hair's breadth stays open under the coping: a strip behind its edge
        P = [((*(p[:2] + s * k), p[2] - .06), (*(p[:2] + s * k), p[2] - .006)) for p, k in zip(q, m)][::s]
        for (a, c), (e, g) in zip(P, P[1:]): b.quad(a, e, g, c, CF, lod=FINE)
    def thin(q):
        d = unit(q[-1] - q[0]); e = np.linalg.norm(np.cross(q - q[0], d), axis=1); k = int(e.argmax()); return q[[0, -1]] if e[k] < .8 else np.r_[thin(q[:k + 1])[:-1], thin(q[k:])]
    q = thin(q)
    for a, c in zip(q, q[1:]):
        d = unit(c[:2] - a[:2]) * thick / 2; n = np.array([d[1], -d[0]]); A, B, C, D = ((*(p[:2] + s * n), p[2]) for p, s in ((a, 1), (c, 1), (c, -1), (a, -1))); f = lambda p: (p[0], p[1], base); b.quad(f(A), f(B), B, A, CF, lod=FAR); b.quad(f(C), f(D), D, C, CF, lod=FAR)


# ================================================================ the two storeys
def upper(b):
    w = b.walls(UP, z1=8.03, z0=[-3.9, -5.6, -5.6, -5.6, -6.9, -7.6, 3.9, 3.9, 3.9, -6.0, -5.6, 3.9, 3.9, 3.9, 3.9, 3.9, -3.9], mat=CF, name="upper")
    for f in w: joints(f, *f.a)
    for i in (0, 2, 4): joints(w[i], 30.77, w[i].a[1])
    joints(w[12], 27.2, 38.8); joints(w[13], 22.2, 38.8)
    with w[12].on(w[12].L) as p: p.expansion_joint(4.0, 8.0)

    # -------- plaza side: strip windows and, below the canopy, the entrance and the bay to its left
    f = w[2]; ribbon(f, 22.30, 29.34, 5.05, 6.42, (23.75, 25.12, 26.51, 27.91), floor=4.2); ribbon(f, 29.72, 36.89, 5.05, 6.42, (31.16, 32.58, 34.02, 35.47), floor=4.2)
    for g in (w[1], w[3]): ribbon(g, 2.20, 3.93, 5.05, 6.42, (), floor=4.2)
    low, high = (-.41, .17), (.40, 2.43); store(f, 22.23, 29.39, -.47, 2.50, [(*s, *r) for s in spans((22.23, 24.05, 25.77, 27.58, 29.39)) for r in (low, high)])
    side = [s for k, s in enumerate(spans((29.716, 31.54, 32.20, 34.43, 35.07, 36.915))) if k != 2]
    store(f, 29.716, 36.915, -.47, 2.50, [(*s, *r) for s in side for r in (low, high)] + [(32.36, 33.14, -.29, 1.47), (33.46, 34.24, -.29, 1.47), (32.26, 34.37, 1.69, 2.43)],
          [(32.235, 33.30, -.47, 1.55, -1), (33.30, 34.395, -.47, 1.55, 1)], [(32.235, 34.395, -.47, 1.55)], depth=.115)
    store(w[3], 2.20, 3.30, -.58, 1.65, [(2.34, 3.16, -.36, 1.47)], [(2.26, 3.24, -.58, 1.59, -1)], [(2.26, 3.24, -.58, 1.59)], depth=.08)
    with f.on(33.315 - 22.05, 0) as p: p.letters("WHITE HALL", .20, "paint_white", z=1.92, y=.115 + .049, width=1.55)

    # -------- roof
    b.sweep(UP, CAP, EDGE, z=8.02, closed=True, tol=(0, 0, .1), min_out=(0, 0, 0), lod=MID); cap_sheet(b)


def cap_sheet(b, lap=.914):
    """Old mineral cap sheet in strips along x that overlap every 0.914 m (measured on the photograph of 2025), with a paler strip along all edges and over the expansion joint."""
    U = Polygon(UP); I = U.buffer(-.52, join_style="mitre"); parts = [I.intersection(box(0, 0, 36.40, 60)), I.intersection(box(37.0, 0, 70, 60))]; ccw = lambda r: np.array(r.coords)[:-1][::1 if r.is_ccw else -1]; uv = lambda p: np.c_[p[:, 1] / lap, p[:, 0]]
    for q in parts:
        r = ccw(q.exterior); m = [np.linspace(a, c, max(1, int(round(np.hypot(*(c - a)) / 5.5))) + 1)[:-1] for a, c in zip(r, np.roll(r, -1, 0))]; P = np.r_[[(*p, 8.0) for e in m for p in e], [p for p in SAG if q.contains(Point(*p[:2]))]]
        T = Delaunay(P[:, :2]).simplices; a, c, d = (P[T[:, k], :2] for k in range(3)); A = (c - a)[:, 0] * (d - a)[:, 1] - (c - a)[:, 1] * (d - a)[:, 0]; T[A < 0] = T[A < 0][:, ::-1]; T = T[np.abs(A) > 1e-3]; T = T[[q.contains(Point(*P[t, :2].mean(0))) for t in T]]
        b.tris(P, T, "roof_capsheet", crease=30, uv=uv(P), tint=24, lod=MID); b.poly(np.c_[r, np.full(len(r), 8.0)], "roof_capsheet", uv=uv(r), tint=24, lod=FAR)
    rim = U.difference(unary_union(parts)); b.poly([(*p, 8.0) for p in ccw(rim.exterior)], "roof_capsheet", holes=[[(*p, 8.0) for p in ccw(h)[::-1]] for h in rim.interiors], tint=100, seed=3)
    b.box(36.46, 36.94, 4.3, 44.9, 8.0, 8.09, "roof_capsheet", skip="D", tint=112, lod=MID, bevel=0)                         # low cover of the expansion joint


def lower(b):
    # -------- east corner: tall glass under a deep beam, closed off by a slanting screen wall
    f = b.walls([(5.51, 4.225), (14.27, 4.225)], z1=4.0, z0=-2.9, mat=CF, closed=False, name="corner")[0]; joints(f, 13.0, 4.2); rows = ((-1.98, -1.36), (-1.14, .93), (1.01, 2.43)); sp = spans((5.51, 7.31, 8.94, 10.53, 11.70), .09)
    store(f, 5.51, 11.70, -2.04, 2.49, [(*s, *r) for s in sp[:3] for r in rows] + [(10.73, 11.52, -1.80, .0), (*sp[3], .17, .93), (*sp[3], *rows[2])], [(10.60, 11.65, -2.04, .10, 1)], [(10.60, 11.65, -2.04, .10)], depth=.0, floor=-2.04)
    block(b, 3.66, 14.27, 2.45, 2.75, 2.5, 4.04, 13.0, skip="RL"); block(b, 12.80, 13.14, 2.45, 4.225, -2.9, 2.5, 12.0, skip="BTD", collide=True); b.sweep([(3.60, 2.45), (14.27, 2.45)], CAP, EDGE, z=4.03, caps=False, tol=(0, 0, .1), min_out=(0, 0, 0), lod=MID)
    b.quad((3.97, 2.75, 2.497), (5.51, 4.225, 2.497), (14.27, 4.225, 2.497), (14.27, 2.75, 2.497), SO); [downlight(b, x, 3.45, 2.497, mark=x == 9.2) for x in (6.4, 9.2, 11.9)]
    d = np.array([.7206, .6933]); a = np.array([1.17, .05]); w = b.walls([a, a + d * 7.75, (6.6, 5.80), a + np.array([-d[1], d[0]]) * .38], z1=4.05, z0=-2.8, mat=CF, name="screen"); [joints(g, *g.a) for g in w]; b.poly([(*q, 4.05) for q in w.pts], CF)

    q = [(5.45, 4.30), (2.80, 1.75), (12.96, 1.75), (12.96, 4.30)]; level(b, q, [-2.045, -2.085, -2.085, -2.045], BH); skirt(b, [(2.80, 1.75), (12.96, 1.75)], -2.085); b.pit(offset_ring(q, -.06), -2.5)

    # -------- wall behind the arcade and street front
    s = b.walls([(36.95, 45.02), (6.6, 45.02), (6.6, 5.3)], z1=4.0, z0=[-4.3, -2.9], mat=CF, closed=False, name="street"); f, g = s; joints(f, 13.4, 45.02); joints(g, 6.6, 42.45); low, high = (-.41, .15), (.42, 2.43)
    ends = spans((29.66, 31.58, 35.0, 36.90)); leaf = ((31.58, 32.48, -1), (32.48, 33.29, -1), (33.29, 34.10, 1), (34.10, 35.0, 1)); store(f, 29.66, 36.90, -.50, 2.51, [(*q, *r) for q in (ends[0], ends[2]) for r in ((-.44, .18), high)] + [(a + .10, c - .10, *r) for a, c, _ in leaf for r in ((-.30, .40), (.50, 1.53))] + [(a + .035, c - .035, 1.80, 2.44) for a, c in ((31.58, 32.48), (32.48, 34.10), (34.10, 35.0))],
          [(a, c, -.50, 1.62, k) for a, c, k in leaf], [(31.58, 35.0, -.50, 1.62)], depth=.10)
    for lo, hi, div in ((22.13, 29.34, (23.88, 25.70, 27.52)), (14.70, 21.70, (16.43, 18.18, 19.90))): store(f, lo, hi, -.47, 2.50, [(*q, *r) for q in spans((lo, *div, hi), .09) for r in (low, high)], use="classroom", depth=.10)
    with f.on(36.95 - 33.29, 0) as p:
        p.letters("WHITE HALL", .20, "paint_white", z=2.18, y=.149, width=1.40); p.box(-.70, .70, .150, .152, 2.10, 2.165, "paint_white", skip="BLRTD", lod=FINE); p.letters("SECOND FLOOR · WEST", .035, "paint_charcoal", z=2.115, y=.148, width=1.15); p.letters("301", .14, "paint_white", z=1.86, y=.149)
        p.box(-.85, .85, .03, .10, 1.63, 1.70, BZ, skip="B", lod=FINE)
    door = Door(1.83, 2.13, leaves=2, leaf=Leaf("p", (), handle="lever"), mat="paint_grey", frame=.05, depth=.12, use="stair"); g.put(door, g.u_of(6.6, 13.6), -2.05); b.box(5.69, 6.62, 12.5, 14.7, -2.6, -2.065, "step_concrete", skip="D", collide=True)
    b.note("White Hall, arcade side: the wall behind the arcade is not on any photograph; the map has an entrance at that place, so an emergency exit stands there.")
    b.note("White Hall, street front: the blank wall between the last glass bay (x 14.7) and the arcade is hidden behind trees on all photographs and taken from the plan.")

    # -------- flat roofs of the ground storey
    for r in ([(44.7, 4.1), (60, 4.1), (60, SW), (44.65, SW), (44.65, 38.8), (54.82, 38.8), (54.82, 7.95), (44.7, 7.95)], [(3.66, 2.45), (14.27, 2.45), (14.27, 19.55), (10.15, 19.55), (10.15, 38.8), (36.95, 38.8), (36.95, 45.02), (6.6, 45.02), (6.6, 5.3), (5.5, 4.2)],
              [(29.355, .32), (37.0, .32), (37.0, 4.1), (29.355, 4.1)], [(29.355, 45.02), (37.198, 45.02), (37.198, 46.38), (29.355, 46.38)]): b.flat_roof(r, 4.0, LOW, tint=LT)
    b.sweep([(29.355, 45.02), (6.6, 45.02), (6.6, 5.6)], CAP, EDGE, z=3.99, tol=(0, 0, .1), min_out=(0, 0, 0), lod=MID); b.shadow(*prism_mesh([(6.6, 5.3), (14.3, 4.2), (60, 4.1), (60, SW), (44.65, 45), (6.6, 45.02)], -2.0, 4.0))


def beams(b):
    """Long concrete beams on piers before both fronts. Between beam and wall lies an open slot; only the entrances are roofed."""
    for name, path, foot, zb, back, wall_y in (("beam-plaza", [(14.13, 0.0), (44.76, 0.0)], -5.9, ZH, .32, (1.85, 1.85, 1.79, 1.85, 1.85)), ("beam-street", [(44.76, 46.70), (14.13, 46.70)], -4.7, 2.53, 46.38, (45.02, 45.02, 45.02, 45.1, 45.1))):
        f = b.walls(path, z1=ZT, z0=foot, mat=CF, closed=False, thick=.32, inner=CF, name=name, lod=MID)[0]; g = b.walls(path, z1=ZT, z0=foot, mat=CF, closed=False, name=name + "-far", lod=FAR, shadow=False, collide=False)[0]; ne = path[0][0] < path[1][0]; y = path[0][1]; joints(f, 30.77 if ne else 30.20, y, 1.83 if ne else 1.89); X = list(PIERS)
        for (_, a), (c, _) in zip(X, X[1:]): [h.put(Void(c - a, zb - foot - .1, depth=.32, lod2=True), h.u_of((a + c) / 2, y), foot + .1) for h in (f, g)]
        ya, yb = sorted((y, back)); xa, xb = sorted((path[0][0], path[1][0])); xj = 30.77 if ne else 30.20
        with b.at(uv=(-xj, -1.83 if ne else -1.89)) as p:
            p.quad((xa, ya, ZT), (xb, ya, ZT), (xb, yb, ZT), (xa, yb, ZT), CF); p.quad((xb, ya, foot), (xb, yb, foot), (xb, yb, ZT), (xb, ya, ZT), CF); p.quad((xa, yb, foot), (xa, ya, foot), (xa, ya, ZT), (xa, yb, ZT), CF)
            if not ne: p.box(6.40, 14.13, ya, yb, zb, ZT, CF, skip="R", bevel=0)  # its end lies on the slanting wall of the arcade, there is no pier
            for (x0, x1), yw in zip(PIERS, wall_y):
                u, v = sorted((back, yw)); p.box(x0, x1, u, v, foot, ZT, CF, skip="FBD", bevel=0, lod=MID)
                if ne: p.quad((x1, v, foot), (x0, v, foot), (x0, v, ZT), (x1, v, ZT), CF, lod=MID)
                p.collide_box(x0, x1, u, v, foot, ZT)
    # plaza entrance: tie beam and soffit; street entrance: soffit
    block(b, 29.355, 29.664, 1.79, 4.10, ZH, ZT, skip="FBT", bevel=0); b.quad((29.664, .32, ZS), (29.664, 4.215, ZS), (37.0, 4.215, ZS), (37.0, .32, ZS), SO); b.quad((29.664, 45.02, 2.51), (29.664, 46.38, 2.51), (36.885, 46.38, 2.51), (36.885, 45.02, 2.51), SO)
    for x in (31.0, 33.3, 35.6): downlight(b, x, 2.1, ZS, mark=x == 33.3); downlight(b, x, 45.72, 2.51, mark=x == 33.3)
    b.sweep([(44.76, 46.70), (29.3, 46.70)], Profile(0, 0).to(.02, 0).to(.02, .10).to(-.14, .10).to(-.14, 0), "metal_khaki", z=4.015, lod=MID, tol=(0, 0, 0), min_out=(0, 0, 0))
    with b.at(33.24, 46.70, 2.95, rot=180) as p: p.letters("GOODRICH C. WHITE HALL", .25, LET, raised=.035, font="DejaVu Serif", weight="bold", width=5.52)
    b.shadow_box(14.13, 44.76, 0, .32, ZH, ZT); b.shadow_box(29.4, 37, .3, 4.1, 2.5, 4); b.shadow_box(6.4, 44.76, 46.38, 46.7, ZH, ZT)


# ================================================================ plaza side: terrace, stairs, beds
def plaza(b):
    b.pit([(29.56, -.3), (29.56, -12.25), (37.93, -7.36), (37.36, -6.04), (37.01, -5.3), (36.98, 4.2), (22.1, 4.2), (22.1, -.3)], -3.1)
    Y = [-.35, 0, 1.25, 2.0, 4.10, 4.24]; Z = [-.66, -.65, -.62, -.60, -.475, -.47]
    for x0, x1, ys, zs in ((22.05, 37.02, Y, Z), (29.40, 37.02, [-3.03, -.35], [-.733, -.66])):
        for (ya, za), (yc, zc) in zip(zip(ys, zs), zip(ys[1:], zs[1:])): level(b, [(x0, ya), (x1, ya), (x1, yc), (x0, yc)], [za, za, zc, zc], BH)
    skirt(b, [(22.05, .02), (22.05, -.35), (29.34, -.35)], -.66, CF, out=.015, down=1.9)  # front of the terrace above the bed
    b.box(32.4, 34.5, 2.75, 4.10, -.60, -.452, "sign_dark", skip="BD", lod=FINE)
    flight(b, [(29.636, -3.39 - .292 * k) for k in range(6)], [(36.87, -3.39 - .292 * k) for k in range(6)], [-.735 - .178 * k for k in range(6)], -1.803, (32.07, -3.39))
    n = np.array([.5043, -.8635]); L = [(29.636, (.5043 * 29.636 - 24.098 - .295 * k) / .8635) for k in range(6)]; R = [(37.262 + .1276 * k, (.5043 * (37.262 + .1276 * k) - 24.098 - .295 * k) / .8635) for k in range(6)]
    level(b, [(29.636, L[0][1] + .36 / .8635), (R[0][0] - .36 * n[0], R[0][1] - .36 * n[1]), (36.87, -5.30), (36.87, -4.85), (29.636, -4.85)], [-1.811, -1.811, -1.805, -1.803, -1.803], BH); flight(b, L, R, [-1.812 - .173 * k for k in range(6)], -2.85, np.array(R[0]) - .59 * np.array([.8635, .5043]))
    wall(b, [(29.486, 0), (29.486, -3.1), (29.486, -4.92), (29.486, -12.586), (28.52, -13.32), (18.77, -7.97)], [-.56, -.56, -1.63, -1.64, -1.64, -1.66], base=-3.9)
    wall(b, [(37.01, 0), (37.01, -3.24), (37.01, -4.99), (37.01, -5.30), (37.366, -6.04), (38.056, -7.48), (38.20, -7.79), (42.03, -7.91), (45.3, -8.0), (46.45, -7.2), (51.1, -3.25), (53.2, -1.5), (53.2, 4.12)], [.12, .12, -.93, -.94, -.95, -2.106, -2.10, -2.10, -2.10, -2.10, -3.70, -3.72, -3.72], thick=.28, base=-7.4)
    plate_rail(b, [(29.9, -3.0, .18), (29.9, -3.35, .18), (29.9, -5.05, -.87)], [(0, -.735), (1.05, -1.269), (1.92, -1.803)]); plate_rail(b, [(36.62, -2.9, .12), (36.62, -3.2, .12), (36.62, -5.04, -.945)], [(0, -.735), (1.25, -1.269), (2.08, -1.803)])
    plate_rail(b, [(29.85, -9.95, -.89), (29.85, -10.40, -.89), (29.85, -12.55, -1.94)], [(0, -1.812), (1.34, -2.331), (2.47, -2.85)]); plate_rail(b, [(36.70, -6.04, -.96), (36.95, -6.41, -.96), (37.87, -7.76, -2.05)], [(.19, -1.812), (1.07, -2.40), (1.93, -2.85)])
    # raised beds left and right of the stairs; hedges and trees come from the vegetation


def court(b):
    """Sunk court at the north corner with two flights of steps from the plaza, in front of the basement entrance."""
    d, n = np.array([.766, .643]), np.array([.643, -.766]); at = lambda s, t: tuple(d * s + n * t); lo, hi = 35.47, 39.17
    b.pit([at(31.02, 35.38), at(31.02, 39.27), (52.75, -6.98), (60.4, -6.92), (60.4, -3.66), (58.40, -3.46), (58.40, 4.12), (53.19, 4.12), (53.19, -1.48), at(37.3, 35.38)], -6.6)  # the edge of the ground lies inside the walls
    for s0, K, z0, rise, foot in ((31.05, 9, -3.06, .1735, -4.62), (35.15, 8, -4.66, .180, -6.10)): S = [s0 + .28 * k for k in range(K)]; flight(b, [at(s, hi) for s in S], [at(s, lo) for s in S], [z0 - rise * k for k in range(K)], foot, at(s0, (lo + hi) / 2), lead=.34 if s0 > 32 else .03)
    for k in range(1, 8): p, q = at(35.15 + .28 * k, hi), at(34.87 + .28 * k, hi); b.quad((*p, -6.5), (*p, -4.66 - .18 * k), (*q, -4.66 - .18 * k), (*q, -6.5), GR, tint=GT, lod=MID)  # side of the lower steps where the wall turns away from them
    level(b, [at(33.29, lo), at(33.29, hi), at(34.81, hi), at(34.81, lo)], [-4.62, -4.62, -4.658, -4.658], BH)
    level(b, [at(37.11, lo), at(37.11, hi), (52.80, -6.86), (60.5, -6.80), (60.5, -3.70), (58.55, -3.50), (58.55, 4.7), (53.08, 4.7), (53.08, -1.42)], [-6.10, -6.10, -6.12, -6.21, -6.25, -6.16, -6.06, -6.05, -6.08], BH)
    # The way goes on over four risers, a landing and fourteen more down to the street (OSM way 547800233): the ground draws them. These four lie a few centimetres below its own, so that nobody stands before a ledge without them.
    X = (60.46, 60.80, 61.10, 61.40); flight(b, [(x, -6.80) for x in X], [(x, -3.74) for x in X], [-6.29 - .163 * k for k in range(4)], -6.95, (60.46, -5), lead=.03)
    wall(b, [(48.30, -10.75), (52.75, -7.0), (60.4, -6.94)], [-2.03, -3.95, -4.95], base=-7.0); wall(b, [(58.40, 4.10), (58.40, -3.45), (60.4, -3.65)], [-5.05, -5.05, -5.12], base=-8.6)
    b.foot_ok(7, "corner of the sunk court: beyond its wall the ground lies 1.5 m lower than the floor of the court", x=58.2, y=4.1, r=1.0)
    b.note("White Hall, north corner: the sunk court with its steps follows the lidar; its materials and the lower parts of the building behind it are not on any photograph.")


# ================================================================ street side: terrace, stairs, ramp, beds
def street(b):
    for (ya, za), (yc, zc) in zip([(44.9, -.50), (46, -.54), (48, -.585), (49.6, -.64)], [(46, -.54), (48, -.585), (49.6, -.64), (50.06, -.678)]): level(b, [(29.55, ya), (37.02, ya), (37.02, yc), (29.55, yc)], [za, za, zc, zc], BH)
    Y = (50.42, 50.70, 51.01, 51.32, 51.61); flight(b, [(37.0, y) for y in Y], [(29.70, y) for y in Y], [-.68, -.86, -1.05, -1.22, -1.40], -1.585, (33.2, 50))
    Y = (53.85, 54.15, 54.45, 54.75, 55.05); L = (37.66, 37.95, 38.26, 38.55, 38.85); R = (28.97, 28.68, 28.38, 28.09, 27.80); flight(b, list(zip(L, Y)), list(zip(R, Y)), [-1.60, -1.78, -1.96, -2.14, -2.32], -2.50, (34.0, 53.85))
    level(b, [(37.02, 51.61), (37.02, 53.2), (37.31, 53.49), (29.33, 53.49), (29.68, 53.15), (29.68, 51.61)], [-1.585, -1.595, -1.598, -1.598, -1.595, -1.585], BH)
    wall(b, [(37.15, 46.70), (37.15, 49.95), (37.15, 51.70), (37.15, 53.2), (37.45, 53.50), (39.05, 55.12), (39.35, 55.42), (41.0, 56.35), (43.5, 57.0), (46.0, 56.9), (48.3, 55.9)], [.34, .34, -.63, -.62, -.62, -1.57, -1.57, -1.62, -1.85, -2.25, -2.75], base=-5.2)
    wall(b, [(29.55, 49.77), (29.55, 50.22), (29.55, 51.68), (29.55, 53.05), (29.25, 53.35), (27.68, 54.97), (27.42, 55.23), (26.4, 56.0), (24.5, 56.95), (22.3, 57.45), (20.2, 57.0), (18.7, 55.9), (17.8, 54.3)], [.34, .34, -.62, -.62, -.62, -1.57, -1.57, -1.55, -1.55, -1.55, -1.6, -1.75, -1.98], base=-3.6)
    plate_rail(b, [(36.92, 49.72, .22), (36.92, 50.05, .22), (36.92, 51.72, -.76)], [(0, -.64), (.96, -1.05), (1.79, -1.40)]); plate_rail(b, [(29.9, 49.82, .27), (29.9, 50.13, .27), (29.9, 51.72, -.76)], [(.03, -.64), (.92, -1.05), (1.69, -1.40)])
    plate_rail(b, [(36.85, 53.56, -.70), (37.27, 53.99, -.70), (38.68, 55.41, -1.55)], [(.03, -1.60), (1.19, -1.96), (2.50, -2.50)]); plate_rail(b, [(29.92, 53.60, -.68), (29.46, 53.98, -.68), (27.60, 55.50, -1.62)], [(.03, -1.60), (1.26, -1.96), (2.86, -2.50)])

    # -------- ramp from the arcade up to the terrace, with its rail
    X = [29.6, 28, 25.6, 23, 20, 17, 13.9]
    for x0, x1 in zip(X, X[1:]): z = ramp_z([x1, x0]); level(b, [(x1, 47.95), (x0, 47.95), (x0, 49.55), (x1, 49.55)], [z[0], z[1], z[1], z[0]], BH)
    X = [13.9, 11, 8.5, 7.25, 5.70]
    for x0, x1 in zip(X, X[1:]): z = ramp_z([x1, x0]); y1 = lambda x: 45.0 if x > 7.2 else 46.62; level(b, [(x1, y1(x1)), (x0, y1(x0)), (x0, 49.55), (x1, 49.55)], [z[0], z[1], z[1], z[0]], BH)
    level(b, [(5.72, 49.55), (7.1, 49.55), (7.1, 50.2), (5.72, 50.2)], [ramp_z(5.72), ramp_z(7.1), ramp_z(7.1) - .02, ramp_z(5.72) - .02], BH); skirt(b, [(7.1, 49.55), (7.1, 50.2), (5.72, 50.2)], [ramp_z(7.1), ramp_z(7.1) - .02, ramp_z(5.72) - .02])
    X = np.array([29.56, 25.6, 20, 15, 11, 8.5, 7.0]); wall(b, [(x, 49.66) for x in X], ramp_z(X) + .02, thick=.22, base=-3.6); wall(b, [(x, 47.88) for x in X[:4]] + [(13.8, 47.88), (13.8, 45.0)], np.r_[ramp_z(X[:4]) + .03, ramp_z(13.8) + .03, ramp_z(13.8) + .03], thick=.14, base=-4.1)
    P = [(28.95, .26), (25.3, .0), (22.5, -.21), (18.2, -.45), (13.9, -.62), (7.2, -1.07)]; plate_rail(b, [(x, 49.66, z) for x, z in P], [(s, float(ramp_z(28.95 - s)) + .02) for s in np.linspace(.1, 21.6, 11)], depth=.30)
    P = [(29.65, .28), (25.3, .0), (22.5, -.21), (18.2, -.45), (14.2, -.60)]; plate_rail(b, [(x, 48.02, z) for x, z in P], [(s, float(ramp_z(29.65 - s)) - .02) for s in np.linspace(.1, 15.3, 8)], depth=.30)
    for y, P in ((49.53, [(28.9, .11), (25.3, -.15), (18.2, -.60), (7.3, -1.21)]), (48.15, [(29.5, .12), (25.3, -.15), (18.2, -.60), (14.3, -.75)])):
        b.pipe([(x, y, z) for x, z in P], .02, BK, n=(8, 3, 0)); xs = np.linspace(P[0][0] - .4, P[-1][0] + .4, 7)
        for x, z in zip(xs, np.interp(xs, *zip(*P[::-1]))): b.pipe([(x, y, z), (x, y + np.sign(y - 49) * .13, z - .03)], .011, BK, n=(5,), lod=FINE)
    # -------- beds
    X = (29.56, 27, 24, 22, 19, 16, 13.86); lawn(b, [(x, y, float(ramp_z(x)) - (.03 if y > 46 else -.04)) for x in X for y in (45.03, 46.4, 47.82)]); b.quad((29.55, 46.6, -1.3), (29.55, 46.6, -.555), (29.55, 47.95, -.584), (29.55, 47.95, -1.3), CF, lod=MID)
    b.note("White Hall, street side: the planter walls beyond the first two metres beside the lower steps, the beds behind them and the lower end of the ramp are partly guessed (trees hide them).")


# ================================================================ arcade on the south-east side
def paved(r):
    """Outline of everything on this side that has a floor of its own: arcade, ramp, terrace and stairs."""
    q = unary_union([Polygon(r), Polygon([(5.7, 46.7), (7.2, 45), (13.95, 45), (13.95, 47.9), (29.55, 47.9), (29.55, 45), (37, 45), (37, 46.9), (37.15, 46.9), (37.15, 53.2), (38.98, 55.03), (27.7, 55.03), (29.55, 53.05), (29.55, 49.7), (5.7, 49.7)])]).buffer(.03).buffer(-.09, join_style="mitre")
    return np.array(q.exterior.coords)[:-1][::1 if q.exterior.is_ccw else -1]


def arcade(b):
    zc, zo, zt = 1.71, .94, 2.48; J = dict(x=4.79, z=-1.48); lines = (42.45, 34.82, 27.20, 19.57, 11.95); diag = lambda x: .324 + (x - .907) * .6933 / .7206
    ring = [(1.14, diag(1.14)), (5.70, diag(5.70)), (5.70, 42.15), (6.27, 42.15), (6.27, 50.45), (1.14, 50.45)]; b.flat_roof(ring, zt, LOW, tint=LT - 10); b.sweep(ring[1:] + ring[:1], CAP, EDGE, z=zt, tol=(0, 0, .1), min_out=(0, 0, 0), lod=MID)
    b.poly([(*q, zc) for q in ring[::-1]], CF, uv=np.array(ring[::-1]) - [4.79, 0], tint=150); b.shadow(*prism_mesh(ring, zo, zt))
    # long beams on both edges
    e = b.walls([(1.14, 50.15), (1.14, diag(1.14))], z1=zt, z0=zo, mat=CF, closed=False, thick=.32, inner=CF, name="arcade-edge", collide=False, lod=MID)[0]; b.quad((1.14, 50.15, zo), (1.14, diag(1.14), zo), (1.14, diag(1.14), zt), (1.14, 50.15, zt), CF, lod=FAR); joints(e, 1.14, 42.45); b.quad((1.46, diag(1.46), zo), (1.14, diag(1.14), zo), (1.14, 50.15, zo), (1.46, 50.15, zo), CF, lod=MID)
    block(b, 5.395, 5.70, diag(5.395), 42.15, zo, zt, skip="FBT", z=-1.48, lod=MID); b.quad((6.27, 42.45, zc), (6.27, 50.15, zc), (6.27, 50.15, zt), (6.27, 42.45, zt), CF)
    # portals
    for y in lines:
        full = y > 40; block(b, 1.14, 2.71, y - .3, y, -2.6, zo + .02, skip="TD", collide=True, **J); block(b, 1.46, 5.40, y - .3, y, zo, zc, skip="LRT", lod=MID, **J)
        if full: block(b, 5.395, 6.60, y - .3, y, -2.6, zt, skip="TD", collide=True, lod=MID, **J)
        else: block(b, 5.395, 5.70, y - .3, y, -2.6, zo + .02, skip="TD", collide=True, lod=MID, **J); block(b, 5.70, 6.60, y - .3, y, zo, zt, skip="LR", lod=MID, **J)
    # head end toward the street, with the name
    f = b.walls([(6.60, 50.45), (1.14, 50.45), (1.14, 50.15)], z1=zo + .06, z0=-2.7, mat=CF, closed=False, name="arcade-front")[0]; joints(f, 4.79, 50.45, -1.48); f.put(Void(2.981, zo + .06 + 2.095, depth=.3), f.u_of(4.2315, 50.45), -2.095)
    block(b, 5.722, 6.60, 50.15, 50.45, -2.7, zo, skip="BTD", collide=True, lod=MID, **J); block(b, 1.14, 2.741, 50.15, 50.45, -2.7, zo, skip="BTDL", collide=True, lod=MID, **J); block(b, 1.14, 6.60, 50.15, 50.60, zo, zt, skip="T", **J)
    with b.at(0, 50.60, 1.565, rot=180) as p:
        for word, x0, x1, xc in (("GOODRICH", 5.795, 4.557, 5.584), ("C.", 4.447, 4.222, None), ("WHITE", 4.131, 3.368, 3.86), ("HALL", 3.272, 2.661, 3.069)):
            kw = dict(raised=.02, font="STIXGeneral")
            if xc is None: p.letters(word, .219, LET, x=-(x0 + x1) / 2, width=x0 - x1, **kw)
            else: p.letters(word[0], .219, LET, x=-(x0 + xc) / 2, width=x0 - xc, **kw); p.letters(word[1:], .160, LET, x=-(xc - .035 + x1) / 2, width=xc - .035 - x1, **kw)
    # slanting wall that leads the ramp in
    w = b.walls([(7.28, 45.02), (5.70, 46.60), (5.4525, 46.3525), (6.60, 45.205), (6.60, 45.02)], z1=zt + .02, z0=-2.7, mat=CF, name="screen-street"); [joints(g, *g.a, -1.48) for g in w]; b.poly([(*q, zt + .02) for q in w.pts], CF)
    # floor, planters
    r = [(1.0, .60), (6.62, 5.95), (6.62, 45.15), (5.58, 46.40), (5.72, 46.72), (5.72, 50.55), (2.50, 50.55), (2.50, 11.95), (1.0, 11.95)]; b.pit(paved(r), -2.3)
    level(b, [(1.0, .60), (5.70, 5.08), (5.70, 42.3), (6.62, 42.3), *r[2:]], -2.08, BH); skirt(b, [(1.0, 11.95), (1.0, .60)], -2.08); skirt(b, [(5.72, 50.55), (2.50, 50.55)], -2.08); [level(b, q, -2.01, "mulch_pine") for q in ([(5.70, 5.08), (6.62, 5.95), (6.62, 12.5), (5.70, 12.5)], [(5.70, 14.7), (6.62, 14.7), (6.62, 42.3), (5.70, 42.3)])]
    for q in ([(5.70, 5.08), (5.70, 12.5)], [(5.70, 12.5), (6.62, 12.5)], [(5.70, 14.7), (5.70, 42.3)], [(6.62, 14.7), (5.70, 14.7)]): (x0, y0), (x1, y1) = q; b.quad((x0, y0, -2.12), (x0, y0, -2.01), (x1, y1, -2.01), (x1, y1, -2.12), "mulch_pine", lod=FINE)  # the soil stands a little higher than the brick
    # Height of the beds' outer edge: the measured lawn and 1.5 cm. Below it the soil goes straight down: a sloping apron under the grass counts as a floor for the ground (steeper than 45 degrees it does not), which then opens beside it.
    edge = lambda y: float(np.interp(y, (12, 15, 18, 21, 24, 27, 30, 33, 36, 39, 42, 45, 48), (-2.125, -2.110, -2.100, -2.100, -2.105, -2.120, -2.090, -2.065, -2.080, -2.110, -2.110, -2.105, -2.090)))
    for a, c in zip((50.15,) + lines[:-1], (42.45,) + lines[1:]):
        y0, y1 = c, a - (.0 if a > 50 else .3); k = a if a > 50 else y1; e0, e1, e2 = edge(y0), edge(y1), edge(k + .3)
        b.box(2.38, 2.645, y0, y1, -2.6, -1.74, CF, skip="FBD", collide=True, lod=MID); b.quad((.9, y0, e0), (2.38, y0, -1.84), (2.38, y1, -1.84), (.9, y1, e1), "mulch_pine", lod=FAR)
        b.quad((.9, y1, e1), (1.16, y1, e1 + .26 * (-1.88 - e1)), (1.16, k + .3, e2 + .26 * (-1.88 - e2)), (.9, k + .3, e2), "mulch_pine", lod=MID)  # before the pier
        for p, q in (((.9, y1, e1), (.9, k + .3, e2)), ((.9, y0, e0), (.9, y1, e1))): b.quad((*p[:2], -4.2), p, q, (*q[:2], -4.2), "mulch_pine", lod=MID)
        with b.lod(MID): lawn(b, [(2.38, y0, -1.84), (2.38, y1, -1.84), (1.9, y0, -1.88), (1.9, y1, -1.88), (.9, y0, e0), (.9, y1, e1)])
    for y, s in ((50.45, 1), (11.95, -1)): b.quad(*[(x, y, z) for x, z in ((1.16, -4.2), (1.16, edge(y) + .02), (.9, edge(y)), (.9, -4.2))][::-s], "mulch_pine", lod=MID)  # both ends of the row
    [downlight(b, 1.97 if k == 0 else 3.6, y, zc, .135, mark=k in (0, 3)) for k, y in enumerate((44.0, 38.5, 31, 23.4, 15.8, 8.4))]


# ================================================================ lower wing on the north-west side
def ravine_box(b):
    """Low block before the two middle bays. Laser 2018 and photograph of June 2024: outside at x 63.7 and y 19.45 to 35.0; end walls 0.6 m thick, their tops fall in one straight line away from the house; sheet from x 61.1 on.
    Between that and the house no laser pulse came back but two from inside, 1 m above the floor: a strip of sloping glass. Its bars and the louvre in the front are guesses."""
    H, X, Y0, Y1, low, foot = 60.0, 63.70, 19.45, 35.0, -2.64, 61.08; a, c = Y0 + .60, Y1 - .60; rake = lambda x: -.70 - .456 * (x - H); e = rake(X); bare = dict(tol=(0, 0, .1), min_out=(0, 0, 0))
    s = b.walls([(H, Y0), (X, Y0), (X, Y1), (H, Y1)], z1=low, z0=-9.6, mat=CF, closed=False, name="service"); L = s[1].L; [joints(g, *g.a, -.87) for g in s]
    s[0].outline = [(0.0, rake(H)), (s[0].L, e)]; s[1].outline = [(0.0, e), (a - Y0, e), (a - Y0, low), (c - Y0, low), (c - Y0, e), (L, e)]; s[2].outline = [(0.0, e), (s[2].L, rake(H))]
    o = Window(3.0, 1.5, Louver(), depth=.1, mat=BZ); o.lod2 = False; s[1].put(o, L / 2, -5.2)
    roof = [(foot, -1.56), (61.9, -1.79), (63.1, -2.58), (X, low)]
    for (xa, za), (xc, zc) in zip(roof, roof[1:]): b.quad((xa, a, za), (xc, a, zc), (xc, c, zc), (xa, c, za), LOW, tint=LT + 6)
    for y0, y1, y, k in ((Y0, a, a, -1), (c, Y1, c, 1)):  # top and inner face of the end walls
        b.quad((H, y0, rake(H)), (X, y0, e), (X, y1, e), (H, y1, rake(H)), LOW, tint=LT + 26); b.poly([(X, y, e), (H, y, rake(H)), (H, y, -.95), *[(x, y, z - .05) for x, z in roof]][::k], CF)
    for q in ([(H, Y0, rake(H)), (X, Y0, e), (X, a - .02, e)], [(X, a, low), (X, c, low)], [(X, c + .02, e), (X, Y1, e), (H, Y1, rake(H))]): b.sweep([(x, y, z - .01) for x, y, z in q], CAP, EDGE, lod=MID, **bare)
    g = lambda x: -.80 - .537 * (x - H); b.quad((H, a, g(H)), (foot, a, g(foot)), (foot, c, g(foot)), (H, c, g(H)), GL); b.box(foot - .06, foot + .04, a, c, -1.62, g(foot) + .03, BZ, skip="FBLD", bevel=0); b.box(H, H + .07, a, c, g(H) - .1, g(H) + .07, BZ, skip="FBLD", lod=FINE)
    for y in np.linspace(a + .03, c - .03, 13):
        b.bar([(H, y, g(H) + .02), (foot, y, g(foot) + .02)], .06, .07, BZ, lod=FINE); b.quad((H, y - .04, g(H) + .03), (foot, y - .04, g(foot) + .03), (foot, y + .04, g(foot) + .03), (H, y + .04, g(H) + .03), BZ, lod=(1,))


def wing(b):
    w = b.walls([(44.7, 4.1), (60.0, 4.1), (60.0, SW), (44.65, SW)], z1=4.04, z0=[-9.4, -11.5, -7.0], mat=CF, closed=False, name="wing"); P, N, S = w; joints(P, 47.88, 4.1); joints(N, 60, 12.0); joints(S, 47.88, SW)
    b.sweep([(44.76, 4.1), (60, 4.1), (60, SW), (44.65, SW)], CAP, EDGE, z=4.03, caps=False, tol=(0, 0, .1), min_out=(0, 0, 0), lod=MID); kw = dict(depth=.15, floor=-.9, bars=(.77,))
    for f in (P, S): ribbon(f, 44.95, 53.50, -.52, 2.50, (46.10, 47.88, 49.66, 51.44), **kw); ribbon(f, 54.25, 59.76, -.52, 2.50, (55.88, 57.66, 59.46), **kw)
    f = P.recess(Void(5.60, 3.68, depth=.55), P.u_of(57.07, 4.1), -6.10); lights = [(54.40 + .12, 55.90 - .12, -5.85, -4.02), (54.40, 55.90, -3.86, -2.55), (56.02, 56.95, -5.95, -2.55), (57.05, 57.76, -5.95, -2.55)]
    store(f, 54.27, 57.83, -6.06, -2.45, lights, [(54.40, 55.90, -6.06, -3.94, -1)], [(54.40, 55.90, -6.06, -3.94)], depth=.02, floor=-6.1); [downlight(b, x, 4.38, -2.42, mark=x < 56) for x in (55.2, 57.0)]
    with P.on(P.u_of(55.63, 4.1), -2.16) as p: p.wall_light("flood")
    # toward the ravine: ribbons between the piers of the structure, a second row where the ground falls away
    col = (4.1, 11.85, 19.46, 27.24, 34.85, SW)
    for k, (a, c) in enumerate(zip(col, col[1:])): a, c = a + (.35 if k == 0 else .15), c - (.35 if k == 4 else .15); q = np.linspace(a, c, 5)[1:-1]; ribbon(N, a, c, -.52, 2.50, q, **kw); (ribbon(N, a, c, -5.35, -2.62, q, depth=.15, floor=-6.1, bars=(-4.05,)) if k < 2 else None)
    [N.recess(Void(6.9, 3.95, depth=2.6), N.u_of(60, y), -11.3) for y in (8.1, 15.65)]; g = N.recess(Void(6.7, 3.55, depth=2.0), N.u_of(60, 38.72), -6.04); g.put(Door(1.83, 2.13, leaves=2, leaf=Leaf("p", (), handle="lever"), mat="paint_grey", frame=.05, depth=.1), g.L / 2, -6.04); S.put(Door(.96, 2.13, leaf=Leaf("p", (), handle="lever"), mat="paint_grey", frame=.05, depth=.1), S.u_of(58.35, SW), -6.08); ravine_box(b)
    b.note("White Hall, north-west side toward the ravine: never photographed; bays, ribbon windows, the open bays below follow the architects' model of 1974 (digital library) and the lidar; the low box before the two middle bays stands as the lidar and an aerial photograph of 2024 show it, with a strip of sloping glass along the house, but its louvre and the bars of the glass are guesses; the door at the west corner stands where the ground is levelled for one.")


def build():
    b = Building("white-hall", "White Hall", osm=["way/41109069"], origin=(-112.32, -13.42), angle=124.6, floors=(-6.1, -.5, 4.2)); b.thrift = "far"
    upper(b); lower(b); beams(b); wing(b); plaza(b); court(b); street(b); arcade(b); return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
