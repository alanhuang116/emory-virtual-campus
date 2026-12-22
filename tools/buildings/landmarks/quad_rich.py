"""Rich Memorial Building (Philip Shutze, 1947) with the extension of about 1973 behind it. Emory no. 1720, OSM relation/1629348.

Frame: x runs to the right (south) along the west front, x = 0 is the axis of its pavilion, y = 0 the wall of the wings, y goes east through the main block (15.2 m) and the
extension (43 m), z = world height. Roof planes and plan of the extension from the 2018 lidar; west front, steps, door and eaves from eight solved photographs (poses/rich.json):
1-3 cm. South face of the extension from one oblique photograph and the lidar (0.2 m); its undercroft and court from two photographs without a map (0.3-0.5 m); its north and
east sides from two aerials: walls and drum are right, the windows of the east side are a guess."""
import copy, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from kit import *
from kit.mesh import prism_mesh

WH, LS, BZ, GL, PW, CU, SL, SV, ST, RM = "stucco_bright", "stucco_taupe", "bronze_dark", "glass_window", "paint_white", "copper_aged", "roof_slate", "shadow_void", "step_granite", "roof_membrane"
BS, INK, GR = "stucco_cream", "metal_taupe", "roof_gravel"                 # painted base, letters, flat roofs of the extension
XS, PX, PY, YB = 19.03, 5.06, -.42, 15.20                                # half length, half width and front of the pavilion, east wall of the main block
BAYS, PAV = (7.11, 10.32, 13.53, 16.74), (-3.20, 0, 3.20)                # window axes from the middle of the front
ENDS = (2.80, 6.00, 9.20, 12.40)                                         # the same on the two short sides (y)
V1, V2, V3 = -.07, 3.80, 8.25                                            # sills of the three floors
BED, TOP = 10.885, 11.42                                                 # foot and upper edge of the main cornice
RAKE, APEX = .404, 13.70                                                 # slope of the pediment, upper edge of its cornice in the middle
SOF, FL, PLAZA = 2.16, -.88, -1.21                                       # extension: soffit of the passage, brick floor of the court, ground outside
X0, X1, XB, YW, YE, YF = -9.50, 12.20, 9.70, 17.20, 26.95, 43.0          # extension: north wall, south face, south face behind the passage, west, end of the front box, east
CX0, CX1, CY0, CY1 = -2.50, 4.00, 24.50, 33.50                           # court

LOWER = Profile(0, 0).to(.035, 0).to(.035, .04).to(.05, .045).to(.05, .06).cavetto(.055, .11, n=4).to(.12, .175).to(.12, .255).to(.15, .27).to(.15, .305).to(.51, .305).to(.51, .315).to(.53, .315).to(.53, .385).to(0, .42)
CROWN = Profile(.40, .384).to(.545, .384).to(.545, .405).to(.565, .41).to(.565, .42).cavetto(.05, .08, n=3).to(.625, .50).to(.625, .535).to(.48, .54).to(.48, .37).to(-.30, .365)
R_LOW = Profile(.31, .12).to(.305, .12).to(.27, .15).to(.255, .12).to(.17, .12).to(.17, .105).to(.06, .05).to(.045, .05).to(.04, .035).to(0, .035).to(0, 0)   # bed of the raking cornice: (up the slope, out)
R_TOP = Profile(.54, -.20).to(.54, .48).to(.535, .625).to(.50, .625).to(.46, .578).to(.42, .565).to(.41, .565).to(.405, .545).to(.385, .545).to(.385, .53).to(.315, .53).to(.315, .51).to(.305, .51).to(.305, 0)
BASE = Profile(.03, -1.7).to(.03, -.02).to(.012, 0).to(0, 0)


# ------------------------------------------------------------------------------------------------ glazing
def rect(q, y): return [(q[0], y, q[2]), (q[1], y, q[2]), (q[1], y, q[3]), (q[0], y, q[3])]


def plate(p, out, y, holes, back, mat, glass=None, lod=FINE):
    """Board in the plane y with rectangular holes whose sides run `back` deep, glass at their bottom."""
    p.poly(rect(out, y), mat, holes=[rect(q, y)[::-1] for q in holes], lod=lod)
    for q in holes:
        I, K = rect(q, y), rect(q, y + back)
        for k in range(4): j = (k + 1) % 4; p.quad(I[k], I[j], K[j], K[k], mat, lod=lod)
        if glass: p.panes(q[:2], q[2:], y + back, glass, lod=lod)


class Bronze(Window):
    """Fixed bronze window of the 1970s: one pane in a sash of its own, on the upper floors a narrow light above it. bar: lower and upper edge of the transom."""
    def __init__(self, w, h, bar=None, **kw): super().__init__(w, h, mat=BZ, **{"depth": .13, "sill": dict(h=.12, out=.12, ext=.10, mat=LS), **kw}); self.bar = bar
    def _cells(self): a = self.w / 2 - .11; b = self.bar; return [(-a, a)], [(.16, self.h - .08)] if not b else [(.16, b[0] - .035), (b[1], self.h - .045)]
    def inset2(self): return .10
    def fill(self, p, mat):
        a, H, y, b = self.w / 2, self.h, self.depth, self.bar; z1 = b[0] if b else H - .045; i = a - .045
        plate(p, (-a, a, 0, H), y, [(-i, i, .05, z1)] + ([(-i, i, b[1], H - .045)] if b else []), .035, BZ)
        if b: p.panes((-i, i), (b[1], H - .045), y + .035, self.glass)
        p.frame(-i, i, .05, z1, (.065, .065, .11, .035), y + .035, y + .075, BZ, lod=FINE); p.panes((-i + .065, i - .065), (.16, z1 - .035), y + .075, self.glass)
        p.quad(*rect((-a, a, 0, H), y + .055), BZ, lod=(1,)); [p.quad(*rect((*x, *z), y), self.glass, lod=(1,)) for x in self._cells()[0] for z in self._cells()[1]]
        p.quad(*rect((-a + .09, a - .09, .12, H - .07), 0), self.glass, lod=FAR)


class Ribbon(Window):
    """Shopfront or window band of equal bronze lights. doors: numbers of the lights that are door leaves; sill: height of a closed strip at the foot."""
    foot_edge = False
    def __init__(self, w, h, n, *, foot=.10, bar=None, doors=(), m=.06, **kw): super().__init__(w, h, mat=BZ, **{"depth": .10, "use": "lobby", **kw}); self.n, self.low, self.bar, self.doors, self.m = n, foot, bar, tuple(doors), m
    def _cells(self): a, m = self.w / 2 - .05, self.m / 2; s = np.linspace(-a, a, self.n + 1); return [(s[k] + (m if k else 0), s[k + 1] - (m if k < self.n - 1 else 0)) for k in range(self.n)], [(self.low, self.h - .06)] if not self.bar else [(self.low, self.bar - .03), (self.bar + .03, self.h - .06)]
    def inset2(self): return .08
    def fill(self, p, mat):
        a, H, y = self.w / 2, self.h, self.depth; X, Z = self._cells(); plate(p, (-a, a, 0, H), y, [(*x, *z) for x in X for z in Z], .06, BZ, self.glass)
        for k in self.doors:
            x0, x1 = X[k]; top = Z[0][1]; p.frame(x0 + .005, x1 - .005, .012, top, (.09, .09, .22, .09), y - .008, y + .05, BZ, lod=FINE); s = 1 if (k + 1 in self.doors) else -1; xh = x1 - .07 if s > 0 else x0 + .07
            p.pipe([(xh, y - .008, .85), (xh, y - .06, .85), (xh, y - .06, 1.20), (xh, y - .008, 1.20)], .012, "aluminium", n=(5, 0, 0), caps=False, lod=FINE)
        if self.doors: u = (X[self.doors[0]][0] + X[self.doors[-1]][1]) / 2; p.box(X[self.doors[0]][0], X[self.doors[-1]][1], y - .10, y + .05, 0, .012, BZ, skip="BD", lod=FINE); p.mark("door", u, 0, 0, w=round(X[self.doors[-1]][1] - X[self.doors[0]][0], 2), button=True, reader=True, glass=True, h=Z[0][1])
        p.quad(*rect((-a, a, 0, H), y + .05), BZ, lod=(1,)); [p.quad(*rect((*x, *z), y), self.glass, lod=(1,)) for x in X for z in Z]; p.quad(*rect((-a + .06, a - .06, self.low, H - .06), 0), self.glass, lod=FAR)


W1, W2, W3 = Bronze(1.38, 2.27, use="hall"), Bronze(1.38, 2.93, (2.17, 2.33), use="hall"), Bronze(1.38, 2.24, (1.75, 1.89), use="hall")
S2 = dict(h=.09, out=.07, ext=.07, mat=BZ)
E2, E3 = Bronze(1.38, 2.79, (2.10, 2.25), sill=S2, depth=.07, use="hall"), Bronze(1.38, 2.03, (1.61, 1.74), sill=S2, depth=.07, use="hall")


