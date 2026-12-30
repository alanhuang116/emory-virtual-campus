"""What is known about an ordinary building: the tables in tools/buildings/ordinary (read off photographs), the automatic facts of the packer, and for the rest what is usual for its kind.

    python tools/buildings/gen/table.py way/51310163        everything the generator will use for this building
    python tools/buildings/gen/table.py --list              buildings to generate, nearest to the walks first"""
from __future__ import annotations
import functools, glob, json, os, re, sys, zlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kit import survey
from kit.mesh import ROOT

ORD = os.path.join(ROOT, "tools", "buildings", "ordinary"); FACTS = os.path.join(ROOT, ".cache", "work", "bpack", "facts.json"); INDEX = os.path.join(ROOT, ".cache", "buildings", "index")

#: what is usual: heights of the ground floor and of the storeys above, windows, overhang of a pitched roof, parapet of a flat one, plinth above the floor
SASH = dict(kind="sash", w=1.0, h=1.65, sill=.75, step=3.0, panes="6/6", depth=.09)
KIND = dict(
    house=dict(floor=(3.1, 2.9), window=SASH, overhang=.45, parapet=.14, plinth=-.04, services="house"),
    residence=dict(floor=(3.3, 3.1), window=dict(SASH, w=1.1, h=1.65, sill=.8, step=3.3, panes="1/1", depth=.11), overhang=.6, parapet=.7, plinth=.12),
    office=dict(floor=(4.0, 3.8), window=dict(kind="fixed", w=1.6, h=1.95, sill=.9, step=3.4, panes="2x2", depth=.13), overhang=.8, parapet=.9, plinth=.18),
    classroom=dict(floor=(4.2, 3.9), window=dict(kind="fixed", w=1.8, h=2.1, sill=.9, step=3.6, panes="2x2", depth=.14), overhang=.9, parapet=.9, plinth=.18),
    library=dict(floor=(4.3, 4.0), window=dict(kind="fixed", w=1.6, h=2.2, sill=.9, step=3.4, panes="2x3", depth=.14), overhang=.9, parapet=.9, plinth=.18),
    lab=dict(floor=(4.4, 4.2), window=dict(kind="fixed", w=2.2, h=1.95, sill=1.0, step=3.6, panes="2x1", depth=.14), overhang=.9, parapet=1.1, plinth=.18),
    clinic=dict(floor=(4.3, 4.0), window=dict(kind="fixed", w=1.7, h=1.85, sill=.9, step=3.5, panes="2x1", depth=.12), overhang=1.0, parapet=1.0, plinth=.18),
    hospital=dict(floor=(4.4, 4.0), window=dict(kind="fixed", w=1.8, h=1.8, sill=.95, step=3.6, panes="2x1", depth=.12), overhang=1.0, parapet=1.0, plinth=.18),
    church=dict(floor=(6.0, 3.6), window=dict(kind="fixed", w=1.3, h=3.4, sill=1.3, step=4.2, panes="3x7", depth=.16), overhang=.5, parapet=.6, plinth=.2),
    shop=dict(floor=(4.4, 3.4), window=dict(SASH, w=1.1, h=1.6, sill=.8, step=3.2, panes="1/1"), overhang=.4, parapet=.9, plinth=.35),
    plant=dict(floor=(4.5, 4.0), window=dict(kind="fixed", w=1.5, h=1.0, sill=2.2, step=5.2, panes="3x2", depth=.1), overhang=.3, parapet=.5, plinth=.2),
    parking=dict(floor=(3.1, 3.1), window=None, overhang=0, parapet=1.1, plinth=0))
STYLE = dict(house="house", flats="residence", dorm="residence", office="office", tower="office", lab="lab", deck="parking", shop="shop", hall="church", shed="plant", door="plant")

#: these have a model, a brief or an owner of their own, or do not exist
TAKEN = set("""way/41109061 way/41109063 way/167837145 way/41169867 way/41380318 way/51287336 way/43317371 way/51286211 way/288252107 way/51284602 way/41109070 way/51295534 way/171973383 way/41109068 way/41109064 way/167837153
way/167837151 way/294784067 way/1498123479 way/41109069 relation/1629348 way/41109065 relation/7249634 way/51302619 way/41169860 way/287210916 way/287210917 way/51290398 way/51305052 way/51303656 relation/1629347 way/51300212 way/51294626
way/51304281 way/65956875 way/41169863 way/61494982 relation/1583249 relation/1629346 way/293658372 way/286360476 way/51310984 way/51301581 way/216261215 way/167837141 way/167837152 way/51313299 way/761840928 way/41109062 way/42614607
way/41169862 way/43318133 way/40860286 way/51313252 way/112921497 way/167837142 way/65948344 way/167777685 lidar/5574 lidar/5691 lidar/5510 way/40543943 way/40543944 way/293658371 way/1081976392 way/41169861 way/41169866
way/1118927410 way/167782415 way/190480051 way/167773028 way/1268449466 way/51301588 way/51278051 way/51294612 way/51298368 way/51314173 way/51314329""".split())


