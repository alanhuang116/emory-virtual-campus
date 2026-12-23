"""What people on the lawn have with them → .cache/work/characters/bags/things/ (things.bin, color, normal, data .png).

  python -I -X utf8 build_things.py          (after build_bags.py)

rug_a, rug_b: blankets, simulated as cloth, so that the folds are real ones      book: open      books: a textbook with a notebook on it
laptop: open      bottle, cup      pack, pack_flat, satchel: the bags of build_bags.py, put down; they use the pictures of those bags
Origin on the ground, Y up, Z away from whoever uses it, metres.  Everything here was made for this project (CC0), but for the shape of the backpack (see build_bags.py).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from common import *
from build_bags import Kit, grid, tube, vnormals, bake_normals, save_maps, KIND_CLOTH, KIND_HARD
from build_people import ao_bake, raster
from fit_bags import ribbon, catmull

A = 2048; OUT_ = os.path.join(WORK, 'bags', 'things'); TOP, BOTTOM, SHOES, ACCENT, BAG = 1, 2, 3, 5, 6; unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
BOX = dict(rug_a=[8, 8, 1016, 1016], rug_b=[1032, 8, 2040, 1016], page=[16, 1040, 720, 1530], edge=[16, 1546, 720, 1610], cover=[736, 1040, 1096, 1500], note=[1112, 1040, 1440, 1470], keys=[1456, 1040, 1960, 1390], screen=[1456, 1406, 1960, 1746], metal=[1456, 1762, 1700, 1900], steel=[736, 1516, 1096, 1660], black=[1112, 1486, 1240, 1614], paper=[16, 1626, 520, 1780], sleeve=[16, 1796, 520, 1900], white=[540, 1626, 700, 1786])


# --- cloth --------------------------------------------------------------------------------------------------------------------------------------
def cloth(w, l, h, seed, ridges, rounds=300):
    """A sheet that is pushed together along a few lines and then falls: positions (nv, nu, 3), x to the right, z away."""
    r = np.random.default_rng(seed); nu, nv = int(round(w / h)) + 1, int(round(l / h)) + 1; x, z = np.meshgrid((np.arange(nu) / (nu - 1) - 0.5) * w, (np.arange(nv) / (nv - 1) - 0.5) * l); P = np.stack([x, 0 * x + 0.006, z], -1)
    for _ in range(ridges):
        c = r.uniform(-0.42, 0.42, 2) * [w, l]; th = r.uniform(0, np.pi); n = np.array([np.cos(th), np.sin(th)]); t = np.array([-n[1], n[0]]); s = (x - c[0]) * n[0] + (z - c[1]) * n[1]; a = (x - c[0]) * t[0] + (z - c[1]) * t[1]; more = r.uniform(0.010, 0.036) * np.exp(-(a / r.uniform(0.16, 0.62)) ** 2); b = r.uniform(0.035, 0.065)
        k = -np.tanh(s / b) * more * 0.5; P[..., 0] += k * n[0]; P[..., 2] += k * n[1]; P[..., 1] += np.sqrt(more * b) * 0.9 * np.exp(-(s / b) ** 2)
    low = lambda s, a: cv2.GaussianBlur(r.normal(0, 1, (nv, nu)).astype(np.float32), (0, 0), s / h) * (s / h) * 3.2 * a
    P[..., 1] += np.abs(low(0.10, 0.010)); floor = 0.014 + 0.009 * np.clip(low(0.085, 1.0), -1.4, 1.6) + 0.0035 * np.clip(low(0.03, 1.0), -1.5, 1.5); Q = P.copy(); rest = lambda a, b: np.hypot(x[b] - x[a], z[b] - z[a]); S = np.s_; sets = []
    for step, stiff in ((1, 1.0), (2, 0.10), (4, 0.03)):   # threads, then stiffness against bending
        for o in range(2 * step):
            if (o // step) == 0 or True:
                iu = np.arange(o, nu - step, 2 * step); iv = np.arange(o, nv - step, 2 * step)
                if len(iu): sets.append((S[:, iu], S[:, iu + step], stiff))
                if len(iv): sets.append((S[iv, :], S[iv + step, :], stiff))
    for ou in (0, 1):   # shear
        iu = np.arange(ou, nu - 1, 2)
        for ov in (0, 1):
            iv = np.arange(ov, nv - 1, 2); g = np.ix_; sets.append((g(iv, iu), g(iv + 1, iu + 1), 0.25)); sets.append((g(iv, iu + 1), g(iv + 1, iu), 0.25))
    lens = [rest(a, b)[..., None] for a, b, _ in sets]
    for i in range(rounds):
        V = (P - Q) * (0.985 if i < rounds * 0.6 else 0.9); Q = P.copy(); V[..., 1] -= 0.00045; P = P + np.clip(V, -0.004, 0.004)
        for _ in range(5):
            for (a, b, k), L in zip(sets, lens): d = P[b] - P[a]; q = np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9; m = d * (0.5 * k * (1 - L / q)); P[a] += m; P[b] -= m
            on = P[..., 1] < floor; P[..., 1] = np.where(on, floor, P[..., 1]); P[..., [0, 2]] = np.where(on[..., None], P[..., [0, 2]] * 0.2 + Q[..., [0, 2]] * 0.8, P[..., [0, 2]])
    e = np.minimum(np.minimum(np.arange(nu)[None], nu - 1 - np.arange(nu)[None]) * 1.0, np.minimum(np.arange(nv)[:, None], nv - 1 - np.arange(nv)[:, None])) * h; P[..., 1] = np.minimum(P[..., 1], 0.012 + e * 0.75)   # the rim lies on the grass
    return P, nu, nv


def rug(name, w, l, seed, ridges):
    P, nu, nv = cloth(w, l, 0.02, seed, ridges); print(name, 'height up to', P[..., 1].max().round(3), 'mean', P[..., 1].mean().round(3), 'size', np.ptp(P[..., 0]).round(2), np.ptp(P[..., 2]).round(2)); u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); i = np.arange((nv - 1) * nu).reshape(nv - 1, nu)[:, :-1].ravel(); tri = np.concatenate([np.stack([i, i + nu, i + 1], 1), np.stack([i + 1, i + nu, i + nu + 1], 1)]); p = P.reshape(-1, 3); uv = np.stack([u.ravel(), v.ravel()], 1)
    n = vnormals(p, tri); n = -n if n[:, 1].mean() < 0 else n; tri = tri if vnormals(p, tri)[:, 1].mean() > 0 else tri[:, [0, 2, 1]]; soft = P.copy(); soft[..., 1] = cv2.GaussianBlur(P[..., 1].astype(np.float32), (0, 0), 1.6); nl = vnormals(soft.reshape(-1, 3), tri)
    hgt = P[..., 1]; low = cv2.GaussianBlur(hgt.astype(np.float32), (0, 0), 4.0); ao = np.clip(1 - np.clip((low - hgt) / 0.022, 0, 1) * 0.5, 0.45, 1).ravel(); box = np.array(BOX[name], float); at = (box[:2] + uv * (box[2:] - box[:2])) / A
    # the rim: a hem that goes down into the grass
    ring = np.concatenate([np.arange(nu), nu * np.arange(1, nv) + nu - 1, nu * (nv - 1) + np.arange(nu - 2, -1, -1), nu * np.arange(nv - 2, 0, -1)]); k = len(p); m = len(ring); down = p[ring] * [1, 0, 1] + [0, -0.012, 0]; j = (np.arange(m) + 1) % m; side = np.concatenate([np.stack([ring, ring[j], k + np.arange(m)], 1), np.stack([ring[j], k + j, k + np.arange(m)], 1)]); q = np.concatenate([p, down]); mid = q[side].mean(1) * [1, 0, 1]; f = np.cross(q[side[:, 1]] - q[side[:, 0]], q[side[:, 2]] - q[side[:, 0]]); bad = (f * mid).sum(1) < 0; side[bad] = side[bad][:, [0, 2, 1]]
    return dict(pos=q, nrm=np.concatenate([nl, unit(nl[ring] + unit(p[ring] * [1, 0, 1]) * 0.8)]), uv=np.concatenate([at, at[ring]]), ao=np.concatenate([ao, ao[ring] * 0.6]), tri=np.concatenate([tri, side]), slot=TOP, kind=KIND_CLOTH, hi=(p, uv, tri, n, nl))


# --- pictures ------------------------------------------------------------------------------------------------------------------------------------
def pictures(rugs):
    col = np.full((A, A, 3), 90, np.float32); nor = np.zeros((A, A, 3), np.float32); nor[..., 2] = 1; dat = np.zeros((A, A, 3), np.float32); dat[..., 0] = 0.8; r = np.random.default_rng(3)
    def put(name, c, rough, dye, H=None, amp=1.0):
        x0, y0, x1, y1 = BOX[name]; h, w = y1 - y0, x1 - x0; c = np.broadcast_to(np.asarray(c, np.float32), (h, w, 3)); R, D = (np.broadcast_to(np.float32(v), (h, w)) for v in (rough, dye)); pad = 7; ix = np.clip(np.arange(-pad, w + pad), 0, w - 1); iy = np.clip(np.arange(-pad, h + pad), 0, h - 1); big = np.s_[y0 - pad:y1 + pad, x0 - pad:x1 + pad]; g = np.ix_(iy, ix)
        col[big] = lin2srgb(np.clip(c, 0, 1))[g] * 255; dat[big] = np.dstack([R, D, 0 * R])[g]
        if H is not None: H = np.asarray(H, np.float32); n = np.dstack([-cv2.Sobel(H, cv2.CV_32F, 1, 0) * amp, -cv2.Sobel(H, cv2.CV_32F, 0, 1) * amp, np.ones_like(H)]); nor[big] = (n / np.linalg.norm(n, axis=-1, keepdims=True))[g]
        return h, w
    size = lambda n: (BOX[n][3] - BOX[n][1], BOX[n][2] - BOX[n][0]); noise = lambda h, w, sx, sy: (lambda q: (q - q.mean()) / q.std())(cv2.GaussianBlur(r.normal(0, 1, (h, w)).astype(np.float32), (0, 0), sigmaX=sx, sigmaY=sy))
    # striped blanket as they are woven in Mexico: broad fields of one colour, bands of narrow stripes between them
    h, w = size('rug_a'); yy, xx = np.mgrid[0:h, 0:w]; y = yy[:, 0] / h; c = np.zeros((h, 3)); dye = np.zeros(h); field, dark = np.full(3, 0.16), np.full(3, 0.030); line = np.zeros(h, int) - 1; c[:] = field; dye[:] = 1
    band = [(0.5, dark, 0), (0.9, (0.58, 0.55, 0.47), 0), (0.5, dark, 0), (1.3, (0.085,) * 3, 1), (0.5, (0.58, 0.55, 0.47), 0), (1.3, (0.30,) * 3, 1), (0.5, dark, 0), (0.8, (0.58, 0.55, 0.47), 0), (1.0, (0.10, 0.095, 0.09), 0), (0.8, (0.58, 0.55, 0.47), 0), (0.5, dark, 0), (1.3, (0.30,) * 3, 1), (0.5, (0.58, 0.55, 0.47), 0), (1.3, (0.085,) * 3, 1), (0.5, dark, 0), (0.9, (0.58, 0.55, 0.47), 0), (0.5, dark, 0)]; total = sum(b[0] for b in band)
    for at in (0.05, 0.285, 0.52, 0.755):
        p = at
        for wd, cc, d in band: q = p + wd / total * 0.155; k = (y >= p) & (y < q); c[k] = cc; dye[k] = d; p = q
    yarn = noise(h, w, 9, 0.7); slub = noise(h, w, 26, 1.0); rib = 0.5 + 0.5 * np.sin(yy * 2 * np.pi / 6.0); warp = 0.5 + 0.5 * np.sin(xx * 2 * np.pi / 7.0 + (yy // 3) % 2 * np.pi); img = np.repeat(c[:, None], w, 1); fleck = np.clip(slub * 0.55 + yarn * 0.45 - 1.05, 0, 1)[..., None]; img = img * (0.80 + 0.13 * yarn[..., None] + 0.17 * rib[..., None] * (0.6 + 0.4 * warp[..., None])); img = img * (1 - fleck * 0.55) + np.array([0.46, 0.44, 0.40]) * fleck * 0.55; H = rib * 0.9 + warp * 0.5 + yarn * 0.4
    put('rug_a', img, 0.93, np.repeat(dye[:, None], w, 1) * (1 - fleck[..., 0]), H, 0.10)
    # chequered picnic blanket: every crossing darker where two dark stripes meet
    h, w = size('rug_b'); yy, xx = np.mgrid[0:h, 0:w]; T = 168.0
    def stripe(q): q = q % T; s = np.where(q < 70, 0.42, 1.0); s = np.where((q > 76) & (q < 83), 0.52, s); s = np.where((q > 155) & (q < 162), 0.52, s); return s
    def white(q): q = q % T; return ((q > 108) & (q < 116)) | ((q > 122) & (q < 126))
    k = np.minimum(1, stripe(xx) * 0.5 + stripe(yy) * 0.5); wl = white(xx) * 0.5 + white(yy) * 0.5; twill = 0.5 + 0.5 * np.sin((xx + yy) * 2 * np.pi / 5.0); fuzz = noise(h, w, 1.1, 1.1) * 0.6 + noise(h, w, 5, 5) * 0.4; base = 0.24 * k ** 1.5 * (0.88 + 0.08 * twill + 0.09 * fuzz); img = np.repeat(base[..., None], 3, 2) * (1 - 0.72 * wl[..., None]) + np.array([0.56, 0.54, 0.48]) * 0.72 * wl[..., None] * (0.92 + 0.08 * fuzz[..., None]); e = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)); img[e < 16] = 0.05 * (1 + 0.1 * twill[e < 16])[:, None]
    put('rug_b', img, 0.95, np.where(e < 16, 0.0, 1 - 0.8 * wl), twill * 0.5 + fuzz * 0.5, 0.10)
    # two printed pages: grey lines instead of words, a figure, a heading; the paper is a little yellow in the gutter
    h, w = size('page'); img = np.full((h, w, 3), (0.72, 0.70, 0.63), np.float32); ink = np.zeros((h, w), np.float32); ln = np.random.default_rng(8)
    for side in (0, 1):
        x0, x1 = (34, w // 2 - 34) if side == 0 else (w // 2 + 34, w - 34); y = 40
        if side == 1: cv2.rectangle(ink, (x0, y), (x0 + 150, y + 12), 0.8, -1); y += 40
        while y < h - 40:
            if side == 0 and 150 < y < 300: cv2.rectangle(ink, (x0 + 16, 158), (x1 - 16, 290), 0.22, -1); cv2.polylines(ink, [np.array([(x0 + 24 + i * 11, int(270 - 90 * (i / 24) ** 0.6 - 9 * np.sin(i * 1.3))) for i in range(24)], np.int32)], False, 0.75, 3); y = 312; continue
            x = x0; end = x1 if ln.random() > 0.14 else x0 + int((x1 - x0) * ln.uniform(0.3, 0.8))
            while x < end - 8: n = int(ln.uniform(8, 34)); cv2.rectangle(ink, (x, y), (min(end, x + n), y + 4), 0.50, -1); x += n + 6
            y += 12
    xx = np.arange(w); gut = np.exp(-(np.abs(xx - w / 2) / 26.0)); img = img * (1 - 0.55 * gut)[None, :, None] * (1 - 0.86 * cv2.GaussianBlur(ink, (0, 0), 0.8))[..., None]; put('page', img, 0.78, 0.0)
    h, w = size('edge'); yy, xx = np.mgrid[0:h, 0:w]; leaf = noise(h, w, 60, 0.6); put('edge', np.repeat((0.56 * (1 + 0.13 * leaf))[..., None], 3, 2) * [1, 0.97, 0.88], 0.85, 0.0, leaf, 0.1)
    # a textbook: plain cloth-like cover, a light label with bars for the title; a spiral notebook
    h, w = size('cover'); yy, xx = np.mgrid[0:h, 0:w]; g = noise(h, w, 1.0, 1.0); img = np.full((h, w, 3), 0.17, np.float32) * (1 + 0.05 * g)[..., None]; D = np.ones((h, w), np.float32); lab_ = (xx > 40) & (xx < w - 40) & (yy > 60) & (yy < 190); img[lab_] = (0.62, 0.60, 0.54); D[lab_] = 0; cv2.rectangle(img, (64, 88), (w - 90, 112), (0.05, 0.05, 0.06), -1); cv2.rectangle(img, (64, 130), (w - 150, 144), (0.16, 0.16, 0.17), -1); wave = (np.abs(yy - 330 - 46 * np.sin(xx / 42.0)) < 5) | (np.abs(yy - 360 - 34 * np.sin(xx / 57.0 + 1)) < 4); img[wave] = 0.42; put('cover', img, 0.42, D)
    h, w = size('note'); yy, xx = np.mgrid[0:h, 0:w]; img = np.full((h, w, 3), (0.022, 0.024, 0.030), np.float32); ring_ = ((yy % 22) < 9) & (xx < 26); img[ring_] = 0.46; hole = ((yy % 22) < 13) & (xx >= 26) & (xx < 36); img[hole] = 0.30; tag = (xx > w * 0.40) & (xx < w * 0.86) & (yy > 70) & (yy < 150); img[tag] = (0.60, 0.58, 0.52); put('note', img, np.where(ring_, 0.3, 0.55), 0.0, ring_ * 3.0, 0.2)
    # laptop: dark keys in an aluminium deck, a page of a text on the screen
    h, w = size('keys'); img = np.full((h, w, 3), 0.42, np.float32) * (1 + 0.015 * noise(h, w, 1, 1))[..., None]; D = np.ones((h, w), np.float32); H = np.zeros((h, w), np.float32); rows = 6; x0, x1, y0, y1 = 34, w - 34, 24, 198; kh = (y1 - y0) / rows; cv2.rectangle(img, (x0 - 5, y0 - 5), (x1 + 5, y1 + 5), (0.10, 0.10, 0.105), -1); D[y0 - 5:y1 + 6, x0 - 5:x1 + 6] = 0
    for i in range(rows):
        n = [14, 14, 14, 13, 12, 0][i]; ws = np.full(n, 1.0) if n else np.array([1, 1, 1, 1.25, 5.4, 1.25, 1, 1, 1.0]); ws = ws / ws.sum() * (x1 - x0); a = np.concatenate([[0], np.cumsum(ws)]) + x0
        for k in range(len(ws)): p, q = (int(a[k]) + 2, int(y0 + i * kh) + 2), (int(a[k + 1]) - 3, int(y0 + (i + 1) * kh) - 3); cv2.rectangle(img, p, q, (0.020, 0.020, 0.022), -1); cv2.rectangle(H, p, q, 2.0, -1); cv2.rectangle(img, ((p[0] + q[0]) // 2 - 2, (p[1] + q[1]) // 2 - 3), ((p[0] + q[0]) // 2 + 2, (p[1] + q[1]) // 2 + 2), (0.22, 0.22, 0.22), -1)
    cv2.rectangle(img, (w // 2 - 88, 214), (w // 2 + 88, 326), (0.36, 0.36, 0.37), -1); cv2.rectangle(img, (w // 2 - 88, 214), (w // 2 + 88, 326), (0.24, 0.24, 0.25), 2); put('keys', img, 0.42, D, H, 0.25)
    h, w = size('screen'); img = np.full((h, w, 3), 0.010, np.float32); cv2.rectangle(img, (12, 12), (w - 13, h - 17), (0.30, 0.34, 0.40), -1); cv2.rectangle(img, (12, 12), (w - 13, 32), (0.12, 0.14, 0.18), -1); cv2.rectangle(img, (120, 44), (w - 120, h - 18), (0.66, 0.67, 0.68), -1); y = 66; cv2.rectangle(img, (146, y), (300, y + 9), (0.10, 0.12, 0.20), -1); y += 26
    while y < h - 30:
        x, end = 146, w - 146 - (int(ln.uniform(20, 150)) if ln.random() < 0.2 else 0)
        while x < end: n = int(ln.uniform(8, 30)); cv2.rectangle(img, (x, y), (min(end, x + n), y + 3), (0.24, 0.24, 0.26), -1); x += n + 6
        y += 11
    put('screen', img, 0.16, 0.0); h, w = size('metal'); put('metal', np.full((h, w, 3), 0.42, np.float32) * (1 + 0.012 * noise(h, w, 1, 1))[..., None], 0.40, 1.0)
    h, w = size('steel'); put('steel', np.full((h, w, 3), 0.20, np.float32) * (1 + 0.05 * noise(h, w, 0.8, 0.8))[..., None], 0.46, 1.0, noise(h, w, 0.9, 0.9), 0.05); put('black', (0.018, 0.018, 0.020), 0.45, 0.0); put('white', (0.62, 0.61, 0.59), 0.5, 0.0)
    h, w = size('paper'); img = np.full((h, w, 3), (0.66, 0.65, 0.61), np.float32); put('paper', img, 0.6, 0.0); h, w = size('sleeve'); yy, xx = np.mgrid[0:h, 0:w]; flute = 0.5 + 0.5 * np.sin(xx * 2 * np.pi / 8.0); put('sleeve', np.array([0.33, 0.20, 0.105], np.float32) * (0.86 + 0.14 * flute)[..., None], 0.85, 0.0, flute * 1.2, 0.3)
    for name, g in rugs.items():   # the folds, turned into light and shade that the coarse meshes still show
        p, uv, tri, n, nl = g['hi']; box = np.array(BOX[name], float); at = (box[:2] + uv * (box[2:] - box[:2])) / A; m = bake_normals(p, at[tri], tri, n, nl, A); on = raster(at[tri] * A).astype(bool); fold = m[on]; grain = nor[on]; v = np.stack([fold[:, 0] + grain[:, 0], fold[:, 1] + grain[:, 1], fold[:, 2] * grain[:, 2]], 1); nor[on] = v / np.linalg.norm(v, axis=1, keepdims=True)
    return col, nor, dat


# --- small things ----------------------------------------------------------------------------------------------------------------------------------
def slab(k, x0, x1, y0, y1, z0, z1, top, side, bottom=None, R=None, o=(0, 0, 0)):
    """A box; top, side, bottom: names of pictures. R, o: turned and moved."""
    R = np.eye(3) if R is None else R; P = lambda a: np.array(a, float) @ R.T + o; q = [(0, 1, 2), (0, 2, 3)]; uv = np.array([[0, 1], [1, 1], [1, 0], [0, 0.0]]); face = lambda a, n, b, u=uv: b and k.add(P(a), u, np.array(q), BOX[b], out=lambda c, n=n: R @ np.array(n, float))
    face([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0), top); face([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), bottom)
    face([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1), side); face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), side); face([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], (-1, 0, 0), side); face([(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], (1, 0, 0), side)


def done(k, slot, kind, ground=0.05, reach=0.08):
    P, uv, t, N = k.arrays(); ao = np.minimum(1, ao_bake(P, N, P[t], np.ones(len(t)), reach, 48) + 0.05) * (0.62 + 0.38 * np.clip(P[:, 1] / ground, 0, 1)) if ground else np.minimum(1, ao_bake(P, N, P[t], np.ones(len(t)), reach, 48) + 0.05)
    return dict(pos=P, nrm=N, uv=uv, ao=ao, tri=t, slot=slot, kind=kind)


def book():
    """Open, 30 × 21 cm; the lower edge of the pages at z = 0."""
    k = Kit(); W, L = 0.150, 0.212; slab(k, -W - 0.005, W + 0.005, 0, 0.0025, -0.004, L + 0.004, 'cover', 'cover')
    def lift(a): return 0.0045 + 0.0135 * np.clip(1 - (np.abs(a) - 0.16) ** 2 * 1.25, 0, 1) * (1 - np.exp(-np.abs(a) / 0.05) * 0.82)   # over the spine and down to the edge, a = -1 … 1
    def top(u, v): a = u * 2 - 1; return np.stack([a * W, lift(a) + 0.0012 * np.sin(v * 5) * np.abs(a), (1 - v) * L], 1)
    k.add(*grid(17, 4, top), BOX['page'], out=lambda c: np.array([0, 1.0, 0])); a = np.linspace(-1, 1, 17)
    for z, o in ((0.0, -1), (L, 1)): lo = np.column_stack([a * W, np.full(17, 0.0025), np.full(17, z)]); hi = np.column_stack([a * W, lift(a) + 0.0012 * np.sin((1 - z / L) * 5) * np.abs(a), np.full(17, z)]); i = np.arange(16); k.add(np.concatenate([lo, hi]), np.concatenate([np.stack([(a + 1) / 2, np.ones(17)], 1), np.stack([(a + 1) / 2, np.zeros(17)], 1)]), np.concatenate([np.stack([i, i + 1, i + 17], 1), np.stack([i + 1, i + 18, i + 17], 1)]), BOX['edge'], out=lambda c, o=o: np.array([0, 0, float(o)]))
    for s in (-1, 1): k.add(np.array([(s * W, 0.0025, 0), (s * W, 0.0025, L), (s * W, lift(1.0), L), (s * W, lift(1.0), 0)]), np.array([[0, 1], [1, 1], [1, 0], [0, 0.0]]), np.array([(0, 1, 2), (0, 2, 3)]), BOX['edge'], out=lambda c, s=s: np.array([float(s), 0, 0]))
    return done(k, ACCENT, KIND_HARD, 0.03)


def books():
    k = Kit(); w, l, t = 0.108, 0.137, 0.034; slab(k, -w, w, 0, 0.003, -l, l, None, 'cover'); slab(k, -w, w, t - 0.003, t, -l, l, 'cover', 'cover'); slab(k, -w + 0.004, w - 0.005, 0.003, t - 0.003, -l + 0.005, l - 0.005, None, 'edge'); slab(k, -w - 0.001, -w + 0.004, 0, t, -l, l, None, 'cover')
    c, s = np.cos(0.21), np.sin(0.21); R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]); slab(k, -0.098, 0.098, 0, 0.011, -0.127, 0.127, 'note', 'edge', None, R, (0.008, t, -0.004)); return done(k, ACCENT, KIND_HARD, 0.05)


def laptop():
    """The edge nearest to its user at z = 0, the screen leaning back by 17 degrees."""
    k = Kit(); W, L, t = 0.152, 0.215, 0.0085; slab(k, -W, W, 0, t, 0, L, 'keys', 'metal', 'metal'); a = np.radians(17); up, back = np.array([0, np.cos(a), np.sin(a)]), np.array([0, -np.sin(a), np.cos(a)]); R = np.stack([[1, 0, 0], back, up], 1) @ np.diag([1, 1, 1.0])   # x stays, y of the lid looks to its back, z runs up the screen
    slab(k, -W, W, 0, 0.0055, 0.003, 0.205, 'metal', 'metal', None, R, (0, t + 0.0005, L - 0.002)); q = np.array([(-W, 0, 0.003), (W, 0, 0.003), (W, 0, 0.205), (-W, 0, 0.205)]) @ R.T + (0, t + 0.0005, L - 0.002); k.add(q, np.array([[0, 1], [1, 1], [1, 0], [0, 0.0]]), np.array([(0, 1, 2), (0, 2, 3)]), BOX['screen'], out=lambda c: -back); return done(k, SHOES, KIND_HARD, 0)


def turned(k, prof, box, sides=14, cap=None):
    """A thing from the lathe. prof: radius and height from below upwards."""
    prof = np.array(prof, float); n = len(prof); th = np.linspace(0, 2 * np.pi, sides + 1); r, y = prof[:, 0], prof[:, 1]; P = np.stack([np.cos(th)[None] * r[:, None], np.repeat(y[:, None], sides + 1, 1), np.sin(th)[None] * r[:, None]], -1).reshape(-1, 3); s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(r), np.diff(y)))]); s /= s[-1]; u, v = np.meshgrid(th / 2 / np.pi, 1 - s); i = (np.arange(n - 1)[:, None] * (sides + 1) + np.arange(sides)).ravel(); m = sides + 1
    k.add(P, np.stack([u.ravel(), v.ravel()], 1), np.concatenate([np.stack([i, i + 1, i + m], 1), np.stack([i + 1, i + m + 1, i + m], 1)]), BOX[box], out=lambda c: c * [1, 0, 1] + [0, 1e-4, 0])
    if cap: c = np.concatenate([[[0, y[-1], 0]], P.reshape(n, m, 3)[-1]]); j = np.arange(1, sides + 1); k.add(c, np.concatenate([[[0.5, 0.5]], np.stack([np.cos(th) * 0.45 + 0.5, np.sin(th) * 0.45 + 0.5], 1)]), np.stack([0 * j, j, j + 1], 1), BOX[cap], out=lambda c: np.array([0, 1.0, 0]))


def bottle():
    k = Kit(); turned(k, [(0.0345, 0), (0.0365, 0.004), (0.0365, 0.178), (0.0345, 0.190), (0.0275, 0.202), (0.0245, 0.206)], 'steel'); turned(k, [(0.0270, 0.205), (0.0275, 0.207), (0.0275, 0.238), (0.0250, 0.243)], 'black', cap='black'); a = np.linspace(0, np.pi, 9); P, uv, t, N = tube(np.stack([0.024 * np.cos(a), 0.240 + 0.022 * np.sin(a), 0 * a], 1), 0.0045, 6); k.add(P, uv, t, BOX['black'], normals=N); return done(k, ACCENT, KIND_HARD, 0.06)


def cup():
    k = Kit(); turned(k, [(0.0290, 0), (0.0298, 0.002), (0.0322, 0.030)], 'paper'); turned(k, [(0.0334, 0.030), (0.0378, 0.080)], 'sleeve'); turned(k, [(0.0366, 0.080), (0.0385, 0.103)], 'paper'); turned(k, [(0.0408, 0.102), (0.0410, 0.107), (0.0385, 0.110), (0.0360, 0.118)], 'white', cap='white'); return done(k, 0, KIND_HARD, 0.06)


def bag(name, src, flat):
    """A bag that has been put down. flat: on its back, the front pocket to the sky; otherwise it sits on its bottom and leans a little."""
    h, m = load_pack(os.path.join(WORK, 'bags', src)); lod = np.array(json.load(open(os.path.join(WORK, 'bags', 'lods.json')))['backpack' if 'backpack' in src else 'messenger'][0]).reshape(-1, 3); P, N, uv = m['pos'].astype(float) * 0.93, m['nrm'].astype(float), m['uv'].astype(float); used, inv = np.unique(lod, return_inverse=True); P, N, uv, ao, t = P[used], N[used], uv[used], m['ao'][used] / 255., inv.reshape(-1, 3); kind = m['kind'][used]
    if flat: R = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.0]]); P, N = P @ R.T, N @ R.T; P[:, 1] -= np.percentile(P[:, 1], 3); P[:, 1] = np.where(P[:, 1] < 0.03, P[:, 1] * 0.5 + 0.004, P[:, 1] - 0.011); P[:, 2] -= (P[:, 2].min() + P[:, 2].max()) / 2   # front (−z) up, top away
    else:
        y = P[:, 1] - P[:, 1].min(); H = y.max(); f = y / H; P[:, 2] += 0.075 * f ** 2; P[:, 1] = y * (1 - 0.06 * f) - 0.006; P[:, [0, 2]] *= (1 + 0.10 * np.exp(-(y / 0.05) ** 2))[:, None]; P[:, 0] += 0.018 * np.sin(f * 3.0); N = vnormals(P, t) * 0.5 + N * 0.5; N = unit(N); P[:, 2] -= (P[:, 2].min() + P[:, 2].max()) / 2
    P[:, 1] = np.maximum(P[:, 1], -0.012); parts = [dict(pos=P, nrm=N, uv=uv, ao=ao * (0.55 + 0.45 * np.clip(P[:, 1] / 0.07, 0, 1)), tri=t, kind=kind)]
    def strap(path, normal, width, thick, box, L=(0, 0.6), n=26, sect=5): p = catmull(np.array(path, float), n); q = catmull(np.array(normal, float), n); r = ribbon(p, unit(q), np.zeros((n, 1)), width, thick, box, L[0], L[1], sect); parts.append(dict(pos=r[0], nrm=r[1], uv=r[2], ao=np.full(len(r[0]), 0.85) * (0.55 + 0.45 * np.clip(r[0][:, 1] / 0.05, 0, 1)), tri=r[4], kind=np.zeros(len(r[0]), int)))
    if 'backpack' in src:
        s1, w1 = h['strapUV'], h['webUV']; top = P[:, 1].max() if not flat else 0
        if flat:   # one strap has slipped out from under it
            z1 = P[:, 2].max(); strap([(0.05, 0.03, z1 - 0.03), (0.13, 0.03, z1 + 0.02), (0.215, 0.012, z1 - 0.06), (0.225, 0.008, z1 - 0.19), (0.175, 0.012, z1 - 0.29), (0.12, 0.02, z1 - 0.33)], [(0, 1, 0)] * 6, 0.052, 0.010, s1)
        else:
            back = P[:, 2].max(); zt = back - 0.02
            for s, sag in ((1, 1.0), (-1, 0.72)): strap([(s * 0.055, top * 0.93, zt), (s * 0.068, top * 0.90, zt + 0.045 * sag), (s * 0.088, top * 0.70, zt + 0.070 * sag), (s * 0.100, top * 0.45, zt + 0.055 * sag), (s * 0.108, top * 0.22, zt + 0.022), (s * 0.112, top * 0.08, zt - 0.02)], [(0, 0.8, 0.6), (0, 0.6, 0.8), (0, 0.1, 1), (0, -0.1, 1), (0, -0.2, 1), (0, -0.2, 1)], 0.052, 0.010, s1)
    else:
        w1 = h['webUV']; z1 = P[:, 2].max(); strap([(-0.155, 0.03, z1 - 0.02), (-0.19, 0.012, z1 + 0.05), (-0.11, 0.006, z1 + 0.13), (0.03, 0.006, z1 + 0.10), (0.12, 0.010, z1 + 0.14), (0.20, 0.008, z1 + 0.05), (0.158, 0.03, z1 - 0.02)], [(0, 1, 0)] * 7, 0.036, 0.0035, w1, (0, 1), 40, 4)
    c = np.cumsum([0] + [len(p['pos']) for p in parts]); return dict(pos=np.concatenate([p['pos'] for p in parts]), nrm=np.concatenate([p['nrm'] for p in parts]), uv=np.concatenate([p['uv'] for p in parts]), ao=np.concatenate([p['ao'] for p in parts]), tri=np.concatenate([p['tri'] + o for p, o in zip(parts, c)]), slot=BAG, kind=np.concatenate([p['kind'] for p in parts]))


def main():
    L = {'rug_a': rug('rug_a', 1.32, 1.82, 5, 15), 'rug_b': rug('rug_b', 1.98, 2.02, 12, 24)}; maps = pictures(L); save_maps(OUT_, *maps)
    L.update(book=book(), books=books(), laptop=laptop(), bottle=bottle(), cup=cup(), pack=bag('pack', 'backpack/mesh.bin', False), pack_flat=bag('pack_flat', 'backpack/mesh.bin', True), satchel=bag('satchel', 'kit/messenger.bin', True)); out = {}
    for n, g in L.items():
        P = g['pos']; k = len(P); print(f"{n:10s} {k:5d} v {len(g['tri']):5d} t   {P.min(0).round(3)} … {P.max(0).round(3)}")
        out.update({f'{n}.pos': P.astype('<f4'), f'{n}.nrm': unit(g['nrm']).astype('<f4'), f'{n}.uv': g['uv'].astype('<f4'), f'{n}.joints': np.zeros((k, 4), 'u1'), f'{n}.weights': np.tile(np.array([255, 0, 0, 0], 'u1'), (k, 1)), f'{n}.ao': np.clip(g['ao'] * 255, 0, 255).astype('u1'), f'{n}.slot': np.full(k, g['slot'], 'u1'), f'{n}.kind': np.broadcast_to(np.asarray(g['kind'], 'u1'), k).copy(), f'{n}.opaque': g['tri'].astype('<u4')})
    save_pack(os.path.join(OUT_, 'things.bin'), {'parts': list(L)}, out)


if __name__ == '__main__': main()
