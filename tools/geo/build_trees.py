"""Every tree from the 2018 lidar: canopy height model -> local maxima -> watershed crowns. The October 2025 photo, looked at where each
tree leans to (canopy.py), drops what has been felled, widens the winter crowns to their size in leaf and adds what was planted since (core: canopy.py, crown_map.py,
new_trees.py; scenery ring: outer_trees.py).
The evergreen value is only a weak ranking from colour and slenderness, not a survey."""
import gzip, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import rasterio, rasterio.features as rf
from rasterio.transform import from_origin
from shapely.geometry import shape, Polygon
from build_terrain import CORE, OUTER, BASE, ROOT, GEO, OUT


def peaks(chm, res, minh):
    s = ndi.gaussian_filter(chm, .55 / res); best = np.zeros_like(s, bool); done = s < minh
    rad = np.clip(1.25 + .0045 * s ** 2 + .035 * s, 1.4, 5.0)   # half the expected crown width at this height
    for r in np.arange(1.4, 5.2, .4):
        k = int(np.ceil(r / res)); yy, xx = np.mgrid[-k:k + 1, -k:k + 1]; fp = (xx ** 2 + yy ** 2) * res * res <= r * r
        lay = (np.abs(rad - r) <= .2001) & ~done; best |= lay & (s >= ndi.maximum_filter(s, footprint=fp) - 1e-6)
    lab, n = ndi.label(best); c = np.array(ndi.center_of_mass(best, lab, range(1, n + 1))).reshape(-1, 2); return s, c


def detect(P, C, R, box, res, dem_at, minh):
    x0, y0, x1, y1 = box; w = round((x1 - x0) / res); h = round((y1 - y0) / res)
    hag = P[:, 2] - dem_at(P[:, 0], P[:, 1]); col = ((P[:, 0] - x0) / res).astype(int).clip(0, w - 1); row = ((y1 - P[:, 1]) / res).astype(int).clip(0, h - 1); k = row * w + col
    veg = (C >= 3) & (C <= 5) & (hag > .5) & (hag < 55); chm = np.zeros(w * h, np.float32); np.maximum.at(chm, k[veg], hag[veg]); chm = chm.reshape(h, w)
    med = ndi.median_filter(chm, 5); chm = np.where((chm < med * .6), med, chm)
    s, c = peaks(chm, res, minh); ri = np.rint(c).astype(int); mk = np.zeros((h, w), np.int32); mk[ri[:, 0], ri[:, 1]] = np.arange(1, len(c) + 1); top = s[ri[:, 0], ri[:, 1]]
    lab = watershed(-s, mk, mask=s > np.maximum(1.8, 0)); pk = np.concatenate([[1e9], top])[lab]; lab[s < .38 * pk] = 0
    ids = np.arange(1, len(c) + 1); area = np.bincount(lab.ravel(), minlength=len(c) + 1)[1:] * res * res
    L = lab.ravel()[k]; hi = np.bincount(L[veg & (hag > 2)], minlength=len(c) + 1)[1:]; g = np.bincount(L[C == 2], minlength=len(c) + 1)[1:]
    pt = np.concatenate([[1e9], top])[L]; deep = np.bincount(L[veg & (hag > 2) & (hag < .55 * pt)], minlength=len(c) + 1)[1:]
    # crown base: the height below which only 8 % of the crown's echoes lie (shrubs under 1.2 m do not count)
    v = np.flatnonzero(veg & (L > 0) & (hag > 1.2)); o = v[np.lexsort((hag[v], L[v]))]; cn = np.bincount(L[o], minlength=len(c) + 1)[1:]; st = np.r_[0, np.cumsum(cn)[:-1]]; base = np.where(cn > 4, hag[o[np.minimum(st + (cn * .08).astype(int), max(len(o) - 1, 0))]], np.nan)
    hmax = ndi.maximum(chm, lab, ids); x = x0 + (c[:, 1] + .5) * res; y = y1 - (c[:, 0] + .5) * res
    return dict(x=x, y=y, h=np.maximum(top, np.where(np.isfinite(hmax), hmax, 0) * .97), r=np.sqrt(np.maximum(area, 1) / np.pi), hi=hi, g=g, deep=deep, lab=lab, area=area, chm=chm, b=np.where(np.isfinite(base), base, .3 * top))


