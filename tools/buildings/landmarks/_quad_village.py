"""Parts shared by the shops of Emory Village: shop fronts, cream terra cotta gables of the 1920s with their urns, cornices and medallions, goose-neck lamps, raised walks, lanterns.

    from _quad_village import Front, gable, urn, medallion, shield, lion_cornice, gooseneck, board, platform, strip, pave, lantern

A shop front is one opening in the wall from the floor to the beam:

    f.put(Front(5.2, 3.7, [(.1, .9, .45, 2.7), (.1, .9, 2.8, 3.55, 3)], doors=[(1.1, 2.6, 2.05, 2, Leaf("gp", (.8,)), "1581")], mat="paint_umber"), u, z, use="lobby")

lights: (x0, x1, z0, z1[, panes across[, panes up]]) in metres from the lower left corner of the opening. doors: (x0, x1, height, leaves, Leaf, number[, set back]).
fills: (x0, x1, z0, z1, material, out) closed fields in another material (stall risers, boards), out = metres in front of the frame (negative: behind it).
subs: (x, z, Front) a front of its own set into this one with its lower left corner at (x, z), for example a black metal door unit in old timber.
fans: (x, z, r, panes, number) half-round light over the door with a white half disc for the number; shapes: (outline, xs, zs) light of any outline with bars at xs and zs."""
from types import SimpleNamespace

import numpy as np
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
from kit import *
from kit.openings import Fan, Opening

TC = "terracotta_cream"


