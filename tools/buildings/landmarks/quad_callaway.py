"""Callaway Memorial Center: the old Physics Building of 1919 on the Quad (south wing) and the old Chemistry Building of 1917 toward Kilgo Circle (north wing), both by Henry
Hornbostel, joined in 1993 by a link with a lobby, a tiled canopy and a curved portico. OSM way/51287336.

Frame: x runs to the right (north-east) along the Quad front, y into the building (north-west), z = world height. Roofs and eaves from the 2018 lidar; the walls from ten
photographs solved together with it (poses/callaway.json): 1-3 cm on the Quad front, about 5 cm on the Kilgo front and the link, 10 cm and more in the two courts."""
import json, os, sys, zlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from kit import *
from kit.mesh import unit
from kit.openings import _Leaves

NAMES = {m["name"] for m in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "materials.json"), encoding="utf8"))}
first = lambda *n: next(q for q in n if q in NAMES)
CL, PK, W, GR = "marble_slab", "marble_pink", "marble_white", "marble_grey"                                         # coursed ashlar, pink trim, white mouldings, grey-veined courses
ST, SM, PT = "stucco_cream", "stucco_white", "paint_white"                                                         # old plaster basements, smooth walls of 1993, joinery
TG, TC, WD = first("terracotta_green", "paint_teal"), "terracotta_cream", "wood_soffit"
DK, BK, BR, CU, AL = "bronze_dark", "paint_black", "copper_brown", "roof_copper", "aluminium"

# ---- south wing (walls), north wing (walls)
XA, XB, YF, YK, AX = -38.925, 5.225, -21.38, -6.31, -16.85
NA, NB, NS, NN, XK = -19.80, 28.80, 10.05, 23.82, 4.51
BAYS = [3.555 + 3.08 * k for k in range(6)]                     # Quad windows: distances from the axis
KP = 2.853                                                      # Kilgo windows: spacing
SOF, NSOF = 11.30, 11.28                                        # soffits
TOR0, TOR1 = 2.13, 2.018                                        # lower edge of the torus moulding, south and north
PLAZA = -4.30

# ---------------------------------------------------------------------------------------------- mouldings, (out, up)
TORUS = Profile(0, 0).to(.030, 0).by(0, .034).by(.022, .010).by(0, .020).by(.018, .006).curve(.100, .090, True, 4).curve(-.075, .095, True, 4, join=True).by(-.045, .030).by(0, .055).by(-.05, .03)
PBASE = Profile().by(.075).by(0, .13).torus(.10, .045, 3).by(-.012).by(0, .02).cavetto(-.045, .10, 3).by(0, .04).back()
PCAP = Profile().by(.018).by(0, .03).cyma(.075, .11, True, 3).by(.012).by(0, .09).back()
MOULD = Profile().by(.018).by(0, .030).cyma(.030, .045, True, 3).by(.010).by(0, .035).back()
LEAFB = Profile(0, 0).to(.050, 0).by(.025, .045).by(0, .040).by(-.030, .030).by(0, .010).back()


def swap(pr): """The same moulding for surround(): height becomes the distance from the opening."""; q = Profile(); q.p = [(b, a) for a, b in pr.p]; q.s = list(pr.s); return q


def arc(cx, cz, r, a0, a1, n): t = np.radians(np.linspace(a0, a1, n + 1)); return np.c_[cx + np.cos(t) * r, cz + np.sin(t) * r]


def corner(f, end, foot, top, width, out, mat, base=None, cap=None, zcap=None):
    """Pilaster that wraps an outer corner; f is the wall whose start (0) or end (1) is the corner."""
    q = f.pier(*((0, width) if end == 0 else (f.L - width, f.L)), foot, top, out, wrap=(width, 0) if end == 0 else (0, width), mat=mat)
    if base: q.band(foot, base, mat, lod=MID, min_out=(0, 0, 9))
    if cap: q.band(zcap, cap, mat, lod=MID, min_out=(0, 0, 9))
    return q


# ---------------------------------------------------------------------------------------------- windows of the south wing
EDGE = P.flat(.05, .006)
SW = dict(frame=.10, mat=PT, muntin=.024, reveal=PK, depth=.24)
W1 = Window(1.24, 2.36, Sash(3, 2, 2, stile=.055, rail=.04, foot=.075), surround=(EDGE, PK), use="classroom", **SW)
W2 = Window(1.24, 2.28, Sash(3, 2, 2, stile=.055, rail=.04, foot=.075), surround=(EDGE, PK), sill=dict(h=.06, out=.022, ext=.05, mat=PK), use="office", **SW)
D1 = Window(2.00, 2.36, Sash(2, 2, 2, stile=.05, rail=.04, foot=.075), div_x=[0], mullion=.17, surround=(EDGE, PK), use="classroom", **SW)
D2 = Window(2.00, 2.28, Sash(2, 2, 2, stile=.05, rail=.04, foot=.075), div_x=[0], mullion=.17, surround=(EDGE, PK), sill=dict(h=.06, out=.022, ext=.05, mat=PK), use="office", **SW)
WB = Window(1.29, 1.41, Sash(3, 2, 2, stile=.05, rail=.04, foot=.07), frame=.09, mat=PT, muntin=.024, depth=.22, use="office")
DB = Window(2.00, 1.41, Sash(2, 2, 2, stile=.05, rail=.04, foot=.07), div_x=[0], mullion=.17, frame=.09, mat=PT, muntin=.024, depth=.22, use="office")
WC = Window(1.30, 1.53, Sash(3, 1, 1, stile=.05, rail=.045, foot=.07), frame=.10, mat=PT, muntin=.026, depth=.20, use="office")


class Palladian(Window):
    """The white three-part window under a fan of turned spokes, as in the niche over the entrance and in the middle of the court side."""
    def __init__(self, zs=3.16, **kw):
        fan = Fan(rings=((.56, .125),), spokes=((0, .51, 15, .028), (.61, 1.0, 25, .028)), n=20, stilt=0, bar=.38)
        super().__init__(2.78, zs + 1.39, shape="round", fan=fan, div_x=[-.73, .73], mullion=.34, frame=.15, mat=PT, muntin=.026, segs=(24, 12, 6),
                         lights={(0, 0): Fixed(1, 5, .055), (1, 0): Fixed(3, 5, .045), (2, 0): Fixed(1, 5, .055)}, use="hall", **kw)
        self.zs = zs

    def fill(self, p, mat):
        super().fill(p, mat); y = self.depth; zs = self.zs; f = zs - .44                                                            # f: underside of the entablature
        ent = Profile().by(.03).by(0, .13).by(.012).by(0, .13).cyma(.05, .06, True, 3).by(.02).by(0, .05).by(-.03, .015).back()
        path = [(-1.39, y), (-1.39, y - .045), (-1.22, y - .045), (-1.22, y), (-.86, y), (-.86, y - .115), (-.60, y - .115), (-.60, y), (.60, y), (.60, y - .115), (.86, y - .115), (.86, y), (1.22, y), (1.22, y - .045), (1.39, y - .045), (1.39, y)]
        p.sweep(path, ent, PT, z=f, lod=FINE, bevel=0); p.sweep([(-1.39, y - .02), (1.39, y - .02)], P.band(.10, .38), PT, z=f, lod=(1,))
        for s in (-1, 1):
            for x, half in ((s * .74, 0), (s * 1.31, 1)):                                                                          # turned colonnettes with twisted shafts; half pilasters at the walls
                if half: p.box(x - .07, x + .07, y - .045, y, .02, f, PT, skip="BD", lod=FINE); p.box(x - .085, x + .085, y - .065, y, f - .16, f, PT, skip="BT", lod=FINE); continue
                with p.at(x, y - .055, 0) as q:
                    q.box(-.105, .105, -.085, .05, .02, .16, PT, skip="BD", lod=FINE)
                    q.revolve(Profile(.095, .16).to(.095, .20).torus(.05, .012, 2).to(.052, .27).to(.082, .42).to(.050, .60).to(.075, .68).to(.075, .72).to(.055, .75).to(.082, .80).to(.082, .85).to(.074, .88), PT, n=(8,), caps=False, lod=FINE)
                    twist(q, .074, .88, f - .22, PT)
                    q.revolve(Profile(.066, f - .22).to(.09, f - .20).to(.09, f - .175).to(.068, f - .16).to(.072, f - .10).to(.105, f - .035), PT, n=(8,), caps=False, lod=FINE)
                    q.box(-.115, .115, -.10, .05, f - .035, f, PT, skip="BT", lod=FINE)
        p.box(-1.39, 1.39, y - .05, y, 0, .055, PT, skip="BD", lod=MID)
        n = 25; R = 1.24                                                                                                           # little knobs at the ends of the outer spokes
        for k in range(1, n): a = np.pi * k / n; c, s = np.cos(a) * (R - .055), np.sin(a) * (R - .055); h = .026; p.quad((c, y + .006, zs + s - h), (c + h, y + .006, zs + s), (c, y + .006, zs + s + h), (c - h, y + .006, zs + s), PT, lod=FINE)


