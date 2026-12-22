"""Where the stand-ins meet the ground: the drawn terrain, what lies around a house, its entrances; then plinths, doors, landings and steps.
Rules: docs/buildings/GROUND_FLOOR.md. Coordinates are campus metres (x east, y north); heights are world Y. Used by massing.py.
"""
import gzip, json, math, os, pickle, re, zlib
import numpy as np, shapely
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../..'))
WALK, DRIVE = (1, 2, 7, 8), (3, 18, 19)                                  # classes of world.json, surface: concrete, brick, stone, deck | asphalt, court, kerb
CLEAR = .6                                                               # metres between the ground and the lowest glass
L = {}
# What the shader draws, read from its own table: (width, height, sill, casing) of the windows of each style.
WINDOWS = {n: tuple(float(v) for v in q) for n, *q in re.findall(r'/\* (\w+)\s*\*/ \{ w: ([-\d.]+), h: ([\d.]+), sill: ([\d.]+),.*?trim: ([\d.]+)', open(f'{ROOT}/src/world/buildings/facade.glsl.ts', encoding='utf8').read())}


class Plain(pickle.Unpickler):
    """Only arrays and plain containers."""
    def find_class(self, module, name):
        if module.split('.')[0] == 'numpy': return super().find_class(module, name)
        raise pickle.UnpicklingError(f'{module}.{name}')


def grid(g):
    """A height grid of world.json; the inverse of decodeDelta2() in src/world/terrainData.ts."""
    with open(f'{ROOT}/public/assets/{g["file"]}', 'rb') as f: d = np.frombuffer(gzip.decompress(f.read()), np.uint8)
    n = g['rows'] * g['cols']; e = (d[:n].astype(np.uint16) | d[n:].astype(np.uint16) << 8).reshape(g['rows'], g['cols']); z = ((e >> 1) ^ (0 - (e & 1)).astype(np.uint16)).astype(np.uint16)
    return (g['offset'] + np.cumsum(np.cumsum(z, 1, dtype=np.uint16), 0, dtype=np.uint16) * g['scale']).astype(np.float32), g


def land():
    """Opened once per process."""
    if L: return L
    with open(f'{ROOT}/public/assets/world/world.json', encoding='utf8') as f: w = json.load(f)
    L['core'], L['outer'], s = grid(w['terrain']['core']), grid(w['terrain']['outer']), w['surface']
    with open(f'{ROOT}/public/assets/{s["file"]}', 'rb') as f: L['kind'] = np.frombuffer(gzip.decompress(f.read()), np.uint8).reshape(s['rows'], s['cols'])
    with open(f'{ROOT}/public/assets/{w["trees"]["file"]}', 'rb') as f: b = gzip.decompress(f.read()); n = w['trees']['count']; T = np.c_[np.frombuffer(b, np.float32, n), -np.frombuffer(b, np.float32, n, n * 4)]
    f = f'{ROOT}/data/geo/props.json'; P = [(q['x'], q['y']) for q in json.load(open(f, encoding='utf8')) if not q['type'].startswith(('flag', 'bus', 'sign'))] if os.path.exists(f) else []; L['trees'] = cKDTree(np.r_[T, np.array(P, float).reshape(-1, 2)])   # trunks, benches, lamps
    L['ways_in'], L['streets'] = entrances(); L['street'] = shapely.STRtree(L['streets']) if L['streets'] else None; return L


