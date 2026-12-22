"""Roof surfaces of one building from the half-metre lidar raster (2018, USGS, public domain), for massing.py.

`segment` cuts the raster along height jumps, on a grid parallel to the building's walls; `outline` turns a piece into a tidy polygon; `fit` decides by least squares
whether a piece is a flat, a hipped or a gabled roof and returns eave, slope and the height of a flat top. Nothing here is guessed: the shape with the smallest error wins."""
import math
import cv2, numpy as np, rasterio, shapely, shapely.ops
from rasterio import features
from scipy import ndimage as ndi
from shapely.geometry import Polygon, shape
from skimage.segmentation import watershed

RES, PAD = .5, 6
K3, K5 = np.ones((3, 3), np.uint8), np.ones((5, 5), np.uint8)


def ring(r):
    """Counter-clockwise, without the closing point, short jogs and points in line."""
    r = np.asarray(r, float)[:, :2]; r = r[:-1] if len(r) > 1 and np.allclose(r[0], r[-1]) else r
    if (np.roll(r[:, 1], -1) * r[:, 0] - np.roll(r[:, 0], -1) * r[:, 1]).sum() < 0: r = r[::-1]
    while len(r) > 3:
        a, b = r - np.roll(r, 1, 0), np.roll(r, -1, 0) - r; la, lb = np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1); s = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / np.maximum(la * lb, 1e-9)
        k = np.flatnonzero((lb < .15) | (s < .02))
        if not len(k): break
        r = np.delete(r, k[0], 0)
    return r


class Grid:
    """Labels 0 … n−1 (−1 outside the outline) and heights in the frame of the building."""

    def __init__(self, poly, ang, z, box=(-620, 960)):
        self.poly, self.c, self.s = poly, math.cos(ang), math.sin(ang); x0, y0, x1, y1 = shapely.transform(poly, self.local).bounds; self.x0, self.y0 = x0 - PAD * RES, y0 - PAD * RES
        W, H = int((x1 - x0) / RES) + 2 * PAD + 1, int((y1 - y0) / RES) + 2 * PAD + 1; X, Y = np.meshgrid(self.x0 + (np.arange(W) + .5) * RES, self.y0 + (np.arange(H) + .5) * RES); w = self.world(np.c_[X.ravel(), Y.ravel()]); wx, wy = w[:, 0].reshape(X.shape), w[:, 1].reshape(X.shape)
        i, j = np.floor((box[1] - wy) / RES).astype(int), np.floor((wx - box[0]) / RES).astype(int); ok = (i >= 0) & (i < z.shape[0]) & (j >= 0) & (j < z.shape[1]); h = np.full(X.shape, np.nan, np.float32); h[ok] = z[i[ok], j[ok]]
        self.wx, self.wy, self.mask, self.h = wx, wy, shapely.contains_xy(poly, wx, wy), h; self.lab = np.where(self.mask, 0, -1); self.n = 1

    def local(self, p): return np.c_[p[:, 0] * self.c + p[:, 1] * self.s, p[:, 1] * self.c - p[:, 0] * self.s]
    def world(self, p): return np.c_[p[:, 0] * self.c - p[:, 1] * self.s, p[:, 0] * self.s + p[:, 1] * self.c]

    def at(self, p):
        """Labels below world points; −1 outside."""
        q = self.local(np.atleast_2d(p)); i, j = np.floor((q[:, 1] - self.y0) / RES).astype(int), np.floor((q[:, 0] - self.x0) / RES).astype(int); ok = (i >= 0) & (j >= 0) & (i < self.lab.shape[0]) & (j < self.lab.shape[1]); r = np.full(len(q), -1); r[ok] = self.lab[i[ok], j[ok]]; return r

    def height(self, p):
        """Lidar heights at world points (nearest cell of the raster)."""
        q = self.local(np.atleast_2d(p)); return self.h[np.clip(np.floor((q[:, 1] - self.y0) / RES).astype(int), 0, self.h.shape[0] - 1), np.clip(np.floor((q[:, 0] - self.x0) / RES).astype(int), 0, self.h.shape[1] - 1)]


