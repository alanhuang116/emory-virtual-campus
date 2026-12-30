"""School of Medicine (James B. Williams Medical Education Building, 2007) between its two old laboratory wings of 1917, Anatomy (west) and Physiology (east),
round a court that opens to the south.

Numbers and sources: docs/buildings/centre-school-of-medicine.md. x runs east, y north (turned by 0.67 degrees), all heights are game heights. AX is the axis of the
new building; both(s, ...) gives plan points by their distance from it, s = 1 east and -1 west of it, always from left to right as one looks at the court front."""
import os, sys
from contextlib import contextmanager

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from shapely.geometry import LineString, Polygon, box as rect
from kit import *
from kit.mesh import Geo, earcut2
from kit.openings import Light

AX = 37.82
M, MV, MW, MP = "marble_blue", "marble_veined", "marble_white", "marble_plain"      # the new marble in courses; strongly veined; white trim; tablet with the name
PK, OLD = "marble_blush", "marble_broken"                                  # pink trim; broken ashlar of the old wings
FR = "metal_khaki"                                                         # grey-green metal of all new windows, canopies and pipes
OF = "stucco_taupe"                                                        # old wooden windows, painted a dull warm grey (medicine/004)
OL = "metal_taupe"                                                         # darker olive panels in the glass walls of the links
SHEET, RAIL = "concrete_smooth", "metal_panel_light"                       # painted sheet on top of canopies and roof edges: light warm grey from the air (medicine/044), smooth and dull; rails and deep transoms, nearly white in the sun
OP = "spandrel_olive"                                                      # olive panels in the glass bays of the north side and in the south-east corner (medicine/036, _037L)
BASE = "stucco_grey"                                                       # painted basement of the old wings
GLASS = "glass_window"
ST, STT = "granite", 92                                                    # steps: blue-grey granite
GR, GT = "granite", 50                                                     # wall of the terrace and planters: dark granite in large slabs
RW, RWT, RC, RCT, RWK = "garden_rubble", 122, "gneiss_swirl", 128, 1.0          # low garden walls of split stone (RWK: how much smaller its stones are than those of the material) with single coping stones of gneiss
PV = "paver_bluestone"
FL = (5.5, 9.77, 13.8, 17.95, 22.1)
YT, YL, YR, YM = 49.675, 49.301, 49.847, 49.164                            # court front: top storey, lower storeys, recessed strips, middle block
STRIP, BLOCK = 9.413, 7.975                                                # where the strips and the block begin, from the axis
YN, YC, XC, XE = 74.60, 74.28, 16.15, 59.49                                # north side, its slightly recessed corners and where these begin
NX0, NX1, NY = 34.42, 40.86, 72.9                                          # gap in the north roof
BELT = 22.87


def both(s, *pts):
    q = [(AX + s * d, y) for d, y in pts]; return q if s > 0 else q[::-1]


def ccw(r): r = [tuple(p) for p in r]; a = sum(r[i - 1][0] * r[i][1] - r[i][0] * r[i - 1][1] for i in range(len(r))); return r if a > 0 else r[::-1]


def wall(b, path, z1, **k): """Walls without a collision mesh of their own: one outline of the whole house does that (see solid)."""; return b.walls(path, z1, **{"collide": False, **k})


def twin(b, path, z1, name, zones=(), **k):
    """The same walls twice: near by with real openings, further away closed, with flat pictures of the openings (see pictures)."""
    r = wall(b, path, z1, name=name, lod=FINE, **k), wall(b, path, z1, name=name + ", from afar", lod=COARSE, **{**k, "shadow": False})
    for w in r: [w.zone(*z) for z in zones]
    return r


@contextmanager
def lasting(b):
    """What is drawn in the far stage in here stays there; everything else of it is replaced by far()."""
    keep = b.geo[2]; b.geo[2] = getattr(b, "far_sheet", keep)
    try: yield b
    finally: b.geo[2] = keep


def belt(w, z, pr, mat=None, sides=None, gaps=()):
    """A moulding: its whole profile near by, in the middle stage only its face, one rectangle for each side. gaps: (side, u0, u1)."""
    mat = mat or PK; w.band(z, pr, mat, sides=sides, gaps=gaps, lod=FINE); a = pr.ab; face(w, z + float(a[:, 1].min()), z + float(a[:, 1].max()), float(a[:, 0].max()), mat, sides, gaps)


def face(w, z0, z1, out, mat, sides=None, gaps=(), lod=(1,)):
    n = len(w.sides); turn = lambda p, q: p.dir[0] * q.dir[1] - p.dir[1] * q.dir[0]
    for i, f in enumerate(w.sides):
        if sides is not None and i not in sides: continue
        e = [0.0 if not w.closed and not 0 <= j < n else out * float(np.sign(np.round(turn(*((w.sides[j % n], f) if j < i else (f, w.sides[j % n]))), 1))) for j in (i - 1, i + 1)]; u = -e[0]
        for a, c in sorted((a, c) for k, a, c in gaps if k == i) + [(f.L + e[1], 0)]:
            if a - u > .05:
                with f.on() as p: p.quad((u, -out, z0), (a, -out, z0), (a, -out, z1), (u, -out, z1), mat, lod=lod)
            u = c


class Window(Window):
    """In the middle stage a plate in the colour of the frame, one sheet of glass and a strip for every strong bar instead of a pane for every light: half the triangles."""
    def _plain(self): return not self.rise and not any(isinstance(q, Louver) for q in self.lights.values())
    def sheet(self, p, y):
        a, f, h = self.w / 2, self.frame, self.h; xs, zs = self._cells(); i = self.light.inset(xs[0][1] - xs[0][0], zs[0][1] - zs[0][0], self); q = lambda x0, x1, z0, z1, d, m: p.quad((x0, y - d, z0), (x1, y - d, z0), (x1, y - d, z1), (x0, y - d, z1), m, lod=(1,)); m = self.mullion / 2
        q(-a + .3 * f, a - .3 * f, 0, h - .3 * f, 0, self.mat); q(-a + f + i, a - f - i, f + i, h - f - i, .04, self.glass)
        for x in self.div_x: q(x - m, x + m, f, h - f, .065, self.mat)
        for z in self.div_z: q(-a + f, a - f, z - m, z + m, .065, self.mat)
    def fill(self, p, mat):
        if not self._plain(): return super().fill(p, mat)
        keep, p.geo[1] = p.geo[1], Geo(); super().fill(p, mat); p.geo[1] = keep; self.sheet(p, self.depth + .03)
    def _paint_fill(self, p, l, y): self.sheet(p, y) if l == 1 and self._plain() else super()._paint_fill(p, l, y)


def level(p, ring, z, mat, down=False, lod=ALL, holes=(), tint=None):
    """Level plane over any plan polygon."""
    r = ccw(ring); hs = [[(x, y, z) for x, y in ccw(h)[::-1]] for h in holes]
    if down: p.poly([(x, y, z) for x, y in r[::-1]], mat, holes=[h[::-1] for h in hs], tint=tint, lod=lod)
    else: p.poly([(x, y, z) for x, y in r], mat, holes=hs, tint=tint, lod=lod)


def flat(p, ring, z, roof, lod=ALL, holes=()): """A flat roof; roof: material and tint."""; level(p, ring, z, roof[0], tint=roof[1], lod=lod, holes=holes)


def flush(p, x0, x1, z0, z1, mat, tint=None, lod=MID, k=1):
    """A stone of another colour in the plane of the wall: 6 mm in front of it, further away 3 cm, as the depth buffer needs. k = 2 lies on another one."""
    for l in lod: y = (-.006, -.03, -.12)[l] * k; p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), mat, tint=tint, lod=(l,))


def parts(g): return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 1e-4]


def ring_of(q): r = np.array(q.exterior.coords)[:-1]; return r if q.exterior.is_ccw else r[::-1]


def cuts(lo, hi, at): """Absolute positions as fractions of a stretch."""; return [(a - lo) / (hi - lo) for a in at]


def glazed(f, u0, u1, z0, z1, us=(), zs=(), closed=(), *, cap=(.07, .10), hcap=(.06, .06), depth=.10, use=None, doors=None, mat=None, tint=None, glass=GLASS, closed_mat=OL, **kw):
    """Curtain wall between two positions and two heights of a wall; us, zs: mullions and transoms; closed: rows (from the bottom) with metal panels."""
    f.put(Curtain(u1 - u0, z1 - z0, cuts(u0, u1, us), cuts(z0, z1, zs), cap=cap, hcap=hcap, mat=mat or FR, glass=glass, spandrel=closed, spandrel_mat=closed_mat, doors=doors, depth=depth, **kw), (u0 + u1) / 2, z0, use=use, tint=tint)


def frame_plate(p, outer, holes, y, depth, mat, lod=MID):
    """A flat frame of any outline (x, z) with openings, its face at y; the sides of the openings run back by depth."""
    f = lambda r: np.c_[np.asarray(r, float)[:, 0], np.full(len(r), y), np.asarray(r, float)[:, 1]]
    p.poly(f(outer), mat, holes=[f(h)[::-1] for h in holes], lod=lod)
    for h in holes:
        h = np.asarray(h, float); q = np.roll(h, -1, 0)
        for a, c in zip(h, q): p.quad((a[0], y, a[1]), (c[0], y, c[1]), (c[0], y + depth, c[1]), (a[0], y + depth, a[1]), mat, lod=FINE)


