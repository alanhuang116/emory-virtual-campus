"""What grows in the beds of the campus: shrubs along the walls, clipped masses in the islands, borders of lily turf.

  python -I -X utf8 tools/vegetation/shrubs.py [--view x0,y0,x1,y1 out.png]      -> public/assets/vegetation/shrubs.bin.gz

Beds come from the ground layout (.cache/ground/final.pkl), doors and low windows from the buildings, benches, signs and lamps from the street
furniture (data/geo/props.json).  Where the lidar of 2018 saw low plants (returns 0.35 to 2.2 m above the ground) they stand there with the measured
height.  Along the walls, where it saw nothing, the planting is a guess in the manner of photographs of this campus: groups of dwarf holly, boxwood
and azalea with gaps, masses and borders of lily turf, a pair of clipped balls beside a door, bare pine straw between them.  Nothing stands before
doors, landings, basement windows, vents, benches or signs.  Run it again when the ground layout, the buildings or the street furniture change.

File: u32 shrubs n, clumps m, cells c of 8 m; per cell u16 row * 180 + column (from -620, -960), u16 shrubs, u16 clumps in it; per shrub u8 x[n], z[n]
(1/32 m inside the cell), kind[n], height[n], radius[n] (cm), yaw[n] (1/256 turn); per clump u8 x[m], z[m], kind + 4 * size (1/40)[m].
Shrub kinds: KINDS; clumps: 0 lily turf (Liriope muscari), 1 creeping lily turf (Liriope spicata).
"""
import glob, gzip, json, os, pickle, struct, sys, time, zlib
import cv2, numpy as np, shapely
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from shapely.geometry import Point

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); A = os.path.join(ROOT, 'public', 'assets'); X0, Y1, SIZE = -620.0, 960.0, 1440
R = 8; N = SIZE * R  # cells per metre of the maps
KINDS = ['boxwood', 'hedge', 'holly', 'laurel', 'laurel_hedge', 'azalea', 'dwarf']
BOX, HEDGE, HOLLY, LAUREL, LAUREL_HEDGE, AZALEA, DWARF = range(7)
gz = lambda p: gzip.open(p).read()
t0 = time.time(); say = lambda *a: print(f'{time.time() - t0:5.1f} s', *a)


# ---------------------------------------------------------------- maps, 12.5 cm cells
def px(x, y): return (np.asarray(x, float) - X0) * R, (Y1 - np.asarray(y, float)) * R


def paint(img, geoms, v=1):
    for p in shapely.get_parts(np.atleast_1d(np.asarray(geoms, dtype=object))):
        if p.is_empty or p.geom_type != 'Polygon': continue
        cv2.fillPoly(img, [np.round(np.stack(px(*np.asarray(r.coords)[:, :2].T), 1) * 16 - 8).astype(np.int32) for r in (p.exterior, *p.interiors)], int(v), cv2.LINE_8, 4)
    return img


def disc(img, x, y, r, v=1):
    a, b = px(x, y); cv2.circle(img, (int(round(a * 16 - 8)), int(round(b * 16 - 8))), int(round(r * R * 16)), v, -1, cv2.LINE_8, 4)


def look(m, x, y, out=0):
    a, b = px(x, y); a, b = np.floor(a).astype(int), np.floor(b).astype(int); ok = (a >= 0) & (b >= 0) & (a < N) & (b < N); return np.where(ok, m[b.clip(0, N - 1), a.clip(0, N - 1)], out)


def far(mask):
    """Metres to the nearest cell that is 0."""
    d = cv2.distanceTransform(mask, cv2.DIST_L2, 5); np.minimum(d, 30 * R, out=d); d /= R; return d.astype(np.float16)


world = json.load(open(os.path.join(A, 'world', 'world.json'))); c = world['terrain']['core']; raw = np.frombuffer(gz(os.path.join(A, *c['file'].split('/'))), np.uint8); q = c['cols'] * c['rows']
z = raw[:q].astype(np.int32) | (raw[q:2 * q].astype(np.int32) << 8); GROUND = np.cumsum(np.cumsum(((z >> 1) ^ -(z & 1)).reshape(c['rows'], c['cols']), 0), 1) * c['scale'] + c['offset']


