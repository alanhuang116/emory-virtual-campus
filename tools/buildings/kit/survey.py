"""Measured campus data in the frame of a building: lidar, ground, outlines; and fits that turn them into straight walls and exact slopes.

All heights here are world Y (metres above 280 m NAVD88), the same numbers the runtime uses."""
from __future__ import annotations
import functools, gzip, json, os
import numpy as np
from .mesh import ROOT

GEO = os.path.join(ROOT, ".cache", "geo"); BASE = 280.0
BEAM = 0.38  # metres. A lidar beam is about 0.85 m wide here and returns a roof point as soon as it touches the roof, so roof points reach this far beyond the true edge. Measured on 149 free edges
             # of the campus: middle between the last undivided roof beam and the first undivided ground beam 0.31, middle of the divided beams 0.43, the outlines of OSM 0.34, photographs of Carlos Hall 0.40.


@functools.lru_cache(None)
def terrain():
    """The ground the game draws: (heights, x0, y1, res), decoded from public/assets/world exactly like src/world/terrainData.ts does."""
    w = json.load(open(os.path.join(ROOT, "public", "assets", "world", "world.json"), encoding="utf8"))["terrain"]["core"]; n = w["cols"] * w["rows"]
    b = np.frombuffer(gzip.open(os.path.join(ROOT, "public", "assets", w["file"])).read(), np.uint8).astype(np.int64); z = b[:n] | (b[n:2 * n] << 8); d = ((z >> 1) ^ -(z & 1)).reshape(w["rows"], w["cols"])
    return (np.cumsum(np.cumsum(d, 1), 0) % 65536) * w["scale"] + w["offset"], float(w["x0"]), float(w["y1"]), float(w["res"])


@functools.lru_cache(None)
def steps():
    """The cells of the ground that a retaining wall, a stair or the rim of a pit cuts, each with a small mesh of its own (cuts.bin.gz of tools/ground/cut.py): (cell numbers, first corner, first triangle, u, v, height, triangles)."""
    w = json.load(open(os.path.join(ROOT, "public", "assets", "world", "world.json"), encoding="utf8"))["terrain"]["core"]; n = (w["cols"] - 1) * (w["rows"] - 1); none = np.zeros(1, np.int64), np.zeros(1), np.zeros((1, 4), np.int64)
    if "cut" not in w: return np.zeros(0, np.int64), none[0], none[0], none[1], none[1], none[1], none[2]
    b = np.frombuffer(gzip.open(os.path.join(ROOT, "public", "assets", w["cut"]["file"])).read(), np.uint8); k, nv, nt = np.frombuffer(b[:12].tobytes(), "<u4").astype(int); o = 12; at = np.frombuffer(b[o:o + 4 * k].tobytes(), "<u4"); o += 4 * k; cv, ct = b[o:o + k].astype(np.int64), b[o + k:o + 2 * k].astype(np.int64); o += 2 * k
    u, v = b[o:o + nv] / 128, b[o + nv:o + 2 * nv] / 128; h = w["offset"] + w["scale"] * (b[o + 2 * nv:o + 3 * nv].astype(int) | (b[o + 3 * nv:o + 4 * nv].astype(int) << 8)); o += 4 * nv; T = np.stack([b[o + i * nt:o + (i + 1) * nt] for i in range(4)], 1).astype(np.int64); cell = np.full(n, -1, np.int64); cell[at] = np.arange(k)
    return cell, np.r_[0, np.cumsum(cv)], np.r_[0, np.cumsum(ct)], u, v, h, T


def ground_height(x, y):
    """Drawn ground at campus points, with its steps."""
    from . import _fast
    Z, x0, y1, r = terrain(); x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); return _fast.ground(Z, ((x - x0) / r).ravel(), ((y1 - y) / r).ravel(), *steps()).reshape(x.shape)


@functools.lru_cache(None)
def _lidar(): d = np.load(os.path.join(GEO, "lidar_core.npz")); return d["xyz"], d["cls"]


@functools.lru_cache(None)
def buildings():
    """data/geo/buildings.json by id. Buildings newer than the 2018 lidar carry b["measured"] = dict(eaves, top, roof, ...) read off aerial photographs
    (data/geo/measured_heights.json); those that do not exist above ground are left out."""
    B = {b["id"]: b for b in json.load(open(os.path.join(ROOT, "data", "geo", "buildings.json"), encoding="utf8"))}; f = os.path.join(ROOT, "data", "geo", "measured_heights.json")
    for k, m in (json.load(open(f, encoding="utf8")) if os.path.exists(f) else {}).items():
        if isinstance(m, dict) and k in B: B.pop(k) if m.get("none") else B[k].update(measured=m)
    return B


def footprint(osm_id): """Outline from data/geo/buildings.json in campus metres. Around the Quad it follows the eaves, not the walls."""; return np.array(buildings()[osm_id]["footprint"], float)


@functools.lru_cache(None)
def _emory(): return json.load(open(os.path.join(ROOT, ".cache", "ref", "quad", "_tools", "emory_foot.json"), encoding="utf8"))


def emory_outline(number): """Emory's own outlines by building number, campus metres. A third source, for measuring only; some are shifted by a metre or two."""; return [np.array(p["o"], float) for o in _emory() if o["name"].strip() == str(number) for p in o["polys"]]


def main_angle(ring):
    """Direction of the walls in degrees, -45..45: the length-weighted mean of all edges modulo 90."""
    r = np.asarray(ring, float); e = np.roll(r, -1, 0) - r; L = np.hypot(*e.T); return float(np.degrees(np.angle((L * np.exp(4j * np.arctan2(e[:, 1], e[:, 0]))).sum())) / 4)


