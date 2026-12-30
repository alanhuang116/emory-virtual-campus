"""Walls as canvases: u runs to the right along the wall, v is the height above the building datum. Openings are cut out, never laid on top.

    w = b.walls([(0, 0), (50, 0), (50, 20), (0, 20)], z1=12.4, mat="marble_white")   # counter-clockwise = seen from outside
    f = w.front                                                                       # one side, a Facade
    f.row(win, v=1.2, n=9, between=(2, 48))                                           # a row of nine windows
    with f.on() as p: p.box(3, 4, -.1, 0, 0, 8, "marble_pink")                        # anything else: x = u, y = into the wall, z = v

Nothing is triangulated before b.save(), so openings, zones and mouldings can be added in any order."""
from __future__ import annotations
import zlib
import numpy as np
from .mesh import _LABEL, ALL, BEVEL, FAR, FINE, MID, WHERE, Part, earcut2, mat_id, prism_mesh, unit
from .shapes import MIN_OUT, TOL


HIGH = 5.0  # windows whose sill is this far above the ground get flat glazing bars


def _cum_unique(v, tol=1e-3):
    v = np.unique(np.round(np.asarray(v, float), 5)); return v[np.r_[True, np.diff(v) > tol]] if len(v) else v


def zipper(lo, hi, za, zb):
    """Strip between two rows of points at heights za and zb that share both ends. Returns points (u, z) and triangles."""
    P = np.r_[np.c_[lo, np.full(len(lo), za)], np.c_[hi, np.full(len(hi), zb)]]; n = len(lo); i = j = 0; T = []
    while i < n - 1 or j < len(hi) - 1:
        if j == len(hi) - 1 or (i < n - 1 and lo[i + 1] <= hi[j + 1]): T.append((i, i + 1, n + j)); i += 1
        else: T.append((i, n + j + 1, n + j)); j += 1
    return P, np.array(T)