def ground(x, y):
    u, v = np.clip(np.asarray(x, float) - X0, 0, 1439.999), np.clip(Y1 - np.asarray(y, float), 0, 1439.999); i, j = u.astype(int), v.astype(int); f, g = u - i, v - j; G = GROUND
    return (G[j, i] * (1 - f) + G[j, i + 1] * f) * (1 - g) + (G[j + 1, i] * (1 - f) + G[j + 1, i + 1] * f) * g


D = pickle.load(open(os.path.join(ROOT, '.cache', 'ground', 'final.pkl'), 'rb')); home = D['home']; shapely.prepare(home); parts = np.array([p for p in shapely.get_parts(D['patch']['bed'])], dtype=object)
parts = parts[~home.contains(shapely.point_on_surface(parts))]; walls = [p for p in shapely.get_parts(D['buildings'])]
bed = paint(np.zeros((N, N), np.uint8), parts); bld = paint(np.zeros((N, N), np.uint8), walls); bed[bld > 0] = 0; rim = far(bed | bld); wall = far(1 - bld); say('beds', round(float(bed.sum()) / R / R), 'm2')

# lidar: how many low returns, how high
L = np.load(os.path.join(ROOT, '.cache', 'geo', 'lidar_core.npz')); k = L['cls'] == 3; P = L['xyz'][k].astype(float); h = P[:, 2] - world['baseElev'] - ground(P[:, 0], P[:, 1]); k = (h > .35) & (h < 2.2); P, h = P[k], h[k]
i = np.clip(((Y1 - P[:, 1]) * 2).astype(int), 0, 2879) * 2880 + np.clip(((P[:, 0] - X0) * 2).astype(int), 0, 2879); low = ndi.gaussian_filter(np.bincount(i, minlength=2880 ** 2).reshape(2880, 2880).astype(np.float32), 2.0); tall = cKDTree(P[:, :2])


def measured(x, y):
    """Height of the low plants round a point, 0 = none seen."""
    j = tall.query_ball_point((x, y), 1.3); return float(np.percentile(h[j], 85)) if len(j) >= 3 else 0.0


def lidar(x, y): i, j = np.clip(((Y1 - np.asarray(y)) * 2).astype(int), 0, 2879), np.clip(((np.asarray(x) - X0) * 2).astype(int), 0, 2879); return low[i, j]


# ---------------------------------------------------------------- where nothing may stand
keep = np.zeros((N, N), np.uint8)
CLEAR = {'bench': 1.35, 'bench_new': 1.35, 'bench_low': 1.2, 'bench_stone': 1.3, 'bench_white': 1.3, 'bin': .6, 'hoop': .9, 'bike': .9, 'bike_step': .9, 'bike_trail': .9, 'sign_building': 1.2, 'sign_way': 1.0, 'directory': 1.2, 'kiosk': 1.3, 'utilbox': .9, 'transformer': 1.6, 'vent': 1.0,
         'hatch': .9, 'handhole': .5, 'manhole': .7, 'hydrant': .9, 'lamp': .45, 'lamp_glass': .45, 'lamp_tall': .5, 'chair': .9, 'chair_shell': .9, 'chair_teak': .9, 'table_round': 1.3, 'table_square': 1.3, 'table_teak': 1.4, 'table_picnic': 1.6, 'planter': .7, 'phone': .7, 'repair': 1.0, 'ev': .8, 'mailbox': .7, 'cpost': .3, 'chain': 0, 'footing': .4,
         'banner': 0, 'stall': 0, 'leafpile': 0, 'mulchring': 0, 'mulchbed': 0, 'cup': 0, 'books': 0, 'bag': 0, 'umbrella': 0, 'lanesign': 0, 'sighead': 0, 'flag_us': 0, 'flag_blue': 0, 'flagpole': 1.0, 'bollard': .4, 'rail': .5, 'gate': 1.0, 'shelter': 2.4, 'statue_dooley': 1.6, 'statue_dream': 1.6, 'statue_woodruff': 1.8}
