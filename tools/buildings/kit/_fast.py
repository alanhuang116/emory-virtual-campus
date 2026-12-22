"""Compiled inner loops (numba): smooth normals, ray casting for ambient occlusion, T-junction search, height raster."""
import numpy as np
from numba import njit, prange


@njit(cache=True)
def crease_accumulate(key, order, face, F, U, ca):
    n = len(key); N = np.zeros((n, 3)); a = 0
    while a < n:
        b = a
        while b < n and key[b] == key[a]: b += 1
        for i in range(a, b):
            p = face[order[i]]
            for j in range(a, b):
                q = face[order[j]]
                if U[p, 0] * U[q, 0] + U[p, 1] * U[q, 1] + U[p, 2] * U[q, 2] >= ca:
                    for c in range(3): N[order[i], c] += F[q, c]
        a = b
    return N


# ---------------------------------------------------------------------------------------------- bounding volume hierarchy
@njit(cache=True)
def bvh_build(V0, V1, V2, leaf=4):
    n = len(V0); lo = np.minimum(np.minimum(V0, V1), V2); hi = np.maximum(np.maximum(V0, V1), V2); cen = (lo + hi) * 0.5
    order = np.arange(n); cap = max(2 * n, 2); bmin = np.empty((cap, 3)); bmax = np.empty((cap, 3)); left = np.zeros(cap, np.int64); cnt = np.zeros(cap, np.int64)
    stack = np.empty((256, 3), np.int64); sp = 0; nn = 1; stack[0, 0] = 0; stack[0, 1] = 0; stack[0, 2] = n; sp = 1
    while sp > 0:
        sp -= 1; k, a, b = stack[sp, 0], stack[sp, 1], stack[sp, 2]
        cl = np.full(3, np.inf); ch = np.full(3, -np.inf)
        for c in range(3): bmin[k, c] = np.inf; bmax[k, c] = -np.inf
        for i in range(a, b):
            t = order[i]
            for c in range(3):
                bmin[k, c] = min(bmin[k, c], lo[t, c]); bmax[k, c] = max(bmax[k, c], hi[t, c]); cl[c] = min(cl[c], cen[t, c]); ch[c] = max(ch[c], cen[t, c])
        ax = 0
        if ch[1] - cl[1] > ch[ax] - cl[ax]: ax = 1
        if ch[2] - cl[2] > ch[ax] - cl[ax]: ax = 2
        if b - a <= leaf or ch[ax] - cl[ax] < 1e-9 or sp > 250: left[k] = a; cnt[k] = b - a; continue
        sub = order[a:b].copy(); o = np.argsort(cen[sub, ax])
        for i in range(b - a): order[a + i] = sub[o[i]]
        m = (a + b) // 2; left[k] = nn; cnt[k] = 0
        stack[sp, 0] = nn; stack[sp, 1] = a; stack[sp, 2] = m; sp += 1
        stack[sp, 0] = nn + 1; stack[sp, 1] = m; stack[sp, 2] = b; sp += 1; nn += 2
    return order, bmin[:nn].copy(), bmax[:nn].copy(), left[:nn].copy(), cnt[:nn].copy()


@njit(cache=True, fastmath=True)
def _hit(ox, oy, oz, dx, dy, dz, tmax, V0, E1, E2, order, bmin, bmax, left, cnt, stack):
    """Nearest hit distance along a ray and the triangle, or (tmax, -1)."""
    ix = 1.0 / dx if abs(dx) > 1e-12 else 1e12; iy = 1.0 / dy if abs(dy) > 1e-12 else 1e12; iz = 1.0 / dz if abs(dz) > 1e-12 else 1e12
    best = tmax; tri = -1; sp = 1; stack[0] = 0
    while sp > 0:
        sp -= 1; k = stack[sp]
        a = (bmin[k, 0] - ox) * ix; b = (bmax[k, 0] - ox) * ix; t0 = min(a, b); t1 = max(a, b)
        a = (bmin[k, 1] - oy) * iy; b = (bmax[k, 1] - oy) * iy; t0 = max(t0, min(a, b)); t1 = min(t1, max(a, b))
        a = (bmin[k, 2] - oz) * iz; b = (bmax[k, 2] - oz) * iz; t0 = max(t0, min(a, b)); t1 = min(t1, max(a, b))
        if t1 < max(t0, 0.0) or t0 > best: continue
        if cnt[k] == 0: stack[sp] = left[k]; stack[sp + 1] = left[k] + 1; sp += 2; continue
        for i in range(left[k], left[k] + cnt[k]):
            t = order[i]; px = dy * E2[t, 2] - dz * E2[t, 1]; py = dz * E2[t, 0] - dx * E2[t, 2]; pz = dx * E2[t, 1] - dy * E2[t, 0]
            det = E1[t, 0] * px + E1[t, 1] * py + E1[t, 2] * pz
            if abs(det) < 1e-14: continue
            inv = 1.0 / det; sx = ox - V0[t, 0]; sy = oy - V0[t, 1]; sz = oz - V0[t, 2]; u = (sx * px + sy * py + sz * pz) * inv
            if u < -1e-7 or u > 1.0000001: continue
            qx = sy * E1[t, 2] - sz * E1[t, 1]; qy = sz * E1[t, 0] - sx * E1[t, 2]; qz = sx * E1[t, 1] - sy * E1[t, 0]; v = (dx * qx + dy * qy + dz * qz) * inv
            if v < -1e-7 or u + v > 1.0000001: continue
            d = (E2[t, 0] * qx + E2[t, 1] * qy + E2[t, 2] * qz) * inv
            if 1e-5 < d < best: best = d; tri = t
    return best, tri


