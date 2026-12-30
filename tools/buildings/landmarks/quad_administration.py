"""Administration Building (1955), which closes the south-west end of the Quad. Emory no. 1000, OSM way/41109061.

Frame: x runs to the right (north-west) along the Quad front, y into the building (south-west, toward Dowman Drive), z = world height. Ground and roof from the 2018 lidar; both
long fronts from six photographs of 1956 to 2022 solved together (poses/administration*.json): 2 to 4 cm. The Dowman front is the mirror image of the Quad front."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import numpy as np
from shapely.geometry import LineString, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import polygonize, unary_union
from kit import *
from kit.mesh import earcut2, unit
from quad_bowden import walk
from quad_carlos_hall import face, lip

TI, TT, CV, TW = "roof_tile", 215, "metal_khaki", .210                                     # barrel tiles and their shade (weathered salmon from above in 2024 and 2025), their spacing (the same on four photographs); dark sheet of the hollow cornice
MA, MV, MW, GR, ST, PW, PG, BZ, BK, CO = "marble_ashlar_calm", "marble_veined", "marble_white", "marble_grey", "stucco_grey", "paint_white", "paint_grey", "bronze_dark", "paint_black", "step_concrete"
X0, X1, Y0, Y1, AX, PH, YQ, YD = .285, 55.285, .17, 15.10, 27.785, 6.647, -1.69, 16.31     # wall faces, axis, half width of the pavilions and their planes on both sides
EAVE, OV, SOF, HOLLOW = 13.155, 1.145, 13.022, .495                                        # covering at the eave line, overhang, underside of the eaves, reach of the hollow cornice
DB, ZB, ZF, ZT, TOP, SLOPE = .445, 13.398, 13.457, 13.74, 13.70, .4812                     # second gutter: distance from the wall, tiles there, foot and top of its board; tile field above: height over the wall face, rise per metre
FL, WF, RI, TR = .655, -1.75, .1775, .28                                                   # floor behind the arches, floor of the stair wells; risers and treads of both flights
PD, PW2, PT = 2.30, 4.55, 5.10                                                             # porches behind the arches: depth, half width, ceiling
COLS = [7.95 + 2.8445 * k for k in range(7)]; ENDS = [7.635 + 2.823 * k for k in range(-2, 3)]  # window columns, from the axis
R0, R1, SPR, ARCS = .962, 1.101, 3.755, (-3.261, 0, 3.261)                                 # entrance arches: opening, outer edge of the archivolt, springing line, axes
ZJ = [.684 + .4338 * k for k in range(12)]; LOW = [-2.3, ZJ[0] - 3 * .4338, ZJ[0] - 2 * .4338, ZJ[0] - .4338, ZJ[0]]   # bed joints of the rusticated storey, and those below the floor

# ---- mouldings, (out, up)
BASE = Profile().by(.07).by(0, .30).by(-.022).by(0, .022).by(.028).torus(.10, .022).by(-.02).to(0, .44)
STRING = Profile().by(.025).by(0, .025).cyma(.05, .05, True).by(.018).by(0, .045).by(.02).by(0, .02).to(0, .16)
LEDGE = Profile().by(.045).by(0, .045).by(-.020).by(0, .040).by(.024).by(0, .055).to(0, .16)
BEAD = Profile().by(.018).torus(.10, .026).by(-.012).by(0, .025).to(0, .125)                 # below the hollow cornice
HOLL = [(.03, .115), (.045, .205), (.10, .32), (.20, .43), (.335, .515), (HOLLOW, .565), (HOLLOW, .60)]   # (out, up) of the hollow itself
CORN = Profile().by(.03).by(0, .03).ovolo(.04, .04, 3).by(.055).by(0, .055).by(.012).cyma(.03, .045, n=3).by(0, .02).to(0, .215)
ARCHIV = Profile(R1 - R0, 0).to(R1 - R0, .030).to(.119, .030).to(.113, .017).to(.058, .004).to(.034, .002).to(.030, .012).to(0, .012).to(0, -.012)
BAL = Profile(.072, 0).to(.072, .06).to(.040, .075).to(.062, .13).to(.088, .24).to(.074, .34).to(.042, .46).to(.038, .52).to(.066, .555).to(.066, .64)


# ================================================================ stones with a cut of their own
def inset(ring, d):
    """Outline moved inward by d[i] along its edge i (from point i to the next one)."""
    q = np.asarray(ring, float); e = np.roll(q, -1, 0) - q; e /= np.linalg.norm(e, axis=1)[:, None]; p = q + np.c_[-e[:, 1], e[:, 0]] * np.asarray(d, float)[:, None]; a, pa = np.roll(e, 1, 0), np.roll(p, 1, 0)
    c = a[:, 0] * e[:, 1] - a[:, 1] * e[:, 0]; w = p - pa; t = (w[:, 0] * e[:, 1] - w[:, 1] * e[:, 0]) / np.where(abs(c) < 1e-6, 1, c); return np.where(abs(c)[:, None] < 1e-6, p, pa + a * t[:, None])


def cut(rng, own=1.0):
    """Middle of a cell of the shader's grid (marble_veined): every cell shows another cut of the stone."""
    i, j = rng.integers(3, 40, 2); return np.array([(i + .5 * (j % 2) + .5) * 1.75, (j + .5) * .9733])


def slabs(p, cells, rng, out=.025, tint=None):
    """Rusticated stones: a face that stands `out` proud with a bevel all round. Edges marked as corners of the building run on to the outer corner."""
    for ring, corner in cells:
        r, q = inset(ring, np.where(corner, 0, .007)), inset(ring, np.where(corner, -out, .017)); c = ring.mean(0); s = np.ptp(ring, axis=0); o = cut(rng) - c + rng.uniform(-1, 1, 2) * np.maximum([(1.75 - s[0]) * .42, (.9733 - s[1]) * .42], 0)
        A, B = (np.c_[v[:, 0], np.full(len(v), y), v[:, 1]] for v, y in ((r, 0), (q, -out))); k = np.where(~corner)[0]; j = (k + 1) % len(r); Q = np.stack([A[k], A[j], B[j], B[k]], 1); n = np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1]); V = Q.reshape(-1, 3)
        t = int(np.clip(rng.normal(128 if tint is None else tint, 5), 100, 150)); p.emit(B, earcut2([q]), np.broadcast_to([0, -1.0, 0], B.shape), q + o, MV, t, lod=FINE, uv_done=True)
        p.emit(V, (np.array([[0, 1, 2], [0, 2, 3]])[None] + np.arange(len(k))[:, None, None] * 4).reshape(-1, 3), np.repeat(n, 4, 0), V[:, [0, 2]] + o, MV, 92, lod=FINE, uv_done=True)


def stone(p, rng, x0, x1, y0, y1, z0, z1, mat=MV, **kw):
    """One block with a cut of its own."""
    o = cut(rng) - [.5 * (x1 - x0), .25] - p._uv
    with p.at(x0, y0, z0, uv=o) as q: q.box(0, x1 - x0, 0, y1 - y0, 0, z1 - z0, mat, **kw)


