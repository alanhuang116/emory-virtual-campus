"""Rich Memorial Building (Philip Shutze, 1947) with the extension of about 1973 behind it. Emory no. 1720, OSM relation/1629348.

Frame: x runs to the right (south) along the west front, x = 0 is the axis of its pavilion, y = 0 the wall of the wings, y goes east through the main block (15.2 m) and the
extension (44 m), z = world height. Sources: roof planes, parapets and the plan of the extension from the 2018 lidar; west front, steps, door and eaves from eight solved photographs
(poses/rich.json, 1-3 cm); south face of the extension from at_06 and the lidar (0.1 m); passage, court and lean-to from exterior_01, exterior_02 and courtyard_01, all solved (1-2 px, 5 cm);
north side and what one sees from the air from the lidar, two aerials of June 2024 and a night photograph taken in the street (0.2 m). East side: the top row of windows
is on one photograph taken from the business school, the floor below it is a guess."""
import copy, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from kit import *
from kit.mesh import prism_mesh

WH, LS, BZ, GL, PW, CU, SL, SV, ST, RM = "stucco_bright", "limestone_buff", "bronze_dark", "glass_window", "paint_white", "copper_aged", "roof_slate", "shadow_void", "step_granite", "roof_membrane"
BS, INK, GR = "stucco_cream", "metal_taupe", "roof_gravel"                 # painted base, letters, flat roofs of the extension
XS, PX, PY, YB = 19.03, 5.06, -.42, 15.20                                # half length, half width and front of the pavilion, east wall of the main block
BAYS, PAV = (7.11, 10.32, 13.53, 16.74), (-3.20, 0, 3.20)                # window axes from the middle of the front
ENDS = (2.80, 6.00, 9.20, 12.40)                                         # the same on the two short sides (y)
V1, V2, V3 = -.07, 3.80, 8.25                                            # sills of the three floors
BED, TOP = 10.885, 11.42                                                 # foot and upper edge of the main cornice
RAKE, APEX = .404, 13.70                                                 # slope of the pediment, upper edge of its cornice in the middle
SOF, SOS, FL, PLAZA = 2.03, 2.22, -.87, -1.21                            # extension: ceiling of the way north and of the south passage, brick floor of the court, ground outside
X0, X1, XB, YW, YE, YF = -10.20, 12.96, 10.60, 17.12, 26.95, 44.05       # extension: north wall, south face, south face behind the passage, west, end of the front box, east
N0, NX, G = -16.90, -11.50, 2.79                                          # block at the north-east corner: north face, its south end; grid of the windows
YN, YC, XJ, XE = 17.65, 29.25, -8.95, -8.30                                # stair hall: its west wall; corner of the north wing over the terrace; edge of the roofs over the joints beside the hall; south end of the hall above the roof
CX0, CX1, CY0, CY1 = -3.18, 3.48, 23.62, 33.80                             # court: north, south and west wall, glass of the top floor in the east
P0, P1, D1, D2 = 25.65, 28.78, 28.68, 31.33                                # way through the building: its west and east side; front edges of the two terraces east of the court
ST2 = "cast_stone"                                                         # ledges and copings of the extension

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
    def __init__(self, w, h, n, *, foot=.10, bar=None, doors=(), m=.06, at=None, **kw): super().__init__(w, h, mat=BZ, **{"depth": .10, "use": "lobby", **kw}); self.n, self.low, self.bar, self.doors, self.m, self.at = n, foot, bar, tuple(doors), m, at
    def _cells(self): a, m = self.w / 2 - .05, self.m / 2; s = np.linspace(-a, a, self.n + 1) if self.at is None else np.r_[-a, self.at[1:-1], a]; return [(s[k] + (m if k else 0), s[k + 1] - (m if k < self.n - 1 else 0)) for k in range(self.n)], [(self.low, self.h - .06)] if not self.bar else [(self.low, self.bar - .03), (self.bar + .03, self.h - .06)]
    def inset2(self): return .08
    def fill(self, p, mat):
        a, H, y = self.w / 2, self.h, self.depth; X, Z = self._cells(); plate(p, (-a, a, 0, H), y, [(*x, *z) for x in X for z in Z], .06, BZ, self.glass)
        for k in self.doors:
            x0, x1 = X[k]; top = Z[0][1]; p.frame(x0 + .005, x1 - .005, .012, top, (.09, .09, .22, .09), y - .008, y + .05, BZ, lod=FINE); s = 1 if (k + 1 in self.doors) else -1; xh = x1 - .07 if s > 0 else x0 + .07
            p.pipe([(xh, y - .008, .85), (xh, y - .06, .85), (xh, y - .06, 1.20), (xh, y - .008, 1.20)], .012, "aluminium", n=(5, 0, 0), caps=False, lod=FINE)
        if self.doors: u = (X[self.doors[0]][0] + X[self.doors[-1]][1]) / 2; p.box(X[self.doors[0]][0], X[self.doors[-1]][1], y - .10, y + .05, 0, .012, BZ, skip="BD", lod=FINE); p.mark("door", u, 0, 0, w=round(X[self.doors[-1]][1] - X[self.doors[0]][0], 2), button=True, reader=True, glass=True, h=Z[0][1])
        p.quad(*rect((-a, a, 0, H), y + .05), BZ, lod=(1,)); [p.quad(*rect((*x, *z), y), self.glass, lod=(1,)) for x in X for z in Z]; p.quad(*rect((-a + .06, a - .06, self.low, H - .06), 0), self.glass, lod=FAR)


W1, W2, W3 = Bronze(1.38, 2.27, use="hall"), Bronze(1.38, 2.93, (2.17, 2.33), use="hall"), Bronze(1.38, 2.24, (1.75, 1.89), use="hall")
S2 = dict(h=.13, out=.08, ext=.08, mat=BZ)
E2, E3 = Bronze(1.38, 2.93, (2.17, 2.33), sill=S2, depth=.07, use="hall"), Bronze(1.38, 2.24, (1.75, 1.89), sill=S2, depth=.07, use="hall")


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


QUOINS = ((0, True), (5, False), (6, True), (7, False), (2, False, (.42, None)), (3, False, (None, .42)))      # corner, side of the longest block, given lengths


def quoins(b, w, c, first, back=None, out=.045):
    """Blocks of limestone round corner c, .81 and .48 long in turn. first: the uppermost one is long on the side before the corner. back: length of all on that side."""
    f, g = w[c - 1], w[c]; q = w.pts[c]; m = q + (f.out + g.out) * out
    for k, z in enumerate(TOPS):
        long = (k % 2 == 0) == first; a, d = (.81, .48) if long else (.48, .81); a = back[0] if back and back[0] else a; d = back[1] if back and back[1] else d
        ring = [q - f.dir * a, q - f.dir * a + f.out * out, m, q + g.dir * d + g.out * out, q + g.dir * d, q]; b.extrude(ring, z - .365, z, LS, bottom=True, tint=128 + (k * 37 + c * 11) % 15 - 7, lod=MID, tol=(0, 0, 0), skip=(4, 5))
    for s, u0, u1 in ((f, f.L - min(back[0] if back and back[0] else .47, .47), f.L), (g, 0, min(back[1] if back and back[1] else .47, .47))):
        with s.on() as p: p.quad(*rect((u0, u1, -.60, 2.65), -.012), LS, tint=40, lod=FINE)


