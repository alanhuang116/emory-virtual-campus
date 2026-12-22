"""School of Medicine (James B. Williams Medical Education Building, 2007) between its two old laboratory wings of 1917, Anatomy (west) and Physiology (east),
round a court that opens to the south.

Numbers and sources: docs/buildings/centre-school-of-medicine.md. x runs east, y north (turned by 0.67 degrees), all heights are game heights. AX is the axis of the
new building; both(s, ...) gives plan points by their distance from it, s = 1 east and -1 west of it, always from left to right as one looks at the court front."""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from shapely.geometry import Polygon, box as rect
from kit import *
from kit.mesh import MAT_NAME

HAVE = set(MAT_NAME.values()) if isinstance(MAT_NAME, dict) else set(MAT_NAME)
AX = 37.82
M = "marble_blue" if "marble_blue" in HAVE else "marble_panel"            # the new marble: white to pale blue-grey, large blocks
MV, MW, PK, OLD = "marble_veined", "marble_white", "marble_pink", "marble_calico"
FR = "metal_taupe" if "metal_taupe" in HAVE else "paint_grey"             # grey-green metal of all new windows, canopies and pipes
OF = "metal_taupe" if "metal_taupe" in HAVE else "bronze_dark"            # brown-grey wooden windows of the old wings
OL = "paint_charcoal"                                                      # olive closed panels in the glass walls
GLASS = "glass_window"
FL = (5.5, 9.77, 13.8, 17.95, 22.1)
YT, YL, YR, YM = 49.675, 49.301, 49.847, 49.164                            # court front: top storey, lower storeys, recessed strips, middle block
STRIP, BLOCK = 9.413, 7.975                                                # where the strips and the block begin, from the axis
BELT = 22.87


def both(s, *pts):
    q = [(AX + s * d, y) for d, y in pts]; return q if s > 0 else q[::-1]


def ccw(r): r = [tuple(p) for p in r]; a = sum(r[i - 1][0] * r[i][1] - r[i][0] * r[i - 1][1] for i in range(len(r))); return r if a > 0 else r[::-1]


def level(p, ring, z, mat, down=False, lod=ALL, holes=()):
    """Level plane over any plan polygon."""
    r = ccw(ring); hs = [[(x, y, z) for x, y in ccw(h)[::-1]] for h in holes]
    if down: p.poly([(x, y, z) for x, y in r[::-1]], mat, holes=[h[::-1] for h in hs], lod=lod)
    else: p.poly([(x, y, z) for x, y in r], mat, holes=hs, lod=lod)


def parts(g): return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 1e-4]


def ring_of(q): r = np.array(q.exterior.coords)[:-1]; return r if q.exterior.is_ccw else r[::-1]


def cuts(lo, hi, at): """Absolute positions as fractions of a stretch."""; return [(a - lo) / (hi - lo) for a in at]


def glazed(f, u0, u1, z0, z1, us=(), zs=(), closed=(), *, cap=(.07, .10), hcap=(.06, .06), depth=.10, use=None, doors=None, mat=None, tint=None, glass=GLASS, closed_mat=OL, **kw):
    """Curtain wall between two positions and two heights of a wall; us, zs: mullions and transoms; closed: rows (from the bottom) with metal panels."""
    f.put(Curtain(u1 - u0, z1 - z0, cuts(u0, u1, us), cuts(z0, z1, zs), cap=cap, hcap=hcap, mat=mat or FR, glass=glass, spandrel=closed, spandrel_mat=closed_mat, doors=doors, depth=depth, **kw), (u0 + u1) / 2, z0, use=use, tint=tint)


def frame_plate(p, outer, holes, y, depth, mat, lod=MID):
    """A flat frame of any outline (x, z) with openings, its face at y; the sides of the openings run back by depth."""
    f = lambda r: np.c_[np.asarray(r, float)[:, 0], np.full(len(r), y), np.asarray(r, float)[:, 1]]
    p.poly(f(outer), mat, holes=[f(h)[::-1] for h in holes], lod=lod)
    for h in holes:
        h = np.asarray(h, float); q = np.roll(h, -1, 0)
        for a, c in zip(h, q): p.quad((a[0], y, a[1]), (c[0], y, c[1]), (c[0], y + depth, c[1]), (a[0], y + depth, a[1]), mat, lod=FINE)


# ================================================================================================ the old wings
def old_window(h, **kw): return Window(1.272, h, Sash(3, 2, 2, stile=.045), frame=.085, depth=.055, mat=OF, muntin=.024, use="office", eased=False, **kw) if False else Window(1.272, h, Sash(3, 2, 2, stile=.045), frame=.085, depth=.055, mat=OF, muntin=.024, use="office", **kw)


W3, W2, W1 = old_window(2.303), old_window(2.489), old_window(2.46)
ROWS = ((18.952, W3), (14.694, W2), (10.652, W1))


