"""Parts of the Whitehead Biomedical Research Building (centre_whitehead.py): the frame of the wings, thin joints of the stone, piers, the vaults and the glass of the arcade, the roof on its cone, the end caps, the walk
along the south front with its walls and stairs. Numbers and sources: docs/buildings/centre-whitehead.md.

Two frames are used. Local: x along the straight middle of the south front, y into the building. Wing: p along a wing away from the middle, q into the building; the wings are turned back by 14 degrees."""
import numpy as np
from kit import *
from kit.mesh import earcut2, newell, prism_mesh, unit
from kit.openings import Light

W, PLAIN, BAY, BASE, FR, DARK = "cast_stone", "stucco_ivory", "cast_stone_rose", "step_granite", "paint_cream", "paint_umber"      # jointed stone, smooth walls of the storeys, greyer panels of bays and attic, granite of the feet, window frames above, bronze of the arcade glass
JT, TILE, ROSE, TRIM, SOF, RIB = "bronze_brown", "roof_tile_blend", "roof_metal_rose", "roof_metal_red", "copper_dark", "bronze_brown"    # joints, tiles, ribbed metal below them and on the end caps, dark metal of their edges, underside of the eaves, its brackets
BOARD = "concrete_mauve"                                                       # board under the eave: matt old rose. In 004 it is 0.13, 0.07, 0.045 beside a frieze of 0.136, 0.127, 0.117, in 007 as grey as the frieze
BRACKET = "wood_door"                                                          # the brackets beside it are a third as bright and golden brown (004: 0.049, 0.018, 0.003)
BOX = -3.15                                                                    # inner edge of the box under the eave
RT = 255                                                                       # tint of the ribbed metal: daylight colour 195/164/153 at the eave and 193/159/148 on both caps (aerial of 2025), the lightest the material gives
MEM, WHITE, CLAD = "roof_tpo", 165, "metal_pewter"                             # white membrane of the flat roofs; its tint on the machine storey; metal panels of the walls of that storey
GT = 176                                                                       # tint of the granite: as warm as the stone above it (photograph 001)
PT = 96                                                                        # tint of the panels: a sixth darker than the walls (photographs 004, 007, 008)
CW, SW = np.cos(np.radians(14)), np.sin(np.radians(14)); FLOOR = 11.20


def E(p, q, m=1): return (m * (p * CW - q * SW), p * SW + q * CW)
def wing(b, m=1, **k): """Draw in the frame of a wing: x = p, y = q (the west wing mirrored)."""; return b.at(rot=14 * m, mirror=m < 0, **k)


def lines(p, S, way, w=.022, off=.007, mat=JT, lod=FINE):
    """Joints of the stone: thin dark strips [(a, b)] on faces that look along `way`, all points in the current frame."""
    if not len(S): return
    S = np.asarray(S, float).reshape(-1, 2, 3); n = unit(np.asarray(way, float)); d = unit(S[:, 1] - S[:, 0]); s = np.cross(n, d) * w / 2; A, B = S[:, 0] + n * off, S[:, 1] + n * off; k = len(S)
    V = np.stack([A - s, B - s, B + s, A + s], 1).reshape(-1, 3); L = np.linalg.norm(B - A, axis=1); uv = np.stack([np.zeros((k, 2)), np.c_[L, np.zeros(k)], np.c_[L, np.full(k, w)], np.c_[np.zeros(k), np.full(k, w)]], 1).reshape(-1, 2)
    p.emit(V, (np.array([[0, 1, 2], [0, 2, 3]])[None] + np.arange(k)[:, None, None] * 4).reshape(-1, 3), np.broadcast_to(n, V.shape), uv, mat, 128, lod=lod)


def face(p, pts, mat, way, **k):
    """A flat polygon turned so that it looks along `way`."""
    q = np.asarray(pts, float); p.poly(q if newell(q) @ np.asarray(way, float) > 0 else q[::-1], mat, **k)


def sheet(p, G, mat, way, **k):
    """A quad mesh G[i, j] turned so that it looks along `way`."""
    G = np.asarray(G, float); n = np.cross(G[1:, 1:] - G[:-1, :-1], G[:-1, 1:] - G[1:, :-1]).reshape(-1, 3).sum(0); p.grid(G if n @ np.asarray(way, float) > 0 else G[::-1], mat, **k)


# ---------------------------------------------------------------------------------------------- piers
COURSE = [13.56, 14.28, 14.99, 15.71, 16.43, 17.15, 17.85]


def pier(p, p0, p1, q0, q1, z1, *, sides="FRBL", base=12.70, out=.08, z0=10.9, courses=COURSE, collide=True, border=(1, 1, 1, 1), far=True):
    """Pier of jointed stone on a granite foot, in the frame of the wing. sides: the faces that show (F: -q, R: +p, B: +q, L: -p)."""
    hide = "".join(k for k in "FRBL" if k not in sides); a, c = (p0 + p1) / 2, (q0 + q1) / 2; x, y = (p1 - p0) / 2, (q1 - q0) / 2; e = {k: out if k in sides else 0 for k in "FRBL"}; X0, X1, Y0, Y1 = -x - e["L"], x + e["R"], -y - e["F"], y + e["B"]
    with p.at(a, c, uv=(0, 0)) as o:
        o.box(X0, X1, Y0, Y1, z0, base, BASE, skip="TD" + hide, bevel=.012, lod=MID, tint=GT); o.box(-x, x, -y, y, base + .13, z1, W, skip="TD" + hide, bevel=.010, lod=MID); o.box(-x, x, -y, y, z0, z1, W, skip="TD" + hide, lod=FAR if far else ())
        A, B = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], [(-x, -y), (x, -y), (x, y), (-x, y)]
        for k, (i, j) in zip("FRBL", ((0, 1), (1, 2), (2, 3), (3, 0))):
            if k in sides: o.quad((*A[i], base + .03), (*A[j], base + .03), (*B[j], base + .13), (*B[i], base + .13), W, lod=MID); o.quad((*A[i], base), (*A[j], base), (*A[j], base + .03), (*A[i], base + .03), W, lod=FINE)
        for k, way, r0, r1, R0, R1 in (("F", (0, -1, 0), (-x, -y), (x, -y), (X0, Y0), (X1, Y0)), ("R", (1, 0, 0), (x, -y), (x, y), (X1, Y0), (X1, Y1)), ("B", (0, 1, 0), (x, y), (-x, y), (X1, Y1), (X0, Y1)), ("L", (-1, 0, 0), (-x, y), (-x, -y), (X0, Y1), (X0, Y0))):
            if k not in sides: continue
            e_ = np.sign(np.subtract(r1, r0)) * .012; r0, r1, R0, R1 = np.add(r0, e_), np.subtract(r1, e_), np.add(R0, e_), np.subtract(R1, e_)      # short of the rounded edges
            L = [((*r0, z), (*r1, z)) for z in courses if z < z1 + .01] + [((*(np.add(r0, r1) / 2), base + .13), (*(np.add(r0, r1) / 2), z1))]; lines(o, L, way)
            m = np.add(R0, R1) / 2; lines(o, [((*R0, 11.99), (*R1, 11.99)), ((*m, FLOOR), (*m, base))], way, w=.014)
        if sum(border):                                                               # flush border of grey stone round the foot
            f, r, k, l = (.24 * q for q in border); q0_, q1_, p0_, p1_ = Y0 - f, Y1 + k, X0 - l, X1 + r; z = FLOOR + .012
            for u0, u1, v0, v1 in ((p0_, p1_, q0_, Y0), (p0_, p1_, Y1, q1_), (p0_, X0, Y0, Y1), (X1, p1_, Y0, Y1)):
                if u1 - u0 > .01 and v1 - v0 > .01: o.quad((u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z), "step_stone", lod=MID)
        if collide: o.collide_box(X0, X1, Y0, Y1, z0, 14.2)


# ---------------------------------------------------------------------------------------------- vaults of the arcade
SH = 2.28; HA = 1.58                                                           # half a bay between the piers, half the chord of its flat arch
def section(n, zs, zc, h=SH, a=HA):
    """Section of the ceiling of a bay: flat shoulders and a flat arc between them; (offset from its middle, height)."""
    r = (a * a + (zc - zs) ** 2) / (2 * (zc - zs)); t = np.linspace(-a, a, n + 1); return np.r_[[(-h, zs)], np.c_[t, zc - r + np.sqrt(r * r - t * t)], [(h, zs)]]


def extruded(S, c, p0, p1, n=1, dz=0.0): """Grid over a section (i along it, j from p0 to p1)."""; return np.array([[(p, c + t, z + dz) for p in np.linspace(p0, p1, n + 1)] for t, z in S])


