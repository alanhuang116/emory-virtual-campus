"""What stands on the roofs of the ordinary houses, in their gables and at their back; build.py calls it.

The tables say what the aerial photograph of 2025 and the lidar show (ordinary/houses.json): the covering of the roof (`skin`), the chimneys, and under `on` dormers, skylights and vents in the words of the
roof files (docs/buildings/ROOFS.md). What nobody can see from the air or from the street but every such house has comes by rule and stays small: vents below the ridge, a window or a louvre in the gable, a
back door with a stoop or a wooden deck, the window of the kitchen beside it, the condenser of the air conditioning. A house with a roof file of its own gets none of the small things on its roof by rule."""
from __future__ import annotations
import os
import numpy as np, shapely
from shapely.geometry import Point, Polygon, box
import foot, masses as M
from kit import *
from kit import roofjson, roofs as kit_roofs
from kit.mesh import MAT, Part
from kit.roofjson import _pieces

FAR_ = (1, 2)  # everything but the near stage
BRICK = ("brick_red", "brick_brown", "brick_buff", "brick_white"); WHITE = "paint_white"
SHINGLE = {"roof_shingle_grey", "roof_shingle_brown", "roof_shingle_light", "roof_shingle_dark", "roof_shingle_tan"}
#: coverings that a table may name for a sloping roof, and what stands in for one that the material list does not have (yet)
COVER = dict(roof_shingle_light="roof_shingle_grey", roof_shingle_dark="roof_shingle_grey", roof_shingle_tan="roof_shingle_brown", roof_metal_rose="roof_metal_red", roof_tile_flat_pale="roof_tile_flat")
kit_roofs.CAPPED |= {m for m in SHINGLE if m in MAT}

# ------------------------------------------------------------------------------------------ the roof file and the rule in one list
RULE = {}  #: slug -> things that the tables and the rule put on its roofs
_file = roofjson.read


def _read(slug):
    """What Building.save() sets down on the roofs: the file of the building, if it has one, and what stands in RULE."""
    got = _file(slug); mine = RULE.get(slug)
    if not mine or os.environ.get("EMORY_ROOFS") == "0": return got
    q, things = got or ({}, []); return {**q, "things": mine + things}, mine + things


roofjson.read = _read
def shingle(g):
    """Shingles of a house whose roof nobody could measure under its trees: a mix like the one of the roofs that could be measured here."""
    r = g.rnd("shingle"); return next(m for m, p in (("roof_shingle_grey", .4), ("roof_shingle_brown", .58), ("roof_shingle_tan", .7), ("roof_shingle_dark", .85), ("roof_shingle_light", 9)) if r < p)


def by_hand(slug): """Has somebody written a roof file for this building?"""; return os.path.exists(os.path.join(os.environ.get("EMORY_ROOFS") or roofjson.FOLDER, slug + ".json"))


# ------------------------------------------------------------------------------------------ helpers
def cover(name): return name if name in MAT else COVER.get(name, "roof_shingle_grey")


def stand(g, draw, x, y, z, rot=0.0):
    """Draw something small in a frame of its own. Its near shape goes to the near stage, its middle shape to the stage a thrifty building shows beyond that (which would lose it otherwise)."""
    b = g.b; t = Part(b._seed)
    with t.at(x, y, z, rot) as p: draw(p)
    one = b.thrift == "one"
    for src, dst in ((t.geo[0], b.geo[0]), (t.geo[1], b.exact[2] if one else b.exact[1] if b.thrift is True else b.geo[1]), (None if one else t.geo[2], b.exact[2] if b.thrift else b.geo[2]), (t.col, b.col), (t.shd, b.shd)):
        if src is not None: [dst.add(*v) for v in _pieces(src)]
    b.points += t.points


def turned(f): """Direction of a wall in degrees: x of its frame runs to the right as you face it."""; return float(np.degrees(np.arctan2(f.dir[1], f.dir[0])))


def under(g, p, room=.4):
    """The piece whose pitched roof is highest over a plan point."""
    C = [s for s in g.shells if s.r is not None and Polygon(s.ring).buffer(room).contains(Point(*p))]
    if not C: return min((s for s in g.shells if s.r is not None), key=lambda s: Polygon(s.ring).distance(Point(*p)), default=None)
    return max(C, key=lambda s: M.height(dict(s.p, ring=s.ring), np.array([p]))[0] - 50 * (not Polygon(s.ring).contains(Point(*p))))


def rear(g, f): h = g.sp["heading"]; return h is not None and abs((f.head - h - 180 + 180) % 360 - 180) < 32
def lone(g, s, p, r=.8, up=.25):
    """Does no other part of the house rise beside a point of a roof?"""
    P = np.array([p] + [(p[0] + r * np.cos(a), p[1] + r * np.sin(a)) for a in np.arange(0, 6.2, .785)]); z = s.r.height(*p) if s.r is not None else s.p["z"]
    for t in g.shells:
        if t is s: continue
        k = shapely.contains_xy(t.poly.buffer(t.ov + .05), P[:, 0], P[:, 1])
        if k.any() and t.top(P[k]).max() > z + up: return False
    return True


def front(g, f): h = g.sp["heading"]; return h is not None and abs((f.head - h + 180) % 360 - 180) < 32
def plan(f, u0, u1, out, back=0.0): return Polygon([f.point(u0, -back), f.point(u0, out), f.point(u1, out), f.point(u1, -back)])


def clear(g, f, u0, u1, out, paved=False, gap=.45):
    """Is the ground in front of a wall free of trees, things, neighbours, other parts of the house, doors and their steps? paved: on paving too."""
    R = plan(f, u0, u1, out); W = foot.world(); b = g.b; big = R.buffer(gap); hull = Polygon([f.point(u0 - .1, .06), f.point(u0 - .1, out + .3), f.point(u1 + .1, out + .3), f.point(u1 + .1, .06)])
    if any(hull.intersects(s.poly) for s in g.shells) or any(big.intersects(q) for q, _ in g.near) or any(R.intersects(q) for q in g.pads): return False
    if not hasattr(g, "_around"):  # trees and things near the house, in its own frame
        c = b.campus(np.mean([s.poly.centroid.coords[0] for s in g.shells], 0)); T = W.trees; k = np.hypot(T[:, 0] - c[0], T[:, 1] - c[1]) < 60; X = W.pxy; j = np.hypot(X[:, 0] - c[0], X[:, 1] - c[1]) < 60; g._around = np.vstack([b.local(T[k, :2]).reshape(-1, 2), b.local(X[j]).reshape(-1, 2)])
    if len(g._around) and shapely.contains_xy(big, *g._around.T).any(): return False
    if not paved:
        q = np.array([f.point(u, o) for u in np.linspace(u0, u1, max(2, int((u1 - u0) / .4) + 1)) for o in np.linspace(.3, out, max(2, int(out / .4) + 1))]); q = b.campus(q)
        if W.paved(q[:, 0], q[:, 1]).any(): return False
    return True


# ------------------------------------------------------------------------------------------ chimneys
def typical(g):
    """A chimney for a house whose roof lies hidden under its trees, as nearly every house of these streets has one: in the middle of a gable that is not the front, else at the ridge."""
    C = [(f.L, f.i, f) for s in g.shells if not s.flat for f in s.w if f.eave in s.p["gables"] and f.eave not in s.p["inner"] and f.L > 4.2 and not front(g, f)]
    if C and g.rnd("stackwall") < .75: f = max(C)[2]; p = f.point(f.L * (.5 + .12 * (g.rnd("stackat") - .5)), .2); return dict(xy=p.tolist(), seen="typical")
    s = max((s for s in g.shells if not s.flat), key=lambda s: s.poly.area, default=None)
    if s is None: return None
    r = s.ring; X, Y = np.meshgrid(*[np.linspace(a + 1.2, c - 1.2, 15) for a, c in zip(r.min(0), r.max(0))]); Q = np.c_[X.ravel(), Y.ravel()]; Q = Q[shapely.contains_xy(Polygon(r).buffer(-1.0), Q[:, 0], Q[:, 1])]
    if not len(Q): return None
    h = M.height(dict(s.p, ring=r), Q); T = Q[h > h.max() - .35]; return dict(xy=T[int(g.rnd("stackat") * len(T))].tolist(), wall=False, seen="typical")


