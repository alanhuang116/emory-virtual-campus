"""Bake every prop model (furniture, vehicles, statues) into one library: public/assets/props/lib.bin.gz.

    python -I -X utf8 tools/props/build_lib.py [name ...]      names = rebuild only these, take the rest from the cache in .cache/props/baked
With --dry the files go to .cache/props/dry (look at them with tools/shot.mjs --swap lib.bin.gz=.cache/props/dry/lib.bin.gz,lib_mid.bin.gz=…,lib_fine.bin.gz=…,places.bin.gz=…) and the list of things is props_dry.json.

File: uint32 length of a JSON header, the header, then the vertex planes. All levels of all types are cut into pieces of 16 quads (64 corners);
the runtime draws pieces as instances and reads the corners from a texture (see src/world/props/library.ts).
Three files, one after the other in the texture: lib.bin.gz holds the coarse levels of everything and what one sees where a visit begins; lib_mid.bin.gz the next finer models, fetched when the visitor
already walks; lib_fine.bin.gz the closest ones, never fetched on small devices (both: uint32 unique corners, uint32 corners, uint32 build number, planes).
All carry the same build number: somebody may come while a new version is being put in place."""
import glob, hashlib, inspect, json, os, pickle, struct, sys, time, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import kit, materials as MT
from kit import *
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.join(ROOT, "public", "assets", "props"); BAKED = os.path.join(ROOT, ".cache", "props", "baked"); I = MT.ID
GLASS = np.array([("GLASS" in m[6].split()) for m in MT._M]); VEH = MT.ID["paint"]; PIECE = 16


LIFT = (.2, .42)
def contact(m):
    """How much of the sky a thing hides from the ground around it, measured with rays and fitted with a formula of four numbers: half extents a, b, strength k and
    the height of its underside (0.2 or 0.42 m). The same formula is drawn by FRAG_THIN in src/world/props/material.ts."""
    from scipy.optimize import minimize
    T = np.concatenate([m.P[:, [0, 1, 2]], m.P[:, [0, 2, 3]]]); T = T[np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-9]; low = m.P.reshape(-1, 3); r = np.abs(low[low[:, 1] < 1.4][:, [0, 2]]).max(0); C = T.mean(1)
    gx, gz = (g.ravel() for g in np.meshgrid(np.linspace(-r[0] - .8, r[0] + .8, 26), np.linspace(-r[1] - .8, r[1] + .8, 26))); i = np.arange(128) + .5; q = np.sqrt(i / 128); th = np.pi * (1 + 5 ** .5) * i; D = np.c_[q * np.cos(th), q * np.sin(th), np.sqrt(1 - i / 128)]; out = np.zeros(len(gx))
    kit._ao(np.c_[gx, np.full(len(gx), .004), gz], np.tile([0., 1., 0.], (len(gx), 1)), T[:, 0].copy(), (T[:, 1] - T[:, 0]).copy(), (T[:, 2] - T[:, 0]).copy(), C.copy(), ((T - C[:, None]) ** 2).sum(2).max(1), D, True, 1e4, out); occ = 1 - out; w = 1.03 - occ; best = None
    def model(p, h):
        a, b, k = np.abs(p); ex, ez = np.abs(gx) - a, np.abs(gz) - b; s = np.hypot(np.maximum(ex, 0), np.maximum(ez, 0)) + np.minimum(np.maximum(ex, ez), 0); c = np.sqrt(a * b); u = np.clip((s / np.clip(2.2 * c, .25, 1.) - .55) / .45, 0, 1)
        f = .5 * (1 - s / np.sqrt(s * s + np.where(s > 0, 1., h) ** 2)); return min(k, 1.) * np.where(s > 0, f * 2 / np.pi * np.arctan2(c, np.maximum(s, 1e-6)) * (1 - u * u * (3 - 2 * u)), f)
    for j, h in enumerate(LIFT):
        for f in (1., .6, .3):
            z = minimize(lambda p: (w * (model(p, h) - occ) ** 2).sum(), [r[0] * f, r[1] * f, .9], method="Nelder-Mead", options=dict(maxiter=300, xatol=1e-3, fatol=1e-4))
            if best is None or z.fun < best[0]: best = (z.fun, np.abs(z.x), j)
    (a, b, k), j = best[1:]; import shapely                                            # a body that stands on the ground with its whole foot needs no patch under it
    f = low[low[:, 1] < .035][:, [0, 2]]; hull = shapely.convex_hull(shapely.MultiPoint(f)) if len(f) > 2 else None; foot = None
    if hull is not None and hull.area > .02:
        i = shapely.contains_xy(hull.buffer(-.02), gx, gz)
        if i.sum() > 3 and occ[i].mean() > .985: foot = np.array(shapely.simplify(hull, .012).exterior.coords)[:-1]
    return (a, b, min(k, 1.), j), foot