for p in json.load(open(os.path.join(ROOT, 'data', 'geo', 'props.json'), encoding='utf8')):
    r = CLEAR.get(p['type'], .6)
    if r > 0 and abs(p['x'] - 100) < 720 and abs(p['y'] - 240) < 720: disc(keep, p['x'], p['y'], r)
doors = json.load(open(os.path.join(A, 'buildings', 'doors.json'), encoding='utf8')); flank = []
for d in doors:
    a = np.radians(d['heading']); p, n = np.array([d['x'], -d['z']]), np.array([np.sin(a), np.cos(a)]); t = np.array([n[1], -n[0]]); w = d.get('w', 1.2) / 2 + .55; o = 5.0
    paint(keep, [shapely.Polygon([p - t * w - n * .3, p + t * w - n * .3, p + t * w + n * o, p - t * w + n * o])]); flank.append((p, n, t, d.get('w', 1.2) / 2))
# trunks
T = world['trees']; Nt, C = T['count'], T['core']; f = np.frombuffer(gz(os.path.join(A, *T['file'].split('/'))), np.float32, Nt * 5).reshape(5, Nt)[:, :C]; pl = gz(os.path.join(A, 'vegetation', 'placement.bin.gz')); model = np.frombuffer(pl, np.uint8, Nt, 8)[:C]; foot = np.frombuffer(pl, np.int8, 2 * C, 8 + 3 * Nt).reshape(2, C) / 10
kit = json.load(open(os.path.join(A, 'vegetation', 'models.json')))['models']
for j in np.flatnonzero(model < 255): m = kit[model[j]]; disc(keep, f[0, j] + foot[0, j], -(f[1, j] + foot[1, j]), max(.05, m['dbh'] / 2 * np.sqrt(f[4, j] / m['rc'] * f[3, j] / m['H']) * 1.2) + .18)


def solid(path):
    """What stands 12 to 90 cm above the ground: steps, landings, ramps, walls of planters, railings."""
    b = gz(path); nv, ni = struct.unpack('<II', b[:8]); v = np.frombuffer(b, '<f4', nv * 3, 8).reshape(-1, 3).astype(float); t = v[np.frombuffer(b, '<u4', ni, 8 + nv * 12).reshape(-1, 3)]; return t


def stamp(img, t, lo, hi, thick=1):
    """Outline from above of the triangles (world x, y up, z) that reach into the layer lo to hi above the ground."""
    e = t[:, :, 1] - ground(t[:, :, 0], -t[:, :, 2]); k = (e.max(1) > lo) & (e.min(1) < hi); m = t.mean(1); k &= (np.abs(m[:, 0] - 100) < 715) & (np.abs(-m[:, 2] - 240) < 715) & (look(rim, m[:, 0], -m[:, 2]) + 0 < 50); n = 0
    for q in t[k]:
        a = np.stack(px(q[:, 0], -q[:, 2]), 1); ex = a.max(0) - a.min(0)
        if ex.max() > 400: continue
        a = np.round(a * 16 - 8).astype(np.int32); cv2.fillConvexPoly(img, a, 1, cv2.LINE_8, 4); cv2.polylines(img, [a], True, 1, thick, cv2.LINE_8, 4); n += 1
    return n


rough = np.zeros((N, N), np.uint8)
for p, lo in ((os.path.join(A, 'buildings', 'colliders.bin.gz'), .10), (os.path.join(A, 'ground', 'solid.bin.gz'), .10), (os.path.join(A, 'ground', 'walk.bin.gz'), .22)):
    if os.path.exists(p): say(os.path.basename(p), stamp(rough, solid(p), lo, .9), 'pieces near the ground')
