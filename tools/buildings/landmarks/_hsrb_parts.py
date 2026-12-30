"""Parts the two Health Sciences Research Buildings share: strips along a wall, marble with single darker blocks, the wide timber eaves with their gutter and blade."""
import math, random
import numpy as np
from kit import *
from kit.mesh import prism_mesh
from kit.openings import Light

ORIGIN, ANGLE = (552.72, 395.2), -36.2           # one frame for both houses: x along the road front of HSRB II, y into it
H, W = .6096, 1.2192                             # the marble: courses of 2'-0", blocks of 4'-0"
MARBLE, UVK = "marble_ashlar_calm", (1.2 / W, .438 / H)  # that stone is drawn 1.20 x 0.438 m


def turned(*pts):
    """A profile from plain points (radius, height)"""
    q = Profile(*pts[0]); [q.to(*a) for a in pts[1:]]; return q


def path_at(path, u):
    """Point and outward normal (to the right of the way) at the length u of a plan path"""
    P = np.asarray(path, float); d = np.diff(P, axis=0); L = np.hypot(*d.T); s = np.r_[0, np.cumsum(L)]; i = min(max(int(np.searchsorted(s, u, "right")) - 1, 0), len(L) - 1); t = d[i] / L[i]
    return P[i] + t * (u - s[i]), np.array([t[1], -t[0]])


def off(path, d, closed=False, cut=(None, None)):
    """The path moved d metres outward (to the right of its way), mitred. d: one number, or one for every piece. cut: plan directions along which the two ends are cut"""
    P = np.asarray(path, float); e = np.diff(np.vstack([P, P[:1]]) if closed else P, axis=0); e /= np.hypot(*e.T)[:, None]; N = np.c_[e[:, 1], -e[:, 0]]; D = np.broadcast_to(np.asarray(d, float), (len(N),)); r = []
    for i in range(len(P)):
        a = i - 1 if closed or i else None; c = i if i < len(N) else None
        if a is not None and c is not None:
            k = N[a] @ N[c]; r.append(P[i] + (N[a] * D[a] + N[c] * D[c]) / 2 if k > .99999 else P[i] + np.linalg.solve(np.array([N[a], N[c]]), [D[a], D[c]])); continue
        (m, w), q = ((N[c], D[c]), cut[0]) if a is None else ((N[a], D[a]), cut[1]); q = m if q is None else np.asarray(q, float) / np.hypot(*q); r.append(P[i] + q * w / (q @ m))
    return np.array(r)


def ribbon(b, path, a, c, mat, *, closed=False, cut=(None, None), lod=ALL, tint=None, across=False, crease=30.0):
    """Strip between the path moved out by a[0] at height a[1] and by c[0] at c[1]. c above a: it looks outward; c further out: down; c further in: up.
    across: the boards of the material run along the path"""
    A, C = (np.c_[q, np.full(len(q), z)] for q, z in ((off(path, o, closed, cut), z) for o, z in (a, c)))
    if closed: A, C = np.vstack([A, A[:1]]), np.vstack([C, C[:1]])
    n = len(A); s = np.r_[0, np.cumsum(np.hypot(*np.diff(A[:, :2], axis=0).T))]; w = math.hypot(float(np.mean(np.asarray(c[0]) - a[0])), c[1] - a[1]); i = np.arange(n - 1)
    uv = np.r_[np.c_[np.zeros(n), s], np.c_[np.full(n, w), s]] if across else np.r_[np.c_[s, np.full(n, a[1])], np.c_[s, np.full(n, a[1] + w)]]
    b.tris(np.vstack([A, C]), np.r_[np.c_[i, i + 1, i + n + 1], np.c_[i, i + n + 1, i + n]], mat, crease=crease, uv=uv, lod=lod, tint=tint)


def ends(b, path, outline, mat, *, cut=(None, None), lod=ALL, tint=None):
    """Closes both ends of a run of ribbons: outline = its section as (out, z), counter-clockwise seen with the way of the path going away from you"""
    P = [off(path, o, cut=cut) for o, _ in outline]
    b.poly([(*q[0], z) for q, (_, z) in zip(P, outline)], mat, lod=lod, tint=tint); b.poly([(*q[-1], z) for q, (_, z) in zip(P, outline)][::-1], mat, lod=lod, tint=tint)


TONE = 185


def marble(b, path, z1, z0, base, **kw):
    """A run of marble whose courses begin at the height `base`"""
    return b.walls(path, z1, z0, MARBLE, uvk=UVK, uv0=(0, -base), tint=TONE, **kw)


# in the photographs (037, ceext) half of the blocks have .84 to .95 of the light of the palest ones, a twentieth less than .72, none is bluer than the others
TONES = [("marble_grey", 255), ("marble_ashlar", 165), ("marble_grey", 235), ("marble_ashlar", 200), ("marble_grey", 250), ("marble_ashlar", 130), ("marble_grey", 170)]


def patch(f, z0, z1, base, seed=1, share=.5, lod=FINE, y=-.012, u0=0.0, u1=None, tones=TONES, short=0.0):
    """Single greyer blocks on the joints of the shader: what makes these white walls look like patchwork. Openings of the wall cut them like the other blocks.
    short: share of them that are only 0.55 to 0.8 of a block long"""
    rnd = random.Random(seed * 997 + f.i); u1 = f.L if u1 is None else u1; holes = [(o["u"] + a - .02, o["u"] + c + .02, o["v"] + e - .1, o["v"] + g + .02) for o in f.ops for a, c, e, g in [o["op"].bounds()]]; Q, grey = {}, set()
    for r in range(math.ceil((z0 - base) / H - .01), math.floor((z1 - base) / H + .01)):
        za = base + r * H; zb = za + H
        for n in range(math.floor(f.u0 / 1.2) - 1, math.ceil((f.u0 + f.L * UVK[0]) / 1.2) + 1):
            ua = ((n + .5 * (r % 2)) * 1.2 - f.u0) / UVK[0]; ub = min(ua + W, u1 - .02); ua = max(ua, u0 + .02); m = n + r % 2; near = ((r, n - 1) in grey) + ((r - 1, m - 1) in grey) + ((r - 1, m) in grey)
            q = rnd.random() / (1.45, 1.1, .75, .5)[near]      # grey stones seldom stand in clusters
            if q >= share or ub - ua < .1: continue
            if short and rnd.random() < short: w = (ub - ua) * rnd.uniform(.55, .8); ua, ub = (ua, ua + w) if rnd.random() < .5 else (ub - w, ub)
            grey.add((r, n)); qs = [(ua, ub, za, zb)]
            for h in holes: qs = [e for c in qs for e in _minus(c, h)] if ua < h[1] and ub > h[0] and za < h[3] and zb > h[2] else qs
            Q.setdefault(tones[int(q / share * len(tones))], []).extend(c for c in qs if c[1] - c[0] > .22 and c[3] - c[2] > .14)
    with f.on() as p:
        for (m, t), qs in Q.items():
            P = np.array([[(a, y, c), (e, y, c), (e, y, g), (a, y, g)] for a, e, c, g in qs]).reshape(-1, 3); i = 4 * np.arange(len(qs))[:, None]
            p.emit(P, np.vstack([i + [0, 1, 2], i + [0, 2, 3]]), np.broadcast_to([0, -1.0, 0], P.shape), (P[:, [0, 2]] - [0, base]) * UVK, m, t, lod=lod)


