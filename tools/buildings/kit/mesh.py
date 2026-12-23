"""Multi-level geometry container: everything the kit draws ends up in a Part.

Conventions, everywhere in the kit
  * Metres. Right-handed local frames: x to the right, y away from you (into the wall), z up, as if you stood in front of
    the thing you are modelling. "Out of the wall" is therefore -y.
  * Polygons run counter-clockwise when seen from outside.
  * Three levels of detail live side by side. `lod=` takes ALL, FINE (0), MID (0+1), COARSE (1+2), FAR (2) or any tuple.
  * Vertex data as the shader reads it: tint 128 = neutral, lower darker and cooler, higher lighter and warmer; seed on walls and
    roofs is one value per building; glass is different: seed = one value per room, tint = what the room is used for (ROOM_USE).
"""
from __future__ import annotations
import difflib, json, os, sys
from contextlib import contextmanager
import numpy as np

ALL, FINE, MID, COARSE, FAR = (0, 1, 2), (0,), (0, 1), (1, 2), (2,)
_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("EMORY_ROOT") or os.path.abspath(os.path.join(_HERE, "..", "..", ".."))  # EMORY_ROOT: the kit is run from a copy outside the project
_MJ = json.load(open(os.path.join(ROOT, "tools", "buildings", "materials.json"), encoding="utf8"))
MAT = {m["name"]: m["id"] for m in _MJ}
MAT_NAME = {m["id"]: m["name"] for m in _MJ}
MAT_KIND = {m["id"]: m["kind"] for m in _MJ}
GLASS = frozenset(i for i, k in MAT_KIND.items() if k == "glass")
_GLASS = np.array(sorted(GLASS))
#: materials whose edges are worked stone, plaster or concrete: at LOD0 the kit takes a small bevel (metres) off every edge that catches light
BEVEL = {MAT[n]: r for r, names in ((.012, "marble_slab marble_calico marble_mixed marble_white marble_grey marble_pink marble_pale_rose limestone step_stone terracotta_cream"), (.014, "granite granite_ashlar rubble_stone"),
                                    (.010, "stucco_cream stucco_white stucco_tan stucco_grey"), (.016, "concrete_cast concrete_smooth concrete_white concrete_formed concrete_panel concrete_mauve precast_panel step_concrete")) for n in names.split() if n in MAT}
BEVEL_HIGH = 7.5  # metres above the ground from which on nobody can see it
#: glass tint = use of the room behind it (convention of the shader, see docs/buildings/KIT.md)
ROOM_USE = {"office": 10, "classroom": 30, "lab": 50, "library": 70, "lobby": 90, "atrium": 90, "stair": 90, "bedroom": 110, "church": 150, "hall": 150, "unspecified": 128}


def mat_id(m) -> int:
    """Material name (or number) to id; a typo gives a helpful error."""
    if isinstance(m, (int, np.integer)): return int(m)
    if m in MAT: return MAT[m]
    raise KeyError(f"unknown material '{m}', did you mean {difflib.get_close_matches(m, MAT, 3)}? See tools/buildings/materials.json")


def use_id(u) -> int:
    """Room use (name or number) to the glass tint."""
    if isinstance(u, (int, np.integer)): return int(u)
    if u in ROOM_USE: return ROOM_USE[u]
    raise KeyError(f"unknown room use '{u}', one of {sorted(ROOM_USE)}")


def unit(v):
    v = np.asarray(v, float); n = np.linalg.norm(v, axis=-1, keepdims=True); return v / np.where(n < 1e-12, 1, n)


def newell(P):
    """Normal of a planar polygon, length = 2 x area."""
    Q = np.roll(P, -1, 0); return np.array([((P[:, 1] - Q[:, 1]) * (P[:, 2] + Q[:, 2])).sum(), ((P[:, 2] - Q[:, 2]) * (P[:, 0] + Q[:, 0])).sum(), ((P[:, 0] - Q[:, 0]) * (P[:, 1] + Q[:, 1])).sum()])


