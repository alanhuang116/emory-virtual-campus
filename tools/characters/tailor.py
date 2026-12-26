"""New clothes out of old ones (.cache/work/characters/wardrobe/<name>/), for the weather and for sport.

  python -I -X utf8 tailor.py [name …] [--jobs N] [--sheet]

The library has nobody in a down jacket, in a plain football shirt or in leggings.  What it has are well-made garments: a paramedic's parka, a striped shirt with
advertisements, slim jeans, gym shoes.  clothes.json says which of them to take and what to do with them; the result is a body like any other (mesh, colour, relief, gloss), only that
it also says for every texel whether it is skin and whether it takes a dye, so that build_people.py can put any head on it.

  top, legs, feet   {"body": avatar, "skin", "clean": as in cast.json, "drop": pieces to leave out, "do": […]}   legs and feet from somebody else are sewn to the hem and to the ankle
  free              the trousers are not sewn to the hem but go on this many metres above it: for jackets that end below the hips
  do                what happens to the cloth, one after the other; `on` is a slot (top, bottom, shoes, hands), or rectangles of the map:
    plain   one cloth without patterns, stripes and lettering: what does not look like the cloth in `like` is painted like it, folds included
    cloth   another material: `hex`, `flat` (0 … 1: how much of the old seams and pockets goes), `fold` (how much the folds show in the colour), `rough`
    quilt   seams every `step` metres round the body and the sleeves, the down between them bulges; `puff`: metres outwards
    shell   thin coated cloth, as of a rain jacket: sharp little creases, a slight gloss
    cover   sleeves, tights, socks or gloves on bare skin: `limb`, `from` and `to` along it (0 shoulder or hip, 1 elbow or knee, 2 wrist or ankle, 3 finger tips), `hex`
    gloss, fixed (keeps its colour, whatever the dye), dye (takes it), puff
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from PIL import Image
from common import *

S = 2048
SLOTS = {'none': 0, 'top': 1, 'bottom': 2, 'shoes': 3}
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
smooth = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
Y709 = np.array([0.2126, 0.7152, 0.0722], np.float32)


class Cloth:
    """Triangles corner by corner (pos, nrm, uv with the first row on top, W over the 81 bones), the slot of each, and the maps: color, normal, specular, skin (0 … 1), dye (0 never, 1 always, 0.5: as its colour says)."""
    def __init__(self, **k): self.__dict__.update(k); self.cache = {}
    def on(self): return self.field('on', lambda: B.raster(self.uv * S).astype(bool))
    def field(self, name, make):
        if name not in self.cache: self.cache[name] = make()
        return self.cache[name]
    def moved(self): self.cache.clear()
    def at(self): return self.field('pos', lambda: B.raster_attr(self.uv, self.pos, S))
    def metres(self):
        """Size of a texel on the body, to the right and downwards."""
        def make():
            a, b = (self.uv[:, 1] - self.uv[:, 0]) * S, (self.uv[:, 2] - self.uv[:, 0]) * S; p, q = self.pos[:, 1] - self.pos[:, 0], self.pos[:, 2] - self.pos[:, 0]; d = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]; d = np.where(np.abs(d) < 1e-6, 1e-6, d)
            x = np.linalg.norm((p * b[:, 1:2] - q * a[:, 1:2]) / d[:, None], axis=1); y = np.linalg.norm((q * a[:, 0:1] - p * b[:, 0:1]) / d[:, None], axis=1); v = np.clip(np.stack([x, y], 1), 2e-4, 6e-3); im = B.raster_attr(self.uv, np.repeat(v[:, None], 3, 1), S); return np.where(im > 0, im, 1e-3)
        return self.field('metres', make)
    def share(self, *bones):
        """How much these bones carry each texel."""
        k = [i for i, b in enumerate(self.bones) if any(b.replace('Bip01 ', '').startswith(x) for x in bones)]; return self.field('W' + '|'.join(bones), lambda: B.raster_attr(self.uv, self.W[..., k].sum(-1)[..., None], S)[..., 0])
    def pieces(self):
        """The piece of the map each triangle belongs to, and the middle of every piece's box."""
        def make(): k = np.unique(np.round(self.uv.reshape(-1, 2) * 8192).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1, 3); l = islands(self.uv, k); return l, np.array([(lambda c: 0.5 * (c.min(0) + c.max(0)))(self.uv[l == i].reshape(-1, 2)) for i in range(l.max() + 1)])
        return self.field('pieces', make)
    def region(self, on):
        if on is None: return self.on()
        if isinstance(on, str): return self.field('slot ' + on, lambda: B.raster(self.uv[self.slot == SLOTS['none' if on == 'hands' else on]] * S).astype(bool)) if (self.slot == SLOTS['none' if on == 'hands' else on]).any() else np.zeros((S, S), bool)
        m = np.zeros((S, S), bool); part = self.on(); whole = False
        for r in on:
            if r == 'piece': whole = True; continue   # ["piece", rectangle, …]: all of every piece whose middle lies in there
            if isinstance(r, str): part = self.region(r); continue   # ["top", rectangle, …]: only the top in there
            if whole: l, c = self.pieces(); k = np.isin(l, np.nonzero((c[:, 0] >= r[0]) & (c[:, 0] <= r[2]) & (c[:, 1] >= r[1]) & (c[:, 1] <= r[3]))[0]); m |= B.raster(self.uv[k] * S).astype(bool) if k.any() else False; continue
            x0, y0, x1, y1 = B.px_rect(r); m[y0:y1, x0:x1] = True
        return m & part
    def joint(self, b): return self.bind[self.bones.index('Bip01 ' + b)][:3, 3]


def grown(m, r): return cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))).astype(bool)
def shrunk(m, r): return cv2.erode(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)), borderValue=0).astype(bool)


def mean_of(im, w, sg):
    """Average of the texels that count, at every place."""
    k = 1
    while sg / k > 6: k *= 2
    n = S // k; a = cv2.resize(im * w[..., None] if im.ndim == 3 else im * w, (n, n), interpolation=cv2.INTER_AREA); b = cv2.resize(w, (n, n), interpolation=cv2.INTER_AREA); a, b = cv2.GaussianBlur(a, (0, 0), sg / k), cv2.GaussianBlur(b, (0, 0), sg / k)
    return cv2.resize(a, (S, S), interpolation=cv2.INTER_LINEAR), cv2.resize(b, (S, S), interpolation=cv2.INTER_LINEAR)


def around(im, valid, scales=(10, 40, 160)):
    """The valid texels spread smoothly over the others: near ones where there are any, else those farther away."""
    w = valid.astype(np.float32); num = den = 0; g = 1.0
    for sg in scales: a, b = mean_of(im.astype(np.float32), w, sg); num = num + (a if im.ndim == 2 else a) * g; den = den + b * g; g *= 0.02
    tot = im[valid].mean(0); e = 1e-7; return (num + e * tot) / ((den if im.ndim == 2 else den[..., None]) + e)