def stacks(g):
    """Chimneys of the table, before the windows find their places: one that stands at a gable wall comes up it from the ground, as at most houses here."""
    g.stacks = []; house = g.sp["use"] == "house"
    for c in g.sp["chimney"] or ([typical(g)] if g.sp["line"].get("stack") == "typical" else []):
        if c is None or c.get("seen") == "typical" and sum(s.poly.area for s in g.shells) < 80: continue
        p = g.place(c); w, d = float(c.get("w", 1.0)), float(c.get("d", .62)); best = None
        for s in g.shells if house and c.get("wall", True) else ():
            for f in s.w:
                if s.flat or f.eave not in s.p["gables"] or f.eave in s.p["inner"] or f.L < 3.4 or front(g, f): continue
                off = float(f.out @ (p - f.a)); u = float(f.u_of(*p))
                if not -1.25 < off < 1.0 or not -.3 < u < f.L + .3: continue
                u = float(np.clip(u, w / 2 + .45, f.L - w / 2 - .45)); k = g.over(f, u - w / 2 - .4, u + w / 2 + .4)
                if f.paved[k].any() or not g.open(f, u - w / 2 - .4, u + w / 2 + .4, f.gr[k].max() + .5) or not g.free(f, u - w / 2 - .4, u + w / 2 + .4, -99, 99) or not clear(g, f, u - w / 2 - .3, u + w / 2 + .3, .6): continue
                if best is None or abs(off) < best[0]: best = (abs(off), f, u, s)
        if best: _, f, u, s = best; g.reserve(f, u - w / 2 - .32, u + w / 2 + .32, -99, 99); g.stacks.append((c, s, f, u))
        else: g.stacks.append((c, None, None, p))


def beside(s, p, w, d, rot, most=.75):
    """A chimney comes out of one slope, close to the ridge, not astride it: the nearest place where it does, if that is near."""
    a = np.radians(rot); u, v = np.abs([np.cos(a), np.sin(a)]); hx, hy = w / 2 * u + d / 2 * v + .04, w / 2 * v + d / 2 * u + .04; best = None
    for f in s.r.facets:
        q = Polygon(f["ring"]).buffer(0)
        for dx, dy in ((hx, hy), (hx, -hy), (-hx, hy), (-hx, -hy)): q = q.intersection(shapely.affinity.translate(Polygon(f["ring"]).buffer(0), dx, dy))
        if q.is_empty: continue
        c = np.array(shapely.ops.nearest_points(q, Point(*p))[0].coords[0]); e = float(np.hypot(*(c - p)))
        if e < most and (best is None or e < best[0]): best = (e, c)
    return best[1] if best else p


def chimneys(g):
    """Draw them, when the roofs stand: free ones go on the list of the roof, those at a wall are built up from the ground with shoulders below the gable."""
    for c, s, f, u in g.stacks:
        w, d = float(c.get("w", 1.0)), float(c.get("d", .62)); m = c.get("mat") or (g.wmat if g.wmat in BRICK else "brick_red"); pots = int(c.get("pots", 1 + (w > 1.15)))
        if f is None:
            s = under(g, u)
            if s is None: continue
            q = Polygon(s.ring).buffer(-max(w, d) / 2 - .1); p = np.array(shapely.ops.nearest_points(q, Point(*u))[0].coords[0]) if not q.is_empty else np.asarray(u, float)
            p = beside(s, p, w, d, float(c.get("rot", 0)))
            if not lone(g, s, p, max(w, d) / 2 + .2, .12): p = next((p + o for o in sorted(((a, e) for a in np.arange(-1.2, 1.3, .2) for e in np.arange(-1.2, 1.3, .2)), key=lambda o: np.hypot(*o)) if q.contains(Point(*(p + o))) and lone(g, s, p + o, max(w, d) / 2 + .2, .12)), p)  # not half in a higher roof
            z = s.r.height(*p); top = c["top"] if "top" in c else z + c["h"] if "h" in c else max(M.ridge(dict(s.p, ring=s.ring)) + c.get("up", .8), z + 1.0)
            g.on.append(dict(kind="chimney", x=round(float(p[0]), 2), y=round(float(p[1]), 2), w=w, d=d, h=round(max(.9, top - z), 2), mat=m, pots=pots, lod="near", **({"rot": c["rot"]} if "rot" in c else {}), seen=c.get("seen", "chimney of the table")))
            k = np.tan(np.radians(s.p["pitch"])) * max(w, d) / 2; stand(g, lambda p: p.box(-w / 2, w / 2, -d / 2, d / 2, z - k, top - .28, m, skip="D", top="limestone", lod=FAR_), float(p[0]), float(p[1]), 0.0, float(c.get("rot", 0))); continue
        q = f.point(u, .2); z = s.r.height(*f.point(u, -.3)); top = c["top"] if "top" in c else z + c["h"] if "h" in c else max(M.ridge(dict(s.p, ring=s.ring)) + c.get("up", .8), z + 1.0); k = g.over(f, u - w, u + w); lo = float(f.gr[k].min()) - .4; zs = f.top - .55; D = .52; wide = w + .55
        def draw(p):
            if zs - lo > 2.2:
                p.box(-wide / 2, wide / 2, -D, .02, lo, zs, m, skip="BTD", collide=True); a, e = wide / 2, w / 2
                for x in (-1, 1): r = [(x * a, -D, zs), (x * a, .02, zs), (x * e, .02, zs + .5), (x * e, -D, zs + .5)]; p.poly(r if x > 0 else r[::-1], m)
                p.poly([(-a, -D, zs), (a, -D, zs), (e, -D, zs + .5), (-e, -D, zs + .5)], m); foot_ = zs + .5
            else: foot_ = lo
            with p.at(0, -D / 2 + .01, foot_) as t: t.roof_chimney(w, D, top - foot_, mat=m, pots=pots, lod=FINE); t.box(-w / 2, w / 2, -D / 2, D / 2, 0, top - .28 - foot_, m, skip="D", top="limestone", lod=FAR_)
        o = f.point(u); stand(g, draw, float(o[0]), float(o[1]), 0.0, turned(f))


# ------------------------------------------------------------------------------------------ small things on the slopes
def slopes(g, room=.75):
    """Slopes of the house that are not the front's, the best seen from behind first: [(shell, facet, polygon with room to its edges, direction down the slope)]."""
    out = []
    for s in g.shells:
        if s.r is None or s.poly.area < 30: continue
        for f in s.r.facets:
            n = s.r.F.n[f["e"]]; q = Polygon(f["ring"]).buffer(-room)
            for t in g.shells:  # what lies under a higher neighbour is not seen
                if t is not s and t.top(np.array([q.centroid.coords[0]]) if not q.is_empty else np.zeros((1, 2)))[0] > s.p["z"] + .4: q = q.difference(t.poly.buffer(.5))
            q = max(getattr(q, "geoms", [q]), key=lambda h: h.area) if not q.is_empty else q
            if q.is_empty or q.area < 3: continue
            out.append((s, f, q, -n))
    return sorted(out, key=lambda v: -(v[2].area * (1.6 if v[3][1] > .5 else .25 if v[3][1] < -.5 else 1.0)))


