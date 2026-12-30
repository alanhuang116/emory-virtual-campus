"""Glenn Memorial Church (Hentz, Adler & Shutze, 1931). Emory no. 1470, OSM way/51294626. The Church School behind it is its own script (centre_glenn_school.py).

Frame: x runs to the right (south) along the portico front, y into the building (east), z = world height; portico, tower and nave are symmetrical about x = 0.
Plan of the roof from the 2018 lidar; everything else from eight bundle-adjusted photographs of 1931 to 2015 (poses/glenn-memorial*.json), good to 1-4 cm on the front,
the south and the north side, about 5 cm at the back and on the steeple."""
import copy, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from kit import *
from kit.classical import spiral
from kit.mesh import unit
from kit.openings import Light

WL, WS = "stucco_smooth", "stucco_smooth"                  # plaster of the nave and the columns, of the tower
SU, TR, BF, GS = "stucco_ivory", "cast_stone", "terracotta_cream", "stucco_taupe"       # frames of the windows, entablatures, ashlar, weathered stone of the steeple
CP, CN = "cast_stone", "cast_stone_tan"                   # capitals of the portico, of the nave
ST, SL, CU, BK, IN = "step_concrete", "roof_slate", "roof_copper", "sign_dark", "stucco_tan"                 # steps, slates, patina, doors of the tower, inside of the open storeys
WT, BT, ET, CT, GT = 137, 122, 8, 60, 40                # tints: plaster, ashlar, entablatures, capitals, steeple stone
X, YF, YR, D, FL = 12.70, -20.04, 20.02, .14, -.22        # wall faces of the nave, projection of its pilasters, floor of the portico
TOP = 7.765                                               # top of all capitals
SIDE = (-19.48, -18.18, -13.10, -8.757, -4.41, -.07, 4.27, 8.617, 12.96, 18.04, 19.34)   # pilasters of the long sides
BAYS = (-10.93, -6.585, -2.24, 2.10, 6.445)               # their tall windows; the seventh upper window is at 10.79
TY = -23.70                                               # middle of the tower
ZJ = (.80, 1.271, 1.741, 2.212, 2.682, 3.147, 3.606, 4.071, 4.535, 5.0, 5.471, 5.941, 6.407, 6.874, 7.34, 7.80)          # joints of the tower foot

# ---- mouldings, (out, up)
PBASE = Profile(0, -.20).to(.105, -.20).to(.105, -.033).to(.08, -.033).torus(.13, .04, 1).to(.05, .13).torus(.095, .02, 1).to(.03, .245).to(0, .262)
ENT = Profile(-D, 0).to(0, 0).to(0, .175).to(.025, .18).to(.025, .36).cyma(.045, .07, True, 1).to(.09, .43).to(.09, .475).to(0, .49).to(0, .95).cyma(.09, .11, True, 1).to(.12, 1.06).to(.12, 1.275).to(.43, 1.275).to(.44, 1.265).to(.44, 1.36).to(.46, 1.375).to(-D, 1.39)       # the last point closes it: without it the kit takes the wrong side for the stone
CROWN = Profile(0, 9.115).to(.44, 9.115).cyma(.19, .085, n=3).to(.66, 9.205).to(.66, 9.235).to(-.05, 9.25)        # gutter side
RAKE = Profile(0, 0).cyma(.10, .12, True, 3).to(.12, .12).to(.12, .295).to(.41, .295).to(.42, .285).to(.42, .385).to(0, .385)
RCROWN = Profile(.2, .385).to(.43, .385).to(.43, .40).cyma(.14, .165, n=4).to(.58, .57).to(.58, .62).to(.2, .62)
PENT = Profile(0, 7.765).to(0, 7.92).to(.025, 7.925).to(.025, 8.11).cyma(.045, .06, True, 2).to(.09, 8.175).to(.09, 8.22).to(0, 8.235).to(0, 8.67).cyma(.09, .11, True, 2).to(.12, 8.785).to(.12, 8.945).to(.42, 8.945).to(.43, 8.935).to(.43, 9.03).to(.45, 9.045).to(-.05, 9.06)
PCROWN = Profile(.45, 9.045).cyma(.16, .16, n=3).to(.62, 9.21).to(.62, 9.27).to(-.05, 9.30)       # its crown, dark with age
DADO = Profile(0, -.26).to(.075, -.26).to(.075, .60).cyma(.035, .05, True, 1).to(.12, .655).to(.12, .735).to(.03, .80).to(0, .80)
HOOD = Profile(0, 3.80).cyma(.09, .075, True, 1).to(.12, 3.88).to(.12, 3.93).to(.27, 3.92).to(.27, 4.045).cyma(.12, .125, n=1).to(.40, 4.18).to(.40, 4.215).to(0, 4.25)
SURR = Profile(.165, 0).to(.165, .03).to(0, .03)          # plain frame of the upper windows

def vent(r, blades):
    """Round louvred vent with a moulded stone ring; behind the blades it is dark: the plate there is wider than the hole, so that nobody looks past its edge into the hollow tower."""
    c = lambda p: p.poly([(np.cos(q) * (r + .40), .30, r + np.sin(q) * (r + .40)) for q in np.linspace(0, 2 * np.pi, 13)[:-1]], "shadow_void", lod=FINE)
    return Window(2 * r, 2 * r, Louver(2 * r / blades, "metal_taupe_light", .11), shape="circle", frame=.03, depth=.17, segs=(7, 4, 3), mat="metal_taupe_light", extra=c, use="hall", surround=(Profile(1.11 - r, 0).to(1.11 - r, .05).to(.24, .085).to(.10, .09).to(0, .09), TR))


# ------------------------------------------------------------------------------------------------ joinery
class ArchedSolid(Solid):
    """Closed wooden panel in the head of a door."""
    def arched(self, p, reg, y, c):
        for q, d, l in ((reg, .0, FINE), (reg.buffer(-.06), .012, FINE), (reg, -.03, (1,))): r = np.array(q.exterior.coords)[:-1]; r = r if q.exterior.is_ccw else r[::-1]; p.poly(np.c_[r[:, 0], np.full(len(r), y + (.0 if d == .012 else .012 if l == FINE else d)), r[:, 1]], c.mat, lod=l)


LEAF = (.131, .392, .53, .81)                             # five panels of the leaves: low, tall, low, tall, low


BAR = "paint_white"


def grid(p, X, Z, xs, zs, y, m, t=.034):
    """Glazing bars as flat strips for the middle stage, a little wider than they are, so that the panes do not vanish at 60 m."""
    for x in xs: p.quad((x - t / 2, y, Z[0]), (x + t / 2, y, Z[0]), (x + t / 2, y, Z[1]), (x - t / 2, y, Z[1]), m, lod=(1,))
    for z in zs: p.quad((X[0], y - .002, z - t / 2), (X[1], y - .002, z - t / 2), (X[1], y - .002, z + t / 2), (X[0], y - .002, z + t / 2), m, lod=(1,))


class Panes(Sash):
    """Double-hung sash that keeps its bars in the middle stage."""
    def inset(self, w, h, c): return self.stile
    def rails(self, z0, z1): return []
    def coarse(self, p, x0, x1, z0, z1, y, c):
        super().coarse(p, x0, x1, z0, z1, y, c); zm = (z0 + z1) / 2; k = self.cols; grid(p, (x0, x1), (z0, z1), np.linspace(x0, x1, k + 1)[1:-1], [z0 + (zm - z0) * j / self.bottom for j in range(1, self.bottom)] + [zm + (z1 - zm) * j / self.top for j in range(1, self.top)], y - .012, c.mat); grid(p, (x0, x1), (z0, z1), [], [zm], y - .014, c.mat, .06)


class High(Window):
    """Window of the upper row, 7 to 9 m above the ground: its glazing bars are drawn flat."""
    def part(self, mat, tint=128, flat=False, arris=0.0): return super().part(mat, tint, True, arris)


class Painted(Light):
    """Leaves in another colour than their frame, with two round brass knobs beside the meeting line."""
    def __init__(self, inner): self.inner = inner
    def bars(self, w, h, c): return self.inner.bars(w, h, c)
    def _dark(self, c): q = copy.copy(c); q.mat = BK; return q
    def fine(self, p, x0, x1, z0, z1, y, c):
        self.inner.fine(p, x0, x1, z0, z1, y, self._dark(c)); m = (x0 + x1) / 2
        for s in (-1, 1):
            with p.at(m + s * .062, y, 1.07, tilt=(90, 0), lod=FINE) as q: q.revolve(Profile(.026, 0).to(.011, .012).to(.012, .034).to(.029, .054).to(0, .074), "bronze_ochre", n=(8, 0, 0), caps=False)
    def coarse(self, p, x0, x1, z0, z1, y, c): p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), BK, lod=(1,))


