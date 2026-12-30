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
from kit.mesh import prism_mesh
from kit.openings import Light, _Leaves
from kit.shapes import simplify
from _middle_parts import plain

CREAM, GREY, TRIM, FRAME, STONE, CAST = "stucco_ivory", "stucco_greige", "stucco_bright", "paint_white", "granite_ashlar", "cast_stone"
SOFFIT, RED, DECK, JOINT = "paint_ivory", "roof_tile_flat", "roof_tpo", "stucco_taupe"
TC, TG, TT, TW, TJ, TD, TR = 128, 2, 150, 200, 40, 177, 255                                            # tints: cream, grey, white stucco trims, white paint (frames, pipes, gutters), joints, roof deck
GRANITE, BASE, BELT, LOW, BAND = 22.80, (20.29, 20.45), (23.19, 23.35), (33.22, 33.40), (34.08, 34.21)       # granite of the public ground floor; sill belt of the others; the three white belts
FLOORS = (19.45, 23.40, 26.75, 30.10, 33.45)
STONES = (1.3, 1.3)                                                                          # the granite of this house has smaller stones than the material: 0.15 to 0.42 m long (_v3b seen straight on)
SILLS, WH = (20.47, 24.26, 27.58, 30.92, 34.28), 1.56                                        # window sills, height of a window
SLOTS = ((23.45, 25.83), (26.77, 29.16), (30.07, 32.46), (33.42, 35.83))                     # the tall windows of recesses
TALL = {1: (23.45, 2.40), 2: (26.75, 2.40), 3: (30.10, 2.40)}                                # tall corner windows: foot, height
JOINTS = (26.70, 30.05)
VENTS = (22.98, 26.33, 29.68, 33.00)                                                           # white caps of the exhausts, close under the ceilings; those of the fifth floor under the soffit
SINK, GUT = .10, .13                                                                         # soffit below the covering, depth of the gutter
RUN, RISE, CAPW, FALL = 2.92, 1.46, .55, 1.22                                                # red band: width, height; its white cap; height of the cap above the white deck


class Craft(Light):
    """One sash of the house: an undivided pane above, the lower three quarters halved by a thin bar."""
    def __init__(self, cut=.75, m=.030): self.cut, self.m = cut, m
    def bars(self, w, h, c): return self.m * (w + h * self.cut)
    def rails(self, z0, z1): return [z0 + (z1 - z0) * self.cut]
    def fine(self, p, x0, x1, z0, z1, y, c):
        yb = y + (.012 if p.flat else .03); o = .001 if p.flat else .008; zc = z0 + (z1 - z0) * self.cut; xm = (x0 + x1) / 2
        p.mbar(x0, zc, x1, zc, self.m, y + o, yb, c.mat); p.mbar(xm, z0, xm, zc - self.m * .4, self.m, y + o + .001, yb, c.mat); p.panes([x0, x1], [z0, z1], yb, c.glass) if p.flat else (p.panes([x0, xm, x1], [z0, zc], yb, c.glass), p.panes([x0, x1], [zc, z1], yb, c.glass))


_SILL = dict(h=.10, out=.07, ext=.10, mat=TRIM)
_KW = dict(mat=FRAME, depth=.10, use="bedroom", glass="glass_teal")
_made = {}


def flashing(p, w=0.0, h=WH): p.box(-w / 2 - .05, w / 2 + .05, -.035, 0, h, h + .022, FRAME, skip="B", tint=TW - 30, lod=FINE)


def window(kind, h=WH, bar=None, sill=True, far=True, head=False):
    """W1 two sashes, W2 one sash, W3 wide pane with a narrow side light on the left (mirrored where it stands on the right), S the slot window."""
    k = (kind, h, bar, sill, far, head)
    if k not in _made:
        s = dict(sill=_SILL if sill else None, lod2=far, extra=(lambda p, w={"W1": 1.68, "W2": .84, "W3": 2.05, "S": .84}[kind]: flashing(p, w, h)) if head else None, **_KW)
        _made[k] = {"W1": lambda: Window(1.68, h, Craft(), div_x=[0], frame=.05, mullion=.08, **s), "W2": lambda: Window(.84, h, Craft(), frame=.05, **s), "S": lambda: Window(.84, h, Fixed(1, 1, stile=0), frame=.06, **s),
                    "W3": lambda: Window(2.05, h, Fixed(1, [bar / h] if bar else 1, stile=0, muntin=.05), div_x=[-.48], frame=.06, mullion=.15, **s)}[kind]()
        _made[k] = plain(_made[k], (), (0,) if kind in ("W1", "W3") else ())
    return _made[k]


