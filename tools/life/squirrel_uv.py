"""UV charts of the squirrel: trunk, head, arm, leg (right limbs share the texture of the left ones). Adds uv0…2 (per face corner, 0…1 inside the body tile)."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo
from squirrel_mesh import BUILD, B, J, H, path

TORSO, HEAD, ARM, LEG = 0, 1, 2, 3
def charts(v, f, w):
    """Chart of every face (left half and its mirror image agree)."""
    c = v[f].mean(1); fw = w[f].mean(1); s = lambda *n: sum(fw[:, B[x]] for x in n); o = np.zeros(len(f), int)
    o[c[:, 2] - 66 - .30 * (c[:, 1] - 90) > 0] = HEAD; o[(s('uarmL', 'farmL', 'handL', 'fingersL', 'uarmR', 'farmR', 'handR', 'fingersR') > .55) & (c[:, 1] < 58)] = ARM; o[(s('shinL', 'footL', 'shinR', 'footR') > .5)] = LEG
    e, nb = geo.edges(f)
    for _ in range(3):  # no stray single faces
        n = np.zeros((len(f), 4)); ok = nb[:, 1] >= 0; a, b = nb[ok].T; np.add.at(n, (a, o[b]), 1); np.add.at(n, (b, o[a]), 1); best = n.argmax(1); o = np.where(n[np.arange(len(f)), best] >= 2, best, o)
    import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components
    for c in (HEAD, ARM, LEG):  # one piece per limb, the rest goes back to the trunk
        k = ok & (o[nb[:, 0]] == c) & (o[nb[:, 1]] == c); _, l = connected_components(sp.coo_matrix((np.ones(k.sum()), nb[k].T), (len(f), len(f))), False); n = np.bincount(l[o == c], minlength=l.max() + 1); big = np.argsort(-n)[:1 if c == HEAD else 2]; o[(o == c) & ~np.isin(l, big)] = TORSO
    return o

def ring(f, o, c):
    """Vertices on the border between chart c and the others."""
    a = np.zeros(f.max() + 1, bool); b = a.copy(); a[f[o == c].ravel()] = True; b[f[o != c].ravel()] = True; return np.nonzero(a & b)[0]

def unwrap_chart(v, f, seam):
    used, inv = np.unique(f, return_inverse=True); g = inv.reshape(-1, 3); m = -np.ones(v.shape[0], int); m[used] = np.arange(len(used)); s = [(m[a], m[b]) for a, b in seam if m[a] >= 0 and m[b] >= 0]; return geo.unwrap(v[used] * .01, g, s) * 100

def stretch(v, f, uv):
    e1, e2 = v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]; n = np.cross(e1, e2); l = np.linalg.norm(e1, axis=1); X = e1 / l[:, None]; Y = np.cross(n / np.linalg.norm(n, axis=1)[:, None], X); P = np.zeros((len(f), 2, 2)); P[:, 0, 0] = l; P[:, 0, 1] = (e2 * X).sum(1); P[:, 1, 1] = (e2 * Y).sum(1)
    U = np.stack([uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]], 2); return np.linalg.svd(U @ np.linalg.inv(P), compute_uv=False), np.linalg.norm(n, axis=1) / 2, np.sign(np.linalg.det(U))

def seam_of(v, f, n, o, c):
    """Cut that lets chart c lie flat: along the belly, under the chin, down the inner side of a limb."""
    half = len(f) // 2; mid = np.abs(v[:, 0]) < .01; sel = np.nonzero((o == c) & ((np.arange(len(f)) < half) | (c < 2)))[0]; g = f[sel]; r = np.intersect1d(ring(f, o, c), g); idx = np.unique(g)
    if c in (TORSO, HEAD): st = r[mid[r]][np.argsort(v[r[mid[r]], 1])[:1]]; go = idx[np.argsort(v[idx, 2])[:1]] if c == TORSO else idx[[np.argmin(np.linalg.norm(v[idx] - (H + (0, -9, 58)), axis=1))]]; cost = np.where(mid, .02, 1.0)
    elif c == ARM: st = r[np.argsort(v[r, 0])[:1]]; go = idx[np.argsort(-v[idx, 2])[:1]]; cost = .15 + np.clip(1 + n[:, 0] * .9 + n[:, 1] * .5, 0, 3)
    else: st = r[np.argsort(v[r, 0])[:1]]; go = idx[np.argsort(-v[idx, 2] + np.where(v[idx, 1] > 14, 1e3, 0))[:1]]; cost = .15 + np.clip(1 + n[:, 0] * .9 + n[:, 1] * .6, 0, 3)
    return sel, path(v, g, st, go, cost)

def islands(f, seam):
    """Connected pieces of a face set when the seam is cut."""
    import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components
    e, nb = geo.edges(f); s = {tuple(sorted(x)) for x in seam}; k = (nb[:, 1] >= 0) & np.array([tuple(x) not in s for x in e]); return connected_components(sp.coo_matrix((np.ones(k.sum()), nb[k].T), (len(f), len(f))), False)[1]

def layout(v, f, n, w):
    """Charts, their flat shapes in millimetres and the seams."""
    o = charts(v, f, w); half = len(f) // 2; twin = np.r_[np.arange(half) + half, np.arange(half)]
    for _ in range(6):
        moved = False
        for c in range(4):
            sel, seam = seam_of(v, f, n, o, c); l = islands(f[sel], seam); cnt = np.bincount(l)
            for k in np.nonzero(cnt < cnt.max())[0]:  # loose scraps join the chart next door
                q = sel[l == k]; e, nb = geo.edges(f); i = np.isin(nb, q); t = nb[(i.sum(1) == 1) & (nb[:, 1] >= 0)]; other = np.where(np.isin(t[:, 0], q), t[:, 1], t[:, 0]); cand = o[other]; cand = cand[cand != c]
                if len(cand): o[q] = o[twin[q]] = np.bincount(cand).argmax(); moved = True
        if not moved: break
    out = {}
    for c in range(4):
        sel, seam = seam_of(v, f, n, o, c); u = unwrap_chart(v, f[sel], seam); s, a, sg = stretch(v, f[sel], u); k = np.sqrt((s[:, 0] * s[:, 1] * a).sum() / a.sum()); s /= k; u = u / k; u -= u.reshape(-1, 2).min(0); out[c] = (sel, u)
        print(['torso', 'head', 'arm', 'leg'][c], len(sel), 'faces', 'seam', len(seam), 'stretch p5/50/95', np.percentile(s[:, 1], 5).round(2), np.percentile(s, 50).round(2), np.percentile(s[:, 0], 95).round(2), 'flipped', int((sg != np.sign(np.median(sg))).sum()), 'size mm', np.ptp(u.reshape(-1, 2), axis=0).round(0))
    return o, out

if __name__ == '__main__':
    d = dict(np.load(os.path.join(BUILD, 'squirrel_mesh.npz'))); o, info = layout(d['v0'], d['f0'], d['n0'], d['w0'])
    import pickle; pickle.dump((o, info), open(os.path.join(BUILD, 'squirrel_uv.pkl'), 'wb'))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 4, figsize=(20, 7))
    for c in range(4): u = info[c][1]; ax[c].triplot(u[..., 0].ravel(), u[..., 1].ravel(), np.arange(u.shape[0] * 3).reshape(-1, 3), lw=.5); ax[c].set_aspect('equal')
    plt.savefig(os.path.join(geo.HERE, '../../.cache/shots/life/uv.png'), dpi=60)
