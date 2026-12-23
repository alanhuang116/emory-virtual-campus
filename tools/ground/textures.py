"""Detail textures of the ground: twelve tileable layers made from CC0 scans (docs/credits/ground.md), each with colour, height and normal.
Colours are stored relative to the layer's own mean (mean = 0.22 linear), low frequencies are removed so that tiling does not show, and the
shader multiplies by the true albedo.  Output: .cache/ground/tex/build/{c,n}_<i>_<name>.png, then `node tools/ktx.mjs` packs two array textures.
python textures.py [layer names]"""
import glob, os, subprocess, sys
import numpy as np, cv2, numba as nb
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gcommon import *
from ktxsplit import split

SRC, LEAF = os.path.join(WORK, "tex", "src"), os.path.join(ROOT, ".cache", "vegetation", "src"); BUILD = os.path.join(WORK, "tex", "build"); N = 1024; MID = .22
LAYERS = ["lawn", "straw", "soil", "concrete", "asphalt", "clay", "gravel", "bark", "setts", "scatter", "litter", "aggregate"]
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 0, None) ** (1 / 2.4) - .055)


def rd(d, *names):
    for n in names:
        f = glob.glob(os.path.join(SRC, d, n))
        if f: a = cv2.imread(f[0], cv2.IMREAD_UNCHANGED); a = a[..., :3][..., ::-1] if a.ndim == 3 else a; return a.astype(np.float32) / (65535 if a.dtype == np.uint16 else 255)
    raise SystemExit(f"{d}: none of {names}")
def scan(d):
    c = lin(rd(d, "*Color.jpg", "diff.jpg")); h = rd(d, "*Displacement.jpg", "disp.jpg"); n = rd(d, "*NormalGL.jpg", "nor.jpg") * 2 - 1; h = h[..., 0] if h.ndim == 3 else h; return c, h, np.stack([n[..., 0], -n[..., 1]], -1)
blur = lambda a, s: np.stack([ndi.gaussian_filter(a[..., k], s, mode="wrap") for k in range(a.shape[-1])], -1) if a.ndim == 3 else ndi.gaussian_filter(a, s, mode="wrap")
def flat(c, s, keep=.15): m = c.mean((0, 1)); l = blur(c, s); return c / np.maximum(l, 1e-4) * m * (l / m) ** keep  # keep a little of the slow variation
def grey(c, k): l = c.mean(-1, keepdims=True); return l + (c - l) * k
def contrast(c, k): m = c.mean((0, 1)); return m * (np.maximum(c, 1e-4) / m) ** k
def norm01(h, lo=1, hi=99): a, b = np.percentile(h, [lo, hi]); return np.clip((h - a) / (b - a + 1e-9), 0, 1)
def slope(h, k): return np.stack([(np.roll(h, 1, 1) - np.roll(h, -1, 1)) * .5 * k, (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * .5 * k], -1)
down = lambda a, n=N: cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA) if a.shape[0] != n else a
def fbm(n, beta, seed, lo=0): r = np.random.default_rng(seed); f = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.rfftfreq(n)[None] ** 2; a = np.where(f > (lo / n) ** 2, np.maximum(f, 1e-9) ** (-beta / 2), 0); z = np.fft.irfft2(np.fft.rfft2(r.standard_normal((n, n))) * a, (n, n)); return (z / z.std()).astype(np.float32)


def quilt(a, seed, n=2048, w=256, o=48):
    """Tileable field of sand grain, sewn from joint-free parts of the paving scan's slabs."""
    g = a.mean(-1) if a.ndim == 3 else a; r = np.random.default_rng(seed); band = [(10, 334), (352, 674), (694, 1016), (1036, 1358), (1377, 1699), (1717, 2038)]; B = []
    for y0, y1 in band:
        m = g[y0:y1].mean(0); d = m - ndi.gaussian_filter1d(m, 25, mode="wrap"); j = np.where(d < -4 * np.median(np.abs(d)))[0]; j = np.unique(np.r_[0, j, a.shape[1]]); k = np.where(np.diff(j) > w + o + 16)[0]; B += [(y0, y1, j[i] + 6, j[i + 1] - 6) for i in k]
    S = w + o; f = np.minimum(np.arange(S) + 1, S - np.arange(S)) / (o + 1); f = np.clip(f, 0, 1); W = (np.minimum.outer(f, f)[..., None] ** 2).astype(np.float32); out = np.zeros((n, n, a.shape[2] if a.ndim == 3 else 1), np.float32); sw = np.zeros((n, n, 1), np.float32); A = a if a.ndim == 3 else a[..., None]
    for y in range(0, n, w):
        for x in range(0, n, w): b = B[r.integers(len(B))]; v = r.integers(b[0], b[1] - S + 1); u = r.integers(b[2], b[3] - S + 1); t = A[v:v + S, u:u + S]; t = t / t.mean((0, 1)); t = t[::r.choice([-1, 1]), ::r.choice([-1, 1])]; ix = np.ix_(np.arange(y, y + S) % n, np.arange(x, x + S) % n); out[ix] += t * W; sw[ix] += W
    return out / sw