class TowerDoor(Door):
    def _far_mat(self): return BK


class Traceried(Window):
    """Tall window of the nave: double-hung, five panes wide; in the round head the bars run on as crossing arcs of the same radius as the arch."""
    eased = False
    def _cells(self): return [(-.70, .70)], [(.08, 2.9)]
    def fill(self, p, mat):
        y, m, R, zs, T = self.depth, self.mat, .705, self.spring, .024; a = self.w / 2; xs = np.linspace(-.68, .68, 6)
        for s in (-1, 1): p.mbar(s * (a - .025), 0, s * (a - .025), zs, .05, y, y + .10, m)
        t = np.linspace(0, np.pi, 13); G = lambda q, d: np.c_[np.cos(t) * q, np.full(13, d), zs + np.sin(t) * q]; p.grid(np.stack([G(a, y), G(a - .05, y)], 1), m, lod=FINE); p.mbar(-a, .02, a, .02, .04, y + .001, y + .10, m)
        lo, up = y + .055, y + .02; zl, zu = (.10, .46, .82, 1.187, 1.537), (1.572, 1.92, 2.287, 2.647)                     # lower and upper sash
        p.frame(-.72, .72, .04, 1.572, (.04, .04, .06, .035), lo, lo + .025, m, lod=FINE); p.mbar(-.72, 1.555, .72, 1.555, .05, up, lo + .02, m)
        for x in xs[1:-1]: p.mbar(x, .10, x, 1.537, T, lo + .006, lo + .025, m); p.mbar(x, 1.58, x, zs, T, up + .006, up + .025, m)
        for z in zl[1:-1]: p.mbar(-.68, z, .68, z, T, lo + .007, lo + .025, m)
        for z in zu[1:]: p.mbar(-.68, z, .68, z, T, up + .007, up + .025, m)
        for s in (-1, 1): p.mbar(s * .70, 1.572, s * .70, zs, .04, up, up + .025, m)
        p.marc(0, zs, .70, .04, 0, 180, up, up, m, 12)
        for x in xs[1:-1]:
            for s in (-1, 1): c = x + s * R; e = np.degrees(np.arccos(-s * c / (2 * R))); p.marc(c, zs, R, T, e if s > 0 else 0, 180 if s > 0 else 180 - e, up + .012 + .001 * s, up + .012 + .001 * s, m, max(2, int(round((180 - e) / 20)))) if abs(c) < 2 * R - .05 else None
        # the head pane reaches far behind the frame: whoever looks up steeply past the bar above must still meet glass
        p.panes(xs, zl, lo + .025, self.glass); p.panes(xs, zu, up + .025, self.glass); p.pane(np.r_[[(.68, zu[-1])], np.c_[np.cos(np.linspace(0, np.pi, 13)) * .765, zs + np.sin(np.linspace(0, np.pi, 13)) * .765], [(-.68, zu[-1])]], up + .025, self.glass, k=3.3)
        o = self.outline(1); p.poly(np.c_[o[:, 0], np.full(len(o), y + .055), o[:, 1]], m, lod=(1,)); g = lambda q, z: np.c_[q[:, 0], np.full(len(q), y), q[:, 1] + z]; t = np.linspace(0, np.pi, 7)
        p.quad((-.62, y, .12), (.62, y, .12), (.62, y, 1.50), (-.62, y, 1.50), self.glass, lod=(1,)); p.poly(np.r_[[(-.62, y, 1.60), (.62, y, 1.60)], g(np.c_[np.cos(t) * .62, np.sin(t) * .62], zs)], self.glass, lod=(1,))
        grid(p, (-.66, .66), (.10, zs + .02), xs[1:-1], [*zl[1:-1], *zu[1:]], y - .012, m)
        for x in xs[1:-1]:                                                                          # the crossing arcs of the head, two straight pieces each
            for s in (-1, 1):
                c = x + s * R; e = np.degrees(np.arccos(-s * c / (2 * R))) if abs(c) < 2 * R - .05 else None
                if e is None: continue
                q = np.radians(np.linspace(e if s > 0 else 0, 180 if s > 0 else 180 - e, 3)); L = lambda r: np.c_[c + np.cos(q) * r, np.full(3, y - .014), zs + np.sin(q) * r]; p.grid(np.stack([L(R + .015), L(R - .015)], 1), m, lod=(1,))
        x0, x1, z0, z1 = self.cell(2); p.quad((x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1), self.glass, lod=FAR)


def tall_frame(p):
    """Stone frame of the tall windows with its two impost blocks."""
    for n, l in ((12, FINE), (6, (1,))): t = np.linspace(0, np.pi, n + 1); o = np.r_[[(.77, 0)], np.c_[np.cos(t) * .77, 2.684 + np.sin(t) * .77], [(-.77, 0)]]; p.surround(o, Profile(.17, 0).to(.17, .035).to(0, .035).to(0, 0) if l == FINE else Profile(.17, .02).to(0, .02), SU, lod=l, bevel=0, caps=False, min_out=(0, 0, 0))
    for s in (-1, 1): p.box(*sorted((s * .77, s * .945)), -.075, 0, 2.42, 2.687, SU, skip="B", lod=FINE, bevel=0)


class Shell(Niche):
    """Half-round niche with a fluted shell in its head, the hinge at the bottom of the back."""
    def fill(self, p, mat):
        m, r, zs = self.reveal or mat, self.w / 2, self.spring; t = np.linspace(np.pi, 0, 15); w = lambda z: np.c_[np.cos(t) * r, np.sin(t) * r, np.full(15, z)]
        p.grid(np.stack([w(0), w(zs)], 1), m, lod=FINE); p.poly(w(0)[::-1], m, lod=FINE); p.sweep(np.c_[np.cos(t[::-1]) * r, np.sin(t[::-1]) * r, np.full(15, zs - .10)][::-1], Profile(0, 0).to(.03, .02).to(.03, .08).to(0, .10), m, lod=FINE, caps=False)
        a = np.linspace(np.pi, 0, 19); s = np.linspace(.10, 1, 5) * np.pi / 2; k = 1 - .085 * (np.arange(19) % 2)[:, None] * np.sin(s)[None]; E = np.c_[np.cos(a), np.zeros(19), np.sin(a)]; G = (np.sin(s)[None, :, None] * E[:, None] + np.cos(s)[None, :, None] * [0, 1.0, 0]) * r * k[..., None]
        G[:, -1] = E * r; G[..., 1] = np.minimum(G[..., 1], r); p.grid(G + [0, 0, zs], m, lod=FINE)
        c = [(np.cos(q) * .075, r * .93, zs + .045 + np.sin(q) * .06) for q in np.linspace(0, 2 * np.pi, 9)[:-1]]; p.poly(c, m, lod=FINE)
        o = self.outline(1); p.poly(np.c_[o[:, 0], np.full(len(o), r * .7), o[:, 1]], m, lod=(1,), tint=104); q = np.r_[o, o[:1]]; p.grid(np.stack([np.c_[q[:, 0], 0 * q[:, 0], q[:, 1]], np.c_[q[:, 0], 0 * q[:, 0] + r * .7, q[:, 1]]], 1), m, lod=(1,), sharp_u=[1, 2, len(q) - 2])


# ------------------------------------------------------------------------------------------------ capitals and columns
def ribbon(p, A, B, n, mat, lod=FINE):
    """Flat strip between two lines, turned toward n."""
    A, B = np.asarray(A, float), np.asarray(B, float); G = np.stack([A, B], 1); f = np.cross(B[0] - A[0], A[1] - A[0]) @ np.asarray(n, float); p.grid(G, mat, flip=f > 0, lod=lod)


