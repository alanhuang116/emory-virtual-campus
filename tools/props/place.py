"""Where every lamp, bench, sign, bicycle rack and parked car stands. Writes data/geo/props.json: [{type, x, y, heading, source, ...}], campus metres,
heading 0 = north and 90 = east, the way the front of the thing looks.

`source` says how the position is known:  osm = OpenStreetMap;  photo = read from a photograph with a solved camera (tools/buildings/poses) or beside a landmark in one;
aerial = seen in the October 2025 aerial photo;  lidar = measured in the 2018 lidar;  inferred = put there by a rule (spacing and side as in the photographs).

    python tools/props/place.py            then    python tools/props/check.py                                     nothing in the way of people, on a step, in a wall or in something else
                                           and     python tools/props/overlay.py out.jpg cx cy half scale     to look at it on the aerial photo
With --dry the list goes to .cache/props/props_dry.json and nothing else changes."""
import glob, gzip, json, os, pickle, re, struct, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
import shapely
from campus import ROOT, Campus, along, head, length, photo, strokes, vec
from roads import Net, at as station, campus_lanes, cum
from room import LINE, Room, drawn_trees, flat, planted
from pack_places import LID, Floors, lie
from sitedata import *
from beside import beside
from everyday import everyday
S = Campus(); ROOM = Room(S); FLOOR = Floors(S); RNG = np.random.default_rng(1836); OUT = []; GRID = {}; KIDS = {}; ATLAS = json.load(open(os.path.join(ROOT, ".cache", "props", "atlas.json")))
SIZE = dict(lamp=.3, lamp_glass=.3, lamp_tall=.3, lamp_crook=.3, lamp_court=.3, table_pale=.6, sign_village=3., sign_teal=1.35, cobra=.3, cobra2=.3, bench=.95, bench_new=.95, bench_low=.95, bench_stone=.95, bench_white=1.3, bin=.42, hoop=.4, rack_wave=1.3, bowl_pansy=.45, bowl_viola=.45, bowl_summer=.45, boa=.9, phone=.4, kiosk=1., directory=.5, sign_building=.9, sign_beige=.7, sign_way=.6, sign_street=.2, sign_stop=.3, sign_yield=.3, sign_ped=.4,
            sign_speed=.3, sign_permit=.2, sign_nopark=.2, sign_visitor=.3, sign_shuttle=.4, shelter=2.4, shelter_long=3.7, hydrant=.35, gate=.4, ticket=.4, planter=.6, table_round=.6, table_square=.6, table_teak=.7, table_x=.5, table_wicker=.6, table_picnic=1.1, upole=.3, pylon=.6, sigpole=.35, pedhead=.2, flagpole=.4, cpost=.06, padbox=1.1, mailbox=.4, repair=.5,
            car=1.4, umbrella=.3, umbrella_square=.3, fieldlight=.5, tracklight=.5, tennislight=.3, utilbox=.5, vent=.4, aboard=.4, manhole=.4, bollard=.25, granitepost=.25, rock=.7, stone_a=.4, stone_b=.4, stone_c=.4, goal=1.5, bleacher=2.5, umpire=.7, bench_arm=.7, plaque_hall=.4, table_long=1.3, table_mid=.8)


