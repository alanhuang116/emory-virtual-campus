"""Pack the placement for the game: public/assets/props/places.bin.gz (things, wires, lanes) and public/assets/props/lamps.json (lights for the night bake).

    python tools/props/place.py && python tools/props/pack_places.py          again whenever ground, buildings or placement change

places.bin.gz: u32 length of a JSON header, the header (padded to 4 bytes), then the planes listed in header.planes as [name, dtype, offset, count].
Heights: `up` is metres above the plain height grid of the ground; it already contains kerbs, steps, walls and terraces found in the cut ground and in the collision meshes of ground and buildings."""
import gzip, json, os, pickle, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from campus import ROOT, Campus, vec
from roads import at, campus_lanes, cum
OUT = os.path.join(ROOT, "public", "assets", "props"); CACHE = os.path.join(ROOT, ".cache", "props"); BOX = (-680, -540, 880, 1020)
FLAG = dict(ground=1, slope=2, autumn=4, round=8, fair=16, cool=32, warm=64)                             # fair: only by day and in fair weather
LID = dict(manhole=.345, grate=(.46, .21), handhole=(.26, .175))                      # radius or half sides of what lies flush in the ground
PANEL = lambda t: t.startswith("fence") or t in ("chain", "rail", "gate")              # their first scale number is the length; with everything else it is the width and the depth


def lie(S, F, p):
    """A cover lies on the paving round its rim: height above the ground under its middle, slopes to its right and to its back, and how far the ground leaves that plane at the worst point."""
    w = LID[p["type"]]; s = (p.get("scale") or [1])[0]; r, b = vec(p["heading"] + 90), -vec(p["heading"]); c = np.array([p["x"], p["y"]]); a = np.arange(16) * np.pi / 8
    q = np.c_[np.cos(a), np.sin(a)] * w if not isinstance(w, tuple) else np.array([(x, z) for x in (-w[0], 0, w[0]) for z in (-w[1], 0, w[1]) if x or z]); q = np.r_[q * s, [(0., 0.)]]
    h = np.array([float(S.height(*v)) + F.up(*v, reach=.35) for v in c + q[:, :1] * r + q[:, 1:] * b]); A = np.c_[np.ones(len(q)), q]; k, *_ = np.linalg.lstsq(A[:-1], h[:-1], rcond=None)
    k[1:] = np.clip(k[1:], -.3, .3); return float(k[0]) - float(S.height(*c)) - .003, float(k[1]), float(k[2]), float(np.abs(h - A @ k).max())    # the rim is 7 mm high: 4 mm stay above the paving


