"""Administration Building (1955), which closes the south-west end of the Quad. Emory no. 1000, OSM way/41109061.

Frame: x runs to the right (north-west) along the Quad front, y into the building (south-west, toward Dowman Drive), z = world height. Roof from the 2018 lidar; both long
fronts from six photographs of 1956 to 2022 solved together (poses/administration*.json): 1 to 5 cm. The Dowman front is the mirror image of the Quad front."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import numpy as np
from shapely.geometry import LineString, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import polygonize, unary_union
from kit import *
from kit.mesh import earcut2
from quad_bowden import walk
from quad_carlos_hall import face, lip

MA, MV, MW, GR, ST, PW, PG, BZ, BK, CO = "marble_ashlar", "marble_veined", "marble_white", "marble_grey", "stucco_grey", "paint_white", "paint_grey", "bronze_dark", "paint_black", "step_concrete"
X0, X1, Y0, Y1, AX, PH, YQ, YD = -.11, 55.55, .04, 15.05, 27.81, 6.71, -1.74, 16.35        # wall faces, axis, half width of the pavilions and their planes on both sides
EAVE, OV, SOF, SLOPE = 13.05, 1.156, 12.90, np.tan(np.radians(25.9))                       # covering at the eave line, overhang, underside of the eaves
FL, WF = .48, -1.95                                                                        # floor behind the arches, floor of the stair wells
COLS = [8.04 + 2.878 * k for k in range(7)]; ENDS = [7.545 + 2.85 * k for k in range(-2, 3)]  # window columns, from the axis
R0, R1, SPR, ARCS = .97, 1.112, 3.61, (-3.28, 0, 3.28)                                     # entrance arches: opening, outer edge of the archivolt, springing line, axes
ZJ = [.509 + .438 * k for k in range(12)]                                                  # bed joints of the rusticated storey

# ---- mouldings, (out, up)
BASE = Profile().by(.07).by(0, .30).by(-.022).by(0, .022).by(.028).torus(.10, .022).by(-.02).to(0, .44)
STRING = Profile().by(.025).by(0, .025).cyma(.05, .05, True).by(.018).by(0, .045).by(.02).by(0, .02).to(0, .16)
LEDGE = Profile().by(.045).by(0, .045).by(-.020).by(0, .040).by(.024).by(0, .055).to(0, .16)
COVE = Profile().by(.018).torus(.10, .026).by(-.012).by(0, .025).cavetto(.215, .455, 5).to(.247, .60)
CORN = Profile().by(.03).by(0, .03).ovolo(.04, .04, 3).by(.055).by(0, .055).by(.012).cyma(.03, .045, n=3).by(0, .02).to(0, .215)
ARCHIV = Profile(R1 - R0, 0).to(R1 - R0, .030).to(.120, .030).to(.116, .018).to(.092, .016).to(.058, .004).to(.034, .002).to(.030, .012).to(0, .012).to(0, -.012)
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
        r, q = inset(ring, np.where(corner, 0, .003)), inset(ring, np.where(corner, -out, .015)); c = ring.mean(0); s = np.ptp(ring, axis=0); o = cut(rng) - c + rng.uniform(-1, 1, 2) * np.maximum([(1.75 - s[0]) * .42, (.9733 - s[1]) * .42], 0)
        A, B = (np.c_[v[:, 0], np.full(len(v), y), v[:, 1]] for v, y in ((r, 0), (q, -out))); k = np.where(~corner)[0]; j = (k + 1) % len(r); Q = np.stack([A[k], A[j], B[j], B[k]], 1); n = np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1]); V = Q.reshape(-1, 3)
        t = int(np.clip(rng.normal(128 if tint is None else tint, 5), 100, 150)); p.emit(B, earcut2([q]), np.broadcast_to([0, -1.0, 0], B.shape), q + o, MV, t, lod=FINE, uv_done=True)
        p.emit(V, (np.array([[0, 1, 2], [0, 2, 3]])[None] + np.arange(len(k))[:, None, None] * 4).reshape(-1, 3), np.repeat(n, 4, 0), V[:, [0, 2]] + o, MV, 92, lod=FINE, uv_done=True)


def stone(p, rng, x0, x1, y0, y1, z0, z1, mat=MV, **kw):
    """One block with a cut of its own."""
    o = cut(rng) - [.5 * (x1 - x0), .25] - p._uv
    with p.at(x0, y0, z0, uv=o) as q: q.box(0, x1 - x0, 0, y1 - y0, 0, z1 - z0, mat, **kw)


def courses():
    """Stones of the ground storey of one pavilion: x from its axis, heights absolute. Radial joints meet the bed joints in a kink beside every arch."""
    arch = lambda c, r: Polygon(np.r_[[(c - r, 0), (c + r, 0)], np.c_[c + np.cos(np.linspace(0, np.pi, 25)) * r, SPR + np.sin(np.linspace(0, np.pi, 25)) * r]]); key = lambda c: Polygon([(c - .137, 4.5), (c + .137, 4.5), (c + .228, 5.4), (c - .228, 5.4)])
    L = [((-9, z), (9, z)) for k, z in enumerate(ZJ) if k not in (9, 10)]; polar = lambda c, s, a, r: (c + s * np.cos(np.radians(a)) * r, SPR + np.sin(np.radians(a)) * r)
    for k, q, a in ((9, .918, 42.5), (10, .657, 62.8)):
        e = [-9] + [c + s * q for c in ARCS for s in (-1, 1)] + [9]; L += [((u, ZJ[k]), (v, ZJ[k])) for u, v in zip(e[0::2], e[1::2])] + [((c + s * q, ZJ[k]), polar(c, s, a, 1.0)) for c in ARCS for s in (-1, 1)]
    L += [((c + s * .657, ZJ[10]), (c + s * .657, 6)) for c in ARCS for s in (-1, 1)]
    for k in range(11):
        pier = [.69, 1.84] if k % 2 == 0 else [1.26, 2.38] if k == 9 else [1.26]; mid = [-1.64, 1.64] if k % 2 == 0 else [-2.21, -1.185, 1.185, 2.21] if k == 9 else []; L += [((v, ZJ[k]), (v, ZJ[k + 1])) for v in [s * (6.81 - q) for q in pier for s in (-1, 1)] + mid]
    region = box(-PH, ZJ[0], PH, ZJ[11]).difference(unary_union([arch(c, R1) for c in ARCS] + [key(c) for c in ARCS])); out = []
    for q in polygonize(unary_union([region.boundary] + [LineString(v) for v in L])):
        if q.area > .002 and region.contains(q.representative_point()): r = np.array(orient(q.simplify(1e-6)).exterior.coords)[:-1]; m = np.abs(r[:, 0]) > PH - 1e-6; out.append((r, m & np.roll(m, -1)))
    foot = [(-PH, -2.3, -4.4), (4.4, -2.3, PH), (-2.16, .44, -1.12), (1.12, .44, 2.16)]; return out + [(np.array([(a, z), (c, z), (c, ZJ[0]), (a, ZJ[0])]), np.array([False, c > PH - .01, False, a < .01 - PH])) for a, z, c in foot]


def cheek(L, near):
    """The same courses on the narrow side of a pavilion; the corner of the building lies at u = 0 (near) or u = L."""
    out = []
    for k, (a, c) in enumerate(zip([-2.3] + ZJ[:-1], ZJ)):
        d = L if k == 0 else (.62 if k % 2 else 1.15) if L > 1.5 else (.70 if k % 2 else L); x = sorted({0.0, L, d if near else L - d})
        out += [(np.array([(u, a), (v, a), (v, c), (u, c)]), np.array([False, not near and v > L - 1e-6, False, near and u < 1e-6])) for u, v in zip(x, x[1:])]
    return out


# ================================================================ windows, screens, lanterns, banners
class Tall(Sash):
    """Six panes over six and a low strip of three that disappears behind the ledge."""
    def __init__(self): super().__init__(3, 2, [.211, .613], split=.465, foot=.0)
    def bars(self, w, h, c): return 2 * (w + h) * self.stile + w * self.rail + c.muntin * (h * 2 + w * 3)


class Screen(Window):
    """Painted metal screen of an entrance: x from the middle, heights from the floor. units: (left, right, hinge) with hinge "" for a fixed light; over: lights above the bar."""
    ROWS, BAR, TOP = ((.26, .98), (1.21, 2.01)), 2.16, 3.07
    def __init__(self, w, h, units, over, pull=(), **kw): super().__init__(w, h, depth=0.0, mat=PG, reveal=PG, **kw); self.units, self.over, self.pull = units, over, pull
    def inset2(self): return .3
    def fill(self, p, mat):
        m, g, a = self.mat, "glass_window", self.w / 2; G = [(x0 + s, x1 - s, z0, z1) for x0, x1, k in self.units for s in ((.112 if k else .012),) for z0, z1 in self.ROWS] + [(x0, x1, self.BAR, self.TOP) for x0, x1 in self.over]
        face(p, box(-a, 0, a, self.h).difference(unary_union([box(x0, z0, x1, z1) for x0, x1, z0, z1 in G])), 0, m); p.quad((-a, .05, 0), (a, .05, 0), (a, .05, self.h), (-a, .05, self.h), m, lod=(1,))
        for k, (x0, x1, z0, z1) in enumerate(G): lip(p, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 0, .03, m); p.pane([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], .03, g, k=k * 2.3); p.quad((x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1), g, lod=(1,))
        for x0, x1, k in self.units:
            if not k: continue
            for x, z0, z1, w in ((x0 - .004, .05, 2.09, .008), (x1 - .004, .05, 2.09, .008)): p.quad((x, -.0015, z0), (x + w, -.0015, z0), (x + w, -.0015, z1), (x, -.0015, z1), "sign_dark", lod=FINE)
            p.quad((x0, -.0015, 2.09), (x1, -.0015, 2.09), (x1, -.0015, 2.10), (x0, -.0015, 2.10), "sign_dark", lod=FINE); h = x0 if k == "l" else x1
            for z in (.24, 1.02, 1.80): p.box(h - .012, h + .012, -.018, 0, z, z + .11, "aluminium", skip="B", lod=FINE)
            if self.pull and (x0, x1) in self.pull: h = x1 - .06 if k == "l" else x0 + .06; p.pipe([(h, 0, .96), (h, -.045, .985), (h, -.055, 1.09), (h, -.045, 1.195), (h, 0, 1.22)], .011, BZ, n=(6,), caps=False, lod=FINE); p.disc(h, 0, .84, .026, .012, "aluminium", 10)
        u = [q for q in self.units if q[2]]; p.box(u[0][0], u[-1][1], -.02, .02, 0, .05, BZ, skip="BD", lod=FINE)
        for q, r in zip(u[0::2], u[1::2]): p.mark("door", (q[0] + r[1]) / 2, 0, 0, w=round(r[1] - q[0], 2), glass=True, button=False, reader=False, h=2.1)
        x0, x1, z0, z1 = self.cell(2); p.quad((x0, 0, z0), (x1, 0, z0), (x1, 0, 2.9), (x0, 0, 2.9), g, lod=FAR)


def lantern():
    """Black bronze lantern of the entrance: six frosted panes between thin columns, a skirt of claws, a gallery and nine long curved spikes. Origin: middle of the wall plate."""
    q = Part(); hexa = lambda prof, mat=BK, lod=MID, n=(6, 6, 0): q.revolve(prof, mat, n=n, lod=lod, tol=(0, .02, .1)); y = -.30
    q.disc(0, 0, 0, .175, .022, BK, 20, r1=.165); q.disc(0, -.022, 0, .135, .030, BK, 16, r1=.10); q.disc(0, -.052, 0, .07, .03, BK, 12, r1=.045); q.disc(0, 0, 0, .175, .06, BK, 8, lod=(1,))
    q.pipe([(0, -.05, .0), (0, -.15, -.035), (0, -.245, .02), (0, y, .13), (0, y, .22)], .046, BK, n=(8, 4, 0))
    for k in range(5): t = k / 4; q.box(-.062, .062, y + .02 + .17 * t, y + .10 + .13 * t, .15 - .10 * t - .02 * t * t, .185 - .11 * t, BK, lod=FINE, bevel=0)      # scales on the arm
    with q.at(0, y, 0) as p:
        hexa(Profile(.04, .15).to(.075, .185).to(.13, .215).to(.165, .245).to(.165, .262).to(.13, .27)); a = np.radians(np.arange(6) * 60 + 30); c, s = np.cos(a), np.sin(a); hexa(Profile(.128, .262).to(.128, .775), "glass_frosted")
        for x, z in zip(c, s): p.pipe([(x * .163, z * .163, .25), (x * .163, z * .163, .79)], .0135, BK, n=(6, 3, 0), caps=False)
        for z0, z1 in ((.262, .315), (.715, .775)):
            for i in range(6): u, v = np.array([c[i], s[i]]) * .150, np.array([c[(i + 1) % 6], s[(i + 1) % 6]]) * .150; p.poly([(*u, z0), (*v, z0), (*(v + (u - v) * (.0 if z0 > .5 else .28)), z1), (*(u + (v - u) * (.0 if z0 > .5 else .28)), z1)], BK, lod=FINE)
        hexa(Profile(.150, .765).to(.178, .782).to(.178, .806).to(.158, .818).to(.158, .868).to(.186, .884).to(.186, .912).to(.10, .915)); T = []
        for i in range(18): a = i * np.pi / 9; d, e = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]) * .026; T += [(*(d * .178 - e), .912), (*(d * .178 + e), .912), (*(d * .200), .985)]; T += [(*(d * .155 + e), .258), (*(d * .155 - e), .258), (*(d * .185), .185)]
        T = np.array(T); f = np.arange(len(T)).reshape(-1, 3); p.tris(T, np.r_[f, f[:, ::-1]], BK, lod=FINE)                                                      # cresting above, claws below
        for i, (h, o) in enumerate(((1.30, .27), (1.27, .29), (1.22, .29), (1.25, .28), (1.37, .22), (1.44, .16), (1.37, .22), (1.25, .28), (1.27, .29))):
            a = np.radians(-90 + 40 * i); d, e = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); t = np.linspace(0, 1, 5); R = .145 + (o - .145) * t ** 1.8; H = .90 + (h - .90) * t; W = .021 * (1 - t) + .001
            p.loft([np.array([[*(d * (r + w) ), z], [*(d * (r - w * .4) + e * w), z], [*(d * (r - w * .4) - e * w), z]]) for r, z, w in zip(R, H, W)], BK, caps=False, smooth_u=False, lod=FINE); p.loft([np.array([[*(d * (r + w)), z], [*(d * (r - w * .4) + e * w), z], [*(d * (r - w * .4) - e * w), z]]) for r, z, w in zip(R[[0, 2, 4]], H[[0, 2, 4]], W[[0, 0, 4]])], BK, caps=False, smooth_u=False, lod=(1,))
        p.mark("light", 0, 0, .5, light="lantern")
    return q


def banner(p, x0, x1, z0, z1, mat, y, folds, notch=0.0):
    """Cloth gathered at its hidden upper edge, its folds running out toward the foot. notch: height of the cut between the two points of a swallowtail."""
    n = 6 * folds + 1; t = np.linspace(0, 1, n); X = x0 + (x1 - x0) * t; h = np.linspace(0, 1, 8); foot = z0 + notch * (1 - np.abs(2 * t - 1)); P = np.zeros((n, 8, 3)); a = (.004 + .030 * h ** 1.4)
    P[..., 0] = X[:, None]; P[..., 1] = y - a * (1 + np.sin(t * folds * 2 * np.pi + .8)[:, None]) - .012 * np.sin(t * 5 + 1)[:, None]; P[..., 2] = foot[:, None] + (z1 - foot)[:, None] * h; p.grid(P, mat, lod=FINE); p.grid(P[::folds * 3, ::7], mat, lod=(1,))


kw = dict(frame=.08, depth=.14, reveal=MW, mat=PW, use="office"); W = Window(1.17, 2.12, Sash(3, 2, 2), **kw); WB = Window(1.17, 2.02, Sash(3, 2, 2), lod2=False, sill=dict(h=.19, out=.04, ext=.03, mat=MW), **kw)
WP = Window(1.17, 2.28, Tall(), surround=(P.architrave(.21, .06), MV), **kw)


# ================================================================ the building
def main_block(b):
    a, c = AX - PH, AX + PH; w = b.walls([(X0, Y0), (a, Y0), (a, YQ), (c, YQ), (c, Y0), (X1, Y0), (X1, Y1), (c, Y1), (c, YD), (a, YD), (a, Y1), (X0, Y1)], z1=SOF, z0=-2.35, mat=MA, name="main"); wing = [0, 4, 5, 6, 10, 11]
    w.zone(-9, 1.34, ST); w.zone(5.24, 5.63, MA, 112)
    for i in (1, 2, 3, 7, 8, 9): w[i].zone(-9, 5.33, MV); w[i].zone(5.33, 5.66, MA); w[i].zone(5.66, 5.83, MA, 112)
    for i, s in ((0, -1), (4, 1), (6, 1), (10, -1)):
        f = w[i]; us = sorted(f.u_of(AX + s * q, 0) for q in COLS); wells = [f.u_of(AX + s * COLS[3], 0)] if i in (0, 4) else []
        for z in (2.72, 6.65, 10.15): f.row(W, z, us, rooms=2)
        f.row(WB, -.68, [u for u in us if not wells or abs(u - wells[0]) > .1], rooms=2)
    for i in (5, 11):
        f = w[i]; us = sorted(f.u_of(0, y) for y in ENDS)
        for z in (2.72, 6.65, 10.15): f.row(W, z, us)
        f.row(WB, -.68, us, skip=(2,) if i == 11 else ())
    # base course, flat band, ledge and the hollow cornice under the eaves
    w.band(1.34, BASE, MW, sides=wing); w.band(5.24, P.band(.015, .39), MA, sides=wing, tint=112, lod=FINE); w.band(6.48, LEDGE, MW, across=True); w.band(12.30, COVE, GR, tint=112)
    b.note("Administration Building, north-west end: only its top storey is seen on a photograph; the storeys below repeat the south-east end of 1956.")
    b.foot_ok(4, "the basement windows stand just above the ground, photographs tour_8157 and Emory_University_Administration_Building.jpg", x=AX, y=7.5, r=40)
    return w


def pavilion(b, f, rng):
    """One of the two middle parts: rusticated storey with three arches, name, blind balustrades, framed windows. The same on both sides."""
    m = f.L / 2; bal = Part(); bal.revolve(BAL, MW, n=(9, 5, 0), arc=(180, 360), lod=MID); lamp = lantern()
    for s in (-3.333, 0, 3.333):
        f.put(WP, m + s, 6.52); f.put(W, m + s, 10.17); f.put(Panel(1.18, .64, MW, .17, reveal=MW, lod2=False), m + s, 5.86)
    with f.on(m) as p:
        slabs(p, courses(), rng)
        for c in ARCS:                                                                                                                                      # keystones: three flutes that roll in at the foot
            U = np.array([-1, -1, -.90, -.84, -.70, -.50, -.36, -.30, -.16, 0, .16, .30, .36, .50, .70, .84, .90, 1, 1]); D = np.array([1.0, 0, 0, .10, .22, .22, .10, 0, .08, .10, .08, 0, .10, .22, .22, .10, 0, 0, 1.0]); Z = np.array([4.585, 4.60, 4.635, 4.68, 4.715, 4.76, 4.90, 5.10, 5.30]); O = np.array([.035, .085, .125, .125, .095, .085, .092, .105, .118]); G = np.zeros((len(U), len(Z), 3))
            G[..., 0] = c + U[:, None] * np.interp(Z, [4.6, 5.3], [.140, .2225])[None]; G[..., 1] = np.where(D[:, None] == 1, 0, -O[None] + D[:, None] * .10); G[..., 2] = Z; p.grid(G, MW, sharp_u=[1, 2, 7, 11, 16, 17], lod=FINE); p.grid(G[[0, 1, 17, 18]][:, [0, 2, 8]], MW, sharp_u=[1, 2], lod=(1,)); p.quad(G[1, -1], G[17, -1], G[18, -1], G[0, -1], MW, lod=MID)
        for q in (-1.64, 1.64): p.put(lamp, q, -.025, 2.985)
        p.letters("ADMINISTRATION", .118, "sign_dark", x=-.02, z=5.350, width=1.87)
        for s in (-3.333, 0, 3.333):
            for k in range(-2, 3): p.put(bal, s + .236 * k, .092, 5.86)
            p.box(s - .795, s + .795, -.032, 0, 9.0, 9.37, MV, skip="B", lod=MID)
            if s: p.sweep([(s - .945, 0), (s - .945, -.002), (s + .945, -.002), (s + .945, 0)], CORN, MW, z=9.36, lod=MID); continue
            with p.at(0, 0, 9.36) as q: q.pediment(2.08, .56, MW, profile=CORN.scaled(.95, .62), tympanum=MV)
            for e in (-1, 1): p.box(e * .795, e * .97, -.032, 0, 6.62, 9.37, MV, skip="B", lod=MID); p.put(CONSOLE, e * .885, -.03, 9.36)
        for a in ARCS + (): pass
    # from 60 m the bed joints are thin grey lines
        for z in ZJ[1:]:
            e = [-PH] + [c + t * (np.sqrt(max(R1 ** 2 - max(z - SPR, 0) ** 2, 0))) for c in ARCS for t in (-1, 1)] + [PH] if z < SPR + R1 - .05 else [-PH, PH]
            for u, v in zip(e[0::2], e[1::2]): p.quad((u, -.012, z - .022), (v, -.012, z - .022), (v, -.012, z + .022), (u, -.012, z + .022), MV, tint=88, lod=(1,))


def _console():
    q = Part(); q.bracket(.17, .15, .72, MW, kind="console"); return q


CONSOLE = _console()


def arches(f, depth, back=None):
    """Three round arches with their moulded frame; back: a plain wall that far behind the front, for the niches on the Quad."""
    m = f.L / 2; op = Void(2 * R0, SPR + R0 - FL, shape="round", depth=depth, reveal=MW, surround=(ARCHIV, MV), segs=(24, 12, 6)); return [f.recess(op, m + c, FL, margin=.45, mat=PG) if back else f.put(op, m + c, FL) for c in ARCS]


def quad_side(b, w, rng):
    """Entrance on the Quad: the door behind the middle arch, banners in the two niches beside it."""
    f = w[2]; pavilion(b, f, rng); R = arches(f, .18, True); H = 4.80 - FL
    for k, r in enumerate(R):
        if k == 1:
            n = r.recess(Void(2.20, H, depth=.50, reveal=PG), r.L / 2 + .03, FL, mat=PG); n.put(Screen(2.20, H, [(-1.10, -.89, ""), (-.76, .12, "l"), (.13, 1.01, "r")], [(-1.09, -.82), (-.72, 1.02)], pull=((.13, 1.01),), use="lobby"), n.L / 2, FL, floor=FL); y0, y1, h = YQ, YQ + .68, .0
        else:
            n = r.recess(Void(2 * R0 + .06, H, passage=False, depth=.72, reveal=PG), r.L / 2, FL, mat=PG); g = k == 0
            with n.on(n.L / 2) as p:
                p.box(-R0 - .03, R0 + .03, -.02, 0, FL, FL + .15, MW, skip="BDLR", lod=FINE); x = (lambda v: v - AX - ARCS[k]); y1 = YQ + .90
                a, c, z, e, d, t, o = (23.73, 25.52, .80, 24.30, 24.95, .51, .27) if g else (30.27, 32.09, .79, 30.83, 31.53, .50, .26); banner(p, x(a), x(c), z, 4.74, "cloth_blue" if g else "cloth_gold", -.005, 7); banner(p, x(e), x(d), t, 4.76, "cloth_gold" if g else "cloth_blue", -.085, 3, o)
        x = AX + ARCS[k]; q = 1.13 if k == 1 else 1.0; yb = YQ + (.68 if k == 1 else .90); b.quad((x - q, YQ - .01, FL + .004), (x + q, YQ - .01, FL + .004), (x + q, yb, FL + .004), (x - q, yb, FL + .004), MV, lod=MID); b.collide_quad((x - q, YQ, FL), (x + q, YQ, FL), (x + q, yb, FL), (x - q, yb, FL))
        for s in (-1, 1): e = [(x + s * R0, YQ, 0), (x + s * R0, yb, 0), (x + s * R0, yb, 4), (x + s * R0, YQ, 4)]; b.collide_quad(*(e if s < 0 else e[::-1]))
    with b.at(AX + .1, YQ + .45, 4.79) as p: p.mark("light", 0, 0, 0, d=(0, 0, -1), light="canopy")


def dowman_side(b, w, rng):
    """Entrance on Dowman Drive: the arches open into a shallow porch with a wide glazed screen."""
    f = w[8]; pavilion(b, f, rng); arches(f, .33); x0, x1, y0, y1, h = 23.56, 32.06, 14.80, YD - .33, 4.72; r = b.walls([(x1, y1), (x1, y0), (x0, y0), (x0, y1)], z1=h, z0=FL - .1, mat=PG, closed=False, shadow=False, name="porch"); n = r[1]; u = lambda x: x1 - x
    J = [25.50, 26.45, 27.40, 28.37, 29.30]; c = u((J[0] + J[-1]) / 2); v = [u(x) - c for x in J[::-1]]; n.put(Screen(3.90, h - FL - .3, [(v[0] + .02, v[1] - .004, "l"), (v[1] + .004, v[2] - .02, "r"), (v[2] + .02, v[3] - .004, "l"), (v[3] + .004, v[4] - .02, "r")], [(v[k] + .05, v[k + 1] - .05) for k in range(4)], pull=((v[0] + .02, v[1] - .004), (v[2] + .02, v[3] - .004)), use="lobby"), c, FL, floor=FL)
    b.quad((x0, y0, FL + .003), (x1, y0, FL + .003), (x1, YD + .01, FL + .003), (x0, YD + .01, FL + .003), "limestone_plain", lod=MID); b.quad((x0, y1, h), (x1, y1, h), (x1, y0, h), (x0, y0, h), "paint_white", lod=MID); b.collide_quad((x0, y0, FL), (x1, y0, FL), (x1, YD, FL), (x0, YD, FL))
    hole = lambda c: Polygon(np.r_[[(c - R0, FL), (c + R0, FL)], np.c_[c + np.cos(np.linspace(0, np.pi, 25)) * R0, SPR + np.sin(np.linspace(0, np.pi, 25)) * R0]])
    with b.at(AX, y1, 0) as p: face(p, box(x0 - AX, FL, x1 - AX, h).difference(unary_union([hole(c) for c in ARCS])), 0, PG, lod=MID)                                  # its front wall seen from inside
    for s in (-1, 1):
        for c in ARCS: x = AX + c + s * R0; e = [(x, YD, 0), (x, y1, 0), (x, y1, 4), (x, YD, 4)]; b.collide_quad(*(e if s > 0 else e[::-1]))
    for x in (25.1, 30.5):
        with b.at(x, 15.4, h) as p: p.box(-.17, .17, -.17, .17, -.09, 0, "lamp_glow", skip="T", lod=FINE); p.mark("light", 0, 0, -.1, d=(0, 0, -1), light="canopy")
    # flagpoles at both sides, the flag on the north-western one
    for x in (22.60, 33.10):
        b.pipe([(x, YD + .10, 3.67), (x, YD + 3.58, 7.30)], .036, PW, n=(8, 4, 0)); b.pipe([(x, YD + .0, 3.55), (x, YD + .36, 3.95)], .062, BZ, n=(8, 4, 0)); b.box(x - .09, x + .09, YD, YD + .07, 3.42, 3.86, BZ, lod=MID); b.pipe([(x, YD + 3.58, 7.30), (x, YD + 3.72, 7.45)], .012, BZ, n=(5, 0, 0)); b.pipe([(x, YD + 3.70, 7.42), (x, YD + 3.80, 7.52)], .05, "bronze_ochre", n=(8, 0, 0))
    flag(b, (33.10, YD + 3.50, 7.18), (33.10, YD + 2.55, 6.05))
    b.note("Administration Building, porch on Dowman Drive: walls, screen and floor from one photograph of 2011 in deep shade; ceiling height, lamps and the paving of the floor are guesses.")


def flag(b, A, B):
    """The flag of the United States hanging without wind: hoist from A down to B, thirteen stripes gathered in folds."""
    A, B = np.array(A), np.array(B); t = np.linspace(0, 1, 9); L = 2.40
    def at(s, t): f = 1 - .62 * t ** .8; w = np.array([.17, .0, 0]) * np.sin(s * 11 + t * 1.5) * (.35 + .65 * t) + np.array([0, .10, 0]) * np.cos(s * 9 + 1) * t; return A + (B - A) * (s * f + .10 * t) + np.array([0, 0, -L * t]) * (1 - .10 * s) + w
    for k in range(13):
        lo, hi = k / 13, (k + 1) / 13; S = np.linspace(lo, hi, 3)
        for t0, t1, m in ([(0, .4, "cloth_blue"), (.4, 1, None)] if k < 7 else [(0, 1, None)]):
            T = np.linspace(t0, t1, 3 if t1 - t0 < .5 else 6); G = np.array([[at(s, q) for q in T] for s in S]); m = m or ("cloth_red" if k % 2 == 0 else "cloth_white"); b.grid(G, m, lod=FINE); b.grid(G[::-1], m, lod=FINE); H = G[[0, 2]][:, [0, -1]]; b.grid(H, m, lod=(1,)); b.grid(H[::-1], m, lod=(1,))
    for i in range(9):
        for j in range(6 if i % 2 == 0 else 5):
            s, q = (i + 1) / 10 * 7 / 13, (j + (.5 if i % 2 == 0 else 1)) / 6 * .4; c = at(s, q); u, v = at(s + .012, q) - at(s - .012, q), at(s, q + .009) - at(s, q - .009); n = np.cross(u, v); n = n / np.linalg.norm(n) * .004
            for e in (1, -1): R = [c + n * e + (-u - v) * .7, c + n * e + (u - v) * .7, c + n * e + (u + v) * .7, c + n * e + (-u + v) * .7]; b.quad(*(R if e > 0 else R[::-1]), "cloth_white", lod=FINE)


def steps(b, y, rot, rng):
    """Seven marble risers between two blocks; the lowest two steps run out in front of them. Black handrails in line with the middle arch."""
    with b.at(AX, y, 0, rot=rot) as p:
        g = min(float(b.ground(*(p.to_part([x, -3.9, 0])[:2]))) for x in (-4, 0, 4)); r, d = .15, .28
        with p.at(0, 0, FL) as q: q.steps(8.6, 7, r, d, MV, below=.4, lod=COARSE, nosing=0)
        for k in range(7):
            a = 4.30 if k < 5 else 4.60 if k == 5 else 4.90; top = FL - r * k; lo = top - r - (.02 if k < 6 else .45); n = 6 if k < 6 else 7; X = np.linspace(-a, a, n + 1); X[1:-1] += rng.uniform(-.17, .17, n - 1) + (.10 if k % 2 else -.10)
            for u, v in zip(X, X[1:]): stone(p, rng, u, v, -d * k - (.03 if k == 0 else 0), -d * (k - 1) + .01 if k else .02, lo, top, skip="BD" + ("L" if u > -a else "") + ("R" if v < a else ""), lod=FINE, tint=int(rng.normal(112, 6)))
        for s in (-1, 1):
            x0, x1 = min(s * 4.30, s * 5.28), max(s * 4.30, s * 5.28); stone(p, rng, x0, x1, -1.12, .02, -1.3, .335, skip="BDT", lod=FINE, tint=118); stone(p, rng, x0 - .004, x1 + .004, -1.126, .02, .338, .475, skip="BD", lod=FINE, tint=118); p.box(x0, x1, -1.12, 0, -1.3, .475, MV, skip="BD", lod=COARSE, collide=True)
            for e, z, y0, y1 in ((4.60, FL - r * 5, -1.40, -1.12), (4.90, FL - r * 6, -1.68, -1.40)): p.box(min(s * 4.3, s * e), max(s * 4.3, s * e), y0, y1, -1.0, z, MV, skip="BD", lod=(1,))
            x = s * .90; p.pipe([(x, -1.76, .20), (x, -.12, 1.34), (x, -.02, 1.34)], .028, BK, n=(8, 4, 0)); p.disc(x, -.024, 1.34, .05, .012, BK, 10); p.pipe([(x, -1.76, g - .1), (x, -1.76, -.13)], .023, BK, n=(8, 4, 0), caps=False)
            p.pipe([(x, -1.76, -.13), (x, -1.70, -.13), (x, -1.655, -.09), (x, -1.655, .14), (x, -1.70, .19), (x, -1.76, .20), (x, -1.775, .14), (x, -1.775, -.09)], .019, BK, n=(6, 0, 0), closed=True); p.pipe([(x, -1.76, -.13), (x, -1.76, .20)], .02, BK, n=(0, 3, 0), lod=(1,))
            p.collide_quad((x, -1.76, g), (x, 0, FL), (x, 0, 1.34), (x, -1.76, .25)); p.collide_quad((x, 0, FL), (x, -1.76, g), (x, -1.76, .25), (x, 0, 1.34))


def wells(b, w):
    """The two open stairs down to the basement beside the entrance, with their black railings."""
    b.pits = []
    for m in (False, True):
        X = (lambda x: 2 * AX - x) if m else (lambda x: x); f = w[4] if m else w[0]; f.put(Door(1.02, 2.09, leaves=1, leaf=Leaf("gp", (.52,), stile=.11, handle="lever"), mat=PG, frame=.06, depth=.14, reveal=ST, lod2=False, use="office"), f.u_of(X(11.14), Y0), WF)
        with f.on(f.u_of(X(11.14), Y0), .52) as p: p.wall_light("pack")
        g = max(float(b.ground(X(8.6), y)) for y in (-.3, -1.0)) + .012; n = max(3, int(round((g - WF) / .163))); r = (g - WF) / n; s = 8.93; e = s + .285 * (n - 1); top = max(float(b.ground(X(x), -1.7)) for x in (9, 11, 12.6)) + .05; K = dict(tint=120)
        with b.at(2 * AX if m else 0, 0, 0, mirror=m) as p:
            p.box(8.45, s, -1.52, Y0, WF - .2, g, CO, skip="BD", **K)
            for k in range(1, n): p.box(s + .285 * (k - 1), s + .285 * k, -1.30, Y0, WF - .1, g - r * k, CO, skip="FBLD", **K)
            p.quad((e - .1, -1.32, WF), (12.4, -1.32, WF), (12.4, Y0, WF), (e - .1, Y0, WF), CO, tint=110); p.box(s, 12.62, -1.52, -1.30, WF - .25, top, CO, skip="D", **K); p.box(12.35, 12.62, -1.30, Y0, WF - .25, top, CO, skip="DFB", **K)
            with p.at(11.9, -.9, WF + .004) as q: q.area_drain(.3)
            rail = [(9.2, -1.41), (12.48, -1.41), (12.48, Y0)]
            for z in (-.17, -.60): p.pipe([(*q, z) for q in rail], .021, BK, n=(8, 3, 0))
            for x in (9.2, 10.77, 12.34): p.pipe([(x, -1.41, top - .1), (x, -1.41, -.17)], .021, BK, n=(8, 3, 0), caps=False); p.disc(x, -1.41, top + .02, .0, .0, BK) if False else None
            h = lambda x: g - (x - s) / .285 * r + .86; p.pipe([(8.86, Y0 - .02, h(8.95)), (8.86, Y0 - .075, h(8.95)), (e + .15, Y0 - .075, h(e + .1)), (e + .15, Y0 - .02, h(e + .1))], .021, BK, n=(8, 3, 0))
            for x in (9.15, 10.05): p.pipe([(x, Y0, h(x) - .09), (x, Y0 - .075, h(x) - .09), (x, Y0 - .075, h(x))], .009, BK, n=(5, 0, 0), lod=FINE)
            p.collide_quad((s, -1.3, g), (e + .28, -1.3, WF), (e + .28, Y0, WF), (s, Y0, g)); p.collide_quad((e, -1.3, WF), (12.35, -1.3, WF), (12.35, Y0, WF), (e, Y0, WF)); p.collide_quad((8.45, -1.52, g), (s, -1.52, g), (s, Y0, g), (8.45, Y0, g))
            for a, c in (((s, -1.30), (12.35, -1.30)), ((12.35, -1.30), (12.35, Y0))): Q = [(*a, WF), (*c, WF), (*c, -.17), (*a, -.17)]; p.collide_quad(*Q); p.collide_quad(*Q[::-1])
        q = np.array([(X(8.87), -1.38), (X(12.35), -1.38), (X(12.35), .5), (X(8.87), .5)]); b.pits.append(dict(ring=np.round(b.campus(q[::-1] if m else q), 2).tolist(), z=WF - .10, open=True)); walk(b, [(X(7.75), Y0), (X(7.75), -3.7)], 2.0)
    b.note("Administration Building: the stair wells on the Quad front are measured (railings, handrail, head of the door); the doors at their foot and the paving of their floor are guesses.")


def ends(b, w):
    """Service door in the middle of the south-east end, seen on photographs of 1956 and the 1960s."""
    f = w[11]; u = f.u_of(0, 7.545); g = max(float(b.ground(-.5, y)) for y in (6.7, 7.5, 8.4)) + .02; f.put(Door(1.90, .95 - g, leaves=2, leaf=Leaf("p", (), handle="lever"), mat=PG, frame=.07, depth=.14, reveal=ST, kind="service", use="office"), u, g)
    b.box(-1.7, X0 + .02, 6.35, 8.75, g - .4, g, CO, skip="D", collide=True)
    with f.on(u + .8 + .45, 1.12) as p: p.wall_light("flood")
    b.note("Administration Building, south-east end: storeys, windows and the wide service door from photographs of 1956 and the 1960s; the two basement windows left of the door and its leaves are guesses.")


def roof(b, w):
    r = b.roof(walls=w, overhang=OV, z=EAVE, pitch=25.9); r.eaves(w, drop=EAVE - SOF, slope=False, mat="wood_soffit", fascia=Profile(-.05, -.19).to(-.004, -.19).to(-.004, -.045).to(-.05, -.045), fascia_mat=BZ); ring = np.array([f.a for f in w])
    b.sweep(offset_ring(ring, OV), Profile(-.05, -.215).to(.014, -.215).to(.014, -.185).to(-.004, -.180), "aluminium", z=EAVE, closed=True, lod=FINE); q = offset_ring(ring, OV - .66); z = EAVE + .66 * SLOPE
    for k in range(12):                                                                                                                                     # second gutter: a metal board on the slope, every side by itself
        a, c = q[k], q[(k + 1) % 12]; d = (c - a) / np.linalg.norm(c - a); t = lambda i: .10 if i not in (1, 4, 7, 10) else -.02; b.sweep([a + d * t(k), c - d * t((k + 1) % 12)], Profile(0, -.06).to(0, .25).to(-.025, .25).to(-.025, .13).to(-.30, .13), "zinc_panel", z=z, lod=MID)
    v = Part(); n = 10; t = np.linspace(0, np.pi, n + 1); o = np.r_[[(.5, 0)], np.c_[np.cos(t) * .5, .30 + np.sin(t) * .5], [(-.5, 0)]]; G = lambda k, y0, dz: np.c_[o[:, 0] * k, np.where(y0 is None, np.maximum(o[:, 1] + dz, 0) / SLOPE, y0), o[:, 1] + dz]
    v.grid(np.stack([G(1, -.10, 0)[::-1], G(1, None, 0)[::-1]], 1)[::-1], BZ, lod=MID); v.grid(np.stack([G(.95, -.10, -.025), G(1, -.10, 0)], 1), BZ, lod=FINE); v.poly(np.c_[o[:, 0] * .97, np.full(len(o), .02), o[:, 1] - .02], "louver", lod=MID); v.box(-.55, .55, -.14, .02, -.06, .02, BZ, lod=FINE)
    for z in np.arange(.08, .74, .11): h = .97 * (np.sqrt(max(.25 - max(z - .3, 0) ** 2, 0)) if z > .3 else .5); v.quad((-h, -.07, z), (h, -.07, z), (h, .01, z + .07), (-h, .01, z + .07), BZ, lod=FINE)
    for x in (10.95, 19.45, 36.15, 44.65):
        for y, a in ((1.22, 0), (13.87, 180)): b.put(v, x, y, r.height(x, y), a, lod=MID)
    return r


def downpipes(b, w):
    """Square bronze pipes with sleeves; they come out of the hollow cornice and stand in the bed."""
    S = Profile(-.062, -.055).to(.062, -.055).to(.062, .055).to(-.062, .055).to(-.062, -.055)
    for i, xs in ((0, (4.3, 20.70)), (4, (34.92, 51.5)), (6, (51.5, 34.92)), (10, (20.70, 4.3))):
        f = w[i]
        for x in xs:
            u = f.u_of(x, 0); g = float(b.ground(*f.point(u, .3)))
            with f.on(u) as p:
                p.sweep([(0, -.30, SOF), (0, -.30, 12.72), (0, -.155, 12.30), (0, -.155, g - .2)], S, BZ, up=(1, 0, 0), lod=MID, caps=False, tol=(0, 0, 0), min_out=(0, 0, 9))
                for z in (12.1, 10.25, 8.4, 6.75, 4.77, 2.9, 1.1): p.box(-.082, .082, -.228, -.082, z - .05, z + .05, BZ, skip="B", lod=FINE); p.box(-.03, .03, -.09, 0, z - .02, z + .02, BZ, skip="FB", lod=FINE)


def build():
    b = Building("administration", "Administration Building", osm=["way/41109061"], origin=(-90.52, -92.08), angle=124.8, floors=(WF, 1.85, 5.75, 9.30)); b._uv = np.array([0., -.071]); rng = np.random.default_rng(1955)
    w = main_block(b); quad_side(b, w, rng); dowman_side(b, w, rng); steps(b, YQ, 0, rng); steps(b, YD, 180, rng); wells(b, w); ends(b, w); downpipes(b, w); roof(b, w); return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