def scroll(r, hw, back, m, k, turns=1.6, faces=(-1, 1), mat=CP):
    """Corner scroll of an angular Ionic capital: a thick disc across the diagonal, hung from a band that runs back under the abacus. Outward is -y, its axis at the origin.
    faces: sides that get the spiral and its eye."""
    p = Part(); p.bevel = 0; p._tint = CT; t = np.radians(np.linspace(80, -190, m)); q = r * np.linspace(1.03, .90, m); o = np.r_[[(back, r * 1.03)], np.c_[-np.cos(t) * q, np.sin(t) * q], [(back, r * .5)]]
    E = lambda v: np.c_[np.full(len(o), v), o]; p.poly(E(hw), mat, lod=FINE); p.poly(E(-hw)[::-1], mat, lod=FINE); p.grid(np.stack([E(-hw), E(hw)], 1), mat, sharp_u=[1, len(o) - 2], lod=FINE); s = spiral(r * .95, turns, k, .20, 90, ccw=True); w = r * np.linspace(.20, .12, k); d = unit(np.gradient(s, axis=0)); e = np.c_[d[:, 1], -d[:, 0]] * w[:, None] / 2
    for f in faces:
        L = lambda v: np.c_[np.full(k, f * (hw + .016)), v]; ribbon(p, L(s + e), L(s - e), (f, 0, 0), mat); a = np.linspace(0, 2 * np.pi, 6)[:-1]; c = np.c_[np.full(5, f * (hw + .03)), np.cos(a) * r * .2, np.sin(a) * r * .2]; p.poly(c if f > 0 else c[::-1], mat, lod=FINE)
    return p


def rosette(p, x, y, z, r=.10, mat=CP):
    """Flower in the middle of an abacus."""
    a = np.linspace(0, 2 * np.pi, 9)[:-1]; o = np.arange(8) % 2; q = r * np.where(o, .62, 1.0); p.tris(np.r_[np.c_[x + np.cos(a) * q, np.where(o, y, y - .03), z + np.sin(a) * q], [(x, y - .05, z)]], [(i, (i + 1) % 8, 8) for i in range(8)], mat, 25, lod=FINE)


def eggs(p, x0, x1, y, z, n, mat=CP):
    """Egg and dart on the belly of the moulding between two scrolls."""
    s = (x1 - x0) / n; a = np.radians([-90, 0, 90, 180])
    for k in range(n): c = x0 + (k + .5) * s; P = np.r_[np.c_[c + np.cos(a) * s * .38, np.full(4, y), z + np.sin(a) * .06], [(c, y - .04, z + .012)]]; p.tris(P, [(i, (i + 1) % 4, 4) for i in range(4)], mat, 80, lod=FINE)


def capital():
    """Angular Ionic capital after Scamozzi, alike on all four sides; its top at z = 0."""
    p = Part(); p.bevel = 0; p._tint = CT; v = scroll(.17, .055, .30, 7, 9)
    p.revolve(Profile(.34, -.345).torus(.05, .024, 1).ovolo(.105, .15, 1), CP, n=(10, 0, 0), caps=False)
    ring = []
    for k in range(4): c, s = np.cos(k * np.pi / 2), np.sin(k * np.pi / 2); ring += [(c * x - s * y, s * x + c * y) for x, y in [(-.505, -.565), (0, -.40), (.505, -.565)]]
    r = np.array(ring); p.extrude(r, -.085, 0, CP, bottom=True, lod=FINE)
    for k in range(4):
        p.put(v, *(np.array([np.cos(np.radians(45 + 90 * k)), np.sin(np.radians(45 + 90 * k))]) * .54), -.265, 135 + 90 * k)
        with p.at(rot=90 * k) as q: rosette(q, 0, -.405, -.075); eggs(q, -.225, .225, -.415, -.20, 3)
    p.box(-.50, .50, -.50, .50, -.40, 0, CP, lod=(1,), skip="T"); return p


def flat_capital():
    """The same on a pilaster .80 wide and D proud."""
    p = Part(); p.bevel = 0; p._tint = 104; v = [scroll(.17, .055, .22, 6, 9, faces=(q,), mat=CN) for q in (-1, 1)]; p.sweep([(-.4, 0), (-.4, -D), (.4, -D), (.4, 0)], Profile(0, -.345).to(.026, -.345).to(.026, -.30).to(.105, -.145), CN, caps=False, lod=FINE)
    r = np.array([(-.46, 0), (-.545, -.27), (-.49, -.33), (0, -.20), (.49, -.33), (.545, -.27), (.46, 0)]); p.extrude(r, -.085, 0, CN, bottom=True, lod=FINE)
    for s in (-1, 1): p.put(v[s < 0], s * .415, -D - .115, -.265, 45 * s)
    rosette(p, 0, -.205, -.075, mat=CN); eggs(p, -.225, .225, -D - .095, -.20, 3, mat=CN); p.box(-.52, .52, -.28, 0, -.38, 0, CN, lod=(1,), skip="BTD"); return p


def column(cap):
    """Free column with its foot on the floor of the portico, heights above the datum."""
    p = Part(); p._tint = WT; b = .55; p.box(-b, b, -b, b, FL, -.05, WL, skip="D", lod=FINE); p.bevel = 0; e = .327; h = TOP - .345
    p.revolve(Profile(.466, -.05).torus(.14, .07, 2).to(.43, .13).torus(.115, .045, 1).to(.39, .29), WL, n=(14, 0, 0), caps=False, lod=FINE)
    p.revolve(Profile(.39, .28).to(.386, 3.2).to(.34, h), WL, n=(16, 0, 0), caps=False, lod=FINE); p.revolve(Profile(.40, FL).to(.34, h), WL, n=(0, 8, 4), caps=False, lod=COARSE); p.box(-.52, .52, -.52, .52, FL, .18, WL, lod=(1,), skip="D")
    p.put(cap, 0, 0, TOP); p.collide_box(-.48, .48, -.48, .48, FL, 3); return p


def pilaster():
    """Pilaster of the nave with its base and capital, foot at z = 0."""
    p = Part(); p._tint = WT; h = TOP + .20; p.box(-.4, .4, -D, 0, .45, h, WL, skip="BTD", lod=FINE); p.sweep([(-.4, 0), (-.4, -D), (.4, -D), (.4, 0)], PBASE, WL, z=.20, caps=False, bevel=0, lod=FINE)
    p.box(-.42, .42, -D, 0, 0, h, WL, skip="BTD", lod=(1,)); p.put(flat_capital(), 0, 0, h); return p


# ------------------------------------------------------------------------------------------------ ornament of the doors
def arc(r, z, x, n=8):
    """Points of a flat arch of radius r round (0, z), from x to -x."""
    e = np.arcsin(x / r); a = np.linspace(e, -e, n + 1); return np.c_[np.sin(a) * r, z + np.cos(a) * r]


