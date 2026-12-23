"""Walls and roofs for every footprint of data/geo/buildings.json; pack.mjs uses them until a building has been modelled by hand.
    .cache/tools/venv/Scripts/python.exe -X utf8 tools/buildings/pack/massing.py            → .cache/work/bpack/massing.npz (about a minute)

Shapes come from the outlines (OpenStreetMap, lidar) and the 2018 lidar: on campus every roof is cut into surfaces (wings, towers, plant rooms), and each becomes the
flat, hipped or gabled roof that fits the returns best (surfaces.py; compare.py prints the error). Further out one roof per building, houses with gables.
Roof colours are the median of the 2025 aerial photograph (USDA NAIP, public domain). facts.json next to the result holds all of this per building, for other tools.
What cannot be known from above, the wall and window style, is chosen by the kind of building; windows are drawn by the shader from four numbers per wall
(`fac`: width of a bay and height of a storey in 1/32 m, first row of windows + 4 | number of rows << 4, 1; see src/world/buildings/facade.glsl.ts).
The ground floor follows the main entrance; every bay is compared with the terrain below it and has windows only where they clear the ground (ground.py). Plinths, doors, steps,
copings and down pipes are a second mesh per building (d…), drawn within 200 m.
"""
import json, math, os, sys, zlib
from multiprocessing import Pool
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../..')); sys.path.insert(0, os.path.join(ROOT, 'tools/buildings'))
from kit.skeleton import facets  # noqa: E402
import rasterio, shapely  # noqa: E402
from shapely.geometry import LineString, Polygon, box  # noqa: E402
from surfaces import cut, fit, gables, on_cut, outline, ring, segment  # noqa: E402
import ground as gr_, ways  # noqa: E402

ID = {m['name']: m['id'] for m in json.load(open(f'{ROOT}/tools/buildings/materials.json', encoding='utf8'))}
CORE, OUTER = (-620, -480, 820, 960), (-1700, -1500, 2100, 2300)
HOUSE, FLAT, DORM, OFFICE, LAB, DECK, SHOP, HALL, SHED, TOWER, DOOR = range(11); STYLES = 'house flats dorm office lab deck shop hall shed tower door'.split(); NAME = {i: n for n, i in ID.items()}
#        width of a bay, height of a storey, ground floor above the landing outside the main door
STYLE = {HOUSE: (2.7, 2.9, .48), FLAT: (3.1, 3.0, .17), DORM: (3.0, 3.2, .03), OFFICE: (3.4, 3.9, .03), LAB: (3.2, 4.2, .03), DECK: (8.4, 3.25, .03), SHOP: (4.4, 4.4, .03), HALL: (4.2, 6.5, .16), SHED: (5.5, 4.2, .05), TOWER: (2.9, 3.3, .03)}
NOT = {'lidar/5574', 'lidar/5691'}                                       # decks of road bridges, built with the ground
# Enclosed bridges between buildings. OpenStreetMap has their centre lines (footway, bridge=yes), the lidar their roofs: width, height, line, and what differs from glass between white bands.
SKYWAYS = {'way/40543943': ('Clifton Road skyway', 3.6, 3.6, [(291, 109.3), (292.3, 107), (294.3, 105.2), (296.9, 104.2), (299.7, 103.9), (321.4, 103.7), (344.2, 104.4), (381.3, 105.6)]), 'way/40543944': ('Clinic B skyway', 3.6, 3.6, [(375.7, 131.7), (370.2, 113.2)]),
           'way/293658371': ('Clinic A skyway', 3.6, 3.6, [(402.4, 141.9), (441.1, 155.3)]), 'way/1081976392': ('Hospital skyway', 3.6, 3.6, [(296.9, 104.2), (281.3, 104.2), (278.6, 104.6), (276.4, 105.9), (274.2, 108), (272, 112)]),
           'way/41169861': ('Lowergate skyway', 3.6, 3.6, [(464.7, -26.8), (464.7, -24.9), (464.3, -14.6)]), 'way/41169866': ('Lowergate East skyway', 3.6, 3.6, [(542, -28.6), (558.5, -27.4)]),
           'way/118116526': ('Hospital south bridge', 3.4, 3.6, [(186.5, 90.6), (193.3, 76.4)]), 'way/167773027': ('Brumley Bridge', 13.5, 11.6, [(536.9, 333), (565.7, 372.3)], dict(wall='marble_slab', style=OFFICE, bay=2.9, storey=3.45, n=2, floor=28.6, tint=118))}
# Walls that are known: seen in photographs or noted in docs/buildings/*.md. Everything else is chosen by kind, see look().
WALLS = {**dict.fromkeys('way/41109061 way/41109070 way/51284602 way/41380318 way/43317371 way/51287336 relation/1629348 relation/1629347'.split(), ('marble_slab', OFFICE)), **dict.fromkeys('way/288252107 way/41109065'.split(), ('marble_calico', OFFICE)), 'way/41109069': ('concrete_smooth', OFFICE), 'way/51286211': ('concrete_cast', OFFICE), 'way/171973383': ('concrete_smooth', SHED),
         **dict.fromkeys('way/41109064 way/41109063 way/41109062 way/167837151 way/41109068 way/167837145 way/167837153 way/41169867 way/167837142 way/51305052 way/51313299 relation/1629346 relation/7249634 way/40860286 way/40859912'.split(), ('stucco_cream', OFFICE)), 'way/294784067': ('precast_panel', OFFICE), 'way/51295534': ('stucco_white', OFFICE), 'way/761840928': ('stucco_white', OFFICE),
         **dict.fromkeys('way/41169863 way/167837141 way/167837152 way/286360476 way/51301581 way/51310984 way/216261215 way/287210917 way/287210916 way/51290398 way/51291647'.split(), ('stucco_cream', DORM)), 'way/51312708': ('stucco_cream', DORM), 'way/61494982': ('stucco_cream', LAB), 'way/51302619': ('stucco_cream', LAB), **dict.fromkeys('way/293658372 way/41169860 way/43318133 way/190480051 way/98280771'.split(), ('concrete_white', LAB)),
         **dict.fromkeys('way/167782415 way/42562695 way/40859913 way/112921497 way/1118927410 way/167773028 way/1268449466 way/122487428'.split(), ('precast_panel', LAB)), 'way/51313252': ('stucco_cream', LAB), 'way/51300212': ('concrete_white', OFFICE), 'way/41169862': ('concrete_white', OFFICE), 'way/51304281': ('precast_panel', OFFICE), 'way/65956875': ('precast_panel', OFFICE), 'way/51294626': ('brick_buff', HALL), 'way/51313455': ('brick_buff', OFFICE), 'way/51303656': ('stucco_tan', OFFICE),
         'way/42614607': ('precast_panel', SHOP), 'way/51301588': ('concrete_white', SHED), 'way/1268449468': ('stucco_cream', FLAT), 'way/1268449467': ('stucco_cream', FLAT)}
G = {}


def load():
    """Rasters are opened once per worker process."""
    if G: return G
    G['roof'] = np.load(f'{ROOT}/.cache/geo/roof_half.npz')['z']; G['ground'] = np.load(f'{ROOT}/.cache/geo/dem_half.npz')['z'] - 280
    for k, f in (('core', 'naip_reg.tif'), ('outer', 'naip_outer.tif')):
        with rasterio.open(f'{ROOT}/.cache/geo/{f}') as r: G[k] = (r.read((1, 2, 3)), r.transform.c, r.transform.f, r.transform.a)
    return G


def lin(c): c = np.asarray(c, float) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


NO_UV = (-16384, -32)                                                    # packed as zero, see format.ts


class Mesh:
    def __init__(self): self.p, self.n, self.t, self.e, self.f, self.i, self.m = [], [], [], [], [], [], 0; self.todo = []; self.lat = 0.; self.detail = None   # todo: walls that wait for the doors

    def poly(self, P, N, uv, mat, tint=128, seed=0, ao=255, fac=(0, 0, 0, 0), tri=None):
        """uv None: the shader takes the position on the campus, along and across the face; nothing has to be stored for it."""
        k = len(P); self.p.append(np.asarray(P, np.float32)); self.n.append(np.tile(np.float32(N), (k, 1))); self.t.append(np.tile(np.float32(NO_UV), (k, 1)) if uv is None else np.asarray(uv, np.float32)); ao = np.broadcast_to(ao, k)
        self.e.append(np.c_[np.full(k, mat), np.full(k, tint), np.full(k, seed), ao].astype(np.uint8)); self.f.append(np.tile(np.uint8(fac), (k, 1))); t = np.array([(0, j, j + 1) for j in range(1, k - 1)]) if tri is None else np.asarray(tri)
        self.i.append((t + self.m).astype(np.uint32)); self.m += k

    def mesh(self, P, N, uv, T, mat, seed=0):
        """Triangles T over points P with a normal and texture coordinates each."""
        k = len(P); self.p.append(np.asarray(P, np.float32)); self.n.append(np.asarray(N, np.float32)); self.t.append(np.asarray(uv, np.float32)); self.e.append(np.tile(np.uint8((mat, 128, seed, 255)), (k, 1))); self.f.append(np.zeros((k, 4), np.uint8))
        self.i.append((np.asarray(T) + self.m).astype(np.uint32)); self.m += k

    def out(self): return [np.concatenate(v) for v in (self.p, self.n, self.t, self.e, self.f, self.i)] if self.p else [np.zeros((0, 3), np.float32), np.zeros((0, 3), np.float32), np.zeros((0, 2), np.float32), np.zeros((0, 4), np.uint8), np.zeros((0, 4), np.uint8), np.zeros((0, 3), np.uint32)]