@nb.njit(cache=True)
def seam(e):
    """Cheapest way down through the error image e (rows x columns): column of the cut in every row."""
    h, w = e.shape; c = e.copy()
    for y in range(1, h):
        for x in range(w): m = c[y - 1, x]; m = min(m, c[y - 1, x - 1]) if x > 0 else m; m = min(m, c[y - 1, x + 1]) if x < w - 1 else m; c[y, x] += m
    out = np.empty(h, np.int64); x = int(np.argmin(c[-1])); out[-1] = x
    for y in range(h - 2, -1, -1):
        b = x
        for q in (x - 1, x + 1):
            if 0 <= q < w and c[y, q] < c[y, b]: b = q
        x = b; out[y] = x
    return out
def sew(a, ok, seed, n=2048, w=150, o=46, tries=50, turns=8):
    """Tileable field sewn from pieces of a scan (channels: 0-2 colour, 3 height, 4-5 slope), also turned and mirrored, along cuts where they agree best; ok = mask of the pixels that may be used."""
    r = np.random.default_rng(seed); m = n // w; size = n / m; at = [int(round(i * size)) for i in range(m + 1)]; S = max(np.diff(at)) + o; var = a[..., :4].var((0, 1)); src = []; out = np.zeros((n, n, a.shape[2]), np.float32); done = np.zeros((n, n), bool); used = np.zeros((8, 2, 0))
    for k in range(8):
        b, q = (a[:, ::-1] * np.float32([1, 1, 1, 1, -1, 1]), ok[:, ::-1]) if k & 1 else (a, ok)
        if k & 2: b, q = b[::-1] * np.float32([1, 1, 1, 1, 1, -1]), q[::-1]
        if k & 4: b, q = b.transpose(1, 0, 2)[..., [0, 1, 2, 3, 5, 4]], q.T
        I = cv2.integral(np.ascontiguousarray(~q).astype(np.uint8)); g = np.argwhere(I[S:, S:] - I[:-S, S:] - I[S:, :-S] + I[:-S, :-S] == 0); src.append((b, g[g.max(1) < min(q.shape) - S]))
    print("places", len(src[0][1])); last = []
    for j in range(m):
        for i in range(m):
            y0, x0 = at[j], at[i]; hh, ww = at[j + 1] - y0 + o, at[i + 1] - x0 + o; ix = np.ix_(np.arange(y0, y0 + hh) % n, np.arange(x0, x0 + ww) % n); old, had = out[ix], done[ix]; best = None
            for _ in range(tries):
                k = int(r.integers(turns)); b, g = src[k]; v, u = g[r.integers(len(g))]; t = b[v:v + hh, u:u + ww]; e = ((t[..., :4] - old[..., :4]) ** 2 / var).sum(-1) * had; H, W = b.shape[:2]; cx, cy = u + ww / 2, v + hh / 2
                if k & 4: cx, cy, H, W = cy, cx, W, H
                if k & 2: cy = H - cy
                if k & 1: cx = W - cx
                near = min((np.hypot(cx - p[0], cy - p[1]) for p in last[-60:]), default=1e9); q = e.sum() / max(had.sum(), 1) * (1 + 2 * max(0, 1 - near / S))
                if best is None or q < best[0]: best = q, t, e, (cx, cy)
            _, t, e, c = best; last.append(c); keep = np.zeros((hh, ww), bool)  # keep = what stays of the older pieces
            if had[:, :o].mean() > .9: c = seam(e[:, :o].astype(np.float64)); keep[:, :o] |= np.arange(o)[None] < c[:, None]
            if had[:o].mean() > .9: c = seam(e[:o].T.astype(np.float64)); keep[:o] |= np.arange(o)[:, None] < c[None]
            if had[:, -o:].mean() > .9: c = seam(e[:, -o:].astype(np.float64)); keep[:, -o:] |= np.arange(o)[None] > c[:, None]
            if had[-o:].mean() > .9: c = seam(e[-o:].T.astype(np.float64)); keep[-o:] |= np.arange(o)[:, None] > c[None]
            f = ndi.gaussian_filter((keep & had).astype(np.float32), .8)[..., None]; f[~had] = 0; out[ix] = old * f + t * (1 - f); done[ix] = True
    return out


