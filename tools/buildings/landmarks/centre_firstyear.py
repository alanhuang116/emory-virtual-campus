"""The six first-year halls round James W. Wagner Quadrangle: Raoul, Eagle, Holmes (stucco over granite, tiled roofs of 24.6 degrees, 2007 to 2014) and Turman, Few,
Evans (18.4 degrees, exposed rafters). One family of parts; every hall has its own frame, plan, doors and ground.

Frames: x to the east, y to the north (Few and Evans along their north wings), z = world height. A south wall is the 'front'. Roofs from the 2018 lidar (3 to 5 cm).
Eagle: photographs dorms/091, 094, 100 solved together with the lidar edges (2 to 8 cm), the north side from the aerial photographs of 2024 (.3 m)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from kit.mesh import unit
from kit.openings import _Leaves
from centre_complex import face, ring

ST, CS, LT, GR, DK, WH, BZ = "stucco_ivory", "cast_stone", "cast_stone_tan", "granite_ashlar", "paint_umber", "paint_white", "bronze_dark"
TILE, SOF, COP, SCR, FRZ, MEM, CON, BRICK = "roof_tile_red", "roof_metal_red", "copper_brown", "stucco_taupe", "metal_khaki", "roof_membrane", "concrete_smooth", "paver_brick"
STEEP, FLAT_, DROP = 24.58, 18.4, .45                                    # pitch of the roofs; soffit below the plane of the tiles
RED, VALLEY, RAKE = 240, "granite_mahogany", "paint_charcoal"                                    # tint of the tiles (both aerial photographs, all six halls); dull red-brown sheet in the valleys; dark grey sheet under the tiles of the gables (photograph 091)


# ---------------------------------------------------------------------------------------------- windows
class Screened(Sash):
    """Double-hung window whose lower half stands behind an insect screen in a thin white frame. top: panes side by side in the upper sash; clear: no screen."""
    def __init__(self, top=1, low=1.03, clear=False, scr=None): super().__init__(top, 1, 1, split=.36, stile=.04, rail=.065, foot=.065); self.low, self.clear, self.scr = low, clear, scr or SCR
    def rails(self, z0, z1): return [z0 + self.low]
    def fine(self, p, x0, x1, z0, z1, y, c):
        zm = z0 + self.low; s = self.stile; two = self.cols > 1; g = y + (.012 if p.flat else .025); p.frame(x0, x1, zm - .0325, z1, (s, s, .065, s), y, g, c.mat, lod=FINE); X = [x0 + s, (x0 + x1) / 2, x1 - s] if two else [x0 + s, x1 - s]
        for x in X[1:-1]: p.mbar(x, zm + .0325, x, z1 - s, .044, y + (0 if p.flat else .004), g, c.mat)
        p.panes(X, [zm + .0325, z1 - s], g, c.glass)
        if self.clear:
            yy = y + .04; g = yy + (.012 if p.flat else .025); p.frame(x0, x1, z0, zm + .03, (s, s, .065, .06), yy, g, c.mat, lod=FINE)
            for x in X[1:-1]: p.mbar(x, z0 + .065, x, zm - .03, .044, yy + .004, g, c.mat)
            p.panes(X, [z0 + .065, zm - .03], g, c.glass); p.quad((x0, yy, zm - .0325), (x1, yy, zm - .0325), (x1, y, zm - .0325), (x0, y, zm - .0325), c.mat, lod=FINE)
        else:
            p.frame(x0, x1, z0, zm - .0325, .024, y + .004, y + .012, c.mat, lod=FINE); q = lambda a, b, yy, h, t: p.quad((a, yy, z0 + .024), (b, yy, z0 + .024), (b, yy, h), (a, yy, h), self.scr, tint=t, lod=FINE); q(x0 + .024, x1 - .024, y + .012, zm - .056, 8)
            for x in X[1:-1]: q(x - .012, x + .012, y + .008, zm - .056, 60)                  # the bar of the lower sash shines through the screen
        s_ = c.sill                                                                         # the stone sill has two strips with a groove between them (photograph 091)
        if s_ and s_["h"] < .16 and not p.flat: p.quad((x0 - .06, -s_["out"] - .003, -s_["h"] * .52), (x1 + .06, -s_["out"] - .003, -s_["h"] * .52), (x1 + .06, -s_["out"] - .003, -s_["h"] * .40), (x0 - .06, -s_["out"] - .003, -s_["h"] * .40), s_["mat"], tint=20, lod=FINE)
    def coarse(self, p, x0, x1, z0, z1, y, c):
        zm = z0 + self.low
        if self.clear: p.quad((x0 + .04, y, z0 + .06), (x1 - .04, y, z0 + .06), (x1 - .04, y, z1 - .04), (x0 + .04, y, z1 - .04), c.glass, lod=(1,)); return
        p.quad((x0 + .04, y, zm + .03), (x1 - .04, y, zm + .03), (x1 - .04, y, z1 - .04), (x0 + .04, y, z1 - .04), c.glass, lod=(1,)); p.quad((x0 + .02, y, z0 + .02), (x1 - .02, y, z0 + .02), (x1 - .02, y, zm - .03), (x0 + .02, y, zm - .03), self.scr, tint=8, lod=(1,))


class ScreenPanel(Solid):
    """A light behind an insect screen, drawn as one matt grey panel (as dark as the screens of Screened)."""
    def fine(self, p, x0, x1, z0, z1, y, c): y += self.recess; p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), SCR, tint=8, lod=FINE)
    def coarse(self, p, x0, x1, z0, z1, y, c): p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), SCR, tint=8, lod=(1,))


SILL = dict(h=.13, out=.05, ext=.045, mat=LT); JOIN = dict(frame=.03, mullion=.10, depth=.17, mat=WH)
def triple(h=1.60, clear=False, use="bedroom", sill=SILL, w=1.79, **k): return Window(w, h, Screened(1, 1.03 + (h - 1.6), clear), div_x=[-w / 6, w / 6], sill=sill, use=use, **{**JOIN, **k})
def single(h=1.60, clear=False, use="bedroom", sill=SILL, w=1.18, **k): return Window(w, h, Screened(2, 1.03 + (h - 1.6), clear), sill=sill, use=use, **{**JOIN, **k})
T3, S1, T3C, S1C = triple(), single(), triple(clear=True, use="lobby"), single(clear=True, use="lobby")
T3T, S1T = triple(1.58, sill=None), single(1.58, sill=None)              # top floor: stand on the stone belt
SLOT = Window(.50, 1.60, Fixed(1, [.64], .04), sill=SILL, use="stair", lod2=False, **JOIN); SLOT_T = Window(.50, 1.58, Fixed(1, [.64], .04), use="stair", lod2=False, **JOIN)


# ---------------------------------------------------------------------------------------------- walls
BL = "cast_stone_rose"                                                    # belts: grey-taupe stone, about .58 of the wall in photographs 091, 095, 100 and 103
BELT = Profile().to(.03, 0).to(.03, .35).to(.055, .35).to(.055, .45).to(0, .46)


def run(b, *a, **k): return b.walls(*a, thrift=True, **k)


def joints(f, us=(), zs=(), z0=9.0, z1=26.0, u0=0.0, u1=None, tint=74, mat=ST):
    """Control joints of the stucco: thin dark lines. They are drawn by late(b) at the end, when all openings are known, and stop at every opening."""
    f.b.__dict__.setdefault("_late", []).append((f, [(u, (z0, z1)) if np.isscalar(u) else u for u in us], [(z, (u0, f.L if u1 is None else u1)) if np.isscalar(z) else z for z in zs], tint, mat))


def _free(a, c, blocks):
    """Parts of a..c outside all blocks."""
    out = [(a, c)]
    for p, q in blocks: out = [r for g, h in out for r in ((g, min(h, p)), (max(g, q), h)) if r[1] - r[0] > .02]
    return out


def late(b):
    for f, us, zs, tint, mat in b.__dict__.pop("_late", ()):
        O = []
        for o in f.ops:
            x0, x1, c, d = o["op"].bounds(); x0, x1 = (-x1, -x0) if o["mirror"] else (x0, x1); O.append((o["u"] + x0, o["u"] + x1, o["v"] + c, o["v"] + d))
        with f.on() as p:
            for a, (c, d) in us:
                for g, h in _free(c, d, [q[2:] for q in O if q[0] - .02 < a < q[1] + .02]): p.quad((a - .009, -.006, g), (a + .009, -.006, g), (a + .009, -.006, h), (a - .009, -.006, h), mat, tint=tint, lod=FINE)
            for a, (c, d) in zs:
                for g, h in _free(c, d, [q[:2] for q in O if q[2] - .02 < a < q[3] + .02]): p.quad((g, -.006, a - .009), (h, -.006, a - .009), (h, -.006, a + .009), (g, -.006, a + .009), mat, tint=tint, lod=FINE)


def belt_joints(f, z0, prof, step=1.04, u0=0.0, u1=None, tint=150, mat=CS, skip=()):
    """Light mortar joints across a belt of flat strips. prof: Profile of the belt; skip: places (u) where the row starts anew, for instance at a pipe."""
    P_ = [tuple(q[:2]) for q in prof.p]; u1 = f.L if u1 is None else u1; cuts = [u0, *skip, u1]
    O = [(o["u"] + o["op"].bounds()[0] - .1, o["u"] + o["op"].bounds()[1] + .1, o["v"] + o["op"].bounds()[2], o["v"] + o["op"].bounds()[3]) for o in f.ops]
    with f.on() as p:
        for a, c in zip(cuts[:-1], cuts[1:]):
            for u in np.arange(a + step / 2, c - .15, step):
                if any(q[0] < u < q[1] and q[2] < z0 + .2 < q[3] for q in O): continue
                for (d0, h0), (d1, h1) in zip(P_[:-1], P_[1:]):
                    if d0 == d1 and h1 - h0 > .05: p.quad((u - .005, -d0 - .004, z0 + h0), (u + .005, -d0 - .004, z0 + h0), (u + .005, -d1 - .004, z0 + h1), (u - .005, -d1 - .004, z0 + h1), mat, tint=tint, lod=FINE)


def spears(p, path, h=.62, tip=.21, spacing=.13, post=2.2, mat="paint_black"):
    """Black iron fence as it stands round the halls: uprights that end in spear heads above the upper rail."""
    q = np.asarray(path, float); p.handrail(q, h=h, mat=mat, kind="pickets", post=post, spacing=spacing, collide=True)
    for a, c in zip(q[:-1], q[1:]):
        n = max(1, int(np.hypot(*(c - a)[:2]) / spacing)); at = a + (c - a) * ((np.arange(n) + .5) / n)[:, None]; rot = float(np.degrees(np.arctan2(c[1] - a[1], c[0] - a[0])))
        p._pickets(at, .007, h, h + tip * .5, rot, mat); p._pickets(at, .014, h + tip * .5, h + tip * .78, rot, mat); p._pickets(at, .006, h + tip * .78, h + tip, rot, mat)


def spout(f, u, zg, z0, eave=1.42, neck=-.5, funnel=(23.33, 22.75), mat=DK, shoe=True, fall=None, box=False):
    """Downpipe: outlet of the gutter, swan neck under the soffit back to the wall, funnel head, straps, shoe. zg: underside of the gutter; neck: how far the outlet stands to the side;
    fall: the neck is one straight pipe that meets the wall this far below the gutter; box: conductor head with a rim and nearly upright sides (photograph 095) instead of a plain funnel;
    funnel=None: one pipe from the gutter down to the ground."""
    zf, zb = funnel or (zg - (fall or 1.28) - .30,) * 2; r = .065; y = -.105
    with f.on(u, 0) as p:
        p.pipe([(neck, -eave + .02, zg + .05), (neck, -eave + .02, zg - .16), (neck * .12, y - .10, zg - 1.02), (0, y, zg - 1.28), (0, y, zf - .02)] if fall is None else [(neck, -eave + .02, zg + .05), (neck, -eave + .02, zg - .09), (0, y, zg - fall), (0, y, zf - .02)], r, mat, n=(8, 0, 0), caps=False, lod=FINE)
        if not funnel: H = []
        elif box: H = [(.205, .27, zf), (.205, .27, zf - .07), (.170, .235, zf - .07), (.145, .21, zf - .31), (.080, .175, zb)]
        else: H = [(.265, .25, zf), (.265, .25, zf - .10), (.080, .185, zb)]
        for (a, d, z1), (c, e, z2) in zip(H[:-1], H[1:]):
            if z1 == z2: p.quad((-c, -e, z2), (-a, -d, z1), (a, -d, z1), (c, -e, z2), mat, lod=FINE); continue
            for q in (((-c, -e, z2), (c, -e, z2), (a, -d, z1), (-a, -d, z1)), ((c, -e, z2), (c, -.005, z2), (a, -.005, z1), (a, -d, z1)), ((-c, -.005, z2), (-c, -e, z2), (-a, -d, z1), (-a, -.005, z1))): p.quad(*q, mat, lod=FINE)
        if funnel: a, d = H[0][:2]; p.quad((-a, -d, zf - .03), (a, -d, zf - .03), (a, -.005, zf - .03), (-a, -.005, zf - .03), "shadow_void", lod=FINE)
        foot = [(0, y, z0 + .22), (0, y - .05, z0 + .10), (0, y - .20, z0 + .06)] if shoe else [(0, y, z0)]; p.pipe([(0, y, zb + .01)] + foot, r, mat, n=(7, 0, 0), caps=shoe, lod=FINE)
        p.quad((-.075, -.12, z0), (.075, -.12, z0), (.075, -.12, zf), (-.075, -.12, zf), mat, lod=(1,))
        if funnel: p.poly([(-.08, -.16, zb), (.08, -.16, zb), (.265, -.16, zf - .1), (.265, -.16, zf), (-.265, -.16, zf), (-.265, -.16, zf - .1)], mat, lod=(1,))
        for z in np.arange(zb - 1.0, z0 + .5, -3.07): p.box(.02, .125, -.125, 0, z, z + .035, mat, skip="BL", lod=FINE, bevel=0)      # stand-off brackets, seen beside the pipe


# ---------------------------------------------------------------------------------------------- roofs
GUTTER = Profile(0, -.45).to(.02, -.45).to(.02, -.36).to(.075, -.36).to(.12, -.28).to(.12, -.055).to(.10, -.055).to(.10, -.12).to(0, -.12)


def tile_ends(b, path, z, low, lod, closed=False):
    """Ends of the tiles above the gutter, in their own shade. Without them one looks from the air between tiles and gutter into the hollow roof. low: floor of the gutter below the edge of the tiles."""
    b.sweep(path, Profile(0, -low).to(0, 0), TILE, z=z, closed=closed, lod=lod, bevel=0, caps=False, tint=20, tol=(0, 0, 0), min_out=(0, 0, 0))


def tiled(b, rg, z, w=None, gables=(), eaves=None, pitch=STEEP, holes=(), name=None, rakes=None, clip=None, drop=DROP, board=.30, over=None, gutter=DK, tint=RED, carry=True, cap=True, soffit=(SOF, 140), trim=DK, spans=None, lip=None):
    """Tiled roof with its underside: painted boards that run away from the walls, box gutter on the eaves, barrel tiles and fascia on the gables. rg is the edge of the tiles, .12 m
    inside the gutter's face. gables / eaves / rakes: numbers of the edges (rakes: gables with an overhang). clip: plan polygon of the soffit that can be seen.
    soffit: material and tint of the boards; trim: colour of the fascia on the gables; spans: {edge: [(from, to)]} where the gutter runs, in metres along that edge (to = None: its end);
    lip: light metal of the gutter's bead and of the strip behind it, what shows from above."""
    from shapely.geometry import LineString, Point, Polygon
    from shapely.ops import unary_union
    cut = unary_union([Polygon(h) for h in holes])                             # where a tower stands in the roof, its boards, fascia and gable tiles stop too
    r = b.roof(rg, z, pitch, gables=gables, holes=holes, mat=TILE, tiles=False, name=name, tint=tint, caps=cap, valley=VALLEY); n = len(r.ring); eaves = [e for e in range(n) if e not in gables] if eaves is None else eaves; rakes = gables if rakes is None else rakes
    if w is not None:
        r.eaves(w, drop=drop, lod=()) if carry else setattr(r, "_drop", drop); gap = r.wall_gap(w).difference(cut); gap = gap.intersection(clip) if clip is not None else gap
        W = np.asarray(w.pts, float); lo, hi = W.min(0), W.max(0)
        for f in r.facets:
            g0 = Polygon(f["ring"]).intersection(gap); nn = np.asarray(r.F.n[f["e"]], float); dd = np.array([-nn[1], nn[0]]); s = W @ dd
            for g, along in ((g0.intersection(_strip(dd, s.min(), s.max(), W)), False), (g0.difference(_strip(dd, s.min(), s.max(), W)), True)):   # beside a gable the boards run away from the gable wall
                for q in getattr(g, "geoms", [g]):
                    if q.geom_type != "Polygon" or q.area < 1e-3: continue
                    c = np.array(q.exterior.coords)[:-1]; c = c if q.exterior.is_ccw else c[::-1]; u, v = (c @ nn, c @ dd) if along else (c @ dd, c @ nn); b.poly(np.c_[c, r._under(f, c, drop)][::-1], soffit[0], uv=np.c_[u * .41 / board, v * 1.1][::-1], tint=soffit[1])
    for a, c in [q for e in eaves for q in _runs(r.ring[e], r.ring[(e + 1) % n], (spans or {}).get(e))]:
        if lip: b.sweep([a, c], Profile(.12, -.118).to(.134, -.112).to(.134, -.052).to(0, -.046), lip, z=z, lod=FINE, bevel=0); b.sweep([a, c], Profile(.126, -.115).to(.126, -.05).to(0, -.046), lip, z=z, lod=(1,), bevel=0, caps=False, tol=(0, 0, 0), min_out=(0, 0, 0)); b.sweep([a, c], Profile(.126, -.05).to(0, -.046), lip, z=z, lod=FAR, bevel=0, caps=False, tol=(0, 0, 0), min_out=(0, 0, 0))
        b.sweep([a, c], GUTTER, gutter, z=z, lod=FINE, bevel=0); b.sweep([a, c], Profile(.0, -.45).to(.06, -.36).to(.12, -.28).to(.12, -.055).to(0, -.055), gutter, z=z, lod=(1,), bevel=0, tol=(0, 0, 0), min_out=(0, 0, 0)); b.sweep([a, c], Profile(.10, -.45).to(0, 0), gutter, z=z, lod=FAR, bevel=0, caps=False, tol=(0, 0, 0), min_out=(0, 0, 0)); tile_ends(b, [a, c], z, .046 if lip else .12, FINE); tile_ends(b, [a, c], z, .046 if lip else .055, (1,))
    P = r.rim()
    for e in rakes:
        a, c = r.ring[e], r.ring[(e + 1) % n]; d = unit(c - a); L = np.linalg.norm(c - a); out = np.array([d[1], -d[0]]); on = [q for q in np.r_[P, P[:1]] if abs((q[:2] - a) @ out) < 1e-3 and -1e-3 < (q[:2] - a) @ d < L + 1e-3]; on = sorted(on, key=lambda q: (q[:2] - a) @ d); on = [q for i, q in enumerate(on) if i == 0 or np.linalg.norm(q - on[i - 1]) > 1e-3]
        free = [(np.asarray(p, float), np.asarray(q, float)) for p, q in zip(on[:-1], on[1:])]
        free = [(p + (q - p) * h.project(Point(g.coords[0])) / h.length, p + (q - p) * h.project(Point(g.coords[-1])) / h.length) for p, q in free for h in [LineString([p[:2], q[:2]])] for g in getattr(h.difference(cut), "geoms", [h.difference(cut)]) if g.length > .02]
        for q0, q1 in free:
            o = np.r_[out, 0.0]; dn = lambda q, h, k=0.0: tuple(q + o * k - [0, 0, h]); f_ = drop + .012; b.quad(dn(q0, f_), dn(q1, f_), dn(q1, 0), dn(q0, 0), trim); b.quad(dn(q0, f_), dn(q0, f_, -.03), dn(q1, f_, -.03), dn(q1, f_), trim, lod=FINE)
            lo_, hi_ = (q0, q1) if q0[2] < q1[2] else (q1, q0); r._cap(lo_ - o * .03 - [0, 0, .035], hi_ - o * .03 - [0, 0, .035], .115, .37, 3)
            b.quad(dn(q0, .072, .083), dn(q0, .072), dn(q1, .072), dn(q1, .072, .083), TILE, tint=tint, lod=MID)                                 # the barrel tiles from below: without it only their ends hang in the sky, a row of small flags
    return r


