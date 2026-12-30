"""Callaway Memorial Center: the old Physics Building of 1919 on the Quad (south wing) and the old Chemistry Building of 1917 toward Kilgo Circle (north wing), both by Henry
Hornbostel, joined in 1993 by a link with a lobby, a tiled canopy and a curved portico. OSM way/51287336.

Frame: x runs to the right (north-east) along the Quad front, y into the building (north-west), z = world height. Roofs and eaves from the 2018 lidar; the walls from ten
photographs solved together with it (poses/callaway.json): on the Quad front neighbouring parts fit within a few cm, while the front as a whole seems
to be .2 m (.5 %) longer in the full-size originals; about 5 cm on the Kilgo front and the link, 10 cm and more in the two courts."""
import json, os, sys, zlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from kit import *
from kit.mesh import unit
from kit import classical, mesh

NAMES = {m["name"] for m in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "materials.json"), encoding="utf8"))}
first = lambda *n: next(q for q in n if q in NAMES)
CL, CN, PS, PB, PK, W, GR = "marble_slab", first("marble_mixed", "marble_calico"), first("marble_pale_rose", "marble_blush", "marble_pink"), first("marble_blush", "marble_pink"), "marble_pink", "marble_plain", "marble_grey"   # ashlar of the south and of the north wing, pale window trim and pinker bands of the south wing, pink trim of the north wing, white mouldings, grey-veined courses
ST, SM, PT = "stucco_ivory", "stucco_white", "paint_white"                                                         # old plaster basements, smooth walls of 1993, joinery
TG, TC, WD, SO, RT = first("terracotta_green", "paint_green"), "terracotta_cream", "wood_soffit", "stucco_tan", "roof_tile"
DK, BK, BR, CU, AL, BW = "bronze_dark", "paint_black", "paint_umber", first("copper_aged", "roof_copper"), "aluminium", "brick_white"    # BW: the painted brick base of the north wing
TS, TN, RM = 125, 200, "roof_membrane"                                                                                 # shades of the tiles on the south and on the newer north wing; flat roofs: pale membrane (photographs of 2024 and 2025)
LIGHT, SHADE, OLD = 150, 30, 114                                                                                    # tints: north ashlar, its painted base, old plaster

# ---- south wing (walls), north wing (walls)
XA, XB, YF, YK, AX = -38.925, 5.225, -21.38, -6.31, -16.85
NA, NB, NS, NN, XK = -19.80, 28.80, 10.05, 23.82, 4.51
BAYS = [3.555 + 3.08 * k for k in range(6)]                     # Quad windows: distances from the axis
PIT, YG = -3.75, -22.68                                         # floor of the areaway on the Quad side, middle of its kerb wall
KP = 2.853                                                      # Kilgo windows: spacing
SOF, NSOF = 11.30, 11.28                                        # soffits
TOR0, TOR1 = 2.13, 2.018                                        # lower edge of the torus moulding, south and north
PLAZA = -4.30

# ---------------------------------------------------------------------------------------------- mouldings, (out, up)
TORUS = Profile(0, 0).to(.030, 0).by(0, .034).by(.022, .010).by(0, .020).by(.018, .006).curve(.100, .090, True, 3).curve(-.075, .095, True, 3, join=True).by(-.045, .030).by(0, .055).by(-.05, .03)
TORUS1 = Profile(0, 0).to(.15, .10).to(.17, .24).to(0, .37)                                                             # the same from afar
PBASE = Profile().by(.075).by(0, .13).torus(.10, .045, 2).by(-.012, .02).cavetto(-.045, .10, 2).by(0, .04).back()
PCAP = Profile().by(.018).by(0, .03).cyma(.075, .11, True, 2).by(.012).by(0, .09).back()
PBASE1 = Profile().by(.075).by(0, .13).by(.04, .05).by(-.052, .07).by(-.045, .10).by(0, .04).back(); PCAP1 = Profile().by(.018).by(0, .03).by(.087, .11).by(0, .09).back()      # the same for the court side
MOULD = Profile().by(.018).by(0, .030).cyma(.030, .045, True, 3).by(.010).by(0, .035).back()
LEAFB = Profile(0, 0).to(.050, 0).by(.025, .045).by(0, .040).by(-.030, .030).by(0, .010).back()


def swap(pr): """The same moulding for surround(): height becomes the distance from the opening."""; q = Profile(); q.p = [(b, a) for a, b in pr.p]; q.s = list(pr.s); return q


def words(p, text, h, mat, z=0.0, y=-.004, width=None, tol=.03, bend=None, fat=0.0, lift=None):
    """Lettering like p.letters with fewer corners, for long inscriptions in small letters. bend: function of x that gives plan points and normals on a curved face;
    lift: y as a function of x and z on a domed one; fat: metres added all round, so that thin strokes stay whole at a distance."""
    G, (b0, b1), c = classical._glyphs(text, "STIXGeneral", "normal"); k = h / c; kx = k if width is None else width / (b1 - b0); x0 = -(b0 + b1) / 2 * kx
    for g in G:
        g = (g.buffer(fat / k, join_style=2) if fat else g).simplify(c * tol); R = [np.array(q.coords)[:-1] * [kx, k] + [x0, z] for q in (g.exterior, *g.interiors)]; R = [q if classical._ccw(q) == (i == 0) else q[::-1] for i, q in enumerate(R)]; V = np.vstack(R); Q, N = bend(V[:, 0]) if bend else (np.c_[V[:, 0], lift(*V.T) if lift else np.full(len(V), y)], np.broadcast_to([0, -1.0], (len(V), 2)))
        p.emit(np.c_[Q, V[:, 1]], mesh.earcut2(R), np.c_[N, np.zeros(len(V))], V, mat, lod=FINE)


def arc(cx, cz, r, a0, a1, n): t = np.radians(np.linspace(a0, a1, n + 1)); return np.c_[cx + np.cos(t) * r, cz + np.sin(t) * r]


def fence(b, path, z0, z1, closed=False):
    """Collision only: upright faces along a path (railings, ledges); they block from both sides."""
    P = [tuple(q) for q in path] + ([tuple(path[0])] if closed else [])
    for a, c in zip(P[:-1], P[1:]): b.collide_quad((*a[:2], z0), (*c[:2], z0), (*c[:2], z1), (*a[:2], z1))


def low_wall(b, path, **kw):
    """Garden wall with a plain body in the middle stage and none in the far one."""
    with b.at(0, 0, 0, lod=FINE) as p: p.garden_wall(path, **kw)
    top = np.broadcast_to(kw["top"], len(path)); h = kw["thick"] / 2; P = [np.asarray(q, float) for q in path]
    for i, (a, c) in enumerate(zip(P[:-1], P[1:])):
        d = unit(c - a); n = np.array([d[1], -d[0]]) * h; z0, za, zc = kw["base"], top[i], top[i + 1]; quads = [((a + n), (c + n), za, zc), ((c - n), (a - n), zc, za)] + [((a - n), (a + n), za, za)] * (i == 0) + [((c + n), (c - n), zc, zc)] * (i == len(P) - 2)
        for q0, q1, h0, h1 in quads: b.quad((*q0, z0), (*q1, z0), (*q1, h1), (*q0, h0), kw["mat"], lod=(1,))
        b.quad((*(a + n), za), (*(c + n), zc), (*(c - n), zc), (*(a - n), za), kw["mat"], lod=(1,))


def corner(f, end, foot, top, width, out, mat, base=None, cap=None, zcap=None):
    """Pilaster that wraps an outer corner; f is the wall whose start (0) or end (1) is the corner."""
    q = f.pier(*((0, width) if end == 0 else (f.L - width, f.L)), foot, top, out, wrap=(width, 0) if end == 0 else (0, width), mat=mat)
    if base: q.band(foot, base, mat, lod=FINE)
    if cap: q.band(zcap, cap, mat, lod=FINE)
    return q


# ---------------------------------------------------------------------------------------------- windows of the south wing
EDGE = Profile(.05, .006).to(0, .006)                                                                                       # a single face; it must run toward the opening
class Stepped(Window):
    """Window of the south wing after the full-size photograph of May 2015: the stone reveal is only `lead` deep, then white woodwork steps in to the sash, which stands almost at the jamb."""
    def __init__(self, *a, lead=.095, lip=.022, **k): self.lead, self.lip = lead, lip; super().__init__(*a, **k)
    def fill(self, p, mat):
        super().fill(p, mat); a, h, e, y, d = self.w / 2, self.h, self.lip, self.lead, self.depth; i = a - e; t = h - e
        for q in ([(-a, y, 0), (-i, y, 0), (-i, y, t), (-a, y, h)], [(i, y, 0), (a, y, 0), (a, y, h), (i, y, t)], [(-i, y, t), (i, y, t), (a, y, h), (-a, y, h)], [(-i, y, 0), (-i, d, 0), (-i, d, t), (-i, y, t)], [(i, d, 0), (i, y, 0), (i, y, t), (i, d, t)], [(-i, y, t), (-i, d, t), (i, d, t), (i, y, t)]): p.quad(*q, self.mat, lod=FINE)


class Plain(Sash):
    """The same sash with flat bars and one pane of glass each, for the narrow court where nobody comes close."""
    def fine(self, p, x0, x1, z0, z1, y, c):
        m = c.muntin; s, r = self.stile, self.rail; zm = (z0 + z1) / 2; g = y + .012; p.frame(x0, x1, z0, z1, (s, s, self.foot, s), y, y, c.mat, lod=FINE); X, Z = _lin(x0 + s, x1 - s, self.cols), _lin(z0 + self.foot, z1 - s, 2 * self.top)
        for x in X[1:-1]: p.quad((x - m / 2, y, Z[0]), (x + m / 2, y, Z[0]), (x + m / 2, y, Z[-1]), (x - m / 2, y, Z[-1]), c.mat, lod=FINE)
        for k, z in enumerate(Z[1:-1]): w = r if k == self.top - 1 else m / 2; p.quad((X[0], y - .001, z - w), (X[-1], y - .001, z - w), (X[-1], y - .001, z + w), (X[0], y - .001, z + w), c.mat, lod=FINE)
        p.panes([X[0], X[-1]], [Z[0], zm, Z[-1]], g, c.glass)


_lin = lambda a, b, n: np.linspace(a, b, n + 1)
SW = dict(frame=.045, mat=W, muntin=.027, reveal=PS, depth=.135); JO = dict(stile=.085, rail=.055, foot=.10)
SILL = dict(h=.06, out=.022, ext=.05, mat=PS)
W1 = Stepped(1.24, 2.36, Sash(3, 2, 2, **JO), surround=(EDGE, PS), use="classroom", **SW)
W2 = Stepped(1.24, 2.28, Sash(3, 2, 2, **JO), surround=(EDGE, PS), sill=SILL, use="office", **SW)
D1 = Stepped(2.00, 2.36, Sash(2, 2, 2, **{**JO, "stile": .07}), div_x=[0], mullion=.15, surround=(EDGE, PS), use="classroom", **SW)
D2 = Stepped(2.00, 2.28, Sash(2, 2, 2, **{**JO, "stile": .07}), div_x=[0], mullion=.15, surround=(EDGE, PS), sill=SILL, use="office", **SW)
K1 = Window(1.24, 2.36, Plain(3, 2, 2, **JO), surround=(EDGE, PS), use="classroom", **SW)
K2 = Window(1.24, 2.28, Plain(3, 2, 2, **JO), surround=(EDGE, PS), sill=SILL, use="office", **SW)
WB = Stepped(1.29, 1.41, Sash(3, 1, 1, stile=.07, rail=.05, foot=.09), lead=.165, frame=.045, mat=W, muntin=.028, depth=.21, use="office", lod2=False)
DB = Stepped(2.00, 1.41, Sash(2, 1, 1, stile=.065, rail=.05, foot=.09), div_x=[0], mullion=.15, lead=.165, frame=.045, mat=W, muntin=.028, depth=.21, use="office", lod2=False)
WC = Window(1.30, 1.53, Plain(3, 1, 1, stile=.05, rail=.045, foot=.07), frame=.10, mat=PT, muntin=.026, depth=.20, use="office", lod2=False)
WL = Window(1.30, 1.53, Fixed(2, 1, .05), frame=.10, mat=PT, muntin=.026, depth=.20, use="office", lod2=False)


class Palladian(Window):
    """The white three-part window under a fan of turned spokes, as in the niche over the entrance and in the middle of the court side."""
    def __init__(self, zs=3.16, rich=True, **kw):
        fan = Fan(rings=((.56, .125),), spokes=((0, .51, 15 if rich else 9, .028), (.61, 1.0, 25 if rich else 15, .028)), n=20 if rich else 12, stilt=0, bar=.38); self.rich = rich
        super().__init__(2.78, zs + 1.39, shape="round", fan=fan, div_x=[-.73, .73], mullion=.34, frame=.15, mat=W, muntin=.026, segs=(24 if rich else 16, 12, 6),
                         lights={(0, 0): Fixed(1, 5, .055), (1, 0): Fixed(3, 5, .045), (2, 0): Fixed(1, 5, .055)}, use="hall", **kw)
        self.zs = zs

    def fill(self, p, mat):
        super().fill(p, mat); y = self.depth; zs = self.zs; f = zs - .44                                                            # f: underside of the entablature
        ent = Profile().by(.03).by(0, .13).by(.012).by(0, .13).cyma(.05, .06, True, 3).by(.02).by(0, .05).by(-.03, .015).back()
        path = [(-1.39, y), (-1.39, y - .045), (-1.22, y - .045), (-1.22, y), (-.86, y), (-.86, y - .115), (-.60, y - .115), (-.60, y), (.60, y), (.60, y - .115), (.86, y - .115), (.86, y), (1.22, y), (1.22, y - .045), (1.39, y - .045), (1.39, y)]
        p.sweep(path, ent, W, z=f, lod=FINE, bevel=0); p.sweep([(-1.39, y - .02), (1.39, y - .02)], P.band(.10, .38), W, z=f, lod=(1,))
        for s in (-1, 1):
            if not self.rich: p.box(s * .74 - .085, s * .74 + .085, y - .115, y, .02, f, W, skip="BTD", lod=FINE, bevel=0); continue
            for x, half in ((s * .74, 0), (s * 1.31, 1)):                                                                          # turned colonnettes with twisted shafts; half pilasters at the walls
                if half: p.box(x - .07, x + .07, y - .045, y, .02, f, W, skip="BD", lod=FINE, bevel=0); p.box(x - .085, x + .085, y - .065, y, f - .16, f, W, skip="BT", lod=FINE, bevel=0); continue
                with p.at(x, y - .055, 0) as q:
                    q.box(-.105, .105, -.085, .05, .02, .16, W, skip="BD", lod=FINE, bevel=0)
                    q.revolve(Profile(.095, .16).to(.100, .22).to(.052, .27).to(.082, .42).to(.050, .60).to(.078, .70).to(.055, .75).to(.084, .82).to(.074, .88), W, n=(7,), caps=False, lod=FINE)
                    twist(q, .074, .88, f - .22, W)
                    q.revolve(Profile(.066, f - .22).to(.09, f - .20).to(.09, f - .175).to(.068, f - .16).to(.072, f - .10).to(.105, f - .035), W, n=(7,), caps=False, lod=FINE)
                    q.box(-.115, .115, -.10, .05, f - .035, f, W, skip="BT", lod=FINE, bevel=0)
        p.box(-1.39, 1.39, y - .05, y, 0, .055, W, skip="BD", lod=MID, bevel=0)
        n = 25; R = 1.24                                                                                                           # little knobs at the ends of the outer spokes
        for k in range(1, n if self.rich else 1): a = np.pi * k / n; c, s = np.cos(a) * (R - .055), np.sin(a) * (R - .055); h = .026; p.quad((c, y + .006, zs + s - h), (c + h, y + .006, zs + s), (c, y + .006, zs + s + h), (c - h, y + .006, zs + s), W, lod=FINE)


