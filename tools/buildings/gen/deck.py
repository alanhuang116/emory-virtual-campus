"""Parking decks: a concrete frame with open levels. Piers flush in the facade, spandrel bands with rails above them, car entrances where the map lets asphalt touch
the outline, with barriers and a height bar, glazed or open stairs at the corners, lamps and solar roofs on the top deck. No windows, one storey every 3.1 m, counted
down from the measured top deck; where the ground lies higher than a floor the bay is closed by a wall.

What a line of the table may say besides the usual: stairs=[dict(at=[x, y], kind='open'|'glass', w=6, back=material)], canopies=[dict(ring=[campus points] | inset=metres, z=height,
dir=degrees of the rows, strip=width of a table of panels, gap=metres between them)], garages=False (never guess an entrance from asphalt), bay=metres between the piers,
decks=[dict(ring=[campus points], z=top)] and towers=[dict(ring=..., z=top)] instead of the measured roofs.

Cars come in wherever a road of the walkway graph (public/assets/world/nav.json) ends at the wall or runs into it, two lanes of 3.5 m; where a footway arrives there is a strip beside the lanes,
or an open stair. One may walk in as far as the barriers, 4 m."""
from __future__ import annotations
import functools, json, os
import numpy as np, shapely
from shapely.geometry import LineString, Point, Polygon, box
import foot, masses as M
from kit import *
from kit.mesh import ROOT
from table import rnd

UP, DOWN, RAIL = .35, .65, 1.08  # the band reaches this far above and below a floor; top of the rails


class Side:
    """One straight side of a deck, usable like a wall of the kit where a walk needs one."""
    def __init__(s, b, a, c): s.b = b; s.a, d = np.asarray(a, float), np.asarray(c, float) - a; s.L = float(np.hypot(*d)); s.dir = d / s.L; s.out = np.array([s.dir[1], -s.dir[0]]); s.rot = float(np.degrees(np.arctan2(s.dir[1], s.dir[0])))
    def point(s, u, out=0.0): return s.a + s.dir * u + s.out * out
    def on(s, u=0.0, z=0.0): q = s.point(u); return s.b.at(q[0], q[1], z, rot=s.rot)
    def ground(s, u, out=.6): p = s.a + s.dir * np.atleast_1d(np.asarray(u, float))[:, None] + s.out * out; return s.b.ground(p[:, 0], p[:, 1])
    @property
    def head(s): v = s.b.R.T @ s.out; return float(np.degrees(np.arctan2(v[0], v[1])) % 360)


@functools.lru_cache(None)
def ways():
    """Roads and footways of the walkway graph as the map has them (cut_paths.mjs shortens some, its "uncut" tells how they were): [(road?, width, a, c, c is a loose end)], campus metres."""
    q = json.load(open(os.path.join(ROOT, "public", "assets", "world", "nav.json"), encoding="utf8")); u = q.get("uncut") or {}; n = u.get("edges", len(q["edges"])); was = {int(i): k for i, k in u.get("kinds", [])}; N = np.array(q["nodes"], float)[:, :2] * (1, -1); E = [(a, c, float(w), q["kinds"][was.get(i, k)]) for i, (a, c, w, k) in enumerate(q["edges"][:n])]
    deg = np.bincount([v for e in E for v in e[:2]], minlength=len(N)); out = []
    for a, c, w, k in E:
        for p, r in ((a, c), (c, a)):
            if deg[r] == 1: out.append((k == "road", w, N[p], N[r], True))
        if deg[a] > 1 and deg[c] > 1: out.append((k == "road", w, N[a], N[c], False))
    return out


def arrivals(g, S, poly):
    """Where the ways of the map meet the walls of a deck: {side: [(u, road?, lanes)]}. A way that stops up to 7 m before the wall is led on in its own direction."""
    out = {i: [] for i in range(len(S))}; near = poly.buffer(8)
    for road, w, a, c, loose in ways():
        a, c = g.b.local(a), g.b.local(c)
        if not LineString([a, c]).intersects(near): continue
        v = (c - a) / max(np.hypot(*(c - a)), 1e-6); hits = []
        if loose and not poly.contains(Point(*c)): c = c + v * 7.0
        elif not loose: a, c = a - v * .7, c + v * .7  # the map often puts a node exactly on the wall
        for i, s in enumerate(S):
            d0, d1 = float((a - s.a) @ s.out), float((c - s.a) @ s.out)
            if d0 * d1 < 0: t = d0 / (d0 - d1); u = float((a + (c - a) * t - s.a) @ s.dir); hits += [(t, i, u)] if 0 < u < s.L and abs(v @ s.out) > .3 else []
        for t, i, u in sorted(hits)[:1 if loose else None]: out[i].append((u, road, 2 if w >= 5 else 1))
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
        p = b.local(np.array(d["at"], float)); k = [i for i, s in enumerate(S) if s.L > 12 and abs((p - s.a) @ s.out) < 9 and -4 < (p - s.a) @ s.dir < s.L + 4 and (d.get("side") is None or abs((s.head - d["side"] + 180) % 360 - 180) < 40)]
        if not k: continue
        i = min(k, key=lambda i: abs((p - S[i].a) @ S[i].out)); w = float(d.get("w") or 6.8); u = float(np.clip((p - S[i].a) @ S[i].dir, w / 2 + .7, S[i].L - w / 2 - .7)); c = next((c for c in G[i] if abs(c[0] - u) < 6), None)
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
    return out, feet


class Body:
    """What the search for walks wants to know about a deck."""
    def __init__(s, ring): s.poly = Polygon(ring)