def flat(M, poly, z, mat, tint, seed, down=False, ao=255):
    """A level polygon with holes, facing up or down."""
    for g in getattr(poly, 'geoms', [poly]):
        if g.is_empty or g.area < .5: continue
        rs = [ring(g.exterior.coords)] + [ring(h.coords)[::-1] for h in g.interiors if Polygon(h).area > 1]; P = np.concatenate(rs); T = earcut(P, np.cumsum([len(r) for r in rs]).astype(np.uint32))
        ccw = lambda t: (P[t[1], 0] - P[t[0], 0]) * (P[t[2], 1] - P[t[0], 1]) - (P[t[1], 1] - P[t[0], 1]) * (P[t[2], 0] - P[t[0], 0]) > 0
        T = [t if ccw(t) != down else t[::-1] for t in T]; M.poly(np.c_[P[:, 0], np.full(len(P), z), -P[:, 1]], (0, -1, 0) if down else (0, 1, 0), None, mat, tint, seed, ao, tri=T, fac=(0, 0, 0, 0 if down else 2))


def earcut(P, ends):
    import mapbox_earcut
    return mapbox_earcut.triangulate_float64(P.astype(np.float64), ends).reshape(-1, 3)


def wall(M, a, b, z1, L, top=None, ends=(0, 0), ground=None):
    """Plan one wall from a to b (outside on the right) up to z1; top: further points of a gable as (distance from a, height); ground: level of a lower roof it stands on, None = the terrain;
    ends: metres that a base course reaches past its corners. Bays are centred on the wall."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; ln = float(np.hypot(*d))
    if ln < .05: return
    d /= ln; style, bay = L['style'], L['bay']; fits = 0 if style is None or L['n'] < 1 else int((ln - .5) / (bay * .86)); fits = 1 if fits == 0 and style in (HOUSE, FLAT, DORM) and ln > 1.9 and L['n'] > 0 else fits
    if fits > 1: w = math.floor(min(max(ln / round(ln / bay), bay * .8), 7.9) * 32) / 32; fits = int(ln / w)
    if fits < 2: w = math.floor(min(max(ln - .1, .5), 7.9) * 32) / 32
    M.todo.append(dict(a=a, d=d, ln=ln, z1=z1, L=L, top=top, ends=ends, ground=ground, w=w, m=(ln - fits * w) / 2 if fits else 0., fits=fits, doors=[]))


def level(r, s, out=(.1, .35, .7)):
    """Lowest and highest ground in front of a wall at the distances s from its start."""
    if r['ground'] is not None: z = np.full(np.shape(s), r['ground']); return z, z
    o = np.array([r['d'][1], -r['d'][0]]); P = r['a'] + r['d'] * np.asarray(s)[..., None]; z = np.stack([gr_.height(*np.moveaxis(P + o * v, -1, 0)) for v in out]); return z.min(0), z.max(0)


def emit(M, D, r, last):
    """Draw a planned wall in runs of bays whose windows start at the same storey; its base course and down pipes go to D. last: see ground.plinth()."""
    a, d, ln, L, z1, m, w, fits, top = (r[k] for k in ('a', 'd', 'ln', 'L', 'z1', 'm', 'w', 'fits', 'top')); N = (d[1], 0, d[0]); style, st, n, base = L['style'], L['storey'], L['n'], L['floor']; k = max(1, fits or round(ln / 3)); at = np.r_[0, m + w * np.arange(1, fits), ln] if fits else np.linspace(0, ln, k + 1)
    q = np.linspace(at[:-1], at[1:], 6); lo, hi = level(r, q); lo, hi = lo.min(0), hi.max(0); far = np.linspace(0, ln, 2); g = level(r, far)[0]; z0 = (lo.min() if r['ground'] is None else r['ground']) - (.5 if r['ground'] is None else 0 if r.get('edge') else .6); base_ = base
    if style is None: rows = np.zeros(k, int); first = np.zeros(k, int); sill = 0.
    else:
        ww, wh, sill, casing = gr_.WINDOWS[STYLES[style]]; half = (ww if ww > 0 else w + ww) / 2 + .15; c = (at[:-1] + at[1:]) / 2 if not fits else m + w * (np.arange(fits) + .5); near = level(r, np.linspace(c - half, c + half, 6).clip(0, ln))[1].max(0) if r['ground'] is None else hi
        first = np.ceil((near + min(gr_.CLEAR, sill - .06) - sill - base) / st - 1e-4).astype(int)
        for t in r['doors']: first = np.where((at[1:] > t['s'] - t['half']) & (at[:-1] < t['s'] + t['half']), np.maximum(first, math.ceil((t['top'] - (sill - 1.2 * casing) - base) / st)), first)
        if first.min() > 11: base_ = base + st * int(first.min()); n -= int(first.min()); first = first - first.min()
        first = first.clip(-4, 11); rows = (n - first).clip(0, 15) if fits else np.zeros(k, int); first = np.where(rows > 0, first, 0)
    code = lambda s: int(np.clip(round((base_ - float(np.interp(s, far, g)) + 2) * 4), 0, 31)) * 8.2258; per = max(1, int(56 / w)); i = 0; key = 64 * (1 + (zlib.crc32(np.float32([*a, z1]).tobytes()) & 127))
    while i < k and not r.get('cap'):
        e = i
        while e + 1 < k and first[e + 1] == first[i] and rows[e + 1] == rows[i] and (e + 1) % per: e += 1
        s0, s1 = float(at[i]), float(at[e + 1]); page = i // per if fits else 0; u = lambda s: key + 64 * page + s - (m + w * per * page); i = e + 1
        P = [(a[0] + d[0] * s, z, -(a[1] + d[1] * s)) for s, z in ((s0, z0), (s1, z0), (s1, z1), (s0, z1))]; uv = [(u(s0), z0 - base_), (u(s1), z0 - base_), (u(s1), z1 - base_), (u(s0), z1 - base_)]
        if style is None: M.poly(P, N, None, L['wall'], L['tint'], L['var'])
        else: M.poly(P, N, uv, L['wall'], L['tint'], style << 4 | L['var'], [code(s0), code(s1), code(s1), code(s0)], (int(w * 32), int(st * 32), int(first[e]) + 4 | int(rows[e]) << 4, 1))
    if top: q = [(0, z1), (ln, z1)] + sorted(top, key=lambda t: -t[0]); M.poly([(a[0] + d[0] * s, z, -(a[1] + d[1] * s)) for s, z in q], N, [(key + s - m, z - base_) for s, z in q], L['wall'], L['tint'], L['var'] if style is None else style << 4 | L['var'], 255, (0, 0, 0, 0) if style is None else (int(w * 32), int(st * 32), 4, 1), tri=None if len(q) < 5 else earcut(np.array(q), np.uint32([len(q)])))
    if D is None or r['ground'] is not None or style is None or r.get('cap'): return last
    if L['plinth'] and ln > .4:
        lim = np.where(rows > 0, base + first * st + sill - 1.2 * casing - .04, z1 - .15); cells = []
        for j in range(k):
            s0, s1 = float(at[j]), float(at[j + 1]); parts = [(s0, s1, True)]
            for t in r['doors']:
                p, q = t['s'] - t['side'], t['s'] + t['side']; parts = [x for u0, u1, f in parts for x in ((u0, min(u1, p), f), (max(u0, p), min(u1, q), False), (max(u0, q), u1, f)) if x[1] - x[0] > .01]
            for u0, u1, f in parts: l_, h_ = level(r, np.linspace(u0, u1, 5)); cells.append((u0, u1, float(l_.min()), float(h_.max()), float(lim[j]), f))
        last = gr_.plinth(D, a, d, ln, cells, r['ends'], *L['plinth'], L['var'], last)
    if L['pipe'] and not top and z1 - lo.min() > 2.5:
        F = gr_.Frame(D, a, d, np.array([d[1], -d[0]]), 0., 128, L['var']); at_ = [m + w * j for j in range(2, fits - 1, 3)] if fits > 4 else [ln - .3] if ln > 7 or ln > 5 and r['ends'][1] > 0 and L['campus'] else []
        for s in at_:
            if all(abs(s - t['s']) > t['side'] + .1 for t in r['doors']): g_ = float(level(r, np.array([s]))[0][0]); F.box(s - .055, s + .055, .02, .13, g_ + .12, z1 - .04, L['pipe'], 'flr')
    return last


def offset(r, o):
    """Ring moved outward by o metres, edge by edge (a number or one per edge); None if that folds it."""
    n = len(r); o = np.broadcast_to(np.asarray(o, float), n); d = np.roll(r, -1, 0) - r; ln = np.hypot(*d.T); d = d / ln[:, None]; N = np.c_[d[:, 1], -d[:, 0]]; out = np.empty((n, 2))
    for i in range(n):
        j = (i - 1) % n; det = N[j, 0] * N[i, 1] - N[j, 1] * N[i, 0]
        if abs(det) < .05: out[i] = r[i] + N[i] * o[i]; continue
        a, b = N[j] @ r[i] + o[j], N[i] @ r[i] + o[i]; out[i] = ((a * N[i, 1] - b * N[j, 1]) / det, (b * N[j, 0] - a * N[i, 0]) / det)
    e = np.roll(out, -1, 0) - out; return out if ((e * d).sum(1) > .05).all() and Polygon(out).is_valid else None


def storeys(L, base, top):
    """Rows of windows below a roof edge, counted from the ground floor: all parts of a building share its floors. A part lower than one storey has a lower one of its own."""
    st = L['storey']
    if L['style'] is None or top - base < 2.2: return dict(n=0)
    _, h, sill, _ = gr_.WINDOWS[STYLES[L['style']]]; n = math.floor((top - base - .28 - sill - min(h, st - sill - .3)) / st + 1e-6) + 1; return dict(n=n) if n > 0 else dict(n=1, storey=min(max(top - base, 2.3), 7.9))


def side(M, a, b, top, L, tops=None, rise=0.):
    """The wall below one edge, in the pieces where nothing of at least the same height stands outside; above a lower roof next door it starts there.
    rise: height of the parapet. Returns the visible share of the edge."""
    G = L.get('grid'); ln = float(np.hypot(*(b - a)))
    if ln < .1: return 0
    d = (b - a) / ln; o = np.array([d[1], -d[0]]); body = L.get('body'); past = lambda p, s: 0. if body is None or shapely.contains_xy(body, *(p + d * s * .3 - o * .25)) or shapely.contains_xy(body, *(p + d * s * .3 + o * .25)) else .05; ends = (past(a, -1), past(b, 1))
    if G is None or G.n == 1: wall(M, a, b, top + rise, L, tops, ends); return 1
    m = max(1, int(ln / .8)); t = (np.arange(m) + .5) / m * ln; p = a + d * t[:, None]; k = G.at(p + o * .9); h = np.minimum(G.height(p + o * .9), G.height(p + o * 1.7)); s = np.where((k < 0) | (k == L.get('k')) | (h < gr_.height(*(p + o * .9).T) + 1.9), -1, np.where(h > top - .5, -2, k))
    for i in range(1, m - 1):
        if s[i] != s[i - 1] and s[i] != s[i + 1]: s[i] = s[i - 1]
    # each surface got an outline of its own, simplified by itself, and the smallest none at all: where nothing really reaches this edge there is a gap, and without a wall one looks (and walks) into the hollow house
    shut = s != -1; fine = p[:, None] + d * (np.array([-.32, 0, .32]) * ln / m)[:, None] + o * .12; cover = np.zeros((m, 3), bool)
    for q, z, k_ in L.get('near', ()):
        c = shapely.contains_xy(q, *np.moveaxis(fine, -1, 0)) & shut[:, None]; cover |= c; c = c.all(1)
        if z is not None and z < top - .5: s[c] = k_; h[c] = z                              # a flat roof a little lower: the wall begins there
        elif z is not None: s[c] = -2
    s[shut & ~cover.all(1)] = -1
    if tops: v, c = np.unique(s, return_counts=True); s[:] = -1 if (s == -1).any() else v[c.argmax()]                # gables stay whole
    i = 0; seen = 0
    while i < m:
        e = i
        while e + 1 < m and s[e + 1] == s[i]: e += 1
        A, B = a + d * (i / m * ln), a + d * ((e + 1) / m * ln); c = s[i]; ends_ = (ends[0] if i == 0 else 0, ends[1] if e == m - 1 else 0)
        if c == -1: wall(M, A, B, top + rise, L, tops, ends_); seen += e + 1 - i
        elif c >= 0: wall(M, A, B, top + rise, L, tops, ends_, float(np.median(h[i:e + 1]))); seen += e + 1 - i
        i = e + 1
    return seen / m


def terrace(M, poly, z, L, rise):
    """Flat roof with its walls and, where rise > 0, a parapet with coping."""
    flat(M, poly, z, L['flat'][0], L['flat'][1], L['var'])
    for r in [ring(poly.exterior.coords)] + [ring(h.coords)[::-1] for h in poly.interiors if Polygon(h).area > 9]:
        n = len(r); vis = [side(M, r[i], r[(i + 1) % n], z, L, rise=rise) for i in range(n)]
        if rise <= 0: continue
        q = offset(r, -.32)
        if q is None: continue
        for i in range(n):
            if vis[i] < .5: continue
            j = (i + 1) % n; a, b, c, e = r[i], r[j], q[j], q[i]; ln = np.hypot(*(b - a)); d = (b - a) / ln; t = z + rise
            M.poly([(a[0], t, -a[1]), (b[0], t, -b[1]), (c[0], t, -c[1]), (e[0], t, -e[1])], (0, 1, 0), None, L['coping'], 128, L['var'])
            M.poly([(c[0], z, -c[1]), (e[0], z, -e[1]), (e[0], t, -e[1]), (c[0], t, -c[1])], (-d[1], 0, -d[0]), None, L['wall'], L['tint'], L['var'], 200)
            if M.detail is not None and ln > .5: gr_.Frame(M.detail, a, d, np.array([d[1], -d[0]]), t, 128, L['var']).box(0, ln, 0, .06, -.15, .015, L['coping'], 'ftb')


def slope(M, r, g, L, over, cuts=()):
    """Hipped or gabled roof over ring r with eave g['z'], slope g['tan'], speeds (0 = gable or cut) and a flat top from g['cap'] metres inside the eave. False if the outline is too odd."""
    n = len(r); d = np.roll(r, -1, 0) - r; ln = np.hypot(*d.T); d = d / ln[:, None]; speed, tan, eave, cap = g['speed'], g['tan'], g['z'], g.get('cap'); inner = [on_cut(r[i], r[(i + 1) % n], cuts) for i in range(n)]
    R = offset(r, [0 if inner[i] else over for i in range(n)]) if over else r
    if R is None: R, over = r, 0
    try: F, decks, front = facets(R, [cap + over if cap else np.inf], speed)
    except Exception: return False
    if not F or (decks and not cap) or abs((sum(Polygon(f[2]).area for f in F) + sum(Polygon(k).area for k in decks)) / Polygon(R).area - 1) > .02: return False
    fr, fn = front.ring, front.n; k = int(np.argmin(np.hypot(*(fr - R[0]).T)))
    if len(fr) != n: return False
    ze = eave - over * tan; mat, tn = L['pitched']; c = 1 / math.hypot(1, tan)
    for _, e, q in F:
        t = (q - fr[e]) @ fn[e]; N = (-fn[e][0] * tan * c, c, fn[e][1] * tan * c); tri = None if len(q) <= 4 and Polygon(q).convex_hull.area < Polygon(q).area + 1e-3 else earcut(q, np.uint32([len(q)]))
        if tri is not None: tri = [x if np.cross(q[x[1]] - q[x[0]], q[x[2]] - q[x[0]]) > 0 else x[::-1] for x in tri]
        M.poly(np.c_[q[:, 0], ze + t * tan, -q[:, 1]], N, None, mat, tn, L['var'], tri=tri, fac=(0, 0, 0, 2))
    for q in decks: flat(M, Polygon(q), ze + (cap + over) * tan, L['flat'][0], L['flat'][1], L['var'])
    for i in range(n):                                                  # walls, gables, soffits, fascia
        if inner[i]: continue
        a, b = r[i], r[(i + 1) % n]; tops = None; f = (i + k) % n
        if speed[i] == 0:
            A = d[i]; best = {}
            for _, e, q in F:
                on = np.abs((q - fr[f]) @ np.array([-A[1], A[0]])) < 1e-3
                for p in q[on]: s = float((p - a) @ A); h = ze + (p - fr[e]) @ fn[e] * tan; best[round(s, 3)] = max(best.get(round(s, 3), -1e9), h)
            tops = [(s, h) for s, h in best.items() if .05 < s < ln[i] - .05 and h > eave + .05]
        if not side(M, a, b, eave, L, tops) or not over: continue
        if tops:                                                        # underside of the roof along the gable
            o = np.array([d[i][1], -d[i][0]]) * over; line = [(0, eave)] + sorted(tops) + [(ln[i], eave)]
            for (s0, h0), (s1, h1) in zip(line, line[1:]):
                p, q = a + d[i] * s0, a + d[i] * s1; M.poly([(p[0], h0, -p[1]), (q[0], h1, -q[1]), (q[0] + o[0], h1, -q[1] - o[1]), (p[0] + o[0], h0, -p[1] - o[1])], (0, -1, 0), None, L['trim'], 118, L['var'], 200)
            continue
        A, B = R[i], R[(i + 1) % n]; y = ze - (.2 if L['campus'] else 0)
        M.poly([(a[0], eave if y == ze else y, -a[1]), (b[0], eave if y == ze else y, -b[1]), (B[0], y, -B[1]), (A[0], y, -A[1])], (0, -1, 0), None, L['trim'], 118, L['var'], 200)
        if y < ze: M.poly([(A[0], y, -A[1]), (B[0], y, -B[1]), (B[0], ze, -B[1]), (A[0], ze, -A[1])], (d[i][1], 0, d[i][0]), None, L['trim'], 128, L['var'])
    return True


def tiled(G):
    """Cells of a building's raster that are red in the aerial photograph. Roofs lean east with their height."""
    A, x0, y0, res = load()['core']; g = load()['ground']; z = g[np.clip(((960 - G.wy) / .5).astype(int), 0, g.shape[0] - 1), np.clip(((G.wx + 620) / .5).astype(int), 0, g.shape[1] - 1)]; j, i = ((G.wx + .27 * np.nan_to_num(G.h - z) - x0) / res).astype(int), ((y0 - G.wy) / res).astype(int)
    c = lin(A[:, np.clip(i, 0, A.shape[1] - 1), np.clip(j, 0, A.shape[2] - 1)].transpose(1, 2, 0)); c = np.maximum(c - .2, .004); return (c[..., 0] > 1.3 * c[..., 2]) & (c[..., 0] > 1.2 * c[..., 1]) & (c[..., 0] > .06)


