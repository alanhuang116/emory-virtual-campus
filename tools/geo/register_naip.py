"""Shift the 2025 NAIP orthophoto onto the lidar frame.

Its paint lines and kerbs sit 1.0 m east of the lidar ground (median over the running track, the Quad walks and
Clifton Road), so every tool that reads colour uses the shifted copy.   naip_core.tif -> naip_reg.tif
"""
import os
import numpy as np, rasterio
from rasterio.transform import from_origin
from scipy import ndimage as ndi

GEO = os.path.join(os.path.dirname(__file__), "..", "..", ".cache", "geo")
SHIFT_X, RES = -1.0, .3


def main():
    with rasterio.open(os.path.join(GEO, "naip_core.tif")) as f: im = f.read(); prof = f.profile
    out = np.stack([ndi.shift(b.astype(np.float32), (0, SHIFT_X / RES), order=1, mode="nearest") for b in im]); prof.update(transform=from_origin(-620, 960, RES, RES)); prof.pop("photometric", None)
    with rasterio.open(os.path.join(GEO, "naip_reg.tif"), "w", **prof) as f: f.write(np.clip(np.rint(out), 0, 255).astype(np.uint8))


if __name__ == "__main__": main()
