"""Modelling clay: signed distance parts with soft unions, meshed by marching cubes. Lengths in millimetres, Z forward, Y up, X left."""
import numpy as np, numba as nb
from scipy.interpolate import PchipInterpolator, CubicSpline

CONE, ELL, LOFT = 0, 1, 2

class Clay:
    """Parts are joined in order. bone = index used later for the skin weights, k = blend radius, cut = subtract."""
    def __init__(self): self.p, self.lofts, self.bones = [], [], []
    def _add(self, kind, data, k, bone, cut): r = np.zeros(24); r[0] = kind; r[1] = k; r[2] = -1 if cut else 1; r[3:3 + len(data)] = data; self.p.append(r); self.bones.append(bone); return self
    def cone(self, a, b, ra, rb, k=4, bone=0, flat=None, amount=1.0, cut=False):
        """Rounded cone from a to b; flat = direction in which its section is squeezed to `amount`."""
        a, b = np.array(a, float), np.array(b, float); f = np.zeros(3) if flat is None else np.array(flat, float)
        t = (b - a) / max(np.linalg.norm(b - a), 1e-9); f = f - t * f.dot(t); n = np.linalg.norm(f); f = f / n if n > 0 else f
        return self._add(CONE, [*a, *b, ra, rb, *f, amount], k, bone, cut)
    def ell(self, c, r, x=(1, 0, 0), z=(0, 0, 1), k=4, bone=0, cut=False):
        """Ellipsoid with radii r along its own x, y, z axes."""
        z = np.array(z, float); z /= np.linalg.norm(z); x = np.array(x, float); x -= z * x.dot(z); x /= np.linalg.norm(x); y = np.cross(z, x)
        return self._add(ELL, [*c, *x, *y, *z, *r], k, bone, cut)
    def loft(self, rows, k=4, bone=0, n=160, cut=False, origin=(0, 0)):
        """Body of sections in planes across a curve in the YZ plane: rows of (z, y, half width, up, down[, exponent])."""
        R = np.array([list(r) + [2.0] * (6 - len(r)) for r in rows], float); s = np.r_[0, np.cumsum(np.hypot(np.diff(R[:, 0]), np.diff(R[:, 1])))]; t = np.linspace(0, s[-1], n)
        c = np.stack([CubicSpline(s, R[:, i])(t) if i < 2 else PchipInterpolator(s, R[:, i])(t) for i in range(6)], 1); c[:, 0] += origin[0]; c[:, 1] += origin[1]
        self.lofts.append(c); return self._add(LOFT, [len(self.lofts) - 1], k, bone, cut)
    def pack(self):
        L = np.zeros((max(1, len(self.lofts)), 160, 6))
        for i, c in enumerate(self.lofts): L[i] = c
        return np.array(self.p), L

