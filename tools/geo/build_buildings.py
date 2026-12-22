"""Building footprints (OpenStreetMap) with measured ground and roof heights (USGS lidar 2018), plus roofs that only the lidar knows.
Heights are world Y (metres above BASE_ELEV). Also writes a 0.5 m roof-height raster for the building tools."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.strtree import STRtree
from shapely import contains_xy
import osm
from build_terrain import CORE, OUTER, BASE, ROOT, GEO
KEEP = ("name", "building", "building:levels", "building:part", "roof:shape", "roof:material", "building:material", "height", "amenity", "parking", "addr:housenumber", "addr:street", "start_date", "layer", "wikidata", "old_name", "alt_name", "operator")


def raster(xyz, bx, res):
    x0, y0, x1, y1 = bx; w = round((x1 - x0) / res); h = round((y1 - y0) / res)
    c = ((xyz[:, 0] - x0) / res).astype(int); r = ((y1 - xyz[:, 1]) / res).astype(int); m = (c >= 0) & (c < w) & (r >= 0) & (r < h)
    z = np.full(w * h, -np.inf); np.maximum.at(z, r[m] * w + c[m], xyz[m, 2]); z = z.reshape(h, w); return np.where(np.isfinite(z), z, np.nan)


def prune(B):
    """Lidar-only outlines include tree clumps, vehicles and demolished sheds. Keep only what is flat like a roof and not leafy in the 2025 photo."""
    import rasterio, rasterio.features as rf
    from rasterio.transform import from_origin
    d = np.load(os.path.join(GEO, "lidar_core.npz")); P = d["xyz"][d["cls"] == 6]; P = P[np.argsort(P[:, 0])]
    with rasterio.open(os.path.join(GEO, "naip_reg.tif")) as f: im = f.read().astype(np.float32)
    keep = []; dropped = 0
    for b in B:
        if b["source"] != "lidar" or not b["core"]: keep.append(b); continue
        p = Polygon(b["footprint"]); x0, y0, x1, y1 = p.bounds; c0, c1 = int((x0 + 620) / .3), int((x1 + 620) / .3) + 1; r0, r1 = int((960 - y1) / .3), int((960 - y0) / .3) + 1; sub = im[:, max(r0, 0):r1, max(c0, 0):c1]
        i, j = np.searchsorted(P[:, 0], [x0, x1]); q = P[i:j]; q = q[(q[:, 1] > y0) & (q[:, 1] < y1)]; q = q[contains_xy(p, q[:, 0], q[:, 1])]
        if len(q) < 12 or sub.size == 0: dropped += 1; continue
        m = rf.geometry_mask([p], sub.shape[1:], from_origin(max(x0, -620), min(y1, 960), .3, .3), invert=True); L = sub[:3].sum(0); ok = m & (L > 230); leaf = float(((sub[3] / np.maximum(sub[1], 1)) > 1.08)[ok].mean()) if ok.sum() > 20 else .5
        nn = cKDTree(q[:, :2]).query(q[:: max(1, len(q) // 600), :2], k=min(8, len(q)))[1]; w = q[nn] - q[nn].mean(1, keepdims=True); sv = np.linalg.svd(w, compute_uv=False)[:, 2]; flat = float((sv < .28).mean()); b["leafy"], b["flat"] = round(leaf, 2), round(flat, 2)
        if flat < .7 or (leaf > .55 and flat < .93): dropped += 1; continue
        keep.append(b)
    print("lidar-only outlines dropped", dropped, "kept", sum(b["source"] == "lidar" and b["core"] for b in keep)); return keep


def main():
    if "--prune-only" in sys.argv:
        f = os.path.join(ROOT, "data", "geo", "buildings.json"); B = prune(json.load(open(f, encoding="utf8"))); json.dump(B, open(f, "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":")); return
    t0 = time.time(); d = osm.load(); core = np.load(os.path.join(GEO, "lidar_core.npz")); outer = np.load(os.path.join(GEO, "lidar_outer.npz"))
    dem = np.load(os.path.join(GEO, "dem_half.npz"))["z"]; tj = json.load(open(os.path.join(GEO, "terrain.json")))["outer"]
    cx, cc = core["xyz"], core["cls"]; ox, oc = outer["xyz"], outer["cls"]
    out = ~((ox[:, 0] > CORE[0]) & (ox[:, 0] < CORE[2]) & (ox[:, 1] > CORE[1]) & (ox[:, 1] < CORE[3]))
    P = np.concatenate([cx, ox[out]]); C = np.concatenate([cc, oc[out]])
    roof = P[C == 6]; other = P[(C == 1) | (C == 6) | (C == 17)]; gnd = P[C == 2]
    rz = raster(cx[cc == 6], CORE, .5); np.savez(os.path.join(GEO, "roof_half.npz"), z=(rz - BASE).astype(np.float32), box=CORE, res=.5)
    ro = np.argsort(roof[:, 0]); roof = roof[ro]; og = np.argsort(other[:, 0]); other = other[og]; gg = np.argsort(gnd[:, 0]); gnd = gnd[gg]

    def inside(pts, poly):
        a, b, c, e = poly.bounds; i, j = np.searchsorted(pts[:, 0], [a, c]); q = pts[i:j]; q = q[(q[:, 1] >= b) & (q[:, 1] <= e)]
        return q[contains_xy(poly, q[:, 0], q[:, 1])] if len(q) else q

    def ground(poly):
        ring = poly.exterior; L = ring.length; s = np.linspace(0, L, max(8, int(L / 1.5)), endpoint=False); p = np.array([ring.interpolate(v).coords[0] for v in s]); ctr = np.array(poly.centroid.coords[0])
        q = p + (p - ctr) / np.maximum(np.linalg.norm(p - ctr, axis=1, keepdims=True), 1) * 1.0
        if (q[:, 0] > CORE[0]).all() and (q[:, 0] < CORE[2]).all() and (q[:, 1] > CORE[1]).all() and (q[:, 1] < CORE[3]).all():
            z = ndi.map_coordinates(dem, [(CORE[3] - q[:, 1]) / .5, (q[:, 0] - CORE[0]) / .5], order=1, mode="nearest")
        else:
            g = inside(gnd, poly.buffer(4)); z = g[:, 2] if len(g) > 2 else np.array([np.nan])
        return z - BASE

    def stats(poly):
        core_p = poly.buffer(-.4); core_p = poly if core_p.is_empty else core_p; r = inside(roof, core_p); cover = len(r) / max(core_p.area, 1)
        res = dict(points=int(len(r)))
        if len(r) >= 6:
            z = r[:, 2] - BASE; k = min(9, len(r)); nn = cKDTree(r[:, :2]).query(r[:: max(1, len(r) // 1500), :2], k=k)[1]; q = r[nn]; q = q - q.mean(1, keepdims=True)
            _, s, vt = np.linalg.svd(q, full_matrices=False); n = vt[:, 2]; tilt = np.degrees(np.arccos(np.clip(np.abs(n[:, 2]), 0, 1))); flat = s[:, 2] < .35 * k ** .5
            pc = np.percentile(z, [10, 50, 90, 99]); res.update(p10=round(float(pc[0]), 2), p50=round(float(pc[1]), 2), p90=round(float(pc[2]), 2), max=round(float(pc[3]), 2), pitched=round(float(((tilt > 12) & (tilt < 60) & flat).mean()), 2))
            if ((tilt > 12) & (tilt < 60) & flat).sum() > 5: res["pitchDeg"] = round(float(np.median(tilt[(tilt > 12) & (tilt < 60) & flat])), 1)
        return res, cover

    B = []; used = []
    polys = list(osm.polygons(d, lambda t: t.get("building", "no") != "no" or "building:part" in t))
    inrel = {f"way/{r}" for _, (mem, t) in d["rels"].items() if t.get("building") for ty, r, role in mem}
    for i, t, p in polys:
        if i in inrel and i.startswith("way") and "building" not in t: continue
        for k, q in enumerate(p.geoms if isinstance(p, MultiPolygon) else [p]):
            if q.area < 6: continue
            g = ground(q)
            if not np.isfinite(g).any(): continue
            st, cov = stats(q); inc = box(*CORE).intersects(q)
            B.append(dict(id=i + (f"#{k}" if k else ""), name=t.get("name"), kind=t.get("building") or "part", core=bool(inc), footprint=[[round(a, 2), round(b, 2)] for a, b in q.exterior.coords[:-1]], holes=[[[round(a, 2), round(b, 2)] for a, b in h.coords[:-1]] for h in q.interiors],
                          area=round(q.area, 1), ground=dict(min=round(float(np.nanmin(g)), 2), mean=round(float(np.nanmean(g)), 2), max=round(float(np.nanmax(g)), 2)), roof=st, lidarCover=round(cov, 2), source="osm", tags={k2: t[k2] for k2 in KEEP if k2 in t})); used.append(q)
    print("osm buildings", len(B), "in core", sum(b["core"] for b in B), round(time.time() - t0, 1), "s")
    # roofs without a footprint
    import rasterio.features as rf
    from rasterio.transform import from_origin
    res = 1.0; w = OUTER[2] - OUTER[0]; h = OUTER[3] - OUTER[1]; m = np.zeros((h, w), np.uint8); m[(OUTER[3] - roof[:, 1]).astype(int).clip(0, h - 1), (roof[:, 0] - OUTER[0]).astype(int).clip(0, w - 1)] = 1
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); tr = from_origin(OUTER[0], OUTER[3], res, res)
    ub = rf.rasterize([(u.buffer(1.5), 1) for u in used], (h, w), transform=tr, fill=0); m[ub > 0] = 0; m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); n0 = len(B)
    for g, v in rf.shapes(m, m > 0, 4, tr):
        q = Polygon(g["coordinates"][0])
        if q.area < 40: continue
        rc = np.array(cv2.minAreaRect(np.array(q.exterior.coords, np.float32))[1]); rect = cv2.boxPoints(cv2.minAreaRect(np.array(q.exterior.coords, np.float32))); rp = Polygon(rect); fill = q.area / max(rp.area, 1)
        s = rp if fill > .72 else q.simplify(1.6)
        if s.is_empty or not s.is_valid or s.area < 40 or min(rc) < 4: continue
        gr = ground(s); st, cov = stats(s)
        if not np.isfinite(gr).any() or "p90" not in st or st["p90"] - np.nanmean(gr) < 2.2 or cov < .25: continue
        B.append(dict(id=f"lidar/{len(B)}", name=None, kind="yes", core=bool(box(*CORE).intersects(s)), footprint=[[round(a, 2), round(b, 2)] for a, b in s.exterior.coords[:-1]], holes=[], area=round(s.area, 1), ground=dict(min=round(float(np.nanmin(gr)), 2), mean=round(float(np.nanmean(gr)), 2), max=round(float(np.nanmax(gr)), 2)), roof=st, lidarCover=round(cov, 2), source="lidar", tags={}))
    print("lidar-only", len(B) - n0, "in core", sum(b["core"] for b in B[n0:]))
    B = prune(B); json.dump(B, open(os.path.join(ROOT, "data", "geo", "buildings.json"), "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
    c = [b for b in B if b["core"]]; print("no lidar roof in core:", [(b["id"], b["name"], b["area"]) for b in c if b["roof"]["points"] < 6 or b["lidarCover"] < (.8 if b["area"] > 300 else .2)][:60]); print(round(time.time() - t0, 1), "s", os.path.getsize(os.path.join(ROOT, "data", "geo", "buildings.json")) / 1e6, "MB")


if __name__ == "__main__": main()
