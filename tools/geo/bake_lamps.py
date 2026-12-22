"""Night light on the ground: every lamp in public/assets/props/lamps.json, with buildings casting shadows, on a 1 m grid over the core box.
Writes world/lamps.bin.gz (Uint8, sqrt of irradiance / 1.0) and records it in world.json. Re-run after lamps or buildings change."""
import gzip, json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from numba import njit, prange
from build_terrain import CORE, BASE, ROOT, GEO, OUT
from common import flat
N = 1440


@njit(parallel=True, fastmath=True, cache=True)
def bake(L, solid, ground, out, reach):
    for r in prange(N):
        for c in range(N):
            x = -620 + c + .5; z = -960 + r + .5; y = ground[r, c] + .05; s = 0.
            for i in range(len(L)):
                dx = L[i, 0] - x; dz = L[i, 2] - z; d2 = dx * dx + dz * dz
                if d2 > reach * reach: continue
                dy = max(L[i, 1] - y, .5); q = d2 + dy * dy; d = math.sqrt(q); e = L[i, 3] * dy / (d * q) * (1 - d2 / (reach * reach)) ** 2; n = int(math.sqrt(d2)); vis = 1.
                for k in range(1, n):
                    t = k / n; a = int(z + dz * t + 960); b = int(x + dx * t + 620)
                    if 0 <= a < N and 0 <= b < N and solid[a, b] > y + dy * t: vis = 0.; break
                s += e * vis
            out[r, c] = s


if __name__ == "__main__":
    t0 = time.time(); lamps = json.load(open(os.path.join(ROOT, "public", "assets", "props", "lamps.json"), encoding="utf8")); lamps = lamps["lamps"] if isinstance(lamps, dict) else lamps
    power = {"walk": 15.0, "road": 48.0, "stadium": 0.0, "sconce": 8.0, "bollard": 2.0}
    dem = np.load(os.path.join(GEO, "dem_half.npz"))["z"][:2880, :2880] - BASE; g = cv2.resize(dem, (N, N), interpolation=cv2.INTER_AREA).astype(np.float64); roof = np.load(os.path.join(GEO, "roof_half.npz"))["z"]
    s = np.nanmax(np.where(np.isfinite(roof), roof, -99).reshape(N, 2, N, 2), axis=(1, 3)); s = np.where(s > g + 2.2, s, -99.); s = np.minimum(s, cv2.morphologyEx(s, cv2.MORPH_OPEN, np.ones((3, 3)))); L = np.array([[a[0], a[1], a[2], power.get(a[3] if len(a) > 3 else "walk", 7.0)] for a in lamps], float)
    kinds = sorted({a[3] for a in lamps if len(a) > 3}); print("lamps", len(L), "kinds", kinds, "unknown", [k for k in kinds if k not in power]); out = np.zeros((N, N)); bake(L[L[:, 3] > 0], s.astype(np.float64), g, out, 34.0)
    out = cv2.GaussianBlur(out, (0, 0), .8); v = np.rint(np.sqrt(np.clip(out, 0, 1)) * 255).astype(np.uint8); b = gzip.compress(flat(v[..., None]).tobytes(), 9, mtime=0); open(os.path.join(OUT, "lamps.bin.gz"), "wb").write(b); p = os.path.join(OUT, "world.json"); j = json.load(open(p))
    j["lamps"] = dict(file="world/lamps.bin.gz", size=[N, N], boxXZ=[CORE[0], -CORE[3], CORE[2], -CORE[1]], enc="sqrt"); json.dump(j, open(p, "w"), indent=1); cv2.imwrite(os.path.join(ROOT, ".cache", "shots", "lamps.jpg"), v)
    print("max", round(out.max(), 2), "lit share", round(float((out > .02).mean()), 3), "kB", len(b) // 1000, round(time.time() - t0, 1), "s")
