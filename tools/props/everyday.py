"""What stands and lies about on any day: tables on terraces, garden chairs and picnic tables on lawns, bicycles and scooters at the racks, tubs beside doors, boards before cafés, a coffee cart or two,
blankets, and what people have put down for a moment on benches and tables.

The campus has all of these; where each of them stands on a given day nobody has written down.  So the kinds and the sort of place are true, the very places are chosen here: by eye on the aerial photo (the lists
below), by rule at racks, doors, benches and tables.  Everything is marked `"source": "inferred", "rule": "everyday"`.  Nothing belongs to an event, there are no words but OPEN and COFFEE, and no furniture stands
in the areas of `SEEN_ALL` (sitedata.py), where photographs show what there is.

Whatever one can bump into keeps out of the full width of every way and not only off its middle: neither the people of the crowd nor the lists made for them (tools/characters: stairs.mjs, wheels.mjs) notice it.
`"when": "fair"` goes in when it rains or snows and at night (src/world/props.ts).

place.py calls `everyday` last of all.  On its own the program gives the finished list these things anew and leaves everything else in it as it is:

    python -X utf8 tools/props/everyday.py [--dry]            then check.py, pack_places.py and build_lib.py (what is near the start comes in the first file)"""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, shapely
from shapely.geometry import LineString, Polygon
from campus import ROOT, X0, Y1, head, vec
from room import Room, drawn_trees, flat, planted
from sitedata import CAFE, FLOORS, QUIET, SEEN_ALL
MODELLERS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "modellers.json"), encoding="utf8"))      # what the modellers of the houses saw in their photographs

NAVY, CREAM, GREEN, WINE = "#1c4f86", "#d9d2bd", "#23503c", "#7a2328"
KIND = {**CAFE, "garden": ("table_round", "chair", 4, GREEN, "#2f3b36", .84), "teak": (*CAFE["teak"][:3], CREAM, *CAFE["teak"][4:]), "wine": ("table_round", "chair", 4, WINE, "#8d9196", .84), "two": ("table_square", "chair_slat", 2, None, "#2b2420", .76)}
TOP = dict(table_round=.74, table_square=.745, table_teak=.725, table_x=.74, table_picnic=.74, table_pale=.745, bench=.435, bench_new=.435, bench_stone=.46)

# ---- places read by eye: campus metres, x east, y north; the program takes the nearest one with room -----------------------------------
TABLES = [("cox", -20.6, 306.2), ("cox", -17.3, 307.4), ("cox", -20.3, 302.4), ("cox", -17.1, 303.4), ("cox", -6.2, 319.0), ("cox", -7.3, 337.0), ("cox", -7.4, 328.6),                                  # McDonough Plaza, before the student center
          ("cox", 70.0, 309.4), ("cox", 73.2, 305.6), ("cox", 67.8, 304.4), ("cox", 71.2, 301.6),                                                                                                             # and behind it, at the foot of the stairs
          ("garden", 109.0, 344.0), ("garden", 112.6, 341.0), ("garden", 109.4, 337.4), ("garden", 113.2, 334.8), ("garden", 109.6, 331.0), ("garden", 118.6, 336.4), ("garden", 117.4, 331.4),             # court between Turman Hall and the Alumni Memorial center
          ("garden", -198.4, 42.6), ("garden", -202.0, 39.4), ("garden", -196.4, 37.0), ("square", -281.8, 35.0), ("square", -280.6, 28.0), ("square", -177.6, -23.6),           # sciences, White Hall
          ("teak", -235.6, -53.0), ("teak", -231.4, -55.6), ("teak", -227.4, -59.8), ("teak", -235.4, -58.0),                                                                                                 # court of the Mathematics and Science Center
          ("coffee", -200.2, -150.8), ("coffee", -198.0, -155.2),                                                                                                                                             # behind the bookstore
          ("square", -83.4, 425.2), ("square", -79.2, 424.4), ("square", 100.8, 447.4), ("square", 134.4, 412.4), ("square", 134.6, 420.6), ("square", 145.4, 404.2),                                         # residence halls
          ("health", 220.4, 246.4), ("health", 222.8, 242.2), ("health", 243.6, 228.0), ("health", 233.0, 394.4), ("health", 235.7, 396.6), ("health", 238.2, 398.6), ("health", 243.4, 402.4),             # before the School of Medicine and north of Lawley Fountain
          ("health", 119.0, 619.8), ("health", 134.4, 614.4), ("health", 136.8, 610.4), ("health", 113.4, 654.4), ("health", 116.4, 649.4),    # public health
          ("goizueta", 236.4, -126.8), ("goizueta", 240.6, -124.4), ("goizueta", 244.6, -143.4), ("goizueta", 240.2, -146.8),                                                                                 # between the business school and the Schwartz Center
          ("wine", -160.4, -263.2), ("wine", -156.6, -265.4), ("two", -199.4, -252.4)]                                                                                                                         # Emory Village
