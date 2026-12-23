"""Roads and footpaths that lead past, under or through a building; used by massing.py.
Rules: an outline that only the lidar knows and that covers a road or more than two metres of a path is no building (trees, a lorry, the deck of a bridge) and goes, unless the ways below it are marked as covered.
Ways marked covered=yes, tunnel=building_passage or layer < 0 lead under the building: its walls open there from the ground to the first floor that leaves enough air. Roofs without walls stand on posts.
"""
import json, os
import numpy as np, shapely, shapely.affinity
from shapely.geometry import LineString, Point, Polygon
import ground as gr_

ROADS = 'motorway trunk primary secondary tertiary residential unclassified service living_street'.split(); ROADS += [r + '_link' for r in ROADS[:5]]
# Ways that lead under a building although the map does not say so, half the width of the opening: Raoul's drive to the deck below the lawn, Lowergate Drive under the east deck, the arch of Goizueta, the walk in the half ring of the Woodruff Residential Center, the stair street of the Student Center.
PASS = {286360477: 3.3, 41169857: 4.4, 276603594: 4.85, 1050851909: 1.6, 1050851911: 1.6, 762657469: 5.5}
# Seen in the aerial photograph of 2025 or in the shape of the returns: canopies (thickness of the roof, height if the lidar missed it) …
OPEN = {'lidar/5603': (.3, None), 'way/1498123481': (.25, None), 'way/1423358841': (1.1, 7.8)}
# … and things that are not there: hedges, trees, a terrace, what stood where the Rollins building and the graduate housing are now, the deck of a footbridge (way 171973384).
GONE = {'lidar/5366', 'lidar/5467', 'lidar/5585', 'lidar/5393', 'lidar/5453', 'lidar/5539', 'lidar/5543', 'lidar/5567', 'lidar/5570'}
if os.path.exists(f'{gr_.ROOT}/tools/buildings/ordinary/own.json'):          # the same from whoever models the ordinary buildings, checked on the aerial photograph too
    with open(f'{gr_.ROOT}/tools/buildings/ordinary/own.json', encoding='utf8') as h_: GONE |= {v['id'] for v in json.load(h_) if 'skip' in v} - {'lidar/5522'}
# Outlines that enclose open ground: only these parts are built. Goizueta: the map follows the eave, the street wall stands 3.3 m behind it.
KEEP = {'way/40859913': [[(217.7, 376.6), (276.6, 377.4), (275.8, 435.2), (246.8, 405.6), (221.3, 380.2)], [(224.4, 392.9), (240.8, 411.4), (235.6, 415.8), (227, 416.2), (214.2, 401.9)]], 'lidar/5309': [[(1034, 1166), (1075, 1166), (1075, 1201), (1034, 1201)]],
        'way/65956875': [[(135.1, -105.7), (100, -190), (300, -190), (300, -58.9), (200, -58.9)]]}
N = {}


def net():
    """Lines of the map: is it a road, does it lead under something, half the width it needs. Opened once per process."""
    if 'L' in N: return N
    f = f'{gr_.ROOT}/.cache/geo/osm.pkl'; L, K = [], []
    if os.path.exists(f):
        with open(f, 'rb') as h: o = gr_.Plain(h).load()
        for i, (nd, t) in o['ways'].items():
            k = t.get('highway'); P = [tuple(o['xy'][o['ids'][n]]) for n in nd if n in o['ids']]
            if k is None or k in ('construction', 'proposed', 'platform', 'corridor', 'elevator') or t.get('indoor') == 'yes' or t.get('tunnel') in ('yes', 'culvert') and i not in PASS or len(P) < 2: continue
            road = k in ROADS; under = i in PASS or t.get('covered') in ('yes', 'arcade', 'colonnade') or t.get('tunnel') == 'building_passage' or str(t.get('layer', '0')).startswith('-'); above = t.get('bridge', 'no') != 'no'
            L.append(LineString(P)); K.append((road, under and not above, above, PASS.get(i) or (1.5 if not road else 2.3 if k == 'service' or t.get('oneway') == 'yes' else 4.4), i))
    with open(f'{gr_.ROOT}/data/geo/buildings.json', encoding='utf8') as h: R = [(b['id'], Polygon(b['footprint'], b['holes']).buffer(0)) for b in json.load(h) if roof(b)]
    with open(f'{gr_.ROOT}/public/assets/world/nav.json', encoding='utf8') as h: w = json.load(h); P = np.array([q[:2] for q in w['nodes']]) * [1, -1]
    C = shapely.line_merge(shapely.unary_union([LineString(P[[a, b_]]) for a, b_, _, k, *_h in w['edges'] if w['kinds'][k] == 'road'])); N.update(L=L, K=K, T=shapely.STRtree(L), roofs=R, cars=shapely.STRtree(list(getattr(C, 'geoms', [C])))); return N