def roof_look(poly, height, core):
    """Median colour of the roof in the aerial photograph, as linear reflectance. Roofs lean 0.27 m east per metre of height. The photograph is stretched and hazy: taking 0.2 off
    and three quarters of the rest puts old asphalt at 0.1, concrete decks at 0.4 and white membranes at 0.57, which is what they are."""
    A, x0, y0, res = load()['core' if core else 'outer']; g = poly.buffer(-1.0); g = poly if g.is_empty else g; x1, y1, x2, y2 = g.bounds; dx = .27 * height * (1 if core else .5); xs, ys = np.meshgrid(np.arange(x1, x2, res * 1.0), np.arange(y1, y2, res * 1.0)); k = shapely.contains_xy(g, xs, ys)
    if k.sum() < 4: return None
    j, i = ((xs[k] + dx - x0) / res).astype(int), ((y0 - ys[k]) / res).astype(int); ok = (i >= 0) & (j >= 0) & (i < A.shape[1]) & (j < A.shape[2])
    if ok.sum() < 4: return None
    c = lin(A[:, i[ok], j[ok]].T); l = c @ (.3, .55, .15); s = np.sort(l); leaf = np.mean((c[:, 1] > c[:, 0] * 1.06) & (c[:, 1] > c[:, 2] * 1.05)); sel = l >= s[int(.3 * len(s))]; return np.maximum((np.median(c[sel], 0) - .2) * .76, .012), float(leaf)