class Front:
    """One straight front of a block; several walls in line count as one."""
    sof = 37.25                                                                              # height of the soffit: west 37.25, east 36.93 (set by the scripts)
    exact = False                                                                            # True: no joint is guessed between windows far from each other
    def __init__(self, b, w, line, up=1, far=True): self.b, self.w, self.line, self.up, self.far, self.gaps, self.sides, self.cols, self.blocks = b, w, line, up, far, [], [], [], []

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
            for k in floors: self.put(window(kind, sill=0 < k < 4, far=self.far and kind == "W1", head=k == 0), c, SILLS[k], **kw)
        return self
    def w2(self, *cs, **kw): return self.w1(*cs, kind="W2", **kw)                             # not drawn in the far stage
    def w3(self, a, c, side, tall=(2, 3), short=(0, 1, 4)):
        """Corner window between a and c, its narrow light at the end `side` ("lo" or "hi" of the coordinate)."""
        m = (a + c) / 2
        for k in short: self.put(window("W3", sill=False, far=self.far, head=k == 0), m, SILLS[k], self._narrow(side))
        for k in tall: self.put(window("W3", TALL[k][1], .75, sill=False, far=self.far), m, TALL[k][0], self._narrow(side))
        return self
    def slots(self, c, levels=SLOTS, sill=True):
        for i, (z0, z1) in enumerate(levels): self.put(window("S", round(z1 - z0, 2), sill=sill and i in (1, 2), far=False), c, z0, use="stair")
        return self

    def slot(self, c, w=1.2, low=BASE[1], levels=SLOTS, depth=.9, caps=()):
        """Narrow recess at the end of a corridor, from the base to the soffit, with the tall windows at its back. caps: heights of vent caps between them."""
        f, u = self.at(c); n = f.recess(Void(w, self.sof - .01 - low, passage=False, depth=depth, reveal=GREY), u, low, mat=GREY); f.ops[-1]["tint"] = TG; n.zone(-99, 99, GREY, TG)
        for z0, z1 in ((SILLS[0], SILLS[0] + WH), *levels): n.put(window("S", round(z1 - z0, 2), sill=False, far=False), n.L / 2, z0, use="stair")
        if caps:
            with n.on(n.L / 2, 0, lod=FINE) as p: [cap(p, 0, z, .08) for z in caps]
        self.gaps.append((f, u - w / 2, u + w / 2)); return self

    # ---------------------------------------------------------------- pieces that stand out
    def bay(self, a, c, w3, w1, floors=(0, 1, 4), z=(26.10, LOW[0])):
        """Grey bay 0.3 m proud on floors 3 and 4 with two tall windows, and the ordinary windows above and below it."""
        f, u = self.at((a + c) / 2); h = abs(c - a) / 2; q = f.pier(u - h, u + h, z[0], z[1], .30, mat=GREY, tint=TG, name="bay"); g = q.front_side; m = (w3[0] + w3[1]) / 2; d = (m - (a + c) / 2) * self.up; r = [f.point(u - h), f.point(u + h), f.point(u + h, .30), f.point(u - h, .30)]
        self.b.poly([(*p, z[0]) for p in r], GREY, tint=TG, lod=MID)                          # its underside
        for k in (2, 3): g.put(window("W3", 2.40, .75, far=self.far), h + d, TALL[k][0], mirror=self._narrow(w3[2]))
        f.put(Void(1.9, 5.6, passage=False, depth=.02), u + d, 26.85); f.ops[-1]["blind"] = True  # nothing closes the rooms behind the glass
        q.band(LOW[0], BELT_P, TRIM, tint=TT, lod=MID, tol=(0, .02, .1), min_out=(0, 0, 9)); x0, x1 = h + d - 1.05, h + d + 1.05
        with g.on(0, 0, lod=FINE) as p:                                                       # joints: level with the sills beside the windows, upright from jamb to jamb
            for e0, e1 in ((0, x0 - .02), (x1 + .02, g.L)):
                if e1 - e0 > .1: [seam(p, e0, z0 - .008, e1, z0 + .008) for z0 in (TALL[2][0] - .03, TALL[3][0] - .03)]
            for x in (x0, x1): [seam(p, x - .007, z0, x + .007, z1) for z0, z1 in ((TALL[2][0] + 2.42, TALL[3][0] - .12), (TALL[3][0] + 2.42, z[1] - .01))]
        self.gaps.append((f, u - h, u + h)); self.w1(w1, floors=floors); return self

    def channel(self, at, low=BELT[1]):
        """Upright strip 0.3 m wide between two thin white trims, capped a little under the eaves (_z4, _z6)."""
        m = sum(at) / 2; f, u = self.at(m); h = abs(at[1] - at[0]) / 2
        with f.on(u, 0, lod=FINE) as p:
            for z0, z1 in ((low, LOW[0]), (LOW[1], BAND[0]), (BAND[1], 36.35)):
                for x in (-h, h): p.box(x - .012, x + .012, -.018, 0, z0, z1, FRAME, skip="BTD", tint=TW - 30)
            p.box(-h - .012, h + .012, -.018, 0, 36.35, 36.375, FRAME, skip="BLR", tint=TW - 30)
        self.gaps.append((f, u - h, u + h)); return self

    # ---------------------------------------------------------------- small things
    def vents(self, c, n=3, floors=(0, 1, 2, 3, 4), step=.30, bay=False, zs=None):
        """Groups of round white caps under the ceilings of the storeys. bay: on floors 3 and 4 they sit on the front of a bay."""
        f, u = self.at(c)
        for k in floors:
            z = (zs or (*VENTS, self.sof - .47))[k] - (.35 if bay and k == 1 and zs is None else 0)
            with f.on(u, 0, y=-.30 if bay and 26.15 < z < LOW[0] else 0, lod=FINE) as p:
                for i in range(n): cap(p, (i - (n - 1) / 2) * step, z, .072 if i else .088)
        return self

    def pipe(self, c, low=BASE[1], top=True, out=1.18, ground=None, jog=0.0):
        """White rectangular downpipe: arm from the gutter, box under the soffit, second box, foot that steps out over the granite. top=False: from a box under the parapet, where there are no eaves. jog: how far the granite below stands before the stucco."""
        f, u = self.at(c); z0 = float(np.nanmin(f.ground)) - .3 if ground is None else ground; s = self.sof; m = s - 1.35
        with f.on(u, 0, lod=MID) as p:
            p.box(-.07, .07, -.12, -.01, low, m, FRAME, skip="BTD", tint=TW)
            if top:
                funnel(p, m + .26, m - .04); p.box(-.07, .07, -.12, -.01, m + .26, s - .55, FRAME, skip="BTD", tint=TW); funnel(p, s - .05, s - .57, .17, .20, .22)
                a, c0 = np.array([0, -.10, s - .63]), np.array([0, -out, s - .17]); d = c0 - a; n = np.array([0, d[2], -d[1]]) / np.hypot(d[1], d[2]) * .055; r = np.array([.07, 0, 0]); q = [-r - n, r - n, r + n, -r + n]
                for i in range(4): j = (i + 1) % 4; p.quad(a + q[j], a + q[i], c0 + q[i], c0 + q[j], FRAME, tint=TW, lod=FINE if i in (0, 2) else MID)
            else: p.box(-.07, .07, -.12, -.01, m, s + .41, FRAME, skip="BTD", tint=TW); funnel(p, s + .80, s + .37, .19, .22, .26)
            for z in (26.6, 29.95, 33.05): p.box(-.085, .085, -.135, -.005, z, z + .06, FRAME, skip="BTD", tint=TW, lod=FINE)
            if low > 19:
                y0, y1 = (-jog - .18, -jog - .005) if jog else (-.24, -.01)
                p.quad((-.09, y0, low - .02), (.09, y0, low - .02), (.09, -.12, low + .22), (-.09, -.12, low + .22), FRAME, tint=TW); p.box(-.09, .09, y0, y1, z0, low - .02, FRAME, skip="BTD", tint=TW)
                for x in (-.09, .09): t = [(x, y0, low - .02), (x, -.12, low + .22), (x, 0, low + .22), (x, 0, low - .02)]; p.poly(t if x < 0 else t[::-1], FRAME, tint=TW, lod=FINE)
        self.gaps.append((f, u - .07, u + .07)); return self

    def uprights(self, *cs, z=None):
        """Vertical joints at these places."""
        z = z or ((BELT[1], LOW[0]), (LOW[1], BAND[0]), (BAND[1], self.sof))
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
            cs = sorted(self.cols); s = 1 if self.up > 0 else -1; at = [c + s * (h + .02) for c, h in cs] + [(a + ha + c - hc) / 2 for (a, ha), (c, hc) in zip(cs, cs[1:]) if c - hc - a - ha > 2.6 and not self.exact]; self.uprights(*[c for c in at if not any(a - .1 < f.u_of(*self.line(c)) < e + .1 for f, a, e in self.gaps if self.at(c)[0] is f)])
            for f in self.sides:                                                              # joints of the cast-stone course over the granite
                if getattr(f, "kind", "") in ("g", "d") and (f.z0 < GRANITE - 1 or getattr(f, "course", False)):
                    n = max(1, int(round(f.L / 1.25)))
                    with f.on(0, 0, y=-.034, lod=FINE) as p: [seam(p, f.L * i / n - .006, GRANITE + .06, f.L * i / n + .006, BELT[0] - .01, 60) for i in range(1, n) if not (hasattr(f, "canopy") and f.canopy[0] < f.L * i / n < f.canopy[1])]
        self.uprights(*extra); return self

    def rule(self, a, c, *zs):
        """Level joints between two places of one wall."""
        f, u = self.at((a + c) / 2); h = abs(c - a) / 2
        with f.on(u, 0, lod=FINE) as p: [seam(p, -h, z - .008, h, z + .008) for z in zs]
        return self


