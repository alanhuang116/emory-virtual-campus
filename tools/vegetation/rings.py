"""Rings of pine straw and mulch around the trees that stand in mown grass, for the ground mesh (tools/ground) and the lawn.

  python -I -X utf8 tools/vegetation/rings.py [--new]       -> public/assets/vegetation/rings.bin.gz     Float32 x, z, radius per ring

Without --new the rings that exist stay, and only those of trees changed in edits.json are taken away or follow their tree.  world/surface.bin.gz already
contains the rings of the last ground build: --new is for a map drawn without them.

On the Quadrangle every tree has one, 1.5 to 3 m in radius for the big oaks; elsewhere on the campus most, in private gardens few, in the thickets
(data/geo/thickets.json) none: nobody mows there.
Run it after assign.py, whose models give the thickness of the trunks, and after a change of edits.json (planted.py).
"""
import gzip, json, os, sys
import numpy as np, shapely
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from planted import planted

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); A = os.path.join(ROOT, 'public', 'assets')
T = planted(); C, kit, S = T['C'], T['M'], json.load(open(os.path.join(A, 'world', 'world.json')))['surface']; x, z, h, r, model, st, mx, mz = (T[k][:C] for k in ('x', 'z', 'h', 'r', 'model', 'status', 'mx', 'mz')); ax, az = T['ax'][:C], T['az'][:C]; there = model < 255; model = np.where(there, model, 0)
get = lambda k: np.array([m[k] for m in kit])[model]; kind = np.array([m['id'] for m in kit])[model]; dbh = get('dbh') * np.sqrt(r / get('rc') * h / get('H'))
sf = np.frombuffer(gzip.open(os.path.join(A, *S['file'].split('/'))).read(), np.uint8).reshape(S['rows'], S['cols'])


def code(px, pz):
    c, w = np.floor((px - S['x0']) / S['res']).astype(int), np.floor((S['y1'] + pz) / S['res']).astype(int); return sf[w.clip(0, S['rows'] - 1), c.clip(0, S['cols'] - 1)]


def rnd(s):
    k = (np.round(mx * 10).astype(np.int64) * 1000003 ^ np.round(mz * 10).astype(np.int64) * 998244353 ^ s * 0x9E3779B9).astype(np.uint64)
    for m in (0xff51afd7ed558ccd, 0xc4ceb9fe1a85ec53): k ^= k >> np.uint64(33); k = k * np.uint64(m)
    k ^= k >> np.uint64(33); return (k >> np.uint64(11)).astype(np.float64) / 2 ** 53


with np.errstate(over='ignore'): u, v = rnd(1), rnd(2)
q = ((x + 25) / 120) ** 2 + ((z + 15) / 95) ** 2; quad = q < 1.05  # the Quadrangle and the lawns round it
around = np.stack([code(x + np.cos(a) * d, z + np.sin(a) * d) for d in (.4, 1.6) for a in np.arange(6) * np.pi / 3]); lawn = np.isin(around, [0]).mean(0); garden = np.isin(around, [13, 14, 15]).mean(0); woods = np.isin(around, [5, 20, 21]).mean(0)
chance = np.where(quad, 1.0, np.where(garden > .4, .15, np.where(st == 2, .82, .74))); keep = there & (st != 0) & (dbh > .07) & (woods < .35) & (lawn + garden > .3) & (u < chance)
size = np.clip(.75 + 1.75 * dbh, .9, 2.5) * (.86 + .34 * v) * np.where(quad, 1.18, 1.0); skirt = np.isin(kind, ['magnolia_l', 'magnolia_s', 'holly', 'cedar']); size = np.where(skirt, np.maximum(size, r * .62), size)  # under low evergreens nothing is mown
out = np.stack([x, z, size], 1)[keep].astype(np.float32); f = os.path.join(A, 'vegetation', 'rings.bin.gz')
wild = shapely.union_all([shapely.Polygon(a['ring'], a['holes']).buffer(0) for a in json.load(open(os.path.join(ROOT, 'data', 'geo', 'thickets.json'), encoding='utf8'))['areas']])
if os.path.exists(f) and '--new' not in sys.argv:
    out = np.frombuffer(gzip.open(f).read(), np.float32).reshape(-1, 3).copy(); d, i = cKDTree(np.c_[ax, az]).query(out[:, :2]); mine = d < .06; ok = ~mine | there[i]; moved = mine & (np.hypot(x - ax, z - az)[i] > .06)
    onlawn = (lawn + garden)[i] > .3; out[moved, 0], out[moved, 1] = x[i[moved]], z[i[moved]]; out = out[ok & ~(moved & ~onlawn)]
n = len(out); out = out[~shapely.contains_xy(wild, out[:, 0], -out[:, 1])]; print(n - len(out), 'rings in thickets taken away')
with open(f, 'wb') as fh:
    with gzip.GzipFile(fileobj=fh, mode='wb', compresslevel=9, mtime=0) as g: g.write(out.tobytes())
print(len(out), 'rings', os.path.getsize(f) // 1024, 'KB; radius', np.percentile(out[:, 2], [5, 50, 95]).round(2), 'on the Quadrangle', int((keep & quad).sum()), 'of', int(quad.sum()))