def shade_quad(a, b, k, j):
    """Soft dark patch where the prop meets the ground."""
    e = np.clip(2.2 * np.sqrt(a * b), .25, 1.); x, z = a + e, b + e; m = quad((-x, .012, z), (x, .012, z), (x, .012, -z), (-x, .012, -z), I["shade"], ((-a if j else a, b),) * 4, 0); m.N = np.tile([0., 1., 0.], (1, 4, 1)); return m


def shade_ring(foot, a, b, k, j):
    """The same patch as a frame round the outline of the foot. Under a massive body it would shine through the lowest centimetres of its walls, because the patch is drawn as if it lay nearer to the eye."""
    e = np.clip(2.2 * np.sqrt(a * b), .25, 1.) + max(0., a - np.abs(foot[:, 0]).max(), b - np.abs(foot[:, 1]).max()); p = foot if ((foot[:, 0] * np.roll(foot[:, 1], -1) - np.roll(foot[:, 0], -1) * foot[:, 1]).sum()) < 0 else foot[::-1]; d = np.roll(p, -1, 0) - p
    n = np.c_[-d[:, 1], d[:, 0]] / np.maximum(np.hypot(*d.T), 1e-6)[:, None]; m = n + np.roll(n, 1, 0); m /= np.maximum((m * n).sum(1), .35)[:, None]; o = p + m * e; uv = ((-a if j else a, b),) * 4; f = lambda v: (v[0], .012, v[1])
    r = join([quad(f(p[i]), f(p[(i + 1) % len(p)]), f(o[(i + 1) % len(p)]), f(o[i]), I["shade"], uv, 0) for i in range(len(p))]); fn = face_normals(r.P)[0]; r = r if fn[:, 1].mean() > 0 else r.flipped(); r.N = np.tile([0., 1., 0.], (len(r), 4, 1)); return r


def beam_quad(front):
    """Where the headlamps light the road: uv = metres to the side and ahead of the bumper, z of the bumper = front. Drawn by FRAG_THIN in src/world/props/material.ts."""
    w = lambda a: 1.7 + 6.3 * (a - .3) / 25.7; r = (.3, 4., 9., 14.5, 20., 26.); o = []
    for a, b in zip(r[:-1], r[1:]): p = [(-w(a), a), (w(a), a), (w(b), b), (-w(b), b)]; o.append(quad(*[(x, .03, front - v) for x, v in p], I["beam"], tuple(p), 0))
    m = join(o); m.N = np.tile([0., 1., 0.], (len(m), 4, 1)); return m