def seam(p, x0, z0, x1, z1, tint=TJ, y=-.004): p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), JOINT, tint=tint, lod=FINE)


def framed(F, c, w=1.66, glass=1.26, z=(19.47, 21.94), low=None, div=(), bar=.785, use="lobby"):
    """Window of the granite ground floor in a frame of cream cast stone: flat jambs, a head with a thin cap, a sill, a smooth panel from there to the ground (_v3b, _ap1). div: mullions, metres from the middle.
    low="sill": the frame ends on a sill of its own, granite below it (north-east court, _n15)."""
    f, u = F.at(c); h = z[1] - z[0]; g, a = glass / 2, w / 2; top = z[1] + .15; short = low == "sill"; low = z[0] - .02 if short else min(float(np.nanmin(f.ground)) - .2, z[0] - .6) if low is None else low
    f.put(Window(glass, h, Fixed(1, [bar], stile=0, muntin=.05), div_x=list(div), frame=.05, mullion=.06, mat=FRAME, depth=.20, reveal=CAST, use=use), u, z[0])
    with f.on(u, 0) as p:
        for x0, x1 in ((-a, -g), (g, a)): p.box(x0, x1, -.04, 0, low, z[1], CAST, skip="BTD", tint=136, lod=MID)
        p.box(-a, a, -.04, 0, z[1], top, CAST, skip="BT", tint=136, lod=MID); p.box(-a - .02, a + .02, -.065, 0, top, top + .045, CAST, skip="B", tint=142, lod=FINE); m = (a + g) / 2; e = (a - g) / 2
        if short: p.box(-a - .03, a + .03, -.075, 0, z[0] - .13, z[0], CAST, skip="B", tint=142, lod=MID)
        else: p.box(-g, g, -.02, 0, low, z[0] - .09, CAST, skip="BTDLR", tint=132, lod=MID); p.box(-g + .005, g - .005, -.075, 0, z[0] - .09, z[0], TRIM, skip="B", tint=TT, lod=MID)
        for x in (-m, m): [seam(p, x - e, q - .004, x + e, q + .004, 80, -.043) for q in ((z[0] + z[1]) / 2, z[1], *(() if short else (z[0] - .06,)))]
    F.blocks.append((f, u - a, u + a)); return F


def pair(leaf):
    """Two leaves in one field of a storefront, under one undivided transom (main entrance, _v3b)."""
    return _Leaves(2, leaf)


def shop(F, a, c, div=(), z=(19.60, 21.93), low=None, top=GRANITE, depth=.55, rows=(), doors=None, side=STONE, sill=True, use="lobby"):
    """Glazed bay between the granite piers of the public ground floor, set back: white frames, cream panels above, granite below. div: mullions, metres from its left end as seen from outside."""
    f, u = F.at((a + c) / 2); w = abs(c - a); low = f.z0 if low is None else low; n = f.recess(Void(w, top - low, passage=False, depth=depth, reveal=side), u, low, mat=STONE); n.uvk = np.array(STONES); n.run.zone(z[1], 99, CAST, 134); m = n.L / 2; W = w - .03
    n.put(Curtain(W, z[1] - z[0], cols=[(x - .015) / W for x in div] if len(div) else 1, rows=[(q - z[0]) / (z[1] - z[0]) for q in rows] if len(rows) else 1, cap=(.07, .08), mat=FRAME, glass="glass_curtain", doors=doors, use=use), m, z[0])
    with n.on(m - w / 2, 0) as p:
        if sill: p.box(.01, w - .01, -.10, 0, z[0] - .10, z[0], TRIM, skip="B", tint=TT, lod=MID)
        for x in div: seam(p, x - .006, z[1] + .04, x + .006, top - .01, 60)
    F.blocks.append((f, u - w / 2, u + w / 2)); return n


