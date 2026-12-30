"""Shared by the four science buildings of 2001 to 2015 (Math & Science, Emerson, Atwood, PAIS). Starts with _, so build_all.py leaves it out."""
import copy, os, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures"))
import layout
from kit import Opening, FINE, FAR
from kit.mesh import mat_id


def line(p, x0, x1, z, y=-.008, h=.006, mat="bronze_dark", tint=None): """Level joint on a wall."""; p.quad((x0, y, z - h), (x1, y, z - h), (x1, y, z + h), (x0, y, z + h), mat, tint=tint, lod=FINE)
def rise(p, x, z0, z1, y=-.0085, w=.006, mat="bronze_dark", tint=None): """Upright joint."""; p.quad((x - w, y, z0), (x + w, y, z0), (x + w, y, z1), (x - w, y, z1), mat, tint=tint, lod=FINE)


def rebate(p, xs, y, h):
    """Dark strips behind the gaps between the leaves of a door, so that no daylight shines through the building. y: the back of the leaves (kit's Door: depth + .053)."""
    for x in xs: p.quad((x - .03, y, 0), (x + .03, y, 0), (x + .03, y, h), (x - .03, y, h), "paint_charcoal", lod=FINE)


def leaf(p, x0, x1, z0, z1, y, mat, mid=None, stile=.11, foot=.25, pull=None, g="glass_window", low=None, bar=.10, grip=(.80, 1.30), lock=None, pm="aluminium"):
    """One glazed door leaf between x0 and x1; mid: height of a rail; pull: side (-1, 1) of a long upright handle; low: material of a closed lower field; bar: height of the rail; grip: foot and top of the handle; lock: height of a round lock; pm: material of handle and lock."""
    yb = y + .045; p.frame(x0 + .004, x1 - .004, z0 + .01, z1 - .004, (stile, stile, foot, stile), y - .012, yb, mat, lod=FINE); zs = [z0 + foot + .01, z1 - stile - .004]; Z = [zs[0], *([mid - bar / 2, mid + bar / 2] if mid else []), zs[1]]
    if mid: p.mbar(x0 + stile, mid, x1 - stile, mid, bar, y - .010, yb, mat)
    for a, c in ((x0 - .02, x0 + .04), (x1 - .04, x1 + .02)): p.quad((a, yb + .003, z0), (c, yb + .003, z0), (c, yb + .003, z1 + .03), (a, yb + .003, z1 + .03), "paint_charcoal", lod=FINE)     # dark rebate: no daylight through the gap beside the leaf
    for i, (a, c) in enumerate(zip(Z[::2], Z[1::2])): p.panes((x0 + stile, x1 - stile), (a, c), y + .02, low if low and i == 0 else g)
    p.quad((x0 + .02, y + .008, z0 + .02), (x1 - .02, y + .008, z0 + .02), (x1 - .02, y + .008, z1 - .02), (x0 + .02, y + .008, z1 - .02), mat, lod=(1,)); p.quad((x0 + stile, y - .020, zs[0]), (x1 - stile, y - .020, zs[0]), (x1 - stile, y - .020, zs[1]), (x0 + stile, y - .020, zs[1]), g, lod=(1,))
    if pull:
        x = x1 - .055 if pull > 0 else x0 + .055; g0, g1 = grip; e = min(.06, (g1 - g0) * .08); p.pipe([(x, y - .075, z0 + g0), (x, y - .075, z0 + g1)], .014, pm, n=(8, 0, 0), lod=FINE)
        if lock: p.pipe([(x, y - .012, z0 + lock), (x, y - .030, z0 + lock)], .026, pm, n=(12, 0, 0), lod=FINE)
        for z in (g0 + e, g1 - e): p.pipe([(x, y - .012, z0 + z), (x, y - .075, z0 + z)], .009, pm, n=(6, 0, 0), caps=False, lod=FINE)


