"""Common format of all animal models. A Model collects pieces (triangles with per-corner UV), a Pack writes them:
life.bin.gz  arrays one after the other (see `write`), life.json  skeletons, levels of detail, atlas; atlas PNGs for KTX2."""
import os, json, gzip, numpy as np
RANGE = .75                 # metres that a 16-bit position covers to either side
CLUSTER = 64                # triangles per drawn instance
FUR, CARD, EYE, HARD, TAIL, FEATHER, WING, NUT, GLOSS, LOCK = range(10)   # materials, see MAT in data.ts

def octa(n):
    n = n / (np.abs(n).sum(1, keepdims=True) + 1e-20); p = n[:, :2].copy(); b = n[:, 2] < 0; q = p[b].copy(); p[b] = (1 - np.abs(q[:, ::-1])) * np.where(q >= 0, 1, -1); return np.clip(np.round((p * .5 + .5) * 255), 0, 255).astype(np.uint8)

class Model:
    """One level of detail. Positions in mm, uv in px of a named atlas tile."""
    def __init__(s, bones): s.nb = bones; s.v, s.n, s.uv, s.col, s.bi, s.bw, s.mat, s.f, s.c = [], [], [], [], [], [], [], [], 0
    def add(s, v, f, n, uv, tile, w, mat, tint=(1, 1, 1), ao=1.0, corner_uv=False):
        """uv per vertex, or per face corner when corner_uv; w = (vertices, bones) or a bone index; tint linear, 1 = texture as it is, at most 2."""
        v, f, n, uv = np.asarray(v, float), np.asarray(f, int), np.asarray(n, float), np.asarray(uv, float); k = len(v)
        if np.isscalar(w): W = np.zeros((k, s.nb)); W[:, w] = 1; w = W
        tint = np.broadcast_to(np.asarray(tint, float), (k, 3)); ao = np.broadcast_to(np.asarray(ao, float), (k,))
        if corner_uv:  # split the vertices along the seams
            key = np.c_[f.reshape(-1, 1), np.round(uv.reshape(-1, 2) * 16)].astype(np.int64); u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); src = u[:, 0]; uv = uv.reshape(-1, 2)[first]; f = inv.reshape(-1, 3); v, n, w, tint, ao = v[src], n[src], w[src], tint[src], ao[src]; k = len(v)
        i = np.argsort(-w, 1)[:, :4]; x = np.take_along_axis(w, i, 1); x[x < .015] = 0; x = x / x.sum(1, keepdims=True); q = np.floor(x * 255 + .5).astype(int); q[:, 0] += 255 - q.sum(1); i = np.where(q > 0, i, 0)
        s.v.append(v); s.n.append(n); s.uv.append(uv + np.array(tile[:2])); s.col.append(np.c_[np.sqrt(np.clip(tint / 2, 0, 1)), ao]); s.bi.append(i); s.bw.append(q); s.mat.append(np.full(k, mat)); s.f.append(f + s.c); s.c += k
    def arrays(s): return [np.concatenate(a) for a in (s.v, s.n, s.uv, s.col, s.bi, s.bw, s.mat, s.f)]

def reorder(f):
    """Neighbouring triangles together; clusters then share vertices in the post-transform cache of the hardware as far as it can."""
    return f

