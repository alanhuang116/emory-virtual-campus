"""Roofs: hip, gable, combined and stepped roofs over any plan, with real tile edges, ridge caps, soffits, rafters, gutters, dormers.

    r = b.roof(ring, z=12.72, pitch=26.5)                                   # ring = the eave line as measured in the lidar
    r = b.roof(walls=w, overhang=.9, z=8.1, pitch=30, gables=[1, 3])        # or: wall line plus overhang
    r = b.roof(ring, z=12.72, stages=[stage(run=.95, rise=.16), stage(run=.35, rise=.3, mat="copper_brown"), stage(pitch=26.5, to=16.82)], deck="roof_membrane")
    r.eaves(walls=w, mat="wood_soffit", rafters=dict(step=.9, w=.1, h=.16)); r.gutter(P.gutter(), "copper_brown")"""
from __future__ import annotations
from contextlib import contextmanager
import zlib
import numpy as np
from .mesh import _LABEL, ALL, COARSE, FAR, FINE, MID, Part, earcut2, unit
from .shapes import P as Prof, Profile, method
from .skeleton import _clean_ring, facets

#: one Spanish tile (u) and one course (v) as the shader draws them (grid "tile" in src/world/buildings/table.ts: pans at whole tiles, crowns half way, 48 mm higher); the kit
#: fits a whole number of tiles to every eave
TILE_U, TILE_V, WAVE = .2096, .2667, .024
TILED = {"roof_tile", "roof_tile_red"}
CAPPED = {"roof_tile", "roof_tile_red", "roof_slate", "roof_shingle_grey", "roof_shingle_brown"}


def stage(run=None, rise=None, pitch=None, to=None, mat=None, ends=None):
    """One slope of a roof, from the eave up. Give run + rise, run + pitch, pitch + to (height where it stops) or only pitch (up to the ridge).
    ends: draw tile ends along its lower edge (default: only at the eave)."""
    return dict(run=run, rise=rise, pitch=pitch, to=to, mat=mat, ends=ends)


def offset_ring(ring, d):
    """Plan polygon moved outward by d with sharp corners (d < 0: inward). Edge numbers stay the same, so side 1 of the walls lies under edge 1 of the roof."""
    from shapely.geometry import Polygon
    r = _clean_ring(ring); e = unit(np.roll(r, -1, 0) - r); n = np.c_[e[:, 1], -e[:, 0]]; p = np.roll(n, 1, 0); m = n + p; k = 1 + (n * p).sum(1)
    if k.min() > .05:
        q = r + m * (d / k)[:, None]
        if Polygon(q).is_valid and (((np.roll(q, -1, 0) - q) * e).sum(1) > 0).all(): return q
    g = Polygon(r).buffer(d, join_style="mitre", mitre_limit=8); g = max(getattr(g, "geoms", [g]), key=lambda q: q.area); q = _clean_ring(np.array(g.exterior.coords))  # some edges have vanished
    f = unit(np.roll(q, -1, 0) - q); off = np.abs(((q + np.roll(q, -1, 0)) / 2 - (r[0] + r[1]) / 2) @ n[0] - d); return np.roll(q, -int(np.argmax((f @ e[0]) - off)), 0)