@njit(cache=True, parallel=True, fastmath=True)
def ray_hits(O, D, tmax, V0, E1, E2, order, bmin, bmax, left, cnt):
    n = len(O); T = np.empty(n); K = np.empty(n, np.int64)
    for i in prange(n):
        T[i], K[i] = _hit(O[i, 0], O[i, 1], O[i, 2], D[i, 0], D[i, 1], D[i, 2], tmax[i], V0, E1, E2, order, bmin, bmax, left, cnt, np.empty(300, np.int64))
    return T, K


@njit(cache=True, parallel=True, fastmath=True)
def ao_bake(P, N, S, weight, R, V0, E1, E2, order, bmin, bmax, left, cnt):
    """Cosine-weighted openness, 0 closed to 1 open. S: unit-disk samples; an occluder counts less the farther away it is and not at all beyond R."""
    n = len(P); out = np.empty(n); ns = len(S)
    for i in prange(n):
        stack = np.empty(300, np.int64); nx, ny, nz = N[i, 0], N[i, 1], N[i, 2]
        sg = 1.0 if nz >= 0 else -1.0; a = -1.0 / (sg + nz); b = nx * ny * a  # orthonormal basis (Duff et al.)
        ux, uy, uz = 1.0 + sg * nx * nx * a, sg * b, -sg * nx; vx, vy, vz = b, sg + ny * ny * a, -ny
        h = np.sin(P[i, 0] * 127.1 + P[i, 1] * 311.7 + P[i, 2] * 74.7) * 43758.5453; ang = (h - np.floor(h)) * 6.2831853; ca, sa = np.cos(ang), np.sin(ang); occ = 0.0
        for k in range(ns):
            x = S[k, 0] * ca - S[k, 1] * sa; y = S[k, 0] * sa + S[k, 1] * ca; z = np.sqrt(max(0.0, 1.0 - x * x - y * y)) + 1e-4
            t, tri = _hit(P[i, 0], P[i, 1], P[i, 2], ux * x + vx * y + nx * z, uy * x + vy * y + ny * z, uz * x + vz * y + nz * z, R, V0, E1, E2, order, bmin, bmax, left, cnt, stack)
            if tri >= 0: q = 1.0 - (t / R) ** 2; occ += weight[tri] * q * q
        out[i] = 1.0 - occ / ns
    return out


# ---------------------------------------------------------------------------------------------- T-junctions
@njit(cache=True)
def tjunctions(A, B, pts, start, items, cell, mn, dims, tol):
    """For each open edge A-B: points (from a spatial hash) lying strictly inside it. Returns flat (edge, point, parameter)."""
    oe = []; op = []; ot = []
    for e in range(len(A)):
        dx, dy, dz = B[e, 0] - A[e, 0], B[e, 1] - A[e, 1], B[e, 2] - A[e, 2]; L2 = dx * dx + dy * dy + dz * dz; L = np.sqrt(L2)
        if L < 4 * tol: continue
        steps = int(L / (cell * 0.5)) + 1; last = -1
        lo = np.empty(3, np.int64); hi = np.empty(3, np.int64)
        for c in range(3): lo[c] = int((min(A[e, c], B[e, c]) - tol - mn[c]) / cell); hi[c] = int((max(A[e, c], B[e, c]) + tol - mn[c]) / cell)
        for ix in range(max(lo[0], 0), min(hi[0], dims[0] - 1) + 1):
            for iy in range(max(lo[1], 0), min(hi[1], dims[1] - 1) + 1):
                for iz in range(max(lo[2], 0), min(hi[2], dims[2] - 1) + 1):
                    k = (ix * dims[1] + iy) * dims[2] + iz
                    for q in range(start[k], start[k + 1]):
                        i = items[q]; px, py, pz = pts[i, 0] - A[e, 0], pts[i, 1] - A[e, 1], pts[i, 2] - A[e, 2]; t = (px * dx + py * dy + pz * dz) / L2
                        if t * L < 2 * tol or (1 - t) * L < 2 * tol: continue
                        rx, ry, rz = px - t * dx, py - t * dy, pz - t * dz
                        if rx * rx + ry * ry + rz * rz < tol * tol: oe.append(e); op.append(i); ot.append(t)
    return np.array(oe, dtype=np.int64), np.array(op, dtype=np.int64), np.array(ot, dtype=np.float64)