class Front(Opening):
    """Shop front: a painted frame with lights, doors and closed fields cut into it."""
    eased = False; foot_edge = False; paintable = False

    def __init__(self, w, h, lights=(), *, doors=(), fills=(), fans=(), shapes=(), subs=(), mat="paint_black", door_mat=None, glass="glass_window", depth=.14, bead=.028, muntin=.03, far=None, **kw):
        super().__init__(w, h, depth=depth, **{"lod2": True, **kw}); self.lights = [(*q, *(1, 1))[:6] for q in lights]; self.doors = [(*q, 0.0)[:7] if len(q) < 7 else q for q in doors]; self.fills, self.fans, self.shapes, self.mat, self.door_mat, self.glass, self.bead, self.muntin, self.far = list(fills), list(fans), list(shapes), mat, door_mat or mat, glass, bead, muntin, far; self.subs = list(subs); self.inner = False

    def fill(self, p, mat):
        a, d, m = self.w / 2, self.depth, self.mat; X = lambda x: x - a; back = d + .05
        cut = [box(X(x0), z0, X(x1), z1) for x0, x1, z0, z1, *_ in self.lights] + [box(X(x0), -.01, X(x1), h) for x0, x1, h, *_ in self.doors] + [box(X(x0), z0, X(x1), z1) for x0, x1, z0, z1, _, o in self.fills if o < 0]; half = [np.array(arc(X(x), z, r, 0, 180, 14)) for x, z, r, *_ in self.fans]; odd = [np.asarray(q[0], float) - (a, 0) for q in self.shapes]; cut += [Polygon(q) for q in half + odd] + [box(X(x), z, X(x) + q.w, z + q.h) for x, z, q in self.subs]
        g = box(-a, 0, a, self.h).difference(unary_union(cut)) if cut else box(-a, 0, a, self.h)
        ring = lambda c, s: (lambda q: q if s else q[::-1])(np.array(c.coords)[:-1] if c.is_ccw else np.array(c.coords)[:-1][::-1]); at = lambda q, y: np.c_[q[:, 0], np.full(len(q), y), q[:, 1]]
        for r in getattr(g, "geoms", [g]):
            if r.area > 1e-5: p.poly(at(ring(r.exterior, True), d), m, holes=[at(ring(i, False), d) for i in r.interiors], lod=FINE)
        if not self.inner: p.quad((-a, back, 0), (a, back, 0), (a, back, self.h), (-a, back, self.h), m, lod=(1,)); p.quad((-a, -.005, 0), (a, -.005, 0), (a, back, 0), (-a, back, 0), "step_concrete", tint=90, lod=FINE)      # threshold: the walk ends at the face of the wall
        for x, z, q in self.subs:
            q.inner = True; q.depth = d + .03; p.frame(X(x), X(x) + q.w, z, z + q.h, .0001, d, d + .032, m, lod=FINE)
            with p.at(X(x) + q.w / 2, 0, z) as r: q.fill(r, mat)
        b = self.bead
        for x0, x1, z0, z1, nx, nz in self.lights:
            x0, x1 = X(x0), X(x1); p.frame(x0 - b, x1 + b, z0 - b, z1 + b, b, d - .014, back, m, lod=FINE, outer=d)
            xs, zs = np.linspace(x0, x1, nx + 1), np.linspace(z0, z1, nz + 1); p.panes(xs, zs, back - .004, self.glass, lod=FINE)
            for x in xs[1:-1]: p.mbar(x, z0, x, z1, self.muntin, d + .012, back - .004, m)
            for z in zs[1:-1]: p.mbar(x0, z, x1, z, self.muntin, d + .013, back - .004, m)
            p.quad((x0, d, z0), (x1, d, z0), (x1, d, z1), (x0, d, z1), self.glass, lod=(1,))
        for (x, z, r, n, number), o in zip(self.fans, half):
            self._lining(p, o, d, back); Fan(rings=((.40, .034),), spokes=((0, .40, 1, None), (.40, 1, n, None)), n=16).fine(p, X(x), z, r, back - .035, self); p.pane(np.array(arc(X(x), z, r, 0, 180, 8)), d, self.glass, lod=(1,))
            p.surround([tuple(q) for q in arc(X(x), z, r, 0, 180, 18)], Profile(.0, .0).to(.0, .022).to(.05, .022).to(.06, .008).to(.17, .008).to(.18, .03).to(.215, .03).to(.215, 0), m, y=d, lod=FINE)
            if number: p.pane(np.array(arc(X(x), z + .004, r * .385, 0, 180, 10)), back - .012, "paint_white"); p.letters(str(number), .1, "sign_dark", x=X(x), z=z + .07, y=back - .02, font="DejaVu Sans")
        for (_, xs, zs), o in zip(self.shapes, odd):
            g = Polygon(o); self._lining(p, o, d, back); e = g.bounds; xs, zs = [e[0]] + [v - a for v in xs] + [e[2]], [e[1]] + list(zs) + [e[3]]; k = 0
            for u0, u1 in zip(xs, xs[1:]):
                for v0, v1 in zip(zs, zs[1:]):
                    c = g.intersection(box(u0, v0, u1, v1)); k += 1
                    if c.geom_type == "Polygon" and c.area > 1e-3: p.pane(ring(c.exterior, True), back - .004, self.glass, k=k * 3.7)
            for q in [LineString([(u, e[1] - 1), (u, e[3] + 1)]) for u in xs[1:-1]] + [LineString([(e[0] - 1, v), (e[2] + 1, v)]) for v in zs[1:-1]]:
                c = q.intersection(g)
                if c.geom_type == "LineString" and c.length > .04: (a1, b1), (c1, d1) = c.coords[0], c.coords[-1]; p.mbar(a1, b1, c1, d1, self.muntin, d + (.012 if a1 == c1 else .013), back - .004, m)
            p.pane(o, d, self.glass, lod=(1,))
        for i, (x0, x1, z0, z1, mm, o) in enumerate(self.fills):
            x0, x1 = X(x0), X(x1); e = d - .02 - .01 * i
            if o >= 0: p.box(x0, x1, d - max(o, .004), d + .01, z0, z1, mm, skip="B", lod=FINE); p.quad((x0, e, z0), (x1, e, z0), (x1, e, z1), (x0, e, z1), mm, lod=(1,))
            else: p.frame(x0, x1, z0, z1, .0001, d, d - o, m, lod=FINE); p.quad((x0, d - o, z0), (x1, d - o, z0), (x1, d - o, z1), (x0, d - o, z1), mm, lod=FINE); p.quad((x0, e, z0), (x1, e, z0), (x1, e, z1), (x0, e, z1), mm, lod=(1,))
        for x0, x1, h, n, leaf, number, sb in self.doors:
            x0, x1 = X(x0), X(x1); y = d + .02 + sb; t = .045; c = SimpleNamespace(mat=self.door_mat, glass=self.glass, muntin=self.muntin)
            p.frame(x0, x1, 0, h, (t, t, 0, t), d - .012 if not sb else y - .03, y + .05, m, lod=FINE)
            if sb:  # the doorway goes back: cheeks, ceiling and floor
                p.quad((x0, d, 0), (x0, y, 0), (x0, y, h), (x0, d, h), m, lod=MID); p.quad((x1, y, 0), (x1, d, 0), (x1, d, h), (x1, y, h), m, lod=MID); p.quad((x0, d, h), (x0, y, h), (x1, y, h), (x1, d, h), m, lod=MID); p.quad((x0, d, .004), (x1, d, .004), (x1, y, .004), (x0, y, .004), "step_concrete", lod=MID)
            E = np.linspace(x0 + t, x1 - t, n + 1)
            for k in range(n):
                L = Leaf.__new__(Leaf); L.__dict__.update(leaf.__dict__); L.hand = leaf.hand if n == 1 else ("right" if k % 2 == 0 else "left"); L.fine(p, E[k] + .003, E[k + 1] - .003, .012, h - t, y, c); L.coarse(p, E[k] + .003, E[k + 1] - .003, .012, h - t, d, c)
            p.box(x0, x1, y - .05, y + .06, 0, .013, "bronze_dark", skip="BD", lod=FINE)
            if number: self.sign(p, str(number), (x0 + x1) / 2, h)
            p.mark("door", (x0 + x1) / 2, 0, 0, w=round(x1 - x0, 2), button=False, reader=False, glass=True, h=h)
        c = None if self.inner else self.cell(2)
        if c: x0, x1, z0, z1 = c; p.quad((x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1), self.far or self.glass, lod=FAR)

    def _lining(self, p, o, y0, y1):
        """Inner faces of a hole with the outline o (counter-clockwise), from y0 back to y1."""
        for i in range(len(o)): a, b = o[i], o[(i + 1) % len(o)]; p.quad((a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1]), self.mat, lod=FINE)

    def sign(self, p, text, x, h):
        """House number on the glass above the door."""
        q = [l for l in self.lights if l[0] - .02 <= x + self.w / 2 <= l[1] + .02 and l[2] >= h - .05]; z = min((l[2] + l[3]) / 2 for l in q) if q else h + .06
        p.letters(text, .13, "paint_white", x=x, z=z - .065, y=self.depth + (.04 if q else -.016), font="DejaVu Sans")