def _minus(q, h):
    """What a rectangle (u0, u1, z0, z1) leaves of the rectangle q"""
    a, c, e, g = q; ha, hc, he, hg = h
    if ha >= c or hc <= a or he >= g or hg <= e: return [q]
    r = [(a, ha, e, g), (hc, c, e, g), (max(a, ha), min(c, hc), e, he), (max(a, ha), min(c, hc), hg, g)]; return [(x0, x1, y0, y1) for x0, x1, y0, y1 in r if x1 - x0 > .04 and y1 - y0 > .04]


def blocks(f, zs, w0, w1, tones, *, seed=1, share=.75, gap=.005, y=-.012, u0=.02, u1=None, lod=FINE, floor=None):
    """Masonry of single stones between the bed joints zs (rising): lengths w0 to w1 at random, a tone of `tones` for each; the rest shows the wall itself. Openings stay free.
    floor(u): height of the ground along the wall, stones that lie wholly under it are left out"""
    rnd = random.Random(seed * 131 + f.i); u1 = f.L - .02 if u1 is None else u1; Q = {}; holes = [(o["u"] + a - .01, o["u"] + c + .01, o["v"] + e - .13, o["v"] + g + .01) for o in f.ops for a, c, e, g in [o["op"].bounds()]]; last = None
    for za, zb in zip(zs[:-1], zs[1:]):
        u = u0 - rnd.uniform(0, w1 * .6)
        while u < u1:
            w = rnd.uniform(w0, w1); a, c = max(u, u0), min(u + w, u1); u += w; t = rnd.choice([q for q in tones if q != last]); last = t
            if c - a < .1 or rnd.random() > share or (floor and zb < floor((a + c) / 2) - .3): last = None; continue
            qs = [(a + gap, c - gap, za + gap, zb - gap)]
            for h in holes: qs = [r for q in qs for r in _minus(q, h)]
            Q.setdefault(t, []).extend((q, rnd.uniform(0, 7)) for q in qs)
    with f.on() as p:
        for (m, t), qs in Q.items():
            P = np.array([[(a, y, e), (c, y, e), (c, y, g), (a, y, g)] for (a, c, e, g), _ in qs]).reshape(-1, 3); i = 4 * np.arange(len(qs))[:, None]; o = np.repeat([k for _, k in qs], 4)[:, None]
            p.emit(P, np.vstack([i + [0, 1, 2], i + [0, 2, 3]]), np.broadcast_to([0, -1.0, 0], P.shape), P[:, [0, 2]] + o * [1, .7], m, t, lod=lod)


def eave(b, path, axes, reach=3.07, *, z=45.45, lift=0.0, cut=(None, None), inner=None, hips=(), spots=(), parapet=48.88, back=-.34, deck=46.95, gutter="metal_pewter", blade="metal_taupe_light", board="metal_taupe_light", cover="roof_membrane", soffit="wood_soffit"):
    """The roof edge of HSRB II; its section was triangulated at the south-east corner from two photographs (0.00 to 0.05 m): boards of timber that rise a little, a half-round gutter, a gap,
    a thin flat blade on short arms; above it a white cover and a parapet of grey boards.
    path = face of the wall, reach = distance of the outer edge of the blade, axes = lengths along the path that carry an arm and a rib, z = soffit at the wall, inner = width of the grey metal between
    wall and timber (one per piece), hips = numbers of the corners with a rib, spots = (length along the path, distance from the wall) of the black downlights, lift = how much higher gutter and
    blade sit (the timber then rises more steeply), parapet = None: only the edge itself, without the white cover and the grey boards"""
    k = dict(cut=cut); m = len(path) - 1; reach = np.broadcast_to(np.asarray(reach, float), (m,)); s1 = reach - 1.19; i0 = np.zeros(m) if inner is None else np.broadcast_to(np.asarray(inner, float), (m,)); k1 = .138 if not lift else (lift + .26) / float(s1.max()); up = lambda r: z + k1 * r; o = z + lift
    ribbon(b, path, (i0, up(float(i0.max()))), (s1, o + .26), soffit, across=True, tint=235, lod=MID, **k)
    if inner is not None and lift: ribbon(b, path, (0, z + .02), (i0, up(float(i0.max()))), "metal_taupe", tint=110, lod=MID, **k)
    elif inner is not None:
        A, C = off(path, 0, cut=cut), off(path, i0, cut=cut); n = 1 + max(i for i in range(m) if i0[i]); b.poly([(*q, z + .02) for q in A[:n + 1]] + [(*q, z + .06) for q in C[:n + 1][::-1]], "metal_taupe_light", tint=150, lod=MID)
    for j in range(1, 10):                                                                                # open joints between the boards
        d = j * .188
        for i in range(m):
            if i0[i] + .1 < d < s1[i] - .03: q = off(path, d - .009, cut=cut)[i:i + 2]; w = off(path, d + .009, cut=cut)[i:i + 2]; b.quad((*q[0], up(d) - .004), (*q[1], up(d) - .004), (*w[1], up(d) - .003), (*w[0], up(d) - .003), "paint_umber", lod=FINE)
    for a, c, mat in (((s1, o + .26), (s1 + .14, o + .18), "metal_taupe"), ((s1 + .14, o + .18), (s1 + .29, o + .30), gutter), ((s1 + .29, o + .30), (s1 + .34, o + .47), gutter), ((s1 + .34, o + .47), (s1 + .28, o + .62), gutter), ((s1 + .28, o + .62), (s1 + .16, o + .64), gutter)): ribbon(b, path, a, c, mat, crease=60, lod=FINE, **k)
    ribbon(b, path, (s1, o + .26), (s1 + .33, o + .63), gutter, lod=(1,), tint=60, **k)
    b0 = reach - .62; ribbon(b, path, (b0, o + .39), (reach, o + .45), blade, tint=120, lod=MID, **k); ribbon(b, path, (reach, o + .50), (b0, o + .44), blade, lod=MID, **k); ribbon(b, path, (reach, o + .45), (reach, o + .50), blade, lod=FINE, tint=200, **k)
    ribbon(b, path[::-1], (-b0[::-1], o + .39), (-b0[::-1], o + .44), blade, lod=FINE, cut=cut[::-1])
    ribbon(b, path, (-.6, z), (s1, o + .26), soffit, across=True, tint=150, lod=FAR, **k); ribbon(b, path, (s1, o + .26), (reach, o + .45), blade, across=True, tint=90, lod=FAR, **k)                                                                                                          # from afar: one sheet below, one above
    if parapet is not None:
        ribbon(b, path, (s1 + .16, o + .64), (back, deck + .28), cover, tint=170, lod=MID, **k); ribbon(b, path, (reach, o + .5), (back, deck + .28), cover, tint=130, lod=FAR, **k)
        ribbon(b, path, (back, deck + .2), (back, parapet), board, **k); ribbon(b, path, (back, parapet), (back - .16, parapet), board, lod=MID, **k); ribbon(b, path[::-1], (.16 - back, deck - .05), (.16 - back, parapet), board, cut=cut[::-1], lod=MID)
        for h in (parapet - .2, parapet - .46, parapet - .72, parapet - .98, parapet - 1.24, parapet - 1.5): ribbon(b, path, (back + .006, h - .011), (back + .006, h + .011), "paint_charcoal", lod=FINE, **k)
        ends(b, path, [(0, z), (s1, o + .26), (s1 + .14, o + .18), (s1 + .31, o + .32), (s1 + .16, o + .64), (back, deck + .28), (back, z)], gutter, lod=MID, **k)
        ends(b, path, [(back - .16, deck), (back, deck + .2), (back, parapet), (back - .16, parapet)], board, lod=MID, **k); ends(b, path, [(0, z), (reach, o + .45), (back, deck + .28), (back, z)], gutter, lod=FAR, **k)
    else: ends(b, path, [(0, z), (s1, o + .26), (s1 + .14, o + .18), (s1 + .31, o + .32), (s1 + .16, o + .64), (0, o + .9)], gutter, lod=MID, **k)
    ends(b, path, [(b0, o + .39), (reach, o + .45), (reach, o + .50), (b0, o + .44)], blade, lod=MID, **k)
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(np.asarray(path, float), axis=0).T))]; piece = lambda u: min(max(int(np.searchsorted(L, u, "right")) - 1, 0), m - 1)
    def rib(p, r1, r2, r3, rot, i1=0.0):
        zi, zr = k1 * i1, lift + .225
        with b.at(*p, z, rot=rot, lod=FINE) as g:                                                        # -y points outward
            g.poly([(.032, -i1, zi - .035), (.032, -r1, zr), (-.032, -r1, zr), (-.032, -i1, zi - .035)], "metal_taupe", tint=70); g.poly([(-.032, -r1, zr), (-.032, -r1, zr + .045), (-.032, -i1, zi), (-.032, -i1, zi - .035)], "metal_taupe", tint=70); g.poly([(.032, -i1, zi), (.032, -r1, zr + .045), (.032, -r1, zr), (.032, -i1, zi - .035)], "metal_taupe", tint=70)
            if r2: g.box(-.05, .05, -r2 - .12, -r1 - .24, lift + .44, lift + .54, "metal_panel_light", skip="TBF"); g.quad((.012, -r2, lift + .386), (.012, -r3, lift + .446), (-.012, -r3, lift + .446), (-.012, -r2, lift + .386), "paint_umber")
    for u in axes: p0, n0 = path_at(path, u); i = piece(u); rib(p0, s1[i], b0[i], reach[i], math.degrees(math.atan2(n0[1], n0[0])) + 90, i0[i])
    for i in hips: a = np.asarray(path[i], float); c = off(path, s1, cut=cut)[i]; r = float(np.hypot(*(c - a))); rib(a, r, 0, 0, math.degrees(math.atan2(*(c - a)[::-1])) + 90)
    for u, d in spots:
        (x, y), n0 = path_at(off(path, d, cut=cut), u)
        with b.at(x, y, up(d) - .012, rot=math.degrees(math.atan2(n0[1], n0[0])) + 90, lod=FINE) as g: g.quad((-.07, .07, 0), (.07, .07, 0), (.07, -.07, .01), (-.07, -.07, .01), "paint_black")