def slab_canopy(b, ring, z0, z1, *, cap=.15, lamps=(), joints=1.6, edges=None):
    """Flat canopy: fascia of cream panels, a white cap that stands out a little, a grey-brown soffit with round lights. ring: plan, counter-clockwise; edges: numbers of the edges that show, in order (default all)."""
    r = [np.asarray(q, float) for q in ring]; n = len(r); E = list(range(n)) if edges is None else list(edges)
    for e in E:
        a, c = r[e], r[(e + 1) % n]; b.quad((*a, z0), (*c, z0), (*c, z1 - cap), (*a, z1 - cap), CAST, tint=146); L = np.hypot(*(c - a)); d = (c - a) / L; o = np.array([d[1], -d[0]]) * .004; k = max(1, int(round(L / joints)))
        for i in range(1, k): q = a + d * L * i / k + o; s = d * .006; b.quad((*(q - s), z0), (*(q + s), z0), (*(q + s), z1 - cap), (*(q - s), z1 - cap), JOINT, tint=60, lod=FINE)
    path = [r[E[0]]] + [r[(e + 1) % n] for e in E]; b.sweep(path[:-1] if edges is None else path, Profile(0, -.012).to(.04, 0).to(.04, cap).to(-.12, cap), TRIM, z=z1 - cap, closed=edges is None, tint=TT, lod=MID, min_out=(0, 0, 0))
    b.poly([(*q, z0) for q in r[::-1]], "stucco_taupe", tint=120, lod=MID); b.poly([(*q, z1 - .02) for q in r], DECK, tint=TD); b.shadow(*prism_mesh(np.array(r), z0 + .02, z1 - .02))
    for x, y in lamps:
        with b.at(x, y, z0) as p: t = np.arange(12) * np.pi / 6; p.poly(np.c_[np.cos(-t) * .13, np.sin(-t) * .13, np.full(12, -.006)], "lamp_glow", lod=FINE); p.mark("light", 0, 0, -.03, d=(0, 0, -1), light="spot")


def rest(a, c, holes):
    """What is left of the stretch a..c without the holes."""
    out = []; lo = a
    for h0, h1 in sorted(holes):
        if h0 > lo: out.append((lo, min(h0, c)))
        lo = max(lo, h1)
        if lo >= c: return out
    return out + [(lo, c)]


def cap(p, x, z, r):
    """Round vent cap: a low dome of eight faces with a dark mouth below."""
    n = 6 if z > 28 else 8; t = np.arange(n) * 2 * np.pi / n + np.pi / n; V = np.r_[np.c_[x + np.cos(t) * r, np.full(n, -.003), z + np.sin(t) * r], [[x, -.065, z + .010]]]; p.tris(V, [[i, (i + 1) % n, n] for i in range(n)], FRAME, crease=85, tint=TW)
    if n < 8: return                                                                         # nobody sees the mouth of the upper ones
    p.poly([(x - r * .62, -.030, z - r * .60), (x + r * .62, -.030, z - r * .60), (x + r * .50, -.069, z - .002), (x - r * .50, -.069, z - .002)], "shadow_void")


def funnel(p, z1, z0, w=.16, d=.22, h=.14):
    """Conductor head: a box that narrows to the pipe below it."""
    p.box(-w, w, -d, 0, z1 - h, z1, FRAME, skip="BD", tint=TW, lod=FINE); a = [(-w, 0, z1 - h), (-w, -d, z1 - h), (w, -d, z1 - h), (w, 0, z1 - h)]; c = [(-.07, 0, z0), (-.07, -.12, z0), (.07, -.12, z0), (.07, 0, z0)]
    for i in range(3): p.quad(c[i], c[i + 1], a[i + 1], a[i], FRAME, tint=TW - 20, lod=FINE)


# ------------------------------------------------------------------------------------------------------------------------ skin of the walls
BELT_P = Profile().by(.050).by(.012, .03).by(0, .11).to(0, .18)                              # lower belt: a square band with a sloping top
BELT_G = Profile().by(.050).by(.012, .03).by(0, .09).to(0, .16)
BELT_B = Profile().by(.050).by(.012, .03).by(0, .07).to(0, .13)
SILLB = Profile().by(.060).by(0, .075).to(0, .10)
COURSE = Profile().by(.03).by(0, .37)                                                        # cast stone between the granite and the lower belt


def skin(w, kinds):
    """Materials of every side. kinds, one letter per side: r cream over a granite base, c its grey corner zone; g cream over a granite ground floor, d its corner zone; p cream over an open porch,
    e its corner zone; t cream to the ground (tower of the east building); k grey recess with belts over granite, q grey recess without belts down to the granite base."""
    for f, k in zip(w, kinds):
        f.kind = k
        if k in "rcq": f.zone(-99, BASE[0] + .05, STONE, 128)
        if k in "gdk": f.zone(-99, GRANITE, STONE, 128)
        if k in "gd": f.zone(GRANITE, BELT[1] - .05, CAST, 134)
        if k in "ce": f.zone(BELT[1] - .05, LOW[0] + .1, GREY, TG)
        if k == "d": f.zone(25.85, LOW[0] + .1, GREY, TG)
        if k in "kq": f.zone(BASE[1] - .05 if k == "q" else 22.5, 99, GREY, TG)
        if k in "rcgdpet": f.zone(BAND[0] + .06, 99, GREY, TG)


