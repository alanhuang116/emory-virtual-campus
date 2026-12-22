"""Puts the squirrel together: body, ears, eyes, toes, tail, tufts, whiskers and the acorn, in three levels of detail."""
import os, sys, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, fur
from pack import Model, FUR, CARD, EYE as MEYE, HARD, TAIL as MTAIL, NUT, LOCK
from squirrel_mesh import BUILD, BONES, B, J, H, TAIL_LEN, tail_axis, tail_weights, hand_digits, foot_digits, mir
from squirrel_clay import ear, eye, grid, ear_frame, EYE as EYE_C
from squirrel_uv import ARM, LEG
NB = len(BONES); MX = np.array([-1, 1, 1.0])

def two(m, v, f, n, uv, tile, bone, mat, tint=(1, 1, 1), ao=1.0, right=None):
    """Adds a left piece and its mirror image."""
    m.add(v, f, n, uv, tile, bone, mat, tint, ao); m.add(v * MX, np.asarray(f)[:, ::-1], n * MX, uv, tile, bone if right is None else right, mat, tint, ao)

def closest(p, v, f):
    """Closest point on a triangle set for every p: face index and barycentrics."""
    A, B_, C = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; best = np.full(len(p), 1e18); bi = np.zeros(len(p), int); bb = np.zeros((len(p), 3))
    for i in range(len(f)):
        a, b, c = A[i], B_[i], C[i]; ab, ac = b - a, c - a; ap = p - a; d1, d2 = ap @ ab, ap @ ac; bp = p - b; d3, d4 = bp @ ab, bp @ ac; cp = p - c; d5, d6 = cp @ ab, cp @ ac; vc = d1 * d4 - d3 * d2; vb = d5 * d2 - d1 * d6; va = d3 * d6 - d5 * d4; den = va + vb + vc + 1e-20; w1, w2 = vb / den, vc / den
        with np.errstate(divide='ignore', invalid='ignore'):
            conds = [(d1 <= 0) & (d2 <= 0), (d3 >= 0) & (d4 <= d3), (vc <= 0) & (d1 >= 0) & (d3 <= 0), (d6 >= 0) & (d5 <= d6), (vb <= 0) & (d2 >= 0) & (d6 <= 0), (va <= 0) & (d4 - d3 >= 0) & (d5 - d6 >= 0)]; t1 = np.nan_to_num(d1 / (d1 - d3)); t2 = np.nan_to_num(d2 / (d2 - d6)); t3 = np.nan_to_num((d4 - d3) / ((d4 - d3) + (d5 - d6)))
        z = np.zeros(len(p)); o = np.ones(len(p)); S = np.select(conds, [z, o, t1, z, z, 1 - t3], w1); T = np.select(conds, [z, z, z, o, t2, t3], w2); q = a + S[:, None] * ab + T[:, None] * ac; d = ((p - q) ** 2).sum(1); k = d < best; best[k] = d[k]; bi[k] = i; bb[k] = np.stack([1 - S - T, S, T], 1)[k]
    return bi, bb

def carry_uv(V, F, v0, f0, uv0, chart):
    """UV for a coarser mesh: every face takes the chart below its middle and reads its corners there."""
    c = V[F].mean(1); i, _ = closest(c, v0, f0); side = np.sign(c[:, 0]); s0 = np.sign(v0[f0].mean(1)[:, 0]); out = np.zeros((len(F), 3, 2))
    for ch in np.unique(chart):
        for sd in (-1, 1):
            k = np.nonzero((chart[i] == ch) & (side == sd))[0]; g = np.nonzero((chart == ch) & (s0 == sd))[0]
            if len(k): P = (V[F[k]] * .94 + c[k][:, None] * .06).reshape(-1, 3); j, b = closest(P, v0, f0[g]); out[k] = (uv0[g][j] * b[..., None]).sum(1).reshape(-1, 3, 2)
    return out

