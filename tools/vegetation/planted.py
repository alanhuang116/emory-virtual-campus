"""The trees as they stand in the game: measured places (world/trees.bin.gz), species, shapes and feet from assign.py (vegetation/placement.bin.gz), and what was corrected by hand in edits.json.  Imported by woods.py, rings.py and shrubs.py.

edits.json (world x, z in metres; the nearest tree within 3 m of the place where assign.py left it is meant):
  drop [x, z] | move [x, z, to x, to z] | make [x, z, species, height, radius (, share of the height where the crown starts)] another kind or size | lift [x, z, metres] a tree on a deck: so much above the ground
  bare [x, y north, radius] nothing is planted there by shrubs.py
  crown [x, z, to x, to z, radius, share of the height where the crown starts] a tree beside a bridge whose leaves would hang over the deck lower than one can walk (written by decks.py)
  felled [x, z] a tree that would come up through the deck of a bridge (written by decks.py)
  clear {line: [x, z, height of the road], trunk, bush, high} a road in the woods that the aerial photograph does not show because crowns cover it: no trunk nearer to its middle than `trunk` metres (`bush` for what is lower than 8 m), no leaves lower than `high` metres over it. A tree steps back from the road, so that its crown still covers it; where another one stands already it goes
  add [x, z, species, height, radius, share of the height where the crown starts] a tree that the lidar has not seen; they follow after the trees of the campus
saplings.json (made by thickets.py) adds the tall bushes and young trees of the thickets in the same way.
"""
import gzip, json, os
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); A = os.path.join(ROOT, 'public', 'assets'); V = os.path.join(A, 'vegetation')
_f = os.path.join(ROOT, 'tools', 'vegetation', 'edits.json'); EDITS = json.load(open(_f, encoding='utf8')) if os.path.exists(_f) else {}
_g = os.path.join(ROOT, 'tools', 'vegetation', 'saplings.json'); SAPLINGS = json.load(open(_g, encoding='utf8'))['add'] if os.path.exists(_g) else []
YOUNG = 9.0  # m: up to this height a narrow tree may be one that was planted a few years ago


def step_back(c, x, z, h, r, y, model, base):
    L = np.array(c['line'], np.float64); lo, hi = L[:, :2].min(0) - 15, L[:, :2].max(0) + 15; near = np.flatnonzero((x > lo[0]) & (x < hi[0]) & (z > lo[1]) & (z < hi[1]) & (model != 255)); P = np.stack([x[near], z[near]], 1); D = np.full(len(near), 1e9); Q, road = P.copy(), np.zeros(len(near)); out = P * 0
    for a, b in zip(L[:-1], L[1:]):
        e = b[:2] - a[:2]; t = np.clip((P - a[:2]) @ e / (e @ e), 0, 1); q = a[:2] + t[:, None] * e; d = np.hypot(*(P - q).T); k = d < D; D[k], Q[k], road[k] = d[k], q[k], (a[2] + t * (b[2] - a[2]))[k]; n = np.array([-e[1], e[0]]) / np.hypot(*e); out[k] = (np.where((P - q) @ n < 0, -1, 1)[:, None] * n)[k]
    for j in np.argsort(-D):  # those farther away first: they keep their places
        i, need = near[j], c['trunk'] if h[near[j]] >= 8 else c['bush']
        if D[j] < need:
            u, v = Q[j] + out[j] * (need + 0.3 + (i * 37 % 10) * 0.08); others = near[(np.hypot(x[near] - u, z[near] - v) < 1.7) & (near != i) & (model[near] != 255)]
            if len(others): model[i] = 255; continue
            x[i], z[i] = u, v; D[j] = need
        if D[j] - r[i] < 5: base[i] = max(base[i], min(round((road[j] + c['high'] - y[i]) / h[i] * 255), 165))


def fits(m, r):
    """Whether a tree that stands by itself, with a crown of this radius, may have this model: none out of a forest, and a wide crown is never the thin one of a young tree drawn out."""
    return 'forest' not in m['id'] and not ('_young' in m['id'] and r > 1.7 * m['rc'])


def like(M, names, s, hh, rr, young=False):
    """The model of the kind `s` that comes nearest to a height and a radius. `young`: one of the young trees, if there is one that fits."""
    ks = [k for k, m in enumerate(M) if names[m['sp']] == s and m['kind'] == 'tree' and fits(m, rr)]; ks = ([k for k in ks if '_young' in M[k]['id']] or ks) if young else ks
    return min(ks, key=lambda k: abs(np.log(hh / M[k]['H'])) + abs(np.log(rr / M[k]['rc'])))


