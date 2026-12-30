"""Where people are met on campus: busy places, doors they come out of and the ways to them, shuttle stops where they wait, the way of a campus tour.
Reads the walkway graph, the footprints and the placed props; writes public/assets/characters/life.json (world metres: x east, z south; headings in degrees, 0 north).
    python -I -X utf8 tools/characters/build_life.py
Always followed by node tools/characters/wheels.mjs, which adds the ways for wheelchairs to the same file, and stairs.mjs, which adds where people keep on stairs."""
import json, math, os
from shapely.geometry import Point, Polygon
from shapely.strtree import STRtree
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
read = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf8"))
nav, buildings, props = read("public/assets/world/nav.json"), read("data/geo/buildings.json"), read("data/geo/props.json")
nodes, kinds = nav["nodes"], nav["kinds"]
heading = lambda dx, dz: round(math.degrees(math.atan2(dx, -dz)) % 360)

# --- busy places, campus metres (x east, y north): radius, share of the people there by day, in the evening, late at night
SPOTS = [
    ("quad", -20, 2, 80, .24, .10, .03), ("asbury", 30, 188, 45, .17, .17, .12), ("cox-bridge", 72, 148, 40, .11, .08, .05), ("student-center", -6, 325, 45, .14, .22, .2),
    ("library", 100, 30, 36, .12, .2, .25), ("shuttle-hub", 226, 246, 36, .08, .05, .04), ("field", -55, 372, 60, .05, .02, 0), ("science-terrace", -230, -64, 32, .05, .02, 0),
    ("wagner", 112, 418, 45, .04, .1, .2), ("oxford-road", -212, -180, 34, .04, .02, 0), ("dobbs", -4, 232, 30, .03, .1, .11), ("clifton", 296, 288, 30, .03, .02, 0),
]
# --- places that stay quiet: centre, radius, what is left of the usual number
QUIET = [(70, -92, 55, .03), (30, -78, 22, .1), (-20, -95, 30, .3), (20, -150, 45, .2), (263, 566, 60, .1)]
# --- where white coats and scrubs are at home: the hospital and its tower, the clinics, the School of Medicine, nursing and public health, research
ZONES = {"medical": [(201, 149, 85), (395, 110, 100), (434, 218, 60), (226, 362, 60), (362, 459, 40), (45, 770, 90), (96, 598, 55)]}
# --- stops of the tour: where the guide stands (even ground with room for ten and a free view, beside the way), and what they talk about there (a point to look at)
TOUR = [(-97, -58, -105.6, -68.5), (-60, -15, -72, -2), (-1, -12, 6.8, -28.1), (46, 33, 54.7, 42.8), (100, 33, 102.7, 16.7), (77, 133, 87.7, 146.9), (35, 184, 18, 185), (-2, 289, 25, 312)]   # Administration, Convocation Hall, Carlos Museum, Candler Library, Woodruff Library, Cox Hall, Asbury Circle, Student Center


def doors():
    """Ends of footways where somebody comes out or goes in: at a real door (doors.json, from the building models), or at a building for which no door is known at all."""
    known = read("public/assets/buildings/doors.json"); shapes = [Polygon(b["footprint"]) for b in buildings]; shapes = [s if s.is_valid else s.buffer(0) for s in shapes]; tree = STRtree(shapes); deg, last = {}, {}
    open_ = {i for d in known for i in tree.query(Point(d["x"], -d["z"]).buffer(1.5)) if shapes[i].distance(Point(d["x"], -d["z"])) < 1.5}   # buildings with doors
    for a, b, w, k, *_ in nav["edges"]:
        if kinds[k] == "indoor": continue
        for n, o in ((a, b), (b, a)): deg[n] = deg.get(n, 0) + 1; last[n] = (o, kinds[k])
    out, at = [], [0, 0, 0]
    for n, d in deg.items():
        if d != 1 or last[n][1] in ("road", "crossing"): continue
        x, z = nodes[n]; p = Point(x, -z)
        if min(math.hypot(q["x"] - x, q["z"] - z) for q in known) < 4: at[0] += 1
        else:
            near = [i for i in tree.query(p.buffer(4)) if shapes[i].distance(p) < 3.2]
            if not near: continue
            if any(i in open_ for i in near): at[1] += 1; continue   # a wall: whoever comes here turns round
            at[2] += 1
        ox, oz = nodes[last[n][0]]; out.append([round(x, 1), round(z, 1), heading(ox - x, oz - z)])
    print("ends at a door", at[0], "| at a wall of a building with doors elsewhere, left out", at[1], "| at a building without known doors", at[2]); return out


def links():
    """The last metres from a footway to a door (tools/characters/links.mjs finds them in the running game): x, z, x, z, ..., width. Without that file: those of the last time."""
    p = os.path.join(ROOT, ".cache", "work", "characters", "links.json")
    return json.load(open(p, encoding="utf8")) if os.path.exists(p) else read("public/assets/characters/life.json").get("links", [])


def stops():
    roads = [(nodes[a], nodes[b]) for a, b, w, k, *_ in nav["edges"] if kinds[k] == "road"]; out = []
    for p in props:
        if p["type"] not in ("sign_shuttle", "shelter", "shelter_long"): continue
        x, z = p["x"], -p["y"]; best = (1e9, 0, 0)
        for (ax, az), (bx, bz) in roads:
            ex, ez = bx - ax, bz - az; l = ex * ex + ez * ez or 1; t = min(1, max(0, ((x - ax) * ex + (z - az) * ez) / l)); qx, qz = ax + ex * t, az + ez * t; d = math.hypot(qx - x, qz - z)
            if d < best[0]: best = (d, qx, qz)
        if best[0] < 14 and not any(math.hypot(o[0] - x, o[1] - z) < 9 for o in out): out.append([round(x, 1), round(z, 1), heading(best[1] - x, best[2] - z)])
    return out


def lamps():
    """Lamps with something to sit on beside them: people sit there after dark."""
    seats = [(p["x"], -p["y"]) for p in props if p["type"].startswith(("bench", "chair", "table", "picnic"))]
    return [[round(x, 1), round(z, 1)] for x, y, z, k in read("public/assets/props/lamps.json") if k in ("walk", "sconce", "road") and any(math.hypot(x - a, z - b) < 8 for a, b in seats)]


LINKS = links()
life = dict(spots=[dict(id=i, x=x, z=-y, r=r, share=[d, e, n]) for i, x, y, r, d, e, n in SPOTS], quiet=[[x, -y, r, k] for x, y, r, k in QUIET], doors=doors() + [[l[-3], l[-2], heading(l[-5] - l[-3], l[-4] - l[-2])] for l in LINKS], links=LINKS, stops=stops(), tour=[[x, -y, lx, -ly] for x, y, lx, ly in TOUR], lamps=lamps(), zones={k: [[x, -y, r] for x, y, r in v] for k, v in ZONES.items()})
path = os.path.join(os.environ.get("CH_OUT") or os.path.join(ROOT, "public", "assets", "characters"), "life.json"); json.dump(life, open(path, "w", encoding="utf8"), separators=(",", ":"))
print({k: len(v) for k, v in life.items()}, os.path.getsize(path), "bytes")
