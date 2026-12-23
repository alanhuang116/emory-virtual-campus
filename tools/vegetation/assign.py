"""Give every measured tree a species and a model. Deterministic: the same trees.bin.gz always gives the same wood.

There is no public species survey of the campus trees. What is known for each tree is its height, crown radius, place (wood,
lawn, street, beside a building) and a weak hint whether it is evergreen. This tool combines those with
  * the usual make-up of upland oak-hickory-pine woods and of planted grounds in the Atlanta Piedmont,
  * the shape that a species reaches (a 30 m tree with a 3 m crown is a pine or a poplar, not an open-grown oak),
  * neighbourhood: woods change slowly between pine stands and hardwood coves, streets and walks are planted in runs of one kind.

  python -I -X utf8 tools/vegetation/assign.py        -> public/assets/vegetation/placement.bin.gz
Layout: uint32 count, uint32 number of models, uint8 model[count] (255 = no tree here), uint8 crowding[count] (0 alone … 255 closed wood), uint8 base[count]
(height of the crown base x 255 / height of the tree; the runtime stretches the model so that its crown starts there), int8 dx[core], int8 dz[core] (the trunk
stands so many decimetres beside the middle of the crown, because nobody plants a tree in a walk).
Trees that really stand in paving are listed in tools/vegetation/pits.json as [x, z, radius of the pit] for the ground tools, which cut them into the paving.
No trunk stands in a lane or in a wall: the lanes are the lines and widths that the ground tools measured (.cache/ground/ways_smooth.pkl), the walls are what the
modelled buildings enclose near the ground (maps.py; courts and terraces are open). Echoes of buildings that were taken for trees are listed in no_tree.json (echoes.py).
"""
import gzip, json, os, pickle, sys
import cv2, shapely
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); A = os.path.join(ROOT, 'public', 'assets')
world = json.load(open(os.path.join(A, 'world', 'world.json'))); kit = json.load(open(os.path.join(A, 'vegetation', 'models.json')))
b = gzip.open(os.path.join(A, *world['trees']['file'].split('/'))).read(); N = world['trees']['count']; assert len(b) >= N * 22, 'tree file and world.json disagree'
x, z, y, h, r = np.frombuffer(b, np.float32, N * 5).reshape(5, N).astype(np.float64); ev = np.frombuffer(b, np.uint8, N, N * 20) / 255; st = np.frombuffer(b, np.uint8, N, N * 21)
base = np.frombuffer(b, np.uint8, N, N * 22) / 255 if len(b) >= N * 23 else np.full(N, .35)  # below this share of the height lie 8 % of the lidar echoes of the crown
SP = ['white_oak', 'willow_oak', 'red_maple', 'tulip', 'pine', 'magnolia', 'sweetgum', 'beech', 'dogwood', 'crape', 'cherry', 'holly', 'cedar']; EVERGREEN = np.isin(SP, ['pine', 'magnolia', 'holly', 'cedar'])


def noise(px, pz, cell, seed):
    """Value noise 0..1 over the map, independent of the order of the trees."""
    gx, gz = px / cell, pz / cell; i, j = np.floor(gx).astype(np.int64), np.floor(gz).astype(np.int64); fx, fz = gx - i, gz - j; fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    H = lambda a, c: rnd(a * 73856093 ^ c * 19349663 ^ seed * 83492791)
    return (H(i, j) * (1 - fx) + H(i + 1, j) * fx) * (1 - fz) + (H(i, j + 1) * (1 - fx) + H(i + 1, j + 1) * fx) * fz


def rnd(k):
    k = np.asarray(k, np.int64).astype(np.uint64); k ^= k >> np.uint64(33); k = (k * np.uint64(0xff51afd7ed558ccd)); k ^= k >> np.uint64(33); k = (k * np.uint64(0xc4ceb9fe1a85ec53)); k ^= k >> np.uint64(33); return (k >> np.uint64(11)).astype(np.float64) / 2 ** 53