def cover(q, H, core, L, area, deck=False):
    """(material, tint) of one roof from its colour in the aerial photograph; deck: of the flat part inside a sloping rim."""
    poly, pitched = q['poly'], not q['flat'] and not deck
    if not q['flat'] and q.get('cap'): inner = q['poly'].buffer(-q['cap'], join_style='mitre'); poly = inner if deck else q['poly'].difference(inner); poly = q['poly'] if poly.area < 4 else poly
    photo = roof_look(poly, H, core); c, leaf = photo if photo else (np.array([.11, .105, .1]), 1.); lum = float(c @ (.3, .55, .15)); r = lambda i: ((L['rand'] >> (i * 5)) & 31) / 31; red = leaf < .45 and c[0] > 1.2 * c[2] and c[0] > 1.14 * c[1] and lum > .07
    if pitched and (q.get('tile') or red and (area > 300 or c[0] > 1.7 * c[2])): rm, base = 'roof_tile', .19
    elif L['style'] == DECK: rm, base = 'concrete_smooth', .455
    elif pitched or (area < 330 and L['style'] in (HOUSE, FLAT, SHED) and lum < .25): rm, base = ('roof_shingle_brown', .125) if red or (c[0] > 1.15 * c[2] and r(1) > .5) else ('roof_shingle_grey', .166)
    elif lum > .2: rm, base = 'roof_membrane', .5
    else: rm, base = 'roof_gravel', .31
    g = np.clip(math.log2(max(lum, .03) / base) / 1.3, -1, 1) if leaf < .5 else (r(2) - .5) * .7; return ID[rm], int(128 + 127 * g)


def look(b, poly, H, core, steep):
    """Materials and window style."""
    a, k, n = b['area'], b['kind'], (b['name'] or '').lower(); h = zlib.crc32(b['id'].encode()); r = lambda i: ((h >> (i * 5)) & 31) / 31
    if 'deck' in n or 'garage' in n and a > 400 or k == 'parking': style = DECK
    elif a < 48 or k in ('shed', 'garage'): style = SHED
    elif k in ('hospital',) or re_any(n, 'hospital', 'clinic', 'research', 'laborator', 'medicine', 'cancer', 'health'): style = LAB
    elif k in ('retail', 'supermarket', 'commercial'): style = SHOP
    elif k == 'church' or 'church' in n or 'chapel' in n: style = HALL
    elif k == 'warehouse' or re_any(n, 'campus services', 'facility', 'plant'): style = SHED
    elif k in ('apartments',) or (k in ('yes', 'residential') and 360 < a and (steep or a < 900) and not b['name']): style = FLAT
    elif re_any(n, ' hall', 'residen', 'house', 'complex') and k in ('university', 'residential', 'yes') and a < 3500 and H > 8: style = DORM
    elif k in ('hotel',) or (H > 34): style = TOWER
    elif a <= 360 and k in ('yes', 'house', 'detached', 'residential', 'bungalow', 'semidetached_house'): style = HOUSE
    else: style = OFFICE
    known = WALLS.get(b['id']); greek = any('\u0391' <= ch <= '\u03a9' for ch in b['name'] or ''); campus = core and (k == 'university' or bool(b['name'])) and not greek; style = known[1] if known else FLAT if greek else style; brick = 'brick_red' if r(0) < .72 else 'brick_brown'
    if style == HOUSE: wm = pick(r(0), (.40, 'brick_red'), (.52, 'brick_brown'), (.60, 'brick_white'), (.80, 'siding_white'), (.92, 'siding_grey'), (1.1, 'stucco_cream'))
    elif style == FLAT: wm = pick(r(0), (.55, 'brick_red'), (.7, 'brick_brown'), (.86, 'siding_white'), (1.1, 'stucco_tan'))
    elif style == DORM: wm = pick(r(0), (.6, 'stucco_cream'), (.8, 'stucco_white'), (1.1, 'brick_red')) if campus else brick
    elif style == DECK: wm = 'concrete_smooth'
    elif style == LAB: wm = pick(r(0), (.45, 'precast_panel'), (.7, 'concrete_white'), (.85, 'stucco_white'), (1.1, 'brick_red'))
    elif style == SHED: wm = pick(r(0), (.4, 'siding_white'), (.7, 'siding_grey'), (1.1, 'brick_red')) if a < 60 else pick(r(0), (.5, 'brick_red'), (.8, 'stucco_grey'), (1.1, 'metal_panel_light'))
    elif style == SHOP: wm = pick(r(0), (.5, 'brick_red'), (.75, 'stucco_tan'), (1.1, 'stucco_cream'))
    elif style == TOWER: wm = pick(r(0), (.5, 'brick_red'), (.8, 'precast_panel'), (1.1, 'concrete_white'))
    elif style == HALL: wm = 'brick_red'
    else: wm = pick(r(0), (.55, 'stucco_cream'), (.8, 'stucco_white'), (1.1, 'precast_panel')) if campus else pick(r(0), (.5, 'brick_red'), (.7, 'precast_panel'), (.85, 'stucco_tan'), (1.1, 'brick_brown'))
    if known: wm = known[0]
    elif greek: wm = pick(r(0), (.6, 'brick_red'), (.85, 'brick_brown'), (1.1, 'brick_white'))
    elif style == HALL and campus: wm = 'stucco_cream'
    base = pick(r(4), (.45, 'granite'), (.75, 'limestone'), (1.1, 'concrete_smooth')) if not wm.startswith('marble') else pick(r(4), (.6, 'marble_grey'), (1.1, 'granite')); base = pick(r(4), (.45, 'concrete_smooth'), (.7, 'brick_brown'), (1.1, 'rubble_stone')) if style in (HOUSE, FLAT, SHED) else base; base = 'concrete_smooth' if wm == base else base
    plinth = None if style == DECK or a < 30 else (ID[base], int(128 + (r(5) - .5) * 60)); pipe = None if style in (DECK, SHOP, TOWER, LAB, SHED) else ID['paint_white'] if style in (HOUSE, FLAT) else ID['copper_brown'] if r(2) < .4 else ID['bronze_dark']
    return dict(style=style, wall=ID[wm], tint=int(128 + (r(3) - .5) * 90), var=h & 15, rand=h, plinth=plinth, pipe=pipe, trim=ID['paint_white' if style in (HOUSE, FLAT, SHED) else 'terracotta_cream'], coping=ID['concrete_white' if campus else 'metal_panel_light'], campus=campus)


