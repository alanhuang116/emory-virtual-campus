"""The Building: a Part with a place on the campus, walls and roofs that are finished at the end, and save()."""
from __future__ import annotations
import glob, json, os, time, zlib
import numpy as np
from . import bake, services
from .mesh import ALL, MAT_NAME, WHERE, Part
from .roofs import Roof, offset_ring, stage
from .survey import BASE, ROOT, Survey, footprint, ground_height, main_angle
from .walls import Walls

BUDGET = (60000, 5000, 600)
OUT = os.path.join(ROOT, ".cache", "buildings"); PREFIX = "_dev-" if os.environ.get("EMORY_ROOT") else ""  # a development copy of the kit writes beside the real files


def _write(f, data):
    """Replace a small JSON file in one go; on Windows a reader may hold the old one for a moment."""
    tmp = f"{f}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf8", newline="\n") as h: json.dump(data, h, indent=1, ensure_ascii=False)
    for k in range(40):
        try: return os.replace(tmp, f)
        except PermissionError: time.sleep(.05)
    os.remove(tmp)


def register(slug, fresh=False, **values):
    """Keep .cache/buildings/index.json, the list of finished buildings, up to date. Every building has a small file of its own in .cache/buildings/index, so that builds running
    side by side never lose each other's entries. fresh: forget what was known before (a new build makes the old measurements worthless)."""
    d = os.path.join(OUT, "index"); os.makedirs(d, exist_ok=True); f = os.path.join(d, slug + ".json"); old = {}
    if not fresh and os.path.exists(f): old = json.load(open(f, encoding="utf8"))
    _write(f, {**old, "slug": slug, **values}); L = []
    for g in sorted(glob.glob(os.path.join(d, "*.json"))):
        if not os.path.exists(os.path.join(OUT, os.path.basename(g)[:-5] + ".npz")): continue
        try: L.append(json.load(open(g, encoding="utf8")))
        except (OSError, ValueError): continue  # being written this very moment by another process, which will renew the list itself
    _write(os.path.join(OUT, "index.json"), L)


