"""Can a visitor look or walk through a wall? From every place that can be reached on foot within 14 m of a finished building, terraces, stairs and bridges too, looks in 648 directions.

    python tools/buildings/holes.py schwartz whscab          these buildings, 1 to 5 s each
    python tools/buildings/holes.py                          every finished building, about 6 minutes; the worst come last, in a table

HOLE     the first face on the look shows its back, which the game does not draw, and no front follows within 0.8 m: sky or the inside of other walls is seen there.
         Nearly always a face that is wound the wrong way, a side that was forgotten, or a foot that ends above the ground. Name, place and view follow in the game's
         own coordinates; the last part can be pasted into the console of dev/world.html to stand there:  __view(x, z, height of the eyes above the terrain, azimuth, pitch, 65)
WAY IN   places that a visitor reaches only by walking (or falling) through a wall that is drawn: the collision of the house and the plates of public/assets/world/plugs.json leave
         a gap there. Three of the steps that lead through follow, each as (x, height of the floor, z) > (x, height, z). "Of the empty house": by an opening that is not even
         drawn as a wall; the first way follows.
RIM      the edge of a floor, terrace or landing that stands 2 cm or more over what lies beside it and has no side that goes down: whoever stands beyond it looks into a slit under
         the floor, dark, or white where the sky shows through. Length and depth follow. A face from the edge down into the ground closes it. Ends of steps and copings, .3 to .4 m
         long, are mostly no fault.
Look at every finding before you change something: a place inside a garage or a shop, or a step that the ground of the game covers, is no fault.

Reads .cache/buildings/*.npz with all neighbours, the terrain and plugs.json; writes nothing."""
from __future__ import annotations
import functools, glob, json, math, os, sys, time
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import breadth_first_order, connected_components
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import foot
from kit.bake import Rays
from kit.mesh import ROOT

OUT = os.path.join(ROOT, ".cache", "buildings"); REACH, AROUND, STEP, EYE, LEVELS = 14.0, 45.0, 1.0, 1.65, 5            # metres: how far out one may stand, how far neighbours count, grid, eyes above the floor, floors one over the other
NAME = {m["id"]: m["name"] for m in json.load(open(os.path.join(ROOT, "tools", "buildings", "materials.json"), encoding="utf8"))}
BOTH = [i for i, n in NAME.items() if n == "glass_clear" or n.startswith(("cloth", "water"))]                  # drawn from both sides, or modelled with two
SOFT = [i for i, n in NAME.items() if n.startswith(("leaf", "grass", "plant", "ivy", "flower", "cloth", "water", "shadow"))]                      # what stops nobody
up = lambda P: np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1).astype(float)                                       # scene to campus: east, north, height


def slugs(): return sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(OUT, "*.npz")) if not os.path.basename(f).startswith(("_", ".")) and ".tmp" not in f)


@functools.lru_cache(None)
def box(slug):
    try: P = np.load(os.path.join(OUT, slug + ".npz"), allow_pickle=True)["pos0"]
    except Exception: return None
    return (P[:, 0].min(), -P[:, 2].max(), P[:, 0].max(), -P[:, 2].min()) if len(P) else None


@functools.lru_cache(120)
def load(slug):
    """Triangles of the nearest level, their materials, triangles that stop a visitor."""
    z = np.load(os.path.join(OUT, slug + ".npz"), allow_pickle=True); I = z["idx0"].reshape(-1, 3)
    return up(z["pos0"])[I], z["em0"][I[:, 0], 0], up(z["col_pos"])[z["col_idx"].reshape(-1, 3)] if "col_pos" in z.files and len(z["col_idx"]) else np.zeros((0, 3, 3))


@functools.lru_cache(None)
def plates():
    p = os.path.join(ROOT, "public", "assets", "world", "plugs.json"); L = json.load(open(p, encoding="utf8"))["plates"] if os.path.exists(p) else []
    return np.array([t for x0, z0, x1, z1, lo, hi in (q[:6] for q in L) for t in ([(x0, -z0, lo), (x1, -z1, lo), (x1, -z1, hi)], [(x0, -z0, lo), (x1, -z1, hi), (x0, -z0, hi)])], float).reshape(-1, 3, 3)