def relabel(P, C, multi, hag, B, box):
    """The survey calls some groves 'building' or leaves them unlabelled. Outside every known building, points that are spread over
    several metres of height and mostly come from pulses with more than one echo are trees. Returns the corrected classes."""
    w, h = box[2] - box[0], box[3] - box[1]; nob = rf.rasterize([(Polygon(b["footprint"]).buffer(2), 1) for b in B], (h, w), transform=from_origin(box[0], box[3], 1, 1), fill=0) > 0
    c = (P[:, 0] - box[0]).astype(int).clip(0, w - 1); r = (box[3] - P[:, 1]).astype(int).clip(0, h - 1); m = ((C == 6) | (C == 1)) & (hag > 1.5) & (hag < 50) & ~nob[r, c]; k = r[m] * w + c[m]; z = hag[m].astype(np.float64)
    f = lambda v=None: ndi.uniform_filter(np.bincount(k, v, w * h).reshape(h, w).astype(np.float64), 5); n = f() + 1e-9; sd = np.sqrt(np.maximum(f(z * z) / n - (f(z) / n) ** 2, 0)); mr = f(multi[m].astype(np.float64)) / n
    tree = ndi.binary_opening(ndi.uniform_filter(((sd > 1.2) & (mr > .45) & (n > .1)).astype(np.float32), 5) > .5, iterations=2); out = C.copy(); i = np.flatnonzero(m)[tree.ravel()[k]]; out[i] = 5; print("points mislabelled as building or unassigned, now trees:", len(i), "on", int(tree.sum()), "m2"); return out