# ---------------------------------------------------------------------------------------------- plates in the plane of a wall
def slab_xz(p, ring, y0, y1, mat, *, back=True, tint=None, lod=ALL, skip=()):
    """Plate with any outline (x, z), counter-clockwise from the front, between the depths y0 (front) and y1 (back). skip: numbers of edges without a side face."""
    r = np.asarray(ring, float); n = len(r); F = np.c_[r[:, 0], np.full(n, y0), r[:, 1]]; B = np.c_[r[:, 0], np.full(n, y1), r[:, 1]]; p.poly(F, mat, tint=tint, lod=lod)
    if back: p.poly(B[::-1], mat, tint=tint, lod=lod)
    for i in range(n):
        if i not in skip: j = (i + 1) % n; p.quad(F[i], B[i], B[j], F[j], mat, tint=tint, lod=lod)


def _under(line, d=0.0):
    """Region below an upper edge (x, z), moved inward by d; it runs on level past both ends."""
    P = np.asarray(line, float); g = Polygon([(P[0, 0] - 2, P[0, 1])] + [tuple(q) for q in P] + [(P[-1, 0] + 2, P[-1, 1]), (P[-1, 0] + 2, P[:, 1].min() - 3), (P[0, 0] - 2, P[:, 1].min() - 3)]).buffer(0); return g.buffer(-d, join_style=2, mitre_limit=3) if d else g


def lowered(line, d):
    """The upper edge moved into the wall by d: the brickwork behind a coping. Points from left to right."""
    P = np.asarray(line, float); g = _under(P, d); q = np.array(g.exterior.coords)[:-1]; q = q if g.exterior.is_ccw else q[::-1]; z = P[:, 1].min() - 1; k = [i for i in range(len(q)) if q[i, 1] > z]; i0 = next(i for i in range(len(q)) if q[i, 1] > z and q[i - 1, 1] <= z); r = [q[(i0 + j) % len(q)] for j in range(len(k))][::-1]; r = np.array(r); x0, x1 = P[0, 0], P[-1, 0]; m = (r[:, 0] > x0 + 1e-6) & (r[:, 0] < x1 - 1e-6); zl, zr = r[0, 1], r[-1, 1]; return np.vstack([[(x0, zl)], r[m], [(x1, zr)]])


def coping(p, line, y0, y1, mat=TC, *, h=.18, cuts=(), block=.34, seed=0):
    """Glazed coping blocks along the top of a stepped or curved gable. line: its upper edge (x, z) from left to right; cuts: places of joints, between them one about every `block` metres."""
    P = np.asarray(line, float); x0, x1 = P[0, 0], P[-1, 0]; band = _under(P).difference(_under(P, h)).intersection(box(x0, -99, x1, 99)); rng = np.random.default_rng(seed); X = sorted({round(float(v), 4) for v in (x0, x1, *cuts)}); J = [X[0]]
    for a, b in zip(X, X[1:]): J += list(np.linspace(a, b, max(1, int(round((b - a) / block))) + 1)[1:])
    ring = lambda g: (lambda q: q if g.exterior.is_ccw else q[::-1])(np.array(g.exterior.coords)[:-1])
    for a, b in zip(J, J[1:]):
        g = band.intersection(box(a, -99, b, 99))
        for q in getattr(g, "geoms", [g]):
            if q.geom_type == "Polygon" and q.area > 2e-4: slab_xz(p, ring(q), y0, y1, mat, tint=int(126 + rng.normal() * 8), lod=FINE)
    for a in J[1:-1]:
        g = band.intersection(LineString([(a, -99), (a, 99)]))
        for q in getattr(g, "geoms", [g]):
            if q.geom_type == "LineString" and q.length > .05: z = sorted(v[1] for v in q.coords); p.quad((a - .003, y0 - .002, z[0]), (a + .003, y0 - .002, z[0]), (a + .003, y0 - .002, z[-1]), (a - .003, y0 - .002, z[-1]), "stucco_grey", tint=60, lod=FINE)
    g = band.simplify(.07)
    for q in getattr(g, "geoms", [g]):
        if q.geom_type == "Polygon": slab_xz(p, ring(q), y0, y1, mat, lod=(1,))


def far_back(p, low, t, z0, mat, top=TC, tol=.22):
    """Back and top of a gable for the coarsest stage, where the coping is not drawn: without them one looks behind the front from the air. low: upper edge of the brickwork, t: depth of the back, z0: its foot."""
    q = np.array(LineString(np.asarray(low, float)).simplify(tol).coords); p.poly([(x, t, z) for x, z in [(q[-1, 0], z0), (q[0, 0], z0), *q]], mat, lod=FAR)
    for a, c in zip(q, q[1:]): p.quad((a[0], 0, a[1]), (c[0], 0, c[1]), (c[0], t, c[1]), (a[0], t, a[1]), top, lod=FAR)