# Garden chairs: a few in a bow, x, y of what lies before their feet, how many, the way they look, colour
BLUE, GOLD, WHITE, WOOD, OLIVE = "#1c4f9c", "#c9962b", "#e4e2da", "#8a6a48", "#3d5240"
CHAIRS = [(-28.6, 309.0, 3, 250, BLUE), (-44.0, 313.0, 3, 200, BLUE), (-48.0, 299.0, 2, 80, GOLD), (-31.0, 298.6, 2, 320, GOLD), (-7.2, 342.4, 2, 250, BLUE), (110.0, 433.0, 3, 190, BLUE), (104.0, 420.0, 3, 60, WHITE), (119.0, 418.0, 2, 300, BLUE),
          (-5.0, 233.6, 2, 110, WOOD), (-55.6, 236.0, 3, 250, WHITE), (45.0, 222.0, 3, 230, BLUE), (55.6, 217.0, 2, 300, GOLD), (-71.0, 405.6, 3, 170, WHITE), (-84.4, 402.8, 2, 150, WOOD), (108.0, 61.6, 3, 60, WOOD),
          (24.6, 404.0, 3, 240, BLUE), (17.0, 414.6, 2, 250, GOLD), (-170.6, 450.0, 2, 10, OLIVE), (-217.0, 473.6, 3, 160, WOOD), (-75.0, 30.6, 2, 60, WOOD),
          (-58.0, 219.0, 2, 260, OLIVE), (-265.6, 10.4, 2, 230, OLIVE), (-213.0, 49.6, 3, 130, BLUE), (-217.4, 42.4, 2, 70, WHITE), (-103.0, 6.6, 3, 250, WOOD), (80.0, 230.6, 3, 230, GOLD), (38.0, 112.0, 2, 170, WHITE),
          (195.6, -100.4, 3, 120, BLUE), (203.4, -107.6, 2, 300, WHITE), (-28.4, 27.0, 2, 200, WOOD), (52.0, 357.0, 2, 180, GOLD), (243.0, 417.4, 3, 210, OLIVE), (-142.0, -43.0, 2, 150, WOOD), (-9.4, 249.0, 2, 90, WHITE), (-53.8, 264.8, 2, 200, GOLD), (22.0, -258.0, 2, 180, WHITE)]
PICNIC = [(-55.0, 226.6, 20), (-81.6, 401.0, 30), (-61.0, 407.6, 110), (54.0, 408.0, 90), (74.2, 406.2, 90), (92.6, 443.2, 20), (-166.6, 446.0, 85), (-105.6, 12.0, 35), (48.0, 122.6, 95), (3.0, 133.4, 60), (-282.0, 117.0, 90), (-69.6, 261.4, 10),
          (238.0, 422.0, 40), (-184.0, -49.0, 120), (54.0, 387.6, 60), (212.0, 430.0, 45), (-213.0, 88.6, 70), (164.0, 298.0, 30), (68.6, 268.0, 40)]
# Blankets: x, y and what lies on them
BLANKETS = [(6.0, 1.0, "study"), (-70.0, -40.0, "study"), (-48.6, 303.6, "picnic"), (-36.4, 304.6, "study"), (112.0, 424.0, "game"), (117.6, 430.0, "study"),
            (106.6, 412.6, "nap"), (22.0, 419.0, "game"), (232.0, 302.6, "study"), (106.0, 66.0, "nap"), (-50.4, 218.0, "study"), (76.6, 232.0, "study"), (198.6, -95.0, "picnic"), (-107.0, -1.0, "study"), (-24.0, 22.0, "nap"), (-212.6, 42.0, "study"),
            (68.4, 325.0, "study"), (-92.0, -58.0, "picnic"), (-82.0, -28.0, "game"), (223.0, -106.0, "study"), (18.0, 22.0, "nap"), (-60.0, -66.0, "study"), (36.0, -261.0, "study")]
GAMES = [(108.8, 427.4, 5), (28.4, 411.0, 350), (-43.0, 289.6, 68)]                                                                          # two boards 8.2 m apart, bean bags round them: middle, direction
KIT = [(-31.8, 349.0), (-33.0, 372.0), (-100.0, 330.2), (-161.4, 145.6), (-206.0, 145.0), (-246.0, 190.0), (-120.6, 163.0), (-190.0, 366.0), (-158.6, 366.0)]      # what players leave beside a field
CARTS = [(-5.4, 314.4, 270, "#1f4a37"), (37.0, 183.0, 52, "#6e2430")]                                                                         # McDonough Plaza and Asbury Circle: x, y, the way the counter looks, parasol
BOARDS = [(-7.6, 311.4, 300, "coffee"), (39.6, 180.4, 30, "coffee"), (83.0, 24.8, 315, "coffee"), (258.6, -84.0, 200, "coffee"), (217.6, 256.4, 100, "coffee"), (131.0, 622.0, 200, "open"), (-206.0, -147.0, 60, "coffee"), (-247.4, -308.8, 340, "open"),
          (106.4, 347.2, 200, "open"), (-240.6, -12.8, 160, "coffee"), (66.0, 310.8, 90, "open"), (229.4, 392.4, 330, "coffee")]
TUBS = [(-14.8, 312.4), (-8.6, 309.6), (-6.0, 286.8), (-6.4, 279.6), (106.6, 346.4), (106.6, 328.6), (120.0, 330.0), (219.0, 249.6), (231.0, 233.2), (241.2, 229.6), (247.0, 404.6), (229.6, 391.6), (75.0, 312.4), (233.6, -122.4), (246.0, -127.0), (-197.6, 50.0), 
        (118.4, 624.4), (132.0, 618.0), (-160.8, -268.4), (90.4, 441.8), (132.6, 426.0), (-86.0, 427.0), (-76.6, 422.6), (38.6, 186.4)]
