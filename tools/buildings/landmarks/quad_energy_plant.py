"""Quadrangle Energy Plant (Emory 1250, OSM way/171973383) with Tull Plaza (Emory 1249) on its roof: two paved courts between the Modern Languages Building, Tarbutton Hall and Anthropology.

u (x here) runs to the north-east along the Modern Languages Building, v (y) to the north-west, z = elevation - 280 m.
    lower court -5.34 | step, two flights of six risers, railing bay between them | upper court -4.365 | raised walk to the north-east, rising to -3.0
MEASURED in the lidar of 2018: all floors (2 cm), tops of walls and planters (3 cm), their plan (15 cm), stairs, ramp, light wells. MEASURED on solved photographs: both kinds of railing, the bay between
the stairs, the walls of the raised walk with their lamps and paving bands, the wall opposite the Anthropology Building. SEEN once, small: the front of the plant towards the ravine. The footbridge is a model of its own."""
import os, sys
from contextlib import contextmanager
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from shapely import get_parts
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from kit import *
from kit import mesh
from kit.mesh import earcut2, prism_mesh
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ground"))
import dooley

LO, UP = -5.34, -4.365


class Plaza(Building):
    thrift = True
    @contextmanager
    def own(self):
        """Walls as thrifty from afar as the kit draws them, but the parts drawn by hand in here keep their own middle and far form."""
        keep, self.geo[1], self.geo[2] = self.geo[1:], *self.exact[1:]
        try: yield self
        finally: self.geo[1], self.geo[2] = keep


def mat(name, other): return name if name in mesh.MAT else other
WALL, FORM, KERB, STEP, BLACK, SOIL, RIB, LINE = "step_concrete", "concrete_formed", "step_concrete", "step_concrete", "paint_black", "mulch_pine", "roof_metal_dark", "paint_umber"; BAND = "walk_concrete"
PAVE, FLAG, MOSS = mat("paver_rose", "paver_pale"), mat("flags_mauve", "slate_paving"), mat("concrete_mossy", "concrete_formed")
TOP, EDGE, SILL = -3.42, -4.32, -4.25                      # tops of the planters, of the parapets of the lower court, of the kerbs under the railings
C, S = np.cos(np.radians(9.7)), np.sin(np.radians(9.7))


def pq(p, q): """Frame of the passage between Tarbutton Hall and Anthropology, turned by -9.7 degrees."""; return C * p + S * q, -S * p + C * q
def ring_of(g): return np.array(orient(g, 1.0).exterior.coords)[:-1]
def ccw(r): r = np.asarray(r, float); return r if Polygon(r).exterior.is_ccw else r[::-1]
def smooth(P, n=4):
    """A curve through the measured points."""
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for a, b, c, d in zip(Q[:-3], Q[1:-2], Q[2:-1], Q[3:]):
        for t in np.arange(n) / n: out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-1]])


# ================================================================ plan
SLOPE = lambda u: -3.67 - .1715 * (np.asarray(u) + 32)     # middle of the north-west parapet; it runs parallel to the wing of Tarbutton Hall
SW_IN = [(-38.72, SLOPE(-38.72) - .25), (-39.18, -4.1), (-39.46, -5.3), (-39.55, -6.4), (-39.46, -7.6), (-39.2, -8.8), (-38.84, -9.95)]
BAY = [(-.25, -1.32), (1.2, -1.32), (1.2, -.62), (.28, -.62), (.28, 1.93), (1.2, 1.93), (1.2, 2.66), (-.25, 2.66)]       # kerb under the railing between the two flights: night photograph, solved with the paving joints of both courts
BIRCH_IN = [(13.2, 9.9), (14.3, 9.2), (16.3, 8.38), (18.5, 7.93), (21, 7.6), (23.6, 7.12), (25.2, 6.3), (26.6, 5.35), (27.9, 4.6)]
BIRCH_OUT = [(28.95, 8.15), (25, 8.85), (20, 9.75), (14.6, 10.8), (13.9, 11.15)]
PLANTERS = {"hedge W": [(0, -9.95), (4.97, -9.95), (4.97, -8.0), (0, -8.0)], "hedge E": [(10.545, -9.95), (27.05, -9.95), (27.05, -8.0), (10.545, -8.0)], "middle N": [(11.2, .95), (14.6, .95), (14.6, 3.95), (11.2, 3.95)], "middle S": [(11.2, -4.2), (14.5, -4.2), (14.5, -.65), (11.2, -.65)],
            "bay N": [(.35, 2.64), (3.3, 2.64), (3.3, 4.6), (.35, 4.6)], "bay S": [(.2, -4.5), (3.4, -4.5), (3.4, -1.3), (.2, -1.3)], "ramp": [pq(-2.1, 11.6), pq(2.4, 11.6), pq(2.4, 13.97), pq(-2.1, 13.97)]}
WING = [(-25.95, -4.96), (-23.72, -5.34), (-21.7, 6.75), (-21.63, 7.25), (-24.42, 7.73), (-25.99, -1.88)]
BED_W, BED_E = [(-28.6, -7.95), (-28.6, -11.54), (-16.72, -11.54), (-16.72, -7.95)], [(-12.96, -7.95), (-12.96, -11.54), (-1.76, -11.54), (-1.76, -11.3), (-1.5, -11.3), (-1.5, -9.95), (-.03, -9.95), (-.03, -7.95)]      # up to the wall of Modern Languages (v -11.28) and the cheeks of its portico
LANE, WELL = [(-10.831, 13.371), (-10.412, 15.917)], -11.0      # open edge of the walk beside the modern block of Tarbutton Hall; foot of the walls in the light well behind that house (its floor: -10.6)
GATES, PIERS = (30.55, 34.75, 38.95), ((27.05, 29.85), (31.25, 34.05), (35.45, 38.25), (39.65, 41.0))          # wall opposite the Anthropology Building
# raised walk: inner faces of its walls, fitted with one curve each
NW = np.array([(40.65, -2.88), (45, -2.45), (47.8, -2.05), (49.6, -1.75), (52.9, -1.0), (55.7, -.15), (58.5, .75), (63, 1.95), (66, 2.95)]); SW = np.array([(39.8, -8.8), (41, -8.65), (45.3, -7.95), (49.7, -7.2), (54.6, -5.95), (57.4, -5.05), (59.9, -4.2), (62, -3.4), (65.3, -1.9), (66.6, -1.35), (70.4, .5), (72, 1.0)])
SO = np.array([(41.0, -11.3), (44.5, -10.2), (48.5, -9.2), (51.5, -8.6), (55, -7.6), (58.5, -6.45), (62, -5.4), (65.7, -4.1), (67.2, -3.4)])
_n, _s, _o = np.polyfit(NW[:, 0] - 53, NW[:, 1], 4), np.polyfit(SW[:, 0] - 55, SW[:, 1], 4), np.polyfit(SO[:, 0] - 54, SO[:, 1], 3)
north, south, outer = (lambda u: np.polyval(_n, np.asarray(u) - 53)), (lambda u: np.polyval(_s, np.asarray(u) - 55)), (lambda u: np.polyval(_o, np.asarray(u) - 54))
END = 66.0                                                 # here the model stops and the walk of the map goes on
_low, _out, _n2 = dooley.along(dooley.LOW_END, 3), dooley.along(dooley.OUTER_END, 3), np.array(dooley.NORTH_END)
def front(u): """Inner face of the south wall: the fitted curve, from u = 65.5 on the measured line to the big wall of the plaza."""; u = np.asarray(u, float); return np.where(u < 65.5, south(u) + .019 * np.clip(u - 64.5, 0, 1), np.interp(u, _low[:, 0], _low[:, 1]))
def rise(u, v): """Height of the raised walk."""; u, v = np.asarray(u, float), np.asarray(v, float); return np.maximum(-3.87554 + .04675 * (u - 50) + .01626 * (v + 4) - .00005 * (u - 50) ** 2 + .00044 * (u - 50) * (v + 4), UP)
def height(u, v): """Height of the raised walk and of the ground into which it goes over."""; u, v = np.asarray(u, float), np.asarray(v, float); return dooley.level(-34 + .81004 * u - .58637 * v, 131 + .58637 * u + .81004 * v)
def slope(p): """Height of the ramp beside Tarbutton Hall: 1:12, landing, 1:12."""; return np.interp(p, [-11.7, -5.2, -3.0, 2.3], [LO, -4.80, -4.80, UP])


