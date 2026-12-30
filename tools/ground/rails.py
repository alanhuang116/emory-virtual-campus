"""The railway across the campus: the main line of CSX and the Emory Siding beside it, with ballast, sleepers, rails, the signal bridge and the signal hut, one small model for every 64 m of line.

  .cache/tools/venv/Scripts/python.exe -X utf8 -W ignore tools/ground/rails.py [--only 08 09 ...] [--jobs 8]      (without -I; after publish.py, because the bed lies on the finished ground)

Output .cache/buildings/rails-<number>.npz; the packer of the buildings (tools/buildings/pack/pack.mjs) puts them into the game with three levels of detail and the bed to walk on.
Measured: the lines of the map, put right on the aerial photograph of October 2025 (the main line lies 0.3 m farther south); heights of both tracks and the shape of the bed in the lidar of 2018; place, length and height of the signal
bridge and of the hut in both; colours of ballast and sleepers in the photograph.  By the usual American measures: gauge, rail (136 lb), sleepers of 8 ft 6 in by 9 in every 19.5 in, tie plates.  Guessed: the signal heads (dark, as they are until
a train comes near), the ladder, the door of the hut, what a switch has besides its rails."""
import argparse, functools, glob, gzip, json, os, sys, time
import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.spatial import cKDTree
from shapely.geometry import LineString, box
from shapely.ops import linemerge, unary_union
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..")); sys.path[:0] = [os.path.join(ROOT, "tools", "buildings"), os.path.join(ROOT, "tools", "geo")]
import osm
from kit import ALL, COARSE, FAR, FINE, Building, building
from kit.survey import _lidar, ground_height

STEP = 64.0; CORE = box(-616, -476, 816, 956); BEYOND = 440.0; STEEL, SIDE, PLATE, TIE, STONE, RUST = "rail_head", "rail_side", "tie_plate", "track_tie", "track_ballast", "track_ballast_rust"
#: metres: from one sleeper to the next, half its length, half its width, thickness; from the middle of the track to the middle of a rail; the stones between the sleepers lie so much lower than their tops
PITCH, HALF, WIDE, THICK, RAIL, SUNK = .4953, 1.295, .1145, .178, .755, .030
#: the bed beside a track: distance from its middle, height compared with the tops of the sleepers (lidar, middle of 19 places)
BED = np.array([(0, -SUNK), (1.5, -SUNK), (1.65, -.07), (2.1, -.24), (2.6, -.50), (3.4, -.95), (9, -4.0)])
#: half a rail of 136 lb a yard: across, up
HEAD = [(-.076, .0), (-.076, .011), (-.0095, .035), (-.0095, .13), (-.0365, .142), (-.0375, .172), (-.029, .186)]
NOTE = "Railway: lines from the map and the aerial photograph, heights from the lidar, shape of rails and sleepers by the usual measures; signal heads, ladder and the door of the hut are guessed"


@functools.lru_cache(None)
def around():
    """The coarse ground round the campus: (heights, x0, y1, metres a cell), decoded like src/world/terrain/heights.ts does."""
    w = json.load(open(os.path.join(ROOT, "public", "assets", "world", "world.json"), encoding="utf8"))["terrain"]["outer"]; n = w["cols"] * w["rows"]; b = np.frombuffer(gzip.open(os.path.join(ROOT, "public", "assets", w["file"])).read(), np.uint8).astype(np.int64); z = b[:n] | (b[n:2 * n] << 8)
    return (np.cumsum(np.cumsum(((z >> 1) ^ -(z & 1)).reshape(w["rows"], w["cols"]), 1), 0) % 65536) * w["scale"] + w["offset"], float(w["x0"]), float(w["y1"]), float(w["res"])


def ground(x, y):
    """Drawn ground, on the campus and around it."""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); k = (x > -619.5) & (x < 819.5) & (y > -479.5) & (y < 959.5); h = ground_height(np.clip(x, -619.5, 819.5), np.clip(y, -479.5, 959.5))
    if k.all(): return h
    Z, x0, y1, r = around(); u, v = np.clip((x - x0) / r, 0, Z.shape[1] - 1.001), np.clip((y1 - y) / r, 0, Z.shape[0] - 1.001); i, j = v.astype(int), u.astype(int); u, v = u - j, v - i
    return np.where(k, h, (Z[i, j] * (1 - u) + Z[i, j + 1] * u) * (1 - v) + (Z[i + 1, j] * (1 - u) + Z[i + 1, j + 1] * u) * v)