def apron(f, pts, mat="paint_bluegrey", h=.19):
    """Sheet metal where a lower roof runs against a wall: a pale strip that climbs with the tiles (photograph dorms/088). pts: (u, height of the tiles) along the wall."""
    with f.on() as p:
        for (a, za), (c, zc) in zip(pts[:-1], pts[1:]): p.quad((a, -.03, za - .04), (c, -.03, zc - .04), (c, -.03, zc + h), (a, -.03, za + h), mat, lod=MID); p.quad((a, -.03, za + h), (c, -.03, zc + h), (c, 0, zc + h + .02), (a, 0, za + h + .02), mat, lod=FINE)


def rods(b, lines, h=.45, step=5.2):
    """Lightning rods along ridges and eaves, thin and bare, about 5 m apart (photographs dorms/091, 094, 095, 100, 103). lines: ((x0, y0), (x1, y1)) in plan; each line lies level on the roof."""
    for a, c in lines:
        a, c = np.asarray(a, float), np.asarray(c, float); L = np.linalg.norm(c - a); at = a + (c - a) * np.linspace(0, 1, max(1, round(L / step)) + 1 if L > .1 else 1)[:, None]; m = (a + c) / 2; z = max(r.height(*m) for r in b._roofs if _covers(r, m))
        with b.at(0, 0, z, lod=FINE) as p: p._pickets(np.c_[at, np.zeros(len(at))], .009, -.05, h, float(np.degrees(np.arctan2(*(c - a)[::-1]))), "galvanized")


def open_holes(r):
    """The kit cuts the tiles at the holes of a roof, but the metal of the valleys, the caps and the strip under the tile ends run on across them: stop these at the holes too."""
    from shapely.geometry import LineString, Polygon
    from shapely.ops import unary_union
    H = unary_union([Polygon(h).buffer(.01) for h in r.holes]); lines, edges, b = r.lines, r._tile_edges, r.b
    def out(a, c):
        a, c = np.asarray(a, float), np.asarray(c, float); d = c - a; g = LineString([a[:2], c[:2]]).difference(H); at = lambda v: float((np.asarray(v) - a[:2]) @ d[:2] / (d[:2] @ d[:2]))
        return [(a + d * at(q.coords[0]), a + d * at(q.coords[-1])) for q in getattr(g, "geoms", [g]) if q.length > .05]
    def ends(seg=3, rim=False):
        quad = b.quad; b.quad = lambda A, B, C, D, *m, **k: [quad(p, q, (*q[:2], C[2]), (*p[:2], D[2]), *m, **k) for p, q in out(A, B)]
        try: edges(seg, rim)
        finally: del b.quad
    r.lines = lambda tiled=False: {k: [q for a, c in L for q in out(a, c)] for k, L in lines(tiled).items()}; r._tile_edges = ends; return r


def _covers(r, q):
    from shapely.geometry import Point, Polygon
    return Polygon(r.ring).contains(Point(q))


def boots(b, w=.48, mat="paint_white"):
    """Middle distance: the pale flashing of every vent pipe of roofs/<slug>.json, all that one sees of it from a drone (photographs dorms/087 and 106). Near, the pipes bring their own."""
    import json
    from shapely.geometry import Point, Polygon
    for t in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "roofs", b.slug + ".json"), encoding="utf8"))["things"]:
        if t.get("kind") != "vent_pipe" or t.get("mat", "") in ("roof_metal_red", "roof_metal_dark"): continue          # pipes without a pale flashing do not show
        q = np.array([t["x"], t["y"]], float); r, f = max(((r, f) for r in b._roofs for f in r.facets if Polygon(f["ring"]).contains(Point(q))), key=lambda v: float(v[0]._z(v[1]["k"], v[1]["e"], q)[0]))
        c = q + np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]) * w / 2; b.quad(*[(*u, float(z) + .03) for u, z in zip(c, r._z(f["k"], f["e"], c))], mat, lod=(1,))