def eave_shade(b, path, reach=3.07, *, z=45.45, lift=0.0, cut=(None, None)):
    """The edge of eave() for the shadow maps beyond some 45 m, four triangles a piece: the timber with its gutter, a gap, the blade. There the game lifts every point .55 m off its wall before it asks
    for the sun (src/world/buildings/material.ts, bSunShadow). So all this stands .45 m farther out and .1 m lower than it is: then the shade on the wall ends where it ends near by, and that on the ground, too"""
    o = z + lift; r = reach + .45
    for (a, za), (c, zc) in (((0, z + .02), (r - .90, o + .20)), ((r - .62, o + .34), (r, o + .35))):
        A, C = off(path, a, cut=cut), off(path, c, cut=cut); n = len(A); i = np.arange(n - 1)
        b.shadow(np.vstack([np.c_[A, np.full(n, za)], np.c_[C, np.full(n, zc)]]), np.r_[np.c_[i, i + 1, i + n + 1], np.c_[i, i + n + 1, i + n]])


def fence(b, path, z0, z1):
    """Walls for the far shadow maps, as thin as paper (casters are drawn from both sides)"""
    A = np.asarray([tuple(p) for p in path], float); n = len(A); i = np.arange(n - 1); b.shadow(np.vstack([np.c_[A, np.full(n, z0)], np.c_[A, np.full(n, z1)]]), np.r_[np.c_[i, i + 1, i + n + 1], np.c_[i, i + n + 1, i + n]])


def lid(b, ring, z):
    """A level sheet for the far shadow maps. A roof keeps its own height between the fences of its parapet: under a closed box as high as the parapet it would lie in the shade, seen from the air.
    Together with one below the ground it also tells the packer where the house is solid (tools/buildings/pack/occluder.mjs)"""
    P, I = prism_mesh([tuple(map(float, p)) for p in ring], z, z); n = len(P) // 2; b.shadow(P[:n], I[2 * n:2 * n + (len(I) - 2 * n) // 2])


RED = "paint_brickred"


def red_box(b, ring, top, z0=46.90, joints=(), *, roof=True, tint=235, lod=ALL, front=()):
    """Plant room in red shingles: dark upright joints every two axes, white roof behind a low edge. front = numbers of the walls that one sees from the road: they get more single shingles"""
    w = b.walls(ring, top, z0, RED, below=0, tint=tint); b.sweep(ring, Profile().by(.03).by(0, .07).to(0, .07), "paint_brickred", z=top - .05, closed=True, lod=FINE)
    if roof: b.poly([(*p, top - .5) for p in ring], "roof_membrane", tint=150); ribbon(b, ring, (0, top), (-.2, top), "paint_brickred", closed=True, lod=MID); ribbon(b, off(ring, -.2, closed=True)[::-1], (0, top - .5), (0, top), RED, closed=True, tint=60, lod=MID)
    for f in w:
        with f.on(0, 0, lod=FINE) as p:                                                                          # courses of the big flat shingles, 0.34 m, and single ones in another tone
            rnd = random.Random(f.i + int(abs(f.L) * 10)); r = 0; P, Q = [], {40: [], 235: []}
            while f.L > 1.2 and top - .12 - r * .34 > z0 + .1:
                z = top - .12 - r * .34; P.append([(.02, -.012, z), (f.L - .02, -.012, z), (f.L - .02, -.012, z + .022), (.02, -.012, z + .022)]); r += 1
                for _ in range(int(f.L / (15 if f.i in front else 30) + rnd.random())): u = (rnd.randrange(int((f.L - .5) / .3)) + .5 * (r % 2)) * .3 + .02; Q[rnd.choice((40, 40, 235))].append([(u, -.006, z - .34), (u + .3, -.006, z - .34), (u + .3, -.006, z), (u, -.006, z)])
            for qs, m, t in ((P, "roof_tile_flat", 0), (Q[40], RED, 0), (Q[235], "terracotta_red", 40)):
                if qs: V = np.array(qs).reshape(-1, 3); k = 4 * np.arange(len(qs))[:, None]; p.emit(V, np.vstack([k + [0, 1, 2], k + [0, 2, 3]]), np.broadcast_to([0, -1.0, 0], V.shape), V[:, [0, 2]], m, t, lod=FINE)
        for u in [u for i, u in joints if i == f.i]:
            with f.on(u, 0) as p: p.box(-.06, .06, -.02, .02, z0, top - .03, "paint_umber", skip="BTD", lod=FINE); p.quad((-.09, -.06, z0), (.09, -.06, z0), (.09, -.06, top - .03), (-.09, -.06, top - .03), "paint_umber", lod=(1,))
    return w


STOREY, GROUND = 4.2672, 20.80                              # both houses: 14 feet from floor to floor, level of the main floor