@functools.lru_cache(None)
def survey():
    """What the laser found on the ground, on the campus and around it."""
    X, C = _lidar(); d = np.load(os.path.join(ROOT, ".cache", "geo", "lidar_outer.npz")); q = d["xyz"][d["cls"] == 2]; k = (q[:, 1] > 150) & (q[:, 1] < 1250) & ~((q[:, 0] > -620) & (q[:, 0] < 820) & (q[:, 1] > -480) & (q[:, 1] < 960)); return np.concatenate([X[C == 2], q[k]])


class Track:
    """A line every half metre: place p, direction t, left n (north, for somebody who goes east)."""
    def __init__(self, line, shift=0.0, soft=8.0):
        L = LineString(line); P = np.array([L.interpolate(k).coords[0] for k in np.arange(0, L.length, 1.0)]); P = gaussian_filter1d(P, soft, axis=0, mode="nearest"); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; P = P + np.c_[-t[:, 1], t[:, 0]] * shift
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; self.s = np.arange(0, s[-1], .5); self.p = np.c_[np.interp(self.s, s, P[:, 0]), np.interp(self.s, s, P[:, 1])]; t = np.gradient(self.p, axis=0); self.t = t / np.linalg.norm(t, axis=1)[:, None]; self.n = np.c_[-self.t[:, 1], self.t[:, 0]]
    def at(self, s, v=0.0):
        """Campus metres of a place along and beside the line."""
        s = np.asarray(s, float); v = np.asarray(v, float); f = lambda a: np.interp(s, self.s, a); return np.stack([f(self.p[:, 0]) + v * f(self.n[:, 0]), f(self.p[:, 1]) + v * f(self.n[:, 1])], -1)
    def turn(self, s): return np.degrees(np.arctan2(np.interp(s, self.s, self.t[:, 1]), np.interp(s, self.s, self.t[:, 0])))


def line(name):
    """The rails of the map that carry a name, joined, from west to east; of several pieces the one on the campus."""
    d = osm.load(); g = linemerge(unary_union([LineString(osm.coords(d, r)) for r, t in d["ways"].values() if t.get("railway") == "rail" and t.get("name") == name and len(osm.coords(d, r)) > 1]))
    g = max(getattr(g, "geoms", [g]), key=lambda q: q.intersection(CORE).length); c = np.array(g.coords); return c if c[0][0] < c[-1][0] else c[::-1]


def tops(P, reach=.8):
    """Height of the tops of the sleepers along a line of places half a metre apart: the lidar of the ground on the track, without the rails; under a bridge the line between its two sides."""
    g = survey(); lo, hi = P.min(0) - 3, P.max(0) + 3; g = g[(g[:, 0] > lo[0]) & (g[:, 0] < hi[0]) & (g[:, 1] > lo[1]) & (g[:, 1] < hi[1])]; t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    d, k = cKDTree(P).query(g[:, :2], distance_upper_bound=reach, workers=4); q = np.isfinite(d); k, z = k[q], g[q, 2] - 280.0; o = np.argsort(k); k, z = k[o], z[o]; out = np.full(len(P), np.nan)
    for i in range(0, len(P), 2):
        for r in (6, 20):   # around the campus the laser's points lie farther apart
            a, b = np.searchsorted(k, (i - r, i + r + 1))
            if b - a >= 6: out[i] = np.median(z[a:b]); break
    ok = np.isfinite(out); return gaussian_filter1d(np.interp(np.arange(len(P)), np.flatnonzero(ok), out[ok]), 12, mode="nearest") + .03