class Building(Part):
    """b = Building("candler-library", "Candler Library", osm=["way/43317371"], origin=(41.27, 67.18), angle=-54)

    origin: campus metres (x east, y north) of the local zero point. angle: direction of the local x axis, degrees counter-clockwise from east.
    x runs to the right along the front as you face it, y goes into the building, z is up. datum: world Y of z = 0; keep it 0 and all heights
    are the lidar's. floors: heights of the storey floors, needed by the rooms behind the windows."""

    main = True
    services = "campus"  # card readers, cameras, taps... placed by save() (services.py): "campus", "house" or None

    def __init__(self, slug, name=None, *, osm=(), origin=(0, 0), angle=0.0, datum=0.0, floors=(0.0,)):
        super().__init__(seed=zlib.crc32(slug.encode())); self.slug, self.name, self.osm, self.origin, self.angle, self.datum = slug, name or slug, [osm] if isinstance(osm, str) else list(osm), np.asarray(origin, float), float(angle), float(datum)
        self.floors = sorted(float(f) for f in floors); self._walls: list[Walls] = []; self._roofs: list[Roof] = []; self._t0 = time.time(); self._survey = None; a = np.radians(angle); self.R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); self.notes = []; self.foot = []

    # ------------------------------------------------------------ measured surroundings
    @property
    def survey(self) -> Survey:
        """Lidar in this building's frame."""
        if self._survey is None: self._survey = Survey(self.origin, self.angle)
        return self._survey
    def local(self, p): """Campus metres to local plan coordinates."""; return (np.asarray(p, float) - self.origin) @ self.R.T
    def campus(self, p): """Local plan coordinates to campus metres."""; return np.asarray(p, float) @ self.R + self.origin
    def footprint(self, osm_id=None): """OSM outline in local coordinates (follows the eaves round the Quad)."""; return self.local(footprint(osm_id or self.osm[0]))
    def ground(self, x, y): """Height of the drawn terrain above the datum at a local point."""; p = self.campus(np.c_[np.atleast_1d(x), np.atleast_1d(y)]); g = ground_height(p[:, 0], p[:, 1]) - self.datum; return float(g[0]) if np.ndim(x) == 0 else g
    def ground_along(self, a, b, step=1.0): """Terrain heights along a wall, half a metre in front of it."""; a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = max(np.hypot(*d), 1e-6); o = np.array([d[1], -d[0]]) / L * .5; t = np.linspace(0, 1, max(2, int(L / step) + 1))[:, None]; q = a + d * t + o; return self.ground(q[:, 0], q[:, 1])

    # ------------------------------------------------------------ big pieces
    def walls(self, path, z1, z0=None, mat="marble_white", *, closed=True, name=None, tint=None, thick=0.0, inner=None, shadow=True, collide=True, below=.45, lod=ALL) -> Walls:
        """Walls along a plan path that goes counter-clockwise round the building, up to z1 (one height or one per side). z0: their foot; None = `below` metres under the
        lowest ground along each side. closed=False: an open run (porch, wing against another wall). name: shows up in messages. tint: 0..255, 128 neutral.
        thick + inner: also draw the inside, that far behind, in this material (arcades, parapets seen from within). shadow, collide: leave out of the shadow proxy or the
        collision mesh. lod: levels of detail it appears in."""
        return Walls(self, path, z1, z0, mat, closed=closed, name=name, tint=tint, thick=thick, inner=inner, shadow=shadow, collide=collide, below=below, lod=lod)

    def roof(self, ring=None, z=0.0, pitch=None, *, walls=None, overhang=0.0, stages=None, mat="roof_tile", to=None, gables=(), pitches=None, deck=None, holes=(), name=None, tint=None, tiles=None, caps=True, shadow=True) -> Roof:
        """Roof over an eave line `ring`, or over `walls` plus `overhang`. z: height of the covering at the eave. pitch in degrees (up to the ridge, or to the height `to`), or a
        list of stages. gables: numbers of the edges that rise as gables. pitches: {edge: degrees} for slopes steeper or flatter than the rest. deck: material of the flat top.
        holes: plan polygons cut out. tiles: False = no modelled tile ends. caps: tiles on ridges and hips. Edge i of the roof lies over side i of the walls."""
        if ring is None: ring = offset_ring(walls.pts if isinstance(walls, Walls) else walls, overhang)
        return Roof(self, ring, z, stages or [stage(pitch=pitch if pitch is not None else 30.0, to=to)], mat, gables=gables, pitches=pitches, deck=deck, holes=holes, name=name, tint=tint, tiles=tiles, caps=caps, shadow=shadow)

    def note(self, text): """A guess that should end up in docs/KNOWN_GAPS.md."""; self.notes.append(text)
    def foot_ok(self, rule, why, x=None, y=None, r=3.0): """A photograph shows that a rule of docs/buildings/GROUND_FLOOR.md does not hold here: foot.py lists such findings (within r metres of x, y; without a place: everywhere) as explained."""; self.foot.append(dict(rule=int(rule), why=why, x=x, y=y, r=r))

    # ------------------------------------------------------------ output
    def _ground_tris(self, P, margin=7.0, step=1.5):
        lo, hi = P[:, :2].min(0) - margin, P[:, :2].max(0) + margin; nx, ny = [max(2, int(np.ceil(v / step))) for v in hi - lo]; X, Y = np.meshgrid(np.linspace(lo[0], hi[0], nx + 1), np.linspace(lo[1], hi[1], ny + 1), indexing="ij"); Z = self.ground(X.ravel(), Y.ravel()).reshape(X.shape); G = np.dstack([X, Y, Z])
        return np.concatenate([np.stack([G[:-1, :-1], G[1:, :-1], G[1:, 1:]], 2), np.stack([G[:-1, :-1], G[1:, 1:], G[:-1, 1:]], 2)]).reshape(-1, 3, 3)

    def to_world(self, P): """Local to three.js world coordinates (X east, Y up, Z south)."""; p = self.campus(P[:, :2]); return np.c_[p[:, 0], P[:, 2] + self.datum, -p[:, 1]]
    def _dir_world(self, N): p = N[:, :2] @ self.R; return np.c_[p[:, 0], N[:, 2], -p[:, 1]]

    def finish(self):
        """Turn walls and roofs into triangles. save() does this for you."""
        for w in self._walls: w.finish()
        for r in self._roofs: r.finish()
        self._walls, self._roofs, self.wall_runs, self.roof_list = [], [], self._walls, self._roofs

    def save(self, budget=BUDGET, check=False, quiet=False):
        """Finish, bake and write .cache/buildings/<slug>.npz. Prints one line of statistics; check=True also looks for flicker and inverted faces."""
        self.finish(); services.place(self); t1 = time.time(); out = {}; stats = {}; tj = []; warn = []; lv = []
        for l in ALL:
            P, N, T, E, I = self.geo[l].arrays(); I = bake.drop_slivers(P, I); n = 0
            if l == 0: P, N, T, E, I, n = bake.close_tjunctions(P, N, T, E, I)  # the coarser levels overlap their pieces a little instead
            P, N, T, E, I = bake.weld(*bake.mend_uv(P, N, T, E, I)); I = bake.drop_slivers(P, I); tj.append(n); lv.append((P, N, T, E, I))
            if len(P) == 0: warn.append(f"LOD{l} is empty"); continue
            if not np.isfinite(P).all() or not np.isfinite(N).all(): warn.append(f"LOD{l} has invalid numbers")
            if len(I) > budget[l]: warn.append(f"LOD{l}: {len(I)} triangles, budget {budget[l]}")
        g = self._ground_tris(lv[2][0] if len(lv[2][0]) else lv[0][0])
        for l, (P, N, T, E, I) in enumerate(lv):
            if len(P): E = E.copy(); E[:, 3] = bake.ambient(P, N, E, I, g)
            out[f"pos{l}"] = self.to_world(P).astype(np.float32); out[f"nrm{l}"] = self._dir_world(N).astype(np.float32); out[f"uv{l}"] = T.astype(np.float32); out[f"em{l}"] = E; out[f"idx{l}"] = I.astype(np.uint32)
        for key, geo in (("shadow", self.shd), ("col", self.col)):
            P, _, _, _, I = geo.arrays(); I = bake.drop_slivers(P, I) if len(I) else I
            if len(I): q = np.round(P * 1e3).astype(np.int64); _, f, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); P, I = P[f], inv.reshape(-1)[I]
            out[f"{key}_pos"] = self.to_world(P).astype(np.float32); out[f"{key}_idx"] = I.astype(np.uint32)
        if len(out["shadow_idx"]) > 400: warn.append(f"shadow proxy: {len(out['shadow_idx'])} triangles, budget 400")
        pts = {"door": [], "light": [], "seat": [], "view": []}
        for q in self.points:
            if q["kind"] == "thing": continue
            p = self.to_world(np.atleast_2d(q["p"]))[0]; d = self._dir_world(np.atleast_2d(q["d"]))[0]; extra = {k: v for k, v in q.items() if k not in ("kind", "p", "d", "light", "button", "reader", "glass", "h")}; e = dict(x=round(float(p[0]), 3), y=round(float(p[1]), 3), z=round(float(p[2]), 3), heading=round(float(np.degrees(np.arctan2(d[0], -d[2])) % 360), 1), **extra)
            if q["kind"] == "light": e["kind"] = q.get("light", "globe")
            pts.setdefault(q["kind"], []).append(e)
        W = out["pos0"] if len(out["pos0"]) else np.zeros((1, 3)); tri = [len(out[f"idx{l}"]) for l in ALL]
        meta = dict(slug=self.slug, name=self.name, osmIds=self.osm, bbox=[round(float(v), 2) for v in np.r_[W.min(0), W.max(0)]], doors=pts["door"], lights=pts["light"], seats=pts["seat"], views=pts["view"], tris=tri, verts=[len(out[f"pos{l}"]) for l in ALL], origin=self.origin.tolist(), angle=self.angle, datum=self.datum, floors=self.floors, notes=self.notes, foot=self.foot)
        os.makedirs(OUT, exist_ok=True); f = os.path.join(OUT, f"{PREFIX}{self.slug}.npz"); tmp = f + f".{os.getpid()}.tmp.npz"; np.savez_compressed(tmp, meta=np.array(json.dumps(meta, ensure_ascii=False)), **out); os.replace(tmp, f); self.stats = dict(tris=tri, seconds=round(time.time() - self._t0, 2), warnings=warn, tjunctions=tj)
        if not PREFIX and self.slug[:1] != "_": register(self.slug, True, name=self.name, tris=tri, osm=self.osm, bbox=meta["bbox"], notes=self.notes)
        if check:
            for l in (0, 1):
                P, N, T, E, I = lv[l]; z = bake.coplanar_overlaps(P, E, I); inv = bake.inverted(P, I, g)
                if z: warn.append(f"LOD{l}: {len(z)} coplanar overlaps, worst {z[:4]}")
                if len(inv): c = P[I[inv]].mean(1); warn.append(f"LOD{l}: {len(inv)} faces show their back to the open air, e.g. {[(MAT_NAME[int(E[I[k, 0], 0])], np.round(q, 2).tolist()) for k, q in list(zip(inv, c))[:4]]}")
        if check:
            try: import foot; F, _ = foot.check(f"{PREFIX}{self.slug}"); F = [q for q in F if not q.note and not q.get("ok")]; warn += [f"ground floor, rule {q.rule}: x {q['u']:.2f} y {q['v']:.2f} z {q.z:.2f}: {q.text}" for q in F[:12]] + ([f"... and {len(F) - 12} more: python tools/buildings/foot.py {PREFIX}{self.slug} --pic"] if len(F) > 12 else [])
            except ImportError: pass
        if not quiet:
            print(f"{self.slug}: LOD0 {tri[0]}  LOD1 {tri[1]}  LOD2 {tri[2]} triangles, {meta['verts'][0]} vertices, shadow {len(out['shadow_idx'])}, collision {len(out['col_idx'])}, {os.path.getsize(f) / 1e6:.2f} MB, {self.stats['seconds']} s (bake {time.time() - t1:.1f})")
            for w in warn: print("  !", w)
            if WHERE:
                print("  triangles   LOD0   LOD1   LOD2")
                for k, v in sorted(WHERE.items(), key=lambda q: -q[1][0] - 6 * q[1][1] - 40 * q[1][2]): print(f"            {v[0]:6d} {v[1]:6d} {v[2]:6d}  {k}")
        return self
