"""What stands around and on a building: steps, ramps, terraces, garden walls, handrails, lamps, downpipes, awnings, canopies, decks.

Collision convention (src/world/query.ts): triangles of the collision mesh that face up are walked on, all others block. Steps therefore get a smooth
ramp under the feet, railings a vertical sheet."""
from __future__ import annotations
import numpy as np
from .mesh import ALL, COARSE, FAR, FINE, MID, Part, earcut2, unit
from .shapes import P as Prof, Profile, method


def _area(p): p = np.asarray(p); return (np.roll(p[:, 1], -1) * p[:, 0] - np.roll(p[:, 0], -1) * p[:, 1]).sum() / 2


def _inset_ring(r, d):
    from shapely.geometry import Polygon
    g = Polygon(r).buffer(-d, join_style="mitre", mitre_limit=8)
    if g.is_empty: return np.zeros((0, 2))
    g = max(getattr(g, "geoms", [g]), key=lambda q: q.area); q = np.array(g.exterior.coords)[:-1]; return q if _area(q) > 0 else q[::-1]


# ---------------------------------------------------------------------------------------------- steps and ramps
@method(Part)
def steps(self, w, n, rise=.15, run=.32, mat="step_stone", *, landing=0.0, sides=False, cheeks=None, nosing=.02, side_mat=None, below=.5, lod=ALL, collide=True):
    """Flight of n risers going down toward you. z = 0 is the upper level (door sill), y = 0 the wall behind; landing: depth of the platform on top.
    sides: True = steps go down on both sides as well (three-sided flight), w is then the width of the platform.
    cheeks: dict(w, h, mat, cap, slope) side walls of that width standing h above the platform (slope=True: following the steps).
    below: how far the lowest riser reaches under the last level, so that it never floats over uneven ground."""
    sm = side_mat or mat; a = w / 2; T = -np.arange(n + 1) * rise; F = -(landing + np.arange(n + 1) * run); bottom = T[-1] - below; ns = nosing
    nose = lambda k, lo: Profile(0, lo).to(0, T[k] - .045).to(ns, T[k] - .04).to(ns, T[k]).to(0, T[k]); free = dict(tol=(0, 0, 0), min_out=(0, 0, 0))
    if sides:
        if landing > 0: self.quad((-a, -landing, 0), (a, -landing, 0), (a, 0, 0), (-a, 0, 0), mat, lod=lod)
        for k in range(n):
            y0, x0 = F[k], a + k * run; lo = T[k + 1] if k < n - 1 else bottom; path = [(-x0, 0), (-x0, y0), (x0, y0), (x0, 0)]
            for l in lod:
                if l == 0 and ns: self.sweep(path, nose(k, lo), mat, caps=False, lod=(0,), **free)
                elif l < 2 or k in (0, n - 1): self.quad((-x0, y0, lo), (x0, y0, lo), (x0, y0, T[k]), (-x0, y0, T[k]), mat, lod=(l,)); self.quad((-x0, 0, lo), (-x0, y0, lo), (-x0, y0, T[k]), (-x0, 0, T[k]), mat, lod=(l,)); self.quad((x0, y0, lo), (x0, 0, lo), (x0, 0, T[k]), (x0, y0, T[k]), mat, lod=(l,))
                if k < n - 1 and l < 2: y1, x1, z = F[k + 1], x0 + run, T[k + 1]; self.poly([(-x1, 0, z), (-x1, y1, z), (x1, y1, z), (x1, 0, z), (x0, 0, z), (x0, y0, z), (-x0, y0, z), (-x0, 0, z)], mat, lod=(l,))
        X, Y = a + (n - 1) * run, F[n - 1]
        if n > 1: self.poly([(-X, 0, T[n - 1]), (-X, Y, T[n - 1]), (X, Y, T[n - 1]), (X, 0, T[n - 1])], mat, lod=FAR)
        if collide:
            X2, Y2, g = a + n * run, F[n], T[-1]; self.collide_quad((-a, F[0], 0), (a, F[0], 0), (a, 0, 0), (-a, 0, 0)); self.collide_quad((-X2, Y2, g), (X2, Y2, g), (a, F[0], 0), (-a, F[0], 0)); self.collide_quad((-X2, 0, g), (-X2, Y2, g), (-a, F[0], 0), (-a, 0, 0)); self.collide_quad((X2, Y2, g), (X2, 0, g), (a, 0, 0), (a, F[0], 0))
        return
    if landing > 0: self.quad((-a, -landing, 0), (a, -landing, 0), (a, 0, 0), (-a, 0, 0), mat, lod=lod)
    for l in lod:
        if l == 2: self.quad((-a, F[n - 1], T[n]), (a, F[n - 1], T[n]), (a, F[0], 0), (-a, F[0], 0), mat, lod=(2,)); self.quad((-a, F[n - 1], bottom), (a, F[n - 1], bottom), (a, F[n - 1], T[n]), (-a, F[n - 1], T[n]), mat, lod=(2,)); continue
        for k in range(n):
            lo = T[k + 1] if k < n - 1 else bottom; y = F[k]
            if l == 0 and ns: self.sweep([(-a, y), (a, y)], nose(k, lo), mat, caps=cheeks is None, lod=(0,), **free)
            else: self.quad((-a, y, lo), (a, y, lo), (a, y, T[k]), (-a, y, T[k]), mat, lod=(l,))
            if k < n - 1: self.quad((-a, F[k + 1], T[k + 1]), (a, F[k + 1], T[k + 1]), (a, y, T[k + 1]), (-a, y, T[k + 1]), mat, lod=(l,))
    if cheeks is None:
        saw = np.array([(0, bottom), (0, 0)] + [q for k in range(n) for q in ((F[k], T[k]), (F[k], T[k + 1]))]); saw[-1] = (F[n - 1], bottom)
        for s in (-1, 1):
            for l, o in ((0, saw), (1, saw), (2, np.array([(0, bottom), (0, 0), (F[0], 0), (F[n - 1], T[n]), (F[n - 1], bottom)]))):
                if l in lod: q = np.c_[np.full(len(o), s * a), o]; self.poly(q if (_area(o) > 0) == (s > 0) else q[::-1], sm, lod=(l,))
    else:
        c = dict(w=.35, h=.0, mat=sm, cap=.08, slope=False, over=.03, front=.0); c.update(cheeks); yf = F[n - 1] - run * .6 - c["front"]; q, o = c["cap"], c["over"]
        for s in (-1, 1):
            x0, x1 = sorted((s * a, s * (a + c["w"])))
            if not c["slope"]:
                self.box(x0, x1, yf, 0, bottom, c["h"] - q, c["mat"], skip="DBT" if q else "DB", lod=lod, collide=collide)
                if q: self.box(x0 - o, x1 + o, yf - o, 0, c["h"] - q, c["h"], c["mat"], skip="B", lod=MID); self.box(x0, x1, yf, 0, c["h"] - q, c["h"], c["mat"], skip="BD", lod=FAR)
            else:
                k = rise / run; y1 = F[0]; g = lambda y: c["h"] + min(0.0, (y - y1) * k); self.slab([(0, bottom), (0, g(0)), (y1, g(y1)), (yf, g(yf)), (yf, bottom)], x0, x1, c["mat"], lod=lod, tol=(0, 0, 0)); xm, h2 = (x0 + x1) / 2, c["w"] / 2 + o
                if q: self.sweep([(xm, yf, g(yf)), (xm, y1, g(y1)), (xm, 0, g(0))], Profile(-h2, 0).to(h2, 0).to(h2, q).to(-h2, q).to(-h2, 0), c["mat"], lod=MID, **free)
                if collide: self.collide_box(x0, x1, yf, 0, bottom, c["h"])
    if collide:
        if landing > 0: self.collide_quad((-a, -landing, 0), (a, -landing, 0), (a, 0, 0), (-a, 0, 0))
        self.collide_quad((-a, F[n], T[n]), (a, F[n], T[n]), (a, F[0], 0), (-a, F[0], 0))