def twist(p, r, z0, z1, mat, n=6, turns=1.6, rows=9, ridge=.22):
    """Shaft with a spiral fluting."""
    t = np.linspace(0, 2 * np.pi, 2 * n + 1); z = np.linspace(z0, z1, rows + 1); k = np.where(np.arange(2 * n + 1) % 2 == 0, 1.0, 1 - ridge)
    P = np.array([[(np.cos(a + turns * 2 * np.pi * (h - z0) / (z1 - z0)) * r * q, np.sin(a + turns * 2 * np.pi * (h - z0) / (z1 - z0)) * r * q, h) for h in z] for a, q in zip(t, k)]); p.grid(P, mat, lod=FINE)
    p.box(-r * .9, r * .9, -r * .9, 0, .16, z1 + .18, mat, skip="BTD", lod=(1,))


NICHE = Palladian(depth=.02, reveal=PT)
COURT = Palladian(depth=.30, reveal=PK, surround=(EDGE, PK))


# ---------------------------------------------------------------------------------------------- bracketed cornice of the south wing
def scroll():
    """Bracket of green and cream terracotta: x = 0 its middle, y = 0 the wall, z = 0 the soffit."""
    p = Part(); O = [(0, 0), (0, -.53), (-.07, -.565), (-.135, -.48), (-.115, -.385), (-.24, -.28), (-.44, -.245), (-.66, -.315), (-.80, -.27), (-.83, -.11), (-.80, 0)]; a, e, t = .135, .034, .020
    q = np.array(O); d = unit(np.roll(q, -1, 0) - np.roll(q, 1, 0)); I = q + np.c_[-d[:, 1], d[:, 0]] * -t; I[0], I[-1] = O[0], O[-1]; I[1:-1, 0] = np.minimum(I[1:-1, 0], 0)                              # the green field lies a little behind the cream edges
    p.grid(np.stack([np.c_[np.full(9, -a + e), I[1:-1]][::-1], np.c_[np.full(9, a - e), I[1:-1]][::-1]]), TG, sharp_v=[], lod=FINE)
    for s in (-1, 1):
        x0, x1 = sorted((s * (a - e), s * a)); p.poly([(s * a, y, z) for y, z in (O if s > 0 else O[::-1])], TC, lod=FINE); p.grid(np.stack([np.c_[np.full(10, x0), q[1:]][::-1], np.c_[np.full(10, x1), q[1:]][::-1]]), TC, lod=FINE)
    p.quad((-a + e, -.150, -.352), (a - e, -.150, -.352), (a - e, -.215, -.300), (-a + e, -.215, -.300), TC, lod=FINE)
    B = [(0, 0), (0, -.55), (-.80, -.28), (-.82, 0)]; p.quad((-a, 0, -.55), (a, 0, -.55), (a, -.80, -.28), (-a, -.80, -.28), TG, lod=(1,)); p.quad((-a, -.82, -.28), (a, -.82, -.28), (a, -.82, 0), (-a, -.82, 0), TG, lod=(1,))
    for s in (-1, 1): p.poly([(s * a, y, z) for y, z in (B if s > 0 else B[::-1])], TC, lod=(1,))
    return p


def coffer(w=.78, d=.74, gap=.965, depth=.95):
    """Sunk soffit panel between two brackets: brown frame and a cream step; the panel itself is the common soffit .08 above."""
    p = Part(); c = -(depth + .02) / 2 - .02; O = [(-gap / 2, -depth), (gap / 2, -depth), (gap / 2, 0), (-gap / 2, 0)]; A = [(-w / 2, c - d / 2), (w / 2, c - d / 2), (w / 2, c + d / 2), (-w / 2, c + d / 2)]; e = .055; B = [(-w / 2 + e, c - d / 2 + e), (w / 2 - e, c - d / 2 + e), (w / 2 - e, c + d / 2 - e), (-w / 2 + e, c + d / 2 - e)]
    for k in range(4):
        j = (k + 1) % 4; p.quad((*O[j], 0), (*O[k], 0), (*A[k], 0), (*A[j], 0), WD, lod=FINE); p.quad((*A[j], 0), (*A[k], 0), (*B[k], .08), (*B[j], .08), TC, lod=FINE)
    return p


def vent(open_):
    """Small framed opening in the green frieze."""
    p = Part(); p.box(-.10, .10, -.035, 0, 0, .21, TC, skip="B", lod=FINE, bevel=0); p.quad((-.06, -.037, .035), (.06, -.037, .035), (.06, -.037, .175), (-.06, -.037, .175), "shadow_void" if open_ else TG, lod=FINE); return p


def rope(b, path, z, out, r=.045, step=.105):
    """Twisted rope moulding: half round with slanting cream strands on a dark ground."""
    b.sweep(path, Profile(0, 0).to(out, 0).torus(2 * r, r, 3).back(), WD, z=z, lod=MID)
    for a, c in zip(path[:-1], path[1:]):
        a, c = np.asarray(a, float), np.asarray(c, float); L = np.linalg.norm(c - a); d = (c - a) / L; n = np.array([d[1], -d[0]]); m = max(1, int(L / step)); u = (np.arange(m) + .5) * L / m; k = L / m * .30; s = step * .26
        at = lambda uu, o, zz: np.c_[a + d * uu[:, None] + n * o, np.full(m, zz)]; P = np.stack([at(u - s - k, out + r * .42, z + r * .10), at(u - s + k, out + r * .42, z + r * .10), at(u + s + k, out + r * 1.05, z + r * 1.25), at(u + s - k, out + r * 1.05, z + r * 1.25)], 1).reshape(-1, 3)
        b.emit(P, (np.array([[0, 1, 2], [0, 2, 3]])[None] + np.arange(m)[:, None, None] * 4).reshape(-1, 3), np.stack([np.tile([*(n * .75), -.66], (m, 1))] * 2 + [np.tile([*n, 0], (m, 1))] * 2, 1).reshape(-1, 3), P[:, [0, 2]], TC, lod=FINE)


def cornice(b, w, r):
    F, E, K, S = w; back = [(-3.10, YK), (XA, YK)]                                                                               # the court side ends at the link
    r.eaves(w, slope=False, drop=r.z - SOF - .08, mat=TC, fascia=Profile(-.02, -.08).to(0, -.08).to(0, -.02).to(-.02, -.02), fascia_mat=WD)
    ring = offset_ring(w.pts, .97); board = Profile(-.06, 0).to(.012, 0).by(0, .022).by(-.012).by(0, .125).by(.02).by(0, .015).cyma(.12, .075, False, 3).by(.012).by(0, .02).back(-.06)
    b.sweep(ring, board, WD, z=11.16, closed=True, tol=(0, .02, .3)); b.dentils(np.r_[ring[[0]], ring[[1]]], WD, w=.028, h=.075, d=.016, step=.056, z=11.195, out=.0) if False else None
    run = [f for f in (F, E, S)]; path = [(XA, YK), (XA, YF), (XB, YF), (XB, YK)]
    for q in (path, [(-3.10, YK), (XA, YK)]):
        b.sweep(q, MOULD, TC, z=10.65, lod=MID); b.sweep(q, LEAFB, TG, z=10.76, lod=MID); rope(b, q, 10.885, .055)
        b.sweep(q, Profile().by(.045).by(0, .03).by(-.02, .015).back(), TC, z=11.255, lod=FINE)
    B, C, V = scroll(), {}, [vent(True), vent(False)]
    def side(p, us, lo, hi, first=0):
        """Brackets at us, coffers and vents between them; lo, hi: where the plain soffit begins and ends."""
        for u in us: p.put(B, u, 0, SOF, col=False)
        for i, (a, c) in enumerate(zip(us[:-1], us[1:])):
            g = round(c - a, 3); C.setdefault(g, coffer(w=min(.78, g - .40), gap=g, depth=.97)); p.put(C[g], (a + c) / 2, 0, SOF, col=False); p.put(V[(i + first) % 2], (a + c) / 2, 0, 11.05, col=False)
        for a, c in ((lo, us[0]), (us[-1], hi)):
            if c - a > .02: p.quad((c, -.97, SOF), (a, -.97, SOF), (a, 0, SOF), (c, 0, SOF), WD, lod=FINE)
    U = [22.075 + s * (k + .5) * 1.2349 for s in (-1, 1) for k in range(18)]
    with b.at(XA, YF, 0) as p: side(p, sorted(U), 0, 44.15)
    L = YK - YF; us = list(np.linspace(0.12, L - .12, 13))
    with b.at(XB, YF, 0, rot=90) as p: side(p, us, 0, L)
    with b.at(XA, YK, 0, rot=270) as p: side(p, us, 0, L, 1)
    ub = [XB + 16.85 + s * (k + .5) * 1.2349 for s in (-1, 1) for k in range(18)]; ub = sorted(u for u in ub if u > XB + 3.10 + .15)
    with b.at(XB, YK, 0, rot=180) as p: side(p, ub, XB + 3.10, 44.15, 1)
    for x, y, rot in ((XA, YF, -45), (XB, YF, 45), (XB, YK, 135), (XA, YK, 225)):                                                 # the corner: a longer bracket on the diagonal between two small coffers
        with b.at(x, y, SOF, rot=rot) as p:
            p.quad((.686, -.686, 0), (0, -1.372, 0), (-.686, -.686, 0), (0, 0, 0), WD, lod=FINE)
            with p.at(0, -.02, 0) as q: q.put(B, 0, -.22, 0, col=False)
    b.note("Callaway: spacing of the eave brackets is measured on the Quad front and at the north-east end; the other two sides repeat it.")