PIPES = ((-11.87, 0, 0), (11.87, 0, 0), (XS, 7.60, 90), (11.92, YB, 180), (-XS, 7.60, -90))                      # leader heads with their pipes: x, y, side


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
    for q in QUOINS: quoins(b, w, *q)
    cornice(b, w); pediment(b, pv)
    for x, y, rot in PIPES: b.put(LEAD, x, y, 0, rot=rot)
    for f, us in ((fl, (3.7, 9.8)), (fr, (3.9, 10.0)), (se, (1.15, 10.8)), (no, (3.9, 11.0))):      # vents of the crawl space in the base
        for u in us:
            with f.on(u, -1.12) as p, p.lod(FINE): p.box(-.17, .17, -.040, -.031, 0, .20, SV, skip="BLRTD", bevel=0); [p.box(-.17, .17, -.047, -.03, z, z + .012, BZ, skip="BLR", bevel=0) for z in (.03, .07, .11, .15)]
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
        y = -.068; a, H = .755, 3.0; A = .865; q = [(-.70, .70, 2.29, H - .05), (-.70, -.505, .16, 2.21), (.505, .70, .16, 2.21)]; plate(p, (-a, a, 0, H), y, q + [(-.462, .462, .012, 2.212)], .05, BZ); [p.panes(v[:2], v[2:], y + .048, GL) for v in q]; p.quad(*rect((-a, a, .02, H), y + .02), BZ, lod=(1,)); [p.quad(*rect(q, y), GL, lod=(1,)) for q in ((-.70, .70, 2.29, H - .05), (-.70, .70, .2, 2.21))]
        p.quad(*rect((-.7, .7, .2, H - .05), -.03), GL, lod=FAR); g = y - .012; p.frame(-.46, .46, .025, 2.20, (.125, .125, .27, .11), g, g + .05, BZ, lod=FINE); p.mbar(-.335, 1.10, .335, 1.10, .16, g + .001, g + .05, BZ, lod=FINE); p.panes((-.335, .335), (.295, 1.02), g + .045, GL); p.panes((-.335, .335), (1.18, 2.09), g + .045, GL)
        for x in (-.465, .465): p.quad(*rect((x - .004, x + .004, .025, 2.21), y - .006), SV, lod=FINE)
        p.pipe([(.40, g, 1.03), (.40, g - .055, 1.03), (.28, g - .055, 1.03)], .011, "aluminium", n=(6, 0, 0), lod=FINE); p.disc(.40, g, 1.16, .03, .012, "aluminium"); p.box(-.40, -.12, g - .05, g, 2.115, 2.165, BZ, skip="B", lod=FINE, bevel=0); [p.box(-.475, -.455, g - .012, g, z, z + .11, BZ, skip="B", lod=FINE, bevel=0) for z in (.22, 1.10, 1.95)]
        p.box(-A, A, -.52, .0, -.02, .022, ST, skip="BD", lod=FINE)
        for s in (-1, 1):                                                                          # linings: a board beside the frame and three panels in the depth of the opening
            p.box(*sorted((s * a, s * A)), y - .015, 0, .02, 3.09, "paint_cream", skip="BTD", lod=FINE, bevel=0)
            with p.at(s * A, 0, 0, rot=-90 if s < 0 else 90) as q:
                x0, x1 = sorted((-s * .10, -s * .40))
                for z0, z1 in ((.12, .42), (.52, 2.12), (2.22, 2.62)): q.frame(x0, x1, z0, z1, .035, -.022, 0, "paint_cream", lod=FINE, outer=0.0)
        p.box(-a, a, y - .02, 0, H, 3.09, "paint_cream", skip="BT", lod=FINE, bevel=0);
        with p.at(0, -.26, 3.088, lod=FINE) as q: q.box(-.10, .10, -.07, .07, -.012, 0, BZ, skip="T", bevel=0); q.quad((-.08, .05, -.017), (.08, .05, -.017), (.08, -.05, -.017), (-.08, -.05, -.017), "lamp_glow"); q.mark("light", 0, 0, -.1, light="wall")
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
            p.quad(*rect((*X(1.2, 1.74), -.60, 2.24), PY - .012), LS, tint=40, lod=FINE)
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


def sheet(b, G, mat, out, **kw):
    """Grid of points that is turned so that it faces `out`."""
    G = np.asarray(G, float); n = np.cross(G[1:, 0] - G[:-1, 0], G[:-1, 1] - G[:-1, 0]).sum(0); b.grid(G if n @ np.asarray(out, float) > 0 else G[::-1], mat, **kw)


def crest(b, q, n, e=.26, d=.45, floor=None):
    """Top and inner side of a cheek wall whose upper edge runs through the points q = (x, y, z): e thick along the plan vector n, the inner side d deep. Not deeper:
    from 5 m2 on the packer takes the inner side for a wall of its own, and the two halves of every piece of the top are then lit after different walls (zigzag).
    floor: height of the roof beside it; a second sheet 35 mm behind the first one goes down to there. From the air one looks at the inner side of one cheek over the other."""
    A = np.array(q, float); n = np.r_[np.array(n, float), 0]; B = A + n * e; sheet(b, np.stack([A, B], 1), WH, (0, 0, 1)); sheet(b, np.stack([B - (0, 0, d), B], 1), WH, n)
    if floor is not None: C = B - n * .035 - (0, 0, d - .05); C[:, 2] = np.maximum(C[:, 2], floor + .02); D = C.copy(); D[:, 2] = floor; sheet(b, np.stack([D, C], 1), WH, n)


def coping(b, path, prof, mat, **kw):
    """A coping that the far stage does without. The middle stage is made from the far one, so it is told once more: from the air the parapet would be a sheet without a back."""
    b.sweep(path, prof, mat, tol=(0, .02, .1), min_out=(0, 0, 9), **kw)
    with b.middle_only(): b.sweep(path, prof, mat, tol=(0, .02, .1), min_out=(0, 0, 0), lod=(1,), **kw)


def wedge(b, out, inn, lo, hi, n):
    """What stays open at the end of a coping: a sweep closes its profile with a straight line from the inner foot to the outer edge. out, inn: plan points of the two sides, lo: foot, hi: lower edge of the coping
    outside, n: plan vector in which the end looks."""
    t = np.array([(*out, lo), (*inn, lo), (*out, hi)], float); b.poly(t if np.cross(t[1] - t[0], t[2] - t[0])[:2] @ np.array(n, float) > 0 else t[::-1], LS, tint=118)


def joint_roof(b, x0, x1, y0, y1, z, foot, on=0.0):
    """Roof over one of the glazed joints between old block, stair hall and wing: it is lower than the parapets beside it and its edge x0 stands out in front of the glass. White front down to the height
    `foot`, soffit, low parapet with the same coping as everywhere, gravel behind it as far as x1. on: the parapet runs past y1 beside the end of the high one."""
    s = 1 if x0 > x1 else -1; q = [(x0, y0), (x0, y1)][::s]; r = lambda a, c, h, up: b.poly([(a, y0, h), (c, y0, h), (c, y1, h), (a, y1, h)][::up if c > a else -up], WH if up < 0 else GR, tint=118 if up < 0 else 70)
    b.quad((*q[0], foot), (*q[1], foot), (*q[1], z), (*q[0], z), WH); r(x0, x1, foot, -1); abs(x1 - x0) > .5 and r(x0 - s * .30, x1, 11.24, 1)
    b.sweep([(x0, y0), (x0, y1 + on)][::s], Profile(0, -.17).to(.05, -.17).to(.05, .0).to(-.36, .012).to(-.36, 11.2 - z), LS, z=z, tol=(0, .02, .1), min_out=(0, 0, 0), tint=118)
    for y, n in ((y0, -1), (y1 + on, 1)): wedge(b, (x0, y), (x0 - s * .36, y), 11.2, z - .17, (0, n))


