"""Rocketbox avatar(s) → one mesh, one atlas per person (.cache/work/characters/people/<id>/).

  python -I -X utf8 build_people.py [id …] [--jobs N]

For everybody in cast.json: put head and body together, clean prints, find skin / cloth / hair texels, pack all UV islands into one
atlas at the detail each deserves, bake colour, normal and data maps, reduce 80 bones to 38, derive lid weights from the blink shape
and bake ambient occlusion.  encode.mjs turns the result into the files the game loads.
"""
import glob, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from PIL import Image
from common import *
from glasses import glasses
from knitwear import Cap, cloth as knitted

A = 2048            # atlas size; the crowd uses it at half size
SLOT = {'none': 0, 'top': 1, 'bottom': 2, 'shoes': 3, 'hair': 4, 'accent': 5}
PALE = 0.15   # as bright (in linear light) as skin: where such cloth ends, the texture filter mixes it with what is beside it, and a brighter one would show as a pale rim round sleeves, necks and caps, the wider the farther away
KIND = {'cloth': 0, 'skin': 1, 'eye': 2, 'mouth': 3, 'hair': 4, 'shoe': 5, 'card': 6, 'lash': 7, 'glass': 8}
BLINK = 0.62        # radians the shared lid bone turns for a closed eye
# What a face can do, mixed from the scan's own shapes; stored as offsets per vertex, for the finest level of detail.
FACE = [('open', {'AA_VI_10_aa': 1}), ('wide', {'AA_VI_11_E': 0.6, 'AA_VI_12_I': 0.5}), ('round', {'AA_VI_13_O': 0.5, 'AA_VI_14_U': 0.6}), ('press', {'AA_VI_01_PP': 1}), ('teeth', {'AA_VI_02_FF': 0.8, 'AA_VI_07_SS': 0.2}),
        ('smile', {'AK_44_MouthSmileLeft': 1, 'AK_45_MouthSmileRight': 1, 'AK_07_CheekSquintLeft': 0.6, 'AK_08_CheekSquintRight': 0.6}), ('brow', {'AK_03_BrowInnerUp': 0.8, 'AK_04_BrowOuterUpLeft': 0.8, 'AK_05_BrowOuterUpRight': 0.8}), ('frown', {'AK_01_BrowDownLeft': 0.8, 'AK_02_BrowDownRight': 0.8, 'AK_19_EyeSquintLeft': 0.5, 'AK_20_EyeSquintRight': 0.5})]


def tex(m, role, kind, mode='RGB'):
    mats = [x for x in m['mats'] if x.endswith(role)]
    if not mats: return None
    f = [x for q in ('.tga', '.png', '_*.tga') for x in sorted(glob.glob(glob.escape(os.path.join(m['tex'], f'{mats[0]}_{kind}')) + q))]   # some have the name of a colour at the end
    return np.array(Image.open(f[0]).convert(mode)) if f else None


def px_rect(r, s=2048): return [int(round(v * s)) for v in r]