key = np.round(x * 10).astype(np.int64) * 1000003 ^ np.round(z * 10).astype(np.int64) * 998244353; u = lambda s: rnd(key ^ (s * 0x9E3779B9))
# crowding: crown area within 14 m of the trunk, and are the neighbours as tall?
T = cKDTree(np.c_[x, z]); pairs = T.query_ball_point(np.c_[x, z], 14.0, workers=-1); crowd = np.zeros(N); area = np.pi * r ** 2
for i, p in enumerate(pairs): p = np.asarray(p); crowd[i] = (area[p] * np.clip(h[p] / max(h[i], 1), 0, 1.2)).sum() - area[i]
crowd = np.clip(crowd / (np.pi * 14 ** 2) * 1.35 - 0.12, 0, 1); wood = (st == 0) | (crowd > 0.55); inner = crowd > .72  # trees at the edge of a wood keep their lower branches

G = json.load(open(os.path.join(A, 'world', 'world.json')))['terrain']['core']  # low ground near the creeks: more poplar and beech
low = noise(x, z, 260, 5) * 0.6 + np.clip((np.median(y) - y) / 18, -0.4, 0.6)
def table(**k): return np.array([k.get(s, 0.0) for s in SP])
WOOD = table(white_oak=.23, willow_oak=.11, red_maple=.05, tulip=.19, pine=.85, sweetgum=.06, beech=.05)
UNDER = table(red_maple=.40, beech=.18, dogwood=.14, holly=.13, sweetgum=.06, cedar=.03, magnolia=.03, tulip=.03)
BIG = table(white_oak=.36, willow_oak=.27, tulip=.08, pine=.13, beech=.05, sweetgum=.06, red_maple=.03, magnolia=.02)
MID = table(white_oak=.17, willow_oak=.21, red_maple=.21, magnolia=.11, sweetgum=.06, beech=.04, holly=.05, cherry=.05, cedar=.03, pine=.05, tulip=.02)
SMALL = table(dogwood=.18, crape=.19, cherry=.15, magnolia=.09, holly=.09, red_maple=.17, willow_oak=.08, cedar=.04, white_oak=.01)
STREET_MID = table(willow_oak=.33, red_maple=.37, cherry=.07, white_oak=.08, sweetgum=.05, crape=.05, magnolia=.03, holly=.02); STREET_SMALL = table(crape=.36, red_maple=.27, cherry=.17, willow_oak=.10, dogwood=.08, holly=.02)
WALL_MID = table(magnolia=.21, holly=.13, red_maple=.17, willow_oak=.18, white_oak=.10, cherry=.06, cedar=.05, crape=.05, dogwood=.03, sweetgum=.02); WALL_SMALL = table(crape=.27, holly=.19, dogwood=.15, magnolia=.11, cherry=.10, red_maple=.12, cedar=.06)

