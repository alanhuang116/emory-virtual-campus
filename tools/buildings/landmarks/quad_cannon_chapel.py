"""William R. Cannon Chapel (Paul Rudolph, 1979-81). Emory no. 800, OSM way/51286211.

Frame: x runs north-east along the vaults (Brooks Commons side = +x, plaza side = -x), y north-west across them, z = world height. The front (-y, south-east) looks at
Convocation Hall. Vaults from the 2018 lidar, walls from two bundle-adjusted sets of photographs (plaza side 5 cm, north-east side and ramp 10 to 15 cm).

    A  long south-east vault      B  middle vault      C  nave with the glass quarter vaults      D  north-west vault      (all four run along x)
    E  across their north-east end, ending in the porch above the ramp      F  across their south-west end over the passage      L  loggia along A"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from kit import *
from kit.mesh import earcut2
from kit.openings import Light

SC, BD, SM, TL, OC, WD, PV = "concrete_scored", "concrete_cast", "concrete_smooth", "roof_tile_flat", "bronze_ochre", "wood_soffit", "paver_brick"
PIPE = 60                                               # tint of the pale grey downpipes
LEAN = 14.0                                             # degrees by which the hand-tooled grooves lean away from the middle joint
ARCH = (2.87, 1.50, .85)                                # section of the vaults: half width, rise, radius of the haunch
NAVE, LOGGIA = (3.75, 1.95, 1.2), (1.83, .77, .5)
LONG = (-60, -2.5, 16, 21.75, 23.5, 26), (.5, .5, 0, 0, -.5, 0)  # lengths along x measured on photographs are 1 % too long: x and what to add, after the ends of the vaults in the lidar


class Chapel(Building):
    """All parts are built in the measure of the photographs and set right on their way out."""
    def to_world(self, P): P = np.array(P, float); P[:, 0] += np.interp(P[:, 0], *LONG); return super().to_world(P)


# ================================================================ parts of the system
def arc(a, h, r, n, off=0.0):
    """Right half of a vault from the eave (a, 0) to the crown (0, h): n + 1 points evenly spaced along the curve, moved outward by `off`."""
    R = ((a - r) ** 2 + h * h - r * r) / (2 * (h - r)); th = np.arctan2(a - r, R - h); l1, l2 = r * (np.pi / 2 - th), R * th
    s = np.linspace(0, l1 + l2, n + 1); k = s < l1; t = np.where(k, s / r, np.pi / 2 - th + (s - l1) / R); c, q = np.cos(t), np.sin(t)
    return np.c_[np.where(k, a - r + r * c, R * c) + off * c, np.where(k, r * q, h - R + R * q) + off * q]


def bow(a, h, r, n, off=0.0):
    """The whole arch, from the right springing over the crown to the left one."""
    A = arc(a, h, r, n, off); return np.r_[A, A[-2::-1] * [-1, 1]]


def side(b, s, c):
    """Stand before a wall of the building: x along it, y into it. SE wall at y = c: x = x. NE wall at x = c: x = y. NW wall at y = c: x = -x. SW wall at x = c: x = -y."""
    return {"SE": b.at(0, c, 0), "NE": b.at(c, 0, 0, rot=90), "NW": b.at(0, c, 0, rot=180), "SW": b.at(c, 0, 0, rot=-90)}[s]


def face(p, ring, mat, lean=0.0, *, y=0.0, holes=(), step=1.6, lod=ALL, tint=None, tol=(0, .035, .14), back=False):
    """Flat piece of wall in the plane y of the frame, any outline of (x, z) points. lean: the grooves of the scored concrete lean to the right by so many degrees.
    Near the camera it is cut into cells, so that the shade under eaves and in corners has points to sit on."""
    c, s = np.cos(np.radians(lean)), np.sin(np.radians(lean)); G = Polygon(ring, holes).buffer(0)
    def out(q, l):
        if q.geom_type != "Polygon" or q.area < 1e-4: return
        R = [np.array(q.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in q.interiors]; R = [r if Polygon(r).exterior.is_ccw == (k == 0) else r[::-1] for k, r in enumerate(R)]
        if back: R = [r[::-1] for r in R]
        V = np.vstack(R); uv = np.c_[V[:, 0] * c - V[:, 1] * s, V[:, 0] * s + V[:, 1] * c]; T = [np.c_[r[:, 0], np.full(len(r), y), r[:, 1]] for r in R]
        p.poly(T[0], mat, holes=T[1:], uv=uv, tint=tint, lod=(l,))
    for l in lod:
        g = G if l == 0 else G.simplify(tol[l]); parts = [g]
        if l == 0 and step:
            x0, z0, x1, z1 = g.bounds; nx, nz = max(1, round((x1 - x0) / step)), max(1, round((z1 - z0) / step)); X, Z = np.linspace(x0, x1, nx + 1), np.linspace(z0, z1, nz + 1)
            parts = [g.intersection(box(X[i], Z[j], X[i + 1], Z[j + 1])) for i in range(nx) for j in range(nz)]
        for q in parts: [out(k, l) for k in getattr(q, "geoms", [q])]


def seam(p, a, c, w=.014, *, y=-.004, lod=MID):
    """Open joint between two cast panels, from a to c, (x, z)."""
    a, c = np.asarray(a, float), np.asarray(c, float); d = (c - a) / np.hypot(*(c - a)); n = np.array([-d[1], d[0]])
    for l in lod:
        k = n * (w if l == 0 else .035) / 2; q = [a - k, c - k, c + k, a + k]; p.poly([(x, y, z) for x, z in q], "sign_dark", tint=150, lod=(l,))


def fan(p, ring, xm, *, y=0.0, lean=LEAN, seams=(), top=None, bottom=None, joint=True, **kw):
    """Scored end wall: two halves whose grooves lean away from the joint at xm. seams: heights of the level joints."""
    g = Polygon(ring).buffer(0); x0, z0, x1, z1 = g.bounds
    for s, q in ((-1, box(x0 - 1, z0 - 1, xm, z1 + 1)), (1, box(xm, z0 - 1, x1 + 1, z1 + 1))):
        h = g.intersection(q)
        for k in getattr(h, "geoms", [h]):
            if k.geom_type == "Polygon": face(p, np.array(k.exterior.coords)[:-1], SC, s * lean, y=y, **kw)
    cut = lambda c, d: g.intersection(LineString([c, d]))
    if joint:
        q = cut((xm, z0 - 1 if bottom is None else bottom), (xm, z1 + 1 if top is None else top))
        for k in getattr(q, "geoms", [q]): seam(p, *np.array(k.coords)[[0, -1]], y=y - .004)
    for z in seams:
        q = cut((x0 - 1, z), (x1 + 1, z))
        for k in getattr(q, "geoms", [q]):
            if k.length > .1: seam(p, *np.array(k.coords)[[0, -1]], y=y - .004)


def barrel(p, L, sec, *, right=(0, 1), left=(0, 1), rake=(1, 1), gutter=(1, 1), over=.045, ridge=True, n=None, stub=.07, step=4.0, col=None):
    """Tiled barrel vault. You stand before one of its ends: the axis runs away from you along y from 0 to L, eaves at z = 0. right, left: the stretch of each slope that exists, in
    metres from the front (1 = full length); None: no such slope. rake: tiles end over an end wall at the front and at the back. Every course is a flat step of its own."""
    a, h, r = sec; n = n or max(6, round((a + h) * .79 / .28)); T, U, B, D = [f(a, h, r, n, o) for f, o in ((arc, .016), (arc, -.012), (arc, -.125), (arc, -.10))]; N = {1: 6, 2: 3}
    for s, ext, g in ((1, right, gutter[0]), (-1, left, gutter[1])):
        if ext is None: continue
        y0, y1 = ext[0], L if ext[1] == 1 else ext[1]; e0, e1 = rake[0] and y0 == 0, rake[1] and y1 == L; c0, c1 = y0 - over * e0, y1 + over * e1
        ys = np.linspace(c0, c1, max(1, round((c1 - c0) / step)) + 1); at = lambda Q, y: np.c_[np.full(len(Q), s * 1.0) * Q[:, 0], np.full(len(Q), y), Q[:, 1]]
        row = np.empty((2 * n, 2)); row[0::2] = T[:-1]; row[1::2] = U[1:]; v = np.empty(2 * n); v[0::2] = .36 * np.arange(n) + .006; v[1::2] = .36 * np.arange(1, n + 1) - .006
        P = np.stack([at(row, y) for y in ys]); uv = np.stack([np.c_[np.full(2 * n, y), v] for y in ys]); P, uv = (P, uv) if s > 0 else (P[::-1], uv[::-1])
        p.grid(P, TL, uv=uv, sharp_v=range(1, 2 * n - 1), lod=FINE)
        for l in (1, 2):
            Q = arc(a, h, r, N[l], .002); w = .36 * n * np.linspace(0, 1, N[l] + 1); P = np.stack([at(Q, c0), at(Q, c1)]); uv = np.stack([np.c_[np.full(len(Q), y), w] for y in (c0, c1)]); P, uv = (P, uv) if s > 0 else (P[::-1], uv[::-1]); p.grid(P, TL, uv=uv, lod=(l,))
        for e, y, q, d in ((e0, c0, 1, 1), (e1, c1, -1, -1)):
            if not e: continue
            for j in range(n):  # the end tiles, turned down over the edge
                k = [(s * T[j, 0], y, T[j, 1]), (s * U[j + 1, 0], y, U[j + 1, 1]), (s * B[j + 1, 0], y, B[j + 1, 1]), (s * B[j, 0], y, B[j, 1])]; w = np.array([(.10, .36 * j + .002), (.10, .36 * (j + 1) - .012), (.02, .36 * (j + 1) - .012), (.02, .36 * j + .002)]) + [.14 * j, 0]
                f = [(s * B[j, 0], y, B[j, 1]), (s * B[j + 1, 0], y, B[j + 1, 1]), (s * B[j + 1, 0], y + d * over, B[j + 1, 1]), (s * B[j, 0], y + d * over, B[j, 1])]
                turn = slice(None) if s * q > 0 else slice(None, None, -1); p.poly(k[turn], TL, uv=w[turn], lod=FINE); p.poly(f[turn], TL, uv=np.array([(.05, .1), (.05, .3), (.09, .3), (.09, .1)])[turn], lod=FINE)
            for l in (1, 2):
                O, I = at(arc(a, h, r, N[l], .002), y), at(arc(a, h, r, N[l], -.125), y); P = np.stack([O, I] if s * q < 0 else [I, O], 0); P = P if s * q < 0 else P; p.grid(P, TL, flip=False, uv=np.stack([np.c_[np.full(len(O), t), np.linspace(0, 1, len(O)) * .36 * n] for t in (.02, .14)]), lod=(l,)) if l == 1 else None
        if g:  # concrete gutter right under the edge of the tiles
            z0, z1 = g if isinstance(g, tuple) else (-.20, -.015); xs = sorted((s * (a - .13), s * (a + .16))); p.box(*xs, y0 - stub * e0, y1 + stub * e1, z0, z1, SM, tint=150, lod=MID); p.box(*xs, y0, y1, z0, z1, SM, tint=150, lod=FAR, skip="FB")
    if ridge:
        y0 = min((e[0] for e in (right, left) if e), default=0); y1 = max((L if e[1] == 1 else e[1] for e in (right, left) if e), default=L); c0, c1 = y0 - .06 * bool(rake[0]), y1 + .06 * bool(rake[1])
        q = np.array([(.17, h - .012), (.13, h + .035), (0, h + .048), (-.13, h + .035), (-.17, h - .012)]); P = np.stack([np.c_[q[:, 0], np.full(5, y), q[:, 1]] for y in np.linspace(c0, c1, max(1, round((c1 - c0) / step)) + 1)])
        uv = np.stack([np.c_[np.full(5, y), [.03, .1, .18, .26, .33]] for y in np.linspace(c0, c1, len(P))]); p.grid(P, TL, uv=uv, sharp_v=(1, 3), tint=112, lod=FINE)
        for y, k in ((c0, 1), (c1, -1)): p.poly([(x, y, z) for x, z in np.r_[q, [[-.13, h - .1], [.13, h - .1]]]][::k], TL, uv=np.c_[np.r_[q, [[-.13, 0], [.13, 0]]][:, 0] + .14, np.full(7, .2)], lod=FINE)


def drain(p, u, z1, z0, *, y=-.13, kink=(), head=True, r=.07):
    """Painted downpipe from a small hopper under the gutter (z1) down to z0. kink: (height, sideways, outward) steps on its way."""
    if head: S = lambda w, d, z: np.array([(u - w, y - d * .6, z), (u + w, y - d * .6, z), (u + w, -.005, z), (u - w, -.005, z)]); p.loft([S(.075, .12, z1 - .26), S(.125, .14, z1 - .08), S(.125, .14, z1)], "paint_white", smooth_u=False, smooth_v=False, caps=False, tint=PIPE, lod=FINE)
    q = [(u, y, z1 - .28)]
    for z, du, dy in kink: x, v, _ = q[-1]; q += [(x, v, z + .09), (x + du, v - dy, z - .09)]
    q.append((q[-1][0], q[-1][1], z0))
    with p.at(tint=PIPE) as t: t.pipe(q, r, "paint_white", n=(9,), lod=FINE); t.pipe([q[0], q[-1]] if len(q) == 2 else [q[0], q[-2], q[-1]], r * 1.15, "paint_white", n=(0, 3), caps=False, lod=(1,))


def wing(p, u, zt, zs, zb, w0, w1, *, y=-.03, t=.35, gap=0.0, seams=(), back=False, lod=MID, mat=SC):
    """The flared pier head of this building ("angel wing"): a tooled panel 2 x w0 wide from zt down to zs, then tapering to 2 x w1 at zb; t thick, its face in the plane y."""
    a = float(np.degrees(np.arctan2(w0 - w1, zs - zb)))
    for s in (-1, 1):
        ring = [(u + s * gap, zb), (u + s * w1, zb), (u + s * w0, zs)] + ([(u + s * w0, zt)] if zt > zs else []) + [(u + s * gap, zt)]; face(p, ring[::s], mat, s * a, y=y, lod=lod)
        if back:  # the side away from you, up to the height `back` or all of it
            q = np.array(Polygon(ring).intersection(box(-99, -99, 99, back if back is not True else 99)).exterior.coords)[:-1]; face(p, q, mat, s * a, y=y + t, lod=lod, back=True)
        p.poly([(u + s * w1, y, zb), (u + s * w1, y + t, zb), (u + s * w0, y + t, zs), (u + s * w0, y, zs)][::s], SM, lod=lod); p.poly([(u + s * gap, y, zb), (u + s * gap, y + t, zb), (u + s * w1, y + t, zb), (u + s * w1, y, zb)][::s], SM, lod=FINE)
        if zt > zs and y < 0: p.poly([(u + s * w0, y, zs), (u + s * w0, 0, zs), (u + s * w0, 0, zt), (u + s * w0, y, zt)][::s], SM, lod=FINE)
        if gap: p.poly([(u + s * gap, y + t, zb), (u + s * gap, y, zb), (u + s * gap, y, zt), (u + s * gap, y + t, zt)][::s], SM, lod=lod)
    for z in seams: w = w0 if z >= zs else w1 + (w0 - w1) * (z - zb) / (zs - zb); seam(p, (u - w, z), (u + w, z), y=y - .004)


class Lights(Window):
    """Ochre bronze window whose lights are not equal: lights = [(left, right), ...] measured from its middle; what lies between them is frame."""
    def __init__(self, w, h, lights, **kw): super().__init__(w, h, Fixed(1, 1, 0), **{"mat": OC, "frame": .055, "depth": .17, "reveal": SM, **kw}); self.xs = lights
    def _cells(self): return self.xs, [(self.frame, self.h - self.frame)]
    def fill(self, p, mat):
        super().fill(p, mat); a, f = self.w / 2, self.frame; e = [-a + f] + [x for q in self.xs for x in q] + [a - f]
        for c, d in zip(e[0::2], e[1::2]):
            if d - c > .01: p.mbar((c + d) / 2, f, (c + d) / 2, self.h - f, d - c, self.depth + (.001 if d - c < .13 else .012), self.depth + .08, OC)


def even(w, n, left=.06, right=.06, bar=.07):
    """n equal lights in a window w wide, with frames of different width at its two sides."""
    X = np.linspace(-w / 2 + left - bar / 2, w / 2 - right + bar / 2, n + 1); return [(a + bar / 2, c - bar / 2) for a, c in zip(X[:-1], X[1:])]


# ================================================================ the south-west side, seen from the plaza
def f_wing(b):
    """Wing F across the south-west end, on piers over the passage."""
    with b.at(-2.43, -1.3, 6.04) as p: barrel(p, 21.65, ARCH, right=(15.05, 1), rake=(0, 1), gutter=((-.20, -.015), (-.20, -.015)))
    w = b.walls([(-5.3, 20.35), (-5.3, -1.2)], 5.98, .62, BD, closed=False, name="F", shadow=False, collide=False); f = w[0]; u = lambda y: 20.35 - y
    six = [(-2.10, -1.52), (-1.42, -.82), (-.72, -.16), (.10, .67), (.79, 1.33), (1.44, 2.0)]; G = Lights(4.5, 3.06, six, use="church")
    f.put(G, u(10.53), 2.80); f.put(G, u(3.51), 2.80); f.put(Lights(2.08, 3.06, even(2.08, 3, .12, .16), use="church"), u(16.33), 2.80)
    with side(b, "SW", -5.3) as p:
        for y, ends in ((18.85, 1), (14.05, 0), (7.03, 0)):
            wing(p, -y, 5.86, 2.80, -.30, 1.27, .33, seams=(2.80, 2.15), back=.62); drain(p, -y, 5.86, -3.4, kink=[(.35, 0, -.09)])
            with p.at(-y, .27, -3.75) as q: q.column(.27, 3.55, "plain", SM, n=(20, 8, 0))
        for y0, y1 in ((17.58, 15.32), (12.78, 8.30), (5.76, 1.2), (20.35, 20.12)): seam(p, (-y0, 2.15), (-y1, 2.15))
        p.quad((-20.35, 0, .62), (-20.35, .5, .62), (1.2, .5, .62), (1.2, 0, .62), SM)  # underside of the edge beam


def nave(b):
    """C, the nave: barrel vault, a quarter vault of glass along either flank, and a curved strip of glass at the foot of its south-west gable."""
    with b.at(-2.5, 3.6, 14.28, rot=-90) as p: barrel(p, 21.22, NAVE)
    q = np.linspace(0, np.pi / 2, 9); E = np.c_[3.72 + 1.24 * np.cos(q), 12.65 + 1.32 * np.sin(q)]  # the quarter vault, measured from the axis
    ring = lambda z0: np.r_[[(-4.95, z0), (4.95, z0)], E, [(3.64, 14.1)], bow(*NAVE, 14, -.10) + [0, 14.28], [(-3.64, 14.1)], (E * [-1, 1])[::-1]]
    with b.at(-2.5, 3.6, 0, rot=-90) as p: fan(p, ring(7.0), 0, seams=(12.66, 8.96))
    with b.at(18.72, 3.6, 0, rot=90) as p: fan(p, ring(9.6), 0, seams=(14.1,))
    for s in (-1, 1):
        with b.at(-2.5, 3.6, 0, rot=0 if s < 0 else 180) as p:
            with p.at(0 if s < 0 else -21.22, 0, 0) as p:  # x from one end of the flank to the other, y into the nave
                L = 21.22; prof = np.c_[-E[:, 0], E[:, 1]]; X = lambda x: x if s < 0 else L - x
                for l, n in ((0, 8), (1, 4), (2, 2)):
                    k = np.round(np.linspace(0, 8, n + 1)).astype(int); xs = np.linspace(0, L, 9 if l == 0 else 2); P = np.stack([np.c_[np.full(len(k), x), prof[k, 0] + .03, prof[k, 1]] for x in xs]); p.grid(P, "glass_frosted", lod=(l,))
                lines = [2.91, 8.21, 13.55, 18.90]; rib = lambda x, w, d, mat, lod: p.sweep([(x, a, z) for a, z in prof[::1 if lod == FINE else 2]], [(-w / 2, -.02), (-w / 2, d), (w / 2, d), (w / 2, -.02)], mat, up=(1, 0, 0), lod=lod, caps=False)
                stops = [0] + lines + [L]
                for x in lines: strip(p, X(x), .45, prof, .07)
                for x in (.2, L - .2): strip(p, X(x), .4, prof, .05)
                for a, c, n in zip(stops[:-1], stops[1:], (4, 7, 7, 7, 4)):
                    for t in np.linspace(a, c, n + 1)[1:-1]: strip(p, X(t), .05, prof, .035, "paint_white", FINE)
                p.box(0, L, -3.75, -3.60, 13.93, 14.13, SM, lod=MID, skip="BLR")
        with b.at(-2.5 if s < 0 else 18.72, 3.6 + s * 4.92, 0, rot=0 if s < 0 else 180) as p:
            z0 = 7.7 if s < 0 else 11.4; face(p, [(0, z0), (21.22, z0), (21.22, 12.5), (0, 12.5)], BD, step=2.6); p.box(-.07, 21.29, -.17, .10, 12.46, 12.65, SM, tint=150, lod=MID)
            for x in (2.91, 8.21, 13.55, 18.90):
                x = x if s < 0 else 21.22 - x; drain(p, x, 12.46, z0)
                for d in (-1.3, 1.3): seam(p, (x + d, z0), (x + d, 12.46))
    with b.at(-2.5, 3.6, 0, rot=-90) as p:  # the curved glass strip over wing F
        t = np.linspace(0, np.pi / 2, 7); S = np.c_[-.92 * np.cos(t), 7.42 + 1.13 * np.sin(t)]; x0, x1 = -4.1, 3.95
        for l, n in ((0, 6), (1, 3), (2, 1)):
            k = np.round(np.linspace(0, 6, n + 1)).astype(int); p.grid(np.stack([np.c_[np.full(len(k), x), S[k]] for x in np.linspace(x0, x1, 5 if l == 0 else 2)]), "glass_frosted", lod=(l,))
        for i, x in enumerate(np.linspace(x0, x1, 12)): strip(p, x, .05 if 0 < i < 11 else .12, S, .03, "paint_white", FINE if 0 < i < 11 else MID)
        for x, d in ((x0, -1), (x1, 1)): r = np.r_[[(0, 7.0)], [(0, S[-1, 1])], S[::-1], [(S[0, 0], 7.0)]]; q = [(x, y, z) for y, z in r]; p.poly(q[::d], SM, lod=MID)
        p.box(x0 - .1, x1 + .1, -.08, 0, 8.52, 8.60, "paint_white", lod=MID)


def strip(p, x, w, prof, d, mat=SM, lod=MID):
    """Rib w wide lying d proud on a surface that is curved in y-z, seen from outside (-y, +z)."""
    prof = np.asarray(prof, float); g = np.gradient(prof, axis=0); n = np.c_[-g[:, 1], g[:, 0]]; n /= np.linalg.norm(n, axis=1)[:, None]; n *= np.where((n * [-1, 1]).sum(1) < 0, -1, 1)[:, None]; O = prof + n * d; I = prof - n * .02
    for l in lod:
        k = slice(None, None, 1 if l == 0 else 2); a, c = O[k], I[k]
        p.grid(np.stack([np.c_[np.full(len(a), x + e), a] for e in (-w / 2, w / 2)]), mat, lod=(l,))
        if l == 0:
            p.grid(np.stack([np.c_[np.full(len(a), x - w / 2), c], np.c_[np.full(len(a), x - w / 2), a]]), mat, lod=(l,)); p.grid(np.stack([np.c_[np.full(len(a), x + w / 2), a], np.c_[np.full(len(a), x + w / 2), c]]), mat, lod=(l,))


def d_wing(b):
    """D, the north-west vault, on piers over the passage."""
    with b.at(-3.76, 10.97, 11.2, rot=-90) as p: barrel(p, 27.26, ARCH)
    top = lambda z: bow(*ARCH, 12, -.10) + [0, z]
    with b.at(-3.76, 10.97, 0, rot=-90) as p: fan(p, np.r_[[(-2.78, 6.6), (2.77, 6.6)], top(11.2)], 0, seams=(8.9,)); p.pipe([(.77, -.06, 7.2), (.77, -.06, 7.75)], .06, "copper_brown", n=(8, 0, 0)); drain(p, 2.72, 11.0, 7.3, y=-.09, head=False)
    with b.at(23.5, 10.97, 0, rot=90) as p:
        t = np.linspace(0, np.pi, 13); arch_end(p, ([(-2.77, .56)], np.r_[[(2.78, .56)], top(11.2)]), np.c_[-2.5 * np.cos(t), .56 + .93 * np.sin(t)], .35, (11.1, 7.43, 5.13, 2.05), bottom=1.5)
    with side(b, "SE", 8.2) as p: face(p, [(-3.76, 4.0), (21.72, 4.0), (21.72, 11.1), (-3.76, 11.1)], BD, step=2.6)
    b.poly([(-3.7, 7.85, 12.05), (18.72, 7.85, 12.05), (18.72, 8.72, 12.05), (-3.7, 8.72, 12.05)], "roof_membrane")


def b_wing(b):
    """B, the middle vault, with its big blank gable toward the plaza."""
    with b.at(-15.65, -3.77, 7.78, rot=-90) as p: barrel(p, 31.7, ARCH, rake=(1, 0))
    with b.at(-15.65, -3.77, 0, rot=-90) as p:
        t = np.linspace(np.pi, np.pi / 2, 7); foot = np.r_[[(-2.6, .6), (-2.12, .6)], np.c_[-1.02 + 1.10 * np.cos(t), .6 + .85 * np.sin(t)][1:], [(2.88, 1.45)]]
        g = np.r_[foot, bow(*ARCH, 12, -.10) + [0, 7.78]]; hi = Polygon(g).intersection(box(-9, 2.17, 9, 99)); lo = Polygon(g).intersection(box(-9, -9, 9, 2.17))
        fan(p, np.array(hi.exterior.coords)[:-1], .13, seams=(5.98,)); face(p, np.array(lo.exterior.coords)[:-1], BD); seam(p, (-2.6, 2.17), (2.8, 2.17))
        q = foot; p.grid(np.stack([np.c_[q[:, 0], np.full(len(q), y), q[:, 1]] for y in (0, .4)], 1)[:, ::-1], SM, sharp_u=(1,), lod=MID)
    with side(b, "NW", -1.17) as p:  # toward the tower and above the stair turrets
        face(p, [(2.5, 3.0), (14.4, 3.0), (14.4, 7.6), (2.5, 7.6)], BD, step=2.4)
        face(p, [(14.4, 2.17), (15.65, 2.17), (15.65, 7.6), (14.4, 7.6)], SC, -LEAN, holes=[[(14.62, 2.78), (15.50, 2.78), (15.50, 4.6), (14.62, 4.6)]]); wing(p, 14.95, 2.17, 2.17, -.3, .7, .28, y=0); seam(p, (14.4, 6.0), (15.65, 6.0)); face(p, [(15.25, .6), (15.65, .6), (15.65, 2.17), (15.25, 2.17)], BD, y=.02)
        with p.at(15.06, 0, 2.78, room=90, use="stair", floor=0) as q: q.put(Lights(.88, 1.82, [(-.36, .36)]).part(SM), 0, 0, 0)
        for x in (4.9, 10.3): drain(p, x, 7.58, 3.4)
    w = b.walls([(-15.65, -6.53), (16.0, -6.53)], 7.72, 4.9, BD, closed=False, name="B", shadow=False, collide=False); f = w[0]
    for x in (-13.15, -7.85): f.put(Lights(2.55, 1.42, even(2.55, 4, .1, .1), use="office"), x + 15.65, 6.18)
    with side(b, "SE", -6.53) as p:
        for x in (-15.5, -10.4, -4.9, .5, 5.87, 11.17): drain(p, x, 7.58, 5.2); [seam(p, (x + d, 5.3), (x + d, 7.58)) for d in (-1.2, 1.2) if -15.6 < x + d]


def tower(b):
    """The free-standing slab with the pierced cross, its reveals splayed to a slot at the back."""
    x0, t, z0, zs, r = -14.48, .31, -3.6, 16.51, 1.63; c = np.linspace(0, np.pi, 25)
    with b.at(x0, .28, 0, rot=-90) as p:
        out = np.r_[[(-r, z0), (r, z0)], np.c_[r * np.cos(c), zs + r * np.sin(c)]]
        def cross(wv, wh, z1, z2, zc, x1, x2, rr, n):
            """Outline with rounded ends, from the foot round to the left."""
            h = lambda cx, cz, a0, a1: np.c_[cx + rr * np.cos(np.linspace(a0, a1, n)), cz + rr * np.sin(np.linspace(a0, a1, n))]; q = np.pi / 2
            return np.r_[h(0, z1 + rr, -2 * q, 0), [(wv, zc - wh)], h(x2 - rr, zc, -q, q), [(wv, zc + wh)], h(0, z2 - rr, 0, 2 * q), [(-wv, zc + wh)], h(x1 + rr, zc, q, 3 * q), [(-wv, zc - wh)]]
        F, B = cross(.38, .37, 10.57, 17.75, 15.985, -1.20, 1.20, .37, 7), cross(.13, .13, 10.82, 17.48, 15.985, -.95, .95, .13, 7)
        G = Polygon(out, [F[::-1]])
        for s, half in ((-1, box(-9, -9, 0, 99)), (1, box(0, -9, 9, 99))):
            g = G.intersection(half); face(p, np.array(g.exterior.coords)[:-1], SC, s * (LEAN + 1)); g = Polygon(out, [B[::-1]]).intersection(half); face(p, np.array(g.exterior.coords)[:-1], SC, s * (LEAN + 1), y=t, back=True)
        for z in (15.95, 13.28, 10.55, 8.27, 5.95, 2.16, -1.95):
            if z > 15: [seam(p, a, d) for a, d in (((-r, z), (-1.2, z)), ((1.2, z), (r, z)))]
            elif z > 11: [seam(p, a, d) for a, d in (((-r, z), (-.37, z)), ((.37, z), (r, z)))]
            else: seam(p, (-r, z), (r, z))
        seam(p, (0, z0), (0, 10.57)); seam(p, (0, 17.75), (0, zs + r))
        n = len(F); i = np.arange(n + 1) % n; P = np.stack([np.c_[F[i, 0], np.zeros(n + 1), F[i, 1]], np.c_[B[i, 0], np.full(n + 1, t), B[i, 1]]], 1)
        d = F[(i[:-1] + 1) % n] - F[i[:-1]]; a = np.degrees(np.arctan2(d[:, 1], d[:, 0])); turn = np.abs((np.diff(np.r_[a[-1], a]) + 180) % 360 - 180); p.grid(P, SM, sharp_u=[j for j in range(1, n) if turn[j] > 40], lod=MID)
        e = out[1:]; p.grid(np.stack([np.c_[np.r_[e[:, 0], -r], np.full(len(e) + 1, y), np.r_[e[:, 1], z0]] for y in (0, t)], 1)[::-1], SM, sharp_u=(1, len(e) - 1), lod=MID)
        p.box(-r, r, 0, t, z0, 17.9, SC, skip="D", lod=FAR); p.collide_box(-r, r, 0, t, z0, 1); p.shadow_box(-r, r, 0, t, z0, 17.9)


def turrets(b):
    """Two stair turrets under quarter-round tiled caps between the tower and wing F."""
    for x0, x1, yc, a, h, z, seams in ((-14.15, -11.65, -.80, 2.94, 1.75, 6.02, (2.16,)), (-11.93, -5.3, .50, 2.86, 2.2, 2.92, (2.16,))):
        L = x1 - x0; y1 = yc + a - .11
        with b.at(x0, yc, z, rot=-90) as p: barrel(p, L, (a, h, .8), right=None, rake=(1, 0), ridge=False)
        with b.at(x0, yc, 0, rot=-90) as p:
            A = arc(a, h, .8, 10, -.10) * [-1, 1] + [0, z]; g = np.r_[[(0, -3.6), (0, z + h - .1)], A[::-1][1:], [(-a + .11, -3.6)]]; face(p, g, SC, -LEAN); [seam(p, (-a + .11, q), (0, q)) for q in seams]
        with side(b, "NW", y1) as p:
            if x0 < -13: face(p, [(-x1, -3.6), (-x0, -3.6), (-x0, z - .02), (-x1, z - .02)], BD); continue
            w = b.walls([(x1, y1), (x0, y1)], z - .04, -3.7, BD, closed=False, name="stair", shadow=False); f = w[0]
            for u in (.55, L - .5): f.put(SplitSlit(), u, -2.75, use="stair")
            drain(p, -(x0 + x1) / 2 + .05, z - .2, -3.3)
        b.collide_quad((x0, y1, -4), (x0, yc, -4), (x0, yc, 1), (x0, y1, 1))


class SplitSlit(Window):
    """Tall narrow window of the stairs, divided by a concrete panel half-way."""
    def __init__(self): super().__init__(.46, 5.2, div_z=[2.62], mat=OC, frame=.045, mullion=.40, depth=.15, reveal=SM, use="stair", lod2=False)
    def fill(self, p, mat): super().fill(p, mat); a = self.w / 2; p.box(-a, a, .06, .15, 2.42, 2.82, BD, skip="BLR", lod=MID)


# ================================================================ shared pieces of the ground floor
def split(g, step):
    """Pieces of a plan or wall polygon, cut along a grid of about `step` metres."""
    x0, z0, x1, z1 = g.bounds; X, Z = [np.linspace(a, c, max(1, round((c - a) / step)) + 1) for a, c in ((x0, x1), (z0, z1))]
    for i in range(len(X) - 1):
        for j in range(len(Z) - 1):
            q = g.intersection(box(X[i], Z[j], X[i + 1], Z[j + 1])); yield from (k for k in getattr(q, "geoms", [q]) if k.geom_type == "Polygon" and k.area > 1e-3)


def floor(b, g, z, mat=PV, *, step=1.7, col=True, lod=ALL, tint=None, hold=0.0):
    """Paving over a plan polygon at height z (a number or a function of x and y), with its collision. hold: thickness of the slab whose edge shows."""
    g = g if hasattr(g, "geom_type") else Polygon(g); h = z if callable(z) else lambda x, y: np.full(np.shape(x), float(z))
    rings = lambda q: [(r if Polygon(r).exterior.is_ccw == (k == 0) else r[::-1]) for k, r in enumerate([np.array(q.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in q.interiors])]; up = lambda r: np.c_[r, h(r[:, 0], r[:, 1])]
    for l in lod:
        for q in split(g.simplify((0, .03, .2)[l]), step if l == 0 else 1e9): R = rings(q); b.poly(up(R[0]), mat, holes=[up(r) for r in R[1:]], uv=np.vstack(R), tint=tint, lod=(l,))
    for q in getattr(g, "geoms", [g]):
        R = rings(q)
        if col: S = rings(q.simplify(.03)); b.collide(np.vstack([up(r) for r in S]), earcut2(S))
        if hold:
            for r in R: c = np.roll(r, -1, 0); [b.quad((*p, u - hold), (*w, v - hold), (*w, v), (*p, u), mat, tint=tint, lod=MID) for p, w, u, v in zip(r, c, h(r[:, 0], r[:, 1]), h(c[:, 0], c[:, 1]))]


def boards(p, L, sec, z, *, y0=0.0, ribs=(), ledge=.30, drop=.14, w=.13, d=.20):
    """Boarded barrel ceiling seen from below, its axis along y from y0 to L, springing at z; ribs: stations of the glued arches; ledge: width of the smooth ledge along both springings."""
    a = sec[0]; Y = lambda l: np.linspace(y0, L, max(1, round((L - y0) / 2.4)) + 1 if l == 0 else 2)
    for l, n in ((0, 7), (1, 4), (2, 2)):
        Q = bow(*sec, n) + [0, z]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; P, uv = (np.stack([f(y) for y in Y(l)], 1) for f in (lambda y: np.c_[Q[:, 0], np.full(len(Q), y), Q[:, 1]], lambda y: np.c_[s, np.full(len(Q), y)])); p.grid(P, WD, uv=uv, lod=(l,))
    for y in ribs:
        for l, n in ((0, 7), (1, 4)):
            O, I = bow(*sec, n, .02) + [0, z], bow(*sec, n, -d) + [0, z]; at = lambda q, e: np.c_[q[:, 0], np.full(len(q), y + e), q[:, 1]]; kw = dict(tint=104, lod=(l,))
            p.grid(np.stack([at(I, -w / 2), at(I, w / 2)], 1), "wood_door", **kw)
            if l == 0: p.grid(np.stack([at(O, -w / 2), at(I, -w / 2)], 1), "wood_door", **kw); p.grid(np.stack([at(I, w / 2), at(O, w / 2)], 1), "wood_door", **kw)
        for s in (-1, 1): p.box(s * (a - d), s * (a + .02), y - w / 2, y + w / 2, z - drop - .07, z, "wood_door", tint=104, lod=FINE, skip="T")
    if ledge:
        e = [y0] + sorted(ribs) + [L]
        for s in (-1, 1): [p.box(s * (a - .16), s * (a + ledge - .16), c + w / 2 * (k > 0), f - w / 2 * (k < len(e) - 2), z - drop, z, SM, tint=140, lod=FINE) for k, (c, f) in enumerate(zip(e[:-1], e[1:])) if f - c > .2]; p.box(s * (a - .16), s * (a + ledge - .16), y0, L, z - drop, z, SM, tint=140, lod=(1,), skip="TFB")


def hoop(p, O, I, d, mat=SM, *, lod=MID, back=False):
    """End ring of a vault: O its outer line, I its inner one, both (x, z) from the right foot over the crown to the left foot with the same number of points; d deep."""
    at = lambda q, y: np.c_[q[:, 0], np.full(len(q), y), q[:, 1]]
    for l in lod:
        k = slice(None, None, 1 if l == 0 or len(O) < 12 else 2); o, i = O[k], I[k]
        p.grid(np.stack([at(o, 0), at(i, 0)], 1), mat, lod=(l,)); p.grid(np.stack([at(i, 0), at(i, d)], 1), mat, lod=(l,)); p.grid(np.stack([at(o, d), at(o, 0)], 1), mat, lod=(l,))
        if back: p.grid(np.stack([at(i, d), at(o, d)], 1), mat, lod=(l,))
    for s, e in ((1, 0), (-1, -1)): (a, z), (c, _) = O[e], I[e]; q = [(c, 0, z), (a, 0, z), (a, d, z), (c, d, z)]; p.poly((q if s > 0 else [q[1], q[0], q[3], q[2]])[::-1], mat, lod=lod)


def legs(q, z):
    """Lengthen an arch by straight legs down to z."""
    return np.r_[[(q[0, 0], z)], q, [(q[-1, 0], z)]]


def post(b, x, y, z0, z1, r=.16, *, n=(16, 7, 0), col=True):
    """Plain round concrete column, z0 to z1; a level joint near its foot as on the photographs."""
    with b.at(x, y, z0) as p: p.column(r, z1 - z0, "plain", SM, n=n, collide=col)


def beam(b, x0, x1, y0, y1, z0, z1, mat=BD, skip="", **kw): b.box(x0, x1, y0, y1, z0, z1, mat, skip=skip, lod=kw.pop("lod", MID), **kw)


# ================================================================ wing A and the loggia along it
def a_wing(b):
    """A, the long south-east vault. Its south-west end spans the passage to the back door of Convocation Hall."""
    with b.at(-35.2, -9.07, 4.75, rot=-90) as p: barrel(p, 53.2, ARCH)
    foot = bow(2.30, .85, .58, 7)[::-1] + [0, .65]; top = bow(*ARCH, 12, -.10) + [0, 4.75]; ring = np.r_[[(-2.74, .65)], foot, [(2.76, .65)], top]
    with b.at(-35.2, -9.07, 0, rot=-90) as p:
        for zone, f in ((box(-9, 2.15, 9, 99), lambda q: fan(p, q, 0)), (box(-9, -9, 9, 2.15), lambda q: face(p, q, BD))): f(np.array(Polygon(ring).intersection(zone).exterior.coords)[:-1])
        seam(p, (-2.74, 2.15), (2.76, 2.15)); q = np.r_[[(-2.74, .65)], foot, [(2.76, .65)]]; p.grid(np.stack([np.c_[q[:, 0], np.full(len(q), y), q[:, 1]] for y in (0, .36)], 1)[::-1], SM, sharp_u=(1, len(q) - 2), lod=MID)
        boards(p, 4.8, (2.24, .70, .5), .95, y0=.36, ribs=(2.4,))
    with side(b, "SW", -30.4) as p: fan(p, [(6.33, -2.4), (11.83, -2.4), (11.83, 1.75), (6.33, 1.75)], 9.07); b.collide_quad((-30.4, -6.33, -2.4), (-30.4, -11.83, -2.4), (-30.4, -11.83, 1), (-30.4, -6.33, 1))
    for y0, y1 in ((-6.70, -6.33), (-11.83, -11.46)): beam(b, -34.95, -30.4, y0, y1, .60, .96, skip="LR")
    # ---- the side above the loggia: three-light windows between tooled panels
    w = b.walls([(-15.65, -6.33), (-35.2, -6.33)], 4.70, .60, BD, closed=False, name="A plaza", shadow=False, collide=False); f = w[0]; u = lambda x: -15.65 - x
    for x0, x1, n in ((-15.85, -18.10, 3), (-20.50, -22.80, 3), (-25.30, -27.50, 3), (-30.10, -32.90, 4)): f.put(Lights(x0 - x1, 1.50, even(x0 - x1, n, .16, .08, .065), use="office" if x1 < -30 else "lobby"), u((x0 + x1) / 2), 3.10)
    with side(b, "NW", -6.33) as p:
        for a, m, c in ((-18.10, -19.30, -20.50), (-22.80, -24.05, -25.30), (-27.50, -28.75, -30.10), (-32.90, -34.10, -34.72)):
            for s, q in ((-1, (-a, -m)), (1, (-m, -c))): face(p, [(q[0], 2.0), (q[1], 2.0), (q[1], 4.56), (q[0], 4.56)], SC, s * LEAN, y=-.02, lod=MID)
            drain(p, -m, 4.56, 1.9, y=-.11)


def loggia(b):
    """L, the low vault on round columns along wing A, with the round-headed main door of the chapel at its end."""
    sec, zf = (1.42, .66, .5), -1.83
    with b.at(-35.9, -4.38, 0, rot=-90) as p:  # you stand at its open end: right is wing A, left the plaza
        with p.at(0, 0, 1.73) as q: barrel(q, 20.2, LOGGIA)
        with p.at(0, -.03, 0) as q: hoop(q, legs(bow(1.77, .70, .48, 8) + [0, 1.72], 1.10), legs(bow(1.49, .62, .42, 8) + [0, 1.58], 1.10), .46)
        boards(p, 15.0, sec, 1.55, y0=.43, ribs=[.62 + 2.45 * k for k in range(6)])
        p.box(-1.72, -1.235, .43, 20.25, 1.07, 1.53, BD, lod=MID, skip="B"); p.box(-1.72, -1.235, 0, 20.25, 1.07, 1.53, BD, lod=FAR, skip="B"); p.box(1.235, 1.95, .43, 15.0, 1.08, 1.41, BD, lod=MID, skip="BR")
        p.poly([(1.72, .0, 1.74), (1.95, .0, 1.74), (1.95, .0, 2.12)], "zinc_panel", lod=MID)  # flashing where the tiles meet wing A
    with side(b, "NW", -2.66) as p:
        for x in (-34.3, -29.0, -24.3, -19.3):
            free = x < -20; wing(p, -x, 1.50, 1.50, .62, .52, .28, y=-.03, t=.50 if free else .10, gap=.075, back=free); drain(p, -x, 1.60, zf - .25, y=-.0, kink=[(1.05, 0, .20)], head=False, r=.062)
    for x in (-34.3, -29.0, -24.3):
        post(b, x, -2.75, zf - .3, .64); post(b, x, -5.90, zf - .3, .66)
        with side(b, "NW", -5.6) as p: wing(p, -x, 1.40, 1.40, .64, .51, .25, y=-.02, t=.62, back=False); seam(p, (-x, .64), (-x, 1.40), y=-.026, w=.010)
    # ---- the wall behind it
    w = b.walls([(-20.9, -6.33), (-30.4, -6.33)], 1.75, -2.5, BD, closed=False, name="loggia back", shadow=False)
    with side(b, "NW", -6.33) as p:
        for u in (24.10, 28.80):
            wing(p, u, 1.20, 1.20, -.25, .76, .33, y=-.018, t=.018)
            for s in (-1, 1): p.mbar(u + s * .33, -.25, u + s * .76, 1.20, .05, -.045, 0, SM, lod=MID)
            p.pipe([(u, -.12, 1.10), (u, -.12, -.12)], .055, "paint_grey", n=(10, 5, 0)); p.pipe([(u, -.12, .52), (u, -.12, .40)], .072, "paint_black", n=(10, 0, 0))
            with p.at(u, 0, zf - .2) as q: q.column(.17, 2.03, "plain", SM, n=(14, 6, 0), half=True, collide=False)
        for u in (25.30, 27.60, 30.10): seam(p, (u, zf), (u, 1.08), w=.016)
        for a, c in ((20.9, 23.4), (24.85, 28.1), (29.5, 30.4)): seam(p, (a, .62), (c, .62), w=.010)
        p.box(25.92, 27.80, -.006, 0, -.09, .29, SM, skip="B", bevel=0, lod=MID)
        for x0, x1 in ((25.98, 26.88), (26.95, 27.36), (27.42, 27.76)):  # clear plates on studs
            p.box(x0, x1, -.052, -.044, -.05, .25, "concrete_white", tint=132, bevel=0, lod=FINE)
            for x in (x0 + .06, x1 - .06): [p.disc(x, -.052, z, .017, .014, "aluminium") for z in (.0, .20)]
        with p.at(26.43, 0, .07) as q: q.letters("WILLIAM R. CANNON CHAPEL", .055, "sign_dark", y=-.056, width=.72)
    # ---- the closed bay: vestibule, and the dark hollow under the gable of wing B
    b.walls([(-15.65, -2.92), (-20.9, -2.92)], 1.10, -3.2, BD, closed=False, name="vestibule", shadow=False)
    b.walls([(-14.3, -1.1), (-14.3, -2.92)], 1.6, -3.2, BD, closed=False, name="hollow", shadow=False); b.poly([(-15.6, -2.92, 1.46), (-14.3, -2.92, 1.46), (-14.3, -1.0, 1.46), (-15.6, -1.0, 1.46)][::-1], BD, lod=MID)
    door(b, sec, zf)
    b.note("Cannon Chapel: under the gable of wing B, behind the bed, a plain wall 1.3 m back is assumed; the photographs show only shade there.")


class Flush(Leaf):
    """Plain wooden door leaf: one flat board with the hardware on it."""
    def __init__(self, **kw): super().__init__("p", (), **{"stile": .11, "kick": .2, "plate": False, "closer": False, **kw})
    def fine(self, p, x0, x1, z0, z1, y, c):
        for a, d in zip(np.linspace(z0, z1, 4)[:-1], np.linspace(z0, z1, 4)[1:]): p.quad((x0, y, a), (x1, y, a), (x1, y, d), (x0, y, d), c.mat, lod=FINE)
        s = 1 if self.hand == "right" else -1; hx = (x1 if s > 0 else x0) - s * .10; p.box(hx - .045, hx + .045, y - .012, y, z0 + .86, z0 + 1.30, "sign_dark", skip="B", lod=FINE)
        p.pipe([(hx, y - .01, z0 + .93), (hx, y - .07, z0 + .93), (hx, y - .07, z0 + 1.23), (hx, y - .01, z0 + 1.23)], .013, "sign_dark", n=(6,), caps=False, lod=FINE); self._hardware(p, x0, x1, z0, z1, y, c, hx)


def door(b, sec, zf):
    """The main door at the end of the loggia: two plain leaves under a wooden half round, glass in ochre frames round it, up to the boarded vault."""
    with b.at(-20.9, -4.38, 0, rot=-90) as p:
        r, zs, y = .945, .64, .06; t = np.linspace(0, np.pi, 17); arch = np.c_[r * np.cos(t), zs + r * np.sin(t)]; vault = bow(*sec, 8) + [0, 1.55]
        glass = Polygon(np.r_[[(1.36, zf + .15)], vault[(np.abs(vault[:, 0]) < 1.36)], [(-1.36, zf + .15)]]).difference(Polygon(np.r_[[(r, zf)], arch, [(-r, zf)]]))
        for g in getattr(glass, "geoms", [glass]):
            for q in (box(-9, -9, 0, 9), box(0, -9, 9, 9)):
                h = g.intersection(q)
                with p.at(use="lobby", room=57, floor=zf) as p: [p.pane(np.array(k.exterior.coords)[:-1][::1 if k.exterior.is_ccw else -1], y + .03, "glass_window", lod=MID, k=k.centroid.x) for k in getattr(h, "geoms", [h]) if k.geom_type == "Polygon"]
        face(p, np.r_[[(r - .03, zs), ], arch[1:-1] * [.97, 1] , [(-r + .03, zs)]], "wood_door", y=y + .01, step=0, lod=MID)
        p.marc(0, zs, r, .07, 0, 180, y - .04, y + .06, OC, n=18, lod=MID)
        for s in (-1, 1): p.mbar(s * r, zf, s * r, zs, .07, y - .04, y + .06, OC, lod=MID); p.mbar(s * 1.34, zf, s * 1.34, 1.72, .06, y - .04, y + .06, OC, lod=MID); p.box(s * .98, s * 1.37, y - .05, y + .08, zf - .1, zf + .15, SM, lod=MID)
        p.mbar(0, zs + r, 0, 2.2, .06, y - .03, y + .06, OC, lod=MID)
        p.box(1.36, 1.96, -.02, .30, zf - .7, 1.35, BD, lod=MID, skip="TD")  # wall between the door and wing A
        d = Door(1.83, zs - zf, leaves=2, frame=.012, depth=.02, mat="wood_door", use="lobby", button=True); d.lights[(0, 0)] = Leaves(2, Flush(), "rl")
        with p.at(0, y - .02, zf) as q: q.put(d.part(OC))


# ================================================================ the platform in front of the loggia: steps, round walls, rails
def brick_wall(b, path, top, *, t=.40, foot=-3.5, foot2=None, closed=False):
    """Brick wall round a planter or along the steps, following a smooth plan path (its centre line, the visible side to the right), with a rim of standing bricks. foot2: foot on the other side."""
    q = np.asarray(path, float); n = len(q); zt = np.broadcast_to(np.asarray(top, float), n).astype(float); g = np.gradient(q, axis=0); g = (np.roll(q, -1, 0) - np.roll(q, 1, 0)) if closed else g; g /= np.linalg.norm(g, axis=1)[:, None]; N = np.c_[g[:, 1], -g[:, 0]]
    if closed: q, zt, N = (np.r_[a, a[:1]] for a in (q, zt, N))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; rim = .20
    for l, k in ((0, 1), (1, 3), (2, 8)):
        i = np.unique(np.r_[np.arange(0, len(q), k), len(q) - 1]); Q, Z, M, S = q[i], zt[i], N[i], s[i]
        for sg, f in ((1, foot), (-1, foot if foot2 is None else foot2)):
            E = Q + M * sg * t / 2; o = 1 if sg > 0 else -1; S2 = S * (1 + 0 * sg)
            for z0, z1, w in ((np.full(len(Z), float(f)), Z - rim, 0), (Z - rim, Z, 1)):
                P = np.stack([np.c_[E, z0], np.c_[E, z1]], 1); uv = np.stack([np.c_[S2, z0], np.c_[S2, z1]], 1) if not w else np.stack([np.c_[np.zeros(len(S2)), S2], np.c_[np.full(len(S2), .2), S2]], 1); p = P[::o], uv[::o]; b.grid(p[0], "brick_red", uv=p[1], lod=(l,))
        a, c = Q + M * t / 2, Q - M * t / 2; b.grid(np.stack([np.c_[a, Z], np.c_[c, Z]], 1), "brick_red", uv=np.stack([np.c_[np.full(len(S), .2), S], np.c_[np.full(len(S), .2 + t), S]], 1), lod=(l,))
        if not closed:
            for j, sg in ((0, 1), (-1, -1)): e = [(*c[j], foot), (*a[j], foot), (*a[j], Z[j]), (*c[j], Z[j])]; b.poly(e[::sg], "brick_red", lod=(l,))
    i = np.unique(np.r_[np.arange(0, len(q), 3), len(q) - 1]); a, c, Z = q[i] + N[i] * t / 2, q[i] - N[i] * t / 2, zt[i]
    for j in range(len(i) - 1):
        for A, B in ((a[j], a[j + 1]), (c[j + 1], c[j])): b.collide_quad((*A, foot), (*B, foot), (*B, Z[j]), (*A, Z[j]))
        b.collide_quad((*a[j], Z[j]), (*a[j + 1], Z[j + 1]), (*c[j + 1], Z[j + 1]), (*c[j], Z[j]))


def loop_rail(b, foot, posts, *, mat="paint_grey", h=.90, low=.36, end=.22, r=.021, tint=None):
    """Double pipe rail whose two pipes run into each other in a loop at both ends. foot: the line on the steps, (x, y, z); posts: stations along it in plan metres."""
    q = np.asarray(foot, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]; e = lambda a, c: (a - c) * [1, 1, 0] / np.hypot(*(a - c)[:2]); e0, e1 = e(q[0], q[1]), e(q[-1], q[-2]); m = (h + h - low) / 2; k = low / 2; t = np.linspace(np.pi / 2, -np.pi / 2, 6)
    turn = lambda p, d: [p + d * (end + k * np.cos(a)) + [0, 0, m + k * np.sin(a)] for a in t]; up = q + [0, 0, h]; dn = q + [0, 0, h - low]; b.pipe(np.array([*up, *turn(q[-1], e1), *dn[::-1], *turn(q[0], e0)[::-1]]), r, mat, n=(7, 0, 0), closed=True); b.pipe(up, r, mat, n=(0, 3, 0), caps=False)
    for u in posts: p = np.array([np.interp(u, s, q[:, k]) for k in range(3)]); b.pipe([p - [0, 0, .06], p + [0, 0, h]], r, mat, n=(7, 0, 0), caps=False)
    for a, c in zip(q[:-1], q[1:]): b.collide([a, c, c + [0, 0, h], a + [0, 0, h]], [[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]])


def flight(b, bands, z0, rise, foot, *, mat="step_concrete"):
    """Broad outside steps: bands = plan polygons of the treads from the top down, the first at z0."""
    for k, g in enumerate(bands):
        z = z0 - rise * k; g = g if hasattr(g, "geom_type") else Polygon(g)
        for l in ALL:
            for q in split(g, 2.4 if l == 0 else 1e9): r = np.array(q.exterior.coords)[:-1]; r = r if q.exterior.is_ccw else r[::-1]; b.poly(np.c_[r, np.full(len(r), z)], mat, lod=(l,))
        for q in getattr(g, "geoms", [g]):
            r = np.array(q.exterior.coords)[:-1]; r = r if q.exterior.is_ccw else r[::-1]
            for a, c in zip(r, np.roll(r, -1, 0)): b.quad((*a, z - rise - (.0 if k < len(bands) - 1 else foot)), (*c, z - rise - (.0 if k < len(bands) - 1 else foot)), (*c, z), (*a, z), mat, tint=120, lod=MID)


def platform(b):
    """Brick floor of the loggia, the two broad flights down to the plaza, the south-west steps and the three round brick walls. All heights from the 2018 lidar, a few centimetres exact."""
    zf, zl, X0 = -1.83, -2.50, -40.49; c1, c2 = (-20.95, 2.40), (-42.55, -.30); disc = lambda c, r: Point(c).buffer(r, quad_segs=16)
    up, lo = [(-1.76, -22.0), (-1.39, -21.8), (-1.02, -21.5), (-.65, -21.0), (-.28, -20.4)], [(1.95, -24.9), (2.41, -24.65), (2.87, -24.4), (3.33, -24.1)]; p2, p1 = disc(c2, 2.9), disc(c1, 3.35)
    cut = lambda g: g.difference(p2)
    flight(b, [cut(box(-43.4, y - .36, x, y)) for y, x in up], zf, .134, .3); flight(b, [cut(box(-44.0, y - .45, x, y)) for y, x in lo], zl, .14, .5)
    flight(b, [cut(box(X0 - .38 * k, -6.32, X0 - .38 * (k - 1), -1.9)) for k in range(8)], zf, .1325, .5)
    floor(b, cut(unary_union([box(X0 + .38, -6.33, -20.9, -2.12), box(-35.6, -13.0, -30.4, -6.33)])), zf); floor(b, box(-22.2, -2.92, -20.9, -2.12), zf)
    floor(b, cut(unary_union([box(-43.4, -.28, -20.4, 1.50), p1.intersection(box(-25, -.28, -15, 6))])), zl)
    for y0, z0, y1, z1, xa, xb in ((-1.90, zf, .0, zl, -41.0, -20.6), (1.80, zl, 3.75, -3.08, -43.3, -24.3)): b.collide_quad((xb, y0, z0), (xb, y1, z1), (xa, y1, z1), (xa, y0, z0))
    b.collide_quad((X0 + .15, -6.32, zf), (X0 + .15, -3.2, zf), (-43.45, -3.2, -2.92), (-43.45, -6.32, -2.92))
    ring = lambda c, r, a0, a1, n: np.c_[c[0] + r * np.cos(np.radians(np.linspace(a0, a1, n))), c[1] + r * np.sin(np.radians(np.linspace(a0, a1, n)))]
    a = np.linspace(-112, 186, 40); brick_wall(b, ring(c1, 3.35, -112, 186, 40), np.interp(a, [-112, -95, -70, 186], [-1.90, -2.0, -2.25, -2.25])); brick_wall(b, ring(c2, 2.90, 0, 351, 40), -2.25, closed=True)
    q = np.array([(-40.3, -6.5), (-42.0, -6.5), (-43.6, -6.5), (-45.0, -6.52), (-46.25, -6.86), (-47.1, -7.33), (-47.66, -8.02), (-48.12, -8.7), (-48.42, -9.2)]); brick_wall(b, q[::-1], np.array([-1.75, -1.90, -2.07, -2.17, -2.25, -2.25, -2.34, -2.42, -2.44])[::-1])
    with b.at(-48.45, -9.25, 0, rot=60) as p: p.box(-.28, .28, -.28, .28, -3.4, -2.36, "brick_red", collide=True)
    # ---- rails: grey ones on the broad steps, white ones round the planter
    for x in (-28.5, -34.1): loop_rail(b, [(x, -2.4, zf), (x, -1.76, zf), (x, .09, zl), (x, 1.95, zl), (x, 3.75, -3.06), (x, 3.9, -3.06)], (0, 1.4, 2.5, 4.0, 6.2))
    loop_rail(b, [(-23.6, -2.4, zf), (-23.6, -1.76, zf), (-23.6, .1, zl)], (0, 1.4, 2.45))
    r = 3.34; g = lambda a: (c2[0] + r * np.cos(np.radians(a)), c2[1] + r * np.sin(np.radians(a)))
    loop_rail(b, [(*g(t), z) for t, z in ((82, -3.06), (72, -2.92), (62, -2.72), (54, -2.55), (44, zl), (20, zl), (4, zl), (-6, -2.36), (-16, -2.10), (-26, zf), (-45, zf), (-54, zf), (-60, -1.96), (-68, -2.23), (-76, -2.49), (-84, -2.75), (-92, -2.92))], (.15, 1.6, 3.4, 5.0, 6.5, 8.0, 9.8), mat="paint_white")
    loop_rail(b, [(-40.1, -6.1, zf), (-40.5, -6.1, zf), (-43.3, -6.1, -2.92)], (.1, 1.7, 3.1), mat="paint_white")


# ================================================================ the south-east side of wing A and the terrace in front of it
ZT = -1.82                                              # brick terrace, 2018 lidar
MODS = (16.50, 11.20, 5.85, .50, -4.85, -9.80, -14.70, -19.60, -24.40, -29.30, -34.30)  # module lines of the south-east side: flared piers with a downpipe each


class Leaves(Light):
    """n plain leaves next to each other: flat wood, or glass in a wooden frame with long pulls."""
    def __init__(self, n, leaf, hinge="rl"): self.n, self.leaf, self.hinge = n, leaf, hinge
    def _each(self, x0, x1): X = np.linspace(x0, x1, self.n + 1); return [(k, a + .004, c - .004) for k, (a, c) in enumerate(zip(X[:-1], X[1:]))]
    def bars(self, w, h, c): return w * h * .45
    def fine(self, p, x0, x1, z0, z1, y, c):
        for k, a, e in self._each(x0, x1): self.leaf.hand = "right" if self.hinge[k % len(self.hinge)] == "r" else "left"; self.leaf.fine(p, a, e, z0 + .01, z1, y, c)
    def coarse(self, p, x0, x1, z0, z1, y, c):
        for k, a, e in self._each(x0, x1): self.leaf.coarse(p, a, e, z0, z1, y, c)


def garden_side(b):
    """Upper windows between the flared piers; below them glass doors to the terrace in the north-east, a strip window over a blank wall in the south-west."""
    zg, zs, zh = 4.56, 2.87, .75; mid = [(a + c) / 2 for a, c in zip(MODS[:-1], MODS[1:])]; half = lambda c: (min(abs(c - m) for m in MODS) * 2 - 2.62) / 2
    w = b.walls([(-35.2, -11.83), (18.0, -11.83)], 4.70, zh, BD, closed=False, name="A garden", shadow=False, collide=False); f = w[0]
    for c in mid: f.put(Lights(2.62, 1.69, even(2.62, 4, .15, .07, .075), use="classroom" if c > 0 else "office"), c + 35.2, zs)
    b.quad((-35.2, -11.83, zh), (-35.2, -11.40, zh), (18.0, -11.40, zh), (18.0, -11.83, zh), SM, lod=MID)
    lo = b.walls([(-30.4, -11.55), (17.95, -11.55)], zh + .02, [-2.6], BD, closed=False, name="A foot", shadow=False)[0]; u = lambda x: x + 30.4
    glass = dict(mat="wood_door", depth=.04, reveal=SM, use="lobby")
    for c in mid[:3]:
        d = Door(2.80, zh - ZT, leaves=3, frame=.05, **glass); d.lights[(0, 0)] = Leaves(3, Leaf("g", (), stile=.10, kick=.16, handle="long", hmat="aluminium"), "rlr"); lo.put(d, u(c), ZT)
        for s in (-1, 1): lo.put(Window(.90, zh - ZT - .10, Fixed(1, 1, 0), frame=.05, mat=OC, depth=.04, reveal=SM, use="lobby"), u(c + s * 1.88), ZT + .10)
    for c in mid[3:9]: lo.put(Lights(4.20, .64, even(4.20, 5, .06, .06, .07), depth=.05, use="office", lod2=False), u(c), zh - .66)
    with side(b, "SE", -11.83) as p:
        for k, x in enumerate(MODS):
            w0 = {0: 1.30, 10: .88}.get(k, 1.365 if k < 3 else 1.25 if k == 3 else 1.14); foot = ZT - .1 if k < 4 else -1.75; wing(p, x, zg, zs, -.30, w0, .30, y=-.03, t=.33, seams=(zs, 2.22)); drain(p, x, zg + .02, foot, y=-.12, kink=[(.62, 0, .27)])
            with p.at(x, .06, -2.8) as q: p.column(.28, 2.8 + .45, "plain", SM, n=(16, 7, 0), half=k < 10)
            if k < 3:
                for s in (-1, 1): p.mbar(x + s * .34, -.30, x + s * (.34 + (w0 - .30) * 1.05 / 3.17), zh, .06, .20, .28, OC, lod=MID)  # the ochre frame follows the slanting edge of the pier
        for c, a in zip(mid, zip(MODS[:-1], MODS[1:])): [seam(p, (a[1] + half(c), z), (a[0] - half(c), z)) for z in (zs - .012, 2.22)]
        for c in mid[3:9]: [seam(p, (c + d, -1.7), (c + d, .06), y=.274, w=.014) for d in (-1.25, 1.25)]
    # ---- terrace: brick floor, garden wall, four planter boxes round the piers; kerbed wells round the next four
    path = np.array([(.92, -11.95), (1.0, -13.0), (1.32, -14.0), (1.9, -14.9), (2.7, -15.62), (3.7, -16.05), (4.8, -16.15), (21.7, -16.15)]); b.garden_wall(path, [-1.2] * len(path), BD, thick=.32, coping=.12, coping_mat=SM, over=.0, base=-2.6)
    floor(b, Polygon(np.r_[path, [(21.9, -16.15), (21.9, -10.30), (17.95, -10.30), (17.95, -11.55), (.9, -11.55)]]), ZT)
    for k, x in enumerate(MODS[:8]):
        if k < 4: ring = [(x - 1.30, -11.6), (x - 1.30, -12.25), (x - .78, -13.05), (x + .78, -13.05), (x + 1.30, -12.25), (x + 1.30, -11.6)]; zt, zb, t = ZT + .62, ZT - .15, .17
        else: ring = [(x - 1.35, -11.6), (x - 1.35, -12.95), (x + 1.35, -12.95), (x + 1.35, -11.6)]; zt, zb, t = -1.20, -1.95, .16
        g = Polygon(ring); g = g if g.exterior.is_ccw else Polygon(ring[::-1]); inner = g.buffer(-t, join_style=2); q = Polygon(np.array(g.exterior.coords)[:-1], [np.array(inner.exterior.coords)[:-1]]); ob = np.array(g.exterior.coords)[:-1]
        b.extrude(ob, zb, zt - .11, BD, top=False, lod=MID); b.extrude(ob, zt - .10, zt, SM, holes=[np.array(inner.exterior.coords)[:-1][::-1]], lod=MID, bevel=0); b.extrude(ob, zb, zt, SM, lod=FAR)
        ib = np.array(inner.exterior.coords)[:-1]; ib = ib if inner.exterior.is_ccw else ib[::-1]; zi = ZT + .02 if k < 4 else zt - .06; b.poly(np.c_[ib, np.full(len(ib), zi)], "louver", tint=95 if k < 4 else 110, lod=MID)
        if k < 4: [b.quad((*c, zi), (*a, zi), (*a, zt - .10), (*c, zt - .10), SM, tint=112, lod=FINE) for a, c in zip(ib, np.roll(ib, -1, 0))]
        P = np.c_[ob, np.full(len(ob), zt)]; Q = np.c_[ob, np.full(len(ob), zb)]; n = len(ob); i = np.arange(n); j = (i + 1) % n; b.collide(np.r_[Q, P], np.r_[np.c_[i, j, j + n], np.c_[i, j + n, i + n]]); b.collide(P, earcut2([ob]))
        if k < 4:
            pts = [(x - 1.21, -11.65, zt), (x - 1.21, -12.22, zt), (x - .74, -12.96, zt), (x + .74, -12.96, zt), (x + 1.21, -12.22, zt), (x + 1.21, -11.65, zt)]
            with b.at(lod=FINE) as t: t.handrail(pts, h=.44, r=.024, mat="paint_white", rails=2, posts=[0, .57, 1.45, 2.93, 3.8, 4.4])
            b.pipe([(u, v, w + .42) for u, v, w in pts[1:-1]], .03, "paint_white", n=(0, 3), caps=False, lod=(1,))
    b.note("Cannon Chapel: the strip windows and wells of the south-east side are measured on one photograph of the bay by the passage; the bays behind the trees continue the scheme.")


# ================================================================ the north-east side: E with its porch, the ramp
def e_wing(b):
    """E, the vault across the north-east ends of A, B and D: a closed band on flared piers, and the porch over the ramp."""
    X, X2 = 21.72, 20.75; zg = 9.34
    with b.at(18.85, -14.05, 9.48) as p:
        barrel(p, 22.25, ARCH, left=(0, 12.75)); O = legs(bow(2.80, 1.42, .82, 9), 8.95 - 9.48); I = legs(bow(2.43, 1.17, .72, 9) + [0, 0], 8.95 - 9.48)
        with p.at(0, -.02, 0) as q: hoop(q, O, I, .52)
        boards(p, 5.91, (2.36, 1.08, .68), .02, y0=.5, ribs=(.62, 2.85, 5.3), ledge=.0, d=.22, w=.15)
    for x0, x1 in ((15.98, 16.42), (21.28, X)): beam(b, x0, x1, -13.54, -8.14, 8.95, 9.50, skip="FB"); b.box(x0, x1, -14.05, -8.14, 8.95, 9.5, BD, lod=FAR)
    for s, c, u in (("NE", X, -12.62), ("SW", 15.98, 12.62)):
        with side(b, s, c) as p:
            wing(p, u, zg, 8.95, 6.70, .95, .30, y=-.03, t=.40, back=True); drain(p, u, zg + .02, -2.4 if s == "NE" else ZT, y=-.12, kink=[(7.40, 0, .10)])
    for x in (21.45, 16.27): post(b, x, -12.62, -3.2, 6.72, .29)
    # ---- chevron wall at the back of the porch, with the name of the building
    with side(b, "SE", -8.14) as p:
        top = bow(2.36, 1.08, .68, 10) + [18.85, 9.50]; fan(p, np.r_[[(16.05, 4.5), (X, 4.5)], [(X, 9.0), (21.21, 9.0)], top, [(16.49, 9.0), (16.05, 9.0)]], 18.88, seams=(9.39, 4.62))
        for t, z in (("WILLIAM R. CANNON", 7.0), ("CHAPEL", 6.62)):
            with p.at(18.95, 0, z) as q: q.letters(t, .26, "bronze_dark", width=2.9 if z == 7.0 else None, raised=.03)
    # ---- the closed band
    w = b.walls([(X, -8.14), (X, 8.2)], zg + .1, 4.57, BD, closed=False, name="E band", shadow=False, collide=False)
    with side(b, "NE", X) as p:
        for u, a in ((-6.50, 1.30), (-1.30, 1.24)):
            wing(p, u, zg, 4.57, 2.06, a, .30, y=-.03, t=.42, seams=(4.87, 4.57)); drain(p, u, zg + .02, -3.4 if u > -3 else -2.7, y=-.12, kink=[(2.70, 0, .22)])
        for a, c in ((-8.14, -7.8), (-5.2, -2.54), (-.06, 8.2)): seam(p, (a, 4.87), (c, 4.87))
        for u in (2.7, 5.4): seam(p, (u, 4.57), (u, zg))
    for y in (-6.50, -1.30): post(b, 21.42, y, -3.9, 2.20, .29)
    b.quad((X2 - .1, -8.14, 4.57), (X2 - .1, 8.2, 4.57), (X, 8.2, 4.57), (X, -8.14, 4.57), SM, lod=MID)
    # ---- the wall below it: closed in the south-east, open over the passage
    b.walls([(X2, -10.30), (X2, -.40)], 4.60, -4.0, BD, closed=False, name="E foot", shadow=False)
    with side(b, "NE", X2) as p:
        face(p, [(-.40, .56), (8.2, .56), (8.2, 4.60), (-.40, 4.60)], BD); seam(p, (-10.3, 2.06), (8.2, 2.06)); seam(p, (-3.9, -3.6), (-3.9, 4.57)); seam(p, (3.6, .56), (3.6, 4.57))
        c = bow(*ARCH, 12, -.10) + [-7.44, 4.53]; c = c[c[:, 0] <= -7.40]; face(p, np.r_[[(-10.30, 4.58), (-7.42, 4.58)], c], BD)
    b.quad((X2 - .45, -.4, .56), (X2 - .45, 8.2, .56), (X2, 8.2, .56), (X2, -.4, .56), SM, lod=MID)
    # ---- toward wing A and over its roof
    with side(b, "SW", 16.0) as p: face(p, [(1.2, 4.4), (8.14, 4.4), (8.14, 9.42), (1.2, 9.42)], BD)
    with b.at(18.0, -9.07, 0, rot=90) as p: fan(p, np.r_[[(-2.74, -3.6), (2.76, -3.6)], bow(*ARCH, 12, -.10) + [0, 4.75]], 0, seams=(2.22,))
    b.note("Cannon Chapel: the ground-floor side of wing E toward the lawn is measured on slides of 1981; panel joints behind the trees are continued.")


def ramp(b):
    """The long ramp from the lawn to the porch: a trough of cast concrete on round piers with flared heads, and the red-brown double door at its top."""
    deck = lambda y: np.interp(y, [-42.7, -41.0, -15.0, -13.2, -10.3], [-.20, -.05, 1.92, 2.05, 2.05]); xs = lambda y: (np.interp(y, [-41, -14, -10.35], [18.01, 18.01, 18.30]), np.interp(y, [-41, -14, -10.35], [21.09, 21.09, 20.86]))
    Y = np.array([-41.0, -36.5, -32.502, -32.498, -27.8, -22.95, -18.1, -15.0, -13.2, -11.8, -10.36]); D, W = deck(Y), .32; L, R = xs(Y)
    for l in ALL:
        k = slice(None) if l == 0 else [0, 2, 3, 7, 8, 10]; y, d, a, c = Y[k], D[k], L[k], R[k]
        b.grid(np.stack([np.c_[a, y, d], np.c_[c, y, d]]), "step_concrete", uv=np.stack([np.c_[np.zeros(len(y)), y], np.c_[c - a, y]]), lod=(l,))
        for s, e in ((-1, a), (1, c)):
            h, z = .63, d + .63; o = e + s * W; bot = np.where(y < -32.5, -2.6, d - .27); inn, out, top = (np.stack([np.c_[e, y, d - .02], np.c_[e, y, z]], 1), np.stack([np.c_[o, y, bot], np.c_[o, y, z]], 1), np.stack([np.c_[e, y, z], np.c_[o, y, z]], 1))
            uv = lambda P: np.stack([np.c_[y, P[:, 0, 2] - d], np.c_[y, P[:, 1, 2] - d]], 1)
            for P, m, flip in ((inn, SM, s > 0), (out, BD, s < 0), (top, SM, s > 0)): Q, V = (P[::-1], uv(P)[::-1]) if flip else (P, uv(P)); b.grid(Q, m, uv=V, lod=(l,), sharp_u=None)
    # soffit, cross beams and heads of the piers
    y = Y[3:10]; a, c, d = L[3:10] - W, R[3:10] + W, deck(Y[3:10]) - .27; b.grid(np.stack([np.c_[c, y, d], np.c_[a, y, d]]), BD, uv=np.stack([np.c_[y, c], np.c_[y, a]]), lod=MID); b.poly([(17.69, -32.5, -2.6), (17.69, -32.5, .32), (21.41, -32.5, .32), (21.41, -32.5, -2.6)], BD, lod=MID); b.quad((17.85, -42.7, -.20), (21.25, -42.7, -.20), (21.25, -41, -.05), (17.85, -41, -.05), "step_concrete", lod=MID)
    for y in (-18.1, -22.95, -27.8):
        z = float(deck(y)); b.box(18.0, 21.1, y - .20, y + .20, z - .62, z - .27, BD, lod=MID, skip="T")
        for s, x in ((1, 21.41), (-1, 17.69)):
            with side(b, "NE" if s > 0 else "SW", x) as p: wing(p, y * s, z + .30, z - .27, z - 1.28, .62, .28, y=-.05, t=.50, back=True)
            post(b, x - s * .22, y, -2.6, z - 1.24, .27)
    # parapet ends, coping line, rails, step lights
    for s, x in ((-1, 17.85), (1, 21.25)):
        with b.at(x, -41.0, -.9) as p: p.column(W / 2 + .02, .9 - .05 + .63, "plain", SM, n=(14, 6, 0), collide=False)
        P = [(x, v, float(deck(v)) + .63) for v in (-40.95, -15.0, -13.3)]; b.handrail(P, h=.32, r=.024, mat="paint_white", rails=2, post=1.55)
        o = x + s * W / 2; b.poly([(o + s * .006, -41, -.05 + .50), (o + s * .006, -15, 1.92 + .50), (o + s * .006, -15, 1.92 + .515), (o + s * .006, -41, -.05 + .515)][::s], "sign_dark", tint=150, lod=FINE)
        for v in (-36.0, -30.4, -24.8, -19.2): z = float(deck(v)); e = x - s * W / 2; b.poly([(e - s * .004, v - .13, z + .26), (e - s * .004, v + .13, z + .27), (e - s * .004, v + .13, z + .38), (e - s * .004, v - .13, z + .37)][::-s], "sign_dark", tint=90, lod=FINE); b.mark("light", e - s * .05, v, z + .3, light="step")
    # collision: deck, inner faces of the parapets, outer faces
    b.collide_quad((17.7, -42.7, -.20), (21.4, -42.7, -.20), (21.4, -41, -.05), (17.7, -41, -.05))
    for y0, y1 in ((-41.0, -15.0), (-15.0, -13.2), (-13.2, -10.2)):
        z0, z1 = float(deck(y0)), float(deck(y1)); (a0, a1), (c0, c1) = [(float(v[0]), float(v[1])) for v in (xs(np.array([y0, y1])))]; b.collide_quad((a0, y0, z0), (c0, y0, z0), (c1, y1, z1), (a1, y1, z1))
        for q0, q1, s in ((a0, a1, -1), (c0, c1, 1)):
            for t in (0, W): o = [(q0 + s * t, y0, z0 - .8), (q1 + s * t, y1, z1 - .8), (q1 + s * t, y1, z1 + .95), (q0 + s * t, y0, z0 + .95)]; b.collide_quad(*(o if (s > 0) == (t > 0) else o[::-1]))
    b.collide_quad((17.6, -32.5, -2.6), (17.6, -32.5, .3), (21.5, -32.5, .3), (21.5, -32.5, -2.6))
    # ---- the hood and the door
    with b.at(18.03, -7.44, 4.53, rot=-90) as p: barrel(p, 2.83, ARCH, left=None, ridge=False)
    w = b.walls([(18.03, -10.35), (20.86, -10.35)], 4.60, -2.5, SM, closed=False, name="porch door", shadow=False); f = w[0]
    d = Door(2.55, 2.45, leaves=2, side=.30, side_light=Fixed(1, 1, 0), frame=.05, mullion=.055, mat=OC, depth=.10, reveal=SM, use="lobby", button=True); d.lights[(1, 0)] = Leaves(2, Flush(), "rl"); f.put(d, 1.275, 2.05); f.put(Door(1.90, 2.35, leaves=2, leaf=Leaf("g", (), stile=.10, kick=.16, handle="long"), frame=.05, mat="wood_door", depth=.10, reveal=SM, use="lobby"), 1.45, ZT)
    b.collide_quad((18.0, -10.3, -2.4), (20.9, -10.3, -2.4), (20.9, -10.3, 4.5), (18.0, -10.3, 4.5))
    b.note("Cannon Chapel: the glass door under the ramp follows the plan of 1979 and one slide; its panes are not visible.")


# ================================================================ the passage under D and F, the outside stair, the north-west side
APSE = (19.10, -.40, 1.65)                              # half-round stair beside the north-east mouth: centre and radius
PD = (5.62, 11.17, 16.50, 21.95)                        # piers along the north-west side of D
YS, RS, XS = 15.85, 1.95, (1.95, 4.55)                  # outside stair: axis, outer radius, ends of the flights


def ZP(x, y=8.0):
    """Brick floor of the passage: 2018 lidar at its two mouths and along the open north-west side."""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); lo, hi = (np.interp(x, [-6, 6, 22.5, 24], k) for k in ([-3.07, -3.25, -3.50, -3.54], [-3.30, -3.36, -3.69, -3.72])); return lo + (hi - lo) * np.clip((y - 1.5) / 13.1, -.2, 1.2)


def stud(b, x, y, z0, z1, *, ax="y", a=.27, r=.22, n=(9, 5, 0), mat=SM, col=True):
    """Oblong column of the undercroft: two half-rounds set a little apart, with a flat top."""
    for l, k in enumerate(n):
        if not k: continue
        t = np.linspace(-np.pi / 2, np.pi / 2, k); c = np.c_[r * np.cos(t) + a, r * np.sin(t)]; q = np.r_[c, -c, c[:1]]; q = (np.c_[-q[:, 1], q[:, 0]] if ax == "y" else q) + [x, y]
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; Z = (z0, z0 + 1.2, z1 - .8, z1) if l == 0 else (z0, z1); b.grid(np.stack([np.c_[q, np.full(len(q), z)] for z in Z], 1), mat, uv=np.stack([np.c_[s, np.full(len(s), z)] for z in Z], 1), lod=(l,))
        if l == 0: b.poly(np.c_[q[:-1], np.full(len(q) - 1, z1)], mat, lod=(l,))
    if col: dx, dy = (a + r * .9, r * .9) if ax == "x" else (r * .9, a + r * .9); b.collide_box(x - dx, x + dx, y - dy, y + dy, z0, z1)


def under(b, g, z, mat=BD, *, step=1.9, lod=ALL):
    """Flat ceiling over a plan polygon, seen from below."""
    for l in lod:
        for q in split(g if hasattr(g, "geom_type") else Polygon(g), step if l == 0 else 1e9): r = np.array(q.exterior.coords)[:-1]; r = r[::-1] if q.exterior.is_ccw else r; b.poly(np.c_[r, np.full(len(r), z)], mat, uv=r[:, ::-1], lod=(l,))


def arch_end(p, ring, hole, t, seams, **kw):
    """Scored end wall over an arched opening: ring and hole as (x, z), the hole from its left foot over the crown to the right one; t: thickness."""
    fan(p, np.r_[ring[0], hole, ring[1]], 0, seams=seams, **kw); q = np.r_[[(ring[0][-1][0], hole[0][1])], hole, [(ring[1][0][0], hole[-1][1])]]
    p.grid(np.stack([np.c_[q[:, 0], np.full(len(q), y), q[:, 1]] for y in (0, t)], 1)[::-1], SM, sharp_u=(1, len(q) - 2), lod=MID)


def undercroft(b):
    """The open passage below D and F: brick floor, boarded vaults between concrete beams, oblong columns with flared heads, and the closed rooms along it."""
    cx, cy, r = APSE; t = np.linspace(0, np.pi, 17); apse = np.c_[cx + r * np.cos(t), cy + r * np.sin(t)]; sec = (2.36, .80, .5)
    shaft = Point(1.03, 7.67).buffer(.62).union(box(.4, 7.05, 1.03, 8.29)); solid = unary_union([box(-3.85, -3, .5, 8.77), box(.4, -3, 13.73, 2.55), box(13.6, -3, 17.7, .2), Polygon(np.r_[apse, [(cx - r, -3), (cx + r, -3)]]), box(-5.8, -3, -3.8, 9.3), shaft])
    floor(b, unary_union([box(-5.6, -.9, 22.4, 15.0), box(-5.6, 14.9, 2.2, 16.1), box(22.3, 8.2, 23.8, 15.0)]).difference(solid), ZP, hold=.5)
    # ---- ceilings: boarded vaults under D (along x) and F (along y), board-marked slab under the nave
    with b.at(.42, 10.97, 0, rot=-90) as p:
        boards(p, 22.73, sec, .74, ribs=[1.43 + 2.7 * k for k in range(8)], ledge=.30, drop=.14); A = bow(*sec, 9) + [0, .74]; face(p, np.r_[[(2.36, .56)], A, [(-2.36, .56)]][::-1], BD, back=True, step=0, lod=MID)
        hole = Polygon(np.r_[[(2.5, 0)], bow(2.5, .93, .6, 9) + [0, .56], [(-2.5, 0)]]); k = Polygon(A).buffer(.03).difference(hole); [face(p, np.array(q.exterior.coords)[:-1], BD, y=22.74, step=0, lod=FINE) for q in getattr(k, "geoms", [k]) if q.geom_type == "Polygon" and q.area > .002]
    with b.at(-2.43, 8.77, 0) as p: boards(p, 11.25, sec, .74, ribs=(1.35, 3.85, 6.6, 9.1, 11.0), ledge=.30, drop=.14); A = bow(*sec, 9) + [0, .74]; face(p, np.r_[[(2.36, .56)], A, [(-2.36, .56)]], BD, back=True, step=0, lod=MID)
    for x0, x1, y0, y1, z0, z1, s in ((.2, 23.15, 8.23, 8.64, .56, 1.0, "LR"), (.8, 23.15, 13.30, 13.74, .56, 1.0, "BLR"), (-.06, .42, 8.64, 13.74, .50, 1.6, "FB"), (-5.28, -4.80, 8.77, 20.0, .56, 1.0, "FB"), (-.06, .42, 13.74, 20.0, .56, 1.0, "FB"), (19.85, 20.25, .9, 8.2, .28, .56, "FB")): beam(b, x0, x1, y0, y1, z0, z1, skip=s + "T")
    under(b, box(.42, .2, 20.30, 8.2).difference(solid.buffer(-.02)), .56); under(b, box(-4.80, -1.2, -3.85, 8.77), .62, lod=MID)
    # ---- columns with their flared heads
    for x in PD: stud(b, x, 13.38, float(ZP(x, 13.4)) - .5, .12)
    stud(b, 21.95, 8.48, -4.2, .30)
    for y in (8.44, 7.05):
        stud(b, 16.65, y, -4.1, .1, ax="x", a=.14)
        with side(b, "SE", y - .235) as p: wing(p, 16.65, .56, .56, -.38, .68, .36, y=0, t=.47, back=True, lod=MID)
    for y in (14.10, 18.60):
        stud(b, .13, y, -4.6 if y > 18 else -4.1, .1, ax="x", a=.14)
        if y < 18:
            with b.at(.37, 0, 0, rot=90) as p: wing(p, y + .1, .56, .56, -.38, .68, .36, y=0, t=.48, back=True, lod=MID)
    # ---- kitchen block, cafe wall, half-round stair; the ceiling hides their tops
    w = b.walls([(.5, 8.77), (-3.85, 8.77), (-3.85, .4)], .62, -4.0, BD, closed=False, name="kitchen", shadow=False); w[0].put(Lights(3.50, .85, even(3.50, 4, .06, .06, .07), use="hall", depth=.10), 2.2, -.40); w[1].put(Lights(3.30, .44, even(3.30, 4, .06, .06, .07), use="hall", depth=.10, lod2=False), 4.2, -.03)
    b.walls([(.5, 2.55), (.5, 8.77)], .58, -4.0, BD, closed=False, name="kitchen side", shadow=False)
    w = b.walls([(17.6, .2), (13.73, .2), (13.73, 2.55), (.5, 2.55)], .58, -4.2, BD, closed=False, name="cafe", shadow=False); w[0].put(Lights(1.90, 1.37, even(1.90, 2, .06, .06, .07), use="lobby", depth=.10), 2.35, -.95)
    for x in (2.95, 7.10, 11.25): w[2].put(Lights(3.95, 1.37, even(3.95, 3, .06, .06, .07), use="lobby", depth=.10), 13.73 - x, -.95)
    q = np.array(shaft.exterior.coords)[:-1]; q = q if shaft.exterior.is_ccw else q[::-1]; k = q[(q[:, 0] > .45)]; k = np.roll(k, -int(np.argmin(np.where(k[:, 0] < .52, k[:, 1], 99))), 0); k = k[::3] if len(k) > 14 else k; b.grid(np.stack([np.c_[k, np.full(len(k), z)] for z in (-4.0, .58)], 1), SM, lod=MID); b.collide_box(.4, 1.6, 7.1, 8.25, -4, .5)
    s = r * t; b.grid(np.stack([np.c_[apse, np.full(17, z)] for z in (-4.2, -2.0, -.7, .58)], 1), SC, uv=np.stack([np.c_[s, np.full(17, z)] for z in (-4.2, -2.0, -.7, .58)], 1), lod=FINE); b.grid(np.stack([np.c_[apse[::4], np.full(5, z)] for z in (-4.2, .58)], 1), SC, uv=np.stack([np.c_[s[::4], np.full(5, z)] for z in (-4.2, .58)], 1), lod=COARSE)
    for i in range(0, 16, 4): b.collide_quad((*apse[i], -4.2), (*apse[i + 4], -4.2), (*apse[i + 4], .5), (*apse[i], .5))
    with side(b, "NW", .2) as p:
        with p.at(-16.65, 0, -4.1) as q: q.column(.27, 4.66, "plain", SM, n=(12, 6, 0), half=True)
    # ---- low plinth with a rounded end in front of the wall under E
    e = np.linspace(0, np.pi / 2, 7); k = np.r_[[(21.17, -7.3), (21.17, -3.9)], np.c_[20.75 + .42 * np.cos(e), -.55 + .42 * np.sin(e)]]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(k, axis=0).T))]
    b.grid(np.stack([np.c_[k, np.full(len(k), z)] for z in (-4.1, -1.92)], 1), SC, uv=np.stack([np.c_[s, np.full(len(s), z)] for z in (-4.1, -1.92)], 1), lod=MID); b.poly(np.c_[np.r_[k, [(20.75, -7.3)]], np.full(len(k) + 1, -1.92)], SM, lod=MID); b.poly([(20.75, -7.3, -4), (21.17, -7.3, -4), (21.17, -7.3, -1.92), (20.75, -7.3, -1.92)], SM, lod=MID); b.collide_box(20.7, 21.17, -7.3, -.2, -4.1, -1.92)
    for y, z in ((-5.35, -2.42), (-2.45, -2.95)): b.box(21.17, 21.19, y - .11, y + .11, z - .09, z + .09, "sign_dark", skip="L", lod=FINE)
    b.note("Cannon Chapel: closed rooms and windows along the passage follow the plan of 1979; the steps to the kitchen door drawn there are missing on the photograph of the outside stair and left out.")


def ribbon(b, q, z, *, t=.15, lo=-.36, hi=.42, flute=None, lod=MID):
    """Parapet along one piece of the outside stair. q: its outer line in plan (outside to the right), z: level of the steps along it; flute: "up" (landings) or "along" (flights)."""
    q = np.asarray(q, float); z = np.asarray(z, float); g = np.gradient(q, axis=0); g /= np.linalg.norm(g, axis=1)[:, None]; i = q - np.c_[g[:, 1], -g[:, 0]] * t; s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    for l in lod:
        k = np.arange(len(q)) if l == 0 or len(q) < 4 else np.linspace(0, len(q) - 1, 5 if l == 1 else 3).round().astype(int); Q, I, Z, S = q[k], i[k], z[k], s[k]
        for a, c, m in (((lo, lo + .20, SM), (lo + .20, hi - .08, SC), (hi - .08, hi, SM)) if flute and l == 0 else ((lo, hi, SC if flute else SM),)):
            uv = np.stack([np.c_[S, Z + e] if flute != "along" or m == SM else np.c_[np.full(len(S), e), S] for e in (a, c)], 1); b.grid(np.stack([np.c_[Q, Z + a], np.c_[Q, Z + c]], 1), m, uv=uv, lod=(l,))
        b.grid(np.stack([np.c_[I, Z + lo], np.c_[I, Z + hi]], 1)[::-1], SM, lod=(l,))
        if l < 2: b.grid(np.stack([np.c_[Q, Z + hi], np.c_[I, Z + hi]], 1), SM, lod=(l,))


def switchback(b):
    """The outside stair behind the passage: four flights between two pairs of half-round landings, up to the door of wing F. Levels from the 2018 lidar."""
    xa, xb = XS; y0, y1 = YS - RS, YS + RS; Z = [float(ZP(2.2, 14.8)), -1.96, -.58, .79, 2.14]; n, run = 9, (xb - xa) / 8; inn = .15; t = .15
    A = lambda c, r, a0, k: np.c_[c + r * np.cos(np.linspace(a0, a0 + np.pi, k)), YS + r * np.sin(np.linspace(a0, a0 + np.pi, k))]; h = np.pi / 2
    line = []; core = []
    for f in range(4):
        z, w = Z[f], Z[f + 1]; go = 1 if f % 2 == 0 else -1; x0, x1 = (xa, xb) if go > 0 else (xb, xa); yo, yi = (y0, YS - inn) if go > 0 else (y1, YS + inn); rise = (w - z) / n; ya, yb = sorted((yo, yi))
        for i in range(n):
            x = x0 + go * run * i; za, zb = z + rise * i, z + rise * (i + 1); q = [(x, ya, za), (x, yb, za), (x, yb, zb), (x, ya, zb)]; b.poly(q[::-go], "step_concrete", tint=118, lod=FINE)
            if i < n - 1: b.poly([(x, ya, zb), (x + go * run, ya, zb), (x + go * run, yb, zb), (x, yb, zb)][::go], "step_concrete", lod=FINE)
        q = [(x0, ya, z + rise * .6), (x1, ya, w), (x1, yb, w), (x0, yb, z + rise * .6)][::go]; b.poly(q, "step_concrete", lod=COARSE); b.collide_quad(*[(x0, ya, z), (x1, ya, w), (x1, yb, w), (x0, yb, z)][::go]); b.poly([(x, y, u - .36) for x, y, u in q][::-1], SM, lod=ALL)
        for path, dz, kw in (([(x0, yo), (x1, yo)], (z, w), dict(flute="along", t=t, lod=ALL)), ([(x1, yi), (x0, yi)], (w, z), dict(t=.10))): ribbon(b, path, dz, **kw)
        line += [(x0, yo - np.sign(yo - YS) * .07, z), (x1, yo - np.sign(yo - YS) * .07, w)]; core.append(((x0, yi, z), (x1, yi, w)))
        if f < 3:  # half-round landing at the end of the flight
            c = xb if go > 0 else xa; a0 = -h if go > 0 else h
            for l, k in enumerate((13, 7, 5)): D = A(c, RS, a0, k); b.poly(np.c_[D, np.full(k, w)], "step_concrete", lod=(l,)); b.poly(np.c_[D, np.full(k, w - .36)][::-1], SM, lod=(l,))
            ribbon(b, A(c, RS, a0, 13), np.full(13, w), flute="up", t=t, lod=ALL); ribbon(b, A(c, inn, a0, 5)[::-1], np.full(5, w), t=.10); line += [(*p, w) for p in A(c, RS - .07, a0, 9)[1:-1]]; D = A(c, RS, a0, 5); P = np.c_[D, np.full(5, w)]; b.collide(P, [[0, i, i + 1] for i in range(1, 4)])
            for p, q in zip(D[:-1], D[1:]): lo = Z[0] - .6 if f == 0 else w - .4; b.collide([(*p, lo), (*q, lo), (*q, w + .95), (*p, w + .95)], [[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]])
        lo = Z[0] - .6 if f == 0 else None; o = [(x0, yo, lo or z - .4), (x1, yo, lo or w - .4), (x1, yo, w + .95), (x0, yo, z + .95)]; b.collide(o, [[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]]); o = [(x0, yi, lo or z - .4), (x1, yi, lo or w - .4), (x1, yi, w + .95), (x0, yi, z + .95)]; b.collide(o, [[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]])
    # ---- upper landing before the door
    X = .44; w = Z[4]; b.box(X, xa - .01, 13.77, y1 - .01, w - .36, w, "step_concrete", lod=ALL, skip="LFRB"); b.collide_quad((X, 13.76, w), (xa, 13.76, w), (xa, y1, w), (X, y1, w)); ribbon(b, [(xa, 13.76), (xa, YS - inn)], (w, w), flute="up", t=t); ribbon(b, [(xa, y1), (X, y1)], (w, w), flute="up", t=t)
    for a, c in (((xa, 13.8), (xa, YS - inn)), ((xa, y1), (X, y1))): b.collide([(*a, w - .4), (*c, w - .4), (*c, w + .95), (*a, w + .95)], [[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]])
    line += [(X + .05, y1 - .07, w)]; b.poly([(xa - .001, y0 - .0, Z[0] - .3), (xa - .001, y0, Z[0] + .45), (xa - .001, y0 + t, Z[0] + .45), (xa - .001, y0 + t, Z[0] - .3)], SM, lod=MID); stud(b, 3.05, YS, Z[0] - .5, 1.25, ax="x", a=.13, r=.15, n=(6, 4, 0), col=False)
    # ---- double pipe rail on the parapets
    b.pipe([(x, y, z + .66) for x, y, z in line], .021, "paint_grey", n=(6, 3, 0))
    for c, w, a0 in ((xb, Z[1], -h), (xa, Z[2], h), (xb, Z[3], -h)): q = A(c, RS - .07, a0, 9); d = .55 if c == xb else -.55; b.pipe([(c - d, q[0, 1], w + .93), *[(*p, w + .93) for p in q], (c - d, q[-1, 1], w + .93)], .021, "paint_grey", n=(6, 3, 0))
    q = np.array(line); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]
    for u in np.arange(.15, s[-1], 1.45): p = np.array([np.interp(u, s, q[:, k]) for k in range(3)]); b.pipe([p + [0, 0, .40], p + [0, 0, .93 if not xa < p[0] < xb else .66]], .018, "paint_grey", n=(5, 0, 0), caps=False, lod=FINE)
    for a, c in core: d = .06 if a[1] < YS else -.06; b.pipe([(a[0], a[1] - d, a[2] + .75), (c[0], c[1] - d, c[2] + .75)], .02, "paint_grey", n=(5, 0, 0), lod=FINE)
    e = 13.80; b.pipe([(xa - .07, e, w + .93), (xa - .07, YS - .2, w + .93)], .02, "paint_grey", n=(6, 3, 0)); b.pipe([(xa - .07, e, w + .66), (xa - .07, YS - .2, w + .66)], .02, "paint_grey", n=(6, 0, 0))


def back(b):
    """The north-west sides of D and F, and the narrow end of D beside wing E."""
    w = b.walls([(23.5, 13.75), (.44, 13.75)], 11.1, .56, BD, closed=False, name="D back", shadow=False, collide=False)[0]
    for x, wd, n in ((2.78, 1.85, 3), (8.42, 2.62, 4), (13.85, 2.62, 4), (19.10, 2.62, 4)): w.put(Lights(wd, 3.06, even(wd, n, .13, .07), use="hall"), 23.5 - x, 2.80)
    with side(b, "NW", 13.75) as p:
        face(p, [(-.44, 6.0), (3.76, 6.0), (3.76, 11.1), (-.44, 11.1)], BD, step=2.4)
        for x in PD: wing(p, -x, 11.0, 2.80, -.38, 1.24, .36, y=-.03, t=.47, seams=(8.9, 5.95, 2.80, 2.15), back=.56); drain(p, -x, 11.0, float(ZP(x, 14.5)) - .1, kink=[(.42, 0, .09)])
        for x0, x1 in ((23.5, PD[3] + 1.24), (PD[3] - 1.24, PD[2] + 1.24), (PD[2] - 1.24, PD[1] + 1.24), (PD[1] - 1.24, PD[0] + 1.24), (PD[0] - 1.24, .44)): [seam(p, (-x0, z), (-x1, z)) for z in (8.9, 2.15)]
    f = b.walls([(.44, 13.75), (.44, 20.35)], 5.98, .62, BD, closed=False, name="F back", shadow=False, collide=False)[0]; d = Door(.98, 2.12, frame=.055, mat=OC, depth=.10, reveal=SM, use="lobby"); d.lights[(0, 0)] = Leaves(1, Flush(), "l"); f.put(d, 1.05, 2.14)
    with side(b, "NE", .44) as p: wing(p, 18.6, 5.86, 2.80, -.38, 1.24, .36, y=-.03, t=.47, seams=(2.80, 2.15), back=.62); drain(p, 18.6, 5.86, -4.2, kink=[(.35, 0, .05)]); seam(p, (13.75, 2.15), (17.52, 2.15)); seam(p, (19.68, 2.15), (20.35, 2.15))
    with b.at(-2.43, 20.35, 0, rot=180) as p: arch_end(p, ([(-2.87, .62)], np.r_[[(2.87, .62), (2.87, 5.98)], bow(*ARCH, 12, -.10) + [0, 6.04], [(-2.87, 5.98)]]), bow(2.36, .93, .6, 8)[::-1] + [0, .62], .35, (2.15, 5.0), bottom=1.6)
    # ---- narrow side of D beside wing E: a slot window above a tapering panel
    with side(b, "SE", 8.2) as p:
        face(p, [(21.72, 4.5), (23.5, 4.5), (23.5, 11.1), (21.72, 11.1)], SC, 8, holes=[[(21.84, 5.86), (22.92, 5.86), (22.92, 8.30), (21.84, 8.30)]]); face(p, [(20.75, .56), (23.5, .56), (23.5, 4.6), (21.72, 4.6), (21.72, 4.0), (20.75, 4.0)], SC, 8); wing(p, 21.95, .56, .56, -.42, .92, .40, y=0, t=.45, back=True)
        with p.at(22.38, 0, 5.86, room=90, use="classroom", floor=0) as q: q.put(Lights(1.08, 2.44, [(-.46, .46)]).part(SM), 0, 0, 0)
        for a, c in (((21.72, 5.13), (23.5, 5.13)), ((20.75, 2.05), (23.5, 2.05)), ((21.9, 8.32), (21.9, 11.05))): seam(p, a, c)
    b.note("Cannon Chapel: the north-west sides of D and F are seen on no photograph from outside; windows after the plan of 1979, piers, joints and downpipes as on the plaza side.")


def bed_wall(b):
    """Low granite wall that holds the planting bed between ramp, wing E and the brick circle. Line and height from the 2018 lidar."""
    q = np.array([(43.3, -12.9), (42.6, -12.5), (41.0, -12.35), (36.0, -12.3), (31.0, -12.25), (29.1, -12.2), (28.3, -11.95), (27.95, -11.2), (27.87, -10.0), (27.87, -7.0), (27.82, -5.0), (27.65, -3.7), (27.3, -2.7), (26.7, -1.95), (25.8, -1.45), (24.5, -1.2), (22.5, -1.0), (21.45, -.85)])
    for _ in range(2): q = np.r_[q[:1], np.stack([q[:-1] * .75 + q[1:] * .25, q[:-1] * .25 + q[1:] * .75], 1).reshape(-1, 2), q[-1:]]
    q = np.array(LineString(q).simplify(.03).coords); g = np.gradient(q, axis=0); g /= np.linalg.norm(g, axis=1)[:, None]; q = q - np.c_[g[:, 1], -g[:, 0]] * .20
    b.garden_wall(q, [-3.40] * len(q), "granite_ashlar", thick=.40, base=-4.7, coping=.09, coping_mat="granite", over=.012)


def shadows(b):
    """Closed bodies for the far shadows: one prism per vault, boxes for the rest."""
    def vault(x, y, rot, L, sec, z0, z1, wl=None, wr=None):
        a, h, r = sec; q = np.array([(-(wl or a), z0), (wr or a, z0), (wr or a, z1), (a * .72, z1 + h * .62), (0, z1 + h), (-a * .72, z1 + h * .62), (-(wl or a), z1)]); n = len(q)
        P = np.r_[np.c_[q[:, 0], np.zeros(n), q[:, 1]], np.c_[q[:, 0], np.full(n, L), q[:, 1]]]; i = np.arange(n); j = (i + 1) % n
        with b.at(x, y, 0, rot=rot) as p: p.shadow(P, np.r_[[[0, k, k + 1] for k in range(1, n - 1)], [[n, n + k + 1, n + k] for k in range(1, n - 1)], np.c_[j, i, i + n], np.c_[j, i + n, j + n]])
    vault(-2.5, 3.6, -90, 21.22, NAVE, 6.0, 14.28, 4.9, 4.9); vault(-3.76, 10.97, -90, 27.26, ARCH, .56, 11.2); vault(-15.65, -3.77, -90, 31.7, ARCH, .6, 7.78); vault(-35.2, -9.07, -90, 53.2, ARCH, .7, 4.75); vault(-2.43, -1.3, 0, 21.65, ARCH, .62, 6.04)
    vault(18.85, -8.14, 0, 16.34, ARCH, 4.57, 9.48); vault(18.85, -14.05, 0, 5.91, ARCH, 9.0, 9.48); vault(-35.9, -4.38, -90, 20.2, LOGGIA, 1.1, 1.73); vault(18.0, -7.44, -90, 2.86, ARCH, -2.4, 4.53)
    for x0, x1, y0, y1, z0, z1 in ((-30.4, 18.0, -11.6, -6.33, -2.5, .8), (.5, 17.6, -6.4, 2.55, -4, .6), (-3.85, .5, -6.4, 8.77, -4, .62), (-14.3, -3.85, -6.4, 2.6, -4, 3.4), (-14.15, -11.65, -1, 1.95, 3.4, 7.2), (17.5, 20.75, -8.2, 1.0, -4, 4.6), (.44, 1.95, 13.75, 17.8, 1.8, 2.5), (1.95, 6.5, 13.9, 17.8, .4, 1.2), (.1, 6.5, 13.9, 17.8, -1.6, -.3)): b.shadow_box(x0, x1, y0, y1, z0, z1)
    for x, y, z1 in [(21.45, -12.62, 9), (16.27, -12.62, 9)] + [(-5.03, y, .7) for y in (18.85, 14.05, 7.03)] + [(x, -2.75, 1.2) for x in (-34.3, -29.0, -24.3)]: b.shadow_box(x - .24, x + .24, y - .24, y + .24, -4, z1)


def explain(b):
    """Where the building itself breaks the rules of docs/buildings/GROUND_FLOOR.md."""
    for y in (-29.6, -24.0, -18.5): [b.foot_ok(7, "the ramp stands free on piers from y -32.5 on (south.jpg)", x=x, y=y, r=3.5) for x in (17.7, 21.4)]
    b.foot_ok(7, "underside of the outside stair (detarch.jpg)", x=3.5, y=14.5, r=3); b.foot_ok(11, "the way down is the outside stair, four flights above each other, which the test cannot follow", x=.86, y=14.8, r=1); b.foot_ok(12, "same", x=.86, y=14.8, r=1)
    b.foot_ok(11, "the way down is the ramp, 31 m long, longer than the test looks", x=19.28, y=-10.35, r=1); b.foot_ok(12, "same", x=19.28, y=-10.35, r=1)
    b.foot_ok(4, "the slits of the stair turrets run down almost to the bed (tour_8474, film_mc_cannonchapel_exterior_13)", x=-8.5, y=3.05, r=4); b.foot_ok(8, "cast concrete without a plinth on every photograph")


def build():
    b = Chapel("cannon-chapel", "William R. Cannon Chapel", osm=["way/51286211"], origin=(-78, 57), angle=35.9)
    f_wing(b); nave(b); d_wing(b); b_wing(b); tower(b); turrets(b); a_wing(b); loggia(b); platform(b)
    garden_side(b); e_wing(b); ramp(b); undercroft(b); switchback(b); back(b); bed_wall(b); shadows(b); explain(b)
    return b


if __name__ == "__main__":
    build().save(check="--check" in sys.argv)