def near(x, y, r):
    """Things already placed whose circles come within r of (x, y)."""
    i, j = int(x // 4), int(y // 4); n = int(r // 4) + 1; return [k for a in range(i - n, i + n + 1) for b in range(j - n, j + n + 1) for k in GRID.get((a, b), ()) if not OUT[k].get("_gone") and (OUT[k]["x"] - x) ** 2 + (OUT[k]["y"] - y) ** 2 < (r + SIZE.get(OUT[k]["type"], .3)) ** 2]
def free(x, y, r): return not near(x, y, r)


def add(type, x, y, heading=0., source="inferred", on=None, **k):
    """`on` = the thing that carries this one or that it belongs to: both move together."""
    o = dict(type=type, x=round(float(x), 2), y=round(float(y), 2), heading=round(float(heading) % 360, 1), source=source); o.update({a: b for a, b in k.items() if b is not None}); OUT.append(o); GRID.setdefault((int(x // 4), int(y // 4)), []).append(len(OUT) - 1)
    if on is not None: o["_on"] = on; KIDS.setdefault(id(on), []).append(o)
    return o


def mates(o):
    """A thing and everything that stands on it, leans on it or hangs from it."""
    a = [o]
    for p in a: a += [e for e in KIDS.get(id(p), ()) if not e.get("_gone")]
    return a
def shift(o, q):
    """Move a thing with everything that belongs to it."""
    d = np.asarray(q, float) - (o["x"], o["y"])
    for e in mates(o):
        a = (int(e["x"] // 4), int(e["y"] // 4)); i = next((k for k in GRID.get(a, ()) if OUT[k] is e), None); e["x"], e["y"] = round(float(e["x"] + d[0]), 2), round(float(e["y"] + d[1]), 2); b = (int(e["x"] // 4), int(e["y"] // 4))
        if i is not None and a != b: GRID[a].remove(i); GRID.setdefault(b, []).append(i)
def turn(o, q):
    """Move a thing and turn it by its own `_turn`, with everything that belongs to it."""
    a = o.pop("_turn", 0.); shift(o, q); b = np.radians(a); c, s = np.cos(b), np.sin(b)
    for e in mates(o) if a else (): d = np.array([e["x"] - o["x"], e["y"] - o["y"]]); shift_to = (o["x"] + d[0] * c + d[1] * s, o["y"] + d[1] * c - d[0] * s); e["x"], e["y"] = (round(float(v), 2) for v in shift_to); e["heading"] = round(float(e["heading"] + a) % 360, 1)
def leave(o):
    """Take a thing out with everything that belongs to it."""
    for e in mates(o): e["_gone"] = True


def clear(x, y, r, walk=None, road=.5, bld=.5, tree=.6, bed=None):
    """Room for a thing of radius r: off the walks (None = anywhere), streets, buildings, trunks and other things."""
    return S.inside(x, y, 3) and (walk is None or S.walk(x, y) > r + walk) and S.road(x, y) > r + road and S.bld(x, y) > r + bld and S.sport(x, y) > r and (tree is None or S.trunk(x, y) > r + tree) and (bed is None or S.bed(x, y) > r + bed) and free(x, y, r)


def aside(p, need, ok=lambda q: True, reach=2.5, lines=None):
    """The nearest place to p that lies `need` metres off the lines people walk on, or None."""
    p = np.asarray(p, float); L = lines or ROOM.foot
    for r in np.arange(0., reach + .01, .1):
        for a in (np.arange(0, 360, 15) if r else (0,)):
            q = p + r * vec(a)
            if L.gap(Point(q), need)[0] >= need and ok(q): return q
    return None


CAMPUS_WALK = lambda r: not r["road"] and r["tags"].get("highway") in ("footway", "pedestrian", "cycleway", "living_street") and r["tags"].get("footway") != "crossing"
WALKS = [(l, w, t) for l, w, t in strokes(S.ways(CAMPUS_WALK)) if length(l) > 6]
STREETS = S.ways(lambda r: r["road"] and r["tags"].get("highway") in ("secondary", "tertiary", "residential", "unclassified", "living_street", "secondary_link", "tertiary_link") or r["road"] and r["tags"].get("highway") == "service" and r["tags"].get("name"))
NET = Net()
in_campus = lambda x, y: bool(shapely.contains_xy(S.campus, x, y))


# ---- things OpenStreetMap knows --------------------------------------------------------------------------------------------------------
def face(f, x, y): """Heading towards the nearest edge of a field, seen from outside it."""; o = f.out((x, y), 1.); return head(-o[0], -o[1])
def push(x, y, gap=.6, walk=None, tries=60):
    """Move a point the shortest way off streets and out of walls (and off walks when `walk` is given)."""
    p = np.array([x, y], float)
    for _ in range(tries):
        if S.road(*p) < gap: p += S.road.out(p) * min(.3, gap - S.road(*p) + .02)
        elif S.bld(*p) < .45: p += S.bld.out(p) * .15
        elif walk is not None and S.walk(*p) < walk: p += S.walk.out(p) * .15
        else: break
    return p


def shuttle_shelter(x, y, h):
    """The shelter of a shuttle stop: where the laser saw a roof of the long kind, that one stands there."""
    q = next((v for k, v in LONG_SHELTERS.items() if np.hypot(k[0] - x, k[1] - y) < 4), None); add("shelter_long", *q, "aerial", name="Shuttle shelter") if q else add("shelter", x, y, h, "osm", name="Shuttle shelter")
def osm_things():
    for (x, y), t in S.node("man_made", "flagpole"): o = add("flagpole", x, y, 0, "osm"); add("flag_us", x, y, 0, "osm", bits=2, on=o); add("flag_blue", x, y, 0, "osm", bits=2, on=o)
    for (x, y), t in S.node("emergency", "phone"): p = push(*MOVED.get((round(x), round(y)), (x, y)), .5, .25); add("phone", *p, face(S.walk, *p), "osm")
    for (x, y), t in S.node("amenity", "bicycle_repair_station"): p = push(x, y, .8); add("repair", *p, face(S.walk, *p) if S.walk(*p) > 0 else face(S.road, *p), "osm")
    for (x, y), t in S.node("amenity", "post_box"): p = push(x, y, .55); add("mailbox", *p, face(S.road, *p), "osm")
    for (x, y), t in S.node("amenity", "bench"): p = push(x, y, .8, .55); add("bench", *p, face(S.walk, *p), "osm")
    for (x, y), t in S.node("leisure", "picnic_table"): x, y, h, src = PICNIC.get((round(x), round(y)), (x, y, 20, "osm")); add("table_picnic", x, y, h, src); [add("bench_low", *(np.array([x, y]) + s * .78 * vec(h)), h, src) for s in (-1, 1)]
    for (x, y), t in S.node("amenity", "shelter"): shuttle_shelter(x, y, face(S.road, x, y))
    for (x, y), t in S.node("highway", "bus_stop"):
        p = push(x, y, .7); h = face(S.road, *p); q = near(*p, 5); sh = [k for k in q if OUT[k]["type"].startswith("shelter")]
        if sh: p = p + vec(h + 90) * (4.4 if OUT[sh[0]]["type"] == "shelter_long" else 3.2)
        if (t.get("shelter") == "yes" or t.get("covered") == "yes") and not sh and x < 700: b = p - vec(h) * 2.6; b = b if S.bld(*b) > 2.2 else p - vec(h) * 1.6; shuttle_shelter(*b, h); p = p + vec(h + 90) * 2.6
        p = push(*p, .6); add("sign_shuttle", *p, h + 90, "osm", name=t.get("name"))
    for (x, y), t in S.node("barrier", "bollard"): add("bollard", x, y, 0, "osm") if free(x, y, .2) and (round(x), round(y)) not in GONE else None
    for i, (r, t) in S.osm["ways"].items():
        if t.get("barrier") != "bollard": continue
        c = S.line(i)
        if not S.inside(*c.mean(0)): continue
        n = 48 if i == 1081976350 else max(2, int(round(length(c) / 1.6)) + 1); d = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; s = np.linspace(0, d[-1], n)
        for x, y in np.c_[np.interp(s, d, c[:, 0]), np.interp(s, d, c[:, 1])]:
            if S.bld(x, y) > .25 and free(x, y, .2) and (round(x), round(y)) not in GONE: add("bollard", x, y, 0, "osm")
    for (x, y), t in S.node("barrier", "lift_gate"):
        w = min((r for r in S.W if r["road"]), key=lambda r: LineString(r["line"]).distance(Point(x, y))); g = LineString(w["line"]); s = g.project(Point(x, y)); a, b = (np.array(g.interpolate(min(max(s + e, 0), g.length)).coords[0]) for e in (-1, 1)); u = (b - a) / max(np.hypot(*(b - a)), 1e-6)
        if t.get("amenity") == "parking_entrance" and S.bld(x, y) < 0: continue                                        # inside a parking deck: belongs to the building
        r = np.array([u[1], -u[0]]); p = np.array(g.interpolate(s).coords[0]); hw = min(max(float(np.median(w["wid"])) / 2, 1.8), 4.2); n = 2 if hw > 2.6 else 1
        for k in range(n):                                                                                           # one arm per lane, hinged at the kerb, reaching to the middle
            sd = 1 if k == 0 else -1; q = p + sd * r * (hw + .35); q = q if S.bld(*q) > .3 else p + sd * r * (hw - .2); add("gate", *q, head(*(-sd * r)) - 90, "osm", scale=[round(min(1.15, (hw - .2) / 3.4) if n == 2 else 1., 2), 1.])
            e = q - sd * u * 1.6 + sd * r * .15
            if k == 0 and S.bld(*e) > .4: add("ticket", *e, head(*(-r)), "osm")
    for n, (type, h, sid, at) in ART.items():
        k = [p for p, t in [*S.node("tourism", "artwork"), *S.node("historic", "memorial")] if t.get("name", "") == n or n == "Untitled installation" and t.get("artwork_type") == "installation" and not t.get("name")]
        if k or at: add(type, *(at or k[0])[:2], h, "lidar" if at else "osm", name=n, id=sid, z=at[2] if at and len(at) > 2 else None)
    for type, x, y, h, sid, k in ART_MORE: add(type, x, y, h, "photo", id=sid, **k)
    x, y, h, n, w = ROUTE; u = vec(h); t = np.arange(n + 1) * w; g = lambda t: S.height(x + u[0] * t, y + u[1] * t); z = g(t)
    for _ in range(40):                                                               # the joints rise until no board lies deeper than 3 cm in the grass
        for i in range(n): a = np.linspace(t[i], t[i + 1], 9); e = float((g(a) - np.interp(a, t, z)).max()) - .03; z[[i, i + 1]] += max(0., e) * .5
    for i in range(n): c = (t[i] + t[i + 1]) / 2; p = (x + u[0] * c, y + u[1] * c); add("art_route", *p, h - 90, "photo", id="source-route" if i == 2 else None, tilt=2, slope=round(float(z[i + 1] - z[i]) / w, 4), up=round(float((z[i] + z[i + 1]) / 2 - g(c)), 3))


# ---- bicycles --------------------------------------------------------------------------------------------------------------------------
BIKES = ["#1f2a36", "#6d1518", "#22242a", "#c8c9c4", "#2f5d73", "#3d4a2c", "#0f3f7a", "#8b8f93", "#b3541c", "#16181b", "#46307a", "#0d5b52"]
def bicycles():
    for (x, y), t in S.node("amenity", "bicycle_parking"):
        if any(np.hypot(x - u, y - v) < r for u, v, r in QUIET): continue
        if any(p.contains(Point(x, y)) for _, p in planted()):                                                                # the map is a step off: photographs show plants here, so the rack stands on the paving beside them
            c = [q for r in np.arange(.6, 5., .3) for a in np.arange(0, 360, 15) if PAVED(q := np.array([x, y]) + vec(a) * r) and S.road(*q) > .9 and S.bld(*q) > .9 and all(p.distance(Point(q)) > .55 for _, p in planted())]
            print("  rack of the map in a bed:", round(x, 1), round(y, 1), "->", np.round(c[0], 1) if c else "left out")
            if not c: continue
            x, y = c[0]
        cap = int(re.sub(r"\D", "", t.get("capacity", "")) or 0); p = push(x, y, .9); wall = S.bld(*p) < 6; o = S.bld.out(p, 1.) if wall else S.walk.out(p, 1.); u = np.array([o[1], -o[0]]); h = head(*o)   # row runs along the wall or the walk
        row = len(OUT); boa = t.get("bicycle_parking") == "wall_loops" or (cap == 0 and RNG.random() < .22); n = max(2, min(12, round(cap / 2))) if cap else int(RNG.integers(3, 7)); step = 1.75 if boa else .78; n = max(1, n // 3) if boa else n; k = 0
        if S.bld(*p) < 1.1: p = p + o * (1.1 - S.bld(*p))
        for i in range(n):
            q = p + u * (i - (n - 1) / 2) * step
            if S.bld(*q) < .75 or S.road(*q) < .5 or S.trunk(*q) < .5 or not free(*q, .1) or any(b.contains(Point(q)) for _, b in planted()): continue
            rack = add("boa" if boa else "hoop", *q, head(*u) - 90 if boa else h + 90, "osm"); rack["_row"] = row; fill = RNG.uniform(.3, .7)
            for s in (np.linspace(-.6, .6, 4) if boa else (-.21, .21)):
                if RNG.random() < fill * (1. if s < 0 or boa else .55): b = q + u * (s + RNG.normal(0, .02)) + o * RNG.normal(0, .07); add(RNG.choice(["bike", "bike_step", "bike_trail"], p=[.55, .25, .20]).item(), *b, h + (180 if RNG.random() < .5 else 0) + RNG.normal(0, 4), "inferred", color=BIKES[int(RNG.integers(len(BIKES)))], on=rack)


# ---- lamps -----------------------------------------------------------------------------------------------------------------------------
def line_up(line, step, first, gap, r, ok, side=0, shift=(0, 1.5, -1.5, 3, -3, 5)):
    """Points beside a way, `gap` metres outside its paved edge: (x, y, heading to the way, heading along it). side: +1 right, -1 left, 0 = whichever has more room."""
    a = along(line, step, first); best = []
    for sd in ((side,) if side else (1, -1)):
        got = []
        for x, y, dx, dy, s in a:
            for e in shift:
                p = np.array([x + dx * e, y + dy * e]); n = sd * np.array([dy, -dx]); q = S.edge(S.walk, p, n, gap, 7.)
                if q is not None and ok(*q): got.append((*q, head(*-n), head(dx, dy))); break
        if len(got) > len(best): best = got
    return best


SEEN_BY = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "modellers.json"), encoding="utf8")); _mine = set()
def way_here(x, y):
    """Which way the nearest walk runs, degrees."""
    p = Point(x, y); l = np.asarray(min((l for l, w, t in WALKS if len(l) > 1), key=lambda l: LineString(l).distance(p)), float); k = min(range(len(l) - 1), key=lambda i: LineString(l[i:i + 2]).distance(p)); return head(*(l[k + 1] - l[k]))
def modellers():
    """What the modellers of the houses saw in their photographs (modellers.json, campus metres) stands first: whatever is placed by rule keeps away from it."""
    for q in SEEN_BY:
        for p in q["add"]:
            o = add(p["type"], p["x"], p["y"], p.get("heading", 0), "photo", **{k: p[k] for k in ("color", "z", "up", "scale", "tilt", "text", "name") if k in p}); _mine.add(id(o))
            if "banner" in p: _mine.add(id(add("banner", p["x"], p["y"], p.get("bannerHeading", way_here(p["x"], p["y"]) + 90), "photo", on=o, color=p["banner"], text="banner0")))
def unseen():
    """And what was put there by rule although their photographs show that it is not there goes again; inside the outlines `only` nothing stands by rule at all."""
    n = 0
    for q in SEEN_BY:
        for a in q.get("only", []):
            a = Polygon(a["poly"]); shapely.prepare(a)
            for o in [o for o in OUT if not o.get("_gone") and o["source"] == "inferred" and id(o) not in _mine and shapely.contains_xy(a, o["x"], o["y"])]: leave(o); n += 1
        for p in q["remove"]:
            for o in [OUT[k] for k in near(p["x"], p["y"], p.get("r", 1.2))]:
                if (o["type"] == p["type"] or o["type"].startswith(p["type"] + "_")) and id(o) not in _mine: leave(o); n += 1  # "bench" means a bench of any kind
    print("not there in the photographs of the modellers:", n)


def lamps():
    for f, n, x, y, k in photo_things("lamp"): add(k or "lamp_glass", x, y, 0, "photo")
    for k, x, y, z in LAMP_AT: add(k, x, y, 0, "photo", z=z)
    for x, y, k, *b in SEEN_LAMP:
        z = deck(x, y, b[2]) if len(b) > 2 else None; o = add(k, x, y, 0, "photo", z=z)
        if b: add("banner", x, y, b[1] - 90, "photo", on=o, color=b[0], text="banner0" if len(b) > 2 else "banner1", z=z)
    LAMPS = ("lamp", "lamp_glass", "lamp_tall", "lamp_crook", "lamp_court", "cobra", "cobra2"); far = lambda x, y, d: not any(OUT[k]["type"] in LAMPS for k in near(x, y, d))
    clifton = lambda x, y: 285 < x < 335 and -230 < y < 480
    for l, w, t in WALKS:
        m = np.median(l, 0); L = length(l)
        if L < 14 or w < 1.2: continue
        side = t.get("footway") == "sidewalk"; ok = lambda x, y: in_campus(x, y) and clear(x, y, .22, .3, .55, .7, .7) and far(x, y, 17.) and S.cls(x, y) not in (5, 13, 14) and not any(np.hypot(x - u, y - v) < r for u, v, r in NOLAMP) and not shown(x, y)
        for x, y, h, a in line_up(l, 24. if side else 22., 7., .55, .22, ok):
            k = "lamp_tall" if clifton(x, y) else "lamp_glass" if -130 < x < 60 and -110 < y < 110 else "lamp"; o = add(k, x, y, a, "inferred"); o["_walk"] = (h, a, w)
    for name, step, sides, type in ROADLIGHT:                                                                         # tall lights over the public streets
        for l, w, t in strokes([r for r in STREETS if r[2].get("name", "").startswith(name)]):
            for j, (x, y, dx, dy, s) in enumerate(along(l, step, step * .4)):
                sd = sides[j % len(sides)]; n = sd * np.array([dy, -dx]); q = S.edge(S.road, (x, y), n, .75, 12.)
                k = type
                if name == "Clifton Road" and -75 < y < 150: n = n if n[0] < 0 else -n; k = "lamp_crook"; q = S.edge(S.road, (x, y), n, .75, 14.)     # before the hospital tower: posts with a bent arm, all on the west side (euhtower/028, 029, 058)
                if q is None or not S.inside(*q, 4) or S.bld(*q) < .8 or S.trunk(*q) < .7 or not far(*q, 16) or not free(*q, .3): continue
                add(k, *q, head(*-n), "inferred")


def incar(x, y, pad=.25):
    """Is this point inside a parked car?"""
    for k in near(x, y, 2.4):
        o = OUT[k]; w, _, l = CARBOX.get(o["type"], (1.9, 1.5, 4.8)); d = np.array([x - o["x"], y - o["y"]])
        if o["type"] in CARS and abs(d @ vec(o["heading"])) < l / 2 + pad and abs(d @ vec(o["heading"] + 90)) < w / 2 + pad: return True
    return False


def lot_lights():
    """Parking lots: a double light where four bays meet, on the line between two rows; without such a line a single light at the edge of the lot, its arm over the cars."""
    B = np.array([((x0 + (x1 - x0) * t), (y0 + (y1 - y0) * t), h) for (x0, y0), (x1, y1), n, h, _ in ROW for t in (np.arange(n) / max(n - 1, 1))]); f = np.stack([np.sin(np.radians(B[:, 2])), np.cos(np.radians(B[:, 2]))], 1); r = np.stack([f[:, 1], -f[:, 0]], 1); E = np.concatenate([B[:, :2] + f * 2.7, B[:, :2] - f * 2.7]); T = cKDTree(E); C = []
    for i, e in enumerate(E):
        k = [j for j in T.query_ball_point(e, 1.5) if j % len(B) != i % len(B) and abs((E[j] - e) @ r[i % len(B)]) < 1.31 and abs(f[j % len(B)] @ f[i % len(B)]) > .3]
        for j in k: C.append((e + E[j]) / 2 + r[i % len(B)] * 1.3)
    def inbay(p): d = p - B[:, :2]; return bool(((np.abs((d * f).sum(1)) < 2.45) & (np.abs((d * r).sum(1)) < 1.02)).any()) or bool((np.hypot(*(np.array([c[:2] for c in SEEN]) - p).T) < 1.5).any())
    C = [c for c in C if not inbay(c) and S.road(*c) < -.5 and S.trunk(*c) > 1.5 and S.bld(*c) > 2]; far = lambda p, d: not any(OUT[k]["type"].startswith(("lamp", "cobra")) for k in near(*p, d))
    for i, (r_, t) in S.osm["ways"].items():
        if t.get("amenity") != "parking" or t.get("parking") in ("underground", "multi-storey", "rooftop") or len(r_) < 4 or not S.inside(*S.line(i).mean(0)): continue
        P = Polygon(S.line(i)).buffer(0)
        if P.area < 700: continue
        x0, y0, x1, y1 = P.bounds; n = max(1, int(P.area // 1500)); g = [(x, y) for x in np.arange(x0, x1, 27.) for y in np.arange(y0, y1, 27.) if P.contains(Point(x, y)) and S.bld(x, y) > 3] or [(P.representative_point().x, P.representative_point().y)]
        for q in g[:n + 1]:
            q = np.array(q); c = min(C, key=lambda c: np.hypot(*(c - q)), default=None)
            if c is not None and np.hypot(*(c - q)) < 14:
                if far(c, 20): add("cobra2", *c, 0, "inferred")
                continue
            for d, a in sorted((np.hypot(*(p - q)), a) for a in range(0, 360, 15) if (p := S.edge(S.road, q, vec(a), .75, 26.)) is not None):      # the nearest edge that has room
                p = q + d * vec(a)
                if far(p, 20) and S.inside(*p, 4) and S.bld(*p) > 1. and S.trunk(*p) > 1. and S.walk(*p) > .3 and free(*p, .3): add("cobra", *p, a + 180, "inferred"); break


def banners():
    for o in [o for o in OUT if o["type"] in ("lamp", "lamp_glass", "lamp_tall") and "_walk" in o]:
        h, a, w = o["_walk"]; x, y = o["x"], o["y"]
        if (w > 3.2 and RNG.random() < .55) or (o["type"] == "lamp_tall" and RNG.random() < .75): c = ("#0a2560", "#0a2560", "#c98a12", "#dcdcd4")[int(RNG.integers(4))]; add("banner", x, y, h + 90, o["source"], color=c, text=("banner0", "banner1")[int(RNG.integers(2))], on=o)
    for o in OUT: o.pop("_walk", None)


# ---- photographs with a solved camera --------------------------------------------------------------------------------------------------
_photo = None
def photo_things(kind):
    """Feet of things marked in photographs (sitedata.PHOTO) carried to the ground through the solved cameras."""
    global _photo
    if _photo is None:
        _photo = []; sys.path.insert(0, os.path.join(ROOT, "tools", "buildings")); import glob
        poses = {}
        for f in sorted(glob.glob(os.path.join(ROOT, "tools", "buildings", "poses", "*.json"))):
            if ".points" not in f: poses.update({k.split("/")[-1]: v for k, v in json.load(open(f)).get("photos", {}).items() if v.get("rms", 99) < poses.get(k.split("/")[-1], dict(rms=99))["rms"]})
        for f, L in PHOTO.items():
            if f not in poses: print("no camera for", f); continue
            v = poses[f]; a, p, r = np.radians([v["head"], v["pitch"], v["roll"]]); F = np.array([np.sin(a) * np.cos(p), np.cos(a) * np.cos(p), np.sin(p)]); R = np.array([np.cos(a), -np.sin(a), 0.]); U = np.cross(R, F); R, U = R * np.cos(r) - U * np.sin(r), R * np.sin(r) + U * np.cos(r); k = v["hpx"] / 2 / np.tan(np.radians(v["fov"]) / 2)
            for type, px, py, variant in L:
                d = F + R * (px - v["w"] * (.5 + v["cx"])) / k - U * (py - v["hpx"] * (.5 + v["cy"])) / k / v["asp"]; t = np.arange(2, 140, .05); q = np.array([v["x"], v["y"], v["h"]]) + t[:, None] * d / np.linalg.norm(d); g = S.height(q[:, 0], q[:, 1]); i = np.nonzero(q[:, 2] < g)[0]
                if len(i): _photo.append((f, type, *q[i[0], :2], variant))
    return [p for p in _photo if p[1] == kind]


# ---- seats, bins, posts and chains -----------------------------------------------------------------------------------------------------
def furniture():
    for f, n, x, y, k in photo_things("bench"): p = push(x, y); add(k or "bench", *p, face(S.walk, *p), "photo")
    for f, n, x, y, k in photo_things("bin"): add("bin", x, y, face(S.walk, x, y), "photo", color=k or "#15171a")
    for t, L in SEEN_BENCH.items(): [add(t, x, y, face(S.walk, x, y), "photo") for x, y in L]
    for x, y, c in SEEN_BIN: add("bin", x, y, face(S.walk, x, y), "photo", color=c, z=deck(x, y, FLOORS["cox"]))
    for t, x, y, h in FIXED: add(t[0] if isinstance(t, tuple) else t, x, y, h, "photo", **(t[1] if isinstance(t, tuple) else {}))
    for i, (line, side) in enumerate(CHAINS): chain(np.array(line, float), side)
    seat = lambda x, y, d: any(OUT[k]["type"].startswith("bench") for k in near(x, y, d)); bins = lambda x, y, d: any(OUT[k]["type"] == "bin" for k in near(x, y, d))
    for l, w, t in WALKS:                                                                                            # benches look at the walk from the lawn side
        if w < 1.7 or t.get("footway") == "sidewalk" and w < 2.4 or length(l) < 25: continue
        ok = lambda x, y: in_campus(x, y) and not quiet(x, y) and S.bld(x, y) < 32 and clear(x, y, .8, .0, 1.2, .9, .5) and not seat(x, y, 19.) and S.cls(x, y) not in (5, 13, 14) and not any(OUT[k]["type"] == "cpost" for k in near(x, y, 2.2)) and abs(S.height(x + 1, y) - S.height(x - 1, y)) + abs(S.height(x, y + 1) - S.height(x, y - 1)) < .26
        for i, (x, y, h, a) in enumerate(line_up(l, 26., 11., .9, .8, ok)):
            k = "bench" if RNG.random() < .72 else "bench_new"; add(k, x, y, h, "inferred")
            if i % 2 == 0:
                b = np.array([x, y]) + vec(a) * 1.75
                if not quiet(*b) and clear(*b, .4, .0, .8, .6, .4) and not bins(*b, 24.): add("bin", *b, h, "inferred", color="#15171a"); c = b + vec(a) * .8; add("bin", *c, h, "inferred", color="#10386e") if RNG.random() < .6 and clear(*c, .3, .0, .8, .6, .4) else None


def chain(rough, side):
    """Posts with a chain along the lawn edge of a walk: the hand-drawn line is pulled to the real edge of the paving."""
    a = along(rough, .5, 0.); E = []
    for x, y, dx, dy, s in a:
        n = side * np.array([dy, -dx]); t = np.arange(-4., 6., .1); v = S.walk(np.array([x, y]) + t[:, None] * n); k = np.nonzero(v < -.35)[0]                                              # across the walk and out on the lawn side
        k = k[np.argmin(np.abs(t[k]))] if len(k) else None; q = S.edge(S.walk, np.array([x, y]) + t[k] * n, n, .22, 6.) if k is not None else None; E.append(q)
    run = []
    def flush(run):
        if len(run) < 6: return
        c = np.array(run); c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4; L = length(c)
        if L < 4: return
        n = max(1, int(round(L / 2.75))); p = along(c, L / n * .99999, 0.); q = [r[:2] for r in p]; prev = None
        for i, (x, y) in enumerate(q):
            good = S.bld(x, y) > .5 and S.trunk(x, y) > .35 and S.road(x, y) > .3 and S.walk(x, y) > .08
            if good:
                b = q[i + 1] if i + 1 < len(q) else q[i - 1]; add("cpost", x, y, head(*(b - q[i])), "photo" if side else "inferred")
                if prev is not None: m = (prev + q[i]) / 2; d = q[i] - prev; add("chain", *m, head(*d) - 90, "photo", scale=[round(float(np.hypot(*d)) / 2.6, 3), 1.])
            prev = q[i] if good else None
    for q in E:
        if q is None or run and np.hypot(*(q - run[-1])) > 1.3: flush(run); run = []
        if q is not None: run.append(q)
    flush(run)


# ---- signs -----------------------------------------------------------------------------------------------------------------------------
def signs():
    pts = [(np.array([x, y]), np.array([dx, dy]), w) for l, w, t in WALKS if w > 1.3 for x, y, dx, dy, s in along(l, 2.5)]; T = cKDTree([p[0] for p in pts]); doors = [np.array(p) for p, t in [q for k in ("yes", "main") for q in S.node("entrance", k)]]
    for i, (name, addr, way) in enumerate(ATLAS["build"]):
        if name in SIGN_AT: [add(k, x, y, face(S.walk, x, y) if h is None else h, "photo", text=f"b{i}", name=name) for k, x, y, h in SIGN_AT[name]]; continue
        if not way or way not in S.osm["ways"]: continue
        P = Polygon(S.line(way)); c = np.array(P.centroid.coords[0]); best = (-1e9,)
        if not S.inside(*c, 5): continue
        for j in T.query_ball_point(c, np.sqrt(P.area) * .9 + 32):
            p, d, w = pts[j]; b = P.distance(Point(p))
            if b < 2 or b > 24: continue
            for sd in (1, -1):
                n = sd * np.array([d[1], -d[0]])
                if np.dot(n, np.array(P.exterior.interpolate(P.exterior.project(Point(p))).coords[0]) - p) < 0: continue
                q = S.edge(S.walk, p, n, 1.25, 6.)
                if q is None or not clear(*q, .85, .2, .8, .8, .5) or P.distance(Point(q)) > 15 or shown(*q): continue
                s = min(w, 5) * 1.2 - abs(b - 9) * .25 - min([np.hypot(*(q - e)) for e in doors] + [30]) * .12 - S.road(*q) * .06
                if s > best[0]: best = (s, q, head(*-n))
        if len(best) == 3: k = "sign_beige" if i % 5 == 2 or best[1][0] > 240 else "sign_building"; add(k, *best[1], best[2], "inferred", text=f"b{i}", name=name)
    for x, y, k in WAYSIGNS:
        p = push(x, y, .9, .9); add(k, *p, face(S.walk, *p), "inferred") if S.bld(*p) > .8 and free(*p, .5) and not shown(*p) else None


def streets():
    """Street name blades, stop signs, speed limits, warnings at crossings, hydrants."""
    short = {}
    for s in ATLAS["streets"]: short[s] = ATLAS["streets"].index(s)
    def key(n):
        n = re.sub(r"\b(Northeast|NE)\b", "", n or "").strip(); n = n.replace("Road", "Rd").replace("Drive", "Dr").replace("Circle", "Cir").replace("Street", "St").replace("North Decatur", "N Decatur").replace("South Kilgo", "S Kilgo").replace("North Kilgo", "Kilgo"); return short.get(n)
    use = {}
    for l, w, t, i in STREETS:
        r, _ = S.osm["ways"][i]
        for j, n in enumerate(r):
            if n in S.osm["ids"]: use.setdefault(n, []).append((i, j, len(r), t, w))
    ring = {n: t["highway"] in ("secondary", "tertiary") for r, t in S.osm["ways"].values() if t.get("junction") in ("roundabout", "circular") and t.get("highway") for n in r}                          # nodes of roundabouts: is it one of a public street?
    def away(i, j):
        """A street from its junction outwards; a very short way goes on with the next one of the same name."""
        c = S.line(i); c = c if j == 0 else c[::-1]; r, t = S.osm["ways"][i]
        for i2, j2, k2, t2, w2 in use.get(r[-1] if j == 0 else r[0], []) if length(c) < 26 else []:
            if i2 != i and j2 in (0, k2 - 1) and t2.get("name") == t.get("name") and t2.get("oneway") == t.get("oneway"): d = S.line(i2); return np.vstack([c, (d if j2 == 0 else d[::-1])[1:]])
        return c
    major = ("secondary", "tertiary", "secondary_link"); xy = lambda n: S.osm["xy"][S.osm["ids"][n]]; sig = [np.array(p) for p, t in S.node("highway", "traffic_signals")]; named = [np.zeros(2) - 1e4]; stops = 0
    for n, u in use.items():
        p = xy(n); names = {key(t.get("name")) for i, j, k, t, w in u} - {None}
        if not S.inside(*p, 8): continue
        if len(names) > 1 and min(np.hypot(*(p - q)) for q in named) > 26:
            for a in (45, 135, 225, 315):
                q = S.edge(S.road, p, vec(a), 1.1, 22.)
                if q is not None and clear(*q, .2, None, .7, .8, .5):
                    a, b = sorted(names)[:2]; d = {}
                    for i, j, k, t, w in u: c = S.line(i); m = c[min(j + 1, k - 1)] - c[max(j - 1, 0)]; d.setdefault(key(t.get("name")), head(*m))
                    add("sign_street", *q, d.get(a, 0) - 90, "inferred", text=f"st{a}", text2=f"st{b}"); named.append(p); break
        if min([np.hypot(*(p - q)) for q in sig] + [99]) < 26: continue
        big = [w for i, j, k, t, w in u if t["highway"] in major and 0 < j < k - 1] or [w for i, j, k, t, w in u if 0 < j < k - 1 and t["highway"] != "service"]
        for i, j, k, t, w in u:                                                                                     # a street that ends at a bigger one: stop sign on its right; one that leads into a roundabout: yield sign
            one = t.get("oneway"); comes = one in (None, "no") or (one == "yes") == (j > 0); yields = ring.get(n)
            if 0 < j < k - 1 or t.get("junction") or not comes or yields is False or not yields and (not big or t["highway"] in major): continue
            kind = "sign_yield" if yields else "sign_stop"; q = along(away(i, j), 1., 0.); q = q[(q[:, 4] > (max(big) / 2 + 2.2 if big else 5.)) & (q[:, 4] < 24)]
            for x, y, dx, dy, s in q[:9]:
                a = S.edge(S.road, (x, y), np.array([-dy, dx]), .7, 8.)                                                # driving towards the junction, right is on this side
                if a is not None and clear(*a, .2, None, .4, .6, .5) and not any(OUT[m]["type"] == kind for m in near(*a, 15 if yields else 9)): add(kind, *a, head(dx, dy), "inferred"); stops += 1; break
    cars = [(LineString(l), l, w, t) for l, w, t, i in STREETS if t["highway"] != "service"]; [add("hydrant", x, y, face(S.road, x, y), "photo") for x, y in SEEN_HYDRANT]
    for (x, y), t in S.node("highway", "crossing"):
        if t.get("crossing") == "traffic_signals" or min([np.hypot(x - q[0], y - q[1]) for q in sig] + [99]) < 24 or not (t.get("crossing:markings", "") not in ("no", "") or t.get("crossing") in ("zebra", "marked")): continue
        g, l, w, tg = min(cars, key=lambda c: c[0].distance(Point(x, y)))
        if g.distance(Point(x, y)) > 4 or tg["highway"] == "residential" and not in_campus(x, y): continue
        s = g.project(Point(x, y)); a, b = (np.array(g.interpolate(min(max(s + e, 0), g.length)).coords[0]) for e in (-2, 2)); u = (b - a) / max(np.hypot(*(b - a)), 1e-6)
        for sd in (1, -1):
            r = sd * np.array([u[1], -u[0]]); q = S.edge(S.road, np.array([x, y]) - sd * u * 2.6, r, .65, 11.)
            if q is not None and clear(*q, .25, None, .35, .5, .4) and not any(OUT[m]["type"] == "sign_ped" for m in near(*q, 14)) and not any(np.hypot(q[0] - u, q[1] - v) < e for u, v, e in NOPED): add("sign_ped", *q, head(*(-sd * u)), "inferred")
    for g, l, w, t in cars:
        if length(l) < 60: continue
        campus = in_campus(*np.median(l, 0)); big = t["highway"] in major
        for i, (x, y, dx, dy, s) in enumerate(along(l, 105., 30.)):                                                 # hydrants near the kerb
            sd = 1 if (i + int(abs(x))) % 2 else -1; q = S.edge(S.road, (x, y), sd * np.array([dy, -dx]), .55, 12.)
            if q is not None and clear(*q, .25, None, .3, .8, .5) and not any(OUT[m]["type"] == "hydrant" for m in near(*q, 60)): add("hydrant", *q, face(S.road, *q), "inferred")
        for i, (x, y, dx, dy, s) in enumerate(along(l, 230., 55.)):
            for sd in (1, -1):
                q = S.edge(S.road, (x, y), sd * np.array([dy, -dx]), .8, 12.)
                if q is not None and clear(*q, .25, None, .4, .8, .5) and not quiet(*q) and not any(OUT[m]["type"] == "sign_speed" for m in near(*q, 120)): add("sign_speed", *q, head(*(-sd * np.array([dx, dy]))), "inferred", text="speed35" if big else "speed25")
        if campus and not big:
            for x, y, dx, dy, s in along(l, 58., 22.):
                q = S.edge(S.road, (x, y), np.array([dy, -dx]), .5, 9.)
                if q is not None and clear(*q, .2, None, .25, .6, .4): add("sign_nopark", *q, head(-dx, -dy), "inferred")


def corner(p, need):
    """A pole at a street corner leaves the way to the crossing free."""
    q = aside(p, need, lambda q: S.road(*q) > .4 and S.bld(*q) > .4 and ROOM.step.gap(Point(q), .5)[0] > .45); return np.asarray(p, float) if q is None else q


def signals():
    """Span-wire signals: a steel pole on each corner, one wire per approach side, two heads for every approach, walk signals on the poles."""
    wires = []
    for m, (p, t) in enumerate(S.node("highway", "traffic_signals")):
        p = np.array(p); A = [(h, w) for h, w, i, e in NET.arms(p)]
        A.sort()
        if len(A) < 2: print("signal without arms", p); continue
        C = []; at = {}
        for i in range(len(A)):                                                                                      # corner between two arms
            a, b = A[i][0], A[(i + 1) % len(A)][0]; k = (a + ((b - a) % 360 or 360) / 2) % 360; q = S.edge(S.road, p, vec(k), 1.3, 34.)
            if q is not None and S.bld(*q) > .4 and ((b - a) % 360) < 200: C.append((k, corner(push(*q, 1.), .85))); at[k] = add("sigpole", *C[-1][1], k + 180, "osm")
            elif q is None or ((b - a) % 360) >= 200: q = S.edge(S.road, p, vec(k), 1.3, 34.); q = corner(q, .85) if q is not None else None; (C.append((k, q)), at.update({k: add("sigpole", *q, k + 180, "osm")})) if q is not None and S.bld(*q) > .4 else None
        for h, w in A:                                                                                               # heads hang on the far side of the junction, facing the arm
            far = [c for c in C if np.dot(c[1] - p, vec(h)) < 0]; far = sorted(far, key=lambda c: np.dot(c[1] - p, vec(h + 90)))
            if len(far) < 2: far = sorted(C, key=lambda c: np.dot(c[1] - p, vec(h + 90)))
            if len(far) < 2: continue
            a, b = far[0][1], far[-1][1]; L = np.hypot(*(b - a)); wires.append((at[far[0][0]], at[far[-1][0]])); n = 2 if w < 11 else 3; g = int(min(abs((h - A[0][0] + 180) % 360 - 180), 180 - abs((h - A[0][0] + 180) % 360 - 180)) > 45); d = vec(h - 90)                  # right-hand lanes of drivers coming from arm h
            for j in range(n): c = p + d * (1.7 + j * 3.1) ; s = np.clip(np.dot(c - a, b - a) / L ** 2, .12, .88); q = a + (b - a) * s; add("sighead", *q, h, "inferred", up=round(6.55 - 4 * .35 * s * (1 - s), 2), group=g)
            s = np.clip(np.dot(p + d * (1.7 - 2.2) - a, b - a) / L ** 2, .1, .9); q = a + (b - a) * s; add("lanesign", *q, h, "inferred", up=round(6.5 - 4 * .35 * s * (1 - s), 2)) if w > 9 else None
        for k, q in C: e = corner(push(*(q + vec(k + 180) * .55), .45), .55); add("pedhead", *e, k + 180 + 45, "inferred") if S.bld(*e) > .3 else None
    return wires


# ---- poles and wires -------------------------------------------------------------------------------------------------------------------
def poles():
    """Wooden poles along the public streets (one side), steel transmission poles from OpenStreetMap. Returns wire spans (point, point, kind)."""
    spans = []; ok = lambda q: q is not None and S.inside(*q, 4) and S.bld(*q) > .7 and S.trunk(*q) > .45 and S.road(*q) > .3 and free(*q, .3) and ROOM.foot.gap(Point(q), .8)[0] > .78 and ROOM.step.gap(Point(q), .3)[0] > .28
    for name, step, sd in UTILITY:
        for l, w, t in strokes([r for r in STREETS if r[2].get("name", "").startswith(name)]):
            if length(l) < 60: continue
            prev = None
            for x, y, dx, dy, s in along(l, step, 6.):
                q = None
                for e in (0, 2.5, -2.5, 5, -5, 8, -8, 11):
                    c = S.edge(S.road, (x + dx * e, y + dy * e), sd * np.array([dy, -dx]), .8, 13.)
                    if ok(c): q = c; break
                if q is None or any(np.hypot(q[0] - u, q[1] - v) < r for u, v, r in NOPOLE): prev = None; continue
                o = add("upole", *q, head(dx, dy), "inferred"); (add("transformer", *q, head(dx, dy), "inferred", on=o) if RNG.random() < .3 else None)
                if prev is not None and np.hypot(*(q - prev[0])) < step * 1.7: spans.append((prev[1], o, "wood"))
                prev = (q, o)
    at = {}
    for i, t in S.osm["ntags"].items():
        if t.get("power") == "tower": q = S.osm["xy"][S.osm["ids"][i]]; at[i] = push(*q, 1., .8) if S.inside(*q, 4) else np.array(q)   # the map draws some of them in the carriageway
    done = set(); pole = {}
    for i, (r, t) in S.osm["ways"].items():
        if t.get("power") != "line": continue
        c = [n for n in r if n in S.osm["ids"]]
        for j, n in enumerate(c):
            p = at[n] if n in at else np.array(S.osm["xy"][S.osm["ids"][n]])
            if n in at and n not in done and -1700 < p[0] < 2100 and -1500 < p[1] < 2300:
                a = np.array(S.osm["xy"][S.osm["ids"][c[max(j - 1, 0)]]]); b = np.array(S.osm["xy"][S.osm["ids"][c[min(j + 1, len(c) - 1)]]]); pole[n] = add("pylon", *p, head(*(b - a)), "osm"); done.add(n)
            if j and c[j - 1] in at and n in at: spans.append((c[j - 1], n, "steel"))
    return [(pole.get(a, at[a]), pole.get(b, at[b]), k) if k == "steel" else (a, b, k) for a, b, k in spans]


# ---- sport, fences, stairs -------------------------------------------------------------------------------------------------------------
def panels(line, type, w, source, gap=None):
    """Fence panels of width w end to end along a line, with an opening where a way goes through."""
    c = np.asarray(line, float); F = LineString(c); doors = [shapely.intersection(F, L.g[k]) for L in (ROOM.foot, ROOM.lane) for k in L.near(F, .01)]; doors = [d for d in doors if not d.is_empty]
    for a, b in zip(c[:-1], c[1:]):
        L = np.hypot(*(b - a))
        if L < .6: continue
        n = max(1, int(round(L / w))); u = (b - a) / L
        for i in range(n):
            p = a + u * L * i / n; m = p + u * L / n / 2
            if gap and gap(*m) or any(d.distance(LineString([p, p + u * L / n])) < .8 for d in doors): continue
            add(type, *p, head(*u) - 90, source, scale=[round(L / n / w, 3), 1.], tilt=1)


def sport():
    for t, x, y, h, top in FIELDLIGHTS: add(t, x, y, h, "lidar", scale=[1., round(top / (24. if t == "tracklight" else 18. if t == "fieldlight" else 10.7), 3)])
    for x, y, h in GOALS: add("goal", x, y, h, "aerial")
    for x, y, c in PITS: add("vaultpit", x, y, 0, "aerial", color=c)
    for i, t, p in S.poly(lambda t: t.get("leisure") == "pitch" and t.get("sport") == "tennis"): c = p.centroid; add("tennisnet", c.x, c.y, 0, "osm")
    N = TENNIS
    for line in N["run"]: panels(line, "fence_tennis", 3.05, "aerial")
    for a, m, y, b, g in N["notch"]:
        for p, q, k in (((a, 329.45), (m, y), 0), ((m, y), (b, 329.45), 1)):           # the gate is beside the run, its leaf stands open into the court (-Z)
            d = np.subtract(q, p); t = ("fence_tgateb", "fence_tgate")[k] if k == g else "fence_tennis"; add(t, *p, head(*d) - 90, "photo", scale=[round(float(np.hypot(*d)) / (2.33 if k == g else 3.05), 3), 1.], tilt=1)
    for line in N["low"]: panels(line, "fence_screen", 3.05, "photo")
    for x, y, h in N["umpire"]: add("umpire", x, y, h, "photo")
    for x, y, h in N["bench"]: add("bench_arm", x, y, h, "photo")
    for x, y, h, c in N["bin"]: add("bin", x, y, h, "photo", color=c)
    for x, y, h in BLEACHERS: add("bleacher", x, y, h, "aerial")
    panels(TRACK_FENCE, "fence_low", 3.05, "inferred", lambda x, y: S.road(x, y) < .4 or S.bld(x, y) < .4 or S.trunk(x, y) < .3)
    for i, t, p in S.poly(lambda t: t.get("power") == "substation"):
        if p.distance(Point(582, 62)) < 1: continue          # behind the North Decatur Building: it stands between walls of stucco that its model has (centre_substation.py)
        g = p.exterior.simplify(.3); panels(np.array(g.coords), "fence_sub", 3.05, "osm", lambda x, y: S.bld(x, y) < .2 or S.road(x, y) < -1.5)
    for i, (r, t) in S.osm["ways"].items():
        if t.get("barrier") == "fence" and S.inside(*S.line(i).mean(0)): panels(S.line(i), "fence_low", 3.05, "osm")


def stairs():
    """Pipe handrails on both sides of the outdoor stairs that the ground draws, one more in the middle of wide ones. Up to three risers need none.
    As soon as tools/ground/publish.py has handed over the built stairs (tools/ground/pieces.py) they bring rails of their own, and nothing is left to do here."""
    if glob.glob(os.path.join(ROOT, ".cache", "buildings", "ground-*.npz")): print("  the stairs of the ground have rails of their own"); return
    drawn = [r for r in pickle.load(open(os.path.join(ROOT, ".cache", "ground", "stairs.pkl"), "rb"))["stairs"] if sum(f["n"] for f in r["flights"]) > 3]; real = {r["way"] for r in drawn}; there = unary_union([LineString(np.asarray(r["axis"])[:, :2]).buffer(r["w"] / 2 + .6, cap_style="flat") for r in drawn]); shapely.prepare(there)
    W = [r for r in S.W if not r["road"] and not r["hidden"] and r["tags"].get("indoor") != "yes" and len(r["line"]) > 1]; T = shapely.STRtree([LineString(np.asarray(r["line"])[:, :2]) for r in W])
    def crossed(u, v, way, off):
        """Does somebody walk through here: on another way, or round the turn of this one?"""
        g = LineString([u, v]); return any(W[k]["way"] != way for k in T.query(g, predicate="dwithin", distance=.4)) or bool(off) and any(W[k]["way"] == way for k in T.query(g, predicate="crosses"))
    e = np.linspace(-.4, .4, 17); level = lambda x, y, dx, dy: float(np.mean(S.height(x + dx * e, y + dy * e)))                                        # the slope of a stair, without its treads
    for r in S.W:
        if r["tags"].get("highway") != "steps" or r["tags"].get("indoor") == "yes" or r["way"] in MODEL_RAILS or r["way"] not in real: continue
        l = np.asarray(r["line"])[:, :2]; L = length(l); w = float(np.clip(np.median(r["wid"]) if len(r["wid"]) else r["width"], 1.5, 9))
        if L < 1.2 or not S.inside(*l.mean(0)) or S.bld(*l.mean(0)) < -.3: continue
        drop_ = abs(S.height(*l[0]) - S.height(*l[-1]))
        if drop_ < .35: continue
        n = max(1, int(round(L / 1.5))); a = along(l, L / n * .99999, 0.); z = np.array([level(*q[:4]) for q in a]); steep = np.abs(np.diff(z)) / (L / n) > .10; i, j = 0, len(steep)
        while i < j and not steep[i]: i += 1                                          # where the ground hardly rises there are no steps and no rails
        while j > i and not steep[j - 1]: j -= 1
        while i < j and S.bld(a[i][0] - a[i][2] * 1.5, a[i][1] - a[i][3] * 1.5) < .1: i += 1      # a rail that runs at a wall ends 1.5 m before it, so that one can step aside
        while j > i and S.bld(a[j][0] + a[j][2] * 1.5, a[j][1] + a[j][3] * 1.5) < .1: j -= 1
        if i == j: continue
        g = LineString(a[i:j + 1, :2]); k = [k for k in ROOM.step.near(g, .01) if ROOM.rise[k] > .5]
        if k: print("  the map draws a stair over a wall, no rails:", np.round(l.mean(0), 1), "rise", round(float(ROOM.rise[k].max()), 1)); continue
        for off in ([-w / 2 + .12, w / 2 - .12] + ([0.] if w > 4.5 else [])):
            p = np.array([[x + dy * off, y - dx * off] for x, y, dx, dy, s in a[i:j + 1]])
            for u, v, e0, e1 in zip(p[:-1], p[1:], a[i:j], a[i + 1:j + 1]):
                if e0[2] * e1[2] + e0[3] * e1[3] < .85: continue                       # the landing where a stair turns: a straight piece would cut the corner
                d = v - u; k = np.hypot(*d); z0, z1 = level(*u, *(d / k)), level(*v, *(d / k))
                if abs(z1 - z0) < .75 * k and there.contains(Point((u + v) / 2)) and not crossed(u, v, r["way"], off): add("rail", *u, head(*d) - 90, "osm", scale=[round(k / 1.5, 3), 1.], tilt=2, slope=round((z1 - z0) / k, 3), z=round(z0, 3))


# ---- places to sit and eat -------------------------------------------------------------------------------------------------------------
_SHOWN = unary_union([Polygon(p).buffer(4) for p in SEEN_ALL]); shapely.prepare(_SHOWN); shown = lambda x, y: bool(shapely.contains_xy(_SHOWN, x, y))
quiet = lambda x, y: shown(x, y) or any(np.hypot(x - u, y - v) < r for u, v, r in QUIET)
def deck(x, y, z):
    """z when a building model has a floor of that height at x, y (a terrace above lower ground), else None."""
    return z if any(abs(v - z) < .04 for v in FLOOR.at(x, y)) else None


def plazas():
    """Places that photographs with a solved camera show in detail: the plaza of the Pitts library, Asbury Circle, McDonough Plaza."""
    for x, y in PITTS["bollard"]: add("bollard", x, y, 0, "photo", scale=[1.07, 1.07])
    for x, y, h in PITTS["pot"]: add("pot_stone", x, y, h, "photo")
    for x, y, b in PITTS["lamp"]: z = deck(x, y, PITTS["floor"]); o = add("pedestal", x, y, 53, "photo", z=z); l = add("lamp_glass", x, y, 0, "photo", on=o, up=.45, z=z); add("banner", x, y, 53, "photo", on=l, color="#0a2560", text="banner0", up=.45, z=z) if b else None
    for x, y in PITTS["wall_lamp"]: add("lamp_glass", x, y, 0, "photo", z=deck(x, y, PITTS["floor"]))
    for x, y, h in PITTS["rack"]:
        o = add("boa", x, y, h, "photo", scale=[.8, .96])
        for i in (-1, 1): add("bike" if i > 0 else "bike_step", *(np.array([x, y]) + vec(h + 90) * i * .33), h + 4 * i, "inferred", on=o, color=BIKES[3 + i])
    for x, y in PITTS["umbrella"]: add("umbrella_square", x, y, 53, "photo", color="#efede5", z=deck(x, y, PITTS["floor"]))
    for x, y, h in ASBURY["dash"]: add("dash_blue", x, y, h, "photo", tilt=1)
    for x, y, h in ASBURY["grate"]: add("grate", x, y, h, "photo", tilt=1)
    for x, y, k in ASBURY["manhole"]: add("manhole", x, y, 0, "photo", tilt=1, scale=[k, 1.] if k < 1 else None)
    for x, y, c in ASBURY["bin"]: add("bin", x, y, face(S.walk, x, y), "photo", color=c)
    for x, y, c in ASBURY["lamp"]: o = add("lamp", x, y, 0, "photo"); add("banner", x, y, 60, "photo", on=o, color=c, text="banner1")
    for t, x, y, h in ASBURY["chalk"]: add(t, x, y, h, "inferred", tilt=1)
    p, h, L = WORD
    for t, s in L: add(t, *(np.array(p) + vec(h + 90) * s + vec(h) * .87), h, "photo", tilt=1)
    for t, x, y, h, *k in SINGLE: add(t, x, y, h, "photo", text=k[0] if k else None)
    for x, y, h, s, k in STONES: add("stone_" + "abc"[k], x, y, h, "photo", tilt=1, scale=[s, round(s * (.86 + .05 * (h % 7)), 2)])
    for z, L in PAIS + COURT + TERRACE:
        o = None
        for t, x, y, h, c, *own in L:
            up = deck(x, y, own[0] if own else z)
            if up is None and abs(z - S.height(x, y)) > .3: print(f"  no floor at {z} m yet: {t} ({x}, {y}) left out"); continue
            k = add(t, x, y, h, "lidar" if own else "photo", on=o if o is not None and t.startswith("chair") else None, color=c, z=up, _seen=1); o = o or k
    for line in PICKET: panels(line, "fence_picket", 2.44, "photo")
    oxford(); village()


def oxford():
    """The two sides of the Oxford Road Building."""
    O = OXFORD
    for x, y in O["lamp"]: add("lamp_tall", x, y, 46, "photo", scale=[1.08, 1.08])
    for x, y, h in O["lamp_banner"]: o = add("lamp_tall", x, y, 46, "photo", scale=[1.08, 1.08]); add("banner", x, y, h, "photo", on=o, color="#0a2560", text="banner0", up=.65)
    for k, t in dict(phone="phone", hydrant="hydrant", nopark="sign_nopark", bench="bench").items():
        for x, y, h in O[k]: add(t, x, y, h, "photo")
    for x, y, h in O["sign"]:
        i = next((i for i, b in enumerate(ATLAS["build"]) if b[0] == "Oxford Road Building"), None)
        if i is not None: add("sign_building", x, y, h, "photo", text=f"b{i}", name="Oxford Road Building")
    for x, y, h, c in O["bin"]: add("bin", x, y, h, "photo", color=c)
    for x, y in O["dome"]: add("vent", x, y, 0, "photo", scale=[.65, .44])
    row = len(OUT)
    for x, y, h, n in O["rack"]:
        o = add("boa", x, y, h, "photo"); o["_row"] = row
        for i in range(n): add(("bike", "bike_step", "bike_trail")[i], *(np.array([x, y]) + vec(h + 90) * (-.5 + .5 * i)), h + 180 * (i % 2) + 3 * i, "photo", on=o, color=BIKES[(3 * i + n + 2) % len(BIKES)])


def village():
    """Emory Village: before the corner building, and the stone sign opposite the main gate."""
    V = VILLAGE; [add("bollard", x, y, 0, "photo") for x, y in V["bollard"]]; [add("bin", x, y, face(S.walk, x, y), "photo", color="#15171a") for x, y in V["bin"]]
    for x, y, h in V["lamp"]: add("lamp_crook", x, y, h, "photo")
    for k, t in (("give_way", "sign_yield"), ("ped", "sign_ped")): [add(t, *push(x, y, .4), h, "photo") for x, y, h in V[k]]
    for x, y, h in V["sign"]:                                                          # its wall is bent (village.py): bark and flowers follow the front
        if not any(b["bbox"][0] < x < b["bbox"][3] and b["bbox"][2] < -y < b["bbox"][5] for b in json.load(open(os.path.join(ROOT, "public", "assets", "buildings", "buildings.json"), encoding="utf8"))): add("sign_village", x, y, h, "photo", name="Emory Village")   # else the building models bring one
        f, r = vec(h), vec(h + 90); at = lambda s, d: np.array([x, y]) + r * (5.7 + d) * np.sin(s / 5.7) + f * ((5.7 + d) * np.cos(s / 5.7) - 5.7)
        for s in (-2.9, -2.0, -1.1, -.2, .7, 1.6, 2.5): q = at(s, .45); w = min(.85, S.road(*q) - .12); add("mulchring", *q, 40 * s, "photo", tilt=1, scale=[round(2 * w, 2), 1.]) if w > .3 else None
        for i, s in enumerate(np.arange(-1.25, 2.4, .42)): q = at(s, .34 + .10 * (i % 2)); add("flowers", *q, 130 * i, "photo", color=("#d9ab2c", "#e8e4da", "#5a3f8e", "#d9ab2c")[i % 4]) if S.road(*q) > .45 else None


PAVED = lambda p: S.cls(*p) in (1, 2, 3, 6, 7, 8, 12, 17, 18, 19)
def cafe(kind, x, y, h=0., source="photo", z=None, shade=None):
    """A table with its chairs; z = height of the terrace they stand on, shade = where the foot of an umbrella beside the table stands."""
    t, c, n, u, col, r = CAFE[kind]; p = np.array([x, y]); g = np.random.default_rng(int(abs(x * 97 + y * 13)))
    if z is None and S.bld(x, y) < .5: return
    k = RNG.integers(n - 1, n + 1) if n > 2 else n; a0 = h + RNG.uniform(-6, 6); seats = [(a := a0 + i * 360 / n, vec(a) * r * RNG.uniform(.95, 1.15), a + 180 + RNG.normal(0, 14)) for i in range(k)]; wide = r * 1.1 + .32
    q = aside(p, wide + .9, (lambda q: free(*q, wide - .35) and all(deck(*(q + vec(a) * wide), z) is not None for a in range(0, 360, 30))) if z is not None else lambda q: S.bld(*q) > min(S.bld(*p), wide + .1) and S.trunk(*q) > min(S.trunk(*p), .9) and (PAVED(q) or not PAVED(p) and S.road(*q) > min(S.road(*p), wide + .5)) and ROOM.step.gap(Point(q), wide + .1)[0] > wide + .05 and free(*q, wide - .35 if source == "photo" else wide - .2), 1.2 if source == "photo" else 4.)
    if q is None: print("  no room for a table beside the way:", kind, p, source); return
    if np.hypot(*(q - p)) > .05: print("  table moved off the way:", kind, p, "->", np.round(q, 1))
    o = add(t, *q, h, source, z=z); [add(c, *(q + d), b, source, color=col, on=o, z=z) for a, d, b in seats]
    if u: add("umbrella_shut" if g.random() < .2 else "umbrella", *q, h, source, color=u, on=o, z=z)
    if shade: add("umbrella", *(q + shade), h, source, color="#0a3a30", on=o, z=z)


def cafes():
    for kind, L in TABLES.items(): [cafe(kind, x, y, float(RNG.uniform(0, 90)), s, deck(x, y, FLOORS[kind]) if kind in FLOORS else None, *more) for x, y, s, *more in L]
    for i, t, p in S.poly(lambda t: t.get("leisure") == "outdoor_seating"):
        x0, y0, x1, y1 = p.bounds; c = p.centroid; kind = "teak" if c.x < -180 and c.y > -100 else "square"; k = 0
        for x in np.arange(x0 + 1.4, x1, 3.3):
            for y in np.arange(y0 + 1.4, y1, 3.3):
                if p.buffer(-.9).contains(Point(x, y)) and not quiet(x, y) and S.trunk(x, y) > .8 and free(x, y, 1.) and RNG.random() < .75 and k < 9: cafe(kind, x, y, float(RNG.uniform(0, 90)), "osm"); k += 1


# ---- cars ------------------------------------------------------------------------------------------------------------------------------
MODELS = [("csuv", .25), ("sedan", .27), ("lsuv", .11), ("ev", .11), ("hatch", .09), ("pickup", .08), ("minivan", .06), ("van", .03)]
PAINT = [("#e4e5e2", .25, 0), ("#0c0d0f", .20, 1), ("#54585c", .17, 1), ("#a5a9ab", .13, 1), ("#14305c", .08, 1), ("#6e0c10", .06, 1), ("#2a2d31", .04, 1), ("#8a7c68", .02, 1), ("#23372b", .015, 1), ("#3d6f9a", .015, 1), ("#b8bdb9", .01, 0), ("#4b1a12", .01, 1)]
ROWS = []; AERIAL = photo()


HARD = dict(inferred=(3, 6, 17, 18, 19), aerial=(1, 2, 3, 6, 7, 17, 18, 19)); CARBOX = {k: v["box"] for k, v in json.load(open(os.path.join(ROOT, ".cache", "props", "types.json")))["meta"].items() if v.get("car") and "box" in v}
def paved(p, h, m, source):
    """Share of the floor under a car that the ground shows as asphalt or gravel (or, where the photo shows a car, concrete and brick)."""
    w, _, l = CARBOX.get(m, (1.9, 1.5, 4.8)); return np.mean([S.cls(*(p + vec(h) * l * .47 * a + vec(h + 90) * w * .46 * b)) in HARD[source] for a in (-1, -.5, 0, .5, 1) for b in (-1, 0, 1)])
def settle(p, h, m, source):
    """The nearest place where a car stands wholly on the pavement, not half on a kerb, and leaves walks, crossings and lanes free; or None."""
    w, _, l = CARBOX.get(m, (1.9, 1.5, 4.8)); f, r = vec(h), vec(h + 90); rim = [f * a * l / 2 + r * b * w / 2 for a in (-1, -.5, 0, .5, 1) for b in (-1, 1)]
    for t, s in sorted(((t, s) for t in np.arange(-2.7, 2.71, .3) for s in (0, -.4, .4, -.8, .8, *((-1.2, 1.2, -1.6, 1.6) if source == "aerial" else ()))), key=lambda k: abs(k[0]) + 1.6 * abs(k[1])):
        q = p + f * t + r * s
        if paved(q, h, m, source) <= .93: continue
        e = np.array([S.road(*(q + d)) for d in rim])
        if not ((e < -.04).all() or (e > .12).all()): continue
        g = Polygon([q + f * a * l / 2 + r * b * w / 2 for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))])
        if ROOM.foot.gap(g, 1.25)[0] >= 1.2 and ROOM.lane.gap(g, .8)[0] >= .75 and ROOM.step.gap(g, .15)[0] >= .12: return q
    return None


def car(x, y, h, source, model=None, paint=None, jit=1.):
    m = model or RNG.choice([a for a, _ in MODELS], p=np.array([b for _, b in MODELS]) / sum(b for _, b in MODELS)); c = paint
    if c is None: i = int(RNG.choice(len(PAINT), p=np.array([p[1] for p in PAINT]) / sum(p[1] for p in PAINT))); c, metal = PAINT[i][0], PAINT[i][2]
    else: metal = next((p[2] for p in PAINT if p[0] == c), 1)
    if m == "van" and paint is None: c, metal = "#e4e5e2", 0
    if RNG.random() < .16 and jit: h += 180                                                                          # backed in
    p = np.array([x, y]) + vec(h) * RNG.normal(0, .16) * jit + vec(h + 90) * RNG.normal(0, .07) * jit; h += RNG.normal(0, .9) * jit
    p = settle(p, h, str(m), source)
    if p is None: return None
    if S.bld(*p) < .9 or not S.inside(*p, 4) or any(OUT[k]["type"] in CARS for k in near(*p, .4)): return None
    w, _, l = CARBOX.get(str(m), (1.9, 1.5, 4.8))
    for k in near(*p, 3.2):                                                                                          # nobody parks on a post
        d = np.array([OUT[k]["x"], OUT[k]["y"]]) - p
        if OUT[k]["type"] not in ("manhole", "handhole", "footing", *CARS) and abs(d @ vec(h)) < l / 2 + .2 and abs(d @ vec(h + 90)) < w / 2 + .2: return None
    return add(str(m), *p, h, source, color=c, metal=int(metal), text=f"plate{int(RNG.integers(3))}", tilt=1)
CARS = {a for a, _ in MODELS} | {"cart", "bus"}
SIZE.update({k: 1.3 for k in CARS})


def shade(x, y):
    """Colour class of a car seen in the aerial photo: white, silver, dark, red or blue; None in shadow."""
    a = np.radians(np.arange(8) * 45); q = AERIAL(x + np.r_[0, .5 * np.cos(a)], y + np.r_[0, .5 * np.sin(a)]).mean(0); g = AERIAL(x + 7 * np.cos(a), y + 7 * np.sin(a)).mean(); v = q.mean()
    if g < 95: return None
    if q[0] > q[2] * 1.35 and q[0] > 90: return "#6e0c10"
    if q[2] > q[0] * 1.45 and v > 60: return "#14305c"
    return "#e4e5e2" if v > 205 else "#a5a9ab" if v > 165 else "#54585c" if v > 115 else "#0c0d0f"


def parking():
    seen = [(*c, None) if len(c) == 3 else c for c in SEEN]; T = cKDTree([c[:2] for c in seen]); used = set()
    for (x0, y0), (x1, y1), n, h, fill in ROW:
        for i in range(n):
            t = i / max(n - 1, 1); x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t; ROWS.append((x, y, h)); near_ = [k for k in T.query_ball_point((x, y), 1.45) if k not in used]
            if near_: used.update(near_); car(x, y, h, "aerial", paint=seen[near_[0]][3] or shade(*seen[near_[0]][:2]))
            elif RNG.random() < fill: car(x, y, h, "inferred")
    for k, (x, y, h, c) in enumerate(seen):
        if k not in used: car(x, y, h, "aerial", paint=c or shade(x, y), jit=.4)
    for (x0, y0), (x1, y1), n, h, fill, m, c in FLEET:
        for i in range(n): t = i / max(n - 1, 1); car(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h, "aerial", m, c) if RNG.random() < fill else None
    for x, y, h in CARTS:
        o = [(r, a_, h + g) for r in np.arange(0, 16, .5) for a_ in np.arange(0, 360, 30 if r < 5 else 15) for g in (0, 90, 45, 135)]
        for r, a_, g in o:                                                               # the nearest paved spot off the street with room beside it
            q = np.array([x, y]) + r * vec(a_)
            if paved(q, g, "cart", "aerial") > .97 and S.road(*q) > .9 and S.bld(*q) > 1.1 and S.trunk(*q) > 1.5 and free(*q, 1.1) and ROOM.foot.gap(Point(q), 3.1)[0] > 3. and ROOM.lane.gap(Point(q), 1.9)[0] > 1.8 and ROOM.step.gap(Point(q), 2.1)[0] > 2.: add("cart", *q, g, "inferred", color="#e4e5e2", tilt=1); break
    for x, y, h in ROWS: OUT.append(dict(type="stall", x=round(x, 2), y=round(y, 2), heading=h % 360, source="aerial"))
    k = [i for i in range(len(ROWS)) if i % 9 == 4]                                                                   # permit signs at the head of every ninth bay
    for i in k:
        x, y, h = ROWS[i]; q = np.array([x, y]) + vec(h) * 2.95
        if S.bld(*q) > .3 and free(*q, .2) and S.road(*q) > -.6 and not incar(*q): add("sign_permit", *q, h + 180, "inferred")


# ---- feet ----------------------------------------------------------------------------------------------------------------------------------
KERBSIDE = dict(sign_ped=.22, sign_stop=.22, sign_speed=.22, sign_nopark=.2, sign_shuttle=.3, sign_street=.2, sign_visitor=.25, hydrant=.35, mailbox=.4, cobra=.3, cobra2=.3)
def verge():
    """Posts leave the walks: into the grass or bed beside the kerb or behind the walk, else to the edge of the kerb."""
    n = 0
    for o in OUT:
        r = KERBSIDE.get(o["type"]); p = np.array([o["x"], o["y"]])
        if r is None or o["source"] == "photo" or o.get("_seen") or S.walk(*p) >= r or S.road(*p) > 9: continue
        d = S.road.out(p, 1.); base = p - d * S.road(*p); best = None
        if not o["type"].startswith("cobra"):
            for t in np.arange(.4, 5., .1):
                q = base + d * t
                if S.walk(*q) >= r and S.bld(*q) > r + .25 and S.trunk(*q) > r + .35 and S.road(*q) > .3 and S.sport(*q) > r and not [k for k in near(*q, r) if OUT[k] is not o]: best = q; break
        best = base + d * .45 if best is None else best
        if np.hypot(*(best - p)) > .08: shift(o, best); n += 1
    print(n, "posts moved off the walks")


def offstreet():
    """Nothing taller than a kerb stands in a street: posts go to the nearest place half a metre behind the kerb, and the traffic keeps 0.3 m of air on both sides.
    A car that the aerial photo shows in a lane was driving, so it is not parked there."""
    m = os.path.join(ROOT, ".cache", "props", "types.json")
    if not os.path.exists(m): return
    meta = json.load(open(m))["meta"]; Q = np.concatenate([station(l["p"], np.arange(0, cum(l["p"])[-1], .4)) for l in campus_lanes(S)]); tree = cKDTree(Q); moved = gone = 0
    def gap(p, h, w, d):
        """Nearest lane middle: distance to the outline of a thing of w x d, and the way from there."""
        k = tree.query_ball_point(p, np.hypot(w, d) / 2 + 1.6)
        if not k: return 9., None
        a = np.radians(h); v = Q[k] - p; u = np.abs(v @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])) - (w / 2, d / 2); g = np.hypot(*np.maximum(u, 0).T) + np.minimum(u.max(1), 0); i = int(g.argmin()); return float(g[i]), -v[i] / max(np.hypot(*v[i]), 1e-6)
    for o in list(OUT):
        k = meta.get(o["type"], {}); s = (o.get("scale") or [1, 1])[0]
        if o.get("_gone") or o.get("_on") or o.get("_deck") or o["type"] in ("stall", "gate", "footing") or (k.get("hi") or [0, 0, 0])[1] < .3 or o.get("up") or not S.inside(o["x"], o["y"], 4): continue
        w, d = (k["box"][0] * s, k["box"][2] * s) if k.get("box") else (2 * (k["post"][0] if k.get("post") else .1) * s,) * 2; p = q = np.array([o["x"], o["y"]]); r = min(w, d) / 2; far = tree.query(p)[0]; auto = o["type"] in CARS
        street = not auto and o["type"] not in ("bollard", "ticket") and far < 9 and S.road(*p) < r + .15 and S.cls(*p) == 3
        if not street and gap(p, o["heading"], w, d)[0] >= 1.25: continue
        if street: q = push(*p, r + .5)
        for _ in range(16):
            g, a = gap(q, o["heading"], w, d)
            if g >= 1.25: break
            q = q + a * min(.12, 1.27 - g)
        if g < 1.2 or S.bld(*q) < r + .1 or auto and (np.hypot(*(q - p)) > .7 or paved(q, o["heading"], o["type"], o["source"]) < .9): leave(o); gone += 1; print("  out of the street:", o["type"], p, o["source"], "left out"); continue
        if np.hypot(*(q - p)) < .02: continue
        moved += 1; print("  out of the street:", o["type"], p, o["source"], "->", np.round(q, 1))
        shift(o, q)
    print(moved, "things moved out of a street,", gone, "left out")


def surfaces():
    """Points (x, y, height over the ground) strewn over the finest level of every building model, from the ground to 12 m up. The points of a model are kept until it changes: most do not from one run to the next."""
    out = []; keep = os.path.join(ROOT, ".cache", "props", "surf"); os.makedirs(keep, exist_ok=True); old = {}
    for p in glob.glob(os.path.join(keep, "*.npy")): old[os.path.basename(p).split("@")[0]] = p
    h = os.path.join(ROOT, ".cache", "buildings", "hold.txt"); hold = set(open(h, encoding="utf8").read().split()) if os.path.exists(h) else set()     # models that wait: their stand-ins are drawn
    for f in sorted(glob.glob(os.path.join(ROOT, ".cache", "buildings", "*.npz"))):
        n = os.path.basename(f)[:-4]; st = os.stat(f); p = os.path.join(keep, f"{n}@{int(st.st_mtime)}_{st.st_size}.npy")
        if n.startswith("_") or n in hold: continue
        if old.get(n) == p: out.append(np.load(p)); continue
        rng = np.random.default_rng(zlib.crc32(n.encode())); d = np.load(f, allow_pickle=False); t = d["pos0"][d["idx0"]].astype(float); g = S.height(t[:, :, 0].mean(1), -t[:, :, 2].mean(1)); t = t[(t[:, :, 1].min(1) < g + 17) & (t[:, :, 1].max(1) > g - 4)]    # the ground may move a little before the model does
        k = np.clip(np.ceil(np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2 / .012), 1, 4000).astype(int); i = np.repeat(np.arange(len(t)), k); u, v = rng.random((2, len(i))); m = u + v > 1; u[m], v[m] = 1 - u[m], 1 - v[m]
        q = t[i, 0] + (t[i, 1] - t[i, 0]) * u[:, None] + (t[i, 2] - t[i, 0]) * v[:, None]; q = np.c_[q[:, 0], -q[:, 2], q[:, 1]].astype(np.float32); out.append(q); np.save(p, q)
        if n in old: os.remove(old[n])
    q = np.concatenate(out) if out else np.zeros((0, 3), np.float32); h = q[:, 2] - S.height(q[:, 0], q[:, 1]); m = (h > .25) & (h < 12); return np.c_[q[m, :2], h[m]].astype(np.float32)


def walls():
    """Nothing may stand in a wall of the modelled buildings, whose plans differ a little from the map's, or reach into a bridge or a canopy: such things step aside or go."""
    f = os.path.join(ROOT, "public", "assets", "buildings", "colliders.bin.gz"); m = os.path.join(ROOT, ".cache", "props", "types.json")
    if not os.path.exists(f) or not os.path.exists(m): return
    b = gzip.open(f).read(); nv, ni = struct.unpack("<II", b[:8]); t = np.frombuffer(b, "<f4", nv * 3, 8).reshape(-1, 3).astype(float)[np.frombuffer(b, "<u4", ni, 8 + nv * 12).reshape(-1, 3)]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); l = np.linalg.norm(n, axis=1); t = t[(np.abs(n[:, 1]) < .3 * l) & (l > 1e-6)]
    g = S.height(t[:, :, 0].mean(1), -t[:, :, 2].mean(1)); t = t[(t[:, :, 1].max(1) - g > .5) & (t[:, :, 1].min(1) - g < 2.2)]; P = t[:, :, [0, 2]] * [1, -1]; k = np.argmax([np.hypot(*(P[:, i] - P[:, (i + 1) % 3]).T) for i in range(3)], 0); I = np.arange(len(P)); A, B = P[I, k], P[I, (k + 1) % 3]
    q = np.maximum(1, np.ceil(np.hypot(*(B - A).T) / 2)).astype(int); own = np.repeat(I, q); part = (np.arange(len(own)) - np.repeat(np.cumsum(q) - q, q) + .5) / np.repeat(q, q); tree = cKDTree(A[own] + (B - A)[own] * part[:, None]); meta = json.load(open(m))["meta"]
    U = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, [0, 2]] * [1, -1]; RAYS = np.array([vec(a) for a in np.arange(4., 360, 22.5)])
    def within(c):
        """Is the point inside something solid? Then every ray that leaves it meets the back of a wall first."""
        if S.bld(*c) > 6.: return False
        k = np.unique(own[tree.query_ball_point(c, 40.)])
        if len(k) < 3: return False
        a, e = A[k] - c, B[k] - A[k]; m = 0
        for r in RAYS:
            q = r[0] * e[:, 1] - r[1] * e[:, 0]; ok = np.abs(q) > 1e-9; q = np.where(ok, q, 1.); s_ = (a[:, 0] * e[:, 1] - a[:, 1] * e[:, 0]) / q; u = (a[:, 0] * r[1] - a[:, 1] * r[0]) / q; ok &= (s_ > 0) & (u >= 0) & (u <= 1)
            if not ok.any(): return False
            i = np.nonzero(ok)[0]; i = i[np.argmin(s_[i])]; m += float(U[k[i]] @ r) > 0
        return m >= 13
    def hit(c, h, w, d):
        k = tree.query_ball_point(c, np.hypot(w, d) / 2 + 1.1)
        if within(c): return True
        if not k: return False
        k = np.unique(own[k]); a = np.radians(h); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); p0, p1 = (A[k] - c) @ R, (B[k] - c) @ R; v = p1 - p0; v = np.where(np.abs(v) < 1e-9, 1e-9, v); H = np.array([w / 2, d / 2]); e, f_ = (-H - p0) / v, (H - p0) / v; return bool((np.maximum(np.minimum(e, f_).max(1), 0) < np.minimum(np.maximum(e, f_).min(1), 1)).any())
    F = surfaces(); fine = cKDTree(F[:, :2]) if len(F) else None; solid = hit
    def hit(c, h, w, d, top=2.1):
        """In a wall of the collision model, in any surface of the finest model, or with its head in something."""
        if solid(c, h, w, d): return True
        q = np.array(fine.query_ball_point(c, max(np.hypot(w, d) / 2, .3)) if fine else [], int)
        if not len(q): return False
        r = F[q, :2] - c; m = (np.abs(r @ vec(h + 90)) < w / 2 - .03) & (np.abs(r @ vec(h)) < d / 2 - .03) & (F[q, 2] < min(top, 2.1)); return m.sum() > 2 or top > 2.6 and (F[q, 2] < top + .15).sum() > 2 and bool(((np.abs(r) < .3).all(1) & (F[q, 2] > 2.1) & (F[q, 2] < top + .15)).sum() > 2)
    moved = gone = 0
    for o in list(OUT):
        k = meta.get(o["type"], {}); s = (o.get("scale") or [1, 1])[0]; top = (k.get("box") or [0, 2, 0])[1] if k.get("box") else (k.get("post") or [0, 2])[1]
        if o.get("_gone") or "z" in o or o["type"] in ("gate", "rail", "pier") or not (k.get("box") or k.get("post")): continue
        w, d = (k["box"][0] * s, k["box"][2] * s) if k.get("box") else (2 * k["post"][0] * s,) * 2; p = np.array([o["x"], o["y"]])
        if not hit(p, o["heading"], w, d, top): continue
        for r in np.arange(.1, 1.65, .1):
            c = [q for q in (p + r * vec(a) for a in ((o["heading"], o["heading"] + 180) if o["type"] in CARS else np.arange(0, 360, 22.5))) if not hit(q, o["heading"], w + .1, d + .1, top) and (S.road(*q) > .3 or S.road(*p) < .3) and S.trunk(*q) > .4]
            if c: shift(o, max(c, key=lambda q: S.bld(*q))); moved += 1; break
        else: leave(o); gone += 1
    for o in OUT:                                                                                                     # under a ramp or a footbridge where nobody can stand upright
        if o.get("_gone") or "z" in o or o["type"] == "gate" or o["type"] in LINE or o.get("up", 0) > .2: continue
        u = float(S.height(o["x"], o["y"])) + FLOOR.up(o["x"], o["y"])
        if any(.3 < v - u < 2.2 for v in FLOOR.at(o["x"], o["y"])): print("  under a floor:", o["type"], o["x"], o["y"], o["source"], "left out"); leave(o); gone += 1
    print(moved, "things stepped out of a wall,", gone, "left out")


