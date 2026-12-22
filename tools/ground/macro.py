"""Colour of the real ground from the October 2025 aerial photo (NAIP, public domain), without shadows, cars and tree crowns.

macro   2048 px over the core box: rgb = how soft ground (lawns) differs from an average lawn, a = how paving differs from the average of its kind; 0.5 = no
        difference.  Both are filled in under crowns and across the other kind, so nothing bleeds over an edge.
far     2048 px over the core box, sRGB: albedo of the finished ground for the coarse distant mesh.   outer  1024 px over the scenery ring, sRGB.
albedo_low.webp  1024 px over the core box, sRGB: the same albedo for light bounce and bird's-eye use.
The photo is hazy (asphalt and concrete are closer in tone than their real albedos), so differences are raised to a power of about 1.5."""
import gzip, json, os, subprocess, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gcommon import *
from ktxsplit import split
OUTB = os.path.join(WORK, "tex", "map"); NODE = ["node", os.path.join(ROOT, "tools", "ktx.mjs")]
#  linear albedo of every surface class of surface.py, in the order of its CODES
ALBEDO = np.array([(.074, .110, .031), (.37, .34, .29), (.255, .105, .068), (.158, .152, .143), (.150, .088, .046), (.115, .076, .046), (.235, .22, .20), (.36, .35, .34), (.20, .15, .10), (.06, .10, .035),
                   (.17, .195, .25), (.03, .04, .04), (.25, .25, .25), (.078, .102, .036), (.075, .108, .033), (.070, .104, .031), (.335, .186, .108), (.50, .43, .31), (.205, .215, .245), (.38, .36, .32), (.10, .11, .045), (.17, .13, .09)], np.float32)
SOFT = [0, 13, 14, 15, 20]; HARD = [1, 2, 3, 7, 10, 16, 17, 18, 19]
lin = lambda v: ((np.asarray(v, np.float32) / 255 + .055) / 1.055) ** 2.4
srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 0, None) ** (1 / 2.4) - .055)


