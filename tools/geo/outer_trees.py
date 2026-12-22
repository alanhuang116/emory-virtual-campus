"""Trees of the scenery ring (seen from afar, from the air and from the edges of campus) brought to October 2025, leaves on.
The crown map of the core (crown_map.py) teaches a coarser classifier on the 0.6 m photo of the whole outer box (fetch_naip.py --res 0.6
--out .cache/geo/naip_outer.tif). The photo leans differently in every part, so the lean is measured per block."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, rasterio
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from sklearn.ensemble import HistGradientBoostingClassifier
from build_terrain import CORE, OUTER, GEO
RES, SHIFT = .6, -1.0                                                      # the photo lies 1 m too far east (register_naip.py)


def features(im):
    g = lambda a, s: cv2.GaussianBlur(a, (0, 0), s); L = im.sum(0); R, G, B, N = im; f = []; add = lambda a: f.append(a.astype(np.float32).ravel())
    for s in (.7, 1.5, 4.0): l = g(L, s) + 1; add(l); add(g(R, s) / l); add(g(B, s) / l); add(g(N, s) / (g(G, s) + 1))
    for a, b in ((.7, 1.5), (1.5, 4.0)): add(np.sqrt(np.maximum(g(L * L, b) - g(L, b) ** 2, 0)))
    ls = g(L, 1.0)
    for d in (3, 6): k = int(round(d * .7071)); r = lambda a, b: np.roll(np.roll(ls, a, 0), b, 1); a, b, c, e = r(-k, -k), r(k, k), r(-k, k), r(k, -k); add((a - b) / (ls + 20)); add(np.abs(c - e) / (ls + 20))
    return np.stack(f, -1)


def px(x, y): return ((np.asarray(x) - OUTER[0] - SHIFT) / RES - .5).astype(np.float32), ((OUTER[3] - np.asarray(y)) / RES - .5).astype(np.float32)


def sample(a, x, y):
    """Bilinear lookup for any number of points."""
    u, v = px(x, y); return ndi.map_coordinates(a, [v.ravel(), u.ravel()], order=1, mode="nearest").reshape(np.shape(x))


def crowns():
    with rasterio.open(os.path.join(GEO, "naip_outer.tif")) as f: im = f.read().astype(np.float32)
    H, W = im.shape[1:]; X = features(im); P = np.load(os.path.join(GEO, "crown_p.npy")).astype(np.float32); P = cv2.GaussianBlur(P, (0, 0), .9)
    x = OUTER[0] + SHIFT + (np.arange(W) + .5) * RES; y = OUTER[3] - (np.arange(H) + .5) * RES; j = np.flatnonzero((x > CORE[0] + 3) & (x < CORE[2] - 3)); i = np.flatnonzero((y > CORE[1] + 3) & (y < CORE[3] - 3)); rng = np.random.default_rng(0); ii, jj = rng.choice(i, 500000), rng.choice(j, 500000)
    t = P[((CORE[3] - y[ii]) / .3).astype(int), ((x[jj] - CORE[0]) / .3).astype(int)]; k = np.abs(t - .5) > .15; I = ii[k] * W + jj[k]; hold = (ii[k] // 300 + jj[k] // 300) % 5 == 0
    C = HistGradientBoostingClassifier(max_iter=160, learning_rate=.1, max_leaf_nodes=31, min_samples_leaf=150, random_state=0).fit(X[I[~hold]], t[k][~hold] > .5); print("outer crown map: agreement with the fine map on held-out blocks", round(float((C.predict(X[I[hold]]) == (t[k][hold] > .5)).mean()), 3))
    return np.concatenate([C.predict_proba(c)[:, 1] for c in np.array_split(X, 16)]).reshape(H, W).astype(np.float32)


def lean(P, x, y, h):
    """East and north displacement per metre of height for every tree, from blocks of 600 m."""
    tall = h > 14; K = np.arange(-.3, .85, .05); best = []; B = 600.0
    for bx in np.arange(OUTER[0], OUTER[2], B):
        for by in np.arange(OUTER[1], OUTER[3], B):
            m = np.flatnonzero(tall & (x >= bx) & (x < bx + B) & (y >= by) & (y < by + B))
            if len(m) < 150: continue
            m = m[:1500]; s = np.array([[sample(P, x[m] + a * .8 * h[m], y[m] + b * .8 * h[m]).mean() for a in K] for b in (-.2, -.1, 0, .1, .2)]); q, p = np.unravel_index(s.argmax(), s.shape); best.append((bx + B / 2, by + B / 2, K[p], (-.2, -.1, 0, .1, .2)[q], s.max() - np.median(s)))
    b = np.array(best); w = np.sqrt(np.clip(b[:, 4], .005, None)); print("lean east per block, west to east:", [(int(u), round(float(np.median(b[b[:, 0] == u, 2])), 2)) for u in np.unique(b[:, 0])])
    d = cKDTree(b[:, :2] / 600).query(np.c_[x, y] / 600, k=min(5, len(b))); z = np.exp(-d[0] ** 2 / 1.2) * w[d[1]] ** 2 + 1e-9; return (b[:, 2][d[1]] * z).sum(1) / z.sum(1), (b[:, 3][d[1]] * z).sum(1) / z.sum(1)


def refine(t, inside):
    """t: dict x, y, h, r of the lidar trees in the ring; inside(x, y): True where the core has its own trees. Returns the ring as of 2025."""
    P = crowns(); np.save(os.path.join(GEO, "crown_outer.npy"), P.astype(np.float16)); x, y, h, r = (t[k].astype(np.float64) for k in "xyhr"); kx, ky = lean(P, x, y, h); q = np.random.default_rng(3).uniform(size=(2, 16)); a, d = q[0] * 6.2832, .8 * np.sqrt(q[1])
    cx, cy = x + kx * .8 * h, y + ky * .8 * h; mp = sample(P, cx[:, None] + r[:, None] * d * np.cos(a), cy[:, None] + r[:, None] * d * np.sin(a)).mean(1); keep = mp > .16; print("ring: felled since 2018", int((~keep).sum()), "of", len(x)); x, y, h, r, kx, ky, cx, cy = (v[keep] for v in (x, y, h, r, kx, ky, cx, cy))
    # crown pixels go to the nearest tree; it grows by what it wins outside its winter crown
    H, W = P.shape; i, j = np.nonzero(P[::2, ::2] > .5); qx, qy = OUTER[0] + SHIFT + (j * 2 + .5) * RES, OUTER[3] - (i * 2 + .5) * RES; reach = r + np.minimum(4.5, .5 * r + 1.4); D, k = cKDTree(np.c_[cx, cy]).query(np.c_[qx, qy], k=6, distance_upper_bound=16, workers=-1); bad = k == len(x); k = np.where(bad, 0, k)
    cost = np.where(bad | (D > reach[k]), np.inf, D / (r[k] + .8)); b = cost.argmin(1); u = np.arange(len(b)); ok = np.isfinite(cost[u, b]); own, dd = k[u, b][ok], D[u, b][ok]; cell = (2 * RES) ** 2; ins = np.bincount(own[dd <= r[own]], minlength=len(x)) * cell; out = np.bincount(own[dd > r[own]], minlength=len(x)) * cell
    lit = np.clip(ins / (np.pi * r * r), .6, 1); big = np.minimum(np.sqrt(r * r + out / lit / np.pi), reach); print("ring: crowns in leaf / in winter", np.round(np.percentile(big / r, [10, 50, 90]), 2)); r = big
    # what is still uncovered gets new trees
    cov = np.zeros((H, W), np.uint8); U, V = px(cx, cy)
    for a, b, q in zip(U, V, r): cv2.circle(cov, (int(round(float(a))), int(round(float(b)))), max(int((q + .8) / RES), 1), 1, -1)
    m = ((cv2.GaussianBlur(P, (0, 0), 1.2) > .6) & (cov == 0)).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))); add = []
    for _ in range(6):                                                     # a few rounds of the widest free discs
        dt = cv2.distanceTransform(m, cv2.DIST_L2, 5); pk = (dt >= 2.2 / RES) & (dt >= cv2.dilate(dt, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) - 1e-6); lab, n = ndi.label(pk)
        if not n: break
        for (vv, uu) in np.rint(ndi.center_of_mass(pk, lab, range(1, n + 1))).astype(int):
            q = min(float(dt[vv, uu]) * RES * 1.1, 5.0)
            if q < 2.2 or not m[vv, uu]: continue
            cv2.circle(m, (int(uu), int(vv)), max(int(.95 * q / RES), 1), 0, -1); add.append((OUTER[0] + SHIFT + (uu + .5) * RES, OUTER[3] - (vv + .5) * RES, q))
    A = np.array(add).reshape(-1, 3); near = cKDTree(np.c_[x, y]).query(A[:, :2], k=4)[1]; hh = np.clip(np.minimum(np.median(h[near], 1) * .8, 3.5 + 3.2 * A[:, 2]), 5, 24); ax, ay = A[:, 0] - kx[near[:, 0]] * .8 * hh, A[:, 1] - ky[near[:, 0]] * .8 * hh; o = ~inside(ax, ay); print("ring: planted, overlooked or grown up since:", int(o.sum()))
    return dict(x=np.r_[x, ax[o]], y=np.r_[y, ay[o]], h=np.r_[h, hh[o]], r=np.r_[r, A[o, 2]]), P, (kx, ky)


if __name__ == "__main__":                                                  # try it on the ring that is there: outer_trees.py -> cover figures
    import gzip, json, time
    t0 = time.time(); R = os.path.join(GEO, "..", ".."); w = json.load(open(os.path.join(R, "public/assets/world/world.json")))["trees"]; n, c = w["count"], w["core"]; F = np.frombuffer(gzip.decompress(open(os.path.join(R, "public/assets/world/trees.bin.gz"), "rb").read()), "<f4", n * 5).reshape(5, n)[:, c:]
    t = dict(x=F[0], y=-F[1], h=F[3], r=F[4]); z, P, k = refine(t, lambda x, y: (x > CORE[0]) & (x < CORE[2]) & (y > CORE[1]) & (y < CORE[3])); print(len(F[0]), "->", len(z["x"]), round(time.time() - t0, 1), "s")
    for nm, s in (("before", t), ("after", z)):
        d = np.zeros(P.shape, np.uint8); U, V = px(s["x"], s["y"])
        for a, b, q in zip(U, V, s["r"]): cv2.circle(d, (int(a), int(b)), max(int(q / RES), 1), 1, -1)
        o = np.ones(P.shape, bool); u0, v0 = px(CORE[0], CORE[3]); u1, v1 = px(CORE[2], CORE[1]); o[int(v0):int(v1), int(u0):int(u1)] = False; print(nm, "cover", round(float(d[o].mean()), 3), "photo", round(float((P[o] > .5).mean()), 3))
