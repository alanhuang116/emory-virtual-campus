"""Parts of single parking decks that follow no rule and were read off the aerial photographs and the lidar. deck_tops.json names them in the table of the house (`deck.py` calls parts() at the end). Places are campus
metres, heights z minus 280 m, directions campus headings in degrees (0 = north, 90 = east):

    slabs    dict(ring, z=[bottom, top], mat, tint, roof=material, rtint, rim=.35, solid=False)     a lift tower above the deck, a roof on nothing, a porch: vertical sides, with `roof` a parapet round it
    fins     [x0, y0, x1, y1, width, bottom or None for the ground, top]                              a wall that stands higher than what lies on both sides of it
    rounds   dict(at, dir, r, wall, z, storey=3.0, spine=2.7, clear=.3)                               an open stair with a half-round front: at = centre of the round, dir = where it points, wall = metres from
             there to the wall of the deck, z = the deck it leads to, spine = how far the middle wall reaches above that, clear = metres kept free over the ground
    dish     dict(at, r, z, drum=2.5, foot=height of the deck)                                        a round roof that widens like a cup, on a drum of glass
    grids    dict(line=[x0, y0, x1, y1], z=[bottom, top], out=.35, step=[1.5, 1.0], mat)              a steel lattice before the facade
    vees     dict(line=[x0, y0, x1, y1], n=3, out=1.7, z=[bottom or None for the ground, top], mat)   steel lattices that stand before the facade in a zigzag, n triangles in plan between the ends of the line (house on its left)
    screens  dict(line=[x0, y0, x1, y1], z=[bottom or None, top], out=.3, cells=[1.5, storey], mat, tint, metal)      a flat screen of thin pale panels before the facade (house on the left of the line)
    sheds    dict(ring (first side along the ridge), ridge, eave, eave2, foot, mat='glass' | wall material, roof, at=.5, bay=3.0, white=[[side, bay], ...], half=[...])      a greenhouse or a small house with a gable roof
    drums    [x, y, radius, bottom, top, material]                                                     tanks and barrels"""
from __future__ import annotations
import numpy as np
from shapely.geometry import Polygon
import masses as M
from kit import *

LIT = "concrete_lit"


def parts(g, mat, tint):
    """Draws all of them. A deck is a thrifty building, whose middle stage repeats the farthest one; here every stage gets exactly what is drawn for it."""
    t = g.sp.get("line") or {}; b = g.b; keep = b.geo[1], b.geo[2]; b.geo[1], b.geo[2] = b.exact[1], b.exact[2]
    try: _parts(g, t, mat, tint)
    finally: b.geo[1], b.geo[2] = keep


def _parts(g, t, mat, tint):
    for f, k in ((slab, "slabs"), (fin, "fins"), (round_stair, "rounds"), (dish, "dish"), (lattice, "grids"), (vee, "vees"), (screen, "screens"), (shed, "sheds"), (drum, "drums")):
        for q in t.get(k) or []: f(g, q, mat, tint)


def turned(g, heading):
    """Rotation of a frame whose front (-y) looks that way."""
    a = np.radians(heading); o = g.b.R @ np.array([np.sin(a), np.cos(a)]); return float(np.degrees(np.arctan2(o[0], -o[1])))


def face(b, p, q, z0, z1, m, tint, lod=ALL):
    """An upright quad over the line p > q, seen from its right. z0, z1: one height or two."""
    a, c = np.broadcast_to(z0, 2), np.broadcast_to(z1, 2); b.poly([(*p, a[0]), (*q, a[1]), (*q, c[1]), (*p, c[0])], m, tint=tint, lod=lod)


