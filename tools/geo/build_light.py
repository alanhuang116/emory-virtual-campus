"""Baked light transport on a 4 m grid over the core box.
visibility.bin.gz: 360 x 360 x 12 RGBA8 volume, layers follow the ground (height = 6*(11^(k/11)-1) m), cosine-weighted sky visibility V(n) = a + b.n. visibility_half.bin.gz: the same on an 8 m grid, for phones.
bounce.bin.gz: 360 x 360 RGBA8, rgb = sqrt(mean albedo of the surroundings), a = ground height used by the volume.
Occluders: buildings as they are drawn (lidar roofs; where there are none the heights of massing.py; opaque), terrain (opaque), tree crowns (leafy: light thins out along the path)."""
import gzip, json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, rasterio, rasterio.features as rf
from numba import njit, prange
from rasterio.transform import from_origin
from scipy import ndimage as ndi
from shapely.geometry import Polygon
from build_terrain import CORE, BASE, ROOT, GEO, OUT
from common import flat
RES, N, NL, H0, HM = 4.0, 360, 12, 6.0, 60.0


@njit(parallel=True, fastmath=True, cache=True)
def trace(solid, top, bot, dens, gy, hs, res, x0c, n, nl, az, el, wt, steps):
    """solid/top/bot: 2 m rasters of opaque height, crown top and crown base (world Y); gy: ground at the 4 m cell centres."""
    H, W = solid.shape; out = np.zeros((nl, n, n, 4), np.float32); na, ne = len(az), len(el)
    for r in prange(n):
        for c in range(n):
            fy = (r + .5) * 4.0 / res - .5; fx = (c + .5) * 4.0 / res - .5
            for k in range(nl):
                z0 = gy[r, c] + max(hs[k], .35); a = 0.; bx = 0.; by = 0.; bz = 0.
                for i in range(na):
                    dx = math.sin(az[i]); dy = -math.cos(az[i])           # row grows south
                    for j in range(ne):
                        t = math.tan(el[j]); ce = math.cos(el[j]); T = 1.; s = .9
                        for q in range(steps):
                            px = fx + dx * s / res; py = fy + dy * s / res; ix = int(px + .5); iy = int(py + .5)
                            if ix < 0 or iy < 0 or ix >= W or iy >= H: break
                            z = z0 + t * s; ds = 1.6 + s * .045
                            if z < solid[iy, ix]: T = 0.; break
                            if z < top[iy, ix] and z > bot[iy, ix]: T *= math.exp(-dens[iy, ix] * ds / ce)
                            if T < .02 or z > z0 + 75.: break
                            s += ds
                        w = T * wt[j]; a += w; sx = dx * ce; sz = dy * ce; bx += w * sx; by += w * math.sin(el[j]); bz += w * sz
                out[k, r, c, 0] = bx; out[k, r, c, 1] = by; out[k, r, c, 2] = bz; out[k, r, c, 3] = a
    return out