P = np.zeros((N, len(SP))); big, mid = h >= 16, (h >= 8.5) & (h < 16)
for sel, t in [(wood & (h >= 15), WOOD), (wood & (h < 15), UNDER), (~wood & big, BIG), (~wood & mid, MID), (~wood & (h < 8.5), SMALL), (~wood & (st == 2) & mid, STREET_MID), (~wood & (st == 2) & (h < 8.5), STREET_SMALL), (~wood & (st == 3) & mid, WALL_MID), (~wood & (st == 3) & (h < 8.5), WALL_SMALL)]: P[sel] = t
S = {s: i for i, s in enumerate(SP)}; slim = np.log(np.clip(r / h, 0.05, 1.2) / 0.19)
# crown shape: each species has a usual radius-to-height ratio (log scale) and tolerance
SHAPE = {'pine': (-.45, .45), 'tulip': (-.25, .5), 'cedar': (-.1, .45), 'sweetgum': (0, .5), 'white_oak': (.45, .6), 'willow_oak': (.4, .6), 'beech': (.35, .6), 'red_maple': (.2, .6), 'magnolia': (.4, .55), 'holly': (.15, .5), 'dogwood': (.85, .6), 'cherry': (.8, .6), 'crape': (.6, .6)}
for s, (m, w) in SHAPE.items(): P[:, S[s]] *= np.exp(-0.5 * np.clip((slim - m - np.where(wood, -.25, 0)) / w, -2.6, 2.6) ** 2)
# pines carry high crowns, magnolias, hollies and cedars are green to the ground
seen = np.where(st == 4, .35, base); P[:, S['pine']] *= np.exp(np.clip((seen - .42) * 3.5, -1.1, .7)); P[:, [S['magnolia'], S['holly'], S['cedar']]] *= np.where(st == 4, 1, np.exp(np.clip((.33 - seen) * 7, -2.2, .7) - np.clip((seen - .42) * 14, 0, 6)))[:, None]  # with a crown that starts higher than that they would look like balls on a stick
P *= np.where(EVERGREEN[None], np.exp(np.clip((ev - np.where(st == 4, ev, .16)) * 3.2, -.6, 2.2))[:, None], 1)
stand = noise(x, z, 95, 1) * .6 + noise(x, z, 38, 2) * .4; P[:, S['pine']] *= np.where(wood, np.exp((stand - .5) * 7), 1); P[:, [S['tulip'], S['beech']]] *= np.where(wood, np.exp(low * 1.6), 1)[:, None]
# limits of growth
for s, lo, hi in [('dogwood', 0, 9.5), ('crape', 0, 9.5), ('cherry', 0, 11), ('holly', 0, 14), ('cedar', 0, 15), ('magnolia', 0, 20), ('pine', 9, 60), ('tulip', 9, 60), ('beech', 6, 40)]: P[(h < lo) | (h > hi), S[s]] = 0
P[r > 3.8, S['crape']] *= .02  # crape myrtles stay slender
# where the crown should begin. In woods the echoes of the undergrowth count for the tall tree above it, so the measured value is too low there.
want = np.where(st == 4, .37 + (u(31) - .5) * .18 + (crowd - .5) * .14, base); want = np.where(wood & (h > 14) & (st != 4), np.clip(want * 1.12, .28, .70), want); want = np.clip(want, .06, .70)
# A model is stretched to the measured height, width and crown base. A species whose crowns have quite another proportion than this one would look squeezed.
M = [m for m in kit['models'] if m['kind'] == 'tree']; flat = np.log((1 - want) * h / (2 * r)); crown = lambda m: np.log((1 - m['b8']) * m['H'] / (2 * m['rc']))
for i, s in enumerate(SP): off = np.min([np.abs(crown(m) - flat) for m in M if kit['species'][m['sp']]['name'] == s], 0); P[:, i] *= np.where(st == 4, 1, np.maximum(np.exp(-.5 * (np.clip(off - .28, 0, None) / .28) ** 2), .02))
P /= P.sum(1, keepdims=True)
# planted runs: the draw comes from the place for street and wall trees, from the tree itself in woods and on lawns
q = u(3); run = noise(x, z, 46, 11); order = np.argsort(np.argsort(run, kind='stable'), kind='stable') / N; q = np.where(~wood & np.isin(st, [2, 3]) & (u(4) < .62), order, q); pick = (np.cumsum(P, 1) < q[:, None]).sum(1).clip(0, len(SP) - 1)