# low windows, louvres and light wells of the buildings that were modelled one by one: what stands before them must stay below the sill
def section(img, t, e, at):
    """Draw the cut through triangles t (heights e of their corners above the ground) at the height `at`."""
    h = e - at; k = (h.max(1) > 0) & (h.min(1) <= 0); t, h = t[k][:, :, [0, 2]], h[k]; j = [1, 2, 0]; w = h / np.where(np.abs(h - h[:, j]) < 1e-9, 1, h - h[:, j]); q = t + (t[:, j] - t) * w[:, :, None]; on = (h > 0) != (h[:, j] > 0)
    a = np.argmax(on, 1); b = 2 - np.argmax(on[:, ::-1], 1); r = np.arange(len(q)); s = np.stack([q[r, a], q[r, b]], 1); s = np.stack(px(s[:, :, 0], -s[:, :, 1]), 2); s = s[np.isfinite(s).all((1, 2)) & (np.abs(s - N / 2) < N * .75).all((1, 2))]
    if len(s): cv2.polylines(img, list(np.round(s * 16 - 8).astype(np.int32)), False, 1, 1, cv2.LINE_8, 4)


cuts = np.zeros((N, N), np.uint8); names = [m['name'] for m in json.load(open(os.path.join(ROOT, 'tools', 'buildings', 'materials.json'), encoding='utf8'))]; OPEN = {names.index(n) for n in ('glass_window', 'glass_curtain', 'glass_dark', 'glass_frosted', 'louver', 'shadow_void', 'wood_door') if n in names}; lid = np.full((N, N), 255, np.uint8); wells = 0
for p in sorted(glob.glob(os.path.join(ROOT, '.cache', 'buildings', '*.npz'))):
    if os.path.basename(p).startswith('_') or os.path.getsize(p) < 2e5: continue
    Z = np.load(p, allow_pickle=True); v = Z['pos0'].astype(float); ix = Z['idx0']; m = Z['em0'][ix[:, 0], 0]; t = v[ix]; g = ground(t[:, :, 0], -t[:, :, 2]); e = t[:, :, 1] - g; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); s = np.linalg.norm(n, axis=1); n = n / np.maximum(s, 1e-9)[:, None]
    for at in (.35, .70): section(cuts, t, e, at)
    k = np.isin(m, list(OPEN)) & (np.abs(n[:, 1]) < .3) & (e.min(1) < 1.05) & (e.max(1) > .05) & (s > .004)
    for q, nn, sill in zip(t[k], n[k], e[k].min(1)):
        c0 = q[:, [0, 2]] * [1, -1]; o = np.array([nn[0], -nn[2]]); o /= max(np.hypot(*o), 1e-6); a, b = c0[np.argmin(c0 @ [o[1], -o[0]])], c0[np.argmax(c0 @ [o[1], -o[0]])]; u = np.array([o[1], -o[0]]) * .12
        zone = shapely.Polygon([a - u - o * 1.3, b + u - o * 1.3, b + u + o * 1.3, a - u + o * 1.3])  # winding is not reliable: both sides, the inner one is in the building
        if sill < .30: paint(keep, [zone])
        else: im = np.zeros((1, 1)); x_, y_ = px(*np.asarray(zone.exterior.coords).T); i0, j0 = int(min(y_)), int(min(x_)); sub = lid[i0:int(max(y_)) + 2, j0:int(max(x_)) + 2]; mk = np.zeros_like(sub); cv2.fillPoly(mk, [np.round(np.c_[x_ - j0, y_ - i0]).astype(np.int32)], 1); sub[mk > 0] = np.minimum(sub[mk > 0], int(sill * 100 - 6))
    # gratings, area steps and other flat things at the level of the ground, outside the walls
    k = (np.abs(n[:, 1]) > .8) & (np.abs(e).max(1) < .35) & ~np.isin(m, list(OPEN)); wells += stamp(rough, t[k], -.35, .35)