def deck(g):
    q = g.sp; b = g.b; h = float(q["floor"][-1] if q["floor"][-1] else 3.1); mat = q["wall"][0]["mat"]; tint = q["wall"][0]["tint"]; F = [r for r in q["facts"].get("roofs", []) if len(r["outline"]) > 2]; big, small = [], []; own = (table_line := q.get("line") or {}).get("decks"); tops = shapely.union_all([Polygon(t["ring"]).buffer(1.5) for t in table_line.get("tops") or []])
    F = [r for r in F if Polygon(r["outline"]).buffer(0).intersection(tops).area < .4 * Polygon(r["outline"]).area]
    if isinstance(own, list): big = [(M.ccw(b.local(np.array(r["ring"], float))), float(r["z"]), r) for r in own]; small = [(M.ccw(b.local(np.array(r["ring"], float))), float(r["z"]), r) for r in table_line.get("towers") or []]; F = []
    for r in F: ring = M.square(b.local(whole(r["outline"]))); (big if Polygon(ring).area > 350 else small).append((ring, float(r["z"]), r))
    if not big: big = [(M.square(g.m["ring"]), (q.get("top") or q["z0"] + (q["storeys"] - 1) * h), {})]
    g.shells = [Body(r) for r, _, _ in big]; g.done_doors = []; T = [t for t in small if t[1] > max(z for _, z, _ in big) + 1.4]; low = [t for t in small if t[1] <= max(z for _, z, _ in big) + 1.4]
    ent = 0; g.low = min(lowest(b, ring, top, h) for ring, top, _ in big)
    big = [(clear(g, r), z, k) for r, z, k in big]
    for ring, top, _ in big:
        others = shapely.union_all([Polygon(r) for r, _, _ in big if r is not ring] + [Polygon(r) for r, _, _ in T + low]) if len(big) + len(T) + len(low) > 1 else Polygon()
        ent += one(g, tidy(ring), top, h, mat, tint, others, first=ent == 0)
    for ring, z, r in T: tower(g, ring, z, r, mat, tint)
    for t in (q.get("line") or {}).get("tops") or []: glasshouse(g, M.ccw(b.local(np.array(t["ring"], float))), max((z for r, z, _ in big if Polygon(r).buffer(1).contains(Polygon(b.local(np.array(t["ring"], float))).centroid)), default=big[0][1]), t)
    for ring, z, r in low:
        if Polygon(ring).area > 20: gm = b.ground(ring[:, 0], ring[:, 1]).min(); w = b.walls(ring, z1=z + .25, mat=mat, tint=tint, z0=gm - .5, name="annex"); b.flat_roof(ring, z + .05, "concrete_smooth", parapet=.2, thick=.2, wall_mat=mat, coping_mat=mat); g.shells.append(Body(ring)); [door(g, f, z, "service") for f in sorted(w, key=lambda f: -f.L)[:1] if f.L > 2.5 and z - b.ground(*f.point(f.L / 2, .5)) > 2.5]
    lamps(g, big, h); canopies(g, big); b.note("Parking deck built by rule: levels every %.1f m under the measured top deck, entrances where the asphalt of the map touches it; piers and rails after small pictures of the campus map." % h)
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


def lowest(b, ring, top, h):
    """Level of the lowest floor under a top deck."""
    gm = min(float(Side(b, ring[i], ring[(i + 1) % len(ring)]).ground(np.linspace(0, float(np.hypot(*(ring[(i + 1) % len(ring)] - ring[i]))), 12)).min()) for i in range(len(ring))); z = top; k = 1
    while z - h > gm - 1.2 and k < 9: z -= h; k += 1
    return z


def one(g, ring, top, h, mat, tint, others, first):
    """One deck with its levels."""
    b = g.b; q = g.sp; poly = Polygon(ring); n = len(ring); S = [Side(b, ring[i], ring[(i + 1) % n]) for i in range(n)]; gm = min(float(s.ground(np.linspace(0, s.L, 12)).min()) for s in S); L = [top]
    while L[0] - h > gm - 1.2 and len(L) < 9: L.insert(0, L[0] - h)
    bay = float((q["extra"] or {}).get("bay", 9.0)) if isinstance(q["extra"], dict) else 9.0; doors = []; G, feet = openings(g, S, poly, L); stairs = [t for t in (q.get("stairs") or []) if t.get("at")]; St = {}
    for i in G: G[i] = [c for c in G[i] if not others.buffer(.5).contains(Point(*S[i].point(c.u, .6)))]
    for t in stairs:
        p = b.local(np.array(t["at"], float)); i = min((i for i in range(n) if S[i].L > 9), key=lambda i: abs((p - S[i].a) @ S[i].out) + max(0, -((p - S[i].a) @ S[i].dir), (p - S[i].a) @ S[i].dir - S[i].L)); w = float(t.get("w", 6.0)); u = float(np.clip((p - S[i].a) @ S[i].dir, w / 2 + .3, S[i].L - w / 2 - .3))
        if Point(*p).distance(poly) < 6: St.setdefault(i, []).append((u - w / 2, u + w / 2, t))
    for i, v in feet.items():  # a footway that ends at the wall gets an open stair, unless there is one or a door of a tower beside it
        for u in v:
            w = min(4.8, S[i].L - 1.4); u = float(np.clip(u, w / 2 + .7, S[i].L - w / 2 - .7))
            if w > 3.4 and not any(a - 2.5 < u < e + 2.5 for a, e, _ in St.get(i, [])) and not others.buffer(1.0).contains(Point(*S[i].point(u, .8))) and float(S[i].ground([u], .5)[0]) < top - 2.2: St.setdefault(i, []).append((u - w / 2, u + w / 2, dict(kind="open", w=w, back=mat)))
    for i, v in St.items():  # cars keep the place the map gives them, a stair steps aside
        for j, (a, e, t) in enumerate(v):
            for c in G[i]:
                c0, c1 = c.u - c.w / 2 - .7, c.u + c.w / 2 + .7
                if a < c1 and e > c0: d = c1 - a if (a + e) / 2 >= c.u and e + c1 - a < S[i].L - .3 or a + c0 - e < .3 else c0 - e; a, e = a + d, e + d
            v[j] = (a, e, t)
        St[i] = [t for t in v if t[0] > .2 and t[1] < S[i].L - .2 and not any(t[0] < c.u + c.w / 2 + .6 and t[1] > c.u - c.w / 2 - .6 for c in G[i])]
    ramps = []
    g.pit_z = min([L[0]] + [c.z for v in G.values() for c in v] + ([g.low] if others.buffer(.6).intersects(poly) else [])) - .35
    for i, s in enumerate(S):
        cut = [(c.u - c.w / 2, c.u + c.w / 2, c.z) for c in G[i]]; side(g, s, L, h, bay, mat, tint, cut, St.get(i, []), others, corner(ring, i))
        for c in G[i]: ramps.append(entrance(g, s, c, L, h, mat, tint, sign=first and not doors)); doors.append((s, c.u, c.z))
        for u0, u1, t in St.get(i, []): stair(g, s, u0, u1, t, L, h, mat, tint)
    low = min([L[0]] + [z for *_, z in doors]) if L[0] > gm - .6 else L[1] if len(L) > 1 else L[0]; b.pits.append(dict(ring=np.round(b.campus(np.array(M.ccw(np.array(poly.buffer(-.35, join_style=2).exterior.coords)[:-1]))), 2).tolist(), z=round(float(low) - .3, 2), open=False))
    slabs(g, ring, poly, L, h, S, ramps, St, mat); b.shadow(*prism(M.ccw(np.array(poly.simplify(1.2).exterior.coords)[:-1]), gm - .5, top + UP)); return len(doors)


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