# ------------------------------------------------------------------------------------------------ extension
def extension(b):
    """The extension of 1973: white boxes with the windows of the old building on a grid of 2.79 m. South face from at_06 (x = 13.0 fits both the photograph and the lidar), parapets and north side from the
    lidar, an oblique aerial and the night photograph from the street (0.2 m)."""
    ring = [(9.0, YB), (9.0, YW), (X1, YW), (X1, YE), (XB, YE), (XB, YF), (NX, YF), (NX, 36.8), (X0, 36.8), (X0, YC), (XJ, YC), (-8.0, YC), (-8.0, YB)]; T, J = 12.13, 11.72
    w = b.walls(ring, z1=[11.24, *[T] * 9, 11.24, 11.24], z0=[-1.6, SOS, SOS, SOS, -1.5, .9, 9.8, -1.6, -1.6, SOF, SOF, -2.0], closed=False, mat=WH, name="extension")
    jt, wb, so, ea, sb, ee, nx, sl, no, nw, _, in_ = [w[k] for k in range(12)]
    jt.put(Ribbon(1.70, 2.85, 2, foot=.10, bar=2.20, doors=(0,), depth=.12), .97, FL); jt.put(Ribbon(1.70, 6.92, 2, bar=4.05, foot=.06, depth=.12, use="stair"), .97, 3.48)
    for op, v in ((E2, 3.60), (E3, 8.05)):
        vary(so, op, v, [2.17, 4.96, 7.75]); vary(sb, op, v, [3.48 + G * k for k in range(5)]); vary(ee, op, v, [2.68 + G * k for k in range(7)]); vary(no, op, v, [.79, .79 + G, .79 + 2 * G])
    sb.row(Bronze(1.38, 1.60, sill=S2, use="library"), .25, [3.48 + G * k for k in range(3)], rooms=2); sb.put(Door(.98, 2.13, leaves=1, leaf=Leaf("p", ()), mat="metal_taupe", use="hall"), 10.76, -.60)            # service door at the end of the strip: a guess
    with sb.on(10.76, 1.78) as p: p.wall_light("pack")
    with so.on(0, 6.55) as p, p.lod(FINE): p.quad((2.9, -.002, 0), (so.L, -.002, 0), (so.L, -.002, .008), (2.9, -.002, .008), WH, tint=20)                       # joint in the stucco
    in_.put(Ribbon(1.5, 7.0, 2, bar=4.1, depth=.35, use="stair"), YC - 26.47, 3.52); in_.put(Void(P1 - P0, SOF + 2.2, depth=.3), YC - (P0 + P1) / 2, -2.20)
    b.sweep(w.route(list(range(1, 10)))[0][0], Profile(0, -.17).to(.05, -.17).to(.05, .0).to(-.36, .012).to(-.36, -.90), LS, z=T, tol=(0, .02, .1), min_out=(0, 0, 0), tint=118)
    b.poly([(*q, 11.24) for q in ring], GR, holes=[[(CX0 + .1, CY0 + .58, 11.24), (CX0 + .1, CY1, 11.24), (CX1 - .1, CY1, 11.24), (CX1 - .1, CY0 + .58, 11.24)]], tint=70)
    # roofs over the three joints. Lidar: 11.70 to 11.76, their edges at x = 9.28 and -8.95, gravel and no parapet between them and the big roof; the southern one on at_06, the north-eastern one on both aerials of 2024
    joint_roof(b, 9.28, 9.0, YB, YW, 11.75, 10.42, .30); joint_roof(b, XJ, -8.0, P0, YC, J, 10.55, .30); joint_roof(b, XJ, -8.0, YB, YN, J, 10.55)
    b.poly([(XE - .02, YN, 11.24), (-8.0, YN, 11.24), (-8.0, P0, 11.24), (XE - .02, P0, 11.24)], GR, tint=70)                      # gravel up to the end of the stair hall
    for x, y, n in ((XJ, YC, 1), (9.0, YW, -1)): wedge(b, (x, y), (x, y + .36), T - .90, T - .17, (n, 0))      # ends of the high parapet at the joints
    b.box(XJ + .03, -8.0, YB, YN, 3.20, 3.69, WH, skip="RFB", bevel=0)                                                  # a floor on the second storey between old block and stair hall: six points of the lidar, 3.68 to 3.70
    # shadow: round the court with its steps, not over it; the ground floor under the south front stays open
    for q, z0, z1 in (([(-7.8, 16), (8.0, 16), (8.0, 23.9), (-7.8, 23.9)], 2.2, 11.6), ([(8.0, 17.3), (12.8, 17.3), (12.8, 26.8), (8.0, 26.8)], 2.4, 11.9), ([(-7.8, 23.9), (CX0, 23.9), (CX0, 29.4), (-7.8, 29.4)], 2.2, 11.9), ([(-10.0, 29.4), (CX0, 29.4), (CX0, 43.8), (-10.0, 43.8)], 2.2, 11.9), ([(CX1, 23.9), (8.0, 23.9), (8.0, 27.1), (10.4, 27.1), (10.4, 43.8), (CX1, 43.8)], 2.3, 11.9),
                      ([(CX0, CY1), (CX1, CY1), (CX1, 43.8), (CX0, 43.8)], 0, 11.9), ([(CX0, D2), (CX1, D2), (CX1, CY1), (CX0, CY1)], 0, 7.6), ([(CX0, P1 + .1), (CX1, P1 + .1), (CX1, D2), (CX0, D2)], 0, 3.4), ([(-16.7, 36.0), (-10.0, 36.9), (-10.0, 43.8), (-16.7, 43.4)], -1, 11.4), ([(CX1 + .2, 29.0), (10.4, 29.0), (10.4, 43.8), (CX1 + .2, 43.8)], -1, 2.3), ([(-10.0, 29.6), (CX0 - .1, 29.6), (CX0 - .1, 43.8), (-10.0, 43.8)], -1, 2.3)): b.shadow(*prism_mesh(q, z0, z1))
    # equipment, two long roof lights that cut into the slope of the old roof, the low gable over the back of the old building between them
    with b.at(-11.05, 38.4, 11.24) as p: p.equipment(1.7, 1.25, 2.15)
    for x0, x1 in ((-7.66, -4.45), (3.13, 6.44)):
        b.walls([(x0, 11.9), (x1, 11.9), (x1, 21.85), (x0, 21.85)], z1=14.13, z0=11.1, mat=WH, name="roof light", collide=False); b.poly([(x0, 11.9, 14.13), (x1, 11.9, 14.13), (x1, 21.85, 14.13), (x0, 21.85, 14.13)], "roof_membrane", tint=150)
    r = lambda x: 13.42 - .355 * abs(x - .1); b.poly([(-4.45, 11.8, r(-4.45)), (.1, 11.8, 13.42), (.1, 15.72, 13.42), (-4.45, 15.72, r(-4.45))], SL); b.poly([(.1, 11.8, 13.42), (3.13, 11.8, r(3.13)), (3.13, 15.72, r(3.13)), (.1, 15.72, 13.42)], SL)
    b.poly([(3.13, 15.35, 11.2), (-4.45, 15.35, 11.2), (-4.45, 15.35, r(-4.45) - .02), (.1, 15.35, 13.40), (3.13, 15.35, r(3.13) - .02)], WH); b.poly([(-4.45, 15.35, r(-4.45) - .03), (.1, 15.35, 13.39), (.1, 15.72, 13.39), (-4.45, 15.72, r(-4.45) - .03)][::-1], WH, lod=MID); b.poly([(.1, 15.35, 13.39), (3.13, 15.35, r(3.13) - .03), (3.13, 15.72, r(3.13) - .03), (.1, 15.72, 13.39)][::-1], WH, lod=MID)
    return w


def north_east(b):
    """Block at the north-east corner: a gable wall with curved shoulders, a window round the corner on the second floor. Between it and the wing a slot one metre wide. The two long walls stand free and end at 10.15;
    0.6 m behind them the block itself goes up to a flat roof at 11.29 (lidar; the laser reached the ground in both slots; the night photograph shows the level top of the western one, both aerials a dark band behind the eastern one)."""
    y0, y1 = 35.20, 43.95; w = b.walls([(NX, y1), (N0, y1), (N0, y0), (NX, y0), (NX, 36.8)], z1=[10.15, 10.6, 10.15, 12.13], z0=[.9, -1.6, -1.6, -1.6], closed=False, mat=WH, name="north-east block")
    S = [(0, 10.60), (.30, 11.05), (.60, 11.33), (.95, 11.54), (1.30, 11.66), (1.70, 11.72)]; O = [(y0 + d, z) for d, z in S] + [(y1 - d, z) for d, z in S[::-1]]; w[1].gable(*[(y1 - y, z) for y, z in O[::-1]])
    for f, u in ((w[1], w[1].L - .63), (w[2], .63)): f.put(Ribbon(1.14, 2.90, 1, bar=2.18, use="hall", foot=.08), u, 3.60)
    [b.box(N0 - e, N0 + .075, y0 - e, y0 + .075, 3.60, 6.50, BZ, skip="TD", lod=l, bevel=0) for l, e in ((FINE, .006), ((1,), .03), (FAR, .05))]; crest(b, [(N0, y, z) for y, z in O], (1, 0), .30, .55); b.quad((N0 + .3, y1, 10.0), (N0, y1, 10.0), (N0, y1, 10.6), (N0 + .3, y1, 10.6), WH); b.quad((N0, y0, 10.0), (N0 + .3, y0, 10.0), (N0 + .3, y0, 10.6), (N0, y0, 10.6), WH)
    b.quad((NX, YF, .4), (NX, y1, .4), (NX, y1, 9.85), (NX, YF, 9.85), WH)                                     # the step of 10 cm between this block and the wing
    m0, m1, xi, xe = y0 + .60, y1 - .60, N0 + .28, NX - .30; b.poly([(xi, m0, 11.29), (NX, m0, 11.29), (NX, m1, 11.29), (xi, m1, 11.29)], GR, tint=60)
    for a, c, m, g, s, x in ((y0, y0 + .22, m0, -.14, 1, xe), (y1, y1 - .22, m1, 2.87, -1, NX)):                          # slot behind the western and behind the eastern wall: top and back of the wall, the ground, both ends
        f = b.walls([(xi, m), (x, m)][::s], z1=11.29, z0=g, closed=False, mat=WH, name="slot", shadow=False, collide=False); f[0].put(Ribbon(4.30, 3.15, 4, foot=.06, depth=.08, use="hall"), f[0].L / 2, 7.95)      # dark like glass on both aerials, more is not known
        up = lambda p, q, z, mat, **kw: b.poly([(p[0], p[1], z), (q[0], p[1], z), (q[0], q[1], z), (p[0], q[1], z)][::1 if (q[0] - p[0]) * (q[1] - p[1]) > 0 else -1], mat, **kw)
        up((xi, a), (NX, c), 10.15, WH, tint=122); up((xi, c), (x, m), g, GR, tint=90); b.quad(*[(xi, c, g), (x, c, g), (x, c, 10.15), (xi, c, 10.15)][::-s], WH)
        for u, k, z in ((xi, 1, 11.2), (x, -1, 9.9 if s > 0 else 9.8)): b.quad(*[(u, c, g), (u, m, g), (u, m, z), (u, c, z)][::s * k], WH)
    b.box(NX - .30, NX, y0, 37.1, 9.9, 12.13, WH, skip="DR", bevel=0)
    b.box(N0 - .30, N0, y1 - .32, y1, 6.60, 10.62, WH, skip="R", bevel=0)                                       # fin at the far end of the north face
    with w[2].on(.52, .29) as p, p.lod(FINE): p.box(-.09, .09, -.012, 0, 0, .40, "louver", skip="B", bevel=0)


