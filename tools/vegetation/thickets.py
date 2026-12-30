"""What grows in the thickets of data/geo/thickets.json (tools/geo/thickets.py): shrubs, tall bushes and young trees along the railway, at the edges of the woods and on some slopes.

  .cache/tools/venv/Scripts/python.exe -X utf8 tools/vegetation/thickets.py [--view picture.jpg]      -> tools/vegetation/saplings.json, for the trees of planted.py: run it after a change of thickets.json, edits.json or the ground,
                                                                                                         then woods.py; the shrubs come by themselves at the end of shrubs.py, which calls put()

Places and heights are measured, the kinds are not.  The laser survey of 2018 has returns between .4 and 9 m above the ground that no crown of the trees in the game accounts for: what lies up to 2.5 m high becomes a shrub, what
is taller a bush or a young tree of that height.  Where the survey saw the floor and nothing low on it there is only the floor of the wood; where close crowns let hardly any pulse down to the floor nobody knows, and some of the
places get a shrub (HIDDEN).  The kinds follow what grows wild beside railways and at the edges of woods in Atlanta: evergreen thickets of privet
and cherry laurel (drawn with the leaves of holly and laurel), red cedar, sweetgum, tulip tree, red maple, water oak (as willow oak) and pine.  None of this stands on photographs from near by, it is a guess (docs/KNOWN_GAPS.md)."""
import json, os, pickle, sys, time
import cv2, numpy as np, shapely
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [HERE, os.path.join(ROOT, "tools", "geo"), os.path.join(ROOT, "tools", "ground")]
AREAS = os.path.join(ROOT, "data", "geo", "thickets.json"); OUT = os.path.join(HERE, "saplings.json"); K = 4; N = 1440 * K  # cells of 25 cm, x from -620, y down from 960
HOLLY, LAUREL = 2, 3  # KINDS of shrubs.py
#: metres from the middle of the next track: no leaf nearer than this, no trunk nearer than that (the railway keeps its profile free)
CLEAR, TRUNK = 3.9, 5.2
#: share of the places with a shrub where the survey hardly reached the floor: up to 14 m from a track, where light comes in from the side, and farther away
HIDDEN = (.55, .22)
#: what is taller than 2.9 m: share, species, height up to which one of them may be that small tree, radius of the crown as a share of the height, where the crown starts
KINDS = [(.40, "holly", 6.5, .36, .04), (.10, "cedar", 9, .22, .03), (.16, "sweetgum", 9, .235, .20), (.12, "tulip", 9, .21, .28), (.10, "red_maple", 9, .245, .28), (.08, "willow_oak", 9, .25, .26), (.04, "pine", 9, .22, .14)]


def areas(): return shapely.union_all([shapely.Polygon(a["ring"], a["holes"]).buffer(0) for a in json.load(open(AREAS, encoding="utf8"))["areas"]])
def px(c): return np.round((np.asarray(c)[:, :2] * [1, -1] + [620, 960]) * K * 16 - 8).astype(np.int32)
def paint(geoms, m=None):
    m = np.zeros((N, N), np.uint8) if m is None else m
    for p in shapely.get_parts(np.atleast_1d(np.asarray(geoms, dtype=object))):
        if p.geom_type == "Polygon" and not p.is_empty: cv2.fillPoly(m, [px(r.coords) for r in (p.exterior, *p.interiors)], 1, cv2.LINE_8, 4)
    return m
def look(m, x, y): return m[np.clip(((960 - np.asarray(y)) * K).astype(int), 0, N - 1), np.clip(((np.asarray(x) + 620) * K).astype(int), 0, N - 1)]
def far(m): return cv2.distanceTransform(1 - m, cv2.DIST_L2, 5) / K


def rails():
    """The middle lines of the tracks (tools/ground/rails.py has them a little truer; for a thicket this is enough)."""
    import osm; d = osm.load(); return shapely.union_all([shapely.LineString(osm.coords(d, r)) for r, t in d["ways"].values() if t.get("railway") == "rail" and len(osm.coords(d, r)) > 1])


def returns(W):
    """What the survey has between .4 and 9 m above the ground in the thickets and 2 m round them: x, y, height; and the places x, y where it reached the ground."""
    L = np.load(os.path.join(ROOT, ".cache", "geo", "lidar_core.npz")); X, C = L["xyz"], L["cls"]; k = look(cv2.dilate(paint(W), np.ones((17, 17), np.uint8)), X[:, 0], X[:, 1]) > 0; X, C = X[k].astype(float), C[k]; g = C == 2; d, i = cKDTree(X[g][:, :2]).query(X[:, :2], k=6)
    h = X[:, 2] - X[g][i, 2].mean(1); k = (C >= 3) & (C <= 5) & (d[:, 0] < 4) & (h > .4) & (h < 9); return X[k, 0], X[k, 1], h[k], X[g][:, :2]