def belts(w, fronts):
    """The white belts all round, broken by the bays, and the white sill bands of the corner zones. Over a granite ground floor the lowest belt is of cream cast stone like the course below it (_a10); sides marked
    `proud` have their granite, course and belt on a wall of its own."""
    gaps = [(f, a, c) for F in fronts for f, a, c in F.gaps if c - a > 1]; on = lambda ks: [f for f in w if f.kind in ks]; kw = dict(tint=TT, lod=MID, tol=(0, .02, .1), min_out=(0, 0, 9)); most = on("rcgdpekt"); low = [f for f in on("gd") if (f.z0 < GRANITE - 1 or getattr(f, "course", False)) and not getattr(f, "proud", False)]
    def band(z, prof, mat, *, sides, gaps=(), tint, **k):
        h = {BELT_P: .18, BELT_G: .16, BELT_B: .13}.get(prof, .10); w.band(z, prof, mat, sides=sides, gaps=list(gaps), tint=tint, **{**k, "lod": FINE})
        for f in sides:
            with f.on(0, 0, lod=(1,)) as p:
                for a, c in rest(-.03, f.L + .03, [(x0, x1) for g, x0, x1 in gaps if g is f]): p.quad((a, -.05, z), (c, -.05, z), (c, -.004, z + h), (a, -.004, z + h), mat, tint=tint)
    band(BELT[0], BELT_G, TRIM, sides=[f for f in most if f not in low and not getattr(f, "proud", False)], **kw)
    if low: band(BELT[0], BELT_G, CAST, sides=low, **{**kw, "tint": 146})
    band(LOW[0], BELT_P, TRIM, sides=most, gaps=gaps, **kw); band(BAND[0], BELT_B, TRIM, sides=most, **kw)
    if on("rcq"): band(BASE[0], BELT_G, TRIM, sides=on("rcq"), **kw)
    for z in JOINTS: band(z - .05, SILLB, TRIM, sides=on("cde"), **kw)
    if on("d"): band(24.10, SILLB, TRIM, sides=on("d"), **kw)
    if low: w.band(GRANITE + .02, COURSE, CAST, sides=low, gaps=[(f, *f.canopy) for f in low if hasattr(f, "canopy")], tint=134, lod=FINE, tol=(0, .02, .1), min_out=(0, 0, 9))


# ------------------------------------------------------------------------------------------------------------------------ roof
def off(path, d):
    """An open plan path moved d metres outward (to the right of its direction), ends cut square."""
    P = np.asarray(path, float); D = np.diff(P, axis=0); D /= np.hypot(*D.T)[:, None]; N = np.c_[D[:, 1], -D[:, 0]]; out = [P[0] + N[0] * d]
    for i in range(1, len(P) - 1): out.append(P[i] + (N[i - 1] + N[i]) * d / (1 + N[i - 1] @ N[i]))
    return np.array(out + [P[-1] + N[-1] * d])


def soffit(b, ring, walls, z, runs, *, joints=2.6):
    """Level soffit between the walls and the eave line `ring`, with the joints of its boards under the runs."""
    from shapely.geometry import LineString, Polygon
    W = Polygon(walls); g = Polygon(ring).difference(W)
    for q in getattr(g, "geoms", [g]):
        if q.area < .02: continue
        r = np.array(q.exterior.coords)[:-1]; r = r if q.exterior.is_ccw else r[::-1]; b.poly(np.c_[r, np.full(len(r), z)][::-1], SOFFIT, holes=[np.c_[np.array(h.coords)[:-1], np.full(len(h.coords) - 1, z)] for h in q.interiors], tint=120)
    for run in runs:
        for a, c in zip(np.asarray(run, float), np.asarray(run, float)[1:]):
            L = np.hypot(*(c - a)); d = (c - a) / L; m = np.array([-d[1], d[0]]); k = max(1, int(round(L / joints)))
            for i in range(1, k):
                p0 = a + d * L * i / k; hit = W.intersection(LineString([p0, p0 + m * 3.4]))
                if hit.is_empty: continue
                t = min(float(np.hypot(*(np.array(q.coords[0]) - p0))) for q in getattr(hit, "geoms", [hit])) - .005; s = d * .007
                b.poly([(*(p0 - s), z - .004), (*(p0 - s + m * t), z - .004), (*(p0 + s + m * t), z - .004), (*(p0 + s), z - .004)], JOINT, tint=70, lod=FINE)


def bands(b, runs, z, *, drop=.29, ends=(), short=(), sof=None):
    """The visible roof: along every run of eaves (outer lip of the gutter, counter-clockwise) a white gutter, a band of red shingles, its white cap and the drop to the deck.
    ends: (number of the run, 0 or 1) where the band ends in the open and shows a white board down to the soffit `sof`. short: runs whose last edge is shorter than the band is wide, there it is a mere triangle beside the hip."""
    g = GUT; gut = Profile(-g - .02, 0).to(-.03, 0).to(0, .03).to(0, drop - .03).to(-.02, drop).to(-g - .02, drop)
    for i, r in enumerate(runs):
        lip = off(r, -g); b.sweep(r, gut, FRAME, z=z - drop, tint=TW, lod=MID, tol=(0, .02, .1), min_out=(0, 0, 0)); b.sweep(r, Profile(-g - .02, drop - .06).to(-g - .02, 0), FRAME, z=z - drop, caps=False, tint=TW, lod=FINE); b.sweep(r, Profile(0, 0).to(0, drop), FRAME, z=z - drop, caps=False, tint=TW, lod=(2,), min_out=(0, 0, 0)); cut = (None, None)
        if i in short:
            p, q = lip[-2], lip[-1]; L = np.hypot(*(q - p)); d = (q - p) / L; m = np.array([-d[1], d[0]]); k = np.hypot(RUN, RISE) / RUN; o = (p - lip[-3]) / np.hypot(*(p - lip[-3])); lip = lip[:-1]; cut = (None, (*(d + o), 0))
            b.poly([(*p, z), (*q, z), (*(q + m * L), z + L * RISE / RUN)], RED, tint=TR, uv=np.array([(0, 0), (L, 0), (L, L * k)]))
            T, o0, o1, h = q + m * L, p + (d + m) * RUN, p + (d + m) * (RUN + CAPW), z + L * RISE / RUN          # boards that close the cut end of the hip and of the cap beside it, seen from the deck
            b.poly([(*q, z), (*T, z), (*T, h)], TRIM, tint=TT); b.poly([(*T, z), (*o1, z), (*o1, z + RISE + .03), (*o0, z + RISE + .03), (*T, h)], TRIM, tint=TT)
        b.sweep(lip, Profile(0, 0).to(-RUN, RISE), RED, z=z, caps=False, cut=cut, tint=TR, min_out=(0, 0, 0))
        b.sweep(lip, Profile(-RUN, RISE - .02).to(-RUN, RISE + .03).to(-RUN - CAPW, RISE + .03).to(-RUN - CAPW, RISE - FALL), TRIM, z=z, caps=False, cut=cut, lod=MID, tint=TT, min_out=(0, 0, 0))
    for i, e in ends:
        r = np.asarray(runs[i], float); p, q = (r[0], r[1]) if e == 0 else (r[-1], r[-2]); d = (q - p) / np.hypot(*(q - p)); m = np.array([-d[1], d[0]]) * (1 if e == 0 else -1)
        band_end(b, p + m * g, m, -d, z, sof)