def vary(f, op, v, us, uses=("hall", "library", "hall", "hall", "lobby", "hall", "classroom")):
    """A row of windows with other rooms behind every pair; most of them dark, as on the photographs."""
    for j in range(0, len(us), 2): o = copy.copy(op); o.use = uses[(j // 2 * 3 + int(v * 2) + int(f.L)) % len(uses)]; f.row(o, v, list(us[j:j + 2]), rooms=2)


# ------------------------------------------------------------------------------------------------ small parts
def mutule(holes):
    """Flat block under the eaves with a small moulding round its head; three by three holes from below. Origin: wall face, foot of the cornice."""
    p = Part(); a, y0, y1, z0, z1, z2 = .163, -.435, -.12, .195, .252, .305
    p.quad((-a, y1, z0), (a, y1, z0), (a, y0, z0), (-a, y0, z0), PW, lod=FINE); p.quad((-a, y0, z0), (a, y0, z0), (a, y0, z1), (-a, y0, z1), PW, lod=FINE)
    for s in (-1, 1): q = [(s * a, y0, z0), (s * a, y1, z0), (s * a, y1, z1), (s * a, y0, z1)]; p.quad(*(q if s > 0 else q[::-1]), PW, lod=FINE)
    R = lambda e, z: [(-a - e, y1, z), (-a - e, y0 - e, z), (a + e, y0 - e, z), (a + e, y1, z)]
    for A, B in ((R(0, z1), R(.012, z1)), (R(.012, z1), R(.018, z1 + .018)), (R(.018, z1 + .018), R(.044, z2 - .012)), (R(.044, z2 - .012), R(.044, z2))): [p.quad(A[k], A[k + 1], B[k + 1], B[k], PW, lod=FINE) for k in range(3)]
    if holes:
        for x in (-.09, 0, .09):
            for y in (-.345, -.265, -.185): p.poly([(x + .015 * np.cos(t), y + .015 * np.sin(t), z0 - .002) for t in np.radians([-90, 180, 90, 0])], SV, lod=FINE)
    p.box(-a - .02, a + .02, y0 - .02, y1, z0, z2, PW, skip="BT", lod=(1,), bevel=0); return p


def leader():
    """White leader head with the initials of the building and its square pipe. Origin: wall face on the axis of the pipe, world height."""
    p = Part(); a, y0, y1 = .215, -.46, -.05; zb, zt = 10.56, 10.86
    p.box(-a, a, y0, y1, zb, zt, PW, skip="TD", lod=MID, bevel=.004); p.box(-a - .02, a + .02, y0 - .02, y1, zt - .02, zt + .02, PW, lod=FINE, bevel=0); p.quad((-a, y0, zt + .001), (a, y0, zt + .001), (a, y1, zt + .001), (-a, y1, zt + .001), SV, lod=(1,))
    A, B = [(-a, y1, zb), (-a, y0, zb), (a, y0, zb), (a, y1, zb)], [(-.07, -.05, zb - .20), (-.07, -.19, zb - .20), (.07, -.19, zb - .20), (.07, -.05, zb - .20)]; [p.quad(B[k], B[k + 1], A[k + 1], A[k], PW, lod=MID) for k in range(3)]
    p.box(-.07, .07, -.30, -.12, zt, 11.19, SV, skip="TD", lod=FINE)
    with p.at(0, y0, 0, lod=FINE) as q: q.letters("RM", .125, PW, z=zb + .155, y=-.005); q.letters("1947", .105, PW, z=zb + .03, y=-.005)
    r = .055
    for z0, z1, y in ((7.70, zb - .18, -.125), (7.18, 7.70, -.165), (3.10, 7.18, -.125), (2.62, 3.10, -.165), (-1.0, 2.62, -.125)): p.box(-r, r, y - r, y + r, z0, z1, PW, skip="TDB", lod=MID, bevel=0)
    for z in (10.22, 7.72, 4.80, 3.12, .60): p.box(-r - .045, r + .045, -.195, 0, z, z + .085, PW, skip="B", lod=FINE, bevel=.004); p.box(-r - .058, r + .058, -.208, 0, z + .085, z + .10, PW, skip="B", lod=FINE, bevel=0)
    return p


TOPS = (2.65, 2.24, 1.84, 1.42, 1.01, .59, .18, -.24)                    # upper edges of the quoins and of the blocks beside the door


def quoins(b, w, c, first, back=None, out=.045):
    """Blocks of limestone round corner c, .81 and .48 long in turn. first: the uppermost one is long on the side before the corner. back: length of all on that side."""
    f, g = w[c - 1], w[c]; q = w.pts[c]; m = q + (f.out + g.out) * out
    for k, z in enumerate(TOPS):
        long = (k % 2 == 0) == first; a, d = (.81, .48) if long else (.48, .81); a = back[0] if back and back[0] else a; d = back[1] if back and back[1] else d
        ring = [q - f.dir * a, q - f.dir * a + f.out * out, m, q + g.dir * d + g.out * out, q + g.dir * d, q]; b.extrude(ring, z - .365, z, LS, bottom=True, tint=128 + (k * 37 + c * 11) % 15 - 7, lod=MID, tol=(0, 0, 0), skip=(4, 5))
    for s, u0, u1 in ((f, f.L - min(back[0] if back and back[0] else .47, .47), f.L), (g, 0, min(back[1] if back and back[1] else .47, .47))):
        with s.on() as p: p.quad(*rect((u0, u1, -.60, 2.65), -.004), LS, tint=40, lod=FINE)


# ------------------------------------------------------------------------------------------------ main block
def main_block(b):
    w = b.walls([(-XS, 0), (-PX, 0), (-PX, PY), (PX, PY), (PX, 0), (XS, 0), (XS, YB), (-XS, YB)], z1=11.24, mat=WH, name="main")
    fl, pv, fr, se, ea, no = w[0], w[2], w[4], w[5], w[6], w[7]; rows = ((W1, V1), (W2, V2), (W3, V3))
    for k, (op, v) in enumerate(rows):
        for f, us in ((fl, [XS - x for x in BAYS[::-1]]), (fr, [x - PX for x in BAYS]), (pv, [x + PX for x in PAV if x or k]), (se, ENDS), (no, [YB - y for y in ENDS[::-1]]), (ea, [XS - x for x in BAYS[:0:-1]]), (ea, [XS + x for x in BAYS[2:]])): vary(f, op, v, us)
    n = pv.recess(Void(1.73, 3.09, depth=.48, passage=False, reveal="paint_cream"), PX, -.87, mat="paint_cream"); entrance(b, n)
    w.band(-.67, BASE, BS, tint=60, tol=(0, .01, .05), min_out=(0, 0, 9)); [w.band(z, P.band(.05, h), LS, min_out=(0, 0, 9)) for z, h in ((2.70, .34), (7.26, .36))]
    for f, x in ((fl, None), (pv, None), (fr, None), (se, None), (no, None)):                      # joints of the two bands
        for z, h in ((2.70, .34), (7.26, .36)):
            with f.on(0, z) as p: [p.quad(*rect((u - .004, u + .004, .004, h - .004), -.0515), LS, tint=30, lod=FINE) for u in np.arange(1.45, f.L - .3, 1.66)]
    quoins(b, w, 0, True); quoins(b, w, 5, False); quoins(b, w, 6, True); quoins(b, w, 7, False); quoins(b, w, 2, False, back=(.42, None)); quoins(b, w, 3, False, back=(None, .42))
    cornice(b, w); pediment(b, pv)
    for x, y, rot in ((-11.87, 0, 0), (11.87, 0, 0), (XS, 7.60, 90), (11.92, YB, 180), (-XS, 7.60, -90)): b.put(LEAD, x, y, 0, rot=rot)
    for f, us in ((fl, (3.7, 9.8)), (fr, (3.9, 10.0)), (se, (1.15, 10.8)), (no, (3.9, 11.0))):      # vents of the crawl space in the base
        for u in us:
            with f.on(u, -1.12) as p, p.lod(FINE): p.box(-.17, .17, -.034, -.031, 0, .20, SV, skip="BLRTD", bevel=0); [p.box(-.17, .17, -.040, -.03, z, z + .012, BZ, skip="BLR", bevel=0) for z in (.03, .07, .11, .15)]
    # letters on the lower band, and the keystone of the window over the door
    with b.at(0, PY - .05, 0, lod=FINE) as p: spaced(p, "RICH", -4.29, -3.63, 2.795); spaced(p, "MEMORIAL", -3.42, -2.07, 2.795); spaced(p, "A\u00b7D\u00b7MCMXLVII", 2.13, 4.41, 2.795)
    with b.at(.02, PY, 0) as p:
        p.plate([(-.11, 6.70), (.125, 6.70), (.28, 8.03), (-.28, 8.03)], .115, LS);
        for s in (-1, 1):
            q = [(s * .12, 6.73), (s * .40, 6.73), (s * .555, 7.262), (s * .185, 7.262)]; r = [(s * .40, 6.73), (s * .70, 6.73), (s * .95, 7.258), (s * .555, 7.258)]
            p.plate(q if s > 0 else q[::-1], .055, LS); p.plate(r if s > 0 else r[::-1], .018, LS, tint=104, lod=FINE)
    return w


def cornice(b, w):
    """White eaves with mutules. The upper member is left out along the pavilion, where it climbs up the pediment."""
    w.band(BED, LOWER, PW); w.band(BED, CROWN, PW, sides=[w[0]]); w.band(BED, CROWN, PW, sides=[w[4], w[5], w[6], w[7]])
    a, c = mutule(True), mutule(False)
    for x in -18.90 + .757 * np.arange(18): b.put(a, x, 0, BED); b.put(a, -x, 0, BED)
    for k in range(7): x = .393 * (2 * k + 1); b.put(a, x, PY, BED); b.put(a, -x, PY, BED)
    for y in .13 + .7865 * np.arange(20): b.put(a, XS, y, BED, rot=90); b.put(a, -XS, YB - y, BED, rot=-90)
    for x in 18.90 - .757 * np.arange(13): b.put(c, x, YB, BED, rot=180)
    for x in -18.90 + .757 * np.arange(14): b.put(c, x, YB, BED, rot=180)


def pediment(b, pv):
    base = lambda x: APEX - (TOP - BED) / np.cos(np.arctan(RAKE)) - RAKE * abs(x); pv.gable((0, 11.24), (PX - (base(0) - 11.0) / RAKE + 0, 11.24), (PX, base(0) + .25), (PX + (base(0) - 11.0) / RAKE, 11.24), (2 * PX, 11.24)); xe = PX + .60
    with b.at(0, PY, 0) as p:
        p.surround([(4.62, base(4.62)), (0, base(0)), (-4.62, base(4.62))], R_LOW, PW, lod=ALL, cut=((1, 0, 0), (-1, 0, 0))); p.surround([(xe, base(xe)), (0, base(0)), (-xe, base(xe))], R_TOP, PW, lod=ALL, cut=((1, 0, 0), (-1, 0, 0)), min_out=(0, 0, 0))
        t = np.degrees(np.arctan(RAKE)); m = mutule(True)
        for x in (0, .64, 1.36, 2.09, 2.82, 3.55, 4.275):
            for s in ((1,) if not x else (-1, 1)):
                with p.at(s * x, 0, base(x), tilt=(0, s * t if x else 0)) as q: q.put(m, 0, 0, 0)
    # slates on the two slopes, their valleys against the main roof, and the ragged courses along the raking edge
    top = lambda x: APEX + .035 - RAKE * abs(x); ys = PY - .66; xs = xe + .05; yv = lambda x: (top(x) - 11.373) / .7538
    for s in (-1, 1):
        q = [(0, ys, top(0)), (0, yv(0), top(0)), (s * xs, max(yv(xs), -.2), top(xs)), (s * xs, ys, top(xs))]; q = q[::-1] if s > 0 else q; L = np.hypot(1, RAKE); b.poly(q, SL, uv=np.array([(v[1], (xs - abs(v[0])) * L) for v in q]))
        n = 24
        for k in range(n):                                                                         # butt ends: every course lies a little higher than the one below it
            x0, x1 = s * xs * (1 - k / n), s * xs * (1 - (k + 1) / n); j = .012 * ((k * 7) % 3); z0, z1 = top(x0), top(x1); q = [(x0, ys - j, z0 - .035), (x1, ys - j, z1 - .035), (x1, ys - j, z1 + .002), (x0, ys - j, z0 + .020)]; b.quad(*(q if s < 0 else q[::-1]), SL, tint=70 + (k * 29) % 50, lod=FINE)
            r = [(x0, ys - j, z0 + .020), (x1, ys - j, z1 + .002), (x1, ys + .25, z1 + .002), (x0, ys + .25, z0 + .020)]; b.quad(*(r if s < 0 else r[::-1]), SL, tint=128, lod=FINE)
        q = [(0, ys, top(0) - .035), (s * xs, ys, top(xs) - .035), (s * xs, PY - .3, top(xs) - .035), (0, PY - .3, top(0) - .035)]; b.quad(*(q if s < 0 else q[::-1]), SL, tint=60, lod=FINE)
    b.pipe([(-.24, PY - .3, top(.24) - .1), (-.24, PY - .3, top(0) + 1.10)], .011, "copper_aged", n=(5, 0, 0), lod=FINE); b.shadow(*prism_mesh([(-4.6, PY - .5), (4.6, PY - .5), (4.6, 1), (-4.6, 1)], 11.2, 12.4))


def main_roof(b):
    r = b.roof([(-19.045, -.163), (18.855, -.163), (18.855, 15.10), (-19.045, 15.10)], z=11.25, pitch=37.0, to=15.40, pitches={1: 37.46, 2: 37.15, 3: 36.68}, mat=SL, deck=RM, tiles=False, caps=False, name="main roof")
    d = (15.40 - 11.25) / np.tan(np.radians(37.0)); ring = [(-19.045 + 5.638, -.163 + d), (18.855 - 5.48, -.163 + d), (18.855 - 5.48, 15.10 - 5.543), (-19.045 + 5.638, 15.10 - 5.543)]
    roll = Profile(.17, -.105).to(.175, -.085).to(.035, .02).to(.06, .05).to(.045, .095).to(0, .115).to(-.05, .09).to(-.07, .03).to(-.07, -.02); b.sweep(ring, roll, CU, z=15.36, closed=True, tol=(0, .02, .06), min_out=(0, 0, 0))
    for (x0, y0, s, t) in ((-19.045, -.163, 1, 1), (18.855, -.163, -1, 1)):                      # hips
        e = ring[0] if s > 0 else ring[1]; b.pipe([(x0, y0, 11.27), (*e, 15.40)], .045, CU, n=(5, 3, 0))
    b.pipe([(18.855, 15.10, 11.27), (*ring[2], 15.40)], .045, CU, n=(5, 3, 0)); b.pipe([(-19.045, 15.10, 11.27), (*ring[3], 15.40)], .045, CU, n=(5, 3, 0))
    with b.at(-9.5, 6.55, 15.40) as p: p.box(-.54, .54, -.54, .54, -.05, .34, "aluminium", skip="B", lod=MID, bevel=.01); p.dome(.50, .40, "glass_frosted", z=.34, n=(16, 10, 6))   # roof light, seen from the front
    with b.at(-10.9, 8.6, 15.45) as p: p.roof_hatch()
    return r


# ------------------------------------------------------------------------------------------------ entrance
def entrance(b, n):
    """Bronze door between two side lights under a wide transom, set back between painted wooden linings."""
    c = n.L / 2
    with n.on(c, -.87) as f, f.at(0, 0, 0, use="hall", floor=-.84) as p:
        y = -.05; a, H = .755, 3.0; A = .865; q = [(-.70, .70, 2.29, H - .05), (-.70, -.505, .16, 2.21), (.505, .70, .16, 2.21)]; plate(p, (-a, a, .02, H), y, q + [(-.462, .462, .022, 2.212)], .05, BZ); [p.panes(v[:2], v[2:], y + .048, GL) for v in q]; p.quad(*rect((-a, a, .02, H), y + .02), BZ, lod=(1,)); [p.quad(*rect(q, y), GL, lod=(1,)) for q in ((-.70, .70, 2.29, H - .05), (-.70, .70, .2, 2.21))]
        p.quad(*rect((-.7, .7, .2, H - .05), -.002), GL, lod=FAR); g = y - .012; p.frame(-.46, .46, .025, 2.20, (.125, .125, .27, .11), g, g + .05, BZ, lod=FINE); p.mbar(-.335, 1.10, .335, 1.10, .16, g + .001, g + .05, BZ, lod=FINE); p.panes((-.335, .335), (.295, 1.02), g + .045, GL); p.panes((-.335, .335), (1.18, 2.09), g + .045, GL)
        for x in (-.465, .465): p.quad(*rect((x - .004, x + .004, .025, 2.21), y - .003), SV, lod=FINE)
        p.pipe([(.40, g, 1.03), (.40, g - .055, 1.03), (.28, g - .055, 1.03)], .011, "aluminium", n=(6, 0, 0), lod=FINE); p.disc(.40, g, 1.16, .03, .012, "aluminium"); p.box(-.40, -.12, g - .05, g, 2.115, 2.165, BZ, skip="B", lod=FINE, bevel=0); [p.box(-.475, -.455, g - .012, g, z, z + .11, BZ, skip="B", lod=FINE, bevel=0) for z in (.22, 1.10, 1.95)]
        p.box(-A, A, -.52, .0, -.02, .022, ST, skip="BD", lod=FINE)
        for s in (-1, 1):                                                                          # linings: a board beside the frame and three panels in the depth of the opening
            p.box(*sorted((s * a, s * A)), y - .015, 0, .02, 3.09, "paint_cream", skip="BTD", lod=FINE, bevel=0)
            with p.at(s * A, 0, 0, rot=-90 if s < 0 else 90) as q:
                x0, x1 = sorted((-s * .10, -s * .40))
                for z0, z1 in ((.12, .42), (.52, 2.12), (2.22, 2.62)): q.frame(x0, x1, z0, z1, .035, -.022, 0, "paint_cream", lod=FINE, outer=0.0)
        p.box(-a, a, y - .02, 0, H, 3.09, "paint_cream", skip="BT", lod=FINE, bevel=0);
        with p.at(0, -.26, 3.088, lod=FINE) as q: q.box(-.10, .10, -.07, .07, -.012, 0, BZ, skip="T", bevel=0); q.quad((-.08, .05, -.013), (.08, .05, -.013), (.08, -.05, -.013), (-.08, -.05, -.013), "lamp_glow"); q.mark("light", 0, 0, -.1, light="wall")
        with p.at(.45, -.26, 3.088, lod=FINE) as q: q.box(-.15, .15, -.09, .09, -.01, 0, "aluminium", skip="T", bevel=0)
        p.mark("door", 0, 0, .02, w=.92, button=False, reader=True, glass=True, h=2.18)


def spaced(p, text, x0, x1, z, h=.155):
    """Capitals set wide between x0 and x1, as they are cut on the band."""
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    f = FontProperties(family="STIXGeneral"); w = [TextPath((0, 0), c, size=1, prop=f).get_extents().width for c in text]; k = h / TextPath((0, 0), "H", size=1, prop=f).get_extents().height; w = np.array(w) * k; g = (x1 - x0 - w.sum()) / (len(text) - 1); x = x0
    for c, v in zip(text, w): p.letters(c, h, INK, x=x + v / 2, z=z, y=-.002); x += v + g


def scroll(p, x, z, r, s, turns=1.9):
    """Small volute standing on the wall: a disc with a raised spiral."""
    n = 14; ring = [(x + r * np.cos(t), z + r * np.sin(t)) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)]; p.plate(ring, .055, LS, lod=FINE, bevel=0)
    q = p_spiral(r * .93, turns, 26, .16, 90.0, s > 0); q = np.c_[x + q[:, 0], np.full(len(q), -.055), z + q[:, 1]]; p.sweep(q, Profile(-.016, 0).to(0, .017).to(.016, 0), LS, up=(0, -1, 0), lod=FINE, tol=(0, 0, 0), min_out=(0, 0, 0), caps=False, bevel=0)


def p_spiral(r, turns, n, inner, start, ccw):
    t = np.linspace(0, 1, n); a = np.radians(start) + (1 if ccw else -1) * t * turns * 2 * np.pi; q = r * (1 - (1 - inner) * t ** .8); return np.c_[np.cos(a) * q, np.sin(a) * q]


def portal(b):
    """Limestone frame of the door: blocks and engaged shafts, moulded architrave, splayed stones, a small pediment. Measured on at_04 and exterior_04."""
    with b.at(.02, 0, 0) as p:
        for s in (-1, 1):
            X = lambda a, c: sorted((s * a, s * c))
            for k, z in enumerate(TOPS[1:]):                                                       # outer blocks, and the ones that clasp the shafts
                long = k % 2 == 0; a, c = X(1.24, 2.115) if long else X(1.20, 1.75); p.box(a, c, -.465, PY, z - .365, z, LS, skip="B", lod=MID, tint=128 + (k * 41) % 15 - 7)
                if long: a, c = X(.85, 1.305); p.box(a, c, -.585, PY, z - .365, z, LS, skip="B", lod=MID, tint=128 + (k * 23) % 13 - 6)
            p.quad(*rect((*X(1.2, 1.74), -.60, 2.24), PY - .004), LS, tint=40, lod=FINE)
            a, c = X(.865, 1.235); p.box(a, c, -.485, PY, -.60, 2.24, LS, skip="BTD", lod=MID, bevel=.008)
            t = np.linspace(-np.pi / 2, np.pi / 2, 9); xc = s * 1.05
            for z0, z1 in ((1.42, 1.875), (.59, 1.055), (-.24, .225)):
                g = np.array([[(xc + .125 * np.sin(u), -.485 - .105 * np.cos(u), z) for z in (z0, z1)] for u in t]); p.grid(g, LS, lod=FINE)
                for e in (.885, 1.195): a, c = X(e, e + .022); p.box(a, c, -.50, -.485, z0, z1, LS, skip="BTD", lod=FINE, bevel=0)
            a, c = X(.83, 1.325); p.box(a, c, -.605, PY, -.92, -.665, LS, skip="BD", lod=MID); a, c = X(.85, 1.305); p.box(a, c, -.59, PY, -.665, -.602, LS, skip="BD", lod=FINE, bevel=.02)
            with p.at(0, PY - .05, 0, lod=FINE) as q: scroll(q, s * 1.555, 2.40, .15, s); scroll(q, s * 1.435, 2.615, .055, -s, 1.3); q.plate([(v[0] * 1.0, v[1]) for v in ([(s * 1.33, 2.26), (s * 1.44, 2.26), (s * 1.50, 2.60), (s * 1.42, 2.68), (s * 1.33, 2.68)][::s])], .02, LS, bevel=0)
        # architrave round the head of the opening, band above it
        arch = Profile(.39, 0).to(.39, .17).to(.33, .175).to(.325, .15).to(.27, .145).to(.20, .10).to(.165, .085).to(.16, .105).to(.05, .10).to(.045, .085).to(0, .08).to(0, 0)
        p.surround([(.865, 2.20), (.865, 2.22), (-.865, 2.22), (-.865, 2.20)], arch, LS, y=PY, lod=MID)
        p.box(-1.33, 1.33, PY - .16, PY, 2.61, 2.68, LS, skip="B", lod=MID, bevel=0)
        # splayed stones and the fluted keystone
        for s in (-1, 1): q = [(s * .14, 2.18), (s * .46, 2.18), (s * .60, 2.685), (s * .205, 2.685)]; ring = q if s > 0 else q[::-1]; prism(p, ring, -.625, PY - .05, LS)
        prism(p, [(-.145, 2.12), (.145, 2.12), (.21, 2.80), (-.21, 2.80)], -.695, PY - .05, LS, lod=(1, 2))
        for k in range(3):                                                                         # three flat ribs with hollows between them
            u0, u1 = -1 + k * .70 + .02, -1 + k * .70 + .56; prism(p, [(.145 * u0, 2.12), (.145 * u1, 2.12), (.21 * u1, 2.80), (.21 * u0, 2.80)], -.70, -.66, LS, lod=FINE)
        prism(p, [(-.145, 2.13), (.145, 2.13), (.21, 2.80), (-.21, 2.80)], -.668, PY - .05, LS, lod=FINE)
        # level cornice, block over the keystone, raking cornice
        lev = Profile(0, 0).to(.13, 0).to(.15, .02).cavetto(.09, .06, n=3).to(.26, .085).to(.43, .10).to(.43, .19).to(.40, .20).to(0, .235)
        p.sweep([(-1.44, PY + .02), (-1.44, PY), (1.44, PY), (1.44, PY + .02)], lev, LS, z=2.68, lod=ALL, min_out=(0, 0, .2)); p.box(-.35, .35, -.935, -.70, 2.80, 2.875, LS, skip="B", lod=MID, bevel=.006); p.box(-.385, .385, -.965, -.70, 2.875, 2.93, LS, skip="B", lod=MID, bevel=.012)
        k = .36; za, xe = 3.60, 1.83; rk = Profile(.235, 0).to(.235, .50).to(.21, .525).to(.18, .525).to(.13, .46).to(.12, .44).to(.105, .44).to(.10, .42).to(.035, .42).to(.03, .16).to(.0, .10).to(0, 0); off = .235 * np.hypot(1, k); z = lambda x: za - off - k * abs(x)
        p.surround([(xe, z(xe)), (0, z(0)), (-xe, z(xe))], rk, LS, y=PY, lod=ALL, cut=((1, 0, 0), (-1, 0, 0)), min_out=(0, 0, .2)); p.poly([(-1.25, PY - .03, 2.90), (1.25, PY - .03, 2.90), (0, PY - .03, z(0) + .02)], LS, lod=MID)
        for s in (-1, 1): q = [(s * 1.44, 2.68), (s * 1.57, 2.68), (s * 1.70, 2.84), (s * 1.83, 2.90), (s * 1.83, z(xe) + .02), (s * 1.44, z(1.44) + .02)]; prism(p, q if s > 0 else q[::-1], PY - .43, PY, LS)
    # steps on three sides, two black hand rails
    with b.at(0, PY, -.89) as p: p.steps(2.90, 5, rise=.188, run=.323, landing=1.51, sides=True, nosing=.035, mat=ST, below=.45)
    for x in (-1.30, 1.30):
        P0, P1, P2 = (x, -1.80, -.89), (x, -2.70, -1.42), (x, -3.36, -1.83); h = .90
        for q in (P0, P1, P2): b.box(q[0] - .019, q[0] + .019, q[1] - .019, q[1] + .019, q[2] - .02, q[2] + h, "paint_black", skip="D", lod=MID, bevel=0)
        b.bar([(x, -1.62, -.89 + h + .02), (x, -1.80, -.89 + h + .02), (x, -3.36, -1.83 + h + .02), (x, -3.52, -1.83 + h + .02)], .042, .042, "paint_black", lod=MID); b.collide_box(x - .03, x + .03, -3.4, -1.78, -1.9, .0)


def prism(p, ring, y0, y1, mat, lod=ALL, **kw):
    """Outline (x, z), counter-clockwise from the front, from the plane y0 back to y1."""
    r = np.asarray(ring, float); p.poly(np.c_[r[:, 0], np.full(len(r), y0), r[:, 1]], mat, lod=lod, **kw)
    for a, c in zip(r, np.roll(r, -1, 0)): p.quad((a[0], y0, a[1]), (a[0], y1, a[1]), (c[0], y1, c[1]), (c[0], y0, c[1]), mat, lod=lod, **kw)


# ------------------------------------------------------------------------------------------------ extension
def extension(b):
    ring = [(9.0, YB), (9.0, YW), (X1, YW), (X1, YE), (XB, YE), (XB, YF), (-16.70, YF), (-16.70, 35.9), (X0, 35.9), (X0, 26.2), (-8.0, 26.2), (-8.0, YB)]; T = 11.50
    w = b.walls(ring, z1=T, z0=[-1.6, SOF, SOF, -1.9, -1.5, 1.5, -1.6, -1.6, -1.6, -1.6, -1.6], closed=False, mat=WH, name="extension")
    jt, wb, so, ea, sb, ee, nn, ne, no = w[0], w[1], w[2], w[3], w[4], w[5], w[6], w[7], w[8]
    jt.put(Ribbon(1.70, 2.95, 2, foot=.10, bar=2.25, doors=(0,), depth=.12), 1.02, -.88); jt.put(Ribbon(1.70, 6.87, 2, bar=4.05, foot=.06, depth=.12, use="stair"), 1.02, 3.73)
    for op, v in ((E2, 3.63), (E3, 7.86)):
        vary(so, op, v, [1.84, 4.54, 7.24]); vary(sb, op, v, [2.6 + 2.7 * k for k in range(5)]); vary(ee, op, v, [2.6 + 2.7 * k for k in range(9)])
    sb.row(Bronze(1.38, 1.60, sill=S2, use="library"), .25, [5.3 + 2.7 * k for k in range(4)], rooms=2)
    no.put(Bronze(1.0, 1.25, sill=S2, use="stair"), 5.6, 8.35); no.put(Ribbon(.62, 7.9, 1, bar=4.1, depth=.35, use="stair"), 9.30, 3.52); no.put(Void(3.30, SOF + 2.2, depth=.3), 35.9 - 28.95, -2.20)
    out = w.route([1, 2, 3, 4, 5, 6, 7, 8])[0][0]; b.sweep(out, Profile(0, -.06).to(.03, -.06).to(.03, .0).to(-.30, .015).to(-.30, -.26), LS, z=T + .03, tol=(0, .02, .1), min_out=(0, 0, 0), tint=112)
    b.poly([(*q, 11.24) for q in ring], GR, holes=[[(CX0, CY0, 11.24), (CX0, CY1, 11.24), (CX1, CY1, 11.24), (CX1, CY0, 11.24)]], tint=70); b.shadow(*prism_mesh([(-9.4, 16), (12, 16), (12, 26.8), (9.6, 26.8), (9.6, 42.8), (-9.4, 42.8)], 6.5, 11.2)); b.shadow(*prism_mesh([(-16.5, 36), (-9.6, 36), (-9.6, 42.8), (-16.5, 42.8)], 0, 11.2))
    # equipment on the north-east block, roof lights behind the ridge of the old building, a low gable between them
    with b.at(-11, 38, 11.24) as p: p.equipment(2.2, 3.0, 1.9)
    for x0, x1 in ((-8.0, -4.1), (2.6, 6.7)):
        s = b.walls([(x0, 11.9), (x1, 11.9), (x1, 22.25), (x0, 22.25)], z1=14.15, z0=11.1, mat=WH, name="roof light", collide=False); [f.put(Bronze(3.0, 1.25, (.95, 1.02), sill=None, use="stair"), f.L / 2, 12.35) for f in (s[2],)]
        b.poly([(x0, 11.9, 14.05), (x1, 11.9, 14.05), (x1, 22.25, 14.05), (x0, 22.25, 14.05)], GR, tint=70); s.band(14.10, Profile(0, -.02).to(.03, -.02).to(.03, .06).to(-.22, .07).to(-.22, -.05), PW, tol=(0, .02, .1), min_out=(0, 0, 9))
    g = [(-2.5, 12.6), (3.4, 12.6), (3.4, 17.1), (-2.5, 17.1)]; b.poly([(-2.5, 12.6, 12.3), (.5, 12.6, 13.4), (.5, 17.1, 13.4), (-2.5, 17.1, 12.3)][::-1], GR, tint=60); b.poly([(.5, 12.6, 13.4), (3.4, 12.6, 12.3), (3.4, 17.1, 12.3), (.5, 17.1, 13.4)][::-1], GR, tint=60); b.walls([g[1], g[2], g[3], g[0]], z1=12.3, z0=11.1, closed=False, mat=WH, name="gable", collide=False)[1].gable((2.9, 13.38))
    return w


def drum(b):
    """Stair hall on the north side: flat roof that bends down in a quarter circle between two white cheeks, a lower block and a terrace in front of it."""
    y0, y1 = 17.3, 26.2; t = np.linspace(np.pi / 2, .08, 8); arc = [(-12.2 - 2.7 * np.cos(a), 12.2 + 3.4 * np.sin(a)) for a in t]                               # outline of the cheeks (x, z)
    w = b.walls([(-8.0, y1), (-14.9, y1), (-14.9, y0), (-8.0, y0)], z1=12.2, z0=-1.5, closed=False, mat=WH, name="stair hall"); top = [(-8.0, 15.6)] + arc + [(-14.9, 12.2)]
    w[0].gable(*[(-8.0 - x, z) for x, z in top]); w[2].gable(*[(x + 14.9, z) for x, z in top[::-1]]); w[1].put(Bronze(2.45, 2.45, sill=S2, use="stair"), 3.0, 8.55); e = .28; rf = [(x, z - .22) for x, z in [(-7.9, 15.6)] + arc + [(-14.9, 12.2)]]
    G = lambda Y, off=0.0: np.array([(x, Y, z + off) for x, z in [(-7.9, 15.6)] + arc + [(-14.9, 12.2)]])
    b.grid(np.stack([G(y0 + e, -.22), G(y1 - e, -.22)], 1)[::-1], GR, tint=60)
    for Y, s in ((y0, 1), (y1, -1)): A, B = G(Y), G(Y + s * e); g = np.stack([A, B], 1); b.grid(g if s < 0 else g[::-1], WH); C = G(Y + s * e, -.24); g = np.stack([C, B], 1); b.grid(g if s < 0 else g[::-1], WH, lod=MID)
    b.shadow(*prism_mesh([(-14.7, 17.5), (-8, 17.5), (-8, 26), (-14.7, 26)], 0, 13.5))
    lo = b.walls([(-14.9, y1), (-16.6, y1), (-16.6, y0), (-14.9, y0)], z1=8.10, z0=-1.5, closed=False, mat=WH, name="lower block"); lo[1].put(Bronze(2.45, 2.30, sill=S2, use="stair"), 3.0, 3.95); lo[1].put(Bronze(2.45, 1.7, sill=S2, use="stair"), 3.0, -.20)
    b.poly([(-16.6, y0, 7.75), (-14.9, y0, 7.75), (-14.9, y1, 7.75), (-16.6, y1, 7.75)], GR, tint=70); b.sweep(lo.route()[0][0], Profile(0, -.02).to(.02, -.02).to(.02, .03).to(-.25, .04).to(-.25, -.36), WH, z=8.10, tol=(0, .02, .1), min_out=(0, 0, 9))
    # terrace over the way out of the passage: solid wall in the west, open where the path runs
    q = [(X0, 31.0), (-10.5, 30.2), (-12.0, 28.6), (-14.0, 27.1), (-16.6, 26.2)]; tw = b.walls(q, z1=3.75, z0=[SOF, SOF, -1.5, -1.5], closed=False, mat=WH, thick=.22, inner=WH, name="terrace")
    b.sweep(tw.route()[0][0], Profile(0, 0).to(.02, 0).to(.02, .05).to(-.24, .05).to(-.24, 0), LS, z=3.75, tol=(0, .02, .1), min_out=(0, 0, 9), tint=112); r = [(X0, 26.2), (X0, 31.0), (-10.5, 30.2), (-12.0, 28.6), (-14.0, 27.1), (-14.9, 26.75), (-14.9, 26.2)]
    b.poly([(*v, 3.42) for v in r], "walk_concrete"); b.poly([(*v, SOF) for v in r[::-1]], WH, tint=118); b.poly([(-12.0, 28.6, -1.5), (-12.0, 28.6, SOF), (-12.0, 26.2, SOF), (-12.0, 26.2, -1.5)], WH)
    b.collide([(-12.0, 28.6, -1.5), (-12.0, 28.6, SOF), (-12.0, 26.2, SOF), (-12.0, 26.2, -1.5)], [(0, 1, 2), (0, 2, 3)])


def undercroft(b):
    """The open ground floor between the south face, the court and the way out to the north: brick inside, two steps down to the paving in the south, a short ramp beside them.
    South part measured on the solved photograph exterior_02 (1.4 px) and in the lidar (ramp, paving): 3 cm; piers from at_06."""
    A = lambda q, z: [(*v, z) if len(v) == 2 else tuple(v) for v in q]
    lay = lambda q, z, mat, **kw: (b.poly(A(q, z), mat, **kw), b.collide(A(q, z), [(0, k, k + 1) for k in range(1, len(q) - 1)]))
    low, mid, C = PLAZA, (PLAZA + FL) / 2, "walk_concrete"
    # brick: court, passage to the south, passage to the north; concrete outside
    lay([(CX0, CY0), (CX1, CY0), (CX1, CY1), (CX0, CY1)], FL, "paver_brick", tint=44); lay([(CX1, 21.9), (9.05, 21.9), (9.05, 28.5), (CX1, 28.5)], FL, "paver_brick", tint=44); lay([(X0, 27.3, FL - .03), (CX0, 27.3, FL), (CX0, 30.6, FL), (X0, 30.6, FL - .03)], 0, "paver_brick", tint=44)
    lay([(-12.6, 27.2, FL - .06), (X0, 27.2, FL - .03), (X0, 30.9, FL - .03), (-12.6, 30.9, FL - .06)], 0, C)
    b.poly(A([(9.05, 24.0), (9.45, 24.0), (9.45, 27.0), (9.05, 27.0)], FL), "step_concrete"); b.poly(A([(9.45, 24.0), (9.82, 24.0), (9.82, 27.0), (9.45, 27.0)], mid), "step_concrete"); [b.quad((x, 24.0, z0), (x, 27.0, z0), (x, 27.0, z1), (x, 24.0, z1), "step_concrete", tint=100) for x, z0, z1 in ((9.45, mid, FL), (9.82, low - .2, mid))]
    b.collide([(9.05, 24.0, FL), (9.3, 24.0, FL), (9.98, 24.0, low), (9.98, 27.0, low), (9.3, 27.0, FL), (9.05, 27.0, FL)], [(0, 1, 4), (0, 4, 5), (1, 2, 3), (1, 3, 4)])
    # platform before the lobby, one tread lower round its two open sides
    b.poly(A([(8.2, 17.7), (12.45, 17.7), (12.45, 21.95), (8.2, 21.95)], FL), C); b.poly(A([(10.0, 21.95), (12.45, 21.95), (12.45, 23.96), (10.0, 23.96)], FL), C)
    b.poly(A([(12.45, 17.7), (12.78, 17.7), (12.78, 24.29), (12.45, 23.96)], mid), C); b.poly(A([(10.0, 23.96), (12.45, 23.96), (12.78, 24.29), (10.0, 24.29)], mid), C)
    for (p, q), z0, z1 in ((((12.45, 17.7), (12.45, 23.96)), mid, FL), (((12.45, 23.96), (10.0, 23.96)), mid, FL), (((12.78, 17.7), (12.78, 24.29)), low - .3, mid), (((12.78, 24.29), (10.0, 24.29)), low - .3, mid)): b.quad((*p, z0), (*q, z0), (*q, z1), (*p, z1), C, tint=112)
    b.collide([(8.2, 17.7, FL), (12.3, 17.7, FL), (12.3, 23.8, FL), (8.2, 23.8, FL), (12.92, 17.7, low), (12.92, 24.42, low), (8.2, 24.42, low)], [(0, 1, 2), (0, 2, 3), (1, 4, 5), (1, 5, 2), (3, 2, 5), (3, 5, 6)])
    R = [(8.9, FL), (9.6, FL), (10.9, -1.09), (12.9, -1.15), (13.5, low)]                         # ramp along the old building to the door in the joint
    for (x0, z0), (x1, z1) in zip(R, R[1:]): lay([(x0, YB, z0), (x1, YB, z1), (x1, 17.7, z1), (x0, 17.7, z0)], 0, C); x1 <= 12.9 and z1 < z0 and b.quad((x0, 17.7, z0 - .02), (min(x1, 12.45), 17.7, z1 - .02), (min(x1, 12.45), 17.7, FL), (x0, 17.7, FL), C, tint=112)
    # ceilings with thin joints
    down = lambda q, **kw: b.poly(A(q[::-1], SOF), WH, tint=118, **kw); down([(CX1, YW), (X1, YW), (X1, YE), (XB, YE), (XB, 28.5), (CX1, 28.5)]); down([(X0, 27.3), (CX0, 27.3), (CX0, 30.6), (X0, 30.6)])
    for q in ([(11.88, YW), (11.89, YW), (11.89, YE), (11.88, YE)], [(9.7, 19.60), (11.88, 19.60), (11.88, 19.61), (9.7, 19.61)], [(8.3, 24.20), (11.88, 24.20), (11.88, 24.21), (8.3, 24.21)], [(8.29, 21.9), (8.30, 21.9), (8.30, 28.5), (8.29, 28.5)]): b.poly(A(q[::-1], SOF - .002), SV, lod=FINE)
    for x, y in ((6.0, 26.3), (10.8, 21.4), (10.9, 25.6), (-6.0, 28.95)):
        with b.at(x, y, SOF, lod=FINE) as p: p.revolve(Profile(.085, -.012).to(.105, -.012).to(.105, 0), "aluminium", n=(12, 0, 0), caps=False); p.poly([(np.cos(a) * .085, np.sin(a) * .085, -.006) for a in np.linspace(0, 2 * np.pi, 13)[:-1]][::-1], "lamp_glow"); p.mark("light", 0, 0, -.1, light="wall")
    # walls of the ground floor: glass towards the undercroft, white ends, two piers in line with the south face behind
    r = b.walls([(9.0, YW), (8.2, YW), (8.2, 21.9), (CX1, 21.9), (CX1, CY0)], z1=SOF + .02, z0=-1.3, closed=False, mat=WH, name="lobby", shadow=False); r[1].put(Ribbon(4.5, 2.93, 5, bar=2.28, doors=(2, 3)), 2.35, FL + .02); r[2].put(Ribbon(3.9, 2.32, 4, foot=.10, bar=1.82), 2.1, FL + .62)
    for y0, y1 in ((YW, 17.65), (21.93, 22.43)): b.box(9.25, 9.70, y0, y1, FL - .3, SOF, WH, skip="TD", collide=True, bevel=.008)
    e = b.walls([(CX1, 28.5), (9.0, 28.5), (9.0, 27.0), (X1, 27.0), (X1, 27.3), (9.3, 27.3)], z1=[SOF + .02] * 3 + [SOF + .3, SOF + .3], z0=-1.7, closed=False, mat=WH, name="east side", shadow=False); e[0].put(Ribbon(4.6, 2.93, 5, bar=2.28, doors=(1, 2)), 2.5, FL + .02)
    b.walls([(X0, 27.3), (CX0, 27.3)][::-1], z1=SOF + .02, z0=-1.3, closed=False, mat=WH, name="north passage west", shadow=False); b.walls([(CX0, 30.6), (X0, 30.6)][::-1], z1=SOF + .02, z0=-1.3, closed=False, mat=WH, name="north passage east", shadow=False)
    # planter with a stone kerb between the brick and the platform
    q = [(6.6, 21.92), (10.0, 21.92), (10.0, 24.15), (6.6, 24.15)]; b.extrude(q, PLAZA - .2, -.53, WH, top=False, collide=True); b.sweep(q, Profile(-.30, 0).to(.065, 0).to(.065, .15).to(-.30, .15).to(-.30, 0), LS, z=-.53, closed=True, tint=150); b.poly(A([(6.85, 22.2), (9.75, 22.2), (9.75, 23.9), (6.85, 23.9)], -.47), "mulch_pine")


def court(b):
    """Four walls round the court: glass on every floor, white bands with a stone sill between them, a glass lean-to on the east side."""
    w = b.walls([(CX0, CY0), (CX0, CY1), (CX1, CY1), (CX1, CY0), (CX0, CY0)], z1=11.62, z0=[-1.3, -1.3, SOF, -1.3], closed=False, mat=WH, name="court", shadow=False); no, ea, so, we = w[0], w[1], w[2], w[3]
    no.put(Void(3.30, SOF + 2.2, depth=.3), 28.95 - CY0, -2.20); no.put(Ribbon(2.3, 2.9, 3, bar=2.25), 1.35, FL + .02); we.put(Ribbon(5.7, 2.9, 6, bar=2.25, doors=(2, 3)), 3.25, FL + .02)
    for f in (no, ea, so, we): n = 7 if f.L > 8 else 5; f.put(Ribbon(f.L - .5, 2.85, n, bar=2.25, foot=.05, use="stair"), f.L / 2, 3.55); f.put(Ribbon(f.L - .5, 2.05, n, bar=1.55, foot=.05, use="stair"), f.L / 2, 7.70)
    [w.band(z, Profile(0, 0).to(.06, 0).to(.06, .08).to(0, .09), LS, min_out=(0, 0, 9)) for z in (3.42, 7.58)]; b.sweep(w.route()[0][0][:-1], Profile(0, -.07).to(.04, -.07).to(.04, 0).to(-.30, .012).to(-.30, -.38), LS, z=11.66, closed=True, tint=112, tol=(0, .02, .1), min_out=(0, 0, 9))
    # lean-to: low kerb, upright lights, sloping glass
    y, a, c, z0, zf, zb = 29.0, -2.0, CX1, FL + .28, 1.45, 2.95; b.box(a - .15, c, y - .22, y + .12, FL - .2, z0, "walk_concrete", skip="BD", collide=True); x = np.linspace(a, c, 6)
    for k in range(6): b.box(x[k] - .035, x[k] + .035, y - .03, y + .06, z0, zf, BZ, skip="BD" if k < 5 else "BDR", lod=MID, bevel=0); b.bar([(min(x[k], c - .03), y, zf + .02), (min(x[k], c - .03), CY1 - .01, zb)], .06, .07, BZ, lod=MID)
    b.box(a - .04, c, y - .06, y + .08, zf - .02, zf + .09, BZ, skip="B", lod=MID, bevel=0); b.box(a - .04, c, y - .04, y + .06, z0, z0 + .06, BZ, skip="BD", lod=MID, bevel=0)
    with b.at(0, y, 0, use="lobby", floor=FL) as p: [p.panes((x[k] + .035, x[k + 1] - .035), (z0 + .06, zf - .02), .02, GL, lod=MID) for k in range(5)]
    b.quad((a, y + .02, zf + .05), (c, y + .02, zf + .05), (c, CY1, zb), (a, CY1, zb), "glass_frosted")
    b.poly([(a, CY1, FL), (a, y, FL), (a, y, zf + .05), (a, CY1, zb)], GL); b.collide([(a, y, FL), (c, y, FL), (c, y, zb), (a, y, zb), (a, CY1, FL), (a, CY1, zb)], [(0, 1, 2), (0, 2, 3), (4, 0, 3), (4, 3, 5)])
    with b.at(CX1, 27.0, 2.62, rot=-90, lod=FINE) as p: p.box(-.09, .09, -.22, 0, 0, .50, "aluminium", skip="B")                                                  # lamp over the passage


def leaves(p, S, N, size, seed, k=2.0, w=.36, tone=(84, 26)):
    """Single leaves on points S of a surface with normals N: they hang like shingles, tips down and a little out."""
    g = np.random.default_rng(seed); n = len(S); up = np.array([0, 0, 1.0]); d = N * .40 + g.normal(size=(n, 3)) * .45 - up * .75; d /= np.linalg.norm(d, axis=1)[:, None]; s = np.cross(d, N); s /= np.linalg.norm(s, axis=1)[:, None] + 1e-9
    l = g.uniform(*size, n)[:, None]; o = S + N * g.uniform(.0, .06, n)[:, None] * k + up * l * .4; P = np.stack([o, o + d * l * .38 + s * l * w, o + d * l, o + d * l * .38 - s * l * w], 1); f = np.einsum("ij,ij->i", np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), N) < 0; P[f] = P[f][:, ::-1]
    v = N * 1.0 + up * .5 + d * .25 + s * g.normal(size=(n, 1)) * .35; C = np.clip(g.normal(*tone, n) + 26 * (g.uniform(size=n) > .86), 20, 200).astype(int); i = np.arange(n)[:, None] * 4; p.emit(P.reshape(-1, 3), np.concatenate([i + (0, 1, 2), i + (0, 2, 3)]), np.repeat(v, 4, 0), P.reshape(-1, 3)[:, :2], "leaf_green", None, np.repeat(C, 4), FINE)


