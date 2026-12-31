"""Last corrections on the finished layout, place by place: nothing else moves.  Runs after final.py and before the heights; changes final.pkl and the map of surfaces.

  LATE_FROM=final_x.pkl    starts from an older layout in .cache/ground instead of final.pkl"""
import gzip, json, os, pickle
import numpy as np, cv2, shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from gcommon import *
import dooley, edits, surface, wishes
PAVED = ("concrete", "brick", "stone")
# South Kilgo Circle before the triangular portal of the Carlos Museum: one clean line of the kerb (photograph Michael_C_Carlos_Museum: straight, parallel to the front near the portal; west of it where the survey has it)
KERB = [(2.5, -62.75), (5, -61.25), (7.5, -60.0), (10, -58.98), (12.5, -58.17), (15, -57.5), (18, -56.95), (20.3, -56.5), (22.2, -55.95), (24.09, -55.1), (25.9, -54.0), (27.62, -52.93), (28.79, -52.27)]
side = lambda l, d: Polygon(np.r_[np.array(l), shapely.get_coordinates(shapely.offset_curve(LineString(l), d))[::-1]]).buffer(0)  # strip of |d| metres on the left (d > 0) or right of a line
EDITS = [
    ("asphalt", side(KERB, -1.6), "Carlos Museum, the drive up to its kerb"), (None, side(KERB, 1.5), "Carlos Museum, verge behind the kerb"),
    ("concrete", Polygon([(25.41, -50.77), (22.66, -52.77), (24.62, -54.75), (27.12, -53.22)]), "Carlos Museum, straight walk from the portal to the kerb"),
    ("brick", Polygon([(25.04, -54.28), (26.75, -53.24), (26.28, -52.47), (24.57, -53.51)]), "Carlos Museum, red tactile plate at the end of the walk"),
    (None, Polygon([(27.6, -60.2), (24.6, -61.2), (20, -62.7), (15.2, -65.2), (10.5, -67.9), (10.5, -71), (28, -67)]), "bank beside the abutment of Mizell Drive: no paving falls into the ravine"),
    ("brick", Polygon([(93.12, 240.32), (91.82, 239.37), (93.36, 237.27), (94.66, 238.23)]), "Alabama Hall, brick passage beside the corner of the house"),
    ("brick", Polygon([(83.6, 127.4), (88.3, 124.8), (91.0, 124.2), (86.9, 131.0), (83.8, 137.2), (84.7, 141.0), (79.0, 141.0), (77.6, 139.8), (77.9, 135.5), (80.6, 131.0)]), "brick before the promenade of Cox Hall, up to the street"),
    ("concrete", LineString([(-226.0, -196.7), (-223.4, -199.5)]).buffer(.3, cap_style="flat"), "Oxford Road Building, sliver of brick in the walk"),
    ("brick", box(-236.35, -14.85, -234.45, -13.7), "Atwood, gap in the brick beside the lower steps"),
    ("concrete", Point(-20.5, 275.5).buffer(1.6), "McDonough Plaza, stray patch of brick in the walk"),
    ("concrete", Polygon([(-68.84, -2.38), (-67.91, -3.66), (-67.54, -4.13), (-68.30, -4.31), (-69.0, -3.3)]).buffer(.02, join_style="mitre"), "Convocation Hall, walk from the foot of the ramp"),
    ("concrete", Polygon([(11.63, 257.94), (12.0, 258.06), (13.0, 258.39), (14.0, 258.72), (15.0, 259.06), (16.0, 259.38), (16.1, 259.0), (14.2, 258.2), (12.9, 257.6), (12.6, 257.2), (13.0, 256.0), (13.4, 255.0), (12.87, 255.0), (12.47, 256.0), (12.06, 257.0), (12.0, 257.08)]), "Emory Student Center, corner of the south terrace: paved up to its granite walls"),
    ("asphalt", Polygon([(170.15, -147.75), (170.6, -147.3), (170.95, -146.3), (171.55, -145.2), (172.9, -145.2), (174.3, -146.3), (175.4, -147.8), (174.0, -148.2), (172.0, -148.68), (170.9, -148.94), (170.2, -149.1)]), "Fishburne Parking Deck, drive at the north end: no island before the slab with the barriers (aerial photograph)"),
    ("concrete", unary_union([box(513.2, 60.72, 514.3, 68.0), box(513.2, 60.72, 515.9, 62.3), box(513.2, 65.25, 515.9, 68.0)]), "Lowergate East Parking Deck, ground under the slab on both sides of the drive in"),
    ("concrete", box(459.9, -15.95, 463.4, -13.9), "Lowergate East Parking Deck, sliver of brick beside the lowest flight", "under the deck as well"),
    (None, Polygon([(-73.0, 495.6), (-70.0, 493.4), (-65.0, 491.1), (-60.0, 489.2), (-55.0, 486.6), (-50.0, 485.3), (-45.0, 483.4), (-40.0, 481.4), (-35.0, 479.3), (-31.0, 477.7), (-31.0, 476.0), (-40.0, 478.4), (-50.0, 482.2), (-60.0, 485.4), (-66.0, 488.2), (-71.0, 491.0), (-75.0, 494.0)]), "Facilities Management Drive, foot of the bank south of it: the street begins where the survey is level"),
]