def bake(name, d):
    lv = []; n = len(d["lods"])
    for q in range(n):
        m = d["fn"](q); m = m if m.N is not None else shade(m); assert np.isfinite(m.P).all() and np.isfinite(m.N).all(), f"{name} level {q}: broken geometry"; nb = len(m); m = join([m, d["extra"](q)]) if "extra" in d else m; part = np.arange(len(m)) >= nb if "extra" in d else None; far = d.get("ao", .7); ao = bake_ao(m, 72 if q < 2 else 40, far, d.get("ground", True), clear=np.isin(m.M, [I["carglass"], I["paintcut"], I["shade"]]))
        ao = np.where(np.isin(m.M, [I[k] for k in ("globe", "roadlens", "bluelight")])[:, None], 1., ao)
        ao = np.where((m.M == I["signback"])[:, None], .7 + .3 * ao, ao)              # the thin post darkens a line of the plate, not all of it
        s = d.get("shade")
        if s and (q < 3 or "car" in d): (patch, foot) = contact(m) if q == 0 else (patch, foot); k = shade_quad(*patch) if foot is None else shade_ring(foot, *patch); m = join([m, k]); ao = np.r_[ao, np.full((len(k), 4), patch[2])]; part = None if part is None else np.r_[part, np.zeros(len(k), bool)]
        low, top = m.P.reshape(-1, 3).min(0), m.P.reshape(-1, 3).max(0)
        if "beam" in d: k = beam_quad(d["beam"]); m = join([m, k]); ao = np.r_[ao, np.ones((len(k), 4))]; part = None if part is None else np.r_[part, np.zeros(len(k), bool)]
        if len(m) and q >= 2: ar = face_normals(m.P)[1]; keep = ar > (1e-5 if q == 2 else 5e-5); m = _take(m, keep); ao = ao[keep]; part = None if part is None else part[keep]
        lv.append((pack(m, ao), m.M.astype(np.uint8), low, top, part))
    return lv


def _take(m, k): r = Mesh(m.P[k], m.T[k], m.M[k]); r.X = m.X[k]; r.S = m.S[k]; r.N = m.N[k]; return r
SIGN = np.array([("ATLAS" in m[6].split()) for m in MT._M])
COATED = (np.arange(len(MT._M)) >= VEH) & (np.arange(len(MT._M)) <= MT.ID["bikepaint"]) & ~SIGN | (np.arange(len(MT._M)) == MT.ID["cablining"])             # drawn with the lacquer shader
def group(M): return np.where(GLASS[M], 1, np.where(COATED[M], 2, 0))