def small(g):
    """Vents of the plumbing and of the attic: on the slope behind, a little below the ridge."""
    q = g.sp; sl = [v for v in slopes(g) if v[3][1] > -.5] or slopes(g)
    if not sl: return
    A = sum(s.poly.area for s in g.shells if s.r is not None); rm = g.roofmat(); pick = []; near = lambda p, r: any("x" in t and np.hypot(t["x"] - p[0], t["y"] - p[1]) < r + .5 * max(t.get("w", .2), t.get("d", .2)) for t in g.on)
    def spot(s, f, poly, lo, hi, key, r):
        """A free place between lo and hi of the way up a slope."""
        n = s.r.F.n[f["e"]]; c = s.r.F.c[f["e"]]; t = np.asarray(f["ring"]) @ n - c; x0, y0, x1, y1 = poly.bounds; best = None
        for i in range(60):
            p = np.array([x0 + (x1 - x0) * g.rnd(key, i, "x"), y0 + (y1 - y0) * g.rnd(key, i, "y")]); v = (p @ n - c - t.min()) / max(np.ptp(t), .1)
            if lo < v < hi and poly.contains(Point(*p)) and not near(p, r) and lone(g, s, p) and not any(o.contains(Point(*p)) for o in g.bigs): return p
        return best
    n = 1 + (A > 95) + (A > 170) + (g.rnd("vents") < .3); mat = ("paint_grey", "paint_grey", WHITE, "copper_brown")[int(g.rnd("ventmat") * 4)]
    for i in range(n):
        s, f, poly, _ = sl[min(i % 2 if len(sl) > 1 and sl[1][2].area > 9 else 0, len(sl) - 1)]; p = spot(s, f, poly, .3, .8, f"vent{i}", 1.1)
        if p is not None: g.on.append(dict(kind="vent_pipe", x=round(float(p[0]), 2), y=round(float(p[1]), 2), r=(.055, .04, .055, .04)[i % 4], h=round(.32 + .2 * g.rnd("vh", i), 2), mat=mat, lod="near", seen="typical"))
    way = g.rnd("attic"); g.ridge_vent = rm in SHINGLE and way < .5
    if rm in SHINGLE and way >= .5:
        s, f, poly, down = sl[0]; m = ("metal_panel_dark", "paint_charcoal", "paint_grey")[int(g.rnd("boxmat") * 3)]
        if sl[0][0].p["pitch"] < 13:  # a box vent would grow long on so flat a slope
            for i in range(2):
                p = spot(s, f, poly, .55, .93, f"box{i}", 1.9)
                if p is not None: g.on.append(dict(kind="mushroom", x=round(float(p[0]), 2), y=round(float(p[1]), 2), w=.34, h=.3, seen="typical"))
        elif way < .86:
            for i in range(2 if A < 120 else 3):
                p = spot(s, f, poly, .72, .93, f"box{i}", 1.9)
                if p is not None: g.on.append(dict(kind="dormer", x=round(float(p[0]), 2), y=round(float(p[1]), 2), shape="shed", w=.36, h=.14, front="louver", wall=m, mat=m, lod="near", seen="typical"))
        else:
            p = spot(s, f, poly, .7, .92, "turbine", 1.6)
            if p is not None: g.on.append(dict(kind="turbine", x=round(float(p[0]), 2), y=round(float(p[1]), 2), w=.36, h=.5, seen="typical"))


def valley(g, mat):
    """Lining of the valleys of a shingle roof: woven shingles, or a strip of metal."""
    if g.sp["line"].get("valley"): return dict(valley=g.sp["line"]["valley"])
    if mat not in SHINGLE: return {}
    r = g.rnd("valley"); return dict(valley="" if r < .62 else "metal_panel_light" if r < .72 else "metal_panel_dark")


def valleys(g):
    """The same where the slopes of two pieces meet: there is one wherever the higher of two planes changes."""
    R = [s for s in g.shells if s.r is not None]; lin = {id(s): valley(g, s.r.mat).get("valley", "copper_brown" if "tile" in s.r.mat or "slate" in s.r.mat else "") for s in R}
    def planes(s):
        for f in s.r.facets: n, c, k = s.r.F.n[f["e"]], s.r.F.c[f["e"]], np.tan(np.radians(s.p["pitch"])); q = Polygon(f["ring"]).buffer(0); yield q, np.array([n[0] * k, n[1] * k, s.p["z"] - c * k])  # z = a x + b y + c
    def draw(p):
        for i, s in enumerate(R):
            for t in R[i + 1:]:
                m = lin[id(s)]
                if not m or not s.poly.buffer(.6).intersects(t.poly): continue
                for qa, a in planes(s):
                    for qb, b in planes(t):
                        d = a - b; L = np.hypot(d[0], d[1]); both = qa.intersection(qb)
                        if L < .08 or both.is_empty or both.area < .05: continue
                        n = d[:2] / L; o = -n * d[2] / L; u = np.array([-n[1], n[0]]); x0, y0, x1, y1 = both.bounds; c = np.array([(x0 + x1) / 2, (y0 + y1) / 2]); o = o + u * float((c - o) @ u); line = shapely.LineString([o - u * 40, o + u * 40]).intersection(both)
                        for l in getattr(line, "geoms", [line]):
                            if l.geom_type != "LineString" or l.length < .5: continue
                            e = np.array(l.coords); mid = e.mean(0); z = float(a[:2] @ mid + a[2])
                            if any(v is not s and v is not t and shapely.contains_xy(v.poly, *mid) and v.top(mid[None])[0] > z + .05 for v in g.shells): continue
                            for h, v in ((a, 1), (b, -1)):  # one strip on either slope, on the side where it is the higher one
                                w = n * v * .085; r = [(*e[0], h[:2] @ e[0] + h[2] + .012), (*e[-1], h[:2] @ e[-1] + h[2] + .012), (*(e[-1] + w), h[:2] @ (e[-1] + w) + h[2] + .012), (*(e[0] + w), h[:2] @ (e[0] + w) + h[2] + .012)]; k = np.cross(np.subtract(r[1], r[0]), np.subtract(r[3], r[0]))[2] > 0; p.poly(r if k else r[::-1], m, lod=(0,))
    if any(lin.values()) and len(R) > 1: stand(g, draw, 0, 0, 0)


def ridges(g):
    """The line of the ridge from afar, where the single caps are no longer drawn; a vent under the ridge cap stands a little higher and shows close by too."""
    b = g.b; tint = g.rooftint()
    for s in g.shells:
        if s.r is None or (s.r.mat not in SHINGLE and "tile" not in s.r.mat and "slate" not in s.r.mat): continue
        for a, c in s.r.lines()["ridge"]:
            L = np.linalg.norm(c - a)
            if L < 2.4 or any(t is not s and shapely.contains_xy(t.poly, *((a + c) / 2)[:2]) and t.top(((a + c) / 2)[None, :2])[0] > a[2] + .1 for t in g.shells): continue
            d = (c - a) / L; n = np.array([-d[1], d[0], 0]); k = np.tan(np.radians(s.p["pitch"])); vent = getattr(g, "ridge_vent", False) and L > 3.5; w = .17 if vent else .13
            def strip(p, a, c, w, up, lod, t):
                for e in (1, -1): r = [a + [0, 0, up], c + [0, 0, up], c + n * e * w + [0, 0, up - k * w], a + n * e * w + [0, 0, up - k * w]]; p.poly(r if e > 0 else r[::-1], s.r.mat, tint=int(np.clip(t, 0, 255)), lod=lod)
            stand(g, lambda p: strip(p, a, c, w, .05, (1,), tint - 26), 0, 0, 0)
            if vent: b_, e_ = a + d * .5, c - d * .5; stand(g, lambda p: (strip(p, b_, e_, w, .085, (0,), tint - 10), [p.poly((lambda r: r if e > 0 else r[::-1])([b_ + n * e * w + [0, 0, .085 - k * w - .05], e_ + n * e * w + [0, 0, .085 - k * w - .05], e_ + n * e * w + [0, 0, .085 - k * w], b_ + n * e * w + [0, 0, .085 - k * w]][::-1]), "shadow_void", lod=(0,)) for e in (1, -1)]), 0, 0, 0)


# ------------------------------------------------------------------------------------------ gables
def attics(g):
    """Something in every gable that is large enough: a small window, or a louvre through which the attic breathes."""
    if g.sp["use"] not in ("house", "residence") or g.sp["line"].get("attic") is False: return
    kind = g.rnd("gable"); siding = g.wmat.startswith("siding") or g.wmat.startswith("stucco")
    for s in g.shells:
        if s.flat or not s.p["gables"] or s.given.get("attic") is False or s.p["deck"]: continue
        hp = dict(s.p, ring=s.ring)
        for f in s.w:
            if f.eave not in s.p["gables"] or f.eave in s.p["inner"] or f.L < 3.0: continue
            us = np.linspace(.2, f.L - .2, 41); P = f.a + f.dir * us[:, None] - f.out * .05; top = M.height(hp, P) - .2; i = int(np.argmax(top)); um = float(us[i]); room = float(top[i]) - f.top
            if room < 1.25 or not .8 < um < f.L - .8: continue
            glass = room > 2.3 and kind < .62; w, h = (.72 if room < 2.9 else .85, 1.05 if room < 2.9 else 1.3) if glass else (.5, .62) if room < 1.8 else (.62, .8); z = f.top + (.3 if glass else .42)
            lid = float(np.interp([um - w / 2 - .16, um + w / 2 + .16], us, top).min()); h = min(h, lid - z - .08)
            if h < .42 or not g.open(f, um - w / 2 - .1, um + w / 2 + .1, z - .1) or not g.free(f, um - w / 2 - .1, um + w / 2 + .1, z - .1, z + h + .1, .02): continue
            z = z + .35 * max(0.0, lid - .1 - z - h); kw = dict(surround=(P_.flat(.09, .022), g.trim["band"])) if siding or not glass else dict(sill=dict(h=.07, out=.04, ext=.04, mat=g.trim["sill"]))
            op = Window(w, h, Sash(2, 2, 2) if glass and kind < .4 else Sash(1, 1) if glass else Louver(pitch=.1, mat=WHITE), depth=.07, frame=.045, mat=g.trim["frame"] if glass else WHITE, **kw)
            f.put(op, um, round(z, 3), use="bedroom", floor=round(z - .5, 2), room=int(g.rnd("attic", f.i) * 255)); g.reserve(f, um - w / 2 - .1, um + w / 2 + .1, z - .1, z + h + .1)


