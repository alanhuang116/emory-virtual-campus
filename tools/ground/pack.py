"""Write the planar ground mesh in pieces of 256 x 256 m: .cache/ground/stage/flat/<row><column>.bin.gz (row 0 = south) and ground.json (what all of them have in common).
bake.mjs makes the tiles of the browser out of them; other tools read them through drawn.py.

A file: u32 length of a JSON text, the text {"sections": {name: {at, n, w}}, "soil": [first column, first row, columns, rows], "hollow": [the same]}, then the sections; `at` counts from the end of the text.
Little-endian sections, each value split into byte planes and stored as differences where that helps gzip.  Order: the 8 x 8 tiles of 32 m (row by row from the south-west corner of the
piece), then its 4 x 4 tiles of 64 m.  Per tile: vertices x, y in 1/256 m from the tile's south-west corner, distance to the nearest
soft edge in cm (255 = far), kerb upstand in mm; faces with material code, flags (1 = outside the kerb: takes the upstand, 2 = blends into soft ground, 4 = under a building: coarse, 8 x kind of stone flags; on bricks 8 = basket weave, 16 = set on end along a line; on concrete 8 = square pavers),
paving frame (0 none, n > 0 walk chain n, n < 0 fixed direction -(n+1)/250 quarter turns; on beds 0 pine straw, -1 bark, -2 pine straw in the sunk strip along a wall) and triangle count; kerb faces (x0 y0 x1 y1, h0 h1 mm).
Walk chains that the piece uses: ci number, cn points, cw width in 5 cm, cv wear (age 0-3 + 4 x how far the skin has gone 0-3), cx, cy.
soil, hollow: this piece of the maps of soil.py with a border of one cell, differences along the rows.
Triangles are walked from neighbour to neighbour: op 0-2 = share that edge (a b, b c, c a) of the triangle before and add one vertex, op 3 = three new
corners.  A vertex code counts back from the next unused vertex: 0 is the next new one.
Read by src/world/terrain/data.ts.
"""
import gzip, json, os, pickle
import numpy as np
from gcommon import *


def zz(v): v = np.asarray(v, np.int64); return ((v << 1) ^ (v >> 63)).astype(np.uint32)


def walk(tri):
    """Triangle order and codes for one face; tri: list of ccw triples."""
    n = len(tri); E = {}
    for i, t in enumerate(tri):
        for k in range(3): E[t[k], t[(k + 1) % 3]] = i
    seen = [False] * n; out = []; stack = []; left = 0
    def free(t): return sum(1 for k in range(3) if (j := E.get((t[(k + 1) % 3], t[k]))) is not None and not seen[j])
    last = None
    while True:
        nxt = None
        if last is not None:
            best = 9
            for k in range(3):
                a, b = last[k], last[(k + 1) % 3]; j = E.get((b, a))
                if j is None or seen[j]: continue
                t = tri[j]; q = t.index(b); t = (t[q], t[(q + 1) % 3], t[(q + 2) % 3]); f = free(t)
                if f < best: best = f; nxt = (k, j, t)
        if nxt is None:
            while left < n and seen[left]: left += 1
            if left == n: break
            nxt = (3, left, tuple(tri[left]))
        k, j, t = nxt; seen[j] = True; out.append((k, t)); last = t
    return out


QUAD = [(-108, -45), (-52, -42), (-12, -14), (24, 8), (44, 30), (34, 44), (-18, 30), (-54, 34), (-90, -20)]  # the old walks of the Quadrangle: pebbles show everywhere (photographs)