# Tips of old outlines of buildings that stand where the finished model has nothing: they would be drawn as a hollow with a rim of bark
TIPS = [(Polygon([(370.3, 109.6), (370.3, 112.2), (374.6, 112.2), (374.6, 110.3), (372.7, 110.2), (372.6, 109.6)]), "Hospital Tower, tip of the outline under its overhang")]


def ghosts(floors, res=.125):
    """Parts of the floors cut out of the ground at which no finished model has a floor any more (an older export had one): nothing at all would be drawn there."""
    n = int(SIZE / res); m, at = np.zeros((n, n), np.uint8), np.zeros((n, n), np.uint8)
    for p in shapely.get_parts(floors): cv2.fillPoly(m, [np.rint((np.asarray(q.coords)[:, :2] - [X0, Y0]) / res * 16 - 8).astype(np.int32) for q in (p.exterior, *p.interiors)], 1, cv2.LINE_8, 4)
    for v in pickle.load(open(os.path.join(WORK, "footprints.pkl"), "rb")).values():
        if len(v["at"]): c = np.floor((v["at"][:, :2] - [X0, Y0]) / res).astype(int); c = c[((c >= 0) & (c < n)).all(1)]; at[c[:, 1], c[:, 0]] = 1
    g = m & (cv2.dilate(at, np.ones((7, 7), np.uint8)) == 0); out = []  # samples lie 25 cm apart
    for c in cv2.findContours(g, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]: q = c[:, 0] * res + [X0 + res / 2, Y0 + res / 2]; out.append((Polygon(q) if len(q) > 3 else shapely.MultiPoint(q)).buffer(.3, join_style="mitre").simplify(.06))
    return unary_union(out).intersection(floors) if out else Polygon()


def unseen(P, road, hand):
    """Brick that nobody has seen: the layout took reddish shade and brown tree tops for brick, so that walks under trees changed between concrete and brick every few metres.  A piece counts where sunlit pixels of the aerial (brightness from 125 of 255) show it: at least 15 % of its area, on the mean 0.055 redder than plain paving (red.npy; brick known from photographs: 0.10 in the median, concrete: 0.00).  What a modeller, a photograph or a hand has put there (hand) stays, and so does what lies within 1.5 m of brick that is seen.  The rest: [(concrete, or None = lawn where no other paving touches it, piece)]."""
    red = np.load(os.path.join(WORK, "red.npy")); lit = photo()[:3].astype(np.float32).mean(0); n = red.shape[0]; res = SIZE / n; shapely.prepare(hand); sure, rest = [], []
    for g in shapely.get_parts(P["brick"]):
        if g.area < .5: continue
        x0, y0, x1, y1 = g.bounds; x, y = (v.ravel() for v in np.meshgrid(np.arange(x0 + .1, x1, .3), np.arange(y0 + .1, y1, .3))); k = shapely.contains_xy(g, x, y); i, j = np.clip(((x[k] - X0) / res).astype(int), 0, n - 1), np.clip(((Y1 - y[k]) / res).astype(int), 0, n - 1); r = red[j, i]; s = np.isfinite(r) & (lit[j, i] >= 125)
        ok = g.intersection(hand).area > .3 * g.area or len(r) and s.mean() >= .15 and (r[s].mean() >= .055 or r[s].mean() >= .045 and g.area > 500); (sure if ok else rest).append(g)
    tree = shapely.STRtree(sure); hard = unary_union([P["concrete"], P["stone"], P["asphalt"], road]); shapely.prepare(hard)
    return [("concrete" if g.buffer(.3).intersection(hard).area > .3 else None, g) for g in rest if not len(tree.query(g, predicate="dwithin", distance=1.5))]


