"""Whitehead Biomedical Research Building (Hellmuth, Obata + Kassabaum, 2001): eight storeys in cream stone, bent in two places round Michael Street, under one curved roof of red tiles with a deep dark eave; at the east
end a ground floor that is an open arcade, two storeys high, with flat-arched vaults between big square piers.

Numbers and sources: docs/buildings/centre-whitehead.md. Local frame: x along the straight middle of the south front to the east, y into the building, heights are game heights (NAVD 88 minus 280).
MEASURED: outline, roof and terrace in the raw lidar; storeys, windows, bays, belts and the whole arcade in photographs 001 to 004, 007 and 008, whose cameras are solved together (1 to 2.5 pixels), and in the architects' plans
of the ground floor and of a typical floor. GUESSED (b.note): north side, ground floor of the west end and everything below the level of the plaza there."""
import os, sys

sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from kit.mesh import prism_mesh
from _whitehead_parts import *

M = 3.048                                                                     # the module of the plan: one window
A, B, C, D, EE, F = (32.95, 35.73), (28.69, 31.46), (24.42, 27.19), (20.15, 22.92), (15.88, 18.60), (12.27, 14.30)      # sill and head of the windows, from the seventh floor down to the ground floor
SPLIT, ATTIC, HEAD, TOP = 19.24, 37.90, 40.80, 41.36                          # foot of the upper belt; ledge below the top floor; head of its windows; underside of the slab that ends the wall
CORNER = {1: (50.79, -3.93), -1: (50.63, -3.88)}                              # south corner of each wing (p, q)
MID_X = [s * (1.524 + M * k) for k in range(5) for s in (-1, 1)]
WING = {1: [21.13 + M * k for k in range(8)], -1: [21.13 + M * k for k in range(8)]}; PAIR = {1: (45.90, 48.18), -1: (45.70, 47.97)}      # single windows of a wing; the two before its corner, closer together, with grey panels between the storeys
NORTH = {0: [-10.56, -7.53, -4.49, -1.45, 1.61, 4.65], 1: [21.25, 24.33, 27.35, 30.38, 33.43, 36.08, 42.93, 45.58, 48.25], -1: [21.13, 24.20, 27.21, 30.23, 33.29, 36.36, 39.42, 42.43, 45.48, 47.78]}
BAYS = [6.368 + 6.096 * k for k in range(3)]; PIERS = [(2.552 + 6.096 * k, 4.088 + 6.096 * k) for k in range(4)]; QM = 12.464      # bays and piers of the ends, along q; their middle
ROWS = [(37.33, 40.08), (32.98, 35.68), (28.67, 31.36), (24.40, 27.10), (20.00, 22.64)]                                              # glass of the bays at the corners
KINK = [(37.32, 40.80), (32.98, 35.65), (28.71, 31.38), (24.45, 27.12), (20.18, 22.85)]                                              # and of the narrow bays at the two bends


def half(m):
    """Outline of one half of the upper storeys, from the middle of the south front round the end to the middle of the north front."""
    p, q = CORNER[m]; return [(m * 15.86, 0), (m * 15.86, -.17), (m * 19.64, -.17), (m * 19.64, (q + 19.64 * SW) / CW), E(p, q, m), E(p + .04, -1.29, m), E(55.0, -1.29, m), E(55.0, 2.552, m), E(56.53, 2.552, m), E(56.53, 22.376, m), E(55.0, 22.376, m), E(55.0, 26.21, m), E(50.84, 26.21, m), E(50.84, 29.03, m), (m * 12.2, 32.96)]


def both(e, w): return e + w[::-1]
def side(w, j, m): """Side j of the east half, or its mirror image."""; return w[j] if m > 0 else w[len(w) - 2 - j]


def sill(w, h=.20, out=.075, at=0.0):
    """Sill stone in front of the foot of a window."""
    def draw(p): p.box(-w / 2 - .02, w / 2 + .02, -out, .18, at - h, at, W, skip="BT" if at == 0 else "B", lod=FINE, bevel=0, tint=138); p.quad((-w / 2 - .02, -out, at), (w / 2 + .02, -out, at), (w / 2 + .02, .18, at + .012), (-w / 2 - .02, .18, at + .012), W, lod=FINE, tint=134)
    return draw


def windows():
    k = dict(frame=.07, mat=FR, depth=.20, muntin=.032); g = lambda c, r: Fixed(c, r, 0)
    two = lambda lo, hi: Window(1.372, hi[1] - lo[0], g(2, 4), div_z=[lo[1] - lo[0] + .03, hi[0] - lo[0] - .10], lights={(0, 1): Flush(BAY)}, mullion=.12, extra=lambda p: (sill(1.372)(p), sill(1.372, at=hi[0] - lo[0] - .02)(p)), **k)
    return dict(one=Window(1.372, 2.77, g(2, 4), extra=sill(1.372), **k), low=Window(1.372, 2.03, g(2, 3), extra=None, **k), ab=two(B, A), cd=two(D, C), attic=Window(2.2, HEAD - ATTIC - .04, g(3, 3), div_z=[2.22], lights={(0, 1): Solid(DARK)}, mullion=.10, lod2=False, **k),
                far=Window(1.372, 2.77, g(2, 3), **k), low_n=Window(1.372, 2.0, g(2, 2), **k), short=Window(1.372, 1.38, g(2, 1), lod2=False, **k), back=Window(2.2, 2.86, g(3, 2), div_z=[2.22], lights={(0, 1): Solid(DARK)}, mullion=.10, lod2=False, **k), slim=Window(1.18, 2.86, g(2, 3), div_z=[2.22], lights={(0, 1): Solid(DARK)}, mullion=.10, lod2=False, **k))


def strip(f, us, w, z0, z1):
    """Far stage: a whole row of windows as one band of glass."""
    with f.on(lod=FAR) as p: a, c = min(us) - w / 2, max(us) + w / 2; p.quad((a, -.12, z0), (c, -.12, z0), (c, -.12, z1), (a, -.12, z1), "glass_window", tint=10)


class Joined(list):
    """Sides of several runs of wall under the numbers of the closed outline which they make together."""
    def band(self, z, profile, mat, sides, **k):
        q = [self[i] if isinstance(i, int) else i for i in sides]
        for run in {id(f.run): f.run for f in q}.values(): run.band(z, profile, mat, sides=sorted((f for f in q if f.run is run), key=lambda f: f.i), **k)


def bay_joints(f, rows, us, top):
    """Joints of the panels between the windows of a bay: one along the middle, uprights at us."""
    z = sorted(rows); gaps = [(a[1], b[0]) for a, b in zip(z[:-1], z[1:])]
    with f.on() as p: lines(p, [((0, 0, (a + c) / 2), (f.L, 0, (a + c) / 2)) for a, c in gaps] + [((u, 0, a + .03), (u, 0, c - .08)) for a, c in gaps for u in us] + [((u, 0, z[-1][1] + .03), (u, 0, top)) for u in us], (0, -1, 0), w=.026)


def column(w, cols, rows, *, depth=.10, panes=4, mat=BAY, head=0.0):
    """Glazed bay as one opening over several storeys: glass at the heights `rows` (from the top down), closed panels between them."""
    r = rows[::-1]; z0 = r[0][0]; dz = [q for a, b in zip(r[:-1], r[1:]) for q in (a[1] - z0 + .03, b[0] - z0 - .03)]; n = 2 * len(r) - 1; dz += [r[-1][1] - z0 - head] if head else []
    def ledge(p):
        for lo, hi in r: p.box(-w / 2, w / 2, -.05, depth, lo - z0 - .07, lo - z0 + .008, W, skip="BLR", lod=FINE, bevel=0, tint=138)
    return Window(w, r[-1][1] - z0, Fixed(cols, panes, 0), div_z=dz, lights={**{(0, j): Flush(mat) for j in range(1, n, 2)}, **({(0, n): Solid(DARK)} if head else {})}, frame=.06, mullion=.10, mat=FR, depth=depth, muntin=.032, extra=ledge, lod2=False)


