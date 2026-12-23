"""Leaves and petals that no free scan covers, built from botanical outlines; veins grown the way they grow in the leaf.

Tulip poplar (four lobes, notched tip), sweetgum (five-point star), American holly (spined margin), plus the bracts and petals
of dogwood, cherry, crape myrtle, azalea and southern magnolia.  Output joins the scans in .cache/vegetation/sprites (or in the folder after --out).
"""
import os, sys
import numpy as np, cv2
from scipy import ndimage as ndi

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); OUT = os.path.abspath(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else os.path.join(ROOT, '.cache/vegetation/sprites')
S = 512; Q = 2; B = S * Q  # leaves are drawn at twice the size


def spline(pts, closed=True, n=24):
    """Catmull-Rom through points; a third column of 1 marks a sharp corner."""
    P = np.array([p[:2] for p in pts], float); sharp = [len(p) > 2 and p[2] for p in pts]; m = len(P); out = []
    for i in range(m if closed else m - 1):
        p0, p1, p2, p3 = P[(i - 1) % m] if closed or i else P[i], P[i], P[(i + 1) % m], P[(i + 2) % m] if closed or i + 2 < m else P[i + 1]
        t1 = (p2 - p1) * 0.9 if sharp[i] else (p2 - p0) * 0.5; t2 = (p2 - p1) * 0.9 if sharp[(i + 1) % m] else (p3 - p1) * 0.5
        for t in np.linspace(0, 1, n, endpoint=False):
            h = [2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, -2 * t**3 + 3 * t**2, t**3 - t**2]
            out.append(h[0] * p1 + h[1] * t1 + h[2] * p2 + h[3] * t2)
    if not closed: out.append(P[-1])
    return np.array(out)


def raster(poly, size=S, ss=4):
    im = np.zeros((size * ss, size * ss), np.uint8); cv2.fillPoly(im, [np.round(poly * ss * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    return cv2.resize(im, (size, size), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def to_px(p, scale, cx=S / 2, base=S - 70):
    p = np.asarray(p, float); return np.stack([cx + p[:, 0] * scale, base - p[:, 1] * scale], -1)


def height_to_normal(h, k):
    gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) * k; gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) * k
    n = np.dstack([-gx, gy, np.ones_like(h)]); return n / np.linalg.norm(n, axis=-1, keepdims=True)


def write(name, rgb, a, n):
    cv2.imwrite(os.path.join(OUT, name + '.png'), (np.dstack([np.clip(rgb, 0, 1)[..., ::-1], np.clip(a, 0, 1)]) * 255 + 0.5).astype(np.uint8))
    cv2.imwrite(os.path.join(OUT, name + '_n.png'), ((n[..., ::-1] * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8))


def noise(sigma, seed=0, size=S):
    r = np.random.default_rng(seed); x = ndi.gaussian_filter(r.standard_normal((size, size)), sigma, mode='wrap'); return (x / x.std()).astype(np.float32)


def mirror(half):
    """Right half listed from the base to the tip; returns the closed outline."""
    left = [(-p[0], *p[1:]) for p in half[::-1] if abs(p[0]) > 1e-6]; return list(half) + left


def jitter(half, r, amt):
    return [(p[0] * (1 + r.uniform(-amt, amt)), p[1] * (1 + r.uniform(-amt, amt) * 0.6), *p[2:]) for p in half]


def warp(r, bend, wave):
    """No leaf is the mirror image of itself: the same soft shift for the outline and for the main veins."""
    c = r.uniform(-1, 1); ph = r.uniform(0, 6.28, 4)
    def f(p):
        p = np.asarray(p, float); x, y = p[:, 0], p[:, 1]; k = np.clip(np.hypot(x, y), 0, 1)
        return np.stack([x + bend * c * y * y + wave * k * np.sin(3.1 * y + ph[0]) + wave * 0.6 * k * np.sin(7.3 * y + 2 * x + ph[1]), y + wave * k * np.sin(3.7 * x + ph[2]) + wave * 0.6 * k * np.sin(8.1 * x + 1.5 * y + ph[3])], -1)
    return f


def line(a, q, w0, w1, gain=1.0):
    """A line that gets thinner; below one pixel it gets paler instead."""
    m = len(q)
    for i in range(m - 1):
        w = w0 + (w1 - w0) * i / max(m - 1, 1); t = max(1, int(round(w))); g = gain * min(1.0, w / t)
        x0, y0 = np.floor(np.minimum(q[i], q[i + 1])).astype(int) - t - 2; x1, y1 = np.ceil(np.maximum(q[i], q[i + 1])).astype(int) + t + 3; x0, y0 = max(x0, 0), max(y0, 0)
        if min(x1, B) <= x0 or min(y1, B) <= y0: continue
        s = np.zeros((min(y1, B) - y0, min(x1, B) - x0), np.uint8)
        cv2.line(s, tuple(int((v - o) * 16) for v, o in zip(q[i], (x0, y0))), tuple(int((v - o) * 16) for v, o in zip(q[i + 1], (x0, y0))), int(255 * g), t, cv2.LINE_AA, 4)
        b = a[y0:y0 + s.shape[0], x0:x0 + s.shape[1]]; np.maximum(b, s.astype(np.float32) / 255, out=b)


rot = lambda d, g: np.array([d[0] * np.cos(g) - d[1] * np.sin(g), d[0] * np.sin(g) + d[1] * np.cos(g)])


def grow(mask, mains, r, step=26, ang=(56, 40), up=0.35, ends=0.95, first=0.06, net=(13, 60), width=4.2):
    """mains: polylines in pixels of the big canvas with a width.  Side veins leave them alternately, bend towards the tip and, near the edge, run along it into the next one;
    fine cross veins stand on them; returns the four orders as pictures."""
    dm = ndi.distance_transform_edt(mask > 0.5).astype(np.float32); sm = cv2.GaussianBlur(dm, (0, 0), 7); gy, gx = np.gradient(sm); occ = np.zeros((B, B), np.int32); v = [np.zeros((B, B), np.float32) for _ in range(3)]; size = float(dm.max()); lines = []
    def walk(p, d, own, length, turn, target, rim, w, wob=0.0045, skip=5):
        out = [p.copy()]; g = 0.0; left = 38
        for i in range(int(length / 2)):
            p = p + d * 2; x, y = int(p[0]), int(p[1])
            if not (1 < x < B - 2 and 1 < y < B - 2) or dm[y, x] < 2.5: break
            out.append(p.copy())
            if i > skip and occ[y, x] and occ[y, x] != own: break
            g = g * 0.9 + r.normal(0, wob); a = g
            if target is not None: a += turn * np.sign(d[0] * target[1] - d[1] * target[0])
            if rim > 0 and dm[y, x] < rim:  # along the edge, towards the tip, for a short way
                left -= 1
                if left < 0: break
                t = np.array([-gy[y, x], gx[y, x]]); t /= np.linalg.norm(t) + 1e-6; t = t if t @ (target if target is not None else d) > 0 else -t; k = 0.15 * (1 - dm[y, x] / rim); a += k * np.clip(d[0] * t[1] - d[1] * t[0], -1, 1)
            d = rot(d, a)
        return np.array(out)
    def mark(q, ident):
        for i in range(len(q) - 1): cv2.line(occ, tuple(int(c) for c in q[i]), tuple(int(c) for c in q[i + 1]), ident, 2)
    ident = 1
    for q, w in mains:
        q = resample(q, 2.0); lines.append((q, ident)); mark(q, ident); line(v[0], q, w, w * 0.22); ident += 1
    second = []
    for (q, own), (_, w) in list(zip(lines, mains)):
        L = len(q) * 2.0; stops = np.arange(first * L, ends * L, step * (0.75 + 0.45 * r.random()))[::-1]
        for k, s in enumerate(stops):
            i = min(int(s / 2), len(q) - 3); d = q[min(i + 3, len(q) - 1)] - q[max(i - 3, 0)]; d /= np.linalg.norm(d) + 1e-6; t = s / L
            for side in (-1, 1):
                j = int(np.clip(i + side * step * 0.12 + r.normal(0, step * 0.06), 1, len(q) - 2)); g = np.radians(ang[0] + (ang[1] - ang[0]) * t + r.normal(0, 2.5)) * side
                c = walk(q[j].copy(), rot(d, g), own, 900, 0.0042 * up / 0.35, d, size * 0.20, 1)
                if len(c) < 8: continue
                n = ident; ident += 1; mark(c, n); ww = width * (0.55 + 0.45 * min(1, len(c) * 2 / 160)); line(v[1], c, ww, 0.9); second.append((c, n))
    third = 0
    for q, own in second + lines:
        s = net[0] * r.random() + 6
        while s < len(q) * 2 - 6:
            i = min(int(s / 2), len(q) - 2); d = q[min(i + 2, len(q) - 1)] - q[max(i - 2, 0)]; d /= np.linalg.norm(d) + 1e-6
            for side in (-1, 1):
                c = walk(q[i].copy(), rot(d, np.radians(r.uniform(68, 100)) * side), own, net[1] * r.uniform(0.6, 1.5), 0, None, 0, 1, wob=0.030, skip=2)
                if len(c) > 3: n = ident; ident += 1; mark(c, n); line(v[2], c, 1.5, 0.8); third += 1
            s += net[0] * r.uniform(0.7, 1.4)
    # the finest net: borders between random cells
    m = int((B / 9) ** 2); pts = r.uniform(0, B, (m, 2)); from scipy.spatial import cKDTree
    yy, xx = np.mgrid[0:B, 0:B]; inside = mask > 0.3; dd, _ = cKDTree(pts).query(np.stack([xx[inside], yy[inside]], -1), k=2, workers=4); fine = np.zeros((B, B), np.float32); fine[inside] = np.exp(-((dd[:, 1] - dd[:, 0]) / 1.5) ** 2)
    return v + [fine], dm


def resample(q, d):
    q = np.asarray(q, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.arange(0, s[-1], d); return np.stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])], -1)


def teeth(poly, period, amp, r):
    """Fine teeth that lean towards the tip of their lobe."""
    d = np.gradient(poly, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-6; nn = np.stack([d[:, 1], -d[:, 0]], -1); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(poly, axis=0), axis=1))]
    w = max(int(5 * Q), 2); t = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); turn = np.roll(t, -w) - np.roll(t, w); turn = np.where(np.abs(turn) > 3.5, 0, turn); area = 0.5 * np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1]); turn = ndi.gaussian_filter1d(turn * np.sign(area), w, mode='wrap'); calm = np.clip(1 + turn / 0.35, 0, 1)  # none in the notches
    u = s / period + 0.25 * np.sin(s / period * 0.7) + 0.15 * np.sin(s / period * 1.9); f = u % 1.0; return poly - nn * (np.where(f < 0.72, f / 0.72, (1 - f) / 0.28) - 0.5)[:, None] * amp * calm[:, None]


