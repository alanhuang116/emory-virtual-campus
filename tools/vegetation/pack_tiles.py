"""Pack the baked twig and bough tiles into two KTX2 texture arrays.

  leaf.ktx2   512 x 512 x L, sRGB, RGBA   albedo x inner occlusion, alpha
  leafn.ktx2  256 x 256 x L, linear       normal.x in RGB, normal.y in A

Twigs get a layer each, boughs (seen from farther away) share a layer in 2 x 2 cells, loose leaves in 4 x 4 cells.
Mip levels are made here because alpha-tested foliage thins out with ordinary mipmaps: every level is rescaled so
that the share of texels above the 0.5 threshold stays what it was at full size.

  python -I -X utf8 tools/vegetation/pack_tiles.py [--quality 160]
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC, OUT, WORK = (os.path.join(ROOT, *p.split('/')) for p in ('.cache/vegetation/tiles', 'public/assets/vegetation', '.cache/vegetation/pack'))
SPR = os.path.join(ROOT, '.cache', 'vegetation', 'sprites')
TOKTX = os.path.join(ROOT, '.cache', 'tools', 'ktx', 'app', 'bin', 'toktx.exe')
N, LEVELS = 512, 7

TWIGS = ['white_oak_0', 'white_oak_1', 'willow_oak_0', 'red_maple_0', 'red_maple_1', 'tulip_0', 'sweetgum_0', 'beech_0', 'magnolia_0', 'magnolia_1', 'dogwood_0', 'crape_0', 'cherry_0', 'holly_0', 'cedar_0',
         'pine_0', 'pine_1', 'dogwood_bloom_0', 'crape_bloom_0', 'cherry_bloom_0', 'bare_oak_0', 'bare_fine_0', 'bare_small_0', 'bare_crape_0', 'box_0', 'box_1', 'azalea_0', 'azalea_bloom_0', 'laurel_0', 'laurel_1', 'dwarf_0', 'ivy_0']
BOUGHS = ['b_white_oak_0', 'b_white_oak_1', 'b_willow_oak_0', 'b_willow_oak_1', 'b_red_maple_0', 'b_red_maple_1', 'b_tulip_0', 'b_tulip_1', 'b_sweetgum_0', 'b_sweetgum_1', 'b_beech_0', 'b_beech_1', 'b_magnolia_0', 'b_magnolia_1',
          'b_pine_0', 'b_pine_1', 'b_dogwood_0', 'b_crape_0', 'b_cherry_0', 'b_holly_0', 'b_cedar_0', 'b_cedar_1', 'b_dogwood_bloom_0', 'b_crape_bloom_0', 'b_cherry_bloom_0', 'b_bare_oak_0', 'b_bare_oak_1', 'b_bare_fine_0', 'b_bare_small_0', 'b_bare_crape_0', 'b_dogwood_1', 'b_holly_1']

srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.maximum(x, 1e-8) ** (1 / 2.4) - 0.055)
lin = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
half = lambda a: (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4


def resize(a, n):
    while a.shape[0] >= 2 * n: a = half(a)
    return a if a.shape[0] == n else cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA)


def tile(name):
    z = np.load(os.path.join(SRC, name + '.npz')); a = z['a'].astype(np.float32); occ = z['occ'].astype(np.float32); alb = z['alb'].astype(np.float32); ident = z['id'].astype(np.float32)
    # light and shade between the leaves, baked with a sun over the outer end of the twig. Photographs of crowns have this grain at every
    # distance: a few bright leaves, most of the others dark. Close up the shadow maps draw part of it, so there it is weaker.
    m = a > 0.5; pat = 0.26 * occ + z['sun'].astype(np.float32); pat *= 0.8 / max(float(pat[m].mean()), 1e-3); soft = alb * 0.8; alb = alb * pat[..., None]
    nrm = z['n'].astype(np.float32); nrm[nrm[..., 2] < 0] *= -1  # leaves seen from below face the viewer all the same
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True) + 1e-6
    leaf = ident[..., 0] > 0.2; m = leaf & (a > 0.5); lum = alb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    return dict(name=name, alb=alb, soft=soft, a=a, n=nrm, size=float(z['size']), cover=float((a > 0.5).mean()), lum=float(lum[m].mean()) if m.any() else float(lum[a > 0.5].mean()), rgb=[float(v) for v in (alb[m].mean(0) if m.any() else alb[a > 0.5].mean(0))])


SINGLES = [  # loose leaves for the lawn, 4 x 4 cells: sprite name, tint relative to its own mean (linear albedo it should have)
    'oak', 'oak2', 'maple', 'maple2', 'tulip_0', 'tulip_2', 'gum_0', 'gum_2', 'willow', 'beech', 'needles', 'clover', 'dogwood_bract', 'cherry_petal', 'azalea_petal', 'daisy']


def is_fine(name):
    """Needles, blades and bare twigs are thinner than a texel: they keep their true alpha and the shader draws them as a veil."""
    n = name.removeprefix('b_'); return n.startswith(('pine', 'bare', 'liriope'))


def cover_scale(a, want):
    if want <= 0: return 1.0
    lo, hi = 0.3, 6.0
    for _ in range(18):
        k = (lo + hi) / 2
        if (np.minimum(a * k, 1) > 0.5).mean() < want: lo = k
        else: hi = k
    return (lo + hi) / 2


def bleed(rgb, a):
    """Fill transparent texels with the nearest foliage colour, coarse to fine."""
    levels = [(rgb * a[..., None], a)]
    while levels[-1][1].shape[0] > 1: levels.append((half(levels[-1][0]), half(levels[-1][1])))
    out = levels[-1][0] / max(float(levels[-1][1].max()), 1e-6)
    for c, w in reversed(levels[:-1]):
        up = np.repeat(np.repeat(out, 2, 0), 2, 1); k = np.clip(w * 4, 0, 1)[..., None]; out = up * (1 - k) + k * c / np.maximum(w, 1e-4)[..., None]
    return out


def strength(mm):
    """Share of the baked light pattern by the size of a texel in millimetres."""
    return float(np.interp(np.log2(max(mm, 0.5)), [1.5, 3.8], [0.5, 1.0]))
def gain(mm):
    """Extra contrast where a texel averages over several leaves."""
    return float(np.interp(np.log2(max(mm, 0.5)), [2.6, 4.0, 5.0, 6.0, 7.0], [1.0, 1.3, 1.7, 2.1, 2.3]))


def crisp(rgb, a, g):
    """Sun and shade between neighbouring leaves is lost when a texel covers several of them; put that contrast back into the small mips."""
    if g <= 1 or rgb.shape[0] < 4: return rgb
    s = max(rgb.shape[0] * 0.07, 0.8); b = lambda x: cv2.GaussianBlur(x.astype(np.float32), (0, 0), s, borderType=cv2.BORDER_REFLECT); w = b(a) + 1e-4; m = b(rgb * a[..., None]) / w[..., None]; return np.clip(m + (rgb - m) * g, m * 0.12, m * 3.2)


def cells_of(t, cells):
    """Mip chain of one tile at N / cells pixels: list of (rgb linear, alpha, normal)."""
    n = N // cells; a = resize(t['a'], n); pm = resize(t['alb'] * t['a'][..., None], n); ps = resize(t.get('soft', t['alb']) * t['a'][..., None], n); mm = max(t['size'], 0.05) * 1000 / n; nm = resize(t['n'] * t['a'][..., None], n); loose = cells == 4; cov = (t['a'] > 0.5).mean(); out = []
    for l in range(LEVELS):
        k = cover_scale(a, cov) if loose else 1.0; al = np.clip(a * k, 0, 1); s = strength(mm * 2 ** l); g = 1.0 if loose else gain(mm * 2 ** l); rgb = bleed(crisp((pm * s + ps * (1 - s)) / np.maximum(a, 1e-4)[..., None], np.clip(a, 0, 1), g), np.clip(a, 0, 1)); q = bleed(nm / np.maximum(a, 1e-4)[..., None], np.clip(a, 0, 1)); q[..., :2] *= g; out.append((rgb, al, q))
        if a.shape[0] > 1: a, pm, ps, nm = half(a), half(pm), half(ps), half(nm)
    return out


def single(name):
    f = SINGLE_SRC[name]; im = cv2.imread(os.path.join(SPR, f + '.png'), cv2.IMREAD_UNCHANGED)
    if im is None: raise SystemExit(f'missing sprite {f}')
    im = im.astype(np.float32) / 255; nf = os.path.join(SPR, f + '_n.png'); n = cv2.imread(nf, cv2.IMREAD_UNCHANGED) if os.path.exists(nf) else None
    a = im[..., 3]; rgb = lin(im[..., 2::-1]).astype(np.float32); nn = (n[..., 2::-1].astype(np.float32) / 127.5 - 1) if n is not None else np.dstack([np.zeros_like(a)] * 2 + [np.ones_like(a)]).astype(np.float32)
    pad = 24; q = 512 - 2 * pad; c = lambda x: cv2.copyMakeBorder(cv2.resize(x, (q, q), interpolation=cv2.INTER_AREA), pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
    A = c(a); m = A > 0.5; C = c(rgb * a[..., None]) / np.maximum(A, 1e-3)[..., None]
    return dict(name='s_' + name, alb=C.astype(np.float32), a=A, n=c(nn), size=0.0, cover=float(m.mean()), lum=float((C[m] @ np.array([0.2126, 0.7152, 0.0722])).mean()), rgb=[float(v) for v in C[m].mean(0)])


SINGLE_SRC = {}


def pick_singles():
    """Choose sprites by species set (see sprites.py) and fall back to the drawn outlines."""
    names = {os.path.splitext(f)[0] for f in os.listdir(SPR) if f.endswith('.png') and not f.endswith('_n.png')}
    want = {'oak': 'LeafSet012_0', 'oak2': 'LeafSet012_3', 'maple': 'LeafSet028_0', 'maple2': 'LeafSet028_3', 'willow': 'LeafSet013_0', 'beech': 'LeafSet014_1'}
    for s in SINGLES:
        c = want.get(s, s)
        if c in names: SINGLE_SRC[s] = c


def main():
    q = int(sys.argv[sys.argv.index('--quality') + 1]) if '--quality' in sys.argv else 225
    os.makedirs(OUT, exist_ok=True); os.makedirs(WORK, exist_ok=True)
    for f in os.listdir(WORK): os.remove(os.path.join(WORK, f))
    with ThreadPoolExecutor(12) as ex: tw, bo = list(ex.map(tile, TWIGS)), list(ex.map(tile, BOUGHS))
    sing = make_singles()
    layers = [[t] for t in tw] + [bo[i:i + 4] for i in range(0, len(bo), 4)] + [sing[i:i + 16] for i in range(0, len(sing), 16)]
    info, jobs = [], []
    for L, ts in enumerate(layers):
        g = 1 if len(ts) == 1 else 2 if len(ts) <= 4 else 4
        for i, t in enumerate(ts): info.append(dict(name=t['name'], layer=L, uv=[(i % g) / g, (i // g) / g, 1 / g], size=round(t['size'], 4), cover=round(t['cover'], 4), lum=round(t['lum'], 5), rgb=[round(v, 5) for v in t['rgb']], fine=int(is_fine(t['name']))))
        jobs.append((L, ts, g))

    def work(j):
        L, ts, g = j; ch = [cells_of(t, g) for t in ts]
        for l in range(LEVELS):
            n = N >> l; c = max(n // g, 1); C, A, Q = np.zeros((n, n, 3), np.float32), np.zeros((n, n), np.float32), np.zeros((n, n, 3), np.float32); C[:] = np.mean([t['rgb'] for t in ts], 0); Q[..., 2] = 1
            for i, m in enumerate(ch):
                y, x = (i // g) * c, (i % g) * c; C[y:y + c, x:x + c], A[y:y + c, x:x + c], Q[y:y + c, x:x + c] = (v[:c, :c] for v in m[l])
            im = np.dstack([srgb(np.clip(C, 0, 1))[..., ::-1], A]); cv2.imwrite(os.path.join(WORK, f'c_{L:03d}_{l}.png'), np.round(im * 255).astype(np.uint8))
            if l:
                Q /= np.linalg.norm(Q, axis=2, keepdims=True) + 1e-6; e = np.clip(Q * 0.5 + 0.5, 0, 1); cv2.imwrite(os.path.join(WORK, f'n_{L:03d}_{l - 1}.png'), np.round(np.dstack([e[..., 0], e[..., 0], e[..., 0], e[..., 1]]) * 255).astype(np.uint8))
    with ThreadPoolExecutor(12) as ex: list(ex.map(work, jobs))
    json.dump(dict(layers=len(layers), tiles=info), open(os.path.join(ROOT, '.cache', 'vegetation', 'tiles.json'), 'w'), indent=1)

    def enc(pre, out, levels, oetf, ql):
        lst = os.path.join(WORK, pre + '.txt'); open(lst, 'w', newline='\n').write('\n'.join(os.path.join(WORK, f'{pre}_{L:03d}_{l}.png') for L in range(len(layers)) for l in range(levels)))
        r = subprocess.run([TOKTX, '--t2', '--layers', str(len(layers)), '--mipmap', '--levels', str(levels), '--assign_oetf', oetf, '--target_type', 'RGBA', '--encode', 'etc1s', '--clevel', '3', '--qlevel', str(ql), '--threads', '12', os.path.join(WORK, out), '@' + lst], capture_output=True, text=True)
        if r.returncode: raise SystemExit(r.stderr[-2000:] + r.stdout[-500:])
        os.replace(os.path.join(WORK, out), os.path.join(OUT, out))  # in one step: somebody may be loading it
        print(out, len(layers), 'layers', os.path.getsize(os.path.join(OUT, out)) // 1024, 'KB')
    with ThreadPoolExecutor(2) as ex: list(ex.map(lambda a: enc(*a), [('c', 'leaf.ktx2', LEVELS, 'srgb', q), ('n', 'leafn.ktx2', LEVELS - 1, 'linear', max(q - 50, 60))]))


def make_singles():
    pick_singles(); miss = [s for s in SINGLES if s not in SINGLE_SRC]
    if miss: print('no sprite for', miss, '(drawn instead)')
    return [single(s) if s in SINGLE_SRC else drawn(s) for s in SINGLES]


def drawn(name):
    """Clover leaf, daisy: small things that no leaf set contains."""
    n, S = 512, 4; m = n * S; im = np.zeros((m, m, 3), np.float32); a = np.zeros((m, m), np.float32); r = np.random.default_rng(5); yy, xx = np.mgrid[0:m, 0:m].astype(np.float32) / m - 0.5
    if name == 'clover':
        for k in range(3):
            t = np.pi / 2 + k * 2 * np.pi / 3; u = xx * np.cos(t) - yy * np.sin(t); v = xx * np.sin(t) + yy * np.cos(t); d = ((u - 0.205) / 0.2) ** 2 + (v / (0.115 + 0.30 * np.clip(u, 0, 0.4) * 0.55)) ** 2 + 1.6 * np.clip(u - 0.36, 0, 1) * np.exp(-(v / 0.03) ** 2) * 8
            hit = d < 1; band = np.exp(-(((u - 0.24 + 0.9 * np.abs(v)) / 0.022) ** 2)); rib = np.exp(-(v / 0.004) ** 2) * 0.35; col = np.array([0.045, 0.115, 0.028]) * (1 + 0.8 * band + rib + 0.35 * (v > 0))[..., None]; im[hit] = col[hit]; a[hit] = 1
    elif name == 'daisy':
        for k in range(17):
            t = k * 2 * np.pi / 17 + r.normal(0, 0.05); u = xx * np.cos(t) - yy * np.sin(t); v = xx * np.sin(t) + yy * np.cos(t); hit = ((u - 0.26) / 0.19) ** 2 + (v / 0.042) ** 2 < 1; im[hit] = np.array([0.72, 0.72, 0.70]) * (0.8 + 0.2 * r.random()); a[hit] = 1
        hit = xx * xx + yy * yy < 0.115 ** 2; im[hit] = [0.62, 0.36, 0.02]; a[hit] = 1
    elif name == 'needles':
        for k in range(9):
            x0, y0, t, l = r.uniform(-0.12, 0.12), r.uniform(-0.12, 0.12), r.uniform(0, np.pi), 0.42; u = (xx - x0) * np.cos(t) + (yy - y0) * np.sin(t); v = -(xx - x0) * np.sin(t) + (yy - y0) * np.cos(t) + 0.25 * u * u; hit = (np.abs(u) < l) & (np.abs(v) < 0.0075); im[hit] = np.array([0.21, 0.10, 0.035]) * r.uniform(0.7, 1.3); a[hit] = 1
    d = lambda x: cv2.resize(x, (n, n), interpolation=cv2.INTER_AREA); A = d(a); C = d(im * a[..., None]) / np.maximum(A, 1e-3)[..., None]; M = A > 0.5
    return dict(name='s_' + name, alb=C, a=A, n=np.dstack([np.zeros((n, n))] * 2 + [np.ones((n, n))]).astype(np.float32), size=0.0, cover=float(M.mean()), lum=float((C[M] @ np.array([0.2126, 0.7152, 0.0722])).mean()), rgb=[float(v) for v in C[M].mean(0)])


main()
