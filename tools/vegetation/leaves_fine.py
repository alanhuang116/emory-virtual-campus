"""The ten loose leaves of the lawn once more, as fine as the scans allow, for the eye that comes near: an atlas of 4 x 3 tiles of 1024 pixels.

leaves-fine.webp: colour relative to the mean of the leaf (0.22 = the mean, linear, stored as sRGB) and outline; leaves-fine-n.webp: slope along x and y, veins (0.5 = none).
The leaves are those of pack_tiles.py (SINGLES), so that a leaf keeps its outline when it changes from one picture to the other.

  python -I -X utf8 tools/vegetation/leaves_fine.py [--out folder]

Needs the 4K scans of ambientCG (CC0) in .cache/vegetation/src/<name>_4K/x: LeafSet012, LeafSet013, LeafSet028, and the sprites of sprites.py and sprites_custom.py. The numbers it prints (size and place of each leaf in its
tile) are the table FINE of src/world/vegetation/litter.ts.
"""
import os, sys
import numpy as np, cv2
from scipy import ndimage as ndi
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')).replace('\\', '/'); SRC = ROOT + '/.cache/vegetation/src/'; SPR = ROOT + '/.cache/vegetation/sprites/'
OUT = (os.path.abspath(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else ROOT + '/public/assets/vegetation') + '/'; os.makedirs(OUT, exist_ok=True)
T = 1024
ROT = {'up': 0, 'right': 1, 'left': -1}
LEAVES = [('oak', 'LeafSet012', 0, 'left', .46, .86), ('oak2', 'LeafSet012', 3, 'left', .40, .86), ('maple', 'LeafSet028', 0, 'right', .76, .86), ('maple2', 'LeafSet028', 3, 'right', .78, .86), ('tulip_0', None, 0, '', .84, .94), ('tulip_2', None, 0, '', .86, .94), ('gum_0', None, 0, '', .90, .94), ('gum_2', None, 0, '', .88, .94), ('willow', 'LeafSet013', 0, 'up', .22, .86), ('beech', 'LeafSet014_1', 0, '', .46, .86)]
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-9, None) ** (1 / 2.4) - .055)
def bleed(rgb, a):
    i = ndi.distance_transform_edt(~(a > .9), return_distances=False, return_indices=True); return rgb[i[0], i[1]]
CACHE = {}
def sheet(name, tip):
    if name in CACHE: return CACHE[name]
    d = SRC + name + '_4K/x/'; rd = lambda w: cv2.imread(d + f'{name}_4K-PNG_{w}.png', -1); f = lambda x: x.astype(np.float32) / (65535. if x.dtype == np.uint16 else 255.)
    col, op, n = f(rd('Color'))[..., 2::-1], f(rd('Opacity')), f(rd('NormalGL'))[..., 2::-1] * 2 - 1; op = op if op.ndim == 2 else op[..., 0]; k = ROT[tip]
    col, op, n = np.rot90(col, k), np.rot90(op, k), np.rot90(n, k); c, s = {0: (1, 0), 1: (0, 1), -1: (0, -1)}[k]; n = np.stack([c * n[..., 0] - s * n[..., 1], s * n[..., 0] + c * n[..., 1], n[..., 2]], -1)
    m = ndi.binary_opening(op > .5, iterations=4); lab, cnt = ndi.label(ndi.binary_dilation(m, iterations=12)); b = ndi.find_objects(lab); area = ndi.sum(m, lab, range(1, cnt + 1)); keep = [i for i in range(cnt) if area[i] > .15 * np.max(area)]
    keep.sort(key=lambda i: (round(b[i][0].start / op.shape[0] * 5), b[i][1].start)); CACHE[name] = [(col[b[i]], op[b[i]] * (lab[b[i]] == i + 1), n[b[i]]) for i in keep]; print(name, [(x[1].shape) for x in CACHE[name]]); return CACHE[name]
