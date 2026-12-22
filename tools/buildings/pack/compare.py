"""Roofs of the massing against the 2018 lidar: which generated buildings are wrong?
    .cache/tools/venv/Scripts/python.exe -X utf8 tools/buildings/pack/compare.py [number of rows]
Root of the mean squared height difference and the share of the roof off by more than 2 m, worst first (weighted by area)."""
import json, os, sys
import numpy as np, numba as nb

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../..'))


@nb.njit(cache=True)
def raster(P, I, Z, x0, y1, res):
    for t in range(len(I)):
        a, b, c = P[I[t, 0]], P[I[t, 1]], P[I[t, 2]]; ax, ay, bx, by, cx, cy = a[0], -a[2], b[0], -b[2], c[0], -c[2]; det = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(det) < 1e-6: continue
        i0 = max(0, int(np.floor((min(ax, bx, cx) - x0) / res - .5))); i1 = min(Z.shape[1] - 1, int(np.ceil((max(ax, bx, cx) - x0) / res))); j0 = max(0, int(np.floor((y1 - max(ay, by, cy)) / res - .5))); j1 = min(Z.shape[0] - 1, int(np.ceil((y1 - min(ay, by, cy)) / res)))
        for j in range(j0, j1 + 1):
            y = y1 - (j + .5) * res
            for i in range(i0, i1 + 1):
                x = x0 + (i + .5) * res; u = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / det; v = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / det
                if u >= -1e-6 and v >= -1e-6 and u + v <= 1 + 1e-6:
                    z = a[1] + u * (b[1] - a[1]) + v * (c[1] - a[1])
                    if not Z[j, i] >= z: Z[j, i] = z


def main():
    d = np.load(f'{ROOT}/.cache/work/bpack/massing.npz'); M = json.loads(str(d['meta'])); P, I, vs, is_ = d['pos'].astype(np.float64), d['idx'].astype(np.int64), d['v'], d['i']; N = d['nrm']
    z = np.load(f'{ROOT}/.cache/geo/roof_half.npz')['z']; out = []; res = .5
    for k, m in enumerate(M):
        if not m['core']: continue
        p = P[vs[k]:vs[k + 1]]; t = I[is_[k]:is_[k + 1]] if I[is_[k]:is_[k + 1]].min() < vs[k + 1] - vs[k] else I[is_[k]:is_[k + 1]] - vs[k]
        x0, x1, y0, y1 = p[:, 0].min(), p[:, 0].max(), -p[:, 2].max(), -p[:, 2].min(); i0, j0 = int((x0 + 620) / res), int((960 - y1) / res); w, h = int((x1 - x0) / res) + 2, int((y1 - y0) / res) + 2
        if i0 < 0 or j0 < 0 or i0 + w > z.shape[1] or j0 + h > z.shape[0]: continue
        Z = np.full((h, w), np.nan); raster(p, t, Z, -620 + i0 * res, 960 - j0 * res, res); L = z[j0:j0 + h, i0:i0 + w]; ok = np.isfinite(Z) & np.isfinite(L)
        if ok.sum() < 40: continue
        e = (Z - L)[ok]; q = np.sqrt(np.mean(e ** 2)); out.append((q * np.sqrt(ok.sum() * .25), q, np.median(e), np.mean(np.abs(e) > 2), int(ok.sum() * .25), m['id'], m['name'], m['pitched'], m['steps'], [round((x0 + x1) / 2), round((y0 + y1) / 2)]))
    out.sort(key=lambda o: -o[0]); A = np.array([[o[1], o[3], o[4]] for o in out]); print(f'{len(out)} buildings, area weighted rms {np.sqrt((A[:, 0] ** 2 * A[:, 2]).sum() / A[:, 2].sum()):.2f} m, {100 * (A[:, 1] * A[:, 2]).sum() / A[:, 2].sum():.1f} % of the roof area off by more than 2 m')
    for o in out[:int(sys.argv[1]) if len(sys.argv) > 1 else 30]: print(f'rms {o[1]:5.2f}  median {o[2]:+5.2f}  off {o[3]:4.0%}  {o[4]:6d} m2  {o[5]:16s} {str(o[6])[:34]:34s} pitched {o[7]!s:5} steps {o[8]} at {o[9]}')


if __name__ == '__main__': main()
