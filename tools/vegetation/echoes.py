"""Which "trees" close to a wall are only echoes of the building?  The edge of a roof, a mast or a pipe gives lidar echoes at one level, the height of the
roof; a tree gives echoes at all heights below its top.  The list goes to tools/vegetation/no_tree.json as [x, z] and assign.py leaves those trees out.

  python -I -X utf8 tools/vegetation/echoes.py        (needs .cache/geo/lidar_core.npz and .cache/ground/final.pkl; again when trees.bin.gz changes)
"""
import gzip, json, os, pickle
import numpy as np, shapely
from scipy.spatial import cKDTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); A = os.path.join(ROOT, 'public', 'assets'); WORK = os.path.join(ROOT, '.cache')
W = json.load(open(os.path.join(A, 'world', 'world.json'))); N, C = W['trees']['count'], W['trees']['core']; x, z, y, h, r = np.frombuffer(gzip.open(os.path.join(A, *W['trees']['file'].split('/'))).read(), np.float32, N * 5).reshape(5, N)[:, :C].astype(float)
B = pickle.load(open(os.path.join(WORK, 'ground', 'final.pkl'), 'rb'))['buildings']; shapely.prepare(B); d = shapely.distance(B, shapely.points(x, -z))
late = int(np.argmin(np.diff(z))) + 1; near = np.flatnonzero((d < 3.5) & (np.arange(C) < late))  # the trees behind that index were planted after the flight and come from the photograph
L = np.load(os.path.join(WORK, 'geo', 'lidar_core.npz')); P, c = L['xyz'], L['cls']; at = cKDTree(np.c_[x[near], -z[near]])


def around(mask, reach):
    k = np.flatnonzero(mask); e, _ = at.query(P[k, :2], distance_upper_bound=reach); q = P[k[np.isfinite(e)]].astype(float); return q, cKDTree(q[:, :2])


(V, tv), (R, tr) = around(np.isin(c, [1, 3, 4, 5]), 11.0), around(c == 6, 6.0); out = []
for i in near:
    g = y[i] + W['baseElev']; a = tv.query_ball_point([x[i], -z[i]], max(r[i], 1.2)); b = tr.query_ball_point([x[i], -z[i]], 6.0); q = (V[a, 2] - g) / h[i] if a else np.zeros(0)
    roof = np.percentile(R[b, 2] - g, 90) if len(b) > 5 else 0; mid, top = ((q > .3) & (q < .9)).sum(), ((q >= .9) & (q < 1.2)).sum()
    if (mid <= max(2, .15 * top) and roof > h[i] - 5) or ((q > .15).sum() < 3 and h[i] / r[i] > 4.5): out.append(int(i))
json.dump([[round(float(x[i]), 2), round(float(z[i]), 2)] for i in out], open(os.path.join(ROOT, 'tools', 'vegetation', 'no_tree.json'), 'w')); print(len(near), 'trees within 3.5 m of a wall,', len(out), 'of them echoes of the building; heights', np.percentile(h[out], [0, 25, 50, 75, 100]).round(1))
