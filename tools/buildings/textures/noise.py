"""Tileable noise for the building textures. All fields are periodic on the unit square; numba keeps 2048² under a second."""
import numpy as np
from numba import njit, prange


@njit(cache=True)
def _h(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 16)) * 2246822519) & 0xFFFFFFFF
    return (h ^ (h >> 15)) & 0xFFFFFFFF


@njit(parallel=True, cache=True, fastmath=True)
def perlin(u, v, pu, pv, seed):
    """Gradient noise at (u, v) in lattice units, periodic with integers pu, pv. Range about -0.7…0.7, scaled to ±1."""
    H, W = u.shape
    out = np.empty((H, W), np.float32)
    for j in prange(H):
        for i in range(W):
            x = u[j, i]; y = v[j, i]
            x0 = int(np.floor(x)); y0 = int(np.floor(y)); fx = x - x0; fy = y - y0
            s = fx * fx * fx * (fx * (fx * 6 - 15) + 10); t = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
            r = 0.0
            for dy in range(2):
                for dx in range(2):
                    a = _h((x0 + dx) % pu, (y0 + dy) % pv, seed) * 1.4629180792671596e-09  # 2π / 2³²
                    g = np.cos(a) * (fx - dx) + np.sin(a) * (fy - dy)
                    r += g * (s if dx else 1 - s) * (t if dy else 1 - t)
            out[j, i] = r * 1.45
    return out


@njit(parallel=True, cache=True, fastmath=True)
def worley(u, v, pu, pv, seed):
    """Distance to the nearest and second nearest feature point, and an id 0…1 of the nearest cell."""
    H, W = u.shape
    f1 = np.empty((H, W), np.float32); f2 = np.empty((H, W), np.float32); cid = np.empty((H, W), np.float32)
    for j in prange(H):
        for i in range(W):
            x = u[j, i]; y = v[j, i]; x0 = int(np.floor(x)); y0 = int(np.floor(y)); a = 9.0; b = 9.0; c = 0
            for dy in range(-1, 2):
                for dx in range(-1, 2):
                    h = _h((x0 + dx) % pu, (y0 + dy) % pv, seed)
                    px = x0 + dx + (h & 0xFFFF) / 65536.0 - x; py = y0 + dy + (h >> 16) / 65536.0 - y
                    d = px * px + py * py
                    if d < a: b = a; a = d; c = _h(h & 0xFFFF, h >> 16, seed + 7)
                    elif d < b: b = d
            f1[j, i] = np.sqrt(a); f2[j, i] = np.sqrt(b); cid[j, i] = c / 4294967296.0
    return f1, f2, cid


def grid(n, m=None):
    """Pixel-centre coordinates x (right) and y (up; row 0 is the top) on the unit square."""
    m = m or n
    x = (np.arange(m, dtype=np.float32) + .5) / m; y = 1 - (np.arange(n, dtype=np.float32) + .5) / n
    return np.meshgrid(x, y)


def fbm(x, y, fx, fy, octaves=4, gain=.5, seed=0, ridged=False):
    s = np.zeros_like(x); a = 1.0; tot = 0
    for o in range(octaves):
        n = perlin(x * (fx << o), y * (fy << o), fx << o, fy << o, seed + 31 * o)
        s += a * (1 - 2 * np.abs(n) if ridged else n); tot += a; a *= gain
    return s / tot


def clouds(n, lo, slope, seed):
    """Soft clouds without any direction: white noise whose waves fall off as frequency ** -slope, none longer than 1/lo of the square. Lattice noise shows upright and level lines once it is enlarged."""
    w = np.fft.rfft2(np.random.default_rng(seed).standard_normal((n, n))); f = np.hypot(np.fft.fftfreq(n)[:, None] * n, np.fft.rfftfreq(n)[None] * n); f[0, 0] = 1
    a = np.fft.irfft2(w * f ** -slope / (1 + (lo / f) ** 6), (n, n)); return ((a - a.mean()) / a.std()).astype(np.float32)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def lin(c):
    c = np.asarray(c, np.float32); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb(l):
    l = np.clip(l, 0, 1); return np.where(l <= .0031308, l * 12.92, 1.055 * np.power(l, 1 / 2.4) - .055)


def blur(a, sigma):
    """Wrap-around gaussian blur, sigma in pixels."""
    import cv2
    k = int(max(3, np.ceil(sigma * 6)) // 2 * 2 + 1); p = k // 2
    b = np.pad(a, [(p, p), (p, p)] + [(0, 0)] * (a.ndim - 2), mode='wrap')
    return cv2.GaussianBlur(b.astype(np.float32), (k, k), sigma)[p:-p, p:-p]


def normal_from_height(h, metres_per_px):
    """Tangent-space normal from a height field in metres (y up, row 0 on top)."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * metres_per_px); dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / (2 * metres_per_px)
    n = np.dstack([-dx, -dy, np.ones_like(h)]); return n / np.linalg.norm(n, axis=2, keepdims=True)


def save(path, img):
    import cv2
    im = np.clip(np.round(np.asarray(img) * 255), 0, 255).astype(np.uint8)
    if im.ndim == 3: im = im[:, :, [2, 1, 0] + ([3] if im.shape[2] == 4 else [])]
    cv2.imwrite(str(path), im)
