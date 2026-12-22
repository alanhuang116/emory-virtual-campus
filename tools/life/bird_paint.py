"""Paints the four tiles of a bird: body (unrolled plumage of the scan, cleaned), wing and tail from above, wing and tail from below. Linear albedo.
Every tile block is 256 x 256 px: body 256 x 128 on top, below it the wings 160 x 64 and the tails 96 x 64, upper side first, lower side 64 px further down."""
import os, sys, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bird_skin as K
from bird_species import SPECIES, st, C, mixc
SS = 5

class Canvas:
    """Feathers one over the other, supersampled; premultiplied nothing: later feathers simply cover."""
    def __init__(s, w, h, bg=(.1, .1, .1)): s.w, s.h = w * SS, h * SS; s.rgb = np.zeros((s.h, s.w, 3)) + np.array(bg); s.a = np.zeros((s.h, s.w)); s.hgt = np.zeros((s.h, s.w)); s.rng = np.random.default_rng(5); s.grain = cv2.GaussianBlur(s.rng.normal(0, 1, (s.h, s.w)), (0, 0), 1.2) * 3
    def feather(s, x, y, ang, L, W, col, tip=.22, bend=0.0, notch=0.0, shaft=.5, shade=.45, gloss=0.0):
        """Base (x, y) px of the tile, direction in degrees (0 = right, 90 = up), length, half width; col(t, u) -> rgb; notch narrows the outer part (fingers of large birds)."""
        x, y, L, W = x * SS, y * SS, L * SS, W * SS; a = np.radians(ang); d = np.array([np.cos(a), -np.sin(a)]); n = np.array([-d[1], d[0]]); r = 1.6 * W + 2; ex, ey = x + d[0] * L, y + d[1] * L; x0, x1, y0, y1 = int(max(0, min(x, ex) - r)), int(min(s.w, max(x, ex) + r)), int(max(0, min(y, ey) - r)), int(min(s.h, max(y, ey) + r))
        if x1 <= x0 or y1 <= y0: return
        X, Y = np.meshgrid(np.arange(x0, x1) + .5 - x, np.arange(y0, y1) + .5 - y); t = (X * d[0] + Y * d[1]) / L; q = X * n[0] + Y * n[1]; q = q - bend * W * t * t
        w = W * np.clip(st(-.02, .12, t) * .55 + .45, 0, 1) * (1 - notch * st(.42, .62, t)); k = np.clip((t - (1 - tip)) / tip, 0, 1); w = w * np.sqrt(np.clip(1 - k * k, 0, 1)); u = q / np.maximum(w, 1e-6); m = (np.abs(u) < 1) & (t > 0) & (t < 1); 
        if not m.any(): return
        c = np.asarray(col(t, u), float); c = np.broadcast_to(c, m.shape + (3,)) * (1 + .10 * (s.grain[y0:y1, x0:x1])[..., None]) * (1 - shade * np.exp(-np.maximum(1 + u, 0) * 3.2))[..., None]; c = c * (1 + shaft * np.exp(-(q / (SS * .55)) ** 2) * (1 - t))[..., None]; e = np.clip((1 - np.abs(u)) * w / SS * 2, 0, 1) * m
        R = s.rgb[y0:y1, x0:x1]; R[m] = R[m] * (1 - e[m])[:, None] + c[m] * e[m][:, None]; s.a[y0:y1, x0:x1] = np.maximum(s.a[y0:y1, x0:x1], e); H = s.hgt[y0:y1, x0:x1]; H[m] = (.6 * u + .15 * (1 - t) + .02 * s.grain[y0:y1, x0:x1])[m]
    def out(s):
        box = lambda q: q.reshape(s.h // SS, SS, s.w // SS, SS, -1).mean((1, 3)); a = box(s.a[..., None])[..., 0]; c = box(s.rgb * s.a[..., None]) / np.maximum(a, 1e-3)[..., None]; m = a > .05
        from scipy.ndimage import distance_transform_edt
        i = distance_transform_edt(~m, return_distances=False, return_indices=True); return c[tuple(i)], a

def wing(sp, below=False):
    """Spread left wing seen from above: shoulder at the left edge, tip at the right, leading edge at the top (160 x 64 px)."""
    c = Canvas(160, 64); P = sp['wing']; U = P['under'] if below else P; X = lambda x: 2 + x * 154; ylead = lambda x: 9 + 5 * (x - .35) ** 2 * 2.2 - 3 * np.exp(-((x - .47) / .10) ** 2) + 26 * max(0, x - .62) ** 1.7; T = P.get('trail', 1.0); np_, ns = P['primaries'], P['secondaries']; o = []
    for i in range(np_):    # outermost first
        f = 1 - i / (np_ - 1); ang = -88 + (P.get('open', 80)) * f ** .92; L = P['plen'](f) * 154; o.append(('p', f, X(.47 + .055 * f), ylead(.47 + .055 * f) + 6 - 2 * f, ang, L, P.get('pw', 5.4)))
    for i in range(ns): f = i / (ns - 1); o.append(('s', f, X(.45 - .40 * f), ylead(.45 - .4 * f) + 7, -88 - 6 * f, min((P['slen'] * (1 - .10 * f)) * 64 * T, 61.5 - .8 * f - ylead(.45 - .4 * f) - 7), P.get('sw', 5.6)))
    order = o if not below else o[::-1]
    for k, f, x, y, a, L, w in order: c.feather(x, y, a, L, w, U['p'](f) if k == 'p' else U['s'](f), tip=P.get('ptip', .2) if k == 'p' else .10, notch=(P.get('notch', 0) * st(.35, .6, f)) if k == 'p' else 0, shade=.45 if not below else .25)
    rows = [('g', .62, 7.2, 26), ('m', .40, 6.4, 22), ('l', .25, 5.5, 22), ('l', .13, 5, 24)]
    for name, reach, w, n in rows:
        for i in range(n):
            f = i / (n - 1); x = .02 + .60 * f if name != 'g' else .03 + .62 * f; hand = max(0, x - .47); y = ylead(x) + 1.5; L = (P['slen'] * 64 * T) * reach * (1 - 1.1 * hand); c.feather(X(x), y, -88 + 95 * hand ** .8 * (1.35 if hand else 0), max(4, L), w, U[name](1 - f), tip=.35, shade=.30 if not below else .15, shaft=.15)
    for i in range(3): c.feather(X(.485), ylead(.485) + 2, -52 + 16 * i, 154 * (.115 - .02 * i), 3.6, U.get('a', U['g'])(1), tip=.3)
    for i in range(46): x = i / 45 * .62; c.feather(X(x), ylead(x) - .6, -60 + 40 * max(0, x - .3), 7, 3.4, U['l'](1), tip=.5, shade=.1, shaft=0)
    return c.out()

def tail(sp, below=False):
    """Fanned tail, root at the left middle, tips to the right (96 x 64 px)."""
    c = Canvas(96, 64); T = sp['tail']; n = 12; fan = T['fan']; o = []
    for i in range(6): 
        for s in (-1, 1): o.append((i, s))
    order = o[::-1] if not below else o      # from above the middle pair lies on top
    for i, s in order: f = (i + .35) / 5.35; L = (T['len'](f)) * T.get('px', 90); c.feather(3, 32 + s * (.6 + 1.6 * f), s * fan * f, L, T.get('w', 6.2), (T['under'] if below else T['col'])(f), tip=T.get('tip', .10), bend=0, shade=.35 if not below else .2)
    for i in range(18): f = i / 17 * 2 - 1; c.feather(2, 32 + f * 4, f * fan * .8, 26 - 6 * abs(f), 5, T['cov'](below), tip=.4, shade=.2, shaft=.1)
    return c.out()

def folded(sp, im):
    """Closed wing painted over the unrolled body: primaries lowest, over them secondaries, then three rows of coverts, as they lie on a resting bird."""
    P = sp['wing']; W = 256; k = SS; c = Canvas(256, 128); c.rgb = cv2.resize(im.astype(np.float32), (c.w, c.h), interpolation=cv2.INTER_LINEAR).astype(float); t0, t1 = sp['band']; X0 = sp['rings'][6][5] / sp['end'] * W - 6; top, low = t0 * 128, t1 * 128; h = low - top; L = W - X0
    for i in range(8): f = i / 7; c.feather(X0 + .34 * L, low - .10 * h - f * .34 * h, 4 + 5 * f, L * (.70 - .012 * i), .085 * h, P['p'](.2 + .6 * f), tip=.10, shade=.5)
    for i in range(9): f = i / 8; c.feather(X0 + .26 * L, low - .16 * h - f * .72 * h, 3 - 3 * f, L * (.50 - .13 * abs(f - .35)), .115 * h, P['s'](f), tip=.10, shade=.5)
    for name, x, reach, w, n, tp in (('g', .15, .32, .10, 10, .22), ('m', .06, .24, .10, 9, .4), ('l', .0, .18, .11, 9, .5), ('l', -.05, .16, .12, 8, .5)):
        for i in range(n): f = i / (n - 1); c.feather(X0 + (x + .05 * np.sin(f * np.pi)) * L, low - .07 * h - f * .86 * h, 2 - 4 * f, L * reach, w * h, P[name](1 - f), tip=tp, shade=.35, shaft=.15)
    a = c.a.reshape(128, k, 256, k).mean((1, 3)); return mixc(im, c.rgb.reshape(128, k, 256, k, 3).mean((1, 3)), a)

def spot(sp, p):
    """Pixel of the body tile under a point (x, y, z) of the body, and the size of a pixel there in mm."""
    r = np.array(sp['rings'], float)[::-1]; z = r[:, 0]; yc, w, up, dn, s = (np.interp(p[2], z, r[:, k]) for k in range(1, 6)); ds = np.interp(p[2] + 2, z, r[:, 5]) - np.interp(p[2] - 2, z, r[:, 5]); R = np.hypot(p[0], p[1] - yc); return s / sp['end'] * 256, np.arctan2(p[0], p[1] - yc) / np.pi * 128, 4 / max(1e-6, abs(ds)) * sp['end'] / 256, np.pi * R / 128

def body(name, sp):
    """Unrolled scan, 256 px from the bill to `end` of the length, 128 px from back to belly, with everything taken out that a living bird does not show."""
    R, I, ok = K.unwrap(name, sp.get('side', 0)); s = np.linspace(0, sp['end'], 256, endpoint=False) * K.NS; t = np.linspace(0, 1, 128, endpoint=False) * K.NA; sh = sp.get('roll', 0) / 180 * K.NA; X, Y = np.meshgrid(s, t); Y = (Y + sh * np.sin(np.pi * Y / K.NA)); im = cv2.remap(I.transpose(1, 0, 2).astype(np.float32), X.astype(np.float32), Y.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(float)
    S, A = np.meshgrid(np.linspace(0, sp['end'], 256), np.linspace(0, 1, 128)); m = np.zeros(im.shape[:2], bool)
    for x0, x1, a0, a1 in sp.get('cut', []): m |= (S > x0) & (S < x1) & (A > a0) & (A < a1)
    if 'bad' in sp: m |= sp['bad'](im, S, A)
    if m.any(): g = (K.srgb(im) * 255).astype(np.uint8); m8 = cv2.dilate(m.astype(np.uint8), np.ones((3, 3))); g = cv2.inpaint(g, m8, 4, cv2.INPAINT_TELEA).astype(float) / 255; g = np.where(g < .04045, g / 12.92, ((g + .055) / 1.055) ** 2.4); n = cv2.GaussianBlur(np.random.default_rng(3).normal(0, 1, im.shape[:2]), (0, 0), 1.1) * 2; im = np.where(m[..., None], g * (1 + .10 * n[..., None]), im)
    if 'dye' in sp: im = sp['dye'](im, S, A)
    if sp.get('fold'): im = folded(sp, im)
    u, v, mu, mv = spot(sp, sp['eye']['p']); X, Y = np.meshgrid(np.arange(256) + .5, np.arange(128) + .5); dx, dy = (X - u) * mu, (Y - v) * mv; d = np.hypot(dx, dy); r = sp['eye']['r']; ring = sp['eye'].get('ring')
    im = mixc(im, im[(d > r * 1.5) & (d < r * 2.4)].mean(0) if not ring else np.array(ring[0]), st(r * (1.55 if not ring else 1.42), r * (1.25 if not ring else 1.22), d) * (1 if not ring else st(ring[1], ring[1] + .25, np.abs(dy) / (d + 1e-6)))); im = mixc(im, C(.012, .011, .011), st(r * 1.14, r * .98, d))
    return np.clip(im, .002, .95)

def block(name):
    sp = SPECIES[name]; b = body(name, sp); rgb = np.zeros((256, 256, 3)); a = np.ones((256, 256)); rgb[:128] = cv2.copyMakeBorder(cv2.resize(b.astype(np.float32), (256, 120), interpolation=cv2.INTER_AREA), 4, 4, 0, 0, cv2.BORDER_REPLICATE); a[128:] = 0
    for k, f, x, w in (('wing', wing, 0, 160), ('tail', tail, 160, 96)):
        for j, below in enumerate((False, True)): c, q = f(sp, below); y = 128 + 64 * j; rgb[y:y + 64, x:x + w] = c; a[y:y + 64, x:x + w] = q
    l = rgb @ (.3, .6, .1); h = np.log(l + .3 * b.mean()); gx, gy = np.gradient(cv2.GaussianBlur(h, (0, 0), .6)); n = np.dstack([-gy * .55, gx * .55, np.ones_like(h)]); n[118:138] = (0, 0, 1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return rgb.astype(np.float32), a.astype(np.float32), n.astype(np.float32)

if __name__ == '__main__':
    ims = []
    for n in sys.argv[2:]: rgb, a, _ = block(n); g = K.srgb(rgb) * a[..., None] + .5 * (1 - a[..., None]); g = cv2.resize((g * 255).astype(np.uint8)[:, :, ::-1], None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST); cv2.putText(g, n, (20, 30), 0, .8, (0, 255, 255), 2); ims.append(g)
    while len(ims) % 3: ims.append(np.zeros_like(ims[0]))
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(ims[i:i + 3]) for i in range(0, len(ims), 3)]))
