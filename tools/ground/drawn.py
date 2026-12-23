"""The drawn ground as flat pieces (.cache/ground/flat: what is published, .cache/ground/stage/flat: what waits; format: pack.py), for tools that fit something to the paving.

  import drawn; xy, mat = drawn.triangles()    finest level: corners [n, 3, 2] in campus metres (x east, y north), material code [n] of src/world/terrain/material.ts, 0 under buildings
  drawn.stamp()                                changes when the pieces do (for a cache)
"""
import glob, gzip, json, os
import numba, numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))


def files(root=None): return sorted(glob.glob(os.path.join(root or os.path.join(ROOT, ".cache", "ground"), "flat", "*.bin.gz")))


def stamp(root=None):
    q = [os.stat(f) for f in files(root)]; return f"{max(s.st_mtime_ns for s in q):x}-{sum(s.st_size for s in q):x}"


@numba.njit(cache=False)
def _corners(op, vx, o, c, nt, out):
    n = 0; a = b = d = 0
    for t in range(nt):
        k = op[o + t]; a, b = (a, b) if k == 3 else (b, a) if k == 0 else (d, b) if k == 1 else (a, d); v = [a, b, d]
        for q in range(0 if k == 3 else 2, 3):
            j = vx[c]; c += 1; v[q] = n - j if j else n; n += 0 if j else 1
        a, b, d = v; out[t, 0] = a; out[t, 1] = b; out[t, 2] = d
    return c


def triangles(root=None):
    P, M = [], []; T = json.load(open(os.path.join(root or os.path.join(ROOT, ".cache", "ground"), "flat", "ground.json"), encoding="utf8")); size = T["size"][0]; m = T["piece"] // size
    for f in files(root):
        name = os.path.basename(f).split(".")[0]; py, px = int(name[0]), int(name[1]); b = gzip.decompress(open(f, "rb").read()); n = int.from_bytes(b[:4], "little"); S = json.loads(b[4:4 + n])["sections"]; b = np.frombuffer(b, np.uint8, offset=4 + n)
        sec = lambda k: sum(b[S[k]["at"] + i * S[k]["n"]:S[k]["at"] + (i + 1) * S[k]["n"]].astype(np.int64) << 8 * i for i in range(S[k]["w"])) if S[k]["n"] else np.zeros(0, np.int64)
        op, vx, tile, x, y, mat, flag, ntri = (sec(k) for k in ("op", "vx", "tile", "x", "y", "mat", "flag", "ntri")); x, y = (q >> 1 ^ -(q & 1) for q in (x, y)); v = g = t = c = 0
        for i, (nv, nf, nt, _) in enumerate(tile.reshape(-1, 4)[:m * m]):
            if nt:
                C = np.zeros((nt, 3), np.int64); c = _corners(op, vx, t, c, nt, C); X = np.cumsum(x[v:v + nv]) / 256 + (px * m + i % m) * size + T["x0"]; Y = np.cumsum(y[v:v + nv]) / 256 + (py * m + i // m) * size + T["y0"]
                P.append(np.stack([X[C], Y[C]], -1)); M.append(np.repeat(np.where(flag[g:g + nf] & 4, 0, mat[g:g + nf]), ntri[g:g + nf]))
            v += nv; g += nf; t += nt
    return np.concatenate(P), np.concatenate(M)


if __name__ == "__main__":
    xy, mat = triangles(); a = np.abs((xy[:, 1, 0] - xy[:, 0, 0]) * (xy[:, 2, 1] - xy[:, 0, 1]) - (xy[:, 1, 1] - xy[:, 0, 1]) * (xy[:, 2, 0] - xy[:, 0, 0])) / 2
    print(stamp(), len(xy), "triangles,", round(a.sum()), "m2; by material", {int(k): round(float(a[mat == k].sum())) for k in np.unique(mat)}, "bounds", xy.reshape(-1, 2).min(0), xy.reshape(-1, 2).max(0))