RANK = dict(photo=0, osm=1, lidar=1, aerial=1, inferred=2)
def aisles(reach=2.2):
    """Everybody can walk: nothing stands closer to the middle of a way than ROOM.need says, on a step or on the coping of a wall, and no two things stand in each other. What does steps aside, up to
    `reach` metres; what finds no place goes. Works of art and things read from photographs stay where they are and are only listed."""
    live = [o for o in OUT if not o.get("_gone")]; shape = {}; count = {}
    for o in live:
        if o["type"] in ("stall", "banner") or o.get("_deck") or flat(o["type"]) or (o.get("up", 0) > .2 and not o["type"].startswith("lamp")): continue
        g = ROOM.shape(o)
        if g is not None: shape[id(o)] = g
    body = [o for o in live if id(o) in shape]; tree = shapely.STRtree([shape[id(o)] for o in body]); top = lambda o: top(o["_on"]) if o.get("_on") else o; rack = ("hoop", "boa"); bike = lambda t: t.startswith("bike") or t in rack; away = []
    def meets(o, g, mine):
        for k in tree.query(g):
            e = body[k]
            if e is o or e.get("_gone") or id(e) in mine or bike(e["type"]) and bike(o["type"]) or e["type"] in LINE and o["type"] in LINE: continue
            if shapely.area(shapely.intersection(shape[id(e)], g)) > .003: return e                                 # the tree finds things near their first place: nobody moves further than `reach`
        for e in away:
            if e is not o and not e.get("_gone") and id(e) not in mine and not (bike(e["type"]) and bike(o["type"])) and shapely.intersects(shape[id(e)], g): return e
        return None
    def why(o, g, q, mine):
        """What is wrong with thing o when its footprint is g."""
        n = ROOM.need(o, g)
        if n:
            if ROOM.foot.gap(g, n)[0] < n - .01: return "way"
            if o["type"] not in ROW_KINDS and ROOM.lane.gap(g, .45)[0] < .44: return "lane"
        if o["type"] not in LINE and "z" not in o:                                                                    # on a terrace of a building the ground below does not matter
            if ROOM.step.gap(g, .06)[0] < .05: return "step"
            if o["type"] not in ROW_KINDS and FLOOR.up(*q) > .3: return "coping"
            if ROOM.walled(g): return "wall"
        return None
    ROWS_ = {}; [ROWS_.setdefault(o["_row"], []).append(o) for o in body if "_row" in o]
    for o in sorted(body, key=lambda o: RANK[o["source"]]):
        if o.get("_gone") or o.get("_on"): continue
        row = [e for e in ROWS_.get(o.get("_row"), [o]) if not e.get("_gone")]; crew = [e for r in row for e in mates(r) if id(e) in shape]; mine = {id(e) for e in crew}; p = np.array([o["x"], o["y"]]); w = None
        for e in mates(o):
            if id(e) not in shape: continue
            w = why(e, shape[id(e)], (e["x"], e["y"]), mine)
            if w: break
            m = meets(e, shape[id(e)], mine)
            if m is not None and (RANK[top(m)["source"]], -shapely.area(shape[id(m)])) <= (RANK[o["source"]], -shapely.area(shape[id(e)])): w = "in a " + m["type"]; break
        if not w: continue
        real = o["source"] == "photo" or o.get("_seen"); to = None                                                                     # half a metre is how well a photograph tells where a thing stands
        if o.get("id") or o["type"] in LINE: print(f"  {w}: {o['type']} {p} {o['source']} stays"); count["stay"] = count.get("stay", 0) + 1; continue
        far = min(reach, .6) if real and o["type"] != "planter" else reach * (2. if o["type"] in ("phone", "pylon", "shelter", "shelter_long", "repair", "mailbox") else 1.)
        def fits(q, some):
            for r in {id(top(e)): top(e) for e in some}.values():                                                    # every table, bench or hoop of the crew on its new place
                x0, y0, x1, y1 = shapely.bounds(shape[id(r)]); ri = min(x1 - x0, y1 - y0) / 2; a = np.array([r["x"], r["y"]]); v = a + (q - p); was = [f(*a) for f in (S.bld, S.road, S.trunk, S.walk, S.bed)]
                if S.bld(*v) < min(was[0] - .02, ri + .15) or S.road(*v) < min(was[1] - .02, ri + .3) or S.trunk(*v) < min(was[2] - .02, ri + .4) or S.walk(*v) < min(was[3] - .02, .05) or S.bed(*v) < min(was[4] - .02, .05) or not S.inside(*v, 3): return False
                if r["type"].startswith("table") and was[3] < 0 and S.walk(*v) > -.3: return False
            for e in some:
                g = shapely.transform(shape[id(e)], lambda c: c + (q - p)); z = (e["x"] + q[0] - p[0], e["y"] + q[1] - p[1])
                if why(e, g, z, mine) or meets(e, g, mine) is not None: return False
            return True
        for some in ([crew] if len(row) == 1 else [crew, [e for e in mates(o) if id(e) in shape]]):                  # the whole row of hoops, else the one that is in the way
            if o["type"] in ROW_KINDS: break
            if len(some) < len(crew): mine = {id(e) for e in some}
            for r in np.arange(.1, (far if some is crew else reach / 2) + .01, .1):
                to = next((q for a in np.arange(0, 360, 15 if r > .5 else 30) if fits(q := p + r * vec(a), some)), None)
                if to is not None: break
            if to is not None: break
        if to is None and (real or o["type"] in ("pylon", "sigpole") or not S.inside(*p, 3)): print(f"  {w}: {o['type']} {p} {o['source']} stays"); count["stay"] = count.get("stay", 0) + 1; continue
        if to is None: leave(o); count["gone"] = count.get("gone", 0) + 1; print(f"  {w}: {o['type']} {p} {o['source']} left out"); continue
        d = to - p; [shift(r, (r["x"] + d[0], r["y"] + d[1])) for r in ([o] if some is not crew else row)]; count["moved"] = count.get("moved", 0) + 1; print(f"  {w}: {o['type']} {p} {o['source']} -> {np.round(to, 1)}" + (f" with {len(row)} in the row" if some is crew and len(row) > 1 else ""))
        for e in some: shape[id(e)] = shapely.transform(shape[id(e)], lambda c: c + d); away.append(e)
    print("room for people:", count)
