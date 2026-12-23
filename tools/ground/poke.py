"""Where the drawn ground stands out of the floors, steps and slabs of the building models (or a floor that should be seen lies below it).

  python tools/ground/poke.py [--stage] [slug ...]      table: model, area of floor pieces that the ground cuts, the worst places in campus metres

A piece of floor is one height of one model within a square of 2 m.  It counts when the ground hides between 4 and 96 % of it: a step or a slab that is meant to be seen lies above the
ground everywhere, a footing lies below it everywhere."""
import os, sys
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gcommon import *
import cut, drawn, wishes


def floors(f):
    """Samples of the upward faces of a model: x, y, z, area of the sample, normal z."""
    d = np.load(f); p = d["pos0"].astype(float)
    if not len(p): return np.zeros((0, 5))
    t = np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)[d["idx0"].reshape(-1, 3)]; m = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(m, axis=1); k = (m[:, 2] > .8 * a) & (a > 4e-4); t, a, nz = t[k], a[k] / 2, m[k][:, 2] / a[k]; c = t.mean(1); k = (c[:, 0] > X0 + 4) & (c[:, 0] < X1 - 4) & (c[:, 1] > Y0 + 4) & (c[:, 1] < Y1 - 4); return t[k], a[k], nz[k]


def scatter(t, a, step=.12):
    n = np.clip(np.ceil(a / step ** 2).astype(int), 1, 4000); j = np.repeat(np.arange(len(t)), n); r = np.random.default_rng(1).random((len(j), 2)); q = r.sum(1) > 1; r[q] = 1 - r[q]; return t[j, 0] + r[:, :1] * (t[j, 1] - t[j, 0]) + r[:, 1:] * (t[j, 2] - t[j, 0]), (a / n)[j], j


def drawn_raster(root, res=.25):
    import cv2
    xy, mat = drawn.triangles(root); xy = xy[mat > -1]; mat = mat[mat > -1]; n = int(SIZE / res); R = np.zeros((n, n), np.uint8); P = np.stack([(xy[..., 0] - X0) / res, (Y1 - xy[..., 1]) / res], -1); k = np.flatnonzero(mat > 0); q = np.rint(P * 16).astype(np.int32)
    for i in k: cv2.fillConvexPoly(R, q[i], 1, shift=4)
    return R


def main():
    stage = "--stage" in sys.argv; only = [a for a in sys.argv[1:] if a[0] != "-"]; G = cut.Ground(stage=stage); out = []
    for n, f in wishes.files():
        if only and n not in only: continue
        t, a, nz = floors(f)
        if not len(t): continue
        h = G.height(t.mean(1)[:, 0], t.mean(1)[:, 1]); z = t[..., 2].mean(1); k = (z > h - .9) & (z < h + .9); t, a = t[k], a[k]
        if not len(t): continue
        p, w, j = scatter(t, a); h = G.height(p[:, 0], p[:, 1]); over = h - p[:, 2]; key = np.c_[np.rint(p[:, 2] * 50), (p[:, 0] // 2), (p[:, 1] // 2)].astype(int); _, g = np.unique(key, axis=0, return_inverse=True); g = g.ravel(); A = np.bincount(g, w); B = np.bincount(g, w * (over > .006)); s = B / A; bad = (s > .04) & (s < .96) & (B > .01)
        if not bad.any(): continue
        X, Y, Z = (np.bincount(g, w * p[:, i]) / A for i in range(3)); M = ndi.maximum(over, g, np.arange(len(A))); i = np.flatnonzero(bad); i = i[np.argsort(-B[i])]; out.append((n, B[bad].sum(), len(i), [(round(X[q], 1), round(Y[q], 1), round(Z[q], 2), round(float(B[q]), 2), round(float(M[q]), 2)) for q in i[:6]]))
    for n, b, c, w in sorted(out, key=lambda o: -o[1]): print(f"{n:34s} {b:7.2f} m2 in {c:4d} pieces  ", *[f"({x},{y},{z}) {b} m2 +{m}" for x, y, z, b, m in w])
    print("together", round(sum(o[1] for o in out), 1), "m2 in", len(out), "models")


if __name__ == "__main__": main()