def vault(p, c):
    """Ceiling, lintel and eyebrow of the bay whose middle is c."""
    down = (0, 0, -1)
    for l, n in ((0, 14), (1, 6)):
        lo, hi = section(n, 17.83, 18.44), section(n, 18.28, 18.88); arc = lo[1:-1]
        sheet(p, extruded(lo, c, 55.15, 56.53), BAY, down, lod=(l,), sharp_u=[1, n + 1]); sheet(p, extruded(hi, c, 51.45, 55.15), BAY, down, lod=(l,), sharp_u=[1, n + 1])
        sheet(p, np.stack([np.c_[np.full(len(lo), 55.15), c + lo[:, 0], lo[:, 1]], np.c_[np.full(len(hi), 55.15), c + hi[:, 0], hi[:, 1]]], 1), BAY, (-1, 0, 0), lod=(l,), sharp_u=[1, n + 1])      # step between both
        f = section(n, 17.83, 18.28); sheet(p, np.stack([np.c_[np.full(len(f), 51.45), c + f[:, 0], f[:, 1]], np.c_[np.full(len(hi), 51.45), c + hi[:, 0], hi[:, 1]]], 1), BAY, (1, 0, 0), lod=(l,), sharp_u=[1, n + 1])      # curved board over the glass
        # eyebrow: a band of weathered stone, 20 cm high, 8 cm proud of the wall
        a = np.c_[np.full(len(arc), 56.61), c + arc[:, 0], arc[:, 1]]; t = a + [0, 0, .20]; bk = t + [-.36, 0, 0]
        sheet(p, np.stack([a, t], 1), W, (1, 0, 0), lod=(l,), tint=92); sheet(p, np.stack([t, bk], 1), W, (0, 0, 1), lod=(l,), tint=76); sheet(p, np.stack([a - [.08, 0, 0], a], 1), BAY, down, lod=(l,))
        for e, s in ((0, -1), (-1, 1)): q = arc[e]; face(p, [(56.53, c + q[0], q[1]), (56.61, c + q[0], q[1]), (56.61, c + q[0], q[1] + .2), (56.53, c + q[0], q[1] + .2)], W, (0, s, 0), lod=(l,), tint=92)
    for s in (-1, 1):
        u, v = sorted((c + s * HA, c + s * SH)); p.box(56.25, 56.53, u, v, 17.83, 18.23, W, skip="LD" + ("B" if s > 0 else "F"), lod=MID, bevel=0)                      # shoulders of the lintel
        face(p, [(56.25, c + s * SH, 18.23), (56.53, c + s * SH, 18.23), (56.53, c + s * SH, 18.55), (56.25, c + s * SH, 18.55)], W, (0, -s, 0), lod=MID)
        face(p, [(51.44, c + s * SH, 17.83), (54.96, c + s * SH, 17.83), (54.96, c + s * SH, 18.28), (51.44, c + s * SH, 18.28)], BAY, (0, -s, 0), lod=MID)                # cheeks of the beams over the piers
    lo = section(6, 17.83, 18.44)[1:-1]; back = [(56.25, c - SH, 18.23), (56.25, c - HA, 18.23)] + [(56.25, c + t, z + .1) for t, z in lo] + [(56.25, c + HA, 18.23), (56.25, c + SH, 18.23), (56.25, c + SH, 18.56), (56.25, c - SH, 18.56)]
    face(p, back, BAY, (1, 0, 0), lod=MID); face(p, [(56.25, c - SH, 18.55), (56.53, c - SH, 18.55), (56.53, c + SH, 18.55), (56.25, c + SH, 18.55)], BAY, down, lod=MID)
    # joints of the panels: across at every .73 m, five lines along the barrel
    n = 14; lo, hi = section(n, 17.83, 18.44), section(n, 18.28, 18.88); X = np.interp
    for pp, S in ((55.84, lo),) + tuple((q, hi) for q in (54.42, 53.69, 52.96, 52.23)): lines(p, [((pp, c + S[i, 0], S[i, 1]), (pp, c + S[i + 1, 0], S[i + 1, 1])) for i in range(len(S) - 1)], down, w=.018)
    for t in (-1.50, -.76, 0, .76, 1.50): lines(p, [((55.17, c + t, X(t, lo[:, 0], lo[:, 1])), (56.55, c + t, X(t, lo[:, 0], lo[:, 1]))), ((51.47, c + t, X(t, hi[:, 0], hi[:, 1])), (55.13, c + t, X(t, hi[:, 0], hi[:, 1])))], down, w=.018)
    f = section(n, 17.83, 18.28); lines(p, [((51.45, c + t, X(t, f[:, 0], f[:, 1])), (51.45, c + t, X(t, hi[:, 0], hi[:, 1]))) for t in (-1.50, -.76, 0, .76, 1.50)], (1, 0, 0), w=.018)


def hanging_lamp(p, c):
    """Cylinder of cream glass between bronze straps on four thin cables, one in the middle of every bay."""
    from kit.classical import polygon
    P0 = 53.5; M = "bronze_dark"
    with p.at(P0, c, 0) as o:
        o.revolve(Profile(.25, 15.64).to(.25, 17.31), "lamp_glow", n=(16, 5, 0), caps=False, lod=MID, tint=30); o.revolve(Profile(.02, 15.50).to(.31, 15.52).to(.31, 15.60).to(.25, 15.66), M, n=(16, 0, 0), lod=FINE); o.revolve(Profile(.25, 17.31).to(.27, 17.31).to(.27, 17.36).to(.05, 17.42), M, n=(16, 0, 0), lod=FINE)
        o.revolve(Profile(.30, 15.50).to(.30, 15.68), M, n=(0, 5, 0), lod=MID); o.revolve(Profile(.28, 17.31).to(.05, 17.44), M, n=(0, 5, 0), caps=False, lod=MID)
        for z in (16.08, 17.02): o.revolve(Profile(.25, z - .035).to(.275, z - .035).to(.275, z + .035).to(.25, z + .035), M, n=(16, 0, 0), caps=False, lod=FINE)
        for a in range(0, 360, 60):
            with o.at(rot=a + 30) as s: s.box(.245, .285, -.018, .018, 15.6, 17.36, M, skip="LTD", lod=FINE)
        for x, y in ((.62, -.42), (.62, .42), (-.62, -.42), (-.62, .42)):
            z = 18.86 - .05 * abs(y); o.pipe([(np.sign(x) * .2, np.sign(y) * .16, 17.38), (x, y, z - .05)], .007, M, n=(4, 0, 0), caps=False, lod=FINE); o.box(x - .055, x + .055, y - .055, y + .055, z - .08, z, M, skip="T", lod=FINE)
        o.mark("light", 0, 0, 16.4, light="lantern")


def small_caps(p, text, h, width, mat, x, z, y, small=.80):
    """Line of capitals whose first letters are larger, set to a width; x: its middle."""
    from kit.classical import _glyphs
    T = []
    for w in text.split(): T += [(w[0], 1.0, .05), (w[1:], small, .55)]
    L = [(lambda g: (g[1][1] - g[1][0]) / g[2] * s)(_glyphs(t, "STIXGeneral", "bold", .04)) for t, s, _ in T]; k = width / (sum(L) + sum(g for *_, g in T[:-1])); u = x - width / 2
    for (t, s, g), l in zip(T, L): p.letters(t, h * s, mat, x=u, z=z, y=y, width=l * k, weight="bold", tracking=.04, align="left"); u += (l + g) * k


class Flush(Solid):
    """Closed panel between two windows of a bay, in the plane of the wall and as wide as the whole opening."""
    def fine(self, p, x0, x1, z0, z1, y, c, lod=FINE): a = c.w / 2; p.quad((-a, 0, z0 - .02), (a, 0, z0 - .02), (a, 0, z1 + .07), (-a, 0, z1 + .07), self.pmat, lod=lod, tint=PT); p.quad((-a, y, z0 - .02), (a, y, z0 - .02), (a, 0, z0 - .02), (-a, 0, z0 - .02), self.pmat, lod=lod, tint=PT); p.quad((-a, 0, z1 + .07), (a, 0, z1 + .07), (a, y, z1 + .07), (-a, y, z1 + .07), self.pmat, lod=lod, tint=PT)
    def coarse(self, p, x0, x1, z0, z1, y, c): self.fine(p, x0, x1, z0, z1, y, c, (1,))


class Milky(Fixed):
    """Panes with a cream blind right behind them (photograph 001: pale and dull by day)."""
    def fine(self, p, x0, x1, z0, z1, y, c):
        keep, c.glass = c.glass, "paint_cream"
        with p.at(tint=88): super().fine(p, x0, x1, z0, z1, y, c)
        c.glass = keep
    def coarse(self, p, x0, x1, z0, z1, y, c):
        keep, c.glass = c.glass, "paint_cream"
        with p.at(tint=88): super().coarse(p, x0, x1, z0, z1, y, c)
        c.glass = keep


# ---------------------------------------------------------------------------------------------- the big roof
XC, YC, Z0, T = .22, 139.19, 44.117, .5439                                     # cone fitted to 23 000 points of the lidar: middle of its circles, height of the circle through the front, rise per metre
TIP, HEAD = np.array([55.2, 6.5]), np.array([42.4, 14.6])                      # the raking end: straight in plan from the tip of the eave to the ridge
PE = {1: 44.80, -1: 44.50}                                                     # end walls of the machine storey behind the tiles, square to the wings (lidar, photographs 008 and of June 2024); they run on to the front under the raking ends
PEND = {1: 50.80, -1: 50.64}                                                   # face of the end wall of each wing
FRONT_Q = {1: -3.93, -1: -3.88}                                                # front wall of each wing
END_Q = {1: -2.66, -1: -2.54}                                                  # where that plane passes 1.1 m behind the front circle
CUT, LOWT, UPT = 45.35, 100, 250                                               # up to the two grooves at 45.3 those walls are as white as the low roof before them (June 2024; at the time of 008 they were still grey): the membrane runs up there; above it grey panels; tints
zr = lambda d: Z0 + T * d


def end_angle(d):
    """Angle (east half) at which the circle at distance d from the front circle meets the raking end."""
    r = YC - d; a, c = TIP - [XC, YC], HEAD - TIP; A, B, C = c @ c, 2 * a @ c, a @ a - r * r; t = (-B - np.sqrt(max(B * B - 4 * A * C, 0))) / (2 * A); t2 = (-B + np.sqrt(max(B * B - 4 * A * C, 0))) / (2 * A); t = t if abs(t - .5) < abs(t2 - .5) else t2
    q = a + c * t; return np.arctan2(q[0], -q[1])


def cone(D, n, z=zr, shrink=0.0):
    """Points of the roof: rows at the distances D, n pieces from end to end. z: height as a function of d."""
    G = []
    for s in np.linspace(-1, 1, n + 1): G.append([(XC + (YC - d) * np.sin(s * (end_angle(d) - shrink)), YC - (YC - d) * np.cos(s * (end_angle(d) - shrink)), z(d)) for d in D])
    return np.array(G)


def on_end(d, m, z=0.0):
    """Place on the raking end of one half at the distance d from the front circle."""
    t = end_angle(d); return np.array([XC + m * (YC - d) * np.sin(t), YC - (YC - d) * np.cos(t), z])


def off_front(x, y): """Distance of a place in the plan from the front circle, inward."""; return YC - np.hypot(x - XC, YC - y)
def plain(l, n): """uv of a strip of the ribbed metal that shows no rib: across it u stays between two seams, along it runs l."""; return np.dstack(np.meshgrid(l, np.linspace(.06, .34, n), indexing="ij"))[..., ::-1]