# ---------------------------------------------------------------------------------------------- profiles
T1 = (0.0, .09, .15)                                                           # how far the simplified mouldings of the middle stage may stray: whoever sees it is eighty metres away
BELT1 = Profile().by(.05).by(0, .32).by(.05).by(0, .28).by(.05).by(0, .18).to(0, .80)                      # three courses, each a little further out, under the windows of the fourth floor
BELT2 = Profile().by(.05).by(0, .22).to(0, .27)
LEDGE = Profile().by(.05).by(0, .42).by(-.03).by(0, .05).by(.06).by(0, .56).to(-.30, 1.12)      # below the top floor: two courses with a deep joint between them, its top is the sill
CORNICE = Profile().by(.06).by(0, .18).by(.07).by(0, .10).by(.10).by(0, .26).by(.04).by(0, .08).to(-.05, .62)      # over the piers of the ends
SLAB = Profile().by(.20).by(0, .16).to(-.14, .22)                                                         # thin slab round the whole house over the top floor (straightened pieces of 004 and 007: underside 41.36, edge up to 41.53, 0.2 m wide)
COPING = Profile().by(.04).by(0, .16).to(-.54, .20)                                                        # on the parapet, which stands 0.12 m behind the wall (007 does not show it over the slab; lidar: 42.12)
CAP = Profile().by(.05).by(0, .22).by(-.02).by(0, .05).by(.07).by(0, .15).by(.02).by(0, .03)                # two low courses over the arcade
COPE = Profile().by(.30).by(0, .13).to(.0, .20)                                                            # and the grey stone on top of them


def joints(f, zs, us=(), v=None, skip=(), w=.022, lod=FINE):
    """Joints on a wall: along it at the heights zs, broken by its openings, and upright at the places us between the heights v."""
    S = []; op = [(o["u"] - o["op"].w / 2 - .02, o["u"] + o["op"].w / 2 + .02, o["v"] - .22, o["v"] + o["op"].h) for o in f.ops] + list(skip)
    for z in zs:
        c = sorted((a, b) for a, b, lo, hi in op if lo < z < hi); u = 0.0
        for a, b in c + [(f.L, f.L)]:
            if a - u > .05: S.append(((u, 0, z), (min(a, f.L), 0, z)))
            u = max(u, b)
    for u in us:
        if not 0 < u < f.L: continue
        cuts = sorted((lo, hi) for a, b, lo, hi in op if a < u < b and hi > v[0] and lo < v[1]); z = v[0]
        for lo, hi in cuts + [(v[1], v[1])]:
            if lo - z > .05: S.append(((u, 0, z), (u, 0, lo)))
            z = max(z, hi)
    with f.on() as p: lines(p, S, (0, -1, 0), w=w, lod=lod)


# ---------------------------------------------------------------------------------------------- the walls
def lower(b, win):
    """Ground floor and fifth storey from below, up to the belt; at the east end only the wall behind the arcade."""
    e = half(1)[:5] + [E(50.84, -1.40), E(50.84, 26.0)] + half(1)[13:]; ring = both(e, half(-1)); n = len(ring); f0 = lambda i: float(np.nanmin(b.ground_along(ring[i], ring[(i + 1) % n]))) - .45
    ends = {n - 2 - k for k in range(5, 12)}; walk_ = {0, 1, 2, 3, n - 1, n - 2, n - 3, n - 4, n - 5}; z0 = [10.8 if i in walk_ or i in (4, 5) else f0(i) for i in range(n)]
    w = b.walls(ring, [18.55 if i in ends else SPLIT for i in range(n)], z0, W, name="lower", shadow=False); w[5].skip = True
    south = [w[n - 1], w[3], w[n - 5]]
    for f, m in ((south[0], 0), (south[1], 1), (south[2], -1)):
        us = [f.u_of(x, 0) for x in MID_X] if m == 0 else [f.u_of(*E(p, CORNER[m][1], m)) for p in WING[m] + list(PAIR[m])]
        f.row(win["one"], EE[0] - .02, us, use="lab"); f.row(win["low"], F[0], us, use="office"); f.zone(10.0, 12.06, BASE, GT)
        col = np.arange(f.L / 2 % (M / 4), f.L, M / 4) if m == 0 else [f.u_of(*E(19.61 + M / 4 * k, CORNER[m][1], m)) for k in range(41)]
        f.zone(15.68, SPLIT, PLAIN, 165); joints(f, [12.59, 13.29, 14.00, 14.71], sorted(col), (12.30, 15.41)); joints(f, [18.60]); joints(f, [11.68], w=.014)
    foot = Profile().by(.05).by(0, .16).to(0, .21); w.band(12.06, foot, W, sides=[*south, 0, 1, 2, n - 2, n - 3, n - 4], tint=136, lod=FINE); w.band(15.41, BELT2, W, sides=[0, 1, 2, 3, 4, n - 5, n - 4, n - 3, n - 2, n - 1, n - 6], tint=136, lod=FINE)
    for m in (1, -1):                                                         # narrow bays at the bends, ground floor and fifth storey
        f, g = side(w, 1, m), side(w, 2, m)
        for f_, items in ((f, ((16.625, 1.35, 2), (18.45, 1.90, 3))), (g, ((None, .80, 2),))):
            for x, wd, c in items:
                u = f_.u_of(m * x, 0) if x else f_.L / 2 + (-.04 * m if m > 0 else .04)
                for (lo, hi), r in (((15.91, 18.58), 4), ((12.35, 14.30), 3)): f_.put(Window(wd, hi - lo, Fixed(c, r, 0), frame=.06, mat=FR, depth=.10, muntin=.032, lod2=x is not None and wd > 1.5), u, lo, use="office")
            f_.zone(12.27, 15.41, BAY); f_.zone(15.68, 19.24, BAY); f_.zone(10.0, 12.06, BASE, GT)
    # corner strips of the wings: rusticated down to a granite foot as high as that of the piers
    for m in (1, -1):
        f, g = side(w, 3, m), side(w, 4, m); L = f.L
        for h, u0, u1 in ((f, *sorted((f.u_of(*E(49.02, CORNER[m][1], m)), L if m > 0 else 0))), (g, 0, g.L)):
            with h.on() as p: p.box(u0, u1, -.07, 0, 10.8, 12.70, BASE, skip="BD", lod=MID, bevel=0, tint=GT); p.quad((u0, -.07, 12.70), (u1, -.07, 12.70), (u1, -.004, 12.83), (u0, -.004, 12.83), W, lod=MID); lines(p, [((u0, -.07, 11.99), (u1, -.07, 11.99))], (0, -1, 0), w=.014)
        joints(g, [13.29, 14.00, 14.71, 15.87, 16.51, 17.20, 17.89, 18.59], [g.L / 2], (12.83, SPLIT)); us = [f.u_of(*E(x, CORNER[m][1], m)) for x in (48.95, 50.79 if m > 0 else 50.63)]; mid = f.u_of(*E(50.05, CORNER[m][1], m))
        with f.on() as p: lines(p, [((us[0], 0, z), (us[1], 0, z)) for z in (13.29, 14.00, 14.71, 15.87, 16.51, 17.20, 17.89, 18.59)] + [((mid, 0, 12.83), (mid, 0, SPLIT))], (0, -1, 0))
    # north side: the windows above the low roofs stand higher than in the south (returns of the lidar on their sills), two of them above the goods lifts higher still; below the wall is closed
    for f, m in ((w[7], 1), (w[8], 0), (w[9], -1)):
        us = [f.u_of(x, 32.96) if m == 0 else f.u_of(*E(x, 29.03, m)) for x in NORTH[m]]; k = 0 if m else 2; f.row(win["low_n"], 16.60, us[k:], use="lab")
        if k: f.row(win["short"], 17.22, us[:k], use="lab")
    west_end(b, w, n); return w


