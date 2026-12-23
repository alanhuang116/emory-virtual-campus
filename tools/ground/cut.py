"""Vertical steps in the ground mesh.  A 1 m height grid can only show a wall as a slope; every grid cell that a wall or the rim of a pit crosses therefore gets a small mesh of its own,
split exactly along that line, with separate heights on both sides.  Everything else stays the plain grid.

  topology(lines, rings)   grid cells cut by barriers -> Cuts: the cells with their triangles, and the points (`x`, `y`, a hand's breadth to one side of the line) whose heights heights.py has to find
  Cuts.write(H, h)         public/assets/ground/cuts.bin.gz, read by src/world/terrain/cut.ts and by `Ground` below
  Ground()                 the drawn ground for other tools: height(x, y) with the steps, blocked(a, b) = is there a step between two points

Grid coordinates here: u = metres east, v = metres south of the north-west corner of the core box, in whole 1/128 m."""
import gzip, json, os, struct
import numpy as np, shapely
from numba import njit, prange
from gcommon import *
Q = 128; N = 1440; NEAR = 8  # a crossing stays at least NEAR / 128 m away from a grid node


def grid(p): p = np.asarray(p, float); return np.c_[p[:, 0] - X0, Y1 - p[:, 1]]


def thin(p, tol):
    """Corners of a short path that matter (Douglas-Peucker), ends included."""
    if len(p) < 3: return p
    d = p[-1] - p[0]; l = d @ d; t = np.clip(((p - p[0]) @ d) / l, 0, 1) if l > 0 else np.zeros(len(p)); e = np.hypot(*(p - p[0] - t[:, None] * d).T); k = int(e.argmax())
    return np.array([p[0], p[-1]]) if e[k] <= tol else np.r_[thin(p[:k + 1], tol)[:-1], thin(p[k:], tol)]


def snap(p, closed=False, tol=.08, notch=.35):
    """A line [n,2] in grid metres as short pieces, one or two per cell: every piece starts and ends on a grid line or at a corner of the line.  Returns [((r, c), points [k,2] in 1/128 m)]."""
    p = np.asarray(p, float); f = p - np.rint(p); p = p + np.where(np.abs(f) < 2e-3, np.where(f < 0, -2e-3, 2e-3) - f, 0)
    if closed and np.hypot(*(p[0] - p[-1])) > 1e-6: p = np.r_[p, p[:1]]
    ev = [("p", p[0])]  # crossings (axis, line, edge, point) and corners in order
    for a, b in zip(p[:-1], p[1:]):
        c = []
        for ax in (0, 1):
            if a[ax] == b[ax]: continue
            for k in range(int(np.ceil(min(a[ax], b[ax]))), int(np.floor(max(a[ax], b[ax]))) + 1): c.append(((k - a[ax]) / (b[ax] - a[ax]), ax, k))
        for t, ax, k in sorted(c):
            w = a[1 - ax] + t * (b[1 - ax] - a[1 - ax]); e = int(np.floor(w)); w = e + min(max(round((w - e) * Q), NEAR), Q - NEAR) / Q; q = np.empty(2); q[ax] = k; q[1 - ax] = w; ev.append((ax, k, e, q))
        ev.append(("p", b))
    if closed:
        s = next((i for i, e in enumerate(ev) if e[0] != "p"), None)
        if s is None: return []
        ev = ev[s:-1] + ev[:s] + [ev[s]]
    while True:  # a line that only looks into a cell and leaves it by the same side
        X = [i for i, e in enumerate(ev) if e[0] != "p"]
        for i, j in zip(X[:-1], X[1:]):
            if ev[i][:3] == ev[j][:3] and max([abs(e[1][ev[i][0]] - ev[i][1]) for e in ev[i + 1:j]] or [0]) < notch and not (closed and i == 0 and j == len(ev) - 1): break
        else: break
        if closed and (i == 0 or j == len(ev) - 1): ev = ev[j:] if i == 0 else ev[:i + 1]; ev = ev[1:-1] if len(ev) > 2 else []; s = next((i for i, e in enumerate(ev) if e[0] != "p"), None); ev = ev[s:] + ev[:s] + [ev[s]] if s is not None else []
        else: ev = ev[:i] + ev[j + 1:]
        if len(ev) < 2: return []
    out = []; X = [i for i, e in enumerate(ev) if e[0] != "p"]
    if not X: return []
    cuts = ([0] if X[0] else []) + X + ([len(ev) - 1] if X[-1] < len(ev) - 1 else [])
    for i, j in zip(cuts[:-1], cuts[1:]):
        w = np.array([e[-1] for e in ev[i:j + 1]]); w = thin(w, tol); m = (w[0] + w[-1]) / 2 if len(w) == 2 else w[1:-1].mean(0); c, r = int(np.floor(m[0])), int(np.floor(m[1])); o = np.array([c, r]); q = w.copy(); lo = 1 if i in X else 0; hi = len(q) - 1 if j in X else len(q); q[lo:hi] = np.clip(q[lo:hi], o + 3 / Q, o + 1 - 3 / Q); q = np.rint(q * Q); q = q[np.r_[True, np.abs(np.diff(q, axis=0)).sum(1) > 0]]
        if len(q) > 1 and 0 <= r < N and 0 <= c < N: out.append(((r, c), q))
    return out