def arc(cx, cz, r, a0, a1, n, rz=None): t = np.radians(np.linspace(a0, a1, n + 1)); return [(cx + r * np.cos(q), cz + (rz or r) * np.sin(q)) for q in t]


# ---------------------------------------------------------------------------------------------- terra cotta of the 1920s
def urn(p, h=.80, plinth=.2, mat=TC, tint=112):
    """Egg-shaped urn with a lid and a pointed finial, h high, on a square block standing on the origin (plinth=0: straight on the coping)."""
    if plinth: p.box(-.165, .165, -.165, .165, 0, plinth, mat, skip="D", tint=tint, lod=MID)
    k = h / .785
    P = [(.135, 0), (.13, .035), (.066, .085), (.07, .13), (.14, .265), (.158, .355), (.153, .43), (.128, .49), (.088, .53), (.1, .548), (.052, .635), (.034, .66), (.046, .68), (.0, .785)]
    q = Profile(P[0][0] * k, plinth); [q.to(a * k, plinth + b * k) for a, b in P[1:]]; p.revolve(q, mat, n=(9, 5, 0), tint=tint, tol=(.004, .03, .1))


def medallion(p, x, z, r=.31, mat=TC, y=0.0):
    """Round plaque with a beaded rim and a flower."""
    p.disc(x, y, z, r, .07, mat, n=16, lod=FINE, r1=r * .95); p.disc(x, y - .07, z, r * .70, .012, mat, n=12, lod=FINE, r1=r * .68); p.disc(x, y, z, r, .07, mat, n=8, lod=(1,))
    for t in np.radians(np.arange(0, 360, 22.5)): p.disc(x + np.cos(t) * r * .83, y - .07, z + np.sin(t) * r * .83, r * .085, .022, mat, n=4, r1=r * .035)
    for k in range(8): t = np.radians(k * 45 + 22.5); c, s = np.cos(t), np.sin(t); a, b, w = r * .13, r * .56, r * .16; m = (a + b) / 2; g = [(a, 0), (m, -w), (b, 0), (m, w)]; V = [(x + c * u - s * v, y - .082, z + s * u + c * v) for u, v in g]; T = (x + c * m, y - .112, z + s * m); p.tris(np.array(V + [T]), [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]], mat, crease=10, lod=FINE)
    p.disc(x, y - .082, z, r * .14, .035, mat, n=8, r1=r * .07)


def shield(p, x, z0, z1, w=.34, mat=TC, y=0.0, small=True):
    """Cartouche with a square block and a small tail below it, z0 its foot."""
    h = z1 - z0; a = w / 2; t = z1 - h * .47; p.plate([(x - a, t), (x + a, t), (x + a, z1), (x - a, z1)], .055 - y, mat, lod=MID); b = a * .78; p.plate([(x - b, t - h * .33), (x + b, t - h * .33), (x + b, t - .004), (x - b, t - .004)], .035 - y, mat, lod=MID)
    p.disc(x, y - .055, (t + z1) / 2, w * .24, .03, mat, n=9, r1=w * .17); [p.disc(x + s * w * .34, y - .055, z1 - h * .12, w * .10, .026, mat, n=6, r1=w * .05) for s in (-1, 1)]; [p.disc(x + s * w * .3, y - .055, t + h * .1, w * .08, .02, mat, n=5, r1=w * .04) for s in (-1, 1)]
    if small: c = a * .42; p.plate([(x - c, z0), (x + c, z0), (x + c, z0 + h * .17), (x - c, z0 + h * .17)], .03 - y, mat, lod=FINE)


LION_H = .53
_LION = ((.05, 0), (.05, .055), (.075, .06), (.075, .185), (.10, .195), (.13, .235), (.17, .27), (.17, .33), (.215, .345), (.215, .50), (.19, .53), (0, .53))


def lion_profile(k=1.0):
    """The cream cornice, .53 m high times k."""
    q = Profile()
    for a, h in _LION: q.to(a * k, h * k)
    return q


LION = lion_profile()


def lion_cornice(f, z, u0, u1, *, mat=TC, step=.465, first=None, heads=True, k=1.0):
    """Lion heads and dentils of the cream cornice along the wall f between u0 and u1; the moulding itself is LION (or lion_profile(k)), set with a band at z (its foot)."""
    u0, u1, step = u0 / k, u1 / k, step / k; first = None if first is None else first / k; n = max(1, int(round((u1 - u0) / .13)))
    with f.on(0, z) as w, w.at(scale=k) as p:
        for i in range(n): u = u0 + (i + .5) * (u1 - u0) / n; p.box(u - .037, u + .037, -.115, -.074, .065, .175, mat, skip="BT", lod=FINE)
        if heads:
            m = max(1, int(round((u1 - u0) / step))); us = u0 + (np.arange(m) + .5) * (u1 - u0) / m if first is None else np.arange(first, u1, step)
            for u in us: slab_xz(p, [(u - .052, .39), (u + .052, .39), (u + .078, .60), (u + .034, .57), (u - .034, .57), (u - .078, .60)], -.268, -.19, mat, back=False, lod=FINE); p.box(u - .042, u + .042, -.305, -.262, .36, .475, mat, skip="B", lod=FINE)