@nb.njit(fastmath=True, cache=True)
def _part(r, L, x, y, z):
    kind = int(r[0])
    if kind == CONE:
        ax, ay, az = r[3], r[4], r[5]; bx, by, bz = r[6] - ax, r[7] - ay, r[8] - az; ra, rb = r[9], r[10]; px, py, pz = x - ax, y - ay, z - az
        if r[14] != 1.0:  # squeeze: stretch space along the flat direction
            f = (px * r[11] + py * r[12] + pz * r[13]) * (1.0 / r[14] - 1.0); px += r[11] * f; py += r[12] * f; pz += r[13] * f
        l2 = bx * bx + by * by + bz * bz; rr = ra - rb; a2 = l2 - rr * rr; il2 = 1.0 / l2; yy = px * bx + py * by + pz * bz; zz = yy - l2
        qx, qy, qz = px * l2 - bx * yy, py * l2 - by * yy, pz * l2 - bz * yy; x2 = qx * qx + qy * qy + qz * qz; y2 = yy * yy * l2; z2 = zz * zz * l2; kk = np.sign(rr) * rr * rr * x2
        if np.sign(zz) * a2 * z2 > kk: d = np.sqrt(x2 + z2) * il2 - rb
        elif np.sign(yy) * a2 * y2 < kk: d = np.sqrt(x2 + y2) * il2 - ra
        else: d = (np.sqrt(x2 * a2 * il2) + yy * rr) * il2 - ra
        return d * (0.5 + 0.5 * r[14]) if r[14] < 1 else d
    if kind == ELL:
        px, py, pz = x - r[3], y - r[4], z - r[5]; u = (px * r[6] + py * r[7] + pz * r[8]) / r[15]; v = (px * r[9] + py * r[10] + pz * r[11]) / r[16]; w = (px * r[12] + py * r[13] + pz * r[14]) / r[17]
        k0 = np.sqrt(u * u + v * v + w * w); k1 = np.sqrt((u / r[15]) ** 2 + (v / r[16]) ** 2 + (w / r[17]) ** 2); return k0 * (k0 - 1.0) / k1 if k1 > 1e-9 else -min(r[15], min(r[16], r[17]))
    C = L[int(r[3])]; n = C.shape[0]; best = 1e18; bi = 0; bt = 0.0
    for i in range(n - 1):
        ux, uy = C[i + 1, 0] - C[i, 0], C[i + 1, 1] - C[i, 1]; t = ((z - C[i, 0]) * ux + (y - C[i, 1]) * uy) / (ux * ux + uy * uy + 1e-12); t = 0.0 if t < 0 else (1.0 if t > 1 else t)
        dx, dy = z - C[i, 0] - ux * t, y - C[i, 1] - uy * t; d = dx * dx + dy * dy
        if d < best: best = d; bi = i; bt = t
    i = bi; t = bt; ux, uy = C[i + 1, 0] - C[i, 0], C[i + 1, 1] - C[i, 1]; l = np.sqrt(ux * ux + uy * uy) + 1e-12; ux /= l; uy /= l
    dz, dy = z - (C[i, 0] + (C[i + 1, 0] - C[i, 0]) * t), y - (C[i, 1] + (C[i + 1, 1] - C[i, 1]) * t); along = dz * ux + dy * uy; v = dy * ux - dz * uy; h = abs(x)
    w = C[i, 2] + (C[i + 1, 2] - C[i, 2]) * t; up = C[i, 3] + (C[i + 1, 3] - C[i, 3]) * t; dn = C[i, 4] + (C[i + 1, 4] - C[i, 4]) * t; e = C[i, 5] + (C[i + 1, 5] - C[i, 5]) * t
    b = up if v > 0 else dn; w = max(w, 0.05); b = max(b, 0.05); q = (abs(h / w) ** e + abs(v / b) ** e) ** (1.0 / e); m = np.sqrt(h * h + v * v)
    d = (q - 1.0) * min(w, b) if q < 1e-3 else m * (1.0 - 1.0 / q)
    return np.sqrt(d * d + along * along) if d > 0 else (abs(along) if abs(along) > -d else d) if abs(along) > 1e-6 else d

@nb.njit(fastmath=True, cache=True)
def _field(P, L, x, y, z):
    f = 1e9
    for j in range(P.shape[0]):
        d = _part(P[j], L, x, y, z); k = P[j, 1]
        if P[j, 2] > 0: h = max(k - abs(f - d), 0.0) / k; f = min(f, d) - h * h * h * k / 6.0
        else: d = -d; h = max(k - abs(f - d), 0.0) / k; f = max(f, d) + h * h * h * k / 6.0
    return f

@nb.njit(parallel=True, fastmath=True, cache=True)
def field(P, L, pts):
    o = np.empty(len(pts))
    for i in nb.prange(len(pts)): o[i] = _field(P, L, pts[i, 0], pts[i, 1], pts[i, 2])
    return o

@nb.njit(parallel=True, fastmath=True, cache=True)
def _grid(P, L, x0, y0, z0, h, nx, ny, nz):
    o = np.empty((nx, ny, nz), np.float32)
    for i in nb.prange(nx):
        for j in range(ny):
            for k in range(nz): o[i, j, k] = _field(P, L, x0 + i * h, y0 + j * h, z0 + k * h)
    return o

@nb.njit(parallel=True, fastmath=True, cache=True)
def parts(P, L, pts):
    """Distance of every point to every single part."""
    o = np.empty((len(pts), P.shape[0]))
    for i in nb.prange(len(pts)):
        for j in range(P.shape[0]): o[i, j] = _part(P[j], L, pts[i, 0], pts[i, 1], pts[i, 2])
    return o

def grad(P, L, p, e=0.4):
    g = np.stack([field(P, L, p + d) - field(P, L, p - d) for d in np.eye(3) * e], 1); return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-12)

def mesh(clay, lo, hi, h=1.0):
    """Marching cubes in the box lo…hi (start at x = 0 for one half with a clean cut), vertices settled on the surface."""
    from skimage.measure import marching_cubes
    P, L = clay.pack(); lo, hi = np.array(lo, float), np.array(hi, float); n = np.ceil((hi - lo) / h).astype(int) + 1; g = _grid(P, L, *lo, h, *n); v, f, _, _ = marching_cubes(g, 0.0); v = v * h + lo
    cut = v[:, 0] < lo[0] + 1e-4
    for _ in range(3): d = field(P, L, v)[:, None]; n = grad(P, L, v); n[cut, 0] = 0; v = v - n * d
    v[cut, 0] = lo[0]; return v, f
