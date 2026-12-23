"""What the placement rules need to know about the campus: outlines of walks, streets and buildings as distance fields, walk and street lines, trees, heights.

Coordinates are campus metres (x east, y north); headings in degrees, 0 = north, 90 = east. Inputs: OpenStreetMap (tools/geo/osm.py), the ground agent's outlines
(.cache/ground/final.pkl, ways_smooth.pkl), trees.bin.gz, the lidar terrain and the registered aerial photo."""
import copy, glob, gzip, json, math, os, pickle, sys, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [os.path.join(ROOT, "tools", "geo"), os.path.dirname(os.path.abspath(__file__))]
import numpy as np, cv2, shapely
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
import osm
sys.path.append(os.path.join(ROOT, "tools", "ground")); import cut                 # the ground with its steps
from heights_small import EDGES, TOP, group, lattice
X0, Y0, X1, Y1 = -620.0, -480.0, 820.0, 960.0; RES = .25; N = 5760


def head(dx, dy): """Compass heading of a direction."""; return math.degrees(math.atan2(dx, dy)) % 360
def vec(h): a = math.radians(h); return np.array([math.sin(a), math.cos(a)])


class Field:
    """Signed distance in metres to a set of shapes: negative inside."""
    def __init__(s, shapes, name="", border=False):
        k = os.path.join(ROOT, ".cache", "props", f"sdf_{name}.npy"); g = unary_union(shapes) if isinstance(shapes, list) else shapes; h = hash(g.wkb) & 0xffffffff; meta = k + ".txt"
        if name and os.path.exists(k) and os.path.exists(meta) and open(meta).read() == str(len(g.wkb)) + f"{g.area:.3f}": s.d = np.load(k, mmap_mode="r"); return
        m = rasterize([(p, 1) for p in getattr(g, "geoms", [g]) if not p.is_empty], (N * 2, N * 2), transform=from_origin(X0, Y1, RES / 2, RES / 2), dtype=np.uint8); m = cv2.resize(m.astype(np.float32), (N, N), interpolation=cv2.INTER_AREA)
        i = (m >= .5).astype(np.uint8); o = cv2.distanceTransform(1 - i, cv2.DIST_L2, cv2.DIST_MASK_PRECISE); n = cv2.distanceTransform(i, cv2.DIST_L2, cv2.DIST_MASK_PRECISE); s.d = ((o - n) * RES - np.where(i, -.5, .5) * RES).astype(np.float32)
        if name: np.save(k, s.d); open(meta, "w").write(str(len(g.wkb)) + f"{g.area:.3f}"); s.d = np.load(k, mmap_mode="r")
    def __call__(s, x, y=None):
        if y is None: p = np.asarray(x, float); x, y = p[..., 0], p[..., 1]
        u = np.clip((np.asarray(x, float) - X0) / RES - .5, 0, N - 1.001); v = np.clip((Y1 - np.asarray(y, float)) / RES - .5, 0, N - 1.001); c, r = u.astype(int), v.astype(int); f, g = u - c, v - r; d = s.d
        z = d[r, c] * (1 - f) * (1 - g) + d[r, c + 1] * f * (1 - g) + d[r + 1, c] * (1 - f) * g + d[r + 1, c + 1] * f * g; return float(z) if np.ndim(z) == 0 else z
    def out(s, p, e=.6):
        """Unit vector away from the shape at p."""
        g = np.array([s(p[0] + e, p[1]) - s(p[0] - e, p[1]), s(p[0], p[1] + e) - s(p[0], p[1] - e)]); n = np.hypot(*g); return g / n if n > 1e-6 else np.array([0., 1.])