def earcut2(rings, h=None):
    """Triangulate a 2-D polygon given as [outer, hole, hole...]; returns index triples, counter-clockwise. Points on a straight line are left out;
    h (one height per point) keeps those whose height is not on the line as well."""
    import mapbox_earcut as me
    V = np.vstack([np.asarray(r, float) for r in rings]); ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
    if len(V) == 3: T = np.array([[0, 1, 2]])
    else: T = np.asarray(me.triangulate_float64(V, ends), np.int64).reshape(-1, 3)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; s = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    T = T[np.abs(s) > 1e-12]; s = s[np.abs(s) > 1e-12]; T[s < 0] = T[s < 0][:, ::-1]
    if h is not None and len(T):
        for k in np.setdiff1d(np.arange(len(V)), T):
            I, J = T.ravel(), T[:, [1, 2, 0]].ravel(); d = V[J] - V[I]; q = V[k] - V[I]; L = (d * d).sum(1); t = (q * d).sum(1) / L; off = np.abs(q[:, 0] * d[:, 1] - q[:, 1] * d[:, 0]) / np.sqrt(L)
            on = np.flatnonzero((t > 1e-6) & (t < 1 - 1e-6) & (off < 1e-5))
            if not len(on) or np.abs(h[k] - (h[I[on]] * (1 - t[on]) + h[J[on]] * t[on])).max() < 5e-4: continue
            new = []
            for e in on: r, c = divmod(int(e), 3); a, b, o = T[r][c], T[r][(c + 1) % 3], T[r][(c + 2) % 3]; new += [(a, k, o), (k, b, o)]
            T = np.vstack([np.delete(T, np.unique(on // 3), 0), new])
    return T


class Geo:
    """Growable vertex and index arrays for one level of detail."""
    __slots__ = ("P", "N", "T", "E", "I", "n", "m")

    def __init__(self): self.P, self.N, self.T, self.E, self.I = [], [], [], [], []; self.n = self.m = 0

    def add(self, P, N, T, E, I):
        self.P.append(P); self.N.append(N); self.T.append(T); self.E.append(E); self.I.append(np.asarray(I, np.int64) + self.n); self.n += len(P); self.m += len(I)

    def arrays(self):
        if not self.P: return np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 2)), np.zeros((0, 4), np.uint8), np.zeros((0, 3), np.int64)
        return np.concatenate(self.P), np.concatenate(self.N), np.concatenate(self.T), np.concatenate(self.E), np.concatenate(self.I)

    def larger(self, least, also=None):
        """A copy without the pieces smaller than `least` metres, plus everything of another one."""
        g = Geo(); k = 0
        for q, small in ((self, least), (also, 0)):
            if q is None: continue
            k = 0
            for P, N, T, E, I in zip(q.P, q.N, q.T, q.E, q.I):
                if len(P) and np.ptp(P, 0).max() >= small: g.add(P, N, T, E, I - k)
                k += len(P)
        return g


#: `python <script> --where` lists which lines of the script cost how many triangles
WHERE: dict | None = {} if "--where" in sys.argv else None
_LABEL: list[str] = []


def _count(level, n):
    if _LABEL: k = _LABEL[-1]
    else:
        f = sys._getframe(2)
        while f and os.path.dirname(f.f_code.co_filename).endswith("kit"): f = f.f_back
        k = f"line {f.f_lineno} ({f.f_code.co_name})" if f else "?"
    WHERE.setdefault(k, [0, 0, 0])[level] += n


class Part:
    """Geometry in one local frame, three levels of detail, plus collision, shadow proxy and named points."""

    main = False  # True for the Building itself
    flat = False  # joinery without depth, for windows high above the ground
    bevel = 1.0  # factor on the bevels of stone edges at LOD0; 0 switches them off

    def __init__(self, seed=0):
        self.geo = [Geo(), Geo(), Geo()]; self.col = Geo(); self.shd = Geo(); self.points: list[dict] = []
        self._M = np.eye(4)[:3]; self._uv = np.zeros(2); self._floor = 0.0; self._seed = int(seed) & 255; self._room = 0; self._tint = 128; self._use = 128; self._levels = ALL; self._stack = []

    # ------------------------------------------------------------------ frames
    _STATE = ("_M", "_uv", "_floor", "_seed", "_room", "_tint", "_use", "_levels")
    def _push(self): self._stack.append([getattr(self, k) for k in self._STATE])
    def _pop(self):
        for k, v in zip(self._STATE, self._stack.pop()): setattr(self, k, v)

    @contextmanager
    def at(self, x=0.0, y=0.0, z=0.0, rot=0.0, *, mirror=False, scale=1.0, tilt=None, seed=None, room=None, use=None, tint=None, floor=None, uv=None, lod=None):
        """Work in a moved frame: `with p.at(3, 0, 1.2, rot=90): p.box(...)`.  rot turns counter-clockwise seen from above.
        `tilt=(ax, ay)` leans the frame about its x and y axis; `mirror` flips x. For glass inside: `floor` = height of the storey floor,
        `room` = random number of the room, `use` = what the room is for (see ROOM_USE)."""
        self._push(); a = np.radians(rot); c, s = np.cos(a), np.sin(a); L = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]) * scale
        if tilt is not None:
            tx, ty = np.radians(tilt); L = L @ np.array([[1, 0, 0], [0, np.cos(tx), -np.sin(tx)], [0, np.sin(tx), np.cos(tx)]]) @ np.array([[np.cos(ty), 0, np.sin(ty)], [0, 1, 0], [-np.sin(ty), 0, np.cos(ty)]])
        if mirror: L = L @ np.diag([-1.0, 1, 1])
        M = np.empty((3, 4)); M[:, :3] = self._M[:, :3] @ L; M[:, 3] = self._M[:, :3] @ [x, y, z] + self._M[:, 3]; self._M = M
        self._uv = self._uv + ([x, z] if uv is None else uv)
        if seed is not None: self._seed = int(seed) & 255
        if room is not None: self._room = int(room) & 255
        if use is not None: self._use = use_id(use)
        if tint is not None: self._tint = int(np.clip(tint, 0, 255))
        if floor is not None: self._floor = float(floor)
        if lod is not None: self._levels = tuple(l for l in self._levels if l in lod)
        try: yield self
        finally: self._pop()

    @contextmanager
    def lod(self, levels):
        """Everything inside goes only to these levels of detail."""
        self._push(); self._levels = tuple(l for l in self._levels if l in levels)
        try: yield self
        finally: self._pop()

    def to_part(self, P):
        """Current local coordinates to the frame of this part."""
        P = np.asarray(P, float); return P @ self._M[:, :3].T + self._M[:, 3]

    def edge(self, mat, x=0.0, y=0.0, z=0.0):
        """Width of the bevel on a stone edge at this point of the current frame; 0 for other materials and high above the ground."""
        if self.flat or not self.bevel or 0 not in self._levels: return 0.0
        r = BEVEL.get(mat if type(mat) is int else mat_id(mat), 0.0) * self.bevel
        if r and self.main: p = self._M[:, :3] @ (x, y, z) + self._M[:, 3]; r = 0.0 if p[2] - self.ground(p[0], p[1]) > BEVEL_HIGH else r
        return r

    # ------------------------------------------------------------------ raw output
    def emit(self, P, I, N, UV, mat, tint=None, seed=None, lod=ALL, uv_done=False):
        """Lowest level: vertices with normals and uv in the current frame. Most code should use the shapes below.
        tint and seed default to the wall values of the frame, or to room use and room number when the material is glass."""
        lv = [l for l in lod if l in self._levels]
        if not lv or len(I) == 0: return
        P = np.asarray(P, float); L = self._M[:, :3]; W = P @ L.T + self._M[:, 3]; NW = unit(np.asarray(N, float) @ L.T); I = np.asarray(I, np.int64)
        if np.linalg.det(L) < 0: I = I[:, ::-1]
        T = np.asarray(UV, float) + (0 if uv_done else self._uv); E = np.empty((len(P), 4), np.uint8)
        E[:, 0] = mat if np.ndim(mat) else mat_id(mat); g = np.isin(E[:, 0], _GLASS)
        if self._floor and g.any(): T = T - np.c_[np.zeros(len(P)), g * self._floor]
        E[:, 1] = np.where(g, self._use, self._tint) if tint is None else np.clip(tint, 0, 255); E[:, 2] = np.where(g, self._room, self._seed) if seed is None else np.asarray(seed) & 255; E[:, 3] = 255
        for l in lv: self.geo[l].add(W, NW, T, E, I)
        if WHERE is not None and self.main: [_count(l, len(I)) for l in lv]

    def put(self, other: "Part", x=0.0, y=0.0, z=0.0, rot=0.0, *, mirror=False, room=None, use=None, tint=None, floor=None, lod=ALL, col=True, marks=True):
        """Place a finished part (a window, a column, a lamp...) at a position. Cheap: build once, put many times.
        Walls inside it take the seed of this building; glass takes `room`, `use` and `floor`; `tint` shifts everything but glass.
        col, marks: take over its collision, and its named points (doors, lights) with its shadow."""
        with self.at(x, y, z, rot, mirror=mirror, floor=floor, room=room, use=use):
            L = self._M[:, :3]; t = self._M[:, 3]; flip = np.linalg.det(L) < 0
            def go(src, dst, look=True):
                if not src.n: return
                P, N, T, E, I = src.arrays()
                if look:
                    T = T + self._uv; E = E.copy(); g = np.isin(E[:, 0], _GLASS); T[g, 1] -= self._floor; e = E.astype(int)
                    e[g, 2] += self._room; e[~g, 2] = self._seed; e[g & (e[:, 1] == 128), 1] = self._use
                    if tint is not None: e[~g, 1] += int(tint) - 128
                    E[:, 1] = np.clip(e[:, 1], 0, 255); E[:, 2] = e[:, 2] & 255
                dst.add(P @ L.T + t, N @ L.T, T, E, I[:, ::-1] if flip else I)
            for l in lod:
                if l in self._levels: go(other.geo[l], self.geo[l]); _count(l, other.geo[l].m) if WHERE is not None and self.main else None
            if col: go(other.col, self.col, False)
            if marks: go(other.shd, self.shd, False)
            for q in other.points if marks else (): self.points.append({**q, "p": self.to_part(q["p"]), "d": L @ np.asarray(q["d"], float)})

    def mark(self, kind, x=0.0, y=0.0, z=0.0, d=(0, -1, 0), **extra):
        """Remember a named point: kind 'door', 'light', 'seat' or 'view'. d = the way it faces (default: toward you). (kind 'thing' stays inside the kit, see services.py.)"""
        self.points.append(dict(kind=kind, p=self.to_part([x, y, z]), d=self._M[:, :3] @ np.asarray(d, float), **extra))

    # ------------------------------------------------------------------ planar faces
    def _plane_uv(self, P, n):
        """Natural wall uv in the current frame: metres to the right seen from outside, metres up."""
        if abs(n[2]) > 0.94: return P[:, :2] * [1, 1 if n[2] > 0 else -1]
        h = unit(np.cross([0, 0, 1.0], n)); up = np.cross(n, h); v = P @ up
        return np.c_[P @ h, P[:, 2] if abs(n[2]) < 0.35 else v]

    def poly(self, pts, mat, holes=(), uv=None, tint=None, seed=None, lod=ALL):
        """A flat polygon, counter-clockwise seen from outside. `uv`: None = natural, or an array for all points, holes included."""
        pts = np.asarray(pts, float); n = newell(pts); a = np.linalg.norm(n)
        if uv is None and not len(holes): pts = pts[np.linalg.norm(pts - np.roll(pts, 1, 0), axis=1) > 1e-7]  # repeated points upset the triangulation
        if a < 1e-9 or len(pts) < 3: return
        n = n / a; rings = [pts] + [np.asarray(h, float) for h in holes]; V = np.vstack(rings)
        if len(V) == 4 and not len(holes) and _convex_quad(pts, n): I = _split(pts)
        else:
            k = int(np.argmax(np.abs(n))); ax = [(1, 2), (2, 0), (0, 1)][k]; R2 = [r[:, ax] for r in rings]
            I = earcut2(R2, V[:, k]); I = I if n[k] > 0 else I[:, ::-1]
        self.emit(V, I, np.broadcast_to(n, V.shape), self._plane_uv(V, n) if uv is None else uv, mat, tint, seed, lod)

    def quad(self, a, b, c, d, mat, uv=None, tint=None, seed=None, lod=ALL): self.poly([a, b, c, d], mat, uv=uv, tint=tint, seed=seed, lod=lod)

    def box(self, x0, x1, y0, y1, z0, z1, mat, skip="", tint=None, seed=None, lod=ALL, top=None, collide=False, bevel=None, fall=0.0):
        """Axis-aligned box. `skip` leaves out hidden faces: F front (-y), B back, L left, R right, T top, D bottom. `top`: other material on top.
        fall: the top slopes down toward the front by this much, as on sills and copings.
        Stone and concrete boxes get bevelled edges at LOD0 by themselves; bevel=0 switches that off, or give a width in metres."""
        x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1); z0, z1 = min(z0, z1), max(z0, z1)
        if collide: self.collide_box(x0, x1, y0, y1, z0, z1)
        keep = [k for k in "FBLRTD" if k not in skip]; m = mat_id(mat); mt = m if top is None else mat_id(top)
        if not keep: return
        if 0 in lod and 0 in self._levels:
            r = self.edge(m, x0, y0, z0) if bevel is None else bevel; r = min(r, .3 * min(x1 - x0, y1 - y0, z1 - z0))
            if r > .003 and len(keep) > 1: self._soft_box(x0, x1, y0, y1, z0, z1, m, mt, keep, r, tint, seed, fall); lod = tuple(l for l in lod if l)
            if not lod: return
        C = _BOX_C[[_BOX_F.index(k) for k in keep]]; P = np.array([x0, y0, z0]) + C * [x1 - x0, y1 - y0, z1 - z0]; n = np.repeat(_BOX_N[[_BOX_F.index(k) for k in keep]], 4, 0); P[..., 2] -= C[..., 2] * (1 - C[..., 1]) * fall; P = P.reshape(-1, 3); uv = np.where(np.abs(n[:, 2:]) > .5, P[:, :2] * np.c_[np.ones(len(n)), n[:, 2]], np.c_[P[:, 0] * -n[:, 1] + P[:, 1] * n[:, 0], P[:, 2]])
        self.emit(P, (_QUAD + np.arange(len(keep))[:, None, None] * 4).reshape(-1, 3), n, uv, np.repeat([mt if k == "T" else m for k in keep], 4), tint, seed, lod)

    def _soft_box(self, x0, x1, y0, y1, z0, z1, m, mt, keep, r, tint, seed, fall=0.0):
        """Box with bevelled edges. Every corner of a face keeps the normal of that face, so the big faces stay flat and the bevels look round."""
        ix = {k: i for i, k in enumerate(keep)}; P, N, UV, M, I = [], [], [], [], []; lo, hi = np.array([x0, y0, z0]), np.array([x1, y1, z1])
        for k in keep:
            c = _BOX_C[_BOX_F.index(k)]; n = _BOX_N[_BOX_F.index(k)]; p = lo + c * (hi - lo)
            for ax in range(3):  # pull the face in along both of its directions where the neighbour is drawn too
                if n[ax]: continue
                a, b = _BOX_AX[ax]; p[:, ax] += np.where(c[:, ax] > .5, -r if b in ix else 0, r if a in ix else 0)
            x, y, z = p.T; UV.append(np.c_[{"F": x, "R": x1 + y - y0, "B": x1 + y1 - y0 + x1 - x, "L": x0 - y + y0, "T": x, "D": x}[k], z if k in "FRBL" else (z1 + y - y0 if k == "T" else z0 - y + y0)]); P.append(p); N.append(np.repeat(n[None], 4, 0)); M += [mt if k == "T" else m] * 4
        v = lambda k, c: ix[k] * 4 + _BOX_V[k][c]
        I = [q for i in range(len(keep)) for q in ((i * 4, i * 4 + 1, i * 4 + 2), (i * 4, i * 4 + 2, i * 4 + 3))]
        for (f, g), (a, b) in _BOX_E:
            if f in ix and g in ix: I += [(v(f, a), v(g, a), v(g, b)), (v(f, a), v(g, b), v(f, b))]
        for (f, g, h), c in _BOX_K:
            if f in ix and g in ix and h in ix: I.append((v(f, c), v(g, c), v(h, c)))
        P = np.vstack(P); N = np.vstack(N); I = np.array(I); fl = np.einsum("ij,ij->i", np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]), N[I].sum(1)) < 0; I[fl] = I[fl][:, ::-1]
        if fall: P[:, 2] -= np.where(P[:, 2] > z1 - r * 1.01, (y1 - P[:, 1]) / (y1 - y0) * fall, 0)
        self.emit(P, I, N, np.vstack(UV), np.array(M), tint, seed, FINE)

    # ------------------------------------------------------------------ surfaces
    def grid(self, P, mat, uv=None, sharp_u=None, sharp_v=None, flip=False, tint=None, seed=None, lod=ALL, uv_done=False):
        """A quad mesh P[i, j, 3]: i runs to the right and j up when seen from outside. Smooth except across the lines listed in
        `sharp_u` (indices i) and `sharp_v` (indices j). uv defaults to arc length along i and j."""
        P = np.asarray(P, float); nu, nv = P.shape[:2]
        if uv is None:
            du = np.linalg.norm(np.diff(P, axis=0), axis=2).max(1); dv = np.linalg.norm(np.diff(P, axis=1), axis=2).max(0)
            U, V = np.meshgrid(np.r_[0, np.cumsum(du)], np.r_[0, np.cumsum(dv)], indexing="ij"); uv = np.dstack([U, V])
        uv = np.asarray(uv, float); su = sorted(set(k for k in (sharp_u or []) if 0 < k < nu - 1)); sv = sorted(set(k for k in (sharp_v or []) if 0 < k < nv - 1))
        for a, b in zip([0] + su, su + [nu - 1]):
            for c, d in zip([0] + sv, sv + [nv - 1]): self._patch(P[a:b + 1, c:d + 1], uv[a:b + 1, c:d + 1], mat, flip, tint, seed, lod, uv_done)

    def _patch(self, P, uv, mat, flip, tint, seed, lod, uv_done=False):
        nu, nv = P.shape[:2]; a, b, c, d = P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]; f = np.cross(c - a, d - b)  # area-weighted quad normal
        N = np.zeros_like(P); N[:-1, :-1] += f; N[1:, :-1] += f; N[1:, 1:] += f; N[:-1, 1:] += f
        if nu > 2 and np.allclose(P[0], P[-1], atol=1e-6): s = N[0] + N[-1]; N[0] = N[-1] = s  # closed ring
        if nv > 2 and np.allclose(P[:, 0], P[:, -1], atol=1e-6): s = N[:, 0] + N[:, -1]; N[:, 0] = N[:, -1] = s
        for k in (0, -1):  # poles: every copy of a collapsed point shares one normal
            if np.ptp(P[:, k], axis=0).max() < 1e-7: N[:, k] = N[:, k].sum(0)
            if np.ptp(P[k], axis=0).max() < 1e-7: N[k] = N[k].sum(0)
        i = np.arange(nu * nv).reshape(nu, nv); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); I = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
        V = P.reshape(-1, 3); ar = np.linalg.norm(np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]]), axis=1); I = I[ar > 1e-10]
        N = unit(N.reshape(-1, 3))
        if flip: I = I[:, ::-1]; N = -N
        self.emit(V, I, N, uv.reshape(-1, 2), mat, tint, seed, lod, uv_done)

    def tris(self, P, I, mat, crease=35.0, uv=None, tint=None, seed=None, lod=ALL):
        """Any triangle mesh; normals are smoothed across edges flatter than `crease` degrees. uv defaults to box projection."""
        P = np.asarray(P, float); I = np.asarray(I, np.int64); C, N = crease_normals(P, I, crease); V = P[C]
        if uv is None:
            uv = np.empty((len(V), 2)); F = np.repeat(unit(np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])), 3, 0); hz = np.abs(F[:, 2]) > 0.8
            h = unit(np.cross([0, 0, 1.0], F)); uv[:, 0] = np.where(hz, V[:, 0], (V * h).sum(1)); uv[:, 1] = np.where(hz, V[:, 1], V[:, 2])
        else: uv = np.asarray(uv, float)[C]
        self.emit(V, np.arange(len(V)).reshape(-1, 3), N, uv, mat, tint, seed, lod)

    # ------------------------------------------------------------------ helpers for collision and shadow
    def collide(self, P, I):
        """Triangles for the walk-around collision mesh, in the current frame."""
        P = self.to_part(P); I = np.asarray(I, np.int64)
        if np.linalg.det(self._M[:, :3]) < 0: I = I[:, ::-1]
        self.col.add(P, np.zeros_like(P), np.zeros((len(P), 2)), np.zeros((len(P), 4), np.uint8), I)

    def collide_quad(self, a, b, c, d): self.collide([a, b, c, d], [[0, 1, 2], [0, 2, 3]])

    def collide_box(self, x0, x1, y0, y1, z0, z1): self.collide(*box_mesh(x0, x1, y0, y1, z0, z1, bottom=False))

    def shadow(self, P, I):
        """A closed solid for the far shadow cascades, in the current frame."""
        P = self.to_part(P); I = np.asarray(I, np.int64)
        if np.linalg.det(self._M[:, :3]) < 0: I = I[:, ::-1]
        self.shd.add(P, np.zeros_like(P), np.zeros((len(P), 2)), np.zeros((len(P), 4), np.uint8), I)

    def shadow_box(self, x0, x1, y0, y1, z0, z1): self.shadow(*box_mesh(x0, x1, y0, y1, z0, z1))

    def counts(self): return [g.m for g in self.geo]