ROW_KINDS = {a for a, _ in MODELS} | {"cart", "bus"}


def footings():
    """Bare soil round the feet of posts that stand in the lawn, bark round signs and works of art."""
    SOIL = dict(lamp=.62, lamp_glass=.62, lamp_court=.60, lamp_tall=.70, cobra=.95, cobra2=.95, upole=1.05, sigpole=1.0, directory=.55, phone=.95, hydrant=.8); BARK = dict(sign_building=3.0, sign_beige=2.6, statue_dream=5.6)
    for o in list(OUT):
        k = o["type"]; s = SOIL.get(k) or BARK.get(k)
        if o.get("_gone") or not s or S.walk(o["x"], o["y"]) < .12 or S.road(o["x"], o["y"]) < .12 or S.cls(o["x"], o["y"]) not in (0, 4, 5): continue
        OUT.append(dict(type="footing" if k in SOIL else "mulchring", x=o["x"], y=o["y"], heading=round(float(RNG.uniform(0, 360)), 1), source=o["source"], tilt=1, scale=[round(s * float(RNG.uniform(.9, 1.12)), 2), 1.]))


def flush():
    """Covers and gratings lie flush in even ground: where a crease, a kerb or a step runs through one, it moves to the nearest even spot of the same surface.  Bark and bare soil end before the paving."""
    n = dict(moved=0, gone=0); D = S.drawn(); on = Floors(D)
    for o in [o for o in OUT if o["type"] in LID and not o.get("_gone")]:
        o["tilt"] = 1
        if lie(D, on, o)[3] < .003: continue
        p = np.array([o["x"], o["y"]]); kind = S.cls(*p); road = S.road(*p) < -.4
        for r, a in ((r, a) for r in np.arange(.1, 2.41, .1) for a in np.arange(0, 6.2, np.pi / 8)):
            if o["source"] == "photo" and r > .5: break
            q = np.round(p + r * vec(np.degrees(a)), 2)
            if S.cls(*q) != kind or (S.road(*q) < -.4) != road or lie(D, on, dict(o, x=q[0], y=q[1]))[3] > .0025 or any(OUT[j] is not o and not flat(OUT[j]["type"]) and not OUT[j].get("_gone") and np.hypot(OUT[j]["x"] - q[0], OUT[j]["y"] - q[1]) < .55 for j in near(*q, .6)): continue
            o["x"], o["y"] = map(float, q); n["moved"] += 1; break
        else:
            if o["source"] == "inferred": leave(o); n["gone"] += 1
    for o in [o for o in OUT if o["type"] in ("mulchring", "footing") and not o.get("_gone")]:
        gap = 2 * (min(S.walk(o["x"], o["y"]), S.road(o["x"], o["y"])) - .06); k = o["scale"]
        if gap < k[0]: o["scale"] = [round(max(gap, 0.), 2), k[1]]; n["smaller"] = n.get("smaller", 0) + 1
        if o["scale"][0] < (.3 if o["type"] == "footing" else .8): leave(o); n["no room for soil"] = n.get("no room for soil", 0) + 1
    print("covers, bark and soil:", n)