def relief(c):
    """What the normal map says about folds: tilt to the right and down, and how deep in a fold a texel lies, at three widths."""
    def make():
        n = c.normal.astype(np.float32) / 127.5 - 1; on = shrunk(c.on(), 2); nz = np.maximum(n[..., 2], 0.35); p, q = -n[..., 0] / nz * on, n[..., 1] / nz * on; f = np.fft.rfft2(np.stack([p, q])); u = np.fft.rfftfreq(S)[None] * 2 * np.pi; v = np.fft.fftfreq(S)[:, None] * 2 * np.pi; d = u * u + v * v; d[0, 0] = 1
        h = np.fft.irfft2((-1j * u * f[0] - 1j * v * f[1]) / d, (S, S)).astype(np.float32); w = c.on().astype(np.float32); out = [p, q]
        for sg in (5, 14, 40): a, b = mean_of(h, w, sg); out.append((h - a / np.maximum(b, 1e-3)) / sg)
        return np.stack(out, -1)
    return c.field('relief', make)


def grain(res, valid, need, seed=3):
    """Fine irregularities of the cloth, for places that have none: copied from the nearest places that have."""
    out = np.where(valid, res, 0).astype(np.float32); left = need & ~valid; rng = np.random.default_rng(seed)
    for _ in range(60):
        if not left.any(): break
        dx, dy = rng.integers(-420, 421, 2); r, v = np.roll(res, (dy, dx), (0, 1)), np.roll(valid, (dy, dx), (0, 1)); k = left & v; out[k] = r[k]; left &= ~k
    return out


def plain(c, on='top', like=None, tolL=30, tolC=12, keep=(), trim=(), wide=4, patch=(), smudge=6):
    """Everything in the region becomes the cloth found in `like`.  How that cloth lightens and darkens with its folds is read off where it is, and applied where the pattern was."""
    reg = c.region(on) & ~(c.skin > 0.4); L = B.lab(cv2.GaussianBlur(c.color, (0, 0), 1.2))
    if keep: reg &= ~c.region(keep)
    for r in trim:   # dark parts of the same garment keep their colour
        q = c.region([r]) & (L[..., 0] < 30) & (np.hypot(L[..., 1], L[..., 2]) < 12); t = grown(shrunk(shrunk(grown(q, 5), 5), 4), 4) & c.region([r]); reg &= ~t; c.dye = np.where(t, 0, c.dye).astype(np.float32); inner = shrunk(q, 2) & t; fringe = t & ~inner
        if inner.any(): c.color = np.where(fringe[..., None], np.clip(around(c.color.astype(np.float32), inner, (3, 10, 40)) + 0.5, 0, 255), c.color).astype(np.uint8)
    lin = srgb2lin(c.color / 255.).astype(np.float32); x0, y0, x1, y1 = B.px_rect(like); ref = np.median(L[y0:y1, x0:x1][c.on()[y0:y1, x0:x1]], 0); d = L - ref
    e = np.sqrt((d[..., 0] / tolL) ** 2 + (d[..., 1] / tolC) ** 2 + (d[..., 2] / tolC) ** 2); good = reg & (e < 1); good = shrunk(good, wide) if wide else good; bad = reg & ~good
    base = around(lin, good); Y, Yb = lin @ Y709, base @ Y709; r = np.log(np.maximum(Y, 1e-4) / np.maximum(Yb, 1e-4)); F = relief(c); i = np.nonzero(good.ravel())[0]; i = i[np.random.default_rng(1).integers(0, len(i), 60000)]
    X = np.concatenate([F, np.abs(F[..., :1]), np.abs(F[..., 1:2])], -1).reshape(-1, 7); A = np.column_stack([X[i], np.ones(len(i))]); y = np.clip(r.ravel()[i], -1, 0.8); w = np.linalg.solve(A.T @ A + np.eye(8) * 5, A.T @ y); fit = np.clip((X @ w[:7] + w[7]).reshape(S, S), -0.9, 0.5)
    soft = cv2.GaussianBlur(fit, (0, 0), 0.8); hi = np.clip(r - cv2.GaussianBlur(np.where(good, r, 0), (0, 0), 4) / np.maximum(cv2.GaussianBlur(good.astype(np.float32), (0, 0), 4), 0.05), -0.25, 0.25); g = grain(hi, shrunk(good, 3), bad)
    new = base * np.exp(soft + g)[..., None]; k = (cv2.GaussianBlur((grown(bad, 1) & reg).astype(np.float32), (0, 0), 1.4) / np.maximum(cv2.GaussianBlur(reg.astype(np.float32), (0, 0), 1.4), 0.05) * reg)[..., None]; lin = lin * (1 - k) + new * k
    lin = np.where(reg[..., None], (lin @ Y709)[..., None], lin)   # grey: the dye asks for the brightness only, and at its edge the old colour would shine through
    c.color = np.clip(lin2srgb(np.clip(lin, 0, 1)) * 255 + 0.5, 0, 255).astype(np.uint8)
    calm(c, bad, patch, smudge); sp = around(c.specular.astype(np.float32), good); c.specular = np.clip(c.specular * (1 - k) + sp * k + 0.5, 0, 255).astype(np.uint8)
    c.dye = np.where(reg, 1.0, c.dye).astype(np.float32); c.moved(); print(f'   plain: {bad.sum() / max(reg.sum(), 1):.0%} of the cloth painted anew, r2 of the folds {1 - ((A @ w - y) ** 2).sum() / ((y - y.mean()) ** 2).sum():.2f}')