def drum(b):
    """Stair hall on the north side in three steps, each between two white cheek walls whose upper edge comes down in a curve; the corner towards the yard is cut off at 45 degrees. Curved terrace over the way out of
    the passage. Lidar (0.1-0.2 m), oblique aerial, night photograph from the street (low block 2 cm, its window 5 cm)."""
    y0, y1, xu, xl, xn, yc = YN, P0, -14.40, -17.0, -18.90, 23.60; Z = lambda q, Y: [(x, Y, z) for x, z in q]
    U = [(XE, 15.58), (-11.55, 15.60), (-11.95, 15.48), (-12.30, 15.16), (-12.65, 14.72), (-13.30, 13.82), (-14.05, 12.72), (-14.40, 12.30)]; V = [(-14.40, 12.30), (-15.0, 11.50), (-15.5, 10.62), (-15.95, 9.86), (-16.4, 9.36), (-17.0, 8.97)]; W = [(-17.0, 3.72), (-17.5, 3.20), (-18.0, 2.66), (-18.5, 2.17), (-18.9, 1.95)]
    # upper hall
    w = b.walls([(-8.0, y1), (xu, y1), (xu, y0), (-8.0, y0)], z1=[11.22, 12.20, 11.22], z0=-1.5, closed=False, mat=WH, name="stair hall"); w[0].gable((-8.0 - XE, 11.22), *[(-8.0 - x, z) for x, z in U]); w[2].gable(*[(x - xu, z) for x, z in U[::-1]], (XE - xu, 11.22))
    # south end, 4.3 m of plain wall over the big roof: its edge at -8.3 (fifteen double returns) and the kerb as high as the cheeks are measured, that nothing is in the wall is a guess
    b.quad((XE, y0, 11.2), (XE, y1, 11.2), (XE, y1, 15.58), (XE, y0, 15.58), WH); crest(b, [(XE, y0 + .26, 15.58), (XE, y1 - .26, 15.58)], (-1, 0), .28, .26)
    w[1].put(Ribbon(2.90, 2.73, 4, bar=2.20, foot=.05, use="stair"), y1 - 19.40, 7.70); crest(b, Z(U, y0), (0, 1), d=.60); crest(b, Z(U, y1), (0, -1), d=.60); b.quad((xu, y1, 12.16), (xu, y1 - .26, 12.16), (xu, y1 - .26, 12.30), (xu, y1, 12.30), WH)          # the last one: end of the eastern cheek over the window front
    sheet(b, np.stack([np.array(Z([(XE - .2, 15.38), (-11.77, 15.32), (-14.05, 12.34), (-14.15, 12.20), (xu, 12.20)], Y)) for Y in (y0 + .26, y1 - .26)], 1), GR, (0, 0, 1), tint=60)
    b.shadow(*prism_mesh([(-14.2, y0 + .2), (-8, y0 + .2), (-8, y1 - .2), (-14.2, y1 - .2)], -1, 12.3)); b.shadow(*prism_mesh([(-12.6, y0 + .2), (XE - .1, y0 + .2), (XE - .1, y1 - .2), (-12.6, y1 - .2)], 12.3, 14.9))
    # lower block with the cut corner: glass over the terrace and at the ground
    lo = b.walls([(xu, y1), (-14.75, y1), (xl, 23.40), (xl, y0), (xu, y0)], z1=8.10, z0=-1.5, closed=False, mat=WH, name="lower block"); lo[3].gable(*[(x - xl, z) for x, z in V[::-1]]); crest(b, Z(V, y0), (0, 1), .26, .95, 8.06)
    lo[1].put(Ribbon(2.86, 2.93, 4, bar=2.25, foot=.05, use="stair"), lo[1].L / 2, 3.55); lo[1].put(Ribbon(2.86, 1.62, 4, foot=.05, use="stair"), lo[1].L / 2, .27)
    # its deck lies half a metre lower than a margin 1.1 m wide on the street side and round the corner, 1.4 m beside the cheek: lidar 8.08 and 7.58, and the shaded trough is a dark band on both aerials of 2024
    k = [(xu, 19.35), (-15.90, 19.35), (-15.90, 22.92), (xu, 24.42)]; b.poly([(*v, 8.10) for v in [(xl, y0 + .22), (xu, y0 + .22), *k, (xu, y1), (-14.75, y1), (xl, 23.40)]], WH, tint=122); b.poly([(*v, 7.58) for v in [k[1], k[0], k[3], k[2]]], "roof_membrane", tint=150)
    for p, q in zip(k, k[1:]): b.quad((*p, 7.56), (*q, 7.56), (*q, 8.10), (*p, 8.10), WH)
    b.shadow(*prism_mesh([(-16.8, y0 + .2), (-14.2, y0 + .2), (-14.2, y1 - .3), (-14.7, y1 - .3), (-16.8, 23.3)], -1, 8))
    # low block beside the street
    q = b.walls([(xl, yc), (xn, yc), (xn, y0), (xl, y0)], z1=1.95, z0=-1.7, closed=False, mat=WH, name="low block"); q[0].gable(*[(xl - x, z) for x, z in W]); q[2].gable(*[(x - xn, z) for x, z in W[::-1]]); crest(b, Z(W, y0), (0, 1), .24, .60, 1.58); crest(b, Z(W, yc), (0, -1), .24, .60, 1.58)
    q[1].put(Ribbon(2.20, .52, 3, foot=.04, depth=.20, use="hall"), yc - 20.05, .28); b.poly([(xn, y0, 1.60), (xl, y0, 1.60), (xl, yc, 1.60), (xn, yc, 1.60)], GR, tint=30); b.box(xn, xn + .24, y0 + .24, yc - .24, 1.5, 1.95, WH, skip="LFBD", bevel=0); b.shadow(*prism_mesh([(xn + .2, y0 + .2), (xl, y0 + .2), (xl, yc - .2), (xn + .2, yc - .2)], -1.2, 1.9))
    with q[2].on(.36, .52) as p, p.lod(FINE): p.box(-.12, .12, -.02, 0, 0, .59, "louver", skip="B", bevel=0, tint=40)
    # bed in the cut corner under the end of the terrace, between the wall of the yard and the cheek of the low block
    b.walls([(xu, y1), (xl, y1), (xl, yc)], z1=3.72, z0=[-1.5, 2.50], closed=False, mat=WH, thick=.24, inner=WH, name="terrace end", shadow=False); coping(b, [(xu, y1), (xl, y1), (xl, yc)], Profile(0, -.02).to(.03, -.02).to(.03, .04).to(-.28, .04).to(-.28, -.02), WH, z=3.72); b.quad((xl, y1, -1.5), (xl, y1 - .24, -1.5), (xl, y1 - .24, 2.5), (xl, y1, 2.5), WH); b.poly([(-14.75, y1, 2.50), (xl, y1, 2.50), (xl, 23.40, 2.50)][::-1], WH, tint=118); b.poly([(-14.75, y1, 3.42), (xl, y1, 3.42), (xl, 23.40, 3.42)], "walk_concrete")
    b.poly([(-15.0, y1 - .24, -.36), (-16.9, y1 - .24, -.36), (-18.3, yc, -.36), (-16.8, yc, -.36)], "mulch_pine"); b.garden_wall([(-16.93, y1 - .10), (-18.34, yc + .02)], -.24, WH, thick=.18, coping=0, base=-1.6)
    for k, (x, y, r, h) in enumerate(((-17.35, 24.15, .42, .62), (-16.55, 24.95, .36, .52), (-16.75, 24.05, .34, .50))): shrub(b, x, y, -.38, r, h, 40 + k, 240, tone=(84, 24))
    # terrace: its edge follows a curve round the yard and ends at the wall of the stair hall
    q = [(X0, 29.62), (-10.70, 29.22), (-11.40, 28.48), (-12.10, 27.78), (-12.75, 27.20), (-13.30, 26.68), (-13.70, 26.15), (-13.90, y1 + .02)]; tw = b.walls(q, z1=3.72, z0=SOF, closed=False, mat=WH, thick=.22, inner=WH, name="terrace", collide=False)
    coping(b, tw.route()[0][0], Profile(0, -.02).to(.04, -.02).to(.04, .06).to(-.26, .06).to(-.26, -.02), ST2, z=3.72); r = [(-8.0, y1), (-8.0, YC), (X0, YC), *q]
    b.poly([(*v, 3.42) for v in r], "walk_concrete"); b.poly([(*v, SOF) for v in r[::-1]], WH, tint=118); b.shadow(*prism_mesh([(-8.0, y1), (-8.0, YC), (X0, YC), (X0, 29.6), (-11.4, 28.4), (-13.8, y1)], 2.1, 3.7))


