"""Walkway graph (nav.json) and vector outlines for the 2-D map (map.json) from OpenStreetMap, in campus metres."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box, MultiPolygon
from shapely.strtree import STRtree
from shapely.ops import unary_union
import osm
from build_terrain import CORE, ROOT, OUT
FOOT = {"footway", "path", "steps", "pedestrian", "cycleway", "living_street"}; ROAD = {"service", "residential", "tertiary", "secondary", "unclassified", "tertiary_link", "secondary_link", "primary", "trunk", "motorway", "motorway_link"}
WIDTH = dict(motorway=22, trunk=16, primary=15, secondary=13.5, tertiary=9.5, tertiary_link=6, secondary_link=6, residential=7.5, unclassified=7, living_street=6, service=5.5, pedestrian=5, cycleway=3, footway=2.1, path=1.6, steps=2.4)


def rnd(c): return [[round(float(a), 2), round(float(b), 2)] for a, b in c]


def dooley_plaza():
    """The bricks round the skeleton sculpture, with the planted island in them (tools/ground/dooley.py)."""
    sys.path.insert(0, os.path.join(ROOT, "tools", "ground")); import dooley
    g = dooley.BRICK.buffer(.3).buffer(-.3).simplify(.2); g = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
    return dict(id="dooley-plaza", kind="plaza", name=None, ring=rnd(g.exterior.coords[:-1]), holes=[rnd(h.coords[:-1]) for h in g.interiors])


def main():
    d = osm.load(); B = json.load(open(os.path.join(ROOT, "data", "geo", "buildings.json"), encoding="utf8")); area = box(*CORE).buffer(60)
    # ---- walkway graph
    kinds = ["footway", "sidewalk", "crossing", "steps", "path", "plaza", "road", "indoor"]; use = {}; seg = []
    for i, (refs, t) in d["ways"].items():
        h = t.get("highway")
        if h not in FOOT | {"service", "residential", "unclassified"} or t.get("access") in ("no",) or t.get("area") == "yes": continue
        if h in ("service", "residential", "unclassified") and (t.get("sidewalk") in ("both", "left", "right", "separate") and h != "service"): continue
        c = osm.coords(d, refs)
        if len(c) < 2 or not LineString(c).intersects(area): continue
        k = "steps" if h == "steps" else ("crossing" if t.get("footway") == "crossing" else "sidewalk" if t.get("footway") == "sidewalk" else "path" if h == "path" else "plaza" if h in ("pedestrian", "living_street") else "road" if h in ROAD else "footway")
        if t.get("indoor") == "yes" or t.get("tunnel") == "building_passage" or t.get("level") not in (None, "0") and t.get("indoor"): k = "indoor"
        w = float(str(t.get("width", WIDTH[h])).split()[0]) if str(t.get("width", "1")).replace(".", "").isdigit() else WIDTH[h]
        r = [x for x in refs if x in d["ids"]]; seg.append((r, k, min(w, 6), t.get("bridge") == "yes" or t.get("layer") not in (None, "0")))
        for x in r: use[x] = use.get(x, 0) + 1
        use[r[0]] += 1; use[r[-1]] += 1
    nodes, nid, edges = [], {}, []
    def node(key, xy):
        if key not in nid: nid[key] = len(nodes); nodes.append([round(float(xy[0]), 2), round(float(-xy[1]), 2)])
        return nid[key]
    for r, k, w, up in seg:
        a = r[0]; pts = [d["xy"][d["ids"][a]]]
        for x in r[1:]:
            pts.append(d["xy"][d["ids"][x]]); L = sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))
            if use[x] > 1 or L > 14 or x == r[-1]:
                # keep bends: emit every vertex as a node, long straight runs stay one edge
                prev = node(a, pts[0])
                for m, p in enumerate(pts[1:], 1):
                    cur = node(x if m == len(pts) - 1 else ("v", round(float(p[0]), 2), round(float(p[1]), 2)), p)
                    if cur != prev: edges.append([prev, cur, round(w, 1), kinds.index(k)])
                    prev = cur
                a = x; pts = [d["xy"][d["ids"][x]]]
    # drop pieces that connect to nothing, snap near-miss dead ends
    import networkx as nx
    G = nx.Graph(); G.add_nodes_from(range(len(nodes))); G.add_edges_from((a, b) for a, b, *_ in edges); N = np.array(nodes); lines = [LineString([nodes[a], nodes[b]]) for a, b, *_ in edges]; tree = STRtree(lines); extra = []
    for n in [n for n in G if G.degree(n) == 1]:
        p = Point(nodes[n]); best = None
        for j in tree.query(p.buffer(6)):
            a, b, *_ = edges[j]
            if n in (a, b) or nx.has_path(G, n, a) and nx.shortest_path_length(G, n, a) < 4: continue
            q = lines[j].distance(p)
            if best is None or q < best[0]: best = (q, j)
        if best and best[0] < 6:
            a, b, *_ = edges[best[1]]; m = a if math.dist(nodes[a], nodes[n]) < math.dist(nodes[b], nodes[n]) else b
            if math.dist(nodes[m], nodes[n]) < 9: extra.append([n, m, 1.8, kinds.index("footway")])
    edges += extra; G.add_edges_from((a, b) for a, b, *_ in extra); cc = sorted(nx.connected_components(G), key=len, reverse=True); print("components", [len(c) for c in cc[:8]], "of", len(cc)); keep = set().union(*[c for c in cc if len(c) >= 6]) if cc else set()
    remap = {o: i for i, o in enumerate(sorted(keep))}; edges = [[remap[a], remap[b], w, k] for a, b, w, k in edges if a in remap and b in remap]; seen = set(); E = []
    for a, b, w, k in edges:
        key = (min(a, b), max(a, b))
        if key not in seen: seen.add(key); E.append([a, b, w, k])
    nodes = [nodes[o] for o in sorted(keep)]; json.dump(dict(kinds=kinds, nodes=nodes, edges=E), open(os.path.join(OUT, "nav.json"), "w"), separators=(",", ":"))
    L = {k: 0.0 for k in kinds}
    for a, b, w, k in E: L[kinds[k]] += math.dist(nodes[a], nodes[b])
    print("nav nodes", len(nodes), "edges", len(E), {k: round(v) for k, v in L.items()}, "kB", os.path.getsize(os.path.join(OUT, "nav.json")) // 1000)
    print("now run: node tools/geo/cut_paths.mjs   (takes out what runs into walls; it needs the finished buildings)")
    # ---- map
    big = box(CORE[0] - 180, CORE[1] - 180, CORE[2] + 180, CORE[3] + 180); M = dict(buildings=[], areas=[], paths=[])
    for b in B:
        p = Polygon(b["footprint"])
        if b["area"] < 30 or not p.intersects(big): continue
        q = p.simplify(.3); M["buildings"].append(dict(id=b["id"], name=b["name"], ring=rnd(q.exterior.coords[:-1]), holes=[rnd(h[:]) for h in b["holes"]], h=round((b["roof"].get("p90", b["ground"]["mean"] + 7)) - b["ground"]["mean"], 1)))
    AR = [("water", lambda t: t.get("natural") == "water"), ("wood", lambda t: t.get("natural") == "wood" or t.get("landuse") == "forest"), ("grass", lambda t: t.get("landuse") in ("grass", "flowerbed", "recreation_ground", "meadow") or t.get("leisure") in ("park", "garden", "golf_course") or t.get("natural") in ("grassland", "scrub")), ("pitch", lambda t: t.get("leisure") == "pitch"), ("track", lambda t: t.get("leisure") == "track"), ("pool", lambda t: t.get("leisure") == "swimming_pool"), ("parking", lambda t: t.get("amenity") == "parking" and t.get("parking") not in ("underground", "multi-storey") and "building" not in t), ("plaza", lambda t: t.get("highway") in ("pedestrian", "footway") and t.get("area") == "yes" or t.get("place") == "square")]
    for kind, f in AR:
        for i, t, p in osm.polygons(d, f):
            q = p.intersection(big)
            for g in getattr(q, "geoms", [q]):
                if g.geom_type == "Polygon" and g.area > 15: s = g.simplify(.4); M["areas"].append(dict(id=i, kind=kind, name=t.get("name"), ring=rnd(s.exterior.coords[:-1]), holes=[rnd(h.coords[:-1]) for h in s.interiors]))
    M["areas"].append(dooley_plaza())  # OpenStreetMap has a park there, without the paving
    for i, (refs, t) in d["ways"].items():
        h = t.get("highway"); rail = t.get("railway") == "rail"; st = t.get("waterway") in ("stream", "river")
        if not (h in FOOT | ROAD or rail or st) or t.get("area") == "yes": continue
        c = osm.coords(d, refs)
        if len(c) < 2: continue
        q = LineString(c).intersection(big)
        for g in getattr(q, "geoms", [q]):
            if g.geom_type != "LineString" or g.length < 1: continue
            k = "rail" if rail else "stream" if st else "steps" if h == "steps" else "road" if h in ROAD and h != "service" else "service" if h == "service" else "foot"
            o = dict(kind=k, w=2.0 if (rail or st) else WIDTH[h], pts=rnd(g.simplify(.25).coords))
            if t.get("name"): o["name"] = t["name"]
            if t.get("tunnel") in ("yes", "culvert"): o["tunnel"] = 1
            if t.get("bridge") == "yes": o["bridge"] = 1
            if t.get("footway") == "crossing": o["crossing"] = 1
            M["paths"].append(o)
    json.dump(M, open(os.path.join(OUT, "map.json"), "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":")); print("map", {k: len(v) for k, v in M.items()}, "kB", os.path.getsize(os.path.join(OUT, "map.json")) // 1000)


if __name__ == "__main__": main()
