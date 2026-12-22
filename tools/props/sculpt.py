"""Shapes that are modelled rather than built: a signed field (negative inside) becomes meshes in several levels of detail."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import solid as S
from kit import *
from solid import smin, smax


def cap(x, y, z, a, b, ra, rb=None):
    """Distance to a round cone from a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float); rb = ra if rb is None else rb; d = b - a; l = d @ d; t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1] + (z - a[2]) * d[2]) / l, 0, 1); return np.sqrt((x - a[0] - d[0] * t) ** 2 + (y - a[1] - d[1] * t) ** 2 + (z - a[2] - d[2] * t) ** 2) - (ra + (rb - ra) * t)


def chain(x, y, z, pts, r, k=.02):
    """Round bars along a polyline, melted together."""
    r = np.broadcast_to(np.asarray(r, float), (len(pts),)); d = None
    for i in range(len(pts) - 1): c = cap(x, y, z, pts[i], pts[i + 1], r[i], r[i + 1]); d = c if d is None else smin(d, c, k) if k else np.minimum(d, c)
    return d


def ell(x, y, z, c, r, R=None):
    """Ellipsoid (approximate distance); R turns it."""
    p = np.stack([x - c[0], y - c[1], z - c[2]], -1); p = p if R is None else p @ np.asarray(R); r = np.asarray(r, float); k0 = np.sqrt(((p / r) ** 2).sum(-1)); k1 = np.sqrt(((p / r ** 2) ** 2).sum(-1)); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def disc(x, y, z, c, n, r, t):
    """Round plate about c, square to n, half thickness t."""
    a = (x - c[0]) * n[0] + (y - c[1]) * n[1] + (z - c[2]) * n[2]; return np.maximum(np.sqrt(np.maximum((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2 - a * a, 0)) - r, np.abs(a) - t)
def rbox(x, y, z, c, h, r, R=None):
    """Box with rounded edges; h = half sizes."""
    p = np.stack([x - c[0], y - c[1], z - c[2]], -1); p = p if R is None else p @ np.asarray(R); q = np.abs(p) - (np.asarray(h, float) - r); return np.sqrt((np.maximum(q, 0) ** 2).sum(-1)) + np.minimum(q.max(-1), 0) - r


def rot(ax, d):
    c, s = np.cos(np.radians(d)), np.sin(np.radians(d)); return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax], float)


def triplanar(m, k=1.):
    n = np.abs(face_normals(m.P)[0]); a = np.argmax(n, 1); u = np.array([[2, 1], [0, 2], [0, 1]])[a]; m.T = np.stack([np.take_along_axis(m.P, u[:, None, i:i + 1].repeat(4, 1), 2)[..., 0] for i in (0, 1)], 2) * k; return m


def streaks(m, k=1.):
    """One continuous mapping for cast metal: no seams, and the patina runs down the sides like rain marks."""
    m.T = np.stack([m.P[..., 0] + .22 * m.P[..., 1], m.P[..., 2] + .30 * m.P[..., 1]], 2) * k; return m


def levels(f, lo, hi, res, targets, mat, paint=None, uv=1., wn=.35, wrap=None):
    """targets = [(triangles, largest error in m), …]. paint(centres, normals) -> material ids, if it is not one material."""
    v, t = S.march(f, lo, hi, res); n = S.normals(f, v); m = np.full(len(t), mat) if paint is None else np.asarray(paint(v[t].mean(1), n[t].mean(1))); r = []
    for P, N, T, M in S.reduce(v, n, t, m, targets, wn): r.append((wrap or triplanar)(S.to_mesh(P, N, T, M), uv))
    return r