def undercroft(b):
    """The open ground floor: from the platform in the south through the court to the yard in the north. Floor of brick, two steps down to the paving in the south, a short ramp beside them.
    South part measured on the solved photograph exterior_02 (1.4 px) and in the lidar (ramp, paving): 3 cm; the way north, its walls and the glazed doors from exterior_01 (2 px, scale from the lidar: 5 cm); piers from at_06."""
    A = lambda q, z: [(*v, z) if len(v) == 2 else tuple(v) for v in q]
    lay = lambda q, z, mat, **kw: (b.poly(A(q, z), mat, **kw), b.collide(A(q, z), [(0, k, k + 1) for k in range(1, len(q) - 1)]))
    low, mid, C, xs, br, yb = PLAZA, (PLAZA + FL) / 2, "walk_concrete", CX1 + .30, dict(mat="paver_brick_maroon", tint=122), 27.20
    lay([(CX0, 25.3), (xs, 25.3), (xs, P1), (CX0, P1)], FL, **br); lay([(xs, 21.9), (9.05, 21.9), (9.05, P1), (xs, P1)], FL, **br); lay([(-12.0, P0, FL - .08), (CX0, P0, FL), (CX0, P1, FL), (-12.0, P1, FL - .08)], 0, **br)
    ye = 26.95
    b.poly(A([(9.05, 24.0), (9.45, 24.0), (9.45, ye), (9.05, ye)], FL), "step_concrete"); b.poly(A([(9.45, 24.0), (9.82, 24.0), (9.82, ye), (9.45, ye)], mid), "step_concrete"); [b.quad((x, 24.0, z0), (x, ye, z0), (x, ye, z1), (x, 24.0, z1), "step_concrete", tint=100) for x, z0, z1 in ((9.45, mid, FL), (9.82, low - .2, mid))]
    b.collide([(9.05, 24.0, FL), (9.3, 24.0, FL), (9.98, 24.0, low), (9.98, 27.0, low), (9.3, 27.0, FL), (9.05, 27.0, FL)], [(0, 1, 4), (0, 4, 5), (1, 2, 3), (1, 3, 4)])
    # platform before the lobby, one tread lower round its two open sides
    b.poly(A([(8.2, 17.7), (12.45, 17.7), (12.45, 21.95), (9.05, 21.95), (9.05, 21.9), (8.2, 21.9)], FL), C); b.poly(A([(10.0, 21.95), (12.45, 21.95), (12.45, 23.96), (10.0, 23.96)], FL), C)
    b.poly(A([(12.45, 17.7), (12.78, 17.7), (12.78, 24.29), (12.45, 23.96)], mid), C); b.poly(A([(10.0, 23.96), (12.45, 23.96), (12.78, 24.29), (10.0, 24.29)], mid), C)
    for (p, q), z0, z1 in ((((12.45, 17.7), (12.45, 23.96)), mid, FL), (((12.45, 23.96), (10.0, 23.96)), mid, FL), (((12.78, 17.7), (12.78, 24.29)), low - .3, mid), (((12.78, 24.29), (10.0, 24.29)), low - .3, mid), (((10.0, 24.29), (10.0, 24.10)), low - .3, mid)): b.quad((*p, z0), (*q, z0), (*q, z1), (*p, z1), C, tint=112)
    b.collide([(8.2, 17.7, FL), (12.3, 17.7, FL), (12.3, 23.8, FL), (8.2, 23.8, FL), (12.92, 17.7, low), (12.92, 24.42, low), (8.2, 24.42, low)], [(0, 1, 2), (0, 2, 3), (1, 4, 5), (1, 5, 2), (3, 2, 5), (3, 5, 6)])
    R = [(8.89, FL + .022), (10.3, FL), (11.2, -1.09), (12.9, -1.15), (13.5, low)]                         # ramp along the old building to the door in the joint
    for (x0, z0), (x1, z1) in zip(R, R[1:]): lay([(x0, YB, z0), (x1, YB, z1), (x1, 17.7, z1), (x0, 17.7, z0)], 0, C); x1 <= 12.9 and z1 < z0 and b.quad((x0, 17.7, z0 - .02), (min(x1, 12.45), 17.7, z1 - .02), (min(x1, 12.45), 17.7, FL), (x0, 17.7, FL), C, tint=112)
    # ceilings with thin joints, round lamps
    down = lambda q, z: b.poly(A(q[::-1], z), WH, tint=118); down([(xs, YW), (X1, YW), (X1, YE), (XB, YE), (XB, P1 + .1), (xs, P1 + .1)], SOS); down([(-8.0, P0), (CX0, P0), (CX0, P1), (-8.0, P1)], SOF); down([(CX1, P0), (xs, P0), (xs, P1), (CX1, P1)], SOF)
    for q in ([(12.50, YW), (12.51, YW), (12.51, YE), (12.50, YE)], [(9.7, 18.65), (12.50, 18.65), (12.50, 18.66), (9.7, 18.66)], [(8.44, 23.86), (12.50, 23.86), (12.50, 23.87), (8.44, 23.87)], [(8.43, 21.9), (8.44, 21.9), (8.44, P1), (8.43, P1)]): b.poly(A(q[::-1], SOS - .006), SV, lod=FINE)
    for x, y, z in ((5.9, 26.6, SOS), (11.27, 20.70, SOS), (11.38, 25.44, SOS), (-4.88, 27.15, SOF), (-9.2, 27.15, SOF)):
        with b.at(x, y, z, lod=FINE) as p: p.revolve(Profile(.085, -.012).to(.105, -.012).to(.105, 0), "aluminium", n=(12, 0, 0), caps=False); p.poly([(np.cos(a) * .085, np.sin(a) * .085, -.006) for a in np.linspace(0, 2 * np.pi, 13)[:-1]][::-1], "lamp_glow"); p.mark("light", 0, 0, -.1, light="wall")
    # west side in one run: glazed lobby, south wall of the court, wall behind the lean-to, north wall, stair hall with its recessed glass doors in the way north
    S, Q = SOF + .02, SOS + .02; U = 3.34; r = b.walls([(9.0, YW), (8.2, YW), (8.2, 21.9), (xs, 21.9), (xs, P0), (CX1, P0), (CX1, CY0), (CX0, CY0), (CX0, P0), (-8.0, P0)], z1=[Q, Q, Q, Q, S, U, U, U, S], z0=-1.75, closed=False, mat=WH, name="lobby", shadow=False)
    r[1].put(Ribbon(4.5, 3.04, 5, bar=2.24, doors=(2, 3)), r[1].L / 2, FL + .01); r[2].put(Ribbon(3.9, 2.43, 4, foot=.10, bar=1.75), r[2].L / 2, FL + .62); r[8].put(Ribbon(4.40, 2.86, 4, bar=2.40, doors=(1, 2), depth=.19), 2.50, FL + .01)
    for x0, x1, y0, y1 in ((-7.88, -3.48, P0 - .20, P0 + .01), (8.09, 8.21, 17.28, 21.76)): b.poly(A([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], FL + .016), C, tint=100)      # sills under the glass doors
    for y0, y1 in ((YW, 17.65), (21.93, 22.43)): b.box(9.25, 9.70, y0, y1, FL - .3, SOS, WH, skip="TD", collide=True, bevel=.008)
    # east side: plain wall from the yard to the brick steps, a pair of doors into the teaching wing
    e = b.walls([(X0, YC), (X0, P1), (xs, P1), (9.0, P1), (9.0, ye), (11.3, ye), (11.3, yb), (9.3, yb)], z1=[S, S, Q, Q, Q, Q, Q], z0=-1.75, closed=False, mat=WH, name="east side", shadow=False); e[2].put(Ribbon(2.3, 2.62, 2, bar=2.20, doors=(0, 1), use="hall"), 6.3 - xs, FL + .01); b.poly(A([(5.15, P1 - .01), (7.45, P1 - .01), (7.45, P1 + .11), (5.15, P1 + .11)], FL + .016), C, tint=100)
    # planter with a stone kerb between the brick and the platform
    q = [(6.6, 21.92), (10.0, 21.92), (10.0, 24.15), (6.6, 24.15)]; b.extrude(q, PLAZA - .2, -.53, WH, top=False, collide=True); b.sweep(q, Profile(-.30, 0).to(.065, 0).to(.065, .15).to(-.30, .15).to(-.30, 0), LS, z=-.53, closed=True, tint=150); b.poly(A([(6.85, 22.2), (9.75, 22.2), (9.75, 23.9), (6.85, 23.9)], -.47), "mulch_pine")