def courses():
    """Stones of the ground storey of one pavilion: x from its axis, heights absolute. Radial joints meet the bed joints in a kink beside every arch."""
    arch = lambda c, r: Polygon(np.r_[[(c - r, 0), (c + r, 0)], np.c_[c + np.cos(np.linspace(0, np.pi, 25)) * r, SPR + np.sin(np.linspace(0, np.pi, 25)) * r]]); key = lambda c: Polygon([(c - .136, 4.637), (c + .136, 4.637), (c + .226, 5.528), (c - .226, 5.528)])
    L = [((-9, z), (9, z)) for k, z in enumerate(ZJ) if k not in (9, 10)]; polar = lambda c, s, a, r: (c + s * np.cos(np.radians(a)) * r, SPR + np.sin(np.radians(a)) * r)
    for k, q, a in ((9, .909, 42.5), (10, .651, 62.8)):
        e = [-9] + [c + s * q for c in ARCS for s in (-1, 1)] + [9]; L += [((u, ZJ[k]), (v, ZJ[k])) for u, v in zip(e[0::2], e[1::2])] + [((c + s * q, ZJ[k]), polar(c, s, a, .99)) for c in ARCS for s in (-1, 1)]
    L += [((c + s * .651, ZJ[10]), (c + s * .651, 6)) for c in ARCS for s in (-1, 1)]
    for k in range(11):
        pier = [.683, 1.822] if k % 2 == 0 else [1.248, 2.357] if k == 9 else [1.248]; mid = [-1.6305, 1.6305] if k % 2 == 0 else [-2.189, -1.174, 1.174, 2.189] if k == 9 else []; L += [((v, ZJ[k]), (v, ZJ[k + 1])) for v in [s * (6.747 - q) for q in pier for s in (-1, 1)] + mid]
    region = box(-PH, ZJ[0], PH, ZJ[11]).difference(unary_union([arch(c, R1) for c in ARCS] + [key(c) for c in ARCS])); out = []
    for q in polygonize(unary_union([region.boundary] + [LineString(v) for v in L])):
        if q.area > .002 and region.contains(q.representative_point()): r = np.array(orient(q.simplify(1e-6)).exterior.coords)[:-1]; m = np.abs(r[:, 0]) > PH - 1e-6; out.append((r, m & np.roll(m, -1)))
    foot = [(-2.16, FL - .04, -1.101, ZJ[0]), (1.101, FL - .04, 2.16, ZJ[0])]
    for (z, t), d in zip(zip(LOW, LOW[1:]), (.683, 1.248, .683, 1.248)): foot += [(-PH, z, d - PH, t), (d - PH, z, -4.4, t), (4.4, z, PH - d, t), (PH - d, z, PH, t)]
    return region, out + [(np.array([(a, z), (c, z), (c, t), (a, t)]), np.array([False, c > PH - .01, False, a < .01 - PH])) for a, z, c, t in foot]


def cheek(L, near):
    """The same courses on the narrow side of a pavilion; the corner of the building lies at u = 0 (near) or u = L."""
    out = []; Z = LOW[:-1] + ZJ
    for k, (a, c) in enumerate(zip(Z, Z[1:])):
        d = (.62 if k % 2 == 0 else 1.15) if L > 1.5 else (.70 if k % 2 == 0 else L); x = sorted({0.0, L, d if near else L - d})
        out += [(np.array([(u, a), (v, a), (v, c), (u, c)]), np.array([False, not near and v > L - 1e-6, False, near and u < 1e-6])) for u, v in zip(x, x[1:])]
    return out


# ================================================================ windows, screens, lanterns, banners
class Tall(Sash):
    """Six panes over six and a low strip of three that disappears behind the ledge."""
    def __init__(self): super().__init__(3, 2, [.211, .613], split=.465, foot=.0)
    def bars(self, w, h, c): return 2 * (w + h) * self.stile + w * self.rail + c.muntin * (h * 2 + w * 3)


class Screen(Window):
    """Painted metal screen of an entrance: x from the middle, heights from the floor. units: (left, right, hinge) with hinge "" for a fixed light; over: lights above the bar; pull: the leaves with a handle."""
    ROWS, BAR, TOP = ((.255, 1.002), (1.24, 2.065)), 2.225, 3.155
    def __init__(self, w, h, units, over, pull=(), **kw): super().__init__(w, h, depth=0.0, mat=PW, reveal=PW, **kw); self.units, self.over, self.pull = units, over, pull
    def inset2(self): return .3
    def fill(self, p, mat):
        m, g, a = self.mat, "glass_window", self.w / 2; G = [(x0 + .111, x1 - .111, z0, z1) for x0, x1, k in self.units for z0, z1 in self.ROWS] + [(x0, x1, self.BAR, self.TOP) for x0, x1 in self.over]
        face(p, box(-a, 0, a, self.h).difference(unary_union([box(x0, z0, x1, z1) for x0, x1, z0, z1 in G])), 0, m); p.quad((-a, .05, 0), (a, .05, 0), (a, .05, self.h), (-a, .05, self.h), m, lod=(1,))
        for k, (x0, x1, z0, z1) in enumerate(G): lip(p, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 0, .03, m); p.pane([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], .03, g, k=k * 2.3); p.quad((x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1), g, lod=(1,))
        for x0, x1, k in self.units:
            if not k: continue
            for x in (x0 - .004, x1 - .004): p.quad((x, -.0025, .05), (x + .008, -.0025, .05), (x + .008, -.0025, 2.17), (x, -.0025, 2.17), "sign_dark", lod=FINE)
            p.quad((x0, -.0025, 2.17), (x1, -.0025, 2.17), (x1, -.0025, 2.18), (x0, -.0025, 2.18), "sign_dark", lod=FINE); h, s = (x0, 1) if k == "l" else (x1, -1)
            for z in (.06, 1.09, 2.09): p.box(h - .012, h + .012, -.018, 0, z, z + .09, "aluminium", skip="B", lod=FINE)
            if (x0, x1) in self.pull: h = x1 - .035 if k == "l" else x0 + .035; p.pipe([(h, 0, 1.01), (h, -.045, 1.01), (h - s * .085, -.05, 1.03), (h - s * .085, -.05, 1.25), (h, -.045, 1.27), (h, 0, 1.27)], .011, BZ, n=(6,), caps=False, lod=FINE); p.disc(h, 0, .88, .026, .012, "aluminium", 10)
        u = [q for q in self.units if q[2]]; p.box(u[0][0], u[-1][1], -.02, .02, 0, .045, BZ, skip="BD", lod=FINE)
        for q, r in zip(u[0::2], u[1::2]): p.mark("door", (q[0] + r[1]) / 2, 0, 0, w=round(r[1] - q[0], 2), glass=True, button=False, reader=False, h=2.17)