def west_end(b, w, n):
    """The west end stands on lower ground: between the same piers as in the east there are walls with windows."""
    f = side(w, 8, -1); u = lambda q: f.u_of(*E(56.53, q, -1)); base = 11.20
    for c in BAYS:
        r = f.recess(Void(4.56, 6.0, passage=False, depth=.60), u(c), 12.20); r.put(Window(4.40, 5.0, Fixed(2, 2, 0), div_x=[-1.45, 0, 1.45], div_z=[1.7, 3.4], frame=.07, mullion=.12, mat=FR, muntin=.032, depth=.06), r.L / 2, 12.80, use="lab")
    cs = [.768 * k + .384 for k in range(27)]
    for j in (5, 6, 7, 8, 9, 10, 11): g = side(w, j, -1); g.zone(-5, 12.20, BASE, GT); joints(g, [12.83 + .716 * k for k in range(8)], [x for x in ((g.L / 2,) if g.L < 5 else [u(np.mean(q)) for q in PIERS])], (12.20, 18.55))
    for z in (7.4, 8.7, 10.0, 11.2): joints(f, [z], w=.016)
    b.note("Whitehead Building: ground floor of the west end after the plan alone (windows between the piers); the wall below the level of the plaza there is plain granite.")


def upper(b, win):
    ring = both(half(1), half(-1)); n = len(ring); mir = lambda s: s | {n - 2 - k for k in s}; end = mir({5, 6, 7, 8, 9, 10, 11}); kink = mir({0, 1, 2}); cap = mir({5, 6, 10, 11})
    z1 = [TOP if i in kink else 40.72 if i in cap else 37.21 if i in end else 36.78 for i in range(n)]; z0 = [18.55 if i in end else SPLIT for i in range(n)]; S = [*range(16, n), *range(13)]; N = [13, 14, 15]; w = Joined([None] * n); main = [i for i in range(n) if i not in end and i not in kink]
    for J, name in ((S, "upper"), (N, "upper north")):
        v = b.walls([ring[i] for i in J] + [ring[(J[-1] + 1) % n]], [z1[i] for i in J], [z0[i] for i in J], PLAIN, closed=False, name=name, shadow=False, thrift=J is N, tint=165)
        for i, f in zip(J, v): w[i] = f
    q = [E(50.8, -3.9, -1), (-19.6, .9), (19.6, .9), E(50.8, -3.9), E(50.8, 29.0), (12.2, 32.96), (-12.2, 32.96), E(50.8, 29.0, -1)]; b.shadow(*prism_mesh(np.array(q), 5.0, 41.6))      # simple solid for the shadow
    for f, m in ((w[n - 1], 0), (side(w, 3, 1), 1), (side(w, 3, -1), -1)):
        us = [f.u_of(x, 0) for x in MID_X] if m == 0 else [f.u_of(*E(p, CORNER[m][1], m)) for p in WING[m]]
        for (lo, hi), use in ((A, "lab"), (B, "lab"), (C, "lab"), (D, "lab")): f.row(win["one"], lo - .02, us, use=use)
        if m:
            for p in PAIR[m]: u = f.u_of(*E(p, CORNER[m][1], m)); f.put(win["ab"], u, B[0], use="office"); f.put(win["cd"], u, D[0], use="office")
        cols = [x + d for x in (0, 6.096, -6.096, 12.192, -12.192) for d in (-.225, .225)] if m == 0 else [19.61 + 6.096 * k + d for k in range(1, 5) for d in (-.225, .225)] + [50.05]
        joints(f, [23.59, 27.85, 32.09], [f.u_of(x, 0) if m == 0 else f.u_of(*E(x, CORNER[m][1], m)) for x in cols], (20.04, 36.78)); fine = [u for u in ([f.u_of(M / 4 * k, 0) for k in range(-22, 23)] if m == 0 else [f.u_of(*E(19.61 + M / 4 * k, CORNER[m][1], m)) for k in range(-2, 42)]) if .06 < u < f.L - .06]
        with f.on() as p: lines(p, [((x, y, z0_), (x, y, z1_)) for x in fine for y, z0_, z1_ in ((-.05, 36.80, 37.20), (-.08, 37.26, 37.80))], (0, -1, 0), w=.018); lines(p, [((0, -.08, 37.71), (f.L, -.08, 37.71))], (0, -1, 0), w=.028)      # both courses, and the shadow under the sill that runs along their top
    for m in (1, -1): g = side(w, 4, m); joints(g, [23.59, 27.85, 32.09, 36.45], [.68 if m > 0 else g.L - .68], (20.04, 36.78))      # end of the wing beside the glazed corner
    for f, m in ((w[13], 1), (w[14], 0), (w[15], -1)):                        # north side
        us = [f.u_of(x, 32.96) if m == 0 else f.u_of(*E(x, 29.03, m)) for x in NORTH[m]]
        for lo, hi in (A, B, C, D): f.row(win["far"], lo - .02, us, use="lab")
        joints(f, [23.59, 27.85, 32.09])
    for i in range(n):
        if i in main: w[i].zone(36.78, ATTIC, BAY, 128)
        elif i in end: w[i].zone(18.5, 19.95, W, 128)
    w.band(SPLIT, BELT1, W, sides=[i for i in range(n) if i not in end], tint=136, tol=T1); w.band(36.78, LEDGE, BAY, sides=main, tint=122, tol=T1)
    for i in [i for i in main if i not in N]:                                 # the dark lines of both belts
        f = w[i]
        with f.on() as p: lines(p, [((0, 0, 36.765), (f.L, 0, 36.765)), ((0, -.05, 19.545), (f.L, -.05, 19.545)), ((0, -.10, 19.825), (f.L, -.10, 19.825)), ((0, 0, 19.225), (f.L, 0, 19.225))], (0, -1, 0), w=.03); lines(p, [((0, -.02, 37.225), (f.L, -.02, 37.225))], (0, -1, 0), w=.05)
    kinks(b, w); corners(b, w); ends(b, w); return w


def kinks(b, w):
    """Narrow glazed bays where the front bends."""
    n = len(w); a, c, e = (column(x, k, KINK, head=.64) for x, k in ((1.35, 2), (1.90, 3), (.80, 2)))
    for m in (1, -1):
        f, g, h = side(w, 1, m), side(w, 2, m), side(w, 0, m)
        for q in (f, g, h): q.zone(20.04, TOP, BAY, PT)
        bay_joints(f, KINK, [f.u_of(m * x, 0) for x in (16.625, 17.5, 18.13, 18.77)], TOP); bay_joints(g, KINK, [g.L / 2], TOP); w.band(TOP + .01, SLAB, BAY, sides=[h, f, g] if m > 0 else [g, f, h], tint=122, lod=MID)
        for op, x in ((a, 16.625), (c, 18.45)): f.put(op, f.u_of(m * x, 0), KINK[-1][0], use="office")
        g.put(e, g.L / 2 + (-.04 if m > 0 else .04), KINK[-1][0], use="office")
        for lo, hi in KINK:
            with f.on(lod=FAR) as p: u0, u1 = sorted((f.u_of(m * 15.98, 0), f.u_of(m * 19.38, 0))); p.quad((u0, -.12, lo), (u1, -.12, lo), (u1, -.12, hi), (u0, -.12, hi), "glass_window", tint=10)


