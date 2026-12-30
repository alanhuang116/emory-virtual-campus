"""The picture that above.py takes of a building, in a module of its own: compiled code that belongs to a script which starts several processes cannot be kept from one run to the next."""
import math
import numpy as np
from numba import njit
SEAM = .003          # metres by which every face reaches over its edges: where a corner of one face lies on the edge of another, rays would slip through a crack that nobody sees


@njit(cache=True)
def look(T, front, res, ox, oy, w, h, gap, hits):
    """T: triangles, z toward the eye. Adds one to `hits` for every ray whose first face shows its back and has no front within `gap` behind it."""
    z = np.full((h, w), -1e9, np.float32); f = np.full((h, w), -1e9, np.float32); who = np.full((h, w), -1, np.int32)
    for t in range(len(T)):
        ax, ay, az, bx, by, bz, cx, cy, cz = T[t, 0, 0], T[t, 0, 1], T[t, 0, 2], T[t, 1, 0], T[t, 1, 1], T[t, 1, 2], T[t, 2, 0], T[t, 2, 1], T[t, 2, 2]; det = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(det) < 1e-9: continue
        c0 = max(int(math.ceil((min(ax, bx, cx) - SEAM - ox) / res - .5)), 0); c1 = min(int(math.floor((max(ax, bx, cx) + SEAM - ox) / res - .5)), w - 1); r0 = max(int(math.ceil((min(ay, by, cy) - SEAM - oy) / res - .5)), 0); r1 = min(int(math.floor((max(ay, by, cy) + SEAM - oy) / res - .5)), h - 1)
        s = SEAM / abs(det); eu, ev, ew = s * math.hypot(cx - ax, cy - ay), s * math.hypot(bx - ax, by - ay), s * math.hypot(cx - bx, cy - by); lo, hi = min(az, bz, cz), max(az, bz, cz)
        for r in range(r0, r1 + 1):
            y = oy + (r + .5) * res
            for k in range(c0, c1 + 1):
                x = ox + (k + .5) * res; u = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / det; v = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / det
                if u >= -eu and v >= -ev and u + v <= 1 + ew:
                    q = min(max(az + u * (bz - az) + v * (cz - az), lo), hi)
                    if q > z[r, k]: z[r, k] = q; who[r, k] = t
                    if (front[t] or det > 0) and q > f[r, k]: f[r, k] = q
    for r in range(h):
        for k in range(w):
            t = who[r, k]
            if t >= 0 and z[r, k] - f[r, k] > gap: hits[t] += 1