def capital(p, w, h=.36, out=.09, mat=TC):
    """Scroll capital of a brick pier: abacus, two volutes and a leaf; origin at the middle of its foot in the pier's face, w = width of the pier."""
    a = w / 2; p.box(-a - .05, a + .05, -out, .0, h - .07, h, mat, skip="B", lod=MID); p.box(-a - .02, a + .02, -.045, .0, 0, h - .07, mat, skip="B", lod=MID)
    for s in (-1, 1): p.disc(s * (a - .05), -.045, h - .16, .085, .04, mat, n=10, r1=.07); p.disc(s * (a - .05), -.085, h - .16, .035, .02, mat, n=7, r1=.02)
    for u, q in ((0, .24), (-a * .38, .18), (a * .38, .18)): p.poly([(u - .055, -.05, .01), (u + .055, -.05, .01), (u + .045, -.085, q), (u - .045, -.085, q)], mat, lod=FINE)


# ---------------------------------------------------------------------------------------------- lamps, signs, cloth
def gooseneck(p, x, z, out=.62, mat="paint_black", light=False, r=.13):
    """Black goose-neck lamp over a sign board: foot at (x, z) on the wall, shade hanging out in front."""
    p.disc(x, 0, z, .05, .02, mat, n=8); p.pipe([(x, -.01, z), (x, -.10, z + .13), (x, -out * .55, z + .24), (x, -out * .9, z + .16), (x, -out, z + .03)], .011, mat, n=(4, 0, 0), lod=FINE)
    with p.at(x, -out, z - .13, tilt=(-14, 0)) as q: q.revolve(Profile(r, 0).to(r * .96, .012).to(r * .62, .085).to(r * .28, .12).to(r * .2, .17).to(0, .175), mat, n=(8, 5, 0), lod=MID, caps=False); q.poly([(np.cos(t) * r * .99, np.sin(t) * r * .99, .002) for t in np.linspace(0, -2 * np.pi, 9)[:-1]], "lamp_glow", lod=FINE)
    if light: p.mark("light", x, -out, z - .14, light="spot")


def board(p, x0, x1, z0, z1, mat="paint_white", out=.06, edge=None, y=0.0):
    """Plain sign board on a wall (never lettered); edge: material of a raised border."""
    p.box(x0, x1, y - out, y, z0, z1, mat, skip="B", lod=MID)
    if (x1 - x0) * (z1 - z0) > .8: p.box(x0, x1, y - out, y, z0, z1, mat, skip="BTDLR", bevel=0, lod=FAR)
    if edge: p.frame(x0 - .02, x1 + .02, z0 - .02, z1 + .02, .05, y - out - .018, y - out, edge, lod=FINE, outer=y)


# ---------------------------------------------------------------------------------------------- raised walks
def walkway(b, V, T, mat, uv=None, cell=1.4):
    """Triangles of a walk; near by they are cut along a square grid, because the baked shade of long triangles shows as light and dark rays on the pavement."""
    uv = uv or (lambda q: q); b.tris(V, T, mat, crease=60, uv=uv(V[:, :2]), lod=(1, 2)); P, F = [], []
    for t in np.asarray(T):
        a = V[t]; g = Polygon(a[:, :2])
        if g.area < 1e-5: continue
        c = np.linalg.solve(np.c_[a[:, :2], np.ones(3)], a[:, 2]); (x0, y0), (x1, y1) = np.floor(a[:, :2].min(0) / cell).astype(int), np.ceil(a[:, :2].max(0) / cell).astype(int)
        for i in range(x0, x1):
            for j in range(y0, y1):
                q = g.intersection(box(i * cell, j * cell, (i + 1) * cell, (j + 1) * cell))
                if q.geom_type != "Polygon" or q.area < 1e-5: continue
                e = np.array(q.exterior.coords)[:-1]; e = e if q.exterior.is_ccw else e[::-1]; n = sum(len(k) for k in P); P.append(np.round(np.c_[e, e @ c[:2] + c[2]], 5)); F += [(n, n + k, n + k + 1) for k in range(1, len(e) - 1)]
    P, k = np.unique(np.vstack(P), axis=0, return_inverse=True); F = k.reshape(-1)[np.array(F)]; b.tris(P, F, mat, crease=60, uv=uv(P[:, :2]), lod=FINE)


def cells(ring, zf, xs=(), ys=(), step=None, rows=None):
    """A plan outline cut along the lines x = xs and y = ys, and between them into fields of at most step x rows metres: points with the heights zf(x, y), and triangles."""
    g = Polygon(ring).buffer(0); x0, y0, x1, y1 = g.bounds; P, F = [], []; n = 0
    def lines(a, c, at, d): q = sorted({a, c, *(k for k in at if a < k < c)}); return np.array(q) if d is None else np.unique(np.concatenate([np.linspace(r, s, int(np.ceil((s - r) / d)) + 1) for r, s in zip(q, q[1:])]))
    X, Y = lines(x0, x1, xs, step), lines(y0, y1, ys, rows)
    for p, q in zip(X, X[1:]):
        for r, s in zip(Y, Y[1:]):
            c = g.intersection(box(p, r, q, s))
            for c in getattr(c, "geoms", [c]):
                if c.geom_type != "Polygon" or c.area < 1e-5: continue
                e = np.array(c.exterior.coords)[:-1]; e = e if c.exterior.is_ccw else e[::-1]; P.append(np.round(np.c_[e, zf(e[:, 0], e[:, 1])], 5)); F += [(n, n + k, n + k + 1) for k in range(1, len(e) - 1)]; n += len(e)
    P, k = np.unique(np.vstack(P), axis=0, return_inverse=True); return P, k.reshape(-1)[np.array(F)]