def slab(g, t, mat, tint):
    b = g.b; r = M.ccw(b.local(np.array(t["ring"], float))); lo, hi = t["z"]; lo = min(float(b.ground(*v)) for v in r) - .6 if lo is None else lo; m, tt = t.get("mat") or mat, t.get("tint", tint); n = len(r); rim = float(t.get("rim", .35)); lod = tuple(t.get("lod", ALL))
    for p, q in zip(r, np.roll(r, -1, 0)): face(b, p, q, lo, hi, m, tt, lod)
    if t.get("roof"):
        i = M.ccw(np.array(Polygon(r).buffer(-.22, join_style=2).exterior.coords)[:-1]); i = np.array([i[int(np.argmin(np.hypot(*(i - p).T)))] for p in r]); near = tuple(l for l in lod if l < 2)
        for k in range(n):
            p, q, u, v = r[k], r[(k + 1) % n], i[k], i[(k + 1) % n]; b.poly([(*p, hi), (*q, hi), (*v, hi), (*u, hi)], t.get("cap") or m, tint=128 if t.get("cap") else min(255, tt + 14), lod=near); face(b, v, u, hi - rim, hi, m, tt, near)
        b.poly(np.c_[i, np.full(n, hi - rim)], t["roof"], tint=t.get("rtint", 128), lod=near); b.poly(np.c_[r, np.full(n, hi)], t["roof"], tint=t.get("rtint", 128), lod=(2,))
    else: b.poly(np.c_[r, np.full(n, hi)], t.get("top") or m, tint=t.get("rtint", min(255, tt + 14)), lod=lod)
    if not t.get("solid"): b.poly(np.c_[r, np.full(n, lo)][::-1], m, tint=tt, lod=tuple(l for l in lod if l < 2))
    else: b.collide(np.c_[r, np.full(n, hi)], [[0, k, k + 1] for k in range(1, n - 1)]); [b.collide_quad((*p, lo), (*q, lo), (*q, hi), (*p, hi)) for p, q in zip(r, np.roll(r, -1, 0))]
    if t.get("pane") == LIT: g.rooms.append(Polygon(r).buffer(.12))  # open storeys, dark by day
    for w in t.get("glass") or []:  # [heading of the side, metres from its middle, width, bottom, top, panes side by side, panes above each other]
        for p, q in zip(r, np.roll(r, -1, 0)):
            d = q - p; L = float(np.hypot(*d)); o = b.R.T @ np.array([d[1], -d[0]]) / L
            if abs((np.degrees(np.arctan2(*o)) - w[0] + 180) % 360 - 180) > 25 or L < w[2] + .1: continue
            with b.at(*((p + q) / 2 + d / L * w[1]), 0, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as f:
                a = w[2] / 2; f.quad((-a, -.03, w[3]), (a, -.03, w[3]), (a, -.03, w[4]), (-a, -.03, w[4]), t.get("pane", "glass_curtain"), lod=lod); m_ = t.get("metal", "aluminium")
                for x in np.linspace(-a, a, int(w[5]) + 1): f.box(x - .035, x + .035, -.08, -.02, w[3], w[4], m_, skip="BTD", lod=(0,), bevel=0)
                for z in np.linspace(w[3], w[4], int(w[6]) + 1): f.box(-a, a, -.075, -.02, z - .035, z + .035, m_, skip="BLR", lod=(0,), bevel=0)


def fin(g, t, mat, tint):
    b = g.b; p, q = b.local(np.array(t[:4], float).reshape(2, 2)); d = q - p; L = float(np.hypot(*d)); m = (p + q) / 2; z0 = t[5] if t[5] is not None else float(min(b.ground(*v) for v in (p, q))) - .5
    with b.at(m[0], m[1], 0, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as f: f.box(-L / 2, L / 2, -t[4] / 2, t[4] / 2, z0, t[6], t[7] if len(t) > 7 else mat, skip="D", tint=min(255, tint + 20), lod=ALL, bevel=0); f.collide_box(-L / 2, L / 2, -t[4] / 2, t[4] / 2, z0, t[6])


def round_stair(g, t, mat, tint):
    """Half-storey landings with a half-round parapet, two flights to every storey, a wall between them."""
    b = g.b; c = b.local(np.array(t["at"], float)); r, w, h, top = float(t["r"]), float(t["wall"]), float(t.get("storey", 3.0)), float(t["z"]); y0 = min(0.0, max(w - 2.5, .95 - r)); G = float(max(b.ground(*(c + r * np.array([np.cos(a), np.sin(a)]))) for a in np.linspace(0, 2 * np.pi, 12))); deep = float(min(b.ground(*(c + r * np.array([np.cos(a), np.sin(a)]))) for a in np.linspace(0, 2 * np.pi, 12))) - .6; low = G + float(t.get("clear", .3)); T = min(255, tint + 14)
    with b.at(c[0], c[1], 0, rot=turned(g, t["dir"])) as p:
        k = 0; dz = lambda y, s: s * h / 2 * max(0.0, (y - y0) / (w - y0))
        while top - h / 2 - k * h - .3 > low:
            z = top - h / 2 - k * h
            for n, lod in ((10, (0,)), (6, (1,)), (4, (2,))):
                A = np.pi + np.pi * np.arange(n + 1) / n; P = [(-r, w)] + [(r * np.cos(a), r * np.sin(a)) for a in A] + [(r, w)]; Z = [z + dz(y, 1 if x < 0 else -1) for x, y in P]; I = [(x * (r - .16) / r, y * (r - .16) / r if y < 0 else y) for x, y in P]
                for i in range(len(P) - 1):
                    lo, hi = np.array(Z[i:i + 2]) - .32, np.array(Z[i:i + 2]) + 1.05; lo = np.maximum(lo, low); lo = np.full(2, deep) if t.get("clear", .3) < 1 and z - h / 2 - .3 <= low else lo; face(p, P[i], P[i + 1], lo, hi, mat, tint, lod)
                    if n == 4: continue
                    p.poly([(*P[i], hi[0]), (*P[i + 1], hi[1]), (*I[i + 1], hi[1]), (*I[i], hi[0])], mat, tint=T, lod=lod)
                    if n == 10 or k < 2: face(p, I[i + 1], I[i], (Z[i + 1], Z[i]), (hi[1], hi[0]), mat, tint, lod)
                if n == 4: continue
                D = [(x, y) for x, y in I if y <= y0 + 1e-6]; e = np.sqrt(max(.01, (r - .16) ** 2 - y0 ** 2)); D = [(-e, y0)] + [q for q in D if q[1] < y0 - .05] + [(e, y0)]; p.poly([(*q, z) for q in D], "step_concrete", lod=lod); p.poly([(*q, z - .24) for q in D][::-1], mat, tint=tint, lod=lod)
            for sx in (-1, 1):
                x0, x1 = sorted((sx * .1, sx * (r - .16))); z1 = z - sx * h / 2; q = [(x0, y0, z), (x1, y0, z), (x1, w, z1), (x0, w, z1)]
                if min(z, z1) - .2 > low - .1: p.poly(q, "step_concrete", lod=(0, 1)); p.poly([(x, y, v - .2) for x, y, v in q][::-1], mat, tint=tint, lod=(0,))
            k += 1
        zb = low if t.get("clear", .3) > 1 else deep; p.box(-.1, .1, y0, w, zb, top + float(t.get("spine", 2.7)), mat, skip="DB", tint=tint, lod=ALL, bevel=0)
        for y in (-r * .55,): p.box(-.14, .14, y - .14, y + .14, zb, top - h / 2, mat, skip="DT", tint=tint, lod=(0,), bevel=0) if t.get("clear", .3) < 1 else None


def dish(g, t, mat, tint):
    b = g.b; c = b.local(np.array(t["at"], float)); R, z, d, z0 = float(t["r"]), float(t["z"]), float(t.get("drum", 2.5)), float(t["foot"]); m = t.get("mat", "paint_white"); zc = z - float(t.get("deep", 1.7))
    ring = lambda r, n: [(c[0] + r * np.cos(a), c[1] + r * np.sin(a)) for a in np.arange(n) * 2 * np.pi / n]
    for n, lod in ((24, (0,)), (14, (1,)), (8, (2,))):
        A, B, C, D = ring(d, n), ring(d + .25, n), ring(R, n), ring(R - .3, n)
        for i in range(n):
            j = (i + 1) % n; b.poly([(*A[i], z0 + .3), (*A[j], z0 + .3), (*A[j], zc), (*A[i], zc)], "glass_curtain", lod=lod); b.poly([(*B[i], zc), (*B[j], zc), (*C[j], z - .22), (*C[i], z - .22)], m, tint=118, lod=lod); face(b, C[i], C[j], z - .22, z, m, 135, lod)
            if n > 8: b.poly([(*C[i], z), (*C[j], z), (*D[j], z), (*D[i], z)], m, tint=140, lod=lod); face(b, D[j], D[i], z - .16, z, m, 128, lod); face(b, ring(d + .06, n)[i], ring(d + .06, n)[j], z0, z0 + .32, mat, tint, lod); b.poly([(*A[i], zc), (*A[j], zc), (*B[j], zc), (*B[i], zc)][::-1], m, tint=110, lod=lod)
            if n == 24 and i % 2 == 0: u = np.subtract(A[i], c) / d; v = np.array([-u[1], u[0]]) * .035; q = np.array(A[i]); b.poly([(*(q + u * .05 - v), z0 + .3), (*(q + u * .05 + v), z0 + .3), (*(q + u * .05 + v), zc), (*(q + u * .05 - v), zc)], m, lod=lod)
        if n == 24:
            for f in (.36, .7):
                for i in range(n): j = (i + 1) % n; q = ring(d + .05, n); b.poly([(*q[i], z0 + (zc - z0) * f - .03), (*q[j], z0 + (zc - z0) * f - .03), (*q[j], z0 + (zc - z0) * f + .03), (*q[i], z0 + (zc - z0) * f + .03)], m, lod=lod)
        b.poly([(*q, z - (.16 if n > 8 else 0)) for q in (D if n > 8 else C)], "roof_membrane", tint=t.get("rtint", 118), lod=lod)
    q = ring(d, 10); [b.collide_quad((*q[i], z0), (*q[(i + 1) % 10], z0), (*q[(i + 1) % 10], z0 + 2.6), (*q[i], z0 + 2.6)) for i in range(10)]


def lattice(g, t, mat, tint):
    b = g.b; p, q = b.local(np.array(t["line"], float).reshape(2, 2)); d = q - p; L = float(np.hypot(*d)); z0, z1 = t["z"]; o = -float(t.get("out", .35)); m = t.get("mat", "paint_brickred"); du, dz = t.get("step", [1.5, 1.0]); w = float(t.get("bar", .1)) / 2; U = np.linspace(0, L, int(round(L / du)) + 1); Z = np.linspace(z0, z1, int(round((z1 - z0) / dz)) + 1)
    with b.at(p[0], p[1], 0, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as f:
        for u in U: f.box(u - w, u + w, o - .06, o + .06, z0, z1, m, skip="D", lod=(0,), bevel=0); f.quad((u - w, o - .06, z0), (u + w, o - .06, z0), (u + w, o - .06, z1), (u - w, o - .06, z1), m, lod=(1,)); f.quad((u + w, o + .06, z0), (u - w, o + .06, z0), (u - w, o + .06, z1), (u + w, o + .06, z1), m, lod=(1,))
        for i, z in enumerate(Z): f.box(0, L, o - .1, o - .02, z - .04, z + .04, m, skip="BLR", lod=(0,), bevel=0); f.quad((0, o - .1, z - .06), (L, o - .1, z - .06), (L, o - .1, z + .06), (0, o - .1, z + .06), m, lod=(1,)) if i % 2 == 0 else None
        for u in U[::3]:
            for z in Z[1::3]: f.box(u - .03, u + .03, o, .06, z - .03, z + .03, m, skip="FB", lod=(0,), bevel=0)


def crops(p, x, y, z, i, row, w=1.1, d=1.16):
    """What stands on a table of a greenhouse: a dark tray with young plants, leaf by leaf. By turns broad-leaved ones, tufts of grass and flat rosettes, as they are raised for experiments; which plants grow there is not known."""
    g = np.random.default_rng(1000 * row + i + 77); k = (row + i // 4) % 3; age = g.uniform(.8, 1.25); P, N, I, C = [], [], [], []; p.box(x, x + w, y, y + d, z, z + .07, "metal_panel_dark", skip="D", tint=70, lod=(0,), bevel=0)
    p.quad((x + .04, y + .04, z + .085), (x + w - .04, y + .04, z + .085), (x + w - .04, y + d - .04, z + .085), (x + .04, y + d - .04, z + .085), "leaf_green", tint=96, seed=int(g.integers(20, 60)), lod=(0,))  # the shade between the leaves
    def leaf(o, a, up, l, m, c, both=False):  # from its foot o in the direction a (seen from above) and up, l long, m = half its width; folded along the middle
        h = np.array([np.cos(a) * np.cos(up), np.sin(a) * np.cos(up), np.sin(up)]); s = np.array([-np.sin(a), np.cos(a), 0.0]); n = np.cross(h, s); n = n if n[2] > 0 else -n; j = len(P); v = np.array([0, 0, 1.0]) + n * .5 + h * .3
        if both: P.extend([o - s * m, o + s * m, o + h * l]); T = [(j, j + 1, j + 2), (j, j + 2, j + 1)]; N.extend([v] * 3); C.extend([c] * 3)
        else: P.extend([o, o + h * l * .5 + s * m + n * l * .07, o + h * l - np.array([0, 0, l * .2]), o + h * l * .5 - s * m + n * l * .07]); T = [(j, j + 1, j + 2), (j, j + 2, j + 3)]; T = [q if np.cross(P[q[1]] - P[q[0]], P[q[2]] - P[q[0]])[2] > 0 else q[::-1] for q in T]; N.extend([v + s * .4, v + s * .4, v, v - s * .4]); C.extend([c] * 4)
        I.extend(T)
    c = lambda b: int(np.clip(g.normal(b, 30), 0, 255)); q = (4, 6, 6)[k]
    for u in range(q):
        for v in range(q):
            o = np.array([x + w * (u + .5 + g.uniform(-.1, .1)) / q, y + d * (v + .5 + g.uniform(-.1, .1)) / q, z + .06]); t = g.uniform(.8, 1.2) * age; a0 = g.uniform(0, 6.28)
            if k == 0: [leaf(o + (0, 0, (.05 + .05 * e) * t), a0 + 2.4 * e, np.radians(6 + 8 * e), g.uniform(.19, .26) * t * (1 - .05 * e), .07 * t, c(105 + 15 * e)) for e in range(7)]
            elif k == 1: [leaf(o + (g.uniform(-.04, .04), g.uniform(-.04, .04), 0), a0 + 2.4 * e, np.radians(g.uniform(48, 80)), g.uniform(.26, .42) * t, .015, c(140), both=True) for e in range(5)]
            else: [leaf(o + (0, 0, .012 * e), a0 + 2.4 * e, np.radians(4 + 9 * e), (.12 - .011 * e) * t, .04 * t, c(100 + 14 * e)) for e in range(5)]
    P = np.array(P); N = np.array(N); p.emit(P, np.array(I), N / np.linalg.norm(N, axis=1, keepdims=True), P[:, :2], "leaf_bright" if k == 2 or k == 1 and i % 2 else "leaf_green", None, np.array(C), (0,))


def shed(g, t, mat, tint):
    """Gable roof: ring[0] > ring[1] runs along the ridge. Glass: bays with white bars, some panes whitewashed; `half`: bays that are open or dark."""
    b = g.b; r = b.local(np.array(t["ring"], float)); flip = Polygon(r).exterior.is_ccw; r = r if flip else r[[1, 0, 3, 2]]; x = r[1] - r[0]; n = float(np.hypot(*x)); x = x / n; y = np.array([-x[1], x[0]]); d = float((r[2] - r[1]) @ y); z0 = float(t["foot"]); R, H = float(t["ridge"]) - z0, float(t["eave"]) - z0; H2 = float(t.get("eave2", t["eave"])) - z0; c = d * float(t.get("at", .5)); glass = t.get("mat", "glass") == "glass"; rm = t.get("roof", "glass_clear"); m = "glass_clear" if glass else t["mat"]; tt = t.get("tint", 128)
    with b.at(r[0][0], r[0][1], z0, rot=float(np.degrees(np.arctan2(x[1], x[0])))) as p:
        for q, k in (([(0, 0), (n, 0)], H), ([(n, d), (0, d)], H2)):  # the long sides
            face(p, *q, .45 if glass else 0, k, m, tt); glass and face(p, *q, 0, .45, "concrete_smooth", 128)
        for e, k in ((0, -1), (n, 1)):  # the gables
            q = [(e, 0, .45 if glass else 0), (e, d, .45 if glass else 0), (e, d, H2), (e, c, R), (e, 0, H)]; p.poly(q if k > 0 else q[::-1], m, tint=tt); glass and face(p, *([(e, 0), (e, d)] if k > 0 else [(e, d), (e, 0)]), 0, .45, "concrete_smooth", 128)
        o = float(t.get("over", 0 if glass else .35)); slope = ((R - H) / c, (R - H2) / (d - c)); N = max(1, int(round(n / float(t.get("bay", 3.0))))); W = n / N; white = {tuple(q) for q in t.get("white") or []}
        for s in (0, 1):  # the two sides of the roof: 0 at the first long side
            ya, yb, za = (-o, c, H - o * slope[0]) if s == 0 else (d + o, c, H2 - o * slope[1])
            if not glass: q = [(-o, ya, za), (n + o, ya, za), (n + o, yb, R), (-o, yb, R)]; p.poly(q if s == 0 else q[::-1], rm, tint=t.get("rtint", 128), lod=ALL); p.poly([(a, e, v - .16) for a, e, v in (q[::-1] if s == 0 else q)], "paint_cream", lod=(0, 1)); face(p, *([(-o, ya), (n + o, ya)] if s == 0 else [(n + o, ya), (-o, ya)]), za - .16, za, "paint_cream", 128); continue
            for i in range(N):
                q = [(i * W, ya, za), ((i + 1) * W, ya, za), ((i + 1) * W, yb, R), (i * W, yb, R)]; w = (s, i) in white; p.poly(q if s == 0 else q[::-1], "paint_white" if w else "glass_clear", tint=118 if w else 150, lod=(0, 1)); p.poly(q if s == 0 else q[::-1], "paint_white" if w else "zinc_panel", tint=118, lod=(2,))  # no frosted glass: at night it shines like a window with the light on
            for i in range(N + 1):
                a = min(max(i * W, .06), n - .06); q = [(a - .06, ya, za + .03), (a + .06, ya, za + .03), (a + .06, yb, R + .03), (a - .06, yb, R + .03)]; p.poly(q if s == 0 else q[::-1], "paint_white", lod=(0, 1))
            for f in (.02, .5): e, v = ya + (yb - ya) * f, za + (R - za) * f; e2, v2 = ya + (yb - ya) * (f + .03), za + (R - za) * (f + .03); q = [(0, e, v + .035), (n, e, v + .035), (n, e2, v2 + .035), (0, e2, v2 + .035)]; p.poly(q if s == 0 else q[::-1], "paint_white", lod=(0, 1) if f < .1 else (0,))
        if not glass:
            for e, k in ((-o, -1), (n + o, 1)):  # barge boards
                for (ya, za), (yb, zb) in (((-o, H - o * slope[0]), (c, R)), ((c, R), (d + o, H2 - o * slope[1]))): q = [(e, ya, za - .18), (e, yb, zb - .18), (e, yb, zb), (e, ya, za)]; p.poly(q if k > 0 else q[::-1], "paint_cream", lod=ALL)
            cap = [(-o, c - .16, R - .02), (n + o, c - .16, R - .02), (n + o, c, R + .09), (-o, c, R + .09)]; p.poly(cap, rm, tint=min(255, t.get("rtint", 128) + 16), lod=(0, 1)); p.poly([(a, 2 * c - e, v) for a, e, v in cap][::-1], rm, tint=min(255, t.get("rtint", 128) + 16), lod=(0, 1))
        else:
            p.quad((0, c - .09, R + .05), (n, c - .09, R + .05), (n, c + .09, R + .05), (0, c + .09, R + .05), "paint_white", lod=(0, 1))
            for a in np.linspace(.04, n - .04, N + 1):  # posts and the bars of the gables
                for e, k, sy in ((-.02, H, -1), (d + .02, H2, 1)): q = [(a - .04, e, 0), (a + .04, e, 0), (a + .04, e, k), (a - .04, e, k)]; p.poly(q if sy < 0 else q[::-1], "paint_white", lod=(0,))
            for v in ((1.5,) if t.get("bench", True) else ()):  # tables with plants
                for yy in np.arange(1.0, d - 1.4, 2.3): p.box(.8, n - .8, yy, yy + 1.4, .78, .86, "aluminium", lod=(0, 1), skip="D", bevel=0); a = np.arange(1.0, n - 1.6, 1.5); [crops(p, u, yy + .12, .86, i, int(round(yy / 2.3))) for i, u in enumerate(a) if (i * 3 + int(yy)) % 7]; p.quad((1.0, yy + .12, 1.2), (n - 1.0, yy + .12, 1.2), (n - 1.0, yy + 1.28, 1.2), (1.0, yy + 1.28, 1.2), "leaf_green", tint=96, lod=(1,))
        for q in ([(0, 0), (n, 0)], [(n, 0), (n, d)], [(n, d), (0, d)], [(0, d), (0, 0)]): p.collide_quad((*q[0], 0), (*q[1], 0), (*q[1], H), (*q[0], H))


def drum(g, t, mat, tint):
    """A barrel or tank, a flat round cover, or, of bare metal, a vent under its hood."""
    b = g.b; c = b.local(np.array(t[:2], float)); r, z0, z1, m = t[2:6]; h = z1 - z0
    if m == "aluminium": pr = Profile(r * .66, 0).to(r * .66, h * .52).to(r, h * .46).to(r, h * .74).curve(-r * .82, h * .26, True, 4)
    elif h < r: pr = Profile(r, 0).to(r, h * .72).curve(-r * .09, h * .28, True, 3).to(r * .8, h * .93)
    else: pr = Profile(r * .97, 0).to(r, h * .04).to(r, h * .31).to(r * 1.03, h * .33).to(r * 1.03, h * .37).to(r, h * .39).to(r, h * .63).to(r * 1.03, h * .65).to(r * 1.03, h * .69).to(r, h * .71).to(r, h * .92).curve(-r * .1, h * .05, True, 3).to(r * .8, h * .97).to(r * .78, h)
    with b.at(c[0], c[1], z0) as p: p.revolve(pr, m, n=(22, 0, 0), tint=134, lod=(0,))
    q = [(c[0] + r * np.cos(a), c[1] + r * np.sin(a)) for a in np.arange(7) * 2 * np.pi / 7]; [face(b, q[i], q[(i + 1) % 7], z0, z1, m, 128, (1,)) for i in range(7)]; b.poly([(*v, z1) for v in q], m, tint=140, lod=(1,))
    b.collide_box(c[0] - r * .8, c[0] + r * .8, c[1] - r * .8, c[1] + r * .8, z0, z1)


def vee(g, t, mat, tint):
    """Flat steel lattices in a zigzag: upright and level bars. From far away closed, in the colour of the steel."""
    b = g.b; p, q = b.local(np.array(t["line"], float).reshape(2, 2)); n = int(t.get("n", 3)); d = (q - p) / n; L = float(np.hypot(*d)); e = d / L; o = np.array([e[1], -e[0]]) * float(t.get("out", 1.7)); m = t.get("mat", "terracotta_red"); z1 = float(t["z"][1]); k = float(t.get("fill", .94)); tt = t.get("tint", 120)
    def sheet(f, x0, x1, za, zb, y, lod):  # seen from both sides; so thin that one does not look down into it
        f.poly([(x0, y - .0015, za), (x1, y - .0015, za), (x1, y - .0015, zb), (x0, y - .0015, zb)], m, tint=tt, lod=lod); f.poly([(x1, y + .0015, za), (x0, y + .0015, za), (x0, y + .0015, zb), (x1, y + .0015, zb)], m, tint=tt, lod=lod)
    for i in range(n):
        a = p + d * (i + (1 - k) / 2); c = p + d * (i + (1 + k) / 2); tip = (a + c) / 2 + o; z0 = float(t["z"][0]) if t["z"][0] is not None else min(float(b.ground(*v)) for v in (a, c, tip)) - .2
        for u, v in ((a, tip), (tip, c)):
            w = float(np.hypot(*(v - u)))
            with b.at(u[0], u[1], 0, rot=float(np.degrees(np.arctan2(*(v - u)[::-1])))) as f:
                for x in np.linspace(0, w, 6): e_ = x in (0, w); f.box(x - .05, x + .05, -.05, .05, z0, z1, m, skip="D", tint=tt, lod=(0,), bevel=0) if e_ else sheet(f, x - .03, x + .03, z0, z1, 0, (0,))
                for z in np.linspace(z0 + .3, z1 - .05, max(2, int(round((z1 - z0) / .62)))): sheet(f, 0, w, z - .05, z + .05, -.03, (0,))
                for x in np.linspace(.07, w - .07, 5): sheet(f, x - .085, x + .085, z0, z1, 0, (1,))
                for z in np.linspace(z1 - .15, z0 + 1.0, max(2, int(round((z1 - z0) / 3.2)))): sheet(f, 0, w, z - .13, z + .13, -.02, (1,))
                sheet(f, 0, w, z0, z1, 0, (2,))
            b.collide_quad((*u, z0), (*v, z0), (*v, z0 + 2.6), (*u, z0 + 2.6))


def screen(g, t, mat, tint):
    """Thin pale panels in a light frame before the open storeys."""
    b = g.b; p, q = b.local(np.array(t["line"], float).reshape(2, 2)); d = q - p; L = float(np.hypot(*d)); y = -float(t.get("out", .3)); m, c = t.get("mat", "spandrel_mint"), t.get("metal", "aluminium"); z1 = float(t["z"][1]); z0 = float(t["z"][0]) if t["z"][0] is not None else min(float(b.ground(*(p + d * k))) for k in (0, .33, .67, 1)) - .6; du, dz = t.get("cells", [1.5, 2.95]); tt = t.get("tint", 128)
    with b.at(p[0], p[1], 0, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as f:
        f.quad((0, y, z0), (L, y, z0), (L, y, z1), (0, y, z1), m, tint=tt, lod=ALL); f.quad((L, y + .03, z0), (0, y + .03, z0), (0, y + .03, z1), (L, y + .03, z1), m, tint=tt, lod=(0, 1))
        for x in np.linspace(0, L, max(1, int(round(L / du))) + 1): f.box(x - .03, x + .03, y - .05, y + .06, z0, z1, c, skip="D", lod=(0,), bevel=0)
        for z in np.arange(z1, z0 + .5, -dz): f.box(0, L, y - .04, y + .06, z - .06, z, c, skip="LR", lod=(0,), bevel=0); f.quad((0, y - .02, z - .08), (L, y - .02, z - .08), (L, y - .02, z), (0, y - .02, z), c, lod=(1,))
        for x in (0, L): f.quad((x - .06, y - .025, z0), (x + .06, y - .025, z0), (x + .06, y - .025, z1), (x - .06, y - .025, z1), c, lod=(1,))
        f.collide_box(0, L, y - .05, y + .08, z0, z1)