def stubs(b, at, r=.05, h=.30, mat="roof_metal_red"):
    """Thin vent pipes painted like the tiles, without the pale flashing of the pipes in the roof files."""
    for x, y in at:
        with b.at(x, y, max(r.height(x, y) for r in b._roofs if _covers(r, (x, y))), lod=FINE) as p: p.pipe([(0, 0, -.06), (0, 0, h)], r, mat, n=(7, 0, 0), caps=True, lod=FINE)


def _runs(a, c, spans):
    """Pieces of an edge from a to c."""
    a, c = np.asarray(a, float), np.asarray(c, float); L = np.linalg.norm(c - a); d = (c - a) / L; return [(a + d * s, a + d * (L if t is None else t)) for s, t in (spans if spans is not None else [(0, None)])]


def _strip(d, lo, hi, W):
    """Everything between two parallels, as wide as the plan of the walls."""
    from shapely.geometry import Polygon
    n = np.array([-d[1], d[0]]); c = W.mean(0); m = c @ n; return Polygon([d * lo + n * (m - 200), d * hi + n * (m - 200), d * hi + n * (m + 200), d * lo + n * (m + 200)])


def frieze(f, zs=None, h=.32, mat=DK):
    """Dark board under the soffit of an eave wall."""
    with f.on() as p: z = f.z1 if zs is None else zs; p.box(0, f.L, -.03, 0, z - h, z + .01, mat, skip="BT", lod=MID, bevel=0)


def gable_trim(f, d1=.12, d2=.28, mat=DK):
    """Under the soffit of a gable: a dark strip and below it a grey-green board that stands proud."""
    top = [(0.0, f.z1)] + [tuple(q) for q in (f.outline or [])] + [(f.L, f.z1)]
    with f.on() as p:
        for (u0, z0), (u1, z1) in zip(top[:-1], top[1:]):
            p.quad((u0, -.012, z0 - d1), (u1, -.012, z1 - d1), (u1, -.012, z1), (u0, -.012, z0), mat, lod=FINE); p.quad((u0, -.04, z0 - d2), (u1, -.04, z1 - d2), (u1, -.04, z1 - d1), (u0, -.04, z0 - d1), FRZ, tint=92, lod=MID)
            p.quad((u0, 0, z0 - d2), (u1, 0, z1 - d2), (u1, -.04, z1 - d2), (u0, -.04, z0 - d2), FRZ, tint=70, lod=FINE); p.quad((u0, -.04, z0 - d1), (u1, -.04, z1 - d1), (u1, 0, z1 - d1), (u0, 0, z0 - d1), FRZ, tint=92, lod=FINE)


def foot(f, zc, z0=None, tint=84, u0=0.0, u1=None):
    """Foot of the stucco walls: a thin light course under the sills (its top at zc), a row of dark dressed stones, below it granite rubble."""
    f.zone(-9, zc - .50, GR); f.zone(zc - .50, zc - .10, "granite", tint=tint); u1 = f.L if u1 is None else u1
    with f.on() as p:
        p.box(u0, u1, -.04, 0, zc - .11, zc, CS, tint=150, skip="B", lod=FINE, bevel=0); p.quad((u0, -.012, zc - .11), (u1, -.012, zc - .11), (u1, -.012, zc), (u0, -.012, zc), CS, tint=150, lod=(1,)); n = max(1, round((u1 - u0) / .62)); rng = np.random.default_rng(int(abs(f.a[0] * 7 + f.a[1] * 13)))
        for u in u0 + (np.arange(1, n) + rng.uniform(-.16, .16, n - 1)) * (u1 - u0) / n: p.quad((u - .008, -.008, zc - .49), (u + .008, -.008, zc - .49), (u + .008, -.008, zc - .11), (u - .008, -.008, zc - .11), CS, tint=140, lod=FINE)
        p.quad((u0, -.008, zc - .508), (u1, -.008, zc - .508), (u1, -.008, zc - .490), (u0, -.008, zc - .490), CS, tint=140, lod=FINE)


def cols(f, axis, xs, op, zs):
    """The same window on several axes and storeys. axis: turns a plan coordinate into the place along the wall."""
    for x in np.atleast_1d(xs):
        for z in np.atleast_1d(zs): f.put(op, axis(float(x)), float(z))


def glazing(w, h, xs=(), zs=(), sp=(), mat=WH, cap=(.06, .05), use="stair", glass="glass_curtain", **k):
    """Tall staircase or lounge window. xs: mullions from its left edge, zs: transoms from its sill (metres), sp: numbers of the closed rows from below."""
    return Curtain(w, h, [x / w for x in xs] or 1, [z / h for z in zs] or 1, cap=cap, mat=mat, glass=glass, spandrel=sp, spandrel_mat="glass_dark", use=use, depth=.10, **k)


class Bay(Curtain):
    """Glazed wall with its bars where the building has them, in metres from the lower left corner. xs: upright bars; zs: cross bars of every column; own / skip: {column: (heights)};
    bars: short uprights (x, z0, z1); cross: short cross bars (x0, x1, z); dark: closed fields (z0, z1) or (column, z0, z1); doors: {column: (height, leaves, Leaf)}; open: sides ("L", "R") where the glass meets the glass of the
    neighbouring wall at a corner without a post (the opening then reaches the end of its wall); dmat: material of the door leaves if they are not like the frames."""
    def __init__(self, w, h, xs=(), zs=(), own=None, skip=None, bars=(), cross=(), dark=(), doors=None, mat=WH, cap=(.07, .06), glass="glass_curtain", smat="glass_dark", use="lobby", depth=.10, open="", dmat=None, **k):
        self.dmat = dmat; super().__init__(w, h, 1, 1, cap=cap, mat=mat, glass=glass, spandrel_mat=smat, use=use, depth=depth, **k); self.X = [-w / 2, *(x - w / 2 for x in xs), w / 2]; self.zs, self.own, self.miss, self.bars_, self.cross, self.dark, self.leaves, self.open = zs, own or {}, skip or {}, bars, cross, dark, doors or {}, open
    def _rows(self, i): return [0.0, *sorted({float(z) for z in self.zs if z not in self.miss.get(i, ())} | {float(z) for z in self.own.get(i, ())} | ({float(self.leaves[i][0])} if i in self.leaves else set())), self.h]
    def _timber(self):
        if not self.dmat: return self
        import copy
        c = copy.copy(self); c.mat = self.dmat; return c
    def _shut(self, i, z0, z1): return any((len(q) == 2 or q[0] == i) and q[-2] < (z0 + z1) / 2 < q[-1] for q in self.dark)
    def _rim(self, p, o, d, mat, lod, bottom=None, y0=0.0, foot=0.0):
        if not self.open: return super()._rim(p, o, d, mat, lod, bottom, y0, foot)
        a, H = self.w / 2, self.h; L, R = -a + ("L" in self.open) * d, a - ("R" in self.open) * d; p.quad((-a, 0, 0), (a, 0, 0), (R, d, 0), (L, d, 0), bottom or mat, lod=lod); p.quad((L, d, H), (R, d, H), (a, 0, H), (-a, 0, H), mat, lod=lod)
        if "L" not in self.open: p.quad((-a, 0, 0), (-a, d, 0), (-a, d, H), (-a, 0, H), mat, lod=lod)
        if "R" not in self.open: p.quad((a, d, 0), (a, 0, 0), (a, 0, H), (a, d, H), mat, lod=lod)
    def fill(self, p, mat):
        w, o = self.cap; d, h, H, a = self.depth, w / 2, self.h, self.w / 2; n = len(self.X) - 1; X_ = [*self.X]; X_[0] += ("L" in self.open) * d; X_[-1] -= ("R" in self.open) * d
        for i in range(n):
            x0, x1, Z = X_[i], X_[i + 1], self._rows(i); c0, c1 = x0 + (h if i else 0 if "L" in self.open else w), x1 - (h if i < n - 1 else -o if "R" in self.open else w)
            for j, (z0, z1) in enumerate(zip(Z[:-1], Z[1:])):
                if j == 0 and i in self.leaves: _Leaves(*self.leaves[i][1:]).fine(p, c0, c1, 0, z1 - h, d - .02, self._timber()); p.mark("door", (x0 + x1) / 2, 0, 0, w=round(x1 - x0, 2), glass=True, h=round(z1, 2))
                else: X = [x0, *sorted(x - a for x, zl, zh in self.bars_ if x0 < x - a < x1 and zl < (z0 + z1) / 2 < zh), x1]; p.panes(X, [z0, z1], d, self.smat if self._shut(i, z0, z1) else self.glass, lod=FINE, under=False)
                if j: p.box(c0, c1, d - o, d, z0 - h, z0 + h, self.mat, skip="BLR", lod=FINE, bevel=0)
            if i not in self.leaves: p.box(c0, c1, d - o, d, 0, w, self.mat, skip="BLRD", lod=FINE, bevel=0)
            p.box(c0, c1, d - o, d, H - w, H, self.mat, skip="BLRT", lod=FINE, bevel=0)
        for i, x in enumerate(self.X):
            if (i == 0 and "L" in self.open) or (i == n and "R" in self.open): continue
            x = min(max(x, -a + h), a - h); p.box(x - h, x + h, d - o, d, 0, H, self.mat, skip="BTD" + ("L" if i == 0 else "R" if i == n else ""), lod=FINE, bevel=0)
        for x, z0, z1 in self.bars_: p.box(x - a - h * .7, x - a + h * .7, d - o * .9, d, z0, z1, self.mat, skip="BTD", lod=FINE, bevel=0)
        for x0, x1, z in self.cross: p.box(x0 - a, x1 - a, d - o * .9, d, z - h * .7, z + h * .7, self.mat, skip="BLR", lod=FINE, bevel=0)
        for l in (1, 2): self._paint_fill(p, l, d if l == 1 else 0)
    def _paint_fill(self, p, l, y):
        a = self.w / 2; q = lambda x0, x1, z0, z1, yy, m: p.quad((x0, yy, z0), (x1, yy, z0), (x1, yy, z1), (x0, yy, z1), m, lod=(l,)); q(-a, a, 0, self.h, y, self.glass)
        for r in self.dark:
            if len(r) == 2 and r[1] - r[0] > (.2 if l == 1 else .7): q(-a, a, r[0], r[1], y - (.02 if l == 1 else .06), self.smat)
        if l == 1:
            w = self.cap[0]; h = w / 2; n = len(self.X) - 1
            for x in self.X[("L" in self.open):len(self.X) - ("R" in self.open)]: x = min(max(x, -a + h), a - h); q(x - h, x + h, 0, self.h, y - .045, self.mat)
            q(-a, a, self.h - w, self.h, y - .055, self.mat)
            for z in self.zs:
                i = 0
                while i < n:
                    if z in self.miss.get(i, ()): i += 1; continue
                    j = i
                    while j + 1 < n and z not in self.miss.get(j + 1, ()): j += 1
                    q(self.X[i], self.X[j + 1], z - h, z + h, y - .055, self.mat); i = j + 1


def slab(b, rg, z0, z1, mat=ST, edge=DK, tint=None, lip=.07):
    """Projecting roof shelf over a bay: smooth body and a thin dark drip edge on top."""
    b.extrude(rg, z0, z1 - lip, mat, top=False, bottom=True, tint=tint, tol=(0, 0, 0), bevel=0); b.extrude([tuple(q) for q in rg], z1 - lip, z1, edge, tol=(0, 0, 0), bevel=0)


# ============================================================================================== Eagle Hall
EZ = (20.65, 17.32, 14.01)                                               # sills of the fourth, third and second storey of the high blocks; the top windows stand on the belt at 23.99
S1B, T3B = single(sill=None), triple(sill=None)
GS = Window(1.18, 1.60, Fixed(2, [.64], .045, muntin=.045), sill=SILL, use="lobby", **JOIN)   # ground floor singles: two by two clear panes
LOW = Window(1.18, 1.60, Fixed(2, [.64], .045, muntin=.045), surround=(P.flat(.20, .03), CS), use="bedroom", **JOIN)     # basement storey, in the granite
LOWS = Window(.50, 1.60, Fixed(1, [.64], .04), surround=(P.flat(.16, .03), CS), use="stair", lod2=False, **JOIN)
VENTL = Window(.83, .22, Louver(.06), mat="louver", frame=.02, depth=.04, lod2=False)


