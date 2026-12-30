"""Dobbs Hall (Emory building 3050, OSM relation/1629347): two marble wings of 1916 on a court that opens to the east, between them the low lounge with an arcade of
three arches, behind them the wing of 1962.

Frame: x to the north-north-west along the arcade, y into it, z = world height. The buildings of 1916 are symmetrical about x = AX.
Roofs from the 2018 lidar (4 cm); court and gables from four photographs solved together (dorms/015, 110 and the pictures 259c59zwmn and 105s7h4530 of Emory's
digital library, about 1940: 1 to 5 cm), the porch from 016, the south side and the roof hoods from the drone picture of the Student Center (0.1 to 0.3 m), the
basement storey from pictures of 1962 (979h) and about 1935 (723h), the west side from the leaning aerial photograph of 2025 (0.3 m). Roof furniture, downpipes and the
two places where the wings meet: the drone picture of 2019 with its camera solved on this house (138, 0.06 m to the pixel) and the air photograph dorms/106 of 2012 (0.2 m);
windows over the light court: the oblique photographs of June 2024 (0.2 m) and 979h."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from centre_complex import face, ring
from centre_firstyear import boots

M = "marble_mixed" if "marble_mixed" in MAT else "marble_calico"
HOOD, SEAM, BRIGHT, LEAD = "paint_charcoal", "metal_taupe_light", "paint_white", "roof_metal_dark"      # attic vents: grey sheet metal, its seam, the apron; flashing of the chimneys (colours: 138)
PK, BL, WH, TILE, DK, SOF, BASE, GRAN, CON, WP = "marble_pink", "marble_blush", "marble_white", "roof_tile", "paint_umber", "roof_metal_red", "stucco_ivory", "granite_ashlar", "walk_concrete", "paint_white"
RO = "marble_pale_rose" if "marble_pale_rose" in MAT else "marble_blush"
AX = -2.19; HW = 5.594; CX = 15.634                                      # axis; half width of an old wing, distance of its middle from the axis
Y0, Y1 = -12.40, 13.72                                                   # gable walls of the old wings
HEADS = (6.994, 4.064, 1.174); H = 1.695; F0 = -1.22                     # window heads from the top storey down, their height; paving of court and porch
SIDE = (-9.36, -7.71, -3.86); PAIRS = tuple(-8.535 + 6.1 * k + s * .82 for k in range(4) for s in (-1, 1))

_SLABS = []


def stone(rng, w, h, peach=None):
    """Where on the pink marble wall a piece of w x h metres can be cut without a joint in it: (u, v) of its corner. The wall is number 3 of textures/layout.py
    (cells of 10 cm, slabs of 1 to 2 by 1.6 m). peach: True only the pale slabs, False only the pink ones."""
    if not _SLABS:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures")); import layout
        W = layout.all_walls()[3]; W.pack(); _SLABS.extend(W.rows)
    k = [r for r in _SLABS if (r[2] + 1) * .1 >= w + .02 and (r[3] + 1) * .1 >= h + .02 and (peach is None or ((r[4] >> 3) < 2) == peach) and 60 < r[5] < 200]; r = k[int(rng.integers(len(k)))]
    return r[0] * .1 + .01 + float(rng.random()) * ((r[2] + 1) * .1 - w - .02), r[1] * .1 + .01 + float(rng.random()) * ((r[3] + 1) * .1 - h - .02)


def soffit(r, w, drop, pitch=.135, fascia=DK):
    """Underside of the eaves in painted boards that run away from the wall (photographs 015, 016): the ribs of the material, .41 m apart, are squeezed to the width of a board."""
    from shapely.geometry import Polygon
    r.eaves(w, drop=drop, lod=()); b = r.b; gap = r.wall_gap(w)
    for f in r.facets:
        g = Polygon(f["ring"]).intersection(gap); n = np.asarray(r.F.n[f["e"]], float); d = np.array([-n[1], n[0]])
        for q in getattr(g, "geoms", [g]):
            if q.geom_type != "Polygon" or q.area < 1e-4: continue
            c = np.array(q.exterior.coords)[:-1]; c = c if q.exterior.is_ccw else c[::-1]; b.poly(np.c_[c, r._under(f, c, drop)][::-1], SOF, uv=np.c_[c @ d * .41 / pitch, c @ n * 1.1][::-1], tint=140)
    b.sweep(r.rim(), Profile(-.02, -drop).to(0, -drop).to(0, -.045).to(-.02, -.045), fascia, closed=True, min_out=(0, 0, 0), tol=(0, .02, .1), lod=MID); k = dict(closed=True, bevel=0, tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, 0, 0))
    b.sweep(r.rim(), Profile(0, -.045).to(0, 0), TILE, lod=(1,), tint=20, **k); b.sweep(r.rim(), Profile(0, -drop).to(0, 0), fascia, lod=FAR, **k)         # beyond 30 m the tiles have no ends of their own: without these strips one looks from the air under them into the hollow roof


def margin_leaf():
    """Leaf of the porch doors: two fields of glass with narrow margin lights (photographs 015, 016)."""
    L = Leaf("gg", (.5,), stile=.143, kick=.25, handle="lever", plate=False)
    def fine(p, x0, x1, z0, z1, y, c):
        yb = y + .03; a, d = x0 + .143, x1 - .143; X = [a, a + .155, d - .165, d]; zm = z0 + 1.0; p.frame(x0, x1, z0, z1, (.143, .143, .24, .125), y, yb, DK, lod=FINE); p.mbar(a, zm, d, zm, .095, y, yb, DK)
        for q0, q1, k in ((z0 + .24, zm - .0475, z0 + .41), (zm + .0475, z1 - .125, z1 - .295)):
            p.panes(X, [q0, k, q1], yb, c.glass); p.mbar(a, k, d, k, .026, y + .008, yb, DK)
            for x in X[1:-1]: p.mbar(x, q0, x, q1, .026, y + .009, yb, DK)
        s = 1 if L.hand == "left" else -1; hx = x1 - .06 if s < 0 else x0 + .06; p.box(hx - .035, hx + .035, y - .012, y, z0 + .86, z0 + 1.13, "aluminium", skip="B", lod=FINE); p.pipe([(hx, y - .01, z0 + 1.02), (hx, y - .055, z0 + 1.02), (hx + s * .12, y - .055, z0 + 1.02)], .010, "aluminium", n=(6,), lod=FINE)
    def coarse(p, x0, x1, z0, z1, y, c):
        p.quad((x0, y - .02, z0), (x1, y - .02, z0), (x1, y - .02, z1), (x0, y - .02, z1), DK, lod=(1,)); p.quad((x0 + .17, y - .04, z0 + .27), (x1 - .17, y - .04, z0 + .27), (x1 - .17, y - .04, z1 - .16), (x0 + .17, y - .04, z1 - .16), c.glass, lod=(1,))
    L.fine, L.coarse = fine, coarse; return L


# ---- windows and doors
def lining(w, h, e=.045, out=.005, mat=PK):
    """Thin stone edge round a window; in the middle stage three flat strips, far enough from the wall not to flicker."""
    a = w / 2
    def draw(p):
        p.surround([(a, 0), (a, h), (-a, h), (-a, 0)], P.flat(e, out), mat, lod=FINE)
        for x0, x1, z0, z1 in ((-a - e, -a, 0, h), (a, a + e, 0, h), (-a - e, a + e, h, h + e)): p.quad((x0, -.022, z0), (x1, -.022, z0), (x1, -.022, z1), (x0, -.022, z1), mat, lod=(1,))
    return draw


def edged(v, e, out, mat=PK):
    """Thin stone edge round an opening of any shape; in the middle stage far enough from the wall not to flicker."""
    def draw(p):
        o = v.outline(0); p.surround(np.r_[o[1:], o[:1]], P.flat(e, out), mat, closed=False, lod=FINE); o = np.asarray(v.outline(1), float); o = np.r_[o[1:], o[:1]]; d = np.diff(o, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; n = np.r_[d[:1], d[1:] + d[:-1], d[-1:]]; n = np.c_[n[:, 1], -n[:, 0]] / np.linalg.norm(n, axis=1)[:, None]
        for (a, c), (a1, c1) in zip(zip(o[:-1], o[1:]), zip((o + n * e)[:-1], (o + n * e)[1:])): p.quad(*[(q[0], -.022, q[1]) for q in (a, a1, c1, c)], mat, lod=(1,))
    v.extra = draw; return v


SILL = dict(h=.085, out=.03, ext=.05, mat=PK)
WIN = Window(1.18, H, Sash(4, 2, 2), depth=.12, frame=.055, reveal=PK, extra=lining(1.18, H), sill=SILL, use="bedroom")
LOW = Window(1.18, 1.37, Sash(4, 2, 2), depth=.12, frame=.055, sill=dict(h=.08, out=.03, ext=.04, mat=BASE), use="bedroom")
CUT = Window(1.18, .88, Fixed(4, 2), depth=.12, frame=.055, sill=dict(h=.08, out=.03, ext=.04, mat=BASE), use="bedroom", lod2=False)
NARROW = Window(.79, 1.63, Sash(2, 2, 2), depth=.12, frame=.05, reveal=PK, extra=lining(.79, 1.63), sill=SILL, use="stair", lod2=False)
SMALL = Window(1.0, 1.25, Sash(3, 2, 2), depth=.12, frame=.05, reveal=PK, extra=lining(1.0, 1.25), sill=SILL, use="hall")
SLOW = Window(1.0, 1.05, Sash(3, 2, 2), depth=.12, frame=.05, sill=dict(h=.08, out=.03, ext=.04, mat=BASE), use="hall", lod2=False)
LOUNGE = Window(1.90, 2.49, Casement(2, 3, 6), depth=.09, frame=.06, reveal=PK, extra=lining(1.90, 2.49, .065, .006), sill=dict(h=.09, out=.025, ext=.065, mat=PK), use="lobby", lod2=False)
VENT = Window(.87, .87, Louver(pitch=.11, mat=DK), shape="circle", depth=.10, frame=.025, mat=DK, lod2=False, segs=(20, 10, 4))
PORCH = Door(1.05, 2.50, leaves=1, leaf=margin_leaf(), transom=.30, mat=WP, frame=.045, mullion=.05, depth=.10, use="lobby", lod2=False)
LIGHT = Window(.335, 2.50, Fixed(1, [.40, .862], .03, muntin=.05), depth=.10, frame=.03, mat=WP, use="lobby", lod2=False)
YARD = Door(1.86, 2.16, leaves=2, leaf=Leaf("g", (1,), stile=.13, kick=.25, handle="pull"), mat="paint_umber", frame=.06, depth=.12, use="stair", kind="service")

GUT = Profile(0, .02); GUT.to(.03, .0); GUT.to(.075, .0); GUT.to(.115, .03); GUT.to(.13, .07); GUT.to(.13, .092); GUT.to(.112, .092); GUT.to(0, .08); GUT.s = [False, True, True, True, False, False, False, False][:len(GUT.p)]


def sash_pipe(b, x, y, zg, p, z1, z0, mat=DK, r=.046):
    """Downpipe with a swan neck: from the gutter at (x, y, zg) to the wall point p, down it to z0."""
    b.pipe([(x, y, zg), (x, y, zg - .16), (p[0], p[1], z1), (p[0], p[1], z0)], r, mat, n=(8, 4, 0), caps=False)


def hood(p, s, r=.52):
    """Half-round attic vent on a slope of rise s: dark sheet metal, a pale seam where it meets the tiles, louvres under a short lip, a wide bright apron below them (138).
    Origin at the middle of the foot of its front, y runs up the slope, level frame."""
    A = np.radians(np.linspace(0, 180, 11)); X, Z = r * np.cos(A), r * np.sin(A); on = lambda x, y, h=.03: (x, y, s * y + h); k = 1 + .06 / r
    G = np.array([[(x, .0, z), (x, max(z, .02) / s, z)] for x, z in zip(X, Z)]); p.grid(G, HOOD, flip=True, lod=FINE); p.grid(G[::2], HOOD, flip=True, lod=(1,))
    p.poly([(x, .10, z) for x, z in zip(X, Z)], "paint_black", lod=FINE); p.poly([(x, 0, z) for x, z in zip(X[::2], Z[::2])], "paint_black", lod=(1,)); p.grid(np.array([[(x * .98, 0, z * .98), (x * .98, .10, z * .98)] for x, z in zip(X, Z)]), "paint_black", lod=FINE)
    for z in (.03, .12, .21, .30, .39):
        w = float(np.sqrt(max(r * r - (z + .05) ** 2, 0))) - .015; p.quad((-w, .055, z), (w, .055, z), (w, .085, z + .06), (-w, .085, z + .06), HOOD, tint=150, lod=FINE)
    C = [(np.cos(t) * r, np.sin(t) * r / s) for t in A]
    for (x0, y0), (x1, y1) in zip(C[:-1], C[1:]): p.quad(on(x0, y0), on(x0 * k, y0 * k), on(x1 * k, y1 * k), on(x1, y1), SEAM, lod=FINE)
    p.quad(on(-.62, -.30), on(.62, -.30), on(.62, .04), on(-.62, .04), BRIGHT, lod=MID)
    for t in (-1, 1): a, c = sorted((t * .62, t * .92)); p.quad(on(a, -.30), on(c, -.30), on(c, -.20), on(a, -.20), BRIGHT, lod=FINE)
    p.quad(on(-.78, -.30), on(.78, -.30), on(.78, 0), on(-.78, 0), BRIGHT, lod=FAR); p.poly([on(-r, 0), on(r, 0), (0, r / s, r + .03)], HOOD, tint=90, lod=FAR)


def more(r, at, pts, lod=ALL):
    """The slope of roof r at the plan point `at` goes on beyond its edge: a flat piece in the same plane, the tiles run through."""
    f = r._facet_at(*at); k, e = f["k"], f["e"]; F = r.F; d, n = F.d[e], F.n[e]; q = np.array(pts, float); x, y = q.T; q = q if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0 else q[::-1]; S = r.S[k] / F.s[e]; t = (q @ n - F.c[e]) / F.s[e]
    uv = np.c_[(q - r.ring[e]) @ d * r._scale(e), r.v0[k] + (t - r.T[k]) * F.s[e] * np.hypot(1, S)]; N = np.r_[-n * S, 1.0]; b = r.b
    with b.at(uv=(0, 0)): b.emit(np.c_[q, r._z(k, e, q)], np.array([[0, i, i + 1] for i in range(1, len(q) - 1)]), np.broadcast_to(N / np.linalg.norm(N), (len(q), 3)), uv, r.mat, r.tint, uv_done=True, lod=lod)


def meet(b, r, q, s):
    """Where an old wing (roof r) meets the wing of 1962 (roof q). The tiles of the court slope run on beyond the gable down to a valley, the end slope of the new wing runs on to
    the old gable, and on the crest between them lies a narrow flat piece: a red half beside the gable, a hand higher, and a half of pale dented sheet metal beside the ridge
    (photograph dorms/106; heights from the laser: 9.68 and 9.45)."""
    X = lambda t: AX + s * t; th = abs((17.30 if s > 0 else -21.75) - AX); box = lambda t0, t1, *a, **k: b.box(*sorted((X(t0), X(t1))), *a, **k)
    more(r, (X(12.0), 13.0), [(X(11.10), 14.5), (X(13.74), 14.5), (X(13.74), 16.86), (X(13.50), 16.86)]); more(q, (X(th - 1), 16.855), [(X(14.98), 13.74), (X(th - 1.32), 13.74), (X(th - 4.435), 16.855), (X(14.98), 16.855)])
    box(13.68, 15.06, 15.46, 16.80, 9.30, 9.47, "galvanized", tint=165, skip="DB", bevel=0); box(13.80, 14.98, 14.42, 15.50, 9.30, 9.68, "roof_metal_red", tint=150, skip="DB", bevel=0)
    for t, z in ((13.74, 9.545), (15.03, 9.515)): r._cap((X(t), 14.52, z), (X(t), 16.76, z))
    A, B = np.array([X(9.10), 12.32, 7.215]), np.array([X(13.52), 16.80, 9.43]); d = (B - A) / np.linalg.norm(B - A); o = np.cross(d, [0, 0, 1.0]); o = o / np.linalg.norm(o) * .09; u = np.array([0, 0, .035]); b.quad(A + o + u, B + o + u, B - o + u, A - o + u, "granite_mahogany", lod=FINE)


def stair_window(b, f, u, z0=2.44, zs=5.07, r=1.53):
    """Window of the staircase: three lights, the middle one with an arch of its own, all under one half-round head (photographs 110 and 979h)."""
    f.put(edged(Void(2 * r, zs - z0 + r, shape="round", depth=.13, passage=False, reveal=PK, segs=(24, 12, 6)), .05, .005), u, z0)
    k = dict(use="stair", floor=2.0, room=5)
    with f.on(u, 0, .10) as q, q.at(0, 0, 0, **k) as p:
        ri, ro, m = .80, .93, 1.46; arc = lambda rr, n, a0=0, a1=180: [(rr * np.cos(t), zs + rr * np.sin(t)) for t in np.radians(np.linspace(a0, a1, n))]
        p.pane([(-r, z0), (r, z0)] + arc(r, 13), .03, "glass_window", lod=COARSE)
        zz = [z0, 2.84, 3.21, 3.39, 3.78, 4.17, 4.56, 4.86]
        for s in (-1, 1):
            xs = sorted((s * (ro + .02), s * 1.195, s * m)); p.panes(xs, zz[:3], .03, "glass_window"); p.panes(xs, zz[3:], .03, "glass_window")
            xs = sorted((s * .045, s * .42, s * ri)); p.panes(xs, zz[:3], .03, "glass_window"); p.panes(xs, zz[3:] + [5.07], .03, "glass_window")
            a = (0, 90) if s > 0 else (90, 180); p.pane([(0, zs), *(arc(ri, 7, *a))] if s > 0 else [(0, zs), *arc(ri, 7, *a)], .03, "glass_window")
            for v in (1.195, .42): p.mbar(s * v, z0, s * v, 4.86 if v > 1 else zs + np.sqrt(ri ** 2 - v ** 2), .024, .0, .03, WP)
            for z in zz[1:-1] + [5.07, 5.46]:
                if z in (3.21, 3.39): continue
                x1 = ri if z <= 5.07 else np.sqrt(ri ** 2 - (z - zs) ** 2); p.mbar(*sorted((0, s * x1))[:1], z, *sorted((0, s * x1))[1:], z, .024, .0, .03, WP)
                if z < 4.8: p.mbar(min(s * ro, s * m), z, max(s * ro, s * m), z, .024, .0, .03, WP)
            p.mbar(s * (ri + ro) / 2, z0, s * (ri + ro) / 2, zs, ro - ri, -.03, .03, WP, lod=MID); p.mbar(s * (m + r) / 2, z0, s * (m + r) / 2, zs, r - m, -.03, .03, WP, lod=MID)
            p.mbar(min(s * ro, s * m), 4.95, max(s * ro, s * m), 4.95, .18, -.02, .03, WP, lod=MID)
        cuts = (0, 26, 52, 90, 128, 154, 180)
        for a0, a1 in zip(cuts, cuts[1:]): p.pane(sector(0, zs, ro, m, a0, a1, 4), .03, "glass_window")
        for a in cuts[1:-1]: t = np.radians(a); p.mbar(ro * np.cos(t), zs + ro * np.sin(t), m * np.cos(t), zs + m * np.sin(t), .024 if a != 90 else .10, .0 if a != 90 else -.03, .03, WP)
        p.marc(0, zs, (ri + ro) / 2, ro - ri, 0, 180, -.03, .03, WP, n=14, lod=MID); p.marc(0, zs, (m + r) / 2, r - m, 0, 180, -.03, .03, WP, n=18, lod=MID); p.marc(0, zs, 1.20, .024, 0, 180, .0, .03, WP, n=16)
        p.mbar(0, z0, 0, zs + ri, .09, -.03, .03, WP, lod=MID); p.mbar(-r, 3.30, r, 3.30, .18, -.03, .03, WP, lod=MID); p.mbar(-r, z0 + .04, r, z0 + .04, .08, -.03, .03, WP)


def corner(b, P0, d0, d1, w0, w1, z0=None, top=6.92, mat=PK, low=WH, cuts=(1.10, 3.0, 4.96), seed=1):
    """Corner strip of pink marble with cap and base moulding, built of single tall stones: P0 = corner, d0/d1 = directions away from it (first, second leg in
    counter-clockwise order), w0/w1 = widths of the two legs."""
    P0, d0, d1 = (np.asarray(v, float) for v in (P0, d0, d1)); o = -(d0 + d1); rng = np.random.default_rng(seed); e = .012
    zg = b.ground(*(P0 + o * .3)) if z0 is None else z0; C = P0 + o * e; zz = [-.50] + [c for c in cuts if c < top - .3] + [top]
    legs = [(P0 + d0 * w0 - d1 * e, C, w0), (C, P0 + d1 * w1 - d0 * e, w1)]
    for lv, za in ((FINE, zz), (COARSE, [zz[0], zz[-1]])):
        for a, c in zip(za, za[1:]):
            t = int(rng.integers(116, 142))
            for A, B, w in legs:
                if w < .1: continue
                h = c - a; k = min(1, 1.95 / h); u, v = stone(rng, h * k, w + e) if lv == FINE else (.3, .3); uv = np.array([(u, v + w + e), (u, v), (u + h * k, v), (u + h * k, v + w + e)]); b.quad((*A, a), (*B, a), (*B, c), (*A, c), mat, uv=uv, tint=t if lv == FINE else 128, lod=lv)
        if lv == FINE:
            for c in za[1:-1]:                                                                    # joints
                for A, B, w in legs:
                    if w >= .1: b.quad(*[(*(q + o * .0015), zq) for q, zq in ((A, c - .003), (B, c - .003), (B, c + .003), (A, c + .003))], "limestone_plain", tint=60, lod=FINE)
    q = [tuple(v) for v in (P0 + o * .02, P0 + d1 * w1 - d0 * .02, P0 + d1 * w1, P0, P0 + d0 * w0, P0 + d0 * w0 - d1 * .02)]; b.extrude(q, zg - .5, -.58, low, top=True, skip=(1, 2, 3, 4))
    way = [tuple(P0 + d0 * w0), tuple(P0), tuple(P0 + d1 * w1)]
    b.sweep(way, Profile(0, 0).to(.02, 0).to(.02, .12).curve(.028, .04).to(.048, .20).to(0, .20), mat, z=top, min_out=(0, .04, .2), lod=MID)
    b.sweep(way, Profile(0, 0).to(.040, 0).to(.040, .05).to(.022, .10).to(0, .10), mat, z=-.59, min_out=(0, .03, .2), lod=MID)


def old_wing(b, s):
    """One wing of 1916: s = -1 south, 1 north. Gable to the court side road (east), four storeys on the low sides."""
    X = lambda t: AX + s * t; xa, xb = sorted((X(CX - HW), X(CX + HW))); c = X(CX); name = "south wing" if s < 0 else "north wing"
    w = b.walls(ring(xa, Y0, xb, Y1), z1=7.44, mat=M, name=name); w.zone(-12, -1.19, BASE, tint=140)
    E, R, Wt, L = w; court, out = (R, L) if s < 0 else (L, R); V = lambda f, y: f.u_of(f.a[0], y)
    for x in (-1.627, 0, 1.627):
        for z in HEADS: E.put(WIN, HW + x, z - H)
    E.put(VENT, HW, 8.507 - .435)
    with E.on(HW, 8.507) as p: p.poly([(.6 * np.cos(t), .20, .6 * np.sin(t)) for t in np.arange(10) * np.pi / 5], "paint_black", lod=MID)       # dark behind the louvres: beside their straight ends one saw the sky through the hollow roof
    # court side
    for y in SIDE:
        for z in HEADS: court.put(WIN, V(court, y), z - H)
    for y in (5.15, 9.0, 10.65):                                                                  # over the light court: the pair in every storey (979h), the single one down to the roof of the lounge
        for z in HEADS[:2 if y < 6 else 3]: court.put(WIN, V(court, y), z - H)
        if y > 6: court.put(LOW, V(court, y), -3.00)
    stair_window(b, court, V(court, .70))
    # outer side: four pairs, four storeys where the ground is low
    for i, y in enumerate(PAIRS):
        for z in HEADS: out.put(WIN, V(out, y), z - H)
        g = b.ground(*out.point(V(out, y), .5))
        if g < -3.05: out.put(LOW, V(out, y), -3.00)
        elif g < -2.75: out.put(CUT, V(out, y), -2.51)
    r = b.roof(ring(c - 6.56, -13.15, c + 6.56, 14.5), 7.18, float(np.degrees(np.arctan(.502))), gables=[0, 2], mat=TILE, name=name, tiles=dict(seg=2))
    soffit(r, w, .15); r.gutter(GUT, DK, drop=.05, edges=[1, 3])
    # frieze round the wing, sloping band under the gable, corner strips, round vent
    fr = Profile(0, 0).to(.024, 0).to(.024, .03).to(.012, .035).to(.012, .25).to(.024, .255).to(.024, .285).to(0, .285); w.band(7.12, fr, PK, sides=[E, court, out], min_out=(0, .02, .2), tol=(0, .02, .15))
    for f in (court, out): f.zone(7.38, 9, PK)
    with E.on(HW) as p:
        zs = lambda x: 10.457 - .502 * abs(x) - .15; q = [(-HW, 7.40), (-5.02, 7.40), (0, 9.92), (5.02, 7.40), (HW, 7.40), (HW, zs(HW)), (0, zs(0)), (-HW, zs(HW))]; p.plate(q, .014, PK, lod=MID, bevel=0)
        for t in (-1, 1): p.bar([(t * 5.06, -.012, 7.40), (0, -.012, 9.935)], .024, .03, PK, lod=FINE, caps=False)
        ro, ri = .60, .445; A = np.radians(np.linspace(0, 360, 25)); zc = 8.507
        for a, c1 in zip(A, A[1:]): p.quad((ri * np.cos(a), -.008, zc + ri * np.sin(a)), (ro * np.cos(a), -.008, zc + ro * np.sin(a)), (ro * np.cos(c1), -.008, zc + ro * np.sin(c1)), (ri * np.cos(c1), -.008, zc + ri * np.sin(c1)), WH, tint=138, lod=FINE)
        for a in (0, 90, 180, 270):
            t = np.radians(a); n, e = np.array([np.cos(t), np.sin(t)]), np.array([-np.sin(t), np.cos(t)]); k = [n * ra + e * wa for ra, wa in ((ro - .02, -.10), (.82, -.14), (.82, .14), (ro - .02, .10))]; p.plate([(float(v[0]), zc + float(v[1])) for v in k], .016, PK, tint=150, lod=FINE, bevel=0)
    ex, ey = (1, 0), (0, 1); W0 = .66
    corner(b, (xa, Y0), (0, 1), (1, 0), W0, W0, seed=3 + s); corner(b, (xb, Y0), (-1, 0), (0, 1), W0, W0, seed=8 + s)
    # hoods on both slopes, chimney over the court wall with its sheet metal lid and the small saddle behind it that turns the water aside
    for t, ys in ((1, (-7.6, -2.4, 3.7, 9.3)), (-1, (-7.6, -2.2, 6.15, 9.4))):
        for y in ys:
            x = c + s * t * 4.78
            with b.at(x, y, r.height(x, y), rot=90 * s * t) as p: hood(p, .502)
    cx = X(CX - HW + .60); hz = lambda x: r.height(cx + x, 3.1)
    with b.at(cx, 3.10, 0) as p:
        z0, z1 = min(hz(-.6), hz(.6)) - .6, 10.90
        p.box(-.575, .575, -.75, .75, z0, z1, "stucco_greige", skip="DT", bevel=0); p.box(-.62, .62, -.795, .795, z1, z1 + .07, "galvanized", tint=140, skip="", bevel=0)
        for x in (-.576, .576): face(p, [(x * 1.012, y, hz(x) + h) for y, h in ((-.76, -.02), (.76, -.02), (.76, .14), (-.76, .14))], (x, 0, 0), LEAD, lod=FINE)
        for y in (-.76, .76): face(p, [(x, y * 1.01, hz(x) + h) for x, h in ((-.58, -.02), (.58, -.02), (.58, .14), (-.58, .14))], (0, y, 0), LEAD, lod=FINE)
        x0, zs = s * .575, hz(s * .575); A, B = (x0, 0, zs + .30), (x0 + s * .62, 0, zs + .32)
        for e in (-1, 1): C_ = (x0, e * .79, zs + .02); p.poly([A, B, C_] if e * s > 0 else [A, C_, B], LEAD, lod=MID)
    # downpipes: one near each end of both long sides, straight down from the gutter (138; the one over the light court: 979h)
    e = lambda f, o: f.point(0, o)[0]
    for f, ys in ((court, ((-11.15, -11.25), (12.1, 12.1))), (out, ((-11.15, -11.25), (12.1, 12.1)))):
        for yw, yg in ys:
            g = f.point(V(f, yg), .955); q = f.point(V(f, yw), .085); sash_pipe(b, *g, 7.10, q, 6.20, b.ground(*q) - .1)
    if s < 0:                                                                                     # projector under the eaves and the small dark grille by the corner (138)
        with out.on(V(out, 6.64), 5.95) as p, p.at(scale=1.9): p.wall_light("flood")
        with out.on(V(out, -11.6), -1.86) as p: p.box(-.24, .24, -.035, 0, -.07, .07, "paint_black", skip="B", lod=FINE, bevel=0)
    return w, r


def pave(b, x0, x1, y0, y1, z, seed=5):
    """The court: marble slabs of many sizes in broken range with dark joints of a finger's breadth. Sizes, colours and the small pink pieces after photographs 015
    and 016 laid on the plane of the floor."""
    rng = np.random.default_rng(seed); c = .1525; nx, ny = int(round((x1 - x0) / c)), int(round((y1 - y0) / c)); cx, cy = (x1 - x0) / nx, (y1 - y0) / ny; used = np.zeros((nx, ny), bool)
    big = [(6, 4), (5, 4), (4, 6), (4, 5), (4, 4), (5, 3), (6, 3), (3, 5), (3, 4), (4, 3), (3, 3), (3, 6)]; mid = [(3, 2), (2, 3), (2, 4), (4, 2), (2, 2), (5, 2)]; small = [(1, 2), (2, 1), (1, 3), (3, 1), (1, 4), (4, 1), (2, 2)]
    b.quad((x0, y0, z - .007), (x1, y0, z - .007), (x1, y1, z - .007), (x0, y1, z - .007), "paint_charcoal", tint=100, lod=FINE); b.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), "marble_grey", tint=170, lod=COARSE)
    white, blue, slate, rose, cream = ("marble_white", 124), ("marble_grey", 158), ("marble_veined", 40), (PK, 92), ("marble_veined", 132)
    for j in range(ny):
        for i in range(nx):
            if used[i, j]: continue
            r = rng.random(); s = big if r < .62 else mid if r < .87 else small
            for k in [*rng.permutation(len(s)), None]:
                a, d = s[k] if k is not None else (1, 1)
                if i + a <= nx and j + d <= ny and not used[i:i + a, j:j + d].any(): break
            if i + a == nx - 1 and not used[nx - 1, j:j + d].any(): a += 1
            if j + d == ny - 1 and not used[i:i + a, ny - 1].any(): d += 1
            used[i:i + a, j:j + d] = True; area = a * d; q = rng.random()
            m, t = (rose if q < .30 else slate if q < .46 else blue if q < .78 else white) if area <= 4 else (rose if q < .10 else slate if q < .19 else blue if q < .48 else cream if q < .60 else white) if area <= 8 else (slate if q < .06 else blue if q < .36 else cream if q < .56 else white)
            g = .005; X0, X1, Y_0, Y_1 = x0 + i * cx + g, x0 + (i + a) * cx - g, y0 + j * cy + g, y0 + (j + d) * cy - g; w, h = X1 - X0, Y_1 - Y_0; turn = w < h; W, H_ = (h, w) if turn else (w, h)
            ou, ov = stone(rng, W, H_, peach=False) if m == PK else (1.75 * int(rng.integers(0, 40)) + .06, .9733 * int(rng.integers(0, 40)) + .04); uv = [(ou, ov), (ou + w, ov), (ou + w, ov + h), (ou, ov + h)] if not turn else [(ou, ov + w), (ou, ov), (ou + h, ov), (ou + h, ov + w)]
            b.quad((X0, Y_0, z), (X1, Y_0, z), (X1, Y_1, z), (X0, Y_1, z), m, uv=np.array(uv, float), tint=int(np.clip(t + rng.integers(-16, 17), 0, 255)), lod=FINE)
    b.collide_quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)); b.paving.append(np.round(b.campus(np.array([(x0, y0), (x1, y0), (x1, y1 + 1.9), (x0, y1 + 1.9)])), 2).tolist())


def arch(b, f, u, tk, k):
    """Lining of one porch arch: on each side a tall slab of light pink marble, from the joint at 1.33 upward
    eleven curved stones of a warmer pink with pale joints, one of them at the crown (016)."""
    r = 2.593 / 2; zs = F0 + 4.008 - r; zj = 1.33; rng = np.random.default_rng(11 + k); arc = lambda q: (np.cos(q) * r, zs + np.sin(q) * r) if 0 <= q <= np.pi else ((r, zs + q * r) if q < 0 else (-r, zs - (q - np.pi) * r))
    q0 = -(zs - zj) / r; L = (np.pi - 2 * q0) * r; at = lambda q, e=0.0: np.array([(x * (1 - e / r), z - (e if 0 < t < np.pi else 0)) for t in q for x, z in [arc(t)]])
    def strip(p, Q, mat, uv, tint, lod): p.grid(np.stack([np.c_[Q[:, 0], np.zeros(len(Q)), Q[:, 1]], np.c_[Q[:, 0], np.full(len(Q), tk), Q[:, 1]]], 1), mat, uv, tint=tint, lod=lod)
    with f.on(u, 0) as p:
        for s in (1, -1):
            z = np.array([F0 - .02, zj]) if s > 0 else np.array([zj, F0 - .02]); plain = (k, s) in ((0, -1), (2, -1), (0, 1)); o = 1.6 * int(rng.integers(0, 20)) + .5
            strip(p, np.c_[[s * r] * 2, z], RO if plain else BL, np.array([[(o, v), (o + tk, v)] for v in z]), int(rng.integers(120, 140)), ALL)
        strip(p, at(np.linspace(q0, np.pi - q0, 25), -.005), "limestone_plain", None, 100, FINE); g = .0025 / r; w = (np.pi - 2 * q0) / 11
        for i in range(11):
            q = np.linspace(q0 + i * w + g, q0 + (i + 1) * w - g, 4); d = w * r; uu, vv = stone(rng, d, tk, peach=False); strip(p, at(q), PK, np.array([[(uu + (t - q[0]) * r, vv), (uu + (t - q[0]) * r, vv + tk)] for t in q]), int(rng.integers(108, 146)), FINE)
        strip(p, at(np.linspace(q0, np.pi - q0, 15)), PK, None, 128, (1,)); strip(p, at(np.linspace(q0, np.pi - q0, 8)), PK, None, 128, FAR)


def lounge(b):
    """The low hall between the wings with its porch of three arches."""
    xa, xb, yf, yb = AX - 7.45, AX + 7.45, -1.341, 7.51; tk = .40; zr = 3.29
    w = b.walls(ring(xa, yf, xb, yb), z1=3.62, mat=M, name="lounge", z0=[-2.7, -4.6, -4.6, -4.6]); F, N, B, S = w; w.zone(-12, -1.19, BASE, tint=140)
    ARCH = edged(Void(2.593, 4.028, shape="round", depth=0, segs=(28, 14, 7)), .032, .006); us = [F.u_of(AX + d, 0) for d in (-4.019, 0, 4.019)]
    for k, u in enumerate(us): F.put(ARCH, u, F0 - .02); arch(b, F, u, tk, k)
    n = b.walls([(xb - tk, yf + tk), (xa + tk, yf + tk)], z1=3.05, z0=F0 - .1, mat=M, closed=False, name="porch, inner side", shadow=False, collide=False)[0]                    # inner face of the arcade
    for d in (-4.019, 0, 4.019): n.put(edged(Void(2.593, 4.028, shape="round", depth=0, segs=(28, 14, 7), collide=False), .032, .006), n.u_of(AX + d, 0), F0 - .02)
    yr = .55; k = dict(closed=False, z1=3.05, z0=F0 - .1, mat=M, shadow=False)
    rear = b.walls([(xa + tk, yr), (xb - tk, yr)], name="porch, rear wall", **k)[0]
    for d in (-4.76, -2.24, 2.24, 4.76): rear.put(LOUNGE, rear.u_of(AX + d, 0), .31, floor=-.5)
    for nm, path in (("porch, north door", [(xb - tk, yr), (xb - tk, yf + tk)]), ("porch, south door", [(xa + tk, yf + tk), (xa + tk, yr)])):
        f = b.walls(path, name=nm, **k)[0]; north = "north" in nm; at = lambda y: f.u_of(xb - tk if north else xa + tk, y)
        f.put(PORCH, at(-.045), F0); f.put(LIGHT, at(-.7395), F0)
        with f.on(0) as p:
            a, c = sorted((at(.48), at(-.907)))
            p.box(max(a - .07, 0), min(c + .07, f.L), -.012, 0, 1.28, 1.36, PK, skip="B", lod=FINE)
            for u0, u1 in ((max(a - .07, 0), a), (c, min(c + .07, f.L))): p.box(u0, u1, -.012, 0, F0, 1.28, PK, skip="B", lod=FINE)
            p.box(a, c, -1.15, -.05, F0, F0 + .014, "paint_black", skip="D", lod=MID, bevel=0)                                                                           # mat
    # pink base courses, band under the ceiling, plaster cornice and ceiling
    bs = Profile(0, 0).to(.034, 0).to(.034, .37).to(.018, .385).to(.018, .53).to(0, .54)
    piers = [(-9.0, -4.019 - 1.2965), (-4.019 + 1.2965, -1.2965), (1.2965, 4.019 - 1.2965), (4.019 + 1.2965, 9.0)]
    for i, (p0, p1) in enumerate(piers):
        x0, x1 = max(AX + p0, xa), min(AX + p1, xb); y0, y1 = yf, yf + tk
        way = [(x0, y1), (x0, y0), (x1, y0), (x1, y1)]
        if i == 0: way = [(x0 + .56, y0), (x1, y0), (x1, y1), (xa + tk, y1)]
        elif i == 3: way = [(xb - tk, y1), (x0, y1), (x0, y0), (x1 - .56, y0)]
        b.sweep(way, bs, RO, z=F0 - .01, closed=i in (1, 2), lod=MID, min_out=(0, .02, .2))
    b.sweep([(xa + tk, yr), (xb - tk, yr)], bs, RO, z=F0 - .01, lod=MID, min_out=(0, .02, .2))
    top = Profile(0, 0).to(.02, 0).to(.02, .10).to(0, .10); cove = Profile(0, 0).to(.035, 0).to(.035, .03).cavetto(.09, .09).to(.135, .14).to(0, .14)
    rg = [(xa + tk, yf + tk), (xb - tk, yf + tk), (xb - tk, yr), (xa + tk, yr)][::-1]
    b.sweep(rg, top, PK, z=2.86, closed=True, lod=MID, min_out=(0, .03, .3)); b.sweep(rg, cove, "plaster_ceiling", z=2.96, closed=True, lod=MID, min_out=(0, .03, .3))
    zc = 3.085; b.quad((xa + tk, yr, zc), (xb - tk, yr, zc), (xb - tk, yf + tk, zc), (xa + tk, yf + tk, zc), "plaster_ceiling")
    # floor: grey slabs between the piers, a pink strip on both sides, small mixed marble
    z = F0; b.quad((xa + tk, -.77, z), (xb - tk, -.77, z), (xb - tk, .40, z), (xa + tk, .40, z), M, tint=112, lod=MID); b.quad((xa + tk, -.93, z), (xb - tk, -.93, z), (xb - tk, -.77, z), (xa + tk, -.77, z), PK, tint=104, lod=MID); b.quad((xa + tk, .40, z), (xb - tk, .40, z), (xb - tk, yr, z), (xa + tk, yr, z), PK, tint=104, lod=MID)
    for d in (-4.019, 0, 4.019): b.quad((AX + d - 1.31, yf - .03, z), (AX + d + 1.31, yf - .03, z), (AX + d + 1.31, -.93, z), (AX + d - 1.31, -.93, z), "marble_grey", tint=128, lod=MID)
    b.collide_quad((xa, yf - .03, z), (xb, yf - .03, z), (xb, yr, z), (xa, yr, z))
    # pendant lamps of opal glass
    for d in (-4.019, 0, 4.019):
        with b.at(AX + d, -.195, 0) as p:
            p.revolve(Profile(0, 3.00).to(.075, 3.0).to(.06, 3.05).to(.045, 3.085), DK, n=(10, 0, 0), caps=False); p.pipe([(0, 0, 2.30), (0, 0, 3.02)], .012, DK, n=(6, 3, 0), caps=False)
            p.revolve(Profile(.10, 2.19).to(.085, 2.24).to(.04, 2.27).to(.03, 2.32), DK, n=(12, 0, 0), caps=False)
            p.revolve(Profile(0, 2.015).to(.10, 2.025).curve(.075, .055, join=True).to(.165, 2.13).curve(-.06, .06, convex=False).to(.095, 2.20), "lamp_glow", n=(16, 8, 0), caps=False); p.mark("light", 0, 0, 2.05, light="globe")
    # roof: gables over the links, boarded soffit, half-round gutter with its straps
    r = b.roof(ring(AX - 8.19, -2.31, AX + 8.19, 8.48), zr, float(np.degrees(np.arctan(.380))), gables=[1, 3], mat=TILE, name="lounge", tiles=dict(seg=2)); soffit(r, w, .13, fascia="roof_metal_red"); r.gutter(GUT, "bronze_brown", drop=.05, edges=[0, 2])
    fr = Profile(0, 0).to(.022, 0).to(.022, .03).to(.012, .035).to(.012, .40).to(0, .40); b.sweep([(xa, yf), (xb, yf)], fr, PK, z=3.04, lod=MID, min_out=(0, .02, .2), tol=(0, .02, .15))
    for e, s in ((0, 1),):
        for x in np.arange(AX - 7.9, AX + 8.0, .79):
            with b.at(x, -2.31, zr - .05 - GUT.height, lod=FINE) as p: q = GUT.p; pts = [(-(o + .004), u - .003) for o, u in q[:6]]; [p.quad((-.011, *pts[i]), (.011, *pts[i]), (.011, *pts[i + 1]), (-.011, *pts[i + 1]), DK) for i in range(len(pts) - 1)]
    # corner strips of the front, downpipes
    for x, d0, d1, w0, w1 in ((xa, (0, 1), (1, 0), .02, .54), (xb, (-1, 0), (0, 1), .54, .02)): corner(b, (x, yf), d0, d1, w0, w1, z0=F0 + .4, top=2.86)
    for x, xg in ((AX - 6.62, AX - 6.75), (AX + 6.62, AX + 6.75)):
        q = F.point(F.u_of(x, 0), .085); sash_pipe(b, xg, -2.375, 3.20, q, 2.62, F0 - .1, r=.048); [b.box(x - .062, x + .062, q[1] - .06, yf, z - .015, z + .015, DK, skip="B", lod=FINE, bevel=0) for z in (2.05, .62)]
    # two half-round hoods on the front slope (106: their backs show over the ridge)
    for x in (AX - 3.4, AX + 3.4):
        y = -1.05
        with b.at(x, y, r.height(x, y)) as p: hood(p, .38)
    # rear side toward the light court (picture of 1962)
    for d in (-4.76, -2.24, 2.24, 4.76): B.put(LOUNGE, B.u_of(AX + d, 0), .31, floor=-.5)
    # links: flat roofs with a pink coping, two narrow windows each
    for s, nm in ((-1, "south link"), (1, "north link")):
        x0, x1 = sorted((AX + s * 7.45, AX + s * (CX - HW))); zt = 2.28
        f = b.walls([(x0, yf), (x1, yf)], z1=zt, mat=M, closed=False, name=nm)[0]; g = b.walls([(x1, 3.0), (x0, 3.0)], z1=zt, mat=M, closed=False, name=nm + ", rear")[0]
        for d in (8.055, 9.225): f.put(NARROW, f.u_of(AX + s * d, 0), HEADS[2] - .02 - 1.63)
        b.sweep([(x0, yf), (x1, yf)], Profile(-.30, 0).to(.035, 0).to(.035, .05).to(.02, .07).to(-.30, .09), PK, z=zt, lod=MID, min_out=(0, .02, .3)); b.sweep([(x1, 3.0), (x0, 3.0)], Profile(-.30, 0).to(.035, 0).to(.035, .07).to(-.30, .09), PK, z=zt, lod=MID, min_out=(0, .02, .3))
        b.quad((x0, yf + .2, 2.12), (x1, yf + .2, 2.12), (x1, 2.8, 2.12), (x0, 2.8, 2.12), "roof_membrane_grey")
        b.sweep([(x0, yf), (x1, yf)], Profile(0, 0).to(.02, 0).to(.02, .68).to(0, .69), PK, z=F0 - .35, lod=MID, min_out=(0, .02, .2), tol=(0, .01, .1))
        xp = AX + s * (CX - HW - .14)
        with b.at(xp, yf, 0) as p:
            z1 = 1.93; p.loft([[(-a, -c, z), (a, -c, z), (a, .0, z), (-a, .0, z)] for a, c, z in ((.055, .14, z1 - .24), (.10, .20, z1 - .06), (.115, .215, z1 - .05), (.115, .215, z1))], DK, lod=MID); p.pipe([(0, -.085, z1 - .22), (0, -.085, F0 - .1)], .044, DK, n=(8, 4, 0), caps=False)
        with f.on(f.u_of(AX + s * 7.91, 0), 1.59) as p: p.wall_light("flood")
    return w, r


def west_wing(b):
    """The wing of 1962 across the back: hip roof, four storeys, pairs of windows; joined to the old west gables."""
    x0, x1, y0, y1 = -20.90, 16.45, 13.30, 20.42; w = b.walls(ring(x0, y0, x1, y1), z1=7.44, mat=M, name="west wing"); w.zone(-12, -1.19, BASE, tint=140); E, N, Wt, S = w; xm = (x0 + x1) / 2
    for k in range(-2, 3):
        for t in (-1.08, 1.08):
            u = Wt.u_of(xm + 7.4 * k + t, 0)
            for z in HEADS: Wt.put(WIN, u, z - H)
            g = b.ground(*Wt.point(u, .5)); Wt.put(LOW, u, -3.0) if g < -3.05 else Wt.put(CUT, u, -2.51) if g < -2.75 else None
    for k in range(-3, 3):                                                                        # to the light court: six small windows in every storey, 2.97 m apart (oblique photographs of 2024)
        u = E.u_of(xm + 2.97 * (k + .5), 0); [E.put(SMALL, u, z - 1.25) for z in HEADS]; E.put(SLOW, u, -2.75)
    for f in (N, S):
        for z in HEADS: f.put(WIN, f.L / 2, z - H)
    r = b.roof(ring(-21.75, 12.42, 17.30, 21.29), 7.24, float(np.degrees(np.arctan(.4945))), mat=TILE, name="west wing", tiles=dict(seg=2), caps=False); soffit(r, w, .15); r.gutter(GUT, DK, drop=.05)
    fr = Profile(0, 0).to(.024, 0).to(.024, .03).to(.012, .035).to(.012, .25).to(.024, .255).to(.024, .285).to(0, .285); w.band(7.12, fr, PK, sides=[N, Wt, S], min_out=(0, .02, .2), tol=(0, .02, .15))
    for f in (N, Wt, S): f.zone(7.38, 9, PK)
    for a, c in [v for q in r.lines(tiled=True).values() for v in q]:                             # no caps on the two eastern hips: there the end slopes run on to the old gables, see meet()
        if min(a[1], c[1]) > 16.8: r._cap(a, c)
    for k in range(-2, 3):
        for y, rot in ((14.22, 0), (19.47, 180))[0 if abs(k) < 2 else 1:]:
            x = xm + 7.4 * k
            with b.at(x, y, r.height(x, y), rot=rot) as p: hood(p, .4945)
    # door at the south end, level with the walk
    zd = -3.96; S.put(YARD, S.L / 2, zd)
    with S.on(S.L / 2, zd + 2.45) as p: p.canopy(2.6, 1.25, .16, rods=2, rise=.8)
    for xw, xg in ((-19.62, -19.62), (xm - .06, xm - .06), (14.95, 14.95)):
        q = Wt.point(Wt.u_of(xw, 0), .085); g = Wt.point(Wt.u_of(xg, 0), .93); sash_pipe(b, *g, 7.16, q, 6.3, b.ground(*q) - .1)
    return w, r


def court(b):
    """Low granite walls round the beds of the court, the marble paving, the yard with the transformer at the south-east corner."""
    pave(b, AX - 6.56, AX + 6.56, -5.62, -1.375, F0)
    zt = -.76; m = lambda P: [(2 * AX - x, y) for x, y in P][::-1]
    bed = [(.25, -6.30), (.62, -7.3), (.42, -8.35), (-.08, -9.38), (-.85, -10.05), (-1.6, -10.42), (AX, -10.55)]; bed = bed + [(2 * AX - x, y) for x, y in bed[-2::-1]]
    with b.at(tint=215): b.garden_wall(bed + [bed[0]], zt, GRAN, thick=.42, coping=.08, over=.004, coping_mat="step_stone", ends=False, base=F0 - .4)
    side = [(3.95, -6.2), (3.95, -7.9), (3.5, -10.05), (3.1, -11.4)]
    with b.at(tint=215):
        for q in (side, m(side)): b.garden_wall(q, zt, GRAN, thick=.42, coping=.08, over=.004, coping_mat="step_stone", base=-1.75)
    # south-east corner: concrete and brick retaining walls, pad, transformer
    b.garden_wall([(-23.46, -12.52), (-24.05, -13.28)], [-2.18, -2.16], "concrete_stained", thick=.22, coping=.07, over=.0, coping_mat="concrete_smooth", base=-3.5)
    b.garden_wall([(-24.05, -13.28), (-26.8, -13.2), (-29.3, -12.85)], [-2.05, -2.25, -2.62], "brick_red", thick=.24, coping=.10, over=.02, coping_mat="brick_red", base=-3.7)
    b.box(-28.6, -23.43, -13.05, -8.1, -3.6, -3.11, CON, skip="D", lod=MID); b.collide_quad((-28.6, -13.05, -3.11), (-23.43, -13.05, -3.11), (-23.43, -8.1, -3.11), (-28.6, -8.1, -3.11))
    G = "paint_green"; b.box(-28.45, -27.25, -12.0, -10.55, -3.11, -1.55, G, skip="D", tint=70, collide=True)
    b.box(-28.55, -27.15, -12.1, -10.45, -1.55, -1.49, G, skip="D", tint=84, lod=MID)
    for y in (-11.9, -11.55, -11.0): b.box(-28.95, -28.45, y - .12, y + .12, -2.95, -1.75, G, skip="R", tint=62, lod=MID)
    b.box(-27.25, -27.02, -11.8, -10.8, -2.9, -1.7, G, skip="L", tint=80, lod=FINE)


def build():
    b = Building("dobbs", "Dobbs Hall", osm=["relation/1629347"], origin=(-26, 233.5), angle=108.36, floors=(-4.08, -1.15, 1.78, 4.71)); b.services = None; b.thrift = "far"
    old = [(s, old_wing(b, s)[1]) for s in (-1, 1)]; lounge(b); q = west_wing(b)[1]; court(b)
    for s, r in old: meet(b, r, q, s)
    b.foot_ok(4, "basement windows just above the lawn: dobbs_979h (1962) and dobbs_723h (about 1935)", x=14.0, y=20.2, r=3.5); b.foot_ok(4, "basement windows just above the lawn: dobbs_979h", x=18.9, y=6.6, r=5.5)
    b.foot_ok(4, "basement windows over the yard: dobbs_723h", x=-23.2, y=-8.5, r=1.5); b.foot_ok(4, "glass of the door at the south end", x=-20.7, y=16.2, r=1)
    b.note("West wing of 1962: window rhythm of its long sides from photographs from the air (0.1 to 0.2 m); its two ends, the south door and the lowest row to the light court are guesses.")
    b.note("North side of the north wing: mirror image of the south side; nobody photographed it.")
    b.note("Rear wall of the porch: four windows, the middle bay left closed.")
    boots(b); return b


if __name__ == "__main__":
    build().save(check="--check" in sys.argv)
