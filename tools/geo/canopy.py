"""The October 2025 photo (leaves on) seen the way the lidar sees the campus (straight down).

The aircraft flew west of the campus, so everything above the ground leans east in the photo by about 0.27 m per metre of height; a 30 m oak
appears 8 m beside its trunk. Every measurement of a tree in the photo has to look at the shifted place.  The lean was measured by correlating
roofs and crowns of known height with the photo (roofs 0.24-0.29 per metre in five height classes)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, rasterio
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from build_terrain import CORE, GEO

KX, KY = .27, -.025                                                       # metres east / north per metre of height
PX = .3


class Photo:
    def __init__(s):
        with rasterio.open(os.path.join(GEO, "naip_reg.tif")) as f: s.im = f.read().astype(np.float32)
        g = ndi.gaussian_filter; im = s.im; s.L = im[:3].sum(0); m = g(s.L, 3.5); s.sd = np.sqrt(np.maximum(g(s.L * s.L, 3.5) - m ** 2, 0)); s.nirg = g(im[3], 1.2) / np.maximum(g(im[1], 1.2), 1); s.green = g(im[1] - .5 * (im[0] + im[2]), 1.2)
        s.hp = np.abs(s.L - g(s.L, 1.6)); lawn = ((s.sd < 14) & (s.nirg > 1.1) & (s.L > 190)).astype(np.float32); s.lawn = cv2.blur(lawn, (9, 9)); s.smooth = cv2.blur((s.hp < 8).astype(np.float32), (9, 9))
        c = (s.nirg > 1.1) & (s.sd > 20) & (s.green > 0) & (s.L > 150) & (s.lawn < .3); s.crown = cv2.morphologyEx(c.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))

    def px(s, x, y): return (np.asarray(x) - CORE[0]) / PX - .5, (CORE[3] - np.asarray(y)) / PX - .5
    def at(s, a, x, y): u, v = s.px(x, y); return cv2.remap(np.asarray(a, np.float32), np.asarray(u, np.float32), np.asarray(v, np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def upright(s, z, res=.5):
        """The four bands resampled on a surface of heights z (metres above ground, rows from the north), and which cells the camera saw."""
        h, w = z.shape; x = CORE[0] + (np.arange(w) + .5) * res + KX * z; y = (CORE[3] - (np.arange(h) + .5) * res)[:, None] + KY * z
        j = ((x - CORE[0]) / res).astype(int).clip(0, w - 1); i = ((CORE[3] - y) / res).astype(int).clip(0, h - 1); zb = np.zeros((h, w), np.float32); np.maximum.at(zb, (i, j), z); zb = ndi.grey_closing(zb, 3)
        return [s.at(b, x, y) for b in s.im], z >= zb[i, j] - 2.0


def grow(ph, x, y, h, r, walls=None):
    """Crown radii with leaves on and seven more years of growth: the lidar was flown in winter and misses the outer twigs.
    Crown pixels of the photo (crown_map.py) go to the nearest tree (measured in crown radii), at most a few metres beyond the lidar crown."""
    cx, cy = x + KX * .8 * h, y + KY * .8 * h; reach = r + np.minimum(4.2, .45 * r + 1.2); i, j = np.nonzero(ph.crown); qx, qy = CORE[0] + (j + .5) * PX, CORE[3] - (i + .5) * PX
    d, k = cKDTree(np.c_[cx, cy]).query(np.c_[qx, qy], k=8, distance_upper_bound=17); bad = k == len(x); k = np.where(bad, 0, k); cost = np.where(bad | (d > reach[k]), np.inf, d / (r[k] + .8) * (18 / np.maximum(h[k], 5)) ** .12)
    b = cost.argmin(1); a = np.arange(len(b)); ok = np.isfinite(cost[a, b]); t, dd = k[a, b][ok], d[a, b][ok]; cell = PX * PX; inside = np.bincount(t[dd <= r[t]], minlength=len(x)) * cell; out = np.bincount(t[dd > r[t]], minlength=len(x)) * cell
    lit = np.clip(inside / (np.pi * r * r), .6, 1)                         # the shaded side of a crown is partly missed; the share found inside the known crown tells how much
    seen = inside > .12 * np.pi * r * r; new = np.sqrt(r * r + np.where(seen, out / lit, 0) / np.pi)
    return np.minimum(new, r + np.minimum(4.2, .45 * r + 1.2)), seen