class _Storeys:
    """Stands in for the part a tall curtain wall is drawn into: gives every line of panes the floor and the number of the room it really belongs to. Without it the shader sees one room as high as
    the whole wall, and the same lamps are on in every storey"""
    def __init__(self, p, base): self.p, self.base = p, base
    def __getattr__(self, name): return getattr(self.p, name)
    def _k(self, z): return math.floor((z + self.base) / STOREY)
    def panes(self, X, Z, *a, **kw):
        k = self._k((Z[0] + Z[-1]) / 2)
        with self.p.at(floor=k * STOREY - self.base, room=k * 37 % 251): self.p.panes(X, Z, *a, **kw)
    def quad(self, a, b, c, d, mat, *rest, **kw):
        """Sheets of glass in the middle distance are cut at the floors"""
        z0, z1 = a[2], c[2]; f0 = math.floor((z0 + self.base) / STOREY); cuts = [z0, *(z for z in ((f0 + i) * STOREY - self.base for i in range(1, 9)) if z0 + .9 < z < z1 - .9), z1] if str(mat).startswith("glass") else [z0, z1]
        for e, g in zip(cuts[:-1], cuts[1:]):
            k = self._k((e + g) / 2)
            with self.p.at(floor=k * STOREY - self.base, room=k * 37 % 251): self.p.quad((*a[:2], e), (*b[:2], e), (*c[:2], g), (*d[:2], g), mat, *rest, **kw)


def glazing(f, op, u, v, *, storeys=True, low=None, rooms=None, **kw):
    """Puts a curtain wall that is plain glass from afar, one sheet or (storeys) one for each floor. low: lower edge of that sheet, if other panes hang below;
    rooms: [(length along the wall where it ends, see behind())] of the rooms behind a long band"""
    op.lod2 = False; w = op.w / 2; tall = op.h > 5.5; base = (v - GROUND + .3) % STOREY - .3
    if tall: fill = op.fill; op.fill = lambda p, mat: fill(_Storeys(p, base), mat); paint = op._paint_fill; op._paint_fill = lambda p, l, y: paint(_Storeys(p, base), l, y); kw.setdefault("floor", v)
    if rooms: cut = [(e - u, r) for e, r in rooms]; fill = op.fill; op.fill = lambda p, mat: fill(_Rooms(p, cut), mat); paint = op._paint_fill; op._paint_fill = lambda p, l, y: paint(_Rooms(p, cut), l, y); kw["room"] = 0
    f.put(op, u, v, **kw); cuts = [v, *(np.arange(v - base + STOREY, v + op.h - 1, STOREY) if tall and storeys else ()), v + op.h]
    cuts[0] = v if low is None else low
    for i, (a, c) in enumerate(zip(cuts[:-1], cuts[1:])):
        with f.on(0, 0) as p, p.at(floor=(v - base + i * STOREY) if tall and storeys else v, **(rooms[-1][1] if rooms else dict(use=op.use or "office", room=i * 37))) as g: g.quad((u - w, -.03, a), (u + w, -.03, a), (u + w, -.03, c), (u - w, -.03, c), op.glass, lod=FAR)


# ---- green glass with something pale right behind it: enamelled fields before floors and ceilings, cloth shades. The shader has such a thing, the painted "tube" of the glass bridges:
# v = 10 + a says how much light it gets, a room number above 191 that no lamp shines on it. The pane in front of it mirrors like its neighbours --------------------------------------
GREEN, TUBE, ENAMEL, CLOTH = "glass_curtain", 250, .3, .65


def enamel(p, x0, x1, z0, z1, y, k=ENAMEL, seed=200, up=0.0, lod=FINE):
    """k = share of the light that comes back from it: ENAMEL, 1 a cloth shade in the sun. up: height of this part above its floor, where the part is only built and set in place later"""
    a = min(np.linspace(-.99, .6, 160), key=lambda q: abs(.75 * math.sqrt(1 - q * q) + .65 * q - k)); v = 10 + a - up + p._floor
    p.emit([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2), (0, 2, 3)], [(0, -1, 0)] * 4, [(x0, v), (x1, v), (x1, v + .03), (x0, v + .03)], GREEN, tint=TUBE, seed=seed, lod=lod, uv_done=True)


class Enamel(Light):
    """A light of a window filled with an enamelled field"""
    def __init__(self, up=0.0, k=ENAMEL, seed=192): self.up, self.k, self.seed = up, k, seed
    def fine(self, p, x0, x1, z0, z1, y, c): enamel(p, x0, x1, z0, z1, y + .01, self.k, self.seed, self.up)
    def coarse(self, p, x0, x1, z0, z1, y, c): enamel(p, x0, x1, z0, z1, y, self.k, self.seed, self.up, lod=(1,))


class Shaded(Fixed):
    """A fixed light whose cloth shade hangs down to `foot` metres above its lower edge"""
    def __init__(self, foot, up=0.0, seed=20): super().__init__(stile=0); self.foot, self.up, self.seed = foot, up, seed
    def fine(self, p, x0, x1, z0, z1, y, c): super().fine(p, x0, x1, z0, z0 + self.foot, y, c); enamel(p, x0, x1, z0 + self.foot, z1, y + (.012 if p.flat else .03), CLOTH, self.seed, self.up)
    def coarse(self, p, x0, x1, z0, z1, y, c): super().coarse(p, x0, x1, z0, z0 + self.foot, y, c); enamel(p, x0, x1, z0 + self.foot, z1, y, CLOTH, self.seed, self.up, lod=(1,))


class Fields(Curtain):
    """A row of enamelled fields between the bars of a curtain wall"""
    paintable = False; up = 0.0
    def fill(self, p, mat):
        a, (w, o) = self.w / 2, self.cap; X = [-a, *(-a + self.w * np.asarray(self.cols if np.ndim(self.cols) else np.arange(1, self.cols) / self.cols)), a]
        for l in ALL: enamel(p, -a, a, 0, self.h, self.depth if l < 2 else 0, up=self.up, lod=(l,))
        for x in X: x = np.clip(x, -a + w / 2, a - w / 2); y = self.depth - o; p.quad((x - w / 2, y, 0), (x + w / 2, y, 0), (x + w / 2, y, self.h), (x - w / 2, y, self.h), self.mat, lod=FINE)
        p.box(-a, a, self.depth - o * .98, self.depth, 0, w, self.mat, skip="BLRD", lod=MID)      # the bar above it belongs to the panes there


class _Shut:
    """Stands in for the part a curtain wall is drawn into: enamelled fields instead of its panes"""
    def __init__(self, p): self.p = p
    def __getattr__(self, name): return getattr(self.p, name)
    def panes(self, X, Z, y, *a, **kw): enamel(self.p, X[0], X[-1], Z[0], Z[-1], y)
    def quad(self, a, b, c, d, mat, *rest, lod=ALL, **kw):
        if str(mat).startswith("glass"): enamel(self.p, a[0], b[0], a[2], c[2], a[1], lod=lod)
        else: self.p.quad(a, b, c, d, mat, *rest, lod=lod, **kw)


class Shut(Curtain):
    """A curtain wall that is closed with enamelled fields all over; to be put with floor= its own foot"""
    paintable = False
    def fill(self, p, mat): super().fill(_Shut(p), mat)


# What lies behind the windows: numbers of rooms that the dice of the shader (bInside in glass.glsl.ts) turn into 0 offices whose lamps never burn, 1 rooms with golden lamps that burn from morning
# until long after midnight, as on every photograph of these houses at dusk ("lobby" has the warmest light, and the green panes in the marble need it), 2 laboratories with such lamps, for the clearer
# glass of the ground floor; a blind hangs in none of them. Computed in single precision and in every order of rounding, as the numbers are very sensitive to it
BEHIND = (("office", (133, 171, 191, 213, 239, 2, 3, 11, 14, 67, 75, 85, 102, 127, 204, 209, 228)),
          ("lobby", (2, 12, 45, 88, 30, 121, 160, 58, 193, 219, 94, 37, 137, 77, 105, 248, 139, 65, 179, 199, 13, 152, 235)), ("lab", (24, 27, 54, 92, 102, 108, 122, 124, 172, 218, 228)))


