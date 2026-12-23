"""Parking decks: a concrete frame with open levels. Piers flush in the facade, spandrel bands with rails above them, car entrances where the map lets asphalt touch
the outline, with barriers and a height bar, glazed or open stairs at the corners, lamps and solar roofs on the top deck. No windows, one storey every 3.1 m, counted
down from the measured top deck; where the ground lies higher than a floor the bay is closed by a wall.

The floors slope as they do in truth: the lidar shows the top deck as a set of planes (table key `plates`), every storey below repeats them, and the bands of the facades
follow. All drawing for such a piece happens in a leaning frame (leaning()), in which its floors are level; heights there are "level heights". One walks up from floor to
floor over the sloping rows of cars, as people do there. A deck without plates (no lidar) gets straight ramps between flat floors instead (climb()).

Everything under a ceiling is concrete_lit with rows of lamp_cool below the ceilings: at night the house glows from inside, at every distance.

What a line of the table may say besides the usual: stairs=[dict(at=[x, y], kind='open'|'glass', w=6, back=material, frame=material, deep=3.0, both=True for a corner glazed on both sides)], canopies=[dict(ring=[campus points] | inset=metres, z=height,
dir=degrees of the rows, strip=width of a table of panels, gap=metres between them)], garages=False (never guess an entrance from asphalt), bay=metres between the piers,
decks=[dict(ring=[campus points], z=top)] instead of the measured roofs, towers=[dict(ring=..., z=top)] instead of or besides the measured ones.
plates=[dict(frame=[x, y, angle], base=height of the top deck where it is level, storey=3.1, list=[[u0, v0, u1, v1, 'u' or 'v', d0, d1], ...])]: sloping pieces of the
top deck in a frame of their own (origin and direction of its u axis in campus metres), rising from base + d0 to base + d1 along u or v; they may reach beyond the outline.
piers=[[x, y], ...]: where the piers stand, for the sides nearest to them. rails=dict(boards=[[from, to], ...] above the floor, mat=, length=) or dict(tubes=[...], mat=).
least=height of the lowest floor that is drawn (z minus 280 m); below it the walls are closed, so that nothing has to be dug out of the ground.
edge=[up, down, rail]: how far the bands reach above and below a floor, top of the rails. pier=width of the piers, joint=metres between the joints of the bands (wall
material precast_panel), closed=[[x, y, x, y], ...]: stretches of a side without openings below the top deck, lamp=[length, width] of the lamps. boxes=[dict(at=[x, y], windows=[w, h], step=)]: a stair tower with single windows instead of a field of glass. links=[dict(at=[x, y], w=, z=[heights])]: a footbridge ends there.

Cars come in wherever a road of the walkway graph (public/assets/world/nav.json) ends at the wall or runs into it, two lanes of 3.5 m; where a footway arrives there is a strip beside the lanes,
or an open stair. One may walk in there and up the ramps inside from floor to floor to the top deck."""
from __future__ import annotations
import functools, json, os
from contextlib import contextmanager
import numpy as np, shapely
from shapely.geometry import LineString, Point, Polygon, box
import foot, masses as M
from kit import *
from kit.mesh import ROOT, earcut2
from table import rnd

UP, DOWN, RAIL = .35, .65, 1.08  # the band reaches this far above and below a floor; top of the rails (deck() sets them anew for every house)
SLAB = .28  # thickness of the floors
LIT = "concrete_lit"


@contextmanager
def leaning(b, plane):
    """Work in a frame whose level planes follow a sloping floor: plane = (a, rise per metre of x, rise per metre of y)."""
    b._push(); a, p, q = plane; M = b._M; b._M = np.c_[M[:, :3] @ np.array([[1, 0, 0], [0, 1, 0], [p, q, 1.0]]), M[:, :3] @ [0, 0, a] + M[:, 3]]
    try: yield b
    finally: b._pop()


@contextmanager
def far_only(b):
    """What is drawn here with lod=FAR belongs to the farthest stage only (the middle one otherwise repeats it)."""
    keep, b.geo[2] = b.geo[2], b.exact[2]
    try: yield b
    finally: b.geo[2] = keep


class Field:
    """Piece of a deck whose floors share one slope: its outline and how far its floor lies above the level of the storey."""
    def __init__(s, poly, plane=(0.0, 0.0, 0.0)): s.poly, s.plane = poly, tuple(float(v) for v in plane)
    def d(s, x, y): return s.plane[0] + s.plane[1] * x + s.plane[2] * y
    def low(s): c = np.array(s.poly.exterior.coords); return float(s.d(c[:, 0], c[:, 1]).min())


class Side:
    """One straight side of a deck, usable like a wall of the kit where a walk needs one."""
    def __init__(s, b, a, c, plane=(0.0, 0.0, 0.0), post=False): s.b = b; s.a, d = np.asarray(a, float), np.asarray(c, float) - a; s.L = float(np.hypot(*d)); s.dir = d / s.L; s.out = np.array([s.dir[1], -s.dir[0]]); s.rot = float(np.degrees(np.arctan2(s.dir[1], s.dir[0]))); s.plane, s.post, s.step, s.links = tuple(plane), post, 0.0, []
    def point(s, u, out=0.0): return s.a + s.dir * u + s.out * out
    def d(s, u=0.0): q = s.point(u); return float(s.plane[0] + s.plane[1] * q[0] + s.plane[2] * q[1])
    def flat(s, u): """The same side with level floors, at the height they have at u."""; return Side(s.b, s.a, s.point(s.L), (s.d(u), 0.0, 0.0), s.post)
    @contextmanager
    def on(s, u=0.0, z=0.0):
        q = s.point(u)
        with leaning(s.b, s.plane), s.b.at(q[0], q[1], z, rot=s.rot) as p: yield p
    def ground(s, u, out=.6): """Terrain in level heights."""; q = s.a + s.dir * np.atleast_1d(np.asarray(u, float))[:, None]; p = q + s.out * out; return s.b.ground(p[:, 0], p[:, 1]) - (s.plane[0] + q @ np.array(s.plane[1:]))
    @property
    def head(s): v = s.b.R.T @ s.out; return float(np.degrees(np.arctan2(v[0], v[1])) % 360)


@functools.lru_cache(None)
def ways():
    """Roads and footways of the walkway graph as the map has them (cut_paths.mjs shortens some, its "uncut" tells how they were): [(road?, width, a, c, c is a loose end)], campus metres."""
    q = json.load(open(os.path.join(ROOT, "public", "assets", "world", "nav.json"), encoding="utf8")); u = q.get("uncut") or {}; n = u.get("edges", len(q["edges"])); was = {int(i): k for i, k in u.get("kinds", [])}; N = np.array(q["nodes"], float)[:, :2] * (1, -1); E = [(a, c, float(w), q["kinds"][was.get(i, k)]) for i, (a, c, w, k, *_) in enumerate(q["edges"][:n])]
    deg = np.bincount([v for e in E for v in e[:2]], minlength=len(N)); out = []
    for a, c, w, k in E:
        for p, r in ((a, c), (c, a)):
            if deg[r] == 1: out.append((k == "road", w, N[p], N[r], True))
        if deg[a] > 1 and deg[c] > 1: out.append((k == "road", w, N[a], N[c], False))
    return out


def arrivals(g, S, poly):
    """Where the ways of the map meet the walls of a deck: {side: [(u, road?, lanes)]}. A way that stops up to 7 m before the wall is led on in its own direction."""
    out = {i: [] for i in range(len(S))}; near = poly.buffer(8); g.thru = {i: [] for i in range(len(S))}; g.inside = getattr(g, "inside", [])  # thru: footways that go on inside the house, inside: points along them every half metre
    for road, w, a, c, loose in ways():
        a, c = g.b.local(a), g.b.local(c)
        if not LineString([a, c]).intersects(near): continue
        v = (c - a) / max(np.hypot(*(c - a)), 1e-6); hits = []
        if loose and not poly.contains(Point(*c)): c = c + v * 7.0
        elif not loose: a, c = a - v * .7, c + v * .7  # the map often puts a node exactly on the wall
        for i, s in enumerate(S):
            d0, d1 = float((a - s.a) @ s.out), float((c - s.a) @ s.out)
            if d0 * d1 < 0: t = d0 / (d0 - d1); u = float((a + (c - a) * t - s.a) @ s.dir); hits += [(t, i, u)] if 0 < u < s.L and abs(v @ s.out) > .3 else []
        for t, i, u in sorted(hits)[:1 if loose else None]:
            out[i].append((u, road, 2 if w >= 5 else 1))
            if not road and not loose and LineString([a, c]).intersection(poly).length > 1.5: g.thru[i].append(u)
        if not road and not loose: g.inside += [q for q in a + (c - a) * np.linspace(0, 1, max(2, int(np.hypot(*(c - a)) * 2)))[:, None] if poly.contains(Point(*q))]
    return out


def level(s, lane, m):
    """Height at which cars reach the wall: the road itself 4 to 8 m outside, led on with its own slope. The drawn ground right at the wall is often a dug-out strip of the terrain model, metres too low."""
    T = [s.ground(m, o) for o in (.5, 1.2, 2.0, 2.6)]; a, c = s.ground(m, 4.0), s.ground(m, 8.0)
    z = max(float(np.median(a + np.clip(a - c, -.48, .48))), *(float(np.median(t)) for t in T)); return max(z, min(z + .15, float(s.ground(np.linspace(lane[0], lane[1], 5), .5).max())))


def reach(s, m):
    """How far out the slab before a car entrance has to go until it lies on the drawn road: beyond the dug-out strip along the wall."""
    O = np.arange(.6, 6.01, .3); T = np.array([s.ground(m, o) for o in O]); a, c = s.ground(m, 4.0), s.ground(m, 8.0); line = a + np.clip((a - c) / 4, -.12, .12) * (4 - O[:, None]); bad = np.flatnonzero((np.sort(abs(T - line), 1)[:, -2] > .08) & (O < 5.0)); return float(np.clip((O[bad[-1]] + .5) if len(bad) else 0, 1.5, 5.4))


class Gate(dict):
    """Opening for cars: u, w = centre and width of the whole opening, z = ground there, lane = (from, to) and foot = (from, to) or None along the side."""
    __getattr__ = dict.get


def openings(g, S, poly, levels):
    """{side: [Gate]} and {side: [u of a footway that arrives alone]} from the map, or else from the table and the asphalt."""
    q = g.sp; b = g.b; A = arrivals(g, S, poly); G = {i: [] for i in range(len(S))}; feet = {i: [] for i in range(len(S))}
    for i, s in enumerate(S):
        if s.L < 6: continue
        R = sorted((u, n) for u, road, n in A[i] if road); C = []
        for u, n in R:
            if C and u - C[-1][1] < 4.0: C[-1][1] = u; C[-1][2] = max(n, C[-1][2])
            else: C.append([u, u, n])
        W = [min(3.5 * n + (e - a), 10.0) for a, e, n in C]; m = [(a + e) / 2 for a, e, _ in C]
        for k in range(len(C) - 1):  # neighbours share the space, a pier stays between them
            d = m[k + 1] - m[k]
            if (W[k] + W[k + 1]) / 2 > d - .7: W[k] = W[k + 1] = d - .7
        G[i] = [[float(np.clip(u, w / 2 + .7, max(w / 2 + .7, s.L - w / 2 - .7))), w] for u, w in zip(m, W)]
    mapped = any(G.values())
    for d in q["doors"]:  # entrances somebody read off a picture: they widen those of the map, or stand alone where the map has none
        if d["kind"] != "garage" or d.get("at") is None: continue
        p = b.local(np.array(d["at"], float)); k = [i for i, s in enumerate(S) if s.L > float(d.get("w") or 6.8) + 1.6 and abs((p - s.a) @ s.out) < 9 and -4 < (p - s.a) @ s.dir < s.L + 4 and (d.get("side") is None or abs((s.head - d["side"] + 180) % 360 - 180) < 40)]
        if not k: continue
        i = min(k, key=lambda i: abs((p - S[i].a) @ S[i].out) + max(0.0, -((p - S[i].a) @ S[i].dir), (p - S[i].a) @ S[i].dir - S[i].L)); w = float(d.get("w") or 6.8); u = float(np.clip((p - S[i].a) @ S[i].dir, w / 2 + .7, S[i].L - w / 2 - .7)); c = next((c for c in G[i] if abs(c[0] - u) < 6), None)
        if c is not None and d.get("w"): a, e = min(c[0] - c[1] / 2, u - w / 2), max(c[0] + c[1] / 2, u + w / 2); e, a = (min(e, a + 9.5), a) if c[0] < u else (e, max(a, e - 9.5)); c[0], c[1] = (a + e) / 2, e - a
        elif c is None and (not mapped or d.get("w")): G[i].append([u, w])
    if not any(G.values()) and q.get("garages", True): G = {i: gates(g, s, levels) if s.L > 11 else [] for i, s in enumerate(S)}
    out = {i: [] for i in G}
    for i, s in enumerate(S):
        F = sorted(u for u, road, _ in A[i] if not road); F = [u for k, u in enumerate(F) if not k or u - F[k - 1] > 2.5]
        for u, w, *_ in G[i]:
            lane = [u - w / 2, u + w / 2]; ft = None; f = min(F, key=lambda f: abs(f - u), default=None)
            if f is not None and abs(f - u) < w / 2 + 3.0:
                F.remove(f)
                if abs(f - u) > 1.7 and .6 < f - 1.0 and f + 1.0 < s.L - .6: k = 1 if f > u else -1; e = f - k * 1.0; lw = min(w, 7.0); lane = sorted((e, e - k * lw)); ft = sorted((e, f + k * 1.0)); lane = [max(lane[0], .7), min(lane[1], s.L - .7)]
            a, e = min(lane[0], ft[0] if ft else 1e9), max(lane[1], ft[1] if ft else -1e9); at = [v for v, road, _ in A[i] if road and lane[0] - .3 < v < lane[1] + .3]; on = np.concatenate([np.linspace(v - 1.2, v + 1.2, 5) for v in at]) if at else np.linspace(lane[0] + .8, lane[1] - .8, 5); z = level(s, lane, on)
            if z < levels[-1] + .3: out[i].append(Gate(u=(a + e) / 2, w=e - a, z=z, lane=tuple(lane), foot=tuple(ft) if ft else None, on=on))
        feet[i] = [u for u in F if s.L > 7]
        for f in [u for u in feet[i] if any(abs(u - t) < .1 for t in g.thru[i])]:  # an opening for people where a footway leads through the house
            u = float(np.clip(f, 2.0, s.L - 2.0))
            if any(abs(u - c.u) < c.w / 2 + 2.0 for c in out[i]): continue
            on = np.linspace(u - .8, u + .8, 5); z = level(s, (u - 1.3, u + 1.3), on)
            if z < levels[-1] + .3: out[i].append(Gate(u=u, w=2.6, z=z, lane=(u - 1.3, u + 1.3), foot=None, on=on, walk=True)); feet[i].remove(f)
    return out, feet


