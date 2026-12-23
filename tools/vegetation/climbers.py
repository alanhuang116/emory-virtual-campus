"""Ivy on the retaining walls of the campus.

  python -X utf8 tools/vegetation/climbers.py [--list] [--out FILE]      -> public/assets/vegetation/climbers.bin.gz

Lines and heights of the walls come from the ground layout (.cache/ground/walls.pkl), the faces from the models of the walls (.cache/buildings/ground-*.npz).  About every third
wall is planted, always the same ones: common ivy (Hedera helix) that hangs over the coping where soil lies behind the wall, or climbs from the foot where soil lies before it, and
Boston ivy (Parthenocissus tricuspidata, red in autumn) that climbs.  Shoots grow over the wall, with clumps of leaves that become smaller towards their tips; the coping and a strip
of ground behind it are covered where strands hang down.  Walls of buildings that the photographs show with ivy stand in ASKED.  Run it again when the ground layout changes.  Read by src/world/vegetation/undergrowth.ts.

File: u32 cells c of 8 m, u32 clumps n; per cell u16 row * 180 + column (from -620, -960), u16 clumps in it; per clump u8 x[n], z[n] (1/32 m inside the cell), u16 y[n] (cm above
-100 m), u8 yaw[n] (1/256 turn from south to east, direction in which the wall faces; for a clump that lies: 0 on the coping, 1 on the ground), u8 size[n] (1/40, + 64 Boston ivy, + 128 lies).
"""
import glob, gzip, json, os, pickle, struct, sys, zlib
import numpy as np, shapely
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from maps import A, ROOT, ground, gz
names = [m['name'] for m in json.load(open(os.path.join(ROOT, 'tools', 'buildings', 'materials.json'), encoding='utf8'))]; STONE = {names.index(n) for n in ('concrete_stained', 'granite_ashlar', 'rubble_stone', 'concrete_white', 'cast_stone', 'concrete_smooth') if n in names}
SOIL = np.isin(np.arange(256), [0, 4, 5, 13, 20]); S = np.frombuffer(gz(os.path.join(A, 'world', 'surface.bin.gz')), np.uint8)[-2880 * 2880:].reshape(2880, 2880)
def soil(x, y): return SOIL[S[np.clip(((960 - np.asarray(y)) * 2).astype(int), 0, 2879), np.clip(((np.asarray(x) + 620) * 2).astype(int), 0, 2879)]]
def wave(s, metres, g):
    """Smooth noise 0 … 1 along the wall."""
    v = g.random(int(np.max(s, initial=0) / metres) + 3); u = s / metres + g.random(); i = np.minimum(u.astype(int), len(v) - 2); f = u - i; f = np.clip(f * f * (3 - 2 * f), 0, 1); return v[i] * (1 - f) + v[i + 1] * f
# line (x, north) with the planted side on the right hand, height of the soil at the foot, how high the shoots go, model whose faces carry them
ASKED = [dict(xy=[(-216.9, -181.3), (-215.1, -183.8), (-214.75, -185.7), (-215.1, -187.6), (-216.2, -189.3)], foot=-15.28, high=2.0, model='oxford-road-building')]  # young plants on the white wall of the outer stairs
STEP = .12
def shoot(s, y, a, length, sizes, pull, wild, fork, g, out, depth=0):
    """A shoot on the wall from s (metres along it), y (height): `a` = angle from the direction it wants to grow in (up: y grows, down: y falls), with clumps of leaves that become smaller towards its tip, and side shoots."""
    n = max(1, int(length / STEP)); up = 1 if pull > 0 else -1
    for i in range(n):
        f = i / n; out.append((s, y, (sizes[0] + (sizes[1] - sizes[0]) * f ** 1.2) * g.uniform(.86, 1.14)))
        if depth < 2 and g.random() < fork * (1 - f * .6): shoot(s, y, a + g.choice([-1, 1]) * g.uniform(.5, 1.15), length * (1 - f) * g.uniform(.35, .75), (sizes[0] + (sizes[1] - sizes[0]) * f, sizes[1]), pull, wild, fork * .7, g, out, depth + 1)
        a = a * (1 - abs(pull)) + g.normal(0, wild); s += np.sin(a) * STEP; y += np.cos(a) * STEP * up
