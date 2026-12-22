"""Bags, phone and umbrella → .cache/work/characters/bags/<id>/ (mesh.bin, color, normal, data .png).

  python -I -X utf8 build_bags.py [backpack messenger props]

backpack: a scanned school backpack (Google Scanned Objects, CC-BY 4.0) with its brand patches removed and its cloth recolourable.
messenger, phone, umbrella: modelled here.  fit_bags.py puts them on every body.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from PIL import Image
from common import *
from build_people import raster, raster_attr, nearest_fill, ao_bake, lab

A = 2048; SLOT_BAG = 6; KIND_CLOTH, KIND_HARD = 0, 5
GSO = os.path.join(ROOT, '.cache', 'raw', 'gso', 'jansport')


def load_obj(path):
    V, T, F = [], [], []
    for l in open(path, encoding='utf8'):
        p = l.split()
        if not p: continue
        if p[0] == 'v': V.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt': T.append([float(x) for x in p[1:3]])
        elif p[0] == 'f': F.append([[int(y) if y else 0 for y in x.split('/')][:2] for x in p[1:4]])
    return np.array(V), np.array(T), np.array(F) - 1


def vnormals(P, tri):
    n = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]); N = np.zeros_like(P); [np.add.at(N, tri[:, k], n) for k in range(3)]; return N / (np.linalg.norm(N, axis=1)[:, None] + 1e-12)


def smooth_field(N, tri, it):
    """Blur a vertex field over the mesh (umbrella weights)."""
    from scipy.sparse import coo_matrix, diags
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); M = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(N),) * 2).tocsr(); M.data[:] = 1; M = diags(1 / np.maximum(np.asarray(M.sum(1)).ravel(), 1)) @ M
    for _ in range(it): N = 0.4 * N + 0.6 * (M @ N); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    return N


def bake_normals(P, tri_uv, tri, Nhi, Nlo, size):
    """Tangent-space map that turns the smooth normals back into the detailed ones, in the same frame the shader builds from uv derivatives."""
    p = P[tri]; uv = tri_uv * [1, 1]; e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]; d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    att = raster_attr(tri_uv, np.concatenate([Nhi[tri], Nlo[tri], np.repeat(np.concatenate([e1, e2, d1, d2], 1)[:, None], 3, 1)], 2), size); hi, lo, E1, E2, D1, D2 = att[..., 0:3], att[..., 3:6], att[..., 6:9], att[..., 9:12], att[..., 12:14], att[..., 14:16]
    n = lo / (np.linalg.norm(lo, axis=-1, keepdims=True) + 1e-9); c = lambda a, b: np.cross(a, b); q2, q1 = c(E2, n), c(n, E1)   # cotangent frame: gradients of u and v on the surface
    T = q2 * D1[..., :1] + q1 * D2[..., :1]; B = q2 * D1[..., 1:] + q1 * D2[..., 1:]; k = 1 / np.sqrt(np.maximum(np.maximum((T * T).sum(-1), (B * B).sum(-1)), 1e-20))[..., None]; T, B = T * k, B * k
    s = np.where((D1[..., :1] * D2[..., 1:] - D1[..., 1:] * D2[..., :1]) < 0, -1, 1); T, B = T * s, B * s
    M = np.stack([T, B, n], -1); v = np.zeros_like(hi); ok = np.abs(np.linalg.det(M)) > 1e-3; v[ok] = np.linalg.solve(M[ok], hi[ok][..., None])[..., 0]; v[~ok] = (0, 0, 1); v /= np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9
    return v


def save_maps(out, col, nor, dat):
    os.makedirs(out, exist_ok=True)
    for n, a in (('color', col), ('normal', nor * 127.5 + 127.5), ('data', dat * 255)): Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8)).save(os.path.join(out, n + '.png'), compress_level=1)
    cv2.imwrite(os.path.join(out, 'preview.jpg'), np.clip(np.hstack([cv2.resize(x, (640, 640), interpolation=cv2.INTER_AREA)[..., ::-1] for x in (col, nor * 127.5 + 127.5, dat * 255)]), 0, 255).astype(np.uint8))


def weave(size, seed, a=2.4):
    """Fine cloth grain as a height field."""
    r = np.random.default_rng(seed).normal(0, 1, (size, size)).astype(np.float32); yy, xx = np.mgrid[0:size, 0:size]
    return (cv2.GaussianBlur(r, (0, 0), 0.8) * 0.8 + 0.5 * np.sin(xx * 2 * np.pi / a) * np.sin(yy * 2 * np.pi / a)).astype(np.float32)


def strap_strip(col, nor, dat, box, base, seed, stitch=True, tint=0):
    """Paint a strap (runs along x) into a free part of the atlas: woven webbing with bound edges and stitching."""
    x0, y0, x1, y1 = box; h, w = x1 - x0, y1 - y0; g = weave(max(h, w), seed)[:h, :w]; u = (np.arange(w) + 0.5) / w; edge = np.clip(np.minimum(u, 1 - u) / 0.10, 0, 1); c = np.full((h, w), base, np.float32) * (1 + 0.10 * g); c *= (0.72 + 0.28 * edge)[None]
    if stitch:
        for e in (0.13, 0.87): x = int(e * w); on = (np.arange(h) // 9) % 3 != 0; c[on, x:x + 2] = base * 2.6
    col[y0:y1, x0:x1] = lin2srgb(np.repeat(c.T[..., None], 3, 2)) * 255; hx = cv2.Sobel((g * 0.02 + edge[None] ** 0.5 * 0.5).astype(np.float32), cv2.CV_32F, 1, 0) * 0.6; hy = cv2.Sobel(g * 0.02, cv2.CV_32F, 0, 1) * 0.6; n = np.dstack([-hy.T, -hx.T, np.ones_like(hx.T)]); nor[y0:y1, x0:x1] = n / np.linalg.norm(n, axis=-1, keepdims=True); dat[y0:y1, x0:x1] = (0.82, tint, 0)


def backpack():
    V, T, F = load_obj(os.path.join(GSO, 'meshes', 'model.obj')); fv, ft = F[..., 0], F[..., 1]; uv = np.stack([T[:, 0], 1 - T[:, 1]], 1)
    im = np.array(Image.open(os.path.join(GSO, 'materials', 'textures', 'texture.png')).convert('RGB'))
    # brand patches: inpaint the big one with cloth, the strap one with webbing
    S = im.shape[0]; small = cv2.resize(im, (A, A), interpolation=cv2.INTER_AREA)
    for poly, grow in (([[0.5745, 0.306], [0.609, 0.3295], [0.5635, 0.392], [0.532, 0.368]], 9), ([[0.3525, 0.745], [0.389, 0.756], [0.381, 0.775], [0.345, 0.764]], 7)):
        m = np.zeros((A, A), np.uint8); cv2.fillPoly(m, [np.round(np.array(poly) * A).astype(np.int32)], 255); m = cv2.dilate(m, np.ones((grow, grow), np.uint8)); ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min() - 60, ys.max() + 60, xs.min() - 60, xs.max() + 60
        sub, ms = small[y0:y1, x0:x1], m[y0:y1, x0:x1]; fill = cv2.inpaint(cv2.GaussianBlur(sub, (0, 0), 3), ms, 5, cv2.INPAINT_TELEA).astype(np.float32); fill = cv2.GaussianBlur(fill, (0, 0), 7) + np.random.default_rng(4).normal(0, 3.5, sub.shape[:2])[..., None]
        k = cv2.GaussianBlur(ms.astype(np.float32) / 255, (0, 0), 1.2)[..., None]; small[y0:y1, x0:x1] = np.clip(sub * (1 - k) + fill * k, 0, 255).astype(np.uint8)
    # to wearer's space: up = y, the padded side looks at the wearer (+z), squeezed from bulging full to normally filled
    P = np.stack([-V[:, 0], V[:, 2], V[:, 1]], 1); n = np.cross(P[fv[:, 1]] - P[fv[:, 0]], P[fv[:, 2]] - P[fv[:, 0]]); a = np.linalg.norm(n, axis=1); n /= a[:, None] + 1e-12
    c = uv[ft].mean(1); px = small[np.clip((c[:, 1] * A).astype(int), 0, A - 1), np.clip((c[:, 0] * A).astype(int), 0, A - 1)].astype(float); back = (px.max(1) < 60) & (n[:, 2] > 0.85); d = (n[back] * a[back][:, None]).sum(0); yaw = np.arctan2(d[0], d[2]); cs, sn = np.cos(-yaw), np.sin(-yaw)
    P = np.stack([P[:, 0] * cs + P[:, 2] * sn, P[:, 1], -P[:, 0] * sn + P[:, 2] * cs], 1); P -= [np.median(P[fv[back]].reshape(-1, 3)[:, 0]), 0, np.percentile(P[fv[back]].reshape(-1, 3)[:, 2], 70)]; P[:, 0] -= np.percentile(P[:, 0], [4, 96]).mean(); P *= [0.95, 0.97, 0.74]
    print('backpack yaw', round(np.degrees(yaw), 1), 'box', P.min(0).round(3), P.max(0).round(3))
    Nh = vnormals(P, fv); Ns = smooth_field(Nh, fv, 14)
    L = lab(cv2.GaussianBlur(small, (0, 0), 1)); blue = np.clip((-L[..., 2] - 14) / 14, 0, 1); lin = srgb2lin(small / 255.); y = lin @ [0.2126, 0.7152, 0.0722]; valid = cv2.erode(raster(uv[ft] * A), np.ones((3, 3), np.uint8)).astype(bool)
    mean = lin[(blue > 0.9) & valid].mean(0); lum = float(mean @ [0.2126, 0.7152, 0.0722]); print('cloth', mean, lum)
    # the scan is saturated blue: rebuild its light and dark from all channels, a plain luminance would be noisy
    v = (lin / mean).mean(-1); grey = np.clip(v, 0, 3) * 0.16; col = np.where(blue[..., None] > 0, lin * (1 - blue[..., None]) + grey[..., None] * blue[..., None], lin); dark = 1 - blue; col = col * (1 + 0.5 * dark[..., None])
    nor = bake_normals(P, uv[ft], fv, Nh, Ns, A); nor = nearest_fill(nor.astype(np.float32), valid); g = weave(A, 3) * 0.05; nor[..., 0] -= cv2.Sobel(g, cv2.CV_32F, 1, 0) * 0.35; nor[..., 1] -= cv2.Sobel(g, cv2.CV_32F, 0, 1) * 0.35; nor /= np.linalg.norm(nor, axis=-1, keepdims=True)
    bright = np.clip((y - 0.25) / 0.2, 0, 1) * (1 - blue); dat = np.dstack([0.68 - 0.3 * bright, blue, np.zeros_like(blue)]).astype(np.float32); col = nearest_fill(lin2srgb(np.clip(col, 0, 1)).astype(np.float32) * 255, valid); dat = nearest_fill(dat, valid)
    strap = [760, 20, 1784, 148]; web = [760, 180, 1784, 232]; strap_strip(col, nor, dat, strap, 0.022, 5); strap_strip(col, nor, dat, web, 0.018, 6, False)
    # one vertex per (position, uv)
    k, first, inv = np.unique(F.reshape(-1, 2), axis=0, return_index=True, return_inverse=True); tri = inv.reshape(-1, 3); out = os.path.join(WORK, 'bags', 'backpack'); pos, nrm = P[k[:, 0]], Ns[k[:, 0]]
    nh = Nh[k[:, 0]]; ao = np.minimum(1, ao_bake(pos, nh, pos[tri[::3]], np.ones(len(tri[::3])), 0.10, 40) + 0.04)
    save_maps(out, col, nor, dat); K = len(k)
    save_pack(os.path.join(out, 'mesh.bin'), {'id': 'backpack', 'tints': {'bag': {'mean': [0.16, 0.16, 0.16], 'lum': 0.16, 'stored': 0.16}}, 'strapUV': [v / A for v in strap], 'webUV': [v / A for v in web]},
              {'pos': pos.astype('<f4'), 'nrm': nrm.astype('<f4'), 'uv': uv[k[:, 1]].astype('<f4'), 'ao': np.clip(ao * 255, 0, 255).astype('u1'), 'slot': np.full(K, SLOT_BAG, 'u1'), 'kind': np.full(K, KIND_CLOTH, 'u1'), 'opaque': tri.astype('<u4')})


def grid(nu, nv, f):
    """Quad patch from f(u, v in 0-1) → positions; returns positions, uv 0-1, triangles."""
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); u, v = u.ravel(), v.ravel(); i = np.arange((nv - 1) * nu).reshape(nv - 1, nu)[:, :-1].ravel()
    return f(u, v), np.stack([u, v], 1), np.concatenate([np.stack([i, i + nu, i + 1], 1), np.stack([i + 1, i + nu, i + nu + 1], 1)])


class Kit:
    """Collects patches that share the kit atlas."""
    def __init__(self): self.p, self.uv, self.t, self.n, self.c = [], [], [], [], 0
    def add(self, P, uv, tri, box, out=None, flip=False, normals=None):
        tri = tri[:, [0, 2, 1]] if flip else tri; f = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]])
        if out is not None and (f * out(P[tri].mean(1))).sum() < 0: tri = tri[:, [0, 2, 1]]
        self.p.append(P); self.uv.append(np.array(box[:2]) / A + uv * (np.array(box[2:]) - np.array(box[:2])) / A); self.t.append(tri + self.c); self.n.append(vnormals(P, tri) if normals is None else normals); self.c += len(P)
    def arrays(self, weld=1e-5, hard=0.35):
        P, uv, t, N = np.concatenate(self.p), np.concatenate(self.uv), np.concatenate(self.t), np.concatenate(self.n)
        _, w = np.unique(np.round(P / 1e-5).astype(np.int64), axis=0, return_inverse=True); w = w.ravel(); S = np.zeros((w.max() + 1, 3)); np.add.at(S, w, N); S /= np.linalg.norm(S, axis=1)[:, None] + 1e-9; k = (S[w] * N).sum(1) > hard; N[k] = S[w][k]; return P, uv, t, N


def tube(path, r, sides=8, cap=True):
    path = np.asarray(path, float); n = len(path); r = np.broadcast_to(r, n); tan = np.gradient(path, axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None]; a = np.cross(tan, [0.31, 0.2, 0.93]); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(tan, a); th = np.arange(sides + 1) / sides * 2 * np.pi
    N = (a[:, None] * np.cos(th)[None, :, None] + b[:, None] * np.sin(th)[None, :, None]); P = path[:, None] + N * r[:, None, None]; u, v = np.meshgrid(th / 2 / np.pi, np.linspace(0, 1, n)); i = (np.arange(n - 1)[:, None] * (sides + 1) + np.arange(sides)).ravel(); k = sides + 1
    return P.reshape(-1, 3), np.stack([u.ravel(), v.ravel()], 1), np.concatenate([np.stack([i, i + 1, i + k], 1), np.stack([i + 1, i + k + 1, i + k], 1)]), N.reshape(-1, 3)


BOX = dict(flap=[20, 20, 1020, 720], front=[20, 740, 1020, 1440], gusset=[20, 1460, 1020, 1600], web=[20, 1620, 1044, 1700], canopy=[1060, 20, 2030, 990], screen=[1060, 1010, 1260, 1420], case=[1280, 1010, 1480, 1420], metal=[1620, 1010, 1720, 1110], plastic=[1740, 1010, 1840, 1110], wood=[1860, 1010, 1960, 1110])


def kit_maps():
    col = np.full((A, A, 3), 60, np.float32); nor = np.zeros((A, A, 3), np.float32); nor[..., 2] = 1; dat = np.zeros((A, A, 3), np.float32); dat[..., 0] = 0.7; rng = np.random.default_rng(11)
    sl = lambda b: (slice(b[1], b[3]), slice(b[0], b[2]))
    def put(name, c, rough, tint, height=None, amp=1.0):
        b = BOX[name]; h, w = b[3] - b[1], b[2] - b[0]; pad = 8; big = (slice(max(0, b[1] - pad), b[3] + pad), slice(max(0, b[0] - pad), b[2] + pad)); c = np.broadcast_to(np.asarray(c, np.float32), (h, w, 3)) if np.ndim(c) != 3 else c
        col[big] = lin2srgb(np.asarray(c[0, 0], float)) * 255; col[sl(b)] = lin2srgb(np.clip(c, 0, 1)) * 255; dat[big] = (np.mean(rough), np.mean(tint), 0); dat[sl(b)] = np.dstack([np.broadcast_to(np.float32(rough), (h, w)), np.broadcast_to(np.float32(tint), (h, w)), np.zeros((h, w), np.float32)])
        if height is not None: H = height.astype(np.float32); n = np.dstack([-cv2.Sobel(H, cv2.CV_32F, 1, 0) * amp, -cv2.Sobel(H, cv2.CV_32F, 0, 1) * amp, np.ones_like(H)]); nor[sl(b)] = n / np.linalg.norm(n, axis=-1, keepdims=True)
    def canvas(name, seed, folds):
        b = BOX[name]; h, w = b[3] - b[1], b[2] - b[0]; g = weave(max(h, w), seed, 3.1)[:h, :w]; big = sum(cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), s) * s * k for s, k in ((60, 1.0), (26, 0.35))); big /= big.std() + 1e-6
        return g, big * folds, h, w
    # canvas with stitched hems; the flap carries two leather straps with buckles
    for name in ('front', 'flap', 'gusset'):
        g, f, h, w = canvas(name, 20 + len(name), 1.0); yy, xx = np.mgrid[0:h, 0:w]; e = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy) if name != 'gusset' else 9999).astype(np.float32); hem = np.clip((e - 26) / 3, 0, 1); H = g * 0.08 + f * 0.55 - hem * 1.2; c = 0.20 * (1 + 0.09 * g + 0.05 * f) * (0.86 + 0.14 * np.clip(e / 16, 0, 1)); st = (np.abs(e - 20) < 1.3) & (((xx + yy) // 8) % 3 != 0); c = np.where(st, c * 1.7, c); T = np.ones((h, w), np.float32); R = np.full((h, w), 0.86, np.float32); C = np.repeat(c[..., None], 3, 2)
        if name == 'flap':
            for cx in (0.24, 0.76):
                m = (np.abs(xx - cx * w) < 34) & (yy > 0.10 * h); ed = np.clip((34 - np.abs(xx - cx * w)) / 6, 0, 1); lth = np.array([0.105, 0.048, 0.022]) * (0.85 + 0.25 * cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 2)[..., None]) * (0.6 + 0.4 * ed[..., None]); C[m] = lth[m]; T[m] = 0; R[m] = 0.5; H = np.where(m, H * 0.3 + 5 * ed, H); s2 = m & (np.abs(np.abs(xx - cx * w) - 26) < 1.6) & ((yy // 8) % 3 != 0); C[s2] = (0.30, 0.22, 0.13)
                q = (np.abs(xx - cx * w) < 46) & (np.abs(yy - 0.80 * h) < 34); i_ = (np.abs(xx - cx * w) < 34) & (np.abs(yy - 0.80 * h) < 22); r_ = q & ~i_; C[r_] = (0.42, 0.36, 0.25); R[r_] = 0.3; T[r_] = 0; H = np.where(r_, 9, H)
        put(name, C, R, T, H, 0.5)
    b = BOX['web']; strap_strip(col, nor, dat, b, 0.20, 9, True, 1)
    # umbrella cloth seen from above: eight panels, seams on the ribs
    b = BOX['canopy']; n = b[2] - b[0]; yy, xx = np.mgrid[0:n, 0:n]; X, Y = (xx + 0.5) / n * 2 - 1, (yy + 0.5) / n * 2 - 1; R_ = np.hypot(X, Y); th = (np.arctan2(Y, X) / (np.pi / 4)) % 1; seam = np.minimum(th, 1 - th) * R_ * n * 0.39; g = weave(n, 31, 2.2); c = 0.2 * (1 + 0.04 * g) * (0.80 + 0.20 * np.clip(seam / 7, 0, 1)) * (0.9 + 0.1 * np.clip((1 - R_) * 60, 0, 1)); H = np.clip(seam / 10, 0, 1) * 2 + g * 0.04; put('canopy', np.repeat(c[..., None], 3, 2).astype(np.float32), 0.62, 1, H, 0.4)
    # phone: lit screen with a chat, dark case
    b = BOX['screen']; h, w = b[3] - b[1], b[2] - b[0]; im = np.full((h, w, 3), 0.012, np.float32); cv2.rectangle(im, (7, 7), (w - 8, h - 8), (0.55, 0.60, 0.66), -1); y = 50
    for k, (side, wd, hh) in enumerate(((0, 100, 26), (1, 120, 40), (0, 130, 40), (0, 70, 24), (1, 90, 26), (1, 126, 56), (0, 110, 26))): x = 18 if side == 0 else w - 18 - wd; cv2.rectangle(im, (x, y), (x + wd, y + hh), (0.80, 0.82, 0.84) if side == 0 else (0.10, 0.30, 0.75), -1); y += hh + 12
    cv2.rectangle(im, (7, 7), (w - 8, 38), (0.30, 0.34, 0.42), -1); put('screen', im, 0.12, 0); put('case', (0.016, 0.017, 0.02), 0.35, 0); put('metal', (0.45, 0.45, 0.46), 0.28, 0); put('plastic', (0.012, 0.012, 0.013), 0.4, 0); put('wood', (0.13, 0.065, 0.03), 0.42, 0)
    return col, nor, dat


def write(out, name, k, kind, extra=None, bend=0.4):
    P, uv, t, N = k.arrays(); ao = np.minimum(1, ao_bake(P, N, P[t], np.ones(len(t)), 0.10, 48) + 0.03)
    save_pack(os.path.join(out, name + '.bin'), {'id': name, **(extra or {})}, {'pos': P.astype('<f4'), 'nrm': N.astype('<f4'), 'uv': uv.astype('<f4'), 'ao': np.clip(ao * 255, 0, 255).astype('u1'), 'slot': np.full(len(P), SLOT_BAG, 'u1'), 'kind': np.full(len(P), kind, 'u1'), 'opaque': t.astype('<u4')}); print(name, len(P), 'verts', len(t), 'tris', P.min(0).round(3), P.max(0).round(3))


def messenger():
    """Canvas messenger bag, back panel at z = 0 facing +z (the wearer), hanging point at the origin's top edge."""
    k = Kit(); W, H = 0.172, 0.128; rng = np.random.default_rng(5); cf = rng.normal(0, 1, (6, 5))
    def wob(u, v): return sum(cf[i, j] * np.sin((i + 1) * 2.1 * u + j) * np.cos((j + 1) * 1.9 * v + i) for i in range(6) for j in range(5)) * 0.00075
    def shape(u, v, s=1.0): a, b = u * 2 - 1, v * 2 - 1; m = np.maximum(np.abs(a), np.abs(b)); q = (np.abs(a) ** 7 + np.abs(b) ** 7) ** (1 / 7) + 1e-9; return a * m / q * W * s, -b * m / q * H, m
    def front(u, v): x, y, m = shape(u, v); return np.stack([x, y, -0.062 - 0.024 * (1 - m ** 2.6) * (0.8 + 0.2 * v) + wob(u, v) * (1 - m ** 4)], 1)
    def back(u, v): x, y, m = shape(u, v); return np.stack([x, y, -0.004 + 0.006 * (1 - m ** 3)], 1)
    k.add(*grid(17, 13, front), BOX['front'], out=lambda c: np.array([0, 0, -1.0])); k.add(*grid(9, 7, back), BOX['front'], out=lambda c: np.array([0, 0, 1.0]))
    t = np.linspace(0, 1, 49); per = np.concatenate([np.stack([np.linspace(0, 1, 13)[:-1], np.zeros(12)], 1), np.stack([np.ones(12), np.linspace(0, 1, 13)[:-1]], 1), np.stack([1 - np.linspace(0, 1, 13)[:-1], np.ones(12)], 1), np.stack([np.zeros(12), 1 - np.linspace(0, 1, 13)[:-1]], 1), [[0, 0]]])
    def gusset(u, v): i = np.round(u * 48).astype(int); q = per[i]; x, y, m = shape(q[:, 0], q[:, 1]); b = 1 + 0.02 * np.sin(np.pi * v); return np.stack([x * b, y * b, -0.004 + (-0.062 + 0.004) * v], 1)
    k.add(*grid(49, 4, gusset), BOX['gusset'], out=lambda c: c * [1, 1, 0])
    def flap(u, v):   # comes over the top from the back, hangs over the front
        a = u * 2 - 1; s = v * 1.18; over = np.clip(s / 0.20, 0, 1); down = np.clip((s - 0.20) / 0.98, 0, 1); vv = down * 0.80; rnd = np.clip((np.abs(a) - 0.80) / 0.2, 0, 1) ** 2 * 0.035 * down ** 3; x, y, m = shape(u, vv, 1.015); f = front(u, vv); arch = np.sin(np.pi * over) * 0.007 * (down <= 0)
        return np.stack([x, np.where(down > 0, y + rnd, H + 0.003 + arch), np.where(down > 0, f[:, 2] - 0.006 - 0.003 * (1 - down) , -0.004 + (-0.068) * over)], 1)
    k.add(*grid(17, 14, flap), BOX['flap'], out=lambda c: np.stack([0 * c[:, 0], (c[:, 2] > -0.065) * 1.0, -np.ones(len(c))], 1))
    u = np.linspace(0, 1, 17); lo = flap(u, np.ones(17)); hi = lo + [0, 0.001, 0.0065]; k.add(np.concatenate([lo, hi]), np.concatenate([np.stack([u, np.full(17, 0.985)], 1), np.stack([u, np.full(17, 1.0)], 1)]), np.concatenate([[(i, i + 1, i + 17), (i + 1, i + 18, i + 17)] for i in range(16)]), BOX['flap'], out=lambda c: np.array([0, -1.0, 0]))
    out = os.path.join(WORK, 'bags', 'kit'); save_maps(out, *kit_maps()); write(out, 'messenger', k, KIND_CLOTH, {'webUV': [v / A for v in BOX['web']], 'tints': {'bag': {'mean': [0.2] * 3, 'lum': 0.2, 'stored': 0.2}}})