def doorcase(half, tower):
    """Stone frame with ears, frieze, fluted keystone and hood, all heights above the datum: ashlar on the tower, light stone on the nave. half: half width of the hood at the wall."""
    m, p = BF if tower else SU, Part(); p._tint = BT if tower else 116; p.bevel = 0; R = (.78 ** 2 + .17 ** 2) / .34; zc = 3.19 - R; inner = arc(R, zc, .78); xo = .845; outer = arc(np.hypot(xo, 3.33 - zc), zc, xo); foot = FL if tower else -.20
    rim = np.r_[[(1.15, foot), (1.15, 2.70), (1.22, 2.70), (1.22, 3.33)], outer, [(-1.22, 3.33), (-1.22, 2.70), (-1.15, 2.70), (-1.15, foot)]]; p.plate(np.r_[rim, [(-.78, foot)], inner[::-1], [(.78, foot)]], .05, m, lod=FINE)
    p.surround(rim, Profile(0, 0).to(0, .10).to(-.025, .115).to(-.055, .085).to(-.075, .05), m, lod=FINE, caps=False); p.surround(np.r_[[(.78, foot)], inner, [(-.78, foot)]], Profile(.13, .05).to(.12, .065).to(.045, .065).to(.035, .085).to(0, .085), m, lod=FINE, caps=False)
    p.poly(np.c_[(q := np.r_[outer, [(-1.13, 3.33), (-1.13, 3.82), (1.13, 3.82), (1.13, 3.33)]][::-1])[:, 0], np.full(len(q), -.045), q[:, 1]], m, lod=FINE); [p.quad((s * 1.13, 0, 3.33), (s * 1.13, 0, 3.82), (s * 1.13, -.045, 3.82), (s * 1.13, -.045, 3.33), m, lod=FINE) if s < 0 else p.quad((s * 1.13, -.045, 3.33), (s * 1.13, -.045, 3.82), (s * 1.13, 0, 3.82), (s * 1.13, 0, 3.33), m, lod=FINE) for s in (-1, 1)]
    z = np.linspace(3.17, 3.80, 4); hw = .165 + (z - 3.17) / .63 * .075; o = .13 + .07 * ((z - 3.17) / .63) ** 1.6; F = lambda s: np.c_[s * hw, -o, z]; p.grid(np.stack([F(-1), F(1)]), m, lod=FINE)                             # keystone, three flutes
    for s in (-1, 1): p.grid(np.stack([F(s), F(s) * [1, 0, 1]])[::s], m, lod=FINE)
    p.quad((-hw[0], 0, z[0]), (hw[0], 0, z[0]), (hw[0], -o[0], z[0]), (-hw[0], -o[0], z[0]), m, lod=FINE)
    for c in (-.78, -.26, .26, .78): w = hw * .17; L = lambda e, d: np.c_[hw * c + e * w, -o - d, z]; p.grid(np.stack([L(-1, .0), L(0, .035), L(1, .0)]), m, sharp_u=[1], lod=FINE)
    core = [(-half, 0), (-half, -.045), (-.19, -.045), (-.19, -.15), (.19, -.15), (.19, -.045), (half, -.045), (half, 0)]; p.sweep(core, HOOD, m, caps=False, tol=(0, .03, .2), min_out=(0, .03, .3), lod=FINE); p.box(-half - .3, half + .3, -.34, 0, 3.95, 4.22, m, skip="B", lod=(1,))
    p.quad((-1.17, -.05, 3.25), (1.17, -.05, 3.25), (1.17, -.05, 3.85), (-1.17, -.05, 3.85), m, lod=(1,)); [p.quad((x - .19, -.05, foot), (x + .19, -.05, foot), (x + .19, -.05, 3.25), (x - .19, -.05, 3.25), m, lod=(1,)) for x in (-.97, .97)]
    if tower:  # swags of fruit, block, strips with scrolls, archivolt round the shell
        rng = np.random.default_rng(7)
        for s in (-1, 1):
            for u in np.linspace(0, 1, 13): q = .06 + .05 * np.sin(np.pi * u); blob(p, s * (.32 + .62 * u), -.06 - q * .35, 3.71 - .20 * np.sin(np.pi * u) ** .8 + rng.uniform(-.02, .02), q * rng.uniform(.8, 1.05))
            for k in range(3): blob(p, s * 1.02, -.07, 3.71 - .10 * k, .06 - .008 * k)
        p.box(-.94, .94, -.10, 0, 4.24, 4.43, BF, skip="B", lod=FINE); t = np.linspace(0, np.pi, 13); p.surround(np.c_[np.cos(t) * .55, 6.60 + np.sin(t) * .55], Profile(.21, 0).to(.21, .07).to(.17, .085).to(.15, .055).to(.05, .05).to(0, .035), BF, lod=FINE, caps=False)
        for s in (-1, 1):
            a, c = sorted((s * .55, s * .75)); p.box(a, c, -.045, 0, 4.78, 6.45, BF, skip="BTD", lod=FINE); p.box(*sorted((s * .585, s * .715)), -.065, -.045, 4.80, 6.45, BF, skip="BTD", lod=FINE); e, g = sorted((s * .53, s * .77))
            p.sweep([(e, 0), (e, -.035), (g, -.035), (g, 0)], Profile(0, 6.43).cyma(.05, .09, True, 1).to(.055, 6.585).to(0, 6.60), BF, caps=False, lod=FINE)
            q = spiral(.142, 1.6, 16, .2, 90, ccw=s < 0) + [s * .735, 4.70]; d = unit(np.gradient(q, axis=0)); w = np.linspace(.05, .025, 16)[:, None] * np.c_[d[:, 1], -d[:, 0]] / 2; L = lambda v, y: np.c_[v[:, 0], np.full(len(v), y), v[:, 1]]; ribbon(p, L(q + w, -.10), L(q - w, -.10), (0, -1, 0), BF)
            knob(p, s * .735, 4.70, .135, 0, .075, 12); knob(p, s * .735, 4.70, .035, .075, .115, 6)
    return p


def knob(p, x, z, r, y0, y1, n):
    """Round boss on a wall, standing from y0 to y1 in front of it."""
    a = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    with p.at(tilt=(90, 0), lod=FINE) as q: q.extrude(np.c_[x + np.cos(a) * r, z + np.sin(a) * r], y0, y1, BF, lod=FINE, bevel=0)


def blob(p, x, y, z, r):
    """A fruit: half an octahedron, rounded by its normals."""
    a = np.linspace(0, 2 * np.pi, 6)[:-1] + x * 9; P = np.r_[np.c_[np.cos(a) * r, np.full(5, r * .45), np.sin(a) * r], [(0, -r * .75, 0)]] + [x, y, z]; p.tris(P, [(i, (i + 1) % 5, 5) for i in range(5)], BF, 180, lod=FINE)


def ashlar(p, half, niches):
    """Stones of the tower foot on one wall, u measured from its middle: each stands 3 cm out of the joint with bevelled edges; cut by the arch of the recess and by the niches."""
    from shapely.geometry import Point, Polygon, box
    from shapely.ops import unary_union
    hole = [box(-1.39, 0, 1.39, 6.41).union(Point(0, 6.41).buffer(1.39, 24))]; vous = []
    for c in niches:
        n = box(c - .515, 0, c + .515, 2.615).union(Point(c, 2.615).buffer(.515, 16)); hole.append(n); frame = box(c - .70, 2.682, c + .70, 3.606); t = np.radians([0, 38, 74, 106, 142, 180])
        for a, e in zip(t[:-1], t[1:]): vous.append(Polygon([(c, 2.615), (c + 3 * np.cos(a), 2.615 + 3 * np.sin(a)), (c + 3 * np.cos((a + e) / 2), 2.615 + 3 * np.sin((a + e) / 2)), (c + 3 * np.cos(e), 2.615 + 3 * np.sin(e))]).intersection(frame))
    hole = unary_union(hole); H = hole.boundary; stones = list(vous); vu = unary_union(vous) if vous else None
    for k, (z0, z1) in enumerate(zip(ZJ[:-1], ZJ[1:])):
        e = (0, 1.68, 2.52, 3.38, half) if k % 2 == 0 else (0, 2.11, 2.96, half)
        for a, c in zip(e[:-1], e[1:]):
            for s in (-1, 1): q = box(min(s * a, s * c), z0, max(s * a, s * c), z1); stones.append(q.difference(vu) if vu is not None else q)
    rng = np.random.default_rng(3)
    for q in stones:
        for g in getattr(q.difference(hole), "geoms", [q.difference(hole)]):
            if g.geom_type != "Polygon" or g.area < .004: continue
            r = np.array(g.simplify(.002).exterior.coords)[:-1]; r = r if (np.roll(r[:, 1], -1) * r[:, 0] - np.roll(r[:, 0], -1) * r[:, 1]).sum() > 0 else r[::-1]; n = len(r); m = (r + np.roll(r, -1, 0)) / 2; d = unit(np.roll(r, -1, 0) - r); nv = np.c_[-d[:, 1], d[:, 0]]
            open_ = np.array([H.distance(Point(*v)) < .012 for v in m]); corner = np.abs(np.abs(m[:, 0]) - half) < 1e-3; w = np.where(open_ | corner, 0.0, .024); f = np.empty_like(r)
            for i in range(n):  # corner of the raised face: where the two shifted edges meet
                A = np.array([nv[i - 1], nv[i]]); h = np.array([nv[i - 1] @ r[i] + w[i - 1], nv[i] @ r[i] + w[i]]); f[i] = np.linalg.solve(A, h) if abs(np.linalg.det(A)) > .08 else r[i] + nv[i] * (w[i - 1] + w[i]) / 2
            t = int(rng.integers(-9, 10)); o = rng.uniform(0, 3, 2); F = np.c_[f[:, 0], np.full(n, -.03), f[:, 1]]; B = np.c_[r[:, 0], np.zeros(n), r[:, 1]]; p.poly(F, BF, uv=f + o, tint=BT + t, lod=FINE)
            for i in range(n):
                if not corner[i]: j = (i + 1) % n; p.poly([B[i], B[j], F[j], F[i]], BF, uv=np.array([r[i], r[j], f[j], f[i]]) + o, tint=BT + t - 8, lod=FINE)


def blocks(b, a, c, top, w=.147, h=.14, y0=-.12, y1=-.34, step=.434, lod=FINE, hide=0, cheeks=True):
    """Modillions under a corona from plan point a to c (stone on the left): their upper edge at the height top(u), so that they also follow a slope."""
    a, c = np.asarray(a, float), np.asarray(c, float); L = np.linalg.norm(c - a); n = int(L / step + .5); us = L / 2 + (np.arange(n) - (n - 1) / 2) * step; d = (c - a) / L
    with b.at(*a, 0, rot=float(np.degrees(np.arctan2(d[1], d[0]))), tint=ET) as p:
        for u in us[np.abs(us - L / 2) >= hide]:
            x0, x1 = u - w / 2, u + w / 2; t0, t1 = top(x0), top(x1); q0, q1 = t0 - h, t1 - h
            p.quad((x0, y1, q0), (x1, y1, q1), (x1, y1, t1), (x0, y1, t0), TR, lod=lod); p.quad((x0, y0, q0), (x1, y0, q1), (x1, y1, q1), (x0, y1, q0), TR, lod=lod)
            if cheeks: p.quad((x1, y1, q1), (x1, y0, q1), (x1, y0, t1), (x1, y1, t1), TR, lod=lod); p.quad((x0, y0, q0), (x0, y1, q0), (x0, y1, t0), (x0, y0, t0), TR, lod=lod)