# ------------------------------------------------------------------------------------------ behind the house
def back(g):
    """A back door where nobody has read one off a picture, with a stoop or a wooden deck down to the garden, and the window of the kitchen beside it. It is no entrance of the building for the game."""
    q = g.sp; g.back_door = None
    if q["use"] != "house" or q["line"].get("back") is False or sum(s.poly.area for s in g.shells) < 62 or any(rear(g, r["f"]) for r in g.done_doors): return
    z0 = q["z0"]; w, h = .92, 2.1; C = []
    for f in g.sides():
        if not rear(g, f) or f.L < 2.6 or f.shell.given.get("blank"): continue
        for u in np.arange(.85, f.L - .8, .35):
            gm = max(g.ground(f, u + k, o) for k in (-.5, 0, .5) for o in (.15, .6)); gd = float(np.median([g.ground(f, u + k, 1.3) for k in (-.5, 0, .5)])); z = z0 if gm < z0 - .02 else gm + .02
            if z > z0 + .4 or z - gd > 2.2: z = gm + .03  # the garden lies a storey lower: a door of the basement
            if z < z0 - 1.9 and abs(z - g.level[-1]) > .75 or z + h > f.top - .12 or z - gd > 2.5: continue
            if not g.open(f, u - .7, u + .7, min(z, gm) + .3) or not g.free(f, u - .56, u + .56, -99, z + h + .1) or not clear(g, f, u - .62, u + .62, 1.5, paved=True): continue
            C.append((abs(u / f.L - (.36 if g.rnd("backside") < .5 else .64)) * 4 + (0 if f.shell.p is g.main else 1.5) - min(f.L, 9) * .25 + max(0, z - gd) * .3 + (2.5 if z < z0 - 1.5 else 0), f, float(u), float(z), gd))
    if not C: return
    _, f, u, z, gd = min(C, key=lambda c: c[0]); drop = z - gd; b = g.b; lite = g.rnd("backdoor")
    f.put(Door(w, h, leaves=1, leaf=Leaf("gp", (.5,), muntins=(3, 3) if lite < .5 else (1, 1), handle="knob"), mat=WHITE if lite < .7 else "wood_door", frame=.055, depth=.1, mark=False, reader=False, surround=(P_.flat(.09, .02), g.trim["band"]) if not g.wmat in BRICK else None), u, z); g.reserve(f, u - .6, u + .6, -99, z + h + .14); g.back_door = (f, u, z)
    wood = drop > 1.15 or g.rnd("deck") < .6 and drop > .3; done = False  # nobody pours a high flight of concrete behind a house
    for W_, D_ in ((4.4, 3.0), (3.6, 2.6), (2.9, 2.3), (1.9, 1.6))[:4 if drop > 1.15 else 3] if wood else ():
        for off in (.9, -.9, 0, 1.5, -1.5) if W_ > 2 else (.25, -.25, 0):
            a, c = u - W_ / 2 + off, u + W_ / 2 + off
            if a < .15 or c > f.L - .15 or not (a < u - .6 and c > u + .6): continue
            k = g.over(f, a, c)
            if f.gr[k].max() > z - .24 or not g.open(f, a, c, z - .1) or not clear(g, f, a, c, D_ + .3) or max(g.ground(f, x, o) for x in (a, u, c) for o in (.5, D_)) > z - .22: continue
            deck(g, f, a, c, D_, z, u); done = True; break
        if done: break
    if not done:
        mat = "brick_red" if g.wmat in BRICK and g.rnd("stoop") < .5 else "step_concrete"; n, hh, o = g.flight(f, u, 1.25, z, 1.05, mat)
        with f.on(u, z) as p:
            if n == 0: p.extrude([(-.62, -1.05), (.62, -1.05), (.62, 0), (-.62, 0)], -.5, 0, mat, cap_mat="step_concrete", collide=True)
            else:
                p.steps(1.25, n, hh, .3, mat, landing=1.05, side_mat=mat, below=.6)
                if n >= 3: [p.handrail([(e * .57, -.2, 0), (e * .57, -1.0, 0), (e * .57, -o + .05, -(n - 1) * hh)], end=.15, rails=1, post=1.5) for e in (-1, 1)]
        g.reserve(f, u - .7, u + .7, -99, z + .05)
    with f.on(u + (.75 if g.rnd("bl") < .5 else -.75), z + 1.9) as p:
        if .2 < u + .75 < f.L - .2 and u - .75 > .2: p.wall_light("pack")
    K = dict(q["window"]); sill = 1.08  # the window over the kitchen sink
    for e in (1, -1) if g.rnd("sink") < .5 else (-1, 1):
        if K and z > z0 - .5 and g.window_at(f, u + e * (.62 + .5 + .45), 0, {**K, "kind": "sash", "w": .95, "h": 1.0, "sill": sill, "shutters": None, "panes": K.get("panes") if K.get("kind") == "sash" else "1/1"}, room=77): break


def deck(g, f, a, c, D, z, door):
    """Wooden deck behind a house: boards on posts, a railing with pickets, and stairs along the wall down to the garden (straight out where there is no room beside it)."""
    b = g.b; m = ("wood_weathered", "wood_deck", "wood_silver")[int(g.rnd("deckmat") * 3)]; W = c - a; mid = (a + c) / 2; ground = lambda x, y: g.ground(f, mid + x, -y); go, wide = .27, min(1.05, D - .45); away = 1 if door - a < c - door else -1
    for e in (away, -away, 0):
        for n in range(1, 18):
            x, y = (e * (W / 2 + n * go), wide / 2 - D) if e else (away * (W / 2 - .62), -D - n * go); h = (z - .03 - ground(x, y)) / n
            if h <= .19: break
        lo, hi = sorted((mid + e * W / 2, mid + e * (W / 2 + n * go + .4))) if e else (0, 0)
        if not e or clear(g, f, lo + .02, hi, D, gap=.2): break
    h = max(h, .08); rail = z - min(ground(x, -D) for x in (-W / 2, 0, W / 2)) > .5; w = W / 2 - .05
    with f.on(mid, z) as p:
        p.extrude([(-W / 2, -D), (W / 2, -D), (W / 2, -.03), (-W / 2, -.03)], -.24, -.03, m, cap_mat=m, collide=True)
        for x in np.linspace(-W / 2 + .1, W / 2 - .1, 3 if W > 2.4 else 2): p.box(x - .06, x + .06, -D + .06, -D + .18, ground(x, -D + .1) - z - .2, -.24, m, skip="TD", lod=MID)
        with p.at(e * W / 2, wide / 2 - D, -.03, rot=90 * e) if e else p.at(away * (W / 2 - .62), -D, -.03) as t:
            t.steps(wide, n, h, go, m, landing=0, side_mat=m, below=.12); t.quad((wide / 2, 0, -n * h - .12), (-wide / 2, 0, -n * h - .12), (-wide / 2, 0, 0), (wide / 2, 0, 0), m)
            if n > 3: [t.handrail([(s * (wide / 2 - .04), -.05, 0), (s * (wide / 2 - .04), -(n - 1) * go, -(n - 1) * h)], h=.9, rails=2, post=1.3, mat=m, r=.026) for s in ((e,) if e else (-1, 1))]
        if e: L = [[(-e * w, -.1, -.03), (-e * w, -D + .05, -.03), (e * w, -D + .05, -.03)]] + ([[(e * w, -.1, -.03), (e * w, wide - D + .02, -.03)]] if D - wide > .4 else [])
        else: q = sorted((away * (W / 2 - .62) - .56, away * (W / 2 - .62) + .56)); L = [[(-w, -.1, -.03), (-w, -D + .05, -.03)] + ([(q[0], -D + .05, -.03)] if q[0] + w > .25 else []), ([(q[1], -D + .05, -.03)] if w - q[1] > .25 else []) + [(w, -D + .05, -.03), (w, -.1, -.03)]]
        for l in L if rail else (): p.handrail(l, h=.92, kind="pickets", mat=m, spacing=.14)
    if rail:  # from afar only the rail on top is seen
        def far(p):
            for l in L:
                for s, t in zip(l[:-1], l[1:]): s, t = np.array(s), np.array(t); d = (t - s)[:2] / max(np.hypot(*(t - s)[:2]), 1e-6); o = np.array([-d[1], d[0], 0]) * .05; k = np.array([0, 0, .92]); r = [s + o + k, s - o + k, t - o + k, t + o + k]; p.poly(r, m, lod=(1,))
        o = f.point(mid); stand(g, far, float(o[0]), float(o[1]), z, turned(f))
    g.reserve(f, a - .05, c + .05, -99, z + .05); g.pads.append(plan(f, a, c, D))
    if e: g.pads.append(plan(f, lo, hi, D)); g.reserve(f, lo, hi, -99, z - .9)
    else: g.pads.append(plan(f, mid + away * (W / 2 - .62) - .6, mid + away * (W / 2 - .62) + .6, D + .3 + n * go))