@method(Part)
def ramp(self, a, c, w, mat="step_concrete", *, thick=None, curb=.1, below=.4, rail=None, side_mat=None):
    """Sloping walk from point a (x, y, z) to c, w wide. curb: raised edges. rail: dict for handrail() on both sides. below: its sides reach that far down;
    thick: instead a free slab of that thickness (footbridge)."""
    a, c = np.asarray(a, float), np.asarray(c, float); L = np.hypot(*(c - a)[:2]); rot = float(np.degrees(np.arctan2(c[1] - a[1], c[0] - a[0]))); s = side_mat or mat; dz = c[2] - a[2]; h = w / 2; lo = min(0.0, dz) - below; b0, b1 = (lo, lo) if thick is None else (-thick, dz - thick)
    with self.at(*a, rot=rot) as p:
        p.quad((0, -h, 0), (L, -h, dz), (L, h, dz), (0, h, 0), mat); p.collide_quad((0, -h, 0), (L, -h, dz), (L, h, dz), (0, h, 0))
        for y, f in ((-h, 1), (h, -1)):
            p.poly([(0, y, b0), (L, y, b1), (L, y, dz), (0, y, 0)][::f], s)
            if curb: p.bar([(0, y + f * .08, curb / 2), (L, y + f * .08, dz + curb / 2)], .16, curb, s)
            if rail is not None: p.handrail([(0, y + f * .08, 0), (L, y + f * .08, dz)], **rail)
        for x, f, zb, zz in ((0, 1, b0, 0), (L, -1, b1, dz)): p.poly([(x, h, zb), (x, -h, zb), (x, -h, zz), (x, h, zz)][::f], s)
        if thick is not None: p.quad((0, h, b0), (L, h, b1), (L, -h, b1), (0, -h, b0), s)