def lantern(turn=0):
    """Black bronze lantern of the entrance: eight frosted panes between round columns on a scaly arm, claws below them; above a crown of eight horns that curve outward, eight palmettes between them and one tall
    spike in the middle. turn: the crown of the right-hand lantern stands an eighth further round. Origin: middle of the wall plate."""
    q = Part(); y = -.32; A = np.radians(np.arange(9) * 45 + 22.5); c, s = np.cos(A), np.sin(A)
    q.disc(0, 0, 0, .185, .020, BK, 18, r1=.172); q.disc(0, -.020, 0, .140, .022, BK, 14, r1=.112); q.box(-.15, .15, -.05, 0, -.15, .15, BK, skip="B", lod=(1,))
    path = np.array([(-.03, -.085), (-.105, -.10), (-.165, -.055), (-.19, .02), (-.25, .085), (-.32, .13), (-.325, .205)]); d = np.gradient(path, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; w, t = np.array([.035, .050, .056, .060, .060, .058, .050]), np.array([.025, .032, .034, .034, .036, .040, .045])
    q.loft([np.array([[-a, u - e[1] * h, v + e[0] * h], [a, u - e[1] * h, v + e[0] * h], [a, u + e[1] * h, v - e[0] * h], [-a, u + e[1] * h, v - e[0] * h]]) for (u, v), e, a, h in zip(path, d, w, t)], BK, smooth_u=False, lod=FINE); q.pipe([(0, -.05, -.10), (0, -.19, 0), (0, y, .20)], .05, BK, n=(0, 4, 0), caps=False)
    with q.at(0, y, 0) as p:
        def octa(prof, mat=BK, lod=FINE, flat=True): r = prof.ab; p.grid(np.dstack([c[:, None] * r[:, 0], s[:, None] * r[:, 0], np.repeat(r[None, :, 1], 9, 0)]), mat, sharp_u=list(range(1, 8)) if flat else None, sharp_v=list(range(1, len(r) - 1)), lod=lod)
        p.revolve(Profile(.02, .195).to(.075, .205).to(.108, .24).to(.118, .275), BK, n=(10, 0, 0), lod=FINE); octa(Profile(.10, .258).to(.176, .264).to(.176, .282).to(.150, .296)); octa(Profile(.142, .29).to(.142, .80), "glass_frosted")
        for i in range(8):                                                                                                                                      # the lamp behind the frosted glass: a brighter strip by day (tour_8157), the light at night
            f = np.array([c[i + 1] - c[i], s[i + 1] - s[i]]); f /= np.hypot(*f); k = np.array([c[i] + c[i + 1], s[i] + s[i + 1]]) * .071; k *= 1 + .003 / np.hypot(*k); p.quad((*(k - f * .021), .355), (*(k + f * .021), .355), (*(k + f * .021), .735), (*(k - f * .021), .735), "lamp_glow", lod=FINE)
        for u, v in zip(c[:8], s[:8]): p.pipe([(u * .155, v * .155, .27), (u * .155, v * .155, .80)], .019, BK, n=(6, 0, 0), caps=False)
        octa(Profile(.148, .79).to(.178, .797).to(.178, .817).to(.162, .823).to(.162, .868).to(.196, .884).to(.200, .912).to(.10, .916)); T = []
        for i in range(8):                                                                                                                                      # cut corners of the panes, claws at the feet of the columns, crown
            a, b = np.array([c[i], s[i]]) * .146, np.array([c[i + 1], s[i + 1]]) * .146; k = np.array([c[i], s[i]]); f = np.array([-s[i], c[i]])
            for z, r in ((.296, .042), (.79, -.042)): T += [[(*a, z), (*(a + (b - a) * .36), z), (*a, z + r)], [(*(b + (a - b) * .36), z), (*b, z), (*b, z + r)]]
            T += [[(*(k * .170 + f * .032), .285), (*(k * .170 - f * .032), .285), (*(k * .205), .232)], [(*(k * .196 + f * .02), .245), (*(k * .196 - f * .02), .245), (*(k * .215), .195)]]
            for w, h, r in ((np.radians(45 * i + (0 if turn else 22.5)), 1.03, .188), (np.radians(45 * i + (22.5 if turn else 0)), .975, .192)):
                d, e = np.array([np.cos(w), np.sin(w)]), np.array([-np.sin(w), np.cos(w)]); q3 = lambda x, z: (*(d * (r + (z - .91) * .10) + e * x), z)
                if h > 1: Q = [q3(x, z) for x, z in ((-.034, .91), (.034, .91), (.050, .958), (.026, .966), (.026, .993), (0, h), (-.026, .993), (-.026, .966), (-.050, .958))]; p.poly(Q, BK, lod=FINE); p.poly(Q[::-1], BK, lod=FINE)
                else: T += [[q3(-.022, .91), q3(.022, .91), q3(0, h)]]
        T = np.array(T); V = T.reshape(-1, 3); f = np.arange(len(V)).reshape(-1, 3); p.tris(V, np.r_[f, f[:, ::-1]], BK, lod=FINE)
        for i in range(8):
            a = np.radians(45 * i + (22.5 if turn else 0)); d, e = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); t = np.linspace(0, 1, 5); R = .168 + .137 * t ** 1.7; H = .905 + .39 * t; W = .025 * (1 - t ** 1.5) + .001
            p.loft([np.array([[*(d * (r + w)), z], [*(d * (r - w * .5) + e * w), z], [*(d * (r - w * .5) - e * w), z]]) for r, z, w in zip(R, H, W)], BK, caps=False, smooth_u=False, lod=FINE); Q = np.array([[*(d * R[0] - e * .03), .90], [*(d * R[0] + e * .03), .90], [*(d * R[-1]), H[-1]]]); p.tris(np.r_[Q, Q], [[0, 1, 2], [5, 4, 3]], BK, lod=(1,))
        p.loft([[(-w, .02 - w, z), (w, .02 - w, z), (w, .02 + w, z), (-w, .02 + w, z)] for w, z in ((.024, .91), (.020, 1.16), (.001, 1.485))], BK, caps=False, smooth_u=False, lod=FINE); p.tris([(-.02, .02, .90), (.02, .02, .90), (0, .02, 1.485)] * 2, [[0, 1, 2], [5, 4, 3]], BK, lod=(1,))
        p.revolve(Profile(.150, .27).to(.150, .80), "glass_frosted", n=(0, 6, 0), lod=(1,), caps=False); p.revolve(Profile(.153, .36).to(.153, .73), "lamp_glow", n=(0, 12, 0), lod=(1,), caps=False, arc=(255, 285)); p.revolve(Profile(.10, .23).to(.17, .285), BK, n=(0, 6, 0), lod=(1,)); p.revolve(Profile(.175, .79).to(.20, .90).to(.05, .92), BK, n=(0, 6, 0), lod=(1,)); p.mark("light", 0, 0, .5, light="lantern")
    return q


def banner(p, x0, x1, z0, z1, mat, y, folds, notch=0.0):
    """Cloth gathered at its hidden upper edge, its folds running out toward the foot. notch: height of the cut between the two points of a swallowtail."""
    n = 5 * folds + 1; t = np.linspace(0, 1, n); X = x0 + (x1 - x0) * t; h = np.linspace(0, 1, 6) ** .8; foot = z0 + notch * (1 - np.abs(2 * t - 1)); P = np.zeros((n, 6, 3)); a = (.004 + .030 * h ** 1.4)
    P[..., 0] = X[:, None]; P[..., 1] = y - a * (1 + np.sin(t * folds * 2 * np.pi + .8)[:, None]) - .012 * np.sin(t * 5 + 1)[:, None]; P[..., 2] = foot[:, None] + (z1 - foot)[:, None] * h; p.grid(P, mat, lod=FINE); p.grid(P[::5 * folds, ::5], mat, lod=(1,))


kw = dict(frame=.08, depth=.14, reveal=MW, mat=PW, use="office"); W = Window(1.16, 2.10, Sash(3, 2, 2), **kw); WB = Window(1.16, 2.00, Sash(3, 2, 2), lod2=False, sill=dict(h=.19, out=.04, ext=.03, mat=MW), **kw)
WP = Window(1.16, 2.258, Tall(), surround=(P.architrave(.21, .06), MV), **kw)


# ================================================================ the building
def main_block(b):
    a, c = AX - PH, AX + PH; w = b.walls([(X0, Y0), (a, Y0), (a, YQ), (c, YQ), (c, Y0), (X1, Y0), (X1, Y1), (c, Y1), (c, YD), (a, YD), (a, Y1), (X0, Y1)], z1=SOF, z0=-2.35, mat=MA, name="main", uv0=(0, .1836), uvk=(1, .438 / .4338)); wing = [0, 4, 5, 6, 10, 11]
    w.zone(-9, 1.507, ST); w.zone(5.37, 5.756, MA, 98)
    for i in (1, 2, 3, 7, 8, 9): w[i].zone(-9, 5.456, MV); w[i].zone(5.456, 5.786, MA); w[i].zone(5.786, 5.954, MA, 112)
    for i, s in ((0, -1), (4, 1), (6, 1), (10, -1)):
        f = w[i]; us = sorted(f.u_of(AX + s * q, 0) for q in COLS); wells = [f.u_of(AX + s * COLS[3], 0)] if i in (0, 4) else []
        for z in (2.874, 6.766, 10.233): f.row(W, z, us, rooms=2)
        f.row(WB, -.494, [u for u in us if not wells or abs(u - wells[0]) > .1], rooms=2)
    for i in (5, 11):
        f = w[i]; us = sorted(f.u_of(0, y) for y in ENDS)
        for z in (2.874, 6.766, 10.233): f.row(W, z, us)
        f.row(WB, -.494, us, skip=(2,) if i == 11 else ())
    # base course, flat band with a dark line under it, ledge; string course over the arches; bead and hollow cornice under the eaves
    w.band(1.507, BASE, MW, sides=wing); w.band(5.37, P.band(.025, .386), MA, sides=wing, tint=98, lod=FINE); w.band(5.352, P.band(.006, .018), "road_concrete", sides=wing, tint=92, lod=FINE); w.band(6.598, LEDGE, MW, across=True); w.band(5.627, STRING, MW, sides=[1, 2, 3, 7, 8, 9])
    w.band(SOF - .595, BEAD, "road_concrete", tint=104); w.zone(SOF - .555, 15, CV, 92)
    for f, u, v, o in ((w[4], w[4].u_of(42.45, 0), 1.15, 0), (w[9], .79, 1.18, .028)):                                                                      # two small vents: beside a basement window, and in the flank of the pavilion on Dowman Drive
        with f.on(u, v) as p: p.box(-.18, .18, -o - .012, 0, 0, .35, PG, skip="B", lod=FINE); [p.quad((-.155, -o - .018, z), (.155, -o - .018, z), (.155, -o - .018, z + .07), (-.155, -o - .018, z + .07), "shadow_void", lod=FINE) for z in (.03, .14, .25)]
    rng = np.random.default_rng(41)
    for i, near in ((1, False), (3, True), (7, False), (9, True)):                                                                                          # the courses go round to the narrow sides of the pavilions (dowman_full, comm2, snow4)
        with w[i].on(0) as p:
            slabs(p, cheek(w[i].L, near), rng); face(p, box(0, -1.2, w[i].L, ZJ[-1]), -.004, "road_concrete")
    b.note("Administration Building, north-west end: only its top storey is seen on a photograph; the storeys below repeat the south-east end of 1956.")
    b.foot_ok(4, "the basement windows stand just above the ground, photographs tour_8157 and Emory_University_Administration_Building.jpg", x=AX, y=7.6, r=40)
    b.foot_ok(14, "piers of both porches stand in front of the glazed screens, photographs tour_8164 and dowman_full", x=AX, y=YQ, r=4); b.foot_ok(14, "piers of both porches stand in front of the glazed screens, photographs tour_8164 and dowman_full", x=AX, y=YD, r=4)
    return w