class Floors:
    """Walkable surfaces above the height grid: kerb strips, steps, decks, terraces."""
    def __init__(s, S):
        s.S = S; T = []
        for f in ("ground/walk.bin.gz", "buildings/colliders.bin.gz"):
            p = os.path.join(ROOT, "public", "assets", f)
            if not os.path.exists(p): print("without", f); continue
            b = gzip.open(p).read(); nv, ni = struct.unpack("<II", b[:8]); v = np.frombuffer(b, "<f4", nv * 3, 8).reshape(-1, 3).astype(float); t = v[np.frombuffer(b, "<u4", ni, 8 + nv * 12).reshape(-1, 3)]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); l = np.linalg.norm(n, axis=1); T.append(t[(np.abs(n[:, 1]) > .82 * l) & (l > 1e-4)])
        s.t = np.concatenate(T) if T else np.zeros((0, 3, 3)); s.grid = {}; lo, hi = np.floor(s.t[:, :, [0, 2]].min(1) / 4).astype(int), np.floor(s.t[:, :, [0, 2]].max(1) / 4).astype(int)
        for i, (a, b) in enumerate(zip(lo, hi)):
            for x in range(a[0], b[0] + 1):
                for z in range(a[1], b[1] + 1): s.grid.setdefault((x, z), []).append(i)
    def at(s, x, y):
        """All surface heights over a point (campus metres)."""
        k = s.grid.get((int(np.floor(x / 4)), int(np.floor(-y / 4))))
        if not k: return np.zeros(0)
        t = s.t[k]; p = np.array([x, -y]); a, b, c = t[:, 0], t[:, 1], t[:, 2]; ax = [0, 2]; u, v, w = b[:, ax] - a[:, ax], c[:, ax] - a[:, ax], p - a[:, ax]; d = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]; d = np.where(np.abs(d) < 1e-12, 1e-12, d); i = (w[:, 0] * v[:, 1] - w[:, 1] * v[:, 0]) / d; j = (u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]) / d; m = (i >= -1e-4) & (j >= -1e-4) & (i + j <= 1.0001)
        return (a[:, 1] + i * (b[:, 1] - a[:, 1]) + j * (c[:, 1] - a[:, 1]))[m]
    def up(s, x, y, reach=1.6, wide=.28):
        """Metres to add to the terrain so that a thing at x, y stands on what is really there."""
        g = float(s.S.height(x, y)); h = [v - g for v in s.at(x, y) if -.05 < v - g < reach]
        if not h:                                                                    # higher terraces, when there is floor all around
            for h in sorted(v - g for v in s.at(x, y) if reach <= v - g < 2.7):
                if all(any(abs(v - g - h) < .15 for v in s.at(x + 1.1 * np.cos(a), y + 1.1 * np.sin(a))) for a in np.arange(0, 6.2, np.pi / 4)): return h
            return 0.
        h = max(h)
        if h > .32:                                                                  # a ledge or sill is no floor: it must reach round the foot
            for e in ((wide, 0), (-wide, 0), (0, wide), (0, -wide)):
                if not any(abs(v - g - h) < .06 for v in s.at(x + e[0], y + e[1])): return 0.
        return max(0., h)


def signs_of_life(types, items):
    """Things with a story, in the shape of PropSpots.sights()."""
    kind = dict(phone="phone", kiosk="board", directory="directory", sign_way="directory", repair="repair", shelter="shelter", shelter_long="shelter"); n = {}; o = []
    for i, p in enumerate(items):
        if p.get("id"): o.append(dict(i=i, id=p["id"], kind="monument" if p["id"] in ("gravity-monument", "robert-w-woodruff-statue") else "art"))
        elif p["type"] in kind: k = "map-kiosk" if p["type"] == "kiosk" else "directory" if p["type"] == "sign_way" else p["type"]; n[k] = n.get(k, 0) + 1; o.append(dict(i=i, id=f"{k}-{n[k]}", kind=kind[p["type"]]))
    return o


def masts(q, stalls, glow):
    """Lamps on the open top of a parking deck: panes that glow and look down, 3.5 to 14 m above the stall next to them; the two or four heads of a mast count as one lamp."""
    i = q["idx0"].reshape(-1, 3); t = q["pos0"][i[q["em0"][i[:, 0], 0].astype(int) == glow]].astype(float); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(n, axis=1); c = t[(a > 0) & (n[:, 1] < -.95 * a)].mean(1); s = np.array([p[:3] for p in stalls], float); L = []
    for x, y, z in c:
        k = np.hypot(s[:, 0] - x, s[:, 1] + z); j = int(k.argmin())
        if k[j] > 16 or not 3.5 < y - s[j, 2] < 14: continue
        g = next((g for g in L if np.hypot(g[0][0] - x, g[0][2] - z) < 2.8), None)
        if g is None: L.append([(x, y, z)])
        else: g.append((x, y, z))
    return [[*(round(float(v), 2) for v in np.mean(g, 0)), "deck"] for g in L]


