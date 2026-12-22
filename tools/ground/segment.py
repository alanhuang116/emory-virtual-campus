"""Global segmentation asphalt / light paving / soft ground at 0.3 m: evidence + fitted ribbons + short boundaries (total variation).

Convex relaxation solved with the primal-dual method; the result is a soft label field whose 0.5 level sets are smooth sub-pixel outlines.
Output .cache/ground/seg.npy uint8 [4800, 4800, 3] (label strength 0-255).
"""
import os, pickle, time
import numpy as np, shapely
from numba import njit, prange
from shapely.geometry import box
from gcommon import *
from fit_ways import rasters
from ribbon import ribbon


@njit(parallel=True, fastmath=True, cache=True)
def step_dual(p, ub, lam, s):
    K, H, W = ub.shape
    for y in prange(H):
        for x in range(W):
            for k in range(K):
                gx = ub[k, y, x + 1] - ub[k, y, x] if x < W - 1 else 0.; gy = ub[k, y + 1, x] - ub[k, y, x] if y < H - 1 else 0.
                a = p[k, 0, y, x] + s * gx; b = p[k, 1, y, x] + s * gy; n = np.sqrt(a * a + b * b) / lam[y, x]
                if n > 1: a /= n; b /= n
                p[k, 0, y, x] = a; p[k, 1, y, x] = b


@njit(parallel=True, fastmath=True, cache=True)
def step_primal(u, ub, p, U, t):
    K, H, W = u.shape
    for y in prange(H):
        v = np.empty(3, np.float32)
        for x in range(W):
            for k in range(K):
                d = (p[k, 0, y, x] if x < W - 1 else 0.) - (p[k, 0, y, x - 1] if x > 0 else 0.) + (p[k, 1, y, x] if y < H - 1 else 0.) - (p[k, 1, y - 1, x] if y > 0 else 0.)
                v[k] = u[k, y, x] + t * (d - U[k, y, x])
            a, b, c = v[0], v[1], v[2]  # projection onto the 3-simplex
            if a < b: a, b = b, a
            if a < c: a, c = c, a
            if b < c: b, c = c, b
            th = a - 1
            if b - (a + b - 1) / 2 > 0: th = (a + b - 1) / 2
            if c - (a + b + c - 1) / 3 > 0: th = (a + b + c - 1) / 3
            for k in range(K):
                n = max(v[k] - th, 0.); ub[k, y, x] = 2 * n - u[k, y, x]; u[k, y, x] = n


def priors(W):
    """Fitted ribbons speak for their own material; without any way nearby soft ground is the default."""
    use = lambda r: not r["hidden"]
    road = [ribbon(r["line"], np.maximum(r["wid"] - .5, 1.5)) for r in W if r["road"] and use(r) and r.get("mat", "asphalt") != "light"]
    foot = [ribbon(r["line"], np.maximum(r["wid"] - .3, .9)) for r in W if (not r["road"] or r.get("mat") == "light") and use(r) and r["tags"].get("footway") != "crossing" and r.get("mat") != "asphalt"]
    return fill_poly(road, .3) > 0, fill_poly(foot, .3) > 0


def main(lam_m=4.0, iters=450):
    t0 = time.time(); W = pickle.load(open(os.path.join(WORK, "ways_smooth.pkl"), "rb")); E = np.clip(rasters(), -9, 9).copy(); rd, ft = priors(W)
    E[0][rd] += 1.1; E[1][rd & (E[1] < E[0])] -= .3; E[1][ft & ~rd] += .9; E[2] += .12
    b = fill_poly([shapely.Polygon(o["footprint"], o["holes"]).buffer(0) for o in buildings()], .3) > 0
    for k in range(3): E[k][b] *= .15
    U = (-E).astype(np.float32); U -= U.min(0); lam = np.full(U.shape[1:], lam_m * .3, np.float32); u = np.exp(-U); u /= u.sum(0); u = u.astype(np.float32); ub = u.copy(); p = np.zeros((3, 2) + U.shape[1:], np.float32); s = t = np.float32(1 / np.sqrt(8))
    for i in range(iters): step_dual(p, ub, lam, s); step_primal(u, ub, p, U, t)
    np.save(os.path.join(WORK, "seg.npy"), np.rint(u.transpose(1, 2, 0) * 255).astype(np.uint8)); l = u.argmax(0); print("segmentation", round(time.time() - t0, 1), "s; share asphalt, light, soft", [round(float((l == k).mean()), 3) for k in range(3)])


if __name__ == "__main__": main()