def veined(name, outline, mains, petiole, color, vein, seed, scale, bend=0.05, wave=0.018, serr=None, spots=0, soft=0.0, spines=0, relief=0.5, **kw):
    r = np.random.default_rng(seed); f = warp(r, bend, wave); px = lambda p: to_px(f(p), scale * Q, B / 2, B - 70 * Q)
    poly = to_px(f(spline(outline, n=60)), scale * Q, B / 2, B - 70 * Q)
    if serr: poly = teeth(resample(np.vstack([poly, poly[:1]]), 1.0), serr[0] * Q, serr[1] * Q, r)
    a = raster(poly, B, 2); (v1, v2, v3, v4), dm = grow(a, [(px(spline(l, False, 30)), w * Q) for l, w in mains], r, **kw)
    g = lambda x, s: cv2.GaussianBlur(x, (0, 0), s)
    near = g(np.maximum(v1, v2 * 0.75), 5); d2 = ndi.distance_transform_edt(np.maximum(v1, v2) < 0.35).astype(np.float32); d3 = ndi.distance_transform_edt(np.maximum(np.maximum(v1, v2), v3 * 1.2) < 0.35).astype(np.float32)
    dome2, dome3 = 1 - np.exp(-(d2 / 17) ** 1.5), 1 - np.exp(-(d3 / 6) ** 1.5); inner = 1 - np.exp(-dm / 30)
    keep = 1 - soft; pale = 1 - (1 - 0.80 * np.clip(v1 * 1.1, 0, 1)) * (1 - 0.55 * v2 * keep) * (1 - 0.32 * v3 * keep) * (1 - 0.13 * v4 * keep)
    n = lambda s, k: noise(s * Q, seed * 10 + k, B); base = np.array(color, np.float32)[None, None] * (1 + 0.030 * n(26, 1) + 0.020 * n(5, 2) + 0.022 * n(0.8, 3))[..., None]
    base = base * ((0.955 + 0.05 * dome2 + 0.035 * dome3) * (1 - 0.16 * near * (1 - v1)) * (0.94 + 0.06 * inner))[..., None]; base = base * (1 + np.float32([0.04, 0.0, -0.04]) * (n(18, 4) * 0.5)[..., None])
    vein = np.array(vein, np.float32); rgb = base * (1 - pale[..., None]) + vein * pale[..., None]; e = np.exp(-(dm / 3.0) ** 2)[..., None] * 0.30; rgb = rgb * (1 - e) + (vein * 0.9) * e
    # a few spots of the summer: brown in the middle, pale round it
    ins = np.argwhere(dm > 14)
    for _ in range(spots):
        y, x = ins[r.integers(len(ins))]; R = r.uniform(1.6, 5.2); w = int(R * 4) + 3; yy, xx = np.mgrid[-w:w + 1, -w:w + 1]; y, x = np.clip(y, w, B - w - 1), np.clip(x, w, B - w - 1); q = np.hypot(yy * r.uniform(0.8, 1.2), xx) + r.normal(0, 0.5, yy.shape); s = np.s_[y - w:y + w + 1, x - w:x + w + 1]
        halo = np.exp(-(q / (R * 1.7)) ** 2)[..., None] * 0.35; core = (1 / (1 + np.exp((q - R) * 1.6)))[..., None] * 0.75; c = rgb[s] * (1 - halo) + rgb[s] * np.float32([1.35, 1.12, 0.8]) * halo; rgb[s] = c * (1 - core) + np.float32([0.30, 0.20, 0.11]) * core
    pet = np.zeros((B, B), np.float32); q = px(petiole); q = resample(spline([tuple(c) for c in q], False, 12), 3); line(pet, q, 6.5 * Q, 5.0 * Q); pet = g(pet, 1.0); out = (pet * (1 - a))[..., None] > 0.2
    side = np.clip(ndi.distance_transform_edt(pet > 0.5) / (3 * Q), 0, 1)[..., None]; rgb = np.where(out, np.float32([0.60, 0.57, 0.30]) * (0.72 + 0.34 * side), rgb)
    # relief: veins lie in grooves, the blade bulges between them, the whole undulates a little
    h = relief * (4.6 * dome2 + 0.75 * dome3 - 1.6 * g(v1, 2.5) - 0.16 * v4) + 5.0 * n(34, 5) * inner + 0.09 * n(1.6, 6) + 0.35 * n(6, 7)
    if spines:  # leathery blade: the edge rises and falls between the spines
        ring = np.zeros((B, B), np.uint8); arc = np.zeros((B, B), np.float32); s = np.linspace(0, 1, len(poly), endpoint=False); ij = np.clip(np.round(poly).astype(int), 0, B - 1); ring[ij[:, 1], ij[:, 0]] = 1; arc[ij[:, 1], ij[:, 0]] = s; ix = ndi.distance_transform_edt(ring == 0, return_distances=False, return_indices=True); wv = np.cos(2 * np.pi * spines * 2 * arc[ix[0], ix[1]]); h = h + 26 * g(wv.astype(np.float32), 5) * np.exp(-dm / 44)
    h = np.where(pet * (1 - a) > 0.2, 6 * np.sqrt(np.clip(side[..., 0], 0, 1)), h); h = g(h.astype(np.float32), 1.1); nn = height_to_normal(h, 0.125 * 1.15)
    down = lambda x: cv2.resize(x.astype(np.float32), (S, S), interpolation=cv2.INTER_AREA); A = np.maximum(a, pet); al = down(A); w = np.maximum(down(A)[..., None], 1e-3); rgb = down(np.clip(rgb, 0, 1) * A[..., None]) / w; nn = down(nn); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    xs = np.where((al > 0.5).any(0))[0]; d = int(round(S / 2 - (xs[0] + xs[-1] + 1) / 2)); write(name, *(np.roll(x, d, 1) for x in (rgb, al, nn)))  # the middle of the leaf in the middle of the picture