class Body:
    """What the search for walks wants to know about a deck."""
    def __init__(s, ring): s.poly = Polygon(ring)


def deck(g):
    global UP, DOWN, RAIL
    line = g.sp.get("line") or {}; UP, DOWN, RAIL = line.get("edge") or (.35, .65, 1.08); g.rail = line.get("rails") or dict(tubes=[.55, .8, RAIL], mat="aluminium"); g.pier, g.joint = float(line.get("pier", .6)), line.get("joint")
    q = g.sp; b = g.b; h = float(q["floor"][-1] if q["floor"][-1] else 3.1); mat = q["wall"][0]["mat"]; tint = q["wall"][0]["tint"]; F = [r for r in q["facts"].get("roofs", []) if len(r["outline"]) > 2]; big, small = [], []; own = (table_line := q.get("line") or {}).get("decks"); tops = shapely.union_all([Polygon(t["ring"]).buffer(1.5) for t in table_line.get("tops") or []])
    F = [r for r in F if Polygon(r["outline"]).buffer(0).intersection(tops).area < .4 * Polygon(r["outline"]).area]
    if isinstance(own, list): big = [(M.ccw(b.local(np.array(r["ring"], float))), float(r["z"]), r) for r in own]; F = []
    for r in F: ring = M.square(b.local(whole(r["outline"]))); (big if Polygon(ring).area > 350 else small).append((ring, float(r["z"]), r))
    small += [(M.ccw(b.local(np.array(r["ring"], float))), float(r["z"]), r) for r in table_line.get("towers") or []]
    if not big: big = [(M.square(g.m["ring"]), (q.get("top") or q["z0"] + (q["storeys"] - 1) * h), {})]
    big = [(r, float(t["base"]) if t else z, dict(k, plates=t)) for r, z, k in big for t in [slopes(g, r)]]
    g.shells = [Body(r) for r, _, _ in big]; g.done_doors = []; g.floor = []; over = lambda t: t[1] > min(big, key=lambda q: Polygon(q[0]).buffer(0).distance(Polygon(t[0]).buffer(0)))[1] + 1.4; T = [t for t in small if over(t)]; low = [t for t in small if not over(t)]  # above the deck they belong to
    ent = 0; g.low = min(lowest(b, ring, top, float((k["plates"] or {}).get("storey", h)), float(line.get("least", -99.0))) for ring, top, k in big)
    big = [(clear(g, r), z, k) for r, z, k in big]
    for i, (r, z, k) in enumerate(big):  # where two decks overlap the higher one keeps the place
        over = shapely.union_all([Polygon(e).buffer(.02, join_style=2) for j, (e, y, _) in enumerate(big) if y > z + .1 or y > z - .1 and j < i] or [Polygon()]); p = Polygon(r)
        if p.intersection(over).area > 1: p = p.difference(over).buffer(-.4, join_style=2).buffer(.4, join_style=2); big[i] = (tidy(M.ccw(np.array(max(getattr(p, "geoms", [p]), key=lambda v: v.area).exterior.coords)[:-1])), z, k)
    g.solid = [(Polygon(r).buffer(0), 99.0) for r, _, _ in T if len(tidy(r)) > 2 and Polygon(tidy(r)).area >= 14] + [(Polygon(r).buffer(0), z) for r, z, _ in low if Polygon(r).area > 20]  # closed parts: no floors in them below their roof
    for q_, z in g.solid: r = np.array(M.ccw(np.array(q_.exterior.coords)[:-1])); b.collide(np.c_[r, np.full(len(r), min(z, max(z for _, z, _ in T + low)))], earcut2([r]))
    for ring, top, k in big:
        others = shapely.union_all([Polygon(r) for r, _, _ in big if r is not ring] + [Polygon(r) for r, _, _ in T + low]) if len(big) + len(T) + len(low) > 1 else Polygon()
        ent += one(g, tidy(ring), top, h, mat, tint, others, first=ent == 0, plates=k["plates"])
    for ring, z, r in T: tower(g, ring, z, r, mat, tint)
    for t in (q.get("line") or {}).get("tops") or []: glasshouse(g, M.ccw(b.local(np.array(t["ring"], float))), max((z for r, z, _ in big if Polygon(r).buffer(1).contains(Polygon(b.local(np.array(t["ring"], float))).centroid)), default=big[0][1]), t)
    for ring, z, r in low:
        if Polygon(ring).area > 20: gm = b.ground(ring[:, 0], ring[:, 1]).min(); own_ = r.get("mat") or mat; w = b.walls(ring, z1=z + .25, mat=own_, tint=r.get("tint", tint), z0=gm - .5, name="annex"); b.flat_roof(ring, z + .05, "concrete_smooth", parapet=.2, thick=.2, wall_mat=own_, coping_mat=mat); g.shells.append(Body(ring)); [door(g, f, z, "service") for f in sorted(w, key=lambda f: -f.L)[:1] if f.L > 2.5 and z - b.ground(*f.point(f.L / 2, .5)) > 2.5]
    lamps(g, big, h); canopies(g, big); b.note("Parking deck built by rule: levels every %.1f m under the measured top deck (%s), entrances where the asphalt of the map touches it; piers and rails after small pictures of the campus map." % (h, "with its slopes as the lidar shows them, repeated in every storey" if line.get("plates") else "level, no lidar of it"))
    if not any(d["d"]["kind"] != "garage" for d in g.done_doors) and g.done_doors:  # people walk in beside the cars
        d = g.done_doors[0]
        with d["f"].on(d["u"], d["z"]) as p: p.mark("door", 0, 0, 0, w=round(float(d["w"]), 1))
    from site_walk import walks; walks(g); g.notes(); return b


def tidy(r): return M.tidy(r, .8)