# ---------------------------------------------------------------------------------------------- height raster (check.py)
@njit(cache=True)
def raster_top(P, I, x0, y1, res, w, h, z, tid):
    """Highest surface seen from above. P in x east, y north, z up."""
    for t in range(len(I)):
        a, b, c = P[I[t, 0]], P[I[t, 1]], P[I[t, 2]]; det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(det) < 1e-9: continue
        c0 = max(int(np.floor((min(a[0], b[0], c[0]) - x0) / res - 0.5)), 0); c1 = min(int(np.ceil((max(a[0], b[0], c[0]) - x0) / res)), w - 1)
        r0 = max(int(np.floor((y1 - max(a[1], b[1], c[1])) / res - 0.5)), 0); r1 = min(int(np.ceil((y1 - min(a[1], b[1], c[1])) / res)), h - 1)
        for r in range(r0, r1 + 1):
            y = y1 - (r + 0.5) * res
            for k in range(c0, c1 + 1):
                x = x0 + (k + 0.5) * res; u = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / det; v = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / det
                if u >= -1e-9 and v >= -1e-9 and u + v <= 1 + 1e-9:
                    q = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])
                    if q > z[r, k]: z[r, k] = q; tid[r, k] = t


# ---------------------------------------------------------------------------------------------- planes in a point cloud (survey.py)
@njit(cache=True)
def grow_planes(P, N, nb, order, rough, tol, ca, least):
    """Region growing: start at the smoothest free point, take in neighbours that lie on the running plane and face the same way."""
    n = len(P); lab = np.full(n, -1, np.int64); cur = 0; stack = np.empty(n, np.int64)
    for s in order:
        if lab[s] >= 0 or rough[s] > tol * .5: continue
        sp = 1; stack[0] = s; lab[s] = cur; cnt = 0; cx = cy = cz = 0.0; nx, ny, nz = N[s, 0], N[s, 1], N[s, 2]; sx, sy, sz = 0.0, 0.0, 0.0
        while sp > 0:
            sp -= 1; i = stack[sp]; cnt += 1; cx += (P[i, 0] - cx) / cnt; cy += (P[i, 1] - cy) / cnt; cz += (P[i, 2] - cz) / cnt; sx += N[i, 0]; sy += N[i, 1]; sz += N[i, 2]
            if cnt > 8: L = np.sqrt(sx * sx + sy * sy + sz * sz); nx, ny, nz = sx / L, sy / L, sz / L
            for q in range(nb.shape[1]):
                j = nb[i, q]
                if lab[j] >= 0: continue
                if N[j, 0] * nx + N[j, 1] * ny + N[j, 2] * nz < ca: continue
                if abs((P[j, 0] - cx) * nx + (P[j, 1] - cy) * ny + (P[j, 2] - cz) * nz) > tol * 1.6: continue
                lab[j] = cur; stack[sp] = j; sp += 1
        if cnt < least:
            for i in range(n):
                if lab[i] == cur: lab[i] = -2
        else: cur += 1
    for i in range(n):
        if lab[i] == -2: lab[i] = -1
    return lab


# ---------------------------------------------------------------------------------------------- the drawn ground (survey.py)
@njit(cache=True)
def ground(H, U, V, cell, first, tfirst, vu, vv, vh, T):
    """Height of a 1 m grid at (U, V) cells east and south of its corner. Cells that a wall or a step crosses have a small mesh of their own (tools/ground/cut.py, src/world/terrain/cut.ts)."""
    out = np.zeros(len(U)); rows, cols = H.shape
    for i in range(len(U)):
        u, v = min(max(U[i], 0.0), cols - 1.0001), min(max(V[i], 0.0), rows - 1.0001); c, r = int(u), int(v); fx, fy = u - c, v - r; k = cell[r * (cols - 1) + c] if len(cell) else -1; best = -1e9
        if k >= 0:
            for t in range(tfirst[k], tfirst[k + 1]):
                a, b, d = first[k] + T[t, 0], first[k] + T[t, 1], first[k] + T[t, 2]; D = (vu[b] - vu[a]) * (vv[d] - vv[a]) - (vu[d] - vu[a]) * (vv[b] - vv[a])
                if D == 0: continue
                q = ((fx - vu[a]) * (vv[d] - vv[a]) - (vu[d] - vu[a]) * (fy - vv[a])) / D; w = ((vu[b] - vu[a]) * (fy - vv[a]) - (fx - vu[a]) * (vv[b] - vv[a])) / D; m = min(q, w, 1 - q - w)
                if m > best: best = m; out[i] = vh[a] + (vh[b] - vh[a]) * q + (vh[d] - vh[a]) * w
                if m >= 0: break
        if best < -1e8: a, b, d, e = H[r, c], H[r, c + 1], H[r + 1, c], H[r + 1, c + 1]; out[i] = a + (b - a) * fx + (e - b) * fy if fx >= fy else a + (d - a) * fy + (e - d) * fx
    return out