def main():
    """With --dry: takes .cache/props/props_dry.json and writes to .cache/props/dry (look at it with tools/shot.mjs --swap places.bin.gz=.cache/props/dry/places.bin.gz)."""
    global OUT; src = os.path.join(ROOT, "data", "geo", "props.json")
    if "--dry" in sys.argv: OUT = os.path.join(CACHE, "dry"); os.makedirs(OUT, exist_ok=True); src = os.path.join(CACHE, "props_dry.json")
    S = Campus().drawn(); F = Floors(S); t = os.path.join(OUT, "types.json"); lib = json.load(open(t if os.path.exists(t) else os.path.join(CACHE, "types.json"))); P = json.load(open(src, encoding="utf8")); gone = {}
    A = []
    for p in P:
        if p["type"] == "stall": continue
        if p["type"] not in lib["types"]: gone[p["type"]] = gone.get(p["type"], 0) + 1; continue
        A.append(p)
    if gone: print("not in the library:", gone)
    A.sort(key=lambda p: (int((p["x"] + 2000) // 64), int((p["y"] + 2000) // 64), p["type"], p["y"])); types = sorted({p["type"] for p in A}); texts = [""] + sorted({p[k] for p in A for k in ("text", "text2") if p.get(k)}); n = len(A); g = lambda f, dt: np.array([f(p) for p in A], dt)
    W = [w for w in json.load(open(os.path.join(CACHE, "wires_dry.json" if "--dry" in sys.argv and os.path.exists(os.path.join(CACHE, "wires_dry.json")) else "wires.json"))) if abs(w[0]) < 1600]
    def hang(p):
        """What hangs on a signal wire follows the wire, not the ground below it (6.55 m at the poles, 0.35 m of sag: src/world/props/wires.ts)."""
        q = np.array([p["x"], p["y"]]); best = (1e9, 0.)
        for x0, y0, x1, y1, k in W:
            if k != "span": continue
            a, b = np.array([x0, y0]), np.array([x1, y1]); t = np.clip((q - a) @ (b - a) / max((b - a) @ (b - a), 1e-6), 0, 1); d = float(np.hypot(*(a + (b - a) * t - q)))
            if d < best[0]: best = (d, float(S.height(*a)) * (1 - t) + float(S.height(*b)) * t + 6.55 - 1.4 * t * (1 - t))
        return best[1] - float(S.height(*q)) - p.get("up", 0.)
    def near(p, x, y):
        """The floor of a parking deck or a covered drive under a wheel: the one nearest to the height in the list of the model."""
        h = [float(v) for v in F.at(x, y) if abs(v - p["z"]) < .35]; return min(h, key=lambda v: abs(v - p["z"])) if h else p["z"]
    def wheels(p):
        """A car stands on its four wheels: height above the ground under its middle, slopes to its right and to its back.  Also for flat things beside a step, where the grid knows no slope."""
        t = lib["meta"][p["type"]]; ax = t.get("axles"); r, b = vec(p["heading"] + 90), -vec(p["heading"]); q = [(x, z) for x in ((-ax[2], ax[2]) if ax else (-.75, .75) if t.get("car") else (-.3, .3)) for z in ((ax[0], ax[1]) if ax else (-1.4, 1.4) if t.get("car") else (-.3, .3))]
        c = np.array([p["x"], p["y"]]); w = [c + r * x + b * z for x, z in q]; h = [near(p, *v) if "z" in p else float(S.height(*v)) + F.up(*v, reach=.35) for v in w]; s, *_ = np.linalg.lstsq(np.array([(1., x, z) for x, z in q]), np.array(h), rcond=None); return float(s[0]) - float(S.height(*c)), float(np.clip(s[1], -.3, .3)), float(np.clip(s[2], -.3, .3))
    cut = lambda p: any(S.ground.cell[int(np.clip(960. - p["y"] - v, 0, 1439)) * 1440 + int(np.clip(p["x"] + u + 620., 0, 1439))] >= 0 for u in (-.7, 0, .7) for v in (-.7, 0, .7))
    stand = [lie(S, F, p) if p["type"] in LID else wheels(p) if (lib["meta"][p["type"]].get("car") and "z" in p) or p.get("tilt") == 1 and (lib["meta"][p["type"]].get("car") or cut(p)) else None for p in A]
    up = np.array([hang(p) if p["type"] in ("sighead", "lanesign") else p["z"] - float(S.height(p["x"], p["y"])) if "z" in p and not w else w[0] if w else F.up(p["x"], p["y"]) for p, w in zip(A, stand)]); steps = np.array([float(S.height(p["x"], p["y"]) - S.plain(p["x"], p["y"])) for p in A]); print("raised by kerbs, steps and terraces:", int((np.abs(up) > .02).sum()), "highest", round(float(up.max()), 2), [(p["type"], round(p["x"], 1), round(p["y"], 1), round(float(u), 2)) for p, u in zip(A, up) if u > .32 and p["type"] not in ("sighead", "lanesign")][:40]); col = lambda p: tuple(int(p.get("color", "#ffffff")[k:k + 2], 16) for k in (1, 3, 5))
    planes = dict(type=g(lambda p: types.index(p["type"]), "u1"), x=g(lambda p: round(p["x"] * 100), "<i4"), z=g(lambda p: round(-p["y"] * 100), "<i4"), up=np.round((np.array([p.get("up", 0.) for p in A]) + up + steps) * 1000).astype("<i2"), heading=g(lambda p: round((p["heading"] % 360) / 360 * 65535), "<u2"),
                  sx=g(lambda p: round((p.get("scale") or [1, 1])[0] * 1000), "<u2"), sy=g(lambda p: round((p.get("scale") or [1, 1])[1] * 1000), "<u2"), color=np.array([col(p) for p in A], "u1").T.reshape(-1), bits=g(lambda p: p.get("bits", 0) | (32 if p.get("metal") else 0) | (16 if p.get("group") else 0), "u1"),
                  a=g(lambda p: texts.index(p.get("text", "") or ""), "u1"), b=g(lambda p: texts.index(p.get("text2", "") or ""), "u1"), slope=np.array([round((w[1] if w else p.get("slope", 0.)) * 10000) for p, w in zip(A, stand)], "<i2"), slope2=np.array([round((w[2] if w else 0.) * 10000) for w in stand], "<i2"),
                  flags=np.array([(FLAG["slope"] if w or p.get("tilt") == 2 else FLAG["ground"] if p.get("tilt") == 1 else 0) | (FLAG[p["season"]] if p.get("season") in ("autumn", "cool", "warm") else 0) | (FLAG["fair"] if p.get("when") == "fair" else 0) | (FLAG["round"] if not PANEL(p["type"]) and (p.get("scale") or [1, 1])[0] != (p.get("scale") or [1, 1])[1] else 0) for p, w in zip(A, stand)], "u1"))
    kinds = ["span", "wood", "steel"]
    planes["wire"] = np.round(np.array([w[:4] for w in W]) * 100).astype("<i4").reshape(-1); planes["wirekind"] = np.array([kinds.index(w[4]) for w in W], "u1")
    # lanes
    L = campus_lanes(S)
    B = [b for b in pickle.load(open(os.path.join(ROOT, ".cache", "ground", "bridges.pkl"), "rb")) if b["kind"] == "road"] if os.path.exists(os.path.join(ROOT, ".cache", "ground", "bridges.pkl")) else []
    def lift(p):
        """Height of a bridge deck above the terrain grid, 0 elsewhere."""
        o = np.zeros(len(p))
        for b in B:
            d = np.hypot(*(p[:, None] - b["q"][None]).transpose(2, 0, 1)); i = d.argmin(1); m = (d[np.arange(len(p)), i] < 6.5) & (i > 0) & (i < len(b["q"]) - 1); g_ = np.array([float(S.height(*q)) for q in p]); o = np.where(m, np.maximum(0, b["z"][i] - g_), o)
        return o
    pts = np.concatenate([l["p"] for l in L]); planes["lane"] = np.round(np.c_[pts[:, 0], -pts[:, 1]] * 100).astype("<i4").reshape(-1); planes["lanelift"] = np.round(np.concatenate([lift(l["p"]) for l in L]) * 1000).astype("<i2")
    stops = []
    for p in A:
        if p["type"] != "sign_shuttle": continue
        q = np.array([p["x"], p["y"]]); best = None
        for i, l in enumerate(L):
            if l["kind"] or l["lane"] or l["ring"]: continue
            c = l["p"]; k = int(np.hypot(*(c - q).T).argmin()); d = float(np.hypot(*(c[k] - q))); t = c[min(k + 1, len(c) - 1)] - c[max(k - 1, 0)]; right = t[0] * (q - c[k])[1] - t[1] * (q - c[k])[0] < 0
            if right and d < 7.5 and (best is None or d < best[0]): best = (d, i, round(float(cum(c)[k]), 1))
        if best: stops.append([best[1], best[2]])
    road = dict(n=[len(l["p"]) for l in L], kind=[l["kind"] for l in L], v=[round(l["speed"], 1) for l in L], j=[l["junction"] for l in L], g=[l["group"] for l in L], r=[l["rule"] for l in L], io=[int(l["entry"]) + 2 * int(l["exit"]) for l in L], rank=[l["rank"] for l in L], lane=[l["lane"] for l in L], next=[[[int(a), round(w, 2)] for a, w in l["next"]] for l in L], cross=[l["cross"] for l in L], hit=[l["conflict"] for l in L], stops=stops)
    head, blob, pos = dict(v=1, n=n, types=types, texts=texts, sights=signs_of_life(types, A), names={str(i): p["name"] for i, p in enumerate(A) if p.get("name")}, wires=kinds, road=road, planes=[]), [], 0
    for k, v in planes.items(): b = v.tobytes(); head["planes"].append([k, v.dtype.str.lstrip("<|"), pos, v.size]); pad = -len(b) % 4; blob.append(b + b"\0" * pad); pos += len(b) + pad
    h = json.dumps(head, separators=(",", ":"), ensure_ascii=False).encode(); h += b" " * (-len(h) % 4); z = gzip.compress(struct.pack("<I", len(h)) + h + b"".join(blob), 9, mtime=0); open(os.path.join(OUT, "places.bin.gz"), "wb").write(z)
    # lights
    lamps = []
    for p, u in zip(A, up):
        l = lib["meta"][p["type"]].get("lamp")
        if not l: continue
        a = np.radians(p["heading"]); sx, sy = p.get("scale") or [1, 1]; lx, lz = l[0] * sx, l[2] * sx; lamps.append([round(p["x"] + lx * np.cos(a) - lz * np.sin(a), 2), round(float(S.height(p["x"], p["y"])) + u + p.get("up", 0) + l[1] * sy, 2), round(-p["y"] + lx * np.sin(a) + lz * np.cos(a), 2), l[3] if sy > .7 else "walk"]) # a street lamp on a short post gives no more light than one beside a walk
    own = len(lamps); d = os.path.join(ROOT, ".cache", "buildings"); glow = next(m["id"] for m in json.load(open(os.path.join(ROOT, "tools", "buildings", "materials.json"), encoding="utf8")) if m["name"] == "lamp_glow")
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:                       # wall lamps of the landmark models
        if f.endswith(".npz") and not f.startswith("_"):
            try:
                q = np.load(os.path.join(d, f), allow_pickle=False); m = json.loads(str(q["meta"])); lamps += [[round(l["x"], 2), round(l["y"], 2), round(l["z"], 2), l.get("kind") if l.get("kind") in ("walk", "road", "bollard") else "sconce"] for l in m.get("lights", [])]
                if len(m.get("cars") or []) > 9: lamps += masts(q, m["cars"], glow)
            except Exception as e: print("lights of", f, "skipped:", e)
    json.dump(lamps, open(os.path.join(OUT, "lamps.json"), "w"), separators=(",", ":")); c = {}
    for l in lamps: c[l[3]] = c.get(l[3], 0) + 1
    print(n, "things of", len(types), "types;", len(head["sights"]), "sights;", len(W), "wire spans;", len(L), "lanes,", round(sum(cum(l["p"])[-1] for l in L if not l["kind"])), "m,", len(stops), "shuttle stops;", len(z) // 1000, "kB;", own, "lamps +", len(lamps) - own, "on buildings", c)


if __name__ == "__main__": main()