def condenser(g):
    """The condenser of the air conditioning on its slab at the back or at a side, with its wires up the wall."""
    q = g.sp; A = sum(s.poly.area for s in g.shells)
    if q["use"] != "house" or q["line"].get("back") is False or A < 62: return
    C = []
    for f in g.sides():
        if front(g, f) or f.L < 2.2 or f.shell.given.get("blank") == "open": continue
        for u in np.arange(.75, f.L - .7, .4):
            k = g.over(f, u - .5, u + .5); gr = float(f.gr[k].max())
            if not g.open(f, u - .6, u + .6, gr + .4) or not g.free(f, u - .55, u + .55, gr - .4, gr + 1.0, .02) or not clear(g, f, u - .5, u + .5, 1.35, gap=.25): continue
            C.append((g.rnd("ac", f.i, round(float(u), 1)) * .6 + (0 if rear(g, f) else .35) + (min(u, f.L - u) > 2.6) * .4, f, float(u), gr))
    n = 1 + (A > 210); done = []
    for _, f, u, gr in sorted(C, key=lambda c: c[0]):
        if len(done) >= n: break
        if any(np.hypot(*(f.point(u) - v)) < 1.25 for v in done): continue
        done.append(f.point(u)); s = .72 + .12 * g.rnd("acs"); hh = .72 + .22 * g.rnd("ach", len(done)); lo = min(g.ground(f, u + x, o) for x in (-.45, .45) for o in (.35, 1.3))
        def draw(p):
            with p.at(0, -.82, gr) as t: t.box(-.5, .5, -.5, .5, lo - gr - .1, .06, "step_concrete", skip="D", lod=(0,)); t.at(0, 0, .06).__enter__().condenser(s, s, hh, stand=.03, mat="hvac_tan" if g.rnd("accol") < .4 else "hvac"); t.collide_box(-.45, .45, -.45, .45, 0, hh)
            p.junction_box(.5, gr + 1.15, .2, .28, .09, "metal_panel_light"); p.conduit([(.5, gr + .25), (.5, gr + 1.0)], .016, "metal_panel_light", box=False)
        o = f.point(u); stand(g, draw, float(o[0]), float(o[1]), 0.0, turned(f)); g.reserve(f, u - .5, u + .62, gr - .4, gr + 1.4)


# ------------------------------------------------------------------------------------------ shop fronts
CLOTH = (("roof_copper", (150, 184, 170)), ("paint_green", (45, 76, 59)), ("paint_navy", (38, 48, 72)), ("paint_hospital", (33, 90, 150)), ("cloth_red", (140, 40, 40)), ("paint_black", (30, 30, 30)), ("metal_panel_light", (165, 170, 178)), ("cloth_white", (210, 210, 206)))
def cloth(rgb): return min(CLOTH, key=lambda c: sum((a - b) ** 2 for a, b in zip(c[1], rgb)))[0]


def shades(g):
    """Canopies and awnings that the table has read off photographs of the shop fronts: [(row, wall, left end, right end along it)]."""
    if not hasattr(g, "_shades"):
        g._shades = []
        for r in g.sp["line"].get("fronts") or ():
            k = r.get("canopy") or r.get("awning")
            if not k: continue
            for f in g.sides():
                if abs((f.head - r["side"] + 180) % 360 - 180) > 25: continue
                o = g.left(f) - float(f.a @ f.dir); a, c = (o + v for v in k.get("w", (r["from"], r["to"])))
                if -1.2 < a and c < f.L + 1.2 and g.open(f, max(a, 0) + .4, min(c, f.L) - .4, k["z"]): g._shades.append((r, f, a, c)); break
    return g._shades


def shaded(g, f, u): return any(w is f and a - .3 < u < c + .3 for _, w, a, c in shades(g))


def awnings(g):
    """Draw them."""
    for r, f, a, c in shades(g):
        if "canopy" in r:
            k = r["canopy"]; h = float(k["h"]); m = k["mat"] if k["mat"] in MAT else WHITE
            with f.on((a + c) / 2, k["z"]) as p:
                p.canopy(c - a, k["out"], h, m, rods=0)
                if k.get("edge"): W = (c - a) / 2 + .012; [p.box(x0, x1, y0, y1, h * .3, h * .72, cloth(k["edge"]), lod=MID) for x0, x1, y0, y1 in ((-W, W, -k["out"] - .012, -k["out"] + .02), (-W, -W + .03, -k["out"] + .02, 0), (W - .03, W, -k["out"] + .02, 0))]
        else:
            k = r["awning"]; m = k["mat"] if k["mat"] in MAT else cloth(k["rgb"]); out, drop = float(k["out"]), float(k["drop"]); note = k["mat"] + " " + k.get("note", "")
            with f.on((a + c) / 2, k["z"]) as p:
                if out < 1.3: p.box((a - c) / 2, (c - a) / 2, -out, 0, -.09, 0, m, lod=ALL); [p.pipe([(x, -out * .85, 0), (x, 0, .45)], .012, "aluminium", n=(5, 0, 0), caps=False) for x in ((a - c) / 2 + .12, (c - a) / 2 - .12)]
                else:
                    p.awning(c - a, out, drop, m, valance=.22, kind="barrel" if "vault" in note else "slope")
                    if "post" in note:
                        for x in np.linspace((a - c) / 2 + .1, (c - a) / 2 - .1, 6): q = f.point((a + c) / 2 + x, out - .1); p.pipe([(x, .1 - out, float(g.b.ground(*q)) - k["z"] - .05), (x, .1 - out, -drop - .05)], .03, WHITE, n=(6, 4, 0), caps=False)
        g.reserve(f, a - .05, c + .05, k["z"] - (.3 if "canopy" in r else drop + .3), k["z"] + .5)


# ------------------------------------------------------------------------------------------ long walls
def runs(g, f, least):
    """Stretches of a wall with neither window nor door nor anything built against it: [(from, to)]."""
    us = np.arange(.05, f.L, .1); busy = f.top - np.interp(us, f.us, np.maximum(f.cover, f.gr)) < 2.3
    for a, c, z0, z1 in f.res:
        if z1 > float(np.interp((a + c) / 2, f.us, f.gr)) + 1.5 and (c - a > .3): busy |= (us > a) & (us < c)
    e = np.flatnonzero(np.diff(np.r_[1, busy.astype(int), 1])); return [(float(us[i]), float(us[j - 1])) for i, j in zip(e[::2], e[1::2]) if us[j - 1] - us[i] > least]


