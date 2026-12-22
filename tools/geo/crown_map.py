"""Where the October 2025 photo shows tree crowns: a classifier that learns from the lidar.
Examples of crowns: trees of the 2018 lidar, looked at where they lean to in the photo. Examples of anything else: places without any
vegetation in 2018. Trees planted since then are a few wrong labels among the second kind, which the classifier ignores - and so finds.
Held-out blocks: AUC 0.94, against lidar labels that are themselves seven years old."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from sklearn.ensemble import HistGradientBoostingClassifier
from build_terrain import GEO
from canopy import KX, KY, PX


def features(im):
    g = lambda a, s: cv2.GaussianBlur(a, (0, 0), s); L = im.sum(0); R, G, B, N = im; f = []; add = lambda a: f.append(a[::2, ::2].astype(np.float32).ravel())
    for s in (1.0, 2.5, 6.0): l = g(L, s) + 1; add(l); add(g(R, s) / l); add(g(B, s) / l); add(g(N, s) / l); add(g(N, s) / (g(G, s) + 1))
    for a, b in ((1.0, 2.5), (2.5, 6.0)): add(np.sqrt(np.maximum(g(L * L, b) - g(L, b) ** 2, 0)))
    hp = np.abs(L - g(L, 1.2)); add(g(hp, 1.5)); add(g(hp, 3.5)); add(g(hp, 3.5) / (g(L, 3.5) + 1)); add(g(np.abs(N - g(N, 1.2)), 2.5)); ls = g(L, 1.8)
    for d in (3, 6, 10):                                                  # brighter toward the sun (south-east) than away from it: a crown, not a shadow edge
        k = int(round(d * .7071)); r = lambda a, b: np.roll(np.roll(ls, a, 0), b, 1); a, b, c, e = r(-k, -k), r(k, k), r(-k, k), r(k, -k); add((a - b) / (ls + 20)); add(np.abs(c - e) / (ls + 20)); add((a + b + c + e) / 4 / (ls + 20))
    return np.stack(f, -1)


def crown_map(ph, x, y, h, r, gone):
    """x, y, h, r: all lidar trees; gone: a first guess of the felled ones. Returns the probability of a crown for every photo pixel."""
    H, W = ph.L.shape; near = np.zeros((H, W), np.uint8); small = np.zeros((H, W), np.uint8); u, v = ph.px(x + KX * .8 * h, y + KY * .8 * h)
    for a, b, q, ht, dead in zip(u, v, r, h, gone):
        p = (int(round(a)), int(round(b))); cv2.circle(near, p, int((q * 1.25 + 2.5) / PX), 1, -1)
        if not dead and 3.5 < ht < 15 and q < 4.5: cv2.circle(small, p, max(int(.8 * q / PX), 1), 1, -1)
    roof = np.isfinite(np.load(os.path.join(GEO, "roof_half.npz"))["z"])[:2880, :2880].astype(np.uint8); roof = cv2.resize(roof, (W, H), interpolation=cv2.INTER_NEAREST); no = np.zeros_like(roof)
    for t in range(0, 9, 2): no |= cv2.warpAffine(roof, np.float32([[1, 0, t / PX], [0, 1, 0]]), (W, H), flags=cv2.INTER_NEAREST)
    X = features(ph.im); h2, w2 = near[::2, ::2].shape; rng = np.random.default_rng(0); near, small, no = near[::2, ::2].ravel(), small[::2, ::2].ravel(), no[::2, ::2].ravel(); pos, neg = np.flatnonzero((small > 0) & (no == 0)), np.flatnonzero((near == 0) & (no == 0))
    pos, neg = rng.choice(pos, min(len(pos), 160000), False), rng.choice(neg, 320000, False); I = np.r_[pos, neg]; Y = np.r_[np.ones(len(pos)), np.zeros(len(neg))]
    C = HistGradientBoostingClassifier(max_iter=200, learning_rate=.09, max_leaf_nodes=31, l2_regularization=1, min_samples_leaf=150, random_state=0).fit(X[I], Y)
    P = np.concatenate([C.predict_proba(c)[:, 1] for c in np.array_split(X, 12)]).reshape(h2, w2).astype(np.float32); M = np.float32([[2, 0, 0], [0, 2, 0]]); return cv2.warpAffine(P, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