def props():
    out = os.path.join(WORK, 'bags', 'kit'); w, h, d, r = 0.0365, 0.0755, 0.0042, 0.009
    # phone: x right, y up, screen towards +z
    k = Kit(); th = np.linspace(0, np.pi / 2, 4); q = np.concatenate([np.stack([sx * (w - r) + r * np.cos(th + o), sy * (h - r) + r * np.sin(th + o)], 1) for sx, sy, o in ((1, 1, 0), (-1, 1, np.pi / 2), (-1, -1, np.pi), (1, -1, 1.5 * np.pi))]); n = len(q); fan = np.array([(0, i, i + 1) for i in range(1, n - 1)]); uv = np.stack([q[:, 0] / w / 2 + 0.5, 0.5 - q[:, 1] / h / 2], 1)
    k.add(np.column_stack([q, np.full(n, d)]), uv, fan, BOX['screen'], out=lambda c: np.array([0, 0, 1.0])); k.add(np.column_stack([q, np.full(n, -d)]), uv, fan, BOX['case'], out=lambda c: np.array([0, 0, -1.0]))
    i = np.arange(n); j = (i + 1) % n; k.add(np.concatenate([np.column_stack([q, np.full(n, d)]), np.column_stack([q, np.full(n, -d)])]), np.full((2 * n, 2), 0.5), np.concatenate([np.stack([i, i + n, j], 1), np.stack([j, i + n, j + n], 1)]), BOX['case'], out=lambda c: c * [1, 1, 0]); write(out, 'phone', k, KIND_HARD)
    # umbrella: grip centre at the origin, shaft along +y; fit_bags.py makes the shaft as long as its bearer needs it
    k = Kit(); R, top, ribs, rise = 0.53, 0.90, 8, 0.20
    def dome(u, v, dz=0.0):
        th = u * 2 * np.pi; rho = v; f = (u * ribs) % 1; sag = 1 - 0.055 * np.sin(np.pi * f) * rho ** 2; y = top - rise * (1 - np.sqrt(np.maximum(1 - (rho * 0.93) ** 2, 0))) / (1 - np.sqrt(1 - 0.93 ** 2)) - 0.012 * np.sin(np.pi * f) * rho ** 1.5; return np.stack([np.cos(th) * rho * R * sag, y + dz, np.sin(th) * rho * R * sag], 1)
    for dz, up in ((0, 1.0), (-0.0015, -1.0)): P, uv, t = grid(ribs * 3 + 1, 7, lambda u, v: dome(u, v, dz)); k.add(P, np.stack([P[:, 0], P[:, 2]], 1) / R * 0.5 + 0.5, t, BOX['canopy'], out=lambda c, up=up: np.array([0, up, 0]))
    P, uv, t, N = tube([[0, -0.03, 0], [0, 0.4, 0], [0, top - 0.01, 0], [0, top + 0.045, 0]], [0.0048, 0.0048, 0.0045, 0.002], 6); k.add(P, uv, t, BOX['metal'], out=lambda c: c * [1, 0, 1], normals=N)
    a = np.linspace(0, np.pi, 7); P, uv, t, N = tube(np.concatenate([[[0, 0.085, 0], [0, 0.03, 0], [0, -0.04, 0]], np.stack([0.024 - 0.024 * np.cos(a), -0.06 - 0.024 * np.sin(a), 0 * a], 1), [[0.048, -0.045, 0]]]), 0.0105, 8); k.add(P, uv, t, BOX['wood'], normals=N)
    for i in range(ribs):   # stretchers: seen from below they make it an umbrella rather than a dish
        c, s_ = np.cos(i * 2 * np.pi / ribs), np.sin(i * 2 * np.pi / ribs); e = dome(np.array([i / ribs]), np.array([0.55]))[0]; P, uv, t, N = tube([[0, top - 0.21, 0], e - [0, 0.004, 0]], 0.0016, 3); k.add(P, uv, t, BOX['metal'], normals=N)
    write(out, 'umbrella', k, KIND_CLOTH)


def main():
    todo = sys.argv[1:] or ['backpack', 'messenger', 'props']
    for t in todo: globals()[t]()


if __name__ == '__main__': main()