def apart(Q, near):
    """Leaves out what stands too close to an earlier one: Q = s, height, size; the distance goes with the sizes."""
    o = np.argsort(-Q[:, 2], kind='stable'); grid, keep = {}, []
    for i in o:
        s, y, z = Q[i]; c = int(s // .25), int(y // .25)
        if any((s - Q[j, 0]) ** 2 + (y - Q[j, 1]) ** 2 < (near * (z + Q[j, 2])) ** 2 for u in (-1, 0, 1) for v in (-1, 0, 1) for j in grid.get((c[0] + u, c[1] + v), ())): continue
        grid.setdefault(c, []).append(i); keep.append(i)
    return Q[np.sort(keep)] if keep else Q[:0]


T = []
for f in sorted(glob.glob(os.path.join(ROOT, '.cache', 'buildings', 'ground-*.npz'))):
    d = np.load(f, allow_pickle=True); k = np.isin(d['em0'][d['idx0'][:, 0], 0].astype(int), list(STONE)); T.append(d['pos0'].astype(float)[d['idx0'][k]])
for w in ASKED:
    d = np.load(os.path.join(ROOT, '.cache', 'buildings', w['model'] + '.npz'), allow_pickle=True); t = d['pos0'].astype(float)[d['idx0']]; c = t.mean(1); T.append(t[shapely.distance(shapely.LineString(w['xy']), shapely.points(c[:, 0], -c[:, 2])) < 3])
T = np.concatenate(T); T = T[:, :, [0, 2, 1]] * [1, -1, 1]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); area = np.linalg.norm(n, axis=1); k = area > 1e-7; T, n, area = T[k], n[k] / -area[k][:, None], area[k] / 2; C = T.mean(1)  # x, north, up (a mirrored frame: normals turned)
if (n[np.abs(n[:, 2]) > .9][:, 2] > 0).mean() < .5: n = -n


def scatter(k, density, g):
    """Points on the triangles k, so many to the square metre."""
    i = np.repeat(np.flatnonzero(k), g.poisson(area[k] * density)); u, v = g.random((2, len(i))); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]; t = T[i]; return t[:, 0] + (t[:, 1] - t[:, 0]) * u[:, None] + (t[:, 2] - t[:, 0]) * v[:, None], n[i]