def ivy(b, F, z0, z1, w, seed, dens=170):
    """Steep bank under ivy: F = line of its foot (the paving on the left hand), heights of foot and head at its points, w = depth of the slope."""
    F = np.array(F, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(F, axis=0).T))]; s = np.linspace(0, L[-1], max(3, int(L[-1] / .55))); f = np.c_[np.interp(s, L, F[:, 0]), np.interp(s, L, F[:, 1])]; t = np.gradient(f, axis=0); t /= np.hypot(*t.T)[:, None]; n = np.c_[t[:, 1], -t[:, 0]]; a, c = np.interp(s, L, z0), np.interp(s, L, z1); g = np.random.default_rng(seed)
    T, U = np.array([0, .10, .28, .55, .85, 1.0, 1.0]), np.array([0, .42, .78, .97, 1.03, .98, .70]); G = np.zeros((len(s), len(T), 3))
    for j in range(len(T)): k = g.normal(size=len(s)) * (.05 if 0 < j < 6 else 0); G[:, j, :2] = f + n * (T[j] * w + k)[:, None]; G[:, j, 2] = a + (c - a) * U[j] + g.normal(size=len(s)) * (.04 if 0 < j < 6 else 0)
    b.grid(G, "leaf_green", tint=60, seed=26, flip=True); K = int(L[-1] * (c - a).mean() * dens); u, v = g.uniform(0, len(s) - 1.001, K), g.uniform(0, 4.6, K); i, j = u.astype(int), v.astype(int); x, y = (u - i)[:, None], (v - j)[:, None]; e1, e2 = G[i + 1, j] - G[i, j], G[i, j + 1] - G[i, j]
    S = G[i, j] + e1 * x + e2 * y; N = np.cross(e2, e1); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9; leaves(b, S, N, (.09, .16), seed)