def twist(p, r, z0, z1, mat, n=5, turns=1.6, rows=6, ridge=.22):
    """Shaft with a spiral fluting."""
    t = np.linspace(0, 2 * np.pi, 2 * n + 1); z = np.linspace(z0, z1, rows + 1); k = np.where(np.arange(2 * n + 1) % 2 == 0, 1.0, 1 - ridge)
    P = np.array([[(np.cos(a + turns * 2 * np.pi * (h - z0) / (z1 - z0)) * r * q, np.sin(a + turns * 2 * np.pi * (h - z0) / (z1 - z0)) * r * q, h) for h in z] for a, q in zip(t, k)]); p.grid(P, mat, lod=FINE)
    p.box(-r * .9, r * .9, -r * .9, 0, .16, z1 + .18, mat, skip="BTD", lod=(1,))


NICHE = Palladian(depth=.02, reveal=W)


# ---------------------------------------------------------------------------------------------- bracketed cornice of the south wing
def scroll(rich=2):
    """Bracket of green and cream terracotta: x = 0 its middle, y = 0 the wall, z = 0 the soffit. From the eave inwards: a green volute, a cream roll, a cream plate with a green field, a second roll and
    a green lower scroll that runs down to the wall; cream edges follow the S on the face and on the sides, a cream bar lies under the soffit. rich: 2 on the Quad front, 1 on the two ends, 0 in the court."""
    p = Part(); a = .135; full = lambda R, mat, w=a, x=0.0, **k: p.grid(np.stack([np.c_[np.full(len(R), x - w), R], np.c_[np.full(len(R), x + w), R]]), mat, lod=FINE, **k)
    norm = lambda q: (lambda d: np.c_[-d[:, 1], d[:, 0]])(unit(np.gradient(q, axis=0)))                                             # out of the outline, which runs from the wall outwards
    G = np.array([(-.098, -.572), (-.112, -.47), (-.160, -.355), (-.245, -.272)] if rich > 1 else [(-.10, -.565), (-.135, -.40), (-.26, -.268)])                 # lower scroll
    R2 = np.array([(-.245, -.272), (-.272, -.302), (-.312, -.283)]); PL = np.array([(-.312, -.283), (-.502, -.292)]); R1 = np.array([(-.502, -.292), (-.546, -.318), (-.580, -.272)])
    V = np.array([(-.580, -.272), (-.690, -.318), (-.785, -.262), (-.826, -.150), (-.800, -.012)] if rich > 1 else [(-.580, -.272), (-.72, -.315), (-.822, -.18), (-.80, -.012)])   # volute
    O = np.vstack([[(0, 0), (0, -.572)], G, *([R2[1:2]] if rich > 1 else []), PL, *([R1[1:2]] if rich > 1 else []), V, [(-.80, 0)]]); q = O if rich else np.array([(0, 0), (0, -.54), (-.10, -.56), (-.14, -.39), (-.30, -.275), (-.64, -.315), (-.82, -.18), (-.80, 0)])
    for sd in (-1, 1): p.poly([(sd * a, y, z) for y, z in (q if sd < 0 else q[::-1])], TG, lod=FINE)
    if not rich: full(q[1:5], TG); full(q[4:6], TC); full(q[5:], TG)
    else:
        for R in (G, V): full(R, TC); full(R + norm(R) * .004, TG, a - .030)                                                        # cream edges, the green field between them
        if rich > 1: full(R2, TC, a - .012); full(R1, TC, a - .012)
        else: full(np.vstack([G[-1], PL[0]]), TC); full(np.vstack([PL[1], V[0]]), TC)
        full(PL, TC, a + .004); k = PL[0] + (PL[1] - PL[0]) * np.array([[.24], [.76]]) + [0, -.004]; full(k, TG, .066)
        S = np.vstack([V[::-1], G[::-1]]); c = S - norm(S) * -.050                                                                  # the band on the sides
        for sd in (-1, 1):
            x = sd * (a + .005); B = np.stack([np.c_[np.full(len(S), x), S], np.c_[np.full(len(S), x), c]]); p.grid(B if sd < 0 else B[::-1], TC, lod=FINE); k = [(x, y, z) for y, z in ((-.76, -.05), (-.02, -.05), (-.02, 0), (-.76, 0))]; p.quad(*(k if sd > 0 else k[::-1]), TC, lod=FINE)
    p.quad((-a, 0, -.52), (a, 0, -.52), (a, -.82, -.14), (-a, -.82, -.14), TC, lod=(1,))                                          # from afar: a wedge
    for sd in (-1, 1): p.poly([(sd * a, y, z) for y, z in ([(0, 0), (0, -.52), (-.82, -.14)] if sd < 0 else [(-.82, -.14), (0, -.52), (0, 0)])], TG, lod=(1,))
    return p


def coffer(w=.78, d=.74, gap=.965, depth=.95):
    """Sunk soffit panel between two brackets: tan frame and a dark brown step; the panel itself is the common soffit .08 above."""
    p = Part(); c = -(depth + .02) / 2 - .02; O = [(-gap / 2, -depth), (gap / 2, -depth), (gap / 2, 0), (-gap / 2, 0)]; A = [(-w / 2, c - d / 2), (w / 2, c - d / 2), (w / 2, c + d / 2), (-w / 2, c + d / 2)]; e = .10; B = [(-w / 2 + e, c - d / 2 + e), (w / 2 - e, c - d / 2 + e), (w / 2 - e, c + d / 2 - e), (-w / 2 + e, c + d / 2 - e)]
    for k in range(4):
        j = (k + 1) % 4; p.quad((*O[j], 0), (*O[k], 0), (*A[k], 0), (*A[j], 0), SO, lod=FINE, tint=96); p.quad((*A[j], 0), (*A[k], 0), (*B[k], .08), (*B[j], .08), "stucco_brown", lod=FINE, tint=4)
    return p


def vent(open_):
    """Framed opening in the green frieze: straight sides, a round lower end, open or closed in green by turns."""
    p = Part(); t = np.radians([180, 225, 270, 315, 360]); U = lambda r: [(-r, .30), *zip(np.cos(t) * r, .105 + np.sin(t) * r), (r, .30)]; O, I = U(.112), U(.060)
    p.grid(np.stack([[(x, -.024, z) for x, z in O], [(x, -.024, z) for x, z in I]], 1), TC, lod=FINE); p.poly([(x, -.012, z) for x, z in I], "shadow_void" if open_ else TG, lod=FINE); return p


def rope(b, path, z, out, r=.045, step=.11, strands=True):
    """Twisted rope moulding: half round with slanting cream strands on a dark ground."""
    b.sweep(path, Profile(0, 0).to(out, 0).to(out + r, r * .9).to(out + r * .6, 2 * r).back(), TG, z=z, lod=MID)
    if not strands: return
    for a, c in zip(path[:-1], path[1:]):
        a, c = np.asarray(a, float), np.asarray(c, float); L = np.linalg.norm(c - a); d = (c - a) / L; n = np.array([d[1], -d[0]]); m = max(1, int(L / step)); u = (np.arange(m) + .5) * L / m; k = L / m * .32; s = step * .30
        at = lambda uu, q: np.c_[a + d * uu[:, None] + n * (out + r * q + .0027), np.full(m, z + r * .9 * q - .003)]; P = np.stack([at(u - s - k, .03), at(u - s + k, .03), at(u + s + k, .97), at(u + s - k, .97)], 1).reshape(-1, 3)
        b.emit(P, (np.array([[0, 1, 2], [0, 2, 3]])[None] + np.arange(m)[:, None, None] * 4).reshape(-1, 3), np.tile([*(n * .669), -.743], (4 * m, 1)), P[:, [0, 2]], TC, lod=FINE)


def ridges(r, piece=1.6):
    """Ridge and hip tiles, longer and plainer than the kit's: nobody comes near them."""
    L = r.lines(tiled=True)
    for a, c in L["ridge"] + L["hip"]: r._cap(a, c, piece=piece, seg=2)


def cornice(b, w, r):
    r.eaves(w, slope=False, drop=r.z - SOF - .08, mat=SO, fascia=Profile(-.02, -.08).to(-.006, -.08).to(-.006, -.02).to(-.02, -.02), fascia_mat=SO)
    ring = offset_ring(w.pts, .97); board = Profile(-.06, 0).to(.012, 0).by(0, .022).by(-.012).by(0, .125); crown = Profile(-.002, .147).by(.022).by(0, .015).cyma(.12, .075, False, 3).by(.012).by(0, .02).to(.216, .318).back(-.06)
    b.sweep(ring, board, SO, z=11.16, closed=True, tol=(0, .02, .3), lod=MID, tint=80); b.sweep(ring, crown, SO, z=11.16, closed=True, tol=(0, .02, .3), tint=112); b.sweep(ring, Profile(.004, .030).to(.004, .140), "stucco_brown", z=11.16, closed=True, lod=MID, tint=0); b.sweep(ring, Profile(.016, -.002).to(.016, .024), TC, z=11.16, closed=True, lod=FINE)
    for q in ([(XA, YK), (XA, YF), (XB, YF), (XB, YK)], [(-3.10, YK), (XA, YK)]):                                                 # the court side ends at the link
        b.sweep(q, MOULD, TC, z=10.65, lod=MID); b.sweep(q, LEAFB, TG, z=10.76, lod=MID); rope(b, q, 10.885, .055, strands=len(q) > 2)
        b.sweep(q, Profile().by(.045).by(0, .03).by(-.02, .015).back(), TC, z=11.255, lod=FINE)
    B, B1, D, C, V = scroll(2), scroll(1), scroll(0), {}, [vent(True), vent(False)]
    def side(p, us, lo, hi, first=0, rich=1):
        """Brackets at us, coffers and vents between them; lo, hi: where the plain soffit begins and ends."""
        for u in us: p.put((D, B1, B)[rich], u, 0, SOF, col=False, lod=ALL if rich else FINE)
        if not rich: p.quad((hi, -.97, SOF), (lo, -.97, SOF), (lo, 0, SOF), (hi, 0, SOF), SO, lod=FINE, tint=96); return
        for i, (a, c) in enumerate(zip(us[:-1], us[1:])):
            g = round(c - a, 3); C.setdefault(g, coffer(w=min(.78, g - .40), gap=g, depth=.97)); p.put(C[g], (a + c) / 2, 0, SOF, col=False); p.put(V[(min(i, len(us) - 2 - i) + first) % 2], (a + c) / 2, 0, 10.982, col=False)
        for a, c in ((lo, us[0]), (us[-1], hi)):
            if c - a > .02: p.quad((c, -.97, SOF), (a, -.97, SOF), (a, 0, SOF), (c, 0, SOF), SO, lod=FINE, tint=96)
    U = np.linspace(.135, 44.015, 37)                                                                                             # both photographs of 2015, unrolled along the eave
    with b.at(XA, YF, 0) as p: side(p, U, 0, 44.15, rich=2)
    L = YK - YF; us = list(np.linspace(.135, L - .135, 13))
    with b.at(XB, YF, 0, rot=90) as p: side(p, us, 0, L)
    with b.at(XA, YK, 0, rot=270) as p: side(p, us, 0, L, 1)
    ub = [u for u in U if u > XB + 3.10 + .15]
    with b.at(XB, YK, 0, rot=180) as p: side(p, ub, XB + 3.10, 44.15, 1, 0)
    Q = coffer(w=.66, d=.66, gap=.97, depth=.97)                                                                                      # a square coffer over each outer corner
    for x, y, rot in ((XA, YF, 0), (XB, YF, 90), (XB, YK, 180), (XA, YK, 270)):
        with b.at(x, y, SOF, rot=rot) as p: p.put(Q, -.485, 0, 0, col=False); p.quad((0, -.97, 0), (-.97, -.97, 0), (-.97, 0, 0), (0, 0, 0), SO, lod=(1,), tint=96)
    b.note("Callaway: rhythm of the eave brackets is measured on the Quad front and at both its corners; the court side repeats it.")


# ---------------------------------------------------------------------------------------------- south wing
def south(b):
    w = b.walls([(XA, YF), (XB, YF), (XB, YK), (XA, YK)], z1=SOF + .08, z0=[-.02, -2.7, -4.6, -1.7], mat=CL, name="south", uv0=(0, .045)); F, E, K, S = w
    for f in w: f.zone(-9, 1.84, ST, OLD); f.zone(1.84, TOR0 + .02, GR); f.zone(3.34, 3.765, PB); f.zone(10.07, 10.70, PS, 60); f.zone(10.70, 12, TG)
    ux, uy = (lambda f, x: f.u_of(x, f.a[1])), (lambda f, y: f.u_of(f.a[0], y))
    # ---- Quad front
    for s in (-1, 1):
        for d in BAYS: u = ux(F, AX + s * d); F.put(W2, u, 7.77); F.put(W1, u, 3.79); F.put(WB, u, .42)
    # ---- the two ends: single, double, single
    for f, Y in ((E, (-19.38, -13.85, -10.10)), (S, (-17.55, -13.80, -10.10))):
        for y, a, c, d in zip(Y, (W2, D2, W2), (W1, D1, W1), (WB, DB, WB)): u = uy(f, y); f.put(a, u, 7.77); f.put(c, u, 3.79); f.put(d, u, .42)
    for s in (-1, 1):
        for d in BAYS[:-1]:
            with F.on(ux(F, AX + s * (d + 1.54))) as p: p.quad((-.625, -.003, .60), (.625, -.003, .60), (.625, -.003, 1.58), (-.625, -.003, 1.58), ST, lod=FINE, tint=OLD - 7)   # fields of rougher plaster (photograph of May 2015)
    b.note("Callaway: the rear window of the south-west end and the basement windows of both ends are not seen on any photograph; they follow the other end and the rows above them.")
    # ---- court side
    for x in (-7.135, -10.215, -13.295, -20.405, -23.485, -26.565, -29.645, -32.725, -35.805): K.put(K2, ux(K, x), 7.77); K.put(K1, ux(K, x), 3.79)
    n = K.recess(Void(2.78, 5.76, shape="round", depth=.34, passage=False, reveal=PB, surround=(EDGE, PB), segs=(16, 10, 4)), ux(K, AX), 3.79); n.zone(0, 12, PB); n.put(Palladian(rich=False, depth=.02, reveal=W), n.L / 2, 5.0)
    with n.on(n.L / 2) as p:
        for x in (-.74, .74): p.box(x - .012, x + .012, -.004, 0, 3.80, 4.93, "sign_dark", skip="BTD", lod=FINE)
        p.box(-1.39, 1.39, -.035, 0, 4.93, 5.0, PS, skip="B", lod=MID)
    for x in (AX, -20.41, -23.485, -26.565, -29.645, -32.725, -35.805):
        K.put(WC, ux(K, x), .23)
        if -29 < x < AX - 1: K.put(WC, ux(K, x), -2.95)                                                                             # farther out the ground of the court rises over them
    for x in (-18.63, -21.95, -25.02, -28.10, -31.18, -34.26):
        with K.on(ux(K, x)) as p: p.box(-.35, .35, -.012, 0, -4.4, 1.84, GR, skip="BTD", lod=MID, bevel=0)
    b.note("Callaway, court side of the south wing: five bays next to the link are measured on one photograph, those farther south-west continue the rhythm; the lower row of basement windows is only partly seen.")
    # ---- mouldings
    fil = Profile().by(.022).by(0, .026).by(-.012, .012).back(); w.band(3.758, fil, PS, lod=FINE)
    b.sweep([(XB, YF), (XB, YK), (XA, YK), (XA, YF)], TORUS, W, z=TOR0, cut=((1, 1, 0), (1, -1, 0)), bevel=0, lod=FINE); b.sweep([(XB, YF), (XB, YK), (XA, YK), (XA, YF)], TORUS1, W, z=TOR0, lod=(1,))
    for f, e in ((F, 0), (F, 1), (K, 0), (K, 1)): corner(f, e, TOR0 + .37, 10.65, .92, .04, PS, PBASE if f is F else PBASE1, PCAP if f is F else PCAP1, 9.95)
    q = K.pier(ux(K, -3.40), ux(K, -4.70), TOR0 + .37, 10.65, .04, mat=PS); q.band(TOR0 + .37, PBASE1, PS, lod=FINE); q.band(9.95, PCAP1, PS, lod=FINE)
    frieze(w); course(w); b.note("Callaway: the slabs of the frieze under the eave alternate as in the photograph of May 2015 between x -22 and -7; elsewhere their order is a guess.")
    # ---- downpipes: out of the soffit, back to the wall, over the torus
    for f, u in [(F, ux(F, AX + s * d)) for s in (-1, 1) for d in (5.37, 14.33)] + [(K, ux(K, x)) for x in (-11.60, -31.18)]:
        with f.on(u) as p: drain(p, PIT + .02 if f is F else -4.0, 10.55, .055, .10, (2.60, .15), (8.90, 4.70)); p.pipe([(0, -.10, 10.53), (0, -.15, 10.67), (0, -.46, 10.79), (0, -.50, 10.88), (0, -.50, SOF + .06)], .055, BR, n=(8, 4, 0), caps=False)
    with F.on(ux(F, -19.10), 8.42) as p:                                                                                          # floodlight beside the arch
        p.box(-.05, .05, -.12, 0, -.06, .06, PT, skip="B", lod=FINE)
        with p.at(0, -.13, 0, tilt=(-18, 0)) as q: q.box(-.15, .15, -.27, 0, -.24, .24, PT, lod=MID, bevel=0); q.quad((-.125, -.272, -.215), (.125, -.272, -.215), (.125, -.272, .215), (-.125, -.272, .215), "glass_frosted", lod=FINE); q.box(-.03, .03, -.17, -.10, .24, .30, BK, skip="D", lod=FINE)
    return w


