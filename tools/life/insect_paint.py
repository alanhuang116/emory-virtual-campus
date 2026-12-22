"""Paints the insects: of three butterflies the left pair of wings laid flat, seen from above and from below, their body and a honeybee from the side. Linear albedo.
Shapes and patterns are drawn by hand in millimetres after the usual descriptions of field guides: x outward from the body, y towards the head.
Eastern tiger swallowtail (the state butterfly of Georgia), gulf fritillary, cloudless sulphur; with another tint the last one serves as cabbage white."""
import os, sys, numpy as np, cv2
SS = 6
C = lambda *c: np.array(c, float)

def curve(p, closed=True, n=16):
    """Smooth line through the points (Catmull-Rom, chord length 0.5, so that it does not overshoot)."""
    p = np.array(p, float); q = np.vstack([p[-1], p, p[0], p[1]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); o = []
    for a, b, c, d in zip(q[:-3], q[1:-2], q[2:-1], q[3:]):
        t = np.cumsum([0] + [max(np.linalg.norm(v) ** .5, 1e-3) for v in (b - a, c - b, d - c)]); u = np.linspace(t[1], t[2], n, endpoint=False)[:, None]; l = lambda x, y, i, j: (t[j] - u) / (t[j] - t[i]) * x + (u - t[i]) / (t[j] - t[i]) * y
        A, B, D = l(a, b, 0, 1), l(b, c, 1, 2), l(c, d, 2, 3); AB = (t[2] - u) / (t[2] - t[0]) * A + (u - t[0]) / (t[2] - t[0]) * B; BD = (t[3] - u) / (t[3] - t[1]) * B + (u - t[1]) / (t[3] - t[1]) * D; o.append((t[2] - u) / (t[2] - t[1]) * AB + (u - t[1]) / (t[2] - t[1]) * BD)
    return np.vstack(o + ([] if closed else [p[-1:]]))

class Sheet:
    """A picture in millimetres; `top` is the y of its upper edge, x starts at −1."""
    def __init__(s, w, h, k, top): s.w, s.h, s.k, s.top = w, h, k * SS, top; s.rgb = np.zeros((h * SS, w * SS, 3)); s.a = np.zeros((h * SS, w * SS)); s.rng = np.random.default_rng(3); g = s.rng.normal(0, 1, s.a.shape); s.grain = cv2.GaussianBlur(g, (0, 0), 1.6) * 4
    def px(s, p): p = np.asarray(p, float); return np.stack([(p[..., 0] + 1) * s.k, (s.top - p[..., 1]) * s.k], -1)
    def mask(s, p, smooth=True): m = np.zeros(s.a.shape, np.uint8); cv2.fillPoly(m, [np.round(s.px(curve(p) if smooth else p) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); return m / 255.
    def far(s, p, smooth=True):
        """Millimetres to a line."""
        m = np.full(s.a.shape, 255, np.uint8); cv2.polylines(m, [np.round(s.px(curve(p, False) if smooth else p) * 16).astype(np.int32)], False, 0, 1, cv2.LINE_8, 4); return cv2.distanceTransform(m, cv2.DIST_L2, 5) / s.k
    def lay(s, c, m): m = np.clip(m, 0, 1)[..., None]; s.rgb = s.rgb * (1 - m) + np.asarray(c, float) * m
    def line(s, p, w, c, on=1.0, smooth=True, soft=.35): s.lay(c, np.clip((w / 2 - s.far(p, smooth)) / soft + .5, 0, 1) * on)
    def spot(s, x, y, rx, ry, c, ang=0, on=1.0, soft=.4):
        a = np.radians(ang); X, Y = np.meshgrid(np.arange(s.a.shape[1]) + .5, np.arange(s.a.shape[0]) + .5); X = X / s.k - 1 - x; Y = s.top - Y / s.k - y; u, v = X * np.cos(a) + Y * np.sin(a), Y * np.cos(a) - X * np.sin(a); d = np.sqrt((u / rx) ** 2 + (v / ry) ** 2); s.lay(c, np.clip((1 - d) * min(rx, ry) / soft + .5, 0, 1) * on)
    def out(s):
        box = lambda q: q.reshape(s.h, SS, s.w, SS, -1).mean((1, 3)); a = box(s.a[..., None])[..., 0]; c = box(np.clip(s.rgb, 0, 1) * s.a[..., None]) / np.maximum(a, 1e-3)[..., None]; m = a > .3
        from scipy.ndimage import distance_transform_edt
        i = distance_transform_edt(~m, return_distances=False, return_indices=True); return c[tuple(i)].astype(np.float32), a.astype(np.float32), None

def pair(s, fore, hind, base, shade):
    """Hind wing first, the fore wing lies on it with a little shadow; scales make the colour grainy."""
    f, h = s.mask(fore), s.mask(hind); s.a = np.maximum(f, h); s.rgb[:] = base[1]; s.lay(base[0], f); X = np.arange(s.a.shape[1])[None] / s.k; s.rgb = s.rgb * (1 + .05 * s.grain[..., None]); return f, h
def finish(s, f, h, shade=.35):
    edge = np.clip(cv2.GaussianBlur(f, (0, 0), 1.0 * s.k) * 1.6, 0, 1) * h * (1 - f); s.rgb = s.rgb * (1 - shade * edge)[..., None]

def swallowtail(below):
    k = 1.9; s = Sheet(104, 160, k, 30); K = C(.012, .010, .009) if not below else C(.045, .036, .028); Y = C(.80, .52, .045) if not below else C(.74, .57, .17)
    fore = [(0, 5), (7, 11), (18, 19), (32, 26), (45, 29.5), (52.5, 28), (52, 23), (48, 14), (44, 5), (40.5, -3), (33, -6), (18, -6), (3, -3)]
    hind = [(0, 3), (14, 2), (28, -2), (36.5, -6), (39.5, -13), (38, -21), (35.5, -26), (31.5, -32), (28.6, -37), (28.2, -43), (27.4, -50), (24.2, -52.5), (22.2, -49), (22.4, -41), (20, -37.5), (14, -36), (8, -32), (4, -24), (1, -10)]
    f, h = pair(s, fore, hind, (Y, Y * C(1.0, .97, .85)), .3); rim = [(53, 29), (52, 23), (48, 14), (44, 5), (40.5, -3)]; hrim = [(36.5, -6), (39.5, -13), (38, -21), (35.5, -26), (31.5, -32), (28.6, -37), (21, -38), (14, -36), (8, -32)]
    for q in [(50, 25), (49, 21), (47, 16), (45, 11), (43.5, 6), (41.5, 1)]: s.line([(20, 12), ((20 + q[0]) / 2, (12 + q[1]) / 2 + 2), q], .55, K, f * (.55 if not below else .8), soft=.4)
    for q in [(38, -9), (38, -17), (35, -25), (30, -32), (24, -36), (16, -34)]: s.line([(9, -7), ((9 + q[0]) / 2 + 1.5, (-7 + q[1]) / 2), q], .5, K, h * (1 - f) * (.45 if not below else .75), soft=.4)
    band = np.clip((7.2 - s.far(rim)) / 1.0 + .5, 0, 1) * f; s.lay(K, band)
    for i in range(8): t = i / 7; x, y = np.interp(t, [0, .25, .5, .75, 1], [49.8, 48.2, 45, 41.4, 38]), np.interp(t, [0, .25, .5, .75, 1], [25, 19, 11.2, 3.5, -2.8]); s.spot(x, y, 1.15 if i else .8, 2.0 if i else 1.2, Y * 1.05, 22, f)
    band = np.clip((9.5 - s.far(hrim)) / 1.6 + .5, 0, 1) * h * (1 - f); s.lay(K, band)
    blue = np.clip(1 - np.abs(s.far(hrim) - 6.4) / 2.0, 0, 1) * h * (1 - f) * np.clip(.62 + .5 * s.grain, 0, 1); s.lay(C(.06, .15, .42), blue * (.75 if not below else .95))
    for x, y, a in ((36.6, -10.5, -80), (37.6, -16.5, -95), (35.4, -23, -115), (31, -29.6, -130), (17, -34.6, 160), (11.2, -31.6, 145)): s.spot(x, y, 2.3, 1.0, Y * 1.05, a, h * (1 - f))
    s.spot(33, -7.6, 2.0, 1.2, C(.75, .20, .03), -40, h * (1 - f)); s.spot(8.4, -27.6, 2.2, 1.5, C(.75, .18, .03), 130, h * (1 - f)); s.line([(29.5, -36), (26, -44), (25.4, -51)], 5.2, K, h); s.line([(2.5, 4), (4, -12), (8.5, -26)], 3.4 if not below else 2.4, K)
    s.line([(0, 5.3), (7, 11.3), (18, 19.3), (32, 26.3), (45, 29.8), (53, 28.3)], 2.0, K, f)
    for a, w0, w1 in (([(11, 15), (12.5, 6), (11, -4), (9, -16), (8.6, -26)], 3.6, 0), ([(21.5, 21), (23, 13), (22.5, 5)], 3.8, 0), ([(29.5, 26), (31, 19.5), (30.4, 14)], 3.8, 0), ([(37, 28), (38.6, 23), (38, 18.6)], 2.7, 0)):
        p = curve(a, False); n = len(p)
        for i in range(0, n - 1): t = i / (n - 1); r = (w0 * (1 - .78 * t)) * (.62 if below else 1); s.line(p[i:i + 2], r, K, 1.0 if len(a) > 3 else f, smooth=False)
    finish(s, f, h, .3); return s.out()

def fritillary(below):
    k = 2.2; s = Sheet(92, 104, k, 18.5); K = C(.020, .013, .010); O = C(.76, .165, .012); fore = [(0, 3), (6, 8), (15, 13), (27, 16.8), (36, 17.6), (39.6, 15), (38.4, 9.5), (34, 2), (30, -5), (25, -7.5), (12, -6.5), (2, -2)]; hind = [(0, 2), (12, 0), (23, -4), (28.5, -10), (28, -17), (24, -23), (18, -27), (11, -27.5), (5, -23), (1.5, -11)]
    f, h = pair(s, fore, hind, (O, O * C(.98, 1.05, 1)), .3) if not below else pair(s, fore, hind, (C(.62, .17, .055), C(.26, .125, .055)), .3); rim = [(39.6, 15), (38.4, 9.5), (34, 2), (30, -5)]; hrim = [(26.5, -7), (28.5, -11), (28, -17), (24, -23), (18, -27), (11, -27.5)]
    if below:
        s.lay(C(.27, .14, .065), np.clip((9 - s.far(rim)) / 5, 0, 1) * f); S = C(.80, .80, .76)
        for x, y, rx, ry, a in ((7, -5, 3.2, 1.3, -30), (13, -4.5, 3.4, 1.3, -20), (9, -11, 3.4, 1.4, -55), (15, -10, 3.6, 1.5, -40), (21, -8.6, 3.2, 1.3, -30), (12, -18, 3.6, 1.5, -70), (17.5, -16, 3.6, 1.5, -55), (23, -14, 3.0, 1.3, -40), (13, -24, 2.6, 1.2, -85), (18.5, -22.4, 2.7, 1.2, -65), (23.4, -19, 2.4, 1.1, -45), (6.5, -18, 2.4, 1.1, -75)): s.spot(x, y, rx + .5, ry + .5, C(.10, .05, .025), a, h * (1 - f) * .8); s.spot(x, y, rx, ry, S, a, h * (1 - f))
        for x, y, rx, ry, a in ((31, 12.5, 2.2, .9, -20), (34, 8, 2.0, .9, -30), (18, 9.5, 2.0, 1.2, 20)): s.spot(x, y, rx, ry, S, a, f)
        for x, y in ((14, 6.5), (20, 5), (25, 2), (26, 8.5)): s.spot(x, y, 1.2, 1.1, K, 0, f * .9)
    else:
        for q in [(39, 14), (38, 10), (36, 6.5), (34.2, 2.6), (32, -1), (30, -5)]: s.line([(21, 8.5), ((21 + q[0]) / 2, (8.5 + q[1]) / 2 + .8), q], .62, K, f * .9 * np.clip((13 - s.far(rim)) / 6, 0, 1), soft=.35); s.spot(q[0] - 1.6, q[1] - .4, 1.5, .9, K, 25, f)
        s.line([(39.6, 15.2), (38.4, 9.5), (34, 2), (30, -5)], 1.1, K, f)
        for x, y, r in ((12.5, 9.2, 1.75), (17.5, 9.8, 1.85), (19.8, 7.0, 1.6)): s.spot(x, y, r * 1.15, r, K, 25, f); s.spot(x, y, r * .55, r * .5, C(.85, .83, .78), 25, f)
        for x, y in ((27.5, 11.4), (30.5, 8), (24, 3.2), (26.5, -1), (17.5, -1.5)): s.spot(x, y, 1.25, 1.1, K, 0, f)
        s.lay(K, np.clip((3.6 - s.far(hrim)) / .6 + .5, 0, 1) * h * (1 - f))
        for x, y in ((26.6, -9.6), (26.6, -14.4), (24.6, -18.8), (21, -22.8), (16.4, -25.4), (11.6, -25.6)): s.spot(x, y, 1.45, 1.3, O, 0, h * (1 - f))
        for x, y in ((18, -9), (13, -13), (19.5, -14.6)): s.spot(x, y, 1.0, 1.0, K, 0, h * (1 - f))
        s.lay(C(.36, .085, .012), np.clip((9 - np.arange(s.a.shape[1])[None] / s.k) / 9, 0, 1) * .6)
    s.line([(0, 3.2), (6, 8.2), (15, 13.2), (27, 17), (36, 17.8)], .9, K, f * .8); finish(s, f, h, .3); return s.out()

def sulphur(below):
    """White, to be tinted."""
    k = 2.2; s = Sheet(80, 96, k, 17); W = C(.95, .95, .95); fore = [(0, 3), (6, 9), (15, 14), (26, 16.2), (32, 15.2), (33.4, 11), (32, 4), (29.5, -3), (25, -7), (13, -6.5), (2, -2)]; hind = [(0, 2), (12, 0), (21, -3), (26, -8), (26.6, -15), (23, -21.5), (16.5, -25), (10, -25), (4.5, -20.5), (1.5, -10)]; f, h = pair(s, fore, hind, (W, W * .97), .3); D = C(.55, .45, .40)
    for q in [(32.5, 14), (33, 9), (31.4, 3), (29, -3), (24, -6.5)]: s.line([(14, 7), ((14 + q[0]) / 2, (7 + q[1]) / 2 + .8), q], .4, D, f * .30, soft=.5)
    for q in [(24, -6), (26, -13), (23, -21), (16, -24.6), (9, -24)]: s.line([(6, -5), ((6 + q[0]) / 2 + 1, (-5 + q[1]) / 2), q], .4, D, h * (1 - f) * .30, soft=.5)
    s.lay(W * .80, np.clip((10 - np.arange(s.a.shape[1])[None] / s.k) / 10, 0, 1) * .5)
    if below:
        for x, y in ((17, 6.8), (25, 7), (27, 2), (14, -9), (17.5, -11.5), (20, -16), (12, -18)): s.spot(x, y, .9, .8, C(.55, .30, .26), 0, .8)
        s.lay(W * C(1, .97, .9), (np.clip(.5 + .5 * s.grain, 0, 1) * .3))
    else: s.line([(33, 14.5), (33.4, 11), (32, 4), (29.5, -3)], .7, D, f * .6)
    s.line([(0, 3.2), (6, 9.2), (15, 14.2), (26, 16.4), (32, 15.4)], .8, D, f * .5); finish(s, f, h, .16); return s.out()

def body(w=72, h=20):
    """Body of a butterfly from the side, head to the right; the root of the wings is in the middle of the upper edge of the thorax."""
    s = Sheet(w, h, 2.2, 4.5); D = C(.030, .023, .018); s.a = np.maximum(s.mask([(1, .4), (8, 1.4), (14, 1.2), (15, -.6), (8, -1.0)]), np.maximum(s.mask([(13.4, 1.4), (17, 2.6), (20.6, 1.8), (21, -.6), (17.5, -1.6), (13.8, -.8)]), s.mask([(20.2, 1.4), (22, 1.7), (23.2, .5), (22, -.8), (20.4, -.5)]))); s.rgb[:] = D; s.rgb *= (1 + .35 * s.grain[..., None]); s.lay(C(.30, .22, .10), np.clip((1.0 - s.far([(2, -.4), (9, -.6), (16, -.9)])) / .5, 0, 1) * .7)
    for p in ([(22.6, 1.3), (26, 3), (29.6, 3.9)],): m = np.clip((.28 - s.far(p)) / .25 + .5, 0, 1); s.a = np.maximum(s.a, m); s.spot(29.6, 3.8, .8, .45, D, 10); s.a = np.maximum(s.a, np.clip((.55 - s.far([(28.9, 3.75), (30, 3.95)])) / .25 + .5, 0, 1))
    for x in (16, 17.6, 19): p = [(x, -1), (x + 1.4, -2.6), (x + .6, -4.2)]; s.a = np.maximum(s.a, np.clip((.22 - s.far(p, False)) / .25 + .5, 0, 1) * .9)
    return s.out()

def bee(w=64, h=48):
    """Honeybee in flight from the side, head to the right; the wings are a blur."""
    s = Sheet(w, h, 3.6, 8.0); A, B, F = C(.42, .185, .045), C(.030, .020, .013), C(.22, .135, .065); ab = s.mask([(.8, -.6), (3.4, 1.5), (7, 1.5), (8.4, .2), (7.4, -1.8), (3.8, -2.2)]); th = s.mask([(7.6, .4), (8.6, 2.0), (10.8, 2.0), (11.6, .2), (10.4, -1.5), (8.4, -1.3)]); hd = s.mask([(11.2, .9), (12.6, 1.2), (13.4, -.2), (12.7, -1.7), (11.5, -1.2)]); s.rgb[:] = A
    for x in (1.0, 2.9, 4.9, 6.7): s.line([(x - .35, 2), (x + .25, -.2), (x - .35, -2.6)], .95, B, .95, soft=.3)
    s.lay(F * (1 + .5 * s.grain[..., None] * .5), th); s.lay(B, hd); s.lay(F, np.clip(s.mask([(11, 1), (12, 1.3), (12.2, .2), (11.3, 0)]), 0, 1)); s.a = np.maximum(np.maximum(ab, th), hd); fuzz = np.clip(cv2.GaussianBlur(th, (0, 0), .45 * s.k) * 1.5 - .15, 0, 1) * np.clip(.45 + .55 * s.grain, 0, 1); s.lay(F * 1.25, fuzz * (1 - ab) * (1 - th)); s.a = np.maximum(s.a, fuzz)
    for x in (8.6, 9.8): p = [(x, -1.2), (x - .6, -2.6), (x - 2.2, -3.6)]; m = np.clip((.2 - s.far(p)) / .2 + .5, 0, 1) * .9; s.lay(B, m); s.a = np.maximum(s.a, m)
    wing = cv2.GaussianBlur(np.maximum(s.mask([(9.4, 1.6), (12, 5.6), (10.6, 7.4), (6.6, 6.8), (4.6, 4.6), (7.6, 2.2)]) * .30, s.mask([(9, 1.8), (9.4, 6.6), (6.4, 6.6), (4.0, 3.2), (6.4, 1.9)]) * .34), (0, 0), .35 * s.k); s.lay(C(.50, .47, .42), wing * 3 * (1 - np.clip(s.a, 0, 1))); s.a = np.maximum(s.a, wing); return s.out()

KINDS = dict(swallowtail=(swallowtail, 1.9, 30), fritillary=(fritillary, 2.2, 18.5), sulphur=(sulphur, 2.2, 17))
def build(at, pack, x=1040, y=436):
    """Tiles into the atlas; per kind: tile (px), its width in metres, and how far in front of the wing root (y = 1 mm) its upper edge is, as a share of the width."""
    o = {}; f0 = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../.cache/life/build/insects.npz'); os.makedirs(os.path.dirname(f0), exist_ok=True)
    if not os.path.exists(f0) or os.path.getmtime(f0) < os.path.getmtime(__file__):   # painted once, until this file changes
        d = {}
        for n, f in [(n + s, lambda f=f, b=b: f(b)) for n, (f, _, _) in KINDS.items() for s, b in (('', False), ('_low', True))] + [('moth_body', body), ('bee', bee)]: d[n], d[n + '.a'] = f()[:2]
        np.savez_compressed(f0, **d)
    z = np.load(f0); pic = lambda n: (z[n], z[n + '.a'])
    for n, (_, k, top) in KINDS.items():
        a, b = pic(n), pic(n + '_low'); h, w = a[1].shape; at.put(n, x, y, *a); at.put(n + '_low', x + w + 8, y, *b); o[n] = [x, y, w, h, round(w / k * .001, 5), round((top - 1) / (w / k), 4)]; x += 2 * w + 16
        if x > 1400: x = 1040; y += 168
    for n, k, root in (('moth_body', 2.2, 17), ('bee', 3.6, 7)): a = pic(n); h, w = a[1].shape; at.put(n, x, y, *a); o[n] = [x, y, w, h, round(w / k * .001, 5), round((root + 1) / (w / k), 4)]; x += w + 8   # last: where along the picture the root of the wings (or the middle) is
    pack.meta['insects'] = o; print('insects', o)

if __name__ == '__main__':   # a sheet to look at
    out = []; bg = C(.10, .16, .05)
    for n, (f, k, top) in KINDS.items(): out += [f(False), f(True)]
    out += [body(), bee()]; H = max(o[1].shape[0] for o in out); W = sum(o[1].shape[1] + 8 for o in out); im = np.zeros((H, W, 3)) + bg; x = 0
    for c, a, _ in out: h, w = a.shape; im[:h, x:x + w] = im[:h, x:x + w] * (1 - a[..., None]) + c * a[..., None]; x += w + 8
    im = np.where(im <= .0031308, im * 12.92, 1.055 * np.clip(im, 1e-9, 1) ** (1 / 2.4) - .055); cv2.imwrite(sys.argv[1], cv2.resize((np.clip(im, 0, 1) * 255).astype(np.uint8)[..., ::-1], None, fx=2.4, fy=2.4, interpolation=cv2.INTER_CUBIC))