def corners(b, w):
    """Glazed bays at the four corners of the ends."""
    wide, slim = column(2.0, 3, ROWS), column(1.0, 2, ROWS); sl2, wd2 = column(.94, 2, ROWS), column(2.03, 3, ROWS)
    for m in (1, -1):
        for j, items in ((5, ((wide, 52.3), (slim, 54.12))), (11, ((wide, 52.3), (slim, 54.12))), (6, ((sl2, -.53), (wd2, 1.385))), (10, ((sl2, 2 * QM + .53), (wd2, 2 * QM - 1.385)))):
            f = side(w, j, m); f.zone(19.90, 41.0, BAY, PT)
            for op, k in items: q = E(k, -1.29 if j == 5 else 26.21, m) if j in (5, 11) else E(55.0, k, m); f.put(op, f.u_of(*q), ROWS[-1][0], use="office")
            us = [f.u_of(*(E(k, -1.29 if j == 5 else 26.21, m) if j in (5, 11) else E(55.0, k, m))) for _, k in items]; a, c = min(u - op.w / 2 for u, (op, _) in zip(us, items)), max(u + op.w / 2 for u, (op, _) in zip(us, items))
            at = lambda k: f.u_of(*(E(k, -1.29 if j == 5 else 26.21, m) if j in (5, 11) else E(55.0, k, m))); fl = lambda k: k if j != 10 else 2 * QM - k
            bay_joints(f, ROWS, [at(k) for k in ((51.3, 51.97, 52.63, 53.46, 54.12) if j in (5, 11) else map(fl, (-.53, .155, 1.05, 1.72)))], 40.62)
            with f.on(lod=FINE) as p:                                          # light posts between the two windows and at the corner
                for k0, k1 in ((53.33, 53.59), (54.65, 55.012)) if j in (5, 11) else ((fl(-.03), fl(.34)), (fl(-1.302), fl(-1.03))):
                    u0, u1 = sorted((at(k0), at(k1)))
                    for lo, hi in ROWS: p.quad((u0, -.012, lo), (u1, -.012, lo), (u1, -.012, hi), (u0, -.012, hi), FR)
            for lo, hi in ROWS:
                with f.on(lod=FAR) as p: p.quad((a, -.12, lo), (c, -.12, lo), (c, -.12, hi), (a, -.12, hi), "glass_window", tint=10)
            f.run.band(40.62, Profile().by(.05).by(0, .16).to(-.2, .18), W, sides=[f], tint=112)
        with wing(b, m) as g:
            for q0, q1 in ((-1.20, 2.55), (22.38, 26.12)): g.quad((50.8, q0, 40.68), (54.9, q0, 40.68), (54.9, q1, 40.68), (50.8, q1, 40.68), MEM, tint=45)
            for y, s in ((-1.09, 1), (26.01, -1)): face(g, [(50.8, y, 40.68), (54.8, y, 40.68), (54.8, y, 40.80), (50.8, y, 40.80)], BAY, (0, s, 0), lod=MID); q0, q1 = sorted((y, y + s * 3.6)); face(g, [(54.8, q0, 40.68), (54.8, q1, 40.68), (54.8, q1, 40.80), (54.8, q0, 40.80)], BAY, (-1, 0, 0), lod=MID)      # inner side of the parapet


def ends(b, w):
    """The four piers of an end above the ground floor and the three glazed bays between them."""
    storeys = [(32.93, 35.65), (28.66, 31.38), (24.40, 27.12), (20.13, 22.85)]; glass = Window(4.50, 2.72, Fixed(2, 4, 0), div_x=[-1.47, 0, 1.47], frame=.07, mullion=.13, mat=FR, muntin=.032, depth=.06)
    glass.lights = {(0, 0): Fixed(1, 4, 0), (3, 0): Fixed(1, 4, 0)}; glass.div_x = [-1.47, 0, 1.47]
    for m in (1, -1):
        f = side(w, 8, m); u = lambda q: f.u_of(*E(56.53, q, m))
        for c in BAYS:
            r = f.recess(Void(4.56, 15.90, passage=False, depth=.62), u(c), 19.90, mat=BAY)
            for lo, hi in storeys: r.put(glass, r.L / 2, lo, use="lab")
            with r.on() as p:
                a = r.L / 2 - 2.28; e = r.L / 2 + 2.28
                p.box(a, e, -.16, 0, 27.95, 28.62, W, skip="BLR", lod=MID, bevel=0, tint=128); p.box(a, e, -.10, 0, 27.16, 27.95, W, skip="BLRT", lod=MID, bevel=0, tint=124); lines(p, [((a, -.10, 27.55), (e, -.10, 27.55))], (0, -1, 0))      # lighter panel between the third and the fourth row from below
                for z in (23.62, 32.15): lines(p, [((a, 0, z), (e, 0, z))], (0, -1, 0))
                for z in (32.86, 24.33, 20.06): p.box(a, e, -.08, .02, z - .10, z + .03, W, skip="BLR", lod=FINE, bevel=0, tint=138)
        for q0, q1 in PIERS: joints_at(f, sorted((u(q0), u(q1))), [20.70 + .716 * k for k in range(22)], (19.95, 35.80))
        for j in (7, 9): g = side(w, j, m); g.zone(19.9, 37.21, W, 122); joints(g, [20.70 + .716 * k for k in range(22)], [g.L / 2], (19.95, 36.3))
        f.zone(19.9, 37.21, W, 122); sides = [side(w, j, m) for j in ((7, 8, 9) if m > 0 else (9, 8, 7))]
        w.band(36.34, Profile().by(.05).by(0, .33).by(-.02).by(0, .04).by(.06).by(0, .30).by(.04).by(0, .20).to(-.32, .87), W, sides=sides, tint=120, across=True, tol=T1)
        # belt over the ground floor: a tall course in the face of the wall, two low ones stepping out, a weathered cap
        low = [side(w, j, m) for j in ((5, 6, 7, 8, 9, 10, 11) if m > 0 else (11, 10, 9, 8, 7, 6, 5))]; w.band(19.25, CAP, W, sides=low, tint=134, across=True, tol=T1); w.band(19.70, COPE, W, sides=low, tint=104, across=True, lod=MID)
        for g in low: k = max(1, round(g.L / .768)); joints(g, [18.56], [g.L * i / k for i in range(1, k)], (18.55, 19.25))
        for g in low:
            k = max(1, round(g.L / .768))
            with g.on() as p: lines(p, [((-.03, -.03, 19.495), (g.L + .03, -.03, 19.495))], (0, -1, 0), w=.05); lines(p, [((0, 0, 19.235), (g.L, 0, 19.235)), ((-.10, -.10, 19.655), (g.L + .10, -.10, 19.655))], (0, -1, 0), w=.028)
            if m < 0: continue                                                # nobody comes near this belt in the west
            with g.on() as p: lines(p, [((g.L * i / k, y, z0), (g.L * i / k, y, z1)) for i in range(1, k) for y, z0, z1 in ((-.05, 19.26, 19.46), (-.10, 19.53, 19.68), (-.30, 19.71, 19.82))], (0, -1, 0), w=.02)