class Line:
    """Everything that all pieces share. s runs along the main line from the edge of the campus, v is the distance to its left."""
    def __init__(self):
        M = Track(line("Atlanta Terminal Subdivision"), -.3); inside = np.flatnonzero((M.p[:, 0] > -616) & (M.p[:, 0] < 816) & (M.p[:, 1] > -476) & (M.p[:, 1] < 956)); a, b = inside[0], inside[-1]; self.from_ = M.s[a]; self.length = M.s[b] - M.s[a]
        k = (M.s > self.from_ - BEYOND - 40) & (M.s < M.s[b] + BEYOND + 40); M.p, M.t, M.n, M.s = M.p[k], M.t[k], M.n[k], M.s[k]; self.M = M
        S = Track(line("Emory Siding")); d, k = cKDTree(M.p).query(S.p); v = ((S.p - M.p[k]) * M.n[k]).sum(1); s = M.s[k]; o = np.argsort(s); s, v = s[o], v[o]
        away = s[np.argmax(v < -.25)]; q = s > away + 6; self.points = away - 16   # the switch: from its points on the siding leaves the main line slowly, then straight
        self.d = np.interp(M.s, np.r_[self.points, away - 6, away + 2, s[q]], np.r_[0, -.05, -.22, v[q]], left=0); self.d = np.where(M.s < self.points, 0, np.minimum(gaussian_filter1d(self.d, 10), 0)); self.yaw = np.degrees(np.arctan(np.gradient(self.d, M.s)))
        self.z = tops(M.p); P = M.at(M.s, self.d); z = tops(P); w = np.clip((-self.d - .8) / 1.6, 0, 1); self.zs = self.z * (1 - w) + z * w; self.has = M.s > self.points
        # around the campus the coarse ground knows no cutting: there the bed lies on it
        out = np.clip(np.maximum(self.from_ - M.s, M.s - self.from_ - self.length) / 24, 0, 1); Q = [M.at(M.s, v) for v in (6, 3, 0, self.d, self.d - 3, self.d - 6)]; x, y = M.p.T; far = ~((x > -615) & (x < 815) & (y > -475) & (y < 955))
        g = np.max([ground(*q.T) for q in Q], 0) + .5; n = int(round(25 / np.median(np.diff(M.s)))); lift = gaussian_filter1d(maximum_filter1d(np.where(far, np.maximum(g - self.z, 0), 0), 2 * n + 1), .4 * n)  # the highest of 25 m either way, then smooth: it begins a little before the edge of the campus
        self.zs = np.where(out > 0, np.maximum(self.zs, self.z * out + self.zs * (1 - out)), self.zs) + lift; self.z = self.z + lift; self.lift = lift
    def of(self, s, a): return np.interp(np.asarray(s, float) + self.from_, self.M.s, a)
    def at(self, s, v=0.0): return self.M.at(np.asarray(s, float) + self.from_, v)
    def siding(self, s): return self.of(s, self.has.astype(float)) > .5
    def bed(self, s, v, two):
        """Height of the stones."""
        h = self.of(s, self.z) + np.interp(np.abs(v), BED[:, 0], BED[:, 1])
        return np.where(two, np.maximum(h, self.of(s, self.zs) + np.interp(np.abs(v - self.of(s, self.d)), BED[:, 0], BED[:, 1])), h)
    def columns(self, s, fine):
        """Places across the bed for every s, from north to south, the same number everywhere, and which of them end the sleepers: (v [n, m], columns of the main line's sleepers, those of the siding's)."""
        d = self.of(s, self.d); n = len(s); two = self.siding(s); one = lambda a: np.full(n, float(a))
        north = [3.4, 2.6, 2.1, 1.65, HALF] if fine else [3.0, 1.65, HALF]; south = [HALF, 1.65, 2.1, 2.6, 3.4] if fine else [HALF, 1.65, 3.0]; mid = [.95, 0.0, -.95] if fine else []
        near = np.clip(-d - 2 * HALF, 0, None)   # free stones between the sleepers of the two tracks
        A = [one(v) for v in north + mid] + [one(-HALF)]; k = 3 if fine else 1; B = [-HALF - near * (i + 1) / (k + 1) for i in range(k)]; D = [np.where(-d > 2 * HALF, d + HALF, -HALF)] + [np.where(two, np.minimum(d + v, -HALF - 1e-3), -HALF) for v in mid] + [np.where(two, np.minimum(d, 0) - v, -v) for v in south]
        a, b = len(north) - 1, len(north) + len(mid); c = b + 1 + k; e = c + 1 + len(mid); V = np.stack(A + B + D, 1)
        if fine:   # nothing here is drawn with a ruler: the rim of the bed and the border of the rusty stones wander
            for i, r, q in ((0, .45, 1.9), (1, .28, 1.4), (2, .12, 1.2), (a, .09, .8)): V[:, i] += r * wave(s, q, i + 1)
            for i, r, q in ((1, .45, 1.9), (2, .28, 1.4), (3, .12, 1.2)): V[:, -i] -= r * wave(s, q, i + 20)
            w = np.clip((near - .4) / .4, 0, 1); V[:, b:e + 1] += np.where(two, 0, .09 * wave(s, .8, 31))[:, None]
            for i, k in ((b, 32), (c, 33), (e, 34)): V[:, i] += np.where(two, w, 0) * .09 * wave(s, .8, k)
        return V, (a, b), (c, e)