def lobes(r, axes, base):
    """Outline of a palmate leaf, right half: (angle, reach, half width, reach of the notch before it)."""
    pts = [(0, base - 0.075, 1), (0.055, base - 0.11)]
    pol = lambda a, d: np.array([np.sin(np.radians(a)) * d, base + np.cos(np.radians(a)) * d])
    prof = [(0.50, 1.0), (0.64, 0.86), (0.78, 0.55), (0.90, 0.21)]
    for k, (ang, reach, half, notch) in enumerate(axes):
        d = np.array([np.sin(np.radians(ang)), np.cos(np.radians(ang))]); s = np.array([d[1], -d[0]]); o = np.array([0, base])  # s points to the lower side
        low = [tuple(o + d * reach * u + s * half * w * r.uniform(0.93, 1.07)) for u, w in prof]; high = [tuple(o + d * reach * u - s * half * w * r.uniform(0.93, 1.07)) for u, w in prof[::-1]]
        if k: pts.append(tuple(pol(notch[0], notch[1])))
        pts += low
        if ang > 0: pts += [(*(o + d * reach), 1)] + high
        else: pts += [(*(o + d * reach), 1)]
    return pts


def main():
    r = np.random.default_rng(3)
    # tulip poplar: broad base, two side lobes that point outwards and up, a wide shallow notch at the top; some with one more tooth below
    shapes = [dict(low=0.40, wide=0.55, sinus=0.29, tip=0.40, top=0.97, notch=0.85, tooth=0), dict(low=0.36, wide=0.58, sinus=0.33, tip=0.43, top=0.95, notch=0.84, tooth=0.20), dict(low=0.44, wide=0.52, sinus=0.25, tip=0.37, top=1.00, notch=0.86, tooth=0), dict(low=0.38, wide=0.57, sinus=0.35, tip=0.44, top=0.94, notch=0.83, tooth=0.17)]
    for i, k in enumerate(shapes):
        def half(q):
            L, W, N, T, H = k['low'] * q.uniform(.95, 1.05), k['wide'] * q.uniform(.95, 1.05), k['sinus'] * q.uniform(.93, 1.07), k['tip'] * q.uniform(.93, 1.07), k['top'] * q.uniform(.97, 1.03)
            o = [(0.13, -0.030), (0.30, 0.010)] + ([(0.435, 0.085), (0.515, k['tooth'], 1), (0.500, k['tooth'] + 0.075)] if k['tooth'] else [(0.435, 0.105), (0.515, 0.235)])
            return o + [(W, L, 1), (W * 0.79, L + 0.022), (N * 1.12, L + 0.085), (N, L + 0.17), (N * 1.06, L + 0.29), (T * 0.94, H - 0.13), (T, H, 1), (T * 0.70, H - 0.055), (T * 0.34, k['notch'] + 0.022)], (W, L), (T, H)
        R, (rw, rl), (rt, rh) = half(r); Lh, (lw, ll), (lt, lh) = half(r); out = [(0, 0)] + R + [(0, k['notch'])] + [(-p[0], *p[1:]) for p in Lh[::-1]]
        mains = [([(0, 0), (0.004, 0.3), (0, 0.6), (0, k['notch'] - 0.004)], 4.4)]
        for s, w, l, t, h in ((1, rw, rl, rt, rh), (-1, lw, ll, lt, lh)):
            mains += [([(0, 0.035 + 0.015 * (s > 0)), (s * w * 0.45, l * 0.42), (s * w * 0.80, l * 0.78), (s * w * 0.965, l * 0.975)], 2.3), ([(0, 0.34 + 0.02 * s), (s * t * 0.42, 0.34 + (h - 0.34) * 0.46), (s * t * 0.78, 0.34 + (h - 0.34) * 0.80), (s * t * 0.965, h * 0.985)], 2.2)]
        veined(f'tulip_{i}', out, mains, [(0, 0.02), (0.012 * (i - 1.5), -0.09), (0.045 * (i - 1.5), -0.20)], (0.40, 0.55, 0.20), (0.68, 0.76, 0.42), 20 + i, 405, spots=[7, 4, 3, 6][i], step=58, ang=(62, 44), first=0.05, net=(14, 70), width=2.6)
    # sweetgum: five pointed lobes with fine teeth
    for i in range(4):
        def half(q): return lobes(q, [(103 + q.uniform(-5, 5), 0.60 * q.uniform(.92, 1.08), 0.115, None), (52 + q.uniform(-3, 3), 0.86 * q.uniform(.95, 1.05), 0.165, (80, 0.265)), (0, 0.95 * (1 + 0.02 * (i - 1.5)), 0.185, (28, 0.375))], 0.10), None
        a1 = half(r)[0]; a2 = half(r)[0]; tip = lambda h: [p for p in h if len(p) > 2][1:]; out = a1 + [(-p[0], *p[1:]) for p in a2[::-1] if abs(p[0]) > 1e-6]; b = (0, 0.05)
        mains = [([b, (0, 0.4), (0, 0.75), (0, tip(a1)[-1][1] * 0.985)], 3.2)]
        for s, h in ((1, a1), (-1, a2)):
            for t, w in ((tip(h)[0], 2.2), (tip(h)[1], 2.8)): e = np.array([s * t[0], t[1]]); o = np.array(b); mains.append(([b, tuple(o + (e - o) * 0.4 + [0, 0.006]), tuple(o + (e - o) * 0.75 + [0, 0.006]), tuple(o + (e - o) * 0.98)], w))
        veined(f'gum_{i}', out, mains, [(0, 0.045), (0.015, -0.09), (0.035 * (i - 1.5), -0.22)], (0.36, 0.52, 0.18), (0.64, 0.72, 0.38), 40 + i, 350, wave=0.014, serr=(6.5, 2.4), spots=[4, 2, 5, 3][i], step=36, ang=(54, 42), first=0.08, net=(12, 50), width=2.1)
    for i in range(3):  # holly: leathery blade, five spines a side
        def half(q):
            o = []; n = 4
            for k in range(n):
                t = (k + 0.7) / (n + 0.2); w = 0.27 * np.sin(np.pi * min(t * 0.92 + 0.05, 1)) ** 0.7; o += [(w * (0.90 if k else 0.80) * q.uniform(.96, 1.04), t - 0.09), ((w + 0.058) * q.uniform(.95, 1.05), t + 0.02 * q.uniform(.5, 1.5), 1)]
            return o + [(0.05, 0.93)]
        out = [(0, 0)] + half(r) + [(0, 1.02, 1)] + [(-p[0], *p[1:]) for p in half(r)[::-1]]
        veined(f'holly_{i}', out, [([(0, 0), (0, 0.5), (0, 0.985)], 5.0)], [(0, 0.02), (0.004, -0.03), (0, -0.07)], (0.20, 0.33, 0.14), (0.42, 0.52, 0.24), 60 + i, 400, bend=0.07, wave=0.010, soft=0.62, spines=5, step=64, ang=(58, 46), first=0.08, net=(18, 60), width=2.0)

    # bracts and petals, sRGB-coded colours: base and blade; how many veins on each side, depth of the relief, mean colour (linear), a stain at the notch of the tip
    petal('dogwood_bract', [(0, 0), (0.09, 0.05), (0.27, 0.28), (0.41, 0.56), (0.425, 0.76), (0.33, 0.93), (0.19, 0.995), (0.085, 0.985), (0.03, 0.925), (0, 0.90)], (0.86, 0.89, 0.70), (0.955, 0.955, 0.925), 80, 5, 1.0, (0.795, 0.800, 0.690), stain=(0.47, 0.25, 0.21))
    petal('cherry_petal', [(0, 0), (0.12, 0.10), (0.31, 0.42), (0.345, 0.74), (0.20, 0.96), (0.075, 0.99), (0.02, 0.93), (0, 0.91)], (0.90, 0.58, 0.69), (0.985, 0.90, 0.925), 81, 4, 0.8, (0.892, 0.593, 0.674))
    petal('azalea_petal', [(0, 0), (0.13, 0.15), (0.29, 0.46), (0.30, 0.76), (0.16, 0.96), (0, 1.0)], (0.78, 0.17, 0.42), (0.90, 0.42, 0.62), 82, 3, 1.4, (0.659, 0.085, 0.247), wavy=0.022)
    petal('magnolia_petal', [(0, 0), (0.16, 0.12), (0.30, 0.45), (0.33, 0.74), (0.20, 0.95), (0, 1.0)], (0.90, 0.88, 0.74), (0.965, 0.95, 0.89), 83, 0, 0.6, (0.836, 0.802, 0.632))
    # crape myrtle: crumpled fan with a frilled edge on a thin claw
    for i in range(2):
        th = np.linspace(-1.25, 1.25, 160); rad = 0.55 + 0.05 * np.sin(th * 9 + i) + 0.035 * np.sin(th * 23 + i * 2) + 0.02 * np.sin(th * 41)
        fan = np.stack([np.sin(th) * rad * 0.85, 0.35 + np.cos(th) * rad], -1); poly = np.concatenate([[[-0.02, 0.0], [-0.02, 0.34]], fan, [[0.02, 0.34], [0.02, 0.0]]]); a = raster(to_px(poly, 430, base=S - 30))
        yy, xx = np.mgrid[0:S, 0:S]; t = np.arctan2(xx - S / 2, S - 30 - 0.35 * 430 - yy); far = np.clip(np.hypot(xx - S / 2, S - 30 - 0.35 * 430 - yy) / 240, 0, 1); fold = (np.sin(t * 9 + i) + 0.7 * np.sin(t * 23 + i * 2 + 2 * far)) * far  # folds run out from the claw into the frills
        c = noise(9, 90 + i) * 0.35 + noise(4, 92 + i) * 0.2 + fold * 0.45; rgb = np.array((0.86, 0.36, 0.56), np.float32)[None, None] * (1 + 0.13 * c)[..., None]; write(f'crape_petal_{i}', rgb, a, height_to_normal(cv2.GaussianBlur((c * 5).astype(np.float32), (0, 0), 2.0), 0.09))


