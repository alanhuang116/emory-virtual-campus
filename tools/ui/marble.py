"""Procedural Georgia marble for the interface: the coursed white, grey and pink ashlar of the Quad, and plain slabs.

Output (public/assets/ui/):
  ashlar.webp   2048 x 1152, tiles left-right; courses and blocks listed in src/ui/ashlar.json for the loading wall
  slab.webp     640 x 640, plain pale slab, tiles both ways
  course.webp   1024 x 48, pink string-course, tiles left-right
Nothing is taken from a photograph.  Run:  .cache/tools/venv/Scripts/python.exe -I -X utf8 tools/ui/marble.py
"""
import json, os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); OUT = f'{ROOT}/public/assets/ui'; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(1915)

def fbm(h, w, base, octaves=5, gain=0.55, seed=0):
    """Periodic value noise, zero mean, roughly unit range."""
    r = np.random.default_rng(seed); out = np.zeros((h, w)); amp = 1.0; tot = 0
    for o in range(octaves):
        c = max(2, int(base * 2 ** o)); ch = max(2, int(round(c * h / w))); g = r.standard_normal((ch, c))
        y, x = np.mgrid[0:h, 0:w]; out += amp * map_coordinates(g, [y * ch / h, x * c / w], order=3, mode='grid-wrap'); tot += amp; amp *= gain
    return out / tot

def streaks(h, w, seed, angle, length, width, warp):
    """Bedded marble: noise stretched along `angle` degrees (length and width of a streak in pixels), bent by a broad warp. 0..1."""
    r = np.random.default_rng(seed); a = np.deg2rad(angle); y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    bend = fbm(h, w, 3, 4, 0.5, seed + 3) * warp + fbm(h, w, 11, 3, 0.5, seed + 4) * warp * 0.22
    u = x * np.cos(a) + y * np.sin(a) + bend * 1.6; v = -x * np.sin(a) + y * np.cos(a) + bend; out = 0; amp = 1.0; tot = 0
    for o in range(5):
        g = r.standard_normal((512, 512)); k = 1.9 ** o
        out = out + amp * map_coordinates(g, [(v / (width / k)) % 512, (u / (length / k ** 0.75)) % 512], order=1, mode='grid-wrap'); tot += amp ** 2; amp *= 0.66
    out = out / np.sqrt(tot); return out

def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def shade(base, h, w, seed, angle, strength, grey):
    f = fbm(h, w, 6, 5, 0.6, seed); grain = gaussian_filter(np.random.default_rng(seed + 5).standard_normal((h, w)), 0.8) * 1.6
    s1 = streaks(h, w, seed + 20, angle, 420, 34, 34); s2 = streaks(h, w, seed + 40, angle + 6, 240, 11, 34)
    k = smooth(s1 + f * 0.8, 0.15, 2.1) * 0.62 + smooth(s2, 0.7, 2.6) * 0.34 * smooth(f + s1 * 0.5, -0.9, 1.0)      # soft bands plus a few fine dark threads
    k = np.clip(k * strength, 0, 1)[..., None]; c = np.array(base)[None, None, :] * (1 + (f * 0.012 + s2 * 0.006 + grain * 0.0075)[..., None])
    return c * (1 - k) + np.array(grey)[None, None, :] * k

# ---- Ashlar wall. Tints follow the wall of the Callaway Center: mostly white and pale grey, one block in eight pink.
W, H = 2048, 1152; img = np.zeros((H, W, 3)); blocks = []
GREYVEIN = (0.52, 0.545, 0.575); PINKVEIN = (0.71, 0.55, 0.49)
heights = []; y = 0
while y < H:
    c = int(rng.choice([48, 64, 80, 96], p=[0.2, 0.35, 0.3, 0.15])); c = min(c, H - y); c = c + (H - y - c) if 0 < H - y - c < 48 else c; heights.append((y, c)); y += c
big = {k: shade(b, 1152, 2048, s, a, st, g) for k, (b, s, a, st, g) in {
    'white': ((0.925, 0.925, 0.916), 11, -24, 0.34, GREYVEIN), 'pale': ((0.902, 0.904, 0.902), 31, 21, 0.52, GREYVEIN),
    'grey': ((0.862, 0.868, 0.874), 51, -31, 0.66, (0.46, 0.49, 0.53)), 'pink': ((0.908, 0.842, 0.806), 71, 12, 0.50, PINKVEIN)}.items()}
for y, c in heights:
    x = int(rng.integers(-120, 0)); first = True; edges = [0]
    while edges[-1] < W:
        bw = int(rng.integers(int(c * 1.3), int(c * 3.4))); e = edges[-1] + bw; edges.append(W if W - e < c else e)
    for x0, x1 in zip(edges[:-1], edges[1:]):
        kind = str(rng.choice(['white', 'pale', 'grey', 'pink'], p=[0.40, 0.30, 0.175, 0.125])); sy, sx = int(rng.integers(0, 1152 - c)), int(rng.integers(0, 2048 - (x1 - x0))); tex = big[kind]  # never across the edge of the slab
        yy = np.arange(c) + sy; xx = np.arange(x1 - x0) + sx
        if rng.random() < 0.5: xx = xx[::-1]
        b = tex[np.ix_(yy, xx)] * (1 + rng.normal(0, 0.011)); img[y:y + c, x0:x1] = b; blocks.append([x0, y, x1 - x0, c])
        # Thin joint, lit arris below and right of it.
        img[y:y + 1, x0:x1] *= 0.86; img[y:y + c, x0:x0 + 1] *= 0.88; img[y + 1:y + 2, x0:x1] *= 1.018; img[y + 1:y + c, x0 + 1:x0 + 2] *= 1.012
Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(f'{OUT}/ashlar.webp', quality=87, method=6)
json.dump({'w': W, 'h': H, 'blocks': blocks}, open(f'{ROOT}/src/ui/ashlar.json', 'w'), separators=(',', ':'))

# Cross-fade the edges so that the slab tiles although the vein wave is not periodic.
def tile(a, m, axis):
    a = np.moveaxis(a, axis, 0); n = a.shape[0]; t = np.linspace(0, 1, m)[:, None, None]; t = t * t * (3 - 2 * t); head = a[:m] * t + a[n - m:] * (1 - t); r = np.concatenate([head, a[m:n - m]]); return np.moveaxis(r, 0, axis)
slab = tile(tile(shade((0.940, 0.939, 0.933), 800, 800, 101, -24, 0.17, (0.60, 0.62, 0.65)), 160, 0), 160, 1)
Image.fromarray((np.clip(slab, 0, 1) * 255 + 0.5).astype(np.uint8)).save(f'{OUT}/slab.webp', quality=88, method=6)
course = tile(shade((0.888, 0.792, 0.748), 48, 1280, 201, 3, 0.75, (0.66, 0.48, 0.43)), 256, 1)
Image.fromarray((np.clip(course, 0, 1) * 255 + 0.5).astype(np.uint8)).save(f'{OUT}/course.webp', quality=90, method=6)
print(len(blocks), 'blocks', slab.shape, course.shape, {f: os.path.getsize(f'{OUT}/{f}') // 1024 for f in ('ashlar.webp', 'slab.webp', 'course.webp')}, 'KB')