_BOX_F = "FBLRTD"; _QUAD = np.array([[0, 1, 2], [0, 2, 3]]); _BOX_AX = (("L", "R"), ("F", "B"), ("D", "T"))
_BOX_C = np.array([[(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], [(1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)], [(0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)], [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], [(0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)]], float)
_BOX_N = np.array([(0, -1, 0), (0, 1, 0), (-1, 0, 0), (1, 0, 0), (0, 0, 1), (0, 0, -1)], float)
_BOX_V = {k: {tuple(int(q) for q in c): i for i, c in enumerate(_BOX_C[j])} for j, k in enumerate(_BOX_F)}  # which corner of a face sits at which corner of the box
_BOX_E = [((f, g), tuple(sorted(set(_BOX_V[f]) & set(_BOX_V[g])))) for i, f in enumerate(_BOX_F) for g in _BOX_F[i + 1:] if len(set(_BOX_V[f]) & set(_BOX_V[g])) == 2]
_BOX_K = [(tuple(f for f in _BOX_F if c in _BOX_V[f]), c) for c in sorted(set.union(*[set(v) for v in _BOX_V.values()]))]


def box_mesh(x0, x1, y0, y1, z0, z1, bottom=True):
    P = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], float)
    I = [[0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7], [4, 5, 6], [4, 6, 7]] + ([[0, 2, 1], [0, 3, 2]] if bottom else []); return P, np.array(I)