def floors():
    """Paving of the upper court, of the lower court, the ramp with its side court, and the raised walk, as shapely polygons without what stands on them."""
    solids = [Polygon(r) for r in PLANTERS.values()] + [Polygon(BIRCH_IN + BIRCH_OUT), Polygon(BAY), box(.2, 8.42, 4.3, 9.13)]
    out = [(.1, -9.95), (4.97, -9.95), (10.545, -9.915), (27.05, -9.95), (27.05, -11.0), (40.6, -11.0), (39.8, float(south(39.8))), (41.42, float(south(41.42))), (40.97, float(north(40.97))), (40.65, float(north(40.65))), (40.65, -2.55), (40.65, 2.72), (41.33, 6.95), (33.35, 8.35), (32.72, 4.2), (29.1, 4.8), (28.35, 1.5), (27.9, 1.8), (28.1, 3.7),
           (28.4, 4.75), (28.95, 8.15), (14.6, 10.8), (14.2, 11.43), pq(12.05, 27.95), pq(2.45, 27.95), pq(2.45, 13.9), pq(2.4, 11.6), pq(2.3, 11.6), (3.894, 9.13), (4.3, 9.0), (4.3, 8.42), (2.35, 8.42), (2.35, 4.6), (.45, 4.6), (.45, 2.7), (.1, 2.7), (.1, -1.4), (.3, -1.4), (.3, -4.5), (2.70, -4.5), (2.70, -8.0), (.1, -8.0)]
    low = [(-38.84, -9.95), (-33.3, -9.95), (-33.3, -8.35), (-28.6, -7.95), (-16.72, -7.95), (-16.42, -7.95), (-16.42, -8.85), (-13.26, -8.85), (-13.26, -7.95), (-12.96, -7.95), (0, -7.95), (0, -8.06), (1.15, -8.06), (1.15, -4.5), (.25, -4.5), (.25, -1.4), (-.2, -1.4), (-.2, 2.7), (.4, 2.7), (.4, 4.6), (.8, 4.6), (.8, 8.42), (.2, 8.42), (-9.9, 8.42), (-9.9, 8.95), (-10.34, 8.95), pq(-11.7, 11.4), *LANE, (-12.336, 16.234),
           (-12.771, 13.59), (-12.75, 8.0), (-18.1, 8.0), (-18.1, 8.55), (-22.33, 8.83), (-22.363, 9.189), (-24.14, 9.482), (-24.427, 7.735), *WING[1:4][::-1], (-24.0, float(SLOPE(-24.0)) - .25), *SW_IN]
    upper = Polygon(out).buffer(0).difference(unary_union(solids)); lower = Polygon(low).buffer(0).difference(Polygon(WING))   # it runs on under the porch of Tarbutton Hall and beside the end wall of its modern block to the main block (lidar); door steps and piers of that model stand on it
    band = lambda p0, p1, q0=0.0, q1=20.0: Polygon([pq(p0, q0), pq(p1, q0), pq(p1, q1), pq(p0, q1)]); way = Polygon([(-10.34, 8.95), (.2, 8.95), (.2, 9.13), (3.894, 9.13), pq(2.3, 11.6), pq(-2.1, 11.6), pq(-2.1, 11.2), pq(-11.7, 11.2)])
    un, us = np.linspace(40.65, END, 19), np.linspace(39.8, END + .8, 20); walk = Polygon(np.vstack([np.c_[us, front(us)], np.c_[un, north(un)][::-1]])).buffer(0); start = Polygon([(41.42, south(41.42)), (45, -12), (80, -12), (80, 8), (41, 8), (40.97, north(40.97))]); return dict(upper=upper, lower=lower, ramp=[way.intersection(band(*p)) for p in ((-11.7, -5.2), (-5.2, -3.0), (-3.0, 2.3))], side=band(-5.2, -2.1, 11.2, 13.97), walk=walk.intersection(start.buffer(0)))


# ================================================================ helpers
def whole(g):
    """Pieces without holes: the ground builder knows only outlines."""
    for a in get_parts(g):
        for h in a.interiors: c = Polygon(h).centroid.x; g = g.difference(box(c - .001, -99, c + .001, 99))
    return [a for a in get_parts(g) if a.area > .5]


def flat(b, g, z, m, lod=ALL, collide=True, uv=None, tint=None, tol=0.0, cell=0.0):
    """Paving over a shapely polygon (with holes); z: a number or a function of (u, v); cell: cut into squares of that size, so that the shade beside walls stays beside them."""
    def put(a, lod, collide):
        a = orient(a.simplify(tol) if tol else a, 1.0); R = [np.array(a.exterior.coords)[:-1]] + [np.array(h.coords)[:-1] for h in a.interiors]; V = np.vstack(R); I = earcut2(R); P = np.c_[V, z(V[:, 0], V[:, 1]) if callable(z) else np.full(len(V), float(z))]
        if len(lod): b.emit(P, I, np.broadcast_to([0, 0, 1.0], P.shape), V if uv is None else uv(V), m, tint, None, lod)
        if collide: b.collide(P, I)
    for a in get_parts(g):
        if a.area < .02: continue
        if not cell: put(a, lod, collide); continue
        if collide and collide != "cells": put(a, (), True)
        x0, y0, x1, y1 = a.bounds
        for i in range(int(np.floor(x0 / cell)), int(np.ceil(x1 / cell))):
            for j in range(int(np.floor(y0 / cell)), int(np.ceil(y1 / cell))): [put(q, lod, collide == "cells") for q in get_parts(a.intersection(box(i * cell, j * cell, (i + 1) * cell, (j + 1) * cell))) if q.area > 1e-3]


def wall_profile(h, t, below, *, joint=None, back=True, deep=None):
    """Section of the walls of this plaza, b = 0 at the top: a groove 0.1 m under the edge, a shadow joint above the paving (joint: its height below the top). The front stands in a = 0, the back in -t."""
    p = Profile(0, -h - below)
    if joint is not None: p.to(0, -h + .045).to(-.025, -h + .045).to(-.025, -h + .085).to(0, -h + .085)
    p.to(0, -.13).to(-.02, -.13).to(-.02, -.095).to(0, -.095).to(0, 0).to(-t, 0)
    if back: p.to(-t, -.095).to(-t + .02, -.095).to(-t + .02, -.13).to(-t, -.13)
    return p.to(-t, -h - (below if deep is None else deep))


def solid_ring(b, ring, z0, z1): b.collide(*prism_mesh(ring_of(Polygon(ring)), z0, z1))
def _side(path):
    """Directions to the right of a path, one per corner."""
    d = np.gradient(np.asarray(path, float)[:, :2], axis=0); d /= np.hypot(*d.T)[:, None]; return np.c_[d[:, 1], -d[:, 0]]
def strip_ring(path, t):
    """Plan of a wall of thickness t on the left of its front line."""
    q = np.asarray(path, float)[:, :2]; d = np.diff(q, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]; m = np.vstack([n[:1], (n[:-1] + n[1:]), n[-1:]]); m[1:-1] /= np.maximum((m[1:-1] ** 2).sum(1), .4)[:, None] / 2; return np.vstack([q, (q + m * t)[::-1]])


def seams(b, path, top, h, every=2.32, start=None, closed=False, up=.0):
    """Dark vertical joints in the front of a wall (paving on the right hand of the path), beyond 60 m left out."""
    q = np.asarray(path, float)[:, :2]; q = np.vstack([q, q[:1]]) if closed else q; z = np.broadcast_to(np.asarray(top, float), len(q)) if not closed else np.full(len(q), float(np.max(top))); d = np.diff(q, axis=0); L = np.r_[0, np.cumsum(np.hypot(*d.T))]
    for s in np.arange(every * .5 if start is None else start, L[-1] - .25, every):
        i = min(np.searchsorted(L, s, "right") - 1, len(d) - 1); t = d[i] / np.hypot(*d[i]); o = q[i] + t * (s - L[i]) + np.array([t[1], -t[0]]) * .006; zt = np.interp(s, L, z); a, c = o - t * .004, o + t * .004; b.quad((*a, zt - h + .085 + up), (*c, zt - h + .085 + up), (*c, zt - .135), (*a, zt - .135), LINE, lod=FINE)


def wall(b, path, top, h, *, t=.30, below=.05, joint=None, deep=None, collide=True, tint=None, lod=ALL, caps=True, m=None, back=True, every=0.0):
    """Low wall whose front runs along a plan path (paving on the right hand). top: a number or one height for every point; h: from the paving to the top."""
    q = np.asarray(path, float); z = np.broadcast_to(np.asarray(top, float), len(q)); d0, d1 = q[1] - q[0], q[-1] - q[-2]
    kw = dict(cut=((*d0, 0), (*d1, 0)), curve=30, tint=tint, tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, .05, .35)); b.sweep(np.c_[q, z], wall_profile(h, t, below, joint=joint, deep=deep, back=back), m or WALL, caps=caps, lod=FINE, **kw)
    far = Profile(0, -h - below).to(0, 0).to(-t, 0); b.sweep(np.c_[q, z], far.to(-t, -h - (below if deep is None else deep)) if back else far, m or WALL, caps=False, lod=COARSE, **kw)
    if caps: [b.quad(*[(*(k + o * v), y + d) for v, d in ((0, -h - below), (-t, -h - below), (-t, 0), (0, 0))][::g], m or WALL, lod=(1,), tint=tint) for k, e, y, g in ((q[0], d0, z[0], -1), (q[-1], d1, z[-1], 1)) for o in [np.array([e[1], -e[0]]) / np.hypot(*e)]]
    if every: seams(b, q, z, h, every)
    if collide:
        k = np.unique(np.r_[0, np.arange(0, len(q), 3), len(q) - 1]) if len(q) > 5 else np.arange(len(q)); f = np.minimum(h, 1.2) + .25
        for i, j in zip(k[:-1], k[1:]): r = strip_ring(q[[i, j]], t); zz = np.array([z[i], z[j], z[j], z[i]]); ok = Polygon(r).exterior.is_ccw; zz = zz if ok else zz[::-1]; b.collide(*prism_mesh(ccw(r), zz - f, zz))


def sides(ring, z0, z1):
    """Collision of a planter: its walls only. Without a lid the soil inside stays free, so that the shrubs of the game find their place there."""
    P, F = prism_mesh(ring, z0, z1); return P, F[:2 * len(ring)]