def noise(P, seed=0):
    """The same small number, -1 to 1, for the same place in every piece."""
    q = np.round(np.asarray(P, float) * 20).astype(np.int64); h = (q[..., 0] * 73856093 ^ q[..., 1] * 19349663 ^ seed * 83492791) & 0xffffffff; h = (h ^ (h >> 13)) * 1274126177 & 0xffffffff; return ((h ^ (h >> 16)) & 0xffff) / 32767.5 - 1


def wave(s, step, seed):
    """A smooth number, -1 to 1, that wanders along the line, the same for the same place in every piece."""
    x = np.asarray(s, float) / step; i = np.floor(x); f = x - i; f = f * f * (3 - 2 * f); h = lambda k: noise(np.stack([k / 20, np.full(k.shape, float(seed))], -1), seed); return h(i) * (1 - f) + h(i + 1) * f


def boxes(b, C, ax, ay, hx, hy, z0, z1, mat, tint, lod, seed=0, faces="TFBLR", grain="y"):
    """Many boxes at once: middle C [n, 2] in the frame of the piece, unit directions ax, ay [n, 2], half sizes, heights of their feet and tops [n]. The picture of the material begins somewhere else on every one."""
    n = len(C)
    if not n: return
    r = np.random.default_rng(seed); o = r.uniform(0, 7, (n, 2)); hx, hy, z0, z1, tint = (np.broadcast_to(np.asarray(q, float), n) for q in (hx, hy, z0, z1, tint)); V, N, T, E = [], [], [], []
    def corner(i, j, z): return np.c_[C + ax * (i * hx)[:, None] + ay * (j * hy)[:, None], z]
    for f in faces:
        if f == "T": q = [corner(-1, -1, z1), corner(1, -1, z1), corner(1, 1, z1), corner(-1, 1, z1)]; m = np.tile([0., 0, 1], (n, 1)); u = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
        else:
            (i0, j0), (i1, j1) = {"F": ((-1, -1), (1, -1)), "B": ((1, 1), (-1, 1)), "L": ((-1, 1), (-1, -1)), "R": ((1, -1), (1, 1))}[f]; q = [corner(i0, j0, z0), corner(i1, j1, z0), corner(i1, j1, z1), corner(i0, j0, z1)]; m = np.c_[{"F": -ay, "B": ay, "L": -ax, "R": ax}[f], np.zeros(n)]
            w = {"F": hx, "B": hx, "L": hy, "R": hy}[f]; h = z1 - z0; u = [(-w, 0 * h), (w, 0 * h), (w, h), (-w, h)] if f in "FB" else [(0 * h, -w), (0 * h, w), (h, w), (h, -w)]
        V.append(np.stack(q, 1)); N.append(np.repeat(m[:, None], 4, 1)); T.append(np.stack([np.c_[a + o[:, 0], c + o[:, 1]] for a, c in u], 1)); E.append(np.repeat(tint[:, None], 4, 1))
    V, N, T, E = (np.concatenate(q) for q in (V, N, T, E)); k = np.arange(len(V))[:, None] * 4; I = np.concatenate([k + [0, 1, 2], k + [0, 2, 3]]); b.emit(V.reshape(-1, 3), I, N.reshape(-1, 3), T.reshape(-1, 2), mat, E.reshape(-1), None, lod, uv_done=True)