def gaps(P, solid, rings=None, thin=.35, small=.8):
    """Specks of lawn that paving, beds and walls enclose together, mostly at the foot of a house: [(what they become, piece)].  A gap goes to the surface that touches it along the longest line, a street only lends its edge."""
    own = (*PAVED, "bed"); U = unary_union([*[P[m] for m in (*own, "asphalt")], *solid]); [shapely.prepare(P[m]) for m in own]; tr = shapely.STRtree(rings) if rings else None; out = []
    for p in [Polygon(r) for g in shapely.get_parts(U) for r in g.interiors]:
        if not (p.area < small or p.buffer(-thin / 2).is_empty) or (tr is not None and len(tr.query(p, predicate="intersects"))): continue
        l = p.buffer(.05).exterior; q = shapely.get_coordinates(shapely.line_interpolate_point(l, np.linspace(0, 1, int(np.clip(l.length / .1, 12, 400)), endpoint=False), normalized=True)); s = {m: float(shapely.contains_xy(P[m], q[:, 0], q[:, 1]).mean()) for m in own}; m = max(s, key=s.get)
        if s[m] > .12: out.append((m, p))
    return out


def main():
    f = os.path.join(WORK, "final.pkl"); start = os.environ.get("LATE_FROM"); F = pickle.load(open(os.path.join(WORK, start) if start else f, "rb")); P = F["patch"]; road = F["road"]; B = F["buildings"]; done = []; clean = lambda g: shapely.multipolygons(p) if (p := parts(g, 1e-4)) else Polygon()  # nothing may be left: a layout made anew from the first step has not every sliver of the last one

    def put(m, g, what="", keep=False, quiet=False, within=False):  # keep: the edge of the street stays as it is (a filled sliver beside it must not notch it, kerbs would break there); within: paving of the street itself
        nonlocal road
        if keep and not within and m != "asphalt": g = clean(g.difference(road))
        for k in P:
            if k != m and not P[k].is_empty and P[k].intersects(g): P[k] = clean(P[k].difference(g))
        if m: P[m] = clean(P[m].union(g))
        if not within and (not keep or m == "asphalt"): road = clean(road.union(g) if m == "asphalt" else road.difference(g))
        if not quiet: done.append((m, g))  # quiet: the map of surfaces keeps what it has
        if what: print(f"  {m or 'none':9s}{g.area:7.1f} m2  {what}")
    gate = [("asphalt", Polygon(q["poly"]).buffer(0), q["what"]) for q in wishes.terrain()["paving"] if q["file"] == "gate_terrain.json" and q.get("mat") == "asphalt"]
    gate += [("brick", Polygon(q["poly"]).buffer(0), q["what"]) for q in wishes.terrain()["paving"] if q["file"] == "few_terrain.json" and q.get("mat") == "brick"]
    for m, g, what, *whole in [*EDITS, *gate]: put(m, g if m == "asphalt" or whole else g.difference(B), what)
    inlay = []  # brick and concrete of the streets themselves: the net keeps their thin bands, and no paint lies on them
    for q in json.load(open(os.path.join(ROOT, "tools", "ground", "places.json"), encoding="utf8"))["places"]:  # single places. The edge of the street stays, unless "street" is true: then it moves, and what is laid there is no longer street; "in": paving of the street itself; "only": the same, cut off at the edge of the street
        g = Polygon(q["poly"]).buffer(0); s = q.get("street")
        if q.get("open"): B = F["buildings"] = clean(B.difference(g))
        g = clean(g.intersection(road)) if s == "only" else clean(g.difference(B))
        if s in ("in", "only"): inlay.append(g)
        put(q["mat"], g, q["what"], keep=not s, within=s in ("in", "only"))
    q = [g for g in shapely.get_parts(road) if g.area < .3]  # crumbs of a street whose edge has moved: they would lie as small pits in the walk
    if q: C = {}; [C.setdefault(max(PAVED, key=lambda m: P[m].intersection(g.buffer(.1)).area), []).append(g.buffer(.02)) for g in q]; [put(m, unary_union(g), f"{len(g)} crumbs of streets in the paving") for m, g in C.items()]
    g = Polygon([(368.3, 114.0), (369.0, 117.3), (373, 118.9), (380, 120.8), (386.5, 122.2), (396.8, 123.0), (397, 119.5), (388.9, 119.2), (380.9, 110.6), (381, 110.1), (370.9, 110.0), (368.3, 111.5)]).difference(unary_union([road, B])).buffer(0); put("concrete", g, "Clifton Tower, paving under the overhang and the skyway")
    dooley.lay(F, lambda m, g, what: put(m, clean(g.difference(B)), what, keep=True))
    # ---- small pieces of paving and planting that lie by themselves in a thicket: dead grass and leaves that the program took for them; nobody has paved or planted there
    areas = os.path.join(ROOT, "data", "geo", "thickets.json"); wild = unary_union([Polygon(a["ring"], a["holes"]).buffer(0) for a in json.load(open(areas, encoding="utf8"))["areas"]]) if os.path.exists(areas) else Polygon(); shapely.prepare(wild); q = []
    for m in (*PAVED, "bed"):
        near = shapely.STRtree([g for k in (*PAVED, "asphalt") for g in shapely.get_parts(P[k]) if g.area > 60] + list(shapely.get_parts(road)))
        q += [g for g in shapely.get_parts(P[m]) if g.area < 60 and g.intersects(wild) and g.intersection(wild).area > .6 * g.area and not len(near.query(g, predicate="dwithin", distance=.6))]
    if q: put(None, clean(unary_union(q)), f"{len(q)} stray pieces of paving and planting in the thickets", keep=True)
    # ---- brick that only the shade of trees and houses has made
    H = [shapely.make_valid(q[1]) for q in wishes.orders(wishes.terrain())] + [shapely.make_valid(q[1]) for q in edits.PAINT if hasattr(q[1], "area")] + [g for m, g, *_ in [*EDITS, *gate] if m == "brick"] + [Polygon(q["poly"]).buffer(0) for q in json.load(open(os.path.join(ROOT, "tools", "ground", "places.json"), encoding="utf8"))["places"] if q["mat"] == "brick"]
    U = unseen(P, road, unary_union(H)); print("  brick without evidence:", len(U), "pieces,", round(sum(g.area for _, g in U)), "m2, of them lawn", sum(m is None for m, _ in U), round(sum(g.area for m, g in U if m is None)), "m2")
    for m in ("concrete", None):
        q = [g for k, g in U if k == m]
        if q: put(m, clean(unary_union(q).difference(B)), keep=True)
    # ---- slivers: beds under .6 m2 or narrower than 25 cm, gaps of lawn in the paving narrower than 35 cm, stripes of one paving in another become what lies round them
    n = {}; todo = {m: [] for m in (*PAVED, "asphalt", None)}; [shapely.prepare(P[m]) for m in (*PAVED, "asphalt")]
    def round_(p, k=None):  # what lies round a sliver: the surface under most points of a line 5 cm outside it
        l = p.buffer(.05).exterior; q = shapely.get_coordinates(shapely.line_interpolate_point(l, np.linspace(0, 1, int(np.clip(l.length / .1, 12, 60)), endpoint=False), normalized=True)); s = {m: float(shapely.contains_xy(P[m], q[:, 0], q[:, 1]).mean()) for m in (*PAVED, "asphalt") if m != k}; m = max(s, key=s.get); return m, s[m]
    rings = shapely.STRtree(F["rings"]) if F["rings"] else None; count = lambda k: n.__setitem__(k, n.get(k, 0) + 1)
    for p in shapely.get_parts(P["bed"]):
        if not (p.area < .6 or p.buffer(-.125).is_empty) or (rings is not None and len(rings.query(p, predicate="intersects"))): continue
        m, s = round_(p)
        if s > .5: todo[m].append(p.buffer(.01)); count("bed")
        elif p.area < .25 or p.buffer(-.1).is_empty: todo[None].append(p); count("bed gone")
    U = unary_union([P[m] for m in (*PAVED, "asphalt")]); tb = shapely.STRtree(shapely.get_parts(unary_union([B, P["bed"]])))
    for p in [Polygon(r) for g in shapely.get_parts(U) for r in g.interiors]:
        if not (p.area < .8 or p.buffer(-.175).is_empty): continue
        near = [tb.geometries[i] for i in tb.query(p)]; g = p.difference(unary_union(near)) if near else p
        if g.is_empty or g.area < .5 * p.area: continue
        m, s = round_(p)
        if m != "asphalt" and s > .3: todo[m].append(p.buffer(.01)); count("gap")
    small = [p for p in shapely.get_parts(F["floors"]) if p.area < .6 or p.buffer(-.125).is_empty]  # specks of a model's floor beside its steps: the ground goes on under them
    for p in small: m, s = round_(p); todo[m if s > .3 else None].append(p.buffer(.01)); count("floor")
    if small: F["floors"] = clean(F["floors"].difference(unary_union(small).buffer(.002)))
    for k in PAVED:
        for p in shapely.get_parts(P[k]):
            if p.area < 6 and p.buffer(-.11).is_empty:
                m, s = round_(p, k)
                if s > .5 and m != "asphalt": todo[m].append(p.buffer(.01)); count(k)
    for m, q in todo.items():
        if q: put(m, unary_union(q), keep=True)
    todo = {}
    for m, p in gaps(P, [road, B, F["floors"], F["open"]], F["rings"]): todo.setdefault(m, []).append(p.buffer(.01, join_style="mitre").difference(B)); count("speck")
    for m, q in todo.items(): put(m, clean(unary_union(q)), keep=True)
    at = Point(-206.3, -146.0).buffer(1.8); U = unary_union([P[m].intersection(at.buffer(2)) for m in PAVED]); g = U.buffer(.35).buffer(-.35).intersection(at).difference(unary_union([U, P["bed"], B, road])); put("concrete", clean(g).buffer(.005), "Oxford Road Building, wedge of lawn between terrace and walk")
    print("  slivers", n)
    # ---- pits of the finished models as they are now (new stairs may stand in new pits); tips of old outlines
    o = clean(wishes.openings()); print("  open pits: new", round(o.difference(F["open"]).area, 1), "gone", round(F["open"].difference(o).area, 1), "m2", [[round(v) for v in p.bounds] for p in parts(o.difference(F["open"]), .3)][:12], [[round(v) for v in p.bounds] for p in parts(F["open"].difference(o), .3)][:12]); F["open"] = o
    for g, what in TIPS: g = g.intersection(F["buildings"]); F["buildings"] = clean(F["buildings"].difference(g)); put("concrete", g.buffer(.2).difference(F["buildings"]), what)
    # ---- an older layout still has floors at White Hall that its last export no longer has: they belong to the lawn again
    a, b = (os.path.join(WORK, x) for x in ("footprints_b6.pkl", "footprints.pkl"))
    if start and os.path.exists(a):
        A, C = pickle.load(open(a, "rb")), pickle.load(open(b, "rb")); old, new = (unary_union(list(q["white-hall"]["floors"])) for q in (A, C)); d = clean(old.difference(new.buffer(.01))).buffer(.02)
        print("  White Hall, no floor any more", round(d.area, 1), "m2", [round(v, 1) for v in d.bounds] if not d.is_empty else ""); F["floors"] = clean(F["floors"].difference(d)); F["open"] = clean(F["open"].difference(d)) if not F["open"].is_empty else F["open"]
    g = unary_union([q for v in pickle.load(open(os.path.join(WORK, "footprints.pkl"), "rb")).values() for q in v.get("cover", ())]).buffer(.04, join_style="mitre").intersection(P["bed"]).difference(unary_union(edits.PLANTED)); put("concrete", clean(g), "beds under the floors of buildings", keep=True, quiet=True)  # their cushion of mulch would come through
    put("bed", clean(unary_union(edits.PLANTED).difference(road)), "planters inside the outline of a house", keep=True); F["floors"] = clean(unary_union([F["floors"].difference(unary_union(edits.PLANTED)), *edits.RINGS]))
    g = clean(ghosts(F["floors"])); F["floors"] = clean(clean(F["floors"].difference(g)).buffer(-.03, join_style="mitre").buffer(.03, join_style="mitre")); print("  floors that no model has any more:", round(g.area, 1), "m2 in", len(shapely.get_parts(g)), "places")
    F["inlay"] = clean(unary_union(inlay)); F["road"] = clean(shapely.set_precision(road, 1 / 256)); F["patch"] = {k: clean(shapely.set_precision(g, 1 / 256)) for k, g in P.items()}; pickle.dump(F, open(f + ".tmp", "wb")); os.replace(f + ".tmp", f)
    # ---- the map of surfaces for feet, plants and props
    at = os.path.join(STAGE, "world", "surface.bin.gz"); S = np.frombuffer(gzip.decompress(open(at if os.path.exists(at) else os.path.join(ROOT, "public", "assets", "world", "surface.bin.gz"), "rb").read()), np.uint8).reshape(2880, 2880).copy(); C = surface.CODE; name = dict(asphalt="street or parking asphalt", concrete="concrete walk", brick="brick paving", stone="stone paving", bed="planted bed, mulch", gravel="gravel or railway ballast", kerb="concrete walk", clay="clay infield or bare clay", sand="sand")
    for m, g in done:
        k = fill_poly([g], .5) > 0
        if m is None and g.area > 20: S[k] = C["woodland floor, leaf litter"] if g.bounds[1] < -60 and g.bounds[0] > 10 else C["lawn"]
        elif m is None: S[k & (S != C["lawn"])] = C["lawn"]
        else: S[k] = C[name[m]]
    if not wild.is_empty: S[(fill_poly(list(shapely.get_parts(wild)), .5) > 0) & (S == C["lawn"])] = C["woodland floor, leaf litter"]
    surface.write(S); print("  corrected", len(done), "places; road", round(F["road"].area), {k: round(g.area) for k, g in F["patch"].items()})


if __name__ == "__main__": main()