def tail_core(m, tile, seg, sides, r=(7.5, 5.5, 4, 3, 2)):
    s = np.linspace(-.02, .97, seg + 1); c = tail_axis(s); R = np.interp(s, np.linspace(0, 1, len(r)), r); a = np.arange(sides + 1) / sides * 2 * np.pi; V, N, U = [], [], []
    for i in range(seg + 1):
        for k in range(sides + 1): d = np.array([np.cos(a[k]), np.sin(a[k]), 0]); V.append(c[i] + d * R[i]); N.append(d); U.append((k / sides * (tile[2] - 1) + .5, (1 - i / seg) * (tile[3] - 1) + .5))
    F = []
    for i in range(seg):
        for k in range(sides): p = i * (sides + 1) + k; q = p + sides + 1; F += [(p, q + 1, p + 1), (p, q, q + 1)]
    m.add(V, np.array(F)[:, ::-1], N, U, tile, np.repeat(tail_weights(s), sides + 1, 0), FUR, ao=np.repeat(np.interp(s, [0, .1, 1], [.8, .7, .8]), sides + 1))

def tail_locks(m, tiles, n, rng, wide=27.0, long=52.0):
    """Hair locks all around the tail: long to the sides, shorter above and below, swept toward the tip."""
    g = 2.399963; V, N, U, W, F, A = [], [], [], [], [], []; group = np.array([0, 1, 2, 0, 1, 2, 0, 1])[np.arange(n) % 8]; order = [rng.permutation((group == k).sum()) for k in range(3)]; seen = [0, 0, 0]   # left, right, above and below: each spread evenly along the tail
    for i in range(n):
        k = group[i]; q = order[k][seen[k]]; seen[k] += 1; s = ((q + rng.random()) / len(order[k])) ** .94 * .985 + .012; flank = k < 2; th = (rng.normal(0, .50) + (np.pi if k else 0)) if flank else q * g + rng.normal(0, .4); e = np.array([np.cos(th), np.sin(th), 0]); lat = abs(e[0]); L = long * (1.0 if flank else .60) * (.52 + .48 * min(1, s / .16)) * rng.uniform(.74, 1.12) * (1 - .12 * max(0, (s - .8) / .2)); sweep = np.radians(np.interp(s, [0, .5, .85, 1], [56, 54, 42, 14]) + rng.normal(0, 9)); T = np.array([0, .10, -.995]); d = e * np.sin(sweep) + T * np.cos(sweep); tw = rng.normal(0, .55); side = np.cross(T, e); side = side * np.cos(tw) + np.cross(d, side) * np.sin(tw); w = wide * rng.uniform(.85, 1.15) * (.8 + .2 * min(1, s / .2)); o = tail_axis(s)[0] + e * 2.0; nn = e * .9 + d * .25 + np.array([0, .15, 0]); nn /= np.linalg.norm(nn); t = tiles[rng.integers(4)]; fl = rng.random() < .5; b = len(V)
        for a, h in ((-.5, 0), (.5, 0), (.5, 1), (-.5, 1)): V.append(o + side * (a * w * (1 if h else .8)) + d * (h * L)); N.append(nn); U.append((t[0] + ((a + .5) if not fl else (.5 - a)) * t[2], t[1] + (1 - h) * t[3])); W.append(tail_weights(s + h * L * np.cos(sweep) * .45 / TAIL_LEN)[0]); A.append(.30 if h == 0 else 1.0)
        F += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    m.add(V, F, N, U, (0, 0), np.array(W), LOCK, ao=A)   # the shader reads from the ao how far out on the lock it is

def tail_strips(m, seg, ribbons):
    """Crossed ribbons with the painted tail, for the farther models: single locks would flicker there, and the fringe has to run along the tail."""
    s = np.linspace(-.02, 1.13, seg + 1); axis = tail_axis(s); W = tail_weights(np.clip(s, 0, 1))
    for tile, turn, w, *up in ribbons:
        c = axis + np.array([0, up[0] if up else 0, 0]); ax = np.array([np.cos(np.radians(turn)), np.sin(np.radians(turn)), .1 * np.sin(np.radians(turn))])
        V, U, N = [], [], []
        for i in range(seg + 1):
            for a in (-.5, .5): V.append(c[i] + ax * w * a); U.append((tile[0] + (a + .5) * tile[2], tile[1] + (1 - (i / seg)) * (tile[3] - 1))); N.append(ax * a * 1.6 + np.array([0, .75 if len(ribbons) < 3 else .6, 0]))
        F = [t for i in range(seg) for t in ((2 * i, 2 * i + 1, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 2))]; N = np.array(N); m.add(V, F, N / np.linalg.norm(N, axis=1, keepdims=True), U, (0, 0), np.repeat(W, 2, 0), MTAIL, ao=.9)