def big_roof(b):
    """Tiles on a cone. Lidar: the metal at the foot rises from 41.88 to 42.45 and lies 15 cm under the edge of the tiles, the gutter before it is 0.3 m wide, its rim at 42.0; the upper edge of the tiles is a rounded ridge at 48.72. Skirt,
    gutter and the caps of the ends are of the same pale rose metal (aerial of 2025, photographs 004, 138 and of June 2024). Under the eave (004, 007): a flat box along the gutter and round the raking ends, dark behind the gutter, then a red-brown board 0.9 m wide; between it and the wall one
    looks up into the dark under the tiles, and under the raking ends, which stand free, one sees the sky."""
    up, down = (0, 0, 1), (0, 0, -1); D = [-2.75, 1.0, 4.6, 8.1]; th = .30; run = lambda P: np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    skirt = lambda d: np.interp(d, [-4.46, -2.75], [41.86, 42.46 if l == 0 else zr(-2.75)]); level = lambda d: np.interp(d, [-4.67, BOX, -.9], [41.55, 41.77, 41.80]); sect = lambda S, n: np.stack([cone([d, d], n, lambda _: z)[:, 0] for d, z in S], 1)
    for l, n in ((0, 46), (1, 16), (2, 10)):
        k = dict(lod=(l,)); dd = D if l == 0 else [-2.75, 8.1]; G = cone(dd, n); arc = run(G[:, 0, :2]); v = (np.array(dd) + 2.75) * np.hypot(1, T)
        b.grid(G, TILE, uv=np.dstack(np.meshgrid(arc, v, indexing="ij")), uv_done=True, tint=128, **k)
        b.grid(cone([-4.46 if l < 2 else -4.75, -2.75], n, skirt if l < 2 else lambda d: 42.07 if d < -4 else zr(-2.75)), ROSE, uv=np.dstack(np.meshgrid(arc, [0, 1.81], indexing="ij")), uv_done=True, tint=RT, **k)
        if l == 2: b.grid(cone([-4.46, 1.1], n, lambda d: 41.66 if d < 0 else 41.95)[::-1], SOF, tint=92, **k)
        else:
            e = -4.67 if l == 0 else -4.75; sheet(b, sect([(e, 41.55 if l == 0 else 41.57), (-4.15, level(-4.15))], n), SOF, down, tint=92, **k); sheet(b, cone([-4.15, BOX], n, level), BOARD, down, tint=140, **k)      # under the gutter dark, then a board 0.9 m wide
            sheet(b, sect([(BOX, 41.77), (BOX, zr(BOX) - th)], n), DARK, (0, 1, 0), **k)      # inner side of the box, underside of the tiles
            sheet(b, cone([BOX, 1.12], n, lambda d: zr(d) - th), DARK, down, **k)
            if l == 0: e = cone([-2.75, -2.75], n, lambda d: 42.44, .0004); e[:, 1, 2] = zr(-2.75) + .01; sheet(b, e, TILE, (0, -1, 0), tint=40, **k)            # butts of the first row of tiles, a dotted dark line in photograph 004
        g = ([(-4.67, 41.55), (-4.75, 41.68), (-4.75, 42.08), (-4.45, 41.89)], [(-4.75, 41.57), (-4.75, 42.08), (-4.45, 41.89)], [(-4.75, 41.57), (-4.75, 42.07)])[l]; G = sect(g, n)
        u = np.cross(G[1, 0] - G[0, 0], G[0, 1] - G[0, 0]) @ (0, -.3, -1 if l < 2 else 0) > 0; uv = plain(arc, len(g)); b.grid(G if u else G[::-1], ROSE, uv=uv if u else uv[::-1], uv_done=True, sharp_v=[len(g) - 2] if l < 2 else None, tint=RT, **k)
        # ridge: rounded and tiled like the slope up to its crest (in photographs 004, 008 and 138 no white shows below the edge), behind the crest the membrane of the flat roof, a thin white line from below
        c = sect([(8.08, 48.49), (8.28, 48.70)] if l == 0 else [(8.1, 48.52), (8.28, 48.72)], n)
        if l < 2: sheet(b, c, TILE, (0, -.5, 1), uv=np.dstack(np.meshgrid(arc, [0, .29], indexing="ij")), uv_done=True, **k)
        r = sect([(8.28, 48.70), (8.28, 48.745), (8.52, 48.70), (8.95, 0)] if l == 0 else [(8.28, 48.72), (8.75, 0)] if l == 1 else [(8.1, 48.52), (8.75, 0)], n)
        r[:, -1, 2] = 48.585 - .022 * np.maximum(r[:, -1, 1] - 8.4, 0)
        sheet(b, r, MEM, up, sharp_v=[1, 2] if l == 0 else None, tint=WHITE, **k)
    for k in range(180):                                                      # open ends of every second tile along the edge
        t = -end_angle(-2.75) + (k + .5) * 2 * end_angle(-2.75) / 180; c = np.array([XC + (YC + 2.77) * np.sin(t), YC - (YC + 2.77) * np.cos(t), 0]); h = np.array([np.cos(t), np.sin(t), 0]) * .085; face(b, [c - h + [0, 0, 42.52], c + h + [0, 0, 42.52], c + h * .7 + [0, 0, 42.60], c - h * .7 + [0, 0, 42.60]], "shadow_void", (np.sin(t), -np.cos(t), 0), lod=FINE)
    # raking ends (004 and 007): they run past the end wall of the machine storey, two metres over the low roof (the laser passes under them). Before the line of the front wall the box goes round them as a strip 0.55 m wide, closed
    # outside with the metal of the gutter; behind that line there is only a barge board under the edge of the tiles, and one looks up at their underside
    for m in (1, -1):
        q = lambda d, z: on_end(d, m, z); e, dw = 7.55, -.90; d = unit(np.r_[(q(e, 0) - q(-4.72, 0))[:2], 0]); nn = np.array([d[1], -d[0], 0]) * m      # inward along the edge; outward from it
        face(b, [q(-4.66, 41.54), q(BOX, 41.74), q(dw, 41.77), q(dw, zr(dw) + .02), q(-2.75, zr(-2.75) + .02), q(-2.77, 42.48), q(-4.45, 41.94), q(-4.74, 42.06), q(-4.74, 41.68)], ROSE, (m, .3, 0), uv=np.array([(-4.74, 0), (BOX, 0), (dw, 0), (dw, .2), (-2.75, .2), (-2.77, .2), (-4.45, .2), (-4.74, .2), (-4.74, .05)]) * [0, 1] + [.1, 0], lod=MID, tint=RT - 40); face(b, [q(-4.74, 41.54), q(BOX, 41.74), q(dw, 41.77), q(dw, zr(dw) + .02), q(-2.75, zr(-2.75) + .02), q(-4.74, 42.08)], ROSE, (m, .3, 0), lod=FAR, tint=RT - 40)
        face(b, [q(dw, 41.80), q(.95, 41.90), q(.95, zr(.95) - th), q(dw, zr(dw) - th)], DARK, (m, .3, 0), lod=FAR)
        face(b, [q(dw, zr(dw) - .34), q(e, zr(e) - .34), q(e, zr(e) + .02), q(dw, zr(dw) + .02)], ROSE, (m, .3, 0), uv=np.array([(.1, 0), (.1, 9), (.3, 9), (.3, 0)]), tint=RT - 40)
        rows = [q(-4.74, 42.04), q(-4.45, 41.96), q(-2.77, 42.50), q(-2.75, zr(-2.75) + .02), q(2.4, zr(2.4) + .02), q(e, zr(e) + .02)]
        G = np.array([[p + nn * .03 - [0, 0, .17], p + nn * .03 + [0, 0, .06], p - nn * .27 + [0, 0, .06], p - nn * .27 - [0, 0, .12]] for p in rows]); uv = plain(run(rows), 4)
        k = np.cross(G[1, 1] - G[0, 1], G[0, 2] - G[0, 1])[2] > 0; b.grid(G if k else G[::-1], ROSE, uv=uv if k else uv[::-1], uv_done=True, lod=MID, sharp_v=[1, 2], tint=RT); face(b, list(G[0]), ROSE, -d, lod=MID, tint=RT)
        wd = .55; P0, P1 = q(BOX, 0), q(dw, 0); P2 = P1 - nn * wd; t = np.linspace(0, 4, 400); L_ = P0 - nn * wd + d * t[:, None]; P3 = L_[np.argmin(np.abs(off_front(L_[:, 0], L_[:, 1]) - BOX))]; hi = lambda p: (p[0], p[1], zr(off_front(p[0], p[1])) - th); lw = lambda p: (p[0], p[1], level(off_front(p[0], p[1])))
        face(b, [lw(P0), lw(P1), lw(P2), lw(P3)], BOARD, down, lod=MID, tint=140); face(b, [lw(P3), lw(P2), hi(P2), hi(P3)], DARK, -nn, lod=MID); face(b, [lw(P1), lw(P2), hi(P2), hi(P1)], DARK, d, lod=MID)
        # underside of the part that stands free, and the end wall of the machine storey, which runs on under it to the front wall, there always in the shade (black in 004)
        A, A2, B2, B1 = q(.95, 0)[:2], q(7.49, 0)[:2], E(PE[m], 3.75, m), E(PE[m], END_Q[m] - .16, m); at = lambda p, d, dz=0.0: (*p, zr(d) + dz)
        face(b, [at(A, .95, -th), at(A2, 7.49, -th), at(B2, 7.49, -th), at(B1, .95, -th)], DARK, down); e_ = q(1.12, 0)[:2] - A; face(b, [(*(A + e_), 41.3), (*(B1 + e_), 41.3), at(B1, .95, -th), at(A, .95, -th)], DARK, (0, 1, 0), lod=FAR)      # far away the soffit is flat, and a dark face stands at its inner edge
        with wing(b, m) as g:
            q0 = FRONT_Q[m] + .02; d0 = off_front(*E(PE[m], q0, 1)) if m > 0 else off_front(*E(PE[m], q0, -1))
            face(g, [(PE[m], q0, 41.3), (PE[m], 3.75, 41.3), (PE[m], 3.75, zr(7.49) - .20), (PE[m], q0, zr(d0) - .20)], CLAD, (1, 0, 0), tint=20)
            face(g, [(44.1, q0, 41.4), (PE[m], q0, 41.4), (PE[m], q0, 43.2), (44.1, q0, 43.2)], DARK, (0, -1, 0), lod=MID)
            c = PEND[m]; a0, a1 = c - .82, c - .02; q1 = q0 + .80      # pier at the corner of the wall; the sky ends at it in 004, black from below; from the air (June 2024) its other sides are as light as the parapet
            for (x0, y0), (x1, y1), way, mt in (((a0, q0), (a1, q0), (0, -1, 0), DARK), ((a1, q0), (a1, q1), (1, 0, 0), BAY), ((a1, q1), (a0, q1), (0, 1, 0), BAY), ((a0, q1), (a0, q0), (-1, 0, 0), BAY)): zt = lambda x, y: zr(off_front(*E(x, y, m))) - th + .02; face(g, [(x0, y0, 41.44), (x1, y1, 41.44), (x1, y1, zt(x1, y1)), (x0, y0, zt(x0, y0))], mt, way, lod=MID, tint=122)
    # solid for the shadow
    G = cone([-4.5, 8.1], 10, lambda d: 41.95 if d < 0 else zr(8.1)); n = len(G); P = np.r_[G[:, 0], G[:, 1], np.c_[G[:, 0, :2], np.full(n, 41.7)], np.c_[G[:, 1, :2], np.full(n, 47.4)]]; i = np.arange(n - 1); quad = lambda a, c, d, e: np.r_[np.c_[a, c, d], np.c_[a, d, e]]
    I = np.r_[quad(i, i + 1, i + 1 + n, i + n), quad(i + 2 * n + 1, i + 2 * n, i + 3 * n, i + 3 * n + 1), quad(i + 2 * n, i + 2 * n + 1, i + 1, i), quad(i + n, i + n + 1, i + 3 * n + 1, i + 3 * n), [[0, n, 3 * n], [0, 3 * n, 2 * n], [n - 1, 3 * n - 1, 4 * n - 1], [n - 1, 4 * n - 1, 2 * n - 1]]]; b.shadow(P, I)