# Trees that stand free. The survey was flown while they were bare: where limbs rise steeply from a low fork it saw the upper twigs, in leaf the foliage hangs much lower. Photographs of the Quad show the fork at
# 3 to 4 m and the lowest leaves at 4 to 6 m of trees with 8 % of their echoes below 10 to 13 m. In closed woods the lower branches are dead, there the echoes are right. Two or three large trees on a lawn are no wood:
# what counts is how much of the ground within 30 m lies under crowns (the woods of the campus 0.6 to 0.85, the Quad 0.2 to 0.5).
bx, bz, bs = -760, -1100, 1720; disc_ = np.zeros((bs * 2, bs * 2), np.uint8); inb = (x > bx) & (x < bx + bs) & (z > bz) & (z < bz + bs)
for i in np.flatnonzero(inb & (h > 9)): cv2.circle(disc_, (int((x[i] - bx) * 2), int((z[i] - bz) * 2)), max(int(r[i] * 1.9), 1), 1, -1)
ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (121, 121)).astype(np.float32); closed = np.ones(N); closed[inb] = cv2.filter2D(disc_.astype(np.float32), -1, ker / ker.sum(), borderType=cv2.BORDER_REPLICATE)[((z[inb] - bz) * 2).astype(int), ((x[inb] - bx) * 2).astype(int)]
free = np.where(st == 4, 0, 1 - np.clip((closed - .50) / .16, 0, 1)); free = free * free * (3 - 2 * free); broad = np.isin(pick, [S[s] for s in ('white_oak', 'willow_oak', 'red_maple', 'tulip', 'sweetgum', 'beech')])
leafed = lambda b, k: np.where(b > .24, .24 + (b - .24) * k, b); want = np.where(broad, want + (leafed(np.clip(base, .06, .70), np.where(h > 9, .30, .55)) - want) * free, want)
pick = np.where((pick == S['beech']) & (h < 15) & wood & (free >= .5), S['red_maple'], pick)  # what stands below the giants of a lawn is a planted maple, no young beech of the woods
wood, inner = wood & (free < .5), inner & (free < .5); flat = np.log((1 - want) * h / (2 * r)); crowd = np.where(free > 0, crowd * (1 - .55 * free), crowd)

names = [s['name'] for s in kit['species']]; model = np.zeros(N, np.uint8); cost = np.full(N, 9.0)
for m in M:
    s = names[m['sp']]; i = kit['models'].index(m); us = m['id'] == 'understory'; forest = 'forest' in m['id'] or us; c = 1.0 * np.abs(np.log(h / m['H'])) + .85 * np.abs(np.log(r / m['rc'])) + .5 * np.abs(np.log(h / m['H']) - np.log(r / m['rc'])) + np.where(wood == forest, 0, np.where(inner == forest, .25, .5)) + np.where(st == 4, 0, 1.1) * np.clip(np.abs(crown(m) - flat) - .15, 0, None) + .22 * u(20 + i) + .30 * np.abs(np.log(want / m['b8'])).clip(0, 1.5); ok = (pick == S['red_maple']) & ~wood & (h > 15) & (r > 5.5) if s == 'sugar_maple' else pick == S[s]  # large maples that stand free are sugar maples: there is no other shape for them
    if us: ok |= (pick == S['beech']) & (h < 15) & wood
    t = ok & (c < cost); model[t] = i; cost[t] = c[t]
