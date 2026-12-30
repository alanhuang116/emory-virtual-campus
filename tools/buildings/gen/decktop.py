"""The open top of a parking deck as it is: every row of places with its own slant and spacing, the lanes between them, hatched islands, arrows, joints, low walls, posts and lamps.

deck_tops.json holds what was read off the aerial photograph of October 2025 (put upright at the height of the deck), the lidar of 2018 and the slanted photographs of June 2024. One entry per deck, key = OSM id:
  table   what replaces the line of the table (plates, links, stairs, canopies ...): deck.py merges it
  pin     where the deck, its towers and its car entrances stand in the campus since December 2026: {decks: [[campus points]], towers: [...], low: [...], gates: [[x, y, z, heading, width, lane from, lane to, foot from, foot to, on from, on to]]};
          ground and roads were made for these places, so a later change of the map must not move them
  tops    one drawing per deck that lies open: a frame of its own (frame = [x, y, angle] in campus metres and degrees, shear = metres of u per metre of v), and in (u, v) of that frame
    rows     dict(a, b = the head line, cars stand to the left of a > b with their noses on it; first = metres from a to the first line; pitch, n = places; slant = metres by which the open end lies further along a > b;
             deep = 5.2; lane = how much of the lane in front belongs to it, metres; line = colour; ada = numbers of the places for disabled drivers; no = numbers of places that are hatched; bare = lines not drawn; under = 1: beneath a solar roof, where the lines of the shader do)
    islands  dict(ring, mat = tan | white | cream, dir = degrees of the stripes, step = metres between them, fill = how solid, wide = their width: from 0.3 m on they are the bars of a crossing, without a frame)
    arrows   [u, v, direction in degrees, colour, kind = 1 straight | 2 both ways | 3 left | 4 right]
    joints   [[u, v], ...] expansion joints; walls [u0, v0, u1, v1, height, thickness]; posts [u, v, along u, along v, height]; lamps [u, v, height, heads, direction, base]; tracks dict(at = [[u, v], ...], w) the dark arc of
             turning tyres; spots [u, v, half length, half width, strength]; drains [u, v]
    taken    [[x, y], ...] in campus metres: places in which a house, a lamp or a post of the deck stands; they are painted, but the game gets no car for them (deck_inside.py looks for them)
    shut     1: this deck has no ramp mouth, the photograph and the lidar show one closed sheet; the ramps join only the storeys below it
    tone     how much lighter than the plain material the concrete is, -40 ... 100
    full     share of the places that were taken in the photograph (for the record only)

Two or three stages of detail show the lines: the middle one draws them as strips three centimetres above the concrete, the far one leaves them to the shader (deck_stalls)."""
from __future__ import annotations
import functools, json, os, random
import numpy as np, shapely
from shapely.geometry import LineString, Point, Polygon
import masses as M
from kit import *
from kit.mesh import earcut2
from table import rnd

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "deck_tops.json")
PAINT = dict(white=("roof_tpo", 222), cream=("stucco_cream", 250), tan=("stucco_tan", 236), yellow=("paint_safety_yellow", 160), blue=("paint_hospital", 230))
STEP = dict(white=.75, cream=.6, tan=.6, yellow=.6)
WEAR = 116  # tint of the concrete where cars drive: as dark as the lane that the shader draws in front of the places
LANE = 166  # tint of these lanes. The shader makes them 7 % darker than the places and the tracks of the tyres 15 %; on the photographs of 2025 lanes and places differ by 2 %, so the lanes get lighter concrete
FADE = 4.4  # metres in which the tracks of a lane end
CAR = (4.7, 1.84)  # metres: the car the places are laid out for


@functools.lru_cache(None)
def data(): return json.load(open(FILE, encoding="utf8")) if os.path.exists(FILE) else {}


def pieces(area, least=.02): return [r for r in getattr(area, "geoms", [area]) if r.geom_type == "Polygon" and r.area > least]


def snap(g): return shapely.set_precision(g, .002)


class Frame:
    """(u, v) of a drawing to local metres of the building."""
    def __init__(s, b, t): x, y, a = t["frame"]; a = np.radians(a); s.E = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); s.o = np.array([x, y], float); s.b = b; s.k = float(t.get("shear", 0.0)); s.turn = float(t["frame"][2]) - b.angle
    def __call__(s, q): q = np.array(q, float).reshape(-1, 2); q[:, 0] += s.k * q[:, 1]; return s.b.local(q @ s.E + s.o)
    def one(s, u, v): return s([[u, v]])[0]


