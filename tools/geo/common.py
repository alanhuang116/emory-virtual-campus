"""Shared geodesy for the campus pipeline.

Local frame ("campus metres"): transverse Mercator centred on the Quad, so +x is true
east, +y is true north, and units are metres.  In three.js: X = x, Y = elevation, Z = -y.
"""
from pyproj import CRS, Transformer

ORIGIN_LAT, ORIGIN_LON = 33.7908, -84.3243
LOCAL = CRS.from_proj4(
    f"+proj=tmerc +lat_0={ORIGIN_LAT} +lon_0={ORIGIN_LON} +k=1 +x_0=0 +y_0=0 +ellps=GRS80 +units=m +no_defs"
)
_fwd = Transformer.from_crs("EPSG:4326", LOCAL, always_xy=True)
_inv = Transformer.from_crs(LOCAL, "EPSG:4326", always_xy=True)


def to_local(lon, lat):
    return _fwd.transform(lon, lat)


def to_lonlat(x, y):
    return _inv.transform(x, y)


def flat(v):
    """An H x W x C byte picture for gzip: one channel after the other, every byte minus what its neighbours to the left and above predict.
    Undone by planes() in src/render/bakedLight.ts."""
    import numpy as np
    p = np.moveaxis(np.asarray(v, np.uint8), -1, 0); d = p.copy(); d[..., 1:] -= p[..., :-1]; e = d.copy(); e[:, 1:] -= d[:, :-1]
    return np.ascontiguousarray(e)