# ------------------------------------------------------------------------------------------------ the nave
def nave(b):
    w = b.walls([(-X, YF), (X, YF), (X, YR), (-X, YR)], z1=9.10, mat=WL, name="nave", tint=WT); F, S, R, N = w; uS, uN = (lambda y: y - YF), (lambda y: YR - y); church = dict(use="church", floor=-.2)
    up = High(1.56, 1.82, Panes(5, 2, 2, stile=.04), shape="segment", rise=.186, frame=.05, depth=.21, segs=(6, 3, 2), surround=(SURR, SU), sill=dict(h=.133, out=.06, ext=.21, mat=SU), use="church",
              extra=lambda p: [grid(p, (-.71, .71), (.05, 1.70), np.linspace(-.73, .73, 6)[1:-1], (.47, 1.34), .198, BAR), grid(p, (-.71, .71), (0, 1), (), (.90,), .196, BAR, .06)])
    tall = Traceried(1.54, 3.454, shape="round", depth=.22, segs=(12, 6, 4), use="church", extra=tall_frame)
    low = Window(1.59, 2.397, div_z=[.737], lights={(0, 0): Solid(None, .015), (0, 1): Panes(5, 2, 2, stile=.04)}, mullion=.08, frame=.06, depth=.20, surround=(Profile(.19, 0).to(.19, .13).to(0, .13).to(0, 0), SU), use="office")
    leaf = Leaf("ppppp", LEAF, stile=.11, kick=.16, handle="lever", hmat="bronze_dark", hardware=False); side = Door(1.56, 3.39, leaves=2, leaf=leaf, transom=.62, shape="segment", rise=.17, depth=.31, frame=.06, mat="wood_door", use="hall", segs=(12, 6, 3)); side.lights[(0, 1)] = ArchedSolid()
    cellar = Door(1.55, 2.20, leaves=2, leaf=Leaf("ppp", (.30, .62), stile=.11, kick=.18, handle="lever", hmat="bronze_ochre", hardware=False), mat="wood_door", depth=.16, frame=.06, use="office", surround=(Profile(.245, 0).to(.245, .40).to(0, .40).to(0, 0), SU))
    case = doorcase(1.13, False); pil = pilaster()
    for x in (-8.67, 8.67): F.put(tall, X + x, .813, **church); F.put(up, X + x, 5.533, **church)
    for f, u, door in ((S, uS, -1.0), (N, uN, -.88)):
        for y in BAYS: f.put(tall, u(y), .813, **church); f.put(up, u(y), 5.533, **church)
        f.put(up, u(10.79), 5.533, **church); f.put(low, u(15.40), -.227, floor=-.2); f.put(side, u(-15.50), -.20, floor=-.2); f.put(cellar, u(10.70), door, floor=door)
        for y in SIDE:
            with f.on(u(y)) as p: p.put(pil, z=-.20)
        with f.on(u(-15.50)) as p: p.put(case)
        with f.on(u(10.70), 1.62, lod=FINE) as p: p.wall_lantern(w=.16, h=.42, out=.24)
        with f.on(u(10.70), 1.62, lod=(1,)) as p: p.box(-.09, .09, -.26, -.08, -.32, 0, "lamp_glow", skip="DB")
    for x in (-12.09, -10.79, -6.55, 6.55, 10.79, 12.09):
        with F.on(X + x) as p: p.put(pil, z=-.20)
    for x in (-12.09, -10.79, -5.725, -4.41, 4.41, 5.725, 10.79, 12.09):
        with R.on(X + x) as p: p.put(pil, z=-.20)
    for x in (-8.28, 0, 8.28): R.put(up, X + x, 5.533, **church)
    for x in (-8.20, 8.20): R.put(low, X + x, -.227, floor=-.2)
    R.put(side, X, -.20, floor=-.2)
    with R.on(X) as p: p.put(case)
    with N.on(uN(19.80)) as p: p.conduit([(0, .30), (0, 4.50)], .03, "metal_panel_dark", box=False, strap=3)       # the cable of the pole beside the north-east corner comes down here
    with b.at(-9.13, YR + .40, -.95, rot=180, lod=MID) as p: p.box(-.33, .33, -.34, 0, 0, 1.55, "metal_panel_light", skip="DB", bevel=.01)

    # moulding of the dado between the pilasters
    dado = Profile(0, .587).to(.02, .607).cyma(.03, .05, True, 1).to(.05, .712).to(0, .733); fx = lambda x: x + X; sides = ((S, uS), (N, uN)); free = [(F, fx(x), .40) for x in (-12.09, -10.79, -6.95, 6.95, 10.79, 12.09)] + [(F, X, 6.95)]
    free += [(f, u(y), .40) for f, u in sides for y in SIDE] + [(f, u(y), h) for f, u in sides for y, h in ((-15.5, 1.15), (10.70, 1.02), (15.4, .985))] + [(R, fx(x), .40) for x in (-12.09, -10.79, -5.725, -4.41, 4.41, 5.725, 10.79, 12.09)] + [(R, fx(x), h) for x, h in ((0, 1.15), (-8.2, .985), (8.2, .985))]
    for f in w:
        u = 0.0
        for c, h in sorted((c, h) for g, c, h in free if g is f) + [(f.L + 1, 1.0)]:
            if c - h - u > .05: b.sweep([f.point(u), f.point(min(c - h, f.L))], dado, SU, caps=c > f.L, bevel=0, tint=WT, lod=FINE)
            u = max(u, c + h)

    # foot: plastered plinth with a stone slab on top; it stops at the two low doors
    a = X + .38; yo = -20.42; door = [(X, 10.70 - 1.016), (X, 10.70 + 1.016)]; back = [(X, door[1][1]), (a, door[1][1]), (a, YR + .38), (-a, YR + .38), (-a, door[1][1]), (-X, door[1][1])]; front = [(-X, door[0][1]), (-a, door[0][1]), (-a, yo), (a, yo), (a, door[0][1]), (X, door[0][1])]
    for k, path in enumerate((back, front)): b.walls(path, z1=-.34, mat=WL, closed=False, name=f"plinth{k}", tint=WT - 5, shadow=False)
    slab = Profile(-.42, -.36).to(.05, -.36).to(.05, -.24).to(-.42, -.205)
    for path in (back, front): b.sweep(path[1:-1], slab, SU, tol=(0, .03, .3), min_out=(0, 0, 0), tint=112)

    # entablature: steps back over the corners; on the front also over the windows
    h, xw = D, 12.49                                                                                 # h: main plane in front of the wall
    y0, yr, xs = YF - .008, YR + .008, X + .008; f = [(-xw, y0), (-xw, YF - h), (-10.39, YF - h), (-10.39, YF - h + .08), (10.39, YF - h + .08), (10.39, YF - h), (xw, YF - h), (xw, y0)]; s = [(xs, y0), (xs, -19.88), (X + h, -19.88), (X + h, 19.74), (xs, 19.74), (xs, yr)]; r = [(xw, yr), (xw, YR + h), (-xw, YR + h), (-xw, yr)]
    path = f + s + r + [(-x, y) for x, y in s[::-1]]; b.sweep(path, ENT, TR, z=7.76, closed=True, tol=(0, .08, .15), min_out=(0, 0, 0), tint=ET, bevel=0)
    for pts in ([(-X - h, YF - h + .04), (X + h, YF - h + .04)], [(X + h, YR + h), (-X - h, YR + h)]): b.sweep(pts, Profile(0, 9.13).to(.45, 9.13).cyma(.05, .06, True, 2).to(.50, 9.20).to(.50, 9.23).to(0, 9.26), TR, tint=ET, bevel=0, min_out=(0, 0, .6))
    k = .58 / .66
    for sx in (-1, 1): b.sweep([(X + h, YF - h), (X + h, YR + h)] if sx > 0 else [(-X - h, YR + h), (-X - h, YF - h)], CROWN, GS, cut=((sx * k, sx, 0), (sx * k, -sx, 0)), tint=100, bevel=0, min_out=(0, 0, 0), tol=(0, .02, .3))
    tan = .4967; cos = 1 / np.hypot(1, tan); line = lambda x, d: 9.235 + tan * (13.5 - abs(x)) - d / cos                       # d: depth square to the slope below the slates
    for y, sy in ((YF - h, -1), (YR + h, 1)):
        x = 13.5 - (9.17 - 9.235 + .62 / cos) / tan; q = np.array([(-x, y, 9.17), (0, y, line(0, .62)), (x, y, 9.17)]); x = X + h; c = np.array([(-x, y, line(x, .62)), (0, y, line(0, .62)), (x, y, line(x, .62))]); q, c = (q, c) if sy < 0 else (q[::-1], c[::-1]); t = -sy
        b.sweep(q, RAKE, TR, cut=((0, 0, 1), (0, 0, 1)), tint=ET, bevel=0, min_out=(0, 0, 0), tol=(0, .03, .2)); b.sweep(c, RCROWN, TR, cut=((k, -t, 0), (k, t, 0)), tint=ET - 24, bevel=0, min_out=(0, 0, 0), tol=(0, .02, .2))
        A, C = ((-X - h, y), (X + h, y)); A, C = (A, C) if sy < 0 else (C, A); m = X + h; blocks(b, A, C, lambda u: line(u - m, .325), hide=3.8 if sy < 0 else 0, cheeks=sy < 0); blocks(b, A, C, lambda u: 9.035, hide=7.3 if sy < 0 else 0, cheeks=sy < 0); T = b.walls([A, C], z1=9.45, z0=8.95, mat=WL, closed=False, name="gable" + ("F" if sy < 0 else "R"), tint=WT, shadow=False, collide=False); T[0].gable((X + h, 15.90))
        if sy > 0:
            T[0].put(vent(.77, 11), X + h, 12.38 - .77, floor=9)
            for x in (-5.73, -4.40, 4.40, 5.73): T[0].put(Window(.96, .56, Fixed(3, 1, .04), depth=.12, sill=dict(h=.07, out=.04, ext=.05), use="office"), X + h + x, 9.46, floor=8.5)
    for sx in (-1, 1): A, C = (sx * (X + h), YF - h + .1), (sx * (X + h), YR + h - .1); blocks(b, *((A, C) if sx > 0 else (C, A)), lambda u: 9.035)

    r = b.roof([(-13.5, -20.76), (13.5, -20.76), (13.5, 20.74), (-13.5, 20.74)], z=9.265, pitch=float(np.degrees(np.arctan(tan))), gables=[0, 2], mat=SL, name="nave roof", caps=False); b.sweep(r.rim(), Profile(-.05, -.035).to(.02, -.035).to(.02, .0).to(-.05, .003), SL, closed=True, lod=MID, min_out=(0, 0, 0)); b.sweep([(0, -20.76), (0, 20.74)], Profile(-.16, -.075).to(-.07, .015).to(.07, .015).to(.16, -.075), "roof_metal", z=9.265 + 13.5 * tan, lod=MID, tol=(0, 0, 0), min_out=(0, 0, 0)); return r


