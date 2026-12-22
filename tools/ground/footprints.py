"""Where finished building models (.cache/buildings/<slug>.npz) really stand, and which floors, steps and terraces they bring along.
Output .cache/ground/footprints.pkl: {slug: dict(ids, walls: closed outlines at ground level (empty where the model stands on open columns or shows only one side),
floors: outlines of upward surfaces that lie at, or up to 0.9 m under, the measured ground; at: samples x, y, z of them every 25 cm)}.
The ground is cut open exactly there (mesh2d.py) and kept a little below (heights.py), so that it never sticks out of a floor.
Run it again when buildings have changed, then final.py and everything after it."""
import glob, json, os, pickle
import numpy as np, cv2, numba as nb
from scipy import ndimage as ndi
from shapely.geometry import Polygon
from gcommon import *
RES = .125; DEEP, OVER = .9, .07


@nb.njit(cache=True)
def lay(T, G, lo, res, below, above):
    """Highest upward surface within reach of the ground G on a raster (row 0 = south); nan where there is none."""
    h, w = G.shape; out = np.full((h, w), np.nan)
    for k in range(len(T)):
        a, b, c = T[k, 0], T[k, 1], T[k, 2]; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-7: continue
        x0 = max(int((min(a[0], b[0], c[0]) - lo[0]) / res), 0); x1 = min(int((max(a[0], b[0], c[0]) - lo[0]) / res) + 1, w); y0 = max(int((min(a[1], b[1], c[1]) - lo[1]) / res), 0); y1 = min(int((max(a[1], b[1], c[1]) - lo[1]) / res) + 1, h)
        for y in range(y0, y1):
            for x in range(x0, x1):
                px = lo[0] + (x + .5) * res - a[0]; py = lo[1] + (y + .5) * res - a[1]; u = (px * (c[1] - a[1]) - (c[0] - a[0]) * py) / d; v = ((b[0] - a[0]) * py - px * (b[1] - a[1])) / d
                if u < -1e-6 or v < -1e-6 or u + v > 1 + 1e-6: continue
                z = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])
                if G[y, x] - below < z < G[y, x] + above and not (out[y, x] >= z): out[y, x] = z
    return out


def polys(m, lo, res, shrink, amin):
    out = []
    for c in cv2.findContours(m.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0]:
        if len(c) > 7 and cv2.contourArea(c, True) != 0: g = Polygon(c[:, 0] * res + lo + res / 2).buffer(0).buffer(-shrink, join_style="mitre").simplify(res); out += [q for q in getattr(g, "geoms", [g]) if q.area > amin]
    return out


def look(d, H, tall=1.6, r=12):
    p, i = d["pos0"].astype(np.float64), d["idx0"]; T = np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)[i.reshape(-1, 3)]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); up = n[:, 2] > .7 * (np.linalg.norm(n, axis=1) + 1e-12)
    lo = T[..., :2].min((0, 1)) - 3; size = np.ceil((T[..., :2].max((0, 1)) + 3 - lo) / RES).astype(int); xx, yy = np.meshgrid(lo[0] + (np.arange(size[0]) + .5) * RES, lo[1] + (np.arange(size[1]) + .5) * RES); G = bilinear(H, np.clip(xx.ravel(), X0, X1), np.clip(yy.ravel(), Y0, Y1), 1.0).reshape(xx.shape)
    # ---- walls: everything between 5 cm and 1.6 m (or more, where a terrace hides the foot) above the ground, gaps (up to 3 m at last) closed, filled
    c = T.mean(1); g = bilinear(H, np.clip(c[:, 0], X0, X1), np.clip(c[:, 1], Y0, Y1), 1.0); q = (T[..., 2].max(1) > g + .05) & (T[..., 2].min(1) < g + tall); m = np.zeros((size[1], size[0]), np.uint8); xy = np.rint((T[q][..., :2] - lo) / RES * 16 - 8).astype(np.int32)
    for f in xy: cv2.polylines(m, [f], True, 1, 1, cv2.LINE_8, 4); cv2.fillConvexPoly(m, f, 1, cv2.LINE_8, 4)
    m = np.pad(m > 0, 16); disc = np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r; f = ndi.binary_fill_holes(cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, disc.astype(np.uint8)) > 0); w = ndi.binary_dilation(ndi.binary_opening(f, iterations=5), iterations=8, mask=f)[16:-16, 16:-16]
    # ---- floors
    F = lay(T[up], G, lo, RES, DEEP, OVER); f = ndi.binary_opening(ndi.binary_closing(~np.isnan(F), iterations=1), iterations=1); Z = F[1::2, 1::2]; at = np.c_[xx[1::2, 1::2].ravel(), yy[1::2, 1::2].ravel(), Z.ravel()]; at = at[(f[1::2, 1::2] & ~np.isnan(Z)).ravel()]
    return polys(w, lo, RES, .07, 6), polys(f, lo, RES, .06, .05), at


def main():
    import shapely, wishes
    H = np.load(os.path.join(WORK, "heights.npz")); H = (H["raw"] if "raw" in H.files else H["z"]).astype(float); B = {o["id"]: Polygon(o["footprint"], o["holes"]).buffer(0) for o in buildings()}; out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, ".cache", "buildings", "*.npz"))):
        n = os.path.basename(f)[:-4]
        if n[0] == "_" or n.startswith("ground-") or wishes.bridge(n): continue
        d = np.load(f, allow_pickle=False); ids = [i for i in json.loads(str(d["meta"])).get("osmIds", []) if i in B]; A = shapely.union_all([B[i] for i in ids]) if ids else Polygon()
        for tall, r in ((1.6, 1), (1.6, 3), (1.6, 6), (1.6, 12), (3.5, 6), (6.0, 12)):  # the least change that closes the outline
            W, F, at = look(d, H, tall, r); share = shapely.union_all(W).intersection(A.buffer(1)).area / max(A.area, 1) if ids else 1.0
            if share > .85 or not ids or (r == 12 and share > .45): break
        if share < .45: W = []
        out[n] = dict(ids=ids, walls=W, floors=F, at=at); print(f"{n:24s} walls {share:4.0%} of the map outline ({A.area:.0f} m2){f' (walls up to {tall} m, gaps {r * .25} m)' if W else ', open: map outline kept'}; floors near the ground {sum(p.area for p in F):.0f} m2 in {len(F)} parts")
    pickle.dump(out, open(os.path.join(WORK, "footprints.pkl"), "wb"))


if __name__ == "__main__": main()
