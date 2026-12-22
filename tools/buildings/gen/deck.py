"""Parking decks: a concrete frame with open levels. Piers flush in the facade, spandrel bands with rails above them, car entrances where the map lets asphalt touch
the outline, with barriers and a height bar, glazed or open stairs at the corners, lamps and solar roofs on the top deck. No windows, one storey every 3.1 m, counted
down from the measured top deck; where the ground lies higher than a floor the bay is closed by a wall.

What a line of the table may say besides the usual: stairs=[dict(at=[x, y], kind='open'|'glass', w=6, back=material)], canopies=[dict(ring=[campus points] | inset=metres, z=height)],
garages=False (use only the doors of the table), bay=metres between the piers."""
from __future__ import annotations
import numpy as np, shapely
from shapely.geometry import Point, Polygon, box
import foot, masses as M
from kit import *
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


class Body:
    """What the search for walks wants to know about a deck."""
    def __init__(s, ring): s.poly = Polygon(ring)


def deck(g):
    q = g.sp; b = g.b; h = float(q["floor"][-1] if q["floor"][-1] else 3.1); mat = q["wall"][0]["mat"]; tint = q["wall"][0]["tint"]; F = [r for r in q["facts"].get("roofs", []) if len(r["outline"]) > 2]; big, small = [], []
    for r in F: ring = M.square(b.local(np.array(r["outline"], float))); (big if Polygon(ring).area > 350 else small).append((ring, float(r["z"]), r))
    if not big: big = [(M.square(g.m["ring"]), (q.get("top") or q["z0"] + (q["storeys"] - 1) * h), {})]
    g.shells = [Body(r) for r, _, _ in big]; g.done_doors = []; T = [t for t in small if t[1] > max(z for _, z, _ in big) + 1.4]; low = [t for t in small if t[1] <= max(z for _, z, _ in big) + 1.4]
    ent = 0
    for ring, top, _ in big:
        others = shapely.union_all([Polygon(r) for r, _, _ in big if r is not ring] + [Polygon(r) for r, _, _ in T + low]) if len(big) + len(T) + len(low) > 1 else Polygon()
        ent += one(g, tidy(ring), top, h, mat, tint, others, first=ent == 0)
    for ring, z, r in T: tower(g, ring, z, r, mat, tint)
    for ring, z, r in low:
        if Polygon(ring).area > 20: gm = b.ground(ring[:, 0], ring[:, 1]).min(); w = b.walls(ring, z1=z + .25, mat=mat, tint=tint, z0=gm - .5, name="annex"); b.flat_roof(ring, z + .05, "concrete_smooth", parapet=.2, thick=.2, wall_mat=mat, coping_mat=mat); g.shells.append(Body(ring)); [door(g, f, z, "service") for f in sorted(w, key=lambda f: -f.L)[:1] if f.L > 2.5 and z - b.ground(*f.point(f.L / 2, .5)) > 2.5]
    lamps(g, big, h); canopies(g, big); b.note("Parking deck built by rule: levels every %.1f m under the measured top deck, entrances where the asphalt of the map touches it; piers and rails after small pictures of the campus map." % h)
    from site_walk import walks; walks(g); g.notes(); return b


def tidy(r): return M.tidy(r, .8)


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