def skin(b, L, s, lod, fine):
    """Stones of the bed; from afar the sleepers belong to it as a pattern (track_sleepers)."""
    V, (a0, a1), (c0, c1) = L.columns(s, fine); n, m = V.shape; two = L.siding(s); S = np.repeat(s[:, None], m, 1); P = L.at(S, V); Z = L.bed(S, V, np.repeat(two[:, None], m, 1)); G = ground(P[..., 0], P[..., 1]); d = L.of(s, L.d)[:, None]
    inner = (V < 1.7) & (V > np.where(two[:, None], np.minimum(d, 0), 0) - 1.7); Z = np.where(inner, np.maximum(Z, G + .035), np.where(Z > G, Z, G - .06)); Z[:, 0] = np.minimum(Z[:, 0], G[:, 0] - .12); Z[:, -1] = np.minimum(Z[:, -1], G[:, -1] - .12)
    if fine: Z += noise(P) * np.where(inner, .014, .022)
    else:   # the sleepers' tops are the surface here
        for i in (*range(a0, a1 + 1), *range(c0, c1 + 1)): Z[:, i] = np.maximum(Z[:, i], np.where(i <= a1, L.of(s, L.z), L.of(s, L.zs)) - .012)
    Q = np.dstack([P - b.origin, Z]); flat = Q[..., :2]; o = np.minimum(np.abs(V), np.where(two[:, None], np.abs(V - d), 99)) - HALF; side = np.where(V > 0, -34., np.where(two[:, None] & (V > d), 16., -20.))
    pale = 128 + noise(P, 3) * 26 + side + (-108 - side) * np.exp(-(np.maximum(o, 0) / .32) ** 2); rust = 128 + noise(P, 3) * 26 + 74 * np.exp(-(np.minimum(o, 0) / .25) ** 2)   # where stones of both kinds lie side by side they are equally bright
    def band(i, j, mat, uv=None, more=0, tint=pale):
        if j > i: q = Q[:, i:j + 1]; b.grid(q[::1, ::-1], mat, uv=(flat[:, i:j + 1] if uv is None else uv[:, i:j + 1])[:, ::-1], tint=np.clip(tint[:, i:j + 1] + more, 0, 255)[:, ::-1].reshape(-1), lod=lod, uv_done=True)
    any_ = bool(two.any()); band(0, a0, STONE)
    if fine:
        band(a0, a1, RUST, tint=rust); band(a1, c0, STONE)
        if any_: band(c0, c1, RUST, more=40, tint=rust)
        band(c1, m - 1, STONE)
    else:
        U = S - PITCH * round((np.floor(s.mean() / 400) + .5) * 400 / PITCH)   # the way along the line, from a sleeper near by: beyond 256 m the short program takes a material from 200 on for a pane (format.ts)
        W = np.dstack([U, V]); even = 128 + noise(P, 3) * 26; band(a0, a1, "track_sleepers_rust", W, tint=even); band(a1, c0, STONE)
        if any_: band(c0, c1, "track_sleepers", np.dstack([U, V - d]), tint=even)
        band(c1, m - 1, STONE)
    return Q


def rails(b, L, s, lod, fine):
    """The rails of both tracks as sweeps; a siding's rail that crosses one of the main line lies a hair lower there, so that the two never fight for the same place."""
    d = L.of(s, L.d); z = L.of(s, L.z) + .015; zs = L.of(s, L.zs) + .015; R = [(np.full(len(s), e * RAIL), z, np.ones(len(s), bool)) for e in (1, -1)]
    if L.siding(s).any():
        for e in (1, -1): v = d + e * RAIL; R.append((v, zs - .004 * (np.abs(v + RAIL) < .2), (d < -.095) & L.siding(s)))
    half = HEAD if fine else [(-.045, .0), (-.045, .186)]; prof = np.array(half + [(-x, y) for x, y in half[::-1]]); top = len(half) - 1
    for v, h, on in R:
        k = np.flatnonzero(on)
        if len(k) < 2: continue
        s_, v_, h_ = s[k], v[k], h[k]; P = np.stack([np.c_[L.at(s_, v_ + x) - b.origin, h_ + y] for x, y in prof], 1); along = np.repeat((s_ - s[0])[:, None], 2, 1)
        for j in range(len(prof) - 1):
            a, c = P[:, j], P[:, j + 1]; w = float(np.hypot(*(prof[j + 1] - prof[j]))); q = np.stack([a, c], 1); head = j == top or (fine and abs(j - top) == 1); b.grid(q, STEEL if head else SIDE, uv=np.dstack([along, np.tile([j * .1, j * .1 + w], (len(k), 1))]), lod=lod, uv_done=True, flip=True)