class Row:
    """A row of places. x runs along the head line from its first line, d into the lane."""
    def __init__(s, F, r):
        a, c = F([r["a"], r["b"]]); L = float(np.hypot(*(c - a))); s.t = (c - a) / L; s.n = np.array([-s.t[1], s.t[0]]); s.r = r; s.p, s.N, s.deep, s.sl = float(r["pitch"]), int(r["n"]), float(r.get("deep", 5.2)), float(r.get("slant", 0.0)); s.o = a + s.t * float(r.get("first", 0.0)); s.lane = float(r.get("lane", 3.2)); s.L = s.p * s.N; v = s.n * s.deep + s.t * s.sl; s.long = float(np.hypot(*v)); s.w = v / s.long; s.cos = s.deep / s.long
    def at(s, x, d): return s.o + s.t * (x + s.sl * min(d, s.deep) / s.deep) + s.n * d
    def field(s, x0, x1, d0, d1): return Polygon([s.at(x0, d0), s.at(x1, d0), s.at(x1, d1), s.at(x0, d1)])
    def uv(s, x0, shift=0.0):
        """Texture of the places of one block: a line of the shader under every painted one, its expansion joint under the first."""
        def f(V): q = np.asarray(V, float) - s.o; d = q @ s.n; x = q @ s.t - s.sl * np.minimum(d, s.deep) / s.deep - x0; return np.c_[x / s.p * 2.6 + shift, np.clip(np.where(d <= s.deep, d * 5.2 / s.deep, 5.2 + (d - s.deep) * 3.2 / max(s.lane, .5)), .001, 8.399)]
        return f
    def ends(s, x0, e):
        """The same for the piece of lane before the first (e = 0) or behind the last place."""
        g = s.uv(x0, 7.9)
        def f(V): uv = g(V); x = ((np.asarray(V, float) - s.o) @ s.t - s.sl - x0) / FADE; t = np.clip(x if e else 1 - x, 0, 1); return np.c_[uv[:, 0], uv[:, 1] * (1 - t) + 6.0 * t]
        return f


def fill(b, area, z, mat, tint, lod, uv=None, least=.02):
    """A level piece of any shape, holes included."""
    for r in pieces(area, least):
        r = Polygon(r.exterior, [h for h in r.interiors if Polygon(h).area > .004])  # a hole as thin as a hair cannot be cleaned
        try: r = shapely.remove_repeated_points(r, .004)
        except shapely.errors.GEOSException: pass
        if r.is_empty or r.geom_type != "Polygon": continue
        r = shapely.geometry.polygon.orient(r); c = [np.array(q.coords)[:-1] for q in (r.exterior, *r.interiors)]; V = np.vstack(c)
        if len(V) < 3: continue
        b.emit(np.c_[V, np.full(len(V), z)], earcut2(c), np.broadcast_to([0, 0, 1.0], (len(V), 3)), V if uv is None else uv(V), mat, tint=tint, lod=lod)


