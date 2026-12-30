"""Which openings in a finished building would a visitor notice, and which faces does he see from behind? The finer sister of holes.py; above.py looks from the air.

    python tools/buildings/peep.py pais callaway            these buildings: marks the faces seen from behind (unless the marks that lie there belong to the present npz) and lists the openings
    python tools/buildings/peep.py pais --closed            the same, but the list shows only what stays open when the packer has given the marked faces a second side
    python tools/buildings/peep.py --stale --jobs 12        only marks, and only buildings whose marks are missing or older than their npz: before packing (with --all also the plain houses round the campus, g-*)
    python tools/buildings/peep.py --jobs 10 --closed       every building, ten at a time
    python tools/buildings/peep.py --show pais 3 --closed   draws the best look at opening 3 of the last list as the game would show it: .cache/shots/peep/pais_3.png

LOOKS    From places on the walks up to 40 m away, on terraces and stairs too, and from the lawn close to the walls, the eyes 1.65 m above the floor, one ray every .15 degrees
         (.3 for the marks) goes to the building. The game draws front faces only: where the first face that a ray meets shows its back, one looks through it into the hollow house.
MARKS    .cache/buildings/backs/<slug>.json: {"slug", "size", "mtimeMs" of the npz it belongs to, "level": 0, "tris": numbers of the triangles in the order of idx0}: every triangle
         of the house that some look meets first from behind, with no front within 5 cm behind it. The packer gives each of them a second, reversed copy.
         Leaves and what is drawn from both sides anyway are left out.
OPENINGS .cache/work/peep/<slug>.txt and .json: spots where the next front lies more than half a metre behind that back, or where a look slips under the drawn ground because a wall
         ends too high (one sees the colour of the sky there), and which hold a square of 2 x 2 pixels in a picture of 1536 x 864 at 62 degrees. The same opening seen from several
         places counts once, with its best look from a walk. Size in the plane of the faces round it, what borders it, what one sees through it, and a guess what is missing.

GROUND   The steps of the ground (cuts.bin.gz) have upright faces that no file holds: the game draws them itself between two pieces of a cell with different heights. They are in the scene
         here since 17:58 on 22 December 2026. Lists made before that say "one looks under the ground" at such steps: false alarms, all of them closed in the game. What is reported
         under these words now is real: the foot of a wall hangs above the lower ground. No riser is drawn round the pit of a generated house
         (g-*, rings marked 128 and more); round the pit of a house with a script of its own there is one.

--places n: how many places the list is made from (80; 400 = all), the marks always use all of them. --backs: only marks, in any case. A big house takes 1.5 to 4 minutes on one processor of a
busy machine, a plain one 5 to 20 seconds. Origin: a search by the author of the Callaway Center for three buildings; this one needs to know nothing about a house. Leaves, flowers
and shrubs count as transparent. Reads .cache/buildings/*.npz with all neighbours and pieces of the ground, the drawn terrain and plugs.json."""
from __future__ import annotations
import json, math, os, sys, time
os.environ.setdefault("NUMBA_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import breadth_first_order, connected_components
from scipy.spatial import cKDTree
import foot, holes as H, peep_fast
from kit import _fast, survey
from kit.bake import Rays

REACH, AROUND, EYE, STEP, FINE, PIXEL = 40.0, 22.0, 1.65, math.radians(.15), math.radians(.04), 2 * math.tan(math.radians(31)) / 864          # metres, metres, metres; angles in radians, PIXEL: size of a pixel in the middle of the picture
OUT = os.path.join(H.ROOT, ".cache", "work", "peep"); BACKS = os.path.join(H.OUT, "backs"); LEAF = [i for i, n in H.NAME.items() if n.startswith(("leaf", "grass", "plant", "ivy", "flower"))]
SIDE = ("above", "below", "left", "right")


# ---------------------------------------------------------------------------------------------- the world round a building
def terrain(x0, y0, x1, y1):
    """The triangles of the ground that the game draws in this rectangle."""
    Z, X0, Y1, r = survey.terrain(); cell, first, tfirst, vu, vv, vh, T = survey.steps(); cols = Z.shape[1]
    c, q = np.meshgrid(np.arange(max(0, int((x0 - X0) / r)), min(cols - 2, int((x1 - X0) / r) + 1)), np.arange(max(0, int((Y1 - y1) / r)), min(Z.shape[0] - 2, int((Y1 - y0) / r) + 1))); c, q = c.ravel(), q.ravel(); k = cell[q * (cols - 1) + c] if len(cell) else np.full(len(c), -1)
    p = lambda i, j: np.c_[X0 + (c + i) * r, Y1 - (q + j) * r, Z[q + j, c + i]][k < 0]; a, b, d, e = p(0, 0), p(1, 0), p(0, 1), p(1, 1); out = [np.stack([a, e, b], 1), np.stack([a, d, e], 1)]
    for i in np.flatnonzero(k >= 0):
        t = first[k[i]] + T[tfirst[k[i]]:tfirst[k[i] + 1], :3]; out.append(np.stack([X0 + (c[i] + vu[t]) * r, Y1 - (q[i] + vv[t]) * r, vh[t]], 2))
    # the upright faces of its steps, which the game draws between two pieces of a cell with different heights; none where one of them is marked (128 and more): there a house brings its own wall
    i = np.flatnonzero(k >= 0); n = tfirst[k[i] + 1] - tfirst[k[i]]; i = np.repeat(i, n); t = np.concatenate([np.arange(tfirst[j], tfirst[j + 1]) for j in k[k >= 0]] or [np.zeros(0, int)]).astype(int); W, F = first[k[i]][:, None] + T[t, :3], T[t, 3]
    a = np.concatenate([W[:, 0], W[:, 1], W[:, 2]]); b = np.concatenate([W[:, 1], W[:, 2], W[:, 0]]); i, f = np.tile(i, 3), np.tile(F, 3); g = np.rint(np.c_[vu[a], vv[a], vu[b], vv[b]] * 256).astype(int); s = (g[:, 0] > g[:, 2]) | (g[:, 0] == g[:, 2]) & (g[:, 1] > g[:, 3])
    a, b = np.where(s, b, a), np.where(s, a, b); g[s] = g[s][:, [2, 3, 0, 1]]; o = np.lexsort((f, *g.T, i)); i, f, a, b, g = i[o], f[o], a[o], b[o], g[o]; m = np.flatnonzero((i[1:] == i[:-1]) & (g[1:] == g[:-1]).all(1) & (f[1:] != f[:-1]) & (f[1:] < 128) & (f[:-1] < 128))
    at = lambda j, z: np.c_[X0 + (c[i[m]] + vu[j]) * r, Y1 - (q[i[m]] + vv[j]) * r, z]; za, zb, wa, wb = vh[a[m]], vh[b[m]], vh[a[m + 1]], vh[b[m + 1]]
    A, B, C, D = at(a[m], np.minimum(za, wa)), at(b[m], np.minimum(zb, wb)), at(b[m], np.maximum(zb, wb)), at(a[m], np.maximum(za, wa)); out += [np.stack(v, 1) for v in ((A, B, C), (A, C, D), (C, B, A), (D, C, A))]
    return np.concatenate(out)


def curtain(x0, y0, x1, y1, deep=-90.0):
    """Upright faces from the rim of this rectangle of ground down into the depth, and a floor there: what a look meets that has slipped under the ground."""
    u, v = np.arange(x0, x1, 9.0), np.arange(y0, y1, 9.0); u, v = (q.ravel() for q in np.meshgrid(u, v)); c = lambda i, j: np.c_[np.minimum(u + i, x1), np.minimum(v + j, y1), np.full(len(u), deep)]; out = [np.stack([c(0, 0), c(9, 0), c(9, 9)], 1), np.stack([c(0, 0), c(9, 9), c(0, 9)], 1)]
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        n = int(math.dist(a, b)) + 1; s = np.linspace(0, 1, n + 1); P = np.c_[a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s]; P = np.c_[P, survey.ground_height(P[:, 0], P[:, 1]) - .3]; L = P * (1, 1, 0) + (0, 0, deep); out += [np.stack([L[:-1], L[1:], P[1:]], 1), np.stack([L[:-1], P[1:], P[:-1]], 1)]
    return np.concatenate(out)


class Scene:
    """Everything drawn within 62 m of a building, and where one can stand there."""
    def __init__(self, slug):
        stat = os.stat(os.path.join(H.OUT, slug + ".npz")); self.W = W = foot.world(); self.b = b = H.box(slug); R = REACH + AROUND; over = lambda q, m: q[2] > b[0] - m and q[0] < b[2] + m and q[3] > b[1] - m and q[1] < b[3] + m
        near = [slug] + [s for s in H.slugs() if s != slug and (q := H.box(s)) and over(q, R)]; L = [H.load(s) for s in near]; g = terrain(b[0] - R, b[1] - R, b[2] + R, b[3] + R); c = curtain(b[0] - R + 1, b[1] - R + 1, b[2] + R - 1, b[3] + R - 1)
        V = np.concatenate([l[0] for l in L] + [g, c]); M = np.concatenate([l[1] for l in L] + [np.full(len(g) + len(c), -1)]).astype(int); who = np.concatenate([np.full(len(l[0]), i) for i, l in enumerate(L)] + [np.full(len(g), -1), np.full(len(c), -2)])
        lo, hi = V.min(1), V.max(1); n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); a = np.linalg.norm(n, axis=1); k = (a > 1e-8) & ~np.isin(M, LEAF) & (hi[:, 0] > b[0] - R) & (hi[:, 1] > b[1] - R) & (lo[:, 0] < b[2] + R) & (lo[:, 1] < b[3] + R)
        self.V, self.M, self.who, self.n = V[k], M[k], who[k], n[k] / a[k][:, None]; self.index = np.flatnonzero(k); self.stat = stat; self.slug = slug; self.names = near; self.kind = np.where(self.who < 0, 2 - self.who, np.where(np.isin(self.M, H.BOTH), 2, np.where(self.who == 0, 1, 0))).astype(np.int8); self.kind[(self.who == -1) & (np.abs(self.n[:, 2]) < .03)] = 2          # 1 this building, 0 another one: front faces only; 2 drawn from both sides; 3 the ground, from above only; 4 the curtain below it, which nobody sees
        self.V0, self.E1, self.E2 = self.V[:, 0].copy(), self.V[:, 1] - self.V[:, 0], self.V[:, 2] - self.V[:, 0]; self.bvh = _fast.bvh_build(self.V[:, 0].copy(), self.V[:, 1].copy(), self.V[:, 2].copy())
        C = np.concatenate([l[2] for l in L] + [H.plates()]); C = C[np.linalg.norm(np.cross(C[:, 1] - C[:, 0], C[:, 2] - C[:, 0]), axis=1) > 1e-7]; self.C = C[(C[:, :, 0].max(1) > b[0] - R) & (C[:, :, 1].max(1) > b[1] - R) & (C[:, :, 0].min(1) < b[2] + R) & (C[:, :, 1].min(1) < b[3] + R)]
        T = self.V[self.kind == 1]; T = T if len(T) < 60000 else T[::2]; self.own = np.unique(np.round(np.concatenate([T.reshape(-1, 3), T.mean(1), (T[:, 0] + T[:, 1]) / 2, (T[:, 1] + T[:, 2]) / 2, (T[:, 2] + T[:, 0]) / 2]) * 2) / 2, axis=0)

    def look(self, eye, a0, da, na, e0, de, ne, far): return peep_fast.look(*map(float, eye), a0, da, na, e0, de, ne, far, self.V0, self.E1, self.E2, self.kind, *self.bvh)

    def range(self, x, y, z):
        """(azimuth where it begins, span, lowest and highest angle) of the building from a place."""
        v = self.own - (x, y, z); l = np.hypot(v[:, 0], v[:, 1]); v, l = v[l < REACH + 6], l[l < REACH + 6]
        if not len(v): return None
        az = np.sort(np.arctan2(v[:, 0], v[:, 1])); gap = np.diff(np.r_[az, az[0] + 2 * np.pi]); i = gap.argmax(); start, span = (az[(i + 1) % len(az)], 2 * np.pi - gap[i]) if gap[i] > .1 else (0.0, 2 * np.pi); el = np.arctan2(v[:, 2], l)
        return start - .01, min(span + .02, 2 * np.pi), max(math.radians(-55), np.percentile(el, .1) - .02), min(math.radians(68), el.max() + .02)

    def backs(self, Q, step=math.radians(.3), gap=.05):
        """Marks every triangle of the building that a visitor meets first from behind (see peep_fast.backs), writes .cache/buildings/backs/<slug>.json for the packer, which gives each of them a second, reversed copy."""
        seen = np.zeros(len(self.V), np.int32); rng = np.random.default_rng(3)
        for x, y, z, _, near in Q:
            r = self.range(x, y, z + EYE)
            if r is None: continue
            s = step if near < 14 else 1.5 * step; u, v = rng.random(2) * s; k, share = peep_fast.backs(float(x), float(y), float(z + EYE), float(r[0] + u), s, int(r[1] / s) + 1, float(r[2] + v), s, int((r[3] - r[2]) / s) + 1, REACH + 6, gap, self.V0, self.E1, self.E2, self.kind, *self.bvh)
            if share < .3: np.add.at(seen, k, 1)                                # else it stands inside something
        m = seen > 0
        if m.any():                                                          # small neighbours in the same surface that every look has missed
            own = np.flatnonzero(self.kind == 1); P = np.unique(np.round(self.V[own].reshape(-1, 3) * 1000).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1, 3); area = np.linalg.norm(np.cross(self.E1[own], self.E2[own]), axis=1) / 2; key = np.concatenate([np.sort(P[:, [i, (i + 1) % 3]], 1) for i in range(3)]); key = key[:, 0].astype(np.int64) * (P.max() + 1) + key[:, 1]; t = np.tile(np.arange(len(own)), 3); o = np.argsort(key, kind="stable"); same = np.flatnonzero(key[o][1:] == key[o][:-1]); a, b = t[o[same]], t[o[same + 1]]
            ok = (self.M[own[a]] == self.M[own[b]]) & ((self.n[own[a]] * self.n[own[b]]).sum(1) > .7); a, b = a[ok], b[ok]; q = m[own]
            for _ in range(2): new = np.r_[b[q[a]], a[q[b]]]; q[new[area[new] < .06]] = True
            m[own[q]] = True
        self.marked = m & (self.kind == 1); tris = np.sort(self.index[self.marked]); f = os.path.join(BACKS, self.slug + ".json"); os.makedirs(BACKS, exist_ok=True); now = os.stat(os.path.join(H.OUT, self.slug + ".npz"))
        if (now.st_size, now.st_mtime_ns) != (self.stat.st_size, self.stat.st_mtime_ns): return None                                  # exported again meanwhile
        json.dump(dict(slug=self.slug, size=self.stat.st_size, mtimeMs=self.stat.st_mtime_ns / 1e6, level=0, tris=tris.tolist()), open(f + f".{os.getpid()}.tmp", "w")); os.replace(f + f".{os.getpid()}.tmp", f); return len(tris)

    def known(self): """The marks from the file, when it belongs to the present npz."""; q = json.load(open(os.path.join(BACKS, self.slug + ".json")))["tris"]; self.marked = np.isin(self.index, q) & (self.kind == 1); return len(q)

    def close(self):
        """From now on the marked faces are drawn from both sides, as the packer will do."""
        self.kind[self.marked] = 2

    def places(self):
        """Where a visitor can stand, thinned out: [(x, y, floor, is it a walk, distance to the building)]. The way of thinking is that of holes.test: reached on foot without a step through a drawn wall, not inside an empty house."""
        b, W, S = self.b, self.W, H.STEP; drawn, solid = Rays(self.V), Rays(self.C); c = np.cross(self.C[:, 1] - self.C[:, 0], self.C[:, 2] - self.C[:, 0]); up_ = Rays(self.C[np.abs(c[:, 2]) > .7 * np.linalg.norm(c, axis=1)]); n = self.n
        xs, ys = np.arange(b[0] - REACH, b[2] + REACH, S), np.arange(b[1] - REACH, b[3] + REACH, S); X, Y = np.meshgrid(xs, ys); R, B = X.shape; x, y = X.ravel(), Y.ravel(); at, Z = H.nodes(W, solid, up_, x, y); N = len(at); x, y = x[at], y[at]
        t, h = drawn.cast(np.c_[x, y, Z + 1.0], (0, 0, 1), 200.0); under, sky = (h >= 0) & (n[h][:, 2] > .02), h < 0; P, Q, P2, Q2 = H.ways(solid, X.ravel(), Y.ravel(), at, Z, (R, B)); r, c = at // B, at % B; rim = (r == 0) | (r == R - 1) | (c == 0) | (c == B - 1)
        lab = connected_components(H.graph(N, P, Q, sky), False)[1]; big = np.bincount(lab[sky], minlength=lab.max() + 1) * S * S >= 400; seed = np.flatnonzero(rim & sky & big[lab])
        a, e = np.r_[P, Q, P2], np.r_[Q, P, Q2]; d = np.c_[x[e] - x[a], y[e] - y[a], np.zeros(len(a))] / S; m = np.maximum(Z[a], np.where(np.abs(Z[e] - Z[a]) < .62, Z[e], Z[a])); wall = np.zeros(len(a), bool)
        for q in (.55, 1.25): t, h = drawn.cast(np.c_[x[a], y[a], m + q], d, S); wall |= (h >= 0) & ((n[h] * d).sum(1) < -.3) & ~np.isin(self.M[h], H.SOFT)
        k = ~wall; ok = np.zeros(N + 1, bool); ok[breadth_first_order(coo_matrix((np.ones(k.sum() + len(seed)), (np.r_[a[k], np.full(len(seed), N)], np.r_[e[k], seed])), (N + 1, N + 1)).tocsr(), N)[0]] = True; ok = ok[:N]
        for q in np.linspace(0, 2 * np.pi, 12, endpoint=False): ok &= solid.cast(np.c_[x, y, Z + .9], (np.cos(q), np.sin(q), 0), .33)[1] < 0
        ok &= drawn.cast(np.c_[x, y, Z + .3], (0, 0, 1), 1.6)[1] < 0; k = np.flatnonzero(ok & under); s = np.zeros(len(k))              # a head in a beam; the inside of an empty house: most of what one sees there are backs
        for q in np.linspace(.1, .1 + 2 * np.pi, 16, endpoint=False): d = np.array((np.cos(q), np.sin(q), 0)); h = drawn.cast(np.c_[x[k], y[k], Z[k] + EYE], d, 120.0)[1]; s += (h >= 0) & ((n[h] * d).sum(1) > 0) & (self.kind[h] < 2)
        ok[k[s >= 5]] = False; near = cKDTree(self.own[:, :2]).query(np.c_[x, y])[0]; walk = W.paved(x, y) | (Z > W.ground(x, y) + .25); ok &= (near <= REACH) & (walk | (near <= 12)); k = np.flatnonzero(ok); k = k[np.random.default_rng(1).permutation(len(k))]; k = k[np.argsort(~walk[k], kind="stable")]
        kept, G = [], {}
        for i in k:                                                          # every 3 m close to the building, every 10 m far away; the lawn fills what the walks leave
            w = (2.6 + .19 * near[i]) * (1 if walk[i] else 1.5); g = int(x[i] // 12), int(y[i] // 12)
            if any((x[j] - x[i]) ** 2 + (y[j] - y[i]) ** 2 + 4 * (Z[j] - Z[i]) ** 2 < w * w for u in (-1, 0, 1) for v in (-1, 0, 1) for j in G.get((g[0] + u, g[1] + v), ())): continue
            G.setdefault(g, []).append(i); kept.append(i)
        return np.c_[x, y, Z, walk, near][kept]


# ---------------------------------------------------------------------------------------------- looking
def hole(S, see, dist, first, at):
    """Where one looks into the hollow house, or under the ground."""
    k = S.kind[np.maximum(first, 0)]; return (first >= 0) & ((k == 1) & (dist - at > .5) | (k > 2))


def rays(a, e): a, e = np.broadcast_arrays(a, e); return np.stack([np.cos(e) * np.sin(a), np.cos(e) * np.cos(a), np.sin(e)], -1)


def measure(S, eye, box, walk):
    """The openings in one patch of a look, half a pixel at a time."""
    a0, a1, e0, e1 = box; em = (e0 + e1) / 2; de = max(FINE, (e1 - e0) / 520); da = max(FINE / math.cos(em), (a1 - a0) / 620); de = max(de, da * math.cos(em) * .5); na, ne = max(6, int((a1 - a0) / da) + 1), max(6, int((e1 - e0) / de) + 1); see, dist, first, at = S.look(eye, a0, da, na, e0, de, ne, 60.0)
    lab, count = ndimage.label(hole(S, see, dist, first, at), np.ones((3, 3))); out = []
    for l, w in enumerate(ndimage.find_objects(lab), 1):
        if w is None: continue
        i0, i1, j0, j1 = max(0, w[0].start - 3), w[0].stop + 3, max(0, w[1].start - 3), w[1].stop + 3; m = lab[i0:i1, j0:j1] == l; pad = np.pad(m, 1); inner = 2 * ndimage.distance_transform_cdt(pad, "chessboard").max() - 1; side = inner * min(da * math.cos(em), de) / PIXEL
        if side < 1.9: continue
        under = float((S.kind[first[i0:i1, j0:j1][m]] > 2).mean())
        I, J = np.nonzero(m); E, A = e0 + (I + i0) * de, a0 + (J + j0) * da; D = rays(A, E); near, seen, deep, back = dist[i0:i1, j0:j1], see[i0:i1, j0:j1], at[i0:i1, j0:j1][m], first[i0:i1, j0:j1][m]; pixels = float((np.cos(E) * da * de).sum() / PIXEL ** 2)
        # ---- the faces round it that stand in front of the back, sorted by side; the plane of the largest group is the plane of the opening. closed: how much of its rim they are; the rest borders on what lies far behind, as when an eave lacks its upper edge before the sky
        rim = ndimage.binary_dilation(m, np.ones((3, 3)), 3) & ~ndimage.binary_dilation(m, np.ones((3, 3)), 1); ring = rim & (seen >= 0) & (near < np.median(deep) + .3); closed = float(ring.sum() / max(1, rim.sum())); f = seen[ring]
        if under > .5 and not (S.who[f] == 0).sum() > .15 * len(f): continue                          # a gap in the ground alone
        r, c = np.nonzero(ring); f = seen[ring]; d0 = float(np.median(deep)); side_ = {}
        if len(f):
            q = near[ring]; far = q > np.percentile(q, 25) + 1.5; keep = ~far if (~far).sum() >= 4 else np.ones(len(f), bool); r, c, f, q = r[keep], c[keep], f[keep], q[keep]; d0 = float(np.median(q)); ci, cj = I.mean(), J.mean()
            lim = np.array([I.min(), I.max(), J.min(), J.max()]); where = np.argmax(np.c_[r - lim[1], lim[0] - r, lim[2] - c, c - lim[3]], 1)
            for s in range(4):
                g = f[where == s]
                if len(g):
                    v, n_ = np.unique(np.c_[S.M[g], S.who[g], np.argmax(np.abs(S.n[g]), 1) * np.sign(S.n[g][np.arange(len(g)), np.argmax(np.abs(S.n[g]), 1)] + 0)], axis=0, return_counts=True); v = v[n_.argmax()].astype(int); side_[SIDE[s]] = (H.NAME.get(int(v[0]), "ground") if v[1] >= 0 else "ground") + ("" if v[1] <= 0 else f" of {S.names[v[1]]}")
        t = None
        if len(f):
            key = np.round(np.c_[S.n[f], (S.n[f] * S.V0[f]).sum(1)] * (20, 20, 20, 10)).astype(int); v, i_, n_ = np.unique(key, axis=0, return_inverse=True, return_counts=True); g = f[i_.reshape(-1) == n_.argmax()][0]; n, o = S.n[g], S.V0[g]; den = D @ n; t = np.where(np.abs(den) > .02, ((o - eye) @ n) / np.where(np.abs(den) > .02, den, 1), -1)
            if not ((t > .6 * d0) & (t < 1.7 * d0)).all(): t = None
        flat = np.abs(D @ n) if t is not None else np.ones(len(D)); t = np.full(len(D), d0) if t is None else t; P = eye + D * t[:, None]; area = float((np.cos(E) * da * de * t * t / np.maximum(flat, .05)).sum()); c_ = P.mean(0); u = np.linalg.svd(P - c_, full_matrices=False)[2] if len(P) < 4000 else np.linalg.svd((P - c_)[::len(P) // 3000 + 1], full_matrices=False)[2]; long = float(np.ptp((P - c_) @ u[0])) + de * d0
        # ---- what one sees through it
        g = seen[m]; none = g < 0; kinds = {"sky": float(none.mean())}          # below the horizon too: under the ground there is nothing else
        for q, n_ in zip(*np.unique(np.where(none, -9, S.who[np.maximum(g, 0)]), return_counts=True)):
            if q != -9: kinds["ground" if q == -1 else "inside of the house" if q == 0 else S.names[q]] = kinds.get("ground" if q == -1 else "inside of the house" if q == 0 else S.names[q], 0) + float(n_ / len(g))
        b_, n_ = np.unique(S.M[back], return_counts=True); pick = np.linspace(0, len(P) - 1, min(14, len(P))).astype(int); mid = np.argmin((I - I.mean()) ** 2 + (J - J.mean()) ** 2)
        out.append(dict(px=round(pixels, 1), side=round(side, 1), closed=round(closed, 2), length=round(long * 100, 1), width=round(area / max(long, 1e-6) * 100, 1), depth=round(float(np.median(deep)) - d0, 2), away=round(d0, 2), at=[round(float(q), 2) for q in P[mid]], lies=round(float(abs(u[0][2])), 2), round=side_, back=H.NAME.get(int(b_[n_.argmax()]), "?") if under < .5 else "ground", under=round(under, 2), see={k: round(v, 2) for k, v in sorted(kinds.items(), key=lambda q: -q[1]) if v > .04},
                        eye=[round(float(q), 2) for q in eye], az=round(math.degrees(a0 + (J.mean() + j0) * da) % 360, 1), el=round(math.degrees(e0 + (I.mean() + i0) * de), 1), walk=bool(walk), P=np.round(P[pick], 3).tolist()))
    return out


def noticed(q):
    """How much an opening strikes the eye: its size in the picture; little where it lies on the outline of the house and shows the same as what is beside it, and where the ground is seen behind it."""
    return min(q["px"], 4000) ** .5 * max(.02, (q["closed"] - .45) / .55) * (1 - .6 * q["see"].get("ground", 0)) * min(1, q["side"] / 4)


def search(slug, most=None, closed=False, only=False):
    """Marks the faces seen from behind; then, unless only that is wanted, all openings of the building, worst first. closed: as if the packer had already given the marked faces their second side."""
    t0 = time.time(); S = Scene(slug); Q = S.places(); prep = time.time() - t0; marked = S.backs(Q) if only or stale(slug) else S.known(); r = dict(slug=slug, places=len(Q), prepare=round(prep), backs=marked, faces=int((S.kind == 1).sum()), mark=round(time.time() - t0 - prep))
    if only: r["seconds"] = round(time.time() - t0); return r
    if closed: S.close()
    found = []
    if most and len(Q) > most: Q = Q[np.sort(np.random.default_rng(2).permutation(len(Q))[:most])]
    for x, y, z, walk, near in Q:
        eye = np.array([x, y, z + EYE]); a = S.range(*eye)
        if a is None: continue
        start, span, e0, e1 = a; na, ne = int(span / STEP) + 1, int((e1 - e0) / STEP) + 1; see, dist, first, at = S.look(eye, start, STEP, na, e0, STEP, ne, REACH + 6); m = hole(S, see, dist, first, at)
        if (first >= 0).mean() > .3 or not m.any(): continue                    # .3: it stands inside something
        lab, count = ndimage.label(m, np.ones((3, 3)))
        if count > 1500: continue
        ok = ndimage.binary_dilation(m, np.ones((3, 3)), 4); lab, count = ndimage.label(ok); boxes = ndimage.find_objects(lab)              # neighbours that nearly touch are looked at together
        for w in boxes: found += measure(S, eye, (start + (w[1].start - 1) * STEP, start + w[1].stop * STEP, e0 + (w[0].start - 1) * STEP, e0 + w[0].stop * STEP), walk)
    # ---- the same opening from several places
    if found:
        P = np.concatenate([f["P"] for f in found]); own = np.repeat(np.arange(len(found)), [len(f["P"]) for f in found]); k = cKDTree(P).query_pairs(.35, output_type="ndarray"); lab = connected_components(coo_matrix((np.ones(len(k)), (own[k[:, 0]], own[k[:, 1]])), (len(found), len(found))), False)[1]; groups = [[found[i] for i in np.flatnonzero(lab == l)] for l in range(lab.max() + 1)]
    else: groups = []
    out = []
    for g in groups:
        w = [f for f in g if f["walk"]]; best = max(w or g, key=noticed); big = sorted(g, key=lambda f: -f["length"])[0]; q = {k: v for k, v in best.items() if k != "P"}; q.update(places=len({tuple(f["eye"]) for f in g}), walks=len({tuple(f["eye"]) for f in w}), longest=big["length"], slug=slug, up=round(best["eye"][2] - float(S.W.ground(np.array([best["eye"][0]]), np.array([best["eye"][1]]))[0]), 2)); out.append(q)
    for q in out: q["score"] = round(noticed(q) * (1 + .15 * min(q["places"], 8)) * (1 if q["walks"] else .5), 1)
    out.sort(key=lambda q: -q["score"]); r.update(seconds=round(time.time() - t0), closed=closed, found=out, looked=len(Q)); os.makedirs(OUT, exist_ok=True); json.dump(r, open(os.path.join(OUT, slug + ".json"), "w"), indent=0); write(r); return r


# ---------------------------------------------------------------------------------------------- the lists
def view(q): e = q["eye"]; f = max(20, min(62, round(math.degrees(3.4 * q["length"] / 100 / max(q["away"], .5)) + 12))); return f"__view({e[0]:.1f}, {-e[1]:.1f}, {q['up']:.2f}, {q['az']:.0f}, {q['el']:.0f}, {f})"


def guess(q):
    d, e, b = q["depth"], q["el"], q["back"]
    if q["under"] >= .5: return "wall or step ends too high over the ground: one looks under the ground"
    if d < .15: return f"{b} is a single sheet and shows its back" + (": underside missing" if e > 25 else ": top missing" if e < -20 else "")
    if d < .75: return f"a part without its {'underside or upper edge' if e > 25 else 'top' if e < -20 else 'end or side'}, one looks into it at the back of {b}"
    return f"wall or end face missing, or two parts do not meet: one looks {d:.0f} m into the hollow house at the back of {b}"


def line(k, q, more=()):
    a = q["at"]; s = f"#{k}  {view(q)}  hole at x {a[0]:.1f}, z {-a[1]:.1f}, height {a[2]:.2f}: {q['length']:.0f} x {q['width']:.{0 if q['width'] >= 9.5 else 1}f} cm, {q['px']:.0f} px from {q['away']:.0f} m, {q['places']} place{'s' if q['places'] > 1 else ''}" + ("" if q["walks"] else " (lawn only)")
    s += " | " + ", ".join(f"{i} {j}" for i, j in q["round"].items()) + " | seen through it: " + ", ".join(f"{i} {round(j * 100)} %" for i, j in q["see"].items()) + " | " + guess(q)
    return s + (f"\n        and {len(more)} more like it at (x, z, height): " + "; ".join(f"{m['at'][0]:.1f} {-m['at'][1]:.1f} {m['at'][2]:.1f}" for m in more[:24]) + (" ..." if len(more) > 24 else "") if more else "")


def write(r):
    """The list for people: .cache/work/peep/<slug>.txt."""
    def alike(a, b): u = lambda v, w: max(v, .3) / max(w, .3); return a["back"] == b["back"] and abs(a["depth"] - b["depth"]) < .35 + .2 * a["depth"] and .62 < u(a["length"], b["length"]) < 1.6 and .55 < u(a["width"], b["width"]) < 1.8 and bool(set(a["round"].values()) & set(b["round"].values()))
    def pack(L):
        out, used = [], set()
        for i, (k, q) in enumerate(L):
            if k in used: continue
            more = [(m, w) for m, w in L[i + 1:] if m not in used and alike(q, w)]; used |= {m for m, _ in more}; out.append(line(k, q, [w for _, w in more]))
        return out
    A, B, C = [], [], []
    for k, q in enumerate(r["found"]):
        big = q["side"] >= 3 or q["length"] >= 100 and q["side"] >= 1.9; faint = q["closed"] < .56 or q["see"].get("ground", 0) > .8 and q["depth"] > .1 and q["under"] < .5 and q["score"] < 14; (C if not big else B if faint else A).append((k, q))
    s = r["slug"]; T = [f"{s}: openings found by tools/buildings/peep.py, {r['looked']} places" + (f", as if the {r['backs']} faces of .cache/buildings/backs/{s}.json had their second side" if r["closed"] else "") + ". Worst first. __view(x, z, eyes above terrain, heading, pitch, field of view).", f"Picture of opening n: python tools/buildings/peep.py --show {s} n" + (" --closed" if r["closed"] else "") + "  (magenta = hole; the numbers are those of this list)"]
    for L, name in ((A, "of 3 x 3 pixels or more, or longer than 1 m and 2 pixels wide"), (B, "on the outline of the house or in front of the ground, where one hardly sees that something is missing"), (C, "smaller")): T += ["", f"{'ABC'[(A, B, C).index(L)] if L else '-'}. {len(L)} {name}"] + pack(L)[:60]
    f = os.path.join(OUT, s + ".txt"); open(f + ".tmp", "w", encoding="utf8", newline="\n").write("\n".join(T) + "\n"); os.replace(f + ".tmp", f); r["A"], r["B"], r["C"] = len(A), len(B), len(C)


# ---------------------------------------------------------------------------------------------- a picture
def show(slug, numbers, S=None, wide=9.0, size=(460, 340), closed=False):
    """The best look at an opening as the game would show it, without light and texture: every material a colour, the spots where one looks into the house magenta (left), and sky and ground as they are (right)."""
    from PIL import Image, ImageDraw
    S = S or Scene(slug); F = json.load(open(os.path.join(OUT, slug + ".json")))["found"]; os.makedirs(os.path.join(H.ROOT, ".cache", "shots", "peep"), exist_ok=True); out = []
    if closed: S.known(); S.close()
    for k in numbers:
        q = F[k]; span = max(math.radians(wide), 3.2 * q["length"] / 100 / max(q["away"], .5)); span = min(span, 1.5); B, Hh = size; de = span / B; da = de / math.cos(math.radians(q["el"])); a0, e0 = math.radians(q["az"]) - da * B / 2, math.radians(q["el"]) - de * Hh / 2; see, dist, first, at = S.look(np.array(q["eye"]), a0, da, B, e0, de, Hh, 90.0); m = hole(S, see, dist, first, at)
        c = np.zeros((Hh, B, 3)); c[:] = (150, 190, 235); f = np.maximum(see, 0); mat = S.M[f]; rng = np.stack([(mat * 73 + 40) % 97, (mat * 151 + 11) % 97, (mat * 29 + 70) % 97], -1) / 97 * 70 + 120; rng[S.who[f] < 0] = (96, 140, 80); D = rays(a0 + np.arange(B)[None] * da, e0 + np.arange(Hh)[:, None] * de); s = .55 + .45 * np.abs((S.n[f] * np.array((.35, -.5, .79))).sum(-1)); c = np.where((see >= 0)[..., None], rng * s[..., None], c); edge = np.zeros((Hh, B), bool); edge[:, 1:] |= np.abs(np.diff(np.where(see >= 0, S.M[f] * 1000 + S.who[f], -5), axis=1)) > 0; c[edge] *= .75
        a = c.copy(); a[m] = (255, 0, 200); im = Image.fromarray(np.concatenate([a, np.full((Hh, 6, 3), 255.0), c], 1)[::-1].clip(0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); d.rectangle((0, 0, im.width, 13), fill=(0, 0, 0)); d.text((3, 1), f"{slug} {k}: {q['px']:.0f} px {q['length']:.0f}x{q['width']:.1f} cm h {q['at'][2]:.1f} {q['away']:.0f} m, back {q['back']} +{q['depth']:.1f} | " + ", ".join(f"{s}:{v}" for s, v in q["round"].items()), fill=(255, 255, 0)); p = os.path.join(H.ROOT, ".cache", "shots", "peep", f"{slug}_{k}.png"); im.save(p); out.append(p)
    return out


def _one(a):
    if a[3] == "stale" and not stale(a[0]): return dict(slug=a[0], done=True)          # another run was faster
    try: return search(*a)
    except Exception as e: import traceback; return dict(slug=a[0], error=f"{type(e).__name__}: {e} {traceback.format_exc()[-400:]}")


def stale(slug):
    """Does the list of faces seen from behind belong to the npz that lies there now?"""
    try: r = json.load(open(os.path.join(BACKS, slug + ".json"))); s = os.stat(os.path.join(H.OUT, slug + ".npz")); return r["size"] != s.st_size or abs(r["mtimeMs"] - s.st_mtime_ns / 1e6) > 1
    except (OSError, ValueError, KeyError): return True


def main():
    v = sys.argv[1:]; have = lambda o: o in v; number = lambda o, d: int(v[v.index(o) + 1]) if o in v else d; closed = have("--closed")
    if have("--help") or have("-h"): print(__doc__); return
    if have("--show"): i = v.index("--show"); print(*show(v[i + 1], [int(q) for q in v[i + 2:] if q.isdigit()], closed=closed), sep="\n"); return
    jobs, most = number("--jobs", 1), number("--places", 80); named = [a for i, a in enumerate(v) if not a.startswith("--") and (i == 0 or v[i - 1] not in ("--jobs", "--places"))]; todo = named or [s for s in H.slugs() if not s.startswith(("ground-", "rails-", "way-") + (() if have("--all") else ("g-",))) and H.box(s)]; t0 = time.time()
    if have("--stale"): todo = [s for s in todo if stale(s)]; print(len(todo), "houses whose list of backs is missing or old:", *todo, flush=True)
    only = "stale" if have("--stale") else have("--backs"); Z = np.zeros((1, 3)), np.eye(3)[:1], np.eye(3)[1:2], np.ones(1, np.int8), *_fast.bvh_build(np.zeros((1, 3)), np.eye(3)[:1], np.eye(3)[1:2]); peep_fast.look(0., 0., 0., 0., .1, 2, 0., .1, 2, 9., *Z); peep_fast.backs(0., 0., 0., 0., .1, 2, 0., .1, 2, 9., .05, *Z)          # compiled once, before the others start
    if jobs < 2 or len(todo) < 2: it = map(_one, [(s, most, closed, only) for s in todo])
    else: from multiprocessing import Pool; todo.sort(key=lambda s: -os.path.getsize(os.path.join(H.OUT, s + ".npz"))); it = Pool(min(jobs, len(todo)), maxtasksperchild=1).imap_unordered(_one, [(s, most, closed, only) for s in todo])
    for r in it:
        if "done" in r: continue
        if "error" in r: print(r["slug"], "failed:", r["error"], flush=True); continue
        print(f"{r['slug']}: {r['places']} places, {r['backs']} of {r['faces']} faces seen from behind" + ("" if only else f", openings: {r['A']} A, {r['B']} B, {r['C']} C") + f"  [{r['prepare']} s to prepare, {r['mark']} s to mark, {r['seconds']} s in all]", flush=True)
        if not only and len(todo) < 4: print(open(os.path.join(OUT, r["slug"] + ".txt"), encoding="utf8").read())
    print(f"{len(todo)} houses in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__": main()