def fill(g):
    """Nobody builds a wall as long as a lorry with nothing in it. Where the table and the rule left one blank a house gets small windows, any other building what such walls have: a small window high up, a
    louvre, a steel door with its light, the cabinet of the meters."""
    q = g.sp; home = q["use"] in ("house", "residence"); z0 = g.level[0]
    from special import SPECIAL
    if q["line"].get("fill") is False or q["use"] in ("church", "parking") or g.id in SPECIAL and not home or sum(s.poly.area for s in g.shells) < 48: return
    for f in g.sides():
        if f.L < 4.8 or f.shell.given.get("blank") or f.shell.p["deck"]: continue
        for a, c in runs(g, f, 4.7 if home else 5.2):
            n = max(1, int(round((c - a) / (4.3 if home else 5.0)))); seq = "wldmwlwmw" if not front(g, f) else "wwwwwwwww"; j = int(g.rnd("fill", f.i, round(a)) * 9)
            for i in range(n):
                u = a + (i + .5) * (c - a) / n; k = g.over(f, u - .6, u + .6); gr = float(f.gr[k].max()); roof = float(f.cover[k].max()); W = q["window"] or {}
                if home and roof > gr + 1.0:  # above a lower roof of the house
                    st = max((v for v in g.level if v >= 0 and g.level[v] <= roof + .3), default=0); h = min(W.get("h", 1.4), f.top - .25 - roof - .4); z = max(g.level[st] + W.get("sill", .8), roof + .3)
                    if h > .5: g.window_at(f, u, st, {**W, "h": min(h, f.top - .25 - z), "sill": z - g.level[st], "shutters": None}, room=60 + i)
                    continue
                room = f.top - gr
                if home:
                    h = 1.05 if room > 2.75 and g.rnd("fh", f.i) < .55 else .72; z = min(z0 + 1.15 if room < 3.4 else max(z0 + 1.15, gr + 1.2), f.top - .3 - h)
                    if z < gr + .55: h, z = .5, f.top - .85
                    if z > gr + .5: g.window_at(f, u, 0, {**(q["window"] or {}), "kind": "sash" if h > .8 else "fixed", "panes": (q["window"] or {}).get("panes", "1/1") if h > .8 and (q["window"] or {}).get("kind") == "sash" else "1/1" if h > .8 else "2x1", "w": .8, "h": h, "sill": z - z0, "shutters": None, "shape": None, "niche": None, "clear": .3, "why": "a small window that breaks up a bare wall, guessed: no photograph shows it"}, room=60 + i)
                    continue
                what = seq[(i + j) % 9]
                if what == "d":
                    if room > 2.9 and float(np.ptp(f.gr[k])) < .14 and not any(e["f"] is f for e in g.done_doors) and g.free(f, u - .7, u + .7, -99, gr + 2.7) and clear(g, f, u - .62, u + .62, 1.2, paved=True):
                        f.put(Door(.95, 2.1, leaves=1, leaf=Leaf("p", (), handle="lever", kick=.0), mat="metal_panel_dark" if g.rnd("sd") < .5 else "metal_panel_light", frame=.05, depth=.1, kind="service", mark=False, reader=False), u, gr + .03); g.reserve(f, u - .62, u + .62, -99, gr + 2.3)
                        with f.on(u, gr + 2.36) as p: p.wall_light("pack")
                        continue
                    what = "l"
                if what == "m":
                    if room > 2.6 and g.free(f, u - .5, u + .8, gr + .3, gr + 2.2) and clear(g, f, u - .5, u + .7, .5, paved=True):
                        with f.on(u, gr) as p: p.box(-.36, .06, -.2, 0, .75, 1.75, "metal_panel_light", skip="B", lod=MID); p.junction_box(.34, 1.45, .26, .36, .12, "metal_panel_light"); p.junction_box(.34, 1.0, .22, .3, .1, "metal_panel_dark"); p.conduit([(-.15, 1.75), (-.15, f.top - gr - .1)], .024, "galvanized", box=False); p.conduit([(.06, 1.1), (.23, 1.1)], .02, "galvanized", box=False)
                        g.reserve(f, u - .4, u + .55, gr, f.top); continue
                    what = "w"
                if what == "l":
                    h = .6; z = min(gr + 2.35, f.top - .45 - h)
                    if z > gr + 1.2 and g.free(f, u - .55, u + .55, z - .05, z + h + .05) and g.open(f, u - .6, u + .6, z - .2): f.put(Window(1.0, h, Louver(pitch=.1, mat="metal_panel_light"), depth=.07, frame=.045, mat="metal_panel_light"), u, z, floor=round(z - 1.0, 2)); g.reserve(f, u - .55, u + .55, z - .05, z + h + .05); continue
                h = .75; z = min(max(z0, gr) + 2.0, f.top - .5 - h)
                if z > gr + .9: g.window_at(f, u, 0, {**(q["window"] or {}), "kind": "fixed", "panes": "2x1", "w": 1.2, "h": h, "sill": z - z0, "shutters": None, "shape": None, "niche": None, "lintel": False}, room=60 + i)


# ------------------------------------------------------------------------------------------ flat roofs
def flat(g):
    """Way out for the rain and a vent on the flat roofs of a house that has no roof file."""
    for i, s in enumerate(s for s in g.shells if s.flat and s.poly.area > 22):
        q = s.poly.buffer(-.8)
        if q.is_empty: continue
        for t in g.shells:
            if t is not s: q = q.difference(t.poly.buffer(.6))
        q = max(getattr(q, "geoms", [q]), key=lambda h: h.area) if not q.is_empty else q
        if q.is_empty or q.area < 6: continue
        x0, y0, x1, y1 = q.bounds; k = 0; want = 1 + (s.poly.area > 90) + (s.poly.area > 200)
        for j in range(50):
            p = Point(x0 + (x1 - x0) * g.rnd("flat", i, j, "x"), y0 + (y1 - y0) * g.rnd("flat", i, j, "y"))
            if k >= want + 1: break
            if not q.contains(p) or any("x" in t and np.hypot(t["x"] - p.x, t["y"] - p.y) < 2.2 for t in g.on) or not lone(g, s, (p.x, p.y), 1.0): continue
            g.on.append(dict(kind="drain", x=round(p.x, 2), y=round(p.y, 2), r=.14, sump=.8, seen="typical") if k < want else dict(kind="vent_pipe", x=round(p.x, 2), y=round(p.y, 2), seen="typical")); k += 1


def open_spot(g, s):
    """A point of a flat roof with nothing above it."""
    q = s.poly.buffer(-.4)
    if q.is_empty: return None
    if not hasattr(g, "_top"): g._top = roofjson.Top(g.b)
    x0, y0, x1, y1 = q.bounds; X, Y = np.meshgrid(np.linspace(x0, x1, 13), np.linspace(y0, y1, 13)); P = np.vstack([np.array(q.representative_point().coords), np.c_[X.ravel(), Y.ravel()]]); P = P[shapely.contains_xy(q, P[:, 0], P[:, 1])]; z, i = g._top(P); k = np.flatnonzero((i >= 0) & (np.abs(z - s.p["z"]) < .3)); k = [j for j in k if g._top.m[i[j]] == MAT[s.skin[0]]]
    return tuple(P[k[0]]) if k else None