# ---- small things that make a place look used ------------------------------------------------------------------------------------------
def clutter():
    for o in [o for o in OUT if not o.get("_gone") and o["type"] in ("bench", "bench_new", "bench_stone", "table_round", "table_square", "table_teak")]:
        r = RNG.random(); p = np.array([o["x"], o["y"]]); f, s = vec(o["heading"]), vec(o["heading"] + 90); top = {"bench": .435, "bench_new": .435, "bench_stone": .46, "table_round": .74, "table_square": .745, "table_teak": .725}[o["type"]]; table = o["type"].startswith("table")
        if r < .10 and not table: add("bag", *(p + s * RNG.choice([-.5, .5]) - f * .04), o["heading"] + RNG.normal(0, 25), "inferred", on=o, z=o.get("z"), up=top, color=("#1a2740", "#2a2b2e", "#5a1f22", "#3d4a34", "#8a8d8f")[int(RNG.integers(5))])
        elif r < (.42 if table else .17): add("cup", *(p + s * RNG.uniform(-.28, .28) + f * RNG.uniform(-.12, .2)), RNG.uniform(0, 360), "inferred", on=o, z=o.get("z"), up=top)
        elif r < .24: add("books", *(p + s * RNG.uniform(-.2, .2)), o["heading"] + RNG.normal(0, 30), "inferred", on=o, z=o.get("z"), up=top)
    for x, y, h, t in ABOARDS: add("aboard", x, y, h, "inferred", text=t) if S.bld(x, y) > .4 else None
    for l, w, t, i in STREETS:                                                                                        # manholes: near the middle of a lane, every 60 m or so
        if t["highway"] == "service": continue
        for j, (x, y, dx, dy, s) in enumerate(along(l, 63., 17.)): q = np.array([x, y]) + np.array([dy, -dx]) * (1.55 if j % 2 else -1.7); add("manhole", *q, RNG.uniform(0, 360), "inferred", tilt=1) if S.inside(*q, 4) and S.road(*q) < -.7 and free(*q, .3) else None
    for l, w, t in WALKS:                                                                                            # valve boxes and grey service cabinets beside walks, steam vents near buildings
        for j, (x, y, dx, dy, s) in enumerate(along(l, 95., 31.)):
            n = (1 if j % 2 else -1) * np.array([dy, -dx]); q = S.edge(S.walk, (x, y), n, 1.6, 9.)
            if q is None or not in_campus(*q) or not clear(*q, .45, .5, 1., .8, .5): continue
            r = RNG.random(); add("utilbox" if r < .30 else "vent" if r < .55 else "handhole", *q, head(*-n), "inferred")
    T = S.trees[(S.trees[:, 2] > 9) & (S.trees[:, 3] > 3)]; k = RNG.permutation(len(T))                               # leaves raked together under big trees, only shown in autumn
    m = 0
    for i in k:
        x, y, hh, r = T[i]; a = RNG.uniform(0, 360); q = np.array([x, y]) + vec(a) * RNG.uniform(1.3, 2.6)
        if m < 90 and in_campus(*q) and S.cls(*q) in (0, 4) and -330 < x < 320 and -320 < y < 480 and clear(*q, .6, .2, 1., .8, .3) and not any(OUT[j]["type"] == "leafpile" for j in near(*q, 22)): add("leafpile", *q, a, "inferred", season="autumn", scale=[round(float(RNG.uniform(.7, 1.3)), 2), round(float(RNG.uniform(.7, 1.1)), 2)]); m += 1