def re_any(s, *w): return any(x in s for x in w)
def pick(v, *o): return next(m for t, m in o if v < t)


def axis(poly):
    """Main direction of the walls, −45…45°."""
    r = np.asarray(poly.exterior.coords); d = np.diff(r, axis=0); l = np.linalg.norm(d, axis=1); a = np.arctan2(d[:, 1], d[:, 0]) * 4; return math.atan2((l * np.sin(a)).sum(), (l * np.cos(a)).sum()) / 4


def pieces(G, poly):
    """Every surface of the roof with its outline and form."""
    import cv2
    out = []; gd = load()['ground']
    for k in range(G.n):
        c = G.lab == k; d = cv2.distanceTransform(np.pad(c.astype(np.uint8), 1), cv2.DIST_L2, 5)[1:-1, 1:-1] * .5; s = c & (d > .7) & G.seen; s = s if s.sum() > 30 else c; i = np.flatnonzero(s); i = i[np.linspace(0, len(i) - 1, min(len(i), 2500)).astype(int)]; P = np.c_[G.wx.flat[i], G.wy.flat[i]]; H = G.h.flat[i].astype(float); z = float(np.median(H))
        g = gd[np.clip(((960 - P[:, 1]) / .5).astype(int), 0, gd.shape[0] - 1), np.clip(((P[:, 0] + 620) / .5).astype(int), 0, gd.shape[1] - 1)]
        if z - np.nanmedian(g) < 1.6 and G.n > 1: continue               # a terrace or court, part of the ground
        tile = bool((G.tile & c).sum() > .5 * c.sum())
        for q in outline(G, k):
            parts = cut(q) if any(Polygon(h).area > 12 for h in q.interiors) else [(Polygon(q.exterior), [])]; fits = []
            for p, cuts in parts:
                r = ring(p.exterior.coords); n = len(r); e = np.roll(r, -1, 0) - r; o = np.c_[e[:, 1], -e[:, 0]] / np.hypot(*e.T)[:, None]; m = shapely.contains_xy(p, P); m = m if m.sum() > 20 else np.ones(len(P), bool); t = np.linspace(.1, .9, 7)
                side = [G.at(r[i] + e[i] * t[:, None] + o[i] * 1.0) for i in range(n)]; near = [q for q in range(G.n) if q > k or tile and q >= 0 and float(np.median(G.h[G.lab == q])) > z - 1.6]
                up = [i for i in range(n) if G.n > 1 and np.isin(side[i], near).mean() > .6]; fits.append(dict(ring=r, cuts=cuts, poly=p, **fit(r, P[m], H[m], [i for i in range(n) if on_cut(r[i], r[(i + 1) % n], cuts)], up, tile)))
            if all(f['flat'] for f in fits): out.append(dict(k=k, poly=q, flat=True, z=z, tile=tile, rms=max(f['rms'] for f in fits)))
            else: out += [dict(k=k, tile=tile, **f) for f in fits]
    for q in out:                                                       # plant rooms: small, low and set back on a larger roof
        if not q['flat'] or q['k'] == 0: q['plant'] = False; continue
        r = ring(q['poly'].exterior.coords); e = np.roll(r, -1, 0) - r; ln = np.hypot(*e.T); o = np.c_[e[:, 1], -e[:, 0]] / ln[:, None]; at = np.concatenate([G.at(r[i] + e[i] * np.linspace(.05, .95, max(2, int(ln[i])))[:, None] + o[i] * 1.0) for i in range(len(r))]); low = at[at >= 0]
        under = max((p for p in out if len(low) and p['k'] == np.bincount(low).argmax()), key=lambda p: p['poly'].area, default=None); q['plant'] = bool(under and (at < 0).mean() < .3 and q['poly'].area < .45 * under['poly'].area and 0 < q['z'] - under['z'] < 7)
    return out


def scraps(S):
    """A tiled piece below 20 m² with roof all round it, or any below 60 m² on a building without one real tiled slope, is a hatch, a rusty tank or a corner of a court: it goes flat and gets the cover of the main roof."""
    real = any(q.get('tile') and q['poly'].area > 60 for q in S)
    for q in S:
        if not q.get('tile') or q['poly'].area > (20 if real else 60) or len(S) < 2: continue
        o = shapely.unary_union([p['poly'] for p in S if p is not q]).buffer(.4); e = q['poly'].exterior
        if not real or e.intersection(o).length > .6 * e.length: q.update(tile=False, flat=True, scrap=True)


def skyway(i, spec):
    """Glazed bridge: a corridor along a centre line, its roof as high as the lidar says."""
    name, w, h, line, *more = spec; line = np.array(line, float); s = LineString(line); t = np.linspace(.08, .92, 60) * s.length; P = np.array([s.interpolate(v).coords[0] for v in t]); z = load()['roof']; H = []
    for p in P: a = z[int((960 - p[1]) / .5) - 2:int((960 - p[1]) / .5) + 3, int((p[0] + 620) / .5) - 2:int((p[0] + 620) / .5) + 3]; H.append(np.nanmedian(a) if np.isfinite(a).sum() > 3 else np.nan)
    top = float(np.nanmedian(H)); M = Mesh(); body = s.buffer(w / 2, cap_style='flat', join_style='mitre'); L = dict(style=TOWER, bay=2.4, storey=h - .3, n=1, floor=top - h, plinth=None, pipe=None, wall=ID['metal_panel_light'], tint=128, var=0, flat=(ID['roof_membrane'], 128), coping=ID['aluminium'], ang=0., campus=True); L.update(more[0] if more else {}); L['wall'] = ID.get(L['wall'], L['wall'])
    terrace(M, body, top, L, 0)
    for r in M.todo: r.update(ground=top - h, edge=True); emit(M, None, r, None)
    flat(M, body, top - h, ID['concrete_smooth'], 110, 0, down=True, ao=170); return finish(M), dict(id=i, name=None, kind='skyway', angle=0., core=True, close=True, style=TOWER, floor=round(top - h, 2), storeys=1, area=round(body.area), height=round(h, 1), steps=0, pitched=False, seen=True), dict(name=name, skyway=True, top=round(top, 2), underside=round(top - h, 2), line=line.tolist())


def face(M, a, b, z0, z1, N, mat, tint, seed, ao=255):
    """An upright board without windows from a to b."""
    M.poly([(a[0], z0, -a[1]), (b[0], z0, -b[1]), (b[0], z1, -b[1]), (a[0], z1, -a[1])], (N[0], 0, -N[1]), None, mat, tint, seed, ao)