@method(Part)
def terrace(self, ring, z, mat="paver_brick", *, wall_mat="granite", below=.6, z0=None, coping=None, coping_mat="limestone", edges=None, collide=True):
    """Raised platform over a plan polygon (counter-clockwise). below or z0: how far down its walls go. coping: Profile round its edge (default a thin slab,
    False for none). edges: indices of the sides that show a wall (default all)."""
    r = np.asarray(ring, float); n = len(r); lo = z - below if z0 is None else z0; c = Prof.coping(.05, .1) if coping is None else coping; ch = c.height if c else 0.0; ix = list(range(n) if edges is None else edges); inner = _inset_ring(r, .28) if c and edges is None else []
    if len(inner) > 2: self.poly(np.c_[inner, np.full(len(inner), z)], mat, lod=MID); self.poly(np.c_[r, np.full(n, z)], coping_mat, holes=[np.c_[inner[::-1], np.full(len(inner), z)]], lod=MID); self.poly(np.c_[r, np.full(n, z)], mat, lod=FAR)
    else: self.poly(np.c_[r, np.full(n, z)], mat)
    for i in ix: a, b = r[i], r[(i + 1) % n]; self.quad((*a, lo), (*b, lo), (*b, z - ch), (*a, z - ch), wall_mat); self.collide_quad((*a, lo), (*b, lo), (*b, z), (*a, z)) if collide and z - lo > .5 else None
    if c: self.sweep([r[i] for i in ix] + ([r[(ix[-1] + 1) % n]] if edges is not None else []), c, coping_mat, z=z - ch, closed=edges is None, min_out=(0, 0, .2)); [self.quad((*r[i], z - ch), (*r[(i + 1) % n], z - ch), (*r[(i + 1) % n], z), (*r[i], z), wall_mat, lod=FAR) for i in ix]
    if collide: self.collide(np.c_[r, np.full(n, z)], earcut2([r]))


