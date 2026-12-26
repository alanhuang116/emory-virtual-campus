"""A knitted cap for the cold, modelled round the head of whoever wears it, like the glasses.  Nobody in the library has one (one man's apart)."""
import cv2
import numpy as np

smooth = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
wrapped = lambda im, sy, sx: cv2.GaussianBlur(np.concatenate([im] * 3, 1), (0, 0), sigmaX=sx, sigmaY=sy)[:, im.shape[1]:2 * im.shape[1]]   # the second axis goes round


def cast(o, d, tri, far=True):
    """Distance along the rays o + t d to the triangles (n, 3, 3), the outermost (or the nearest) hit, nan where there is none."""
    out = np.full(len(d), np.nan); a, e1, e2 = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    for i in range(len(d)):
        h = np.cross(d[i], e2); det = (e1 * h).sum(1); ok = np.abs(det) > 1e-12; f = 1 / np.where(ok, det, 1); s = (o[i] if np.ndim(o) > 1 else o) - a; u = f * (s * h).sum(1); q = np.cross(s, e1); v = f * (q @ d[i]); t = f * (e2 * q).sum(1); k = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 1e-5)
        if k.any(): out[i] = t[k].max() if far else t[k].min()
    return out


def strip(P):
    """Rows of points (m, n, 3), the last of a row meeting its first → positions, normals that are smooth inside the strip, triangles."""
    m, n = P.shape[:2]; i = np.arange(m * n).reshape(m, n); a, b, c, d = i[:-1, :-1], i[:-1, 1:], i[1:, :-1], i[1:, 1:]; T = np.concatenate([np.stack([a, b, d], -1).reshape(-1, 3), np.stack([a, d, c], -1).reshape(-1, 3)]); V = P.reshape(-1, 3); f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V); [np.add.at(N, T[:, k], f) for k in range(3)]; N = N.reshape(m, n, 3)
    s = N[:, 0] + N[:, -1]; N[:, 0] = N[:, -1] = s
    for r in (0, -1):   # a row that is one point, as on the crown
        if np.ptp(P[r], axis=0).max() < 1e-6: N[r] = N[r].sum(0)
    N = N.reshape(-1, 3); T = T[np.linalg.norm(f, axis=1) > 1e-12]; return V, N / (np.linalg.norm(N, axis=1)[:, None] + 1e-12), T


def put(parts):
    """Strips (positions, normals, triangles, uv, which way is out) in one piece, all triangles facing outwards."""
    P, N, U, T, o = [], [], [], [], 0
    for V, n, t, uv, out in parts:
        if ((n * out).sum(1)).mean() < 0: n = -n; t = t[:, ::-1]
        P.append(V); N.append(n); U.append(uv); T.append(t + o); o += len(V)
    return dict(pos=np.concatenate(P), nrm=np.concatenate(N), uv=np.concatenate(U), tri=np.concatenate(T))


