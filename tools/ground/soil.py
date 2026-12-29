"""Soft maps sampled at the ground vertices, 2 m cells over the core box, row 0 = north: litter (woodland floor, fallen leaves under crowns), wear
(thin grass: deep shade under big crowns, corners people cut), sports turf and the direction of its mowing bands.  Then the hollows of the 1 m height grid where rain stands: every basin holds
at most 5 cm above its lowest point, as if drains took the rest.  Output .cache/ground/soil.npz: soil uint8 [720, 720, 4], hollow uint8 [1441, 1441] (0.25 mm); pack.py puts them into the pieces of the ground mesh, so run it after this."""
import os, pickle
import numpy as np, cv2, shapely
from scipy import ndimage as ndi
from gcommon import *


def hollows():
    from skimage.morphology import reconstruction
    z = np.load(os.path.join(WORK, "heights.npz"))["z"].astype(np.float64); assert z.shape == (1441, 1441), z.shape; seed = np.full_like(z, z.max()); seed[0], seed[-1], seed[:, 0], seed[:, -1] = z[0], z[-1], z[:, 0], z[:, -1]
    full = reconstruction(seed, z, method="erosion"); l, n = ndi.label(full - z > 1e-4, np.ones((3, 3))); lo = ndi.minimum(z, l, np.arange(1, n + 1)); top = np.minimum(np.r_[0, lo] + .05, 1e9)[l]; d = np.where(l > 0, np.minimum(full, top) - z, 0); d = np.clip(d, 0, .063)
    B = fill_poly([shapely.union_all(np.array(list(getattr(pickle.load(open(os.path.join(WORK, "final.pkl"), "rb"))["buildings"], "geoms", []))))], 1.0) > 0; b = np.zeros_like(d, bool); b[:-1, :-1] |= B; b[1:, 1:] |= B; d[ndi.binary_erosion(b)] = 0; print("hollows", n, "share of ground over 5 mm", round(float((d > .005).mean()), 4), "over 3 cm", round(float((d > .03).mean()), 4)); return (np.rint(d * 4000 / 6) * 6).astype(np.uint8)


def corners(F):
    """Inner corners between walks that people cut across: what a disc of 1.4 to 3 m radius cannot reach outside the paving."""
    from final import poly
    full = shapely.union_all([F["patch"]["concrete"], F["patch"]["brick"]]).buffer(0); pav = full.buffer(-.35).buffer(.37).intersection(full)  # a mowing edge of 0.3 m is no walk
    out = np.zeros((2880, 2880), np.float32); hard = fill_poly([full, F["road"], F["buildings"], F["patch"]["bed"]], .5) > 0
    a = fill_poly([pav], .5) > 0; d = ndi.distance_transform_edt(~a) * .5
    for r, w in ((1.4, 1.0), (2.2, .75), (3.0, .5)): big = ndi.distance_transform_edt(d < r) * .5 < r; out = np.maximum(out, w * (big & ~a))
    out[ndi.binary_opening(out > 0, iterations=7)] = 0; out[hard] = 0; return ndi.gaussian_filter(out, 1.0)  # wide gaps between walks are lawns, not corners


def sports():
    """Weight (0-1) of sports turf with broad mowing bands, and the direction of the bands in radians, on the 2 m grid."""
    import osm
    w = np.zeros((720, 720), np.float32); a = np.zeros((720, 720), np.float32); best = np.full((720, 720), 1e9); yy, xx = np.mgrid[0:720, 0:720]; xx = X0 + 1 + 2 * xx; yy = Y1 - 1 - 2 * yy
    for i, t, p in osm.polygons(osm.load(), lambda t: t.get("leisure") == "pitch" and t.get("sport") in ("soccer", "multi", "baseball", "softball", "american_football")):
        c = np.asarray(p.minimum_rotated_rectangle.exterior.coords); e = np.diff(c[:3], axis=0); l = np.linalg.norm(e, axis=1); k = e[int(np.argmin(l))] if t.get("sport") != "multi" else e[int(np.argmax(l))]; ang = np.arctan2(k[1], k[0]) % np.pi; d = shapely.distance(p, shapely.points(xx, yy)); m = d < best; a[m] = ang; best = np.minimum(best, d); w = np.maximum(w, (d < 1).astype(np.float32))
    return ndi.gaussian_filter(w, .7), a


def main():
    import edits, osm, surface
    from final import trees
    wood = surface.woodland(osm.load()).astype(np.float32); T = trees(); q = (np.abs(T["x"] - 100) < 730) & (np.abs(T["y"] - 240) < 730); x, y, r = T["x"][q], T["y"][q], T["r"][q]; F = pickle.load(open(os.path.join(WORK, "final.pkl"), "rb"))
    c = fill_poly(list(shapely.buffer(shapely.points(x, y), np.maximum(r, 1.0), quad_segs=4)), 1.0).astype(np.float32); big = fill_poly(list(shapely.buffer(shapely.points(x[r > 4.5], y[r > 4.5]), r[r > 4.5] * .6, quad_segs=4)), 1.0).astype(np.float32)
    w = cv2.resize(wood, (1440, 1440), interpolation=cv2.INTER_AREA); cut = cv2.resize(corners(F), (1440, 1440), interpolation=cv2.INTER_AREA)
    litter = np.clip(ndi.gaussian_filter(w, 2.5) * .95 + ndi.gaussian_filter(c, 1.6) * .22 * (1 - w), 0, 1); wear = np.clip(ndi.gaussian_filter(big, 2.0) * .30 * (1 - w) + .75 * cut, 0, 1); sp, ang = sports()
    yy, xx = np.mgrid[0:1440, 0:1440]; X, Y = X0 + .5 + xx, Y1 - .5 - yy
    for px, py, ra, rb, k in edits.WORN: wear = np.maximum(wear, k * np.clip(1.6 - 1.2 * np.hypot((X - px) / ra, (Y - py) / rb), 0, 1).astype(np.float32))  # goal mouths
    a = np.stack([cv2.resize(v.astype(np.float32), (720, 720), interpolation=cv2.INTER_AREA) for v in (litter, wear)], -1); b = np.rint(a * 51).astype(np.uint8) * 5; b = np.dstack([b, np.rint(sp * 51).astype(np.uint8) * 5, np.rint(ang / np.pi * 255).astype(np.uint8)])
    np.savez_compressed(os.path.join(WORK, "soil.npz"), soil=b, hollow=hollows()); print("soil.npz; litter mean", round(float(a[..., 0].mean()), 3), "wear mean", round(float(a[..., 1].mean()), 3), "corner cuts", round(float((cut > .3).sum())), "m2, sports turf", round(float(sp.sum() * 4)), "m2")


if __name__ == "__main__": main()