def wear(line, k, tone):
    """How old a concrete walk is (0 new .. 3 old, from its brightness in the aerial photo) + 4 x how far the smooth skin has gone (0 .. 3: a draw, the photo does not show it)."""
    import zlib
    import shapely
    m = line[len(line) // 4: len(line) - len(line) // 4] if len(line) > 6 else line; r = zlib.crc32(np.rint(line[0] * 4).astype(np.int32).tobytes()) % 100
    if shapely.contains_xy(shapely.Polygon(QUAD), *m.mean(0)): return 3 + 4 * 2
    y = 1.0 if tone is None else float(np.median(tone[np.clip(((Y1 - m[:, 1]) / SIZE * 2048).astype(int), 0, 2047), np.clip(((m[:, 0] - X0) / SIZE * 2048).astype(int), 0, 2047)]))
    age = 0 if y > 1.28 else 1 if y > 1.06 else 2 if y > .84 else 3; return age + 4 * (0 if age == 0 else 3 if r < 12 else 2 if r < 24 else 1 if r < 45 else 0)


PIECE = 256; NP = 6  # metres, pieces per side


def piece(T, chains, tone, soil, hollow, px, py):
    S = {}; put = lambda k, a: S.setdefault(k, []).append(np.asarray(a)); used = set(); ntri = [0, 0]
    for k in ("op", "vx", "tile", "x", "y", "e", "up", "mat", "flag", "frame", "ntri", "kx", "ky", "kdx", "kdy", "kh", "ci", "cn", "cw", "cv", "cx", "cy"): put(k, np.zeros(0, np.uint8))
    for lod, m in ((0, 8), (1, 4)):
        for iy in range(m):
            for ix in range(m):
                v = T.get((lod, px * m + ix, py * m + iy))
                if not v or not v[0]: put("tile", np.zeros(4, np.uint32)); continue
                faces, ks, xy, e, dl = v; xy = xy.astype(np.int64); faces = sorted(faces, key=lambda f: (f[0], f[1])); tri = np.concatenate([f[2] for f in faces]).astype(np.int64)
                ops, codes, order, seq = [], [], {}, []
                def code(v):
                    i = order.get(v)
                    if i is None: i = order[v] = len(seq); seq.append(v); return 0
                    return len(seq) - i
                for f in faces:
                    for k, t in walk([tuple(int(x) for x in t) for t in f[2]]): ops.append(k); codes.extend([code(t[2])] if k < 3 else [code(v) for v in t])
                xy, e, dl = xy[seq].astype(np.int64), e[seq], dl[seq]; put("op", np.array(ops, np.uint8)); put("vx", np.array(codes, np.uint32)); used |= {f[1] for f in faces if f[1] > 0 and f[0] != 6}
                put("tile", np.array([len(xy), len(faces), len(tri), len(ks)], np.uint32)); d = np.diff(xy, axis=0, prepend=np.zeros((1, 2), np.int64)); put("x", zz(d[:, 0])); put("y", zz(d[:, 1])); put("e", e); put("up", dl)
                put("mat", np.array([f[0] for f in faces], np.uint8)); put("flag", np.array([f[3] | f[4] * 2 | f[5] * 4 for f in faces], np.uint8)); put("frame", zz([f[1] for f in faces])); put("ntri", np.array([len(f[2]) for f in faces], np.uint32))
                if len(ks): k = ks.astype(np.int64); put("kx", zz(k[:, 0])); put("ky", zz(k[:, 1])); put("kdx", zz(k[:, 2] - k[:, 0])); put("kdy", zz(k[:, 3] - k[:, 1])); put("kh", np.clip(k[:, 4:], 0, 255).astype(np.uint8).ravel())
                ntri[lod] += len(tri)
    for c in sorted(used):
        l, w = chains[c - 1][:2]; q = np.rint((l - [X0, Y0]) * 128).astype(np.int64); d = np.diff(q, axis=0, prepend=np.zeros((1, 2), np.int64)); put("ci", np.array([c], np.uint32)); put("cn", np.array([len(q)], np.uint32)); put("cw", np.array([min(255, round(float(np.median(w)) * 20))], np.uint8)); put("cv", np.array([wear(l, c, tone)], np.uint8)); put("cx", zz(d[:, 0])); put("cy", zz(d[:, 1]))
    def window(a, res, more):  # columns from the west, rows from the north
        n = a.shape[0]; c0 = int(px * PIECE / res) - 1; r1 = int((1440 - py * PIECE) / res) + more; c1, r0 = c0 + int(PIECE / res) + 1 + more, r1 - int(PIECE / res) - 1 - more; c0, r0 = max(c0, 0), max(r0, 0); c1, r1 = min(c1, n), min(r1, n); w = a[r0:r1, c0:c1].astype(np.uint8); d = w.copy(); d[:, 1:] -= w[:, :-1]; return d, [c0, r0, c1 - c0, r1 - r0]
    d, soilBox = window(soil, 2, 1); [put("soil", d[..., k].ravel()) for k in range(4)]; d, hollowBox = window(hollow, 1, 2); put("hollow", d.ravel())
    blob, table = b"", {}
    for k, a in S.items():
        a = np.concatenate([np.ravel(x) for x in a]); w = 1 if a.max(initial=0) < 256 else 2 if a.max(initial=0) < 65536 else 3; a = a.astype(np.uint32); raw = b"".join(((a >> (8 * i)) & 255).astype(np.uint8).tobytes() for i in range(w)); table[k] = dict(at=len(blob), n=len(a), w=w); blob += raw
    head = json.dumps(dict(sections=table, soil=soilBox, hollow=hollowBox), separators=(",", ":")).encode(); head += b" " * (-len(head) % 4); z = gzip.compress(len(head).to_bytes(4, "little") + head + blob, 9, mtime=0)
    return px, py, z, ntri


def main():
    from multiprocessing import Pool
    T = pickle.load(open(os.path.join(WORK, "tiles.pkl"), "rb")); G = pickle.load(open(os.path.join(WORK, "prep.pkl"), "rb")); f = os.path.join(WORK, "macro.npy"); tone = np.array(np.load(f, mmap_mode="r")[..., 3]) if os.path.exists(f) else None  # of the run before: walks hardly move
    M = np.load(os.path.join(WORK, "soil.npz")); jobs = [({k: v for k, v in T.items() if k[1] // (8 if k[0] == 0 else 4) == px and k[2] // (8 if k[0] == 0 else 4) == py}, G["chains"], tone, M["soil"], M["hollow"], px, py) for py in range(NP) for px in range(NP)]; d = os.path.join(STAGE, "flat"); os.makedirs(d, exist_ok=True); sizes = [0] * (NP * NP); nt = np.zeros(2, int)
    with Pool(12) as p:
        for px, py, z, n in p.starmap(piece, jobs): open(os.path.join(d, f"{py}{px}.bin.gz"), "wb").write(z); sizes[py * NP + px] = len(z); nt += n
    json.dump(dict(x0=X0, y0=Y0, tiles=[45, 23], size=[32, 64], piece=PIECE, pieces=NP, heights=json.load(open(os.path.join(WORK, "height_core.json")))), open(os.path.join(d, "ground.json"), "w"))
    print("pieces", sum(sizes) // 1000, "kB together, largest", max(sizes) // 1000, "kB, those round the start", [sizes[py * NP + px] // 1000 for py in (1, 2) for px in (1, 2)], "triangles", nt.tolist())


if __name__ == "__main__": main()