def pick(L, n, apart, g):
    """n things of a list, chosen by chance, at least `apart` metres from one another."""
    o = []
    for i in g.permutation(len(L)):
        if len(o) < n and all((L[i]["x"] - e["x"]) ** 2 + (L[i]["y"] - e["y"]) ** 2 > apart ** 2 for e in o): o.append(L[i])
    return o


def wall(slug, p, h, reach=6.):
    """A flat piece of plain wall 0.9 m wide and 1.2 m high where a level line from p towards heading h meets a landmark: (x, y, height of the ground at its foot, heading of its normal) or None."""
    f = os.path.join(ROOT, ".cache", "buildings", slug + ".npz")
    if slug not in WALLS:
        if not os.path.exists(f): WALLS[slug] = None
        else: d = np.load(f, allow_pickle=False); i = d["idx0"]; WALLS[slug] = (d["pos0"][i].astype(float), d["em0"][i[:, 0], 0])
    if WALLS[slug] is None: return None
    T, M = WALLS[slug]; p = np.asarray(p, float); near_ = np.hypot(T[:, :, 0].mean(1) - p[0], -T[:, :, 2].mean(1) - p[1]) < 14; T, M = T[near_], M[near_]
    if not len(T): return None
    f, r = vec(h), vec(h + 90); d = np.array([f[0], 0, -f[1]]); A, U, V = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; P = np.cross(d, V); det = (U * P).sum(1); ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); g0 = float(S.height(*p)); hit = []; mat = set(); N = None
    for a in (-.45, -.2, 0, .2, .45):
        for y in (.15, .45, .8, 1.1, 1.35):
            q = p + r * a; s = np.array([q[0], g0 + y, -q[1]]) - A; u = (s * P).sum(1) * inv; Q = np.cross(s, U); v = (d * Q).sum(1) * inv; t = (V * Q).sum(1) * inv; m = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > .02) & (t < reach)
            if not m.any(): return None
            i = np.nonzero(m)[0]; i = i[t[i].argmin()]; hit.append(t[i]); mat.add(int(M[i])); N = np.cross(U[i], V[i])
    if max(hit) - min(hit) > .006 or len(mat) > 1 or MATS[mat.pop()] != "wall": return None
    n = N[[0, 2]] * [1, -1]; n /= max(np.hypot(*n), 1e-9); n = -n if n @ f > 0 else n; w = p + f * hit[12]; foot = w + n * .25; g = float(S.height(*foot)) + FLOOR.up(*foot); return (*w, g, head(*n)) if n @ f < -.985 and abs(g - g0) < .25 else None