def shrub(b, x, y, z, r, h, seed, n=1100):
    """Clipped evergreen in a container: a dark core, uneven like a real crown, and single leaves."""
    with b.at(x, y, z) as p:
        g = np.random.default_rng(seed); a = np.linspace(0, 2 * np.pi, 15); q = np.array([-1, -.80, -.40, .05, .45, .80, 1]); lump = lambda a, q: 1 + .07 * np.sin(3 * a + seed) * np.cos(2 * q) + .05 * np.sin(5 * a + 2 * q + 1); c = h * .60; rz = h * .42
        R = lambda a, q: np.stack([np.cos(a) * r * np.sqrt(np.maximum(1 - q * q, 0)) * lump(a, q), np.sin(a) * r * np.sqrt(np.maximum(1 - q * q, 0)) * lump(a, q), c + rz * q * (1 + .04 * np.sin(4 * a))], -1)
        A, Q = np.meshgrid(a, q, indexing="ij"); G = R(A, Q) * (.90, .90, 1) - (0, 0, 0); G[:, 0] = (0, 0, c - rz); G[:, -1] = (0, 0, c + rz * .95); p.grid(G, "leaf_green", tint=60, seed=24, lod=ALL)
        a, q = g.uniform(0, 2 * np.pi, n), g.uniform(-.92, 1, n); N = np.c_[np.cos(a) * np.sqrt(1 - q * q), np.sin(a) * np.sqrt(1 - q * q), q]; leaves(p, R(a, q) * (.95, .95, .98), N, (.12, .20), seed)