def sleepers(b, L, s0, s1, seed):
    """Sleepers, tie plates and rail anchors between two places of the line."""
    r = np.random.default_rng(seed); k = np.arange(int(np.ceil(s0 / PITCH - .5)), int(np.ceil(s1 / PITCH - .5))); s = (k + .5) * PITCH; d = L.of(s, L.d); two = L.siding(s) & (d < -.02); long = two & (-d < 2 * HALF + .16); sets = []
    sets.append((s, np.where(long, (HALF + d - HALF) / 2, 0), np.where(long, HALF - d / 2, HALF), L.of(s, L.z), 0 * s, [(RAIL, s == s), (-RAIL, s == s)] + [(None, long)], 0))
    q = two & ~long; sets.append((s[q], d[q], np.full(q.sum(), HALF), L.of(s, L.zs)[q], L.of(s, L.yaw)[q], [(RAIL, q[q]), (-RAIL, q[q])], 1))
    for j, (s_, v, h, z, yaw, on, side) in enumerate(sets):
        n = len(s_)
        if not n: continue
        x = s_ + r.normal(0, .016, n); a = np.radians(L.M.turn(x + L.from_) + yaw + r.normal(0, .55, n)); ax = np.c_[np.cos(a), np.sin(a)]; ay = np.c_[-ax[:, 1], ax[:, 0]]; c = L.at(x, v + r.normal(0, .022, n)) - b.origin; up = z + r.normal(0, .007, n)
        old = r.random(n); tint = np.clip(np.where(old < .12, 205, np.where(old < .3, 60, 118)) + r.normal(0, 22, n) + (16 if side else 0), 0, 255); boxes(b, c, ax, ay, WIDE + r.normal(0, .005, n), h + r.normal(0, .02, n), up - THICK, up, TIE, tint, FINE, seed + 11 * j)
        for i, (o, w) in enumerate(on):
            if o is None:   # plates of the siding's rails on the long sleepers of the switch
                pairs = [(L.of(s_, L.d) + e * RAIL, w & (L.of(s_, L.d) + e * RAIL < (RAIL - .3)) & (np.abs(L.of(s_, L.d) + e * RAIL + RAIL) > .34)) for e in (1, -1)]
            else: pairs = [(v * 0 + (L.of(s_, L.d) if side else 0) + o, w)]
            for e, (p, u) in enumerate(pairs):
                m = int(u.sum())
                if not m: continue
                q = L.at(x, p)[u] - b.origin; t = up[u] + .001; boxes(b, q, ax[u], ay[u], .098, .178, t - .01, t + .013, PLATE, np.clip(120 + r.normal(0, 30, m), 0, 255), FINE, seed + 100 * j + 10 * i + e + 1)
                g = r.random(m) < .62; f = np.where(r.random(m) < .5, -1.0, 1.0); boxes(b, (q + ax[u] * (f * (WIDE + .024))[:, None])[g], ax[u][g], ay[u][g], .02, .098, t[g] - .012, t[g] + .034, SIDE, 70, FINE, seed + 100 * j + 10 * i + e + 5, faces="TFBLR")


def signal(b, L, s):
    """The cantilever signal bridge west of the Michael Street deck: one mast north of the line, a truss of 10.8 by 1.8 m that hangs over both tracks, 8.5 to 10.7 m above the rails (lidar), light metal (photograph)."""
    p = L.at(s) - b.origin; z = float(L.of(s, L.z)) + .2; G, D = "galvanized", "paint_black"
    with b.at(p[0], p[1], z, rot=float(L.M.turn(s + L.from_))):   # x along the line, y to the north
        foot = b.ground(*(L.at(s, 5.2) - b.origin)) - z; b.box(-.75, .75, 4.45, 5.95, foot - .4, foot + .28, "concrete_smooth"); w = .23
        n = 16; a = np.linspace(0, 2 * np.pi, n + 1)
        for m, lod in ((n, FINE), (6, COARSE)): a = np.linspace(0, 2 * np.pi, m + 1); b.grid(np.stack([np.c_[np.cos(a) * w, np.sin(a) * w + 5.2, np.full(m + 1, h)] for h in (foot + .28, 10.6)], 1), G, lod=lod)
        b.box(-.45, .45, 4.75, 5.65, foot + .28, foot + .33, G, skip="D", lod=FINE); y0, y1, x, lo, hi, t = -4.9, 5.9, .88, 8.42, 10.62, .055
        for e in (-1, 1):
            for h in (lo, hi): b.box(e * x - t, e * x + t, y0, y1, h - t, h + t, G)
            ys = np.linspace(y0, y1, 9)
            for i, y in enumerate(ys):
                b.box(e * x - .035, e * x + .035, y - .035, y + .035, lo, hi, G, skip="TD", lod=(0, 1))
                if i < 8:   # slanted bars, up and down by turns
                    u, v = (lo, hi) if i % 2 else (hi, lo); q = np.array([(e * x, y, u), (e * x, ys[i + 1], v)]); bar(b, *q, .028, G, (0, 1))
        for y in np.linspace(y0, y1, 9):
            for h in (lo, hi): b.box(-x, x, y - .035, y + .035, h - .035, h + .035, G, skip="LR", lod=(0, 1))
        b.box(-.42, .42, y0, y1, lo + .05, lo + .085, "grating", lod=ALL)   # the walkway
        for c in (0.0, float(L.of(s, L.d))):   # over every track a head for each direction, hung on the sides of the truss
            for e in (-1, 1): head(b, e * (x + .16), c + e * .0, 9.0, e)
        for e in (-.19, .19): b.box(e - .018, e + .018, 5.50, 5.536, foot + .3, 10.9, G, skip="D", lod=(0, 1))
        for h in np.arange(foot + .6, 10.8, .305): b.box(-.19, .19, 5.505, 5.53, h - .011, h + .011, G, skip="LR", lod=FINE)
        b.box(-.55, .1, 4.15, 4.5, foot + .5, foot + 1.75, G, lod=ALL); b.box(-.35, -.1, 4.24, 4.41, foot - .1, foot + .5, G, skip="TD", lod=(0, 1)); b.collide_box(-.3, .3, 4.9, 5.5, foot, 8.4); b.collide_box(-.55, .1, 4.15, 4.5, foot - .2, foot + 1.75)
        b.shadow_box(-x, x, y0, y1, lo - .05, lo + .06); b.shadow_box(-x, x, y0, y1, hi - .05, hi + .06); b.shadow_box(-w, w, 5.2 - w, 5.2 + w, foot, 10.6)