class Top:
    """The drawing of one deck. deck.floors() asks for it slope by slope."""
    def __init__(s, g, t, ring, top):
        s.g, s.b, s.t, s.F, s.ring, s.top = g, g.b, t, Frame(g.b, t), ring, top; s.rows = [Row(s.F, r) for r in t.get("rows", [])]; s.cars = []; s.key = round(float(t["frame"][0]), 1); s.done = shapely.Polygon(); s.tone = int(t.get("tone", 48))  # tone: how much lighter than the plain material the concrete is, -40 ... 100

    def paint(s, area, clip, z, col, tint=0, near=True, mid=True, fat=0.0):
        """Paint on the concrete: 12 mm above it near by, 3 cm in the middle stage, where a thinner step would flicker."""
        m, t = PAINT[col]; q = area.intersection(clip)
        if near: fill(s.b, q, z + .012, m, t + tint, FINE, least=.004)
        if mid:
            q = q if not fat else area.buffer(fat, join_style=2).intersection(clip)
            with s.b.middle_only(): fill(s.b, q, z + .03, m, t + tint, (1,), least=.004)

    def strip(s, p, q, w): p, q = np.asarray(p, float), np.asarray(q, float); e = (q - p) / max(np.hypot(*(q - p)), 1e-9); n = np.array([-e[1], e[0]]) * w / 2; return Polygon([p - n, q - n, q + n, p + n])

    def slope(s, f, area, z, first):
        """Everything that lies on one slope of the deck. area: its floor without towers and holes, local metres; z: level height of the floor."""
        b, t = s.b, s.t; A = snap(area.buffer(0))
        if f.wind: return s.winding(f, A, z)
        rest = A; tone = lambda *k, w=15: s.tone + int((rnd(s.key, *k) - .5) * 2 * w)
        fill(b, A.simplify(.05), z - .05, "concrete_smooth", 104, FINE); cars = []
        with b.middle_only(): fill(b, A.simplify(.05), z - .05, "concrete_smooth", 104, (1,))
        blocks = []; P = [(k, r) for k, r in enumerate(s.rows) if r.field(0, r.L, 0, r.deep).intersects(A)]
        for k, r in P:  # places, six to a block: the slab was poured in pieces
            for i in range(0, r.N, 6):
                x0, x1 = i * r.p, min(r.N, i + 6) * r.p; q = snap(r.field(x0, x1, 0, r.deep)).intersection(rest)
                if q.area < .4: continue
                rest = snap(rest.difference(q)); blocks.append((q, r.uv(x0), 122 + tone(k, i)))
        for k, r in P:  # their half of the lane
            for i in range(0, r.N, 6):
                x0, x1 = i * r.p, min(r.N, i + 6) * r.p; q = snap(r.field(x0, x1, r.deep, r.deep + r.lane)).intersection(rest)
                if q.area < .4: continue
                rest = snap(rest.difference(q)); blocks.append((q, r.uv(x0, 7.9), LANE + tone(k, i, "lane", w=10)))
        for k, r in P:  # beyond the last place the two dark tracks of the lane run together and fade
            for x0, x1, e in ((-FADE, 0, 0), (r.L, r.L + FADE, 1)):
                full = r.field(x0, x1, r.deep, r.deep + r.lane); q = snap(full).intersection(rest)
                if r.lane < 1.5 or q.area < .75 * full.area: continue
                rest = snap(rest.difference(q)); blocks.append((q, r.ends(x0, e), LANE + tone(k, e, "end", w=8)))
        for q, uv, c in blocks:
            q = q.simplify(.01); fill(b, q, z, "deck_stalls", c, FINE, uv)
            with b.middle_only(): fill(b, q, z, "deck_stalls", c, (1,), uv)
        rest = snap(rest.buffer(-.004).buffer(.004)).simplify(.02); lo = np.array(A.bounds[:2]); n = max(1, int(round((A.bounds[2] - lo[0]) / 12))); m = max(1, int(round((A.bounds[3] - lo[1]) / 12))); X, Y = np.linspace(lo[0], A.bounds[2], n + 1), np.linspace(lo[1], A.bounds[3], m + 1)
        for i in range(n):
            for j in range(m): fill(b, rest.intersection(shapely.box(X[i], Y[j], X[i + 1], Y[j + 1])), z, "concrete_smooth", WEAR + tone("rest", i, j, w=7), FINE)
        with b.middle_only(): fill(b, rest, z, "concrete_smooth", WEAR + s.tone, (1,), least=.05)
        far = A.simplify(.4)  # the farthest stage: one floor, and the places a hand above it
        yield_ = [(r, x) for k, r in P for x in range(0, r.N, 18)]
        from deck import far_only
        with far_only(b):
            fill(b, far, z, "concrete_smooth", WEAR + s.tone, FAR)
            for r, x in yield_: q = r.field(x * r.p, min(r.N, x + 18) * r.p, 0, r.deep).intersection(far); fill(b, q.simplify(.1), z + .06, "deck_stalls", 124 + s.tone, FAR, r.uv(x * r.p), least=2)
        s.lines(P, A, z); s.marks(A, z); s.things(f, A, z)
        for k, r in P: s.places(f, k, r, A, z)

    def winding(s, f, A, z):
        """A piece of a ramp that winds round a well: its true surface, two darker tracks in it."""
        b = s.b; A = A.simplify(.01)
        for r in pieces(A, .3):
            c = np.array(shapely.geometry.polygon.orient(r).exterior.coords)[:-1]; I = earcut2([c]); V = np.c_[c, z + f.wind(c) - f.d(c[:, 0], c[:, 1]) + .006]; n = np.broadcast_to([0, 0, 1.0], (len(c), 3))
            for lod, only in ((FINE, None), ((1,), b.middle_only), (FAR, "far")):
                put = lambda: b.emit(V, I, n, c, "concrete_smooth", tint=WEAR + s.tone, lod=lod)
                if only is None: put()
                elif only == "far":
                    from deck import far_only
                    with far_only(b): put()
                else:
                    with only(): put()

    def lines(s, P, A, z):
        for k, r in P:
            if r.r.get("under"): continue
            c = r.r.get("line", "white"); no, bare = set(r.r.get("no", ())), set(r.r.get("bare", ())); h = .05 / r.cos
            for i in range(r.N + 1):
                if i in bare: continue
                p, q = r.at(i * r.p, .12), r.at(i * r.p, r.deep)
                if not A.buffer(.15).contains(Point(*((p + q) / 2))): continue
                s.paint(s.strip(p, q, .10), A, z, c, tint=int((rnd(s.key, k, i, "wear") - .6) * 40), mid=False); s.paint(s.strip(p, q, .135), A, z, c, tint=-6, near=False)
            if r.r.get("head"): s.paint(s.strip(r.at(0, .12), r.at(r.L, .12), .10), A, z, c)
            for i in no: s.hatch(r.field(i * r.p, (i + 1) * r.p, .12, r.deep), A, z, r.r.get("hatch", c), np.degrees(np.arctan2(*(r.t + r.n)[::-1])), .75, 0)
            for i in r.r.get("ada", ()): s.wheelchair(r, (i + .5) * r.p, A, z)

    def hatch(s, ring, A, z, col, deg, step, solid=1, wide=.1):
        """An island one may not park on: stripes in a frame, light ones on a worn film. On the photographs of 2025 an island with yellow stripes is only 5 to 10 % redder than the concrete beside it, a light one 2 to 8 % brighter: the middle stage draws that mixture."""
        q = ring.intersection(A)
        if q.area < .3: return
        a = np.radians(deg); e = np.array([np.cos(a), np.sin(a)]); n = np.array([-e[1], e[0]]); c = np.array(ring.exterior.coords); lo, hi = (c @ n).min(), (c @ n).max(); u0, u1 = (c @ e).min(), (c @ e).max(); inner = ring.buffer(-.06, join_style=2)
        warm = col in ("tan", "yellow")
        if solid and not warm: fill(s.b, q, z + .006, "concrete_white", 100, FINE)
        if solid:
            with s.b.middle_only(): fill(s.b, q.simplify(.05), z + .02, *(("paint_cream", 92) if warm else ("concrete_white", 112)), (1,))
        for w in np.arange(lo + step / 2, hi, step): p = e * u0 + n * w; s.paint(s.strip(p, p + e * (u1 - u0), wide).intersection(inner), A, z + (.006 if solid and not warm else 0), col, mid=False)
        far = max(step * 2, 1.2) if wide < .3 else step
        for w in np.arange(lo + far / 2, hi, far) if not solid or not warm else (): p = e * u0 + n * w; s.paint(s.strip(p, p + e * (u1 - u0), max(.2, wide)).intersection(inner), A, z + .015, col, near=False)
        if wide < .3: s.paint(ring.difference(ring.buffer(-.1, join_style=2)), A, z + (.006 if solid and not warm else 0), col, mid=False)

    def wheelchair(s, r, x, A, z):
        """Blue field with the sign for disabled drivers at the open end of a place."""
        b = s.b; d = r.deep - 1.5; m = r.at(x, d); e, n = -r.n, r.t; at = lambda u, v: m + n * u + e * v; q = Polygon([at(-.62, -.62), at(.62, -.62), at(.62, .62), at(-.62, .62)]); s.paint(q if q.exterior.is_ccw else Polygon(list(q.exterior.coords)[::-1]), A, z, "blue")
        ring = [at(.13 * 0 + .27 * np.cos(w) - .02, .27 * np.sin(w) - .17) for w in np.linspace(np.radians(150), np.radians(400), 9)]; body = LineString([at(-.08, .28), at(-.04, -.02), at(.2, -.02), at(.32, -.34)]).buffer(.05, cap_style=2, join_style=2).union(LineString([at(-.06, .13), at(.16, .13)]).buffer(.04, cap_style=2)).union(LineString(ring).buffer(.035, cap_style=2)).union(Point(*at(-.09, .4)).buffer(.075, 3)); m_, t = PAINT["white"]
        fill(b, body.intersection(A), z + .02, m_, t, FINE)
        with b.middle_only(): fill(b, Point(*m).buffer(.3, 1).intersection(A), z + .045, m_, t, (1,))

    def marks(s, A, z):
        F, b = s.F, s.b
        for i, q in enumerate(s.t.get("tracks", [])):  # where wheels are turned: a soft dark band, its edges in the tone of the floor
            c = F(q["at"]); w = float(q.get("w", 3.0)) / 2; ln = LineString(c); n = max(2, int(ln.length / 2.6)); C = np.array([ln.interpolate(v).coords[0] for v in np.linspace(0, ln.length, n + 1)])
            if not A.buffer(-.1).contains(LineString(C).buffer(w * .8, cap_style=2)): C = np.array([c for c in C if A.contains(Point(*c).buffer(w))]).reshape(-1, 2)
            if len(C) < 3: continue
            T = np.gradient(C, axis=0); T /= np.maximum(np.hypot(*T.T), 1e-9)[:, None]; N = np.c_[-T[:, 1], T[:, 0]] * w; fade = np.sin(np.linspace(0, np.pi, len(C))) ** .7; dark = float(q.get("dark", 60)); V = np.concatenate([C - N, C, C + N]); m = len(C); W = WEAR + s.tone; tint = np.r_[np.full(m, W), W - dark * fade, np.full(m, W)].clip(0, 255); I = [t for r in (0, m) for k in range(m - 1) for t in ((r + k, r + k + 1, r + m + k + 1), (r + k, r + m + k + 1, r + m + k))]; I = np.array(I); P = V[I]; e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; flip = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0] < 0; I[flip] = I[flip][:, ::-1]
            j = np.unique(np.r_[np.arange(0, m, 2), m - 1]); J = np.r_[j, j + m, j + 2 * m]; k_ = len(j)  # half as many steps in the middle stage
            I1 = np.array([t for r in (0, k_) for k in range(k_ - 1) for t in ((r + k, r + k + 1, r + k_ + k + 1), (r + k, r + k_ + k + 1, r + k_ + k))]); I1 = I1[:, ::-1] if flip[0] else I1
            for h, lod, v_, i_, t_ in ((.008, FINE, V, I, tint), (.02, (1,), V[J], I1, tint[J])):
                put = lambda: b.emit(np.c_[v_, np.full(len(v_), z + h)], i_, np.broadcast_to([0, 0, 1.0], (len(v_), 3)), v_, "concrete_smooth", tint=t_, lod=lod)
                if lod == FINE: put()
                else:
                    with b.middle_only(): put()
        for u, v, ru, rv, k in s.t.get("spots", []):  # a stain, darkest in the middle; k < 0: a pale patch
            c = F.one(u, v); a = np.linspace(0, 2 * np.pi, 9)[:-1]; e = np.array([F([[u + ru * np.cos(w) * (.8 + .4 * rnd(s.key, u, v, round(w, 1))), v + rv * np.sin(w) * (.8 + .4 * rnd(s.key, v, u, round(w, 1)))]])[0] for w in a])
            if not A.contains(Polygon(e)): continue
            V = np.vstack([c[None], e]); I = np.array([(0, i + 1, (i + 1) % 8 + 1) for i in range(8)])
            for h, lod in ((.01, FINE), (.024, (1,))):
                put = lambda: b.emit(np.c_[V, np.full(9, z + h)], I, np.broadcast_to([0, 0, 1.0], (9, 3)), V, "concrete_smooth", tint=np.clip(np.r_[WEAR + s.tone - 110 * k, np.full(8, WEAR + s.tone)], 0, 255), lod=lod)
                if lod == FINE: put()
                else:
                    with b.middle_only(): put()
        for q in s.t.get("islands", []):
            r = Polygon(F(q["ring"])); r = r if r.exterior.is_ccw else Polygon(list(r.exterior.coords)[::-1])
            if r.intersects(A): s.hatch(r, A, z, q.get("mat", "tan"), float(q.get("dir", 45)) + F.turn, float(q.get("step", STEP.get(q.get("mat", "tan"), .6))), q.get("fill", 1), float(q.get("wide", .1)))
        for u, v, d, col, kind in s.t.get("arrows", []):
            c = F.one(u, v)
            if not A.contains(Point(*c)): continue
            a = np.radians(d + F.turn); e = np.array([np.cos(a), np.sin(a)]); n = np.array([-e[1], e[0]]); head = [(.25, .09), (.25, .34), (1.15, 0), (.25, -.34), (.25, -.09)]
            q = [(-1.0, -.09), *head[::-1], (-1.0, .09)] if kind != 2 else [(-.35, -.09), *[(x, y) for x, y in head[::-1]], (-.35, .09), (-.35, .34), (-1.25, 0), (-.35, -.34)]
            if kind in (3, 4): k = 1 if kind == 3 else -1; q = [(-1.0, -.09 * k), (.32, -.09 * k), (.42, .55 * k), (.66, .5 * k), (.4, 1.15 * k), (-.08, .72 * k), (.2, .64 * k), (.12, .11 * k), (-1.0, .09 * k)]
            r = Polygon([c + e * x + n * y for x, y in q]); r = r if r.exterior.is_ccw else Polygon(list(r.exterior.coords)[::-1]); s.paint(r, A, z, col)
        for q in s.t.get("joints", []):
            for p, r in zip(F(q)[:-1], F(q)[1:]):
                k = s.strip(p, r, .06).intersection(A); fill(b, k, z + .009, "roof_epdm", 60, FINE)
                with b.middle_only(): fill(b, s.strip(p, r, .12).intersection(A), z + .022, "roof_epdm", 60, (1,))
        for u, v in s.t.get("drains", []):
            c = F.one(u, v)
            if A.contains(Point(*c).buffer(.4)): b.box(c[0] - .16, c[0] + .16, c[1] - .16, c[1] + .16, z, z + .012, "steel_rusty", skip="D", lod=FINE, bevel=0)

    def things(s, f, A, z):
        """Walls, posts and lamps that stand on this slope."""
        F, b = s.F, s.b; mat, tint = s.g.sp["wall"][0]["mat"], s.g.sp["wall"][0]["tint"]
        for u0, v0, u1, v1, h, w in s.t.get("walls", []):
            p, q = F([[u0, v0], [u1, v1]]); ln = LineString([p, q]).intersection(A.buffer(.05))
            for l in getattr(ln, "geoms", [ln]):
                if l.geom_type != "LineString" or l.length < .8: continue
                p, q = np.array(l.coords[0]), np.array(l.coords[-1]); L = float(np.hypot(*(q - p)))
                with b.at(p[0], p[1], z, rot=float(np.degrees(np.arctan2(*(q - p)[::-1])))) as k: solid(b, k, 0, L, -w / 2, w / 2, 0, h, 140); k.collide_box(0, L, -w / 2, w / 2, 0, max(h, 1.0))
        for u, v, a, c, h in s.t.get("posts", []):
            p = F.one(u, v)
            if A.buffer(.05).contains(Point(*p)):
                with b.at(p[0], p[1], z, rot=F.turn) as k: solid(b, k, -a / 2, a / 2, -c / 2, c / 2, 0, h, 140); k.collide_box(-a / 2, a / 2, -c / 2, c / 2, 0, h)
        for u, v, h, heads, d, base in s.t.get("lamps", []):
            p = F.one(u, v)
            if A.buffer(.6).contains(Point(*p)) and not s.done.contains(Point(*p)): s.done = s.done.union(Point(*p).buffer(.5)); lamp(b, p, z, float(h), int(heads), d + F.turn, float(base), s.t.get("lamp", {}))

    def places(s, f, k, r, A, z):
        """The places of a row as the game wants them: middle, height of the floor, heading of the nose."""
        b = s.b; c, si = r.cos, np.sqrt(max(0.0, 1 - r.cos ** 2)); d = CAR[0] / 2 * c + CAR[1] / 2 * si + .35; no = set(r.r.get("no", ())); ada = set(r.r.get("ada", ()))
        for i in range(r.N):
            if i in no: continue
            m = r.at((i + .5) * r.p, 0) + r.w * d / c; q = [m + r.w * x * CAR[0] / 2 + np.array([-r.w[1], r.w[0]]) * y * CAR[1] / 2 for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            if not A.contains(Polygon(q).buffer(-.05)): continue
            back = r.sl == 0 and rnd(s.key, k, i, "back") < .17; e = b.R.T @ (r.w if back else -r.w); p = b.campus(m); s.cars.append((k, i, i in ada, [*np.round(p, 2).tolist(), round(float(z + f.d(*m)), 2), round(float(np.degrees(np.arctan2(*e)) % 360), 1)]))

    def finish(s):
        """Cars in the order in which the game may park them: scattered over the whole deck, a little sooner near the doors, places for the disabled later. Any number of them from the front of the list looks right: at two fifths no row is full and hardly one is empty."""
        b = s.b; D = s.g.done_doors; s.cars = [c for c in s.cars if all(np.hypot(c[3][0] - x, c[3][1] - y) > .6 for x, y in s.t.get("taken", []))]; near = [b.campus(np.asarray(r["f"].point(r["u"]), float)) for r in D if r["d"]["kind"] != "garage"] or [b.campus(np.asarray(s.ring).mean(0))]; span = max(float(np.hypot(*np.ptp(np.asarray(s.ring), 0))), 1.0)
        good = lambda c: min(float(np.hypot(*(np.array(c[3][:2]) - p))) for p in near) / span * .35 + .12 * lot("row", c[0]) + lot(c[0], c[1], "car") + (.5 if c[2] else 0); lot = lambda *k: random.Random("/".join(map(str, (s.key, *k)))).random()  # the checksum of rnd() gives neighbours numbers that are alike
        K = b.__dict__.setdefault("turn", {}); K.update({tuple(c[3]): good(c) for c in s.cars}); b.cars = sorted([*b.cars, *(c[3] for c in s.cars)], key=lambda c: K.get(tuple(c), 1.0))  # two tops of one deck share the list


def solid(b, k, x0, x1, y0, y1, z0, z1, tint, mat="concrete_smooth", skip="D"):
    """A plain block of concrete for the two nearer stages (a thrifty house builds its middle stage from the far one and from middle_only)."""
    k.box(x0, x1, y0, y1, z0, z1, mat, skip=skip, tint=tint, lod=FINE, bevel=0)
    with b.middle_only(): k.box(x0, x1, y0, y1, z0, z1, mat, skip=skip, tint=tint, lod=(1,), bevel=0)


def lamp(b, p, z, h, heads, deg, base, look):
    """A lamp mast on its concrete foot."""
    m = look.get("mat", "bronze_dark"); w = float(look.get("w", .07)); arm = float(look.get("arm", .75)); hw, hd = look.get("head", [.62, .34])
    with b.at(p[0], p[1], z, rot=deg) as q:
        if base > .1: solid(b, q, -.3, .3, -.3, .3, 0, base, 140); q.collide_box(-.3, .3, -.3, .3, 0, base)
        q.box(-w, w, -w, w, base, h, m, skip="TD", lod=FINE)
        with b.middle_only(): q.box(-w * 1.15, w * 1.15, -w * 1.15, w * 1.15, base, h, m, skip="TD", lod=(1,), bevel=0)
        with b.middle_only(): q.box(-(arm + hw / 2 if heads > 1 else .1), arm + hw / 2, -hd / 2, hd / 2, h - .1, h + .06, m, skip="DLR", lod=(1,), bevel=0)
        for k in ((-1, 1) if heads > 1 else (1,)):
            q.box(min(0, k * arm), max(0, k * arm), -.03, .03, h - .05, h + .02, m, lod=FINE, skip="D"); q.box(k * arm - hw / 2, k * arm + hw / 2, -hd / 2, hd / 2, h - .1, h + .06, m, lod=FINE); q.quad((k * arm - hw * .4, -hd * .35, h - .105), (k * arm - hw * .4, hd * .35, h - .105), (k * arm + hw * .4, hd * .35, h - .105), (k * arm + hw * .4, -hd * .35, h - .105), "lamp_glow", lod=FINE)


def of(g, ring, top):
    """The drawing for the deck with this outline, or None."""
    p = Polygon(ring).buffer(0)
    for t in g.sp.get("tops_data") or []:
        F = Frame(g.b, t); c = F([t["at"]] if t.get("at") else np.array([q for r in t["rows"] for q in (r["a"], r["b"])]).mean(0)[None])[0]
        if p.contains(Point(*c)) and (t.get("z") is None or abs(float(t["z"]) - top) < 1.6): return Top(g, t, ring, top)
    return None