# ------------------------------------------------------------------------------------------------ portico and tower
def portico(b):
    cap = capital(); col = column(cap)
    for x in (-6.55, -3.93, -1.31, 1.31, 3.93, 6.55): b.put(col, x, -30.23)
    for x in (-6.55, 6.55):
        for y in (-27.61, -24.99, -22.37): b.put(col, x, y)
    with b.at(0, YF, FL, tint=20) as p: p.steps(14.4, 7, .1415, .385, ST, landing=10.81, sides=True)
    xo, yo, y1 = 6.90, -30.60, YF - .10; U = lambda x, y: [(-x, y1), (-x, y), (x, y), (x, y1)]
    b.sweep(U(xo, yo), PENT, TR, tint=ET, bevel=0, tol=(0, .03, .2), min_out=(0, 0, 0)); b.sweep(U(xo, yo), PCROWN, GS, tint=GT, bevel=0, tol=(0, .03, .2), min_out=(0, 0, 0))
    ring = lambda x0, ya, x1, yb: [(-x0, y1), (-x0, ya), (x0, ya), (x0, y1), (x1, y1), (x1, yb), (-x1, yb), (-x1, y1)]                             # a beam along three sides
    b.poly(np.c_[ring(xo, yo, 6.20, -29.90), np.full(8, 7.765)][::-1], TR, tint=ET); b.sweep(U(6.20, -29.90)[::-1], Profile(0, 7.765).to(0, 8.30), TR, tint=ET, bevel=0, caps=False, min_out=(0, 0, 0), lod=MID)
    t = 3.72; b.poly([(x, y, 8.30) for x, y in [(-6.2, -29.9), (-6.2, y1), (-t, y1), (-t, -27.41), (t, -27.41), (t, y1), (6.2, y1), (6.2, -29.9)]], "plaster_ceiling")
    b.poly([(x, y, 8.95) for x, y in [(-6.3, -30.0), (6.3, -30.0), (6.3, y1), (t, y1), (t, -27.41), (-t, -27.41), (-t, y1), (-6.3, y1)]], "roof_membrane")
    yb = YF - .75; q = [(-x, y if y < yb else yb) for x, y in ()]; ya, xi, yi = yo + .02, 6.13, -29.83; bl = [(-6.88, yb), (-6.88, ya), (6.88, ya), (6.88, yb), (xi, yb), (xi, yi), (-xi, yi), (-xi, yb)]
    b.extrude(bl, 8.95, 9.781, TR, tint=ET, lod=ALL, top=False); cp = [(-6.92, yb - .03), (-6.92, ya - .04), (6.92, ya - .04), (6.92, yb - .03), (xi - .04, yb - .03), (xi - .04, yi + .04), (-xi + .04, yi + .04), (-xi + .04, yb - .03)]; b.extrude(cp, 9.781, 9.866, GS, bottom=True, tint=GT)
    blocks(b, (-xo, YF - .2), (-xo, yo), lambda u: 8.95, step=.437); blocks(b, (-xo, yo), (xo, yo), lambda u: 8.95, step=.437); blocks(b, (xo, yo), (xo, YF - .2), lambda u: 8.95, step=.437)
    spots = [(s * 5.0, y) for s in (-1, 1) for y in (-26.30, -23.68, -21.1)] + [(x, -28.75) for x in (-5.0, -2.62, 0, 2.62, 5.0)]
    for x, y in spots:
        with b.at(x, y, 8.30) as p: a = np.linspace(0, 2 * np.pi, 8)[:-1]; p.poly(np.c_[np.cos(a) * .10, np.sin(a) * .10, np.full(7, -.006)][::-1], "lamp_glow", lod=FINE); p.revolve(Profile(.10, -.006).to(.13, -.012).to(.14, 0), "paint_white", n=(7, 0, 0), caps=False, lod=FINE); p.mark("light", 0, 0, -.1, d=(0, 0, -1), light="spot")