C = np.zeros((3 * T, 4 * T, 4), np.uint8); N = np.zeros((3 * T // 2, 4 * T // 2, 3), np.uint8); N[:] = 128; rows = []
for i, (name, set1, nth, tip, hw, hh) in enumerate(LEAVES):
    if tip: rgb, a, n = sheet(set1, tip)[nth]
    else:
        f = SPR + (set1 or name); im = cv2.imread(f + '.png', -1).astype(np.float32) / 255; nn = cv2.imread(f + '_n.png', -1); ys, xs = np.where(im[..., 3] > .5); b = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; rgb, a = im[..., 2::-1][b], im[..., 3][b]; n = (nn[..., 2::-1].astype(np.float32) / 127.5 - 1)[b] if nn is not None else np.dstack([a * 0, a * 0, a * 0 + 1])
    h, w = a.shape; big = 480 / 512 * 464 / 512; oh, ow = big * h / max(h, w), big * w / max(h, w); cy = big - oh; k = .965 / max(oh, ow); H = int(round(oh * k * T)); W = int(round(ow * k * T)); sc = H / h; ip = cv2.INTER_AREA if sc < 1 else cv2.INTER_CUBIC
    L = lin(bleed(rgb, a)).astype(np.float32); solid = a > .6; mean = L[solid].mean(0); rel = L / np.maximum(mean, .004) * .22; lum = L @ np.array([.2126, .7152, .0722], np.float32)
    # veins: lines that are lighter or darker than the leaf round them, and the ridges of the relief
    s = h / 90; soft = lambda x, q: cv2.GaussianBlur(x * solid, (0, 0), q) / np.maximum(cv2.GaussianBlur(solid.astype(np.float32), (0, 0), q), 1e-3); v = np.log(np.maximum(lum, .003)); v = soft(v, s * .12) - soft(v, s); bend = -(np.gradient(soft(n[..., 0], s * .15), axis=1) - np.gradient(soft(n[..., 1], s * .15), axis=0)); q = lambda x: x / max(np.percentile(np.abs(x[solid]), 98), 1e-6)
    v = np.clip(q(v) * .6 * np.sign((q(v) * np.clip(q(bend), 0, 1))[solid].mean()) + q(bend) * .5, -1, 1)
    up = lambda x, W, H: cv2.resize(x.astype(np.float32), (W, H), interpolation=ip); A = np.clip(up(a, W, H), 0, 1); y0, x0 = i // 4 * T, i % 4 * T; top, left = y0 + (T - H) // 2, x0 + (T - W) // 2
    tileA = np.zeros((T, T), np.float32); tileC = np.zeros((T, T, 3), np.float32); tileA[top - y0:top - y0 + H, left - x0:left - x0 + W] = A; tileC[top - y0:top - y0 + H, left - x0:left - x0 + W] = np.clip(up(rel, W, H), 0, 1); tileC = bleed(tileC, tileA)
    C[y0:y0 + T, x0:x0 + T, :3] = (srgb(tileC)[..., ::-1] * 255 + .5).astype(np.uint8); C[y0:y0 + T, x0:x0 + T, 3] = (tileA * 255 + .5).astype(np.uint8)
    t2 = T // 2; H2, W2 = H // 2, W // 2; tn = np.zeros((t2, t2, 3), np.float32); tn[(t2 - H2) // 2:(t2 - H2) // 2 + H2, (t2 - W2) // 2:(t2 - W2) // 2 + W2] = np.dstack([up(bleed(n[..., 0], a), W2, H2), up(bleed(n[..., 1], a), W2, H2), up(bleed(v, a), W2, H2)]); N[y0 // 2:y0 // 2 + t2, x0 // 2:x0 // 2 + t2] = (np.clip(tn[..., ::-1] * .5 + .5, 0, 1) * 255 + .5).astype(np.uint8)
    ys, xs = np.where(tileA > .5); rows.append((name, round((xs.max() - xs.min()) / T, 3), round((ys.max() - ys.min()) / T, 3), round(k, 4), round(cy, 4), [round(float(x), 3) for x in mean], (h, w))); print(rows[-1])
cv2.imwrite(OUT + 'leaves-fine.webp', C, [cv2.IMWRITE_WEBP_QUALITY, 86]); cv2.imwrite(OUT + 'leaves-fine-n.webp', N, [cv2.IMWRITE_WEBP_QUALITY, 88]); print([(f, os.path.getsize(OUT + f)) for f in ('leaves-fine.webp', 'leaves-fine-n.webp')])