def pavilion(b, f, rng):
    """One of the two middle parts: rusticated storey with three arches, name, blind balustrades, framed windows. The same on both sides."""
    m = f.L / 2; bal = Part(); bal.revolve(BAL, MW, n=(7, 0, 0), arc=(180, 360), lod=FINE); bal.quad((-.062, -.062, 0), (.062, -.062, 0), (.062, -.062, .64), (-.062, -.062, .64), MW, lod=(1,)); lamp = [lantern(0), lantern(1)]
    for s in (-3.30, 0, 3.30):
        f.put(WP, m + s, 6.637); f.put(W, m + s, 10.25); f.put(Panel(1.17, .634, "road_concrete", .19, reveal="road_concrete", lod2=False), m + s, 5.984)
    with f.on(m) as p:
        region, cells = courses(); slabs(p, cells, rng); face(p, unary_union([region, box(-PH, -1.2, -4.4, ZJ[0]), box(4.4, -1.2, PH, ZJ[0])]), -.004, "road_concrete")          # dark ground of the open joints
        for c in ARCS:                                                                                                                                      # keystones: three flutes that roll in at the foot
            U = np.array([-1, -1, -.90, -.84, -.70, -.50, -.36, -.30, -.16, 0, .16, .30, .36, .50, .70, .84, .90, 1, 1]); D = np.array([1.0, 0, 0, .10, .22, .22, .10, 0, .08, .10, .08, 0, .10, .22, .22, .10, 0, 0, 1.0]); Z = np.array([4.721, 4.736, 4.79, 4.86, 5.03, 5.429]); O = np.array([.035, .085, .127, .092, .090, .118]); G = np.zeros((len(U), len(Z), 3))
            G[..., 0] = c + U[:, None] * np.interp(Z, [4.736, 5.429], [.139, .221])[None]; G[..., 1] = np.where(D[:, None] == 1, 0, -O[None] + D[:, None] * .10); G[..., 2] = Z; p.grid(G, MW, sharp_u=[1, 2, 7, 11, 16, 17], lod=FINE); p.grid(G[[0, 1, 17, 18]][:, [0, 2, 5]], MW, sharp_u=[1, 2], lod=(1,)); p.quad(G[1, -1], G[17, -1], G[18, -1], G[0, -1], MW, lod=MID)
        for k in (0, 1): p.put(lamp[k], 3.261 * k - 1.6305, -.025, 3.09)
        p.letters("ADMINISTRATION", .117, "sign_dark", x=-.02, z=5.479, width=1.852)
        for s in (-3.30, 0, 3.30):
            for k in range(-2, 3): p.put(bal, s + .234 * k, .092, 5.984)
            p.box(s - .787, s + .787, -.032, 0, 9.094, 9.45, MV, skip="BT", lod=MID)
            if s: p.sweep([(s - .936, 0), (s - .936, -.002), (s + .936, -.002), (s + .936, 0)], CORN, MW, z=9.45, lod=MID); continue
            for l, y in ((MID, -.012), (FAR, -.05)):  # farther out in the last stage, whose grid of 3 cm would lay it into the wall
                with p.at(0, y, 9.45) as q: q.pediment(2.06, .555, MW, profile=CORN.scaled(.95, .62), tympanum=MV, lod=l)
            for e in (-1, 1): p.box(e * .787, e * .961, -.032, 0, 6.736, 9.46, MV, skip="B", lod=MID); p.put(CONSOLE, e * .876, -.03, 9.45)
    # from 60 m the bed joints are thin grey lines
        for z in ZJ[1:]:
            e = [-PH] + [c + t * (np.sqrt(max(R1 ** 2 - max(z - SPR, 0) ** 2, 0))) for c in ARCS for t in (-1, 1)] + [PH] if z < SPR + R1 - .05 else [-PH, PH]
            for u, v in zip(e[0::2], e[1::2]): p.quad((u, -.012, z - .022), (v, -.012, z - .022), (v, -.012, z + .022), (u, -.012, z + .022), MV, tint=88, lod=(1,))


def _console():
    q = Part(); q.bracket(.17, .15, .72, MW, kind="console"); return q


CONSOLE = _console()


class Arch(Void):
    """Open arch of a porch. From far away its shade is a dark field on the closed wall."""
    paintable = True
    def _paint(self, p, mat, l): o = self.outline(2); p.poly(np.c_[o[:, 0], np.full(len(o), -.14 if l > 1 else -.05), o[:, 1]], "paint_charcoal", lod=(min(l, 2),))


def walkable(f):
    """The arches of this wall are painted on it at LOD2, but people walk through them: the collision mesh gets the holes."""
    def surface(l, only=None, soft=False, cut=f.surface): Arch.paintable = only is None; q = list(cut(l, only, soft)); Arch.paintable = True; return q
    f.surface = surface


def porch(b, f, y, rot, screen):
    """Three round arches with a moulded frame open into a shallow porch with grey walls, a marble base and a louvre high up at each end; the glazed screen of the lobby stands in its back wall."""
    op = Arch(2 * R0, SPR + R0 - FL, shape="round", depth=.33, reveal=MV, surround=(ARCHIV, MV), segs=(18, 10, 6)); [f.put(op, f.L / 2 + c, FL) for c in ARCS]; walkable(f); t = 1 if rot == 0 else -1; at = lambda u, v: (AX + t * u, y + t * v)
    r = b.walls([at(-PW2, .33), at(-PW2, PD), at(PW2, PD), at(PW2, .33)], z1=PT, z0=FL - .1, mat=PG, closed=False, shadow=False, lod=MID, name="porch" + str(rot)); r[1].put(screen, PW2, FL, floor=FL); r[1].zone(FL + 3.3, 9, PG, 70); r.band(FL, Profile().by(.02).by(0, .13).to(0, .137), MV, lod=FINE)
    for i in (0, 2):
        with r[i].on(1.02 if i == 0 else r[i].L - 1.02) as p: p.box(-.9, .9, -.02, 0, 4.23, 4.95, "louver", tint=66, skip="B", lod=FINE)
    with b.at(*at(0, .33), 0, rot=rot + 180) as p: face(p, box(-PW2, FL, PW2, PT).difference(unary_union([Polygon(np.r_[[(c - R0, FL), (c + R0, FL)], np.c_[c + np.cos(np.linspace(0, np.pi, 19)) * R0, SPR + np.sin(np.linspace(0, np.pi, 19)) * R0]]) for c in ARCS])), 0, PG)   # its front wall seen from inside
    with b.at(AX, y, 0, rot=rot) as p:
        p.box(-PW2, PW2, .0, PD, FL - .05, FL + .012, MV, tint=106, skip="BLRD", lod=MID); p.quad((-PW2, PD, PT), (PW2, PD, PT), (PW2, .33, PT), (-PW2, .33, PT), PW, lod=MID); p.collide_quad((-PW2, 0, FL), (PW2, 0, FL), (PW2, PD, FL), (-PW2, PD, FL))
        for c in ARCS:
            for s in (-1, 1): x = c + s * R0; e = [(x, 0, 0), (x, .33, 0), (x, .33, 4), (x, 0, 4)]; p.collide_quad(*(e if s < 0 else e[::-1]))
        for x in (-2.7, 2.7): p.box(x - .17, x + .17, 1.1, 1.44, PT - .09, PT, "lamp_glow", skip="T", lod=FINE); p.mark("light", x, 1.27, PT - .1, d=(0, 0, -1), light="canopy")