def lawn(): c, h, n = scan("Grass004"); return grey(contrast(flat(c, 60), 1.3), .7), norm01(blur(h, .8)), n * .9
def soil():
    c, h, n = scan("dirt_floor"); g, gh, gn = scan("Ground067"); m = np.clip(fbm(2048, 1.6, 5, 2) * .8 + .1, 0, 1)[..., None]; c = flat(c, 60) / c.mean((0, 1)); g = flat(g, 40) / g.mean((0, 1)); return c * (1 - m) + g * m, norm01(norm01(h) * (1 - m[..., 0]) + norm01(gh) * m[..., 0]), n * (1 - m) + gn * m
def concrete():
    """Old broom-finished sidewalk: streaks run down the image (across the walk), sand, small pits with dirt in them."""
    c, h, n = scan("Concrete048"); p, ph, pn = scan("concrete_pavement"); c = np.rot90(flat(c, 60, .1)); h, n = np.rot90(h), np.rot90(n); n = np.stack([n[..., 1], -n[..., 0]], -1); c = c / c.mean((0, 1)); t = quilt(p, 1); g = fbm(2048, .25, 3); r = np.random.default_rng(6); pit = ndi.gaussian_filter((r.random((2048, 2048)) < .0011).astype(np.float32), 1.6, mode="wrap") * 14; pit = np.clip(pit * (1 + .8 * fbm(2048, .9, 13, 4)), 0, 1)
    a = contrast(grey(c, .8), 1.5); a = a / blur(a, 70) ** .8 * (.25 + .75 * grey(t, .6)) * (1 + .06 * g[..., None]) * (1 - .55 * pit[..., None]); return a, norm01(norm01(h) * .5 + t.mean(-1) * .5 + g * .06 - pit * .5), n * .8 + slope(t.mean(-1) - pit * .7, 1.4)
def asphalt():
    """Old street: light and dark stones of 3 to 12 mm in worn mastic, sewn from the parts of the scan without cracks."""
    c, h, n = scan("asphalt_02"); c = flat(c, 45, .0); hp = h - blur(h, 14); low = ndi.gaussian_filter(h - blur(h, 40), 3, mode="wrap"); deep = low < np.percentile(low, 3.5); l, k = ndi.label(ndi.binary_dilation(deep, iterations=4)); size = ndi.sum(deep, l, range(1, k + 1)); long = np.isin(l, np.flatnonzero(size > 500) + 1); sat = c.max(-1) - c.min(-1) > .16
    rough = np.sqrt(blur(hp ** 2, 18)); soft = rough < np.percentile(rough, 18)
    ok = ~(ndi.binary_dilation(long | sat, iterations=7) | ndi.binary_erosion(soft, iterations=6)); print("asphalt usable", round(float(ok.mean()), 2)); a = sew(np.dstack([c / c.mean((0, 1)), hp / hp.std(), n]).astype(np.float32), ok, 4, turns=4); col = grey(a[..., :3], .8); g = blur(col.mean(-1), 9)[..., None]; return contrast(col / g, 1.15), norm01(a[..., 3] - blur(a[..., 3], 10), .5, 99.5), a[..., 4:] - np.dstack([blur(a[..., 4], 12), blur(a[..., 5], 12)])  # only what is smaller than 2 cm: the pieces show as rows otherwise