@method(Part)
def garden_wall(self, path, top, mat="granite_ashlar", *, thick=.4, base=None, coping=.1, coping_mat=None, over=.04, closed=False, collide=True, ends=True):
    """Free-standing or retaining wall along a plan path (its centre line). top: height, or one per point (the top then slopes between them).
    base: height of the foot; None = 0.4 m under the ground (needs a Building), so it follows sloping ground."""
    q = np.asarray(path, float); m = len(q) if closed else len(q) - 1; zt = np.broadcast_to(np.asarray(top, float), len(q)).astype(float); d = unit(np.roll(q, -1, 0) - q)
    if not closed: d[-1] = d[-2]
    prev = np.roll(d, 1, 0) if closed else np.vstack([d[:1], d[:-1]]); mt = np.c_[d[:, 1] + prev[:, 1], -d[:, 0] - prev[:, 0]]; mt = mt * (2 / np.maximum((mt * mt).sum(1), .4))[:, None]; O, I = q + mt * thick / 2, q - mt * thick / 2; cm = coping_mat or mat
    foot = (lambda p: self.ground(*p) - .4) if base is None else (lambda p: base)
    for i in range(m):
        j = (i + 1) % len(q); k = max(1, int(np.linalg.norm(q[j] - q[i]) / 6)) if base is None else 1; t = np.linspace(0, 1, k + 1)
        for A, sg in ((O, 1), (I, -1)):
            pts = A[i] + (A[j] - A[i]) * t[:, None]; lo = np.array([foot(p) for p in pts]); hi = zt[i] + (zt[j] - zt[i]) * t; ring = np.r_[np.c_[pts, lo], np.c_[pts, hi - coping][::-1]]; self.poly(ring if sg > 0 else ring[::-1], mat)
            if collide: self.collide([(*pts[0], lo[0]), (*pts[-1], lo[-1]), (*pts[-1], hi[-1]), (*pts[0], hi[0])], [[0, 1, 2], [0, 2, 3]])
    if not closed and ends:
        for i, sg in ((0, 1), (len(q) - 1, -1)): lo = foot(q[i]); self.poly([(*I[i], lo), (*O[i], lo), (*O[i], zt[i] - coping), (*I[i], zt[i] - coping)][::sg], mat)
    w = thick / 2 + over; self.sweep(np.c_[q, zt - coping], Profile(-w, 0).to(w, 0).to(w, coping * .8).to(w - .02, coping).to(-w + .02, coping).to(-w, coping * .8).to(-w, 0), cm, closed=closed, min_out=(0, 0, 0), tol=(0, .03, .05))
    if collide: n = len(O); i = np.arange(m); j = (i + 1) % n; self.collide(np.r_[np.c_[O, zt], np.c_[I, zt]], np.r_[np.c_[i, j, j + n], np.c_[i, j + n, i + n]])