class Glaz(Opening):
    """Storey-high glazing. cols: uprights as x or (x, width); rows: bars across; extra: {column: [heights]} further bars; gone: {(column, row)} left open for doors drawn in more(). d: how far the bars stand out of the glass; rd: the same for the rails, as a part of d; back: width of the dark inner upright that shows through the glass on both sides of a bar; rh: height of the bars across; rails: (material, tint) of the rails; side: (material, tint) of the cheeks of the uprights."""
    eased = False; slack = .04
    def __init__(self, w, h, cols=(), rows=(), extra=None, edge=(.045, .045), rail=(.05, .05), bar=.075, d=.055, mat="paint_grey", tint=122, glass="glass_curtain", gone=(), rd=.62, back=0, rails=None, side=None, rh=.06, **k):
        self.cols, self.rows, self.xb, self.edge, self.rail, self.bar, self.d, self.fm, self.ft, self.glass, self.gone, self.rd, self.back, self.rm, self.side, self.rh = cols, rows, extra or {}, edge, rail, bar, d, mat, tint, glass, gone, rd, back, rails or (mat, tint), side, rh; super().__init__(w, h, **{"depth": .07, "use": "lobby", **k})
    def cells(self):
        a, h = self.w / 2, self.h; X = [-a, *[c[0] if isinstance(c, tuple) else c for c in self.cols], a]; Z = [0, *self.rows, h]
        for i, (x0, x1) in enumerate(zip(X, X[1:])):
            for j, (z0, z1) in enumerate(zip(Z, Z[1:])):
                if (i, j) in self.gone: continue
                q = [z0, *[z for z in self.xb.get(i, ()) if z0 < z < z1], z1]
                for r0, r1 in zip(q, q[1:]): yield x0, x1, r0, r1
    def fill(self, p, mat):
        a, h, y, m, d = self.w / 2, self.h, self.depth, self.fm, self.d; yb = y + .035; keep, p._tint = p._tint, self.ft; X = [(-a, 2 * self.edge[0]), *[c if isinstance(c, tuple) else (c, self.bar) for c in self.cols], (a, 2 * self.edge[1])]; n = len(X) - 1; hole = [(X[i][0], X[i + 1][0]) for i, j in self.gone if j == 0]
        for i, (x, w) in enumerate(X):
            if w > .004:
                x0, x1 = (x, x + w / 2) if i == 0 else (x - w / 2, x) if i == n else (x - w / 2, x + w / 2); no = "BTD" + ("L" if i == 0 else "R" if i == n else "")
                if self.side: p.quad((x0, y - d, 0), (x1, y - d, 0), (x1, y - d, h), (x0, y - d, h), m, lod=FINE); p.box(x0, x1, y - d, yb, 0, h, self.side[0], tint=self.side[1], skip=no + "F", bevel=0, lod=FINE)
                else: p.box(x0, x1, y - d, yb, 0, h, m, skip=no, lod=FINE)
        if self.back:
            for x, w in X[1:-1]: p.quad((x - self.back / 2, y - .006, 0), (x + self.back / 2, y - .006, 0), (x + self.back / 2, y - .006, h), (x - self.back / 2, y - .006, h), "bronze_dark", lod=FINE)
        for z0, z1 in [(0, self.rail[0]), *[(z - self.rh / 2, z + self.rh / 2) for z in self.rows], (h - self.rail[1], h)]:
            if z1 - z0 < .01: continue
            R = [(-a, a)] if z0 > .01 or not hole else [(u, v) for u, v in ((-a, hole[0][0]), (hole[-1][1], a)) if v - u > .02]
            for u, v in R: p.box(u, v, y - d * self.rd, yb, z0, z1, self.rm[0], tint=self.rm[1], skip="BLR" + ("D" if z0 < .01 else "") + ("T" if z1 > h - .01 else ""), lod=FINE)
        for c, zs in self.xb.items():
            for z in zs: p.box(X[c][0], X[c + 1][0], y - d * self.rd, yb, z - self.rh / 2, z + self.rh / 2, self.rm[0], tint=self.rm[1], skip="BLR", lod=FINE)
        for x0, x1, z0, z1 in self.cells(): p.panes((x0, x1), (z0, z1), y + .012, self.glass); p.quad((x0 + .035, y, z0 + .03), (x1 - .035, y, z0 + .03), (x1 - .035, y, z1 - .03), (x0 + .035, y, z1 - .03), self.glass, lod=(1,))
        p.quad((-a, yb, 0), (a, yb, 0), (a, yb, h), (-a, yb, h), m, lod=(1,)); p.quad((-a, 0, 0), (a, 0, 0), (a, 0, h), (-a, 0, h), self.glass, lod=FAR); self.more(p); p._tint = keep
    def more(self, p): pass