def bar(b, p, q, r, mat, lod):
    """A thin square bar from one point to another."""
    p, q = np.asarray(p, float), np.asarray(q, float); a = (q - p) / np.linalg.norm(q - p); u = np.cross(a, (0, 0, 1.0)); u /= np.linalg.norm(u); v = np.cross(a, u); R = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]) * r; P = np.stack([np.stack([e + u * i + v * j for i, j in R]) for e in (p, q)], 0); b.grid(P, mat, sharp_v=[1, 2, 3], lod=lod, flip=True)


def head(b, x, y, z, e):
    """Three lamps one above the other before a black board, each under a hood; dark: signals of this line light up when a train comes near."""
    D = "paint_black"; b.box(x - .012, x + .012, y - .26, y + .26, z, z + 1.32, D); b.box(x - e * .16 - .09, x - e * .16 + .09, y - .13, y + .13, z + .1, z + 1.22, D, lod=(0, 1)); a = np.linspace(-.15, np.pi + .15, 9)
    for k in range(3):
        h = z + .26 + .40 * k; P = np.stack([np.c_[np.full(9, x + e * f), y + np.cos(a) * .115, h + np.sin(a) * .115] for f in (.012, .28)], 0)
        for flip in (False, True): b.grid(P, D, flip=flip, lod=FINE)
        c = np.linspace(0, 2 * np.pi, 13)[:-1]; o = np.c_[np.full(12, x + e * .016), y + np.cos(c) * .1 * e, h + np.sin(c) * .1]; b.poly(o, "glass_dark", lod=FINE)


def hut(b, L, s):
    """The signal hut beside the points of the siding, and the small box at its side (photograph and lidar: 3.0 by 2.7 m, 2.85 m high, white)."""
    v = 5.7; p = L.at(s, v) - b.origin; z = b.ground(*p); W, G = "metal_panel_light", "galvanized"
    with b.at(p[0], p[1], z, rot=float(L.M.turn(s + L.from_))):
        b.box(-1.62, 1.62, -1.45, 1.45, -.4, .16, "concrete_smooth"); b.box(-1.5, 1.5, -1.33, 1.33, .16, 2.62, W, skip="TD"); b.box(-1.6, 1.6, -1.43, 1.43, 2.62, 2.7, W); b.poly([(-1.6, -1.43, 2.7), (1.6, -1.43, 2.7), (1.6, 0, 2.86), (-1.6, 0, 2.86)], W); b.poly([(1.6, 1.43, 2.7), (-1.6, 1.43, 2.7), (-1.6, 0, 2.86), (1.6, 0, 2.86)], W)
        for x, q in ((1.6, [(1.6, -1.43, 2.7), (1.6, 1.43, 2.7), (1.6, 0, 2.86)]), (-1.6, [(-1.6, 1.43, 2.7), (-1.6, -1.43, 2.7), (-1.6, 0, 2.86)])): b.poly(q, W)
        with b.lod((0, 1)):
            b.box(1.5, 1.53, -.48, .48, .2, 2.25, G, skip="L"); b.box(1.53, 1.6, .3, .36, 1.05, 1.3, "paint_black"); b.box(1.5, 1.66, -.95, -.65, .9, 1.5, G, skip="L"); b.box(1.53, 2.3, -.6, .6, -.3, .12, "grating")
        for y in (-.9, 0, .9): b.box(-1.53, -1.5, y - .02, y + .02, .16, 2.62, G, skip="R", lod=FINE)
        b.box(-.6, .6, 1.9, 2.75, -.3, 1.45, W); b.box(-.66, .66, 1.84, 2.81, 1.45, 1.51, W); b.collide_box(-1.62, 1.62, -1.45, 1.45, -.3, 2.8); b.collide_box(-.66, .66, 1.84, 2.81, -.3, 1.5); b.shadow_box(-1.55, 1.55, -1.38, 1.38, 0, 2.75)