def behind(kind, j, k=0):
    """Room behind the j-th window of the k-th storey, for put() and at(); kind: see BEHIND. Neighbours must differ, or the game makes one room of them"""
    use, ok = BEHIND[int(kind)]; return dict(use=use, room=ok[int(7 * int(j) + 10 * k) % len(ok)])


def tone(room, glow):
    """Seed of an enamelled field or a shade in a window of the room: with the number of the room it must come out below 128, where the lamps shine through, or above 191, where it stays dark"""
    return (0 if room < 128 else 128) if glow else (192 - (room & 192)) & 255


class _Rooms:
    """Stands in for the part a long band of windows is drawn into: one room after the other, cuts = [(x where it ends, what lies there: see behind())]"""
    def __init__(self, p, cuts): self.p, self.cuts = p, cuts
    def __getattr__(self, name): return getattr(self.p, name)
    def panes(self, X, Z, *a, **kw):
        i = 0; X = np.asarray(X, float)
        for x, r in self.cuts:
            j = int(np.argmin(abs(X - x))) if (x, r) != self.cuts[-1] else len(X) - 1
            if j > i:
                with self.p.at(**r): self.p.panes(X[i:j + 1], Z, *a, **kw)
                i = j
    def quad(self, a, b, c, d, mat, *rest, **kw):
        if not str(mat).startswith("glass"): self.p.quad(a, b, c, d, mat, *rest, **kw); return
        x0, x1 = a[0], b[0]; e = x0
        for x, r in self.cuts:
            g = min(x, x1) if (x, r) != self.cuts[-1] else x1
            if g > e + .05:
                with self.p.at(**r): self.p.quad((e, *a[1:]), (g, *b[1:]), (g, *c[1:]), (e, *d[1:]), mat, *rest, **kw)
                e = g


