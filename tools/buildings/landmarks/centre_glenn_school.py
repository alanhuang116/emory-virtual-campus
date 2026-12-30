"""Church School building of Glenn Memorial (Hentz, Adler & Shutze, 1939). Emory no. 1320, OSM way/51313455.

Frame of the church (centre_glenn_memorial.py): x to the south, y east, z = world height. Two wings along y under hip roofs, their long fronts facing the road (+x) and the
wood (-x); between them the flat-roofed block with its show front on the amphitheatre (-y); two small links with a door at the inner corners.
Roofs from the 2018 lidar; the court front and the south front from two photographs of about 1950 solved on it (poses/glenn-school.json), good to about 5 cm; the east side is a guess."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from kit.classical import spiral
from kit.mesh import unit
import centre_glenn_memorial as G

WL, SU, ST, SL, RM, SV, DW = "stucco_smooth", "stucco_ivory", "step_concrete", "roof_slate", "roof_membrane", "shadow_void", "sign_dark"
WT = 137                                                  # tint of the plaster, as on the church
RN, RS, HW, Y0, Y1, YM = -23.78, 23.70, 5.37, 56.23, 85.57, 70.90          # ridges and half width of the wings, their ends and middle
BX, BC, BF, BR = 15.70, -.04, 63.30, 78.50                # block: half width, middle, front, back
LF, LR = 63.75, 77.30                                     # links: front and back
FL0, FL1, FL2, TOP, PAR = -2.06, 2.04, 5.95, 9.40, 10.79  # floors, top of the walls under the cornice, top of the parapet
YL = (-12.8, -9.7, -6.95, -4.2, 4.2, 6.95, 9.7, 12.8)     # windows of the long fronts, from the middle
YI = (2.41, 5.84)                                         # windows of the short stretches on the court, from the end of the wing
XE = (2.17, 8.57)                                         # two windows of the ends
XB = tuple(s * (3.74 + 2.495 * k) for s in (-1, 1) for k in (range(4, -1, -1) if s < 0 else range(5)))    # five windows either side of the middle

# ---- mouldings, (out, up)
CORN = Profile(-.05, 0).to(.04, 0).to(.04, .05).cyma(.06, .07, True, 1).to(.10, .15).to(.115, .29).to(.44, .29).to(.44, .40).cyma(.14, .11, n=2).to(.60, .525).to(.60, .55).to(-.05, .565)
BAND = Profile(0, 0).to(.04, .0).to(.04, .28).to(0, .30)
LEDGE = Profile(0, 0).to(.03, .015).to(.03, .045).to(0, .07)
TRIM = (Profile(.095, 0).to(.095, .03).to(.075, .045).to(0, .045), "paint_white")
PLAIN = (Profile(.095, 0).to(.095, .04).to(0, .04), "paint_white")


def grid(p, X, Z, xs, zs, y, m, t=.034):
    """Glazing bars as flat strips for the middle stage, a little wider than they are, so that the panes do not vanish at 60 m."""
    for x in xs: p.quad((x - t / 2, y, Z[0]), (x + t / 2, y, Z[0]), (x + t / 2, y, Z[1]), (x - t / 2, y, Z[1]), m, lod=(1,))
    for z in zs: p.quad((X[0], y - .002, z - t / 2), (X[1], y - .002, z - t / 2), (X[1], y - .002, z + t / 2), (X[0], y - .002, z + t / 2), m, lod=(1,))


class Panes(Sash):
    """Double-hung sash that keeps its bars in the middle stage."""
    def inset(self, w, h, c): return self.stile
    def rails(self, z0, z1): return []
    def strips(self, p, x0, x1, z0, z1, y, m):
        zm = (z0 + z1) / 2; grid(p, (x0, x1), (z0, z1), np.linspace(x0, x1, self.cols + 1)[1:-1], [z0 + (zm - z0) * j / self.bottom for j in range(1, self.bottom)] + [zm + (z1 - zm) * j / self.top for j in range(1, self.top)], y - .012, m); grid(p, (x0, x1), (z0, z1), [], [zm], y - .014, m, .06)
    def coarse(self, p, x0, x1, z0, z1, y, c): super().coarse(p, x0, x1, z0, z1, y, c); self.strips(p, x0, x1, z0, z1, y, c.mat)


def flat(cols=4, lintel=True, h=2.27, top=3, bottom=3, trim=TRIM):
    lt = dict(h=.29, ext=.05, out=.022, mat=SU, splay=.17) if lintel else dict(h=.05, ext=.05, out=.05, mat=SU)
    return Window(1.16, h, Panes(cols, top, bottom), frame=.065, depth=.11, sill=dict(h=.13, out=.075, ext=.12, mat=SU), lintel=lt, surround=trim)


def arched(h, top, bottom, sill=True):
    g = Panes(4, top, bottom); bars = lambda p: g.strips(p, -.505, .505, .08, h - .12, .12, "paint_white")
    return Window(1.16, h, g, shape="segment", rise=.19, frame=.075, depth=.12, segs=(8, 4, 3), extra=bars, sill=dict(h=.12, out=.075, ext=.12, mat=SU) if sill else None,
                  surround=(Profile(.12, 0).to(.12, .05).to(.09, .065).to(.05, .04).to(0, .04), SU))


def modillions(p, a, c, top, n=None, step=.405, lod=FINE, out=.115):
    """Blocks under the corona along a wall from plan point a to c, facing its right side."""
    a, c = np.asarray(a, float), np.asarray(c, float); L = np.hypot(*(c - a)); t = (c - a) / L; k = n or max(2, int(round(L / step))); rot = np.degrees(np.arctan2(t[1], t[0]))
    for i in range(k + 1):
        q = a + t * (L * i / k)
        with p.at(*q, 0, rot=rot) as m: m.box(-.08, .08, -.40, -out, top - .125, top, SU, skip="BT", lod=lod, bevel=0)


def cornice(b, ring, name, sides, z=TOP, corners=True):
    """Bracketed cornice round a closed plan ring (counter-clockwise); modillions on the listed sides."""
    b.sweep(ring, CORN, SU, z=z, closed=True, bevel=0); n = len(ring)
    for i in sides:
        a, c = np.array(ring[i], float), np.array(ring[(i + 1) % n], float); L = np.hypot(*(c - a))
        if L < .5: continue
        t = (c - a) / L; modillions(b, a - t * .27, c + t * .27, z + .285)


def chimney(b, x, y, open_=False):
    """Plastered stack with a sunk panel of a long round-ended field on every side and a moulded cap; its top is a rim 0.65 m wide round a sunk cover, one of them is open (aerial photograph of 2025)."""
    with b.at(x, y, 0) as p:
        w = .95; p.box(-w, w, -w, w, 12.4, 16.70, WL, skip="TD", tint=WT); p.collide_box(-w, w, -w, w, 12.4, 17.2)
        cap = lambda: Profile(0, 16.62).to(.03, 16.62).to(.03, 16.70).cyma(.09, .10, True, 1).to(.12, 16.83).to(.12, 16.97).cyma(.09, .13, n=1).to(.23, 17.13).to(.23, 17.20); ring = [(-w, -w), (w, -w), (w, w), (-w, w)]; q = .53
        p.sweep(ring, cap().to(-w, 17.20), SU, closed=True, tint=90, lod=FAR); p.sweep(ring, cap().to(q - w, 17.20).to(q - w, 16.6 if open_ else 16.92), SU, closed=True, tint=90, lod=MID); p.quad((-q, -q, z := 16.62 if open_ else 16.94), (q, -q, z), (q, q, z), (-q, q, z), "shadow_void" if open_ else RM, lod=MID)
        for k in range(4):
            with p.at(rot=90 * k) as q:
                with q.at(0, -w, 0) as r:                                             # frame of the panel, and the raised field in it
                    r.frame(-.66, .66, 14.25, 16.32, .02, -.022, .0, WL, lod=FINE)
                    t = np.linspace(0, np.pi, 7); f = np.r_[np.c_[.44 * np.cos(np.pi + t), 14.88 + .40 * np.sin(np.pi + t)], [(.44, 15.72)], np.c_[.44 * np.cos(t), 15.76 + .40 * np.sin(t)], [(-.44, 15.72)]]
                    r.plate(f, .028, WL, lod=FINE, bevel=0, tint=WT)


def far_quoins(b, ring):
    """The long blocks of the corners as they are drawn from 30 m on: flat pieces a little before the wall."""
    n = len(ring)
    for i in range(n):
        a, c, e = (np.array(ring[k % n], float) for k in (i - 1, i, i + 1)); t0, t1 = unit(c - a), unit(e - c); o0, o1 = np.array([t0[1], -t0[0]]) * .03, np.array([t1[1], -t1[0]]) * .03; k = c + o0 + o1
        for z in (*(2.18 + .5784 * j for j in range(6)), *(5.95 + .575 * j for j in range(6))):
            p0, p1 = c - t0 * .60 + o0, c + t1 * .60 + o1; b.quad((*p0, z), (*k, z), (*k, z + .289), (*p0, z + .289), SU, lod=(1,)); b.quad((*k, z), (*p1, z), (*p1, z + .289), (*k, z + .289), SU, lod=(1,))


def ionic(p, r, h):
    """Smooth column with an attic base and an Ionic capital, foot in the origin."""
    p.revolve(Profile(r * 1.34, 0).to(r * 1.34, .02).torus(r * .30, r * .12, 2).to(r * 1.18, r * .42).to(r * 1.14, r * .58).torus(r * .18, r * .07, 2).to(r * 1.04, r * .80), SU, n=(14, 0, 0), caps=False)
    zc = h - r * .92; p.revolve(Profile(r, r * .72).to(r * .97, h * .45).to(r * .84, zc + r * .10), SU, n=(14, 8, 5), caps=False); p.revolve(Profile(r * .84, zc).torus(r * .10, r * .05, 1).to(r * .86, zc + r * .14).ovolo(r * .28, r * .28, 2).to(r * .5, zc + r * .44), SU, n=(14, 0, 0), caps=False, lod=FINE)
    a = r * 1.18; p.box(-a, a, -a, a, h - r * .20, h, SU, skip="T", lod=(0, 1)); p.box(-r * .98, r * .98, -r * .96, r * .96, zc + r * .36, h - r * .20, SU, skip="TB", lod=FINE, bevel=0); rv = r * .50
    for s in (-1, 1):
        x, z = s * r * .98, h - r * .20 - rv * .98
        for f in (0, 180):
            with p.at(0, 0, 0, rot=f) as q:
                xx = x if f == 0 else -x; q.disc(xx, 0, z, rv, r * 1.02, SU, n=14, lod=FINE)
                if f: continue                                                       # these face the wall
                q.disc(xx, -r * 1.02, z, rv * .17, r * .08, SU, n=6)
                w = spiral(rv * .88, 1.9, 20, .2, 90, ccw=(xx < 0)); d = unit(np.gradient(w, axis=0)); m = np.c_[d[:, 1], -d[:, 0]] * (rv * .10 * np.linspace(1, .5, 20))[:, None]; y = np.full(20, -r * 1.02 - .008); A, B = w + m, w - m
                q.grid(np.stack([np.c_[xx + A[:, 0], y, z + A[:, 1]], np.c_[xx + B[:, 0], y, z + B[:, 1]]], 1), SU, tint=70, lod=FINE)
        p.box(x - rv, x + rv, -r * 1.02, r * 1.02, z - rv, z + rv, SU, skip="T", lod=(1,))


def wing(b, xm, s):
    """One wing: s = -1 the north one, +1 the south one (its long front faces s)."""
    x0, x1 = xm - HW, xm + HW; name = "north wing" if s < 0 else "south wing"; ring = [(x0, Y0), (x1, Y0), (x1, Y1), (x0, Y1)]
    w = b.walls(ring, z1=TOP + .1, mat=WL, tint=WT, name=name, thrift=True); W, R, E, L = w[0], w[1], w[2], w[3]; out, inn = (L, R) if s < 0 else (R, L)
    up = lambda f, y: (y - Y0) if f is R else (Y1 - y)
    # long front: nine bays, the middle one with the doorway on the south side
    tr = PLAIN if s < 0 else TRIM; five = flat(5, trim=tr); four = flat(4); low = flat(4, lintel=False, h=2.40, trim=tr)
    for d in YL:
        u = up(out, YM + d); out.put(five, u, 6.77, use="classroom"); out.put(five, u, 2.73, use="classroom")
        if s < 0: out.put(low, u, -1.32, use="classroom", floor=FL0)
    if s < 0:
        u = up(out, YM); out.put(five, u, 6.77, use="hall"); out.put(five, u, 2.73, use="hall"); out.put(low, u, -1.32, use="hall", floor=FL0)
    # short stretches on the court and behind the links, the ends
    for y in [Y0 + v for v in YI] + [Y1 - v for v in YI]:
        u = up(inn, y); inn.put(four, u, 6.77, use="classroom"); inn.put(four, u, 2.73, use="classroom"); inn.put(low, u, -1.32, use="classroom", floor=FL0)
    for f in (W, E):
        for v in XE:
            f.put(four, v, 6.77, use="classroom"); f.put(four, v, 2.73, use="classroom"); x, y = f.point(v)[:2]
            if b.ground(x, y + (-1 if f is W else 1)) < -1.85: f.put(low, v, -1.32, use="classroom", floor=FL0)
    w.band(5.65, BAND, SU); w.band(2.08, LEDGE, WL, tint=WT, lod=MID); w.quoins(2.18, 5.65, SU, h=.2892, long=.60, short=.30, out=.032, lod=FINE); w.quoins(5.95, TOP, SU, h=.2875, long=.60, short=.30, out=.032, lod=FINE); far_quoins(b, ring)
    # cornice; it steps forward over the middle window of the south front
    r = [(x0, Y0), (x1, Y0), (x1, Y1), (x0, Y1)]
    if s > 0: r = [(x0, Y0), (x1, Y0), (x1, YM - 1.62), (x1 + .15, YM - 1.62), (x1 + .15, YM + 1.62), (x1, YM + 1.62), (x1, Y1), (x0, Y1)]
    cornice(b, r, name, range(len(r)))
    k = .235; roof = b.roof([(x0 - k, Y0 - k), (x1 + k, Y0 - k), (x1 + k, Y1 + k), (x0 - k, Y1 + k)], z=9.90, pitch=36.9, mat=SL, tiles=False, name=name)
    for y in (63.9, 78.0): chimney(b, xm, y, s > 0 and y > 70)
    for f, vs in ((out, (.75, 28.6) if s < 0 else ()), (E, (HW,))):                                     # downpipes at the ends of the long front
        for v in vs:
            with f.on(v, 0) as p: x, y = f.point(v)[:2]; p.downpipe(float(b.ground(x + s * .4, y)) + .05, TOP + .02, mat="paint_white", r=.045, off=.10, shoe=True)
    return w


def doorway(b, f):
    """South doorway: two Ionic columns before rusticated jambs, curved pediment with a shell and swags, five steps, and the framed window over it between two niches."""
    u = YM - Y0; z = FL1
    d = Door(1.62, 4.98 - z, leaves=2, leaf=Leaf("pppp", (.13, .42, .55), stile=.11, handle="knob", hmat="bronze_ochre"), transom=.0, mat=DW, frame=.06, depth=.42, reveal="paint_white", use="lobby", reader=False)
    f.put(d, u, z, floor=FL1); f.put(flat(5, lintel=False), u, 6.77, use="hall")
    for s in (-1, 1): f.put(Niche(.90, 1.98, reveal=WL, sill=dict(h=.10, out=.05, ext=.06, mat=SU)), u + s * 2.08, 6.74)
    with f.on(u, 0) as p:
        for s in (-1, 1):
            for k in range(7):                                                       # blocks of the jambs, every other one long
                a, c = sorted((s * .82, s * (1.30 if k % 2 else 1.62))); z0 = z + .24 + k * .385; p.box(a, c, -.055 if k % 2 else -.085, 0, z0, z0 + .37, SU, skip="BD", lod=MID)
            with p.at(s * 1.20, -.42, z) as q:
                q.box(-.30, .30, -.30, .30, 0, .16, SU, skip="D"); q.collide_box(-.25, .25, -.25, .25, 0, 3.3)
                with q.at(0, 0, .16) as r: ionic(r, .225, 5.03 - z)
            with p.at(s * 1.20, 0, z + .16) as q: q.pilaster(.44, 5.03 - z, .10, SU, lod=MID)
        # flat arch over the opening, entablature on the columns
        with p.at(0, 0, 5.02) as q:
            for k in range(-3, 4): e = lambda t, g: t * (.222 + g * .012); q.plate([(e(k - .47, 0) , 0), (e(k + .47, 0), 0), (e(k + .47, 3), .26), (e(k - .47, 3), .26)], .03, SU, lod=FINE, bevel=0)
        e = [(-1.50, 0), (-1.50, -.70), (1.50, -.70), (1.50, 0)]; p.sweep(e, Profile(-.1, 5.19).to(0, 5.19).to(0, 5.28).to(.02, 5.285).to(.02, 5.40).cyma(.04, .05, True, 1).to(.07, 5.47).to(-.1, 5.48), SU)
        p.box(-1.48, 1.48, -.68, 0, 5.18, 5.62, SU, skip="B")
        # curved pediment: level ends, a segment between them
        R, c = 1.80, 4.80; a = np.linspace(38, 142, 13); arc = [(R * np.cos(np.radians(t)), c + R * np.sin(np.radians(t))) for t in a]; line = [(1.86, arc[0][1])] + arc + [(-1.86, arc[-1][1])]
        prof = Profile(0, .0).to(0, .45).to(.05, .48).to(.07, .72).to(.12, .72).cyma(.09, .09, n=2).to(.23, .82).to(.23, 0); p.surround(line, prof, SU, lod=FINE); p.surround(line[:1] + arc[::3] + line[-1:], prof, SU, lod=COARSE)
        p.plate([(-1.46, 5.60), (1.46, 5.60)] + [(x * .985, q - .02) for x, q in arc], .30, SU, lod=ALL, bevel=0)
        with p.at(0, -.30, 5.72) as q:                                                # shell and two swags
            for t in np.linspace(15, 165, 9): q.box(-.035, .035, -.06, 0, .06, .40, SU, skip="BD", lod=FINE, bevel=0) if False else q.mbar(.05 * np.cos(np.radians(t)), .05, .36 * np.cos(np.radians(t)), .05 + .36 * np.sin(np.radians(t)), .055, -.06, 0, SU, lod=FINE)
            for s in (-1, 1):
                t = np.linspace(0, 1, 9); P = np.c_[s * (.36 + .72 * t), np.full(9, -.05), .26 - .30 * np.sin(np.pi * t) * .55 - .20 * t]; q.pipe(P, .05, SU, n=(6, 0, 0), lod=FINE)
        # frame of the upper window: moulded, with a scroll at each foot
        p.surround([(.70, 6.72), (.70, 9.18), (-.70, 9.18), (-.70, 6.72)], Profile(0, 0).to(0, .06).to(.10, .075).to(.10, .11).to(.20, .12).to(.20, .16).to(.26, .16).to(.26, 0), SU)
        for s in (-1, 1):
            k = [(0, 6.72), (0, 9.35), (.13, 9.35), (.13, 7.55), (.17, 7.20), (.26, 7.02), (.33, 6.90), (.30, 6.74), (.20, 6.70)]; q = [(s * (.96 + x), v) for x, v in k]; p.plate(q if s < 0 else q[::-1], .15, SU, lod=MID, bevel=0)
            with p.at(s * 1.17, -.15, 6.87) as r: r.disc(0, 0, 0, .13, .035, SU, n=12); r.disc(0, -.035, 0, .05, .03, SU, n=8)
        p.box(-1.36, 1.36, -.20, 0, 6.60, 6.70, SU, skip="B")
        # doorstep under the columns: the ground lies level with the sill today, falling away to the left
        p.box(-1.74, 1.74, -1.02, 0, .60, z, ST, skip="BD", collide=True)
        for s in (-1, 1):
            with p.at(s * 1.98, 0, z + 2.35, lod=FINE) as q: q.wall_lantern(w=.15, h=.42, out=.24, mat="bronze_dark")
            p.box(s * 1.98 - .09, s * 1.98 + .09, -.33, -.15, z + 2.03, z + 2.35, "lamp_glow", skip="DB", lod=(1,), bevel=0)


def link(b, s):
    """Link between a wing and the block: arched door, window and medallion under a small slate roof."""
    xa, xc = (RN + HW, BC - BX) if s < 0 else (BC + BX, RS - HW); xm = xa + 1.50 if s < 0 else xc - 1.50; g = float(b.ground(xm, LF - .6))
    w = b.walls([(xa, LF), (xc, LF)], z1=7.95, mat=WL, tint=WT, closed=False, name="link front", shadow=False, below=1.2); f = w[0]; u = xm - xa
    n = f.recess(Void(1.62, 2.88, shape="segment", rise=.26, depth=.55, passage=False), u, FL0, mat=WL); c = n.L / 2
    n.put(Door(1.36, 2.30, leaves=2, leaf=Leaf("pp", (.42,), stile=.11, handle="knob", hmat="bronze_ochre"), transom=.36, transom_cols=4, mat=DW, frame=.06, use="hall", reader=True), c, FL0, floor=FL0)
    f.put(arched(2.74, 4, 3), u, 2.72, use="hall")
    with f.on(u, 0) as p:
        for k, l in ((16, FINE), (8, (1,))): p.surround([(np.cos(t) * .42, 7.0 + np.sin(t) * .42) for t in np.arange(k) * 2 * np.pi / k], Profile(.10, 0).to(.10, .06).to(.03, .08).to(0, .03).to(0, 0) if k > 8 else Profile(.10, .05).to(0, .05), SU, closed=True, lod=l)
        p.disc(0, 0, 7.0, .42, .02, "stucco_tan", n=16)
        with p.at(.0, 0, .98, lod=FINE) as q: q.wall_lantern(w=.15, h=.42, out=.24, mat="bronze_dark")
        p.box(-.09, .09, -.33, -.15, .66, .98, "lamp_glow", skip="DB", lod=(1,), bevel=0)
        n_ = next((k for k in range(16) if FL0 - .16 * k <= float(b.ground(*f.point(u, 1.55 + .31 * k)[:2])) + .10), 16)
        with p.at(0, 0, FL0) as q:
            if n_: q.steps(xc - xa - .10, n_, .16, .31, ST, landing=1.55)
            else: q.box(-1.2, 1.2, -1.6, 0, -.35, 0, ST, skip="BD", collide=True)
    # back
    k = b.walls([(xc, LR), (xa, LR)], z1=7.95, mat=WL, tint=WT, closed=False, name="link back", shadow=False)[0]; v = k.L - u
    k.put(flat(4), v, 2.73, use="hall"); k.put(Door(1.0, 2.2, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="service", step=.0), v, float(b.ground(xm, LR + .5)) + .03, floor=FL0)
    for y, o, a, e in ((LF, -1, (xa, LF), (xc, LF)), (LR, 1, (xc, LR), (xa, LR))): b.sweep([a, e], Profile(-.05, 7.90).to(.03, 7.90).to(.03, 7.95).cyma(.06, .07, True, 1).to(.24, 8.04).to(.24, 8.12).cyma(.08, .07, n=1).to(.33, 8.21).to(-.05, 8.22), SU, caps=False)
    # roof: a gutter, a slope of 45 degrees and a nearly flat part up to the ridge at y 70.52, all from the lidar
    T = (0, .45, 1.80, 7.075); z = lambda t: np.interp(t, T, (8.20, 8.24, 9.62, 10.70)); X0, X1 = (xa - 1.35, xc + .02) if s < 0 else (xa - .02, xc + 1.35); ya = LF - .30; yb = LR + .30
    for lo, hi in zip(T[:-1], T[1:]):
        m = SL if hi < 2 else RM; b.quad((X0, ya + lo, z(lo)), (X1, ya + lo, z(lo)), (X1, ya + hi, z(hi)), (X0, ya + hi, z(hi)), m); b.quad((X1, yb - lo, z(lo)), (X0, yb - lo, z(lo)), (X0, yb - hi, z(hi)), (X1, yb - hi, z(hi)), m)


def aedicule(b, f, u):
    """Middle of the court front: niche with an urn between two columns, over it a window under a curved pediment on consoles, and an arched window; drafted plaster at the sides."""
    zf = -2.42
    with f.on(u, 0) as p:
        for s in (-1, 1):                                                            # drafted plaster between the pilasters
            for k in range(24): a, c = sorted((s * 1.20, s * 2.02)); p.box(a, c, -.022, 0, 2.24 + k * .2985, 2.24 + (k + 1) * .2985 - .022, WL, skip="B", tint=WT, lod=FINE, bevel=0)
        # columns, their entablature blocks, cornice
        for s in (-1, 1):
            with p.at(s * 1.24, -.42, zf) as q:
                q.box(-.32, .32, -.32, .32, 0, .16, SU, skip="D"); q.collide_box(-.25, .25, -.25, .25, 0, 3.4)
                with q.at(0, 0, .16) as r: ionic(r, .225, .96 - zf - .16)
            with p.at(s * 1.24, 0, 0) as q:
                q.sweep([(-.27, 0), (-.27, -.69), (.27, -.69), (.27, 0)], Profile(-.1, .96).to(0, .96).to(0, 1.06).to(.02, 1.07).to(.02, 1.17).cyma(.03, .04, True, 1).to(.06, 1.22).to(-.02, 1.24).to(-.02, 1.38).to(-.1, 1.38), SU); q.box(-.25, .25, -.67, 0, .955, 1.42, SU, skip="BT", lod=ALL, bevel=0)
        p.sweep([(-1.51, 0), (-1.51, -.69), (-.97, -.69), (-.97, -.24), (.97, -.24), (.97, -.69), (1.51, -.69), (1.51, 0)], Profile(-.3, 1.38).to(.02, 1.38).cyma(.05, .06, True, 1).to(.09, 1.45).to(.20, 1.46).to(.20, 1.55).cyma(.07, .08, n=1).to(.29, 1.64).to(-.3, 1.66), SU)
        p.box(-1.05, 1.05, -.24, 0, .95, 1.42, SU, skip="BT", bevel=0); p.box(-1.20, 1.20, -.10, 0, 1.66, 2.08, SU, skip="B")
        with p.at(0, -.24, 0) as q: q.keystone(.34, .46, .82, 1.42, .06, .20, SU)
        # window with pediment
        p.surround([(.60, 2.86), (.60, 5.22), *[(np.sin(t) * 1.02, 4.62 + np.cos(t) * 1.0) for t in np.linspace(.62, -.62, 9)], (-.60, 5.22), (-.60, 2.86)][:1] + [(.60, 5.22)] + [(x, 5.22 + .19 * (1 - (x / .60) ** 2)) for x in np.linspace(.5, -.5, 7)] + [(-.60, 5.22), (-.60, 2.86)], Profile(0, 0).to(0, .05).to(.12, .06).to(.12, .10).to(.24, .11).to(.24, .15).to(.31, .15).to(.31, 0), SU)
        for s in (-1, 1):
            with p.at(s * 1.06, 0, 5.72) as q: q.bracket(.20, .30, .72, SU, kind="console")
        a = np.radians(np.linspace(53, 127, 11)); Rp, cp = 1.92, 4.36; arc = [(Rp * np.cos(t), cp + Rp * np.sin(t) - .05) for t in a]; line = [(1.42, arc[0][1])] + arc + [(-1.42, arc[-1][1])]
        prof = Profile(0, 0).to(0, .20).to(.04, .22).to(.06, .36).to(.11, .36).cyma(.07, .07, n=2).to(.19, .44).to(.19, 0); p.surround(line, prof, SU, lod=FINE); p.surround(line[:1] + [arc[k] for k in (0, 3, 5, 7, 10)] + line[-1:], prof, SU, lod=COARSE)
        p.plate([(-1.16, 5.52), (1.16, 5.52)] + [(x, q - .01) for x, q in arc], .19, SU, lod=MID, bevel=0)
        for s in (-1, 1): p.box(s * .92 - .13, s * .92 + .13, -.20, 0, 2.28, 2.62, SU, skip="B", lod=MID)
        p.box(-1.12, 1.12, -.22, 0, 2.62, 2.74, SU, skip="B"); p.box(-1.12, 1.12, -.05, 0, 2.12, 2.62, SU, skip="BT", lod=MID, bevel=0)
        t = np.linspace(-1, 1, 11); p.pipe(np.c_[t * .74, np.full(11, -.10), 2.52 - .22 * (1 - t ** 2)], .055, SU, n=(6, 0, 0), lod=FINE)
        # upper window
        p.surround([(.60, 6.80), (.60, 8.83)] + [(x, 8.83 + .19 * (1 - (x / .60) ** 2)) for x in np.linspace(.5, -.5, 7)] + [(-.60, 8.83), (-.60, 6.80)], Profile(0, 0).to(0, .05).to(.11, .06).to(.11, .10).to(.24, .11).to(.24, .15).to(.31, .15).to(.31, 0), SU)
        for s in (-1, 1): a, c = sorted((s * .90, s * 1.02)); p.box(a, c, -.13, 0, 8.45, 9.02, SU, skip="B", lod=MID)
        p.box(-1.05, 1.05, -.20, 0, 6.66, 6.77, SU, skip="B"); p.box(-.92, .92, -.07, 0, 6.22, 6.66, SU, skip="BD", lod=MID, bevel=0)
        # platform before the niche, one step above the lawn
        p.box(-2.10, 2.10, -1.75, 0, -3.3, zf, ST, skip="BD", collide=True)


def urn(p):
    """Tall stone urn on a pedestal, in the niche."""
    p.box(-.62, .62, -.42, .30, 0, .33, SU, skip="D"); p.box(-.45, .45, -.36, .28, .33, 1.52, SU, skip="D"); p.sweep([(-.45, .28), (-.45, -.36), (.45, -.36), (.45, .28)], Profile(0, 1.30).to(.05, 1.34).to(.05, 1.40).cyma(.05, .06, n=1).to(.11, 1.50).to(-.40, 1.52), SU)
    p.revolve(Profile(.40, 1.52).to(.34, 1.62).cavetto(-.18, .20, 3).to(.42, 1.86).to(.42, 1.93).to(.16, 2.02).to(.10, 2.12).to(.12, 2.18).ovolo(.16, .16, 3).to(.23, 2.55).to(.27, 2.62).to(.12, 2.70).to(.05, 2.86), SU, n=(14, 5, 0))


def crest(b, f, u):
    """Arched tablet between two pairs of scrolls on the parapet."""
    with f.on(u, PAR - .02, -.02) as p:
        t = np.linspace(-1, 1, 11); arch = lambda w, h, r: [(w * k, h + r * (1 - k * k)) for k in t[::-1]]
        p.extrude([(-.92, 0), (.92, 0), (.92, .34), (-.92, .34)], 0, .10, SU, lod=ALL); p.box(-.92, .92, 0, .34, .10, 1.02, SU, skip="TD", bevel=0)
        p.slab([(0, 1.0), (.34, 1.0), (.34, 1.05), (0, 1.05)], -.92, .92, SU)
        r = [(-.92, .98), (.92, .98)] + arch(.92, 1.0, .30)
        p.poly([(x, 0, z) for x, z in r], SU); p.poly([(x, .34, z) for x, z in r[::-1]], SU)
        p.surround([(.92, .12)] + arch(.92, 1.0, .30) + [(-.92, .12)], Profile(-.10, 0).to(-.10, .05).to(-.04, .09).to(.06, .10).to(.06, -.36).to(0, -.36), SU, lod=ALL)
        for s in (-1, 1):
            ring = [(s * x, z) for x, z in ((.98, 1.00), (1.08, 1.02), (1.10, .82), (1.05, .62), (1.12, .38), (1.32, .18), (1.62, .12), (1.86, .24), (1.95, .46), (2.12, .64), (2.36, .68), (2.60, .56), (2.76, .32), (2.78, .02),
                                            (2.52, .02), (2.48, .34), (2.32, .44), (2.18, .38), (2.10, .16), (1.86, .02), (1.30, .02), (.94, .12))]; ring = ring if s < 0 else ring[::-1]
            with p.at(0, .30, 0) as r_: r_.plate(ring, .27, SU, lod=ALL, bevel=0)
            with p.at(0, .30, 0, rot=0) as r_: r_.poly([(x, 0, z) for x, z in ring[::-1]], SU)
            for x, z, k in ((1.02, .88, .13), (2.30, .22, .22)): p.disc(s * x, .03, z, k, .045, SU, n=12, lod=FINE); p.disc(s * x, -.015, z, k * .45, .035, SU, n=8); p.poly([(s * x + np.cos(q) * k, -.015, z + np.sin(q) * k) for q in np.arange(6) * np.pi / 3], SU, lod=(1,))


def block(b):
    x0, x1 = BC - BX, BC + BX; w = b.walls([(x0, BF), (x1, BF)], z1=PAR - .06, mat=WL, tint=WT, closed=False, name="block front"); w2 = b.walls([(x1, BF), (x1, BR), (x0, BR), (x0, BF)], z1=PAR - .06, mat=WL, tint=WT, closed=False, name="block", thrift=True); f, R = w[0], w2[1]; c = BX; hi, mid, low = flat(4, lintel=False), arched(2.70, 4, 3), arched(2.96, 4, 4)
    for x in XB:
        f.put(hi, c + x, 6.77, use="classroom"); f.put(mid, c + x, 2.74, use="classroom"); f.put(low, c + x, -2.18, use="hall", floor=-2.62)
    [f.put(Window(1.0, h, Panes(4, n, 3), shape="segment", rise=.19, frame=.06, depth=.16, segs=(8, 4, 3), extra=lambda p, h=h, n=n: Panes(4, n, 3).strips(p, -.44, .44, .065, h - .11, .16, "paint_white")), c, v, use="hall") for h, n, v in ((2.24, 3, 6.78), (2.60, 4, 2.76))]
    f.put(Niche(1.24, 3.27), c, -2.40)
    with f.on(c, -2.46, .16) as p: urn(p)
    # pilasters: four of them, each on a panelled pier and a pedestal
    G.CN = SU; cap = G.flat_capital()
    for u, side in ((.42, -1), (c - 2.43, 0), (c + 2.43, 0), (2 * BX - .42, 1)):                       # side: the pier turns the corner of the block there
        path = lambda o, out: [(-.42 - out, .47), (-.42 - out, -out), (.40 + o, -out), (.40 + o, 0)] if side < 0 else [(-.40 - o, 0), (-.40 - o, -out), (.42 + out, -out), (.42 + out, .47)] if side else [(-.40 - o, 0), (-.40 - o, -out), (.40 + o, -out), (.40 + o, 0)]
        with f.on(u, 0) as p:
            for o, out, z0, z1, l in ((0, .14, 2.10, TOP + .02, MID), (.06, .17, -1.62, 2.12, MID), (.20, .27, -3.75, -1.62, ALL)):
                q = path(o, out); xa, xc = q[0][0], q[-1][0]; p.box(xa, xc, -out, .47 if side else 0, z0, z1, WL, skip="TBD", tint=WT, lod=l, bevel=0)
            p.collide_box(xa, xc, -.27, 0, -3.75, -1.62)
            p.put(cap, 0, .0, 8.72); p.frame(-.34, .34, -1.40, 1.88, .02, -.19, -.17, WL, lod=FINE)
            p.sweep(path(0, .14), Profile(0, 8.74).to(.02, 8.74).to(.02, 8.90).cyma(.04, .05, True, 1).to(.07, 9.0).to(0, 9.02), SU, lod=MID); p.sweep(path(0, .14), Profile(0, 2.10).to(.06, 2.10).to(.06, 2.18).torus(.05, .02, 1).to(0, 2.27), SU, lod=MID)
            p.sweep(path(.20, .27), Profile(0, -1.70).to(.04, -1.68).to(.04, -1.62).to(-.12, -1.54), SU, lod=MID)
            p.box(-.44, .44, -.10, 0, 9.98, PAR - .06, WL, skip="BTD", tint=WT, lod=MID); p.box(-.49, .49, -.15, 0, PAR - .06, PAR + .046, SU, skip="B", lod=MID, bevel=0)
    aedicule(b, f, c); crest(b, f, c)
    # base course, ledge, cornice, coping
    f.pier(1.30, c - 3.10, -3.75, -2.32, .05, tint=WT, mat=SU); f.pier(c + 3.10, 2 * BX - 1.30, -3.75, -2.32, .05, tint=WT, mat=SU)
    w.band(2.08, LEDGE, WL, tint=WT, lod=MID); w2.band(2.08, LEDGE, WL, tint=WT, lod=MID); ring = [(x0, BF), (c + x0 - 2.93, BF), (c + x0 - 2.93, BF - .14), (c + x0 + 2.93, BF - .14), (c + x0 + 2.93, BF), (x1, BF), (x1, BR), (x0, BR)]
    cornice(b, ring, "block", (0, 2, 4, 6))
    # back: rows of plain sashes over a service level
    for k, x in enumerate(np.linspace(-13.6, 13.6, 11)):
        u = BX - x; R.put(flat(4, trim=PLAIN), u, 6.77, use="classroom"); R.put(flat(4, trim=PLAIN), u, 2.73, use="classroom")
        if k == 6: R.put(Door(1.7, 2.25, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service"), u, float(b.ground(BC + x, BR + .5)) + .03, floor=FL0)
        else: R.put(flat(4, lintel=False, h=2.0, trim=PLAIN), u, -1.05, use="classroom", floor=FL0)
    # roof with parapet; on it a low shed whose lid falls to the back, clad in white membrane (lidar: 1.42 m at y 72.4, 0.75 m at y 75.6)
    b.flat_roof([(x0, BF), (x1, BF), (x1, BR), (x0, BR)], 9.88, RM, parapet=PAR - .06 - 9.88, thick=.30, wall_mat=WL, coping=P.coping(.05, .11), coping_mat=SU)
    with b.at(-8.45, 73.97, 9.88, tint=10) as p:
        a, d, h, k = 2.12, 1.60, 1.36, .69; e = .05; m = "roof_tpo"; p.quad((-a, -d, 0), (a, -d, 0), (a, -d, h), (-a, -d, h), m); p.quad((a, d, 0), (-a, d, 0), (-a, d, k), (a, d, k), m)
        p.quad((a, -d, 0), (a, d, 0), (a, d, k), (a, -d, h), m); p.quad((-a, d, 0), (-a, -d, 0), (-a, -d, h), (-a, d, k), m); q = np.array([(-a - e, -d - e), (a + e, -d - e), (a + e, d + e), (-a - e, d + e)]); z = lambda y: h + .06 - (y + d) * (h - k) / (2 * d)
        p.poly([(x, y, z(y)) for x, y in q], m)
        for (x, y), (u, v) in zip(q, np.roll(q, -1, 0)): p.quad((x, y, z(y) - .11), (u, v, z(v) - .11), (u, v, z(v)), (x, y, z(y)), "aluminium", lod=MID)
    return w


def build():
    b = Building("glenn-school", "Glenn Church School Building", osm=["way/51313455"], origin=(14.0, -236.2), angle=-78.22, floors=(FL0, FL1, FL2)); b.thrift = "far"
    n, s = wing(b, RN, -1), wing(b, RS, 1); block(b); link(b, -1); link(b, 1); doorway(b, s[1])
    b.foot_ok(4, "windows of the court front reach down to the planting, photograph em_3483j9kdtz", x=0, y=BF, r=18)
    for x in (-16.9, 16.8): b.foot_ok(12, "doors at the inner corners of the court, photograph em_3483j9kdtz; the map has no path to them", x=x, y=64, r=3)
    b.foot_ok(7, "the door stands .55 m back in its arch over the landing; the wall itself goes down to -5.2", x=-17.0, y=LF, r=1.6)
    b.foot_ok(8, "plaster runs down to the ground, only a thin ledge at 2.1 m, both photographs")
    b.note("Glenn Church School building: court front and south front after photographs of about 1950, assumed to be unchanged; colours after the church"); b.note("East and north side of the Church School building, its service doors, down pipes and lamps: no photograph, they continue the rhythm of the other sides")
    b.note("Roof of the Church School building: shed, machine and ducts by the lidar of 2018 and the aerial photographs of 2024 and 2025; what the shed covers is not known"); return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 1800), check="--check" in sys.argv)