def fill(v, w, prior=None, stiff=.02):
    """Push-pull: keep v where w = 1, elsewhere continue it smoothly from the surroundings; far from any data fall back to `prior`."""
    V, W = [v * w[..., None]], [w]
    while min(V[-1].shape[:2]) > 4: V.append(cv2.pyrDown(V[-1]).reshape((V[-1].shape[0] + 1) // 2, (V[-1].shape[1] + 1) // 2, -1)); W.append(cv2.pyrDown(W[-1]))
    p = np.array(prior if prior is not None else [1.0] * v.shape[2], np.float32); up = np.broadcast_to(p, V[-1].shape).astype(np.float32)
    for a, b in zip(V[::-1], W[::-1]): up = cv2.resize(up, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR).reshape(a.shape); k = np.clip(b * 3, 0, 1)[..., None]; up = up * (1 - k) + k * (a + stiff * p) / (b[..., None] + stiff)
    return up


def shrink(a, n): return cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA)


def core():
    im = photo().astype(np.float32); green = (im[3] - im[0]) / np.maximum(im[3] + im[0], 1); im = im[:3].transpose(1, 2, 0); n = im.shape[0]; s = np.frombuffer(gzip.decompress(open(fresh("world/surface.bin.gz"), "rb").read()), np.uint8).reshape(2880, 2880); S = cv2.resize(s, (n, n), interpolation=cv2.INTER_NEAREST)
    seen = np.load(os.path.join(WORK, "evidence.npz"))["photo_w"] > 0; br = im.mean(-1); L = lin(im); edge = cv2.morphologyEx(S, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    def sunlit(m, lo): t, _ = cv2.threshold(br[m].astype(np.uint8).reshape(-1, 1), 0, 255, cv2.THRESH_OTSU); return cv2.erode((br > max(t, lo)).astype(np.uint8), np.ones((3, 3))) > 0
    # ---- lawns: compared with the median of the sports fields, which are all sun and all grass
    ref = np.median(L[(S == 15) & seen & (br > 120)], 0); soft = np.isin(S, SOFT) & ~edge; ok = soft & seen & (green > .06) & (im[..., 2] < im[..., 0] - 4) & sunlit(soft & seen & (S == 0), 118); r = L / ref; l = r.mean(-1, keepdims=True); r = np.clip(l, .45, 2.2) ** 1.35 * np.clip(r / l, .72, 1.4) ** 1.1
    w = ok.astype(np.float32); g = cv2.GaussianBlur(r * w[..., None], (0, 0), 1.0) / np.maximum(cv2.GaussianBlur(w, (0, 0), 1.0), 1e-3)[..., None]; rgb = fill(np.where(w[..., None] > 0, g, 0), w, [1, 1, 1], .05); print("lawn seen in sun", round(float(ok.sum() / soft.sum()), 3), "ratio p5 p50 p95", np.round(np.percentile(rgb[soft], [5, 50, 95], axis=0), 2).tolist())
    # ---- paving: each class against its own median; cars, paint and shadows are thrown out by a local median
    v = np.zeros((n, n), np.float32); w = np.zeros((n, n), np.float32)
    for c in HARD:
        m = (S == c) & ~edge & seen
        if m.sum() < 400: continue
        q = m & sunlit(m, 100); y = np.log(np.maximum(L.mean(-1), 1e-3)); y = y - np.median(y[q]); a = np.clip(y * 40 + 128, 0, 255).astype(np.uint8); a[~q] = 128; md = cv2.medianBlur(a, 11).astype(np.float32); near = np.abs((a.astype(np.float32) - md) / 40) < .16; q &= near; v[q] = np.exp(np.clip(y[q] * 1.5, -.75, .65)); w[q] = 1
    g = cv2.GaussianBlur(v * w, (0, 0), 1.2) / np.maximum(cv2.GaussianBlur(w, (0, 0), 1.2), 1e-3); a = fill(np.where(w > 0, g, 0)[..., None], w, [1], .05)[..., 0]; hard = np.isin(S, HARD); print("paving seen in sun", round(float(w.sum() / hard.sum()), 3), "ratio p5 p50 p95", np.round(np.percentile(a[hard], [5, 50, 95]), 2).tolist())
    m = shrink(np.dstack([rgb, a]), 2048); np.save(os.path.join(WORK, "macro.npy"), m.astype(np.float32)); png("macro", np.clip(m / 2, 0, 1))
    # ---- finished albedo: class colour times that difference
    k = np.isin(S, SOFT)[..., None]; c = ALBEDO[S] * np.where(k, rgb, np.where(hard[..., None], a[..., None], 1)); c[S == 5] *= (.85 + .3 * np.random.default_rng(1).random((n // 8, n // 8)).astype(np.float32).repeat(8, 0).repeat(8, 1)[S == 5][:, None]); far = shrink(c, 2048); np.save(os.path.join(WORK, "far.npy"), far.astype(np.float32)); png("far", srgb(far)); low = srgb(shrink(c, 1024)); cv2.imwrite(os.path.join(OUT, "albedo_low.webp"), np.rint(np.clip(low, 0, 1)[..., ::-1] * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 88]); return far


def png(name, a): os.makedirs(OUTB, exist_ok=True); b = np.rint(np.clip(a, 0, 1) * 255).astype(np.uint8); cv2.imwrite(os.path.join(OUTB, name + ".png"), b[..., [2, 1, 0, 3]] if b.shape[2] == 4 else b[..., ::-1])


def outer(far):
    """The ring outside the campus: vegetation and built-up ground told apart by near infrared, shade filled from sunlit neighbours of the same kind."""
    import rasterio
    with rasterio.open(os.path.join(GEO, "naip_outer.tif")) as f: im = f.read().astype(np.float32).transpose(1, 2, 0)
    n = 1900; im = cv2.resize(im, (n, n), interpolation=cv2.INTER_AREA); br = im[..., :3].mean(-1); nd = (im[..., 3] - im[..., 0]) / np.maximum(im[..., 3] + im[..., 0], 1); veg = nd > .08; o = np.zeros((n, n, 3), np.float32); L = lin(im[..., :3])
    lit = veg & (br > 105); ref = np.median(L[lit], 0); r = np.clip(L / ref, .5, 1.8) ** 1.2; g = fill(np.where(lit[..., None], r, 0), lit.astype(np.float32)) * np.array([.066, .090, .032], np.float32)
    lit = ~veg & (br > 110); y = .10 * np.exp(np.clip((br - 185) * .045, -.9, 1.5)); t = L / np.maximum(L.mean(-1, keepdims=True), 1e-3); h = fill(np.where(lit[..., None], y[..., None] * np.clip(t, .75, 1.35) ** 1.3, 0), lit.astype(np.float32), [.14, .13, .12]); k = cv2.GaussianBlur(veg.astype(np.float32), (0, 0), .8)[..., None]; o = g * k + h * (1 - k); o = cv2.resize(o, (1024, 1024), interpolation=cv2.INTER_AREA)
    X = -1700 + (np.arange(1024) + .5) * 3800 / 1024; Y = 2300 - (np.arange(1024) + .5) * 3800 / 1024; q = cv2.resize(far, (388, 388), interpolation=cv2.INTER_AREA); u = np.clip((X + 620) / 1440 * 388 - .5, 0, 387).astype(np.float32); v = np.clip((960 - Y) / 1440 * 388 - .5, 0, 387).astype(np.float32); U, V = np.meshgrid(u, v); inn = cv2.remap(q, U, V, cv2.INTER_LINEAR); d = np.minimum.outer(np.minimum(Y + 480, 960 - Y), np.minimum(X + 620, 820 - X)); b = np.clip(d / 24 + .5, 0, 1)[..., None].astype(np.float32); o = o * (1 - b) + inn * b; png("outer", srgb(o)); print("outer mean", np.round(o.mean((0, 1)), 3))


def main():
    far = core(); outer(far)
    for name, opt in (("macro", ["--linear", "--q", "150"]), ("far", ["--q", "130"]), ("outer", ["--q", "130"])): r = subprocess.run([*NODE, os.path.join(OUT, name + ".ktx2"), os.path.join(OUTB, name + ".png"), *opt], capture_output=True, text=True, cwd=ROOT); print(r.stdout.strip() or r.stderr[-400:], split(os.path.join(OUT, name + ".ktx2")))


if __name__ == "__main__": main()