sx = r / np.array([m['rc'] for m in kit['models']])[model]; sy = h / np.array([m['H'] for m in kit['models']])[model]
# free height over walks and streets, and room for the mower on lawns; evergreens that are green to the ground keep their skirts where nobody walks
SF = world['surface']; live, next_ = os.path.join(A, *SF['file'].split('/')), os.path.join(ROOT, '.cache', 'ground', 'stage', *SF['file'].split('/'))  # a ground that is ready but not yet published counts already
sf = np.frombuffer(gzip.open(next_ if os.path.exists(next_) and os.path.getmtime(next_) > os.path.getmtime(live) else live).read(), np.uint8).reshape(SF['rows'], SF['cols'])
def code(px, pz): c, w = np.floor((px - SF['x0']) / SF['res']).astype(int), np.floor((SF['y1'] + pz) / SF['res']).astype(int); ok = (c >= 0) & (w >= 0) & (c < SF['cols']) & (w < SF['rows']); return np.where(ok, sf[w.clip(0, SF['rows'] - 1), c.clip(0, SF['cols'] - 1)], 0)
walk, road = np.zeros(N, bool), np.zeros(N, bool); near = np.nonzero(st != 4)[0]; low_green = np.isin(pick, [S['magnolia'], S['holly'], S['cedar']])[near]
for k in range(28): a, f = k * 2.39996, np.sqrt((k + .5) / 28); q = code(x[near] + np.cos(a) * r[near] * f, z[near] + np.sin(a) * r[near] * f); use = ~low_green | (f < .62); walk[near] |= use & np.isin(q, [1, 2, 7, 8, 12, 19]); road[near] |= use & (q == 3)
# The lidar gives the middle of a crown. Where that lies over paving, the trunk stands on the nearest soft ground, 0.9 m from its edge if there is room. Farther
# away than the crown allows, the aerial photograph of October 2025 decides: what it does not show is no tree (roof edges, lamps, plant on roofs), the rest has a pit.
NO_TREE = [(488, -403), (488, -400), (-371, -947), (-375, -944), (-372, -946), (468, -286), (85, -341), (83, -343), (85, -347), (288, -502), (-370, -18), (-559, 477), (478, -445), (583, -73), (-14, -389), (-13, -403), (-317, 196), (-65, -911)]
FALSE = os.path.join(ROOT, 'tools', 'vegetation', 'no_tree.json'); NO_TREE += json.load(open(FALSE)) if os.path.exists(FALSE) else []
PITS = os.path.join(ROOT, 'tools', 'vegetation', 'pits.json'); old = np.array(json.load(open(PITS)) if os.path.exists(PITS) else []).reshape(-1, 3)
def burn(shapes):
    m = np.zeros(sf.shape, np.uint8)
    for g in shapely.get_parts(shapes): cv2.fillPoly(m, [np.round(((np.asarray(e.coords)[:, :2] - [SF['x0'], SF['y1']]) * [1, -1] / SF['res'] - .5) * 16).astype(np.int32) for e in [g.exterior, *g.interiors]], 1, 8, 4)
    return m > 0
spot = shapely.points(old[:, 0], -old[:, 1]); strip = shapely.union_all(shapely.buffer(spot, old[:, 2] + .9)).buffer(1.6).buffer(-1.6); hard = ~np.isin(sf, [0, 4, 5, 13, 14, 15, 20, 21])
hard |= (sf == 4) & burn(shapely.union_all([*shapely.buffer(spot, old[:, 2] + .6), *[g for g in shapely.get_parts(strip) if g.area > 24]]))  # pits found by an earlier run are beds in the ground by now: here they count as the paving round them
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from maps import houses
F = os.path.join(ROOT, '.cache', 'ground', 'final.pkl'); wall = cv2.resize(houses(pickle.load(open(F, 'rb'))).astype(np.float32), sf.shape[::-1], interpolation=cv2.INTER_AREA) > .5 if os.path.exists(F) else np.zeros(sf.shape, bool); hard |= wall; off = (distance_transform_edt(~wall) - distance_transform_edt(wall)) * SF['res']  # metres from the next wall, negative inside
room = distance_transform_edt(~hard) * SF['res']; CO = np.arange(N) < world['trees']['core']; col, row = np.floor((x - SF['x0']) / SF['res']).astype(int).clip(0, SF['cols'] - 1), np.floor((SF['y1'] + z) / SF['res']).astype(int).clip(0, SF['rows'] - 1)
gone = np.zeros(N, bool); dx, dz = np.zeros(N), np.zeros(N); lim = np.maximum(2.0, .45 * r)
for a, c in NO_TREE: gone |= CO & (np.hypot(x - a, z - c) < 1.6)
for need, who in ((1.4, pick == S['crape']), (.9, True), (.55, True)):  # several stems need more room; first a comfortable place, then a narrow one
    d, (ri, ci) = distance_transform_edt(room < need, return_indices=True); d = d[row, col] * SF['res']; t = CO & ~gone & who & (room[row, col] < need) & (d <= lim) & (dx == 0) & (dz == 0)
    dx[t] = ((ci[row, col] + .5) * SF['res'] + SF['x0'] - x)[t]; dz[t] = ((ri[row, col] + .5) * SF['res'] - SF['y1'] - z)[t]