def court(b):
    """The court: window bands over stone ledges in the north and south, a blank wall of tooled concrete in the west with a glass lean-to at its foot, two planted terraces that step back in the east.
    Photographs exterior_01 (looking north) and courtyard_01 (from the top floor, solved with 1.3 px), heights and terraces from the lidar: 5-10 cm."""
    U, T, S = 3.34, 7.46, SOF
    for q in ([(CX0, P0), (CX0, P1)], [(CX0, P1), (CX1, P1)], [(CX1, P1), (CX1, P0)]): b.walls(q, z1=U, z0=S, closed=False, mat=WH, name="court beam", shadow=False)
    b.quad((CX1 + .30, P0, S), (CX1 + .30, P1, S), (CX1 + .30, P1, SOS + .02), (CX1 + .30, P0, SOS + .02), WH)
    yw, y2, y3 = CY0 + .10, D2 + .10, CY1; Y = [23.92, 24.85, 26.19, 27.53, 28.87, 30.20]; E = [CX0 + .10, -2.27, -.92, .43, 1.78, 3.13, CX1 - .06]
    def glass(f, p, v, h, bar): c = (p[0] + p[-1]) / 2; f.put(Ribbon(p[-1] - p[0], h, len(p) - 1, bar=bar, foot=.05, use="hall", at=[t - c for t in p]), c, v)
    for z0, z1, ye, yy, v, h, bar in ((U, T, y2, Y + [31.36], 3.54, 2.94, 2.45), (T, 11.62, y3, Y + [31.5, 32.6, 33.72], 7.68, 2.75, 2.22)):
        w = b.walls([(CX0, yw), (CX0, ye), (CX1, ye), (CX1, yw)], z1=z1, z0=z0, closed=False, mat=WH, name="court", shadow=False, collide=False); p = [t - yw for t in yy]; L = ye - yw
        glass(w[0], p, v, h, bar); glass(w[2], [L - t for t in p[::-1]], v, h, bar); glass(w[1], [t - CX0 for t in E], v + (.10 if z0 < 5 else 0), h, bar)
    b.quad((CX1, yw, U - .03), (CX0, yw, U - .03), (CX0, yw, 10.45), (CX1, yw, 10.45), "concrete_scored"); b.quad((CX0, yw, U - .03), (CX1, yw, U - .03), (CX1, CY0 - .02, U - .03), (CX0, CY0 - .02, U - .03), "concrete_scored", lod=FINE); b.box(CX0, CX1, yw - .02, yw + .48, 10.43, 11.62, WH, skip="LRTF")
    coping(b, [(CX0, yw + .48), (CX0, y3), (CX1, y3), (CX1, yw + .48)], Profile(0, -.07).to(.04, -.07).to(.04, 0).to(-.30, .012).to(-.30, -.43), ST2, z=11.66, closed=True)
    # stone ledges with the terraces behind them: a strip for flower pots, a low wall, the terrace itself
    led = Profile(0, 0).to(.10, 0).to(.10, .17).to(0, .18)
    for z, y, ye, pots in ((U, P1, y2, 0), (T + .02, y2, y3, 1)):
        coping(b, [(CX0, yw), (CX0, y), (CX1, y), (CX1, yw)], led, ST2, z=z); [b.sweep(q, led, ST2, z=z, tol=(0, .02, .2), min_out=(0, 0, 9), lod=MID) for q in ([(CX0, y), (CX0, ye)], [(CX1, ye), (CX1, y)])]
        zt = z + .18; b.poly([(CX0, y, zt), (CX1, y, zt), (CX1, y + 1.0, zt), (CX0, y + 1.0, zt)], ST2); b.box(CX0, 2.35, y + .92, y + 1.22, zt - .1, zt + .70, WH, skip="LD"); b.box(CX0, 2.38, y + .89, y + 1.25, zt + .70, zt + .78, ST2, skip="L", lod=MID); b.poly([(CX0, y + 1.0, zt - .1), (CX1, y + 1.0, zt - .1), (CX1, ye, zt - .1), (CX0, ye, zt - .1)], "walk_concrete")
    # cylinder lamp over the way north, two containers, two slatted benches along the east wall (photograph exterior_01)
    with b.at(CX0 + .20, 27.16, 2.27, lod=MID) as p: p.revolve(Profile(.11, .02).to(.125, 0).to(.125, .60), "aluminium", n=(16, 8, 0), caps=True); p.box(-.20, 0, -.03, .03, .28, .34, "aluminium", skip="LR", lod=FINE); p.mark("light", 0, 0, -.1, light="wall")
    for x0, x1, y0, y1, z in ((CX0 + .04, -2.42, P0 + .06, 26.53, -.25), (CX0 - .30, -2.59, 27.74, P1 - .02, -.23)):
        b.box(x0 + .05, x1 - .05, y0 + .05, y1 - .05, FL - .05, FL + .06, "stucco_brown", skip="TD", bevel=0, lod=MID); b.garden_wall([(x0 + .04, y0 + .04), (x1 - .04, y0 + .04), (x1 - .04, y1 - .04), (x0 + .04, y1 - .04)], z, "concrete_white", thick=.08, base=FL + .05, coping=0, closed=True); b.poly([(x0 + .04, y0 + .04, z - .09), (x1 - .04, y0 + .04, z - .09), (x1 - .04, y1 - .04, z - .09), (x0 + .04, y1 - .04, z - .09)], "mulch_pine")
    shrub(b, -2.78, 26.05, -.36, .66, 1.18, 11, 900, tone=(125, 32)); shrub(b, -2.98, 28.24, -.34, .58, 2.25, 12, 760, tone=(80, 26))
    for x0, y0 in ((-1.70, 28.12), (.40, 28.12)):
        for k in range(8): b.box(x0, x0 + 1.55, y0 + .078 * k, y0 + .078 * k + .062, -.475, -.435, "wood_weathered", tint=90 + (k * 37) % 50, lod=FINE, bevel=.004)
        b.quad((x0, y0, -.44), (x0 + 1.55, y0, -.44), (x0 + 1.55, y0 + .61, -.44), (x0, y0 + .61, -.44), "wood_weathered", lod=(1,)); [b.box(x0 + a, x0 + a + .10, y0 + .05, y0 + .56, FL - .02, -.475, "paint_charcoal", skip="TD", lod=MID, bevel=0) for a in (.22, 1.23)]; b.box(x0 + .2, x0 + 1.35, y0 + .27, y0 + .33, -.56, -.475, "paint_charcoal", skip="T", lod=FINE, bevel=0); b.collide_box(x0, x0 + 1.55, y0, y0 + .61, FL, -.43)


def leanto(b):
    """Glass lean-to of the common room at the foot of the west wall: low kerb, upright lights 1.35 m wide, sloping roof of milky panels (exterior_01)."""
    L, d, z0, zf = CX1 - CX0, 25.34 - CY0, -.64, 1.10; zb = 2.12; X = np.array([.03, 1.10, 2.50, 3.85, 5.26, L - .03])
    with b.at(CX1, 25.34, 0, rot=180) as p:
        p.box(0, L, -.28, .06, FL - .2, z0, "walk_concrete", skip="LRDB", tint=96); p.box(0, L, -.05, .07, z0, z0 + .07, BZ, skip="LRDB", lod=MID, bevel=0); p.box(0, L, -.06, .07, zf - .01, zf + .14, BZ, skip="LRB", bevel=0); p.box(0, L, -.13, .02, zf + .14, zf + .175, "metal_taupe", skip="LR", lod=MID, bevel=0)
        for x in X: p.box(x - .035, x + .035, -.05, .07, z0, zf, BZ, skip="BTD", lod=MID, bevel=0); p.bar([(x, -.04, zf + .18), (x, d - .01, zb + .01)], .055, .06, BZ, lod=MID)
        p.quad((0, -.12, zf + .165), (L, -.12, zf + .165), (L, d, zb), (0, d, zb), "concrete_smooth", tint=140); p.box(0, L, d - .07, d + .02, zb - .03, zb + .09, BZ, skip="LRBD", lod=MID, bevel=0)
        p.quad((.03, .02, z0), (L - .03, .02, z0), (L - .03, .02, zf), (.03, .02, zf), GL, lod=(1, 2)); p.collide([(0, -.28, FL), (L, -.28, FL), (L, -.28, z0), (0, -.28, z0), (0, 0, z0), (L, 0, z0), (L, 0, 2.2), (0, 0, 2.2)], [(0, 1, 2), (0, 2, 3), (3, 2, 5), (3, 5, 4), (4, 5, 6), (4, 6, 7)])
    with b.at(CX1, 25.34, 0, rot=180, use="lobby", floor=FL) as p: [p.panes((X[k] + .035, X[k + 1] - .035), (z0 + .07, zf - .01), .02, GL, lod=FINE) for k in range(5)]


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
    b.grid(G, "leaf_green", tint=60, seed=26, flip=True, lod=FINE); far = np.unique(np.linspace(0, len(s) - 1, max(3, int(L[-1] / 1.2) + 1)).round().astype(int)); b.grid(G[far][:, [0, 2, 4, 5, 6]], "leaf_green", tint=60, seed=26, flip=True, lod=(2,)); K = int(L[-1] * (c - a).mean() * dens); u, v = g.uniform(0, len(s) - 1.001, K), g.uniform(0, 4.6, K); i, j = u.astype(int), v.astype(int); x, y = (u - i)[:, None], (v - j)[:, None]; e1, e2 = G[i + 1, j] - G[i, j], G[i, j + 1] - G[i, j]
    S = G[i, j] + e1 * x + e2 * y; N = np.cross(e2, e1); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9; leaves(b, S, N, (.09, .16), seed)