# ---------------------------------------------------------------------------------------------- south wing
def south(b):
    w = b.walls([(XA, YF), (XB, YF), (XB, YK), (XA, YK)], z1=SOF + .08, mat=CL, name="south"); F, E, K, S = w
    for f in w: f.zone(-9, 1.84, ST); f.zone(1.84, TOR0 + .02, GR); f.zone(3.34, 3.765, PK); f.zone(10.07, 10.70, PK); f.zone(10.70, 12, TG)
    ux, uy = (lambda f, x: f.u_of(x, f.a[1])), (lambda f, y: f.u_of(f.a[0], y))
    # ---- Quad front
    for s in (-1, 1):
        for d in BAYS: u = ux(F, AX + s * d); F.put(W2, u, 7.77); F.put(W1, u, 3.79); F.put(WB, u, .42)
    # ---- the two ends: single, double, single
    for f, Y in ((E, (-19.38, -13.85, -10.10)), (S, (-17.55, -13.80, -10.10))):
        for y, a, c, d in zip(Y, (W2, D2, W2), (W1, D1, W1), (WB, DB, WB)): u = uy(f, y); f.put(a, u, 7.77); f.put(c, u, 3.79); f.put(d, u, .42)
    b.note("Callaway: the rear window of the south-west end and the basement windows of both ends are not seen on any photograph; they follow the other end and the rows above them.")
    # ---- court side
    for x in (-7.135, -10.215, -13.295, -20.405, -23.485, -26.565, -29.645, -32.725, -35.805): K.put(W2, ux(K, x), 7.77); K.put(W1, ux(K, x), 3.79)
    n = K.recess(Void(2.78, 5.76, shape="round", depth=.34, passage=False, reveal=PK, surround=(EDGE, PK), segs=(24, 12, 6)), ux(K, AX), 3.79); n.zone(0, 12, PK); n.put(Palladian(depth=.02, reveal=PT), n.L / 2, 5.0)
    with n.on(n.L / 2) as p:
        for x in (-.74, .74): p.box(x - .012, x + .012, -.004, 0, 3.80, 4.93, "sign_dark", skip="BTD", lod=FINE)
        p.box(-1.39, 1.39, -.035, 0, 4.93, 5.0, PK, skip="B", lod=MID)
    for x in (AX, -20.41, -23.485, -26.565, -29.645, -32.725, -35.805):
        K.put(WC, ux(K, x), .23)
        if x < AX - 1: K.put(WC, ux(K, x), -2.95)
    for x in (-18.63, -21.95, -25.02, -28.10, -31.18, -34.26):
        with K.on(ux(K, x)) as p: p.box(-.35, .35, -.012, 0, -4.4, 1.84, GR, skip="BTD", lod=MID, bevel=0)
    b.note("Callaway, court side of the south wing: five bays next to the link are measured on one photograph, those farther south-west continue the rhythm; the lower row of basement windows is only partly seen.")
    # ---- mouldings
    fil = Profile().by(.022).by(0, .026).by(-.012, .012).back(); w.band(3.758, fil, PK, lod=MID)
    b.sweep([(XB, YF), (XB, YK), (XA, YK), (XA, YF)], TORUS, W, z=TOR0, cut=((1, 1, 0), (1, -1, 0)), tol=(0, .02, .2))
    for f, e in ((F, 0), (F, 1), (K, 0), (K, 1)): corner(f, e, TOR0 + .37, 10.65, .92, .04, PK, PBASE, PCAP, 9.95)
    q = K.pier(ux(K, -3.40), ux(K, -4.70), TOR0 + .37, 10.65, .04, mat=PK); q.band(TOR0 + .37, PBASE, PK, lod=MID, min_out=(0, 0, 9)); q.band(9.95, PCAP, PK, lod=MID, min_out=(0, 0, 9))
    # ---- downpipes: out of the soffit, back to the wall, over the torus
    for f, u in [(F, ux(F, AX + s * d)) for s in (-1, 1) for d in (5.37, 14.33)] + [(K, ux(K, x)) for x in (-11.60, -31.18)]:
        with f.on(u) as p: p.downpipe(-.05 if f is F else -4.0, 10.55, mat=BR, r=.055, off=.105, head=False, jog=(2.60, .15)); p.pipe([(0, -.105, 10.53), (0, -.13, 10.62), (0, -.50, 10.98), (0, -.50, SOF + .06)], .055, BR, n=(8, 4, 0), caps=False)
    with F.on(ux(F, -19.10), 8.42) as p:                                                                                          # floodlight beside the arch
        p.box(-.05, .05, -.12, 0, -.06, .06, PT, skip="B", lod=FINE)
        with p.at(0, -.13, 0, tilt=(-18, 0)) as q: q.box(-.20, .20, -.36, 0, -.30, .34, PT, lod=MID, bevel=0); q.quad((-.17, -.362, -.27), (.17, -.362, -.27), (.17, -.362, .31), (-.17, -.362, .31), "glass_frosted", lod=FINE); q.box(-.04, .04, -.22, -.14, .34, .40, BK, skip="D", lod=FINE)
    return w


def south_roof(b, w):
    r = b.roof(offset_ring(w.pts, 1.19), z=11.48, stages=[stage(run=.70, rise=.115), stage(run=.10, rise=.045, mat=DK), stage(pitch=20.7)], mat="roof_tile"); cornice(b, w, r)
    b.box(-25.15, -3.12, -13.30, -6.40, 11.7, 14.18, SM, skip="D", lod=ALL, top="roof_membrane", bevel=0)                              # the white deck over the court half of the roof
    b.sweep([(-3.12, -6.40), (-25.15, -6.40), (-25.15, -13.30), (-3.12, -13.30)], Profile(-.10, 0).to(.04, 0).by(0, .10).to(-.10, .10).to(-.10, 0), "metal_panel_light", z=14.18, lod=MID)
    b.box(-32.0, -30.2, -14.0, -7.0, 11.9, 14.45, "metal_panel_light", skip="DT", lod=ALL)                                            # long rooflight at the south-west end of the deck
    with b.at(-31.1, -10.5, 14.45, rot=90) as p: p.skylight(1.9, 7.1, kind="flat", mat="metal_panel_light", glass="glass_frosted", curb=.05)
    b.box(-9.4, -8.6, -8.4, -7.6, 14.1, 14.75, BR, skip="D", lod=MID)
    return r