def side(g, s, L, h, bay, mat, tint, cut, stairs, others, post):
    """Piers, bands, rails and the closed part near the ground along one side."""
    b = g.b; n = max(1, int(round(s.L / bay))); us = [s.L * k / n for k in range(n + 1)]; top = L[-1]; c = .3; block = [(u0, u1) for u0, u1, _ in stairs]; gr = lambda u0, u1: s.ground(np.linspace(max(u0, 0), min(u1, s.L), 6), .5); foot0 = lambda u0, u1: min(float(gr(u0, u1).min()) - .5, float(s.ground(np.linspace(max(u0, 0), min(u1, s.L), 8), .05).min()) - .5, g.pit_z - .1)
    hide = lambda u: others.buffer(.3).contains(Point(*s.point(u, .5)))
    P = [u for u in us[1:-1] if all(not (a - .5 < u < e + .5) for a, e, _ in cut)] + [v for a, e, _ in cut for v in (a - .32, e + .32)]
    cells = np.unique(np.round(np.r_[0, s.L, us, [v for a, e, _ in cut for v in (a, e)], [v for a in block for v in a]], 3)); cells = [(a, e) for a, e in zip(cells[:-1], cells[1:]) if e - a > .1 and a > -.01 and e < s.L + .01 and not any(x - .01 <= a and e <= y + .01 for x, y in block)]
    first = {c: next((k for k, z in enumerate(L) if z >= gr(*c).max() - .42), len(L) - 1) for c in cells}  # lowest open level of every bay
    with s.on() as p:
        for u in P:
            if any(a + .4 < u < e - .4 for a, e in block): continue
            p.box(u - c, u + c, -.03, .55, foot0(u - c, u + c), top + UP + .02, mat, skip="D", tint=tint)
        if post: p.box(-.03, .62, -.03, .62, foot0(0, .6), top + UP + .02, mat, skip="D", tint=tint)
        for k, z in enumerate(L):
            holes = [(a, e) for a, e, zd in cut if z - DOWN < zd + 2.35 and z + UP > zd - .1] + block
            for u0, u1 in spans(0, s.L, holes):
                if gr(u0, u1).min() > z + UP: continue
                p.box(u0, u1, .05, .25, z - DOWN, z + UP, mat, skip="LR", tint=tint, bevel=0, lod=FINE); p.quad((u0, .05, z - DOWN), (u1, .05, z - DOWN), (u1, .05, z + UP), (u0, .05, z + UP), mat, tint=tint, lod=COARSE); p.quad((u0, .05, z + UP), (u1, .05, z + UP), (u1, .25, z + UP), (u0, .25, z + UP), mat, tint=tint, lod=(1,))
            for u0, u1 in spans(0, s.L, [(a, e) for a, e, zd in cut if zd - .5 < z + UP and z < zd + 2.4] + block + [c for c, f in first.items() if f > k]):  # rails with a post between the piers
                if u1 - u0 < .8 or gr(u0, u1).min() > z + .4: continue
                for v in (.55, .8, RAIL): p.box(u0, u1, .1, .145, z + v - .045, z + v, "aluminium", skip="LRBD" if v < 1 else "LRB", lod=FINE)
                p.quad((u0, .1, z + RAIL - .05), (u1, .1, z + RAIL - .05), (u1, .1, z + RAIL), (u0, .1, z + RAIL), "aluminium", lod=(1,)); p.quad((u0, .1, z + .62), (u1, .1, z + .62), (u1, .1, z + .67), (u0, .1, z + .67), "aluminium", lod=(1,))
                m = max(1, int(round((u1 - u0) / bay))) * 3
                for x in np.linspace(u0, u1, m + 1)[1:-1]: p.quad((x - .03, .146, z + UP), (x + .03, .146, z + UP), (x + .03, .146, z + RAIL - .045), (x - .03, .146, z + RAIL - .045), "aluminium", lod=FINE)
        for a, e, zd in cut:  # a beam 2.7 m above the lanes where the next band is much higher
            hi = next((z for z in L if z - DOWN >= zd + 2.35), None)
            if hi is not None and hi - DOWN > zd + 3.1: p.box(a, e, .05, .25, zd + 2.7, min(zd + 3.2, hi - DOWN + .02), mat, skip="LR", tint=tint)
        # closed wall where the ground hides the floors
        for (u0, u1), k0 in first.items():
            G = gr(u0, u1); gate = next((zd for a, e, zd in cut if a - .01 <= u0 and u1 <= e + .01), None); z1 = L[k0] - DOWN + .02 if gate is None else gate - .02
            zf = foot0(u0, u1)
            if z1 > zf + .05: p.quad((u0, .1, zf), (u1, .1, zf), (u1, .1, z1), (u0, .1, z1), mat, tint=tint); p.collide_box(u0, u1, .1, .3, zf, z1)
            if gate is None:
                z = L[k0]; p.collide_box(u0, u1, .05, .25, z - DOWN, z + RAIL)