def planter(b, ring, top=TOP, foot=UP, *, soil=.09, t=.20, below=.05, joint=True, lod=ALL, every=0.0):
    r = ring_of(Polygon(ring)); h = top - foot; kw = dict(closed=True, curve=30, tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, .06, .35)); R = np.c_[r, np.full(len(r), top)]; b.sweep(R, wall_profile(h, t, below, joint=h if joint else None, back=False, deep=soil + .02 - h), WALL, lod=FINE, **kw)
    b.sweep(R, Profile(0, -h - below).to(0, 0).to(-t, 0), WALL, lod=(1,), **kw); b.sweep(R, Profile(0, -h).to(0, 0), WALL, lod=FAR, **kw)
    g = Polygon(r).buffer(-t * .9, join_style="mitre"); flat(b, g, top - soil, SOIL, lod=FINE, collide=False, tol=.03); flat(b, g, top - .045, SOIL, lod=(1,), collide=False, tol=.08); flat(b, Polygon(r), top - .02, SOIL, lod=FAR, collide=False, tol=.3); b.collide(*sides(ring_of(Polygon(r).simplify(.08)), foot - .3, top)); b.shadow(*prism_mesh(ring_of(Polygon(r).simplify(.35)), foot - .1, top - .02))
    if every: seams(b, r, top, h, every, closed=True)


def drop(b, path, z1, z0=None, m=FORM, lod=ALL, tint=None, **kw): """Face of a retaining wall down into the terrain."""; return b.walls(path, z1, z0, m, closed=False, lod=lod, tint=tint, **kw)


def outer_face(b, path, z1, drop_to, joints=(), m=None, every=0.0, tint=None):
    """Weathered outer face of a retaining wall: groove under the edge as inside, day joints, dark runs. path: outside on the right hand; drop_to: foot, one height per point."""
    q = np.asarray(path, float); lo = np.broadcast_to(np.asarray(drop_to, float), len(q)); h = float(z1 - lo.min()); d = np.diff(q, axis=0); L = np.r_[0, np.cumsum(np.hypot(*d.T))]
    b.sweep(np.c_[q, np.full(len(q), z1)], Profile(-.05, -h).to(0, -h).to(0, -.15).to(-.022, -.15).to(-.022, -.115).to(0, -.115).to(0, 0).to(-.03, 0), m or MOSS, tint=tint, caps=False, lod=FINE, tol=(0, 0, 0), min_out=(0, 0, 0)); b.sweep(np.c_[q, np.full(len(q), z1)], Profile(0, -h).to(0, 0), m or MOSS, tint=tint, caps=False, lod=COARSE, tol=(0, 0, 0), min_out=(0, 0, 0))
    for i in range(len(d)):
        t = d[i] / np.hypot(*d[i]); n = np.array([t[1], -t[0]]) * .003; a, c = q[i] + n, q[i + 1] + n; [b.quad((*a, z - .006), (*c, z - .006), (*c, z + .006), (*a, z + .006), LINE, lod=FINE) for z in joints]; b.collide_quad((*q[i], z1 - h), (*q[i + 1], z1 - h), (*q[i + 1], z1), (*q[i], z1))
    if every:
        for s in np.arange(every, L[-1] - .5, every): i = min(np.searchsorted(L, s, "right") - 1, len(d) - 1); t = d[i] / np.hypot(*d[i]); o = q[i] + t * (s - L[i]) + np.array([t[1], -t[0]]) * .003; a, c = o - t * .006, o + t * .006; b.quad((*a, z1 - h), (*c, z1 - h), (*c, z1 - .15), (*a, z1 - .15), LINE, lod=FINE)