def rnd(*k): """A fixed random number 0..1 for these words."""; return zlib.crc32("/".join(map(str, k)).encode()) / 2 ** 32


@functools.lru_cache(None)
def facts(): return json.load(open(FACTS, encoding="utf8"))


@functools.lru_cache(None)
def table():
    """{id: line}. quad.json wins over centre.json, own.json (what I read off the pictures myself while building) over both, houses.json (roofs of the
    ordinary houses, read off the aerial photograph of 2025 and the lidar) over all."""
    T = {}
    for f in sorted(glob.glob(os.path.join(ORD, "*.json")), key=lambda f: {"centre.json": 0, "quad.json": 5, "own.json": 9, "houses.json": 10}.get(os.path.basename(f), 7)):
        for q in json.load(open(f, encoding="utf8")):
            old = T.get(q["id"], {})
            if os.path.basename(f) in ("own.json", "houses.json"): q = {**q, **{k: {**old[k], **q[k]} for k in ("portico", "roof", "window", "plinth") if isinstance(q.get(k), dict) and isinstance(old.get(k), dict)}}
            T[q["id"]] = {**old, **q}
    for k, q in T.items():
        if "#" in k and k not in survey.buildings():  # a part of a building with an outline of its own (key "ring"), the rest is modelled by hand
            from shapely.geometry import Polygon
            survey.buildings()[k] = dict(survey.buildings()[k.split("#")[0]], id=k, name=None, footprint=q["ring"], holes=[], area=Polygon(q["ring"]).area)
        if q.get("like") in T: T[k] = {**{a: b for a, b in T[q["like"]].items() if a in ("wall", "window", "plinth", "roof", "floor")}, **q}
    return T


@functools.lru_cache(None)
def modelled():
    """OSM ids of buildings that somebody has modelled by hand."""
    out = set()
    for f in glob.glob(os.path.join(INDEX, "*.json")):
        try: q = json.load(open(f, encoding="utf8"))
        except (OSError, ValueError): continue
        if not q.get("generated") and q["slug"][:1] != "_" and not q["slug"].startswith("g-"): out |= set(q.get("osm", []))  # a generated one is written first and marked a moment later: two runs side by side took each other's for hand-made
    return out


@functools.lru_cache(None)
def briefed():
    """OSM ids of buildings that a brief in docs/buildings describes (named in a heading or in its osm=[...]): a modeller has them or will have them."""
    out = set(); ID = r"(?:way|relation|lidar)/\d+"
    for f in glob.glob(os.path.join(ROOT, "docs", "buildings", "*.md")):
        if os.path.basename(f) in ("KIT.md", "GROUND_FLOOR.md", "MODELLING.md"): continue
        s = open(f, encoding="utf8").read(); out |= {i for l in s.splitlines() if l.startswith("#") for i in re.findall(ID, l)} | {i for m in re.finditer(r"osm\s*=\s*\[?([^\])]*)", s) for i in re.findall(ID, m[1])}
    return out


def luminance(c): return float(np.dot(np.asarray(c, float), (.2126, .7152, .0722)))


@functools.lru_cache(None)
def usual_rgb():
    """Middle brightness of every wall material over the whole table: a colour read off a picture counts only in comparison with its like."""
    d = {}
    for q in table().values():
        for w in q.get("wall", []):
            if w.get("rgb"): d.setdefault(w["mat"], []).append(luminance(w["rgb"]))
    return {k: float(np.median(v)) for k, v in d.items() if len(v) > 2}


def tint(mat, rgb=None, seed=0.5, base=None):
    """Tint of a wall, 128 = as the shader draws it, ± 127 = ± 20 % brightness. From a photograph where there is one, always with a little of its own."""
    t = 128 if base is None else base
    if rgb is not None and mat in usual_rgb(): t = 128 + (luminance(rgb) / usual_rgb()[mat] - 1) / .2 * 90
    return int(np.clip(t + (seed - .5) * 44, 20, 236))


