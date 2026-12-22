"""What is the ground made of?  Class log-likelihoods for every lidar ground return and every photo pixel.

Classes: 0 asphalt, 1 light paving (concrete, brick, stone), 2 soft ground (lawn, bed, wood floor).
Histograms are learned from the middle of OSM ways and areas, so a badly placed way only blurs them a little.
Output .cache/ground/evidence.npz: pts [n,2], lp [n,3] (lidar); photo_lp [4800,4800,3] float16, photo_w [4800,4800] uint8 (0 = the
photo does not show the ground here: roof, roof lean, tree crown).
"""
import numpy as np, shapely, cv2, os
from scipy import ndimage as ndi
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
from gcommon import *
import osm
ROADS = {"residential", "tertiary", "secondary", "unclassified", "service", "tertiary_link", "secondary_link"}


def training(d):
    def ways(f):
        for i, (r, t) in d["ways"].items():
            if f(t) and t.get("bridge") != "yes" and t.get("tunnel") is None and t.get("area") != "yes" and t.get("layer") in (None, "0") and t.get("covered") != "yes":
                q = osm.coords(d, r)
                if len(q) > 1: yield LineString(q)
    U = lambda it, w: unary_union([g.buffer(w) for g in it])
    hard = U(ways(lambda t: "highway" in t), 3.0); parking = unary_union([p for i, t, p in osm.polygons(d, lambda t: t.get("amenity") == "parking" and t.get("parking") in (None, "surface") and "building" not in t)])
    foot = lambda t: t.get("highway") in ("footway", "pedestrian", "steps")
    s = [U(ways(lambda t: t.get("highway") in ROADS), 1.2).union(parking.buffer(-2)),
         U(ways(lambda t: foot(t) and (t.get("surface") in ("concrete", "paving_stones", "bricks", "brick") or t.get("footway") == "sidewalk") and t.get("footway") != "crossing"), .5),
         unary_union([p.buffer(-2) for i, t, p in osm.polygons(d, lambda t: t.get("landuse") in ("grass", "flowerbed") or t.get("natural") == "wood" or t.get("leisure") in ("garden", "golf_course"))]).difference(hard).difference(parking.buffer(3))]
    s[1] = s[1].difference(U(ways(lambda t: t.get("highway") in ROADS), 5.5)).difference(parking); s[0] = s[0].difference(U(ways(foot), 2.0)); return s


def smooth_hist(h, sg):
    h = ndi.gaussian_filter(h.astype(float), sg); return h / h.sum()


def leaning(n, east=.27, north=-.025):
    """Photo pixels taken by roofs and walls: everything above the ground is displaced east by 0.27 m per metre of height, so a building also hides
    a strip along its east side."""
    top = np.load(os.path.join(GEO, "roof_half.npz"))["z"].astype(np.float32); g = dem(); g = (g[:-1, :-1] + g[1:, 1:]) / 2; h = np.where(np.isfinite(top), top - g[:top.shape[0], :top.shape[1]], 0).astype(np.float32); new = [o for o in buildings() if (o["roof"].get("points") or 0) < 1.0 * shapely.Polygon(o["footprint"]).area]
    P = [Polygon(o["footprint"], o["holes"]).buffer(0) for o in new]; H = [max(6.0, ((o["roof"].get("p90") or 0) - o["ground"]["mean"]) if o["roof"].get("p90") else 12.0) for o in new]
    for p, v in zip(P, H): h = np.maximum(h, fill_poly([p], .5) * np.float32(v)) if p.intersects(box(*CORE)) else h
    h = ndi.maximum_filter(h, 3); m = h > 1.5
    for k in range(1, int(h.max() * east / .5) + 2): dy = int(round(k * .5 / east * -north / .5)); q = h * east >= k * .5 - .25; s = np.zeros_like(m); s[dy:, k:] = q[:q.shape[0] - dy, :-k]; m |= s
    return cv2.resize(ndi.binary_dilation(m).astype(np.uint8), (n, n), interpolation=cv2.INTER_NEAREST) > 0


def main():
    d = osm.load(); T = [t.intersection(box(*CORE)) for t in training(d)]; [shapely.prepare(t) for t in T]
    # ---- lidar: one histogram of intensity per class and echo type
    L = lidar(); m = L["cls"] == 2; P = L["xyz"][m][:, :2].astype(np.float64); I = L["intensity"][m].astype(np.float64); nr, rn = L["nr"][m], L["rn"][m]
    echo = np.where(nr == 1, 0, np.where(nr == 2, 1, 2)); b = np.clip((np.sqrt(I) - 15) / 85 * 48, 0, 47).astype(int); lp = np.zeros((len(P), 3), np.float32); lab = np.full(len(P), -1, np.int8)
    for k, t in enumerate(T): lab[shapely.contains_xy(t, P[:, 0], P[:, 1])] = k
    # the last vertical-datum strip edges differ a little in gain; a 3-bin blur of the histogram absorbs that
    for e in range(3):
        H = np.stack([smooth_hist(np.bincount(b[(lab == k) & (echo == e)], minlength=48), 1.5) for k in range(3)]); H = .93 * H + .07 / 48
        q = echo == e; lp[q] = np.log(H[:, b[q]]).T; c = lab[q]; ok = c >= 0; pred = lp[q].argmax(1)
        print("echo", e, "n", q.sum(), "accuracy per class", [round(float((pred[ok & (c == k)] == k).mean()), 3) for k in range(3)])
    # ---- photo: 3-D histogram of brightness, NDVI and red/blue, sun and shade learn themselves from brightness
    im = photo().astype(np.float32); R, G, B, N = im; br = (R + G + B) / 3; nd = (N - R) / np.maximum(N + R, 1); rb = np.log((R + 4) / (B + 4)); n = 4800
    w = np.where(leaning(n) | (np.load(os.path.join(GEO, "crown_p.npy")) > .35), 0, 1).astype(np.uint8)
    ib = np.clip(br / 256 * 24, 0, 23).astype(int); iv = np.clip((nd + .35) / .85 * 26, 0, 25).astype(int); ir = np.clip((rb + .7) / 1.4 * 18, 0, 17).astype(int); key = (ib * 26 + iv) * 18 + ir
    tl = np.full((n, n), -1, np.int8)
    for k, t in enumerate(T): tl[fill_poly([t], .3) > 0] = k
    tl[w == 0] = -1; H = np.stack([smooth_hist(np.bincount(key[tl == k], minlength=24 * 26 * 18).reshape(24, 26, 18), 1.0).ravel() for k in range(3)]); H = .95 * H + .05 / H.shape[1]
    pl = np.log(H)[:, key].transpose(1, 2, 0); pred = pl.argmax(2); print("photo px", [(int((tl == k).sum()), round(float((pred[tl == k] == k).mean()), 3)) for k in range(3)], "visible", round(float(w.mean()), 3))
    np.savez(os.path.join(WORK, "evidence.npz"), pts=P.astype(np.float32), lp=lp, z=L["xyz"][m][:, 2].astype(np.float32) - np.float32(BASE), photo_lp=pl.astype(np.float16), photo_w=w)


if __name__ == "__main__": main()