def platform(b, ring, z, mat="walk_concrete", *, edge=(), foot=None, side="granite_ashlar", uv=None, xs=(), ys=()):
    """Paved surface: ring = plan points, z = one height per point (or one), or a function z(x, y) with its bends at xs and ys: use that where the ground falls along the walk, because
    triangles between far points of a long outline fold it. edge: numbers of the sides that show a face down to foot(x, y)."""
    from kit.mesh import earcut2
    r = np.asarray(ring, float)
    if callable(z):
        uv = uv or (lambda q: q); V, T = cells(r, z, xs, ys); W, S = cells(r, z, xs, ys, 1.4, .75); b.tris(W, S, mat, crease=60, uv=uv(W[:, :2]), lod=FINE); zz = z(r[:, 0], r[:, 1]); b.tris(V, T, mat, crease=60, uv=uv(V[:, :2]), lod=(1,)); b.tris(np.c_[r, zz], earcut2([r]), mat, crease=60, uv=uv(r), lod=(2,)); b.collide(V, T)
    else: zz = np.broadcast_to(np.asarray(z, float), len(r)).astype(float); T = earcut2([r]); V = np.c_[r, zz]; walkway(b, V, T, mat, uv); b.collide(V, T)
    for i in edge:
        j = (i + 1) % len(r); L = np.linalg.norm(r[j] - r[i]); k = max(1, int(L / 5)); t = np.linspace(0, 1, k + 1)[:, None]; A = r[i] + (r[j] - r[i]) * t; hi = z(A[:, 0], A[:, 1]) if callable(z) else zz[i] + (zz[j] - zz[i]) * t[:, 0]; lo = np.array([(b.ground(*q) - .4) if foot is None else foot(*q) for q in A]); lo = np.minimum(lo, hi - .1)
        b.poly(np.r_[np.c_[A, lo], np.c_[A, hi][::-1]], side); b.collide([(*A[0], lo[0]), (*A[-1], lo[-1]), (*A[-1], hi[-1]), (*A[0], hi[0])], [[0, 1, 2], [0, 2, 3]])
    flip = not Polygon(r).exterior.is_ccw
    for i in set(range(len(r))) - set(edge):                                                       # thickness of the slab: without it one looks below the paving where the ground beside it lies lower
        j = (i + 1) % len(r); L = np.linalg.norm(r[j] - r[i]); k = max(1, int(L / 5)); t = np.linspace(0, 1, k + 1)[:, None]; A = r[i] + (r[j] - r[i]) * t; hi = z(A[:, 0], A[:, 1]) if callable(z) else zz[i] + (zz[j] - zz[i]) * t[:, 0]; lo = np.minimum([b.ground(*q) - .3 for q in A], hi - .12); q = np.r_[np.c_[A, lo], np.c_[A, hi][::-1]]
        if L > .02: b.poly(q[::-1] if flip else q, mat, lod=FINE)


def _uprights(p, pts, r, z0, z1, mat, lod=FINE):
    """Many thin round bars at once, three-sided: at 15 mm nobody sees the difference to a square."""
    t = np.radians([90, 210, 330]); c = np.c_[np.cos(t), np.sin(t)] * r; pts = np.asarray(pts, float); V, N = [], []
    for k in range(3): A, B = c[k], c[(k + 1) % 3]; d = (B - A) / np.linalg.norm(B - A); q = np.stack([np.c_[pts[:, :2] + v, pts[:, 2] + z] for v, z in ((A, z0), (B, z0), (B, z1), (A, z1))], 1); V.append(q); N.append(np.broadcast_to([d[1], -d[0], 0], q.shape))
    V = np.concatenate(V).reshape(-1, 3); N = np.concatenate(N).reshape(-1, 3); i = np.arange(3 * len(pts))[:, None, None] * 4; p.emit(V, (np.array([[0, 1, 2], [0, 2, 3]])[None] + i).reshape(-1, 3), N, V[:, [0, 2]], mat, lod=lod)