def old_wing(b, name, x0, x1, y0, y1, ring):
    w = b.walls([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 22.0, mat=OLD, name=name)
    w.zone(-5, 9.5, "stucco_grey").zone(9.5, 10.38, MV).zone(18.15, 18.88, PK)
    w.band(10.38, P.band(.045, .2), PK, lod=MID); w.band(18.10, P.belt(.1, .06), PK, lod=MID); w.band(18.85, P.belt(.09, .07), PK, lod=MID)
    w.quoins(10.6, 18.1, PK, h=.56, long=.95, short=.5, out=.006); w.quoins(18.96, 21.9, PK, h=.56, long=.95, short=.5, out=.006)
    r = b.roof(ring, z=22.07, pitch=20.5, name=name + " roof"); r.eaves(w, drop=.09, slope=True, mat="wood_soffit", rafters=dict(step=.9, w=.1, h=.16)); r.gutter(P.gutter(.11, .12), FR)
    return w


def old_door(b, f, u, text):
    """Pink field of the middle with the pedimentless door, the tablet, the tall round-arched window and two lanterns."""
    q = f.pier(u - 2.3, u + 2.3, f.z0, 21.95, .012, mat=PK, top=False, name="old door"); c = q.front_side; m = c.L / 2
    q.zone(-5, 9.5, "stucco_grey").zone(9.5, 10.38, MV)
    for a, s in ((.42, 1.75), (.5, 1.15), (.56, 1.6), (.44, .95), (.6, 1.35)): pass
    # ragged edges of the pink field: courses of different length left and right
    z = 10.6; k = 0
    while z < 21.85:
        h = (.56, .42, .60, .48, .52)[k % 5]; t = min(z + h, 18.09 if z < 18.1 else 21.9)
        if t - z > .12:
            for s, L in ((-1, (1.75, 1.15, 1.95, 1.3, 1.55, .95, 1.8)[k % 7]), (1, (1.35, 1.9, 1.1, 1.65, .95, 1.75, 1.5)[(k + 2) % 7])): f.put(Panel(L, t - z, PK, 0), u + s * (2.3 + L / 2), z)
        z = t if t < 18.0 or z > 18.1 else 18.96; k += 1
    c.put(Door(2.062, 3.98, leaves=2, leaf=Leaf("gg", (.76,), stile=.19, kick=.22, handle="long"), transom=1.08, frame=.09, mat=FR, depth=.14, button=False, surround=(P.flat(.30, .035), PK), use="lobby"), m, 8.77)
    with c.on(m) as p:
        for s in (-1, 1):
            p.box(s * 1.335, s * 1.50, -.022, 0, 8.77, 13.42, MV, skip="B", lod=MID); p.box(s * 1.50, s * 1.66, -.05, 0, 8.77, 13.44, PK, skip="B", lod=MID)
        p.box(-1.335, 1.335, -.022, 0, 13.06, 13.42, MV, skip="B", lod=MID)
        p.box(-2.12, 2.12, -.07, 0, 13.44, 14.26, PK, skip="B", lod=ALL); p.letters(text, .36, "sign_dark", z=13.68, y=-.074, width=2.35)
        for s in (-1, 1):
            p.disc(s * 1.63, -.07, 13.85, .27, .02, PK, 16); p.box(s * 1.58, s * 2.12, -.16, 0, 18.72, 18.90, PK, skip="B", lod=MID)      # roundels, imposts
            p.disc(s * 1.86, -.0, 18.42, .15, .05, PK, 12); p.box(s * 2.45, s * 2.85, -.17, -.012 + .012, 11.33, 12.12, "bronze_dark", skip="B", lod=FINE)
            p.quad((s * 2.65 - .15, -.174, 11.42), (s * 2.65 + .15, -.174, 11.42), (s * 2.65 + .15, -.174, 12.02), (s * 2.65 - .15, -.174, 12.02), "lamp_glow", lod=MID); p.box(s * 2.65 - .014, s * 2.65 + .014, -.182, -.17, 11.4, 12.04, "bronze_dark", skip="B", lod=FINE)
            p.mark("light", s * 2.65, -.35, 11.7, light="wall")
    lo = 3.96 - .035
    c.put(Window(3.198, 6.393, shape="round", div_z=[3.96], lights={(0, 0): Fixed(4, [(1.39 - .07) / (lo - .07), (2.71 - .07) / (lo - .07)], stile=0, muntin=.06), (0, 1): Fixed(4, 2, stile=0)}, frame=.07, mullion=.07, muntin=.06, mat=OF, depth=.16,
                 use="hall"), m, 14.274)
    a = np.linspace(0, np.pi, 17); sp = 14.274 + 6.393 - 1.599
    with c.on(m) as p: p.surround(np.c_[np.cos(a) * 2.02, sp + np.sin(a) * 2.02], Profile(.10, 0).to(.10, .05).to(.03, .03).to(0, .03).to(0, 0), PK, lod=MID)
    return c


def relief_bay(f, u, z0, z1):
    """Carved pink field between two strips in the middle of a south end (the carving itself is only hinted at)."""
    f.put(Panel(1.5, z1 - z0, PK, .05, field=(PK, 1.1, z1 - z0 - .5)), u, z0)
    with f.on(u) as p:
        for s in (-1, 1): p.box(s * .75, s * 1.0, -.05, 0, z0 - .05, z1 + .1, PK, skip="B", lod=MID)
        p.box(-1.05, 1.05, -.09, 0, z1 + .1, z1 + .28, PK, skip="B", lod=MID)


def old_wings(b):
    a = old_wing(b, "Anatomy", 2.40, 15.18, 0, 46.47, [(1.24, -1.17), (16.34, -1.17), (16.34, 47.9), (1.24, 47.9)])
    c = a[1]; ys = [43.295 - 2.894 * k for k in range(7)] + [13.826 - 3.272 * k for k in range(4)]
    for z, w in ROWS: c.row(w, z, ys)
    for y in ys[7:]: c.put(Window(1.0, .9, lights={(0, 0): Louver()}, frame=.05, mat=FR, depth=.12, use="hall"), y, 8.0)
    old_door(b, c, 19.84, "ANATOMY")
    d = a[3]; ys = [46.5 - s for s in (2.85, 5.85, 8.85, 11.85, 15.0, 16.65, 19.8, 23.0, 26.2, 29.3, 30.9, 34.1, 37.0, 40.0, 42.95)]
    for z, w in ROWS: d.row(w, z, sorted(46.47 - y for y in ys))
    e = old_wing(b, "Physiology", 60.47, 73.27, .25, 46.47, [(59.31, -.92), (74.43, -.92), (74.43, 48.0), (59.31, 48.0)])
    c = e[3]; ys = [43.42 - 2.18 * k for k in range(9)] + [13.6, 10.3, 7.0, 3.8]
    for z, w in ROWS: c.row(w, z, [46.47 - y for y in ys])
    for y in ys[9:]: c.put(Window(1.0, .9, lights={(0, 0): Louver()}, frame=.05, mat=FR, depth=.12, use="hall"), 46.47 - y, 8.0)
    old_door(b, c, 46.47 - 19.8, "PHYSIOLOGY")
    d = e[1]; ks = [k for k in range(-9, 10)]
    d.row(W3, ROWS[0][0], [23.3 + 2.21 * k - .25 for k in ks])
    for z, w in ROWS[1:]: d.row(w, z, [23.3 + 2.21 * k - .25 for k in ks if abs(k) > 1])
    d.put(Window(2.8, 5.7, Fixed(4, 4, stile=0, muntin=.05), mat=OF, frame=.08, depth=.16, use="hall"), 23.3 - .25, 11.5)
    for g in (a[0], e[0]):
        m = g.L / 2
        g.row(W3, ROWS[0][0], [m - 3.05, m, m + 3.05])
        for z, w in ROWS[1:]: g.row(w, z, [m - 3.05, m + 3.05])
        relief_bay(g, m, 10.85, 16.9)
    return a, e


# ================================================================================================ the new building
def low_bay(f, u, bottom=10.5):
    """One bay of the court front: tall ground floor window, metal strip, framed panel and the window of the second storey in one opening 3.23 m wide."""
    L = f.L; w = 3.23; kw = dict(mat=FR, frame=.07, mullion=.09)
    f.put(Window(w, 17.0 - bottom, div_x=[-.8, .8], div_z=[z - bottom for z in (11.95, 13.76, 15.32) if z > bottom + .6], depth=.55, use="library", **kw), u, bottom, floor=9.77)
    f.put(Panel(w, .43, FR, .34), u, 17.0); f.put(Panel(w, 1.0, PK, .34, field=(MW, w - .3, .72)), u, 17.43)
    f.put(Panel(w, .22, MW, .30), u, 18.43); f.put(Window(w, 2.544, div_x=[-.8, .8], div_z=[1.72], depth=.55, use="classroom", **kw), u, 18.65, floor=17.95)


TOPW = Window(2.328, 2.095, div_x=[0], div_z=[1.4], depth=.20, frame=.07, mullion=.08, mat=FR, use="office", surround=(P.flat(.09, .012), PK))
def narrow(w, h, **kw): return Window(w, h, depth=.16, frame=.06, mat=FR, use="hall", surround=(P.flat(.08, .012), PK), **kw)


def frieze(f, us, dark=()):
    """White panels in pink frames under the eave; dark: positions with a louvre instead."""
    for u in us: f.put(Panel(2.25, .87, PK, 0, field=(MW, 1.95, .60)), u, 26.71)
    for u in dark: f.put(Window(1.95, .70, lights={(0, 0): Louver()}, frame=.05, mat=FR, depth=.1), u, 26.80)


def new_building(b):
    tops = [12.384 + 4.229 * k for k in range(3)]; belt = [P.belt(.18, .075), P.belt(.21, .10)]
    # lower storeys, with the strips beside the middle block running through behind it
    low = b.walls([(9.35, YL), (AX - STRIP, YL), (AX - STRIP, YR), (AX + STRIP, YR), (AX + STRIP, YL), (66.29, YL), (66.29, 74.6), (9.35, 74.6)], BELT, mat=M, name="new building, lower")
    low.zone(-5, 10.1, MV)
    mid = b.walls([(9.35, YT), (AX - STRIP, YT), (AX - STRIP, YR), (AX + STRIP, YR), (AX + STRIP, YT), (66.29, YT), (66.29, 74.6), (9.35, 74.6)], 26.65, z0=BELT - .05, mat=M, name="new building, top storey", collide=False)
    nx0, nx1, ny = 34.42, 40.86, 72.9
    top = b.walls([(9.35, YT), (AX - STRIP, YT), (AX - STRIP, YR), (AX - BLOCK, YR), (AX - BLOCK, YT), (AX + BLOCK, YT), (AX + BLOCK, YR), (AX + STRIP, YR), (AX + STRIP, YT), (66.29, YT), (66.29, 74.6), (nx1, 74.6), (nx1, ny), (nx0, ny), (nx0, 74.6), (9.35, 74.6)],
                  27.9, z0=26.6, mat=M, name="frieze", collide=False, shadow=False)
    west, strip, east = low[0], low[2], low[4]
    for d in tops: low_bay(west, AX - d - 9.35); low_bay(east, d - STRIP)
    for f, x in ((mid[0], 9.35), (mid[4], AX + STRIP)):
        for s in (-1, 1):
            for d in tops:
                if 0 < AX + s * d - x < f.L: f.put(TOPW, AX + s * d - x, 23.034)
            if 0 < AX + s * 24.985 - x < f.L: f.put(narrow(1.166, 2.095, div_x=[0], div_z=[1.4]), AX + s * 24.985 - x, 23.034)
    for s in (-1, 1): strip.put(narrow(.87, 2.5), STRIP + s * 8.694, 18.67); mid[2].put(narrow(.87, 2.095), STRIP + s * 8.694, 23.034)
    for w, g in ((low, .0),):
        w.band(22.42, belt[0], PK); w.band(22.66, belt[1], PK)
    for a, c in (((9.35, YL), (AX - STRIP, YT)), ((AX + STRIP, YL), (66.29, YT))): b.poly([(a[0], a[1], BELT), (c[0], a[1], BELT), (c[0], c[1] + .01, BELT + .02), (a[0], c[1] + .01, BELT + .02)], PK)
    # frieze and cornice
    top.band(26.5, P.belt(.2, .07), PK, lod=MID); top.zone(27.6, 28, PK); f = top[0]
    frieze(top[0], [AX - d - 9.35 for d in tops] + [AX - 24.7 - 9.35]); frieze(top[8], [d - STRIP for d in tops] + [24.7 - STRIP]); frieze(top[4], [BLOCK + v for v in (-5.9, -3.8, 0, 3.8, 5.9)][1:4] + [])
    for k in (2, 6): top[k].put(Panel(1.1, .87, PK, 0, field=(MW, .8, .6)), top[k].L / 2, 26.71)
    # ---- the middle block with its flat arch
    n = b.walls([(AX - BLOCK, YR), (AX - BLOCK, YM), (AX + BLOCK, YM), (AX + BLOCK, YR)], 26.9, mat=M, closed=False, name="middle block", collide=False); f = n[1]; m = BLOCK
    n.band(22.42, belt[0], PK); n.band(22.66, belt[1], PK); n.band(26.56, Profile().by(.05).by(0, .17).by(.07).by(0, .19).by(-.02, .02).back(-.0), PK, lod=MID)
    level(b, [(AX - BLOCK, YM), (AX + BLOCK, YM), (AX + BLOCK, YR), (AX - BLOCK, YR)], 26.94, PK)
    arch(b, f, m)
    return low, mid, top


def arch(b, f, m):
    """Segment arch 9.04 m wide in the middle block: a deep opening from the roof terrace to the crown, two pink pillars, windows 2 | 3 | 2, a closed strip and the terrace windows."""
    hw, z0, sp, cr, d = 4.518, 17.7, 24.530, 25.445, .55
    v = Void(2 * hw, cr - z0, passage=False, shape="segment", rise=cr - sp, depth=d, segs=(20, 10, 6)); f.put(v, m, z0)
    R = ((hw ** 2) + (cr - sp) ** 2) / 2 / (cr - sp); zc = cr - R; head = lambda x: zc + np.sqrt(R * R - np.asarray(x, float) ** 2)
    with f.on(m) as p:
        # ring of veined stones round the arch, flush, set off by a fine joint
        xs = np.linspace(-hw, hw, 17); ro = 26.021 - zc; e = 5.042; xo = np.linspace(-e, e, 17); top = lambda x: zc + np.sqrt(ro * ro - x * x) * 1.0
        k = 24.879 - top(e); o = np.c_[xo, top(xo) + k * (np.abs(xo) / e) ** 2]
        p.poly([(x, -.006, z) for x, z in np.r_[np.c_[xs, head(xs)], o[::-1]]], MV, lod=MID)
        for s in (-1, 1): p.quad(*[(s * x, -.006, z) for x, z in ((hw, BELT + .02), (e, BELT + .02), (e, 24.879), (hw, sp))][::s], MV, lod=MID)
        # behind it: frames and glass of the top storey, cut to the arch
        W = Polygon(np.r_[[(-hw, 22.87), (hw, 22.87)], np.c_[xs, head(xs)][::-1]]).buffer(.02, join_style="mitre")
        fr = W.buffer(-.09, join_style="mitre"); cols = [(-hw, -3.33, -2.23), (-1.51, -.72, .72, 1.51), (2.23, 3.33, hw)]; holes = []
        for c in cols:
            for i, (x0, x1) in enumerate(zip(c[:-1], c[1:])):
                x0 = x0 + (.0 if i == 0 and abs(x0) == hw else (.09 if i == 0 else .045)); x1 = x1 - (.0 if i == len(c) - 2 and abs(x1) == hw else (.09 if i == len(c) - 2 else .045))
                for a, t in ((22.95, 24.385), (24.475, 26)): holes += [ring_of(g) for g in parts(fr.intersection(rect(x0, a, x1, t)))]
        frame_plate(p, ring_of(W), holes, d, .06, FR)
        for l, y in ((FINE, d + .06), ((1,), d + .03)):
            with p.at(room=77, use="classroom", floor=22.1):
                for i, h in enumerate(holes): p.pane(h, y, GLASS, lod=l, k=i * 1.7)
        with p.at(room=77, use="classroom", floor=22.1): p.pane(ring_of(W), d - .02, GLASS, lod=FAR)
        for s in (-1, 1): p.box(s * 1.51, s * 2.23, d - .30, d, z0, 25.35, PK, skip="BTD", lod=ALL); p.box(s * 2.23, s * 2.36, d - .14, d, z0, 25.3, PK, skip="BTD", lod=FINE); p.box(s * 1.51, s * 1.38, d - .14, d, z0, 25.35, PK, skip="BTD", lod=FINE)
        for x0, x1 in ((-hw, -2.23), (-1.51, 1.51), (2.23, hw)):
            p.box(x0, x1, d - .22, d, 22.42, 22.60, PK, skip="BLRD", lod=MID); p.box(x0, x1, d - .25, d, 22.66, 22.87, PK, skip="BLR", lod=MID); p.quad((x0, d - .14, 21.65), (x1, d - .14, 21.65), (x1, d - .14, 22.66), (x0, d - .14, 22.66), PK)
            p.box(x0, x1, d - .16, d, 21.2, 21.65, FR, skip="BLR")
    w = b.walls([(AX - hw - .1, YM + d), (AX + hw + .1, YM + d)], 21.3, z0=17.6, mat=MW, closed=False, name="terrace front", shadow=False, collide=False)[0]; c = w.L / 2
    for x, wd, k in ((-3.4, 2.1, 1), (-.95, .95, 0), (1.19, .52, 0), (3.4, 2.1, 1)): w.put(Window(wd, 1.95, div_x=[0] if k else [], depth=.04, frame=.07, mat=FR, use="office"), c + x, 19.25)
    w.put(Door(1.24, 3.0, leaves=1, leaf=Leaf("g", (), stile=.13), transom=.5, frame=.05, mat=FR, depth=.05, mark=False, reader=False), c + .28, 18.2)


def new_roof(b, low):
    ring = [(7.75, 48.05), (67.88, 48.05), (67.88, 76.24), (7.75, 76.24)]; nx0, nx1, ny = 34.42, 40.86, 72.9; z = 27.92; notch = [(nx0, ny), (nx1, ny), (nx1, 77), (nx0, 77)]
    r = b.roof(ring, z=z, pitch=22.6, to=32.1, deck="roof_membrane", holes=[notch, [(17.9, 58.2), (57.7, 58.2), (57.7, 66.1), (17.9, 66.1)]], name="new roof"); k = np.tan(np.radians(22.6))
    # the sunken flat strip on top with its skylights
    q = [(17.9, 58.2), (57.7, 58.2), (57.7, 66.1), (17.9, 66.1)]; b.poly([(x, y, 31.5) for x, y in q], "roof_membrane")
    for i in range(4): (x0, y0), (x1, y1) = q[i], q[(i + 1) % 4]; b.quad((x1, y1, 31.5), (x0, y0, 31.5), (x0, y0, 32.12), (x1, y1, 32.12), "metal_panel_light")
    b.sweep(q, Profile(-.12, 0).to(.14, 0).to(.14, .1).to(-.12, .1).to(-.12, 0), FR, z=32.08, closed=True, lod=MID)
    # soffit, box gutter and the ends of the eave at the gap in the north side
    fr = Polygon(ring).difference(Polygon(notch)).difference(Polygon([(9.35, YT), (66.29, YT), (66.29, 74.6), (9.35, 74.6)]))
    for g in parts(fr): level(b, ring_of(g), 27.86, FR, down=True)
    path = [(nx0, 76.24), (7.75, 76.24), (7.75, 48.05), (67.88, 48.05), (67.88, 76.24), (nx1, 76.24)]
    b.sweep(path, Profile(0, -.16).to(.10, -.16).to(.13, -.12).to(.13, .06).to(.16, .10).to(.16, .15).to(.02, .15).to(0, .04), "metal_panel_light", z=z, tol=(0, .02, .1), min_out=(0, 0, 0))
    b.sweep(path, Profile(-.04, -.08).to(0, -.16).to(0, .04).to(-.04, .04), FR, z=z, lod=FINE, min_out=(0, 0, 0))
    for x, s in ((nx0, 1), (nx1, -1)):
        zt = lambda y: z + (76.24 - y) * k
        side = [(x, 76.24, 27.76), (x, 74.6, 27.76), (x, ny - .1, 27.76), (x, ny - .1, zt(ny - .1) + .05), (x, 76.24, z + .1)]; b.poly(side if s < 0 else side[::-1], "metal_panel_light")
    # brackets under the soffit, half-way between the windows
    B = [d for d in (10.27, 14.5, 18.73, 22.96, 27.2)]
    def bracket(x, y, rot):
        with b.at(x, y, 27.86, rot=rot, lod=MID) as p: p.box(-.625, .625, -1.15, 0, -.15, 0, FR, skip="BT"); p.frame(-.625, .625, 0, 0, 0, 0, 0, FR) if False else None; p.poly([(-.45, -.98, -.156), (-.45, -.17, -.156), (.45, -.17, -.156), (.45, -.98, -.156)], FR, tint=100, lod=FINE)
    for d in [2.0, 6.05] + B:
        for s in (-1, 1): bracket(AX + s * d, YT, 0) if 9.9 < AX + s * d < 65.8 else None; bracket(AX + s * d, 74.6, 180) if 9.9 < AX + s * d < 65.8 and d > 4 else None
    for y in (51.0, 55.1, 59.2, 63.3, 67.4, 71.5): bracket(9.35, y, -90); bracket(66.29, y, 90)
    # white stair head, skylights, mast
    b.box(59.2, 63.1, 59.2, 62.9, 29.4, 33.0, "stucco_white", skip="D"); level(b, [(59.1, 59.1), (63.2, 59.1), (63.2, 63.0), (59.1, 63.0)], 33.02, "metal_panel_light")
    for x, w in ((24.2, 3.4), (31.5, 4.0), (40.6, 2.7), (50.0, 3.4)):
        with b.at(x, 62.9, 31.5) as p: p.skylight(2.2, w, .7, mat="aluminium", glass="glass_frosted", bays=5, curb=.3)
    with b.at(AX - 1.2, 60.0, 31.5) as p: p.pipe([(0, 0, 0), (0, 0, 7.2)], .045, "aluminium", n=(6, 4, 0))
    # down pipes: slanting from the gutter to the wall, bending over the belts, straight to the ground
    for s in (-1, 1):
        for d in (9.995, 23.24):
            x = AX + s * d; g = max(b.ground(x, YL - .3), 9.7) - .1; pts = [(x, 48.0, 27.78), (x, 48.12, 27.5), (x, YT - .11, 26.42), (x, YT - .11, 23.25), (x, YL - .19, 22.98), (x, YL - .19, 22.3), (x, YL - .10, 22.05), (x, YL - .10, g)]
            b.pipe(pts, .055, FR, n=(8, 3, 0), caps=False)
            for zz in (25.6, 24.0): b.box(x - .08, x + .08, YT - .18, YT, zz, zz + .04, FR, skip="B", lod=FINE)
            for zz in (21.0, 18.8, 16.2, 13.6, 11.2): b.box(x - .08, x + .08, YL - .17, YL, zz, zz + .04, FR, skip="B", lod=FINE)
    return r


# ================================================================================================ entrance bay in the court
def sconce(p, x, z, y=0.0):
    """Large half-round metal lamp on the free piers."""
    with p.at(x, y, z, lod=MID) as q: q.revolve(Profile(.10, -.30).to(.27, -.22).to(.27, .24).to(.25, .24), FR, n=(12, 6, 0), arc=(180, 360), caps=False); t = np.radians(np.linspace(180, 360, 9)); q.poly(np.c_[np.cos(t) * .25, np.sin(t) * .25, np.full(9, .16)], "lamp_glow", lod=FINE); q.mark("light", 0, -.35, .3, light="wall")


def entrance_bay(b):
    n = b.walls([(AX - 7.822, YM), (AX - 7.822, 43.31), (AX - 6.737, 42.524), (AX + 6.737, 42.524), (AX + 7.822, 43.31), (AX + 7.822, YM)], 18.5, mat=M, closed=False, name="entrance bay"); f = n[2]; m = f.L / 2
    n.zone(-5, 10.1, MV); n.band(18.31, P.belt(.19, .07), PK, lod=MID)
    w = Window(2.274, 6.195, div_x=[0], div_z=[1.56, 3.36, 5.02], depth=.19, frame=.08, mullion=.11, mat=FR, use="lobby", floor=None) if False else Window(2.274, 6.195, div_x=[0], div_z=[1.56, 3.36, 5.02], depth=.19, frame=.08, mullion=.11, mat=FR, use="lobby")
    f.zone(10.3, 16.95, M)
    for x in (-3.45, 0, 3.45): f.put(w, m + x, 10.372, floor=9.77, room=41)
    with f.on(m) as p:
        p.box(-4.92, 4.92, -.16, 0, 10.10, 10.37, MW, skip="B", lod=ALL)                                                             # white sill slab
        for x in (-3.45, 0, 3.45): p.box(x - 1.42, x + 1.42, -.012, 0, 16.60, 16.96, MV, skip="B", lod=MID)                             # veined lintels
        p.box(-4.893, 4.893, -.05, 0, 16.97, 17.17, PK, skip="B", lod=MID); p.box(-4.893, 4.893, -.022, 0, 17.17, 18.31, MW, skip="B", lod=ALL)
        for t, h, x0, x1 in (("S", .545, 33.44, 33.78), ("CHOOL", .365, 33.98, 36.34), ("OF", .365, 36.85, 37.61), ("M", .545, 38.28, 38.93), ("EDICINE", .365, 39.13, 42.22)): p.letters(t, h, "sign_dark", x=(x0 + x1) / 2 - AX, z=17.45, y=-.027, width=x1 - x0)
    # open screen over it, one sees the sky through its grilles
    c = b.walls([(AX - 7.822, 48.0), (AX - 7.822, 43.31), (AX - 6.737, 42.524), (AX + 6.737, 42.524), (AX + 7.822, 43.31), (AX + 7.822, 48.0)], 19.69, z0=18.45, mat=M, closed=False, thick=.45, inner=M, name="screen", shadow=False, collide=False)
    def grille(p):
        for x in np.r_[np.linspace(-.9, -.45, 3), 0, np.linspace(.45, .9, 3)]: p.box(x - .014, x + .014, .20, .235, 0, .95, FR, skip="TD", lod=FINE)
        for z in (.16, .78): p.box(-1.0, 1.0, .205, .23, z - .014, z + .014, FR, skip="LR", lod=FINE)
        p.box(-1.0, -.95, .18, .25, 0, .95, FR, skip="LTD", lod=MID); p.box(.95, 1.0, .18, .25, 0, .95, FR, skip="RTD", lod=MID)
    v = Void(2.0, .95, passage=False, depth=.45, extra=grille)
    for x in (-3.47, 0, 3.47): c[2].put(v, m + x, 18.74)
    c[0].put(v, 48.0 - 45.35, 18.74); c[4].put(v, 45.35 - 43.31, 18.74)
    inner = [(AX - 7.38, 48.0), (AX - 7.38, 43.53), (AX - 6.58, 42.97), (AX + 6.58, 42.97), (AX + 7.38, 43.53), (AX + 7.38, 48.0)]
    outer = [(AX - 7.822, 48.0), (AX - 7.822, 43.31), (AX - 6.737, 42.524), (AX + 6.737, 42.524), (AX + 7.822, 43.31), (AX + 7.822, 48.0)]
    for z, mt in ((18.5, M),): level(b, [(AX - 7.822, YM), (AX - 7.822, 43.31), (AX - 6.737, 42.524), (AX + 6.737, 42.524), (AX + 7.822, 43.31), (AX + 7.822, YM)], 17.9, "slate_paving")
    for x, s in ((AX - 7.822, -1), (AX + 7.822, 1)):                                                                                   # parapet from the screen to the building
        b.box(x, x - s * .40, 48.0, YM, 17.9, 18.5, M, skip="FBD"); b.box(x, x - s * .44, 47.55, 48.0, 18.4, 19.69, M, skip="FD")
    b.extrude(ccw(outer + inner[::-1]), 19.69, 20.13, FR, bottom=True, lod=ALL)                                                       # metal lintel
    slab = [(AX - 8.17, 48.26), (AX - 8.17, 42.81), (AX - 7.122, 42.24), (AX + 7.122, 42.24), (AX + 8.17, 42.81), (AX + 8.17, 48.26), (AX + 5.9, 48.26), (AX + 5.9, 44.6), (AX - 5.9, 44.6), (AX - 5.9, 48.26)]
    b.extrude(ccw(slab), 20.13, 20.45, FR, bottom=True, lod=ALL)
    for x in (-6.35, -2.35, 1.9, 5.7): b.box(AX + x - .45, AX + x + .45, 42.33, 43.0, 20.0, 20.14, FR, skip="TB", lod=MID)
    for s in (-1, 1):
        for y in (44.2, 47.0): b.box(AX + s * 8.05, AX + s * 7.4, y - .45, y + .45, 20.0, 20.14, FR, skip="TB", lod=MID)
        with b.at(AX + s * 5.2, 48.6, 20.7) as p: p.revolve(Profile(.10, -.30).to(.27, -.22).to(.27, .24).to(.25, .24), FR, n=(12, 6, 0), arc=(180, 360), caps=False, lod=MID)
        side_entrance(b, s)


def side_entrance(b, s):
    """Free marble pier, slot window, metal canopy and the glass box with the door, left (s = -1) and right of the bay."""
    near = lambda run, d: run[0] if (d < 0) == (s > 0) else run[-1]
    w = b.walls(both(s, (7.822, 45.6), (9.2, 45.6)), 17.2, mat=FR, closed=False, name="slot window", shadow=False); f = w[0]; m = f.L / 2
    x = (AX + s * 8.424) - f.a[0]; f.zone(-5, 9.86, MV); f.zone(9.86, 10.22, MW)
    f.put(Window(1.18, 6.40, div_z=[3.33], depth=.05, frame=.05, mullion=.20, mat=FR, use="lobby"), x, 10.24, floor=9.77, room=41)
    with f.on(x) as p: p.box(-.6, .6, -.13, 0, 10.02, 10.22, MW, skip="B", lod=MID)
    p0, p1 = sorted((AX + s * 9.026, AX + s * 10.674)); q = b.walls([(p0, 44.526), (p1, 44.526), (p1, 47.35), (p0, 47.35)], 16.95, mat=MV, name="free pier"); q.band(16.94, P.band(.04, .19), PK); level(b, [(p0 - .04, 44.486), (p1 + .04, 44.486), (p1 + .04, 47.35), (p0 - .04, 47.35)], 17.13, PK)
    with q[0].on((p1 - p0) / 2 - s * .13) as p: sconce(p, 0, 12.9)
    # metal box over the pier, upper canopy
    r = sorted((AX + s * 7.82, AX + s * 10.55)); b.box(r[0], r[1], 44.85, YL, 17.13, 17.98, FR, skip="BT", lod=ALL); r = sorted((AX + s * 7.83, AX + s * 11.295)); b.box(r[0], r[1], 43.79, YL, 17.98, 18.34, FR, skip="B", lod=ALL)
    c = AX + s * 9.4; b.box(c - .6, c + .6, 43.95, 44.85, 17.84, 17.98, FR, skip="TB", lod=MID)
    # glass box
    g = b.walls(both(s, (10.674, 47.10), (14.10, 47.10), (14.10, YL)), 16.62, mat=FR, closed=False, name="glass box", shadow=False); front = g[0] if s > 0 else g[1]; side = g[1] if s > 0 else g[0]; m = front.L / 2
    front.put(Door(front.L - .02, 2.33, leaves=1, leaf=Leaf("gg", (.62,), stile=.15, kick=.24, handle="long", hand="left" if s > 0 else "right"), side=.98, side_light=Fixed(1, [.30], stile=.04, muntin=.05), frame=.06, mullion=.17, mat=FR, depth=.06, button=True, use="lobby"), m, 9.79, floor=9.77, room=42)
    front.put(Window(front.L - .02, 4.49, div_x=[-.655, .655], div_z=[1.59, 3.30], depth=.06, frame=.05, mullion=.13, mat=FR, use="lobby"), m, 12.12, floor=9.77, room=42)
    side.put(Window(side.L - .04, 6.45, div_z=[.62, 2.19, 3.93, 5.62], depth=.06, frame=.05, mullion=.09, mat=FR, use="lobby"), side.L / 2, 10.12, floor=9.77, room=42); side.zone(-5, 10.12, MW)
    r = sorted((AX + s * 10.67, AX + s * 14.16)); b.box(r[0], r[1], 47.04, YL, 16.60, 17.12, FR, skip="BT", lod=ALL); r = sorted((AX + s * 10.67, AX + s * 14.327)); b.box(r[0], r[1], 46.50, YL, 17.10, 17.36, FR, skip="B", lod=ALL)
    with b.at(AX + s * 12.36, 46.2, 9.785) as p: p.box(-1.15, 1.15, -1.75, .6, -.02, .008, "sign_dark", skip="D", lod=MID)                # dark mat
    for l in ((AX + s * 12.36, 46.75),): b.mark("light", l[0], l[1], 16.5, d=(0, 0, -1), light="canopy")


# ================================================================================================ pavilions and links
def west_pavilion(b):
    low = b.walls([(0, 55.03), (9.35, 55.03), (9.35, 69.87), (0, 69.87), (0, 69.17), (-.33, 69.17), (-.33, 55.73), (0, 55.73)], 22.63, mat=M, name="west pavilion"); f = low[5]; low.zone(-5, 9.98, MV); low.band(22.45, P.belt(.16, .06), PK)
    up = b.walls([(0, 55.6), (9.35, 55.6), (9.35, 69.5), (0, 69.5)], 26.6, z0=22.6, mat=M, name="west pavilion, top", collide=False); up.band(22.66, P.belt(.3, .10), PK, lod=MID)
    level(b, [(-.33, 55.73), (0, 55.73), (0, 55.03), (9.35, 55.03), (9.35, 69.87), (0, 69.87), (0, 69.17), (-.33, 69.17)], 22.66, PK)
    for y in (66.11, 62.46, 58.79):
        up[3].put(Window(2.05, 2.1, div_x=[0], div_z=[1.4], depth=.18, frame=.07, mat=FR, use="office", surround=(P.flat(.09, .012), PK)), 69.5 - y, 23.03)
        g = f.recess(Void(3.09, 11.3, passage=False, depth=.33), 69.17 - y, 10.0, mat=M); m = g.L / 2
        g.put(Window(2.45, 6.68, div_x=[0], div_z=[1.78, 3.48, 5.23], depth=.10, frame=.07, mullion=.10, mat=FR, use="classroom"), m, 10.02, floor=9.77)
        g.put(Panel(3.09, 1.37, PK, 0, field=(MW, 2.79, 1.07)), m, 17.10); g.put(Window(2.45, 2.31, div_x=[0], div_z=[1.51], depth=.10, frame=.07, mullion=.10, mat=FR, use="classroom"), m, 18.69, floor=17.95)
    up[0].put(Window(2.34, 2.1, div_x=[0], div_z=[1.4], depth=.18, frame=.07, mat=FR, use="office", surround=(P.flat(.09, .012), PK)), 5.17, 23.03); up[2].put(Window(2.34, 2.1, div_x=[0], div_z=[1.4], depth=.18, frame=.07, mat=FR, use="office", surround=(P.flat(.09, .012), PK)), 9.35 - 5.17, 23.03)
    cap_roof(b, [(0, 55.6), (9.35, 55.6), (9.35, 69.5), (0, 69.5)], (0, 2, 3), up)
    with b.at(0, 68.9, 0, rot=-90) as p: p.pipe([(0, -.05, 27.0), (0, -.14, 26.9), (0, -.14, 23.2), (0, -.43, 22.8), (0, -.43, max(9.0, b.ground(-.6, 68.9)) - .1)], .055, FR, n=(8, 3, 0), caps=False)


def cap_roof(b, ring, sides, up):
    """Top of the pavilions: pink moulding, set-back dark strip with small posts, thin projecting metal cap, white flat roof."""
    up.band(26.5, P.belt(.25, .08), PK, sides=sides, lod=MID); inn = [q for q in ccw(np.array(Polygon(ring).buffer(-.22, join_style="mitre").exterior.coords)[:-1])]; out = ccw(np.array(Polygon(ring).buffer(.12, join_style="mitre").exterior.coords)[:-1])
    b.extrude(inn, 26.6, 27.02, OL, top=False); level(b, ring, 26.74, PK, holes=[inn]); b.extrude(out, 27.0, 27.2, FR, holes=[ccw(np.array(Polygon(ring).buffer(-.45, join_style="mitre").exterior.coords)[:-1])], bottom=True); hole = ccw(np.array(Polygon(ring).buffer(-.45, join_style="mitre").exterior.coords)[:-1])
    level(b, hole, 26.62, "roof_membrane")
    for i in range(len(hole)): a, c = hole[i], hole[(i + 1) % len(hole)]; b.quad((*c, 26.62), (*a, 26.62), (*a, 27.02), (*c, 27.02), "metal_panel_light")
    P2 = np.array(inn)
    for i in range(len(P2)):
        a, c = P2[i], P2[(i + 1) % len(P2)]; L = np.hypot(*(c - a)); n = max(1, int(round(L / 2.35))); rot = np.degrees(np.arctan2(*(c - a)[::-1]))
        for t in np.linspace(0, 1, n + 1):
            q = a + (c - a) * t
            with b.at(q[0], q[1], 26.74, rot=rot, lod=FINE) as p: p.box(-.05, .05, -.1, .02, 0, .28, FR, skip="TDB")


def west_links(b):
    # south-west: glass link to the old wing, court side and street side
    c = b.walls([(14.34, 46.47), (14.34, YL)], 21.66, mat=FR, closed=False, name="link, court", shadow=False)[0]; rows = (11.93, 13.21, 13.82, 15.32, 16.90, 17.90, 18.67, 20.25, 20.90)
    c.zone(-5, 10.13, MV); c.zone(10.13, 10.33, MW); glazed(c, 0, c.L, 10.33, 21.63, [c.L / 2 - .08, c.L / 2 + .08], rows, (2, 5, 6, 8, 9), use="hall")
    s = b.walls([(4.9, 52.2), (4.9, 46.47)], 21.9, mat=FR, closed=False, name="link, street", shadow=False)[0]; u = lambda y: 52.2 - y
    s.zone(-5, 10.3, MV); glazed(s, 0, 4.27, 10.45, 21.87, [u(51.0), u(49.73), u(48.49)], (12.15, 13.85, 15.55, 17.1, 18.05, 18.75, 20.45, 21.05), (4, 5, 7, 8), use="hall")
    s.put(Door(1.0, 2.2, leaves=1, leaf=Leaf("gg", (.62,), stile=.13, kick=.22, handle="pull"), frame=.06, mat=FR, depth=.1, use="hall"), u(47.42), 10.45); glazed(s, 4.27, s.L, 12.65, 21.87, [], (13.85, 15.55, 17.1, 18.05, 18.75, 20.45, 21.05), (0, 3, 4, 6, 7), use="hall")
    level(b, [(4.75, 46.47), (14.45, 46.47), (14.45, YL), (9.35, YL), (9.35, 52.3), (4.75, 52.3)], 21.9, FR); level(b, [(5.1, 46.5), (14.2, 46.5), (14.2, YL), (9.35, YL), (9.35, 52.1), (5.1, 52.1)], 21.915, "roof_membrane")
    # marble pier with a lamp, glass box on it, glass strip beside the pavilion
    q = b.walls([(1.0, 52.2), (4.9, 52.2), (4.9, 53.85), (1.0, 53.85)], 18.1, mat=MV, name="south-west pier"); q.band(18.08, P.band(.04, .19), PK); level(b, [(.96, 52.16), (4.94, 52.16), (4.94, 53.89), (.96, 53.89)], 18.27, PK)
    with q[0].on(2.57) as p: sconce(p, 0, 13.3)
    g = b.walls([(1.0, 52.1), (9.35, 52.1), (9.35, 55.03), (1.0, 55.03)], 22.45, z0=18.27, mat=FR, name="south-west glass box", collide=False, shadow=False)
    glazed(g[0], 0, 4.2, 18.4, 22.35, [1.4, 2.8], (20.15, 20.9), (0, 2), cap=(.09, .28), use="hall"); glazed(g[3], 0, g[3].L, 18.4, 22.35, [1.1, 2.0], (20.15, 20.9), (0, 2), use="hall"); level(b, [(.85, 51.95), (9.35, 51.95), (9.35, 55.1), (.85, 55.1)], 22.47, FR)
    t = b.walls([(1.3, 55.03), (1.3, 53.85)], 18.3, mat=FR, closed=False, name="glass strip", shadow=False)[0]; t.zone(-5, 10.1, MV); glazed(t, .05, t.L - .02, 10.1, 18.25, [], (11.65, 13.4, 15.15, 16.7, 17.75), (4, 5), use="hall")
    # north-west entrance: two piers, glass box over them, recess with the doors
    for x0, x1, xl in ((.3, 2.5, 1.65), (7.1, 9.3, 8.66)):
        q = b.walls([(x0, 71.63), (x1, 71.63), (x1, 73.3), (x0, 73.3)], 18.1, mat=MV, name="north-west pier"); q.band(18.08, P.band(.04, .19), PK); level(b, [(x0 - .04, 71.6), (x1 + .04, 71.6), (x1 + .04, 73.34), (x0 - .04, 73.34)], 18.27, PK)
        with q[2].on(x1 - xl) as p: sconce(p, 0, 12.7)
    g = b.walls([(.3, 69.87), (9.35, 69.87), (9.35, 73.2), (.3, 73.2)], 22.45, z0=18.27, mat=FR, name="north-west glass box", collide=False, shadow=False); us = [9.05 - x for x in (1.65, 3.0, 4.35, 5.7, 7.05, 8.4)][::-1]
    glazed(g[2], 0, g[2].L, 18.4, 22.35, us, (20.15, 20.9, 21.8), (0, 2, 3), cap=(.12, .32), use="hall"); glazed(g[3], 0, g[3].L, 18.4, 22.35, [1.1, 2.2], (20.15, 20.9, 21.8), (0, 2, 3), cap=(.12, .32), use="hall"); level(b, [(.15, 69.87), (9.35, 69.87), (9.35, 73.35), (.15, 73.35)], 22.47, FR); level(b, [(.3, 69.87), (9.35, 69.87), (9.35, 73.2), (.3, 73.2)], 18.28, FR, down=True)
    r = b.walls([(9.35, 72.3), (0.0, 72.3)], 18.27, mat=FR, closed=False, name="north-west recess", shadow=False)[0]; uu = lambda x: 9.35 - x
    r.put(Door(2.3, 2.28, leaves=2, leaf=Leaf("gg", (.62,), stile=.12, kick=.22, handle="long"), frame=.06, mat=FR, depth=.08, button=True, use="lobby"), uu(4.8), 9.82, floor=9.77, room=43)
    for x0, x1 in ((2.5, 3.65), (5.95, 7.1)): r.put(Window(x1 - x0, 2.28, depth=.08, frame=.06, mat=FR, use="lobby"), uu((x0 + x1) / 2), 9.82, floor=9.77, room=43)
    r.put(Window(4.6, 1.05, div_x=[-1.15, 0, 1.15], depth=.08, frame=.06, mat=FR, use="lobby"), uu(4.8), 12.1, floor=9.77, room=43); r.put(Window(4.6, 3.5, div_x=[-1.15, 0, 1.15], div_z=[1.7], depth=.08, frame=.06, mat=FR, use="lobby"), uu(4.8), 13.2, floor=13.8, room=43)
    b.box(2.5, 7.1, 73.0, 73.25, 16.9, 17.8, FR); b.box(2.5, 7.1, 72.3, 74.3, 13.72, 13.80, FR, lod=(1, 2))
    for k in range(9): b.box(2.52, 7.08, 74.25 - .22 * k - .05, 74.25 - .22 * k, 13.72, 13.84, FR, lod=FINE)
    for x in (2.6, 4.8, 7.0): b.box(x - .04, x + .04, 72.35, 74.3, 13.84, 14.02, FR, lod=FINE)
    t = b.walls([(0.0, 71.7), (0.0, 69.87)], 18.3, mat=FR, closed=False, name="north-west glass strip", shadow=False)[0]; t.zone(-5, 10.1, MV); glazed(t, .02, t.L - .02, 10.1, 18.25, [.9], (11.65, 13.4, 15.15, 16.7, 17.75), (4, 5), use="hall")


def east_side(b):
    ring = [(68.3, 54.2), (85.9, 54.2), (85.9, 72.7), (84.0, 72.7), (84.0, 74.95), (68.3, 74.95)]
    w = b.walls(ring, 26.6, mat=M, name="east pavilion"); w.zone(-5, 14.0, M); w.band(22.42, P.belt(.18, .07), PK, lod=MID); w.band(22.66, P.belt(.21, .09), PK, lod=MID)
    top = lambda wd: Window(wd, 2.1, div_x=[0], div_z=[1.4], depth=.18, frame=.07, mat=FR, use="office", surround=(P.flat(.09, .012), PK))
    tall = Window(2.6, 5.9, div_x=[0], div_z=[1.4, 3.1, 4.6], depth=.30, frame=.07, mullion=.10, mat=FR, use="lab", sill=dict(h=.22, out=.05, ext=.1, mat=MW))
    for x0, x1 in ((71.1, 73.45), (74.7, 77.1), (80.7, 83.15)): w[0].put(top(x1 - x0), (x0 + x1) / 2 - 68.3, 23.03)
    w[0].put(tall, 82.0 - 68.3, 15.0)
    for y in (59.32, 63.85, 68.42): w[1].put(top(2.25), y - 54.2, 23.03); w[1].put(tall, y - 54.2, 15.0)
    for x in (72.9, 76.8, 80.7): w[4].put(top(2.3), 84.0 - x, 23.03)
    for x in (76.8, 80.7): w[4].put(tall, 84.0 - x, 15.0)
    cap_roof(b, ring, range(6), w)
    # glass bay in the south-east corner and the marble pier beside it
    g = b.walls([(72.2, 49.6), (79.0, 49.6), (79.0, 54.2), (72.2, 54.2)], 22.45, mat=FR, name="south-east glass bay"); us = [.95 + 1.0 * k for k in range(6)]
    g.zone(-5, 13.9, M); glazed(g[0], 0, 6.8, 14.05, 22.35, us, (14.6, 16.35, 17.0, 17.9, 18.7, 20.25, 20.8), (0, 3, 4, 7), cap=(.10, .28), use="lab"); glazed(g[1], 0, 4.6, 14.05, 22.35, [1.15, 2.3, 3.45], (14.6, 16.35, 17.0, 17.9, 18.7, 20.25, 20.8), (0, 3, 4, 7), cap=(.10, .28), use="lab")
    level(b, [(72.0, 49.4), (79.2, 49.4), (79.2, 54.2), (72.0, 54.2)], 22.47, FR)
    q = b.walls([(68.0, 50.8), (72.2, 50.8), (72.2, 54.2), (68.0, 54.2)], 22.45, mat=M, name="south-east pier"); q.band(22.42, P.band(.05, .2), PK); level(b, [(67.95, 50.75), (72.25, 50.75), (72.25, 54.2), (67.95, 54.2)], 22.62, PK)
    # link to the Physiology wing
    c = b.walls([(61.30, YL), (61.30, 46.47)], 21.66, mat=FR, closed=False, name="east link, court", shadow=False)[0]; rows = (11.93, 13.21, 13.82, 15.32, 16.90, 17.90, 18.67, 20.25, 20.90)
    c.zone(-5, 10.13, MV); c.zone(10.13, 10.33, MW); glazed(c, 0, c.L, 10.33, 21.63, [c.L / 2 - .08, c.L / 2 + .08], rows, (2, 5, 6, 8, 9), use="hall")
    s = b.walls([(70.74, 46.47), (70.74, 50.8)], 21.9, mat=FR, closed=False, name="east link, outside", shadow=False)[0]; s.zone(-5, 10.3, MV); glazed(s, 0, s.L, 10.45, 21.87, [1.1, 2.2, 3.3], (12.15, 13.85, 15.55, 17.1, 18.05, 18.75, 20.45, 21.05), (4, 5, 7, 8), use="hall")
    level(b, [(61.2, 46.47), (70.85, 46.47), (70.85, 50.8), (66.29, 50.8), (66.29, YL), (61.2, YL)], 21.9, "roof_membrane")


def north_side(b, low, mid, top):
    f, g, t = low[6], mid[6], top[14]; u = lambda x: 66.29 - x
    g.put(narrow(1.0, 1.9), u(12.6), 23.1); f.put(narrow(1.0, 5.5, div_z=[1.6, 3.4]), u(12.6), 15.3)
    tops = [s * d for s in (-1, 1) for d in (7.05, 11.28, 15.51)]
    for d in tops: g.put(TOPW, u(AX + d), 23.034)
    for h, x0 in ((top[14], nx(top[14])), (top[10], nx(top[10]))): frieze(h, [], [x0 - (AX + d) for d in tops if 0 < x0 - (AX + d) - 1 and x0 - (AX + d) + 1 < h.L])
    # two long glass bays with upright fins
    for x0, x1, step in ((19.9, 42.1, 3.5), (48.0, 57.6, 1.92)):
        w = b.walls([(x1, 74.5), (x1, 75.4), (x0, 75.4), (x0, 74.5)], 22.62, mat=FR, closed=False, name="north glass bay", collide=False, shadow=False); w.zone(-5, 14.05, M)
        L = x1 - x0; fine = 3 if step > 3 else 1; n = int(round(L / step)) * fine; us = [L * k / n for k in range(1, n)]; rows = (14.6, 16.35, 17.0, 17.9, 18.7, 20.25, 20.8, 21.5); shut = (0, 3, 4, 7, 8)
        glazed(w[1], 0, L, 14.05, 22.6, us, rows, shut, cap=(.06, .08), use="lab")
        for s in (w[0], w[2]): glazed(s, 0, s.L, 14.05, 22.6, [], rows, shut, use="lab")
        with w[1].on() as p:
            for k in range(0, n + 1, fine): x = np.clip(L * k / n, .07, L - .07); p.box(x - .07, x + .07, -.32, -.0, 14.0, 22.62, FR, skip="BTD", lod=MID)
        b.box(x0 - .1, x1 + .1, 74.6, 75.95, 22.55, 22.66, FR, skip="F")
    # projection under the gap in the roof, with the canopy of the upper entrance
    for x, s in ((34.42, 0), (40.86, 0)): pass
    level(b, [(34.3, 72.9), (41.0, 72.9), (41.0, 74.6), (34.3, 74.6)], 26.66, "roof_membrane")
    w = top[12]; w.put(Window(4.6, 1.0, div_x=[-1.15, 0, 1.15], frame=.06, mat=FR, depth=.08, use="hall"), w.L / 2, 26.8)


def nx(f): return float(f.a[0])


# ================================================================================================ terrace, steps, walls of the court
def build():
    b = Building("school-of-medicine", "School of Medicine", osm=["way/40859912"], origin=(188.26, 289.77), angle=.67, floors=FL)
    old_wings(b)
    low, mid, top = new_building(b); new_roof(b, low); entrance_bay(b); north_side(b, low, mid, top)
    west_pavilion(b); west_links(b); east_side(b)
    return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