def joints_at(f, u, zs, v):
    """Joints of one pier in a longer wall: courses between u[0] and u[1] and one upright line in its middle."""
    with f.on() as p: c = (u[0] + u[1]) / 2; lines(p, [((u[0], 0, z), (u[1], 0, z)) for z in zs] + [((c, 0, v[0]), (c, 0, v[1]))], (0, -1, 0))


# ---------------------------------------------------------------------------------------------- top floor
def attic(b, win):
    """Top floor behind the ledge, flush with the walls below (window heads and corner in photographs 004 and 007): one large window over every second module, piers of small blocks between them, a plain frieze of blocks a quarter of the
    module long, a thin projecting slab. In the ends and in the north a parapet stands on it; in the south it is lost in the dark under the eave."""
    q = {m: CORNER[m][1] for m in (1, -1)}; pe = {m: CORNER[m][0] + .01 for m in (1, -1)}; x0 = lambda m: -q[m] / SW * m
    e = lambda m: [(x0(m), 0), E(44.12, q[m], m), E(pe[m], q[m], m), E(pe[m], 2.7, m), E(pe[m], 22.2, m), E(pe[m], 29.03, m), (m * 12.2, 32.96)]; ring = both(e(1), e(-1))
    # sides: 0 east wing before p 44.12, 1 its outer end (only a parapet high: the space under the raking end is open), 2 to 4 the end (no parapet between the arms of its cap: the low roof runs on up to the cap), 5 north of the east wing, 6 middle north, 7..12 west, 13 middle south
    tops = [43.15] + [TOP + .12] * 11 + [43.15, 43.15]; w = b.walls(ring, tops, ATTIC - .10, BAY, name="attic", shadow=False); w[3].skip = w[9].skip = True
    for i in (0, 12, 13): w[i].zone(TOP + .16, 44.2, DARK)
    for i, m in ((13, 0), (0, 1), (1, 1), (12, -1), (11, -1)):
        f = w[i]; c = [f.u_of(x, 0) for x in MID_X] if m == 0 else [f.u_of(*E(p, q[m], m)) for p in WING[m] + [45.518, 48.566]]; us = sorted(u for u in c if 1.12 < u < f.L - 1.12)
        f.row(win["attic"], ATTIC + .04, us, use="office"); strip(f, us, 2.2, 38.0, 40.2); ed = [0] + [x for a in us for x in (a - 1.1, a + 1.1)] + [f.L]; S = []
        for a, c_ in zip(ed[0::2], ed[1::2]):
            if not .2 < c_ - a < 2.2: continue
            mid = (a + c_) / 2
            if i == 1 and c_ == f.L: c_ -= .37; mid = a + .424; S.append(((c_, 0, ATTIC), (c_, 0, HEAD)))      # the last pier ends before the post at the corner
            if i == 11 and a == 0: a = .37; mid = c_ - .424; S.append(((a, 0, ATTIC), (a, 0, HEAD)))
            S += [((a, 0, z), (c_, 0, z)) for z in (38.62, 39.34, 40.06)] + [((mid, 0, ATTIC), (mid, 0, HEAD))]
        with f.on() as p: lines(p, S, (0, -1, 0), w=.03)
        frieze(f, [f.u_of(M / 4 * k, 0) for k in range(-22, 23)] if m == 0 else [f.u_of(*E(19.61 + M / 4 * k, q[m], m)) for k in range(-4, 41)])
    for i, m in ((5, 1), (6, 0), (7, -1)): f = w[i]; u = [u for u in ([f.u_of(x, 32.96) if m == 0 else f.u_of(*E(x, 29.03, m)) for x in NORTH[m]]) if 1.2 < u < f.L - 1.2]; f.row(win["back"], ATTIC + .04, u, use="office"); strip(f, u, 2.2, 38.3, 39.9); frieze(f, ())
    for i, m in ((2, 1), (10, -1)):                                           # short return beside the glazed corner: a jointed pier, one narrow window
        f = w[i]; at = lambda t: f.u_of(*E(pe[m], q[m] + t, m)); f.put(win["slim"], at(1.48), ATTIC + .04, use="office"); frieze(f, [at(M / 4 * k) for k in range(1, 9)])
        with f.on() as p: lines(p, [((at(.13), 0, z), (at(.88), 0, z)) for z in (38.62, 39.34, 40.06)] + [((at(t), 0, ATTIC), (at(t), 0, HEAD)) for t in (.13, .51)], (0, -1, 0), w=.03)
    w.band(TOP, SLAB, BAY, sides=[8, 10, 11, 12, 13, 0, 1, 2, 4, 5, 6, 7], tint=122, lod=MID)
    for l, n in ((0, 8), (1, 4)):                                             # the dark wall goes on up to the tiles, whose foot is a curve
        for P, Q in (((x0(-1), 0), (x0(1), 0)), ((x0(1), 0), E(PE[1], q[1])), (E(PE[-1], q[-1], -1), (x0(-1), 0))): L_ = np.linspace(P, Q, n + 1); sheet(b, np.array([[(x, y, 43.1), (x, y, zr(off_front(x, y)) - .12)] for x, y in L_]), DARK, (0, -1, 0), lod=(l,))
    s_ = .12; pp = lambda m: [E(44.12, q[m] + s_, m), E(pe[m] - s_, q[m] + s_, m), E(pe[m] - s_, 2.7, m)]; pn = lambda m: [E(pe[m] - s_, 22.2, m), E(pe[m] - s_, 29.03 - s_, m), (m * 12.17, 32.96 - s_)]      # the parapet
    for P, name in ((pp(1), 1), (pp(-1)[::-1], -1), (pn(1) + pn(-1)[::-1], 0)):
        v = b.walls(P, {0: 42.0, 1: [42.32, 42.0], -1: [42.0, 42.32]}[name], TOP - .36, BAY, closed=False, name=f"parapet{name}", collide=False, shadow=False); v.band(41.92, COPING, W, sides=[f for i, f in enumerate(v) if name == 0 or i == (1 if name > 0 else 0)], tint=120)
        if name: v[0 if name > 0 else 1].zone(40.9, 42.4, DARK)
    for m in (1, -1):                                                         # inner side of the parapet; the post at the corner
        with wing(b, m) as g:
            i_ = pe[m] - .65
            for q0, q1 in ((q[m] + .65, 2.36), (22.57, 28.38)): face(g, [(i_, q0, 41.3), (i_, q1, 41.3), (i_, q1, 42.1), (i_, q0, 42.1)], W, (-1, 0, 0))
            face(g, [(19.9, 28.38, 41.3), (i_, 28.38, 41.3), (i_, 28.38, 42.1), (19.9, 28.38, 42.1)], W, (0, -1, 0))
            face(g, [(PE[m], q[m] + .65, 41.3), (i_, q[m] + .65, 41.3), (i_, q[m] + .65, 42.32), (PE[m], q[m] + .65, 42.32)], W, (0, 1, 0), tint=60); g.quad((PE[m] - .7, q[m] + .12, 42.32), (pe[m] - .12, q[m] + .12, 42.32), (pe[m] - .12, q[m] + .65, 42.32), (PE[m] - .7, q[m] + .65, 42.32), W, lod=MID, tint=60)
            g.box(pe[m] - .33, pe[m] + .03, q[m] - .03, q[m] + .09, 37.80, HEAD, W, skip="TD", lod=MID, bevel=0, tint=132)
    face(b, [(-12.5, 32.31, 41.3), (12.5, 32.31, 41.3), (12.5, 32.31, 42.1), (-12.5, 32.31, 42.1)], W, (0, -1, 0))
    # low roof round the storey of the machines (lidar: 41.60 at the foot of that storey, 41.35 at the parapets)
    out = lambda m: [(*E(p, y, m), z) for p, y, z in ((50.45, -3.6, 41.37), (50.45, 3.0, 41.37), (52.97, 3.0, 41.33), (52.97, 22.0, 41.33), (50.45, 22.0, 41.37), (50.45, 28.7, 41.37))]; foot = lambda m: [(m * 26.4, 30.0, 41.6), (m * 26.4, 27.1, 41.6), (px(27.1, m) - m * .06, 27.1, 41.6), (*E(PE[m] - .06, -3.6, m), 41.6)]
    b.poly(np.array(out(1) + [(12.1, 32.6, 41.37), (-12.1, 32.6, 41.37)] + out(-1)[::-1] + foot(-1)[::-1] + foot(1)), MEM, tint=80)
    # ends over the piers
    for m in (1, -1):
        P = [E(50.6, 2.60, m), E(56.20, 2.60, m), E(56.20, 22.33, m), E(50.6, 22.33, m)]; P = P if m > 0 else P[::-1]; v = b.walls(P, 41.92, 37.19, BAY, closed=False, name=f"cap{m}", tint=134, collide=False); f = v[1]
        u = sorted(f.u_of(*E(56.20, QM + s_ * (1.524 + M * k), m)) for k in range(3) for s_ in (-1, 1)); f.row(win["attic"], 37.27, u, use="office"); strip(f, u, 2.2, 37.4, 39.5); v.band(40.74, CORNICE.scaled(.8, 1.05), W, tint=116, tol=T1)
        ed = [0] + [x for o in sorted(f.ops, key=lambda o: o["u"]) for x in (o["u"] - 1.1, o["u"] + 1.1)] + [f.L]
        with f.on() as p: lines(p, [((a, 0, z), (c_, 0, z)) for a, c_ in zip(ed[0::2], ed[1::2]) for z in (37.98, 38.70, 39.42, 40.14)] + [(((a + c_) / 2, 0, 37.2), ((a + c_) / 2, 0, 40.7)) for a, c_ in zip(ed[0::2], ed[1::2])], (0, -1, 0), w=.03)
        end_cap(b, m)
    return w


