"""Rings of pine straw and mulch around the trees that stand in mown grass, for the ground mesh (tools/ground) and the lawn.

  python -I -X utf8 tools/vegetation/rings.py       -> public/assets/vegetation/rings.bin.gz     Float32 x, z, radius per ring

On the Quadrangle every tree has one, 1.5 to 3 m in radius for the big oaks; elsewhere on the campus most, in private gardens few.
Run it after assign.py, whose models give the thickness of the trunks.
"""
import gzip, json, os
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); A = os.path.join(ROOT, 'public', 'assets')
world = json.load(open(os.path.join(A, 'world', 'world.json'))); kit = json.load(open(os.path.join(A, 'vegetation', 'models.json')))['models']; T = world['trees']; N, C = T['count'], T['core']
b = gzip.open(os.path.join(A, *T['file'].split('/'))).read(); x, z, y, h, r = (v[:C].astype(np.float64) for v in np.frombuffer(b, np.float32, N * 5).reshape(5, N)); st = np.frombuffer(b, np.uint8, N, N * 21)[:C]
p = gzip.open(os.path.join(A, 'vegetation', 'placement.bin.gz')).read(); assert np.frombuffer(p, np.uint32, 2)[0] == N, 'run assign.py first'; model = np.frombuffer(p, np.uint8, N, 8)[:C]; there = model < 255; model = np.where(there, model, 0); dx, dz = np.frombuffer(p, np.int8, 2 * C, 8 + 3 * N).reshape(2, C) / 10
get = lambda k: np.array([m[k] for m in kit])[model]; kind = np.array([m['id'] for m in kit])[model]; dbh = get('dbh') * np.sqrt(r / get('rc') * h / get('H'))
S = world['surface']; sf = np.frombuffer(gzip.open(os.path.join(A, *S['file'].split('/'))).read(), np.uint8).reshape(S['rows'], S['cols'])


def code(px, pz):
    c, w = np.floor((px - S['x0']) / S['res']).astype(int), np.floor((S['y1'] + pz) / S['res']).astype(int); return sf[w.clip(0, S['rows'] - 1), c.clip(0, S['cols'] - 1)]


def rnd(s):
    k = (np.round(x * 10).astype(np.int64) * 1000003 ^ np.round(z * 10).astype(np.int64) * 998244353 ^ s * 0x9E3779B9).astype(np.uint64)
    for m in (0xff51afd7ed558ccd, 0xc4ceb9fe1a85ec53): k ^= k >> np.uint64(33); k = k * np.uint64(m)
    k ^= k >> np.uint64(33); return (k >> np.uint64(11)).astype(np.float64) / 2 ** 53


with np.errstate(over='ignore'): u, v = rnd(1), rnd(2)
x, z = x + dx, z + dz  # the foot of the trunk
q = ((x + 25) / 120) ** 2 + ((z + 15) / 95) ** 2; quad = q < 1.05  # the Quadrangle and the lawns round it
around = np.stack([code(x + np.cos(a) * d, z + np.sin(a) * d) for d in (.4, 1.6) for a in np.arange(6) * np.pi / 3]); lawn = np.isin(around, [0]).mean(0); garden = np.isin(around, [13, 14, 15]).mean(0); woods = np.isin(around, [5, 20, 21]).mean(0)
chance = np.where(quad, 1.0, np.where(garden > .4, .15, np.where(st == 2, .82, .74))); keep = there & (st != 0) & (dbh > .07) & (woods < .35) & (lawn + garden > .3) & (u < chance)
size = np.clip(.75 + 1.75 * dbh, .9, 2.5) * (.86 + .34 * v) * np.where(quad, 1.18, 1.0); skirt = np.isin(kind, ['magnolia_l', 'magnolia_s', 'holly', 'cedar']); size = np.where(skirt, np.maximum(size, r * .62), size)  # under low evergreens nothing is mown
out = np.stack([x, z, size], 1)[keep].astype(np.float32); f = os.path.join(A, 'vegetation', 'rings.bin.gz')
with open(f, 'wb') as fh:
    with gzip.GzipFile(fileobj=fh, mode='wb', compresslevel=9, mtime=0) as g: g.write(out.tobytes())
print(len(out), 'rings', os.path.getsize(f) // 1024, 'KB; radius', np.percentile(out[:, 2], [5, 50, 95]).round(2), 'on the Quadrangle', int((keep & quad).sum()), 'of', int(quad.sum()))