def unexplained(x, y, h, T):
    """True where no crown of the trees in the game reaches."""
    C = T["C"]; k = np.flatnonzero(T["model"][:C] != 255); base = np.array([m["base"] for m in T["M"]])[T["model"][:C][k]]; own = T["base"][:C][k] / 255; low = np.where(own > 0, own, base) * T["h"][:C][k]; out = np.ones(len(x), bool); near = cKDTree(np.c_[x, y]).query_ball_point(np.c_[T["x"][:C][k], -T["z"][:C][k]], T["r"][:C][k] * 1.05)
    for j, q in enumerate(near): q = np.asarray(q, int); out[q[h[q] > .85 * low[j]]] = False
    return out


def ground():
    """Metres to what is paved, built on, a bed or below a bridge; metres to the houses alone; metres to the bridges alone."""
    F = pickle.load(open(os.path.join(ROOT, ".cache", "ground", "final.pkl"), "rb")); house = paint([F["buildings"]]); full = paint([*[g for k, g in F["patch"].items() if k != "gravel"], F["road"], F["under"]], house.copy()); return far(full), far(house), far(paint([F["under"]]))


def bushes():
    """Tall bushes and young trees: x, y, species, height, radius, share of the height where the crown starts."""
    from planted import planted; import planted as P
    P.SAPLINGS.clear(); T = planted(); W = areas(); shapely.prepare(W); R = rails(); x, y, h, _ = returns(W); new = unexplained(x, y, h, T); print("returns in the thickets", len(x), "of them outside the crowns of the game", int(new.sum())); k = new & (h > 2.6); x, y, h = x[k], y[k], h[k]; tr = cKDTree(np.c_[x, y]); paved, house, bridge = ground()
    C = T["C"]; k = T["model"][:C] != 255; trunks = cKDTree(np.c_[T["x"][:C][k], -T["z"][:C][k]]); g = np.random.default_rng(1909); many = np.array([len(q) for q in tr.query_ball_point(np.c_[x, y], 1.3)]); out, at = [], []
    for i in np.argsort(-many - g.random(len(x)) * .9):  # the thickest places first
        if many[i] < 4: break
        q = tr.query_ball_point((x[i], y[i]), 1.3); u, v, t = x[q].mean(), y[q].mean(), min(float(np.percentile(h[q], 88)) + .25, 9.0); s = float(np.clip(.46 * t, 1.5, 2.6))
        if any((u - a) ** 2 + (v - b) ** 2 < (.62 * (s + c)) ** 2 for a, b, c in at) or trunks.query((u, v))[0] < 1.5 or not shapely.contains_xy(W, u, v): continue
        ks = [(p, n, r, b) for p, n, top, r, b in KINDS if t <= top]; p = np.array([k[0] for k in ks]); _, n, r, b = ks[g.choice(len(ks), p=p / p.sum())]; r = float(np.clip(r * t * g.uniform(.88, 1.14), .9, 2.3)); d = float(shapely.distance(R, shapely.Point(u, v)))
        if d < max(TRUNK, CLEAR + r) or look(paved, u, v) < (.9 * r + .2 if b < .15 else max(.9, .7 * r)) or look(house, u, v) < r + .6 or look(bridge, u, v) < r + .4: continue  # nothing hangs over a walk, a wall or the deck of a bridge
        at.append((u, v, s)); out.append([round(float(u), 1), round(float(v), 1), n, round(t, 1), round(r, 2), round(b * g.uniform(.8, 1.25), 2)])
    return out, W, (x, y, h)