def clean(maps, jobs):
    """Take prints off garments: clone a clean piece of the same cloth into the rectangle (gradient domain), in colour, normal and specular."""
    for j in jobs:
        if 'desat' in j:   # loud greens and purples on otherwise neutral clothes → grey; warm hues (skin, leather) are left alone
            im = maps[j['map'] + '_color']
            for q in j['desat']:
                x0, y0, x1, y1 = px_rect(q); L = lab(im[y0:y1, x0:x1]); k = np.clip((np.hypot(L[..., 1], L[..., 2]) - 5) / 6, 0, 1) * np.clip((np.maximum(-L[..., 1], -L[..., 2]) - 1) / 4, 0, 1); L[..., 1:] *= (1 - 0.95 * cv2.GaussianBlur(k, (0, 0), 1.0))[..., None]
                im[y0:y1, x0:x1] = np.clip(cv2.cvtColor(L, cv2.COLOR_LAB2RGB) * 255 + 0.5, 0, 255).astype(np.uint8)
            continue
        if 'grey' in j:   # reddish cloth → neutral, so that a dye takes evenly, shadows included
            im = maps[j['map'] + '_color']
            for q in j['grey']: x0, y0, x1, y1 = px_rect(q); L = lab(im[y0:y1, x0:x1]); k = np.clip((L[..., 1] - 2.5) / 4, 0, 1); L[..., 1:] *= (1 - 0.94 * cv2.GaussianBlur(k, (0, 0), 1.0))[..., None]; im[y0:y1, x0:x1] = np.clip(cv2.cvtColor(L, cv2.COLOR_LAB2RGB) * 255 + 0.5, 0, 255).astype(np.uint8)
            continue
        if 'unprint' in j:   # coloured artwork on dark cloth → the cloth around it, with the cloth's own grain
            im = maps[j['map'] + '_color']
            for q in j['unprint']:
                x0, y0, x1, y1 = px_rect(q); L = lab(im[y0:y1, x0:x1]); c = np.hypot(L[..., 1], L[..., 2]); m = ((c > 6) & (np.minimum(L[..., 1], L[..., 2]) < -1)).astype(np.uint8)
                cord = np.zeros_like(m)
                for r in j.get('keep', []):   # green cords stay, the purple drawing behind them goes
                    kx0, ky0, kx1, ky1 = px_rect(r); cord[max(0, ky0 - y0):max(0, ky1 - y0), max(0, kx0 - x0):max(0, kx1 - x0)] = 1
                cord &= (((L[..., 1] < -3) & (L[..., 2] > 0)) | ((L[..., 0] > 55) & (c < 8))).astype(np.uint8); cord = cv2.dilate(cv2.morphologyEx(cord, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), np.ones((3, 3), np.uint8))
                m = cv2.dilate(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)), np.ones((9, 9), np.uint8)); m[cord > 0] = 0; lit = (L[..., 0] > 1.5).astype(np.float32); v = (1 - m) * (1 - cv2.dilate(cord, np.ones((15, 15), np.uint8))) * lit; num = den = 0
                for sg in (9, 30, 90): g_ = cv2.GaussianBlur(v, (0, 0), sg)[..., None]; num = num + cv2.GaussianBlur(L * v[..., None], (0, 0), sg) * 0.03 ** (sg / 30); den = den + g_ * 0.03 ** (sg / 30)
                bg = num / np.maximum(den, 1e-9); hf = np.clip(L - cv2.GaussianBlur(L, (0, 0), 3), -2.5, 2.5); hf[m > 0] = 0; hf = np.where((m > 0)[..., None], np.roll(hf, (37, 61), (0, 1)), hf); a = cv2.GaussianBlur((m > 0).astype(np.float32), (0, 0), 1.6)[..., None]; L = (L * (1 - a) + (bg + hf) * a).astype(np.float32)
                im[y0:y1, x0:x1] = np.clip(cv2.cvtColor(L, cv2.COLOR_LAB2RGB) * 255 + 0.5, 0, 255).astype(np.uint8)
            continue
        if 'shift' in j:   # cloth of the right lightness but the wrong blue: move its colour in Lab
            im = maps[j['map'] + '_color']
            for q in j['shift']: x0, y0, x1, y1 = px_rect(q); L = lab(im[y0:y1, x0:x1]); k = np.clip((-L[..., 2] - 1) / 4, 0, 1) * np.clip(L[..., 0] / 30, 0, 1); L[..., 1] += j['ab'][0] * k; L[..., 2] += j['ab'][1] * k; im[y0:y1, x0:x1] = np.clip(cv2.cvtColor(L, cv2.COLOR_LAB2RGB) * 255 + 0.5, 0, 255).astype(np.uint8)
            continue
        if 'inside' in j:   # the inner side of a collar, painted black: cloth in the shade
            im = maps[j['map'] + '_color']; x0, y0, x1, y1 = px_rect(j['inside']); k = cv2.GaussianBlur(cv2.dilate((lab(im[y0:y1, x0:x1])[..., 0] < 14).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 1.5)[..., None]; c = np.array([int(j['to'][i:i + 2], 16) for i in (1, 3, 5)])
            im[y0:y1, x0:x1] = np.clip(im[y0:y1, x0:x1] * (1 - k) + c * k + 0.5, 0, 255).astype(np.uint8); continue
        if 'wash' in j:   # smears on a face: skin that is darker or greener than the clean skin round it gets its colour; pores, wrinkles and stubble stay
            im = maps[j['map'] + '_color']
            for q in j['wash'] * 2:
                x0, y0, x1, y1 = px_rect(q); L = lab(im[y0:y1, x0:x1]).astype(np.float32); s_ = cv2.GaussianBlur(cv2.erode(np.clip((cv2.GaussianBlur(L[..., 0], (0, 0), 4) - j.get('dark', 27)) / 7, 0, 1).astype(np.float32), np.ones((13, 13), np.uint8)), (0, 0), 4); m_ = np.median(L[s_ > 0.9], 0); bl = lambda a, w, g: cv2.GaussianBlur(a * w[..., None], (0, 0), g) / (cv2.GaussianBlur(w, (0, 0), g)[..., None] + 1e-4)
                w = s_ * np.clip((L[..., 0] - m_[0] + 3) / 4, 0.002, 1) * np.clip((L[..., 1] - m_[1] + 1) / 3, 0.002, 1); T = bl(L, w, 40); low = bl(L, s_, 3.5); k = s_ * np.clip(((T[..., 0] - low[..., 0]) + 1.6 * np.maximum(T[..., 1] - low[..., 1], 0) - 1.5) / 4, 0, 1)
                h_, w_ = k.shape; yy, xx = np.mgrid[:h_, :w_]; k = k * np.clip(np.minimum(np.minimum(xx, w_ - 1 - xx), np.minimum(yy, h_ - 1 - yy)) / 16, 0, 1); L = (L + (T - low) * k[..., None]).astype(np.float32); im[y0:y1, x0:x1] = np.clip(cv2.cvtColor(L, cv2.COLOR_LAB2RGB) * 255 + 0.5, 0, 255).astype(np.uint8)
            continue
        if 'thread' in j:   # the cord of a necklace, painted on the skin: thin and darker than what is above and below it
            im = maps[j['map'] + '_color']
            for q in j['thread']:
                x0, y0, x1, y1 = px_rect(q); g = cv2.GaussianBlur(cv2.cvtColor(im[y0:y1, x0:x1], cv2.COLOR_RGB2GRAY), (0, 0), 1.0); m = (cv2.morphologyEx(g, cv2.MORPH_CLOSE, np.ones((25, 9), np.uint8)).astype(int) - g > j.get('dark', 14)).astype(np.uint8); n, l, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 9), np.uint8)), connectivity=8)
                m = np.isin(l, [i for i in range(1, n) if st[i, cv2.CC_STAT_WIDTH] > 70 and st[i, cv2.CC_STAT_AREA] < 24 * st[i, cv2.CC_STAT_WIDTH]]).astype(np.uint8); m = cv2.dilate(m, np.ones((13, 9), np.uint8)); im[y0:y1, x0:x1] = cv2.inpaint(im[y0:y1, x0:x1], m, 5, cv2.INPAINT_TELEA)
                nm = maps.get(j['map'] + '_normal'); k = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2)[..., None]
                if nm is not None: nm[y0:y1, x0:x1] = np.clip(nm[y0:y1, x0:x1] * (1 - k) + cv2.GaussianBlur(nm[y0:y1, x0:x1], (0, 0), 14) * k + 0.5, 0, 255).astype(np.uint8)
            continue
        if 'unshade' in j:   # the shadow of the hair this body was made for, painted into its shirt: as light, and of the same colour, as the cloth in the second rectangle
            im = maps[j['map'] + '_color']; x0, y0, x1, y1 = px_rect(j['unshade']); u0, v0, u1, v1 = px_rect(j['like']); like = np.median(srgb2lin(im[v0:v1, u0:u1] / 255.).reshape(-1, 3), 0); q = srgb2lin(im[y0:y1, x0:x1] / 255.)
            low = srgb2lin(cv2.GaussianBlur(cv2.medianBlur(im[y0:y1, x0:x1], 25).astype(np.float32), (0, 0), 1.5) / 255.); g = np.clip(like / np.maximum(low, 1e-3), 1, 6); g = 1 + (g - 1) * np.clip((g.max(-1, keepdims=True) - 1.05) / 0.15, 0, 1)   # the median keeps the edge of the shadow where it is; cloth that is nearly right stays as it is
            im[y0:y1, x0:x1] = np.clip(lin2srgb(np.clip(q * g, 0, 1)) * 255 + 0.5, 0, 255).astype(np.uint8)
            continue
        if 'poly' in j:   # a mark or a stripe of any outline: drawn over from what is round it
            m8 = np.zeros((2048, 2048), np.uint8)
            for q in j['poly']: cv2.fillPoly(m8, [np.round(np.array(q) * 2048).astype(np.int32)], 255)
            m8 = cv2.dilate(m8, np.ones((5, 5), np.uint8)); ys, xs = np.nonzero(m8); sub = (slice(max(0, ys.min() - 40), ys.max() + 41), slice(max(0, xs.min() - 40), xs.max() + 41))
            for k in j.get('maps', ('color', 'normal', 'specular')):
                if maps.get(j['map'] + '_' + k) is not None: im = maps[j['map'] + '_' + k]; im[sub] = cv2.inpaint(im[sub], m8[sub], 5, cv2.INPAINT_TELEA)
            continue
        x0, y0, x1, y1 = px_rect(j['rect']); w, h = x1 - x0, y1 - y0
        for k in j.get('maps', ('color', 'normal', 'specular')):
            im = maps.get(j['map'] + '_' + k)
            if im is None: continue
            if 'fill' in j:   # plain colour with soft edges (sRGB hex)
                if k == 'color': c = [int(j['fill'][i:i + 2], 16) for i in (1, 3, 5)]; im[y0:y1, x0:x1] = np.clip(np.array(c) * (0.75 + 0.5 * cv2.GaussianBlur(np.random.default_rng(1).random((h, w), np.float32), (0, 0), 1.0))[..., None], 0, 255).astype(np.uint8)
                elif k == 'normal': im[y0:y1, x0:x1] = (127, 127, 255)
                else: im[y0:y1, x0:x1] = 30
            elif 'blur' in j:   # keep the folds, lose the drawing
                f = max(4, int(0.08 * min(w, h))); mask = np.zeros((h, w), np.float32); mask[f:-f, f:-f] = 1; mask = cv2.GaussianBlur(mask, (0, 0), f / 2)[..., None]; bg = im[y0:y1, x0:x1].astype(np.float32); o = cv2.GaussianBlur(cv2.medianBlur(im[y0:y1, x0:x1], 31), (0, 0), j['blur']); o = o + np.random.default_rng(2).normal(0, j.get('noise', 1.5), (h, w, 1))
                im[y0:y1, x0:x1] = np.clip(bg * (1 - mask) + o * mask, 0, 255).astype(np.uint8)
            elif 'from' in j:
                sx, sy = px_rect(j['from'] + [0, 0])[:2]; patch = im[sy:sy + h, sx:sx + w].copy()
                if j.get('flip'): patch = patch[::-1].copy()
                # keep the low frequencies of the destination border, take the fine detail of the patch
                mask = np.zeros((h, w), np.float32); f = max(6, int(j.get('feather', 0.12) * min(w, h))); mask[f:-f, f:-f] = 1; mask = cv2.GaussianBlur(mask, (0, 0), f / 2)[..., None]
                bg = im[y0:y1, x0:x1].astype(np.float32); m8 = np.full((h, w), 255, np.uint8); m8[:3] = m8[-3:] = 0; m8[:, :3] = m8[:, -3:] = 0
                big = im[max(0, y0 - 8):y1 + 8, max(0, x0 - 8):x1 + 8].copy(); c = (w // 2 + min(8, x0), h // 2 + min(8, y0))
                out = cv2.seamlessClone(patch, big, m8, c, cv2.NORMAL_CLONE)[min(8, y0):min(8, y0) + h, min(8, x0):min(8, x0) + w].astype(np.float32)
                im[y0:y1, x0:x1] = np.clip(bg * (1 - mask) + out * mask, 0, 255).astype(np.uint8)
            else:
                m8 = np.zeros(im.shape[:2], np.uint8); m8[y0:y1, x0:x1] = 255
                p = 40; sub = (slice(max(0, y0 - p), y1 + p), slice(max(0, x0 - p), x1 + p)); im[sub] = cv2.inpaint(im[sub], m8[sub], 7, cv2.INPAINT_TELEA)


def lab(rgb): return cv2.cvtColor(rgb.astype(np.float32) / 255 if rgb.dtype == np.uint8 else rgb.astype(np.float32), cv2.COLOR_RGB2LAB)


def bare_skin(color, hands, on, rects):
    """Where a body map shows skin: the hands, and in the rectangles whatever has their colour."""
    S = 2048; bsk = np.zeros((S, S), np.float32); Lb = lab(cv2.GaussianBlur(color, (0, 0), 1.2)); mid = np.median(Lb[hands], 0) if hands.any() else np.array([65, 15, 20.])
    for r in rects:
        x0, y0, x1, y1 = px_rect(r); sub = Lb[y0:y1, x0:x1]; c = sub[on[y0:y1, x0:x1]]
        near = c[np.linalg.norm((c - mid) / [2.2, 1, 1], axis=1) < 16]; m2 = np.median(near, 0) if len(near) > 200 else mid
        d = np.sqrt((((sub - m2) / [30, 13, 13]) ** 2).sum(-1)); bsk[y0:y1, x0:x1] = np.maximum(bsk[y0:y1, x0:x1], np.clip((1.5 - d) * 2, 0, 1))
    bsk = cv2.morphologyEx(bsk, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); bsk[hands] = 1; return cv2.GaussianBlur(bsk, (0, 0), 1.0)


def head_skin(color, over):
    """Skin likelihood on a head map. All heads share the same face layout, so fixed seed areas work."""
    S = 1024; im = lab(cv2.resize(color, (S, S), interpolation=cv2.INTER_AREA)); im = cv2.GaussianBlur(im, (0, 0), 1.2)
    def seed(rs): return np.concatenate([im[int(r[1] * S):int(r[3] * S), int(r[0] * S):int(r[2] * S)].reshape(-1, 3) for r in rs])
    sk = seed([[0.41, 0.32, 0.59, 0.37], [0.36, 0.5, 0.64, 0.57], [0.45, 0.22, 0.55, 0.25]]); hr = seed([[0.05, 0.10, 0.24, 0.24], [0.76, 0.10, 0.95, 0.24]]); sk = sk[np.abs(sk[:, 0] - np.median(seed([[0.41, 0.32, 0.59, 0.37]])[:, 0])) < 16]   # a beard or the edge of a cap is not the skin
    hr = hr[hr[:, 0] > 2]
    d = lambda s: np.sqrt((((im - np.median(s, 0)) / (np.std(s, 0) * 1.0 + np.array([7, 3, 3]))) ** 2).sum(-1))
    p = 1 / (1 + np.exp(np.clip((d(sk) - d(hr)) * 1.4, -30, 30)))
    yy, xx = np.mgrid[0:S, 0:S] / S
    face = np.clip(1 - np.hypot((xx - 0.5) / 0.13, (yy - 0.35) / 0.10), 0, 1); p = np.maximum(p, np.minimum(1, face * 4))   # lids, brows and lips belong to the face
    if over == 'all': p[:] = 1
    return cv2.resize(cv2.GaussianBlur(p.astype(np.float32), (0, 0), 1.5), (2048, 2048), interpolation=cv2.INTER_LINEAR)


def tidy(sk, uv, lab_, color, S=1024):
    """One look at colours takes light strands for skin and brows, necklaces or shadows for hair. Pieces of hair are hair altogether; on the piece with the face
    only what is large stays: the face with ears and neck, a bald crown, the two halves of the hair."""
    sk = cv2.resize(sk, (S, S), interpolation=cv2.INTER_AREA); n = np.bincount(lab_); face = int(np.argmax(n)); on = raster(uv[lab_ == face] * S, size=S).astype(bool); a = on.sum(); yy, xx = np.mgrid[0:S, 0:S] / S
    L = lab(cv2.resize(color, (S, S), interpolation=cv2.INTER_AREA))[..., 0]; sk = np.maximum(sk, on * np.clip((yy - 0.52) / 0.05, 0, 1) * (np.abs(xx - 0.5) < 0.36) * np.clip((L - 9) / 8, 0, 1)).astype(np.float32)   # the throat, also of somebody whose hair is as light as the skin
    s = (sk > 0.5) & on
    k, L, st, _ = cv2.connectedComponentsWithStats(s.astype(np.uint8), connectivity=4); big = int(np.argmax(st[1:, 4])) + 1
    for i in range(1, k):   # skin among the hair
        if i != big and st[i, 4] < 0.012 * a: s[L == i] = False
    k, L, st, _ = cv2.connectedComponentsWithStats((~s & on).astype(np.uint8), connectivity=4)
    for i in range(1, k):   # hair on the skin
        if st[i, 4] < 0.012 * a: s[L == i] = True
    was = (sk > 0.5) & on; w = cv2.GaussianBlur(s.astype(np.float32), (0, 0), 1.5); d = cv2.GaussianBlur(cv2.dilate(((s != was) & on).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 2.0)
    edge = np.minimum(cv2.distanceTransform((s | ~on).astype(np.uint8), cv2.DIST_L2, 5), 99) + np.minimum(cv2.distanceTransform((~s).astype(np.uint8), cv2.DIST_L2, 5), 99); d = np.maximum(d, np.clip((edge - 8) / 12, 0, 1)); out = np.where(on, sk * (1 - d) + w * d, 0)   # soft along the hairline, sure of itself away from it
    for i in range(len(n)):
        if i == face: continue
        q = raster(uv[lab_ == i] * S, size=S).astype(bool) & ~on
        if q.any(): out[cv2.dilate(q.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~on] = 1.0 if (sk[q] > 0.5).mean() > 0.9 else 0.0
    return cv2.resize(out.astype(np.float32), (2048, 2048), interpolation=cv2.INTER_LINEAR)


def garment_mask(L, region, ref, tolL, tolC):
    d = L - ref; e = np.sqrt((d[..., 0] / tolL) ** 2 + (d[..., 1] / tolC) ** 2 + (d[..., 2] / tolC) ** 2)
    return np.clip(1.6 - e, 0, 1) * region


def raster(polys, val=None, size=2048):
    im = np.zeros((size, size), np.uint8 if val is None else np.int32)
    for i, t in enumerate(polys): cv2.fillConvexPoly(im, np.round(t * 16).astype(np.int32), 1 if val is None else int(val[i]), shift=4)
    return im


def nearest_fill(im, valid):
    """Replace invalid texels by the nearest valid one."""
    _, lab_ = cv2.distanceTransformWithLabels((~valid).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    lut = np.zeros(lab_.max() + 1, np.int64); ii = np.nonzero(valid.ravel())[0]; lut[lab_.ravel()[ii]] = ii
    return im.reshape(-1, *im.shape[2:])[lut[lab_]]


def ao_bake(P, N, tris, weight, maxd=0.32, ns=64):
    import numba as nb
    @nb.njit(parallel=True, fastmath=True)
    def run(P, N, A, E1, E2, w, D, maxd):
        out = np.zeros(len(P), np.float32)
        for i in nb.prange(len(P)):
            n = N[i]; s = 1.0 if n[2] >= 0 else -1.0; a = -1.0 / (s + n[2]); b = n[0] * n[1] * a
            tx, ty, tz = 1 + s * n[0] * n[0] * a, s * b, -s * n[0]; bx, by, bz = b, s + n[1] * n[1] * a, -n[1]
            ox, oy, oz = P[i, 0] + n[0] * 0.003, P[i, 1] + n[1] * 0.003, P[i, 2] + n[2] * 0.003; acc = 0.0
            for k in range(len(D)):
                d0, d1, d2 = D[k]; dx = tx * d0 + bx * d1 + n[0] * d2; dy = ty * d0 + by * d1 + n[1] * d2; dz = tz * d0 + bz * d1 + n[2] * d2; occ = 0.0
                for t in range(len(A)):
                    px = dy * E2[t, 2] - dz * E2[t, 1]; py = dz * E2[t, 0] - dx * E2[t, 2]; pz = dx * E2[t, 1] - dy * E2[t, 0]
                    det = E1[t, 0] * px + E1[t, 1] * py + E1[t, 2] * pz
                    if abs(det) < 1e-12: continue
                    inv = 1.0 / det; sx = ox - A[t, 0]; sy = oy - A[t, 1]; sz = oz - A[t, 2]; u = (sx * px + sy * py + sz * pz) * inv
                    if u < 0 or u > 1: continue
                    qx = sy * E1[t, 2] - sz * E1[t, 1]; qy = sz * E1[t, 0] - sx * E1[t, 2]; qz = sx * E1[t, 1] - sy * E1[t, 0]; v = (dx * qx + dy * qy + dz * qz) * inv
                    if v < 0 or u + v > 1: continue
                    h = (E2[t, 0] * qx + E2[t, 1] * qy + E2[t, 2] * qz) * inv
                    if h > 1e-4 and h < maxd:
                        o = w[t] * (1 - h / maxd)
                        if o > occ: occ = o
                acc += occ
            out[i] = 1 - acc / len(D)
        return out
    k = np.arange(ns) + 0.5; r = np.sqrt(k / ns); ph = k * 2.399963; D = np.stack([r * np.cos(ph), r * np.sin(ph), np.sqrt(1 - k / ns)], 1)
    A_ = tris[:, 0]; return run(P.astype(np.float64), N.astype(np.float64), A_.astype(np.float64), (tris[:, 1] - A_).astype(np.float64), (tris[:, 2] - A_).astype(np.float64), weight.astype(np.float64), D, maxd)


def loop_of(tv, P):
    """Neck boundary loop: the longest open edge loop around the neck, as ordered vertex ids (welded)."""
    q = np.round(P * 20000).astype(np.int64); _, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.ravel(); first = np.full(inv.max() + 1, -1); first[inv[::-1]] = np.arange(len(P))[::-1]
    t = inv[tv]; e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); S = set(map(tuple, e.tolist())); nx = {}
    for a, b in S:
        if (b, a) not in S: nx[a] = b
    best = []; used = set()
    for a in list(nx):
        l = []; c = a
        while c in nx and c not in used: l.append(c); used.add(c); c = nx[c]
        p = P[first[l]] if l else np.zeros((1, 3))
        if len(l) > len(best) and 1.3 < p[:, 1].mean() < 1.62 and np.ptp(p[:, 0]) > 0.1: best = l
    return first[best], inv


def fit_neck(H, hv, hd, B, bv):
    """Move the lower rim of a foreign head onto this body's collar, fading out up the neck."""
    lh, _ = loop_of(hd, H); lb, _ = loop_of(bv, B)
    ph, pb = H[lh], B[lb]; pb = np.concatenate([pb, pb[:1]]); c = pb[:-1].mean(0)
    seg = np.concatenate([pb[i] + (pb[i + 1] - pb[i]) * np.linspace(0, 1, 24, endpoint=False)[:, None] for i in range(len(pb) - 1)])
    ang = lambda p: np.arctan2(p[:, 0] - c[0], p[:, 2] - c[2])
    sa, ha = ang(seg), ang(ph); d = np.abs(np.angle(np.exp(1j * (ha[:, None] - sa[None])))); tgt = seg[np.argmin(d, 1)]
    inward = (c - tgt) * np.array([1, 0, 1]); inward /= np.linalg.norm(inward, axis=1)[:, None] + 1e-9; tgt = tgt + inward * 0.0003 + np.array([0, -0.0003, 0])
    disp = tgt - ph; ids = np.unique(hv); D = np.linalg.norm(H[ids][:, None] - ph[None], axis=2); w = 1 / (D ** 3 + 1e-9); u = (w[..., None] * disp[None]).sum(1) / w.sum(1)[:, None]
    f = np.clip(1 - D.min(1) / 0.075, 0, 1); f = f * f * (3 - 2 * f); out = H.copy(); out[ids] += u * f[:, None]
    print(f'   neck: rim moved {np.linalg.norm(disp, axis=1).mean() * 1000:.1f} mm mean, {np.linalg.norm(disp, axis=1).max() * 1000:.1f} max'); return out, seg, c, (np.repeat(lb, 24), np.repeat(np.roll(lb, -1), 24), np.tile(np.linspace(0, 1, 24, endpoint=False), len(lb)))


def tone_match(color, mask, src_stats, dst_stats):
    """Shift skin texels from one tone to another in Lab (mean and spread)."""
    L = lab(color); (m0, s0), (m1, s1) = src_stats, dst_stats; k = np.clip(s1 / np.maximum(s0, 1), 0.6, 1.5)
    out = cv2.cvtColor(np.clip((L - m0) * k + m1, [0, -127, -127], [100, 127, 127]).astype(np.float32), cv2.COLOR_LAB2RGB) * 255
    m = mask[..., None]; return np.clip(color * (1 - m) + out * m, 0, 255).astype(np.uint8)


def natural_skin(maps, masks, ref):
    """The scans are a little too colourful and a few are plainly yellow: pull the median hue and chroma of the skin towards measured values."""
    p = lab(maps['head_color'])[ref]; p = p[p[:, 0] > np.percentile(p[:, 0], 25)]; a, b = np.median(p[:, 1]), np.median(p[:, 2]); c, h = np.hypot(a, b), np.arctan2(b, a); k = min(1, (24.5 + max(0, c - 24.5) * 0.35) / c); dh = np.clip(h, np.deg2rad(46), np.deg2rad(59)) - h
    for key, m in masks.items():
        L = lab(maps[key]); x, y = L[..., 1].copy(), L[..., 2].copy(); L[..., 1] = (x * np.cos(dh) - y * np.sin(dh)) * k; L[..., 2] = (x * np.sin(dh) + y * np.cos(dh)) * k; o = cv2.cvtColor(L, cv2.COLOR_LAB2RGB) * 255; m = m[..., None]; maps[key] = np.clip(maps[key] * (1 - m) + o * m, 0, 255).astype(np.uint8)
    return float(c), float(np.rad2deg(h))


def bare_rim(maps, head, hsk, rim, reach=0.03):
    """Somebody else's head brings the edge of its own collar along: the last centimetres above the seam become skin like the neck above them."""
    S = 2048; loop, inv = loop_of(head['tv'], head['P']); own = np.isin(head['lab'], np.unique(head['lab'][np.isin(inv[head['tv']], inv[loop]).any(1)])); pos = raster_attr(head['uv'][own], head['P'][head['tv'][own]], S); on = raster(head['uv'][own] * S).astype(bool); k = np.nonzero(on & (pos[..., 1] < rim[:, 1].max() + reach) & (pos[..., 1] > rim[:, 1].min() - reach)); q = pos[k]; d = np.full(len(q), 9.0)
    for i in range(0, len(rim), 3): d = np.minimum(d, np.linalg.norm(q - rim[i], axis=1))
    D = np.full((S, S), 9.0); D[k] = d; near = D < reach; bad = near & (hsk < 0.8); n = int(bad.sum())
    if n < 60: return
    bad = cv2.dilate(bad.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool) & (D < reach * 1.3); good = on & (hsk > 0.92) & ~bad & (pos[..., 1] < rim[:, 1].max() + 0.09); good = cv2.erode(good.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    a = cv2.GaussianBlur((bad | ~on).astype(np.float32), (0, 0), 3.0) * 2; a = np.where(bad, 1, np.clip(a - 0.4, 0, 1) * near * on)[..., None]
    for m in ('color', 'normal', 'specular'):
        im = maps['head_' + m]
        if im is None: continue
        f = cv2.GaussianBlur(nearest_fill(im, good).astype(np.float32), (0, 0), 14); maps['head_' + m] = np.clip(im * (1 - a) + f * a + 0.5, 0, 255).astype(np.uint8)
    hsk[bad] = 1; print(f'   collar on the neck painted over: {n} texels')


def hairline(maps, ht, hsk, on, tight=False):
    """Along the edge of the hair skin shines through the strands. A dye keeps light and dark, and would make a bright band of that: there the hair is as dark as it is further in.
    tight: over a wider band, and not brighter than on the rest of the head either. For parted hair that still showed a pale line; it costs others the strands at their temples."""
    lin = srgb2lin(maps['head_color'] / 255.); Y = (lin @ [0.2126, 0.7152, 0.0722]).astype(np.float32); core = cv2.erode(((ht > 0.9) & on).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32)
    if core.sum() < 2000: return
    d = cv2.distanceTransform(((hsk < 0.5) | ~on).astype(np.uint8), cv2.DIST_L2, 5); far = (core > 0) & (d > 60); mean = float(np.median(Y[far])) if far.sum() > 2000 else float((Y * core).sum() / core.sum())
    loc = (cv2.GaussianBlur(Y * core, (0, 0), 24) + 1e-4 * mean) / (cv2.GaussianBlur(core, (0, 0), 24) + 1e-4); most = np.minimum(loc * 1.3, mean * 1.7) if tight else loc * 1.3; w = np.clip((ht - 0.3) / 0.35, 0, 1) * np.clip(1.7 - d / 36 if tight else 1.4 - d / 26, 0, 1)
    g = 1 + (np.minimum(1, most / np.maximum(Y, 1e-4)) - 1) * w; maps['head_color'] = np.clip(lin2srgb(lin * g[..., None]) * 255 + 0.5, 0, 255).astype(np.uint8)


def pale(maps, ht, hsk, on):
    """Grey over hair that was black: its highlights would come out white, and single strands that stay undyed would draw a dark line round it."""
    lin = srgb2lin(maps['head_color'] / 255.).astype(np.float32); Y = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32); w = np.clip((ht - 0.3) / 0.35, 0, 1); hair = (w > 0.99) & on; mean = float(Y[hair].mean())
    skin = ((hsk > 0.95) & on & (Y > 0.7 * float(np.median(Y[(hsk > 0.95) & on])))).astype(np.float32); near = cv2.GaussianBlur(lin * skin[..., None], (0, 0), 20) / (cv2.GaussianBlur(skin, (0, 0), 20)[..., None] + 1e-4); have = np.clip(cv2.GaussianBlur(skin, (0, 0), 20) * 12, 0, 1); ys = near @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    k = np.clip((ys * 0.9 - Y) / (0.25 * ys + 1e-4), 0, 1) * (1 - w) * have * np.clip(2 - cv2.distanceTransform((~hair).astype(np.uint8), cv2.DIST_L2, 5) / 14, 0, 1); lin = lin * (1 - k[..., None]) + near * k[..., None]
    lin *= (1 + ((np.maximum(Y, 0.05 * mean) / mean) ** -0.45 - 1) * w)[..., None]; maps['head_color'] = np.clip(lin2srgb(np.clip(lin, 0, 1)) * 255 + 0.5, 0, 255).astype(np.uint8)


def match_seam(maps, body, head, bsk, hsk, rim, c):
    """Somebody else's head: let the skin under the collar run into the colour of the neck, direction by direction, fading out over the chest."""
    S = 2048; bp = raster_attr(body['uv'], body['P'][body['tv']], S); hp = raster_attr(head['uv'], head['P'][head['tv']], S); out = []
    def near(pos, sk, r):
        k = np.nonzero((pos[..., 1] > rim[:, 1].min() - r) & (pos[..., 1] < rim[:, 1].max() + r) & (sk > 0.8)); q = pos[k]; d = np.full(len(q), 9.0)
        for i in range(0, len(rim), 2): d = np.minimum(d, np.linalg.norm(q - rim[i], axis=1))
        return k, q, d
    kb, qb, db = near(bp, bsk, 0.22); kh, qh, dh = near(hp, hsk, 0.03); Lb, Lh = lab(maps['body_color']), lab(maps['head_color']); ang = lambda q: np.arctan2(q[:, 0] - c[0], q[:, 2] - c[2]); n = 24; cen = np.arange(n) / n * 2 * np.pi - np.pi; num, den = np.zeros((n, 3)), np.zeros(n)
    ab, ah = ang(qb), ang(qh); f = lambda a, a0: np.exp(-(np.angle(np.exp(1j * (a - a0))) / 0.3) ** 2)
    for i in range(n):
        wb, wh = f(ab, cen[i]) * (db < 0.016), f(ah, cen[i]) * (dh < 0.012)
        if wb.sum() > 40 and wh.sum() > 40: w = min(wb.sum(), 4000.0); num[i] = ((Lh[kh] * wh[:, None]).sum(0) / wh.sum() - (Lb[kb] * wb[:, None]).sum(0) / wb.sum()) * w; den[i] = w
    if den.sum() == 0: return None
    sm = np.exp(-(np.angle(np.exp(1j * (cen[:, None] - cen[None]))) / 0.45) ** 2) + 1e-4; off = sm @ num / (sm @ den)[:, None]; w = np.exp(-(np.angle(np.exp(1j * (ab[:, None] - cen[None]))) / 0.3) ** 2); o = w @ off / w.sum(1)[:, None]
    t = np.exp(-(db / 0.085) ** 2)[:, None] * 0.96; Lb[kb] += (o * t).astype(np.float32); m = bsk[..., None]; maps['body_color'] = np.clip(maps['body_color'] * (1 - m) + np.clip(cv2.cvtColor(Lb, cv2.COLOR_LAB2RGB), 0, 1) * 255 * m, 0, 255).astype(np.uint8); return off[den > 0].mean(0)


def calm_chroma(rgb):
    """JPEG-like colour speckle in the source maps turns into coloured blocks after texture compression; smooth hue, keep brightness."""
    L = lab(rgb); L[..., 1] = cv2.GaussianBlur(cv2.medianBlur(L[..., 1], 5), (0, 0), 1.6); L[..., 2] = cv2.GaussianBlur(cv2.medianBlur(L[..., 2], 5), (0, 0), 1.6)
    return np.clip(cv2.cvtColor(L, cv2.COLOR_LAB2RGB) * 255 + 0.5, 0, 255).astype(np.uint8)


def raster_attr(uv, val, size):
    """Interpolate a per-corner attribute over the triangles in UV space (float image)."""
    import numba as nb
    @nb.njit(fastmath=True)
    def run(uv, val, size):
        out = np.zeros((size, size, val.shape[2]), np.float32)
        for t in range(len(uv)):
            ax, ay, bx, by, cx, cy = uv[t, 0, 0], uv[t, 0, 1], uv[t, 1, 0], uv[t, 1, 1], uv[t, 2, 0], uv[t, 2, 1]; d = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
            if abs(d) < 1e-9: continue
            x0, x1 = max(0, int(min(ax, bx, cx)) - 1), min(size - 1, int(max(ax, bx, cx)) + 2); y0, y1 = max(0, int(min(ay, by, cy)) - 1), min(size - 1, int(max(ay, by, cy)) + 2)
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    px, py = x + 0.5, y + 0.5; v = ((px - ax) * (cy - ay) - (cx - ax) * (py - ay)) / d; w = ((bx - ax) * (py - ay) - (px - ax) * (by - ay)) / d; u = 1 - v - w
                    if u > -0.02 and v > -0.02 and w > -0.02:
                        for k in range(val.shape[2]): out[y, x, k] = u * val[t, 0, k] + v * val[t, 1, k] + w * val[t, 2, k]
        return out
    return run((uv * size).astype(np.float64), val.astype(np.float64), size)


def coils(pos, cell):
    """Height field of tightly curled short hair: little domes on a jittered 3D grid, evaluated on the surface."""
    import numba as nb
    @nb.njit(parallel=True, fastmath=True)
    def run(P, cell):
        out = np.zeros(P.shape[:2], np.float32)
        for y in nb.prange(P.shape[0]):
            for x in range(P.shape[1]):
                if P[y, x, 1] < 0.5: continue
                qx, qy, qz = P[y, x, 0] / cell, P[y, x, 1] / cell, P[y, x, 2] / cell; ix, iy, iz = int(np.floor(qx)), int(np.floor(qy)), int(np.floor(qz)); best = 0.0
                for a in range(ix - 1, ix + 2):
                    for b in range(iy - 1, iy + 2):
                        for c in range(iz - 1, iz + 2):
                            h = (a * 73856093 ^ b * 19349663 ^ c * 83492791) & 0x7fffffff; j0 = (h % 1009) / 1009.0; j1 = ((h // 1009) % 997) / 997.0; j2 = ((h * 31 + 7) % 991) / 991.0
                            d = np.sqrt((qx - a - j0) ** 2 + (qy - b - j1) ** 2 + (qz - c - j2) ** 2); v = max(0.0, 1.0 - d / 0.95) * (0.55 + 0.45 * j1)
                            if v > best: best = v
                out[y, x] = best
        return out
    return run(pos.astype(np.float64), cell)


def bare(body, bsk, loop, inv):
    """How much of the edge of this body is skin (a low neckline), and the way its surface continues from there: for each vertex of the rim."""
    ring = inv[loop]; at = {int(r): i for i, r in enumerate(ring)}; nxt = {int(a): int(b) for a, b in zip(ring, np.roll(ring, -1))}; w = inv[body['tv']]; go, sk, n = np.zeros((len(ring), 3)), np.zeros(len(ring)), np.zeros(len(ring)); X = body['P'][body['tv']]; uv = np.clip((body['uv'].mean(1) * bsk.shape[0]).astype(int), 0, bsk.shape[0] - 1)
    for t in range(len(w)):
        for k in range(3):
            if nxt.get(int(w[t, k])) != int(w[t, (k + 1) % 3]): continue
            a, b, c = X[t, k], X[t, (k + 1) % 3], X[t, (k + 2) % 3]; e = (b - a) / (np.linalg.norm(b - a) + 1e-9); m = c - (a + b) / 2; m = m - e * (m @ e); m /= np.linalg.norm(m) + 1e-9
            for q in (k, (k + 1) % 3): i = at[int(w[t, q])]; go[i] += m; sk[i] += bsk[uv[t, 1], uv[t, 0]]; n[i] += 1
    return go / (np.linalg.norm(go, axis=1)[:, None] + 1e-9), sk / np.maximum(n, 1)


def seam(v, loop, inv, tv, rim, way, skin, body, bsk, reach=0.02, sink=0.003, tuck=False):
    """The neck gets the corners of the collar it meets (where one edge has a corner and the other has not, a crack opens at the shoulder), and where skin meets skin two centimetres more
    of it continue just under the chest. rim: 24 points along each edge of the body's loop. Returns the neck and that strip, corner by corner.
    tuck: the neck goes on under a shirt too, in the shade: a neckline that stands off by a hair's breadth would let the sky through where one looks along the skin."""
    from scipy.spatial import cKDTree
    ring = inv[loop]; nxt = dict(zip(ring.tolist(), np.roll(ring, -1).tolist())); w = inv[tv].reshape(-1, 3); E = [(3 * t + k, 3 * t + (k + 1) % 3) for t in range(len(w)) for k in range(3) if nxt.get(int(w[t, k])) == int(w[t, (k + 1) % 3])]; near = cKDTree(rim); n = len(rim) // 24
    g = {k: list(x) for k, x in v.items()}; T = np.arange(len(tv)).reshape(-1, 3).tolist(); last = {t: [t] for t in range(len(T))}; edges = []
    for A, B in E:
        ia, ib = near.query(g['pos'][A])[1], near.query(g['pos'][B])[1]; ua, ub = ia / 24, ib / 24; d = (ub - ua + n / 2) % n - n / 2; s = 1 if d > 0 else -1; k = np.floor(ua * s + 0.06) + 1; cut = []
        while k < ua * s + abs(d) - 0.06: cut.append(int(k)); k += 1
        prev = A; oa, ob = g['pos'][A] - rim[ia], g['pos'][B] - rim[ib]
        for c in cut:
            f = (c - ua * s) / abs(d); m = len(g['pos']); x = rim[(c * s) % n * 24] + oa * (1 - f) + ob * f
            for q in g: g[q].append(x if q == 'pos' else g[q][A] if np.ndim(g[q][A]) == 0 else g[q][A] * (1 - f) + g[q][B] * f)
            g['nrm'][m] = g['nrm'][m] / (np.linalg.norm(g['nrm'][m]) + 1e-12); fam = last[A // 3]; t = next(t for t in fam if any(T[t][j] == prev and T[t][(j + 1) % 3] == B for j in range(3))); j = next(j for j in range(3) if T[t][j] == prev); C = T[t][(j + 2) % 3]
            T[t] = [m, B, C]; fam.append(len(T)); T.append([prev, m, C]); edges.append((prev, m)); prev = m
        edges.append((prev, B))
    a = {k: np.array(x) for k, x in g.items()}; ix = np.array(T).reshape(-1); neck = {k: x[ix] for k, x in a.items()}
    uv = np.clip((body['uv'].mean(1) * bsk.shape[0]).astype(int), 0, bsk.shape[0] - 1); S = body['P'][body['tv'][bsk[uv[:, 1], uv[:, 0]] > 0.5]]; N = np.cross(S[:, 1] - S[:, 0], S[:, 2] - S[:, 0]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12; h = np.array([(x, y, 6 - x - y) for x in range(7) for y in range(7 - x)]) / 6; cloud = (h @ S).reshape(-1, 3); own = np.repeat(np.arange(len(S)), len(h)); tree = cKDTree(cloud) if len(cloud) else None
    def tip(q): x = a['pos'][q]; i = near.query(x)[1]; y = x + way[i] * reach; e, k = tree.query(y); m = N[own[k]]; return y - m * ((y - cloud[k]) @ m) - m * sink, skin[i] > 0.5 and e < 0.009
    if tuck:
        F = body['P'][body['tv']]; F = F[(np.linalg.norm(F.mean(1)[:, None] - rim[::24], axis=2).min(1) < 0.09)]; M = np.cross(F[:, 1] - F[:, 0], F[:, 2] - F[:, 0]); M /= np.linalg.norm(M, axis=1)[:, None] + 1e-12; mesh = (h @ F).reshape(-1, 3); whose = np.repeat(np.arange(len(F)), len(h)); fine = cKDTree(mesh)
    def hem(q): x = a['pos'][q]; y = x + way[near.query(x)[1]] * 0.013; _, k = fine.query(y); m = M[whose[k]]; return y - m * ((y - mesh[k]) @ m) - m * 0.004
    ids, pos, und = [], [], []
    for A, B in edges if tree is not None or tuck else []:
        (x, sa), (y, sb) = (tip(A), tip(B)) if tree is not None else ((0, False), (0, False)); u1 = 1
        if not (sa and sb):
            if not tuck: continue
            x, y, u1 = hem(A), hem(B), 0
        for q, z, u in ((B, a['pos'][B], 0), (A, a['pos'][A], 0), (A, x, u1), (B, a['pos'][B], 0), (A, x, u1), (B, y, u1)): ids.append(q); pos.append(z); und.append(u)
    if not ids: return neck, None
    o = {k: x[ids] for k, x in a.items()}; o['pos'] = np.array(pos); o['under'] = np.array(und, float); return neck, o


def nape(garment, body, head, sag=0.010, off=0.003):
    """A shirt made for long hair is cut out square at the back. Fill the cut with the shirt's own cloth up to a round neckline. garment: the body's arrays, corner by corner.
    Returns the piece in the same form, and its outline seen from behind."""
    from scipy.spatial import cKDTree
    loop, _ = loop_of(body['tv'], body['P']); L = body['P'][loop]; c = L.mean(0); m0 = int(np.argmin(L[:, 2] + 3 * np.abs(L[:, 0]))); n0 = len(L); low = L[m0][1]
    def climb(d):   # up along the cut to where the neck begins
        q = []; i = (m0 + d) % n0
        while L[i][1] > (q[-1][1] if q else low) - 0.001: q.append(L[i]); i = (i + d) % n0
        return np.array(q)
    side = sorted([climb(1), climb(-1)], key=lambda q: q[0][0]); lo_, hi_ = side; assert len(lo_) == len(hi_) == 4 and np.abs(lo_ - hi_ * [-1, 1, 1]).max() < 0.004, 'a neckline of another shape'
    W_ = lambda y: (np.interp(y, lo_[:, 1], lo_[:, 0]), np.interp(y, hi_[:, 1], hi_[:, 0])); f = np.linspace(0, 1, 9)[1:-1]; x = lo_[3][0] + (hi_[3][0] - lo_[3][0]) * f; top = np.stack([x, lo_[3][1] - sag * 4 * f * (1 - f)], 1); row = lambda y, e: np.array([(q, y - e * 4 * g * (1 - g)) for g in np.linspace(0, 1, 9)[1:-1] for q in [np.interp(g, [0, 1], np.array(W_(y)) + [0.010, -0.010])]])
    y1 = lo_[1][1]; rows = [np.array([lo_[0][:2], L[m0][:2], hi_[0][:2]]), row(low + (y1 - low) * 0.34, 0), row(low + (y1 - low) * 0.68, 0.001), np.concatenate([lo_[1:2, :2], row(y1, 0.003), hi_[1:2, :2]]), np.concatenate([lo_[2:4, :2], top, hi_[:1:-1, :2]])]
    at_ = np.cumsum([0] + [len(q) for q in rows]); Q = np.concatenate(rows); T = []
    for k in range(4):   # from one row to the next, whichever goes on first
        i, j, A_, B_ = 0, 0, rows[k], rows[k + 1]
        while i < len(A_) - 1 or j < len(B_) - 1:
            go = i < len(A_) - 1 and (j == len(B_) - 1 or np.linalg.norm(A_[i + 1] - B_[j]) < np.linalg.norm(A_[i] - B_[j + 1]))
            T.append((at_[k] + i, at_[k + 1] + j, at_[k] + i + 1) if go else (at_[k] + i, at_[k + 1] + j, at_[k + 1] + j + 1)); i, j = (i + 1, j) if go else (i, j + 1)
    for e0, e1, e2, e3 in ((at_[0], at_[1], at_[2], at_[3]), (at_[1] - 1, at_[2] - 1, at_[3] - 1, at_[4] - 1)): T += [(e0, e1, e3), (e1, e2, e3)]   # the two sides below the shoulder
    T = np.array(T); e1, e2 = Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]]; T = np.where((e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0] > 0)[:, None], T[:, ::-1], T)   # they look backwards
    ring = np.concatenate([lo_[:, :2], top, hi_[::-1, :2], L[m0:m0 + 1, :2]]); poly = ring.astype(np.float32).reshape(-1, 1, 2); mid = L[m0:m0 + 1]
    def over(X, q):   # the outermost of the triangles X (n, 3, 3) that look backwards, at (x, y): which one, and where in it
        d = (X[:, 1, 0] - X[:, 0, 0]) * (X[:, 2, 1] - X[:, 0, 1]) - (X[:, 2, 0] - X[:, 0, 0]) * (X[:, 1, 1] - X[:, 0, 1]); ok = d < -1e-9; d = np.where(ok, d, 1); u = ((q[0] - X[:, 0, 0]) * (X[:, 2, 1] - X[:, 0, 1]) - (X[:, 2, 0] - X[:, 0, 0]) * (q[1] - X[:, 0, 1])) / d; v = ((X[:, 1, 0] - X[:, 0, 0]) * (q[1] - X[:, 0, 1]) - (q[0] - X[:, 0, 0]) * (X[:, 1, 1] - X[:, 0, 1])) / d
        out = np.maximum(np.maximum(-u, -v), u + v - 1); z = X[:, 0, 2] * (1 - u - v) + X[:, 1, 2] * u + X[:, 2, 2] * v; k = np.where(ok & (X[:, :, 2].mean(1) < c[2]), out, 9); near = k <= max(k.min(), 0) + 1e-6; i = int(np.argmin(np.where(near, z, 9))); return i, np.array([1 - u[i] - v[i], u[i], v[i]])
    main = head['lab'] == np.bincount(head['lab']).argmax(); skin = head['P'][head['tv'][main]]; cloth = garment['pos'].reshape(-1, 3, 3); tree = cKDTree(garment['pos']); rim = np.concatenate([side[0], side[1], mid]); n = len(Q); o = {k: np.zeros((n,) + np.shape(v)[1:], np.asarray(v).dtype) for k, v in garment.items()}
    for i, q in enumerate(Q):
        d, j = cKDTree(rim).query(np.append(q, skin[over(skin, q)[0]].mean(0)[2])); k = np.nonzero(np.linalg.norm(rim[:, :2] - q, axis=1) < 1e-6)[0]
        if len(k): o['pos'][i] = rim[k[0]]; w = tree.query_ball_point(rim[k[0]], 2e-5); o['nrm'][i] = garment['nrm'][w].mean(0); o['W'][i] = garment['W'][w].mean(0)
        else:
            t, w = over(skin, q); g = min(1, d / 0.007); o['pos'][i] = [q[0], q[1], skin[t][:, 2] @ w - off * g]; w = 1 / (np.linalg.norm(rim[:, :2] - q, axis=1) ** 2 + 1e-9); w /= w.sum(); o['W'][i] = w @ np.array([garment['W'][tree.query_ball_point(x_, 2e-5)].mean(0) for x_ in rim])
        t, w = over(cloth, (q[0], 2 * low - q[1] - 0.003)); w = np.clip(w, 0, 1); o['uv'][i] = w / w.sum() @ garment['uv'][3 * t:3 * t + 3]
    N = np.zeros((n, 3)); fn = np.cross(o['pos'][T[:, 1]] - o['pos'][T[:, 0]], o['pos'][T[:, 2]] - o['pos'][T[:, 0]]); [np.add.at(N, T[:, k], fn) for k in range(3)]; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12; free = np.linalg.norm(o['nrm'], axis=1) < 1e-6; o['nrm'][free] = N[free]; o['nrm'] /= np.linalg.norm(o['nrm'], axis=1)[:, None]
    o['slot'][:] = SLOT['top']; o['kind'][:] = KIND['cloth']; return {k: v[T.reshape(-1)] for k, v in o.items()}, poly


def below(neck, piece, poly, tol=0.003, room=0.005, clear=0.0008):
    """What was there before `nape` put in its cloth: hair under it goes, the skin keeps clear of it, and hair that hangs over it stays as it is. neck: corner by corner."""
    x = neck['pos'].copy(); a, b, c = np.moveaxis(piece['pos'].reshape(-1, 3, 3), 1, 0); d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1]); k = np.abs(d) > 1e-9; a, b, c, d = a[k], b[k], c[k], d[k]; top = piece['pos'][:, 2].max() + 0.03
    at = np.array([cv2.pointPolygonTest(poly, (float(q[0]), float(q[1])), True) if q[2] < top else -9 for q in x]); z = np.full(len(x), 9.0)   # how far inside its outline, and where the cloth is there
    for i in np.nonzero(at > -0.0015)[0]:
        q = x[i]; u = ((q[0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (q[1] - a[:, 1])) / d; v = ((b[:, 0] - a[:, 0]) * (q[1] - a[:, 1]) - (q[0] - a[:, 0]) * (b[:, 1] - a[:, 1])) / d
        j = int(np.argmin(np.maximum(np.maximum(-u, -v), u + v - 1))); w = np.clip([1 - u[j] - v[j], u[j], v[j]], 0, 1); z[i] = w @ [a[j, 2], b[j, 2], c[j, 2]] / w.sum()
    under = (at > -0.0015) & (x[:, 2] > z - tol); gone = under.reshape(-1, 3).all(1) & (neck['kind'].reshape(-1, 3)[:, 0] == KIND['hair'])
    t = np.clip(at / 0.006, 0, 1); want = z + room * t * t * (3 - 2 * t); move = under & (at > 0) & (x[:, 2] < want); x[move, 2] = want[move]
    # its triangles may still come through between their corners, at the new neckline above all: look on a grid of half a millimetre and push back what is in front, no more than is needed
    lo, hi = piece['pos'][:, :2].min(0), piece['pos'][:, :2].max(0); st = 0.0005; W, H = np.ceil((hi - lo) / st).astype(int) + 1; X, Y = np.meshgrid(lo[0] + np.arange(W) * st, lo[1] + np.arange(H) * st); Z = np.full((H, W), np.nan)
    def spots(t):   # the grid points a triangle covers, and where in it they are
        i0, i1 = np.clip(np.ceil((t[:, 0].min() - lo[0]) / st), 0, W).astype(int), np.clip(np.floor((t[:, 0].max() - lo[0]) / st) + 1, 0, W).astype(int); j0, j1 = np.clip(np.ceil((t[:, 1].min() - lo[1]) / st), 0, H).astype(int), np.clip(np.floor((t[:, 1].max() - lo[1]) / st) + 1, 0, H).astype(int)
        d_ = (t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (t[1, 1] - t[0, 1])
        if i1 <= i0 or j1 <= j0 or d_ > -1e-10: return None   # it looks forwards
        px, py = X[j0:j1, i0:i1], Y[j0:j1, i0:i1]; u = ((px - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (py - t[0, 1])) / d_; v = ((t[1, 0] - t[0, 0]) * (py - t[0, 1]) - (px - t[0, 0]) * (t[1, 1] - t[0, 1])) / d_; k = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6); jj, ii = np.nonzero(k); return jj + j0, ii + i0, np.stack([1 - u - v, u, v], -1)[k]
    for t in piece['pos'].reshape(-1, 3, 3):
        q = spots(t)
        if q is not None: Z[q[0], q[1]] = q[2] @ t[:, 2]
    from scipy.spatial import cKDTree
    g_ = ~np.isnan(Z); edge = Z[g_][cKDTree(np.stack([X[g_], Y[g_]], 1)).query(x[:, :2])[1]]; hair = np.repeat(neck['kind'].reshape(-1, 3)[:, 0] == KIND['hair'], 3); hangs = (hair & np.where(at > -0.0015, ~under, x[:, 2] < edge - 0.004)).reshape(-1, 3).any(1)
    _, who = np.unique(np.round(x * 50000).astype(np.int64), axis=0, return_inverse=True); who = who.ravel(); rows = []
    for i, t in enumerate(x.reshape(-1, 3, 3)):
        if gone[i] or hangs[i] or t[:, 2].min() > top or (q := spots(t)) is None: continue
        z_ = Z[q[0], q[1]]; k = ~np.isnan(z_); rows.append((np.repeat(who[3 * i:3 * i + 3][None], k.sum(), 0), q[2][k], z_[k]))
    if rows:
        I, B_, C = (np.concatenate(r) for r in zip(*rows)); zv = np.zeros(who.max() + 1); zv[who] = x[:, 2]; z0 = zv.copy()
        for _ in range(300):
            lack = C + clear - (B_ * zv[I]).sum(1); k = lack > 0.00005
            if not k.any(): break
            step = (lack[k] / (B_[k] ** 2).sum(1))[:, None] * B_[k]; up = np.zeros(len(zv)); np.maximum.at(up, I[k].ravel(), step.ravel()); zv += 0.7 * up
        far = zv - z0; x[:, 2] += far[who]; print(f'   nape: the neck goes in by at most {far.max() * 1000:.1f} mm where it came through')
    neck = {**neck, 'pos': x}
    return {k: v[np.repeat(~gone, 3)] for k, v in neck.items()}, (int(gone.sum()), int(move.sum()))


def refine(vt, tri, grp, budget):
    """Round off coarse silhouettes: split the edges whose chord misses the smooth surface by most, new points on the arc between the two normals."""
    for _ in range(2):
        P, N = vt['pos'], vt['nrm']; q = np.round(P * 20000).astype(np.int64); _, wid = np.unique(q, axis=0, return_inverse=True); wid = wid.ravel()
        t = tri[grp == 0]; E = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); we = np.sort(wid[E], 1); u, inv, cnt = np.unique(we, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel()
        c = np.clip((N[E[:, 0]] * N[E[:, 1]]).sum(1), -1, 1); th = np.arccos(c); L = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1); sag = L * th / 8
        s = np.zeros(len(u)); np.maximum.at(s, inv, sag); lo = np.full(len(u), 9.0); np.minimum.at(lo, inv, sag)
        ca = np.zeros((len(u), 3)); np.add.at(ca, inv, N[E[:, 0]] + N[E[:, 1]]); smooth = np.linalg.norm(ca, axis=1) > 0.93 * 2 * cnt * np.cos(np.minimum(th, 1.2)[np.unique(inv, return_index=True)[1]] / 2)
        W = vt['W']; hand = sum(W[:, BI[b]] for b in BONES if any(k in b for k in ('Hand', 'Thumb', 'Index', 'Mid'))); head = W[:, BI['Head']]; f = 1 - 0.75 * hand + 0.7 * head; fe = np.zeros(len(u)); np.maximum.at(fe, inv, 0.5 * (f[E[:, 0]] + f[E[:, 1]]))
        gl = np.zeros(len(u), bool); gl[inv[vt['kind'][E[:, 0]] == KIND['glass']]] = True; score = s * fe * (cnt == 2) * smooth * ~gl * (s < 0.012) * (np.abs(s - lo) < 0.25 * s + 1e-6); order = np.argsort(-score); n = min(int(budget * 0.62) // 2, int((score > 0.00055).sum()))
        if n < 20: break
        pick = np.zeros(len(u), bool); pick[order[:n]] = True; budget -= 2 * n; split = {}
        flag = pick[inv].reshape(3, -1).T; new = {k: [v] for k, v in vt.items()}; count = len(P); ea, eb = [], []
        for a, b in E[pick[inv]]:
            k = (min(a, b), max(a, b))
            if k not in split: split[k] = count; count += 1; ea.append(k[0]); eb.append(k[1])
        ea, eb = np.array(ea), np.array(eb); pa, pb, na, nb_ = P[ea], P[eb], N[ea], N[eb]; m = 0.5 * (pa + pb)
        d = -(((m - pa) * na).sum(1)[:, None] * na + ((m - pb) * nb_).sum(1)[:, None] * nb_) * 0.5; nn = na + nb_; nn /= np.linalg.norm(nn, axis=1)[:, None]
        for k, v in vt.items(): new[k].append(m + 0.5 * d if k == 'pos' else nn if k == 'nrm' else v[ea] if v.ndim == 1 else 0.5 * (v[ea] + v[eb]))
        out = []; g = lambda a, b: split[(min(a, b), max(a, b))]
        for (a, b, c_), (x, y, z) in zip(t, flag):
            k = int(x) + int(y) + int(z)
            if k == 0: out.append((a, b, c_)); continue
            if k == 3: ab, bc, ca_ = g(a, b), g(b, c_), g(c_, a); out += [(a, ab, ca_), (ab, b, bc), (ca_, bc, c_), (ab, bc, ca_)]; continue
            while not (x and (k == 1 or y)): a, b, c_, x, y, z = b, c_, a, y, z, x
            if k == 1: ab = g(a, b); out += [(a, ab, c_), (ab, b, c_)]
            else: ab, bc = g(a, b), g(b, c_); out += [(ab, b, bc), (a, ab, bc), (a, bc, c_)]
        vt = {k: np.concatenate(v) for k, v in new.items()}; tri = np.concatenate([np.array(out), tri[grp == 1]]); grp = np.concatenate([np.zeros(len(out), int), np.ones(len(tri) - len(out), int)])
    return vt, tri, grp


def older(maps, amount, source='Business_Male_07', folds='Male_Adult_13'):
    """Years: the lines of an older scan (all heads share one face layout), without its brows, lips and stubble."""
    S = 2048; yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S; e = lambda x, y, a, b, soft: np.clip((1 - np.hypot((xx - x) / a, (yy - y) / b)) / soft, 0, 1)
    mask = e(0.5, 0.285, 0.21, 0.185, 0.35); hole = np.maximum.reduce([e(x, 0.285, 0.036, 0.0135, 0.25) for x in (0.427, 0.573)] + [e(x, 0.2485, 0.052, 0.0135, 0.5) for x in (0.432, 0.568)] + [e(0.5, 0.405, 0.062, 0.021, 0.4), e(0.5, 0.352, 0.036, 0.016, 0.5)]); mask = cv2.GaussianBlur(mask * (1 - hole), (0, 0), 3)
    Ls = lab(tex(load_mesh(source), 'head', 'color'))[..., 0]; d = cv2.GaussianBlur(Ls, (0, 0), 1.6) - cv2.GaussianBlur(Ls, (0, 0), 20); L = lab(maps['head_color']); L[..., 0] += np.clip(d, -13, 4) * mask * amount * np.clip(L[..., 0] / 60, 0.45, 1); maps['head_color'] = np.clip(cv2.cvtColor(L, cv2.COLOR_LAB2RGB) * 255 + 0.5, 0, 255).astype(np.uint8)
    n = maps['head_normal'].astype(np.float32) / 127.5 - 1
    for s, k in ((source, 0.7), (folds, 0.9)): q = tex(load_mesh(s), 'head', 'normal').astype(np.float32) / 127.5 - 1; n[..., :2] += (cv2.GaussianBlur(q[..., :2], (0, 0), 0.8) - cv2.GaussianBlur(q[..., :2], (0, 0), 45)) * (mask * amount * k)[..., None]
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-6; maps['head_normal'] = np.clip(n * 127.5 + 127.5, 0, 255).astype(np.uint8)


W709 = np.array([0.2126, 0.7152, 0.0722])


def runtime_mask(dat, size=512):
    """How much of the dye the shader will apply at each texel: skin 0 … plain 0.5 … dyed 1 in one channel, at the size the game loads (see encode.mjs and people.ts)."""
    m = np.clip(0.5 + 0.5 * dat[..., 1] - 0.5 * dat[..., 2], 0, 1); m = cv2.resize(cv2.resize(m, (size, size), interpolation=cv2.INTER_AREA), m.shape[::-1], interpolation=cv2.INTER_LINEAR); return np.clip((m - 0.53) / 0.44, 0, 1)


def lifted(lin, d, lum, stored):
    """Dark cloth and hair have almost no tonal steps left after compression, so they are stored brighter.  Undo the shader's dye exactly, whatever the mask: dyeing with the
    natural colour must give back the natural picture, seams, zips and hairline included."""
    y = lin @ W709; K = np.linspace(0, 1, 1025) ** 2; k = K / stored; t = np.clip((k - 2.6) / 1.8, 0, 1); t = t * t * (3 - 2 * t); F = lum * np.minimum(k, 2.6) * (1 - t) + np.minimum(K, 0.5) * t; F = np.maximum.accumulate(F + 1e-7 * np.arange(len(F))); n = 24
    out = np.zeros_like(y); lv = np.clip(d, 0, 1) * n; j0 = np.minimum(np.floor(lv).astype(int), n - 1); f = lv - j0
    for j in range(n + 1):
        for side, w in ((j0 == j, 1 - f), (j0 == j - 1, f)):
            if side.any(): out[side] += w[side] * np.interp(y[side], (1 - j / n) * K + j / n * F, K)
    out = np.minimum(out, 0.6); g = (0.65 * np.clip(d, 0, 1))[..., None]; return np.clip(lin * (out / np.maximum(y, 1e-5))[..., None] * (1 - g) + out[..., None] * g, 0, 1)


def figure(P, N, W, q, h):
    """Heavier or slighter: metres outwards (all, chest, belly, hips, arms, legs, neck) at the places where people differ.  h: height of the person."""
    k = np.round(P * 5000).astype(np.int64); _, inv = np.unique(k, axis=0, return_inverse=True); inv = inv.ravel(); sn = np.zeros((inv.max() + 1, 3)); np.add.at(sn, inv, N); sn /= np.linalg.norm(sn, axis=1)[:, None] + 1e-9; n = sn[inv]
    # collars, plackets and lapels are thin and have two faces: both have to go the way the outer one goes, or a slimmer body turns them inside out
    from scipy.spatial import cKDTree
    U = np.zeros((inv.max() + 1, 3)); U[inv] = P; tw = np.zeros(len(U)); tw[inv] = sum(W[:, BI[x]] for x in ('Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck')); t = np.nonzero(tw > 0.5)[0]; yb = np.clip((U[t, 1] / 0.04).astype(int), 0, 60); z0 = np.bincount(yb, U[t, 2], 61) / np.maximum(1, np.bincount(yb, minlength=61)); r = np.stack([U[t, 0], 0 * yb, U[t, 2] - z0[yb]], 1); r /= np.linalg.norm(r, axis=1)[:, None] + 1e-9
    tree = cKDTree(U[t]); close = tree.query_ball_point(U[t], 0.022); near = tree.query_ball_point(U[t], 0.009); m = sn.copy()
    for i, (c, e) in enumerate(zip(close, near)):
        if not (sn[t[e]] @ sn[t[i]] < -0.3).any(): continue
        g_ = np.maximum(0, sn[t[c]] @ r[i]) ** 2; v = (sn[t[c]] * g_[:, None]).sum(0); l = np.linalg.norm(v)
        if l > 1e-3: m[t[i]] = v / l
    n = m[inv]
    w = lambda *b: sum(W[:, BI[x]] for x in b); y = P[:, 1] / h; bell = lambda c, lo, hi: np.exp(-((y - c) / np.where(y < c, lo, hi)) ** 2); flat = np.array([1, 0.15, 1.0])
    torso = w('Pelvis', 'Spine', 'Spine1', 'Spine2') + 0.5 * w('L Thigh', 'R Thigh'); g = lambda s: q.get(s, 0.0)
    a = g('all') * (w('Pelvis', 'Spine1') + 1.1 * w('Spine') + 0.7 * w('Spine2') + 0.55 * w('L UpperArm', 'R UpperArm') + 0.75 * w('L Thigh', 'R Thigh') + 0.35 * w('L Calf', 'R Calf') + 0.25 * w('L Forearm', 'R Forearm') + 0.3 * w('Neck'))
    a += g('arms') * (w('L UpperArm', 'R UpperArm') + 0.45 * w('L Forearm', 'R Forearm')) + g('legs') * (w('L Thigh', 'R Thigh') + 0.45 * w('L Calf', 'R Calf')) + g('neck') * w('Neck') + g('hips') * torso * bell(0.52, 0.055, 0.05) * (0.55 + 0.45 * np.abs(n[:, 0])) + g('chest') * w('Spine2', 'Spine1') * bell(0.74, 0.07, 0.05) * np.clip(0.4 + n[:, 2], 0, 1)
    out = P + n * flat * a[:, None]; b = g('belly') * torso * bell(0.585, 0.062, 0.085); front = np.clip(0.25 + 0.75 * n[:, 2], 0, 1); out[:, 2] += b * front; out[:, 0] += b * 0.55 * n[:, 0]; return out


def stats(color, sel): p = lab(color)[sel]; lo, hi = np.percentile(p[:, 0], [15, 85]); p = p[(p[:, 0] >= lo) & (p[:, 0] <= hi)]; return p.mean(0), p.std(0) + 0.5


def build(p, debug=True):
    t0 = time.time(); g = p['g']; Bm = load_mesh(p['body']); Hm = load_mesh(p.get('head') or p['body']); same = Bm['name'] == Hm['name']; pid = p['id']
    maps = {}
    for role, src in (('body', Bm), ('head', Hm)):
        for k in ('color', 'normal', 'specular'): maps[f'{role}_{k}'] = tex(src, role, k)
    maps['hair'] = tex(Hm, 'opacity', 'color', 'RGBA'); maps['hair_n'] = tex(Hm, 'opacity', 'normal')
    clean(maps, p.get('clean', []))
    if p.get('age'): older(maps, p['age'])
    maps['body_color'] = calm_chroma(maps['body_color'])

    # --- geometry: triangles of the body from one avatar, head and hair from the other -------------------------------------------------
    def part(m, role):
        ids = [i for i, x in enumerate(m['mats']) if x.endswith(role)]
        return np.isin(m['tri_mat'], ids)
    pos = {}; parts = []
    HP = Hm['pos'].astype(np.float64).copy()
    names = Hm['morph_names']; morph = lambda n: Hm['morphs'][names.index(n)].astype(np.float64)
    sm = p.get('smile', 0.2)
    HP += sm * (morph('AK_44_MouthSmileLeft') + morph('AK_45_MouthSmileRight')) + 0.5 * sm * (morph('AK_07_CheekSquintLeft') + morph('AK_08_CheekSquintRight'))
    for n, w in (p.get('morphs') or {}).items(): HP += w * morph(n)
    idx_ = {b.replace('Bip01 ', ''): i for i, b in enumerate(Hm['bones'])}; eyeL, eyeR = Hm['bind'][idx_['LEye']][:3, 3], Hm['bind'][idx_['REye']][:3, 3]
    if 'shape' in p:   # another face from the same scan: width, height, depth of the head and width of the jaw
        q = p['shape']; e_ = 0.5 * (eyeL + eyeR) + np.array([0, 0, -0.08]); y = HP[:, 1] - e_[1]; st = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1)); f = st(-0.17, -0.105, y); jw = st(-0.02, -0.095, y)
        HP[:, 0] *= 1 + f * ((q.get('w', 1) - 1) + (q.get('jaw', 1) - 1) * jw); HP[:, 1] += y * (q.get('h', 1) - 1) * f; HP[:, 2] += (HP[:, 2] - e_[2]) * (q.get('d', 1) - 1) * f
    if 'drape' in p:   # a ponytail that lies on the hood instead of going through it
        a_, b_, dz = p['drape']; t_ = Hm['tri_v'][part(Hm, 'head')]; l_ = islands(np.stack([Hm['uv'][part(Hm, 'head')][..., 0], Hm['uv'][part(Hm, 'head')][..., 1]], -1), t_)
        for i in range(l_.max() + 1):
            v = np.unique(t_[l_ == i])
            if HP[v, 2].mean() < -0.08 and HP[v, 1].min() < b_: t = np.clip((a_ - HP[v, 1]) / (a_ - b_), 0, 1); HP[v, 2] += dz * t * t * (3 - 2 * t)
    rim = None
    if not same: HP, rim, rim_c, rim_n = fit_neck(HP, Hm['tri_v'][part(Hm, 'head')], Hm['tri_v'][part(Hm, 'head')], Bm['pos'], Bm['tri_v'][part(Bm, 'body')])
    skull = None
    if p.get('hat'):   # hair and the tips of the ears go under the wool, what cannot be seen there is left out
        ht_ = Hm['tri_v'][part(Hm, 'head')]; hu_ = np.stack([Hm['uv'][part(Hm, 'head')][..., 0], 1 - Hm['uv'][part(Hm, 'head')][..., 1]], -1); l_ = islands(hu_, ht_); main_ = l_ == np.bincount(l_).argmax(); sk_ = head_skin(maps['head_color'], p.get('headSkin')); px_ = np.clip((hu_[main_] * 2048).astype(int), 0, 2047); hair_ = np.ones(len(HP), bool); hair_[ht_[main_].ravel()] = sk_[px_[..., 1], px_[..., 0]].ravel() < 0.5
        skull = Cap(HP, ht_[main_], 0.5 * (eyeL + eyeR), 1.0 if g == 'm' else 0.975); covered = skull.hidden(HP[Hm['tri_v']]); HP = skull.press(HP, hair_)
    blink = morph('AK_09_EyeBlinkLeft') + morph('AK_10_EyeBlinkRight'); acts = np.concatenate([sum(w * morph(n) for n, w in d.items()) for _, d in FACE], 1)
    for role, m, P in (('body', Bm, Bm['pos'].astype(np.float64) if not same else HP), ('head', Hm, HP), ('opacity', Hm, HP)):
        s = part(m, role)
        if not s.any(): continue
        if skull is not None and role != 'body': s = s & ~covered
        if role == 'head' and p.get('strip'):   # necklaces and earrings stay at home
            u_ = np.stack([m['uv'][s][..., 0], 1 - m['uv'][s][..., 1]], -1); l_ = islands(u_, m['tri_v'][s]); c_ = np.array([(lambda x: 0.5 * (x.min(0) + x.max(0)))(u_[l_ == i].reshape(-1, 2)) for i in range(l_.max() + 1)]); s = s.copy(); s[np.nonzero(s)[0][np.isin(l_, [i for i, c in enumerate(c_) if any(a <= c[0] <= x and b <= c[1] <= y for a, b, x, y in p['strip'])])]] = False
        parts.append(dict(role=role, m=m, tv=m['tri_v'][s], nrm=m['nrm'][s], uv=np.stack([m['uv'][s][..., 0], 1 - m['uv'][s][..., 1]], -1), P=P))

    # --- classify --------------------------------------------------------------------------------------------------------------------
    hand_ref = None; items = []
    for q in parts:
        m = q['m']; red = [reduce_bone(b) for b in m['bones']]; q['red'] = np.array([BI[r] for r in red]); names_ = [b.replace('Bip01 ', '') for b in m['bones']]
        q['lab'] = islands(q['uv'], q['tv']); n = q['lab'].max() + 1; q['slot'] = np.zeros(len(q['tv']), int); q['kind'] = np.zeros(len(q['tv']), int); q['weight'] = np.ones(n)
        for i in range(n):
            k = q['lab'] == i; tv = q['tv'][k]; w = np.zeros(len(names_)); np.add.at(w, m['J'][tv].ravel(), m['W'][tv].ravel()); w /= w.sum()
            by = lambda *s: sum(w[j] for j, b in enumerate(names_) if any(x in b for x in s)); y = q['P'][tv][..., 1]
            if q['role'] == 'body':
                if 'slot' in m: s_, k_ = m['slot'][part(m, 'body')][k][0], m['kind'][part(m, 'body')][k][0]; slot, kind, wt = next(a for a, b in SLOT.items() if b == s_), next(a for a, b in KIND.items() if b == k_), 0.85 if s_ == 0 else (0.45 if y.max() < 0.075 and np.ptp(y) < 0.07 and m['nrm'][part(m, 'body')][k][..., 1].mean() < -0.6 else 0.95) if s_ == 3 else 1.0
                elif by('Finger') > 0.35: slot, kind, wt = 'none', 'skin', 0.85
                elif by('Foot', 'Toe') > 0.8 and y.max() < 0.2: slot, kind, wt = 'shoes', 'shoe', (0.45 if y.max() < 0.075 and np.ptp(y) < 0.07 and m['nrm'][part(m, 'body')][k][..., 1].mean() < -0.6 else 0.95)
                elif by('Thigh', 'Calf', 'Foot') + 0.5 * by('Pelvis') > 0.5: slot, kind, wt = 'bottom', 'cloth', 1.0
                else: slot, kind, wt = 'top', 'cloth', 1.0
            elif q['role'] == 'head':
                if by('Eye') > 0.9 and k.sum() < 200: slot, kind, wt = 'none', 'eye', 0.95
                elif y.max() < 1.66 and q['P'][tv][..., 2].min() > -0.03 and (by('MJaw', 'MTongue', 'MouthCorner', 'Mouth') > 0.4 or (k.sum() in (140, 80, 58, 47, 36, 8) and q['P'][tv][..., 0].__abs__().max() < 0.045)): slot, kind, wt = 'none', 'mouth', 0.32   # behind the lips, not a strand at the back of the head
                elif k.sum() > 1200 or i == np.bincount(q['lab']).argmax(): slot, kind, wt = 'hair', 'hair', 0.60   # face and scalp; the skin mask tells them apart
                else: slot, kind, wt = 'hair', 'hair', 0.42
            else: slot, kind, wt = 'hair', ('lash' if y.max() < (1.74 if g == 'm' else 1.66) and k.sum() < 60 and np.abs(q['P'][tv][..., 0]).max() < 0.065 and q['P'][tv][..., 2].min() > (0.09 if g == 'm' else 0.02) else 'card'), 1.0
            if p.get('scarf') and kind == 'hair': kind = 'cloth'
            q['slot'][k] = SLOT[slot]; q['kind'][k] = KIND[kind]; q['weight'][i] = wt * p.get('density', {}).get(kind, 1)
    body, head = parts[0], parts[1]

    # --- masks on the source maps ----------------------------------------------------------------------------------------------------
    S = 2048; hands = raster(body['uv'][body['kind'] == KIND['skin']] * S).astype(bool); allbody = raster(body['uv'] * S).astype(bool); made = tex(Bm, 'body', 'skin', 'L'), tex(Bm, 'body', 'dye', 'L')   # clothes from tailor.py say themselves what is skin and what takes the dye
    if made[0] is not None: bsk = made[0].astype(np.float32) / 255; hands = (hands if (hands & (bsk > 0.9)).sum() > 3000 else allbody) & (bsk > 0.9)
    else: bsk = bare_skin(maps['body_color'], hands, allbody, p.get('skin', []))
    Lb = lab(cv2.GaussianBlur(maps['body_color'], (0, 0), 1.2))
    hsk = head_skin(maps['head_color'], p.get('headSkin'))
    if p.get('headSkin') != 'all': hsk = tidy(hsk, head['uv'], head['lab'], maps['head_color'])
    if rim is not None: bare_rim(maps, head, hsk, rim)
    if 'face' in p:   # shift the face's skin in Lab (dL, da, db) and multiply its colourfulness
        L = lab(maps['head_color']); dL, da, db, sat = p['face']; o = L.copy(); o[..., 0] += dL; o[..., 1] = o[..., 1] * sat + da; o[..., 2] = o[..., 2] * sat + db; o = cv2.cvtColor(o, cv2.COLOR_LAB2RGB) * 255; m_ = hsk[..., None]
        maps['head_color'] = np.clip(maps['head_color'] * (1 - m_) + o * m_, 0, 255).astype(np.uint8)
    if not same:   # recolour the body's own skin to match the head's owner
        Hb = load_mesh(p.get('head')); hh = [i for i, x in enumerate(Hb['mats']) if x.endswith('body')]; hc = tex(Hb, 'body', 'color'); o = Hb['tri_mat'] == hh[0]
        uv = np.stack([Hb['uv'][o][..., 0], 1 - Hb['uv'][o][..., 1]], -1); fl = np.array([1 if 'Finger' in b else 0 for b in Hb['bones']]); fw = (fl[Hb['J'][Hb['tri_v'][o]]] * Hb['W'][Hb['tri_v'][o]]).sum((1, 2)) / 3
        hm = raster(uv[fw > 0.3] * S).astype(bool)
        neck = np.zeros((S, S), bool); neck[int(.5 * S):int(.58 * S), int(.36 * S):int(.64 * S)] = True
        dst_h = stats(hc, hm); dst_n = stats(maps['head_color'], neck)
        if 'face' in p and made[0] is not None: dL, da, db, sat = p['face']; dst_h = (dst_h[0] * [1, sat, sat] + [dL, da, db], dst_h[1])   # bare arms go with the face
        if hands.sum() > 500: maps['body_color'] = tone_match(maps['body_color'], np.clip(bsk, 0, 1), stats(maps['body_color'], hands), ((dst_h[0] * 0.6 + dst_n[0] * 0.4), dst_h[1]))
        Lb = lab(cv2.GaussianBlur(maps['body_color'], (0, 0), 1.2))
    if 'tone' in p:   # make the whole person darker or lighter (linear gain with a little contrast)
        t = p['tone']
        for k, msk in (('body_color', bsk), ('head_color', hsk)):
            lin = srgb2lin(maps[k] / 255.); y = lin @ [0.2126, 0.7152, 0.0722]; o = lin * np.array(t['gain']) * (np.maximum(y, 1e-4) / t.get('pivot', 0.35))[..., None] ** t.get('contrast', 0.0)
            maps[k] = np.clip(lin2srgb(lin * (1 - msk[..., None]) + o * msk[..., None]) * 255, 0, 255).astype(np.uint8)
        Lb = lab(cv2.GaussianBlur(maps['body_color'], (0, 0), 1.2))
    neck_ = np.zeros((S, S), bool); neck_[int(.3 * S):int(.58 * S), int(.36 * S):int(.64 * S)] = True; ch = natural_skin(maps, {'body_color': np.clip(bsk, 0, 1), 'head_color': np.clip(hsk, 0, 1)}, neck_ & (hsk > 0.9))
    if rim is not None: sh = match_seam(maps, body, head, bsk, hsk, rim, rim_c); print('   seam: Lab shift', None if sh is None else np.round(sh, 1))
    Lb = lab(cv2.GaussianBlur(maps['body_color'], (0, 0), 1.2))
    tints = {}; bt = np.zeros((S, S), np.float32); tri_area = 0.5 * np.linalg.norm(np.cross(body['P'][body['tv']][:, 1] - body['P'][body['tv']][:, 0], body['P'][body['tv']][:, 2] - body['P'][body['tv']][:, 0]), axis=1)
    for slot in ('top', 'bottom', 'shoes'):
        k = body['slot'] == SLOT[slot]
        if not k.any(): continue
        reg = raster(body['uv'][k] * S).astype(np.float32); reg = cv2.dilate(reg, np.ones((9, 9), np.uint8)) * (1 - np.clip(bsk * 1.5, 0, 1)); o = (p.get('tint') or {}).get(slot, {})
        for r in o.get('exclude', []): x0, y0, x1, y1 = px_rect(r); reg[y0:y1, x0:x1] = 0
        if made[1] is not None: say = made[1].astype(np.float32) / 127.5 - 1; reg *= np.clip(1 + say * 1.5, 0, 1)
        px = Lb[(reg > 0.5) & allbody]; px = px[px[:, 0] > 2]
        if len(px) < 500: continue
        if 'ref' in o: rf = np.array(o['ref'], float)
        else:   # densest colour of the garment
            hq = np.round(px / [6, 4, 4]).astype(int); u, c = np.unique(hq, axis=0, return_counts=True); rf = px[np.abs(hq - u[np.argmax(c)]).max(1) <= 1].mean(0)
        if o.get('all'): mk = reg * float(o['all'])
        else:
            mk = garment_mask(Lb, reg, rf, o.get('tolL', 34), o.get('tolC', 13 if slot != 'bottom' else 17)); mk = cv2.GaussianBlur(cv2.morphologyEx(mk, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)), (0, 0), 1.2)
        if made[1] is not None: mk = np.maximum(mk, reg * np.clip(say * 1.5, 0, 1))
        bt = np.maximum(bt, mk); lin = srgb2lin(maps['body_color'][mk > 0.6] / 255.); mean = lin.mean(0); lum = float(mean @ [0.2126, 0.7152, 0.0722]); tints[slot] = {'mean': mean.tolist(), 'lum': lum}
        # very dark cloth has almost no tonal steps left after compression: store it brighter and let the default tint bring it back down
        if lum < 0.05 and slot != 'shoes': tints[slot]['stored'] = 0.11; bt = np.where(mk > 0.02, np.clip((bt - 0.3) / 0.35, 0, 1), bt)
        elif lum > 0.18 and p.get('of') and all(o.get(slot) for o in p.get('outfits', [])): tints[slot]['stored'] = PALE   # light cloth made to be dyed: stored darker, see PALE
    ht = np.clip(1 - hsk * 1.35, 0, 1) * (p.get('headgear') is None)   # a cap or a beanie keeps its own colour
    k = raster(head['uv'][(head['kind'] == KIND['mouth']) | (head['kind'] == KIND['eye'])] * S); ht[cv2.dilate(k, np.ones((9, 9), np.uint8)) > 0] = 0; hsk[k > 0] = 0
    if ht.any() and not p.get('scarf'):
        on_ = raster(head['uv'] * S).astype(bool); hairline(maps, ht, hsk, on_, p.get('hairline') == 'tight'); dyes = [h for h in [(p.get('base') or {}).get('hair')] + [o.get('hair') for o in p.get('outfits', [])] if h]
        if dyes and max(float(srgb2lin(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.) @ [0.2126, 0.7152, 0.0722]) for h in dyes) > 5 * float((srgb2lin(maps['head_color'][(ht > 0.8) & on_] / 255.) @ [0.2126, 0.7152, 0.0722]).mean()): pale(maps, ht, hsk, on_)
    hl = srgb2lin(maps['head_color'][(ht > 0.8) & raster(head['uv'] * S).astype(bool)] / 255.)
    if len(hl) > 2000:
        m_ = hl.mean(0); hlum = float(m_ @ [0.2126, 0.7152, 0.0722]); tints['hair'] = {'mean': m_.tolist(), 'lum': hlum}; hk = np.clip((ht - 0.3) / 0.35, 0, 1)
        if p.get('coil'):   # cropped, tightly curled hair is painted as flat black in the source; give it its structure
            tv = head['tv']; hp = raster_attr(head['uv'][head['kind'] == KIND['hair']], head['P'][tv][head['kind'] == KIND['hair']], S); c = coils(hp, p['coil']) * 0.75 + coils(hp + 0.5, p['coil'] * 2.3) * 0.35
            lin = srgb2lin(maps['head_color'] / 255.); o = np.maximum(lin @ [0.2126, 0.7152, 0.0722], hlum * 0.6)[..., None] * (m_ / hlum) * (0.25 + 1.9 * c[..., None] ** 1.35)
            maps['head_color'] = np.clip(lin2srgb(lin * (1 - hk[..., None]) + o * hk[..., None]) * 255 + 0.5, 0, 255).astype(np.uint8); b_ = cv2.GaussianBlur(c, (0, 0), 0.8) * hk
            n_ = maps['head_normal'].astype(np.float32) / 127.5 - 1; n_[..., 0] -= cv2.Sobel(b_, cv2.CV_32F, 1, 0) * 0.9; n_[..., 1] += cv2.Sobel(b_, cv2.CV_32F, 0, 1) * 0.9; n_ /= np.linalg.norm(n_, axis=-1, keepdims=True); maps['head_normal'] = (n_ * 127.5 + 127.5).astype(np.uint8)
            hl = srgb2lin(maps['head_color'][(ht > 0.8) & raster(head['uv'] * S).astype(bool)] / 255.); m_ = hl.mean(0); hlum = float(m_ @ [0.2126, 0.7152, 0.0722]); tints['hair'] = {'mean': m_.tolist(), 'lum': hlum}
        if hlum < 0.05 and not p.get('scarf'):
            tints['hair']['stored'] = 0.09; ht = np.where(hk > 0, np.maximum(hk, ht), ht)   # the map itself follows when it is in the atlas
            if maps['hair'] is not None and len(parts) > 2:
                w = np.ones(maps['hair'].shape[:2], np.float32); l_ = parts[2]['kind'] == KIND['lash']
                if l_.any(): w[cv2.resize(cv2.dilate(raster(parts[2]['uv'][l_] * 1024, size=1024), np.ones((9, 9), np.uint8)), w.shape[::-1], interpolation=cv2.INTER_NEAREST) > 0] = 0   # some of these maps are not square
                maps['hair'] = np.dstack([np.clip(lin2srgb(lifted(srgb2lin(maps['hair'][..., :3] / 255.), w, hlum, 0.09)) * 255 + 0.5, 0, 255).astype(np.uint8), maps['hair'][..., 3]])

    # --- roughness from the specular maps -----------------------------------------------------------------------------------------------
    def rough(spec, skin, shoe, fine):
        s = spec.max(-1) / 255.; cloth = np.clip(0.93 - 0.75 * s, 0.5 if made[0] is None else 0.3, 0.95); sk = np.clip(0.60 - 0.55 * s, 0.32, 0.62); sh = np.clip(0.72 - 1.3 * s, 0.28, 0.8)
        return cloth * (1 - skin) * (1 - shoe) + sk * skin + sh * shoe * (1 - skin)
    shoe = cv2.dilate(raster(body['uv'][body['kind'] == KIND['shoe']] * S), np.ones((9, 9), np.uint8)).astype(np.float32)
    rb = rough(maps['body_specular'], bsk, shoe, 1); hr = np.clip(0.62 - 0.6 * maps['head_specular'].max(-1) / 255., 0.35, 0.7); rh = rough(maps['head_specular'], hsk, np.zeros_like(shoe), 1) * hsk + (np.maximum(rough(maps['head_specular'], 0 * hsk, np.zeros_like(shoe), 1), 0.84) if p.get('headgear') else hr) * (1 - hsk)   # caps are cloth, hair is smoother
    mouth = raster(head['uv'][head['kind'] == KIND['mouth']] * S); rh[mouth > 0] = 0.38; eye = cv2.dilate(raster(head['uv'][head['kind'] == KIND['eye']] * S), np.ones((9, 9), np.uint8)); rh[eye > 0] = 0.08

    # --- wool: a sheet of its own for the knitted cap --------------------------------------------------------------------------------------
    packed = parts[:2]
    if skull is not None:
        own = p['hat'] if isinstance(p['hat'], str) else None; w_, h_ = 640, 205; c_, n_, r_ = knitted(w_, h_, 92, own or '#9a9da2'); a_, b_, c2, d_ = np.array([[0, 0], [w_, 0], [w_, h_], [0, h_]], float) / S   # in a colour of its own, or in that of the outfit
        for k, im in (('color', c_), ('normal', n_), ('data', np.dstack([r_, np.full((h_, w_), 0.0 if own else 1.0), np.zeros((h_, w_))]))): maps['wool_' + k] = np.zeros((S, S, 3), np.float32); maps['wool_' + k][:h_, :w_] = im
        packed = packed + [dict(role='wool', uv=np.array([[a_, b_, c2], [a_, c2, d_]]), lab=np.zeros(2, int), weight=np.array([0.9]), slot=np.full(2, SLOT['none' if own else 'accent']))]
        if not own: m_ = srgb2lin(c_.reshape(-1, 3) / 255.).mean(0); tints['accent'] = {'mean': m_.tolist(), 'lum': float(m_ @ [0.2126, 0.7152, 0.0722]), 'stored': PALE}

    # --- one atlas -------------------------------------------------------------------------------------------------------------------------
    polys, groups = [], []
    for qi, q in enumerate(packed):
        n = q['lab'].max() + 1; low = [raster((q['uv'][q['lab'] == i] * 256), size=256).astype(bool) for i in range(n)]; gid = np.arange(n)
        for i in range(n):
            for j in range(i):
                a, b = low[i], low[j]
                if (a & b).sum() > 0.5 * min(a.sum(), b.sum()) and min(a.sum(), b.sum()) > 2: gid[gid == gid[i]] = gid[j]
        for u in np.unique(gid): mem = np.nonzero(gid == u)[0]; w = max(q['weight'][mem]); groups.append((qi, mem, w)); polys.append(q['uv'][np.isin(q['lab'], mem)] * S * w)
    scale, place = pack(polys, A)
    owner = np.zeros((A, A), np.int32); xf = []
    for gi, ((qi, mem, w), (r, tx, ty, W, H)) in enumerate(zip(groups, place)):
        q = packed[qi]; k = np.isin(q['lab'], mem); src = q['uv'][k] * S; mn = (src * w * scale).reshape(-1, 2).min(0); R = ROT[r]; off = {0: [0, 0], 1: [H, 0], 2: [W, H], 3: [0, W]}[r]
        t = np.array(off) + [tx, ty] - R @ mn; xf.append((R, w * scale, t)); at = src * w * scale @ R.T + t; q.setdefault('auv', np.zeros_like(q['uv']))[k] = at / A
        for tr in at: cv2.fillConvexPoly(owner, np.round(tr * 16).astype(np.int32), gi + 1, shift=4)
    inside = owner > 0; dist, near = cv2.distanceTransformWithLabels((~inside).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    lut = np.zeros(near.max() + 1, np.int32); ii = np.nonzero(inside.ravel())[0]; lut[near.ravel()[ii]] = owner.ravel()[ii]; full = lut[near]
    col = np.zeros((A, A, 3), np.float32); nor = np.zeros((A, A, 3), np.float32); nor[..., 2] = 1; dat = np.zeros((A, A, 3), np.float32); cache = {}
    def level(role, kind, s):   # prefilter before minification
        key = (role, kind, round(float(np.log2(max(min(s, 1), 0.05)) * 4)))
        if key not in cache:
            im = {'color': lambda: maps[role + '_color'].astype(np.float32), 'normal': lambda: maps[role + '_normal'].astype(np.float32) / 127.5 - 1,
                  'data': lambda: maps['wool_data'] if role == 'wool' else np.stack([rb, bt, bsk], -1).astype(np.float32) if role == 'body' else np.stack([rh, ht, hsk], -1).astype(np.float32)}[kind]()
            q = next(x for x in packed if x['role'] == role); v = raster(q['uv'] * S).astype(bool); v = cv2.erode(v.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool); im = nearest_fill(im, v)
            if s < 0.85: im = cv2.GaussianBlur(im, (0, 0), 0.42 / s)
            cache[key] = im
        return cache[key]
    for gi, (R, s, t) in enumerate(xf):
        sel = full == gi + 1; ys, xs = np.nonzero(sel); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5); d = np.stack([gx - t[0], gy - t[1]], -1) @ R / s - 0.5   # R orthonormal: inverse = transpose
        role = packed[groups[gi][0]]['role']; mx, my = d[..., 0].astype(np.float32), d[..., 1].astype(np.float32); sb = sel[y0:y1, x0:x1]
        for kind, dst in (('color', col), ('normal', nor), ('data', dat)):
            v = cv2.remap(level(role, kind, s), mx, my, cv2.INTER_CUBIC if kind == 'color' else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            if kind == 'normal': xy = np.stack([v[..., 0], -v[..., 1]], -1) @ R.T; v = np.concatenate([xy, v[..., 2:]], -1); v /= np.linalg.norm(v, axis=-1, keepdims=True) + 1e-6
            dst[y0:y1, x0:x1][sb] = v[sb]
    dye = runtime_mask(np.clip(dat, 0, 1)); of = np.array([0] + [packed[qi]['slot'][np.isin(packed[qi]['lab'], mem)][0] for qi, mem, _ in groups])[full]
    for slot, t in tints.items():
        if 'stored' in t: k = (of == SLOT[slot]) & (dye > 0); col[k] = lin2srgb(lifted(srgb2lin(np.clip(col[k], 0, 255) / 255.), dye[k], t['lum'], t['stored'])) * 255
    out = os.path.join(WORK, 'people', pid); os.makedirs(out, exist_ok=True)
    save = lambda n, a: Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8)).save(os.path.join(out, n + '.png'), compress_level=1)
    save('color', col); save('normal', nor * 127.5 + 127.5); save('data', dat * 255)

    plastic = None
    if p.get('glasses'):   # a plain patch in a free corner of the atlas, coloured by the 'accent' tint
        free = cv2.erode((dist > 3).astype(np.uint8), np.ones((33, 33), np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0); yy, xx = np.nonzero(free)
        if len(yy) == 0: raise RuntimeError('no free corner in the atlas')
        i = int(np.argmax(yy + xx)); y, x = yy[i], xx[i]; sl = (slice(y - 16, y + 16), slice(x - 16, x + 16)); col[sl] = lin2srgb(np.array(0.2)) * 255; nor[sl] = (0, 0, 1); dat[sl] = (0.24, 1, 0); plastic = np.array([x, y], float) / A; tints['accent'] = {'mean': [0.012, 0.011, 0.011], 'lum': 0.2, 'stored': 0.2}
        save('color', col); save('normal', nor * 127.5 + 127.5); save('data', dat * 255)

    # --- hair cards and lashes keep their own cut-out map -----------------------------------------------------------------------------------
    if maps['hair'] is not None and len(parts) > 2:
        h = maps['hair']; a = h[..., 3]; rgb = nearest_fill(h[..., :3], a > 160); save('hair', np.dstack([rgb, a]).astype(np.float32))
        hn = maps['hair_n']
        if hn is not None: v = hn.astype(np.float32) / 127.5 - 1; v[..., 1] *= -1; save('hair_n', v * 127.5 + 127.5)
        q = parts[2]; q['auv'] = q['uv']

    # --- vertices ---------------------------------------------------------------------------------------------------------------------------
    V = []
    for qi, q in enumerate(parts):
        m = q['m']; Wr = np.zeros((len(m['pos']), len(BONES))); np.add.at(Wr, (np.repeat(np.arange(len(m['pos'])), 8), q['red'][m['J']].ravel()), m['W'].ravel())
        if qi > 0:   # eyelids: how far each vertex turns about the eye axis in the blink shape
            idx = {b.replace('Bip01 ', ''): i for i, b in enumerate(m['bones'])}; c = 0.5 * (m['bind'][idx['LEye']][:3, 3] + m['bind'][idx['REye']][:3, 3])
            a = m['pos'].astype(np.float64); b = a + blink; ang = lambda v: np.arctan2(v[:, 1] - c[1], v[:, 2] - c[2]); dl = ang(a) - ang(b); mv = np.linalg.norm(blink, axis=1) > 3e-4
            lid = np.where(mv & (Wr[:, BI['REye']] + Wr[:, BI['LEye']] < 0.5), np.clip(dl / BLINK, 0, 1), 0); Wr *= (1 - lid)[:, None]; Wr[:, BI['Lid']] = lid; q['lidmax'] = float(np.rad2deg(dl[mv].max())) if mv.any() else 0
        tv = q['tv'].reshape(-1); uv = q['auv'].reshape(-1, 2); nr = q['nrm'].reshape(-1, 3).astype(np.float64); nr /= np.linalg.norm(nr, axis=1)[:, None] + 1e-12
        if qi == 1 and rim is not None:   # foreign head: share the collar's normals so the seam does not catch the light
            nb_ = np.zeros((len(Bm['pos']), 3)); bk = part(Bm, 'body'); np.add.at(nb_, Bm['tri_v'][bk].ravel(), Bm['nrm'][bk].reshape(-1, 3)); x = q['P'][tv]; d = np.full(len(x), 9.0); at = np.zeros(len(x), int)
            for i in range(0, len(rim), 4): e_ = np.linalg.norm(x - rim[i], axis=1); k = e_ < d; d[k] = e_[k]; at[k] = i
            nb_ /= np.linalg.norm(nb_, axis=1)[:, None] + 1e-9; ra, rb_, rf = rim_n
            way, bald = bare(body, bsk, *loop_of(body['tv'], body['P'])); way, bald = (way[np.repeat(np.arange(len(way)), 24)] * (1 - rf)[:, None] + np.roll(way, -1, 0)[np.repeat(np.arange(len(way)), 24)] * rf[:, None]), np.repeat(bald, 24) * (1 - rf) + np.repeat(np.roll(bald, -1), 24) * rf
            t = np.clip(1 - d / 0.03, 0, 1)[:, None] * (bald[at][:, None] > 0.5); t = t * t * (3 - 2 * t); rn = nb_[ra[at]] * (1 - rf[at])[:, None] + nb_[rb_[at]] * rf[at][:, None]; rn /= np.linalg.norm(rn, axis=1)[:, None] + 1e-9; nr = nr * (1 - t) + rn * t; nr /= np.linalg.norm(nr, axis=1)[:, None] + 1e-12
        if qi == 2:   # cut-out strands are lit like the volume of hair they belong to, not like flat strips of paper
            x = q['P'][tv]; e_ = c + np.array([0, 0.02, -0.075]); d = x - np.stack([np.full(len(x), e_[0]), np.minimum(e_[1], x[:, 1] - 0.005), np.full(len(x), e_[2])], 1); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
            f = np.where((nr * d).sum(1) < 0, -1.0, 1.0)[:, None]; k = np.repeat(q['kind'], 3)[:, None] != KIND['lash']; b = nr * f * 0.35 + d * 0.65; nr = np.where(k, b / np.linalg.norm(b, axis=1)[:, None], nr)
        V.append(dict(pos=q['P'][tv], nrm=nr, uv=uv, W=Wr[tv], slot=np.repeat(q['slot'], 3), kind=np.repeat(q['kind'], 3), grp=np.full(len(tv), 1 if qi == 2 else 0), face=acts[tv] if qi > 0 else np.zeros((len(tv), acts.shape[1])), under=np.zeros(len(tv))))
        if qi == 1 and rim is not None:
            from scipy.spatial import cKDTree
            tree = cKDTree(V[0]['pos']); wl = np.array([V[0]['W'][k].mean(0) if k else np.zeros(len(BONES)) for k in tree.query_ball_point(rim[::24], 2e-5)]); f = np.tile(np.arange(24) / 24, len(wl))[:, None]; wl = np.repeat(wl, 24, 0) * (1 - f) + np.repeat(np.roll(wl, -1, 0), 24, 0) * f
            d, i = cKDTree(rim).query(V[-1]['pos']); t = np.clip(1 - d / 0.05, 0, 1)[:, None]; t = np.where(d[:, None] < 0.002, 1, t * t * (3 - 2 * t)) * (wl[i].sum(1)[:, None] > 0.5); V[-1]['W'] = V[-1]['W'] * (1 - t) + wl[i] * t
            V[-1], t_ = seam(V[-1], *loop_of(tv.reshape(-1, 3), q['P']), tv, rim, way, bald, body, bsk, tuck=bool(p.get('of')))
            if t_ is not None: V.append(t_)
            if p.get('nape'):
                piece, poly = nape(V[0], body, head); V.append(piece); V[1], n_ = below(V[1], piece, poly)
                if t_ is not None:   # where the new cloth is sewn on, nothing shows from below
                    sewn = np.array([all(q[2] < piece['pos'][:, 2].max() + 0.02 and cv2.pointPolygonTest(poly, (float(q[0]), float(q[1])), True) > -0.002 for q in e_) for e_ in t_['pos'].reshape(-1, 6, 3)[:, :2]]); V[2] = {k: v[np.repeat(~sewn, 6)] for k, v in t_.items()}
                print(f'   nape: {len(piece["pos"]) // 3} triangles of cloth, {n_[0]} below it are gone, {n_[1]} corners moved in')
            necks = sum(len(x['pos']) for x in V[1:])
    if plastic is not None:
        hd = parts[1]['lab'] == np.bincount(parts[1]['lab']).argmax(); hv, hu = parts[1]['tv'][hd].ravel(), np.clip(parts[1]['auv'][hd].reshape(-1, 2) * A, 0, A - 1).astype(int); hn_ = np.zeros((len(HP), 2)); np.add.at(hn_, hv, np.stack([dat[hu[:, 1], hu[:, 0], 2], np.ones(len(hv))], 1)); hi_ = np.unique(hv); gp, gn_, gt = glasses(p['glasses'], eyeL, eyeR, HP[hi_], hn_[hi_, 0] / hn_[hi_, 1]); gt = gt.reshape(-1); W_ = np.zeros((len(gt), len(BONES))); W_[:, BI['Head']] = 1
        V.append(dict(pos=gp[gt], nrm=gn_[gt], uv=np.repeat(plastic[None], len(gt), 0), W=W_, slot=np.full(len(gt), SLOT['accent']), kind=np.full(len(gt), KIND['glass']), grp=np.zeros(len(gt), int), face=np.zeros((len(gt), acts.shape[1])), under=np.zeros(len(gt))))
    if skull is not None:
        w = skull.wool(1, 1); T_ = w['tri'].reshape(-1); n_ = len(T_); R, s_, t_ = xf[next(j for j, g_ in enumerate(groups) if g_[0] == 2)]; at = ((1.5 + w['uv'] * (np.array([640, 205]) - 3)) * s_) @ R.T + t_; W_ = np.zeros((n_, len(BONES))); W_[:, BI['Head']] = 1; print(f'   knitted cap: {n_ // 3} triangles')
        V.append(dict(pos=w['pos'][T_], nrm=w['nrm'][T_], uv=at[T_] / A, W=W_, slot=np.full(n_, packed[2]['slot'][0]), kind=np.full(n_, KIND['cloth']), grp=np.zeros(n_, int), face=np.zeros((n_, acts.shape[1])), under=np.zeros(n_)))
    cat = {k: np.concatenate([v[k] for v in V]) for k in V[0]}
    if p.get('build'):
        was = cat['pos']; cat['pos'] = figure(was, cat['nrm'], cat['W'], p['build'], 1.80 if g == 'm' else 1.74)
        if rim is not None:   # the neck goes where the collar goes
            from scipy.spatial import cKDTree
            n0 = len(V[0]['pos']); go = cat['pos'] - was; tree = cKDTree(was[:n0]); c_ = np.array([go[:n0][k].mean(0) if k else np.zeros(3) for k in tree.query_ball_point(rim[::24], 2e-5)]); f = np.tile(np.arange(24) / 24, len(c_))[:, None]; along = np.repeat(c_, 24, 0) * (1 - f) + np.repeat(np.roll(c_, -1, 0), 24, 0) * f
            nk = slice(n0, n0 + necks); d, i = cKDTree(rim).query(was[nk]); t = np.clip(1 - d / 0.045, 0, 1)[:, None]; t = np.where(d[:, None] < 0.004, 1, t * t * (3 - 2 * t)); cat['pos'][nk] = was[nk] + go[nk] * (1 - t) + along[i] * t
    key = np.concatenate([np.round(cat['pos'] * 50000), np.round(cat['nrm'] * 200), np.round(cat['uv'] * 8192), cat['slot'][:, None], cat['kind'][:, None], cat['grp'][:, None]], 1).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); vt = {k: v[first] for k, v in cat.items()}; tri = inv.reshape(-1, 3)
    grp = vt['grp'][tri[:, 0]]; P = vt['pos']; bad = (tri[:, 0] == tri[:, 1]) | (tri[:, 1] == tri[:, 2]) | (tri[:, 0] == tri[:, 2]); tri = tri[~bad]; grp = grp[~bad]
    n0 = int((grp == 0).sum()); vt, tri, grp = refine(vt, tri, grp, p.get('refine', max(0, 9300 - n0))); P = vt['pos']
    ao = ao_bake(P, vt['nrm'], P[tri], np.where(grp == 1, 0.55, 1.0)); cards = vt['grp'] == 1
    if cards.any(): ao[cards] = np.maximum(ao[cards], ao_bake(P[cards], -vt['nrm'][cards], P[tri], np.where(grp == 1, 0.55, 1.0)))
    u_ = vt['under'] > 0
    if u_.any(): from scipy.spatial import cKDTree; ao[u_] = np.maximum(ao[u_], 0.9 * ao[~u_ & (vt['grp'] == 0)][cKDTree(P[~u_ & (vt['grp'] == 0)]).query(P[u_] + vt['nrm'][u_] * 0.004)[1]])   # as light as the skin around it: it is there to be seen through a crack
    o = np.argsort(-vt['W'], axis=1)[:, :4]; w = np.take_along_axis(vt['W'], o, 1); w /= w.sum(1)[:, None]; wi = np.floor(w * 255 + 0.5).astype(int); wi[:, 0] += 255 - wi.sum(1)
    save_pack(os.path.join(out, 'mesh.bin'), {'id': pid, 'gender': g, 'tints': tints, 'bones': BONES, 'hair': len(parts) > 2, 'texels': scale, 'faces': [n for n, _ in FACE]},
              {'pos': P.astype('<f4'), 'nrm': vt['nrm'].astype('<f4'), 'uv': vt['uv'].astype('<f4'), 'joints': o.astype('u1'), 'weights': wi.astype('u1'), 'ao': np.clip(ao * 255, 0, 255).astype('u1'),
               'slot': vt['slot'].astype('u1'), 'kind': vt['kind'].astype('u1'), 'face': vt['face'].astype('<f4'), 'opaque': tri[grp == 0].astype('<u4'), 'cards': tri[grp == 1].astype('<u4')})
    fillr = inside.mean(); print(f"{pid}: {len(P)} verts, {n0} -> {(grp == 0).sum()}+{(grp == 1).sum()} tris, atlas scale {scale:.2f} fill {fillr:.2f}, lid {parts[1]['lidmax']:.0f} deg, height {P[:, 1].max():.2f}, tints { {k: '#%02x%02x%02x' % tuple(int(c) for c in lin2srgb(np.array(v['mean'])) * 255) for k, v in tints.items()} }, {time.time() - t0:.0f} s", flush=True)
    if debug:
        T = [cv2.resize(col, (640, 640), interpolation=cv2.INTER_AREA)[..., ::-1], cv2.resize(nor * 127.5 + 127.5, (640, 640), interpolation=cv2.INTER_AREA)[..., ::-1], cv2.resize(dat * 255, (640, 640), interpolation=cv2.INTER_AREA)[..., ::-1]]
        cv2.imwrite(os.path.join(out, 'preview.jpg'), np.clip(np.hstack(T), 0, 255).astype(np.uint8), [1, 88])


def main():
    a = sys.argv[1:]; jobs = 6
    if os.name == 'nt': import ctypes; ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)   # below normal, the helpers inherit it: this machine is shared
    if '--jobs' in a: i = a.index('--jobs'); jobs = int(a[i + 1]); del a[i:i + 2]
    todo = [c for c in people() if not a or c['id'] in a]
    if len(todo) == 1 or jobs == 1: [build(c) for c in todo]
    else:
        from multiprocessing import Pool
        with Pool(min(jobs, len(todo))) as pool: pool.map(build, todo, chunksize=1)


if __name__ == '__main__': main()