def published():
    """The areas of the ground (final.pkl of tools/ground) that belong to the heights in public/assets. While the next ground is being built, final.pkl is ahead of the game: so a copy of the right one is kept
    as soon as it was read once, and before that the newest one that is not younger than the heights is taken."""
    t = os.path.getmtime(os.path.join(ROOT, "public", "assets", "ground", "height_core.bin.gz")); own = os.path.join(ROOT, ".cache", "props", f"ground_{int(t)}.pkl")
    if os.path.exists(own): print("  areas of the ground: kept", os.path.basename(own)); return pickle.load(open(own, "rb"))
    F = sorted((os.path.getmtime(f), f) for f in glob.glob(os.path.join(ROOT, ".cache", "ground", "final*.pkl"))); f = ([f for m, f in F if m <= t + 60] or [F[-1][1]])[-1]; print("  areas of the ground:", os.path.basename(f)); r = pickle.load(open(f, "rb"))
    if os.path.basename(f) == "final.pkl":
        for o in glob.glob(os.path.join(ROOT, ".cache", "props", "ground_*.pkl")): os.remove(o)
        shutil.copyfile(f, own)
    return r


class Campus:
    def __init__(s):
        s.osm = osm.load(); f = published(); P = f["patch"]; s.patch = P; s.W = [r for r in pickle.load(open(os.path.join(ROOT, ".cache", "ground", "ways_smooth.pkl"), "rb")) if not r["hidden"] and len(r["line"]) > 1]
        s.walk = Field([P["concrete"], P["brick"], P["stone"]], "walk"); s.road = Field(f["road"], "road"); s.roads = f["road"]; s.bld = Field(f["buildings"], "bld"); s.bed = Field(P["bed"], "bed"); s.brick = Field(P["brick"], "brick"); s.sport = Field([P["track"], P["court"], P["water"], P["gravel"], P["sand"]], "sport")
        w = json.load(open(os.path.join(ROOT, "public", "assets", "world", "world.json"))); n = w["trees"]["count"]; b = gzip.open(os.path.join(ROOT, "public", "assets", w["trees"]["file"])).read(); a = np.frombuffer(b, np.float32, 5 * n).reshape(5, n); k = (a[0] > X0 - 20) & (a[0] < X1 + 20) & (-a[1] > Y0 - 20) & (-a[1] < Y1 + 20); s.trees = np.c_[a[0], -a[1], a[3], a[4]][k]; s.tree = cKDTree(s.trees[:, :2])
        c = w["terrain"]["core"]; g = np.frombuffer(gzip.open(os.path.join(ROOT, "public", "assets", c["file"])).read(), np.uint8); q = c["cols"] * c["rows"]; z = g[:q].astype(np.int32) | (g[q:].astype(np.int32) << 8); d = ((z >> 1) ^ -(z & 1)).reshape(c["rows"], c["cols"]); s.z = c["offset"] + (np.cumsum(np.cumsum(d, 1), 0) & 65535) * c["scale"]
        s.ground = cut.Ground(); s.surface = np.frombuffer(gzip.open(os.path.join(ROOT, "public", "assets", "world", "surface.bin.gz")).read(), np.uint8).reshape(2880, 2880); s.buildings = f["buildings"]
        s.campus = unary_union([p for i, t, p in osm.polygons(s.osm, lambda t: t.get("amenity") == "university" and "Emory" in t.get("name", "Emory"))] + [Polygon([(-420, -330), (330, -330), (330, 480), (-420, 480)])]); shapely.prepare(s.campus)
    # ---- questions
    def height(s, x, y): """World Y of the ground as it is drawn, with the upright faces of steps and walls."""; z = s.ground.height(np.clip(x, X0, X1 - .001), np.clip(y, Y0 + .001, Y1)); return float(z) if np.ndim(z) == 0 else z
    def plain(s, x, y):
        """The height grid without those faces: what `HeightGrid.height` of the game answers before the steps are there. The game adds `up` of places.bin.gz to it."""
        u = np.clip(np.asarray(x, float) - X0, 0, 1439.9999); v = np.clip(Y1 - np.asarray(y, float), 0, 1439.9999); c, r = u.astype(int), v.astype(int); f, g = u - c, v - r; z = s.z; a, b, d, e = z[r, c], z[r, c + 1], z[r + 1, c], z[r + 1, c + 1]; return np.where(f >= g, a + (b - a) * f + (e - b) * g, a + (d - a) * g + (e - d) * f)
    def drawn(s):
        """The same campus with the heights that the game draws: ground/heights.bin.gz (tools/ground/heights_small.py) leaves the exact file by up to 1 cm on paving, 2 cm on lawn, 4 cm in woods and 20 cm inside buildings.
        For everything that is laid on the ground or that hangs on a height above it; without that file nothing changes."""
        T = json.load(open(os.path.join(ROOT, "public", "assets", "world", "world.json")))["terrain"]; i = T["core"]
        if "small" not in T: return s
        step = T["small"]["steps"][0]; b = gzip.open(os.path.join(ROOT, "public", "assets", T["small"]["file"])).read()[4:]; head = np.frombuffer(b, "<u4", 90).reshape(30, 3).astype(int); R = np.zeros((i["rows"], i["cols"]), np.int64); n, m = R[::TOP, ::TOP].shape; at = 360 + 2 * n * m; R[::TOP, ::TOP] = np.frombuffer(b, "<u2", n * m, 360).reshape(n, m); Q = []; used = [0] * 30
        for bits, size, over in head:                                                      # numbers of 8, 4, 2 or 1 bits; the highest means: more in the list behind
            v = np.frombuffer(b, np.uint8, size, at); at += size; t = (1 << bits) - 1; v = ((v[:, None] >> (np.arange(8 // bits) * bits)) & t).ravel().astype(np.int64); x = np.frombuffer(b, np.uint8, over, at).astype(np.int64); at += over; k = np.flatnonzero(x == 255); x[k] += np.frombuffer(b, "<u2", len(k), at); at += 2 * len(k); v[np.flatnonzero(v == t)[:over]] += x; Q.append(v)
        h = TOP // 2
        while h:
            for ph in (0, 1):
                r, c, p, act = lattice(R, h, ph); k = np.digitize(act.ravel(), np.array(EDGES) * step // 8); z = np.zeros(k.size, np.int64)
                for j in range(6): g = group(h, ph) * 6 + j; w = k == j; q = int(w.sum()); z[w] = Q[g][used[g]:used[g] + q]; used[g] += q
                R[np.ix_(r, c)] = p + np.where(z & 1, -(z + 1) // 2, z // 2).reshape(len(r), len(c)) * step
            h //= 2
        o = copy.copy(s); o.z = i["offset"] + i["scale"] * R; o.ground = copy.copy(s.ground); o.ground.H = o.z.astype(s.ground.H.dtype); return o
    def cls(s, x, y): return int(s.surface[int(np.clip((Y1 - y) * 2, 0, 2879)), int(np.clip((x - X0) * 2, 0, 2879))])
    def trunk(s, x, y): """Distance to the nearest trunk."""; return float(s.tree.query((x, y))[0])
    def inside(s, x, y, m=0): return X0 + m < x < X1 - m and Y0 + m < y < Y1 - m
    def edge(s, f, p, d, gap, reach=9., start=0.):
        """First point from p in direction d where the field f reaches `gap` (metres beyond the edge)."""
        t = np.arange(start, reach, .1); q = np.asarray(p) + t[:, None] * np.asarray(d); v = f(q); k = np.nonzero(v >= gap)[0]
        if not len(k): return None
        i = k[0]; u = t[i] if i == 0 else t[i - 1] + .1 * (gap - v[i - 1]) / max(v[i] - v[i - 1], 1e-6); return np.asarray(p) + u * np.asarray(d)
    def ways(s, test): """Smoothed centre lines of ways: (line, width, tags, id)."""; return [(r["line"], float(np.median(r["wid"])) if len(r["wid"]) else r["width"], r["tags"], r["way"]) for r in s.W if test(r)]
    def node(s, key, val): return [(tuple(s.osm["xy"][s.osm["ids"][i]]), t) for i, t in s.osm["ntags"].items() if t.get(key) == val and s.inside(*s.osm["xy"][s.osm["ids"][i]])]
    def poly(s, test): return [(i, t, p) for i, t, p in osm.polygons(s.osm, test) if s.inside(*p.centroid.coords[0], -40)]
    def line(s, i): return np.array(osm.coords(s.osm, s.osm["ways"][i][0]))


def along(line, step, first=None, last=0.):
    """Points every `step` metres along a line with their directions: x, y, dx, dy, station."""
    c = np.asarray(line, float)[:, :2]; d = np.hypot(*np.diff(c, axis=0).T); keep = np.r_[True, d > 1e-4]; c = c[keep]; d = np.hypot(*np.diff(c, axis=0).T); s = np.r_[0, np.cumsum(d)]; t = np.arange(step / 2 if first is None else first, s[-1] - last + 1e-6, step)
    if not len(t) or len(c) < 2: return np.zeros((0, 5))
    p = np.c_[np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])]; e = .4; a = np.c_[np.interp(t + e, s, c[:, 0]), np.interp(t + e, s, c[:, 1])] - np.c_[np.interp(t - e, s, c[:, 0]), np.interp(t - e, s, c[:, 1])]; n = np.maximum(np.hypot(*a.T), 1e-9); return np.c_[p, a / n[:, None], t]


def length(line): return float(np.hypot(*np.diff(np.asarray(line, float)[:, :2], axis=0).T).sum())


def strokes(ways, angle=35.):
    """Join way pieces that run on straight through a junction, so that spacing along them is regular. Returns lists (line, width, tags)."""
    from collections import defaultdict
    L = [[np.asarray(l)[:, :2], w, t] for l, w, t, *_ in ways if length(l) > .5]; ends = defaultdict(list); key = lambda p: (round(p[0]), round(p[1]))
    for i, (l, w, t) in enumerate(L): ends[key(l[0])].append((i, 0)); ends[key(l[-1])].append((i, 1))
    nxt = {}; used = set()
    for k, v in ends.items():
        c = []
        for a in range(len(v)):
            for b in range(a):
                (i, e), (j, f) = v[a], v[b]
                if i == j: continue
                u = L[i][0][0] - L[i][0][min(3, len(L[i][0]) - 1)] if e == 0 else L[i][0][-1] - L[i][0][-min(4, len(L[i][0]))]; q = L[j][0][min(3, len(L[j][0]) - 1)] - L[j][0][0] if f == 0 else L[j][0][-min(4, len(L[j][0]))] - L[j][0][-1]
                ang = abs((head(*u) - head(*q) + 180) % 360 - 180)
                if ang < angle: c.append((ang + abs(L[i][1] - L[j][1]) * 4, (i, e), (j, f)))
        for _, a, b in sorted(c):
            if a in nxt or b in nxt: continue
            nxt[a] = b; nxt[b] = a
    out = []
    for i in range(len(L)):
        if i in used: continue
        e = (i, 0); seen = {i}                                                        # walk back to the start of the chain
        while e in nxt and nxt[e][0] not in seen: j, f = nxt[e]; seen.add(j); e = (j, 1 - f)
        i0, side = e; pts = []; w = []; e = (i0, side)
        while True:
            j, f = e; used.add(j); l = L[j][0]; l = l if f == 0 else l[::-1]; pts.append(l if not pts else l[1:]); w.append((length(l), L[j][1])); o = (j, 1 - f)
            if o not in nxt or nxt[o][0] in used: break
            e = nxt[o]
        w = np.array(w); out.append((np.concatenate(pts), float((w[:, 0] * w[:, 1]).sum() / w[:, 0].sum()), L[i0][2]))
    return sorted(out, key=lambda t: -length(t[0]))


def photo():
    """The registered aerial photo: function (x, y) -> RGB 0..255."""
    import rasterio
    d = rasterio.open(os.path.join(ROOT, ".cache", "geo", "naip_reg.tif")); a = d.read([1, 2, 3]); t = d.transform
    def at(x, y): c = np.clip(((np.asarray(x) - t.c) / t.a).astype(int), 0, a.shape[2] - 1); r = np.clip(((np.asarray(y) - t.f) / t.e).astype(int), 0, a.shape[1] - 1); return np.moveaxis(a[:, r, c], 0, -1).astype(float)
    return at
