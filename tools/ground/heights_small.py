"""The heights once more for the browser, a third of the size: world.json terrain.small, public/assets/ground/heights.bin.gz (gzip), read by src/world/terrain/heights.ts.

A pyramid: every 64th sample as it is, then the samples half way between, first along the rows, then along the columns, down to every sample.  Each is guessed from its neighbours of the
coarser grid (cubic) and only the rest is stored, in steps of STEP (2.5 mm units), and only when the guess is off by more than the place allows: 1 cm on paving and a metre round it,
2 cm on lawn, 4 cm in woods and private gardens.  Inside buildings as on paving: one walks there too (the ground floors of the parking decks, arcades, passages).  Outer grid (8 m): 3 cm.  height_core.bin.gz stays the exact file for all tools.

The numbers are sorted into streams by level and by how uneven the neighbourhood is, so that the many zeros lie together; each stream packs 1, 2, 4 or 8 of them into a byte.
File, little-endian: for the core, then the outer grid: 30 x 3 u32 (bits per number 8, 4, 2 or 1; bytes of the packed numbers; bytes of the overflow), the top samples u16, then per stream the
packed numbers (low bits first; the highest value means: more in the overflow) and the overflow (u8, 255 = u16 follows in the list behind them)."""
import gzip, json, os, pickle, sys, zlib
import numpy as np, cv2, shapely
from scipy import ndimage as ndi
from gcommon import *

TOP, EDGES, STEP, OUTER_STEP = 64, (1, 4, 10, 24, 60), 8, 24
ALLOW = dict(paving=4, lawn=8, wild=16, house=4)


def lattice(R, s, ph):
    """Rows and columns of the samples that phase ph of level s adds, their guess and the class of their neighbourhood."""
    nr, nc = R.shape; r = np.arange(0, nr, 2 * s) if ph == 0 else np.arange(s, nr, 2 * s); c = np.arange(s, nc, 2 * s) if ph == 0 else np.arange(0, nc, s); n = nc if ph == 0 else nr; k = c if ph == 0 else r
    at = lambda o: (lambda j: R[np.ix_(r, j)] if ph == 0 else R[np.ix_(j, c)])(np.clip(k + o * s, 0, n - 1)); A, B, C, D = at(-3), at(-1), at(1), at(3); one = k + s >= n; two = ~one & ((k - 3 * s < 0) | (k + 3 * s >= n))
    p = (9 * (B + C) - A - D + 8) >> 4; act = (np.abs(B - C) >> 1) + (np.abs(2 * B - A - C) >> 1) + (np.abs(2 * C - B - D) >> 1); one, two = (one[None], two[None]) if ph == 0 else (one[:, None], two[:, None])
    p = np.where(one, B, np.where(two, (B + C + 1) >> 1, p)); act = np.where(one, 0, np.where(two, np.abs(B - C) >> 1, act)); return r, c, p, act


def group(s, ph): return 0 if s > 2 else (1 if s == 2 else 3) + ph


def packed(v):
    """The way of packing that gzip likes best: (bits, numbers, overflow)."""
    best = None
    for bits in (8, 4, 2, 1):
        per, t = 8 // bits, (1 << bits) - 1; w = np.minimum(v, t); w = np.pad(w, (0, -len(w) % per)).reshape(-1, per); b = np.zeros(len(w), np.uint8)
        for i in range(per): b |= (w[:, i] << (bits * i)).astype(np.uint8)
        e = v[v >= t] - t; x = np.minimum(e, 255).astype(np.uint8).tobytes() + (e[e >= 255] - 255).astype("<u2").tobytes(); size = len(zlib.compress(b.tobytes(), 9)) + len(zlib.compress(x, 9))
        if best is None or size < best[0]: best = size, bits, b.tobytes(), x, int((e >= 0).sum())
    return best[1:]