out, note = [], []; W = pickle.load(open(os.path.join(ROOT, '.cache', 'ground', 'walls.pkl'), 'rb')) + [dict(xy=w['xy'], top=[w['foot'] + w['high']] * len(w['xy']), foot=[w['foot']] * len(w['xy']), what='young') for w in ASKED]
for w in W:
    xy = np.asarray(w['xy'], float)[:, :2]; L = shapely.LineString(xy); s0 = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]; top, foot = np.asarray(w['top'], float), np.asarray(w['foot'], float); H = float(np.mean(top - foot)); g = np.random.default_rng(zlib.crc32(repr(tuple(np.round(xy.mean(0) / 2).astype(int))).encode()))
    q = g.random(); r = g.random(4)
    if L.length < 4.5 or H < .6: continue
    m = np.linspace(.5, L.length - .5, max(3, int(L.length))); p = np.array([L.interpolate(v).coords[0] for v in m]); t = np.array([L.interpolate(min(v + .2, L.length)).coords[0] for v in m]) - np.array([L.interpolate(max(v - .2, 0)).coords[0] for v in m]); t /= np.maximum(np.hypot(*t.T), 1e-6)[:, None]; low = np.c_[t[:, 1], -t[:, 0]]  # towards the low side
    up, down = soil(*(p - low * .9).T).mean(), soil(*(p + low * .7).T).mean(); hang = up > .6; climb = down > .5
    # which wall carries what: (hanging ivy, climbing ivy, climbing Boston ivy)
    if 'what' in w: what = w['what']
    elif q < .20 and hang: what = 'hang'
    elif q < .29 and climb: what = 'climb'
    elif q < .43 and climb and H > 1.2: what = 'boston'
    elif q < .50 and hang and climb and H > 1.6: what = 'both'
    else: continue
    x0, y0 = xy.min(0) - .7; x1, y1 = xy.max(0) + .7; near = (C[:, 0] > x0) & (C[:, 0] < x1) & (C[:, 1] > y0) & (C[:, 1] < y1); P, N = scatter(near & (np.abs(n[:, 2]) < .3), 60.0, g); Q, _ = scatter(near & (n[:, 2] > .9), 11.0, g)
    def along(P): z = shapely.points(P[:, :2]); s = shapely.line_locate_point(L, z); return s, shapely.distance(L, z), np.c_[np.interp(s, m, low[:, 0]), np.interp(s, m, low[:, 1])]
    hangs, climbs, grid = [], [], np.arange(0, L.length + .1, .1); cover = np.zeros(len(grid))
    if not len(P): continue
    s, d, lw = along(P); ok = (d < .5) & ((N[:, :2] * lw).sum(1) > .5); P, N, s = P[ok], N[ok], s[ok]
    if len(P) < 20: continue
    base = np.array([L.interpolate(v).coords[0] for v in s]); off = ((P[:, :2] - base) * lw[ok]).sum(1); face = cKDTree(np.c_[s, P[:, 2]]); T_ = lambda v: np.interp(v, s0, top); real = np.min([np.interp(m, s0, foot), ground(*(p + low * .9).T), ground(*(p + low * 1.5).T)], 0) - .04; F_ = lambda v: np.interp(v, m, real)  # the layout knows the foot only roughly, and close to the wall the grid of the terrain is still on its way down
    if what in ('hang', 'both'):  # curtains of one to three stretches of the wall, strands of different length
        for _ in range(1 + int(g.poisson(L.length / 11))):
            half = g.uniform(1.4, 5.5); mid = g.uniform(.3, L.length - .3); deep = g.uniform(.5, 2.3); v = mid - half
            while v < mid + half:
                if .15 < v < L.length - .15: e = 1 - abs((v - mid) / half) ** 2.2; k = int(v * 10); cover[max(0, k - 2):k + 3] = np.maximum(cover[max(0, k - 2):k + 3], .35 + .65 * e); l = max(.12, min(deep * (.25 + .75 * e) * g.uniform(.25, 1.15), T_(v) - F_(v) + .1)); shoot(v, T_(v) + .16, g.normal(0, .30), l, (.90, .34), -.10, .18, .12, g, hangs)
                v += g.uniform(.09, .24)
    if what in ('climb', 'both', 'boston'):  # plants at the foot, whose shoots spread like a fan
        v = g.uniform(.4, 3.0)
        while v < L.length - .3:
            h = T_(v) - F_(v); reach = h * g.uniform(.30, 1.10) if g.random() < .8 else h * .2
            for _ in range(int(g.integers(9, 21))): a = np.clip(g.normal(0, .66), -1.4, 1.4); shoot(v + g.normal(0, .15), F_(v) + .02, a, max(.3, reach * g.uniform(.30, 1.10) * (.50 + .50 * np.cos(a))), (1.0, .32), .035, .17, .15, g, climbs)
            v += g.uniform(1.3, 5.5) if what != 'boston' else g.uniform(1.6, 3.4)
    if what == 'young':  # a few thin shoots from every plant, the wall shows between them
        v = g.uniform(.3, .8)
        while v < L.length - .2:
            for _ in range(int(g.integers(3, 7))): a = np.clip(g.normal(0, .5), -1.1, 1.1); shoot(v + g.normal(0, .08), F_(v) + .02, a, (T_(v) - F_(v)) * g.uniform(.30, 1.0) * (.55 + .45 * np.cos(a)), (.80, .28), .05, .16, .07, g, climbs)
            v += g.uniform(.8, 1.7)
    for Q_, red in ((hangs, 0), (climbs, 64 * (what == 'boston' or (what == 'both' and r[2] < .5)))):
        if not Q_: continue
        q = np.array(Q_); q = q[(q[:, 0] > .02) & (q[:, 0] < L.length - .02) & (q[:, 1] > F_(q[:, 0]) - .05)]; q = apart(q, .078); dd, ii = face.query(q[:, :2]); q, ii = q[dd < .24], ii[dd < .24]
        if not len(q): continue
        z = np.array([L.interpolate(v).coords[0] for v in q[:, 0]]); lw_ = np.c_[np.interp(q[:, 0], m, low[:, 0]), np.interp(q[:, 0], m, low[:, 1])]; xy_ = z + lw_ * off[ii][:, None]; y_ = np.minimum(q[:, 1], P[ii][:, 2] + .12); n_ = N[ii]; yaw = np.round(np.arctan2(n_[:, 0], -n_[:, 1]) / (2 * np.pi) * 256).astype(int) % 256
        out.append(np.c_[xy_, y_, yaw, np.clip(np.round(q[:, 2] * 40), 1, 63) + red])
    if what in ('hang', 'both'):  # over the coping, and in a strip of ground behind it
        s, d, _ = along(Q); ok = (d < .55) & (np.abs(Q[:, 2] - np.interp(s, s0, top)) < .55) & (g.random(len(s)) < np.interp(s, grid, cover) * 1.1); Q = Q[ok]; out.append(np.c_[Q + [0, 0, .01], np.zeros(len(Q)), np.round(g.uniform(.6, .95, len(Q)) * 40) + 128])
        v = np.arange(.15, L.length, .085); v = v[g.random(len(v)) < np.interp(v, grid, cover)]; o = .30 + .85 * g.random(len(v)) ** 1.4; b = np.array([L.interpolate(x).coords[0] for x in v]).reshape(-1, 2) - np.c_[np.interp(v, m, low[:, 0]), np.interp(v, m, low[:, 1])] * o[:, None]; b = b[soil(*b.T)] if len(b) else b
        if len(b): out.append(np.c_[b, ground(*b.T) + .03, np.ones(len(b)), np.round(g.uniform(.7, 1.1, len(b)) * 40) + 128])
    c_ = np.concatenate([[q[0] for q in hangs], [q[0] for q in climbs]]); e = np.bincount(np.clip(c_ / 3, 0, len(m)).astype(int)); k = int(np.argmin(np.abs(m - (np.argmax(e) + .5) * 3))); note.append((what, round(L.length), round(H, 1), *np.round(p[k] + low[k] * 6).astype(int), int(np.degrees(np.arctan2(-low[k][0], -low[k][1]))) % 360))
