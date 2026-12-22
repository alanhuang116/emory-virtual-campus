"""Two more pictures for the glass shader: a leaded window (light passing through) and the tree line that windows mirror."""
import numpy as np
from noise import fbm, grid, srgb


def _f(n, f, o, seed): return fbm(*grid(n), f, f, o, seed=seed) * .5 + .5


def stained(n=512, w=1.5, h=3.0, seed=5):
    """1.5 × 3 m, symmetrical about the middle: diamond quarries in pale tints, a chain of medallions in deep blue, ruby and green. Black = lead."""
    R = np.random.default_rng(seed); s = 2; N = n * s; x = np.abs((np.arange(N) + .5) / N - .5) * w; y = (np.arange(N) + .5) / N * h; X, Y = np.meshgrid(x, y); lead = np.zeros((N, N), bool); T = .0065
    a, b = X / .085 + Y / .13, X / .085 - Y / .13; ia, ib = np.floor(a).astype(int), np.floor(b).astype(int); fa, fb = a - ia, b - ib; k = 1 / np.hypot(1 / .085, 1 / .13); lead |= np.minimum(np.minimum(fa, 1 - fa), np.minimum(fb, 1 - fb)) * k < T / 2
    pal = np.array([[.80, .78, .62], [.72, .76, .66], [.62, .70, .74], [.84, .72, .48], [.74, .62, .60]]); r = R.random((256, 256)); idx = (r[ia & 255, ib & 255] * 5).astype(int); c = pal[idx] * (.75 + .4 * R.random((256, 256))[ib & 255, ia & 255])[..., None]
    deep = np.array([[.03, .07, .42], [.42, .03, .035], [.04, .24, .12], [.62, .38, .05], [.10, .16, .55], [.30, .06, .30]])
    P = 1.0; cy = (np.floor(Y / P) + .5) * P; row = np.floor(Y / P).astype(int); r = np.hypot(X, Y - cy); th = np.arctan2(Y - cy, X)
    for r0, r1, m, off in ((0, .07, 1, 3), (.07, .17, 8, 0), (.17, .27, 12, 1), (.27, .31, 24, 3)):
        q = (r >= r0) & (r < r1); a = (th / (2 * np.pi) + .5) * m; ia = np.floor(a).astype(int); col = deep[(ia * (2 if m > 8 else 1) + off + row) % 6] * (.7 + .6 * R.random(64)[(ia + row * 7) % 64])[..., None]; c[q] = col[q]
        fa = a - ia; lead |= q & (np.minimum(fa, 1 - fa) * 2 * np.pi * np.maximum(r, .02) / m < T / 2) & (m > 1); lead |= np.abs(r - r1) < T / 2
    bar = (r >= .31) & (X < .035); c[bar] = deep[(np.floor(Y / .11).astype(int)) % 4][bar]; lead |= (r >= .31) & ((np.abs(X - .035) < T / 2) | ((X < .035) & (np.abs((Y / .11) % 1) * .11 < T)))
    c = c * (.82 + .36 * _f(N, 24, 4, seed)[..., None]); c[lead] = 0; c = c.reshape(n, s, n, s, 3).mean((1, 3)); return srgb(np.clip(c, 0, 1))[::-1]


def trees(n=512, w=48.0, h=24.0, seed=9):
    """48 × 24 m of trees standing 24 m away, periodic. Red (linear): up to .7 leaves, denser = further inside the crown; .9 and more trunks and branches,
    which is what stays in winter. Green: how light the leaves are. The shader cuts red at a threshold that follows the season."""
    import cv2
    R = np.random.default_rng(seed); s = 2; N = n * s; X, Y = np.meshgrid((np.arange(N) + .5) / N * w, (np.arange(N) + .5) / N * h); den = np.zeros((N, N)); lum = np.full((N, N), .35); wood = np.zeros((N, N), np.uint8)
    fine = np.clip(.62 * _f(N, 128, 3, 3) + .38 * _f(N, 56, 3, 4), 0, 1); r = np.argsort(np.argsort(fine.ravel())).reshape(fine.shape) / fine.size; clump = _f(N, 26, 3, 5); clump = np.argsort(np.argsort(clump.ravel())).reshape(clump.shape) / clump.size
    def limb(x, y, a, L, t, k):
        x1, y1 = x + np.cos(a) * L, y + np.sin(a) * L
        px = t / w * N; ink = int(255 * min(1, .35 + .65 * px))
        for o in (-w, 0, w): cv2.line(wood, (int((x + o) / w * N * 16), int(y / h * N * 16)), (int((x1 + o) / w * N * 16), int(y1 / h * N * 16)), ink, max(1, int(round(px))), cv2.LINE_AA, 4)
        if k == 0 or y1 > h: return
        for _ in range(2 + (R.random() < .45)): limb(x1, y1, a + R.normal(0, .42) + .06 * (np.pi / 2 - a), L * R.uniform(.66, .86), t * .66, k - 1)
    for k in np.argsort(R.random(15)):
        x = k * w / 15 + R.uniform(-1.3, 1.3); H = R.uniform(11, 22); rw = H * R.uniform(.2, .3); y0 = H * R.uniform(.16, .28); limb(x, 0, np.pi / 2 + R.normal(0, .04), H * .26, R.uniform(.26, .46), 6); tone = R.uniform(.55, 1.0)
        dx = (X - x + w / 2) % w - w / 2; v = (Y - (y0 + H) / 2) / ((H - y0) / 2); u = dx / rw; d = 1 - np.sqrt(np.abs(u) ** 2.2 + np.abs(v) ** 2.4) + (clump - .5) * .75; inside = np.clip(d * 1.7, 0, 1); front = inside > den * .8; lit = tone * (.35 + .65 * clump) * (.62 + .38 * np.clip(v + .4, 0, 1)); lum = np.where((inside > .05) & front, lit, lum); den = np.maximum(den, inside)
    bush = np.clip((1.6 * clump + .9 - Y) * .9, 0, 1); lum = np.where(bush > den, .28 + .3 * clump, lum); den = np.maximum(den, bush)
    leaf = np.clip((den - r * .92) * 3.2 + .42, 0, 1) * (den > .02) * .7; lum = np.clip(lum * (.45 + 1.1 * r), 0, 1); m = wood / 255.0; A = np.maximum(leaf, m * .97); B = np.where((m > .4) & (leaf < .35), .2, lum); B[A < .02] = .3
    q = lambda a: a.reshape(n, s, n, s).mean((1, 3)); A, B = q(A), q(B); return srgb(np.dstack([A, B, B]))[::-1]


if __name__ == '__main__':
    import sys, cv2
    for name, a in (('stained', stained()), ('trees', trees())): cv2.imwrite(f'{sys.argv[1]}/{name}.png', (np.clip(a, 0, 1)[:, :, ::-1] * 255 + .5).astype(np.uint8))