def main():
    t0 = time.time(); B = json.load(open(os.path.join(ROOT, "data", "geo", "buildings.json"), encoding="utf8"))
    d = np.load(os.path.join(GEO, "lidar_core.npz")); dem = np.load(os.path.join(GEO, "dem_half.npz"))["z"]
    da = lambda x, y: ndi.map_coordinates(dem, [(CORE[3] - y) / .5, (x - CORE[0]) / .5], order=1, mode="nearest")
    P0 = d["xyz"]; cls0 = relabel(P0, d["cls"], d["nr"] > 1, P0[:, 2] - da(P0[:, 0], P0[:, 1]), [b for b in B if b["core"]], CORE)
    T = detect(P0, cls0, d["rn"], CORE, .5, da, 2.6); print("core peaks", len(T["x"]), round(time.time() - t0, 1), "s")
    pen = T["g"] / np.maximum(T["g"] + T["hi"], 1); deep = T["deep"] / np.maximum(T["hi"], 1)
    import canopy, new_trees
    ph = canopy.Photo(); lab = T["lab"]; sh0 = lab.shape; roof = np.load(os.path.join(GEO, "roof_half.npz"))["z"]; surf = np.maximum(np.where(lab > 0, T["chm"], 0), np.where(np.isfinite(roof), roof + BASE - dem[:sh0[0], :sh0[1]], 0)).astype(np.float32).clip(0, 60)
    # look at the sunlit pixels of each crown, where the camera could see it
    small, vis = ph.upright(surf); lum = small[0] + small[1] + small[2]; lab = np.where(vis, lab, 0)
    n = len(T["x"]); order = np.lexsort((-lum.ravel(), lab.ravel())); ll = lab.ravel()[order]; first = np.searchsorted(ll, np.arange(1, n + 1)); cnt = np.bincount(ll, minlength=n + 1)[1:]
    take = np.maximum(cnt * .4, 1).astype(int); cs = [np.concatenate([[0], np.cumsum(b.ravel()[order], dtype=np.float64)]) for b in small]
    Rm, Gm, Bm, Nm = ((c[np.minimum(first + take, len(ll))] - c[first]) / take for c in cs); nirg = Nm / np.maximum(Gm, 1); Lm = Rm + Gm + Bm; nv = nirg
    # felled: no crown where the crown should appear, but sunlit paving, roof or lawn
    q = np.random.default_rng(3).uniform(size=(2, 40)); a, d1 = q[0] * 2 * np.pi, .8 * np.sqrt(q[1]); X = T["x"][:, None] + T["r"][:, None] * d1 * np.cos(a) + canopy.KX * .85 * T["h"][:, None]; Y = T["y"][:, None] + T["r"][:, None] * d1 * np.sin(a) + canopy.KY * .85 * T["h"][:, None]
    sc_, sl, sn, sg = (ph.at(m, X, Y).mean(1) for m in (ph.crown, ph.L < 150, (ph.L > 200) & (ph.nirg < 1.04), ph.lawn > .4)); seen = np.bincount(lab.ravel(), minlength=n + 1)[1:] > .35 * np.maximum(np.bincount(T["lab"].ravel(), minlength=n + 1)[1:], 1)
    gone = seen & (sc_ < .16) & (sn + sg > .5)                            # a first guess, good enough to teach the crown map
    import crown_map
    ph.P = crown_map.crown_map(ph, T["x"], T["y"], T["h"], T["r"], gone); np.save(os.path.join(GEO, "crown_p.npy"), ph.P.astype(np.float16)); ph.crown = (ph.P > .5).astype(np.uint8); mp = ph.at(ph.P, X, Y).mean(1)
    shade = ph.at(ph.L, X, Y).mean(1) < 245; ir = ph.at(ph.nirg, X, Y).mean(1)  # in shadow the map is unsure: believe the lidar unless paving is seen (dark in infrared)
    gone = seen & np.where(shade, (mp < .12) & (ir < .72), mp < .22); print("in shadow:", int((seen & shade).sum()), "of them felled:", int((gone & shade).sum())); print("felled since 2018:", int(gone.sum()), "hidden from the camera:", int((~seen).sum()), round(time.time() - t0, 1), "s")
    # weak species signal, only good for ranking: pines look darker, bluer and slimmer than the hardwoods in October
    z = lambda v: np.clip((v - np.median(v)) / (np.percentile(v, 84) - np.percentile(v, 16) + 1e-6) * 2, -3, 3)
    sc = .9 * z(Bm / np.maximum(Gm, 1)) - .8 * z(Nm) + .7 * z(T["h"] / np.maximum(T["r"], 1)) - .3 * z(Rm / np.maximum(Gm, 1)); ever = 1 / (1 + np.exp(-(sc - np.percentile(sc, 74)) * 1.3))
    tr = from_origin(CORE[0], CORE[3], .5, .5); sh = T["lab"].shape; bp = [(Polygon(b["footprint"]), b) for b in B if b["core"]]
    inb = rf.rasterize([(p.buffer(-1.2), 1) for p, _ in bp if not p.buffer(-1.2).is_empty], sh, transform=tr, fill=0) > 0; near = ndi.distance_transform_edt(~(rf.rasterize([(p, 1) for p, _ in bp], sh, transform=tr, fill=0) > 0)) * .5
    rr = ((CORE[3] - T["y"]) / .5).astype(int).clip(0, sh[0] - 1); cc = ((T["x"] - CORE[0]) / .5).astype(int).clip(0, sh[1] - 1)
    onroof = (rf.rasterize([(p.buffer(.3), 1) for p, _ in bp], sh, transform=tr, fill=0) > 0)[rr, cc] & (T["r"] < 2.2)
    fake = seen & (near[rr, cc] < 3) & (mp < .3) & (T["r"] < 3); print("scaffolding, facades and the like taken for trees:", int((fake & ~gone & ~onroof & ~inb[rr, cc]).sum()))
    ok = ~gone & ~onroof & ~fake & ~inb[rr, cc] & (T["area"] > 2.2) & (T["hi"] >= 3); print("gone since 2018:", int(gone.sum()), "inside buildings:", int((inb[rr, cc]).sum()), "kept", int(ok.sum()))
    np.savez(os.path.join(GEO, "tree_debug.npz"), x=T["x"], y=T["y"], h=T["h"], r=T["r"], nirg=nirg, lum=Lm, pen=pen, deep=deep, ever=ever, ok=ok, gone=gone)
    cover = ndi.uniform_filter((T["lab"] > 0).astype(np.float32), 61)[rr, cc]; sett = np.where(cover > .72, 0, 1); sett = np.where(near[rr, cc] < 6, 3, sett)
    core = dict(x=T["x"][ok], y=T["y"][ok], h=T["h"][ok], r=T["r"][ok], e=ever[ok], s=sett[ok], b=T["b"][ok]); core["gy"] = da(core["x"], core["y"]) - BASE
    wide, saw = canopy.grow(ph, core["x"], core["y"], core["h"], core["r"]); cls = np.digitize(core["h"], [6, 10, 15, 20, 26]); med = np.array([np.median((wide / core["r"])[saw & (cls == k)]) for k in range(6)]); core["r"] = np.where(saw, wide, core["r"] * med[cls]); print("crowns in leaf / in winter by height class:", med.round(2))
    q = new_trees.find(ph, core["x"], core["y"], core["h"], core["r"]); a = {k: np.array([t[k] for t in q], float) for k in "xyhr"}; a["e"] = np.full(len(q), .25); a["b"] = np.clip(.3 * a["h"], 1.5, 2.4); a["s"] = np.where(near[((CORE[3] - a["y"]) / .5).astype(int).clip(0, sh[0] - 1), ((a["x"] - CORE[0]) / .5).astype(int).clip(0, sh[1] - 1)] < 6, 3, 1); a["gy"] = da(a["x"], a["y"]) - BASE; core = {k: np.concatenate([core[k], a[k]]) for k in core}; print("planted since:", len(q))
    # the lidar gives crown tops, not trunks: a trunk never stands on a street, a walk or inside a wall, so move it to the nearest free spot
    import osm
    from shapely.geometry import LineString
    D = osm.load(); RW = dict(secondary=6.4, tertiary=4.8, residential=3.7, unclassified=3.4, service=2.6, living_street=2.8, pedestrian=2.2, footway=1.25, path=.9, cycleway=1.6, steps=1.5); G = []
    for r, t in D["ways"].values():
        h = t.get("highway"); q = osm.coords(D, r)
        if h in RW and len(q) > 1 and t.get("tunnel") is None and t.get("bridge") is None: G.append((LineString(q).buffer(RW[h]), 1))
    G += [(q, 1) for _, t, q in osm.polygons(D, lambda t: t.get("leisure") in ("pitch", "track", "swimming_pool") or t.get("natural") == "water" or t.get("amenity") == "parking" and t.get("parking") == "surface")]
    street = rf.rasterize(G, sh, transform=tr, fill=0) > 0; block = street | (rf.rasterize([(p.buffer(.5), 1) for p, _ in bp], sh, transform=tr, fill=0) > 0)
    dist, ix = ndi.distance_transform_edt(block, return_indices=True); R0 = ((CORE[3] - core["y"]) / .5).astype(int).clip(0, sh[0] - 1); C0 = ((core["x"] - CORE[0]) / .5).astype(int).clip(0, sh[1] - 1); on = block[R0, C0]; far = dist[R0, C0] * .5
    drop = on & ((far > np.where(core["h"] > 11, 5.0, 2.2)) | ((core["h"] < 5) & (far > 1.2))); mv = on & ~drop; core["x"] = np.where(mv, CORE[0] + (ix[1][R0, C0] + .5) * .5, core["x"]); core["y"] = np.where(mv, CORE[3] - (ix[0][R0, C0] + .5) * .5, core["y"]); print("trunks moved off paving or walls:", int(mv.sum()), "dropped:", int(drop.sum())); core = {k: v[~drop] for k, v in core.items()}; core["gy"] = da(core["x"], core["y"]) - BASE
    nav = json.load(open(os.path.join(OUT, "nav.json"))); N = np.array(nav["nodes"]); seg = np.array([[*N[e[0]], *N[e[1]]] for e in nav["edges"]]); pts = np.concatenate([seg[:, :2] + (seg[:, 2:] - seg[:, :2]) * t for t in np.linspace(0, 1, 9)])
    from scipy.spatial import cKDTree
    dd = cKDTree(pts).query(np.c_[core["x"], -core["y"]])[0]; core["s"] = np.where((core["s"] == 1) & (dd < 4.5), 2, core["s"])
    # outer ring
    o = np.load(os.path.join(GEO, "lidar_outer.npz")); P = o["xyz"]; C = o["cls"]; g = C == 2; r8 = 4.0; W = int((OUTER[2] - OUTER[0]) / r8) + 1; H = int((OUTER[3] - OUTER[1]) / r8) + 1
    from build_terrain import grid
    z4, _ = grid(P[g].astype(np.float64), OUTER, 4.0, 1); z4 = ndi.gaussian_filter(z4, .6); do = lambda x, y: ndi.map_coordinates(z4, [(OUTER[3] - y) / 4, (x - OUTER[0]) / 4], order=1, mode="nearest")
    print("outer arrays", o.files); C = relabel(P, C, (o["nr"] if "nr" in o.files else o["rn"]) > 1, P[:, 2] - do(P[:, 0], P[:, 1]), B, OUTER)
    U = detect(P, C, o["rn"], OUTER, 1.0, do, 5.0); keep = ~((U["x"] > CORE[0]) & (U["x"] < CORE[2]) & (U["y"] > CORE[1]) & (U["y"] < CORE[3])) & (U["area"] > 6); pu = U["g"] / np.maximum(U["g"] + U["hi"], 1)
    import outer_trees
    ring = dict(x=U["x"][keep], y=U["y"][keep], h=U["h"][keep], r=U["r"][keep] * med[np.digitize(U["h"][keep], [6, 10, 15, 20, 26])]); ring, _, _ = outer_trees.refine(ring, lambda x, y: (x > CORE[0]) & (x < CORE[2]) & (y > CORE[1]) & (y < CORE[3]))
    k = (ring["x"] > OUTER[0]) & (ring["x"] < OUTER[2]) & (ring["y"] > OUTER[1]) & (ring["y"] < OUTER[3]); ring = {a: v[k] for a, v in ring.items()}; ring["e"] = np.full(len(ring["x"]), .3); ring["s"] = np.full(len(ring["x"]), 4); ring["b"] = .35 * ring["h"]; ring["gy"] = do(ring["x"], ring["y"]) - BASE
    A = {k: np.concatenate([core[k], ring[k]]) for k in core}; n = len(A["x"])
    raw = b"".join(np.asarray(v, "<f4").tobytes() for v in (np.round(A["x"], 2), np.round(-A["y"], 2), np.round(A["gy"], 2), np.round(A["h"], 2), np.round(A["r"], 2))) + np.rint(A["e"] * 255).astype(np.uint8).tobytes() + A["s"].astype(np.uint8).tobytes() + np.rint(np.clip(A["b"] / A["h"], 0, 1) * 255).astype(np.uint8).tobytes()
    b = gzip.compress(raw, 9, mtime=0); open(os.path.join(OUT, "trees.bin.gz"), "wb").write(b)
    wj = os.path.join(OUT, "world.json"); info = json.load(open(wj)); info["trees"] = dict(file="world/trees.bin.gz", count=n, core=int(len(core["x"]))); json.dump(info, open(wj, "w"), indent=1); print("crown base by setting (m, median; share of height):", [(k, round(float(np.median(core["b"][core["s"] == k])), 1), round(float(np.median((core["b"] / core["h"])[core["s"] == k])), 2)) for k in range(4)]); print("trees", n, "core", len(core["x"]), "ring", len(ring["x"]), "MB", round(len(b) / 1e6, 2), round(time.time() - t0, 1), "s")
    for a, c2 in (("core", core), ("ring", ring)): print(a, "height pct", np.round(np.percentile(c2["h"], [5, 25, 50, 75, 95, 99]), 1), "crown r pct", np.round(np.percentile(c2["r"], [5, 50, 95]), 1), "evergreen>0.5", round(float((c2["e"] > .5).mean()), 2), "setting", np.bincount(c2["s"].astype(int)))


if __name__ == "__main__": main()