def panel(f, u, w=1.5, z0=10.18, z1=12.23):
    """Outline of the shallow field round a window of the ground floor."""
    joints(f, [(u - w / 2, (z0, z1)), (u + w / 2, (z0, z1))], [(z1, (u - w / 2, u + w / 2))])


def eagle():
    b = Building("eagle", "Eagle Hall", osm=["way/51310984"], origin=(140, 400), angle=.85, floors=(6.1, 9.5, 12.85, 13.16, 16.2, 16.5, 19.55, 19.86, 23.2)); b.services = None; b.thrift = "far"
    from shapely.geometry import box
    # ---- south block: street side (triples on top, singles below), court side (singles on top, triples below), its two gables
    s = run(b, [(-21.65, -15.80), (17.43, -15.80), (17.43, -2.16), (11.8, -2.16), (11.8, -.80), (-21.65, -.80)], 26.10, None, ST, name="south block"); s[3].skip = True
    r = tiled(b, ring(-22.37, -17.12, 11.6, .55), 25.95, s, gables=[1, 3], rakes=[3], name="south roof", clip=box(-23, -18, 11.6, 1).difference(box(4.6, -.9, 12, 1)), holes=[ring(9.05, -8.62, 11.6, -6.46)], cap=False, trim=RAKE); r._cap(np.array([-22.37, -8.285, 29.991]), np.array([9.05, -8.285, 29.991]))
    tiled(b, ring(11.6, -17.12, 18.14, -.84), 25.95, s, gables=[1, 3], rakes=[1], name="south roof, east", clip=box(11.6, -18, 19, -.5).difference(box(4, -2.2, 12.72, 0)), trim=RAKE)
    face(b, [(11.6, .55, 25.50), (11.6, .55, 25.97), (11.6, -6.46, 29.157), (11.6, -8.138, 29.288), (11.6, -.84, 25.93)], (1, 0, 0), DK); face(b, [(11.6, -8.62, 29.51), (11.6, -8.62, 29.838), (11.6, -8.98, 29.674)], (1, 0, 0), DK)
    # the top of the hatch house goes on as a flat arm, sunk into the tiles as far as the ridge (lidar .05 m, aerial photograph of 2025)
    A = dict(mat="paint_brickred", tint=150); face(b, [(9.05, -6.46, 29.157), (11.6, -6.46, 29.157), (11.6, -8.62, 29.326), (9.05, -8.62, 29.326)], (0, 0, 1), **A); face(b, [(9.05, -6.46, 29.157), (9.05, -8.62, 29.326), (9.05, -8.62, 29.838), (9.05, -8.285, 29.991)], (1, 0, 0), **A)
    face(b, [(9.05, -8.62, 29.326), (11.6, -8.62, 29.326), (11.6, -8.62, 29.838), (9.05, -8.62, 29.838)], (0, 1, 0), **A); face(b, [(11.6, -8.138, 29.288), (11.6, -8.62, 29.326), (11.6, -8.62, 29.509)], (-1, 0, 0), **A)
    f = s[0]; ax = lambda x: x + 21.65; X = (-19.44, -15.24, -10.94, -7.04, -3.44, .26, 3.86, 7.46, 11.56, 15.56)
    cols(f, ax, X[:-1], T3T, 23.99); cols(f, ax, X[-1:], S1T, 23.99); cols(f, ax, X, S1, EZ[:2]); cols(f, ax, X, S1B, EZ[2]); cols(f, ax, X, S1, 10.35)
    mid = [(a + c) / 2 for a, c in zip(X[:-1], X[1:])]; joints(f, [(ax(x), q) for x in mid for q in ((9.4, 13.56), (14.0, 23.54))], (20.51, 17.18, 12.25)); [spout(f, ax(x), 25.59, 9.62) for x in (-17.24, -8.74, 2.16, 9.16)]; [panel(f, ax(x)) for x in X]
    f = s[1]; ay = lambda y: y + 15.80; Y = (-5.27, -12.54)
    cols(f, ay, Y + (-8.85,), S1T, 23.99); cols(f, ay, Y, S1, EZ[:2]); cols(f, ay, Y, S1B, EZ[2]); cols(f, ay, Y + (-8.85,), S1, 10.35); f.put(Void(2.0, 8.65, passage=False, depth=.13, reveal=ST, lod2=False), ay(-8.80), 14.0)
    q = run(b, [(17.30, -9.80), (17.30, -7.80)], 22.65, 14.0, "stucco_greige", closed=False, tint=118, name="recess of the east gable", below=0, shadow=False)[0]; cols(q, lambda y: y + 9.80, -8.85, T3, EZ[:2]); q.put(T3B, .95, EZ[2] + .01); joints(q, (), (17.18, 20.51), mat="stucco_greige")
    joints(f, [(ay(y), q) for y in (-10.87, -6.86, -3.70) for q in ((9.78, 13.56), (14.0, 23.54))] + [(ay(y), (24.0, 25.7)) for y in (-10.7, -7.0)], (9.78, (17.18, (0, 5.95)), (17.18, (8.1, 13.64)), (20.51, (0, 5.95)), (20.51, (8.1, 13.64)), 25.86)); [panel(f, ay(y)) for y in Y + (-8.85,)]
    for y in Y + (-8.85,): f.put(VENTL, ay(y), 12.40)
    s.band(23.54, BELT, BL, tint=20, sides=[0, 1, 2, 4, 5], lod=ALL); s.band(13.56, BELT.scaled(1, .957), BL, tint=20, sides=[0, 1, 2], lod=MID)
    f = s[4]; ax = lambda x: 11.8 - x
    cols(f, ax, (-.28, -3.4, -7.2, -11.6, -16.0, -19.7), S1T, 23.99); cols(f, ax, .05, S1, EZ); cols(f, ax, -3.45, T3, EZ); cols(f, ax, .30, S1, 10.35); cols(f, ax, (-3.2, -7.0, -11.2, -15.6, -20.1), T3, 10.35)
    joints(f, [ax(x) for x in (2.2, -1.75, -5.3)] + [(ax(x), (9.4, 12.2)) for x in (-9.1, -13.4, -17.9)], ((20.51, (0, 20.6)), (17.18, (0, 20.6)), (13.92, (0, 20.6)), 12.25)); spout(f, ax(-7.45), 25.59, 9.5)
    f = s[5]; ay = lambda y: -.80 - y
    cols(f, ay, (-3.48, -12.88), T3T, 23.99); cols(f, ay, -8.18, S1T, 23.99); cols(f, ay, (-8.18, -12.88), S1, EZ + (10.35,)); f.put(T3, ay(-2.5), 10.30); joints(f, [ay(-10.5), ay(-5.6)], (20.51, 17.18, 13.92, 12.25, 25.86))
    for k in (0, 4): frieze(s[k])
    frieze(s[2]); gable_trim(s[1]); gable_trim(s[5])
    # ---- east block: clear triples of the common rooms next to the south gable, the staircase in the middle; court side with triples
    e = run(b, ring(.42, 7.87, 15.49, 50.65), 26.10, None, ST, name="east block")
    tiled(b, ring(-.74, 7.16, 16.84, 51.4), 25.965, e, gables=[0, 2], name="east roof", trim=RAKE)
    f = e[1]; ay = lambda y: y - 7.87; Y = (21.1, 25.5, 33.8, 38.2, 42.2, 45.7)
    cols(f, ay, (10.27, 13.37), T3C, EZ); cols(f, ay, (10.27, 13.37) + Y, T3T, 23.99); cols(f, ay, 17.53, S1T, 23.99); cols(f, ay, (17.53,) + Y, S1, EZ + (10.35,)); cols(f, ay, 48.3, SLOT, EZ + (10.35,)); cols(f, ay, 48.3, SLOT_T, 23.99)
    f.put(glazing(2.1, 13.0, (.7, 1.4), (1.6, 2.15, 3.45, 4.9, 5.4, 6.8, 8.3, 8.85, 10.2, 11.6), (2, 5, 8), mat=BZ), ay(29.65), 10.40)
    joints(f, [(ay(y), (10.36, 23.54)) for y in (11.81, 16.18, 19.42, 23.3, 27.6, 31.8, 40.2, 47.1)], ((20.51, (0, 20.7)), (20.51, (22.9, f.L)), (17.18, (0, 20.7)), (17.18, (22.9, f.L)), (13.92, (8.45, 20.7)), (13.92, (22.9, f.L)), (12.25, (8.45, 20.7)), (12.25, (22.9, f.L))))
    for y, nk in ((15.62, .63), (23.5, .5), (36.0, .5), (44.0, .5)): spout(f, ay(y), 25.59, 16.75 if y < 16 else float(b.ground(15.9, y)) + .05, eave=1.35, neck=nk)
    f = e[3]; ay = lambda y: 50.65 - y; Y = (10.02, 13.66, 17.31, 21.27, 25.61, 29.69, 34.21, 39.13); YT = (9.95, 13.5, 17.1, 20.95, 25.5, 29.6, 34.1, 38.98, 46.26, 48.66)
    cols(f, ay, YT, S1T, 23.99); cols(f, ay, 42.5, SLOT_T, 23.99); cols(f, ay, 42.6, SLOT, EZ + (10.35,)); cols(f, ay, Y, T3, (EZ[0], EZ[1])); cols(f, ay, Y[5:], T3, (EZ[2], 10.35)); f.put(T3, ay(25.61), 10.35)
    st = dict(xs=(1.03, 2.06, 3.09), mat=BZ); f.put(Void(4.12, 12.05, passage=False, depth=.45, reveal=ST), ay(47.40), 10.15)
    q = run(b, [(.87, 49.46), (.87, 45.34)], 22.2, 10.15, ST, closed=False, name="recess of the staircase", below=0, shadow=False)[0]; q.put(glazing(3.9, 5.33, (.97, 1.95, 2.92), (1.16, 1.7, 3.3, 4.8), (2,), mat=BZ), 2.06, 10.30); q.put(glazing(3.9, 5.08, (.97, 1.95, 2.92), (1.43, 1.93, 3.28, 4.53), (2,), mat=BZ), 2.06, 16.97)
    joints(f, [(ay(y), (17.0 if y < 27 else 10.05, 23.54)) for y in (11.75, 15.32, 19.03, 23.0, 27.6, 32.0, 36.2, 41.0, 44.2)], ((20.51, (5.4, f.L)), (17.18, (5.4, f.L)), (13.92, (5.4, 22.7)), (12.25, (5.4, 22.7))))
    for y in (8.25, 23.64, 36.86, 50.35): spout(f, ay(y), 25.59, 16.75 if y < 28 else 9.55, eave=1.12, neck=.5 if y < 50 else -.5)
    e.band(23.54, BELT, BL, tint=20); frieze(e[1]); frieze(e[3])
    for k in (0, 2): gable_trim(e[k]); joints(e[k], (3.8, 7.53, 11.3), (20.51, 17.18, 13.92, 25.86))
    # ---- north block, one storey lower
    n = run(b, [(-26.94, 54.69), (8.2, 54.69), (8.2, 56.44), (17.2, 56.44), (17.2, 70.51), (-26.94, 70.51)], 22.75, None, ST, name="north block"); n[1].skip = True
    tiled(b, ring(-27.66, 54.06, 8.2, 71.81), 22.60, n, gables=[1, 3], rakes=[3], name="north roof", clip=box(-28, 53, 8.2, 72), trim=RAKE)
    tiled(b, ring(8.2, 55.14, 17.91, 71.81), 22.60, n, gables=[1, 3], rakes=[1], name="north roof, east", clip=box(8.2, 53, 19, 72), trim=RAKE)
    f = n[0]; ax = lambda x: x + 26.94
    cols(f, ax, (-25.3, -21.1, -16.8, -12.84, -9.16, -5.48, -1.8), S1T, 20.51); cols(f, ax, (-12.93, -9.25, -5.57), T3, (17.25, 13.92, 10.20)); cols(f, ax, -1.84, S1, (17.25, 13.92, 10.20))
    joints(f, [(ax(x), (10.0, 20.05)) for x in (-11.0, -7.4, -3.6)] + [(ax(x), (20.5, 22.4)) for x in (-23.2, -19, -14.9, -11.0, -7.4, -3.6)], ((17.1, (13.0, f.L)), (13.78, (13.0, f.L)), (11.8, (13.0, f.L))))
    spout(f, ax(-14.0), 22.24, 19.95, eave=.75, funnel=(21.6, 21.1), shoe=False); spout(f, ax(-.14), 22.24, 9.55, eave=.75, funnel=(19.75, 19.17))
    f = n[4]; ax = lambda x: 17.2 - x; X = (5.8, 2.0, -1.8, -5.5, -9.2, -13.0, -16.86, -20.88)
    cols(f, ax, X + (-24.84,), T3T, 20.55); cols(f, ax, X, S1, (17.25, 13.95, 10.35)); [panel(f, ax(x), z0=10.3, z1=12.2) for x in X]
    joints(f, [(ax(x), (10.3, 20.12)) for x in [(a + c) / 2 for a, c in zip(X[:-1], X[1:])] + [-22.9]], ((17.1, (9.0, 42.0)), (13.8, (9.0, 42.0))))
    for x, z0 in ((3.9, 4.85), (-7.35, 8.05), (-18.95, 4.55)): spout(f, ax(x), 22.24, z0, eave=1.30, funnel=(19.75, 19.17), shoe=z0 < 6)
    f = n[3]; ay = lambda y: y - 56.44
    cols(f, ay, (59.3, 62.9, 66.7), S1T, 20.51); cols(f, ay, (59.3, 62.9), S1, (17.25, 13.92, 10.35)); joints(f, [(ay(y), (10.2, 20.05)) for y in (61.1, 64.7)], (17.1, 13.8, 12.2))
    n.band(20.05, BELT, BL, tint=20, sides=[0, 2, 3, 4, 5]); [frieze(n[k]) for k in (0, 2, 4)]; gable_trim(n[3]); gable_trim(n[5])
    for q, z in ((s, 23.99), (e, 23.99), (n, 20.5)): q.zone(z, 40, "stucco_greige", 112)               # the top storey is a shade darker (photograph 091)
    eagle_bays(b, n); eagle_links(b); eagle_front(b); eagle_portal(b); eagle_foot(b, s, e, n); eagle_stair(b); eagle_terraces(b)
    rods(b, (((-21.9, -8.285), (8.6, -8.285)), ((12.0, -8.98), (17.7, -8.98)), ((8.05, 7.7), (8.05, 50.9)), ((-27.2, 62.935), (7.8, 62.935)), ((8.8, 63.475), (17.5, 63.475)),
             ((-21.9, -16.6), (11.2, -16.6)), ((12.0, -16.6), (17.7, -16.6)), ((-21.9, .05), (4.0, .05)), ((-.25, 7.7), (-.25, 50.9)), ((16.35, 7.7), (16.35, 50.9)), ((-27.2, 54.55), (-.3, 54.55)), ((-27.2, 71.3), (7.8, 71.3)), ((8.8, 71.3), (17.5, 71.3))))
    late(b); boots(b); return b