IN = 4.0  # metres behind the wall: barriers, and as far as one can walk


def entrance(g, s, c, L, h, mat, tint, sign):
    """Opening for cars: lanes, an island with ticket posts, barriers, height bar, arrows, a strip for people where a footway arrives, and inside a ramp to the nearest level."""
    b = g.b; u, w, z = c.u, c.w, c.z; k = int(np.argmin([abs(v - z) for v in L])); zl = L[k]; run = float(np.clip(abs(zl - z) / .09, 0, 17)) if abs(zl - z) > .04 else 0.0; a = w / 2; g.done_doors.append(dict(f=s, u=u, z=z, d=dict(kind="garage"), w=w)); l0, l1 = c.lane[0] - u, c.lane[1] - u; lm = (l0 + l1) / 2; two = l1 - l0 > 5.4
    with s.on(u, z) as p:
        if run: p.quad((-a, .05, 0), (a, .05, 0), (a, .05 + run, zl - z), (-a, .05 + run, zl - z), "concrete_smooth", tint=100)
        zi = (zl - z) * min(1.0, IN / run) if run else zl - z; p.collide_quad((-a, .0, 0), (a, .0, 0), (a, .05 + IN + .3, zi), (-a, .05 + IN + .3, zi)); p.collide_box(-a, a, IN + .1, IN + .3, min(0, zi) - .5, max(0, zi) + 2.6)
        for sx in (-1, 1): p.collide_box(*sorted((sx * a, sx * (a + .25))), .05, IN + .3, min(0, zi) - .5, max(0, zi) + 2.6)
        for sx in (-1, 1):
            if run: q = [(sx * a, .05, g.pit_z - z), (sx * a, .05 + run, g.pit_z - z), (sx * a, .05 + run, max(0, zl - z) + .2), (sx * a, .05, max(0, zl - z) + .2)]; p.poly(q if sx < 0 else q[::-1], mat, tint=tint, lod=MID)
        o1 = reach(s, c.on); O = np.linspace(o1, .0, 4); X = np.linspace(-a - .25, a + .25, 4); G = [s.ground(u + X, max(o, .3)) - z for o in O]; end = np.maximum(G[0], float(np.median(s.ground(c.on, o1))) - z - .05 * np.maximum(0, abs(X - lm) - (l1 - l0) / 2 + .6)) + .012  # beside the lanes the apron does not follow a slope down
        Q = [np.c_[X, np.full(4, -o if o else .06), np.maximum(end * o / o1, np.where(v < end * o / o1 + .15, v + .012, -9)) if o else np.zeros(4)] for o, v in zip(O, G)]; p.grid(np.stack(Q, 1), "step_concrete", lod=MID)
        for q, r in zip(Q[:-1], Q[1:]): [p.collide_quad(q[i], q[i + 1], r[i + 1], r[i]) for i in range(3)]
        for k, i in ((0, 0), (1, 3)):  # its free sides are little walls, with an upstand where one could fall
            e = np.array([v[i] for v in Q]); gz = np.array([v[i] for v in G]); gz[-1] = min(0, gz[-1]); drop = float((e[:, 2] - gz).max())
            if drop < .15: continue
            x0, x1 = sorted((e[0, 0], e[0, 0] - np.sign(e[0, 0]) * .2)); up = .75 if drop > .5 else .1; H = e[:, 2] + up
            for m in range(len(Q) - 1):
                (ya, yb), (ha, hb_), lo = (e[m, 1], e[m + 1, 1]), (H[m], H[m + 1]), float(gz.min()) - .4
                for x, flip in ((x0, False), (x1, True)): q = [(x, yb, lo), (x, ya, lo), (x, ya, ha), (x, yb, hb_)]; p.poly(q[::-1] if flip else q, "concrete_cast", lod=MID)
                p.poly([(x0, ya, ha), (x1, ya, ha), (x1, yb, hb_), (x0, yb, hb_)], "concrete_cast", lod=MID)
            p.poly([(x0, e[0, 1], lo), (x1, e[0, 1], lo), (x1, e[0, 1], H[0]), (x0, e[0, 1], H[0])], "concrete_cast", lod=MID)
            if up > .5: p.collide_box(x0, x1, -o1, .06, lo, float(H.max()))
        E_ = Q[0]; dz = E_[:, 2] - G[0]
        if dz.max() > .1: p.grid(np.stack([np.c_[X, np.full(4, -o1), np.minimum(G[0], E_[:, 2]) - .3], E_], 1), "step_concrete", lod=MID)
        f = lambda y: (zl - z) * float(np.clip((y - .05) / run, 0, 1)) if run else zl - z; y0, y1 = IN - 1.5, IN + 1.6; zi = max(f(y0), f(y1)) + .15; m0 = lm if two else l0 + .45
        p.box(m0 - .45, m0 + .45, y0, y1, min(f(y0), f(y1)) - .1, zi, "concrete_smooth", skip="D", lod=MID)
        for sx, y in ((-1, IN - .8), (1, IN + .8))[:2 if two else 1]: x = m0 + sx * .2; p.box(x - .17, x + .17, y - .15, y + .15, zi, zi + 1.25, "metal_panel_dark", skip="D", lod=MID); p.quad((x - .1, y - .153, zi + .95), (x + .1, y - .153, zi + .95), (x + .1, y - .153, zi + 1.12), (x - .1, y - .153, zi + 1.12), "glass_dark", lod=FINE)
        p.box(m0 - .25, m0 + .01, IN - .13, IN + .13, zi, zi + 1.0, "paint_white", skip="D", lod=MID)
        for sx in (-1, 1) if two else (1,):
            x0, x1 = sorted((m0 + sx * .15, (l1 if sx > 0 else l0) - sx * .25)); up = sx > 0 and two and g.rnd("arm", round(u)) < .5
            if up: p.pipe([(m0 + .15, IN, zi + .9), (m0 + .65, IN, zi + 2.1)], .035, "paint_white", n=(6, 4, 0))
            else: p.box(x0, x1, IN - .03, IN + .03, zi + .82, zi + .92, "paint_white", lod=MID); [p.box(x - .16, x + .16, IN - .034, IN + .034, zi + .818, zi + .922, "brick_red", lod=FINE) for x in np.arange(x0 + .4, x1 - .1, .75)]
            x = (x0 + x1) / 2; q = np.array([(-.07, 0), (.07, 0), (.07, 1.0), (.3, 1.0), (0, 1.7), (-.3, 1.0), (-.07, 1.0)]) * (1, sx) + (x, .55 if sx > 0 else 2.25); q = q if sx > 0 else q[::-1]; p.poly([(*v, f(v[1]) + .012) for v in q], "marking_white" if "marking_white" in MAT else "paint_white", lod=FINE)  # arrow: in on the right, out on the left
        if c.foot:  # people walk beside the cars, posts between
            e = l1 if c.foot[0] - u > lm else l0; p.poly([(*v, f(v[1]) + .012) for v in ((e - .06, .3), (e + .06, .3), (e + .06, IN + .1), (e - .06, IN + .1))], "marking_white" if "marking_white" in MAT else "paint_white", lod=FINE)
            for y in (.5, 1.7, 2.9): p.at(e, y, f(y)).__enter__().bollard(1.0, .08, "paint_white")
        up = next((v for v in L if v - DOWN > z + 1.9), None); hb = 2.45 if up is None else float(np.clip(up - DOWN - z - .16, 2.1, 2.45))  # the bar hangs below the band, so it never crosses the name on it
        p.pipe([(l0 + .15, -.12, hb), (l1 - .15, -.12, hb)], .06, "paint_white", n=(8, 5, 0)); [p.box(x - .008, x + .008, -.128, -.112, hb, hb + .4, "bronze_dark", skip="TD", lod=FINE) for x in (l0 + .5, l1 - .5)]
        for x in np.arange(l0 + .45, l1 - .3, .9): p.box(x - .2, x + .2, -.185, -.055, hb - .062, hb + .062, "brick_red", skip="LRB", lod=FINE)
        for sx in (-1, 1): p.at(sx * (a + .75), -.55, float(b.ground(*s.point(u + sx * (a + .75), .55))) - z).__enter__().bollard(1.0, .08, "paint_white")
        if sign and up is not None and g.sp["name"]:
            t = g.sp["name"].upper(); W = min(len(t) * .27, w - .5); p.letters(t, min(.34, W / len(t) / .74), "sign_dark", z=up - z - DOWN + .33, y=.045, font="DejaVu Sans", weight="bold", width=W)
    g.walks.append(dict(f=s, u=u + lm, out=1.8, w=min(w - .2, 3.4), z=z, main=True, house=False)); return Polygon([s.point(u - a), s.point(u + a), s.point(u + a, -run - .2), s.point(u - a, -run - .2)]), min(z, zl), max(z, zl) + 2.4, zl