def tower(b):
    # -------- foot: three faces with a door each, buff ashlar
    c = 3.69; yb, yf = YF - .0, -27.38; w = b.walls([(-c, yb), (-c, yf), (c, yf), (c, yb)], z1=8.35, z0=-1.3, mat=BF, closed=False, name="tower foot", tint=BT - 16, shadow=False); N, F, S = w; case = doorcase(1.27, True)
    leaf = Leaf("ppppp", LEAF, stile=.11, kick=.16, handle=None, hmat="bronze_ochre", hardware=False); door = TowerDoor(1.56, 3.35, leaves=2, leaf=leaf, transom=.66, mullion=.09, shape="segment", rise=.17, depth=.33, frame=.06, mat="paint_cream", use="lobby", segs=(12, 6, 3)); door.lights[(0, 0)] = Painted(door.lights[(0, 0)]); door.lights[(0, 1)] = Fixed(6, 1, .03)
    for f, u in ((N, yb - TY), (F, c), (S, TY - yf)):
        n = f.recess(Void(2.78, 8.005, shape="round", depth=.17, passage=False, segs=(28, 10, 6)), u, FL + .015); m = n.L / 2; n.run.tint = BT; n.put(door, m, FL + .045, floor=FL); n.put(Shell(1.10, 2.72, segs=(20, 8, 4)), m, 4.43)
        if f is F: [f.put(Niche(1.03, 2.33, segs=(12, 6, 3)), u + s * 2.55, .80) for s in (-1, 1)]
        with n.on(m) as p: p.put(case); p.box(-.78, .78, -.12, .30, FL, FL + .047, BF, skip="DB", lod=MID, tint=BT - 12)
        with f.on(u) as p: ashlar(p, 3.72, (-2.55, 2.55) if f is F else ())
    w.band(0, DADO, BF, tint=BT); w.band(7.80, Profile().by(.03).by(0, .15).by(.03).by(0, .16).by(.03).by(0, .20).back(), BF, across=True, tint=BT)

    # -------- first stage: plain shaft with a sunk panel and a round vent on every side
    ring = lambda a: [(-a, TY - a), (a, TY - a), (a, TY + a), (-a, TY + a)]; a = 3.71; w = b.walls(ring(a), z1=23.125, z0=8.4, mat=WS, name="shaft", tint=WT, collide=False); th = np.arcsin(1.225 / 1.51); t = np.linspace(th, -th, 11); hi = np.c_[-np.sin(t) * 1.51, np.cos(t) * 1.51]; zc = hi[0, 1]
    up = np.r_[hi, [(1.225, 4.44), (-1.225, 4.44)]]; lo = np.r_[[(-1.225, -8.3), (1.225, -8.3)], (hi * [-1, -1])]; up, lo = [tuple(v) for v in up - [0, zc]], [tuple(v) for v in lo + [0, 8.3]]
    for f in w: f.put(Panel(2.45, 3.6, WS, .045, shape=up, lod2=False), f.L / 2, 17.38 + zc); f.put(Panel(2.45, 7.4, WS, .045, shape=lo, lod2=False), f.L / 2, 17.38 - 8.3); f.put(vent(.75, 10), f.L / 2, 17.38 - .75, floor=12) if f is not w.back else None
    for f in w:                                                                                       # low opening over the roof of the portico, in the air photograph of the 1930s
        if f is not w.back:
            with f.on(f.L / 2, 8.97) as p: p.quad((-.24, .018, .05), (.24, .018, .05), (.24, .018, .38), (-.24, .018, .38), "shadow_void", lod=MID)
    w.band(22.33, Profile().cyma(.07, .08, True, 2).to(.10, .08).to(.10, .13).to(.33, .13).to(.34, .12).to(.34, .27).to(.36, .28).torus(.07, .03, 1).to(.39, .36).to(.39, .42).to(0, .45), GS, across=True, tint=GT, min_out=(0, 0, 0)); b.flat_roof(ring(a), 22.80, "roof_membrane", parapet=.325, thick=.36, wall_mat=WS, coping=P.coping(.025, .112), coping_mat=GS, tint=WT)

    # -------- belfry: four arches with balustrades, strips at the corners round which the cornice steps forward
    a, e, m = 2.626, .06, .69; w = b.walls(ring(a), z1=29.30, z0=22.75, mat=WS, name="belfry", tint=WT, collide=False, thick=.46, inner=IN); bal = Part(); bal.bevel = 0; bal._tint = GT + 14; bal.revolve(baluster(.62, .08), GS, n=(3, 0, 0), caps=False, lod=FINE)
    arch = Void(1.846, 4.896, shape="round", depth=.46, passage=False, segs=(20, 6, 4)); turn = lambda k, v: (np.array([[0, -1], [1, 0]]) @ v if k == 1 else np.array(v) * -1.0 if k == 2 else np.array([[0, 1], [-1, 0]]) @ v if k == 3 else np.array(v)) + [0, TY]
    for f in w:
        f.put(arch, f.L / 2, 23.578); f.pier(0, m, 22.80, 29.25, e, wrap=(m, 0), top=False)
        with f.on(f.L / 2, 23.578) as p: inner_arch(p, arch, .46, IN)
        with f.on(f.L / 2, 23.578, .20) as p:
            p._tint = GT + 10; p.box(-.923, .923, -.10, .10, 0, .366, GS, skip="LRD", lod=MID); p.box(-.923, .923, -.10, .10, .979, 1.156, GS, skip="LR", lod=MID)
            for k in range(7): p.put(bal, (k - 3) * .262, 0, .36)
    i = a - .46; b.poly([(-i, TY - i, 23.55), (i, TY - i, 23.55), (i, TY + i, 23.55), (-i, TY + i, 23.55)], "roof_membrane"); b.poly([(-i, TY + i, 29.0), (i, TY + i, 29.0), (i, TY - i, 29.0), (-i, TY - i, 29.0)], IN)
    step = [tuple(turn(k, v)) for k in range(4) for v in ((-a - e, -a - e), (-a + m, -a - e), (-a + m, -a), (a - m, -a), (a - m, -a - e))]
    b.sweep(step, Profile(0, 0).to(.06, 0).to(.13, .08).to(.13, .16).to(.18, .165).torus(.17, .045, 2).to(.10, .34).to(0, .345), GS, z=29.17, closed=True, tint=GT, min_out=(0, 0, 0), bevel=0, path_tol=(0, 0, .3)); b.extrude(ring(2.65), 29.495, 29.92, GS, tint=GT + 10)
    urn = belfry_urn(); q = 2.29; r = q - .345                                                                                 # pedestals of the urns, half length of the balustrade between them
    for k in range(4):
        with b.at(0, TY, 0, rot=90 * k) as p:
            p._tint = GT + 10; e = 2.59; p.box(-r, r, -e - .04, -e + .16, 29.92, 29.985, GS, skip="LRD", lod=FINE); p.box(-r, r, -e - .04, -e + .18, 30.50, 30.62, GS, skip="LRT", lod=ALL); p.box(-r, r, -e - .06, -e + .20, 30.62, 30.65, CU, skip="LRD", lod=ALL, bevel=0)
            p.box(-.165, .165, -e - .02, -e + .15, 29.985, 30.50, GS, skip="TD", lod=MID)
            for s in (-1, 1): p.box(s * 1.65 - .13, s * 1.65 + .13, -e - .02, -e + .15, 29.985, 30.50, GS, skip="TD", lod=FINE); [p.put(bal, s * x, -e + .07, 29.985, lod=FINE) for x in (.306, .56, .814, 1.068, 1.322)]
            p.box(-q - .345, -q + .345, -q - .345, -q + .345, 29.92, 30.50, GS, skip="TD"); p.box(-q - .385, -q + .385, -q - .385, -q + .385, 29.50, 30.08, GS, skip="D", lod=FINE, fall=.03, bevel=0); p.box(-q - .375, -q + .375, -q - .375, -q + .375, 30.50, 30.64, GS, bevel=0); p.put(urn, -q, -q, 30.64)

    # -------- lantern: eight arches between pairs of columns
    oct_ = lambda r: polygon(r, 8) + [0, TY]; b.extrude(oct_(2.20), 29.9, 31.91, WS, tint=WT); b.sweep(oct_(2.20), Profile(0, 31.86).cyma(.07, .08, True, 1).to(.10, 31.94).to(.10, 31.97).to(.18, 31.98).to(.18, 32.055), GS, closed=True, tint=GT, bevel=0); b.sweep(oct_(2.20), Profile(.18, 32.055).to(.20, 32.055).to(.20, 32.09).to(-.38, 32.10), CU, closed=True, tint=118, bevel=0, min_out=(0, 0, 0), tol=(0, .01, .05))
    w = b.walls(oct_(1.84), z1=35.2, z0=32.05, mat=WS, name="lantern", tint=WT, collide=False, thick=.30, inner=IN); lc = lantern_column(); lu = small_urn(); V = Void(.90, 2.85, shape="round", depth=.30, passage=False, segs=(14, 4, 3))
    b.poly(np.c_[oct_(1.6), np.full(8, 32.07)], IN); b.poly(np.c_[oct_(1.6), np.full(8, 35.15)][::-1], IN)
    for k, f in enumerate(w):
        f.put(V, f.L / 2, 32.05)
        with f.on(f.L / 2, 32.05) as p: inner_arch(p, V, .30, IN)
        with f.on(f.L / 2) as p:
            for s in (-1, 1): p.box(*sorted((s * .42, s * .56)), -.05, .33, 34.25, 34.43, GS, skip="TR" if s > 0 else "TL", lod=FINE, tint=GT, bevel=0); p.put(lc, s * .638, -.19)
    r0, r1, m = 1.90, 2.17, .46; pts = []
    for k in range(8): t = np.radians(k * 45); R2 = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]); pts += [tuple(R2 @ v + [0, TY]) for v in ((-m, -r1), (-m, -r0), (m, -r0), (m, -r1), (r1 * np.tan(np.pi / 8), -r1))]
    top = lambda s: dict(closed=True, bevel=0, min_out=(0, 0, 0), path_tol=(0, 0, 0), lod=s); b.poly(np.c_[pts, np.full(len(pts), 35.187)][::-1], GS, tint=100, lod=MID); b.poly(np.c_[oct_(2.17), np.full(8, 35.187)][::-1], GS, tint=100, lod=FAR)
    b.sweep(pts, Profile(0, 35.187).to(0, 35.63), GS, tint=100, **top(FINE)); b.sweep(pts, Profile(0, 35.63).to(.08, 35.70).to(.19, 35.70).to(.19, 35.77).to(.30, 35.845), GS, tint=GT, **top(FINE)); b.sweep(pts, Profile(.30, 35.845).to(.31, 35.885).to(-.26, 35.91), CU, tint=118, **top(FINE))
    b.sweep(pts, Profile(0, 35.187).to(.05, 35.70).to(.30, 35.84).to(-.26, 35.91), GS, tint=80, **top((1,))); b.sweep(oct_(2.17), Profile(0, 35.187).to(.05, 35.70).to(.30, 35.86).to(0, 35.90), GS, tint=80, **top(FAR))
    for k in range(8): t = np.radians(k * 45 + 22.5); b.put(lu, np.cos(t) * 2.13, TY + np.sin(t) * 2.13, 35.885, k * 45)
    d = Profile(1.90, 35.86).to(1.90, 36.17).to(1.86, 36.20).to(1.81, 36.25); d.p += [(1.757, 36.66), (1.667, 37.16), (1.51, 37.655), (1.30, 38.045), (1.0, 38.52), (.75, 38.84), (.47, 39.085)]; d.s += [True] * 6 + [False]; d.s[3] = False
    f = Profile(.43, 39.06).to(.43, 39.18).to(.36, 39.20).torus(.20, .05, 1).to(.34, 39.50).to(.34, 39.59).to(.40, 39.68); f.p += [(.423, 39.795), (.36, 39.95), (.20, 40.08), (.07, 40.18), (.05, 40.32), (.10, 40.42), (.05, 40.50), (.05, 40.62), (.18, 40.68), (.285, 40.725), (.18, 40.78), (.05, 40.86), (.06, 41.02), (.19, 41.14), (.24, 41.30), (.19, 41.46), (.06, 41.58), (.045, 42.0), (.012, 44.0)]; f.s += [True] * 18 + [False]
    with b.at(0, TY, 0) as p: copper(p, d, (18, 10, 7), (0, .04, .12), 150); copper(p, f, (8, 4, 3), (.012, .06, .15), 84)
    b.shadow_box(-2.2, 2.2, TY - 2.2, TY + 2.2, 29.9, 35.8)


