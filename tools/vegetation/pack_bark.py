"""Bark scans (CC0) -> two arrays, bark (sRGB albedo x cavity, height in A) and barkn (normal x in RGB, y in A), as PNG levels; encode.py makes the KTX2 files of them.

Each scan is brought to the mean colour that the species has in the Georgia Piedmont, large colour patches are flattened
(they would show as repeats up a trunk) and moss saturation is reduced.   python -I -X utf8 tools/vegetation/pack_bark.py
"""
import glob, json, os, subprocess, sys
import cv2, numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); SRC = os.path.join(ROOT, '.cache', 'vegetation', 'src'); OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'public', 'assets', 'vegetation'); WORK = os.path.join(ROOT, '.cache', 'vegetation', 'packb')
N, LEVELS = 512, 8
# name, scan, mean linear albedo, metres across one repeat, saturation kept, contrast, normal strength, depth of the furrows in metres, options:
# flat = how much of the large patches is taken out, cav = strength of the dark furrows, top = brightest value kept relative to the mean, turn = lay the scan on its side, ramp = colours from dark to light patches,
# wave = pixels of the widest bumps in the height, dark = share of the height that comes from the dark lines of the picture (where the scan holds only a coarse height)
BARK = [('white_oak', 'ph_bark_willow_02', (.225, .205, .175), 1.15, .7, .95, 1.0, .016, dict(top=2.3)), ('dark_oak', 'Bark002', (.150, .132, .110), .95, .5, 1.25, 1.2, .022, dict(wave=14, dark=.55)), ('maple', 'Bark007', (.215, .202, .180), .85, .35, 1.0, 1.0, .010, {}), ('tulip', 'Bark012', (.190, .172, .145), .85, .35, 1.25, 1.2, .018, {}),
        ('pine', 'ph_pine_bark', (.172, .124, .092), 1.7, .55, 1.15, 1.15, .018, dict(top=2.0)), ('smooth', 'ph_chinese_hackberry_bark', (.245, .235, .208), 1.25, .22, .80, .55, .003, dict(cav=.35, flat=.75, top=2.0)), ('cherry', 'ph_sakura_bark', (.140, .102, .080), .6, .7, 1.0, 1.0, .004, dict(cav=.5)),
        ('dogwood', 'ph_japanese_camphor_bark', (.165, .140, .115), .5, .4, 1.35, 1.2, .007, {}), ('crape', 'Bark009', (.355, .270, .195), .75, 1., 1., .45, .002, dict(turn=True, cav=.3, flat=.55, ramp=[(.200, .135, .088), (.300, .212, .145), (.395, .305, .222), (.520, .435, .335)])), ('cedar', 'ph_chinese_cedar_bark', (.160, .108, .078), .8, .7, 1.3, 1.1, .010, {})]
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-8) ** (1 / 2.4) - .055); lin = lambda x: ((x + .055) / 1.055) ** 2.4


def load(d, kinds, flag=cv2.IMREAD_COLOR):
    for k in kinds:
        f = glob.glob(os.path.join(SRC, d, k))
        if not f: continue
        im = cv2.imread(f[0], flag).astype(np.float32); h, w = im.shape[:2]
        if h > w:  # a tall scan: its upper square, faded over to what follows below so that it still repeats
            b = w // 5; k = np.linspace(0, 1, b, dtype=np.float32).reshape((b,) + (1,) * (im.ndim - 1)); top = im[:w].copy(); top[:b] = im[w:w + b] * (1 - k) + im[:b] * k; im = top
        return cv2.resize(im, (N, N), interpolation=cv2.INTER_AREA) / 255
    return None


