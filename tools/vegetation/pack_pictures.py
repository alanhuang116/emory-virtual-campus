"""Photographs of the plant models (tools/vegetation/pictures.mjs) -> two picture sheets of distant plants, one for the year and one for the winter, and their table.

    python -I -X utf8 tools/vegetation/pack_pictures.py [--scale 10] [--out folder]

Both sheets have the same places, so the game needs only one of them at a time. Each comes twice: `_half` (without the largest level) for the first picture of the campus, the whole one follows when the visitor is walking. A tree reaches down to its lowest leaves; its trunk is drawn by the shader (src/world/vegetation/far.ts) and taken out of the picture where the crown begins. A pixel holds
  colour  square root of 0.4 x (brightness of the leaves here / mean of the species) x (light from above that gets here / mean of the picture)
  alpha   how much of the pixel is covered
Trees also have a view from straight above (4 pixels per metre, north side last, alpha only) for the map of the sun. `far.json` has per model:
  [lowest and highest point of the picture (m, as grown), half width (m), size of a view (pixels), place of the first of the four views, trunk where the crown begins: x, z, radius, place and size of the view from above or -1, -1, 0, height from which on the trunk is in the picture itself].
"""
import gzip, json, os, shutil, subprocess, sys
import cv2
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); PICS = os.path.join(ROOT, '.cache', 'vegetation', 'pics'); WORK = os.path.join(ROOT, '.cache', 'vegetation', 'packf'); TOKTX = os.path.join(ROOT, '.cache', 'tools', 'ktx', 'app', 'bin', 'toktx.exe')
arg = lambda k, d: type(d)(sys.argv[sys.argv.index('--' + k) + 1]) if '--' + k in sys.argv else d
SCALE, ABOVE, VIEWS, WIDE, LEVELS, PAD = arg('scale', 10.0), 4, 4, 2048, 6, 1.03
OUT = arg('out', os.path.join(ROOT, 'public', 'assets', 'vegetation')); QUALITY = arg('q', 160)
SUN, FLAT, LEAF, CRISP = arg('sun', .7), arg('flat', .65), arg('leaf', .8), arg('crisp', .8)  # share of the sun in the light among the leaves, how much of the large gradient goes, contrast of the leaves, how much of the finest contrast is given back that the size of a pixel takes away
STEMS = {'crape'}  # several stems: the picture goes down to the ground


def load(name):
    b = np.fromfile(os.path.join(PICS, name + '.bin'), np.uint8); w, h = np.frombuffer(b[:8].tobytes(), np.uint32); return b[8:].reshape(h, w, 8)[::-1].astype(np.float32) / 255


def trunks(models):
    """Place and radius of every trunk at a height, from the wood records (tools/vegetation/build.mjs)."""
    raw = np.frombuffer(gzip.decompress(open(os.path.join(ROOT, 'public', 'assets', 'vegetation', 'models.bin.gz'), 'rb').read()), np.uint32).reshape(-1, 8); out = []
    for m in models:
        r = raw[m['wood0']:m['wood0'] + (m['tubes'] + m['ribbons']) * 16]; r = r[(r[:, 3] != 0) & ((r[:, 6] >> 24) & 1 == 1)]; E, Y = m['E'], m['Y']; X = lambda v: ((v & 65535) / 65535 - .5) * 2 * E; H = lambda v: (v & 65535) / 65535 * Y - 1
        a = np.c_[X(r[:, 0]), H(r[:, 0] >> 16), X(r[:, 1])]; b = np.c_[X(r[:, 1] >> 16), H(r[:, 2]), X(r[:, 2] >> 16)]; out.append((a, b, (r[:, 3] & 65535) / 65535 * 2, (r[:, 3] >> 16) / 65535 * 2))
    return out


def trunk_at(t, y):
    a, b, ra, rb = t; best = None
    for p, q, r0, r1 in zip(a, b, ra, rb):
        if min(p[1], q[1]) <= y <= max(p[1], q[1]) and (best is None or r0 > best[2]): k = (y - p[1]) / max(q[1] - p[1], 1e-6) if q[1] != p[1] else 0; c = p + (q - p) * k; best = (float(c[0]), float(c[2]), float(r0 + (r1 - r0) * k))
    return best or (0.0, 0.0, 0.0)


def fill(v, a):
    """Carry the colour out into the empty pixels, so that nothing dark or bright bleeds in at the edge of a leaf."""
    P, W = [v * a], [a]
    while min(P[-1].shape) > 1: s = P[-1].shape; h, w = (s[0] + 1) // 2 * 2, (s[1] + 1) // 2 * 2; p = np.pad(P[-1], ((0, h - s[0]), (0, w - s[1]))); q = np.pad(W[-1], ((0, h - s[0]), (0, w - s[1]))); P.append((p[::2, ::2] + p[1::2, ::2] + p[::2, 1::2] + p[1::2, 1::2]) / 4); W.append((q[::2, ::2] + q[1::2, ::2] + q[::2, 1::2] + q[1::2, 1::2]) / 4)
    x = P[-1] / np.maximum(W[-1], 1e-6)
    for p, q in zip(P[-2::-1], W[-2::-1]): x = cv2.resize(x, (p.shape[1], p.shape[0]), interpolation=cv2.INTER_LINEAR).reshape(p.shape); k = np.clip(q * 4, 0, 1); x = np.where(q > 0, p / np.maximum(q, 1e-6), 0) * k + x * (1 - k)
    return x


