"""Paints the coat of the squirrel hair by hair into the body tile (1024 px) and the hair cards into the card tile. Colours are linear albedo, chosen by eye beside photographs; nothing is copied from them."""
import os, sys, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, fur
from squirrel_mesh import BUILD, B, J, H, EYE
from squirrel_uv import TORSO, HEAD, ARM, LEG
SIZE = 1024; SS = 2; WORK = SIZE * SS
st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
C = lambda *c: np.array(c, float)
mixc = lambda a, b, t: a + (b - a) * np.asarray(t)[..., None]

BUFF, ASH, OCHRE, RUST, WHITE, INK, SLATE = C(.295, .243, .175), C(.45, .437, .405), C(.31, .175, .072), C(.34, .165, .06), C(.66, .635, .585), C(.018, .0155, .0135), C(.075, .068, .062)
EYE_AX = np.array([.90, .20, .38]) / np.linalg.norm([.90, .20, .38])

# where each chart lies in the tile: offset in px, px per mm, quarter turns
PLACE = {TORSO: (8, 8, 2.98, 0), HEAD: (632, 8, 3.92, 0), ARM: (8, 706, 3.15, 0), LEG: (282, 698, 2.84, 0)}
EAR_IN, EAR_OUT, EYE_T, DIGIT, NUT, CORE = (944, 8, 72, 104), (944, 120, 72, 104), (944, 232, 64, 64), (944, 304, 32, 72), (944, 384, 72, 56), (944, 448, 32, 256)   # x, y, w, h