def eagle_foot(b, s, e, n):
    """Plinths, basement windows, the light well on the court and the open porch on Eagle Row."""
    for k in (0, 1, 2, 4, 5): s[k].zone(-9, 9.78, CS, 112)
    foot(e[1], 10.21, u0=8.43); foot(e[2], 10.21); foot(e[3], 10.21, u1=22.6); foot(n[2], 10.03, u0=3.9)
    ay = lambda y: y - 7.87; cols(e[1], ay, 45.7, LOW, 6.5); cols(e[1], ay, 48.3, LOWS, 6.5)
    with e[3].on(50.65 - 44.0, 9.5) as p: p.window_well(4.8, d=1.9, h=.25, mat=GR)
    F, H, xc = 4.72, 7.60, -4.3; f = n[4]; f.put(Void(10.2, H - F + .3, depth=.5, reveal=GR, lintel=dict(h=.38, ext=.30, out=.03, mat=LT)), 17.2 - xc, F - .3)
    r = run(b, [(-9.9, 68.35), (-9.9, 70.01), (1.3, 70.01), (1.3, 68.35), (-9.9, 68.35)], H + .15, F - .3, GR, closed=False, name="street porch", below=0, shadow=False); r[1].put(Void(10.2, H - F + .3, depth=.012, reveal=GR), xc + 9.9, F - .3)
    door = lambda hand: Leaf("g", (1,), stile=.10, kick=.22, handle="long", hmat="aluminium", hand=hand)
    r[3].put(Curtain(8.4, 2.78, [.196, .387, .5, .613, .804], [.79], cap=(.07, .06), mat=WH, glass="glass_window", doors={2: door("right"), 3: door("left")}, depth=.10, use="lobby"), 1.3 - xc, F + .01)
    q = [(-9.9, 68.35), (1.3, 68.35), (1.3, 70.53), (-9.9, 70.53)]; b.poly([(x, y, F) for x, y in q], BRICK); b.collide_quad(*[(x, y, F) for x, y in q]); b.poly([(x, y, H + .12) for x, y in ring(-9.9, 68.35, 1.3, 70.03)][::-1], "plaster_ceiling", tint=110); b.pit(ring(-9.6, 68.45, 1.0, 70.51), F - .15)
    for x in (-7.2, -4.3, -1.4): b.mark("light", x, 69.3, H, light="spot")
    b.note("Eagle, porch on Eagle Row: width and height of the opening from the aerial photographs of 2024 (.3 m); its depth, the storefront and the door behind it guessed")


def eagle_stair(b):
    """Granite stair with one turn from the court down to Eagle Row, west of the north block (lidar .1 m, photograph 094), and the retaining wall that goes on to Raoul Hall."""
    F, M, G, E = 9.46, 7.30, 5.05, 4.47; SM = "step_stone"
    with b.at(-30.35, 52.70, F, rot=-90) as p: p.steps(1.5, 14, (F - M) / 14, .35, SM, cheeks=None)
    with b.at(-35.0, 54.80, M, rot=90) as p: p.steps(1.5, 15, (M - G) / 15, .36, SM, cheeks=None)
    with b.at(-28.70, 56.10, G, rot=180) as p: p.steps(2.5, 4, (G - E) / 4, .30, SM, cheeks=None)
    for r, z in ((ring(-37.55, 51.95, -34.90, 53.6), M), (ring(-37.55, 53.6, -35.0, 55.55), M), (ring(-29.96, 54.05, -27.45, 56.1), G)): b.poly([(x, y, z) for x, y in r], CON); b.collide_quad(*[(x, y, z) for x, y in r])
    # paved head of the stair: the ground falls towards the light well over the last three metres
    b.extrude([(-30.344, 51.95), (-29.1, 51.95), (-29.1, 50.72), (-27.1, 50.72), (-27.1, 53.46), (-30.344, 53.46)], F - 1.4, F + .035, "concrete_smooth", cap_mat="walk_concrete", tol=(0, 0, 0), bevel=0, lod=MID, collide=True)
    w = dict(mat=GR, coping=.10, coping_mat="granite", over=.03)
    with b.at(lod=MID) as p:
        p.garden_wall([(-27.45, 53.75), (-30.4, 53.75), (-34.93, 53.75)], [9.97, 9.97, 7.74], thick=.6, base=3.7, **w); p.garden_wall([(-29.75, 51.625), (-38.2, 51.625)], 9.87, thick=.65, base=6.6, **w)
        p.garden_wall([(-37.875, 51.95), (-37.875, 56.2)], 9.87, thick=.65, base=3.7, **w); p.garden_wall([(-37.55, 55.875), (-35.0, 55.875), (-29.95, 55.875)], [7.72, 7.72, 5.47], thick=.65, base=3.7, **w)
        p.garden_wall([(-38.2, 56.0), (-46.0, 56.05), (-50.2, 56.1), (-53.4, 56.2)], [9.87, 9.87, 9.95, 10.55], thick=.5, base=3.7, **w)
    b.quad((-29.95, 56.2, 3.7), (-37.5, 56.2, 3.7), (-37.5, 56.2, 7.7), (-29.95, 56.2, 5.4), GR, lod=FAR); b.quad((-37.5, 56.2, 3.7), (-53.4, 56.3, 3.7), (-53.4, 56.3, 9.9), (-37.5, 56.2, 9.8), GR, lod=FAR); b.quad((-37.5, 56.2, 9.8), (-53.4, 56.3, 9.9), (-53.4, 55.8, 9.9), (-37.5, 55.8, 9.8), "granite", lod=FAR)
    with b.at(-29.425, 51.625, F) as p: p.box(-.325, .325, -.325, .325, -1.6, .93, GR, skip="D"); p.box(-.385, .385, -.385, .385, .93, 1.05, "granite"); p.collide_box(-.325, .325, -.325, .325, -.5, 1.05) if hasattr(p, "collide_box") else b.collide_box(-.325, .325, -.325, .325, -.5, 1.05)
    with b.at(0, 0, 0, lod=MID) as p:
        p.handrail([(-27.5, 53.75, 9.97), (-30.3, 53.75, 9.97)], h=.62, mat="paint_black", kind="pickets", post=1.4, spacing=.13); p.handrail([(-29.8, 51.625, 9.87), (-37.875, 51.625, 9.87), (-37.875, 55.9, 9.87)], h=.68, mat="paint_black", kind="pickets", post=1.4, spacing=.13)
        for q in ([(-30.25, 52.06, F), (-34.95, 52.06, M)], [(-35.05, 55.44, M), (-29.9, 55.44, G)]): p.handrail(q, h=.90, r=.021, mat="paint_black", post=2.3, end=.28)
    b.pit([(-37.9, 51.62), (-30.36, 51.62), (-30.36, 53.75), (-27.45, 53.75), (-27.45, 56.95), (-29.95, 56.95), (-29.95, 55.9), (-37.9, 55.9)], 4.2)


def eagle_terraces(b):
    """Two levels down the east side to Eagle Row: granite walls against the building, two flights beside them (lidar of 2018, .2 m)."""
    w = dict(mat=GR, coping=.10, coping_mat="granite", over=.03); SM = "step_stone"
    with b.at(lod=MID) as p: p.garden_wall([(15.49, 28.75), (20.25, 28.75)], 9.98, thick=.45, base=7.0, **w); p.garden_wall([(15.49, 42.75), (20.25, 42.75)], 7.95, thick=.45, base=4.9, **w)
    for y, z, z0 in ((28.98, 9.98, 7.0), (42.98, 7.95, 4.9)): b.quad((20.4, y, z0), (15.49, y, z0), (15.49, y, z), (20.4, y, z), GR, lod=FAR)
    with b.at(21.80, 28.45, 9.92, rot=180) as p: p.steps(2.65, 15, .152, .385, SM, cheeks=None, landing=1.15)      # measured 9.87; the planting bed drawn under this landing reaches 9.903, the walk at the foot lies on 7.64
    with b.at(21.80, 41.50, 7.55, rot=180) as p: p.steps(2.65, 7, .15, .36, SM, cheeks=None, landing=1.08)
    for y, z in ((28.45, 9.92), (41.50, 7.55)): b.quad((20.475, y, z - .7), (23.125, y, z - .7), (23.125, y, z - .002), (20.475, y, z - .002), SM, lod=MID)
    with b.at(21.80, 46.30, 6.50, rot=180) as p: p.steps(2.65, 7, .153, .42, SM, cheeks=None)
    b.pit(ring(20.40, 29.55, 23.20, 34.90), 7.05); b.pit(ring(20.40, 42.50, 23.20, 48.70), 4.98)
    r = ring(20.48, 44.74, 23.12, 46.30); b.poly([(x, y, 6.50) for x, y in r], CON); b.collide_quad(*[(x, y, 6.50) for x, y in r])
    for x in (20.25, 23.35):
        with b.at(lod=MID) as p:
            p.garden_wall([(x, 28.52), (x, 29.7), (x, 35.0), (x, 35.45)], [10.25, 10.25, 8.05, 8.05], thick=.45, base=6.9, **w); p.garden_wall([(x, 42.52), (x, 43.3), (x, 44.75), (x, 46.3), (x, 48.85), (x, 49.2)], [7.95, 7.70, 6.95, 6.95, 5.90, 5.90] if x < 22 else [7.95, 7.80, 7.45, 7.40, 7.15, 7.15], thick=.45, base=4.8, **w)   # the lawn on the outer side is higher: that wall holds it
    with b.at(0, 0, 0, lod=MID) as p:
        for q in ([(20.62, 29.7, 9.92), (20.62, 35.0, 7.64)], [(20.62, 42.68, 7.55), (20.62, 44.74, 6.5), (20.62, 46.3, 6.5), (20.62, 48.82, 5.43)]): p.handrail(q, h=.92, r=.021, mat="paint_black", post=2.6, end=.28)
    b.note("Eagle, terraces and two flights on the east side: levels and lines from the lidar points, material and railings guessed")


