"""Detail textures for the props, generated from filtered periodic noise (no photographs).
Layer = RGBA: albedo factor (0.5 = unchanged), normal x, normal y, roughness offset (0.5 = none). Writes .cache/props/tex/*.png and public/assets/props/detail.ktx2."""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from scipy import ndimage as nd
from materials import LAYERS
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.join(ROOT, ".cache", "props", "tex"); N = 256


def noise(seed, lo, hi, ax=1., ay=1., p=1.):
    """Periodic band-passed noise; lo..hi in cycles per tile, ax/ay stretch the grain."""
    r = np.random.default_rng(seed); f = np.fft.fftfreq(N) * N; fx, fy = np.meshgrid(f * ax, f * ay); k = np.hypot(fx, fy); w = np.where((k >= lo) & (k <= hi), 1 / np.maximum(k, 1) ** p, 0); w[0, 0] = 0
    a = np.fft.ifft2(np.fft.fft2(r.normal(size=(N, N))) * w).real; return a / a.std()


def blur(a, s): return nd.gaussian_filter(a, s, mode="wrap")
def cells(seed, n):
    """Distance to the nearest and second nearest of n periodic random points."""
    r = np.random.default_rng(seed); p = r.random((n, 2)) * N; q = np.concatenate([p + np.array([i, j]) * N for i in (-1, 0, 1) for j in (-1, 0, 1)]); from scipy.spatial import cKDTree
    g = np.stack(np.meshgrid(np.arange(N), np.arange(N)), 2).reshape(-1, 2); d, i = cKDTree(q).query(g, 2); return d[:, 0].reshape(N, N), d[:, 1].reshape(N, N), (i[:, 0] % n).reshape(N, N)


def pack(name, alb, h, rough, k):
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; l = np.sqrt(gx * gx + gy * gy + 1); alb = alb / alb.mean()
    im = np.stack([alb * .5, -gx / l * .5 + .5, -gy / l * .5 + .5, rough * .5 + .5], 2); im = np.clip(np.round(im * 255), 0, 255).astype(np.uint8); cv2.imwrite(os.path.join(OUT, name + ".png"), cv2.cvtColor(im, cv2.COLOR_RGBA2BGRA)); return im