def inner_arch(p, V, y, mat):
    """Wall over the head of an open arch on the inner face of a thick wall, which the kit cuts square. y: thickness of the wall."""
    a, t = V.w / 2, V.h + .06
    for l in MID: H = V.head(V.segs[l]); p.poly(np.r_[[(x, y, z) for x, z in H], [(-a, y, t), (a, y, t)]], mat, lod=(l,))


def copper(p, prof, sides, tol, tint):
    """Turned copper whose sheets lie in level courses: the seams of the material run round it instead of up."""
    for l, n in enumerate(sides):
        q = prof.simplified(tol[l]); ab = q.ab; t = np.linspace(0, 2 * np.pi, n + 1); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ab, axis=0), axis=1))]; G = np.dstack([np.cos(t)[:, None] * ab[None, :, 0], np.sin(t)[:, None] * ab[None, :, 0], np.repeat(ab[None, :, 1], n + 1, 0)])
        p.grid(G, CU, np.dstack([np.repeat(s[None], n + 1, 0), np.repeat((t * ab[:, 0].max())[:, None], len(ab), 1)]), sharp_v=np.flatnonzero(~np.array(q.s)).tolist(), tint=tint, lod=(l,))


def baluster(h, r):
    r *= 1.2; p = Profile(r * .8, 0); p.p += [(r, .36 * h), (r * .5, h)]; p.s += [True, False]; return p


def turned(pts, mat, n, tint):
    p = Part(); p.bevel = 0; p._tint = tint; q = Profile(*pts[0]); q.p = list(pts); q.s = [False] + [True] * (len(pts) - 2) + [False]; p.revolve(q, mat, n=n, caps=False, tol=(0, .05, .1)); return p


def belfry_urn():
    """Covered urn with a flame, 1.5 m high: a leafy cup, a band, a round lid."""
    return turned([(.26, 0), (.13, .13), (.14, .28), (.36, .50), (.40, .72), (.40, .84), (.33, .95), (.08, 1.10), (.12, 1.15), (.08, 1.20), (.145, 1.31), (0, 1.53)], GS, (7, 4, 0), GT - 10)


def small_urn():
    return turned([(.15, 0), (.07, .13), (.21, .28), (.235, .42), (.18, .56), (.06, .64), (.09, .74), (0, .97)], GS, (5, 4, 0), GT - 10)


def lantern_column():
    """Small Corinthian column, foot at z = 32.10; a row of leaves makes the capital."""
    p = Part(); p.bevel = 0; p._tint = 76; p.box(-.18, .18, -.18, .18, 32.10, 32.18, GS, skip="D", lod=FINE); p.revolve(Profile(.18, 32.18).to(.142, 32.30), GS, n=(7, 0, 0), caps=False, lod=FINE); p.revolve(Profile(.142, 32.28).to(.124, 34.826), GS, n=(7, 4, 3), caps=False)
    t = np.arange(7) * np.pi / 3; o = np.arange(7) % 2; L = lambda r0, r1, z0, z1: np.c_[np.cos(t) * np.where(o, r0, r1), np.sin(t) * np.where(o, r0, r1), np.where(o, z0, z1)]
    p.grid(np.stack([L(.125, .125, 34.82, 34.82), L(.13, .185, 34.95, 34.99), L(.20, .15, 35.09, 35.04), L(.14, .14, 35.13, 35.13)], 1), GS, lod=FINE, tint=GT, sharp_u=list(range(7)), sharp_v=[1, 2]); p.box(-.19, .19, -.19, .19, 35.125, 35.187, GS, skip="T", lod=FINE); p.box(-.17, .17, -.17, .17, 34.86, 35.187, GS, skip="TD", lod=(1,)); return p


def stairs(b):
    """Steps to the side doors with black railings, to the door in the rear gable and the landings of the low doors; a pair of plain rails on the steps before each side door of the tower."""
    for s in (-1, 1):
        with b.at(lod=FINE) as p: [p.handrail([(s * 6.80, y, FL), (s * 7.20, y, FL), (s * 9.895, y, -1.2105)], h=.90, r=.019, mat="paint_black", end=.25, posts=(.22, 1.85, 3.15), n=(6, 4, 4), flange=False, collide=True) for y in (TY - .95, TY + .95)]
    for s in (-1, 1):
        with b.at(s * X, -15.50, -.20, rot=90 * s) as p:
            p.steps(2.40, 7, .15, .30, "step_concrete", landing=1.15)
            with p.at(lod=FINE) as r: [r.handrail([(q, -.42, 0), (q, -1.10, 0), (q, -2.95, -.925), (q, -3.02, -1.05)], h=.90, kind="pickets", spacing=.15, mat="paint_black", collide=True) for q in (-1.13, 1.13)]
        z = -1.0 if s > 0 else -.88
        with b.at(s * X, 10.70, z, rot=90 * s) as p: p.box(-1.02, 1.02, -1.55, 0, -.5, 0, "step_concrete", skip="D", lod=MID); p.collide_box(-1.02, 1.02, -1.55, 0, -.5, 0)
    with b.at(0, YR, -.20, rot=180, tint=20) as p: p.steps(2.5, 2, .15, .34, ST, landing=1.55, sides=True)


def build():
    b = Building("glenn-memorial", "Glenn Memorial Church", osm=["way/51294626"], origin=(14.0, -236.2), angle=-78.22, floors=(-.2,))
    nave(b); portico(b); tower(b); stairs(b)
    for s in (-1, 1): b.foot_ok(11, "landing of the side stairs 1.15 m deep as on the photographs em_030right and em_3246q574gb", x=s * X, y=-15.5, r=3)
    b.note("Glenn Memorial: windows are drawn with clear small panes as on the photographs from outside; whether any of them has coloured glass was not seen.")
    b.note("Glenn Memorial: the cabinet and the cable at the north-east corner are from a photograph of 2010, the three low openings of the tower over the portico roof from an air photograph of the 1930s.")
    b.note("Glenn Memorial: the middle bays of the north side follow a photograph of the 1930s and the south side; the low doors of the seventh bay were seen only from a distance. The colour of the side doors is not known; the leaves of the tower are drawn after a photograph of 2010.")
    return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 1800), check="--check" in sys.argv)