# ---------------------------------------------------------------------------------------------- the entrance on the Quad
def leaves():
    """Acanthus spray at one side of the lettered disc, 0.55 m long: ribs that fan out and curl down."""
    p = Part(); rng = np.random.default_rng(5)
    for k in range(7):
        a = np.radians(8 + k * 17.0); L = .50 - .045 * abs(k - 2); w = .055; n = 5; t = np.linspace(0, 1, n + 1); cx = .22 + t * L * np.cos(a * .55 - .25) ; cz = -.02 - .30 * t * np.sin(a * .85) + .10 * t * (1 - t) * 2 - .05 * k * t * .4; o = -.05 - .10 * np.sin(np.pi * np.clip(t * .9 + .1, 0, 1)); ww = w * np.sin(np.pi * np.clip(t * .82 + .18, 0, 1)) + .006
        d = np.gradient(np.c_[cx, cz], axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; m = np.c_[-d[:, 1], d[:, 0]] * ww[:, None]
        G = np.stack([np.c_[cx - m[:, 0], o + .045, cz - m[:, 1]], np.c_[cx, o, cz], np.c_[cx + m[:, 0], o + .045, cz + m[:, 1]]], 1); p.grid(G, W, sharp_v=[1], lod=FINE)
    p.plate([(.05, -.33), (.45, -.30), (.68, -.08), (.62, .06), (.30, .06), (.05, .02)], .03, W, lod=MID, bevel=0); return p


def entrance(b, w):
    F = w[0]; u = F.u_of(AX, YF); y0 = YF; fl = .60
    # ---- the passage and its glass door
    n = F.recess(Void(2.14, 4.23 - fl, depth=1.0, reveal=PK), u, fl); n.zone(-9, 9, PK)
    n.put(Door(1.84, 2.41, leaves=2, leaf=Leaf("gg", (.62,), stile=.085, kick=.12, handle="bar", hmat=AL, plate=False, closer=True), frame=.055, mat=PT, glass="glass_window", depth=.03, use="lobby", button=False, reader=False), n.L / 2, fl)
    with n.on(n.L / 2) as p:
        for z, h, t, wd in ((4.02, .065, "THE", None), (3.80, .115, "LOULA WALKER", 1.42), (3.655, .065, "AND", None), (3.455, .115, "ELY REEVES", 1.12), (3.265, .11, "CALLAWAY SR.", 1.36), (3.115, .072, "MEMORIAL CENTER", 1.20)): p.letters(t, h, DK, z=z, width=wd, y=-.004)
    with F.on(u) as p:
        for s in (-1, 1):
            x = s * 1.07; e = -s * .004; a, c = (.66, .96); q = [(x + e, a, fl), (x + e, c, fl), (x + e, c, 4.23), (x + e, a, 4.23)]; p.quad(*(q if s < 0 else q[::-1]), GR, lod=FINE)
            q = [(x + e, .49, fl), (x + e, .505, fl), (x + e, .505, 4.23), (x + e, .49, 4.23)]; p.quad(*(q if s < 0 else q[::-1]), "sign_dark", lod=FINE)
        # ---- flat grey frame, lettered disc between two leaf sprays, ledge under the niche
        p.plate([(1.07, fl), (1.42, fl), (1.42, 4.53), (-1.42, 4.53), (-1.42, fl), (-1.07, fl), (-1.07, 4.23), (1.07, 4.23)], .035, GR, lod=MID, bevel=0)
        p.box(-1.86, 1.86, -.075, 0, 4.90, 5.0, W, skip="B", lod=MID)
        with p.at(0, 0, 4.60) as q:
            t = np.linspace(0, np.pi / 2, 5); R, H = .36, .11; rings = [np.c_[np.cos(a := np.linspace(0, 2 * np.pi, 25)) * R * np.cos(k), np.full(25, -.16 - H * np.sin(k)), np.sin(a) * R * np.cos(k)] for k in t]
            q.grid(np.stack(rings, 1)[:, :, :], GR, lod=MID); a = np.linspace(0, 2 * np.pi, 25); q.grid(np.stack([np.c_[np.cos(a) * R, np.zeros(25), np.sin(a) * R], np.c_[np.cos(a) * R, np.full(25, -.16), np.sin(a) * R]], 1), GR, lod=MID)
            q.letters("CALLAWAY", .075, "sign_dark", z=-.045, width=.52, y=-.276); q.put(leaves(), 0, 0, -.10); q.put(leaves(), 0, 0, -.10, mirror=True)
    b.surround([(XB, TOR0), (AX + 1.42, TOR0), (AX + 1.42, 4.53), (AX - 1.42, 4.53), (AX - 1.42, TOR0), (XA, TOR0)], swap(TORUS), W, y=YF, lod=ALL, cut=((1, 1, 0), (1, -1, 0)), tol=(0, .02, .2))   # the torus turns up round the door
    # ---- the niche above
    n = F.recess(Void(2.78, 4.55, shape="round", depth=1.10, passage=False, reveal=PK, surround=(P.flat(.035, .006), PK), segs=(24, 12, 6)), u, 5.0); n.zone(0, 12, PK); n.put(NICHE, n.L / 2, 5.0)
    with F.on(u) as p:
        for s in (-1, 1): q = [(s * 1.387, .55, 5.0), (s * 1.387, .562, 5.0), (s * 1.387, .562, 8.16), (s * 1.387, .55, 8.16)]; p.quad(*(q if s < 0 else q[::-1]), "sign_dark", lod=FINE)
    # ---- steps, kerb walls, bridge
    a = 1.975; lv = ((-24.95, .33), (-22.90, .47), (-21.62, fl))
    for (ya, z), yb in zip(lv, (-22.90, -21.62, YF + .02)): b.box(AX - (a if ya < -22 else 1.42), AX + (a if ya < -22 else 1.42), ya, yb, -.6, z, W if ya < -24 or ya > -22 else "step_concrete", skip="DB", collide=True)
    b.poly([(AX - 1.07, YF, fl + .002), (AX + 1.07, YF, fl + .002), (AX + 1.07, YF + 1.0, fl + .002), (AX - 1.07, YF + 1.0, fl + .002)], "slate_paving" if "slate_paving" in NAMES else W); b.collide_quad((AX - 1.07, YF, fl), (AX + 1.07, YF, fl), (AX + 1.07, YF + 1.0, fl), (AX - 1.07, YF + 1.0, fl))
    for s in (-1, 1):
        x0, x1 = sorted((AX + s * 1.975, AX + s * 2.425)); b.box(x0, x1, -25.15, -22.85, -.5, .50, ST, skip="D", collide=True); b.box(x0, x1, -22.85, YF, -.5, .47, ST, skip="DB", collide=True)
    with b.at(AX - 2.72, -24.55, 0) as p: p.slab([(.33, -.4), (.33, .72), (-.33, .47), (-.33, -.4)], -.29, .29, GR, lod=MID); p.collide_box(-.29, .29, -.33, .33, -.4, .6)
    b.note("Callaway: steps and kerb walls of the Quad entrance are measured to about 10 cm; the depth of the middle step is a guess, bushes hide it.")


def areaway(b):
    """Kerb and pipe railing in front of the basement windows; the areaway behind them (1.2 m wide, 3.8 m deep in the survey) is drawn closed."""
    y = -22.68; g = lambda x: float(b.ground(x, y - .35))
    for xs, wall, s in (((-38.7, -36.1, -33.65, -31.2, -28.8, -26.3, -23.9, -21.4), -38.7, 1), ((.6, -2.0, -4.55, -6.95, -9.45, -11.9), .6 + 4.2, -1)):
        x0, x1 = xs[0], xs[-1]; e = AX - s * 2.20; lo, hi = sorted((x0, e)); z = [g(x) for x in xs]
        if s < 0: b.box(lo - .0, XB - .4, y - .10, y + .10, -.8, .30, ST, skip="D", lod=MID, collide=True)
        else: b.box(XA + .2, hi, y - .10, y + .10, -.8, .30, ST, skip="D", lod=MID, collide=True)
        end = XA + .2 if s > 0 else XB - .4; b.box(*sorted((end, end + s * .2)), y - .1, YF, -.8, .30, ST, skip="D", lod=MID, collide=True); xs = list(xs) if s > 0 else [end - .1] + list(xs); xs[0] = end + s * .1
        for h, r in ((1.30, .030), (.82, .027)): b.pipe([(xs[0], YF - .02, h), (xs[0], y, h), (xs[-1] + s * .30, y, h)], r, BK, n=(8, 4, 0), caps=True)
        for x in xs: b.pipe([(x, y, .30), (x, y, 1.30)], .027, BK, n=(8, 4, 0), caps=False); b.disc(x, y - .0, 0, .001, .001, BK, 3) if False else b.box(x - .06, x + .06, y - .06, y + .06, .30, .325, BK, skip="D", lod=FINE)
        # ---- beside the entrance the rail rises and returns along the bridge to the wall
        xe = e; q = xs[-1] + s * .30
        for h0, h1 in ((1.30, 1.62), (.82, 1.10)): t = np.linspace(0, 1, 6); b.pipe([(q + (xe - q) * k, y, h0 + (h1 - h0) * (3 * k * k - 2 * k ** 3)) for k in t] + [(xe, YF - .02, h1)], .028, BK, n=(8, 4, 0), caps=False)
        b.pipe([(xe, y, .47), (xe, y, 1.62)], .028, BK, n=(8, 4, 0), caps=False); b.pipe([(xe, YF - .10, 1.62), (xe, y + .35, .47)], .02, BK, n=(6, 4, 0), caps=False)
        n = int(abs(xs[-1] - xs[0]) / .10); u = np.linspace(xs[0], xs[-1], n + 1)[1:-1]; V = np.concatenate([np.c_[u - .022, np.full(n - 1, y), np.full(n - 1, 1.325)], np.c_[u + .022, np.full(n - 1, y), np.full(n - 1, 1.325)], np.c_[u, np.full(n - 1, y), np.full(n - 1, 1.375)]]); i = np.arange(n - 1); I = np.c_[i, i + n - 1, i + 2 * (n - 1)]
        for nn, J in (((0, -1.0, 0), I), ((0, 1.0, 0), I[:, [1, 0, 2]])): b.emit(V, J, np.broadcast_to(nn, V.shape), V[:, [0, 2]], BK, lod=FINE)                 # saw-tooth strip on the top rail
        b.collide_box(*sorted((xs[0], xe)), y - .05, y + .05, .2, 1.4)
    b.note("Callaway: the areaway in front of the Quad basement (1.2 m wide, floor about 3.8 m below the lawn in the survey) is drawn closed at lawn level because the terrain has no holes; windows below the visible row are left out.")


# ---------------------------------------------------------------------------------------------- north wing
NW = dict(mat=DK, glass="glass_window", muntin=.03, reveal=PK, depth=.20, use="office")
BAR = lambda h, t: dict(div_z=[h - t], mullion=.055, frame=.065)
FX = Fixed(1, 1, .03)
S24 = Profile(0, 0).to(.24, 0).to(.24, .018).to(.012, .018).to(0, .010)
N3 = Window(1.25, 1.909, FX, surround=(S24, PK), sill=dict(h=.17, out=.03, ext=.24, mat=PK), **BAR(1.909, .47), **NW)
N2 = Window(1.25, 2.348, FX, surround=(S24, PK), **BAR(2.348, .57), **NW)
NG = dict(mat=DK, glass="glass_window", depth=.26, use="classroom")
B1 = Window(1.48, 1.827, FX, frame=.065, **NG); B0 = Window(1.48, 2.11, FX, **BAR(2.11, .70), **NG)
C1 = Window(.896, 1.827, FX, frame=.065, **NG); C0 = Window(.896, 2.11, FX, **BAR(2.11, .70), **NG)
BLIND = Panel(1.48, 2.11, ST, .14)
WIDE3 = Window(2.03, 1.909, FX, surround=(S24, PK), sill=dict(h=.17, out=.03, ext=.24, mat=PK), **BAR(1.909, .47), **NW)
WIDE2 = Window(2.03, 2.348, FX, surround=(S24, PK), **BAR(2.348, .57), **NW)


class Hooded(Window):
    """The three middle windows of the second floor: moulded surround with ears, frieze and a cornice, over the middle one a pediment."""
    def __init__(self, tri): self.tri = tri; super().__init__(1.25, 2.348, FX, **BAR(2.348, .57), **NW)
    def fill(self, p, mat):
        super().fill(p, mat); a, h = self.w / 2, self.h; pr = Profile(0, 0).to(.012, .0).to(.012, .022).to(.135, .022).to(.140, .036).to(.200, .036).to(.215, .055).to(.24, .055).to(.24, 0)
        e = .055; k = h - .16; path = [(a, 0), (a, h), (-a, h), (-a, 0)]; p.surround(path, pr, PK, lod=MID, bevel=0)
        for s in (-1, 1): x0, x1 = sorted((s * (a + .235), s * (a + .24 + e))); p.box(x0, x1, -.055, 0, k, h + .24, PK, skip="B", lod=MID, bevel=0)
        z = h + .24; p.box(-a - .21, a + .21, -.045, 0, z, z + .17, PK, skip="BT", lod=MID, bevel=0); c = Profile().by(.05).by(0, .03).cavetto(.03, .03, 2).by(.09).by(0, .085).by(.015).cyma(.045, .055, False, 3).by(.01).by(0, .02).back(); t = z + .17
        p.sweep([(-a - .24, 0), (-a - .24, -.02), (a + .24, -.02), (a + .24, 0)], c, PK, z=t, lod=MID, bevel=0)
        if self.tri:
            hc = c.height; H = .36; b = a + .24 + .24; p.poly([(-b, -.04, t + hc), (b, -.04, t + hc), (0, -.04, t + hc + H)], PK, lod=MID); p.sweep([(-b, 0, t + hc - .045), (0, 0, t + hc + H - .02), (b, 0, t + hc - .045)], Profile().by(.06).by(0, .02).by(.11).by(0, .05).cyma(.05, .05, False, 3).by(.01).by(0, .015).back(), PK, lod=MID, cut=((1, 0, 0), (1, 0, 0)), bevel=0)


def kilgo_door():
    """Glazed screen in the arch: double door between two side lights, two transom bars, one more bar in the head."""
    fl = PLAZA + .03; h = 1.49 - fl; zh, zt, zu = -1.81 - fl, -1.40 - fl, .48 - fl
    def extra(p): p.mbar(-.91, zu, .91, zu, .065, 1.11 + .001, 1.19, DK, lod=MID); p.letters("537", .105, "paint_white", z=-1.665 - fl, y=1.11 + .045, font="DejaVu Sans")
    d = Door(3.20, h, leaves=2, leaf=Leaf("gg", (.655,), stile=.125, kick=.17, handle="pull", hmat=DK, plate=False, hardware=True), shape="round", side=.60, transom=h - .06 - zh, mat=DK, glass="glass_window", frame=.06, mullion=.075, depth=1.11, reveal=GR, use="lobby", segs=(24, 12, 6), reader=True, extra=extra)
    d.div_z = [zh, zt]; d.lights[(1, 1)] = d.lights[(0, 1)] = d.lights[(2, 1)] = Fixed(1, 1, .02); d.lights[(0, 0)] = d.lights[(2, 0)] = Fixed(1, 1, .02); d.light = Fixed(1, 1, .02); return d, fl


def north(b):
    w = b.walls([(NA, NS), (NB, NS), (NB, NN), (NA, NN)], z1=NSOF, mat=CL, name="north"); SE, EN, K, SWE = w
    for f in w: f.zone(-9, 1.652, ST); f.zone(1.652, TOR1 + .02, GR); f.zone(3.235, 3.493, PK); f.zone(9.942, 12, PK)
    ux, uy = (lambda f, x: f.u_of(x, f.a[1])), (lambda f, y: f.u_of(f.a[0], y))
    # ---- Kilgo front: fifteen bays round the arch
    for k in range(-7, 8):
        d = k * KP; u = ux(K, XK - d); K.put(N3, u, 7.446); K.put(Hooded(k == 0) if abs(k) < 2 else N2, u, 3.487)
        if k == 0: continue
        if abs(k) == 1: u = ux(K, XK - np.sign(k) * 3.415); K.put(C1, u, -.175); K.put(C0, u, -3.956)
        else: K.put(B1, u, -.175); K.put(BLIND if k in (5, 7) else B0, u, -3.956)
    D, fl = kilgo_door(); K.put(D, ux(K, XK), fl)
    with K.on(ux(K, XK)) as p:
        g = PLAZA - .4; A = arc(0, -.11, 1.60, 0, 180, 24); p.plate([(1.60, g), (2.651, g), (2.651, TOR1 + .01), (-2.651, TOR1 + .01), (-2.651, g), (-1.60, g)] + A[::-1].tolist(), .018, GR, lod=MID, bevel=0)
        rim = Profile(0, 0).to(0, .030).to(.055, .030).to(.070, .018).to(.070, .0); p.surround(np.r_[[(1.60, -3.40)], arc(0, -.11, 1.60, 0, 180, 24), [(-1.60, -3.40)]], rim, PK, lod=MID, bevel=0)
        q = np.r_[[(1.60, -3.40)], arc(0, -.11, 1.60, 0, 180, 24), [(-1.60, -3.40)]]; c = np.array([0, -.11]); v = [c + (x - c) * (1 - .004 / 1.6) for x in q]; p.grid(np.stack([[(x, .22, z) for x, z in v], [(x, 0, z) for x, z in v]], 1)[::-1][:, ::-1], PK, sharp_u=[1, len(v) - 2], lod=MID)
        for s in (-1, 1): x0, x1 = sorted((s * 1.575, s * 2.03)); p.box(x0, x1, -.045, .40, g, -3.40, GR, skip="BD", lod=MID)
        p.box(-2.142, 2.142, -.03, 0, 2.35, 3.20, W, skip="B", lod=MID); [p.box(x - .004, x + .004, -.0315, -.03, 2.35, 3.20, "sign_dark", skip="BTDLR", lod=FINE) for x in (-1.24, 1.22)]; p.letters("CALLAWAY", .345, DK, z=2.60, width=2.13, y=-.035)
        p.poly([(-1.6, -.05, fl + .001), (1.6, -.05, fl + .001), (1.6, 1.12, fl + .001), (-1.6, 1.12, fl + .001)], "step_stone"); p.collide_quad((-1.6, -.05, fl), (1.6, -.05, fl), (1.6, 1.2, fl), (-1.6, 1.2, fl))
    # ---- north-east end
    for y, a, c, bw in ((13.35, N3, N2, 1.5), (16.88, WIDE3, WIDE2, 1.85), (20.46, N3, N2, 1.5)): u = uy(EN, y); EN.put(a, u, 7.446); EN.put(c, u, 3.487); EN.put(Panel(bw, 1.82, ST, .16), u, -.175)
    # ---- toward the north-east court
    us = [10.49 + 2.85 * k for k in range(6)]
    for x in us + [-5.0, -7.85, -12.0, -14.85, -17.4]: u = ux(SE, x); SE.put(N3, u, 7.446); SE.put(N2, u, 3.487)
    for x in (-12.0, -14.85, -17.4): SE.put(B1, ux(SE, x), -.175); SE.put(B0, ux(SE, x), -3.956)
    nar = Window(.82, 1.83, FX, frame=.06, **NW); lou = Window(.82, 1.90, Louver(.07), frame=.06, **{**NW, "glass": "glass_dark"})
    for x in (1.71, 8.08): SE.put(nar, ux(SE, x), 7.46); SE.put(lou, ux(SE, x), 3.94)
    old = Window(2.50, 5.47, Fixed(2, 3, .05), shape="round", frame=.09, mat=DK, muntin=.05, glass="glass_window", depth=.35, reveal=PK, use="hall", surround=(Profile(0, 0).to(.02, .03).to(.09, .03).to(.10, .05).to(.17, .05).to(.19, .08).to(.215, .08).to(.215, 0), PK), segs=(20, 10, 4)); SE.put(old, ux(SE, 4.90), 2.80)
    for x in (.65, 2.75, 6.94, 9.13): q = SE.pier(ux(SE, x) - .445, ux(SE, x) + .445, 2.45, 9.94, .05, mat=PK); q.band(2.45, PBASE.scaled(.8, .9), PK, lod=MID, min_out=(0, 0, 9)); q.band(9.55, PCAP.scaled(1, .95), PK, lod=MID, min_out=(0, 0, 9))
    with SE.on(ux(SE, 4.90)) as p:
        with p.at(0, 0, 0) as q: q.keystone(.26, .40, 8.18, 8.74, .11, .17, PK)
        a = 1.035; p.plate([(-a, 8.90), (-.80, 8.90), (-.80, 8.72), (.80, 8.72), (.80, 8.90), (a, 8.90), (a, 9.56), (-a, 9.56)], .035, PK, lod=MID); p.plate([(-a + .09, 8.99), (a - .09, 8.99), (a - .09, 9.47), (-a + .09, 9.47)], .055, PK, lod=FINE)
        for s in (-1, 1): p.box(*sorted((s * 1.25, s * 1.56)), -.10, 0, 6.90, 7.02, PK, skip="B", lod=MID)
    # ---- the far end, toward the south-west: not on any photograph
    for y, a, c, bw, e in ((13.35, N3, N2, B1, B0), (16.88, WIDE3, WIDE2, B1, B0), (20.46, N3, N2, B1, B0)): u = uy(SWE, y); SWE.put(a, u, 7.446); SWE.put(c, u, 3.487); SWE.put(bw, u, -.175); SWE.put(e, u, -3.956)
    b.note("Callaway: the south-west end of the north wing and its wall toward the south-west court are not on any photograph; windows continue the measured rows.")
    # ---- mouldings, quoins
    w.band(TOR1, TORUS.scaled(1, .855), W, tol=(0, .02, .2)); w.band(3.485, Profile().by(.02).by(0, .02).by(-.012, .012).back(), PK, lod=MID)
    w.band(9.942, Profile().by(.012).by(0, .15).by(.014).by(0, .13).cyma(.045, .05, False, 3).by(.012).by(0, .025).back(), PK, tol=(0, .02, .2)); w.band(10.92, Profile().by(.012).by(0, .02).curve(.15, .16, True, 4).by(0, .02).back(), PK, tol=(0, .03, .2)); w.band(11.12, P.band(.11, .16), DK, lod=MID)
    w.quoins(TOR1 + .345, 9.942, PK, corners=[1, 2, 3], h=.4225, long=1.45, short=1.08, out=.012, lod=FINE)
    for (x, y), (d0, d1) in (((NB, NS), ((-1, 0), (0, 1))), ((NB, NN), ((0, -1), (-1, 0))), ((NA, NN), ((1, 0), (0, -1)))):                          # from afar: flat strips
        for (dx, dy), first_ in ((d0, 0), (d1, 1)):
            n = np.array([dy, -dx]) * (1 if first_ else -1) * .012; q = [(x + n[0], y + n[1]), (x + dx * 1.26 + n[0], y + dy * 1.26 + n[1])]; q = q if first_ else q[::-1]; b.quad((*q[0], TOR1 + .345), (*q[1], TOR1 + .345), (*q[1], 9.942), (*q[0], 9.942), PK, lod=(1,))
    # ---- downpipes
    def pipe(f, u, z0, brown):
        with f.on(u) as p:
            p.downpipe(TOR1 - .75, 10.55, mat=CU, kind="square", r=.07, off=.13, head=False, jog=(TOR1 + .42, .12)); p.pipe([(0, -.13, 10.53), (0, -.62, 11.05), (0, -.95, 11.2)], .06, CU, n=(6, 4, 0), caps=False)
            p.downpipe(z0, TOR1 - .74, mat=BR if brown else CU, kind="round", r=.075, off=.25, head=False)
            for z in (9.75, 6.7, 2.62): p.box(-.17, .17, -.09, -.05, z - .035, z + .035, DK, lod=FINE); [p.box(s * .15 - .03, s * .15 + .03, -.12, 0, z - .06, z + .06, DK, skip="B", lod=FINE) for s in (-1, 1)]
    for s in (-1, 1): pipe(K, ux(K, XK + s * 7.113), PLAZA - .05, True)
    for y in (12.0, 21.75): pipe(EN, uy(EN, y), -3.9, True)
    pipe(SE, ux(SE, 11.9), 2.0, False)
    with EN.on(uy(EN, 15.08), 5.6) as p: p.box(-.17, .17, -.22, 0, -.2, .2, PT, skip="B", lod=MID, bevel=0); p.quad((-.14, -.222, -.17), (.14, -.222, -.17), (.14, -.222, .17), (-.14, -.222, .17), "glass_frosted", lod=FINE)
    return w


def north_roof(b, w):
    r = b.roof(offset_ring(w.pts, 1.22), z=11.49, stages=[stage(run=.62, rise=.10), stage(run=.42, rise=.13, mat="zinc_panel"), stage(pitch=20.4)], mat="roof_tile", tiles=dict(seg=2), holes=[[(-10.8, 13.3), (-3.3, 13.3), (-3.3, 14.2), (-10.8, 14.2)], [(14.6, 13.4), (22.6, 13.4), (22.6, 14.4), (14.6, 14.4)], [(2.7, 18.4), (6.1, 18.4), (6.1, 21.9), (2.7, 21.9)]])
    r.eaves(w, slope=False, drop=r.z - NSOF, mat=DK, fascia=Profile(-.02, -.21).to(0, -.21).to(0, -.03).to(-.02, -.03), fascia_mat=DK)
    r.gutter(Profile().by(.03).curve(.055, .06, True, 3).by(0, .05).by(.012).by(0, .03).by(.02).cyma(.03, .06, False, 3).by(0, .045).by(-.03).back(), CU, drop=.02)
    t = Part(); O = [(0, 0), (0, -.26), (-.34, -.19), (-.56, -.165), (-.72, -.18), (-.84, -.08), (-.84, 0)]
    for s in (-1, 1): t.poly([(s * .065, y, z) for y, z in (O if s > 0 else O[::-1])], DK, lod=FINE)
    q = np.array(O)[1:]; t.grid(np.stack([np.c_[np.full(6, -.065), q][::-1], np.c_[np.full(6, .065), q][::-1]]), DK, lod=FINE)
    for (x, y), rot, L in (((NB, NS), 90, NN - NS), ((NB, NN), 180, NB - NA), ((NA, NN), 270, NN - NS), ((NA, NS), 0, NB - NA)):
        n = int(round((L - .4) / .725))
        with b.at(x, y, NSOF, rot=rot) as p:
            for u in np.linspace(.2, L - .2, n + 1):
                if rot == 0 and -3.3 < NA + u < .2: continue
                p.put(t, u, 0, 0, col=False)
    # ---- wells, rooflights, air handler
    for x0, x1, y0, y1 in ((-10.8, -3.3, 13.3, 14.2), (14.6, 22.6, 13.4, 14.4), (2.7, 6.1, 18.4, 21.9)):
        zf = 10.4; h = lambda x, y: r.height(x, y) + .05; ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for (ax, ay), (cx, cy) in zip(ring, ring[1:] + ring[:1]): b.quad((cx, cy, zf), (ax, ay, zf), (ax, ay, h(ax, ay)), (cx, cy, h(cx, cy)), SM, lod=MID)
        b.poly([(*q, zf) for q in ring], "roof_membrane", lod=MID); b.sweep([(*q, h(*q) - .05) for q in ring], Profile(-.01, 0).to(.09, 0).to(.09, .09).to(-.01, .09).to(-.01, 0), "metal_panel_light", closed=True, lod=MID)
        if x0 > 10: b.box(x0 + 1.0, x0 + 3.2, y0 + .15, y1 - .15, zf, 11.8, "hvac", skip="D", lod=FINE)
    for x0, x1 in ((-13.6, -10.9), (-8.1, -.3), (11.9, 14.4), (17.5, 24.6)):
        with r.on((x0 + x1) / 2, 20.55) as p: a = (x1 - x0) / 2; p.box(-a, a, -.75, .75, 0, .07, "metal_panel_dark", skip="D", lod=MID); p.quad((-a + .06, -.69, .072), (a - .06, -.69, .072), (a - .06, .69, .072), (-a + .06, .69, .072), "glass_dark", lod=MID)
    with b.at(7.4, 14.45, r.height(7.4, 13.3) - .15) as p: p.box(-1.65, 1.65, -1.05, 1.05, 0, 1.45, "metal_panel_light", skip="D", lod=ALL); p.put(Window(.7, .7, Louver(.09), frame=.04, mat="metal_panel_light").part("metal_panel_light"), -1.0, -1.06, .75, lod=MID); p.box(-1.72, 1.72, -1.12, 1.12, 1.45, 1.52, "metal_panel_dark", lod=MID)
    return r


# ---------------------------------------------------------------------------------------------- link
def link(b):
    x0, top = .05, 12.62
    w = b.walls([(x0, -8.9), (x0, YK), (x0, NS), (x0, 12.6)], z1=top, z0=[11.3, -3.6, 11.3], mat=SM, name="link", closed=False); f = w[1]; u = lambda y: y - YK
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
    r = b.roof([(.53, -9.3), (.53, 13.05), (-3.10, 17.0), (-3.10, -13.6)], z=12.77, stages=[stage(pitch=24.4)], gables=(1, 2, 3), mat="roof_tile", caps=False, name="strip", shadow=False, tiles=dict(seg=2))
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
    ring = [(-3.10, 7.60), (-9.95, 7.60), (-9.95, -1.0), (-8.55, -1.0), (-8.55, -3.6), (-3.10, -3.6)]; b.poly([(x, y, H) for x, y in ring], "roof_membrane"); b.poly([(-2.40, NS, H), (-3.15, NS, H), (-3.15, 7.55, H), (-2.40, 7.55, H)], "roof_membrane")
    b.sweep([(-2.4, NS), (-2.4, 7.6), (-9.95, 7.60), (-9.95, -1.0), (-8.55, -1.0), (-8.55, -3.6), (-3.10, -3.6), (-3.10, YK)], P.coping(.03, .09), "metal_panel_light", z=H, lod=MID)
    b.sweep([(-3.15, -3.6), (-8.55, -3.6), (-8.55, -1.0), (-9.95, -1.0), (-9.95, 7.6), (-3.15, 7.6)][::-1], Profile(0, 0).to(-.18, 0).to(-.18, -.09).to(-.18, 0).to(0, .001), "metal_panel_light", z=H + .09, lod=MID) if False else None
    b.box(-8.55, -5.90, -3.60, -.80, H - .1, 14.55, SM, skip="D", top="roof_membrane", bevel=0)
    b.shadow_box(-9.95, x0, YK, NS, -4.0, 13.7)
    b.note("Callaway: the glazed back wall of the slot between link and north wing is seen only in a narrow strip; number and height of its panes are a guess.")
    return r


def court_sw(b):
    """The low buildings in the south-west court: plain strip with a marble band and the curved pavilion with two glazed openings."""
    w = b.walls([(-9.95, 7.50), (-10.70, 7.50), (-10.70, .30)], z1=3.12, mat=SM, name="strip", closed=False); w[1].zone(2.33, 3.12, GR); b.sweep([(-9.95, 7.50), (-10.70, 7.50), (-10.70, .30)], P.coping(.03, .08), DK, z=3.12, lod=MID)
    b.poly([(-9.95, 7.5, 2.75), (-10.7, 7.5, 2.75), (-10.7, .3, 2.75), (-9.95, .3, 2.75)], "roof_membrane")
    with w[1].on(w[1].u_of(-10.7, 2.2)) as p: p.box(-.13, .13, -.20, 0, 2.62, 2.84, DK, skip="B", lod=MID); p.downpipe(-3.95, 2.62, mat=DK, kind="square", r=.045, off=.09, head=False)
    C, R = np.array([-1.07, -13.6]), 17.15; at = lambda s, r=R: C + np.array([np.cos(s / R), np.sin(s / R)]) * r; S = (37.24, 38.66, 39.55, 41.32, 42.23, 44.05, 45.01); pts = [at(s) for s in S] + [np.array([-15.98, YK])]; pts[6] = np.array([-15.98, pts[6][1]])
    v = b.walls(pts, z1=3.70, z0=-4.4, mat=SM, name="pavilion", closed=False); g = -3.90; b.sweep(pts, P.coping(.025, .06), DK, z=3.70, lod=MID)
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
    roof = [tuple(q) for q in pts] + [(-3.10, YK), (-3.10, -3.6), (-8.55, -3.6), (-8.55, -1.0), (-9.95, -1.0), (-9.95, .55)]; b.poly([(x, y, 2.74) for x, y in roof], "roof_gravel")
    b.box(-10.76, -9.90, .30, .62, 2.0, 3.70, SM, skip="D", lod=MID, bevel=0)
    b.note("Callaway, south-west court: the pavilion is measured on one photograph with the lidar; side lights and the opening at its left end are read from it.")


# ---------------------------------------------------------------------------------------------- lobby, block, canopy and portico toward the north-east court
APEX, UF, UX = np.array([11.307, -7.548]), np.array([.7112, -.7030]), np.array([.7030, .7112])                                       # canopy: top, direction to the front, direction to the right
cap = lambda a, c=0.0: APEX + UF * a + UX * c


def court_ne(b):
    FL = -1.28
    P5 = [(XB, YK), (6.99, YK), (8.80, -8.73), (12.46, -5.03), (6.75, -.86), (26.86, -.86), (26.86, 7.24), (26.86, NS)]
    w = b.walls(P5, z1=[3.0, 3.13, 3.13, 3.13, 3.04, 3.04, 1.95], z0=[-3.6, -3.2, -2.2, -2.4, -4.0, -4.6, -4.8], mat=ST, name="low", closed=False); A, LS, FR, RS, BF, BE, BL = w
    for f in (A, LS, FR, RS): f.run._zones = f.run._zones; f.zone(-9, 9, SM)
    # ---- lobby entrance
    d = Door(3.14, 1.72 - FL, leaves=2, leaf=Leaf("gg", (.62,), stile=.10, kick=.20, handle="pull", hmat=AL, plate=False, closer=True), transom=.76, side=.60, side_light=Fixed(1, [.33, .52], .05, .07), frame=.055, mullion=.07, mat=AL, glass="glass_window", depth=.10, use="lobby", button=True, reader=False); FR.put(d, 2.60, FL)
    for s in (-1, 1):
        with FR.on(2.60 + s * 2.2, 1.23) as p: t = np.linspace(0, 360, 21); p.sweep([(np.cos(np.radians(a)) * .19, -.06, np.sin(np.radians(a)) * .19) for a in t[:-1]], Profile(-.04, -.05).to(.04, -.05).to(.04, .05).to(-.04, .05).to(-.04, -.05), BK, closed=True, up=(0, -1, 0), lod=FINE); p.disc(0, 0, 0, .15, .03, "lamp_glow", 14); p.mark("light", 0, -.1, 0, light="sconce")
    # ---- one-storey block with recessed bays
    ux = lambda x: BF.u_of(x, -.86); bays = (10.85, 13.71, 16.51, 19.395, 22.31, 25.18); V = Void(1.25, 3.04 + 3.45, depth=.18, passage=False, reveal=ST); path = [(6.75, -.86)]
    win = Window(1.12, 1.43, Sash(2, 1, 1, stile=.055, rail=.045, foot=.07), frame=.07, mat=PT, depth=.10, muntin=.026, sill=dict(h=.05, out=.03, ext=.02, mat=BR), use="office")
    for x in bays:
        if x > 11: n = BF.recess(V, ux(x), -3.45, mat=ST); n.zone(1.70, 3.2, GR); n.put(win, n.L / 2, -.25)
        if x > 11:
            with n.on(n.L / 2) as p: p.box(-.62, .62, -.02, 0, 1.67, 1.70, DK, skip="BLR", lod=FINE)
            path += [(x - .625, -.86), (x - .625, -.68), (x + .625, -.68), (x + .625, -.86)]
    path += [(26.86, -.86), (26.86, 7.24)]; b.sweep(path, Profile(-.02, 0).to(.035, 0).to(.035, .17).to(-.02, .17), DK, z=3.04, tol=(0, 0, .3), path_tol=(0, .3, .3)); b.poly([(x, y, 3.21) for x, y in ((9.4, -.95), (26.90, -.95), (26.90, -.45), (9.4, -.45))], DK, lod=ALL)
    BF.put(Curtain(2.9, 3.6, 4, [.31], cap=(.07, .06), mat=PT, depth=.12, use="lobby"), 1.62, -1.45)
    with BF.on(ux(18.01)) as p: p.box(-.24, .24, -.26, 0, 2.62, 2.98, DK, skip="B", lod=MID); p.slab([(0, 2.62), (0, 2.45), (-.20, 2.45), (-.26, 2.62)], -.12, .12, DK, lod=MID); p.box(-.10, .10, -.22, -.03, -3.3, 2.46, DK, skip="TD", lod=MID, bevel=0)
    # ---- flat roofs
    lob = [(.05, YK), (6.99, YK), (8.80, -8.73), (12.46, -5.03), (6.75, -.86), (9.40, -.86), (9.40, 7.24), (.05, 7.24)]; b.poly([(x, y, 2.42) for x, y in lob], "roof_gravel"); b.poly([(x, y, 2.70) for x, y in ((9.40, -.7), (26.75, -.7), (26.75, 7.24), (9.40, 7.24))], "roof_gravel"); b.poly([(x, y, 1.90) for x, y in ((.05, 7.24), (26.80, 7.24), (26.80, NS), (.05, NS))], "roof_gravel")
    b.box(.05, 26.86, 7.10, 7.30, 1.7, 2.82, "metal_panel_light", skip="D", lod=MID, bevel=0); b.box(9.30, 9.46, -.86, 7.24, 2.2, 2.82, "metal_panel_light", skip="D", lod=MID, bevel=0); b.box(26.62, 26.89, 7.24, NS, 1.7, 2.02, ST, skip="D", lod=MID, bevel=0); b.box(26.60, 26.80, -.45, 7.24, 2.5, 3.0, DK, skip="D", lod=MID)
    # ---- glass lantern over the lobby
    x0, x1, ya, yb, ym, z0, zr = 2.0, 6.6, -1.0, 4.7, 1.95, 2.75, 4.15; b.box(x0, x1, ya, yb, 2.3, z0, PT, skip="D", lod=ALL, bevel=0)
    for y0, y1, a, c in ((ya, ym, z0, zr), (ym, yb, zr, z0)): b.quad((x0, y0, a), (x1, y0, a), (x1, y1, c), (x0, y1, c), "glass_curtain")
    for xx, s in ((x1, 1), (x0, -1)): q = [(xx, ya, z0), (xx, yb, z0), (xx, ym, zr)]; b.poly(q if s > 0 else q[::-1], "glass_curtain")
    for x in np.linspace(x0, x1, 5): b.bar([(x, ya, z0 + .04), (x, ym, zr + .04), (x, yb, z0 + .04)], .08, .08, PT, lod=MID)
    b.bar([(x0, ym, zr + .05), (x1, ym, zr + .05)], .12, .06, PT, lod=MID); [b.bar([(x1 + .01, y, z0), (x1 + .01, y, z0 + (zr - z0) * (1 - abs(y - ym) / (ym - ya)))], .08, .08, PT, lod=MID) for y in (ym, .45, 3.4)]
    # ---- canopy
    pl = lambda a, c: tuple(cap(a, c)); dR, dL = (np.array([np.cos(np.radians(q)), np.sin(np.radians(q))]) for q in (53.85, 217.3))
    def meet(n0, d0, n1, d1): return tuple(APEX + np.linalg.solve(np.array([n0, n1]), [d0, d1]))
    side = lambda f, s, bk: [meet(dL, s, -UF, bk), meet(dL, s, UF, f), meet(UF, f, dR, s), meet(-UF, bk, dR, s)]
    ring = side(3.52, 3.22, 8.13); r = b.roof(ring, z=3.55, stages=[stage(run=.45, rise=.155), stage(pitch=24.0)], pitches={1: 21.6}, gables=(3,), mat="roof_tile", name="canopy", shadow=False, tiles=dict(rim=True) if False else None)
    box_ = side(3.50, 3.20, 8.05); b.deck(box_, 3.13, 3.32, SM, top="roof_membrane", under=SM, fascia=False if False else None, collide=False); g = side(3.52, 3.22, 8.05); b.sweep([g[0], g[1], g[2], g[3]], Profile(-.02, 0).to(.10, 0).by(.02, .02).by(0, .12).by(.012).by(0, .03).to(-.02, .17), DK, z=3.31, lod=ALL)
    zt = float(r.height(*cap(-7.9))); gab = side(3.4, 3.1, 8.05); a, c = gab[0], gab[3]; b.poly([(a[0], a[1], 3.3), (c[0], c[1], 3.3), (*cap(-8.05), zt - .05)][::-1], SM)
    top = float(r.height(*cap(-.3))) + .05
    with b.at(*cap(-.12), top) as p: p.revolve(Profile(.16, -.12).to(.15, .02).to(.07, .07).to(.06, .11).to(.11, .19).to(.10, .26).to(.0, .33), "roof_tile", n=(10, 6, 0), lod=MID)
    rb = [pl(-.95, -2.75), pl(2.35, -2.75), pl(2.35, 2.75), pl(-.95, 2.75)]
    for a, c in zip(rb[:-1], rb[1:]): b.bar([(*a, 3.14), (*c, 3.14)], .30, .19, SM, under=True, lod=MID)
    b.bar([(*pl(2.35, -2.9), 3.14), (*pl(2.35, 2.9), 3.14)], .32, .19, SM, under=True, lod=MID) if False else None
    for s in (-1, 1):
        with b.at(*pl(2.35, s * 2.55), -1.75) as p: p.revolve(Profile(.175, 0).to(.175, 3.14 + 1.75 - .19), SM, n=(20, 10, 6), caps=False); p.collide_box(-.16, .16, -.16, .16, 0, 4.6)
        q = np.array(meet(UF, 3.55, dR if s > 0 else dL, 3.1)); k = np.array(pl(2.35, s * 2.76)); b.pipe([(*q, 3.34), (*q, 3.02), (*(q + (k - q) * .25), 2.86), (*(q + (k - q) * .92), 2.72), (*(q + (k - q) * .99), 2.55), (*(q + (k - q) * .99), -1.35)], .05, DK, n=(8, 4, 0), caps=False)
    core = [pl(-1.05, -2.45), pl(-1.05, 2.45), pl(-7.6, 1.75), pl(-7.6, -1.75)]; b.extrude(core, 2.2, 3.14, SM, top=False, lod=ALL, bevel=0)
    b.note("Callaway: the side walls of the lobby under the canopy are hidden in every photograph; they join the measured entrance wall to the wings.")
    # ---- portico: five piers on a curve with a lettered marble frieze
    C, R, T = np.array([18.36, -13.87]), 6.59, .58; at = lambda deg, r: C + np.array([np.cos(np.radians(deg)), np.sin(np.radians(deg))]) * r; arc_ = lambda a0, a1, r, n: [at(t, r) for t in np.linspace(a0, a1, n + 1)]
    beam = arc_(195.0, 86.0, R, 18) + arc_(86.0, 195.0, R + T, 18); b.extrude(beam, 1.60, 2.44, SM, bottom=True, top=False, collide=True, bevel=0); b.extrude(arc_(195.3, 85.7, R - .03, 18) + arc_(85.7, 195.3, R + T + .03, 18), 2.44, 2.52, "concrete_cast", bottom=True, bevel=0)
    b.sweep(arc_(195.0, 86.0, R, 18), Profile(0, 0).to(.02, 0).to(.02, .67).to(0, .67), PK, z=1.61, tol=(0, 0, 0), min_out=(0, 0, 0)); [b.sweep([at(t + .03, R - .021), at(t - .03, R - .021)], Profile(0, 0).to(.001, 0).to(.001, .67).to(0, .67), "sign_dark", z=1.61, lod=FINE, caps=False) for t in (181.9, 170.9, 159.4, 147.2, 134.9, 122.0, 109.0, 97.5)]
    for a0, a1 in ((195.0, 182.9), (171.3, 160.1), (146.0, 134.4), (121.1, 109.9), (98.1, 86.0)): b.extrude(arc_(a0, a1, R, 2) + arc_(a1, a0, R + T, 2), -1.9, 1.605, SM, top=False, collide=True, bevel=0)
    for t, a0, a1 in (("THE", 192.8, 188.1), ("LOULA", 186.5, 177.9), ("WALKER", 176.4, 166.2), ("AND", 164.1, 158.3), ("ELY", 156.5, 152.4), ("REEVES", 150.6, 141.2), ("CALLAWAY", 139.1, 126.5), ("SR.", 122.5, 118.6), ("MEMORIAL", 116.6, 102.7), ("CENTER", 100.5, 89.5)):
        m = (a0 + a1) / 2; half = np.radians(a0 - a1) / 2; q = at(m, (R - .02) * np.cos(half) - .004)
        with b.at(*q, 0, rot=m + 90 - 180) as p: p.letters(t, .25, "sign_dark", z=1.83, width=2 * (R - .02) * np.sin(half), y=0)
    return w


def build():
    b = Building("callaway", "Callaway Memorial Center", osm=["way/51287336"], origin=(13, 71), angle=36.15, floors=(-4.30, -.60, 2.80, 6.80))
    s = south(b); south_roof(b, s); entrance(b, s); areaway(b); n = north(b); north_roof(b, n); link(b); court_sw(b); court_ne(b); return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 2000), check="--check" in sys.argv)