def shrub(b, x, y, z, r, h, seed, n=1100, tone=(84, 26)):
    """Clipped evergreen in a container: a dark core, uneven like a real crown, and single leaves."""
    with b.at(x, y, z) as p:
        g = np.random.default_rng(seed); a = np.linspace(0, 2 * np.pi, 15); q = np.array([-1, -.80, -.40, .05, .45, .80, 1]); lump = lambda a, q: 1 + .07 * np.sin(3 * a + seed) * np.cos(2 * q) + .05 * np.sin(5 * a + 2 * q + 1); c = h * .60; rz = h * .42
        R = lambda a, q: np.stack([np.cos(a) * r * np.sqrt(np.maximum(1 - q * q, 0)) * lump(a, q), np.sin(a) * r * np.sqrt(np.maximum(1 - q * q, 0)) * lump(a, q), c + rz * q * (1 + .04 * np.sin(4 * a))], -1)
        for l, a, q in ((FINE, a, q), ((2,), np.linspace(0, 2 * np.pi, 13 if r > 1 else 9), np.array([-1, -.72, 0, .62, 1]))):
            A, Q = np.meshgrid(a, q, indexing="ij"); G = R(A, Q) * ((.90, .90, 1) if l == FINE else (.98, .98, 1)); G[:, 0] = (0, 0, c - rz); G[:, -1] = (0, 0, c + rz * .95)
            if l == FINE or r > 1: p.grid(G, "leaf_green", tint=60, seed=24, lod=l); continue
            with b.middle_only(): p.grid(G, "leaf_green", tint=60, seed=24, lod=(1,))          # knee-high ones: too small for the far stage
        a, q = g.uniform(0, 2 * np.pi, n), g.uniform(-.92, 1, n); N = np.c_[np.cos(a) * np.sqrt(1 - q * q), np.sin(a) * np.sqrt(1 - q * q), q]; leaves(p, R(a, q) * (.95, .95, .98), N, (.12, .20), seed, tone=tone)


PIT = [(-12.0, 25.35), (-8.3, 25.35), (-8.3, 18.4), (7.6, 18.4), (7.6, 14.0), (16.9, 14.0), (16.9, 18.17), (21.35, 18.17), (21.35, 21.46), (19.14, 21.46), (17.34, 23.93), (17.43, 24.44), (16.1, 26.52), (15.43, 27.9), (14.85, 29.2),
       (13.75, 29.6), (13.75, 38.52), (-8.3, 38.52), (-8.3, 28.76), (-12.0, 28.76)]
BANK = [(16.93, 24.12), (15.6, 26.2), (14.9, 27.6), (14.3, 28.8)]        # foot of the ivy


def seams(b):
    """The cut in the ground (PIT) is up to .4 m wider than the floors: strips of paving and of mulch from its edge to the building, else one looks through the world there. Heights outside: ground build 6."""
    C = "walk_concrete"
    def strip(L, mat, solid=True, **kw):                                                            # L: pairs of points, outer edge and inner edge
        for (a, p), (c, q) in zip(L, L[1:]):
            n = np.cross(np.subtract(c, a), np.subtract(p, a)); v = (a, c, q, p) if n[2] > 0 else (a, p, q, c); b.quad(*v, mat, **kw); solid and b.collide_quad(*v)
            d, o = np.subtract(c, a), np.subtract(a, p); v = (a, c) if d[1] * o[0] - d[0] * o[1] > 0 else (c, a); b.quad((*v[0][:2], v[0][2] - .25), (*v[1][:2], v[1][2] - .25), v[1], v[0], mat, **kw)      # outer edge, down into the ground
    strip([((x, 25.27, z), (x, 25.67, FL - .08 * (CX0 - x) / (CX0 + 12.0) + .008)) for x, z in ((-12.14, -.880), (-11.2, -.862), (-10.0, -.850), (-8.8, -.832), (-7.99, -.830))], C)      # before the passage
    strip([((-12.16, y, z), (-11.93, y, -.942)) for y, z in ((25.60, -.880), (26.0, -.945), (27.2, -.955), (28.2, -.945), (28.80, -.918))], C)                                     # its western end
    strip([((-8.42, y, z + .010), (-7.99, y, z + .010)) for y, z in ((18.2, -.87), (20.0, -.89), (22.0, -.87), (25.40, -.84))], C)                                                    # foot of the wall south of it
    b.quad((8.05, 17.20, FL - .003), (8.93, 17.20, FL - .003), (8.93, 17.72, FL - .003), (8.05, 17.72, FL - .003), C); b.quad((-10.2, 28.78, -1.4), (-12.0, 28.78, -1.4), (-12.0, 28.78, -.95), (-10.2, 28.78, FL - .064), C); b.quad((17.0, 15.2, -1.6), (17.0, 17.0, -1.6), (17.0, 17.0, -1.08), (17.0, 15.2, -1.08), "road_concrete")      # corner of the lobby, north edge of the brick, end of the hollow
    E = [(17.52, 24.0, .95), (17.53, 24.47, .95), (16.19, 26.56, .95), (15.52, 27.93, .93), (14.91, 29.27, .94), (13.86, 29.68, .97), (13.86, 33.0, .96), (13.86, 34.2, .95), (13.86, 35.0, 1.05), (13.86, 36.0, 1.34), (13.86, 37.0, 1.57), (13.86, 38.0, 1.76), (13.86, 38.5, 1.90)]
    I = [(17.05, 23.95), (17.05, 24.32), (15.72, 26.33), (15.03, 27.72), (14.45, 28.92), (13.20, 29.20), *[(13.12, y) for y in (33.0, 34.2, 35.0, 36.0, 37.0, 38.0, 38.5)]]
    strip([((x, y, z + .012), (u, v, z - .04)) for (x, y, z), (u, v) in zip(E, I)], "mulch_pine", False, lod=FINE)                                                                    # behind the ivy