def calm(c, bad, patch=(), wide=6):
    """Sewn-on bands and badges stand out in the relief as thin lines: what lies on both sides is drawn together over them."""
    edge = grown(bad, wide // 2) & ~shrunk(bad, wide // 2); n = c.normal.astype(np.float32)
    if edge.any():
        ok = c.on() & ~edge; f = around(n, ok, (3, 8, 30)); k = cv2.GaussianBlur(edge.astype(np.float32), (0, 0), 1.2)[..., None]; n = n * (1 - k) + f * k
    for r in patch:
        m = c.region([r]); ok = c.on() & ~grown(m, 3) ; f = around(n, ok, (6, 20, 60)); k = cv2.GaussianBlur(grown(m, 2).astype(np.float32), (0, 0), 2.5)[..., None]; n = n * (1 - k) + f * k
    n = n / 127.5 - 1; n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-6; c.normal = np.clip(n * 127.5 + 127.5 + 0.5, 0, 255).astype(np.uint8)


def folds(c, amount):
    """Light and shade of folds in the colour of a cloth: only what the depth of a fold does, the sun comes later."""
    F = relief(c); return np.exp(np.clip(amount * (0.55 * F[..., 2] + 1.0 * F[..., 3] + 1.3 * F[..., 4]), -0.55, 0.3))


def cloth(c, on='bottom', hex='#8b8d92', flat=0.5, fold=1.0, rough=0.8, sigma=9, noise=0.03, dye=1.0, keep=(), relax=1.0, patch=(), bare=False):
    """Another material: the shape and the folds stay, seams, pockets and the old weave go."""
    reg = c.region(on)
    if bare: c.skin = np.where(grown(reg, 3), 0, c.skin).astype(np.float32)   # a jumper in the neckline
    else: reg = reg & ~(c.skin > 0.4)
    if keep: reg &= ~c.region(keep)
    if patch: calm(c, np.zeros_like(reg), patch); c.moved()
    n = c.normal.astype(np.float32) / 127.5 - 1; low = around(n, c.on() & reg, (sigma, 3 * sigma)); m = cv2.GaussianBlur(reg.astype(np.float32), (0, 0), 1.5)[..., None] * c.region(on)[..., None]; a = m * flat; n = n * (1 - a) + low * a; n[..., :2] *= 1 - m * (1 - relax); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-6
    c.normal = np.clip(n * 127.5 + 127.5 + 0.5, 0, 255).astype(np.uint8); c.moved(); g = np.random.default_rng(7).normal(0, 1, (S, S)).astype(np.float32); g = cv2.GaussianBlur(g, (0, 0), 0.9) * 1.8
    col = srgb2lin(rgb(hex) / 255.)[None, None] * (folds(c, fold) * np.exp(noise * g))[..., None]; k = np.clip(m, 0, 1); lin = srgb2lin(c.color / 255.) * (1 - k) + col * k; c.color = np.clip(lin2srgb(np.clip(lin, 0, 1)) * 255 + 0.5, 0, 255).astype(np.uint8)
    gloss(c, reg, rough); c.dye = np.where(reg, dye, c.dye).astype(np.float32)


def gloss(c, on='top', rough=0.5, blend=1.0):
    """Roughness, written the way build_people.py reads it from the gloss map (cloth: 0.93 - 0.75 s, shoes: 0.72 - 1.3 s)."""
    reg = on if isinstance(on, np.ndarray) else c.region(on) & ~(c.skin > 0.4); k = cv2.GaussianBlur(reg.astype(np.float32), (0, 0), 1.2)[..., None] * blend; c.specular = np.clip(c.specular * (1 - k) + 255 * np.clip((0.93 - rough) / 0.75, 0, 1) * k + 0.5, 0, 255).astype(np.uint8)


def shell(c, on='top', rough=0.5, high=0.6, soft=0.45, keep=(), seed=4):
    """Thin, coated cloth: the soft round folds go down, sharp little creases come.  They are found in space, so they run on over the seams."""
    from scipy.ndimage import map_coordinates
    reg = c.region(on) & ~(c.skin > 0.4) & ~(c.region(keep) if keep else False); k = np.nonzero(reg); p = c.at()[k]; rng = np.random.default_rng(seed); h = np.zeros(len(p), np.float32)
    for wave, amp in ((0.13, 0.0042), (0.07, 0.0026), (0.036, 0.0011)):
        for _ in range(2):   # V-shaped valleys where a smooth random field changes its sign
            q = rng.normal(size=(3, 3)); q = np.linalg.qr(q)[0] * np.array([1.0, 0.62, 1.0]); at = (p @ q.T) / (wave * 0.5) + 40; g = rng.normal(0, 1, (80, 80, 80)).astype(np.float32); v = map_coordinates(g, at.T % 79, order=3, prefilter=False, mode='nearest'); h += (amp * np.tanh(np.abs(v) * 2.2)).astype(np.float32)
    H = np.zeros((S, S), np.float32); F = relief(c); H[k] = h * (0.55 + 0.9 * np.clip(np.abs(F[..., 3]) * 3, 0, 1)[k]) * high; H = B.nearest_fill(H, reg); m = cv2.GaussianBlur(shrunk(reg, 1).astype(np.float32), (0, 0), 1.2)
    n = c.normal.astype(np.float32) / 127.5 - 1; n[..., :2] *= (1 - m * (1 - soft))[..., None]; n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-6; bump(c, n, cv2.GaussianBlur(H, (0, 0), 0.8), m); c.moved(); gloss(c, reg, rough)


def fixed(c, on): c.dye = np.where(c.region(on), 0.0, c.dye).astype(np.float32)
def dye(c, on): c.dye = np.where(c.region(on) & ~(c.skin > 0.4), 1.0, c.dye).astype(np.float32)


def along(c, limb):
    """Where on an arm or a leg a texel lies: which of its joints it has passed (0 … 3), metres from the first one, and the angle round the limb.  -1 elsewhere."""
    def make():
        p = c.at(); t = np.full((S, S), -1, np.float32); s, a = np.zeros((S, S), np.float32), np.zeros((S, S), np.float32)
        for q in 'LR':
            names = ('UpperArm', 'Forearm', 'Hand', 'Finger2', 'Finger22') if limb == 'arm' else ('Thigh', 'Calf', 'Foot', 'Toe0'); J = [c.joint(f'{q} {b}') for b in names]
            if limb == 'arm': J = [J[0], J[1], J[2], J[4] + (J[4] - J[3]) * 0.6]
            w = c.share(f'{q} UpperArm', f'{q} Forearm', f'{q} Hand', f'{q} Finger') if limb == 'arm' else c.share(f'{q} Thigh', f'{q} Calf', f'{q} Foot', f'{q} Toe'); k = np.nonzero((w > 0.5) & c.on()); x = p[k]; tt, ss, aa = np.zeros(len(x)), np.zeros(len(x)), np.zeros(len(x)); far = 0.0
            for i in range(len(J) - 1):
                d = J[i + 1] - J[i]; l = np.linalg.norm(d); d = d / l; u = (x - J[i]) @ d; use = (u > 0) | (i == 0); tt[use] = i + np.minimum(u[use] / l, 1.0 if i < len(J) - 2 else 1.3); ss[use] = far + (u[use] if i == len(J) - 2 else np.minimum(u[use], l)); e = np.cross(d, [0, 0, 1.0]); e /= np.linalg.norm(e); f = np.cross(d, e); r = x - J[i]; aa[use] = np.arctan2(r[use] @ e, r[use] @ f); far += l
            t[k], s[k], a[k] = tt, ss, aa
        return t, s, a
    return c.field('along ' + limb, make)


def cover(c, limb='leg', hex='#23252b', rough=0.82, rib=0.0, fold=0.7, hem=0.004, flat=0.35, dye=0.0, **k):
    """Knitted cloth on bare skin: tights, a base layer, long socks, gloves.  Its edges are straight, with a little shadow below them."""
    t, s, a = along(c, limb); lo, hi = k.get('from', 0), k.get('to', 9); mm = c.metres().mean(-1); seg = {'arm': [0.28, 0.25, 0.2], 'leg': [0.44, 0.41, 0.15]}[limb]; size = np.interp(np.clip(t, 0, 2.99), [0, 0.99, 1, 1.99, 2, 2.99], np.repeat(seg, 2)).astype(np.float32)
    inside = np.minimum((t - lo) * size, (hi - t) * size) / mm; m = np.clip(inside + 0.5, 0, 1) * (t >= 0) * (c.skin if k.get('bare', True) else 1.0); m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.7)
    n = c.normal.astype(np.float32) / 127.5 - 1; low = around(n, c.on(), (7, 24)); q = (m * flat)[..., None]; n = n * (1 - q) + low * q; h = np.zeros((S, S), np.float32)
    if rib: h += 0.0005 * np.cos(a * (0.055 if limb == 'arm' and hi <= 2.2 else 0.05) / rib * 2 * np.pi).astype(np.float32)
    h += 0.0011 * np.clip(inside * mm / hem, 0, 1) * (t >= 0); bump(c, n, h, m); g = cv2.GaussianBlur(np.random.default_rng(11).normal(0, 1, (S, S)).astype(np.float32), (0, 0), 0.8) * 1.8; edge = np.exp(-np.maximum(inside * mm, 0) / hem) * 0.18
    col = srgb2lin(rgb(hex) / 255.)[None, None] * (folds(c, fold) * np.exp(0.04 * g - edge))[..., None]; lin = srgb2lin(c.color / 255.); under = np.exp(-np.maximum(-inside * mm, 0) / 0.004) * 0.3 * (t >= 0) * (1 - m) * c.skin; lin = lin * (1 - under[..., None]); lin = lin * (1 - m[..., None]) + col * m[..., None]
    c.color = np.clip(lin2srgb(np.clip(lin, 0, 1)) * 255 + 0.5, 0, 255).astype(np.uint8); w = m[..., None]; c.specular = np.clip(c.specular * (1 - w) + 255 * (0.93 - rough) / 0.75 * w + 0.5, 0, 255).astype(np.uint8); c.skin = (c.skin * (1 - m)).astype(np.float32); c.dye = np.where(m > 0.5, dye, c.dye).astype(np.float32)