class Survey:
    """Lidar around a building, turned into its frame: x to the right along the front, y into the building."""

    def __init__(self, origin, angle, reach=80.0):
        self.o = np.asarray(origin, float); self.angle = float(angle); a = np.radians(angle); self.R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); P, C = _lidar(); m = (np.abs(P[:, 0] - self.o[0]) < reach) & (np.abs(P[:, 1] - self.o[1]) < reach)
        p = P[m].astype(float); self.xy = (p[:, :2] - self.o) @ self.R.T; self.z = p[:, 2] - BASE; self.cls = C[m]; self.roof = self.cls == 6

    def local(self, p): return (np.asarray(p, float) - self.o) @ self.R.T
    def campus(self, p): return np.asarray(p, float) @ self.R + self.o

    def pick(self, x=None, y=None, z=None, roof=True):
        """Mask of points inside the given (low, high) ranges."""
        m = self.roof.copy() if roof else np.ones(len(self.z), bool)
        for v, r in ((self.xy[:, 0], x), (self.xy[:, 1], y), (self.z, z)):
            if r is not None: m &= (v > r[0]) & (v < r[1])
        return m

    def edge(self, axis, guess, inside, along, z=None, deep=2.5, beam=BEAM):
        """Where a roof ends, to a few centimetres. axis 'x' or 'y': the coordinate that is constant along the edge; guess: its rough value; inside: +1 if the
        roof lies on the larger side; along: range of the other coordinate. The number of points grows linearly inward; the edge lies `beam` inside the place where that
        line starts (see BEAM). For a sloping roof read the height of the eave at this corrected line."""
        i = 0 if axis == "x" else 1; m = self.pick(z=z) & (self.xy[:, 1 - i] > along[0]) & (self.xy[:, 1 - i] < along[1]); d = np.sort((self.xy[m, i] - guess) * inside); d = d[(d > -1.5) & (d < deep)]; n = np.arange(1, len(d) + 1); k = (d > .4) & (d < deep - .05)
        if k.sum() < 5: return float("nan")
        s, c = np.polyfit(d[k], n[k], 1); return float(guess - inside * c / s + inside * beam)

    def plane(self, x, y, z=None):
        """Robust plane through the roof points in a box. Returns dict(a, b, c: z = a x + b y + c, pitch in degrees, rms, n)."""
        m = self.pick(x, y, z); q, t = np.c_[self.xy[m], np.ones(m.sum())], self.z[m]; k = np.ones(len(t), bool); s = np.zeros(3)
        for _ in range(8):
            if k.sum() < 4: return None
            s = np.linalg.lstsq(q[k], t[k], rcond=None)[0]; r = np.abs(t - q @ s); k = r < max(.06, 2.2 * np.median(r[k]))
        return dict(a=float(s[0]), b=float(s[1]), c=float(s[2]), pitch=float(np.degrees(np.arctan(np.hypot(*s[:2])))), rms=float(np.sqrt(np.mean((t[k] - q[k] @ s) ** 2))), n=int(k.sum()))

    def snap_outline(self, ring, search=1.8, min_len=2.0, z=None, square=True):
        """Move every edge of a rough outline (local frame) onto the edge of the roof in the lidar. Edges are first made parallel to the axes
        (square=True). Short edges keep the position they had. Returns the new ring."""
        r = np.asarray(ring, float); n = len(r); lines = []
        for i in range(n):
            a, b = r[i], r[(i + 1) % n]; d = b - a; L = np.hypot(*d); hor = abs(d[0]) >= abs(d[1]); ax = "y" if hor else "x"; k = 1 if hor else 0; g = (a[k] + b[k]) / 2; inside = (1 if d[0] > 0 else -1) if hor else (-1 if d[1] > 0 else 1); lo, hi = sorted((a[1 - k], b[1 - k])); v = float("nan")
            if L > min_len: v = self.edge(ax, g, inside, (lo + .5, hi - .5), z)
            lines.append([ax, v if np.isfinite(v) and abs(v - g) < search else g])
        out = []
        for i in range(n):
            (a0, v0), (a1, v1) = lines[i - 1], lines[i]
            if a0 == a1: out.append(r[i] if not square else ((r[i][0], v1) if a1 == "y" else (v1, r[i][1]))); continue
            out.append((v0, v1) if a0 == "x" else (v1, v0))
        return np.array(out)

    def bumps(self, height, min_h=.45, cell=.6, min_n=4, skip=()):
        """Clusters of roof points standing above the model: rooftop units, vents, ducts. height(x, y) = modelled roof. Returns dicts(x, y, w, d, rot, z0, h)."""
        from scipy.ndimage import label
        m = (self.cls == 6) | (self.cls == 1) | (self.cls == 5); q, z = self.xy[m], self.z[m]; b = np.array([height(*p) for p in q]); up = np.isfinite(b) & (z > b + min_h) & (z < b + 9); q, z, b = q[up], z[up], b[up]; out = []
        if not len(q): return out
        mn = q.min(0); g = ((q - mn) / cell).astype(int); G = np.zeros(g.max(0) + 1, bool); G[g[:, 0], g[:, 1]] = True; lab, _ = label(G, np.ones((3, 3))); L = lab[g[:, 0], g[:, 1]]
        for k in range(1, L.max() + 1):
            s = L == k
            if s.sum() < min_n: continue
            p = q[s]; lo, hi = p.min(0) - .2, p.max(0) + .2; out.append(dict(x=float((lo[0] + hi[0]) / 2), y=float((lo[1] + hi[1]) / 2), w=float(hi[0] - lo[0]), d=float(hi[1] - lo[1]), z0=float(np.median(b[s])), h=float(np.percentile(z[s] - b[s], 85)), n=int(s.sum())))
        return out