WALLS = {}; MATS = {m["id"]: m["kind"] for m in json.load(open(os.path.join(ROOT, "tools", "buildings", "materials.json"), encoding="utf8"))}


def daily():
    """A few small things close to the eye, where people live: what they leave behind, what gardeners and firemen need. Photographs of the campus show such things, but not these very places."""
    g = np.random.default_rng(41); live = lambda *t: [o for o in OUT if not o.get("_gone") and o["type"] in t and in_campus(o["x"], o["y"]) and -330 < o["x"] < 420 and -330 < o["y"] < 520]; n = {}
    def put(t, *a, **k): n[t] = n.get(t, 0) + 1; return add(t, *a, **k)
    for o in pick(live("hoop"), 5, 60, g): put("helmet", o["x"], o["y"], o["heading"] + g.choice([90, -90]) + g.normal(0, 12), "inferred", on=o, up=.86, color=("#d8d8d2", "#1d2430", "#b3341c", "#2f6fa8", "#3a3d40")[n.get("helmet", 0) % 5])
    for o in pick(live("table_round", "table_square", "table_x", "table_teak"), 5, 24, g): put("bottle", *(np.array([o["x"], o["y"]]) + vec(g.uniform(0, 360)) * g.uniform(.12, .26)), g.uniform(0, 360), "inferred", on=o, up={"table_round": .74, "table_teak": .725, "table_x": .74}.get(o["type"], .745), z=o.get("z"), color=("#2f6fa8", "#c9ced2", "#7a1f2b", "#1d2430")[n.get("bottle", 0) % 4])
    for o in pick(live("bench", "bench_new", "kiosk"), 14, 70, g):
        q = np.array([o["x"], o["y"]]) + vec(o["heading"] + g.uniform(-60, 60)) * g.uniform(1.3, 2.4)
        if n.get("paper_loose", 0) < 4 and S.bld(*q) > .6 and S.road(*q) > .4 and free(*q, .2) and ROOM.step.gap(Point(q), .5)[0] > .4: put("paper_loose", *q, g.uniform(0, 360), "inferred", tilt=1)
    rows = {}; [rows.setdefault(o["_row"], []).append(o) for o in live("hoop") if "_row" in o]
    for r in pick([v[-1] for v in rows.values() if len(v) > 2], 9, 55, g):
        v = rows[r["_row"]]; e = np.array([v[-1]["x"] - v[0]["x"], v[-1]["y"] - v[0]["y"]]); q = np.array([r["x"], r["y"]]) + e / max(np.hypot(*e), 1e-6) * 1.0
        if n.get("scooter", 0) < 4 and S.bld(*q) > .8 and S.road(*q) > .7 and S.trunk(*q) > .5 and free(*q, .45) and ROOM.foot.gap(Point(q), 1.)[0] >= 1.: put("scooter", *q, r["heading"] + 90 + g.normal(0, 6), "inferred", color=("#e6e6e2", "#1b1d20", "#4a8f3c", "#d8d8d2")[n.get("scooter", 0)])
    # water bags round trees planted since the lidar flight, three little groups
    T = [t for t in json.load(open(os.path.join(ROOT, "data", "geo", "new_trees.json"), encoding="utf8")) if t["h"] < 5.3 and in_campus(t["x"], t["y"]) and -330 < t["x"] < 420 and -330 < t["y"] < 520 and .8 < S.walk(t["x"], t["y"]) < 6 and S.road(t["x"], t["y"]) > .5 and S.cls(t["x"], t["y"]) in (0, 4, 5)]; D = drawn_trees()
    for a in pick(T, 3, 130, g):
        for t in sorted(T, key=lambda t: (t["x"] - a["x"]) ** 2 + (t["y"] - a["y"]) ** 2)[:3]:
            d, i = D.query((t["x"], t["y"]))
            if d < .8 and np.hypot(t["x"] - a["x"], t["y"] - a["y"]) < 40: put("waterbag", *D.data[i], g.uniform(0, 360), "inferred", tilt=1, color="#4c5f38")
    # valves of the sprinkler mains on the lawn between street and house
    X = [dict(x=x, y=y) for x, y in g.uniform((-300, -300), (380, 480), (9000, 2)) if in_campus(x, y) and 8.5 < S.bld(x, y) < 14 and 1.4 < S.road(x, y) < 14 and S.walk(x, y) > 1.3 and S.cls(x, y) in (0, 4) and S.trunk(x, y) > 1.5 and not quiet(x, y) and free(x, y, 1.) and S.sport(x, y) > 6]
    for p in pick(X, 6, 130, g): put("piv", p["x"], p["y"], face(S.road, p["x"], p["y"]), "inferred")
    # inlets for the fire engine and garden taps, on plain wall beside doors
    L = json.load(open(os.path.join(ROOT, "public", "assets", "buildings", "doors.json"), encoding="utf8")); D_ = [dict(x=d["x"], y=-d["z"], d=d) for d in L if in_campus(d["x"], -d["z"])]
    for t, m, up, lo, hi in (("fdc", 5, .85, 1.6, 6.), ("hosebib", 5, 0., 2.6, 9.)):
        for c in pick(D_, 60, 60 if t == "fdc" else 45, g):
            if n.get(t, 0) >= m: break
            d = c["d"]; h = d["heading"]; slug = d["id"].rsplit("-", 1)[0]
            for a in g.permutation(np.r_[np.arange(lo, hi, .5), -np.arange(lo, hi, .5)]):
                q = np.array([c["x"], c["y"]]) + vec(h) * 1.6 + vec(h + 90) * a; w = wall(slug, q, h + 180, 3.4) if S.cls(*q) not in (5, 13, 14) and free(*q, .8) else None
                if w and w[2] > -40 and abs(w[2] - S.height(*(np.array(w[:2]) + vec(w[3]) * .5))) < .35 and ROOM.foot.gap(Point(w[:2]), .9)[0] >= .8: put(t, w[0], w[1], w[3], "inferred", z=round(w[2] + up, 3)); break
    # marks of the surveyors on the asphalt near a manhole, always blue for water, orange for cables, white for the dig
    for t, o in zip(("spray_blue", "spray_orange", "spray_white"), pick([o for o in live("manhole") if S.cls(o["x"], o["y"]) == 3], 3, 150, g)): q = np.array([o["x"], o["y"]]) + vec(o["heading"]) * 2.2; q = q if S.road(*q) < -.8 else 2 * np.array([o["x"], o["y"]]) - q; put(t, *q, face(S.road, *q) if S.road(*q) < 0 else 0, "inferred", tilt=1)
    # newspaper boxes beside a door of the student center and of the library
    for slug in ("emory-student-center", "woodruff-library"):
        best = (9., None)
        for d in L:
            if not d["id"].startswith(slug): continue
            for a in (*np.arange(1.6, 5., .3), *-np.arange(1.6, 5., .3)):
                for u in (.5, .8, 1.2): q = np.array([d["x"], -d["z"]]) + vec(d["heading"]) * u + vec(d["heading"] + 90) * (a + np.sign(a) * d["w"] / 2); best = min(best, (abs(a) + u, (*q, d["heading"]))) if PAVED(q) and .42 < S.bld(*q) < 1.6 and ROOM.foot.gap(Point(q), 1.2)[0] >= 1.15 and ROOM.step.gap(Point(q), .6)[0] > .5 and free(*q, .5) and not ROOM.walled(Point(q).buffer(.3)) else best
        if best[1]: put("newsbox", *best[1], "inferred")
    # a second sign for the market, on the grass beside McDonough Plaza
    q = min((np.array([x, y]) for x in np.arange(-40, 8, .7) for y in np.arange(276, 330, .7) if S.cls(x, y) in (0, 4) and .5 < S.walk(x, y) < 1. and S.trunk(x, y) > 1. and free(x, y, .7)), key=lambda q: np.hypot(q[0] + 27, q[1] - 291), default=None)
    if q is not None: put("yardsign", *q, face(S.walk, *q) + 20, "inferred")
    print("small things:", n)