def band_end(b, p, inward, face, z, sof=None):
    """White board that closes the cut end of the band; p on the inner edge of the gutter."""
    p, m, f = (np.asarray(q, float) for q in (p, inward, face)); lo = sof or z - SINK - .02; q = [(0, lo), (RUN + CAPW, lo), (RUN + CAPW, z + RISE + .03), (RUN, z + RISE + .03), (0, z)]; V = np.array([(*(p + m * t), h) for t, h in q]); n = np.cross(V[1] - V[0], V[2] - V[1])
    b.poly(V if n[:2] @ f > 0 else V[::-1], TRIM, tint=TT)


def deck(b, ring, runs, z):
    """White membrane behind the bands and between the parapets, with a low edge where it lies open."""
    from shapely.geometry import LineString, Polygon
    g = Polygon(ring)
    for r in runs: g = g.difference(LineString(r).buffer(.95, cap_style="flat", join_style="mitre"))
    for q in getattr(g, "geoms", [g]):
        if q.area > .5: r = np.array(q.exterior.coords)[:-1]; r = r if q.exterior.is_ccw else r[::-1]; b.poly(np.c_[r, np.full(len(r), z)], DECK, tint=TD); b.sweep(r, Profile(-.008, -.34).to(-.008, 0), TRIM, z=z, closed=True, caps=False, tint=TT, lod=FINE, min_out=(0, 0, 0))


def parapet(b, path, z1, low, *, cap_h=.17, thick=.25, closed=False, face=None, inner=DECK):
    """White cap on a wall that rises above the flat roof, and the inner face of that wall down to `low`. face: also draw its front from this height."""
    if face is not None: b.sweep(path, Profile(0, face - z1).to(0, -cap_h + .01), GREY, z=z1, closed=closed, caps=False, tint=TG, min_out=(0, 0, 0))
    b.sweep(path, Profile(0, -cap_h).to(.05, -cap_h).to(.05, 0).to(-thick - .04, 0).to(-thick - .04, -cap_h * .6).to(-thick, -cap_h * .6), TRIM, z=z1, closed=closed, tint=TT, lod=MID, tol=(0, .02, .1), min_out=(0, 0, 0))
    b.sweep(path, Profile(-thick, -.05).to(-thick, low - z1), inner, z=z1, closed=closed, caps=False, lod=MID, tint=TD if inner == DECK else TT, min_out=(0, 0, 0))


def condenser(p):
    """Heat pump of one flat, dark grey, 0.60 m square and 0.72 m high, with a wire guard round its coil and the fan in its top."""
    w = .30; p.box(-w + .02, w - .02, -w + .02, w - .02, 0, .72, "grating", skip="DT", tint=200, lod=FINE); p.quad((-w, -w, .72), (w, -w, .72), (w, w, .72), (-w, w, .72), LINES, tint=175, lod=FINE); t = np.arange(8) * np.pi / 4 + .39
    p.poly(np.c_[np.cos(t) * .24, np.sin(t) * .24, np.full(8, .724)], "metal_panel_dark", lod=FINE); p.box(-w, w, -w, w, 0, .72, UNIT, skip="DT", tint=10, lod=(1,)); p.quad((-w, -w, .72), (w, -w, .72), (w, w, .72), (-w, w, .72), LINES, tint=140, lod=(1,))


def curb(p):
    """Grey metal hood where the refrigerant lines of a group of heat pumps go through the roof."""
    p.box(-.36, .36, -.24, .24, 0, .30, "hvac", skip="DT", tint=10, lod=MID); p.box(-.42, .42, -.30, .30, .30, .36, "hvac", skip="D", tint=30, lod=FINE); p.quad((-.40, -.28, .34), (.40, -.28, .34), (.40, .28, .34), (-.40, .28, .34), "hvac", tint=20, lod=(1,))


UNIT, LINES = "paint_grey", "paint_charcoal"


def units(b, a, c, step=1.3, z=0.0, side=None, rot0=0.0):
    """A row of heat pumps from a to c (plan points) and beside it the bundle of their black insulated lines, on the side of the lower coordinate, `side` = -1: on the other. From afar the row is one dark bar."""
    a, c = np.asarray(a, float), np.asarray(c, float); L = np.hypot(*(c - a)); d = (c - a) / L if L > .1 else np.array([1.0, 0]); n = max(1, int(round(L / step)) + 1); rot = float(np.degrees(np.arctan2(d[1], d[0]))); s = L / max(n - 1, 1)
    if abs((rot - rot0 + 45) % 90 - 45) < 3: rot = rot0 + 90 * round((rot - rot0) / 90)      # exactly parallel to the wing
    if "condenser" not in _made: _made["condenser"] = Part(); condenser(_made["condenser"])
    for i in range(n): q = a + d * (i * s); b.put(_made["condenser"], q[0], q[1], z, rot=rot)
    y = -.47 * (side or (1 if d[0] > abs(d[1]) or d[0] < -abs(d[1]) else -1)) * (1 if d[0] + d[1] > 0 else -1)
    with b.at(a[0], a[1], z, rot=rot) as p:
        x0, x1, y0, y1, h = -.30, L + .30, y - .11, y + .11, .13; p.quad((x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h), LINES, tint=190, lod=MID)
        p.quad((x0, y0, 0), (x1, y0, 0), (x1, y0, h), (x0, y0, h), LINES, tint=190, lod=FINE); p.quad((x1, y1, 0), (x0, y1, 0), (x0, y1, h), (x1, y1, h), LINES, tint=190, lod=FINE)
        if n > 1: p.box(-.30, L + .30, -.26, .26, 0, .45, UNIT, skip="DLR", tint=150, lod=FAR)


