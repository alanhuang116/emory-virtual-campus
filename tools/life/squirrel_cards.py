"""Small painted patches (ears, eye, claws, nut, tail core) and the hair cards of the squirrel: tail locks, body tufts, whiskers, whole-tail strips for the far models.
Everything is drawn from random hairs; result: .cache/life/build/squirrel_cards.npz with tiles {name: (rgb, alpha, normal)}."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fur
from squirrel_mesh import BUILD
from squirrel_paint import C, st, mixc, BUFF, ASH, OCHRE, RUST, WHITE, INK, SLATE
SS = 4

class Card:
    """Drawing board w × h px (final size) that collects hairs; coordinates in final px, y down."""
    def __init__(s, w, h, base=None): s.w, s.h = w, h; s.img = np.zeros((h * SS, w * SS, 3)); s.hgt = np.zeros((h * SS, w * SS)); s.cov = np.zeros((h * SS, w * SS)); s.solid = base is not None; s.img[:] = base if base is not None else 0; s.cov[:] = 1 if s.solid else 0
    def hairs(s, path, width, kind, stops, cols, tint, alpha=1.0, lift=1.0, order=None):
        n = len(path); f = lambda a, k=(): np.broadcast_to(np.asarray(a, float), (n, *k)).copy(); st_, co = np.asarray(stops, float), np.asarray(cols, float); fur.hairs_on_card(s.img, s.hgt, s.cov, np.arange(n) if order is None else order, np.asarray(path, float) * SS, f(width) * SS * .5, np.broadcast_to(kind, n).astype(np.int64), st_, co, np.full(len(st_), st_.shape[1]), f(tint, (3,)), f(alpha), f(lift))
    def done(s, relief=.5, pad=12):
        a = np.clip(s.cov, 0, 1); rgb = np.where(a[..., None] > .02, s.img / np.maximum(a, .02)[..., None] if not s.solid else s.img, 0); nrm = fur.normals(s.hgt, 1 / (3 * SS), relief, 1.0); m = a > .25; rgb = fur.dilate(rgb, m, pad * SS) if not s.solid else rgb
        for _ in range(2): rgb, a, nrm = fur.half(rgb), fur.half(a), fur.half(nrm)
        n = nrm / np.linalg.norm(nrm, axis=-1, keepdims=True); return rgb.astype(np.float32), a.astype(np.float32), n.astype(np.float32)

def lock(rng, w, h, n, root, spread, curl, pts=9, tip=(.72, 1.0), clump=.35, waves=.03):
    """A lock of hairs growing from the bottom middle: (n, pts, 2). root = width at the bottom, spread = width at the tips (parts of w)."""
    x0 = (rng.random(n) - .5); L = rng.uniform(*tip, n) * (1 - .35 * np.abs(x0 * 2) ** 2); t = np.linspace(0, 1, pts)[None]; k = np.round(x0 * 5) / 5; end = x0 * (1 - clump) + k * clump + rng.normal(0, .05, n); c = curl * rng.normal(1, .5, n) + rng.normal(0, .02, n); ph = rng.random(n) * 6.28
    x = .5 + (x0 * root)[:, None] * (1 - t) + (end * spread)[:, None] * t + c[:, None] * t * t + waves * np.sin(t * 5 + ph[:, None]) * t; y = 1.0 - (L[:, None] * t) * .985; return np.stack([np.clip(x, .015, .985) * w, y * h], -1)

def tail_ramps(rng, n):
    """Tail hair: brown root, black band, pale tip on two hairs of three; the width of the bands varies."""
    S, K = [], []
    for i in range(n):
        a = rng.uniform(.18, .42); b = a + rng.uniform(.05, .10); c = rng.uniform(.58, .78); e = c + rng.uniform(.03, .07); br = mixc(C(.20, .125, .062), C(.30, .205, .115), rng.random()) * rng.uniform(.75, 1.25); w = mixc(C(.40, .38, .34), C(.62, .60, .56), rng.random()) if i % 4 else mixc(C(.24, .17, .10), C(.36, .28, .19), rng.random()); S.append([0, a * .4, a, b, c, e, 1]); K.append([br * .30, br * .75, br, INK * 1.4, INK * 1.4, w, w])
    return np.array(S), np.array(K)

def tress(rng, w, h, n, reach, sigma, curl, pts=9):
    """Hairs of a tail lock: nearly parallel, dense in the middle, thin at the sides, roots spread along the lower part so that no two locks show the same band."""
    x0 = np.clip(rng.normal(0, sigma, n), -.46, .46); back = rng.random(n) ** 1.2 * .40; L = rng.uniform(*reach, n) * (1 - .5 * (np.abs(x0) / .46) ** 2); t = np.linspace(0, 1, pts)[None]; lean = x0 * .35 + rng.normal(0, .07, n); c = curl * rng.normal(1, .6, n) + rng.normal(0, .05, n); ph = rng.random(n) * 6.28
    x = .5 + x0[:, None] * .92 + lean[:, None] * t * .55 + c[:, None] * t * t + .012 * np.sin(t * 6 + ph[:, None]) * t; y = 1 - back[:, None] - L[:, None] * t; return np.stack([np.clip(x, .015, .985) * w, np.clip(y, .01, 1) * h], -1), back

def main():
    rng = np.random.default_rng(3); T = {}
    S, K = tail_ramps(rng, 40)
    S2, K2 = S.copy(), K.copy(); brown = rng.random(40) < .75; K2[brown, 5:] = (K[:, 2:3] * 1.35)[brown]; S2[:, 3] = S[:, 2] + .6 * (S[:, 4] - S[:, 2])
    for i in range(6):  # tail locks, 72 × 128 px: 0…3 long ones for the sides with frosted tips, 4 and 5 short brown ones for the middle
        side = i < 4; c = Card(72, 128); n = 250; p, back = tress(rng, 72, 128, n, (.36, .60) if side else (.34, .58), (.19, .22, .17, .20, .20, .22)[i], (.05, -.08, .10, -.03, -.08, .06)[i]); c.hairs(p, rng.uniform(.5, .95, n), rng.integers(0, 40, n), S if side else S2, K if side else K2, np.exp(rng.normal(0, .16, n))[:, None], .95, order=np.argsort(back + rng.normal(0, .10, n))); T[f'lock{i}'] = c.done(.35)
    for i in range(8):  # body tufts, 56 × 48 px for 17 × 14 mm; 0…4 grizzled, 5…7 plain, both near a mean of one half so that the vertex colour sets the tone
        grizzled = i < 5; c = Card(56, 48); n = 34; p = lock(rng, 56, 48, n, .80, .96, rng.normal(0, .06), pts=7, tip=(.45, 1.0), clump=.30, waves=.012); W = np.ones(3)
        s = np.array([[0, .35, .55, .62, .85, .95, 1]] * 3); k = np.array([[W * .30, W * .20, W * .10, W * .95, W * .95, W * .2, W * .15], [W * .30, W * .22, W * .12, W * 1.0, W * 1.05, W * 1.05, W * 1.05], [W * .25, W * .12, W * .06, W * .05, W * .05, W * .05, W * .05]]) if grizzled else np.array([[W * .40, W * .46, W * .5, W * .52, W * .55, W * .56, W * .56]] * 3)
        c.hairs(p, rng.uniform(.6, 1.0, n), rng.choice(3, n, p=(.5, .3, .2)), s, k, np.exp(rng.normal(0, .15, n))[:, None], .95); T[f'tuft{i}'] = c.done(.4, 8)
    c = Card(96, 64); n = 9; a = np.linspace(-.55, .62, n) + rng.normal(0, .04, n); t = np.linspace(0, 1, 10)[None]; L = rng.uniform(.72, 1.0, n) * (1 - .25 * np.abs(a)); bend = rng.normal(.0, .10, n) + .10
    x = 3 + 91 * L[:, None] * t; y = 32 + (np.linspace(-9, 9, n)[:, None]) * (1 - t) + 27 * a[:, None] * t + 40 * bend[:, None] * t * t; c.hairs(np.stack([x, np.clip(y, 1, 63)], -1), .34, 0, [[0, .5, 1]], [[INK * 2, INK * 2, C(.10, .09, .08)]], 1.0, .75); T['whisker'] = c.done(.1)
    # ears: inside bare and warm with a hairy rim, outside short fur, pale at the root. u across, v from root (bottom) to tip (top)
    for name, inside in (('earin', 1), ('earout', 0)):
        c = Card(72, 104, C(.30, .165, .12) if inside else C(.30, .25, .19)); yy, xx = np.mgrid[0:104 * SS, 0:72 * SS]; xx = xx / (72 * SS) * 2 - 1; yy = 1 - yy / (104 * SS)
        if inside: shade = np.clip(.36 + .8 * np.abs(xx) ** 1.6 + .35 * yy, .25, 1.1); c.img *= shade[..., None]; c.img = mixc(c.img, C(.40, .22, .16), st(.4, .9, yy) * .5)
        n = 2600 if inside else 5200; x0 = rng.random(n) * 72; y0 = rng.random(n) * 104; edge = np.abs(x0 / 36 - 1); u = 1 - y0 / 104
        if inside: k = rng.random(n) < .06 + .85 * st(.55, .95, edge) + .5 * st(.75, 1, u); x0, y0, u, edge = x0[k], y0[k], u[k], edge[k]; n = len(x0); col = mixc(np.broadcast_to(C(.44, .30, .17), (n, 3)), C(.56, .45, .32), rng.random(n))
        else: col = mixc(np.broadcast_to(C(.42, .33, .22), (n, 3)), C(.62, .58, .51), st(.55, .1, u)); col = mixc(col, C(.36, .24, .13), st(.6, .95, u) * .7); dark = rng.random(n) < .30 * st(.1, .4, u); col[dark] = INK * 2
        o = np.argsort(-u); L = rng.uniform(6, 11, n); g = (x0 / 36 - 1) * .35 + rng.normal(0, .25, n); t = np.linspace(0, 1, 5)[None]; p = np.stack([x0[:, None] + L[:, None] * t * np.sin(g)[:, None], y0[:, None] - L[:, None] * t * np.cos(g)[:, None]], -1); c.hairs(p, .7, 0, [[0, .3, 1]], [[C(.45, .45, .45), C(.9, .9, .9), C(1, 1, 1)]], col * np.exp(rng.normal(0, .15, n))[:, None], .85, order=o); T[name] = c.done(.35)
    # eye: nearly black, a brown glow near the rim
    yy, xx = np.mgrid[0:64, 0:64]; r = np.hypot(xx - 31.5, yy - 31.5) / 32; e = mixc(np.zeros((64, 64, 3)) + C(.0035, .003, .003), C(.030, .015, .007), st(.42, .58, r)); e = mixc(e, C(.006, .004, .003), st(.70, .86, r)); T['eye'] = (e.astype(np.float32), np.ones((64, 64), np.float32), np.dstack([np.zeros((64, 64, 2)), np.ones((64, 64))]).astype(np.float32))
    # toes: short pale hair, then the claw. v: root bottom … claw top
    c = Card(32, 72, C(.40, .33, .25)); n = 700; x0 = rng.random(n) * 32; y0 = 14 + rng.random(n) * 58; L = rng.uniform(4, 8, n); t = np.linspace(0, 1, 4)[None]; g = rng.normal(0, .2, n); p = np.stack([x0[:, None] + L[:, None] * t * np.sin(g)[:, None], y0[:, None] - L[:, None] * t], -1); c.hairs(p, .7, 0, [[0, .4, 1]], [[C(.35, .35, .35), C(.9, .9, .9), C(1, 1, 1)]], mixc(np.broadcast_to(C(.38, .33, .26), (n, 3)), C(.30, .20, .11), rng.random(n) ** 1.5) * np.exp(rng.normal(0, .18, n))[:, None], .85, order=np.argsort(y0)); y = (np.arange(72 * SS) / (72 * SS))[:, None, None]; c.img = c.img + (C(.055, .042, .035) * (1.3 - y * 3) - c.img) * st(.20, .15, y); T['digit'] = c.done(.35)
    # acorn: u around, v from the cup (bottom) to the point (top)
    yy, xx = np.mgrid[0:56, 0:72]; v = 1 - yy / 55; u = xx / 72; f2 = lambda a, b, s: fur.noise3(np.stack([np.cos(u.ravel() * 6.283) * a, np.sin(u.ravel() * 6.283) * a, v.ravel() * b], 1), 1.0, s).reshape(56, 72)
    nut = C(.27, .135, .045) * (1 + .35 * f2(6, 1.2, 1))[..., None]; nut = mixc(nut, C(.42, .27, .13), st(.42, .30, v) * .6); cup = C(.20, .145, .09) * (1 + .5 * np.sin(u * 6.283 * 16 + np.floor(v * 30) * 3.14) * np.cos(v * 94))[..., None]; T['nut'] = (mixc(nut, cup, st(.33, .30, v)).astype(np.float32), np.ones((56, 72), np.float32), np.dstack([np.zeros((56, 72, 2)), np.ones((56, 72))]).astype(np.float32))
    # tail core: dense short hair. u around, v along (bottom = root)
    c = Card(32, 256, C(.075, .055, .036)); n = 2600; x0 = rng.random(n) * 36 - 2; y0 = rng.random(n) * 266; L = rng.uniform(16, 30, n); t = np.linspace(0, 1, 6)[None]; g = rng.normal(0, .22, n); p = np.stack([x0[:, None] + L[:, None] * t * np.sin(g)[:, None], y0[:, None] - L[:, None] * t], -1); K2 = K.copy(); K2[:, 5:] = K2[:, 1:2] * 1.1; K2[:, 3:5] = K2[:, 3:5] * .5 + K2[:, 1:2] * .25; c.hairs(p, .9, rng.integers(0, 40, n), S, K2, np.exp(rng.normal(0, .15, n))[:, None], .9, order=np.argsort(y0)); T['core'] = c.done(.35)
    # whole tail, seen from above (wide) and from the side, for the far models: 56 × 224 and 44 × 224 px for 230 mm
    for name, w, a in (('tailtop', 56, 1.0), ('tailside', 44, .8)):
        c = Card(w, 224); n = 2300; s = rng.random(n) ** .9; sd = rng.choice((-1, 1), n); fan = np.abs(rng.normal(0, 1, n)).clip(0, 1.6) / 1.6; L = rng.uniform(26, 44, n) * (.55 + .45 * st(0, .12, s)); ang = sd * fan * (1.05 - .55 * st(.75, 1, s)); t = np.linspace(0, 1, 9)[None]; x = w / 2 + rng.normal(0, 1.2, n)[:, None] + (w * .55 * np.sin(ang) * L / 44)[:, None] * t; y = 214 - s[:, None] * 196 - (np.cos(ang) * L * .62)[:, None] * t; c.hairs(np.stack([np.clip(x, 1, w - 1), np.clip(y, 1, 223)], -1), rng.uniform(.7, 1.1, n), rng.integers(0, 40, n), S, K, np.exp(rng.normal(0, .12, n))[:, None], .95, order=np.argsort(s + rng.normal(0, .02, n) - fan * .02)); T[name] = c.done(.35)
    out = {}
    for k, (rgb, a, n) in T.items(): out[k + '/rgb'], out[k + '/a'], out[k + '/n'] = rgb, a, n
    np.savez_compressed(os.path.join(BUILD, 'squirrel_cards.npz'), **out); from PIL import Image
    W = 640; sheet = np.zeros((560, W, 3)) + .18; x = y = 4; rh = 0
    for k, (rgb, a, n) in T.items():
        h, w = a.shape
        if x + w + 4 > W: x = 4; y += rh + 4; rh = 0
        sheet[y:y + h, x:x + w] = sheet[y:y + h, x:x + w] * (1 - a[..., None]) + rgb * a[..., None]; x += w + 4; rh = max(rh, h)
    Image.fromarray((fur.srgb(sheet) * 255 + .5).astype(np.uint8)).resize((W * 2, 1120), 0).save(os.path.join(BUILD, 'cards.png'))

if __name__ == '__main__': main()
