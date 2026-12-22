"""Leaves and petals that no free scan covers, built from botanical outlines with the surface of a scanned leaf.

Tulip poplar (four lobes, notched tip), sweetgum (five-point star), American holly (spined margin), plus the bracts and petals
of dogwood, cherry, crape myrtle, azalea and southern magnolia.  Output joins the scans in .cache/vegetation/sprites.
"""
import os
import numpy as np, cv2
from scipy import ndimage as ndi

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); OUT = os.path.join(ROOT, '.cache/vegetation/sprites')
S = 512
rng = np.random.default_rng(7)


def spline(pts, closed=True, n=24):
    """Catmull-Rom through points; a third column of 1 marks a sharp corner."""
    P = np.array([p[:2] for p in pts], float); sharp = [len(p) > 2 and p[2] for p in pts]; m = len(P); out = []
    for i in range(m if closed else m - 1):
        p0, p1, p2, p3 = P[(i - 1) % m], P[i], P[(i + 1) % m], P[(i + 2) % m]
        t1 = (p2 - p1) * 0.9 if sharp[i] else (p2 - p0) * 0.5; t2 = (p2 - p1) * 0.9 if sharp[(i + 1) % m] else (p3 - p1) * 0.5
        for t in np.linspace(0, 1, n, endpoint=False):
            h = [2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, -2 * t**3 + 3 * t**2, t**3 - t**2]
            out.append(h[0] * p1 + h[1] * t1 + h[2] * p2 + h[3] * t2)
    return np.array(out)


