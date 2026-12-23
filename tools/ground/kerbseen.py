"""Kerbs as the laser survey saw them: lines in campus metres, independent of the drawn layout.

The rings of kerbs.pkl (street on the left, from the build before) only say where to look.  Every ground return within 4 m of a ring gets its place along the ring and its distance from it.
For every metre of the ring and every distance between -3 and +3 m the street is fitted as a plane over 8 x 2.6 m on its side of that place; the score is high where it is flat and what lies beyond stands higher.
The path of the best score along the ring (dynamic programming: a kerb does not jump) is the kerb.  final.py moves the edges of the streets onto it.
Output tools/ground/kerbseen.npz: xy [n,2], n [n,2] direction away from the street, h height of the step, s score."""
import os, pickle, time
import numpy as np, shapely, numba as nb
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from gcommon import *

OUT = os.path.join(ROOT, "tools", "ground", "kerbseen.npz"); REACH, STEP, ALONG, ACROSS = 3.0, .1, 4.0, 2.7


@nb.njit(parallel=True, cache=True)
def scores(n, first, S, D, Z, L, offs):
    """S sorted; first[i] = first point of station i (about 1 m apart, closed ring of length L)."""
    m = len(offs); out = np.zeros((n, m)); high = np.zeros((n, m)); step = L / n
    for i in nb.prange(n):
        s0 = (i + .5) * step; lo, hi = int(np.floor((s0 - ALONG) / step)), int(np.ceil((s0 + ALONG) / step)); tot = 0
        for w in range(lo, hi): tot += first[w % n + 1] - first[w % n]
        if tot < 20: continue
        idx = np.empty(tot, np.int64); c = 0
        for w in range(lo, hi):
            for j in range(first[w % n], first[w % n + 1]): idx[c] = j; c += 1
        z0 = 0.
        for q in idx: z0 += Z[q]
        z0 /= tot
        for k in range(m):
            # the street as a plane from 2.6 m before the place up to it, and what lies beyond against that plane
            o = offs[k]; A = np.zeros((3, 3)); r = np.zeros(3); zz = 0.; c = 0; near = 0
            for q in idx:
                d = D[q] - o
                if d > -.05 or d < -2.6: continue
                ds = S[q] - s0; ds -= L * np.round(ds / L); z = Z[q] - z0; v = (1., ds, d); zz += z * z; c += 1; near += d > -.9
                for x in range(3):
                    r[x] += v[x] * z
                    for y in range(3): A[x, y] += v[x] * v[y]
            if c < 14 or near < 4: continue
            A[0, 0] += 1e-6; A[1, 1] += 1e-6; A[2, 2] += 1e-6; p = np.linalg.solve(A, r); rms = np.sqrt(max(zz - (p * r).sum(), 0.) / c)
            if abs(p[2]) > .12: continue
            t = 0.; f = 0; e = 0; low = 0.; g = 0
            for q in idx:
                d = D[q] - o; ds = S[q] - s0; ds -= L * np.round(ds / L)
                if .05 < d < .75: w = Z[q] - z0 - p[0] - p[1] * ds - p[2] * d; t += min(w, .3); f += 1; e += w > .045
                elif -.45 < d < -.05: low += Z[q] - z0 - p[0] - p[1] * ds - p[2] * d; g += 1
            if f < 4: continue
            h = t / f - (min(low / g, 0.) if g else 0.); share = e / f
            if h < .05 or share < .6: continue
            out[i, k] = min((h - .035) / .075, 1.) * np.exp(-(rms / .04) ** 2) * min((share - .5) / .35, 1.); high[i, k] = h
    return out, high