def eave_beams(b):
    """Brackets under the eave, over every second column and at the corners (places: photographs 004 and 007): two ribs side by side from the wall to the box, their underside at 42.07, and under them near the wall two short ones at 41.84
    (heights from the lines of sight of 004 and 007 together, within 0.1 m)."""
    def pair(o, y0, P, out, short=1.25, top=False):
        t = np.linspace(1, 7, 1200); L = t[np.argmin(np.abs(off_front(P[0] + out[0] * t, P[1] + out[1] * t) - BOX))]
        a = y0 - L - .03                                                       # their upper edge rises less than the metal above it and never comes through
        for x0, x1 in ((-.435, -.06), (.06, .435)):
            for x, s in ((x0, -1), (x1, 1)): face(o, [(x, a, 42.07), (x, y0, 42.07), (x, y0, 42.60), (x, a, 42.13)], BRACKET, (s, 0, 0), lod=MID, tint=110)
            if top: face(o, [(x0, a, 42.13), (x1, a, 42.13), (x1, y0, 42.60), (x0, y0, 42.60)], BRACKET, (0, 0, 1), lod=MID, tint=80)      # near the raking ends one looks down on them
            face(o, [(x0, a, 42.07), (x1, a, 42.07), (x1, y0, 42.07), (x0, y0, 42.07)], BRACKET, (0, 0, -1), lod=MID, tint=100); o.box(x0 + .02, x1 - .02, y0 - short, y0, 41.84, 42.07, BRACKET, skip="BT", lod=FINE, tint=60, bevel=0)
    for x in (3.048, -3.048, 9.144, -9.144, 15.24, -15.24):
        with b.at(x, 0) as o: pair(o, 0, (x, 0), (0, -1))
    for m in (1, -1):
        for k in range(5):
            p = 19.61 + 6.096 * k
            with wing(b, m) as g:
                with g.at(p, 0) as o: pair(o, FRONT_Q[m], E(p, FRONT_Q[m], m), (m * SW, -CW), top=k == 4)
        with wing(b, m) as g:                                                  # the pair at the corner stands askew, along the raking end
            p, q = PEND[m] - .36, FRONT_Q[m] + .36; h = np.sqrt(.5)            # its inner ends lie in the pier
            with g.at(p, q, rot=45) as o: pair(o, 0, E(p, q, m), (m * (CW + SW) * h, (SW - CW) * h), short=2.26, top=True)


def end_cap(b, m):
    """Small roof of rose metal over the row of piers at the end of a wing, with its brackets. Lidar: one plane from its upper edge at p 52.95 (42.98) down to 57.8 (42.40); at both ends an arm 1.5 m wide runs back over
    the gable wall to p 50.4 (42.55), between the arms the low roof goes on up to the white back of the cap."""
    with wing(b, m) as g:
        a0, b0 = 2.35, 22.58; a1, b1 = 3.90, 21.05; U, V = 52.95, 57.80; h = lambda p: np.interp(p, [50.4, U, V], [42.55, 42.98, 42.40]); L = np.hypot(V - U, .58); k = dict(tint=RT)
        g.poly([(U, a0, h(U)), (V, a0, h(V)), (V, b0, h(V)), (U, b0, h(U))], ROSE, uv=np.array([(a0, L), (a0, 0), (b0, 0), (b0, L)]), **k)
        for q0, q1 in ((a0, a1), (b1, b0)): g.poly([(50.4, q0, h(50.4)), (U, q0, h(U)), (U, q1, h(U)), (50.4, q1, h(50.4))], ROSE, uv=np.array([(q0, 0), (q0, 2.59), (q1, 2.59), (q1, 0)]), **k)
        g.box(57.70, 57.92, a0, b0, 42.04, 42.32, ROSE, skip="L", lod=MID, bevel=0, tint=RT); face(g, [(V, a0, 42.30), (V, b0, 42.30), (V, b0, h(V)), (V, a0, h(V))], ROSE, (1, 0, 0), lod=MID, tint=RT - 60); face(g, [(V, a0, 42.04), (V, b0, 42.04), (V, b0, h(V)), (V, a0, h(V))], ROSE, (1, 0, 0), lod=FAR, tint=RT)      # the edge of the sheet over its gutter
        for q, s in ((a0, -1), (b0, 1)):
            face(g, [(50.4, q, 41.1), (56.2, q, 41.1), (56.2, q, 41.86), (57.70, q, 42.06), (57.70, q, h(57.70)), (U, q, h(U)), (50.4, q, h(50.4))], BAY, (0, s, 0), tint=140)
            y = sorted((q + s * .05, q - s * .16))
            for l in MID: sheet(g, np.array([[(p, q + s * .05, h(p) - .14), (p, q + s * .05, h(p) + .05), (p, q - s * .16, h(p) + .05), (p, q - s * .16, h(p) - .01)] for p in (50.36, U, 57.86)]), TRIM, (0, s, .5), lod=(l,), sharp_v=[1, 2], sharp_u=[1])       # dark metal along the gable (photograph 008)
        for q, s in ((a1, 1), (b1, -1)): face(g, [(50.4, q, 41.3), (U, q, 41.3), (U, q, h(U)), (50.4, q, h(50.4))], MEM, (0, s, 0), tint=110)
        for q0, q1 in ((a0, a1), (b1, b0)): face(g, [(50.4, q0, 41.1), (50.4, q1, 41.1), (50.4, q1, 42.55), (50.4, q0, 42.55)], BAY, (-1, 0, 0), tint=128)
        face(g, [(U, a1, 41.3), (U, b1, 41.3), (U, b1, 42.98), (U, a1, 42.98)], MEM, (-1, 0, 0), tint=110)
        for l in MID: sheet(g, np.array([[(U - .06, y, 42.86), (U - .06, y, 43.05), (U + .16, y, 43.02), (U + .16, y, 42.95)] for y in (a1 - .02, b1 + .02)]), TRIM, (-.5, 0, 1), lod=(l,), sharp_v=[1, 2])                 # its upper edge, dark in the photograph of June 2024
        face(g, [(56.15, a0, 41.86), (57.75, a0, 42.06), (57.75, b0, 42.06), (56.15, b0, 41.86)], SOF, (0, 0, -1), tint=110)
        for k in range(7):
            q = 3.32 + 3.048 * k
            if q > 21.8: q = 21.6
            for y in (q - .20, q + .06): g.box(56.2, 57.45, y, y + .16, 41.62, 41.98, RIB, skip="LT", lod=MID, tint=170, bevel=0); g.box(56.2, 56.95, y + .02, y + .14, 41.36, 41.62, RIB, skip="LT", lod=FINE, tint=160, bevel=0)
        g.shadow_box(U, 57.7, a0, b0, 41.1, 42.7)


# ---------------------------------------------------------------------------------------------- walk along the south front
R0 = 165.3
def arc(x): """Middle of the wall along the walk (ground plan of the architects; lidar at x = -18 and 10 within 7 cm)."""; return -3.72 + R0 - np.sqrt(R0 * R0 - x * x)
def deck(x): """Height of the walk: level, then rising to the west end."""; return np.interp(x, [-54, -41.2], [12.18, 11.30])
TOPS = 12.44, 13.42                                                            # copings of its wall: along the level part; from the head of the stairs to the west end
WEST = [(-41.3, 2.12), (-44.0, 3.36), (-46.75, 4.33), (-50.5, 5.70), (-55.1, 7.36)]      # west of the head of the stairs the wall leaves the circle


LOW = 10.35                                                                    # lower edge of the walk (photograph 004): the walk is a gallery, below it one sees into the dark
BACK = [(-39.0, 5.72), (-19.64, .85), (-15.86, 0.0), (15.86, 0.0), (19.64, .85), (26.4, 2.53)]      # wall of the lower storey, under the front of the house
MARKS = -27.1, -15.4, 0.0, 15.0                                                # lanterns on the wall (ground plan); the piers stand below them, the last one is at 26.4