class Roof:
    def __init__(self, b, ring, z, stages, mat, gables=(), pitches=None, deck=None, holes=(), name=None, tint=None, tiles=None, caps=True, shadow=True, valley=None):
        self.valley = ("copper_brown" if "tile" in mat or "slate" in mat or "copper" in mat else "") if valley is None else valley  # metal strip in the valleys; shingles are woven through
        self.b, self.z, self.mat, self.tint, self.holes, self.name, self.deck_mat = b, float(z), mat, tint, [np.asarray(h, float) for h in holes], name or f"roof{len(b._roofs)}", deck
        self.ring = _clean_ring(ring); n = len(self.ring); self.tiles = {**dict(on=tiles is not False, seg=3, rim=False), **(tiles if isinstance(tiles, dict) else {})}; self.caps, self.shadow = caps, shadow; T, Z, S = [0.0], [self.z], []
        for s in stages:
            if s["run"] is not None: rise = s["rise"] if s["rise"] is not None else s["run"] * np.tan(np.radians(s["pitch"])); T.append(T[-1] + s["run"]); Z.append(Z[-1] + rise); S.append(rise / s["run"])
            else:
                k = np.tan(np.radians(s["pitch"])); S.append(k); T.append(T[-1] + (s["to"] - Z[-1]) / k if s["to"] is not None else np.inf); Z.append(s["to"] if s["to"] is not None else np.inf)
        self.T, self.Z, self.S, self.stages = T, Z, S, stages; sp = np.ones(n)
        if pitches:
            for e, p in pitches.items(): sp[e] = S[-1] / np.tan(np.radians(p))  # the last stage is the main slope
        for e in gables: sp[e] = 0.0
        F, decks, front = facets(self.ring, T[1:], sp); self.F = front; self.v0 = np.r_[0, np.cumsum([(T[k + 1] - T[k]) * np.hypot(1, S[k]) if np.isfinite(T[k + 1]) else 0 for k in range(len(S))])]
        self.facets = [dict(k=k, e=e, ring=r, z=self._z(k, e, r)) for k, e, r in F]; self.decks = decks; self.top = float(max([f["z"].max() for f in self.facets] + [self.z])); self.gables = list(gables); b._roofs.append(self)

    # ------------------------------------------------------------ geometry of the planes
    def _z(self, k, e, p): F = self.F; t = ((np.atleast_2d(p) @ F.n[e]) - F.c[e]) / F.s[e]; return self.Z[k] + self.S[k] * (t - self.T[k])
    def _facet_at(self, x, y):
        from shapely.geometry import Point, Polygon
        q = Point(x, y); return min(self.facets, key=lambda f: Polygon(f["ring"]).distance(q))
    def height(self, x, y):
        """Height of the roof surface over a plan point."""
        from shapely.geometry import Point, Polygon
        for d in self.decks:
            if Polygon(d).contains(Point(x, y)): return self.Z[-1]
        f = self._facet_at(x, y); return float(self._z(f["k"], f["e"], [[x, y]])[0])

    @contextmanager
    def on(self, x, y, flat=False):
        """Work on the roof at a plan point: x along the eave, y up the slope, z out of the roof (flat=True: z stays vertical, y level)."""
        f = self._facet_at(x, y); d = self.F.d[f["e"]]; rot = np.degrees(np.arctan2(d[1], d[0])); p = 0 if flat else np.degrees(np.arctan(self.S[f["k"]]))
        with self.b.at(x, y, self.height(x, y), rot=rot, tilt=(p, 0)) as q: yield q

    def lines(self, tiled=False):
        """Where facets meet, as dict(ridge=[(a, b)], hip=[...], valley=[...]) of 3-D segments. tiled: only between slopes that carry ridge tiles."""
        seg = {}; out = dict(ridge=[], hip=[], valley=[])
        for i, f in enumerate(self.facets):
            r, z = f["ring"], f["z"]; m = len(r)
            for j in range(m): a, c = np.r_[r[j], z[j]], np.r_[r[(j + 1) % m], z[(j + 1) % m]]; key = tuple(sorted((tuple(np.round(a, 3)), tuple(np.round(c, 3))))); seg.setdefault(key, []).append((i, a, c))
        for v in seg.values():
            if len(v) != 2: continue
            (i, a, c), (j, *_) = v; f, g = self.facets[i], self.facets[j]
            if f["k"] != g["k"]: continue
            h = g["ring"].mean(0); up = self._z(f["k"], f["e"], [h])[0] - g["z"].mean()  # plane of f seen from the middle of g
            if abs(up) < 1e-3 or (tiled and (self.stages[f["k"]]["mat"] or self.mat) not in CAPPED): continue
            out["valley" if up < 0 else ("ridge" if abs(a[2] - c[2]) < .02 * np.linalg.norm(a - c) else "hip")].append((a, c) if a[2] <= c[2] else (c, a))
        return out

    # ------------------------------------------------------------ covering
    def _surface(self):
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        cut = unary_union([Polygon(h) for h in self.holes]) if self.holes else None; b = self.b
        for f in self.facets:
            k, e = f["k"], f["e"]; m = self.stages[k]["mat"] or self.mat; g = Polygon(f["ring"]); g = g.difference(cut) if cut is not None else g
            d = self.F.d[e]; nrm = unit(np.r_[-self.F.n[e] * self.S[k] / self.F.s[e], 1.0]); sl = np.hypot(1, self.S[k] / self.F.s[e]); su = self._scale(e) if m in TILED else 1.0
            for q in getattr(g, "geoms", [g]):
                if q.geom_type != "Polygon" or q.area < 1e-5: continue
                rs = [np.array(q.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in q.interiors]; rs[0] = rs[0] if q.exterior.is_ccw else rs[0][::-1]; V = np.vstack(rs); I = earcut2(rs); t = (V @ self.F.n[e] - self.F.c[e]) / self.F.s[e]
                uv = np.c_[(V - self.ring[e]) @ d * su, self.v0[k] + (t - self.T[k]) * self.F.s[e] * sl]
                with b.at(uv=(0, 0)): b.emit(np.c_[V, self._z(k, e, V)], I, np.broadcast_to(nrm, (len(V), 3)), uv, m, self.tint, uv_done=True)
        for d in self.decks:
            g = Polygon(d); g = g.difference(cut) if cut is not None else g
            for q in getattr(g, "geoms", [g]):
                if q.geom_type == "Polygon" and q.area > 1e-4: rs = [np.array(q.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in q.interiors]; rs[0] = rs[0] if q.exterior.is_ccw else rs[0][::-1]; V = np.vstack(rs); b.emit(np.c_[V, np.full(len(V), self.Z[-1])], earcut2(rs), np.broadcast_to([0, 0, 1.0], (len(V), 3)), V, self.deck_mat or self.mat, self.tint)

    def _scale(self, e): L = np.linalg.norm(self.ring[(e + 1) % len(self.ring)] - self.ring[e]); return max(1, round(L / TILE_U)) * TILE_U / L

    def _tile_edges(self, seg=3, rim=False):
        """Row of real tile ends along the lower edge of each tiled slope that asks for it: Spanish tiles, one soft wave each, that stand out over the eave and sink into the drawn
        covering one course behind it, with the dark hollow under every crown. seg: 2 = plain zigzag for half the triangles, 3 = pans and crowns; rim: also draw the thickness of the
        clay (for eaves within arm's reach)."""
        X0 = np.array([.12, .36, .64, .88, 1.12]) if seg > 2 else np.array([0, .5, 1.0]); W0 = WAVE * (1 - np.cos(2 * np.pi * X0)) * (1.1 if seg > 2 else 1.0) + .004; k1 = len(X0); s1 = k1 - 1
        for f in self.facets:
            k, e = f["k"], f["e"]; st = self.stages[k]; m = st["mat"] or self.mat
            if m not in TILED or e in self.tiles.get("skip", ()) or not (st["ends"] if st["ends"] is not None else k == 0): continue
            d, n = self.F.d[e], self.F.n[e]; r = f["ring"]; t = (r @ n - self.F.c[e]) / self.F.s[e]; low = np.abs(t - self.T[k]) < 1e-3
            if low.sum() < 2: continue
            u = (r - self.ring[e]) @ d; ua, ub = u[low].min(), u[low].max(); up = np.abs(t - t.max()) < 1e-3; h0, h1 = u[up].min() - ua, ub - u[up].max(); run = t.max() - self.T[k]
            w = TILE_U / self._scale(e); c = np.arange(np.ceil(ua / w - .499), np.floor(ub / w - .501) + 1); c = (c + .5) * w; c = c[(c > ua + w * .2) & (c < ub - w * .2)]
            for hole in self.holes: c = c[~_inside(hole, self.ring[e] + d * c[:, None] + n * (self.T[k] + .02))]
            if not len(c): continue
            room = np.minimum((c - ua) * (run / h0 if h0 > 1e-3 else 1e9), (ub - c) * (run / h1 if h1 > 1e-3 else 1e9)); L = np.clip(np.minimum(room, min(TILE_V, run)), .04, None)  # stay on this side of the hips
            sl = self.S[k] / self.F.s[e]; o = self.ring[e] + n * self.T[k] * self.F.s[e]; lip = .035; m0 = len(c); cx = np.clip(c[:, None] + (X0 - .5)[None] * w, None, ub + .03); one = np.ones_like(cx); H = W0[None] * one
            def pts(y, z): """y up the slope in plan, z above the roof plane."""; p = o + d * cx[..., None] + n * y[..., None]; return np.concatenate([p, (self.Z[k] + sl * y + z)[..., None]], -1).reshape(-1, 3)
            up3 = unit(np.r_[-n * sl, 1.0]); fw = np.r_[-n, 0.0]; Q = m0 * k1; a = (np.arange(s1)[None] + np.arange(m0)[:, None] * k1).reshape(-1); U = (cx * self._scale(e)).reshape(-1); b = self.b
            I2 = np.r_[np.c_[a, a + 1, a + 1 + Q], np.c_[a, a + 1 + Q, a + Q]]; front = pts(-lip * one, H); V = np.repeat(L, k1)  # the shader lights the wave itself, so the pieces carry the normal of the slope
            b.emit(np.r_[front, pts(L[:, None] * one, .003 * one)], I2, np.broadcast_to(up3, (2 * Q, 3)), np.r_[np.c_[U, np.zeros(Q)], np.c_[U, V]], m, self.tint, lod=FINE)
            if rim: b.emit(np.r_[pts(-lip * one, H - .016), front], I2, np.broadcast_to(fw, (2 * Q, 3)), np.r_[np.c_[U, np.full(Q, .1)], np.c_[U, np.full(Q, .116)]], m, self.tint, lod=FINE)
            j = min(4, k1); fan = np.array([[0, q, q + 1] for q in range(1, j - 1)])[None] + np.arange(m0)[:, None, None] * k1; b.emit(pts((-lip + .014) * one, H - (.016 if rim else .003)), fan.reshape(-1, 3)[:, ::-1], np.broadcast_to(fw, (Q, 3)), np.c_[U, np.zeros(Q)], "shadow_void", lod=FINE)
            A, B = o + d * ua, o + d * ub; z = self.Z[k]; b.quad([*A, z - .045], [*B, z - .045], [*B, z + .006], [*A, z + .006], m, tint=self.tint, lod=FINE)

    def _cap(self, a, c, r=.11, piece=.40, seg=3, mat=None):
        """Half-round caps along a ridge or hip from the low end a to the high end c: single overlapping tiles at LOD0, one strip at LOD1."""
        a, c = np.asarray(a, float), np.asarray(c, float); L = np.linalg.norm(c - a); d = (c - a) / L; s = unit(np.cross(d, [0, 0, 1.0])); w = np.cross(s, d); n = max(1, int(round(L / piece))); q = np.linspace(0, np.pi, seg + 1); b = self.b; m = mat or self.mat
        t0 = (128 if self.tint is None else self.tint) - 14; tn = t0 + np.repeat(np.array([zlib.crc32(f"{i}/{a[0]:.2f}".encode()) % 15 - 9 for i in range(n)]), seg + 1)  # caps weather darker than the field, and not all alike
        t = np.arange(n) * L / n; ring = np.cos(q)[:, None] * s + np.sin(q)[:, None] * w  # right to left when looking up the ridge
        P0 = a + d * t[:, None, None] + ring[None] * r + w * -.035; P1 = a + d * (t + L / n + .03)[:, None, None] + ring[None] * r * .84 + w * -.035; k = n * (seg + 1); i = (np.arange(seg)[None] + np.arange(n)[:, None] * (seg + 1)).reshape(-1); N = np.broadcast_to(ring, (n, seg + 1, 3)).reshape(-1, 3)
        uv = np.c_[np.tile(q * r, n), np.repeat(t, seg + 1)]; b.emit(np.r_[P0.reshape(-1, 3), P1.reshape(-1, 3)], np.r_[np.c_[i, i + k, i + 1 + k], np.c_[i, i + 1 + k, i + 1]], np.r_[N, N], np.r_[uv, uv + [0, L / n]], m, np.r_[tn, tn], lod=FINE)
        fan = (np.array([[0, j, j + 1] for j in range(1, seg)])[None] + np.arange(n)[:, None, None] * (seg + 1)).reshape(-1, 3); b.emit(P0.reshape(-1, 3), fan, np.broadcast_to(-d, (k, 3)), np.c_[np.tile(np.cos(q) * r, n), np.repeat(t, seg + 1) + np.tile(np.sin(q) * r, n)], m, t0 - 12, lod=FINE)
        b.tris(np.r_[[a + s * r - w * .035, a + w * (r - .035), a - s * r - w * .035], [c + s * r - w * .035, c + w * (r - .035), c - s * r - w * .035]], [[0, 3, 4], [0, 4, 1], [1, 4, 5], [1, 5, 2]], m, 5, tint=t0, lod=(1,))

    # ------------------------------------------------------------ eaves
    def wall_gap(self, walls):
        """Plan area between the eave line and the walls."""
        from shapely.geometry import Polygon
        return Polygon(self.ring).difference(Polygon(walls.pts if hasattr(walls, "pts") else walls))

    def rim(self):
        """The outer edge of the roof as a closed 3-D line: level along the eaves, up and down along the gables."""
        out = []; n = len(self.ring)
        for e in range(n):
            a, c = self.ring[e], self.ring[(e + 1) % n]; L = np.linalg.norm(c - a); d = (c - a) / L; hit = {}
            for f in self.facets + [dict(ring=np.asarray(k, float), z=np.full(len(k), self.Z[-1])) for k in self.decks]:
                q = f["ring"] - a; u = q @ d; on = (np.abs(q[:, 0] * d[1] - q[:, 1] * d[0]) < 1e-4) & (u > -1e-4) & (u < L - 1e-3)
                for uu, zz in zip(u[on], f["z"][on]): hit[round(float(uu), 3)] = max(hit.get(round(float(uu), 3), -1e9), float(zz))
            for u in sorted(hit): out.append([*(a + d * max(u, 0.0)), hit[u]])
        P = np.array(out); keep = np.linalg.norm(P - np.roll(P, 1, 0), axis=1) > 1e-4; return P[keep]

    def carry(self, walls, drop):
        """Raise the walls until they meet the underside of the roof; walls under a gable get its outline."""
        from shapely.geometry import LineString, Polygon
        R = Polygon(self.ring).buffer(1e-4)
        for s in walls:
            ln = LineString([s.a, s.e])
            if s.outline is not None or ln.intersection(R).length < .5 * s.L: continue
            H = {}
            for f in self.facets:
                g = Polygon(f["ring"]).buffer(1e-6).intersection(ln)
                for q in getattr(g, "geoms", [g]):
                    if q.geom_type != "LineString" or q.length < 1e-3: continue
                    for p in q.coords: u = round(float((np.array(p) - s.a) @ s.dir), 3); H[u] = max(H.get(u, -1e9), float(self._under(f, [p], drop)[0]))
            for d in self.decks:  # a flat top
                g = Polygon(d).buffer(1e-6).intersection(ln)
                for q in getattr(g, "geoms", [g]):
                    if q.geom_type == "LineString" and q.length > 1e-3:
                        for p in q.coords: u = round(float((np.array(p) - s.a) @ s.dir), 3); H[u] = max(H.get(u, -1e9), self.Z[-1] - drop)
            if not H: continue
            us = sorted(H); z = [H[u] for u in us]; lo = min(z)
            if max(z) - lo < .02: s.z1 = max(s.z1, lo + .01)
            else: s.z1 = max(z0 for z0 in (z[0], z[-1])) if abs(z[0] - z[-1]) < .02 else min(z[0], z[-1]); s.outline = [(u, h) for u, h in zip(us, z) if 1e-3 < u < s.L - 1e-3 or h > s.z1 + .02]  # a wall under half a gable is higher at one end

    def eaves(self, walls, *, drop=.10, slope=True, mat="wood_soffit", fascia=None, fascia_mat=None, far_mat=None, rafters=None, lod=ALL):
        """Underside of the overhang. slope: boards follow the roof (exposed rafters), else level at the eave. drop: how far below the tiles.
        fascia: Profile hung on the outer edge (default a plain board that closes the edge). far_mat: its material in the far stage, that of a gutter
        which is no longer drawn there. rafters: dict(step, w, h, mat, inset, tail)."""
        from shapely.geometry import Polygon
        gap = self.wall_gap(walls); b = self.b; zlow = self.z - drop; rake = None if slope else self._rakes(walls, gap, drop, mat, lod)
        for f in self.facets:
            for part, tilted in ((gap, slope),) if rake is None else ((gap.difference(rake), False), (gap.intersection(rake), True)):
                g = Polygon(f["ring"]).intersection(part)
                for q in getattr(g, "geoms", [g]):
                    if q.geom_type != "Polygon" or q.area < 1e-4: continue
                    r = np.array(q.exterior.coords)[:-1]; r = r if q.exterior.is_ccw else r[::-1]
                    b.poly(np.c_[r, self._under(f, r, drop) if tilted else np.full(len(r), zlow)][::-1], mat, lod=lod)
        pr = fascia or Profile(-.02, -drop - .004).to(0, -drop - .004).to(0, -.004).to(-.02, -.004); fm = fascia_mat or mat
        for L in (lod,) if far_mat is None else (tuple(l for l in lod if l < 2), tuple(l for l in lod if l == 2)):
            if L: b.sweep(self.rim(), pr, far_mat if far_mat is not None and L == (2,) else fm, closed=True, lod=L, min_out=(0, 0, 0), tol=(0, .02, .1))
        self._drop = drop; self._slope = slope
        if hasattr(walls, "sides"): self.carry(walls, drop)
        if rafters: self.rafters(walls, **rafters)
        return self

    def _reach(self, e, W):
        """Distance from the middle of an edge of the roof inward to the wall under it."""
        from shapely.geometry import LineString
        a, c = self.ring[e], self.ring[(e + 1) % len(self.ring)]; out = []
        for t in (.5, .25, .75):
            p = a + (c - a) * t; hit = W.intersection(LineString([p, p + self.F.n[e] * 6]))
            if not hit.is_empty: out.append(min(float(np.hypot(*(np.array(g.coords[0]) - p))) for g in getattr(hit, "geoms", [hit]) if g.geom_type in ("LineString", "Point")))
        return min(out) if out else 0.0

    def _rakes(self, walls, gap, drop, mat, lod):
        """Boxed eaves of a gabled roof: under the gable ends the soffit follows the slope, and the level box of the eaves ends there with a small cheek.
        Draws the cheeks and returns the plan area of the sloping parts."""
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        W = Polygon(walls.pts if hasattr(walls, "pts") else np.asarray(walls, float)); n = len(self.ring); R = self.ring; out = []; zl = self.z - drop
        for e in self.gables:
            a, c = R[e], R[(e + 1) % n]; L = float(np.linalg.norm(c - a)); d = (c - a) / L; m = self.F.n[e]; dep = self._reach(e, W)
            if dep < .02: continue
            far = 2 * L + 9; strip = Polygon([a - d * far, c + d * far, c + d * far + m * dep, a - d * far + m * dep])
            for k, p, s in (((e - 1) % n, a, 1), ((e + 1) % n, c, -1)):
                if self.F.s[k] < 1e-9: continue
                w = self._reach(k, W); nk = self.F.n[k]; run = float(nk @ (d * s))
                if w < .02 or run < .2: continue
                q = p + nk * w; dk = self.F.d[k]; strip = strip.intersection(Polygon([q - dk * far, q + dk * far, q + dk * far + nk * far, q - dk * far + nk * far]))
                P0 = p + d * s * (w / run); P1 = P0 + m * dep + dk * 0; cut = sorted({0.0, w / run} | {round(float((v - p) @ (d * s)), 4) for f in self.facets for v in f["ring"] if abs((v - p) @ m) < 1e-4 and 1e-3 < (v - p) @ (d * s) < w / run - 1e-3})
                top = [np.r_[p + d * s * u, float(self._under(self._facet_at(*(p + d * s * max(u - 1e-3, 1e-3) + m * 1e-3)), [p + d * s * u], drop)[0])] for u in cut]
                cheek = [np.r_[p, zl], np.r_[P0, zl]] + [t for t in top[::-1] if t[2] > zl + 1e-3]
                if len(cheek) > 2: self.b.poly(np.array(cheek if s > 0 else cheek[::-1]), mat, lod=lod)
                z1 = float(self._under(self._facet_at(*(P1 - d * s * 1e-3)), [P1], drop)[0]); quad = [np.r_[P1, zl], np.r_[P0, zl], np.r_[P0, top[-1][2]], np.r_[P1, z1]]
                self.b.quad(*(quad if s > 0 else quad[::-1]), mat, lod=lod)
            out.append(strip)
        return unary_union(out) if out else None

    def _under(self, f, r, drop):
        """Height of the soffit: parallel to the lowest slope only, whatever steps the roof makes above it."""
        t = (np.atleast_2d(r) @ self.F.n[f["e"]] - self.F.c[f["e"]]) / max(self.F.s[f["e"]], 1e-9)
        return self._z(f["k"], f["e"], r) - drop if self.gables or len(self.T) < 3 else self.z - drop + self.S[0] * t

    def along(self, walls, step, *, inset=.0, ends=.35, edges=None, count=None):
        """Evenly spaced stations along every eave: yields (edge, plan point on the eave, rot, distance to the wall). For brackets and rafters."""
        wp = walls.pts if hasattr(walls, "pts") else np.asarray(walls, float); from shapely.geometry import LineString, Polygon; W = Polygon(wp); n = len(self.ring)
        for e in range(n):
            if self.F.s[e] < 1e-9 or (edges is not None and e not in edges): continue
            a, c = self.ring[e], self.ring[(e + 1) % n]; L = np.linalg.norm(c - a); d = (c - a) / L; m = self.F.n[e]; u0, u1 = ends, L - ends; k = count or max(1, int(round((u1 - u0) / step)))
            for u in np.linspace(u0, u1, k + 1):
                p = a + d * u; hit = W.intersection(LineString([p, p + m * 6]))
                if hit.is_empty: continue
                dist = min(float(np.hypot(*(np.array(g.coords[0]) - p))) for g in getattr(hit, "geoms", [hit]))
                yield e, p + m * inset, float(np.degrees(np.arctan2(d[1], d[0]))), dist - inset

    def rafters(self, walls, *, step=.6, w=.09, h=.15, mat="wood_soffit", inset=.06, tail="cut", ends=.35, edges=None, lod=MID, tint=None, into=.05):
        """Exposed rafter tails under a sloping soffit, from the wall to just short of the eave. tail: 'square', 'cut' (plumb and splayed),
        'ogee', or your own underside as points (distance from the tail end, height below the soffit), for example [(0, 0), (0, -.12), (.6, -.12), (.6, -.24)]."""
        s = self.S[0] if getattr(self, "_slope", True) else 0.0; z = self.z - getattr(self, "_drop", .1); b = self.b
        for e, p, rot, dist in self.along(walls, step, inset=inset, ends=ends, edges=edges):
            L = dist + into; zt = lambda y: z + s * (y + inset) + .002; prof = {"square": [(0, 0), (0, -h)], "cut": [(0, 0), (0, -h * .45), (h * .75, -h)], "ogee": [(0, 0), (0, -h * .3), (h * .25, -h * .38), (h * .5, -h * .62), (h * .62, -h * .92), (h * .95, -h)]}.get(tail) if isinstance(tail, str) else list(tail)
            with b.at(p[0], p[1], 0, rot=rot, lod=lod) as q:
                q.quad((0, 0, zt(0) - h), (0, L, zt(L) - h), (w * .8, L, zt(L)), (w * .8, 0, zt(0)), mat, tint=tint, lod=(1,)); q.quad((0, L, zt(L) - h), (0, 0, zt(0) - h), (-w * .8, 0, zt(0)), (-w * .8, L, zt(L)), mat, tint=tint, lod=(1,))  # from afar: a wedge
                for l in (0,):
                    pr = prof if l == 0 else ([(0, 0), (0, -h)] if tail == "square" else [(0, 0), (min(h * .7, L * .5), -h)])
                    side = [(y, zt(y) + dz) for y, dz in pr] + [(L, zt(L) - h), (L, zt(L))]; R = [(w / 2, y, zz) for y, zz in side]; q.poly(R[::-1] if _area(side) > 0 else R, mat, tint=tint, lod=(l,)); Lf = [(-w / 2, y, zz) for y, zz in side]; q.poly(Lf if _area(side) > 0 else Lf[::-1], mat, tint=tint, lod=(l,))
                    for (y0, z0), (y1, z1) in zip(side[:-2], side[1:-1]): q.quad((-w / 2, y1, z1), (w / 2, y1, z1), (w / 2, y0, z0), (-w / 2, y0, z0), mat, tint=tint, lod=(l,))
        return self

    def gutter(self, profile, mat, *, drop=.05, lod=MID, edges=None):
        """Gutter hung on the eave line."""
        back = Profile(0, profile.height).to(0, 0)          # its rear side: without it one looks from below between fascia and gutter at the sky
        for r, c in ((self.ring, True),) if edges is None else [([self.ring[e], self.ring[(e + 1) % len(self.ring)]], False) for e in edges]: self.b.sweep(r, back, mat, z=self.z - drop - profile.height, closed=c, lod=FINE, min_out=(0, 0, 0), caps=False)
        self.b.sweep(self.ring, profile, mat, z=self.z - drop - profile.height, closed=True, lod=lod, min_out=(0, .04, .3)) if edges is None else [self.b.sweep([self.ring[e], self.ring[(e + 1) % len(self.ring)]], profile, mat, z=self.z - drop - profile.height, lod=lod, min_out=(0, .04, .3)) for e in edges]; return self

    def snow_guards(self, rows=2, step=.6, *, first=.45, gap=.35, mat="copper_brown", edges=None):
        """Small metal fins in rows above the eaves of the main slope, `first` metres up from its lower edge."""
        k = len(self.S) - 1; b = self.b
        for f in self.facets:
            e = f["e"]
            if f["k"] != k or (edges is not None and e not in edges) or self.F.s[e] < 1e-9: continue
            d, n = self.F.d[e], self.F.n[e]; sl = self.S[k] / self.F.s[e]; t0 = self.T[k] * self.F.s[e]; r = f["ring"]; u = (r - self.ring[e]) @ d
            for i in range(rows):
                y = first + i * gap; us = np.arange(u.min() + step * (.5 if i % 2 else 1.0), u.max(), step); P = self.ring[e] + d * us[:, None] + n * (t0 + y); P = P[_inside(r, P)]
                if not len(P): continue
                z = self._z(k, e, P); w = .035; h = .07; A = np.c_[P - d * w, z]; B = np.c_[P + d * w, z]; T = np.c_[P + n * .02, z + h]; V = np.stack([A, B, T], 1).reshape(-1, 3); I = np.arange(len(V)).reshape(-1, 3); N = np.broadcast_to(np.r_[-n, .2], V.shape); b.emit(V, I, N, V[:, [0, 2]], mat, lod=FINE); b.emit(V, I[:, ::-1], -N, V[:, [0, 2]], mat, lod=FINE)
        return self

    def step_face(self, k, h, mat, lod=MID):
        """Vertical board along the lower edge of stage k, for example the face of a built-in gutter."""
        for f in self.facets:
            if f["k"] != k: continue
            t = (f["ring"] @ self.F.n[f["e"]] - self.F.c[f["e"]]) / self.F.s[f["e"]]; r = f["ring"][np.abs(t - self.T[k]) < 1e-3]
            if len(r) < 2: continue
            u = r @ self.F.d[f["e"]]; a, c = r[np.argmin(u)], r[np.argmax(u)]; self.b.quad([*a, self.Z[k] - h], [*c, self.Z[k] - h], [*c, self.Z[k]], [*a, self.Z[k]], mat, lod=lod)

    # ------------------------------------------------------------ things on the roof
    def dormer(self, x, y, w, h, *, kind="gable", pitch=35.0, window=None, wall="siding_white", mat=None, over=.12, face=0.0, sill=.0):
        """A dormer whose front stands at plan point (x, y), w wide and h high to its eave. kind: gable, hip, shed or segment (flat arched head)."""
        if not _inside(self.ring, np.array([[x, y]], float))[0]: raise ValueError(f"dormer at ({x:.2f}, {y:.2f}) lies outside the roof '{self.name}'")
        f = self._facet_at(x, y); s = self.S[f["k"]]; z0 = self.height(x, y); d = self.F.d[f["e"]]; rot = np.degrees(np.arctan2(d[1], d[0])); m = mat or self.mat; a = w / 2; t = np.tan(np.radians(pitch)); rise = a * t if kind in ("gable", "hip") else 0; arc = [(a * np.cos(q), h + (np.sin(q) - np.sin(.62)) / (1 - np.sin(.62)) * w * .15) for q in np.linspace(.62, np.pi - .62, 9)] if kind == "segment" else []; arc = [(xx * a / arc[0][0], zz) for xx, zz in arc] if arc else []
        back = lambda z: (z) / s; b = self.b  # how far into the slope a height z above the sill line runs
        with b.at(x, y, z0, rot=rot) as p:
            front = [(-a, 0, -.05), (a, 0, -.05), (a, 0, h)] + ([(0, 0, h + rise)] if kind == "gable" else [(xx, 0, zz) for xx, zz in arc[1:-1]]) + [(-a, 0, h)]
            if window: x0, x1, v0, v1 = window.cell(0); q = sill + .08; hole = [(x0, 0, q + v0), (x0, 0, q + v1), (x1, 0, q + v1), (x1, 0, q + v0)]; p.poly(front, wall, holes=[hole], lod=MID); p.put(window.part(wall), 0, 0, q, lod=MID); p.poly(front, wall, lod=FAR); xx0, xx1, vv0, vv1 = window.bounds(); p.quad((xx0, -.03, q + vv0), (xx1, -.03, q + vv0), (xx1, -.03, q + vv1), (xx0, -.03, q + vv1), window.glass, lod=FAR)
            else: p.poly(front, wall)
            for sx in (-1, 1): tri = [(sx * a, 0, -.05), (sx * a, 0, h), (sx * a, back(h), h)]; p.poly(tri if sx < 0 else tri[::-1], wall)
            o = over; ov = a + o; e = h - o * (t if kind != "shed" else 0); yb = back(h + rise) + .05; ye = back(e)
            if arc:
                k = 1 + o / a; A = np.array([(xx * k, -o, zz + .05) for xx, zz in arc[::-1]]); B = np.array([(xx * k, back(zz) + .05, zz + .05) for xx, zz in arc[::-1]]); p.grid(np.stack([A, B], 1), m); D = A - [0, 0, .11]; p.grid(np.stack([D, A], 1), "paint_white"); E = np.array([(xx * k, 0, zz - .06) for xx, zz in arc[::-1]]); p.grid(np.stack([D, E], 1), "paint_white", lod=MID, flip=True)
                for sx in (-1, 1): q = [(sx * ov, -o, h - .06), (sx * ov, back(h), h - .06), (sx * ov, back(h), h + .05), (sx * ov, -o, h + .05)]; p.quad(*q[::(1 if sx > 0 else -1)], "paint_white", lod=MID); u = [(sx * ov, -o, h - .06), (sx * ov, back(h), h - .06), (sx * a, back(h), h - .06), (sx * a, -o, h - .06)]; p.quad(*u[::(-1 if sx > 0 else 1)], "paint_white", lod=MID)
                return
            if kind == "shed": k = .18; p.poly([(-ov, -o, h - o * k), (ov, -o, h - o * k), (ov, h / max(s - k, .05), h + k * h / max(s - k, .05)), (-ov, h / max(s - k, .05), h + k * h / max(s - k, .05))], m); return
            yf = 0.0 if kind == "gable" else a; top = h + rise
            for sx in (-1, 1):
                q = [(sx * ov, -o, e), (0, (yf - o) if kind == "hip" else -o, top), (0, yb, top), (sx * ov, ye, e)]; q = q if sx < 0 else q[::-1]; p.poly(q, m); p.poly([(u, v, zz - .05) for u, v, zz in q[::-1]], "paint_white", lod=MID)
                p.quad(*( [(sx * ov, -o, e - .06), (sx * ov, ye, e - .06), (sx * ov, ye, e), (sx * ov, -o, e)][::(1 if sx > 0 else -1)]), "paint_white", lod=MID)
            if kind == "hip": p.poly([(-ov, -o, e), (ov, -o, e), (0, yf - o, top)], m)
            else:
                for sx in (-1, 1): q = [(sx * ov, -o, e - .08), (sx * ov, -o, e), (0, -o, top), (0, -o, top - .08)]; p.poly(q if sx > 0 else q[::-1], "paint_white", lod=MID)

    def finish(self):
        _LABEL.append(f"surface of '{self.name}'"); self._surface()
        if self.tiles["on"]: _LABEL[-1] = f"tile ends of '{self.name}'"; self._tile_edges(self.tiles["seg"], self.tiles["rim"])
        _LABEL[-1] = f"ridge and hip tiles of '{self.name}'"
        if self.caps:
            L = self.lines(tiled=True); cut = [_inside(h, np.array([(a + c)[:2] / 2 for a, c in L["ridge"] + L["hip"]]).reshape(-1, 2)) for h in self.holes]
            for i, (a, c) in enumerate(L["ridge"] + L["hip"]):
                if np.linalg.norm(c - a) > .3 and not any(h[i] for h in cut): self._cap(a, c)
            for a, c in L["valley"] if self.valley else (): d = unit(c - a); s = unit(np.cross(d, [0, 0, 1.0])) * .09; u = np.array([0, 0, .035]); self.b.quad(a + s + u, c + s + u, c - s + u, a - s + u, self.valley, lod=FINE)
        _LABEL.pop()
        if self.shadow: self._shadow()

    def _shadow(self):
        """Closed solid under the roof planes, for the far shadow cascades."""
        P, I = [], []; n = 0; zb = self.z - .25
        def add(V, T): nonlocal n; P.append(V); I.append(np.asarray(T) + n); n += len(V)
        for ring, z in [(f["ring"], f["z"]) for f in self.facets] + [(d, np.full(len(d), self.Z[-1])) for d in self.decks]: T = earcut2([ring]); add(np.c_[ring, z], T); add(np.c_[ring, np.full(len(ring), zb)], T[:, ::-1])
        r = self.ring; m = len(r); i = np.arange(m); j = (i + 1) % m; z = np.full(m, self.z); add(np.r_[np.c_[r, np.full(m, zb)], np.c_[r, z]], np.r_[np.c_[i, j, j + m], np.c_[i, j + m, i + m]])
        self.b.shadow(np.vstack(P), np.vstack(I))


def _inside(ring, P):
    """Which plan points lie inside a polygon."""
    r = np.asarray(ring, float); P = np.asarray(P, float).reshape(-1, 2); a, b = r, np.roll(r, -1, 0); x, y = P[:, :1], P[:, 1:]; c = (a[:, 1] > y) != (b[:, 1] > y)
    with np.errstate(divide="ignore", invalid="ignore"): return (c & (x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0])).sum(1) % 2 == 1


def _area(p): p = np.asarray(p); return (np.roll(p[:, 1], -1) * p[:, 0] - np.roll(p[:, 0], -1) * p[:, 1]).sum() / 2


# ---------------------------------------------------------------------------------------------- flat roofs and roof furniture
@method(Part)
def flat_roof(self, ring, z, mat="roof_membrane", *, parapet=0.0, thick=.3, wall_mat=None, coping=None, coping_mat=None, tint=None, holes=()):
    """Flat roof at height z inside a wall ring. parapet: height of the wall above the roof (its inner face and coping are drawn here; give the
    outer wall z1 = z + parapet)."""
    inner = offset_ring(ring, -thick) if parapet else _clean_ring(ring); hs = [np.c_[np.asarray(h, float), np.full(len(h), z)] for h in holes]; self.poly(np.c_[inner, np.full(len(inner), z)], mat, holes=hs, tint=tint)
    if parapet:
        r = _clean_ring(ring); zt = z + parapet; w = wall_mat or mat; cm = coping_mat or w
        for l in ALL: self._ribbon(inner[::-1], z, zt, w, 30, tint, None, (l,))
        c = coping or Prof.coping(.05, .1); h = c.height; self.sweep(r, c, cm, z=zt, closed=True, min_out=(0, 0, .3)); self.sweep(inner[::-1], Prof.coping(.03, h), cm, z=zt, closed=True, lod=FINE)
        from shapely.geometry import Polygon
        self.poly(np.c_[r, np.full(len(r), zt + h)], cm, holes=[np.c_[inner[::-1], np.full(len(inner), zt + h)]])


@method(Part)
def skylight(self, w, l, h=.35, *, kind="ridge", mat="roof_copper", glass="glass_frosted", bays=6, curb=.25):
    """Skylight standing on the local ground plane, w across (y) and l long (x), centred. kind: 'ridge' (lantern with sloping glass), 'flat', 'shed'."""
    a, c = l / 2, w / 2; self.box(-a, a, -c, c, 0, curb, mat, skip="D")
    if kind == "flat": self.box(-a + .05, a - .05, -c + .05, c - .05, curb, curb + .06, glass, skip="D"); return
    t = curb + h; zf = [(-c, curb), (0, t), (c, curb)] if kind == "ridge" else [(-c, curb), (c, t)]
    for (y0, z0), (y1, z1) in zip(zf[:-1], zf[1:]):
        self.quad((-a, y0, z0), (a, y0, z0), (a, y1, z1), (-a, y1, z1), glass); n = unit(np.array([0, z0 - z1, y1 - y0]))
        for x in np.linspace(-a, a, bays + 1): x = np.clip(x, -a + .025, a - .025); A, B = np.array([x, y0, z0]), np.array([x, y1, z1]); e = np.array([.025, 0, 0]); self.quad(A - e + n * .03, A + e + n * .03, B + e + n * .03, B - e + n * .03, mat, lod=FINE)
    end = zf + ([] if kind == "ridge" else [(c, curb)]); end = end if _area(end) > 0 else end[::-1]
    for s in (-1, 1): self.poly([(s * a, y, z) for y, z in (end if s > 0 else end[::-1])], mat)
    if kind == "shed": self.quad((a, c, curb), (-a, c, curb), (-a, c, t), (a, c, t), mat)


@method(Part)
def equipment(self, w, d, h, *, mat="hvac", louvers=True, curb=.15):
    """Rooftop unit: a metal box on a curb with louvred front, centred on the local origin."""
    a, c = w / 2, d / 2; self.box(-a + .05, a - .05, -c + .05, c - .05, 0, curb, "metal_panel_dark", skip="DT", lod=MID); self.box(-a, a, -c, c, curb, h, mat, skip="D")
    if louvers and w > .8 and h > .7:
        for y, r in ((-c - .012, 0), (c + .012, 180)):
            with self.at(0, y, 0, rot=r, lod=FINE) as p: p.quad((-a * .7, 0, curb + h * .2), (a * .7, 0, curb + h * .2), (a * .7, 0, h * .85), (-a * .7, 0, h * .85), "louver")


@method(Part)
def chimney(self, w, d, h, mat, *, cap_mat="limestone", pots=0, below=1.5):
    """Chimney stack on a roof, centred on the local origin, reaching `below` metres under it."""
    a, c = w / 2, d / 2; self.box(-a, a, -c, c, -below, h - .12, mat, skip="DT"); self.box(-a - .06, a + .06, -c - .06, c + .06, h - .12, h, cap_mat)
    for k in range(pots):
        with self.at((k - (pots - 1) / 2) * w / pots, 0, h) as p: p.revolve(Profile(.13, 0).to(.11, .35).to(.13, .38), "terracotta_cream", n=(10, 6, 0), lod=MID)