def height(x, y):
    """The surface people stand on, with the same split into triangles as TerrainData.height()."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    def one(Z, g):
        u = np.clip((x - g['x0']) / g['res'], 0, g['cols'] - 1.0001); v = np.clip((g['y1'] - y) / g['res'], 0, g['rows'] - 1.0001); c, r = u.astype(int), v.astype(int); fx, fy = u - c, v - r
        a, b, d, e = Z[r, c], Z[r, c + 1], Z[r + 1, c], Z[r + 1, c + 1]; return np.where(fx >= fy, a + (b - a) * fx + (e - b) * fy, a + (d - a) * fy + (e - d) * fx)
    g = land()['core'][1]; k = (x >= g['x0']) & (x <= g['x0'] + (g['cols'] - 1) * g['res']) & (y <= g['y1']) & (y >= g['y1'] - (g['rows'] - 1) * g['res']); return np.where(k, one(*L['core']), one(*L['outer']))


def kind(x, y):
    """Surface class at a point, 255 outside the core."""
    x, y = np.asarray(x, float), np.asarray(y, float); c, r = np.floor((x + 620) * 2).astype(int), np.floor((960 - y) * 2).astype(int); k = (c >= 0) & (r >= 0) & (c < 2880) & (r < 2880); return np.where(k, land()['kind'][np.clip(r, 0, 2879), np.clip(c, 0, 2879)], 255)


def entrances():
    """Where people walk in, and streets that houses face. [(x, y, rank)]: 3 = main entrance, 2 = entrance node of OpenStreetMap, 1 = footpath that ends at a wall."""
    f = f'{ROOT}/.cache/geo/osm.pkl'
    if not os.path.exists(f): return [], []
    with open(f, 'rb') as h: o = Plain(h).load()
    use = {}; ends = set(); streets = []; xy = lambda n: tuple(o['xy'][o['ids'][n]]); out = [(*xy(n), 3 if t['entrance'] == 'main' else 2) for n, t in o['ntags'].items() if t.get('entrance') not in (None, 'emergency', 'service', 'garage') and n in o['ids']]
    for nd, t in o['ways'].values():
        if 'highway' not in t: continue
        for n in nd: use[n] = use.get(n, 0) + 1
        if t['highway'] in ('footway', 'path', 'steps', 'pedestrian', 'corridor') and t.get('bridge') != 'yes' and t.get('tunnel') is None: ends |= {nd[0], nd[-1]}
        elif t['highway'] in ('residential', 'tertiary', 'secondary', 'primary', 'unclassified', 'living_street'): P = [xy(n) for n in nd if n in o['ids']]; streets += [LineString(P)] if len(P) > 1 else []
    return out + [(*xy(n), 1) for n in ends if use[n] == 1 and n in o['ids']], streets


# ---------------------------------------------------------------------------------------------------- entrances
def view(c, d, o, W, poly=None, sure=False, force=False):
    """What a door W metres wide at point c of a wall (direction d, outside o) opens onto: level of the landing and kind of ground, or None where nobody could stand. sure: a known entrance; force: better a poor place than none."""
    G = land(); u = np.array([-.5, 0, .5]) * W; v = np.array([.3, .8, 1.3, 1.7, 2.3, 3.0]); P = c + d * u[:, None, None] + o * v[None, :, None]; z = height(P[..., 0], P[..., 1]); cross = float(np.abs(z[2, :4] - z[0, :4]).max()) / W
    if not force and (cross > (.2 if sure else .1) or z[1, :4].max() - z[1, 0] > .4 or (not sure and z[1, 0] - z[1, 5] > 1.0)): return None
    if poly is not None and shapely.contains_xy(poly, P[:, 2:, 0].ravel(), P[:, 2:, 1].ravel()).any(): return None
    if G['trees'].query(c + o * np.array([[.9], [1.7], [2.5]]))[0].min() < (.95 if sure or force else 1.2): return None
    k = kind(P[..., 0], P[..., 1])[:, 1:]; return dict(level=float(z[:, :4].max()) + .015, cross=cross, walk=float(np.isin(k, WALK).mean()), drive=float(np.isin(k, DRIVE).mean()))


def paving(c, o, far, kinds=WALK):
    """Metres from the wall at c to the nearest paving straight ahead, None if there is none within `far` or a street or water lies between. c: one point or many."""
    v = np.arange(.7, far + .8, .4); c = np.atleast_2d(c); P = c[:, None] + o * v[None, :, None]; k = kind(P[..., 0], P[..., 1]); on = np.isin(k, kinds); on = on[:, :-1] & on[:, 1:]; bad = np.isin(k, (3, 11, 19) if 3 not in kinds else (11,))[:, :-1]
    i = np.where(on.any(1), on.argmax(1), -1); return [None if a < 0 or b[:a].any() else float(v[a]) for a, b in zip(i, bad)]


def ways_in(poly, r, small, blocked):
    """Places for doors on the outline r, the most important first: dicts with point c, direction d, outside o, rank, level …  blocked(x, y): another building stands there."""
    G = land(); n = len(r); W = 1.3 if small else 2.6; E = []; edge = shapely.LinearRing(r)
    for i in range(n):
        a, b = r[i], r[(i + 1) % n]; ln = float(np.hypot(*(b - a)))
        if ln > (2.2 if small else 3.2): d = (b - a) / ln; E.append((a, d, np.array([d[1], -d[0]]), ln))
    if not E: return []
    def at(q, rank, sure=False, shift=(0, 1.2, -1.2, 2.6, -2.6, 4.5, -4.5), force=False):
        a, d, o, ln = q[0]
        for t in shift:
            s = q[1] + t
            if not W / 2 + .3 < s < ln - W / 2 - .3: continue
            c = a + d * s; w = view(c, d, o, W, poly, sure, force)
            if w and not blocked(c + o * 2.6): return dict(c=c, d=d, o=o, rank=rank, **w)
    out = []; seen = lambda c, m: any(np.hypot(*(c - q['c'])) < m for q in out)
    near = [e for e in G['ways_in'] if poly.distance(Point(e[:2])) < 3.5 and edge.distance(Point(e[:2])) < 6]
    for x, y, rank in sorted(near, key=lambda e: (-e[2], edge.distance(Point(e[:2])))):
        p = np.array([x, y]); q = min(((float(np.hypot(*(p - a - d * np.clip((p - a) @ d, 0, ln)))), k) for k, (a, d, o, ln) in enumerate(E)))
        if q[0] > 6: continue
        a, d, o, ln = E[q[1]]; s = float(np.clip((p - a) @ d, W / 2 + .31, max(ln - W / 2 - .31, W / 2 + .31))); w = at((E[q[1]], s), 30 + 25 * rank, rank > 1)
        if w and not seen(w['c'], 6): out.append(w)
    def facing(rank):
        """The middle of the side that looks at the nearest street, or failing that the least bad place."""
        m = poly.centroid; j = G['street'].nearest(m) if G['street'] else None; t = np.array([0., -1.])
        if j is not None: s = G['streets'][j]; p = s.interpolate(s.project(m)); t = np.array([p.x - m.x, p.y - m.y]); t /= max(np.hypot(*t), 1e-6)
        Q = sorted(E, key=lambda q: -(3 * float(q[2] @ t) + .12 * min(q[3], 9) + .06 * float((q[0] + q[1] * q[3] / 2 - (m.x, m.y)) @ t)))
        for sure, force, least in ((False, False, .3), (True, False, 0), (True, True, -.8), (True, True, -2)):
            for q in Q:
                w = at((q, q[3] / 2), rank, sure, force=force) if q[2] @ t > least else None
                if w: return w
    if small:                                                           # houses look at the street
        w = facing(40)
        if w and not seen(w['c'], 5): out.append(w)
        return sorted(out, key=lambda q: -q['rank'])
    for q in E:                                                         # paving that touches a wall
        a, d, o, ln = q; s = np.arange(.5, ln, .5); P = a + d * s[:, None]; k = np.stack([kind(*(P + o * v).T) for v in (.9, 1.6, 2.4)]); w = np.isin(k, WALK).all(0); a_ = np.isin(k, DRIVE).all(0)
        for m, rank in ((w, 20), (a_, 4)):
            i = 0
            while i < len(m):
                e = i
                while e + 1 < len(m) and m[e + 1] == m[i]: e += 1
                if m[i] and (e - i + 1) * .5 >= 2:
                    c = at((q, (s[i] + s[e]) / 2), rank); more = 0
                    if c: P2 = c['c'] + o * np.linspace(1, 9, 9)[:, None]; more = 12 * float(np.isin(kind(*P2.T), WALK).mean()) + .25 * min(ln, 30)
                    if c and not seen(c['c'], 9): out.append({**c, 'rank': rank + (more if rank > 10 else 0)})
                i = e + 1
        t = np.array([np.nan if v is None else v for v in paving(P, o, 9)]); m = np.abs(s - ln / 2)            # a walk that ends in front of a bed along the wall
        for j in np.argsort(np.where(np.isnan(t), 1e3, t + .06 * m))[:1]:
            c = at((q, s[j]), 0) if t[j] < 9 and ln > 6 else None
            if c and not seen(c['c'], 12): out.append({**c, 'rank': 22 - t[j] + .2 * min(ln, 40)})
    if not any(q['rank'] >= 20 for q in out): w = facing(20); out += [w] if w else []
    return sorted(out, key=lambda q: -q['rank'])


# ---------------------------------------------------------------------------------------------------- geometry
class Frame:
    """Boxes and boards in the axes of a wall: u along it, v outward, h up from z. Faces: f front, t top, b bottom, l left, r right."""
    def __init__(self, D, c, d, o, z, tint=128, seed=0): self.D, self.c, self.d, self.o, self.z, self.tint, self.seed = D, c, d, o, z, tint, seed
    def quad(self, q, n, uv, mat, seed=None, fac=(0, 0, 0, 0), ao=255):
        c, d, o = self.c, self.d, self.o; N = d * n[0] + o * n[1]; self.D.poly([(c[0] + d[0] * u + o[0] * v, self.z + h, -(c[1] + d[1] * u + o[1] * v)) for u, v, h in q], (N[0], n[2], -N[1]), uv, mat, self.tint, self.seed if seed is None else seed, ao, fac)
    def box(self, u0, u1, v0, v1, h0, h1, mat, faces='ftblr', seed=None, dh=0., ao=255):
        """dh: the front edge lies this much higher than the back edge (ramps, hand rails)."""
        H0, H1 = h0 + dh, h1 + dh; t = dh / max(v1 - v0, 1e-6); s = math.hypot(1, t)
        for f, q, n in (('f', [(u0, v1, H0), (u1, v1, H0), (u1, v1, H1), (u0, v1, H1)], (0, 1, 0)), ('t', [(u0, v1, H1), (u1, v1, H1), (u1, v0, h1), (u0, v0, h1)], (0, -t / s, 1 / s)), ('b', [(u0, v0, h0), (u1, v0, h0), (u1, v1, H0), (u0, v1, H0)], (0, t / s, -1 / s)),
                        ('l', [(u0, v0, h0), (u0, v1, H0), (u0, v1, H1), (u0, v0, h1)], (-1, 0, 0)), ('r', [(u1, v1, H0), (u1, v0, h0), (u1, v0, h1), (u1, v1, H1)], (1, 0, 0))):
            if f in faces: self.quad(q, n, None, mat, seed, ao=ao)


def nearest_paving(p, o, poly, kinds):
    """The nearest paving in front of a door, which one can reach in a straight line past the building; a point, or None within 22 m."""
    s = np.arange(-22, 22.1, .5); X, Y = np.meshgrid(p[0] + s, p[1] + s); k = np.isin(kind(X, Y), kinds); k[:, 1:] &= k[:, :-1]; k[1:] &= k[:-1]; q = np.c_[X[k], Y[k]]; d = q - p; r = np.hypot(*d.T); f = (d @ o > .15 * r) & (r < 22) & (r > .4); q, r = q[f], r[f]
    for i in np.argsort(r)[:400:8]:
        if poly is None or not LineString([p + o * .1, q[i]]).buffer(.7).intersects(poly): return q[i]


def way_down(F, half, w, poly, mat, rail):
    """A level landing in front of a door (F.z = its top), steps with hand rails where the ground lies lower, then a walk that comes down at 1:12 and leads to the nearest paving. All of it ends flush with the ground."""
    g = lambda v, u=0.: float(height(*(F.c + F.o * v + F.d * u))); foot = lambda v: min(g(v, -half), g(v), g(v, half)); top = F.z; deep = 1.5 if half < 1 else 1.6; low = min(foot(.3), foot(deep)) - top - .35
    F.box(-half, half, 0, deep, low, 0, mat, 'ftlr'); gap = top - g(deep + .3); end = deep; z = 0.
    if gap > .13:
        n = max(1, math.ceil(gap / .165 - .15))
        for _ in range(4): gap = top - g(deep + n * .32 + .1); n = min(max(1, math.ceil(gap / .165 - .1)), 14)
        h = gap / n; end = deep + (n - 1) * .32; z = -gap
        for i in range(1, n): F.box(-half, half, deep + (i - 1) * .32, deep + i * .32, min(-gap - .3, -h * i - .2), -h * i, mat, 'ftlr')
        if n >= (4 if half > 1 else 5):
            for u in (-half + .07, half - .07):
                F.box(u - .02, u + .02, .5, deep, .88, .92, rail, 'tlr'); F.box(u - .02, u + .02, deep, end, .88, .92, rail, 'tlr', dh=-h * (n - 1))
                for v, y in ((deep - .04, 0), (end - .04, -h * (n - 1))): F.box(u - .018, u + .018, v - .018, v + .018, y - .1, y + .9, rail, 'flr')
    P = [F.c + F.o * (end + .02)]; straight = paving(P[0], F.o, 9, w)[0]; b = min(half, .9 if half > 1 else .6)                                           # the walk: on ahead, or round a bend
    if straight is not None: P.append(P[0] + F.o * (straight + .3))
    else:
        bend = P[0] + F.o * 1.1; q = nearest_paving(bend, F.o, poly, w); P += [bend] + ([q + (q - bend) / max(np.hypot(*(q - bend)), .1) * .3] if q is not None else [])
    L_, R_, T_ = [], [], []; run = 0.
    for i, (p, q) in enumerate(zip(P, P[1:])):
        l = float(np.hypot(*(q - p))); e = (q - p) / max(l, 1e-6); m = max(1, round(l / 1.3)); before = (p - P[i - 1]) / np.hypot(*(p - P[i - 1])) if i else e; after = (P[i + 2] - q) / np.hypot(*(P[i + 2] - q)) if i + 2 < len(P) else e
        for t in np.linspace(0, 1, m + 1)[0 if i == 0 else 1:]:
            a = e + (before if t == 0 else after if t == 1 else e); a /= np.hypot(*a); c = p + e * l * t; o = np.array([a[1], -a[0]]) * b / max(a @ e, .5); last = i == len(P) - 2 and t == 1
            for S, k in ((L_, -1), (R_, 1)): x = c + o * k; y = float(height(*x)); S.append((*x, max(y + (.004 if last else .03), F.z + z - (run + l * t) / 12 - .004)))
            T_.append(run + l * t)
        run += l
    for i in range(len(T_) - 1):
        a, c, d, e = L_[i], R_[i], R_[i + 1], L_[i + 1]; N = np.cross(np.subtract(c, a), np.subtract(e, a)); N /= max(np.linalg.norm(N), 1e-9); N *= 1 if N[2] > 0 else -1
        F.D.poly([(x[0], x[2], -x[1]) for x in (a, c, d, e)], (N[0], N[2], -N[1]), None, mat, 128, F.seed)
    return end


def door(D, w, spec, ID, seed, poly=None):
    """One entrance at w = {c, d, o, z: threshold}. Returns the entry for doors.json."""
    k = spec['kind']; tint, trim = spec.get('tint', 128), ID[spec['trim']]; F = Frame(D, w['c'], w['d'], w['o'], w['z'], 128, seed & 15); H, half = spec['h'], spec['w'] / 2; dark = ID['bronze_dark']; u0 = 64 * (3 + (zlib.crc32(np.float32(w['c']).tobytes()) & 63)); glass = lambda a, b, y1, v=.045: F.quad([(a, v, 0), (b, v, 0), (b, v, y1), (a, v, y1)], (0, 1, 0), [(u0, 0), (u0 + b - a, 0), (u0 + b - a, y1), (u0, y1)], dark, 10 << 4 | seed & 15, (min(int((b - a) * 32), 255), min(int((y1 + .3) * 32), 255), 4 | 1 << 4, 1))
    if k == 'double':                                                   # glazed pair with transom in a stone frame
        p = .3; e = half + p; F.box(-e, -half, 0, .15, -.45, H, trim, 'flr'); F.box(half, e, 0, .15, -.45, H, trim, 'flr'); F.box(-e - .04, -half + .02, 0, .18, -.45, .4, trim, 'ftlr'); F.box(half - .02, e + .04, 0, .18, -.45, .4, trim, 'ftlr')
        F.box(-e, e, 0, .17, H, H + .36, trim, 'fblr'); F.box(-e - .12, e + .12, 0, .3, H + .36, H + .47, trim, 'ftblr'); glass(-half, half, H); lamps = [-e - .3, e + .3] if spec['lamps'] else []; y = 2.05
        for a, b, h0, h1, v in ((-half, -half + .07, 0, H, .085), (half - .07, half, 0, H, .085), (-.055, .055, 0, 2.2, .085), (-half, half, 2.2, 2.29, .09), (-half, half, H - .07, H, .085), (-half, half, 0, .2, .075)): F.box(a, b, 0, v, h0, h1, dark, 'f' + ('lr' if b - a < .2 else 'tb'))
        for u in (-.12, .12): F.box(u - .015, u + .015, .1, .135, .95, 1.35, ID['aluminium'], 'flr')
        if spec.get('canopy'): F.box(-e - .5, e + .5, 0, 1.9, H + .5, H + .66, ID['metal_panel_dark'], 'ftblr'); F.box(-half, half, .5, .62, H + .47, H + .5, ID['lamp_glow'], 'b')
    elif k == 'house':                                                  # panelled door under a small roof on two posts
        F.box(-half - .13, -half, 0, .09, -.3, H, trim, 'flr'); F.box(half, half + .13, 0, .09, -.3, H, trim, 'flr'); F.box(-half - .18, half + .18, 0, .11, H, H + .17, trim, 'ftblr')
        F.quad([(-half, .04, 0), (half, .04, 0), (half, .04, H), (-half, .04, H)], (0, 1, 0), None, ID[spec['leaf']]); lamps = [half + .32]; y = 1.7
        if spec.get('porch'): F.box(-1.15, 1.15, 0, 1.3, H + .32, H + .5, trim, 'ftblr'); F.box(-1.25, 1.25, 0, 1.4, H + .5, H + .56, ID['roof_shingle_grey'], 'ftlr'); [F.box(u - .06, u + .06, 1.1, 1.22, 0, H + .32, trim, 'flr') for u in (-1.02, 1.02)]
    elif k == 'cars':                                                   # way into a parking deck
        F.box(-half, half, 0, .06, -.3, H, ID['shadow_void'], 'f'); F.box(-half - .35, -half, 0, .2, -.4, H + .5, trim, 'flr'); F.box(half, half + .35, 0, .2, -.4, H + .5, trim, 'flr'); F.box(-half - .35, half + .35, 0, .24, H, H + .5, ID['sign_dark'], 'fblr'); return None
    elif k == 'garage':
        F.box(-half - .1, -half, 0, .06, -.2, H + .1, trim, 'flr'); F.box(half, half + .1, 0, .06, -.2, H + .1, trim, 'flr'); F.box(-half, half, 0, .06, H, H + .1, trim, 'fb'); F.box(-half, half, 0, .03, -.2, H, ID[spec['leaf']], 'f'); lamps = []; y = 0
    else:                                                               # service door: sheet steel, one lamp above
        F.box(-half - .07, -half, 0, .06, -.2, H, trim, 'flr'); F.box(half, half + .07, 0, .06, -.2, H, trim, 'flr'); F.box(-half - .07, half + .07, 0, .06, H, H + .07, trim, 'fb'); F.box(-half, half, 0, .035, 0, H, ID['paint_grey'], 'f'); lamps = [0]; y = H + .22
    for u in lamps: F.box(u - .09, u + .09, .05, .23, y, y + .3, ID['lamp_glow'], 'flrb', 0); F.box(u - .12, u + .12, 0, .26, y + .3, y + .36, dark, 'ftlrb'); F.box(u - .03, u + .03, 0, .12, y - .06, y, dark, 'fblr')
    F.z -= .015; way_down(F, spec['landing'] / 2, w['paths'], poly, ID[spec['floor']], dark); c = w['c'] + w['o'] * .15
    return dict(x=round(float(c[0]), 2), y=round(w['z'], 2), z=round(-float(c[1]), 2), heading=round(math.degrees(math.atan2(w['o'][0], w['o'][1])) % 360, 1), w=round(2 * half, 2), kind=k if k in ('service', 'garage') else 'main' if w.get('main') else 'door')


def plinth(D, a, d, ln, cells, ends, mat, tint, seed, last=None, out=.05):
    """Base course along one wall. cells: [(s0, s1, lowest ground, highest ground, upper limit, free of doors)]; its top is level and steps down between bays. ends: metres that it reaches
    past the corners. last: (point, level) of the wall before, so that the top runs on round the corner. Returns the same for the next wall."""
    lat = D.lat; T = []; k = None
    if last is not None and np.hypot(*(last[0] - a)) < .3: k = last[1]
    for s0, s1, lo, hi, top, _ in cells:
        ok = lambda q: lat - .4 * q > hi + .33 and lat - .4 * q < min(max(lo + 1.05, hi + .75), top)
        if k is None or not ok(k): c = round((lat - min((lo + hi) / 2 + .62, top - .05)) / .4); k = next((c + q for q in (0, 1, -1, 2, -2) if ok(c + q)), None)
        T.append(None if k is None else lat - .4 * k)
    T = [min(hi + .4, max(top, hi + .1)) if t is None else t for t, (_, _, lo, hi, top, _) in zip(T, cells)]; o = np.array([d[1], -d[0]]); F = Frame(D, a, d, o, 0., tint, seed); i = 0; n = len(cells); P = []
    while i < n:
        e = i
        while e + 1 < n and abs(T[e + 1] - T[i]) < 1e-6 and cells[e + 1][5] and cells[i][5]: e += 1
        if cells[i][5]: P.append((i, e))
        i = e + 1
    for i, e in P:
        s0, s1 = cells[i][0] - (ends[0] if i == 0 else 0), cells[e][1] + (ends[1] if e == n - 1 else 0); z0 = min(c[2] for c in cells[i:e + 1]) - .4; left = i > 0 and (not cells[i - 1][5] or T[i - 1] < T[i]); right = e < n - 1 and (not cells[e + 1][5] or T[e + 1] < T[i])
        F.box(s0, s1, 0, out, z0, T[i], mat, 'ft' + ('l' if left else '') + ('r' if right else ''))
    return (a + d * ln, k) if k is not None else None