def ears(p):
    """Triangles of a small simple polygon [n,2]; corners on straight sides are kept as corners."""
    I = list(range(len(p))); A = lambda a, b, c: (p[b, 0] - p[a, 0]) * (p[c, 1] - p[a, 1]) - (p[b, 1] - p[a, 1]) * (p[c, 0] - p[a, 0]); s = 1 if sum(p[i, 0] * p[(i + 1) % len(p), 1] - p[(i + 1) % len(p), 0] * p[i, 1] for i in I) > 0 else -1; out = []
    while len(I) > 3:
        best = None
        for k in range(len(I)):
            a, b, c = I[k - 1], I[k], I[(k + 1) % len(I)]; w = s * A(a, b, c)
            if w <= 0: continue
            if any(j not in (a, b, c) and s * A(a, b, j) >= 0 and s * A(b, c, j) >= 0 and s * A(c, a, j) >= 0 for j in I): continue
            rest = [i for i in I if i != b]
            if len(rest) == 3 and s * A(*rest) <= 0: continue
            q = w / max(((p[a] - p[c]) ** 2).sum(), ((p[a] - p[b]) ** 2).sum(), ((p[b] - p[c]) ** 2).sum())
            if best is None or q > best[0]: best = (q, k, (a, b, c))
        if best is None: return None
        out.append(best[2]); I.pop(best[1])
    if s * A(*I) > 0: out.append(tuple(I))
    return out