def curbs(b, points, z, rows=()):
    """The hoods of the lines at these places, each with a thin bundle that leaves it aslant towards the nearest of the rows (seen on both obliques of 2024)."""
    if "curb" not in _made: _made["curb"] = Part(); curb(_made["curb"])
    for q in points:
        b.put(_made["curb"], q[0], q[1], z, rot=q[2] if len(q) > 2 else 0); p = np.array(q[:2], float); best = None
        for a, c in rows:
            a, c = np.asarray(a, float), np.asarray(c, float); L = np.hypot(*(c - a))
            if L < .1: continue
            d = (c - a) / L; s = float((p - a) @ d); e = a + d * np.clip(s + (1.1 if s < L / 2 else -1.1), 0, L); g = float(np.hypot(*(e - p)))
            if .8 < g < 3.6 and (best is None or g < best[0]): best = g, e
        if best: m, e = np.array([-(best[1] - p)[1], (best[1] - p)[0]]) / best[0] * .07, best[1]; b.poly([(*(p - m), z + .07), (*(e - m), z + .07), (*(e + m), z + .07), (*(p + m), z + .07)], UNIT, tint=170, lod=FINE)


# ------------------------------------------------------------------------------------------------------------------------ low walls of the courts
CAPS, IRON = "step_stone", "paint_black"


def low_wall(b, path, top, foot, *, thick=.42, cap=.09, over=.03, ends=(None, None), s0=0.0, tint=None, solid=True, inside=True):
    """Low wall of squared granite with a light cap along a smooth plan path (its centre line, the outer side on the right). ends: height from which the start and the end of the path show a smooth face
    (they stand free above a lower neighbour), None where a neighbour hides them. s0: metres along the wall at which the pattern of the stones begins; returned for the next piece. inside=False: earth lies
    behind it, the middle stage leaves that face out."""
    P = np.asarray(path, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; w, o = thick / 2, thick / 2 + over
    for l in MID:
        k = simplify(P, (.009, .14)[l]); q, s = P[k], (s0 + L[k]) * STONES[0]; hi = top - cap if l == 0 else top
        for side in (w, -w):
            if l and side < 0 and not inside: continue
            R = off(q, side); G = np.stack([np.c_[R, np.full(len(R), z)] for z in (foot, hi)], 1); uv = np.dstack([np.c_[s, s], G[..., 2] * STONES[1]]); b.grid(*((G, STONE, uv) if side > 0 else (G[::-1], STONE, uv[::-1])), lod=(l,))
        c = q.copy()
        for e, n in ((0, 1), (-1, -2)):
            if ends[e] is None: continue
            d = (q[e] - q[n]) / np.hypot(*(q[e] - q[n])); c[e] = q[e] + d * over; m = np.array([-d[1], d[0]]) * w; r = [q[e] - m, q[e] + m]; b.poly([(*r[0], ends[e]), (*r[1], ends[e]), (*r[1], hi), (*r[0], hi)], CAPS, tint=tint, lod=(l,))
        b.sweep(c, Profile(o, 0).to(o, cap - .014).to(o - .014, cap).to(-o + .014, cap).to(-o, cap - .014).to(-o, 0) if l == 0 else Profile(w, cap).to(-w, cap), CAPS, z=top - cap, lod=(l,), tint=tint, tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, 0, 0), bevel=0, caps=l == 0)
    if solid: q = P[simplify(P, .12)]; b.collide(*prism_mesh(np.r_[off(q, w), off(q, -w)[::-1]], foot, top))
    return s0 + float(L[-1])