# How full the open top floors are (part of the places). Fishburne and Lowergate East as the aerial photograph of October 2025 shows them; it shows the others nearly empty, but was not taken on a working day: a guess between the two
TOPS = {"fishburne": .5, "lowergate-east": .22, "gambrell-deck": .15, "gambrell-parking": .15, "peavine": .25, "887239257": .2}


def decks(share=.25):
    """Cars on the open top floors of the parking decks, as the building models list them (nearest to an even spread, in the order of the list). Nobody walks there."""
    g = np.random.default_rng(77); d = os.path.join(ROOT, ".cache", "buildings"); n = 0; M = [(m, p) for m, p in MODELS if CARBOX.get(m, (0, 0, 9))[2] < 4.95]
    for f in sorted(os.listdir(d)):
        if not f.endswith(".npz") or f.startswith("_"): continue
        L = json.loads(str(np.load(os.path.join(d, f), allow_pickle=False)["meta"])).get("cars") or []; L = L[:int(np.ceil(len(L) * next((v for k, v in TOPS.items() if k in f), share)))] if L and S.inside(L[0][0], L[0][1], 4) else []
        for x, y, z, h in L:
            i = int(g.choice(len(PAINT), p=np.array([p[1] for p in PAINT]) / sum(p[1] for p in PAINT))); m = str(g.choice([a for a, _ in M], p=np.array([b for _, b in M]) / sum(b for _, b in M)))
            o = add(m, x, y, h + g.normal(0, .8), "inferred", color=PAINT[i][0], metal=PAINT[i][2] or None, z=round(float(z), 3)); o["_deck"] = 1; n += 1
    print(n, "cars on parking decks")


def planters():
    for x, y in PLANTERS: add("planter", x, y, RNG.uniform(0, 360), "photo") if S.bld(x, y) > .4 and free(x, y, .4) else None


def main():
    modellers(); osm_things(); plazas(); furniture(); bicycles(); cafes(); planters(); wires = [(a, b, "span") for a, b in signals()]; signs(); streets(); lamps(); banners(); wires += poles(); sport(); stairs(); lot_lights(); parking(); verge(); clutter(); daily(); decks(); offstreet(); aisles(); walls(); unseen(); beside(S, ROOM, FLOOR, OUT, turn); aisles(0.); footings(); flush(); OUT[:] = [o for o in OUT if not o.get("_gone")]; everyday(S, ROOM, FLOOR, OUT)
    for o in OUT:
        for k, v in list(o.items()):
            if k[0] == "_" and k != "_gone": del o[k]
            elif isinstance(v, (np.floating, np.integer)): o[k] = v.item()
    dry = "--dry" in sys.argv
    with open(os.path.join(ROOT, *((".cache", "props", "props_dry.json") if dry else ("data", "geo", "props.json"))), "w", encoding="utf8") as f: f.write("[\n" + ",\n".join(json.dumps(o, ensure_ascii=False) for o in OUT) + "\n]\n")
    end = lambda p: (p["x"], p["y"]) if isinstance(p, dict) else p; wires = [(end(a), end(b), k) for a, b, k in wires if not any(isinstance(p, dict) and p.get("_gone") for p in (a, b))]
    json.dump([[*map(lambda v: round(float(v), 2), (*a, *b)), k] for a, b, k in wires], open(os.path.join(ROOT, ".cache", "props", "wires_dry.json" if dry else "wires.json"), "w"))
    from collections import Counter
    c = Counter((o["type"], o["source"]) for o in OUT); t = {}
    for (a, b), n in c.items(): t.setdefault(a, {})[b] = n
    print(len(OUT), "things,", len(wires), "wire spans"); print("\n".join(f"  {a:14s} {sum(v.values()):5d}  " + "  ".join(f"{k} {n}" for k, n in sorted(v.items())) for a, v in sorted(t.items()))); print(Counter(o["source"] for o in OUT))


if __name__ == "__main__": main()