def encode(H, allow, step):
    """Bytes of one grid and what the browser gets back."""
    H = H.astype(np.int64); R = np.zeros_like(H); R[::TOP, ::TOP] = H[::TOP, ::TOP]; S = [[] for _ in range(30)]; s = TOP // 2; edges = np.array(EDGES) * step // 8
    while s:
        for ph in (0, 1):
            r, c, p, act = lattice(R, s, ph); i = np.ix_(r, c); e = H[i] - p; ok = np.minimum(allow[i], step // 2) if s >= 4 else allow[i]; a = np.abs(e); q = np.where(a <= ok, 0, np.minimum((a - np.minimum(ok, a) + step - 1) // step, (a + step // 2) // step)); q = np.where(e < 0, -q, q); R[i] = p + q * step
            z = np.where(q < 0, -2 * q - 1, 2 * q).ravel(); k = np.digitize(act.ravel(), edges)
            for j in range(6): S[group(s, ph) * 6 + j].append(z[k == j])
        s //= 2
    head, body = [], []
    for v in S: bits, b, x, over = packed(np.concatenate(v) if v else np.zeros(0, np.int64)); head += [bits, len(b), over]; body += [b, x]
    assert R.min() >= 0 and R.max() < 65536; return np.array(head, "<u4").tobytes() + H[::TOP, ::TOP].astype("<u2").tobytes() + b"".join(body), R


def grid(info, folder):
    b = np.frombuffer(gzip.open(os.path.join(folder, info["file"])).read(), np.uint8); n = info["cols"] * info["rows"]; z = b[:n].astype(np.int64) | (b[n:2 * n].astype(np.int64) << 8); return np.cumsum(np.cumsum(((z >> 1) ^ -(z & 1)).reshape(info["rows"], info["cols"]), 1), 0) & 65535


def allowance(folder, houses):
    """Error that the place allows, for every sample of the core."""
    w = json.load(open(os.path.join(WORLD, "world.json"), encoding="utf8"))["surface"]; f = os.path.join(folder, "world", "surface.bin.gz"); S = np.frombuffer(gzip.open(f if os.path.exists(f) else os.path.join(WORLD, "surface.bin.gz")).read(), np.uint8).reshape(w["rows"], w["cols"]); names = w["labels"] if "labels" in w else w["classes"]
    t = np.full(S.shape, ALLOW["lawn"], np.uint8)
    for i, n in enumerate(names):
        if any(k in n for k in ("concrete", "brick", "stone", "street", "track", "court", "kerb", "deck")): t[S == i] = ALLOW["paving"]
        elif any(k in n for k in ("wood", "litter", "private", "bare", "golf")) and "deck" not in n: t[S == i] = ALLOW["wild"]
    t = ndi.minimum_filter(t, 5); m = np.zeros(S.shape, np.uint8)
    for g in shapely.get_parts(shapely.buffer(shapely.get_parts(houses), -2.0)):
        if not g.is_empty: cv2.fillPoly(m, [np.round((np.array(g.exterior.coords) - [X0, Y1]) * [2, -2]).astype(np.int32)], 1)
    t[m > 0] = ALLOW["house"]; return np.pad(t[::2, ::2], ((0, 1), (0, 1)), mode="edge").astype(np.int64)


def main():
    f = os.path.join(STAGE, "record.json"); r = json.load(open(f, encoding="utf8")) if os.path.exists(f) else {}; w = json.load(open(os.path.join(WORLD, "world.json"), encoding="utf8"))["terrain"]; core, there = (r["terrain.core"], STAGE) if "terrain.core" in r else (w["core"], os.path.join(ROOT, "public", "assets"))
    H = grid(core, there); a, R = encode(H, allowance(STAGE, pickle.load(open(os.path.join(WORK, "final.pkl"), "rb"))["buildings"]), STEP); O = grid(w["outer"], os.path.join(ROOT, "public", "assets")); b, Q = encode(O, np.full(O.shape, OUTER_STEP // 2, np.int64), OUTER_STEP)
    raw = np.array([len(a)], "<u4").tobytes() + a + b; z = gzip.compress(raw, 9, mtime=0); os.makedirs(os.path.join(STAGE, "ground"), exist_ok=True); open(os.path.join(STAGE, "ground", "heights.bin.gz"), "wb").write(z); record("terrain.small", dict(file="ground/heights.bin.gz", steps=[STEP, OUTER_STEP]))
    e = np.abs(R - H) * .0025; print("heights.bin.gz", len(z) // 1000, "kB; core: half of all heights within", round(float(np.median(e)) * 100, 1), "cm, 99 % within", round(float(np.percentile(e, 99)) * 100, 1), "cm; outer within", round(float(np.abs(Q - O).max()) * .25, 1), "cm")
    return R, Q


if __name__ == "__main__": main()