def rosy(b, mat="marble_pink"):
    """Call it last in build(): after the walls are drawn, every piece of pink marble is moved to a pink place of the pattern."""
    done = b.finish
    def finish(): done(); _rosy(b, mat)
    b.finish = finish


def _rosy(b, mat):
    """The pink marble of these buildings has no pale pieces, but a quarter of the pieces in the wall pattern are. Every stone gets a pink piece of its own that is long
    enough for it; long mouldings move to a stretch of the pattern without pale pieces."""
    W = layout.panels(19, (16, 16), 15, 10, 20); W.pack(); rows = [r for r in W.rows if r[4] >> 3 >= 2]; pale = np.ones((layout.NY, layout.NX), bool)
    for x, y, w, h, _, _ in rows:
        for j in range(h + 1): pale[(y + j) % layout.NY, np.arange(x, x + w + 1) % layout.NX] = False
    R = np.array([(x, y, w + 1, h + 1) for x, y, w, h, _, _ in rows]) * .1; rng = np.random.default_rng(5); order = np.c_[rng.permutation(np.repeat(np.arange(layout.NX), 16))[:6000], rng.integers(0, layout.NY, 6000)]
    for g in b.geo:
        P, N, T, E, I = g.arrays(); F = I[E[I[:, 0], 0] == mat_id(mat)] if len(I) else I
        if not len(F): continue
        T = T.astype(float).copy(); used = np.unique(F); key = np.round(np.c_[P[used], T[used]] * 1e3).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.reshape(-1); at = -np.ones(len(P), np.int64); at[used] = inv; G = at[F]; n = inv.max() + 1
        lab = connected_components(coo_matrix((np.ones(2 * len(G)), (np.r_[G[:, 0], G[:, 1]], np.r_[G[:, 1], G[:, 2]])), (n, n)), directed=False)[1]; lf = lab[G[:, 0]]; lv = lab[inv]
        for c in range(lab.max() + 1):
            v = used[lv == c]; f = F[lf == c]; off = np.floor(E[v[0], 2] / 255 * 32) * .8; t = T[v] + (off, 0); lo, hi = t.min(0), t.max(0); d = hi - lo; h = int(abs(P[v].mean(0) @ (173.1, 311.7, 97.3)) * 4)
            fit = R[(R[:, 2] > d[0] + .03) & (R[:, 3] > d[1] + .03)]
            if len(fit): r = fit[h % len(fit)]; T[v] += r[:2] + (r[2:] - d) * (.5, .5) - lo; continue
            A, B, C = (T[f[:, k]] + (off, 0) for k in range(3)); m = 9; q = [(i / m, j / m) for i in range(m + 1) for j in range(m + 1 - i)]; S = np.concatenate([A + (B - A) * i + (C - A) * j for i, j in q]); cell = np.unique(np.floor(S / .1).astype(int), axis=0)
            best = min(((pale[(cell[:, 1] + dy) % layout.NY, (cell[:, 0] + dx) % layout.NX].sum(), k) for k, (dx, dy) in enumerate(np.roll(order, h % 997, 0))), default=(0, 0)); dx, dy = np.roll(order, h % 997, 0)[best[1]]; T[v] += (dx * .1, dy * .1)
        g.P, g.N, g.T, g.E, g.I = [P], [N], [T], [E], [I]


def frugal(sides):
    """These sides are closed walls with painted windows in the middle stage too, as a run made with thrift=True would be; the other sides of their run stay as they are."""
    for f in sides: f.run = copy.copy(f.run); f.run.thrift = True