def nodes(W, solid, up_, x, y):
    """Where one can stand: the terrain and every floor of the collision up to 14 m above it that leaves room for a body. (number of the place, height), sorted by place."""
    g = W.ground(x, y); top = g + 14.0; at, Z = [np.arange(len(x))], [g]
    for _ in range(LEVELS):
        t, h = up_.cast(np.c_[x, y, top], (0, 0, -1), 14.2); z = top - t; k = np.flatnonzero((h >= 0) & (z > g + .02)); at.append(k); Z.append(z[k]); top = np.where(h >= 0, z - .05, g - 1)
    at, Z = np.concatenate(at), np.concatenate(Z); k = solid.cast(np.c_[x[at], y[at], Z + .03], (0, 0, 1), 1.6)[1] < 0; at, Z = at[k], Z[k]; o = np.lexsort((Z, at)); return at[o], Z[o]


def ways(solid, x, y, at, Z, shape):
    """Pairs of places between which one can step, .62 m up or down at most, and pairs (upper, lower) where one falls down; nothing solid in between at two heights for a body .56 m wide."""
    H, B = shape; r, c = at // B, at % B; first = np.searchsorted(at, np.arange(H * B + 1)); step, fall = [], []; A = np.c_[x[at], y[at], Z]
    for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        k = np.flatnonzero((r + dr < H) & (c + dc < B) & (r + dr >= 0) & (c + dc >= 0)); to = at[k] + dr * B + dc; under = np.full(len(k), -1)
        for j in range(LEVELS + 1):
            q = first[to] + j; m = q < first[to + 1]; q = np.where(m, q, 0); d = Z[q] - Z[k]
            if dr + dc > 0: a = m & (np.abs(d) < .62); step.append(np.c_[k[a], q[a]])
            under = np.where(m & (d < .62), q, under)                     # floors are sorted by height: the last one that is not above him is where he lands
        a = np.flatnonzero((under >= 0) & (Z[under] - Z[k] <= -.62)); u, v = k[a], under[a]; t, h = solid.cast(np.c_[A[v][:, :2], Z[u] + 1.5], (0, 0, -1), 99.0); a = (h < 0) | (t > Z[u] + 1.45 - Z[v]); fall.append(np.c_[u[a], v[a]])      # nothing on the way down
    out = []
    for q, both in ((np.concatenate(step), True), (np.concatenate(fall), False)):
        a, b = q.T; m = np.maximum(Z[a], Z[b]); ok = np.ones(len(q), bool)
        for e in (.75, 1.3):
            for s, t in ((a, b), (b, a)):
                d = np.c_[(A[t] - A[s])[:, :2] / STEP, np.zeros(len(q))]
                for w in (-.28, 0, .28): ok &= solid.cast(np.c_[A[s][:, :2], m + e] + np.c_[-d[:, 1], d[:, 0], d[:, 2]] * w - d * .05, d, STEP + .1)[1] < 0             # 5 cm more at both ends: a wall may stand right on a line of the grid
        out += [a[ok], b[ok]]
    return out


def graph(n, P, Q, among=None):
    k = np.ones(len(P), bool) if among is None else among[P] & among[Q]; return coo_matrix((np.ones(k.sum()), (P[k], Q[k])), (n, n)).tocsr()