def gutter_box(b, path, z, mat=DK, h=.36, d=.13):
    """Square gutter straight on the wall."""
    b.sweep(path, Profile(0, -h).to(d - .04, -h).to(d, -h + .08).to(d, 0).to(d - .02, 0).to(d - .02, -.06).to(0, -.06), mat, z=z, lod=FINE, bevel=0); b.sweep(path, Profile(0, -h).to(d, -h).to(d, 0).to(0, 0), mat, z=z, lod=(1,), bevel=0, tol=(0, 0, 0), min_out=(0, 0, 0))


def patches(f, seed, z0, z1, n=9, skip=(), course=.305, mat=COP, phase=0.0, drawn=.9):
    """Sheets of copper that stayed bright: each covers one course. skip: (u0, u1, z0, z1) taken by glass; phase: height of a joint above a multiple of the course; drawn: height of a course in the material."""
    rng = np.random.default_rng(seed)
    with f.on() as p:
        for _ in range(n * 6):
            w = float(rng.uniform(.45, 1.1)); u = float(rng.uniform(.05, max(f.L - w - .05, .06))); k = int(rng.integers(int(np.ceil((z0 - phase) / course)), int((z1 - phase) / course))); za = k * course + phase
            if u + w > f.L - .03 or any(u + w > q[0] - .05 and u < q[1] + .05 and za + course > q[2] - .05 and za < q[3] + .05 for q in skip): continue
            v0, v1 = (k * course + .012) * drawn / course, ((k + 1) * course - .012) * drawn / course; p.quad((u, -.006, za + .012), (u + w, -.006, za + .012), (u + w, -.006, za + course - .012), (u, -.006, za + course - .012), mat, uv=np.array([(u, v0), (u + w, v0), (u + w, v1), (u, v1)]), tint=int(rng.integers(150, 215)), lod=FINE); n -= 1
            if n <= 0: break


def hood(b, x0, x1, y0, y1, z0, z1, zr, mat="roof_metal_red", top="paint_brickred"):
    """Hatch house of a staircase on the roof: upright front, cheeks running into the slope, slightly pitched top of plain red sheet, half as bright again as the tiles (aerial photographs of 2024 and 2025).
    zr: height of the big roof over y."""
    b.quad((x0, y0, zr(y0) - .1), (x1, y0, zr(y0) - .1), (x1, y0, z0), (x0, y0, z0), mat) if y0 < y1 else b.quad((x1, y0, zr(y0) - .1), (x0, y0, zr(y0) - .1), (x0, y0, z0), (x1, y0, z0), mat)
    for x, sx in ((x0, -1), (x1, 1)): face(b, [(x, y0, zr(y0) - .1), (x, y0, z0), (x, y1, z1)], (sx, 0, 0), mat)
    e = .10; yy = y0 - e if y0 < y1 else y0 + e; face(b, [(x0 - e, yy, z0), (x1 + e, yy, z0), (x1 + e, y1, z1), (x0 - e, y1, z1)], (0, 0, 1), top, tint=150); b.sweep([(x1 + e, y1, z1), (x1 + e, yy, z0), (x0 - e, yy, z0), (x0 - e, y1, z1)][::-1 if y0 < y1 else 1], Profile(-.02, -.14).to(0, -.14).to(0, .02).to(-.02, .02), DK, lod=MID, bevel=0)


def eagle_bays(b, n):
    """Bays that stand forward of the blocks: north-west corner of the south block, south-west, north-west and north-east corner of the north block."""
    q = run(b, [(-8.83, -.80), (-8.83, -.396), (-22.95, .294), (-22.95, -7.0), (-21.65, -7.0)], 22.86, 12.21, ST, closed=False, name="corner bay", below=0); f = q[1]; ax = lambda x: (-8.83 - x) * 1.0012
    cols(f, ax, (-11.6, -16.0), T3, EZ); G = dict(zs=(1.35, 1.92, 3.23, 4.80), sp=(2,), cap=(.055, .045)); f.put(glazing(2.86, 5.32, (1.5,), **G), f.L - 1.43, 13.70); q[2].put(glazing(4.01, 5.32, (1.464, 2.764), **G), 2.005, 13.70)
    with b.at(-22.95, .294, 0, rot=-2.8) as p: p.box(-.005, .10, -.10, .005, 13.70, 19.02, WH, skip="TD", bevel=0)
    joints(f, [(ax(x), (12.21, 22.86)) for x in (-9.6, -13.8, -18.7)], ((20.51, (0, f.L)), (17.18, (0, f.L - 2.95)), (13.92, (0, f.L - 2.95)))); joints(q[2], [4.114], (20.51, (17.18, (4.1, 7.29)), (13.92, (4.1, 7.29))))
    b.poly([(x, y, 12.21) for x, y in [(-8.83, -.80), (-8.83, -.396), (-22.95, .294), (-22.95, -7.0), (-21.65, -7.0), (-21.65, -.80)]][::-1], ST, tint=110)
    slab(b, [(-23.37, -7.42), (-21.65, -7.42), (-21.65, -.80), (-8.83, -.80), (-8.83, .024), (-23.37, .735)], 22.86, 23.33)
    # south-west corner of the north block, down to the ground
    q = run(b, [(-26.94, 61.3), (-27.45, 61.3), (-27.45, 53.73), (-13.95, 54.44), (-13.95, 54.69)], 19.55, None, ST, closed=False, name="south-west bay"); f = q[2]; ax = lambda x: (x + 27.45) * 1.0014; g = q[1]
    cols(f, ax, (-21.0, -16.87), T3, (17.25, 13.92, 10.20)); L, U = dict(zs=(1.25, 1.77, 3.37, 4.85), sp=(2,)), dict(zs=(1.40,))
    f.put(glazing(2.58, 5.25, (1.38,), **L), ax(-26.06), 10.35); f.put(glazing(2.58, 1.90, (1.38,), **U), ax(-26.06), 17.05); g.put(glazing(2.66, 5.25, (1.32,), **L), g.L - 1.43, 10.35); g.put(glazing(2.66, 1.90, (1.32,), **U), g.L - 1.43, 17.05)
    with b.at(-27.45, 53.73, 0, rot=3.0) as p: p.box(-.006, .09, -.006, .09, 10.35, 15.60, WH, skip="TD", bevel=0); p.box(-.006, .09, -.006, .09, 17.05, 18.95, WH, skip="TD", bevel=0)
    joints(f, [(ax(x), (10.0, 19.5)) for x in (-24.86, -19.0, -15.94)], ((17.1, (2.70, f.L)), (13.78, (2.70, f.L)), (11.8, (2.70, f.L)))); joints(g, [(g.L - 3.0, (10.3, 19.5))], ((17.1, (0, 4.5)), (13.78, (0, 4.5))))
    R = [(-27.62, 53.30), (-13.55, 54.04), (-13.55, 54.69), (-26.94, 54.69), (-26.94, 61.7), (-27.62, 61.7)]; slab(b, R, 19.55, 19.76); face(b, [(-27.62, 53.30, 19.76), (-13.55, 54.04, 19.76), (-13.55, 54.69, 20.08), (-26.94, 54.69, 20.08)], (0, 0, 1), MEM); face(b, [(-27.62, 61.7, 19.76), (-27.62, 53.30, 19.76), (-26.94, 54.69, 20.08), (-26.94, 61.7, 20.08)], (0, 0, 1), MEM)
    foot(q[2], 10.03); foot(q[3], 10.03); foot(n[0], 10.03, u0=12.99)
    # granite storey on the north side, its windows in cast stone, the smooth course over it
    COURSE = Profile().to(.045, 0).to(.045, .44).to(0, .46)
    for f in (n[3], n[4], n[5], q[0], q[1]): f.zone(-9, 9.86, GR)
    n.band(9.84, COURSE, "granite", sides=[3, 4, 5], tint=140); q.band(9.84, COURSE, "granite", sides=[0, 1], tint=140); f = n[4]; ax = lambda x: 17.2 - x
    cols(f, ax, (5.8, 2.0, -13.0, -16.86, -20.88), LOW, 6.5)
    cols(n[3], lambda y: y - 56.44, (59.3, 62.9), LOW, 6.5)
    # staircase in the north-west corner: smooth grey field, windows round the corner
    for f, u0, u1, uc in ((n[4], 42.04, 44.14, 43.39), (n[5], 0.0, 2.1, .75)):
        f.zone(9.86, 18.48, ST)
        with f.on() as p:
            Z = (10.30, 11.75, 13.60, 15.10, 16.93, 18.48)
            for z0, z1 in ((10.30, 11.75), (13.60, 15.10), (16.93, 18.48)): p.quad((u0, -.012, z0), (u1, -.012, z0), (u1, -.012, z1), (u0, -.012, z1), "metal_taupe_light", tint=150, lod=MID)
            for z0, z1 in ((11.75, 13.60), (15.10, 16.93)): a, c = (u0, uc - .75) if u0 > 1 else (uc + .75, u1); p.quad((a, -.012, z0), (c, -.012, z0), (c, -.012, z1), (a, -.012, z1), "metal_taupe_light", tint=150, lod=MID)
        for z, h in ((15.10, 1.83), (11.75, 1.85), (8.40, 1.40)): f.put(glazing(1.5, h, (), (.40,), mat=BZ), uc, z)
    # west gable of the north block, seen from the round lawn: read from the leaning aerial photograph
    f = n[5]; ay = lambda y: 70.51 - y; cols(f, ay, (66.6, 62.6, 58.6), S1T, 20.51); cols(f, ay, (66.6, 63.4), S1, (17.25, 13.92, 10.35)); joints(f, [(ay(y), (10.3, 20.05)) for y in (68.35, 65.0)], ((17.1, (2.2, 9.2)), (13.78, (2.2, 9.2))))
    # north-east corner: bay of grey metal under the eave
    MT = "metal_taupe"; q = run(b, [(17.0, 70.51), (17.0, 70.95), (8.2, 70.95), (8.2, 70.51)], 19.90, None, MT, closed=False, name="north-east bay"); f = q[1]; ax = lambda x: 17.0 - x; f.zone(-5, 4.0, GR)
    f.put(glazing(3.93, 5.2, (1.27, 1.93), (.62, 1.90, 3.30, 4.50), (2,), mat=BZ), ax(14.45), 13.60); f.put(glazing(3.93, 6.0, (1.27, 1.93), (1.15, 2.20, 3.30, 4.80), (2,), mat=BZ), ax(14.45), 5.70); f.put(glazing(1.1, 5.2, (), (.62, 1.90, 3.30, 4.50), (2,), mat=BZ), ax(9.85), 13.60); f.put(glazing(1.1, 6.0, (), (1.15, 2.20, 3.30, 4.80), (2,), mat=BZ), ax(9.85), 5.70)
    b.poly([(17.0, 70.51, 19.90), (17.0, 70.95, 19.90), (8.2, 70.95, 19.90), (8.2, 70.51, 19.90)], CS, tint=140); f.zone(12.2, 13.2, MT, 120)
    f = n[3]; f.put(glazing(2.5, 8.7, (.85, 1.65), (1.2, 2.5, 3.0, 4.4, 5.7, 6.2, 7.5), (3,), mat=BZ), 66.45 - 56.44, 9.0)
    b.note("Eagle, north block: north side and east gable from the aerial photographs of 2024 (.3 to .5 m); grey metal bay at the north-east corner after the same corner of Raoul Hall (photo 096); west gable guessed from the leaning aerial photograph of 2025")


