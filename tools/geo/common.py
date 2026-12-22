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