PIT = [(-10.4, 27.2), (-8.3, 27.2), (-8.3, 18.4), (7.6, 18.4), (7.6, 14.0), (16.9, 14.0), (16.9, 18.17), (21.35, 18.17), (21.35, 21.46), (19.14, 21.46), (17.34, 23.93), (17.43, 24.44), (16.1, 26.52), (15.43, 27.9), (14.85, 29.2),
       (13.75, 29.6), (13.75, 38.52), (-8.3, 38.52), (-8.3, 30.9), (-10.4, 30.9)]
BANK = [(16.93, 24.12), (15.6, 26.2), (14.9, 27.6), (14.3, 28.8)]        # foot of the ivy


def plaza(b):
    """Sunken paving before the passage: old concrete slabs with dark joints, a hollow with the drain by the old wall. The ground is cut open here (PIT); .cache/work/centre/rich_terrain.py gives it the right height outside."""
    b.pit(PIT, PLAZA - .16, open=True); C, y0, y1 = "road_concrete", 24.29, 28.62; z = PLAZA
    b.poly([(*q, z) for q in [(12.78, 17.7), (13.5, 17.7), (13.5, 18.1), (17.02, 18.1), (17.02, 24.1), *BANK[1:3], (14.35, y1), (XB, y1), (XB, 27.3), (X1, 27.3), (X1, 27.0), (9.82, 27.0), (9.82, y0), (12.78, y0)]], C)
    b.collide([(*q, z) for q in ((9.9, 24.0), (17.2, 24.0), (17.2, 27.0), (9.9, 27.0), (12.6, 17.7), (17.2, 17.7), (XB, 27.0), (14.9, 27.0), (14.9, 28.65), (XB, 28.65))], [(0, 1, 2), (0, 2, 3), (4, 5, 1), (4, 1, 0), (6, 7, 8), (6, 8, 9)])
    X, Z = [13.5, 14.4, 15.3, 16.2, 17.0], [z, z - .08, z - .13, z - .08, z + .13]                    # hollow along the old building
    for k in range(4):
        A, B, D, E, F, G = [(X[k + i], y, h) for y, h in ((YB, None), (17.0, None), (18.12, z)) for i, h in ((0, h if h is not None else Z[k]), (1, h if h is not None else Z[k + 1]))]; b.quad(A, B, E, D, C); b.poly([D, E, G], C); b.poly([D, G, F], C); b.collide([A, B, D, E, F, G], [(0, 1, 3), (0, 3, 2), (2, 3, 5), (2, 5, 4)])
    a = np.array(BANK); ye = lambda x: np.interp(x, a[::-1, 0], a[::-1, 1]) if x > a[-1, 0] else y1
    J = [((x, y0 if x < 12.78 else 17.7 if x < 13.5 else 18.12), (x, 27.0 if x < X1 else min(ye(x), y1))) for x in (10.73, 11.75, 12.9, 14.29, 15.62)] + [((9.82, 25.66), (15.9, 25.66)), ((12.2, 27.05), (15.1, 27.05)), ((12.78, 22.9), (17.0, 22.9)), ((12.78, 21.4), (17.0, 21.4)), ((12.78, 19.8), (17.0, 19.8))]
    for p, q in J: p, q = np.array(p), np.array(q); d = (q - p) / np.hypot(*(q - p)); n = np.array([-d[1], d[0]]) * .007; b.poly([(*(p - n), z + .0015), (*(q - n), z + .0015), (*(q + n), z + .0015), (*(p + n), z + .0015)], SV, lod=FINE)


