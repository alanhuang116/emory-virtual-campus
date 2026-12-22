"""Clean outlines from a segmentation: sub-pixel contours, then a trend filter that turns wobbly edges into straight runs, even curves
and true corners (sparse kinks), as a paving crew would have built them."""
import numpy as np, shapely, scipy.sparse as sp
from scipy.sparse.linalg import splu
from shapely.geometry import Polygon, MultiPolygon
from gcommon import X0, Y1


def contours(field, res, level=0.0, min_area=4.0, min_hole=3.0):
    """Polygons (campus metres) where field > level. field rows run north to south, samples at pixel centres."""
    from contourpy import contour_generator
    f = np.pad(field.astype(np.float64), 1, constant_values=min(level - 1, float(field.min()))); g = contour_generator(z=f, fill_type="OuterOffset"); pts, off = g.filled(level, np.inf); out = []
    for p, o in zip(pts, off):
        p = np.c_[X0 + (p[:, 0] - .5) * res, Y1 - (p[:, 1] - .5) * res]; r = [p[o[i]:o[i + 1]] for i in range(len(o) - 1)]
        q = Polygon(r[0])
        if q.area < min_area: continue
        h = [x for x in r[1:] if Polygon(x).area >= min_hole]; q = Polygon(r[0], h); out.append(q if q.is_valid else q.buffer(0))
    return [g for q in out for g in getattr(q, "geoms", [q]) if g.area >= min_area]


def resample_ring(c, step):
    c = np.asarray(c)[:, :2]; c = c[:-1] if np.allclose(c[0], c[-1]) else c; d = np.linalg.norm(np.roll(c, -1, 0) - c, axis=1); s = np.r_[0, np.cumsum(d)]; n = max(8, int(round(s[-1] / step))); t = np.arange(n) * s[-1] / n; e = np.r_[c, c[:1]]
    return np.c_[np.interp(t, s, e[:, 0]), np.interp(t, s, e[:, 1])]


_LU = {}


def trend(q, lam, rho=2.0, iters=160, w=None):
    """Closed curve p minimising sum |p-q|^2 / 2 + lam * sum |second difference| (vector length, so kinks are sparse)."""
    n = len(q); D = sp.diags([1, -2, 1], [-1, 0, 1], shape=(n, n)).tolil(); D[0, n - 1] = 1; D[n - 1, 0] = 1; D = D.tocsc(); W = np.ones(n) if w is None else w
    key = (n, rho) if w is None else None
    lu = _LU.get(key) if key else None
    if lu is None:
        lu = splu((sp.diags(W) + rho * (D.T @ D)).tocsc())
        if key and n < 400: _LU[key] = lu
    z = D @ q; y = np.zeros_like(z); p = q
    for _ in range(iters):
        p = lu.solve(W[:, None] * q + rho * (D.T @ (z - y))); d = D @ p + y; m = np.linalg.norm(d, axis=1, keepdims=True); z = d * np.maximum(1 - lam / rho / np.maximum(m, 1e-12), 0); y = d - z
    return p, np.linalg.norm(z, axis=1) > 1e-6


def clean_ring(c, lam=1.6, step=.4, round_r=0.0):
    """Regularised ring: vertices only where it bends."""
    q = resample_ring(c, step)
    if len(q) < 12: return q
    p, kink = trend(q, lam); k = np.flatnonzero(kink)
    if len(k) < 4: return shapely.get_coordinates(Polygon(p).simplify(.05).exterior)[:-1]
    v = p[k]
    if shapely.distance(shapely.points(p), shapely.linearrings(v)).max() > .2: return shapely.get_coordinates(Polygon(p).simplify(.05).exterior)[:-1]  # on very long rings the kinks alone can cut across a block
    return shapely.get_coordinates(Polygon(v).simplify(.03).exterior)[:-1] if len(v) > 3 else v


def clean(poly, lam=1.6, step=.4):
    """Regularise every ring of a polygon."""
    try:
        e = clean_ring(poly.exterior.coords, lam, step); h = [clean_ring(r.coords, lam, step) for r in poly.interiors]; p = Polygon(e, [x for x in h if len(x) > 3])
    except Exception: return poly.simplify(.2)
    p = p if p.is_valid else p.buffer(0); return p if not p.is_empty and abs(p.area - poly.area) < .35 * poly.area + 6 else poly.simplify(.25)


def soften(poly, r):
    """Round both kinds of corner to radius r without moving straight edges."""
    return poly.buffer(-r, quad_segs=6).buffer(2 * r, quad_segs=6).buffer(-r, quad_segs=6)