def guard(b, path, z, *, h=1.12, post=1.2, gap=.113, inset=(.05, .05), last=True):
    """Black picket rail on a low wall (_a10): a round tube of 6 cm on slim square posts every 1.2 m; between them hang panels of thin uprights in a frame of their own, held by two stubs under the tube.
    inset: from the two ends of the path to the first and the last post; last=False: the last post belongs to the neighbour round the corner."""
    P = np.asarray(path, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; n = max(1, int(round((L[-1] - sum(inset)) / post))); s = np.linspace(inset[0], L[-1] - inset[1], n + 1); Q = np.c_[np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])]; low, top = .075, h - .16
    e0, e1 = (Q[0] - Q[1]) / np.hypot(*(Q[0] - Q[1])) * .05, (Q[-1] - Q[-2]) / np.hypot(*(Q[-1] - Q[-2])) * .05; T = np.c_[np.vstack([Q[0] + e0, Q[1:-1], Q[-1] + (e1 if last else 0)]), np.full(n + 1, z + h - .03)]; b.pipe(T, .03, IRON, n=(6, 0, 0), lod=FINE)
    b.sweep(T[simplify(T[:, :2], .10)], Profile(.028, -.045).to(0, .03).to(-.028, -.045), IRON, lod=(1,), caps=False, tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, 0, 0))
    for i, q in enumerate(Q[:n + last]):
        d = Q[min(i + 1, n)] - Q[max(i - 1, 0)]; r = float(np.degrees(np.arctan2(d[1], d[0])))
        with b.at(q[0], q[1], z, rot=r) as p: p.box(-.021, .021, -.021, .021, -.02, h - .05, IRON, skip="DT", lod=FINE)
    for a, c in zip(Q, Q[1:]):
        d = c - a; r = float(np.degrees(np.arctan2(d[1], d[0]))); l = float(np.hypot(*d)); d = d / l; k = max(2, int(round((l - .12) / gap))); t = .06 + (l - .12) * np.arange(k + 1) / k
        for y in (low, top): b.bar([(*(a + d * .05), z + y), (*(c - d * .05), z + y)], .022, .022, IRON, lod=FINE, caps=False)
        uprights(b, np.c_[a + d * t[:, None], np.full(k + 1, z)], low + .011, top - .011, r); m = t[[k // 3, k - k // 3]]; uprights(b, np.c_[a + d * m[:, None], np.full(2, z)], top + .011, h - .055, r)
    for a, c in (lambda K: zip(K, K[1:]))(Q[simplify(Q, .10)]): b._fence_collide(np.array([*a, z]), np.array([*c, z]), h)


def uprights(b, pts, z0, z1, rot, e=.0095):
    """Pickets with three sides each, one of them alternately on this and on that side of the rail."""
    a = np.radians(rot); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); V, N = [], []
    for s in (1, -1):
        c = np.array([(-e, -e * .7), (e, -e * .7), (0, e)]) * (1, s); c = (c if s > 0 else c[::-1]) @ R; q = pts[(0 if s > 0 else 1)::2]
        for k in range(3): A, B = c[k], c[(k + 1) % 3]; d = (B - A) / np.hypot(*(B - A)); f = np.stack([np.c_[q[:, :2] + v, q[:, 2] + z] for v, z in ((A, z0), (B, z0), (B, z1), (A, z1))], 1); V.append(f); N.append(np.broadcast_to([d[1], -d[0], 0], f.shape))
    V, N = np.concatenate(V).reshape(-1, 3), np.concatenate(N).reshape(-1, 3); i = np.arange(len(V) // 4)[:, None, None] * 4; b.emit(V, (np.array([[0, 1, 2], [0, 2, 3]])[None] + i).reshape(-1, 3), N, V[:, [0, 2]], IRON, lod=FINE)


def smooth(P, step=.8, s=.02):
    """A smooth plan line through traced points (s: how far it may pass beside them), a point every `step` metres."""
    from scipy.interpolate import splprep, splev
    P = np.asarray(P, float); L = float(np.hypot(*np.diff(P, axis=0).T).sum()); k, _ = splprep(P.T, s=len(P) * s * s, k=min(3, len(P) - 1)); return np.array(splev(np.linspace(0, 1, int(np.ceil(L / step)) + 1), k)).T


def cut(P, a, c):
    """The stretch of a plan line between the places nearest to a and c."""
    P = np.asarray(P, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    def where(q):
        d = np.diff(P, axis=0); t = np.clip(((q - P[:-1]) * d).sum(1) / (d * d).sum(1), 0, 1); m = P[:-1] + d * t[:, None]; i = int(np.hypot(*(m - q).T).argmin()); return L[i] + t[i] * (L[i + 1] - L[i]), m[i]
    (s0, p0), (s1, p1) = where(np.asarray(a, float)), where(np.asarray(c, float)); k = (L > s0 + .05) & (L < s1 - .05); return np.vstack([p0, P[k], p1])


def paved(b, ring, height, mat, *, step=3.0, tint=None, drop=0.0, edges=()):
    """Paved ground of a terrace or a ramp that is not level: height(P) gives z at plan points. Also to walk on. drop: depth of the face under the sides that begin at the corners `edges`."""
    from scipy.spatial import Delaunay
    from shapely.geometry import Point, Polygon
    r = np.asarray(ring, float); G = Polygon(r)
    for l, st in ((0, step), (1, step * 4)):
        q = r if l == 0 else np.array(G.simplify(.22).exterior.coords)[:-1]; E = []
        for i in range(len(q)): c = q[(i + 1) % len(q)]; k = max(1, int(np.ceil(np.hypot(*(c - q[i])) / st))); E += [q[i] + (c - q[i]) * j / k for j in range(k)]
        x0, y0, x1, y1 = G.bounds; I = [(x, y) for x in np.arange(x0 + st / 2, x1, st) for y in np.arange(y0 + st / 2, y1, st) if G.buffer(-st * .4).contains(Point(x, y))]; V = np.array(E + I)
        T = Delaunay(V).simplices; T = T[[G.buffer(.02).contains(Point(*V[t].mean(0))) and Polygon(V[t]).area > 1e-3 for t in T]]; a, c, d = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; n = (c - a)[:, 0] * (d - a)[:, 1] - (c - a)[:, 1] * (d - a)[:, 0]; T[n < 0] = T[n < 0][:, ::-1]
        if abs(np.abs(n).sum() / 2 - G.area) > .03 * G.area: print(f"  paved: {np.abs(n).sum() / 2:.1f} of {G.area:.1f} m2 at level {l}")
        z = height(V); e = .3; gx, gy = [(height(V + o) - height(V - o)) / (2 * e) for o in (np.array([e, 0]), np.array([0, e]))]; N = np.c_[-gx, -gy, np.ones(len(V))]; N /= np.linalg.norm(N, axis=1)[:, None]; b.emit(np.c_[V, z], T, N, V, mat, tint, lod=(l,))
        if l == 0: b.collide(np.c_[V, z], T)
    for i in edges:
        a, c = r[i], r[(i + 1) % len(r)]; za, zc = height(np.array([a, c])); b.quad((*a, za - drop), (*c, zc - drop), (*c, zc), (*a, za), mat, lod=FINE, tint=tint)


def outline(ring, d=.02):
    """Plan ring without its needless points, for the far shadow."""
    from shapely.geometry import Polygon
    r = np.array(Polygon(ring).simplify(d).exterior.coords)[:-1]; return r if Polygon(r).exterior.is_ccw else r[::-1]
