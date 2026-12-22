"""Convocation Hall (Henry Hornbostel 1916, the old Theology Building, restored 2018) on the north-west side of the Quad. OSM way/41109070.

Frame: x runs to the right (north-east) along the Quad front, y into the building (north-west), z = world height. Roof and eaves from the 2018 lidar; everything on the
walls from nine photographs solved together (poses/convocation-hall.json, 1916 to 2019): 1-5 cm on the front, about 10 cm at the back."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union
from kit import *
from kit.mesh import earcut2

CA, PK, W, ST, TC, PT, DK, BK = "marble_calico", "marble_pink", "marble_white", "stucco_cream", "terracotta_cream", "paint_white", "bronze_dark", "paint_black"
X0, X1, Y0, Y1 = -22.56, 21.62, -18.21, -1.56                  # walls of the main block
WX0, WX1, WY = -6.83, 5.91, 20.61                              # walls of the chapel wing
AX, HW, FLOOR, SPRING, DEEP = -.48, 2.178, 1.53, 8.10, 2.40    # entrance: axis, half width, floor, springing of the vault, depth
XP = -3.70                                                     # left end of the pedestal beside the entrance, where the lower base level begins
PROUD = .06                                                    # the base stands this far out from the wall
NE, SW, WG = 1.86, .98, .135                                   # lower edge of the torus on the three base levels
EAVE = [(-23.80, -19.45), (22.86, -19.45), (22.86, -.32), (7.15, -.32), (7.15, 21.85), (-8.07, 21.85), (-8.07, -.32), (-23.80, -.32)]
SOFFIT = 11.20

# ---- mouldings, (out, up); the torus is drawn from the face of the base
TORUS = Profile(0, 0).to(.025, 0).by(0, .05).by(.03, .02).curve(.048, .075, True, 4).curve(-.040, .095, True, 4, join=True).curve(-.121, .16, False, 4, join=True)
PBASE = Profile().by(.045).by(0, .165).to(.038, .175).torus(.078, .042, 3).by(-.008).by(0, .012).cavetto(-.03, .125, 3).back()
PCAP = Profile().by(.022).by(0, .035).by(.018).by(0, .02).cyma(.045, .09, True, 3).by(.015).by(0, .10).by(-.02).by(0, .035).back()
CORN = Profile().by(.008).torus(.07, .035, 3).by(.008).by(0, .055).by(.045).to(.095, .305).by(.02).by(0, .025).cyma(.165, .085, True, 3).by(.02).by(0, .02).back()   # bead, shadow gap, leaf band, cyma under the soffit
REVEAL = dict(depth=.21, reveal=PK, surround=(P.flat(.07, .006), PK, "all"), use="library")


def swap(pr): """The same moulding for surround(): height becomes the distance from the opening."""; q = Profile(); q.p = [(b, a) for a, b in pr.p]; q.s = list(pr.s); return q


def arcs(n, R):
    """Interlaced tracery: every mullion splits at the springing into two arcs that repeat the outer arch. (centre x, from, to) in degrees."""
    s = 2 * R / n
    for i in range(1, n):
        x = -R + i * s
        for c, k in ((x + R, 1), (x - R, -1)): e = np.degrees(np.arccos(-c / (2 * R))); yield (c, e, 180.0) if k > 0 else (c, 0.0, e)


def lights(p, region, lines, y, glass, k=0.0, least=2e-3):
    """Cut a glazed field along the bars and draw every piece as a pane of its own."""
    for j, g in enumerate(polygonize(unary_union([region.exterior] + lines))):
        if g.area > least and region.contains(g.representative_point()): r = np.array(g.exterior.coords)[:-1]; p.pane(r if g.exterior.is_ccw else r[::-1], y, glass, k=k + j * 2.7)


def arc_pts(cx, cz, r, a0, a1, n): t = np.radians(np.linspace(a0, a1, n + 1)); return np.c_[cx + np.cos(t) * r, cz + np.sin(t) * r]


class Tracery(Window):
    """The arched windows of the reading room: six lights whose mullions interlace in the head, a hopper pane over two lights at the bottom."""
    def __init__(self, w, h, n=6, bar=.065, hopper=1.814, fine=True, **kw): self.n, self.bar, self.hopper, self.fine = n, bar, hopper, fine; super().__init__(w, h, shape="round", frame=.055, mat=PT, **kw)
    def _cells(self): return [], [(0, 1)]
    def fill(self, p, mat):
        super().fill(p, mat); y = self.depth; m, zs, R, f = self.mat, self.spring, self.w / 2 - self.frame / 2, .085; g = y + .045; s = 2 * R / self.n; b = self.bar; k = 7 if self.fine else 5; yb = g if self.fine else y + .004
        reg = Polygon(np.r_[[(-R, f), (R, f)], arc_pts(0, zs, R, 0, 180, 20)]); L = [LineString([(-R - 1, f), (R + 1, f)])]
        for i in range(1, self.n):
            x = -R + i * s; mid = self.hopper and abs(x) < .01; lo = self.hopper if mid else f; p.mbar(x, lo, x, zs, b, y + .004, g, m); L.append(LineString([(x, lo), (x, zs + 1e-4)]))
        for c, a0, a1 in arcs(self.n, R): p.marc(c, zs, R, b * .92, a0, a1, y + .006, yb, m, n=k); L.append(LineString(arc_pts(c, zs, R, a0 - (.5 if a0 else 0), a1 + (0 if a1 > 179 else .5), 8)))
        if self.hopper: p.mbar(-s, self.hopper, s, self.hopper, .06, y + .003, g, m); L.append(LineString([(-s, self.hopper), (s, self.hopper)]))
        p.quad((-R, y + .003, .04), (R, y + .003, .04), (R, y + .003, f), (-R, y + .003, f), m, lod=FINE); lights(p, reg, L, g, self.glass)
        i = self.frame + .05; q = _in(self.outline(1), i); p.pane(q, y, self.glass, lod=(1,))
        for i in range(1, self.n): x = -R + i * s; p.quad((x - b / 2, y - .012, f), (x + b / 2, y - .012, f), (x + b / 2, y - .012, zs + .1), (x - b / 2, y - .012, zs + .1), m, lod=(1,))


def _in(o, w): from kit.openings import _inset; return _inset(o, w)


class Chapel(Window):
    """Round-headed chapel window: a strip of narrow panes runs round an inner arch."""
    def __init__(self, w, h, **kw): super().__init__(w, h, shape="round", frame=.06, mat=PT, **kw)
    def _cells(self): return [], [(0, 1)]
    def fill(self, p, mat):
        super().fill(p, mat); y = self.depth; m, zs, R = self.mat, self.spring, self.w / 2 - .03; g = y + .045; r = self.w / 2 - .33; f = .07
        reg = Polygon(np.r_[[(-R, f), (R, f)], arc_pts(0, zs, R, 0, 180, 18)]); L = [LineString(np.r_[[(r, 0)], arc_pts(0, zs, r, 0, 180, 14), [(-r, 0)]])]
        for s in (-1, 1): p.mbar(s * r, f, s * r, zs, .07, y + .004, g, m)
        p.marc(0, zs, r, .07, 0, 180, y + .004, g, m, n=14)
        for z in (.98, 1.96, 2.94):
            for s in (-1, 1): a, c = sorted((s * (r + .03), s * R)); p.mbar(a, z, c, z, .04, y + .008, g, m); L.append(LineString([(s * r, z), (s * (R + 1), z)]))
        for z in (2.45,): p.mbar(-r + .03, z, r - .03, z, .05, y + .006, g, m); L.append(LineString([(-r, z), (r, z)]))
        for t in (0.01, 52, 128, 179.99): c, s = np.cos(np.radians(t)), np.sin(np.radians(t)); p.mbar(c * (r + .03), zs + s * (r + .03), c * R, zs + s * R, .04, y + .008, g, m); L.append(LineString([(c * r, zs + s * r), (c * (R + .1), zs + s * (R + .1))]))
        lights(p, reg, L, g, self.glass); p.pane(_in(self.outline(1), .13), y, self.glass, lod=(1,))
        for s in (-1, 1): p.quad((s * r - .04, y - .012, f), (s * r + .04, y - .012, f), (s * r + .04, y - .012, zs), (s * r - .04, y - .012, zs), m, lod=(1,))


cas = lambda rows: Casement(2, 2, rows, stile=.075, muntin=.028)
W2 = Window(1.556, 2.13, cas(3), frame=.055, mat=PT, **REVEAL)
W1 = Window(1.556, 2.58, cas(4), frame=.055, mat=PT, **REVEAL)
WT = Window(1.556, 3.40, cas(4), div_z=[2.585], mullion=.25, lights={(0, 1): Fixed(1, 1, .05)}, frame=.055, mat=PT, extra=lambda p: p.box(-.723, .723, .17, .21, 2.60, 2.66, PT, skip="BLR", lod=FINE), **REVEAL)
SLIT = Window(.616, 1.54, Fixed(1, 1, .045), frame=.055, mat=PT, **REVEAL)
ARCH = Tracery(2.475, 4.664, depth=.29, reveal=PK, surround=(P.flat(.07, .006), PK, "all"), use="hall", segs=(20, 10, 4))
ARCB = Tracery(2.475, 4.664, fine=False, depth=.29, reveal=PK, surround=(P.flat(.07, .006), PK, "all"), use="hall", segs=(16, 8, 4))
CHAP = Chapel(2.15, 5.085, depth=.26, reveal=PK, surround=(P.flat(.07, .006), PK, "all"), use="church", segs=(18, 8, 4))


# ---------------------------------------------------------------------------------------------- eaves
def modillion():
    """Flat terracotta plate under the eave with its moulded border and dark channels at both sides; y = 0 is its wall end, z = 0 the soffit."""
    p = Part(); a, l, t = .20, .80, .042
    for s in (-1, 1): x = sorted((s * a, s * (a + .115))); p.quad((x[0], -l, -.004), (x[0], 0, -.004), (x[1], 0, -.004), (x[1], -l, -.004), DK, lod=MID)
    p.box(-a, a, -l, 0, -t, 0, TC, skip="TB", lod=FINE); p.quad((-a, -l, -t), (-a, 0, -t), (a, 0, -t), (a, -l, -t), TC, lod=(1,))
    w, d = .052, .014; O = [(-a, -l), (-a, 0), (a, 0), (a, -l)]; I = [(-a + w, -l + w), (-a + w, -w), (a - w, -w), (a - w, -l + w)]
    for k in range(4):
        (ax, ay), (bx, by), (cx, cy), (dx, dy) = O[k], O[(k + 1) % 4], I[(k + 1) % 4], I[k]; p.quad((ax, ay, -t - d), (bx, by, -t - d), (cx, cy, -t - d), (dx, dy, -t - d), TC, lod=FINE); p.quad((dx, dy, -t - d), (cx, cy, -t - d), (cx, cy, -t), (dx, dy, -t), TC, lod=FINE)
        p.quad((ax, ay, -t), (bx, by, -t), (bx, by, -t - d), (ax, ay, -t - d), TC, lod=FINE)
    q = [(-.085, -l + .12), (-.105, -l + .17), (-.105, -.17), (-.085, -.12), (.085, -.12), (.105, -.17), (.105, -l + .17), (.085, -l + .12)]; e = .008
    p.poly([(x, y, -t - e) for x, y in q], TC, lod=FINE)
    for k in range(8): (ax, ay), (bx, by) = q[k], q[(k + 1) % 8]; p.quad((ax, ay, -t), (bx, by, -t), (bx, by, -t - e), (ax, ay, -t - e), TC, lod=FINE)
    return p


def whorl(r=.095, h=.10, out=.034, n=8, turn=0.0):
    """One leaf rosette of the running frieze, a low star that catches the light; leans like the face it lies on."""
    p = Part(); t = np.linspace(0, 2 * np.pi, n + 1)[:-1] + turn; k = np.where(np.arange(n) % 2 == 0, 1.0, .62); R = np.c_[np.cos(t) * r * k, -np.where(np.arange(n) % 2 == 0, .004, .020), np.sin(t) * h * k]
    for i in range(n): p.tris(np.array([[0, -out, 0], R[i], R[(i + 1) % n]]), [(0, 1, 2)], TC, crease=5, lod=FINE)
    return p


def clasp(w, rosette):
    """Block that grips the leaf band: rosette under a bracket, plain with a cross half-way."""
    p = Part(); o = [(0, .03), (-.10, .02), (-.128, .06), (-.128, .19), (-.150, .24), (0, .24)]; p.slab(o, -w / 2, w / 2, TC, lod=FINE)
    if rosette:
        with p.at(0, -.128, .125) as q: q.put(whorl(.085, .055, .03, 10))
        with p.at(0, -.20, .29) as q: q.revolve(Profile(.052, 0).to(.045, -.03).to(.0, -.055), TC, n=(7,), caps=False, lod=FINE)
    else: p.box(-.012, .012, -.140, -.127, .07, .18, TC, skip="B", lod=FINE); p.box(-.05, .05, -.140, -.127, .115, .137, TC, skip="B", lod=FINE)
    return p


def eaves(b, w, r):
    """Level soffit of brown marble panels between terracotta brackets; running leaf frieze with clasps under it."""
    r.eaves(w, slope=False, drop=r.z - SOFFIT, mat=PK, fascia=Profile(-.03, -.06).to(0, -.06).to(0, .02).to(-.03, .02), fascia_mat=DK); r.gutter(Profile().by(.09).curve(.05, .06, True, 3).by(0, .06).by(.012).by(0, .025).to(-.02, .175), DK, drop=-.055)
    main = [f for f in w]; w.band(10.77, CORN, TC, sides=main, tol=(0, .02, .1), min_out=(0, 0, .2), across=True)
    M, S, A, B = modillion(), [whorl(turn=t) for t in (.0, .4)], clasp(.236, True), clasp(.20, False)
    runs = [((X0, Y0), 0, X1 - X0, .162, .17, 27), ((X1, Y0), 90, Y1 - Y0, .162, .162, 10), ((X1, Y1), 180, X1 - WX1, .162, 1.45, 9), ((WX1, Y1), 90, WY - Y1, 1.45, .15, 13), ((WX1, WY), 180, WX1 - WX0, .15, .15, 7), ((WX0, WY), 270, WY - Y1, .15, 1.45, 13), ((WX0, Y1), 180, WX0 - X0, 1.45, .162, 9), ((X0, Y1), 270, Y1 - Y0, .162, .162, 10)]
    vents = {0: (10, 18), 1: (2, 7), 2: (4,), 3: (5, 10), 4: (3,), 5: (4, 9), 6: (4,), 7: (3, 7)}
    for k, ((x, y), rot, L, a, c, n) in enumerate(runs):
        U = np.linspace(a, L - c, n + 1); st = U[1] - U[0]
        with b.at(x, y, 0, rot=rot) as p:
            for i, u in enumerate(U):
                p.put(M, u, -.315, SOFFIT, col=False); p.put(A, u, -.012, 10.86, col=False)
                if i < n:
                    p.put(B, u + st / 2, -.012, 10.86, col=False)
                    for half in (0, 1):
                        for j in range(3): p.put(S[(i + j) % 2], u + half * st / 2 + .118 + (st / 2 - .218) * (j + .5) / 3 - (.018 if half else 0), -.092, 10.99, col=False)
                    x0, x1 = u + .315, u + st - .315
                    if i in vents.get(k, ()): p.quad((x0 + .02, -1.08, SOFFIT - .006), (x0 + .02, -.345, SOFFIT - .006), (x1 - .02, -.345, SOFFIT - .006), (x1 - .02, -1.08, SOFFIT - .006), "shadow_void", lod=MID)
            if a < 1 or c < 1:
                for u, s in ((U[0], 1),) * (a < 1) + ((U[-1], -1),) * (c < 1):                                                # the leaf band runs on round the outer corner
                    p.put(S[0], u - s * .19, -.092, 10.99, col=False)
            lo, hi = (1.24 if a > 1 else -1.12), L + (-1.24 if c > 1 else 1.12)
            for o, h in ((.345, .035), (1.13, .06)): p.quad((lo + (0 if a > 1 else 1.12 - o), -o - h / 2, SOFFIT - .0045), (lo + (0 if a > 1 else 1.12 - o), -o + h / 2, SOFFIT - .0045), (hi - (0 if c > 1 else 1.12 - o), -o + h / 2, SOFFIT - .0045), (hi - (0 if c > 1 else 1.12 - o), -o - h / 2, SOFFIT - .0045), DK, lod=FINE)
    b.note("Convocation Hall: the open vent panels in the soffit are certain on the Quad front and the north-east end; at the back only one is seen, the others repeat the rhythm.")


# ---------------------------------------------------------------------------------------------- walls
def corner(w, f, end, foot, out=.025, width=.95, top=10.30, mat=PK):
    """Pilaster that wraps an outer corner of the building; f is the wall whose start (0) or end (1) is the corner."""
    L = f.L; q = f.pier(*((0, width) if end == 0 else (L - width, L)), foot, top, out, wrap=(width, 0) if end == 0 else (0, width), mat=mat); q.band(foot, PBASE, mat, lod=MID, min_out=(0, 0, 9)); q.band(top - .315, PCAP, mat, lod=MID, min_out=(0, 0, 9)); return q


def strip(f, u, foot, width=.99, out=.025, top=10.30, mat=PK): q = f.pier(u - width / 2, u + width / 2, foot, top, out, mat=mat); q.band(foot, PBASE, mat, lod=MID, min_out=(0, 0, 9)); q.band(top - .315, PCAP, mat, lod=MID, min_out=(0, 0, 9)); return q


def walls(b):
    w = b.walls([(X0, Y0), (XP, Y0), (X1, Y0), (X1, Y1), (WX1, Y1), (WX1, WY), (WX0, WY), (WX0, Y1), (X0, Y1)], z1=SOFFIT, z0=[SW + .2, NE + .2, NE + .2, NE + .2, WG + .2, WG + .2, WG + .2, SW + .2, SW + .2], mat=CA, name="main")
    FL, FR, EN, RN, WN, WE, WS, RS, ES = w; low = (FL, RS, ES)
    for f in w: f.zone(10.30, 12, PK)
    for f in low: f.zone(SW, SW + .71, PK)
    ux = lambda f, x: f.u_of(x, f.a[1]); uy = lambda f, y: f.u_of(f.a[0], y)
    # ---- the Quad front
    for x in (-18.815, -15.915, -13.015, -10.115, -5.74): FL.put(W2, ux(FL, x), 8.12)
    for x in (4.78, 9.155, 12.055, 14.955, 17.855): FR.put(W2, ux(FR, x), 8.12)
    for x in (-18.38, -14.47, -10.57): FL.put(ARCH, ux(FL, x), 1.716, room=11, floor=1.0)
    FL.put(W1, ux(FL, -5.74), 2.49); FR.put(W1, ux(FR, 4.78), 2.49); FR.put(W1, ux(FR, 9.155), 2.49); FR.put(WT, ux(FR, 13.53), 2.49); FR.put(WT, ux(FR, 17.905), 2.49); FR.put(SLIT, ux(FR, 6.68), 2.80)
    # ---- the two ends
    for y in (-14.11, -11.29, -8.48, -5.66): EN.put(W2, uy(EN, y), 8.12); EN.put(WT, uy(EN, y), 2.49)
    for d in (-4.094, -1.365, 1.365, 4.094): ES.put(W2, uy(ES, -9.885 + d), 8.12)
    for d in (-3.89, 0, 3.89): ES.put(ARCH, uy(ES, -9.885 + d), 1.716, room=11, floor=1.0)
    with ES.on(uy(ES, -9.885)) as p: ivy_corbel(p)
    # ---- the back, both sides of the chapel wing
    for x in (-10.76, -13.31, -15.87, -18.42): RS.put(W2, ux(RS, x), 8.12)
    for x in (-10.70, -14.59, -18.48): RS.put(ARCB, ux(RS, x), 1.716, room=11, floor=1.0)
    RS.put(Panel(.95, 2.25, "stucco_grey", .12, reveal=PK), ux(RS, -7.935), 7.19)
    for x in (8.2, 11.0, 13.85, 16.65, 19.3): RN.put(W2, ux(RN, x), 8.12)
    for x in (8.2, 11.79, 15.4, 19.0): RN.put(WT, ux(RN, x), 2.49)
    b.note("Convocation Hall: behind the building, right of the chapel wing (seen from the Quad), two upper windows and one tall lower window are measured; the others continue their rhythm.")
    # ---- the chapel wing
    for y in (17.85, 11.51, 7.28, 3.06): WS.put(CHAP, uy(WS, y), 3.67, room=21); WN.put(CHAP, uy(WN, y), 3.67, room=21)
    b.note("Convocation Hall: the four chapel windows on the north-east side of the wing repeat the measured ones on the south-west side.")
    # ---- pilasters
    corner(w, FL, 0, SW + .36); corner(w, FR, 1, NE + .38); corner(w, RN, 0, NE + .38); corner(w, RS, 1, SW + .36); corner(w, WE, 0, WG + .365, width=.96); corner(w, WE, 1, WG + .365, width=.96)
    for x in (2.03, -2.88): strip(WE, ux(WE, x), WG + .365)
    strip(WS, uy(WS, 15.62), WG + .365, .95); strip(WN, uy(WN, 15.62), WG + .365, .95)
    # ---- downpipes: out of the soffit, back to the wall, over the torus
    for f, x, z0, zj in ((FL, -21.27, -.2, SW + .42), (FL, -8.18, .3, SW + .42), (FR, 7.78, .5, NE + .44), (FR, 19.14, .3, NE + .44), (WS, .84, -2.4, WG + .42), (WN, .84, -1.2, WG + .42)):
        with f.on(ux(f, x) if f in (FL, FR) else uy(f, x)) as p: p.downpipe(z0, 10.72, mat=DK, kind="square", r=.05, off=.14, head=False, jog=(zj, .11)); p.pipe([(0, -.14, 10.70), (0, -.50, 10.98), (0, -.50, 11.20)], .062, DK, n=(4, 4, 0), caps=False)
    return w


def ivy_corbel(p):
    """Two scrolled leaf brackets over the middle arch of the south-west end (1.4 m wide, photographs of 1926 and 1958)."""
    for s in (-1, 1):
        with p.at(s * .465, 0, 0) as q:
            q.box(-.235, .235, -.20, 0, 7.46, 7.55, W, skip="B", lod=MID); q.slab([(0, 7.46), (0, 6.45), (-.05, 6.47), (-.11, 6.62), (-.09, 6.85), (-.13, 7.15), (-.175, 7.46)], -.20, .20, W, lod=MID)
            for z, r in ((6.62, .10), (7.32, .12)):
                with q.at(0, -.145 if z > 7 else -.10, z) as t: t.put(_star(r))
    p.box(-.23, .23, -.07, 0, 6.95, 7.12, W, skip="B", lod=FINE); p.plate([(-.09, 6.45), (.09, 6.45), (.15, 6.95), (-.15, 6.95)], .06, W, lod=FINE); p.box(-.23, .23, -.12, 0, 7.30, 7.42, W, skip="B", lod=FINE)


def _star(r, n=10):
    p = Part(); t = np.linspace(0, 2 * np.pi, n + 1)[:-1]; k = np.where(np.arange(n) % 2 == 0, 1.0, .55); R = np.c_[np.cos(t) * r * k * 1.5, np.zeros(n), np.sin(t) * r * k]
    for i in range(n): p.tris(np.array([[0, -.05, 0], R[i], R[(i + 1) % n]]), [(0, 1, 2)], W, crease=5, lod=FINE)
    return p


# ---------------------------------------------------------------------------------------------- base courses
def base(b):
    o = PROUD; J = HW - .06; xl, xr, yi = AX - J, AX + J, Y0 + DEEP
    gr = lambda *q: float(min(b.ground(x, y) for x, y in q)) - .45                                                                       # each wall goes well into the drawn ground
    lo = b.walls([(WX0 - o, Y1 + o), (X0 - o, Y1 + o), (X0 - o, Y0 - o), (XP, Y0 - o), (xl, Y0 - o), (xl, yi)], z1=[SW + .3, SW + .3, SW + .3, NE + .34, NE + .34], z0=[gr((-7, 0), (-15, 0), (-22.6, 0)), gr((-23, -2), (-23, -10), (-23, -18)), gr((-22.5, -19), (-12, -19), (-4, -19)), .2, FLOOR - .1], mat=ST, closed=False, name="base sw", shadow=False)
    hi = b.walls([(xr, yi), (xr, Y0 - o), (X1 + o, Y0 - o), (X1 + o, Y1 + o), (WX1, Y1 + o)], z1=NE + .34, z0=[FLOOR - .1, .1, gr((22.2, -18), (22.2, -10), (22.2, -2)), gr((6.5, 0), (14, 0), (21.6, 0))], mat=ST, closed=False, name="base ne", shadow=False)
    wg = b.walls([(WX1 + o, Y1 + o), (WX1 + o, WY + o), (WX0 - o, WY + o), (WX0 - o, Y1 + o)], z1=WG + .33, mat=ST, closed=False, name="base wing", shadow=False)
    for f in lo.sides[:3]: f.zone(SW - .41, 9, W)
    for f in list(lo.sides[3:]) + list(hi.sides): f.zone(FLOOR, 9, W)
    for f in hi.sides[1:3]: f.zone(-9, .69, "concrete_smooth")                                                                              # the footing shows at the north corner
    for f in wg.sides: f.zone(WG - .38, 9, W)
    hi.band(NE, TORUS, W, tol=(0, .02, .2)); wg.band(WG, TORUS.scaled(1, .91), W, tol=(0, .02, .2))
    R, B, F, V, IN = lo.sides; lo.band(SW, TORUS.scaled(1, .9), W, sides=[R, B], tol=(0, .02, .2)); b.sweep([(xl, Y0 - o), (xl, yi)], TORUS, W, z=NE, cut=((1, 1, 0), None), tol=(0, .02, .2)); b.sweep([(X0 - o, Y0 - o), (XP - 1.6, Y0 - o)], TORUS, W, z=SW, cut=((1, 1, 0), None), tol=(0, .02, .2))
    b.surround([(xl, NE), (XP, NE), (XP, SW), (XP - 1.6, SW)], swap(TORUS), W, y=Y0 - o, lod=ALL, cut=((-1, 1, 0), None), tol=(0, .02, .2))                                      # left of the arch the torus steps down to the lower level
    # ---- sunk panels in the stucco foot of the south-west end
    for a, c in ((-1.99, -4.625), (-5.17, -6.725), (-7.275, -8.52), (-9.10, -10.63), (-11.18, -12.40), (-12.94, -14.49), (-15.15, -17.78)): B.put(Panel(a - c, 1.17, ST, .035), B.u_of(X0 - o, (a + c) / 2), -1.205)
    R.put(Panel(2.43, 1.17, ST, .035), R.u_of(-21.02, Y1), -1.205)
    b.note("Convocation Hall: the sunk panels in the foot of the south-west end are measured on photographs of 1926 and 1958; how much of them the ground covers today is not known.")
    return lo, hi, wg


# ---------------------------------------------------------------------------------------------- entrance
class Porch(Void):
    """The arch of the entrance porch; only its first marble strip is lined by the kit, the rest is drawn as relief."""
    first = .465
    def _build(self, p, mat): d = self.depth; self.depth = self.first; super()._build(p, mat); self.depth = d


class Screen(Window):
    """The metal screen at the back of the porch: border of narrow panes with star-shaped ornaments round an arched field of five interlaced lights, double door."""
    def __init__(self): super().__init__(2 * HW, 10.28 - FLOOR, shape="round", frame=.116, mat=PT, depth=.05, use="lobby", segs=(28, 12, 6), reveal=PK)
    def _cells(self): return [], [(0, 1)]
    foot = False
    def fill(self, p, mat):
        z = lambda v: v - FLOOR; m = self.mat; y, g = 0.0, .05; S = z(SPRING); R1, RB, Ri = HW - .058, 1.4375, 1.79; G = self.glass
        self.depth, d = y, self.depth; super().fill(p, mat); self.depth = d
        bar = lambda x0, z0, x1, z1, w, dy=.006, dk=None: p.mbar(x0, z0, x1, z1, w, y + dy, g if dk is None else dk, m)
        # ---- border strip
        for s in (-1, 1):
            bar(s * RB, 0, s * RB, S, .12, .001); a, c = sorted((s * (RB + .06), s * (HW - .10))); mid = s * Ri; p.quad((a, y + .012, 0), (c, y + .012, 0), (c, y + .012, z(2.25)), (a, y + .012, z(2.25)), W, lod=MID); bar(a, z(2.285), c, z(2.285), .10)
            cuts = [2.335]
            for zc in (3.74, 5.17, 6.60):
                for e in (-1, 1): bar(a, z(zc) + e * .1625, c, z(zc) + e * .1625, .05)
                self._star(p, lambda u, v, zc=zc: (mid + u * (c - a) / 2, z(zc) + v * .1375), y + .012, g, m, (-1, 1)); cuts += [zc - .1625, zc + .1625]
            bar(a, z(8.08), c, z(8.08), .10); bar(a, z(8.29), c, z(8.29), .05); bar(a, z(7.87), c, z(7.87), .05); self._star(p, lambda u, v: (mid + u * (c - a) / 2, z(8.13) + v * .135), y + .012, g, m, (1,)); self._star(p, lambda u, v: (mid + u * (c - a) / 2, z(8.03) + v * .135), y + .012, g, m, (-1,))
            bar(a, z(2.485), c, z(2.485), .05); self._star(p, lambda u, v: (mid + u * (c - a) / 2, z(2.335) + v * .125), y + .012, g, m, (1,)); cuts += [7.87]; cuts[0] = 2.485
            for lo, hi in zip(cuts[0::2], cuts[1::2]): bar(mid, z(lo) + .025, mid, z(hi) - .025, .055, .010); p.panes((a, mid, c), (z(lo), z(hi)), g, G)
            for lo, hi in ((2.335, 2.485), (3.5775, 3.9025), (5.0075, 5.3325), (6.4375, 6.7625), (7.87, 8.29)): p.panes((a, c), (z(lo), z(hi)), g, G)
        p.marc(0, S, RB, .12, 0, 180, y + .001, g, m, n=24); K = [(5.5, 39.6), (51.4, 84.0), (96.0, 128.6), (140.4, 174.5)]; ri, ro = RB + .06, R1 - .058
        for t0, t1 in K: p.marc(0, S, Ri, .055, t0, t1, y + .010, g, m, n=8); [p.pane(sector(0, S, q0, q1, t0, t1, 6), g, G, k=t0 + q0) for q0, q1 in ((ri, Ri), (Ri, ro))]
        ray = lambda t, w: bar(np.cos(np.radians(t)) * ri, S + np.sin(np.radians(t)) * ri, np.cos(np.radians(t)) * (ro + .02), S + np.sin(np.radians(t)) * (ro + .02), w)
        for t in (39.6, 51.4, 128.6, 140.4, 84.0, 96.0): ray(t, .05)
        ray(90, .10)
        polar = lambda t0, t1: (lambda u, v: ((ri + ro) / 2 * np.cos(np.radians((t0 + t1) / 2 + v * (t1 - t0) / 2 * .85)) + u * (ro - ri) / 2 * np.cos(np.radians((t0 + t1) / 2 + v * (t1 - t0) / 2 * .85)), S + ((ri + ro) / 2 + u * (ro - ri) / 2) * np.sin(np.radians((t0 + t1) / 2 + v * (t1 - t0) / 2 * .85))))
        for t0, t1 in ((39.6, 51.4), (128.6, 140.4)): self._star(p, polar(t0, t1), y + .012, g, m, (-1, 1)); p.pane(sector(0, S, ri, ro, t0, t1, 3), g, G, k=t0)
        for t0, t1, e in ((84.0, 90, -1), (90, 96, 1)):
            q = (lambda t0, t1, e: (lambda u, v: (((ri + ro) / 2 + u * (ro - ri) / 2) * np.cos(np.radians(90 + v * 5.2)), S + ((ri + ro) / 2 + u * (ro - ri) / 2) * np.sin(np.radians(90 + v * 5.2)))))(t0, t1, e); self._star(p, q, y + .012, g, m, (e,)); p.pane(sector(0, S, ri, ro, t0, t1, 2), g, G, k=t0)
        # ---- field: interlaced lights, solid band, transom, door
        f = z(5.168); w5 = RB - .06; reg = Polygon(np.r_[[(-w5, f), (w5, f)], arc_pts(0, S, w5, 0, 180, 24)]); L = []
        for x in (-.8625, -.2875, .2875, .8625): bar(x, f, x, S, .06, .008); L.append(LineString([(x, f - .1), (x, S + 1e-4)]))
        for c, a0, a1 in arcs(5, RB): p.marc(c, S, RB, .055, a0, a1, y + .010, g, m, n=9); L.append(LineString(arc_pts(c, S, RB, a0, a1, 9)))
        lights(p, reg, L, g, G, 5.0)
        p.quad((-w5, y + .006, z(4.642)), (w5, y + .006, z(4.642)), (w5, y + .006, f), (-w5, y + .006, f), m, lod=MID); p.box(-w5 + .06, w5 - .06, y - .025, y + .006, z(4.75), z(5.06), m, skip="B", lod=FINE); p.box(-w5, w5, y - .02, y + .006, z(5.13), z(5.168), m, skip="B", lod=FINE)
        bar(-w5, z(4.088), w5, z(4.088), .136, .003)
        X = [-w5, -.95, -.81, -.313, -.262, .262, .313, .81, .95, w5]
        for x, w in ((-.88, .14), (-.2875, .05), (.2875, .05), (.88, .14)): bar(x, z(4.156), x, z(4.642), w, .004)
        for i in range(0, 10, 2): p.panes(X[i:i + 2], (z(4.156), z(4.642)), g, G)
        for s in (-1, 1):
            a, c = sorted((s * .95, s * w5)); p.panes((a, c), (z(1.867), z(4.02)), g, G); p.quad((a, y + .012, 0), (c, y + .012, 0), (c, y + .012, z(1.867)), (a, y + .012, z(1.867)), m, lod=FINE); bar(s * .895, 0, s * .895, z(4.02), .11, .003)
            x0, x1 = sorted((s * .004, s * .84)); yd = y + .012; p.frame(x0, x1, .012, z(4.02), (.15 if s < 0 else .14, .14 if s < 0 else .15, .24, .13), yd, g, m, lod=FINE); xa, xb = x0 + (.15 if s < 0 else .14), x1 - (.14 if s < 0 else .15); p.mbar(xa, z(2.52), xb, z(2.52), .22, yd, g, m); p.panes((xa, xb), (z(2.63), z(3.89)), g, G); p.panes((xa, xb), (z(1.77), z(2.41)), g, G)
            hx = s * .075; p.pipe([(hx, yd, z(2.32)), (hx, yd - .055, z(2.32)), (hx, yd - .055, z(2.58)), (hx, yd, z(2.58))], .011, "aluminium", n=(6,), caps=False, lod=FINE); p.disc(hx, yd, z(2.72), .02, .008, "aluminium", 8)
            for q in (.2, 1.2, 2.2): p.box(s * .84 - .011, s * .84 + .011, yd - .02, yd, q, q + .1, "aluminium", skip="B", lod=FINE)
        p.box(-.86, .86, -.05, .05, 0, .014, "bronze_dark", skip="BD", lod=FINE); p.mark("door", 0, 0, 0, w=1.68, button=True, reader=True, glass=True, h=2.49)
        # ---- from afar
        o = [(-w5, f), (w5, f)] + arc_pts(0, S, w5, 0, 180, 10).tolist(); p.pane(o, y - .004, G, lod=(1,))
        for i in (0, 2, 4, 6, 8): p.quad((X[i], y - .004, z(4.156)), (X[i + 1], y - .004, z(4.156)), (X[i + 1], y - .004, z(4.642)), (X[i], y - .004, z(4.642)), G, lod=(1,))
        for s in (-1, 1):
            for x0, x1, z0, z1 in ((.95, w5, 1.867, 4.02), (.16, .69, 1.78, 3.89), (1.51, 2.05, 2.5, 7.9)): a, c = sorted((s * x0, s * x1)); p.quad((a, y - .004, z(z0)), (c, y - .004, z(z0)), (c, y - .004, z(z1)), (a, y - .004, z(z1)), G, lod=(1,))
        p.pane(sector(0, S, ri, ro, 6, 174, 10), y - .004, G, lod=(1,))

    def _star(self, p, at, y, yb, m, halves):
        """Four quarter arcs from the corners of a box leave a star-shaped light; `halves` picks the upper (1) or lower (-1) pair."""
        t = np.linspace(0, np.pi / 2, 6); w = .10
        for e in halves:
            for s in (-1, 1):
                c0 = np.array([at(s * (1 - np.cos(q) * 1.0), e * (1 - np.sin(q) * 1.0)) if True else 0 for q in t]); c0 = np.array([at(s * (1 - np.cos(q)), e * (np.sin(q) * -1 + 1)) for q in t]); d = np.gradient(c0, axis=0); n = np.c_[-d[:, 1], d[:, 0]]; n /= np.linalg.norm(n, axis=1)[:, None]; A, B = c0 - n * .016, c0 + n * .016
                G = np.stack([np.c_[A[:, 0], np.full(6, y), A[:, 1]], np.c_[B[:, 0], np.full(6, y), B[:, 1]]], 1); u = np.cross(G[1, 0] - G[0, 0], G[0, 1] - G[0, 0]); p.grid(G if u[1] < 0 else G[::-1], m, lod=FINE)


class Lining:
    """Inner surface of the porch unrolled: s = arc length from the floor level zero (z on the jambs, then along the vault), d = depth from the wall face."""
    def __init__(self, p, side): self.p, self.side = p, side
    def at(self, s, d, h=0.0):
        s, d = np.asarray(s, float), np.asarray(d, float); a = np.maximum(s - SPRING, 0) / HW; r = HW - h
        x, z = np.where(s <= SPRING, r, np.cos(a) * r), np.where(s <= SPRING, s, SPRING + np.sin(a) * r); n = np.stack([-np.where(s <= SPRING, 1.0, np.cos(a)) * self.side, np.zeros_like(a), -np.where(s <= SPRING, 0.0, np.sin(a))], -1)
        return np.stack([AX + x * self.side, Y0 + d, z], -1), n
    def _cut(self, g, step):
        x0, y0, x1, y1 = g.bounds
        if x1 <= SPRING + 1e-6: return [g]
        c = [x0] + [q for q in np.arange(SPRING, x1 + step, step) if x0 + 1e-6 < q < x1 - 1e-6] + [x1]; out = []
        for a, e in zip(c[:-1], c[1:]): q = g.intersection(box(a, y0 - 1, e, y1 + 1)); out += [k for k in getattr(q, "geoms", [q]) if k.geom_type == "Polygon" and k.area > 1e-7]
        return out
    def skin(self, g, h, mat, lod=FINE, step=.19, tint=None):
        """A flat field of the relief: polygon in (s, d) standing h proud."""
        for k in getattr(g, "geoms", [g]):
            for q in self._cut(k, step):
                r = [np.array(q.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in q.interiors]; r[0] = r[0] if q.exterior.is_ccw else r[0][::-1]; V = np.vstack(r); I = np.asarray(earcut2(r)).reshape(-1, 3); X, N = self.at(V[:, 0], V[:, 1], h)
                t = I[0]; u = np.cross(X[t[1]] - X[t[0]], X[t[2]] - X[t[0]]); I = I if u @ N[t[0]] > 0 else I[:, ::-1]; self.p.emit(X, I, N, V[:, [1, 0]], mat, tint, None, lod)
    def edge(self, g, h0, h1, mat, lod=FINE, step=.19, sunk=False):
        """Sides of a raised (h1 > h0) or sunk field."""
        for k in getattr(g, "geoms", [g]):
            for ring in [k.exterior] + list(k.interiors):
                r = np.array(ring.coords)
                for a, c in zip(r[:-1], r[1:]):
                    n = max(1, int(np.ceil(abs(c[0] - a[0]) / step))) if max(a[0], c[0]) > SPRING + .01 else 1; t = np.linspace(0, 1, n + 1)[:, None]; q = a + (c - a) * t; A, N = self.at(q[:, 0], q[:, 1], h0); B, _ = self.at(q[:, 0], q[:, 1], h1)
                    mid = (a + c) / 2; d = np.array([c[1] - a[1], a[0] - c[0]]) * 1e-3 / max(np.linalg.norm(c - a), 1e-9); inside = k.contains(Point(mid + d)); G = np.stack([A, B], 1); f = np.cross(G[1, 0] - G[0, 0], G[0, 1] - G[0, 0]); o3, _ = self.at(*(mid + d * 100), h0); m3, _ = self.at(*mid, h0); want = (o3 - m3) * (-1 if inside != sunk else 1)
                    self.p.grid(G if f @ want > 0 else G[::-1], mat, lod=lod)
    def raised(self, g, h, mat, h0=0.0, lod=FINE): self.skin(g, h, mat, lod); self.edge(g, h0, h, mat, lod)


def stadium(s, d, a, r, n=6): """Oblong with round ends, along s."""; return LineString([(s - a, d), (s + a, d)]).buffer(r, n)


def notched(s, d, a, c): """Square with a step cut out of every corner."""; e = a - c; return Polygon([(s - a, d - e), (s - e, d - e), (s - e, d - a), (s + e, d - a), (s + e, d - e), (s + a, d - e), (s + a, d + e), (s + e, d + e), (s + e, d + a), (s - e, d + a), (s - e, d + e), (s - a, d + e)])


def porch(b, w):
    """Vaulted porch, 2.4 m deep: pink marble, a broad band of terracotta strapwork with an oval window on each side, the glazed screen at its back."""
    FR = w[1]; u = FR.u_of(AX, Y0); op = Porch(2 * HW, 10.28 - FLOOR, shape="round", depth=DEEP, reveal=PK, segs=(28, 12, 6), surround=(P.flat(.02, .004), PK)); n = FR.recess(op, u, FLOOR); n.zone(0, 12, PK); n.put(SC, n.L / 2, FLOOR)
    top = SPRING + HW * np.pi / 2; d0, d1, dm = .465, 2.085, 1.275; E = 8.525; oval = stadium(E, dm, .345, .24)
    with b.at() as p:
        for side in (-1, 1):
            L = Lining(p, side); half = box(3.01, d0, top, d1); hole = oval.buffer(.03, 6)
            # ---- marble strips, plain block and moulding under the band
            L.skin(box(FLOOR, d0, 2.69, d1), 0, PK, MID); L.skin(box(FLOOR, d1, top, DEEP), 0, PK, MID, .38); L.skin(half.difference(hole), .004, TC, FINE); L.skin(half, .004, TC, (1,), .57); L.skin(half, .004, TC, (2,), 1.8); L.skin(box(FLOOR, d1, top, DEEP), 0, PK, FAR, 1.8); L.skin(box(FLOOR, d0, 2.69, d1), 0, PK, FAR)
            L.raised(box(2.69, d0 - .02, 2.83, d1 + .02), .035, TC); xj = AX + side * HW
            path = [(xj, Y0 + d0), (xj, Y0 + d1)] if side < 0 else [(xj, Y0 + d1), (xj, Y0 + d0)]; b.sweep(path, Profile(0, 0).to(.02, 0).torus(.075, .04, 3).by(.012).by(0, .012).cavetto(-.03, .055, 3).by(0, .02).to(0, .18), TC, z=2.83, lod=FINE)
            # ---- rope borders with a fillet beside them
            for d, k in ((d0 + .035, 1), (d1 - .035, -1)):
                S = np.r_[np.linspace(3.01, SPRING, 3), np.linspace(SPRING, top, 13)[1:]]; T = np.radians([0, 60, 120, 180]); G = np.stack([L.at(S, np.full(len(S), d - np.cos(t) * .035), .004 + np.sin(t) * .034)[0] for t in T], 1); p.grid(G if side * 1 > 0 else G[::-1], TC, lod=FINE)
                L.raised(box(3.01, d + k * .105 - .012, top, d + k * .105 + .012), .018, TC, .004)
            # ---- strapwork: notched squares and oblongs in turn, frames and rosettes beside them
            for i in range(5):
                s = 3.61 + i * 1.9775; clip = box(3.05, 0, top - 1e-4, 3); g = lambda q: q.intersection(clip)
                L.raised(g(notched(s, dm, .245, .075)), .020, TC, .004); L.raised(g(notched(s, dm, .325, .085).difference(notched(s, dm, .290, .080))), .030, TC, .004)
                for e in (-1, 1): r = box(s - .43, dm + e * .505 - .095, s + .43, dm + e * .505 + .095); L.raised(g(r.difference(r.buffer(-.028, join_style=2))), .022, TC, .004)
                if i == 4: break
                s += .98875; win = abs(s - E) < .2; r = .25
                if not win: L.raised(stadium(s, dm, .315, .245), .022, TC, .004); L.raised(stadium(s, dm, .315, .325).difference(stadium(s, dm, .315, .285)), .034, TC, .004)
                for e in (-1, 1):
                    L.raised(stadium(s, dm + e * .50, .0, .075, 3), .040, TC, .004)
                    for q in (-1, 1): L.raised(box(s + q * .27 - .09, dm + e * .50 - .10, s + q * .27 + .09, dm + e * .50 + .10), .020, TC, .004); L.raised(box(s + q * .425 - .017, dm + e * .33 - (.05 if e > 0 else .30), s + q * .425 + .017, dm + e * .33 + (.30 if e > 0 else .05)), .026, TC, .004)
            # ---- the oval window
            L.raised(oval.buffer(.085, 6).difference(hole), .045, TC, .004); L.edge(hole, .045, -.24, TC, sunk=True); L.skin(hole, -.24, "glass_window", FINE); ring = oval.buffer(.03, 6).difference(oval.buffer(-.045, 6)); L.skin(ring, -.225, PT); L.edge(ring, -.24, -.225, PT)
            for q in (-1, 1): L.raised(box(E - .345, dm + q * .10 - .012, E + .345, dm + q * .10 + .012), -.222, PT, -.24); L.raised(box(E + q * .345 - .02, dm - .24, E + q * .345 + .02, dm + .24), -.220, PT, -.24)
    b.poly([(AX - HW, Y0 - .1, FLOOR), (AX + HW, Y0 - .1, FLOOR), (AX + HW, Y0 + DEEP, FLOOR), (AX - HW, Y0 + DEEP, FLOOR)], W); b.collide_quad((AX - HW, Y0 - .1, FLOOR), (AX + HW, Y0 - .1, FLOOR), (AX + HW, Y0 + DEEP, FLOOR), (AX - HW, Y0 + DEEP, FLOOR))
    b.note("Convocation Hall: the strapwork of the porch follows the photographs in size and order of its fields; the leaf work between them is left out.")


SC = Screen()


# ---------------------------------------------------------------------------------------------- steps, landing and ramp of 2018
def approach(b):
    z = FLOOR; yl, run, rise = -20.15, .32, .134; xa, xb = -2.95, 1.05; lo = .3; rail = lambda q, **kw: b.handrail(q, h=.865, r=.021, mat=BK, **kw)
    with b.at((xa + xb) / 2, Y0, z) as p: p.steps(xb - xa, 5, rise=rise, run=run, mat=W, landing=Y0 - yl, below=.4)
    y1 = yl - 4 * run; zt = z - 4 * rise; yb = yl - 3 * run                                                                                    # the lowest step runs on in front of the blocks at both sides
    for x0, x1 in ((XP - .10, xa), (xb, xb + .28)): b.box(x0, x1, y1 - .02, yb, lo, zt, W, skip="DB"); b.collide_box(x0, x1, y1, yb, lo, zt)
    for x0, x1 in ((XP, xa), (xb, 1.80)): b.box(x0, x1, yb, Y0 - PROUD, lo, z - .085, W, skip="TDB"); b.box(x0 - .02, x1 + .02, yb - .025, Y0 - PROUD, z - .085, z, W, skip="B"); b.collide_box(x0, x1, yb, Y0, lo, z)
    for x in (-2.35, -1.05, .28): rail([(x, y1 - .42, zt - rise), (x, yl - .02, z), (x, yl + .55, z)], posts=(.0, .88, 1.87, 2.42), end=.12)
    # ---- upper run along the wall, platform, lower run back
    xr, xp, xq, xe, zp, zg = 1.80, 8.40, 10.30, 4.40, .96, .885; yo, yi, yf = -20.20, Y0 - .30, -22.05
    b.ramp((xr, (yo + yi - .02) / 2 + .1, z), (xp, (yo + yi - .02) / 2 + .1, zp), yi - yo + .2, "step_concrete", curb=0, side_mat=W)
    b.terrace([(xp, yf), (xq, yf), (xq, Y0 - PROUD), (xp, Y0 - PROUD)], zp, "step_concrete", wall_mat="step_concrete", coping=False); b.ramp((xp, (yo + yf) / 2, zp), (xe, (yo + yf) / 2, zg), yo - yf, "step_concrete", curb=0)
    low = lambda q: b.pipe([(x, y, h + .14) for x, y, h in q], .012, BK, n=(6, 3, 0), caps=False); zr = lambda x: np.interp(x, (xr, xp), (z, zp)); zl = lambda x: np.interp(x, (xe, xp), (zg, zp))
    for q, ps in (([(1.62, -18.57, z), (xr, -18.57, z), (xp, -18.57, zp), (9.30, -18.57, zp)], (.2, 1.27, 2.32, 3.4, 4.46, 5.53, 6.6, 7.68)), ([(1.55, yo + .07, z), (xr, yo + .07, z), (7.2, yo + .07, zr(7.2))], (.05, 1.15, 2.35, 3.5, 4.6, 5.62)),
                  ([(4.44, yo - .09, zl(4.44)), (xp, yo - .09, zp)], (0, 1.08, 2.14, 3.17, 3.95)), ([(4.44, yf + .10, zl(4.44)), (xp, yf + .10, zp), (xq - .10, yf + .10, zp), (xq - .10, -18.75, zp)], (0, 1.08, 2.14, 3.17, 4.04, 4.85, 5.75, 6.9, 8.0, 9.05))): rail(q, posts=ps, end=.14 if q[0][0] < 5 and q[0][1] < -20.1 else .0); low(q)
    b.note("Convocation Hall: ramp, platform and railings of 2018 are measured to about 10 cm from two photographs; tread depth and the ends of the lowest step are a reading of partly hidden edges.")


def roof(b, w):
    r = b.roof(EAVE, z=11.25, stages=[stage(run=.8, rise=.10), stage(pitch=18.15)], pitches={3: 17.6, 5: 17.6, 4: 21.0}, mat="roof_tile_flat")
    eaves(b, w, r)
    for x, y, a, c, h in ((-12.27, -8.16, 1.76, 1.8, .77), (-5.61, -8.88, 1.3, 1.4, 1.1), (3.8, -6.41, 1.7, 2.0, 1.94), (11.56, -8.15, 1.8, 1.6, .82)):
        with b.at(x, y, r.height(x, y)) as p: s = max(.35, h - .3); p.box(-a / 2 + .12, a / 2 - .12, -c / 2 + .12, c / 2 - .12, -.8, s, "copper_brown", skip="TD", lod=ALL); p.box(-a / 2 + .2, a / 2 - .2, -c / 2 + .2, c / 2 - .2, s, h - .06, "shadow_void", skip="TD", lod=FINE); p.box(-a / 2, a / 2, -c / 2, c / 2, h - .08, h, "copper_brown", lod=ALL)
    b.note("Convocation Hall: size and place of the four roof ventilators are from the lidar, their form from one far photograph.")
    return r


def build():
    b = Building("convocation-hall", "Convocation Hall", osm=["way/41109070"], origin=(-83, 12), angle=36.15, floors=(-1.6, 1.53, 7.2))
    w = walls(b); base(b); porch(b, w); roof(b, w); approach(b); return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