class Facade:
    """One straight side of a wall run."""

    def __init__(self, run, i, a, b, u0):
        self.run, self.b, self.i, self.u0 = run, run.b, i, float(u0); self.a, self.e = np.asarray(a, float), np.asarray(b, float); d = self.e - self.a
        self.L = float(np.hypot(*d)); self.dir = d / self.L; self.out = np.array([self.dir[1], -self.dir[0]]); self.rot = float(np.degrees(np.arctan2(d[1], d[0])))
        self.uv0 = run.uv0; self.uvk = run.uvk; self.ops = []; self._zones = []; self.outline = None; self.lines = []; self.marks = []; self.skip = False; self.z0 = self.z1 = 0.0; self.ease = [None, None]  # ease: neighbours with which the start and end corner is rounded off

    # ------------------------------------------------------------ placing things
    def on(self, u=0.0, z=0.0, y=0.0, lod=None):
        """`with f.on() as p:` work on the wall: x = u to the right, y into the wall, z = height above datum."""
        o = self.a + self.dir * u - self.out * y; return self.b.at(o[0], o[1], z, rot=self.rot, uv=(self.u0 + u, z), lod=lod)

    def point(self, u, out=0.0): """Plan position of u on this wall, `out` metres in front of it."""; return self.a + self.dir * u + self.out * out
    def u_of(self, x, y): """Position along this wall of a plan point."""; return float((np.array([x, y]) - self.a) @ self.dir)
    def sym(self, *us): """Positions and their mirror images about the middle of the wall."""; return sorted({round(float(u), 4) for u in us} | {round(self.L - float(u), 4) for u in us})

    def put(self, op, u, v, *, room=None, use=None, floor=None, mirror=False, tint=None):
        """Set one opening: u = its centre, v = height of its sill (bottom edge)."""
        if floor is None: fl = [f for f in self.b.floors if f <= v + .6]; floor = fl[-1] if fl else 0.0
        if room is None: room = zlib.crc32(f"{self.b.slug}/{self.run.name}/{self.i}/{floor:.1f}/{len(self.ops)}".encode())
        x0, x1, z0, z1 = op.bounds()
        if u + x0 < -1e-6 or u + x1 > self.L + 1e-6: raise ValueError(f"{type(op).__name__} at u={u:.2f} sticks out of side {self.i} of '{self.run.name}' (length {self.L:.2f})")
        self.ops.append(dict(op=op, u=float(u), v=float(v), room=room & 255, use=use if use is not None else op.use, floor=floor, mirror=mirror, tint=tint)); return self

    def row(self, op, v, us=None, *, n=None, between=None, first=None, step=None, rooms=1, use=None, floor=None, skip=(), swap=None):
        """A row of equal openings with exceptions. Give centres `us`, or n with `between=(u0, u1)` (even bays), or first + step.
        skip: indices to leave out; swap: {index: other opening}; rooms: how many neighbouring windows look into one room. Returns the centres."""
        if us is None:
            if first is not None: us = [first + k * step for k in range(n)]
            else: a, c = between or (0, self.L); us = [a + (k + .5) * (c - a) / n for k in range(n)]
        for k, u in enumerate(us):
            if k in skip: continue
            o = (swap or {}).get(k, op)
            if o is not None: self.put(o, u, v, room=zlib.crc32(f"{self.b.slug}/{self.run.name}/{self.i}/{v:.1f}/{k // rooms}".encode()), use=use, floor=floor)
        return list(us)

    def grid(self, op, vs, us, *, skip=(), swap=None, **kw):
        """Rows at sill heights vs times centres us. skip: {(row, bay)}, swap: {(row, bay): opening}."""
        for r, v in enumerate(vs): self.row(op, v, us, skip={k for q, k in skip if q == r}, swap={k: o for (q, k), o in (swap or {}).items() if q == r}, **kw)

    def corner(self, end, out):
        """Plan point `out` metres in front of both walls that meet at this wall's start (end=0) or end (end=1)."""
        o = self.run.sides[(self.i + (1 if end else -1)) % len(self.run.sides)]; return (self.e if end else self.a) + (self.out + o.out) * out / max(1 + self.out @ o.out, .3)

    def pier(self, u0, u1, z0, z1, out, *, wrap=(0, 0), mat=None, top=True, name=None, collide=None, tint=None):
        """A piece of the wall that stands `out` metres proud between u0 and u1: pilaster, pedestal, corner strip, shallow bay. Returns its own Walls run, so it
        takes openings, zones and bands like any other wall: .front_side is its front, the sides before and after are the flanks. wrap=(left, right): it goes round the
        corner at that end of the wall and covers this much of the neighbouring wall (u0 = 0 or u1 = L then)."""
        S = self.run.sides; n = len(S); P = []; p, q = S[(self.i - 1) % n], S[(self.i + 1) % n]
        P += [p.point(p.L - wrap[0]), p.point(p.L - wrap[0], out), self.corner(0, out)] if wrap[0] else [self.point(u0), self.point(u0, out)]
        P += [self.corner(1, out), q.point(wrap[1], out), q.point(wrap[1])] if wrap[1] else [self.point(u1, out), self.point(u1)]
        w = Walls(self.b, P, z1, z0, mat or self.run.mat, closed=False, shadow=False, collide=out > .2 if collide is None else collide, lod=ALL if out > .2 else MID, name=name or f"{self.run.name}-pier{len(self.b._walls)}", tint=self.run.tint if tint is None else tint, thrift=self.run.thrift); w.front_side = w.sides[2 if wrap[0] else 1]
        if top:
            back = ([self.e] if wrap[1] else []) + ([self.a] if wrap[0] else []); ring = np.array(P + back)
            for l in w.levels: self.b.poly(np.c_[ring, np.full(len(ring), z1)], mat or self.run.mat, lod=(l,))
        return w

    def recess(self, op, u, v, *, margin=.12, mat=None, name=None):
        """Cut a deep recess with `op` (a Void or any Opening without filling; its depth says how deep) and return the wall at its back as a new Facade,
        so that doors, windows and mouldings can be set there. The middle of the recess is at u = back.L / 2; heights stay heights above the datum."""
        self.put(op, u, v); self.ops[-1]["blind"] = op.depth <= .8; x0, x1, z0, z1 = op.bounds(); q = [self.point(u + x0 - margin, -op.depth), self.point(u + x1 + margin, -op.depth)]
        w = Walls(self.b, q, v + z1 + margin, v + z0 - margin, mat or self.run.mat, closed=False, name=name or f"{self.run.name}-recess{len(self.b._walls)}", shadow=False, tint=self.run.tint, collide=op.passage, thrift=self.run.thrift)
        if op.depth <= .8: w.sunk = op.depth + (self.run.sunk or 0.0)
        if op.passage and op.depth >= .5 and self.run.collide:      # floor and cheeks of an open passage carry too
            with self.on(u, v) as p:
                D = op.depth; p.collide_quad((x0, 0, z0), (x1, 0, z0), (x1, D, z0), (x0, D, z0))
                for x in (x0, x1): p.collide_quad((x, 0, z0), (x, D, z0), (x, D, z1), (x, 0, z1))
        return w[0]

    def zone(self, z0, z1, mat, tint=None):
        """Another material between two heights (base course, frieze...). Later zones win."""
        self._zones.append((float(z0), float(z1), mat, tint)); return self

    def gable(self, *pts):
        """Raise the top edge: points (u, z) from left to right, for example f.gable((L/2, 11)) for a simple gable."""
        self.outline = list(pts); return self

    # ------------------------------------------------------------ building the surface
    def _mat_at(self, z, l):
        m, t = self.run.mat, self.run.tint
        for a, c, mm, tt in self.run._zones + self._zones:
            if a <= z < c and (l < 2 or c - a > .5): m, t = mm, tt
        return m, t

    def _concave(self):
        """Is the wall corner at the start or end an inner corner?"""
        s = self.run.sides; n = len(s); r = []
        for k, other in ((0, self.i - 1), (1, self.i + 1)):
            if not self.run.closed and not 0 <= other < n: r.append(False); continue
            o = s[other % n]; c = o.dir[0] * self.dir[1] - o.dir[1] * self.dir[0]; r.append((c if k == 0 else -c) < -.2)
        return r

    def _ease_at(self, z, end):
        """Width taken off the outer corner at the start (0) or end (1) of this wall at this height: as much as the softer of both stones asks for."""
        o = self.ease[end]; return 0.0 if o is None or z > self.z1 else min(BEVEL.get(mat_id(s._mat_at(z, 0)[0]), 0.0) for s in (self, o)) * self.b.bevel

    def _arrises(self):
        """Which openings get an eased edge toward the wall: those near the ground in stone walls, unless a neighbour or the corner is too close."""
        C = [(o, *o["op"].cell(0)) for o in self.ops]; C = [(o, o["u"] + (a if not o["mirror"] else -c), o["u"] + (c if not o["mirror"] else -a), o["v"] + d, o["v"] + e) for o, a, c, d, e in C]
        for o, x0, x1, z0, z1 in C:
            r = o["op"].arris(self._mat_at(o["v"] + .5 * o["op"].h, 0)[0], self._high(o)) * self.b.bevel; o["arris"] = 0.0
            if not r or x0 < 3 * r or x1 > self.L - 3 * r or any(q is not o and min(b, x1 + r) - max(a, x0 - r) > 1e-3 and min(d, z1 + r) - max(c, z0 - r) > 1e-3 for q, a, b, c, d in C): continue
            o["arris"] = r

    def _high(self, o): """Is this opening so high up that its joinery is drawn flat?"""; return bool(o["v"] - np.nanmax(self.ground) > HIGH)

    def _corner_strip(self):
        """The narrow strip on the rounded corner at the start of this wall."""
        g = self.ease[0]; lo, hi = min(self.z0, g.z0), self.z1; zs = _cum_unique([lo, hi] + [z for a, c, *_ in self.run._zones + self._zones + g._zones for z in (a, c) if lo < z < hi]); q = self.a
        for a, c in zip(zs[:-1], zs[1:]):
            m = (a + c) / 2; r = self._ease_at(m, 0); mat, tint = self._mat_at(m, 0)
            if not r: continue
            A, B = q - g.dir * r, q + self.dir * r; N = np.array([[*g.out, 0], [*self.out, 0], [*self.out, 0], [*g.out, 0]])
            with self.b.at(uv=(self.uv0 + [self.u0, 0]) * self.uvk) as p: p.emit([(*A, a), (*B, a), (*B, c), (*A, c)], [[0, 1, 2], [0, 2, 3]], N, np.array([(-r * .7, a), (r * .7, a), (r * .7, c), (-r * .7, c)]) * self.uvk, mat, tint, lod=FINE)

    def cheap(self, l):
        """Is this wall a closed face with painted openings at level l? thrift=True: in the middle and far stage, "far": in the far one only."""
        t = self.run.thrift or getattr(self.b, "thrift", False); return bool(l and t and (t != "far" or l == 2))

    def surface(self, l, only=None, soft=False):
        """Cells of the wall at level l: yields (points (u, z), triangles, material, tint). soft: leave room for eased corners and arrises."""
        ops = []
        for o in self.ops:
            if only is not None and not only(o["op"]) or self.cheap(l) and (o["op"].paintable or o.get("blind") and (l == 2 or getattr(self.b, "thrift", False) not in (False, None, "far"))): continue
            c = o["op"].cell(l)
            if c is not None:
                e = o.get("arris", 0.0) if soft else 0.0; c = (c[0] - e, c[1] + e, c[2] - (e if o["op"].foot_edge else 0), c[3] + (e if o["op"].flat_head else 0))
                ops.append((o, o["u"] + (c[0] if not o["mirror"] else -c[1]), o["u"] + (c[1] if not o["mirror"] else -c[0]), o["v"] + c[2], o["v"] + c[3]))
        z0, z1 = self.z0, self.z1; roof = [(0.0, z1)] + [(float(u), float(z)) for u, z in (self.outline or [])] + [(self.L, z1)]; zmax = max(z for _, z in roof)
        zs = [z0, z1, zmax] + [z for *_, a, c in ops for z in (a, c)] + [z for a, c, *_ in self.run._zones + self._zones if l < 2 or c - a > .5 for z in (a, c)]
        if l == 0: zs += self.lines + self.run.lines
        if soft: zs += [z for g in self.ease if g is not None for a, c, *_ in g._zones for z in (a, c)]
        zs = _cum_unique([z for z in zs if z0 - 1e-6 <= z <= zmax + 1e-6]); ap = 0.0 if l == 0 else (.004 if l == 1 else .015)
        bad = [(o, q) for k, o in enumerate(ops) for q in ops[k + 1:] if min(o[2], q[2]) - max(o[1], q[1]) > 2e-3 and min(o[4], q[4]) - max(o[3], q[3]) > 2e-3]
        if bad and l == 0: o, q = bad[0]; raise ValueError(f"openings overlap on side {self.i} of '{self.run.name}': u={o[0]['u']:.2f} v={o[0]['v']:.2f} and u={q[0]['u']:.2f} v={q[0]['v']:.2f}")
        marks = []
        for a, c in zip(zs[:-1], zs[1:]): m = (a + c) / 2; marks.append(sorted((x0, x1) for _, x0, x1, b, t in ops if b < m < t))
        extra = [] if l else self.marks + [q for on, s in zip(self._concave(), (0, 1)) if on for q in ((.35, 1.2) if s == 0 else (self.L - .35, self.L - 1.2)) if 0 < q < self.L]
        poly = None
        if self.outline:
            from shapely.geometry import Polygon, box
            poly = Polygon([(0, z0), (self.L, z0)] + roof[::-1])
        for k, (a, c) in enumerate(zip(zs[:-1], zs[1:])):
            mat, tint = self._mat_at((a + c) / 2, l); iv = marks[k]; m = (a + c) / 2; lo, hi = (self._ease_at(m, 0), self.L - self._ease_at(m, 1)) if soft else (0.0, self.L); edges = [lo] + [q for x0, x1 in iv for q in (max(x0, lo), min(x1, hi))] + [hi]
            solid_row = not iv; same = lambda q: 0 <= q < len(marks) and self._mat_at((zs[q] + zs[q + 1]) / 2, l) == (mat, tint)
            for ua, ub in zip(edges[0::2], edges[1::2]):
                if ub - ua < 1e-4: continue
                brk = lambda q: [ua] + _cum_unique([x for iv2 in (marks[q] if 0 <= q < len(marks) else []) for x in iv2 if ua + 1e-3 < x < ub - 1e-3] + [x for x in extra if ua + 1e-2 < x < ub - 1e-2]).tolist() + [ub]
                za, zb = (a - (ap if same(k - 1) else 0), c + (ap if same(k + 1) else 0)) if solid_row and ap else (a, c)  # overlap a little instead of matching corners
                if poly is not None and c > z1 + 1e-6:
                    g = poly.intersection(box(ua, a, ub, c))
                    for q in getattr(g, "geoms", [g]):
                        if q.geom_type == "Polygon" and q.area > 1e-5: r = np.array(q.exterior.coords)[:-1]; r = r if q.exterior.is_ccw else r[::-1]; yield r, earcut2([r]), mat, tint
                    continue
                if l: P, T = zipper([ua, ub], [ua, ub], za, zb)
                else: P, T = zipper(brk(k - 1), brk(k + 1), a, c)
                yield P, T, mat, tint

    def build(self, l):
        b = self.b
        if self.skip: return
        if l == 2 and self.cheap(2) or l and getattr(b, "thrift", False) not in (False, None, "far"): return self._thrifty(l)
        _LABEL.append(f"wall surface '{self.run.name.split('-')[0]}'")
        if l == 0: self._arrises(); self._corner_strip() if self.ease[0] is not None else None
        with self.on() as p:
            for P, T, mat, tint in self.surface(l, soft=l == 0): p.emit(np.c_[P[:, 0], np.zeros(len(P)), P[:, 1]], T, np.broadcast_to([0, -1.0, 0], (len(P), 3)), (P + self.uv0) * self.uvk, mat, tint, lod=(l,))
            if self.run.thick and self.run.inner:
                for P, T, mat, tint in self.surface(l): p.emit(np.c_[P[:, 0], np.full(len(P), self.run.thick), P[:, 1]], T[:, ::-1], np.broadcast_to([0, 1.0, 0], (len(P), 3)), P * [-1, 1], self.run.inner, tint, lod=(l,))
            for o in self.ops:
                if WHERE is not None: _LABEL[-1] = f"{type(o['op']).__name__} {o['op'].w:g} x {o['op'].h:g} in '{self.run.name.split('-')[0]}'"
                m, t = self._mat_at(o["v"] + .5 * o["op"].h, l); t = 128 if t is None else t; part = o["op"].painted(m, t, l) if l and self.run.thrift and (self.run.thrift != "far" or l == 2) and o["op"].paintable else o["op"].part(m, t, flat=self._high(o), arris=o.get("arris", 0.0))
                p.put(part, o["u"], 0, o["v"], mirror=o["mirror"], room=o["room"], use=o["use"], floor=o["floor"], tint=o["tint"], lod=(l,), col=l == self.run.levels[0], marks=l == self.run.levels[0])
        _LABEL.pop()


    def _thrifty(self, l):
        """Middle and far stage of a thrifty building: closed walls (once, for both), windows and doors as flat pictures on them (for each its own; with thrift="one" the same)."""
        b = self.b; one = b.thrift == "one"; back = self.run.sunk  # back: depth of the shallow recess this wall is the back of; it is left out, its openings move forward
        if one and l == 1: return
        with self.on() as p:
            if l == 2 and back is None:
                for P, T, mat, tint in self.surface(2):
                    p.emit(np.c_[P[:, 0], np.zeros(len(P)), P[:, 1]], T, np.broadcast_to([0, -1.0, 0], (len(P), 3)), P, mat, tint, lod=(2,))
                    if self.run.thick and self.run.inner: p.emit(np.c_[P[:, 0], np.full(len(P), self.run.thick), P[:, 1]], T[:, ::-1], np.broadcast_to([0, 1.0, 0], (len(P), 3)), P * [-1, 1], self.run.inner, tint, lod=(2,))
            for o in self.ops:
                if o.get("blind"): continue
                m, t = self._mat_at(o["v"] + .5 * o["op"].h, l); t = 128 if t is None else t; y = -(back or 0.0); kw = dict(mirror=o["mirror"], room=o["room"], use=o["use"], floor=o["floor"], tint=o["tint"], lod=(l,), col=False, marks=False)
                if l == 2 and not o["op"].lod2: continue
                if o["op"].paintable:
                    keep = b.geo[l]
                    if b.thrift: b.geo[l] = b.exact[l]
                    try: p.put(o["op"].painted(m, t, 3 if one else l), o["u"], y, o["v"], **kw)
                    finally: b.geo[l] = keep
                elif l == 2 and back is None: p.put(o["op"].part(m, t, flat=True), o["u"], 0, o["v"], **kw)


