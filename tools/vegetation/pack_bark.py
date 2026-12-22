"""Bark scans (CC0) -> two KTX2 arrays: bark.ktx2 (sRGB albedo x cavity) and barkn.ktx2 (normal x in RGB, y in A).

Each scan is brought to the mean colour that the species has in the Georgia Piedmont, large colour patches are flattened
(they would show as repeats up a trunk) and moss saturation is reduced.   python -I -X utf8 tools/vegetation/pack_bark.py
"""
import glob, json, os, subprocess, sys
import cv2, numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); SRC = os.path.join(ROOT, '.cache', 'vegetation', 'src'); OUT = os.path.join(ROOT, 'public', 'assets', 'vegetation'); WORK = os.path.join(ROOT, '.cache', 'vegetation', 'packb')
TOKTX = os.path.join(ROOT, '.cache', 'tools', 'ktx', 'app', 'bin', 'toktx.exe'); N, LEVELS = 512, 8
# name, scan, mean linear albedo, metres across one repeat, saturation kept, contrast, normal strength
BARK = [('white_oak', 'ph_bark_willow_02', (.225, .205, .175), 1.15, .7, 1.05, 1.0), ('dark_oak', 'Bark002', (.150, .132, .110), .95, .5, 1.25, 1.2), ('maple', 'Bark007', (.215, .202, .180), .85, .35, 1.0, 1.0), ('tulip', 'Bark012', (.190, .172, .145), .85, .35, 1.25, 1.2), ('pine', 'ph_pine_bark', (.185, .122, .085), 1.25, .75, 1.15, 1.15),
        ('smooth', 'Bark011', (.255, .245, .220), 1.3, .3, .55, .5), ('cherry', 'ph_sakura_bark', (.140, .102, .080), .6, .7, 1.0, 1.0), ('dogwood', 'ph_japanese_camphor_bark', (.165, .140, .115), .5, .4, 1.35, 1.2), ('crape', 'ph_japanese_sycamore', (.370, .275, .200), .55, .9, .6, .45), ('cedar', 'ph_chinese_cedar_bark', (.160, .108, .078), .8, .7, 1.3, 1.1)]
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-8) ** (1 / 2.4) - .055); lin = lambda x: ((x + .055) / 1.055) ** 2.4


def load(d, kinds, flag=cv2.IMREAD_COLOR):
    for k in kinds:
        f = glob.glob(os.path.join(SRC, d, k))
        if f: return cv2.resize(cv2.imread(f[0], flag), (N, N), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    return None


os.makedirs(WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True); info = []; sheet = []
for i, (name, d, rgb, w, sat, con, ns) in enumerate(BARK):
    c = lin(load(d, ['Diffuse.jpg', '*_Color.jpg'])[..., ::-1]); n = load(d, ['nor_gl.jpg', '*_NormalGL.jpg'])[..., ::-1] * 2 - 1; ao = load(d, ['AO.jpg', '*_AmbientOcclusion.jpg'], cv2.IMREAD_GRAYSCALE); h = load(d, ['Displacement.jpg', '*_Displacement.jpg'], cv2.IMREAD_GRAYSCALE)
    wrap = lambda x, s: cv2.GaussianBlur(np.tile(x, (3, 3) + (1,) * (x.ndim - 2)), (0, 0), s)[N:2 * N, N:2 * N]
    low = wrap(c, 45); c = c / np.maximum(low, .01) ** .85; c /= c.mean((0, 1)); g = c.mean(2, keepdims=True); c = np.maximum(g + (c - g) * sat, .02) ** con
    cav = np.ones((N, N), np.float32) if ao is None else .35 + .65 * ao
    if h is not None: cav *= np.clip(1 + 1.6 * (wrap(h, 1.0) - wrap(h, 14)) / (h.std() * 3 + 1e-3), .45, 1.25)
    c = c * cav[..., None]; c = c / c.mean((0, 1)) * np.array(rgb, np.float32); n[..., :2] *= ns; n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-6
    im = np.round(srgb(np.clip(c, 0, 1)) * 255).astype(np.uint8)[..., ::-1]; m = c
    for l in range(LEVELS):  # box mips keep the wrap-around seamless
        k = n / (np.linalg.norm(n, axis=2, keepdims=True) + 1e-6) * .5 + .5; cv2.imwrite(os.path.join(WORK, f'c{i}_{l}.png'), np.round(srgb(np.clip(m, 0, 1)) * 255).astype(np.uint8)[..., ::-1]); cv2.imwrite(os.path.join(WORK, f'n{i}_{l}.png'), np.round(np.dstack([k[..., 0]] * 3 + [k[..., 1]]) * 255).astype(np.uint8))
        m, n = ((x[0::2, 0::2] + x[1::2, 0::2] + x[0::2, 1::2] + x[1::2, 1::2]) / 4 for x in (m, n))
    sheet.append(im); info.append(dict(name=name, layer=i, width=w, rgb=rgb))
json.dump(info, open(os.path.join(ROOT, '.cache', 'vegetation', 'bark.json'), 'w'), indent=1); cv2.imwrite(os.path.join(ROOT, '.cache', 'vegetation', 'bark_sheet.jpg'), np.vstack([np.hstack(sheet[:5]), np.hstack(sheet[5:])]), [1, 88])
for p, out, oetf, typ, q in (('c', 'bark.ktx2', 'srgb', 'RGB', 190), ('n', 'barkn.ktx2', 'linear', 'RGBA', 150)):
    r = subprocess.run([TOKTX, '--t2', '--layers', str(len(BARK)), '--mipmap', '--levels', str(LEVELS), '--assign_oetf', oetf, '--target_type', typ, '--encode', 'etc1s', '--clevel', '3', '--qlevel', str(q), os.path.join(OUT, out)] + [os.path.join(WORK, f'{p}{i}_{l}.png') for i in range(len(BARK)) for l in range(LEVELS)], capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stderr[:600])
    print(out, os.path.getsize(os.path.join(OUT, out)) // 1024, 'KB')