def tufts(m, tiles, n, rng, d0, size, body_rgb, mean):
    """Short fur cards over the body, tinted with the colour of the coat below them."""
    v, f, nn, w, fl, uv, zones = d0; ar = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1); k = 9000; fi = rng.choice(len(f), k, p=ar / ar.sum()); r = np.sqrt(rng.random(k)); s = rng.random(k); b = np.stack([1 - r, r * (1 - s), r * s], 1); P = (v[f[fi]] * b[..., None]).sum(1); N = (nn[f[fi]] * b[..., None]).sum(1); N /= np.linalg.norm(N, axis=1, keepdims=True); D = (fl[f[fi]] * b[..., None]).sum(1); W = (w[f[fi]] * b[..., None]).sum(1); Uv = (uv[fi] * b[..., None]).sum(1)
    h = np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1) - H; ok = (P[:, 1] > 30) & ~((h[:, 2] > 24) & (P[:, 2] > 80)) & (np.linalg.norm(h - EYE_C, axis=1) > 15) & (np.linalg.norm(h - (13, 14, 5), axis=1) > 9); keep = []; rad = np.sqrt(ar.sum() / 2 / n) * .69; cell = {}
    for i in np.nonzero(ok)[0]:  # poisson disc
        if len(keep) >= n: break
        q = tuple((P[i] // rad).astype(int)); near = [j for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) for j in cell.get((q[0] + x, q[1] + y, q[2] + z), [])]
        if all(((P[i] - P[j]) ** 2).sum() > rad * rad for j in near): keep.append(i); cell.setdefault(q, []).append(i)
    V, F, Nn, U, Ww, T = [], [], [], [], [], []
    for i in keep:
        p, q, d = P[i], N[i], D[i]; d = d - q * d.dot(q); d /= np.linalg.norm(d) + 1e-9; a = np.radians(rng.uniform(8, 24)); e = d * np.cos(a) + q * np.sin(a); s = np.cross(q, d); t = rng.normal(0, .3); s = s * np.cos(t) + d * np.sin(t); head = P[i, 2] > 78; L = size[1] * rng.uniform(.8, 1.15) * (.62 if head else 1) * (.7 if P[i, 1] < 48 and W[i][[B['farmL'], B['farmR'], B['shinL'], B['shinR']]].sum() > .4 else 1); wd = size[0] * rng.uniform(.85, 1.15) * (.7 if head else 1); white = zones[i % len(zones)] if False else None
        x, y = np.clip(Uv[i], 6, 1017).astype(int); c = body_rgb[y - 5:y + 6, x - 5:x + 6].reshape(-1, 3).mean(0); plain = c.min() > .33; t_ = tiles[(5 + rng.integers(3)) if plain else rng.integers(5)]; mu = mean[1 if plain else 0]; b0 = len(V)
        for a_, h_ in ((-.5, 0), (.5, 0), (.5, 1), (-.5, 1)): V.append(p - q * 1.2 + s * a_ * wd * (1 if h_ else .85) + e * h_ * L); Nn.append(q); U.append((t_[0] + (a_ + .5) * t_[2], t_[1] + (1 - h_) * t_[3])); Ww.append(W[i]); T.append(np.clip(c / mu, 0, 2))
        F += [(b0, b0 + 1, b0 + 2), (b0, b0 + 2, b0 + 3)]
    print('tufts', len(keep)); m.add(V, F, Nn, U, (0, 0), np.array(Ww), CARD, tint=np.array(T))

def acorn(m, tile, seg=8):
    """A white-oak acorn between the hands; v = 0 at the cup."""
    pr = [(-10.5, 0), (-9.5, 4.6), (-4.6, 7.0), (-2.4, 6.6), (4, 6.0), (9.5, 3.0), (12.5, .3)]; c = J['fingers'] + (0, 0, 0); V, N, U = [], [], []
    for i, (h, r) in enumerate(pr):
        for k in range(seg + 1): a = k / seg * 2 * np.pi; V.append((r * np.cos(a), h, r * np.sin(a))); N.append((np.cos(a), (h - 1) / 14, np.sin(a))); U.append((k / seg * (tile[2] - 1), (1 - (h + 10.5) / 23) * (tile[3] - 1)))
    F = [t for i in range(len(pr) - 1) for k in range(seg) for t in ((i * (seg + 1) + k, (i + 1) * (seg + 1) + k, (i + 1) * (seg + 1) + k + 1), (i * (seg + 1) + k, (i + 1) * (seg + 1) + k + 1, i * (seg + 1) + k + 1))]; N = np.array(N); m.add(np.array(V), F, N / np.linalg.norm(N, axis=1, keepdims=True), U, tile, B['nut'], NUT)

def build(atlas, x0=0, y0=0, cx=1032, cy=0, cx1=1536):
    """Paints the tiles into the atlas and returns the three models."""
    d = dict(np.load(os.path.join(BUILD, 'squirrel_mesh_uv.npz'))); chart, _ = pickle.load(open(os.path.join(BUILD, 'squirrel_uv.pkl'), 'rb')); t = np.load(os.path.join(BUILD, 'squirrel_body.npz')); body = t['rgb']; atlas.put('body', x0, y0, body, None, t['nrm']); c = np.load(os.path.join(BUILD, 'squirrel_cards.npz')); items = {k[:-4]: (c[k], c[k[:-4] + '/a'], c[k[:-4] + '/n']) for k in c.files if k.endswith('/rgb')}
    small = {k: items.pop(k) for k in ('earin', 'earout', 'eye', 'digit', 'nut', 'core')}; pos = dict(earin=(944, 8), earout=(944, 120), eye=(944, 232), digit=(944, 304), nut=(944, 384), core=(984, 448))
    for k, v in small.items(): atlas.put(k, x0 + pos[k][0], y0 + pos[k][1], *v)
    bottom = atlas.shelf(items, cx, cy + 4, cx1); T = atlas.tiles; mean = []
    for k in ('tuft0', 'tuft5'): x, y, w, h = T[k]; a = atlas.a[y:y + h, x:x + w][..., None]; mean.append((atlas.rgb[y:y + h, x:x + w] * a).sum((0, 1)) / a.sum())
    uv0 = d['uv0'] * 1024; rng = np.random.default_rng(11); locks = [T[f'lock{i}'] for i in range(6)]; tf = [T[f'tuft{i}'] for i in range(8)]; out = []
    for lod in range(3):
        m = Model(NB); V, F, N, W = d[f'v{lod}'], d[f'f{lod}'], d[f'n{lod}'], d[f'w{lod}']; uv = uv0 if lod == 0 else carry_uv(V, F, d['v0'], d['f0'], uv0, chart); q = mir(V); ao = np.clip(.72 + .38 * (N[:, 1] * .5 + .5), .5, 1); m.add(V, F, N, uv, (x0, y0), W, FUR, ao=ao, corner_uv=True)
        nu, nv = ((5, 4), (3, 3), (2, 2))[lod]; up, sd, fc = ear_frame()
        for back in (False, True):
            v, f, g = ear(nu, nv, back); tile = T['earout' if back else 'earin']; n = geo.vertex_normals(v, f); two(m, v, f, n, np.c_[g[:, 1] * (tile[2] - 1), (1 - g[:, 0]) * (tile[3] - 1)], tile, B['earL'], FUR, ao=np.clip((.75 if back else .35) + g[:, 0] * .8, 0, 1), right=B['earR'])
        if lod < 2:
            v, f, g = eye((8, 6)[lod], (4, 3)[lod]); n = v - (H + EYE_C); n /= np.linalg.norm(n, axis=1, keepdims=True); tile = T['eye']; a = g[:, 1] * 2 * np.pi; two(m, v, f, n, np.c_[31.5 + 30 * g[:, 0] * np.cos(a), 31.5 + 30 * g[:, 0] * np.sin(a)], tile, B['head'], MEYE)
        for digits, bl, br in ((hand_digits(), 'fingersL', 'fingersR'), (foot_digits(), 'footL', 'footR')):
            tile = T['digit']
            if lod == 0:
                for v, f, s in digits: n = geo.vertex_normals(v, f); k = np.arange(len(v)) % 4; two(m, v, f, n, np.c_[k * 9 + 2, (1 - s) * (tile[3] - 1)], tile, B[bl], FUR, right=B[br], ao=.9)
            elif lod == 1:  # one flat wedge instead of single toes
                a = np.array([x[0][[0, 1, 2, 3]].mean(0) for x in digits]); e = np.array([x[0][-1] for x in digits]); l, r = a[0], a[-1]; v = np.array([l + (-2, 1.5, 0), r + (2, 1.5, 0), r + (2, -1.5, 0), l + (-2, -1.5, 0), e[0] * .6 + e[1] * .4, e[-1] * .6 + e[-2] * .4, e[len(e) // 2]]); f = [(0, 5, 1), (0, 4, 6), (0, 6, 5), (3, 2, 5), (3, 6, 4), (3, 5, 6)]; f = np.array(f)[:, ::-1]; n = np.tile([0, 1.0, .2], (7, 1)); n[[2, 3]] = (0, -1, 0); two(m, v, f, n, np.c_[[2, 30, 30, 2, 4, 28, 16], [70, 70, 70, 70, 14, 14, 4]], tile, B[bl], FUR, right=B[br], ao=.9)
        if lod == 0: tail_core(m, T['core'], 8, 5); tail_strips(m, 11, ((T['tailtop'], 0, 84, 8.5), (T['tailtop'], 0, 84, -8.5), (T['tailside'], 30, 80), (T['tailside'], 150, 80))); tail_locks(m, locks, 130, rng, 23, 50); tufts(m, tf, 220, rng, (V, F, N, W, d['flow0'], uv0, None or [0]), (16.5, 13.5), body, mean); whiskers(m, T['whisker']); acorn(m, T['nut'])
        elif lod == 1: tail_strips(m, 9, ((T['tailtop'], 0, 86), (T['tailside'], 48, 76), (T['tailside'], 132, 76))); tufts(m, tf, 84, rng, (d['v0'], d['f0'], d['n0'], d['w0'], d['flow0'], uv0, None or [0]), (27, 14.5), body, mean); acorn(m, T['nut'], 4)
        else: tail_strips(m, 5, ((T['tailtop'], 0, 84), (T['tailside'], 90, 64)))
        out.append(m)
    return out, bottom

def whiskers(m, tile):
    o = H + (7.0, -5.2, 54); V, N, U, F = [], [], [], []
    for yaw, roll in ((.35, .25), (.75, -.35)):
        d = np.array([np.cos(yaw), .02, -np.sin(yaw)]); up = np.array([0, np.cos(roll), np.sin(roll)]); up -= d * up.dot(d); up /= np.linalg.norm(up); b = len(V)
        for a, h in ((-.5, 0), (.5, 0), (.5, 1), (-.5, 1)): V.append(o + d * h * 46 + up * a * 31); N.append((d + (0, .6, 0)) / np.linalg.norm(d + (0, .6, 0))); U.append((h * tile[2], (.5 - a) * tile[3]))
        F += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    two(m, np.array(V), F, np.array(N), U, tile, B['head'], CARD, tint=(1, 1, 1))

META = lambda: dict(bones=BONES, parents=PARENTS(), joints=[[round(float(x) * .001, 5) for x in rest(b)] for b in BONES])
def PARENTS():
    from squirrel_clay import PARENT; return PARENT
def rest(b):
    """Rest position of a joint in mm."""
    if b.startswith('tail'): return tail_axis((int(b[4:]) - 1) / 7)[0]
    if b == 'nut': return (J['fingers'] + (0, 0, 0)) * (0, 1, 1)
    k = b[:-1] if b[-1] in 'LR' and b[:-1] in J else b; return J[k] * (np.array([-1, 1, 1]) if b.endswith('R') and k != b else 1)