def roof(b): return b['kind'] in ('roof', 'carport') or b['tags'].get('building:part') == 'roof' or b['id'] in OPEN


def shape(b, poly):
    """The outline without the roofs on posts that are drawn by themselves and without open ground; one polygon or several."""
    if b['id'] in KEEP: poly = shapely.unary_union([poly.intersection(Polygon(q)) for q in KEEP[b['id']]])
    if not roof(b):
        for i, q in net()['roofs']:
            if i != b['id'] and q.intersects(poly) and q.area < .5 * poly.area and q.intersection(poly).area > .6 * q.area: poly = poly.difference(q.buffer(.05, join_style='mitre'))
        cars = net()['cars']; c = shapely.unary_union(cars.geometries[cars.query(poly.buffer(2.3))])   # a lane that runs along the wall keeps the width of a car
        if not c.is_empty and c.intersection(poly.buffer(-.4)).length < 1 and c.intersection(poly.buffer(2.1)).length > 6:
            q = poly.difference(c.buffer(2.1, join_style='mitre')).buffer(-.6, join_style='mitre').buffer(.6, join_style='mitre').simplify(.1); poly = q if q.area > .88 * poly.area else poly
    return poly


def settle(b, poly):
    """The outline moved to where the lidar saw the roof. A third of the outlines on the map lie one to three metres off, like the pictures they were drawn from. Returns outline and shift."""
    if b['source'] == 'lidar' or not b['core'] or poly.area < 80 or not b['roof'].get('points') or b['lidarCover'] < .5 or b['id'] in OPEN: return poly, None
    x0, y0, x1, y1 = poly.bounds
    if x0 < -608 or x1 > 808 or y0 < -468 or y1 > 948: return poly, None
    if 'seen' not in N:
        from scipy import ndimage as nd
        z = np.load(f'{gr_.ROOT}/.cache/geo/roof_half.npz')['z'][:2880, :2880]; g = np.load(f'{gr_.ROOT}/.cache/geo/dem_half.npz')['z'][:2880, :2880] - 280; h = np.isfinite(z) & (z - g > 2.2); h = nd.binary_closing(np.pad(h, 4), iterations=2)[4:-4, 4:-4]; N['seen'] = nd.binary_opening(h, iterations=2), nd
    seen, nd = N['seen']; m = 12; c0, c1, r0, r1 = int((x0 + 620) * 2) - m, int((x1 + 620) * 2) + m + 1, int((960 - y1) * 2) - m, int((960 - y0) * 2) + m + 1; X, Y = np.meshgrid(np.arange(c0, c1) / 2 - 619.75, 959.75 - np.arange(r0, r1) / 2); q = shapely.contains_xy(poly, X, Y); h = seen[r0:r1, c0:c1]
    lab, _ = nd.label(h); k = np.unique(lab[q & h]); h = h & np.isin(lab, k[k > 0]); rim = nd.binary_dilation(q, iterations=5) & ~q; n = max(q.sum(), 1); best = None; now = 0.
    for dy in range(-8, 9):
        for dx in range(-8, 9):
            o = np.roll(h, (-dy, -dx), (0, 1)); s = ((q & o).sum() - .5 * (rim & o).sum()) / n              # returns inside the outline count for a place, those up to 2.5 m outside against it
            now = s if dx == dy == 0 else now; best = (s, dx / 2, -dy / 2) if best is None or s > best[0] + 1e-9 else best
    if (q & np.roll(h, (int(best[2] * 2), int(-best[1] * 2)), (0, 1))).sum() / n < .8 or best[0] - now < .035 or np.hypot(best[1], best[2]) < .7 or max(abs(best[1]), abs(best[2])) > 3.9: return poly, None
    return shapely.affinity.translate(poly, best[1], best[2]), [best[1], best[2]]


