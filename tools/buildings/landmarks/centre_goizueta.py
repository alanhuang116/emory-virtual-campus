"""Goizueta Business School (1997) and Goizueta Foundation Center (2005), Emory nos. 1721 and 1722, OSM way/51304281 and way/65956875.

Frame: x runs east along the garden side, x = 0 lies in the arched passage, y goes north to the street, z = world height. Two wings round a sunken court on the east
side, one along the lawn on the west side, joined over the passage; every wing has the same section, drawn here in "d", metres into the building from the edge of its
lower roof. Plan and roofs from the 2018 lidar, facades of the garden side from eleven solved photographs (poses/goizueta.json): 2-6 cm in the court, 5-15 cm at the
towers, up to 40 cm along the foundation wing. Street sides from three aerials only: positions good to 0.3 m, the glazing follows the garden side.
Tops from the lidar and the photographs of 2024 and 2025: roofs(b) and tools/buildings/roofs/goizueta.json."""
import copy, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from kit import *

WH, PK, FR, GL, BR, ZN, CS, RB, BD, SV, SETT = "stucco_ivory", "cast_stone_rose", "paint_white", "glass_window", "bronze_brown", "roof_metal", "cast_stone_tan", "paint_black", "paint_grey", "shadow_void", "paver_cobble"
CW, PT = 6, 250                                                          # tints: the weathered stone of the court level, the light pink of the marble bands (photographs 008, 013, 050)
NY, EX = -10.55, 40.73                                                   # edge of the lower roof over the court: north wing, east wing
B, T = np.array([-10.02, -9.71]), np.array([11.08, -9.71])               # inner corners of the two towers beside the passage
EW, EE = np.array([.2921, .9564]), np.array([-.2898, .9571])             # from there the walls run back to the passage
F1, F1W = 9.10, 8.35                                                     # terrace of the school, floor of the foundation wing
TOP, SOF, ROOF = 27.95, 26.32, 27.44                                     # parapet of the towers, foot of the metal eave, flat roof
PINK, JOINT, SEAM = Profile(.014, 0).to(.014, .17), Profile(.004, 0).to(.004, .018), Profile(.004, -.013).to(.004, .183)
BANDS, JOINTS = (13.10, 18.02, 22.06, 26.12), (13.98, 18.88, 22.91)


# ------------------------------------------------------------------------------------------------ plan
def S(s, d): """South wing: s along the court from its east corner, d into the building."""; return np.array([40.73, -31.4]) + s * np.array([-.9561, -.2932]) + d * np.array([.2932, -.9561])
def D(t, d): """Foundation wing: t along the lawn from the pavilion to the north-east."""; return np.array([-54.55, -33.26]) + t * np.array([.8209, .5711]) + d * np.array([-.5711, .8209])


def court(d, x0=15.34, s1=11.99):
    """Line round the court at depth d: north wing, corner, east wing, corner, south wing."""
    e = max(d, .02); return [np.array(q, float) for q in ((x0, NY + d), (38.89 + .4142 * e, NY + d), (EX + d, -12.39 + .4142 * e), (EX + d, -31.4 - .3294 * e), (40.73 + .6083 * e, -31.4 - .8594 * e), S(s1, d))]


def found(d, t0=-1.5, x1=-14.67):
    """The same for the foundation wing: straight part, corner, short part up to the west tower."""
    k = [0, 4.65, 5.85, 7.3, 18.5, 20]; t, x = np.interp(d, k, [39.415, 39.10, 39.36, 39.67, 41.55, 41.80]), np.interp(d, k, [-22.19, -22.10, -22.14, -22.46, -24.33, -24.58]); y = -10.75 + d
    return [D(t0, d)] + ([D(39.415, 0)] if d == 0 else [D(t, d), np.array([x, y])]) + [np.array([x1, y])]


# ------------------------------------------------------------------------------------------------ glazing
def rect(q, y): return [(q[0], y, q[2]), (q[1], y, q[2]), (q[1], y, q[3]), (q[0], y, q[3])]


def plate(p, out, y, holes, back, mat, glass=None, lod=FINE):
    """Board in the plane y with rectangular holes whose sides run `back` deep, glass at their bottom."""
    p.poly(rect(out, y), mat, holes=[rect(q, y)[::-1] for q in holes], lod=lod)
    for q in holes:
        I, K = rect(q, y), rect(q, y + back)
        for k in range(4): j = (k + 1) % 4; p.quad(I[k], I[j], K[j], K[k], mat, lod=lod)
        if glass: p.panes(q[:2], q[2:], y + back, glass, lod=lod)


def lights(w, *rows, f=.05, m=.05):
    """Lights of a window w wide; rows = (from, to, number of equal lights)."""
    a = w / 2 - f; out = []
    for z0, z1, n in rows: c = (2 * a - (n - 1) * m) / n; out += [(-a + k * (c + m), -a + k * (c + m) + c, z0, z1) for k in range(n)]
    return out


class Lights(Window):
    """White aluminium window with any rectangular lights (x0, x1, z0, z1), from the middle and the sill. win: its width when it stands in a stepped recess of the
    width w, whose first step is `first` deep. flat: high above the ground the panes lie on a white board."""
    eased = False
    def __init__(self, w, h, q, *, back=.06, win=None, first=.12, flat=False, **kw): super().__init__(w, h, **kw); self.q, self.back, self.win, self.first, self.flat = [tuple(v) for v in q], back, win or w, first, flat
    def _cells(self): a = np.array(self.q); return [(a[:, 0].min(), a[:, 1].max())], [(a[:, 2].min(), a[:, 3].max())]
    def inset2(self): return min((self.win * self.h - sum((b - a) * (d - c) for a, b, c, d in self.q)) * .5 / (2 * (self.win + self.h)) + (self.w - self.win) / 2, .3 * min(self.w, self.h))
    def rows(self): return sorted({v[2:] for v in self.q})
    def groups(self):
        """Rows of lights run together: what one sees of them from afar."""
        out = []
        for z0, z1 in self.rows(): r = [v for v in self.q if v[2:] == (z0, z1)]; a, b = min(v[0] for v in r), max(v[1] for v in r); out.append((a, b, z0, z1, sum(v[1] - v[0] for v in r) / (b - a)))
        return out
    def fill(self, p, mat):
        y, a, H = self.depth, self.win / 2, self.h; self.step(p, mat, FINE); self.step(p, mat, (1,), .055); self.fine(p, y, a, H); p.quad(*rect((-a, a, 0, H), y + .055), self.mat, lod=(1,)); [p.quad(*rect(v, y), self.glass, lod=(1,)) for v in self.q]
        c = self.cell(2); c and p.quad(*rect(c, 0), self.glass, lod=FAR)
    def step(self, p, mat, l, more=0.0):
        a, e, y = self.w / 2, self.win / 2, self.first
        if a - e > .01:
            for s in (-1, 1): p.quad(*rect((*sorted((s * e, s * a)), 0, self.h), y), mat, lod=l); c = [(s * e, y, 0), (s * e, y, self.h), (s * e, self.depth + more, self.h), (s * e, self.depth + more, 0)]; p.quad(*(c if s > 0 else c[::-1]), mat, lod=l)
    def fine(self, p, y, a, H):
        if not self.flat: plate(p, (-a, a, 0, H), y, self.q, self.back, self.mat, self.glass); return
        p.quad(*rect((-a, a, 0, H), y), self.mat, lod=FINE); [p.panes(v[:2], v[2:], y - .010, self.glass, under=False) for v in self.q]
    def _paint_fill(self, p, l, y):
        a, H = self.win / 2, self.h
        if l == 2: i = self.inset2() * .8; p.quad(*rect((-self.w / 2 + i, self.w / 2 - i, .06, H - .06), y), self.glass, lod=(2,)); return
        p.quad(*rect((-a, a, 0, H), y), self.mat, lod=(1,))
        for x0, x1, z0, z1, k in self.groups():
            n = len([v for v in self.q if v[2:] == (z0, z1)]); c = [(x0 + (x1 - x0) * j / 2 + (.03 if j else 0), x0 + (x1 - x0) * (j + 1) / 2 - (0 if j else .03)) for j in (0, 1)] if n > 1 else [(x0, x1)]
            for u, v in c: i = (v - u) * (1 - k) / 2 - (.03 if n > 1 else 0); i = max(i, 0); p.quad(*rect((u + i, v - i, z0, z1), y - .045), self.glass, lod=(1,))


class Pair(Lights):
    """Doorway: white frame with a middle post and a glazed light over each leaf, two bronze leaves with glass, a bar across them at hand height."""
    foot = foot_edge = False
    def __init__(self, w, h, door=2.25, *, leaf=BR, button=False, reader=True, **kw): a = w / 2; self.door_h, self.leaf_mat, self.button, self.reader = door, leaf, button, reader; super().__init__(w, h, [(-a + .05, -.05, .25, door), (.05, a - .05, .25, door), (-a + .05, -.05, door + .2, h - .05), (.05, a - .05, door + .2, h - .05)], **{"use": "lobby", **kw})
    def fine(self, p, y, a, H):
        z, d = self.door_h, .10
        for x0, x1, skip in ((-a, -a + .05, "BLD"), (a - .05, a, "BRD"), (-.05, .05, "BD")): p.box(x0, x1, y, y + d, 0, H, FR, skip=skip, lod=FINE)
        for s in (-1, 1):
            x0, x1 = sorted((s * .05, s * (a - .05))); p.box(x0, x1, y + .002, y + d, z, z + .2, FR, skip="BLR", lod=FINE); p.box(x0, x1, y + .002, y + d, H - .05, H, FR, skip="BLRT", lod=FINE); p.panes((x0, x1), (z + .2, H - .05), y + .06, self.glass)
            u0, u1 = x0 + .006, x1 - .006; g = y + .035; p.frame(u0, u1, .012, z - .008, (.11, .11, .24, .11), g, g + .035, self.leaf_mat, lod=FINE); p.panes((u0 + .11, u1 - .11), (.252, z - .118), g + .035, self.glass)
            p.box(u0 + .11, u1 - .11, g - .012, g + .03, .98, 1.03, "aluminium", skip="BLR", lod=FINE); p.pipe([(s * .115, g, .80), (s * .115, g - .06, .80), (s * .115, g - .06, 1.22), (s * .115, g, 1.22)], .012, "aluminium", n=(5, 0, 0), caps=False, lod=FINE)
            for q in (.16, 1.05, z - .3): p.box(*sorted((s * (a - .05), s * (a - .07))), g - .014, g, q, q + .11, "aluminium", skip="B", lod=FINE)
        p.box(-a, a, y - .06, y + .1, 0, .012, "bronze_dark", skip="BDLR", lod=FINE); p.mark("door", 0, 0, 0, w=round(self.win - .1, 2), button=self.button, reader=self.reader, glass=True, h=self.h)


SILL = dict(h=.07, out=.035, ext=.05, mat=PK)
two = lambda w, z0, z1, f=.05: lights(w, (z0, z1, 2), f=f, m=.10)
high = lambda w, h, t: lights(w, (.06, t - .03, 2), (t + .03, h - .05, 4), f=.05, m=.055)     # four narrow lights over two
W3 = Lights(2.06, 2.25, high(1.52, 2.25, 1.14), win=1.52, depth=.33, sill=SILL, flat=True, use="office")
W2 = Lights(1.56, 3.43, two(1.56, .05, 3.38), depth=.30, sill=SILL, flat=True, use="classroom")
W1 = Lights(1.56, 3.72, two(1.56, .06, 3.66), depth=.30, use="classroom")
D1 = Pair(1.62, 3.72, depth=.30)
G3 = Lights(2.06, 2.25, high(1.52, 2.25, 1.14), win=1.52, depth=.33, flat=True, use="office")
N3 = Lights(1.17, 2.25, lights(.63, (.06, 1.11, 1), (1.17, 2.2, 2), m=.055), win=.63, depth=.33, flat=True, use="office")
G2 = Lights(1.56, 3.30, two(1.56, .05, 3.25), depth=.30, sill=SILL, flat=True, use="classroom")
N2 = Lights(.63, 3.30, lights(.63, (.05, 3.25, 1)), depth=.30, sill=SILL, flat=True, use="classroom")
G1 = Lights(1.62, 4.45, lights(1.62, (.06, 2.90, 2), (2.96, 4.40, 2), m=.09), depth=.32, use="lobby")
N1 = Lights(.63, 4.45, lights(.63, (.06, 2.90, 1), (2.96, 4.40, 1)), depth=.32, use="lobby")
DG = Pair(1.70, 4.45, 2.75, depth=.32, button=True)
V4, V3, V2, V1 = (Lights(1.56, h, high(1.56, h, t), depth=.22, flat=True, use=u) for h, t, u in ((2.20, 1.10, "office"), (2.25, 1.14, "office"), (2.73, 1.40, "classroom"), (3.84, 2.05, "classroom")))
V1S = Lights(1.56, 2.90, high(1.56, 2.90, 1.45), depth=.22, flat=True, use="classroom")
N4, NN3 = (Lights(.75, h, lights(.75, (.06, h / 2 - .03, 1), (h / 2 + .03, h - .05, 2)), depth=.22, sill=dict(h=.06, out=.02, ext=.03, mat=PK), flat=True, use="office") for h in (2.20, 2.25))