stands = lambda: CO & ~gone & hard[row, col] & (dx == 0) & (dz == 0); made = np.min(np.hypot(x[:, None] - old[:, 0], z[:, None] - old[:, 1]), 1) < 1.2 if len(old) else np.zeros(N, bool); made &= sf[row, col] == 4  # an opening in the paving waits for it
E = json.load(open(os.path.join(ROOT, 'tools', 'vegetation', 'edits.json'), encoding='utf8')); known = np.zeros(N, bool)  # what is corrected by hand stays
for k in ('move', 'make', 'lift', 'crown'):
    for e in E.get(k, []): known |= np.hypot(x + dx - e[0], z + dz - e[1]) < 3
d, (ri, ci) = distance_transform_edt(room < .55, return_indices=True); d = d[row, col] * SF['res']; t = stands() & ~made & ~known & (d <= np.maximum(4.0, .9 * r)); dx[t] = ((ci[row, col] + .5) * SF['res'] + SF['x0'] - x)[t]; dz[t] = ((ri[row, col] + .5) * SF['res'] - SF['y1'] - z)[t]
import rasterio  # near infrared against red: leaves or none
with rasterio.open(os.path.join(ROOT, '.cache', 'geo', 'naip_reg.tif')) as im: red, _, _, nir = im.read().astype(np.float32); leafy = (nir - red > .08 * (nir + red)).astype(np.float32)
for i in np.flatnonzero(stands() & ~made & ~known):
    u, v = (z[i] + 960) / .3, (x[i] + 620) / .3; k = int(min(r[i], 3) * .8 / .3); q = leafy[max(int(u) - k, 0):int(u) + k + 1, max(int(v) - k, 0):int(v) + k + 1]; gone[i] = q.mean() < .33
pit = CO & ~gone & hard[row, col] & (dx == 0) & (dz == 0)
# A crown over a street does not mean a trunk in it: that stands behind the kerb. If there is no place for it within reach of the crown, the echo came from a neighbour.
sys.path.insert(0, os.path.join(ROOT, 'tools', 'ground')); from ribbon import ribbon
way = [w for w in pickle.load(open(os.path.join(ROOT, '.cache', 'ground', 'ways_smooth.pkl'), 'rb')) if w['road'] and not w['hidden']]; lane = burn([g for w in way for g in shapely.get_parts(ribbon(w['line'], w['wid'], .2)) if g.geom_type == 'Polygon'])
kerb = (distance_transform_edt(~lane) - distance_transform_edt(lane)) * SF['res']; cell = lambda v, o, m: np.floor((v - o) / SF['res']).astype(int).clip(0, m - 1); here = cell(z + dz, -SF['y1'], SF['rows']), cell(x + dx, SF['x0'], SF['cols']); bad = np.flatnonzero(CO & ~gone & ((kerb[here] < .45) | (off[here] < .45))); count = [0, 0, 0]
for i in bad[np.argsort(-h[bad])]:
    reach = np.clip((1.0 if h[i] > 15 else .75) * r[i], 3.5, 10); k = int(reach / SF['res']) + 2; a, c = row[i], col[i]; w = np.s_[max(a - k, 0):a + k + 1, max(c - k, 0):c + k + 1]; px, pz = np.meshgrid((np.arange(sf.shape[1])[w[1]] + .5) * SF['res'] + SF['x0'], (np.arange(sf.shape[0])[w[0]] + .5) * SF['res'] - SF['y1'])
    d = np.hypot(px - x[i], pz - z[i]); o = np.flatnonzero(CO & ~gone & (np.abs(x - x[i]) < reach + 12) & (np.abs(z - z[i]) < reach + 12)); o = o[o != i]; lone = np.min(np.hypot(px[..., None] - (x + dx)[o], pz[..., None] - (z + dz)[o]), -1) > 1.8 if len(o) else np.ones(d.shape, bool)
    for t, (ok, far) in enumerate((((room[w] >= .9) & (kerb[w] >= .9) & (off[w] >= .9), reach), ((room[w] >= .55) & (kerb[w] >= .75) & (off[w] >= .75), reach), (hard[w] & (kerb[w] >= .9) & (off[w] >= .9), 2.5))):
        q = np.where(ok & lone & (d <= far), d, 99)
        if q.min() < 99: j = np.unravel_index(q.argmin(), q.shape); dx[i], dz[i] = px[j] - x[i], pz[j] - z[i]; pit[i] = t == 2; count[t == 2] += 1; break
    else: gone[i] = True; pit[i] = False; count[2] += 1