say('flat things at the ground', wells)
# the finished models do not always stand where the ground layout drew them: everything their walls enclose is house (filled from the outside, courtyards stay open)
_, lab = cv2.connectedComponents(1 - cuts, connectivity=4, ltype=cv2.CV_32S); out = np.unique(lab[(wall > 2.5) & (cuts == 0)]); reach = np.zeros(lab.max() + 1, bool); reach[out] = True; more = ~reach[lab] & (cuts == 0) & (wall < 9) & (bld == 0); del lab
bld[cv2.dilate(more.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0] = 1; say('house beyond the layout', round(float(more.sum()) / R / R), 'm2'); bed[bld > 0] = 0; rim = far(bed | bld); wall = far(1 - bld)
free = far(1 - np.maximum(keep, rough)); say('maps')
camp = []; tree = shapely.STRtree(D['camp'])
for c0 in cv2.findContours(bld, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
    if len(c0) < 60: continue
    q = cv2.approxPolyDP(c0, .22 * R, True)[:, 0].astype(float)
    if len(q) < 4: continue
    q = shapely.make_valid(shapely.Polygon(np.c_[X0 + (q[:, 0] + .5) / R, Y1 - (q[:, 1] + .5) / R])); q = max(shapely.get_parts(q), key=lambda g: g.area)
    if q.geom_type != 'Polygon' or q.area < 20: continue
    j = tree.query(q, predicate='intersects')
    if len(j): camp.append((q, D['camp'][max(j, key=lambda j: q.intersection(D['camp'][j]).area)]))
say(len(camp), 'campus buildings')


# ---------------------------------------------------------------- planting
shrubs, clumps, cells = [], [], {}
def rnd(*a): return np.random.default_rng(zlib.crc32(repr(tuple(int(round(float(v) * 4)) for v in a)).encode()))
def near(x, y, r, k):
    """Is there a shrub closer than k times the sum of the radii?"""
    i, j = int(x // 2), int(y // 2); return any((x - a) ** 2 + (y - b) ** 2 < (k * (r + s)) ** 2 for u in (-1, 0, 1) for v in (-1, 0, 1) for a, b, s in cells.get((i + u, j + v), ()))
def shrub(x, y, kind, h, r, yaw=None, gap=.80, edge=.80, room=.55):
    """Plant one if there is room for it."""
    if not look(bed, x, y): return False
    h = min(h, float(look(lid, x, y)) / 100)
    if h < .34 or look(rim, x, y) < r * edge or look(wall, x, y) < r * .92 or look(free, x, y) < r * room or near(x, y, r, gap): return False
    cells.setdefault((int(x // 2), int(y // 2)), []).append((x, y, r)); shrubs.append((x, y, kind, h, r, yaw if yaw is not None else (x * 7.31 + y * 3.77) % 1)); return True
def clump(x, y, kind, size): clumps.append((x, y, kind, size))


# 1. beds in which the lidar saw plants, and islands: closed masses, clipped flat or loose
ring = np.zeros((N, N), np.uint8)
for x, z_, r in np.frombuffer(gz(os.path.join(A, 'vegetation', 'rings.bin.gz')), np.float32).reshape(-1, 3): disc(ring, x, -z_, r + .3)
masses = 0
for p in parts:
    if p.area < 1.6: continue
    x0, y0, x1, y1 = p.bounds; g = rnd(x0, y0, x1); cx, cy = p.representative_point().coords[0]; alone = look(wall, *np.asarray(p.exterior.coords)[:, :2].T, out=99).min() > .35
    u = g.random(); kind = DWARF if u < .52 else AZALEA if u < .74 else BOX if u < .86 else LAUREL; r = {DWARF: .72, AZALEA: .70, BOX: .55, LAUREL: .78}[kind]; e = np.asarray(p.minimum_rotated_rectangle.exterior.coords) if p.area > 0 else None; d = e[1] - e[0]; a = np.arctan2(d[1], d[0]) if np.hypot(*d) > .1 else 0
    s = r * 1.36; n = int(np.hypot(x1 - x0, y1 - y0) / s) + 2; I, J = np.meshgrid(np.arange(-n, n + 1), np.arange(-n, n + 1)); X, Y = (I + .5 * (J % 2)) * s, J * s * .866; X, Y = (x0 + x1) / 2 + X * np.cos(a) - Y * np.sin(a), (y0 + y1) / 2 + X * np.sin(a) + Y * np.cos(a); X, Y = X.ravel(), Y.ravel()
    k = (look(bed, X, Y) > 0) & (X > x0) & (X < x1) & (Y > y0) & (Y < y1); X, Y = X[k], Y[k]; seen = lidar(X, Y) > .30
    if alone and seen.mean() < .25 and not look(ring, cx, cy) and p.area < 400: want = np.ones(len(X), bool); hh = {DWARF: .62, AZALEA: .80, BOX: .60, LAUREL: .85}[kind] * g.uniform(.9, 1.15)
    else: want = seen & (look(ring, X, Y) == 0); hh = 0
    for x, y in zip(X[want], Y[want]):
        hs = hh or measured(x, y)
        if not hs: continue
        x, y = x + g.normal(0, .05), y + g.normal(0, .05); kk, rr = kind, r
        if hs > 1.25: kk, rr = (HOLLY if kind in (DWARF, BOX) else LAUREL), min(1.05, .55 * hs)
        masses += shrub(x, y, kk, float(np.clip(hs, .45, 2.1)) * g.uniform(.95, 1.05), rr * g.uniform(.94, 1.06), gap=.60 if rr < .8 else .66, edge=.62, room=.5)
say('in measured beds and islands', masses, 'shrubs')

# 2. along the walls of the campus buildings, side by side of the house
STYLE = [('mixed', .36), ('holly', .22), ('azalea', .20), ('turf', .22)]; runs = 0
for p, old in camp:
    g = rnd(*(v // 6 for v in old.centroid.coords[0])); u = g.random(); style = next(n for n, c in zip([s for s, _ in STYLE], np.cumsum([w for _, w in STYLE])) if u <= c + 1e-9); grass = 0 if g.random() < .72 else 1
    q = shapely.geometry.polygon.orient(p, 1.0); c0 = np.asarray(q.exterior.coords)[:, :2]; M = len(c0) - 1
    for i in range(M):
        a, b = c0[i], c0[i + 1]; L_ = float(np.hypot(*(b - a)))
        if L_ < 1.8: continue
        t = (b - a) / L_; n = np.array([t[1], -t[0]]); at = lambda s, d: (a[0] + t[0] * s + n[0] * d, a[1] + t[1] * s + n[1] * d); runs += 1; s = .55
        def border(s0, s1, rows=1, first=.30):
            """Clumps along the rim of the bed, `rows` deep."""
            ds = np.arange(.25, 2.8, .06)
            for s_ in np.arange(s0, s1, .33):
                x, y = at(np.full(len(ds), s_), ds); ok = (look(bed, x, y) > 0) & (look(rim, x, y) >= first)
                if not ok.any(): continue
                d = ds[np.flatnonzero(ok)[-1]]
                for r_ in range(rows):
                    if d - r_ * .33 > .2: clump(*at(s_ + g.normal(0, .05) + .16 * (r_ % 2), d - r_ * .33 + g.normal(0, .04)), grass, g.uniform(.85, 1.25))
        def turf(s0, s1):
            """A closed mass of lily turf from the wall to the rim, with ragged ends."""
            for r_, d in enumerate(np.arange(.27, 2.6, .31)):
                for s_ in np.arange(s0 + g.uniform(0, .5), s1 - g.uniform(0, .5), .35): clump(*at(s_ + .17 * (r_ % 2) + g.normal(0, .055), d + g.normal(0, .05)), grass, g.uniform(.92, 1.30))
        def row(s0, s1):
            """A group of shrubs of one kind, in two staggered rows where the bed is deep enough."""
            v = g.random(); kind = {'mixed': DWARF if v < .4 else AZALEA if v < .7 else BOX if v < .88 else LAUREL, 'holly': DWARF if v < .75 else LAUREL, 'azalea': AZALEA if v < .8 else BOX, 'turf': BOX if v < .5 else DWARF}[style]; r0 = {DWARF: .52, AZALEA: .56, BOX: .46, LAUREL: .55}[kind]; h0 = {DWARF: .80, AZALEA: .85, BOX: .78, LAUREL: 1.0}[kind] * g.uniform(.85, 1.15)
            s_ = s0 + r0; tight = 1.55 if kind != BOX else g.choice([1.8, 2.6]); n_ = 0
            while s_ < s1:
                r_ = r0 * g.uniform(.88, 1.12); n_ += shrub(*at(s_, r_ + .38 + g.uniform(0, .12)), kind, h0 * g.uniform(.9, 1.1), r_)
                if kind == AZALEA or (kind == DWARF and h0 > .8): r2 = r0 * g.uniform(.72, .92); n_ += shrub(*at(s_ + r0 * .8, r_ + .42 + r0 * 1.35), kind, h0 * g.uniform(.66, .8), r2)
                s_ += r0 * tight * g.uniform(.94, 1.08)
            return n_
        while s < L_ - .5:
            v = g.random(); mass, group = {'mixed': (.34, .78), 'holly': (.18, .80), 'azalea': (.22, .80), 'turf': (.66, .84)}[style]
            if v < mass: e = min(L_ - .4, s + g.uniform(3.5, 12)); turf(s, e); s = e + g.uniform(.4, 1.6)
            elif v < group: e = min(L_ - .4, s + g.uniform(3.0, 8.5)); n_ = row(s, e); border(s, e, 1 if g.random() < .5 else 2) if g.random() < (.66 if n_ else .85) else None; s = e + g.uniform(.6, 2.6)
            else: s += g.uniform(1.5, 5.0)
    # corners: now and then a taller plant with some turf at its foot
    for i in range(M):
        a, b, c1 = c0[i - 1 if i else M - 1], c0[i], c0[i + 1]; u1, u2 = (b - a) / max(np.hypot(*(b - a)), 1e-6), (c1 - b) / max(np.hypot(*(c1 - b)), 1e-6)
        if u1[0] * u2[1] - u1[1] * u2[0] < .5 or g.random() > .55: continue
        n1, n2 = np.array([u1[1], -u1[0]]), np.array([u2[1], -u2[0]]); m = (n1 + n2) / np.hypot(*(n1 + n2)); o = b + m * 1.25; r_ = g.uniform(.55, .68); shrub(*o, LAUREL if g.random() < .5 else DWARF, g.uniform(1.0, 1.35), r_, edge=.7)
        for k in range(9): w_ = k * .7 - 2.8 + np.arctan2(m[1], m[0]); clump(o[0] + np.cos(w_) * (r_ + .28), o[1] + np.sin(w_) * (r_ + .28), grass, g.uniform(.8, 1.1)) if abs(k - 4) < 4 else None
n0 = len(shrubs)
# 3. a pair of clipped balls beside the doors
for p, n, t, w in flank:
    for s in (-1, 1): shrub(*(p + t * s * (w + 1.15) + n * .95), BOX, .82, .50, gap=.7, edge=.8, room=.5)
say('along', runs, 'walls', len(shrubs) - masses, 'shrubs, of them beside doors', len(shrubs) - n0)

# 4. turf keeps clear of everything, also of the shrubs
S = np.array(shrubs, dtype=object); below = np.zeros((N, N), np.uint8)
for x, y, _, h_, r, _ in shrubs: disc(below, x, y, r * .74)
Q = np.array(clumps, float); x, y = Q[:, 0], Q[:, 1]; ok = (look(bed, x, y) > 0) & (look(rim, x, y) > .17) & (look(wall, x, y) > .16) & (look(free, x, y) > .10) & (look(below, x, y) == 0) & (np.abs(x - 100) < 719) & (np.abs(y - 240) < 719); Q = Q[ok]
first = np.ones(len(Q), bool); tr = cKDTree(Q[:, :2]); pr = tr.query_pairs(.22, output_type='ndarray'); first[pr[:, 1]] = False; Q = Q[first]; say('clumps', len(Q), 'of', len(clumps), 'tried')

u8 = lambda v: np.clip(np.round(v.astype(float)), 0, 255).astype('u1').tobytes()
def tiles(P):
    """Order by cells of 8 m, and the place inside the cell in steps of 1/32 m."""
    a, b = (P[:, 0].astype(float) - X0) / 8, (Y1 - P[:, 1].astype(float)) / 8; i, j = np.floor(a), np.floor(b); key = (j * 180 + i).astype(int); o = np.lexsort((np.floor((a - i) * 4), np.floor((b - j) * 4), key)); return key[o], P[o], np.floor((a - i)[o] * 256), np.floor((b - j)[o] * 256)
ks, S, sx, sz = tiles(S); kq, Q, qx, qz = tiles(Q); cell = np.unique(np.r_[ks, kq]); count = lambda k: np.bincount(np.searchsorted(cell, k), minlength=len(cell)); step = np.round(Q[:, 3] * 10) * 4
out = struct.pack('<III', len(S), len(Q), len(cell)) + cell.astype('<u2').tobytes() + count(ks).astype('<u2').tobytes() + count(kq).astype('<u2').tobytes() + u8(sx) + u8(sz) + u8(S[:, 2]) + u8(S[:, 3] * 50 // 1 * 2) + u8(S[:, 4] * 50 // 1 * 2) + u8((S[:, 5].astype(float) % 1) * 63.9 // 1 * 4) + u8(qx) + u8(qz) + u8(Q[:, 2] + 4 * np.clip(step, 0, 63))
fn = os.path.join(A, 'vegetation', 'shrubs.bin.gz')
with open(fn + '.tmp', 'wb') as fh:
    with gzip.GzipFile(fileobj=fh, mode='wb', compresslevel=9, mtime=0) as g: g.write(out)
os.replace(fn + '.tmp', fn); say(len(S), 'shrubs', dict(zip(KINDS, np.bincount(S[:, 2].astype(int), minlength=7))), len(Q), 'clumps', os.path.getsize(fn) // 1024, 'KB')

if '--view' in sys.argv:
    k = sys.argv.index('--view'); x0, y0, x1, y1 = map(float, sys.argv[k + 1].split(',')); a, b = px([x0, x1], [y1, y0]); a, b = a.astype(int), b.astype(int); w = slice(b[0], b[1]), slice(a[0], a[1]); K = max(1, int(1800 / (a[1] - a[0]))); im = np.full((b[1] - b[0], a[1] - a[0], 3), 228, np.uint8)
    im[bed[w] > 0] = (150, 185, 215); im[keep[w] > 0] = (im[keep[w] > 0] * .7 + np.array([60, 60, 230]) * .3).astype(np.uint8); im[rough[w] > 0] = (200, 120, 60); im[bld[w] > 0] = (90, 90, 90); im = cv2.resize(im, None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST); f_ = lambda x, y: (int(((x - X0) * R - a[0]) * K), int(((Y1 - y) * R - b[0]) * K)); col = [(40, 120, 30), (40, 90, 30), (30, 80, 20), (20, 110, 60), (20, 100, 70), (150, 60, 200), (60, 150, 60)]
    for x, y, kd, h_, r, _ in S:
        if x0 < x < x1 and y0 < y < y1: cv2.circle(im, f_(x, y), int(r * R * K), col[int(kd)], -1, cv2.LINE_AA); cv2.circle(im, f_(x, y), int(r * R * K), (20, 50, 10), 1, cv2.LINE_AA)
    for x, y, kd, s in Q:
        if x0 < x < x1 and y0 < y < y1: cv2.circle(im, f_(x, y), int(.13 * R * K), (30, 170, 60) if kd == 0 else (60, 120, 20), -1, cv2.LINE_AA)
    cv2.imwrite(sys.argv[k + 2], im)