# ---------------------------------------------------------------- shrubs, for shrubs.py
def shrubs(free, wall):
    """x, y, kind, height, radius, turn.  free(x, y), wall(x, y): metres to things and trunks, metres to houses (the maps of shrubs.py)."""
    from planted import planted; T = planted(); W = areas(); shapely.prepare(W); edge = far(1 - paint(W)); R = rails(); x, y, h, soil = returns(W); new = unexplained(x, y, h, T); k = new & (h < 3.4); x, y, h = x[k], y[k], h[k]; tr = cKDTree(np.c_[x, y]); paved = ground()[0]; g = np.random.default_rng(1910); S = 1.12; x0, y0, x1, y1 = W.bounds; I, J = np.meshgrid(np.arange(x0, x1, S), np.arange(y0, y1, S))
    u, v = (I + g.uniform(-.45, .45, I.shape) * S).ravel(), (J + g.uniform(-.45, .45, I.shape) * S).ravel(); k = shapely.contains_xy(W, u, v); u, v = u[k], v[k]; o = g.permutation(len(u)); u, v = u[o], v[o]; near = tr.query_ball_point(np.c_[u, v], 1.15); lit = np.array([len(q) for q in cKDTree(soil).query_ball_point(np.c_[u, v], 1.5)]); d = shapely.distance(R, shapely.points(u, v)); a, b, c, e = look(edge, u, v), look(paved, u, v), free(u, v), wall(u, v); out, cells = [], {}
    for i, q in enumerate(near):
        if len(q) < 2 and (lit[i] > 3 or g.random() > HIDDEN[d[i] > 14]): continue
        t = float(np.clip(np.percentile(h[q], 80) * g.uniform(.92, 1.10), .7, 2.5)) if len(q) > 1 else g.uniform(.9, 2.1); r = float(np.clip(t * g.uniform(.50, .62), .62, 1.42)); kind = LAUREL if g.random() < (.72 if t > 1.3 else .9) else HOLLY
        if d[i] < CLEAR + r or b[i] < .7 * r + .35 or a[i] < .35 * r or c[i] < .45 * r + .1 or e[i] < r + .35: continue
        m, n = int(u[i] // 3), int(v[i] // 3)
        if any((u[i] - p) ** 2 + (v[i] - w) ** 2 < (.66 * (r + s)) ** 2 for f in (-1, 0, 1) for l in (-1, 0, 1) for p, w, s in cells.get((m + f, n + l), ())): continue
        cells.setdefault((m, n), []).append((u[i], v[i], r)); out.append((u[i], v[i], kind, t, r, g.random()))
    return out, W


def put(path, free, wall):
    """The published file of the shrubs with those of the thickets in place of all that stood there."""
    import hedges; S, ks, ps, Q, kq, pq = hedges.read(path); new, W = shrubs(free, wall); a, b = ~shapely.contains_xy(W, *ps.T), ~shapely.contains_xy(W, *pq.T); s, js = hedges.coded(new, True); hedges.write(path, np.hstack([S[:, a], s]), np.r_[ks[a], js], Q[:, b], kq[b])
    return f"thickets: taken out {int((~a).sum())} shrubs and {int((~b).sum())} clumps, put in {len(new)} shrubs; now {int(a.sum()) + len(new)} shrubs, {os.path.getsize(path) / 1000:.0f} kB"


if __name__ == "__main__":
    t0 = time.time(); B, W, P = bushes(); note = "Tall bushes and young trees of the thickets, made by tools/vegetation/thickets.py: x, z (world), species, height (laser survey of 2018), radius, share of the height where the crown starts; the kinds are a guess"
    with open(OUT, "w", encoding="utf8", newline="\n") as f: f.write('{"note": ' + json.dumps(note) + ',\n"add": [\n' + ",\n".join(json.dumps([x, -y, n, t, r, b]) for x, y, n, t, r, b in B) + "\n]}\n")
    from collections import Counter; q = np.array([b[3] for b in B]); print(len(B), "bushes and young trees", dict(Counter(b[2] for b in B)), "heights", np.percentile(q, [5, 25, 50, 75, 95]).round(1), os.path.getsize(OUT) // 1024, "kB", round(time.time() - t0, 1), "s")
    if "--view" in sys.argv:
        import rasterio
        with rasterio.open(os.path.join(ROOT, ".cache", "geo", "naip_reg.tif")) as r: A = r.read((1, 2, 3))
        im = np.clip((cv2.resize(np.moveaxis(A, 0, 2)[..., ::-1].astype(np.float32), (N // 2, N // 2), interpolation=cv2.INTER_AREA) - 15) * 1.3, 0, 255).astype(np.uint8); f = lambda x, y: (int((x + 620) * K / 2), int((960 - y) * K / 2))
        for p in shapely.get_parts(W): cv2.polylines(im, [(px(r.coords) // 32) for r in (p.exterior, *p.interiors)], True, (0, 0, 255), 1)
        for x, y, n, t, r, b in B: cv2.circle(im, f(x, y), max(2, int(r * K / 2)), (60, 230, 60) if n in ("holly", "cedar", "pine") else (0, 220, 255), 1, cv2.LINE_AA)
        cv2.imwrite(sys.argv[sys.argv.index("--view") + 1], im, [cv2.IMWRITE_JPEG_QUALITY, 90])
