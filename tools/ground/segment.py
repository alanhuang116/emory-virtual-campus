"""Global segmentation asphalt / light paving / soft ground at 0.3 m: evidence + fitted ribbons + short boundaries (total variation).

Convex relaxation solved with the primal-dual method; the result is a soft label field whose 0.5 level sets are smooth sub-pixel outlines.
It is solved twice: after the first time doubt() finds paving away from the mapped ways that cannot be paving (steep, green or straw-coloured) or that nobody
has seen (under tree crowns, where only the brightness of the laser echo speaks and pine straw looks like concrete), and the second time that ground is soft.
Output .cache/ground/seg.npy uint8 [4800, 4800, 3] (label strength 0-255).
"""
import os, pickle, time
import cv2, numpy as np, shapely
from numba import njit, prange
from scipy import ndimage as ndi
from shapely.geometry import box
from shapely.ops import unary_union
from gcommon import *
import osm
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


def slope():
    """Steepness of the ground at 0.3 m, from the heights of the last run without its steps and walls, or from the bare lidar surface."""
    f = os.path.join(WORK, "heights.npz"); n = 2880
    if os.path.exists(f):
        import cut
        G = cut.Ground(np.load(f)["raw"], pickle.load(open(os.path.join(WORK, "cuts.pkl"), "rb"))); X, Y = np.meshgrid(X0 + (np.arange(n) + .5) * .5, Y1 - (np.arange(n) + .5) * .5); X, Y = X.ravel(), Y.ravel(); H = lambda dx, dy: G.height(X + dx, Y + dy).reshape(n, n); s = np.hypot(H(.45, 0) - H(-.45, 0), H(0, .45) - H(0, -.45)) / .9
        m = (G.steps[:, :2] + G.steps[:, 2:]) / 2; c = np.zeros((n, n), bool); c[np.clip(((Y1 - m[:, 1]) * 2).astype(int), 0, n - 1), np.clip(((m[:, 0] - X0) * 2).astype(int), 0, n - 1)] = True; s[ndi.binary_dilation(c, iterations=2)] = 0
    else: gy, gx = np.gradient(ndi.gaussian_filter(dem(), 1.5), .5); s = np.hypot(gx, gy); s = (s[1:, 1:] + s[:-1, :-1]) / 2
    return cv2.resize(s.astype(np.float32), (4800, 4800), interpolation=cv2.INTER_LINEAR)


def doubt(u, W, steepest=.30):
    """Paving of the first solution that is not believable: [4800, 4800] bool."""
    from evidence import leaning
    Z = np.load(os.path.join(WORK, "evidence.npz")); w = Z["photo_w"] > 0; pl = Z["photo_lp"].astype(np.float32); im = photo().astype(np.float32); v = w.astype(np.float32); sm = lambda a, s: ndi.gaussian_filter(a * v, s) / np.maximum(ndi.gaussian_filter(v, s), 1e-3)
    r, g, b, n = (sm(a, 2.0) for a in im); nd = (n - r) / np.maximum(n + r, 1); br = (r + g + b) / 3; crown = ~w & ~leaning(4800); steep = slope() > steepest
    line = lambda f, more: fill_poly([ribbon(q["line"], q["wid"] + more, .3) for q in W if not q["hidden"] and len(q["line"]) > 1 and f(q)], .3) > 0
    way = line(lambda q: True, .9); wide = line(lambda q: not q["road"] and np.median(q["wid"]) > 4, 0) | (fill_poly([p for _, t, p in osm.polygons(osm.load(), lambda t: t.get("highway") == "pedestrian" or t.get("place") == "square")], .3) > 0); lane = line(lambda q: q["road"] and q["tags"].get("highway") == "service", 0); out = np.zeros_like(way); l = u.argmax(0)
    for k, known in ((0, lane), (1, wide)):
        C = (l == k) & ~way; s = sm(np.clip(pl[..., k] - pl[..., 2], -3, 3), 2.5); green = w & ((nd > np.interp(br, [40, 70, 90, 130, 160, 200, 256], [.20, .08, -.01, .06, .045, .03, .03])) | (s < (.45 if k else .2))); seen = (C & w & ~green & ~steep) | known
        hid = C & crown & ~steep; lab, m = ndi.label(hid); ring = ndi.grey_dilation(lab, size=3); e = (ring > 0) & (lab == 0); share = np.bincount(ring[e], seen[e], m + 1) / np.maximum(np.bincount(ring[e], minlength=m + 1), 1); near = ndi.distance_transform_edt(~seen) * .3 < (1.5 if k else 2.5)
        bad = C & (steep | green | (hid & ~near & (share[lab] < .55))); bad = ndi.binary_closing(ndi.binary_opening(bad, iterations=2), iterations=2) & C; out |= bad
        print("  doubtful", ("asphalt", "light paving")[k], "off the ways", round(C.sum() * .09), "m2: steep", round((C & steep).sum() * .09), "green", round((C & green).sum() * .09), "unseen under crowns", round((hid & ~near & (share[lab] < .55)).sum() * .09), "together", round(bad.sum() * .09))
    return out


def main(lam_m=4.0, iters=450):
    t0 = time.time(); W = pickle.load(open(os.path.join(WORK, "ways_smooth.pkl"), "rb")); E = np.clip(rasters(), -9, 9).copy(); rd, ft = priors(W)
    E[0][rd] += 1.1; E[1][rd & (E[1] < E[0])] -= .3; E[1][ft & ~rd] += .9; E[2] += .12
    b = fill_poly([shapely.Polygon(o["footprint"], o["holes"]).buffer(0) for o in buildings()], .3) > 0
    for k in range(3): E[k][b] *= .15
    U = (-E).astype(np.float32); U -= U.min(0); lam = np.full(U.shape[1:], lam_m * .3, np.float32); u = np.exp(-U); u /= u.sum(0); u = u.astype(np.float32); ub = u.copy(); p = np.zeros((3, 2) + U.shape[1:], np.float32); s = t = np.float32(1 / np.sqrt(8))
    for i in range(iters): step_dual(p, ub, lam, s); step_primal(u, ub, p, U, t)
    bad = doubt(u, W); np.save(os.path.join(WORK, "doubt.npy"), bad); E[2][bad] += 3.0; U = (-E).astype(np.float32); U -= U.min(0)
    for i in range(iters * 2 // 3): step_dual(p, ub, lam, s); step_primal(u, ub, p, U, t)
    np.save(os.path.join(WORK, "seg.npy"), np.rint(u.transpose(1, 2, 0) * 255).astype(np.uint8)); l = u.argmax(0); print("segmentation", round(time.time() - t0, 1), "s; share asphalt, light, soft", [round(float((l == k).mean()), 3) for k in range(3)])


if __name__ == "__main__": main()