def aggregate():
    """Concrete whose skin has worn away: sand and river gravel stand out of the paste."""
    c, h, n = scan("concrete_pavement"); c = flat(c, 60, .0); hp = h - blur(h, 10); g = c.mean(-1); e = blur(g, 5); ok = np.ones(g.shape, bool); band = [(0, 12), (332, 354), (672, 696), (1014, 1038), (1356, 1380), (1697, 1719), (2036, 2048)]
    for y0, y1 in band: ok[y0:y1] = False
    for (_, y0), (y1, _) in zip(band[:-1], band[1:]): m = g[y0:y1].mean(0); d = m - ndi.gaussian_filter1d(m, 25, mode="wrap"); j = np.where(d < -4 * np.median(np.abs(d)))[0]; [ok.__setitem__((slice(y0, y1), slice(max(q - 6, 0), q + 7)), False) for q in j]
    a = sew(np.dstack([c / c.mean((0, 1)), hp / hp.std(), n]).astype(np.float32), ok, 5); col = a[..., :3]; dark = 1 - col.mean(-1) / blur(col.mean(-1), 9); return contrast(col, 1.25), norm01(a[..., 3] + 1.5 * blur(np.abs(dark), 1.5) / .1, .5, 99.5), a[..., 4:] * 1.5
def bark():
    """Shredded bark mulch: the shapes of a chip scan, coloured by their brightness from black-brown to grey-brown."""
    c, h, n = scan("wood_chip_path"); g = flat(c, 70, .2) @ np.array([.45, .40, .15]); g /= g.mean(); t = norm01(g, 1, 99.3); pal = np.array([[.016, .010, .007], [.046, .027, .017], [.085, .051, .033], [.125, .083, .057], [.175, .128, .094]]); k = t ** .85 * 4; i = np.clip(k.astype(int), 0, 3); f = (k - i)[..., None]; col = pal[i] * (1 - f) + pal[i + 1] * f; col *= (1 + .10 * fbm(2048, 1.2, 41, 6))[..., None]; hp = h - blur(h, 60); return col, norm01(norm01(hp) * .7 + t * .3), n * 1.2
def clay():
    """Face of a wire-cut paver: sandy grain, small pits, darker flashed clouds.  The pattern of bricks is drawn by the shader."""
    c, h, n = scan("red_laterite_soil_stones"); p, _, _ = scan("concrete_pavement"); g = fbm(2048, .5, 7), fbm(2048, 1.7, 8, 6); t = quilt(p, 2).mean(-1); a = (1 + .10 * g[0] + .10 * g[1]) * (.45 + .55 * t); a = np.clip(a, .3, 1.8); col = np.stack([a, a * (1 - .03 * g[1]), a * (1 - .05 * g[1])], -1); return col, norm01(t * .7 + g[0] * .06), slope(blur(t + g[0] * .05, .8), 1.6)
def gravel(): c, h, n = scan("Gravel035"); return contrast(flat(c, 80), .95), norm01(h), n * .9
def setts(): c, h, n = scan("PavingStones046"); return flat(c, 200), norm01(h), n


def stamps(names, px):
    """Single leaves cut from the scans: list of (colour, alpha, height) with the stem side left as scanned."""
    out = []
    for nme, size in names:
        g = lambda k: cv2.imread(glob.glob(os.path.join(LEAF, nme, f"*_{k}.png"))[0], cv2.IMREAD_UNCHANGED).astype(np.float32); c = g("Color")[..., :3][..., ::-1]; c = lin(c / (65535 if c.max() > 300 else 255)); a = g("Opacity"); a = a[..., 0] if a.ndim == 3 else a; a /= a.max(); d = g("Displacement"); d = d[..., 0] if d.ndim == 3 else d; d /= d.max()
        l, k = ndi.label(ndi.binary_closing(a > .4, iterations=6)); box = ndi.find_objects(l); big = max((s[0].stop - s[0].start) * (s[1].stop - s[1].start) for s in box)
        for i, s in enumerate(box):
            if (s[0].stop - s[0].start) * (s[1].stop - s[1].start) < big * .15: continue
            m = a[s] * (l[s] == i + 1); f = size * px / max(m.shape); q = lambda v: cv2.resize(v, None, fx=f, fy=f, interpolation=cv2.INTER_AREA); al = q(m); out.append((q(c[s] * m[..., None]) / np.maximum(al, 1e-3)[..., None], np.clip(al, 0, 1), q(d[s])))
    return out