def post(M, c, h, z0, z1, mat, tint, seed, d=(1., 0.)):
    """A square post, half as wide as h says."""
    d = np.asarray(d); o = np.array([d[1], -d[0]]); k = [c + h * (d * u + o * v) for u, v in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    for i, n in enumerate((o, d, -o, -d)): face(M, k[i], k[(i + 1) % 4], z0, z1, n, mat, tint, seed)


def shelter(M, S, thick, L, over):
    """A roof without walls: its edge, its underside and posts. Gables stay closed."""
    M.todo = [{**r, 'cap': True} for r in M.todo if r['top']]; used = []
    for q in S:
        p, z = q['poly'], q['z']; low = z - (thick if q['flat'] else over * q['tan'] + (.2 if L['campus'] else 0)); flat(M, p, low, ID['paint_white' if thick < .4 else 'metal_panel_light'], 118, L['var'], down=True, ao=190); r = ring(p.exterior.coords)
        for i in range(len(r) if q['flat'] else 0): a, b = r[i], r[(i + 1) % len(r)]; d = (b - a) / max(np.hypot(*(b - a)), 1e-6); face(M, a, b, low, z, (d[1], -d[0]), ID['metal_panel_light'], 118, L['var'])
        for c in ways.posts(p, 5.2 if low - float(gr_.height(*p.centroid.coords[0])) < 5 else 8.5, .35 if q['flat'] else .12):
            if any(np.hypot(*(c - u)) < 2.2 for u in used): continue
            used.append(c); g = float(gr_.height(*c)) - .25; post(M, c, .055 + .012 * (low - g), g, low, ID['paint_white'], 116, L['var'], (math.cos(L['ang']), math.sin(L['ang'])))


def passages(M, D, poly, S, L):
    """Open the ground floor where ways lead under the building: no wall below the floor above, side walls and a ceiling with lamps along the way."""
    out = []; base, st = L['floor'], L['storey']
    for z, g, clear in ways.corridors(poly):
        top = min((q['z'] for q in S if q['poly'].intersection(z).area > .12 * z.area), default=None)
        if top is None: continue
        s = base + st * math.ceil((g + clear - base) / st - .06); s = s if top - s > 2.2 else top - .5
        if s - g < 2.2: continue
        near, todo, M.todo, edge = z.buffer(.06, join_style='mitre'), M.todo, [], []
        for r in todo:
            a, d, ln = r['a'], r['d'], r['ln']; o = np.array([d[1], -d[0]]); x = LineString([a - o * .12, a + d * ln - o * .12]).intersection(near) if r['ground'] is None or r['ground'] < s - .3 else None
            iv = [] if x is None else sorted((max(t.min(), 0.), min(t.max(), ln)) for t in ((shapely.get_coordinates(q) - a) @ d for q in getattr(x, 'geoms', [x]) if q.length > .3))
            if not iv: M.todo.append(r); continue
            if r['top']: M.todo.append({**r, 'cap': True})
            at = 0.
            for s0, s1 in iv + [(ln, ln)]:
                if s0 - at > .05: wall(M, a + d * at, a + d * s0, r['z1'], r['L'], None, (r['ends'][0] if at == 0 else 0, r['ends'][1] if s0 == ln else 0), r['ground'])
                if s1 - s0 > .05 and r['z1'] > s + .05: wall(M, a + d * s0, a + d * s1, r['z1'], r['L'], None, (0, 0), s); M.todo[-1]['edge'] = True
                if s1 - s0 > .5: edge.append(LineString([a + d * s0 - o * .24, a + d * s1 - o * .24]))
                at = s1
        m = shapely.line_merge(shapely.unary_union([shapely.set_precision(e, .5) for e in edge])) if edge else LineString()
        for q in getattr(m, 'geoms', [m]):                                # a long opening is an arcade
            if q.length < 11: continue
            for t in np.linspace(.4, q.length - .4, max(2, round(q.length / 4.2) + 1)):
                at = lambda t: shapely.get_coordinates(q.interpolate(min(max(t, 0), q.length)))[0]; p = at(t); v = at(t + .2) - at(t - .2)
                if ways.free(p): post(M, p, .21, float(gr_.height(*p)) - .3, s, L['wall'], L['tint'], L['var'], v / max(np.hypot(*v), 1e-6))
        for j, q in enumerate((z.exterior, *z.interiors)):
            c = shapely.get_coordinates(shapely.geometry.polygon.orient(Polygon(q)).exterior)
            for a, b in zip(c, c[1:]):
                ln = float(np.hypot(*(b - a)))
                if ln < .1 or poly.boundary.distance(shapely.Point((a + b) / 2)) < .15: continue
                d = (b - a) / ln; low = float(gr_.height(*np.linspace(a, b, 6).T).min()) - .4; inward = (-d[1], d[0]) if j == 0 else (d[1], -d[0]); face(M, a, b, low, s, inward, L['wall'], L['tint'], L['var'], 170)
        flat(M, z, s, ID['concrete_smooth'], 118, L['var'], down=True, ao=150); out.append(dict(outline=np.round(shapely.get_coordinates(z.exterior)[:-1], 2).tolist(), underside=round(s, 2), ground=round(g, 2)))
        if D is not None:
            c = shapely.get_coordinates(z.minimum_rotated_rectangle.exterior)[:-1]; e = [c[1] - c[0], c[2] - c[1]]; u, v = e if np.hypot(*e[0]) > np.hypot(*e[1]) else e[::-1]; ln = float(np.hypot(*u)); m = c.mean(0); u = u / ln
            for t in (np.arange(max(1, round(ln / 5.5))) + .5) / max(1, round(ln / 5.5)) * ln - ln / 2:
                p = m + u * t
                if shapely.contains_xy(z.buffer(-.4), *p): gr_.Frame(D, p, u, np.array([u[1], -u[0]]), s, 128, 0).box(-.45, .45, -.12, .12, -.07, 0, ID['lamp_glow'], 'fblr'); gr_.Frame(D, p, u, np.array([-u[1], u[0]]), s, 128, 0).box(-.45, .45, .119, .12, -.07, 0, ID['lamp_glow'], 'f')
    return out


def finish(M):
    P, N, T, E, F, I = M.out(); q = P[I]; fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); k = np.linalg.norm(fn, axis=1) > 1e-4; I, fn = I[k], fn[k]; wrong = (fn * N[I[:, 0]]).sum(1) < 0; I[wrong] = I[wrong][:, ::-1]; return P, N, T, E, F, I, int(wrong.sum())


def blocked(p):
    """Does another building (or a deep canopy) stand here?"""
    z = load()['roof']; r, c = int((960 - p[1]) / .5), int((p[0] + 620) / .5)
    if not (1 <= r < z.shape[0] - 1 and 1 <= c < z.shape[1] - 1): return False
    v = z[r - 1:r + 2, c - 1:c + 2]; return bool(np.isfinite(v).sum() > 6 and np.nanmedian(v) > float(gr_.height(*p)) + 2.2)


def entries(M, D, E, poly, L, area):
    """Doors at the places E (ground.ways_in, main entrance first): each takes the middle of a bay, stands on a storey of the building where one is near, and has a landing and a way down to the ground."""
    out = []; style, st, base = L['style'], L['storey'], L['floor']; walls = [r for r in M.todo if r['ground'] is None]; small = style in (HOUSE, SHED); campus = L['campus']; seed = L['var']; many = {'double': 5, 'service': 2, 'cars': 2, 'garage': 1, 'house': 1, 'shed': 1}
    for j, e in enumerate(E):
        main_ = not out; k = 'house' if style == HOUSE else ('garage' if 17 < area < 70 else 'shed' if area < 30 else 'service') if style == SHED else 'cars' if style == DECK and e['rank'] < 20 else 'double' if e['rank'] >= 20 or main_ else 'service'
        for k, low in ((k, False), (k if k == 'house' else 'shed', True)) if small and main_ else ((k, False),):   # where the usual door does not fit under the eaves, a lower or smaller one
            if many[k] <= 0: continue
            S = {'house': dict(w=.95, h=2.12, trim='paint_white', leaf='wood_door', floor='walk_concrete', porch=area > 130 and L['rand'] % 3 != 0), 'garage': dict(w=2.5, h=2.1, trim='paint_white', leaf='siding_white', floor='walk_concrete'),
                 'service': dict(w=1., h=2.12, trim='paint_grey', floor='walk_concrete'), 'shed': dict(w=.8, h=1.9, trim='paint_white', floor='walk_concrete'), 'cars': dict(w=5.4, h=2.35, trim='concrete_smooth', floor='walk_concrete'),
                 'double': dict(w=1.9 if style != FLAT else 1.7, h=2.85, trim='paint_white' if style == FLAT or not campus and style == OFFICE and L['rand'] % 2 else 'limestone', lamps=main_ or style == FLAT, canopy=main_ and (style in (LAB, TOWER, SHOP) or style == OFFICE and L['wall'] in (ID['precast_panel'], ID['concrete_white'])), floor='walk_concrete')}[k]
            S = dict(S, kind=k); half = S['w'] / 2 + {'double': .34, 'house': .2, 'cars': .36, 'garage': .12, 'service': .1, 'shed': .08}[k]; best = None
            for r in walls:
                t = float((e['c'] - r['a']) @ r['d']); off = abs(float((e['c'] - r['a']) @ e['o'])); s = min(max(t, half + .05), r['ln'] - half - .05)
                if r['d'] @ e['d'] > .94 and r['ln'] > 2 * half + .1 and (best is None or off + abs(s - t) < best[0]): best = (off + abs(s - t), s, r)
            if best is None or best[0] > 2.5: continue
            _, s, r = best; sure = e['rank'] > 70; tries = [s]
            if r['fits'] and k != 'cars': c = int(min(max((s - r['m']) / r['w'], 0), r['fits'] - 1)); near = [c] if e['rank'] >= 100 else [c, c + 1, c - 1]; tries = [r['m'] + r['w'] * (q + .5) for q in sorted(near, key=lambda q: abs(r['m'] + r['w'] * (q + .5) - s)) if 0 <= q < r['fits']] + ([s] if main_ or sure else [])
            o = np.array([r['d'][1], -r['d'][0]]); w = None
            for s in tries:
                c = r['a'] + r['d'] * s; w = gr_.view(c, r['d'], o, S['w'] + .5, poly, sure or main_)
                if w: break
            if not w and main_:                                              # better a door in a poor place than none
                for s in tries:
                    c = r['a'] + r['d'] * s; w = gr_.view(c, r['d'], o, S['w'] + .5, poly, True, True)
                    if w: break
                w = w or dict(level=e['level'], walk=0, drive=0)
            if not w or any(np.hypot(c[0] - x['x'], c[1] + x['z']) < (5 if sure else 8) for x in out): continue
            z = w['level']; S['porch'] = S.get('porch') and max(z, base) + S['h'] + .75 < r['z1']; f = base + st * math.ceil((z - .13 - base) / st)                          # the storey this door leads to; far from any, it opens onto a landing between two
            if f - z < (1.4 if k in ('house', 'double') else .7): z = max(z, f)
            top = z + S['h'] + {'double': .5, 'cars': .55, 'house': .62 if S.get('porch') else .2}.get(k, .15)
            if low and top > r['z1'] - .1 and S['h'] - (top - r['z1'] + .11) >= 1.72: S['h'] -= top - r['z1'] + .11; top = r['z1'] - .11
            if top > r['z1'] - .1:
                if k != 'double' or z + 2.75 > r['z1'] - .1: continue
                S['h'] = r['z1'] - .1 - z - .5; top = r['z1'] - .1
            if D is not None: d = gr_.door(D, dict(c=c, d=r['d'], o=o, z=z, main=main_, paths=gr_.WALK + (gr_.DRIVE if k != 'double' or e['drive'] > e['walk'] else ())), S, ID, L['rand'] + j, poly)
            r['doors'].append(dict(s=s, half=max(half, r['w'] / 2 - .1 if k == 'double' and r['fits'] else half), side=half, top=top)); many[k] -= 1
            if D is not None and d: out.append(d)
            break
    return out