def eagle_links(b):
    """Copper links between the blocks, set back from the courts, and the two hatch houses on the roofs."""
    COPU = dict(mat="copper_slate", closed=False, uv0=(0, .141), shadow=False); SHT = dict(course=.311, phase=.17, mat="copper_slate", drawn=.311)      # the same slate-brown copper as on Holmes (photograph 091)
    q = run(b, [(12.72, -2.16), (12.72, 7.87)], 25.97, 16.65, name="copper link, east", below=0, **COPU)[0]; q.put(glazing(5.89, 8.37, (1.33, 2.11, 3.83, 4.63), (1.44, 1.94, 3.33, 4.57, 5.08, 6.62, 7.94), (2, 5), mat=BZ), 2.16 + 3.225, 16.98); patches(q, 3, 16.8, 25.6, 14, ((2.4, 8.4, 16.9, 25.4),), **SHT)
    q = run(b, [(4.6, 7.87), (4.6, -.80)], 25.97, 16.65, name="copper link, west", below=0, **COPU)[0]; q.put(glazing(4.49, 8.35, (1.05, 1.55, 2.96, 3.44), (1.42, 1.92, 3.31, 4.55, 5.06, 6.60, 7.92), (2, 5), mat=BZ), 7.87 - 3.355, 17.0); patches(q, 4, 16.8, 25.6, 12, ((2.2, 6.8, 16.9, 25.4),), **SHT)
    b.roof(ring(4.6, -3.9, 12.7, 7.87), 25.99, 24.55, gables=[0, 2], mat=TILE, tiles=False, name="link roof", shadow=False, tint=RED, valley=VALLEY); gutter_box(b, [(12.72, -2.16), (12.72, 7.87)], 26.02); gutter_box(b, [(4.6, 7.87), (4.6, -.80)], 26.02)
    zr = lambda y: 25.95 + .4575 * (.55 - y); hood(b, 5.8, 11.45, -1.9, -6.46, 28.80, 29.157, zr)
    w = run(b, [(.42, 54.69), (.42, 50.65)], 22.28, None, name="north link, west", **COPU)[0]; G = dict(xs=(1.4,), mat=BZ); w.put(glazing(2.5, 5.45, zs=(1.3, 1.8, 3.55, 4.95), sp=(2,), **G), 2.44, 10.15); w.put(glazing(2.5, 4.8, zs=(1.35, 1.85, 3.4, 4.3), sp=(2,), **G), 2.44, 17.0); patches(w, 5, 10.2, 21.9, 8, ((1.1, 3.8, 10.1, 15.7), (1.1, 3.8, 16.9, 21.9)), **SHT)
    w = run(b, [(12.1, 50.65), (12.1, 56.44)], 22.28, None, name="north link, east", **COPU)[0]; w.put(glazing(2.5, 5.45, zs=(1.3, 1.8, 3.55, 4.95), sp=(2,), **G), 2.9, 10.15); w.put(glazing(2.5, 4.8, zs=(1.35, 1.85, 3.4, 4.3), sp=(2,), **G), 2.9, 17.0)
    b.roof(ring(.5, 50.65, 12.1, 59.4), 22.30, 24.55, gables=[0, 2], mat=TILE, tiles=False, name="north link roof", shadow=False, tint=RED, valley=VALLEY); gutter_box(b, [(.42, 54.69), (.42, 50.65)], 22.32); gutter_box(b, [(12.1, 50.65), (12.1, 56.44)], 22.32)
    zr = lambda y: 22.60 + .4575 * (y - 54.06); hood(b, 4.85, 8.2, 55.3, 61.25, 25.45, zr(61.25), zr)                                              # its top meets the tiles just below the ridge (lidar 25.45 rising to 25.92)
    face(b, [(8.21, 55.14, 22.54), (8.21, 63.475, 26.36), (8.21, 63.475, 26.40), (8.21, 62.935, 26.65), (8.21, 55.14, 23.085)], (1, 0, 0), "roof_metal_red", lod=ALL)      # upright step between the two roofs of the north block, half a metre (lidar)


# ---- the granite front on the court and the portal between south and east block
def can(p, h=.72, r=.125, mat=BZ):
    """Wall lantern: white glass cylinder between two bronze caps; origin at its middle on the wall."""
    p.box(-.05, .05, -.14, 0, -.06, .06, mat, skip="B", lod=FINE, bevel=0)
    with p.at(0, -.24, 0) as q:
        q.revolve(Profile(r * .9, -h / 2 + .05).to(r * .9, h / 2 - .06), "lamp_glow", n=(14, 0, 0), caps=False, lod=FINE)
        for z0, z1 in ((-h / 2, -h / 2 + .05), (h / 2 - .06, h / 2)): q.revolve(Profile(0, z0).to(r * 1.12, z0).to(r * 1.12, z1).to(0, z1), mat, n=(14, 0, 0), caps=False, lod=FINE)
        q.mark("light", 0, -.05, 0, light="wall")


def arch_line(uc, half, z0, zs, zc, n=14):
    """Opening with a flat arched head, from the right foot over the crown to the left foot."""
    r = zc - zs; R = (half * half + r * r) / (2 * r); t0 = np.arcsin(half / R); t = np.linspace(t0, -t0, n + 1); return np.r_[[(uc + half, z0)], np.c_[uc + np.sin(t) * R, zc - R + np.cos(t) * R], [(uc - half, z0)]]


def splay(p, O, I, d, mat, tint=None, bead=LT):
    """Jamb that narrows from the opening in the wall face to a smaller one behind it, with a thin raised bead round its outer edge."""
    G = lambda k: np.array([[(x, 0.0, z), (u, d, w)] for (x, z), (u, w) in zip(O[k], I[k])]); n = len(O); every = np.arange(n); few = np.r_[0, 1:n - 1:3, n - 2, n - 1]; few = np.unique(few)
    p.grid(G(every), mat, sharp_u=[1, n - 2], tint=tint, lod=FINE); p.grid(G(few), mat, sharp_u=[1, len(few) - 2], tint=tint, lod=COARSE)
    p.surround([tuple(q) for q in O], Profile(.07, 0).to(.07, .03).to(.055, .045).to(0, .045).to(0, 0), bead, lod=FINE, bevel=0, tint=tint)


COPING = Profile().to(.05, 0).to(.05, .17).to(-.38, .19)
LINT, LINT2 = dict(h=.26, ext=.275, out=.03, mat=LT), dict(h=.35, ext=.275, out=.03, mat=LT)
def tier(m, lo):
    """Tall window of the granite front, lower (lo) or upper part; m: share of the left column."""
    w = 1.85; h, nar, wid = (3.48, [.2816, .641], [.1667, .641, .819]) if lo else (1.76, 1, [.608]); L = {0: Fixed(1, nar, .045, muntin=.05), 1: Fixed(1, wid, .045, muntin=.05)}
    if m > .5: L = {0: L[1], 1: L[0]}
    return Window(w, h, div_x=[(m - .5) * w], lights={(k, 0): v for k, v in L.items()}, frame=.05, mullion=.07, depth=.16, mat=WH, use="lobby", lintel=LINT if lo else LINT2, sill=dict(h=.12, out=.04, ext=.06, mat=CS) if lo else None)


def eagle_front(b):
    P = [(.42, 27.9), (-4.2, 28.0), (-3.97, 22.6), (-3.15, 18.97), (-2.29, 15.45), (-1.6, 12.0), (-.80, 8.6), (-.45, 7.35), (4.0, 6.95), (4.0, -.80)]
    w = run(b, P[:3], 16.83, None, GR, closed=False, name="granite front, porch", shadow=False); w.band(16.83, COPING, LT, tint=128); g = run(b, P[2:], 16.83, None, GR, closed=False, name="granite front", thick=.33, inner=GR, shadow=False); g.band(16.83, COPING, LT, tint=128)
    for k, y, m in ((0, 20.75, .31), (1, 17.2, .69), (2, 13.7, .31), (3, 10.3, .69)):
        f = g[k]; a, d = np.array(P[k + 2]), f.dir; u = (y - a[1]) / d[1]; f.put(tier(m, 1), u, 10.12); f.put(tier(m, 0), u, 13.86)
    f = g[5]; u = f.u_of(.645, 7.25); f.put(tier(.69, 1), u, 10.12); f.put(tier(.69, 0), u, 13.86)
    # open porch in the northernmost bay, level with the court, two storeys high: a wide opening to the west, a window without glass over a stone seat to the north
    F = 9.46; f = w[1]; u = f.u_of(-4.08, 24.685); f.put(Void(2.53, 13.60 - F + .3, depth=.40, reveal=GR, lintel=LINT), u, F - .3); f.put(Void(2.53, 1.76, passage=False, depth=.40, reveal=GR, lintel=LINT2), u, 13.86)
    f = w[0]; u = f.u_of(-2.10, 27.95); f.put(Void(1.90, 3.80, depth=.45, reveal=GR, lintel=LINT), u, 9.80); f.put(Void(1.90, 1.72, passage=False, depth=.45, reveal=GR, lintel=LINT2), u, 13.90)
    with f.on(u, 9.80) as p: p.box(-.95, .95, -.05, .47, 0, .10, LT, skip="D"); p.quad((-1.02, -.012, -.44), (1.02, -.012, -.44), (1.02, -.012, 0), (-1.02, -.012, 0), CS, tint=160, lod=MID)
    q = run(b, [(-3.58, 22.8), (-3.78, 27.5), (.42, 27.5)], 16.2, 9.0, GR, closed=False, collide=False, shadow=False, below=0, name="porch, inside", lod=MID); v = q[0].u_of(-3.68, 24.685); q[0].put(Void(2.53, 13.60 - F + .3, depth=.012, reveal=GR), v, F - .3); q[0].put(Void(2.53, 1.76, passage=False, depth=.012, reveal=GR), v, 13.86)
    v = q[1].u_of(-2.10, 27.5); q[1].put(Void(1.90, 3.80, depth=.012, reveal=GR), v, 9.80); q[1].put(Void(1.90, 1.72, passage=False, depth=.012, reveal=GR), v, 13.90); q = run(b, [(.42, 22.8), (-3.58, 22.8)], 16.2, 9.0, ST, closed=False, shadow=False, below=0, name="porch, south wall")[0]
    q.put(Door(1.9, 2.75, leaves=2, leaf=Leaf("g", (1,), stile=.10, kick=.20, handle="long", hmat="aluminium"), transom=.5, mat=WH, frame=.06, depth=.10, use="lobby"), q.L / 2, F + .01)
    r = [(-4.09, 22.8), (.42, 22.8), (.42, 27.5), (-4.29, 27.5)]; b.poly([(x, y, F) for x, y in r], CON); b.collide_quad(*[(x, y, F) for x, y in r]); b.paving.append(np.round(b.campus(np.array(r)), 2).tolist()); b.poly([(-3.58, 22.8, 16.2), (.42, 22.8, 16.2), (.42, 27.5, 16.2), (-3.78, 27.5, 16.2)][::-1], DK)
    for y in (23.95, 25.15, 26.35): b.box(-3.70, .42, y - .07, y + .07, 15.98, 16.2, DK, skip="TLR", lod=MID, bevel=0)
    with b.at(-1.6, 25.2, 15.97) as p: p.mark("light", 0, 0, -.1, light="spot")
    # its roof with that of the portal
    R = [(4.0, -.80), (11.8, -.80), (11.8, -2.16), (15.10, -2.16), (17.2, 16.3), (15.49, 16.3), (15.49, 7.87), (.42, 7.87), (.42, 27.9), (-4.2, 28.0), (-3.97, 22.6), (-3.15, 18.97), (-2.29, 15.45), (-1.6, 12.0), (-.80, 8.6), (-.45, 7.35), (4.0, 6.95)]
    b.poly([(x, y, 16.65) for x, y in R], "roof_epdm", tint=140)                     # a dark roof: 0.18 of the white wall beside it in the same shade (2025), dark in both slanting views of 2024
    for p0, p1, n_ in (((.42, 27.525), (-3.82, 27.62), (0, -1, 0)), ((-3.82, 27.62), (-3.595, 22.6), (1, 0, 0))):                                             # inner side of the parapet over the porch, up to the inner edge of its coping
        for za, zb, m in ((16.65, 16.84, GR), (16.84, 17.017, LT)): face(b, [(*p0, za), (*p1, za), (*p1, zb), (*p0, zb)], n_, m, lod=MID)