def bump(c, n, h, mask):
    """A height in metres (outwards) on top of the relief n."""
    mm = c.metres(); h = B.nearest_fill(h, c.on()) if not c.on().all() else h; gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0) / 8 / mm[..., 0], cv2.Sobel(h, cv2.CV_32F, 0, 1) / 8 / mm[..., 1]; gx, gy = np.clip(gx, -1.6, 1.6), np.clip(gy, -1.6, 1.6)
    n = n / np.maximum(n[..., 2:], 0.25); n = np.dstack([n[..., 0] - gx * mask, n[..., 1] + gy * mask, np.ones((S, S), np.float32)]); n /= np.linalg.norm(n, axis=-1, keepdims=True); c.normal = np.clip(n * 127.5 + 127.5 + 0.5, 0, 255).astype(np.uint8); keep = {k: v for k, v in c.cache.items() if k != 'relief'}; c.cache = keep


def quilt(c, on='top', step=0.075, high=0.011, puff=0.012, hex=None, flat=0.7, fold=0.5, rough=0.55, style='rows', keep=(), arms=True, start=0.0, seam=0.0045, dark=0.42, ride=()):
    """Down held by seams.  The height comes from the place on the body, so the rows close round it and run round the sleeves."""
    reg = c.region(on) & ~(c.skin > 0.4)
    if keep: reg &= ~c.region(keep)
    p = c.at(); t, s, a = along(c, 'arm'); arm = t >= 0; ang = np.where(arm, a, np.arctan2(p[..., 0], p[..., 2])); r_ = np.where(arm, 0.062, 0.155); y = np.where(arm, s, p[..., 1] - start)
    if not arms: reg &= ~arm
    def valley(v):   # distance in metres from the nearest seam, and a number for the row
        q = v / step; return np.abs(q - np.round(q)) * step, np.floor(q)
    if style == 'rows': d, row = valley(y); ds = [(d, row)]
    else: u = ang * r_; k = 2 * np.pi * r_ / np.maximum(1, np.round(2 * np.pi * r_ / (step * np.sqrt(2)))); ds = [valley((u / k * step * np.sqrt(2) + y) / np.sqrt(2)), valley((u / k * step * np.sqrt(2) - y) / np.sqrt(2))]; d = np.minimum(ds[0][0], ds[1][0]); row = ds[0][1]
    b = np.clip(d / (step / 2), 0, 1); h = high * (1 - (1 - b) ** 2.4)   # steep at the seam, flat on top
    rng = np.random.default_rng(5); w = np.zeros((S, S), np.float32)   # the thread gathers the cloth: short creases across the seam
    kk = np.where(arm, 1, 2)
    for f in (9, 13, 17, 22, 29): ph = rng.uniform(0, 2 * np.pi, 64); w += np.cos(ang * f * kk + ph[(row.astype(int) % 64)]).astype(np.float32) / 5
    h = h * (1 + 0.16 * cv2.GaussianBlur(w, (0, 0), 2) * np.exp(-d / 0.02)) + 0.0011 * w * np.exp(-d / 0.011) * np.clip(d / 0.003, 0, 1)
    m = cv2.GaussianBlur(shrunk(reg, 1).astype(np.float32), (0, 0), 1.2); n = c.normal.astype(np.float32) / 127.5 - 1; low = around(n, c.on() & reg, (14, 40)); q = (m * flat)[..., None]; n = n * (1 - q) + low * q; bump(c, n, h.astype(np.float32), m)
    line = np.exp(-(d / seam) ** 2); shade = 1 - dark * line - 0.16 * np.exp(-d / 0.012)
    lin = srgb2lin(c.color / 255.).astype(np.float32)
    if hex: g = cv2.GaussianBlur(np.random.default_rng(7).normal(0, 1, (S, S)).astype(np.float32), (0, 0), 0.9) * 1.8; new = srgb2lin(rgb(hex) / 255.)[None, None] * (folds(c, fold) * np.exp(0.025 * g))[..., None]
    else: new = lin
    lin = lin * (1 - m[..., None]) + new * shade[..., None] * m[..., None]; c.color = np.clip(lin2srgb(np.clip(lin, 0, 1)) * 255 + 0.5, 0, 255).astype(np.uint8); gloss(c, reg, rough); c.dye = np.where(reg, 1.0, c.dye).astype(np.float32)
    if puff: swell(c, on, puff, ride=ride)