# ---------------------------------------------------------------------------------------------- railings
@method(Part)
def handrail(self, path, *, h=.9, r=.022, mat="bronze_dark", kind="pipe", post=1.4, posts=None, rails=1, end=.0, spacing=.12, closed=False, glass="glass_curtain", collide=False, z=0.0, n=(8, 6, 5), flange=True):
    """Railing along a foot line (points x, y, z). kind: 'pipe' (round top rail on posts, `rails` rails), 'pickets' (flat rail and thin uprights),
    'glass' (panes under the rail) or 'bars' (horizontal rails). posts: distances along the path, else about every `post` metres and at every corner.
    end: the top rail runs on level by this much past the last posts, then turns down (as at the foot of stairs). n: sides of the top rail, the lower rails and
    the posts; flange: a flat ring round the foot of every post."""
    q = np.asarray(path, float); q = np.c_[q, np.full(len(q), z)] if q.shape[1] == 2 else q; up = np.array([0, 0, h]); m = len(q) if closed else len(q) - 1; top = q + up; line = top
    if end and not closed:
        e0, e1 = unit((q[0] - q[1]) * [1, 1, 0]), unit((q[-1] - q[-2]) * [1, 1, 0]); line = np.vstack([[top[0] + e0 * end - [0, 0, .18]], [top[0] + e0 * end], top, [top[-1] + e1 * end], [top[-1] + e1 * end - [0, 0, .18]]])
    if kind in ("pipe", "glass"): self.pipe(line, r, mat, n=(n[0], 4, 0), closed=closed)
    else: self.bar(line, .045, .03, mat, closed=closed)
    if kind == "bars": rails = max(rails, 5)
    for k in range(1, rails):
        zz = np.array([0, 0, h * (1 - k / rails)])
        if kind == "pipe": self.pipe(q + zz, r * .8, mat, n=(n[1], 3, 0), closed=closed)
        else: self.bar(q + zz, .012, .03, mat, closed=closed)
    at = []
    for i in range(m):
        a, c = q[i], q[(i + 1) % len(q)]; L = np.linalg.norm(c - a); k = max(1, int(round(L / post))); at += [(a + (c - a) * t, a, c) for t in np.linspace(0, 1, k + 1)]
        if kind == "pickets": rot = float(np.degrees(np.arctan2(c[1] - a[1], c[0] - a[0]))); self.bar(np.stack([a, c]) + [0, 0, .09], .04, .02, mat); np_ = max(1, int(np.hypot(*(c - a)[:2]) / spacing)); self._pickets(a + (c - a) * ((np.arange(np_) + .5) / np_)[:, None], .007, .09, h, rot, mat)
        if kind == "glass": d = unit(c - a) * .06; g = [a + d + [0, 0, .08], c - d + [0, 0, .08], c - d + [0, 0, h - .07], a + d + [0, 0, h - .07]]; self.poly(g, glass, lod=MID); self.poly(g[::-1], glass, lod=MID)
        if collide: self._fence_collide(a, c, h)
    if posts is not None: S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; at = [(np.array([np.interp(t, S, q[:, k]) for k in range(3)]), q[0], q[-1]) for t in posts]
    done = set()
    for p0, a, c in at:
        key = tuple(np.round(p0, 2))
        if key in done: continue
        done.add(key)
        if kind in ("pipe", "glass"):
            self.pipe([p0 - [0, 0, .05], p0 + up], r * .9, mat, n=(n[2], 3, 0), caps=False)
            if flange: w = np.linspace(0, 2 * np.pi, 7)[:-1]; self.poly(p0 + np.c_[np.cos(w) * r * 2.3, np.sin(w) * r * 2.3, np.full(6, .012)], mat, lod=FINE)  # collar where it is set in the stone
        else:
            with self.at(*p0, rot=float(np.degrees(np.arctan2(c[1] - a[1], c[0] - a[0]))), lod=MID) as p: p.box(-.02, .02, -.02, .02, -.05, h, mat, skip="DT")


@method(Part)
def _pickets(self, pts, e, z0, z1, rot, mat, lod=FINE):
    """Many thin square uprights at once."""
    a = np.radians(rot); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); c = np.array([(-e, -e), (e, -e), (e, e), (-e, e)]) @ R; n = len(pts); V, N = [], []
    for k in range(4): A, B = c[k], c[(k + 1) % 4]; d = unit(B - A); q = np.stack([np.c_[pts[:, :2] + v, pts[:, 2] + z] for v, z in ((A, z0), (B, z0), (B, z1), (A, z1))], 1); V.append(q); N.append(np.broadcast_to([d[1], -d[0], 0], q.shape))
    V = np.concatenate(V).reshape(-1, 3); N = np.concatenate(N).reshape(-1, 3); i = np.arange(4 * n)[:, None, None] * 4; self.emit(V, (np.array([[0, 1, 2], [0, 2, 3]])[None] + i).reshape(-1, 3), N, V[:, [0, 2]], mat, lod=lod)