FINE = np.zeros(256, bool); FINE[list(MT.ATLAS_IDS)] = True; FINE[:len(GLASS)] |= GLASS; LACK = np.zeros(256, bool); LACK[:len(COATED)] = COATED
def thin(V, M, q):
    """Drop digits nobody can see: map coordinates of plain materials to 4 mm (far levels 16 mm), directions to 10 bits (lacquer 11, far levels 8 and 7), far positions to 4 mm."""
    V = V.reshape(-1, 4).astype(np.int64); M = np.repeat(M, 4); far = q >= 2; g = lambda x, b: np.floor((np.where(x >= 32768, x - 65536, x) + (1 << b) / 2) / (1 << b)).astype(np.int64) * (1 << b) & 65535; x, y, z, u, v = V[:, 0] & 65535, V[:, 0] >> 16, V[:, 1] & 65535, V[:, 2] & 65535, V[:, 2] >> 16
    k = ~FINE[M]; b = 4 if far else 2; u, v = np.where(k, g(u, b), u), np.where(k, g(v, b), v); e = 1 << (np.full(len(V), 5 if q > 2 else 4) if far else np.where(LACK[M], 1, 2)); n = [np.minimum((c + e // 2) // e * e, 4095) for c in (V[:, 3] & 4095, V[:, 3] >> 12 & 4095)]
    if far: x, y, z = g(x, 2), g(y, 2), g(z, 2)
    return np.c_[x | y << 16, V[:, 1] & 0xffff0000 | z, u | v << 16, V[:, 3] & 0xff000000 | n[0] | n[1] << 12].astype(np.uint32)


def gz(raw):
    """gzip, with the patient compressor when it is there (pip install --target .cache/tools/zopfli zopfli): 5 % smaller. It takes most of the time of a build, so what it made is kept."""
    p = os.path.join(BAKED, "gz_" + hashlib.md5(raw).hexdigest())
    if os.path.exists(p): return open(p, "rb").read()
    c = zlib.compressobj(9, zlib.DEFLATED, 31, 8, zlib.Z_FILTERED); b = c.compress(raw) + c.flush()
    try: sys.path.insert(0, os.path.join(ROOT, ".cache", "tools", "zopfli")); import zopfli.gzip
    except ImportError: return b
    b = min(b, zopfli.gzip.compress(raw, numiterations=5), key=len); open(p, "wb").write(b)
    for f in sorted(glob.glob(os.path.join(BAKED, "gz_*")), key=os.path.getmtime)[:-9]: os.remove(f)
    return b


def planes(V):
    """Unique corners, column by column, high and low bytes apart, differences along the list: gzip then does well."""
    u, idx = np.unique(V, axis=0, return_index=True); order = np.argsort(idx); rank = np.empty(len(u), np.int64); rank[order] = np.arange(len(u)); inv = rank[np.unique(V, axis=0, return_inverse=True)[1].ravel()]; U = V[np.sort(idx)]
    cols = [(U[:, 0] & 65535, 2), (U[:, 0] >> 16, 2), (U[:, 1] & 65535, 2), ((U[:, 1] >> 16) & 255, 1), (U[:, 1] >> 24, 1), (U[:, 2] & 65535, 2), (U[:, 2] >> 16, 2), (U[:, 3] & 4095, 2), ((U[:, 3] >> 12) & 4095, 2), (U[:, 3] >> 24, 1)]; out = []
    for c, w in cols:
        c = c.astype(np.int64); d = np.diff(np.r_[0, c]) & (65535 if w == 2 else 255); m = 1 << (8 * w - 1); s = np.where(d >= m, d - 2 * m, d); z = ((s << 1) ^ (s >> 63)) & (2 * m - 1); out.append((z & 255).astype(np.uint8).tobytes()); out += [(z >> 8).astype(np.uint8).tobytes()] if w == 2 else []
    d = np.diff(np.r_[0, inv]); z = np.where(d >= 0, 2 * d, -2 * d - 1).astype(np.uint32); return len(u), b"".join(out) + b"".join(((z >> s) & 255).astype(np.uint8).tobytes() for s in (0, 8, 16))


START = (-60., -30.)                                                                  # campus metres; where a visit begins
def which(name, q, d, corners, quads, at, late=False):
    """The file of a level. 0: needed before the walk can begin, as coarse levels are, and a fine one if some thing of its kind stands so near the start that it shows. 1: second finest levels, and finest ones that are small. 2: the rest.
    `late`: things that come with people or stand about in few places; only their coarsest level is worth waiting for.  What everyday.py puts near the start does not count: a blanket may be simple for the first seconds."""
    if q == len(d) - 1 or not late and (q >= 2 or q == 1 and corners < 700): return 0
    r = at.get(name, ()); lo = d[q - 1] if q else 0.; return 0 if any(lo - 14 < v < d[q] * 1.45 + 14 for v in r) else 1 if q or quads <= 10 * PIECE else 2


def main(only, dry=False):
    out = os.path.join(ROOT, ".cache", "props", "dry") if dry else OUT; os.makedirs(out, exist_ok=True)
    os.makedirs(BAKED, exist_ok=True); t0 = time.time(); import furniture; reg = dict(furniture.REG)
    for mod in ("small", "daily", "village", "cycle", "art", "statues", "vehicles", "shuttle", "halls", "lively", "handheld"):
        try: reg.update(__import__(mod).REG)
        except ImportError as e: print("without", mod, e)
    kv = hashlib.md5((inspect.getsource(kit) + inspect.getsource(MT) + inspect.getsource(bake) + inspect.getsource(shade_quad) + inspect.getsource(shade_ring) + inspect.getsource(beam_quad) + inspect.getsource(contact) + open(os.path.join(ROOT, ".cache", "props", "atlas.json")).read()).encode()).hexdigest(); allq = [[], [], []]; types = []; pieces = 0; stat = []; f = os.path.join(ROOT, *((".cache", "props", "props_dry.json") if dry else ("data", "geo", "props.json"))); at = {}
    for p in (p for p in json.load(open(f, encoding="utf8")) if p.get("rule") != "everyday") if os.path.exists(f) else (): at.setdefault(p["type"], []).append(np.hypot(p["x"] - START[0], p["y"] - START[1]) / max(1., (p.get("scale") or [1, 1])[1]))
    for name, d in reg.items():
        fsrc = d.get("version") or inspect.getsource(sys.modules[d["fn"].__module__]); key = hashlib.md5((kv + fsrc + repr({k: v for k, v in d.items() if not callable(v)})).encode()).hexdigest(); p = os.path.join(BAKED, name + ".pkl"); lv = None
        if os.path.exists(p) and name not in only: k, lv = pickle.load(open(p, "rb")); lv = lv if k == key else None
        if lv is None: lv = bake(name, d); pickle.dump((key, lv), open(p, "wb"))
        lo, hi = np.full(3, 1e9), np.full(3, -1e9); lods = [[0] * 6 for _ in lv]; body = [[0] * 6 for _ in lv]
        for q, (V, M, a, b, part) in enumerate(lv):
            g = group(M); V = thin(V, M, q).reshape(-1, 4, 4); lo, hi = np.minimum(lo, a), np.maximum(hi, b); part = np.zeros(len(M), bool) if part is None else part; now = which(name, q, d["lods"], len(np.unique(V.reshape(-1, 4), axis=0)), len(V), at, "late" in d)
            for k in range(3): allq[now].append([[V[(g == k) & (part == w)] for w in (False, True)], lods[q], body[q], k])
        t = dict(n=name, lod=lods, d=list(d["lods"]), lo=[round(float(v), 3) for v in lo], hi=[round(float(v), 3) for v in hi]); t.update({"body": body} if "extra" in d else {}); t.update({k: d[k] for k in ("near", "proxy", "lamp", "seats", "seat", "eyes", "post", "box", "solid", "wheel", "axles", "slope", "car", "press", "unit") if k in d}); types.append(t); stat.append((name, [int((group(M) != 9).sum()) for _, M, _, _, _ in lv]))
    packs = [[], [], []]; ends = []
    for i in range(3):
        for quads, r, bd, k in allq[i]:
            start = pieces; nb = 0
            for w, s in enumerate(quads):                                               # body first, then the wheels, each filled up to whole pieces
                n = -(-len(s) // PIECE); pad = n * PIECE - len(s); nb = nb if w else n
                if n: packs[i].append(np.concatenate([s, np.repeat(s[-1:, -1:], 4, 1).repeat(pad, 0)]) if pad else s); pieces += n
            r[k * 2:k * 2 + 2] = [start, pieces - start]; bd[k * 2:k * 2 + 2] = [start, nb]
        ends.append(pieces)
    V = [np.concatenate(p).reshape(-1, 4) for p in packs]; B = [planes(v) for v in V]; atlas = json.load(open(os.path.join(ROOT, ".cache", "props", "atlas.json"))); names = [k for k in atlas["rects"] if ":" not in k]; build = 0
    for _, blob in B[::-1]: build = zlib.crc32(blob, build)
    head = json.dumps(dict(v=3, build=build, piece=PIECE, pieces=pieces, ends=ends, corners=len(V[0]), unique=B[0][0], mats=MT.table(), matNames=MT.NAMES, rects=[atlas["rects"][k] for k in names], rectNames=names, types=types), separators=(",", ":")).encode(); head += b" " * (-len(head) % 4)
    F = [gz(struct.pack("<I", len(head)) + head + B[0][1])] + [gz(struct.pack("<III", B[i][0], len(V[i]), build) + B[i][1]) for i in (1, 2)]
    for f, b in zip(("lib", "lib_mid", "lib_fine"), F): open(os.path.join(out, f + ".bin.gz"), "wb").write(b)
    json.dump(dict(types=[t["n"] for t in types], rects=names, meta={t["n"]: {k: v for k, v in t.items() if k != "lod"} for t in types}), open(os.path.join(out if dry else os.path.join(ROOT, ".cache", "props"), "types.json"), "w"))
    print(len(types), "types", pieces, "pieces, up to", ends, sum(map(len, V)) // 4, "quads", " + ".join(str(n) for n, _ in B), "unique corners;", " + ".join(str(len(b) // 1000) for b in F), "kB gz;", " / ".join(str(round(sum(map(len, V[:i + 1])) * 16 / 1e6, 2)) for i in range(3)), "MB on the GPU;", round(time.time() - t0, 1), "s"); return stat


if __name__ == "__main__": main({a for a in sys.argv[1:] if a[0] != "-"}, "--dry" in sys.argv)
