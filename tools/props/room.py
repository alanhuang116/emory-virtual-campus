"""Room for people: what a thing covers on the ground, the lines people walk on, steps and walls.  place.py keeps things out of the way with it, check.py proves it.

Footprints are the hulls of the models between 5 cm and 1.9 m above the ground.  Lines: every way of public/assets/world/nav.json that people take (`foot` = footway, sidewalk, crossing, steps, plaza;
`lane` = path and road), the space in front of every door (`foot`), and the upright faces that the ground agent has cut into the ground for steps and retaining walls (`step`)."""
import glob, gzip, json, os, pickle, struct, sys
import numpy as np, shapely
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ground"))
import dooley
from scipy.spatial import cKDTree
from shapely.geometry import Polygon
from campus import ROOT, vec
BAKED = os.path.join(ROOT, ".cache", "props", "baked"); PUB = os.path.join(ROOT, "public", "assets")
FLAT = {"blanket", "yogamat", "beanbag", "stall", "flowers", "tallgrass", "footing", "mulchring", "mulchbed", "manhole", "handhole", "grate", "leafpile", "paper_loose", "dash_blue", "plaque"}                # one walks over these
LINE = {"rail", "chain", "cpost", "fence_tennis", "fence_sub", "fence_low", "fence_screen", "fence_tgate", "fence_tgateb", "fence_picket", "tennisnet", "goal", "gate", "pier", "art_route"}          # belong where they are
flat = lambda t: t in FLAT or t.startswith(("chalk_", "inlay_", "spray_"))
CARS = {"csuv", "sedan", "lsuv", "ev", "hatch", "pickup", "minivan", "van", "cart", "bus"}


def hulls():
    """Outline of every model as seen from above, x to the right and y ahead of its front, from the parts between 5 cm and 1.9 m."""
    o = {}
    for f in (n + ".pkl" for n in json.load(open(os.path.join(ROOT, ".cache", "props", "types.json")))["types"]):
        if not os.path.exists(os.path.join(BAKED, f)): continue
        V = pickle.load(open(os.path.join(BAKED, f), "rb"))[1][0][0].reshape(-1, 4, 4); g = lambda v: (v & 65535).astype(np.uint16).astype(np.int16) / 1000.; P = np.stack([g(V[..., 0]), g(V[..., 0] >> 16), g(V[..., 1])], -1); Q = np.roll(P, -1, 1)
        x, y, z = np.concatenate([(P + (Q - P) * t).reshape(-1, 3) for t in np.linspace(0, 1, 9)[:-1]]).T; m = (y > .05) & (y < 1.9)                                # points along all edges: a post has corners only at its ends
        if m.sum() < 3: continue
        h = shapely.convex_hull(shapely.multipoints(np.c_[x[m], -z[m]])); o[f[:-4]] = np.array((h if h.geom_type == "Polygon" else h.buffer(.01)).exterior.coords)[:-1]
    return o


def upright(S):
    """Every face of the collision models that stands in the way of a person between knee and head, seen from above."""
    o = []
    for f in ("buildings/colliders.bin.gz", "ground/solid.bin.gz"):
        b = gzip.open(os.path.join(PUB, f)).read(); nv, ni = struct.unpack("<II", b[:8]); t = np.frombuffer(b, "<f4", nv * 3, 8).reshape(-1, 3).astype(float)[np.frombuffer(b, "<u4", ni, 8 + nv * 12).reshape(-1, 3)]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); l = np.linalg.norm(n, axis=1)
        t = t[(np.abs(n[:, 1]) < .5 * l) & (l > 1e-6) & (np.abs(t[:, :, [0, 2]].mean(1) - [100, -240]).max(1) < 720)]; g = S.height(t[:, :, 0].mean(1), -t[:, :, 2].mean(1)); o.append(t[(t[:, :, 1].max(1) - g > .35) & (t[:, :, 1].min(1) - g < 1.9)])
    return shapely.convex_hull(shapely.multipoints(np.concatenate(o)[:, :, [0, 2]] * [1, -1]))


def planted(L=[]):
    """Beds that whoever modelled a building or a place saw on photographs: (what, outline)."""
    if not L: L += [(q["what"], Polygon(q["poly"]).buffer(0)) for f in sorted(glob.glob(os.path.join(ROOT, ".cache", "work", "**", "*_terrain.json"), recursive=True)) for q in json.load(open(f, encoding="utf8")).get("planting", [])] + [("bed at the skeleton sculpture", g) for g in (dooley.BED_WEST, dooley.BED_EAST, dooley.ISLAND)]
    return L