def raster(poly, ss=4):
    im = np.zeros((S * ss, S * ss), np.uint8); cv2.fillPoly(im, [np.round(poly * ss * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    return cv2.resize(im, (S, S), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def to_px(p, scale, cx=S / 2, base=S - 70):
    p = np.asarray(p, float); return np.stack([cx + p[:, 0] * scale, base - p[:, 1] * scale], -1)


def stroke(a, p0, p1, w):
    cv2.line(a, tuple(int(v * 16) for v in p0), tuple(int(v * 16) for v in p1), 1.0, max(1, int(round(w))), cv2.LINE_AA, 4)


def height_to_normal(h, k):
    gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) * k; gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) * k
    n = np.dstack([-gx, gy, np.ones_like(h)]); return n / np.linalg.norm(n, axis=-1, keepdims=True)


def write(name, rgb, a, n):
    cv2.imwrite(os.path.join(OUT, name + '.png'), (np.dstack([np.clip(rgb, 0, 1)[..., ::-1], np.clip(a, 0, 1)]) * 255 + 0.5).astype(np.uint8))
    cv2.imwrite(os.path.join(OUT, name + '_n.png'), ((n[..., ::-1] * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8))


def noise(sigma, seed=0):
    r = np.random.default_rng(seed); x = ndi.gaussian_filter(r.standard_normal((S, S)), sigma, mode='wrap'); return (x / x.std()).astype(np.float32)


def leaf(name, outline, veins, petiole, color, seed, scale=330, serr=0.0, blade=(0, 1)):
    """veins: list of polylines in leaf units with a width; secondary veins branch off automatically."""
    r = np.random.default_rng(seed); poly = to_px(spline(outline), scale)
    if serr:  # fine teeth along the margin
        d = np.gradient(poly, axis=0); nn = np.stack([d[:, 1], -d[:, 0]], -1); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-6
        s = np.cumsum(np.linalg.norm(d, axis=1)); poly = poly + nn * (((s / 9.0) % 1.0)[:, None] - 0.5) * serr
    a = raster(poly); v = np.zeros((S, S), np.float32)
    for line, w in veins:
        q = to_px(line, scale)
        for i in range(len(q) - 1): stroke(v, q[i], q[i + 1], w)
        # side veins
        L = np.linalg.norm(np.diff(q, axis=0), axis=1).sum(); d = (q[-1] - q[0]) / max(np.linalg.norm(q[-1] - q[0]), 1e-3)
        for t in np.arange(0.12, 0.95, 0.10):
            for sgn in (-1, 1):
                p = q[0] + (q[-1] - q[0]) * (t + (0.03 if sgn > 0 else 0)); ang = np.radians(44 + r.uniform(-5, 5)) * sgn; c, s_ = np.cos(ang), np.sin(ang)
                e = np.array([d[0] * c - d[1] * s_, d[0] * s_ + d[1] * c]); stroke(v, p, p + e * L * 0.42 * (1.05 - 0.6 * t), max(1, w * 0.45))
    v = cv2.GaussianBlur(v, (0, 0), 1.1); vv = np.clip(v, 0, 1)
    q = to_px(petiole, scale); pet = np.zeros((S, S), np.float32)
    for i in range(len(q) - 1): stroke(pet, q[i], q[i + 1], 6)
    pet = cv2.GaussianBlur(pet, (0, 0), 0.8)
    col = np.array(color, np.float32); mott = 1 + 0.07 * noise(14, seed) + 0.05 * noise(3, seed + 1) + 0.03 * noise(1, seed + 2)
    rgb = col[None, None] * mott[..., None]; rgb = rgb * (1 - vv[..., None] * 0.2) + np.array([0.60, 0.70, 0.34], np.float32) * vv[..., None] * 0.2
    rgb = np.where(pet[..., None] * (1 - a[..., None]) > 0.2, np.array([0.55, 0.52, 0.25], np.float32), rgb)
    h = -vv * 1.0 + ndi.gaussian_filter(noise(6, seed + 3), 2) * 0.25
    write(name, rgb, np.maximum(a, pet), height_to_normal(cv2.GaussianBlur(h.astype(np.float32), (0, 0), 1.6), 0.45))


def mirror(half):
    """Right half listed from the base to the tip; returns the closed outline."""
    left = [(-p[0], *p[1:]) for p in half[::-1] if abs(p[0]) > 1e-6]; return list(half) + left


def jitter(half, r, amt):
    return [(p[0] * (1 + r.uniform(-amt, amt)), p[1] * (1 + r.uniform(-amt, amt) * 0.6), *p[2:]) for p in half]


def main():
    r = np.random.default_rng(3)
    for i in range(4):  # tulip poplar
        half = jitter([(0, 0), (0.16, -0.035), (0.36, 0.02), (0.56, 0.20, 1), (0.45, 0.36), (0.345, 0.50), (0.37, 0.66), (0.50, 0.93, 1), (0.30, 0.90), (0, 0.80)], r, 0.06)
        leaf(f'tulip_{i}', mirror(half), [([(0, 0), (0, 0.80)], 6), ([(0, 0.02), (0.52, 0.19)], 3.5), ([(0, 0.02), (-0.52, 0.19)], 3.5), ([(0, 0.34), (0.46, 0.88)], 3.5), ([(0, 0.34), (-0.46, 0.88)], 3.5)],
             [(0, 0.02), (0.02 * (i - 1), -0.10), (0.05 * (i - 1.5), -0.20)], (0.40, 0.55, 0.20), 20 + i, scale=400)
    for i in range(4):  # sweetgum star
        ang = [0, 52, 104]; tip = [0.92, 0.86, 0.66]; half = [(0, 0)]
        half += [(0.10, -0.06)]
        def at(a, rad): return (np.sin(np.radians(a)) * rad, 0.10 + np.cos(np.radians(a)) * rad)
        half += [(*at(128, 0.30),), (*at(104, tip[2]), 1), (*at(80, 0.31),), (*at(66, 0.52),), (*at(52, tip[1]), 1), (*at(37, 0.52),), (*at(26, 0.33),), (*at(13, 0.55),), (0, 0.10 + tip[0], 1)]
        half = [half[0]] + jitter(half[1:], r, 0.05)
        veins = [([(0, 0.05), (0, 0.98)], 5)] + [([(0, 0.05), at(s * a, t * 0.94)], 4) for a, t in zip(ang[1:], tip[1:]) for s in (1, -1)]
        leaf(f'gum_{i}', mirror(half), veins, [(0, 0.04), (0.02, -0.12), (0.04 * (i - 1.5), -0.24)], (0.36, 0.52, 0.18), 40 + i, scale=355, serr=3.0)
    for i in range(3):  # holly: leathery blade, five spines a side
        half = [(0, 0)]; n = 4
        for k in range(n):
            t = (k + 0.7) / (n + 0.2); w = 0.27 * np.sin(np.pi * min(t * 0.92 + 0.05, 1)) ** 0.7
            half += [(w * 0.74, t - 0.10), (w + 0.075, t + 0.02, 1)]
        half += [(0.05, 0.93), (0, 1.02, 1)]
        leaf(f'holly_{i}', mirror(jitter(half, r, 0.05)), [([(0, 0), (0, 0.97)], 6)], [(0, 0.02), (0, -0.07)], (0.20, 0.33, 0.14), 60 + i, scale=400)

    def petal(name, half, base, tipc, seed, scale=430, vein=0.10, edge=None):
        a = raster(to_px(spline(mirror(half)), scale, base=S - 30)); y = np.linspace(1, 0, S)[:, None] ** 0.8
        rgb = np.array(base, np.float32)[None, None] * (1 - y[..., None]) + np.array(tipc, np.float32)[None, None] * y[..., None]; rgb = np.repeat(rgb, S, 1) if rgb.shape[1] == 1 else rgb
        x = (np.arange(S) - S / 2) / S; yy = np.linspace(1, 0, S)[:, None]; lines = 0.5 + 0.5 * np.cos((x[None] / (0.18 + yy * 0.9)) * 95)
        rgb = rgb * (1 - vein * (lines ** 4)[..., None]) * (1 + 0.03 * noise(8, seed)[..., None])
        if edge is not None:
            d = ndi.distance_transform_edt(a > 0.5); m = np.exp(-d / 14) * (yy > 0.86) * (np.abs(x) < 0.13); rgb = rgb * (1 - m[..., None]) + np.array(edge, np.float32) * m[..., None]
        h = (lines ** 2 * 0.25 + noise(10, seed + 1) * 0.2).astype(np.float32); write(name, rgb, a, height_to_normal(cv2.GaussianBlur(h, (0, 0), 2), 0.7))
    # sRGB-coded colours: bracts and petals
    petal('dogwood_bract', [(0, 0), (0.10, 0.10), (0.30, 0.45), (0.40, 0.78), (0.28, 0.97), (0.10, 0.97), (0, 0.88)], (0.86, 0.90, 0.70), (0.96, 0.955, 0.92), 80, edge=(0.60, 0.42, 0.34))
    petal('cherry_petal', [(0, 0), (0.12, 0.10), (0.32, 0.45), (0.33, 0.78), (0.14, 0.98), (0.05, 0.99), (0, 0.90)], (0.93, 0.66, 0.74), (0.985, 0.90, 0.925), 81, vein=0.05)
    petal('azalea_petal', [(0, 0), (0.13, 0.15), (0.28, 0.50), (0.27, 0.80), (0.12, 0.98), (0, 1.0)], (0.80, 0.20, 0.45), (0.90, 0.42, 0.62), 82, vein=0.12)
    petal('magnolia_petal', [(0, 0), (0.16, 0.12), (0.30, 0.45), (0.33, 0.74), (0.20, 0.96), (0, 1.0)], (0.90, 0.88, 0.74), (0.965, 0.95, 0.89), 83, vein=0.04)
    # crape myrtle: crumpled fan with a frilled edge on a thin claw
    for i in range(2):
        th = np.linspace(-1.25, 1.25, 160); rad = 0.55 + 0.05 * np.sin(th * 9 + i) + 0.035 * np.sin(th * 23 + i * 2) + 0.02 * np.sin(th * 41)
        fan = np.stack([np.sin(th) * rad * 0.85, 0.35 + np.cos(th) * rad], -1); poly = np.concatenate([[[-0.02, 0.0], [-0.02, 0.34]], fan, [[0.02, 0.34], [0.02, 0.0]]]); a = raster(to_px(poly, 430, base=S - 30))
        c = noise(9, 90 + i) * 0.5 + noise(4, 92 + i) * 0.3; rgb = np.array((0.86, 0.36, 0.56), np.float32)[None, None] * (1 + 0.16 * c)[..., None]; write(f'crape_petal_{i}', rgb, a, height_to_normal(cv2.GaussianBlur(c.astype(np.float32), (0, 0), 1.5), 1.6))
    names = [f'tulip_{i}' for i in range(4)] + [f'gum_{i}' for i in range(4)] + [f'holly_{i}' for i in range(3)] + ['dogwood_bract', 'cherry_petal', 'azalea_petal', 'magnolia_petal', 'crape_petal_0', 'crape_petal_1']
    sheet = np.full((3 * 300, 6 * 300, 3), 60, np.uint8)
    for i, f in enumerate(names):
        im = cv2.resize(cv2.imread(os.path.join(OUT, f + '.png'), cv2.IMREAD_UNCHANGED), (300, 300), interpolation=cv2.INTER_AREA).astype(np.float32); a = im[..., 3:] / 255; y, x = i // 6 * 300, i % 6 * 300; sheet[y:y + 300, x:x + 300] = im[..., :3] * a + 60 * (1 - a)
    cv2.imwrite(os.path.join(ROOT, '.cache/vegetation/sprites_custom.jpg'), sheet)


if __name__ == '__main__':
    main()
