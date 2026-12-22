"""Polygons from centrelines with varying width."""
import numpy as np, shapely
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union


def ribbon(line, wid, cap=0.0):
    """Clean polygon of a line whose width changes along it; cap = extra length at both ends."""
    q = np.asarray(line, float); w = np.broadcast_to(np.asarray(wid, float), (len(q),)) / 2
    if len(q) < 2: return Polygon()
    t = np.gradient(q, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); n = np.c_[-t[:, 1], t[:, 0]]
    if cap: q = q.copy(); q[0] -= t[0] * cap; q[-1] += t[-1] * cap
    L = q + n * w[:, None]; R = q - n * w[:, None]; p = Polygon(np.r_[L, R[::-1]])
    if p.is_valid: return p
    quads = [Polygon([L[i], L[i + 1], R[i + 1], R[i]]) for i in range(len(q) - 1)]; return unary_union([z if z.is_valid else z.convex_hull for z in quads] + [LineString([q[i], q[i + 1]]).buffer(min(w[i], w[i + 1]) * .98, quad_segs=6) for i in range(len(q) - 1)])
