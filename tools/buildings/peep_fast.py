"""The compiled looks of peep.py (numba)."""
import numpy as np
from numba import njit


@njit(cache=True, fastmath=True)
def _nearest(ox, oy, oz, dx, dy, dz, tmax, front, V0, E1, E2, kind, order, bmin, bmax, left, cnt, stack, enter):
    """Nearest face along a ray; front: only those that the game draws from here. (distance, face, does it show its back)"""
    ix = 1.0 / dx if abs(dx) > 1e-12 else 1e12; iy = 1.0 / dy if abs(dy) > 1e-12 else 1e12; iz = 1.0 / dz if abs(dz) > 1e-12 else 1e12; best = tmax; tri = -1; back = False; sp = 1; stack[0] = 0; enter[0] = 0.0
    while sp > 0:
        sp -= 1; k = stack[sp]
        if enter[sp] > best: continue
        while k >= 0 and cnt[k] == 0:                                        # down the tree, the nearer child first
            l = left[k]; tl = tr = 1e30
            a = (bmin[l, 0] - ox) * ix; b = (bmax[l, 0] - ox) * ix; t0 = min(a, b); t1 = max(a, b)
            a = (bmin[l, 1] - oy) * iy; b = (bmax[l, 1] - oy) * iy; t0 = max(t0, min(a, b)); t1 = min(t1, max(a, b))
            a = (bmin[l, 2] - oz) * iz; b = (bmax[l, 2] - oz) * iz; t0 = max(t0, min(a, b), 0.0); t1 = min(t1, max(a, b))
            if t1 >= t0 and t0 <= best: tl = t0
            r = l + 1
            a = (bmin[r, 0] - ox) * ix; b = (bmax[r, 0] - ox) * ix; t0 = min(a, b); t1 = max(a, b)
            a = (bmin[r, 1] - oy) * iy; b = (bmax[r, 1] - oy) * iy; t0 = max(t0, min(a, b)); t1 = min(t1, max(a, b))
            a = (bmin[r, 2] - oz) * iz; b = (bmax[r, 2] - oz) * iz; t0 = max(t0, min(a, b), 0.0); t1 = min(t1, max(a, b))
            if t1 >= t0 and t0 <= best: tr = t0
            if tl <= tr:
                if tr < 1e29: stack[sp] = r; enter[sp] = tr; sp += 1
                k = l if tl < 1e29 else -1
            else:
                if tl < 1e29: stack[sp] = l; enter[sp] = tl; sp += 1
                k = r
        if k < 0: continue
        for i in range(left[k], left[k] + cnt[k]):
            t = order[i]; px = dy * E2[t, 2] - dz * E2[t, 1]; py = dz * E2[t, 0] - dx * E2[t, 2]; pz = dx * E2[t, 1] - dy * E2[t, 0]; det = E1[t, 0] * px + E1[t, 1] * py + E1[t, 2] * pz
            if abs(det) < 1e-14: continue
            if front and (kind[t] == 4 or det < 0 and kind[t] != 2): continue
            inv = 1.0 / det; sx = ox - V0[t, 0]; sy = oy - V0[t, 1]; sz = oz - V0[t, 2]; u = (sx * px + sy * py + sz * pz) * inv
            if u < -1e-6 or u > 1.000001: continue
            qx = sy * E1[t, 2] - sz * E1[t, 1]; qy = sz * E1[t, 0] - sx * E1[t, 2]; qz = sx * E1[t, 1] - sy * E1[t, 0]; v = (dx * qx + dy * qy + dz * qz) * inv
            if v < -1e-6 or u + v > 1.000001: continue
            d = (E2[t, 0] * qx + E2[t, 1] * qy + E2[t, 2] * qz) * inv
            if 1e-5 < d < best: best = d; tri = t; back = kind[t] == 4 or det < 0 and kind[t] != 2
    return best, tri, back


@njit(cache=True, fastmath=True)
def backs(ox, oy, oz, a0, da, na, e0, de, ne, far, gap, V0, E1, E2, kind, order, bmin, bmax, left, cnt):
    """Faces of this building that a look from here meets first and from behind, with no front within `gap` behind them, and which share of all looks meets a back."""
    out = np.empty(ne * na, np.int32); n = 0; backs = 0; stack = np.empty(400, np.int64); enter = np.empty(400)
    for i in range(ne):
        ce, se = np.cos(e0 + i * de), np.sin(e0 + i * de); step = da / max(ce, .25); m = int(na * da / step) + 1
        for j in range(m):
            a = a0 + j * step; dx, dy = ce * np.sin(a), ce * np.cos(a); t, k, back = _nearest(ox, oy, oz, dx, dy, se, far, False, V0, E1, E2, kind, order, bmin, bmax, left, cnt, stack, enter)
            if not back or kind[k] != 1: continue
            backs += 1
            if _nearest(ox, oy, oz, dx, dy, se, t + gap, True, V0, E1, E2, kind, order, bmin, bmax, left, cnt, stack, enter)[1] < 0 and n < len(out): out[n] = k; n += 1
    return out[:n], backs / max(1, ne * na)


@njit(cache=True, fastmath=True)
def look(ox, oy, oz, a0, da, na, e0, de, ne, far, V0, E1, E2, kind, order, bmin, bmax, left, cnt):
    """A picture in steps of azimuth and height: what is seen (face, distance) and, where the first face shows its back, that face and its distance."""
    see = np.full((ne, na), -1, np.int32); dist = np.full((ne, na), 1e9, np.float32); first = np.full((ne, na), -1, np.int32); at = np.full((ne, na), 1e9, np.float32); stack = np.empty(400, np.int64); enter = np.empty(400)
    for i in range(ne):
        ce, se = np.cos(e0 + i * de), np.sin(e0 + i * de)
        for j in range(na):
            a = a0 + j * da; dx, dy = ce * np.sin(a), ce * np.cos(a); t, k, back = _nearest(ox, oy, oz, dx, dy, se, far, False, V0, E1, E2, kind, order, bmin, bmax, left, cnt, stack, enter)
            if k < 0 and se < .06: t, k, back = _nearest(ox, oy, oz, dx, dy, se, 400.0, False, V0, E1, E2, kind, order, bmin, bmax, left, cnt, stack, enter)          # under the ground? the curtain is far away
            if back:
                if t < far or kind[k] > 2: first[i, j] = k; at[i, j] = t
                t, k, _ = _nearest(ox, oy, oz, dx, dy, se, 300.0, True, V0, E1, E2, kind, order, bmin, bmax, left, cnt, stack, enter)
            if k >= 0: see[i, j] = k; dist[i, j] = t
    return see, dist, first, at