class Pack:
    def __init__(s, atlas=(2048, 1024)): s.size = atlas; s.models = {}; s.arr = [[] for _ in range(8)]; s.nv = 0; s.nt = 0; s.meta = {}
    def model(s, name, lods, **meta):
        out = []
        for m in lods:
            v, n, uv, col, bi, bw, mat, f = m.arrays(); pad = -len(f) % CLUSTER; g = np.vstack([f + s.nv, np.full((pad, 3), s.nv)]); lim = np.abs(v).max() * .001; assert lim < RANGE, (name, lim)
            for a, x in zip(s.arr, (np.round((v * .001 / RANGE * .5 + .5) * 65535).astype(np.uint16), octa(n), np.round(uv / np.array(s.size) * 65535).astype(np.uint16), np.round(np.clip(col, 0, 1) * 255).astype(np.uint8), bi.astype(np.uint8), bw.astype(np.uint8), mat.astype(np.uint8), g.astype(np.uint16))): a.append(x)
            out.append([s.nt // CLUSTER, len(g) // CLUSTER, len(f)]); s.nv += len(v); s.nt += len(g)
        s.models[name] = dict(lods=out, **meta); print(name, 'lods (first cluster, clusters, triangles)', out)
    def same(s, name, other): s.models[name] = s.models[other]
    def write(s, out):
        order = [0, 1, 2, 3, 4, 5, 6, 7]; blob = b''
        for i in order: a = np.concatenate(s.arr[i]); a = a.reshape(len(a), -1).T; d = np.diff(a.astype(np.int32), axis=1, prepend=0) if i in (0, 2, 7) else a.astype(np.int32); blob += d.astype(a.dtype).tobytes() if a.dtype == np.uint8 else np.ascontiguousarray((d & 0xffff).astype(np.uint16)).view(np.uint8).reshape(-1, 2).T.tobytes()   # columns, differences, low bytes before high bytes: gzip likes that
        with open(os.path.join(out, 'life.bin.gz'), 'wb') as h: h.write(gzip.compress(blob, 9, mtime=0))
        json.dump(dict(vertices=s.nv, triangles=s.nt, cluster=CLUSTER, range=RANGE, atlas=s.size, models=s.models, **s.meta), open(os.path.join(out, 'life.json'), 'w'), separators=(',', ':')); print('vertices', s.nv, 'triangles', s.nt, 'life.bin.gz', os.path.getsize(os.path.join(out, 'life.bin.gz')) // 1024, 'KB', 'life.json', os.path.getsize(os.path.join(out, 'life.json')) // 1024, 'KB')

class Atlas:
    """Colour + alpha and a tangent-space normal map; tiles are placed row by row inside a frame."""
    def __init__(s, w=2048, h=1024): s.w, s.h = w, h; s.rgb = np.zeros((h, w, 3), np.float32) + .1; s.a = np.zeros((h, w), np.float32); s.n = np.zeros((h, w, 3), np.float32); s.n[..., 2] = 1; s.tiles = {}
    def put(s, name, x, y, rgb, a=None, n=None):
        h, w = rgb.shape[:2]; assert x + w <= s.w and y + h <= s.h, (name, x, y, w, h); s.rgb[y:y + h, x:x + w] = rgb; s.a[y:y + h, x:x + w] = 1 if a is None else a
        if n is not None: s.n[y:y + h, x:x + w] = n
        s.tiles[name] = (x, y, w, h); return s.tiles[name]
    def shelf(s, items, x0, y0, x1, gap=8):
        """items: name -> (rgb, a, n), tallest first."""
        x, y, rh = x0, y0, 0
        for k, (rgb, a, n) in sorted(items.items(), key=lambda q: -q[1][0].shape[0]):
            h, w = rgb.shape[:2]
            if x + w > x1: x = x0; y += rh + gap; rh = 0
            p = gap // 2; s.put(k, x, y, rgb, a, n); X, Y, _, _ = s.tiles[k]   # repeat the edge a little for the small mips
            for t in (s.rgb, s.n, s.a): t[Y:Y + h, max(X - p, 0):X] = t[Y:Y + h, X:X + 1]; t[Y:Y + h, X + w:X + w + p] = t[Y:Y + h, X + w - 1:X + w]
            x += w + gap; rh = max(rh, h)
        return y + rh
    def save(s, out):
        from PIL import Image; import fur
        Image.fromarray((np.dstack([fur.srgb(s.rgb), np.clip(s.a, 0, 1)]) * 255 + .5).astype(np.uint8), 'RGBA').save(os.path.join(out, 'atlas.png')); Image.fromarray(((s.n * .5 + .5) * 255 + .5).astype(np.uint8)).save(os.path.join(out, 'atlas_n.png'))