class Cuts:
    """cells: list of (r, c, corners [(kind, index, U, V)], triangles [(i, j, k, face)]); kind 0 = grid node (index r * 1441 + c), 1 = point of `x`, `y`.  seg [k,4]: the barriers as drawn, campus metres."""

    def height(s, i, H, h): return H.ravel()[i[1]] if i[0] == 0 else h[i[1]]

    def write(s, H, h, off, scale):
        n = len(s.cells); val = lambda z: np.clip(np.rint((np.asarray(z) - off) / scale), 0, 65535).astype("<u2"); C = np.array([r * N + c for r, c, _, _ in s.cells], "<u4"); V = [q for _, _, v, _ in s.cells for q in v]; T = np.array([t for _, _, _, t in s.cells for t in t], np.uint8).reshape(-1, 4)
        raw = struct.pack("<III", n, len(V), len(T)) + C.tobytes() + np.array([len(v) for _, _, v, _ in s.cells], np.uint8).tobytes() + np.array([len(t) for _, _, _, t in s.cells], np.uint8).tobytes() + np.array([q[2] for q in V], np.uint8).tobytes() + np.array([q[3] for q in V], np.uint8).tobytes(); z = val([s.height(q, H, h) for q in V]); raw += (z & 255).astype(np.uint8).tobytes() + (z >> 8).astype(np.uint8).tobytes() + T[:, 0].tobytes() + T[:, 1].tobytes() + T[:, 2].tobytes() + T[:, 3].tobytes()
        b = gzip.compress(raw, 9, mtime=0); open(os.path.join(OUT, "cuts.bin.gz"), "wb").write(b); print("cuts.bin.gz", len(b) // 1000, "kB;", n, "cells", len(V), "corners", len(T), "triangles"); return dict(file="ground/cuts.bin.gz", cells=n, verts=len(V), tris=len(T))


def topology(lines, rings=(), bare=(), log=print):
    """lines: [n,2] campus metres; rings: closed outlines (shapely polygons or [n,2]); bare: which rings get no upright face, because the building brings its own wall (their inside has 128 added to the number of the face)."""
    L = [grid(l) for l in lines]; R = [grid(np.asarray(g.exterior.coords)[:, :2] if hasattr(g, "exterior") else g) for g in rings]
    ext = []; G = [shapely.linestrings(o) for o in L] + [shapely.linearrings(o) for o in R]; tree = shapely.STRtree(G)
    for i, q in enumerate(L):  # ends that meet another barrier go a little through it, so that no slit stays open
        q = q.copy()
        for e, f in ((0, 1), (-1, -2)):
            d = q[e] - q[f]; d = d / (np.hypot(*d) + 1e-9); g = shapely.points(q[e]); k = [j for j in tree.query(shapely.buffer(g, .6), predicate="intersects") if j != i]
            if k: q[e] = q[e] + d * .35
        ext.append(q)
    cell = {}; seg = []; ring_poly = []
    for q in ext:
        for rc, w in snap(q): cell.setdefault(rc, []).append(w); seg += [(*a, *b) for a, b in zip(w[:-1], w[1:])]
    for q in R:
        s = snap(q, True)
        for rc, w in s: cell.setdefault(rc, []).append(w); seg += [(*a, *b) for a, b in zip(w[:-1], w[1:])]
        ring_poly.append(shapely.Polygon(np.concatenate([w[:-1] for _, w in s]) / Q * [1, -1] + [X0, Y1]).buffer(0) if len(s) > 2 else shapely.Polygon())
    S = Cuts(); S.cells = []; sep, faces_of = {}, {}
    for (r, c), W in cell.items():
        x, y = c * Q, r * Q; box = [[x, y], [x + Q, y], [x + Q, y + Q], [x, y + Q], [x, y]]; net = shapely.union_all([shapely.linestrings(np.array(box, float))] + [shapely.linestrings(w) for w in W], grid_size=1.0); F = [np.rint(np.asarray(g.exterior.coords)[:-1]).astype(int) for g in shapely.get_parts(shapely.polygonize(shapely.get_parts(net))) if g.area > 2]
        if len(F) < 2: continue
        at = {}  # border points: which face lies on which side
        for n, f in enumerate(F):
            for a, b in zip(f, np.roll(f, -1, 0)):
                for ax, k in ((0, x), (0, x + Q), (1, y), (1, y + Q)):
                    if a[ax] == k and b[ax] == k: at.setdefault((ax, k // Q, int(a[1 - ax])), {})[1 if b[1 - ax] > a[1 - ax] else -1] = n; at.setdefault((ax, k // Q, int(b[1 - ax])), {})[1 if a[1 - ax] > b[1 - ax] else -1] = n
        faces_of[r, c] = F
        for k, q in at.items():
            if k[2] % Q and len(q) == 2 and q[1] != q[-1]: sep[k] = sep.get(k, 0) + 1
    # ---- points whose heights are wanted: both sides of every crossing, and the corners of each face inside a cell
    idx, x, y, S.tied = {}, [], [], {}; edge_pts = {}
    for k, n in sep.items():
        if n > 1: edge_pts.setdefault((k[0], k[1], k[2] // Q), []).append(k[2])
    for v in edge_pts.values(): v.sort()
    def point(key, u, v):
        if key not in idx: idx[key] = len(x); x.append(X0 + u / Q); y.append(Y1 - v / Q)
        return idx[key]
    def border(ax, line, pos, sg):
        if sep.get((ax, line, pos), 0) > 1:
            P = [pos // Q * Q, *edge_pts[ax, line, pos // Q], (pos // Q + 1) * Q]; i = P.index(pos, 1); gap = abs(P[i + sg] - pos); w = pos + sg * min(6, gap * .4); return point((ax, line, pos, sg), *((line * Q, w) if ax == 0 else (w, line * Q)))
        i = point((ax, line, pos, 0), *((line * Q, pos) if ax == 0 else (pos, line * Q))); S.tied[i] = (ax, line, pos); return i
    pits = [g for g, k in zip(ring_poly, bare) if k and not g.is_empty]; B = shapely.STRtree(pits)
    def inside(f): p = shapely.point_on_surface(shapely.polygons(f.astype(float))); p = shapely.Point(X0 + p.x / Q, Y1 - p.y / Q); return any(pits[j].contains(p) for j in B.query(p))
    for (r, c), F in faces_of.items():
        ox, oy = c * Q, r * Q; V, where, T = [], {}, []
        for n, f in enumerate(F):
            ids = []; ar = shapely.polygons(f.astype(float))
            for k, (a, u, b) in enumerate(zip(np.roll(f, 1, 0), f, np.roll(f, -1, 0))):
                U, W = int(u[0]) - ox, int(u[1]) - oy
                if U in (0, Q) and W in (0, Q): key = (0, (r + W // Q) * (N + 1) + c + U // Q)
                elif U in (0, Q) or W in (0, Q):
                    ax = 0 if U in (0, Q) else 1; line = int(u[ax]) // Q; pos = int(u[1 - ax]); o = b if b[ax] == u[ax] else a; sg = 0 if o[ax] != u[ax] else 1 if o[1 - ax] > pos else -1
                    if sg == 0: m = f.mean(0) - u; sg = 1 if m[1 - ax] > 0 else -1
                    key = (1, border(ax, line, pos, sg))
                else:
                    e, g = (a - u).astype(float), (b - u).astype(float); e, g = e / np.hypot(*e), g / np.hypot(*g); m = e + g
                    if np.hypot(*m) < .15: m = np.array([-g[1], g[0]])
                    m = m / np.hypot(*m); m = m if shapely.contains_xy(ar, *(u + m * 1.5)) else -m; key = (1, point(("i", r, c, n, k), *(u + m * 6)))
                w = (*key, n)
                if w not in where: where[w] = len(V); V.append((*key, U, W))
                ids.append(where[w])
            t = ears(f); n += 128 * inside(f)
            if t is None: log("odd face", r, c, f.tolist()); continue
            T += [(*(ids[q] for q in w), n) for w in t]
        S.cells.append((r, c, V, T))
    S.x, S.y = np.array(x), np.array(y); S.seg = np.array(seg, float).reshape(-1, 4) / Q * [1, -1, 1, -1] + [X0, Y1, X0, Y1]; S.rings = ring_poly; S.edges = edge_pts; S.index = idx
    log(f"cuts: {len(lines)} lines, {len(rings)} rings, {len(S.cells)} cells, {len(S.x)} free corners, {len(S.tied)} of them on closed ends; most corners in a cell {max((len(v) for _, _, v, _ in S.cells), default=0)}"); return S


def links(C):
    """Which grid edges are cut: (from a node to the one east of it, to the one south of it), 1441 x 1441."""
    E, S = np.zeros((N + 1, N + 1), bool), np.zeros((N + 1, N + 1), bool)
    for (ax, line, e) in C.edges:
        if ax == 0: S[e, line] = True
        else: E[line, e] = True
    return E, S


def tie(C, H, h):
    """Closed ends: the last point of a line lies on the straight line between its neighbours, so that the next, uncut cell fits."""
    for i, (ax, line, pos) in C.tied.items():
        e = pos // Q; P = C.edges.get((ax, line, e), []); lo = max((p for p in P if p < pos), default=e * Q); hi = min((p for p in P if p > pos), default=(e + 1) * Q)
        def at(p, sg):
            if p % Q == 0: k = p // Q; return H[k, line] if ax == 0 else H[line, k]
            j = C.index.get((ax, line, p, sg)); return h[j] if j is not None else np.nan
        a, b = at(lo, 1), at(hi, -1); a, b = (b if np.isnan(a) else a), (a if np.isnan(b) else b); h[i] = a + (b - a) * (pos - lo) / (hi - lo)
    return h


@njit(cache=True)
def _cross(ax, ay, bx, by, cx, cy, dx, dy):
    d1 = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax); d2 = (bx - ax) * (dy - ay) - (by - ay) * (dx - ax)
    if (d1 > 0) == (d2 > 0): return False
    d3 = (dx - cx) * (ay - cy) - (dy - cy) * (ax - cx); d4 = (dx - cx) * (by - cy) - (dy - cy) * (bx - cx); return (d3 > 0) != (d4 > 0)


def buckets(seg):
    """Barrier pieces sorted by the 1 m cell that holds them (row 0 = south): pieces in local metres, start of every cell."""
    s = np.asarray(seg, float).reshape(-1, 4) - [X0, Y0, X0, Y0]; m = (s[:, :2] + s[:, 2:]) / 2; c = np.clip(m[:, 1].astype(int), 0, N - 1) * N + np.clip(m[:, 0].astype(int), 0, N - 1); o = np.argsort(c, kind="stable"); a = np.zeros(N * N + 1, np.int64); np.add.at(a, c + 1, 1); return s[o], np.cumsum(a)


@njit(cache=True)
def hidden(ax, ay, bx, by, seg, sst):
    """Is there a barrier between a and b (local metres)?"""
    x0, x1 = int(min(ax, bx)) - 1, int(max(ax, bx)) + 1; y0, y1 = int(min(ay, by)) - 1, int(max(ay, by)) + 1
    for r in range(max(y0, 0), min(y1, N - 1) + 1):
        for c in range(max(x0, 0), min(x1, N - 1) + 1):
            for k in range(sst[r * N + c], sst[r * N + c + 1]):
                if _cross(ax, ay, bx, by, seg[k, 0], seg[k, 1], seg[k, 2], seg[k, 3]): return True
    return False


@njit(parallel=True, cache=True)
def _blocked(A, B, seg, sst):
    o = np.zeros(len(A), np.bool_)
    for i in prange(len(A)): o[i] = hidden(A[i, 0], A[i, 1], B[i, 0], B[i, 1], seg, sst)
    return o


@njit(cache=True)
def _height(H, U, V, cell, first, tfirst, vu, vv, vh, T):
    out = np.zeros(len(U)); n = H.shape[1]
    for i in range(len(U)):
        u, v = min(max(U[i], 0.), n - 1.0001), min(max(V[i], 0.), n - 1.0001); c, r = int(u), int(v); fx, fy = u - c, v - r; k = cell[r * (n - 1) + c]; done = False
        if k >= 0:
            best = -1e9
            for t in range(tfirst[k], tfirst[k + 1]):
                a, b, d = first[k] + T[t, 0], first[k] + T[t, 1], first[k] + T[t, 2]; D = (vu[b] - vu[a]) * (vv[d] - vv[a]) - (vu[d] - vu[a]) * (vv[b] - vv[a])
                if D == 0: continue
                q = ((fx - vu[a]) * (vv[d] - vv[a]) - (vu[d] - vu[a]) * (fy - vv[a])) / D; w = ((vu[b] - vu[a]) * (fy - vv[a]) - (fx - vu[a]) * (vv[b] - vv[a])) / D; m = min(q, w, 1 - q - w)
                if m > best: best = m; out[i] = vh[a] + (vh[b] - vh[a]) * q + (vh[d] - vh[a]) * w; done = True
                if m >= 0: break
        if not done: a, b, d, e = H[r, c], H[r, c + 1], H[r + 1, c], H[r + 1, c + 1]; out[i] = a + (b - a) * fx + (e - b) * fy if fx >= fy else a + (d - a) * fy + (e - d) * fx
    return out


class Ground:
    """The ground as the game draws it (metres above 280), from the shipped files or from heights in memory."""
    def __init__(s, H=None, cuts=None, stage=False):
        stage = stage and os.path.exists(os.path.join(STAGE, "record.json"))  # else what is published
        if H is None:
            w = json.load(open(os.path.join(STAGE, "record.json"), encoding="utf8"))["terrain.core"] if stage else json.load(open(os.path.join(WORLD, "world.json"), encoding="utf8"))["terrain"]["core"]; at = STAGE if stage else os.path.join(ROOT, "public", "assets"); b = gzip.decompress(open(os.path.join(at, w["file"]), "rb").read()); n = w["rows"] * w["cols"]; z = np.frombuffer(b, np.uint8, n).astype(np.int64) | (np.frombuffer(b, np.uint8, n, n).astype(np.int64) << 8); d = ((z >> 1) ^ -(z & 1)).reshape(w["rows"], w["cols"]); H = w["offset"] + w["scale"] * (np.cumsum(np.cumsum(d, axis=1), axis=0) & 65535)
            cuts = gzip.decompress(open(os.path.join(at, w["cut"]["file"]), "rb").read()) if "cut" in w else None; s.off, s.scale = w["offset"], w["scale"]
        s.H = np.asarray(H, float); s.cell = np.full(N * N, -1, np.int64); s.first = s.tfirst = np.zeros(1, np.int64); s.u = s.v = s.h = np.zeros(1); s.T = np.zeros((1, 4), np.int64)
        if isinstance(cuts, bytes):
            n, nv, nt = struct.unpack_from("<III", cuts); o = 12; C = np.frombuffer(cuts, "<u4", n, o); o += 4 * n; cv, ct = np.frombuffer(cuts, np.uint8, n, o), np.frombuffer(cuts, np.uint8, n, o + n); o += 2 * n; s.u, s.v = np.frombuffer(cuts, np.uint8, nv, o) / Q, np.frombuffer(cuts, np.uint8, nv, o + nv) / Q; o += 2 * nv; s.h = s.off + s.scale * (np.frombuffer(cuts, np.uint8, nv, o).astype(int) | (np.frombuffer(cuts, np.uint8, nv, o + nv).astype(int) << 8)); o += 2 * nv; s.T = np.stack([np.frombuffer(cuts, np.uint8, nt, o + k * nt) for k in range(4)], 1).astype(np.int64)
            s.cell[C] = np.arange(n); s.first, s.tfirst = np.r_[0, np.cumsum(cv.astype(int))], np.r_[0, np.cumsum(ct.astype(int))]
        elif cuts is not None:
            C, h = cuts; s.cell[[r * N + c for r, c, _, _ in C.cells]] = np.arange(len(C.cells)); V = [q for _, _, v, _ in C.cells for q in v]; s.u, s.v, s.h = np.array([q[2] for q in V]) / Q, np.array([q[3] for q in V]) / Q, np.array([C.height(q, s.H, h) for q in V], float); s.T = np.array([t for _, _, _, t in C.cells for t in t], np.int64).reshape(-1, 4); s.first, s.tfirst = np.r_[0, np.cumsum([len(v) for _, _, v, _ in C.cells])], np.r_[0, np.cumsum([len(t) for _, _, _, t in C.cells])]
        s._seg()

    def _seg(s):
        """The steps themselves: sides that two faces of a cell share."""
        out = []
        for k in np.flatnonzero(s.cell >= 0):
            r, c = divmod(int(k), N); q = s.cell[k]; a = s.first[q]; E = {}
            for t in s.T[s.tfirst[q]:s.tfirst[q + 1]]:
                for i in range(3):
                    p = tuple(sorted(((s.u[a + t[i]], s.v[a + t[i]]), (s.u[a + t[(i + 1) % 3]], s.v[a + t[(i + 1) % 3]])))); E.setdefault(p, set()).add(int(t[3]))
            out += [(c + p[0][0], N - r - p[0][1], c + p[1][0], N - r - p[1][1]) for p, f in E.items() if len(f) > 1]
        s.steps = np.array(out, float).reshape(-1, 4) + [X0, Y0, X0, Y0]; s.seg, s.sst = buckets(s.steps)

    def faces(s):
        """The upright faces of the steps: ends a, b [n,2] (campus metres), heights of the lower and of the higher ground at both ends [n,2]."""
        A, B, lo, hi = [], [], [], []
        for k in np.flatnonzero(s.cell >= 0):
            r, c = divmod(int(k), N); q = s.cell[k]; a = s.first[q]; E = {}
            for t in s.T[s.tfirst[q]:s.tfirst[q + 1]]:
                for i in range(3):
                    x, y = sorted(((s.u[a + t[i]], s.v[a + t[i]], s.h[a + t[i]]), (s.u[a + t[(i + 1) % 3]], s.v[a + t[(i + 1) % 3]], s.h[a + t[(i + 1) % 3]]))); E.setdefault((x[:2], y[:2]), {})[int(t[3])] = (x[2], y[2])
            for (x, y), f in E.items():
                if len(f) > 1: z = np.array(list(f.values())); A.append((X0 + c + x[0], Y1 - r - x[1])); B.append((X0 + c + y[0], Y1 - r - y[1])); lo.append(z.min(0)); hi.append(z.max(0))
        return np.array(A).reshape(-1, 2), np.array(B).reshape(-1, 2), np.array(lo).reshape(-1, 2), np.array(hi).reshape(-1, 2)

    def edges(s):
        """Which links between neighbouring grid nodes a step cuts: (from a node to the east, from a node to the south), 1441 x 1441."""
        E, V = np.zeros((N + 1, N + 1), bool), np.zeros((N + 1, N + 1), bool)
        for k in np.flatnonzero(s.cell >= 0):
            r, c = divmod(int(k), N); q = s.cell[k]; a = s.first[q]; t = s.T[s.tfirst[q]:s.tfirst[q + 1]]; u, v = np.rint(s.u[a:s.first[q + 1]] * Q).astype(int), np.rint(s.v[a:s.first[q + 1]] * Q).astype(int); f = {}
            for i in range(3):
                for j, w in zip(t[:, i], t[:, 3]):
                    if u[j] in (0, Q) and v[j] in (0, Q): f[u[j] // Q, v[j] // Q] = w
            if len(f) == 4: E[r, c] |= f[0, 0] != f[1, 0]; E[r + 1, c] |= f[0, 1] != f[1, 1]; V[r, c] |= f[0, 0] != f[0, 1]; V[r, c + 1] |= f[1, 0] != f[1, 1]
        return E, V

    def height(s, x, y): x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); return _height(s.H, x.ravel() - X0, Y1 - y.ravel(), s.cell, s.first, s.tfirst, s.u, s.v, s.h, s.T).reshape(x.shape)
    def blocked(s, a, b): a, b = np.asarray(a, float).reshape(-1, 2) - [X0, Y0], np.asarray(b, float).reshape(-1, 2) - [X0, Y0]; return _blocked(a, b, s.seg, s.sst)