P = np.concatenate(out); P = P[(np.abs(P[:, 0] - 100) < 719) & (np.abs(P[:, 1] - 240) < 719)]; u, v = (P[:, 0] + 620) / 8, (960 - P[:, 1]) / 8; i, j = np.floor(u).astype(int), np.floor(v).astype(int); key = j * 180 + i; o = np.lexsort((np.floor((u - i) * 4), np.floor((v - j) * 4), key)); P, key, u, v = P[o], key[o], (u - i)[o], (v - j)[o]; cell, many = np.unique(key, return_counts=True)
data = struct.pack('<II', len(cell), len(P)) + cell.astype('<u2').tobytes() + many.astype('<u2').tobytes() + np.floor(u * 256).astype('u1').tobytes() + np.floor(v * 256).astype('u1').tobytes() + np.round((P[:, 2] + 100) * 100).astype('<u2').tobytes() + P[:, 3].astype('u1').tobytes() + P[:, 4].astype('u1').tobytes()
fn = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(A, 'vegetation', 'climbers.bin.gz')
with open(fn + '.tmp', 'wb') as fh:
    with gzip.GzipFile(fileobj=fh, mode='wb', compresslevel=9, mtime=0) as z: z.write(data)
os.replace(fn + '.tmp', fn); print(len(P), 'clumps in', len(cell), 'cells on', len(note), 'of', len(W), 'walls', {k: sum(q[0] == k for q in note) for k in ('hang', 'climb', 'boston', 'both', 'young')}, os.path.getsize(fn) // 1024, 'KB')
if '--list' in sys.argv: [print(*q) for q in sorted(note, key=lambda q: -q[1] * q[2])]