def frieze(f, us):
    """Blocks between the heads of the top windows and the slab: one level joint, uprights at the places us."""
    with f.on() as p: lines(p, [((0, 0, HEAD + .012), (f.L, 0, HEAD + .012))] + [((u, 0, HEAD + .03), (u, 0, TOP)) for u in us if .06 < u < f.L - .06], (0, -1, 0), w=.026)


def px(y, m): """x of the end wall of the machine storey, square to its wing, at the height y of the plan."""; return m * (PE[m] - y * SW) / CW


def penthouse(b):
    """Storey of the machines behind the tiles. Lidar: end walls square to the wings, north walls on y 27.2 and 30.1, round the white roof a kerb 0.8 m wide at 48.9 along the ends and the wings and a low one at 48.36 in
    the middle, the roof itself falls 2 cm per metre to the north. Photographs 008 and of June 2024 (east end): light walls up to two grooves at 45.3, above them grey panels 1.55 m wide, a plain band a metre high at the top."""
    t = end_angle(8.42); a = [(XC + (YC - 8.42) * np.sin(k), YC - (YC - 8.42) * np.cos(k)) for k in np.linspace(-t, t, 13)]; hi, lo = 48.80, 48.26
    ring = a + [E(PE[1], 3.75), E(PE[1], 4.60), (px(27.2, 1), 27.2), (26.5, 27.2), (26.5, 30.1), (-26.5, 30.1), (-26.5, 27.2), (px(27.2, -1), 27.2), E(PE[-1], 4.60, -1), E(PE[-1], 3.75, -1)]      # the kerb begins 0.85 m behind the raking edge
    w = b.walls(ring, [48.5] * 13 + [48.15, hi, hi, lo, lo, lo, hi, hi, 48.08, 48.5], 41.30, CLAD, name="penthouse", tint=UPT, collide=False, shadow=False); b.shadow(*prism_mesh(np.array([(-41.5, 15.6), (41.5, 15.6), (39.3, 27.2), (26.5, 30.0), (-26.5, 30.0), (-39.0, 27.2)]), 41.3, 48.5))
    for i in (*range(13), 22): w[i].skip = True
    for f in w[13:22]: f.zone(41.30, CUT, MEM, LOWT)
    r = np.array(ring[:13] + ring[14:22]); b.poly(np.c_[r, 48.58 - .022 * np.maximum(r[:, 1] - 8.4, 0)], MEM, tint=WHITE)
    w.band(hi - .03, Profile().by(.06).by(0, .11).to(-.55, .13).to(-.55, -.75), MEM, sides=[14, 15, 19, 20], tint=WHITE); w.band(lo - .03, Profile().by(.06).by(0, .11).to(-.20, .13).to(-.20, -.35), MEM, sides=[16, 17, 18], tint=WHITE)
    for m in (1, -1): u = sorted((m * 25.0, m * 26.53)); b.box(*u, 26.40, 27.26, 48.0, 48.90, MEM, skip="D", lod=MID, bevel=0, tint=WHITE)      # the high kerb runs on a little past the corner (lidar, shadow in the aerial)
    for m in (1, -1):                                                         # south end of the kerb, and the last tiles before it: only 0.2 m of white stand above them (photograph 004, lidar)
        with wing(b, m) as g:
            z_ = lambda p, y: zr(off_front(*E(p, y, 1))) if m > 0 else zr(off_front(*E(p, y, -1))); u = PE[m]
            face(g, [(u + .05, 3.70, z_(u, 3.70)), (u + .05, 4.65, z_(u, 4.65)), (u - .80, 4.65, z_(u - .8, 4.65))], TILE, (0, -.5, 1)); face(g, [(u - .80, 4.66, 48.40), (u - .54, 4.66, 48.40), (u - .54, 4.66, z_(u - .54, 4.65)), (u - .80, 4.66, z_(u - .8, 4.65))], MEM, (0, 1, 0), tint=WHITE)
            face(g, [(u + .05, 3.68, z_(u, 3.70) - .36), (u + .05, 4.66, z_(u, 4.65) - .36), (u + .05, 4.66, z_(u, 4.65) + .01), (u + .05, 3.68, z_(u, 3.70) + .01)], ROSE, (1, 0, 0), uv=np.array([(.1, 0), (.1, 1), (.3, 1), (.3, 0)]), tint=RT - 40)      # the board under the raking edge goes on to the kerb
            A, B_ = ((lambda v: (m * v[0] * CW + v[1] * SW, -m * v[0] * SW + v[1] * CW))(on_end(d, m)) for d in (7.45, 8.42)); lo = lambda p, y: (p, y, z_(p, y) - .05)      # and a sheet a little lower closes the joint where the field of tiles, this triangle and the membrane meet
            face(g, [lo(u + .04, 3.72), lo(u + .04, 4.64), (u - .50, 4.80, 48.36), (B_[0] - .05, B_[1] + .15, 48.36), lo(B_[0] - .11, B_[1] - .10), lo(A[0] - .11, A[1] - .10)], TILE, (0, -.5, 1))
    f = w[17]; duct = Window(5.0, 3.05, Louver(.25), div_x=[-1.25, 0, 1.25], frame=.06, mullion=.08, mat=CLAD, depth=.15, lod2=False)      # two wide intakes: the laser went in .15 to .6 m behind the wall at 42.2 to 44.4 and met a hood in front of it at 45.0 to 45.4
    for x in (-9.10, 9.50):
        f.put(duct, f.u_of(x, 30.1), 42.15)
        with f.on(f.u_of(x, 30.1), 45.15) as p: p.quad((-2.62, -.27, .06), (2.62, -.27, .06), (2.62, 0, .27), (-2.62, 0, .27), CLAD, lod=MID, tint=255); p.box(-2.62, 2.62, -.27, 0, 0, .06, CLAD, skip="BT", lod=MID, bevel=0, tint=255)
    for i in range(14, 21): f = w[i]; n = max(2, round(f.L / 1.55)); joints(f, [45.21, 45.42, 47.81] + ([48.02] if i in (14, 15, 19, 20) else []), [f.L * k / n for k in range(1, n)], (45.42, 47.81), w=.035)
    for f, m in ((w[14], 1), (w[20], -1)):
        with f.on(f.u_of(px(26.4, m), 26.4), 44.6) as p: p.wall_light()        # white lamp at the north end of the east wall (June 2024)
    b.note("Whitehead Building: north walls of the machine storey after the lidar alone (their colours, joints and doors are taken over from the east end); its west end is drawn like the east end.")