def zones(P, N, W):
    """Coat at points of the rest pose: masks between 0 and 1 (left and right alike)."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; h = np.stack([x, y, z], 1) - H; w = lambda *n: sum(W[:, B[a]] for a in n); nx = N[:, 0] * np.sign(P[:, 0] + 1e-9); o = {}
    head = st(66, 80, z - .3 * (y - 95)); arm = w('uarmL', 'farmL', 'handL', 'fingersL', 'uarmR', 'farmR', 'handR', 'fingersR'); leg = w('shinL', 'footL', 'shinR', 'footR'); thigh = w('thighL', 'thighR'); wob = fur.noise3(P, 9, 1) * .10 + fur.noise3(P, 4, 2) * .06
    e = h - EYE; re = np.linalg.norm(e - np.outer(e @ EYE_AX, EYE_AX), axis=1); near = st(17, 12, np.linalg.norm(e, axis=1)); nose = np.linalg.norm((h - (0, -.6, 63.0)) * (1, 1.12, .75), axis=1)
    side = 1 - head; low = (57.5 - y) / 14 - N[:, 1] * .95 - .30
    o['belly'] = side * st(-.16, .2, low + wob) * (1 - leg) * st(.9, .5, arm) * (1 - .9 * thigh * st(-.45, -.15, nx))
    o['belly'] = np.maximum(o['belly'], side * st(17.5, 12.5, x + wob * 14) * st(.25, -.05, N[:, 1]) * st(20, 40, z) * (1 - arm))                                # breast
    o['belly'] = np.maximum(o['belly'], side * st(-.30, -.80, nx + wob) * np.clip(thigh * .9 + arm * .45 + leg * .8, 0, 1))                                     # inner sides of the limbs
    o['rust'] = side * st(-.62, -.24, low + wob) * st(.16, -.08, low + wob) * (1 - leg) * st(.6, .2, arm) * st(62, 40, z)
    chin = head * st(-9.0, -12.5, h[:, 1] - .10 * (30 - h[:, 2]).clip(-40, 30) * .55 + wob * 9); o['belly'] = np.maximum(o['belly'], chin); lips = head * st(12, 6.5, nose) * st(-3.0, -6.0, h[:, 1]); o['belly'] = np.maximum(o['belly'], lips * .8)
    o['ring'] = head * near * st(10.0, 8.4, re) * (.75 + .25 * st(-4, 6, e[:, 1])); o['lid'] = head * near * st(7.3, 6.7, re)
    o['tawny'] = head * np.clip(st(3, 9, x) * st(13, 5, h[:, 1]) * st(-2, 14, h[:, 2]) * 1.0 + st(36, 54, h[:, 2]) * .95 + near * .8, 0, 1) * (1 - chin)
    o['crown'] = head * st(6, 15, h[:, 1]) * st(60, 44, h[:, 2]); o['nose'] = head * st(4.5, 3.9, nose); o['mouth'] = head * st(1.1, .5, np.abs(h[:, 1] + 9.3 + .02 * (62 - h[:, 2]))) * st(45, 49, h[:, 2]) * st(63.5, 61, h[:, 2]) * .85
    o['nape'] = st(10, 0, np.abs(h[:, 2] + 3)) * st(9, 14, x) * st(0, 10, h[:, 1]); o['spine'] = side * st(17, 4, x) * st(.55, .9, N[:, 1]) * (1 - arm)
    o['foot'] = np.clip(st(34, 16, y) * leg + st(26, 12, y) * arm, 0, 1); o['head'] = head; o['limb'] = np.clip(arm + leg, 0, 1); o['skin'] = np.maximum(o['nose'], np.maximum(o['lid'], 0)); return o

def under(z):
    """What shows between the hairs."""
    c = np.broadcast_to(SLATE, (len(z['head']), 3)).copy(); c = mixc(c, C(.42, .40, .37), z['belly']); c = mixc(c, C(.20, .13, .07), z['tawny'] * .8); c = mixc(c, C(.30, .17, .08), z['rust'] * .8); c = mixc(c, C(.24, .21, .17), z['foot'] * .8); c = mixc(c, C(.36, .27, .18), z['ring']); c = mixc(c, C(.012, .010, .009), z['lid']); c = mixc(c, C(.018, .010, .009), z['mouth']); return mixc(c, C(.060, .030, .024), z['nose'])

STOPS = np.array([[0, .38, .52, .60, .84, .93, 1], [0, .45, .60, .72, .90, 1, 1], [0, .5, .8, 1, 1, 1, 1], [0, .3, .7, 1, 1, 1, 1]], float)
COLS = np.array([[SLATE, SLATE * .7, INK, C(1, 1, 1), C(1, 1, 1), INK * 2, INK * 2], [SLATE, INK * 1.5, INK, C(1, 1, 1), C(1, 1, 1), C(1, 1, 1), C(1, 1, 1)], [SLATE * .8, INK, INK, INK, INK, INK, INK], [C(.55, .55, .55), C(.8, .8, .8), C(1, 1, 1), C(1, 1, 1), C(1, 1, 1), C(1, 1, 1), C(1, 1, 1)]], float); NST = np.array([7, 6, 4, 4])
# the first two kinds are banded: "1" stands for the colour of the light band, applied as tint; dark parts must then not be tinted, so the tint is folded in per hair below

def coat(rng, P, N, W, z):
    """Colour, kind and shape of every hair. Returns arrays."""
    n = len(P); r = rng.random((n, 6)); kind = np.where(r[:, 0] < .46, 0, np.where(r[:, 0] < .70, 1, 2)); col = np.where((kind == 1)[:, None], ASH, BUFF); col = mixc(col, C(.39, .28, .16), z['spine'] * .42); col = mixc(col, RUST, z['rust']); col = mixc(col, OCHRE, z['tawny'] * .95); col = mixc(col, C(.27, .19, .11), z['crown'] * .7); col = mixc(col, C(.60, .57, .50), z['nape'] * .8); col = mixc(col, C(.40, .33, .24), z['foot'] * .8)
    plain = np.clip(z['belly'] + z['ring'] * 1.2 + z['nape'] * .55 + z['foot'] * .30 + z['rust'] * .5 + z['tawny'] * .20, 0, 1); p = r[:, 1] < plain; kind = np.where(p, 3, kind); w = mixc(np.broadcast_to(WHITE, (n, 3)), C(.47, .345, .215), z['ring'] * .95); w = mixc(w, C(.36, .30, .23), z['foot']); w = mixc(w, RUST, z['rust'] * .8 * (1 - z['belly'])); w = mixc(w, OCHRE * 1.05, z['tawny'] * .75 * (1 - z['ring']) * (1 - z['belly'])); col = np.where(p[:, None], w, col); col = mixc(col, WHITE, z['belly'] * (kind != 2) * .9)
    kind = np.where((kind != 2) & (r[:, 3] < z['crown'] * .22), 2, kind); kind = np.where((kind == 2) & (r[:, 2] < z['belly'] * 1.0), 3, kind); col = np.where((kind == 3)[:, None] & ~p[:, None], WHITE, col); col = col * np.exp(rng.normal(0, .16, n))[:, None] * (1 + rng.normal(0, .03, (n, 3)))
    L = 9.0 - 4.9 * z['head'] - 2.0 * st(20, 52, P[:, 2] - H[2]) * z['head'] - 4.2 * z['limb'] - 2.0 * z['foot'] + 1.6 * z['belly'] * (1 - z['head']); L = np.clip(L * np.exp(rng.normal(0, .14, n)), 1.2, 14); return kind, col, L

def main():
    d = dict(np.load(os.path.join(BUILD, 'squirrel_mesh.npz'))); o, info = pickle.load(open(os.path.join(BUILD, 'squirrel_uv.pkl'), 'rb')); v, f, n, w, flow, phi = (d[k + '0'] for k in ('v', 'f', 'n', 'w', 'flow', 'phi')); half = len(f) // 2
    uv = np.full((len(f), 3, 2), -1.0)
    for c, (sel, u) in info.items(): ox, oy, s, q = PLACE[c]; uv[sel] = u * s + (ox, oy); print('chart', c, 'to', uv[sel].reshape(-1, 2).max(0).round(0))
    for c in (ARM, LEG): sel = info[c][0]; uv[sel + half] = uv[sel][:, ::-1]
    d['uv0'] = uv / SIZE; paint = np.ones(len(f), bool); paint[half:] = ~np.isin(o[half:], (ARM, LEG)); rng = np.random.default_rng(7)
    U = uv * SS; pf = np.nonzero(paint)[0]; att = np.concatenate([v[f], n[f], w[f]], 2)[pf]; tex, idx = fur.raster(WORK, U[pf], att); m = idx >= 0; T = tex[m]; Pt = T[:, :3].astype(float); Nt = T[:, 3:6] / (np.linalg.norm(T[:, 3:6], axis=1, keepdims=True) + 1e-9); zt = zones(Pt, Nt, T[:, 6:])
    img = np.zeros((WORK, WORK, 3)); hgt = np.zeros((WORK, WORK)); cov = np.zeros((WORK, WORK)); img[m] = under(zt); skin = np.zeros((WORK, WORK)); skin[m] = zt['skin']
    # roots, evenly over the skin, denser where the coat is short
    fa = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2 * paint; c = v[f].mean(1); dens = 7.5 + 12 * st(66, 84, c[:, 2]) + 10 * st(30, 12, c[:, 1]); cnt = rng.poisson(fa * dens * 1.4); fi = np.repeat(np.arange(len(f)), cnt); r = np.sqrt(rng.random(len(fi))); s = rng.random(len(fi)); bc = np.stack([1 - r, r * (1 - s), r * s], 1); tri = f[fi]
    P = (v[tri] * bc[..., None]).sum(1); N = (n[tri] * bc[..., None]).sum(1); N /= np.linalg.norm(N, axis=1, keepdims=True); W = (w[tri] * bc[..., None]).sum(1); ph = (phi[tri] * bc).sum(1); z = zones(P, N, W); ok = rng.random(len(P)) > z['skin'] * 1.5; P, N, W, ph, fi = P[ok], N[ok], W[ok], ph[ok], fi[ok]; z = {k: a[ok] for k, a in z.items()}
    kind, col, L = coat(rng, P, N, W, z); q = np.argsort(-(ph + rng.normal(0, 1.2, len(P)))); lock = fur.noise3(P, 3.4, 5) * .55 + fur.noise3(P, 9, 6) * .35; bias = np.stack([lock + rng.normal(0, .16, len(P)), rng.normal(0, .3, len(P)) - lock * .5], 1); wide = (.105 + .05 * z['belly'] - .025 * z['head']) * np.exp(rng.normal(0, .2, len(P))); pxmm = np.where(z['head'] > .5, 3.92, 3.0) * SS
    # fold the band colour in: every hair gets its own small ramp through tint, dark parts stay dark because kinds 0 and 1 are drawn twice (dark hair, then its light band)
    print('hairs', len(P)); al = np.full(len(P), .92); lift = (.5 + .25 * rng.random(len(P))) * np.clip(L / 9, .3, 1.2); NB = fur.neighbours(f); stops, cols, nst, kk, tint = band(kind, col)
    fur.hairs_on_mesh(img, hgt, cov, v, f, NB, U, flow, q.astype(np.int64), fi.astype(np.int64), P, L, wide * pxmm * .5 * 1.25, bias, lift, kk, stops, cols, nst, tint, al, .55)
    img = np.where((skin > .5)[..., None] * m[..., None] > 0, img * (1 - skin[..., None]) + skin[..., None] * img, img); finish(d, img, hgt, m, skin)

def band(kind, col, n=24):
    """Colour ramps with the light band already tinted: n sorted groups of alike hairs per kind."""
    stops, cols, nst = [], [], []; kk = np.zeros(len(kind), int); tint = np.ones_like(col)
    for k in (0, 1):
        i = np.nonzero(kind == k)[0]; key = col[i] @ (.4, .4, .2) + (col[i, 0] - col[i, 2]) * 3; o = i[np.argsort(key)]
        for g in np.array_split(o, n): m = col[g].mean(0) if len(g) else np.ones(3); c = COLS[k].copy(); lit = c[:, 0] == 1; c[lit] = m; kk[g] = len(stops); stops.append(STOPS[k]); cols.append(c); nst.append(NST[k]); 
    for k in (2, 3): i = kind == k; kk[i] = len(stops); stops.append(STOPS[k]); cols.append(COLS[k]); nst.append(NST[k]); tint[i] = 1 if k == 2 else col[i]
    return np.array(stops), np.array(cols), np.array(nst), kk, tint

def finish(d, img, hgt, m, skin):
    from scipy.ndimage import gaussian_filter
    k = gaussian_filter(m.astype(float), 6) + 1e-6; dip = hgt - gaussian_filter(hgt * m, 6) / k; img = img * (np.clip(1 + dip * .9, .62, 1.18))[..., None]; nrm = fur.normals(np.where(m, hgt, gaussian_filter(hgt * m, 6) / k), 1 / (3.2 * SS), .55, .8); nrm[~m] = (0, 0, 1); nrm = nrm * (1 - skin[..., None] * .7) + np.array([0, 0, 1]) * skin[..., None] * .7
    from scipy.ndimage import binary_erosion
    core = binary_erosion(m, iterations=3); img = fur.dilate(img, core, 28); nrm = fur.dilate(nrm, core, 28); a = fur.half(img); b = fur.half(nrm); b /= np.linalg.norm(b, axis=-1, keepdims=True); np.savez_compressed(os.path.join(BUILD, 'squirrel_body.npz'), rgb=a.astype(np.float32), nrm=b.astype(np.float32), mask=fur.half(m.astype(float)) > .5); np.savez(os.path.join(BUILD, 'squirrel_mesh_uv.npz'), **d)
    from PIL import Image
    Image.fromarray((fur.srgb(a) * 255 + .5).astype(np.uint8)).save(os.path.join(BUILD, 'body.png')); Image.fromarray(((b * .5 + .5) * 255).astype(np.uint8)).save(os.path.join(BUILD, 'body_n.png'))

if __name__ == '__main__': main()