# ------------------------------------------------------------------------------------------------ small parts
def vary(f, op, z, us, uses=("library", "lobby", "library", "office")):
    """A row of windows with other rooms behind every second one; the photographs show hardly any lowered blinds."""
    for j in range(0, len(us), 2): o = copy.copy(op); o.use = uses[(j // 2 + int(z)) % len(uses)]; f.row(o, z, us[j:j + 2], rooms=2)


def facing_down(p, pts, mat, along=None, **kw):
    """A flat piece seen from below. along: direction on plan in which its boards run (the texture's u)."""
    q = np.asarray(pts, float); a = (np.roll(q[:, 1], -1) * q[:, 0] - np.roll(q[:, 0], -1) * q[:, 1]).sum(); q = q[::-1] if a > 0 else q; uv = None
    if along is not None: e = np.asarray(along, float) / np.hypot(*along); uv = np.c_[q[:, :2] @ e, q[:, :2] @ [-e[1], e[0]]]
    p.poly(q, mat, uv=uv, **kw)


def grid(b, line, ds, z, cross, w=.13, h=.12):
    """White beams under an eave with grey boards between them. line(d) = plan line at depth d, ds = depths of the beams along it from the fascia to the wall,
    cross = pairs of plan points for the beams across."""
    A, C = line(ds[0]), line(ds[-1])
    for k in range(len(A) - 1): facing_down(b, [(*A[k], z + h), (*A[k + 1], z + h), (*C[k + 1], z + h), (*C[k], z + h)], BD, along=A[k + 1] - A[k])
    for d in ds[1:-1]: b.bar([tuple(q) for q in line(d)], w, h, FR, under=True, z=z + h, lod=FINE)
    for P, Q in cross:
        v = np.asarray(Q, float) - P
        with b.at(P[0], P[1], z, rot=float(np.degrees(np.arctan2(v[1], v[0]))), lod=FINE) as p: p.box(0, float(np.hypot(*v)), -w / 2, w / 2, 0, h, FR, skip="TLR", bevel=0)


def edge_board(b, line, z):
    """The white board along the edge of a tiled eave for the middle and far stage: without it one looks into the eave from the air."""
    for A, C in zip(line[:-1], line[1:]): b.quad((*A, z + .08), (*C, z + .08), (*C, z + .29), (*A, z + .29), FR, lod=FAR)


def column(b, x, y, z0, z1, z2, r, neck, rot=0.0, base=.92, foot=.19, bmat="limestone_plain"):
    """Round white column on a square block, a thin pink disc on top and a thinner square post from there to the beams."""
    with b.at(x, y, z0, rot=rot) as p:
        p.box(-base / 2, base / 2, -base / 2, base / 2, -.06, foot, bmat, skip="D", lod=MID); H = z1 - z0; p.revolve(Profile(r, foot).to(r, H), WH, n=(18, 8, 4), caps=False)
        p.revolve(Profile(r + .035, H - .002).to(r + .035, H + .05).to(0, H + .05), PK, n=(12, 0, 0), caps=False, lod=FINE); p.revolve(Profile(r, H).to(0, H), WH, n=(0, 8, 0), caps=False, lod=COARSE)
        p.box(-neck / 2, neck / 2, -neck / 2, neck / 2, H, z2 - z0, WH, skip="TD", bevel=0, lod=MID); p.collide_box(-r * .9, r * .9, -r * .9, r * .9, 0, 2.6)


def lamp_double(p):
    """White wall lamp of the colonnade: a half cone hanging point down over one standing on its point."""
    p.box(-.06, .06, -.10, 0, .30, .40, FR, skip="B", lod=FINE)
    for z0, z1, r0, r1 in ((.40, .70, .02, .24), (.0, .30, .24, .02)):
        t = np.radians(np.linspace(180, 360, 8)); G = np.stack([np.stack([np.cos(t) * r, np.sin(t) * r, np.full(8, z)], 1) for r, z in ((r0, z0), (r1, z1))], 1); p.grid(G, FR, lod=FINE)
    p.poly([(np.cos(a) * .24, np.sin(a) * .24, .02) for a in np.radians(np.linspace(180, 360, 8))][::-1], "lamp_glow", lod=FINE); p.box(-.2, .2, -.2, 0, 0, .7, FR, skip="B", lod=(1,)); p.mark("light", 0, -.25, .35, light="wall")


def lamp_court(p):
    """Lamp of the court level: round plate, bent arm, a bronze cylinder with its mouth down."""
    p.disc(0, .0, .10, .075, .03, "bronze_dark"); p.pipe([(0, -.02, .10), (0, -.20, .16), (0, -.30, .12), (0, -.32, .04)], .013, "bronze_dark", n=(4, 0, 0), caps=False, lod=FINE)
    with p.at(0, -.32, -.20, lod=FINE) as q: q.revolve(Profile(.095, 0).to(.095, .22).to(.03, .25), "bronze_ochre", n=(8, 0, 0), caps=False); q.revolve(Profile(.09, .03).to(0, .03), "lamp_glow", n=(6, 0, 0), caps=False)
    p.mark("light", 0, -.35, -.25, light="wall")


def lamp_cone(p):
    """White floodlight beside the arches and in the passage: a flat wedge on a short arm, its mouth down (photographs 007, 008)."""
    p.box(-.035, .035, -.14, 0, .10, .17, FR, skip="B", lod=FINE); x, S0 = .19, [(-.12, .02), (-.46, .0), (-.46, .055), (-.12, .19)]; A, B_ = [[(s * x, *v) for v in S0] for s in (-1, 1)]
    p.poly(A, FR, lod=FINE); p.poly(B_[::-1], FR, lod=FINE); [p.quad(A[k], B_[k], B_[j], A[j], "lamp_glow" if k == 0 else FR, lod=FINE) for k, j in ((0, 1), (1, 2), (2, 3), (3, 0))]
    p.mark("light", 0, -.35, -.1, light="wall")


def joints(f, us, z0, z1, mat="stucco_taupe", w=.006, tint=128):
    """Thin upright joints of the plaster; far less visible than the level ones (photograph 008)."""
    with f.on() as p: [p.quad(*rect((u - w, u + w, z0, z1), -.004), mat, lod=FINE, tint=tint) for u in us]


STRIPS, RAILS = [], []


def pickets(b, path, h, z, spacing):
    """Thin round uprights of a railing, three sides each: at 14 mm nobody counts them."""
    q = np.asarray(path, float); q = np.c_[q, np.full(len(q), z)] if q.shape[1] == 2 else q; V, N = [], []
    for a, c in zip(q[:-1], q[1:]):
        k = max(1, int(np.hypot(*(c - a)[:2]) / spacing)); P = a + (c - a) * ((np.arange(k) + .5) / k)[:, None]; w = np.arctan2(c[1] - a[1], c[0] - a[0]) + np.radians([90, 210, 330]); e = np.c_[np.cos(w), np.sin(w)] * .009
        for i in range(3): A, C = e[i], e[(i + 1) % 3]; g = np.stack([np.c_[P[:, :2] + v, P[:, 2] + t] for v, t in ((A, .09), (C, .09), (C, h), (A, h))], 1); d = np.r_[(A + C) / np.hypot(*(A + C)), 0]; V.append(g); N.append(np.broadcast_to(d, g.shape))
    V, N = np.concatenate(V).reshape(-1, 3), np.concatenate(N).reshape(-1, 3); b.emit(V, (np.array([[0, 1, 2], [0, 2, 3]])[None] + np.arange(len(V) // 4)[:, None, None] * 4).reshape(-1, 3), N, V[:, [0, 2]], RB, lod=FINE)


def fence(b, path, **kw):
    """Railing; its rails are drawn once more, as bare lines, in the middle stage."""
    if kw.get("kind") == "pickets": pickets(b, path, kw["h"], kw.get("z", 0.0), kw["spacing"]); b.handrail(path, **{**kw, "spacing": 1e3})
    else: b.handrail(path, **kw)
    q = np.asarray(path, float); RAILS.append((np.c_[q, np.full(len(q), kw.get("z", 0.0))] if q.shape[1] == 2 else q, kw.get("h", .9), kw.get("kind") == "pickets"))


def middle_stage(b):
    """What the thrifty middle stage would lose although one sees it from 30 to 100 m: marble strips, railings, the paving of the court. To be called last."""
    with b.middle_only():
        for w, bands, sides, gaps in STRIPS:
            keep = w._bands, w.lines; w._bands, w.lines = [], []
            for z in bands: w.band(z, Profile(.03, 0).to(.03, .17), PK, sides=sides, gaps=gaps, lod=(1,), tol=(0, 0, 0), min_out=(0, 0, 0), tint=PT)
            w._draw_bands(); w._bands, w.lines = keep
        for q, h, two_ in RAILS:
            for A, C in zip(q[:-1], q[1:]):
                for z0, z1 in ((h - .03, h + .02), (.07, .11))[:1 + two_]: Q = [A + (0, 0, z0), C + (0, 0, z0), C + (0, 0, z1), A + (0, 0, z1)]; b.quad(*Q, RB, lod=(1,)); b.quad(*Q[::-1], RB, lod=(1,))
        b.poly([(*q, min(ramp(float(np.hypot(*(np.asarray(q) - OC)))), 4.25) + .02) for q in PLAZA], "paver_cobble_tan", lod=(1,), tint=70)


def groove(w, z, sides=None, gaps=(), h=.030, tint=20):
    """Level joint: a dark core between two flanks in half shade. The flanks keep the line whole at 20 m, where the core alone is thinner than a pixel and breaks up into dashes."""
    kw = dict(sides=sides, gaps=gaps, lod=FINE, tol=(0, 0, 0), min_out=(0, 0, 0)); w.band(z - .006, Profile(.004, 0).to(.004, h), "stucco_taupe", tint=tint, **kw); w.band(z - .006 + h / 2 - .005, Profile(.011, 0).to(.011, .010), SV, **kw)


def lines(w, bands=BANDS, js=JOINTS, sides=None, gaps=()):
    """The strips of pink marble that run through all facades and the shadow joint above each of them."""
    STRIPS.append((w, bands, sides, gaps))
    for z in bands: w.band(z, PINK, PK, sides=sides, gaps=gaps, lod=FINE, tol=(0, 0, 0), min_out=(0, 0, 0), tint=PT); w.band(z, SEAM, "stucco_taupe", sides=sides, gaps=gaps, lod=FINE, tol=(0, 0, 0), min_out=(0, 0, 0), tint=60)   # dark joint along both edges
    for z in js: groove(w, z, sides, gaps)


def room(b, pts, z0, z1, name, floor="paver_pale"):
    """Inside of an open loggia: its walls (points clockwise, the faces look inward), floor and ceiling."""
    w = b.walls([*pts, pts[0]], z1=z1, z0=z0 - .05, mat=WH, closed=False, name=name, shadow=False); facing_down(b, [(*q, z1) for q in pts], WH); b.poly([(*q, z0) for q in pts[::-1]], floor); b.collide([(*q, z0) for q in pts[::-1]], [[0, 1, 2], [0, 2, 3]]); return w


def offset_line(P, outs, ends):
    """An open wall line moved outward, every side by its own distance. ends: how its two ends are cut, None = square to the wall, or the direction of the cut."""
    P = [np.asarray(q, float) for q in P]; d = [(b - a) / np.hypot(*(b - a)) for a, b in zip(P[:-1], P[1:])]; n = [np.array([v[1], -v[0]]) for v in d]; hit = lambda p, u, q, v: p + u * (np.cross(q - p, v) / np.cross(u, v)); O = [P[0] + n[0] * outs[0] if ends[0] is None else hit(P[0] + n[0] * outs[0], d[0], P[0], np.asarray(ends[0], float))]
    for k in range(1, len(d)): O.append(hit(P[k - 1] + n[k - 1] * outs[k - 1], d[k - 1], P[k] + n[k] * outs[k], d[k]) if abs(np.cross(d[k - 1], d[k])) > 1e-3 else P[k] + n[k] * outs[k])
    return O + [P[-1] + n[-1] * outs[-1] if ends[1] is None else hit(P[-1] + n[-1] * outs[-1], d[-1], P[-1], np.asarray(ends[1], float))]


def zinc(b, P, outs, ends=(None, None), plates=(True, True)):
    """The big metal eave: dark smooth roll along its edge (with standing seams it looked like a row of teeth from the air), a shadow gap below, then a boarded underside falling back to the wall. Returns its outer line."""
    O = offset_line(P, outs, ends); I = offset_line(P, [o - .22 for o in outs], ends); b.sweep([tuple(q) for q in O], Profile(-.22, -.60).to(-.22, -.27).to(-.02, -.25).to(0, -.22).to(0, -.03).to(-.03, 0).to(-.12, .0), BD, z=27.5, caps=False, tol=(0, .02, .05), min_out=(0, 0, 0))
    for k in range(len(P) - 1): facing_down(b, [(*I[k], 26.9), (*I[k + 1], 26.9), (*P[k + 1], SOF - .02), (*P[k], SOF - .02)], ZN, along=np.asarray(P[k + 1]) - P[k], tint=150)
    for k, on in ((0, plates[0]), (-1, plates[1])):
        if on: q = [(*P[k], SOF - .02), (*I[k], 26.9), (*I[k], 27.23), (*O[k], 27.25), (*O[k], 27.5), (*P[k], 27.5)]; b.poly(q[::-1] if k else q, BD, tint=150)      # the cut ends look away from the eave
    return O


def flashing(b, path, tint):
    """Flat metal strip on top of the big eave, where the membrane ends."""
    b.sweep([tuple(q) for q in path], Profile(-.10, 0).to(-.18, .025).to(-.82, .0).to(-.84, -.07), "metal_panel_light", z=27.5, tint=tint, caps=False, tol=(0, .03, .1), min_out=(0, 0, 0))


def coping(b, path, lift=TOP):
    """Parapet of a tower: dark metal drip at the outer edge, white top 0.55 m wide, white inner face."""
    r = [tuple(q) for q in path]; b.sweep(r, Profile(0, 0).to(.025, 0).to(.025, .05).to(-.05, .055), "metal_panel_dark", z=lift, tol=(0, .02, .2), min_out=(0, 0, 0)); b.sweep(r, Profile(-.05, .055).to(-.55, .03).to(-.55, ROOF - lift - .02), FR, z=lift, tint=190, min_out=(0, 0, 0), tol=(0, 0, 0))


# ------------------------------------------------------------------------------------------------ the court of the school
NX = [16.72] + [20.2 + 3.5 * k for k in range(6)]                        # window axes: north wing (x), east wing (y), south wing (s)
EY = [-13.5 - 3.415 * k for k in range(6)]
SS = [10.6, 7.6, 4.17, .8]
COLS = [(18.45 + 3.5 * k, NY + 1.45, 0) for k in range(7)] + [(EX + 1.45, -11.79 - 3.415 * k, 0) for k in range(6)] + [(41.93, -32.28, -45)] + [(*S(s, 1.45), 17.05) for s in (2.45, 5.88, 9.31)]


def school_court(b):
    w = b.walls(court(4.6), z1=22.2, z0=F1 - .1, mat=WH, closed=False, name="court wall"); N, C, E, K, H = w; ax = {N: [x - 15.34 for x in NX], C: [C.L / 2 - 1.72, C.L / 2 + 1.72], E: [E.u_of(0, y) for y in EY], K: [K.L / 2], H: [H.u_of(*S(s, 4.6)) for s in SS[::-1]]}
    for f, us in ax.items():
        vary(f, W3, 19.73, us); vary(f, W2, 14.12, us)
        doors = {N: (0,), C: (0, 1), E: (), K: (0,), H: (3,)}[f]; f.row(W1, F1, us, rooms=2, use="lobby" if f in (C, K) else "library", swap={k: D1 for k in doors})
    lines(w, BANDS[:2], JOINTS[:2]); w.band(F1, FOOT, CS, min_out=(0, .03, .2), tint=CW + 60); joints(N, [x + 1.75 - 15.34 for x in NX[1:-1]] + [3.11], F1, 22.05); joints(E, [E.u_of(0, y - 1.7075) for y in EY[:-1]], F1, 22.05); joints(H, [H.u_of(*S(s, 4.6)) for s in (2.45, 5.88, 9.31)], F1, 22.05); joints(C, [C.L / 2], F1, 22.05)
    # ribbon of windows between the two roofs
    r = b.walls(court(3.85), z1=26.16, z0=23.0, mat=FR, closed=False, name="court ribbon", collide=False); rn, rc, re, rk, rh = r; v, h = 23.36, 2.56; R3 = lambda w, n: Lights(w, h, lights(w, (.10, 1.20, n), (1.27, 2.48, 2 * n), f=.04, m=.05), depth=.30, flat=True, use="office")
    big, one = R3(3.0, 3), lambda a: R3(a, 1); rn.row(big, v, [x - 15.34 for x in NX[1:]]); rn.put(R3(2.2, 2), 1.32, v); x1 = rn.L - .03; a = x1 - (37.7 + 1.5 + .5 - 15.34); rn.put(one(a), x1 - a / 2, v)
    a = (rc.L - 3.0 - 1.0) / 2 - .03; rc.put(big, rc.L / 2, v); [rc.put(one(a), u, v) for u in (.03 + a / 2, rc.L - .03 - a / 2)]
    ue = [re.u_of(0, y) for y in EY]; re.row(big, v, ue); a = ue[0] - 1.5 - .5 - .03; re.put(one(a), .03 + a / 2, v); rk.put(R3(rk.L - .5, 2), rk.L / 2, v)
    uh = [rh.u_of(*S(s, 3.85)) for s in SS[::-1]]; rh.row(R3(2.9, 3), v, uh[:3]); rh.put(R3(2.3, 2), rh.L - 1.45, v)
    for f, us in ((rn, [x - 1.75 - 15.34 for x in NX[1:]] + [rn.L - a - .3]), (re, [u + 1.7075 for u in ue[:-1]])):
        with f.on() as p: [p.quad(*rect((u - .012, u + .012, 23.3, 26.1), -.006), SV, lod=FINE) for u in us]
    # lower roof on its columns, and the roof above it
    k = court(3.85, 15.0, 12.34); r1 = b.roof(court(0, 15.0, 12.34) + k[::-1], z=22.325, pitch=11.94, gables=range(5, 12), tiles=dict(seg=2), name="court lower roof"); k = court(14.4); r2 = b.roof(court(3.05) + k[::-1], z=26.36, pitch=19.55, gables=range(5, 12), tiles=dict(seg=2), name="court upper roof")
    for d, z, x0, s1 in ((0, 22.05, 15.0, 12.34), (3.05, 26.10, 15.34, 11.99)): b.sweep([tuple(q) for q in court(d, x0, s1)], Profile(-.09, 0).to(0, 0).to(0, .20).to(-.05, .235).to(-.12, .235), FR, z=z, tol=(0, .02, .1), min_out=(0, 0, .2)); edge_board(b, court(d, x0, s1), z)
    for x in (15.0,): b.poly([(x, NY, 22.05), (x, NY, 22.32), (x, NY + 3.85, 23.13), (x, NY + 3.85, 22.05)][::-1], FR)
    q = [S(12.34, 0), S(12.34, 3.85)]; b.poly([(*q[0], 22.05), (*q[0], 22.32), (*q[1], 23.13), (*q[1], 22.05)], FR)
    # white grid under both eaves
    lim = lambda v: max(v / .4142, .08); line = lambda d: court(d, 15.34, 11.99); X = [18.45 + 3.5 * j / 3 for j in range(-2, 21)]; Y = [-11.79 - 3.415 * j / 3 for j in range(0, 18)]; Z = [2.45 + 3.43 * j / 3 for j in range(-2, 9)]; cc = lambda k, d: line(d)[k]
    cr = [((x, NY + max(.08, (x - 38.89) / .4142)), (x, NY + 4.6)) for x in X if x < 40.4] + [((EX + max(.08, (y + 12.39) / .4142, (-31.4 - y) / .3294), y), (EX + 4.6, y)) for y in Y if y > -32.4] + [(S(s, max(.08, -s / .3296)), S(s, 4.6)) for s in Z if s < 11.8]
    cr += [(cc(k, .08), cc(k, 4.6)) for k in (1, 2, 3, 4)] + [(cc(1, .08) * (1 - f) + cc(2, .08) * f, cc(1, 4.6) * (1 - f) + cc(2, 4.6) * f) for f in (1 / 3, 2 / 3)] + [((41.93, -32.28), (cc(3, 4.6) + cc(4, 4.6)) / 2)]; grid(b, line, (.06, 1.45, 4.6), 22.05, cr)
    cu = [((x, NY + max(3.12, (x - 38.89) / .4142)), (x, NY + 3.85)) for x in X if x < 40.2] + [((EX + 3.12, y), (EX + 3.85, y)) for y in Y if -32.3 < y < -11.0] + [(S(s, 3.12), S(s, 3.85)) for s in Z if s < 11.8] + [(cc(1, 3.1) * (1 - f) + cc(2, 3.1) * f, cc(1, 3.85) * (1 - f) + cc(2, 3.85) * f) for f in (0, .25, .5, .75, 1)]; grid(b, line, (3.1, 3.85), 26.10, cu, w=.2, h=.10)
    for x, y, a in COLS: column(b, x, y, F1, 18.90, 22.12, .36, .42, rot=a)
    # terrace, its edge and the railings between the feet of the columns
    rail = [np.array([15.6, NY + 1.2])] + [np.array([x, y]) for x, y, _ in COLS] + [S(11.7, 1.2)]
    for i, (P, Q) in enumerate(zip(rail[:-1], rail[1:])):
        v = (Q - P) / np.hypot(*(Q - P)); a = P + v * (.47 if i else 0); c = Q - v * (.47 if i < len(rail) - 2 else 0); L = float(np.hypot(*(c - a))); fence(b, [tuple(a), tuple(c)], h=1.05, kind="pickets", spacing=.125, posts=[.05, L - .05], mat=RB, z=F1, collide=True)
        for f in (.28, .72): m = a + (c - a) * f; n = np.array([-v[1], v[0]]); b.pipe([(*m, F1 + .72), (*(m + n * .34 + v * .05), F1)], .011, RB, n=(4, 0, 0), caps=False, lod=FINE)
    return r1, r2


def court_level(b):
    """The storey below the terrace: smooth stone with dark grooves, a window or door in every bay."""
    P = [np.array([5.45, NY + .9])] + court(.9)[1:-1] + [S(16.45, .9)]; w = b.walls(P, z1=8.98, z0=3.75, mat=CS, closed=False, name="court level", tint=CW); N, C, E, K, H = w; v = 4.27
    foot = lambda p: p.box(-.75, .75, .004, .36, -.03, .055, CS, skip="BDLR", lod=MID, bevel=0, tint=CW + 60)          # stone sill across the foot of every bay: the ground must not show in the recess
    win = Lights(1.50, 3.42, lights(1.50, (.06, 2.37, 2), (2.43, 3.37, 2), m=.08), depth=.35, use="lobby", extra=foot); dr = Pair(1.50, 3.42, 2.37, depth=.35, extra=foot)
    un = [x - 5.45 for x in NX]; N.row(win, v, un, swap={0: dr, 6: dr}); C.put(win, C.L / 2, v); E.row(win, v, [E.u_of(0, y) for y in EY], swap={0: dr}); H.row(win, v, [H.u_of(*S(s, .9)) for s in SS[::-1]], swap={3: dr})
    for z in (5.10, 5.97, 6.85, 7.72): groove(w, z, h=.034, tint=0)
    b.sweep([tuple(q) for q in P], Profile(0, 0).to(.09, 0).to(.09, .12).to(-.2, .12), CS, z=8.986, tol=(0, .02, .1), min_out=(0, 0, 0), tint=CW + 40)
    lamps = [(N, x - 5.45) for x in [18.45 + 3.5 * k for k in range(6)]] + [(E, E.u_of(0, y - 1.7075)) for y in EY[:-1]] + [(H, H.u_of(*S(s, .9))) for s in (2.45, 5.88, 9.31)] + [(C, C.L / 2 - 1.3), (C, C.L / 2 + 1.3)]
    for f, u in lamps:
        with f.on(u, 7.02) as p: lamp_court(p)
        joints(f, [u], v, 8.98, CS, .008, CW + 90) if f is not C else None
    with E.on(E.u_of(0, -21.9), 8.22) as p: p.letters("JENKINS COURTYARD", .20, "bronze_dark")
    ring = [np.array([5.45, NY + .8])] + court(.8)[1:-1] + [S(16.25, .8), S(12.0, .8), S(12.0, 4.6)] + court(4.6)[1:-1][::-1] + [np.array([15.34, NY + 4.6]), np.array([15.34, NY + .8 + .06]), np.array([11.08, NY + .86]), T + EE * 8.7, np.array([5.45, -1.38])]; b.terrace(ring, F1, "paver_pale", wall_mat=CS, below=.05, coping=False); return w


# ------------------------------------------------------------------------------------------------ the towers beside the passage
def loggia(b, pts, z0, z1, name, holes, floor="paver_pale"):
    """Room behind the arches. holes: (index of the wall, plan point of its middle, opening)."""
    a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])); q = pts if a < 0 else pts[::-1]; w = room(b, q, z0, z1, name, floor)
    for P, op in holes: f = min(w, key=lambda f: abs((np.asarray(P) - f.a) @ f.out)); f.put(op, f.u_of(*P), z0)
    return w


FOOT = Profile(.02, 0).to(.02, .24).to(0, .26)                            # stone course at the foot of every plaster wall


def clad(f, u, w, depth, z0):
    """Slabs of pink marble on both cheeks of an arch, two above each other, 2.35 m high; their edges show in the wall (photographs 008, 010, 048)."""
    with f.on(u, z0) as p:
        for s in (-1, 1):
            a, c = sorted((s * w / 2, s * (w / 2 - .025))); k = ("L" if s < 0 else "R") + "D"; [p.box(a, c, -.004, depth, z, z + 1.17, "marble_peach", skip=k + ("" if z else "T"), lod=FINE, tint=0) for z in (0, 1.18)]


def guide(f, u, z):
    """Small panel with a dark head beside an entrance."""
    with f.on(u, z) as p: p.box(-.31, .31, -.03, 0, 0, .86, "stucco_cream", skip="B", lod=MID); p.box(-.31, .31, -.035, 0, .88, 1.0, "sign_dark", skip="B", lod=FINE); [p.box(-.24, .02 + .05 * (k % 3), -.032, -.03, q, q + .018, "sign_dark", skip="B", lod=FINE) for k, q in enumerate(np.arange(.12, .78, .085))]


def stone_foot(b, w, sides, path):
    """Foot of a tower beside the sunken court (photograph 013): the stone of the court level with its grooves and cap, and a low plinth on the cap."""
    for f in sides: f.zone(0, 8.98, CS, CW)
    for z in (5.10, 5.97, 6.85, 7.72): w.band(z, Profile(.004, 0).to(.004, .022), SV, sides=list(sides), min_out=(0, 9, 9), tol=(0, 0, 0))
    b.sweep([tuple(q) for q in path], Profile(0, 0).to(.09, 0).to(.09, .112).to(0, .112), CS, z=8.98, tol=(0, .02, .1), min_out=(0, 0, 0), tint=CW + 40); w.band(9.092, Profile(.045, 0).to(.045, .20).to(0, .23), CS, sides=[sides[0]], min_out=(0, .04, .2), tint=CW + 60)


def school_tower(b, at, w, sides, name, far):
    side, front, diag = sides; e = np.array([.2898, .9571]); m = np.array([-e[1], e[0]]); G = lambda u, i=0.0: at(4.26 + e[0] * u + m[0] * i, .84 + e[1] * u + m[1] * i); U = lambda f, P: f.u_of(*P)
    port, arch, colo = (lambda k: Void(1.8, 3.95, depth=k)), (lambda k: Void(2.42, 12.45, shape="round", depth=k)), (lambda k: Void(2.2, 12.45, shape="round", depth=k))
    front.put(port(.91), U(front, at(2.16, .84)), F1); diag.put(arch(.95), U(diag, G(2.63)), F1); side.put(colo(.74), U(side, at(0, 3.17)), F1); clad(diag, U(diag, G(2.63)), 2.42, .962, F1); clad(side, U(side, at(0, 3.17)), 2.2, .752, F1); far or guide(diag, U(diag, G(.62)), 10.15)
    pts = [G(3.85, .95), at(.74, 4.80), at(.74, 1.75), G(.6625, .95)]; r = loggia(b, pts, F1, 21.9, name + " loggia", [(at(2.16, 1.75), port(.012)), (G(2.63, .95), arch(.012)), (at(.74, 3.17), colo(.012))]); back = min(r, key=lambda f: abs((at(2, 4.80) - f.a) @ f.out))
    lines(r, BANDS[:2], JOINTS[:2]); n = back.recess(Void(1.55, 3.5, depth=.28, passage=False), U(back, at(3.55, 4.8)), F1); n.put(Door(1.25, 2.95, leaves=2, leaf=Leaf("p", (), handle="lever", kick=.0, stile=.03), mat=FR, depth=.03, frame=.05, reader=False), n.L / 2, F1)
    sq = Lights(.62, 1.10, lights(.62, (.05, 1.05, 1)), depth=.15, sill=dict(h=.05, out=.03, ext=.05, mat=PK), use="stair"); [back.put(sq, U(back, at(3.45, 4.8)), z) for z in (14.95, 19.85)]
    with diag.on(U(diag, G(4.60)), 12.45) as p: lamp_cone(p)
    j = [U(diag, G(u)) for u in (1.0, 4.34)]; joints(diag, j, F1, SOF); joints(front, [U(front, at(4.26 - .5, .84)), U(front, at(.55, .84))], F1, TOP)
    # stair windows
    s1, s2, s3 = (Lights(3.18, 6.45, lights(3.18, (.06, 1.95, 4), (2.02, 4.20, 4), (4.27, 6.38, 4), m=.07), depth=.22, flat=True, use="stair"), Lights(1.42, 4.20, lights(1.42, (.06, 2.06, 2), (2.13, 4.14, 2), m=.06), depth=.22, flat=True, use="stair"), Lights(1.42, 4.09, lights(1.42, (.06, 2.00, 2), (2.07, 4.03, 2), m=.06), depth=.22, use="stair"))
    if not far: diag.put(s1, U(diag, G(8.59)), 19.71); diag.put(s2, U(diag, G(8.58)), 14.83); diag.put(s3, U(diag, G(8.58)), 10.06)
    with diag.on(U(diag, G(5.88)), 11.05) as p:
        p.box(-1.075, 1.075, -.03, 0, -.45, .45, FR, skip="B", lod=MID)
        for t, h, z in (("ROBERTO C.", .10, .24), ("GOIZUETA", .30, -.12), ("BUSINESS SCHOOL", .10, -.32)): p.letters(t, h, "sign_dark", z=z, y=-.034, width={"GOIZUETA": 1.75}.get(t, 1.15))
    return r


def garden(b):
    """Front of the passage with the walls that lead to it, the west tower and the east tower."""
    P = [(-14.67, 8.3), (-14.67, -9.71), B, B + .55 * EW, (-6.62, 1.42), (7.71, 1.42), T + .55 * EE, T, (15.34, -9.71), (15.34, 4.3)]
    w = b.walls(P, z1=[TOP, TOP, TOP, SOF, SOF, SOF, TOP, TOP, TOP], mat=WH, closed=False, name="towers"); W, wf, w0, wd, M, ed, e0, ef, E = w; at = lambda a, d: np.array([15.34 - a, NY + d]); U = lambda f, P: f.u_of(*P)
    lines(w, sides=[W, wf, w0, wd, M, ed, e0, ef, E]); school_tower(b, at, w, (E, ef, ed), "east tower", False); stone_foot(b, w, (ef, E), [(11.08, -9.71), (15.34, -9.71), (15.34, -9.2)])
    # west tower: portal, arches and the entrance behind them
    G = lambda u, i=0.0: B + EW * u + np.array([-EW[1], EW[0]]) * i; port, arch, colo = (lambda k: Void(2.38, 4.70, depth=k)), (lambda k: Void(2.26, 9.20, shape="round", depth=k)), (lambda k: Void(2.2, 9.20, shape="round", depth=k)); yb = -5.90
    wf.put(port(.91), U(wf, (-12.32, -9.71)), F1W); wd.put(arch(.945), U(wd, G(2.55)), F1W); W.put(colo(.74), U(W, (-14.67, -7.36)), F1W); r = loggia(b, [np.array([-13.93, yb]), G(3.70, .945), G(.6625, .945), np.array([-13.93, -8.8])], F1W, 17.9, "west tower loggia", [((-12.32, -8.8), port(.012)), (G(2.55, .945), arch(.012)), ((-13.93, -7.36), colo(.012))]); back = r[0]
    back.put(DG, U(back, (-10.95, yb)), F1W); lines(r, BANDS[:1], JOINTS[:1])
    for u, z, h in ((6.42, 23.9, V4), (6.42, 19.73, V3), (6.42, 14.82, V2), (6.42, 8.98, V1), (9.83, 8.98, V1)): wd.put(h, U(wd, G(u)), z)
    wd.put(N4, U(wd, G(2.61)), 23.9); wd.put(NN3, U(wd, G(2.61)), 19.73); [W.put(o, U(W, (0, -7.8)), z) for o, z in ((N4, 23.9), (NN3, 19.73))]
    for u, z in ((1.0, 12.25),):
        with wd.on(U(wd, G(u)), z) as p: lamp_cone(p)
    guide(wd, U(wd, G(4.42)), 9.3); clad(wd, U(wd, G(2.55)), 2.26, .957, F1W); clad(W, U(W, (-14.67, -7.36)), 2.2, .752, F1W); [f.zone(0, F1W, CS, CW + 60) for f in (wf, wd, W)]; w.band(F1W - .9, Profile(.02, 0).to(.02, .9).to(0, .92), CS, sides=[wd], min_out=(0, .03, .2), tint=CW + 60); w.band(F1, FOOT, CS, sides=[ed], min_out=(0, .03, .2), tint=CW + 60)
    with wd.on(U(wd, G(4.8)), 12.45) as p: p.camera("bullet")
    joints(wd, [U(wd, G(u)) for u in (4.55, 7.7)], F1W, SOF); joints(wf, [U(wf, (-14.67 + u, 0)) for u in (.55, 4.0)], F1W, TOP)
    # passage: five tall windows over the arch
    five = Lights(1.58, 6.40, lights(1.58, (.06, 3.10, 2), (3.17, 6.34, 2), m=.07), depth=.25, flat=True, use="lobby")
    for x in (-4.55, -2.0, .54, 3.09, 5.64): M.put(five, U(M, (x, 1.42)), 19.83)
    M.put(Void(11.73, 11.26, shape="segment", rise=1.57, depth=.7), U(M, (.545, 1.42)), 6.40)
    zinc(b, [B + .55 * EW, (-6.62, 1.42), (7.71, 1.42), T + .55 * EE], [3.55, 4.1, 3.55]); return w


def passage(b):
    """The vaulted way through to the street, and the arched wall at its far end."""
    x0, x1, y0, y1, zs, zc = -5.44, 6.53, 2.12, 9.0, 16.09, 17.70; w = b.walls([(x1, y1), (x1, y0), (x0, y0), (x0, y1)], z1=zs, mat=WH, closed=False, name="passage", shadow=False); E, _, W = w; _.skip = True; _.run.collide = True
    W.zone(0, 9.36, CS, CW + 40); E.zone(0, 9.36, CS, CW + 40); t = np.linspace(0, 1, 15); r = zc - zs; half = (x1 - x0) / 2; R = (half * half + r * r) / (2 * r); a0 = np.arcsin(half / R); A = -a0 + 2 * a0 * t; X, Z = (x0 + x1) / 2 + R * np.sin(A), zc - R + R * np.cos(A)
    b.grid(np.stack([np.stack([X[::-1], np.full(15, y), Z[::-1]], 1) for y in (y0, y1)], 1), WH)
    n = b.walls([(x0, y1), (x1, y1)], z1=17.75, mat=WH, closed=False, name="passage end", shadow=False)[0]; n.put(Void(7.05, 11.26, shape="segment", rise=2.51, depth=.9), n.u_of(.66, y1), 6.40)
    for x, h, c in ((.545, 5.865, (1.417, 2.12, 16.05)), (.66, 3.525, (8.997, 9.9, 15.1))):          # pale marble on the cheeks of both arches (photograph 007)
        for s in (-1, 1): p0, p1 = sorted((x + s * h, x + s * (h - .025))); b.box(p0, p1, c[0], c[1], 7.2, c[2], PK, skip=("L" if s < 0 else "R") + "DT", lod=MID, tint=PT); [b.quad(*[(x + s * (h - .027), y_, z_) for y_, z_ in ((c[0], z), (c[1], z), (c[1], z + .012), (c[0], z + .012))][::1 if s > 0 else -1], "stucco_taupe", lod=FINE) for z in np.arange(8.9, c[2] - .5, 1.22)]
    for f, u, z in ((W, 2.2, 12.6), (W, 5.6, 12.6), (E, 2.2, 12.6), (E, 5.6, 12.6)):
        with f.on(u, z) as p: lamp_cone(p)
    for y in (3.6, 6.4): W.put(V1, W.u_of(x0, y), 8.98)
    for z in BANDS[:1]: w.band(z, PINK, PK, sides=[E, W], min_out=(0, 9, 9), tol=(0, 0, 0))
    # paving: grey setts between two light bands, level with the forecourt in the south and with the pavement in the north
    h = lambda x, y: 7.73 + (y - .95) / 10.8 * (-.235 + .027 * x)
    for a, c, l, m, k in ((.95, 1.42, -5.31, 6.40, 0), (1.42, 2.12, -5.31, 6.40, 1), (2.12, 5.5, x0, x1, 1), (5.5, 9.0, x0, x1, 1), (9.0, 9.9, -2.86, 4.18, 1), (9.9, 11.3, -3.24, 4.55, 1), (11.3, 11.75, -3.24, 4.55, 0)):
        q = [(l, a), (m, a), (m, c), (l, c)]; P = [(*v, h(*v)) for v in q]; b.poly(P, SETT if k else LS, uv=np.array(q) if k else None); b.collide_quad(*P)
    for y in (.95, 11.75): l, m = (-5.31, 6.40) if y < 5 else (-3.24, 4.55); q = [(l, y, h(l, y) - .15), (m, y, h(m, y) - .15), (m, y, h(m, y)), (l, y, h(l, y))]; b.quad(*(q if y < 5 else [q[1], q[0], q[3], q[2]]), LS)


# ------------------------------------------------------------------------------------------------ the foundation wing
MX = [34.57 - 3.43 * (9 - m) for m in range(-1, 10)]                     # window axes along the lawn, m = -1 ... 9
CT = [36.285 - 3.43 * (10 - k) for k in range(11)] + [39.9]              # columns 0 ... 11
F12, F13 = -19.6, -16.3                                                  # the last two columns, x


def foundation(b):
    w = b.walls(found(4.65), z1=22.98, mat=WH, closed=False, name="foundation wall"); m, c, n = w; um = [t + 1.5 for t in MX]; un = lambda x: x - n.a[0]; nar, reg, last = -21.0, -18.0, -15.25; two_ = c.L / 2
    vary(m, G3, 19.73, um); m.put(N3, 37.63 + 1.5, 19.73); c.put(G3, two_, 19.73); n.put(N3, un(nar), 19.73); n.put(G3, un(reg), 19.73)
    big = Lights(2.60, 3.45, lights(2.60, (.05, 3.40, 1)), depth=.20, use="lobby"); vary(m, G2, 14.30, um[:2]); vary(m, G2, 14.30, um[3:]); m.put(big, um[2] - .1, 14.15); m.put(N2, 37.63 + 1.5, 14.30); c.put(G2, two_, 14.30); n.put(N2, un(nar), 14.30); n.put(G2, un(reg), 14.30)
    m.row(G1, F1W, um, rooms=2, swap={0: DG, 9: DG}, skip=(2,)); m.put(N1, 37.63 + 1.5, F1W); c.put(DG, two_, F1W); n.put(N1, un(nar), F1W); n.put(G1, un(reg), F1W); n.put(N1, un(last), F1W)
    k = m.recess(Void(2.20, 4.0, depth=.9, passage=False), um[2], F1W, mat="stucco_grey"); k.put(Door(1.7, 2.6, leaves=2, leaf=Leaf("g", (), kick=.24), transom=.35, mat=BR, depth=.06, use="lobby"), k.L / 2, F1W)
    lines(w, BANDS[:3], JOINTS[:2]); w.band(F1W, Profile(.02, -.4).to(.02, .24).to(.0, .27), CS, min_out=(0, .3, .6), tint=CW + 60); piers = [t + 1.5 for t in CT[1:11]]; joints(m, piers, F1W + .27, 18.1); joints(m, piers, 19.8, 22.98); joints(c, [.02, c.L - .02], 19.8, 22.98); joints(n, [un(F12), un(F13)], 19.8, 22.98); joints(n, [un(F12), un(F13)], F1W + .27, 18.1)
    for u in piers[1:]:
        with m.on(u, 11.95) as p: lamp_double(p)
    with n.on(un(F13), 11.95) as p: lamp_double(p)
    with m.on(41.15 - .75, 9.75) as p: p.box(-.24, .24, -.03, 0, 0, .72, CS, skip="B", lod=MID); p.box(-.24, .24, -.035, 0, .74, .82, "sign_dark", skip="B", lod=FINE)
    # colonnade: floor, columns, lower roof with its grid
    b.terrace([*found(.95), *found(4.65)[::-1]], F1W, "paver_pale", wall_mat=CS, below=.5, coping=False); R = 34.82
    for x, y, a in [(*D(t, 1.7), R) for t in CT[:11]] + [(*D(39.9, 1.7), R / 2), (F12, -10.75 + 1.7, 0), (F13, -10.75 + 1.7, 0)]: column(b, x, y, F1W, 17.72, 18.17, .375, .42, rot=a, base=1.08, foot=.27)
    E = found(0, -1.9, -14.2); b.roof(E + found(4.65, -1.9, -14.2)[::-1], z=18.41, pitch=14.0, gables=range(2, 7), tiles=dict(seg=2), name="foundation lower roof"); b.sweep([tuple(q) for q in E], Profile(-.09, 0).to(0, 0).to(0, .20).to(-.05, .235).to(-.12, .235), FR, z=18.10, tol=(0, .02, .1), min_out=(0, 0, .2)); edge_board(b, E, 18.10)
    P, Q = D(-1.9, 0), D(-1.9, 4.65); b.poly([(*P, 18.1), (*P, 18.4), (*Q, 19.55), (*Q, 18.1)][::1], FR)
    corner, L4, R4 = D(39.415, 0), found(4.65)[1], found(4.65)[2]; mix = lambda d: [D(-1.45, d), corner + (L4 - corner) * d / 4.65, corner + (R4 - corner) * d / 4.65, np.array([-14.70, -10.75 + d])]
    cr = [(D(t, .08), D(t, 4.65)) for t in np.arange(CT[0] - 3.43, 39.0, 3.43 / 3) if t > -1.3] + [((x, -10.67), (x, -6.10)) for x in np.arange(F12 - 1.1 * 2, -14.8, 1.1)] + [(corner, L4), (corner, R4)] + [(D(39.9, 1.7), (L4 + R4) / 2)]; grid(b, mix, (.06, 1.7, 4.65), 18.10, cr)
    # terrace above, its railing, the ribbon of windows set back behind it and the upper roof
    b.sweep([tuple(q) for q in found(4.65)], Profile(0, 0).to(.03, 0).to(.03, .07).to(-.30, .08).to(-.30, -.10), PK, z=22.98, tol=(0, .02, .1), min_out=(0, 0, .3)); b.poly([(*q, 22.93) for q in found(4.90) + found(7.4)[::-1]], "paver_pale"); q = found(4.85); q[0] = D(-1.4, 4.85); q[-1] = q[-1] + [-.1, 0]
    fence(b, [tuple(v) for v in q], h=1.02, kind="pickets", spacing=.145, post=1.715, mat=RB, z=23.05)
    for A, C in zip(q[:-1], q[1:]):
        v = (C - A) / np.hypot(*(C - A)); nn = np.array([-v[1], v[0]])
        for u in np.arange(.9, np.hypot(*(C - A)) - .3, 1.715): m0 = A + v * u; b.pipe([(*m0, 23.75), (*(m0 + nn * .32), 22.95)], .011, RB, n=(4, 0, 0), caps=False, lod=FINE)
    r = b.walls(found(7.3), z1=26.22, z0=22.9, mat=FR, closed=False, name="foundation ribbon", collide=False); rm, rc, rn = r; v, h = 22.98, 2.94; R3 = lambda w, k, g=2: Lights(w, h, lights(w, (.08, 1.76, k), (1.84, h - .08, g * k), f=.04, m=.05), depth=.34, flat=True, use="office"); big3 = R3(3.0, 3)
    rm.row(big3, v, [t + 1.5 for t in MX]); a, c0 = 36.285 + 1.5 + .22, rm.L - .25; rm.put(R3(c0 - a, 2, 2), (a + c0) / 2, v); rc.put(R3(rc.L - .5, 3), rc.L / 2, v); x0 = rn.a[0]; [rn.put(R3(x1 - x_, k), (x_ + x1) / 2 - x0, v) for x_, x1, k in ((x0 + .25, F12 - .22, 3), (F12 + .22, F13 - .22, 3), (F13 + .22, -14.95, 1))]
    E = found(5.85); b.roof(E + found(18.5)[::-1], z=26.41, pitch=18.4, gables=range(3, 8), tiles=dict(seg=2), name="foundation upper roof"); b.sweep([tuple(q) for q in E], Profile(-.09, 0).to(0, 0).to(0, .20).to(-.05, .235).to(-.12, .235), FR, z=26.15, tol=(0, .02, .1), min_out=(0, 0, .2)); edge_board(b, E, 26.15); P5, Q5 = found(5.93), found(7.3)
    cu = [(D(t, 5.93), D(t, 7.3)) for t in np.arange(CT[0] - 3.43, 39.2, 3.43 / 3) if t > -1.3] + [((x, -4.82), (x, -3.45)) for x in np.arange(F12 - 1.1 * 2, -14.8, 1.1)] + [(P5[1] * (1 - f) + P5[2] * f, Q5[1] * (1 - f) + Q5[2] * f) for f in (0, 1 / 3, 2 / 3, 1)]; grid(b, found, (5.91, 7.3), 26.15, cu, w=.2, h=.10)


def pavilion(b, w, front, blk, side):
    """Plain block at the south-west end of the foundation wing: a loggia at its corner like those of the towers, single windows on four floors."""
    U = lambda f, P: f.u_of(*P); port, arch = (lambda k: Void(1.6, 4.65, depth=k)), (lambda k: Void(2.40, 9.15, shape="round", depth=k)); blk.put(port(.90), U(blk, D(-3.25, .35)), F1W); side.put(arch(.74), U(side, D(-1.5, 3.0)), F1W); clad(side, U(side, D(-1.5, 3.0)), 2.40, .752, F1W)
    r = loggia(b, [D(-5.0, 4.65), D(-2.24, 4.65), D(-2.24, 1.25), D(-5.0, 1.25)], F1W, 17.9, "pavilion loggia", [(D(-3.25, 1.25), port(.012)), (D(-2.24, 3.0), arch(.012))]); back = min(r, key=lambda f: abs((D(-3, 4.65) - f.a) @ f.out)); back.put(DG, U(back, D(-3.6, 4.65)), F1W); lines(r, BANDS[:1], JOINTS[:1])
    s4, s3, s2, s1 = (Lights(1.60, h, lights(1.02, (.06, h * .5 - .03, 2), (h * .5 + .03, h - .05, 2), m=.055), win=1.02, depth=.30, flat=True, use=u) for h, u in ((2.20, "office"), (2.25, "office"), (3.30, "classroom"), (3.84, "classroom")))
    for t in (-6.5, -9.93, -13.36, -16.79): [front.put(o, U(front, D(t, .35)), z) for o, z in ((s4, 23.9), (s3, 19.73), (s2, 14.30), (s1, 8.98))]
    [side.put(o, U(side, D(-1.5, 2.65)), z) for o, z in ((s4, 23.9), (s3, 19.73))]; joints(front, [U(front, D(t + 1.715, .35)) for t in (-9.93, -13.36, -16.79)], 8.3, SOF); joints(blk, [U(blk, D(t, .35)) for t in (-2.05, -4.95)], F1W, TOP)


# ------------------------------------------------------------------------------------------------ the street side
RND = [np.array([56.5, 5.4]) + 5.95 * np.array([np.cos(t), np.sin(t)]) for t in np.radians(np.linspace(0, 90, 6))]
ST = [S(11.99, 4.6), S(11.99, .7), np.array([25.4, -36.84]), np.array([25.4, -37.39]), np.array([25.4, -58.94]), np.array([62.5, -47.53]), np.array([62.5, RND[0][1]]), *RND[1:-1], np.array([RND[-1][0], 11.3]), np.array([-29.32, 11.3]), np.array([-88.14, -30.23]), np.array([-70.12, -43.66]), D(-5.5, .35), D(-1.5, .35), D(-1.5, 19)]


def street(b):
    n = len(ST) - 1; tops = [SOF] * n; tops[0:3] = [TOP] * 3; tops[-2:] = [TOP] * 2; w = b.walls(ST, z1=tops, mat=WH, closed=False, name="street"); sd, sf, sc, sw, so, ea = w[0], w[1], w[2], w[3], w[4], w[5]; rnd = [w[k] for k in range(6, 11)]; no, nw, we, fr, blk, side = w[11], w[12], w[13], w[14], w[15], w[16]
    lines(w); w.zone(0, 9.36, CS, CW + 60); w.zone(0, 8.30, "granite"); at = lambda a, d: S(11.99 + a, d - .14); school_tower(b, at, w, (sd, sf, _Join(sc, sw)), "south tower", True); stone_foot(b, w, (sf, sc), [S(11.99, 1.3), S(11.99, .7), (25.4, -36.84), (25.4, -37.39)]); U = lambda f, P: f.u_of(*P); four = ((V4, 23.9), (V3, 19.73), (V2, 14.82), (V1, 8.98))
    # south tower's long wall: the same stair windows as beside the passage
    L = [(Lights(3.18, 6.45, lights(3.18, (.06, 1.95, 4), (2.02, 4.20, 4), (4.27, 6.38, 4), m=.07), depth=.22, flat=True, use="stair"), 8.59, 19.71), (Lights(1.42, 4.20, lights(1.42, (.06, 2.06, 2), (2.13, 4.14, 2), m=.06), depth=.22, flat=True, use="stair"), 8.58, 14.83), (Lights(1.42, 4.09, lights(1.42, (.06, 2.00, 2), (2.07, 4.03, 2), m=.06), depth=.22, use="stair"), 8.58, 10.06)]
    for o, u, z in L: sw.put(o, u - .55, z)
    for u in (13.4, 16.85, 20.3): [sw.put(o, u - .55, z) for o, z in (*four[:3], (V1S, 9.92))]
    # south: eleven axes, two of them doors
    ax = [2.9 + 3.44 * k for k in range(11)]; [vary(so, o, z, ax) for o, z in (*four[:3], (V1S, 9.92))]
    # east: upper floors evenly, lower ones in pairs; recessed entrance near the north end
    y3 = [-6.7 - 3.44 * k for k in range(11)]; y1 = [y for j in range(6) for y in (-8.45 - 6.88 * j + 1.35, -8.45 - 6.88 * j - 1.35) if y > -46]; e = lambda y: ea.u_of(0, y); [vary(ea, o, z, [e(y) for y in q]) for o, z, q in ((V4, 23.9, y3), (V3, 19.73, y3), (V2, 14.82, y1), (V1S, 9.92, y1))]
    door = Pair(2.2, 3.45, 2.45, depth=.15, button=True)
    r = ea.recess(Void(3.0, 11.5, shape="round", depth=1.0, passage=False), e(-1.1), 9.1); r.put(door, r.L / 2, 9.1); r.put(Lights(2.2, 5.6, lights(2.2, (.06, 1.80, 2), (1.87, 3.65, 2), (3.72, 5.54, 2), m=.07), depth=.12, use="lobby"), r.L / 2, 13.3)
    # rounded corner behind the free column
    q = lambda f, wd, h, k: Lights(wd, h, lights(wd, (.06, h / 2 - .03, k), (h / 2 + .03, h - .06, k), m=.06), depth=.2, flat=True, use="lobby"); mid = rnd[2]; mid.put(Pair(1.5, 4.6, 2.5, depth=.2, button=True), mid.L / 2, 9.1)
    for f, x, wd in ((rnd[1], rnd[1].L - .42, .78), (mid, mid.L / 2, mid.L - .12), (rnd[3], .42, .78)): f.put(q(f, wd, 5.0, 2 if wd > 1 else 1), x, 14.55)
    for f in rnd[1:4]: f.put(q(f, f.L - .12, 6.3, 2), f.L / 2, 19.9)
    b.poly([(*p, SOF - .02) for p in ([62.5, RND[0][1]], [62.5, 11.3], [RND[-1][0], 11.3], *[RND[k] for k in (4, 3, 2, 1)])][::-1], ZN, tint=150)
    with b.at(62.3, 11.1, 0) as p: g = b.ground(62.3, 11.1); p.revolve(Profile(.45, g - .4).to(.45, SOF), WH, n=(24, 10, 6), caps=False); p.revolve(Profile(.62, g - .4).to(.62, g + .22).to(.45, g + .26), CS, n=(24, 0, 0), caps=False, lod=FINE); p.collide_box(-.42, .42, -.42, .42, g - .3, g + 3)
    # north: school part, passage, foundation part
    x = lambda v: no.u_of(v, 0); up = [9.5 + 3.45 * k for k in range(11)]; low = [9.7] + [c + s for c in (14.9, 21.7, 28.4, 35.2, 42.0) for s in (-1.35, 1.35)]; [vary(no, o, z, [x(v) for v in q]) for o, z, q in ((V4, 23.9, up), (V3, 19.73, up), (V2, 14.82, low), (V1S, 9.92, low))]
    r = no.recess(Void(2.9, 11.5, shape="round", depth=1.0, passage=False), x(50.3), 9.1); r.put(Pair(2.2, 3.45, 2.45, depth=.15, button=True), r.L / 2, 9.1); r.put(Lights(2.2, 5.6, lights(2.2, (.06, 1.80, 2), (1.87, 3.65, 2), (3.72, 5.54, 2), m=.07), depth=.12, use="lobby"), r.L / 2, 13.3)
    fo = [-7.3 - 3.47 * k for k in range(5)]; [vary(no, o, z, [x(v) for v in fo]) for o, z in four]; r = no.recess(Void(7.8, 14.45, depth=1.4), x(.65), 6.40); r.put(Void(7.05, 11.26, shape="segment", rise=2.51, depth=.012), r.L / 2 - .01, 6.40)
    [r.put(Lights(1.58, 2.5, high(1.58, 2.5, 1.25), depth=.2, flat=True, use="lobby"), r.L / 2 + s * 2.55, 18.05) for s in (-1, 0, 1)]; [no.put(o, x(v), z) for v in (-1.9, .65, 3.2) for o, z in (four[0],)]
    # glass on both sides of the pillar at the north corner, then the long wall along the street that falls to the south-west
    slot = Lights(2.6, 16.9, lights(2.6, *[(.06 + 2.10 * k, 2.10 * (k + 1), 2) for k in range(8)], m=.07), depth=.25, flat=True, use="lobby"); no.put(slot, x(-26.9), 9.2); nw.put(slot, 2.45, 9.2)
    ax = [9.7 + 3.46 * k for k in range(18) if 9.7 + 3.46 * k < nw.L - 1.5]; [vary(nw, o, z, q) for o, z in four for q in ((ax[:10], ax[11:]) if z < 15 else (ax,))]; r = nw.recess(Void(2.4, 8.6, depth=.9, passage=False), ax[10], 8.98); r.put(Lights(2.0, 8.2, lights(2.0, *[(.06 + 2.03 * k, 2.03 * (k + 1), 2) for k in range(4)], m=.07), depth=.1, flat=True, use="lobby"), r.L / 2, 9.05)
    low = Lights(1.56, 2.4, lights(1.56, (.06, 2.34, 2), m=.07), depth=.22, use="office"); nw.row(low, 5.2, [u for u in ax if 31 < u < 62], rooms=2)
    ax = [2.6 + 3.45 * k for k in range(6)]; [vary(we, o, z, ax) for o, z in four]; we.row(low, 5.2, ax[:3], rooms=2)
    for f, st in ((so, 3.44), (nw, 3.46), (we, 3.45)): u0 = {so: 2.9, nw: 9.7, we: 2.6}[f]; joints(f, [u0 + st * (k + .5) for k in range(int((f.L - u0) / st))], 8.3, SOF)
    joints(ea, [e(y - 1.72) for y in y3[:-1]], 18.9, SOF); joints(no, [x(v + 1.725) for v in up[:-1]], 18.9, SOF); pavilion(b, w, fr, blk, side); return w


class _Join:
    """Two walls in one line (the towers' parapet ends half a metre round the corner) used as one."""
    def __init__(self, a, c): self.a_, self.c_, self.a, self.out = a, c, c.a, c.out
    def u_of(self, x, y): return self.c_.u_of(x, y)
    def put(self, *a, **kw): return self.c_.put(*a, **kw)
    def on(self, *a, **kw): return self.c_.on(*a, **kw)


# ------------------------------------------------------------------------------------------------ tops
JO = [(3.26, 14.6), (9.3, -5.2), (6.47, -6.72)]                          # joint between the houses of 1997 (east) and 2005: a white kerb, and another roofing on each side of it
CLERE = Lights(2.75, 1.55, lights(2.75, (.06, 1.49, 2), m=.08), depth=.12, flat=True, use="office")


def face(b, pts, look, mat, **kw):
    """Flat piece that shows its front toward `look`."""
    q = np.asarray(pts, float); b.poly(q if np.cross(q[1] - q[0], q[2] - q[0]) @ look > 0 else q[::-1], mat, **kw)


def gable(b, outer, inner, H, d0, d1, lift, d2, top):
    """White kerb where a tiled roof ends beside a flat one. outer(d), inner(d): plan lines of its faces toward the flat roof and the tiles; H(d): height of the tiles, the kerb is `lift` higher.
    From d1 to d2 the end of the wall behind the tiles, up to its coping at `top`."""
    A, C, P, Q = (np.asarray(f(d), float) for f, d in ((outer, d0), (outer, d1), (inner, d0), (inner, d1))); o = np.r_[A - P, 0]; za, zc = H(d0) + lift, H(d1) + lift
    face(b, [(*A, ROOF - .1), (*C, ROOF - .1), (*C, zc), (*A, za)], o, WH); face(b, [(*A, za), (*C, zc), (*Q, zc), (*P, za)], (0, 0, 1), FR, tint=190); face(b, [(*P, za - lift - .08), (*Q, zc - lift - .08), (*Q, zc), (*P, za)], -o, FR, tint=190); E = np.asarray(outer(d2), float); face(b, [(*C, ROOF - .1), (*E, ROOF - .1), (*E, top - .1), (*C, top - .1)], o, WH)


def ridge(b, R, top, drop, name):
    """Wall behind a tiled roof, seen from the flat one, under a white coping 0.65 m wide; `drop`: how far the coping goes down to the tiles."""
    r = [tuple(q) for q in R[::-1]]; w = b.walls(r, z1=top - .12, z0=ROOF - .1, mat=WH, closed=False, name=name, shadow=False); b.sweep(r, Profile(0, -.12).to(.03, -.12).to(.03, -.01).to(-.65, 0).to(-.65, -drop), FR, z=top, tint=190, tol=(0, .02, .1), min_out=(0, 0, 0)); return w


def roofs(b):
    P = [(25.4, -37.39), (25.4, -58.94), (62.5, -47.53), (62.5, 11.3), (-29.32, 11.3), (-88.14, -30.23), (-70.12, -43.66), tuple(D(-5.5, .35))]; O = zinc(b, P, [3.3] * 7); G = offset_line([B + .55 * EW, (-6.62, 1.42), (7.71, 1.42), T + .55 * EE], [3.55, 4.1, 3.55], (None, None)); J0, J1, J2 = [np.array(q) for q in JO]
    # flat roofs: pale membrane on the foundation wing and the passage, old cap sheet on the school
    west = [J0, *O[4:], D(-5.5, .35), D(-1.5, .35), *found(19.1), (-14.67, -9.71), B, B + .55 * EW, *G[:3], J2, J1]; east = [*O[:4], J0, J1, J2, G[3], T + .55 * EE, T, (15.34, -9.71), *court(14.7), S(11.99, .7), (25.4, -36.84), (25.4, -37.39)]
    b.poly([(*q, ROOF) for q in west], "roof_membrane_grey", tint=240); b.poly([(*q, ROOF) for q in east], "roof_capsheet", tint=65); v = (J0 - J1) / np.hypot(*(J0 - J1))
    b.sweep([tuple(q) for q in (J0 - v * .5, J1, J2 + (J1 - J2) * .1)], Profile(.35, -.1).to(.35, .25).to(.24, .30).to(-.24, .30).to(-.35, .25).to(-.35, -.1), "roof_tpo", z=ROOF, tint=110, min_out=(0, 0, 0), tol=(0, .06, .06))
    flashing(b, [J0, *O[4:]], 200); flashing(b, [*O[:4], J0], 90); flashing(b, G, 200)
    # the walls behind both tiled roofs with their high windows, and the kerbs at their ends
    h = lambda d: 26.36 + (d - 3.05) * np.tan(np.radians(19.55)); g = lambda d: 26.41 + (d - 5.85) * np.tan(np.radians(18.4))
    so, k, ea, c, no = ridge(b, court(14.7, 15.10, 12.55), 30.66, .32, "school ridge"); _, _, lo = ridge(b, found(19.1, -2.07, -14.10), 31.07, .50, "foundation ridge"); z = 28.2
    no.row(CLERE, z, [no.u_of(x, 0) for x in NX[1:6]]); ea.row(CLERE, z, [ea.u_of(0, y) for y in EY[1:]]); so.row(CLERE, z, [so.u_of(*S(s, 14.7)) for s in SS[1:3]]); lo.row(CLERE, z, [lo.u_of(*D(t, 19.1)) for t in MX[1:]])
    [f.put(Panel(2.9, 1.75, "insulation_white", depth=.03), f.L / 2, 27.95) for f in (c, k)]     # a bright white panel in the middle of both corners
    for fo, fi, H, d0, d1, up, d2, tz in ((lambda d: (15.10, NY + d), lambda d: (15.72, NY + d), h, 7.05, 14.1, .17, 14.7, 30.66), (lambda d: S(12.55, d), lambda d: S(11.97, d), h, 7.05, 14.1, .17, 14.7, 30.66), (lambda d: D(-2.07, d), lambda d: D(-1.48, d), g, 9.67, 18.5, .27, 19.1, 31.07), (lambda d: (-14.10, -10.75 + d), lambda d: (-14.69, -10.75 + d), g, 9.67, 18.5, .27, 19.1, 31.07)): gable(b, fo, fi, H, d0, d1, up, d2, tz)
    coping(b, [(-14.67, -1.08), (-14.67, -9.71), B, B + .55 * EW]); coping(b, [T + .55 * EE, T, (15.34, -9.71), (15.34, -3.5)]); coping(b, [S(11.99, 7.05), S(11.99, .7), (25.4, -36.84), (25.4, -37.39)]); coping(b, [D(-5.5, .35), D(-1.5, .35), D(-1.5, 9.67)])
    q, r = S(11.985, .7), S(11.985, 7.05); face(b, [(*q, 25.9), (*r, 26.9), (*r, ROOF + .52), (*q, ROOF + .52)], (*(np.asarray(S(11, 3)) - S(12, 3)), 0), WH)      # the south tower's parapet above the tiles beside it


def outside(b):
    """Landings, stairs and railings that belong to the building."""
    # landing beside the east tower, eight steps down to the passage
    with b.at(5.45, -5.30, F1, rot=-90) as p: p.steps(8.6, 8, rise=.1675, run=.33, mat="walk_concrete", landing=0, below=.6)
    with b.at(tint=CW) as p: p.garden_wall([(5.45, -9.50), (4.10, -9.50), (2.85, -9.50)], top=[8.98, 8.33, 7.90], thick=.30, mat=CS, base=5.7, coping=.08, coping_mat=CS)
    fence(b, [(11.0, -9.50, F1), (5.45, -9.50, F1), (2.95, -9.50, 7.85)], h=1.05, kind="pickets", spacing=.125, post=1.6, mat=RB, collide=True)
    for y in (-6.9, -4.2): fence(b, [(5.85, y, F1), (5.40, y, F1), (3.05, y, 7.80), (2.75, y, 7.78)], h=.90, r=.021, mat=RB, posts=[.1, 1.75, 3.1])
    for P, Q in (((12.32, -9.35), (14.04, -9.35)), (S(11.99 + 1.30, 1.06), S(11.99 + 3.02, 1.06))): fence(b, [(*P, F1), (*Q, F1)], h=1.05, kind="pickets", spacing=.12, posts=[0, 1.72], mat=RB, collide=True)
    b.terrace([(25.02, -40.95), (26.45, -40.95), (26.45, -38.33), (25.02, -38.33)], F1 + .006, "limestone_plain", wall_mat="limestone_plain", below=.4, coping=False)   # doorstep under the arch of the south tower
    # four steps in front of the west tower
    n = np.array([EW[1], -EW[0]]); q = lambda u, o=1.4: B + EW * u + n * o
    with b.at(*q(-1.2), F1W, rot=73.02) as p: p.steps(10.6, 4, rise=.118, run=.30, mat="limestone_plain", landing=0, below=.6)
    b.terrace([q(-6.5), q(4.1), B + EW * 4.1, B, (-12.4, -9.71), (-13.2, -15.8)], F1W, "paver_pale", wall_mat="limestone_plain", below=.5, coping=False)
    for x, y in ((-9.11, -12.49), (-8.79, -10.94), (-8.50, -9.48), (-8.19, -8.46), (-7.94, -7.29)): a = np.array([x, y]); fence(b, [(*(a - n * .30), F1W), (*a, F1W), (*(a + n * 1.0), 7.88), (*(a + n * 1.35), 7.88)], h=.92, r=.021, mat=RB, posts=[.02, 1.72])


# ------------------------------------------------------------------------------------------------ the sunken court
OC = np.array([41.89, -15.52])                                           # centre of the court: paving, stone lines, kerbs and granite walls are circles round it
RR, ZZ = (0, 3, 6, 9, 12, 15, 17.0, 17.8, 20, 22, 24, 26, 28, 30, 32, 33.35, 35.7), (4.25, 4.25, 4.245, 4.235, 4.20, 4.17, 4.18, 4.255, 4.52, 4.77, 5.015, 5.25, 5.50, 5.78, 6.01, 6.10, 6.10)
ramp = lambda r: float(np.interp(r, RR, ZZ))                             # surface of the court by the distance from its centre (2018 lidar)
FLY = (15, 20, 22.5, 25, 28, 31, 36, 40)                                 # the granite walls open a little to the south: radius of their middle by -y
FLARE = (35.66, 35.66, 35.68, 35.72, 35.82, 35.95, 36.1, 36.2), (36.9, 36.9, 36.9, 36.92, 37.2, 37.4, 37.6, 37.7), (38.62, 38.97, 39.12, 39.32, 39.72, 40.02, 40.45, 40.8)
OUTER = [(1.9, -14.5), (1.95, -18), (2.1, -21), (2.35, -25), (2.6, -27.8), (2.8, -30.5), (2.95, -32.6), (3.3, -36), (3.75, -38.9)]
GA, CC, LS, PLAZA = "granite_ashlar", "walk_concrete", "limestone_plain", []
_s, _x = np.linspace(4, 36, 300), np.linspace(27, 4, 300)
_bed = [lambda o: np.array([[x, -14.3 - (x - 8.9) * .085 - o] for x in _x]), lambda o: np.array([S(s, .9 - o - np.interp(s, (12, 27), (6.0, 5.0))) for s in _s])]   # edges of the two beds, o metres towards the lawn


def edge(side, r, o=0.0): q = _bed[side](o); d = np.hypot(*(q - OC).T); return np.array([np.interp(r, d, q[:, k]) for k in (0, 1)])
def arc(r, p, q, n): a, c = (np.arctan2(*(np.asarray(v) - OC)[::-1]) % (2 * np.pi) for v in (p, q)); return [OC + r * np.array([np.cos(t), np.sin(t)]) for t in np.linspace(a, c, n)]


def granite_line(k, n):
    """Middle line of the granite wall k from the north wing wall to the south one."""
    P = []
    for a in np.linspace(np.pi * .985, np.pi * 1.28, 400):
        r = 38.0
        for _ in range(12): r = np.interp(-(OC[1] + r * np.sin(a)), FLY, FLARE[k])
        q = OC + r * np.array([np.cos(a), np.sin(a)])
        if q[1] < -14.7 and (q - (40.73, -31.4)) @ (.2932, -.9561) < -4.05: P.append(q)
    return [P[i] for i in np.linspace(0, len(P) - 1, n).round().astype(int)]


def court_ground(b):
    """What lies in the sunken court: paving in rings, stone lines through the grass with concrete steps beside them, three granite walls, stairs, railings."""
    import shapely
    from shapely.geometry import Polygon
    # paving: grey setts in rings with light bands, white marble squares strewn between them
    plaza = Polygon([(14.2, -9.67), *[tuple(q) for q in court(.88)[1:-1]], tuple(S(19.0, .88)), tuple(S(19.0, -1.2)), tuple(edge(1, 17.62) - (0, .2)), *[tuple(q) for q in arc(17.80, edge(1, 17.8), edge(0, 17.8), 25)], (24.4, -11.75), (14.2, -11.75)]).buffer(0); cuts = (0, 3.55, 3.95, 7.1, 7.5, 10.62, 11.02, 14.2, 14.6, 17.36, 17.82, 21, 25, 29, 33)
    for i, (r0, r1) in enumerate(zip(cuts[:-1], cuts[1:])):
        light = i % 2 == 1 and i < 10; n = 27 if r1 > 3 else 9
        for k in range(n):
            t = np.radians(90 + np.linspace(0, 180, n + 1)[k] + np.linspace(0, 180 / n, 3)); o = [OC + r1 * np.array([np.cos(a), np.sin(a)]) for a in t]; q = Polygon(o + ([OC + r0 * np.array([np.cos(a), np.sin(a)]) for a in t[::-1]] if r0 else [OC])).intersection(plaza)
            for g in getattr(q, "geoms", [q]):
                if g.geom_type == "Polygon" and g.area > .02: c = np.array(shapely.geometry.polygon.orient(g.simplify(.01)).exterior.coords)[:-1]; r = np.hypot(*(c - OC).T); a = np.arctan2(*(c - OC).T[::-1]) % (2 * np.pi); h = [min(ramp(v), 4.25 if v > 17.4 else 9) + .02 for v in r]; b.poly(np.c_[c, h], (LS if i == 9 else CC) if light else "paver_cobble_tan", uv=np.c_[a * round((r0 + r1) / 2, 2), r], lod=(0,) if light else (0, 1), tint=100 if i == 9 else 128 if light else 70)
    PLAZA[:] = list(shapely.geometry.polygon.orient(plaza.simplify(.12)).exterior.coords)[:-1]; rng = np.random.default_rng(7); inner = plaza.buffer(-.45)
    for r0, r1 in ((.8, 3.4), (4.1, 7.0), (7.7, 10.5), (11.2, 14.1), (14.8, 17.2)):
        for j, r in enumerate(np.arange(r0 + .3, r1 - .1, .64)):
            m = max(int(2 * np.pi * r / 2.2), 3)
            for k in range(m):
                a = (k + .5 * (j % 2) + rng.uniform(-.16, .16)) * 2 * np.pi / m; e = np.array([np.cos(a), np.sin(a)]); v = np.array([-e[1], e[0]]); c = OC + e * r
                if inner.contains(shapely.Point(c)): b.quad(*[(*(c + e * x * .10 + v * y * .15), ramp(r) + .027) for x, y in ((-1, 1), (-1, -1), (1, -1), (1, 1))], LS, lod=FINE)
    o = np.array(shapely.geometry.polygon.orient(plaza.simplify(.02)).exterior.coords); h = [min(ramp(v), 4.25) + .02 for v in np.hypot(*(o - OC).T)]
    for p, q, u, v in zip(o, o[1:], h, h[1:]): b.quad((*p, u - .3), (*q, v - .3), (*q, v), (*p, u), CC, lod=FINE)                    # edge of the paving, down into the ground
    # lines of stone every 1.2 m; at both ends concrete steps between them
    for k in range(14):
        r = 17.8 + 1.2 * k; z = ramp(r + .6) if k < 13 else 6.115; e1, i1, i0, e0 = edge(1, r), edge(1, r, 1.4), edge(0, r, 1.4), edge(0, r)
        for A, C, n, v, m, c in ((e1, i1, 2, .13, LS, 70), (i1, i0, 11, .05, CC, 90), (i0, e0, 2, .13, LS, 70)):         # in the lawn the grass has grown over most of the edge (photograph 008)
            b.sweep([tuple(q) for q in arc(r, A, C, n)], Profile(0, -.22).to(0, 0).to(-v, 0).to(-v, -.22), m, z=z, caps=n == 2, min_out=(0, 0, 9), tol=(0, 0, 0), bevel=0, tint=c)      # both sides go down into the ground: the lawn lies 7 cm lower in places
        if k == 13: break
        for side in (0, 1):
            A, C, D_, E_ = edge(side, r + .132), edge(side, r + 1.2), edge(side, r + 1.2, 1.4), edge(side, r + .132, 1.4); q = [A, C, D_, E_][::1 if side == 0 else -1]; b.quad(*[(*v, z) for v in q], CC)
            for P, Q in ((A, C), (D_, E_)): v = [(*P, z - .2), (*Q, z - .2), (*Q, z), (*P, z)]; b.quad(*(v[::-1] if side else v), CC, lod=FINE)
    for side in (0, 1):
        for r0, r1 in zip((17.5, 20, 24, 28), (20, 24, 28, 33.4)): q = [edge(side, r0), edge(side, r1), edge(side, r1, 1.4), edge(side, r0, 1.4)]; h = [ramp(r) + .01 for r in (r0, r1, r1, r0)]; q = [(*v, z) for v, z in zip(q, h)]; b.collide_quad(*(q if side == 0 else q[::-1]))
        # railing at the edge of the bed
        rs = np.linspace(18.1, 32.6, 9); P = [(*(edge(side, r, -.14)), ramp(r) + .02) for r in rs]; fence(b, P, h=.92, r=.021, mat=RB, posts=list(np.linspace(.02, 14.8, 10)), end=.12)
    # granite walls with rock-faced coping
    for k, (th, top) in enumerate(((.55, (7.03, 7.03)), (.40, (7.70, 7.70)), (.45, (8.45, 8.55)))): walled(b, granite_line(k, 14), top, th, 5.75 if k == 0 else 6.6)
    P = np.array(OUTER); t = np.linspace(0, 8, 13); walled(b, [np.array([np.interp(v, range(9), P[:, j]) for j in (0, 1)]) for v in t], (8.80, 8.65), .75, 7.3, .19)
    walled(b, [np.array([x, -14.55]) for x in (6.3, 5.4, 4.6, 3.9, 3.4, 2.05)], (6.98, 7.52, 8.05, 8.55, 8.84, 8.84), .45, 5.7); walled(b, [S(s, -3.9) for s in (28.6, 29.9, 31.6, 33.2, 34.0, 35.3)], (6.98, 7.52, 8.12, 8.60, 8.80, 8.80), .45, 5.7)
    # smooth concrete wall in line with the south wing, with a railing on top
    A, M, C = S(16.45, 1.08), S(25.0, 1.08), S(35.3, 1.08)
    with b.at(tint=CW) as p: p.garden_wall([A, M], top=[9.02, 8.96], thick=.36, mat=CS, base=3.8, coping=.12, coping_mat=CS, over=.02, ends=False); p.garden_wall([M, C], top=[8.96, 8.80], thick=.36, mat=CS, base=5.7, coping=.12, coping_mat=CS, over=.02)
    for z, s1 in ((5.10, 21.5), (5.97, 24.2), (6.85, 30.6), (7.72, 32.8)): b.sweep([tuple(S(16.45, .9)), tuple(S(s1, .9))], Profile(.004, 0).to(.004, .022), SV, z=z, caps=False, min_out=(0, 9, 9), tol=(0, 0, 0))
    fence(b, [(*A, 9.02), (*M, 8.96), (*C, 8.80)], h=1.05, kind="pickets", spacing=.145, post=1.8, mat=RB, collide=True)
    # stairs: along the walls down to the paving, and at both ends of the curved walk
    down = 107.05; head = lambda p, w: (p.quad((w / 2, .02, -.5), (-w / 2, .02, -.5), (-w / 2, .02, .001), (w / 2, .02, .001), CC), p.quad((-w / 2, -.02, .001), (w / 2, -.02, .001), (w / 2, .02, .001), (-w / 2, .02, .001), CC))
    for a, c, z in (((2.90, -10.6), (2.90, -14.32), 7.76), ((6.0, -38.22), (7.34, -42.58), 8.72)): b.quad((*a, z - .5), (*c, z - .5), (*c, z), (*a, z), CC)      # back of the uppermost tread, the ground beside it is lower
    with b.at(8.8, -10.70, 6.10, rot=90) as p: p.steps(2.10, 11, rise=.1663, run=.49, mat=CC, below=.35); head(p, 2.10)
    with b.at(*S(24.6, -.15), 6.10, rot=down) as p: p.steps(2.10, 11, rise=.1663, run=.49, mat=CC, below=.35); head(p, 2.10)
    with b.at(2.9, -12.46, 7.76, rot=90) as p: p.steps(3.72, 10, rise=.166, run=.36, mat=CC, below=.35)
    with b.at(*S(35.2, -1.38), 8.72, rot=down) as p: p.steps(4.56, 16, rise=.16375, run=.394, mat=CC, below=.35)
    rail = lambda P, posts=None, **kw: fence(b, P, **{**dict(h=.92, r=.021, mat=RB, post=1.7, posts=posts), **kw})
    rail([(2.7, -10.72, 7.76), (2.95, -10.72, 7.76), (6.55, -10.72, 6.12), (8.75, -11.85, 6.10), (14.15, -11.85, 4.29), (14.6, -11.85, 4.25)]); rail([(2.7, -14.16, 7.76), (2.95, -14.16, 7.76), (6.45, -14.16, 6.14), (6.85, -14.16, 6.10)])
    q = lambda s, d, z: (*S(s, d), z); rail([q(35.5, -.05 + .75, 8.72), q(35.2, .70, 8.72), q(28.95, .70, 6.12), q(28.5, .70, 6.10)]); rail([q(35.5, -3.48, 8.72), q(35.2, -3.48, 8.72), q(28.95, -3.48, 6.12), q(28.5, -3.48, 6.10)]); rail([q(25.0, -1.10, 6.10), q(24.55, -1.10, 6.10), q(19.25, -1.10, 4.29), q(18.8, -1.10, 4.25)])


def walled(b, path, top, thick, base, cap=.13, piece=1.35, seed=1):
    """Granite wall: squared blocks under a coping of long rock-faced pieces with open mortar joints; rougher in the middle and far stages."""
    q = np.array(path, float); S0 = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; z = np.interp(S0 / S0[-1], np.linspace(0, 1, len(top)), top) if len(top) != len(q) else np.asarray(top, float); far = np.linspace(0, len(q) - 1, 4).round().astype(int)
    with b.at(0, 0, 0, lod=(1,)) as p: p.garden_wall(q, top=z, mat=GA, thick=thick, base=base, coping=cap, coping_mat="granite", over=.03)
    with b.at(0, 0, 0, lod=FAR) as p: p.garden_wall(q[far], top=z[far], mat=GA, thick=thick, base=base, coping=cap, coping_mat="granite", over=.0, collide=False)
    rng = np.random.default_rng(seed + int(q[0, 0] * 10)); n = max(int(round(S0[-1] / piece)), 1); e = np.linspace(0, S0[-1], n + 1); e[1:-1] += rng.uniform(-.18, .18, n - 1); at = lambda s: np.array([np.interp(s, S0, q[:, 0]), np.interp(s, S0, q[:, 1]), np.interp(s, S0, z)]); w = thick / 2 + .03

    def across(s): a, c = at(max(s - .2, 0)), at(min(s + .2, S0[-1])); v = (c - a)[:2] / np.hypot(*(c - a)[:2]); return np.array([v[1], -v[0]])
    with b.at(0, 0, 0, lod=FINE) as p:
        ln = np.linspace(0, S0[-1], len(q)); m, nn = [at(s) for s in ln], [across(s) for s in ln]
        for o in (1, -1): F = np.array([[(*(a[:2] + n_ * o * thick / 2), h) for h in (base, a[2] - cap)] for a, n_ in zip(m, nn)]); p.grid(F[::o], GA)
        for i, o in ((0, 1), (-1, -1)): a, n_ = m[i], nn[i]; p.poly([(*(a[:2] - n_ * thick / 2), base), (*(a[:2] + n_ * thick / 2), base), (*(a[:2] + n_ * thick / 2), a[2] - cap), (*(a[:2] - n_ * thick / 2), a[2] - cap)][::o], GA)
        p.grid(np.array([[(*(a[:2] + n_ * o * (w - .035)), a[2] - h) for o, h in ((1, cap), (1, .018), (-1, .018), (-1, cap))] for a, n_ in zip(m, nn)]), "concrete_smooth", sharp_v=[1, 2])
        for s0, s1 in zip(e[:-1], e[1:]):
            ss = np.linspace(s0 + .011, s1 - .011, 3); J = rng.uniform(-1, 1, (3, 6)); G = []
            for s, j in zip(ss, J): a, n_ = at(s), across(s); G.append([(*(a[:2] + n_ * o), a[2] - h) for o, h in ((w - .012 + .010 * j[0], cap), (w + .010 + .014 * j[1], cap * .52), (w - .022 + .010 * j[2], .004 * (1 + j[5])), (-w + .022 + .010 * j[3], .004 * (1 - j[5])), (-w - .010 + .014 * j[4], cap * .52), (-w + .012, cap))])
            G = np.array(G); p.grid(G, "granite", sharp_u=[1], sharp_v=[1, 2, 3, 4], tint=int(214 + 20 * J[0, 0])); p.poly(G[0], "granite", tint=205); p.poly(G[-1][::-1], "granite", tint=205)


def masses(b):
    """Simple closed solids for the far shadows."""
    from kit.mesh import prism_mesh
    A = [(15.34, -9.71), *court(4.6)[:-1], S(11.99, .7), (25.4, -36.84), (25.4, -58.94), (62.5, -47.53), (62.5, 11.3), (5.0, 11.3), (7.71, 1.42), T]; C = [(-6.62, 1.42), (-4.0, 11.3), (-29.32, 11.3), (-88.14, -30.23), (-70.12, -43.66), D(-1.5, .35), *found(4.65), (-14.67, -9.71), B]
    for r, z0, z1 in ((A, 3.5, 27.4), (C, 2.5, 23.0), ([(-6.62, 1.42), (7.71, 1.42), (5.0, 11.3), (-4.0, 11.3)], 17.7, 27.4), ([*found(5.85), (-14.67, 14.6), (-30.4, 14.6), (-93.76, -30.16), (-70.56, -47.45), (-57.63, -38.45)], 23.0, 27.5)): b.shadow(*prism_mesh([tuple(q) for q in r], z0, z1))
    for R, E, z in ((court(14.7), court(3.05), 30.6), (found(19.1), found(5.85), 31.0)): r = [tuple(q) for q in E] + [tuple(q) for q in R[::-1]]; b.shadow(*prism_mesh(r, 26.3, [26.45] * len(E) + [z] * len(R)))
    for x, y, _ in COLS: b.shadow_box(x - .3, x + .3, y - .3, y + .3, F1, 22.1)
    b.shadow(*prism_mesh([tuple(q) for q in court(0)] + [tuple(q) for q in court(4.6)[::-1]], 22.05, 22.6)); b.shadow(*prism_mesh([tuple(q) for q in found(0)] + [tuple(q) for q in found(4.65)[::-1]], 18.1, 18.7))


def build():
    b = Building("goizueta", "Goizueta Business School", osm=["way/51304281", "way/65956875"], origin=(227, -72.5), angle=.5, floors=(4.2, 9.1, 13.9, 18.7, 23.0)); b.entrance = (-10.92, -6.1)
    b.thrift = True
    school_court(b); court_level(b); garden(b); passage(b); foundation(b); street(b); roofs(b); outside(b); court_ground(b); masses(b); middle_stage(b)
    b.foot_ok(7, "foot of a wall inside the loggia of a tower: its floor lies on it", x=-14.2, y=-8.5, r=1.2); b.foot_ok(7, "foot of a wall inside the loggia of a tower: its floor lies on it", x=13.1, y=-8.8, r=2); b.foot_ok(7, "arch of the pavilion: the floor of the colonnade lies on the foot of the wall", x=-57.9, y=-31.0, r=1.5)
    b.foot_ok(7, "foot of the south tower stands on the terrace over the court", x=30.3, y=-38.4, r=1.5); b.foot_ok(7, "cheek of the recessed north entrance: the floor of the recess lies on it, the pavement 10 cm lower", x=51.75, y=10.94, r=.8)
    for k in (11, 12): b.foot_ok(k, "door to the terrace over the court; the way out leads through the loggias of the towers, 26 m along the terrace", x=43.1, y=-8.2, r=3)
    b.note("Street sides of Goizueta (east, north, north-west, south, south-west) are known from three aerials only: axes, storeys and recesses are measured, bars, doors and the south and south-west walls are guessed from the garden side."); b.note("High windows of the walls behind the tiled roofs of Goizueta: north, east and north-west measured in the sky photographs of 2024, south wing and south-east corner guessed from them.")
    return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 1800), check="--check" in sys.argv)      # a large house
