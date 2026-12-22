"""Bare-earth terrain from the 2018 USGS lidar ground class: 1 m core grid and 8 m outer grid (corner samples, row 0 = north)."""
import gzip, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import griddata
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GEO = os.path.join(ROOT, ".cache", "geo"); OUT = os.path.join(ROOT, "public", "assets", "world"); os.makedirs(OUT, exist_ok=True)
CORE = (-620, -480, 820, 960); OUTER = (-1700, -1500, 2100, 2300); BASE = 280.0


def fill(z):
    """Fill gaps (under buildings, water) by relaxing from coarse to fine, so slopes carry through smoothly."""
    m = np.isfinite(z)
    if m.all(): return z
    h, w = z.shape
    if min(h, w) <= 4: return np.where(m, z, np.nanmean(z))
    ph, pw = h + h % 2, w + w % 2
    zz = np.pad(np.where(m, z, 0), ((0, ph - h), (0, pw - w)), mode="edge"); mm = np.pad(m, ((0, ph - h), (0, pw - w)), mode="edge").astype(float)
    n = mm.reshape(ph // 2, 2, pw // 2, 2).sum((1, 3)); s = (zz * mm).reshape(ph // 2, 2, pw // 2, 2).sum((1, 3))
    c = fill(np.where(n > 0, s / np.maximum(n, 1), np.nan))
    up = ndi.map_coordinates(c, np.meshgrid((np.arange(h) - .5) / 2, (np.arange(w) - .5) / 2, indexing="ij"), order=1, mode="nearest")
    out = np.where(m, z, up)
    for _ in range(12): out = np.where(m, z, ndi.uniform_filter(out, 3, mode="nearest"))
    return out


def grid(xyz, box, res, sub):
    """Mean of ground returns on a fine cell grid (res/sub), robust to outliers, then sampled at the corners."""
    x0, y0, x1, y1 = box; r = res / sub; w = round((x1 - x0) / r) + 1; h = round((y1 - y0) / r) + 1
    c = np.clip(np.rint((xyz[:, 0] - x0) / r).astype(int), 0, w - 1); q = np.clip(np.rint((y1 - xyz[:, 1]) / r).astype(int), 0, h - 1); k = q * w + c
    n = np.bincount(k, minlength=w * h); s = np.bincount(k, xyz[:, 2], w * h)
    z = np.where(n > 0, s / np.maximum(n, 1), np.nan).reshape(h, w)
    med = ndi.median_filter(fill(z), 5, mode="nearest"); z = np.where(np.abs(z - med) > 0.9 * res / sub + .25, np.nan, z)
    return fill(z), (n.reshape(h, w) > 0)


def smooth(z, sr, passes):
    """Edge-preserving smoothing: removes 3-5 cm lidar noise, keeps retaining walls and kerb-side banks."""
    for _ in range(passes):
        acc = np.zeros_like(z); wt = np.zeros_like(z)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                s = ndi.shift(z, (dy, dx), order=0, mode="nearest") if dy or dx else z
                w = np.exp(-(dx * dx + dy * dy) / 3.2 - ((s - z) / sr) ** 2 / 2); acc += w * s; wt += w
        z = acc / wt
    return z


def pack(v):
    """2-D delta (each sample minus left minus upper plus upper-left, mod 65536), low bytes then high bytes: gzips about 3x smaller."""
    v = v.astype(np.uint16); d = v.copy(); d[:, 1:] -= v[:, :-1]; e = d.copy(); e[1:] -= d[:-1]
    e = ((e.astype(np.int16) << 1) ^ (e.astype(np.int16) >> 15)).astype(np.uint16)
    return (e & 255).astype(np.uint8).tobytes() + (e >> 8).astype(np.uint8).tobytes()


def save(name, z, box, res, sc=.0025):
    off = float(np.floor(z.min() - BASE)); v = np.rint((z - BASE - off) / sc).astype(np.uint16); b = gzip.compress(pack(v), 9, mtime=0); open(os.path.join(OUT, name), "wb").write(b)
    print(name, v.shape, "offset", off, "scale", sc, "MB", round(len(b) / 1e6, 2))
    return dict(file="world/" + name, cols=v.shape[1], rows=v.shape[0], x0=box[0], y1=box[3], res=res, offset=off, scale=sc, enc="delta2")


if __name__ == "__main__":
    from pits import patched
    t = time.time(); d = np.load(os.path.join(GEO, "lidar_core.npz")); g = d["cls"] == 2; P = d["xyz"][g].astype(np.float64); print("ground pts", len(P), "per m2", round(len(P) / 1440 ** 2, 2))
    zf, seen = grid(P, CORE, 1.0, 2); raw = smooth(zf, .16, 3); zf, hole = patched(raw)
    np.savez(os.path.join(GEO, "dem_half.npz"), z=zf.astype(np.float32), raw=raw.astype(np.float32), hole=hole, seen=seen, box=CORE, res=.5); core = zf[::2, ::2]
    info = dict(core=save("terrain_core.bin.gz", core, CORE, 1.0)); print("core done", round(time.time() - t, 1), "s", core.min(), core.max())
    d = np.load(os.path.join(GEO, "lidar_outer.npz")); g = d["cls"] == 2; P = d["xyz"][g].astype(np.float64); z, _ = grid(P, OUTER, 8.0, 2); z = ndi.gaussian_filter(z, .8)[::2, ::2]
    # make the outer grid agree with the core along the shared border
    r = np.arange(z.shape[0]); c = np.arange(z.shape[1]); X = OUTER[0] + c * 8.0; Y = OUTER[3] - r * 8.0; XX, YY = np.meshgrid(X, Y)
    inside = (XX >= CORE[0]) & (XX <= CORE[2]) & (YY >= CORE[1]) & (YY <= CORE[3]); cg = ndi.gaussian_filter(core, 2)
    z[inside] = ndi.map_coordinates(cg, [CORE[3] - YY[inside], XX[inside] - CORE[0]], order=1, mode="nearest")
    info["outer"] = save("terrain_outer.bin.gz", z, OUTER, 8.0); print("outer", z.min(), z.max(), round(time.time() - t, 1), "s")
    json.dump(info, open(os.path.join(GEO, "terrain.json"), "w"))
