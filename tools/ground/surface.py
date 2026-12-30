"""Write public/assets/world/surface.bin.gz (0.5 m surface classes over the core box, row 0 = north) and record it in world.json.

`classes[i]` is the SurfaceType of code i (what feet sound like, what may grow), `labels[i]` says more precisely what it is.
quick() works straight from the segmentation; final.py burns the finished vector layout.
"""
import gzip, json, os, pickle, sys
import numpy as np, shapely, cv2
from scipy import ndimage as ndi
from shapely.geometry import LineString, box
from shapely.ops import unary_union
from gcommon import *
import osm
CODES = [("lawn", "grass"), ("concrete walk", "concrete"), ("brick paving", "brick"), ("street or parking asphalt", "asphalt"), ("planted bed, mulch", "mulch"), ("woodland floor, leaf litter", "dirt"), ("gravel or railway ballast", "gravel"),
         ("stone paving", "stone"), ("wooden deck", "wood"), ("artificial turf", "turf"), ("running track", "track"), ("open water", "water"), ("metal deck or grate", "metal"), ("private garden", "grass"), ("golf turf", "grass"),
         ("sports grass", "grass"), ("clay infield or bare clay", "dirt"), ("sand", "gravel"), ("sports court", "asphalt"), ("kerb and gutter", "concrete"), ("rough meadow", "grass"), ("creek bed", "gravel")]
CODE = {n: i for i, (n, _) in enumerate(CODES)}


def write(a):
    a = a.astype(np.uint8); assert a.shape == (2880, 2880); b = gzip.compress(a.tobytes(), 9, mtime=0); open(os.path.join(STAGE, "world", "surface.bin.gz"), "wb").write(b); record("surface", dict(file="world/surface.bin.gz", cols=2880, rows=2880, x0=-620, y1=960, res=.5, classes=[c for _, c in CODES], labels=[n for n, _ in CODES])); n = np.bincount(a.ravel(), minlength=len(CODES)) / a.size; print("surface.bin.gz", len(b) // 1000, "kB", {CODES[i][0]: round(float(n[i]) * 100, 2) for i in np.argsort(-n) if n[i] > 0})


def woodland(d, thickets=True):
    """Where the ground lies under closed forest: OSM woods plus lidar trees flagged as forest, as smooth 0.5 m mask, and the thickets of data/geo/thickets.json (tools/geo/thickets.py), where nobody mows either."""
    N = json.load(open(os.path.join(WORLD, "world.json")))["trees"]["count"]; b = np.frombuffer(gzip.decompress(open(os.path.join(WORLD, "trees.bin.gz"), "rb").read()), np.uint8); f = np.frombuffer(b[:20 * N].tobytes(), np.float32).reshape(5, N); st = b[21 * N:22 * N]
    x, z, _, h, r = f; m = (st == 0) & (np.abs(x - 100) < 730) & (np.abs(-z - 240) < 730); c = shapely.buffer(shapely.points(x[m], -z[m]), r[m] + 1.0); a = fill_poly(list(c), .5) > 0
    osmw = fill_poly([p for _, t, p in osm.polygons(d, lambda t: t.get("natural") == "wood" or t.get("landuse") == "forest")], .5) > 0
    w = ndi.gaussian_filter((a | osmw).astype(np.float32), 5) > .5; l, n = ndi.label(w); size = np.bincount(l.ravel()); size[0] = 0; w = (size > 7000)[l]  # groves under 1750 m2 are lawn with trees
    f = os.path.join(ROOT, "data", "geo", "thickets.json"); q = json.load(open(f, encoding="utf8"))["areas"] if thickets and os.path.exists(f) else []
    import wishes; return w | (fill_poly([g for m, g, _ in wishes.orders(wishes.terrain()) if m == "wild"] + [shapely.Polygon(a["ring"], a["holes"]).buffer(0) for a in q], .5) > 0)


def quick():
    d = osm.load(); S = np.load(os.path.join(WORK, "seg.npy")); l = cv2.resize(S, (2880, 2880), interpolation=cv2.INTER_AREA).argmax(2); out = np.full((2880, 2880), CODE["lawn"], np.uint8); red = np.load(os.path.join(WORK, "red.npy"))
    P = lambda f: fill_poly([p for _, t, p in osm.polygons(d, f)], .5) > 0
    res = P(lambda t: t.get("landuse") == "residential"); wood = woodland(d); L = lidar(); q = L["cls"] == 3; X = L["xyz"][q]; z = dem(); h = X[:, 2] - BASE - bilinear(z, X[:, 0], X[:, 1], .5); q = (h > .35) & (h < 2.2)
    shrub = np.bincount(np.clip(((Y1 - X[q, 1]) * 2).astype(int), 0, 2879) * 2880 + np.clip(((X[q, 0] - X0) * 2).astype(int), 0, 2879), minlength=2880 ** 2).reshape(2880, 2880).astype(np.float32); shrub = ndi.gaussian_filter(shrub, 2) > .25
    out[shrub] = CODE["planted bed, mulch"]; out[res] = CODE["private garden"]; out[P(lambda t: t.get("leisure") == "golf_course")] = CODE["golf turf"]; out[wood] = CODE["woodland floor, leaf litter"]
    v = np.isfinite(red); num = ndi.gaussian_filter(np.where(v, np.clip(red, -.15, .2), 0), 6); den = ndi.gaussian_filter(v.astype(np.float32), 6); rs = cv2.resize(np.where(den > .03, num / np.maximum(den, 1e-3), 0).astype(np.float32), (2880, 2880), interpolation=cv2.INTER_AREA)
    W = pickle.load(open(os.path.join(WORK, "ways_smooth.pkl"), "rb")); from ribbon import ribbon
    br = fill_poly([ribbon(r["line"], r["wid"] + 1.5) for r in W if r["tags"].get("surface") in ("paving_stones", "bricks", "brick") and r["tags"].get("footway") != "crossing"], .5) > 0
    hard = l == 1; out[hard] = CODE["concrete walk"]; out[hard & ((rs > .035) | br)] = CODE["brick paving"]; out[l == 0] = CODE["street or parking asphalt"]
    rail = unary_union([LineString(osm.coords(d, r)).buffer(3.2) for r, t in d["ways"].values() if t.get("railway") == "rail" and len(osm.coords(d, r)) > 1]); out[fill_poly([rail], .5) > 0] = CODE["gravel or railway ballast"]
    out[P(lambda t: t.get("leisure") == "track")] = CODE["running track"]; out[P(lambda t: t.get("leisure") == "pitch" and t.get("sport") not in ("tennis",))] = CODE["sports grass"]; out[P(lambda t: t.get("sport") == "tennis")] = CODE["sports court"]
    pit = P(lambda t: t.get("sport") in ("baseball", "softball")); im = photo().astype(np.float32); c = cv2.resize(((im[0] - im[2]) > 62).astype(np.float32), (2880, 2880), interpolation=cv2.INTER_AREA) > .5; out[pit & c] = CODE["clay infield or bare clay"]; out[P(lambda t: t.get("golf") == "bunker")] = CODE["sand"]
    out[P(lambda t: t.get("natural") == "water" or t.get("leisure") == "swimming_pool" or t.get("amenity") == "fountain")] = CODE["open water"]; write(out); return out


if __name__ == "__main__": quick()
