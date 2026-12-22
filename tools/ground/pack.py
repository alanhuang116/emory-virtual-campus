"""Write the planar ground mesh for the browser: public/assets/ground/ground.bin.gz (+ ground.json with the section table).

Little-endian sections, each value split into byte planes and stored as differences where that helps gzip.  Order: all 32 m tiles (row by row from the
south-west corner of the core box), then all 64 m tiles.  Per tile: vertices x, y in 1/256 m from the tile's south-west corner, distance to the nearest
soft edge in cm (255 = far), kerb upstand in mm; faces with material code, flags (1 = outside the kerb: takes the upstand, 2 = blends into soft ground, 4 = under a building: coarse),
walk chains (cn points, cw width in 5 cm, cv wear: age 0-3 + 4 x how far the skin has gone 0-3); paving frame (0 none, n > 0 chain n-1, n < 0 fixed direction -(n+1)/250 quarter turns; on beds 0 pine straw, -1 bark) and triangle count; kerb faces (x0 y0 x1 y1, h0 h1 mm).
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


def main():
    T = pickle.load(open(os.path.join(WORK, "tiles.pkl"), "rb")); G = pickle.load(open(os.path.join(WORK, "prep.pkl"), "rb")); S = {}; put = lambda k, a: S.setdefault(k, []).append(np.asarray(a))
    ntri = [0, 0]; nv = [0, 0]
    f = os.path.join(WORK, "macro.npy"); tone = np.load(f, mmap_mode="r")[..., 3] if os.path.exists(f) else None  # of the run before: walks hardly move
    used = sorted({f[1] for t, v in T.items() if v for f in v[0] if f[1] > 0}); remap = {c: i + 1 for i, c in enumerate(used)}
    for lod, n in ((0, 45), (1, 23)):
        for iy in range(n):
            for ix in range(n):
                v = T.get((lod, ix, iy))
                if not v or not v[0]: put("tile", np.zeros(4, np.uint32)); continue
                faces, ks, xy, e, dl = v; xy = xy.astype(np.int64); faces = sorted(faces, key=lambda f: (f[0], f[1])); tri = np.concatenate([f[2] for f in faces]).astype(np.int64)
                ops, codes, order, seq = [], [], {}, []
                def code(v):
                    i = order.get(v)
                    if i is None: i = order[v] = len(seq); seq.append(v); return 0
                    return len(seq) - i
                for f in faces:
                    for k, t in walk([tuple(int(x) for x in t) for t in f[2]]): ops.append(k); codes.extend([code(t[2])] if k < 3 else [code(v) for v in t])
                xy, e, dl = xy[seq].astype(np.int64), e[seq], dl[seq]; put("op", np.array(ops, np.uint8)); put("vx", np.array(codes, np.uint32))
                put("tile", np.array([len(xy), len(faces), len(tri), len(ks)], np.uint32)); d = np.diff(xy, axis=0, prepend=np.zeros((1, 2), np.int64)); put("x", zz(d[:, 0])); put("y", zz(d[:, 1])); put("e", e); put("up", dl)
                put("mat", np.array([f[0] for f in faces], np.uint8)); put("flag", np.array([f[3] | f[4] * 2 | f[5] * 4 for f in faces], np.uint8)); put("frame", zz([remap[f[1]] if f[1] > 0 else f[1] for f in faces])); put("ntri", np.array([len(f[2]) for f in faces], np.uint32))
                if len(ks): k = ks.astype(np.int64); put("kx", zz(k[:, 0])); put("ky", zz(k[:, 1])); put("kdx", zz(k[:, 2] - k[:, 0])); put("kdy", zz(k[:, 3] - k[:, 1])); put("kh", np.clip(k[:, 4:], 0, 255).astype(np.uint8).ravel())
                ntri[lod] += len(tri); nv[lod] += len(xy)
    for c in used: q = np.rint((G["chains"][c - 1][0] - [X0, Y0]) * 128).astype(np.int64); d = np.diff(q, axis=0, prepend=np.zeros((1, 2), np.int64)); put("cn", np.array([len(q)], np.uint32)); put("cw", np.array([min(255, round(float(np.median(G["chains"][c - 1][1])) * 20))], np.uint8)); put("cv", np.array([wear(G["chains"][c - 1][0], c, tone)], np.uint8)); put("cx", zz(d[:, 0])); put("cy", zz(d[:, 1]))
    blob, table = b"", {}
    for k, a in S.items():
        a = np.concatenate([np.ravel(x) for x in a]); w = 1 if a.dtype == np.uint8 or a.max(initial=0) < 256 else 2 if a.max(initial=0) < 65536 else 3; a = a.astype(np.uint32); raw = b"".join(((a >> (8 * i)) & 255).astype(np.uint8).tobytes() for i in range(w)); table[k] = dict(at=len(blob), n=len(a), w=w); blob += raw
    z = gzip.compress(blob, 9, mtime=0); open(os.path.join(OUT, "ground.bin.gz"), "wb").write(z); json.dump(dict(x0=X0, y0=Y0, tiles=[45, 23], size=[32, 64], chains=len(used), sections=table, heights=json.load(open(os.path.join(WORK, "height_core.json")))), open(os.path.join(OUT, "ground.json"), "w"))
    print("ground.bin.gz", len(z) // 1000, "kB raw", len(blob) // 1000, "kB; vertices", nv, "triangles", ntri, {k: len(gzip.compress(blob[t["at"]:t["at"] + t["n"] * t["w"]], 6)) // 1000 for k, t in table.items()})


if __name__ == "__main__": main()
