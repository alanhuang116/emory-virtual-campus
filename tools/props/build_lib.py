"""Bake every prop model (furniture, vehicles, statues) into one library: public/assets/props/lib.bin.gz.

    python -I -X utf8 tools/props/build_lib.py [name ...]      names = rebuild only these, take the rest from the cache in .cache/props/baked

File: uint32 length of a JSON header, the header, then the vertex planes. All levels of all types are cut into pieces of 16 quads (64 corners);
the runtime draws pieces as instances and reads the corners from a texture (see src/world/props/library.ts)."""
import gzip, hashlib, inspect, json, os, pickle, struct, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import kit, materials as MT
from kit import *
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.join(ROOT, "public", "assets", "props"); BAKED = os.path.join(ROOT, ".cache", "props", "baked"); I = MT.ID
GLASS = np.array([("GLASS" in m[6].split()) for m in MT._M]); VEH = MT.ID["paint"]; PIECE = 16


def shade_quad(w, d=None, k=1.):
    """Soft dark patch where the prop meets the ground."""
    d = d or w; x, z = w * .72, d * .72; m = quad((-x, .012, z), (x, .012, z), (x, .012, -z), (-x, .012, -z), I["shade"], ((-1, -1), (1, -1), (1, 1), (-1, 1)), int(255 * k)); m.N = np.tile([0., 1., 0.], (1, 4, 1)); return m


def bake(name, d):
    lv = []; n = len(d["lods"])
    for q in range(n):
        m = d["fn"](q); m = m if m.N is not None else shade(m); assert np.isfinite(m.P).all() and np.isfinite(m.N).all(), f"{name} level {q}: broken geometry"; nb = len(m); m = join([m, d["extra"](q)]) if "extra" in d else m; part = np.arange(len(m)) >= nb if "extra" in d else None; far = d.get("ao", .7); ao = bake_ao(m, 72 if q < 2 else 40, far, d.get("ground", True), clear=np.isin(m.M, [I["carglass"], I["paintcut"], I["shade"]]))
        ao = np.where(np.isin(m.M, [I[k] for k in ("globe", "roadlens", "bluelight")])[:, None], 1., ao)
        ao = np.where((m.M == I["signback"])[:, None], .7 + .3 * ao, ao)              # the thin post darkens a line of the plate, not all of it
        s = d.get("shade")
        if s and q < 3: sq = shade_quad(*(s if isinstance(s, (tuple, list)) else (s,))); m = join([m, sq]); ao = np.r_[ao, np.ones((1, 4))]; part = None if part is None else np.r_[part, False]
        if len(m) and q >= 2: ar = face_normals(m.P)[1]; keep = ar > (1e-5 if q == 2 else 5e-5); m = _take(m, keep); ao = ao[keep]; part = None if part is None else part[keep]
        lv.append((pack(m, ao), m.M.astype(np.uint8), m.P.reshape(-1, 3).min(0), m.P.reshape(-1, 3).max(0), part))
    return lv


def _take(m, k): r = Mesh(m.P[k], m.T[k], m.M[k]); r.X = m.X[k]; r.S = m.S[k]; r.N = m.N[k]; return r
SIGN = np.array([("ATLAS" in m[6].split()) for m in MT._M])
COATED = (np.arange(len(MT._M)) >= VEH) & (np.arange(len(MT._M)) <= MT.ID["bikepaint"]) & ~SIGN | (np.arange(len(MT._M)) == MT.ID["cablining"])             # drawn with the lacquer shader
def group(M): return np.where(GLASS[M], 1, np.where(COATED[M], 2, 0))


def planes(V):
    """Unique corners, column by column, high and low bytes apart, differences along the list: gzip then does well."""
    u, idx = np.unique(V, axis=0, return_index=True); order = np.argsort(idx); rank = np.empty(len(u), np.int64); rank[order] = np.arange(len(u)); inv = rank[np.unique(V, axis=0, return_inverse=True)[1].ravel()]; U = V[np.sort(idx)]
    cols = [(U[:, 0] & 65535, 2), (U[:, 0] >> 16, 2), (U[:, 1] & 65535, 2), ((U[:, 1] >> 16) & 255, 1), (U[:, 1] >> 24, 1), (U[:, 2] & 65535, 2), (U[:, 2] >> 16, 2), (U[:, 3] & 4095, 2), ((U[:, 3] >> 12) & 4095, 2), (U[:, 3] >> 24, 1)]; out = []
    for c, w in cols:
        c = c.astype(np.int64); d = np.diff(np.r_[0, c]) & (65535 if w == 2 else 255); m = 1 << (8 * w - 1); s = np.where(d >= m, d - 2 * m, d); z = ((s << 1) ^ (s >> 63)) & (2 * m - 1); out.append((z & 255).astype(np.uint8).tobytes()); out += [(z >> 8).astype(np.uint8).tobytes()] if w == 2 else []
    d = np.diff(np.r_[0, inv]); z = np.where(d >= 0, 2 * d, -2 * d - 1).astype(np.uint32); return len(u), b"".join(out) + b"".join(((z >> s) & 255).astype(np.uint8).tobytes() for s in (0, 8, 16))