def railing(p, path, *, h=1.07, mat="paint_black", post=1.85, step=.12):
    """Black picket railing of the raised walks: square posts with ball caps, a double top rail, thin uprights. path: foot line (x, y, z)."""
    q = np.asarray(path, float)
    for a, c in zip(q[:-1], q[1:]):
        L = np.linalg.norm((c - a)[:2]); k = max(1, int(round(L / post))); rot = float(np.degrees(np.arctan2(c[1] - a[1], c[0] - a[0]))); up = lambda z: np.stack([a, c]) + [0, 0, z]
        p.bar(up(h - .015), .04, .03, mat); p.bar(up(h - .155), .032, .028, mat, lod=FINE); p.bar(up(.105), .032, .028, mat, lod=FINE); n = max(1, int(round(L / step))); _uprights(p, a + (c - a) * ((np.arange(n) + .5) / n)[:, None], .0098, .105, h - .155, mat)
        for t in np.linspace(0, 1, k + 1)[(0 if a is q[0] or np.allclose(a, q[0]) else 1):]:
            with p.at(*(a + (c - a) * t), rot=rot) as r: r.box(-.032, .032, -.032, .032, -.12, h + .05, mat, skip="D", lod=MID); r.box(-.042, .042, -.042, .042, h + .05, h + .07, mat, skip="D", bevel=0, lod=FINE); r.revolve(Profile(.02, h + .07).to(.046, h + .112).to(.0, h + .162), mat, n=(6, 0, 0), lod=FINE, caps=False)
        p._fence_collide(a, c, h)


def strip(b, xs, y0, y1, zs, mat="walk_concrete"):
    """Level strip of a walk along the doors: from y0 (outer edge) to y1 (wall, a number or one per x), the height changes only along the wall. xs from left to right."""
    y1 = np.broadcast_to(np.asarray(y1, float), len(xs)); A = np.c_[xs, np.full(len(xs), y0), zs]; B = np.c_[xs, y1, zs]; n = len(xs); V = np.vstack([A, B]); T = [t for i in range(n - 1) for t in ((i, i + 1, n + i + 1), (i, n + i + 1, n + i))]; walkway(b, V, T, mat); b.collide(V, T)


def pave(b, ring, z, open_=True):
    """The model paves this area itself: the drawn ground stops at its edge and stays below z."""
    g = Polygon(ring).buffer(0); q = g.buffer(-.06); b.paving = getattr(b, "paving", []); b.paving.append(np.round(b.campus(np.array(g.exterior.coords[:-1])), 2).tolist()); b.pit(list(q.exterior.coords[:-1]), z, open=open_)


def lantern(p):
    """Lamp of the walks in front of the row: black post, funnel-shaped collar, ribbed glass bowl under a domed lid, 5.2 m in all (picture of 2012)."""
    q = Profile(.21, 0); BLK = "paint_black"
    for v in ((.215, .05), (.19, .10), (.17, .16), (.155, .34), (.11, .46), (.082, .52), (.09, .56), (.07, .60)): q.to(*v)
    p.revolve(q, BLK, n=(8, 4, 0), tol=(.002, .02, .1), caps=False); p.revolve(Profile(.068, 0).to(.06, 4.12), BLK, n=(6, 3, 3), tol=(0, .02, .1), caps=False); q = Profile(.062, 4.08)
    for v in ((.085, 4.14), (.112, 4.40), (.135, 4.52), (.135, 4.63)): q.to(*v)
    p.revolve(q, BLK, n=(8, 4, 0), tol=(.004, .02, .1)); p.revolve(Profile(.13, 4.63).to(.165, 4.78).to(.198, 4.95), "lamp_glow", n=(10, 5, 4), tol=(.003, .02, .1), caps=False); q = Profile(.214, 4.945)
    for v in ((.218, 4.985), (.20, 4.99), (.172, 5.08), (.115, 5.145), (.05, 5.16), (.045, 5.185), (.0, 5.21)): q.to(*v)
    p.revolve(q, "aluminium", n=(10, 5, 4), tol=(.003, .02, .1), caps=False); p.revolve(Profile(.205, 4.935).to(.222, 4.94).to(.222, 4.985).to(.205, 4.99), BLK, n=(10, 5, 0), lod=MID, caps=False)
    for t in np.radians(np.arange(30, 390, 60)): c, n = np.cos(t), np.sin(t); p.bar([(c * .137, n * .137, 4.62), (c * .172, n * .172, 4.78), (c * .206, n * .206, 4.95)], .014, .014, BLK, lod=FINE, caps=False)
    p.mark("light", 0, 0, 4.8, light="globe"); p.collide_box(-.09, .09, -.09, .09, 0, 2.5)


# ---------------------------------------------------------------------------------------------- rear sides and edges of flat roofs
def rim(b, ring, z, roof, *, sides=None, w=.26, cap="roof_tpo", inner="roof_tpo", tint=None, lod=MID):
    """Low parapet of a flat roof on walls that have no thickness: its top, w wide, and its inner face down to the roof. ring: outline of the walls, counter-clockwise; z, roof: height of
    the top and of the roof, numbers or functions of (x, y); sides: numbers of the sides that have one (default all)."""
    R = np.asarray(ring, float); n = len(R); f = lambda h: h if callable(h) else (lambda x, y: h); z, roof = f(z), f(roof); S = set(range(n)) if sides is None else {s % n for s in sides}
    d = np.roll(R, -1, 0) - R; d /= np.linalg.norm(d, axis=1)[:, None]; m = np.c_[-d[:, 1], d[:, 0]]; I = []                  # m: normals that point into the house
    for i in range(n):
        j = (i - 1) % n; a, c = R[i] + m[j] * (w if j in S else 0), R[i] + m[i] * (w if i in S else 0); k = d[j, 0] * d[i, 1] - d[j, 1] * d[i, 0]; e = c - a; I.append(a + d[j] * ((e[0] * d[i, 1] - e[1] * d[i, 0]) / k) if abs(k) > 1e-3 else a)
    P = lambda q, h: (q[0], q[1], h(*q))
    for i in sorted(S):
        j = (i + 1) % n; b.quad(P(R[i], z), P(R[j], z), P(I[j], z), P(I[i], z), cap, tint=tint, lod=lod); b.quad(P(I[j], roof), P(I[i], roof), P(I[i], z), P(I[j], z), inner, tint=tint, lod=lod)
        if (i - 1) % n not in S: b.quad(P(I[i], roof), P(R[i], roof), P(R[i], z), P(I[i], z), inner, tint=tint, lod=lod)
        if j not in S: b.quad(P(R[j], roof), P(I[j], roof), P(I[j], z), P(R[j], z), inner, tint=tint, lod=lod)