def stair(g, s, u0, u1, t, L, h, mat, tint):
    """Stair in a bay of the facade: two flights to every storey, a coloured or plain back wall, a cage with a light roof on the top deck."""
    b = g.b; w = u1 - u0; m = (u0 + u1) / 2; back = t.get("back", "stucco_tan"); glass = t.get("kind") == "glass"; G = float(s.ground([m], .8)[0]); k0 = next(k for k, z in enumerate(L) if z >= G - .6); X = np.linspace(m - min(w / 2, 1.4), m + min(w / 2, 1.4), 5); G = max(float(s.ground(X, o).max()) for o in (.3, .7, 1.1, 1.5)); z0 = L[k0] if 0 <= L[k0] - G < .16 else G + .015; D = 3.0; top = L[-1]
    with s.on(m, 0) as p:
        a = w / 2; [p.box(x - .3, x + .3, -.03, .57, float(s.ground([m + x], .5)[0]) - .5, top + UP, mat, skip="D", tint=tint) for x in (-a, a)]; p.quad((-a, D, z0 - .5), (a, D, z0 - .5), (a, D, top + 1.1), (-a, D, top + 1.1), back)
        for sx in (-1, 1): r = [(sx * (a - .3), .2, z0 - .5), (sx * (a - .3), D, z0 - .5), (sx * (a - .3), D, top + .3), (sx * (a - .3), .2, top + .3)]; p.poly(r if sx < 0 else r[::-1], back)
        p.poly([(-a, 0, z0), (a, 0, z0), (a, D, z0), (-a, D, z0)], "step_concrete"); p.collide_quad((-a, 0, z0), (a, 0, z0), (a, D, z0), (-a, D, z0)); p.box(-a, a, .1, .3, G - .5, z0, mat, skip="TB", tint=tint); p.collide_box(-a, a, D, D + .2, z0 - .5, z0 + 3); [p.collide_box(*sorted((sx * a, sx * (a - .3))), 0, D, z0 - .5, z0 + 3) for sx in (-1, 1)]
        Z = [z0] + [z for z in L if z > z0 + 1.2]
        for lo, hi in zip(Z[:-1], Z[1:]):
            mid = (lo + hi) / 2; x = a - 1.35; p.box(-x - 1.0, -x, .35, D, mid - .16, mid, "step_concrete", lod=MID); p.box(x, x + 1.0, .35, D, hi - .18, hi, "step_concrete", lod=MID)
            for (xa, za), (xb, zb), y in (((x, lo), (-x, mid), .4), ((-x, mid), (x, hi), 1.7)):
                P = [(xa, y, za), (xb, y, zb), (xb, y + 1.15, zb), (xa, y + 1.15, za)]; d = np.array([0, 0, .2]); up = np.array(P if xb > xa else P[::-1]); p.poly(up, "step_concrete", lod=MID); p.poly((up - d)[::-1], mat, tint=tint, lod=MID); f = [np.array((xa, y, za)) - d, np.array((xb, y, zb)) - d, np.array((xb, y, zb)), np.array((xa, y, za))]; p.poly(f if xb > xa else f[::-1], mat, tint=tint, lod=MID)
                for v in (.5, .95): p.pipe([(xa, y + .04, za + v), (xb, y + .04, zb + v)], .022, back if v < .6 else "aluminium", n=(5, 0, 0))
            p.box(-a + .3, a - .3, .05, .25, hi - .45, hi + .25, mat, skip="LR", tint=tint)
            if glass: p.frame(-a + .3, a - .3, lo + .25, hi - .45, .06, .08, .14, "aluminium", lod=MID); p.quad((-a + .3, .11, lo + .25), (a - .3, .11, lo + .25), (a - .3, .11, hi - .45), (-a + .3, .11, hi - .45), "glass_curtain"); [p.box(x - .03, x + .03, .07, .13, lo + .25, hi - .45, "aluminium", skip="TDB", lod=MID) for x in np.linspace(-a + .3, a - .3, 4)[1:-1]]
            elif lo > z0 + .1: [p.box(-a + .3, a - .3, .1, .145, lo + v - .045, lo + v, "aluminium", skip="LR", lod=FINE) for v in (.45, .7, 1.0)]
        rh = top + 2.75; p.box(-a - .35, a + .35, -.35, D + .5, rh, rh + .2, "metal_panel_dark", bevel=0)
        for x in (-a + .1, a - .1):
            for y in (.1, D): p.box(x - .06, x + .06, y - .06, y + .06, top + UP if y < 1 else top, rh, "bronze_dark", skip="TD", lod=MID)
        for y in (.1, D): [p.box(-a + .1, a - .1, y - .02, y + .02, top + v - .04, top + v, "bronze_dark", skip="LR", lod=FINE) for v in (.75, 1.1, 1.6)]
        with p.at(0, 0, z0) as e: e.extrude([(-a + .3, -1.5), (a - .3, -1.5), (a - .3, 0), (-a + .3, 0)], -.7, 0, "step_concrete", collide=True)
        p.quad((-.6, .8, z0 + 2.35), (-.6, 1.0, z0 + 2.35), (.6, 1.0, z0 + 2.35), (.6, .8, z0 + 2.35), "lamp_glow", lod=MID); p.mark("light", 0, .9, z0 + 2.3, light="ceiling"); p.mark("door", 0, 0, z0, w=1.8)
    g.done_doors.append(dict(f=s, u=m, z=z0, d=dict(kind="side"), w=1.8)); g.walks.append(dict(f=s, u=m, out=1.4, w=2.0, z=z0, main=True, house=False))