def petal(name, half, base, tipc, seed, veins, depth, mean, stain=None, scale=430, wavy=0.0):
    """A petal: the veins leave the base together, follow the edge and meet again at the tip. mean = its colour as a whole, linear."""
    poly = spline(mirror(half), n=40)
    if wavy: k = np.linspace(0, 2 * np.pi, len(poly), endpoint=False); c = poly.mean(0); poly = c + (poly - c) * (1 + wavy * np.clip(poly[:, 1] * 2 - 0.5, 0, 1) * (np.sin(k * 9 + 1) + 0.6 * np.sin(k * 17)))[:, None]
    a = raster(to_px(poly, scale * Q, B / 2, B - 30 * Q), B, 2); on = a > 0.5; rows = np.where(on.any(1))[0]; yy, xx = np.mgrid[0:B, 0:B].astype(np.float32); left, right = np.argmax(on, 1).astype(np.float32), B - 1 - np.argmax(on[:, ::-1], 1).astype(np.float32)
    w = ndi.gaussian_filter1d(np.interp(np.arange(B), rows, (right - left)[rows] / 2), 9)[:, None]; v = np.clip((rows[-1] - yy) / (rows[-1] - rows[0]), 0, 1); u = (xx - B / 2) / np.maximum(w, 4); n = lambda s, k: noise(s * Q, seed * 10 + k, B); u = u + 0.025 * n(30, 1) * np.sin(np.pi * v); groove = np.zeros((B, B), np.float32)
    for k in range(-veins, veins + 1) if veins else (): groove = np.maximum(groove, np.exp(-((u - k / (veins + 0.7)) * np.maximum(w, 4) / (2.4 if k % 2 == 0 else 1.7)) ** 2) * (1.0 if k == 0 else 0.7 if k % 2 == 0 else 0.45))
    groove = groove * (1 - 0.6 * v); e = lambda x, p, q: np.clip((x - p) / (q - p), 0, 1) ** 2 * (3 - 2 * np.clip((x - p) / (q - p), 0, 1)); t = e(v, 0.02, 0.42)[..., None]; rgb = np.array(base, np.float32) * (1 - t) + np.array(tipc, np.float32) * t
    rgb = rgb * (1 - 0.075 * groove + 0.012 * n(24, 2) + 0.008 * n(3, 3))[..., None]
    if stain is not None:
        top = rows[0] + 0.05 * (rows[-1] - rows[0]); d = np.hypot((xx - B / 2) * 1.0, (yy - top) * 0.8) / (scale * Q) * (1 + 0.16 * n(9, 4)); halo = (1 - e(d, 0.05, 0.17))[..., None] * 0.42; core = (1 - e(d, 0.045, 0.088))[..., None] * 0.92; rgb = rgb * (1 - halo) + rgb * np.float32([0.90, 0.66, 0.60]) * halo; rgb = rgb * (1 - core) + np.float32(stain) * core
    dm = ndi.distance_transform_edt(on); h = depth * (-1.7 * cv2.GaussianBlur(groove, (0, 0), 3) + 7 * n(44, 5) + 1.0 * n(12, 6) + 9 * np.exp(-dm / 40)); nn = height_to_normal(cv2.GaussianBlur(h.astype(np.float32), (0, 0), 1.4), 0.125)
    down = lambda x: cv2.resize(x.astype(np.float32), (S, S), interpolation=cv2.INTER_AREA); al = down(a); nn = down(nn); rgb = down(np.clip(rgb, 0, 1) * a[..., None]) / np.maximum(al[..., None], 1e-3); c = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4); c = c * np.float32(mean) / c[al > 0.5].mean(0); rgb = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - 0.055)
    write(name, rgb, al, nn / np.linalg.norm(nn, axis=-1, keepdims=True))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); main()