def line(c, a, b, wide=0.012, hex='#26272b', high=0.0025, dye=0.0, flat=1.0, teeth=True, rough=0.5):
    """A zip from one place of the map to another: a band of its own colour, its edges sewn down.  Without teeth and in the colour of the cloth: the flap over a zip."""
    a, b = np.array(a, np.float32) * S, np.array(b, np.float32) * S; yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); d = b - a; l = float(np.hypot(*d)); d = d / l; u = (xx - a[0]) * d[0] + (yy - a[1]) * d[1]; v = np.abs((xx - a[0]) * -d[1] + (yy - a[1]) * d[0]) * c.metres().mean(-1); on = (u > 0) & (u < l) & c.on(); half = wide / 2
    m = np.clip((half - v) / 0.0012 + 0.5, 0, 1) * on; near = np.exp(-(np.maximum(v - half, 0) / 0.004) ** 2) * on; h = -high * np.exp(-((v - half) / 0.0022) ** 2) + (0.0012 * np.exp(-(v / 0.0022) ** 2) if teeth else 0.0012 * np.clip((half - v) / 0.004, 0, 1)); n = c.normal.astype(np.float32) / 127.5 - 1; q = near[..., None] * flat; n = n * (1 - q) + np.array([0, 0, 1], np.float32) * q; bump(c, n, h.astype(np.float32), near.astype(np.float32))
    lin = srgb2lin(c.color / 255.) * (1 - 0.35 * near * (1 - m))[..., None]; col = srgb2lin(rgb(hex) / 255.)[None, None] * (1 + 0.9 * np.exp(-(v / 0.002) ** 2) if teeth else folds(c, 1.0) * (1 - 0.3 * np.exp(-((v - half + 0.004) / 0.0012) ** 2)))[..., None]; lin = lin * (1 - m[..., None]) + col * m[..., None]; c.color = np.clip(lin2srgb(np.clip(lin, 0, 1)) * 255 + 0.5, 0, 255).astype(np.uint8); c.dye = np.where(m > 0.5, dye, c.dye).astype(np.float32); gloss(c, m > 0.5, rough)


def welded(c):
    """Corners that are the same point: their number, and the smooth normal there."""
    k = np.round(c.pos.reshape(-1, 3) * 20000).astype(np.int64); _, inv = np.unique(k, axis=0, return_inverse=True); inv = inv.ravel(); n = inv.max() + 1; e = np.cross(c.pos[:, 1] - c.pos[:, 0], c.pos[:, 2] - c.pos[:, 0]); N = np.zeros((n, 3)); [np.add.at(N, inv.reshape(-1, 3)[:, i], e) for i in range(3)]; return inv.reshape(-1, 3), N / (np.linalg.norm(N, axis=1)[:, None] + 1e-12)