def prism_mesh(ring, z0, z1):
    """Closed prism over a counter-clockwise plan polygon. z0, z1: numbers or one value per point."""
    r = np.asarray(ring, float); n = len(r); T = earcut2([r], np.broadcast_to(np.asarray(z1, float), n)); P = np.vstack([np.c_[r, np.broadcast_to(z0, n)], np.c_[r, np.broadcast_to(z1, n)]]); i = np.arange(n); j = (i + 1) % n
    return P, np.vstack([np.c_[i, j, j + n], np.c_[i, j + n, i + n], T[:, ::-1], T + n])


def _split(p):
    """Cut a four-sided face along its shorter diagonal; equal ones are cut the same way from both sides."""
    a, b = np.linalg.norm(p[0] - p[2]), np.linalg.norm(p[1] - p[3]); even = a < b if abs(a - b) > 1e-6 else int(np.argmin(p @ (1.0, 1.37, 1.731))) % 2 == 0; return _DIAG[0 if even else 1]


_DIAG = np.array([[0, 1, 2], [0, 2, 3]]), np.array([[0, 1, 3], [1, 2, 3]])


def _convex_quad(p, n):
    e = np.roll(p, -1, 0) - p; return (np.einsum("ij,j->i", np.cross(e, np.roll(e, -1, 0)), n) > -1e-9).all()


def crease_normals(P, I, crease):
    """Per-corner normals. Returns (corner to point index, normals) for the 3 x M corners."""
    F = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); U = unit(F); C = I.reshape(-1); f = np.repeat(np.arange(len(I)), 3); _, key = np.unique(np.round(P / 1e-5).astype(np.int64), axis=0, return_inverse=True); key = key.reshape(-1)[C]
    from ._fast import crease_accumulate
    o = np.argsort(key, kind="stable"); return C, unit(crease_accumulate(key[o], o, f, F, U, np.cos(np.radians(crease))))