def shift(path, d):
    """The path moved d to its left, corners mitred."""
    q = np.asarray(path, float)[:, :2]; t = np.diff(q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; m = np.r_[t[:1], t] + np.r_[t, t[-1:]]; m = np.c_[-m[:, 1], m[:, 0]]; return q + m * (2 * d / (m * m).sum(1))[:, None]


def station(path, s):
    """Point of a path after s metres, and its direction there in degrees."""
    q = np.asarray(path, float)[:, :2]; d = np.diff(q, axis=0); L = np.linalg.norm(d, axis=1); S = np.r_[0, np.cumsum(L)]; i = min(max(int(np.searchsorted(S, s, "right")) - 1, 0), len(L) - 1); return q[i] + d[i] * (s - S[i]) / L[i], float(np.degrees(np.arctan2(d[i][1], d[i][0])))


def length(path): return float(np.linalg.norm(np.diff(np.asarray(path, float)[:, :2], axis=0), axis=1).sum())
def along(path, step): """Stations every `step` metres or so."""; n = max(1, round(length(path) / step)); return [station(path, s) for s in np.linspace(0, length(path), n + 1)]
def thin(path, tol): """Which points of a path are enough to draw it within tol."""; q = np.asarray(path, float)[:, :2]; k = np.array(LineString(q).simplify(tol).coords); return [int(np.argmin(np.hypot(*(q - p).T))) for p in k]


def outrigger(b, path, z, arms, out=.62):
    """Thin steel frame hung out in front of the top of a glass bay: one bar all along it and an arm at every fin. path: the glass, from left to right seen from outside."""
    b.bar(np.c_[shift(path, -out), np.full(len(path), z)], .06, .05, FR, lod=MID)
    for s in arms:
        q, rot = station(path, s)
        with b.at(q[0], q[1], z, rot=rot) as p: p.box(-.03, .03, -out, .05, -.03, .02, FR, skip="B", lod=FINE); p.quad((-.03, -out, .02), (.03, -out, .02), (.03, 0, .02), (-.03, 0, .02), FR, lod=(1,))


def fin(p, x, z0, z1, webs, out=.42):
    """Upright of the sun screen: a flat bar held off the glass by short solid pieces."""
    p.box(x - .035, x + .035, -out, -out + .15, z0, z1, FR, skip="", lod=FINE); p.box(x - .035, x + .035, -out, 0, z0, z1, FR, skip="BTD", lod=(1,))
    for a, c in webs: p.box(x - .028, x + .028, -out + .15, 0, a, c, FR, skip="FBT", lod=FINE)


def blade(p, x, z0, z1, out=.38, w=.22, d=.17):
    """Broad flat upright of the north bays, held off the glass by four short plates that end on a transom (_037L)."""
    a = w / 2; p.box(x - a, x + a, -out, d - out, z0, z1, FR, skip="T", tint=176, lod=FINE); p.box(x - a, x + a, -out, d - out, z0, z1, FR, skip="TBD", tint=176, lod=(1,)); p.quad((x - a, -out, z0), (x + a, -out, z0), (x + a, -out, z1), (x - a, -out, z1), FR, tint=176, lod=FAR)
    for r, t in ((14.0, 14.65), (16.98, 17.3), (18.35, 18.7), (20.8, 21.45)): p.box(x - .03, x + .03, d - out, -.05, r, t, FR, skip="BD", tint=176, lod=FINE)


def drain(p, g, step=0.0, z=26.42, dx=0.0):
    """Down pipe of the new building in the frame of a wall of the top storey: slanting from the gutter to the wall, bending over the belts, straight to the ground.
    step: how far the lower storeys stand in front; dx: how far to the side it starts."""
    s = step; p.pipe([(dx, -1.675, 27.78), (dx, -1.55, 27.5), (0, -.11, z), (0, -.11, 23.25), (0, -s - .19, 22.98), (0, -s - .19, 22.3), (0, -s - .10, 22.05), (0, -s - .10, g)], .055, FR, n=(6, 0, 0), caps=False)
    for a, c in ((25.6, 0), (24.0, 0)) + tuple((v, s) for v in (21.0, 18.8, 16.2, 13.6, 11.2) if v > g + .5): p.box(-.08, .08, -c - .17, -c, a, a + .04, FR, skip="BTD", lod=FINE)
    for y0, a, y1, c, d in ((-1.62, 27.66, -.16, z, dx), (-.16, z, -.16, 23.1, 0), (-s - .24, 23.0, -s - .15, g, 0)): q = [(-.055, y1, c), (.055, y1, c), (d + .055, y0, a), (d - .055, y0, a)]; p.quad(*q, FR, lod=(1,)); y0 < -1 and p.quad(*q[::-1], FR, lod=(1,))


# ================================================================================================ the old wings
class HighSash(Light):
    """Double-hung window high above the visitor: both sashes in one plane, three strips of glass in each; the frame of the window is as wide as frame and sash together."""
    def fine(self, p, x0, x1, z0, z1, y, c):
        g, m, zm = y + .014, c.muntin, (z0 + z1) / 2; X = np.linspace(x0, x1, 4); p.mbar(x0, zm, x1, zm, .05, y + .002, g, c.mat)
        for x in X[1:-1]: p.mbar(x, z0, x, z1, m, y + .006, g, c.mat)
        for z in ((z0 + zm) / 2, (zm + z1) / 2): p.mbar(x0, z, x1, z, m, y + .007, g, c.mat)
        p.panes(X, [z0, zm, z1], g, c.glass)
    def bars(self, w, h, c): return .05 * w + c.muntin * (2 * h + 2 * w)
    def rails(self, z0, z1): return [(z0 + z1) / 2]


class HighWindow(Window):
    """Drawn flat even where the kit would model every edge: for walls that nobody can come close to."""
    eased = False
    def part(self, mat, tint=128, flat=False, **k): return super().part(mat, tint, flat=True, **k)


class DeepWindow(Window):
    """Drawn with all its depth although it sits high: one looks straight up at it from the steps below."""
    def part(self, mat, tint=128, flat=False, **k): return super().part(mat, tint, flat=False, **k)


def old_window(h, high=False): return (HighWindow if high else Window)(1.272, h, HighSash() if high else Sash(3, 2, 2, stile=.045), frame=.13 if high else .085, depth=.055, mat=OF, muntin=.024, use="office")


ROWS = ((18.952, old_window(2.303, True)), (14.694, old_window(2.489, True)), (10.652, old_window(2.46)))
OUTER = ROWS[:2] + ((10.652, old_window(2.46, True)),)                      # street side of Anatomy, drive side of Physiology


def pictures(run, mat, far=2.0, lift=0.0):
    """Middle and far view of walls whose many windows hardly lie back: flat pictures on closed walls instead of a hole for each. lift: in front of what else lies on the wall in the far view."""
    for f in run.sides:
        with f.on() as p:
            for o in f.ops:
                for l in (1, 2):
                    if l == 1 or o["op"].w * o["op"].h > far: p.put(o["op"].painted(mat, 128, l), o["u"], -lift if l == 2 else 0, o["v"], room=o["room"], use=o["use"], floor=o["floor"], tint=o["tint"], lod=(l,), col=False, marks=False)


CORNER = ((.70, 1.3), (.33, .95), (.68, 1.72), (.30, .95))                   # courses of the pink corner blocks from the belt downwards: height, length


def corner_stones(w, z0, z1, first=0):
    """The large pink blocks at the corners lie in the plane of the wall, only their colour differs: courses of three lengths by turns. first: which of them is on top; the other side of a corner is two courses out."""
    for i, f in enumerate(w.sides):
        with f.on() as p:
            for e in (0, 1):
                at = lambda a, c: (a, c) if e == 0 else (f.L - c, f.L - a); flush(p, *at(0, 1.1), z0, z1, PK, lod=(1,)); z, k = z1, first + 2 * ((i + e) % 2)
                while z > z0 + .1:
                    h, L = CORNER[k % 4]; a = max(z - h, z0); a = z0 if a - z0 < .15 else a; flush(p, *at(0, min(L, f.L / 2)), a, z, PK, tint=122 + (k * 7 + i * 5 + e * 3) % 13, lod=FINE)
                    if L > 1.5: flush(p, *at(1.1, L), a, z, PK, lod=(1,))
                    z = a; k += 1


def old_wing(b, name, x0, x1, y0, y1, ring, door):
    """door: the side with the door and its middle; the mouldings end at its frame and at the arch over it."""
    g = lambda w: [(door[0], door[1] - w, door[1] + w)]
    w, _ = twin(b, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 22.0, name, ((-5, 9.5, BASE), (9.5, 10.38, MV), (18.15, 18.88, PK), (21.255, 22.1, PK)), mat=OLD, below=1.0); belt(w, 10.38, P_BAND, gaps=g(1.5)); w.band(18.10, P_LOW, PK, lod=FINE, gaps=g(1.62)); w.band(18.85, P_TOP, PK, lod=FINE, gaps=g(1.62))
    corner_stones(w, 10.6, 18.1); corner_stones(w, 18.9, 21.255, 2)
    z, k = 22.07, np.tan(np.radians(20.5)); r = b.roof(ring, z=z, pitch=20.5, name=name + " roof", tiles=False, caps=False); r.eaves(w, drop=.09, slope=True, mat="wood_soffit", rafters=dict(step=.9, w=.1, h=.16, tail="square", lod=FINE)); r.gutter(P_GUTTER, FR)
    (ax, ay), _, (cx, cy), _ = ring; h = (cx - ax) / 2; m = ax + h; u, v = (m, ay + h, z + h * k), (m, cy - h, z + h * k); up = lambda q: (q[0], q[1], q[2] + .02)          # ridge and hips: one half-round roll
    b.pipe([up(u), up(v)], .12, "roof_tile", n=(8, 3, 0), caps=False)
    for x, y, e in ((ax, ay, u), (cx, ay, u), (ax, cy, v), (cx, cy, v)): b.pipe([up((x, y, z)), up(e)], .11, "roof_tile", n=(8, 3, 0), caps=True)
    return w


P_BAND, P_LOW, P_TOP, P_GUTTER = P.band(.045, .2), P.belt(.1, .06), P.belt(.09, .07), P.gutter(.11, .12)


def old_door(b, f, u, text, sill, mid, platform, n, rise, run=.28):
    """Pink field of the middle: double door in a pink frame, tablet, tall round-arched window, two lanterns; in front of it the granite steps between white cheek
    walls. mid: middle of the steps from that of the door; platform: how deep the landing is; n steps of `rise` lead down to the court."""
    q = f.pier(u - 2.3, u + 2.3, f.z0, 21.95, .012, mat=PK, top=False, name="old door"); q.levels = FINE; c = q.front_side; m = c.L / 2
    q.zone(-5, 9.5, BASE).zone(9.5, 10.38, MV); z = 10.6; k = 0
    with f.on(u) as p:
        flush(p, -3.35, 3.35, 10.38, 21.95, PK, lod=(1,))
        while z < 21.85:                                                   # ragged edges of the pink field: courses of different length left and right
            h = (.56, .42, .60, .48, .52)[k % 5]; t = min(z + h, 18.09 if z < 18.1 else 21.9)
            if t - z > .12:
                for s, L in ((-1, (1.75, 1.15, 1.95, 1.3, 1.55, .95, 1.8)[k % 7]), (1, (1.35, 1.9, 1.1, 1.65, .95, 1.75, 1.5)[(k + 2) % 7])):
                    flush(p, *sorted((s * 2.3, s * (2.3 + L))), z, t, PK, tint=122 + (k * 5 + s) % 13, lod=FINE)
                    if L > 1.5: flush(p, *sorted((s * 3.35, s * (2.3 + L))), z, t, PK, lod=(1,))
            z = t if t < 18.0 or z > 18.1 else 18.96; k += 1
        for x0, x1 in ((-4.76, -2.76), (2.55, 4.55)): flush(p, x0, x1, 18.23, 18.60, MV, k=2)                                               # veined tablets in the pink belt on both sides of the arch
    head = 12.75; hole = lambda w, h, z, **k: f.put(Void(w + .06, h, passage=False, depth=0, **k), u, z); hole(2.062, head - sill + .03, sill); hole(3.198, 6.393 + .06, 14.244, shape="round")          # the wall behind the pink field is open there too
    c.put(Door(2.062, head - sill, leaves=2, leaf=Leaf("gg", (.72,), stile=.19, kick=.12, handle="long"), transom=1.08, frame=.09, mat=OF, depth=.14, button=False, surround=(P.flat(.30, .035), PK), use="lobby"), m, sill)
    lo = 3.96 - .035
    c.put(DeepWindow(3.198, 6.393, shape="round", div_z=[3.96], lights={(0, 0): Fixed(4, [(1.39 - .07) / (lo - .07), (2.71 - .07) / (lo - .07)], stile=0, muntin=.06), (0, 1): Fixed(4, 2, stile=0)}, frame=.07, mullion=.07, muntin=.06, mat=OF, depth=.16,
                 use="hall"), m, 14.274)
    a = np.linspace(0, np.pi, 17); sp = 14.274 + 6.393 - 1.599
    with c.on(m) as p:
        for s in (-1, 1): p.box(s * 1.335, s * 1.50, -.022, 0, sill + .3, 13.42, MV, skip="B", lod=FINE); p.box(s * 1.032, s * 1.53, -.05, 0, sill - .06, sill + .32, PK, skip="B", lod=FINE)
        p.box(-1.335, 1.335, -.022, 0, head + .31, 13.42, MV, skip="B", lod=FINE); p.box(-2.12, 2.12, -.07, 0, 13.44, 14.26, PK, skip="B", lod=ALL)
        with p.at(tint=6) as l: l.letters(text, .36, PK, z=13.68, y=-.074, width=2.35)                                            # incised, only their shade is darker
        for x0, x1, z0, z1 in ((-1.5, -1.335, sill + .3, 13.42), (1.335, 1.5, sill + .3, 13.42), (-1.335, 1.335, head + .31, 13.42)): p.quad((x0, -.055, z0), (x1, -.055, z0), (x1, -.055, z1), (x0, -.055, z1), MV, lod=(1,))
        for s in (-1, 1):
            p.disc(s * 1.63, -.07, 13.85, .27, .02, PK, 16); p.box(s * 1.62, s * 2.46, -.16, 0, 18.76, 18.92, PK, skip="B", lod=MID); p.disc(s * 2.05, 0, 18.40, .16, .05, PK, 12)      # roundels, imposts, rosettes
            p.box(s * 2.49, s * 2.81, -.15, 0, 11.33, 12.12, FR, skip="B", lod=FINE); p.quad(*[(s * 2.65 + a_, -.155, zz) for a_, zz in ((-.135, 11.39), (.135, 11.39), (.135, 12.06), (-.135, 12.06))], "lamp_glow", lod=MID)
            for v in (-.09, .09): p.box(s * 2.65 + v - .009, s * 2.65 + v + .009, -.168, -.15, 11.36, 12.09, FR, skip="BTD", lod=FINE)
            for v in (11.50, 11.95): p.box(s * 2.65 - .15, s * 2.65 + .15, -.172, -.15, v - .009, v + .009, FR, skip="BLR", lod=FINE)
            p.mark("light", s * 2.65, -.35, 11.7, light="wall")
        p.surround(np.c_[np.cos(a) * 2.08, sp + np.sin(a) * 2.08], Profile(.20, 0).to(.20, .04).to(.13, .07).to(.05, .05).to(0, .02).to(0, 0), PK, lod=FINE); r = np.linspace(0, np.pi, 9)
        for i in range(8): (x0, z0), (x1, z1), (x2, z2), (x3, z3) = [(np.cos(t) * R, sp + np.sin(t) * R) for t, R in ((r[i], 1.99), (r[i], 2.28), (r[i + 1], 2.28), (r[i + 1], 1.99))]; p.quad((x0, -.07, z0), (x1, -.07, z1), (x2, -.07, z2), (x3, -.07, z3), PK, tint=138, lod=(1,))
    with f.on(u + mid, sill - .035) as p:
        with p.at(tint=STT, lod=MID) as r: r.steps(6.35, n, rise, run, ST, landing=platform, below=1.0, cheeks=dict(w=.38, h=.27, mat="stucco_white", cap=0, slope=True))
        y1, z1 = -(platform + run * (n - 1)), -n * rise
        with lasting(b): p.quad((-3.17, -platform, .04), (3.17, -platform, .04), (3.17, 0, .04), (-3.17, 0, .04), "stucco_white", lod=FAR); p.quad((-3.17, y1, z1), (3.17, y1, z1), (3.17, -platform, .04), (-3.17, -platform, .04), ST, tint=STT, lod=FAR)
        y1 = -(platform + run * (n - 1) + .22)
        with p.at(lod=FINE) as r: r.handrail([(-.28, -platform + .1, 0), (-.28, y1, -n * rise)], h=.9, r=.02, mat=FR, posts=[0, (platform + y1) / -2, -y1 - platform + .1], end=.14)
    return q


def relief_bay(f, u, z0, z1):
    """Carved pink field between two strips in the middle of a south end (the carving itself is only hinted at)."""
    f.put(Panel(1.5, z1 - z0, PK, .05, field=(PK, 1.1, z1 - z0 - .5)), u, z0)
    with f.on(u) as p:
        for s in (-1, 1): p.box(s * .75, s * 1.0, -.05, 0, z0 - .05, z1 + .1, PK, skip="B", lod=FINE)
        p.box(-1.05, 1.05, -.09, 0, z1 + .1, z1 + .28, PK, skip="B", lod=FINE); flush(p, -1.0, 1.0, z0 - .05, z1 + .28, PK, lod=(1,))


def old_wings(b):
    a = old_wing(b, "Anatomy", 2.40, 15.18, 0, 46.47, [(1.24, -1.17), (16.34, -1.17), (16.34, 47.9), (1.24, 47.9)], (1, 19.84)); low = Window(1.05, .9, lights={(0, 0): Louver()}, frame=.05, mat=FR, depth=.12, use="hall")
    c = a[1]; ys = [43.295 - 2.894 * k for k in range(7)] + [13.826 - 3.272 * k for k in range(4)]
    for z, w in ROWS: c.row(w, z, ys)
    for y in ys[7:]: c.put(low, y, 8.0)
    doors = [old_door(b, c, 19.84, "ANATOMY", 8.72, -.24, 1.87, 7, .123)]
    d = a[3]; ys = [46.5 - s for s in (2.85, 5.85, 8.85, 11.85, 15.0, 16.65, 19.8, 23.0, 26.2, 29.3, 30.9, 34.1, 37.0, 40.0, 42.95)]
    for z, w in OUTER: d.row(w, z, sorted(46.47 - y for y in ys))
    e = old_wing(b, "Physiology", 60.47, 73.27, .25, 46.47, [(59.31, -.92), (74.43, -.92), (74.43, 48.0), (59.31, 48.0)], (3, 46.47 - 19.8))
    c = e[3]; ys = [43.42 - 2.18 * k for k in range(9)] + [13.6, 10.3, 7.0, 3.8]
    for z, w in ROWS: c.row(w, z, [46.47 - y for y in ys])
    for y in ys[9:]: c.put(low, 46.47 - y, 8.0)
    doors.append(old_door(b, c, 46.47 - 19.8, "PHYSIOLOGY", 9.055, .1, 1.27, 9, .128, .275))
    d = e[1]; ks = range(-9, 10); us = [23.05 + 2.21 * k for k in ks]
    d.row(ROWS[0][1], ROWS[0][0], us)
    for z, w in OUTER[1:]: d.row(w, z, [u for k, u in zip(ks, us) if abs(k) > 1])
    d.put(Window(2.8, 5.7, Fixed(4, 4, stile=0, muntin=.05), mat=OF, frame=.08, depth=.16, use="hall"), 23.05, 11.5)
    for u in us[:4]: d.put(Window(1.272, 1.55, Sash(3, 1, 1, stile=.045), mat=OF, frame=.07, depth=.10, muntin=.024, use="lab"), u, 7.98)       # basement along the drive
    for u in (6.45, 15.25, 24.75, 34.0):
        with d.on(u, 10.0) as p: p.wall_light("flood")
    for g in (a[0], e[0]):
        m = g.L / 2; g.row(ROWS[0][1], ROWS[0][0], [m - 3.05, m, m + 3.05])
        for z, w in ROWS[1:]: g.row(w, z, [m - 3.05, m + 3.05])
        relief_bay(g, m, 10.85, 16.9)
    # short tablets in the pink belt near the ends of the court sides, down pipes from the gutter to the ground
    for f in (a[1], e[3]):
        with f.on() as p:
            for x0 in (.35, f.L - 2.15): flush(p, x0, x0 + 1.8, 18.23, 18.60, MV)
    for f, us in ((a[1], (15.53, 32.91, 41.66)), (e[3], (46.47 - 15.55, 46.47 - 31.7, 46.47 - 44.85)), (a[3], (4.7, 13.3, 33.0, 41.4)), (e[1], (4.15, 17.45, 28.4, 41.8))):
        for u in us:
            x, y = f.point(u, .5); g = float(b.ground(x, y)) - .1
            with f.on(u) as p:
                p.pipe([(0, -1.10, 21.93), (0, -1.06, 21.75), (0, -.10, 20.95), (0, -.10, 18.98), (0, -.16, 18.86), (0, -.16, 18.04), (0, -.10, 17.9), (0, -.10, g)], .05, FR, n=(6, 0, 0), caps=False)
                for z in (19.9, 16.4, 13.8, 11.6): p.box(-.075, .075, -.155, 0, z, z + .04, FR, skip="BTD", lod=FINE)
                p.quad((-.05, -.15, 20.95), (.05, -.15, 20.95), (.05, -1.1, 21.8), (-.05, -1.1, 21.8), FR, lod=(1,)); p.quad((-.05, -.15, g), (.05, -.15, g), (.05, -.15, 20.95), (-.05, -.15, 20.95), FR, lod=(1,))
    for f in (*a, *e):                                                     # by day nearly all of these windows are dark, three or four of thirty have a blind down (medicine/004, 028)
        for k, o in enumerate(f.ops):
            if o["op"].w == 1.272: o["use"] = ("library", "lab", "library", "library", "office", "library", "library")[(k // 2 * 3 + f.i) % 7]
    for w in (a, e): pictures(w, OLD)
    for w in doors: pictures(w, OLD, lift=.14)
    return a, e


# ================================================================================================ the new building
PLAIN = Fixed(stile=0)                                                     # glass set straight into the frame


def low_bay(f, u, bottom=10.5):
    """One bay of the court front, a niche 3.23 m wide over two storeys: tall ground floor window, metal strip, framed panel and the window of the second storey."""
    w = 3.23; kw = dict(mat=FR, frame=.07, mullion=.09, depth=.21); g = f.recess(Void(w, 21.194 - bottom, passage=False, depth=.34), u, bottom, mat=M); m = g.L / 2
    g.put(Window(w, 17.0 - bottom, PLAIN, div_x=[-.8, .8], div_z=[z - bottom for z in (11.95, 13.76, 15.32) if z > bottom + .6], use="lobby", **kw), m, bottom, floor=9.77); g.zone(17.0, 17.43, FR); g.zone(17.43, 18.43, PK); g.zone(18.43, 18.65, MW)
    with g.on(m) as p: flush(p, .15 - w / 2, w / 2 - .15, 17.57, 18.29, MW)
    g.put(Window(w, 2.544, PLAIN, div_x=[-.8, .8], div_z=[1.72], use="classroom", **kw), m, 18.65, floor=17.95)


def top_window(f, u, w=2.328, z=23.034, div=(0,)):
    """Window of the top storey, thirteen metres up, in a flat pink frame."""
    f.put(Window(w, 2.095, PLAIN, div_x=list(div), div_z=[1.4], depth=.20, frame=.07, mullion=.08, mat=FR, use="office"), u, z); a, e, t = w / 2, w / 2 + .09, z + 2.095
    with f.on(u) as p: flush(p, -e, e, z, t + .09, PK, lod=(1,)); flush(p, -e, -a, z, t, PK, lod=FINE); flush(p, a, e, z, t, PK, lod=FINE); flush(p, -e, e, t, t + .09, PK, lod=FINE)


def panel(f, u, w=2.25, z=26.71, h=.87):
    """White field in a pink frame, both in the plane of the frieze."""
    with f.on(u) as p: flush(p, -w / 2, w / 2, z, z + h, PK); flush(p, .15 - w / 2, w / 2 - .15, z + .135, z + h - .135, MW, k=2)
def narrow(f, u, z, w, h, **kw):
    """Tall narrow window in a flat pink frame."""
    f.put(Window(w, h, PLAIN, depth=.16, frame=.06, mat=FR, use="hall", lod2=False, **kw), u, z); a, e = w / 2, w / 2 + .08
    with f.on(u) as p: flush(p, -e, -a, z, z + h, PK); flush(p, a, e, z, z + h, PK); flush(p, -e, e, z + h, z + h + .08, PK)
LOUVRE = Window(2.45, .84, lights={(0, 0): Louver()}, frame=.07, mat=FR, depth=.16, lod2=False)


def plan(y, yc, yn, mid=()):
    """Outline of the block with the front at y; mid: the points between the two recessed strips."""
    return [(9.35, y), (AX - STRIP, y), (AX - STRIP, YR), *mid, (AX + STRIP, YR), (AX + STRIP, y), (66.29, y), (66.29, yc), (XE, yc), (XE, yn), (XC, yn), (XC, yc), (9.35, yc)]


def new_building(b):
    tops = [12.384 + 4.229 * k for k in range(3)]; lines = [P.belt(.18, .075), P.belt(.21, .10)]
    low = wall(b, plan(YL, YC, YN), BELT, mat=M, name="new building, lower"); low.zone(-5, 10.1, MV)
    mid, _ = twin(b, plan(YT, YC, YN), 26.65, "new building, top storey", z0=BELT - .05, mat=M)
    ring = plan(YT, YC, YN, [(AX - BLOCK, YR), (AX - BLOCK, YT), (AX + BLOCK, YT), (AX + BLOCK, YR)]); k = ring.index((XE, YN)) + 1
    top, far = twin(b, ring[:k] + [(NX1, YN), (NX1, NY), (NX0, NY), (NX0, YN)] + ring[k:], 27.9, "frieze", ((27.6, 28, PK),), z0=26.6, mat=M)
    for w in (top, far): w[13].gable((0, 28.6), (YN - NY, 29.31)); w[14].gable((0, 29.31), (NX1 - NX0, 29.31)); w[15].gable((0, 29.31), (YN - NY, 28.6))
    # ---- court side: three tall bays each side of the middle, windows of the top storey, narrow windows
    for d in tops: low_bay(low[0], AX - d - 9.35); low_bay(low[4], d - STRIP)
    for f, x in ((mid[0], 9.35), (mid[4], AX + STRIP)):
        for s in (-1, 1):
            for d in tops:
                if 0 < AX + s * d - x < f.L: top_window(f, AX + s * d - x)
            if 0 < AX + s * 24.985 - x < f.L: top_window(f, AX + s * 24.985 - x, 1.166)
    for s in (-1, 1): narrow(low[2], STRIP + s * 8.694, 18.67, .87, 2.5); narrow(mid[2], STRIP + s * 8.694, 23.034, .87, 2.095)
    low.band(22.42, lines[0], PK, lod=FINE); low.band(22.66, lines[1], PK, lod=FINE); face(low, 22.42, BELT, .10, PK)
    for a, c in (((9.35, YL), (AX - STRIP, YT)), ((AX + STRIP, YL), (66.29, YT))): b.poly([(a[0], a[1], BELT), (c[0], a[1], BELT), (c[0], c[1] + .01, BELT + .02), (a[0], c[1] + .01, BELT + .02)], PK, lod=MID)
    # ---- gables, for the most part behind the pavilions
    u = lambda y: YC - y; top_window(mid[11], u(52.85)); top_window(mid[11], u(71.5), 1.166); top_window(mid[5], 52.15 - YT, 1.166)
    panel(top[19], u(52.85)); panel(top[19], u(71.5), 1.5); panel(top[9], 52.15 - YT, 1.5)
    # ---- north side
    top_window(mid[8], XE - AX, 4.74, div=(-1.18, 0, 1.18))
    for s in (-1, 1):
        for d in (7.05, 11.28, 15.51): x = AX + s * d; top_window(mid[8], XE - x); (top[12] if s > 0 else top[16]).put(LOUVRE, (XE if s > 0 else NX0) - x, 26.71)
        k = 6 if s > 0 else 10; narrow(mid[k], 3.4, 23.15, .94, 1.95); narrow(low[k], 3.4, 15.26, .94, 5.47, div_z=[1.7, 3.5])
    # ---- frieze and foot of the cornice
    belt(top, 26.5, P.belt(.2, .07))
    for d in tops + [24.7]: panel(top[0], AX - d - 9.35); panel(top[8], d - STRIP)
    for v in (-3.8, 0, 3.8): panel(top[4], BLOCK + v)
    for k in (2, 6): panel(top[k], top[k].L / 2, 1.1)
    pictures(mid, M); pictures(top, M)
    # ---- the middle block with its flat arch
    n = wall(b, [(AX - BLOCK, YR), (AX - BLOCK, YM), (AX + BLOCK, YM), (AX + BLOCK, YR)], 26.9, mat=M, closed=False, name="middle block")
    n.band(22.42, lines[0], PK, lod=FINE); n.band(22.66, lines[1], PK, lod=FINE); face(n, 22.42, BELT, .10, PK, gaps=[(1, BLOCK - 4.518, BLOCK + 4.518)]); belt(n, 26.56, Profile().by(.05).by(0, .17).by(.07).by(0, .19).by(-.02, .02))
    level(b, [(AX - BLOCK, YM), (AX + BLOCK, YM), (AX + BLOCK, YR), (AX - BLOCK, YR)], 26.94, PK, lod=MID)
    arch(b, n[1], BLOCK)
    # ---- down pipes
    for s in (-1, 1):
        for d in (9.995, 23.24):
            x = AX + s * d; f = mid[0] if s < 0 else mid[4]
            with f.on(f.u_of(x, YT)) as p: drain(p, max(b.ground(x, YL - .3), 9.7) - .1, YT - YL)
    for f, x, y in ((mid[8], 18.45, YN), (mid[8], 34.08, YN), (mid[8], 40.74, YN), (mid[6], 60.3, YC), (mid[11], 9.35, 74.1)):
        q = f.point(f.u_of(x, y), .4)
        with f.on(f.u_of(x, y)) as p: drain(p, b.ground(*q) - .1, dx=-.28 if x == 40.74 else 0)
    with mid[11].on(u(50.4)) as p: drain(p, LINK + .02)
    return low, mid, top


def arch(b, f, m):
    """Segment arch 9.04 m wide in the middle block: a deep opening from the roof terrace to the crown, two pink pillars, windows 2 | 3 | 2, a closed strip and the terrace windows."""
    hw, z0, sp, cr, d = 4.518, 17.7, 24.530, 25.445, .55
    f.put(Void(2 * hw, cr - z0, passage=False, shape="segment", rise=cr - sp, depth=d, segs=(20, 8, 6)), m, z0)
    R = ((hw ** 2) + (cr - sp) ** 2) / 2 / (cr - sp); zc = cr - R; head = lambda x: zc + np.sqrt(R * R - np.asarray(x, float) ** 2)
    with f.on(m) as p:
        # ring of veined stones round the arch, in the plane of the wall
        ro = 26.021 - zc; e = 5.042; top = lambda x: zc + np.sqrt(ro * ro - x * x); k = 24.879 - top(e)
        for l, y, c in ((FINE, -.005, 17), ((1,), -.03, 7)):
            xs = np.linspace(-hw, hw, c); xo = np.linspace(-e, e, c); o = np.c_[xo, top(xo) + k * (np.abs(xo) / e) ** 2]; p.poly([(x, y, z) for x, z in np.r_[np.c_[xs, head(xs)], o[::-1]]], MV, lod=l)
            for s in (-1, 1): p.quad(*[(s * x, y, z) for x, z in ((hw, BELT + .02), (e, BELT + .02), (e, 24.879), (hw, sp))][::s], MV, lod=l)
        # behind it: frames and glass of the top storey, cut to the arch
        xs = np.linspace(-hw, hw, 17); W = Polygon(np.r_[[(-hw, 22.87), (hw, 22.87)], np.c_[xs, head(xs)][::-1]]).buffer(.02, join_style="mitre"); fr = W.buffer(-.09, join_style="mitre"); holes = []
        for c in ((-hw, -3.33, -2.23), (-1.51, -.72, .72, 1.51), (2.23, 3.33, hw)):
            for i, (x0, x1) in enumerate(zip(c[:-1], c[1:])):
                x0 += 0 if x0 == -hw else (.09 if i == 0 else .045); x1 -= 0 if x1 == hw else (.09 if i == len(c) - 2 else .045)
                for a, t in ((22.95, 24.385), (24.475, 26)): holes += [ring_of(g) for g in parts(fr.intersection(rect(x0, a, x1, t)))]
        frame_plate(p, ring_of(W), holes, d, .06, FR, lod=FINE); few = ring_of(W.simplify(.06)); p.poly([(x, d, z) for x, z in few], FR, lod=(1,))
        with p.at(room=77, use="classroom", floor=22.1):
            for i, h in enumerate(holes): p.pane(h, d + .06, GLASS, lod=FINE, k=i * 1.7); p.pane(ring_of(Polygon(h).simplify(.05)), d - .035, GLASS, lod=(1,), k=i * 1.7)
            p.pane(few, d - .1, GLASS, lod=FAR)
        for s in (-1, 1):
            p.box(s * 1.51, s * 2.23, d - .30, d, z0, 25.35, PK, skip="BTD", lod=ALL); p.box(s * 2.23, s * 2.36, d - .14, d, z0, 25.3, PK, skip="BTD", lod=FINE); p.box(s * 1.51, s * 1.38, d - .14, d, z0, 25.35, PK, skip="BTD", lod=FINE)
        for x0, x1 in ((-hw, -2.23), (-1.51, 1.51), (2.23, hw)):
            p.box(x0, x1, d - .22, d, 22.42, 22.60, PK, skip="BLRD", lod=FINE); p.box(x0, x1, d - .25, d, 22.66, 22.87, PK, skip="BLR", lod=MID); p.quad((x0, d - .14, 21.65), (x1, d - .14, 21.65), (x1, d - .14, 22.66), (x0, d - .14, 22.66), PK); p.box(x0, x1, d - .16, d, 21.2, 21.65, FR, skip="BLR", lod=MID)
    w = wall(b, [(AX - hw - .1, YM + d), (AX + hw + .1, YM + d)], 21.3, z0=17.6, mat=MW, closed=False, name="terrace front", shadow=False)[0]; c = w.L / 2
    for x, wd, k in ((-3.4, 2.1, 1), (-.95, .95, 0), (1.19, .52, 0), (3.4, 2.1, 1)): w.put(Window(wd, 1.95, PLAIN, div_x=[0] if k else [], depth=.04, frame=.07, mat=FR, use="office", lod2=bool(k)), c + x, 19.25)
    w.put(Door(1.24, 3.0, leaves=1, leaf=Leaf("g", (), stile=.13), transom=.5, frame=.05, mat=FR, depth=.05, mark=False, reader=False), c + .28, 18.2)


def new_roof(b):
    """Low hipped roof of red tile with a sunken flat strip on top; a gap in the north eave gives light and air to the plant rooms."""
    ring = [(7.75, 48.05), (67.88, 48.05), (67.88, 76.24), (7.75, 76.24)]; z = 27.92; k = np.tan(np.radians(22.6)); q = [(17.9, 58.2), (57.7, 58.2), (57.7, 66.1), (17.9, 66.1)]; notch = [(NX0, NY), (NX1, NY), (NX1, 77), (NX0, 77)]
    b.roof(ring, z=z, pitch=22.6, to=32.1, deck="roof_membrane", holes=[notch, q], name="new roof", tiles=False, caps=False); run = (32.1 - z) / k; D = [(7.75 + run, 48.05 + run), (67.88 - run, 48.05 + run), (67.88 - run, 76.24 - run), (7.75 + run, 76.24 - run)]
    for c, e in zip(ring, D): b.pipe([(*c, z + .04), (*e, 32.12)], .12, "roof_tile", n=(8, 3, 0), caps=False)
    flat(b, q, 31.5, STRIP_ROOF, MID)
    for i in range(4): (x0, y0), (x1, y1) = q[i], q[(i + 1) % 4]; b.quad((x1, y1, 31.5), (x0, y0, 31.5), (x0, y0, 32.12), (x1, y1, 32.12), "metal_panel_light", lod=MID)
    b.sweep(q, Profile(-.12, 0).to(.14, 0).to(.14, .1).to(-.12, .1).to(-.12, 0), FR, z=32.08, closed=True, lod=MID)
    # soffit, box gutter and the ends of the eave at the gap in the north side
    fr = Polygon(ring).difference(Polygon(notch)).difference(Polygon(plan(YT, YC, YN)))
    for g in parts(fr.simplify(.01)): level(b, ring_of(g), 27.86, FR, down=True, lod=MID)
    path = [(NX0, 76.24), (7.75, 76.24), (7.75, 48.05), (67.88, 48.05), (67.88, 76.24), (NX1, 76.24)]
    b.sweep(path, Profile(0, -.16).to(.085, -.16).to(.085, -.02), "metal_panel_light", z=z, lod=FINE, min_out=(0, 0, 0)); b.sweep(path, Profile(.085, -.02).to(.14, .03).to(.16, .15).to(.02, .15).to(0, .04), FR, z=z, lod=FINE, min_out=(0, 0, 0))
    b.sweep(path, Profile(0, -.16).to(.12, -.16).to(.12, -.02), "metal_panel_light", z=z, lod=(1,), min_out=(0, 0, 0)); b.sweep(path, Profile(.12, -.02).to(.16, .15).to(0, .15).to(0, -.1), FR, z=z, lod=(1,), min_out=(0, 0, 0)); b.sweep(path, Profile(-.04, -.08).to(0, -.16).to(0, .04).to(-.04, .04), FR, z=z, lod=FINE, min_out=(0, 0, 0))
    for x, s in ((NX0, 1), (NX1, -1)): side = [(x, 76.24, 27.76), (x, YN, 27.76), (x, YN, z + (76.24 - YN) * k), (x, 76.24, z)]; b.poly(side[::-s], "metal_panel_light", lod=MID)
    level(b, [(NX0, NY), (NX1, NY), (NX1, YN), (NX0, YN)], 26.66, "roof_gravel_dark", tint=60); b.box(NX0 - .1, NX1 + .1, YN - .12, YN + .03, 26.6, 26.8, "metal_panel_light", skip="D", lod=MID)
    # broad flat brackets under the soffit
    def bracket(x, y, rot):
        with b.at(x, y, 27.86, rot=rot) as p:
            p.box(-.625, .625, -1.15, 0, -.15, 0, FR, skip="BT", lod=FINE); p.poly([(-.45, -.98, -.156), (-.45, -.17, -.156), (.45, -.17, -.156), (.45, -.98, -.156)], FR, tint=100, lod=FINE)
            p.quad((-.625, 0, -.17), (.625, 0, -.17), (.625, -1.15, -.17), (-.625, -1.15, -.17), FR, tint=116, lod=(1,))
    for s in (-1, 1):
        for d in (2.0, 6.05, 10.27, 14.5, 18.73, 22.96, 27.2): bracket(AX + s * d, YT, 0)
        for x in (10.9, 14.0, 17.1, 20.2, 24.43, 28.66, 32.89): bracket(AX + s * (AX - x), YC if x < XC else YN, 180)
        for y in (51.0, 54.8, 58.45, 62.1, 65.75, 69.4, 73.2): bracket(9.35 if s < 0 else 66.29, y, s * 90)
    # on the flat strip: skylights and the flag mast; white stair head in the tiles east of it: a broad white rim round a sunken roof (medicine/044, lidar, aerial photograph)
    for x, w, d in LIGHTS: roof_light(b, x, 62.15, w, d)
    b.pipe([(37.8, 65.4, 31.5), (37.8, 65.4, 39.1)], .05, "aluminium", n=(6, 3, 0), caps=False, lod=MID); outlets(b, 31.5, (23.1, 62.2), (34.6, 62.2), (43.1, 62.2), (53.1, 62.2), turn=True)
    for x, y, h in ((18.25, 63.35, 1.95), (18.65, 63.6, 2.2)): b.pipe([(x, y, 31.5), (x, y, 31.4 + h), (x - .08, y + .07, 31.5 + h), (x - .34, y + .28, 31.5 + h), (x - .42, y + .35, 31.32 + h)], .055, "metal_panel_dark", n=(6, 3, 0), caps=False, lod=MID)      # two pipes with bent heads in the north-west corner, a cable in a tube from their foot
    b.pipe([(18.65, 63.6, 31.56), (18.95, 63.95, 31.55), (19.4, 64.05, 31.55), (19.85, 63.9, 31.55)], .04, "metal_panel_dark", n=(4, 0, 0), caps=False, lod=FINE)
    x0, x1, y0, y1 = HEAD; b.box(x0, x1, y0, y1, 29.4, 33.0, "stucco_white", skip="TD"); r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; i = [(x0 + .72, y0 + .72), (x1 - .72, y0 + .72), (x1 - .72, y1 - .72), (x0 + .72, y1 - .72)]
    level(b, r, 33.0, SHEET, holes=[i], tint=215, lod=MID); flat(b, i, 32.58, STRIP_ROOF, MID)
    for a, c in zip(i, i[1:] + i[:1]): b.quad((*c, 32.58), (*a, 32.58), (*a, 33.0), (*c, 33.0), "stucco_white", lod=MID)


STRIP_ROOF, EAST_ROOF, WEST_ROOF, LINK_ROOF = ("roof_gravel", 0), ("roof_gravel", 0), ("roof_gravel_dark", 200), ("roof_membrane", 92)             # material and tint, from the aerial photograph of 2025
LIGHTS = ((26.6, 3.45, 3.1), (31.9, 3.45, 3.1), (40.7, 3.45, 3.1), (43.8, 1.3, 1.8), (48.85, 3.45, 3.1)); HEAD = (58.9, 63.1, 59.1, 63.1)                      # skylights on the strip: middle x, length, depth; stair head


def roof_light(b, x, y, w, d):
    """White ribbed skylight: upright sides 0.75 m high on a dark curb, a nearly flat top with a low ridge from east to west (medicine/044, lidar)."""
    z0, z1, z2, W = 31.62, 32.27, 32.27 + .1 * d, "insulation_white"; a, h = w / 2, d / 2
    with b.at(x, y, 0) as p:
        p.box(-a - .06, a + .06, -h - .06, h + .06, 31.5, z0, "metal_panel_dark", skip="D", lod=FINE)
        for s in (-1, 1): p.poly([(s * a, -s * h, z0 - .12), (s * a, s * h, z0 - .12), (s * a, s * h, z1), (s * a, 0, z2), (s * a, -s * h, z1)], W, tint=200, lod=MID); p.quad((s * a, s * h, z0 - .12), (-s * a, s * h, z0 - .12), (-s * a, s * h, z1), (s * a, s * h, z1), W, tint=225, lod=MID)
        for s in (-1, 1): p.quad(*[(s * u, s * v, z) for u, v, z in ((a, h, z1), (-a, h, z1), (-a, 0, z2), (a, 0, z2))], W, tint=250, lod=MID)
        n = round(w / .34)
        for k in range(n + 1):                                                                     # ribs: two narrow faces each, over the top and down the south side
            u = -a + .03 + (w - .06) * k / n
            for v0, r0, v1, r1 in ((-h, z1, 0, z2), (0, z2, h, z1)): p.quad((u - .03, v0, r0 + .03), (u + .03, v0, r0 + .03), (u + .03, v1, r1 + .03), (u - .03, v1, r1 + .03), "aluminium", tint=150, lod=FINE)
            p.quad((u - .03, -h - .03, z0), (u + .03, -h - .03, z0), (u + .03, -h - .03, z1 + .03), (u - .03, -h - .03, z1 + .03), "aluminium", tint=150, lod=FINE)


# ================================================================================================ entrance bay in the court
def sconce(p, x, z):
    """Wall lamp of the free piers: a curved metal shield that throws its light up the marble."""
    with p.at(x, 0, z) as q:
        q.slab([(-.10, -.42), (-.34, -.22), (-.43, -.03), (-.50, .35), (-.487, .35), (-.416, -.02), (-.33, -.205), (-.10, -.405)], -.21, .21, FR, lod=FINE); q.box(-.18, .18, -.16, 0, -.25, .20, FR, skip="B", lod=FINE)
        q.quad((-.15, -.155, .204), (.15, -.155, .204), (.15, -.01, .204), (-.15, -.01, .204), "lamp_glow", lod=FINE); q.quad((-.21, -.10, -.42), (.21, -.10, -.42), (.21, -.43, -.03), (-.21, -.43, -.03), FR, lod=(1,)); q.quad((-.21, -.43, -.03), (.21, -.43, -.03), (.21, -.50, .35), (-.21, -.50, .35), FR, lod=(1,))
        q.mark("light", 0, -.30, .45, light="wall")


# the letters of SCHOOL OF MEDICINE: place of the middle from the axis and width, measured one by one (medicine/001)
INSCRIPTION = [("S", -4.108, .313), ("C", -3.609, .344), ("H", -3.062, .373), ("O", -2.505, .387), ("O", -1.962, .387), ("L", -1.515, .271), ("O", -.676, .387), ("F", -.236, .264), ("M", .856, .691), ("E", 1.558, .288), ("D", 2.059, .382), ("I", 2.474, .144), ("C", 2.894, .341),
               ("I", 3.342, .136), ("N", 3.821, .388), ("E", 4.330, .291)]


def entrance_bay(b):
    ends = lambda y: [(AX - 7.822, y), (AX - 7.822, 43.31), (AX - 6.737, 42.524), (AX + 6.737, 42.524), (AX + 7.822, 43.31), (AX + 7.822, y)]
    n = wall(b, ends(YM), 18.5, mat=M, closed=False, name="entrance bay"); f = n[2]; m = f.L / 2; n.zone(-5, 10.1, MV); belt(n, 18.31, P.belt(.19, .07))
    w = Window(2.274, 6.195, PLAIN, div_x=[0], div_z=[1.56, 3.36, 5.02], depth=.19, frame=.08, mullion=.11, mat=FR, use="lobby")
    for x in (-3.45, 0, 3.45): f.put(w, m + x, 10.372, floor=9.77, room=41)
    with f.on(m) as p:
        p.box(-4.92, 4.92, -.16, 0, 10.10, 10.37, MW, skip="B", lod=ALL)                                                             # white sill slab
        for x in (-3.45, 0, 3.45): flush(p, x - 1.42, x + 1.42, 16.60, 16.96, MV)                                                    # veined lintels
        p.box(-4.893, 4.893, -.05, 0, 16.97, 17.17, PK, skip="B", lod=MID); p.box(-4.893, 4.893, -.022, 0, 17.17, 18.31, MP, skip="B", lod=FINE); p.quad((-4.893, -.05, 17.17), (4.893, -.05, 17.17), (4.893, -.05, 18.31), (-4.893, -.05, 18.31), MP, lod=(1,))
        for x in (-3.445, -1.2, 1.2, 3.445): p.quad((x - .003, -.027, 17.18), (x + .003, -.027, 17.18), (x + .003, -.027, 18.30), (x - .003, -.027, 18.30), "paint_grey", lod=FINE)
        for t, x, wd in INSCRIPTION: p.letters(t, .53 if t in "SM" else .37, "paint_grey", x=x, z=17.44, y=-.026, width=wd, font="cmr10")
    # open screen over it, set back by a third of a metre; one sees the sky through its bronze grilles
    ring = lambda a, y0, c, y1, y: [(AX - a, y), (AX - a, y0), (AX - c, y1), (AX + c, y1), (AX + a, y0), (AX + a, y)]; scr, YE = (lambda y: ring(7.47, 43.64, 6.41, 42.87, y)), 48.27; inner = ring(7.02, 43.87, 6.265, 43.32, YE)
    c = wall(b, scr(YE), 19.69, z0=18.45, mat=M, closed=False, thick=.45, inner=M, name="screen", shadow=False, lod=MID); wall(b, scr(YE), 19.69, z0=18.45, mat=M, closed=False, name="screen, from afar", shadow=False, lod=FAR)
    level(b, ends(YE)[:3] + scr(YE)[2::-1], 18.5, MV); level(b, scr(YE)[:2:-1] + ends(YE)[3:], 18.5, MV); level(b, [ends(YE)[2], ends(YE)[3], scr(YE)[3], scr(YE)[2]], 18.5, MV)          # ledge on the pink belt
    def grille(p):
        q = lambda x0, x1, z0, z1, y0=.20, y1=.25, skip="", lod=FINE: p.box(x0, x1, y0, y1, z0, z1, FR, skip=skip, lod=lod)
        q(-1.14, 1.14, 0, .06, skip="LRD"); q(-1.14, 1.14, .86, .93, skip="LR"); q(-.035, .035, .06, .86, skip="TD")
        for s in (-1, 1): q(*sorted((s * 1.14, s * 1.09)), .06, .86, skip="TD" + ("L" if s < 0 else "R"))
        for x in (-.64, -.50, .50, .64): q(x - .014, x + .014, .06, .86, .21, .24, "TD")
        for z in (.18, .72): q(-1.09, 1.09, z - .014, z + .014, .205, .235, "LR")
    v = Void(2.28, .985, passage=False, depth=.45, extra=grille); spots = [(c[2], m2 + x) for m2 in (c[2].L / 2,) for x in (-3.45, 0, 3.45)] + [(c[0], YE - 45.98), (c[4], 45.98 - 43.64)]
    for f, u in spots:
        f.put(v, u, 18.69)
        with f.on(u) as p:                                                                                                       # field of veined marble round each opening, with fine joints at its edges
            for x0, x1, z0, z1 in ((-1.41, 1.41, 18.5, 18.69), (-1.41, -1.14, 18.69, 19.69), (1.14, 1.41, 18.69, 19.69)): flush(p, x0, x1, z0, z1, MV, tint=100, lod=FINE)
            for x in (-1.41, 1.41): p.quad((x - .006, -.008, 18.5), (x + .006, -.008, 18.5), (x + .006, -.008, 19.69), (x - .006, -.008, 19.69), "paint_charcoal", lod=FINE)
    with c[2].on(c[2].L / 2) as p:
        for x in (-1.725, 1.725): p.quad((x - .007, -.004, 18.72), (x + .007, -.004, 18.72), (x + .007, -.004, 19.52), (x - .007, -.004, 19.52), "paint_charcoal", lod=FINE)          # slot in the middle of the two piers
    level(b, ends(YM), 17.9, "paver_pale", tint=170)
    for s in (-1, 1): x, xs = AX + s * 7.822, AX + s * 7.47; b.box(*sorted((x, x - s * .40)), YE, YM, 17.9, 18.5, M, skip="FBD", lod=MID); b.box(*sorted((xs, xs - s * .44)), 47.82, YE, 18.4, 19.69, M, skip="FD", lod=MID)      # parapet from the screen to the building
    b.extrude(ccw(scr(YE) + inner[::-1]), 19.69, 20.13, FR, bottom=True, lod=MID)                                                                                                       # metal lintel
    slab = [(AX - 8.17, 48.26), (AX - 8.17, 42.81), (AX - 7.122, 42.24), (AX + 7.122, 42.24), (AX + 8.17, 42.81), (AX + 8.17, 48.26)]; u = ccw(slab + [(AX + 5.9, 48.26), (AX + 5.9, 44.6), (AX - 5.9, 44.6), (AX - 5.9, 48.26)]); b.extrude(u, 20.13, 20.45, FR, top=False, bottom=True, lod=MID); level(b, u, 20.45, SHEET, tint=170, lod=MID); b.extrude(ccw(slab), 19.69, 20.45, FR, lod=FAR)
    for x in (-6.35, -2.35, 1.9, 5.7): b.box(AX + x - .45, AX + x + .45, 42.33, 43.0, 20.0, 20.14, FR, skip="TB", lod=FINE)
    for s in (-1, 1):
        for y in (44.2, 47.0): b.box(AX + s * 8.05, AX + s * 7.4, y - .45, y + .45, 20.0, 20.14, FR, skip="TB", lod=FINE)
        with b.at(AX + s * 5.2, 48.55, 0) as p: sconce(p, 0, 20.95)
        side_entrance(b, s)


def side_entrance(b, s):
    """Free marble pier, slot window, metal canopy and the glass box with the door, left (s = -1) and right of the bay."""
    f = wall(b, both(s, (7.822, 45.6), (9.2, 45.6)), 17.2, mat=FR, closed=False, name="slot window", shadow=False)[0]; x = (AX + s * 8.424) - f.a[0]; f.zone(-5, 9.86, MV); f.zone(9.86, 10.22, MW)
    f.put(Window(1.18, 6.40, PLAIN, div_z=[3.33], depth=.05, frame=.05, mullion=.20, mat=FR, use="lobby"), x, 10.24, floor=9.77, room=41)
    with f.on(x) as p: p.box(-.6, .6, -.13, 0, 10.02, 10.22, MW, skip="B", lod=FINE)
    p0, p1 = sorted((AX + s * 9.026, AX + s * 10.674)); q = wall(b, [(p0, 44.526), (p1, 44.526), (p1, 47.35), (p0, 47.35)], 16.95, mat=MV, name="free pier"); belt(q, 16.94, P.band(.04, .19)); level(b, [(p0 - .04, 44.486), (p1 + .04, 44.486), (p1 + .04, 47.35), (p0 - .04, 47.35)], 17.13, PK, lod=MID)
    with q[0].on((p1 - p0) / 2 - s * .13) as p: sconce(p, 0, 12.9)
    # metal box over the pier, upper canopy
    r = sorted((AX + s * 7.82, AX + s * 10.55)); b.box(r[0], r[1], 44.85, YL, 17.13, 17.98, FR, skip="BT", lod=ALL); r = sorted((AX + s * 7.83, AX + s * 11.295)); b.box(r[0], r[1], 43.79, YL, 17.98, 18.34, FR, top=SHEET, skip="B", lod=ALL)
    c = AX + s * 9.4; b.box(c - .6, c + .6, 43.95, 44.85, 17.84, 17.98, FR, skip="TB", lod=FINE)
    # glass box
    g = wall(b, both(s, (10.674, 47.10), (14.10, 47.10), (14.10, YL)), 16.62, mat=FR, closed=False, name="glass box", shadow=False); front = g[0] if s > 0 else g[1]; side = g[1] if s > 0 else g[0]; k = .065; w = front.L - k - .02; m = (k + front.L - .02) / 2 if s < 0 else (front.L - k + .02) / 2
    front.put(Door(w, 2.32, leaves=1, leaf=Leaf("gg", (.62,), stile=.15, kick=.24, handle="long", hand="left" if s > 0 else "right"), side=.98, side_light=Fixed(1, [.30], stile=.04, muntin=.05), frame=.06, mullion=.17, mat=FR, depth=.06, button=True, use="lobby"), m, 9.79, floor=9.77, room=42)
    front.put(Window(w, 4.485, PLAIN, div_x=[-.655, .655], div_z=[1.585, 3.295], depth=.06, frame=.05, mullion=.13, mat=FR, use="lobby"), m, 12.125, floor=9.77, room=42)
    side.put(Window(side.L - k - .02, 6.45, PLAIN, div_z=[.62, 2.19, 3.93, 5.62], depth=.06, frame=.05, mullion=.09, mat=FR, use="lobby"), (k + side.L - .02) / 2 if s > 0 else (side.L - k + .02) / 2, 10.12, floor=9.77, room=42); side.zone(-5, 10.12, MW)
    r = sorted((AX + s * 10.67, AX + s * 14.16)); b.box(r[0], r[1], 47.04, YL, 16.60, 17.12, FR, skip="BT", lod=ALL); r = sorted((AX + s * 10.67, AX + s * 14.327)); b.box(r[0], r[1], 46.50, YL, 17.10, 17.36, FR, skip="BT", lod=MID)
    r = both(s, (10.67, 46.50), (14.327, 46.50), (14.327, YL), (10.67, YL)); i = both(s, (10.95, 47.3), (13.35, 47.3), (13.35, YL - .15), (10.95, YL - .15)); level(b, r, 17.36, SHEET, holes=[ccw(i)], tint=170, lod=MID); flat(b, i, 17.20, ("roof_membrane", 150), MID)          # its roof lies sunken behind a broad edge
    for a, c in zip(ccw(i), ccw(i)[1:] + ccw(i)[:1]): b.quad((*c, 17.20), (*a, 17.20), (*a, 17.36), (*c, 17.36), SHEET, lod=FINE)
    with b.at(AX + s * 12.34, 46.12, 9.785) as p: p.box(-.825, .825, -.94, .93, -.02, .008, "sign_dark", skip="D", lod=MID)                # dark mat
    b.mark("light", AX + s * 12.36, 46.75, 16.5, d=(0, 0, -1), light="canopy")


# ================================================================================================ pavilions and links
ROWS_C = (11.93, 13.21, 13.82, 15.32, 16.90, 17.90, 18.67, 20.25, 20.90); SHUT_C = (2, 5, 6, 8, 9)          # transoms and closed rows of the links on the court side
ROWS_S = (12.32, 13.85, 15.55, 17.1, 18.05, 18.75, 20.45, 21.05); SHUT_S = (4, 5, 7, 8)                      # the same on the street side
ROWS_N = (14.6, 16.35, 17.0, 17.9, 18.7, 20.25, 20.8, 21.5); SHUT_N = (0, 3, 4, 7, 8)                        # the glass bays on the north side
ROWS_SE = (14.6, 16.2, 16.9, 17.6, 18.55, 19.35, 20.9, 21.55, 22.12); SHUT_SE = (4, 5, 9)                    # and the one in the south-east corner (medicine/044)


def glass(b, a, c, z0, z1, us, rows, shut, name, *, zones=(), few=(), use="hall", room=60, foot=None, top=None, u0=.02, u1=None, panel=OL, **kw):
    """One glazed side of a link, box or bay from a to c: the whole curtain wall near by; in the middle view a flat picture of it with the uprights `few`, or only its panes on a metal wall,
    as in the far view. zones: marble below. Returns the near wall and the far one."""
    r = []
    for lod in (FINE, COARSE):
        f = wall(b, [a, c], (top or z1 + .03), z0=foot, mat=FR, closed=False, name=name + ("" if lod is FINE else ", from afar"), lod=lod, shadow=False)[0]; e = f.L - .02 if u1 is None else u1; r.append(f)
        for z in zones: f.zone(*z)
        if lod is FINE: glazed(f, u0, e, z0, z1, us, rows, shut, use=use, closed_mat=panel, **kw); continue
        zs = [z0, *rows, z1]; k = 0
        with f.on() as p, p.at(room=room, use=use, floor=9.77) as q:
            if few: p.put(Curtain(e - u0, z1 - z0, cuts(u0, e, few), cuts(z0, z1, rows), cap=(.07, .1), hcap=(.05, .05), mat=FR, glass=GLASS, spandrel=shut, spandrel_mat=panel).painted(FR, 128, 1), (u0 + e) / 2, 0, z0, room=room, use=use, floor=9.77, lod=(1,), col=False, marks=False)
            while k < len(zs) - 1:
                j = k
                while j < len(zs) - 2 and ((j + 1) in shut) == (k in shut): j += 1
                if k not in shut:
                    for l, y in (((1,), -.03), (FAR, -.13))[bool(few):]: q.pane([(u0 + .06, zs[k] + .04), (e - .06, zs[k] + .04), (e - .06, zs[j + 1] - .04), (u0 + .06, zs[j + 1] - .04)], y, GLASS, lod=l)
                k = j + 1
    return r


def west_pavilion(b):
    ring = [(0, 55.03), (9.35, 55.03), (9.35, 69.87), (0, 69.87), (0, 69.17), (-.33, 69.17), (-.33, 55.73), (0, 55.73)]; low = wall(b, ring, 22.63, mat=M, name="west pavilion"); f = low[5]; low.zone(-5, 9.98, MV); belt(low, 22.45, P.belt(.16, .06))
    R = [(0, 55.6), (9.35, 55.6), (9.35, 69.5), (0, 69.5)]; up, _ = twin(b, R, 26.6, "west pavilion, top", z0=22.6, mat=M); belt(up, 22.66, P.belt(.3, .10)); level(b, ring, 22.66, PK, lod=MID)
    for y in (66.11, 62.46, 58.79):
        top_window(up[3], 69.5 - y, 2.05)
        g = f.recess(Void(3.09, 11.3, passage=False, depth=.33), 69.17 - y, 10.0, mat=M); m = g.L / 2
        g.put(Window(2.45, 6.68, PLAIN, div_x=[0], div_z=[1.78, 3.48, 5.23], depth=.10, frame=.07, mullion=.10, mat=FR, use="lobby"), m, 10.02, floor=9.77)
        with g.on(m) as p: flush(p, -1.545, 1.545, 17.10, 18.47, PK); flush(p, -1.395, 1.395, 17.25, 18.32, MW, k=2)
        g.put(Window(2.45, 2.31, PLAIN, div_x=[0], div_z=[1.51], depth=.10, frame=.07, mullion=.10, mat=FR, use="classroom"), m, 18.69, floor=17.95)
    top_window(up[0], 5.17, 2.34); top_window(up[2], 9.35 - 5.17, 2.34)
    pictures(up, M); cap_roof(b, R, (0, 2, 3), up, WEST_ROOF); outlets(b, 26.62, (4.8, 61.9))
    with b.at(0, 68.9, 0, rot=-90) as p:
        g = max(9.0, b.ground(-.6, 68.9)) - .1; p.pipe([(0, -.05, 27.0), (0, -.14, 26.9), (0, -.14, 23.2), (0, -.43, 22.8), (0, -.43, g)], .055, FR, n=(6, 0, 0), caps=False)
        p.quad((-.055, -.19, 23.2), (.055, -.19, 23.2), (.055, -.19, 27.0), (-.055, -.19, 27.0), FR, lod=(1,)); p.quad((-.055, -.48, g), (.055, -.48, g), (.055, -.48, 23.0), (-.055, -.48, 23.0), FR, lod=(1,))


def cap_roof(b, ring, sides, up, roof):
    """Top of the pavilions: pink moulding, set-back dark strip with small posts, thin projecting metal cap with a light upper face 0.57 m wide, inside it the gravel roof, half a metre lower."""
    grow = lambda d: ccw(np.array(Polygon(ring).buffer(d, join_style="mitre").exterior.coords)[:-1]); inn, out, hole = grow(-.22), grow(.12), grow(-.45)
    belt(up, 26.5, P.belt(.25, .08), sides=sides); b.extrude(inn, 26.6, 27.02, OL, top=False, lod=MID); level(b, ring, 26.74, PK, holes=[inn], lod=MID); b.extrude(out, 27.0, 27.2, FR, holes=[hole], top=False, bottom=True, lod=FINE); b.extrude(out, 27.0, 27.2, FR, top=False, lod=(1,))
    level(b, out, 27.2, SHEET, holes=[hole], tint=215, lod=MID); flat(b, hole, 26.62, roof, MID)
    for a, c in zip(hole, hole[1:] + hole[:1]):
        for l, z in ((FINE, 27.0), ((1,), 27.2)): b.quad((*c, 26.62), (*a, 26.62), (*a, z), (*c, z), "metal_panel_light", lod=l)
    for a, c in zip(inn, inn[1:] + inn[:1]):
        L = float(np.hypot(c[0] - a[0], c[1] - a[1])); n = max(1, round(L / 2.35))
        for t in np.linspace(0, L, n + 1):
            q, rot = station([a, c], t)
            with b.at(q[0], q[1], 26.74, rot=rot, lod=FINE) as p: p.box(-.05, .05, -.1, .02, 0, .28, FR, skip="TDB")


LIPS = Profile(0, -.22).to(.10, -.20).to(.17, -.10).to(.17, 0).to(.10, .03), Profile(0, -.22).to(.17, -.16).to(.17, 0); SHEETS = Profile(.10, .03).to(-.85, .17).to(-.95, .17).to(-.95, -.10), Profile(.17, 0).to(-.9, .17).to(-.9, -.10)


def rim(b, path, z=22.40):
    """Broad metal edge of the glass boxes: a rounded lip over the glass, behind it a sheet that rises to a low crest one metre inside (medicine/044; lidar: 22.40 outside, 22.57 on the crest, roof 22.33)."""
    for l, k in ((FINE, 0), ((1,), 1)): b.sweep(path, LIPS[k], FR, z=z, lod=l, min_out=(0, 0, 0), caps=False); b.sweep(path, SHEETS[k], SHEET, z=z, tint=170, lod=l, min_out=(0, 0, 0), caps=False)


def rail(b, path, z, arms, out=.45):
    """Open rail hung out in front of that edge, on arms that rise from the wall."""
    b.bar(np.c_[shift(path, -out), np.full(len(path), z)], .06, .07, RAIL, lod=MID)
    for s in arms:
        q, rot = station(path, s)
        with b.at(q[0], q[1], 0, rot=rot, lod=FINE) as p: p.slab([(-.08, 22.30), (-out, z - .04), (-out, z + .01), (-.08, 22.40)], -.09, .09, FR, tint=200)


def shelves(f, spans, rows, out=.17, h=.07):
    """The transoms stand far out between the uprights and catch the sun: front and top of each, spans from left to right."""
    with f.on() as p:
        for z in rows:
            for x0, x1 in spans: p.quad((x0, -out, z - h / 2), (x1, -out, z - h / 2), (x1, -out, z + h / 2), (x0, -out, z + h / 2), RAIL, tint=100, lod=FINE); p.quad((x0, -out, z + h / 2), (x1, -out, z + h / 2), (x1, -.02, z + h / 2), (x0, -.02, z + h / 2), RAIL, tint=200, lod=FINE); p.quad((x0, -out, z - h / 2), (x0, -.02, z - h / 2), (x1, -.02, z - h / 2), (x1, -out, z - h / 2), FR, lod=FINE)
            p.quad((spans[0][0], -out, z - .05), (spans[-1][1], -out, z - .05), (spans[-1][1], -.06, z + .05), (spans[0][0], -.06, z + .05), RAIL, tint=130, lod=(1,))


def outlets(b, z, *pairs, turn=False):
    """Two roof outlets side by side, the drain and its overflow: a dished place in the roof, a dark ring and a cast dome each. pairs: middles; turn: one behind the other."""
    for x, y in pairs:
        for s in (-.29, .29):
            c = np.array([x, y]) + ((0, s) if turn else (s, 0)); t = np.radians(np.arange(6) * 60 + 30); o = np.c_[np.cos(t), np.sin(t)]
            b.poly([(*(c + .24 * q), z + .012) for q in o], "metal_panel_dark", lod=FINE); b.poly([(*(c + .24 * q), z + .035) for q in o[::2]], "copper_brown", tint=20, lod=(1,))
            for q, r in zip(o, np.roll(o, -1, 0)): b.poly([(*(c + .16 * q), z + .012), (*(c + .16 * r), z + .012), (*(c + .05 * r), z + .13), (*(c + .05 * q), z + .13)], "copper_brown", tint=60, lod=FINE)


LINK = 21.40


def lip(b, path):
    """Low rounded metal edge of a link roof (lidar: roof 21.38, edge 21.64)."""
    for l, q in ((FINE, Profile(0, -.16).to(.10, -.14).to(.15, -.05).to(.13, .05).to(0, .09).to(-.22, .09).to(-.22, -.18)), ((1,), Profile(0, -.16).to(.15, -.1).to(.12, .06).to(-.22, .09).to(-.22, -.18))): b.sweep(path, q, FR, z=LINK + .16, tint=170, lod=l, min_out=(0, 0, 0))


def west_links(b):
    # ---- south-west: glass link to the old wing, court side and street side with a door
    foot = lambda z: ((-5, z, MV), (z, z + .2, MW))
    glass(b, (14.34, 46.47), (14.34, YL), 10.33, 21.5, [1.335, 1.495], ROWS_C, SHUT_C, "link, court", zones=foot(10.13), top=LINK + .24)
    u = lambda y: 52.2 - y; near, far = glass(b, (4.9, 52.2), (4.9, 46.47), 10.45, 21.5, [u(50.98), u(50.82), u(49.63), u(48.48), u(48.32)], ROWS_S, SHUT_S, "link, street", zones=((-5, 10.45, MV),), u1=4.22, top=LINK + .24)
    d = Door(1.12, 2.31, leaves=1, leaf=Leaf("gg", (.62,), stile=.13, kick=.22, handle="pull"), frame=.06, mat=FR, depth=.1, button=True, use="hall")
    near.put(d, u(47.3), 9.95, floor=9.77); near.zone(12.27, 12.33, FR); glazed(near, 4.28, near.L - .02, 12.32, 21.5, [], ROWS_S[1:], (0, 3, 4, 6, 7), use="hall")
    with far.on() as p:
        for l in (1, 2): p.put(d.painted(FR, 128, l), u(47.3), 0, 9.95, use="hall", floor=9.77, lod=(l,), col=False, marks=False)
    flat(b, [(4.9, 46.47), (14.34, 46.47), (14.34, YL), (9.35, YL), (9.35, 52.2), (4.9, 52.2)], LINK, LINK_ROOF, MID); lip(b, [(4.9, 52.2), (4.9, 46.47)]); lip(b, [(14.34, 46.47), (14.34, YL)])
    # ---- marble pier with a lamp, glass box on it, glass strip beside the pavilion
    q = wall(b, [(1.0, 52.2), (4.9, 52.2), (4.9, 53.85), (1.0, 53.85)], 18.1, mat=MV, name="south-west pier"); belt(q, 18.08, P.band(.04, .19)); level(b, [(.96, 52.16), (4.94, 52.16), (4.94, 53.89), (.96, 53.89)], 18.27, PK, lod=MID)
    with q[0].on(2.57) as p: sconce(p, 0, 13.3)
    rows = (20.31, 20.87, 21.49); glass(b, (1.0, 55.03), (1.0, 52.2), 18.33, 22.4, [1.0, 1.3], rows, (2, 3), "south-west glass box, west", foot=18.27, u0=.33, top=22.42); w, _ = glass(b, (1.0, 52.2), (9.35, 52.2), 18.33, 22.4, [.32, 1.71, 2.71], rows, (), "south-west glass box", foot=18.27, u1=3.93, top=22.42); flat(b, [(1.0, 52.2), (9.35, 52.2), (9.35, 55.1), (1.0, 55.1)], 22.33, LINK_ROOF, MID); rim(b, [(1.0, 55.1), (1.0, 52.2), (9.35, 52.2)])
    with w.on() as p: fin(p, 1.71, 18.5, 22.25, [(18.6, 18.95), (20.1, 20.45), (21.4, 21.75)])
    shelves(w, [(.04, 1.65), (1.77, 3.9)], (18.4, *rows)); outlets(b, LINK, (9.25, 48.3))
    rail(b, [(1.0, 54.7), (1.0, 52.2), (9.2, 52.2)], 22.72, (.05, 2.5, 4.21, 6.35, 8.6, 10.6), out=.5)
    glass(b, (1.3, 55.03), (1.3, 53.85), 10.1, 18.25, [], (11.65, 13.4, 15.15, 16.7, 17.75), (4, 5), "glass strip", zones=((-5, 10.1, MV),), foot=None)


def north_west(b):
    """Entrance on the north-west corner: two marble piers, between them a shallow marble recess with a double door under a canopy of steel slats, over it a glass box."""
    for x0, x1, xl in ((.3, 2.5, 1.4), (7.1, 9.3, 8.2)):
        q = wall(b, [(x0, 71.63), (x1, 71.63), (x1, 73.3), (x0, 73.3)], 18.1, mat=MV, name="north-west pier"); belt(q, 18.08, P.band(.04, .19)); level(b, [(x0 - .04, 71.6), (x1 + .04, 71.6), (x1 + .04, 73.34), (x0 - .04, 73.34)], 18.27, PK, lod=MID)
        with q[2].on(x1 - xl) as p: sconce(p, 0, 12.7)
    # ---- the recess
    r = wall(b, [(7.1, 72.95), (6.1, 72.95), (6.1, 72.35), (3.5, 72.35), (3.5, 72.95), (2.5, 72.95)], 16.3, mat=MV, closed=False, name="north-west entrance", shadow=False); f = r[2]
    d = Door(2.5, 3.63, leaves=2, leaf=Leaf("gg", (.62,), stile=.12, kick=.22, handle="long"), transom=1.24, frame=.06, mat=FR, depth=.10, button=False, use="lobby"); d.lights[(0, 1)] = Fixed(2, 2, 0, muntin=.09); f.put(d, f.L / 2, 9.82, floor=9.77, room=43)
    for g in (r[1], r[3]):
        with g.on(.3) as p: p.box(-.235, .235, -.02, 0, 9.85, 11.92, FR, skip="B", tint=150, lod=FINE)
    with r[4].on(.45, 10.92) as p: p.card_reader()
    with r[0].on(.55, 10.77) as p: p.push_button()
    pave(b, [(2.5, 72.35), (7.1, 72.35), (7.1, 73.75), (2.5, 73.75)], 9.80, "walk_concrete", edge=.35)
    level(b, [(2.5, 72.35), (7.1, 72.35), (7.1, 73.15), (2.5, 73.15)], 16.2, FR, down=True, lod=MID)
    with b.at(4.9, 72.95, 13.68, rot=180) as p:                                                                                       # canopy: flat steel slats on two carriers, rising outwards
        z = lambda y: -.19 * y
        for k in range(6): y = -.05 - .19 * k; p.box(-1.6, 1.6, y - .06, y, z(y) - .05, z(y) + .04, FR, tint=190, lod=FINE)
        for x in (-1.42, 1.42): p.slab([(0, -.10), (-1.10, z(-1.10) - .06), (-1.10, z(-1.10) - .02), (0, -.02)], x - .02, x + .02, FR, lod=FINE)
        c = [(-1.6, -1.09, z(-1.09)), (1.6, -1.09, z(-1.09)), (1.6, 0, 0), (-1.6, 0, 0)]; p.quad(*c, FR, lod=COARSE); p.quad(*c[::-1], FR, lod=(1,))
        p.mark("light", 0, -.5, .1, d=(0, 0, -1), light="canopy")
    # ---- glass box over it and beside the west pier
    rows = (18.3, 20.1, 20.8, 21.5); u = lambda x: 9.35 - x
    w, _ = glass(b, (9.35, 73.2), (.38, 73.2), 17.3, 22.4, [u(x) for x in (9.15, 7.75, 6.3, 4.85, 3.4, 2.35)], rows, (), "north-west glass box", foot=17.3, few=[u(x) for x in (7.75, 4.85, 2.35)]); glass(b, (.38, 73.2), (.38, 69.87), 17.3, 22.4, [73.2 - 71.35, 73.2 - 71.05], rows, (0, 3, 4), "north-west glass box, west", foot=17.3)
    with w.on() as p:
        for x in (3.4, 6.3, 9.15): fin(p, u(x), 17.4, 22.25, [(17.55, 17.9), (19.0, 19.35), (20.3, 20.65), (21.4, 21.75)], out=.38)
    shelves(w, [(.26, u(6.3) - .06), (u(6.3) + .06, u(3.4) - .06), (u(3.4) + .06, w.L - .04)], rows)
    rail(b, [(9.3, 73.2), (.38, 73.2), (.38, 69.9)], 22.72, (.15, 3.0, 5.9, 8.9, 9.1, 10.9, 12.2), out=.5); flat(b, [(.38, 69.87), (9.35, 69.87), (9.35, 73.2), (.38, 73.2)], 22.33, LINK_ROOF, MID); rim(b, [(9.35, 73.2), (.38, 73.2), (.38, 69.87)])
    b.box(2.5, 7.1, 72.9, 73.25, 16.68, 17.3, FR, skip="FT"); b.box(2.5, 7.1, 72.9, 73.13, 16.2, 16.68, FR, skip="FT"); b.box(.25, .5, 69.87, 71.63, 16.68, 17.3, FR, skip="RT"); b.box(.37, .5, 69.87, 71.63, 16.2, 16.68, FR, skip="RT"); level(b, [(.5, 69.87), (1.5, 69.87), (1.5, 71.63), (.5, 71.63)], 16.25, FR, down=True, lod=MID)
    glass(b, (1.5, 71.63), (1.5, 69.87), 10.23, 16.2, [.88], (11.65, 13.4, 15.15), (), "north-west glass strip", zones=((-5, 10.0, MV), (10.0, 10.23, MW)))


def east_side(b):
    ring = [(69.1, 54.2), (85.9, 54.2), (85.9, 72.7), (84.0, 72.7), (84.0, 74.95), (70.0, 74.95), (70.0, 74.3), (68.3, 74.3), (68.3, 55.8), (69.1, 55.8)]
    w, _ = twin(b, ring, 26.6, "east pavilion", mat=M); w.band(22.42, P.belt(.18, .07), PK, lod=FINE); w.band(22.66, P.belt(.21, .09), PK, lod=FINE); face(w, 22.42, BELT, .09, PK)
    tall = Window(2.6, 5.9, PLAIN, div_x=[0], div_z=[1.4, 3.1, 4.6], depth=.30, frame=.07, mullion=.10, mat=FR, use="lab", sill=dict(h=.22, out=.05, ext=.1, mat=MW))
    for x0, x1 in ((71.1, 73.45), (74.7, 77.1), (80.7, 83.15)): top_window(w[0], (x0 + x1) / 2 - 69.1, 2.35)
    w[0].put(tall, 82.0 - 69.1, 15.0)
    for y in (59.32, 63.85, 68.42): top_window(w[1], y - 54.2, 2.25); w[1].put(tall, y - 54.2, 15.0)
    for x in (72.9, 76.8, 80.7): top_window(w[4], 84.0 - x, 2.3)
    for x in (76.8, 80.7): w[4].put(tall, 84.0 - x, 15.0)
    pictures(w, M); cap_roof(b, ring, range(7), w, EAST_ROOF); outlets(b, 26.62, (72.2, 69.5), (81.9, 69.5), (72.2, 59.45), (81.9, 59.5))
    for x in (79.75, 84.7):
        g = b.ground(x, 53.8) - .1
        with w[0].on(x - 69.1) as p: p.pipe([(0, -.12, 26.95), (0, -.12, 23.0), (0, -.2, 22.8), (0, -.2, 22.4), (0, -.12, 22.2), (0, -.12, g)], .055, FR, n=(6, 0, 0), caps=False); p.quad((-.055, -.17, g), (.055, -.17, g), (.055, -.17, 26.9), (-.055, -.17, 26.9), FR, lod=(1,))
    # ---- glass bay in the south-east corner on a marble base with a white sill, the marble pier beside it
    s = wall(b, [(72.2, 50.8), (72.2, 49.7), (79.15, 49.7), (79.15, 54.2)], 13.9, mat=M, closed=False, name="south-east bay, foot"); level(b, [(72.2, 49.7), (79.15, 49.7), (79.15, 54.2), (72.2, 54.2)], 13.9, MW, lod=MID); b.sweep([(72.2, 50.8), (72.2, 49.7), (79.15, 49.7), (79.15, 54.2)], Profile(0, 0).to(.07, 0).to(.07, .13).to(-.25, .16), MW, z=13.9, lod=MID)
    # its front is a little oblique like that of the north bays, thicker towards the court; uprights every 2.5 m, deep transoms between them (medicine/044, lidar)
    X, G = (.56, 3.06, 5.56), [(72.2, 50.8), (72.2, 49.85), (78.95, 50.3), (78.95, 54.2)]; m = [(p0 + p1) / 2 for p0, p1 in zip(X, X[1:])] + [X[-1] + 1.25]
    _, (g, _), (e, _) = [glass(b, a, c, 14.05, 22.38, us, ROWS_SE, SHUT_SE, "south-east glass bay", foot=13.9, few=few, use="lab", panel=OP, top=22.4, u0=u0, u1=float(np.hypot(c[0] - a[0], c[1] - a[1])) - u1)
                         for a, c, us, few, u0, u1 in zip(G[:-1], G[1:], ([], sorted(X + tuple(m)), [1.3, 2.6]), ((), X, ()), (.02, .12, .12), (.12, .12, .02))]
    with g.on() as p:
        for x in X: blade(p, x, 14.0, 22.3)
    shelves(g, [(.04, X[0] - .12), *((x + .12, y - .12) for x, y in zip(X, X[1:])), (X[-1] + .12, g.L - .04)], (14.05, *ROWS_SE)); outlets(b, 22.33, (72.9, 52.2))
    rail(b, G[1:], 22.72, [*X, 8.0, 9.9], out=.42)
    # the marble pier west of it carries a pink coping over the edge of the link roof; behind both one grey roof as far as the gap
    wall(b, [(70.74, 50.8), (72.2, 50.8)], 21.4, mat=M, closed=False, name="south-east pier", shadow=False); b.box(68.0, 72.2, 49.72, 50.8, 21.3, 22.5, M, skip="T", lod=MID); b.box(67.94, 72.26, 49.66, 50.86, 22.5, 22.69, PK, lod=MID); b.box(66.29, 68.0, 50.62, 50.8, 21.3, 22.5, M, skip="TLR", lod=MID); b.box(66.29, 67.94, 50.56, 50.84, 22.5, 22.58, PK, skip="LR", lod=MID)
    flat(b, [(66.29, 50.8), (72.2, 50.8), *G[1:], (69.1, 54.2), (69.1, 54.7), (66.29, 54.7)], 22.33, LINK_ROOF, MID); rim(b, [(72.26, 49.854), *G[2:]])
    # ---- link to the Physiology wing
    glass(b, (61.30, YL), (61.30, 46.47), 10.33, 21.5, [1.335, 1.495], ROWS_C, SHUT_C, "east link, court", zones=((-5, 10.13, MV), (10.13, 10.33, MW)), top=LINK + .24)
    glass(b, (70.74, 46.47), (70.74, 50.8), 10.45, 21.5, [1.35, 1.5, 2.9, 3.05], ROWS_S, SHUT_S, "east link, outside", zones=((-5, 10.45, MV),), top=LINK + .24)
    flat(b, [(61.30, 46.47), (70.74, 46.47), (70.74, 50.8), (66.29, 50.8), (66.29, YL), (61.30, YL)], LINK, LINK_ROOF, MID); lip(b, [(61.30, YL), (61.30, 46.47)]); lip(b, [(70.74, 46.47), (70.74, 49.72)])
    # ---- the narrow gap between the main block and the pavilion is glazed in the south and closed with a wall in the north
    glass(b, (66.29, 54.7), (69.1, 54.7), 22.5, 26.5, [.94, 1.87], (24.4,), (), "gap, south", foot=22.4, top=26.6); level(b, [(66.29, 54.7), (69.1, 54.7), (69.1, 55.8), (68.3, 55.8), (68.3, 74.0), (66.29, 74.0)], 26.6, "roof_gravel_dark", tint=60)
    f = wall(b, [(68.3, 74.0), (66.29, 74.0)], 26.6, mat=M, closed=False, name="gap, north", shadow=False)[0]; exit_door(f, 1.0, 13.75, 1.0)


def exit_door(f, u, z, w):
    """Plain metal door of an escape stair, not for visitors."""
    f.put(Panel(w, 2.15, FR, .10, field=(OL, w - .10, 2.05), lod2=False), u, z)
    with f.on(u + w / 2 - .14, z, .10) as p: p.box(-.02, .02, -.05, 0, .92, 1.10, "aluminium", skip="B", lod=FINE)


def corner_post(b, a, c, d, z0, z1, o, mat=FR, tint=None):
    """Fills the corner c between two glass walls a-c and c-d, as deep as their mullions stand out."""
    n = [np.array([v[1], -v[0]]) / np.hypot(*v) for v in (np.subtract(c, a), np.subtract(d, c))]; k = o / (1 + float(n[0] @ n[1])); c = np.array(c, float); b.extrude(ccw([tuple(c - .02 * (n[0] + n[1])), tuple(c + o * n[0]), tuple(c + k * (n[0] + n[1])), tuple(c + o * n[1])]), z0, z1, mat, tint=tint, lod=FINE)


WEST_BAY = [(34.0, 74.5), (34.0, 76.55), (19.9, 75.2), (19.9, 74.5)]             # plan of the two glass bays, from left to right as one looks at them from the north: they grow thicker towards the gap
EAST_BAY = [(55.74, 74.5), (55.74, 75.75), (41.64, 76.75), (41.64, 74.5)]


def north_side(b):
    """Two long glass bays, slightly oblique in plan, with broad flat uprights in front of the glass and an open rail hung out at their head; the gap between them is glazed down to the ground
    (medicine/036 in the evening sun, _037L in the morning: rows, uprights and rail measured in both)."""
    head = 22.5; base = ((-5, 14.05, MV),)
    for q, first, room in ((WEST_BAY, .75, 71), (EAST_BAY, .915, 72)):
        L = float(np.hypot(q[2][0] - q[1][0], q[2][1] - q[1][1])); at = sorted(L - first - 2.5 * k for k in range(6)); mids = [(p0 + p1) / 2 for p0, p1 in zip(at[:-1], at[1:])]
        f, _ = glass(b, q[1], q[2], 14.05, head, sorted(at + mids), ROWS_N, SHUT_N, "north glass bay", zones=base, few=mids, cap=(.06, .10), hcap=(.07, .12), depth=.15, room=room, u0=.04, u1=L - .04, panel=OP)
        with f.on() as p:
            for x in at:
                blade(p, x, 14.0, 22.3)
                p.slab([(-.08, 22.42), (-.55, 22.72), (-.55, 22.77), (-.08, 22.52)], x - .09, x + .09, FR, tint=200, lod=FINE)                        # arm that carries the rail
        for a, c in (q[0:2], q[2:4]):
            w = float(np.hypot(a[0] - c[0], a[1] - c[1])); thick = w > 1.4; m = [.75] if thick and a is q[2] else [w - .75] if thick else []
            g, _ = glass(b, a, c, 14.05, head, m, ROWS_N, SHUT_N, "north glass bay, side", zones=base, cap=(.06, .10), hcap=(.07, .12), depth=.15, room=room, panel=OP, u0=.17 if a is q[2] else .02, u1=w - (.02 if a is q[2] else .17))
            with g.on() as p: p.quad((0, -.05, head), (g.L, -.05, head), (g.L, -.05, 22.88), (0, -.05, 22.88), "metal_panel_light", lod=MID); p.quad((g.L, .02, head), (0, .02, head), (0, .02, 22.88), (g.L, .02, 22.88), "metal_panel_light", lod=MID)
        for i in (1, 2): corner_post(b, q[i - 1], q[i], q[i + 1], 14.05, head + .1, .125)
        level(b, q, head + .03, SHEET, tint=170)                                                                                                    # hidden under the eave in every aerial; made like the tops of the other glass boxes
        # the rail: along the front, round the west end of each bay to the wall, and round the far end of the east bay
        r = shift(q[1:3], -.55); w = q[2][0] - .55; line = [tuple(r[0]), (w, float(r[1][1])), (w, 74.6)]; line = [(q[1][0] + .55, 74.6), (q[1][0] + .55, float(r[0][1])), *line[1:]] if q is EAST_BAY else line
        b.bar(np.c_[line, np.full(len(line), 22.76)], .06, .07, FR, lod=FINE)
        for p0, p1 in zip(line[:-1], line[1:]):                                                                                             # from afar: only its face
            e = np.subtract(p1, p0) / np.hypot(*np.subtract(p1, p0)); o = np.array([e[1], -e[0]]) * .035; f4 = [(float(v[0] + o[0]), float(v[1] + o[1]), z) for v, z in ((p0, 22.72), (p1, 22.72), (p1, 22.80), (p0, 22.80))]; b.quad(*f4, FR, lod=(1,)); b.quad(*f4[::-1], FR, lod=(1,))
        b.bar([(*q[2], head), (w, float(r[1][1]), 22.76)], .03, .03, FR, lod=FINE)
    # ---- the gap: one storey-high glass wall after the other, two fields of four panes with a post between them, the lowest row stands on the ground
    X0, X1, Y = 34.0, 40.2, 75.9; g = min(float(b.ground(x, Y + .4)) for x in (35, 37, 39)); rows = (14.05,) + ROWS_N; us = [k * .775 for k in range(1, 8)]
    f, _ = glass(b, (X1, Y), (X0, Y), g - .15, head, us, rows, tuple(k + 1 for k in SHUT_N), "glazed gap", few=us[1::2], cap=(.05, .09), hcap=(.07, .06), depth=.12, room=73, foot=g - .5, panel=OP, use="lobby")
    with f.on() as p:
        p.box(3.03, 3.17, -.15, 0, g - .2, head, FR, skip="TBD", tint=176, lod=MID)
    glass(b, (X1, 74.6), (X1, Y), g - .15, head, [], rows, tuple(k + 1 for k in SHUT_N), "glazed gap, side", cap=(.05, .09), hcap=(.07, .06), depth=.12, room=73, foot=g - .5, panel=OP, use="lobby", u1=Y - 74.6 - .14)
    corner_post(b, (X1, 74.6), (X1, Y), (X0, Y), g - .2, head, .155, tint=176); b.foot_ok(4, "the glass between the two bays comes down to the ground behind shrubs (medicine/036, _037L)", x=37.5, y=75.8, r=4)
    flat(b, [(X0, 74.6), (X1, 74.6), (X1, Y), (X0, Y)], head + .12, LINK_ROOF); b.sweep([(X1, 74.6), (X1, Y), (X0, Y)], Profile(-.3, 0).to(.05, 0).to(.05, .15).to(-.3, .15).to(-.3, 0), FR, z=head, lod=MID)


# ================================================================================================ the court: terrace, steps, low walls, path lamps
SX, PAVE, RND, WX, WR = 37.6, 9.77, (37.65, 14.9), 37.77, 14.33            # axis of the court; its paving; centre of the round south end of the lawn; axis and radius of the wall round it
KERB = [(26.82, 42.6), (26.82, 39.62), (27.42, 39.62), (27.42, 38.68), (28.6, 38.52), (29.8, 38.33), (31.0, 38.15), (32.2, 38.01), (33.4, 37.92), (34.8, 37.84)]      # face of the terrace wall, west half (medicine/001, 006, 044)
BED = [(27.2, 41.0), (28.6, 40.85), (29.4, 40.75), (30.3, 40.35), (30.6, 38.0), (27.0, 38.0)]                                             # tree bed in its corner
YS = 42.1                                                                  # top riser of the steps beside it


def mir(s, pts, ax=SX): """Points of the west half, for s = 1 their mirror image in the east, always from left to right."""; q = [((2 * ax - p[0]) if s > 0 else p[0], *p[1:]) for p in pts]; return q[::-1] if s > 0 else q


def small_caps(p, text, H, h, z, y, width, mat):
    """Capitals with taller first letters, squeezed to a width, centred on x = 0."""
    from kit.classical import _glyphs
    it = []; x = 0.0
    for word in text.split():
        for t, k in ((word[:1], H), (word[1:], h)):
            if t: _, (a, c), cap = _glyphs(t, "STIXGeneral", "normal"); w = (c - a) * k / cap; it.append((t, k, x + w / 2, w)); x += w + .10 * H
        x += .42 * H
    x -= .52 * H; k = width / x
    for t, H_, m, w in it: p.letters(t, H_, mat, x=(m - x / 2) * k, z=z, y=y, width=w * k)


def flight(b, lines, z, rise, mat=ST, tint=STT, top=0.0):
    """Steps of any plan: lines from the top riser to the lowest one, each from left to right as one looks up the steps; z is the level at the top. top: depth of the uppermost step behind the top riser, where no paving of the model follows."""
    A = [np.asarray(q, float) for q in lines]; n = len(A); m = len(A[0]); fall = A[-1][m // 2] - A[0][m // 2]; fall = fall / np.hypot(*fall)
    with b.at(tint=tint) as p:
        for k in range(n):
            zu, zl = z - k * rise, z - (k + 1) * rise; lo = zl if k < n - 1 else zl - .5; a, u = A[k], A[k] - fall * .02
            for i in range(m - 1):
                p.quad((*u[i], lo), (*u[i + 1], lo), (*u[i + 1], zu - .045), (*u[i], zu - .045), mat, lod=FINE); p.quad((*a[i], zu - .045), (*a[i + 1], zu - .045), (*a[i + 1], zu), (*a[i], zu), mat, lod=FINE)
                if k < n - 1: q = A[k + 1]; p.quad((*q[i], zl), (*q[i + 1], zl), (*u[i + 1], zl), (*u[i], zl), mat, lod=FINE)
            s = [0, m - 1] if m < 4 else list(range(0, m, 3)) + ([m - 1] if (m - 1) % 3 else [])
            for i, j in zip(s[:-1], s[1:]):
                p.quad((*a[i], lo), (*a[j], lo), (*a[j], zu), (*a[i], zu), mat, lod=(1,))
                if k < n - 1: q = A[k + 1]; p.quad((*q[i], zl), (*q[j], zl), (*a[j], zl), (*a[i], zl), mat, lod=(1,))
        t, e = A[0], A[-1]; g = z - (n - 1) * rise; 
        with lasting(b): p.quad((*e[0], g), (*e[-1], g), (*t[-1], z), (*t[0], z), mat, lod=FAR)
        f = e + (e - A[-2]); g = z - n * rise
        c = ((0, m // 2), (m // 2, m - 1)) if m > 3 else ((0, m - 1),); d = t - fall * top
        for i, j in c: p.collide_quad((*f[i], g), (*f[j], g), (*t[j], z), (*t[i], z))
        if top:
            for i, j in c: p.collide_quad((*t[i], z), (*t[j], z), (*d[j], z), (*d[i], z))
            for l, k in ((FINE, 1), ((1,), 3)):
                s = sorted({*range(0, m, k), m - 1})
                for i, j in zip(s[:-1], s[1:]): p.quad((*t[i], z), (*t[j], z), (*d[j], z), (*d[i], z), mat, lod=l)


def jag(line, rng, step, amp):
    """A line of split stone: points every `step` metres, all but the ends moved a little to either side."""
    q = np.asarray(line, float); o = [q[0]]
    for a, c in zip(q[:-1], q[1:]):
        n = max(1, int(round(np.hypot(*(c - a)[:2]) / step))); d = c - a; m = np.array([d[1], -d[0], 0]) / max(np.hypot(*d[:2]), 1e-9)
        o += [a + d * k / n + m * rng.uniform(-amp, amp) * (.4 if k == n else 1) for k in range(1, n + 1)]
    return np.array(o)


def split_stone(p, ring, z, th, rng, tint=RCT, step=.21, amp=.011, mat=RC):
    """Coping stone as it comes from the quarry: a sawn top, broken edges and sides. ring: its plan, counter-clockwise; z: its top, a number or one height for each point. Every stone has a cell of the gneiss of its own."""
    r = np.asarray(ring, float); r = np.c_[r[:, :2], np.broadcast_to(np.asarray(z, float), len(r))]; r = jag(np.vstack([r, r[:1]]), rng, step, amp)[:-1]; n = len(r); q, h = r[:, :2], r[:, 2]; t = np.roll(q, -1, 0) - np.roll(q, 1, 0); m = np.c_[t[:, 1], -t[:, 0]] / np.linalg.norm(t, axis=1)[:, None]
    lay = [np.c_[q + m * rng.uniform(-.013, .004, (n, 1)), h - th], np.c_[q + m * rng.uniform(-.008, .012, (n, 1)), h - th * rng.uniform(.35, .65, n)], np.c_[q - m * .004, h - rng.uniform(.010, .024, n)], np.c_[q - m * rng.uniform(.014, .030, (n, 1)), h]]
    e = np.diff(np.vstack([q, q[:1]]), axis=0); w, d = np.linalg.eigh((q - q.mean(0)).T @ (q - q.mean(0))); u = d[:, 1]; c = (q.min(0) + q.max(0)) / 2; A = np.array([u, [-u[1], u[0]]]); o = np.array([1.75 * rng.integers(0, 40) + .875, .4867]); at = lambda i, v: (A @ (v[:2] + m[i] * (h[i] - v[2]) - c)) + o      # the sides are folded down round the top
    k = int(np.clip(rng.normal(tint, 11), 60, 245))
    for a, b in zip(lay[:-1], lay[1:]):
        for i in range(n): j = (i + 1) % n; p.quad(a[i], a[j], b[j], b[i], mat, tint=k, lod=FINE, uv=[at(i, a[i]), at(j, a[j]), at(j, b[j]), at(i, b[i])])
    p.poly(lay[-1], mat, tint=k, lod=FINE, uv=np.array([at(i, v) for i, v in enumerate(lay[-1])]))


def stone_wall(b, path, tops, thick=.40, cap=.14, over=.035, seed=1, tol=.12, split=False, foot=None):
    """Rough ashlar garden wall with a coping of single split stones, 0.8 to 1.15 m long; further away its coping is one strip and its line is drawn with fewer bends. split: stones with broken edges, five times the triangles."""
    q = np.asarray(path, float); z = np.broadcast_to(np.asarray(tops, float), len(q)); L = np.linalg.norm(np.diff(q, axis=0), axis=1); S = np.r_[0, np.cumsum(L)]; rng = np.random.default_rng(seed); w = thick / 2 + over; 
    e = [(a + (c - a) * t, k) for k, (a, c) in enumerate(zip(q[:-1], q[1:])) for t in np.linspace(0, 1, 7)]; d = [(b.ground(*p), k + t // 4) for t, (p, k) in zip([0, 1, 2, 3, 4, 5, 6] * len(L), e)]; g = np.array([min(v for v, k in d if k == i) for i in range(len(q))]) - .45; g = g if foot is None else np.minimum(g, foot)      # deepest ground half way to the neighbours; foot: heights that the wall reaches down to at least
    for l, k, c in ((FINE, list(range(len(q))), cap - .01), ((1,), thin(q, tol), cap)):
        for e in (1, -1):
            side, lip = shift(q, -e * thick / 2), shift(q, -e * w)
            for i, j in list(zip(k[:-1], k[1:]))[::e]:
                a, d = (i, j) if e > 0 else (j, i); uv = [(u * RWK, v * RWK) for u, v in ((S[a] * e, g[a]), (S[d] * e, g[d]), (S[d] * e, z[d] - c), (S[a] * e, z[a] - c))]; b.quad((*side[a], g[a]), (*side[d], g[d]), (*side[d], z[d] - c), (*side[a], z[a] - c), RW, uv=uv, tint=RWT, lod=l)
                if l != FINE: b.quad((*lip[a], z[a] - cap), (*lip[d], z[d] - cap), (*lip[d], z[d]), (*lip[a], z[a]), RC, tint=RCT, lod=l)
        o, i_ = shift(q, -w), shift(q, w)
        if l != FINE: [b.quad((*o[i], z[i]), (*o[j], z[j]), (*i_[j], z[j]), (*i_[i], z[i]), RC, tint=RCT, lod=l) for i, j in zip(k[:-1], k[1:])]
        o, i_ = shift(q, -thick / 2), shift(q, thick / 2)
        for i, a, d in ((0, i_, o), (len(q) - 1, o, i_)): b.quad((*a[i], g[i]), (*d[i], g[i]), (*d[i], z[i] - .01), (*a[i], z[i] - .01), RW, tint=RWT, lod=l)
    lo, hi = shift(q, -w), shift(q, w); at = lambda A, s: np.array([np.interp(s, S, A[:, 0]), np.interp(s, S, A[:, 1]), np.interp(s, S, z)]); s = 0.0
    while s < S[-1] - .05:
        e = s + rng.uniform(.8, 1.15); e = S[-1] if S[-1] - e < .45 else e; bend = [v for v in S[1:-1] if s + .25 < v < e - .25]; e = max(e, bend[0] + .3) if bend else e
        c = [s + .006] + [v for v in S[1:-1] if s + .02 < v < e - .02] + [e - .006]; j = rng.uniform(-.012, .012, 4); d = .022; k = d / (2 * w); O, I = [at(lo, v) for v in c], [at(hi, v) for v in c]; up = lambda P, dz: P + (0, 0, dz); mid = lambda P, Q: P + (Q - P) * k
        if split: split_stone(b, np.vstack([O, I[::-1]]), [v[2] for v in (*O, *I[::-1])], cap, rng); s = e; continue
        with b.at(lod=FINE, tint=int(np.clip(rng.normal(RCT, 9), 60, 235))) as p:
            u0 = 1.75 * rng.integers(0, 40) + .12; V = np.cumsum([.07, cap - d, .03, 2 * w - 2 * d, .03, cap - d]); u = [u0 + v - c[0] for v in c]                 # each stone has a cell of the gneiss of its own, its sides are folded down
            for n, (o0, o1, i0, i1) in enumerate(zip(O[:-1], O[1:], I[:-1], I[1:])):
                t0, t1, r0, r1 = mid(o0, i0), mid(o1, i1), mid(i0, o0), mid(i1, o1); L0 = [up(o0, -cap), up(o0, -d + j[1]), up(t0, j[3]), up(r0, j[3]), up(i0, -d + j[3]), up(i0, -cap)]; L1 = [up(o1, -cap), up(o1, -d + j[0]), up(t1, j[2]), up(r1, j[2]), up(i1, -d + j[2]), up(i1, -cap)]
                for m in range(5): p.quad(L0[m], L1[m], L1[m + 1], L0[m + 1], RC, uv=[(u[n], V[m]), (u[n + 1], V[m]), (u[n + 1], V[m + 1]), (u[n], V[m + 1])])
            for o, i, z0, z1 in ((I[0], O[0], j[1], j[3]), (O[-1], I[-1], j[2], j[0])): p.quad(up(o, -cap), up(i, -cap), up(i, -d + z0), up(o, -d + z1), RC, uv=[(u0, .07), (u0 + .5, .07), (u0 + .5, .07 + cap), (u0, .07 + cap)])
        s = e
    k = thin(q, .3)
    for i, j in zip(k[:-1], k[1:]): b.collide_quad((*q[i], g[i]), (*q[j], g[j]), (*q[j], z[j]), (*q[i], z[i]))


def path_lamp(b, x, y, h=1.06):
    """Waist-high path lamp: a round post that opens to a flat bowl."""
    with b.at(x, y, float(b.ground(x, y))) as p:
        p.revolve(Profile(.075, -.05).to(.075, .015).to(.043, .02).to(.043, h - .15).to(.06, h - .13).to(.145, h - .03).to(.145, h - .012), FR, n=(8, 0, 0), caps=False, lod=FINE); p.revolve(Profile(.145, h - .012).to(.08, h).to(.002, h + .003), "aluminium", n=(8, 0, 0), caps=False, lod=FINE)
        p.revolve(Profile(.043, h - .15).to(.062, h - .128).to(.10, h - .082), "lamp_glow", n=(8, 0, 0), caps=False, lod=FINE); p.mark("light", 0, 0, h - .1, light="bollard")
        p.pipe([(0, 0, -.05), (0, 0, h - .1)], .05, FR, n=(0, 3, 0), caps=False, lod=(1,)); p.box(-.12, .12, -.12, .12, h - .10, h, FR, skip="D", lod=(1,))


def paved(b, ring): """Tells the ground that nothing grows here."""; b.paving.append(np.round(b.campus(np.array(ring, float)[:, :2]), 2).tolist())


def pave(b, ring, z, mat=PV, edge=.12):
    """Paving with its floor for walking; its edge reaches a little into the ground. z: a height, or (x0, z0, x1, z1) for a surface that falls along x."""
    ring = ccw(ring); q = [(x, y, z if np.isscalar(z) else z[1] + (z[3] - z[1]) * (x - z[0]) / (z[2] - z[0])) for x, y in ring]; b.poly(q, mat, lod=MID); dip = lambda p: (p[0], p[1], p[2] - edge)
    for a, c in zip(q, q[1:] + q[:1]): b.quad(dip(a), dip(c), c, a, mat, lod=MID)
    b.collide(np.array(q), earcut2([np.array(ring)])); paved(b, ring)


def court(b):
    q = np.array(KERB + mir(1, KERB)); flat = lambda P, z: np.c_[P, np.full(len(P), z)]
    # ---- granite wall round the terrace with the name of the building; large slabs with fine open joints
    wall(b, q, 9.91, z0=8.1, mat=GR, tint=GT, closed=False, name="terrace wall", shadow=False)
    with b.at(tint=GT) as p: p.sweep(q, Profile(0, 0).to(.025, 0).to(.025, .115).to(-.445, .115).to(-.445, -.16), GR, z=9.905, min_out=(0, 0, 0), lod=FINE); k = thin(q, .1); p.sweep(q[k], Profile(.025, 0).to(.025, .115).to(-.445, .115), GR, z=9.905, min_out=(0, 0, 0), lod=(1,))
    j = shift(q, -.006)
    for a, c in zip(j[:-1], j[1:]): b.quad((*a, 9.287), (*c, 9.287), (*c, 9.293), (*a, 9.293), "paint_charcoal", lod=FINE)
    for (x, y), rot in along(j[3:-3], 1.24):
        with b.at(x, y, 0, rot=rot, lod=FINE) as p: p.quad((-.003, -.001, 8.2), (.003, -.001, 8.2), (.003, -.001, 9.905), (-.003, -.001, 9.905), "paint_charcoal")
    for s in (-1, 1): x = SX + s * 10.78; b.box(min(x, x - s * .445), max(x, x - s * .445), 42.0, 42.602, 9.0, 9.91, GR, skip="TDF" + ("L" if s < 0 else "R"), tint=GT, lod=MID)
    with b.at(AX, 37.84, 0) as p:
        small_caps(p, "JAMES B. WILLIAMS", .235, .19, 9.645, -.006, 3.0, "sign_dark"); small_caps(p, "MEDICAL EDUCATION BUILDING", .235, .19, 9.325, -.006, 5.1, "sign_dark")
    # ---- its railing: panels of 1.24 m, a gap between them; flat plates at both ends and a pair in the middle, bent inward at the top; a square rail on top, a flat one at the bend, thin bars, a rail at the foot
    foot, top = shift(q, .20), shift(q, .20 + .105); post = [(.035, 0), (.035, .44), (.125, .605), (.09, .64), (-.035, .47), (-.035, 0)]
    for i, j_ in ((0, 1), (1, 2), (2, 3), (3, len(q) - 4), (len(q) - 4, len(q) - 3), (len(q) - 3, len(q) - 2), (len(q) - 2, len(q) - 1)):
        P_ = foot[i:j_ + 1]; s0, s1 = .30 if i == 0 else 0, length(P_) - (.30 if j_ == len(q) - 1 else 0); n = max(1, round((s1 - s0) / 1.24)); d = (s1 - s0) / n
        for k in range(n):
            (A, _), (C, _) = station(P_, s0 + k * d + .06), station(P_, s0 + (k + 1) * d - .06); L = float(np.hypot(*(C - A)))
            with b.at(A[0], A[1], 10.02, rot=float(np.degrees(np.arctan2(*(C - A)[::-1]))), lod=FINE) as p:
                for x in (0, L) if L < .8 else (0, L / 2 - .06, L / 2 + .06, L):
                    p.poly([(x - .014, y, z) for y, z in post[::-1]], FR); p.poly([(x + .014, y, z) for y, z in post], FR)
                    for (y0, z0), (y1, z1) in zip(post[::-1], post[-2::-1]): p.quad((x - .014, y0, z0), (x + .014, y0, z0), (x + .014, y1, z1), (x - .014, y1, z1), FR)
                p.bar([(0, .098, .605), (L, .098, .605)], .036, .036, FR); p.bar([(0, .01, .455), (L, .01, .455)], .040, .016, FR); p.bar([(0, 0, .065), (L, 0, .065)], .045, .030, FR)
                for z in (.16, .26, .36): p.pipe([(0, 0, z), (L, 0, z)], .0065, FR, n=(3, 0, 0), caps=False)
    for (x, y), rot in along(foot, 2.48):
        with b.at(x, y, 10.02, rot=rot) as p: c = [(-.06, 0, 0), (.06, 0, 0), (.06, .06, .62), (-.06, .06, .62)]; p.quad(*c, FR, lod=(1,)); p.quad(*c[::-1], FR, lod=(1,))
    r = flat(top[thin(q, .1)], 10.605)
    for a, c in zip(r[:-1], r[1:]): b.quad(a, c, c + (0, 0, .04), a + (0, 0, .04), FR, lod=(1,)); b.quad(c, a, a + (0, 0, .04), c + (0, 0, .04), FR, lod=(1,))
    k = [0, 1, 2, 3, 6, len(q) - 7, len(q) - 4, len(q) - 3, len(q) - 2, len(q) - 1]; g = shift(q, .1)[k]
    for a, c in zip(g[:-1], g[1:]): b.collide_quad((*a, 8.2), (*c, 8.2), (*c, 10.64), (*a, 10.64))
    # ---- paving of the terrace, open round the trees in its corners; walk behind the planters
    inn = shift(q, .435); T = Polygon([*inn, (48.38, 42.6), (48.38, YS), (51.5, YS), (51.5, 44.72), (51.95, 44.72), (51.95, 47.4), (23.25, 47.4), (23.25, 44.72), (23.70, 44.72), (23.70, YS), (26.82, YS), (26.82, 42.6)]).buffer(0); beds = [T.buffer(-.03).intersection(Polygon(mir(s, BED))) for s in (-1, 1)]
    ring = ring_of(T); paved(b, ring); holes = [ring_of(h) for h in beds]; level(b, ring, PAVE, PV, holes=holes); few = ring_of(T.simplify(.15)); b.collide(np.c_[few, np.full(len(few), PAVE)], earcut2([few]))
    for h in holes:
        for a, c in zip(h, np.roll(h, -1, 0)): b.quad((*c, PAVE - .14), (*a, PAVE - .14), (*a, PAVE), (*c, PAVE), PV, lod=FINE)
        b.emit(np.c_[h, np.full(len(h), PAVE - .035)], earcut2([h]), np.broadcast_to([0, 0, 1.0], (len(h), 3)), h, "mulch_pine", lod=MID)      # the beds round the trees are mulched
    for s in (-1, 1):
        pave(b, mir(s, [(17.3, 44.72), (23.25, 44.72), (23.25, 45.85), (17.3, 45.85)]), (17.3, 9.575, 23.25, PAVE - .004) if s < 0 else (57.9, 9.62, 51.95, PAVE - .004), "walk_concrete")      # level way up to the terrace
        # planter
        r = ccw(mir(s, [(17.4, 41.3), (23.05, 39.55), (23.42, 39.50), (23.63, 39.68), (23.70, 40.0), (23.70, 44.7), (17.4, 44.62)])); w = b.walls(r, 9.94, z0=8.3, mat=GR, tint=GT, name="planter", shadow=False)
        with b.at(tint=GT) as p: p.sweep(r, Profile(0, 0).to(.02, 0).to(.02, .11).to(-.30, .11).to(-.30, -.25), GR, z=9.935, closed=True, min_out=(0, 0, 0), lod=FINE); p.sweep(r, Profile(.02, 0).to(.02, .11).to(-.30, .11), GR, z=9.935, closed=True, min_out=(0, 0, 0), lod=(1,))
        b.poly([(*q_, 9.80) for q_ in ring_of(Polygon(r).buffer(-.29, join_style=2))], "mulch_pine", lod=MID)                                             # soil, seen only where the ground of the map falls away beside the steps
        for f in w.sides:
            if f.L < 1.2 or f.out[1] > .5: continue
            with f.on() as p:
                p.quad((0, -.006, 9.317), (f.L, -.006, 9.317), (f.L, -.006, 9.323), (0, -.006, 9.323), "paint_charcoal", lod=FINE)
                for u in np.linspace(0, f.L, max(1, round(f.L / 2.4)) + 1)[1:-1]: p.quad((u - .003, -.007, 8.4), (u + .003, -.007, 8.4), (u + .003, -.007, 9.935), (u - .003, -.007, 9.935), "paint_charcoal", lod=FINE)
        # upper steps between planter and terrace wall, lower steps between the stone walls, their rails
        flight(b, [mir(s, [(23.70, y), (26.82, y)]) for y in np.arange(6) * -.40 + YS], PAVE, .125)
        L = [((23.55, 36.5), (26.15, 36.62)), ((23.8, 35.88), (26.25, 36.22)), ((24.05, 35.33), (26.55, 35.88)), ((24.15, 34.79), (26.75, 35.53)), ((24.34, 34.23), (27.24, 35.18))]; L = [np.array(v) for v in L]
        flight(b, [mir(s, [v[0] - (v[1] - v[0]) * .10, v[1] + (v[1] - v[0]) * e]) for v, e in zip(L, (.22, .22, .20, .18, .08))], 8.95, .14, top=.38)
        with b.at(lod=FINE) as p:
            for x in (23.95, 26.62): p.handrail(mir(s, [(x, YS + .12, PAVE), (x, YS - 2.36, 9.02)])[::-s], h=.86, r=.021, mat=FR, posts=[0, 1.3, 2.6], end=.16)
            for a, c in (((23.66, 36.70, 8.95), (24.48, 33.85, 8.23)), ((26.62, 36.80, 8.95), (27.02, 34.95, 8.23))): p.handrail([mir(s, [a])[0], mir(s, [c])[0]], h=.77, r=.021, mat=FR, posts=[0, np.hypot(c[0] - a[0], c[1] - a[1]) + .1] if a[0] > 25 else None, end=.16)
        stone_wall(b, mir(s, [(23.2, 37.1), (23.35, 36.0), (23.7, 34.4), (24.1, 33.5), (24.5, 32.7), (24.8, 32.0), (24.85, 31.4), (24.6, 30.9), (24.2, 30.5)]), [9.4, 9.35, 9.1, 8.95, 8.85, 8.76, 8.7, 8.64, 8.6][::-s], seed=3 + s)
        stone_wall(b, mir(s, [(26.65, 37.1), (26.75, 36.5), (27.0, 35.9), (27.3, 35.35), (27.65, 34.9), (28.05, 34.5), (28.5, 34.25), (29.0, 34.12), (29.6, 34.12), (30.5, 34.28), (31.4, 34.5), (33.3, 35.2), (35.2, 35.7), (36.25, 35.8)]), [9.35, 9.35, 9.35, 9.35, 9.35, 9.34, 9.33, 9.32, 9.30, 9.26, 9.21, 9.14, 9.08, 9.05][::-s], seed=8 + s)
        # wall round the south end of the lawn, forecourt of the old doors
        arc = lambda R, d: (WX - R * np.sin(np.radians(d)), RND[1] - R * np.cos(np.radians(d))); pt = [arc(12.42, 20.3)] + [arc(WR, d) for d in np.linspace(20.3, 95.5, 13)]
        z = [float(np.interp(y, (9, 12, 16.3), (7.70, 7.73, 7.80) if s < 0 else (7.76, 7.78, 7.85))) for _, y in pt]; stone_wall(b, mir(s, pt[::-1], WX), z[::s], thick=.38, seed=20 + s)
        x = 18.55 if s < 0 else SX * 2 - 57.2; pave(b, mir(s, [(x, 16.32), (24.85, 16.32), (24.85, 22.6), (x, 22.6)]), (18.55, 7.835, 24.85, 7.735) if s < 0 else (57.2, 7.87, 50.35, 7.75))
        for x, y in ((20.0, 14.1), (20.3, 25.0), (30.1, 34.8), (18.25, 42.0)): path_lamp(b, *mir(s, [(x, y)])[0])
    # ---- four broad curved steps up to the lawn in the south
    a = np.radians(np.linspace(-20, 20, 13)); arc = lambda R: np.c_[RND[0] + R * np.sin(a), RND[1] - R * np.cos(a)]
    flight(b, [arc(R) for R in (12.89, 13.25, 13.63, 13.98)], 7.43, .158); t = arc(12.89); d = t + (0, 1.5); up = lambda P, z: (*P, z)                # landing at their head, as deep as the ground of the map needs to climb to the lawn
    for l, k in ((FINE, 1), ((1,), 3)):
        for i in range(0, 12, k): b.quad(up(t[i], 7.43), up(t[i + k], 7.43), up(d[i + k], 7.445), up(d[i], 7.445), ST, tint=STT, lod=l)
    for i in (0, 6): b.collide_quad(up(t[i], 7.43), up(t[i + 6], 7.43), up(d[i + 6], 7.445), up(d[i], 7.445))
    paved(b, ccw([*t, *d[::-1]]))


def west_steps(b):
    """Two flights from the pavement of the street up to the door in the south-west link, between a stone wall in steps and a sloping one along the old wing."""
    flight(b, [[(x, 48.2), (x, 46.55)] for x in (-3.55, -3.88, -4.21, -4.54, -4.87, -5.20)], 9.12, .17); flight(b, [[(x, 48.2), (x, 46.55)] for x in (-.20, -.53, -.86, -1.19, -1.52)], 9.92, .16)
    pave(b, [(-3.52, 46.55), (-1.52, 46.55), (-1.52, 48.2), (-3.52, 48.2)], 9.12, "walk_concrete"); pave(b, [(-.17, 46.3), (4.95, 46.3), (4.95, 48.6), (-.17, 48.6)], 9.92, "walk_concrete", edge=.5)
    stone_wall(b, [(-5.75, 46.42), (-5.05, 46.42), (-3.35, 46.42), (-1.65, 46.42), (-.15, 46.42), (2.38, 46.42)], [8.62, 8.66, 9.5, 9.55, 10.3, 10.3], thick=.32, seed=31, tol=0)
    stone_wall(b, [(-7.05, 67.6), (-7.05, 57.0), (-7.05, 51.7)], [9.80, 9.74, 9.72], seed=32); stone_wall(b, [(-7.05, 51.7), (-5.75, 48.36), (-3.45, 48.36)], [9.32, 9.32, 9.34], seed=33)
    stone_wall(b, [(-7.0, 52.7), (-4.6, 50.9), (-1.95, 49.4), (-1.75, 48.36), (-.1, 48.36)], [9.74, 9.78, 9.9, 10.08, 10.08], seed=34)
    for y in (46.72, 48.02):
        with b.at(lod=FINE) as p: p.handrail([(-.05, y, 9.92), (-1.75, y, 9.12)], h=.9, r=.021, mat=FR, posts=[0, 1.85], end=.14); p.handrail([(-3.4, y, 9.12), (-5.4, y, 8.10)], h=.9, r=.021, mat=FR, posts=[0, 2.2], end=.14)


SOLID = [(2.40, 0), (15.18, 0), (15.18, 46.47), (14.34, 46.47), (14.34, 49.30), (23.72, 49.30), (23.72, 47.10), (27.15, 47.10), (27.15, 44.53), (28.79, 44.53), (28.79, 45.6), (30.0, 45.6), (30.0, 43.31), (31.08, 42.52), (44.56, 42.52), (45.64, 43.31), (45.64, 45.6), (46.85, 45.6), (46.85, 44.53),
         (48.49, 44.53), (48.49, 47.10), (51.92, 47.10), (51.92, 49.30), (61.30, 49.30), (61.30, 46.47), (60.47, 46.47), (60.47, .25), (73.27, .25), (73.27, 46.47), (70.74, 46.47), (70.74, 50.8), (72.2, 50.8), (72.2, 49.65), (79.2, 49.65), (79.2, 54.2), (85.9, 54.2), (85.9, 72.7), (84.0, 72.7), (84.0, 74.95),
         (70.0, 74.95), (70.0, 74.3), (68.3, 74.3), (68.3, 74.0), (66.29, 74.0), (66.29, 74.28), (59.49, 74.28), (59.49, 74.6), (55.74, 74.6), (55.74, 75.75), (41.64, 76.75), (41.64, 74.6), (40.2, 74.6), (40.2, 75.9), (34.0, 75.9), (34.0, 76.55), (19.9, 75.2), (19.9, 74.6), (16.15, 74.6),
         (16.15, 74.28), (9.35, 74.28), (9.3, 73.3), (7.1, 73.3), (7.1, 72.95), (6.1, 72.95), (6.1, 72.35), (3.5, 72.35), (3.5, 72.95), (2.5, 72.95), (2.5, 73.3), (.3, 73.3), (.3, 71.63), (1.5, 71.63), (1.5, 69.87), (0, 69.87), (0, 69.17), (-.33, 69.17), (-.33, 55.73), (0, 55.73), (0, 55.03), (1.3, 55.03),
         (1.3, 53.85), (1.0, 53.85), (1.0, 52.2), (4.9, 52.2), (4.9, 46.47), (2.40, 46.47)]


def solid(b):
    """One closed outline of all masses stops the visitor: fewer triangles than every wall by itself."""
    for (x0, y0), (x1, y1) in zip(SOLID, SOLID[1:] + SOLID[:1]): b.collide_quad((x0, y0, 5), (x1, y1, 5), (x1, y1, 22), (x0, y0, 22))


def rect_ring(x0, x1, y0, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def far(b):
    """The far stage, for eyes more than 200 m away: drawn anew with one rectangle for each area of colour that is larger than a few pixels from there."""
    b.finish(); runs = {w.name: w for w in b.wall_runs}; b.geo[2] = b.far_sheet; slab = lambda ring, z, mat, tint=None: level(b, ring, z, mat, lod=FAR, tint=tint)
    def cap(ring, roof): level(b, ring, 27.2, SHEET, tint=215, lod=FAR); flat(b, ccw(np.array(Polygon(ring).buffer(-.45, join_style="mitre").exterior.coords)[:-1]), 27.45, roof, FAR)
    def run(path, *rows, foot=None):                                       # open run of plain walls: rows of (upper edge, material) from the bottom to the top
        w = wall(b, path, rows[-1][0], z0=foot, mat=rows[0][1], closed=False, name="far", shadow=False, lod=FAR); lo = -50
        for z, m in rows: w.zone(lo, z, m); lo = z
        return w
    def strip(f, x0, x1, z0, z1, mat, k=1):
        with f.on() as p: flush(p, x0, x1, z0, z1, mat, lod=FAR, k=k)
    def pane(f, x0, x1, z0, z1, use="hall", room=60, k=1):
        with f.on() as p, p.at(room=room, use=use, floor=9.77) as q: q.pane([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], -.13 * k, GLASS, lod=FAR)
    def sheet(a, c, z0, z1, use="hall", room=60):                          # a wall that is all glass
        L = float(np.hypot(c[0] - a[0], c[1] - a[1]))
        with b.at(*a, 0, rot=float(np.degrees(np.arctan2(c[1] - a[1], c[0] - a[0]))), room=room, use=use, floor=9.77) as p: p.pane([(0, z0), (L, z0), (L, z1), (0, z1)], 0, GLASS, lod=FAR)
    def windows(name, mat, least=2.5, lift=0.0):                           # every larger window of a finished run as one pane on the closed wall; lift: brings those at the back of a niche forward
        for f in (f for k, w in runs.items() if k == name or k.startswith(name + "-recess") for f in w):
            with f.on(0, 0, -lift if "-recess" in f.run.name else 0) as p:
                for o in f.ops:
                    if isinstance(o["op"], Window) and o["op"].w * o["op"].h > least: p.put(o["op"].painted(mat, 128, 2), o["u"], 0, o["v"], room=o["room"], use=o["use"], floor=o["floor"], tint=o["tint"], lod=FAR, col=False, marks=False)
    def bay(a, c, z0, z1, rows, shut, *under, top=None, foot=None, room=60, use="hall"):          # metal wall with its glazed rows as single panes
        f = run([a, c], *under, (top or z1 + .03, FR), foot=foot)[0]; zs = [z0, *rows, z1]; k = 0
        while k < len(zs) - 1:
            j = k
            while j < len(zs) - 2 and ((j + 1) in shut) == (k in shut): j += 1
            if k not in shut and zs[j + 1] - zs[k] > .9: pane(f, .06, f.L - .06, zs[k] + .04, zs[j + 1] - .04, use, room)
            k = j + 1
    # ---- the old wings
    for name, x0, x1, y0, y1, ring, i, u, text in (("Anatomy", 2.40, 15.18, 0, 46.47, (1.24, 16.34, -1.17, 47.9), 1, 19.84, 8.72), ("Physiology", 60.47, 73.27, .25, 46.47, (59.31, 74.43, -.92, 48.0), 3, 46.47 - 19.8, 9.055)):
        w = run([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], (9.5, BASE), (21.2, OLD), (22.5, PK)); w[2]._zones = [(-50, 50, OLD, None)]; windows(name, OLD); (a, c, e, g), z, k = ring, 22.07, np.tan(np.radians(20.5)); h = (c - a) / 2; m = a + h
        for f in (w[0], w[1], w[3]): strip(f, 0, f.L, 18.15, 18.88, PK)
        A, B, C, D, U, V = (a, e, z), (c, e, z), (c, g, z), (a, g, z), (m, e + h, z + h * k), (m, g - h, z + h * k)
        for q in ((A, B, U), (B, C, V, U), (C, D, V), (D, A, U, V)): b.poly(q, "roof_tile", lod=FAR)
        strip(w[0], w[0].L / 2 - .95, w[0].L / 2 + .95, 10.8, 17.1, PK); f = w[i]; strip(f, u - 3.8, u + 3.8, 10.38, 21.2, PK, k=2)
        with f.on(u) as p, p.at(room=17 + i, use="hall", floor=9.77) as q: t = np.linspace(0, np.pi, 6); q.pane([(-1.6, 14.3), (1.6, 14.3), *zip(1.6 * np.cos(t), 19.07 + 1.6 * np.sin(t))], -.37, GLASS, lod=FAR); q.pane([(-1.0, text), (1.0, text), (1.0, 12.7), (-1.0, 12.7)], -.37, GLASS, lod=FAR)
    # ---- the new building: court front, middle block, top storey, north side
    f = run([(14.34, YL), (61.30, YL)], (BELT, M), foot=9.0)[0]
    for s in (-1, 1):
        for i in range(3): x = AX + s * (12.384 + 4.229 * i) - 14.34; strip(f, x - 1.6, x + 1.6, 17.0, 18.65, PK)
    b.quad((14.34, YM - .37, 22.42), (61.30, YM - .37, 22.42), (61.30, YM - .37, BELT), (14.34, YM - .37, BELT), PK, lod=FAR)
    f = run([(AX - BLOCK, YM), (AX + BLOCK, YM)], (26.94, M), foot=17.8)[0]; m = BLOCK; strip(f, 0, 2 * m, 26.5, 26.94, PK); strip(f, m - 4.5, m + 4.5, 17.8, 21.5, MW); strip(f, m - 4.5, m + 4.5, 21.5, 22.5, PK)
    x = np.linspace(4.5, -4.5, 7); R = ((4.518 ** 2) + .915 ** 2) / 2 / .915
    with f.on(m) as p, p.at(room=77, use="hall", floor=22.1) as q: q.pane([(-4.5, 22.8), (4.5, 22.8), *zip(x, 25.445 - R + np.sqrt(R * R - x * x))], -.12, GLASS, lod=FAR)
    for s in (-1, 1): strip(f, *sorted((m + s * 1.51, m + s * 2.36)), 17.8, 25.35, PK, k=2)
    run([(9.35, YN), (9.35, YT), (66.29, YT), (66.29, YN)], (28.5, M), foot=22.3); w = run([(66.29, YN), (NX1, YN), (NX1, NY), (NX0, NY), (NX0, YN), (9.35, YN)], (28.6, M), foot=26.6); w[1].gable((0, 28.6), (YN - NY, 29.31)); w[2].gable((0, 29.31), (NX1 - NX0, 29.31)); w[3].gable((0, 29.31), (YN - NY, 28.6))
    run([(9.35, YN), (9.35, 73.0)], (22.4, M)); f = run([(66.29, YN), (9.35, YN)], (26.62, M))[0]; strip(f, 0, f.L, 22.42, BELT, PK); windows("new building, top storey", M); windows("new building, lower", M, lift=.34); slab([(NX0, NY), (NX1, NY), (NX1, YN), (NX0, YN)], 26.3, "roof_gravel_dark", 60)
    # ---- its roof
    z, k = 27.92, np.tan(np.radians(22.6)); r = (32.1 - z) / k; x0, x1, y0, y1 = 7.75, 67.88, 48.05, 76.24; E = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]; D = [(x0 + r, y0 + r, 32.1), (x1 - r, y0 + r, 32.1), (x1 - r, y1 - r, 32.1), (x0 + r, y1 - r, 32.1)]; h = z + (y1 - NY) * k
    for q in ((E[0], E[1], D[1], D[0]), (E[1], E[2], D[2], D[1]), (E[3], E[0], D[0], D[3]), (E[2], (NX1, y1, z), (NX1, NY, h), (NX0, NY, h), (NX0, y1, z), E[3], D[3], D[2])): b.poly(q, "roof_tile", lod=FAR)
    b.poly(D, STRIP_ROOF[0], tint=STRIP_ROOF[1], lod=FAR); [b.box(x - w_ / 2, x + w_ / 2, 62.15 - d / 2, 62.15 + d / 2, 32.1, 32.95, "insulation_white", skip="DLR", tint=250, lod=FAR) for x, w_, d in LIGHTS]; w = run([(NX0, y1 + .1), (x0 - .1, y1 + .1), (x0 - .1, y0 - .1), (x1 + .1, y0 - .1), (x1 + .1, y1 + .1), (NX1, y1 + .1)], (z + .12, "metal_panel_light"), foot=z - .18); b.box(58.9, 63.1, 59.1, 63.1, 30.0, 33.0, "stucco_white", skip="D", lod=FAR); flat(b, rect_ring(59.62, 62.38, 59.82, 62.38), 33.25, STRIP_ROOF, FAR)
    # ---- entrance bay with the metal slab over it, side entrances
    w = run([(AX - 7.822, YM), (AX - 7.822, 43.31), (AX - 6.737, 42.524), (AX + 6.737, 42.524), (AX + 7.822, 43.31), (AX + 7.822, YM)], (19.72, M), foot=9.0); windows("entrance bay", M); f = w[2]; strip(f, f.L / 2 - 4.9, f.L / 2 + 4.9, 17.0, 18.31, MP)
    q = [(AX - 8.17, 48.26), (AX - 8.17, 42.81), (AX - 7.122, 42.24), (AX + 7.122, 42.24), (AX + 8.17, 42.81), (AX + 8.17, 48.26)]; run(q, (20.45, FR), foot=19.69); slab(q, 20.45, SHEET, 170)
    for s in (-1, 1):
        run(both(s, (9.026, 47.3), (9.026, 44.526), (10.674, 44.526), (10.674, 47.3)), (17.13, MV), foot=8.8); sheet(*both(s, (7.822, 45.6), (9.1, 45.6)), 9.8, 17.13, "lobby", 41); sheet(*both(s, (10.674, 47.1), (14.1, 47.1)), 9.6, 16.7, "lobby", 42); sheet(*both(s, (14.1, 47.1), (14.1, YL)), 9.6, 16.7, "lobby", 42)
        inner = "L" if s > 0 else "R"; b.box(AX + s * 7.83, AX + s * 11.295, 43.79, YL, 17.13, 18.34, FR, top=SHEET, skip="BD" + inner, lod=FAR); b.box(AX + s * 10.67, AX + s * 14.327, 46.5, YL, 16.62, 17.36, FR, top=SHEET, skip="BD" + inner, lod=FAR)
    # ---- links to the old wings
    bay((14.34, 46.47), (14.34, YL), 10.33, 21.5, ROWS_C, SHUT_C, (10.33, MV), top=LINK + .24); bay((61.30, YL), (61.30, 46.47), 10.33, 21.5, ROWS_C, SHUT_C, (10.33, MV), top=LINK + .24)
    bay((4.9, 52.2), (4.9, 46.47), 10.45, 21.5, ROWS_S, SHUT_S, (10.45, MV), top=LINK + .24); bay((70.74, 46.47), (70.74, 50.8), 10.45, 21.5, ROWS_S, SHUT_S, (10.45, MV), top=LINK + .24)
    slab([(4.9, 46.47), (14.34, 46.47), (14.34, YL), (9.35, YL), (9.35, 52.2), (4.9, 52.2)], LINK, *LINK_ROOF); slab([(61.30, 46.47), (70.74, 46.47), (70.74, 50.8), (66.29, 50.8), (66.29, YL), (61.30, YL)], LINK, *LINK_ROOF)
    # ---- west pavilion, marble pier and glass box beside it
    f = run([(1.5, 69.87), (-.33, 69.87), (-.33, 55.03), (1.3, 55.03)], (22.66, M))[1]; w = run([(9.35, 69.5), (0, 69.5), (0, 55.6), (9.35, 55.6)], (26.6, M), (27.2, FR), foot=22.3); windows("west pavilion, top", M); windows("west pavilion", M, lift=.33); strip(w[1], -.2, w[1].L + .2, 22.45, 22.96, PK, k=3.5); cap([(0, 55.6), (9.35, 55.6), (9.35, 69.5), (0, 69.5)], WEST_ROOF)
    for i, y in enumerate((66.11, 62.46, 58.79)): u = 69.87 - y; strip(f, u - 1.5, u + 1.5, 17.1, 18.47, MW)
    run([(1.0, 53.85), (1.0, 52.2), (4.9, 52.2)], (18.27, MV)); bay((1.0, 55.03), (1.0, 52.2), 18.33, 22.5, (20.31, 20.87, 21.49), (2, 3), foot=18.2); sheet((1.0, 52.2), (4.93, 52.2), 18.27, 22.54); sheet((1.3, 55.03), (1.3, 53.85), 9.6, 18.3); slab([(1.0, 52.2), (9.35, 52.2), (9.35, 55.6), (1.0, 55.6)], 22.54, *LINK_ROOF)
    # ---- north-west entrance: two piers, recess with the door, glass box
    run([(2.5, 72.6), (2.5, 73.3), (.3, 73.3), (.3, 71.63)], (18.27, MV)); run([(9.3, 73.3), (7.1, 73.3), (7.1, 72.6)], (18.27, MV)); f = run([(7.1, 72.6), (2.5, 72.6)], (16.3, MV))[0]; pane(f, 1.05, 3.55, 9.85, 13.4, "lobby", 43); sheet((1.5, 71.63), (1.5, 69.87), 9.6, 16.7)
    run([(7.1, 73.2), (2.5, 73.2)], (17.35, FR), foot=16.2); sheet((9.35, 73.2), (.38, 73.2), 17.3, 22.44); bay((.38, 73.2), (.38, 69.87), 17.3, 22.4, (18.3, 20.1, 20.8, 21.5), (0, 3, 4), foot=16.2); slab([(.38, 69.5), (9.35, 69.5), (9.35, 73.2), (.38, 73.2)], 22.44, *LINK_ROOF)
    # ---- east pavilion with its glass bay
    q = [(69.1, 54.2), (85.9, 54.2), (85.9, 72.7), (84.0, 72.7), (84.0, 74.95), (68.3, 74.95)]; w = run(q, (26.6, M), (27.2, FR)); windows("east pavilion", M); cap(q, EAST_ROOF)
    for i in (0, 1, 4): strip(w[i], 0, w[i].L, 22.42, BELT, PK)
    run([(72.2, 49.7), (79.15, 49.7), (79.15, 54.2)], (13.9, M)); bay((72.2, 49.85), (78.95, 50.3), 14.05, 22.4, ROWS_SE, SHUT_SE, foot=13.8, use="lab"); bay((78.95, 50.3), (78.95, 54.2), 14.05, 22.4, ROWS_SE, SHUT_SE, foot=13.8, use="lab"); slab([(66.29, 50.8), (72.2, 50.8), (72.2, 49.85), (78.95, 50.3), (78.95, 54.7), (66.29, 54.7)], 22.4, *LINK_ROOF); b.box(68.0, 72.2, 49.72, 50.8, 21.3, 22.69, M, top=PK, skip="RD", lod=FAR)
    run([(66.29, 50.8), (72.2, 50.8)], (22.4, M)); sheet((66.29, 54.7), (69.1, 54.7), 22.4, 26.6); run([(68.4, 74.5), (66.2, 74.5)], (26.6, M))
    # ---- the north bays and the glazed gap between them
    for q, room in ((WEST_BAY, 71), (EAST_BAY, 72)):
        bay(q[1], q[2], 14.05, 22.5, ROWS_N, SHUT_N, (14.05, MV), top=22.8, room=room); slab(q, 22.6, SHEET, 170)
        for a, c in (q[0:2], q[2:4]): run([a, c], (14.05, MV), (22.8, FR))
    g = 8.3; bay((40.2, 75.9), (34.0, 75.9), g, 22.5, (14.05,) + ROWS_N, tuple(k + 1 for k in SHUT_N), foot=g - .5, room=73, use="lobby"); slab([(34.0, 74.6), (40.2, 74.6), (40.2, 75.9), (34.0, 75.9)], 22.6, "roof_membrane")
    # ---- terrace and planters of the court
    q = [(26.82, 42.1), (26.82, 39.6), (28.0, 38.5), (34.8, 37.84)]; q = q + mir(1, q); w = wall(b, q, 10.02, z0=8.1, mat=GR, tint=GT, closed=False, name="far", shadow=False, lod=FAR); slab([*q, (51.95, 42.1), (51.95, YL), (23.25, YL), (23.25, 42.1)], PAVE, PV)
    for s in (-1, 1): wall(b, mir(s, [(17.4, 41.3), (23.05, 39.55), (23.7, 40.0), (23.7, 44.7)]), 10.04, z0=8.3, mat=GR, tint=GT, closed=False, name="far", shadow=False, lod=FAR)


def build():
    b = Building("school-of-medicine", "School of Medicine", osm=["way/40859912"], origin=(188.26, 289.77), angle=.67, floors=FL); b.services = None; b.far_sheet = Geo()
    old_wings(b)
    low, mid, top = new_building(b); new_roof(b); entrance_bay(b); north_side(b)
    west_pavilion(b); west_links(b); north_west(b); east_side(b); court(b); west_steps(b); solid(b)
    for t in ("School of Medicine: the carving of the two pink reliefs on the south ends of the old wings and the roundels beside their doors are only hinted at.",
              "School of Medicine, north side: the foot of the glass wall between the two bays stands behind shrubs in every photograph; whether it has a door is not known. The wall with a door between main block and east pavilion is inferred from the plan and the lidar.",
              "School of Medicine: windows on the east side of the Physiology wing that trees hide are filled in by the rhythm of the visible ones.",
              "School of Medicine, north-west entrance: size and place of the double door are measured, its leaves are drawn like those in the court.",
              "School of Medicine: steps and stone walls west of the building follow one oblique photograph of 2007 and the lidar.",
              "School of Medicine: the eight path lamps of the court are placed from two photographs of its west half and mirrored.",
              "School of Medicine, seen from the air: what the narrow pale box on the east pavilion and the two bent pipes in the sunken strip are for is not known; the number of the roof outlets, the upper faces of the glass bays on the north side and the colour of the roof over the north-west entrance are guesses."): b.note(t)
    b.foot_ok(8, "the painted basement of the old wings and the veined base course of the new building lie in the plane of the wall (medicine/001, 004, 036)")
    for x, y, r in ((0, 62.5, 5.5), (1.4, 54.5, 1.5), (1.5, 70.7, 1.6), (4.9, 48.5, 4)): b.foot_ok(4, "the glass of the west side comes down to a low white sill just above the bed (medicine/028, 036)", x=x, y=y, r=r)
    b.foot_ok(4, "the glass links of the court stand on a low marble base above a bed (medicine/001, 004)", x=14.24, y=49.13, r=2)
    far(b); return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 1800), check="--check" in sys.argv)