def lowest(m, states):
    """Height of the lowest leaves (of a bare tree: twigs beside the trunk) in the four pictures."""
    out = []
    for st in states:
        for v in range(VIEWS):
            q = load(f"{m['id']}_{st}_{v}"); px, H = 24, q.shape[0]; top = m['hb'] * .5 + H / px / 2; leafy = np.maximum(q[..., 0] - q[..., 4], 0).sum(1) / px if st == 'leaf' else np.zeros(H); r = np.flatnonzero(leafy > .06)
            if len(r): out.append(top - (r[-1] + 1) / px)
    return min(out) if out else 0.0


def without_trunk(q, m, y0, t, v):
    """Takes the trunk out of a picture below the crown, where the shader draws it: `t` = its wood, `v` = number of the view."""
    h, w = q.shape[:2]; hi = m['hb'] * (.5 + PAD / 2); half = m['rb'] * PAD; a = v * np.pi / 4; x = (np.arange(w) + .5) / w * 2 * half - half; end = m['b8'] * m['H']
    for r in range(h):
        y = hi - (r + .5) * (hi - y0) / h; k = np.clip((end * 1.10 - y) / (end * .25), 0, 1)
        if k > 0: tx, tz, tr = trunk_at(t, y); c = tx * np.sin(a) - tz * np.cos(a); near = np.clip(1.6 - np.abs(x - c) / max(tr * 1.15 + half / w, 1e-3) * .8, 0, 1); wood = q[r, :, 4] / np.maximum(q[r, :, 0], 1e-3); q[r] *= (1 - k * near * np.clip(wood * 1.6 - .3, 0, 1))[:, None]
    return q


def view(name, m, y0, w, h):
    q = load(name); px = 24 if m['kind'] == 'tree' else 64; H = q.shape[0]; top = m['hb'] * .5 + H / px / 2; hi = m['hb'] * .5 + m['hb'] * PAD / 2
    r0, r1 = (top - hi) * px, (top - y0) * px; W = 2 * m['rb'] * PAD * px; c0 = (q.shape[1] - W) / 2
    M = np.float32([[w / W, 0, -c0 * w / W], [0, h / (r1 - r0), -r0 * h / (r1 - r0)]])
    # mean over the area of every new pixel: enlarge a whole number of times, then average
    k = 4; big = cv2.warpAffine(q[..., :4], np.float32(np.diag([k, k]) @ M), (w * k, h * k), flags=cv2.INTER_LINEAR); big2 = cv2.warpAffine(q[..., 4:], np.float32(np.diag([k, k]) @ M), (w * k, h * k), flags=cv2.INTER_LINEAR)
    f = lambda b: b.reshape(h, k, w, k, 4).mean((1, 3)); return np.concatenate([f(big), f(big2)], 2)


def shade(q, r):
    """Brightness of a picture: leaves times the light among them. How the crown as a whole turns from light to dark is taken out by most, the shader adds that for the sun of the moment. r = radius of the crown in pixels."""
    a = q[..., 0]; k = np.maximum(a, 1e-3); lum, sun, sky = q[..., 1] / k, q[..., 2] / k, q[..., 3] / k; mean = lambda x: (x * a).sum() / a.sum(); light = SUN * sun / mean(sun) + (1 - SUN) * sky / mean(sky)
    b = lambda x: cv2.GaussianBlur(x, (0, 0), max(1.0, r * .38)); wide = b(light * a) / np.maximum(b(a), 1e-3); light = light / np.maximum(wide / mean(light), .05) ** FLAT; lum = np.power(np.clip(lum / mean(lum), 0, 4), LEAF); v = lum * light
    for s in (1.0, 2.5): v = v * np.clip(v / np.maximum(cv2.GaussianBlur(v * a, (0, 0), s) / np.maximum(cv2.GaussianBlur(a, (0, 0), s), 1e-3), 1e-3), .2, 3) ** (CRISP * (1 if s < 2 else .5))
    return .4 * v / mean(v), a


def above(name, m, n):
    """Cover seen from straight above, the southern edge first."""
    a = load(name)[::-1, :, 0]; W = 2 * m['rb'] * PAD * 12; k = 4; c = (a.shape[1] - W) / 2; f = n / W; M = np.float32([[f, 0, -c * f], [0, f, -c * f]]); return cv2.warpAffine(a, np.float32(np.diag([k, k]) @ M), (n * k, n * k), flags=cv2.INTER_LINEAR).reshape(n, k, n, k).mean((1, 3))