def drives(poly, r):
    """Where a car park or drive touches a parking deck over at least six metres: ways in for cars."""
    out = []
    for i in range(len(r)):
        a, b = r[i], r[(i + 1) % len(r)]; ln = float(np.hypot(*(b - a)))
        if ln < 8: continue
        d = (b - a) / ln; o = np.array([d[1], -d[0]]); s = np.arange(3.2, ln - 3.2, .8); P = a + d * s[:, None]; ok = np.array([all(np.isin(gr_.kind(*(p + d * u + o * np.array([[1.], [3.], [6.]])).T), gr_.DRIVE).all() for u in (-2.6, 0, 2.6)) for p in P]); i0 = np.flatnonzero(ok)
        if not len(i0): continue
        c = P[i0[np.argmin(np.abs(i0 - i0.mean()))]]; w = gr_.view(c, d, o, 5.6, poly)
        if w: out.append((len(i0), dict(c=c, d=d, o=o, rank=5, **w)))
    return [q for _, q in sorted(out, key=lambda t: -t[0])[:2]]


def make(job):
    b, measured = job
    if 'skyway' in b: g, meta, facts = skyway(b['id'], b['skyway']); return (meta, *g, None, facts)
    if (measured or {}).get('outline'): b = {**b, 'footprint': measured['outline'], 'holes': [], 'area': Polygon(measured['outline']).area}
    poly = Polygon(b['footprint'], b['holes']).buffer(0)
    if ways.nobody(b, poly): return None
    poly, moved = (poly, None) if measured else ways.settle(b, poly); poly = ways.shape(b, poly); part = b.get('part', 0); roof_only = ways.roof(b)
    if part: poly = max((g for g in getattr(poly, 'geoms', [poly])), key=lambda g: g.intersection(Polygon(ways.KEEP[b['id']][part])).area)
    if b['id'] in ways.KEEP or poly.area < .97 * b['area']: b = {**b, 'area': poly.area if part or poly.geom_type == 'Polygon' else max(g.area for g in poly.geoms)}
    if poly.is_empty: return None
    if poly.geom_type != 'Polygon': poly = max(poly.geoms, key=lambda g: g.area)
    c = poly.centroid; inside = lambda m: CORE[0] - m < c.x < CORE[2] + m and CORE[1] - m < c.y < CORE[3] + m; x0, y0, x1, y1 = poly.bounds
    if poly.area < 9 or b['id'] in NOT or not (OUTER[0] < x0 - 1 and x1 + 1 < OUTER[2] and OUTER[1] < y0 - 1 and y1 + 1 < OUTER[3]) or (measured or {}).get('none') or b['kind'] in ('bridge',) or b['tags'].get('layer') == '-1' and b['id'] == 'way/775044182': return None   # the last one lies under a lawn
    core, close = inside(0), inside(150); poly = poly.simplify(.2 if core else .45 if close else .7).buffer(0); poly = poly if poly.geom_type == 'Polygon' else max(poly.geoms, key=lambda g: g.area); gr, roof = b['ground'], b['roof']; cover_ = b['lidarCover']; seen = (roof.get('points') or 0) >= 6 and roof.get('p50') is not None and cover_ >= (.5 if b['core'] else .06)   # returns per square metre; thinned outside the core
    full = seen; seen = seen or (roof.get('points') or 0) >= 25 and cover_ >= .1 and roof['p90'] - roof['p10'] < 5 and 2.4 < roof['p50'] - gr['mean'] < 16   # half hidden by trees, but what there is agrees
    if poly.area < 9: return None
    a = b['area']; lv = b['tags'].get('building:levels'); lv = int(float(lv)) if lv and lv.replace('.', '').isdigit() else None; mean = gr['mean']; ang = axis(poly); deck = b['kind'] == 'parking' or 'deck' in (b['name'] or '').lower(); G = segment(poly, ang, load()['roof'], None if deck else tiled, 2.8 if deck else 1.3) if core and full and not measured else None; S = pieces(G, poly) if G else []; scraps(S)
    if b['source'] == 'lidar' and seen and roof['p50'] - mean > max(22, 1.6 * a ** .5): return None                                          # birds, cranes, tree tops
    if not S:                                                           # one roof over the whole outline
        r = ring(poly.exterior.coords); deep = shapely.maximum_inscribed_circle(poly).length
        if measured and 'eaves' in measured: S = [dict(poly=poly, ring=r, flat=False, z=measured['eaves'], tan=measured['slope'], cap=measured['band'], speed=None) if 'band' in measured else dict(poly=poly, flat=True, z=measured['eaves'])]
        elif seen and (roof.get('pitched') or 0) > (.42 if a < 500 else .5) and not poly.interiors:
            p = roof.get('pitchDeg') or 25; tan = math.tan(math.radians(min(max(p, 12), 48))); eave = min(max(roof['p10'] - .1, roof['p50'] - .5 * deep * tan), roof['p50']); t = min(max((max(roof['p90'], eave + .6) - eave) / max(deep, .5), .21), 1.1); tan = min(max(tan, t * .8), t * 1.15) if 12 < p < 50 else t; S = [dict(poly=poly, ring=r, flat=False, z=max(eave, mean + 2.3), tan=tan, cap=None, speed=None)]
        elif seen: S = [dict(poly=poly, flat=True, z=max(roof['p50'], mean + 2.4))]
        else:
            z = mean + (lv * {'university': 4.1, 'hospital': 4.2, 'school': 3.9, 'office': 3.9, 'commercial': 3.9}.get(b['kind'], 3.1) + .3 if lv else 2.6 if a < 48 else 3.4 if a < 130 else 6.2 if a < 420 else 8.5); S = [dict(poly=poly, flat=True, z=z)] if a > 700 or poly.interiors or b['kind'] in ('retail', 'parking', 'commercial', 'office') else [dict(poly=poly, ring=r, flat=False, z=z, tan=max(2.6 / max(deep, 3), .3), cap=None, speed=None)]
        if roof_only and ways.OPEN.get(b['id'], (0, None))[1]: S = [dict(poly=poly, flat=True, z=mean + ways.OPEN[b['id']][1])]
        for q in S: q.update(k=0, cuts=[], plant=False, guess=True)
    if b['tags'].get('building:part') == 'roof':                            # over walks; where the lidar shows more it saw the trees above
        for q in S: g = float(np.median(gr_.height(*shapely.get_coordinates(q['poly'].exterior).T))); q['z'] = g + 2.9 if q['z'] - g > 4 else q['z']
    main_ = max(S, key=lambda q: q['poly'].area * (1 if not q['plant'] else .1)); body = main_['z']; tall = max(q['z'] for q in S); steep = sum(q['poly'].area for q in S if not q['flat']) > .4 * sum(q['poly'].area for q in S); L = look(b, poly, body - mean, core, steep); L.update(ang=ang, grid=G, body=poly); bay, st, up = STYLE[L['style']]
    r = ring(poly.exterior.coords); small = L['style'] in (HOUSE, SHED); E = gr_.ways_in(poly, r, small, blocked) if close and not roof_only else []; d = np.roll(r, -1, 0) - r; ln = np.hypot(*d.T); rim = np.concatenate([gr_.height(*(r[i] + d[i] * np.linspace(0, 1, max(2, int(ln[i])))[:, None] + np.array([d[i][1], -d[i][0]]) / max(ln[i], 1e-6) * .5).T) for i in range(len(r))])
    base = (E[0]['level'] if E else float(np.percentile(rim, 80 if small else 65))) + up                              # the ground floor follows the main entrance …
    need = lambda: max(base, E[0]['level'] if E else base) + {HOUSE: 2.6, SHED: 2.45}.get(L['style'], 3.0) - body
    if not (small and need() < 1.3):
        while body - base < 2.5 and base - st > rim.min() - 1.2: base -= st                                            # … which may lead to an upper floor
    lift = need()
    if 0 < lift < 1.8 and E:                                              # eaves measured among trees, too low for the door: the whole roof goes up
        for q in S: q['z'] += lift
        body += lift; tall += lift
    if small and E:
        for q in S: q['z'] = max(q['z'], max(base, E[0]['level']) + 2.5)
    n = lv if lv and .6 < (body - base) / (lv * st) < 1.6 else max(1, round((body - base) / st)); st = min(max((body - base) / n, 2.3), 7.9); L.update(bay=bay, storey=st, floor=base); M = Mesh(); D = Mesh() if inside(60) else None; facts = []; tilt = None; rng = np.random.default_rng(L['rand']); M.detail = D
    if D is not None: D.lat = base + {HOUSE: -.03, FLAT: .3, SHED: .1}.get(L['style'], .45)
    for q in sorted(S, key=lambda q: (not q.get('tile'), -q['poly'].area)):
        q['cover'] = cover(q, q['z'] - mean, core, L, a); q['top'] = cover(q, q['z'] - mean, core, L, a, True) if q.get('cap') and not q['flat'] else None
        if not q['flat']: tilt = tilt or q['cover']; q['cover'] = tilt
    for q in S:
        if q.get('scrap') and main_['flat']: q['cover'] = main_['cover']
    deck = next((q['cover'] for q in sorted(S, key=lambda q: -q['poly'].area) if q['flat']), (ID['roof_membrane'], 118)); n0 = None
    for q in S:
        l = {**L, **storeys(L, base, q['z']), 'k': q['k'] if q['k'] or len(S) > 1 else None, 'near': [(p['poly'].buffer(.03), p['z'] if p['flat'] else None, p['k']) for p in sorted(S, key=lambda p: p['z']) if p is not q], 'flat': q['cover'] if q['flat'] else q['top'] or deck, 'pitched': tilt}; n0 = l['n'] if q is main_ else n0
        if q['plant']: l.update(style=None, wall=ID['metal_panel_light'], tint=104)
        if roof_only: l.update(style=None)
        rise = 0 if not close or q['plant'] or a < 90 or roof_only or L['style'] in (HOUSE, SHED) else 1.05 if L['style'] == DECK else .9 if a > 350 else .5
        if not q['flat']:
            if q['speed'] is None:
                r = q['ring']; q['speed'] = sp = np.ones(len(r)); p = .7 if L['style'] in (HOUSE, SHED) else .25 if L['style'] == FLAT else 0
                for i in gables(r):
                    if sp[i - 1] and sp[(i + 1) % len(r)] and rng.random() < p: sp[i] = 0
            if slope(M, q['ring'], q, l, 0 if not close else .45 if a < 400 else .8, q['cuts']): pass
            else: q['flat'] = True; q['z'] += .3; l.update(storeys(L, base, q['z'])); terrace(M, q['poly'], q['z'], l, 0)
        else: terrace(M, q['poly'], q['z'], l, rise)
        facts.append(dict(form='flat' if q['flat'] else 'gable' if (np.asarray(q['speed']) == 0).sum() > len([i for i in range(len(q['ring'])) if on_cut(q['ring'][i], q['ring'][(i + 1) % len(q['ring'])], q['cuts'])]) else 'hip', z=round(q['z'], 2), slope=None if q['flat'] else round(q['tan'], 3), flatTop=None if q['flat'] or not q['cap'] else round(q['z'] + q['cap'] * q['tan'], 2), plant=q['plant'], material=NAME[(l['flat'] if q['flat'] else tilt)[0]], tint=(l['flat'] if q['flat'] else tilt)[1], rms=None if q.get('guess') else round(q['rms'], 2), outline=np.round(np.asarray(q['poly'].exterior.coords)[:-1], 2).tolist(), holes=[np.round(np.asarray(h.coords)[:-1], 2).tolist() for h in q['poly'].interiors]))
    under = []
    if roof_only and close: shelter(M, S, ways.OPEN.get(b['id'], (.35, 0))[0], L, .45 if a < 400 else .8)
    elif close: under = passages(M, D, poly, S, L)
    if L['style'] == DECK and D is not None: E += drives(poly, r)
    doors = entries(M, D, E, poly, L, a) if E else []; last = None
    for w in M.todo: last = emit(M, D, w, last)
    P, N, T, E, F, I, wrong = finish(M); detail = finish(D)[:6] if D is not None and D.p else None
    meta = dict(doors=doors, id=b['id'] + (f'#{part + 1}' if part else ''), name=b['name'], kind=b['kind'], angle=math.degrees(ang), core=core, close=close, style=L['style'], floor=round(base, 2), storeys=n0, area=round(poly.area), height=round(float(P[:, 1].max() - mean), 1), steps=len(S), pitched=any(not q['flat'] for q in S), seen=seen)
    return meta, P, N, T, E, F, I, wrong, detail, dict(name=b['name'], ground=gr, floor=round(base, 2), doors=doors, storeys=n0, storey=round(L['storey'], 2), bay=bay, style=STYLES[L['style']], wall=NAME[L['wall']], wallTint=L['tint'], angle=round(math.degrees(ang), 2), measured='lidar 2018' if G else 'photograph 2024' if measured else 'lidar 2018, thinned' if seen else None, roofs=facts, **(dict(open=True) if roof_only else {}), **(dict(passages=under) if under else {}), **(dict(moved=moved) if moved else {}))


