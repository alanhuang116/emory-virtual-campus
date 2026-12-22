"""Trees planted after the 2018 lidar flight: crowns in the October 2025 photo (crown_map.py) that no known tree explains.
Heights are estimated from the crown width: 2.4 m + 1.9 x crown radius, a little below the median of the free-standing campus trees of 2018 with the same width. Called by build_trees.py; writes data/geo/new_trees.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, rasterio.features as rf
from rasterio.transform import from_origin
from scipy import ndimage as ndi
from shapely.affinity import translate
from shapely.geometry import Polygon, LineString
from build_terrain import CORE, ROOT
from canopy import KX, KY, PX


def find(ph, x, y, h, r):
    """x, y, h, r: the trees already known, with their leaf-on radii."""
    import osm
    H, W = ph.L.shape; tr = from_origin(CORE[0], CORE[3], PX, PX); D = osm.load(); B = [b for b in json.load(open(os.path.join(ROOT, "data", "geo", "buildings.json"), encoding="utf8")) if b["core"]]; G = []
    for b in B: p = Polygon(b["footprint"]); ht = max(3, ((b["roof"] or {}).get("max") or b["ground"]["mean"] + 6) - b["ground"]["mean"]); G += [(translate(p, KX * ht * t, KY * ht * t), 1) for t in (0, .5, 1)]
    RW = dict(secondary=5.0, tertiary=3.5, residential=2.6, unclassified=2.4, service=1.4, living_street=1.6)
    G += [(q.buffer(1), 1) for _, t, q in osm.polygons(D, lambda t: t.get("leisure") in ("pitch", "track", "swimming_pool", "stadium") or t.get("natural") == "water")] + [(LineString(osm.coords(D, q)).buffer(RW[t["highway"]]), 1) for q, t in D["ways"].values() if t.get("highway") in RW and len(osm.coords(D, q)) > 1 and t.get("tunnel") is None]
    no = rf.rasterize(G, (H, W), transform=tr, fill=0) > 0; old = np.zeros((H, W), np.uint8); u, v = ph.px(x + KX * .8 * h, y + KY * .8 * h)
    for a, b, q, ht in zip(u, v, r, h): cv2.circle(old, (int(round(a)), int(round(b))), int((q + (3.2 if q > 5 else 1.8 if ht > 12 else .7)) / PX), 1, -1)
    P = ndi.gaussian_filter(ph.P, 1.2); free = (P > .6) & (old == 0); m = cv2.morphologyEx(free.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    full = cv2.blur((old > 0).astype(np.float32), (61, 61)); out = []; lab, n = ndi.label(m)
    for k, box in enumerate(ndi.find_objects(lab), 1):                     # fill each patch with crowns, the widest first
        c = np.pad((lab[box] == k).astype(np.uint8), 1); area = c.sum() * PX * PX; i0, j0 = box[0].start - 1, box[1].start - 1; first = cv2.distanceTransform(c, cv2.DIST_L2, 5).max() * PX
        if area < 3 or first < 1.7 and area > 5 * np.pi * first ** 2: continue  # too small, or a hedge
        for _ in range(14):
            d = cv2.distanceTransform(c, cv2.DIST_L2, 5); i, j = np.unravel_index(d.argmax(), d.shape); rad = min(float(d[i, j]) * PX * 1.1, 3.6)
            if rad < 1.15: break
            cv2.circle(c, (int(j), int(i)), max(int(.92 * rad / PX), 1), 0, -1); i, j = i + i0, j + j0; q = int(max(rad * .7, .6) / PX)
            if ph.P[max(i - q, 0):i + q + 1, max(j - q, 0):j + q + 1].mean() < .72 or full[i, j] > .72 or no[i, j]: continue
            px, py = CORE[0] + (j + .5) * PX, CORE[3] - (i + .5) * PX; ht = 2.4 + 1.9 * rad; out.append(dict(x=round(px - KX * .65 * ht, 1), y=round(py - KY * .65 * ht, 1), r=round(rad, 2), h=round(ht, 1)))
    json.dump(out, open(os.path.join(ROOT, "data", "geo", "new_trees.json"), "w")); print("new trees", len(out), "in", n, "patches"); return out
