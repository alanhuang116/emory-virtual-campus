"""Shaded relief for the 2D map, from the 2018 USGS lidar: true roof shapes on buildings, gentle terrain on the ground.

Writes public/assets/ui/relief.webp, grey, 0.5 m per pixel over the core box (row 0 = north), and the same at half the size (big map on small devices)
and at 640 pixels (round map): unpacked in the browser they take 33, 8 and 1.6 MB. The map multiplies its colours by them;
level ground is LEVEL, so slopes that face the light can come out brighter than flat land.
Light comes from the north-west, as on most printed maps.  Run:  .cache/tools/venv/Scripts/python.exe -I -X utf8 tools/ui/relief.py
"""
import json, os
import numpy as np
from PIL import Image
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import gaussian_filter, median_filter, distance_transform_edt, find_objects
from shapely.geometry import Polygon

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); x0, y0, x1, y1 = -620, -480, 820, 960; R = 0.5; N = int((x1 - x0) / R); LEVEL = 0.92
roof = np.load(f'{ROOT}/.cache/geo/roof_half.npz')['z'].astype(np.float32); dem = np.load(f'{ROOT}/.cache/geo/dem_half.npz')['z'].astype(np.float32)
print('roof', roof.shape, 'dem', dem.shape)
if dem.shape[0] == N + 1: dem = (dem[:-1, :-1] + dem[1:, :-1] + dem[:-1, 1:] + dem[1:, 1:]) / 4
roof = roof[:N, :N]
m = json.load(open(f'{ROOT}/public/assets/world/map.json', encoding='utf8')); T = from_origin(x0, y1, R, R)
polys = [Polygon(b['ring'], b['holes']).buffer(0) for b in m['buildings']]; ids = rasterize([(p, i + 1) for i, p in enumerate(polys) if not p.is_empty], out_shape=(N, N), transform=T, dtype='int32')

def shade(z, exaggerate, alt=42, az=315):
    gy, gx = np.gradient(z, R); gx *= exaggerate; gy *= exaggerate; a, e = np.deg2rad(az), np.deg2rad(alt)          # gy points south (rows run south)
    l = np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]); n = 1 / np.sqrt(1 + gx * gx + gy * gy); return (-gx * l[0] + gy * l[1] + l[2]) * n / l[2]

# Ground: smooth, so that only real slopes show. Roofs: fill gaps from the nearest return, calm the scan noise, and never let the drop at the wall leak in.
ground = shade(gaussian_filter(dem, 3.5), 1.0)
mask = ids > 0; z = roof.copy(); bad = ~np.isfinite(z); idx = distance_transform_edt(bad, return_distances=False, return_indices=True); z = z[tuple(idx)]
g = (ground - 1) * 0.62; out = np.clip(LEVEL + np.where(g < 0, -0.34 * np.tanh(-g / 0.34), 0.08 * np.tanh(g / 0.08)), 0, 1)   # soft limits instead of clipping
z = median_filter(z, 5)
for i, sl in enumerate(find_objects(ids)):
    if sl is None: continue
    k = ids[sl] == i + 1
    if k.sum() < 60: continue
    hgt = z[sl].copy(); med = np.median(hgt[k]); base = np.median(dem[sl][k]); lo = max(base - 280 + 1.5, np.percentile(hgt[k], 4) - 1.0); hgt = np.clip(hgt, lo, None)
    # Extend the roof plane outward so that the gradient at the eaves is the roof's own.
    ii = distance_transform_edt(~k, return_distances=False, return_indices=True); ext = hgt[tuple(ii)]; sm = gaussian_filter(ext, 0.9); s = shade(sm, 1.15)
    d = (s - 1) * 0.72; s = (1 + np.where(d < 0, -0.4 * np.tanh(-d / 0.4), 0.2 * np.tanh(d / 0.2))) / 1.14; o = out[sl]; o[k] = np.clip(s, 0, 1)[k]   # parapets and plant rooms stay grey, not black
# Fade to white at the border of the measured box.
yy, xx = np.mgrid[0:N, 0:N]; edge = np.minimum.reduce([yy, xx, N - 1 - yy, N - 1 - xx]) * R; f = np.clip(edge / 70, 0, 1); f = f * f * (3 - 2 * f); out = np.where(mask, out, LEVEL + (out - LEVEL) * f)
im = Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)); p = f'{ROOT}/public/assets/ui/relief.webp'; im.save(p, quality=52, method=6); print(im.size, os.path.getsize(p) // 1024, 'KB')
for name, n, q in (('half', 1440, 56), ('small', 640, 62)): p = f'{ROOT}/public/assets/ui/relief-{name}.webp'; im.resize((n, n), Image.BOX if n * 2 == N else Image.LANCZOS).save(p, quality=q, method=6); print(name, n, os.path.getsize(p) // 1024, 'KB')
im.crop((900, 1500, 1800, 2200)).resize((1350, 1050)).save(f'{ROOT}/.cache/shots/ui_relief.png')