def drawn_trees():
    """Feet of the trees as the game draws them (trees.bin.gz with the shifts and gaps of vegetation/placement.bin.gz)."""
    A = os.path.join(ROOT, "public", "assets"); w = json.load(open(os.path.join(A, "world", "world.json"))); n = w["trees"]["count"]; c = w["trees"]["core"]; f = np.frombuffer(gzip.open(os.path.join(A, w["trees"]["file"])).read(), np.float32, 5 * n).reshape(5, n); X, Y = f[0].astype(float), -f[1].astype(float); keep = np.ones(n, bool); p = os.path.join(A, "vegetation", "placement.bin.gz")
    if os.path.exists(p):
        b = gzip.open(p).read()
        if np.frombuffer(b, "<u4", 1)[0] == n: keep = np.frombuffer(b, np.uint8, n, 8) < 255; d = np.frombuffer(b, np.int8, 2 * c, 8 + 3 * n).reshape(2, c); X[:c] += d[0] / 10; Y[:c] -= d[1] / 10
    return cKDTree(np.c_[X, Y][keep])


class Lines:
    """Many line pieces with a quick question for the nearest."""
    def __init__(s, a, b): s.a, s.b = np.asarray(a, float).reshape(-1, 2), np.asarray(b, float).reshape(-1, 2); s.g = shapely.linestrings(np.stack([s.a, s.b], 1)); s.t = shapely.STRtree(s.g)
    def near(s, g, reach): return s.t.query(g, predicate="dwithin", distance=reach)
    def gap(s, g, reach=3.):
        """Distance between shape g and the nearest line (0 when it crosses one), the point of that line nearest to g."""
        k = s.near(g, reach)
        if not len(k): return reach, None
        d = shapely.distance(g, s.g[k]); i = int(d.argmin()); q = shapely.get_coordinates(shapely.shortest_line(s.g[k[i]], g)); return float(d[i]), q[0]


class Room:
    def __init__(s, S):
        s.S = S; s.H = hulls(); N = json.load(open(os.path.join(PUB, "world", "nav.json"))); P = np.array(N["nodes"], float) * [1, -1]; K = N["kinds"]; E = [(int(a), int(b), K[k]) for a, b, w, k in (e[:4] for e in N["edges"])]; walk = ("footway", "sidewalk", "crossing", "steps", "plaza")
        A, B = [P[a] for a, b, k in E if k in walk], [P[b] for a, b, k in E if k in walk]
        for d in json.load(open(os.path.join(PUB, "buildings", "doors.json"))):                                      # one walks straight in and out of a door
            p, u = np.array([d["x"], -d["z"]]), vec(d["heading"]); r = vec(d["heading"] + 90) * max(0., d["w"] / 2 - .45)
            for q in ([p - r, p + r] if d["w"] > 1.2 else [p]): A.append(q + u * .3); B.append(q + u * 2.4)
        s.foot = Lines(A, B); s.lane = Lines([P[a] for a, b, k in E if k in ("path", "road")], [P[b] for a, b, k in E if k in ("path", "road")])
        s.wall = shapely.STRtree(upright(S)); a, b, lo, hi = S.ground.faces(); m = (hi - lo).max(1) > .05; s.step = Lines(a[m], b[m]); s.rise = (hi - lo).max(1)[m]

    def shape(s, o, at=None, heading=None):
        """Footprint of a placed thing in campus metres, or None when it covers nothing at the height of a person."""
        h = s.H.get(o["type"])
        if h is None or o.get("up", 0) > 1.: return None
        a = np.radians(o["heading"] if heading is None else heading); k = (o.get("scale") or [1, 1])[0]; c, n = np.cos(a), np.sin(a); x, y = h[:, 0] * k, h[:, 1] * k; p = np.c_[x * c + y * n, y * c - x * n] + ((o["x"], o["y"]) if at is None else at); return shapely.polygons(p)

    def walled(s, g):
        """Does the shape reach into an upright face of a building or a wall?"""
        return len(s.wall.query(shapely.buffer(g, -.04) if shapely.area(g) > .02 else g, predicate="intersects")) > 0

    @staticmethod
    def need(o, g):
        """Free width that people need between the line they walk on and this thing."""
        t = o["type"]
        if flat(t) or t in LINE: return 0.
        if t in CARS: return 1.1                                                      # with its mirrors; place.py keeps the body itself 1.2 m away
        x0, y0, x1, y1 = shapely.bounds(g); return .55 if max(x1 - x0, y1 - y0) < .62 else .9