def over(poly):
    """Metres of roads, of paths and of ways marked as covered inside an outline."""
    n = net(); q = poly.buffer(-.5); s = [0., 0., 0.]
    for j in n['T'].query(poly):
        m = n['L'][j].intersection(q).length; road, under, above, _, _ = n['K'][j]
        if m > .8: s[0 if road else 1] += m; s[2] += m if under else 0
    return s


def nobody(b, poly):
    """Is this outline no building? Only asked for those that the map does not have."""
    if b['id'] in GONE: return True
    if b['source'] != 'lidar' or b['id'] in OPEN or b['id'] in KEEP: return False
    r = b['roof']; road, path, under = over(poly)
    return (road > 1 or path > 2) and under < .4 * (road + path) or b['area'] < 400 and (r.get('p90') or 0) - (r.get('p10') or 0) > 4.2 and (r.get('pitched') or 0) < .4


def corridors(poly):
    """Where ways lead under a building: [(zone, height of the ground on the way, clear height)]; strips of less than two metres beside a way belong to its zone."""
    n = net(); Z = []
    for j in n['T'].query(poly):
        road, under, _, half, i = n['K'][j]; l = n['L'][j]
        if not under or l.intersection(poly.buffer(-.5)).length < 2.5: continue
        l = l.intersection(poly.buffer(2.5)); z = l.buffer(half, cap_style='flat', join_style='mitre').intersection(poly); P = shapely.get_coordinates(shapely.segmentize(l, 1.)); P = P[shapely.contains_xy(poly, *P.T)]
        if z.area > 4 and len(P): Z.append((z, float(gr_.height(*P.T).max()), (4.1 if road else 2.8, half)))
    out = []
    while Z:                                                             # zones that touch are one
        z, g, (c, h) = Z.pop(); k = [q for q in Z if q[0].distance(z) < 2.2]; Z = [q for q in Z if q[0].distance(z) >= 2.2]
        if k: Z.append((shapely.unary_union([z] + [q[0] for q in k]).buffer(1.15, join_style='mitre').buffer(-1.15, join_style='mitre').intersection(poly), max([g] + [q[1] for q in k]), (max([c] + [q[2][0] for q in k]), h))); continue
        rest = poly.difference(z); rest = rest.buffer(-1.1, join_style='mitre').buffer(1.15, join_style='mitre').intersection(rest); z = poly.difference(rest).simplify(.05); z = z.buffer(-.1, join_style='mitre').buffer(.1, join_style='mitre').intersection(poly)
        for q in getattr(z, 'geoms', [z]):
            if q.geom_type == 'Polygon' and q.area > 4: out.append((q, g, c))
    return out


def free(p):
    """Room for a column: no road or path through this place."""
    n = net(); q = Point(p); return all(n['K'][j][2] or n['L'][j].distance(q) > (n['K'][j][3] if n['K'][j][0] else .8) for j in n['T'].query(q.buffer(5)))


def posts(poly, step=5.2, inset=.35):
    """Places for posts along the edge of a roof, none on a road or in the middle of a path."""
    n = net(); q = poly.buffer(-inset, join_style='mitre'); q = max(q.geoms, key=lambda g: g.area) if q.geom_type == 'MultiPolygon' and len(q.geoms) else q; q = q if not q.is_empty and q.area > .3 else poly.buffer(-.05); P = []
    if q.is_empty or q.geom_type != 'Polygon': return P
    keep = [n['L'][j].buffer(n['K'][j][3] + .1 if n['K'][j][0] else .9) for j in n['T'].query(poly.buffer(6)) if not n['K'][j][2]]
    r = shapely.get_coordinates(q.exterior.simplify(.3))[:-1]
    for i in range(len(r)):
        a, b = r[i], r[(i + 1) % len(r)]; m = max(1, round(float(np.hypot(*(b - a))) / step)); P += [a + (b - a) * k / m for k in range(m)]
    out = []
    for p in P:
        if all(np.hypot(*(p - s)) > 2.2 for s in out) and not any(k.contains(Point(p)) for k in keep): out.append(p)
    return out
