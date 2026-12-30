"""Thickets: where shrubs, saplings and vines cover the ground, so that nobody mows there - along the railway, at the edges of the woods, on some slopes.

  .cache/tools/venv/Scripts/python.exe -X utf8 tools/geo/thickets.py [--view picture.jpg]        (after a whole run of the ground, because it leaves out what is paved, built or planted)

Output data/geo/thickets.json: {"note", "areas": [{"what", "ring": [[x, y north], ...], "holes"}]}.  tools/ground/surface.py (woodland) draws them as floor of the woods, tools/vegetation/thickets.py plants them.

The laser survey of 2018 sees it from above: over a lawn with trees almost nothing comes back between .4 and 3.5 m above the ground, over a thicket most of what comes back below the crowns does.  What was cleared since then is
sorted out with the aerial photograph of October 2025 (green in the infrared).  Taken are the strip between the railway and the next pavement wherever something taller than 2.5 m or a thicket stands in it, patches that touch a wood, and
other patches of 300 m2 and more.  How dense a thicket is and what grows in it cannot be seen from the air."""
import argparse, gzip, json, os, pickle, sys, time
import cv2, numpy as np, rasterio, shapely
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [HERE, os.path.join(ROOT, "tools", "ground")]
import osm, surface
from gcommon import WORK, fill_poly
OUT = os.path.join(ROOT, "data", "geo", "thickets.json"); N = 2880   # cells of half a metre, x from -620, y down from 960
#: metres from the middle of the next track: where the ballast ends, how far the strip along the railway reaches
RAILS = (3.6, 42.0)
#: x, y, radius: looked at in the photograph and left as they are (lawns under single trees, yards)
NOT = [(-205, 500, 48), (117, 488, 20), (-189, 235, 20)]


def half(a): return cv2.resize(a.astype(np.float32), (N, N), interpolation=cv2.INTER_LINEAR)


def survey():
    """Share of low plants among what lies below the crowns, their number per m2, height of the canopy; metre cells."""
    L = np.load(os.path.join(ROOT, ".cache", "geo", "lidar_core.npz")); X, C = L["xyz"], L["cls"]; k = (X[:, 0] > -619) & (X[:, 0] < 819) & (X[:, 1] > -479) & (X[:, 1] < 959); X, C = X[k], C[k]; z = X[:, 2] - 280.0
    i, j = (960 - X[:, 1]).astype(int), (X[:, 0] + 620).astype(int); c = i * 1440 + j; count = lambda q, w=None: np.bincount(c[q], None if w is None else w[q], 1440 ** 2).reshape(1440, 1440); g = C == 2
    a, b = ndi.gaussian_filter(count(g, z), 1.3), ndi.gaussian_filter(count(g).astype(float), 1.3); G = np.where(b > .02, a / np.maximum(b, 1e-6), np.nan); G = G[tuple(ndi.distance_transform_edt(~np.isfinite(G), return_distances=False, return_indices=True))]
    h = z - ndi.map_coordinates(G, [960 - X[:, 1] - .5, X[:, 0] + 619.5], order=1, mode="nearest"); v = (C >= 3) & (C <= 5); low = ndi.gaussian_filter(count(v & (h > .4) & (h < 3.5)).astype(np.float32), 1.5); gr = ndi.gaussian_filter(count(g).astype(np.float32), 1.5)
    top = np.zeros(1440 ** 2, np.float32); np.maximum.at(top, c[v], np.clip(h[v], 0, 60).astype(np.float32)); return low / np.maximum(low + gr, .05), low, top.reshape(1440, 1440)


def rings(mask, least):
    """Outlines of a mask as polygons, half a metre true."""
    out = []; m = np.pad(mask.astype(np.uint8), 1); cs, H = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); f = lambda c: np.c_[(c[:, 0, 0] - .5) / 2 - 620, 960 - (c[:, 0, 1] - .5) / 2]
    for k, c in enumerate(cs):
        if H[0][k][3] >= 0 or len(c) < 8: continue
        holes = []; q = H[0][k][2]
        while q >= 0:
            if len(cs[q]) > 20: holes.append(f(cs[q]))
            q = H[0][q][0]
        p = shapely.Polygon(f(c), holes).buffer(.3).simplify(.35).buffer(0)
        for g in shapely.get_parts(p):
            if g.geom_type == "Polygon" and g.area > least: out.append(g)
    return out