# ---------------------------------------------------------------------------------------------- lamps, pipes, awnings
@method(Part)
def lamp(self, h=2.4, *, kind="globe", mat="bronze_dark", globe=.2, glass="lamp_glow", base=.16, mark=True, collide=True):
    """Lamp standing on the origin. kind: 'globe' (post with a ball), 'lantern' (post with a glazed lantern), 'arms' (three globes on a cross arm).
    The runtime gets its position as a light."""
    hp = h - globe * 2.1 if kind != "lantern" else h - .55; b = base
    self.box(-b, b, -b, b, 0, .06, mat, skip="D", lod=MID); self.revolve(Profile(b * .95, .06).to(b * .95, .12).cyma(-b * .4, .1, True, 3).to(b * .5, hp * .16).torus(.05, .02).to(b * .36, hp * .22).to(b * .27, hp * .9).torus(.04, .018).to(b * .3, hp * .93).cavetto(b * .35, hp * .05, 3).to(b * .65, hp), mat, n=(12, 6, 4))
    if kind == "lantern": self.lantern(0, 0, hp, .13, h - hp, mat, glass); self.mark("light", 0, 0, hp + .25, light="lantern") if mark else None
    else:
        for x in ((0,) if kind == "globe" else (-.42, 0, .42)):
            z = hp + globe * .95 - (.18 if x else 0); t = np.linspace(-np.pi / 2 + .35, np.pi / 2, 8); p = Profile(); p.p = [(np.cos(q) * globe, z + np.sin(q) * globe) for q in t]; p.s = [True] * 8
            with self.at(x) as q: q.revolve(p, glass, n=(14, 8, 5), caps=False); q.revolve(Profile(globe * .5, z - globe * 1.02).to(globe * .55, z - globe * .9), mat, n=(12, 6, 0), lod=MID)
            if x: self.pipe([(0, 0, hp - .25), (x * .6, 0, hp - .32), (x, 0, hp - .2)], .016, mat, n=(6, 3, 0))
            if mark: self.mark("light", x, 0, z, light="globe")
    if collide: self.collide_box(-b, b, -b, b, 0, 1.8)


@method(Part)
def lantern(self, x, y, z, w, h, mat="bronze_dark", glass="lamp_glow", sides=4):
    """Glazed lantern standing on z: tapering panes between corner bars, a small roof and a knob; for posts, wall brackets and ceilings."""
    from .classical import polygon
    lo, hi, r = polygon(w * .72, sides), polygon(w, sides), polygon(w * 1.15, sides); g0, g1, g2 = h * .08, h * .66, h * .70
    with self.at(x, y, z) as p:
        p.extrude(polygon(w * .8, sides), 0, g0, mat, bottom=True, lod=MID); p.extrude(r, g1, g2, mat, bottom=True, top=False, lod=MID); p.revolve(Profile(w * .12, h * .88).torus(h * .1, w * .12).to(.002, h), mat, n=(6, 0, 0), lod=FINE)
        for i in range(sides): j = (i + 1) % sides; p.quad((*lo[i], g0), (*lo[j], g0), (*hi[j], g1), (*hi[i], g1), glass); p.bar([(*lo[i], g0), (*hi[i], g1)], .016, .016, mat, caps=False, lod=FINE); p.poly([(*r[i], g2), (*r[j], g2), (0, 0, h * .92)], mat)


@method(Part)
def wall_lantern(self, *, w=.11, h=.45, out=.22, mat="bronze_dark", glass="lamp_glow", mark=True):
    """Lantern on a wall bracket; origin at the back plate in the wall face."""
    self.box(-.05, .05, -.02, 0, -.12, .12, mat, skip="B", lod=MID); self.pipe([(0, 0, .02), (0, -out * .6, .10), (0, -out, .02)], .011, mat, n=(6, 3, 0)); self.lantern(0, -out, -h * .92, w, h, mat, glass)
    if mark: self.mark("light", 0, -out, -h * .5, light="lantern")