STALL, DEEP, AISLE = 2.6, 5.2, 6.4  # metres: a place for one car, and the lane between two rows


def stalls(g, area, z, lo, hi):
    """Parking on the top deck: rows along the long side with painted lines, wheel stops and arrows, and places where the game may put cars (meta.cars)."""
    b = g.b; w, d = hi - lo; long = w >= d; U0, U1, V0, V1 = (lo[0], hi[0], lo[1], hi[1]) if long else (lo[1], hi[1], lo[0], hi[0]); at = (lambda u, v: (u, v)) if long else (lambda u, v: (v, u)); wide = V1 - V0; m = max(1, int((wide + 1.6) / (2 * DEEP + AISLE))); mod = wide / m; one = wide < 2 * DEEP + 4.6
    ok = area.buffer(-.3); rows = []; rng = np.random.default_rng(abs(hash(round(float(U0 + V0 * 3 + z), 2))) % 2 ** 32); posts = shapely.union_all([Point(*p).buffer(.45) for p in getattr(g, "posts", [])]) if getattr(g, "posts", None) else Polygon()
    for i in range(m):
        rows.append((V0 + i * mod, 1, i == 0))
        if not one: rows.append((V0 + (i + 1) * mod, -1, i == m - 1))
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
            t = b.campus(np.array(at(c, v + s * 2.95), float)); e = b.R.T @ np.array(at(0, -s if rng.random() < .75 else s), float); b.cars.append([*np.round(t, 2).tolist(), round(float(z), 2), round(float(np.degrees(np.arctan2(*e)) % 360), 1)])
    for i in range(m):  # arrows: down one lane, up the next
        v = V0 + (i + .5) * mod if not one else V0 + DEEP + (wide - DEEP) / 2; k = 1 if i % 2 == 0 else -1
        for u in np.arange(U0 + 14, U1 - 10, 24.0):
            q = [at(u + k * x, v + y) for x, y in ((-1.2, -.08), (.2, -.08), (.2, -.32), (1.2, 0), (.2, .32), (.2, .08), (-1.2, .08))]; q = M.ccw(np.array(q, float))
            if ok.contains(Polygon(q)): b.poly(np.c_[q, np.full(len(q), z + .012)], "paint_white", tint=112, lod=FINE)