def quad_side(b, w, rng):
    """Entrance on the Quad: a double door between two fixed lights; banners hang on the back wall of the porch in the arches beside it."""
    pavilion(b, w[2], rng); porch(b, w[2], YQ, 0, Screen(3.744, 3.212, [(-1.86, -.955, ""), (-.905, -.004, "l"), (.004, .905, "r"), (.955, 1.86, "")], [(-1.79, -.985), (-.89, .89), (.985, 1.79)], pull=((.004, .905),), use="lobby"))
    with b.at(AX, YQ, 0) as p:
        for x, m, s in ((-3.376, "paint_hospital", "cloth_gold"), (3.338, "cloth_gold", "paint_hospital")): banner(p, x - .92, x + .92, .967, 5.02, m, PD - .03, 7); banner(p, x - .345, x + .345, .675, 5.04, s, PD - .11, 3, .27)


def dowman_side(b, w, rng):
    """Entrance on Dowman Drive: two double doors in the same screen; flagpoles on both sides, the flag on the north-western one."""
    pavilion(b, w[8], rng); u = [(-1.86, -.945, "l"), (-.937, -.03, "r"), (.03, .937, "l"), (.945, 1.86, "r")]; porch(b, w[8], YD, 180, Screen(3.744, 3.212, u, [(-1.79, -.985), (-.90, -.045), (.045, .90), (.985, 1.79)], pull=[q[:2] for q in u], use="lobby"))
    tip = np.array([3.545, 7.41]); [flag(b, x, tip) for x in (22.625, 33.02)]; stripes(b, (33.02, YD + tip[0] - .04, tip[1] - .07), (33.02, YD + tip[0] - .97, tip[1] - 1.38), 2.45)
    b.note("Administration Building, porches: depth, screens and louvres from photographs of both fronts; ceiling and lamps are guesses.")