def paste(C, H, T, st, x, y, ang, scale, tint, t, lift, curl, rng, shade=.45, sr=5):
    """Lay one leaf UNDER everything already there (T > 0), so the leaf with the lowest threshold is always on top; upper leaves shade the lower ones."""
    c, a, d = st; h, w = a.shape; L = int(np.hypot(h, w) * scale) + 4; M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, scale); M[:, 2] += L / 2 - np.array([w / 2, h / 2]); wp = lambda v: cv2.warpAffine(v, M, (L, L), flags=cv2.INTER_LINEAR); a = wp(a); 
    if a.max() < .3: return
    c = wp(c); d = wp(d); n = C.shape[0]; ix = np.arange(int(x) - L // 2, int(x) - L // 2 + L) % n; iy = np.arange(int(y) - L // 2, int(y) - L // 2 + L) % n; g = np.ix_(iy, ix); free = T[g] <= 0; hit = (a > .5) & free
    if not hit.any(): return
    up = (~free).astype(np.float32); sh = 1 - shade * cv2.GaussianBlur(up, (0, 0), sr); u = np.linspace(-1, 1, L); X, Y = np.meshgrid(u, u); k = rng.normal(0, 1, 2); bend = 1 + .10 * (X * k[0] + Y * k[1]); v = c * (tint * bend[..., None] * sh[..., None]); C[g] = np.where(hit[..., None], v, C[g]); H[g] = np.where(hit, lift + d * .25 + curl * (X * k[0] + Y * k[1]) * .3, H[g]); T[g] = np.where(hit, t, T[g])
def pose(st, r, flat=.45):
    """The same leaf seen as it lies: tipped about a random axis (narrower), one half in the light and the other in shade."""
    c, a, d = st; h, w = a.shape; k = r.uniform(flat, 1); L = int(np.hypot(h, w)) + 2; t = r.uniform(0, 360); M = cv2.getRotationMatrix2D((w / 2, h / 2), t, 1); M[:, 2] += L / 2 - np.array([w / 2, h / 2]); M[0] = (M[0] - [0, 0, L / 2]) * k + [0, 0, L / 2]; wp = lambda v: cv2.warpAffine(v, M, (L, L), flags=cv2.INTER_AREA)
    x = np.linspace(-1, 1, L, dtype=np.float32)[None]; curl = r.normal(0, .35) + (1 - k) * r.choice([-1, 1]) * .9; al = wp(a); return wp(c) * (1 + np.clip(curl * x, -.5, .5))[..., None], al, np.clip(wp(d) * .4 + .5 + curl * x * .5 + abs(curl) * x * x * .6, 0, 2)
def scatter():
    """Fallen leaves of all sizes, some curled: alpha = 1 - threshold, so `alpha > 1 - density` shows whole leaves at any density."""
    r = np.random.default_rng(11); n = 2048; px = n / 2.4; S = stamps([("LeafSet030", .13), ("LeafSet030", .10), ("LeafSet012", .12), ("LeafSet028", .10), ("LeafSet027", .09), ("LeafSet007", .08)], px); C = np.zeros((n, n, 3), np.float32); H = np.zeros((n, n), np.float32); T = np.zeros((n, n), np.float32); K = 3000
    for i in range(K):
        t = (i + 1) / K; c, a, d = pose(S[r.integers(len(S))], r); g = c.mean(-1, keepdims=True); c = g + (c - g) * r.uniform(.45, .95); size = np.clip(np.exp(r.normal(-.18, .34)), .38, 1.55); paste(C, H, T, (c, a, d), r.uniform(0, n), r.uniform(0, n), r.uniform(0, 360), size, r.uniform(.6, 1.25) * np.array([1, r.uniform(.90, 1.02), r.uniform(.85, 1.1)]), t, 1 - t, .25, r)
    i = ndi.distance_transform_edt(T <= 0, return_distances=False, return_indices=True); C = C[i[0], i[1]]; A = np.where(T > 0, 1 - T * .98, 0); C = blur(C, .5); return C, A, slope(blur(H, 1.2), 2.4)
def twig(C, H, T, r, n, px, t, lift):
    """A thin branch: a bent line with bark shading and side shoots, laid under everything that is there already."""
    L = r.uniform(.10, .55) * px; m = 24; a = r.uniform(0, 2 * np.pi) + np.cumsum(r.normal(0, .07, m)); p = np.cumsum(np.c_[np.cos(a), np.sin(a)] * L / m, 0) + r.uniform(0, n, 2); w0 = r.uniform(.0022, .0055) * px; todo = [(p, w0)]
    for k in r.integers(5, m - 3, r.integers(0, 4)): b = a[k] + r.choice([-1, 1]) * r.uniform(.5, 1.0) + np.cumsum(r.normal(0, .08, 9)); todo.append((p[k] + np.cumsum(np.c_[np.cos(b), np.sin(b)] * L / m * .8, 0), w0 * .55))
    col = np.array([.17, .12, .085]) * r.uniform(.5, 1.5) * np.array([1, r.uniform(.92, 1.05), r.uniform(.85, 1.15)])
    for q, w in todo:
        lo = np.floor(q.min(0) - 12).astype(int); sz = np.ceil(q.max(0) + 12).astype(int) - lo; M = np.full((sz[1], sz[0]), 255, np.uint8); cv2.polylines(M, [np.rint((q - lo) * 16).astype(np.int32)], False, 0, 1, cv2.LINE_8, 4); d = cv2.distanceTransform(M, cv2.DIST_L2, 5) / max(w, .8); g = np.ix_((np.arange(sz[1]) + lo[1]) % n, (np.arange(sz[0]) + lo[0]) % n); hit = (d < 1) & (T[g] <= 0); round_ = np.sqrt(np.clip(1 - d * d, 0, 1)); C[g] = np.where(hit[..., None], col * (.45 + .75 * round_[..., None]), C[g]); H[g] = np.where(hit, lift + .25 * round_, H[g]); T[g] = np.where(hit, t, T[g])
def litter():
    """Floor of a Piedmont wood: brown oak, beech and poplar leaves of several years, pine needles, twigs, humus and a little moss.  Real albedo, mean about (.12, .08, .05)."""
    r = np.random.default_rng(21); n = 2048; px = n / 2.4; S = stamps([("LeafSet030", .15), ("LeafSet030", .12), ("LeafSet012", .12), ("LeafSet028", .11), ("LeafSet027", .10), ("LeafSet007", .08)], px); P = stamps([("PineNeedles001", .19)], px); C = np.zeros((n, n, 3), np.float32); H = np.zeros((n, n), np.float32); T = np.zeros((n, n), np.float32)
    pal = np.array([[.300, .205, .125], [.205, .122, .066], [.105, .064, .040], [.215, .168, .125], [.235, .115, .058], [.150, .098, .060]]); bare = fbm(n, 1.7, 31, 2); K = 3400
    for i in range(K):
        t = (i + 1) / K; x, y = r.uniform(0, n, 2); b = bare[int(y), int(x)]; u = r.random()
        if u < .035: twig(C, H, T, r, n, px, t, 1 - t); continue
        if u < .30: w = r.beta(2, 2); paste(C, H, T, P[r.integers(len(P))], x, y, r.uniform(0, 360), r.uniform(.8, 1.3), np.array([.95, .80 + .25 * w, .62 + .4 * w]) * r.uniform(.5, 1.1), t, 1 - t, .2, r, .4, 3); continue
        if b > 1.0 and u < .85: continue  # humus shows through
        c, a, d = pose(S[r.integers(len(S))], r); g = c.mean(-1, keepdims=True); m = float((g[..., 0] * a).sum() / max(a.sum(), 1)); age = np.clip(t * 1.1 + r.normal(0, .25), 0, 1); q = pal[r.choice(6, p=[.24, .24, .10, .16, .12, .14])] * (1 - .62 * age) * r.uniform(.75, 1.25); c = (g / m) ** .8 * q * .85 + c * .10
        paste(C, H, T, (c, a, d), x, y, r.uniform(0, 360), np.clip(np.exp(r.normal(-.12, .36)), .4, 1.5), np.ones(3), t, 1 - t, .3, r, .5, 5)
    f, h, _ = scan("Ground067"); f = flat(f, 60); f = np.tile(f / f.mean((0, 1)), (1, 1, 1)); hum = f * np.array([.062, .043, .031]); moss = np.clip(fbm(n, 1.5, 33, 3) - 1.25, 0, 1)[..., None]; hum = hum * (1 - moss * .7) + np.array([.055, .066, .026]) * (.4 + 1.1 * norm01(fbm(n, .3, 34)))[..., None] * moss * .7
    e = T <= 0; C = np.where(e[..., None], hum[:n, :n], C); sh = 1 - .5 * blur((~e).astype(np.float32), 5); C = np.where(e[..., None], C * sh[..., None], C); H = np.where(e, .02 + .05 * norm01(h)[:n, :n], .1 + H * .9); print("humus", round(float(e.mean()), 3)); return blur(C, .45), norm01(H), slope(blur(H, 1.1), 2.4)
def straw():
    """Pine straw: clusters of loblolly needles, thousands deep, in clumps of a hand's breadth with dark gaps; fresh ones red-brown, old ones bleached."""
    r = np.random.default_rng(12); n = 2048; px = n / 1.2; S = stamps([("PineNeedles001", .19)], px); C = np.tile(np.float32([.030, .017, .010]), (n, n, 1)); H = np.zeros((n, n), np.float32); T = np.zeros((n, n), np.float32); K = 7000; clump = fbm(n, 1.35, 51, 5); way = fbm(n, 1.8, 52, 2) * 70
    for i in range(K):
        t = (i + 1) / K; s = S[r.integers(len(S))]; w = r.beta(1.6, 2.2); x, y = r.uniform(0, n, 2); k = clump[int(y), int(x)]
        if t > .55 and k < -.35 and r.random() < .8: continue  # gaps between the clumps stay open and dark
        tint = np.array([1.0, .74 + .34 * w, .52 + .55 * w]) * r.uniform(.45, 1.45) * (1 - .45 * t); paste(C, H, T, s, x, y, way[int(y), int(x)] + r.normal(0, 38), r.uniform(.8, 1.35), tint, t, 1 - t, .3, r, .62, 4)
    H = H + .26 * np.clip(clump, -2, 2); ao = np.clip(H - blur(H, 26), -.6, .6); C = C * (1 + 1.3 * ao)[..., None] * (1 + .20 * np.clip(clump, -2, 2))[..., None]; return C, norm01(H), slope(blur(H, .9), 1.8) + slope(blur(clump, 5), 1.2)


def main():
    os.makedirs(BUILD, exist_ok=True); want = sys.argv[1:] or LAYERS
    for nme in want:
        i = LAYERS.index(nme); c, h, n = globals()[nme](); c = down(c.astype(np.float32)); h = down(h.astype(np.float32)); n = down(n.astype(np.float32)); m = np.average(c.reshape(-1, 3), 0, weights=(h.ravel() > .02) + 1e-6) if nme == "scatter" else c.mean((0, 1)); rel = c / m; hue = m / m.mean()
        rgb = np.clip(srgb(np.clip(rel * MID, 0, 1)), 0, 1); a = h if nme == "scatter" else np.clip(h, .02, 1); cv2.imwrite(os.path.join(BUILD, f"c_{i:02d}_{nme}.png"), np.rint(np.dstack([rgb[..., ::-1], a]) * 255).astype(np.uint8)); q = np.dstack([np.zeros_like(h), np.clip(n[..., 1] * .5 + .5, 0, 1), np.clip(n[..., 0] * .5 + .5, 0, 1)]); q[..., 0] = np.sqrt(np.clip(1 - ((q[..., 1:] * 2 - 1) ** 2).sum(-1), 0, 1)) * .5 + .5; cv2.imwrite(os.path.join(BUILD, f"n_{i:02d}_{nme}.png"), np.rint(q * 255).astype(np.uint8))
        print(f"{nme:9s} source mean albedo {np.round(m, 3)} hue {np.round(hue, 2)} contrast {rel.mean(-1).std():.2f} normal rms {np.sqrt((n ** 2).mean()):.2f}", flush=True)
    pack()


def pack():
    """Two array textures for the browser: colour + height 1024 px, normals 512 px, each in two files (ktxsplit.py)."""
    f = lambda k: [os.path.join(BUILD, f"{k}_{i:02d}_{n}.png") for i, n in enumerate(LAYERS)]
    if all(map(os.path.exists, f("c") + f("n"))):
        jobs = [subprocess.Popen(["node", os.path.join(ROOT, "tools", "ktx.mjs"), os.path.join(OUT, o), *f(k), *opt]) for o, k, opt in (("detail.ktx2", "c", ["--q", "60"]), ("detail_n.ktx2", "n", ["--normal", "--size", "512", "--q", "110"]))]
        for j in jobs: j.wait()
        print("small and sharp part, kB:", *(split(os.path.join(OUT, o)) for o in ("detail.ktx2", "detail_n.ktx2")))


if __name__ == "__main__": main()
