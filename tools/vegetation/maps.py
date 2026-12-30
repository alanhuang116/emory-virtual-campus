"""Maps of the campus in 12.5 cm cells for the tools that plant it: ground heights, painting of outlines, and what is house.  Imported by shrubs.py and assign.py."""
import glob, gzip, json, os, pickle
import cv2, numpy as np, shapely

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); A = os.path.join(ROOT, 'public', 'assets'); X0, Y1, SIZE = -620.0, 960.0, 1440
R = 8; N = SIZE * R  # cells per metre of the maps
gz = lambda p: gzip.open(p).read()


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


world = json.load(open(os.path.join(A, 'world', 'world.json'))); _c = world['terrain']['core']; _raw = np.frombuffer(gz(os.path.join(A, *_c['file'].split('/'))), np.uint8); _q = _c['cols'] * _c['rows']
_z = _raw[:_q].astype(np.int32) | (_raw[_q:2 * _q].astype(np.int32) << 8); GROUND = np.cumsum(np.cumsum(((_z >> 1) ^ -(_z & 1)).reshape(_c['rows'], _c['cols']), 0), 1) * _c['scale'] + _c['offset']


def ground(x, y):
    u, v = np.clip(np.asarray(x, float) - X0, 0, 1439.999), np.clip(Y1 - np.asarray(y, float), 0, 1439.999); i, j = u.astype(int), v.astype(int); f, g = u - i, v - j; G = GROUND
    return (G[j, i] * (1 - f) + G[j, i + 1] * f) * (1 - g) + (G[j + 1, i] * (1 - f) + G[j + 1, i + 1] * f) * g


def section(img, t, e, at):
    """Draw the cut through triangles t (heights e of their corners above the ground) at the height `at`."""
    h = e - at; k = (h.max(1) > 0) & (h.min(1) <= 0); t, h = t[k][:, :, [0, 2]], h[k]; j = [1, 2, 0]; w = h / np.where(np.abs(h - h[:, j]) < 1e-9, 1, h - h[:, j]); q = t + (t[:, j] - t) * w[:, :, None]; on = (h > 0) != (h[:, j] > 0)
    a = np.argmax(on, 1); b = 2 - np.argmax(on[:, ::-1], 1); r = np.arange(len(q)); s = np.stack([q[r, a], q[r, b]], 1); s = np.stack(px(s[:, :, 0], -s[:, :, 1]), 2); s = s[np.isfinite(s).all((1, 2)) & (np.abs(s - N / 2) < N * .75).all((1, 2))]
    if len(s): cv2.polylines(img, list(np.round(s * 16 - 8).astype(np.int32)), False, 1, 1, cv2.LINE_8, 4)


def models():
    """The buildings that were modelled: name, corners of the triangles, their heights above the ground, normals and materials, twice the areas, and corners and heights of the coarsest level."""
    h = os.path.join(ROOT, '.cache', 'buildings', 'hold.txt'); hold = set(open(h, encoding='utf8').read().split()) if os.path.exists(h) else set()     # models that wait: their stand-ins are drawn
    for p in sorted(glob.glob(os.path.join(ROOT, '.cache', 'buildings', '*.npz'))):
        if os.path.basename(p).startswith('_') or '.tmp' in p or os.path.basename(p)[:-4] in hold: continue
        Z = np.load(p, allow_pickle=True); ix = Z['idx0']; t = Z['pos0'].astype(float)[ix]; e = t[:, :, 1] - ground(t[:, :, 0], -t[:, :, 2]); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); s = np.linalg.norm(n, axis=1); q = Z['pos2'].astype(float)[Z['idx2']]
        yield os.path.basename(p)[:-4], t, e, n / np.maximum(s, 1e-9)[:, None], Z['em0'][ix[:, 0], 0], s, q, q[:, :, 1] - ground(q[:, :, 0], -q[:, :, 2])


def houses(D, visit=None, debug=None):
    """1 = house. D = the ground layout (.cache/ground/final.pkl). A footprint often covers a court, a terrace or a planter as well, and some models stand a little beside it: what counts is what
    the walls of the model enclose 35 and 70 cm above the ground, seen from outside, if there is a roof over it, and what lies more than 1.2 m below its roof (parking decks are open). Buildings without a model of their own fill their footprints."""
    bld = paint(np.zeros((N, N), np.uint8), list(shapely.get_parts(D['buildings']))); own = {i for m in json.load(open(os.path.join(ROOT, '.cache', 'buildings', 'index.json'), encoding='utf8')) for i in m['osm']}; cuts, roof = np.zeros((N, N), np.uint8), np.zeros((N, N), np.uint8); names = set()
    for name, t, e, n, m, s, q, h in models():
        names.add(name.rsplit('-', 1)[-1])
        for at in (.35, .70): section(cuts, t, e, at)
        k = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); k = (np.abs(k[:, 1]) > .5 * np.linalg.norm(k, axis=1)) & (np.abs(k[:, 1]) > .04) & (h.min(1) > 2.2)
        for c in np.round(np.stack(px(q[k][:, :, 0], -q[k][:, :, 2]), 2) * 16 - 8).astype(np.int32): cv2.fillConvexPoly(roof, c, 1, cv2.LINE_8, 4)
        if visit: visit(name, t, e, n, m, s)
    F = [(b['id'], shapely.Polygon(b['footprint'], b.get('holes') or None).buffer(0)) for b in json.load(open(os.path.join(ROOT, 'data', 'geo', 'buildings.json'), encoding='utf8')) if len(b['footprint']) > 2]
    zone = paint(np.zeros((N, N), np.uint8), [shapely.Polygon(q.exterior).buffer(2.5) for i, g in F if i in own or i.split('/')[-1] in names for q in shapely.get_parts(g)]); solid = (paint(np.zeros((N, N), np.uint8), [g for i, g in F if i not in own and i.split('/')[-1] not in names]) > 0) & (zone == 0)
    shut = np.maximum(cuts, cv2.morphologyEx(solid.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))); wall = far(1 - np.maximum(bld, zone)); _, lab = cv2.connectedComponents(1 - shut, connectivity=4, ltype=cv2.CV_32S); reach = np.zeros(lab.max() + 1, bool); reach[np.unique(lab[(wall > 2.5) & (shut == 0)])] = True
    over = np.bincount(lab.ravel(), (roof > 0).ravel(), len(reach)) / np.maximum(np.bincount(lab.ravel(), minlength=len(reach)), 1); reach |= over < .4  # a court is enclosed as well, but has no roof
    if debug: debug(lab, reach, over)
    shut_in = ~reach[lab] & (shut == 0) & (wall < 9); return (solid | (cv2.dilate(shut_in.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) | (far(roof) > 1.2)).astype(np.uint8)