def encode(name, levels, what):
    lst, to, tmp = os.path.join(WORK, name + '.txt'), os.path.join(OUT, name + '.ktx2'), os.path.join(WORK, name + '.ktx2'); open(lst, 'w', newline='\n').write('\n'.join(levels))
    r = subprocess.run([TOKTX, '--t2', '--mipmap', '--levels', str(len(levels)), '--assign_oetf', 'linear', '--target_type', 'RGBA', '--encode', 'etc1s', '--clevel', '3', '--qlevel', str(QUALITY), '--threads', '8', tmp, '@' + lst], capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stderr[-2000:] + r.stdout[-500:])
    shutil.move(tmp, to); print(f'{name}.ktx2: {what}, {os.path.getsize(to) / 1e6:.2f} MB')


def main():
    J = json.load(open(os.path.join(PICS, 'pics.json'), encoding='utf8')); M = J['models']; D = json.load(open(os.path.join(ROOT, 'public', 'assets', 'vegetation', 'models.json'), encoding='utf8'))['models']; T = trunks(D); os.makedirs(WORK, exist_ok=True)
    for f in os.listdir(WORK): os.remove(os.path.join(WORK, f))
    rows, parts, bare = [], [], {p['model'] for p in J['pictures'] if p['state'] == 'bare'}
    for i, m in enumerate(M):
        tree = m['kind'] == 'tree'; y0 = 0.0
        if tree and m['low'] * m['H'] > 0.8 and m['sp'] not in STEMS: y0 = max(lowest(m, ('leaf',)) - .10, .4)
        s = SCALE * min(1.0, max(.72, 8 / m['rc'])) if tree else 2.8 * SCALE; w = int(np.ceil(2 * m['rb'] * PAD * s / 4) * 4); hi = m['hb'] * (.5 + PAD / 2); h = int(np.ceil((hi - y0) * s / 4) * 4); end = max(m['b8'] * m['H'], y0 + .4) if y0 > 0 else 0.0; tx, tz, tr = trunk_at(T[i], end) if y0 > 0 else (0, 0, 0); n = int(np.ceil(2 * m['rb'] * PAD * ABOVE / 4) * 4) if tree else 0
        rows.append([round(y0, 3), round(hi, 3), round(m['rb'] * PAD, 3), w, h, 0, 0, round(tx, 3), round(tz, 3), round(tr, 4), -1, -1, n, round(end, 3)]); side, top = {}, {}
        for st in ('leaf', 'bare') if i in bare else ('leaf',):
            V = [view(f"{m['id']}_{st}_{v}", m, y0, w, h) for v in range(VIEWS)]; V = [shade(without_trunk(q, m, y0, T[i], v) if y0 > 0 else q, s * m['rc']) for v, q in enumerate(V)]; v, a = (np.concatenate([p[j] for p in V], 1) for j in (0, 1)); side[st] = (fill(v, a), a)
            if n: a = above(f"{m['id']}_{st}_4", m, n); top[st] = (np.full_like(a, .4), a)
        parts.append((h, w * VIEWS, i, 5, side)); parts += [(n, n, i, 10, top)] if n else []
    parts.sort(key=lambda t: (-t[0], -t[1])); shelves, high = [], 0
    for h, w, i, at, _ in parts:
        for s in shelves:
            if s[1] + w <= WIDE and h <= s[2]: x, y = s[1], s[0]; s[1] += w; break
        else: x, y = 0, high; shelves.append([high, w, h]); high += h
        rows[i][at:at + 2] = [x, y]
    high = int(np.ceil(high / 64) * 64); os.makedirs(OUT, exist_ok=True)
    for st in ('leaf', 'bare'):
        C, A = np.zeros((high, WIDE), np.float32), np.zeros((high, WIDE), np.float32); names = []
        for h, w, i, at, q in parts: x, y = rows[i][at:at + 2]; C[y:y + h, x:x + w], A[y:y + h, x:x + w] = q.get(st, q['leaf'])
        for l in range(LEVELS):
            g = np.round(np.sqrt(np.clip(C, 0, 1)) * 255).astype(np.uint8); cv2.imwrite(os.path.join(WORK, f'{st}_{l}.png'), np.dstack([g, g, g, np.round(np.clip(A, 0, 1) * 255).astype(np.uint8)])); names.append(os.path.join(WORK, f'{st}_{l}.png'))
            f = lambda x: (x[::2, ::2] + x[1::2, ::2] + x[::2, 1::2] + x[1::2, 1::2]) / 4; P, W = f(C * np.maximum(A, 1e-3)), f(np.maximum(A, 1e-3)); C = P / W; A = f(A)
        encode(f'far_{st}', names, f'{WIDE} x {high}'); encode(f'far_{st}_half', names[1:], 'half as wide')
    json.dump({'size': [WIDE, high], 'models': rows}, open(os.path.join(OUT, 'far.json'), 'w', encoding='utf8', newline='\n'), separators=(',', ':'))


if __name__ == '__main__': main()