def spec(bid):
    """Everything about one building in one flat dict."""
    q = dict(table().get(bid, {})); f = facts().get(bid) or {}; b = survey.buildings()[bid]; tags = b.get("tags") or {}; tag = tags.get("building"); use = q.get("use") or ("parking" if tags.get("amenity") == "parking" or tag == "parking" else "house" if tag in ("house", "detached", "bungalow") else STYLE.get(f.get("style"), "office")); k = KIND[use]; s = dict(id=bid, use=use, kind=k, seen=bool(q.get("photo")), facts=f, b=b)
    s["line"] = q; s["name"] = q.get("name") or b.get("name") or f.get("name"); s["sign"] = q.get("sign") if "sign" in q else (s["name"] if use not in ("house", "plant", "shop") and s["name"] else None)
    s["slug"] = slug(bid, s["name"]); s["z0"] = q.get("z0", f.get("floor")); s["floor"] = list(q.get("floor") or k["floor"]); s["floor"] += [k["floor"][1]] if len(s["floor"]) == 1 else []; s["storeys"] = q.get("storeys"); s["window"] = None if k["window"] is None else {**k["window"], **{a: v for a, v in (q.get("window") or {}).items() if v is not None}}
    wall = [dict(w) for w in q.get("wall", [])] or [dict(mat=f.get("wall") or "brick_red", tint=f.get("wallTint"))]
    for w in wall:  # cast concrete in full light is as pale as the smooth one; the board-marked grey is for dark walls only
        if w["mat"] == "concrete_cast" and (use == "parking" or w.get("rgb") and luminance(w["rgb"]) > 185): w["mat"] = "concrete_smooth"
    for i, w in enumerate(wall): w["tint"] = tint(w["mat"], w.get("rgb"), rnd(bid, "wall", i), w.get("tint"))
    s["wall"] = wall; s["garages"] = q.get("garages", True); s["walk"] = q.get("walk"); s["exits"] = q.get("exits", True); s["entrance"] = q.get("entrance", True)
    for a in ("windows", "axes", "bands", "glass", "low", "blank", "parts", "chimney", "stairs", "canopies"): s[a] = q.get(a) or []
    for a in ("portico", "plinth", "corners", "pipes", "gutter", "pilasters", "roof", "eave", "top", "extra", "drop", "note"): s[a] = q.get(a) or ({} if a in ("roof", "plinth") else None)
    D = [dict(d) for d in q.get("doors", [])]
    auto = [dict(kind={"door": "side", "main": "main", "service": "service", "garage": "garage"}.get(d.get("kind"), "side"), at=[d["x"], -d["z"]], side=d["heading"], z=d["y"], w=d.get("w"), auto=True) for d in f.get("doors", [])]
    s["doors"] = D if not s["exits"] or any(d.get("kind") in ("main", "garage") for d in D) else D + [d for d in auto if d["kind"] == "main"] if D else auto; m = next((d for d in s["doors"] if d["kind"] == "main" and d.get("side") is not None), None) or next((d for d in s["doors"] if d.get("side") is not None), None)
    s["heading"] = q.get("front", m["side"] if m else None); return s


def slug(bid, name):
    a = re.sub(r"[^a-z0-9]+", "-", (name or "").lower().encode("ascii", "ignore").decode()).strip("-"); n = bid.split("/")[-1].replace("#", "-"); return f"g-{a[:40].strip('-')}-{n}" if a else f"g-{n}"


# ---------------------------------------------------------------------------------------------- which ones, and in which order
WALKS = [[(35, 20), (82, 111), (128, 190), (150, 260)], [(82, 111), (0, 200), (-40, 290), (-60, 330)], [(-60, 380), (-140, 445), (-290, 450), (-370, 400), (-330, 320)], [(180, -230), (260, 60), (330, 300), (300, 430), (170, 600), (90, 800)], [(-130, -160), (-60, -330), (120, -300), (180, -230)]]


def walks():
    from shapely.geometry import LineString, MultiLineString
    return MultiLineString([LineString(w) for w in WALKS])


def outer(bid):
    """Stands far from the walks and is not large: one simple stage for everything beyond the near one."""
    from shapely.geometry import Polygon
    g = Polygon(survey.buildings()[bid]["footprint"]); return g.area < 1200 and g.distance(walks()) > 160


def wanted(most=None):
    """Core buildings without a model or an owner, nearest to the walks (Quad, Asbury Circle, Cox Hall, Eagle Row, Clifton Road, village) first: [(distance, id)]."""
    from shapely.geometry import Polygon
    W = walks(); T = table(); out = []
    for i, b in survey.buildings().items():
        if i in TAKEN or i in briefed() or i in modelled() or (T.get(i) or {}).get("skip"): continue
        g = Polygon(b["footprint"])
        if not b.get("core") or g.area < 28 or (b.get("tags") or {}).get("building") in ("roof", "bridge"): continue
        out.append((round(g.distance(W), 1) - (25 if i in T else 0), i))
    return sorted(out)[:most]


if __name__ == "__main__":
    if "--list" in sys.argv:
        for n, (d, i) in enumerate(wanted(200)): s = spec(i); print(f"{n:4d} {d:6.0f} m  {i:18s} {s['use']:10s} {'table' if i in table() else '     '}  {(s['name'] or '')[:40]:40s} {s['b']['area']:.0f} m²")
    for i in [a for a in sys.argv[1:] if "/" in a]: s = spec(i); s.pop("b"); s.pop("facts"); s.pop("kind"); print(json.dumps(s, indent=1, ensure_ascii=False))
