"""The ground beyond the fine grid. kit/survey.py goes on with the last height of the rim there; the game draws the coarse grid of the scenery round the campus (src/world/terrain/far.ts), on the
slopes behind the houses up to six metres higher or lower. install() gives the drawn heights to everything that asks the kit: walls end in the ground and not above it, doors get their steps."""
from __future__ import annotations
import functools, gzip, json, os
import numpy as np
from kit import building, survey
from kit.mesh import ROOT

FINE = survey.ground_height
LOOSE = .85  # metres: the drawn triangles keep to the grid within .8 m (tools/ground/far.py, `tolerance`)


@functools.lru_cache(None)
def grid():
    w = json.load(open(os.path.join(ROOT, "public", "assets", "world", "world.json"), encoding="utf8"))["terrain"]["outer"]; n = w["cols"] * w["rows"]
    b = np.frombuffer(gzip.open(os.path.join(ROOT, "public", "assets", w["file"])).read(), np.uint8).astype(np.int64); z = b[:n] | (b[n:2 * n] << 8); d = ((z >> 1) ^ -(z & 1)).reshape(w["rows"], w["cols"])
    return (np.cumsum(np.cumsum(d, 1), 0) % 65536) * w["scale"] + w["offset"], float(w["x0"]), float(w["y1"]), float(w["res"])


def beyond(x, y):
    """Which campus points lie outside the fine grid."""
    Z, x0, y1, r = survey.terrain(); x, y = np.asarray(x, float), np.asarray(y, float); return (x < x0) | (x > x0 + (Z.shape[1] - 1) * r) | (y > y1) | (y < y1 - (Z.shape[0] - 1) * r)


def height(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); k = beyond(x, y); g = FINE(x, y)
    if not k.any(): return g
    Z, x0, y1, r = grid(); u, v = np.clip((x - x0) / r, 0, Z.shape[1] - 1.0001), np.clip((y1 - y) / r, 0, Z.shape[0] - 1.0001); c, q = u.astype(int), v.astype(int); fx, fy = u - c, v - q; a, b, d, e = Z[q, c], Z[q, c + 1], Z[q + 1, c], Z[q + 1, c + 1]
    return np.where(k, np.where(fx >= fy, a + (b - a) * fx + (e - b) * fy, a + (d - a) * fy + (e - d) * fx), g)


def install(): survey.ground_height = building.ground_height = height