def frieze(w):
    """Slabs of the frieze under the eave, grey-veined and pinkish brown by turns."""
    known = ((-21.9, "g"), (-20.6, "b"), (-19.4, "g"), (-18.1, "p"), (-16.9, "g"), (-15.9, "g"), (-15.1, "p"), (-13.9, "g"), (-13.1, "b"), (-11.9, "l"), (-10.7, "b"), (-9.0, "g"), (-8.0, "g"), (-7.0, "p"))
    rng = np.random.default_rng(11); VE = first("marble_veined", GR); kind = dict(g=(VE, 60, 108), l=(VE, 128, 150), p=(PS, 52, 92), b=(PS, 6, 42))
    def fill(a, c, last):
        n = max(1, int(round((c - a) / 1.30))); t = np.linspace(a, c, n + 1); t[1:-1] += rng.uniform(-.2, .2, n - 1); out = []
        for q in t[:-1]: last = str(rng.choice([k for k in "gggggpbl" if k != last or k == "g"])); out.append((float(q), last))
        return out
    for i, f in enumerate(w):
        a, c = .92, f.L - (.92 if i != 2 else 1e-3); a = a if i != 2 else f.u_of(-3.12, f.a[1])
        S = fill(a, f.u_of(known[0][0], YF), "g") + [(f.u_of(x, YF), k) for x, k in known] if i == 0 else fill(a, c - .92 * (i == 2), "p")
        if i == 0: S = S[:-1] + fill(S[-1][0], c, "g")
        U = [q for q, _ in S] + [c - .92 * (i == 2)]
        with f.on(0) as p:
            for (u0, k), u1 in zip(S, U[1:]):
                mat, t0, t1 = kind[k]; L = u1 - u0 - .006; o = np.array([(int(rng.integers(0, 24)) + .5) * 1.75 - L / 2, int(rng.integers(0, 12)) * 2 * .9733 + .17]); q = np.array([(0, 0), (L, 0), (L, .624), (0, .624)])
                p.poly([(u0 + .003 + x, -.005, 10.073 + z) for x, z in q], mat, lod=FINE, tint=int(rng.integers(t0, t1)), uv=q + o)


def course(w):
    """Slabs of the string course under the windows, 1.6 to 2.6 m long, some much paler than the others (photograph of May 2015)."""
    rng = np.random.default_rng(4)
    for i, f in enumerate(w):
        a, c = .92, f.L - .92; n = int((c - a) / 2.1); t = np.linspace(a, c, n + 1); t[1:-1] += rng.uniform(-.3, .3, n - 1)
        with f.on(0) as p:
            for u0, u1 in zip(t[:-1], t[1:]):
                if i == 2 and u1 < f.u_of(-3.2, f.a[1]) or rng.random() < .45: continue
                if i == 0 and u1 > 20.655 and u0 < 23.495:                                                                          # not across the entrance
                    if u0 < 20.655: u1 = 20.655
                    elif u1 > 23.495: u0 = 23.495
                    else: continue
                q = np.array([(0, 0), (u1 - u0, 0), (u1 - u0, .414), (0, .414)]); p.poly([(u0 + x, -.004, 3.343 + z) for x, z in q], PS, lod=FINE, tint=int(rng.integers(118, 140)), uv=q[:, ::1] + rng.uniform(0, 30, 2))


def drain(p, z0, z1, r, off, jog, lugs):
    """Plain round downpipe as on the Quad front: no straps, only small lugs at one side."""
    p.pipe([(0, -off, z1), (0, -off, jog[0] + .12), (0, -off - jog[1], jog[0] - .05), (0, -off - jog[1], z0)], r, BR, n=(8, 0, 0), caps=False); p.box(-r, r, -off - r, -off + r, z0, z1, BR, skip="TDB", lod=(1,))
    for z in lugs: p.box(r * .7, r + .035, -off - .02, -off + .03, z - .035, z + .035, BR, skip="LB", lod=FINE, bevel=0)