def plaza(b):
    """Sunken paving before the passage: old concrete slabs with dark joints, a hollow with the drain by the old wall. The ground is cut open here (PIT); .cache/work/centre/rich_terrain.py gives it the right height outside."""
    b.pit(PIT, PLAZA - .16, open=True); C, y0, y1 = "road_concrete", 24.29, 28.62; z = PLAZA
    b.poly([(*q, z) for q in [(12.78, 17.7), (13.5, 17.7), (13.5, 18.1), (17.02, 18.1), (17.02, 24.1), *BANK[1:3], (14.35, y1), (XB, y1), (XB, 27.20), (11.3, 27.20), (11.3, 26.95), (9.82, 26.95), (9.82, 24.1), (10.0, 24.1), (10.0, y0), (12.78, y0)]], C)
    b.collide([(*q, z) for q in ((9.9, 24.0), (17.2, 24.0), (17.2, 27.0), (9.9, 27.0), (12.6, 17.7), (17.2, 17.7), (XB, 27.0), (14.9, 27.0), (14.9, 28.65), (XB, 28.65))], [(0, 1, 2), (0, 2, 3), (4, 5, 1), (4, 1, 0), (6, 7, 8), (6, 8, 9)])
    X, Z = [13.5, 14.4, 15.3, 16.2, 17.0], [z, z - .08, z - .13, z - .08, z + .13]                    # hollow along the old building
    for k in range(4):
        A, B, D, E, F, G = [(X[k + i], y, h) for y, h in ((YB, None), (17.0, None), (18.12, z)) for i, h in ((0, h if h is not None else Z[k]), (1, h if h is not None else Z[k + 1]))]; b.quad(A, B, E, D, C); b.poly([D, E, G], C); b.poly([D, G, F], C); b.collide([A, B, D, E, F, G], [(0, 1, 3), (0, 3, 2), (2, 3, 5), (2, 5, 4)])
    a = np.array(BANK); ye = lambda x: np.interp(x, a[::-1, 0], a[::-1, 1]) if x > a[-1, 0] else y1
    J = [((x, y0 if x < 12.78 else 17.7 if x < 13.5 else 18.12), (x, 26.95 if x < 11.3 else min(ye(x), y1))) for x in (10.73, 11.75, 12.9, 14.29, 15.62)] + [((9.82, 25.66), (15.9, 25.66)), ((12.2, 27.05), (15.1, 27.05)), ((12.78, 22.9), (17.0, 22.9)), ((12.78, 21.4), (17.0, 21.4)), ((12.78, 19.8), (17.0, 19.8))]
    for p, q in J: p, q = np.array(p), np.array(q); d = (q - p) / np.hypot(*(q - p)); n = np.array([-d[1], d[0]]) * .007; b.poly([(*(p - n), z + .006), (*(q - n), z + .006), (*(q + n), z + .006), (*(p + n), z + .006)], SV, lod=FINE)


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
    b.garden_wall([(12.61, 17.26), (13.66, 17.26), (13.66, 18.44), (12.61, 18.44)], -.27, WH, thick=.12, closed=True, coping=0, base=-1.6); b.poly([(12.6, 17.25, -.33), (13.67, 17.25, -.33), (13.67, 18.45, -.33), (12.6, 18.45, -.33)], M); shrub(b, 13.13, 17.85, -.33, 1.28, 2.15, 5)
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
    ivy(b, [(19.1, 21.72), (18.79, 22.12), (17.42, 24.0), (16.93, 24.2)], [.98, .82, -.30, -.95], [1.2, 1.16, 1.10, 1.04], .5, 9, 190)      # and on behind the cheek wall, where the cut edge of the ground would show
    b.collide([(x + .12, y + .08, z) for x, y in [*F, (13.3, 29.05), (13.22, 38.3)] for z in (-1.4, 1.0)], [t for k in range(5) for t in ((2 * k, 2 * k + 2, 2 * k + 3), (2 * k, 2 * k + 3, 2 * k + 1))])
    g = np.random.default_rng(8)
    for (p, q) in zip(F, F[1:]):
        p, q = np.array(p), np.array(q); d = (q - p) / np.hypot(*(q - p)); L = np.hypot(*(q - p)); n = np.array([d[1], -d[0]])
        for h in range(2):
            with b.at(tint=int(g.integers(40, 110))) as o: o.bar([(*(p + d * (.05 + .1 * h) - n * (.10 - .05 * h)), PLAZA + .10 + .19 * h), (*(p + d * (L - .04) - n * (.09 - .05 * h)), PLAZA + .09 + .19 * h + g.normal() * .02)], .19, .185, "wood_weathered", lod=MID if h else ALL)
    lay = lambda q, mat: (b.poly(q, mat), b.collide(q, [(0, 1, 2), (0, 2, 3)])); lay([(XB, 28.95, -.80), (13.5, 28.95, -.80), (13.5, 38.4, -.62), (XB, 38.4, -.62)], "walk_concrete"); m = (PLAZA - .80) / 2
    b.poly([(XB, 28.62, m), (14.36, 28.62, m), (14.3, 28.8, m), (13.7, 28.95, m), (XB, 28.95, m)], C); b.poly([(13.3, 28.95, -.80), (13.7, 28.95, -.80), (13.3, 29.05, -.80)], "walk_concrete"); [b.quad((XB, y, z0), (xe, y, z0), (xe, y, z1), (XB, y, z1), C, tint=108) for y, z0, z1, xe in ((28.62, PLAZA - .2, m, 14.38), (28.95, m, -.80, 13.75))]; [b.quad((q[0] + .05, q[1] + .03, -1.45), (p[0] + .05, p[1] + .03, -1.45), (p[0] + .05, p[1] + .03, z), (q[0] + .05, q[1] + .03, z), "mulch_pine", tint=70) for p, q, z in zip([(16.93, 24.12), *F[1:], (13.3, 29.05)], [*F[1:], (13.3, 29.05), (13.22, 38.4)], (-.93, -.93, -.95, -.78, -.6))]; b.collide([(XB, 28.45, PLAZA), (13.9, 28.45, PLAZA), (13.9, 29.1, -.80), (XB, 29.1, -.80)], [(0, 1, 2), (0, 2, 3)])
    b.quad((XB, 38.50, 2.10), (13.3, 38.50, 2.10), (13.3, 38.50, 2.21), (XB, 38.50, 2.51), "mulch_pine", tint=70)          # beside the house the soil stands 0.25 m above the end wall: its cut edge
    b.garden_wall([(XB, 38.52), (14.3, 38.52)], [2.22, 2.30], WH, thick=.24, coping=0, base=-1.6); b.garden_wall([(14.2, 38.4), (14.2, 36.6)], [2.2, 1.75], WH, thick=.2, coping=0, base=-.2)


LEAD = None


def middle_stage(b, w):
    """What the thrifty middle stage would lose although one sees it from 30 to 100 m: base, stone bands, corner blocks, down pipes, the door with its frame and steps. To be called last."""
    M = (1,); flat = dict(lod=M, tol=(0, 0, 0), min_out=(0, 0, 0))
    with b.middle_only():
        keep = w._bands, w.lines; w._bands, w.lines = [], []
        w.band(-.67, Profile(.03, -1.7).to(.03, -.01).to(0, 0), BS, tint=60, **flat); [w.band(z, Profile(0, 0).to(.05, 0).to(.05, h).to(0, h), LS, **flat) for z, h in ((2.70, .34), (7.26, .36))]
        w._draw_bands(); w._bands, w.lines = keep
        for c, first, *back in QUOINS:
            f, g = w[c - 1], w[c]; back = back[0] if back else (None, None)
            for k, z in enumerate(TOPS):
                a, d = (.81, .48) if (k % 2 == 0) == first else (.48, .81); t = 128 + (k * 37 + c * 11) % 15 - 7
                with f.on(f.L, z) as p: p.quad(*rect((-(back[0] or a), .05, -.365, 0), -.05), LS, lod=M, tint=t)
                with g.on(0, z) as p: p.quad(*rect((-.05, back[1] or d, -.365, 0), -.05), LS, lod=M, tint=t)
        for x, y, rot in PIPES: b.put(LEAD, x, y, 0, rot=rot, lod=M)
        with b.at(0, PY, 0) as p:
            q = lambda x0, x1, z0, z1, y, m, t=128: p.quad(*rect((x0, x1, z0, z1), -y), m, lod=M, tint=t)
            q(-1.74, 1.74, -.92, 2.64, .042, LS, 60); q(-.865, .865, -.87, 2.22, .064, "paint_cream", 10); q(-.755, .755, -.85, 2.13, .084, BZ); q(-.70, .70, 1.42, 2.08, .104, GL)    # 2 cm apart: this stage is stored on a grid of 1/64 m
           
            for x0, x1, z0, z1 in ((-.70, -.505, -.71, 1.34), (.505, .70, -.71, 1.34), (-.335, .335, -.575, .15), (-.335, .335, .31, 1.22)): q(x0, x1, z0, z1, .104, GL)
            for s in (-1, 1):
                q(*sorted((s * .865, s * 1.235)), -.90, 2.24, .06, LS)
                for k, z in enumerate(TOPS[1:]): q(*sorted((s * .865, s * 2.115) if k % 2 == 0 else (s * 1.20, s * 1.75)), z - .365, z, .08, LS, 128 + (k * 41) % 15 - 7)
            q(-1.25, 1.25, 2.22, 2.68, .10, LS)
            for k in range(5): r = 1.45 + k * .323; p.box(-r, r, -.06 - r, 0, -.89 - .188 * (k + 1) - (.45 if k == 4 else 0), -.89 - .188 * k, ST, skip="BD", lod=M, bevel=0)
        for x in (-1.30, 1.30):
            for y, z in ((-1.80, -.89), (-3.36, -1.83)): b.box(x - .02, x + .02, y - .02, y + .02, z, z + .9, "paint_black", skip="D", lod=M, bevel=0)
            b.bar([(x, -1.62, .03), (x, -1.80, .03), (x, -3.36, -.91), (x, -3.52, -.91)], .042, .042, "paint_black", lod=M)


def build():
    global LEAD
    b = Building("rich", "Rich Memorial Building", osm=["relation/1629348"], origin=(90.751, -133.327), angle=-77.8, floors=(FL, 3.20, 7.75)); LEAD = leader(); b.thrift = True
    w = main_block(b); main_roof(b); portal(b); extension(b); north_east(b); drum(b); undercroft(b); court(b); leanto(b); plaza(b); seams(b); outside(b); middle_stage(b, w)
    b.foot_ok(4, "the windows of the row stand at one height; under the last two the bed rises to half a metre below the sills, lidar", x=-4.2, y=43.9, r=2.5)
    b.foot_ok(4, "glass lean-to stands on a kerb 0.23 m high, photograph exterior_01", x=0, y=25.3, r=5); b.foot_ok(8, "painted base lies nearly flush with the wall, photographs exterior_03, at_04"); b.foot_ok(4, "window over a raised bed, lidar 0.6 m above the yard", x=-15.6, y=24.6, r=3)
    b.note("Rich Memorial Building: on the east side one photograph taken from the business school confirms the top row of windows (one of them, with the plain wall round it); the row below it, the windows on the south side behind the passage and on its ground floor are a guess on the grid of the south front (2.79 m); so are the service door there, the pair of doors in the passage and the division of the lobby glazing.")
    b.note("Rich Memorial Building: north side of the extension from the lidar, two aerials of June 2024 and a night photograph: walls, roofs, the two open slots of the block at the north-east corner and the window of the low block are right to 0.2 m; only the west wall of that corner block stands 0.4 m farther west in reality. Inferred are the glazing in the slots and under the end of the terrace, the width of the glazing over the joint beside the stair hall and the plain south end of the hall above the roof; rear wall of the old block and the narrow lane behind it are inferred from the front.")
    return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