def walk(b, inner):
    """The walk: pavers of concrete between the house and a wall with a light coping.  From the head of the stairs to x = 26.4 it spans a gallery whose western part is the loading dock (lidar: the street runs on
    at 5.0 to 5.3 for two metres behind the line of the wall; photographs 004 and 008), further east the wall is solid with planters before it; stairs in the west, and at the end the footbridge. inner: line of the house from west to east."""
    X = np.array([-39.0, -33, -27, -20, -13, -6, 0, 6, 13, 20, 26.4, 33, 39, 45, 50.9]); line = np.array(WEST[::-1] + [(-41.2, 2.05), (-39.0, 1.45)] + [(x, arc(x)) for x in X[1:]])
    ring = np.r_[line, inner[::-1]]; z = deck(ring[:, 0]); T3 = earcut2([ring], z); V = np.c_[ring, z]
    n = np.array([0, 0, 1.0]); b.emit(V, T3, np.broadcast_to(n, V.shape), V[:, :2], "paver_pale", 122); b.collide(V, T3)
    c = b.campus(ring); b.paving.append(np.round(c, 2).tolist()); b.pit(ring, 11.0, open=False)
    u, v = line[-1], inner[-1]; b.quad((*u, 10.9), (*v, 10.9), (*v, 11.30), (*u, 11.30), "step_concrete", lod=MID)          # edge of the slab towards the plaza
    # wall: from the west end to the head of the stairs, over the gallery, and from there to the east end
    wall = np.array([(-38.75, 1.42)] + [(x, arc(x)) for x in X[1:]])
    for path, top, base, z0 in ((np.array(WEST[::-1]), TOPS[1], 4.6, 6.0), (wall[:11], TOPS[0], LOW, LOW + .02), (wall[10:], TOPS[0], 4.6, 9.4)):
        with b.lod(MID): b.garden_wall(path, top, W, thick=.38, coping=.13, coping_mat=W, over=.05, base=base)
        far = path[[0, -1]] if len(path) < 6 else path[[0, 3, 6, 8, 10]]
        for u, v in zip(far[:-1], far[1:]): b.quad((*u, base), (*v, base), (*v, top), (*u, top), W, lod=FAR); b.quad((*v, 11.0), (*u, 11.0), (*u, top), (*v, top), W, lod=FAR)
        for u, v in zip(path[:-1], path[1:]):                                  # upright joints on the side of the street, one at every metre and a half (photograph 008)
            d = unit(v - u); o = np.array([d[1], -d[0]]); L = np.linalg.norm(v - u); k = max(1, round(L / 1.524)); lines(b, [((*(u + d * L * i / k + o * .19), z0), (*(u + d * L * i / k + o * .19), top - .14)) for i in range(k)], (*o, 0), w=.018)
    gallery(b, X)
    # west end: the wall returns to the footbridge, below the floor of which it goes on
    q0, q1 = np.array(WEST[-1]), np.array(E(55.05, -1.40, -1)); m = q0 + (q1 - q0) * .467; o = unit(np.array([-(q1 - q0)[1], (q1 - q0)[0]])) * .15; b.garden_wall([m, q0], TOPS[1], W, thick=.30, coping=.12, coping_mat=W, over=.04, base=4.6)
    e = np.array(E(55.05, -1.24, -1)); q = [(*(m + o), 4.6), (*(e + o), 4.6), (*(e + o), 12.17), (*(m + o), 12.17)]; face(b, q, W, (-1, .29, 0)); b.collide_quad(*q[::-1]); footbridge(b)
    i = E(54.95, -1.24, -1); face(b, [(*(e + o), 4.6), (*i, 4.6), (*i, 12.17), (*(e + o), 12.17)], W, (.24, .97, 0))      # it ends behind the corner of the house
    return ring


def gallery(b, X):
    """Below the walk: soffit, piers, the wall of the lower storey; between x = -39 and -15.4 the loading dock with its platform.  Measured: width, lower edge, level of the drive; read off photograph 008 (light in the dock at dusk): platform; guessed: piers, doors, the plain wall."""
    back = lambda x: float(np.interp(x, *zip(*BACK))); DOCK, WALL = "concrete_lit", "concrete_smooth"
    for x0, x1, m, t in ((-38.75, -15.4, DOCK, 84), (-15.4, 26.4, WALL, 58)):
        f = [(x, np.interp(x, X, arc(X)) - .19 if x > -38.7 else 1.23) for x in (x0, *[x for x in X if x0 < x < x1], x1)]; g = [(x, back(x)) for x in (x0, *[x for x, _ in BACK if x0 < x < x1], x1)]
        r = np.array(f + g[::-1])[::-1]; b.poly(np.c_[r, np.full(len(r), LOW)], m, lod=MID, tint=t)
        for u, v in zip(g[:-1], g[1:]): q = (*u, 4.6), (*v, 4.6), (*v, LOW), (*u, LOW); b.quad(*q, m, lod=(0, 1, 2), tint=t); b.collide_quad(*q)
    r = np.array([(-38.75, 1.42)] + [(x, arc(x)) for x in (-20, 0, 13, 26.4)] + [(26.4, back(26.4))] + BACK[-2:0:-1] + [(-38.75, back(-38.75))])[::-1]; b.poly(np.c_[r, np.full(len(r), LOW)], WALL, lod=FAR, tint=70)
    for x, s, m in ((-38.75, 1, DOCK), (-15.55, -1, DOCK), (-15.25, 1, WALL), (26.4, -1, WALL)):
        q = [(x, arc(x) - .1, 4.6), (x, back(x), 4.6), (x, back(x), LOW), (x, arc(x) - .1, LOW)]; face(b, q, m, (s, 0, 0), lod=(0, 1, 2) if abs(x) > 20 else MID, tint=84 if m == DOCK else 64); b.collide_quad(*q[::s])
    for x in MARKS:
        with b.at(x, arc(x), 0, rot=np.degrees(x / R0)) as p: p.box(-.32, .32, -.11, .45, 4.6, LOW, W, skip="TD", collide=True, lod=MID, bevel=0, tint=136)
    u, v = (15.0, arc(15.0)), (26.4, arc(26.4)); b.collide_quad((*u, 4.6), (*v, 4.6), (*v, LOW), (*u, LOW))          # headroom ends here: the ground rises to a metre and a half below the walk
    y = [(x, arc(x) + .9) for x in (-22.0, -15.55)]; h = [(x, back(x)) for x in (-15.55, -22.0)]; zt = 6.35          # platform for the lorries
    for q in ([(*y[0], zt), (*y[1], zt), (*h[0], zt), (*h[1], zt)], [(*y[0], 4.6), (*y[1], 4.6), (*y[1], zt), (*y[0], zt)], [(*h[1], 4.6), (*y[0], 4.6), (*y[0], zt), (*h[1], zt)]): b.quad(*q, "step_concrete", lod=MID); b.collide_quad(*q)
    with b.at(-30.5, back(-30.5), 0, rot=np.degrees(np.arctan2(.85 - 5.72, 39.0 - 19.64))) as p:
        for x in (-5.0, 0.0, 5.0):
            face(p, [(x - 1.83, -.03, 5.0), (x + 1.83, -.03, 5.0), (x + 1.83, -.03, 9.15), (x - 1.83, -.03, 9.15)], "metal_panel_light", (0, -1, 0), lod=MID, tint=88); lines(p, [((x - 1.83, -.03, z), (x + 1.83, -.03, z)) for z in (5.83, 6.66, 7.49, 8.32)], (0, -1, 0), w=.03)
        for x in (-2.5, 2.5):
            with p.at(x, 0, 8.6) as w: w.wall_light()


def footbridge(b):
    """Footbridge over the street from the west end of the walk to the parking deck: axis, slope and copings from the raw lidar of 2018 (edges within .13 m, floor within .05), two light walls and a pale floor on the aerial of 2025; guessed: its thickness and the underside."""
    c, a = np.array([-60.0, 13.80]), np.radians(-25.45); d = np.array([np.cos(a), np.sin(a)]); n = np.array([-d[1], d[0]])
    s0 = lambda o: (-68.17 + 60 + .2525 * 13.80 - o * (n[0] - .2525 * n[1])) / (d[0] - .2525 * d[1]); s1 = lambda o: (-57.2536 + 60 + .2926 * 13.80 - o * (n[0] - .2926 * n[1])) / (d[0] - .2926 * d[1])          # it ends at the front of the deck and at the wall of the walk
    P = lambda s, o, h: (*(c + d * s + n * o), np.interp(s, [-4.62, 6.59], [12.90, 12.17]) + h); Q = lambda o, h: (P(s0(o), o, h), P(s1(o) + .1, o, h))
    def strip(u, v, mat, lod=MID, **k): (a0, a1), (b0, b1) = u, v; b.quad(a0, a1, b1, b0, mat, lod=lod, **k); return a0, a1, b1, b0
    b.collide_quad(*strip(Q(-1.22, 0), Q(1.22, 0), "paver_pale", (0, 1, 2), tint=122)); strip(Q(1.5, -.45), Q(-1.5, -.45), "concrete_smooth", tint=112)
    for m in (1, -1):
        g = lambda o0, h0, o1, h1, mat=W, lod=MID: strip(*((Q(m * o0, h0), Q(m * o1, h1)) if m < 0 else (Q(m * o1, h1), Q(m * o0, h0))), mat, lod)
        g(1.5, -.45, 1.5, 1.09, lod=(0, 1, 2)); g(1.5, 1.09, 1.54, 1.09); g(1.54, 1.09, 1.54, 1.21); g(1.54, 1.21, 1.18, 1.21, lod=(0, 1, 2)); g(1.18, 1.21, 1.18, 1.09); g(1.18, 1.09, 1.22, 1.09); g(1.5, 1.09, 1.54, 1.21, lod=FAR); g(1.18, 1.21, 1.22, 1.09, lod=FAR); b.collide_quad(*g(1.22, 1.09, 1.22, -.02, lod=(0, 1, 2)))
        for o_h, l in ((((1.22, 0), (1.5, 0), (1.5, 1.2), (1.22, 1.2)), FAR), (((1.22, 0), (1.5, 0), (1.5, 1.09), (1.54, 1.09), (1.54, 1.21), (1.18, 1.21), (1.18, 1.09), (1.22, 1.09)), MID)): face(b, [P(s0(m * o), m * o, h) for o, h in o_h], W, (-1, .2525, 0), lod=l)          # its end at the deck
        lines(b, [(P(s, m * 1.5, -.45), P(s, m * 1.5, 1.09)) for s in np.arange(-3.2, 5.7, 1.6)], (*(n * m), 0), w=.018)
    face(b, [P(s1(-o) + .1, -o, h) for o, h in ((1.50, -.02), (1.22, -.02), (1.22, 1.09), (1.18, 1.09), (1.18, 1.21), (1.54, 1.21), (1.54, 1.09), (1.50, 1.09))], W, (1, -.29, 0), lod=MID)          # end of the south parapet, seen from the walk
    face(b, [P(s0(-1.5), -1.5, -.45), P(s0(1.5), 1.5, -.45), P(s0(1.5), 1.5, 0), P(s0(-1.5), -1.5, 0)], W, (-1, .2525, 0), lod=MID); b.shadow(*prism_mesh([P(s0(-1.5), -1.5, 0)[:2], P(s1(-1.5), -1.5, 0)[:2], P(s1(1.5), 1.5, 0)[:2], P(s0(1.5), 1.5, 0)[:2]], 11.9, 13.3))


