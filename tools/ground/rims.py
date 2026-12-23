"""Heights of the floors that building models bring along, near the outlines of these floors, for bake.ts: where a floor lies higher than the ground before it,
the ground gets a riser up to it; where it lies lower, the edge of the ground hangs down to it.
Output .cache/ground/stage/flat/rims.gz: uint32 n, uint32 square[n] (row * 5760 + column of 25 cm, row 0 = north, from the corner x -620, y 960), float32 height[n].
Second file stage/flat/over.gz, same form: the floors of models that lie on the ground or up to 12 cm under it, 75 cm wide or more; the drawn ground is kept 3 cm below them, so that it never comes through a floor.
Third file stage/flat/levels.json (edits.LEVEL): planters inside a ring of a model, [{p: outline, z}]: their earth is drawn level at that height.
Run it after footprints.py and late.py, before bake.mjs."""
import glob, gzip, json, os, pickle
from multiprocessing import Pool
import numpy as np, cv2, shapely
from gcommon import *
N = 5760; UNDER = .12  # metres


def write(name, key, z):
    o = np.lexsort((-z, key)); key, z = key[o], z[o]; first = np.r_[True, np.diff(key) > 0]; key, z = key[first].astype("<u4"), z[first].astype("<f4"); f = os.path.join(WORK, "stage", "flat", name); os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, "wb") as h: h.write(gzip.compress(np.array([len(key)], "<u4").tobytes() + key.tobytes() + z.tobytes(), 6, mtime=0))
    return len(key), os.path.getsize(f) // 1000


def lying(f):
    """Squares of 25 cm in which a model has a surface at the height of the ground or a little under it."""
    import footprints
    try: d = np.load(f, allow_pickle=False); p = d["pos0"].astype(np.float64); i = d["idx0"]
    except Exception: return None
    T = np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)[i.reshape(-1, 3)]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); T = T[n[:, 2] > .7 * (np.linalg.norm(n, axis=1) + 1e-12)]
    if not len(T): return None
    c0, r0 = np.maximum(np.floor((T[..., :2].min((0, 1)) - [X0, Y0]) * 4).astype(int), 0); c1, r1 = np.minimum(np.ceil((T[..., :2].max((0, 1)) - [X0, Y0]) * 4).astype(int), N)
    if c1 <= c0 or r1 <= r0: return None
    H = np.load(os.path.join(WORK, "heights.npz"))["z"].astype(float); x, y = np.meshgrid(X0 + (np.arange(c0, c1) + .5) / 4, Y0 + (np.arange(r0, r1) + .5) / 4); G = bilinear(H, x.ravel(), y.ravel(), 1.0).reshape(x.shape); Z = footprints.lay(T, G, np.array([X0 + c0 / 4, Y0 + r0 / 4]), .25, UNDER, .03); m = np.pad((~np.isnan(Z)).astype(np.uint8), 2); k = np.ones((3, 3), np.uint8); m = (cv2.dilate(cv2.erode(m, k), np.ones((5, 5), np.uint8)) & m)[2:-2, 2:-2]  # floors, not the ledges and thresholds of walls: the ground would get a ditch before every door
    r, c = np.nonzero(m); return (N - 1 - r - r0) * N + c + c0, Z[r, c]


def main():
    files = [f for f in glob.glob(os.path.join(ROOT, ".cache", "buildings", "*.npz")) if not os.path.basename(f).startswith("ground-")]
    with Pool(8) as pool: q = [r for r in pool.imap_unordered(lying, files, chunksize=4) if r is not None]
    print("surfaces on the ground:", *write("over.gz", np.concatenate([a for a, _ in q]), np.concatenate([b for _, b in q])))
    import edits; json.dump([dict(p=np.round(shapely.get_coordinates(g.exterior), 3).tolist(), z=z) for g, z in edits.LEVEL], open(os.path.join(WORK, "stage", "flat", "levels.json"), "w"))
    M = pickle.load(open(os.path.join(WORK, "footprints.pkl"), "rb")); F = pickle.load(open(os.path.join(WORK, "final.pkl"), "rb"))["floors"]; P = np.concatenate([v["at"] for v in M.values() if len(v["at"])]); m = np.zeros((N, N), np.uint8)
    for g in shapely.get_parts(F):
        for q in (g.exterior, *g.interiors): cv2.polylines(m, [np.rint((np.asarray(q.coords)[:, :2] * [1, -1] + [-X0, Y1]) * 4 * 16 - 8).astype(np.int32)], True, 1, 1, cv2.LINE_8, 4)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8)); c = np.floor((P[:, 0] - X0) * 4).astype(int); r = np.floor((Y1 - P[:, 1]) * 4).astype(int); k = (c >= 0) & (r >= 0) & (c < N) & (r < N); c, r, z = c[k], r[k], P[k, 2]; k = m[r, c] > 0; key = (r * N + c)[k]; z = z[k]
    print("floors along their outlines: %d squares of 25 cm, %d kB" % write("rims.gz", key, z))


if __name__ == "__main__": main()