def text_blocks(p, x0, x1, z0, z1, n, mat, y0, y1, seed=3, tints=(105, 150), **kw):
    """A lintel or pier of n single stones next to each other, each with its own tone"""
    rnd = random.Random(seed); w = (x1 - x0) / n
    for i in range(n): p.box(x0 + i * w, x0 + (i + 1) * w, y0, y1, z0, z1, mat, tint=rnd.randint(*tints), lod=FINE, **kw)
    p.box(x0, x1, y0, y1, z0, z1, mat, tint=sum(tints) // 2, lod=COARSE, skip="B")


def slabs(p, rects, seed=1, *, y=0.0, mats=("marble_blush",), tones=(170, 250), back="paint_umber", gap=.005, lod=FINE):
    """Slabs of the pink Portuguese marble (u0, u1, z0, z1) side by side on the plane y, with thin dark joints. The two marbles are drawn in pieces of 1.60 m along u, each with veins and a tone of
    its own; every slab is cut out of one of them, so that no joint falls into it"""
    rnd = random.Random(seed); g = gap / 2
    for u0, u1, z0, z1 in rects:
        w, h = u1 - u0, z1 - z0; k = min(1, 1.52 / w); a, c = 1.6 * rnd.randrange(24) + .03 + rnd.random() * (1.54 - w * k), rnd.random() * 40; q = [(u0 + g, y, z0 + g), (u1 - g, y, z0 + g), (u1 - g, y, z1 - g), (u0 + g, y, z1 - g)]
        p.poly(q, rnd.choice(mats), uv=np.array([(a, c), (a + w * k, c), (a + w * k, c + h * k), (a, c + h * k)]) - p._uv, tint=rnd.randint(*tones), lod=lod)
        if back: p.quad((u0, y + .003, z0), (u1, y + .003, z0), (u1, y + .003, z1), (u0, y + .003, z1), back, lod=lod, tint=100)


# ---- outside: paving, steps between free lines, ramps, planting --------------------------------------------------------------------------------------------------
PAVE, STEP, PALE = "concrete_walk", "step_concrete", 128     # paving in the colour of the walks that the ground of the game draws


def flight(b, l0, r0, l1, r1, n, z0, z1, base, *, rails=(1, 1), h=.9):
    """n risers between free lines: l0 r0 = left and right end of the lowest one, l1 r1 = of the highest one; z0, z1 = level below and above. rails: a handrail at the left and at the right side"""
    A, C = [[lerp(p, q, i / max(n - 1, 1)) for i in range(n)] for p, q in ((l0, l1), (r0, r1))]; s = (z1 - z0) / n; Z = [z0 + s * i for i in range(n + 1)]
    for i, (a, c) in enumerate(zip(A, C)):
        b.quad((*a, Z[i] if i else base), (*c, Z[i] if i else base), (*c, Z[i + 1]), (*a, Z[i + 1]), STEP, lod=FINE, tint=112)
        if i + 1 < n: e, g, z = A[i + 1], C[i + 1], Z[i + 1]; b.quad((*a, z), (*c, z), (*g, z), (*e, z), STEP, lod=FINE, tint=150); b.quad((*e, base), (*a, base), (*a, z), (*e, z), STEP, lod=FINE, tint=112); b.quad((*c, base), (*g, base), (*g, z), (*c, z), STEP, lod=FINE, tint=112)
    u = (np.asarray(l0, float) - np.asarray(l1, float)) / max(n - 1, 1); lo, ro = np.asarray(l0, float) + u, np.asarray(r0, float) + u; b.quad((*lo, z0), (*ro, z0), (*r1, z1), (*l1, z1), STEP, lod=COARSE, tint=135); b.collide_quad((*lo, z0), (*ro, z0), (*r1, z1), (*l1, z1))
    b.collide_quad((*l1, base), (*lo, base), (*lo, z0), (*l1, z1)); b.collide_quad((*ro, base), (*r1, base), (*r1, z1), (*ro, z0))
    w = (np.asarray(r0, float) - np.asarray(l0, float)); w /= np.hypot(*w)
    for on, p, q, d in ((rails[0], lo, l1, w * .12), (rails[1], ro, r1, -w * .3)):
        if on: rail(b, [(*(p + d), z0), (*(np.asarray(q, float) + d), z1), (*(np.asarray(q, float) + d - u), z1)], h=h)


def rail(b, foot, h=.9, step=1.75, low=True):
    """Steel handrail along foot points: round rail, thin lower rail, square posts"""
    P = np.array(foot, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; at = lambda s: np.array([np.interp(s, L, P[:, k]) for k in range(3)])
    b.pipe(P + [0, 0, h], .024, "aluminium", n=(5, 0, 0), lod=FINE)
    if low: b.pipe(P + [0, 0, .3], .012, "aluminium", n=(3, 0, 0), lod=FINE)
    for s in np.linspace(.03, L[-1] - .03, max(2, round(L[-1] / step) + 1)): x, y, z = at(s); b.box(x - .019, x + .019, y - .019, y + .019, z - .05, z + h - .01, "aluminium", skip="TD", lod=FINE)


def lerp(a, c, t): return np.asarray(a, float) + (np.asarray(c, float) - np.asarray(a, float)) * t


def way(b, right, left, base, *, mat=PAVE):
    """A sloping walk between two lines of points (x, y, z), right and left hand going up; its sides run down to `base`"""
    R, L_ = np.array(right, float), np.array(left, float)
    for a, c, e, g in zip(R[:-1], R[1:], L_[1:], L_[:-1]):
        b.tris(np.array([a, c, e, g]), [[0, 1, 2], [0, 2, 3]], mat, uv=np.array([a, c, e, g])[:, :2], tint=PALE); b.collide_quad(a, c, e, g)
        for p, q in ((a, c), (e, g)): k = (*p[:2], base), (*q[:2], base), (*q[:2], q[2]), (*p[:2], p[2]); b.quad(*k, STEP, tint=135, lod=MID); b.collide_quad(*k)


def pave(b, ring, z, base, *, mat=PAVE, holes=(), skirt=None, tint=PALE, lod=ALL, collide=True):
    """Paving at the height z (a number, or a function of x and y that is flat over the ring) with sides that run on under the ground. skirt: numbers of the edges that get one (default all)"""
    f = z if callable(z) else lambda x, y: z; ring = [tuple(map(float, p)) for p in ring]; up = lambda r: [(x, y, f(x, y)) for x, y in r]; b.poly(up(ring), mat, holes=[up(h) for h in holes], lod=lod, tint=tint)
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        if skirt is None or i in skirt:
            k = (*p, base), (*q, base), (*q, f(*q)), (*p, f(*p)); b.quad(*k, STEP, tint=135, lod=MID if lod == ALL else lod)
            if collide: b.collide_quad(*k)                                                                 # nobody walks in under it where the ground lies too low
    if collide: P, I = _tris(ring); b.collide(np.array([(x, y, f(x, y)) for x, y in P]), I)


def joints(b, free, z, d, step, *, w=.012, lift=.004, piece=None, at=None):
    """Sawn joints in a paved area (shapely polygon): two families of lines, along and across the direction d (degrees). piece: longest straight piece on a floor that bends; at: the area whose lines
    these ones carry on"""
    from shapely.geometry import LineString
    t = np.array([math.cos(math.radians(d)), math.sin(math.radians(d))]); n = np.array([-t[1], t[0]]); f = z if callable(z) else lambda x, y: z; c = np.array((at or free).centroid.coords[0])
    for u, v in ((t, n), (n, t)):
        for i in range(-40, 41):
            g = free.intersection(LineString([c + v * i * step - u * 90, c + v * i * step + u * 90]))
            for l in getattr(g, "geoms", [g]):
                if l.length < (.6 if piece is None else .2): continue
                k = 1 if piece is None else math.ceil(l.length / piece); L = [np.array(l.interpolate(m / k, normalized=True).coords[0]) for m in range(k + 1)]
                for a, e in zip(L[:-1], L[1:]): q = v * w / 2; r = [a - q, e - q, e + q, a + q]; r = r if (e - a)[0] * v[1] - (e - a)[1] * v[0] > 0 else r[::-1]; b.quad(*[(*p, f(*p) + lift) for p in r], "metal_pewter", tint=90, lod=FINE)


def _tris(shape):
    """Plan triangles of a ring or a shapely polygon, all counter-clockwise: points, indices"""
    import shapely
    from shapely.geometry import Polygon
    g = Polygon(shape).buffer(0) if isinstance(shape, (list, np.ndarray)) else shape; P, I = [], []
    for t in shapely.constrained_delaunay_triangles(g).geoms:
        c = np.array(t.exterior.coords)[:3]; (a, d), (e, h) = c[1] - c[0], c[2] - c[0]; c = c if a * h - d * e > 0 else c[::-1]; I.append([len(P), len(P) + 1, len(P) + 2]); P += [tuple(q) for q in c]
    return P, I


def bed(b, ring, z, rise=.25, *, tufts=0, seed=1, inset=.7, mat="mulch_bark", tint=None, tall=.75, gap=.95, fern=0.0):
    """Planting bed: shredded bark heaped up toward the middle, with day lilies and iris in even rows (tufts = how many at most). One walks on the heap, not through it"""
    import shapely
    from shapely.geometry import Polygon, Point
    f = z if callable(z) else lambda x, y: z; q = Polygon(ring).buffer(0); q = max(getattr(q, "geoms", [q]), key=lambda g: g.area); inner = q.buffer(-inset, join_style=2).simplify(.12); parts = [g for g in getattr(inner, "geoms", [inner]) if g.area > .8]
    top = lambda x, y: f(x, y) + rise * min(1.0, q.exterior.distance(Point(x, y)) / inset) ** .7; P, I = [], []
    for g in ([q.difference(shapely.unary_union(parts)), *parts] if parts else [q]):
        for part in getattr(g, "geoms", [g]):
            if part.geom_type == "Polygon" and part.area > .01: a, t = _tris(part); I += [[k + len(P) for k in u] for u in t]; P += [(x, y, top(x, y)) for x, y in a]
    P = np.array(P); b.collide(P, I); b.tris(P, I, mat, crease=60, uv=P[:, :2], lod=FINE, tint=tint); [b.tris(np.array([(x, y, f(x, y) + .06) for x, y in a]), t, mat, uv=np.array(a), lod=l, tint=tint) for l, (a, t) in (((1,), _tris(q.simplify(.45))), (FAR, _tris(q.simplify(.7))))]
    if tufts: lilies(b, q.buffer(-.24), top, tufts, seed, tall, gap, fern)


SUNNY, SHADY = (91, 31, 208, 46, 232, 15, 183, 76, 173, 97, 120, 211, 53), (135, 136, 248, 17, 24, 229, 87, 126)       # seeds whose random tone is light, and middling ones (cell 0, 0 of the pattern)


def lilies(b, area, top, n, seed=1, tall=.75, gap=.95, fern=0.0):
    """Low planting as photograph 027 shows it: day lilies in even rows, `gap` metres apart, their straps bending over; iris, upright and closer together, where the slow noise is above `tall`
    (or where tall(x, y) says so); fern: share of small ferns. Every leaf is drawn from the side one sees it from; the normals point to the sky: leaves let the light through"""
    from shapely.geometry import Point
    rnd = random.Random(seed); x0, y0, x1, y1 = area.bounds; C = []; Z = np.array([0, 0, 1.0]); P, N, T, I = [], [], [], []; iris = tall if callable(tall) else lambda x, y: math.sin(x * .8 + seed) + math.sin(y * 1.1 + 2 * seed) > 2 * tall
    for up, g in ((False, gap), (True, gap * .72)):
        for r in range(int((y1 - y0) / (g * .866)) + 2):
            for c in range(int((x1 - x0) / g) + 2):
                q = x0 + (c + .5 * (r % 2)) * g + rnd.uniform(-.13, .13) * g, y0 + r * g * .866 + rnd.uniform(-.13, .13) * g
                if iris(*q) == up and area.contains(Point(q)): C.append((*q, up))
    if len(C) > n: rnd.shuffle(C); C = C[:n]
    def strap(o, a, e, l, w, tone, outer, arch):
        """One leaf from o in the direction a, rising at e: a long thin triangle, or two that bend over at the tip"""
        r = np.array([math.cos(a), math.sin(a), 0]); t = np.array([-r[1], r[0], 0]) * w; d = r * math.cos(e) + Z * math.sin(e); q = r * (.5 if outer else -.2) + Z; q = q / np.linalg.norm(q); j = len(P)
        if arch: m = o + d * l * .6; k = o + r * l * math.cos(e) * 1.5 + Z * l * math.sin(e) * .74; V = [o, m + t, k, m - t]; T3 = [[0, 1, 2], [0, 2, 3]]
        else: V = [o + t, o + d * l, o - t]; T3 = [[0, 1, 2]]
        P.extend(V); I.extend([[j + c for c in (f if outer else f[::-1])] for f in T3]); N.extend([q] * len(V)); T.extend([rnd.choice(SUNNY if rnd.random() < tone else SHADY)] * len(V))
    for x, y, up in C:
        k = rnd.uniform(.85, 1.2); tone = rnd.uniform(.5, .95); a0 = rnd.uniform(0, 6.28); o0 = np.array([x, y, top(x, y) - .02]); small = not up and rnd.random() < fern; U = lambda a, c: math.radians(rnd.uniform(a, c))
        if small:                                                                                               # a fern: short broad fronds that lie out flat
            for i in range(6): a = a0 + i * 1.047 + rnd.uniform(-.2, .2); strap(o0, a, U(28, 50), rnd.uniform(.26, .36) * k, .045, tone, False, True)
        elif up:                                                                                                # iris: a fan of upright blades
            for i in range(6): a = a0 + i * 2.4; strap(o0 + [.06 * math.cos(a), .06 * math.sin(a), 0], a, U(76, 88), rnd.uniform(.52, .72) * k, rnd.uniform(.013, .018), tone - .1, True, False)
        else:
            for i in range(5): a = a0 + i * 2.4 + rnd.uniform(-.3, .3); strap(o0 + [.05 * math.cos(a), .05 * math.sin(a), 0], a, U(56, 78), rnd.uniform(.42, .58) * k, rnd.uniform(.012, .017), tone - .15, True, i % 2 == 0)      # straps leaning out, seen from their outer side
            for i in range(2): a = a0 + (i + .4) * 3.1416 + rnd.uniform(-.5, .5); strap(o0 + [.03 * math.cos(a), .03 * math.sin(a), .02], a, U(34, 56), rnd.uniform(.36, .5) * k, rnd.uniform(.012, .016), tone + .2, False, True)      # low ones, seen from above
    if P: P = np.array(P); b.emit(P, np.array(I), np.array(N), np.clip((P[:, :2] + [30, 0]) * .5, .5, 49), "leaf_green", 255, np.array(T), lod=FINE)


# where the tables of the court stand: x, y, directions of the chairs (photographs 022, 027, 046 and the aerials of June 2024). The script of Building I draws them, that of Building II has no triangles left
TABLES = ((7.4, 46.2, (20, 200)), (3.5, 45.1, (60, 170, 300)), (5.3, 42.8, (10, 130, 250)), (9.2, 41.4, (80, 200)), (8.9, 37.6, (30, 150, 270)), (.3, 39.0, (0, 180)), (-6.1, 42.1, (100, 280)), (15.6, 46.2, (40, 220)), (14.6, 49.6, (150, 330)))
FALL = lambda x, y: GROUND - .0078 * max(0.0, .5 * x + .87 * y - 36)                                                # the court falls a little to the north-east
# its paving ends along the big bed in the east and, at both ends of that bed, straight across the walk; there it lies on the ground
RUNOUT = [(21.4, 41.22), (21.3, 47.2), (21.0, 48.1), (20.7, 47.9), (20.3, 47.9), (19.8, 48.6), (19.1, 50.1), (18.6, 51.8), (18.4, 52.4), (18.3, 53.4), (18.3, 54.8), (18.6, 55.8), (19.1, 56.7), (20.0, 57.8), (20.9, 58.4), (21.7, 58.6), (22.4, 58.7), (22.4, 62.9), (21.25, 63.1)]


def walk_low(x, y):
    """How far the walk round the big bed lies below the plane of the court (fitted to the heights of the ground order, 87 nodes, 2.5 cm)"""
    u, v = x - 21.0, y - 52.0; return .059247 + .006151 * u + .01188 * v + .001419 * u * u + .002813 * u * v - .000233 * v * v - 8.9e-05 * v ** 3


def court_floor(x, y):
    """Paving of the court: the measured plane, running out onto the walk over the last 2.4 m"""
    from shapely.geometry import LineString, Point
    d = LineString(RUNOUT).distance(Point(x, y)); t = min(max(1 - d / 2.4, 0), 1); return FALL(x, y) - (walk_low(x, y) - .016) * t * t * (3 - 2 * t)


def _shell(cells=28, seed=3):
    """The open-work shell of the chairs in the court: a seat with arms and back in one piece, a web of branches between a smooth rim (photograph 027, high resolution). Points, normals, triangles,
    and the points of the rim. The sitter looks along -y"""
    from scipy.interpolate import PchipInterpolator
    from scipy.spatial import Voronoi
    from shapely.geometry import LineString, box as rect
    v = [0, .13, .3, .44, .58, .74, 1.0]; mid = PchipInterpolator(v, [(-.245, .435), (-.14, .425), (.04, .415), (.17, .43), (.255, .515), (.30, .65), (.345, .825)]); rim = PchipInterpolator(v, [(.215, -.25, .45), (.285, -.20, .575), (.305, -.04, .655), (.30, .10, .685), (.285, .21, .72), (.25, .285, .775), (.165, .34, .825)])
    def at(u, t): a = abs(u); m, r = mid(t), rim(t); w = 1 - math.cos(a * math.pi / 2); return np.array([math.copysign(r[0] * math.sin(a * math.pi / 2) ** .85, u) if a > 1e-9 else 0.0, m[0] + (r[1] - m[0]) * w, m[1] + (r[2] - m[1]) * w])
    A, B = .40, .92; rnd = random.Random(seed); g = math.sqrt(2 * A * B / cells / .866); S = []                        # the shell unrolled: 2A wide, B long
    for r in range(int(B / (g * .866)) + 2):
        for c in range(int(2 * A / g) + 2):
            q = -A + (c + .5 * (r % 2)) * g + rnd.uniform(-.27, .27) * g, (r + .35) * g * .866 + rnd.uniform(-.27, .27) * g
            if abs(q[0]) < A - .02 and .02 < q[1] < B - .02: S.append(q)
    S = np.array(S); M = np.vstack([S, S * [-1, 1] + [2 * A, 0], S * [-1, 1] - [2 * A, 0], S * [1, -1], S * [1, -1] + [0, 2 * B]]); W = Voronoi(M); D = rect(-A, 0, A, B); V, N, I = [], [], []; hub = np.array([0, .02, .95])
    def both(q, o):
        n = np.cross(q[1] - q[0], q[2] - q[0]); n = n / np.linalg.norm(n); n = n if n @ o > 0 else -n
        for sg in (1, -1):                                                                                  # both sides, 5 mm apart, each with its own light
            j = len(V); f = [[0, 1, 2], [0, 2, 3]][:len(q) - 2]; f = f if np.cross(q[1] - q[0], q[2] - q[0]) @ (n * sg) > 0 else [k[::-1] for k in f]; m = n * sg + [0, 0, .6]; V.extend(p0 + n * sg * .0025 for p0 in q); N.extend([m / np.linalg.norm(m)] * len(q)); I.extend([j + i for i in k] for k in f)
    for a, c in W.ridge_vertices:
        if a < 0 or c < 0: continue
        l = LineString([W.vertices[a], W.vertices[c]]).intersection(D)
        if l.geom_type != "LineString" or l.length < .012: continue
        (ua, ta), (uc, tc) = l.coords[0], l.coords[-1]
        if max(abs(ua + uc) / 2 / A, abs(ta + tc - B) / B) > .985: continue                                    # an edge that lies on the rim
        (ua, ta), (uc, tc) = ((ua, ta), (uc, tc)) if rnd.random() < .5 else ((uc, tc), (ua, ta)); p, q = at(ua / A, ta / B), at(uc / A, tc / B); o = (p + q) / 2 - hub; t = np.cross(q - p, o); t *= .0125 / np.linalg.norm(t); both([p - t, q, p + t], o)
    R = [at(1, t) for t in (0, .13, .3, .46, .64, .82)] + [at(u, 1) for u in (1, .6, 0, -.6)] + [at(-1, t) for t in (1, .82, .64, .46, .3, .13)] + [at(u, 0) for u in (-1, -.45, .45)]
    return np.array(V), np.array(N), np.array(I), np.array(R), at


SHELL = None


def cafe(b, x, y, z, chairs, seed=0):
    """Round table on a column with four toes, and the open-work shell chairs of the court; from further away the shells are closed"""
    global SHELL
    SHELL = SHELL or _shell(); V, N, I, R, at = SHELL; M = "paint_bluegrey"
    with b.at(x, y, z) as p:
        p.revolve(turned((.44, .724), (.455, .735), (.45, .752), (.0, .754)), M, n=(14, 7, 0), caps=False, tint=95, lod=MID); p.revolve(turned((.05, .03), (.036, .72)), "metal_pewter", n=(6, 3, 0), caps=False, lod=MID)
        for k in range(4):
            with p.at(0, 0, 0, rot=45 + 90 * k, lod=FINE) as q: q.box(.03, .33, -.02, .02, .012, .04, "metal_pewter", skip="LD", bevel=0)
    F = [[at(u, t) for u in (-1, -.4, .4, 1)] for t in (0, .42, 1)]
    for a in chairs:
        t = math.radians(a); r = .80
        with b.at(x + r * math.cos(t), y + r * math.sin(t), z, rot=a - 90) as p:                                         # the sitter looks along -y, to the table
            p.emit(V, I, N, V[:, :2] + V[:, 2:], M, 90, lod=FINE); p.pipe(np.vstack([R, R[:1]]), .0115, M, n=(3, 0, 0), caps=False, lod=FINE)
            for sx in (-1, 1):
                for sy, e in ((-.17, -.255), (.13, .245)): p.pipe([(sx * .16, sy, .425), (sx * .255, e, 0)], .0115, M, n=(3, 0, 0), caps=False, lod=FINE)
            for i in range(2):
                for j in range(3): q = [F[i][j], F[i][j + 1], F[i + 1][j + 1], F[i + 1][j]]; p.poly(q, "metal_pewter", lod=(1,), tint=170); p.poly(q[::-1], "metal_pewter", lod=(1,), tint=170)


def unseen(b, reach=1.5):
    """Takes the triangles out of the near level that nobody can see: from points 2.5 cm apart every ray that leaves their front ends at something solid within `reach` metres (faces between two boards, behind a frame, under a coping).
    Runs when the walls have been turned into triangles, before the light is baked"""
    from kit._fast import bvh_build, ray_hits
    from kit.mesh import GLASS as clear, Geo
    finish = b.finish
    def done():
        finish(); P, N, T, E, I = b.geo[0].arrays(); t = P[I]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(n, axis=1); ok = a > 1e-9; n = n / np.maximum(a, 1e-12)[:, None]; S = t[ok & ~np.isin(E[I[:, 0], 0], sorted(clear))]; V0, E1, E2 = S[:, 0], S[:, 1] - S[:, 0], S[:, 2] - S[:, 0]; tree = bvh_build(S[:, 0], S[:, 1], S[:, 2])
        i = np.arange(48); r = np.sqrt((i + .5) / 48); w = i * 2.399963; D = np.c_[np.cos(w) * r, np.sin(w) * r, np.sqrt(1 - r * r) + .02]; ux = np.cross(np.where(np.abs(n[:, 2:]) < .9, [[0, 0, 1.0]], [[1.0, 0, 0]]), n); ux /= np.maximum(np.linalg.norm(ux, axis=1), 1e-12)[:, None]; uy = np.cross(n, ux); seen = ~ok
        for c in ((1 / 3, 1 / 3, 1 / 3), (.8, .1, .1), (.1, .8, .1), (.1, .1, .8), (.45, .45, .1), (.1, .45, .45), (.45, .1, .45), (.94, .03, .03), (.03, .94, .03), (.03, .03, .94)):
            k = np.flatnonzero(~seen)
            if not len(k): break
            o = (t[k] * np.array(c)[None, :, None]).sum(1) + n[k] * .004; d = D[None, :, :1] * ux[k][:, None] + D[None, :, 1:2] * uy[k][:, None] + D[None, :, 2:] * n[k][:, None]; d /= np.linalg.norm(d, axis=2)[..., None]; h, _ = ray_hits(np.repeat(o, 48, 0), d.reshape(-1, 3), np.full(len(k) * 48, reach), V0, E1, E2, *tree); seen[k[(h.reshape(len(k), 48) >= reach - 1e-6).any(1)]] = True
        for j in np.flatnonzero(~seen):                                                                         # what is left once more, at points 2.5 cm apart: a hand's breadth between two blocks is enough to look into the house
            q = t[j]; e = np.linalg.norm(np.roll(q, -1, 0) - q, axis=1); k = int(e.argmax()); q = np.roll(q, -k, 0); L = e[k]; u = (q[1] - q[0]) / L; w = q[2] - q[0]; c = w @ u; v = w - u * c; h = np.linalg.norm(v); v = v / max(h, 1e-9); o = []
            for m in range(max(1, math.ceil(h / .025))):
                y = (m + .5) / max(1, math.ceil(h / .025)); x0, x1 = c * y, L + (c - L) * y; r = max(1, math.ceil((x1 - x0) / .025)); o.append(q[0] + u * (x0 + (x1 - x0) * (np.arange(r) + .5) / r)[:, None] + v * h * y)
            o = np.vstack(o) + n[j] * .004; d = D[::2, :1] * ux[j] + D[::2, 1:2] * uy[j] + D[::2, 2:] * n[j]; d /= np.linalg.norm(d, axis=1)[:, None]; z, _ = ray_hits(np.repeat(o, len(d), 0), np.tile(d, (len(o), 1)), np.full(len(o) * len(d), reach), V0, E1, E2, *tree); seen[j] = bool((z >= reach - 1e-6).any())
        g = Geo(); u, inv = np.unique(I[seen], return_inverse=True); g.add(P[u], N[u], T[u], E[u], inv.reshape(-1, 3)); b.geo[0] = g; print(f"  {b.slug}: {int((~seen).sum())} triangles that nobody can see left out")
    b.finish = done


def lamp(b, x, y, z, h=4.1):
    """Post light of the terrace: a slim dark mast with a flat disc"""
    with b.at(x, y, z) as p:
        p.revolve(turned((.11, 0), (.11, .06), (.055, .08), (.045, h - .3), (.05, h - .12)), "paint_charcoal", n=(8, 0, 0), caps=False); p.box(-.05, .05, -.05, .05, 0, h - .1, "paint_charcoal", skip="TD", lod=(1,)); p.revolve(turned((.06, h - .14), (.42, h - .06), (.42, h - .02), (.0, h + .02)), "paint_charcoal", n=(16, 0, 0), caps=False); p.poly([(.34 * math.cos(t), .34 * math.sin(t), h - .072) for t in np.linspace(0, -2 * math.pi, 9)[:-1]], "lamp_cool", lod=FINE)
    b.mark("light", x, y, z + h - .1, light="walk")