NEWS = [(-14.8, 288.4, 100), (-200.4, -248.8, 45), (221.6, 252.0, 100), (131.4, 612.0, 240), (96.6, 76.0, 60)]
PLAID = ["#8c2f2b", "#27456e", "#2f5a45", "#8a6a2f", "#5a4570", "#3d6a7c"]; BAGS = ["#1a2740", "#2a2b2e", "#5a1f22", "#3d4a34", "#8a8d8f", "#6b4a2c"]; SPORT = ["#2c4a7c", "#22242a", "#7a1f2b", "#3f5f4a"]; FLASK = ["#2f6fa8", "#c9ced2", "#7a1f2b", "#1d2430", "#4f7f63"]
BIKES = ["#1f2a36", "#6d1518", "#22242a", "#c8c9c4", "#2f5d73", "#3d4a2c", "#0f3f7a", "#8b8f93", "#b3541c", "#16181b", "#46307a", "#0d5b52"]; CORE = (-330, -330, 420, 680)
SOFT = {0, 4}; PAVED = {1, 2, 6, 7, 8, 12, 17, 18, 19}


class Day:
    """The list with a memory of what covers the ground, and the question whether there is room: as in place.py and check.py, with a little more to spare."""
    def __init__(s, S, R, F, things):
        s.S, s.R, s.F, s.things, s.D, s.trees, s.cells, s.n, s.why = S, R, F, things, S.drawn(), drawn_trees(), {}, collections.Counter(), collections.Counter(); s.seen = shapely.union_all([Polygon(p).buffer(4) for p in SEEN_ALL] + [Polygon(a["poly"]) for q in MODELLERS for a in q.get("only", [])]); shapely.prepare(s.seen)
        N = json.load(open(os.path.join(ROOT, "public", "assets", "world", "nav.json"))); P = np.array(N["nodes"], float)[:, :2] * [1, -1]
        s.ways = shapely.STRtree([LineString([P[a], P[b]]).buffer(w / 2 + .1) for a, b, w, k in (e[:4] for e in N["edges"]) if N["kinds"][k] not in ("road", "indoor")]); s.beds = shapely.STRtree([p for _, p in planted()])
        for o in things: s.known(o)

    def known(s, o):
        g = shapely.points(o["x"], o["y"]).buffer(1.1) if o["type"] == "blanket" else None if flat(o["type"]) or o["type"] == "banner" or o.get("up", 0) > .2 else s.R.shape(o)
        if g is None: return
        x0, y0, x1, y1 = (int(v // 4) for v in g.bounds); [s.cells.setdefault((i, j), []).append((o, g)) for i in range(x0, x1 + 1) for j in range(y0, y1 + 1)]

    def add(s, type, p, heading=0., **k):
        o = dict(type=type, x=round(float(p[0]), 2), y=round(float(p[1]), 2), heading=round(float(heading) % 360, 1), source="inferred"); o.update({a: b for a, b in k.items() if b is not None}); o["rule"] = "everyday"; s.things.append(o); s.n[type] += 1; s.known(o); return o

    def near(s, p, r): """Things whose middle lies within r of p."""; a, b = (int((v - r) // 4) for v in p), (int((v + r) // 4) for v in p); (i0, j0), (i1, j1) = a, b; return list({id(o): o for i in range(i0, i1 + 1) for j in range(j0, j1 + 1) for o, _ in s.cells.get((i, j), ()) if np.hypot(o["x"] - p[0], o["y"] - p[1]) < r}.values())
    def touches(s, g, clear=.05, own=()):
        """Is there another thing (but for the kinds in `own`) nearer to the shape than `clear`?"""
        w = shapely.buffer(g, clear); x0, y0, x1, y1 = (int(v // 4) for v in w.bounds); return any(o["type"] not in own and shapely.intersects(w, q) for i in range(x0 - 1, x1 + 2) for j in range(y0 - 1, y1 + 2) for o, q in s.cells.get((i, j), ()))

    def stand(s, q): """Height of what one stands on."""; return float(s.S.height(*q)) + s.F.up(*q)

    def room(s, g, soft=False, clear=.25, need=.95, even=.05, steep=.04, z=None, wall=.25, own=()):
        """Is there room for the shape g on paving (or on lawn: `soft`)?  `clear`: from other things, `even`: how far the ground may leave a plane, `steep`: how much that plane may rise, z: floor of a terrace of a building model."""
        why = s.hinder(g, soft, clear, need, even, steep, z, wall, own); s.why[why] += 1; return why is None

    def hinder(s, g, soft, clear, need, even, steep, z, wall, own):
        S, R = s.S, s.R; m = shapely.get_coordinates(shapely.centroid(g))[0]; c = np.r_[shapely.get_coordinates(shapely.segmentize(g, .5)), [m]]
        if not S.inside(*m, 8): return "edge of the map"
        if float(S.road(c).min()) < (1.2 if soft else .6) or float(S.sport(c).min()) < .4: return "street or court"
        if z is None and float(S.bld(c).min()) < wall: return "building"
        w = S.walk(c); k = set(S.surface[np.clip((Y1 - c[:, 1]) * 2, 0, 2879).astype(int), np.clip((c[:, 0] - X0) * 2, 0, 2879).astype(int)].tolist())
        if soft and (float(w.min()) < .3 or not k <= SOFT) or not soft and z is None and (float(w.max()) > -.06 or not k <= PAVED): return "other ground"
        if len(s.ways.query(g, predicate="intersects")): return "way"
        if float(S.bed(c).min()) < .1 and z is None or len(s.beds.query(shapely.buffer(g, .2), predicate="intersects")): return "bed"
        if s.trees.query(c)[0].min() < (.7 if soft else .55): return "tree"
        if s.touches(g, clear, own): return "other thing"
        if R.foot.gap(g, need)[0] < need or R.lane.gap(g, .8)[0] < .8: return "line people walk on"
        if R.step.gap(g, .4)[0] < .35: return "step"
        if R.walled(shapely.buffer(g, .12)): return "wall"
        if z is not None: return None if all(any(abs(v - z) < .04 for v in s.F.at(*q)) for q in c) else "no floor"
        u = np.array([s.F.up(*q) for q in c]); h = S.height(*c.T) + u; A = np.c_[np.ones(len(c)), c - m]; k, *_ = np.linalg.lstsq(A, h, rcond=None)
        if u.max() > .3: return "ledge or deck"
        if np.abs(h - A @ k).max() > even: return "uneven"
        if np.hypot(*k[1:]) > steep: return "steep"
        return "under a floor" if any(((d := s.F.at(*q) - v) > .3).any() and d[d > .3].min() < 3.2 for q, v in zip((c[0], c[len(c) // 3], c[2 * len(c) // 3], m), (h[0], h[len(c) // 3], h[2 * len(c) // 3], h[-1]))) else None

    def slope(s, P, d=.8):
        """How much the ground rises at many places: before or after steps were cut into it, whatever is less."""
        x, y = np.asarray(P, float).reshape(-1, 2).T; return np.minimum(*(np.hypot(h(x + d, y) - h(x - d, y), h(x, y + d) - h(x, y - d)) / 2 / d for h in (s.S.plain, s.S.height)))

    def lean(s, p):
        """1 where a thing has to lean with the ground to have all its legs on it (pack_places.py: `tilt`), None on level floors, also where only the plain ground below them slopes."""
        f = lambda h: np.array([h(p + e) - h(p - e) for e in (np.array([.6, 0]), np.array([0, .6]))]) / 1.2; a = f(s.stand); c = s.S.ground.cell[int(np.clip(960. - p[1], 0, 1439)) * 1440 + int(np.clip(p[0] + 620., 0, 1439))] >= 0
        return 1 if np.hypot(*a) > .012 and (c or np.hypot(*(a - f(lambda q: float(s.S.plain(*q))))) < .012) else None

    def spot(s, shape, x, y, reach=3., turns=(0.,), **k):
        """The nearest place to x, y where shape(p, turn) has room: (p, turn) or None.  Only places whose middle will do are looked at closely."""
        s.why.clear(); S, z, soft = s.S, k.get("z"), k.get("soft", False); P = np.array([(x, y) + r * vec(a + 40 * r) for r in np.arange(0, reach + .01, .35) for a in np.arange(0, 360, 360 / max(1, round(2 * np.pi * r / .6)))]); w, b = S.walk(P), S.bld(P)
        bad = {"other ground": w < .3 if soft else w > -.06, "building": b < k.get("wall", .25), "steep": s.slope(P) > k.get("steep", .04) + .02, "tree": s.trees.query(P)[0] < .6, "street or court": S.road(P) < .6} if z is None else {}
        if bad: m = bad["steep"]; m[m] = [s.F.up(*p) < .02 for p in P[m]]                                       # the floor of a terrace above it is level
        for why, m in bad.items(): s.why[why] += int(m.sum())
        P = P[~np.any(list(bad.values()), axis=0)] if bad else P
        return next(((p, t) for p in P for t in turns if s.room(shape(p, t), **k)), None)

    def shape(s, type, pad=0.): """Outline of a model as a function of place and heading."""; return lambda p, h: shapely.buffer(s.R.shape(dict(type=type), at=p, heading=h), pad) if pad else s.R.shape(dict(type=type), at=p, heading=h)
    def quiet(s, p): return bool(shapely.contains_xy(s.seen, *p)) or any(np.hypot(p[0] - u, p[1] - v) < r for u, v, r in QUIET)
    def core(s, p): return CORE[0] < p[0] < CORE[2] and CORE[1] < p[1] < CORE[3]


def box(w, d): """A rectangle as a function of place and heading: w across, d along."""; return lambda p, h: shapely.polygons([p + vec(h + 90) * u * w / 2 + vec(h) * v * d / 2 for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
def say(D, what, x, y): print(f"  no room for {what} near ({x:.1f}, {y:.1f}):", ", ".join(f"{k} {n}" for k, n in D.why.most_common(4) if k))


def tables(D, g):
    """Tables with their chairs, most with a parasol, some of the chairs as somebody has left them.  The squares of the campus are nowhere quite level: tables and chairs stand with all their legs on the ground."""
    out = []
    for i, (kind, x, y) in enumerate(TABLES):
        t, c, n, shade, tint, r = KIND[kind]; wide = r * 1.25 + .34; z = next((v for v in D.F.at(x, y) if abs(v - FLOORS[kind]) < .04), None) if kind in FLOORS else None
        q = D.spot(lambda p, _: shapely.buffer(shapely.points(p), wide, quad_segs=4), x, y, clear=.3, need=1.1, even=.035, steep=.058, z=z, wall=.3 if n == 2 else .6)
        if q is None or shapely.contains_xy(D.seen, *q[0]): say(D, "a table", x, y); continue
        p = q[0]; wall = D.S.bld.out(p); h = head(*wall) + g.normal(0, 5); lean = D.lean(p) if z is None else None; o = D.add(t, p, h, z=z, tilt=lean); seats = [h + 90 + k * 360 / n for k in range(n)]
        if n > 2 and g.random() < .45: seats.pop(int(g.integers(n)))
        for a in seats: back = g.random() < .3; D.add(c, p + vec(a) * r * (g.uniform(1.12, 1.25) if back else g.uniform(.97, 1.08)), a + 180 + (g.uniform(-38, 38) if back else g.normal(0, 7)), color=tint, z=z, tilt=lean)
        if shade and D.S.bld(*p) > 1.5 and i % 5 != 1: D.add("umbrella" if g.random() < .85 else "umbrella_shut", p, h, color=shade, z=z)
        out.append((o, seats))
    return out


def chairs(D, g):
    """Garden chairs in twos and threes on the lawns, turned to one another a little."""
    for x, y, n, h, tint in CHAIRS:
        at = lambda p, t: [(p + (vec(t) - vec(t + a)) * 1.95, t + a) for a in (np.arange(n) - (n - 1) / 2) * 39]; one = D.shape("adirondack"); soft = D.S.walk(x, y) > 0
        q = D.spot(lambda p, t: shapely.convex_hull(shapely.multipoints(np.concatenate([shapely.get_coordinates(one(b, a)) for b, a in at(p, t)]))), *(np.array([x, y]) - vec(h) * 1.95), 4., (h, h + 25, h - 25, h + 60, h - 60, h + 180), soft=soft, even=.07, steep=.09, clear=.4, need=1.)
        if q is None or shapely.contains_xy(D.seen, *q[0]): say(D, "garden chairs", x, y); continue
        for b, a in at(*q): D.add("adirondack", b + g.normal(0, .06, 2), a + g.normal(0, 6), color=tint if g.random() < .88 else WHITE, tilt=1 if soft else None)


def picnic(D, g):
    out = []
    for x, y, h in PICNIC:
        soft = D.S.walk(x, y) > 0; q = D.spot(box(1.9, 2.1), x, y, 4., (h, h + 45, h + 90, h + 135), soft=soft, even=.045, steep=.075, clear=.5, need=1.)
        if q is None or shapely.contains_xy(D.seen, *q[0]): say(D, "a picnic table", x, y); continue
        p, h = q; out.append(D.add("table_picnic", p, h, tilt=1)); [D.add("bench_low", p + vec(h) * d, h, tilt=1) for d in (-.78, .78)]
    return out


def lying(D, p, h, w, l):
    """A cloth lies on the lawn as the game draws it, tilted like the ground round its middle: function of a point on it -> height over the plain ground there, or None where the ground is too uneven."""
    f = lambda q: float(D.D.plain(*q)); gx, gy = (f(p + [.6, 0]) - f(p - [.6, 0])) / 1.2, (f(p + [0, .6]) - f(p - [0, .6])) / 1.2; at = lambda q: f(p) + gx * (q[0] - p[0]) + gy * (q[1] - p[1])
    d = [f(q) - at(q) for u in np.linspace(-w, w, 5) for v in np.linspace(-l, l, 7) for q in [p + vec(h + 90) * u + vec(h) * v]]; up = max(d) + .008; return None if max(d) > .02 or min(d) < -.03 or np.hypot(gx, gy) > .09 else lambda q: at(q) + up - f(q)


def blankets(D, g):
    """Blankets with what their owners have left on them; when it rains or gets dark everything is gone."""
    for i, (x, y, kind) in enumerate(BLANKETS):
        best = None
        for k in range(60):
            h = g.uniform(0, 360); r = 0 if k == 0 else g.uniform(.4, 2 + k / 10); q = np.array([x, y]) + r * vec(g.uniform(0, 360))
            if D.room(box(1.8, 2.3)(q, h), soft=True, even=.03, steep=.09, clear=.5, need=1.2) and (up := lying(D, q, h, .75, 1.)): best = q, h, up; break
        if best is None: say(D, "a blanket", x, y); continue
        p, h, up = best; D.add("blanket", p, h, color=PLAID[i % len(PLAID)], tilt=1, up=round(up(p), 3), when="fair")
        def on(t, u, v, a, **k): q = p + vec(h + 90) * u + vec(h) * v; D.add(t, q, h + a, tilt=1, up=round(up(q) + .012, 3), when="fair", **k)
        def by(t, u, v, a, lift=0., **k): q = p + vec(h + 90) * u + vec(h) * v; D.add(t, q, h + a, tilt=1, up=round(lift, 3) or None, when="fair", **k)
        s = g.choice([-1, 1]); on("bag", s * .5, .72, g.normal(0, 20), color=BAGS[int(g.integers(len(BAGS)))])
        if kind == "study": on("books", -s * .2, .35, g.normal(10, 25)); on("bottle", -s * .52, .62, 0, color=FLASK[int(g.integers(len(FLASK)))]); on("laptop", s * .12, .02, 180 + g.normal(0, 14)) if g.random() < .5 else on("cup", s * .3, .3, 0)
        elif kind == "picnic": on("picnic", 0, .05, g.normal(0, 6), color="#e8e2d4"); by("cooler", -s * 1.15, .55, 90 + g.normal(0, 12), color="#2f6db0" if g.random() < .5 else "#a3322a")
        elif kind == "game": on("cup", -s * .4, .5, 0); on("bottle", -s * .52, .3, 0, color=FLASK[int(g.integers(len(FLASK)))]); by(*(("soccerball", -s * 1.3, -.3, 30, .11) if g.random() < .6 else ("football", -s * 1.3, -.3, 60, .0855)))
        else: on("cup", -s * .42, .5, 0); on("books", s * .1, .5, 30 + g.normal(0, 20))


def games(D, g):
    """Two boards 8.2 m apart with their lower edges towards each other, and the bean bags of two sides where they fell."""
    for x, y, h in GAMES:
        q = D.spot(lambda p, t: LineString([p - vec(t) * 5.2, p + vec(t) * 5.2]).buffer(.9), x, y, 6., (h, h + 12, h - 12, h + 30, h - 30, h + 90), soft=True, even=.25, steep=.06, clear=.4, need=1.2)
        if q is None: say(D, "a lawn game", x, y); continue
        p, h = q; a, b = g.choice(["#1c4f86", "#22242a"]), g.choice(["#c9962b", "#a3322a"])
        for e, t in ((-1, h), (1, h + 180)): D.add("cornhole", p + vec(h) * 4.1 * e, t, color=a, tilt=1, when="fair")
        for i in range(8): e = -1 if i < 5 else 1; D.add("beanbag", p + vec(h) * e * (4.1 + g.uniform(-1.6, -.75)) + vec(h + 90) * g.uniform(-.7, .7), g.uniform(0, 360), color=a if i % 2 else b, tilt=1, when="fair")


def kit(D, g):
    """Bags, bottles and a ball beside the fields."""
    for x, y in KIT:
        q = next((q for r in np.arange(0, 6, .4) for a in np.arange(0, 360, 30) for q in [np.array([x, y]) + r * vec(a)] if all(D.S.road(*(q + d)) > .5 and D.S.bld(*(q + d)) > .4 and D.trees.query(q + d)[0] > .6 and not len(D.ways.query(shapely.points(q + d).buffer(.4), predicate="intersects")) for d in ((0, 0), (.9, 0), (-.9, .2), (.2, .8)))
                  and D.R.foot.gap(shapely.points(q).buffer(1.1), .5)[0] >= .5 and D.R.step.gap(shapely.points(q).buffer(1.1), .3)[0] > .2 and not D.R.walled(shapely.points(q).buffer(1.1)) and not D.touches(shapely.points(q).buffer(1.15)) and D.F.up(*q) < .02), None)
        if q is None: say(D, "sports bags", x, y); continue
        h = g.uniform(0, 360); c = g.permutation(SPORT); D.add("gymbag", q, h, color=str(c[0]), tilt=1, when="fair"); D.add("bottle", q + vec(h + 100) * .55, 0, color=FLASK[int(g.integers(len(FLASK)))], when="fair")
        if g.random() < .6: D.add("gymbag", q + vec(h + 200) * .85, h + g.uniform(30, 80), color=str(c[1]), tilt=1, when="fair")
        if x > -140 and g.random() < .8: D.add("soccerball", q + vec(h + 20) * .7, 40, up=.11, when="fair")


def carts(D, g):
    """The coffee cart has its place beside the way; whoever sells stands behind the counter, 0.8 m from its middle."""
    for x, y, h, tint in CARTS:
        q = D.spot(box(2.3, 2.6), x, y, 3., (h, h + 15, h - 15, h + 30, h - 30), clear=.3, even=.04, steep=.045, wall=.8)
        if q is None: say(D, "the coffee cart", x, y); continue
        D.add("coffeecart", *q, color=tint, tilt=1, when="fair")


def boards(D, g):
    for x, y, h, text in BOARDS:
        q = D.spot(D.shape("aboard", .03), x, y, 3.5, (h, h + 30, h - 30), clear=.3, need=.95, steep=.05)
        if q is None: say(D, "a board", x, y); continue
        D.add("aboard", *q, text=text, when="fair" if any(o["type"] == "coffeecart" for o in D.near(q[0], 4.5)) else None)
    for x, y, h in NEWS:
        q = D.spot(D.shape("newsbox", .03), x, y, 4., (h, h + 90, h - 90, h + 180), clear=.2, wall=.12)
        D.add("newsbox", *q) if q else say(D, "a newspaper box", x, y)


def tubs(D, g):
    """Tubs with plants: a pair beside entrances with room for them, single ones on terraces."""
    L = json.load(open(os.path.join(ROOT, "public", "assets", "buildings", "doors.json"), encoding="utf8")); done = []
    for i in g.permutation(len(L)):
        d = L[i]; p, h = np.array([d["x"], -d["z"]]), d["heading"]
        if d["w"] < 1.5 or not D.core(p) or D.quiet(p) or len(done) >= 24 or any(np.hypot(*(p - q)) < 26 for q in done): continue
        t = "planter" if g.random() < .65 else "pot_stone"; one = D.shape(t, .03)
        for u in (d["w"] / 2 + 1.05, d["w"] / 2 + 1.4, d["w"] / 2 + 1.8):
            for v in (.75, 1.0, 1.4, 1.9):
                a = [p + vec(h) * v + vec(h + 90) * e * u for e in (-1, 1)]
                if all(D.room(one(q, 0), clear=.2, wall=.05, steep=.06) for q in a): break
            else: continue
            break
        else: continue
        done.append(p); [D.add(t, q, g.uniform(0, 360)) for q in a]
    for x, y in TUBS:
        t = "planter" if g.random() < .7 else "pot_stone"; one = D.shape(t, .03); q = D.spot(lambda p, _: one(p, 0), x, y, 2.5, clear=.3, steep=.06); D.add(t, q[0], g.uniform(0, 360)) if q else say(D, "a tub", x, y)


def cycles(D, g):
    """More bicycles at the hoops, up to two at each; scooters and helmets beside them."""
    H = [o for o in D.things if o["type"] == "hoop" and D.core((o["x"], o["y"]))]; B = [(o["x"], o["y"], o["heading"]) for o in D.things if o["type"].startswith("bike")]; new = []
    for i in g.permutation(len(H)):
        o = H[i]; p, side, long = np.array([o["x"], o["y"]]), vec(o["heading"]), vec(o["heading"] + 90)
        for e in g.permutation([-1, 1]):
            t = str(g.choice(["bike", "bike_step", "bike_trail", "scooter"], p=[.42, .24, .2, .14])); q = p + side * ((.36 if t == "scooter" else .21) * e + g.normal(0, .015)) + long * g.normal(0, .06); h = o["heading"] + 90 + (180 if g.random() < .5 else 0) + g.normal(0, 3)
            if g.random() < .46 or len(new) >= 72 or any(abs((np.array(b[:2]) - q) @ side) < .33 and abs((np.array(b[:2]) - q) @ long) < 1.7 for b in B if np.hypot(b[0] - q[0], b[1] - q[1]) < 1.8): continue
            s = D.shape(t)(q, h); c = shapely.get_coordinates(s)
            if len(D.ways.query(s, predicate="intersects")) or D.R.foot.gap(s, .95)[0] < .95 or D.R.lane.gap(s, .5)[0] < .5 or D.R.step.gap(s, .1)[0] < .08 or D.R.walled(s) or float(D.S.bld(c).min()) < .05 or D.trees.query(q)[0] < .8: continue
            if D.touches(s, .02, ("boa",) if t == "scooter" else ("hoop", "boa", "bike", "bike_step", "bike_trail")): continue
            new.append(D.add(t, q, h, color=BIKES[int(g.integers(len(BIKES)))])); B.append((*q, h))
    n = 0
    for o in (H[i] for i in g.permutation(len(H))):                                                       # beside the last hoop of a row, across the row
        p, side = np.array([o["x"], o["y"]]), vec(o["heading"]); ends = [e for e in (-1, 1) if not any(b["type"] == "hoop" and .3 < (np.array([b["x"], b["y"]]) - p) @ side * e < 1.4 for b in D.near(p, 1.5))]
        for e in ends:
            for k in range(int(g.integers(1, 3))):
                q = p + side * e * (.95 + .5 * k); h = o["heading"] + 90 + (180 if g.random() < .4 else 0) + g.normal(0, 6)
                if n < 24 and g.random() < .7 and all(np.hypot(b["x"] - q[0], b["y"] - q[1]) > (.4 if b["_n"] == o["x"] else 14) for b in new if "_n" in b) and D.room(D.shape("scooter")(q, h), clear=.05, own=("hoop",)): b = D.add("scooter", q, h, color=str(g.choice(["#e6e6e2", "#1b1d20", "#4a8f3c", "#d8d8d2", "#2f3b46", "#c2542a"]))); b["_n"] = o["x"]; new.append(b); n += 1
    for b in new: b.pop("_n", None)
    k = 0
    for b in new:                                                                                       # a helmet hangs from the hoop the bicycle leans on
        o = min(H, key=lambda o: np.hypot(o["x"] - b["x"], o["y"] - b["y"]))
        if b["type"].startswith("bike") and k < 9 and g.random() < .2: D.add("helmet", (o["x"], o["y"]), o["heading"] + g.choice([90, -90]) + g.normal(0, 12), up=.86, color=str(g.choice(["#d8d8d2", "#1d2430", "#b3341c", "#2f6fa8", "#3a3d40"])), when="fair"); k += 1


def left(D, g, sets, picnics):
    """What people have put down for a moment on tables and benches.  Books, computers and bags are taken in when it rains, a cup is forgotten."""
    busy = [(o["x"], o["y"]) for o in D.things if o.get("up", 0) > .2]; pick = lambda L: L[int(g.integers(len(L)))]; at = lambda o: np.array([o["x"], o["y"]])
    old = [o for o in D.things if o["type"] in ("table_round", "table_square", "table_teak", "table_x", "table_pale") and o.get("rule") != "everyday" and not any(np.hypot(o["x"] - x, o["y"] - y) < .6 for x, y in busy)]
    for o, seats in sets + [(o, [head(*(at(c) - at(o))) for c in D.things if c["type"].startswith("chair") and np.hypot(c["x"] - o["x"], c["y"] - o["y"]) < 1.25]) for o in old]:
        up, k, q, r = TOP[o["type"]], dict(z=o.get("z"), tilt=o.get("tilt")), lambda a, r: at(o) + vec(a) * r, g.random()
        if not seats or r > .72: continue
        a = pick(seats); between = [a + 45, a - 45, a + 135, a - 135]
        if r < .24: D.add("laptop", q(a, .215), a + g.normal(0, 6), up=up, when="fair", **k); D.add("cup" if g.random() < .7 else "bottle", q(pick(between[:2]), .3), 0, up=up, when="fair", color=None if g.random() < .7 else pick(FLASK), **k)
        elif r < .40: D.add("books", q(a, .22), a + g.normal(0, 18), up=up, when="fair", **k); D.add("bottle", q(pick(between[:2]), .29), 0, up=up, color=pick(FLASK), when="fair", **k)
        else: [D.add("cup", q(b + g.normal(0, 8), g.uniform(.22, .3)), g.uniform(0, 360), up=up, **k) for b in g.permutation(between)[:int(g.integers(1, 4))]]
        if g.random() < .22:                                                                             # a bag on a chair of the same table
            c = [c for c in D.things if c["type"].startswith("chair") and np.hypot(c["x"] - o["x"], c["y"] - o["y"]) < 1.25]
            if c: c = pick(c); D.add("bag", at(c) - vec(c["heading"]) * .03, c["heading"] + g.normal(0, 14), up=.455, z=c.get("z"), tilt=c.get("tilt"), color=pick(BAGS), when="fair")
    for o in picnics:
        f, s = vec(o["heading"]), vec(o["heading"] + 90)
        if g.random() < .7: [D.add("cup", at(o) + s * g.uniform(-.7, .7) + f * g.choice([-.2, .2]), g.uniform(0, 360), up=TOP["table_picnic"], tilt=o.get("tilt")) for _ in range(int(g.integers(1, 3)))]
        if g.random() < .3: D.add("books", at(o) + s * g.uniform(-.2, .2), o["heading"] + g.normal(0, 25), up=TOP["table_picnic"], tilt=o.get("tilt"), when="fair")
    bench = [o for o in D.things if o["type"] in ("bench", "bench_new", "bench_stone") and D.core(at(o)) and not any(np.hypot(o["x"] - x, o["y"] - y) < .9 for x, y in busy)]; many = [("cup", 20), ("bottle", 9), ("bag", 12), ("books", 9), ("laptop", 4), ("gymbag", 7)]; todo = [t for t, n in many for _ in range(n)]
    for i, k in zip(g.permutation(len(bench)), g.permutation(len(todo))):
        o, t = bench[i], todo[k]; f, s, up, e = vec(o["heading"]), vec(o["heading"] + 90), TOP[o["type"]], g.choice([-1, 1])
        if t == "gymbag":
            q = at(o) + s * e * 1.15 + f * .12
            if D.room(D.shape("gymbag")(q, o["heading"]), soft=D.S.walk(*q) > 0, clear=.02, steep=.09, even=.06): D.add("gymbag", q, o["heading"] + g.normal(0, 12), color=pick(SPORT), tilt=1, when="fair")
            continue
        D.add(t, at(o) + s * e * (.5 if t in ("bag", "laptop") else g.uniform(.3, .62)) + f * (.0 if t == "bag" else g.uniform(-.04, .1)), o["heading"] + (g.normal(0, 16) if t in ("bag", "laptop") else g.uniform(0, 360)), up=up, z=o.get("z"), color=pick(BAGS) if t == "bag" else pick(FLASK) if t == "bottle" else None, when="fair" if t in ("bag", "books", "laptop") else None)


def everyday(S, R, F, things):
    """Adds to the list.  Each kind draws its own lots, so that a change in one leaves the others alone."""
    D = Day(S, R, F, things); lots = lambda k: np.random.default_rng([2026, k]); carts(D, lots(0)); sets = tables(D, lots(1)); chairs(D, lots(2)); P = picnic(D, lots(3)); games(D, lots(4)); blankets(D, lots(5)); kit(D, lots(6)); boards(D, lots(7)); tubs(D, lots(8)); cycles(D, lots(9)); left(D, lots(10), sets, P)
    for o in things:                                                                                    # nor do bags and books that lay there before stay out in the rain
        if o["type"] in ("bag", "books") and o.get("up", 0) > .2: o["when"] = "fair"
    print("every day:", sum(D.n.values()), "things more:", dict(sorted(D.n.items(), key=lambda t: -t[1]))); return things


if __name__ == "__main__":
    from campus import Campus
    from pack_places import Floors
    f = os.path.join(ROOT, "data", "geo", "props.json"); S = Campus(); P = [o for o in json.load(open(f, encoding="utf8")) if o.get("rule") != "everyday"]; n = len(P); everyday(S, Room(S), Floors(S), P); print(n, "things before,", len(P), "now")
    with open(os.path.join(ROOT, ".cache", "props", "props_dry.json") if "--dry" in sys.argv else f, "w", encoding="utf8") as d: d.write("[\n" + ",\n".join(json.dumps(o, ensure_ascii=False) for o in P) + "\n]\n")