GUTTER = Profile().to(.12, .015).to(.13, .13).to(.115, .13).to(.11, .04).to(0, .04)      # box gutter, open at the top


def gutter(walls, z, sides, mat="aluminium", gaps=()): """Gutter under the edge of a roof that falls to this side; z: its upper rim."""; walls.band(z - .13, GUTTER, mat, sides=sides, gaps=gaps, across=True, tol=(0, .005, .03), min_out=(0, 0, 0))


def leader(p, x, z0, z1, mat="aluminium"): """Square downpipe from a gutter at z1 to the ground, plain enough for a rear wall."""; p.box(x - .04, x + .04, -.10, -.02, z0, z1 - .04, mat, skip="BTD", bevel=0, lod=MID); [p.box(x - .055, x + .055, -.108, 0, z, z + .03, mat, skip="B", bevel=0, lod=FINE) for z in (z0 + .5, (z0 + z1) / 2, z1 - .5)]


def mast(p, x, z0, z1, *, box=True):
    """Electric meter on the wall with its box foot at z0, and the service pipe from it through the edge of the roof up to a weather head at z1."""
    if box: p.box(x - .17, x + .17, -.15, 0, z0, z0 + .62, "paint_grey", skip="B", bevel=0, lod=MID); p.disc(x, -.15, z0 + .40, .085, .07, "glass_dark", n=8, r1=.075); z0 = z0 + .62
    p.pipe([(x, -.19, z0), (x, -.19, z1 - .06), (x, -.27, z1), (x, -.34, z1 - .08)], .032, "galvanized", n=(6, 0, 0), lod=FINE); p.pipe([(x, -.19, z0), (x, -.19, z1)], .036, "galvanized", n=(0, 3, 0), lod=(1,), caps=False); [p.box(x - .05, x + .05, -.225, 0, z, z + .025, "galvanized", skip="B", bevel=0, lod=FINE) for z in np.arange(z0 + .4, z1 - 1.7, 1.4)]


def gas_meter(p, x, z, z1):
    """Gas meter at the foot of a wall with its regulator and the yellow-grey riser that goes up to the machines on the roof."""
    p.box(x - .17, x + .17, -.30, -.05, z + .35, z + .75, "paint_grey", bevel=0, lod=MID); p.pipe([(x - .12, -.17, z), (x - .12, -.17, z + .36)], .02, "paint_grey", n=(5, 0, 0), lod=FINE); p.disc(x + .12, -.13, z + .92, .09, .05, "paint_grey", n=8)
    p.pipe([(x + .12, -.17, z + .74), (x + .12, -.17, z + 1.0), (x + .12, -.05, z + 1.15), (x + .12, -.05, z1)], .025, "paint_grey", n=(5, 3, 0), lod=MID)


def shut_door(p, x, z, w=.95, h=2.1, mat="paint_grey", *, leaves=1, step=0.0, lamp=True):
    """Steel door that nobody uses: frame, leaf and hinges on the face of the wall, no opening behind it and no mark for the paths. step: height of a concrete step in front of it."""
    with p.at(x, 0, z) as q:
        a = w / 2; q.frame(-a, a, 0, h, (.05, .05, 0, .05), -.035, 0, mat, lod=FINE, outer=0.0); q.quad((-a + .05, -.014, 0), (a - .05, -.014, 0), (a - .05, -.014, h - .05), (-a + .05, -.014, h - .05), mat, tint=112, lod=FINE); q.quad((-a, -.03, 0), (a, -.03, 0), (a, -.03, h), (-a, -.03, h), mat, tint=112, lod=(1,))
        for s in range(1, leaves): u = -a + s * w / leaves; q.box(u - .02, u + .02, -.026, -.014, .02, h - .06, mat, skip="BTD", bevel=0, lod=FINE)
        q.box(a - .17, a - .13, -.06, -.014, 1.0, 1.05, "aluminium", skip="B", bevel=0, lod=FINE)
        if step: q.box(-a - .2, a + .2, -1.0, 0, -step - .3, -.015, "step_concrete", skip="BD", bevel=0, lod=MID, collide=True)
        if lamp:
            with q.at(0, 0, h + .22) as k: k.wall_light("pack", mark=False)
