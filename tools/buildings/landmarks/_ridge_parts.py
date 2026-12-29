"""What the two blocks of The Ridge share (centre_the_ridge.py, centre_the_ridge_east.py): levels, colours, the windows, corner zones, bays, joints, vents, downpipes, eaves, the red
band of the roof and what stands on it.  Heights are NAVD88 - 280 as everywhere; the numbers were measured on eleven photographs solved together, see docs/buildings/centre-the-ridge.md.

A front is described by the coordinate along it (x or y of the block's frame, as in the dossier):
    F = Front(b, w, lambda c: (c, 11.3))                       # the wall line y = 11.3; c runs to the right as seen from outside (up=-1: to the left)
    F.w1(17.12); F.bay(19.37, 22.74, w3=(20.3, 22.37, "hi"), w1=21.2); F.pipe(15.25); F.vents(18.6)
    F.finish()                                                 # joints of the stucco, drawn last: they stop at windows, bays and channels"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import numpy as np
from kit import *
from kit.openings import Light

CREAM, GREY, TRIM, STONE, CAST = "stucco_smooth", "stucco_grey", "paint_white", "granite_ashlar", "cast_stone"
SOFFIT, RED, DECK, JOINT = "paint_ivory", "roof_tile_flat", "roof_membrane", "stucco_taupe"
TC, TG, TT, TJ = 128, 128, 200, 40                                                           # tints: cream, grey, belts and gutters, joints
GRANITE, BASE, BELT, LOW, BAND = 22.80, (20.29, 20.45), (23.19, 23.35), (33.22, 33.40), (34.08, 34.21)       # granite of the public ground floor; sill belt of the others; the three white belts
FLOORS = (19.45, 23.40, 26.75, 30.10, 33.45)
SILLS, WH = (20.47, 24.26, 27.58, 30.92, 34.28), 1.56                                        # window sills, height of a window
SLOTS = ((23.45, 25.83), (26.77, 29.16), (30.07, 32.46), (33.42, 35.83))                     # the tall windows of recesses
TALL = {1: (23.45, 2.40), 2: (26.75, 2.40), 3: (30.10, 2.40)}                                # tall corner windows: foot, height
JOINTS = (26.70, 30.05)
SINK, GUT = .10, .13                                                                         # soffit below the covering, depth of the gutter
RUN, RISE, CAPW, FALL = 2.20, 1.10, .25, .95                                                 # red band: width, height; its white cap; height of the cap above the white deck


class Craft(Light):
    """One sash of the house: an undivided pane above, the lower three quarters halved by a thin bar."""
    def __init__(self, cut=.75, m=.030): self.cut, self.m = cut, m
    def bars(self, w, h, c): return self.m * (w + h * self.cut)
    def rails(self, z0, z1): return [z0 + (z1 - z0) * self.cut]
    def fine(self, p, x0, x1, z0, z1, y, c):
        yb = y + (.012 if p.flat else .03); o = .001 if p.flat else .008; zc = z0 + (z1 - z0) * self.cut; xm = (x0 + x1) / 2
        p.mbar(x0, zc, x1, zc, self.m, y + o, yb, c.mat); p.mbar(xm, z0, xm, zc - self.m * .4, self.m, y + o + .001, yb, c.mat); p.panes([x0, xm, x1], [z0, zc], yb, c.glass); p.panes([x0, x1], [zc, z1], yb, c.glass)


_SILL = dict(h=.10, out=.07, ext=.10, mat=TRIM)
_KW = dict(mat=TRIM, depth=.10, use="bedroom")
_made = {}


def window(kind, h=WH, bar=None, sill=True, far=True):
    """W1 two sashes, W2 one sash, W3 wide pane with a narrow side light on the left (mirrored where it stands on the right), S the slot window."""
    k = (kind, h, bar, sill, far)
    if k not in _made:
        s = dict(sill=_SILL if sill else None, lod2=far, **_KW)
        _made[k] = {"W1": lambda: Window(1.68, h, Craft(), div_x=[0], frame=.05, mullion=.08, **s), "W2": lambda: Window(.84, h, Craft(), frame=.05, **s), "S": lambda: Window(.84, h, Fixed(1, 1, stile=0), frame=.06, **s),
                    "W3": lambda: Window(2.05, h, Fixed(1, [bar / h] if bar else 1, stile=0, muntin=.05), div_x=[-.48], frame=.06, mullion=.15, **s)}[kind]()
    return _made[k]


class Front:
    """One straight front of a block; several walls in line count as one."""
    def __init__(self, b, w, line, up=1, far=True): self.b, self.w, self.line, self.up, self.far, self.gaps, self.sides, self.cols = b, w, line, up, far, [], [], []

    def at(self, c):
        """The wall at coordinate c and the place on it."""
        q = np.asarray(self.line(c), float); f = self.w.near(*q)
        if f not in self.sides: self.sides.append(f)
        return f, f.u_of(*q)

    def _narrow(self, side): return (side == "hi") == (self.up > 0)                          # does the narrow light stand on the right as seen from outside?

    # ---------------------------------------------------------------- windows
    def put(self, op, c, v, mirror=False, **kw): f, u = self.at(c); f.put(op, u, v, mirror=mirror, **kw); return self
    def w1(self, *cs, floors=(0, 1, 2, 3, 4), kind="W1", **kw):
        for c in cs:
            self.cols.append((c, .84 if kind == "W1" else .42))
            for k in floors: self.put(window(kind, sill=0 < k < 4, far=self.far), c, SILLS[k], **kw)
        return self
    def w2(self, *cs, **kw): return self.w1(*cs, kind="W2", **kw)
    def w3(self, a, c, side, tall=(2, 3), short=(0, 1, 4)):
        """Corner window between a and c, its narrow light at the end `side` ("lo" or "hi" of the coordinate)."""
        m = (a + c) / 2
        for k in short: self.put(window("W3", sill=False, far=self.far), m, SILLS[k], self._narrow(side))
        for k in tall: self.put(window("W3", TALL[k][1], .75, sill=False, far=self.far), m, TALL[k][0], self._narrow(side))
        return self
    def slots(self, c, levels=SLOTS, sill=True):
        for i, (z0, z1) in enumerate(levels): self.put(window("S", round(z1 - z0, 2), sill=sill and i in (1, 2), far=False), c, z0, use="stair")
        return self

    # ---------------------------------------------------------------- pieces that stand out
    def bay(self, a, c, w3, w1, floors=(0, 1, 4), z=(26.10, LOW[0])):
        """Grey bay 0.3 m proud on floors 3 and 4 with two tall windows, and the ordinary windows above and below it."""
        f, u = self.at((a + c) / 2); h = abs(c - a) / 2; q = f.pier(u - h, u + h, z[0], z[1], .30, mat=GREY, tint=TG, name="bay"); g = q.front_side; m = (w3[0] + w3[1]) / 2; d = (m - (a + c) / 2) * self.up; r = [f.point(u - h), f.point(u + h), f.point(u + h, .30), f.point(u - h, .30)]
        self.b.poly([(*p, z[0]) for p in r], GREY, tint=TG)                                   # its underside
        for k in (2, 3): g.put(window("W3", 2.40, .75, far=self.far), h + d, TALL[k][0], mirror=self._narrow(w3[2]))
        f.put(Void(1.9, 5.6, passage=False, depth=.02), u + d, 26.85); f.ops[-1]["blind"] = True  # nothing closes the rooms behind the glass
        q.band(LOW[0], BELT_P, TRIM, tint=TT, lod=MID, tol=(0, .02, .1), min_out=(0, 0, 9)); self.gaps.append((f, u - h, u + h)); self.w1(w1, floors=floors); return self

    def channel(self, at, low=BELT[1]):
        """Upright strip 0.3 m wide between two thin white trims, capped a little under the eaves (_z4, _z6)."""
        m = sum(at) / 2; f, u = self.at(m); h = abs(at[1] - at[0]) / 2
        with f.on(u, 0, lod=FINE) as p:
            for z0, z1 in ((low, LOW[0]), (LOW[1], BAND[0]), (BAND[1], 36.35)):
                for x in (-h, h): p.box(x - .012, x + .012, -.018, 0, z0, z1, TRIM, skip="BTD", tint=TT - 30)
            p.box(-h - .012, h + .012, -.018, 0, 36.35, 36.375, TRIM, skip="BLR", tint=TT - 30)
        self.gaps.append((f, u - h, u + h)); return self

    # ---------------------------------------------------------------- small things
    def vents(self, c, n=3, floors=(0, 1, 2, 3, 4), step=.30, bay=False):
        """Groups of round white caps under the ceilings of the storeys. bay: on floors 3 and 4 they sit on the front of a bay."""
        f, u = self.at(c)
        for k in floors:
            with f.on(u, 0, y=-.30 if bay and k in (2, 3) else 0, lod=FINE) as p:
                for i in range(n): cap(p, (i - (n - 1) / 2) * step, (22.98, 26.33 if not bay else 25.98, 29.68, 33.0, 36.78)[k], .062 if i else .078)
        return self

    def pipe(self, c, low=BASE[1], top=True, out=1.18, ground=None):
        """White rectangular downpipe: arm from the gutter, box under the soffit, second box, foot that steps out over the granite."""
        f, u = self.at(c); z0 = float(np.nanmin(f.ground)) - .3 if ground is None else ground
        with f.on(u, 0, lod=MID) as p:
            p.box(-.07, .07, -.12, -.01, low, 35.90, TRIM, skip="BTD", tint=TT)
            if top:
                funnel(p, 36.16, 35.86); p.box(-.07, .07, -.12, -.01, 36.16, 36.70, TRIM, skip="BTD", tint=TT); funnel(p, 37.20, 36.68, .17, .20, .22)
                a, c0 = np.array([0, -.10, 36.62]), np.array([0, -out, 37.08]); d = c0 - a; n = np.array([0, d[2], -d[1]]) / np.hypot(d[1], d[2]) * .055; s = np.array([.07, 0, 0]); q = [-s - n, s - n, s + n, -s + n]
                for i in range(4): j = (i + 1) % 4; p.quad(a + q[j], a + q[i], c0 + q[i], c0 + q[j], TRIM, tint=TT)
            for z in (26.6, 29.95, 33.05): p.box(-.085, .085, -.135, -.005, z, z + .06, TRIM, skip="BTD", tint=TT, lod=FINE)
            if low > 19:
                p.quad((-.09, -.24, low - .02), (.09, -.24, low - .02), (.09, -.12, low + .22), (-.09, -.12, low + .22), TRIM, tint=TT); p.box(-.09, .09, -.24, -.08, z0, low - .02, TRIM, skip="BTD", tint=TT)
                for x in (-.09, .09): t = [(x, -.24, low - .02), (x, -.12, low + .22), (x, 0, low + .22), (x, 0, low - .02)]; p.poly(t if x < 0 else t[::-1], TRIM, tint=TT, lod=FINE)
        self.gaps.append((f, u - .07, u + .07)); return self

    def uprights(self, *cs, z=((BELT[1], LOW[0]), (LOW[1], BAND[0]), (BAND[1], 37.25))):
        """Vertical joints at these places."""
        for c in cs:
            f, u = self.at(c)
            with f.on(u, 0, lod=FINE) as p:
                for z0, z1 in z:
                    cut = sorted((o["v"] - .12, o["v"] + o["op"].h) for o in f.ops if abs(o["u"] - u) < o["op"].w / 2 + .10); lo = z0
                    for a, e in cut + [(z1, z1)]:
                        if min(a, z1) - lo > .05: p.quad((-.007, -.004, lo), (.007, -.004, lo), (.007, -.004, min(a, z1)), (-.007, -.004, min(a, z1)), JOINT, tint=TJ)
                        lo = max(lo, e)
        return self

    def finish(self, lines=JOINTS, *, auto=True, extra=()):
        """Joints of the stucco: horizontal ones at the floors and over the heads of the fifth floor (in the corner zones also at heads and low bars), upright ones beside the windows."""
        for f in self.sides:
            corner = getattr(f, "kind", "") in ("c", "d", "e"); block = [(a, c) for g, a, c in self.gaps if g is f]
            with f.on(0, 0, lod=FINE) as p:
                for z in ([25.9] if corner else list(lines)) + ([27.50, 29.2, 30.85, 32.55] if corner else []) + ([35.93] if f.z1 > 36 else []):
                    if z < f.z0 + .2: continue
                    hole = [(o["u"] - o["op"].w / 2 - .01, o["u"] + o["op"].w / 2 + .01) for o in f.ops if o["v"] - .11 < z < o["v"] + o["op"].h]
                    for a, c in rest(0, f.L, block + hole):
                        if c - a > .06: p.quad((a, -.004, z - .008), (c, -.004, z - .008), (c, -.004, z + .008), (a, -.004, z + .008), JOINT, tint=TJ)
        if auto:
            cs = sorted(self.cols); at = [c + h + .02 for c, h in cs] + [(a + ha + c - hc) / 2 for (a, ha), (c, hc) in zip(cs, cs[1:]) if c - hc - a - ha > 2.6]; self.uprights(*[c for c in at if not any(a - .1 < f.u_of(*self.line(c)) < e + .1 for f, a, e in self.gaps if self.at(c)[0] is f)])
        self.uprights(*extra); return self


def rest(a, c, holes):
    """What is left of the stretch a..c without the holes."""
    out = []; lo = a
    for h0, h1 in sorted(holes):
        if h0 > lo: out.append((lo, min(h0, c)))
        lo = max(lo, h1)
        if lo >= c: return out
    return out + [(lo, c)]


def cap(p, x, z, r):
    """Round vent cap: a low dome of six faces with a dark mouth below."""
    t = np.radians(np.arange(6) * 60 + 30); V = np.r_[np.c_[x + np.cos(t) * r, np.full(6, -.003), z + np.sin(t) * r], [[x, -.055, z + .004]]]; p.tris(V, [[i, (i + 1) % 6, 6] for i in range(6)], TRIM, crease=85, tint=TT - 40)
    p.poly([(x - r * .55, -.0405, z - r * .55), (x + r * .55, -.0405, z - r * .55), (x + r * .32, -.056, z - .012), (x - r * .32, -.056, z - .012)], "shadow_void")


def funnel(p, z1, z0, w=.16, d=.22, h=.14):
    """Conductor head: a box that narrows to the pipe below it."""
    p.box(-w, w, -d, 0, z1 - h, z1, TRIM, skip="BD", tint=TT); a = [(-w, 0, z1 - h), (-w, -d, z1 - h), (w, -d, z1 - h), (w, 0, z1 - h)]; c = [(-.07, 0, z0), (-.07, -.12, z0), (.07, -.12, z0), (.07, 0, z0)]
    for i in range(3): p.quad(c[i], c[i + 1], a[i + 1], a[i], TRIM, tint=TT - 20)


# ------------------------------------------------------------------------------------------------------------------------ skin of the walls
BELT_P = Profile().by(.050).by(.012, .03).by(0, .11).to(0, .18)                              # lower belt: a square band with a sloping top
BELT_G = Profile().by(.050).by(.012, .03).by(0, .09).to(0, .16)
BELT_B = Profile().by(.050).by(.012, .03).by(0, .07).to(0, .13)
SILLB = Profile().by(.060).by(0, .075).to(0, .10)


def skin(w, kinds):
    """Materials of every side. kinds, one letter per side: r cream over a granite base, c its grey corner zone; g cream over a granite ground floor, d its corner zone; p cream over an open porch,
    e its corner zone; k grey recess with belts over granite, q grey recess without belts down to the granite base."""
    for f, k in zip(w, kinds):
        f.kind = k
        if k in "rcq": f.zone(-99, BASE[0] + .05, STONE, 128)
        if k in "gdk": f.zone(-99, GRANITE, STONE, 128)
        if k in "gd": f.zone(GRANITE, BELT[1] - .05, CAST, 134)
        if k in "ce": f.zone(BELT[1] - .05, LOW[0] + .1, GREY, TG)
        if k == "d": f.zone(25.95, LOW[0] + .1, GREY, TG)
        if k in "kq": f.zone(BASE[1] - .05 if k == "q" else 22.5, 99, GREY, TG)
        if k in "rcgdpe": f.zone(BAND[0] + .06, 99, GREY, TG)


def belts(w, fronts):
    """The white belts all round, broken by the bays, and the white sill bands of the corner zones."""
    gaps = [(f, a, c) for F in fronts for f, a, c in F.gaps if c - a > 1]; on = lambda ks: [f for f in w if f.kind in ks]; kw = dict(tint=TT, lod=MID, tol=(0, .02, .1), min_out=(0, 0, 9)); most = on("rcgdpek")
    w.band(BELT[0], BELT_G, TRIM, sides=most, **kw); w.band(LOW[0], BELT_P, TRIM, sides=most, gaps=gaps, **kw); w.band(BAND[0], BELT_B, TRIM, sides=most, **kw)
    if on("rcq"): w.band(BASE[0], BELT_G, TRIM, sides=on("rcq"), **kw)
    for z in JOINTS: w.band(z - .05, SILLB, TRIM, sides=on("cde"), **kw)


# ------------------------------------------------------------------------------------------------------------------------ roof
def eaves(b, ring, walls, z, *, bands, drop=.29, joints=2.6):
    """Level soffit between the walls and the eave line, and the white gutter along the edges `bands` (numbers of the ring)."""
    from shapely.geometry import LineString, Polygon
    zs = z - SINK; W = Polygon(walls); g = Polygon(ring).difference(W)
    for q in getattr(g, "geoms", [g]):
        if q.area > 1e-3: r = np.array(q.exterior.coords)[:-1]; r = r if q.exterior.is_ccw else r[::-1]; b.poly(np.c_[r, np.full(len(r), zs)][::-1], SOFFIT, holes=[np.c_[np.array(h.coords)[:-1], np.full(len(h.coords) - 1, zs)] for h in q.interiors], tint=120)
    n = len(ring); prof = Profile(-.02, 0).to(GUT - .03, 0).to(GUT, .03).to(GUT, drop - .03).to(GUT - .02, drop).to(-.02, drop); runs = []; cur = []
    for e in list(range(n)):
        if e in bands: cur = cur or [ring[e]]; cur.append(ring[(e + 1) % n])
        elif cur: runs.append(cur); cur = []
    if cur: runs.append(cur)
    if len(runs) > 1 and 0 in bands and n - 1 in bands: runs[0] = runs.pop() + runs[0][1:]
    if len(bands) == n: b.sweep(ring, prof, TRIM, z=z - drop, closed=True, tint=TT, tol=(0, .02, .1), min_out=(0, 0, 0))
    else:
        for r in runs: b.sweep(r, prof, TRIM, z=z - drop, tint=TT, tol=(0, .02, .1), min_out=(0, 0, 0))
    for e in bands if joints else ():                                                         # the soffit is made of long boards of stucco
        a, c = np.asarray(ring[e], float), np.asarray(ring[(e + 1) % n], float); L = np.hypot(*(c - a)); d = (c - a) / L; m = np.array([-d[1], d[0]]); k = max(1, int(round(L / joints)))
        for i in range(1, k):
            p0 = a + d * L * i / k; hit = W.intersection(LineString([p0, p0 + m * 3]))
            if hit.is_empty: continue
            t = min(float(np.hypot(*(np.array(q.coords[0]) - p0))) for q in getattr(hit, "geoms", [hit]))
            if t < 2.2: s = d * .007; b.poly([(*(p0 - s), zs - .004), (*(p0 - s + m * t), zs - .004), (*(p0 + s + m * t), zs - .004), (*(p0 + s), zs - .004)], JOINT, tint=70, lod=FINE)


def band_roof(b, ring, z, *, static=(), name="roof"):
    """Red shingles in a narrow band along the eaves, a white cap on its upper edge, the white deck behind. static: edges without a band."""
    return b.roof(ring, z=z, stages=[stage(run=RUN, rise=RISE, mat=RED), stage(run=CAPW, rise=.01, mat=DECK), stage(run=.02, rise=-FALL, mat=DECK)], gables=list(static), deck=DECK, tiles=False, caps=False, valley="", name=name)


def band_end(b, p, inward, face, z):
    """White board that closes the cut end of the band at eave point p."""
    p, m, f = (np.asarray(q, float) for q in (p, inward, face)); q = [(0, z - .29), (RUN + CAPW + .02, z - SINK), (RUN + CAPW + .02, z + RISE + .01), (RUN, z + RISE + .004), (0, z + .004)]; V = [(*(p + m * t), h) for t, h in q]; n = np.cross(np.subtract(V[1], V[0]), np.subtract(V[2], V[1])); b.poly(V if n[:2] @ f > 0 else V[::-1], TRIM, tint=TT)


def parapet(b, path, z1, deck, *, cap_h=.12, thick=.25, closed=False, inner=DECK):
    """White cap on a wall that rises above the flat roof, and the inner face of that wall."""
    b.sweep(path, Profile(0, -cap_h).to(.05, -cap_h).to(.05, 0).to(-thick - .04, 0).to(-thick - .04, -cap_h * .6).to(-thick, -cap_h * .6), TRIM, z=z1, closed=closed, tint=TT, tol=(0, .02, .1), min_out=(0, 0, 0)); b.sweep(path, Profile(-thick, 0).to(-thick, deck - z1), inner, z=z1, closed=closed, caps=False, min_out=(0, 0, 0))


def condenser(p):
    """Heat pump of one flat on a low frame, 0.8 m square."""
    p.box(-.38, .38, -.38, .38, .12, .92, "hvac", skip="D", lod=MID); p.box(-.40, .40, -.40, .40, 0, .12, "metal_panel_dark", skip="TD", lod=FINE); t = np.arange(8) * np.pi / 4; p.poly(np.c_[np.cos(t) * .28, np.sin(t) * .28, np.full(8, .924)], "metal_panel_dark", lod=FINE)


def units(b, a, c, step=.95, z=0.0):
    """A row of condensers from a to c (plan points) and the pipe tray beside it."""
    a, c = np.asarray(a, float), np.asarray(c, float); L = np.hypot(*(c - a)); d = (c - a) / L; n = max(1, int(round(L / step)) + 1); rot = float(np.degrees(np.arctan2(d[1], d[0]))); unit_ = _made.setdefault("condenser", None)
    if unit_ is None: unit_ = _made["condenser"] = Part(); condenser(unit_)
    for i in range(n): q = a + d * (i * L / max(n - 1, 1)); b.put(unit_, q[0], q[1], z, rot=rot)


def tray(b, a, c, z, w=.30, h=.22): a, c = np.asarray(a, float), np.asarray(c, float); d = c - a; L = np.hypot(*d); b_ = float(np.degrees(np.arctan2(d[1], d[0]))); p = b.at(a[0], a[1], z, rot=b_, lod=MID); p.__enter__().box(0, L, -w / 2, w / 2, .08, h, "metal_panel_light", skip="D"); p.__exit__(None, None, None)