def slabs(g, ring, poly, L, h, S, ramps, St, mat):
    """Floors and ceilings in cells (their corners carry the shade of the inside), columns, ceiling lights, a dark core instead of all that from afar."""
    b = g.b; lo, hi = ring.min(0), ring.max(0); inner = poly.buffer(-.2); wells = [Polygon([s.point(u0), s.point(u1), s.point(u1, -3.0), s.point(u0, -3.0)]) for i, v in St.items() for s in (S[i],) for u0, u1, _ in v]; top = L[-1]
    def cells(step, area):
        nx, ny = max(1, int(round((hi[0] - lo[0]) / step))), max(1, int(round((hi[1] - lo[1]) / step))); X, Y = np.linspace(lo[0], hi[0], nx + 1), np.linspace(lo[1], hi[1], ny + 1)
        for i in range(nx):
            for j in range(ny):
                c = box(X[i], Y[j], X[i + 1], Y[j + 1]); q = c if area.contains(c) else area.intersection(c)
                for r in getattr(q, "geoms", [q]):
                    if r.geom_type == "Polygon" and r.area > .05: yield M.ccw(np.array(r.exterior.coords)[:-1])
    ground = lambda k: L[k] > min(float(s.ground(np.linspace(0, s.L, 8)).min()) for s in S) - 1.3
    for k, z in enumerate(L):
        cut = [r for r, z0, z1, zl in ramps if z0 - .3 < z < z1 and abs(z - zl) > .02 or abs(z - zl) <= .02 and z1 - z0 > 2.5]; area = inner.difference(shapely.union_all(wells + cut)) if wells or cut else inner
        roof = k == len(L) - 1; fl = "deck_stalls" if roof and "deck_stalls" in MAT else "concrete_smooth"; uv = (lambda c: c * 1.0 if hi[0] - lo[0] >= hi[1] - lo[1] else np.c_[c[:, 1], -c[:, 0]])  # rows of cars along the long side, the outer ones at the wall
        wide = min(hi - lo); mid = (lo + hi) / 2; o = uv(mid[None])[0]; off = np.array([0, (int(round(wide / 16.8)) % 2) * 8.4 - o[1]]); kw = lambda c: dict(uv=uv(c) + (off if fl == "deck_stalls" else -uv(mid[None])))
        for c in cells(9.3, area):
            p = np.c_[c, np.full(len(c), z)]; b.poly(p, fl, tint=120 if roof else 104, lod=FINE, **kw(c))
            if k: q = c[::-1]; b.poly(np.c_[q, np.full(len(q), z - .28)], "concrete_smooth", tint=118, lod=FINE, uv=(uv(q) - uv(mid[None])) * (1, -1))
        if roof: stalls(g, area, z, lo, hi)
        for c in cells(18.0, area) if roof else (): b.poly(np.c_[c, np.full(len(c), z)], fl, tint=120, lod=(1,), **kw(c))
        if roof: r = np.array(M.ccw(np.array(inner.exterior.coords)[:-1])); b.poly(np.c_[r, np.full(len(r), z)], fl, tint=120, lod=FAR, **kw(r))
        for x, y in [(x, y) for x in np.arange(lo[0] + 4.5, hi[0] - 2, 9.0) for y in np.arange(lo[1] + 4.5, hi[1] - 2, 9.0)] if 0 < k else ():
            if inner.contains(Point(x, y)): b.quad((x - .6, y - .07, z - .3), (x - .6, y + .07, z - .3), (x + .6, y + .07, z - .3), (x + .6, y - .07, z - .3), "lamp_glow", lod=FINE)
    w, d = hi - lo; long = w >= d; core = inner.buffer(-8.0)
    for x in np.arange(lo[0] + 9, hi[0] - 5, 9.0 if long else 17.0):  # columns inside
        for y in np.arange(lo[1] + 9, hi[1] - 5, 17.0 if long else 9.0):
            if inner.buffer(-3).contains(Point(x, y)) and not any(r.buffer(.5).contains(Point(x, y)) for r, *_ in ramps): b.box(x - .28, x + .28, y - .28, y + .28, L[0], top - .28, mat, skip="TD", lod=FINE)
    if not core.is_empty:  # the walls between the ramps stop the view through the whole house
        c = core.centroid; x0, y0, x1, y1 = core.bounds; a = np.array([[x0, c.y], [x1, c.y]] if long else [[c.x, y0], [c.x, y1]]); t = (a[1] - a[0]) / np.hypot(*(a[1] - a[0])); nn = np.array([-t[1], t[0]]) * .12
        for sg in (-1, 1): e, f = (a[0] + nn * sg, a[1] + nn * sg); r = [(*e, L[0]), (*f, L[0]), (*f, top - .3), (*e, top - .3)]; b.poly(r if sg < 0 else r[::-1], mat, lod=FINE, tint=110)
    dark = inner.buffer(-2.2)
    if not dark.is_empty:
        r = M.ccw(np.array((max(dark.geoms, key=lambda q: q.area) if hasattr(dark, "geoms") else dark).exterior.simplify(.6).coords)[:-1])
        for i in range(len(r)): a, c = r[i], r[(i + 1) % len(r)]; b.poly([(*a, L[0] - .5), (*c, L[0] - .5), (*c, top - .3), (*a, top - .3)], "shadow_void", lod=COARSE)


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