def swell(c, on='top', puff=0.012, neck=(1.40, 1.46), hem=0.05, cuff=0.05, arms=0.75, ease=8, ride=()):
    """Thicker cloth: outwards, less towards the hem, the cuffs and the collar.  The direction is that of the body below, not that of every fold.  `ride`: the middles of small pieces that lie on it (cords) and go where it goes."""
    inv, N = welded(c); n = len(N); use = np.isin(c.slot, [SLOTS[on]] if isinstance(on, str) else [SLOTS[x] for x in on]); P = np.zeros((n, 3)); P[inv.ravel()] = c.pos.reshape(-1, 3); e = np.concatenate([inv[:, [0, 1]], inv[:, [1, 2]], inv[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); deg = np.bincount(e[:, 0], minlength=n)[:, None]; D = N.copy()
    for _ in range(ease): m = np.zeros((n, 3)); np.add.at(m, e[:, 0], D[e[:, 1]]); D = 0.4 * D + 0.6 * m / np.maximum(deg, 1); D /= np.linalg.norm(D, axis=1)[:, None] + 1e-12
    W = np.zeros((n, c.W.shape[-1])); W[inv.ravel()] = c.W.reshape(-1, c.W.shape[-1]); ix = lambda *q: [i for i, b in enumerate(c.bones) if any(b.replace('Bip01 ', '').startswith(x) for x in q)]; arm = W[:, ix('L UpperArm', 'R UpperArm', 'L Forearm', 'R Forearm', 'L Hand', 'R Hand', 'L Finger', 'R Finger')].sum(1)
    v = np.zeros(n, bool); v[inv[use].ravel()] = True; low = P[v & (arm < 0.3), 1].min(); f = smooth(low, low + hem, P[:, 1]) * (1 - smooth(*neck, P[:, 1]) * (arm < 0.5)); f = np.where(arm > 0.5, arms, 1 - (1 - arms) * arm * 2 * (arm <= 0.5)) * f
    for q in 'LR': E, H = c.joint(f'{q} Forearm'), c.joint(f'{q} Hand'); d = H - E; l = np.linalg.norm(d); u = (P - E) @ d / l; mine = W[:, ix(f'{q} Forearm', f'{q} Hand', f'{q} Finger')].sum(1) > 0.5; f = np.where(mine, arms * (1 - smooth(l - cuff - 0.015, l - 0.015, u)), f)
    edge = np.zeros(n, bool); other = np.zeros(n, bool); other[inv[~use].ravel()] = True; edge = v & other; f = np.where(v & ~edge, f, 0); move = D * (f * puff)[:, None]
    if len(ride):
        from scipy.spatial import cKDTree
        l, m = c.pieces(); r = np.zeros(n, bool); r[inv[np.isin(l, np.nonzero(np.any([(m[:, 0] >= q[0]) & (m[:, 0] <= q[2]) & (m[:, 1] >= q[1]) & (m[:, 1] <= q[3]) for q in ride], 0))[0])].ravel()] = True; u = v & ~r; d, i = cKDTree(P[u]).query(P[r], k=6); w = 1 / (d + 0.004); move[r] = (move[u][i] * w[..., None]).sum(1) / w.sum(1)[:, None] * 1.12; print(f'   {int(r.sum())} corners ride on it')
    c.pos = (P + move)[inv]; c.moved()
    inv, N = welded(c); old = c.nrm / (np.linalg.norm(c.nrm, axis=-1, keepdims=True) + 1e-9); c.nrm = old   # the direction of the light on it hardly changes


# ---- pieces ---------------------------------------------------------------------------------------------------------------------------------
def slots_of(m, tv, uv, lab_):
    """Which garment a piece of the map belongs to, as in build_people.py."""
    names = [b.replace('Bip01 ', '') for b in m['bones']]; out = np.zeros(len(tv), int)
    for i in range(lab_.max() + 1):
        k = lab_ == i; v = tv[k]; w = np.zeros(len(names)); np.add.at(w, m['J'][v].ravel(), m['W'][v].ravel()); w /= w.sum(); by = lambda *s: sum(w[j] for j, b in enumerate(names) if any(x in b for x in s)); y = m['pos'][v][..., 1]
        out[k] = 0 if by('Finger') > 0.35 else 3 if by('Foot', 'Toe') > 0.8 and y.max() < 0.2 else 2 if by('Thigh', 'Calf', 'Foot') + 0.5 * by('Pelvis') > 0.5 else 1
    return out


def take(q, seed=0):
    """A body of the library with its maps, cleaned and changed as `q` says."""
    m = load_mesh(q['body']); ids = [i for i, x in enumerate(m['mats']) if x.endswith('body')]; s = np.isin(m['tri_mat'], ids); tv = m['tri_v'][s]; uv = np.stack([m['uv'][s][..., 0], 1 - m['uv'][s][..., 1]], -1).astype(np.float64); lab_ = islands(uv, tv); slot = slots_of(m, tv, uv, lab_); ok = np.ones(len(tv), bool)
    maps = {f'body_{k}': B.tex(m, 'body', k) for k in ('color', 'normal', 'specular')}; B.clean(maps, [{'map': 'body', **j} for j in q.get('clean', [])])
    for r in q.get('drop', []):
        for i in range(lab_.max() + 1):
            c = uv[lab_ == i].reshape(-1, 2); c = 0.5 * (c.min(0) + c.max(0))
            if r[0] <= c[0] <= r[2] and r[1] <= c[1] <= r[3]: ok &= lab_ != i
    for name, r in q.get('slots', []):
        for i in range(lab_.max() + 1):
            c = uv[lab_ == i].reshape(-1, 2); c = 0.5 * (c.min(0) + c.max(0))
            if r[0] <= c[0] <= r[2] and r[1] <= c[1] <= r[3]: slot[lab_ == i] = SLOTS[name]
    W = np.zeros((len(m['pos']), len(m['bones'])), np.float32); np.add.at(W, (np.repeat(np.arange(len(W)), 8), m['J'].ravel()), m['W'].ravel()); hands = B.raster(uv[slot == 0] * S).astype(bool)
    skin = B.bare_skin(maps['body_color'], hands, B.raster(uv * S).astype(bool), q.get('skin', []))
    c = Cloth(pos=m['pos'][tv].astype(np.float64)[ok], nrm=m['nrm'][s].astype(np.float64)[ok], uv=uv[ok], W=W[tv][ok], slot=slot[ok], bones=m['bones'], bind=m['bind'], parent=m['parent'], color=B.calm_chroma(maps['body_color']), normal=maps['body_normal'], specular=maps['body_specular'], skin=skin.astype(np.float32), dye=np.full((S, S), 0.5, np.float32), name=q['body']); w = (c.region('top') | c.region('bottom')) & (c.skin < 0.4); c.specular = np.where(w if c.specular.ndim == 2 else w[..., None], np.minimum(c.specular, 146), c.specular); c.moved(); work(c, q.get('do', [])); return c


def work(c, jobs):
    for j in jobs: j = dict(j); t = time.time(); OPS[j.pop('op')](c, **j)


def rings(c, which):
    """Open edges of a garment, as closed loops of corner numbers (triangle * 3 + corner), welded."""
    use = np.nonzero(which)[0]; k = np.round(c.pos[use].reshape(-1, 3) * 20000).astype(np.int64); _, inv = np.unique(k, axis=0, return_inverse=True); t = inv.reshape(-1, 3); first = np.zeros(inv.max() + 1, int); first[inv.ravel()] = np.repeat(use, 3) * 3 + np.tile([0, 1, 2], len(use)); e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); E = set(map(tuple, e.tolist())); nx = {a: b for a, b in E if (b, a) not in E}; out, used = [], set()
    for a in list(nx):
        l = []; x = a
        while x in nx and x not in used: l.append(x); used.add(x); x = nx[x]
        if len(l) > 5: out.append(first[l])
    return out


def clip(c, f):
    """Cut away where f (one number per corner) is above zero."""
    P = [c.pos, c.nrm, c.uv, c.W]; out = [[] for _ in range(5)]; n = (f > 0).sum(1)
    for a, x in zip(out, P + [c.slot]): a.append(x[n == 0])
    for t in np.nonzero((n > 0) & (n < 3))[0]:
        k = [i for i in range(3) if f[t, i] <= 0]
        if len(k) == 1: i = k[0]; tris = [[(i, i, 0), (i, (i + 1) % 3, None), (i, (i + 2) % 3, None)]]
        else: o = 3 - sum(k); a, b = (o + 1) % 3, (o + 2) % 3; tris = [[(a, a, 0), (b, b, 0), (b, o, None)], [(a, a, 0), (b, o, None), (a, o, None)]]
        for q in tris:
            for a_, x in zip(out, P): a_.append(np.stack([x[t, i] if g == 0 else x[t, i] + (x[t, j] - x[t, i]) * (f[t, i] / (f[t, i] - f[t, j])) for i, j, g in q])[None])
            out[4].append(c.slot[t:t + 1])
    c.pos, c.nrm, c.uv, c.W, c.slot = [np.concatenate(a) for a in out]; c.moved()


def around_ring(P, ctr):
    """A closed line as radius and height over the angle."""
    a = np.arctan2(P[:, 0] - ctr[0], P[:, 2] - ctr[2]); r = np.hypot(P[:, 0] - ctr[0], P[:, 2] - ctr[2]); d = np.concatenate([P, P[:1]]); q = np.concatenate([d[i] + (d[i + 1] - d[i]) * np.linspace(0, 1, 24, endpoint=False)[:, None] for i in range(len(P))]); return q


def join(c, ring_low, target, tw, fade, tuck, inward=0.004, wall=None):
    """Bring an open rim of c onto the line `target` (points with weights tw), fading out over `fade` metres, and let the cloth go on for `tuck` metres behind it, so that nothing shows through between the two."""
    from scipy.spatial import cKDTree
    R = c.pos.reshape(-1, 3)[ring_low]; ctr = R.mean(0); ang = lambda p: np.arctan2(p[:, 0] - ctr[0], p[:, 2] - ctr[2]); ta, ra = ang(target), ang(R); i = np.argmin(np.abs(np.angle(np.exp(1j * (ra[:, None] - ta[None])))), 1); go = target[i] - R; X = c.pos.reshape(-1, 3); up = np.sign(tuck); d = np.abs(X[:, 1] - np.interp(ang(X), *periodic(ra, R[:, 1])))
    near = np.exp(-(np.angle(np.exp(1j * (ang(X)[:, None] - ra[None]))) / 0.22) ** 2) + 1e-9; move = near @ go / near.sum(1)[:, None]; inside = np.linalg.norm(X[:, [0, 2]] - ctr[[0, 2]], axis=1) < 1.6 * np.linalg.norm(R[:, [0, 2]] - ctr[[0, 2]], axis=1).max(); f = (1 - smooth(0, fade, d)) * inside
    tree = cKDTree(R); on, at = tree.query(X); hit = on < 1e-5; new = X + move * f[:, None]; new[hit] = target[i[at[hit]]]; c.pos = new.reshape(-1, 3, 3); w = c.W.reshape(-1, c.W.shape[-1]); g = ((1 - smooth(0, min(fade, 0.06), d)) * inside)[:, None]; k = i[np.argmax(near, 1)]; w = w * (1 - g) + tw[k] * g; w[hit] = tw[i[at[hit]]]; c.W = w.reshape(c.W.shape)
    q = c.pos.reshape(-1, 3)[ring_low]; ctr = q.mean(0); out = q - ctr; out[:, 1] = 0; out /= np.linalg.norm(out, axis=1)[:, None] + 1e-9; far = q + np.array([0, tuck, 0]) - out * inward; far = far if wall is None else behind(far, q, out, ctr, wall, tuck); a, b = ring_low, np.roll(ring_low, -1); fa, fb = far, np.roll(far, -1, 0); P = c.pos.reshape(-1, 3); N, U, V, G = c.nrm.reshape(-1, 3), c.uv.reshape(-1, 2), c.W.reshape(-1, c.W.shape[-1]), c.slot
    tri = [np.stack([P[b], P[a], fa], 1), np.stack([P[b], fa, fb], 1)]; ix = [np.stack([b, a, a], 1), np.stack([b, a, b], 1)]; c.pos = np.concatenate([c.pos] + tri); c.nrm = np.concatenate([c.nrm] + [N[x] for x in ix]); c.uv = np.concatenate([c.uv] + [U[x] for x in ix]); c.W = np.concatenate([c.W] + [V[x] for x in ix]); c.slot = np.concatenate([G] + [G[a // 3]] * 2); c.moved()


def behind(far, q, out, ctr, wall, tuck):
    """Points `far` above a hem moved inwards until the cloth `wall` lies 9 mm outside them everywhere in between: a waistband is narrower than the hem below it."""
    b = np.random.default_rng(2).dirichlet((1, 1, 1), 40); X = wall.pos[(wall.pos[..., 1].min(1) < q[:, 1].max() + tuck + 0.02) & (wall.slot == 1)]; X = np.einsum('kc,tcd->tkd', b, X).reshape(-1, 3); a, r = np.arctan2(X[:, 0] - ctr[0], X[:, 2] - ctr[2]), np.hypot(X[:, 0] - ctr[0], X[:, 2] - ctr[2]); d = far.copy()
    for i in range(len(q)):
        k = (np.abs(np.angle(np.exp(1j * (a - np.arctan2(out[i, 0], out[i, 2]))))) < 0.12) & (X[:, 1] > q[i, 1]) & (X[:, 1] < q[i, 1] + tuck + 0.008) & (r > 0.05)
        if k.any(): now = np.hypot(far[i, 0] - ctr[0], far[i, 2] - ctr[2]); d[i] -= out[i] * max(0, now - r[k].min() + 0.009)
    return d


def periodic(a, y): o = np.argsort(a); a, y = a[o], y[o]; return np.concatenate([a[-1:] - 2 * np.pi, a, a[:1] + 2 * np.pi]), np.concatenate([y[-1:], y, y[:1]])


def rim_of(c, ring):
    """A rim as 24 points per edge, with the weights there."""
    P, W = c.pos.reshape(-1, 3)[ring], c.W.reshape(-1, c.W.shape[-1])[ring]; f = np.linspace(0, 1, 24, endpoint=False)[None, :, None]; return (P[:, None] * (1 - f) + np.roll(P, -1, 0)[:, None] * f).reshape(-1, 3), (W[:, None] * (1 - f) + np.roll(W, -1, 0)[:, None] * f).reshape(-1, W.shape[1])


def only(c, slots): k = np.isin(c.slot, slots); c.pos, c.nrm, c.uv, c.W, c.slot = c.pos[k], c.nrm[k], c.uv[k], c.W[k], c.slot[k]; c.moved(); return c


def sew(top, legs, feet, o):
    """One body out of a top (with arms and hands), trousers and shoes of different people."""
    parts = [top]
    if legs is not None:
        l, _ = legs.pieces(); lining = [i for i in range(l.max() + 1) if legs.pos[l == i][..., 1].min() > 0.84]; legs.slot[np.isin(l, lining)] = 1   # what hung out below the hem of the jacket they came with
        only(top, [0, 1]); only(legs, [2] if feet is not None else [2, 3]); hem = max((r for r in rings(top, top.slot == 1) if 0.6 < top.pos.reshape(-1, 3)[r][:, 1].mean() < 1.15), key=len); hl, hw = rim_of(top, hem); ctr = hl.mean(0); y = np.interp(np.arctan2(legs.pos[..., 0] - ctr[0], legs.pos[..., 2] - ctr[2]), *periodic(np.arctan2(hl[:, 0] - ctr[0], hl[:, 2] - ctr[2]), hl[:, 1]))
        waist = lambda: max((r for r in rings(legs, legs.slot == 2) if 0.6 < legs.pos.reshape(-1, 3)[r][:, 1].mean() < 1.15), key=len); w = legs.pos.reshape(-1, 3)[waist()][:, 1].mean() - hl[:, 1].mean()
        if 'free' in o: clip(legs, legs.pos[..., 1] - y - o['free']); print(f"   a long jacket: the trousers go on for {o['free'] * 100:.0f} cm below it")   # nothing is sewn, it hangs over them
        else:
            if w > 0.025: clip(legs, legs.pos[..., 1] - y - 0.004)
            r = waist(); print(f'   waist: {len(hem)} and {len(r)} points, the trousers reached {w * 100:.1f} cm above the hem'); join(legs, r, hl, hw, o.get('fade', 0.11), 0.016, wall=top)
        parts.append(legs)
    if feet is not None:
        only(feet, [3]); low = legs if legs is not None else top
        if legs is None: low.slot = low.slot; keep = low.slot != 3; low.pos, low.nrm, low.uv, low.W, low.slot = low.pos[keep], low.nrm[keep], low.uv[keep], low.W[keep], low.slot[keep]; low.moved()
        for sgn in (1, -1):
            pick = lambda c, k: max((r for r in rings(c, k) if c.pos.reshape(-1, 3)[r][:, 1].mean() < 0.3 and c.pos.reshape(-1, 3)[r][:, 0].mean() * sgn > 0), key=len); a, b = pick(low, low.slot == 2), pick(feet, feet.slot == 3)
            if o.get('tuck', True): t, w = rim_of(feet, b); join(low, a, t, w, o.get('ankle', 0.09), -0.02)
            else: t, w = rim_of(low, a); join(feet, b, t, w, 0.05, 0.02)
        parts.append(feet)
    if len(parts) == 1: return top
    tone = lambda c: (lambda k: np.median(srgb2lin(c.color[k] / 255.), 0) if k.sum() > 2000 else None)(c.on() & (c.skin > 0.7)); t0 = tone(top)
    for c in parts[1:]:   # one person has one skin
        t = tone(c)
        if t0 is not None and t is not None: w = c.skin[..., None]; c.color = np.clip(lin2srgb(np.clip(srgb2lin(c.color / 255.) * (1 - w + w * (t0 / t)), 0, 1)) * 255 + 0.5, 0, 255).astype(np.uint8)
    # one sheet for all of them: every piece keeps its direction, only its place and a common size change
    polys, who = [], []
    for i, c in enumerate(parts):
        k = np.unique(np.round(c.uv.reshape(-1, 2) * 8192).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1, 3); l = islands(c.uv, k); low = [B.raster(c.uv[l == j] * 256, size=256).astype(bool) for j in range(l.max() + 1)]; g = np.arange(l.max() + 1)
        for a in range(len(g)):
            for b in range(a):
                if (low[a] & low[b]).sum() > 0.5 * min(low[a].sum(), low[b].sum()) > 1: g[g == g[a]] = g[b]
        for u in np.unique(g): t = np.isin(l, np.nonzero(g == u)[0]); who.append((i, t)); polys.append(c.uv[t] * S)
    scale, place = pack(polys, S, turns=1, hi=1.25); new = {k: np.zeros((S, S) + v.shape[2:], np.float32) for k, v in (('color', top.color), ('normal', top.normal), ('specular', top.specular), ('skin', top.skin), ('dye', top.dye))}; new['normal'][:] = (127.5, 127.5, 255); new['dye'][:] = 0.5; uvs = [c.uv.copy() for c in parts]
    for (i, t), p, (_, tx, ty, w, h) in zip(who, polys, place):
        c = parts[i]; mn = (p * scale).reshape(-1, 2).min(0); off = np.array([tx, ty]) - mn; q = (p * scale + off); uvs[i][t] = q / S; reg = grown(B.raster(q).astype(bool), 4); ys, xs = np.nonzero(reg); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1; gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5); mx, my = ((gx - off[0]) / scale - 0.5).astype(np.float32), ((gy - off[1]) / scale - 0.5).astype(np.float32); inner = c.field('filled', lambda: shrunk(c.on(), 1)); sb = reg[y0:y1, x0:x1]
        for k in new:
            src = c.field('fill ' + k, lambda: B.nearest_fill(getattr(c, k).astype(np.float32), inner)); v = cv2.remap(src, mx, my, cv2.INTER_CUBIC if k == 'color' else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); new[k][y0:y1, x0:x1][sb] = v[sb]
    print(f'   one sheet: {len(polys)} pieces at {scale:.2f}'); cat = lambda k: np.concatenate([getattr(c, k) for c in parts]); u8 = lambda v: np.clip(v + 0.5, 0, 255).astype(np.uint8)
    return Cloth(pos=cat('pos'), nrm=cat('nrm'), uv=np.concatenate(uvs), W=cat('W'), slot=cat('slot'), bones=top.bones, bind=top.bind, parent=top.parent, color=u8(new['color']), normal=u8(new['normal']), specular=u8(new['specular']), skin=np.clip(new['skin'], 0, 1), dye=np.clip(new['dye'], 0, 1), name='+'.join(c.name for c in parts))


def store(c, name):
    out = os.path.join(WARDROBE, name); os.makedirs(out, exist_ok=True); k = np.concatenate([np.round(c.pos.reshape(-1, 3) * 100000), np.round(c.W.reshape(-1, c.W.shape[-1]) * 500)], 1).astype(np.int64); _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); P, W = c.pos.reshape(-1, 3)[first], c.W.reshape(-1, c.W.shape[-1])[first]; J = np.argsort(-W, 1)[:, :8]; w = np.take_along_axis(W, J, 1); w /= w.sum(1)[:, None] + 1e-12
    kind = np.where(c.slot == 0, 1, np.where(c.slot == 3, 5, 0)); uv = c.uv.astype(np.float32).copy(); uv[..., 1] = 1 - uv[..., 1]; names = c.bones
    if (c.slot == 0).any():   # gloves are no skin
        for t in ('L', 'R'): m = (c.slot == 0) & (np.sign(c.pos[..., 0].mean(1)) == (1 if t == 'L' else -1)); q = np.clip((c.uv[m].mean(1) * S).astype(int), 0, S - 1); kind[m] = np.where(c.skin[q[:, 1], q[:, 0]].mean() < 0.02, 0, 1) if m.any() else 0
    np.savez_compressed(os.path.join(out, 'body.npz'), pos=P.astype(np.float32), tri_v=inv.reshape(-1, 3).astype(np.int32), tri_mat=np.zeros(len(c.pos), np.int32), nrm=c.nrm.astype(np.float32), uv=uv, J=J.astype(np.int32), W=w.astype(np.float32), bones=np.array(names), parent=c.parent, bind=c.bind, mats=np.array(['x_body']), slot=c.slot.astype(np.int8), kind=kind.astype(np.int8), morph_names=np.array([], 'U1'), morphs=np.zeros((0, len(P), 3), np.float32), made_of=np.array(c.name.split('+')))
    save = lambda n, a: Image.fromarray(a).save(os.path.join(out, f'x_body_{n}.png'), compress_level=1); save('color', c.color); save('normal', c.normal); save('specular', c.specular); save('skin', np.clip(c.skin * 255 + 0.5, 0, 255).astype(np.uint8)); save('dye', np.clip(c.dye * 255 + 0.5, 0, 255).astype(np.uint8))
    q = lambda a: cv2.resize(a if a.ndim == 3 else np.repeat(a[..., None], 3, 2), (640, 640), interpolation=cv2.INTER_AREA)[..., ::-1]; cv2.imwrite(os.path.join(out, 'preview.jpg'), np.hstack([q(c.color), q(c.normal), q(c.specular), q(np.dstack([c.skin, c.dye, c.on().astype(np.float32)]).__mul__(255).astype(np.uint8))]), [1, 86])


def make(o):
    t = time.time(); print(o['name'], flush=True); top = take(o['top']); legs = take(o['legs']) if 'legs' in o else None; feet = take(o['feet']) if 'feet' in o else None; c = sew(top, legs, feet, o); work(c, o.get('do', [])); store(c, o['name']); print(f"{o['name']}: {len(c.pos)} triangles from {c.name}, {time.time() - t:.0f} s", flush=True)


OPS = dict(plain=plain, cloth=cloth, quilt=quilt, shell=shell, cover=cover, line=line, gloss=gloss, fixed=fixed, dye=dye, puff=swell)


def main():
    a = sys.argv[1:]; jobs = 4
    if os.name == 'nt': import ctypes; ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    if '--jobs' in a: i = a.index('--jobs'); jobs = int(a[i + 1]); del a[i:i + 2]
    todo = [c for c in json.load(open(os.path.join(HERE, 'clothes.json'), encoding='utf8'))['clothes'] if not a or c['name'] in a]
    if len(todo) == 1 or jobs == 1: [make(c) for c in todo]
    else:
        from multiprocessing import Pool
        with Pool(min(jobs, len(todo))) as pool: pool.map(make, todo, chunksize=1)


import build_people as B
if __name__ == '__main__': main()