@nb.njit(cache=True)
def path(S, offs, bias, turn, jump):
    """Best way round the ring: state m = no kerb."""
    n, m = S.shape; cost = np.empty((2 * n, m + 1)); back = np.empty((2 * n, m + 1), np.int32); prev = np.zeros(m + 1)
    for t in range(2 * n):  # twice round, the second time counts
        i = t % n; bj = 0; bv = -1e30
        for j in range(m):
            if prev[j] > bv: bv = prev[j]; bj = j
        for j in range(m):
            v = prev[m] - jump; b = m
            for q in range(max(0, j - 4), min(m, j + 5)):
                w = prev[q] - turn * abs(q - j)
                if w > v: v = w; b = q
            cost[t, j] = v + S[i, j] - bias - .05 * abs(offs[j]); back[t, j] = b
        a = prev[m]; b = bv - jump
        if a >= b: cost[t, m] = a; back[t, m] = m
        else: cost[t, m] = b; back[t, m] = bj
        prev = cost[t].copy()
    out = np.empty(2 * n, np.int32); j = int(np.argmax(cost[-1]))
    for t in range(2 * n - 1, -1, -1): out[t] = j; j = back[t, j]
    return out[n // 2:n // 2 + n], n // 2


def main():
    t0 = time.time(); K = pickle.load(open(os.path.join(WORK, "kerbs.pkl"), "rb")); L = np.load(os.path.join(ROOT, ".cache", "geo", "lidar_core.npz")); g = L["cls"] == 2; p = L["xyz"][g].astype(float); p[:, 2] -= 280.
    offs = np.arange(-REACH, REACH + .01, STEP); out = []; far = REACH + ACROSS + .1; o = np.argsort(p[:, 0], kind="stable"); p = p[o]
    for r in K:
        xy = np.asarray(r["xy"], float); ring = shapely.linestrings(np.r_[xy, xy[:1]]); Ln = float(ring.length); n = int(Ln)
        if n < 24: continue
        i0, i1 = np.searchsorted(p[:, 0], [xy[:, 0].min() - far, xy[:, 0].max() + far]); q = p[i0:i1]; q = q[(q[:, 1] > xy[:, 1].min() - far) & (q[:, 1] < xy[:, 1].max() + far)]
        m = int(Ln / .2); sj = np.arange(m) * Ln / m; c = shapely.get_coordinates(shapely.line_interpolate_point(ring, sj)); t = np.roll(c, -1, 0) - np.roll(c, 1, 0); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
        w, j = cKDTree(c).query(q[:, :2], distance_upper_bound=far); k = np.isfinite(w); q, j = q[k], j[k]
        if len(q) < 30: continue
        v = q[:, :2] - c[j]; s = (sj[j] + (v * t[j]).sum(1)) % Ln; d = v[:, 0] * t[j, 1] - v[:, 1] * t[j, 0]  # to the right = away from the street
        o = np.argsort(s); s, d, z = s[o], d[o], q[o, 2]; first = np.searchsorted(s, np.arange(n + 1) * Ln / n)
        S, H = scores(n, first, s, d, z, Ln, offs); j, at = path(S, offs, .24, .10, .8); i = (np.arange(n) + at) % n; ok = j < len(offs)
        if not ok.any(): continue
        st = (np.arange(n) + .5) * Ln / n; c = shapely.get_coordinates(shapely.line_interpolate_point(ring, st)); tt = ndi.gaussian_filter1d(np.roll(c, -1, 0) - np.roll(c, 1, 0), 1.5, axis=0, mode="wrap"); tt /= np.maximum(np.linalg.norm(tt, axis=1), 1e-9)[:, None]; nn = np.c_[tt[:, 1], -tt[:, 0]]
        i, j = i[ok], j[ok]; out.append(np.c_[c[i] + nn[i] * offs[j][:, None], nn[i], H[i, j], S[i, j], offs[j]])
    T = np.concatenate(out); good = T[:, 5] > .35; print("kerb seen along", len(T), "m, score above .35 along", int(good.sum()), "| distance from the drawn line, percentiles 2 10 25 50 75 90 98:", np.percentile(T[good, 6], [2, 10, 25, 50, 75, 90, 98]).round(2), "| height", np.percentile(T[good, 4], [10, 50, 90]).round(2), round(time.time() - t0, 1), "s")
    np.savez_compressed(OUT, xy=T[:, :2].astype(np.float32), n=T[:, 2:4].astype(np.float32), h=T[:, 4].astype(np.float32), s=T[:, 5].astype(np.float32), off=T[:, 6].astype(np.float32)); print("file", os.path.getsize(OUT) // 1024, "kB")


if __name__ == "__main__": main()
