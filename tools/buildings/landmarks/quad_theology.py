"""Candler School of Theology: Rita Anne Rollins Building (2008, Emory 2043, OSM way/167837151) and the Pitts Theology Library wing (2014, Emory 2042, way/294784067).

Three frames, all measured on bundle-adjusted photographs (2 to 10 cm) and the lidar roofs:
    P  the library wing and this script's own frame: x along its plaza front, y into the building            origin (-120, 82), 27 degrees
    R  the main bar of the Rollins Building between terrace and Dickey Drive (a Building of its own here)    origin (-138, 97), 38 degrees
    W  its north-east wing with the bow-fronted pavilion                                                     same origin, 46 degrees
Between them the glass commons with the folded roof, in front of it the terrace. z = elevation - 280 m."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import zlib
from contextlib import contextmanager
import numpy as np
import shapely
from shapely.geometry import Polygon, box
from kit import *
from kit import mesh
from kit.classical import _glyphs
from kit.mesh import Geo, prism_mesh
from quad_modern_languages import weathered

CREAM, ROSA, METAL, LIGHT, BASE, CAP, DARK = "stucco_ivory", "marble_rosa", "metal_taupe", "metal_taupe_light", "granite_brown", "granite_pink", "paint_umber"
PALE = 150                                                # tint of the screens on the roof and of the downspouts
OUT = 1.85                                                # overhang of the tiles
LEDGE = dict(h=.05, out=.039, ext=.06, mat=ROSA)
SILL = dict(h=.08, out=.039, ext=.06, mat=CAP)            # in the granite base
G_P = (6.53, 5.97, 5.69, 2.50, 2.31, 1.67)                # grooves in the cream walls
G_R = (4.78, 4.12, 3.83, 1.27, 1.10, .59, -.15, -.42, -3.05, -3.22, -3.75, -4.42, -4.72, -5.58, -5.75, -6.58, -6.75, -7.63, -7.77, -8.55, -9.23, -9.92, -10.18, -10.9)
SLABS = np.array([-12.05, -3.2, -1.68, -.43, .82, 1.92, 3.47, 5.0, 6.48, 8.65])  # level joints of the pink marble
c11, s11, c8, s8 = np.cos(np.radians(11)), np.sin(np.radians(11)), np.cos(np.radians(8)), np.sin(np.radians(8))
R0 = np.array([-9.2282, 21.5369])                         # origin of R (and W) in P


def r2p(u, v): return R0[0] + c11 * u - s11 * v, R0[1] + s11 * u + c11 * v
def p2r(x, y): x, y = x - R0[0], y - R0[1]; return c11 * x + s11 * y, -s11 * x + c11 * y
def w2r(u, v): return c8 * u - s8 * v, s8 * u + c8 * v


#: tone of the tiles by the direction of the slope: the lightest tiles of the campus (1.35 to 1.5 times those of Candler Library, aerial of 2025 and photograph of June 2024), half as light on the slopes away from the sun
AGED = {144: ("roof_tile_pale", 255), 54: ("roof_tile_pale", 240), 234: ("roof_tile_pale", 225), 324: ("roof_tile", 40)}


class Theology(Building):
    """The pink marble is laid with its veins falling to the right at 45 degrees, every slab cut anew; low bands keep them level."""
    thrift = True
    @contextmanager
    def own(self):
        """Walls and windows are painted from afar as the kit does it, but parts drawn by hand in here keep their own middle and far form."""
        keep, self.geo[1], self.geo[2] = self.geo[1:], *self.exact[1:]
        try: yield self
        finally: self.geo[1], self.geo[2] = keep
    def finish(self): super().finish(); weathered(self, ["roof_tile_pale"], AGED)
    def stages(self): """The middle and far form of a finished part of the building, for put()."""; q = Part(); q.geo = [Geo(), self.geo[2].larger(.3, self.exact[1]), self.geo[2].larger(1.0, self.exact[2])]; return q

    def emit(self, P, I, N, UV, mat, tint=None, seed=None, lod=ALL, uv_done=False):
        turn = not uv_done and np.ndim(mat) == 0 and mesh.mat_id(mat) == mesh.MAT[ROSA] and len(P) > 2 and abs(np.asarray(N, float)[0][2]) < .3 and np.ptp(np.asarray(P, float)[:, 2]) > .6
        if turn:
            Q = np.asarray(UV, float) + self._uv; m = (Q.min(0) + Q.max(0)) / 2; k = zlib.crc32(f"{m[0]:.1f}/{np.searchsorted(SLABS, m[1])}".encode()); q = np.array([k & 255, k >> 8 & 255]) / 23.0
            UV, uv_done = np.c_[Q[:, 0] - Q[:, 1], Q[:, 0] + Q[:, 1]] * .70711 + q, True
        own = mesh.WHERE is not None and not mesh._LABEL
        if own:
            f = sys._getframe(1)
            while f.f_back and "kit" in f.f_code.co_filename.replace("\\", "/").split("/")[-2]: f = f.f_back
            mesh._LABEL.append(f"line {f.f_lineno} ({f.f_code.co_name})")
        try: super().emit(P, I, N, UV, mat, tint, seed, lod, uv_done)
        finally: mesh._LABEL.pop() if own else None


# ================================================================ joinery
def sheet(p, x0, x1, z0, z1, y, mat, lod=ALL, tint=None): p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), mat, lod=lod, tint=tint)


class Joinery(Window):
    """Metal and glass in one hole, every bar where it was measured. bars: (x0, z0, x1, z1, width); grids: ([x cuts], [z cuts]) of glass; plates: (x0, x1, z0, z1) of sheet metal;
    doors: (x0, x1, head, leaves); lint: height of the pink stone laid flush over the hole."""
    def __init__(self, w, h, bars, grids, plates=(), doors=(), lint=0.0, frame=.045, **kw):
        super().__init__(w, h, Fixed(1, 1, 0), frame=frame, mullion=.06, mat=METAL, **{"depth": .2, **kw}); self.bars, self.grids, self.plates, self.doors, self.lint = bars, grids, plates, doors, lint
        self.muntin = .03
    def inset2(self): return .04
    @property
    def foot_edge(self): return False
    def _paint(self, p, mat, l):
        """From afar a picture on the closed wall; the pink ledge and the stone over the window are one plate behind it."""
        a, h, m = self.w / 2, self.h, self.sill["mat"] if self.sill and mesh.mat_id(self.sill["mat"]) != mesh.mat_id(mat) else None
        if l == 1 and (m or self.lint): sheet(p, -a - .02, a + .02, -self.sill["h"] if m else 0, h + self.lint, -.055, ROSA if self.lint else m, (1,))
        if l == 2 and mesh.mat_id(mat) != mesh.mat_id(ROSA): sheet(p, -a, a, 0, h, -.08, METAL, (2,))                                   # pale blinds would melt into the plaster
        self._paint_fill(p, l, (0, -.09, -.20)[l])
    def _paint_fill(self, p, l, y):
        a, h = self.w / 2, self.h
        if l == 2:
            sheet(p, -a + .04, a - .04, .04, h - .04, y, self.glass, (2,)); [sheet(p, -a, a, q[2], q[3], y - .13, METAL, (2,)) for q in self.plates]; return
        sheet(p, -a, a, 0, h, y, METAL, (1,))
        for X, Z in self.grids:
            for x0, x1 in zip(X, X[1:]): sheet(p, x0 + .04, x1 - .04, Z[0] + .04, Z[-1] - .04, y - .04, self.glass, (1,))
    def fill(self, p, mat):
        d, a, h, f = self.depth, self.w / 2, self.h, self.frame; yb = d + (.035 if p.flat else .05); g = self.glass
        p.frame(-a, a, 0, h, (f, f, 0 if self.doors else f, f), d, yb, METAL, lod=FINE)
        for x0, z0, x1, z1, w in self.bars: p.mbar(x0, z0, x1, z1, w, d + (.001 if x0 == x1 else .003), yb, METAL)
        for X, Z in self.grids:
            p.panes(X, Z, yb, g)
            for x0, x1 in zip(X, X[1:]): sheet(p, x0 + .02, x1 - .02, Z[0] + .02, Z[-1] - .02, d, g, (1,))
        for x0, x1, z0, z1 in self.plates: sheet(p, x0, x1, z0, z1, d + .02, METAL, FINE)
        sheet(p, -a, a, 0, h, d + .055, METAL, (1,))
        for x0, x1, z1, n in self.doors:
            L = Leaf("gg", (.62,), stile=.12, kick=.32, handle="pull", hmat="aluminium", plate=False, closer=False); xs = np.linspace(x0, x1, n + 1)
            for k in range(n): L.hand = "right" if (k % 2 == 0) == (n > 1) else "left"; L.fine(p, xs[k] + .003, xs[k + 1] - .003, .012, z1, d + .004, self); L.coarse(p, xs[k], xs[k + 1], 0, z1, d, self)
            p.box(x0 - .02, x1 + .02, d - .04, d + .06, 0, .012, "aluminium", skip="BD", lod=FINE); p.mark("door", (x0 + x1) / 2, 0, 0, w=round(x1 - x0, 2), button=False, reader=False, glass=True, h=z1)
        c = self.cell(2)
        if c:
            x0, x1, z0, z1 = c
            for q in [(Z[0], Z[-1], g) for _, Z in self.grids] + [(q[2], q[3], METAL) for q in self.plates]:
                if q[1] - q[0] > .5: sheet(p, x0, x1, max(q[0], z0), min(q[1], z1), 0, q[2], FAR)
            if self.plates or len(self.grids) > 1: sheet(p, x0, x1, z0, z1, .02, METAL, FAR)
        if self.lint:
            e = .06; q = [(-a - e, h), (a + e, h), (a + e, h + self.lint), (-a - e, h + self.lint)]; p.plate(q, .012, ROSA, lod=FINE); p.poly([(x, -.02, z) for x, z in q], ROSA, lod=(1,))


def grid(w, h, xs=(0,), zs=(), *, solid=(), post=.06, bar=.036, f=.045, **kw):
    """The usual window of the School: mullions at xs from the middle, transoms at zs above the sill, closed with sheet metal between the heights in solid."""
    a = w / 2 - f; X = [-a, *xs, a]; Z = [f, *zs, h - f]; G, S, cur = [], [], []
    for lo, hi in zip(Z, Z[1:]):
        if any(q0 < (lo + hi) / 2 < q1 for q0, q1 in solid): S.append((-a, a, lo, hi)); G += [(X, cur)] if cur else []; cur = []
        else: cur = (cur or [lo]) + [hi]
    G += [(X, cur)] if cur else []
    return Joinery(w, h, [(x, Z[0], x, Z[-1], post) for _, Z in G for x in xs] + [(-a, z, a, z, bar) for z in zs], G, S, frame=f, **kw)


TOPZ = (.328, .639, 2.475, 2.821)
def top(w, xs=(0,), **kw): return grid(w, 3.22, xs, TOPZ, sill=LEDGE, **kw)
def low(w, h=2.6, **kw): return grid(w, h, (0,) if w > 1.4 else (), (.335, .665, h - .35), lint=.27, **{"sill": LEDGE, **kw})


# ================================================================ walls
def spans(f, z0, z1, u0=0.0, u1=None):
    """Pieces of side f where nothing is cut into the strip between two heights."""
    u1 = f.L if u1 is None else u1; cut = []; out = []
    for o in f.ops:
        a, c, d, e = o["op"].bounds(); q = getattr(o["op"], "lint", 0) or 0; m = getattr(o["op"], "margin", 0); a, c = a - m, c + m
        if o["v"] + d - (.05 if o["op"].sill else 0) < z1 and o["v"] + e + q > z0: cut.append((o["u"] + a - (.06 if q else 0), o["u"] + c + (.06 if q else 0)))
    x = u0
    for a, c in sorted(cut): out += [(x, min(a, u1))] if min(a, u1) - x > .03 else []; x = max(x, c)
    return out + ([(x, u1)] if u1 - x > .03 else [])


def grooves(f, zs, u0=0.0, u1=None):
    """Reveal channels in the plaster: a dark line with a lit lower lip, stopped by openings."""
    with f.on() as p:
        for z in zs:
            for a, c in spans(f, z - .02, z + .02, u0, u1):
                sheet(p, a, c, z - .011, z + .013, -.007, LIGHT, FINE, 96); sheet(p, a, c, z - .018, z - .011, -.007, CREAM, FINE, 165)      # half dark and a little broad: black and narrow it broke up into dashes from 25 m on
        Z = sorted(zs); k = 0; c = f.L if u1 is None else u1
        while c - u0 > 3.2 and k < len(Z): gap = Z[k + 1] - Z[k] if k + 1 < len(Z) else 9; z = Z[k + (.25 < gap < .35)]; k += 1 + (gap < .35); sheet(p, u0, c, z - .015, z + .015, -.04, LIGHT, (1,), 96)      # from afar two lines close together read as one: over lintels the upper, under sills the lower


def plinth(f, sill=-12.89, turn=True):
    """Base of pink granite with a thin brown cap, between the openings and on below their sills. turn: round the corner at the end of the side."""
    with f.on() as p:
        for z0, z1, out, mat in ((-13.5, sill, .035, BASE), (sill, -12.08, .035, BASE), (-12.08, -12.025, .055, CAP)):
            for a, c in spans(f, z0, z1 - .01): p.box(a, c + (out if turn and c > f.L - .001 else 0), -out, 0, z0, z1, mat, skip="B" if mat == CAP else "BDT", lod=FINE)
        sheet(p, 0, f.L, -12.09, -12.02, -.04, CAP, (1,))


def joints(f, zs, u0=0.0, u1=None, mat=DARK):
    """Level joints between the slabs of pink marble."""
    with f.on() as p:
        for z in zs:
            for a, c in spans(f, z - .01, z + .01, u0, u1): sheet(p, a, c, z - .0035, z + .0035, -.007, mat, FINE, 190)


SQ = Profile(-.05, -.05).to(.05, -.05).to(.05, .05).to(-.05, .05).to(-.05, -.05)


def spout(f, u, foot, ze, zs, shoe=True, straps=3.05):
    """Square downspout: out of the gutter, slanting under the soffit to the wall, down to its shoe."""
    y1, y2 = -.10, -(OUT + .05); pts = [(u, y2, ze - .26), (u, y2, ze - .46), (u, y1, zs - .16), (u, y1, foot + .17)] + ([(u, y1 - .13, foot + .05)] if shoe else [])
    with f.on() as p:
        p.sweep(pts, SQ, LIGHT, up=(1, 0, 0), lod=FINE, tol=(0, 0, 0), min_out=(0, 0, 0), caps=False, tint=PALE); sheet(p, u - .055, u + .055, foot, zs, y1 - .05, LIGHT, (1,), PALE)
        for z in np.arange(zs - 3.35, foot + .5, -straps): p.box(u - .08, u + .08, y1 - .058, 0, z, z + .04, LIGHT, skip="B", lod=FINE, tint=112)
        if shoe: p.disc(u, y1 - .185, foot + .03, .04, .002, "shadow_void")


def eaves(b, W, ze, zs, seams=()):
    """What hangs under the tiles: box gutter with its straps, the dark panels that fall from it to the wall. W: ring of the walls. seams: (side, u) of the joints between the panels."""
    E, G = offset_ring(W, OUT), offset_ring(W, OUT - .07); n = len(W); W = np.asarray(W, float); free = dict(tol=(0, 0, 0), min_out=(0, 0, 0))
    b.sweep(E, Profile(-.07, -.25).to(-.07, -.28).to(.14, -.28).to(.14, -.03).to(.115, -.03).to(.115, -.10).to(-.02, -.10), LIGHT, z=ze, closed=True, lod=FINE, **free)
    b.sweep(E, Profile(-.07, -.28).to(.14, -.28).to(.14, -.03).to(0, -.004), LIGHT, z=ze, closed=True, lod=(1,), **free); b.sweep(E, Profile(.05, -.28).to(.05, -.02).to(0, -.004), LIGHT, z=ze, closed=True, lod=FAR, **free)      # closed against the tiles: no look slips in between
    for i in range(n):
        j = (i + 1) % n; b.quad((*W[i], zs), (*W[j], zs), (*G[j], ze - .25), (*G[i], ze - .25), DARK)
        d = E[j] - E[i]; L = np.hypot(*d); d = d / L; o = np.array([d[1], -d[0]]); m = int(L / .61)
        if m < 1: continue
        t = (np.arange(m) + .5) * L / m; A = E[i] + d * t[:, None] + o * .144; e = .012; V = np.stack([np.c_[A - d * e, np.full(m, ze - .28)], np.c_[A + d * e, np.full(m, ze - .28)], np.c_[A + d * e, np.full(m, ze - .20)], np.c_[A - d * e, np.full(m, ze - .20)]], 1).reshape(-1, 3)
        b.emit(V, (np.array([[0, 1, 2], [0, 2, 3]])[None] + np.arange(m)[:, None, None] * 4).reshape(-1, 3), np.broadcast_to([*o, 0.0], V.shape), V[:, [0, 2]], DARK, lod=FINE)
    for i, u in seams:
        j = (i + 1) % n; d = (W[j] - W[i]) / np.hypot(*(W[j] - W[i])); o = np.array([d[1], -d[0]]); q = W[i] + d * u; e = d * .007; k = o * (OUT - .07); b.quad((*(q - e), zs - .004), (*(q + e), zs - .004), (*(q + k + e), ze - .254), (*(q + k - e), ze - .254), "shadow_void", lod=FINE)


def screen(b, ring, z0, z1, foot, *, slats=True, mat=LIGHT, step=3.4, wide=None, inner_mat="roof_membrane", low=.7):
    """Walls of sheet metal round the machines on the roof: a plain band above and below, slanted blades between them. foot: where they start, below the tiles.
    wide: {side: (u0, u1, z0, z1)} a louvred opening with deeper blades. inner_mat: the roofing turned up on its inside, down to `low` below the top."""
    ring = np.asarray(ring, float); n = len(ring); inner = offset_ring(ring, -.12)
    for i in range(n):
        a, c = ring[i], ring[(i + 1) % n]; d = c - a; L = float(np.hypot(*d))
        with b.at(*a, 0, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as p:
            if not slats: sheet(p, 0, L, foot, z1, 0, mat, tint=PALE)
            else:
                sheet(p, 0, L, z1 - .32, z1, 0, mat, FINE, PALE); sheet(p, 0, L, foot, z0, 0, mat, FINE, PALE); sheet(p, 0, L, foot, z1, 0, mat, (1,), PALE); sheet(p, 0, L, z0, z1 - .32, -.03, mat, (1,), 0); sheet(p, 0, L, foot, z1, 0, mat, FAR, PALE - 30); sheet(p, 0, L, z0, z1 - .32, .07, "sign_dark", FINE); m = max(3, int(round((z1 - .32 - z0) / .145))); s = (z1 - .32 - z0) / m
                for k in range(m): z = z0 + k * s; p.quad((0, 0, z + .012), (L, 0, z + .012), (L, .05, z + s - .035), (0, .05, z + s - .035), mat, lod=FINE, tint=PALE)
                if wide and i in wide:
                    u0, u1, h0, h1 = wide[i]; sheet(p, u0, u1, h0, h1, -.012, "sign_dark", FINE); p.frame(u0 - .05, u1 + .05, h0 - .05, h1 + .05, .05, -.05, 0, mat, lod=FINE, outer=0)
                    for z in np.arange(h0 + .03, h1 - .06, .12): p.quad((u0, -.045, z), (u1, -.045, z), (u1, -.014, z + .075), (u0, -.014, z + .075), mat, lod=FINE)
            for u in np.linspace(0, L, max(1, int(round(L / step))) + 1)[1:-1]: sheet(p, u - .008, u + .008, foot, z1, -.006, "sign_dark", FINE)
            p.collide_quad((0, 0, foot), (L, 0, foot), (L, 0, z1), (0, 0, z1))
        q, r = inner[i], inner[(i + 1) % n]; b.quad((*a, z1), (*c, z1), (*r, z1), (*q, z1), mat, lod=MID, tint=PALE); b.quad((*r, z1 - low), (*q, z1 - low), (*q, z1), (*r, z1), inner_mat, lod=MID, tint=128)
        for t in np.linspace(0, 1, max(1, int(round(L / 7))) + 1)[:-1]: b.pipe([(*(q + (r - q) * t), z1 - .1), (*(q + (r - q) * t), z1 + .45)], .008, "aluminium", n=(4, 0, 0), lod=FINE)


SMALL = {"OF", "FOR"}
# capitals as a few strokes for the middle stage: every stroke four corners (x, z), from 0 to 1 across the letter and up
def _up(x, w=.24, z0=0.0, z1=1.0, x1=None): x1 = x if x1 is None else x1; return [(x - w / 2, z0), (x + w / 2, z0), (x1 + w / 2, z1), (x1 - w / 2, z1)]
def _bar(z, x0, x1, t=.11): return [(x0, z), (x1, z), (x1, z + t), (x0, z + t)]
_BOWL = [[(0, .5), (.38, 0), (.55, .05), (.27, .5)], [(0, .5), (.27, .5), (.55, .95), (.38, 1)]]; _TURN = [[(1 - x, z) for x, z in q[::-1]] for q in _BOWL]; _C = _BOWL + [[(.38, 1), (.5, .93), (.97, .68), (.93, 1)], [(.38, 0), (.95, .12), (.93, .2), (.5, .07)]]
STROKES = dict(A=[_up(.08, .1, x1=.47), _up(.84, .28, x1=.5), _bar(.3, .2, .72, .07)], B=[_up(.24), _up(.7, .26, .52, .98), _up(.78, .28, .02, .5), _bar(.92, .3, .7, .08), _bar(.47, .3, .75, .07), _bar(0, .3, .75, .08)], C=_C, D=[_up(.22)] + _TURN,
               E=[_up(.24), _bar(.91, .3, .93), _bar(.46, .3, .72), _bar(0, .3, .98)], F=[_up(.24), _bar(.91, .3, .97), _bar(.46, .3, .75)], G=_C + [_up(.84, .24, .05, .42)], H=[_up(.2, .22), _up(.8, .22), _bar(.46, .3, .7, .08)], I=[_up(.5, .5)],
               L=[_up(.26), _bar(0, .3, .98)], N=[_up(.13, .09), _up(.87, .09), _up(.8, .26, x1=.2)], O=_BOWL + _TURN, R=[_up(.22), _up(.66, .24, .5, .96), _bar(.92, .3, .66, .08), _up(.86, .26, 0, .5, .56)],
               S=[_up(.76, .4, .08, .9, .24), _bar(.9, .25, .86, .1), _bar(0, .12, .75, .1)], T=[_up(.5, .24), _bar(.9, .03, .97, .1)], U=[_up(.22), _up(.84, .1), _bar(0, .25, .84)], Y=[_up(.5, .26, 0, .5), _up(.5, .26, .45, 1, .16), _up(.5, .1, .45, 1, .88)])


def strokes(p, text, h, x, z, y, width, mat, weight="bold"):
    """One word, or one letter, of capitals in their true places, two triangles to a stroke. x: its left end."""
    G = [_glyphs(text[:k + 1], "STIXGeneral", weight)[1] for k in range(len(text))]; k = width / (G[-1][1] - G[-1][0])
    for i, ch in enumerate(text):
        w = _glyphs(ch, "STIXGeneral", weight)[1]; r = (G[i][1] - G[0][0]) * k; l = r - (w[1] - w[0]) * k
        for q in STROKES[ch]: c = sum(u for u, _ in q) / 4; p.quad(*[(x + l + (r - l) * (c + (u - c) * 1.15), y, z + h * v) for u, v in q], mat, lod=(1,))


def lettering(p, text, cap, small, x, z, width, *, raised=.03, mat="bronze_dark", y=0.0, lod=FINE, weight="bold"):
    """A line of capitals and small capitals, `width` metres long and centred on x."""
    font = "STIXGeneral"; run = []
    for k, w in enumerate(text.upper().split()): run += [(None, .36 * cap)] if k else []; run += [(w, small)] if w in SMALL else [(w[0], cap), (None, .045 * cap), (w[1:], small)]
    nat = [q[1] if q[0] is None else (lambda g: (g[1][1] - g[1][0]) * q[1] / g[2])(_glyphs(q[0], font, weight)) for q in run]; k = width / sum(nat); u = x - width / 2
    for (t, h), n in zip(run, nat):
        if t: p.letters(t, h, mat, x=u, z=z, y=y - (0 if raised else .006), raised=raised, font=font, weight=weight, width=n * k, align="left", lod=lod); strokes(p, t, h, u, z, y - .035, n * k, mat, weight) if raised else None
        u += n * k


# ================================================================ P: the library wing
X0, X1, Y0, Y1, XC, YC = -3.31, 14.82, -24.81, 13.46, 11.5, -19.40


def library(b):
    """Cream box, pink top storey and ground floor; its corner to the right of the plaza front is clad in grey-brown metal."""
    ze, zs = 11.40, 10.85; ring = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]; cols = [5.755 + (k - 2) * 3.47 for k in range(5)]; rows = [-23.22 + 2.85 * k for k in range(13)]
    w = b.walls([(X0, Y0), (XC, Y0), (X1, Y0), (X1, YC), (X1, Y1), (X0, Y1)], z1=zs, z0=[-9.4, -6.4, -6.4, -13.6, -9.4, -9.4], mat=CREAM, name="library"); front, corner, cside, ne, back, sw = w.sides
    w.zone(7.16, 11, ROSA); [f.zone(-14, 1.11, ROSA) for f in (front, sw)]; [(f.zone(-14, 5.67, METAL), f.zone(5.67, 5.96, ROSA, 108)) for f in (corner, cside)]; ne.zone(-14, -12.05, BASE)

    b.quad((-27.9, -26.94, -9.4), (X0, -18.2, -9.4), (X0, -18.2, -3.25), (-27.9, -26.94, -3.25), CREAM, lod=ALL); b.collide_quad((-27.9, -26.94, -9.4), (X0, -18.2, -9.4), (X0, -18.2, -3.25), (-27.9, -26.94, -3.25))  # closes the house under the terrace

    # plaza front
    for x in cols[:4]: front.put(top(2.40), x - X0, 7.32, use="library")
    corner.put(top(2.32, (.64,)), 12.70 - XC, 7.32, use="library")
    for x in cols[:3]: front.put(grid(2.40, 3.79, (0,), (.32, .63, 3.47), sill=LEDGE), x - X0, -2.97, use="library")
    d = lambda p: (p.box(-.25, 1.2, .0, .24, 0, .18, ROSA, skip="B", lod=MID), p.box(-.25, 1.2, -.04, .24, .18, .23, ROSA, skip="B", lod=MID))
    front.put(Joinery(2.40, 4.02, [(-.25, 0, -.25, 3.975, .06), (.17, .23, .17, 3.975, .06), (-1.155, 2.46, .17, 2.46, .05), (-1.155, 3.70, 1.155, 3.70, .036), (-.25, .55, 1.155, .55, .036), (-.25, .86, 1.155, .86, .036)],
                      [([-1.155, -.25], [2.46, 3.70, 3.975]), ([-.25, .17], [.25, .55, .86, 2.46, 3.70, 3.975]), ([.17, 1.155], [.25, .55, .86, 3.70, 3.975])], doors=[(-1.15, -.28, 2.435, 1)], extra=d), cols[3] - X0, -3.2, use="stair")
    for f, u, m in ((corner, 12.70 - XC, .64), (cside, 2.15, -.60)):
        f.put(grid(2.32, 3.11, (m,), (.31, .62, 2.39, 2.74), sill={**LEDGE, "mat": METAL}), u, 2.51, use="library"); f.put(grid(2.32, 3.65, (m,), (.30, .60, 3.33), sill={**LEDGE, "mat": METAL}), u, -2.97, use="library")
        with f.on() as p: [sheet(p, q - .006, q + .006, -3.9, 5.67, -.004, "sign_dark", FINE) for q in ((u + 1.19,) if f is corner else (.93, 3.40))]; [sheet(p, 0, f.L, z - .008, z + .008, -.004, "sign_dark", FINE) for z in (2.31, 1.11)]
    for x in cols[:4]: joints(front, (-.43, -1.68), max(0, x - X0 - 2.3), x - X0 + 2.27)
    with front.on() as p:
        [sheet(p, u - .004, u + .004, .82, 1.11, -.004, DARK, FINE, 190) for u in np.arange(1.9, front.L, 1.9)]
        lettering(p, "Candler School of Theology", .42, .285, 5.755 - X0, 1.79, 7.04, raised=.035)
        with p.at(7.37 - X0, 0, .02) as q: q.camera("bullet")
        with p.at(7.39 - X0, 0, -2.05) as q: q.card_reader()
        with p.at(.59 - X0, 0, -2.8) as q: q.junction_box(0, 0, .13, .2, .05)
    grooves(front, G_P); [spout(front, x - X0, -3.2, ze, zs, straps=2.95) for x in (.52, 10.97)]

    # side toward the terrace, above and before the commons
    for y in rows: sw.put(top(1.71), Y1 - y, 7.32, use="library")
    for y in (-23.27, -20.45): sw.put(grid(1.64, 3.79, (0,), (.32, .63, 3.47), sill=LEDGE), Y1 - y, -2.97, use="library")
    grooves(sw, G_P); joints(sw, (-.43, -1.68), Y1 + 18.9)
    for k, foot in ((0, -3.2), (2, 6.7), (5, 6.75), (8, 6.8), (11, 6.85)): spout(sw, Y1 - rows[k] - 1.425, foot, ze, zs, straps=2.95)

    # side toward the cooling towers
    for y in rows[:2]: cside.put(top(1.71), y - Y0, 7.32, use="library")
    cside.put(grid(1.45, 9.6, (0,), (.33, .66, 3.6, 3.93, 4.62, 6.5, 6.83, 9.25), solid=[(3.93, 4.62)]), 4.42, -4.0, use="stair")
    for k in (2, 3, 4, 5, 6): ne.put(top(1.71), rows[k] - YC, 7.32, use="library")
    ne.put(top(2.0), 11.6 - YC, 7.32, use="library")                                         # alone, over the stair window
    with ne.on() as p: [sheet(p, -4.27 - YC, 8.85 - YC, 7.16, zs, y, CREAM, l, 118) for y, l in ((-.007, FINE), (-.03, (1,)), (-.06, FAR))]      # no windows, no marble: the plaster runs up to the eaves (June 2024)
    for k in (2, 3, 5, 6): ne.put(low(.75, 3.4), rows[k] - YC, 2.6, use="library")
    for y, a in ((-14.67, 1.5), (-12.2, .9), (-9.0, 1.5), (-5.3, 1.5)): ne.put(low(a, 3.8), y - YC, -2.7, use="office")
    for y, z in ((-14.67, -6.55), (-11.7, -7.7), (-5.3, -8.5)): ne.put(low(1.5, -4.7 - z), y - YC, z, use="office")
    zs2 = [.35, .70]; [zs2.extend((q, q + .35, q + 1.1, q + 1.45)) for q in (3.3, 7.6, 11.9)]; ne.put(grid(2.7, 17.4, (-.43, .43), sorted(zs2), solid=[(q + .35, q + 1.1) for q in (3.3, 7.6, 11.9)]), 11.85 - YC, -11.8, use="stair")
    plinth(ne); grooves(cside, G_P[:2]); grooves(ne, G_P + (-3.05, -3.22, -3.75, -4.42, -8.55, -9.23, -9.92, -10.9))
    for k in (0, 5, 8, 11):
        y = rows[k] + 1.425; f, u = (cside, y - Y0) if y < YC else (ne, y - YC); spout(f, u, b.ground(X1 + .3, y) + .03, ze, zs)

    # rear, above the link
    for x in cols: back.put(top(2.40), X1 - x, 7.32, use="library")
    grooves(back, G_P + (-.43, -1.68)); [spout(back, X1 - x, -2.85, ze, zs) for x in (.52, 10.97)]

    b.roof(offset_ring(ring, OUT), z=ze, stages=[stage(pitch=34.8, to=15.36)], mat="roof_tile_pale", tint=255, deck="roof_gravel", tiles=dict(seg=2), name="library")
    eaves(b, ring, ze, zs, [(0, x - X0) for x in (-1.3, 5.6, 12.3)] + [(1, 4.6 + 5.7 * k) for k in range(6)] + [(2, u) for u in (2.5, 9.2, 16.1)] + [(3, Y1 + 20.2 - 5.7 * k) for k in range(6)])
    S = [(.2, -21.5), (11.05, -21.5), (11.05, 9.7), (.2, 9.7)]; screen(b, S, 15.65, 17.43, 14.85, wide={0: (.52, 10.15, 15.70, 16.14)}); b.poly([(x, y, 17.07 - .0171 * x) for x, y in S], "roof_membrane"); b.shadow(*prism_mesh(S, 14.5, 17.43)); b.collide([(x, y, 17.07) for x, y in S], [[0, 1, 2], [0, 2, 3]])


# ================================================================ R and W: the Rollins Building
A, B, C, D, E, F, G, H, I = (-23.99, -19.82), (-5.84, -19.82), (-5.84, -2.760), w2r(.25, -1.92), w2r(.25, -5.35), w2r(22.74, -5.35), w2r(22.74, 8.80), w2r(19.70, 8.80), w2r(19.70, 13.02)
J, K, L = (-5.84, 12.327), (-5.84, 21.0), (-23.99, 21.0); YP = 17.35                                                                                                                   # YP: where the pink corner bays end


ROOM = ("library", "office", "library", "classroom")


def rollins(b):
    ze, zs = 9.45, 8.95; ring = [A, B, C, D, E, F, G, H, I, J, K, L]; cols = [-14.91 + (k - 2) * 3.46 for k in range(5)]; rows = [19.1 - 3.093 * k for k in range(13)]
    w = b.walls([A, B, C, D, E, F, G, H, I, J, (-5.84, YP), K, L, (-23.99, YP)], z1=zs, z0=[-9.95, -3.9, 3.0, 3.0, -13.6, -13.6, -13.6, -13.6, -13.6, -13.6, -13.6, -13.6, -13.6, -13.6], mat=CREAM, name="rollins")
    se, over, cd, de, south, end, gh, hi, nw, jk, jk2, drive, sw0, sw = w.sides; low_sides = [south, end, gh, hi, jk, jk2, drive, sw0, sw]
    w.zone(5.31, 9, ROSA); [f.zone(1.07, 9, ROSA) for f in (jk2, drive, sw0)]; [f.zone(-14, -12.05, BASE) for f in low_sides]
    two = lambda a: grid(a, 7.45, (0,), (.34, .69, 2.17, 2.52, 4.19, 4.518, 4.829, 6.665, 7.011), solid=[(2.52, 4.19)], sill=LEDGE)                                                    # fourth and fifth floor in one frame
    slit = grid(1.05, 8.09, (), (.35, .67, 3.42, 3.72, 5.52, 5.84, 6.17, 7.72), solid=[(3.72, 5.52)], sill=LEDGE, lint=.27)
    N, M = 1.07, 1.75

    # Dickey Drive
    for k, x in enumerate(cols): drive.put(two(2.50), -5.84 - x, 1.23, use=ROOM[k % 4])
    for x in (-14.91 - 6.92, -14.91 + 6.92): drive.put(slit, -5.84 - x, -8.52, use="office"); drive.put(low(1.05, 2.57, sill=SILL), -5.84 - x, -12.80, use="office")
    gate(b, drive); approach(b)
    grooves(drive, [z for z in G_R if z < 1]); joints(drive, (1.92, 3.47, 5.0, 6.48, 8.65)); [spout(drive, -5.84 - x, -13.0, ze, zs) for x in (-9.72, -20.10)]

    # terrace end
    for x in cols: se.put(top(2.50), x + 23.99, 5.46, use="library")
    for x in cols[:2]: se.put(low(1.08, 2.59), x + 23.99, 1.24, use="classroom")
    se.put(low(1.5, 2.65), -21.83 + 23.99, -3.03, use="classroom"); se.put(low(1.10, 2.65), -18.39 + 23.99, -3.03, use="classroom"); se.put(low(1.5, 2.8), -21.83 + 23.99, -7.6, use="office")
    with se.on() as p: lettering(p, "Rita Anne Rollins Building", .24, .165, -22.065 + 23.99, .10, 3.17, raised=.02)
    grooves(se, [z for z in G_R if z > -8]); joints(se, (6.48, 8.65)); spout(se, -20.08 + 23.99, -3.2, ze, zs); spout(se, -9.72 + 23.99, 4.6, ze, zs)

    # the long side
    sw0.put(two(1.85), 21.0 - rows[0], 1.23, use="office"); sw0.put(low(.95), 21.0 - rows[0], -3.03, use="office"); sw0.put(low(N, 3.74), 21.0 - rows[0], -8.52, use="classroom"); sw0.put(low(M, 2.44, sill=SILL), 21.0 - rows[0], -12.67, use="classroom")
    for k in range(1, 13):
        u = YP - rows[k]; sw.put(top(1.63), u, 5.46, use=ROOM[k % 4]); sw.put(low(M if "xnnwwnnwnwwnn"[k] == "w" else N), u, 1.20, use=ROOM[(k + 1) % 4]); sw.put(low(M if "nwnnwwnnwwnnn"[k] == "w" else N), u, -3.03, use=ROOM[(k + 2) % 4])
        sw.put(low(M if "nwwnwwwwnnwnn"[k] == "w" else N, 3.74), u, -8.52, use="classroom")
        if k < 7: sw.put(low(M, 2.44, sill=SILL), u, -12.67, use="classroom")
    grooves(sw0, [z for z in G_R if z < 1]); grooves(sw, G_R); joints(sw0, (1.92, 3.47, 5.0, 6.48, 8.65)); joints(sw, (6.48, 8.65)); spout(sw, .12, b.ground(-24.3, YP) + .03, ze, zs)
    for k in (2, 5, 8, 10): y = rows[k] - 1.55; spout(sw, YP - y, b.ground(-24.3, y) + .03, ze, zs)

    # above the commons, and the corner beside the pavilion
    for y in (-18.02, -14.93, -11.83, -8.74, -5.65): over.put(top(2.1), y + 19.82, 5.46, use="library")
    grooves(over, (4.78,)); joints(over, (6.48, 8.65)); jk.put(top(2.0), 16.0 - J[1], 5.46, use="office"); jk.put(low(1.9), 14.9 - J[1], 1.20, use="office"); jk.put(low(1.9), 14.9 - J[1], -3.03, use="office"); jk.put(low(1.0, 2.8), 14.9 - J[1], -7.35, use="classroom")
    jk2.put(two(1.85), 19.1 - YP, 1.23, use="office"); jk2.put(low(.95), 19.1 - YP, -3.03, use="office"); jk2.put(low(.95, 3.74), 19.1 - YP, -8.52, use="classroom"); grooves(jk, [z for z in G_R if z > -8]); grooves(jk2, [z for z in G_R if z < 1]); joints(jk2, (1.92, 3.47, 5.0, 6.48, 8.65))

    # wing W: the wall above the pavilion, its north-east end, the hidden side
    bay = [17.80 - 3.04 * k for k in range(7)]
    for k, x in enumerate(bay):
        u = 19.70 - x; nw.put(top(2.12), u, 5.46, use="office"); nw.put(low(1.6 if "nnwwwnn"[k] == "w" else 1.0), u, 1.20, use=ROOM[(k + 1) % 4]); nw.put(low(1.6 if "nwwnwwn"[k] == "w" else 1.0), u, -3.03, use=ROOM[(k + 2) % 4]); nw.put(low(1.6 if "nwwnnwn"[k] == "w" else 1.0, 2.75), u, -7.35, use="classroom")
    grooves(nw, [z for z in G_R if z > -7.9]); joints(nw, (6.30,)); [spout(nw, 19.70 - x, -7.95, ze, zs) for x in (19.55, 10.3)]
    for v in (-3.4, .2, 3.6, 7.0): end.put(top(2.1), v + 5.35, 5.46, use="classroom")
    zt = [.35, .70]; [zt.extend((q, q + .35, q + 1.25, q + 1.60)) for q in (3.2, 7.4, 11.7)]; end.put(grid(2.7, 16.5, (-.43, .43), sorted(zt), solid=[(q + .35, q + 1.25) for q in (3.2, 7.4, 11.7)]), 12.70, -12.5, use="stair")
    end.put(low(1.1, 4.7), 1.6, -8.4, use="stair"); steel = Leaf("p", (), stile=.09, kick=.12, handle="lever")
    for u in (1.6, 9.45): end.put(Door(1.05, 2.85, leaves=1, leaf=steel, transom=.55, mat=METAL, depth=.16), u, -12.95, use="hall")
    end.put(Window(.9, 1.5, Louver(mat=METAL), mat=METAL, frame=.05, depth=.12), 3.30, -10.9)
    for x in bay[:6]: south.put(top(2.12), x - .25, 5.46, use="library")
    for f in (end, gh, hi): grooves(f, G_R); joints(f, (6.48, 8.65))
    grooves(south, [z for z in G_R if z > 0]); joints(south, (6.48, 8.65)); spout(end, 10.35, -12.92, ze, zs)

    plinth(end, turn=False); plinth(jk2); plinth(drive); plinth(sw0, -12.76, False); plinth(sw, -12.76, False)
    b.roof(offset_ring(ring, OUT), z=ze, stages=[stage(pitch=34.8, to=13.42)], mat="roof_tile_pale", tint=255, deck="roof_gravel", tiles=dict(seg=2), name="rollins")
    eaves(b, ring, ze, zs, [(0, x + 23.99) for x in (-21.87, -15.05, -8.2)] + [(1, 5.0), (1, 11.2), (4, 5.2), (4, 11.4), (4, 17.5), (5, 4.6), (5, 10.4), (8, 5.4), (8, 11.6), (8, 17.7), (9, 4.9), (10, 2.15), (10, 9.0), (10, 15.9)] + [(11, 3.45 + 6.186 * k) for k in range(6)])
    S = [(-20.6, -16.3), (-9.6, -16.3), (-9.6, 17.4), (-20.6, 17.4)]; screen(b, S, 13.68, 15.62, 12.75); b.poly([(*q, 15.1) for q in S], "roof_gravel"); b.shadow(*prism_mesh(S, 12.5, 15.62))
    T = [(-9.6, .014), w2r(3.9, 1.35), w2r(3.9, -1.6), w2r(18.9, -1.6), w2r(18.9, 5.1), w2r(16.1, 5.1), w2r(16.1, 9.2), (-9.6, 7.941)]; screen(b, T, 0, 13.97, 12.75, slats=False); b.poly([(*q, 13.55) for q in T], "roof_gravel", uv=np.array(T) @ np.array([[-s8, c8], [c8, s8]])); b.shadow(*prism_mesh(T, 12.5, 13.97))


def cut_panes(p, reg, X, Z, y, glass="glass_window", k=0.0):
    """Panes between the cuts X and Z, trimmed to the outline reg."""
    for i in range(len(X) - 1):
        for j in range(len(Z) - 1):
            q = reg.intersection(box(X[i], Z[j], X[i + 1], Z[j + 1]))
            if q.geom_type == "Polygon" and q.area > 1e-3: r = np.array(q.exterior.coords)[:-1]; p.pane(r if q.exterior.is_ccw else r[::-1], y, glass, k=k + i * 7.3 + j * 3.1)


def gate(b, f):
    """The great arch toward Dickey Drive: lunette and metal panel a little behind the wall, under it a recess with a tall glass wall and the metal portal of the Center for Ethics."""
    r, zc, foot = 2.73, -3.28, -13.0; u0 = -5.84 + 14.91; hole = Void(2 * r, r + zc - foot + .04, shape="round", depth=.65, reveal=ROSA, surround=(P.flat(.285, .035), ROSA)); hole.margin = .285; f.put(hole, u0, foot - .04)
    t = np.linspace(0, np.pi, 25); arc = [(r * np.cos(q), zc + r * np.sin(q)) for q in t]; lune = Polygon([(-r, -2.98), (r, -2.98)] + [q for q in arc if q[1] > -2.98])
    with f.on(u0, 0) as p:
        for s in (-1, 1): x0, x1 = sorted((s * r, s * (r + .285))); p.box(x0, x1, -.035, .65, -13.5, foot - .04, ROSA, skip="TBD", lod=FINE); sheet(p, x0, x1, foot, zc, (0, -.035, -.1)[1], ROSA, (1,)); sheet(p, x0, x1, foot, zc, -.13, ROSA, FAR)
        p.marc(0, zc, r + .1425, .285, 0, 180, -.035, -.035, ROSA, n=8, lod=(1,)); p.marc(0, zc, r + .1425, .285, 0, 180, -.13, -.13, ROSA, n=6, lod=FAR)
        # joints of the archivolt
        for z in (-3.33, -5.1, -7.0, -8.8, -10.55):
            for s in (-1, 1): sheet(p, *sorted((s * r, s * (r + .285))), z - .004, z + .004, -.039, DARK, FINE, 190)
        for q in np.radians([30, 60, 90, 120, 150]): c, s = np.cos(q), np.sin(q); p.quad(*[(c * a - s * e, -.039, zc + s * a + c * e) for a, e in ((r, -.004), (r + .285, -.004), (r + .285, .004), (r, .004))], DARK, lod=FINE, tint=190)
        # lunette
        y = .35; posts = (1.42, 1.88); X = [-r, -posts[1], -posts[0], 0, posts[0], posts[1], r]; Z = [-2.98, -2.69, -2.38, 0]
        for i in (0, 2, 3, 5): cut_panes(p, lune, X[i:i + 2], Z, y + .07, k=i)
        p.poly([(x, y + .02, z) for x, z in np.array(lune.exterior.coords)[:-1]][:: 1 if lune.exterior.is_ccw else -1], "glass_window", lod=COARSE)
        p.marc(0, zc, r - .025, .05, 6.3, 173.7, y, y + .08, METAL, n=20)
        for s in (-1, 1): x0, x1 = sorted((s * posts[0], s * posts[1])); h = zc + np.sqrt(r * r - posts[0] ** 2); p.box(x0, x1, y - .02, y + .08, -3.0, h, METAL, skip="BTD", lod=FINE, tint=PALE); sheet(p, x0, x1, -3.0, h, y - .02, METAL, (1,), PALE)
        p.mbar(0, -2.98, 0, zc + r, .06, y + .001, y + .07, METAL); [p.mbar(-r, z, r, z, .036, y + .003, y + .07, METAL) for z in Z[1:3]]
        # metal panel and the soffit under it
        sheet(p, -r, r, -4.71, -2.97, y, METAL, ALL, 135); [sheet(p, -r, r, z - .006, z + .006, y - .004, "sign_dark", FINE) for z in (-3.21, -4.34)]
        p.quad((-r, 1.95, -4.71), (r, 1.95, -4.71), (r, y, -4.71), (-r, y, -4.71), METAL, tint=100)
        # tall glass wall and its returns
        zs = [foot, -8.54, -8.20, -7.87, -5.17, -4.71]; gx = [-r, -1.39, 0, 1.39, r]; p.panes(gx, zs[1:], 1.9, "glass_curtain"); p.panes([-r, -1.39], [foot, -12.5, -10.0, -8.54], 1.9, "glass_curtain"); p.panes([1.39, r], [foot, -12.5, -10.0, -8.54], 1.9, "glass_curtain"); p.panes([-1.39, 1.39], [-9.6, -8.54], 1.9, "glass_curtain"); sheet(p, -r, r, foot, -4.71, 1.9, "glass_curtain", COARSE)
        for s in (-1, 1): x0, x1 = sorted((s * 1.39, s * 1.85)); p.box(x0, x1, 1.78, 1.9, foot, -4.71, METAL, skip="BTD", lod=FINE, tint=PALE); sheet(p, x0, x1, foot, -4.71, 1.78, METAL, (1,), PALE)
        p.box(-.03, .03, 1.84, 1.9, -9.45, -4.71, METAL, skip="BTD", lod=FINE); [p.box(-r, r, 1.85, 1.9, z - .02, z + .02, METAL, skip="BLR", lod=FINE) for z in zs[1:5] + [-10.0, -12.5]]; [sheet(p, -r, r, z - .03, z + .03, 1.86, METAL, (1,)) for z in (-8.37, -5.17)]
        for s in (-1, 1):
            with p.at(s * r, .65 if s < 0 else 1.9, 0, rot=90 if s < 0 else -90) as q:
                sheet(q, 0, 1.25, foot, -4.71, 0, "glass_curtain", COARSE); q.panes([0, 1.25], [foot, -12.5, -10.0, -8.54, -8.20, -7.87, -5.17, -4.71], 0, "glass_curtain"); [q.box(0, 1.25, -.04, 0, z - .02, z + .02, METAL, skip="BLR", lod=FINE) for z in (-12.5, -10.0, -8.54, -8.20, -7.87, -5.17)]; q.collide_quad((0, 0, foot), (1.25, 0, foot), (1.25, 0, -4.7), (0, 0, -4.7))
        p.collide_quad((-r, 1.9, foot), (r, 1.9, foot), (r, 1.9, -4.7), (-r, 1.9, -4.7)); [p.quad((x0, y0, foot), (x1, y0, foot), (x1, y1, foot), (x0, y1, foot), "walk_concrete", lod=FINE) for x0, x1, y0, y1 in ((-r, r, -.006, 1.2), (-r, -1.96, 1.2, 1.9), (2.01, r, 1.2, 1.9))]; p.quad((-r, -.006, foot), (r, -.006, foot), (r, 1.9, foot), (-r, 1.9, foot), "walk_concrete", lod=COARSE); p.quad((-r, -.006, foot - .3), (r, -.006, foot - .3), (r, -.006, foot), (-r, -.006, foot), "walk_concrete", lod=FINE); p.collide_quad((-r, -.3, foot), (r, -.3, foot), (r, 1.95, foot), (-r, 1.95, foot))
    portal(b, [f.point(u0 - 1.96, -1.9), f.point(u0 - 1.96, -1.2), f.point(u0 + 2.01, -1.2), f.point(u0 + 2.01, -1.9)], foot, -9.45, (.55, 3.45), -10.21, Door(2.9, 2.44, leaves=2, leaf=Leaf("gg", (.60,), stile=.13, kick=.36, handle="long", plate=False), side=.40, side_light=Fixed(1, [.2, .33], .04), mat=METAL, frame=.045, depth=.02, use="lobby"), "Center for Ethics")
    with f.on(u0, 0) as p:
        with p.at(-1.86, 1.2, -11.96) as q: q.box(-.07, .07, -.02, 0, -.07, .07, "bronze_dark", skip="B", lod=FINE)
        p.disc(-1.59, 1.2, -11.95, .08, .02, "aluminium", 12)


def portal(b, path, foot, top, hole, head, door, text=None, strips=(), z0=None, tint=114, depth=.42):
    """Metal box round a door, standing before a glass wall. path: plan from its left rear corner round the front; hole: (u0, u1) of the opening in its front; strips: u of the upright lamps."""
    w = b.walls(path, z1=top, z0=foot - .35, mat=LIGHT, closed=False, shadow=False, name="portal", tint=tint, lod=FINE); f = w[1]; W = hole[1] - hole[0]; um = (hole[0] + hole[1]) / 2; n = f.recess(Void(W, head - foot + .03, depth=depth, reveal=LIGHT), um, foot - .03); n.run.levels = FINE; n.put(door, n.L / 2, foot, use="lobby")
    ring = np.array(path); b.poly(np.c_[ring, np.full(4, top)], LIGHT, tint=tint); zd = foot + door.h
    for k in (0, 2): b.quad((*path[k], foot - .1), (*path[k + 1], foot - .1), (*path[k + 1], top), (*path[k], top), LIGHT, lod=COARSE, tint=tint)
    with f.on() as p:
        a, c = hole; sheet(p, 0, a, foot - .1, top, 0, LIGHT, (1,), tint); sheet(p, c, f.L, foot - .1, top, 0, LIGHT, (1,), tint); sheet(p, a, c, zd, top, -.02, LIGHT, (1,), tint); sheet(p, 0, f.L, foot - .1, top, 0, LIGHT, FAR, tint)
        p.quad((a, 0, foot), (a, depth, foot), (a, depth, zd), (a, 0, zd), LIGHT, lod=(1,), tint=tint - 25); p.quad((c, depth, foot), (c, 0, foot), (c, 0, zd), (c, depth, zd), LIGHT, lod=(1,), tint=tint - 25)
    with f.on(um, foot) as v, v.at(use="lobby", floor=0) as p:
        q = door.painted(LIGHT, tint, 1); p.put(q, 0, depth - .02, 0, lod=(1,), col=False, marks=False); sheet(p, -W / 2 + .1, W / 2 - .1, 0, door.h, -.14, door.glass, FAR)
    with n.on(n.L / 2, 0) as p: p.box(-W / 2, W / 2, -(depth - .13), 0, zd, head, LIGHT, skip="BLRT", lod=FINE, tint=tint)
    with n.on(n.L / 2, 0) as p:
        if text: lettering(p, text, .13, .095, 0, zd + .11, 1.72, raised=.0, y=-(depth - .13) - .004)
    with f.on() as p:
        for u in strips: p.box(u - .045, u + .045, -.03, 0, foot + 1.05, foot + 2.45, LIGHT, skip="B", lod=FINE); sheet(p, u - .035, u + .035, foot + 1.08, foot + 2.42, -.034, "lamp_glow", MID); p.mark("light", u, -.1, foot + 1.75, light="sconce")
    with b.at(0, 0, 0) as p: q = [f.point(hole[0]), f.point(hole[1]), f.point(hole[1], -depth), f.point(hole[0], -depth)]; b.poly([(*k, foot + .004) for k in q], "step_stone", lod=FINE); b.collide([(*k, foot) for k in q], [[0, 1, 2], [0, 2, 3]])
    return f


# ================================================================ before the doors on Dickey Drive
def approach(b):
    """Three steps from the walk up to the landing (lidar: 13.05 down to 13.55 under zero), sloping cheeks at the two planted islands, two pairs of black rails."""
    w, y0, y1 = 17.9, -.4, -1.1
    with b.at(-9.2, 24.62, -13.05, rot=181.19) as p:
        with p.at(lod=FINE) as t: t.steps(w, 3, rise=.167, run=.35, mat="walk_concrete", landing=.4, below=.35)
        e = w / 2; p.quad((-e, 0, 0), (e, 0, 0), (e, 1.8, 0), (-e, 1.8, 0), "walk_concrete"); p.collide([(-e, -.4, 0), (e, -.4, 0), (e, 1.8, 0), (-e, 1.8, 0)], [[0, 1, 2], [0, 2, 3]])   # the walk behind the steps: the drawn ground only reaches its height 1.5 m further in
        for u, v in (((e, 0), (e, 1.8)), ((e, 1.8), (-e, 1.8)), ((-e, 1.8), (-e, 0))): p.quad((*u, -.5), (*v, -.5), (*v, 0), (*u, 0), "walk_concrete", lod=MID)
        a = w / 2 + .1; p.quad((-a, -.4, 0), (a, -.4, 0), (a, .14, 0), (-a, .14, 0), "walk_concrete", lod=COARSE); p.quad((-a, -1.2, -.53), (a, -1.2, -.53), (a, -.4, 0), (-a, -.4, 0), "walk_concrete", lod=FAR)
        for k in range(3): y, z = -.4 - .35 * k, -.167 * k; p.quad((-a, y, z - .167 - .3 * (k == 2)), (a, y, z - .167 - .3 * (k == 2)), (a, y, z), (-a, y, z), "walk_concrete", lod=(1,), tint=112); k < 2 and p.quad((-a, y - .35, z - .167), (a, y - .35, z - .167), (a, y, z - .167), (-a, y, z - .167), "walk_concrete", lod=(1,))
        q = [(-1.5, -.27), (-1.14, -.26), (-.34, .16), (.14, .17)]
        for s in (-1, 1):
            x0, x1 = sorted((s * w / 2, s * (w / 2 + .2))); side = [(-1.5, -1.0)] + q + [(.14, -1.0)]
            p.poly([(x1, y, z) for y, z in [(-1.5, -1.0), (.14, -1.0)] + q[::-1]], "walk_concrete", lod=FINE); p.poly([(x0, y, z) for y, z in [(.14, -1.0), (-1.5, -1.0)] + q], "walk_concrete", lod=FINE)
            for (ya, za), (yb, zb) in zip(side, side[1:]): p.quad((x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb), "walk_concrete", lod=FINE)
            p.quad((x0, -1.45, -.27), (x1, -1.45, -.27), (x1, -.2, .17), (x0, -.2, .17), "walk_concrete", lod=(1,)); p.quad((x0, -1.45, -1.0), (x1, -1.45, -1.0), (x1, -1.45, -.27), (x0, -1.45, -.27), "walk_concrete", lod=(1,))
            p.collide_quad((x0, .14, -1), (x0, -1.5, -1), (x0, -1.5, -.1), (x0, .14, .2)); p.collide_quad((x1, -1.5, -1), (x1, .14, -1), (x1, .14, .2), (x1, -1.5, -.1))
        for x in (-6.85, -4.3, 4.73, 7.05):
            p.pipe([(x, .17, .78), (x, .17, .87), (x, -.22, .87), (x, -1.27, .37), (x, -1.68, .37), (x, -1.68, .28)], .021, "paint_black", n=(8,), lod=FINE); p.pipe([(x, .17, .85), (x, -.22, .85), (x, -1.27, .35), (x, -1.68, .35)], .024, "paint_black", n=(0, 3), caps=False, lod=(1,))
            for y, z in ((-.13, 0), (-1.38, -.5)): p.box(x - .022, x + .022, y - .022, y + .022, z, z + .86, "paint_black", skip="TB", lod=FINE); p.pipe([(x, y, z), (x, y, z + .84)], .025, "paint_black", n=(0, 3), caps=False, lod=(1,)); p.box(x - .05, x + .05, y - .05, y + .05, z, z + .012, "paint_black", skip="B", lod=FINE)
            p.collide_quad((x, -.13, 0), (x, -1.38, -.5), (x, -1.38, .36), (x, -.13, .87))


# ================================================================ the pavilion before wing W
RP, CP = 23.5, np.array([8.0, -1.72])
def bow(r, t0, t1, n): t = np.radians(np.linspace(t0, t1, n + 1)); return [w2r(CP[0] + r * np.sin(q), CP[1] + r * np.cos(q)) for q in t]


def pavilion(b):
    """One storey with a bow front under wing W: cream band with the name of the School, beneath it a ribbon and a high band of glass in a metal frame."""
    t1, t0, step = 39.0, -17.65, 4.67; free = dict(tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, .05, .16)); full = bow(RP, t1, t0, 28)
    wall = lambda path, z0, z1, mat, out=0.0, **kw: b.sweep(path, Profile(out, z0).to(out, z1), mat, **{**free, **kw})
    tj = -11.34; glass_arc = bow(RP, t1, tj, 26); bare = bow(RP, tj, t0, 4)
    wall(full, -8.75, -7.71, CREAM); wall(bare, -12.05, -8.75, CREAM); b.sweep(bare, Profile(0, -13.7).to(.035, -13.7).to(.035, -12.08).to(0, -12.08), BASE, lod=FINE, **free); b.sweep(bare, Profile(0, -12.08).to(.055, -12.08).to(.055, -12.025).to(0, -12.025), CAP, lod=FINE, **free)
    wall(bare, -13.7, -12.05, BASE, .035, lod=COARSE); wall(bare, -12.09, -12.02, CAP, .07, lod=(1,)); wall(full, -8.69, -8.64, METAL, .032, lod=(1,), tint=150)
    for z in (-8.60, -8.73, -9.98, -10.30, -10.98, -11.11, -11.9): q = full if z > -8.75 else bare; b.sweep(q, Profile(.006, z - .008).to(.006, z + .010), DARK, lod=FINE, tint=165, **free)
    # metal frame of the glass, .4 m before the wall
    k, g = bow(RP + .4, t1, tj, 26), RP + .33; [wall(k, z0, z1, METAL, lod=FINE) for z0, z1 in ((-9.06, -8.71), (-10.35, -9.65), (-12.85, -12.79))]; b.sweep(k, Profile(0, -8.71).to(-.42, -8.71), METAL, lod=FINE, **free)
    b.sweep(k, Profile(-.02, -13.9).to(-.02, -12.91), BASE, lod=MID, **free); b.sweep(k, Profile(0, -13.9).to(0, -12.85), BASE, lod=FAR, **free); b.sweep(k, Profile(-.02, -12.91).to(.055, -12.91).to(.055, -12.868).to(0, -12.85), CAP, lod=FINE, **free); wall(k, -12.93, -12.85, CAP, .02, lod=(1,))
    [b.sweep(k, Profile(a, z).to(c, z), METAL, lod=FINE, **free) for a, c, z in ((-.08, 0, -9.06), (0, -.08, -9.65), (-.08, 0, -10.35), (0, -.08, -12.79))]; wall(k, -12.87, -8.71, METAL, -.06, lod=COARSE)  # from afar the strips of glass lie on one sheet of metal
    with b.at(use="classroom", room=17, floor=-12.9): [(wall(k, z0, z1, "glass_curtain", lod=(1,)), wall(k, z0, z1, "glass_curtain", .1, lod=FAR)) for z0, z1 in ((-9.65, -9.06), (-12.79, -10.35))]
    ts = [-9.88 + 0.0, -7.63] + [-7.63 + step * k / 2 for k in range(1, 21)]
    def facet(ta, tb, r): (x0, y0), (x1, y1) = bow(r, tb, ta, 1); return x0, y0, float(np.degrees(np.arctan2(y1 - y0, x1 - x0))), float(np.hypot(x1 - x0, y1 - y0))
    for k, (ta, tb) in enumerate(zip(ts, ts[1:])):
        x, y, rot, W = facet(ta, tb, g)
        with b.at(x, y, 0, rot=rot, room=17 * (k // 4), use="classroom", floor=-12.9) as p:
            p.panes([0, W], [-9.65, -9.06], 0, "glass_curtain"); p.panes([0, W], [-12.79, -12.50, -10.62, -10.35], 0, "glass_curtain"); [p.box(0, W, -.05, 0, z - .02, z + .02, METAL, skip="BLR", lod=FINE) for z in (-10.62, -12.50)]
            thick = k == 0 or k % 2 == 1; e = .07 if thick else .025  # a post at the left end of every second pane
            for z0, z1 in ((-9.65, -9.06), (-12.79, -10.35)): p.box(-e, e, -.075 if thick else -.05, 0, z0, z1, METAL, skip="BTD", lod=FINE)
            if thick: sheet(p, -e, e, -12.79, -9.06, -.11, METAL, (1,))
    q = bow(RP + .4, -9.88, tj, 2); wall(q, -12.79, -9.06, METAL, lod=FINE); wall(q, -12.79, -9.06, METAL, .05, lod=(1,)); wall(q, -12.79, -9.06, METAL, .22, lod=FAR); c = np.array(bow(RP + .4, tj, tj, 1)[0]); i = np.array(bow(RP, tj, tj, 1)[0]); b.quad((*c, -12.85), (*i, -12.85), (*i, -8.71), (*c, -8.71), METAL); b.quad((*c, -13.9), (*i, -13.9), (*i, -12.85), (*c, -12.85), BASE)
    c, i = np.array(bow(RP + .4, t1, t1, 1)[0]), np.array(bow(RP - .02, t1, t1, 1)[0]); b.quad((*i, -12.85), (*c, -12.85), (*c, -8.71), (*i, -8.71), METAL); b.quad((*i, -13.9), (*c, -13.9), (*c, -12.85), (*i, -12.85), BASE)  # the other end of the metal box
    # letters, one by one round the bow
    run = []; cap, small = .31, .215
    for k, t in enumerate("CANDLER SCHOOL OF THEOLOGY".split()): run += [(None, .12)] if k else []; run += [(ch, cap if j == 0 and t != "OF" else small) for j, ch in enumerate(t)]
    nat = [h if ch is None else (lambda G: (G[1][1] - G[1][0]) * h / G[2] + .02)(_glyphs(ch, "STIXGeneral", "bold")) for ch, h in run]; ua, ub = 8.13, 3.75; s = 0.0; k = (ua - ub) / sum(nat)
    for (ch, h), n in zip(run, nat):
        if ch: a = np.arcsin((ua - (s + n / 2) * k - CP[0]) / RP); x, y = w2r(CP[0] + (RP) * np.sin(a), CP[1] + (RP) * np.cos(a)); b_ = b.at(x, y, 0, rot=float(180 + 8 - np.degrees(a)));
        if ch:
            with b_ as p: p.letters(ch, h, "bronze_dark", x=0, z=-8.31, y=0, raised=.02, weight="bold", width=(n - .02) * k); strokes(p, ch, h, -(n - .02) * k / 2, -8.31, -.05, (n - .02) * k, "bronze_dark")
        s += n
    # north-east side, west end with its slot, the recessed door beside the main bar
    e = w2r(22.79, 16.54); side = b.walls([w2r(22.70, 8.80), w2r(22.79, 8.80), e], z1=-7.71, z0=-13.6, mat=CREAM, closed=False, shadow=False, name="pavilion-end"); f = side[1]; [q.zone(-14, -12.05, BASE) for q in side.sides]
    f.put(grid(5.6, .75, (-1.87, -.93, 0, .93, 1.87), (), bar=.036), 4.3, -9.75, use="classroom"); grooves(f, (-8.60, -8.73, -9.98, -10.30, -10.98, -11.11)); plinth(f, turn=False)
    a, i1 = np.array(w2r(.87, 20.68)), np.array(w2r(.976, 20.346)); i2, s1, s2, r1, r2 = w2r(2.0, 20.64), w2r(2.0, 18.9), w2r(.8, 18.9), w2r(.8, 17.5), w2r(-3.438, 17.5); o = w2r(-3.241, 18.9)
    west = b.walls([a, i1, i2, s1, s2, r1, r2], z1=[-8.04] * 4 + [-8.78] * 2, z0=-13.6, mat=CREAM, closed=False, shadow=False, name="pavilion-west"); [q.zone(-14, -12.05, BASE) for q in west.sides]
    west[2].put(grid(1.45, 3.4, (), (.3, .6, 3.05)), .87, -12.2, use="lobby"); [grooves(west[k], (-8.60, -8.73, -9.98, -10.30, -10.98, -11.11)) for k in (3, 4)]; plinth(west[3]); plinth(west[4], turn=False)
    fd = west[5]; fd.put(Door(3.9, 4.12, leaves=2, leaf=Leaf("gg", (.60,), stile=.12, kick=.32, handle="long", plate=False), transom=1.70, transom_cols=2, side=.92, side_light=Fixed(1, [.12, .24], .04), mat=METAL, frame=.05, depth=.06, use="lobby"), 2.12, -13.0, use="lobby")
    with west[3].on(1.2 - (1.38 - .8), 0) as p:
        with p.at(0, 0, -12.47) as q: q.fire_connection()
    with west[4].on(.5, -11.96) as p: p.disc(0, 0, 0, .11, .05, "paint_red", 12); p.disc(.3, 0, 0, .06, .03, "bronze_dark", 10)
    # the band that bridges the recess
    d = np.array(o) - s2; L_ = float(np.hypot(*d))
    with b.at(*s2, 0, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as p: sheet(p, 0, L_, -8.78, -7.71, 0, CREAM); [sheet(p, 0, L_, z - .008, z + .010, -.004, DARK, FINE, 165) for z in (-8.60, -8.73)]
    b.quad((*s2, -8.78), (*r1, -8.78), (*r2, -8.78), (*o, -8.78), CREAM, tint=110); b.poly([(*q, -8.04) for q in (a, i1, i2, s1, s2)], CREAM, tint=110); b.quad((*a, -8.04), (*s2, -8.04), (*s2, -7.71), (*a, -7.71), CREAM)   # ceilings of the recess and of the slot beside it, under the roof (its walls used to stick out of the gravel); lintel over the slot
    floor = [s2, o, r2, r1]; b.poly([(*q, -13.0) for q in floor], "walk_concrete"); b.collide([(*q, -13.0) for q in floor], [[0, 1, 2], [0, 2, 3]])
    # coping and roof
    cop = [w2r(22.79, 8.80)] + full + [s2, o]; b.sweep(cop, Profile(-.35, -7.71).to(.035, -7.71).to(.035, -7.42).to(-.35, -7.42).to(-.35, -8.0), CAP, lod=FINE, **free); b.sweep(cop, Profile(.035, -7.71).to(.035, -7.42).to(-.35, -7.42), CAP, lod=COARSE, **free)
    roof = [J, I, H, w2r(22.79, 8.80)] + full + [s2, o]; T = [p[:2] for p in roof]; b.poly([(*q, -8.0) for q in T], "roof_gravel", lod=FINE, tint=80); b.collide(np.c_[np.array(T), np.full(len(T), -8.0)], mesh.earcut2([np.array(T)])); S = [T[k] for k in (0, 1, 2, 3)] + bow(RP, t1, t0, 7) + [s2, o]; b.shadow(*prism_mesh([T[k] for k in (0, 1, 2, 3)] + bow(RP, t1, t0, 5) + [s2, o], -13.6, -7.42)); b.poly([(*q, -8.0) for q in S], "roof_gravel", lod=COARSE, tint=80)
    Q = bow(RP + .4, t1, tj, 8) + bow(RP, tj, t0, 2); [b.collide([(*p, -13.6), (*q, -13.6), (*q, -7.42), (*p, -7.42)], [[0, 1, 2], [0, 2, 3]]) for p, q in zip(Q, Q[1:])]


# ================================================================ the commons and the link
def clip_top(x0, x1, z0, z1, t):
    """Rectangle under a head line t(x): (x, z) points, counter-clockwise."""
    q = box(x0, z0, x1, z1).intersection(Polygon([(x0, -9), (x1, -9), (x1, t(x1)), (x0, t(x0))])); return None if q.is_empty or q.geom_type != "Polygon" or q.area < 2e-3 else (lambda r: r if q.exterior.is_ccw else r[::-1])(np.array(q.exterior.coords)[:-1])


def glazing(b, A, C, head, xs, zs, *, foot=-3.2, kerb=.25, posts=(), gaps=(), lamps=(), room=0):
    """Glass wall from plan point A to C (left to right from outside) under a sloping head. xs, zs: mullions and transoms; posts: left edges of the paired steel posts; gaps: (x0, x1, top) where a portal stands;
    lamps: (x, z0) of the amber cylinders that hang behind the glass."""
    A, C = np.array(A, float), np.array(C, float); d = C - A; L = float(np.hypot(*d)); t = lambda x: head[0] + (head[1] - head[0]) * x / L; X = [0.0, *sorted(xs), L]; Z = [foot + kerb, *zs, max(head)]; m = 0
    hid = lambda x0, x1, z0, z1: any(x0 > g0 - .02 and x1 < g1 + .02 and z1 < h + .02 for g0, g1, h in gaps)
    with b.at(*A, 0, rot=float(np.degrees(np.arctan2(d[1], d[0]))), room=room, use="atrium", floor=foot) as p:
        for i in range(len(X) - 1):
            for j in range(len(Z) - 1):
                r = clip_top(X[i], X[i + 1], Z[j], Z[j + 1], t)
                if r is not None and not hid(X[i], X[i + 1], Z[j], Z[j + 1]): p.pane(r, 0, "glass_curtain", k=i * 7.3 + j * 3.1)
        p.poly([(0, 0, foot + kerb), (L, 0, foot + kerb), (L, 0, t(L)), (0, 0, t(0))], "glass_curtain", lod=COARSE)
        for x in X[1:-1]: z = next((h for g0, g1, h in gaps if g0 < x < g1), foot + kerb); p.box(x - .03, x + .03, -.085, 0, z, t(x), LIGHT, skip="BTD", lod=FINE); sheet(p, x - .04, x + .04, z, t(x), -.05, LIGHT, (1,))
        for z in zs:
            x0, x1 = 0.0, L
            if z > min(head): q = L * (z - head[0]) / (head[1] - head[0]); x0, x1 = (0, q) if head[0] > head[1] else (q, L)
            seg = [(x0, x1)]
            for g0, g1, h in gaps: seg = [s for a, c in seg for s in ((a, min(c, g0)), (max(a, g1), c)) if s[1] - s[0] > .05] if z < h else seg
            for a, c in seg: p.box(a, c, -.075, 0, z - .025, z + .025, LIGHT, skip="BLR", lod=FINE); sheet(p, a, c, z - .035, z + .035, -.06, LIGHT, (1,))
        for x in posts:
            z = next((h for g0, g1, h in gaps if g0 < x < g1), foot); p.box(x, x + .11, -.27, .02, z, t(x), LIGHT, skip="BTD", lod=FINE); p.box(x + .16, x + .27, -.27, .02, z, t(x + .2), LIGHT, skip="BTD", lod=FINE); p.box(x, x + .27, -.27, .02, z, t(x + .1), LIGHT, skip="BTD", lod=(1,)); sheet(p, x, x + .27, z, t(x + .1), -.2, LIGHT, FAR); p.box(x + .11, x + .16, -.194, 0, z, t(x + .1), "sign_dark", skip="BTDLR", lod=FINE)
        for x, z in lamps: sheet(p, x - .11, x + .11, z, z + 1.3, -.006, "lamp_amber", FINE); sheet(p, x - .11, x + .11, z, z + 1.3, -.035, "lamp_amber", (1,))
        seg = [(0.0, L)]
        for g0, g1, h in gaps: seg = [s for a, c in seg for s in ((a, min(c, g0)), (max(a, g1), c)) if s[1] - s[0] > .05]
        for a, c in seg if kerb else (): p.box(a, c, -.2, 0, foot - .1, foot + kerb - .09, ROSA, skip="BD", lod=FINE); p.box(a, c, -.23, 0, foot + kerb - .05, foot + kerb, ROSA, skip="B", lod=FINE); p.box(a, c, -.22, 0, foot - .1, foot + kerb, ROSA, skip="BDLR", lod=(1,)); sheet(p, a, c, foot + kerb - .09, foot + kerb - .05, -.17, DARK, FINE)
        p.collide_quad((0, 0, foot - .3), (L, 0, foot - .3), (L, 0, t(L)), (0, 0, t(0)))
    return L


def fascia(b, a, c, z, step=1.5, **kw):
    """Metal edge of a roof from a to c in plan. z: (bottom at a, top at a, bottom at c, top at c)."""
    a, c = np.array(a, float), np.array(c, float); L = float(np.hypot(*(c - a))); n = max(1, int(round(L / step)))
    with b.at(*a, 0, rot=float(np.degrees(np.arctan2(*(c - a)[::-1])))) as p:
        p.poly([(0, 0, z[0]), (L, 0, z[2]), (L, 0, z[3]), (0, 0, z[1])], LIGHT, **kw)
        for k in range(1, n): x = L * k / n; q = lambda i: z[i] + (z[i + 2] - z[i]) * k / n; sheet(p, x - .005, x + .005, q(0), q(1), -.004, "sign_dark", FINE)


def commons(b):
    """Glass hall between the two buildings under a folded roof of white membrane: a long plane that falls from the terrace side to a valley, a short steep one up to the library."""
    S, Gp, Cp, Dp = (-21.75, -1.09), (-14.50, -23.06), (-10.14, -18.92), (-3.31, -18.92); L = float(np.hypot(Gp[0] - S[0], Gp[1] - S[1])); tr = (-2.35, .44, 1.04, 2.21)
    m = [1.5, 4.68, 6.13, 9.32, 10.77, 13.94, 15.40, 18.55, 20.0]; po = [2.95, 7.59, 12.2, 16.8, 21.4]                                # from the prow
    glazing(b, S, Gp, (4.40, 4.12), [L - q for q in m] + [L - q - .13 for q in po], tr, posts=[L - q - .27 for q in po], gaps=[(L - 16.13, L - 13.10, .41)], lamps=[(L - q, z) for q, z in ((.8, 1.2), (3.9, .6), (5.3, 1.5), (6.9, .9), (8.6, 1.7), (10.2, .7), (11.5, 1.3), (17.6, .9), (19.3, 1.4))], room=31)
    glazing(b, Gp, Cp, (4.12, 3.10), [1.45, 2.9, 4.4], tr, lamps=[(.7, 1.3), (2.2, .5), (3.7, 1.0)], room=87); glazing(b, Cp, Dp, (3.10, 5.55), [.56, 1.80, 3.61, 5.42], (-2.35, .44, 1.04, 2.21, 3.4), gaps=[(1.82, 5.42, .374)], lamps=[(1.2, .8), (2.7, 1.5), (4.4, .9), (6.1, 1.3)], room=87)
    # doors
    a = np.array(S); d = (np.array(Gp) - a) / L; o = np.array([d[1], -d[0]]); at = lambda x, y: tuple(a + d * x + o * y); lf = Leaf("gg", (.62,), stile=.12, kick=.33, handle="pull", plate=False)
    portal(b, [at(L - 16.13, 0), at(L - 16.13, 1.05), at(L - 13.10, 1.05), at(L - 13.10, 0)], -3.2, .41, (.46, 2.56), -.13, Door(2.10, 2.72, leaves=1, leaf=lf, transom=.20, transom_cols=1, side=.37, side_light=Fixed(1, [.115, .235], .035), mat=METAL, frame=.05, mullion=.045, depth=.02, button=True, use="lobby"), strips=(.24, 2.79))
    portal(b, [(-8.32, -18.92), (-8.32, -19.82), (-4.72, -19.82), (-4.72, -18.92)], -3.2, .374, (.48, 3.12), -.16, Door(2.64, 2.65, leaves=2, leaf=lf, transom=.19, transom_cols=2, side=.34, side_light=Fixed(1, [.115, .235], .035), mat=METAL, frame=.05, mullion=.045, depth=.02, button=True, use="lobby"), strips=(.12, 3.48))
    # roof: corners in plan with the heights of the lower and the upper edge
    s0, pr, ve, pw = (-22.42, -1.28, 4.80, 5.03), (-16.64, -26.92, 5.00, 5.216), (-9.66, -19.97, 3.15, 4.26), (X0, -20.37, 5.81, 6.40); up = lambda q: (q[0], q[1], q[3]); lo = lambda q: (q[0], q[1], q[2])
    for q, r in ((s0, pr), (pr, ve), (ve, pw)): fascia(b, q[:2], r[:2], (q[2], q[3], r[2], r[3]))
    gt = lambda q, z: (*q, z)
    for q in ((lo(s0), gt(S, 4.40), gt(Gp, 4.12)), (lo(s0), gt(Gp, 4.12), lo(pr)), (lo(pr), gt(Gp, 4.12), gt(Cp, 3.10)), (lo(pr), gt(Cp, 3.10), lo(ve)), (lo(ve), gt(Cp, 3.10), gt(Dp, 5.55)), (lo(ve), gt(Dp, 5.55), lo(pw))): b.poly(q, METAL, tint=140)
    v1, v2, bb, cc, dd, ee = (-10.2, .97, 4.30), (-10.2, 18.72, 4.30), (-11.18, .97, 4.36), (-14.35, 17.29, 5.7), (-8.23, 19.40, 5.04), (-7.25, 16.56, 5.41); p0, p1 = (X0, -20.37, 6.40), (X0, 17.86, 6.9)
    for q in ((up(s0), up(pr), up(ve)), (up(s0), up(ve), v1), (up(s0), v1, bb), (up(ve), p0, p1, ee), (up(ve), ee, v1), (v1, ee, v2), (ee, dd, v2), (bb, v1, v2, cc)): Q = np.array(q); b.poly(Q, "roof_membrane", uv=np.c_[Q[:, 1], Q[:, 0]], tint=215)
    T = [s0[:2], pr[:2], ve[:2], (X0, -20.37), (X0, 13.46), (X0, 17.86), ee[:2], v2[:2], cc[:2], bb[:2]]; b.shadow(*prism_mesh(T, np.array([4.4, 4.4, 3.2, 5.6, 5.6, 5.6, 4.6, 3.8, 4.6, 3.8]), np.array([5.0, 5.2, 4.26, 6.4, 6.8, 6.9, 5.4, 4.3, 5.7, 4.36]))); b.shadow(*prism_mesh([S, Gp, Cp, Dp, (X0, 13.46), (X0, 17.86), ee[:2], cc[:2], bb[:2]], -3.6, 3.3))

    # north-east end of the hall above the flat link, and the link itself
    glazing(b, (-3.35, Y1), (-3.35, 17.88), (6.55, 6.75), [1.1, 2.2, 3.3], (-.2, 2.6, 4.8), foot=-2.9, kerb=0, room=140); fascia(b, (-3.31, Y1), (-3.31, 17.88), (6.5, 6.82, 6.6, 6.92))
    k = b.walls([(14.9, Y1), (14.9, 22.7), (14.0, 22.7), (14.0, 23.92)], z1=-2.9, z0=-13.6, mat=CREAM, closed=False, shadow=False, name="link"); b.quad((14.82, Y1, -13.6), (14.9, Y1, -13.6), (14.9, Y1, -2.9), (14.82, Y1, -2.9), CREAM, lod=MID); f = k[0]; f.zone(-14, -12.05, BASE)
    k[2].put(grid(1.0, 9.2, (), (.35, .7, 3.4, 3.75, 4.6, 4.95), solid=[(3.75, 4.6)], depth=.12), .61, -12.7, use="stair"); f.put(low(1.5, 2.65), 2.0, -12.0 + .05, use="office"); f.put(low(1.5, 2.65), 7.1, -11.95, use="office"); [f.put(low(1.5, 3.4), u, -8.4, use="office") for u in (2.0, 7.1)]; f.put(Window(1.2, .8, Louver(mat=METAL), mat=METAL, frame=.05, depth=.1), 4.55, -10.9)
    plinth(f); grooves(f, [z for z in G_R if -11.5 < z < -3.0]); q = [(14.9, Y1), (14.9, 22.7), (14.0, 22.7), (14.0, 23.92), (-3.35, 17.9), (-3.35, Y1)]; b.poly([(*r, -2.92) for r in q], "roof_gravel", tint=90); b.sweep(q[:4], Profile(-.3, -2.92).to(.03, -2.92).to(.03, -2.72).to(-.3, -2.72).to(-.3, -2.92), METAL, lod=FINE, tol=(0, 0, 0), min_out=(0, 0, 0)); b.sweep(q[:4], Profile(.03, -2.92).to(.03, -2.72), METAL, lod=COARSE, tol=(0, 0, 0), min_out=(0, 0, 0)); b.shadow(*prism_mesh(q, -13.6, -2.75))
    for y in (15.5, 21.9):
        with f.on(y - Y1) as p:
            with p.at(lod=FINE) as t: t.downpipe(-12.9, -3.1, mat=METAL, kind="square", head=False, shoe=True)
            sheet(p, -.055, .055, -12.9, -3.1, -.17, METAL, (1,))


# ================================================================ the terrace
BEDS = [[(-1.95, -32.0), (6.25, -30.85), (5.97, -28.95), (-2.25, -29.9)], [(10.75, -28.2), (11.35, -30.45), (15.4, -29.88), (15.4, -27.6)]]  # rose beds before the library, frame P
def planter(b):
    """Round seat-high planter of the same pink marble on the brick plaza, twelve metres before the doors: 18 stones with a rounded coping, the veins upright. Frame R."""
    cx, cy = p2r(-13.79, -35.19); a, c, rot, n, m = 3.74, 3.10, np.radians(33.3 - 11), 18, 4; t = np.linspace(0, 2 * np.pi, 721); E = np.c_[a * np.cos(t), c * np.sin(t)]; S = np.r_[0, np.cumsum(np.hypot(*np.diff(E, axis=0).T))]; C, D = np.cos(rot), np.sin(rot)
    def at(s): k = np.interp(np.asarray(s) % S[-1], S, t); x, y = a * np.cos(k), c * np.sin(k); nx, ny = np.cos(k) / a, np.sin(k) / c; l = np.hypot(nx, ny); nx, ny = nx / l, ny / l; return np.c_[cx + C * x - D * y, cy + D * x + C * y], np.c_[C * nx - D * ny, D * nx + C * ny]
    body = np.array([(0, -3.5), (0, -2.86)]); cope = np.array([(0, -2.862), (.026, -2.862), (.030, -2.80), (.018, -2.75), (-.012, -2.716), (-.06, -2.70), (-.56, -2.70), (-.58, -2.72), (-.58, -3.0)]); L = S[-1] / n
    for k in range(n):
        s = np.linspace(k * L, (k + 1) * L, m + 1); q, o = at(s)
        for pr, flat in ((body, True), (cope, False)):
            d = np.diff(pr, axis=0); d /= np.hypot(*d.T)[:, None]; N2 = np.c_[d[:, 1], -d[:, 0]]; tt = np.r_[0, np.cumsum(np.hypot(*np.diff(pr, axis=0).T))]
            for j in range(len(d)):
                soft = not flat and 1 <= j <= 5; n0 = N2[j] + (N2[j - 1] if soft and j > 1 else 0); n1 = N2[j] + (N2[j + 1] if soft and j < 5 else 0); V, NN, UV, I = [], [], [], []
                for (e, z), nn, u in ((pr[j], n0, tt[j]), (pr[j + 1], n1, tt[j + 1])): nn = nn / np.hypot(*nn); V += [np.c_[q + o * e, np.full(m + 1, z)]]; NN += [np.c_[o * nn[0], np.full(m + 1, nn[1])]]; UV += [np.c_[np.full(m + 1, u - 2.0 * flat), s + 3.7 * k]]
                for i in range(m): I += [(i, i + 1, m + 2 + i), (i, m + 2 + i, m + 1 + i)]
                b.emit(np.vstack(V), np.array(I), np.vstack(NN), np.vstack(UV), ROSA, lod=FINE, uv_done=True)
        (x, y), v = q[0], o[0]; e = np.array([-v[1], v[0]]) * .004; pts = [(0, -3.3), (0, -2.862), (.03, -2.862), (.034, -2.80), (.021, -2.748), (-.010, -2.712), (-.06, -2.697), (-.56, -2.697)]
        for (e0, z0), (e1, z1) in zip(pts, pts[1:]): A, B = np.array([x, y]) + v * (e0 + .002), np.array([x, y]) + v * (e1 + .002); b.quad((*(A - e), z0), (*(A + e), z0), (*(B + e), z1), (*(B - e), z1), DARK, lod=FINE)
    q, o = at(np.linspace(0, S[-1], 19)[:-1]); b.sweep(q, Profile(0, -3.3).to(0, -2.72).to(-.58, -2.70), ROSA, closed=True, lod=(1,), tol=(0, 0, 0), min_out=(0, 0, 0))
    q, o = at(np.linspace(0, S[-1], 13)[:-1]); b.sweep(q[::2], Profile(0, -3.5).to(0, -2.70).to(-.58, -2.70), ROSA, closed=True, lod=FAR, tol=(0, 0, 0), min_out=(0, 0, 0)); i = q - o * .58
    for k in range(12): j = (k + 1) % 12; b.collide([(*q[k], -3.6), (*q[j], -3.6), (*q[j], -2.70), (*q[k], -2.70), (*i[j], -2.70), (*i[k], -2.70)], [[0, 1, 2], [0, 2, 3], [3, 2, 4], [3, 4, 5]])


def kerbs(b):
    """White granite kerbs round the rose beds. Frame R."""
    for g in BEDS:
        q = np.array([p2r(*k) for k in g]); b.sweep(q, Profile(0, -3.5).to(0, -3.035).to(-.015, -3.02).to(-.17, -3.02).to(-.17, -3.4), "limestone_plain", closed=True, lod=FINE, tol=(0, 0, 0), min_out=(0, 0, 0)); b.sweep(q, Profile(0, -3.25).to(0, -3.02).to(-.17, -3.02), "limestone_plain", closed=True, lod=(1,), tol=(0, 0, 0), min_out=(0, 0, 0))
        for k in range(4):
            A, B = q[k], q[(k + 1) % 4]; d = B - A; l = np.hypot(*d); d = d / l; o = np.array([d[1], -d[0]]); b.collide([(*A, -3.4), (*B, -3.4), (*B, -3.02), (*A, -3.02)], [[0, 1, 2], [0, 2, 3]])
            for s in np.linspace(0, l, max(2, int(round(l / .95))) + 1)[1:-1]: p = A + d * s; e = d * .003; [b.quad((*(p - e + o * a0), z0), (*(p + e + o * a0), z0), (*(p + e + o * a1), z1), (*(p - e + o * a1), z1), "shadow_void", lod=FINE) for a0, z0, a1, z1 in ((.002, -3.3, .002, -3.035), (-.013, -3.017, -.17, -3.017))]


DOORS = (((-19.75, -10.503), (-19.246, -10.336), (-19.904, -8.342), (-20.408, -8.508)), ((-7.84, -19.82), (-5.2, -19.82), (-5.2, -19.29), (-7.84, -19.29)))  # stone slabs and mats before the two doors, 4 to 14 mm over -3.2


def terrace(b):
    """Deck of pale and grey-green pavers level with the plaza; toward the bank and the light well by the Rollins Building a parapet with iron railings between its pieces. Frame R."""
    z = -3.185; q = lambda x: (x, -32.67 + .1585 * (x + 16.2)); pp = lambda *k: [p2r(*r) for r in k]; west = -27.40
    edge = pp(q(-26.45), q(X1)); ring = [edge[0], edge[1]] + pp((X1, Y0), (X0 + .1, Y0), (X0 + .1, -18.8), (-10.0, -18.8), (-14.40, -22.9), (-21.6, -1.0)) + [(-20.2, -19.75), (-20.2, -24.6), (west, -24.6), (west, -50.85)]; deck = Polygon(ring).buffer(0).difference(shapely.union_all([Polygon([p2r(*k) for k in g]) for g in (*BEDS, *DOORS)])); planter(b); kerbs(b)
    o, a = np.array(p2r(X0, Y0)), np.radians(9.1 - 11.0); c, s = np.cos(a), np.sin(a); lay = lambda V: (np.asarray(V, float) - o) @ np.array([[c, -s], [s, c]]) - [.03, -.05]                # to the frame of the paving
    back = lambda V: (np.asarray(V, float) + [.03, -.05]) @ np.array([[c, s], [-s, c]]) + o
    def put(g, mat, lod, tint=None):
        for k in getattr(g, "geoms", [g]):
            if k.geom_type != "Polygon" or k.area < .004: continue
            R = [np.array(k.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in k.interiors]; R = [r if Polygon(r).exterior.is_ccw == (j == 0) else r[::-1] for j, r in enumerate(R)]; V = np.vstack(R); b.poly(np.c_[R[0], np.full(len(R[0]), z)], mat, holes=[np.c_[r, np.full(len(r), z)] for r in R[1:]], uv=lay(V), lod=lod, tint=tint)
    A = Polygon(back([(-21.6, -4.2), (-14.4, -4.2), (-14.4, 21.6), (-21.6, 21.6)])).intersection(deck.buffer(-.25)); B_ = Polygon(back([(-10.8, -4.2), (-2.4, -4.2), (-2.4, 0), (-10.8, 0)])).intersection(deck.buffer(-.25)); rest = deck
    for fld, u0, u1 in ((A, -21.6, -14.4), (B_, -10.8, -2.4)):
        if fld.is_empty: continue
        x0, y0, x1, y1 = Polygon(lay(np.array(fld.exterior.coords))).bounds
        for j in range(int(np.floor(y0 / .6)), int(np.ceil(y1 / .6))):
            for i in range(-1, int((u1 - u0) / .6) + 1):
                u = u0 + i * .6 + (.3 if j % 2 else 0); cell = Polygon(back([(u, j * .6), (u + .6, j * .6), (u + .6, j * .6 + .6), (u, j * .6 + .6)])).intersection(fld); put(cell, "paver_sage" if i % 2 else "paver_pale", FINE)
        rest = rest.difference(fld.buffer(1e-4))
    put(rest, "paver_pale", FINE); put(rest.simplify(.04), "paver_pale", (1,), 118); [put(k.simplify(.03), "paver_pale", (1,), 0) for k in (A, B_)]; put(deck.simplify(.3), "paver_pale", FAR, 100); b.collide(np.c_[np.array(ring), np.full(len(ring), z)], mesh.earcut2([np.array(ring)]))
    # white kerb along the brick plaza
    b.sweep(edge, Profile(-.2, -.02).to(-.2, .004).to(0, .004).to(0, -.6), "limestone_plain", z=z, lod=FINE, tol=(0, 0, 0), min_out=(0, 0, 0)); b.sweep(edge, Profile(-.2, .02).to(0, .02).to(0, -.3), "limestone_plain", z=z, lod=(1,), tol=(0, 0, 0), min_out=(0, 0, 0)); b.quad((*edge[1], z - .8), (*p2r(X1, Y0), z - .8), (*p2r(X1, Y0), z), (*edge[1], z), "limestone_plain", lod=MID)
    # parapet, railing, the walls under them
    v0, v1, t = -50.85, -24.6, .32; gate_ = [(-50.85, -45.9), (-43.4, -40.3), (-35.2, v1)]; x = -27.54; foot = lambda v: b.ground(x - .6, v) - .5
    def wall(P0, P1, top, cap=True, base=None): 
        with b.at(lod=FINE) as p: p.garden_wall([P0, P1], top=top, mat=CREAM, thick=t, base=base, coping=.115 if cap else .13, coping_mat="granite", over=.045 if cap else .0)
        a, c = np.array(P0, float), np.array(P1, float); d = (c - a) / np.hypot(*(c - a)); o = np.array([d[1], -d[0]]) * t / 2; b.extrude([a + o, c + o, c - o, a - o], base, top, CREAM, top=False, lod=(1,)); k = o * (1.28 if cap else 1); b.poly([(*q, top + .01) for q in (a + k, c + k, c - k, a - k)], "granite", lod=(1,))
        for A, B, e in ((a, c, k), (c, a, -k)) if cap else (): b.quad((*(A + e * 1.05), top - .115), (*(B + e * 1.05), top - .115), (*(B + e * 1.05), top + .01), (*(A + e * 1.05), top + .01), "granite", lod=(1,))
        if cap and np.hypot(*(c - a)) > 8 or base < -9: b.extrude([a + o, c + o, c - o, a - o], base, top, CREAM, lod=FAR)
    def rail(b, x, v1, v0):
        with b.at(lod=FINE) as p: p.handrail([(x, v1, -2.97), (x, v0, -2.97)], h=.84, kind="pickets", mat="paint_black", post=1.25, collide=True)
        for e in (-1, 1): b.quad(*[(x + e * .02, v, z) for v, z in ((v1, -2.17), (v0, -2.17), (v0, -2.12), (v1, -2.12))][::e], "paint_black", lod=(1,)); [b.quad(*[(x + e * .02, v, z) for v, z in ((q + .02, -2.97), (q - .02, -2.97), (q - .02, -2.13), (q + .02, -2.13))][::e], "paint_black", lod=(1,)) for q in np.linspace(v0, v1, int(round((v1 - v0) / 1.25)) + 1)]
    for a0, a1 in gate_: wall((x, a1), (x, a0), -2.10, base=min(foot(a0), foot(a1)))
    for a0, a1 in ((-45.9, -43.4), (-40.3, -35.2)): wall((x, a1), (x, a0), -2.97, False, min(foot(a0), foot(a1))); rail(b, x, a1, a0)
    wall((-25.3, v0), (x, v0), -2.10, base=-4.6); b.box(-27.7, -25.3, v0 - .20, v0 - .16, -3.7, -3.03, "granite", skip="BD", lod=MID)
    wall((x, v1), (-20.36, v1), -2.07, base=-9.9); wall((-20.36, v1), (-20.36, -19.85), -2.07, base=-9.9)
    with b.at(0, v1 - t / 2, 0) as p:
        for u in (-26.26, -21.5): p.junction_box(u, -2.6, .11, .15, .03, "paint_grey")
        with p.at(-23.3, 0, -2.68) as k: k.hose_bib()


# ================================================================ all of it
RIM, DECK, COWL, YARD, PIT = -5.2, -7.7, -6.85, -9.0, -15.0
CELLS = (((26.9, -1.9, 38.6, 10.6), (32.7, 4.35), 4.0), ((28.2, -9.05, 37.15, -1.9), (32.9, -5.3), 2.72), ((24.4, 15.1, 33.2, 22.9), (28.9, 19.0), 2.85), ((32.6, 17.8, 41.1, 25.5), (36.85, 21.65), 2.55))


def cooling(b):
    """The four cooling towers of the plant under Tull Plaza, two blocks in a sunk yard between the library wing and Tarbutton Hall. Plan and heights from the lidar of 2018; walls, copings, fans and the gap with
    its pipes from the aerial of 2025 and the oblique photograph of June 2024."""
    S = [(28.2, -9.05), (37.15, -9.05), (37.15, -1.9), (38.6, -1.9), (38.6, 10.6), (26.9, 10.6), (26.9, -1.9), (28.2, -1.9)]; N = [(24.4, 15.1), (33.2, 15.1), (33.2, 17.8), (41.1, 17.8), (41.1, 25.5), (32.6, 25.5), (32.6, 22.9), (24.4, 22.9)]
    rect = lambda q, e=0.0: [(q[0] + e, q[1] + e), (q[2] - e, q[1] + e), (q[2] - e, q[3] - e), (q[0] + e, q[3] - e)]
    def up(ring, z0, z1, m, tint=None, lod=ALL, flip=False):
        for i in range(len(ring)): a, c = ring[i], ring[(i + 1) % len(ring)]; b.quad(*[(*a, z0), (*c, z0), (*c, z1), (*a, z1)][::-1 if flip else 1], m, tint=tint, lod=lod)
    level = lambda ring, z, m, tint=None, lod=ALL, holes=(): b.poly([(*q, z) for q in ring], m, holes=[[(*q, z) for q in h] for h in holes], tint=tint, lod=lod)
    for ring, own in ((S, CELLS[:2]), (N, CELLS[2:])):
        up(ring, -9.9, RIM, CREAM, 116, MID); up(ring, -12.9, -9.9, "louver", 0, MID); up(ring, PIT - 1.1, -12.9, "concrete_formed", 110, MID); up(ring, PIT - 1.1, RIM, CREAM, 104, FAR)      # closed above, air inlets in the yard, the basin
        cope = offset_ring(ring, .06); level(cope, RIM, "cast_stone", 190, ALL, [rect(q, .66)[::-1] for q, *_ in own]); up(cope, RIM - .22, RIM, "cast_stone", 150, FINE)
        for (x0, y0, x1, y1), (cx, cy), r in own:
            q = rect((x0, y0, x1, y1), .66); up(q, DECK, RIM, CREAM, 128, MID, True); up(q, DECK, RIM, CREAM, 110, FAR, True); level(q, DECK, "roof_gravel_dark", 70)
            with b.at(cx, cy, 0) as p:
                p.revolve(Profile(r + .30, DECK).to(r + .10, DECK + .35).to(r + .08, COWL).to(r - .06, COWL).to(r - .04, DECK + .16), "concrete_smooth", n=(28, 12, 0), caps=False, tint=70)
                p.revolve(Profile(r - .02, DECK + .17).to(0, DECK + .17), "shadow_void", n=(20, 12, 8), caps=False, tint=120)
                for k in range(8):                                                       # wide blades, their leading edge higher
                    t = np.radians(45 * k + 11 + 17 * cx); d, o = np.array([np.cos(t), np.sin(t)]), np.array([-np.sin(t), np.cos(t)]); i, e = .16 * r, r - .16; w0, w1 = .085 * r, .10 * r
                    p.quad((*(d * i - o * w0), DECK + .42), (*(d * e - o * w1), DECK + .46), (*(d * e + o * w1), DECK + .58), (*(d * i + o * w0), DECK + .64), "metal_pewter", tint=20, lod=MID, seed=k * 29)
                p.revolve(Profile(.20 * r, DECK + .5).to(.17 * r, DECK + .74).to(0, DECK + .78), "metal_pewter", n=(12, 6, 0), caps=False, tint=190)
        b.collide(*prism_mesh(ring, PIT, RIM))
    b.shadow(*prism_mesh([(27.4, -9.05), (38.6, -9.05), (38.6, 10.6), (26.9, 10.6)], PIT, RIM)); b.shadow(*prism_mesh([(24.4, 15.1), (41.1, 16.6), (41.1, 25.5), (24.4, 23.6)], PIT, RIM))
    # the yard: walls, floor, the gap between the blocks with its two mains, the landing at the north-west corner
    b.box(24.62, 24.92, -9.0, 15.1, -13.4, YARD, "concrete_formed", skip="D", lod=MID, bevel=0); b.box(24.62, 28.2, -9.2, -8.9, PIT - .8, YARD, "concrete_formed", skip="D", lod=MID, bevel=0); b.box(40.62, 40.92, -9.0, 17.8, PIT - .8, YARD, "concrete_formed", skip="D", lod=ALL, bevel=0)
    b.box(24.62, 24.92, 22.9, 25.1, -13.4, YARD, "concrete_formed", skip="D", lod=MID, bevel=0); b.box(24.92, 32.6, 24.8, 25.1, PIT - .8, YARD, "concrete_formed", skip="D", lod=MID, bevel=0); b.box(24.92, 40.62, 13.25, 13.55, PIT - .8, YARD + .05, "concrete_formed", skip="D", lod=MID, bevel=0)
    b.quad((24.9, -8.95, PIT), (40.65, -8.95, PIT), (40.65, 24.85, PIT), (24.9, 24.85, PIT), "concrete_stained", tint=60, lod=MID); [b.box(*q, z - .3, z, "concrete_smooth", skip=k + "D", lod=MID, bevel=0, tint=t) for q, z, k, t in (((37.15, 40.62, -9.0, -1.9), -9.4, "LRFB", 90), ((38.6, 40.62, -1.9, 1.3), -9.4, "LRF", 90), ((24.92, 28.2, -8.9, -6.6), -9.35, "LRF", 100), ((24.92, 27.75, 10.75, 13.25), -9.2, "LB", 150), ((24.92, 26.4, 13.55, 15.1), -9.2, "LFB", 150), ((33.2, 40.62, 13.55, 17.8), -11.65, "LRFB", 70))]
    for q in ((41.1, 41.3, 17.7, 25.7), (32.4, 41.1, 25.5, 25.7), (24.2, 24.4, 15.1, 22.9)): b.box(*q, -13.4, YARD, "concrete_formed", skip="D", lod=MID, bevel=0)      # round the northern block the wall of the yard is its base
    b.box(33.5, 40.62, 15.65, 16.1, -9.6, -9.1, "concrete_smooth", skip="LR", lod=MID, bevel=0, tint=140)
    for y in (11.45, 12.42): b.pipe([(27.75, y, -12.5), (40.62, y, -12.5)], .42, "paint_grey", n=(12, 6, 0), caps=False)
    for x, y in ((30.2, 11.45), (35.4, 11.45), (32.6, 12.42), (37.6, 12.42)): b.pipe([(x, y, -12.5), (x, y, -10.6), (x, 10.55, -10.6)], .3, "paint_grey", n=(8, 0, 0), caps=False)
    for q in ([(24.77, 15.0), (24.77, -9.05), (28.2, -9.05)], [(37.2, -9.05), (40.77, -9.05), (40.77, 17.7)]): [b.pipe([(*v, YARD + h) for v in q], .024, "galvanized", n=(5, 3, 0), caps=False) for h in (.55, 1.07)]
    for q in [(24.77, y) for y in np.arange(-9.0, 15, 2.4)] + [(40.77, y) for y in np.arange(-9.0, 17.5, 2.4)] + [(26.5, -9.05), (38.9, -9.05)]: b.pipe([(*q, YARD), (*q, YARD + 1.07)], .024, "galvanized", n=(5, 0, 0), caps=False)
    for x0, x1, y0, y1 in ((24.6, 24.95, -9.2, 25.1), (24.6, 40.95, -9.25, -8.9), (40.6, 40.95, -9.0, 25.1), (24.6, 40.95, 24.8, 25.15)): b.collide_box(x0, x1, y0, y1, PIT, YARD + 1.1)
    b.note("cooling towers: walls, tops, decks and cowls measured (lidar), number of blades and the white hubs from the aerial, air inlets below the rim of the yard, pipes and rails guessed")


def build():
    b = Theology("theology", "Candler School of Theology and Pitts Theology Library", osm=["way/167837151", "way/294784067"], origin=(-120, 82), angle=27, floors=(-12.9, -8.3, -3.2, 2.0, 6.4)); b.entrance = (-6.5, -19.8)
    w = Theology("theology", origin=(-138, 97), angle=38, floors=(-12.9, -8.3, -4.04, .23, 4.5))
    with w.own(): rollins(w); pavilion(w); terrace(w)
    w.finish(); b.put(w, *R0, 0, rot=11, lod=FINE); b.notes += w.notes
    with b.own(): b.put(w.stages(), *R0, 0, rot=11, col=False, marks=False); library(b); commons(b); cooling(b)
    for t in ("wing W, side toward the library: eaves, top row and roof measured, the lower part hidden between the buildings and left plain", "long side of the Rollins Building: bays 1 to 7 of the three lower rows read from photographs, 8 to 13 from the lidar rhythm and the rows above; trees hide them",
              "library, side toward the cooling towers: top row, stair window and corner measured, the two lower rows of small windows by the rhythm above", "library, rear above the link: the row of the front repeated", "north-east side of the pavilion: ribbon window by analogy, no photograph",
              "north-east end of wing W: stair window from the aerial, the two service doors and the louvre are guessed", "link between the buildings: walls and flat roof from the lidar, openings guessed", "amber lamps of the hall hang on the plane of the glass instead of behind it",
              "round planter on the plaza from two photographs, rose beds from one photograph and the aerial", "concrete of the service end: outline guessed, the roof hides it"): b.note(t)
    lo = "ground window over the granite base, sill 0.13 to 0.31 m above the planting as in Candler_School_of_Theology.jpg and emap_2042.jpg"
    for q in ((-21.88, 42.37), (-34.57, 40.19), (-36.01, 34.92), (-35.69, 33.27), (-34.84, 28.87), (-34.38, 26.52), (-33.69, 22.99), (-33.07, 19.77), (-32.47, 16.70)): b.foot_ok(4, lo, x=q[0], y=q[1], r=1.6)
    b.foot_ok(4, "glass wall in the great arch stands on the concrete of the entrance (emap_2042.jpg)", x=-27.8, y=37.6, r=3.4); b.foot_ok(4, "glass front on a granite kerb 0.2 to 0.4 m high with planting before it (emap_2042.jpg)", x=-8.47, y=44.68, r=5)
    for q in ((9.75, 35.50), (13.83, 23.57)): b.foot_ok(4, "stair window down to the lowest landing, glazed like the other tall slots", x=q[0], y=q[1], r=1.5)
    for q in ((14.57, -15.40), (14.57, -12.36)): b.foot_ok(4, "the bank rises along this side; sills step down with it", x=q[0], y=q[1], r=1.5)
    return b


if __name__ == "__main__": build().save(budget=(60000, 5200, 1550), check="--check" in sys.argv)