def one(g, ring, top, h, mat, tint, others, first):
    """One deck with its levels."""
    b = g.b; q = g.sp; poly = Polygon(ring); n = len(ring); S = [Side(b, ring[i], ring[(i + 1) % n]) for i in range(n)]; gm = min(float(s.ground(np.linspace(0, s.L, 12)).min()) for s in S); L = [top]
    while L[0] - h > gm - 1.2 and len(L) < 9: L.insert(0, L[0] - h)
    bay = float((q["extra"] or {}).get("bay", 9.0)) if isinstance(q["extra"], dict) else 9.0; doors = []; rec = q.get("garages", True); G = {i: gates(g, s, L) if rec and s.L > 11 else [] for i, s in enumerate(S)}; auto = any(G.values())
    for d in q["doors"]:
        if d["kind"] != "garage" or d.get("at") is None: continue
        p = b.local(np.array(d["at"], float)); k = [i for i, s in enumerate(S) if s.L > 12 and abs((p - s.a) @ s.out) < 9 and -4 < (p - s.a) @ s.dir < s.L + 4 and (d.get("side") is None or abs((s.head - d["side"] + 180) % 360 - 180) < 40)]
        if k and not auto: i = min(k, key=lambda i: abs((p - S[i].a) @ S[i].out)); u = float(np.clip((p - S[i].a) @ S[i].dir, 5, S[i].L - 5)); w = float(d.get("w") or 6.8); G[i].append((u, w, float(S[i].ground(np.linspace(u - w / 2, u + w / 2, 5), .5).max())))
    stairs = [t for t in (q.get("stairs") or []) if t.get("at")]; St = {}
    for t in stairs:
        p = b.local(np.array(t["at"], float)); i = min((i for i in range(n) if S[i].L > 9), key=lambda i: abs((p - S[i].a) @ S[i].out) + max(0, -((p - S[i].a) @ S[i].dir), (p - S[i].a) @ S[i].dir - S[i].L)); w = float(t.get("w", 6.0)); u = float(np.clip((p - S[i].a) @ S[i].dir, w / 2 + .3, S[i].L - w / 2 - .3))
        if Point(*p).distance(poly) < 6: St.setdefault(i, []).append((u - w / 2, u + w / 2, t))
    for i, v in St.items():
        for j, (u, w, z) in enumerate(G[i]):
            for a, e, _ in v:
                if u - w / 2 < e + .7 and u + w / 2 > a - .7: u = e + .7 + w / 2 if u >= (a + e) / 2 or a - .7 - w < .7 else a - .7 - w / 2
            G[i][j] = (u, w, float(S[i].ground(np.linspace(u - w / 2, u + w / 2, 5), .5).max()))
        G[i] = [q for q in G[i] if .5 < q[0] - q[1] / 2 and q[0] + q[1] / 2 < S[i].L - .5]
    ramps = []
    for i, s in enumerate(S):
        hid = s.L < 3 or others.buffer(.6).contains(Point(*s.point(s.L / 2, .4))); cut = [(u - w / 2, u + w / 2, z) for u, w, z in G[i]]; side(g, s, L, h, bay, mat, tint, cut, St.get(i, []), others, corner(ring, i))
        for u, w, z in G[i]: ramps.append(entrance(g, s, u, w, z, L, h, mat, tint, sign=first and not doors)); doors.append((s, u, z))
        for u0, u1, t in St.get(i, []): stair(g, s, u0, u1, t, L, h, mat, tint)
    low = min([L[0]] + [z for *_, z in doors]) if L[0] > gm - .6 else L[1] if len(L) > 1 else L[0]; b.pits.append(dict(ring=np.round(b.campus(np.array(M.ccw(np.array(poly.buffer(-.35, join_style=2).exterior.coords)[:-1]))), 2).tolist(), z=round(float(low) - .3, 2))) if hasattr(b, "pits") else None
    slabs(g, ring, poly, L, h, S, ramps, St, mat); b.shadow(*prism(ring, gm - .5, top + UP)); return len(doors)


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
    b = g.b; n = max(1, int(round(s.L / bay))); us = [s.L * k / n for k in range(n + 1)]; top = L[-1]; c = .3; block = [(u0, u1) for u0, u1, _ in stairs]; gr = lambda u0, u1: s.ground(np.linspace(max(u0, 0), min(u1, s.L), 6), .5); foot0 = lambda u0, u1: min(float(gr(u0, u1).min()), float(s.ground(np.linspace(max(u0, 0), min(u1, s.L), 8), .05).min())) - .5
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
                for v in (.55, .8, RAIL): p.box(u0, u1, .1, .145, z + v - .045, z + v, "aluminium", skip="LR", lod=FINE)
                p.quad((u0, .1, z + RAIL - .05), (u1, .1, z + RAIL - .05), (u1, .1, z + RAIL), (u0, .1, z + RAIL), "aluminium", lod=(1,)); p.quad((u0, .1, z + .62), (u1, .1, z + .62), (u1, .1, z + .67), (u0, .1, z + .67), "aluminium", lod=(1,))
                m = max(1, int(round((u1 - u0) / bay))) * 3
                for x in np.linspace(u0, u1, m + 1)[1:-1]: p.box(x - .025, x + .025, .145, .19, z + UP, z + RAIL, "aluminium", skip="TD", lod=FINE)
        # closed wall where the ground hides the floors
        for (u0, u1), k0 in first.items():
            G = gr(u0, u1); gate = next((zd for a, e, zd in cut if a - .01 <= u0 and u1 <= e + .01), None); z1 = L[k0] - DOWN + .02 if gate is None else gate - .02
            zf = foot0(u0, u1)
            if z1 > zf + .05: p.quad((u0, .1, zf), (u1, .1, zf), (u1, .1, z1), (u0, .1, z1), mat, tint=tint); p.collide_box(u0, u1, .1, .3, zf, z1)
            if gate is None:
                z = L[k0]; p.collide_box(u0, u1, .05, .25, z - DOWN, z + RAIL)