def main():
    a = argparse.ArgumentParser(); a.add_argument("--view"); a = a.parse_args(); t0 = time.time(); d = osm.load(); share, low, top = survey(); print("survey", round(time.time() - t0, 1), "s")
    F = pickle.load(open(os.path.join(WORK, "final.pkl"), "rb")); wood = surface.woodland(d, False); full = [g for q in [*F["patch"].values(), F["road"], F["buildings"], F["home"]] for g in shapely.get_parts(q) if g.geom_type == "Polygon" and not g.is_empty]
    P = lambda f: fill_poly([p for _, t, p in osm.polygons(d, f)], .5) > 0; taken = (fill_poly(full, .5) > 0) | P(lambda t: t.get("leisure") in ("pitch", "track", "golf_course", "swimming_pool") or t.get("natural") == "water")
    l, n = ndi.label(ndi.binary_dilation(taken, iterations=2)); size = np.bincount(l[taken], minlength=n + 1) / 4; taken &= (size > 70)[l]; free = ~taken & ~wood  # a small bed or a patch of paving by itself is no reason for a hole: late.py takes it away
    with rasterio.open(os.path.join(ROOT, ".cache", "geo", "naip_reg.tif")) as r: A = r.read().astype(np.float32)
    nd = cv2.resize(ndi.uniform_filter((A[3] - A[0]) / np.maximum(A[3] + A[0], 1), 7), (N, N), interpolation=cv2.INTER_AREA)
    rail = shapely.union_all([shapely.LineString(osm.coords(d, r)) for r, t in d["ways"].values() if t.get("railway") == "rail" and len(osm.coords(d, r)) > 1]); yy, xx = np.mgrid[0:N // 2, 0:N // 2]; D = half(shapely.distance(rail, shapely.points(xx - 619.5, 959.5 - yy)))
    thick = ndi.gaussian_filter((half(share > .38) * half(low > .20) > .5).astype(np.float32), 3.5) > .45; tall = ndi.gaussian_filter((half(top) > 2.5).astype(np.float32), 6) > .5
    strip = (D > RAILS[0]) & (D < RAILS[1]) & (thick | tall) & free; strip = ndi.binary_closing(strip, iterations=5) & free & (D > RAILS[0]); strip = ndi.binary_opening(strip, iterations=2)
    # between the railway and the strip nothing is mown either
    near = (D > RAILS[0]) & (D < 9) & free & (ndi.distance_transform_edt(~strip) < 14); strip |= near
    rest = thick & free & ~strip; l, n = ndi.label(rest); size = np.bincount(l.ravel()) / 4; edge = np.bincount(l[ndi.binary_dilation(wood | strip, iterations=5)], minlength=n + 1) / 4; green = np.r_[0, ndi.mean(nd, l, np.arange(1, n + 1))]; size[0] = 0; take = (green > .08) & ((size > 300) | (size > 60) & (edge > 6)); other = take[l]
    for x, y, r in NOT: q = (np.hypot(np.arange(N) / 2 - 620 - x, (960 - np.arange(N) / 2 - y)[:, None]) < r); strip &= ~q; other &= ~q
    out = [("beside the railway", p) for p in rings(strip, 25)] + [("at the edge of a wood or on a slope", p) for p in rings(other, 40)]; r1 = lambda c: [[round(float(x), 1), round(float(y), 1)] for x, y in np.asarray(c.coords)[:-1]]
    rows = [json.dumps({"what": w, "ring": r1(p.exterior), "holes": [r1(h) for h in p.interiors]}, separators=(",", ":")) for w, p in out]
    note = "Ground covered by shrubs, saplings and vines where nobody mows: made by tools/geo/thickets.py from the laser survey of 2018 (3DEP) and the aerial photograph of October 2025 (NAIP); x, y north in metres of the campus frame"
    with open(OUT, "w", encoding="utf8", newline="\n") as f: f.write('{"note": ' + json.dumps(note) + ',\n"areas": [\n' + ",\n".join(rows) + "\n]}\n")
    print(len(out), "areas;", {k: (sum(w == k for w, _ in out), round(sum(p.area for w, p in out if w == k)), "m2") for k in dict.fromkeys(w for w, _ in out)}, os.path.getsize(OUT) // 1024, "kB", round(time.time() - t0, 1), "s")
    if a.view:
        im = np.clip((cv2.resize(np.moveaxis(A[:3], 0, 2)[..., ::-1], (N, N), interpolation=cv2.INTER_AREA) - 15) * 1.2, 0, 255).astype(np.uint8); f = lambda c: np.round((np.asarray(c.coords) * [1, -1] + [620, 960]) * 2).astype(np.int32)
        for w, p in out: cv2.polylines(im, [f(c) for c in (p.exterior, *p.interiors)], True, (0, 0, 255) if w[0] == "b" else (0, 160, 255), 1, cv2.LINE_AA)
        for c in cv2.findContours(wood.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0]: cv2.drawContours(im, [c], -1, (255, 180, 0), 1)
        for v in range(-600, 820, 50): cv2.putText(im, str(v), ((v + 620) * 2, 10), 0, .4, (0, 255, 255), 1); cv2.putText(im, str(v), ((v + 620) * 2, 1452), 0, .4, (0, 255, 255), 1)
        for v in range(-450, 960, 50): cv2.putText(im, str(v), (2, (960 - v) * 2), 0, .4, (0, 255, 255), 1); cv2.putText(im, str(v), (1442, (960 - v) * 2), 0, .4, (0, 255, 255), 1)
        cv2.imwrite(a.view, im, [cv2.IMWRITE_JPEG_QUALITY, 90])


if __name__ == "__main__": main()