def make(job):
    """One piece of the line; runs in a process of its own."""
    i, s0, s1, extra, L = job; near = s1 > -STEP - 1 and s0 < L.length + STEP + 1; n = max(2, int(round((s1 - s0) / 1.6)) + 1); c = L.at((s0 + s1) / 2); b = Building(f"rails-{i:02d}", origin=(round(float(c[0]), 2), round(float(c[1]), 2)), angle=0); b.name = None; b.services = None; b.note(NOTE)
    if near: skin(b, L, np.linspace(s0, s1, n), FINE, True)
    Q = skin(b, L, np.linspace(s0, s1, max(2, int(round((s1 - s0) / 8)) + 1)), (1,) if near else (0, 1), False); skin(b, L, np.linspace(s0, s1, max(2, int(round((s1 - s0) / 16)) + 1)), FAR, False)
    if near: rails(b, L, np.linspace(s0, s1, max(2, int(round((s1 - s0) / 4)) + 1)), FINE, True); sleepers(b, L, s0, s1, 1000 + i * 17)
    rails(b, L, np.linspace(s0, s1, max(2, int(round((s1 - s0) / 8)) + 1)), (1,) if near else (0, 1), False)
    k, m = Q.shape[:2]; q = np.arange(k * m).reshape(k, m); T = np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4); I = np.concatenate([T[:, [0, 1, 2]], T[:, [0, 2, 3]]]); P = Q.reshape(-1, 3); f = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])[:, 2]; I = np.where((f < 0)[:, None], I[:, ::-1], I)
    if s1 > 0 and s0 < L.length: b.collide(P, I[np.abs(f) > 1e-4])
    for what, s in extra: {"signal": signal, "hut": hut}[what](b, L, s)
    b.save(budget=(40000, 6000, 900), quiet=True); return i, b.stats["tris"], b.stats["warnings"], b.origin.tolist()


def main():
    import multiprocessing as mp
    a = argparse.ArgumentParser(); a.add_argument("--only", nargs="*"); a.add_argument("--jobs", type=int, default=8); a = a.parse_args(); t0 = time.time(); L = Line(); n = int(round(L.length / STEP)); cut = np.linspace(0, L.length, n + 1); near = lambda x, y: float(L.M.s[np.argmin(((L.M.p - [x, y]) ** 2).sum(1))] - L.from_)
    things = [("signal", near(-142.4, 579.0)), ("hut", near(-219.6, 613.9))]; cut = np.r_[cut, L.length + STEP * np.arange(1, int(BEYOND / STEP) + 1)]; m = len(cut) - 1; back = -STEP * np.arange(int(BEYOND / STEP) + 1); W = [(cut[i], cut[i + 1]) for i in range(m)] + [(back[i + 1], back[i]) for i in range(len(back) - 1)]   # on the campus from west to east, then those east of it, then those west of it
    jobs = [(i, *w, [t for t in things if w[0] <= t[1] < w[1]], L) for i, w in enumerate(W) if not a.only or f"{i:02d}" in a.only]; n = len(W)
    with mp.Pool(min(a.jobs, len(jobs))) as p: out = p.map(make, jobs, chunksize=1)
    for i, t, w, _ in out: [print(f"  ! rails-{i:02d}", x) for x in w]
    t = np.array([t for _, t, _, _ in out]); print(f"{len(out)} pieces of {L.length:.0f} m, points of the siding at {L.points - L.from_:.0f} m; triangles {t.sum(0).tolist()}, largest {t.max(0).tolist()}; {time.time() - t0:.1f} s")
    if not a.only:
        for f in glob.glob(os.path.join(building.OUT, "rails-*.npz")) + glob.glob(os.path.join(building.OUT, "index", "rails-*.json")):
            if int(os.path.basename(f)[6:].split(".")[0]) >= n: os.remove(f)


if __name__ == "__main__": main()