def entrance(g, s, u, w, z, L, h, mat, tint, sign):
    """Opening for cars: two lanes, island with ticket machines, barriers, height bar, and inside a ramp to the nearest level."""
    b = g.b; k = int(np.argmin([abs(v - z) for v in L])); zl = L[k]; run = float(np.clip(abs(zl - z) / .09, 0, 17)) if abs(zl - z) > .04 else 0.0; a = w / 2; g.done_doors.append(dict(f=s, u=u, z=z, d=dict(kind="garage"), w=w)); yy = 1.0
    with s.on(u, z) as p:
        if run: p.quad((-a, .05, 0), (a, .05, 0), (a, .05 + run, zl - z), (-a, .05 + run, zl - z), "concrete_smooth", tint=100); p.collide_quad((-a, .05, 0), (a, .05, 0), (a, .05 + run, zl - z), (-a, .05 + run, zl - z))
        for sx in (-1, 1):
            if run: q = [(sx * a, .05, min(0, zl - z) - .3), (sx * a, .05 + run, min(0, zl - z) - .3), (sx * a, .05 + run, max(0, zl - z) + .2), (sx * a, .05, max(0, zl - z) + .2)]; p.poly(q if sx < 0 else q[::-1], mat, tint=tint, lod=MID)
        X = np.linspace(-a - .25, a + .25, 4); O = [s.ground(u + X, o) - z for o in (1.2, 2.6)]; p.grid(np.stack([np.c_[X, np.full(4, -2.6), O[1] + .02], np.c_[X, np.full(4, -1.2), (O[0] + .02) * .5 + np.maximum(O[0] + .02, 0) * .5], np.c_[X, np.full(4, .06), np.zeros(4)]], 1), "step_concrete", lod=MID)
        f = lambda y: (zl - z) * np.clip((y - .05) / run, 0, 1) if run else 0.0; y0, y1 = 1.2, 4.6; zi = max(f(y0), f(y1)) + .15
        p.box(-.45, .45, y0, y1, min(f(y0), f(y1)) - .1, zi, "concrete_smooth", skip="D", lod=MID)
        for sx, y in ((-1, 2.0), (1, 3.4)): p.box(sx * .2 - .17, sx * .2 + .17, y - .15, y + .15, zi, zi + 1.25, "metal_panel_dark", skip="D", lod=MID); p.quad((sx * .2 - .1, y - .153, zi + .95), (sx * .2 + .1, y - .153, zi + .95), (sx * .2 + .1, y - .153, zi + 1.12), (sx * .2 - .1, y - .153, zi + 1.12), "glass_dark", lod=FINE)
        for sx in (-1, 1):
            y = 2.7; p.box(sx * .12 - .13, sx * .12 + .13, y - .13, y + .13, zi, zi + 1.0, "paint_white", skip="D", lod=MID) if sx < 0 else None; x0, x1 = sorted((sx * .15, sx * (a - .3))); up = sx > 0 and g.rnd("arm") < .5
            if up: p.pipe([(sx * .15, y, zi + .9), (sx * .15 + sx * .5, y, min(zi + .9 + w * .38, 2.2))], .035, "paint_white", n=(6, 4, 0))
            else: p.box(x0, x1, y - .03, y + .03, zi + .82, zi + .92, "paint_white", lod=MID); [p.box(x - .16, x + .16, y - .034, y + .034, zi + .818, zi + .922, "brick_red", lod=FINE) for x in np.arange(x0 + .4, x1 - .1, .75)]
        hb = 2.13  # 7 feet, the bar hangs in front of the band
        p.pipe([(-a + .15, -.12, hb), (a - .15, -.12, hb)], .06, "paint_white", n=(8, 5, 0)); [p.box(x - .008, x + .008, -.128, -.112, hb, hb + .55, "bronze_dark", skip="TD", lod=FINE) for x in (-a + .5, a - .5)]
        p.letters("CLEARANCE 6'-8\"", .075, "sign_dark", z=hb - .035, y=-.185)
        for sx in (-1, 1): p.at(sx * (a + .75), -.55, float(b.ground(*s.point(u + sx * (a + .75), .55))) - z).__enter__().bollard(1.0, .08, "paint_white")
        up = next((v for v in L if v - DOWN > z + 1.9), None)
        if sign and up is not None and g.sp["name"]:
            t = g.sp["name"].upper(); W = min(len(t) * .27, w - .5); p.letters(t, min(.34, W / len(t) / .74), "sign_dark", z=up - z - DOWN + .33, y=.045, font="DejaVu Sans", weight="bold", width=W)
    g.walks.append(dict(f=s, u=u, out=-.02, w=w - .2, z=z, main=True, house=False)); return Polygon([s.point(u - a), s.point(u + a), s.point(u + a, -run - .2), s.point(u - a, -run - .2)]), min(z, zl), max(z, zl) + 2.4, zl