def main(only):
    os.makedirs(BAKED, exist_ok=True); t0 = time.time(); import furniture; reg = dict(furniture.REG)
    for mod in ("small", "cycle", "art", "statues", "vehicles", "shuttle"):
        try: reg.update(__import__(mod).REG)
        except ImportError as e: print("without", mod, e)
    kv = hashlib.md5((inspect.getsource(kit) + inspect.getsource(MT) + inspect.getsource(bake) + inspect.getsource(shade_quad) + open(os.path.join(ROOT, ".cache", "props", "atlas.json")).read()).encode()).hexdigest(); allq = []; types = []; pos = 0; pieces = 0; stat = []
    for name, d in reg.items():
        fsrc = d.get("version") or inspect.getsource(sys.modules[d["fn"].__module__]); key = hashlib.md5((kv + fsrc + repr({k: v for k, v in d.items() if k != "fn"})).encode()).hexdigest(); p = os.path.join(BAKED, name + ".pkl"); lv = None
        if os.path.exists(p) and name not in only: k, lv = pickle.load(open(p, "rb")); lv = lv if k == key else None
        if lv is None: lv = bake(name, d); pickle.dump((key, lv), open(p, "wb"))
        lods = []; body = []; lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for V, M, a, b, part in lv:
            g = group(M); V = V.reshape(-1, 4, 4); r = []; bd = []; lo, hi = np.minimum(lo, a), np.maximum(hi, b); part = np.zeros(len(M), bool) if part is None else part
            for k in range(3):
                first = pieces; nb = 0
                for w in (False, True):                                                 # body first, then the wheels, each filled up to whole pieces
                    s = V[(g == k) & (part == w)]; n = -(-len(s) // PIECE); pad = n * PIECE - len(s); nb = nb if w else n
                    if n: allq.append(np.concatenate([s, np.repeat(s[-1:, -1:], 4, 1).repeat(pad, 0)]) if pad else s); pieces += n
                r += [first, pieces - first]; bd += [first, nb]
            body.append(bd)
            lods.append(r)
        t = dict(n=name, lod=lods, d=list(d["lods"]), lo=[round(float(v), 3) for v in lo], hi=[round(float(v), 3) for v in hi]); t.update({"body": body} if "extra" in d else {}); t.update({k: d[k] for k in ("near", "proxy", "lamp", "seats", "seat", "eyes", "post", "box", "solid", "wheel", "axles", "slope", "car") if k in d}); types.append(t); stat.append((name, [int((group(M) != 9).sum()) for _, M, _, _, _ in lv]))
    V = np.concatenate(allq).reshape(-1, 4); nu, blob = planes(V); atlas = json.load(open(os.path.join(ROOT, ".cache", "props", "atlas.json"))); names = [k for k in atlas["rects"] if ":" not in k]
    head = json.dumps(dict(v=1, piece=PIECE, pieces=pieces, corners=len(V), unique=nu, mats=MT.table(), matNames=MT.NAMES, rects=[atlas["rects"][k] for k in names], rectNames=names, types=types), separators=(",", ":")).encode(); head += b" " * (-len(head) % 4)
    raw = struct.pack("<I", len(head)) + head + blob; b = gzip.compress(raw, 9, mtime=0); open(os.path.join(OUT, "lib.bin.gz"), "wb").write(b); json.dump(dict(types=[t["n"] for t in types], rects=names, meta={t["n"]: {k: v for k, v in t.items() if k != "lod"} for t in types}), open(os.path.join(ROOT, ".cache", "props", "types.json"), "w"))
    print(len(types), "types", pieces, "pieces", len(V) // 4, "quads", nu, "unique corners;", len(b) // 1000, "kB gz;", round(len(V) * 16 / 1e6, 2), "MB on the GPU;", round(time.time() - t0, 1), "s"); return stat


if __name__ == "__main__": main(set(sys.argv[1:]))