def whole(ring):
    """The measured outline without the small bites the packer takes out of it where a road of the map ends."""
    p = q = Polygon(np.array(ring, float)).buffer(0)
    if p.area > 350:
        full = p.buffer(9, join_style=2).buffer(-9, join_style=2)
        for road, _, _, c, loose in ways():
            if road and loose and p.distance(Point(*c)) < 3.6: q = q.union(Point(*c).buffer(4.6).intersection(full))
        q = q.buffer(1.0, join_style=2).buffer(-1.0, join_style=2).simplify(1.05)
        if q.geom_type == "Polygon": c = np.array(q.exterior.coords)[:-1]; q = Polygon(np.roll(c, len(c) // 2, 0)).simplify(1.05)  # the first corner of a ring is never dropped
    return M.ccw(np.array(max(getattr(q, "geoms", [q]), key=lambda g: g.area).exterior.coords)[:-1])


def gates(g, S, levels):
    """Places where cars drive in: [(u, width, height of the ground)] of one side."""
    b = g.b; u = np.arange(1.0, S.L - 1, .5); W = foot.world()
    if len(u) < 8: return []
    c = [W.cls(*b.campus(S.a + S.dir * u[:, None] + S.out * d).T) == 3 for d in (1.6, 4.0, 7.0)]; k = c[0] & c[1] & c[2]; out = []; i = 0
    while i < len(k):
        j = i
        while j + 1 < len(k) and k[j + 1] == k[i]: j += 1
        w = (j - i + 1) * .5
        if k[i] and 3.0 <= w <= 15 and .5 < u[i] and u[j] < S.L - .5: m = float(np.clip((u[i] + u[j]) / 2, 4.6, S.L - 4.6)); out.append((m, float(np.clip(w + .5, 5.6, 7.2)), float(S.ground(np.linspace(m - w / 2, m + w / 2, 5), .5).max())))
        i = j + 1
    return [o for o in out if o[2] < levels[-1] + .3]


def clear(g, ring):
    """A road that arrives at a barely bent corner of the outline would find no room for its entrance: the bend moves along the wall."""
    ring = np.asarray(ring, float); n = len(ring); R = [c for road, w, a, c0, loose in ways() if road for a, c in [(g.b.local(a), g.b.local(c0))] if Polygon(ring).distance(Point(*c)) < 7.5]
    for i in range(n):
        p, v, q = ring[i - 1], ring[i], ring[(i + 1) % n]; d, e = (v - p) / max(np.hypot(*(v - p)), 1e-6), (q - v) / max(np.hypot(*(q - v)), 1e-6)
        if abs(d @ e) > np.cos(np.radians(14)) and any(np.hypot(*(c - v)) < 9 for c in R): l0, l1 = np.hypot(*(v - p)), np.hypot(*(q - v)); ring[i] = v + e * min(9.0, l1 / 2) if l1 > l0 else v - d * min(9.0, l0 / 2)
    return ring


def lowest(b, ring, top, h, least=-99.0):
    """Level of the lowest floor under a top deck."""
    gm = min(float(Side(b, ring[i], ring[(i + 1) % len(ring)]).ground(np.linspace(0, float(np.hypot(*(ring[(i + 1) % len(ring)] - ring[i]))), 12)).min()) for i in range(len(ring))); z = top; k = 1
    while z - h > max(gm - 1.2, least - .01) and k < 9: z -= h; k += 1
    return z


def corners(g, t):
    """The plates of a table entry: their corner points in local coordinates and how far the floor lies above the base at each."""
    x, y, a = t["frame"]; a = np.radians(a); E = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
    for u0, v0, u1, v1, ax, d0, d1 in t["list"]: yield g.b.local(np.array([[u0, v0], [u1, v0], [u1, v1], [u0, v1]], float) @ E + (x, y)), [d0, d1, d1, d0] if ax == "u" else [d0, d0, d1, d1]


def slopes(g, ring):
    """The entry of `plates` that belongs to this deck, or None."""
    p = Polygon(ring).buffer(0); A = [(shapely.union_all([Polygon(c).buffer(0) for c, _ in corners(g, t)]).intersection(p).area, i, t) for i, t in enumerate((g.sp.get("line") or {}).get("plates") or [])]
    return max(A)[2] if A and max(A)[0] > .15 * p.area else None


def fields(g, poly, t):
    """The pieces of a deck with their slopes. What no plate covers lies level at the base."""
    if t is None: return [Field(poly)]
    rest = poly; out = []; keep = lambda q: [v for v in getattr(q, "geoms", [q]) if v.geom_type == "Polygon" and v.area > 2]
    for c, d in corners(g, t): p = Polygon(c).buffer(0); plane = np.linalg.lstsq(np.c_[np.ones(4), c], d, rcond=None)[0]; out += [Field(v, plane) for v in keep(rest.intersection(p))]; rest = rest.difference(p).buffer(0)
    return out + [Field(v) for v in keep(rest)]


def sides(b, ring, parts):
    """The sides of a deck, cut where the floors behind them change from one slope to another."""
    out = []; n = len(ring)
    for i in range(n):
        s = Side(b, ring[i], ring[(i + 1) % n], parts[0].plane, corner(ring, i))
        if len(parts) == 1: out.append(s); continue
        at = lambda u: min(range(len(parts)), key=lambda k: parts[k].poly.distance(Point(*s.point(u, -.6)))); m = max(2, int(s.L / .5)); U = (np.arange(m) + .5) * s.L / m; K = [at(u) for u in U]; P = [[0.0, s.L, K[0]]]
        for j in range(1, m):
            if K[j] == K[j - 1]: continue
            lo, hi = U[j - 1], U[j]
            for _ in range(12): mid = (lo + hi) / 2; lo, hi = (mid, hi) if at(mid) == K[j - 1] else (lo, mid)
            P[-1][1] = hi; P.append([hi, s.L, K[j]])
        for j in reversed(range(len(P))):  # very short pieces join a neighbour
            if len(P) > 1 and P[j][1] - P[j][0] < .9: a, c, _ = P.pop(j); (P[j - 1].__setitem__(1, c) if j else P[0].__setitem__(0, a))
        for a, c, k in P:
            t = Side(b, s.point(a), s.point(c), parts[k].plane, s.post and a == 0)
            if a: t.step = out[-1].d(out[-1].L) - t.d(0); t.post = "joint" if abs(t.step) > .15 else False
            out.append(t)
    return out


def one(g, ring, top, h, mat, tint, others, first, plates=None):
    """One deck with its levels."""
    b = g.b; q = g.sp; poly = Polygon(ring); parts = fields(g, poly, plates); h = float((plates or {}).get("storey", h)); S = sides(b, ring, parts); n = len(S); g.floor += [(p, top) for p in parts]; line = q.get("line") or {}; gm = min(float(s.ground(np.linspace(0, s.L, 12)).min()) for s in S); L = [top]
    while L[0] - h > max(gm - 1.2, float(line.get("least", -99.0)) - .01) and len(L) < 9: L.insert(0, L[0] - h)
    bay = float((q["extra"] or {}).get("bay", 9.0)) if isinstance(q["extra"], dict) else 9.0; doors = []; G, feet = openings(g, S, poly, L); stairs = [t for t in (q.get("stairs") or []) if t.get("at")]; St, panes = {}, {}
    for i in G: G[i] = [c for c in G[i] if not others.buffer(.5).contains(Point(*S[i].point(c.u, .6)))]
    for t in stairs:
        p = b.local(np.array(t["at"], float)); i = min((i for i in range(n) if S[i].L > 9), key=lambda i: abs((p - S[i].a) @ S[i].out) + max(0, -((p - S[i].a) @ S[i].dir), (p - S[i].a) @ S[i].dir - S[i].L)); w = float(t.get("w", 6.0)); u = float(np.clip((p - S[i].a) @ S[i].dir, w / 2 + .3, S[i].L - w / 2 - .3))
        if Point(*p).distance(poly) < 6: St.setdefault(i, []).append((u - w / 2, u + w / 2, t))
        if t.get("both"): at_start = u < S[i].L / 2; j = (i - 1) % n if at_start else (i + 1) % n; D = float(t.get("deep", 3.0)); panes.setdefault(j, []).append((S[j].L - D, S[j].L, t) if at_start else (0.0, D, t))
    for i, v in feet.items():  # a footway that ends at the wall gets an open stair, unless there is one or a door of a tower beside it
        for u in v:
            w = min(4.8, S[i].L - 1.4); u = float(np.clip(u, w / 2 + .7, S[i].L - w / 2 - .7))
            if w > 3.4 and not any(a - 3.6 < u < e + 3.6 for a, e, _ in St.get(i, [])) and not others.buffer(1.0).contains(Point(*S[i].point(u, .8))) and float(S[i].ground([u], .5)[0]) < top - 2.2: St.setdefault(i, []).append((u - w / 2, u + w / 2, dict(kind="open", w=w, back=mat)))
    for i, v in St.items():  # cars keep the place the map gives them, a stair steps aside
        for j, (a, e, t) in enumerate(v):
            for c in G[i]:
                c0, c1 = c.u - c.w / 2 - .7, c.u + c.w / 2 + .7
                if a < c1 and e > c0: d = c1 - a if (a + e) / 2 >= c.u and e + c1 - a < S[i].L - .3 or a + c0 - e < .3 else c0 - e; a, e = a + d, e + d
            v[j] = (a, e, t)
        St[i] = [t for t in v if t[0] > .2 and t[1] < S[i].L - .2 and not any(t[0] < c.u + c.w / 2 + .6 and t[1] > c.u - c.w / 2 - .6 for c in G[i])]
    ramps = []; nearest = lambda p: min(range(n), key=lambda i: abs((p - S[i].a) @ S[i].out) + max(0.0, -((p - S[i].a) @ S[i].dir), (p - S[i].a) @ S[i].dir - S[i].L)); down = min(p.low() for p in parts)
    for t in line.get("links") or []:  # footbridges
        p = b.local(np.array(t["at"], float)); s = S[nearest(p)]; u = float((p - s.a) @ s.dir); w = float(t.get("w", 3.0))
        if abs((p - s.a) @ s.out) < 3: s.links += [(u - w / 2, u + w / 2, int(np.argmin([abs(v + s.d(u) - z) for v in L]))) for z in t["z"]]
    for s in S: s.piers, s.closed = [], []
    for t in line.get("closed") or []:
        p, r = b.local(np.array(t, float).reshape(2, 2)); s = S[nearest((p + r) / 2)]
        if abs(((p + r) / 2 - s.a) @ s.out) < 3: s.closed.append(tuple(sorted((float((p - s.a) @ s.dir), float((r - s.a) @ s.dir)))))
    for p in line.get("piers") or []:
        p = b.local(np.array(p, float)); s = S[nearest(p)]
        if abs((p - s.a) @ s.out) < 2.5: s.piers.append(float((p - s.a) @ s.dir))
    g.pit_z = min([L[0] + down] + [c.z + S[i].d(c.u) for i, v in G.items() for c in v] + ([g.low] if others.buffer(.6).intersects(poly) else [])) - .35
    for i, s in enumerate(S):
        cut = [(c.u - c.w / 2, c.u + c.w / 2, c.z) for c in G[i]]; side(g, s, L, h, bay, mat, tint, cut, St.get(i, []) + panes.get(i, []), others)
        for u0, u1, t in panes.get(i, []): pane(g, s, max(u0, .3), min(u1, s.L - .3), t, L, mat, tint)
        for c in G[i]: r = entrance(g, s, c, L, h, mat, tint, sign=first and not doors); d = s.d(c.u); ramps.append((r[0], r[1] + d, r[2] + d, r[3] + d)); doors.append((s, c.u, c.z + d))
        for u0, u1, t in St.get(i, []): stair(g, s.flat((u0 + u1) / 2), u0, u1, t, L, h, mat, tint)
    low = min([L[0] + down] + [z for *_, z in doors]) if L[0] > gm - .6 else L[min(1, len(L) - 1)] + down; b.pits.append(dict(ring=np.round(b.campus(np.array(M.ccw(np.array(poly.buffer(-.35, join_style=2).exterior.coords)[:-1]))), 2).tolist(), z=round(float(low) - .3, 2), open=False))
    k0 = 0 if L[0] > gm - .6 or any(r[3] < L[0] + 1.6 for r in ramps) or len(L) < 2 else 1
    floors(g, ring, poly, L, h, S, ramps, St, mat, tint, k0, parts)
    for p in parts:
        with leaning(b, p.plane): b.shadow(*prism(M.ccw(np.array(p.poly.simplify(1.2).exterior.coords)[:-1]), gm - .5 - max(0.0, -down), top + UP))
    return len(doors)


def prism(ring, z0, z1):
    from kit.walls import prism_mesh
    return prism_mesh(np.asarray(ring, float), z0, z1)


def corner(ring, i):
    """Is there a pier at the start of side i (an outer corner that is not too blunt)?"""
    a, p, c = ring[i - 1], ring[i], ring[(i + 1) % len(ring)]; u, v = (p - a) / np.hypot(*(p - a)), (c - p) / np.hypot(*(c - p)); return float(u[0] * v[1] - u[1] * v[0]) > .3


def spans(a, c, holes):
    out = [(a, c)]
    for x, y in holes: out = [p for u, v in out for p in ((u, min(v, x)), (max(u, y), v)) if p[1] - p[0] > .05]
    return out


def merged(R):
    """Neighbouring pieces of wall [u0, u1, bottom, top] with the same top as one."""
    out = []
    for u0, u1, a, c in sorted(R):
        if out and abs(out[-1][1] - u0) < .02 and abs(out[-1][3] - c) < .02: out[-1][1], out[-1][2] = u1, min(a, out[-1][2])
        else: out.append([u0, u1, a, c])
    return out


def rail(g, p, s, u0, u1, z, us, near, hid):
    """Rails over a band: three tubes, or wide boards on posts in lengths with gaps between them."""
    b = g.b; R = g.rail; m = R.get("mat", "aluminium")
    if not R.get("boards") and not R.get("tubes"): return  # a solid parapet needs none
    if R.get("boards"):
        for v0, v1 in R["boards"]:
            if not hid:
                with b.middle_only(): p.quad((u0, .1, z + v0), (u1, .1, z + v0), (u1, .1, z + v1), (u0, .1, z + v1), m, lod=(1,))
        top = max(v for _, v in R["boards"])
        for a, e in zip(*(lambda c: (c[:-1], c[1:]))(np.unique(np.clip([u0, u1, *us], u0, u1)))):
            a, e = a + (.3 if a > u0 or a == 0 else 0), e - (.3 if e < u1 or e == s.L else 0)
            if e - a < .7: continue
            k = max(1, int(round((e - a) / R.get("length", 5.4)))); w = (e - a) / k
            for i in range(k):
                x0, x1 = a + i * w + .07, a + (i + 1) * w - .07
                for v0, v1 in R["boards"]:
                    if near: p.box(x0, x1, .1, .14, z + v0, z + v1, m, skip="LR", lod=FINE, bevel=0)
                    else: p.quad((x0, .1, z + v0), (x1, .1, z + v0), (x1, .1, z + v1), (x0, .1, z + v1), m, lod=FINE); p.quad((x1, .14, z + v0), (x0, .14, z + v0), (x0, .14, z + v1), (x1, .14, z + v1), m, lod=FINE)
                for x in ((x0 + .1, x1 - .1, (x0 + x1) / 2) if x1 - x0 > 3 and near else (x0 + .1, x1 - .1)): p.quad((x - .04, .145, z + UP - .02), (x + .04, .145, z + UP - .02), (x + .04, .145, z + top - .05), (x - .04, .145, z + top - .05), R.get("post", m), lod=FINE)
        return
    for v in R["tubes"]: p.box(u0, u1, .1, .145, z + v - .045, z + v, m, skip="LRBD" if v < max(R["tubes"]) else "LRB", lod=FINE)
    top = max(R["tubes"])
    if not hid and u1 - u0 > 4:
        with b.middle_only(): p.quad((u0, .1, z + top - .06), (u1, .1, z + top - .06), (u1, .1, z + top), (u0, .1, z + top), m, lod=(1,))
    for x in np.linspace(u0, u1, max(1, int(round((u1 - u0) / 9.0))) * 3 + 1)[1:-1]: p.quad((x - .03, .146, z + UP), (x + .03, .146, z + UP), (x + .03, .146, z + top - .045), (x - .03, .146, z + top - .045), m, lod=FINE)


def side(g, s, L, h, bay, mat, tint, cut, stairs, others):
    """Piers, bands, rails and the closed part near the ground along one side."""
    b = g.b; top = L[-1]; c = g.pier / 2; block = [(u0, u1) for u0, u1, _ in stairs]; gr = lambda u0, u1: s.ground(np.linspace(max(u0, 0), min(u1, s.L), 6), .5); pit = g.pit_z - max(s.d(0), s.d(s.L)); foot0 = lambda u0, u1: min(float(gr(u0, u1).min()) - .65, float(s.ground(np.linspace(max(u0, 0), min(u1, s.L), 8), .05).min()) - .65, pit - .2)
    def aside(u):
        for a, e, _ in s.links:
            if a - c - .04 < u < e + c + .04: u = a - c - .05 if u - a < e - u else e + c + .05
        return u
    n = max(1, int(round(s.L / bay))); us = [0.0] + [aside(u) for u in (sorted(u for u in s.piers if .9 < u < s.L - .9) or [s.L * k / n for k in range(1, n)])] + [s.L]
    hid = not others.is_empty and all(others.buffer(.3).contains(Point(*s.point(s.L * k, .5))) for k in (.1, .5, .9)); COARSE_ = () if hid else COARSE; FAR_ = () if hid else FAR; short = s.L < 5.5 and not hid  # behind a tower: only drawn from near
    P = [u for u in us[1:-1] if all(not (a - .5 < u < e + .5) for a, e, _ in cut)] + [v for a, e, _ in cut for v in (a - .32, e + .32)]
    shuts = [(max(a, 0.0), min(e, s.L)) for a, e in s.closed if min(e, s.L) - max(a, 0.0) > 1]; cells = np.unique(np.round(np.r_[0, s.L, us, [v for a, e, _ in cut for v in (a, e)], [v for a in block + shuts for v in a]], 3)); cells = [(a, e) for a, e in zip(cells[:-1], cells[1:]) if e - a > .1 and a > -.01 and e < s.L + .01 and not any(x - .01 <= a and e <= y + .01 for x, y in block)]
    first = {c: len(L) - 1 if any(a - .01 <= c[0] and c[1] <= e + .01 for a, e in shuts) else next((k for k, z in enumerate(L) if z >= gr(*c).max() - .42), len(L) - 1) for c in cells}  # lowest open level of every bay
    def face(p, u0, u1, y, z0, z1, lod, band=True):
        """Front of a band or of a pier; precast ones with a joint every so many metres and none lengthwise, or one in every storey."""
        uv = None if mat != "precast_panel" else np.array([(u0, 0), (u1, 0), (u1, z1 - z0), (u0, z1 - z0)]) * (3.0 / (g.joint or 60.0), 1) + (0, .2) if band else np.array([(.4, z0), (.4 + u1 - u0, z0), (.4 + u1 - u0, z1), (.4, z1)]) * (1, 1.5 / h) - (0, (L[0] - DOWN) * 1.5 / h); p.quad((u0, y, z0), (u1, y, z0), (u1, y, z1), (u0, y, z1), mat, uv=uv, tint=tint, lod=lod)
    with s.on() as p:
        def post(x0, x1, y0, y1, z0, z1, skip="D"):  # outside plain concrete, inside in the light of the lamps up to the top deck
            m, zt = (.25 if y1 - y0 > .5 else y1), top - SLAB; face(p, x0, x1, y0, z0, z1, FINE, False); p.box(x0, x1, y0, m, z0, z1, mat, skip=skip + "BF", tint=tint, lod=FINE, bevel=0); p.box(x0, x1, m, y1, zt, z1, mat, skip="FD", tint=tint, lod=FINE); p.box(x0, x1, m, y1, z0, zt, LIT, skip="FTD" + "L" * (x0 == -.03), tint=tint, lod=FINE, bevel=0)
            if x0 == -.03: p.quad((x0, y1, z0), (x0, m, z0), (x0, m, zt), (x0, y1, zt), mat, tint=tint, lod=FINE)  # at a corner this one looks out to the next side
        for u in P:
            if any(a + .4 < u < e - .4 for a, e in block): continue
            z0, z1 = foot0(u - c, u + c), top + UP + .02; post(u - c, u + c, -.03, .55, z0, z1); face(p, u - c, u + c, -.03, z0, z1, FAR_, False)
            if not hid:
                with b.middle_only(): p.box(u - c, u + c, -.03, .4, z0, z1, mat, skip="DTFB", tint=tint, lod=(1,), bevel=0)
        if s.post: x0, x1 = (-.03, .62) if s.post is True else (-.34, .34); z0, z1 = foot0(0, .6) + min(0.0, s.step), top + UP + .02 + max(0.0, s.step); post(x0, x1, -.03, .62, z0, z1); p.box(x0, x1, -.03, .62, z0, z1, mat, skip="DTB" + "R" * (s.post is True), tint=tint, lod=COARSE, bevel=0)
        for k, z in enumerate(L):
            here = [(a, e) for a, e, j in s.links if j == k]; under = [(a, e) for a, e, j in s.links if j == k - 1 and (a, e) not in here]
            holes = [(a, e) for a, e, zd in cut if z - DOWN < zd + 2.35 and z + UP > zd - .1] + block + here; lit = LIT if k < len(L) - 1 else mat
            for u0, u1 in spans(0, s.L, holes + under) + [(a, e) for a, e in under]:
                if gr(u0, u1).min() > z + UP: continue
                z0 = max(z - DOWN, L[k - 1] + 2.36) if (u0, u1) in under else z - DOWN; p.box(u0, u1, .05, .25, z0, z + UP, mat, skip="LRBF", tint=tint, bevel=0, lod=FINE); face(p, u0, u1, .05, z0, z + UP, FINE); face(p, u0, u1, .05, z0, z + UP, () if short else COARSE_)
                if short:  # from far away one closed wall
                    with b.middle_only(): face(p, u0, u1, .05, z0, z + UP, (1,))
                for v0, v1, m in ((z0, z - SLAB, LIT), (z - SLAB, z + UP, lit)): p.quad((u1, .25, v0), (u0, .25, v0), (u0, .25, v1), (u1, .25, v1), m, tint=tint, lod=FINE)
            for u0, u1 in spans(0, s.L, [(a, e) for a, e, zd in cut if z - DOWN < zd + 2.35 and z + RAIL > zd + .02] + block + here + under) + under:
                if gr(u0, u1).min() < z + RAIL: p.collide_box(u0, u1, .05, .25, max(z - DOWN, L[k - 1] + 2.36) if (u0, u1) in under else z - DOWN, z + RAIL)
            for u0, u1 in spans(0, s.L, [(a, e) for a, e, zd in cut if zd - .5 < z + UP and z < zd + 2.4] + block + here + [c for c, f in first.items() if f > k]):  # rails with a post between the piers
                if u1 - u0 < .8 or gr(u0, u1).min() > z + .4: continue
                rail(g, p, s, u0, u1, z, us, z < gr(u0, u1).max() + 4.5, hid)
            for a, e in here:  # a footbridge ends here: a level sill at the height the floor has in the middle, jambs, no band
                with s.flat((a + e) / 2).on() as q: q.box(a, e, 0, .36, z - SLAB, z + .004, "concrete_smooth", lod=MID, bevel=0); q.collide_quad((a, 0, z), (e, 0, z), (e, .36, z), (a, .36, z))
                for x in (a, e): p.collide_box(x - .1 if x == a else x, x if x == a else x + .1, .05, .25, z - DOWN, z + RAIL)
        for a, e, zd in cut:  # a beam 2.7 m above the lanes where the next band is much higher
            hi = next((z for z in L if z - DOWN >= zd + 2.35), None)
            if hi is not None and hi - DOWN > zd + 3.1: p.box(a, e, .05, .25, zd + 2.7, min(zd + 3.2, hi - DOWN + .02), mat, skip="LR", tint=tint, lod=MID)
        shut = []; deep = min(L[0] - .3, pit - .25)  # closed wall where the ground hides the floors; its inner face reaches below the ground under the lowest slab: one looks there through holes in the floor
        for (u0, u1), k0 in first.items():
            G = gr(u0, u1); gate = next((zd for a, e, zd in cut if a - .01 <= u0 and u1 <= e + .01), None); z1 = L[k0] - DOWN + .02 if gate is None else gate - .02
            zf = foot0(u0, u1)
            if z1 > zf + .05: p.quad((u0, .1, zf), (u1, .1, zf), (u1, .1, z1), (u0, .1, z1), mat, tint=tint, lod=FINE); p.collide_box(u0, u1, .1, .3, zf, z1); shut.append([u0, u1, zf, z1])
            zi = z1 if gate is None else gate - .12 if gate > L[0] + .6 else deep  # below an entrance on a higher storey too: the storeys underneath look at this side of it, the ramp hides its upper edge
            if zi > deep + .3: p.quad((u1, .27, deep), (u0, .27, deep), (u0, .27, zi), (u1, .27, zi), LIT, tint=tint, lod=FINE)
        for u0, u1 in block:  # below a stair that starts on higher ground outside, the wall of the storeys underneath goes on
            u0, u1 = max(u0, 0.0), min(u1, s.L); z1 = float(gr(u0, u1).max()) - .02
            if z1 > L[0] + .6: p.quad((u1, .27, deep), (u0, .27, deep), (u0, .27, z1), (u1, .27, z1), LIT, tint=tint, lod=FINE); p.collide_box(u0, u1, .1, .3, foot0(u0, u1), z1)
        for u0, u1, zf, z1 in merged(shut):
            if hid: continue
            q = ((u0, .1, zf), (u1, .1, zf), (u1, .1, z1), (u0, .1, z1))
            with b.middle_only(): p.quad(*q, mat, tint=tint, lod=(1,))
            if not short and (u1 - u0) > 2.5 and z1 - float(gr(u0, u1).min()) > 1.0:
                with far_only(b): p.quad(*q, mat, tint=tint, lod=FAR)
        if short and block != [(0.0, s.L)]:
            with far_only(b): p.quad((0, .05, foot0(0, s.L)), (s.L, .05, foot0(0, s.L)), (s.L, .05, top + UP), (0, .05, top + UP), mat, tint=tint, lod=FAR)


IN = 4.0  # metres behind the wall: barriers
FLANK = 1.8  # metres: width of the sloping side of a ramp


def entrance(g, s, c, L, h, mat, tint, sign):
    """Opening for cars: lanes, an island with ticket posts, barriers, height bar, arrows, a strip for people where a footway arrives, and inside a ramp to the nearest level."""
    b = g.b; u, w, z = c.u, c.w, c.z; pit = g.pit_z - max(s.d(u - w / 2), s.d(u + w / 2)); k = int(np.argmin([abs(v - z) for v in L])); k = next((i for i, v in enumerate(L) if abs(v - z) < 1.7), k) if c.walk else k; zl = L[k]; run = float(np.clip(abs(zl - z) / .09, 0, 17)) if abs(zl - z) > .04 else 0.0; a = w / 2; g.done_doors.append(dict(f=s, u=u, z=z, d=dict(kind="garage"), w=w)); l0, l1 = c.lane[0] - u, c.lane[1] - u; lm = (l0 + l1) / 2; two = l1 - l0 > 5.4
    way = [q for q in (((v - s.a) @ s.dir - u, -(v - s.a) @ s.out) for v in g.inside) if .3 < q[1] < run + .3 and abs(q[0]) < a + 3] if run else []; fl = [FLANK if way and min(q[0] for q in way) < .4 - a else 0, FLANK if way and max(q[0] for q in way) > a - .4 else 0]  # a footway leaves the ramp sideways: there it has a sloping flank instead of a wall
    with s.on(u, z) as p:
        if run: p.quad((-a, .05, 0), (a, .05, 0), (a, .05 + run, zl - z), (-a, .05 + run, zl - z), LIT, tint=100)
        if run and not sum(fl): p.quad((-a, .05 + run, zl - z), (a, .05 + run, zl - z), (a, .22 + run, zl - z), (-a, .22 + run, zl - z), LIT, tint=100)  # the opening in the floor reaches that far
        for sx, e in ((-1, fl[0]), (1, fl[1])):
            if e: r_ = [(sx * a, .3, .25 / run * (zl - z)), (sx * (a + e), .3, zl - z), (sx * (a + e), .05 + run, zl - z), (sx * a, .05 + run, zl - z)]; r_ = r_ if sx > 0 else r_[::-1]; p.poly(r_, LIT, tint=100, lod=MID); p.collide_quad(*r_); p.poly([(sx * a, .3, 0), (sx * (a + e), .3, 0), (sx * (a + e), .3, zl - z), (sx * a, .3, .25 / run * (zl - z))][::-sx], mat, tint=tint, lod=MID); p.collide_box(*sorted((sx * a, sx * (a + e))), .2, .3, min(0, zl - z), max(0, zl - z))
        r = run or .8; p.collide_quad((-a, .0, 0), (a, .0, 0), (a, .05 + r, zl - z), (-a, .05 + r, zl - z)); p.collide_quad((-a, .05 + r, zl - z), (a, .05 + r, zl - z), (a, .6 + r, zl - z), (-a, .6 + r, zl - z))
        for sx in (-1, 1) if run else ():
            if not fl[(sx + 1) // 2]: p.collide_box(*sorted((sx * a, sx * (a + .1))), .3, .05 + run, pit - .2 - z, max(0, zl - z) + .2)
        for sx in (-1, 1):
            if run and not fl[(sx + 1) // 2]: q = [(sx * a, .05, pit - .2 - z), (sx * a, .05 + run, pit - .2 - z), (sx * a, .05 + run, max(0, zl - z) + .2), (sx * a, .05, max(0, zl - z) + .2)]; p.poly(q if sx < 0 else q[::-1], mat, tint=tint, lod=MID)
        o1 = reach(s, c.on); O = np.linspace(o1, .0, 4); X = np.linspace(-a - .25, a + .25, 4); G = [s.ground(u + X, max(o, .3)) - z for o in O]; end = np.maximum(G[0], float(np.median(s.ground(c.on, o1))) - z - .05 * np.maximum(0, abs(X - lm) - (l1 - l0) / 2 + .6)) + .012  # beside the lanes the apron does not follow a slope down
        Q = [np.c_[X, np.full(4, -o if o else .06), np.maximum(end * o / o1, np.where(v < end * o / o1 + .15, v + .012, -9)) if o else np.zeros(4)] for o, v in zip(O, G)]; p.grid(np.stack(Q, 1), "step_concrete", lod=MID)
        for q, r in zip(Q[:-1], Q[1:]): [p.collide_quad(q[i], q[i + 1], r[i + 1], r[i]) for i in range(3)]
        for k, i in ((0, 0), (1, 3)):  # its free sides are little walls, with an upstand where one could fall
            e = np.array([v[i] for v in Q]); gz = np.array([v[i] for v in G]); gz[-1] = min(0, gz[-1]); drop = float((e[:, 2] - gz).max())
            if drop < .15: continue
            x0, x1 = sorted((e[0, 0], e[0, 0] - np.sign(e[0, 0]) * .2)); up = .75 if float((e[:, 2] - gz)[-e[:, 1] > 1.1].max(initial=0)) > .5 else .1;  # the strip right at the wall is dug out in the terrain model, not in truth
            H = e[:, 2] + up
            for m in range(len(Q) - 1):
                (ya, yb), (ha, hb_), lo = (e[m, 1], e[m + 1, 1]), (H[m], H[m + 1]), float(gz.min()) - .4
                for x, flip in ((x0, False), (x1, True)): q = [(x, yb, lo), (x, ya, lo), (x, ya, ha), (x, yb, hb_)]; p.poly(q[::-1] if flip else q, "concrete_cast", lod=MID)
                p.poly([(x0, ya, ha), (x1, ya, ha), (x1, yb, hb_), (x0, yb, hb_)], "concrete_cast", lod=MID)
            p.poly([(x0, e[0, 1], lo), (x1, e[0, 1], lo), (x1, e[0, 1], H[0]), (x0, e[0, 1], H[0])], "concrete_cast", lod=MID)
            if up > .5: p.collide_box(x0, x1, -o1, .06, lo, float(H.max()))
        E_ = Q[0]; dz = E_[:, 2] - G[0]
        if dz.max() > .1: p.grid(np.stack([np.c_[X, np.full(4, -o1), np.minimum(G[0], E_[:, 2]) - .3], E_], 1), "step_concrete", lod=MID)
        if c.walk:
            p.quad((-.9, .3, 2.42), (-.9, .5, 2.42), (.9, .5, 2.42), (.9, .3, 2.42), "lamp_glow", lod=MID); p.mark("light", 0, .5, 2.35, light="ceiling")
            for sx in [k for k in (-1, 1) if run and not fl[(k + 1) // 2]]: p.handrail([(sx * (a - .08), .3, .02), (sx * (a - .08), run, zl - z)], h=.95, mat="aluminium", kind="pipe", rails=1, post=2.4)
            g.walks.append(dict(f=s, u=u, out=1.8, w=2.0, z=z, main=True, house=False)); return Polygon([s.point(u - a - fl[0]), s.point(u + a + fl[1]), s.point(u + a + fl[1], -run - .2 * (not sum(fl))), s.point(u - a - fl[0], -run - .2 * (not sum(fl)))]), min(z, zl), max(z, zl) + 2.4, zl
        f = lambda y: (zl - z) * float(np.clip((y - .05) / run, 0, 1)) if run else zl - z; y0, y1 = IN - 1.5, IN + 1.6; zi = f(IN) + .15; m0 = lm if two else l0 + .45
        A, B, Y = m0 - .45, m0 + .45, (y0, y1); za, zc = f(y0) + .15, f(y1) + .15; top_ = [(A, y0, za), (B, y0, za), (B, y1, zc), (A, y1, zc)]; p.collide_quad(*top_)  # the island follows the ramp
        for q in (top_, [(A, y0, za - .25), (B, y0, za - .25), (B, y0, za), (A, y0, za)], [(B, y1, zc - .25), (A, y1, zc - .25), (A, y1, zc), (B, y1, zc)], [(A, y1, zc - .25), (A, y0, za - .25), (A, y0, za), (A, y1, zc)], [(B, y0, za - .25), (B, y1, zc - .25), (B, y1, zc), (B, y0, za)]): p.poly(q, "concrete_smooth", lod=MID)
        [p.collide_box(m0 + sx * .2 - .17, m0 + sx * .2 + .17, y - .15, y + .15, zi - .2, zi + 1.25) for sx, y in ((-1, IN - .8), (1, IN + .8))[:2 if two else 1]]
        for sx, y in ((-1, IN - .8), (1, IN + .8))[:2 if two else 1]: x = m0 + sx * .2; p.box(x - .17, x + .17, y - .15, y + .15, zi - .12, zi + 1.25, "metal_panel_dark", skip="D", lod=MID); p.quad((x - .1, y - .153, zi + .95), (x + .1, y - .153, zi + .95), (x + .1, y - .153, zi + 1.12), (x - .1, y - .153, zi + 1.12), "glass_dark", lod=FINE)
        p.box(m0 - .25, m0 + .01, IN - .13, IN + .13, zi, zi + 1.0, "paint_white", skip="D", lod=MID)
        for sx in (-1, 1) if two else (1,):
            x0, x1 = sorted((m0 + sx * .15, (l1 if sx > 0 else l0) - sx * .25)); up = True  # open: one may walk in
            if up: p.pipe([(m0 + sx * .15, IN + sx * .1, zi + .9), (m0 + sx * .6, IN + sx * .1, zi + 2.05)], .035, "paint_white", n=(6, 4, 0))
            else: p.box(x0, x1, IN - .03, IN + .03, zi + .82, zi + .92, "paint_white", lod=MID); [p.box(x - .16, x + .16, IN - .034, IN + .034, zi + .818, zi + .922, "brick_red", lod=FINE) for x in np.arange(x0 + .4, x1 - .1, .75)]
            x = (x0 + x1) / 2; q = np.array([(-.07, 0), (.07, 0), (.07, 1.0), (.3, 1.0), (0, 1.7), (-.3, 1.0), (-.07, 1.0)]) * (1, sx) + (x, .55 if sx > 0 else 2.25); q = q if sx > 0 else q[::-1]; p.poly([(*v, f(v[1]) + .012) for v in q], "marking_white" if "marking_white" in MAT else "paint_white", lod=FINE)  # arrow: in on the right, out on the left
        if c.foot:  # people walk beside the cars, posts between
            e = l1 if c.foot[0] - u > lm else l0; p.poly([(*v, f(v[1]) + .012) for v in ((e - .06, .3), (e + .06, .3), (e + .06, IN + .1), (e - .06, IN + .1))], "marking_white" if "marking_white" in MAT else "paint_white", lod=FINE)
            for y in (.5, 1.7, 2.9): p.at(e, y, f(y)).__enter__().pipe([(0, 0, -.3), (0, 0, 1.0)], .08, "paint_white", n=(10, 5, 0))
        up = next((v for v in L if v - DOWN > z + 1.9), None); hb = 2.45 if up is None else float(np.clip(up - DOWN - z - .16, 2.1, 2.45))  # the bar hangs below the band, so it never crosses the name on it
        p.pipe([(l0 + .15, -.12, hb), (l1 - .15, -.12, hb)], .06, "paint_white", n=(8, 5, 0)); [p.box(x - .008, x + .008, -.128, -.112, hb, hb + .4, "bronze_dark", skip="TD", lod=FINE) for x in (l0 + .5, l1 - .5)]
        for x in np.arange(l0 + .45, l1 - .3, .9): p.box(x - .2, x + .2, -.185, -.055, hb - .062, hb + .062, "brick_red", skip="LRB", lod=FINE, bevel=0)
        for sx in (-1, 1): p.at(sx * (a + .75), -.55, float(b.ground(*s.point(u + sx * (a + .75), .55))) - z).__enter__().pipe([(0, 0, -.3), (0, 0, 1.0)], .08, "paint_white", n=(10, 5, 0))
        if sign and up is not None and g.sp["name"]:
            t = g.sp["name"].upper(); W = min(len(t) * .27, w - .5); p.letters(t, min(.34, W / len(t) / .74), "sign_dark", z=up - z - DOWN + .33, y=.045, font="DejaVu Sans", weight="bold", width=W)
    g.walks.append(dict(f=s, u=u + lm, out=1.8, w=min(w - .2, 3.4), z=z, main=True, house=False)); return Polygon([s.point(u - a - fl[0]), s.point(u + a + fl[1]), s.point(u + a + fl[1], -run - .2 * (not sum(fl))), s.point(u - a - fl[0], -run - .2 * (not sum(fl)))]), min(z, zl), max(z, zl) + 2.4, zl


def glazed(p, x0, x1, z0, z1, y, metal, n, lod=MID):
    """One field of glass in a metal frame with n panes side by side."""
    p.frame(x0, x1, z0, z1, .06, y - .03, y + .05, metal, lod=lod); p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), "glass_curtain", lod=ALL); [p.box(x - .03, x + .03, y - .02, y + .02, z0, z1, metal, skip="TDB", lod=lod) for x in np.linspace(x0, x1, n + 1)[1:-1]]


def pane(g, s, u0, u1, t, L, mat, tint):
    """The return side of a glazed stair at a corner."""
    G = float(s.ground([(u0 + u1) / 2], .8)[0])
    with s.flat((u0 + u1) / 2).on() as p:
        for k, z in enumerate(L):
            lo = (L[k - 1] if k else G - .4) + .25; lo = max(lo, G + .1)
            if z - DOWN - lo > .6: glazed(p, u0, u1, lo, z - .45, .11, t.get("frame", "bronze_dark"), 2, FINE)
            if z > G: face_ = [(u0, .05, max(z - .45, G - .5)), (u1, .05, max(z - .45, G - .5)), (u1, .05, z + .25), (u0, .05, z + .25)]; p.poly(face_, mat, tint=tint)
        p.box(u0, u1, .08, .28, G - .6, max(G + .35, L[0] - .1), mat, skip="D", tint=tint, lod=FINE); p.collide_box(u0, u1, .05, .25, G - .6, L[-1] + 1.1)


def stair(g, s, u0, u1, t, L, h, mat, tint):
    """Stair in a bay of the facade: two flights to every storey, a coloured or plain back wall, a cage with a light roof on the top deck."""
    b = g.b; w = u1 - u0; m = (u0 + u1) / 2; back = t.get("back", "stucco_tan"); glass = t.get("kind") == "glass"; G = float(s.ground([m], .8)[0]); k0 = next(k for k, z in enumerate(L) if z >= G - .6); X = np.linspace(m - min(w / 2, 1.4), m + min(w / 2, 1.4), 5); G = max(float(s.ground(X, o).max()) for o in (.3, .7, 1.1, 1.5)); z0 = L[k0] if 0 <= L[k0] - G < .16 else G + .015; D = float(t.get("deep", 3.0)); fw = (D - .7) / 2; metal = t.get("frame", "bronze_dark"); top = L[-1]
    with s.on(m, 0) as p:
        a = w / 2; [p.box(x - .3, x + .3, -.03, .57, float(s.ground([m + x], .5)[0]) - .5, top + UP, mat, skip="D", tint=tint, lod=MID) for x in (-a, a)]; [p.quad((x - .3, -.03, G - .8), (x + .3, -.03, G - .8), (x + .3, -.03, top + UP), (x - .3, -.03, top + UP), mat, tint=tint, lod=FAR) for x in (-a, a)]; p.quad((-a, D, z0 - .5), (a, D, z0 - .5), (a, D, top + 1.1), (-a, D, top + 1.1), back)
        for sx in (-1, 1): r = [(sx * (a - .3), .2, z0 - .5), (sx * (a - .3), D, z0 - .5), (sx * (a - .3), D, top + .3), (sx * (a - .3), .2, top + .3)]; p.poly(r if sx < 0 else r[::-1], back, lod=MID)
        p.poly([(-a, 0, z0), (a, 0, z0), (a, D, z0), (-a, D, z0)], "step_concrete", lod=MID); p.collide_quad((-a, 0, z0), (a, 0, z0), (a, D, z0), (-a, D, z0)); p.box(-a, a, .1, .3, G - .5, z0, mat, skip="TB", tint=tint, lod=MID); p.collide_box(-a, a, D, D + .2, z0 - .5, top + 1.1); [p.collide_box(*sorted((sx * a, sx * (a - .3))), 0, D, z0 - .5, top + 1.1) for sx in (-1, 1)]
        Z = [z0] + [z for z in L if z > z0 + 1.2]
        with b.middle_only():
            for sx in (-1, 1): r = [(sx * (a - .3), .05, z0 - .5), (sx * (a - .3), D, z0 - .5), (sx * (a - .3), D, top + .3), (sx * (a - .3), .05, top + .3)]; p.poly(r if sx < 0 else r[::-1], back, lod=(1,))
            for lo, hi in zip(Z[:-1], Z[1:]): x = a - 1.35; p.quad((-x, .4, (lo + hi) / 2 - .2), (x, .4, lo - .2), (x, .4, lo), (-x, .4, (lo + hi) / 2), "step_concrete", lod=(1,)); p.quad((-x, .55 + fw, (lo + hi) / 2 - .2), (x, .55 + fw, hi - .2), (x, .55 + fw, hi), (-x, .55 + fw, (lo + hi) / 2), "step_concrete", lod=(1,)) if not glass else None
        for lo, hi in zip(Z[:-1], Z[1:]):
            mid = (lo + hi) / 2; x = a - 1.35; p.box(-x - 1.0, -x, .35, D, mid - .16, mid, "step_concrete", lod=MID); p.box(x, x + 1.0, .35, D, hi - .18, hi, "step_concrete", lod=MID)
            for (xa, za), (xb, zb), y in (((x, lo), (-x, mid), .4), ((-x, mid), (x, hi), .55 + fw)):
                P = [(xa, y, za), (xb, y, zb), (xb, y + fw, zb), (xa, y + fw, za)]; d = np.array([0, 0, .2]); up = np.array(P if xb > xa else P[::-1]); p.poly(up, "step_concrete", lod=MID); p.poly((up - d)[::-1], mat, tint=tint, lod=MID); f = [np.array((xa, y, za)) - d, np.array((xb, y, zb)) - d, np.array((xb, y, zb)), np.array((xa, y, za))]; p.poly(f if xb > xa else f[::-1], mat, tint=tint, lod=MID)
                for v in (.5, .95): p.pipe([(xa, y + .04, za + v), (xb, y + .04, zb + v)], .022, back if v < .6 else "aluminium", n=(5, 0, 0))
            p.box(-a + .3, a - .3, .05, .25, hi - .45, hi + .25, mat, skip="LR", tint=tint, lod=FINE); p.quad((-a + .3, .05, hi - .45), (a - .3, .05, hi - .45), (a - .3, .05, hi + .25), (-a + .3, .05, hi + .25), mat, tint=tint, lod=COARSE)
            if glass: glazed(p, -a + .3, a - .3, lo + (.25 if lo > z0 + .1 else 2.3), hi - .45, .11, metal, 3)
            elif lo > z0 + .1: [p.box(-a + .3, a - .3, .1, .145, lo + v - .045, lo + v, "aluminium", skip="LR", lod=FINE) for v in (.45, .7, 1.0)]
        rh = top + 2.75; p.box(-a - .35, a + .35, -.35, D + .5, rh, rh + .2, "metal_panel_dark", bevel=0, lod=FINE); p.box(-a - .35, a + .35, -.35, D + .5, rh, rh + .2, "metal_panel_dark", bevel=0, skip="DB", lod=COARSE)
        for x in (-a + .1, a - .1):
            for y in (.1, D): p.box(x - .06, x + .06, y - .06, y + .06, top + UP if y < 1 else top, rh, "bronze_dark", skip="TD", lod=FINE)
        if glass:  # the head over the top deck is a cage of glass
            glazed(p, -a + .16, a - .16, top + UP, rh, .1, metal, 3, FINE)
            for rot, y0, w_ in ((180, D, a - .16), (90, a - .1, D / 2 - .05), (-90, a - .1, D / 2 - .05)):
                with p.at(0 if rot == 180 else (y0 if rot == 90 else -y0), y0 if rot == 180 else D / 2 + .05, 0, rot=rot) as q: glazed(q, -w_, w_, top + (UP if rot != 180 else .05), rh, 0, metal, 3 if rot == 180 else 2, FINE)
        else:
            for y in (.1, D): [p.box(-a + .1, a - .1, y - .02, y + .02, top + v - .04, top + v, "bronze_dark", skip="LR", lod=FINE) for v in (.75, 1.1, 1.6)]
        with p.at(0, 0, z0) as e: e.extrude([(-a + .3, -1.5), (a - .3, -1.5), (a - .3, 0), (-a + .3, 0)], -.7, 0, "step_concrete", collide=True, lod=MID)
        p.quad((-.6, .8, z0 + 2.35), (-.6, 1.0, z0 + 2.35), (.6, 1.0, z0 + 2.35), (.6, .8, z0 + 2.35), "lamp_glow", lod=MID); p.mark("light", 0, .9, z0 + 2.3, light="ceiling"); p.mark("door", 0, 0, z0, w=1.8)
    g.done_doors.append(dict(f=s, u=m, z=z0, d=dict(kind="side"), w=1.8)); g.walks.append(dict(f=s, u=m, out=1.4, w=2.0, z=z0, main=True, house=False))


STALL, DEEP, AISLE = 2.6, 5.2, 6.4  # metres: a place for one car, and the lane between two rows


def rows_of(poly, lo, hi):
    """How the rows of cars lie on a piece of the top deck: along its long side; (long side is x, extent along, extent across, one row only: +1 at the low, -1 at the high edge)."""
    w, d = hi - lo; long = bool(w >= d); U0, U1, V0, V1 = (lo[0], hi[0], lo[1], hi[1]) if long else (lo[1], hi[1], lo[0], hi[0]); one = 0
    if V1 - V0 < 2 * DEEP + 4.6: at = (lambda u, v: (u, v)) if long else (lambda u, v: (v, u)); touch = lambda v: LineString([at(U0, v), at(U1, v)]).buffer(.7).intersection(poly.exterior).length; one = 1 if touch(V0) >= touch(V1) else -1
    return long, U0, U1, V0, V1, one


def stalls(g, area, z, lo, hi, field, outline):
    """Parking on the top deck: rows along the long side with painted lines, wheel stops and arrows, and places where the game may put cars (meta.cars)."""
    b = g.b; long, U0, U1, V0, V1, one = rows_of(outline, lo, hi); at = (lambda u, v: (u, v)) if long else (lambda u, v: (v, u)); wide = V1 - V0; m = max(1, int((wide + 1.6) / (2 * DEEP + AISLE))); mod = wide / m
    ok = area.buffer(-.3); rows = []; rng = np.random.default_rng(abs(hash(round(float(U0 + V0 * 3 + z), 2))) % 2 ** 32); posts = shapely.union_all([Point(*p).buffer(.45) for p in getattr(g, "posts", [])]) if getattr(g, "posts", None) else Polygon()
    for i in range(m):
        if one >= 0: rows.append((V0 + i * mod, 1, i == 0))
        if one <= 0: rows.append((V0 + (i + 1) * mod, -1, i == m - 1))
    n = int((U1 - U0 - .8) / STALL); u0 = (U0 + U1 - n * STALL) / 2; line = lambda a, c, e, up=.012, **k: b.quad(*[(*at(*q), z + up) for q in (((a - .05, c), (a + .05, c), (a + .05, e), (a - .05, e)) if long else ((a + .05, c), (a - .05, c), (a - .05, e), (a + .05, e)))], "paint_white", tint=112, **k)
    drawn = "deck_stalls" in MAT; free = {}
    for v, s, edge in rows:
        for k in range(n):
            a = u0 + k * STALL
            if not edge and (a < U0 + 11 or a + STALL > U1 - 11): continue  # cars turn at the ends
            q = Polygon([at(a, v + s * .35), at(a + STALL, v + s * .35), at(a + STALL, v + s * DEEP), at(a, v + s * DEEP)])
            if ok.contains(q): free[round(v, 2), s, k] = (a, v, s, edge)
    for (vk, s, k), (a, v, s, edge) in free.items():
        for x, other in ((a, (vk, s, k - 1)), (a + STALL, (vk, s, k + 1))):
            if x > a or other not in free:
                if drawn: continue
                twin = (vk, -s, k) in free; v0, v1 = (v + (-DEEP if twin else .3) * s, v + DEEP * s)
                if twin and s < 0: continue
                v0, v1 = sorted((v0, v1)); line(x, v0, v1, lod=FINE)
                with b.middle_only(): line(x, v0, v1, lod=(1,), up=.03)
        c, y = a + STALL / 2, v + s * .62; p, q = at(c - .9, y - .075), at(c + .9, y + .075)
        if edge: b.box(min(p[0], q[0]), max(p[0], q[0]), min(p[1], q[1]), max(p[1], q[1]), z, z + .12, "concrete_white", skip="D", lod=FINE)
        if rng.random() < .42 and not posts.intersects(Point(*at(c, v + s * 2.9)).buffer(1.1)):
            t = b.campus(np.array(at(c, v + s * 2.95), float)); e = b.R.T @ np.array(at(0, -s if rng.random() < .75 else s), float); b.cars.append([*np.round(t, 2).tolist(), round(float(z + field.d(*at(c, v + s * 2.95))), 2), round(float(np.degrees(np.arctan2(*e)) % 360), 1)])
    for i in range(m):  # arrows: down one lane, up the next
        v = V0 + (i + .5) * mod if not one else (V0 + V1 + one * DEEP) / 2; k = 1 if i % 2 == 0 else -1
        for u in np.arange(U0 + 14, U1 - 10, 24.0):
            q = [at(u + k * x, v + y) for x, y in ((-1.2, -.08), (.2, -.08), (.2, -.32), (1.2, 0), (.2, .32), (.2, .08), (-1.2, .08))]; q = M.ccw(np.array(q, float))
            if ok.contains(Polygon(q)): b.poly(np.c_[q, np.full(len(q), z + .012)], "paint_white", tint=112, lod=FINE)


RAMP = 5.8  # metres: width of the ramps between the floors with their side walls


def climb(g, ring, poly, h, ramps, wells):
    """Where the ramps between the floors lie: one above the other in a straight strip along the house, in the place of a double row of cars near the middle, or else of
    a row at a wall. None where the house is too short for them. at: (along, across) to local x, y; block: the rows that are lost."""
    lo, hi = ring.min(0), ring.max(0); long = hi[0] - lo[0] >= hi[1] - lo[1]; U0, U1, V0, V1 = (lo[0], hi[0], lo[1], hi[1]) if long else (lo[1], hi[1], lo[0], hi[0]); n = min(h / .075, U1 - U0 - 19.0)
    if n < h / .135: return None
    at = (lambda u, v: (u, v)) if long else (lambda u, v: (v, u)); wide = V1 - V0; m = max(1, int((wide + 1.6) / (2 * DEEP + AISLE))); mod = wide / m; mid = (V0 + V1) / 2; inner = poly.buffer(-.4); bad = shapely.union_all([r.buffer(.9) for r, *_ in ramps] + [w.buffer(.9) for w in wells]) if ramps or wells else Polygon()
    area = lambda u0, u1, v0, v1: box(*np.r_[np.minimum(at(u0, v0), at(u1, v1)), np.maximum(at(u0, v0), at(u1, v1))]); a = RAMP / 2 + .1
    V = [(v, DEEP, DEEP) for v in sorted((V0 + i * mod for i in range(1, m)), key=lambda v: abs(v - mid))] + [(V0 + .4 + a, a + .4, a), (V1 - .4 - a, a, a + .4)] + [(v, a, a) for v in sorted(np.arange(V0 + a + .5, V1 - a - .4, 1.5), key=lambda v: abs(v - mid))]
    for v, d0, d1 in V:
        for du in (0, 4, -4, 8, -8, 12, -12, 16, -16, 20, -20):
            u = (U0 + U1) / 2 + du; q = area(u - n / 2, u + n / 2, v - a, v + a)
            if inner.contains(area(u - n / 2 - 5.0, u + n / 2 + 5.0, v - a, v + a)) and not bad.intersects(q): return dict(u0=u - n / 2, u1=u + n / 2, v=v, hole=q, block=area(u - n / 2 - .4, u + n / 2 + .4, v - d0, v + d1), at=at, long=long, n=n)
    return None


def climbs(g, R, L, k0, mat, tint):
    """The ramps themselves with their side walls, the parapets round the opening in every floor, and what lies under the lowest one."""
    b = g.b; a, t, n, top = RAMP / 2, .16, R["n"], len(L) - 1; roof = mat
    with b.at(*R["at"](R["u0"], R["v"]), 0, rot=0 if R["long"] else 90) as p:
        for k in range(k0, top):
            z, y = L[k], L[k + 1]; lod = MID if k == top - 1 else FINE; mat = roof if k == top - 1 else LIT; p.quad((0, -a, z), (n, -a, y), (n, a, y), (0, a, z), "concrete_smooth" if k == top - 1 else LIT, tint=92, lod=lod); p.collide_quad((0, -a, z), (n, -a, y), (n, a, y), (0, a, z)); p.quad((0, a, z - .28), (n, a, y - .28), (n, -a, y - .28), (0, -a, z - .28), LIT, tint=112, lod=FINE)
            for s in (-1, 1):
                for o, f in ((a, s), (a - t, -s)): q = [(0, s * o, z - .28), (n, s * o, y - .28), (n, s * o, y + .95), (0, s * o, z + .95)]; p.poly(q if f < 0 else q[::-1], mat, tint=tint, lod=FINE); p.collide_quad(*(q if f < 0 else q[::-1]))
                q = [(0, s * a, z + .95), (n, s * a, y + .95), (n, s * (a - t), y + .95), (0, s * (a - t), z + .95)]; p.poly(q if s < 0 else q[::-1], mat, tint=tint, lod=FINE); p.collide_quad(*(q if s < 0 else q[::-1]))
                if k > k0: p.box(0, n, *sorted((s * (a + .02), s * (a + .18))), z - .28, z + .95, mat, skip="LR", tint=tint, lod=FINE, bevel=0); p.collide_box(0, n, *sorted((s * a, s * (a + .18))), z - .28, z + .95)
                else: q = [(0, s * a, z), (n, s * a, z), (n, s * a, y - .28)]; p.poly(q if s < 0 else q[::-1], mat, tint=tint, lod=FINE); p.collide(q if s < 0 else q[::-1], [[0, 1, 2]])
            if k == k0: q = [(n, -a, z), (n, a, z), (n, a, y - .28), (n, -a, y - .28)]; p.poly(q, mat, tint=tint, lod=FINE); p.collide_quad(*q)
        z = L[top]; mat = roof; [p.box(0, n, *sorted((s * (a + .02), s * (a + .18))), z - .28, z + .95, mat, skip="LR", tint=tint, lod=MID, bevel=0) for s in (-1, 1)]; p.box(-.18, -.02, -a - .18, a + .18, z - .28, z + .95, mat, tint=tint, lod=MID, bevel=0)
        [p.collide_box(0, n, *sorted((s * a, s * (a + .18))), z - .28, z + .95) for s in (-1, 1)]; p.collide_box(-.18, 0, -a - .18, a + .18, z - .28, z + .95)
        p.quad((0, -a, z + .04), (n, -a, z + .04), (n, a, z + .04), (0, a, z + .04), "concrete_smooth", tint=62, lod=FAR)


CELL = 12.0  # metres: grid of the floors, for the shade at its corners
DEPTH = 11.0  # metres: so far one sees into the house from the street; the middle stage draws floors and ceilings up to there


def pieces(area, least=.3): return [r for r in getattr(area, "geoms", [area]) if r.geom_type == "Polygon" and r.area > least]


def sheet(b, area, z, mat, tint, lod, up=True, uv=None):
    """Level plane over any area, holes included, seen from above or from below."""
    for r in pieces(area): c = [np.array(q.coords)[:-1] for q in (r.exterior, *r.interiors)]; c[0] = M.ccw(c[0]); V = np.vstack(c); I = earcut2(c); b.emit(np.c_[V, np.full(len(V), z)], I if up else I[:, ::-1], np.broadcast_to([0, 0, 1.0 if up else -1.0], (len(V), 3)), (V if uv is None else uv(V)) * (1, 1 if up else -1), mat, tint=tint, lod=lod)


def guards(g, parts, L, h, mat, tint, k0):
    """Where two slopes lie side by side at different heights: a kerb wall a metre high along both floors, or a wall up to the underside of the neighbour where no floor of it lies lower.
    Returns the open stretches of the top deck, where cars change over from one to the other. Leaves places for lamp masts in g.masts."""
    b = g.b; N = len(L) - 1; out = []; g.ends = []
    for A in parts:
        r = M.ccw(np.array(A.poly.exterior.coords)[:-1])
        for p, q in zip(r, np.roll(r, -1, 0)):
            le = float(np.hypot(*(q - p)))
            if le < .5: continue
            e = (q - p) / le; o = np.array([e[1], -e[0]]); n = max(2, int(le / .25)); T = (np.arange(n) + .5) * le / n; Q = p + e * T[:, None] + o * .06; own = [next((i for i, B in enumerate(parts) if B is not A and B.poly.contains(Point(*c))), -1) for c in Q]; rot = float(np.degrees(np.arctan2(e[1], e[0]))); i = 0
            while i < n:
                j = i
                while j + 1 < n and own[j + 1] == own[i]: j += 1
                if own[i] >= 0:
                    B = parts[own[i]]; D = A.d(*Q[i:j + 1].T) - B.d(*Q[i:j + 1].T)
                    for k in range(k0, N + 1):
                        R = np.array([(m - k) * h - D for m in range(k0, N + 1)]); state = np.where((abs(R) < .2).any(0), 0, np.where((R < -.2).any(0), 1, 2)); a = 0
                        while a < len(state):
                            c = a
                            while c + 1 < len(state) and state[c + 1] == state[a]: c += 1
                            t0, t1 = (i + a) * le / n, (i + c + 1) * le / n; w = t1 - t0; s = int(state[a]); lamp = mat if k == N else LIT; f = p + e * t0
                            if s == 0 and k == N: out.append(LineString([f, p + e * t1])); g.ends += [tuple(p + e * u) for u in (t0, t1) if .5 < u < le - .5]
                            elif s and w > .3:
                                with leaning(b, A.plane), b.at(f[0], f[1], L[k], rot=rot) as v:
                                    if s == 1: v.box(0, w, 0, .16, -SLAB, 1.0, lamp, skip="D", tint=tint, lod=MID if k == N else FINE, bevel=0); v.collide_box(0, w, 0, .16, -SLAB, 1.1)
                                    else: H = np.maximum((k0 - k) * h - D[[a, c]] - SLAB, .05); v.quad((w, .02, 0), (0, .02, 0), (0, .02, H[0]), (w, .02, H[1]), lamp, tint=tint, lod=FINE); v.collide_quad((w, .02, 0), (0, .02, 0), (0, .02, max(H[0], 1.1)), (w, .02, max(H[1], 1.1)))
                                    if s == 1 and k == N and D[[a, c]].max() > .3: d0, d1 = np.clip(D[[a, c]], 0, h); v.quad((0, 0, -d0), (w, 0, -d1), (w, 0, 1.0), (0, 0, 1.0), mat, tint=tint, lod=COARSE); g.masts += [(*(f + e * u), A.d(*(f + e * u))) for u in ((.5, w - .5) if w > 12 else (.5,))]
                            a = c + 1
                i = j + 1
    return out


def floors(g, ring, poly, L, h, S, ramps, St, mat, tint, k0, parts):
    """Floors and ceilings in cells (their corners carry the shade of the inside), beams, columns and a grid of lamps under every ceiling. From farther away only as much of
    that as one can see from the street, with the first rows of lamps, round a closed core that shines like the walls inside."""
    b = g.b; lo, hi = ring.min(0), ring.max(0); inner = poly.buffer(-.2, join_style=2); wells = [Polygon([s.point(u0), s.point(u1), s.point(u1, -3.0), s.point(u0, -3.0)]) for i, v in St.items() for s in (S[i],) for u0, u1, _ in v]; top, N = L[-1], len(L) - 1; R = climb(g, ring, poly, h, ramps, wells) if len(parts) == 1 and len(L) - k0 > 1 else None; g.masts = getattr(g, "masts", [])
    def start(s, u0, u1):  # storey at which a stair starts, as in stair(); the storeys below it have their floor under it
        m = (u0 + u1) / 2; G = float(s.flat(m).ground([m], .8)[0]); return next((k for k, z in enumerate(L) if z >= G - .6), N)
    first = [start(S[i], u0, u1) for i, v in St.items() for u0, u1, _ in v]; shaft = [shapely.union_all([w for w, k0_ in zip(wells, first) if k0_ <= k]) if any(k0_ <= k for k0_ in first) else Polygon() for k in range(-1, N + 1)]  # shaft[k + 1]: holes in floor k
    wells = shapely.union_all(wells) if wells else Polygon(); change = guards(g, parts, L, h, mat, tint, k0) if len(parts) > 1 else []; change = shapely.union_all([v.buffer(DEEP + .3, cap_style=2, join_style=2) for v in change]) if change else Polygon(); a, c = hi - lo; rim = inner.difference(inner.buffer(-min(DEPTH, min(a, c) / 2 - 1.5), join_style=2)); LW, LD = g.sp["line"].get("lamp") or (1.2, .26) if g.sp.get("line") else (1.2, .26)
    def cells(step, area):
        nx, ny = max(1, int(round((hi[0] - lo[0]) / step))), max(1, int(round((hi[1] - lo[1]) / step))); X, Y = np.linspace(lo[0], hi[0], nx + 1), np.linspace(lo[1], hi[1], ny + 1)
        for i in range(nx):
            for j in range(ny):
                c = box(X[i], Y[j], X[i + 1], Y[j + 1])
                if not area.intersects(c): continue
                for r in pieces(c if area.contains(c) else area.intersection(c), .05): yield M.ccw(np.array(r.exterior.coords)[:-1])
    for f in parts:
        own = inner.intersection(f.poly); q0 = np.array(f.poly.bounds); l0, l1 = q0[:2], q0[2:]; long, U0, U1, V0, V1, one = rows_of(poly, l0, l1); w = V1 - V0; at = (lambda u, v: (u, v)) if long else (lambda u, v: (v, u)); turned = (lambda c: c * 1.0) if long else (lambda c: np.c_[c[:, 1], -c[:, 0]]); sg = 1 if long else -1
        mid = sg * (V0 + V1) / 2; m = max(1, int((w + 1.6) / (2 * DEEP + AISLE))); shift = np.array([-(U0 + U1 - int((U1 - U0 - .8) / STALL) * STALL) / 2, (m % 2) * 8.4 - mid if not one else -sg * (V0 if one > 0 else V1)]); painted = lambda c: turned(c) + shift; plain = lambda c: turned(c) - turned((lo + hi)[None] / 2)
        nu, nv = max(1, int(round((U1 - U0) / 8.8))), max(1, int(round(w / 8.8))); grid = [(at(U0 + (i + .5) * (U1 - U0) / nu, V0 + (j + .5) * w / nv)) for i in range(nu) for j in range(nv)]; grid = [p for p in grid if own.buffer(-.8).contains(Point(*p)) and not wells.contains(Point(*p))]; lx, ly = (LW / 2, LD / 2) if long else (LD / 2, LW / 2)
        seen = own.intersection(rim).difference(wells).simplify(1.2)
        with leaning(b, f.plane):
            for k, z in enumerate(L):
                area = own.difference(shaft[k + 1])
                for r, z0, z1, zl in ramps:
                    if r.intersects(area): e = f.d(r.centroid.x, r.centroid.y); area = area.difference(r) if z0 - e - .3 < z < z1 - e and abs(z - zl + e) > .06 or abs(z - zl + e) <= .06 and z1 - z0 > 2.5 else area
                for q_, zt in g.solid: area = area.difference(q_) if zt > z + f.d(q_.centroid.x, q_.centroid.y) + .3 else area
                if R and k > k0: area = area.difference(R["hole"])
                if k >= k0:  # what one walks on
                    for r in pieces(area, 1): c = [np.array(q.coords)[:-1] for q in (r.exterior, *r.interiors)]; V = np.vstack(c); b.collide(np.c_[V, np.full(len(V), z)], earcut2(c))
                roof = k == N; free = area
                if roof: bare = area.intersection(change.union(R["block"]) if R else change); free = area.difference(bare.buffer(.001)); [b.poly(np.c_[c, np.full(len(c), z)], "concrete_smooth", tint=112, lod=FINE, uv=plain(c)) for c in cells(CELL, bare)]
                for c in cells(CELL, free): b.poly(np.c_[c, np.full(len(c), z)], "deck_stalls" if roof else LIT, tint=120 if roof else 104, lod=FINE, uv=(painted if roof else plain)(c))
                if roof: stalls(g, free, z, l0, l1, f, poly); sheet(b, own.simplify(.2), z, "deck_stalls", 120, FAR, uv=painted)
                with b.middle_only():
                    if k: sheet(b, seen, z - SLAB, LIT, 118, (1,), up=False, uv=plain)
                    if k0 <= k < N: sheet(b, seen, z, LIT, 104, (1,), uv=plain)
                if k <= k0: continue
                for c in cells(CELL, area.union(own.intersection(shaft[k + 1].difference(shaft[k])))): q = c[::-1]; b.poly(np.c_[q, np.full(len(q), z - SLAB)], LIT, tint=118, lod=FINE, uv=plain(q) * (1, -1))  # closed under the foot of a stair
                for i in range(1, nu, 2):  # beams across, between the rows of lamps
                    for r in getattr(v := LineString([at(U0 + i * (U1 - U0) / nu, V0), at(U0 + i * (U1 - U0) / nu, V1)]).intersection(area.buffer(-.1)), "geoms", [v]):
                        if r.geom_type == "LineString" and r.length > 2: (x0, y0), (x1, y1) = np.sort(np.array(r.coords)[[0, -1]], 0); b.box(x0 - .2 * long, x1 + .2 * long, y0 - .2 * (not long), y1 + .2 * (not long), z - SLAB - .48, z - SLAB, LIT, skip="T" if len(parts) > 1 else "T" + ("FB" if long else "LR"), tint=112, lod=FINE, bevel=0)
                for x, y in grid:
                    q = [(x - lx, y - ly), (x - lx, y + ly), (x + lx, y + ly), (x + lx, y - ly)]
                    if not area.contains(Point(x, y)): continue
                    b.quad(*[(*v, z - SLAB - .025) for v in q], "lamp_cool", lod=FINE); s = min(S, key=lambda s: abs((np.array((x, y)) - s.a) @ s.out) + max(0.0, -((np.array((x, y)) - s.a) @ s.dir), (np.array((x, y)) - s.a) @ s.dir - s.L)); o = -float((np.array((x, y)) - s.a) @ s.out)
                    if 0 < o < DEPTH - .5 and float(s.ground([np.clip((np.array((x, y)) - s.a) @ s.dir, 0, s.L)], .8)[0]) + s.d(0) < z + f.d(x, y) - 1.2:  # first row: its side shines toward the street
                        e, r = np.array((x, y)) + s.out * .24, s.dir * .24; b.quad((*(e - r), z - SLAB - .15), (*(e + r), z - SLAB - .15), (*(e + r), z - SLAB - .02), (*(e - r), z - SLAB - .02), "lamp_cool", lod=FINE)
                        with b.middle_only(): b.poly([(*(e - r * 1.5), z - SLAB - .02), (*e, z - SLAB - .26), (*(e + r * 1.5), z - SLAB - .02)], "lamp_cool", lod=(1,))
            for x, y in [at(u, v) for u in np.arange(U0 + 9, U1 - 5, 9.0) for v in np.arange(V0 + 9, V1 - 5, 17.0)] if w > 24 else []:  # columns
                if inner.buffer(-3).contains(Point(x, y)) and not any(r.buffer(.5).contains(Point(x, y)) for r, *_ in ramps) and not (R and R["hole"].buffer(.5).contains(Point(x, y))): b.box(x - .28, x + .28, y - .28, y + .28, L[0], top - SLAB, LIT, skip="TD", lod=FINE); b.collide_box(x - .28, x + .28, y - .28, y + .28, L[k0], top - SLAB)
    posts = []
    for A in parts:  # between the slopes a column every nine metres
        for B in parts:
            e = A.poly.buffer(.02).intersection(B.poly.exterior) if A is not B else None
            for r in getattr(e, "geoms", [e]) if e is not None else ():
                if r.geom_type != "LineString" or r.length < 6: continue
                ends = [q for q in g.ends if r.distance(Point(*q)) < .3]
                for x, y in ends + [r.interpolate(u).coords[0] for u in np.linspace(1.0, r.length - 1.0, max(2, int(round((r.length - 2) / 8.7)) + 1))]:
                    if inner.buffer(-2).contains(Point(x, y)) and all(np.hypot(x - i, y - j) > 5 for i, j in posts) and not any(v.buffer(.6).contains(Point(x, y)) for v, *_ in ramps) and ((x, y) in ends or not change.buffer(-DEEP + .4).contains(Point(x, y))):
                        posts.append((x, y))
                        with leaning(b, min((A, B), key=lambda f: f.d(x, y)).plane): b.box(x - .28, x + .28, y - .28, y + .28, L[0], top - SLAB, LIT, skip="TD", lod=FINE); b.collide_box(x - .28, x + .28, y - .28, y + .28, L[k0], top - SLAB)
    if len(parts) == 1 and not (core := inner.buffer(-8.0)).is_empty:  # the walls between the ramps stop the view through the whole house
        w, d = hi - lo; long = w >= d; c = core.centroid; x0, y0, x1, y1 = core.bounds; v = c.y if long else c.x; v = v if not R or abs(v - R["v"]) > RAMP / 2 + .9 else R["v"] - np.sign(R["v"] - v or 1) * (RAMP / 2 + .29); a = np.array([[x0, v], [x1, v]] if long else [[v, y0], [v, y1]]); t = (a[1] - a[0]) / np.hypot(*(a[1] - a[0])); nn = np.array([-t[1], t[0]]) * .12
        for sg in (-1, 1): e, f = (a[0] + nn * sg, a[1] + nn * sg); r = [(*e, L[0]), (*f, L[0]), (*f, top - .3), (*e, top - .3)]; b.poly(r if sg < 0 else r[::-1], LIT, lod=FINE, tint=110); b.collide(r if sg < 0 else r[::-1], [[0, 1, 2], [0, 2, 3]])
    if R: climbs(g, R, L, k0, mat, 112)
    for depth, only, lod in ((min(DEPTH, min(hi - lo) / 2 - 1.5), b.middle_only, (1,)), (2.2, lambda: far_only(b), FAR)):  # the closed core for the farther stages
        dark = pieces(inner.buffer(-depth, join_style=2), 4)
        for r in [M.ccw(np.array(max(dark, key=lambda q: q.area).simplify(.6).exterior.coords)[:-1])] if dark else []:
            for a, c in zip(r, np.roll(r, -1, 0)):
                for f in parts:
                    v = LineString([a, c]).intersection(f.poly.buffer(.001))
                    for v in getattr(v, "geoms", [v]):
                        if v.geom_type != "LineString" or v.length < .3: continue
                        o, u = np.array(v.coords)[[0, -1]]; o, u = (o, u) if (u - o) @ (c - a) > 0 else (u, o)
                        with only(), leaning(b, f.plane): b.poly([(*o, L[0] - .5), (*u, L[0] - .5), (*u, top - SLAB), (*o, top - SLAB)], LIT, tint=100, lod=lod)


def floor_at(g, x, y, z):
    """Height of the top deck at a point."""
    c = [(p.poly.distance(Point(x, y)), abs(top - z), top + p.d(x, y)) for p, top in g.floor]; return min(c)[2] if c else z


def glasshouse(g, ring, z0, t):
    """A small house on the top deck: a greenhouse with glass gables, or plain with a pitched roof (tops=[dict(ring, z=ridge, eave, mat, roof)])."""
    b = g.b; r = M.square(ring); lo, hi = r.min(0), r.max(0); ez = float(t.get("eave", (z0 + t["z"]) / 2 + .6)); glass = t.get("mat", "glass") == "glass"
    if not glass: w = b.walls(r, z1=ez, z0=z0, mat=t["mat"], name="top"); b.roof(r, z=ez, pitch=float(t.get("pitch", 22)), walls=w, overhang=.25, mat=t.get("roof", "roof_tile")); return
    x = r[1] - r[0]; n = np.hypot(*x); x = x / n; y = np.array([-x[1], x[0]]); d = float((r[2] - r[0]) @ y); m = max(1, int(round(n / 6.2))); w = n / m; f = b.at(r[0][0], r[0][1], z0, rot=float(np.degrees(np.arctan2(x[1], x[0])))); H, R = ez - z0, t["z"] - z0
    with f as p:  # one gable after the other, ridges across
        p.box(0, n, 0, d, 0, .6, "concrete_smooth", skip="TD", lod=MID)
        for i in range(m):
            a, e, c = i * w, (i + 1) * w, (i + .5) * w
            for yy, k in ((0, 1), (d, -1)): q = [(a, yy, .6), (e, yy, .6), (e, yy, H), (c, yy, R), (a, yy, H)]; p.poly(q if k > 0 else q[::-1], "glass_curtain")
            p.quad((a, 0, H), (c, 0, R), (c, d, R), (a, d, H), "glass_curtain") if False else p.poly([(a, d, H), (a, 0, H), (c, 0, R), (c, d, R)], "glass_curtain"); p.poly([(c, d, R), (c, 0, R), (e, 0, H), (e, d, H)], "glass_curtain")
            for u, v, z1, z2 in ((a, c, H, R), (c, e, R, H)): [p.pipe([(u, yy, z1 + .02), (v, yy, z2 + .02)], .05, "aluminium", n=(4, 3, 0)) for yy in np.linspace(0, d, max(2, int(d / 3.2) + 1))]
            p.pipe([(c, 0, R + .02), (c, d, R + .02)], .05, "aluminium", n=(4, 3, 0)); p.pipe([(a, 0, H), (a, d, H)], .06, "aluminium", n=(4, 3, 0))
        for x0, k in ((0, 1), (n, -1)): q = [(x0, d, .6), (x0, 0, .6), (x0, 0, H), (x0, d, H)]; p.poly(q if k > 0 else q[::-1], "glass_curtain")
        for u in np.linspace(0, n, m * 3 + 1): [p.box(u - .03, u + .03, yy - .03, yy + .03, .6, H, "aluminium", skip="TD", lod=MID) for yy in (0, d)]


def door(g, f, zmax, kind, flush=False):
    """A door in a wall of the kit at the height of the ground. flush: nearly in the plane of the wall, because a wall of the deck runs close behind it."""
    u = f.L / 2; z = max(float(g.b.ground(*f.point(u + v, o))) for v in (-1.2, -.6, 0, .6, 1.2) for o in (.4, .9, 1.4)) + .015
    if z + 2.4 > zmax: return
    op = Door(1.0, 2.15, leaves=1, leaf=Leaf("p", (), handle="lever", kick=.0), mat="metal_panel_dark", frame=.05, depth=.1, kind="service") if kind == "service" else Door(1.9, 2.75, leaves=2, leaf=Leaf("g", (), handle="pull", stile=.07), transom=.5, transom_cols=2, mat="aluminium", frame=.055, depth=.03 if flush else .12, use="lobby")
    f.put(op, u, z); g.done_doors.append(dict(f=f, u=u, z=z, d=dict(kind=kind), w=op.w)); g.walks.append(dict(f=f, u=u, out=.1, w=1.8, z=z, main=kind != "service", house=False))
    with f.on(u, z) as p: p.extrude([(-op.w / 2 - .4, -1.5), (op.w / 2 + .4, -1.5), (op.w / 2 + .4, 0), (-op.w / 2 - .4, 0)], -.6, 0, "step_concrete", collide=True, lod=MID)
    g.pads.append(Polygon([f.point(u - op.w / 2 - .5), f.point(u - op.w / 2 - .5, 1.5), f.point(u + op.w / 2 + .5, 1.5), f.point(u + op.w / 2 + .5)])); g.walks[-1]["out"] = 1.55
    if kind != "service":
        with f.on(u, z + op.h + .15, lod=MID) as p: p.canopy(op.w + .9, 1.5, .14, "metal_panel_dark", rods=0)


def tower(g, ring, z, r, mat, tint):
    """Stair and lift tower: concrete with a field of glass on the longest free side, its door where the ground is reached best."""
    b = g.b; ring = tidy(ring); mat, tint = r.get("mat") or mat, r.get("tint", tint)
    if len(ring) < 3 or Polygon(ring).area < 14: return
    foot = np.vstack([np.linspace(a, c, 9) + np.array([d[1], -d[0]]) * o for a, c in zip(ring, np.roll(ring, -1, 0)) for d in [(c - a) / max(np.hypot(*(c - a)), 1e-6)] for o in (0, .6)]); W = b.walls(ring, z1=z - .1, z0=min(float(b.ground(*foot.T).min()) - .5, getattr(g, "pit_z", 1e9)), mat=mat, tint=min(255, tint + 30), name="tower"); decks = shapely.union_all([s.poly for s in g.shells]); free = [f for f in W if f.L > 2.6 and not decks.buffer(.2).contains(Point(*f.point(f.L / 2, 1.0)))]
    if r.get("form") == "hip": b.roof(ring, z=z, pitch=float(np.degrees(np.arctan(r.get("slope") or .36))), walls=W, overhang=.7, mat="roof_tile" if r.get("material") == "roof_tile" else "roof_metal").eaves(W, mat="paint_cream", drop=.13)
    else: b.flat_roof(ring, z - .1, "roof_membrane", parapet=.35, thick=.2, wall_mat=mat, tint=min(255, tint + 30), coping_mat="aluminium")
    if not free: return
    f = max(free, key=lambda f: f.L - 3 * max(0.0, float(b.ground(*f.point(f.L / 2, 1.0))) - g.sp["z0"])); door(g, f, z, "main", flush=decks.boundary.distance(Point(*f.point(f.L / 2, 0))) < .2)
    own = next((q for q in (g.sp.get("line") or {}).get("boxes") or [] if Polygon(ring).buffer(1).contains(Point(*b.local(np.array(q["at"], float))))), None)
    if own and own.get("windows"):  # rows of single windows, one in every storey
        w, h_ = own["windows"]; step = float(own.get("step", 3.4))
        for f in free:
            gr = max(float(b.ground(*f.point(v, .6))) for v in (0, f.L / 2, f.L)); n = max(1, int((f.L - 1.6) / step)) if f.L > 4 else 0
            for v in np.arange(gr + 4.4, z - 1.2 - h_ / 2, 3.05): [f.put(Window(w, h_, Fixed(1, 1), mat="bronze_dark"), f.L / 2 + (i - (n - 1) / 2) * step, v, use="hall") for i in range(n)]
        return
    for f in sorted(free, key=lambda f: -f.L)[:2]:
        gr = max(float(b.ground(*f.point(v, .6))) for v in (0, f.L / 2, f.L)); lo = gr + 3.6
        if z - lo > 3 and f.L > 3: n = max(1, int(round((z - 1.0 - lo) / 1.55))); f.put(Curtain(f.L - 1.2, z - 1.0 - lo, cols=max(2, int(round((f.L - 1.2) / 1.3))), rows=n, mat="aluminium"), f.L / 2, lo)


def lamps(g, big, h):
    """Lamp masts in the middle line of the top deck."""
    b = g.b
    if (g.sp.get("canopies") or []) and any("inset" in c for c in g.sp["canopies"]): return
    C = [Polygon(b.local(np.array(c["ring"], float))) for c in g.sp.get("canopies") or [] if "ring" in c]; done = []
    for ring, top, _ in big:
        p = Polygon(ring).buffer(-3); lo, hi = ring.min(0), ring.max(0); long = hi[0] - lo[0] >= hi[1] - lo[1]; m = (lo + hi) / 2; F = [f for f, z in g.floor if z == top and p.contains(f.poly.representative_point())]
        P = [(x, y, top + d) for x, y, d in g.masts if p.contains(Point(x, y))] if len(F) > 1 else [(*((t, m[1]) if long else (m[0], t)), top) for t in np.arange((lo if long else lo[::-1])[0] + 11, (hi if long else hi[::-1])[0] - 6, 22.0)]
        for x, y, z in P:
            if not p.contains(Point(x, y)) or any(c.buffer(1).contains(Point(x, y)) for c in C) or any(np.hypot(x - i, y - j) < 15 for i, j in done): continue
            done.append((x, y))
            with b.at(x, y, z) as q:
                with b.middle_only(): q.box(-.06, .06, -.06, .06, .8, 6.2, "bronze_dark", skip="TD", lod=(1,), bevel=0); q.box(-1.2, 1.2, -.12, .12, 6.02, 6.14, "bronze_dark", skip="LR", lod=(1,), bevel=0)
                q.box(-.3, .3, -.3, .3, 0, .8, "concrete_smooth", skip="D", lod=MID); q.box(-.06, .06, -.06, .06, .8, 6.2, "bronze_dark", skip="D", lod=MID)
                for sx in (-1, 1): q.box(min(0, sx * .9), max(0, sx * .9), -.03, .03, 6.05, 6.12, "bronze_dark", lod=MID); q.box(sx * .9 - .3, sx * .9 + .3, -.16, .16, 6.0, 6.14, "bronze_dark", lod=MID); q.quad((sx * .9 - .25, -.12, 5.995), (sx * .9 - .25, .12, 5.995), (sx * .9 + .25, .12, 5.995), (sx * .9 + .25, -.12, 5.995), "lamp_glow", lod=FINE)


def canopies(g, big):
    """Solar roofs over the top deck: tables of panels with gaps between them, on steel beams and posts."""
    b = g.b; mat = "solar_array" if "solar_array" in MAT else "solar_panel"
    for c in g.sp.get("canopies") or []:
        for ring, top, _ in big:
            r = M.ccw(b.local(np.array(c["ring"], float))) if "ring" in c else M.ccw(np.array(Polygon(ring).buffer(-float(c["inset"]), join_style=2).exterior.coords)[:-1])
            if not Polygon(ring).buffer(1).contains(Polygon(r).centroid) or c.get("deck") is not None and abs(c["deck"] - top) > 1: continue
            z = float(c.get("z", top + 3.2)); n = len(r); L = np.hypot(*(np.roll(r, -1, 0) - r).T); k = int(np.argmax(L)); a = np.radians(c["dir"] - b.angle) if c.get("dir") is not None else np.arctan2(*(r[(k + 1) % n] - r[k])[::-1]); t = np.array([np.cos(a), np.sin(a)]); q = np.array([-t[1], t[0]]); P = Polygon(r)
            w, gap = float(c.get("strip", 4.3)), float(c.get("gap", .22)); S, T = r @ q, r @ t; m = max(1, int(round((S.max() - S.min() + gap) / (w + gap)))); step = (S.max() - S.min() + gap) / m; t0 = T.min()
            for i in range(m):  # one table after the other
                s0, s1 = S.min() + i * step, S.min() + (i + 1) * step - gap; f = P.intersection(Polygon([t * u + q * v for u, v in ((T.min() - 1, s0), (T.max() + 1, s0), (T.max() + 1, s1), (T.min() - 1, s1))]))
                for v in getattr(f, "geoms", [f]):
                    if v.geom_type != "Polygon" or v.area < 1: continue
                    e = M.ccw(np.array(v.exterior.coords)[:-1]); b.poly(np.c_[e, np.full(len(e), z)], mat, uv=np.c_[e @ t - t0, e @ q - s0], lod=FINE); b.poly(np.c_[e, np.full(len(e), z - .05)][::-1], "metal_panel_dark", lod=FINE)
                    for j in range(len(e)): o, u = e[j], e[(j + 1) % len(e)]; b.poly([(*o, z - .05), (*u, z - .05), (*u, z), (*o, z)], "aluminium", lod=FINE)
            e = np.c_[r, np.full(n, z)]; b.poly(e, mat, lod=COARSE); b.poly((e - [0, 0, .12])[::-1], "metal_panel_dark", lod=(1,)); [b.poly([(*r[i], z - .3), (*r[(i + 1) % n], z - .3), (*r[(i + 1) % n], z), (*r[i], z)], "aluminium", lod=COARSE) for i in range(n)]
            rows = np.linspace(S.min() + 1.6, S.max() - 1.6, max(2, int(round((S.max() - S.min()) / 8.6)) + 1)); cols = np.linspace(T.min() + 2.0, T.max() - 2.0, max(2, int(round((T.max() - T.min()) / 9.0)) + 1))
            def beam(p0, p1, h, w):  # steel under the panels, along or across the tables
                l = P.intersection(LineString([p0, p1]))
                for v in getattr(l, "geoms", [l]):
                    if v.geom_type != "LineString" or v.length < 1: continue
                    o, u = np.array(v.coords[0]), np.array(v.coords[-1]); y = (u - o) / np.hypot(*(u - o)); x = np.array([y[1], -y[0]]) * w / 2; [b.poly([(*(p0 + x * sx), z - .07 - h), (*(p1 + x * sx), z - .07 - h), (*(p1 + x * sx), z - .07), (*(p0 + x * sx), z - .07)], "aluminium", lod=FINE) for sx, p0, p1 in ((1, o, u), (-1, u, o))]; b.poly([(*(o - x), z - .07 - h), (*(u - x), z - .07 - h), (*(u + x), z - .07 - h), (*(o + x), z - .07 - h)], "aluminium", lod=FINE)
            for u in cols: beam(t * u + q * (S.min() - 1), t * u + q * (S.max() + 1), .34, .16)
            for v in np.arange(S.min() + step / 4, S.max(), step / 2): beam(t * (T.min() - 1) + q * v, t * (T.max() + 1) + q * v, .12, .08) if (T.max() - T.min()) * m < 900 else None
            for u in cols:
                for v in rows:
                    x, y = t * u + q * v
                    if P.buffer(-.6).contains(Point(x, y)): p0 = b.campus(np.array([x, y])); fz = floor_at(g, x, y, top); b.cars = [k for k in b.cars if abs(k[2] - fz) > 1.5 or (lambda e, a: abs(e @ np.array([np.cos(a), -np.sin(a)])) > 1.35 or abs(e @ np.array([np.sin(a), np.cos(a)])) > 2.8)(np.array(k[:2]) - p0, np.radians(k[3]))]; b.box(x - .13, x + .13, y - .13, y + .13, fz, z - .3, "aluminium", skip="TD", lod=FINE); edge = u in (cols[0], cols[-1]) or v in (rows[0], rows[-1])
                    if not P.buffer(-.6).contains(Point(x, y)): continue
                    if edge:
                        with b.middle_only(): b.box(x - .13, x + .13, y - .13, y + .13, fz, z, "aluminium", skip="TD", lod=(1,), bevel=0)
                    b.box(x - .32, x + .32, y - .32, y + .32, fz, fz + .75, "concrete_smooth", skip="D", lod=FINE)