def west_stairs(b):
    """Three flights of thirteen steps from the walk down to the street, between the wall of the walk and a lower one (plan; heights from the lidar along their middle)."""
    a, c = np.array([-39.0, .3]), np.array([-55.4, 5.9]); d = unit(c - a); rot = np.degrees(np.arctan2(d[1], d[0])) + 90
    with b.at(*a, 0, rot=rot) as p:                                            # going down means toward -y of this frame, x points away from the house
        w = 2.40; X = .08; n, rise, run = 13, .1615, .275; z = 11.30; s = 2.85; L = n * run
        def tread(y0, z0, y1, z1, near=True):                                  # at the far level it runs on to the outer face of the lower wall, which has no thickness there
            for l, d in ((MID, 0), (FAR, .38))[0 if near else 1:]: p.quad((X - w / 2, y0, z0), (X + w / 2 + d, y0, z0), (X + w / 2 + d, y1, z1), (X - w / 2, y1, z1), "step_concrete", lod=l)
        tread(-s, z, 0, z); p.collide_quad((X - w / 2, -s, z), (X + w / 2, -s, z), (X + w / 2, 0, z), (X - w / 2, 0, z))
        p.box(X - w / 2 - .1, X + w / 2 + .38, 0, .38, 4.6, z + 1.10, W, skip="D", collide=True, bevel=0); p.box(X - w / 2 - .15, X + w / 2 + .43, -.05, .43, z + 1.10, z + 1.20, W, lod=MID, bevel=0)
        tops = [(0.0, z)]
        for k, land in enumerate((1.75, 1.75, 0.0)):
            tops += [(s, z)]
            with p.at(X, -s, z, lod=MID) as f: f.steps(w, n, rise, run, "step_concrete", nosing=.015, below=.3, cheeks=None)
            tread(-s - L, z - n * rise, -s, z, near=False)
            for x in (X - w / 2 + .12, X + w / 2 - .12):
                R_ = [(0, -s + .25, z), (0, -s - L, z - n * rise), (0, -s - L - .25, z - n * rise)]
                with p.at(x, 0, 0, lod=FINE) as h: h.handrail(R_, h=.9, r=.021, post=1.8, end=.0, n=(6, 3, 3))
                with p.at(x, 0, .9, lod=(1,)) as h: h.pipe(R_[:2], .021, "bronze_dark", n=(3, 3, 0))
            s += L - run; z -= n * rise; tops += [(s, z)]
            if land:
                e = s + land + run; tread(-e, z, -s, z); p.collide_quad((X - w / 2, -e, z), (X + w / 2, -e, z), (X + w / 2, -s, z), (X - w / 2, -s, z)); s = e; tops += [(s, z)]
        # outer wall: follows the flights 1.1 m above them
        t = np.array(tops); x = X + w / 2
        zt = t[:, 1] + 1.10; lo = 4.6
        for x0, x1 in ((x, x + .38),):
            r = np.r_[np.c_[t[:, 0], zt], [(t[-1, 0] + .5, zt[-1]), (t[-1, 0] + .5, lo), (t[0, 0], lo)]]; P3 = lambda xx: np.c_[np.full(len(r), xx), -r[:, 0], r[:, 1]]
            face(p, P3(x0), W, (-1, 0, 0), lod=MID); face(p, P3(x1), W, (1, 0, 0)); face(p, P3(x1), W, (-1, 0, 0), lod=FAR); e = t[-1, 0] + .5; face(p, [(x0, -e, lo), (x1, -e, lo), (x1, -e, zt[-1]), (x0, -e, zt[-1])], W, (0, -1, 0), lod=MID)
            p.sweep(np.c_[np.full(len(t) + 1, (x0 + x1) / 2), -np.r_[t[:, 0], t[-1, 0] + .5], np.r_[zt, zt[-1]]][::-1], Profile(-.24, 0).to(.24, 0).to(.24, .10).to(-.24, .10).to(-.24, 0), W, lod=MID, bevel=0)
            for i in range(len(t) - 1): p.collide_quad((x0, -t[i, 0], lo), (x0, -t[i + 1, 0], lo), (x0, -t[i + 1, 0], zt[i + 1]), (x0, -t[i, 0], zt[i])); p.collide_quad((x1, -t[i + 1, 0], lo), (x1, -t[i, 0], lo), (x1, -t[i, 0], zt[i]), (x1, -t[i + 1, 0], zt[i + 1]))
    return dict(axis=(a.tolist(), c.tolist()), width=w)


def planters(b):
    """Three boxes with trees outside the wall of the walk in the east, each lower than the one before; the rough stone wall of the last runs on along the plaza."""
    M = "granite_ashlar"
    with b.lod(MID):
        b.garden_wall([E(25.7, -8.0), E(25.7, -10.55), E(33.9, -10.75)], 9.95, M, thick=.42, coping=.12, over=.03, base=6.5)
        b.garden_wall([E(33.9, -8.05), E(33.9, -10.75), E(42.15, -10.98)], 10.80, M, thick=.42, coping=.12, over=.03, base=7.5)
        b.garden_wall([E(42.15, -8.2), E(42.15, -10.98), E(46.6, -11.0), E(53.3, -10.73), E(57.35, -10.6), E(58.25, -10.55)], [11.62, 11.42, 11.42, 11.40, 11.40, 11.38], M, thick=.45, coping=.12, over=.03, base=8.2)


def round_bed(b, c=(60.37, 10.71)):
    """Kerb of grey granite round the bed before the south-east corner and the flush ring of the same stone outside it. Both lie on the plaza, which rises a little towards the south-east there (plane through the lidar of its ground, rms .03 m)."""
    n = 24; a = np.linspace(0, 2 * np.pi, n + 1); lie = lambda x, y: 11.284 + .0185 * (x - c[0]) - .0143 * (y - c[1]); g = lambda r, z: np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a), z + lie(c[0] + r * np.cos(a), c[1] + r * np.sin(a))]; z = .02
    for l, k in ((0, 1), (1, 3)):
        G = lambda r, z: g(r, z)[::k]
        b.grid(np.stack([G(2.70, z - .3), G(2.70, z + .25), G(2.67, z + .28), G(2.43, z + .28), G(2.40, z + .25), G(2.40, z - .1)], 1), BASE, sharp_v=[1, 2, 3, 4] if l == 0 else [1, 3], lod=(l,))
        if l < 2: b.grid(np.stack([G(3.25, z), G(2.70, z)], 1), "step_stone", lod=(l,), tint=112)
    lines(b, [tuple((x, y, z + lie(x, y)) for r in (2.70, 3.25) for x, y in [(c[0] + r * np.cos(t), c[1] + r * np.sin(t))]) for t in a[:-1]], (0, 0, 1), w=.012, off=.003)
    i = np.arange(0, n, 3); P = np.r_[g(2.70, z - .3)[:-1:3], g(2.70, z + .28)[:-1:3]]; k = len(i); j = np.arange(k); jj = (j + 1) % k; b.collide(P, np.r_[np.c_[j, jj, jj + k], np.c_[j, jj + k, j + k]])


# ---------------------------------------------------------------------------------------------- on the roof
# x, y, height of the mouth, steel (1) or painted (0). The laser gives the middle of the painted ones within 5 cm and all heights; photographs 008 and 138 agree with it within 0.2 m, and give shape and thickness
STACKS = [(-20.53, 15.98, 51.90, 0), (-18.39, 15.41, 51.90, 0), (-10.14, 13.98, 52.25, 1), (-10.20, 18.65, 52.10, 1), (10.00, 14.06, 52.25, 1), (10.31, 18.40, 52.10, 1), (18.33, 15.45, 51.90, 0), (20.64, 15.96, 51.90, 0)]


def disc(p, r, z, n, mat, lod, x=0.0, y=0.0, **k): a = np.linspace(0, 2 * np.pi, n + 1)[:-1]; p.poly(np.c_[x + r * np.cos(a), y + r * np.sin(a), np.full(n, z)], mat, lod=lod, **k)