def skirt(b, path, z1, m=FORM, tint=104):
    """Outer face of a retaining wall under a sloping edge, down into the terrain; outside on the right hand of the path."""
    q = np.asarray(path, float); z = np.asarray(z1, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    for i in range(len(q) - 1):
        a, c = q[i], q[i + 1]; n = max(2, int((L[i + 1] - L[i]) / 1.5)); t = np.linspace(0, 1, n); d = (c - a) / (L[i + 1] - L[i]); g = b.ground(a[0] + (c[0] - a[0]) * t + d[1] * .4, a[1] + (c[1] - a[1]) * t - d[0] * .4); lo = float(min(np.min(g) - .6, z[i] - .6, z[i + 1] - .6))
        b.quad((*a, lo), (*c, lo), (*c, z[i + 1]), (*a, z[i]), m, tint=tint, uv=[(L[i], lo), (L[i + 1], lo), (L[i + 1], z[i + 1]), (L[i], z[i])]); b.collide_quad((*a, lo), (*c, lo), (*c, z[i + 1]), (*a, z[i]))


# ================================================================ steel
def bars(p, items, m=BLACK, lod=FINE):
    """Square bars: (x0, x1, z0, z1, half depth), hidden ends left out."""
    for x0, x1, z0, z1, e in items: p.box(x0, x1, -e, e, z0, z1, m, skip="TD" if z1 - z0 > x1 - x0 else "LR", lod=lod)


def arched(w=1.17, h=1.05):
    """Railing panel with an arched head, foot on z = 0. Night photograph (1.0 m wide between the stairs) and telephoto picture of 2009 (1.17 m in the wall opposite Anthropology): same height and drawing, only stretched."""
    p = Part(); e, a, k, f = .024, w / 2, w / 1.17, h / 1.09; rise_ = .115 * f; R = (a * a + rise_ ** 2) / (2 * rise_); oc = lambda x: h - R + np.sqrt(R * R - np.square(x)); ic = lambda x: oc(x) - .13
    bars(p, [(-a, -a + .05, 0, float(oc(a - .025)) - .05, .025), (a - .05, a, 0, float(oc(a - .025)) - .05, .025)]); bars(p, [(s * x * k - .012, s * x * k + .012, .05, float(ic(x * k)) + .02, .012) for s in (-1, 1) for x in (.238, .40)]); bars(p, [(s0 * k, s1 * k, z * f, z * f + .034, .014) for z in (.055, .70) for s0, s1 in ((-.54, -.14), (.14, .54))])
    bars(p, [(s0 * k, s1 * k, z * f - .008, z * f + .008, .008) for z in (.612, .52, .43, .345, .26) for s0, s1 in ((-.228, -.14), (.14, .228))])
    for s in (-1, 1):
        x = np.linspace(.007, a, 6) * s; x = x if s > 0 else x[::-1]; A, B = np.c_[x, ic(x)], np.c_[x, oc(x)]
        for y, d in ((-e, 1), (e, -1)): p.grid(np.stack([np.c_[A[:, 0], np.full(6, y), A[:, 1]], np.c_[B[:, 0], np.full(6, y), B[:, 1]]], 1), BLACK, flip=d < 0, lod=FINE)
        p.grid(np.stack([np.c_[B[:, 0], np.full(6, -e), B[:, 1]], np.c_[B[:, 0], np.full(6, e), B[:, 1]]], 1), BLACK, lod=FINE); p.grid(np.stack([np.c_[A[:, 0], np.full(6, e), A[:, 1]], np.c_[A[:, 0], np.full(6, -e), A[:, 1]]], 1), BLACK, lod=FINE)
    g, z0, z1 = .138 * k, .565 * f, .735 * f; n = np.linspace(g, -g, 5); head = [(float(x), float(ic(x)) - .03) for x in n]
    for y, d in ((-.02, 1), (.02, -1)): r = np.array([(-g, 0), (g, 0), *head]); o = np.array([(-.078, z0), (-.078, z1), (.078, z1), (.078, z0)]); q = lambda a: np.c_[a[:, 0], np.full(len(a), y), a[:, 1]]; p.poly(q(r)[::d], BLACK, holes=[q(o)[::d]], lod=FINE)
    for s in (-1, 1): p.quad((s * g, -.02 * s, 0), (s * g, .02 * s, 0), (s * g, .02 * s, head[0][1]), (s * g, -.02 * s, head[0][1]), BLACK, lod=FINE)
    for u, v, d in (((.078, z0), (.078, z1), 1), ((.078, z1), (-.078, z1), 1), ((-.078, z1), (-.078, z0), 1), ((-.078, z0), (.078, z0), 1)): p.quad((u[0], -.02, u[1]), (v[0], -.02, v[1]), (v[0], .02, v[1]), (u[0], .02, u[1]), BLACK, lod=FINE)
    x = np.linspace(-a, a, 3); zi = [(t, float(ic(t))) for t in x]; zo = [(t, float(oc(t))) for t in x[::-1]]
    for y, d in ((-.02, 1), (.02, -1)):  # from afar: head, middle plate, two rails, posts
        p.poly([(t, y, z) for t, z in zi + zo][::d], BLACK, lod=(1,)); [p.quad(*[(x0, y, c0), (x1, y, c0), (x1, y, c1), (x0, y, c1)][::d], BLACK, lod=(1,)) for x0, x1, c0, c1 in ((-g, g, 0, .9), (-a, a, .64, .70), (-a, a, .05, .10), (-a, -a + .05, 0, .9), (a - .05, a, 0, .9))]
    p.collide_box(-a, a, -.05, .05, 0, h); return p


def level(w=1.03):
    """Railing panel with level rails along the edge of the upper court (photograph of 2005). Its foot stands on z = 0, the kerb."""
    p = Part(); k = w / 1.03; X = lambda x: x * k - w / 2
    bars(p, [(X(0), X(0) + .05, 0, .91, .025), (X(1.03) - .05, X(1.03), 0, .91, .025), (X(.385), X(.385) + .05, .02, .78, .022), (X(.595), X(.595) + .05, .02, .78, .022)]); bars(p, [(X(x) - .01, X(x) + .01, .04, .8, .01) for x in (.17, .33, .70, .86)])
    bars(p, [(X(.03), X(1.0), a, c, .02) for a, c in ((.86, .91), (.78, .815), (.622, .675), (.023, .075))]); bars(p, [(a, c, z - .007, z + .007, .007) for z in (.57, .49, .41, .33, .25) for a, c in ((X(.33), X(.385)), (X(.645), X(.70)))])
    p.collide_box(-w / 2, w / 2, -.04, .04, 0, 1.0); return p


def ladder(w, h=.90):
    """Short piece between the returning panel and the wall of a planter: two posts, rungs between them (seen in the night photograph)."""
    p = Part(); bars(p, [(-w / 2, -w / 2 + .04, 0, h - .05, .025), (w / 2 - .04, w / 2, 0, h - .05, .025)]); p.box(-w / 2, w / 2, -.025, .025, h - .05, h, BLACK, skip="LR", lod=FINE); bars(p, [(-w / 2 + .04, w / 2 - .04, z - .009, z + .009, .009) for z in np.arange(.09, h - .08, .083)]); p.collide_box(-w / 2, w / 2, -.04, .04, 0, h); return p


def step_light():
    """Louvred lamp on the walls of the raised walk, 0.30 x 0.28 m, throwing its light down on the paving; the origin is the middle of its foot."""
    p = Part(); m = "metal_taupe_light"; p.box(-.15, .15, -.07, 0, .25, .28, m, skip="B", lod=FINE); p.box(-.15, .15, -.07, 0, 0, .02, m, skip="B", lod=FINE); p.box(-.15, -.128, -.07, 0, .02, .25, m, skip="BTD", lod=FINE); p.box(.128, .15, -.07, 0, .02, .25, m, skip="BTD", lod=FINE)
    p.quad((-.128, -.012, .02), (.128, -.012, .02), (.128, -.012, .25), (-.128, -.012, .25), "sign_dark", lod=FINE); p.quad((-.10, -.045, .245), (.10, -.045, .245), (.10, -.015, .245), (-.10, -.015, .245), "lamp_glow", lod=FINE)
    for z in np.linspace(.03, .205, 5): p.quad((-.128, -.066, z), (.128, -.066, z), (.128, -.026, z + .046), (-.128, -.026, z + .046), m, lod=FINE); p.quad((-.128, -.026, z + .044), (.128, -.026, z + .044), (.128, -.066, z - .002), (-.128, -.066, z - .002), m, lod=FINE)
    p.quad((-.15, -.07, 0), (.15, -.07, 0), (.15, -.07, .28), (-.15, -.07, .28), m, lod=(1,)); p.mark("light", 0, -.12, .1, d=(0, -.4, -1), light="spot"); return p


def rail_along(b, path, unit, w, z, gap=.10):
    """Railing panels evenly spread along a plan path; z: height of the kerb. From afar three long rails, one plate for the two posts between neighbours and one for the uprights in the middle."""
    q = np.asarray(path, float)
    for a, c in zip(q[:-1], q[1:]):
        L = np.hypot(*(c - a)); n = max(1, int(round(L / (w + gap)))); d = (c - a) / L; rot = np.degrees(np.arctan2(d[1], d[0]))
        for i in range(n): b.put(unit, *(a + d * L * (i + .5) / n), z, rot=rot)
        o = np.array([d[1], -d[0]]) * .02
        for g in (1, -1):
            for s0, s1, z0, z1 in [(0, L, .80, .91), (0, L, .62, .67), (0, L, .02, .07)] + [(max(0, L * i / n - .08), min(L, L * i / n + .08), .02, .9) for i in range(n + 1)] + [(L * (i + .5) / n - .05, L * (i + .5) / n + .05, .05, .8) for i in range(n)]: A, B = a + d * s0 + o * g, a + d * s1 + o * g; b.quad(*[(*A, z + z0), (*B, z + z0), (*B, z + z1), (*A, z + z1)][::g], BLACK, lod=(1,))


def plain_rail(b, a, c, h=.9, posts=(0, 1)):
    """Handrail of a stair from afar: a three-sided bar on posts. a, c: foot points of its ends."""
    a, c = np.array(a, float), np.array(c, float); up = np.array([0, 0, h]); b.pipe([a + up, c + up], .025, BLACK, n=(0, 3), caps=False, lod=(1,)); [b.pipe([a + (c - a) * t, a + (c - a) * t + up], .025, BLACK, n=(0, 3), caps=False, lod=(1,)) for t in posts]


def flight(p, w, n, rise, run, *, below=.05, **kw):
    """A flight of steps: up close as the kit builds it, then plain risers and treads, far away a slope."""
    p.steps(w, n, rise, run, STEP, below=below, lod=FINE, **kw); a = w / 2; H = n * rise
    for k in range(n): y, z = -k * run, -k * rise; e = below if k == n - 1 else 0; p.quad((-a, y, z - rise - e), (a, y, z - rise - e), (a, y, z), (-a, y, z), STEP, lod=(1,), tint=118); k < n - 1 and p.quad((-a, y - run, z - rise), (a, y - run, z - rise), (a, y, z - rise), (-a, y, z - rise), STEP, lod=(1,))
    p.quad((-a, -n * run, -H - below), (a, -n * run, -H - below), (a, 0, 0), (-a, 0, 0), STEP, lod=FAR)


# ================================================================ planting
def hedge(b, x0, x1, y0, y1, z0, z1, seed=3):
    """Clipped evergreen hedge on the two planters that hang over the recess: plants of the game stand on the ground, and that lies five metres lower here.
    A dark core, over it a layer of dark single leaves, outside shoots with five or six folded leaves in a spiral."""
    g = np.random.default_rng(seed); c = .055; n = max(2, int((x1 - x0) / .5)); X = np.linspace(x0 + c, x1 - c, n + 1); Y0, Y1, Z1 = y0 + c, y1 - c, z1 - c; S_ = [(Y0 + .05, z0), (Y0, z0 + .2), (Y0, Z1 - .12), (Y0 + .08, Z1), ((Y0 + Y1) / 2, Z1), (Y1 - .08, Z1), (Y1, Z1 - .12), (Y1, z0 + .2), (Y1 - .05, z0)]
    for l, step, t, o in ((0, 1, 26, 0), (1, max(1, n // 3), 84, c * .6), (2, n, 84, c * .6)):
        R = np.array([[(x, y + (o if y > (Y0 + Y1) / 2 else -o) + g.normal(0, .012), z + (o if z > z0 + .3 else 0) + g.normal(0, .012) * (z > z0 + .01)) for y, z in ([S_, [S_[i] for i in (0, 2, 4, 6, 8)], [S_[i] for i in (0, 2, 6, 8)]][l])] for x in np.r_[X[:-1][::step], X[-1]]]); b.grid(R.transpose(1, 0, 2), "leaf_green", tint=t, lod=(l,), flip=True)
        for r, d in ((R[0], -1), (R[-1], 1)): b.poly([(r[0][0], *q[1:]) for q in r][::-d], "leaf_green", tint=t, lod=(l,))
    P, N, T = [], [], []; top = np.array([0, 0, 1.0])
    def leaves(f, a, nn, L, W, bright, fold=.45):
        """Folded leaves: foot, direction, upper side."""
        s_ = np.cross(nn, a); mid = f + a * L * .46 + nn * W * .45; n = nn * .7 + d * .45 + top * .1; P.append(np.stack([f, mid - s_ * W, f + a * L - nn * L * .12, mid + s_ * W], 1).reshape(-1, 3)); N.append(np.stack([n, n + s_ * fold, n, n - s_ * fold], 1).reshape(-1, 3)); T.append(np.repeat(np.clip(bright * g.uniform(.7, 1.28, len(f)), 8, 255), 4))
    for o, u, v, d, dense, under in (((x0, y1, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), (0, 1, 0), 62, 210), ((x0, y0, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), (0, -1, 0), 7, 150), ((x0, y0, z1), (x1 - x0, 0, 0), (0, y1 - y0, 0), (0, 0, 1), 19, 55), ((x0, y0, z0), (0, y1 - y0, 0), (0, 0, z1 - z0), (-1, 0, 0), 58, 200), ((x1, y0, z0), (0, y1 - y0, 0), (0, 0, z1 - z0), (1, 0, 0), 58, 200)):
        o, u, v, d = (np.array(q, float) for q in (o, u, v, d)); area = np.linalg.norm(np.cross(u, v))
        def spots(k):
            """Even spread over the face; towards the upper edges the hedge is rounded."""
            ab = .015 + .97 * np.c_[(np.arange(k) + g.random(k)) / k, np.mod(np.arange(k) * .618034 + g.normal(0, .02, k), 1)]; m = o + ab[:, :1] * u + ab[:, 1:] * v; e = np.minimum.reduce([m[:, 0] - x0, x1 - m[:, 0]]) if d[0] == 0 else np.full(k, 9.0); h = z1 - m[:, 2] if d[2] == 0 else np.minimum(m[:, 1] - y0, y1 - m[:, 1]); r = .09
            for w in (e, h): m -= d * (r - np.sqrt(np.maximum(r * r - np.square(np.maximum(r - w, 0)), 0)))[:, None]
            return m
        k = int(area * under); m = spots(k) - d * g.uniform(.03, .056, (k, 1)); nn = d + g.normal(0, .42, (k, 3)) + top * .25; nn /= np.linalg.norm(nn, axis=1)[:, None]; a = np.cross(nn, g.normal(0, 1, (k, 3))); a[:, 2] += .15; a -= (a * nn).sum(1)[:, None] * nn; a /= np.linalg.norm(a, axis=1)[:, None]; L = g.uniform(.085, .135, (k, 1)); leaves(m - a * L * .5, a, nn, L, L * .28, np.full(k, 58.0), .3)
        k = int(area * dense); deep = g.random(k) ** 1.2; m = spots(k) - d * (.03 + .035 * deep)[:, None]; ax = d * .8 + top * .5 + g.normal(0, .30, (k, 3)); ax /= np.linalg.norm(ax, axis=1)[:, None]; e1 = np.cross(ax, [.31, .77, -.55]); e1 /= np.linalg.norm(e1, axis=1)[:, None]; e2 = np.cross(ax, e1); ph = g.random(k) * 6.283; shoot = g.uniform(.018, .05, k)
        for i in range(6):
            j = np.flatnonzero(g.random(k) < (1 if i < 4 else .6)); w = ph[j] + i * 2.39996 + g.normal(0, .25, len(j)); el = np.radians(g.uniform(5, 40, len(j)) + i * 6); rad = np.cos(w)[:, None] * e1[j] + np.sin(w)[:, None] * e2[j]; a = rad * np.cos(el)[:, None] + ax[j] * np.sin(el)[:, None]; nn = ax[j] * np.cos(el)[:, None] - rad * np.sin(el)[:, None]
            L = g.uniform(.05, .085, (len(j), 1)) * (1.08 - .05 * i); leaves(m[j] + ax[j] * (shoot[j] * (i / 5 - .5))[:, None] + a * .006, a, nn, L, L * g.uniform(.2, .27, (len(j), 1)), 88 + 16.0 * i - 55 * deep[j])
    P, N, T = np.vstack(P), np.vstack(N), np.concatenate(T); N /= np.linalg.norm(N, axis=1)[:, None]; i = np.arange(0, len(P), 4)[:, None]; I = np.vstack([i + [0, 2, 1], i + [0, 3, 2]]); q = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); k = (q * N[I[:, 0]]).sum(1) < 0; I[k] = I[k][:, ::-1]
    b.emit(P, I, N, P[:, :2], "leaf_green", None, T.astype(int), FINE); b.collide_box(x0, x1, y0, y1, z0, z1); b.shadow_box(x0 + .05, x1 - .05, y0 + .05, y1 - .05, z0, z1 - .05)


# ================================================================ the two courts
# where the soil that the ground draws for the beds behind the walls comes up to 2.8 cm through the paving of the lower court, the paving rises
STRIP = (-37.9, -35.5, -33.1, -30.7, -28.3, -25.95)       # along the north-west parapet, 1.3 m wide: broader than what the packer takes for a moulding of the wall and lights with it
BUMPS = ((-11.28, 8.15, .038, .3, .85), (-9.95, 8.40, .026, .2, .6))      # middle, height, as far as full, as far as at all


def swell(u, v):
    """Height of the paving of the lower court."""
    h = np.interp(u, (STRIP[0], STRIP[1], STRIP[-2], STRIP[-1]), (0, .034, .034, 0)) * np.clip(1 - (SLOPE(u) - .25 - v) / 1.32, 0, 1) * (np.asarray(v) < 0)
    for x, y, top, full, end in BUMPS: h = np.maximum(h, top * np.clip((end - np.hypot(u - x, v - y)) / (end - full), 0, 1))
    return LO + h


def courts(b, F):
    grid = lambda V: V - [.205, .05]                        # joints of both courts: night photograph and photograph of 2005
    edge = lambda u, d: (u, float(SLOPE(u)) - .25 - d); strip = [Polygon([edge(p, 0), edge(p, 1.32), edge(q, 1.32), edge(q, 0)]) for p, q in zip(STRIP, STRIP[1:])]; corner = box(-12, 7.2, -7.2, 9.6).intersection(F["lower"]); rest = F["lower"].difference(unary_union([*strip, corner]))
    for g in strip: flat(b, g, swell, PAVE, lod=MID, uv=grid)
    flat(b, corner, swell, PAVE, lod=(0,), uv=grid, cell=.3, collide="cells"); flat(b, corner, swell, PAVE, lod=(1,), uv=grid, cell=.6, collide=False)
    for g, z in ((F["upper"], UP), (F["lower"], LO)):
        near = rest if z == LO else g; flat(b, g, z, PAVE, lod=(), uv=grid); flat(b, near, z, PAVE, lod=(0,), uv=grid, cell=2.4, collide=False); flat(b, near, z, PAVE, lod=(1,), uv=grid, tol=.12 if z != LO else 0, collide=False); flat(b, Polygon(max(get_parts(g.buffer(0)), key=lambda a: a.area).exterior), z, PAVE, lod=FAR, uv=grid, tol=.45, collide=False)
        b.paving.extend([np.round(b.campus(ring_of(a)), 2).tolist() for a in whole(g)])
    b.poly([(4.97, -10.03, UP - .012), (10.545, -10.03, UP - .012), (10.545, -9.86, UP - .012), (4.97, -9.86, UP - .012)], LINE, lod=MID)      # sealed joint towards the footbridge
    # ---- step between the courts: two flights, between them the bay with the arched railing on its kerb
    d = (UP - LO) / 6
    with b.at(2.70, -6.225, UP, rot=-90) as p: flight(p, 3.45, 6, d, .31)
    with b.at(2.35, 6.51, UP, rot=-90) as p: flight(p, 3.82, 6, d, .31)
    b.extrude(BAY, LO - .05, SILL, KERB, top=True, bottom=False); b.collide(*prism_mesh(np.array([(-.25, -1.32), (.28, -1.32), (.28, 2.66), (-.25, 2.66)]), LO, SILL)); [b.collide_box(.28, 1.2, y0, y1, UP - .1, SILL) for y0, y1 in ((-1.32, -.62), (1.93, 2.66))]
    row, side = arched(1.0), arched(.9); [b.put(row, -.04, .655 + 1.115 * i, SILL, rot=90) for i in (-1, 0, 1)]; [b.put(side, .43, v, SILL) for v in (-1.05, 2.36)]; b.put(ladder(.22), .84, -1.19, SILL, rot=90); b.put(ladder(.23), .84, 2.50, SILL, rot=90)
    for (x0, y0), (x1, y1) in (((2.70, -4.62), (1.15, -4.62)), ((2.35, 4.72), (.8, 4.72)), ((2.35, 8.30), (.8, 8.30)), ((2.70, -7.88), (1.15, -7.88))): 
        with b.at(lod=FINE) as p: p.handrail([(x0, y0, UP), (x1, y1, LO + d)], h=.9, mat=BLACK, end=.3)
        plain_rail(b, (x0, y0, UP), (x1, y1, LO + d))
    # ---- planters
    for n, r in PLANTERS.items(): planter(b, r, foot=LO if n.startswith("bay") or n == "hedge W" else UP, every=2.4 if n.startswith("hedge") else 0)
    planter(b, np.vstack([smooth(BIRCH_IN, 3), BIRCH_OUT]), every=2.4)
    planter(b, WING, top=-4.42, foot=LO, t=.24, soil=.08, every=2.4); planter(b, BED_W, top=-4.55, foot=LO, t=.24, soil=.10); planter(b, BED_E, top=-4.55, foot=LO, t=.24, soil=.10); drop(b, [(-1.76, -11.3), (-1.5, -11.3), (-1.5, -9.95), (0, -9.95)], LO - .04, -9.2)
    g = np.array([(-33.3, -8.35, LO + .06), (-28.6, -7.95, LO + .06), (-28.6, -11.3, -4.66), (-33.3, -11.3, -4.79)]); b.poly(g[[3, 2, 1, 0]], SOIL); b.collide(g[[3, 2, 1, 0]], [[0, 1, 2], [0, 2, 3]]); b.bar([(-33.3, -8.35, LO + .05), (-28.6, -7.95, LO + .05)], .12, .12, KERB, lod=MID); b.quad((-33.3, -8.35, LO - .3), (-33.3, -11.3, LO - .3), (-33.3, -11.3, -4.79), (-33.3, -8.35, LO + .06), SOIL, lod=MID)
    hedge(b, .06, 4.91, -9.93, -8.03, TOP - .09, -2.76, 3); hedge(b, 10.60, 13.35, -9.93, -8.03, TOP - .09, -2.76, 5)
    # ---- ramp along Tarbutton Hall, low wall beside it, block between ramp and stair
    along = lambda V: np.c_[C * V[:, 0] - S * V[:, 1], S * V[:, 0] + C * V[:, 1]]; z = lambda u, v: slope(C * u - S * v)
    for g in F["ramp"]: flat(b, g, z, "walk_concrete", uv=along, tint=150)
    flat(b, F["side"], lambda u, v: -4.80 + .125 * (S * u + C * v - 11.2), "walk_concrete", uv=along, tint=150); b.paving.append(np.round(b.campus(ring_of(unary_union([*F["ramp"], F["side"]]).buffer(.01))), 2).tolist())
    rim = np.asarray(ring_of(unary_union([*F["ramp"], F["side"]]).buffer(.01).buffer(-.012).simplify(.01)))[:, :2]; zr = lambda u, v: float(-4.80 + .125 * (S * u + C * v - 11.2)) if S * u + C * v > 11.25 and C * u - S * v < -2.08 else float(z(u, v))
    well = lambda p: S * p[0] + C * p[1] > 11.15
    for p, q in zip(rim, np.roll(rim, -1, 0)): d = (WELL, WELL) if well(p) and well(q) else (zr(*p) - .8, zr(*q) - .8); b.quad((*p, d[0]), (*q, d[1]), (*q, zr(*q)), (*p, zr(*p)), "walk_concrete", lod=MID, tint=150)   # its open edge, down into the ground or into the light well
    way = [(29.1, 4.8), (28.35, 1.5), (27.9, 1.8), (28.1, 3.7), (28.4, 4.75)]
    for p, q in zip(way, way[1:]): b.quad((*p, UP - 1.4), (*q, UP - 1.4), (*q, UP), (*p, UP), "paver_rose", lod=MID)
    drop(b, [pq(-11.7, 11.2), pq(-11.7, 11.4), *LANE], LO, WELL)      # the walk to the main block of Tarbutton Hall ends above the light well behind that block
    b.box(-9.9, .2, 8.45, 8.95, LO - .05, -4.80, KERB, skip="D", collide=True); wall(b, [(4.3, 8.42), (.2, 8.42)][::-1], TOP, TOP - UP, t=.71, below=1.05, joint=TOP - LO, deep=1.0); solid_ring(b, [(.2, 8.42), (4.3, 8.42), (4.3, 9.13), (.2, 9.13)], LO, TOP)
    f = level(); rail_along(b, [(-9.75, 8.7), (.1, 8.7)], f, 1.03, -4.80); rail_along(b, [(-9.76, 13.10), (-10.96, 13.27), (-10.55, 15.80)], f, 1.03, LO)
    # ---- open edges towards the light wells of the Anthropology Building
    drop(b, [(41.0, -2.6), (41.0, 4.62)], UP - .02, -8.6); b.extrude([(40.62, -2.6), (41.0, -2.6), (41.0, 4.62), (40.69, 2.74), (40.62, 2.70)], UP - .02, -4.176, KERB, bottom=False, lod=MID); rail_along(b, [(40.81, -2.60), (40.81, 2.80)], f, 1.0, -4.18, gap=.08)      # ends at the wall of the new wing
    e = [(27.95, 1.75), (28.15, 3.7), (28.45, 4.85)]; rail_along(b, e, f, 1.0, UP); drop(b, e, UP, -9.6, collide=False)
    drop(b, BIRCH_OUT[:4], UP - .06, -9.6, collide=False); drop(b, [(28.45, 4.85), (28.95, 8.15)], UP - .06, -9.6, collide=False)


# ================================================================ walls round the lower court
def west(b):
    t = .5; inner = np.array(SW_IN); nw = np.array([(-23.7, float(SLOPE(-23.7)) - .25), (-38.72, float(SLOPE(-38.72)) - .25)]); path = np.vstack([nw, inner[1:], [(-33.3, -9.95)]])
    wall(b, path[::-1], EDGE, EDGE - LO, t=t, joint=EDGE - LO, deep=.4, collide=False, back=False)
    outl = np.array([(-23.7, float(SLOPE(-23.7)) + .27), (-39.45, float(SLOPE(-39.45)) + .27), (-40.09, -4.3), (-40.09, -8.1), (-39.25, -10.49), (-33.3, -10.49)])      # flat where the wide door is, the parapet above it is curved
    b.poly([(*q, EDGE - .13) for q in np.vstack([outl[::-1], path[:-1] + [0, 0]])][::-1], WALL, tint=118)
    w = b.walls(outl, EDGE - .13, [-11.9, -11.9, -11.9, -11.9, -11.0], FORM, closed=False, name="outer wall", tint=118); door = w[2]
    n = door.recess(Void(3.3, 3.95, depth=.28, passage=False), door.L / 2, -10.8)
    with n.on(n.L / 2, -10.6, -.02) as p: p.quad((-1.64, 0, -.2), (1.64, 0, -.2), (1.64, 0, 3.74), (-1.64, 0, 3.74), "louver", tint=140); p.box(-1.65, 1.65, -.1, 0, -.1, .12, "sign_dark", skip="BD", lod=FINE); p.mark("service", 0, 0, 0, w=3.2)
    for i in (-1.95, 1.95):
        with door.on(door.L / 2 + i, -10.6) as p, p.at(lod=FINE) as q: q.bollard()
    for i in range(len(path) - 1): b.collide(*prism_mesh(ccw(strip_ring(np.array([path[i + 1], path[i]]), t)), LO - .3, EDGE))
    # ---- stair and walk between this wall and the wing of Tarbutton Hall, light well at its corner
    f = lambda u: float(SLOPE(u)) + .25; g = lambda u: .74 - .1715 * (u + 41.27); walk = -7.55
    b.poly([(-35.4, f(-35.4), walk), (-27.0, f(-27.0), walk), (-27.0, g(-27.0), walk), (-35.4, g(-35.4), walk)], "walk_concrete"); b.collide_quad((-35.4, f(-35.4), walk), (-27.0, f(-27.0), walk), (-27.0, g(-27.0), walk), (-35.4, g(-35.4), walk))
    m = (f(-35.4) + g(-35.4)) / 2
    with b.at(-35.4, m + .3, walk, rot=-90 - 9.73) as p: 
        flight(p, 2.4, 17, .1735, .215, below=.6); plain_rail(p, (1.1, 0, 0), (1.1, -3.45, -2.95))
        with p.at(lod=FINE) as q: q.handrail([(1.1, 0, 0), (1.1, -3.45, -2.95)], h=.9, mat=BLACK, end=.25)
    drop(b, [(-27.0, g(-27.0)), (-27.0, f(-27.0))][::-1], walk, -11.6); rail_along(b, [(-26.95, f(-27.0) + .05), (-26.95, g(-27.0))], level(), 1.03, walk)
    b.poly([(-27.0, f(-27.0), -10.95), (-23.8, f(-23.8), -10.95), (-23.8, g(-23.8), -10.95), (-27.0, g(-27.0), -10.95)], "walk_concrete", tint=100); drop(b, [(-25.95, -4.75), (-25.99, -1.88)][::-1], LO - .05, -11.6)


# ================================================================ the plant towards the ravine
def ravine(b):
    lo = -4.85; b.poly([(0, -9.95, lo), (0, -8.06, lo), (3.05, -8.06, lo), (3.05, -7.35, lo), (27.05, -7.35, lo), (27.05, -9.95, lo)], "concrete_smooth", tint=90)
    b.box(0, 3.05, -8.06, -7.35, LO - .42, lo + .02, "concrete_smooth", skip="TBL", tint=90, lod=MID)      # beam under the flight between the courts; neither ceiling nor walls rise over it, they would stand on the lower court
    for x0, x1, z1 in ((0, 4.97, TOP - .13), (4.97, 10.545, UP - .38), (10.545, 27.05, TOP - .13)): b.quad((x0, -9.95, lo), (x1, -9.95, lo), (x1, -9.95, z1), (x0, -9.95, z1), WALL, uv=[(x0, lo - z1), (x1, lo - z1), (x1, 0), (x0, 0)], tint=100)
    x0 = 2.4; e, f = b.walls([(0, -7.35), (x0, -7.35), (27.05, -7.35)], [LO - .40, lo], None, RIB, closed=False, name="metal wall", below=.6); e.uv0, f.uv0 = np.array([.1, 0]), np.array([.1 + x0, 0]); g = lambda u: float(b.ground(u, -7.9)) + .05
    d1 = Door(1.9, 2.15, leaves=2, leaf=Leaf("p", (), handle="lever", stile=.1), mat="metal_panel_dark", depth=.1, frame=.05, mark=False); lv = Window(2.0, 1.5, Louver(.12), frame=.05, mat="metal_panel_dark", depth=.08)
    s = np.linspace(.05, 27.0, 10); path = b.ground(s, np.full(10, -8.2)) + .04; P = np.vstack([np.c_[s, np.full(10, -8.75), path], np.c_[s, np.full(10, -7.36), path + .02]]); i = np.arange(9)[:, None]; I = np.vstack([i + [0, 1, 11], i + [0, 11, 10]]); b.tris(P, I, "walk_concrete", uv=P[:, :2]); b.collide(P, I); [b.quad(p - (0, 0, .3), q - (0, 0, .3), q, p, "walk_concrete", lod=MID) for p, q in zip(P[:9], P[1:10])]; b.paving.append(np.round(b.campus(np.array([(.05, -8.75), (27.0, -8.75), (27.0, -7.36), (.05, -7.36)])), 2).tolist())
    g = lambda u: float(np.interp(u, s, path)) + .02
    for u in (3.6, 16.2): f.put(d1, u - x0, g(u))
    for u in (8.3, 12.2, 20.6, 24.2): f.put(lv, u - x0, -7.05)
    drop(b, [(0, -9.95), (0, -8.06), (0, -7.35)], [lo, LO - .02]); drop(b, [(27.05, -7.35), (27.05, -11.3)], UP - .02)
    # the band of six galvanised pipes hung under the edge, on posts; every second post stands on the ground
    for z in np.linspace(-5.02, -6.12, 6): b.pipe([(.25, -9.80, z), (26.8, -9.80, z)], .045, "hvac", n=(8, 0, 0), caps=False); b.quad((.25, -9.86, z - .045), (26.8, -9.86, z - .045), (26.8, -9.86, z + .045), (.25, -9.86, z + .045), "hvac", lod=(1,))
    for i, u in enumerate(np.linspace(1.0, 26.0, 11)):
        b.box(u - .035, u + .035, -9.90, -9.86, -6.3, lo, "hvac", skip="T", lod=FINE)
        if i % 2: b.pipe([(u + .2, -9.62, float(b.ground(u, -9.6)) - .4), (u + .2, -9.62, lo)], .06, "hvac", n=(10, 3, 0), caps=False)
    b.quad((.25, -9.74, -6.14), (26.8, -9.74, -6.14), (26.8, -9.74, -4.98), (.25, -9.74, -4.98), "hvac", tint=70, lod=(1,)); b.quad((.25, -9.74, -6.14), (26.8, -9.74, -6.14), (26.8, -9.74, -4.98), (.25, -9.74, -4.98), "hvac", tint=100, lod=FAR)
    # ---- wall opposite the Anthropology Building: four pieces of wall, three gates on a kerb; outside old weathered concrete down to the ravine
    top = -3.37; lowest = lambda x0, x1: float(np.min(b.ground(np.linspace(x0, x1, 9), np.full(9, -11.8)))) - .6
    for u0, u1 in PIERS:
        wall(b, [(u0, -11.0), (u1, -11.0)][::-1], top, top - UP, t=.27, joint=top - UP, below=.05, deep=.0, back=False); outer_face(b, [(u0, -11.3), (u1, -11.3)], top, -4.372); b.shadow_box(u0, u1, -11.3, -11.0, UP - .2, top)
    for (_, u0), (u1, _) in zip(PIERS[:-1], PIERS[1:]): b.box(u0, u1, -11.3, -10.97, UP - .02, -4.28, KERB, skip="DLRF", collide=True); b.quad((u0, -11.3, -4.372), (u1, -11.3, -4.372), (u1, -11.3, -4.28), (u0, -11.3, -4.28), MOSS)
    a = arched(); [b.put(a, u, -11.15, -4.28) for u in GATES]; b.quad((36.644, -11.303, -4.372), (36.656, -11.303, -4.372), (36.656, -11.303, top - .15), (36.644, -11.303, top - .15), LINE, lod=FINE)
    q = np.linspace(27.05, 41.0, 3); outer_face(b, np.c_[q, np.full(3, -11.3)], -4.372, [lowest(27, 34), lowest(27, 41), lowest(34, 41)], joints=(-4.50, -6.94), every=4.8)


# ================================================================ raised walk to the north-east
def causeway(b, F):
    un, us = np.r_[np.linspace(40.65, END, 19), _n2[1:, 0]], np.r_[np.linspace(39.8, 65.5, 19), _low[1:, 0]]; N, Q = np.c_[un, np.r_[north(un[:19]), _n2[1:, 1]]], np.c_[us, front(us)]; corridor = F["walk"]; s0 = .62
    mid = np.array([(u, (north(u) + south(u)) / 2) for u in np.linspace(40.9, 67, 60)]); L = np.r_[0, np.cumsum(np.hypot(*np.diff(mid, axis=0).T))]; at = lambda s: np.array([np.interp(s, L, mid[:, 0]), np.interp(s, L, mid[:, 1])])
    def across(s, half): o = at(s); t = at(s + .4) - at(s - .4) if s > .5 else at(1.0) - at(0.0); t /= np.hypot(*t); n = np.array([-t[1], t[0]]); return Polygon([o - t * half - n * 5, o + t * half - n * 5, o + t * half + n * 5, o - t * half + n * 5]), np.arctan2(t[1], t[0]), o
    bands = [across(s0 + 3.05 * k, .325)[0] for k in range(9)]; fields = [g for g in get_parts(corridor.difference(unary_union(bands))) if g.area > .05]
    for k in range(9):
        g, a, o = across(s0 + 3.05 * k, .325); c, s = np.cos(a), np.sin(a); flat(b, corridor.intersection(g), rise, BAND, lod=(0,), collide=False, tint=250, uv=lambda V: np.c_[c * V[:, 0] + s * V[:, 1], (-s * V[:, 0] + c * V[:, 1] - (o @ [-s, c])) / .9])
    for g in fields: k = np.interp(g.centroid.x, mid[:, 0], L); a = across(k, .3)[1]; c1, s1 = np.cos(a), np.sin(a); flat(b, g, rise, FLAG, lod=(0,), collide=False, uv=lambda V: np.c_[c1 * V[:, 0] + s1 * V[:, 1], -s1 * V[:, 0] + c1 * V[:, 1]])
    for g in bands: flat(b, corridor.intersection(g), lambda u, v: rise(u, v) + .025, BAND, lod=(1,), collide=False, tint=250, tol=.06)
    for k in range(5): g = corridor.intersection(across(5.4 * k + 2.4, 3.0)[0]).simplify(.05); flat(b, g, rise, FLAG, lod=(1, 2), tol=.05)
    b.paving.append(np.round(b.campus(ring_of(corridor.simplify(.05))), 2).tolist())
    p, q = np.array([40.97, float(north(40.97))]), np.array([41.42, float(south(41.42))]); zp, zq = float(rise(*p)), float(rise(*q)); b.quad((*p, zp - .3), (*q, zq - .3), (*q, zq), (*p, zp), FLAG, lod=MID)   # its first edge, a finger over the plaza
    # ---- north wall: free-standing, its outer face goes down to the garden of the Anthropology Building
    z = height(N[:, 0], N[:, 1]); wall(b, N, z + 1.0, 1.0, t=.33, joint=1.0, deep=.35, every=2.32); o = strip_ring(N, .33)[len(N):]; zo = np.interp(o[:, 0], N[:, 0], z); skirt(b, o, zo - .347)
    # ---- south wall, clipped hedge behind it, outer wall; both end at the big wall of the plaza of the skeleton sculpture (quad_dooley_plaza.py)
    zs = height(us, Q[:, 1]); wall(b, Q[::-1], zs[::-1] + .78, .78, t=.30, joint=.78, deep=.35, every=2.32)
    uo = np.linspace(41.0, 67.2, 15); O = np.vstack([np.c_[uo, outer(uo)], _out[1:]]); zo = np.interp(O[:, 0], us, zs); [b.sweep(np.c_[O, zo + .74], (Profile(0, -1.24).to(0, 0).to(-.25, 0).to(-.25, -.2), Profile(0, -1.24).to(0, 0).to(-.25, 0), Profile(0, -1.24).to(0, 0))[l], WALL, curve=30, lod=(l,), tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, .05, .35), caps=False) for l in ALL]; skirt(b, O, zo - .5, m=MOSS)  # every corner of the wall above it: a chord would leave a slit
    wall(b, [(39.8, float(south(39.8))), (40.55, -11.0)], UP + .78, .78, t=.25, joint=.78, deep=.3); b.quad((40.55, -11.0, UP - .1), (41.0, -11.3, UP - .1), (41.0, -11.3, UP + .74), (40.55, -11.0, UP + .74), WALL)
    b.poly([(40.55, -11.0, UP + .74), (41.0, -11.3, UP + .74), (41.05, -11.0, UP + .74), (40.75, -10.8, UP + .74)], WALL)
    a, e = np.array([69.72, -.76]), np.array([70.06, -1.08]); inner = O - .22 * _side(O); bed = Polygon(np.vstack([Q + .26 * _side(Q), [a, e], inner[:-1][::-1], [(40.75, -10.95)]])).buffer(0); flat(b, bed, lambda u, v: np.interp(u, us, zs) + .66, SOIL, collide=False, tol=.03)
    part = lambda i, j: (np.array([O[i], O[j], (O[j][0], front(O[j][0]) - .25), (O[i][0], front(O[i][0]) - .25)]), zo[[i, j, j, i]])
    for i, j in ((0, 3), (3, 6), (6, 9), (9, 12), (12, 14)): q, r = part(i, j); b.collide(*sides(q, r - 1.0, r + 1.5))
    for i, j in ((0, 5), (5, 10), (10, 14)): q, r = part(i, j); b.shadow(*prism_mesh(q, r - 1.0, r + .7))
    q = np.vstack([O[[14, 17, 20, 23]], [(69.5, -.75)], [(u, float(front(u)) - .25) for u in (68.5, 67.2)]]); b.collide(*sides(q, -4.0, -1.5)); b.shadow(*prism_mesh(q[[0, 2, 3, 4, 6]], -4.0, -2.3))
    lamp = step_light()
    for u, sd in [(x, -1) for x in (45.4, 52.05, 58.95, 65.5)] + [(x, 1) for x in (41.8, 47.3, 53.6, 59.8)]:
        y = float(front(u) if sd < 0 else north(u)); f = front if sd < 0 else north; r = np.degrees(np.arctan2(f(u + .2) - f(u - .2), .4)); b.put(lamp, u, y, float(rise(u, y)) + .40, rot=r + (180 if sd < 0 else 0))


def banks(b):
    """Foot of the wall between the two courts where the bed beside it slopes down."""
    for (x0, y0), (x1, y1) in (((.281, 14.108), (-.113, 11.804)), ((-.1, 11.785), (4.304, 11.032))): b.quad((x0, y0, -4.86), (x1, y1, -4.86), (x1, y1, -4.41), (x0, y0, -4.41), WALL, lod=MID)


# ================================================================ passage to the street, covered stair of the Anthropology Building
def passage(b):
    z = UP - 11 * .159
    for q0, z0, n, r in ((27.95, UP, 11, .159), (32.4, z, 12, .1575)):
        with b.at(*pq(4.95, q0), z0, rot=170.3) as p:
            flight(p, 3.9, n, r, .265, below=.6, side_mat=WALL)
            for x in (-1.85, 0, 1.85):
                plain_rail(p, (x, 0, 0), (x, -(n - 1) * .265, -(n - 1) * r))
                with p.at(lod=FINE) as q: q.handrail([(x, 0, 0), (x, -(n - 1) * .265, -(n - 1) * r)], h=.9, mat=BLACK, end=.3)
    r = [pq(3.0, 30.6), pq(6.9, 30.6), pq(6.9, 32.4), pq(3.0, 32.4)]; b.poly([(*q, z) for q in r], STEP); b.collide_quad(*[(*q, z) for q in r])
    for p0, p1, tops in ((6.9, 7.2, (-3.35, -3.35, -5.1, -5.1, -6.95)), (2.62, 2.98, (-3.35, -3.9, -5.2, -5.2, -6.95))):
        Q = (27.65, 28.1, 30.6, 32.4, 35.3); m = (p0 + p1) / 2; g = min(float(b.ground(*pq(m, 35.0))), -8.0) - .7
        with b.at(lod=FINE) as p: p.garden_wall([pq(m, q) for q in Q], list(tops), WALL, thick=p1 - p0, base=g, coping=.1, over=.0)
        for i in range(4):
            for A, B, d in ((p0, p1, 1), (p1, p0, -1)): q = [(*pq(A, Q[i]), g), (*pq(A, Q[i + 1]), g), (*pq(A, Q[i + 1]), tops[i + 1]), (*pq(A, Q[i]), tops[i])]; b.quad(*q[::-d], WALL, lod=COARSE)
            b.quad((*pq(p0, Q[i]), tops[i]), (*pq(p1, Q[i]), tops[i]), (*pq(p1, Q[i + 1]), tops[i + 1]), (*pq(p0, Q[i + 1]), tops[i + 1]), WALL, lod=COARSE)
    wall(b, [pq(7.2, 27.65), pq(12.05, 27.65)], -3.35, -3.35 - UP, t=.30, joint=-3.35 - UP, deep=.13 + 3.35 + UP, every=2.32); drop(b, [pq(12.05, 27.95), pq(7.0, 27.95)], -3.48, None); drop(b, [pq(2.98, 27.95), pq(2.3, 27.95)], UP, None, collide=False)
    # ---- white porch over the outer stair of the Anthropology Building: piers on marble plinths, landing at the level of its upper floor, flat roof
    W, M, IN = "stucco_bright", "marble_plain", "stucco_cream"; n, r = 12, (-.49 - UP) / 24; z1 = UP + n * r; fl = -.49
    with b.at(*pq(0, 0), 0, rot=-9.7) as p:
        for q0, z0 in ((25.24, UP), (20.95, z1)):
            with p.at(7.05, q0 - (n - 1) * .265, z0 + n * r, rot=180) as k: flight(k, 2.6, n, r, .265)
        k = [(5.75, 20.95, z1), (8.35, 20.95, z1), (8.35, 25.24 - (n - 1) * .265, z1), (5.75, 25.24 - (n - 1) * .265, z1)]; p.poly(k, STEP); p.collide_quad(*k)
        for x0, x1 in ((5.45, 5.75), (8.35, 8.65)):   # side walls follow the flights
            o = [(25.4, UP - .60), (25.4, UP + 1.15), (22.33, z1 + 1.2), (20.95, z1 + 1.2), (18.04, .71), (18.04, UP - .60)]; p.slab(o[::-1], x0, x1, W, lod=MID); p.slab([o[0], o[1], o[4], o[5]][::-1], x0, x1, W, lod=FAR, skip="R" if x0 < 6 else "L"); p.collide_box(x0, x1, 20.9, 25.4, UP, z1 + 1.2); p.collide_box(x0, x1, 18.0, 20.95, UP, .7)
        for x in (5.81, 8.29): p.handrail([(x, 25.24, UP + r), (x, 22.33, z1)], h=.88, mat=BLACK, kind="wall", end=.3) if False else None
        R = [(5.6, 15.0), (12.02, 15.0), (12.02, 18.04), (5.6, 18.04)]; p.extrude([(x, min(y, 18.03)) for x, y in R], -1.52, fl, W, top=False, bottom=True); p.poly([(*q, fl) for q in R], "walk_concrete", tint=150); p.collide(*prism_mesh(np.array(R), -1.52, fl)); p.shadow_box(5.6, 12.02, 15.0, 18.04, -1.5, fl - .02)
        p.box(5.75, 12.02, 17.78, 17.98, UP - .3, -1.5, IN, skip="TD", collide=True)          # the space under the landing is closed at its back
        for x, y in ((5.98, 15.38), (10.02, 15.38)):
            p.box(x - .38, x + .38, y - .38, y + .38, -3.42, -1.52, W, skip="TD", lod=MID); p.box(x - .43, x + .43, y - .43, y + .43, UP - .02, -3.42, M, skip="D", collide=True, bevel=.012, lod=MID); p.box(x - .38, x + .38, y - .38, y + .38, UP, -1.52, W, skip="TD", lod=FAR)
        for x, y in ((5.82, 15.2), (10.02, 15.2), (5.82, 17.82), (10.02, 17.82)): p.box(x - .16, x + .16, y - .16, y + .16, fl, 3.72, W, skip="TD", collide=True, lod=MID); p.box(x - .16, x + .16, y - .16, y + .16, fl, 3.72, W, skip="TDB", lod=FAR); p.shadow_box(x - .16, x + .16, y - .16, y + .16, fl, 3.7)
        for A, B in (((10.18, 15.12), (12.02, 15.12)), ((12.02, 17.92), (8.65, 17.92))):
            with p.at(lod=FINE) as q: q.garden_wall([A, B], .55, W, thick=.24, base=fl - .03, coping=.05, coping_mat="limestone", over=.02)
            q = np.array([A, B]) + [0, -.12 if A[0] < B[0] else .12]; p.extrude(ccw(strip_ring(q, .24)), fl, .55, W, lod=COARSE)
        u = level(1.0); rail = lambda A, B: rail_along(p, [A, B], u, 1.0, fl); rail((6.0, 15.16), (9.85, 15.16)); rail((5.76, 15.4), (5.76, 17.6))
        rr = [(5.55, 14.75), (10.4, 14.75), (10.4, 18.7), (5.55, 18.7)]; p.deck(rr, 3.70, 3.95, W, top="roof_membrane", under=W); p.shadow_box(5.55, 10.4, 14.75, 18.7, 3.7, 3.95)
        p.sweep(rr, Profile(-.32, 0).to(.02, 0).to(.02, .07).to(-.32, .07).to(-.32, 0), W, z=3.95, closed=True, lod=MID, tint=150, tol=(0, 0, 0), min_out=(0, 0, 0))      # white metal edge, a bright frame in the aerial


# ================================================================ all of it
def build():
    b = Plaza("energy-plant", "Quadrangle Energy Plant and Tull Plaza", osm=["way/171973383", "lidar/5570"], origin=(-34, 131), angle=35.9, floors=(-8.9, LO, UP)); b.services = None; F = floors()
    with b.own(): courts(b, F); west(b); ravine(b); causeway(b, F); banks(b); passage(b)
    b.shadow(*prism_mesh(np.array([(-39.9, -10.2), (0, -10.2), (.3, 8.4), (-23, 8.4), (-39.0, -2.6)]), -11, LO - .02)); b.shadow(*prism_mesh(np.array([(.3, -9.9), (27.2, -9.9), (27.2, -11.2), (40.8, -11.2), (40.8, 3.2), (28, 4.6), (14, 9.8), (.3, 9.8)]), -9, UP - .02))
    for t in ("front of the plant towards the ravine: parapet, band of six pipes and dark ribbed wall from one very small photograph; doors and louvres are placed by guess", "service end at the drive: wall measured, the wide door is guessed from the drive that ends there", "handrails of the stairs between the courts: guessed, the only photograph shows the bay between them",
              "railing on the low wall of the ramp: guessed, same design as at the edge of the court", "stair from the passage down to the street: the upper flight is measured, the lower one and its walls are guessed", "covered stair of the Anthropology Building: floors, roof and steps measured, piers and parapet from one small view in film_mc_modernlang_exterior_07.jpg, its railings guessed",
              "soil and planters of the lower court along Modern Languages: heights measured, the face of the walls from a night photograph", "stair and light well between the lower court and the wing of Tarbutton Hall: from the lidar only", "paving of the raised walk between the pale bands: small flags, laying pattern guessed"): b.note(t)
    b.foot_ok(12, "a plaza on a roof: one walks onto it from the footbridge, the raised walk, the stairs and the ramp; the plant below has only service doors towards the ravine and the drive")
    return b


if __name__ == "__main__": build().save(budget=(45000, 2600, 800), check="--check" in sys.argv)