def main():
    t0 = time.time(); res = 2.0; n2 = int(1440 / res); tr = from_origin(CORE[0], CORE[3], res, res)
    dem = np.load(os.path.join(GEO, "dem_half.npz"))["z"] - BASE; g2 = cv2.resize(dem[:2880, :2880], (n2, n2), interpolation=cv2.INTER_AREA).astype(np.float32); g4 = cv2.resize(dem[:2880, :2880], (N, N), interpolation=cv2.INTER_AREA).astype(np.float32)
    roof = np.load(os.path.join(GEO, "roof_half.npz"))["z"]; B = [b for b in json.load(open(os.path.join(ROOT, "data", "geo", "buildings.json"), encoding="utf8")) if b["core"]]
    facts = json.load(open(os.path.join(ROOT, ".cache", "work", "bpack", "facts.json"), encoding="utf8"))   # what is really drawn (tools/buildings/pack/massing.py): nothing underground, no bridge
    r2 = np.nanmax(np.where(np.isfinite(roof), roof, -99).reshape(n2, 4, n2, 4), axis=(1, 3)); solid = g2.copy(); fp = np.zeros((n2, n2), bool)
    mask = lambda ring, holes=(): rf.geometry_mask([Polygon(ring, holes).buffer(0)], (n2, n2), tr, invert=True, all_touched=False)
    for b in B:
        q = facts.get(b["id"])
        if q is None or not q.get("roofs"): continue
        m = mask(b["footprint"], b.get("holes") or ())
        if not m.any(): continue
        h = np.full((n2, n2), min(r["z"] for r in q["roofs"]), np.float32)
        for r in q["roofs"]: k = mask(r["outline"], r.get("holes") or ()); h[k] = np.maximum(h[k], r["z"])
        seen = (q.get("measured") or "").startswith("lidar") and b["lidarCover"] > .5; loc = r2[m]   # the survey is of 2018: newer houses are taken from the photograph
        solid[m] = np.maximum(solid[m], np.where((loc > g2[m] + 2) & seen, loc, h[m])); fp |= m
    top = np.full((n2, n2), -99., np.float32); bot = np.full((n2, n2), 999., np.float32); dens = np.zeros((n2, n2), np.float32)
    w = json.load(open(os.path.join(OUT, "world.json")))["trees"]; raw = gzip.decompress(open(os.path.join(OUT, "trees.bin.gz"), "rb").read()); M = w["count"]; assert len(raw) == 23 * M, "world.json and trees.bin.gz do not belong together"; f = np.frombuffer(raw, "<f4", 5 * M).reshape(5, M); yy, xx = np.mgrid[0:n2, 0:n2]
    for x, z, y, h, r in f[:, : w["core"]].T:
        c, q, k = (x - CORE[0]) / res - .5, (CORE[3] + z) / res - .5, int(math.ceil(r / res)) + 1; a0, a1, b0, b1 = max(int(q) - k, 0), min(int(q) + k + 1, n2), max(int(c) - k, 0), min(int(c) + k + 1, n2)
        if a0 >= a1 or b0 >= b1: continue
        d2 = ((xx[a0:a1, b0:b1] - c) ** 2 + (yy[a0:a1, b0:b1] - q) ** 2) * res * res / max(r, res * .7) ** 2; m = d2 < 1
        tp = y + h * (1 - .45 * d2); bt = y + h * (.32 + .12 * d2); s = np.s_[a0:a1, b0:b1]
        top[s] = np.where(m, np.maximum(top[s], tp), top[s]); bot[s] = np.where(m, np.minimum(bot[s], bt), bot[s]); dens[s] = np.where(m, np.maximum(dens[s], .16), dens[s])
    na, ne = 32, 7; az = (np.arange(na) + .5) / na * 2 * np.pi; e = (np.arange(ne) + .5) / ne; el = np.arcsin(e)   # equal solid angle rings
    wt = np.full(ne, 1 / (na * ne)); hs = H0 * ((1 + HM / H0) ** (np.arange(NL) / (NL - 1)) - 1)
    V = trace(solid.astype(np.float32), top, bot, dens, g4, hs, res, 0, N, NL, az, el, wt, 48); print("traced", round(time.time() - t0, 1), "s")
    a = V[..., 3] * .5; b = V[..., :3] * 1.0                             # a = 1/4pi * integral, b = 1/2pi * integral over the upper hemisphere
    s4 = cv2.resize(solid.astype(np.float32), (N, N), interpolation=cv2.INTER_AREA); inside = cv2.resize(fp.astype(np.float32), (N, N), interpolation=cv2.INTER_AREA) > .55
    for k in range(NL):                                                   # inside a building take the value of the nearest point outside the wall
        blocked = inside & (g4 + max(hs[k], .35) < s4 - .5)
        if blocked.any():
            i = ndi.distance_transform_edt(blocked, return_distances=False, return_indices=True)
            a[k] = a[k][i[0], i[1]]
            for q in range(3): b[k, ..., q] = b[k, ..., q][i[0], i[1]]
    vol = np.concatenate([np.clip(np.rint(b * 255 + 128), 0, 255), np.clip(np.rint(a[..., None] * 255), 0, 255)], -1).astype(np.uint8)
    # albedo of the surroundings from the sunlit pixels of the 2025 photo
    with rasterio.open(os.path.join(GEO, "naip_reg.tif")) as fh: im = fh.read().astype(np.float32)
    lin = np.where(im[:3] / 255 <= .04045, im[:3] / 255 / 12.92, ((im[:3] / 255 + .055) / 1.055) ** 2.4) * .72; L = im[:3].sum(0); lit = np.clip((L - 215) / 70, 0, 1)
    ar = lambda v: cv2.resize(v, (N, N), interpolation=cv2.INTER_AREA); wl = ar(lit) + 1e-4; al = np.stack([ar(c * lit) for c in lin]); fpn = inside
    wl2 = np.where(fpn, 0, wl); al = np.where(fpn, 0, al); num = np.stack([ndi.gaussian_filter(c, 1.6) for c in al]) + .15 * np.stack([ndi.gaussian_filter(c, 6) for c in al]); den = ndi.gaussian_filter(wl2, 1.6) + .15 * ndi.gaussian_filter(wl2, 6); alb = num / np.maximum(den, 1e-5)
    near = ndi.gaussian_filter(fpn.astype(np.float32), 1.5); wall = np.array([.46, .42, .36])[:, None, None]; alb = alb * (1 - .45 * near) + wall * .45 * near; alb = np.clip(alb, .02, .7)
    off, sc = float(np.floor(g4.min())), float(np.ceil(g4.max() - np.floor(g4.min()))); bt = np.dstack([np.rint(np.sqrt(alb[i]) * 255) for i in range(3)] + [np.rint((g4 - off) / sc * 255)]).astype(np.uint8)
    for nm, v in (("visibility.bin.gz", coded(vol)), ("visibility_half.bin.gz", coded(half(vol))), ("bounce.bin.gz", flat(bt))): z = gzip.compress(v.tobytes(), 9, mtime=0); open(os.path.join(OUT, nm), "wb").write(z); print(nm, v.shape, round(len(z) / 1e6, 2), "MB")
    p = os.path.join(OUT, "world.json"); j = json.load(open(p)); box = [CORE[0], -CORE[3], CORE[2], -CORE[1]]
    j["visibility"] = dict(file="world/visibility.bin.gz", size=[N, N, NL], step=STEP, boxXZ=box, h0=H0, hMax=HM, half=dict(file="world/visibility_half.bin.gz", size=[N // 2, N // 2, NL])); j["bounce"] = dict(file="world/bounce.bin.gz", size=[N, N], boxXZ=box, groundOffset=off, groundScale=sc); json.dump(j, open(p, "w"), indent=1)
    sh = lambda k: np.clip((a[k] + b[k, ..., 1]) * 255, 0, 255).astype(np.uint8); cv2.imwrite(os.path.join(ROOT, ".cache", "shots", "vis.jpg"), cv2.resize(np.hstack([sh(1), sh(5)]), None, fx=2.4, fy=2.4)); cv2.imwrite(os.path.join(ROOT, ".cache", "shots", "bounce.jpg"), cv2.resize(bt[..., [2, 1, 0]], None, fx=2.4, fy=2.4))
    q = a[1] + b[1, ..., 1]; print("open-sky share for flat ground, layer 1: pct", np.round(np.percentile(q, [1, 10, 25, 50, 75, 90, 99]), 2), round(time.time() - t0, 1), "s")


STEP = 8, 4                                                               # direction, mean: 3 % and 1.6 % of the sky per step; the shader interpolates between points 4 m apart
def coded(vol):
    """Channel after channel, every layer as the difference to the one below, in steps of STEP. Undone by volume() in src/render/bakedLight.ts."""
    s = np.array([STEP[0]] * 3 + [STEP[1]]); p = ((vol.astype(np.int32) + s // 2) // s).transpose(3, 0, 1, 2); d = p.copy(); d[:, 1:] -= p[:, :-1]; return d.astype(np.uint8)


def half(vol): return np.rint(vol.reshape(NL, N // 2, 2, N // 2, 2, 4).astype(np.float32).mean((2, 4))).astype(np.int32)


if __name__ == "__main__": main()