def outside(b):
    """Way down from the street: eight steps, a landing and two more between white cheek walls, planters, the bank under ivy, the strip along the south wall. Photograph exterior_02 and lidar, 5 cm."""
    x0, r, t, R = 17.0, .178, .29, 18.28; yl = lambda x: 23.84 if x < 17.24 else max(23.84 - (x - 17.24) * 1.39, 21.35); top = lambda k: PLAZA + k * r; C = "step_concrete"; St = [(x0 + k * t, top(k + 1)) for k in range(8)] + [(20.5, top(8) + .165), (20.8, top(8) + .33)]
    for k, (a, z) in enumerate(St):
        e = St[k + 1][0] + .03 if k < 9 else 21.5; b.extrude([(a, R), (e, R), (e, yl(e)), (a, yl(a))], z - r - .25, z, C, skip=(1, 2), tol=(0, 0, 0), lod=ALL if k % 3 == 1 or k == 9 else MID, tint=118 + (k * 29) % 22)
    b.collide([(x0 - .1, R, PLAZA), (x0 - .1, 23.9, PLAZA), (19.03, yl(19.03), top(8)), (19.03, R, top(8)), (20.35, R, top(8)), (20.35, 21.35, top(8)), (21.0, 21.35, St[-1][1]), (21.0, R, St[-1][1]), (21.5, R, St[-1][1]), (21.5, 21.35, St[-1][1])], [(0, 3, 2), (0, 2, 1), (3, 4, 5), (3, 5, 2), (4, 7, 6), (4, 6, 5), (7, 8, 9), (7, 9, 6)])
    b.garden_wall([(16.80, 23.97), (17.10, 23.96), (17.30, 23.90), (18.68, 22.02), (19.14, 21.41)], [-.33, -.24, .03, 1.08, 1.18], WH, thick=.22, coping=0, base=-1.9); b.garden_wall([(19.2, 21.46), (21.1, 21.46)], [1.10, .98], WH, thick=.20, coping=0, base=-.6)
    b.garden_wall([(16.85, 18.17), (16.97, 18.17), (19.0, 18.17), (21.4, 18.17)], [-.27, -.23, 1.17, 1.19], WH, thick=.22, coping=0, base=-1.9)
    # containers: beside the stairs (crape myrtles stand in it), on the edge of the platform, a low cabinet by the old wall
    M = "mulch_pine"; b.garden_wall([(16.95, 16.68), (18.9, 16.68), (18.9, 18.0), (16.95, 18.0)], -.30, WH, thick=.18, closed=True, coping=0, base=-1.9); b.poly([(17.0, 16.7, -.36), (18.85, 16.7, -.36), (18.85, 18.0, -.36), (17.0, 18.0, -.36)], M)
    b.garden_wall([(12.61, 17.26), (13.66, 17.26), (13.66, 18.44), (12.61, 18.44)], -.27, WH, thick=.12, closed=True, coping=0, base=-1.5); b.poly([(12.6, 17.25, -.33), (13.67, 17.25, -.33), (13.67, 18.45, -.33), (12.6, 18.45, -.33)], M); shrub(b, 13.13, 17.85, -.33, 1.28, 2.15, 5)
    for a in (0, 2.1, 4.2): b.pipe([(13.13 + .06 * np.cos(a), 17.85 + .06 * np.sin(a), -.34), (13.13 + .28 * np.cos(a), 17.85 + .28 * np.sin(a), .35)], .035, "wood_weathered", n=(5, 0, 0), lod=FINE)
    b.box(15.8, 16.8, 15.75, 16.96, -1.7, -1.0, "stucco_tan", skip="D", lod=MID, collide=True); [b.box(x, x + .03, 16.955, 16.975, -1.2, -1.03, "stucco_tan", skip="DB", lod=FINE, bevel=0, tint=60) for x in (15.8, 16.28, 16.77)]
    # rails: flat steel on the cheek walls, a pipe rail in the middle, a loop on the upper steps
    S = "paint_charcoal"; b.bar([(16.74, 23.82, -.50), (17.22, 23.76, -.30), (19.02, 21.28, .98)], .04, .09, S, lod=MID); b.bar([(16.96, 18.35, -.47), (19.22, 18.35, .95)], .04, .09, S, lod=MID)
    for P0, P1, o in (((17.22, 23.76, -.30), (19.02, 21.28, .98), (.06, .05)), ((16.96, 18.35, -.47), (19.22, 18.35, .95), (0, -.07))):
        for k in (.06, .36, .66, .95): v = np.array(P0) * (1 - k) + np.array(P1) * k; b.bar([(v[0], v[1], v[2]), (v[0] + o[0], v[1] + o[1], v[2])], .025, .04, S, lod=FINE)
    pp = [(16.44, 19.85, -.36), (16.78, 19.85, -.36), (18.89, 19.85, 1.105), (19.24, 19.85, 1.105)]; b.pipe(pp, .021, S, n=(8, 4, 0), lod=MID); [b.pipe([(x, 19.85, z - .05), (x, 19.85, h)], .019, S, n=(8, 4, 0), lod=MID) for x, z, h in ((16.45, PLAZA, -.36), (18.08, top(4), .62), (19.23, top(8), 1.10))]
    b.pipe([(20.25, 20.0, top(8) - .05), (20.25, 20.0, 1.28), (20.61, 20.0, 1.43), (20.61, 20.0, .35)], .021, S, n=(8, 4, 0), lod=MID); b.collide_box(16.42, 19.26, 19.82, 19.88, PLAZA, 1.1); b.collide_box(20.22, 20.64, 19.97, 20.03, .1, 1.4)
    # bank under ivy with old sleepers at its foot; strip along the south wall with two steps up to it
    F = BANK; ivy(b, F, [-.98, -.95, -.98, -.98], [1.02, 1.08, 1.02, 1.0], 1.25, 3); ivy(b, [(14.3, 28.8), (13.3, 29.05), (13.22, 31), (13.22, 35), (13.22, 38.3)], [-.9, -.8, -.75, -.7, -.65], [1.0, 1.05, 1.12, 1.35, 1.85], .95, 4, 45)
    b.collide([(x + .12, y + .08, z) for x, y in [*F, (13.3, 29.05), (13.22, 38.3)] for z in (-1.4, 1.0)], [t for k in range(5) for t in ((2 * k, 2 * k + 2, 2 * k + 3), (2 * k, 2 * k + 3, 2 * k + 1))])
    g = np.random.default_rng(8)
    for (p, q) in zip(F, F[1:]):
        p, q = np.array(p), np.array(q); d = (q - p) / np.hypot(*(q - p)); L = np.hypot(*(q - p)); n = np.array([d[1], -d[0]])
        for h in range(2):
            with b.at(tint=int(g.integers(40, 110))) as o: o.bar([(*(p + d * (.05 + .1 * h) - n * (.10 - .05 * h)), PLAZA + .10 + .19 * h), (*(p + d * (L - .04) - n * (.09 - .05 * h)), PLAZA + .09 + .19 * h + g.normal() * .02)], .19, .185, "wood_weathered", lod=MID if h else ALL)
    lay = lambda q, mat: (b.poly(q, mat), b.collide(q, [(0, 1, 2), (0, 2, 3)])); lay([(XB, 28.95, -.80), (13.3, 28.95, -.80), (13.3, 38.4, -.62), (XB, 38.4, -.62)], "walk_concrete"); m = (PLAZA - .80) / 2
    b.poly([(XB, 28.62, m), (13.9, 28.62, m), (13.9, 28.95, m), (XB, 28.95, m)], C); [b.quad((XB, y, z0), (13.9, y, z0), (13.9, y, z1), (XB, y, z1), C, tint=108) for y, z0, z1 in ((28.62, PLAZA - .2, m), (28.95, m, -.80))]; b.collide([(XB, 28.45, PLAZA), (13.9, 28.45, PLAZA), (13.9, 29.1, -.80), (XB, 29.1, -.80)], [(0, 1, 2), (0, 2, 3)])
    b.garden_wall([(XB, 38.52), (14.3, 38.52)], [2.15, 2.25], WH, thick=.24, coping=0, base=-1.2); b.garden_wall([(14.2, 38.4), (14.2, 36.6)], [2.2, 1.75], WH, thick=.2, coping=0, base=-.2)


LEAD = None


def build():
    global LEAD
    b = Building("rich", "Rich Memorial Building", osm=["relation/1629348"], origin=(90.751, -133.327), angle=-77.8, floors=(FL, 3.20, 7.75)); LEAD = leader(); b.thrift = True
    main_block(b); main_roof(b); portal(b); extension(b); drum(b); undercroft(b); court(b); plaza(b); outside(b)
    b.note("Rich Memorial Building: the windows on the east side and on the south side behind the passage are a guess with the rhythm of the south face; the north way out of the court, the lobby doors and the glazing of the undercroft follow two photographs without exact place.")
    b.note("Rich Memorial Building: rear wall of the old block and the narrow lane behind it are inferred from the front; roof lights are drawn as plain boxes with one window.")
    return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