# ------------------------------------------------------------------------------------------ large dormers and cross gables of the table
def dormer(g, t):
    """dict(x, y, w, h, kind gable|hip|shed, pitch, win=[w, h, cols, rows], n windows side by side, wall, mat): a dormer of any size, its front at (x, y) of the house, looking down the slope there."""
    s = under(g, (t["x"], t["y"]))
    if s is None or not shapely.contains_xy(Polygon(s.ring), t["x"], t["y"]): print(g.id, "dormer outside the roof", t); return
    r = s.r; f = r._facet_at(t["x"], t["y"]); d = r.F.d[f["e"]]; k = np.tan(np.radians(s.p["pitch"])); z0 = r.height(t["x"], t["y"]); w, h = float(t["w"]), float(t["h"]); kind = t.get("kind", "gable"); th = np.tan(np.radians(float(t.get("pitch", 35.0 if kind != "shed" else 8.0)))); a = w / 2; wall = t.get("wall") or ("siding_white" if g.wmat in BRICK else g.wmat); wt = None if t.get("wall") or g.wmat in BRICK else g.sp["wall"][-1]["tint"]; m = r.mat; mt = r.tint if t.get("mat") is None else 128; m = cover(t["mat"]) if t.get("mat") else m
    up = np.array(r.F.n[f["e"]], float)[:2]; w_ = [r.height(t["x"] + up[0] * v, t["y"] + up[1] * v) if shapely.contains_xy(Polygon(s.ring), t["x"] + up[0] * v, t["y"] + up[1] * v) else -99 for v in np.arange(0, 14, .1)]; run = float(np.argmax(w_)) * .1  # from its front to the ridge
    if kind == "shed" and h / max(k - min(th, k * .6), .05) > run - .1: th = max(k - h / max(run - .1, .5), .02)
    if kind != "shed" and h + a * th > k * run - .08: th = max(.12, (k * run - .08 - h) / a)
    rise = a * th if kind != "shed" else 0.0; o = float(t.get("over", .16)); win = t.get("win", [.8, max(.5, min(1.2, h - .35)), 2, 2] if h > .8 else None); n = int(t.get("n", max(1, round(w / 2.2)) if win and kind == "shed" else 1)); xs = [(i + .5) * (w - .5) / n + .25 - a for i in range(n)] if win else []; q0 = float(t.get("sill", .12 if win and h - win[1] < .5 else h - win[1] - .22 if win else 0))
    n_ = r.F.n[f["e"]]; e_ = np.array([-n_[1], n_[0]]); q_ = np.array([t["x"], t["y"]]); g.bigs.append(Polygon([q_ + e_ * (s_ * (a + .6)) + n_ * v for s_, v in ((-1, -.8), (1, -.8), (1, (h + rise) / max(k - (min(th, k * .6) if kind == "shed" else 0), .05) + .5), (-1, (h + rise) / max(k - (min(th, k * .6) if kind == "shed" else 0), .05) + .5))]).buffer(0))
    with g.b.at(t["x"], t["y"], z0, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as p:
        F = [(-a, 0, -.08), (a, 0, -.08), (a, 0, h)] + ([(0, 0, h + rise)] if kind == "gable" else []) + [(-a, 0, h)]
        if win:
            wn = Window(win[0], win[1], Sash(int(win[2]), max(1, int(win[3]) // 2)) if win[1] > win[0] * .9 else Fixed(int(win[2]), int(win[3])), depth=.05, frame=.05, mat=WHITE, surround=(P_.flat(.08, .02), WHITE), lod2=False); x0, x1, v0, v1 = wn.cell(0); H = [[(x + x0, 0, q0 + v0), (x + x0, 0, q0 + v1), (x + x1, 0, q0 + v1), (x + x1, 0, q0 + v0)] for x in xs]; p.poly(F, wall, holes=H, lod=MID, tint=wt); b0, b1, c0, c1 = wn.bounds()
            for x in xs: p.put(wn.part(wall), x, 0, q0, lod=MID); p.quad((x + b0, -.03, q0 + c0), (x + b1, -.03, q0 + c0), (x + b1, -.03, q0 + c1), (x + b0, -.03, q0 + c1), wn.glass, lod=FAR)
            p.poly(F, wall, lod=FAR, tint=wt)
        else: p.poly(F, wall, tint=wt)
        sl = min(th, k * .6) if kind == "shed" else 0.0; yc = h / (k - sl)
        for e in (-1, 1): c = [(e * a, 0, -.08), (e * a, 0, h), (e * a, yc, h + sl * yc)]; p.poly(c if e < 0 else c[::-1], wall, tint=wt)
        if kind == "shed":
            kk = min(th, k * .6); y1 = h / (k - kk); A = [(-a - o, -o, h - o * kk + .02), (a + o, -o, h - o * kk + .02), (a + o, y1, h + kk * y1 + .02), (-a - o, y1, h + kk * y1 + .02)]; p.poly(A, m, tint=mt); B = [(x, y, z - .13) for x, y, z in A[:2]]; p.quad(B[0], B[1], A[1], A[0], WHITE); p.quad((-a, 0, h - .1), (a, 0, h - .1), B[1], B[0], WHITE, lod=MID)
            for e in (-1, 1): c = [(e * (a + o), -o, h - o * kk - .11), (e * (a + o), y1, h + kk * y1 - .11), (e * (a + o), y1, h + kk * y1 + .02), (e * (a + o), -o, h - o * kk + .02)]; p.poly(c if e > 0 else c[::-1], WHITE, lod=MID)
            return
        e_ = h - o * th; top = h + rise; yb, ye = top / k + .05, max(e_, 0) / k; yf = a if kind == "hip" else 0.0
        for e in (-1, 1):
            c = [(e * (a + o), -o, e_ + .03), (0, yf - o, top + .03), (0, yb, top + .03), (e * (a + o), ye, e_ + .03)]; c = c if e < 0 else c[::-1]; p.poly(c, m, tint=mt); p.poly([(x, y, z - .07) for x, y, z in c[::-1]], WHITE, lod=MID)
            c = [(e * (a + o), -o, e_ - .05), (e * (a + o), ye, e_ - .05), (e * (a + o), ye, e_ + .03), (e * (a + o), -o, e_ + .03)]; p.poly(c if e > 0 else c[::-1], WHITE, lod=MID)
            if kind == "gable": c = [(e * (a + o), -o, e_ - .1), (e * (a + o), -o, e_ + .03), (0, -o, top + .03), (0, -o, top - .1)]; p.poly(c if e > 0 else c[::-1], WHITE)
        if kind == "hip": p.poly([(-a - o, -o, e_ + .03), (a + o, -o, e_ + .03), (0, yf - o, top + .03)], m, tint=mt); p.quad((-a - o, -o, e_ - .08), (a + o, -o, e_ - .08), (a + o, -o, e_ + .03), (-a - o, -o, e_ + .03), WHITE)


# ------------------------------------------------------------------------------------------ in the order of build.py
def early(g): g.bigs = []; awnings(g); stacks(g); back(g)


def ends(g):
    """Where the front of a house stands back under its roof as a portico the kit closes the eaves at the ends only from the front; from behind one looked into them."""
    for s in g.shells:
        if not s.cut or s.r is None: continue
        W, R = np.asarray(s.wall, float), np.asarray(s.ring, float); y = float(W[:, 1].min()); x0, x1 = R[:, 0].min(), R[:, 0].max(); w0, w1 = W[W[:, 1] < y + .1, 0].min(), W[W[:, 1] < y + .1, 0].max()
        for a, c in ((x0, w0), (w1, x1)):
            if c - a > .05: z0, z1 = s.p["z"] - .13, s.r.height((a + c) / 2, y) - .12; stand(g, lambda p: p.quad((c, y, z0), (a, y, z0), (a, y, z1), (c, y, z1), WHITE), 0, 0, 0)


def yards(g):
    """Open places inside the recorded outline, a car park for example. Table key `yards`: [{"box": [x0, y0, x1, y1], "mat", "lines": [[x0, y0, x1, y1], ...]}].
    The ground of the site is cut out along the outline of a house: a sheet on the height of the terrain closes it, and people can walk on it."""
    b = g.b
    for q in g.sp["line"].get("yards") or ():
        x0, y0, x1, y1 = q["box"]; X, Y = np.linspace(x0, x1, max(2, int((x1 - x0) / 1.5) + 1)), np.linspace(y0, y1, max(2, int((y1 - y0) / 1.5) + 1)); H = lambda x, y: np.asarray(b.ground(np.asarray(x, float), np.asarray(y, float)), float) + .015
        P = np.array([[[x, y, float(H(x, y))] for x in X] for y in Y]); b.grid(P, q.get("mat", "asphalt"), flip=True, lod=(0, 1)); C = P[np.ix_([0, -1], [0, -1])]; b.quad(C[0, 0], C[0, 1], C[1, 1], C[1, 0], q.get("mat", "asphalt"), lod=FAR)
        n, m = P.shape[:2]; k = np.arange(n * m).reshape(n, m); a, c, d, e = k[:-1, :-1].ravel(), k[:-1, 1:].ravel(), k[1:, 1:].ravel(), k[1:, :-1].ravel(); b.collide(P.reshape(-1, 3), np.r_[np.c_[a, c, d], np.c_[a, d, e]])
        for E, o in ((P[0], (0, -1)), (P[-1][::-1], (0, 1)), (P[:, 0][::-1], (-1, 0)), (P[:, -1], (1, 0))): b.grid(np.stack([E - [0, 0, .35], E]), "concrete_cast", flip=True, lod=(0,))
        for u0, v0, u1, v1 in q.get("lines", ()):  # painted lines
            d = np.array([u1 - u0, v1 - v0]); L = float(np.hypot(*d)); d /= L; t = np.array([-d[1], d[0]]) * .05; z = lambda v: float(H(*v)) + .012; A, B = np.array([u0, v0]), np.array([u1, v1]); b.quad(*[np.r_[v, z(v)] for v in (A - t, B - t, B + t, A + t)], "paint_white", lod=(0, 1))


def patio(g):
    """Tables under parasols on a terrace. Table key `patio`: {"z": floor, "mat": cloth, "tint", "at": [[x, y], ...]}."""
    q = g.sp["line"].get("patio")
    if not q: return
    for i, (x, y) in enumerate(q["at"]):
        with g.b.at(x, y, q["z"], rot=float(g.rnd("sun", i)) * 45) as p:
            m, t = q.get("mat", "cloth_white"), q.get("tint", 128); r, lo, hi = 1.35, 2.1, 2.68; A = np.radians(np.arange(8) * 45); E = np.c_[np.cos(A) * r, np.sin(A) * r, np.full(8, lo)]; top = np.array([0, 0, hi])
            for k in range(8): a, c = E[k], E[(k + 1) % 8]; p.poly([top, a, c], m, tint=t); p.quad(a - [0, 0, .13], c - [0, 0, .13], c, a, m, tint=t - 12, lod=(0,))
            p.pipe([(0, 0, 0), (0, 0, hi)], .022, "aluminium", n=(6, 3, 0), caps=False); p.revolve(Profile(.02, .70).to(.46, .70).to(.46, .74).to(.02, .74), "paint_charcoal", n=(10, 0, 0), caps=False); p.box(-.45, .45, -.45, .45, .70, .74, "paint_charcoal", lod=(1,))
            for a in (45, 135, 225, 315):  # chairs of steel tube
                with p.at(rot=a + 12 * (g.rnd("chair", i, a) - .5)) as c: c.box(-.21, .21, -.95, -.55, .42, .455, "paint_black", lod=(0,)); c.box(-.21, .21, -.97, -.945, .455, .84, "paint_black", lod=(0,)); [c.box(u - .012, u + .012, v - .012, v + .012, 0, .42, "paint_black", skip="UD", lod=(0,)) for u in (-.19, .19) for v in (-.93, -.57)]
            p.shadow_box(-r * .7, r * .7, -r * .7, r * .7, lo, lo + .2)


def wells(g):
    """Machines of a pitched roof often stand in a well cut into the slope: a level floor at about the height of the eave, a wall where the slope goes on. Table key `wells`:
    [{"box": [x0, y0, x1, y1], "z": floor, "mat", "wall", "floor": box of the floor if it is smaller}]. Everything of the roof above the floor inside the box goes, at every stage; floor and walls take its place."""
    from kit.mesh import Geo
    W = g.sp["line"].get("wells") or (); b = g.b
    if not W: return
    H = lambda x, y: max([s.top(np.array([[x, y]]))[0] for s in g.shells if s.r is not None and shapely.contains_xy(Polygon(s.ring), x, y)] or [-1e3])
    for v in b._walls + b._roofs: v.finish(); v.finish = lambda: None  # the kit draws walls and slopes last of all; here they have to be there to be cut
    for q in W:
        x0, y0, x1, y1 = q["box"]; zf = float(q["z"]); out = []
        for l in range(3):
            G = Geo()
            for P, N, T, E, I in _pieces(b.geo[l]):
                t = P[I]; k = (t[..., 0].max(1) > x0) & (t[..., 0].min(1) < x1) & (t[..., 1].max(1) > y0) & (t[..., 1].min(1) < y1) & (t[..., 2].max(1) > zf + .02)
                if not k.any(): G.add(P, N, T, E, I); continue
                A = np.c_[P, N, T].astype(float); V, F, X = [A], [I[~k]], [E]; n = len(A)
                for tri in I[k]:
                    rest = A[tri]; e = E[tri[:1]]
                    for ax, v, sg in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1), (2, zf, 1)):  # what lies outside of this plane stays
                        d = (rest[:, ax] - v) * sg; keep, inn = [], []
                        for i in range(len(rest)):
                            j = (i + 1) % len(rest); (inn if d[i] > 0 else keep).append(rest[i])
                            if d[i] * d[j] < 0: c = rest[i] + (rest[j] - rest[i]) * (d[i] / (d[i] - d[j])); keep.append(c); inn.append(c)
                        if len(keep) > 2: m = len(keep); V.append(np.array(keep)); X.append(np.repeat(e, m, 0)); F.append(np.array([[n, n + i, n + i + 1] for i in range(1, m - 1)])); n += m
                        rest = np.array(inn)
                        if len(rest) < 3: break
                V = np.concatenate(V); F = np.concatenate([f for f in F if len(f)]) if any(len(f) for f in F) else np.zeros((0, 3), int); u, inv = np.unique(F, return_inverse=True)
                if len(u): nn = V[u, 3:6]; G.add(V[u, :3], nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None], V[u, 6:], np.concatenate(X)[u], inv.reshape(-1, 3))
            b.geo[l] = G
        X0, Y0, X1, Y1 = q["box"]; x0, y0, x1, y1 = q.get("floor", q["box"]); shut = (X0 > x0 - .01, Y0 > y0 - .01, X1 < x1 + .01, Y1 < y1 + .01)  # the box may reach beyond the eave, to take gutter and soffit along: on that side the well is open
        m, w = q.get("mat", "roof_membrane_grey"), q.get("wall", "stucco_grey"); b.quad((x0, y0, zf), (x1, y0, zf), (x1, y1, zf), (x0, y1, zf), m)
        for a, c, o, k in zip(((x0, y1), (x0, y0), (x1, y0), (x1, y1)), ((x0, y0), (x1, y0), (x1, y1), (x0, y1)), ((-.05, 0), (0, -.05), (.05, 0), (0, .05)), shut):  # each wall up to the slope behind it
            if not k: continue
            a, c = np.array(a, float), np.array(c, float); L = float(np.hypot(*(c - a))); n = max(1, int(np.ceil(L / 1.5))); U = np.linspace(0, 1, n + 1); z = np.array([H(*(a + (c - a) * np.clip(u, .01, .99) + o)) for u in U]); z = np.where(z < zf + .03, zf, z)
            if np.abs(z - (z[0] + (z[-1] - z[0]) * U)).max() < .03: n, U, z = 1, U[[0, -1]], z[[0, -1]]
            for i in range(n):
                if max(z[i], z[i + 1]) > zf + .02: p0, p1 = a + (c - a) * U[i], a + (c - a) * U[i + 1]; r = [(*p0, zf), (*p1, zf)] + ([(*p1, z[i + 1])] if z[i + 1] > zf else []) + ([(*p0, z[i])] if z[i] > zf else []); b.poly(r[::-1], w)


def late(g):
    """After walls, windows and roofs."""
    ends(g); yards(g); patio(g)
    if g.id == "way/51283225":  # 15 Eagle Row: its porch has no roof, from the air one sees the rear of the frieze over the balcony
        f = next(f for f in g.shell("main").w if abs(f.head - 167) < 10); D = float(f.a[1]) + 1.0; t = np.linspace(np.pi, 0, 13)
        with f.on(f.u_of(17.0, 0), 0) as p: p.poly([(x, -D + .42, z) for x, z in ([(-3.8, -.3)] + [(np.cos(v) * 3.3, -.3 + np.sin(v) * .36) for v in t] + [(3.8, -.3), (3.8, 1.33), (-3.8, 1.33)])][::-1], WHITE)
    g.on = [dict(roofing=dict(x=round(c[0], 2), y=round(c[1], 2), tint=int(s.skin[1])), seen="colour of the aerial photograph") for s in g.shells if s.flat and getattr(s, "skin", (0, None))[1] is not None for c in [open_spot(g, s)] if c]
    for t in g.sp["line"].get("dormers") or (): dormer(g, t)
    valleys(g); chimneys(g); T = g.sp["line"].get("on") or []; g.on += [dict(t) for t in T]; house = g.sp["use"] == "house" and g.sp["line"].get("small") is not False and sum(s.poly.area for s in g.shells) > 45
    if house and not by_hand(g.b.slug): small(g); flat(g)
    if g.b.thrift in (True, "one"): ridges(g)
    if house: attics(g); condenser(g)
    RULE[g.b.slug] = g.on


from kit import P as P_  # noqa: E402  the ready-made profiles; P is a table of points in here
import shapely.affinity, shapely.ops  # noqa: E402