os.makedirs(WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True); info = []; sheet = []
for i, (name, d, rgb, w, sat, con, ns, relief, o) in enumerate(BARK):
    c = lin(load(d, ['Diffuse.jpg', '*_Color.jpg'])[..., ::-1]); n = load(d, ['nor_gl.jpg', '*_NormalGL.jpg'])[..., ::-1] * 2 - 1; ao = load(d, ['AO.jpg', '*_AmbientOcclusion.jpg'], cv2.IMREAD_GRAYSCALE); h = load(d, ['Displacement.jpg', '*_Displacement.jpg'], cv2.IMREAD_GRAYSCALE)
    if o.get('turn'): c, ao, h = (np.ascontiguousarray(np.rot90(x)) if x is not None else None for x in (c, ao, h)); n = np.rot90(n); n = np.dstack([-n[..., 1], n[..., 0], n[..., 2]]).astype(np.float32)
    wrap = lambda x, s: cv2.GaussianBlur(np.tile(x, (3, 3) + (1,) * (x.ndim - 2)), (0, 0), s)[N:2 * N, N:2 * N]
    low = wrap(c, 45); c = c / np.maximum(low, .01) ** o.get('flat', .85); c /= c.mean((0, 1))
    if 'ramp' in o: l = wrap(c.mean(2), .7); q = np.interp(l, np.percentile(l, [2, 22, 60, 97]), [0, 1, 2, 3]); R = np.array(o['ramp'], np.float32); c = np.dstack([np.interp(q, [0, 1, 2, 3], R[:, k]) for k in range(3)]) * (c.mean(2, keepdims=True) / np.maximum(wrap(c.mean(2), 5), .05)[..., None]) ** .5; c = (c / c.mean((0, 1))).astype(np.float32)
    g = c.mean(2, keepdims=True); c = np.maximum(g + (c - g) * sat, .02) ** con; c *= np.minimum(1, o.get('top', 9) / c.mean(2, keepdims=True))
    f = o.get('cav', 1); cav = np.ones((N, N), np.float32) if ao is None else 1 - f * .65 * (1 - ao)
    span = lambda x: np.clip((x - np.percentile(x, 1.5)) / (np.percentile(x, 98.5) - np.percentile(x, 1.5) + 1e-6), 0, 1); k = o.get('dark', 0); H = span(h - wrap(h, o.get('wave', 60))); H = H if not k else span(H * (1 - k) + span(wrap(g[..., 0], 1.2) - wrap(g[..., 0], 14)) * k)
    H = wrap(H.astype(np.float32), .8) if relief >= .005 else np.full((N, N), .5, np.float32); cav *= 1 + f * (np.clip(1 + 1.6 * (wrap(h, 1.0) - wrap(h, 14)) / (h.std() * 3 + 1e-3), .45, 1.25) - 1)
    c = c * cav[..., None]; c = c / c.mean((0, 1)) * np.array(rgb, np.float32); n[..., :2] *= ns; n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-6
    im = np.round(srgb(np.clip(c, 0, 1)) * 255).astype(np.uint8)[..., ::-1]; m = c; hh = H
    for l in range(LEVELS):  # box mips keep the wrap-around seamless
        k = n / (np.linalg.norm(n, axis=2, keepdims=True) + 1e-6) * .5 + .5; cv2.imwrite(os.path.join(WORK, f'c{i}_{l}.png'), np.round(np.dstack([srgb(np.clip(m, 0, 1))[..., ::-1], hh]) * 255).astype(np.uint8)); cv2.imwrite(os.path.join(WORK, f'n{i}_{l}.png'), np.round(np.dstack([k[..., 0]] * 3 + [k[..., 1]]) * 255).astype(np.uint8))
        m, n, hh = ((x[0::2, 0::2] + x[1::2, 0::2] + x[0::2, 1::2] + x[1::2, 1::2]) / 4 for x in (m, n, hh))
    sheet.append(np.vstack([im, cv2.cvtColor(np.round(H * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)])); info.append(dict(name=name, layer=i, width=w, rgb=rgb, relief=relief)); print(f'{name:10s} mean height {H.mean():.2f}')
json.dump(info, open(os.path.join(ROOT, '.cache', 'vegetation', 'bark.json'), 'w'), indent=1); cv2.imwrite(os.path.join(ROOT, '.cache', 'vegetation', 'bark_sheet.jpg'), np.vstack([np.hstack(sheet[:5]), np.hstack(sheet[5:])]), [1, 88])
subprocess.run([sys.executable, '-I', '-X', 'utf8', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'encode.py'), 'bark', 'barkn', '--out', OUT], check=True)