def south_roof(b, w):
    """Hipped tile roof with a pale gutter behind the lowest tiles. The court half is cut open for a flat deck; a long glass roof on low ribs stands at its south-west end (aerial photographs of 2005 and 2025, lidar 2018)."""
    x0, x1, y0, y1, zd = -25.15, -3.12, -13.40, -6.12, 14.25; r = b.roof(offset_ring(w.pts, 1.19), z=11.48, stages=[stage(run=.58, rise=.095), stage(run=.42, rise=.141, mat="roof_membrane_grey"), stage(pitch=20.7)], mat=RT, tint=TS, tiles=False, caps=False, holes=[[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]); ridges(r); cornice(b, w, r)
    F_ = r.facets; r.facets = [f for f in F_ if f["e"] != 2]; r._tile_edges(2); r.facets = F_                                        # real tile ends on three sides, none over the narrow court
    b.box(x0, x1, y0, y1, 11.66, zd, SM, skip="DTF", lod=ALL, bevel=0); b.quad((x1, y0, zd), (x0, y0, zd), (x0, y0, zd + .24), (x1, y0, zd + .24), RM, tint=230, lod=MID)                              # walls of the deck, sheet turned up against the ridge
    [b.poly([(x0, y_, zd), (x1, y_, zd), (x1, y1, zd), (x0, y1, zd)], "roof_membrane_grey", tint=120, lod=lv) for y_, lv in ((y0 + .36, MID), (y0, FAR))]; b.poly([(x0, y0, zd), (x1, y0, zd), (x1, y0 + .36, zd), (x0, y0 + .36, zd)], RM, tint=235, lod=MID)
    b.sweep([(x1, y1), (x0, y1), (x0, y0)], Profile(-.24, 0).to(.04, 0).by(0, .07).to(-.24, .07).to(-.24, 0), "metal_panel_light", z=zd, lod=MID)
    a, c, m, yb, ze, zr = -32.25, -29.70, -30.98, -6.95, 14.36, 14.67; ym = -13.86; h = lambda x, y: min(r.height(x, y), ze) - .05                                                                     # the glass roof: eaves, ridge; it runs out at the ridge of the tiles
    for x, ya, k in ((c, -13.12, 1), (a, -13.05, -1)):
        turn = lambda q: q if k > 0 else q[::-1]; b.poly(turn([(x, ya, h(x, ya)), (x, yb, h(x, yb)), (x, yb, ze), (x, ya, ze)]), "metal_taupe_light", tint=150); b.poly(turn([(x, ya, ze), (x, yb, ze), (m, yb, zr), (m, ym, zr)]), "glass_blue")
        b.poly(turn([(m, ym, zr - .14), (x, ya, ze - .12), (x, ya, ze), (m, ym, zr)]), "metal_taupe_light", tint=190, lod=MID)
        for y in np.linspace(ya + .10, yb - .10, 18): b.poly(turn([(x + k * .02, y - .02, ze + .02), (x + k * .02, y + .02, ze + .02), (m, y + .02, zr + .025), (m, y - .02, zr + .025)]), "metal_taupe_light", tint=190, lod=FINE)
    b.poly([(c, yb, h(c, yb)), (a, yb, h(a, yb)), (a, yb, ze), (m, yb, zr), (c, yb, ze)], "metal_taupe_light", tint=150)
    b.quad((m - .06, ym, zr + .035), (m + .06, ym, zr + .035), (m + .06, yb, zr + .035), (m - .06, yb, zr + .035), "metal_taupe_light", tint=190, lod=MID)
    return r


# ---------------------------------------------------------------------------------------------- the entrance on the Quad
def leaves():
    """Acanthus leaf at one side of the lettered disc: folds that run from below the disc outwards and up, swell and curl over at the notched rim (full-size photographs of May and December 2015)."""
    p = Part(); K = 5; deg = np.linspace(58, -4, 4 * K + 1); th = np.radians(deg); k = np.arange(4 * K + 1) % 4; h = np.choose(k, (0, .86, 1, .72)); R = np.interp(deg, [-4, 8, 16, 22, 28, 34, 42, 52, 58], [.43, .47, .55, .63, .69, .66, .57, .48, .43])
    G = np.stack([np.c_[np.cos(th) * R * (a + (c - a) * h), -(v + (u - v) * h), -.36 + np.sin(th) * R * (a + (c - a) * h)] for a, c, v, u in ((0, 0, .05, .05), (.62, .62, .09, .105), (.74, .87, .075, .165), (.79, 1, .037, .10))], 1); p.grid(G, W, sharp_u=list(range(4, 4 * K, 4)), lod=FINE)
    p.plate([(0, -.36), (.43, -.36), (.61, -.04), (.42, .02), (.20, -.05)], .06, W, lod=(1,), bevel=0); return p


def entrance(b, w):
    F = w[0]; u = F.u_of(AX, YF); y0 = YF; fl = .60
    # ---- the passage and its glass door
    n = F.recess(Void(2.14, 4.23 - fl, depth=1.0, reveal=PK), u, fl); n.zone(-9, 9, PK)
    n.put(seal(Door(1.84, 2.41, leaves=2, leaf=Leaf("gg", (.62,), stile=.085, kick=.12, handle="bar", hmat=AL, plate=False, closer=True), frame=.055, mat=PT, glass="glass_window", depth=.03, use="lobby", button=False, reader=False)), n.L / 2, fl)
    with n.on(n.L / 2) as p:
        for z, h, t, wd in ((4.02, .065, "THE", None), (3.80, .115, "LOULA WALKER", 1.42), (3.655, .065, "AND", None), (3.455, .115, "ELY REEVES", 1.12), (3.265, .11, "CALLAWAY SR.", 1.36), (3.115, .072, "MEMORIAL CENTER", 1.20)): words(p, t, h, DK, z=z, width=wd, tol=.085, fat=.0014)
    with F.on(u) as p:
        for s in (-1, 1):
            x = s * 1.07; e = -s * .004; a, c = (.66, .96); q = [(x + e, a, fl), (x + e, c, fl), (x + e, c, 4.23), (x + e, a, 4.23)]; p.quad(*(q if s < 0 else q[::-1]), GR, lod=FINE)
            q = [(x + e, .49, fl), (x + e, .505, fl), (x + e, .505, 4.23), (x + e, .49, 4.23)]; p.quad(*(q if s < 0 else q[::-1]), "sign_dark", lod=FINE)
        # ---- flat grey frame, lettered disc between two leaf sprays, ledge under the niche
        p.plate([(1.07, fl), (1.42, fl), (1.42, 4.53), (-1.42, 4.53), (-1.42, fl), (-1.07, fl), (-1.07, 4.23), (1.07, 4.23)], .035, GR, lod=MID, bevel=0)
        p.box(-1.52, 1.52, -.012, 0, 4.90, 5.0, GR, skip="B", lod=MID, bevel=0)
        with p.at(0, 0, 4.59) as q:                                                                                                  # a lens of blue-grey marble in a white rim, 0.57 m across
            R, r, y0, H = .283, .257, -.165, .115; dome = lambda x, z: y0 - H * np.sqrt(np.clip(1 - (x * x + z * z) / r ** 2, .02, 1))
            for lv, m, e in ((FINE, 24, (0, .32, .72, 1.12, np.pi / 2)), ((1,), 8, (0, np.pi / 2))):
                a = np.linspace(0, 2 * np.pi, m + 1); ring = lambda rr, y: np.c_[np.cos(a) * rr, np.full(m + 1, y), np.sin(a) * rr]; L = np.stack([ring(r * np.cos(k), y0 - H * np.sin(k)) for k in e], 1)
                q.grid(np.stack([ring(R, -.03), ring(R, y0 + .010), ring(r - .003, y0)], 1), W, sharp_v=[1], lod=lv); q.grid(L, GR, uv=L[..., [0, 2]] + (3.1, 1.7), lod=lv, tint=236)
            words(q, "CALLAWAY", .072, first("paint_grey", "sign_dark"), z=-.04, width=.46, lift=lambda x, z: dome(x, z) - .0035, fat=.0012); q.put(leaves(), 0, 0, 0); q.put(leaves(), 0, 0, 0, mirror=True)
    b.surround([(XB, TOR0), (AX + 1.42, TOR0), (AX + 1.42, 4.53), (AX - 1.42, 4.53), (AX - 1.42, TOR0), (XA, TOR0)], swap(TORUS), W, y=YF, lod=FINE, cut=((1, 1, 0), (1, -1, 0)))   # the torus turns up round the door
    for x0, x1 in ((XA, AX - 1.42), (AX + 1.42, XB)): b.sweep([(x0, YF), (x1, YF)], TORUS1, W, z=TOR0, lod=(1,))
    # ---- the niche above
    n = F.recess(Void(2.78, 4.55, shape="round", depth=1.10, passage=False, reveal=PB, surround=(P.flat(.035, .006), PB), segs=(24, 10, 4)), u, 5.0); n.zone(0, 12, PB); n.put(NICHE, n.L / 2, 5.0)
    with F.on(u) as p:
        for s in (-1, 1): q = [(s * 1.387, .55, 5.0), (s * 1.387, .562, 5.0), (s * 1.387, .562, 8.16), (s * 1.387, .55, 8.16)]; p.quad(*(q if s < 0 else q[::-1]), "sign_dark", lod=FINE)
    # ---- steps, kerb walls, bridge
    a = 1.975; lv = ((-24.95, .33), (-22.90, .47), (-21.62, fl))
    for (ya, z), yb in zip(lv, (-22.90, -21.62, YF + .02)): b.box(AX - (a if ya < -22 else 1.42), AX + (a if ya < -22 else 1.42), ya, yb, -.6, z, GR if ya < -24 or ya > -22 else "step_concrete", skip="DB", collide=True, top="step_concrete" if ya < -22 else None)
    b.quad((AX - a, -24.95, .336), (AX + a, -24.95, .336), (AX + a, -24.60, .336), (AX - a, -24.60, .336), GR, lod=FINE)
    b.box(AX - 1.07, AX + 1.07, YF + .018, YF + 1.0, fl - .03, fl + .012, "slate_paving" if "slate_paving" in NAMES else W, skip="DBLR", bevel=0, lod=MID); b.collide_quad((AX - 1.07, YF, fl), (AX + 1.07, YF, fl), (AX + 1.07, YF + 1.0, fl), (AX - 1.07, YF + 1.0, fl))
    for s in (-1, 1):
        x0, x1 = sorted((AX + s * 1.975, AX + s * 2.425)); b.box(x0, x1, -25.15, -22.85, -.5, .50, ST, skip="D", collide=True, tint=OLD); b.box(x0, x1, -22.85, YF, PIT - .25, .47, ST, skip="DB", tint=OLD, lod=MID)
    with b.at(AX - 2.72, -24.55, 0) as p: p.slab([(.33, -.4), (.33, .72), (-.33, .47), (-.33, -.4)], -.29, .29, GR, lod=MID); p.collide_box(-.29, .29, -.33, .33, -.4, .6)
    b.note("Callaway: steps and kerb walls of the Quad entrance are measured to about 10 cm; the depth of the middle step is a guess, bushes hide it.")


def areaway(b):
    """The open areaway along the Quad basement, 1.2 m wide and 3.8 m deep in the survey: kerb wall, black pipe railing with a saw-tooth strip, bridge to the door."""
    f = b.walls([(XA, YF), (XB, YF)], z1=0.0, z0=PIT - .25, mat=ST, tint=OLD, closed=False, lod=FINE, collide=False, shadow=False, name="areaway")[0]                  # the wall below the lawn; from afar a lid of dark concrete lies over it
    for s in (-1, 1):
        for d in BAYS: f.put(WL, f.u_of(AX + s * d, YF), -2.95)
    for s, posts in ((1, (-36.1, -33.65, -31.2, -28.8, -26.3, -23.9, -21.4)), (-1, (.6, -2.0, -4.55, -6.95, -9.45, -11.9))):
        far, e, br = (XA + .30 if s > 0 else XB - .50), AX - s * 2.20, AX - s * 2.425; x0, x1 = sorted((far, br))                                             # end wall, middle of the bridge's kerb, its face
        for lv, lo in ((FINE, PIT - .25), ((1,), -.8)):
            b.box(*sorted((far - s * .1, e)), YG - .10, YG + .10, lo, .30, ST, skip="D", lod=lv, tint=OLD); b.box(far - .1, far + .1, YG + .10, YF, lo, .30, ST, skip="DFB", lod=lv, tint=OLD)
        b.quad((x0, YG + .1, PIT), (x1, YG + .1, PIT), (x1, YF, PIT), (x0, YF, PIT), "concrete_smooth", lod=FINE); b.quad((x0, YG + .1, -.35), (x1, YG + .1, -.35), (x1, YF, -.35), (x0, YF, -.35), "concrete_formed", tint=20, lod=COARSE)
        b.quad((x0, YF, -.37), (x1, YF, -.37), (x1, YF, .02), (x0, YF, .02), ST, tint=OLD, lod=(1,))                                                                  # the wall between that lid and the facade
        for t in (.3, .75):
            with b.at(x0 + (x1 - x0) * t, YF - .55, PIT) as p: p.area_drain(.30)
        b.pit([(x0 - .1, YG), (x1 + .1, YG), (x1 + .1, YF + .5), (x0 - .1, YF + .5)], PIT - .2)
        xs = [far, *posts]; y = YG; q = xs[-1] + s * .30
        for h, r in ((1.30, .030), (.82, .027)): b.pipe([(far, YF - .02, h), (far, y, h), (q, y, h)], r, BK, n=(8, 4, 0), caps=False)
        for x in xs: b.pipe([(x, y, .30), (x, y, 1.30)], .027, BK, n=(6, 0, 0), caps=False); b.box(x - .05, x + .05, y - .05, y + .05, .30, .322, BK, skip="D", lod=FINE); [b.box(x - .042, x + .042, y - .034, y + .034, h - .034, h + .034, BK, skip="BD", lod=FINE, bevel=0) for h in (1.30, .82)]
        # ---- beside the entrance the rail rises and returns along the bridge to the wall
        for h0, h1 in ((1.30, 1.62), (.82, 1.10)):
            for n_, sd in ((6, (8, 0, 0)), (2, (0, 4 if h0 > 1 else 0, 0))): t = np.linspace(0, 1, n_); b.pipe([(q + (e - q) * k, y, h0 + (h1 - h0) * (3 * k * k - 2 * k ** 3)) for k in t] + [(e, YF - .02, h1)], .028, BK, n=sd, caps=False)
        b.pipe([(e, y, .47), (e, y, 1.62)], .028, BK, n=(8, 4, 0), caps=False); b.pipe([(e, YF - .02, .50), (e, y, .50)], .025, BK, n=(6, 0, 0), caps=False); b.pipe([(e, YF - .06, 1.60), (e, YF - .62, .50)], .02, BK, n=(6, 4, 0), caps=False); b.pipe([(e, YF - .06, 1.08), (e, YF - .34, .50)], .02, BK, n=(6, 0, 0), caps=False)
        def spikes(q0, q1, face):
            """The saw-tooth strip on the rails, against birds: studs 25 mm high every 56 mm."""
            q0, q1 = np.array(q0, float), np.array(q1, float); L = np.linalg.norm(q1 - q0); n = int(L / .056); c = q0 + (q1 - q0) * ((np.arange(n) + .5) / n)[:, None]; g = (q1 - q0) / L * .0135; V = np.concatenate([c - g, c + g, c + [0, 0, .034]]); i = np.arange(n); I = np.c_[i, i + n, i + 2 * n]
            m = np.cross(V[n] - V[0], [0, 0, 1.0]); I = I if m @ face > 0 else I[:, [1, 0, 2]]; b.emit(V, I, np.broadcast_to(np.array(face, float), V.shape), V[:, [0, 2]] + V[:, [1, 1]], BK, lod=FINE)
        spikes((xs[0], y, 1.322), (xs[-1], y, 1.322), (0, -1, 0)); [spikes((e, y, h), (e, YF - .05, h), (k, 0, 0)) for h in (1.64, 1.12) for k in (-1, 1)]
        fence(b, [(far, YF), (far, y), (e, y), (e, YF)], -.2, 2.0)
    b.note("Callaway: the areaway before the Quad basement is measured in the survey (1.2 m wide, floor 3.8 m below the lawn); the windows inside it, its end walls and drains are guesses after the court side.")
    b.foot_ok(4, "the upper basement windows stand 0.5 m above the bed, photo tour_8195_The_Quad", x=-36.3, y=-21.1, r=3); b.foot_ok(4, "like the basement windows of the Quad front, photo tour_8195_The_Quad", x=-38.7, y=-14, r=7)


# ---------------------------------------------------------------------------------------------- north wing
NW = dict(mat=DK, glass="glass_dark", muntin=.03, reveal=PK, depth=.20, use="office")
BAR = lambda h, t: dict(div_z=[h - t], mullion=.055, frame=.065)
FX = Fixed(1, 1, .03)
S24 = Profile(.24, .012).to(0, .012)
N3 = Window(1.25, 1.909, FX, surround=(S24, PK), sill=dict(h=.17, out=.03, ext=.24, mat=PK), **BAR(1.909, .47), **NW)
N2 = Window(1.25, 2.348, FX, surround=(S24, PK), **BAR(2.348, .57), **NW)
NG = dict(mat=DK, glass="glass_dark", depth=.26, use="classroom")
B1 = Window(1.48, 1.827, FX, frame=.065, **NG); B0 = Window(1.48, 2.11, FX, **BAR(2.11, .70), **NG, lod2=False)
C1 = Window(.896, 1.827, FX, frame=.065, **NG); C0 = Window(.896, 2.11, FX, **BAR(2.11, .70), **NG, lod2=False)
BS = Window(1.48, 1.40, FX, **BAR(1.40, .45), **NG, lod2=False)                                  # a shorter one where the ground is higher; not on any photograph
BLIND = Panel(1.48, 2.11, BW, .14)
WIDE3 = Window(2.03, 1.909, FX, surround=(S24, PK), sill=dict(h=.17, out=.03, ext=.24, mat=PK), **BAR(1.909, .47), **NW)
WIDE2 = Window(2.03, 2.348, FX, surround=(S24, PK), **BAR(2.348, .57), **NW)


class Hooded(Window):
    """The three middle windows of the second floor: moulded surround with ears, frieze and a cornice, over the middle one a pediment."""
    def __init__(self, tri): self.tri = tri; super().__init__(1.25, 2.348, FX, **BAR(2.348, .57), **NW)
    def fill(self, p, mat):
        super().fill(p, mat); a, h = self.w / 2, self.h; pr = Profile(0, .004).to(.012, .022).to(.135, .022).to(.140, .036).to(.200, .036).to(.215, .055).to(.24, .055).to(.24, 0)
        e = .055; k = h - .16; path = [(a, 0), (a, h), (-a, h), (-a, 0)]; p.surround(path, pr, PK, lod=FINE, bevel=0); p.surround(path, Profile(0, .05).to(.24, .05).to(.24, 0), PK, lod=(1,), bevel=0)
        for s in (-1, 1): x0, x1 = sorted((s * (a + .235), s * (a + .24 + e))); p.box(x0, x1, -.055, 0, k, h + .24, PK, skip="B", lod=FINE, bevel=0)
        z = h + .24; p.box(-a - .21, a + .21, -.045, 0, z, z + .17, PK, skip="BT", lod=MID, bevel=0); c = Profile().by(.05).by(0, .03).by(.03, .03).by(.09).by(0, .085).by(.015).by(.055, .055).by(0, .02).back(); t = z + .17
        p.sweep([(-a - .24, 0), (-a - .24, -.02), (a + .24, -.02), (a + .24, 0)], c, PK, z=t, lod=MID, bevel=0)
        if self.tri:
            hc = c.height; H = .36; b = a + .24 + .24; p.poly([(-b, -.04, t + hc), (b, -.04, t + hc), (0, -.04, t + hc + H)], PK, lod=MID); p.sweep([(-b, 0, t + hc - .045), (0, 0, t + hc + H - .02), (b, 0, t + hc - .045)], Profile().by(.06).by(0, .02).by(.11).by(0, .05).by(.06, .05).by(0, .015).back(), PK, lod=MID, cut=((1, 0, 0), (1, 0, 0)), bevel=0)


def seal(d):
    """A dark strip behind the gap between the two leaves of a door: nobody looks through it into the house."""
    L = next(v for v in d.lights.values() if hasattr(v, "leaf") and v.n > 1); put = L.fine
    def fine(p, x0, x1, z0, z1, y, c): put(p, x0, x1, z0, z1, y, c); m = (x0 + x1) / 2; p.quad((m - .02, y + .012, z0), (m + .02, y + .012, z0), (m + .02, y + .012, z1), (m - .02, y + .012, z1), "shadow_void", lod=FINE)
    L.fine = fine; return d


def kilgo_door():
    """Glazed screen in the arch: double door between two side lights, two transom bars, one more bar in the head."""
    fl = PLAZA + .03; h = 1.49 - fl; zh, zt, zu = -1.81 - fl, -1.40 - fl, .48 - fl
    def extra(p): p.mbar(-.91, zu, .91, zu, .065, 1.11 + .001, 1.19, DK, lod=MID); p.letters("537", .105, "paint_white", z=-1.665 - fl, y=1.11 + .045, font="DejaVu Sans"); [p.mbar(x, h - 1.58, x, h - .35, .075, 1.11 + .001, 1.19, DK) for x in (-.94, .94)]   # the mullions run on into the head
    d = Door(3.20, h, leaves=2, leaf=Leaf("gg", (.655,), stile=.125, kick=.17, handle="pull", hmat=DK, plate=False, hardware=True), shape="round", side=.60, transom=h - .06 - zh, mat=DK, glass="glass_window", frame=.06, mullion=.075, depth=1.11, reveal=GR, use="lobby", segs=(24, 12, 6), reader=True, extra=extra)
    d.div_z = [zh, zt]; d.lights[(1, 1)] = d.lights[(0, 1)] = d.lights[(2, 1)] = Fixed(1, 1, .02); d.lights[(0, 0)] = d.lights[(2, 0)] = Fixed(1, 1, .02); d.light = Fixed(1, 1, .02); return seal(d), fl


def portal(p, fl):
    """Marble round the Kilgo arch in the slabs of the photographs: piers, nine voussoirs, spandrel blocks, a pink rim on the front edge and a second one deep in the reveal."""
    from shapely.geometry import Polygon, box as rect
    g, zc, R, top, X = PLAZA - .4, -.11, 1.60, TOR1 + .01, 2.651; A = arc(0, zc, R, 0, 180, 24); rng = np.random.default_rng(7)
    p.plate([(R, g), (X, g), (X, top), (-X, top), (-X, g), (-R, g)] + A[::-1].tolist(), .018, GR, lod=(1,), bevel=0)
    p.plate([(R, g), (X, g), (X, top), (-X, top), (-X, g), (-R, g)] + A[::-1].tolist(), .008, "sign_dark", lod=FINE, bevel=0)                          # the joints
    def slab(q, y=.020):
        q = q.buffer(-.0035, join_style=2); r = np.array(q.exterior.coords)[:-1]; r = r if q.exterior.is_ccw else r[::-1]; o = rng.uniform(0, 40, 2); p.poly([(x, -y, z) for x, z in r], GR, lod=FINE, tint=int(rng.integers(6, 34)), uv=r + o)
    zs = (g, -3.95, -3.41, -3.055, -2.385, -2.10, -1.45, -1.13, -.50, -.185); hole = Polygon([(R, zc - 6), *A.tolist(), (-R, zc - 6)]); cor = [rect(1.84, 1.37, X, top), rect(-X, 1.37, -1.84, top)]; box_ = rect(-X, -.185, X, top)
    for s in (-1, 1):
        for a, c in zip(zs[:-1], zs[1:]): slab(rect(*((R, a, X, c) if s > 0 else (-X, a, -R, c))))
        q = [(s * X, 0, g), (s * X, -.02, g), (s * X, -.02, top), (s * X, 0, top)]; p.quad(*(q if s < 0 else q[::-1]), GR, tint=20, lod=FINE)
    for q in cor: slab(q)
    ang = (-6, 20, 39, 60, 79, 101, 121, 141, 160, 186)
    for a, c in zip(ang[:-1], ang[1:]): t = np.radians([a, c]); w = Polygon([(0, zc), (9 * np.cos(t[0]), zc + 9 * np.sin(t[0])), (9 * np.cos(t.mean()), zc + 9 * np.sin(t.mean())), (9 * np.cos(t[1]), zc + 9 * np.sin(t[1]))]); slab(w.intersection(box_).difference(hole).difference(cor[0]).difference(cor[1]))
    # ---- pink rim, reveal in pink, grey and pink again
    path = np.r_[[(R, -3.40)], arc(0, zc, R, 0, 180, 24), [(-R, -3.40)]]; p.surround(path, Profile(0, 0).to(0, .034).to(.055, .034).to(.070, .022).to(.070, .0), PK, lod=MID, bevel=0)
    c = np.array([0, zc]); v = [q + (c - q) * (.004 / R) if q[1] >= zc else q - [np.sign(q[0]) * .004, 0] for q in path]
    for y0, y1, lv in ((0, .22, MID), (.81, 1.03, FINE)): p.grid(np.stack([[(x, y1, z) for x, z in v], [(x, y0, z) for x, z in v]], 1)[::-1], PK, sharp_u=[1, len(v) - 2], lod=lv)
    for s in (-1, 1): x0, x1 = sorted((s * 1.555, s * 1.68)); p.box(x0, x1, -.045, .97, g, -3.40, GR, skip="BD", lod=MID, tint=20)
    p.box(-1.6, 1.6, -.05, 1.12, fl - .5, fl + .010, "step_stone", skip="DBLR", bevel=0); p.collide_quad((-1.6, -.05, fl), (1.6, -.05, fl), (1.6, 1.2, fl), (-1.6, 1.2, fl))


def kilgo(b, w):
    """Foot of the Kilgo front: a painted plinth, two railed basement stairs in the beds, the planter walls of the plaza."""
    from shapely.geometry import Polygon
    K = w[2]; y = NN
    with K.on(K.u_of(XK, NN)) as p:
        for x0, x1 in ((-2.70, -(NB - XK)), (XK - NA, 2.70)): p.box(*sorted((x0, x1)), -.08, 0, PLAZA - .45, -3.96, BW, skip="BD", lod=MID, tint=SHADE, bevel=.02)
    # ---- basement stairs behind black railings; a gate at the end next to the entrance
    ya, yb, top = NN + .10, 25.05, -3.80
    for x0, x1, s in ((-13.30, -8.17, 1), (14.80, 19.90, -1)):                                                                                       # s: +1 the gate is at the right end of x
        near, far = (x1, x0) if s > 0 else (x0, x1); n, rise, run, land = 13, .185, .262, .95; zb = top - .12 - n * rise; at = lambda d: near - s * d
        for lv, lo in ((FINE, zb - .55), ((1,), -4.6)):
            b.box(x0 - .1, x1 + .1, yb - .1, yb + .1, lo, top, "concrete_smooth", skip="D", lod=lv); [b.box(x - .1, x + .1, NN, yb - .1, lo, top, "concrete_smooth", skip="DFB", lod=lv) for x in (x0, x1)]
        b.quad((x0, NN, -4.15), (x1, NN, -4.15), (x1, yb, -4.15), (x0, yb, -4.15), "concrete_formed", tint=20, lod=(1,)); b.pit([(x0 - .1, NN - .4), (x1 + .1, NN - .4), (x1 + .1, yb), (x0 - .1, yb)], zb - .2)
        z = top - .12; q = [(0, z), (land, z)]                                                                                                       # line of the stair in (distance from the gate end, height)
        for k in range(n): z -= rise; q += [(q[-1][0], z), (q[-1][0] + (run if k < n - 1 else abs(x1 - x0) - land - run * (n - 1)), z)]
        P = np.array([[(at(d), yy, h) for d, h in q] for yy in ((yb - .1, NN) if s > 0 else (NN, yb - .1))]).transpose(1, 0, 2); b.grid(P if s < 0 else P, "concrete_smooth", sharp_u=list(range(len(q))), flip=False, lod=FINE)
        xd = far + s * .66
        with K.on(K.u_of(xd, NN)) as p: p.box(-.50, .50, -.03, 0, zb - .35, zb + 2.10, DK, skip="BD", lod=FINE); p.box(-.43, .43, -.045, -.03, zb + .02, zb + 2.03, "paint_grey" if "paint_grey" in NAMES else DK, skip="BD", lod=FINE, bevel=0)
        # ---- railing: square tubes, posts about 2.5 m apart, the gate with its own three posts
        r, h = .045, .86; g0, g1 = near - s * .05, near - s * 1.02; f0 = near - s * 1.14
        for a, c in ((g0, g1), (f0, far + s * .05)):
            for k, lv in ((1.0, MID), (.53, FINE)): b.bar([(a, yb, top + h * k), (c, yb, top + h * k)], r, r, BK, lod=lv)
            m = max(1, int(round(abs(c - a) / 2.2)))
            for x in np.linspace(a, c, m + 1): b.box(x - r / 2, x + r / 2, yb - r / 2, yb + r / 2, top, top + h + r / 2, BK, skip="D", lod=FINE)
        for x in (near - s * .05, far + s * .05):
            for k in (1.0, .53): b.bar([(x, yb, top + h * k), (x, NN + .02, top + h * k)], r, r, BK, lod=FINE)
        fence(b, [(x0, NN), (x0, yb), (x1, yb), (x1, NN)], -4.8, top + h)
    b.note("Callaway, Kilgo front: of the two railed basement stairs only railing and gate are seen (film_mc_callaway_exterior_02, tour_8579); flight, landing and door below are guesses.")
    # ---- plaza before the arch, between two white planter walls with grey caps
    m = lambda q: [(2 * XK - x, v) for x, v in q]; R0 = [(.75, NN + .08), (.95, 28.6)]; E0 = (.1, 1.25, 28.55, 29.3)
    for f in (lambda q: q, m):
        with b.at(0, 0, 0, lod=MID) as p: p.garden_wall(f(R0), top=-3.82, mat=BW, thick=.35, base=-5.0, coping=.07, coping_mat="concrete_cast", over=.03)
        (xa, _), (xb, _) = f([(E0[0], 0), (E0[1], 0)]); xa, xb = sorted((xa, xb))
        b.box(xa, xb, E0[2], E0[3], -5.0, -3.80, BW, skip="DT", lod=MID); fence(b, [(xa, E0[2]), (xb, E0[2]), (xb, E0[3]), (xa, E0[3])], -5, -3.7, True); b.box(xa - .03, xb + .03, E0[2] - .03, E0[3] + .03, -3.80, -3.71, "concrete_cast", lod=MID)
    ring = [(9.02 - 1.10, NN), (9.02 - 1.25, 29.3), (9.2, 31.5), (9.5, 34.0), (-.5, 34.0), (-.15, 31.5), (1.25, 29.3), (1.10, NN)]; z = lambda q: -4.283 - .0165 * (q[1] - NN)
    plan = [(q[0], q[1], z(q)) for q in ring]; b.poly(plan, "paver_brick"); b.collide(plan, mesh.earcut2([np.array(ring)])); b.paving.append(np.round(b.campus(np.array(ring)), 2).tolist())
    b.pit(np.array(Polygon(ring).buffer(-.05).exterior.coords)[:-1][::-1].tolist(), -4.53, open=False)
    for a, c in zip(plan, plan[1:] + plan[:1]): b.quad((a[0], a[1], a[2] - .3), (c[0], c[1], c[2] - .3), c, a, "paver_brick", lod=FINE)


def north(b):
    w = b.walls([(NA, NS), (NB, NS), (NB, NN), (NA, NN)], z1=NSOF, mat=CN, tint=LIGHT, name="north"); SE, EN, K, SWE = w
    for f in w: f.zone(-9, 1.652, BW, SHADE); f.zone(1.652, TOR1 + .02, GR); f.zone(3.235, 3.493, PK); f.zone(9.942, 12, PK)
    ux, uy = (lambda f, x: f.u_of(x, f.a[1])), (lambda f, y: f.u_of(f.a[0], y))
    # ---- Kilgo front: fifteen bays round the arch
    for k in range(-7, 8):
        d = k * KP; u = ux(K, XK - d); K.put(N3, u, 7.446); K.put(Hooded(k == 0) if abs(k) < 2 else N2, u, 3.487)
        if k == 0: continue
        if abs(k) == 1: u = ux(K, XK - np.sign(k) * 3.415); K.put(C1, u, -.175); K.put(C0, u, -3.956)
        else: K.put(B1, u, -.175); K.put(BLIND if k in (5, 7, -4, -6) else B0, u, -3.956, tint=SHADE if k in (5, 7, -4, -6) else None)
    D, fl = kilgo_door(); K.put(D, ux(K, XK), fl)
    with K.on(ux(K, XK)) as p:
        portal(p, fl)
        p.box(-2.142, 2.142, -.03, 0, 2.35, 3.20, W, skip="B", lod=MID); [p.box(x - .004, x + .004, -.0315, -.03, 2.35, 3.20, "sign_dark", skip="BTDLR", lod=FINE) for x in (-1.24, 1.22)]; p.letters("CALLAWAY", .345, DK, z=2.60, width=2.13, y=-.035)
    # ---- north-east end
    for y, a, c, bw in ((13.35, N3, N2, 1.5), (16.87, WIDE3, WIDE2, 1.85), (20.43, N3, N2, 1.5)):                                    # blank recessed panels above, dark openings behind the hollies below (film_mc_callaway_aerial_03)
        u = uy(EN, y); EN.put(a, u, 7.446); EN.put(c, u, 3.487); EN.put(Panel(bw, 1.65, BW, .16), u, -.02, tint=SHADE); EN.put(Window(bw, 1.20, FX, frame=.065, **NG, lod2=False), u, -3.0)
    b.note("Callaway, north-east end: the lower basement openings show only their heads behind the hollies (aerial photograph); sill and glazing are guesses.")
    # ---- toward the north-east court
    us = [10.49 + 2.85 * k for k in range(6)]
    for x in us + [-5.0, -7.85, -12.0, -14.85, -17.4]: u = ux(SE, x); SE.put(N3, u, 7.446); SE.put(N2, u, 3.487)
    for x in (-12.0, -14.85, -17.4): SE.put(B1, ux(SE, x), -.175); SE.put(BS, ux(SE, x), -3.25)
    nar = Window(.82, 1.83, FX, frame=.06, **NW); lou = Window(.82, 1.90, Louver(.07), frame=.06, **{**NW, "glass": "glass_dark"})
    for x in (1.71, 8.08): SE.put(nar, ux(SE, x), 7.46); SE.put(lou, ux(SE, x), 3.94)
    old = Window(2.50, 5.47, Fixed(2, 3, .05), shape="round", frame=.09, mat=DK, muntin=.05, glass="glass_window", depth=.35, reveal=PK, use="hall", surround=(Profile(0, 0).to(.02, .03).to(.09, .03).to(.10, .05).to(.19, .08).to(.215, 0), PK), segs=(16, 10, 4)); SE.put(old, ux(SE, 4.90), 2.80)
    for x in (.65, 2.75, 6.94, 9.13): q = SE.pier(ux(SE, x) - .445, ux(SE, x) + .445, 2.45, 9.94, .05, mat=PK, tint=128); q.band(2.45, Profile().by(.06).by(0, .18).by(-.03, .10).by(0, .06).back(), PK, lod=FINE); q.band(9.55, Profile().by(.02).by(0, .03).by(.06, .11).by(0, .09).back(), PK, lod=FINE)
    with SE.on(ux(SE, 4.90)) as p:
        p.plate([(-.13, 8.18), (.13, 8.18), (.20, 8.74), (-.20, 8.74)], .15, PK, lod=MID); p.plate([(-.10, 8.16), (.10, 8.16), (.15, 8.62), (-.15, 8.62)], .19, PK, lod=FINE)
        a = 1.035; p.plate([(-a, 8.90), (-.80, 8.90), (-.80, 8.72), (.80, 8.72), (.80, 8.90), (a, 8.90), (a, 9.56), (-a, 9.56)], .035, PK, lod=MID); p.plate([(-a + .09, 8.99), (a - .09, 8.99), (a - .09, 9.47), (-a + .09, 9.47)], .055, PK, lod=FINE)
        for s in (-1, 1): p.box(*sorted((s * 1.25, s * 1.56)), -.10, 0, 6.90, 7.02, PK, skip="B", lod=MID)
    # ---- the far end, toward the south-west: not on any photograph
    for y, a, c in ((13.35, N3, N2), (16.87, WIDE3, WIDE2), (20.43, N3, N2)): u = uy(SWE, y); SWE.put(a, u, 7.446); SWE.put(c, u, 3.487); SWE.put(B1, u, -.175); SWE.put(BS, u, -3.25)
    b.foot_ok(4, "ground-floor windows of the Kilgo front begin 0.3 m above the bed, photo tour_8579_Callaway_Center", x=XK, y=23.5, r=26)
    b.note("Callaway: the south-west end of the north wing and its wall toward the south-west court are not on any photograph; windows continue the measured rows.")
    # ---- mouldings, quoins
    w.band(TOR1, TORUS.scaled(1, .855), W, lod=FINE); w.band(TOR1, TORUS1.scaled(1, .855), W, lod=(1,)); w.band(3.452, Profile().by(.02).by(0, .02).by(-.012, .012).back(), PK, lod=FINE)
    w.band(9.942, Profile().by(.012).by(0, .16).by(.016).by(0, .13).by(.05, .045).by(0, .03).back(), PK, tol=(.008, .03, .2)); w.band(10.92, Profile().by(.02).curve(.14, .16, True, 3).back(), PK, tol=(.008, .03, .2))
    for (x, y), (d0, d1) in (((NB, NS), ((-1, 0), (0, 1))), ((NB, NN), ((0, -1), (-1, 0))), ((NA, NN), ((1, 0), (0, -1)))):                          # quoins flush with the ashlar, from afar one strip
        for (dx, dy), side in ((d0, 0), (d1, 1)):
            n = np.array([dy, -dx]) * (1 if side else -1) * .006; z0, m = TOR1 + .345, 18; h = (9.942 - z0) / m
            for k in range(m + 1):
                L, za, zb, lv, tn = (1.45 if (k + side) % 2 else 1.08, z0 + k * h, z0 + (k + 1) * h, FINE, 122 + zlib.crc32(f"{x}{k}".encode()) % 13) if k < m else (1.26, z0, 9.942, (1,), None)
                q = [(x + n[0], y + n[1]), (x + dx * L + n[0], y + dy * L + n[1])]; q = q if side else q[::-1]; b.quad((*q[0], za), (*q[1], za), (*q[1], zb), (*q[0], zb), PK, lod=lv, tint=tn)
    # ---- downpipes
    def pipe(f, u, z0, brown):
        with f.on(u) as p:
            zc = -1.95 if brown else z0; p.downpipe(zc, 10.55, mat=CU, kind="square", r=.075, off=.13, head=False, jog=(TOR1 + .42, .12)); p.pipe([(0, -.13, 10.53), (0, -.62, 11.05), (0, -.95, 11.2)], .06, CU, n=(6, 4, 0), caps=False)
            if brown: p.downpipe(z0, zc + .04, mat=BR, kind="square", r=.09, off=.25, head=False)
            for z in (9.75, 6.7, 2.62): p.box(-.17, .17, -.12, 0, z - .045, z + .045, DK, skip="B", lod=FINE)
    for s in (-1, 1): pipe(K, ux(K, XK + s * 7.113), PLAZA - .05, True)
    for y in (12.0, 21.75): pipe(EN, uy(EN, y), -3.9, True)
    pipe(SE, ux(SE, 11.9), 2.0, False)
    with EN.on(uy(EN, 15.08), 5.6) as p: p.box(-.17, .17, -.22, 0, -.2, .2, PT, skip="B", lod=MID, bevel=0); p.quad((-.14, -.222, -.17), (.14, -.222, -.17), (.14, -.222, .17), (-.14, -.222, .17), "glass_frosted", lod=FINE)
    return w


def north_roof(b, w):
    SL = [(-11.10, -3.40), (14.50, 22.40)]; WL = [(2.70, 18.30), (5.90, 18.30), (5.90, 21.50), (2.70, 21.50)]                       # two louvred slots toward the court, one open well toward Kilgo Circle
    r = b.roof(offset_ring(w.pts, 1.22), z=11.49, stages=[stage(run=.90, rise=.19), stage(run=.55, rise=.277, mat="roof_membrane_grey"), stage(pitch=20.4)], mat=RT, tint=TN, tiles=False, caps=False, holes=[[(p, 13.36), (q, 13.36), (q, 13.92), (p, 13.92)] for p, q in SL] + [WL])
    b.sweep(offset_ring(w.pts, .32), Profile(0, .014).to(-.13, .083), BK, z=11.68, closed=True, lod=MID)                             # shadow line of the sunk gutter behind the lowest tiles
    h = r.holes; r.holes = [*h, [(NA - 3, NS - 3), (.5, NS - 3), (.5, NS + 1), (NA + 1, NS + 1), (NA + 1, NN + 3), (NA - 3, NN + 3)]]; r._tile_edges(2); r.holes = h                       # real tile ends all round, but none over the narrow south-west court
    ridges(r); r.eaves(w, slope=False, drop=r.z - NSOF, mat=DK, fascia=Profile(-.02, -.21).to(-.006, -.21).to(-.006, -.03).to(-.02, -.03), fascia_mat=DK)
    r.gutter(Profile().by(.03).curve(.055, .06, True, 3).by(0, .05).by(.012).by(0, .03).by(.02).cyma(.03, .06, False, 3).by(0, .045).by(-.03).back(), CU, drop=.02)
    t = Part(); O = [(0, 0), (0, -.26), (-.84, -.09), (-.84, 0)]
    for s in (-1, 1): t.poly([(s * .065, y, z) for y, z in (O if s < 0 else O[::-1])], DK, lod=FINE)
    q = np.array(O)[1:]; t.grid(np.stack([np.c_[np.full(3, -.065), q], np.c_[np.full(3, .065), q]]), DK, lod=FINE)
    for (x, y), rot, L in (((NB, NS), 90, NN - NS), ((NB, NN), 180, NB - NA), ((NA, NN), 270, NN - NS), ((NA, NS), 0, NB - NA)):
        n = int(round((L - .4) / .725))
        with b.at(x, y, NSOF, rot=rot) as p:
            for u in np.linspace(.2, L - .2, n + 1):
                if rot == 0 and NA + u < .2 or rot == 270: continue
                p.put(t, u, 0, 0, col=False)
    # ---- louvred slots with a pale sill (once open wells, closed before 2018), the open well with white walls, flush rooflights, air handler
    h = lambda x, y, up=0.0: (x, y, r.height(x, y) + up)
    for x0, x1 in SL:
        y0, y1 = 13.36, 13.92; b.poly([h(x0, y0, -.15), h(x1, y0, -.15), h(x1, y1, -.15), h(x0, y1, -.15)], "bronze_dark", tint=70, lod=MID); b.poly([h(x0, y0, -.02), h(x1, y0, -.02), h(x1, y1, -.02), h(x0, y1, -.02)], "bronze_dark", tint=90, lod=(2,)); b.quad(h(x0, y1, -.15), h(x1, y1, -.15), h(x1, y1, .02), h(x0, y1, .02), "metal_taupe", tint=90, lod=MID)
        for x, k in ((x0, 1), (x1, -1)): q = [h(x, y0, -.15), h(x, y1, -.15), h(x, y1, .02), h(x, y0, .02)]; b.poly(q if k > 0 else q[::-1], "metal_taupe", tint=60, lod=MID)
        s0, s1 = 13.05, 13.40; b.poly([h(x0, s0, .09), h(x1, s0, .09), h(x1, s1, .09), h(x0, s1, .09)], "metal_panel_light", tint=140, lod=MID); b.quad(h(x0, s0, -.02), h(x1, s0, -.02), h(x1, s0, .09), h(x0, s0, .09), "metal_panel_light", lod=MID)
        for x, k in ((x0, -1), (x1, 1)): q = [h(x, s0, -.02), h(x, s1, -.02), h(x, s1, .09), h(x, s0, .09)]; b.poly(q if k > 0 else q[::-1], "metal_panel_light", lod=FINE)
    zf = 10.40
    for (ax, ay), (cx, cy) in zip(WL, WL[1:] + WL[:1]): b.quad((cx, cy, zf), (ax, ay, zf), h(ax, ay, .05), h(cx, cy, .05), SM, lod=MID)
    b.poly([(*q, zf) for q in WL], "roof_membrane_grey", tint=60, lod=MID); b.poly([h(*q, -.35) for q in WL], "roof_epdm", lod=(2,)); b.sweep([h(*q) for q in WL], Profile(.28, 0).to(.28, .07).to(-.02, .07).to(-.02, 0), "metal_panel_light", closed=True, lod=MID)
    for x0, x1 in ((-13.9, -11.2), (-8.4, -.6), (11.6, 14.1), (17.2, 24.2)):
        with r.on((x0 + x1) / 2, 20.2) as p:
            a = (x1 - x0) / 2; p.box(-a, a, -1.01, 1.01, 0, .13, "metal_taupe", skip="DT", lod=MID); p.quad((-a, .66, .13), (a, .66, .13), (a, 1.01, .13), (-a, 1.01, .13), "metal_panel_light", tint=150, lod=MID); p.quad((-a, -1.01, .13), (a, -1.01, .13), (a, .66, .13), (-a, .66, .13), "glass_dark", lod=ALL)
            for y in (-1.01, .60): p.quad((-a, y, .145), (a, y, .145), (a, y + .06, .145), (-a, y + .06, .145), "metal_taupe", tint=150, lod=FINE)
            m = max(2, round((x1 - x0) / 1.3)); [p.quad((x - .03, -1.01, .145), (x + .03, -1.01, .145), (x + .03, .66, .145), (x - .03, .66, .145), "metal_taupe", tint=150, lod=FINE) for x in np.linspace(-a + .03, a - .03, m + 1)]
    # air handler: a white house whose lid runs with the slope, on a flashed kerb, two doors in its lower end; beside it a small flush rooflight
    x0, x1, y0, y1, H = 5.85, 9.15, 12.90, 15.70, 1.16; W_ = "paint_white"
    for q, w0 in (([(x0, y0), (x1, y0)], 0), ([(x1, y0), (x1, y1)], 0), ([(x1, y1), (x0, y1)], 0), ([(x0, y1), (x0, y0)], 0)): b.quad(h(*q[0], -.05), h(*q[1], -.05), h(*q[1], H), h(*q[0], H), W_, tint=100)
    o = .09; L = [(x0 - o, y0 - o), (x1 + o, y0 - o), (x1 + o, y1 + o), (x0 - o, y1 + o)]; b.poly([h(*q, H + .07) for q in L], "roof_tpo", tint=120)
    for q, t in zip(L, L[1:] + L[:1]): b.quad(h(*q, H - .02), h(*t, H - .02), h(*t, H + .07), h(*q, H + .07), "metal_panel_light", lod=FINE)
    k = .10; K = [(x0 - k, y0 - k), (x1 + k, y0 - k), (x1 + k, y1 + k), (x0 - k, y1 + k)]
    for q, t in zip(K, K[1:] + K[:1]): b.quad(h(*q, -.03), h(*t, -.03), h(*t, .22), h(*q, .22), "metal_taupe_light", tint=140, lod=FINE)
    b.quad((7.48, y0 - .004, r.height(7.5, y0) + .26), (7.52, y0 - .004, r.height(7.5, y0) + .26), (7.52, y0 - .004, r.height(7.5, y0) + H - .06), (7.48, y0 - .004, r.height(7.5, y0) + H - .06), "sign_dark", lod=FINE); b.shadow_box(x0, x1, y0, y1, 13.0, 14.6)
    with r.on(4.35, 13.40) as p: p.box(-.60, .60, -.66, .66, 0, .14, "metal_panel_light", skip="DT", lod=MID); p.quad((-.60, -.66, .14), (.60, -.66, .14), (.60, .66, .14), (-.60, .66, .14), "glass_frosted", lod=MID)
    return r


# ---------------------------------------------------------------------------------------------- link
def link(b):
    x0, top = .05, 12.62
    w = b.walls([(x0, -8.9), (x0, YK), (x0, NS), (x0, 12.6)], z1=top, z0=[11.3, -4.4, 11.3], mat=SM, name="link", closed=False, collide=False); f = w[1]; u = lambda y: y - YK
    rows = [(z - 2.83) / 9.69 for z in (3.73, 5.41, 7.61, 9.31, 11.48)]; cur = dict(cap=(.075, .05), hcap=(.07, .04), mat=PT, depth=.16, use="hall", spandrel={0}, spandrel_mat="glass_dark")
    for a, c in ((.27, 3.46), (5.14, 8.30)): f.put(Curtain(c - a, 9.69, 2, rows, **cur), u((a + c) / 2), 2.83, floor=2.8)
    a, m, c = -4.61, -3.035, -1.45; f.put(Curtain(c - m, 9.69, 1, rows, **cur), u((m + c) / 2), 2.83, floor=2.8); f.put(Curtain(m - a, 7.11, 1, [(z - 5.41) / 7.11 for z in (7.61, 9.31, 11.48)], **{**cur, "spandrel": ()}), u((a + m) / 2), 5.41, floor=2.8)
    f.put(Door(m - a, 2.58, leaves=1, leaf=Leaf("gg", (.60,), stile=.10, kick=.14, handle="pull", hmat=AL), transom=.42, side=0, frame=.12, mat=PT, depth=.16, use="hall", mark=False, reader=False), u((a + m) / 2), 2.83, floor=2.8)
    f.zone(10.17, 10.52, PK)
    for q0, q1 in ((YK, -4.61), (8.30, NS)):
        with f.on(0) as p: p.box(u(q0) + .01, u(q1) - .01, -.004, 0, 6.30, 6.67, PK, skip="BLR", lod=MID, bevel=0)
    for y in (-5.0, 8.54):
        with f.on(u(y)) as p: p.downpipe(2.0 if y > 0 else 2.45, 12.35, mat=DK, r=.05, off=.10, head=False); p.pipe([(0, -.10, 12.33), (0, -.42, 12.60)], .05, DK, n=(8, 4, 0), caps=False)
    b.poly([(x0, -8.9, 12.62), (x0, 12.6, 12.62), (.53, 12.6, 12.62), (.53, -8.9, 12.62)], DK); b.sweep([(.53, -9.3), (.53, 13.0)], Profile(-.02, 0).to(.06, 0).to(.06, .15).to(-.02, .15), DK, z=12.60)
    r = b.roof([(.53, -9.3), (.53, 13.05), (-3.10, 17.0), (-3.10, -13.6)], z=12.77, stages=[stage(pitch=24.4)], gables=(1, 2, 3), mat=RT, tint=TS, caps=False, name="strip", shadow=False, tiles=dict(seg=2))
    b.box(-3.22, -3.06, -13.25, 16.9, 11.4, 14.47, SM, skip="D", top="metal_panel_light", bevel=0)
    # ---- the block behind it, toward the south-west court
    H = 13.80; v = b.walls([(-2.40, NS), (-2.40, 7.60), (-9.95, 7.60), (-9.95, -1.0), (-8.55, -1.0), (-8.55, -3.6), (-3.10, -3.6), (-3.10, YK)], z1=H, z0=[-4.5, -4.5, -4.5, 2.2, 2.2, 2.2, 2.2], mat=SM, name="link west", closed=False); G, NO, WE, S1, W1_, S2, W2_ = v
    WE.zone(9.80, 11.25, GR); [q.zone(10.25, 10.40, GR) for q in (W1_,)]
    with WE.on(0) as p:
        a, c = WE.u_of(-9.95, .51), WE.L; p.box(a, c, -.004, 0, 6.05, 7.47, GR, skip="BR", lod=MID, bevel=0)
        for z in (7.48, 6.24): p.box(0, a, -.003, 0, z - .008, z + .008, "sign_dark", skip="BTDLR", lod=FINE)
        for y in (5.77, 3.84, 1.80): p.box(WE.u_of(-9.95, y) - .005, WE.u_of(-9.95, y) + .005, -.003, 0, 9.8, 11.25, "sign_dark", skip="BTDLR", lod=FINE)
    with WE.on(WE.u_of(-9.95, 7.2)) as p: p.downpipe(-3.95, 13.7, mat=DK, r=.05, off=.09, head=False)
    G.put(Curtain(2.2, 15.6, 2, 7, cap=(.06, .05), mat=PT, depth=.12, use="stair"), G.L / 2, -3.2)
    ring = [(-3.10, 7.60), (-9.95, 7.60), (-9.95, -1.0), (-8.55, -1.0), (-8.55, -3.6), (-3.10, -3.6)]; b.poly([(x, y, H) for x, y in ring], RM, tint=35); b.poly([(-2.40, NS, H), (-3.15, NS, H), (-3.15, 7.55, H), (-2.40, 7.55, H)], RM, tint=35)
    [b.sweep([(-2.4, NS), (-2.4, 7.6), (-9.95, 7.60), (-9.95, -1.0), (-8.55, -1.0), (-8.55, -3.6), (-3.10, -3.6), (-3.10, YK)], pr, "metal_panel_light", z=H, lod=lv) for pr, lv in ((Profile(-.22, 0).to(.03, 0).to(.03, .09).to(-.22, .09).to(-.22, 0), FINE), (Profile(.03, 0).to(.03, .09).to(-.22, .09).to(-.22, -.03), (1,)))]
    x0_, x1_, y0_, y1_, t = -8.55, -5.90, -3.60, -.80, .20; b.box(x0_, x1_, y0_, y1_, H - .1, 14.55, SM, skip="DT", bevel=0); O = [(x0_, y0_), (x1_, y0_), (x1_, y1_), (x0_, y1_)]; I = [(x0_ + t, y0_ + t), (x1_ - t, y0_ + t), (x1_ - t, y1_ - t), (x0_ + t, y1_ - t)]      # rim round a sunk floor (aerial photograph of 2005)
    b.poly([(*q, 14.55) for q in O], SM, holes=[[(*q, 14.55) for q in I[::-1]]], lod=MID); b.poly([(*q, 14.30) for q in I], RM, tint=60, lod=MID); b.poly([(*q, 14.55) for q in O], RM, tint=80, lod=(2,)); [b.quad((*c, 14.30), (*a, 14.30), (*a, 14.55), (*c, 14.55), SM, lod=MID) for a, c in zip(I, I[1:] + I[:1])]
    b.shadow_box(-9.95, x0, YK, NS, -4.0, 13.7)
    b.note("Callaway: the glazed back wall of the slot between link and north wing is seen only in a narrow strip; number and height of its panes are a guess.")
    return r


def rim(b, path, z, deep, out, h, t=.22):
    """Dark coping over a low parapet and the inner face of the parapet, which shows from the air."""
    b.sweep(path, Profile(out, 0).to(out, h).to(-t - .02, h).to(-t - .02, 0), DK, z=z, lod=MID, min_out=(0, 0, .3), tol=(0, .005, .1)); b.sweep(path, Profile(-t, 0).to(-t, -deep), SM, z=z, lod=MID, min_out=(0, 0, .3), tol=(0, .005, .1))


def court_sw(b):
    """The low buildings in the south-west court: plain strip with a marble band and the curved pavilion with two glazed openings."""
    w = b.walls([(-9.95, 7.50), (-10.70, 7.50), (-10.70, .30)], z1=3.12, mat=SM, name="strip", closed=False); w[1].zone(2.33, 3.12, GR); rim(b, [(-9.95, 7.50), (-10.70, 7.50), (-10.70, .30)], 3.12, .37, .03, .08)
    b.poly([(-9.95, 7.5, 2.75), (-10.7, 7.5, 2.75), (-10.7, .3, 2.75), (-9.95, .3, 2.75)], RM, tint=60)
    with w[1].on(w[1].u_of(-10.7, 2.2)) as p: p.box(-.13, .13, -.20, 0, 2.62, 2.84, DK, skip="B", lod=MID); p.downpipe(-3.95, 2.62, mat=DK, kind="square", r=.045, off=.09, head=False)
    C, R = np.array([-1.07, -13.6]), 17.15; at = lambda s, r=R: C + np.array([np.cos(s / R), np.sin(s / R)]) * r; S = (37.24, 38.66, 39.55, 41.32, 42.23, 44.05, 45.01); pts = [at(s) for s in S] + [np.array([-15.98, YK])]; pts[6] = np.array([-15.98, pts[6][1]])
    v = b.walls(pts, z1=3.70, z0=-4.4, mat=SM, name="pavilion", closed=False); g = -3.93; rim(b, pts, 3.70, .96, .025, .06)
    fr = dict(mat=AL, glass="glass_window", depth=.42, reveal=PK, use="hall", surround=(P.flat(.10, .008), PK)); hh = .12 - g
    v[0].put(Panel(v[0].L - .12, hh, SM, .40, reveal=PK, surround=(P.flat(.05, .008), PK)), v[0].L / 2, g - .02)
    v[2].put(Door(v[2].L - .20, hh, leaves=1, leaf=Leaf("gg", (.60,), stile=.10, kick=.16, handle="pull", hmat=AL), side=0, transom=1.62, transom_cols=2, frame=.05, mullion=.06, **fr), v[2].L / 2, g)
    v[4].put(Window(v[4].L - .20, hh, Fixed(1, 1, .03), div_x=[-.18], div_z=[2.35], frame=.05, mullion=.055, **fr), v[4].L / 2, g)
    for f in v.sides[:6]:
        with f.on(0) as p:
            for z in (.225, 2.31): p.box(0, f.L, -.002, 0, z - .006, z + .006, "sign_dark", skip="BTDLR", lod=FINE)
    for s, z0, z1 in ((38.62, .23, 2.31), (39.59, .23, 2.31), (41.28, .23, 2.31), (42.27, .23, 2.31), (44.01, .23, 2.31), (40.43, 2.31, 3.7), (43.13, 2.31, 3.7)):
        i = max(k for k in range(6) if S[k] <= s); f = v[i]; t = (s - S[i]) / (S[i + 1] - S[i]) * f.L
        with f.on(t) as p: p.box(-.006, .006, -.002, 0, z0, z1, "sign_dark", skip="BTDLR", lod=FINE)
    roof = [tuple(q) for q in pts] + [(-3.10, YK), (-3.10, -3.6), (-8.55, -3.6), (-8.55, -1.0), (-9.95, -1.0), (-9.95, .55)]; b.poly([(x, y, 2.74) for x, y in roof], RM, tint=60)
    b.box(-10.76, -9.90, .30, .62, 2.0, 3.70, SM, skip="D", lod=MID, bevel=0)
    b.foot_ok(4, "glass down to the paving, photo film_mc_callaway_exterior_04", x=-14.9, y=-4.3, r=2)
    b.note("Callaway, south-west court: the pavilion is measured on one photograph with the lidar; side lights and the opening at its left end are read from it.")


# ---------------------------------------------------------------------------------------------- lobby, block, canopy and portico toward the north-east court
APEX, UF, UX = np.array([11.307, -7.548]), np.array([.7112, -.7030]), np.array([.7030, .7112])                                       # canopy: top, direction to the front, direction to the right
cap = lambda a, c=0.0: APEX + UF * a + UX * c


def court_ne(b):
    FL = -1.28
    P5 = [(XB, YK), (6.99, YK), (8.80, -8.73), (12.46, -5.03), (6.75, -.86), (26.86, -.86), (26.86, 7.24), (26.86, NS)]
    w = b.walls(P5, z1=[3.0, 3.13, 3.13, 3.13, 3.04, 3.04, 1.95], z0=[-3.6, -3.2, -2.2, -2.4, -4.0, -4.6, -4.8], mat=ST, tint=OLD, name="low", closed=False); A, LS, FR, RS, BF, BE, BL = w
    for f in (A, LS, FR, RS, BE, BL): f.zone(-9, 9, SM)
    # ---- lobby entrance
    d = Door(3.14, 1.72 - FL, leaves=2, leaf=Leaf("gg", (.62,), stile=.10, kick=.20, handle="pull", hmat=AL, plate=False, closer=True), transom=.76, side=.60, side_light=Fixed(1, [.33, .52], .05, .07), frame=.055, mullion=.07, mat=AL, glass="glass_window", depth=.10, use="lobby", button=True, reader=False); FR.put(seal(d), 2.60, FL)
    for s in (-1, 1):
        with FR.on(2.60 + s * 2.2, 1.23) as p: t = np.linspace(0, 360, 15); p.sweep([(np.cos(np.radians(a)) * .19, -.06, np.sin(np.radians(a)) * .19) for a in t[:-1]], Profile(-.04, -.05).to(.04, -.05).to(.04, .05).to(-.04, .05).to(-.04, -.05), BK, closed=True, up=(0, -1, 0), lod=FINE); p.disc(0, 0, 0, .15, .03, "lamp_glow", 14); p.mark("light", 0, -.1, 0, light="sconce")
    # ---- one-storey block with recessed bays
    ux = lambda x: BF.u_of(x, -.86); bays = (10.85, 13.71, 16.51, 19.395, 22.31, 25.18); V = Void(1.25, 3.04 + 3.45, depth=.18, passage=False, reveal=ST); path = [(6.75, -.86)]
    win = Window(1.12, 1.43, Sash(2, 1, 1, stile=.055, rail=.045, foot=.07), frame=.07, mat=PT, depth=.10, muntin=.026, sill=dict(h=.05, out=.03, ext=.02, mat=BR), use="office")
    for x in bays:
        if x > 11: n = BF.recess(V, ux(x), -3.45, mat=ST); n.zone(1.70, 3.2, GR); n.put(win, n.L / 2, -.25)
        if x > 11:
            with n.on(n.L / 2) as p: p.box(-.62, .62, -.02, 0, 1.67, 1.70, DK, skip="BLR", lod=FINE)
            path += [(x - .625, -.86), (x - .625, -.68), (x + .625, -.68), (x + .625, -.86)]
    path += [(26.86, -.86), (26.86, 7.24)]; b.sweep(path, Profile(-.02, 0).to(.035, 0).to(.035, .17).to(-.02, .17).to(-.02, 0), DK, z=3.04, tol=(0, 0, .3), path_tol=(0, .3, .3)); b.poly([(x, y, 3.21) for x, y in ((9.4, -.885), *[(x, y - .02) for x, y in path[1:-2]], (26.88, -.885), (26.88, -.45), (9.4, -.45))], DK, lod=FINE); b.poly([(x, y, 3.21) for x, y in ((9.4, -.95), (26.90, -.95), (26.90, -.45), (9.4, -.45))], DK, lod=COARSE)
    b.quad((26.65, -.45, 2.70), (9.4, -.45, 2.70), (9.4, -.45, 3.21), (26.65, -.45, 3.21), DK, lod=MID); b.sweep([(6.75, -.86), (9.5, -.86)], Profile(0, .17).to(-.22, .17).to(-.22, -.64), DK, z=3.04, lod=MID, min_out=(0, 0, 0))      # inner faces of the parapet, seen from the air
    BF.put(Curtain(2.9, 3.6, 4, [.31], cap=(.07, .06), mat=PT, depth=.12, use="lobby"), 1.62, -1.45)
    with BF.on(ux(18.01)) as p: p.box(-.24, .24, -.26, 0, 2.62, 2.98, DK, skip="B", lod=MID); p.slab([(0, 2.62), (0, 2.45), (-.20, 2.45), (-.26, 2.62)], -.12, .12, DK, lod=MID); p.box(-.10, .10, -.22, -.03, -3.3, 2.46, DK, skip="TD", lod=MID, bevel=0)
    # ---- its north-east end: plain, and a glazed slot between block and north wing under a white lintel
    for y in (1.85, 4.55):
        with BE.on(BE.u_of(26.86, y)) as p: p.expansion_joint(-3.6, 3.03)
    BL.put(Curtain(2.45, 2.60, 3, 2, cap=(.06, .05), mat=AL, glass="glass_window", depth=.35, reveal=SM, use="hall"), BL.L / 2, -1.28)
    b.note("Callaway, north-east end: between block and north wing the aerial photograph shows a dark opening under a white lintel; that it is a glazed slot is a guess.")
    # ---- flat roofs
    lob = [(.05, YK), (6.99, YK), (8.80, -8.73), (12.46, -5.03), (6.75, -.86), (9.40, -.86), (9.40, 7.24), (.05, 7.24)]; b.poly([(x, y, 2.42) for x, y in lob], RM, tint=110); b.poly([(x, y, 2.76) for x, y in ((9.40, -.7), (26.75, -.7), (26.75, 7.24), (9.40, 7.24))], RM, tint=110); b.poly([(x, y, 1.92) for x, y in ((.05, 7.24), (26.80, 7.24), (26.80, NS), (.05, NS))], RM, tint=110)      # gravel in 2005, new white sheet in 2025
    b.box(.05, 26.86, 7.10, 7.30, 1.7, 2.82, "metal_panel_light", skip="D", lod=MID, bevel=0); b.box(9.30, 9.46, -.86, 7.24, 2.2, 2.82, "metal_panel_light", skip="D", lod=MID, bevel=0); b.box(26.62, 26.89, 7.24, NS, 1.7, 2.02, ST, skip="D", lod=MID, bevel=0); b.box(26.60, 26.80, -.45, 7.24, 2.5, 3.0, DK, skip="D", lod=MID)
    # ---- glass lantern over the lobby
    x0, x1, ya, yb, ym, z0, zr = 2.0, 6.6, -1.0, 4.7, 1.95, 2.75, 4.15; b.box(x0, x1, ya, yb, 2.3, z0, PT, skip="D", lod=ALL, bevel=0)
    for y0, y1, a, c in ((ya, ym, z0, zr), (ym, yb, zr, z0)): b.quad((x0, y0, a), (x1, y0, a), (x1, y1, c), (x0, y1, c), "glass_curtain")
    for xx, s in ((x1, 1), (x0, -1)): q = [(xx, ya, z0), (xx, yb, z0), (xx, ym, zr)]; b.poly(q if s > 0 else q[::-1], "glass_curtain")
    for x in np.linspace(x0, x1, 5): b.bar([(x, ya, z0 + .04), (x, ym, zr + .04), (x, yb, z0 + .04)], .08, .08, PT, lod=MID if x in (x0, x1) else FINE)
    b.bar([(x0, ym, zr + .05), (x1, ym, zr + .05)], .12, .06, PT, lod=MID); [b.bar([(x1 + .01, y, z0), (x1 + .01, y, z0 + (zr - z0) * (1 - abs(y - ym) / (ym - ya)))], .08, .08, PT, lod=MID) for y in (ym, .45, 3.4)]
    # ---- canopy
    pl = lambda a, c: tuple(cap(a, c)); dR, dL = (np.array([np.cos(np.radians(q)), np.sin(np.radians(q))]) for q in (53.85, 217.3))
    def meet(n0, d0, n1, d1): return tuple(APEX + np.linalg.solve(np.array([n0, n1]), [d0, d1]))
    side = lambda f, s, bk: [meet(dL, s, -UF, bk), meet(dL, s, UF, f), meet(UF, f, dR, s), meet(-UF, bk, dR, s)]
    ring = side(3.52, 3.22, 8.13); r = b.roof(ring, z=3.55, stages=[stage(run=.45, rise=.155), stage(pitch=24.0)], pitches={1: 21.6}, gables=(3,), mat=RT, tint=TS, name="canopy", shadow=False, tiles=dict(seg=2))
    box_ = side(3.50, 3.20, 8.05); b.deck(box_, 3.13, 3.32, SM, top="roof_membrane", under=SM, collide=False); g = side(3.52, 3.22, 8.05); b.sweep([g[0], g[1], g[2], g[3]], Profile(-.02, 0).to(.10, 0).by(.02, .02).by(0, .12).by(.012).by(0, .03).to(-.02, .17), DK, z=3.31, lod=ALL)
    zt = float(r.height(*cap(-7.9))); gab = side(3.4, 3.1, 8.05); a, c = gab[0], gab[3]; b.poly([(a[0], a[1], 3.3), (c[0], c[1], 3.3), (*cap(-8.05), zt - .05)][::-1], SM)
    top = float(r.height(*cap(-.3))) + .05
    with b.at(*cap(-.12), top) as p: p.revolve(Profile(.16, -.12).to(.15, .02).to(.07, .07).to(.06, .11).to(.11, .19).to(.10, .26).to(.0, .33), RT, tint=TS, n=(10, 6, 0), lod=MID)
    rb = [pl(-.95, -2.75), pl(2.35, -2.75), pl(2.35, 2.75), pl(-.95, 2.75)]
    for a, c in zip(rb[:-1], rb[1:]): b.bar([(*a, 3.14), (*c, 3.14)], .30, .19, SM, under=True, lod=MID)
    for s in (-1, 1):
        with b.at(*pl(2.35, s * 2.55), -1.75) as p: p.revolve(Profile(.175, 0).to(.175, 3.14 + 1.75 - .19), SM, n=(20, 10, 6), caps=False); fence(p, [(-.17, 0), (0, -.17), (.17, 0), (0, .17)], 0, 4.6, True)
        q = np.array(meet(UF, 3.55, dR if s > 0 else dL, 3.1)); k = np.array(pl(2.35, s * 2.76)); b.pipe([(*q, 3.34), (*q, 3.02), (*(q + (k - q) * .25), 2.86), (*(q + (k - q) * .92), 2.72), (*(q + (k - q) * .99), 2.55), (*(q + (k - q) * .99), -1.35)], .05, DK, n=(8, 0, 0), caps=False); b.pipe([(*(q + (k - q) * .99), 2.7), (*(q + (k - q) * .99), -1.35)], .05, DK, n=(0, 4, 0), caps=False)
    core = [pl(-1.05, -2.45), pl(-1.05, 2.45), pl(-7.6, 1.75), pl(-7.6, -1.75)]; b.extrude(core, 2.2, 3.14, SM, top=False, lod=ALL, bevel=0)
    b.note("Callaway: the side walls of the lobby under the canopy are hidden in every photograph; they join the measured entrance wall to the wings.")
    # ---- portico: five piers on a curve with a lettered marble frieze
    C, R, T = np.array([18.36, -13.87]), 6.59, .58; at = lambda deg, r: C + np.array([np.cos(np.radians(deg)), np.sin(np.radians(deg))]) * r; arc_ = lambda a0, a1, r, n: [at(t, r) for t in np.linspace(a0, a1, n + 1)]
    for lv, m in ((FINE, 18), ((1,), 9), ((2,), 4)): b.extrude(arc_(195.0, 86.0, R, m) + arc_(86.0, 195.0, R + T, m), 1.60, 2.44, SM, bottom=lv != (2,), top=False, bevel=0, lod=lv); b.extrude(arc_(195.3, 85.7, R - .03, m) + arc_(85.7, 195.3, R + T + .03, m), 2.44, 2.52, "concrete_cast", bottom=lv == FINE, bevel=0, lod=lv)
    [b.sweep(arc_(195.0, 86.0, R, m), Profile(0, 0).to(.02, 0).to(.02, .67).to(0, .67) if m > 9 else Profile(.03, 0).to(.03, .67), PB, z=1.61, tol=(0, 0, 0), min_out=(0, 0, 0), lod=lv) for lv, m in ((FINE, 18), ((1,), 9), ((2,), 4))]; [b.sweep([at(t + .03, R - .021), at(t - .03, R - .021)], Profile(0, 0).to(.001, 0).to(.001, .67).to(0, .67), "sign_dark", z=1.61, lod=FINE, caps=False) for t in (181.9, 170.9, 159.4, 147.2, 134.9, 122.0, 109.0, 97.5)]
    for a0, a1 in ((195.0, 182.9), (171.3, 160.1), (146.0, 134.4), (121.1, 109.9), (98.1, 86.0)): b.extrude(arc_(a0, a1, R, 2) + arc_(a1, a0, R + T, 2), -1.9, 1.605, SM, top=False, bevel=0, lod=FINE); b.extrude(arc_(a0, a1, R, 1) + arc_(a1, a0, R + T, 1), -1.9, 1.605, SM, top=False, bevel=0, lod=COARSE); fence(b, arc_(a0, a1, R, 1) + arc_(a1, a0, R + T, 1), -1.9, 1.6, True)
    for t, a0, a1 in (("THE", 192.8, 188.1), ("LOULA", 186.5, 177.9), ("WALKER", 176.4, 166.2), ("AND", 164.1, 158.3), ("ELY", 156.5, 152.4), ("REEVES", 150.6, 141.2), ("CALLAWAY", 139.1, 126.5), ("SR.", 122.5, 118.6), ("MEMORIAL", 116.6, 102.7), ("CENTER", 100.5, 89.5)):
        hs = np.radians(109 / 36); rho = lambda t: (R - .02) * np.cos(hs) / np.cos((np.radians(195) - t) % (2 * hs) - hs) - .004                 # the frieze is drawn with eighteen straight pieces
        def bend(x, m=np.radians((a0 + a1) / 2)): t = m - x / (R - .02); n = np.c_[np.cos(t), np.sin(t)]; return C + n * rho(t)[:, None], -n
        words(b, t, .25, "sign_dark", z=1.83, width=np.radians(a0 - a1) * (R - .02), tol=.055, bend=bend)
    return w


def forecourt(b):
    """Paving before the lobby: brick squares in a grid of concrete bands on the lower level, the same grid with the materials changed over on the walk above it; between them a low brick wall, at the
    portico a stair of twice three steps with black railings. Heights from the survey, plan from two photographs and the survey together."""
    from shapely.geometry import Polygon, box as rect
    from shapely.geometry.polygon import orient
    from shapely.ops import unary_union
    M, N, X0, Y0, e = 2.49, 2.475, 22.78, -5.72, .34; ss = lambda t: (lambda k: k * k * (3 - 2 * k))(np.clip(t, 0, 1))
    walk = lambda x, y: -.865 - .045 * (x - 20) - .035 * (y + 15)
    def low(x, y): f = -1.285 - .0052 * (x - 11); return f + ss((-9.9 - y) / 1.5) * ss((x - 23.9) / .9) * (walk(x, y) - f)                       # the lower level, blending into the walk beyond the end of the wall
    def high(x, y): k = ss((-16.3 - y) / 1.4) if x < 13.7 else 1.0; return -.36 + k * (walk(x, y) + .36)                                       # the walk, blending into the upper landing of the stair
    west = lambda x, y: -.36 + ss((-16.3 - y) / 1.4) * (walk(x, y) + .36); CUT = Polygon([(10, -20), (13.5, -20), (13.54, -18.7), (13.80, -17.25), (14.07, -15.76), (14.07, -14), (10, -14)])   # the two sides of the brick walls: no slab takes its corners from both
    d, t = np.array([.469, .883]), np.array([.883, -.469])                                                                                    # down the stair; along its steps
    T0, T1 = np.array([12.0, -15.35]), np.array([11.95, -12.65])                                                                               # upper edges of the two flights at the portico
    A = Polygon([(8.70, -8.63), (9.00, -9.05), (11.62, -11.45), (12.2, -12.3), T1 + d * .68 + t * 2.62, (14.75, -12.85), (15.4, -13.1), (16.5, -13.2), (17.6, -12.95), (18.8, -12.5), (20.05, -12.2), (24.38, -11.35), (24.7, -11.42), (28.9, -11.42), (30.2, -9.4), (27.4, -6.3), (25.9, -5.4), (18.4, -4.1), (13.5, -4.0), (12.40, -4.97)])
    B = Polygon([(11.75, -15.24), (11.55, -19.0), (23.05, -19.0), (23.05, -17.7), (27.9, -17.3), (28.9, -11.42), (24.7, -11.42), (24.38, -11.35), (20.05, -12.45), (19.85, -13.2), (15.75, -14.85), (14.05, -15.75), (13.55, -16.17)])
    for R, zf, inner, band in ((A, low, "paver_brick", "walk_concrete"), (B, high, "walk_concrete", "paver_brick")):
        on = lambda c, z=zf: np.array([(x, y, z(x, y)) for x, y in np.array(c.coords)[:-1]]); sq = [q for i in range(-6, 4) for j in range(-7, 2) for q in [R.intersection(rect(X0 + M * i + e, Y0 + N * j + e, X0 + M * (i + 1) - e, Y0 + N * (j + 1) - e))] if q.area > .12 and q.geom_type == "Polygon"]
        if R is B: sq = [q.difference(rect(0, -20, 40, -17.92)) for q in sq]; sq = [q for q in sq if q.area > .12] + [rect(17.44, -19.0, 23.05, -17.92), rect(11.55, -19.0, 13.9, -17.92).intersection(B)]              # a plain strip along the hedge
        for (S, z), (lv, qs) in [(p, l) for p in (((R, zf),) if R is A else ((B.intersection(CUT), west), (B.difference(CUT), walk))) for l in ((FINE, sq), ((1,), [q for q in sq if q.area > 2.2]))]:
            qs = [g for q in qs for h in [(q if lv == FINE else q.simplify(.15)).intersection(S)] for g in getattr(h, "geoms", [h]) if g.geom_type == "Polygon" and g.area > .05]
            for q in qs: b.poly(on(orient(q).exterior, z), inner, lod=lv)
            rest = S.difference(unary_union(qs)); rest = rest if lv == FINE else rest.simplify(.1)
            for g in getattr(rest, "geoms", [rest]):
                if g.area > .02: g = orient(g); b.poly(on(g.exterior, z), band, holes=[on(h, z) for h in g.interiors], lod=lv)
        c = on(orient(R).exterior); b.paving.append(np.round(b.campus(c[:, :2]), 2).tolist())
        for a, q in zip(c, np.roll(c, -1, 0)): b.quad((*a[:2], a[2] - .30), (*q[:2], q[2] - .30), q, a, band, lod=FINE)                          # its edge against the lawn
    for zf, q in ((low, [(8.7, -8.63), (12.2, -12.6), (14.75, -13.1), (19.9, -12.7), (28.9, -11.42), (30.2, -9.4), (25.9, -5.4), (12.4, -4.97)]), (high, [(11.7, -15.2), (11.55, -19.0), (23.0, -19.0), (27.9, -17.3), (28.9, -11.42), (24.6, -11.5), (20.0, -12.7), (15.7, -14.9), (13.6, -16.2)])): b.collide([(x, y, zf(x, y)) for x, y in q], mesh.earcut2([np.array(q)]))
    # ---- landing with the ledge along the wall
    zl = -.905; L = [(11.25, -15.10), *(T0 + d * .68 + t * k for k in (0, 1.45)), (13.65, -14.85), (15.45, -14.35), (15.75, -14.75), (19.85, -13.2), (20.3, -12.75), (20.05, -12.2), (18.8, -12.5), (17.6, -12.95), (16.5, -13.2), (15.4, -13.1), (14.75, -12.85), T1 + t * 2.62, T1 - t * .25, (11.36, -12.20), (11.02, -13.75)]
    L = [tuple(np.round(q, 3)) for q in L]; b.poly([(*q, zl) for q in L], "paver_brick", lod=MID); c = np.array(L); q = c[[0, 2, 5, 6, 8, 11, 13, 14, 16]]; b.collide(np.c_[q, np.full(len(q), zl)], mesh.earcut2([q])); b.paving.append(np.round(b.campus(c), 2).tolist())
    edge = [np.array(q) for q in L[7:15]]                                                                                                       # its brick face toward the lower level
    low_wall(b, [tuple(q + unit(np.array([(edge[min(i + 1, 7)] - edge[max(i - 1, 0)])[1], -(edge[min(i + 1, 7)] - edge[max(i - 1, 0)])[0]])) * -.15) for i, q in enumerate(edge)], top=zl + .012, mat="brick_red", thick=.30, base=-1.8, coping=.065, over=0, collide=False); fence(b, [edge[i] for i in (0, 1, 3, 5, 7)], -1.6, zl)
    # ---- the raised corner between the upper flight and the tall wall
    c = [(13.50, -16.20), (14.05, -15.75), (15.75, -14.95), (15.45, -14.35), (13.65, -14.85)]; b.extrude(c, -1.5, -.36, "brick_red", bevel=0, lod=MID, cap_mat="paver_brick"); fence(b, c[3:], -1.5, -.36)
    # ---- the two flights: three risers each
    for O, w0, w1, z0, z1 in ((T0, -.28, 1.50, -.36, zl), (T1, -.28, 2.62, zl, -1.345)):
        h = (z0 - z1) / 3; r = .34
        for k in range(3):
            q0, q1 = O + t * w0 + d * r * k, O + t * w1 + d * r * k; za, zb = z0 - h * k, z0 - h * (k + 1); b.quad((*q1, zb - (.15 if k == 2 else .02)), (*q0, zb - (.15 if k == 2 else .02)), (*q0, za), (*q1, za), "brick_red", lod=MID)
            if k < 2: n0, n1 = q0 + d * r, q1 + d * r; b.quad((*q0, zb), (*q1, zb), (*n1, zb), (*n0, zb), "paver_brick", lod=MID)
        a, c = O + t * w0, O + t * w1; a1, c1 = a + d * r * 2.6, c + d * r * 2.6; b.collide_quad((*a, z0), (*c, z0), (*c1, z1), (*a1, z1))
    q0, q1 = T1 + t * 2.62, T1 + t * 2.62 + d * .72; low_wall(b, [tuple(q0 + t * .15 - d * .3), tuple(q1 + t * .15)], top=zl + .012, mat="brick_red", thick=.30, base=-1.8, coping=.065, over=0)
    # ---- walls: the tall one behind the upper flight, the two low ones above the lower level, the edges of the bed behind the portico
    kw = dict(mat="brick_red", coping=.065, over=0); low_wall(b, [(13.85, -17.2), (14.05, -15.75), (15.85, -14.92)], top=0.0, thick=.50, base=-1.6, **kw); low_wall(b, [(13.55, -18.7), (13.80, -17.25)], top=-.32, thick=.36, base=-1.8, **kw)
    low_wall(b, [(15.62, -14.72), (19.88, -13.2)], top=[-.37, -.53], thick=.60, base=-1.8, **kw); low_wall(b, [(19.75, -12.62), (24.38, -11.35)], top=-.95, thick=.60, base=-1.8, **kw)
    low_wall(b, [(11.28, -15.2), (11.02, -13.9), (11.30, -12.3)], top=-.50, thick=.30, base=-1.8, **kw); low_wall(b, [(11.42, -11.72), (8.95, -9.25)], top=-.95, thick=.30, base=-1.8, **kw)
    # ---- railings: round black pipe, posts down to the paving
    def rail(P, posts): b.pipe(P, .024, BK, n=(8, 4, 0)); [b.pipe([(x, y, f), (x, y, z)], .022, BK, n=(8, 0, 0), caps=False) for x, y, z, f in posts]
    P = [(12.10, -15.62, .54), (12.10, -15.30, .54), (11.98, -14.32, .02), (12.04, -12.72, .02), (12.30, -11.82, -.45), (12.38, -11.60, -.45)]; rail(P, [(*P[0], -.40), (*P[2], -.95), (*P[3], -.95), (*P[5], -1.40)])
    P = [(13.22, -18.60, .44), (13.42, -16.12, .54), (13.52, -15.14, .02), (13.54, -14.80, .02)]; rail(P, [(*P[0], -.55), (13.26, -18.25, .455, -.55), (13.36, -17.0, .505, -.50), (*P[1], -.40), (*P[3], -.95)])
    P = [(14.10, -14.22, .02), (14.28, -13.90, .02), (14.68, -13.00, -.45), (14.77, -12.76, -.45)]; rail(P, [(*P[0], -.95), (14.48, -13.45, -.215, -1.25), (*P[3], -1.40)])
    fence(b, [(13.24, -18.6), (13.42, -16.1), (13.54, -14.8)], -1, .55); fence(b, [(14.10, -14.22), (14.28, -13.90), (14.77, -12.76)], -1.4, 0)
    under = unary_union([A, B, Polygon(L), Polygon([(11.30, -15.0), (11.75, -15.24), (13.55, -16.17), (13.9, -14.8), (12.2, -14.5)]), Polygon([(11.4, -12.1), tuple(T1 - t * .2), tuple(T1 + t * 2.62), (14.75, -12.85), (12.2, -11.9)])]).buffer(.12).buffer(-.17, join_style=2).simplify(.04)
    b.pit(np.array(orient(under).exterior.coords)[:-1].tolist(), -1.47, open=False)                                                              # the drawn ground stays below all this paving
    b.note("Callaway, forecourt of the lobby: paving pattern, walls and stair are fitted to two photographs and the survey (about 0.3 m); the ledge north of the low wall, the raised corner beside the upper flight and the step heights are read from the survey only.")


def build():
    b = Building("callaway", "Callaway Memorial Center", osm=["way/51287336"], origin=(13, 71), angle=36.15, floors=(-4.30, -.60, 2.80, 6.80)); b.entrance = (AX, YF); b.thrift = "far"
    s = south(b); south_roof(b, s); entrance(b, s); areaway(b); n = north(b); kilgo(b, n); north_roof(b, n); link(b); court_sw(b); court_ne(b); forecourt(b); return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 2000), check="--check" in sys.argv)