# ---------------------------------------------------------------------------------------------- the arcade
def arcade(b):
    # the glass behind it
    back = b.walls([E(51.30, -.06), E(51.30, 24.99)], 18.92, FLOOR - .3, DARK, closed=False, name="arcade", shadow=False); f = back[0]; u = lambda q: q + .06; k = dict(mat=DARK, frame=.09, depth=.08, use="lobby"); T1, T2 = 14.45 - FLOOR, 15.68 - FLOOR
    top, milk = Fixed(2, [.30, .58, .83], .05, muntin=.05), Milky(2, 2, .05, muntin=.05); pane = Fixed(2, 4, .05, muntin=.05)
    big = Window(4.52, 18.28 - FLOOR, pane, div_x=[-.87, .87], div_z=[T1, T2], mullion=.24, lights={**{(i, 1): milk for i in range(3)}, **{(i, 2): top for i in range(3)}}, **k)
    small = Window(2.34, 17.825 - FLOOR, Fixed(3, 4, .05, muntin=.05), div_z=[T1, T2], mullion=.24, lights={(0, 1): Milky(3, 2, .05, muntin=.05), (0, 2): Fixed(3, [.30, .58, .83], .05, muntin=.05)}, **k)
    f.put(small, u(1.28), FLOOR); f.put(small, u(23.67), FLOOR); f.put(big, u(BAYS[0]), FLOOR); f.put(big, u(BAYS[2]), FLOOR)
    over = Window(4.52, 18.28 - 14.45, milk, div_x=[-.87, .87], div_z=[T2 - T1], mullion=.24, lights={(i, 1): top for i in range(3)}, **k); f.put(over, u(QM), 14.45)
    f.put(Door(4.52, 13.98 - FLOOR, leaves=2, leaf=Leaf("g", (), stile=.10, kick=.12, handle="long", hmat="bronze_dark"), side=1.13, side_light=Fixed(1, 1, .05), mat=DARK, frame=.09, mullion=.10, depth=.10, use="lobby", button=True), u(QM), FLOOR)
    with f.on() as p:
        c = u(QM); p.box(c - 2.26, c + 2.26, -.10, .0, 13.98, 14.45, "cast_stone_tan", skip="BLR", lod=MID, tint=134, bevel=0); small_caps(p, "WHITEHEAD BIOMEDICAL RESEARCH BUILDING", .155, 3.75, DARK, c, 14.14, -.105)
        for s in (-1, 1): p.box(c + s * 1.72 - .48, c + s * 1.72 + .48, -.02, .10, FLOOR, FLOOR + .07, "step_stone", skip="BD", lod=FINE, bevel=0)
        p.box(c - 1.30, c + 1.20, -2.5, -.7, FLOOR, FLOOR + .014, "paint_charcoal", skip="D", lod=MID, bevel=0)                                    # mat before the door
    with wing(b) as p:
        for q0, q1 in PIERS: pier(p, 54.96, 56.53, q0, q1, 18.56, courses=COURSE + [18.23]); pier(p, 50.84, 51.60, q0, q1, 17.84, sides="FRB", border=(0, 0, 0, 0), far=False)
        for q0, q1 in ((-1.25, .28), (24.65, 26.18)): pier(p, 53.42, 55.0, q0, q1, 18.56)                                                            # the two corner columns
        for q0, q1 in ((-1.40, -.02), (24.95, 26.21)): pier(p, 50.84, 51.60, q0, q1, 18.56, sides="FRB", border=(0, 0, 0, 0))                        # at the far level too: they stand between the end walls and the glass
        for c in BAYS: vault(p, c); hanging_lamp(p, c)
        down = (0, 0, -1)
        for p0, p1, q0, q1 in ((50.84, 55.0, -1.29, 26.21), (55.0, 56.53, 2.552, 22.376)): face(p, [(p0, q0, 18.2), (p1, q0, 18.2), (p1, q1, 18.2), (p0, q1, 18.2)], BAY, down, lod=FAR)      # one ceiling at the far level
        face(p, [(51.28, 2.5, 18.30), (51.449, 2.5, 18.30), (51.449, 22.43, 18.30), (51.28, 22.43, 18.30)], BAY, down, lod=MID)                                  # closes the gap between the glass and the vaults, through which one saw the sky
        for q0, q1 in PIERS: face(p, [(51.60, q0, 17.83), (54.96, q0, 17.83), (54.96, q1, 17.83), (51.60, q1, 17.83)], BAY, down, lod=MID); lines(p, [((x, q0, 17.83), (x, q1, 17.83)) for x in (52.23, 52.96, 53.69, 54.42)] + [((51.6, (q0 + q1) / 2, 17.83), (54.96, (q0 + q1) / 2, 17.83))], down, w=.018)
        for q0, q1, a, c, s in ((-1.29, 2.552, -.02, .28, -1), (22.376, 26.21, 24.65, 24.95, 1)):                                                  # flat ceilings beside the corner columns, with a recess in the middle
            z = 17.83; u0, u1 = (.28, 2.552) if s < 0 else (22.376, 24.65); v0, v1 = (q0, .28) if s < 0 else (24.65, q1)
            face(p, [(50.84, v0, z), (53.42, v0, z), (53.42, v1, z), (50.84, v1, z)], BAY, down, lod=MID); ya, yc = (q0, -1.22) if s < 0 else (q1, 26.15); face(p, [(53.42, ya, 18.55), (55.0, ya, 18.55), (55.0, yc, 18.55), (53.42, yc, 18.55)], W, down, lod=MID)      # underside of the wall, which stands a little before the column
            face(p, [(54.55, u0, z), (55.0, u0, z), (55.0, u1, z), (54.55, u1, z)], BAY, down, lod=MID)
            face(p, [(51.3, u0, 18.28), (54.55, u0, 18.28), (54.55, u1, 18.28), (51.3, u1, 18.28)], BAY, down, lod=MID); face(p, [(54.55, u0, z), (54.55, u1, z), (54.55, u1, 18.28), (54.55, u0, 18.28)], BAY, (-1, 0, 0), lod=MID); face(p, [(51.32, u0, z), (51.32, u1, z), (51.32, u1, 18.28), (51.32, u0, 18.28)], BAY, (1, 0, 0), lod=MID)
            for w_, y in ((1, u0), (-1, u1)): e = 53.42 if (w_ > 0) == (s < 0) else 54.55; face(p, [(51.32, y, z), (e, y, z), (e, y, 18.28), (51.32, y, 18.28)], BAY, (0, w_, 0), lod=MID)
            # lintels of the openings: a stone beam with a dark slot over it
            p.box(54.75, 55.0, u0, u1, z, 18.23, W, skip="LFBD", lod=MID, bevel=0); face(p, [(54.75, u0, 18.23), (54.75, u1, 18.23), (54.75, u1, 18.56), (54.75, u0, 18.56)], BAY, (1, 0, 0), lod=MID); face(p, [(54.75, u0, 18.55), (55.0, u0, 18.55), (55.0, u1, 18.55), (54.75, u1, 18.55)], BAY, down, lod=MID)
            y = u1 if s < 0 else u0; face(p, [(54.74, y, 18.22), (55.0, y, 18.22), (55.0, y, 18.57), (54.74, y, 18.57)], W, (0, s, 0), lod=MID)          # end of the slot beside the pier
            y0, y1 = (-1.29, -1.04) if s < 0 else (25.96, 26.21); yo, yi = (y0, y1) if s < 0 else (y1, y0); p.box(51.60, 53.42, y0, y1, z, 18.23, W, skip="LRD" + ("B" if s < 0 else "F"), lod=MID, bevel=0)
            face(p, [(51.60, yi, 18.23), (53.42, yi, 18.23), (53.42, yi, 18.56), (51.60, yi, 18.56)], BAY, (0, s, 0), lod=MID); face(p, [(51.60, yo, 18.55), (53.42, yo, 18.55), (53.42, yi, 18.55), (51.60, yi, 18.55)], BAY, down, lod=MID)
            face(p, [(50.84, yo, z), (51.60, yo, z), (51.60, yo, 18.56), (50.84, yo, 18.56)], W, (0, s, 0))
            face(p, [(53.42, yo, z), (53.42, yc, z), (53.42, yc, 18.23), (53.42, yo, 18.23)], W, (1, 0, 0), lod=MID)                                          # end of the stone beam beside the column
            p.quad((55.0, u0, 17.83), (55.0, u1, 17.83), (55.0, u1, 18.56), (55.0, u0, 18.56), W, lod=FAR); face(p, [(51.6, yo, 17.83), (53.42, yo, 17.83), (53.42, yo, 18.56), (51.6, yo, 18.56)], W, (0, s, 0), lod=FAR)
        for c in BAYS: p.quad((56.53, c - SH, 18.2), (56.53, c + SH, 18.2), (56.53, c + SH, 18.56), (56.53, c - SH, 18.56), W, lod=FAR)
        for z, l in ((18.54, MID), (12.0, FAR)): face(p, [(50.84, -1.41, z), (50.84, -1.28, z), (50.84, -1.28, 19.25), (50.84, -1.41, 19.25)], W, (1, 0, 0), lod=l)      # end wall of the front above the inner pier (short pieces are left out at the far level)
        with p.at(51.60, 9.77, 12.08, rot=90) as o: o.plaque(.48, .44)                                                                              # plaque on the pier beside the door
        for c in (1.42, 23.51): p.mark("light", 53.4, c, 17.6, light="downlight")
        p.shadow_box(50.84, 56.5, -1.2, 26.1, 17.9, 41.0)
        for q0, q1 in PIERS: p.shadow_box(54.96, 56.53, q0, q1, 10.9, 18.0)
        for q0, q1 in ((-1.25, .28), (24.65, 26.18)): p.shadow_box(53.42, 55.0, q0, q1, 10.9, 18.0)


