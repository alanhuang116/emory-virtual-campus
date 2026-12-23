"""Does everything in data/geo/props.json stand where a thing can stand?      python tools/props/check.py [other.json]
Lists what stands in the way of people, on a step, on the coping of a wall, in a wall of a building model or in another thing.  Same measures as place.py, but nothing is moved."""
import collections, gzip, json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, shapely
from campus import ROOT, Campus
from pack_places import LID, Floors
from room import LINE, Room, flat


BARS = dict(fence_tennis=(0, 3.05), fence_sub=(0, 3.05), fence_low=(0, 3.05), fence_screen=(0, 3.05), fence_tgate=(0, 1.17), fence_tgateb=(1.16, 2.33), fence_picket=(0, 2.44), rail=(0, 1.5), chain=(-1.3, 1.3))
def crossings(P):
    """Fences, chains and handrails across a way of the walkway graph: people of the crowd would go through them, a visitor who follows them is stopped."""
    G = json.load(open(os.path.join(ROOT, "public", "assets", "world", "nav.json"))); N = np.array(G["nodes"], float)[:, :2]; seg = []; out = []
    for p in P:
        if p["type"] in BARS:
            h = np.radians(p["heading"]); c, s = np.cos(h), np.sin(h); sx = (p.get("scale") or [1])[0]; seg.append([v for x in BARS[p["type"]] for v in (p["x"] + c * x * sx, -p["y"] + s * x * sx)])
    A = np.array(seg); f = A[:, 2:] - A[:, :2]; T = [p for p in P if p["type"] in BARS]
    for a, b, *_, k in ((e[0], e[1], e[3]) for e in G["edges"]):
        if G["kinds"][k] == "indoor": continue
        p, d = N[a], N[b] - N[a]; w = A[:, :2] - p; n = d[0] * f[:, 1] - d[1] * f[:, 0]
        with np.errstate(all="ignore"): t = (w[:, 0] * f[:, 1] - w[:, 1] * f[:, 0]) / n; u = (w[:, 0] * d[1] - w[:, 1] * d[0]) / n
        out += [f"{T[j]['type']} at ({p[0] + d[0] * t[j]:.1f}, {-p[1] - d[1] * t[j]:.1f}), {G['kinds'][k]}" for j in np.flatnonzero((np.abs(n) > 1e-9) & (t > 0) & (t < 1) & (u > 0) & (u < 1))]
    return out


def lids(S, f):
    """Covers and gratings as places.bin.gz lays them against the visible ground: height of the upper edge of the rim over it, at sixteen points (corners and middles of the sides of a rectangle)."""
    S = S.drawn(); F = Floors(S); b = gzip.open(f).read(); n, = struct.unpack("<I", b[:4]); H = json.loads(b[4:4 + n]); P = {k: np.frombuffer(b, t if t == "u1" else "<" + t, c, 4 + n + o) for k, t, o, c in H["planes"]}; far = []; out = []; a = np.arange(16) * np.pi / 8; m = 0
    for i in range(H["n"]):
        t = H["types"][P["type"][i]]
        if t not in LID: continue
        m += 1; w = LID[t]; s = P["sx"][i] / 1000; x, z, h = P["x"][i] / 100, P["z"][i] / 100, P["heading"][i] / 65535 * 2 * np.pi; q = (np.c_[np.cos(a), np.sin(a)] * w if not isinstance(w, tuple) else np.array([(u, v) for u in (-w[0], 0, w[0]) for v in (-w[1], 0, w[1]) if u or v])) * s
        y = float(S.plain(x, -z)) + P["up"][i] / 1000 + .007 + q @ [P["slope"][i] / 1e4, P["slope2"][i] / 1e4]; p = np.c_[x + np.cos(h) * q[:, 0] - np.sin(h) * q[:, 1], z + np.sin(h) * q[:, 0] + np.cos(h) * q[:, 1]]
        d = y - [float(S.height(u, -v)) + F.up(u, -v, reach=.35) for u, v in p]; far.append((d.min(), d.max()))
        if d.min() < -.01 or d.max() > .0101: out.append(f"{t} ({x}, {-z}): {d.min() * 100:.1f} to {d.max() * 100:.1f} cm")
    far = np.array(far or [(0, 0)]); print(f"{m} covers and gratings: edge of the rim {far.min() * 100:.1f} to {far.max() * 100:.1f} cm over the ground"); return out


def main(f):
    S = Campus(); R = Room(S); F = Floors(S); P = [o for o in json.load(open(f, encoding="utf8")) if o["type"] != "stall"]; out = collections.defaultdict(list); name = lambda o: f"{o['type']} ({o['x']}, {o['y']}) {o['source']}"; rack = lambda o: o["type"].startswith("bike") or o["type"] in ("hoop", "boa")
    L = [(o, g) for o in P if not flat(o["type"]) and o["type"] != "banner" and not (o.get("up", 0) > .2 and not o["type"].startswith("lamp")) and (g := R.shape(o)) is not None]; T = shapely.STRtree([g for _, g in L])
    for i, (o, g) in enumerate(L):
        if "z" in o and o["z"] - float(S.height(o["x"], o["y"])) > 3: continue                 # cars on the roof of a parking deck
        n = R.need(o, g)
        if n and R.foot.gap(g, n)[0] < n - .05: out["in the way"].append(f"{name(o)}: {R.foot.gap(g, n)[0]:.2f} m")
        elif n and R.lane.gap(g, .45)[0] < .4: out["in a service road"].append(name(o))
        if "z" in o and o["type"] not in (*LINE, "fdc", "hosebib"):                                   # those two hang on a wall
            if not any(abs(v - o["z"]) < .05 for v in F.at(o["x"], o["y"])): out["on a terrace that is not there"].append(f"{name(o)}: {o['z']} m, floors {np.round(F.at(o['x'], o['y']), 2)}")
        elif "z" not in o:
            if o["type"] not in LINE and R.step.gap(g, .06)[0] < .03: out["on a step or wall"].append(name(o))
            u = F.up(o["x"], o["y"]); t = float(S.height(o["x"], o["y"]))
            if o["type"] not in LINE and u > .3: out["on a coping or deck"].append(f"{name(o)}: {u:.2f} m up")
            if (v := [round(float(v) - t, 2) for v in F.at(o["x"], o["y"]) if v - t - u > .3 and (v - t - u < 2.2 or S.bld(o["x"], o["y"]) < -.3)]): out["under a floor"].append(f"{name(o)}: floor {v} m above the ground")
        for k in T.query(g):
            e, q = L[k]
            if k <= i or rack(o) and rack(e) or o["type"] in LINE and e["type"] in LINE or {o["type"].split("_")[0], e["type"].split("_")[0]} in ({"chair", "table"}, {"umbrella", "table"}, {"umbrella", "chair"}, {"lamp", "pedestal"}): continue
            if (a := shapely.area(shapely.intersection(g, q))) > .003: out["in each other"].append(f"{name(o)} and {name(e)}: {a * 1e4:.0f} cm2")
    for o, g in L:
        if o["type"] not in LINE and "z" not in o and R.walled(g): out["in a wall"].append(name(o))
    out["across a way of the walkway graph"] = crossings(P); q = os.path.join(ROOT, *(("public", "assets", "props") if os.path.basename(f) == "props.json" else (".cache", "props", "dry")), "places.bin.gz")
    if os.path.exists(q): out["cover more than 1 cm out of the ground or in it"] = lids(S, q)
    print(len(P), "things,", len(L), "with a body")
    for k, v in out.items(): print(f"{k}: {len(v)}"); [print("   ", x) for x in v[:60]]
    return out


if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "geo", "props.json"))