def exhaust(b, x, y, top, silver):
    """Laboratory fan that blows straight up: a round neck and round its mouth a wind band, a ring one metre high, wider than the neck and narrowing upward; from above one looks past the band down on the nozzle.
    Those of steel stand on a foot that turns from square into round, with a small box at its south side; the painted ones stand on a low square kerb, have a dark upright slot in the south and a motor before it (008, 138)."""
    m, t = ("galvanized", 190) if silver else ("paint_cream", 150); z = 48.25; zb = top - .95; R0, R1, n0 = (.87, .755, .615) if silver else (.84, .69, .61); zw = top - 1.9
    with b.at(x, y) as p:
        if silver:
            for l, k in ((0, 16), (1, 8)):
                a = np.linspace(0, 2 * np.pi, k + 1); c, q = np.cos(a), np.sin(a); h = .66 / np.maximum(np.abs(c), np.abs(q)); sheet(p, np.stack([np.c_[h * c, h * q, np.full(k + 1, z)], np.c_[n0 * c, n0 * q, np.full(k + 1, zw)]], 1), m, (0, 0, 1), sharp_u=[k // 8 * j for j in (1, 3, 5, 7)], lod=(l,), tint=t)
            p.revolve(Profile(n0 + .035, zw - .04).to(n0 + .035, zw + .04).to(n0, zw + .04), m, n=(16, 0, 0), caps=False, tint=t + 20, lod=FINE); p.revolve(Profile(n0, zw).to(n0, zb + .1), m, n=(16, 8, 0), caps=False, tint=t, lod=MID)
            with p.at(rot=-15) as o: o.box(-.13, .13, -.88, -.70, 48.85, 49.20, "paint_grey", skip="B", lod=FINE, bevel=0); o.box(-.03, .03, -.83, -.77, z, 48.85, "galvanized", skip="TD", lod=FINE, bevel=0)      # switch on a pole
        else:
            p.box(-.92, .92, -.86, .86, z, 48.85, "paint_cream", skip="D", lod=MID, bevel=0, tint=t); p.revolve(Profile(.72, 48.85).to(.70, 49.15).to(n0, zb + .1), m, n=(16, 0, 0), caps=False, tint=t, lod=FINE); p.revolve(Profile(.71, 48.85).to(n0, zb + .05), m, n=(0, 8, 0), caps=False, tint=t, lod=MID)
            s = 1 if x < 0 else -1; p.box(-.17, .17, -.735, -.55, 49.60, zb + .02, "paint_umber", skip="B", lod=FINE, bevel=0); p.quad((-.17, -.72, 49.6), (.17, -.72, 49.6), (.17, -.70, zb), (-.17, -.70, zb), "paint_umber", lod=(1,))      # slot
            p.box(s * .29 - .17, s * .29 + .17, -1.02, -.70, 49.28, 49.68, "hvac_tan", skip="B", lod=FINE, bevel=0); p.box(s * .29 - .2, s * .29 + .2, -1.05, -.66, 49.22, 49.28, "galvanized", lod=FINE, bevel=0); p.box(s * .29 - .11, s * .29 + .11, -1.05, -1.02, 49.36, 49.60, "louver", skip="B", lod=FINE, bevel=0)      # motor on its bracket
        p.revolve(Profile(R0, zb).to(R1, top - .02).to(R1 - .02, top).to(R1 - .04, top), m, n=(16, 0, 0), caps=False, tint=min(t + 45, 255), lod=FINE); p.revolve(Profile(R0, zb).to(R1, top), m, n=(0, 8, 0), caps=False, tint=min(t + 45, 255), lod=MID)
        p.revolve(Profile(R1 - .04, top).to(R0 - .07, top - .75), m, n=(16, 0, 0), caps=False, tint=30, lod=FINE); disc(p, R1, top, 8, "shadow_void", (1,))      # inner side of the band; far away a dark mouth level with the rim
        p.revolve(Profile(n0 - .01, top - .80).to(.46, top - .33), m, n=(12, 0, 0), caps=False, tint=t - 20, lod=FINE); p.revolve(Profile(.46, top - .33).to(.42, top - .33).to(.42, top - .58), m, n=(12, 0, 0), caps=False, tint=60, lod=FINE); disc(p, .42, top - .58, 12, "shadow_void", FINE)      # nozzle
        p.revolve(Profile(R0 - .06, top - .75).to(n0 - .02, top - .75), "shadow_void", n=(12, 0, 0), caps=False, lod=FINE); p.revolve(Profile(n0, zb + .08).to(R0, zb), "shadow_void", n=(12, 0, 0), caps=False, lod=FINE)      # dark gap round the neck, from above and from below
        p.revolve(Profile(.80, z).to(.74, top), m, n=(0, 0, 4), caps=False, tint=t, lod=FAR); disc(p, .74, top, 4, "shadow_void", FAR)
        p.collide_box(-.8, .8, -.8, .8, z, top)


def fan_row(b):
    """The tallest thing on the roof: three laboratory fans in a row over one air box with weather hoods at both ends. Newer than the stacks (it is not in photograph 008). Laser of 2018: box between y 13.75 and 19.25,
    hoods sloping down to 49.4; photograph 138, which is later: wind bands from 51.2 to 53.4 with a seam at 52.5, drawn in above it. The aerial of 2025 shows three dark mouths, 1 m wide."""
    x0, x1, y0, y1, x, z, zp, top = -.08, 1.58, 13.75, 19.25, .72, 48.0, 50.40, 53.42; Y = (14.5, 16.5, 18.5); M = "hvac"
    with b.at() as p:
        p.box(x0, x1, y0, y1, z, zp, M, skip="D", lod=MID, tint=118, bevel=0); p.box(x0 - .05, x1 + .05, y0 - .05, y1 + .05, zp - .07, zp + .02, M, skip="D", lod=FINE, tint=140, bevel=0); p.box(x0 - .06, x1 + .06, y0 - .06, y1 + .06, z, 48.62, "roof_tpo", skip="D", lod=FINE, tint=120, bevel=0)
        for s, xx in ((-1, x0), (1, x1)):
            lines(p, [((xx, yy, 48.62), (xx, yy, zp - .07)) for yy in np.linspace(y0, y1, 5)[1:-1]] + [((xx, y0, 49.5), (xx, y1, 49.5))], (s, 0, 0), w=.045, off=.012, mat="galvanized")
            for yy in (14.5, 17.15): e = sorted((xx, xx + s * .035)); p.box(e[0], e[1], yy - .32, yy + .32, 48.75, 50.05, M, skip="L" if s > 0 else "R", lod=FINE, tint=96, bevel=0); h = sorted((xx + s * .035, xx + s * .09)); p.box(h[0], h[1], yy + .20, yy + .24, 49.3, 49.5, "paint_charcoal", lod=FINE, bevel=0)
        for i, yy in enumerate(Y):
            with p.at(x, yy) as o:
                o.box(-.74, .74, -.74, .74, zp, zp + .12, "galvanized", skip="D", lod=FINE, bevel=0); o.revolve(Profile(.72, zp + .12).to(.67, 50.8).to(.67, 51.4), M, n=(16, 0, 0), caps=False, tint=112 + 9 * i, lod=FINE); o.revolve(Profile(.67, zp).to(.67, 51.25), M, n=(0, 6, 0), caps=False, tint=112, lod=MID)
                o.revolve(Profile(1.01, 51.2).to(.98, 52.48), "paint_white", n=(20, 0, 0), caps=False, tint=134, lod=FINE); o.revolve(Profile(1.0, 52.46).to(1.0, 52.55).to(.965, 52.57), "paint_white", n=(20, 0, 0), caps=False, tint=112, lod=FINE)
                o.revolve(Profile(.965, 52.57).to(.92, 52.98).to(.80, 53.32).to(.72, top).to(.69, top), "paint_white", n=(20, 0, 0), caps=False, tint=140, lod=FINE); o.revolve(Profile(1.01, 51.2).to(.97, 52.6).to(.72, top), "paint_white", n=(0, 8, 0), caps=False, tint=136, lod=MID)
                o.revolve(Profile(.69, top).to(.80, top - .9), "paint_white", n=(20, 0, 0), caps=False, tint=30, lod=FINE); o.revolve(Profile(.72, top).to(.50, top - .22), "paint_white", n=(0, 8, 0), caps=False, tint=10, lod=MID); disc(o, .50, top - .22, 8, "shadow_void", (1,))
                o.revolve(Profile(.62, top - .9).to(.47, top - .42), M, n=(14, 0, 0), caps=False, tint=120, lod=FINE); o.revolve(Profile(.47, top - .42).to(.43, top - .42).to(.43, top - .70), M, n=(14, 0, 0), caps=False, tint=50, lod=FINE); disc(o, .43, top - .70, 14, "shadow_void", FINE); o.revolve(Profile(.81, top - .9).to(.60, top - .9), "shadow_void", n=(14, 0, 0), caps=False, lod=FINE)
                o.revolve(Profile(.67, 51.3).to(1.01, 51.2), "shadow_void", n=(14, 0, 0), caps=False, lod=FINE); o.revolve(Profile(1.0, 51.2).to(.80, top), "paint_white", n=(0, 0, 4), caps=False, tint=128, lod=FAR); disc(o, .80, top, 4, "shadow_void", FAR)
        for s, yy in ((-1, y0), (1, y1)):                                     # weather hoods
            e = yy + s * 1.30; a, c = x0 + .06, x1 - .06; way = np.array([0, s, 0])
            face(p, [(a, yy, 49.86), (c, yy, 49.86), (c, e, 49.43), (a, e, 49.43)], "paint_white", (0, s * .4, 1), lod=MID, tint=128); face(p, [(a, e, 49.31), (c, e, 49.31), (c, e, 49.43), (a, e, 49.43)], "paint_white", way, lod=MID, tint=150)
            for xx, t in ((a, -1), (c, 1)): face(p, [(xx, yy, 48.95), (xx, e, 49.31), (xx, e, 49.43), (xx, yy, 49.86)], "paint_white", (t, 0, 0), lod=MID, tint=110)
            face(p, [(a, yy + s * .01, 48.95), (c, yy + s * .01, 48.95), (c, e, 49.31), (a, e, 49.31)], "shadow_void", (0, 0, -1), lod=MID)
        p.box(x0, x1, y0 - .6, y1 + .6, z, zp, M, skip="D", lod=FAR, tint=118)
        p.collide_box(x0, x1, y0 - 1.3, y1 + 1.3, z, zp); p.collide_box(x - .9, x + .9, 13.6, 19.4, zp, top); p.shadow_box(x - .85, x + .85, 13.7, 19.3, 48.0, top)


def roof_things(b):
    """What the photographs show best is drawn here; all other machines, pipes, hatches and stains stand in tools/buildings/roofs/whitehead.json."""
    for q in STACKS: exhaust(b, *q)
    fan_row(b)
    with wing(b, -1) as g:                                                     # raised part of the roof in the west, square to that wing (lidar: 49.47), covered with the same membrane down its sides (photograph 138)
        g.box(31.35, 40.95, 9.5, 16.05, 48.0, 49.47, MEM, skip="DT", tint=112, bevel=0); g.quad((31.35, 9.5, 49.47), (40.95, 9.5, 49.47), (40.95, 16.05, 49.47), (31.35, 16.05, 49.47), MEM, tint=130)
    for y in (20.9, 18.9):                                                     # two round openings on it, dark in the aerial of 2025, flush with it for the laser: a low ring with a grille
        with b.at(-28.7, y, 49.47) as o:
            o.revolve(Profile(.56, 0).to(.52, .10).to(.47, .10).to(.47, .03), "galvanized", n=(16, 0, 0), caps=False, lod=FINE); disc(o, .53, .035, 16, "shadow_void", FINE); disc(o, .52, .05, 8, "shadow_void", (1,))
            for k in range(5): h = np.sqrt(.47 ** 2 - (.18 * (k - 2)) ** 2); o.box(-h, h, .18 * (k - 2) - .012, .18 * (k - 2) + .012, .07, .09, "galvanized", skip="D", lod=FINE, bevel=0)


# ---------------------------------------------------------------------------------------------- between this house and the O. Wayne Rollins Research Center in the north
TAN = "cast_stone_tan"; C31, S31 = np.cos(np.radians(31)), np.sin(np.radians(31))      # walls of that house in its own model
def N31(u, v): """Its axes: u along its south sides to the east, v away from this house."""; return (u * C31 - v * S31, u * S31 + v * C31)
def meet(u): """Where a line of that frame meets the north wall of the east wing."""; return 30.356 - .30573 * u


def link(b, u0=44.65, u1=48.60, end=23.86):
    """Glazed link: sides, roof and the edges of its floors in the lidar, the same outline on the plan of a typical floor. Below it is the lobby between the houses, with a wall of glass and a flat canopy to the plaza."""
    low = 15.02, 15.72; bands = [low, *((z - .55, z + .12) for z in (19.85, 24.10, 28.35, 32.60)), (36.45, 37.45)]; gaps = [(a[1], c[0]) for a, c in zip(bands[:-1], bands[1:])]; G = "glass_window"; z = 37.10
    with b.at(rot=31) as r:
        for u, s in ((u1, 1), (u0, -1)):
            L = end - meet(u); X = np.linspace(0, L, 7 if s > 0 else 4)
            with r.at(u, meet(u) if s > 0 else end, rot=90 * s, use="lab") as p:   # not `gallery`: that one has the teal coat of the bridge over Clifton Road
                for k, (lo, hi) in enumerate(gaps):
                    with p.at(room=139 + 11 * k, floor=lo) as g: g.panes(X, [lo, hi], .06, G, under=False); g.quad((0, .06, lo), (L, .06, lo), (L, .06, hi), (0, .06, hi), G, lod=(1,))
                for lo, hi in bands:
                    if s > 0: p.box(0, L, -.03, .07, lo, hi, BAY, skip="BLR", lod=FINE, bevel=0, tint=PT)
                    p.quad((0, -.03, lo), (L, -.03, lo), (L, -.03, hi), (0, -.03, hi), BAY, lod=(1,) if s > 0 else MID, tint=PT)
                p.quad((0, 0, low[1]), (L, 0, low[1]), (L, 0, 36.45), (0, 0, 36.45), G, lod=FAR, tint=10)
                for lo, hi in bands if s > 0 else bands[-1:]: hi = min(hi, 37.13); p.quad((0, -.05, lo), (L, -.05, lo), (L, -.05, hi), (0, -.05, hi), BAY, lod=FAR, tint=PT)
                p.collide_quad((0, 0, 10.9), (L, 0, 10.9), (L, 0, 37.4), (0, 0, 37.4))
                lines(p, [((x, .06, low[1]), (x, .06, 36.45)) for x in X[1:-1]], (0, -1, 0), w=.07, off=.04, mat=FR, lod=MID); lines(p, [((0, .06, lo + .83), (L, .06, lo + .83)) for lo, _ in gaps], (0, -1, 0), w=.06, off=.035, mat=FR)
                if s < 0: continue
                with p.at(use="lobby", room=5, floor=FLOOR) as g: g.panes(X, [11.34, 13.55, low[0]], .06, G, under=False); g.quad((0, .06, 11.34), (L, .06, 11.34), (L, .06, low[0]), (0, .06, low[0]), G, lod=COARSE)
                p.box(0, L, -.10, .06, 10.9, 11.34, BASE, skip="BLRD", bevel=0, tint=GT); p.box(0, L, -.035, .06, 13.50, 13.60, FR, skip="BLR", lod=MID)
                for x in np.clip(X, .045, L - .045): p.box(x - .045, x + .045, -.04, .06, 11.34, low[0], FR, skip="BTD", lod=MID)
        r.quad((u0, meet(u0), z), (u1, meet(u1), z), (u1, end, z), (u0, end, z), "roof_membrane"); face(r, [(u0, end, 15.1), (u1, end, 15.1), (u1, end, 37.4), (u0, end, 37.4)], BAY, (0, 1, 0), lod=MID)
        face(r, [(u0 + .2, end - .004, 37.0), (u1 - .2, end - .004, 37.0), (u1 - .2, end - .004, 37.41), (u0 + .2, end - .004, 37.41)], BAY, (0, -1, 0), lod=MID, tint=PT)
        for x, y, s in ((u0 + .25, u0 - .035, 1), (u1 - .25, u1 + .035, -1)):  # kerbs of its roof
            face(r, [(x, meet(x), z), (x, end, z), (x, end, 37.45), (x, meet(x), 37.45)], BAY, (s, 0, 0), lod=MID, tint=PT); face(r, [(x, meet(x), 37.45), (x, end, 37.45), (y, end, 37.45), (y, meet(y), 37.45)], BAY, (0, 0, 1), lod=MID, tint=PT)
        c = 49.95, 19.40
        for h, s in ((15.31, 1), (15.17, -1)): face(r, [(u1, meet(u1), h), (c[0], meet(c[0]), h), (*c, h), (u1, c[1], h)], "glass_frosted", (0, 0, s), lod=MID)
        face(r, [(c[0], meet(c[0]), 15.15), (*c, 15.15), (*c, 15.33), (c[0], meet(c[0]), 15.33)], FR, (1, 0, 0), lod=MID); face(r, [(u1, c[1], 15.15), (*c, 15.15), (*c, 15.33), (u1, c[1], 15.33)], FR, (0, 1, 0), lod=MID)
        r.shadow(*prism_mesh(np.array([(u0, meet(u0)), (u1, meet(u1)), (u1, end), (u0, end)]), 15.1, 37.4))
    q = [(7.9, 32.9), (12.2, 32.9), E(41.9, 28.95), N31(u1, 23.92), N31(41.76, 23.92), N31(41.76, 31.6), N31(29.5, 31.6), N31(29.5, 24.35)]; b.poly(np.c_[np.array(q), np.full(len(q), 15.35)], "roof_membrane")      # roof of the laboratories in the court between the houses


def service(b):
    """One-storey strip in the north between the block behind the west wing and the neighbour: rooms and two goods lifts (ground plan), outline and heights in the lidar."""
    r = [N31(23.95, 31.0), N31(18.5, 31.0), N31(18.5, 35.7), (-8.0, 36.62), (-12.3, 36.6), (-18.6, 37.75), (-18.9, 34.5)]; z = 16.68
    w = b.walls(r, [15.75, 15.75, 15.75, z, 15.75, 15.75], None, W, closed=False, name="service", tint=122, shadow=False); w.band(15.55, Profile().by(.05).by(0, .22).to(-.3, .25).to(-.3, -.1), W, tint=120, sides=[w[i] for i in (0, 1, 2, 4, 5)])
    b.poly(np.c_[np.array(r + [(-12.2, 32.9), (7.9, 32.9)]), np.full(len(r) + 2, 15.46)], "roof_membrane"); b.quad((-12.3, 32.9, z), (-6.45, 32.9, z), (-6.45, 36.62, z), (-12.3, 36.6, z), "roof_membrane")
    for x, s in ((-12.3, -1), (-6.45, 1)): face(b, [(x, 32.9, 15.4), (x, 36.61, 15.4), (x, 36.61, z), (x, 32.9, z)], W, (s, 0, 0), tint=122)
    face(b, [(-8.0, 36.62, 15.4), (-6.45, 36.62, 15.4), (-6.45, 36.62, z), (-8.0, 36.62, z)], W, (0, 1, 0), tint=122)
    b.shadow(*prism_mesh(np.array([(-18.8, 34.4), (-12.2, 32.9), (2.0, 32.9), N31(18.5, 35.7), (-18.7, 37.8)]), 9.5, 15.7))
    # second loading place of the plan, on the side that looks along the lane: platform on the level of the ground floor, a metre above the yard, between two bumpers; its shutter and the louvre of the lift room beside it are guesses
    shutter(w[2], w[2].L / 2 + .35, 11.20, 3.66, 3.30); f = w[4]; f.put(Window(1.83, .92, Louver(.13), frame=.05, mat="metal_panel_dark", depth=.10, lod2=False), f.L * .40, 13.15)
    with w[2].on(w[2].L / 2 + .35, 0, lod=FINE) as p:
        for x in (-2.05, 2.05): p.box(x - .14, x + .14, -.12, 0, 10.42, 11.12, "sign_dark", skip="B", bevel=0)
    for f in w[:6]: f.zone(9.0, 10.62, "concrete_smooth", 112)


def shutter(f, u, z, w, h, slats=5):
    """Closed steel shutter in a wall, like those of the loading dock in the south."""
    f.put(Panel(w, h, "metal_panel_light", .22), u, z)
    with f.on(u, z) as p: lines(p, [((-w / 2, .22, h * k / slats), (w / 2, .22, h * k / slats)) for k in range(1, slats)], (0, -1, 0), w=.03)