@method(Part)
def downpipe(self, z0, z1, *, x=0.0, mat="copper_brown", r=.05, off=.09, head=True, kind="round", jog=None, shoe=False):
    """Downpipe on a wall at x with a leader head at its top z1 and straps. jog: (z, dy): below height z the pipe stands dy further out, for example over a base course.
    shoe: its foot bends outward at z0 (over a splash_block); otherwise it runs into the ground."""
    y = -off; pts = [(x, y, z1), (x, y, z0)]
    if jog: pts = [(x, y, z1), (x, y, jog[0] + .12), (x, y - jog[1], jog[0] - .05), (x, y - jog[1], z0)]
    if shoe: a, _, c = pts[-1]; b = pts[-1][1]; pts[-1:] = [(a, b, c + .14), (a, b - .13, c + .03)]; self.disc(a, b - .13, c + .03, r * .9, .002, "shadow_void")
    if kind == "round": self.pipe(pts, r, mat, n=(8, 0, 0), caps=False)
    else: self.sweep(pts, Profile(-r, -r * .8).to(r, -r * .8).to(r, r * .8).to(-r, r * .8).to(-r, -r * .8), mat, up=(0, -1, 0), lod=FINE, tol=(0, 0, 0), min_out=(0, 0, 0), caps=False)
    self.box(x - r, x + r, y - r, y + r, z0, z1, mat, skip="TDB", lod=(1,))
    if head:
        a, b, d = r * 2.6, r * 1.3, off + r * 1.6
        self.box(x - a * .8, x + a * .8, -d, 0, z1 - .1, z1 + .24, mat, skip="B", lod=(1,)); self.quad((x - a, -d, z1 + .19), (x + a, -d, z1 + .19), (x + a, 0, z1 + .19), (x - a, 0, z1 + .19), "shadow_void", lod=FINE)
        with self.at(x, 0, z1, lod=FINE) as p:
            p.sweep([(-a, 0), (-a, -d), (a, -d), (a, 0)], Profile(0, 0).to(0, .2).to(.02, .2).to(.02, .24).to(-.05, .24), mat, lod=MID, tol=(0, .01, .1), min_out=(0, 0, 0), caps=False)
            q0 = [(-b, 0, -.16), (-b, -d * .8, -.16), (b, -d * .8, -.16), (b, 0, -.16)]; q1 = [(-a, 0, 0), (-a, -d, 0), (a, -d, 0), (a, 0, 0)]; p.poly([q0[0], q0[3], q0[2], q0[1]], mat, lod=MID)
            for i in range(3): p.quad(q0[i], q0[i + 1], q1[i + 1], q1[i], mat, lod=MID)
    for z in np.arange(z0 + 1.2, z1 - .8, 2.4): yy = y - (jog[1] if jog and z < jog[0] else 0); self.box(x - r * 1.5, x + r * 1.5, yy - r * 1.12, 0, z, z + .035, mat, skip="B", lod=FINE)


@method(Part)
def awning(self, w, d, h, mat="paint_black", *, valance=.2, kind="slope"):
    """Fabric awning on a wall: top edge at z = 0, w wide, d deep, dropping h. kind: slope or barrel."""
    a = w / 2; t = np.linspace(0, 1, 2 if kind == "slope" else 7); y, z = (-d * t, -h * t) if kind == "slope" else (-d * np.sin(t * np.pi / 2), -h * (1 - np.cos(t * np.pi / 2))); L = np.c_[y, z][::-1]; e = np.r_[[(0, -h - valance), (-d, -h - valance)], L]
    for f in (False, True):
        lv = MID if f else ALL; self.grid(np.stack([np.c_[np.full(len(L), -a), L], np.c_[np.full(len(L), a), L]], 0), mat, flip=f, lod=lv); q = [(-a, -d, -h - valance), (a, -d, -h - valance), (a, -d, -h), (-a, -d, -h)]; self.poly(q[::-1] if f else q, mat, lod=lv)
        for s in (-1, 1): r = np.c_[np.full(len(e), s * a), e]; self.poly(r[::-1] if f else r, mat, lod=MID)


@method(Part)
def deck(self, ring, z0, z1, mat="concrete_smooth", *, top=None, under=None, fascia=None, collide=True):
    """Slab with a finished underside: balcony, canopy, bridge deck, porch roof. fascia: Profile round its edge, from z0 up (default plain)."""
    r = np.asarray(ring, float); n = len(r); self.poly(np.c_[r, np.full(n, z1)], top or mat); self.poly(np.c_[r, np.full(n, z0)][::-1], under or mat)
    if fascia: self.sweep(r, fascia, mat, z=z0, closed=True)
    else: self.extrude(r, z0, z1, mat, top=False)
    if collide: self.collide(np.c_[r, np.full(n, z1)], earcut2([r]))