def segment(poly, ang, z, tiled=None, level=1.3):
    """Pieces of roof between height jumps of more than about 1.4 m; None if the lidar saw too little of the building.
    tiled(G): mask of the cells that the aerial photograph shows in tile red, they never share a piece with a flat roof. level: rims closer than this are one roof."""
    G = Grid(poly, ang, z); m, h = G.mask, G.h; inner = cv2.erode(m.astype(np.uint8), K3).astype(bool); good = inner & np.isfinite(h)
    if good.sum() < 60: good = m & np.isfinite(h)
    if good.sum() < 40 or good.sum() < .1 * m.sum(): return None
    G.seen = good; k = ndi.distance_transform_edt(~good, return_distances=False, return_indices=True); G.h = h = cv2.medianBlur(h[k[0], k[1]].astype(np.float32), 5); E = cv2.dilate(h, K3) - cv2.erode(h, K3); mk, n = ndi.label((E < 1.4) & m)
    if n: size = np.bincount(mk.ravel(), minlength=n + 1); size[0] = 0; mk[size[mk] < 60] = 0
    if not mk.any(): mk = m.astype(np.int32)
    lab = watershed(E, mk, mask=m)
    while True:                                                         # pieces whose rims are level with each other belong together
        d, a, b = [], [], []
        for p, q, u, v in ((lab[:, :-3], lab[:, 3:], h[:, :-3], h[:, 3:]), (lab[:-3], lab[3:], h[:-3], h[3:])): s = (p != q) & (p > 0) & (q > 0); a.append(np.minimum(p, q)[s]); b.append(np.maximum(p, q)[s]); d.append(np.abs(u - v)[s])
        a, b, d = np.concatenate(a), np.concatenate(b), np.concatenate(d); key = a.astype(np.int64) * 100000 + b; best = None
        for u in np.unique(key):
            s = key == u; e = float(np.median(d[s]))
            if s.sum() >= 4 and e < level and (best is None or e < best[0]): best = (e, int(u // 100000), int(u % 100000))
        if best is None: break
        lab[lab == best[2]] = best[1]
    most = 14 + int(poly.area / 1500); G.tile = np.zeros(m.shape, bool)
    if tiled is not None:                                               # red parts of at least 45 m² and 2.5 m across
        r = tiled(G) & m; r = cv2.morphologyEx(cv2.medianBlur(r.astype(np.uint8), 5), cv2.MORPH_CLOSE, K5); r = cv2.morphologyEx(r, cv2.MORPH_OPEN, K5) & m; c, n = ndi.label(r); size = np.bincount(c.ravel(), minlength=n + 1) * RES * RES; size[0] = 0; r = size[c] > 45; share = r.sum() / max(m.sum(), 1); hole, n = ndi.label(m & ~r); size = np.bincount(hole.ravel(), minlength=n + 1) * RES * RES; size[0] = 1e9
        thin = ndi.distance_transform_edt(np.pad(m & ~r, 1))[1:-1, 1:-1] * RES; wide = np.zeros(n + 1); np.maximum.at(wide, hole.ravel(), thin.ravel()); small = (size < 30) | (wide < 1.6); small[0] = False; r |= small[hole] & (cv2.dilate(r.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0)
        if share > .06: lab = np.where(m, lab * 2 + r, 0); G.tile = r
    ids = [i for i in np.unique(lab) if i]                              # ragged borders: the majority within 2.5 m
    if len(ids) > 1: V = np.stack([cv2.boxFilter((lab == i).astype(np.float32), -1, (5, 5)) for i in ids]); lab = np.where(m, np.array(ids)[V.argmax(0)], 0)
    for _ in range(4):
        ids = [i for i in np.unique(lab) if i]; area = {i: (lab == i).sum() * RES * RES for i in ids}; thin = {i: cv2.distanceTransform(np.pad((lab == i).astype(np.uint8), 1), cv2.DIST_L2, 5).max() * RES for i in ids}; kill = [i for i in ids if area[i] < 18 or thin[i] < 1.4]
        if len(ids) - len(kill) > most: kill += sorted((i for i in ids if i not in kill), key=area.get)[:len(ids) - len(kill) - most]
        kill = [i for i in kill if i != max(ids, key=area.get)]
        if not kill: break
        lab = watershed(E, np.where(np.isin(lab, kill), 0, lab), mask=m)
    ids = sorted((i for i in np.unique(lab) if i), key=lambda i: float(np.median(h[lab == i]))); G.lab = np.full(lab.shape, -1); G.n = len(ids)
    for k, i in enumerate(ids): G.lab[lab == i] = k
    return G


def rectify(r):
    """Edges within 15 degrees of the axes become parallel to them; r in the frame of the building."""
    r = ring(r); n = len(r); L = []
    for i in range(n):
        p, q = r[i], r[(i + 1) % n]; d = np.abs(q - p); k = 0 if d[1] < .27 * d[0] else 1 if d[0] < .27 * d[1] else 2; ln = float(np.hypot(*d)); v = (p + q)[1 - k] / 2 if k < 2 else 0.
        if L and k < 2 and L[-1][0] == k and abs(L[-1][1] - v) < .8: o = L[-1]; o[1] = (o[1] * o[2] + v * ln) / (o[2] + ln); o[2] += ln; o[4] = q
        else: L.append([k, v, ln, p, q])
    if len(L) > 2 and L[0][0] == L[-1][0] < 2 and abs(L[0][1] - L[-1][1]) < .8: b = L.pop(); a = L[0]; a[1] = (a[1] * a[2] + b[1] * b[2]) / (a[2] + b[2]); a[3] = b[3]
    out = []
    for A, B in zip(L, L[1:] + L[:1]):
        p = B[3]
        if A[0] == 2 and B[0] == 2: out.append(p)
        elif A[0] == B[0]: out += [(p[0], A[1]), (p[0], B[1])] if A[0] == 0 else [(A[1], p[1]), (B[1], p[1])]
        elif A[0] + B[0] == 1: out.append((B[1], A[1]) if A[0] == 0 else (A[1], B[1]))
        else:                                                           # an axis and a slanting line
            S, O = (A, B) if A[0] < 2 else (B, A); d = O[4] - O[3]; t = (S[1] - O[3][1 - S[0]]) / (d[1 - S[0]] or 1e-9); x = O[3] + d * t; out.append(x if np.hypot(*(x - p)) < 1.5 else p)
    g = Polygon(out) if len(out) > 2 else None; return g if g is not None and g.is_valid and abs(g.area / Polygon(r).area - 1) < .1 else Polygon(r).buffer(0)


def outline(G, k):
    """Polygons of piece k in world coordinates. It reaches half a metre below its higher neighbours, so that nothing gapes."""
    if G.n == 1: return [G.poly]
    cells = G.lab == k; u = cells.astype(np.uint8); g = cells | (cv2.dilate(u, K3).astype(bool) & (G.lab > k)) | (cv2.dilate(u, np.ones((7, 7), np.uint8)).astype(bool) & ~G.mask); T = rasterio.Affine(RES, 0, G.x0, 0, RES, G.y0); X, Y = np.meshgrid(G.x0 + (np.arange(g.shape[1]) + .5) * RES, G.y0 + (np.arange(g.shape[0]) + .5) * RES); out = []
    for s, v in features.shapes(g.astype(np.uint8), g, transform=T):
        if not v: continue
        q = shape(s).buffer(0)
        for q in getattr(q, 'geoms', [q]):
            if q.area < 12: continue
            keep = []
            for h in q.interiors:
                H = Polygon(h); b = shapely.contains_xy(H, X, Y)
                if (b & (G.lab >= 0) & (G.lab < k)).sum() * RES * RES > 40 or (b & (G.lab < 0)).sum() * RES * RES > 12: keep.append(H)
            q = rectify(Polygon(q.exterior).simplify(.8).exterior.coords)
            for H in keep: q = q.difference(rectify(H.simplify(.8).exterior.coords))
            out.append(q)
    if not out: return []
    w = shapely.transform(shapely.unary_union(out), G.world).intersection(G.poly).buffer(0); w = w.buffer(-.35, join_style='mitre').buffer(.35, join_style='mitre').intersection(G.poly)
    return [q for q in getattr(w, 'geoms', [w]) if q.geom_type == 'Polygon' and q.area > 10]


def cut(poly):
    """Polygons with courtyards → simple ones, by straight cuts through the courtyards: [(polygon, [cut segments])]."""
    todo, out = [(poly, [])], []
    while todo:
        p, cuts = todo.pop(); holes = [h for h in p.interiors if Polygon(h).area > 12]; p = Polygon(p.exterior, holes)
        if not holes or len(cuts) > 6: out.append((Polygon(p.exterior), cuts)); continue
        c = Polygon(holes[0]).centroid; best = None; r = ring(p.exterior.coords); d = np.roll(r, -1, 0) - r; e = d[np.argmax(np.hypot(*d.T))]; e = e / np.hypot(*e)
        for a in (e, np.array([-e[1], e[0]])):
            l = shapely.LineString([(c.x - a[0] * 900, c.y - a[1] * 900), (c.x + a[0] * 900, c.y + a[1] * 900)]); w = p.intersection(l)
            if best is None or w.length < best[0]: best = (w.length, l, w)
        parts = [q for q in shapely.ops.split(p, best[1]).geoms if q.area > 5]; seg = [np.array(s.coords) for s in getattr(best[2], 'geoms', [best[2]])]
        if len(parts) < 2: out.append((Polygon(p.exterior), cuts)); continue
        todo += [(q, cuts + seg) for q in parts]
    return out


def distance(P, a, b):
    d = b - a; t = np.clip(((P - a) @ d) / max(d @ d, 1e-9), 0, 1); return np.hypot(*(P - a - t[:, None] * d).T)


def on_cut(a, b, cuts): return any(distance(np.array([a, (a + b) / 2, b]), s[0], s[-1]).max() < .05 for s in cuts)


def gables(r):
    """Edges of ring r that can carry a gable: short, between two square corners."""
    n = len(r); d = np.roll(r, -1, 0) - r; ln = np.hypot(*d.T); d = d / ln[:, None]; cr = lambda i, j: d[i][0] * d[j][1] - d[i][1] * d[j][0]
    return [i for i in range(n) if cr((i - 1) % n, i) > .9 and cr(i, (i + 1) % n) > .9 and ln[i] < 24 and ln[i] < min(ln[i - 1], ln[(i + 1) % n]) * 1.35]


def fit(r, P, h, fixed=(), abut=(), tile=False):
    """Best roof over ring r for lidar points P (n, 2) with heights h. fixed: edges that carry no slope (cuts), abut: edges at a higher wall. Tiled roofs are never flat.
    → dict(flat, z, tan, cap, speed, rms): z = eave of a slope, cap = distance from the eave at which the roof turns flat."""
    n = len(r); D = np.stack([distance(P, r[i], r[(i + 1) % n]) for i in range(n)]); z = float(np.median(h)); clip = lambda e: float(np.sqrt(np.mean(np.minimum(np.abs(e), 3.) ** 2))); flat = clip(h - z)
    short = gables(r); sets = {(): 1.}
    if short: sets[tuple(short)] = 1.12; [sets.setdefault((i,), 1.14) for i in short[:6]]
    if abut: sets[tuple(sorted(abut))] = 1.08
    if abut and short: sets[tuple(sorted(set(abut) | set(short)))] = 1.16
    best = None
    for s, tax in sets.items():
        on = [i for i in range(n) if i not in s and i not in fixed]
        if not on: continue
        t = D[on].min(0); top = float(np.quantile(t, .995))
        if top < 1: continue
        for f in (1., .7, .5, .34):
            x = np.minimum(t, top * f); w = np.ones(len(x))
            for _ in range(5): A = np.c_[np.ones(len(x)), x] * np.sqrt(w)[:, None]; e, k = np.linalg.lstsq(A, h * np.sqrt(w), rcond=None)[0]; res = h - e - k * x; w = 1 / (1 + (res / .5) ** 2)
            q = clip(res) * tax * (1 if f == 1 else 1.1)
            if (.22 if tile else .15) < k < (1. if tile else 1.6) and (best is None or q < best[0]): best = (q, float(e), float(k), None if f == 1 else top * f, s, clip(res))
    if best is None and tile and (on := [i for i in range(n) if i not in fixed and i not in abut]): t = D[on].min(0); e = float(np.median(h - .4 * t)); best = (0, e, .4, None, tuple(abut), clip(h - e - .4 * t))
    if best is None or not tile and (flat < .4 or best[0] > .8 * flat): return dict(flat=True, z=z, rms=flat)
    sp = np.ones(n); sp[list(best[4]) + list(fixed)] = 0; return dict(flat=False, z=best[1], tan=best[2], cap=best[3], speed=sp, rms=best[5])