print('trunks in a lane, on its kerb or in a wall', len(bad), ': moved to soft ground', count[0], ', to an island', count[1], ', dropped', count[2])
model[gone] = 255; json.dump([[round(float(a), 2), round(float(c), 2), round(float(e), 2)] for a, c, e in zip((x + dx)[pit], (z + dz)[pit], np.clip(.55 + .035 * h[pit], .7, 1.4))], open(PITS, 'w')); dx, dz = (np.round(v * 10).clip(-127, 127).astype(np.int8) for v in (dx, dz))
print('trunks moved off the paving', int(((dx != 0) | (dz != 0)).sum()), 'median m', round(float(np.median(np.hypot(dx, dz)[(dx != 0) | (dz != 0)])) / 10, 1), 'in pits', int(pit.sum()), 'no tree', int(gone.sum()))
model_ = np.where(gone, 0, model); b8, lowest = (np.array([m[k] for m in kit['models']])[model_] for k in ('b8', 'low')); skirt = np.isin(pick, [S['magnolia'], S['holly'], S['cedar']]); clear = np.where(road & (h > 9), 3.6, np.where(walk | road, 2.6, np.where(skirt | wood, .25, 1.7)))
clear = np.minimum(clear, h * np.where(walk | road, .52, .34)); want = np.maximum(want, clear / h * (b8 / np.maximum(lowest, .72 * b8)).clip(1, 1.4)).clip(.04, .72)  # the runtime takes away what hangs below 0.72 of the crown base
want = np.minimum(want, np.maximum(1 - .8 * r / h, np.minimum(clear / h * 1.4, .55)))  # a crown is never a flat plate
out = np.concatenate([np.frombuffer(np.array([N, len(kit['models'])], np.uint32).tobytes(), np.uint8), model, np.round(crowd * 255).astype(np.uint8), np.round(want * 255).astype(np.uint8), dx[CO].view(np.uint8), dz[CO].view(np.uint8)]); f = os.path.join(A, 'vegetation', 'placement.bin.gz')
with open(f, 'wb') as fh:
    with gzip.GzipFile(fileobj=fh, mode='wb', compresslevel=9, mtime=0) as g: g.write(out.tobytes())
print(N, 'trees', os.path.getsize(f) // 1024, 'KB'); C = world['trees']['core']
for lab, sel in [('core wood', wood & (np.arange(N) < C)), ('core lawn', ~wood & (st == 1)), ('street', ~wood & (st == 2)), ('wall', ~wood & (st == 3)), ('ring', st == 4)]:
    c = np.bincount(pick[sel], minlength=len(SP)) / max(sel.sum(), 1); print(f'{lab:10s} {sel.sum():6d}', ' '.join(f'{s}:{v * 100:.0f}' for s, v in zip(SP, c) if v > .004))
for lab, sel in [('wood', st == 0), ('lawn', st == 1), ('street', st == 2), ('wall', st == 3), ('ring', st == 4)]: print('crown base', lab, 'm', np.percentile((want * h)[sel], [5, 25, 50, 75, 95]).round(1), 'lowest leaf m', np.percentile((want * h * (lowest / b8).clip(.72, 1))[sel], [1, 5, 50]).round(1), 'stretch of trunk', np.percentile((want / b8)[sel], [5, 50, 95]).round(2))
for n, v in (('scale xz', sx), ('scale y', sy)): print(n, np.percentile(v[:C], [1, 5, 25, 50, 75, 95, 99]).round(2), 'ring', np.percentile(v[C:], [1, 5, 50, 95, 99]).round(2))
print('models', ' '.join(f"{m['id']}:{n}" for m, n in zip(kit['models'], np.bincount(model_[:C], minlength=len(kit['models']))) if n))