# ---------------------------------------------------------------------------------------------- north side
def north(b):
    """One-storey block behind the west wing (lidar, ground plan) and what joins this house to its neighbour in the north."""
    r = [E(50.9, 29.0, -1), E(50.9, 35.4, -1), E(32.0, 35.4, -1), E(32.0, 29.0, -1)][::-1]; w = b.walls(r, 15.75, None, W, closed=False, name="block", tint=122); b.shadow(*prism_mesh(r, 8.0, 15.7)); [b.poly(np.c_[np.array(r), np.full(4, h)], "roof_membrane", lod=l) for h, l in ((15.46, MID), (15.745, FAR))]          # no parapet at the far level
    w.band(15.55, Profile().by(.05).by(0, .22).to(-.3, .25).to(-.3, -.1), W, tint=120, lod=MID)
    # toward the yard: in the plan lorries back up to a platform at p 44.5 to 50.4 and a path ends at the wall at p 38; the laser found one roof over all of it. How these places are closed nobody has photographed: shutter, steel doors, louvres and lamps are guesses
    f = w[1]; at = lambda p: f.u_of(*E(p, 35.4, -1)); shutter(f, at(47.45), 9.90, 4.57, 4.25)
    for p, wd, h, z in ((43.6, 1.07, 2.20, 10.10), (38.0, 1.93, 2.35, 10.24)):
        f.put(Panel(wd, h, "metal_panel_dark", .10), at(p), z)
        with f.on(at(p), z + h + .55) as o: o.wall_light()
    for p in (41.0, 34.7): f.put(Window(2.44, 1.10, Louver(.14), div_x=[0], frame=.05, mullion=.05, mat="metal_panel_dark", depth=.10, lod2=False), at(p), 13.05)
    with f.on(at(38.0), 10.24) as o: lines(o, [((0, .10, .02), (0, .10, 2.33))], (0, -1, 0), w=.02)
    for f in w: f.zone(9.0, 10.62, "concrete_smooth", 112); joints(f, [11.2, 12.6, 14.0], lod=FINE)
    service(b); link(b)
    b.note("Whitehead Building: north side and glazed link after the plans, the lidar and the aerial alone, no photograph shows them; colours and the division of the glass there are guesses, and so are the shutters, steel doors, louvres and lamps toward the yard (two loading places and a path in the ground plan say where there is something).")


def build():
    b = Building("whitehead", "Whitehead Biomedical Research Building", osm=["way/43318133"], origin=(94.500, 545.648), angle=-2.2274, floors=(6.9, 11.2, 15.05, 19.32, 23.59, 27.85, 32.09, 36.40)); b.thrift = "far"; win = windows()
    lower(b, win); upper(b, win); attic(b, win); big_roof(b); eave_beams(b); penthouse(b); roof_things(b); arcade(b); north(b)
    inner = [E(55.0, -1.29, -1), E(50.67, -1.29, -1), E(*CORNER[-1], -1), E(41.49, -3.88, -1), half(-1)[3], half(-1)[2], half(-1)[1], (-15.86, 0), (15.86, 0), *half(1)[1:5]]; walk(b, inner); west_stairs(b); planters(b); round_bed(b)
    for rule in (4, 12): b.foot_ok(rule, "brick paving runs through the whole arcade up to the glass (photograph 001, ground plan); the order for it is in terrain_wanted.json", *E(53, QM), r=18)
    b.foot_ok(4, "the plaza is level up to the glass of the lobby (lidar 11.29 to 11.34); the order for it is in terrain_wanted.json", *N31(48.6, 19.7), r=6)
    b.entrance = E(51.3, QM); return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