def door(g, f, zmax, kind):
    """A door in a wall of the kit at the height of the ground."""
    u = f.L / 2; z = max(float(g.b.ground(*f.point(u + v, o))) for v in (-1.2, -.6, 0, .6, 1.2) for o in (.4, .9, 1.4)) + .015
    if z + 2.4 > zmax: return
    op = Door(1.0, 2.15, leaves=1, leaf=Leaf("p", (), handle="lever", kick=.0), mat="metal_panel_dark", frame=.05, depth=.1, kind="service") if kind == "service" else Door(1.9, 2.75, leaves=2, leaf=Leaf("g", (), handle="pull", stile=.07), transom=.5, transom_cols=2, mat="aluminium", frame=.055, depth=.12, use="lobby")
    f.put(op, u, z); g.done_doors.append(dict(f=f, u=u, z=z, d=dict(kind=kind), w=op.w)); g.walks.append(dict(f=f, u=u, out=.1, w=1.8, z=z, main=kind != "service", house=False))
    with f.on(u, z) as p: p.extrude([(-op.w / 2 - .4, -1.5), (op.w / 2 + .4, -1.5), (op.w / 2 + .4, 0), (-op.w / 2 - .4, 0)], -.6, 0, "step_concrete", collide=True)
    g.pads.append(Polygon([f.point(u - op.w / 2 - .5), f.point(u - op.w / 2 - .5, 1.5), f.point(u + op.w / 2 + .5, 1.5), f.point(u + op.w / 2 + .5)])); g.walks[-1]["out"] = 1.55
    if kind != "service":
        with f.on(u, z + op.h + .15) as p: p.canopy(op.w + .9, 1.5, .14, "metal_panel_dark", rods=0)


def tower(g, ring, z, r, mat, tint):
    """Stair and lift tower: concrete with a field of glass on the longest free side, its door where the ground is reached best."""
    b = g.b; ring = tidy(ring)
    if len(ring) < 3 or Polygon(ring).area < 14: return
    foot = np.vstack([np.linspace(a, c, 9) + np.array([d[1], -d[0]]) * o for a, c in zip(ring, np.roll(ring, -1, 0)) for d in [(c - a) / max(np.hypot(*(c - a)), 1e-6)] for o in (0, .6)]); W = b.walls(ring, z1=z - .1, z0=min(float(b.ground(*foot.T).min()) - .5, getattr(g, "pit_z", 1e9)), mat=mat, tint=min(255, tint + 30), name="tower"); decks = shapely.union_all([s.poly for s in g.shells]); free = [f for f in W if f.L > 2.6 and not decks.buffer(.2).contains(Point(*f.point(f.L / 2, 1.0)))]
    if r.get("form") == "hip": b.roof(ring, z=z, pitch=float(np.degrees(np.arctan(r.get("slope") or .36))), walls=W, overhang=.7, mat="roof_tile" if r.get("material") == "roof_tile" else "roof_metal").eaves(W, mat="paint_cream", drop=.13)
    else: b.flat_roof(ring, z - .1, "roof_membrane", parapet=.35, thick=.2, wall_mat=mat, tint=min(255, tint + 30), coping_mat="aluminium")
    if not free: return
    f = max(free, key=lambda f: f.L - 3 * max(0.0, float(b.ground(*f.point(f.L / 2, 1.0))) - g.sp["z0"])); door(g, f, z, "main")
    for f in sorted(free, key=lambda f: -f.L)[:2]:
        gr = max(float(b.ground(*f.point(v, .6))) for v in (0, f.L / 2, f.L)); lo = gr + 3.6
        if z - lo > 3 and f.L > 3: n = max(1, int(round((z - 1.0 - lo) / 1.55))); f.put(Curtain(f.L - 1.2, z - 1.0 - lo, cols=max(2, int(round((f.L - 1.2) / 1.3))), rows=n, mat="aluminium"), f.L / 2, lo)


def lamps(g, big, h):
    """Lamp masts in the middle line of the top deck."""
    b = g.b
    if (g.sp.get("canopies") or []) and any("inset" in c for c in g.sp["canopies"]): return
    C = [Polygon(b.local(np.array(c["ring"], float))) for c in g.sp.get("canopies") or [] if "ring" in c]
    for ring, top, _ in big:
        p = Polygon(ring).buffer(-3); lo, hi = ring.min(0), ring.max(0); long = hi[0] - lo[0] >= hi[1] - lo[1]; m = (lo + hi) / 2
        for t in np.arange((lo if long else lo[::-1])[0] + 11, (hi if long else hi[::-1])[0] - 6, 22.0):
            x, y = (t, m[1]) if long else (m[0], t)
            if not p.contains(Point(x, y)) or any(c.buffer(1).contains(Point(x, y)) for c in C): continue
            with b.at(x, y, top) as q:
                q.box(-.3, .3, -.3, .3, 0, .8, "concrete_smooth", skip="D", lod=MID); q.box(-.06, .06, -.06, .06, .8, 6.2, "bronze_dark", skip="D")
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
                    if P.buffer(-.6).contains(Point(x, y)): p0 = b.campus(np.array([x, y])); b.cars = [k for k in b.cars if abs(k[2] - top) > .5 or (lambda e, a: abs(e @ np.array([np.cos(a), -np.sin(a)])) > 1.35 or abs(e @ np.array([np.sin(a), np.cos(a)])) > 2.8)(np.array(k[:2]) - p0, np.radians(k[3]))]; b.box(x - .13, x + .13, y - .13, y + .13, top, z - .3, "aluminium", skip="TD", lod=MID); b.box(x - .32, x + .32, y - .32, y + .32, top, top + .75, "concrete_smooth", skip="D", lod=FINE)
