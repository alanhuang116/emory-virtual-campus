"""Roof class for every building on the 2D map, measured from the October 2025 NAIP photograph (public domain, USDA).

Writes public/assets/ui/roofs.json: {"tile": [ids], "shingle": [ids], "pitched": [ids]}; everything else is a light or grey flat roof.
"tile" is red clay tile, "shingle" a dark pitched roof. One slope of a pitched roof is in shade in the photograph, hence the lower limit for those.
Run:  .cache/tools/venv/Scripts/python.exe -I -X utf8 tools/ui/roofs.py
"""
import json, os, sys
import numpy as np, rasterio
from rasterio.features import rasterize
from shapely.geometry import Polygon
from shapely.affinity import affine_transform

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
m = json.load(open(f'{ROOT}/public/assets/world/map.json', encoding='utf8'))
info = {b['id']: b for b in json.load(open(f'{ROOT}/data/geo/buildings.json', encoding='utf8'))}
src = rasterio.open(f'{ROOT}/.cache/geo/naip_core.tif'); print(src.crs, src.bounds, src.res, src.count, file=sys.stderr)
from pyproj import Transformer
sys.path.insert(0, f'{ROOT}/tools/geo')
from common import LOCAL
tr = Transformer.from_crs(LOCAL, src.crs, always_xy=True) if src.crs else None

out = {'tile': [], 'shingle': [], 'pitched': []}; rows = []
for b in m['buildings']:
    ring = np.array(b['ring']); xs, ys = (tr.transform(ring[:, 0], ring[:, 1]) if tr else (ring[:, 0], ring[:, 1]))
    x0, x1, y0, y1 = min(xs) - 1, max(xs) + 1, min(ys) - 1, max(ys) + 1
    if x0 < src.bounds.left or x1 > src.bounds.right or y0 < src.bounds.bottom or y1 > src.bounds.top: continue
    win = rasterio.windows.from_bounds(x0, y0, x1, y1, src.transform).round_offsets().round_lengths()
    a = src.read((1, 2, 3, 4), window=win).astype(np.float32)
    if a.shape[1] < 3 or a.shape[2] < 3: continue
    p = Polygon(list(zip(xs, ys))).buffer(-0.8)
    if p.is_empty: continue
    k = rasterize([p], out_shape=a.shape[1:], transform=src.window_transform(win), dtype='uint8').astype(bool)
    r, g, bl, n = [c[k] for c in a]
    ndvi = (n - r) / np.maximum(n + r, 1); ok = ndvi < 0.12                      # leave out overhanging trees
    if ok.sum() < 30: ok = np.ones_like(ok)
    r, g, bl = r[ok], g[ok], bl[ok]; lum = (r + g + bl) / 3; lit = lum > np.percentile(lum, 35)
    R, G, B = np.median(r[lit]), np.median(g[lit]), np.median(bl[lit]); red = np.mean((r > g * 1.13) & (g > bl * 0.98) & (r > 70))
    rows.append((b['id'], b['name'], R, G, B, red)); inf = info.get(b['id'], {}).get('roof') or {}
    pitched = (inf.get('pitched') or 0) > 0.3 and 8 < (inf.get('pitchDeg') or 0) < 60
    if pitched: out['pitched'].append(b['id'])
    if (red > 0.42 and R > G * 1.12) or (pitched and red > 0.3 and R > G * 1.03): out['tile'].append(b['id'])
    elif pitched and (R + G + B) / 3 < 150: out['shingle'].append(b['id'])
os.makedirs(f'{ROOT}/public/assets/ui', exist_ok=True)
json.dump(out, open(f'{ROOT}/public/assets/ui/roofs.json', 'w'), separators=(',', ':'))
print({k: len(v) for k, v in out.items()}, len(rows))
if '-v' in sys.argv:
    for i, name, R, G, B, red in rows:
        if name: print(f'{name[:44]:44s} {R:4.0f} {G:4.0f} {B:4.0f}  red {red:.2f}', *[k for k in out if i in out[k]])
