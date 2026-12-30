"""Shared paths and loaders for the ground pipeline. Frame: campus metres (x east, y north), see tools/geo/common.py."""
import json, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GEO = os.path.join(ROOT, ".cache", "geo"); WORK = os.environ.get("GROUND_WORK") or os.path.join(ROOT, ".cache", "ground"); WORLD = os.path.join(ROOT, "public", "assets", "world"); SHIP = os.path.join(ROOT, "public", "assets", "ground")
STAGE = os.path.join(WORK, "stage"); OUT = os.path.join(STAGE, "ground")  # finished files wait here until publish.py puts all of them in place at once; GROUND_WORK = a copy of the folder, to try something while others read the real one
for p in (WORK, OUT, os.path.join(STAGE, "world"), SHIP): os.makedirs(p, exist_ok=True)
sys.path.insert(0, os.path.join(ROOT, "tools", "geo"))
CORE = (-620.0, -480.0, 820.0, 960.0); X0, Y0, X1, Y1 = CORE; SIZE = 1440.0; BASE = 280.0


def fresh(name):
    """A shipped file by its asset name, from the running build if that has made a new one."""
    f = os.path.join(STAGE, *name.split("/")); return f if os.path.exists(f) else os.path.join(ROOT, "public", "assets", *name.split("/"))


def record(key, value):
    """An entry for world.json ("terrain.core", "surface"); publish.py writes it."""
    f = os.path.join(STAGE, "record.json"); d = json.load(open(f, encoding="utf8")) if os.path.exists(f) else {}; d[key] = value; json.dump(d, open(f, "w", encoding="utf8"))


def parts(g, amin=0.0):
    """The polygons of any geometry, also those inside nested collections (set_precision returns such: a flat search lost 12,000 m2 of concrete round Lowergate on 22 December)."""
    out = []
    for q in getattr(g, "geoms", [g]):
        if q.geom_type == "Polygon": out += [q] if q.area > amin else []
        elif hasattr(q, "geoms"): out += parts(q, amin)
    return out


def buildings(): return json.load(open(os.path.join(ROOT, "data", "geo", "buildings.json"), encoding="utf8"))


def lidar(): return np.load(os.path.join(GEO, "lidar_core.npz"))


def dem():
    """0.5 m bare-earth corner samples, world Y (metres above BASE), row 0 = north."""
    return np.load(os.path.join(GEO, "dem_half.npz"))["z"].astype(np.float64) - BASE


def photo():
    """RGB + near infrared, uint8 [4, 4800, 4800], 0.3 m pixels, registered to the lidar."""
    import rasterio
    with rasterio.open(os.path.join(GEO, "naip_reg.tif")) as f: return f.read()


def bilinear(a, x, y, res, corner=True):
    """Sample a raster whose row 0 is north. corner=True: samples sit on cell corners (height grids); False: pixel centres."""
    from scipy.ndimage import map_coordinates
    o = 0.0 if corner else 0.5
    return map_coordinates(a, [(Y1 - np.asarray(y)) / res - o, (np.asarray(x) - X0) / res - o], order=1, mode="nearest")


def fill_poly(polys, res, values=None, dtype=np.uint8, aa=False):
    """Rasterise shapely polygons to pixel centres over the core box."""
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    n = int(round(SIZE / res)); shapes = [(p, 1 if values is None else values[i]) for i, p in enumerate(polys) if p is not None and not p.is_empty]
    if not shapes: return np.zeros((n, n), dtype)
    return rasterize(shapes, (n, n), transform=from_origin(X0, Y1, res, res), dtype=dtype)