def drape(A, B, fly, n, wind=(0, 0, 0), seed=5, first=(.45, .25, -.85), rest=420, gap=.075):
    """Cloth that hangs from the line A-B, let go until it is at rest: points [i along the hoist, j along the fly]."""
    A, B = np.array(A, float), np.array(B, float); I, J = n[0] + 1, n[1] + 1; h, f = np.linalg.norm(B - A) / n[0], fly / n[1]; k = np.arange(I * J).reshape(I, J); s, t = np.meshgrid(np.linspace(0, 1, I), np.linspace(0, 1, J), indexing="ij"); o = np.array(first) / np.linalg.norm(first)
    P = (A + (B - A) * s[..., None] + o * (t * fly)[..., None] + np.random.default_rng(seed).normal(0, .01, (I, J, 3)) * (t > 0)[..., None]).reshape(-1, 3); Q, H = P.copy(), P[k[:, 0]].copy(); g = np.hypot(h, f)
    L = [(k[1:], k[:-1], h, 1), (k[:, 1:], k[:, :-1], f, 1), (k[1:, 1:], k[:-1, :-1], g, .5), (k[1:, :-1], k[:-1, 1:], g, .5), (k[2:], k[:-2], 2 * h, .12), (k[:, 2:], k[:, :-2], 2 * f, .12)]; a, b = (np.concatenate([q[i].ravel() for q in L]) for i in (0, 1)); d, w = (np.concatenate([np.full(q[0].size, q[i]) for q in L]) for i in (2, 3)); m = np.bincount(np.r_[a, b])[:, None]
    u, v = np.triu_indices(I * J, 1); z = abs(u // J - v // J) + abs(u % J - v % J) > 1; u, v = u[z], v[z]; add = lambda i, j, c: np.stack([np.bincount(i, c[:, x], I * J) - np.bincount(j, c[:, x], I * J) for x in range(3)], 1)
    for _ in range(rest):
        P, Q = P + (P - Q) * .97 + (np.array([0, 0, -9.8]) + np.array(wind)) * 2.5e-4, P
        for _ in range(16): e = P[b] - P[a]; l = np.linalg.norm(e, axis=1); P = P + add(a, b, e * ((l - d) / np.maximum(l, 1e-6) * .5 * w)[:, None]) / m * 2.4; P[k[:, 0]] = H
        e = P[u] - P[v]; l = np.sqrt((e * e).sum(1)); q = l < gap                                                                                                         # layers of cloth keep a distance
        if q.any(): P = P + add(u[q], v[q], e[q] * ((gap - l[q]) / np.maximum(l[q], 1e-6) * .3)[:, None]); P[k[:, 0]] = H
    return P.reshape(I, J, 3)


def flag(b, x, u):
    """Flagpole in its socket, tip u = (out, up) from the wall; at the south-eastern one hangs the flag of the United States in a light breeze."""
    at = lambda o, z: (x, YD + o, z); foot = np.array([0, 3.71]); d = (u - foot) / np.linalg.norm(u - foot); on = lambda s, side=0.0: at(*(foot + d * s + np.array([-d[1], d[0]]) * side)); L = np.linalg.norm(u - foot)
    b.pipe([on(.45), on(L)], .040, "aluminium", n=(8, 4, 0)); b.pipe([on(L), on(L + .10, .03), on(L + .19, .07)], .012, BZ, n=(5, 0, 0)); b.pipe([on(L + .16, .05), on(L + .27, .10)], .045, "bronze_ochre", n=(8, 0, 0)); b.pipe([on(L, .05), on(L * .5, .20), on(.75, .09)], .007, "sign_dark", n=(3, 0, 0), caps=False)
    for n, lod in ((12, FINE), (6, (1,))):
        a = -np.linspace(0, 2 * np.pi, n, endpoint=False); b.loft([np.array([[x + np.cos(q) * r, YD + foot[0] + d[0] * s - np.sin(q) * r * d[1], foot[1] + d[1] * s + np.sin(q) * r * d[0]] for q in a]) for s, r in ((-.02, .10), (.06, .128), (.20, .138), (.36, .118), (.52, .085), (.68, .056), (.70, .04))], "concrete_stained", tint=104, lod=lod)


def stripes(b, A, B, fly):
    P = drape(A, B, fly, (13, 15), wind=(1.5, .5, 0)); N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N /= np.linalg.norm(N, axis=2)[..., None]
    for J, lod in ((np.arange(16), FINE), (np.array([0, 6, 15]), (1,))):
        c = int(np.where(J == 6)[0][0])
        for k in range(13):
            for q, m in (((J[:c + 1], "cloth_blue"), (J[c:], None)) if k < 7 else ((J, None),)):
                V, n = P[k:k + 2][:, q].reshape(-1, 3), N[k:k + 2][:, q].reshape(-1, 3); r = len(q); i = np.arange(r - 1); F = np.r_[np.c_[i, i + r, i + r + 1], np.c_[i, i + r + 1, i + 1]]
                for e in (1, -1): b.emit(V, F[:, ::e], n * e, np.zeros((len(V), 2)), m or ("cloth_red" if k % 2 == 0 else "cloth_white"), lod=lod, uv_done=True)
    def at(s, t): i, j = min(int(s * 13), 12), min(int(t * 15), 14); f, g = s * 13 - i, t * 15 - j; return (P[i, j] * (1 - f) + P[i + 1, j] * f) * (1 - g) + (P[i, j + 1] * (1 - f) + P[i + 1, j + 1] * f) * g
    for i in range(9):
        for j in range(6 if i % 2 == 0 else 5):
            s, q = (i + 1) / 10 * 7 / 13, (j + (.5 if i % 2 == 0 else 1)) / 6 * .4; c = at(s, q); u, v = at(s + .012, q) - at(s - .012, q), at(s, q + .009) - at(s, q - .009); n = np.cross(u, v); n = n / np.linalg.norm(n) * .005
            for e in (1, -1): R = [c + n * e + (-u - v) * .7, c + n * e + (u - v) * .7, c + n * e + (u + v) * .7, c + n * e + (-u + v) * .7]; b.quad(*(R if e > 0 else R[::-1]), "cloth_white", lod=FINE)


def steps(b, y, rot, rng):
    """Seven marble risers between two blocks; the lowest two steps run out in front of them. Black handrails turn into the jambs of the middle arch."""
    with b.at(AX, y, 0, rot=rot) as p:
        g = min(float(b.ground(*(p.to_part([x, -3.9, 0])[:2]))) for x in (-4, 0, 4)); foot = -.03 - 4 * TR
        with p.at(0, 0, FL) as q: q.steps(8.78, 7, RI, TR, MV, below=.4, lod=COARSE, nosing=0)
        for k in range(7):
            a = 4.39 if k < 5 else 4.68 if k == 5 else 4.97; top = FL - RI * k; lo = top - RI - (.02 if k < 6 else .45); X = np.r_[-a, np.array([-2.28, -.12, 2.05] if k % 2 == 0 else [-3.3, -1.22, .88, 3.07]) + rng.uniform(-.09, .09, 3 + k % 2), a]
            for u, v in zip(X, X[1:]): stone(p, rng, u, v, -TR * k - .03, -TR * (k - 1) - .02 if k else .02, lo, top, skip="BD" + ("L" if u > -a or k < 5 else "") + ("R" if v < a or k < 5 else ""), lod=FINE, tint=int(rng.normal(112, 6)))
        for s in (-1, 1):
            x0, x1 = sorted((s * 4.67, s * 4.97)); y1, z1 = -TR * 5 - .02, FL - RI * 6; p.quad((x0, y1, z1 - .6), (x0, y1, z1), (x1, y1, z1), (x1, y1, z1 - .6), MV, lod=FINE, tint=112)          # back of the lowest step where it runs out beside the one above
            x0, x1 = min(s * 4.39, s * 5.235), max(s * 4.39, s * 5.235); stone(p, rng, x0, x1, foot, .02, -1.2, .536, skip="BDT", lod=FINE, tint=118); stone(p, rng, x0 - .004, x1 + .004, foot - .006, .02, .531, .70, skip="BD", lod=FINE, tint=118); p.box(x0, x1, foot, 0, -1.2, .70, MV, skip="BD", lod=COARSE, collide=True)
            for e, k in ((4.68, 5), (4.97, 6)): p.box(min(s * 4.39, s * e), max(s * 4.39, s * e), -.03 - TR * k, foot - TR * (k - 5), -1.0, FL - RI * k, MV, skip="BD", lod=(1,))
            x, v = s * .915, -1.85; p.pipe([(x, v, .27), (x, -.03, 1.538), (x, .06, 1.538), (s * .955, .06, 1.538)], .028, BK, n=(8, 4, 0)); p.pipe([(x, v, g - .1), (x, v, -.11)], .023, BK, n=(8, 4, 0), caps=False)
            p.pipe([(x, v, -.11), (x, v - .045, -.11), (x, v - .075, -.07), (x, v - .075, .21), (x, v - .045, .26), (x, v, .27), (x, v + .015, .21), (x, v + .015, -.07)], .019, BK, n=(6, 0, 0), closed=True); p.pipe([(x, v, -.11), (x, v, .27)], .02, BK, n=(0, 3, 0), lod=(1,))
            p.collide_quad((x, v, g), (x, 0, FL), (x, 0, 1.54), (x, v, .30)); p.collide_quad((x, 0, FL), (x, v, g), (x, v, .30), (x, 0, 1.54))


def wells(b, w):
    """The two open stairs down to the basement beside the entrance, with their black railings."""
    for m in (False, True):
        X = (lambda x: 2 * AX - x) if m else (lambda x: x); f = w[4] if m else w[0]; xd = AX - COLS[3]; f.put(Door(1.01, 2.07, leaves=1, leaf=Leaf("gp", (.52,), stile=.11, handle="lever"), mat=PG, frame=.06, depth=.14, reveal=ST, lod2=False, use="office"), f.u_of(X(xd), Y0), WF)
        with f.on(f.u_of(X(xd), Y0), .70) as p: p.wall_light("pack")
        g = max(float(b.ground(X(8.76), y)) for y in (-.17, -.87)) + .012; n = max(3, int(round((g - WF) / .163))); r = (g - WF) / n; s = 9.086; e = s + .285 * (n - 1); o, i = Y0 - 1.545, Y0 - 1.327; top = max(float(b.ground(X(x), o - .18)) for x in (9.15, 11.2, 12.7)) + .05; K = dict(tint=120)
        with b.at(2 * AX if m else 0, 0, 0, mirror=m) as p:
            p.box(8.61, s, o, Y0, WF - .2, g, CO, skip="BD", lod=MID, **K)
            for k in range(1, n): p.box(s + .285 * (k - 1), s + .285 * k, i, Y0, WF - .1, g - r * k, CO, skip="FBLD", lod=MID, **K)
            p.quad((e - .1, i - .02, WF), (12.52, i - .02, WF), (12.52, Y0, WF), (e - .1, Y0, WF), CO, tint=110, lod=MID); p.box(s, 12.741, o, i, WF - .25, top, CO, skip="D", lod=MID, **K); p.box(12.473, 12.741, i, Y0, WF - .25, top, CO, skip="DFB", lod=MID, **K)
            p.quad((8.61, o, g + .02), (12.741, o, g + .02), (12.741, Y0, g + .02), (8.61, Y0, g + .02), CO, tint=70, lod=FAR)                                    # from far away the hole is a dark patch
            with p.at(12.03, -.76, WF + .006) as q: q.area_drain(.3)
            c = (o + i) / 2; rail = [(9.35, c), (12.607, c), (12.607, Y0)]
            for z in (.01, -.415): p.pipe([(*q, z) for q in rail], .021, BK, n=(8, 3, 0))
            for x in (9.35, 10.91, 12.46): p.pipe([(x, c, top - .1), (x, c, .01)], .021, BK, n=(8, 3, 0), caps=False)
            h = lambda x: g - (x - s) / .285 * r + .86; p.pipe([(9.0, Y0 - .02, h(9.1)), (9.0, Y0 - .075, h(9.1)), (e + .15, Y0 - .075, h(e + .1)), (e + .15, Y0 - .02, h(e + .1))], .021, BK, n=(8, 3, 0))
            for x in (9.3, 10.2): p.pipe([(x, Y0, h(x) - .09), (x, Y0 - .075, h(x) - .09), (x, Y0 - .075, h(x))], .009, BK, n=(5, 0, 0), lod=FINE)
            p.collide_quad((s, i, g), (e + .28, i, WF), (e + .28, Y0, WF), (s, Y0, g)); p.collide_quad((e, i, WF), (12.473, i, WF), (12.473, Y0, WF), (e, Y0, WF)); p.collide_quad((8.61, o, g), (s, o, g), (s, Y0, g), (8.61, Y0, g))
            for a, d in (((s, i), (12.473, i)), ((12.473, i), (12.473, Y0))): Q = [(*a, WF), (*d, WF), (*d, .01), (*a, .01)]; p.collide_quad(*Q); p.collide_quad(*Q[::-1])
        q = [(X(9.03), c), (X(12.607), c), (X(12.607), .55), (X(9.03), .55)]; b.pit(q[::-1] if m else q, WF - .10, open=True); walk(b, [(X(8.1), Y0), (X(8.1), -3.4)], 1.7)
        b.foot_ok(14, "the railing of the stair well stands in front of its door, photographs tour_8157 and night", x=X(xd), y=Y0, r=2.5)
        for q in (11, 12): b.foot_ok(q, "an area stair with risers of .16 m leads from this door up to the walk (the test looks only .5 m above the door), photographs tour_8157 and night", x=X(xd), y=Y0, r=2.5)
    b.note("Administration Building: the stair wells on the Quad front are measured (railings, handrail, head of the door); the doors at their foot and the paving of their floor are guesses.")


def ends(b, w):
    """Service door in the middle of the south-east end, seen on photographs of 1956 and the 1960s."""
    f = w[11]; u = f.u_of(0, 7.635); g = max(float(b.ground(x, y)) for x in (-1.3, -.9, -.5, -.05) for y in np.linspace(6.45, 8.82, 6)) + .02; f.put(Door(1.88, 1.12 - g, leaves=2, leaf=Leaf("p", (), handle="lever"), mat=PG, frame=.07, depth=.14, reveal=ST, kind="service", use="office"), u, g)
    b.box(X0 - 1.59, X0 + .02, 6.45, 8.82, g - .4, g, CO, skip="D", lod=MID, collide=True)
    with f.on(u + .8 + .45, 1.29) as p: p.wall_light("flood")
    b.note("Administration Building, south-east end: storeys, windows and the wide service door from photographs of 1956 and the 1960s; the two basement windows left of the door and its leaves are guesses.")


def ventilator(r, foot):
    """Louvred ventilator in the roof: half-round hood on a straight foot, seven blades in a broad frame; its barrel runs level back into the slope. Origin: middle of the foot, y into the roof."""
    q = Part(); ME = "metal_taupe"; line = lambda k, n, up=0: np.r_[[(-r * k, up)], np.c_[-np.cos(np.linspace(0, np.pi, n + 1)) * r * k, foot + np.sin(np.linspace(0, np.pi, n + 1)) * r * k], [(r * k, up)]]
    at = lambda o, y: np.c_[o[:, 0], np.broadcast_to(y, len(o)), o[:, 1]]; back = lambda o, d=.06: np.maximum(o[:, 1], 0) / SLOPE + d; i = 1 - .17 / r
    for n, lod in ((12, FINE), (6, (1,))): o = line(1, n, -.05); q.grid(np.stack([at(o, 0), at(o, back(o))], 1), "metal_taupe_light", tint=170, lod=lod)
    o, e = line(1, 12, -.02), line(i, 12, .10); q.grid(np.stack([at(e, 0), at(o, 0)], 1), ME, lod=FINE); q.grid(np.stack([at(e, .11), at(e, 0)], 1), ME, tint=104, lod=FINE); q.poly(at(e, .11)[::-1], "sign_dark", lod=FINE); q.box(-r - .02, r + .02, -.05, .02, -.07, .10, ME, skip="BD", lod=FINE)
    for z in np.linspace(.13, foot + r * i - .13, 7): h = r * i * (1 if z < foot else np.sqrt(max(1 - ((z - foot) / (r * i)) ** 2, .02))); q.quad((-h, .012, z), (h, .012, z), (h, .095, z + .075), (-h, .095, z + .075), ME, tint=140, lod=FINE)
    for y in (.30, .62):                                                                                                                                    # seams of the hood
        o, s = line(1.02, 12), line(1.0, 12); m = back(o, 0) > y + .05; m = m & (np.cumsum(m) > 0); o, s = o[m], s[m]; q.grid(np.stack([at(o, y), at(o, y + .045)], 1), ME, tint=98, lod=FINE); q.grid(np.stack([at(s, y - .002), at(o, y)], 1), ME, tint=120, lod=FINE)
    o, e = line(1, 6, -.02), line(i, 6, .10); q.grid(np.stack([at(e, 0), at(o, 0)], 1), ME, lod=(1,)); q.poly(at(e, 0)[::-1], BZ, tint=104, lod=(1,)); return q


def louvre_box(b, x0, x1, y0, y1, z0, z1):
    """Louvred housing on the slope toward the Quad: corner posts, nine blades on three sides, a sheet lid that rises toward the ridge."""
    ME, zr = "metal_taupe", lambda y: TOP + SLOPE * (y - Y0); w = x1 - x0; f = zr(y0) - .06
    b.poly([(x0 - .04, y0 - .04, z0), (x1 + .04, y0 - .04, z0), (x1 + .04, y1, z1), (x0 - .04, y1, z1)], ME, tint=5, lod=ALL); b.quad((x0 - .04, y0 - .04, z0 - .09), (x1 + .04, y0 - .04, z0 - .09), (x1 + .04, y0 - .04, z0), (x0 - .04, y0 - .04, z0), BZ, tint=128, lod=MID)
    for x, s in ((x0, -1), (x1, 1)): R = [(x, y0, f), (x, y1, zr(y1) - .06), (x, y1, z1), (x, y0, z0)]; b.poly(R if s > 0 else R[::-1], "louver", tint=62, lod=ALL); E = [(x + s * .04, y0 - .04, z0 - .09), (x + s * .04, y1, z1 - .09), (x + s * .04, y1, z1), (x + s * .04, y0 - .04, z0)]; b.quad(*(E if s > 0 else E[::-1]), ME, lod=MID)
    b.quad((x0, y0, f), (x1, y0, f), (x1, y0, z0), (x0, y0, z0), BZ, tint=140, lod=COARSE); b.quad((x0, y0 + .10, f), (x1, y0 + .10, f), (x1, y0 + .10, z0), (x0, y0 + .10, z0), "sign_dark", lod=FINE)
    for x in (x0 + .052, x1 - .052, (x0 + x1) / 2): b.box(x - .045, x + .045, y0 - .015, y0 + .08, f, z0 - .05, ME, skip="BTD", lod=FINE)
    for z in np.linspace(f + .19, z0 - .22, 9): b.quad((x0 + .08, y0 + .005, z), (x1 - .08, y0 + .005, z), (x1 - .08, y0 + .10, z + .11), (x0 + .08, y0 + .10, z + .11), ME, tint=118, lod=FINE)
    b.quad((x0 - .22, y0 - .42, zr(y0 - .42) + .055), (x1 + .22, y0 - .42, zr(y0 - .42) + .055), (x1 + .22, y0 + .02, zr(y0) + .10), (x0 - .22, y0 + .02, zr(y0) + .10), "paint_white", tint=100, lod=MID)  # broad white flashing at its foot (oblique photograph of 2024)
    b.quad((x0 - .22, y0 - .42, zr(y0 - .42) - .02), (x1 + .22, y0 - .42, zr(y0 - .42) - .02), (x1 + .22, y0 - .42, zr(y0 - .42) + .055), (x0 - .22, y0 - .42, zr(y0 - .42) + .055), "paint_white", tint=80, lod=FINE)


def tile_strip(b, ring):
    """The lower strip of the roof at LOD0: covers and pans in relief from the eave up to the board of the second gutter, open ends with the dark hollow in them. Meets the hips at their line."""
    q = offset_ring(ring, OV); run = OV - DB + .02; s0 = (ZB - EAVE) / (OV - DB); form = [(-.30, .0), (-.17, .088), (.17, .088), (.30, .0)]; inner = (1, 4, 7, 10); quads = np.array([[0, 1, 2], [0, 2, 3]])
    for k in range(12):
        a, c = q[k], q[(k + 1) % 12]; L = np.linalg.norm(c - a); d = (c - a) / L; n = np.array([-d[1], d[0]]); m = round(L / TW); p = L / m; i0, i1 = k in inner, (k + 1) % 12 in inner
        U, H = np.array([((i + .5 + x) * p, h) for i in range(-3 if i0 else 0, m + (3 if i1 else 0)) for x, h in form]).T; H = H + .005
        lo = np.maximum.reduce([np.full(len(U), -.035), -U if i0 else -np.ones(len(U)), U - L if i1 else -np.ones(len(U))]); hi = np.minimum.reduce([np.full(len(U), run), U if not i0 else run + 0 * U, L - U if not i1 else run + 0 * U]); ok = hi > lo + .05; U, H, lo, hi = U[ok], H[ok], lo[ok], hi[ok]
        P = np.stack([np.c_[a + d * U[:, None] + n * v[:, None], EAVE + s0 * v + H * g] for v, g in ((lo, 1.0), (hi, .92))], 1); uv = np.stack([np.c_[U * TILE_U / p, v] for v in (lo, hi)], 1); b.grid(P, TI, uv=uv, uv_done=True, tint=min(TT + 30, 250), lod=FINE)
        C = (np.arange(m) + .5) * p                                                                                                                          # fronts of the covers, and the low dark opening under each
        x, h = np.array([-.30, .30, .17, -.17]), np.array([.005, .005, .093, .093]); V = np.stack([np.c_[a + d * (C + s * p)[:, None] - n * .034, np.full(m, EAVE - s0 * .035 + z)] for s, z in zip(x, h)], 1).reshape(-1, 3)
        b.emit(V, (quads[None] + np.arange(m)[:, None, None] * 4).reshape(-1, 3), np.broadcast_to([-n[0], -n[1], .35], V.shape), np.c_[np.tile(x * .24 + .12, m), V[:, 2]], TI, tint=TT - 25, lod=FINE, uv_done=True)
        V = np.stack([np.c_[a + d * (C + s * p)[:, None] - n * .037, np.full(m, EAVE - s0 * .035 + z)] for s, z in ((-.25, 0), (.25, 0), (0, .066))], 1).reshape(-1, 3); b.emit(V, np.arange(3 * m).reshape(-1, 3), np.broadcast_to([-n[0], -n[1], 0], V.shape), V[:, [0, 2]], "shadow_void", lod=FINE, uv_done=True)


def hollow(b, ring):
    """Hollow cornice under the eaves: a dark metal sheet in pieces of 1.1 m, no two of the same shade, above a bead of grey marble."""
    rng = np.random.default_rng(77); H = np.array(HOLL); z0 = SOF - .60; inner = (1, 4, 7, 10)
    for k in range(12):
        a, c = ring[k], ring[(k + 1) % 12]; L = np.linalg.norm(c - a); d = (c - a) / L; o = np.array([d[1], -d[0]]); m = max(1, round(L / 1.1)); e0, e1 = (-1 if i in inner else 1 for i in (k, (k + 1) % 12))
        for i in range(m):
            u = [(-e0 * H[:, 0] if i == 0 else 0 * H[:, 0]) + i * L / m, (e1 * H[:, 0] if i == m - 1 else 0 * H[:, 0]) + (i + 1) * L / m]; P = np.stack([np.c_[a + d * v[:, None] + o * H[:, :1], z0 + H[:, 1]] for v in u]); b.grid(P, CV, tint=int(np.clip(rng.normal(112, 10), 88, 136)), sharp_v=[5], lod=FINE)
        u = [(s_ * H[[0, 2, 6], 0])[:, None] for s_ in (-e0, e1)]; b.grid(np.stack([np.c_[q + d * v + o * H[[0, 2, 6], :1], z0 + H[[0, 2, 6], 1]] for q, v in zip((a, c), u)]), CV, tint=112, sharp_v=[1], lod=(1,))


def roof(b, w):
    """Tiled hip roof with a flat bell-cast at the eave. A second gutter, a metal board that stands on the slope .45 m outside the wall, cuts the covering in two; every side has its own board. The section
    is triangulated from tour_8157, dowman_full and the snow picture of the 1970s: they agree within 2 cm."""
    ring = np.array([f.a for f in w]); a = np.degrees(np.arctan(SLOPE)); step = lambda d: TOP + SLOPE * d; tile_strip(b, ring); hollow(b, ring)
    r = b.roof(walls=w, overhang=OV, z=EAVE, stages=[stage(run=OV - DB, rise=ZB - EAVE), stage(run=DB - .03, rise=.13, mat="zinc_panel"), stage(run=.03, rise=TOP - ZB - .13), stage(pitch=a)], mat=TI, name="roof", tint=TT, tiles=False, valley="paint_grey"); cap = r._cap; r._cap = lambda a, c: cap(a, c, piece=.50)
    for p, q in r.lines()["valley"]:  # the kit draws the metal of the valleys near the camera only
        if np.linalg.norm(q - p) > 1: d = unit(q - p); s = unit(np.cross(d, [0, 0, 1.0])) * .10; h = np.array([0, 0, .06]); b.quad(p + s + h, q + s + h, q - s + h, p - s + h, "paint_grey", lod=(1,))
    far = b.roof(walls=w, overhang=OV, z=EAVE, stages=[stage(run=OV - DB, rise=ZB - EAVE), stage(run=.01, rise=ZT - ZB, mat="metal_taupe_light"), stage(pitch=np.degrees(np.arctan((step(7.465) - ZT) / (7.465 + DB - .01))))], mat=TI, name="far roof", tint=TT, shadow=False, tiles=False, caps=False)
    for q, lod in ((r, MID), (far, FAR)):
        q._scale = lambda e, q=q: (lambda L: max(1, round(L / TW)) * TILE_U / L)(np.linalg.norm(q.ring[(e + 1) % 12] - q.ring[e]))
        def finish(draw=q.finish, lod=lod):
            with b.at(lod=lod): draw()
        q.finish = finish
    # dark gutter under the tile ends, its pale lower lip, and the dark underside of the eaves out to the hollow cornice
    r.eaves(w, drop=EAVE - SOF, slope=False, mat=BZ, fascia=Profile(-.16, -.135).to(-.16, -.28).to(.004, -.285).to(.010, -.267).to(-.020, -.22).to(-.026, -.07).to(-.085, -.065).to(-.085, -.012).to(.03, -.012), fascia_mat=BZ, lod=MID)
    b.sweep(offset_ring(ring, OV), Profile(-.03, -.288).to(.006, -.288).to(.013, -.269).to(-.018, -.217), "metal_taupe_light", z=EAVE, closed=True, lod=FINE); b.sweep(offset_ring(ring, OV), Profile(0, -.29).to(0, 0), BZ, z=EAVE, closed=True, lod=FAR, min_out=(0, 0, 0))
    q = offset_ring(ring, DB); board = Profile(0, -.10).to(0, .218).to(-.02, .218).to(-.02, .253).to(.028, .253).to(.028, .285).to(-.03, .285).to(-.03, -.02)
    for k in range(12):
        a, c = q[k], q[(k + 1) % 12]; d = (c - a) / np.linalg.norm(c - a); t = lambda i: .06 if i not in (1, 4, 7, 10) else -.02; P = [a + d * t(k), c - d * t((k + 1) % 12)]
        b.sweep(P, board, "metal_taupe_light", z=ZF, tint=112, lod=MID); b.sweep(P, Profile(-.015, .216).to(-.015, .255), "sign_dark", z=ZF, lod=FINE)
    v = ventilator(.624, .357)
    for x in (-16.53, -8.0, 8.0, 16.53): b.put(v, AX + x, 4.54, step(4.37), lod=MID)
    for x in (-5.30, 5.30): b.put(v, AX + x, 12.08, step(Y1 - 12.08), 180, lod=MID)
    louvre_box(b, 38.075, 40.95, 3.99, 7.16, 16.99, 17.19); b.pipe([(40.1, 3.55, step(3.2)), (40.1, 3.55, step(3.2) + .34)], .055, PW, n=(8, 4, 0))
    for x, y, h in ((X0 + 7.465, 7.635, 7.465), (X1 - 7.465, 7.635, 7.465), (AX, YQ + PH, PH), (AX, YD - PH, PH)):                                            # knobs where the hips meet the ridge
        with b.at(x, y, step(h)) as p: p.revolve(Profile(.16, -.05).to(.125, .05).to(.075, .11).to(0, .13), TI, n=(8, 4, 0), tint=TT - 20, lod=MID)
    return r


def downpipes(b, w):
    """Square bronze pipes with sleeves; they come out of the hollow cornice and stand in the bed."""
    S = Profile(-.062, -.055).to(.062, -.055).to(.062, .055).to(-.062, .055).to(-.062, -.055)
    for i, xs in ((0, (4.5, 20.745)), (4, (34.825, 51.25)), (6, (51.25, 34.825)), (10, (20.745, 4.5))):
        f = w[i]
        for x in xs:
            u = f.u_of(x, 0); g = float(b.ground(*f.point(u, .3)))
            with f.on(u) as p:
                p.sweep([(0, -.155, SOF - .12), (0, -.155, g - .2)], S, BZ, up=(1, 0, 0), lod=MID, caps=False, tol=(0, 0, 0), min_out=(0, 0, 9))
                for z in (12.26, 10.33, 8.5, 6.86, 4.90, 3.05, 1.27): p.box(-.082, .082, -.228, -.03, z - .05, z + .05, BZ, skip="BT", lod=FINE)


def build():
    b = Building("administration", "Administration Building", osm=["way/41109061"], origin=(-90.52, -92.08), angle=124.8, floors=(WF, 2.01, 5.875, 9.39)); b.thrift = "far"; rng = np.random.default_rng(1955)
    w = main_block(b); quad_side(b, w, rng); dowman_side(b, w, rng); steps(b, YQ, 0, rng); steps(b, YD, 180, rng); wells(b, w); ends(b, w); downpipes(b, w); roof(b, w); return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