def build():
    os.makedirs(OUT, exist_ok=True); r = {}
    g = noise(1, 3, 90, 1, .10, .55); g2 = noise(2, 1, 12, 1, .22, .8); crack = np.clip(-noise(3, 6, 60, 1, .05, .4) - 1.5, 0, 2); r["wood"] = pack("wood", np.clip(1 + .085 * g + .10 * g2 - .30 * crack, .25, 2), g * .4 - crack * 1.6, .06 * g2, .26)
    g = noise(5, 2, 70, 1, .07, .5); crack = np.clip(-noise(6, 3, 40, 1, .035, .5) - 1.25, 0, 2); r["timber"] = pack("timber", np.clip(1 + .16 * g + .16 * noise(7, 1, 6, 1, .3, 1) - .5 * crack, .2, 2), g * .6 - crack * 3, .05 * g, .38)
    f, m = noise(10, 20, 120, p=.2), noise(11, 1, 9, p=1.2); d, _, _ = cells(12, 210); pore = np.clip(1.6 - d, 0, 1.6) * (np.random.default_rng(13).random(210)[cells(12, 210)[2]] > .45); r["concrete"] = pack("concrete", np.clip(1 + .045 * f + .045 * m - .20 * pore, .3, 2), .25 * f + .3 * m - 2.2 * blur(pore, .6), .05 * m, .16)
    d1, d2, c = cells(20, 90); fac = blur(np.minimum(d2 - d1, 9) / 9, 1.2); tilt = np.random.default_rng(21).normal(size=(90, 2)); r["rock"] = pack("rock", np.clip(1 + .13 * noise(22, 30, 128, p=.1) + .1 * noise(23, 2, 12, p=1) + .12 * tilt[c, 0] * .5, .4, 2), 2.6 * fac + 1.2 * noise(24, 4, 60, p=.9), .04 * noise(25, 5, 60), .30)
    v = 1 - np.abs(noise(30, 1, 7, 1, .55, 1.3) + .35 * noise(31, 5, 40, p=1)); v = np.clip(v - .72, 0, 1) / .28; r["marble"] = pack("marble", np.clip(1 + .035 * noise(32, 1, 8, p=1.2) - .10 * blur(v, 1.2) + .02 * noise(33, 40, 128, p=0), .5, 1.6), .15 * noise(34, 10, 90, p=.4), .05 * noise(35, 2, 20), .05)
    sc = np.zeros((N, N)); rr = np.random.default_rng(40)
    for _ in range(46): x, y, a, l = rr.random() * N, rr.random() * N, rr.normal(0, .5), rr.random() * 34 + 6; t = np.arange(0, l, .5); np.add.at(sc, ((y + t * np.sin(a)).astype(int) % N, (x + t * np.cos(a)).astype(int) % N), rr.random() * .6)
    sc = np.clip(blur(sc, .5), 0, 1); r["coat"] = pack("coat", np.clip(1 + .07 * noise(41, 1, 8, p=1.1) + .22 * sc, .5, 2), .3 * noise(42, 18, 50, p=.2) - .4 * sc, .10 * noise(43, 1, 14, p=.9) + .15 * sc, .05)
    d1, d2, c = cells(50, 1150); s = np.random.default_rng(51).random(1150)[c]; r["zinc"] = pack("zinc", 1 + .030 * (s - .5) + .026 * noise(52, 1, 6, p=1), .16 * noise(53, 10, 60), .05 * (s - .5) + .045 * noise(54, 1, 9, p=1), .05)      # spangle of about 1 cm, hardly visible
    b = noise(60, 1, 10, p=1.1); r["bronze"] = pack("bronze", np.clip(1 + .20 * b + .05 * noise(61, 20, 90, p=.3), .4, 2), .5 * noise(62, 6, 40, p=.7), .14 * b, .12)
    y, x = np.mgrid[0:N, 0:N]; w = np.where(((x // 4) + (y // 4)) % 2, np.abs(np.sin(np.pi * x / 4)), np.abs(np.sin(np.pi * y / 4))); r["cloth"] = pack("cloth", 1 + .10 * (w - .64) + .05 * noise(70, 1, 10, p=1), blur(w, .7) * 1.3, 0 * w, .22)
    r["plastic"] = pack("plastic", 1 + .05 * noise(80, 1, 10, p=1), .5 * noise(81, 25, 90, p=.2), .08 * noise(82, 1, 12, p=1), .09)
    hx, hy = (x % 16) - 8 + .5, (y % 16) - 8 + .5; hx2, hy2 = ((x + 8) % 16) - 8 + .5, ((y + 8) % 16) - 8 + .5; h = np.minimum(np.hypot(hx, hy), np.hypot(hx2, hy2)); hole = np.clip((4.1 - h) / 1.2, 0, 1); r["perf"] = pack("perf", np.clip(1 - .93 * hole, .02, 2), -2.0 * blur(hole, .8), .1 * hole, .25)
    d1, d2, c = cells(90, 420); r["soil"] = pack("soil", np.clip(.6 + .9 * np.random.default_rng(91).random(420)[c] * np.clip(d2 - d1, 0, 3) / 2 + .1 * noise(92, 8, 90, p=.4), .15, 2), 1.4 * np.minimum(d2 - d1, 5) + noise(93, 5, 60), 0 * d1, .35)
    assert list(r) == LAYERS; cv2.imwrite(os.path.join(OUT, "_sheet.jpg"), np.concatenate([np.concatenate([cv2.cvtColor(np.repeat(np.roll(r[k], 64, 0)[..., i:i + 1], 3, 2), cv2.COLOR_RGB2BGR) if i == 0 else cv2.cvtColor(np.dstack([r[k][..., 1], r[k][..., 2], np.full((N, N), 230, np.uint8)]), cv2.COLOR_RGB2BGR) for i in (0, 1)], 0) for k in LAYERS], 1))
    subprocess.run(["node", os.path.join(ROOT, "tools", "ktx.mjs"), os.path.join(ROOT, "public", "assets", "props", "detail.ktx2"), *[os.path.join(OUT, k + ".png") for k in LAYERS], "--linear", "--uastc", "2"], check=True)


if __name__ == "__main__": build()