def skirts(b, rims, least=.013, deep=.14):
    """Sides under the free edges of floors, terraces, landings and steps that end above the ground (or above the next floor): one saw a dark joint under the slabs.
    rims: the lines RIM of tools/buildings/holes.py as (material, x, height, z, length), scene coordinates; only edges there get a side. To be called just before save()."""
    from kit.bake import Rays
    from kit.mesh import MID
    b.finish(); b.finish = lambda: None; P, N, T, E, I = b.geo[0].arrays(); V = P[I]; c = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); a = np.linalg.norm(c, axis=1); k = a > 1e-9; V, I, n = V[k], I[k], c[k] / a[k][:, None]
    m = E[I[:, 0]]; ids = [mat_id(q) for q in ("paver_herring", "paver_brick", "paver_bluestone", "paver_rose", "flags_trio", "step_granite", "step_stone", "step_concrete", "walk_concrete", "limestone_plain", "limestone_dressed", "cast_stone", "granite_umber")]
    v = np.unique(np.round(V.reshape(-1, 3) * 500).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1, 3); w = v.max() + 1; key = lambda i: np.sort(v[:, [i, (i + 1) % 3]], 1) @ (w, 1); u, q = np.unique(np.concatenate([key(i) for i in range(3)]), return_counts=True); once = u[q == 1]
    at = [(q, h - b.datum, b.local((x, -y))[:2], l / 2 + .8) for q, x, h, y, l in rims]
    hard = V.copy(); hard[m[:, 0] == mat_id("shadow_void")] = 1e6; R = Rays(hard); up = (n[:, 2] > .7) & np.isin(m[:, 0], ids); made, total, log = 0, 0.0, []
    for i in range(3):
        for t in np.flatnonzero(up & np.isin(key(i), once)):
            A, B, C = V[t, i], V[t, (i + 1) % 3], V[t, (i + 2) % 3]; d = (B - A)[:2]; l = np.hypot(*d)
            if l < .05: continue
            o = np.array((d[1], -d[0], 0.0)) / l; o = -o if (C - A) @ o > 0 else o; j = max(1, round(l / .06)); s = (np.arange(j) + .5) / j; Q = A + (B - A) * s[:, None] + o * .013
            h, f = R.cast(Q + (0, 0, .03), (0, 0, -1), 6.0); gap = Q[:, 2] - np.maximum(np.where((f >= 0) & (n[f, 2] > .3), Q[:, 2] + .03 - h, -1e9), b.ground(Q[:, 0], Q[:, 1])); shut = np.ones(j, bool)
            for z in (np.clip(gap * .5, .004, .012), np.clip(gap * .5, .009, .10)): h, f = R.cast(Q - np.c_[np.zeros((j, 2)), z], -o, .06); shut &= (f >= 0) & (n[f] @ -o < 0)      # just under the edge and a hand lower
            free = (gap > least) & (gap < 1.3) & ~shut
            if not free.any() or not any(NAMES()[int(m[t, 0])] == q[0] and abs(A[2] - q[1]) < .3 and np.hypot(*((A + B)[:2] / 2 - q[2])) < q[3] for q in at): continue
            r = np.flatnonzero(np.diff(np.r_[False, free, False].astype(int))).reshape(-1, 2)
            for x, y in r:
                p, e = A + (B - A) * (x / j), A + (B - A) * (y / j); g = float(gap[x:y].max()); D = np.array((0, 0, min(g, .6) + deep)); p, e = (p, e) if (p - e)[1] * o[0] + (e - p)[0] * o[1] > 0 else (e, p)
                b.quad(p, e, e - D, p - D, NAMES()[int(m[t, 0])], tint=int(m[t, 1]), lod=MID if g > .05 else FINE); made += 1; total += float(np.hypot(*(e - p)[:2])); log.append((NAMES()[int(m[t, 0])], round(g, 2), round(float(np.hypot(*(e - p)[:2])), 2), *np.round((p + e) / 2, 1)))
    print(f"skirts: {made} pieces, {total:.1f} m"); [print("  ", *map(str, q)) for q in sorted(log, key=lambda q: -q[1])] if "--skirts" in sys.argv else 0; return b


def NAMES():
    """Names of the materials by number."""
    import json
    if not hasattr(NAMES, "all"): NAMES.all = {q["id"]: q["name"] for q in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "materials.json"), encoding="utf8"))}
    return NAMES.all