def safe(job):
    try: return make(job)
    except Exception as e:
        import traceback
        return f"{job[0]['id']}: {type(e).__name__} {e} ({traceback.extract_tb(e.__traceback__)[-1].lineno})"


def main():
    B = json.load(open(f'{ROOT}/data/geo/buildings.json', encoding='utf8')); H = json.load(open(f'{ROOT}/data/geo/measured_heights.json', encoding='utf8')); only = sys.argv[1:]; B += [dict(id=i, name=s[0], skyway=s) for i, s in SKYWAYS.items()]; jobs = [({**b, 'part': k} if k else b, H.get(b['id'])) for b in B if ('skyway' in b or b['id'] not in SKYWAYS) and (not only or b['id'] in only or b['name'] in only) for k in range(len(ways.KEEP.get(b['id'], [0])))]
    if len(jobs) < 20: R = [safe(j) for j in jobs]
    else:
        gr_.drawn()
        with Pool(min(12, os.cpu_count() or 4)) as p: R = p.map(safe, jobs, 24)
    bad = [r for r in R if isinstance(r, str)]; R = [r for r in R if r and not isinstance(r, str)]; print(len(R), 'buildings,', len(bad), 'failed', bad[:6]);
    if len(bad) > max(2, len(jobs) // 50): raise SystemExit('massing.py: too many buildings failed, nothing written')
    vs = np.cumsum([0] + [len(r[1]) for r in R]).astype(np.uint32); is_ = np.cumsum([0] + [len(r[6]) for r in R]).astype(np.uint32)
    cat = lambda k, d: np.concatenate([r[k] for r in R]).astype(d); out = f'{ROOT}/.cache/work/bpack/massing.npz' if not only else f'{ROOT}/.cache/work/bpack/massing_some.npz'; os.makedirs(os.path.dirname(out), exist_ok=True); tmp = out[:-4] + f'.{os.getpid()}.tmp.npz'
    none = finish(Mesh())[:6] if 0 else tuple(np.zeros((0, k), t) for k, t in ((3, 'f4'), (3, 'f4'), (2, 'f4'), (4, 'u1'), (4, 'u1'), (3, 'u4'))); Q = [r[8] or none for r in R]; more = {k: np.concatenate([q[i] for q in Q]).astype(t) for i, (k, t) in enumerate((('dpos', '<f4'), ('dnrm', '<f4'), ('duv', '<f4'), ('dem', 'u1'), ('dfac', 'u1'), ('didx', '<u4')))}; more.update(dv=np.cumsum([0] + [len(q[0]) for q in Q]).astype(np.uint32), di=np.cumsum([0] + [len(q[5]) for q in Q]).astype(np.uint32))
    np.savez(tmp, **more, pos=cat(1, '<f4'), nrm=cat(2, '<f4'), uv=cat(3, '<f4'), em=cat(4, 'u1'), fac=cat(5, 'u1'), idx=cat(6, '<u4'), v=vs, i=is_, meta=np.array(json.dumps([r[0] for r in R]))); os.replace(tmp, out)
    if not only: tmp = f'{ROOT}/.cache/work/bpack/facts.{os.getpid()}.tmp'; json.dump({r[0]['id']: r[9] for r in R}, open(tmp, 'w', encoding='utf8'), ensure_ascii=False); os.replace(tmp, f'{ROOT}/.cache/work/bpack/facts.json')
    m = [r[0] for r in R]; print(f'{vs[-1]} vertices, {is_[-1]} triangles; flipped {sum(r[7] for r in R)}; pitched {sum(x["pitched"] for x in m)}, stepped {sum(x["steps"] > 1 for x in m)}, without lidar {sum(not x["seen"] for x in m)}; core {sum(x["core"] for x in m)} with {sum(len(r[6]) for r in R if r[0]["core"])} triangles; details {len(more["didx"])} triangles, {sum(len(x.get("doors", [])) for x in m)} doors')


if __name__ == '__main__': main()