def stair(g, s, u0, u1, t, L, h, mat, tint):
    """Stair in a bay of the facade: two flights to every storey, a coloured or plain back wall, a cage with a light roof on the top deck."""
    b = g.b; w = u1 - u0; m = (u0 + u1) / 2; back = t.get("back", "stucco_tan"); glass = t.get("kind") == "glass"; G = float(s.ground([m], .8)[0]); k0 = next(k for k, z in enumerate(L) if z >= G - .6); G = float(s.ground([m], .4)[0]); z0 = L[k0] if 0 <= L[k0] - G < .25 else G + .015; D = 3.0; top = L[-1]
    with s.on(m, 0) as p:
        a = w / 2; [p.box(x - .3, x + .3, -.03, .57, float(s.ground([m + x], .5)[0]) - .5, top + UP, mat, skip="D", tint=tint) for x in (-a, a)]; p.quad((-a, D, z0 - .5), (a, D, z0 - .5), (a, D, top + 1.1), (-a, D, top + 1.1), back)
        for sx in (-1, 1): r = [(sx * (a - .3), .2, z0 - .5), (sx * (a - .3), D, z0 - .5), (sx * (a - .3), D, top + .3), (sx * (a - .3), .2, top + .3)]; p.poly(r if sx < 0 else r[::-1], back)
        p.poly([(-a, 0, z0), (a, 0, z0), (a, D, z0), (-a, D, z0)], "step_concrete"); p.collide_quad((-a, 0, z0), (a, 0, z0), (a, D, z0), (-a, D, z0)); p.box(-a, a, .1, .3, G - .5, z0, mat, skip="TB", tint=tint)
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
        p.quad((-.6, .8, z0 + 2.35), (-.6, 1.0, z0 + 2.35), (.6, 1.0, z0 + 2.35), (.6, .8, z0 + 2.35), "lamp_glow", lod=MID); p.mark("light", 0, .9, z0 + 2.3, light="ceiling"); p.mark("door", 0, 0, z0, w=1.8)
    g.done_doors.append(dict(f=s, u=m, z=z0, d=dict(kind="side"), w=1.8)); g.walks.append(dict(f=s, u=m, out=.05, w=2.0, z=z0, main=True, house=False))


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
        for c in cells(7.0, area):
            p = np.c_[c, np.full(len(c), z)]; b.poly(p, "concrete_smooth", tint=104 if k < len(L) - 1 else 120, lod=FINE)
            if k: b.poly((p - [0, 0, .28])[::-1], "concrete_smooth", tint=118, lod=FINE)
        for c in cells(16.0, area) if k == len(L) - 1 else (): b.poly(np.c_[c, np.full(len(c), z)], "concrete_smooth", tint=120, lod=(1,))
        if k == len(L) - 1: r = np.array(M.ccw(np.array(inner.exterior.coords)[:-1])); b.poly(np.c_[r, np.full(len(r), z)], "concrete_smooth", tint=120, lod=FAR)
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


def door(g, f, zmax, kind):
    """A door in a wall of the kit at the height of the ground."""
    u = f.L / 2; z = max(float(g.b.ground(*f.point(u + v, .5))) for v in (-.5, 0, .5)) + .015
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
    W = b.walls(ring, z1=z - .1, z0=float(b.ground(ring[:, 0], ring[:, 1]).min()) - .5, mat=mat, tint=min(255, tint + 30), name="tower"); decks = shapely.union_all([s.poly for s in g.shells]); free = [f for f in W if f.L > 2.6 and not decks.buffer(.2).contains(Point(*f.point(f.L / 2, 1.0)))]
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
    """Solar roofs over the top deck: panels on steel purlins and posts."""
    b = g.b
    for c in g.sp.get("canopies") or []:
        for ring, top, _ in big:
            r = M.ccw(b.local(np.array(c["ring"], float))) if "ring" in c else M.ccw(np.array(Polygon(ring).buffer(-float(c["inset"]), join_style=2).exterior.coords)[:-1])
            if not Polygon(ring).buffer(1).contains(Polygon(r).centroid) or c.get("deck") is not None and abs(c["deck"] - top) > 1: continue
            z = float(c.get("z", top + 3.2)); n = len(r); b.poly(np.c_[r, np.full(n, z)], "solar_panel"); b.poly(np.c_[r, np.full(n, z - .12)][::-1], "metal_panel_dark", lod=MID); lo, hi = r.min(0), r.max(0); P = Polygon(r)
            for i in range(n): a, e = r[i], r[(i + 1) % n]; b.poly([(*a, z - .32), (*e, z - .32), (*e, z), (*a, z)], "aluminium")
            for x in np.linspace(lo[0] + 2.2, hi[0] - 2.2, max(2, int(round((hi[0] - lo[0]) / 8.5)))):
                for y in np.linspace(lo[1] + 2.2, hi[1] - 2.2, max(2, int(round((hi[1] - lo[1]) / 16.0)))):
                    if P.buffer(-1).contains(Point(x, y)): b.box(x - .13, x + .13, y - .13, y + .13, top, z - .1, "aluminium", skip="TD", lod=MID)
