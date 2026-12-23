"""How well the drawn paving agrees with the real one: random places on campus, looked at one by one in the aerial photo WITHOUT the drawn layout, then compared.

  agreement.py sheets        .cache/ground/agree/sheet_<n>.png: the aerial photo round each place, the place itself in the middle of the ring; points.npy
  (look at them and write tools/ground/agreement.json: {"0": "p", "1": "u", "2": "?", ...}; p paved, u unpaved, ? hidden by a crown, a shadow or a car, or not to be decided)
  agreement.py compare       share of places where the map of surfaces for feet and plants (surface.bin.gz, half a metre) says the same, with the mistakes one by one

The places are drawn at random (seed 7) from the middle 1.4 by 1.4 km without houses, private gardens and whatever stands under a tree (the survey has a return more than 2 m over the ground within 1.5 m), so the shares are true for the open ground of the campus and its streets."""
import gzip, json, os, pickle, sys
import cv2, numpy as np, shapely
from gcommon import *
import surface
N, COLS, ROWS, SIDE, PX = 240, 8, 6, 20.0, 230
HERE = os.path.dirname(os.path.abspath(__file__)); OUT_ = os.path.join(WORK, "agree")


def points():
    F = pickle.load(open(os.path.join(WORK, "final.pkl"), "rb")); g = shapely.box(-600, -460, 800, 940).difference(shapely.union_all([F["home"], F["buildings"].buffer(1.0), F["under"] if F["under"] is not None else shapely.Polygon()])); shapely.prepare(g)
    from scipy.spatial import cKDTree
    import cut
    L = np.load(os.path.join(GEO, "lidar_core.npz")); p = L["xyz"][L["cls"] != 2]; high = p[p[:, 2] - 280 - cut.Ground().height(p[:, 0], p[:, 1]) > 2.0]; tree = cKDTree(high[:, :2]); r = np.random.default_rng(7); out = []; b = g.bounds
    while len(out) < N:
        x, y = r.uniform(b[0], b[2]), r.uniform(b[1], b[3])
        if shapely.contains_xy(g, x, y) and np.isinf(tree.query([x, y], distance_upper_bound=1.5)[0]): out.append((x, y))
    return np.array(out)


def sheets():
    os.makedirs(OUT_, exist_ok=True); P = points(); np.save(os.path.join(OUT_, "points.npy"), P); A = photo(); t = (np.arange(PX) + .5) / PX * SIDE - SIDE / 2; gx, gy = np.meshgrid(t, -t)
    for s in range(-(-N // (COLS * ROWS))):
        im = np.full((ROWS * (PX + 6), COLS * (PX + 6), 3), 255, np.uint8)
        for k in range(COLS * ROWS):
            i = s * COLS * ROWS + k
            if i >= N: break
            x, y = P[i]; c = np.stack([bilinear(A[b], (x + gx).ravel(), (y + gy).ravel(), .3, corner=False).reshape(PX, PX) for b in (2, 1, 0)], -1); lo, hi = np.percentile(c, [1, 99]); c = np.clip((c - lo) / max(hi - lo, 40) * 235 + 10, 0, 255).astype(np.uint8).copy()
            cv2.circle(c, (PX // 2, PX // 2), 11, (0, 255, 255), 1, cv2.LINE_AA); cv2.putText(c, str(i), (3, 13), 0, .45, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(c, str(i), (3, 13), 0, .45, (255, 255, 255), 1, cv2.LINE_AA); r, q = divmod(k, COLS); im[r * (PX + 6):r * (PX + 6) + PX, q * (PX + 6):q * (PX + 6) + PX] = c
        cv2.imwrite(os.path.join(OUT_, f"sheet_{s}.png"), im)
    print(N, "places,", s + 1, "sheets")


def compare():
    P = np.load(os.path.join(OUT_, "points.npy")); L = json.load(open(os.path.join(HERE, "agreement.json"), encoding="utf8")); S = np.frombuffer(gzip.decompress(open(os.path.join(ROOT, "public", "assets", "world", "surface.bin.gz"), "rb").read()), np.uint8).reshape(2880, 2880); name = {v: k for k, v in surface.CODE.items()}
    hard = {surface.CODE[k] for k in surface.CODE if any(w in k for w in ("asphalt", "concrete", "brick", "stone", "track", "court", "kerb"))}; at = lambda x, y: S[int((960 - y) * 2), int((x + 620) * 2)]; n = {}; near = 0
    for i, (x, y) in enumerate(P):
        l = L.get(str(i), "?")
        if l == "?": n["?"] = n.get("?", 0) + 1; continue
        d = at(x, y) in hard; n[l, d] = n.get((l, d), 0) + 1
        if d != (l == "p"):
            e = any((at(x + a, y + b) in hard) == (l == "p") for a in (-.8, 0, .8) for b in (-.8, 0, .8)); near += e; print(f"  {i:3d} at ({x:.1f}, {y:.1f}): photo {'paved' if l == 'p' else 'unpaved'}, drawn {name[at(x, y)]}", "(edge within 0.8 m)" if e else "")
    pp, pu, up, uu = n.get(("p", True), 0), n.get(("p", False), 0), n.get(("u", True), 0), n.get(("u", False), 0); t = pp + pu + up + uu; po = (pp + uu) / t; pe = ((pp + pu) * (pp + up) + (uu + up) * (uu + pu)) / t ** 2
    print(f"decided {t} of {len(P)}; same {pp + uu} = {po:.1%} (+- {1.96 * (po * (1 - po) / t) ** .5:.1%}); of the really paved places drawn as paved {pp / (pp + pu):.1%}; of the places drawn as paved really paved {pp / (pp + up):.1%}; intersection over union {pp / (pp + pu + up):.1%}; kappa {(po - pe) / (1 - pe):.2f}; {near} of the {pu + up} mistakes lie within 0.8 m of an edge")


if __name__ == "__main__": (sheets if sys.argv[1:] == ["sheets"] else compare)()
