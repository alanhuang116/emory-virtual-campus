"""Areaways, light wells and pits under gratings next to buildings, taken out of the bare ground.

The laser shines through steel gratings and falls into light wells, so the "ground" of the survey has ditches of up to 3 m along many walls
where a visitor really walks on a grating or sees a railing.  A hole is what would fill with rain: a hollow without a way out, the
buildings being walls.  A passage between a building and a retaining wall drains at its ends and is left alone, and so is a bank.

`patched()` gives the ground with these places closed at the level of the lawn or pavement around them, and the mask of what was closed.
data/geo/terrain_patches.json: "keep" (polygons where a real, open sunken court is modelled), "set" (heights given by hand, points x y z)."""
import heapq, json, os
import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import LinearNDInterpolator
from numba import njit
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); RES = .5; X0, Y0, X1, Y1 = -620, -480, 820, 960; BASE = 280.0


def raster(polys, shape):
    from PIL import Image, ImageDraw
    im = Image.new("L", (shape[1], shape[0]), 0); d = ImageDraw.Draw(im)
    for p in polys: d.polygon([((q[0] - X0) / RES, (Y1 - q[1]) / RES) for q in p], fill=1)
    return np.array(im) > 0


def footprints(shape):
    B = json.load(open(os.path.join(ROOT, "data", "geo", "buildings.json"), encoding="utf8")); B = B if isinstance(B, list) else B["buildings"]
    return raster([b["footprint"] for b in B if b.get("footprint")], shape) & ~raster([h for b in B for h in (b.get("holes") or [])], shape)


@njit(cache=True)
def _flood(Z, done, w, h):
    out = np.full(h * w, np.inf); Q = [(0.0, -1)]; Q.pop()
    for k in range(h * w):
        r, c = k // w, k % w
        if (r == 0 or c == 0 or r == h - 1 or c == w - 1) and not done[k]: done[k] = True; out[k] = Z[k]; heapq.heappush(Q, (Z[k], k))
    while Q:
        v, k = heapq.heappop(Q); c = k % w
        for j in (k - 1 if c else -1, k + 1 if c < w - 1 else -1, k - w, k + w):
            if 0 <= j < h * w and not done[j]: done[j] = True; out[j] = max(Z[j], v); heapq.heappush(Q, (out[j], j))
    return out


def flood(z, wall):
    """Level to which rain would stand (priority flood from the border); walls hold no water and let none through."""
    h, w = z.shape; out = _flood(z.astype(np.float64).ravel(), wall.ravel().copy(), w, h).reshape(h, w); return np.where(np.isfinite(out), out, z)


def patched(z, log=print, deep=.35, reach=9.0, largest=130.0):
    """z: ground on the half-metre grid (any datum). Returns (ground, mask)."""
    from build_terrain import fill
    F = footprints(z.shape); f = os.path.join(ROOT, "data", "geo", "terrain_patches.json"); hand = json.load(open(f, encoding="utf8")) if os.path.exists(f) else {}
    keep = raster([k["poly"] for k in hand.get("keep", [])], z.shape); near = ndi.distance_transform_edt(~F) * RES < reach
    # Footprints on the map are up to a metre too large or too small: the hole may reach under the drawn wall, so it is searched with walls drawn 1 m thinner as well.
    hole = np.zeros(z.shape, bool)
    for wall in (F, ndi.binary_erosion(F, iterations=2)): hole |= (flood(z, wall) - z > deep) & ~wall
    lab, n = ndi.label(hole); idx = np.arange(1, n + 1); area = ndi.sum(hole, lab, idx) * RES ** 2; share = ndi.mean(near, lab, idx); good = (area > 1.2) & (area < largest) & (share > .75); hole = np.isin(lab, idx[good]) & ~keep
    wide = ndi.binary_dilation(hole, iterations=3) & near & ~keep  # the smoothed rim of the hole
    a = np.where(wide | F, np.nan, z); out = np.where(wide & ~F, fill(a), z); out = np.where(wide & ~F, np.maximum(out, z), z); mask = wide & ~F
    for p in hand.get("set", []):
        P = np.array(p["points"], float); r0, r1 = int((Y1 - P[:, 1].max()) / RES), int((Y1 - P[:, 1].min()) / RES) + 2; c0, c1 = int((P[:, 0].min() - X0) / RES), int((P[:, 0].max() - X0) / RES) + 2
        c, r = np.meshgrid(np.arange(c0, c1), np.arange(r0, r1)); v = LinearNDInterpolator(P[:, :2], P[:, 2])(X0 + c * RES, Y1 - r * RES); ok = np.isfinite(v); out[r[ok], c[ok]] = v[ok] + p.get("base", BASE if z.mean() > 200 else 0); mask[r[ok], c[ok]] = True
    log(f"holes at walls: {int(good.sum())}, {mask.sum() * RES ** 2:.0f} m2 closed, deepest {np.max(np.where(mask, out - z, 0)):.1f} m"); return out, mask


if __name__ == "__main__":
    import sys, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); t = time.time()
    d = np.load(os.path.join(ROOT, ".cache", "geo", "dem_half.npz")); z = d["raw"] if "raw" in d.files else d["z"]; o, m = patched(z.astype(np.float64)); lab, n = ndi.label(m); print(n, "places", round(time.time() - t, 1), "s")
    L = sorted(((float((np.where(lab[s] == i + 1, o[s] - z[s], 0)).max()), float((lab[s] == i + 1).sum() * .25), s) for i, s in enumerate(ndi.find_objects(lab))), key=lambda e: -e[0] * e[1])
    for dp, a, s in L[:int(sys.argv[1]) if len(sys.argv) > 1 else 40]: print(f"depth {dp:4.1f}  area {a:5.0f}  at {X0 + (s[1].start + s[1].stop) / 4:7.1f} {Y1 - (s[0].start + s[0].stop) / 4:7.1f}")