def planted():
    """x, z (world), h, r (radius of the crown), model (255 = gone), crowd, base, lift, status, mx, mz (where the lidar saw the tree), ax, az (where assign.py put its foot): arrays over all trees, those of the campus first (C of them); M: the models."""
    world = json.load(open(os.path.join(A, 'world', 'world.json'), encoding='utf8')); kit = json.load(open(os.path.join(V, 'models.json'), encoding='utf8')); M = kit['models']; names = [s['name'] for s in kit['species']]
    N, C = world['trees']['count'], world['trees']['core']; b = gzip.open(os.path.join(A, *world['trees']['file'].split('/'))).read(); x, z, y, h, r = np.frombuffer(b, np.float32, N * 5).reshape(5, N).astype(np.float64); status = np.frombuffer(b, np.uint8, N, N * 21); mx, mz = x.copy(), z.copy()
    p = gzip.open(os.path.join(V, 'placement.bin.gz')).read(); assert np.frombuffer(p, np.uint32, 1)[0] == N, 'run assign.py first'
    model, crowd, base = (np.frombuffer(p, np.uint8, N, 8 + k * N).copy() for k in range(3)); dx, dz = (np.frombuffer(p, np.int8, C, 8 + 3 * N + k * C) / 10 for k in range(2)); x[:C] += dx; z[:C] += dz; lift = np.zeros(N); x0, z0, there = x.copy(), z.copy(), model != 255

    def at(a, c, far=3.0):
        d = np.where(there, np.hypot(x0 - a, z0 - c), 99); i = int(d.argmin()); assert d[i] < far, f'edits.json: no tree within {far} m of {a}, {c}'; return i
    for a, c, up in EDITS.get('lift', []): lift[at(a, c)] = up
    for a, c, kind, hh, rr, *low in EDITS.get('make', []):
        i = at(a, c); h[i], r[i] = hh, rr; base[i] = round(low[0] * 255) if low else base[i]; model[i] = like(M, names, kind, hh, rr)
    for a, c, u, v in EDITS.get('move', []): i = at(a, c); x[i], z[i] = u, v
    for a, c, u, v, rr, low in EDITS.get('crown', []): i = at(a, c); x[i], z[i], r[i], base[i] = u, v, rr, round(low * 255)
    for a, c in EDITS.get('drop', []) + EDITS.get('felled', []): model[at(a, c)] = 255
    for c in EDITS.get('clear', []): step_back(c, x, z, h, r, y, model, base)
    # a model of a large tree drawn far smaller is a dense ball of leaves: where the survey saw a small, narrow tree it was a young one
    for i in np.flatnonzero((model[:C] != 255) & (h[:C] < YOUNG)):
        m = M[model[i]]; k = like(M, names, names[m['sp']], h[i], r[i], True)
        if m['kind'] == 'tree' and h[i] < .6 * m['H'] and '_young' in M[k]['id'] and r[i] < 1.35 * M[k]['rc']: model[i] = k
    y = y.copy(); new = EDITS.get('add', []) + SAPLINGS; K = len(new)
    if K:
        kind = lambda s, hh, rr: like(M, names, s, hh, rr, hh < YOUNG)  # the survey of 2018 did not see them: what is small among them is young
        put = lambda a, b: np.concatenate([a[:C], np.array(b, a.dtype), a[C:]])
        px, pz = [n[0] for n in new], [n[1] for n in new]; x, z, x0, z0, mx, mz = put(x, px), put(z, pz), put(x0, px), put(z0, pz), put(mx, px), put(mz, pz); h, r, lift = put(h, [n[3] for n in new]), put(r, [n[4] for n in new]), put(lift, [0] * K)
        model, crowd, base, status = put(model, [kind(*n[2:5]) for n in new]), put(crowd, [0] * (K - len(SAPLINGS)) + [150] * len(SAPLINGS)), put(base, [round(n[5] * 255) for n in new]), put(status, [2] * K); y = put(y, [0] * K); N += K; C += K
    return dict(x=x, z=z, h=h, r=r, model=model, crowd=crowd, base=base, lift=lift, status=status, y=y, mx=mx, mz=mz, ax=x0, az=z0, N=N, C=C, M=M, names=names)