def eagle_portal(b):
    F = 9.42
    e = run(b, [(15.10, -2.16), (17.2, 16.3), (15.49, 16.3)], 16.83, None, GR, closed=False, name="portal, east front", thick=.33, inner=GR, shadow=False); e.band(16.83, COPING, LT, tint=128); f = e[0]; uy = lambda y: (y + 2.16) * 1.00645
    O = arch_line(uy(2.52), 2.596, F - .3, 14.95, 15.82); I = arch_line(uy(2.57), 2.164, F - .3, 14.70, 15.31); f.put(Void(5.192, 15.82 - F + .3, shape="segment", rise=.87, depth=.012, reveal=LT, segs=(14, 14, 5)), uy(2.52), F - .3)
    with f.on() as p: splay(p, O, I, .5, LT, tint=140)
    # windows and the door north of the arch
    W = lambda m, l, r: Window(1.76, 2.18, div_x=[(m - .5) * 1.76], lights={(0, 0): Fixed(1, [l], .045, muntin=.05), (1, 0): Fixed(1, [r], .045, muntin=.05)}, frame=.05, mullion=.07, depth=.15, mat=WH, use="lobby", lintel=dict(h=.40, ext=.17, out=.08, mat=CS), sill=dict(h=.15, out=.05, ext=.08, mat=CS))
    f.put(W(.314, .271, .715), uy(10.325), 13.50); f.put(W(.636, .738, .271), uy(13.415), 13.50)
    f.put(Window(1.76, 1.94, div_x=[(.636 - .5) * 1.76], lights={(0, 0): Fixed(1, [.70], .045, muntin=.05), (1, 0): Fixed(1, [.34], .045, muntin=.05)}, frame=.05, mullion=.07, depth=.15, mat=WH, use="lobby", lintel=dict(h=.40, ext=.17, out=.08, mat=CS), sill=dict(h=.15, out=.05, ext=.08, mat=CS)), uy(13.415), 9.98)
    f.put(Curtain(1.76, 2.39, [.554], [.764], cap=(.07, .05), mat=WH, glass="glass_window", doors={0: Leaf("gg", (.44,), stile=.09, kick=.20, handle="long", hmat="aluminium")}, depth=.15, use="lobby", lintel=dict(h=.40, ext=.17, out=.08, mat=CS)), uy(10.325), 9.53)
    with f.on() as p: p.box(uy(10.46), uy(11.16), .04, .16, 9.53, 9.83, CS, skip="BD", bevel=0)
    with f.on(uy(9.95), 12.45) as p: p.wall_light("flood", mat=BZ)
    for y in (-1.06, 6.0):
        with f.on(uy(y), 12.91) as p: can(p)
    e.inner = None                                                                       # the inner leaves are drawn here: at the sharp corner in the north east the kit lets each of them stick out of the other wall by 4 cm
    for g, u0, u1 in ((e[0], 0, e[0].L - .37), (e[1], .37, e[1].L)):
        with g.on() as p:
            for l in ALL:
                for Q, T, m, t in g.surface(l): p.emit(np.c_[Q[:, 0].clip(u0, u1), np.full(len(Q), .33), Q[:, 1]], T[:, ::-1], np.broadcast_to([0, 1., 0], (len(Q), 3)), Q * [-1, 1], GR, t, lod=(l,))
    # west face: the side of the granite front that carries the inner arch
    P = [(.42, 27.9), (-4.2, 28.0), (-3.97, 22.6), (-3.15, 18.97), (-2.29, 15.45), (-1.6, 12.0), (-.80, 8.6), (-.45, 7.35), (4.0, 6.95), (4.0, -.80)]
    f = [w for w in b._walls if w.name == "granite front"][0][6]; uw = lambda y: 6.95 - y
    O = arch_line(uw(3.33), 3.02, F - .3, 14.94, 15.65); I = arch_line(uw(3.42), 2.60, F - .3, 14.58, 15.17); f.put(Void(6.04, 15.65 - F + .3, shape="segment", rise=.71, depth=.012, reveal=LT, segs=(14, 14, 5)), uw(3.33), F - .3)
    with f.on() as p: splay(p, O, I, .5, LT, tint=140)
    # the passage: granite walls, plaster vault between the two arches, a bridge of copper and glass across it
    NW, NE, SE, SW = (4.5, 6.02), (15.385, 4.78), (14.90, .476), (4.5, .82); n = run(b, [NW, NE], 14.70, 9.1, GR, closed=False, name="passage, north wall", shadow=False, below=0)[0]; s = run(b, [SE, SW], 14.70, 9.1, GR, closed=False, name="passage, south wall", shadow=False, below=0)[0]
    t = np.linspace(-1, 1, 13); arc = lambda q, sag: sag * (1 - q * q)                    # flat arch, close enough to a parabola
    def ring_at(x): k = (x - 4.5) / (15.14 - 4.5); y0, y1 = np.interp(x, [4.5, 14.9], [.82, .476]), np.interp(x, [4.5, 15.385], [6.02, 4.78]); zs, sg = 14.58 + .12 * k, .59 + .02 * k; return y0, y1, zs, sg
    A = [(4.5, .82 + (q + 1) / 2 * 5.2, 14.58 + arc(q, .59)) for q in t]; C = [(14.90 + (q + 1) / 2 * .485, .476 + (q + 1) / 2 * 4.304, 14.70 + arc(q, .61)) for q in t]
    b.grid(np.array([[a, c] for a, c in zip(A, C)]), "plaster_ceiling", lod=MID, tint=190); b.grid(np.array([[a, c] for a, c in zip(A[::4], C[::4])]), "plaster_ceiling", lod=FAR)
    def yz(x, m=13): y0, y1, zs, sg = ring_at(x); q = np.linspace(-1, 1, m); return y0 + (q + 1) / 2 * (y1 - y0), zs + arc(q, sg)
    for x, sx, ms in ((8.57, -1, (4.21, 3.70, 2.46, 1.94)), (12.2, 1, (1.51, 2.76, 3.97))):
        Y, Z = yz(x); y0, y1 = Y[0], Y[-1]; face(b, [(x, y0, 12.45), (x, y1, 12.45), (x, y1, 13.5), (x, y0, 13.5)], (sx, 0, 0), COP, tint=196); face(b, [(x, y0, 13.5), (x, y1, 13.5)] + [(x, y, z) for y, z in zip(Y[::-1], Z[::-1])], (sx, 0, 0), "glass_curtain")
        X = sorted((x - .02 * sx, x + .07 * sx)); bars = [(y0, y1, 12.45, 12.55), (y0, y1, 13.42, 13.55)]
        for a, c, z0, z1 in bars: b.box(X[0], X[1], a, c, z0, z1, BZ, lod=MID, bevel=0)
        for y in (y0 + .04,) + ms + (y1 - .04,): b.box(X[0], X[1], y - .035, y + .035, 12.5, float(np.interp(y, Y, Z)), BZ, skip="TD", lod=MID, bevel=0)
        b.box(X[0], X[1], y0, y1, 14.42, 14.50, BZ, lod=FINE, bevel=0)
    (a0, a1), (c0, c1) = [(ring_at(x)[0], ring_at(x)[1]) for x in (8.57, 12.2)]; b.quad((8.57, a1, 12.44), (12.2, c1, 12.44), (12.2, c0, 12.44), (8.57, a0, 12.44), "metal_panel_dark")
    for x in (9.5, 11.2): b.mark("light", x, 3.1, 12.35, light="spot")
    for x0 in (5.0, 13.2):                                                               # light strips along the foot of the vault
        for side, w in (("n", n), ("s", s)):
            u = (x0 + .8 - 4.5) / .9936 if side == "n" else (14.90 - x0 - .8) / .99945
            with w.on(u, 14.52) as p: p.box(-.8, .8, -.09, 0, 0, .07, "aluminium", skip="B", lod=FINE, bevel=0); p.quad((-.78, -.095, .01), (.78, -.095, .01), (.78, -.095, .06), (-.78, -.095, .06), "lamp_glow", lod=FINE); p.mark("light", 0, -.2, .1, light="spot")
    # main entrance in a deep recess of the north wall
    un = lambda x: (x - 4.5) / .9936; uc = un(8.875); n.put(Void(4.88, 12.30 - F + .3, depth=1.2, reveal=GR), uc, F - .3); R = [[tuple(n.point(uc + s_ * 2.44, o)) for s_, o in ((-1, .1), (1, .1), (1, -1.25), (-1, -1.25))]]; a, c = n.point(uc - 2.44, -1.2), n.point(uc + 2.44, -1.2)
    q = run(b, [a, c], 12.32, 9.2, ST, closed=False, name="lobby front", shadow=False, below=0)[0]; q.put(Curtain(4.84, 2.86, [.13, .305, .5, .695, .87], [.80], cap=(.07, .06), mat=WH, glass="glass_window", doors={k: Leaf("g", (1,), stile=.10, kick=.22, handle="long", hmat="aluminium", hand="left" if k == 3 else "right") for k in (2, 3)}, depth=.06, use="lobby"), 2.44, F + .01)
    b.entrance = tuple(n.point(uc, .6))
    us = lambda x: (14.90 - x) / .99945; uc = us(10.08); s.put(Void(2.84, 12.30 - F + .3, depth=.65, reveal=GR), uc, F - .3); R += [[tuple(s.point(uc + s_ * 1.42, o)) for s_, o in ((-1, .1), (1, .1), (1, -.70), (-1, -.70))]]; a, c = s.point(uc - 1.42, -.65), s.point(uc + 1.42, -.65)
    q = run(b, [a, c], 12.32, 9.2, ST, closed=False, name="south lobby front", shadow=False, below=0)[0]; q.put(Curtain(2.80, 2.86, [.17, .5, .83], [.80], cap=(.07, .06), mat=WH, glass="glass_window", doors={k: Leaf("g", (1,), stile=.10, kick=.22, handle="long", hmat="aluminium", hand="left" if k == 2 else "right") for k in (1, 2)}, depth=.06, use="lobby"), 1.42, F + .01)
    for w, U in ((n, (un(5.7), un(12.05))), (s, (us(12.15), us(8.0)))):
        for u in U:
            if w is s and abs(u - us(8.0)) < .1: u = us(8.12)
            with w.on(u, 11.85) as p: can(p)
    for x0, x1 in ((12.8, 14.5), (6.2, 7.7)):                                             # display cases
        with s.on(us((x0 + x1) / 2), 10.0) as p: h = (x1 - x0) / 2; p.box(-h, h, -.09, 0, 0, 1.5, BZ, skip="B", lod=MID, bevel=0); p.quad((-h + .07, -.096, .07), (h - .07, -.096, .07), (h - .07, -.096, 1.43), (-h + .07, -.096, 1.43), "glass_window", lod=MID)
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    G = [(3.6, .30), (15.42, -.02), (15.98, 5.05), (3.6, 6.36)]; U = np.array(unary_union([Polygon(q).buffer(0) for q in [G] + R]).exterior.coords)[:-1]; b.poly(np.c_[U if Polygon(U).exterior.is_ccw else U[::-1], np.full(len(U), F)], BRICK); b.paving.append(np.round(b.campus(U), 2).tolist())
    for q in [G] + R: b.collide_quad(*[(x, y, F) for x, y in (q if Polygon(q).exterior.is_ccw else q[::-1])])
    b.foot_ok(4, "windows of the lounge reach down to .5 m above the walk, photo 091", x=16.6, y=12.65)
    b.note("Eagle, passage: position of lobby doors, south doors, lanterns and display cases along the walls read at a grazing angle from photographs 091 and 100 (up to 1.2 m); depth of the two recesses guessed")
    b.note("Eagle, court porch: door into the lounge guessed; photographs 094 and 100 show the open bay with its dark ceiling")

HALLS = (eagle,)
def build(): return [f() for f in HALLS]


if __name__ == "__main__":
    pick = [a for a in sys.argv[1:] if a[:2] != "--"]
    for f in HALLS:
        if not pick or f.__name__ in pick: f().save(budget=(60000, 9000, 1500), check="--check" in sys.argv)
