"""Fetch the 2025 30 cm NAIP mosaic (USDA, public domain) resampled to the campus frame."""
import argparse, os, sys, json, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MULTIPLEX="YES", GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES", GDAL_NUM_THREADS="ALL_CPUS", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="1")
import numpy as np, rasterio
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from common import LOCAL
B = "https://naipeuwest.blob.core.windows.net/naip/v002/ga/2025/ga_030cm_2025/33084/"
TILES = [B + "m_3308414_sw_16_030_20251011.tif", B + "m_3308414_se_16_030_20251011.tif"]
ap = argparse.ArgumentParser(); ap.add_argument("--box", nargs=4, type=float, required=True); ap.add_argument("--res", type=float, default=0.3); ap.add_argument("--out", required=True); a = ap.parse_args()
x0, y0, x1, y1 = a.box; W, H = round((x1 - x0) / a.res), round((y1 - y0) / a.res)
T = from_origin(x0, y1, a.res, a.res)
def sign(u):
    r = urllib.request.urlopen("https://planetarycomputer.microsoft.com/api/sas/v1/sign?href=" + urllib.parse.quote(u, safe=""), timeout=30)
    return json.load(r)["href"]
def read(u):
    out = np.zeros((4, H, W), np.uint8)
    with rasterio.open(sign(u)) as src:
        reproject(rasterio.band(src, [1, 2, 3, 4]), out, dst_transform=T, dst_crs=LOCAL, resampling=Resampling.cubic, num_threads=8, warp_mem_limit=1024)
    return out
with ThreadPoolExecutor(2) as ex: parts = list(ex.map(read, TILES))
m = parts[0]
for p in parts[1:]: m = np.where((m.max(0) == 0)[None], p, m)
with rasterio.open(a.out, "w", driver="GTiff", width=W, height=H, count=4, dtype="uint8", crs=LOCAL, transform=T, compress="deflate", predictor=2, tiled=True) as d: d.write(m)
print("naip", m.shape, "coverage", round(float((m.max(0) > 0).mean()), 3))