class Walls:
    """A run of walls along a plan path, counter-clockwise round the building. Made by b.walls()."""

    def __init__(self, b, path, z1, z0=None, mat="marble_white", *, closed=True, name=None, tint=None, thick=0.0, inner=None, shadow=True, collide=True, below=.45, lod=ALL, uv0=(0, 0), uvk=(1, 1), thrift=False):
        self.thrift = thrift; self.sunk = None; self.uv0 = np.asarray(uv0, float); self.uvk = np.asarray(uvk, float); pts = np.asarray(path, float); pts = pts[:-1] if closed and np.linalg.norm(pts[0] - pts[-1]) < 1e-6 else pts
        if closed and (np.roll(pts[:, 1], -1) * pts[:, 0] - np.roll(pts[:, 0], -1) * pts[:, 1]).sum() < 0: raise ValueError(f"walls '{name}': go round the building counter-clockwise")
        self.b, self.pts, self.closed, self.mat, self.tint, self.thick, self.inner, self.shadow, self.collide, self.levels = b, pts, closed, mat, tint, thick, inner, shadow, collide, lod
        self.name = name or f"walls{len(b._walls)}"; self._zones = []; self.lines = []; self._bands = []; m = len(pts) if closed else len(pts) - 1; u = 0.0; self.sides = []
        for i in range(m): f = Facade(self, i, pts[i], pts[(i + 1) % len(pts)], u); u += f.L; self.sides.append(f)
        for i, f in enumerate(self.sides):
            g = b.ground_along(f.a, f.e); f.z0 = float(z0 if np.isscalar(z0) else z0[i]) if z0 is not None else float(np.nanmin(g)) - below; f.ground = g; f.z1 = float(z1 if np.isscalar(z1) else z1[i])
        self.z1 = max(f.z1 for f in self.sides); self.z0 = min(f.z0 for f in self.sides); b._walls.append(self)

    # ------------------------------------------------------------ finding sides
    def __getitem__(self, i): return self.sides[i]
    def __iter__(self): return iter(self.sides)
    def __len__(self): return len(self.sides)
    def facing(self, which, tol=20):
        """All sides that look 'front' (-y), 'back', 'left' or 'right' in the building frame, or toward an angle in degrees (0 = +x)."""
        want = {"front": -90, "right": 0, "back": 90, "left": 180}.get(which, which); w = np.radians(want); return [f for f in self.sides if f.out @ [np.cos(w), np.sin(w)] > np.cos(np.radians(tol))]
    def _one(self, which): s = self.facing(which); return max(s, key=lambda f: f.L)
    front = property(lambda s: s._one("front"), doc="Longest side facing you."); back = property(lambda s: s._one("back")); left = property(lambda s: s._one("left")); right = property(lambda s: s._one("right"))
    def near(self, x, y):
        """The side closest to a plan point."""
        def d(f): t = np.clip((np.array([x, y]) - f.a) @ f.dir, 0, f.L); return np.hypot(*(f.a + f.dir * t - [x, y]))
        return min(self.sides, key=d)

    # ------------------------------------------------------------ things that go all round
    def zone(self, z0, z1, mat, tint=None): """Another material between two heights on every side."""; self._zones.append((float(z0), float(z1), mat, tint)); return self

    def route(self, sides=None, gaps=(), breaks=()):
        """Plan paths along the wall faces. sides: indices or Facades (default all); gaps: (side, u0, u1) left out; breaks: (side, u0, u1, out)
        where the path steps forward, for example round pilasters. Returns [(points, closed)]."""
        ix = [s.i if isinstance(s, Facade) else s for s in sides] if sides is not None else [f.i for f in self.sides]; g = {}; br = {}
        for s, a, c in gaps: g.setdefault(s.i if isinstance(s, Facade) else s, []).append((a, c))
        for s, a, c, o in breaks: br.setdefault(s.i if isinstance(s, Facade) else s, []).append((a, c, o))
        whole = self.closed and len(ix) == len(self.sides) and not g; out = []; cur = []
        for k, i in enumerate(ix):
            f = self.sides[i]; joined = bool(cur) and (np.linalg.norm(cur[-1] - f.a) < 1e-4 or (k > 0 and ix[k - 1] == (i - 1) % len(self.sides) and thro))
            if cur and not joined: out.append(cur); cur = []
            ev = sorted([(a, "g", c, 0) for a, c in g.get(i, [])] + [(a, "b", c, o) for a, c, o in br.get(i, [])])
            thro = False
            if not joined: cur.append(f.a)
            nx = ix[(k + 1) % len(ix)] if k + 1 < len(ix) or self.closed else None; on = lambda i, u, o: any(abs(a - u) < 1e-4 and abs(q - o) < 1e-6 for a, c, q in br.get(i, [])); pv = ix[k - 1] if k or self.closed else None
            for a, kind, c, o in ev:
                if kind == "b":
                    thro = c > f.L - 1e-4 and nx == (i + 1) % len(self.sides) and on(nx, 0.0, o); came = a < 1e-4 and pv == (i - 1) % len(self.sides) and any(abs(cc - self.sides[pv].L) < 1e-4 and abs(q - o) < 1e-6 for _, cc, q in br.get(pv, []))
                    if came and len(cur) == 1: cur = []  # the run starts on a corner that steps forward
                    for p in ([f.corner(0, o)] if came else [f.point(a), f.point(a, o)]) + ([f.corner(1, o)] if thro else [f.point(c, o), f.point(c)]):
                        if not cur or np.linalg.norm(p - cur[-1]) > 1e-5: cur.append(p)
                else:
                    if a > 1e-4: cur.append(f.point(a)); out.append(cur)
                    cur = [f.point(min(c, f.L))]
            if not thro and np.linalg.norm(cur[-1] - f.e) > 1e-4: cur.append(f.e)
        if len(cur) > 1: out.append(cur)
        if whole: r = np.array(out[0]); return [(r[:-1] if np.linalg.norm(r[0] - r[-1]) < 1e-4 else r, True)]
        if self.closed and len(out) > 1 and np.linalg.norm(out[-1][-1] - out[0][0]) < 1e-4: out[0] = out.pop() + out[0][1:]  # runs through the first corner
        return [(np.array(o), False) for o in out if len(o) > 1]

    def band(self, z, profile, mat, *, sides=None, gaps=(), breaks=(), out=0.0, lod=ALL, tint=None, tol=TOL, min_out=MIN_OUT, across=False):
        """A moulding round the building with its lower edge at height z: belt course, water table, cornice, pilaster entablature. It stops by itself at doors, windows
        and passages in its way (across=True: it runs on in front of them)."""
        pr = profile.moved(out) if out else profile; self._bands.append(dict(z=z, pr=pr, mat=mat, sides=sides, gaps=tuple(gaps), breaks=tuple(breaks), lod=lod, tint=tint, tol=tol, min_out=min_out, across=across, frame=(self.b._M, self.b._uv)))
        ab = profile.ab; self.lines += [z + float(ab[:, 1].min()) - .02, z + float(ab[:, 1].max()) + .02]
        if profile.depth > .2: self.lines.append(z + float(ab[:, 1].min()) - .02 - profile.depth * 1.4)
        return self

    def _draw_bands(self):
        """Bands wait for the openings, so that they can stop at them."""
        for q in self._bands:
            a = q["pr"].ab[:, 1]; z0, z1 = q["z"] + a.min(), q["z"] + a.max(); g = list(q["gaps"]); on = None if q["sides"] is None else {s.i if isinstance(s, Facade) else s for s in q["sides"]}
            if not q["across"]:
                for f in self.sides:
                    for o in f.ops if on is None or f.i in on else ():
                        if min(z1, o["v"] + o["op"].h) - max(z0, o["v"]) < .3 * (z1 - z0): continue  # only brushes past, like a belt course under a row of sills
                        s = o["op"].span(z0 - o["v"], z1 - o["v"])
                        if s is not None and not any((k.i if isinstance(k, Facade) else k) == f.i and u0 < o["u"] < u1 for k, u0, u1 in q["gaps"]): g.append((f.i, max(0.0, o["u"] + s[0]), min(f.L, o["u"] + s[1])))
            self.b._push(); self.b._M, self.b._uv = q["frame"]
            try:
                for path, closed in self.route(q["sides"], g, q["breaks"]): self.b.sweep(path, q["pr"], q["mat"], z=q["z"], closed=closed, lod=q["lod"], tint=q["tint"], tol=q["tol"], min_out=q["min_out"])
            finally: self.b._pop()

    def quoins(self, z0, z1, mat, *, corners=None, h=.35, long=.62, short=.36, out=.03, gap=.0, lod=MID, tint=None):
        """Corner blocks, alternating long and short, from z0 to z1 on the outer corners (or the listed corner numbers)."""
        n = len(self.pts); rows = max(1, int(round((z1 - z0) / h))); hh = (z1 - z0) / rows
        for c in (corners if corners is not None else range(n)):
            if not self.closed and c in (0, n - 1): continue
            f0, f1 = self.sides[c - 1], self.sides[c]
            if corners is None and f0.dir[0] * f1.dir[1] - f0.dir[1] * f1.dir[0] < .2: continue
            for k in range(rows):
                a, d = (long, short) if k % 2 else (short, long); za, zb = z0 + k * hh + gap / 2, z0 + (k + 1) * hh - gap / 2; q = self.pts[c]
                m = q + (f0.out + f1.out) * out / max(1 + f0.out @ f1.out, .3); ring = [q - f0.dir * a, q - f0.dir * a + f0.out * out, m, q + f1.dir * d + f1.out * out, q + f1.dir * d, q]
                tn = (128 if tint is None else tint) + zlib.crc32(f"{c}/{k}".encode()) % 13 - 6  # every block a little different
                self.b.extrude(ring, za, zb, mat, bottom=True, tint=tn, lod=lod, tol=(0, 0, 0), skip=(4, 5))
        return self

    # ------------------------------------------------------------ output
    def _ease(self):
        """Find the outer corners that are rounded off at LOD0 (stone, plaster and concrete only, see BEVEL in mesh.py)."""
        if self.b.flat or not self.b.bevel or 0 not in self.levels: return
        for i, f in enumerate(self.sides):
            g = self.sides[i - 1]
            if (not self.closed and i == 0) or g.skip or f.skip or min(f.L, g.L) < .06 or g.dir[0] * f.dir[1] - g.dir[1] * f.dir[0] < .4 or abs(g.z1 - f.z1) > 1e-3: continue
            if any(o["u"] + o["op"].bounds()[0] < .05 for o in f.ops) or any(o["u"] + o["op"].bounds()[1] > g.L - .05 for o in g.ops): continue
            f.ease[0] = g; g.ease[1] = f

    def finish(self):
        b = self.b; self._ease(); self._draw_bands()
        for f in self.sides:
            top = f.z1; lo = float(np.nanmin(f.ground)); f.lines += [top - .25, top - .9, lo + .35, lo + 1.2]
            for l in self.levels: f.build(l)
            if self.collide and not f.skip:
                with f.on() as p:
                    for P, T, *_ in f.surface(2, only=lambda o: o.passage): p.collide(np.c_[P[:, 0], np.zeros(len(P)), P[:, 1]], T)
        if self.shadow and self.closed: b.shadow(*prism_mesh(self.pts, self.z0, min(f.z1 for f in self.sides)))