class Cap:
    """The skull, seen from its middle: how far out the wool lies in every direction.  Hair above the brim is pressed under it, what hangs down below stays."""
    FOLD = 0.047

    def __init__(self, P, tri, e, size=1.0):
        self.e, self.c = e, e + np.array([0, 0.012, -0.078]) * size; self.az, self.el = np.linspace(-np.pi, np.pi, 73)[:-1], np.radians(np.linspace(-44, 90, 45)); A, E = np.meshgrid(self.az, self.el); D = np.stack([np.cos(E) * np.sin(A), np.sin(E), np.cos(E) * np.cos(A)], -1); axes = np.array([0.0775, 0.0985, 0.1015]) * size
        egg = (np.abs(D / axes) ** 2.3).sum(-1) ** (-1 / 2.3); r = cast(self.c, D.reshape(-1, 3), P[tri]).reshape(E.shape); r = np.where(np.isnan(r), egg, r); r = np.clip(r, egg * 0.97, egg + 0.0075 * size); low = np.maximum(E, np.radians(-14)); R = wrapped(r.astype(np.float32), 3.2, 3.2); self.R = np.where(E < low, np.minimum(R, egg + 0.003), R); self.size = size

    def dir(self, P):
        d = P - self.c; r = np.linalg.norm(d, axis=-1); return np.arctan2(d[..., 0], d[..., 2]), np.arcsin(np.clip(d[..., 1] / np.maximum(r, 1e-6), -1, 1)), r

    def out(self, a, e):
        """Radius of the skull in a direction."""
        x = (np.asarray(a) + np.pi) / (2 * np.pi) * len(self.az); y = np.clip((np.asarray(e) - self.el[0]) / (self.el[-1] - self.el[0]), 0, 1) * (len(self.el) - 1); y0 = np.minimum(y.astype(int), len(self.el) - 2); x0 = np.floor(x).astype(int); fx, fy = x - x0, y - y0; n = len(self.az); g = lambda j, i: self.R[j, i % n]
        return (g(y0, x0) * (1 - fx) + g(y0, x0 + 1) * fx) * (1 - fy) + (g(y0 + 1, x0) * (1 - fx) + g(y0 + 1, x0 + 1) * fx) * fy

    def above(self, P):
        """Metres above the brim: it runs from the middle of the forehead over the tips of the ears to the nape."""
        return P[..., 1] - self.e[1] - (0.047 + 0.35 * (P[..., 2] - self.e[2] - 0.02)) * self.size

    def brim(self, a):
        """The elevation of the brim in the direction a."""
        E = np.radians(np.linspace(62, -43, 211)); d = np.stack([np.cos(E)[None] * np.sin(a)[:, None], np.tile(np.sin(E), (len(a), 1)), np.cos(E)[None] * np.cos(a)[:, None]], -1); s = self.above(self.c + d * self.out(np.repeat(a[:, None], len(E), 1), np.repeat(E[None], len(a), 0))[..., None]); i = np.argmax(s < 0, 1); i = np.where(i == 0, len(E) - 1, i); return E[i]

    def hidden(self, X):
        """Triangles that lie altogether under the wool."""
        return (self.above(X) > 0.013).all(-1)

    def press(self, P, hair):
        """Everything above the brim comes under the wool, and hair just below it comes out from there."""
        a, e, r = self.dir(P); s = self.above(P); rb = self.out(a, e); top = rb - 0.0028; k = np.where(hair, 0.42, 1.1); lim = np.where(s > 0, top, rb + 0.0035 + k * np.maximum(-s - 0.002, 0)); f = np.where(s > -0.075, np.minimum(1, lim / np.maximum(r, 1e-6)), 1.0); f = 1 - (1 - f) * smooth(-0.075, -0.05, s); return self.c + (P - self.c) * f[..., None]

    def wool(self, w, h):
        """The cap itself; w, h: size of its patch of the map (0 … 1)."""
        n = 36; a = np.linspace(-np.pi, np.pi, n + 1); b = self.brim(a); b[-1] = b[0]; b = np.interp(a, np.concatenate([a[:-1] - 2 * np.pi, a, a[1:] + 2 * np.pi]), np.convolve(np.pad(np.concatenate([b[:-1], b, b[1:]]), 2, 'edge'), [0.1, 0.2, 0.4, 0.2, 0.1], 'valid')); R = self.out(a, b); k = self.size
        at = lambda e, up: self.c + np.stack([np.cos(e) * np.sin(a), np.sin(e), np.cos(e) * np.cos(a)], -1) * (self.out(a, e) + up)[:, None]; fold = self.FOLD * k / R; u = np.linspace(0, 1, n + 1) * w; uv = lambda rows: np.stack([np.tile(u, (len(rows), 1)), np.repeat(np.array(rows)[:, None], n + 1, 1) * h], -1).reshape(-1, 2); wob = 0.0008 * np.sin(3 * a + 1) + 0.0006 * np.sin(5 * a)
        lip = [at(b + 0.05, np.full(n + 1, -0.016)), at(b + 0.02, np.full(n + 1, 0.0004)), at(b - 0.015, np.full(n + 1, 0.0030)), at(b + 0.002, 0.0062 + wob)]; face = [lip[-1]] + [at(b + fold * t, up + wob) for t, up in ((0.33, 0.0082), (0.68, 0.0085), (1.0, 0.0072))]; edge = [face[-1], at(b + fold * 1.045, np.full(n + 1, 0.0040))]
        top = [edge[-1]]; rows = 9
        for i in range(1, rows + 1):   # up to the crown, where the wool stands off a little and leans back
            t = i / rows; e = b + fold * 1.045; e = e + (np.pi / 2 - e) * t; g = smooth(0.25, 0.95, t); q = at(np.minimum(e, np.pi / 2 - (0 if i == rows else 1e-3)), 0.0042 + 0.0075 * g + 0.0015 * np.sin(2 * a + 0.7) * g * (1 - t)); q[:, 2] -= 0.007 * g; top.append(np.repeat(q.mean(0)[None], n + 1, 0) if i == rows else q)
        V = [0.0, 0.006, 0.014, 0.03, 0.11, 0.2, 0.27, 0.285]; sets = [(lip, V[:4], [0, -1.0, 0]), (face, V[3:7], None), (edge, V[6:8], [0, 1.0, 0]), (top, list(np.linspace(0.285, 1, rows + 1)), None)]; res = []
        for q, v, way in sets: P, N, T = strip(np.array(q)); res.append((P, N, T, uv(v), P - self.c if way is None else np.tile(way, (len(P), 1))))
        return put(res)


def cloth(w, h, ribs, hexa, seed=1):
    """A patch of knitted wool, w × h texels: colour, normal map (y up) and roughness.  ribs: how many round it."""
    x, y = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h); rng = np.random.default_rng(seed); n = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 0.8) * 1.6; soft = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 7) * 14
    p = x * ribs; f = np.abs(p - np.floor(p) - 0.5) * 2; ridge = np.sqrt(np.clip(1 - f ** 2, 0, 1)); v = 0.5 + 0.5 * np.cos(2 * np.pi * (y * h / 4.6 + 0.55 * f)); high = (1.9 * ridge + 0.55 * v * ridge + 0.12 * n).astype(np.float32); N = np.dstack([-np.gradient(high, axis=1) * 0.75, np.gradient(high, axis=0) * 0.75, np.ones_like(high)]); N /= np.linalg.norm(N, axis=-1, keepdims=True)
    c = np.array([int(hexa[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255; c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); c = c * ((0.60 + 0.34 * ridge + 0.06 * v) * np.exp(0.06 * n + 0.05 * soft))[..., None]; c = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055)
    return np.clip(c * 255 + 0.5, 0, 255).astype(np.uint8), np.clip(N * 127.5 + 127.5 + 0.5, 0, 255).astype(np.uint8), np.full((h, w), 0.93, np.float32)
