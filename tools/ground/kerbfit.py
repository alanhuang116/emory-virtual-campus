"""Where the drawn kerb and the kerb in the laser survey lie apart.

For every metre of the rings in kerbs.pkl (street on the left) the ground returns within 5 m are laid out as (metres along, metres outward, height); a plane with one step in it is fitted
for every possible place of the step between -3.5 and +3.5 m, and the best place is kept when the step is 6 to 60 cm high and explains the points better than the plane alone.
Output .cache/ground/kerbfit.npz: x, y, outward normal, ring, station, offset (metres outward, nan = no kerb seen), height of the step, gain; and a list of the stretches that are off."""
import os, pickle, time
import numpy as np, shapely, numba as nb
from scipy import ndimage as ndi
from gcommon import *

REACH, STEP, HALF = 3.5, .1, 2.5


@nb.njit(parallel=True, cache=True)
def fit(first, order, S, D, Z, stations, offs):
    n = len(stations); best = np.full(n, np.nan); high = np.zeros(n); gain = np.zeros(n); here = np.zeros(n)
    for i in nb.prange(n):
        a, b = first[i], first[i + 1]; m = b - a
        if m < 24: continue
        s0 = stations[i]; g1 = 0.; bestg = 0.; bo = np.nan; bh = 0.
        for k in range(len(offs)):
            o = offs[k]
            # the same window of points for the plane alone and the plane with a step: within 1.4 m of the place of the step
            c = 0; A = np.zeros((4, 4)); r = np.zeros(4); zz = 0.; left = 0; right = 0
            for j in range(a, b):
                q = order[j]; d = D[q] - o
                if abs(d) > 1.4 or abs(d) < .06: continue
                h = 1. if d > 0 else 0.; v = (1., S[q] - s0, d, h); z = Z[q]; c += 1; zz += z * z
                if d > 0: right += 1
                else: left += 1
                for x in range(4):
                    r[x] += v[x] * z
                    for y in range(4): A[x, y] += v[x] * v[y]
            if left < 8 or right < 8: continue
            for x in range(4): A[x, x] += 1e-6 * c
            p = np.linalg.solve(A, r); e1 = zz - (p * r).sum(); p3 = np.linalg.solve(A[:3, :3], r[:3]); e0 = zz - (p3 * r[:3]).sum(); e1 = max(e1, 1e-9); g = (e0 - e1) / c / (e1 / c + 1e-4)
            if .06 <= p[3] <= .6 and g > bestg: bestg = g; bo = o; bh = p[3]
            if abs(o) < .35 and p[3] >= .05: here[i] = max(here[i], g)
        best[i] = bo; high[i] = bh; gain[i] = bestg
    return best, high, gain, here


def main():
    t0 = time.time(); K = pickle.load(open(os.path.join(WORK, "kerbs.pkl"), "rb")); L = np.load(os.path.join(ROOT, ".cache", "geo", "lidar_core.npz")); g = L["cls"] == 2; p = L["xyz"][g].astype(float); p[:, 2] -= 280.; tree = shapely.STRtree(shapely.points(p[:, :2])); offs = np.arange(-REACH, REACH + .01, STEP); out = []
    for ri, r in enumerate(K):
        xy, h = np.asarray(r["xy"], float), np.asarray(r["h"], float); ring = shapely.linearrings(np.r_[xy, xy[:1]]); n = int(ring.length)
        if n < 12: continue
        st = (np.arange(n) + .5) * ring.length / n; c = shapely.get_coordinates(shapely.line_interpolate_point(ring, st)); w = 9
        t = ndi.gaussian_filter1d(np.roll(c, -1, 0) - np.roll(c, 1, 0), 1.5, axis=0, mode="wrap"); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]; nrm = np.c_[t[:, 1], -t[:, 0]]  # to the right: away from the street
        acc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[xy, xy[:1]], axis=0), axis=1))]; hh = np.interp(st, acc, np.r_[h, h[:1]])
        A, B = tree.query(shapely.points(c), predicate="dwithin", distance=np.hypot(HALF, REACH + 1.4)); o = np.argsort(A, kind="stable"); A, B = A[o], B[o]; v = p[B, :2] - c[A]; s = (v * t[A]).sum(1); d = (v * nrm[A]).sum(1); k = (np.abs(s) < HALF) & (np.abs(d) < REACH + 1.4); A, s, d, z = A[k], s[k], d[k], p[B[k], 2]
        if not len(A): continue
        first = np.searchsorted(A, np.arange(n + 1)); base = np.zeros(n); np.add.at(base, A, z); base /= np.maximum(np.bincount(A, minlength=n), 1); z = z - base[A]
        off, high, gain, here = fit(first, np.arange(len(A)), s, d, z, np.zeros(n), offs); out.append(np.c_[c, nrm, np.full(n, ri), st, off, high, gain, here, hh])
    T = np.concatenate(out); np.savez_compressed(os.path.join(WORK, "kerbfit.npz"), T=T); ok = T[:, 8] > .5; print("stations", len(T), "with a kerb in the survey", int(ok.sum()), "offset percentiles", np.nanpercentile(T[ok, 6], [2, 10, 25, 50, 75, 90, 98]).round(2), round(time.time() - t0, 1), "s")
    rows = []
    for ri in np.unique(T[:, 4]):
        q = T[T[:, 4] == ri]; good = (q[:, 8] > .5) & (q[:, 10] > .03); o = np.where(good, q[:, 6], np.nan); n = len(q); m = np.full(n, np.nan)
        for i in range(n):
            w = o[np.arange(i - 4, i + 5) % n]; w = w[np.isfinite(w)]
            if len(w) >= 5 and np.median(np.abs(w - np.median(w))) < .3: m[i] = np.median(w)
        bad = np.abs(m) > .7; lab, k = ndi.label(bad)
        for j in range(1, k + 1):
            i = np.where(lab == j)[0]
            if len(i) >= 8: rows.append((len(i) * float(np.abs(m[i]).mean()), len(i), float(np.median(m[i])), q[i[len(i) // 2], 0], q[i[len(i) // 2], 1], q[i[0], :2], q[i[-1], :2]))
    rows.sort(key=lambda r: -r[0]); print("stretches more than 0.7 m off:", len(rows), "together", sum(r[1] for r in rows), "m")
    for r in rows[:60]: print(f"  {r[1]:4d} m  {r[2]:+.1f} m  middle ({r[3]:.0f},{r[4]:.0f})  from ({r[5][0]:.0f},{r[5][1]:.0f}) to ({r[6][0]:.0f},{r[6][1]:.0f})")


if __name__ == "__main__": main()