def rims(W, V, M, mine, n, drawn, stand):
    """Free edges of floors, terraces and landings near which one can stand, 2 cm or more over what lies beside them, without a side that goes down: one looks into a dark slit there."""
    from scipy.spatial import cKDTree
    k = np.flatnonzero(mine & (n[:, 2] > .7) & ~np.isin(M, SOFT)); T = V[k]; id_ = np.unique(np.round(V[mine].reshape(-1, 3) * 500).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1, 3); at = np.cumsum(mine) - 1; E = np.concatenate([id_[:, [i, (i + 1) % 3]] for i in range(3)]); key = np.sort(E, 1); key = key[:, 0].astype(np.int64) * (id_.max() + 1) + key[:, 1]; u, c = np.unique(key, return_counts=True); once = u[c == 1]
    if not len(k) or not len(stand): return []
    tree = cKDTree(stand[:, :2]); pts = []
    for i in range(3):
        A, B, C_ = T[:, i], T[:, (i + 1) % 3], T[:, (i + 2) % 3]; q = np.sort(id_[at[k]][:, [i, (i + 1) % 3]], 1); free = np.isin(q[:, 0].astype(np.int64) * (id_.max() + 1) + q[:, 1], once); l = np.hypot(*(B - A)[:, :2].T); free &= l > .05
        for A, B, C_, l, m in zip(A[free], B[free], C_[free], l[free], M[k][free]):
            d = (B - A)[:2] / l; o = np.array((d[1], -d[0])); o = -o if (C_ - A)[:2] @ o > 0 else o; s = (np.arange(max(1, round(l / .3))) + .5) / max(1, round(l / .3)); P = A + (B - A) * s[:, None]; pts.append(np.c_[P, np.tile(o, (len(s), 1)), np.full(len(s), l / len(s)), np.full(len(s), m)])
    if not pts: return []
    R = np.concatenate(pts); near = tree.query_ball_point(R[:, :2], 1.3); R = R[[any(-1.3 < R[i, 2] - stand[j, 2] < 1.0 for j in q) if q else False for i, q in enumerate(near)]] if len(R) else R
    if not len(R): return []
    o = np.c_[R[:, 3:5], np.zeros(len(R))]; q = R[:, :3] + o * .013; t, h = drawn.cast(q + (0, 0, .03), (0, 0, -1), 6.0); gap = R[:, 2] - np.maximum(np.where((h >= 0) & (n[h][:, 2] > .3), q[:, 2] + .03 - t, -1e9), W.ground(q[:, 0], q[:, 1])); k = gap >= .02; R, o, q, gap = R[k], o[k], q[k], gap[k]
    if not len(R): return []
    keep = np.zeros(len(R), bool)
    for z in (np.minimum(gap * .5, .012), np.clip(gap * .5, .009, .10)):                  # the open side just under the edge, looked at from where one can stand beyond it
        t, h = drawn.cast(q - np.c_[np.zeros((len(q), 2)), z], -o, .35); shut = (h >= 0) & ((n[h] * -o).sum(1) < 0); shut |= R[:, 2] - z < W.ground(R[:, 0] - o[:, 0] * .02, R[:, 1] - o[:, 1] * .02); aim = R[:, :3] + o * .004 - np.c_[np.zeros((len(q), 2)), z]; dist, who = tree.query(R[:, :2] + o[:, :2] * 1.2, k=min(10, len(stand)), distance_upper_bound=2.6)
        for c in range(who.shape[1] if who.ndim > 1 else 0):
            k = np.flatnonzero(np.isfinite(dist[:, c]) & ~shut & ~keep)
            if not len(k): continue
            e = stand[who[k, c]] + (0, 0, EYE); v = aim[k] - e; l = np.linalg.norm(v, axis=1); ok = ((-v * o[k]).sum(1) > .12) & (np.abs(R[k, 2] - stand[who[k, c], 2]) < 1.3); t, h = drawn.cast(e, v / l[:, None], 8.0); keep[k[ok & ((h < 0) | (t > l - .006))]] = True
    R, gap = R[keep], gap[keep]; out = []
    if not len(R): return []
    near = cKDTree(np.c_[R[:, :2], R[:, 2] * 2]).query_pairs(.75, output_type="ndarray"); lab = connected_components(coo_matrix((np.ones(len(near)), near.T if len(near) else ([], [])), (len(R), len(R))), False)[1]
    for l in range(lab.max() + 1):
        k = lab == l; length, depth = float(R[k, 5].sum()), float(np.median(gap[k]))
        if length < .25: continue
        i = np.flatnonzero(k)[len(np.flatnonzero(k)) // 2]; c = R[i]; e = c[:2] + c[3:5] * 1.6; view = (round(float(e[0]), 1), round(float(-e[1]), 1), 1.65, round(math.degrees(math.atan2(-c[3], -c[4])) % 360), -45, 65); out.append((min(length, 12) * min(depth, .4) * 100, f"RIM, {length:.1f} m long, {depth * 100:.0f} cm over what lies beside it: {NAME.get(int(c[6]), '?')} at x {c[0]:.2f}, height {c[2]:.2f}, z {-c[1]:.2f}: __view{view}"))
    return sorted(out, key=lambda q: -q[0])[:14]


def test(slug, world=None):
    """Findings of one building: (places reached, square metres of hollow parts reached, [(places, text), ...])."""
    W = world or foot.world(); b = box(slug); near = [slug] + [s for s in slugs() if s != slug and (q := box(s)) and q[2] > b[0] - REACH - AROUND and q[0] < b[2] + REACH + AROUND and q[3] > b[1] - REACH - AROUND and q[1] < b[3] + REACH + AROUND]
    L = [load(s) for s in near]; V = np.concatenate([l[0] for l in L]); M = np.concatenate([l[1] for l in L]); mine = np.concatenate([np.full(len(l[0]), i == 0) for i, l in enumerate(L)]); C = np.concatenate([l[2] for l in L] + [plates()])
    n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); a = np.linalg.norm(n, axis=1); k = a > 1e-7; V, M, mine, n = V[k], M[k], mine[k], n[k] / a[k][:, None]
    C = C[np.linalg.norm(np.cross(C[:, 1] - C[:, 0], C[:, 2] - C[:, 0]), axis=1) > 1e-7]; c = np.cross(C[:, 1] - C[:, 0], C[:, 2] - C[:, 0]); drawn, solid = Rays(V), Rays(C); up_ = Rays(C[np.abs(c[:, 2]) > .7 * np.linalg.norm(c, axis=1)])
    # ---- a grid of places, the floors in each, and whether a roof is seen from below there
    xs, ys = np.arange(b[0] - REACH, b[2] + REACH, STEP), np.arange(b[1] - REACH, b[3] + REACH, STEP); X, Y = np.meshgrid(xs, ys); H, B = X.shape; x, y = X.ravel(), Y.ravel()
    at, Z = nodes(W, solid, up_, x, y); N = len(at); x, y = x[at], y[at]; t, h = drawn.cast(np.c_[x, y, Z + 1.0], (0, 0, 1), 200.0); under, sky = (h >= 0) & (n[h][:, 2] > .02), h < 0
    P, Q, P2, Q2 = ways(solid, X.ravel(), Y.ravel(), at, Z, (H, B)); r, c = at // B, at % B; rim = (r == 0) | (r == H - 1) | (c == 0) | (c == B - 1)
    # ---- from where one comes: places on the rim of the map under the open sky, at least 400 m2 of it hang together there (the rim may cut through a neighbour)
    lab = connected_components(graph(N, P, Q, sky), False)[1]; big = np.bincount(lab[sky], minlength=lab.max() + 1) * STEP * STEP >= 400; seed = np.flatnonzero(rim & sky & big[lab])
    a, e = np.r_[P, Q, P2, np.full(len(seed), N)], np.r_[Q, P, Q2, seed]; order, came = breadth_first_order(coo_matrix((np.ones(len(a)), (a, e)), (N + 1, N + 1)).tocsr(), N); free = np.zeros(N + 1, bool); free[order] = True; free = free[:N]; hollow = free & under; F = []; when = np.full(N + 1, 10 ** 9); when[order] = np.arange(len(order))
    k = (e < N) & ~under[np.minimum(e, N - 1)]; fair = np.zeros(N + 1, bool); fair[breadth_first_order(coo_matrix((np.ones(k.sum()), (a[k], e[k])), (N + 1, N + 1)).tocsr(), N)[0]] = True          # reached without a way through a hollow part: only looks from there count
    # ---- ways through a wall: steps past which the front of something hard is drawn at the height of the hips or of the chest, and places that one reaches only by such steps
    a, e = np.r_[P, Q, P2], np.r_[Q, P, Q2]; d = np.c_[x[e] - x[a], y[e] - y[a], np.zeros(len(a))] / STEP; m = np.maximum(Z[a], np.where(np.abs(Z[e] - Z[a]) < .62, Z[e], Z[a])); wall = np.zeros(len(a), bool); hit = np.full(len(a), -1)
    for q in (.55, 1.25): t, h = drawn.cast(np.c_[x[a], y[a], m + q], d, STEP); s = (h >= 0) & ((n[h] * d).sum(1) < -.3) & ~np.isin(M[h], SOFT); wall |= s; hit[s] = h[s]
    k = ~wall; right = np.zeros(N + 1, bool); right[breadth_first_order(coo_matrix((np.ones(k.sum() + len(seed)), (np.r_[a[k], np.full(len(seed), N)], np.r_[e[k], seed])), (N + 1, N + 1)).tocsr(), N)[0]] = True; lost = free & ~right[:N]
    lab = connected_components(graph(N, P, Q, lost), False)[1]; size = np.bincount(lab[lost], minlength=lab.max() + 1)
    for l in np.argsort(-size)[:6]:
        k = np.flatnonzero(right[a] & wall & lost[e] & (lab[e] == l))
        if size[l] * STEP * STEP < 4 or not len(k): continue
        k = k[np.lexsort((np.round(x[a[k]] + y[a[k]]), hit[k]))]; s = k[np.linspace(0, len(k) - 1, min(len(k), 3)).round().astype(int)]
        F.append((int(size[l]), f"WAY IN, {int(size[l])} m2, floor {np.median(Z[lost & (lab == l)]):.1f}, by {len(k)} steps through {', '.join(sorted({NAME.get(int(M[q]), '?') for q in hit[k]})[:3])}: " + "; ".join(f"({x[a[q]]:.1f}, {Z[a[q]]:.1f}, {-y[a[q]]:.1f}) > ({x[e[q]]:.1f}, {Z[e[q]]:.1f}, {-y[e[q]]:.1f})" for q in s)))
    # ---- ways into the empty inside of a house, where most of what one sees at eye height are the backs of its walls: an opening that is neither drawn nor closed
    k = np.flatnonzero(hollow); void = np.zeros(N, bool)
    if len(k):
        s = np.zeros(len(k))
        for q in np.linspace(.1, .1 + 2 * np.pi, 16, endpoint=False): d = np.array((np.cos(q), np.sin(q), 0)); h = drawn.cast(np.c_[x[k], y[k], Z[k] + EYE], d, 120.0)[1]; s += (h >= 0) & ((n[h] * d).sum(1) > 0) & ~np.isin(M[h], BOTH)
        void[k[s >= 8]] = True
    lab = connected_components(graph(N, P, Q, void), False)[1]; size = np.bincount(lab[void], minlength=lab.max() + 1)
    for l in np.argsort(-size)[:4]:
        if size[l] * STEP * STEP < 4: break
        k = np.flatnonzero(void & (lab == l)); way = [k[when[k].argmin()]]
        while len(way) < 5 and 0 <= came[way[-1]] < N: way.append(came[way[-1]])
        F.append((int(size[l]), f"WAY IN, {int(size[l])} m2 of the empty house, floor {np.median(Z[k]):.1f}: " + " > ".join(f"({x[i]:.1f}, {Z[i]:.1f}, {-y[i]:.1f})" for i in way[::-1])))
    # ---- looks: 72 directions at nine elevations, from eye height, not from closer than .33 m to something solid
    tight = np.zeros(N, bool)
    for q in np.linspace(0, 2 * np.pi, 12, endpoint=False): tight |= solid.cast(np.c_[x, y, Z + .9], (np.cos(q), np.sin(q), 0), .33)[1] >= 0
    E = np.c_[x, y, Z + EYE][fair[:N] & ~under & ~tight]; az = np.linspace(0, 2 * np.pi, 72, endpoint=False) + .013; D = np.array([(np.cos(q) * np.cos(p), np.sin(q) * np.cos(p), np.sin(p)) for p in np.radians((-28, -20, -14, -9, -4, 4, 14, 30, 50)) for q in az]); nD = len(D)
    if len(E):
        O, DD = np.repeat(E, nD, 0), np.tile(D, (len(E), 1)); T, h = drawn.cast(O, DD, 45.0); P = O + DD * T[:, None]; i = np.flatnonzero((h >= 0) & ((n[h] * DD).sum(1) > .05) & mine[h] & ~np.isin(M[h], BOTH)); i = i[P[i, 2] > W.ground(P[i, 0], P[i, 1]) - .02]
        if len(i): T2, h2 = drawn.cast(P[i] + DD[i] * .012, DD[i], 60.0); i = i[~((h2 >= 0) & ((n[h2] * DD[i]).sum(1) < 0) & (T2 < .8))]
        if len(i):                                                              # a look that has already gone into the ground does not count
            low = np.full(len(i), 1e9)
            for q in np.linspace(.04, .98, 24): c = O[i] + DD[i] * (T[i] * q)[:, None]; low = np.minimum(low, c[:, 2] - W.ground(c[:, 0], c[:, 1]))
            i = i[low > -.03]
        at = {}
        for j in i: at.setdefault((M[h[j]], *np.floor(P[j] / 4).astype(int)), []).append(j)
        for (m, *_), v in sorted(at.items(), key=lambda kv: -len({j // nD for j in kv[1]}))[:8]:
            who = len({j // nD for j in v})
            if who < 15: break
            v = np.array(v); c = P[v].mean(0); j = v[T[v].argmin()]; e = O[j]; d = DD[j]; view = (round(float(e[0]), 1), round(float(-e[1]), 1), round(float(e[2] - W.ground(e[:1], e[1:2])[0]), 2), round(math.degrees(math.atan2(d[0], d[1])) % 360), max(-35, min(35, round(math.degrees(math.asin(d[2]))))), 65)
            F.append((who, f"HOLE, seen from {who} places: back of {NAME.get(int(m), m)} at x {c[0]:.1f}, height {c[2]:.1f}, z {-c[1]:.1f}; nearest look {T[j]:.1f} m: __view{view}"))
    F += rims(W, V, M, mine, n, drawn, np.c_[x, y, Z][free & right[:N] & ~void])
    return int(free.sum()), int(hollow.sum()), F


def main():
    todo = [a for a in sys.argv[1:] if not a.startswith("-")]; every = not todo; todo = todo or [s for s in slugs() if not s.startswith(("g-", "ground-", "rails-", "way-")) and box(s)]; W = foot.world(); table = []
    for s in todo:
        t = time.time()
        try: free, hollow, F = test(s, W)
        except Exception as e: print(f"{s}: failed, {type(e).__name__}: {str(e)[:120]}", flush=True); continue
        if F or not every: print(f"{s}: {free} places, {len(F)} findings  [{time.time() - t:.1f} s]", *("   " + q for _, q in F), sep="\n", flush=True)
        table += [(sum(k for k, q in F if q.startswith("HOLE")), s)] if F else []
    if every: print(f"\n{len(todo)} buildings, {len(table)} with findings", *(f"{k:6d} looks  {s}" for k, s in sorted(table)), sep="\n")


if __name__ == "__main__": main()
