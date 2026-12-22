"""Fit true position and width of every OSM street and walk to the measured evidence (tools/ground/evidence.py).

Each way is cut at junctions.  Along every piece, stations 1 m apart look 9 m left and right; dynamic programming picks the left and
right edge that best separate paving from everything else, with a weak pull toward the OSM line and a usual width.  The result is
smoothed to one clean centreline and one width per piece.  Output .cache/ground/ways.pkl.
"""
import math, os, pickle, sys
import numpy as np, shapely
from numba import njit
from scipy import ndimage as ndi
from shapely.geometry import LineString, box
from gcommon import *
import osm
RES = .3; BIN = .25; REACH = 9.0; NB = int(2 * REACH / BIN)
ROAD_W = dict(motorway=22, trunk=16, primary=15, secondary=13.5, tertiary=8.5, tertiary_link=6, secondary_link=6, residential=7.2, unclassified=6.8, living_street=5.5, service=5.2)
FOOT_W = dict(pedestrian=4.5, cycleway=3.0, footway=1.9, path=1.4, steps=2.4)


def rasters(split=False):
    """Summed class evidence per 0.3 m cell: [3, 4800, 4800] (asphalt, light paving, soft); split=True gives (lidar, photo)."""
    f = os.path.join(WORK, "ev_sum.npy"); g = os.path.join(WORK, "ev_split.npz")
    if not (os.path.exists(g) and os.path.getmtime(g) > os.path.getmtime(os.path.join(WORK, "evidence.npz"))):
        E = np.load(os.path.join(WORK, "evidence.npz")); P = E["pts"]; lp = E["lp"]; n = 4800; k = np.clip(((Y1 - P[:, 1]) / RES).astype(int), 0, n - 1) * n + np.clip(((P[:, 0] - X0) / RES).astype(int), 0, n - 1)
        lp = np.clip(lp - lp.mean(1, keepdims=True), -4, 4); q = E["photo_lp"].astype(np.float32); q = np.clip(q - q.mean(2, keepdims=True), -3.5, 3.5) * E["photo_w"][..., None] * .35
        l = np.stack([np.bincount(k, lp[:, i], n * n).reshape(n, n) for i in range(3)]).astype(np.float32); q = q.transpose(2, 0, 1).astype(np.float32); np.save(f, l + q); np.savez(g, lidar=l, photo=q)
    if split: z = np.load(g); return z["lidar"], z["photo"]
    return np.load(f)


@njit(cache=True)
def solve(D, off, w0, wmin, wmax, lam, gc, gw, sc):
    """Best (left, right) bin per station. D [S,B] = evidence for 'inside' minus 'outside', off = prior centre bin."""
    S, B = D.shape; C = np.zeros((S, B + 1))
    for s in range(S):
        for b in range(B): C[s, b + 1] = C[s, b] + D[s, b]
    lo = max(1, int(wmin)); hi = min(B, int(wmax)); W = hi - lo + 1; V = np.full((S, B, W), -1e18); F = np.zeros((S, B, W), np.int32)
    for s in range(S):
        for a in range(B):
            for wi in range(W):
                b = a + lo + wi
                if b > B: break
                c = .5 * (a + b) - off[s]; w = b - a - w0; u = C[s, b] - C[s, a] - gc * c * c / (sc * sc) - gw * w * w
                if s == 0: V[s, a, wi] = u; continue
                best = -1e18; bi = 0
                for da in range(-1, 2):
                    for db in range(-1, 2):
                        a2 = a + da; w2 = wi + db - da
                        if a2 < 0 or a2 >= B or w2 < 0 or w2 >= W or a2 + lo + w2 > B: continue
                        v = V[s - 1, a2, w2] - lam * (abs(da) + abs(db))
                        if v > best: best = v; bi = a2 * W + w2
                V[s, a, wi] = u + best; F[s, a, wi] = bi
    k = np.argmax(V[S - 1]); out = np.zeros((S, 2)); tot = V[S - 1].ravel()[k]
    for s in range(S - 1, -1, -1):
        a = k // W; wi = k % W; out[s, 0] = a; out[s, 1] = a + lo + wi
        if s > 0: k = F[s, a, wi]
    return out, tot


def resample(c, step=1.0):
    g = LineString(c); n = max(2, int(round(g.length / step)) + 1); q = shapely.get_coordinates(shapely.line_interpolate_point(g, np.linspace(0, g.length, n))); return q


def frame(q, sg=2.0):
    """Smooth tangents and left normals of a resampled line."""
    t = np.gradient(q, axis=0); t = ndi.gaussian_filter1d(t, min(sg, len(q) / 4), axis=0, mode="nearest"); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); return t, np.c_[-t[:, 1], t[:, 0]]


def profiles(E, q, nrm, tan):
    """Evidence [3, S, NB] summed over 1 m of way × 0.25 m across. Bin 0 is the far right, bins grow toward the left."""
    t = (np.arange(NB) + .5) * BIN - REACH; out = 0
    for ds in (-.375, -.125, .125, .375):
        x = q[:, 0:1] + nrm[:, 0:1] * t + tan[:, 0:1] * ds; y = q[:, 1:2] + nrm[:, 1:2] * t + tan[:, 1:2] * ds
        c = np.clip(((x - X0) / RES).astype(int), 0, 4799); r = np.clip(((Y1 - y) / RES).astype(int), 0, 4799); out = out + E[:, r, c]
    return out * (.25 * BIN / RES / RES)


def pieces(d):
    """OSM ways cut at shared nodes, inside the core box."""
    core = box(*CORE).buffer(15); use = {}; keep = []
    for i, (refs, t) in d["ways"].items():
        h = t.get("highway")
        if h not in ROAD_W and h not in FOOT_W: continue
        if t.get("area") == "yes" or t.get("indoor") == "yes": continue
        r = [x for x in refs if x in d["ids"]]
        if len(r) < 2 or not LineString([d["xy"][d["ids"][x]] for x in r]).intersects(core): continue
        keep.append((i, r, t))
        for k, x in enumerate(r): use[x] = use.get(x, 0) + (1 if 0 < k < len(r) - 1 else 2)
    for i, r, t in keep:
        a = 0
        for k in range(1, len(r)):
            if k == len(r) - 1 or use[r[k]] > 1:
                c = np.array([d["xy"][d["ids"][x]] for x in r[a:k + 1]]); a0 = a; a = k
                if LineString(c).length > .3: yield dict(way=i, n0=r[a0], n1=r[k], tags=t, xy=c)


def main():
    d = osm.load(); E = rasters(); out = []
    for p in pieces(d):
        t = p["tags"]; h = t["highway"]; road = h in ROAD_W; w0 = ROAD_W.get(h) or FOOT_W[h]
        if t.get("lanes", "").isdigit() and road and h != "service": w0 = max(w0, 3.2 * int(t["lanes"]))
        if t.get("oneway") in ("yes", "-1") and road and h != "service": w0 = min(w0, 3.4 * int(t.get("lanes", 1)) + 1.2)
        try: w0 = float(t["width"].split()[0]); known = True
        except Exception: known = False
        if t.get("footway") == "crossing" or h == "steps": known = known or False
        q = resample(p["xy"]); tan, nrm = frame(q); hidden = t.get("tunnel") or t.get("bridge") == "yes" or t.get("covered") == "yes" or str(t.get("layer", "0")) != "0"
        r = dict(p, road=road, w0=w0, q=q, hidden=bool(hidden)); L = len(q)
        if L < 4 or hidden or t.get("footway") == "crossing": r.update(fit=False); out.append(r); continue
        e = profiles(E, q, nrm, tan); A, C, S = e; res = []
        kinds = [("asphalt", A - np.maximum(C, S)), ("light", C - np.maximum(A, S))]
        if not road and t.get("footway") != "sidewalk": kinds.append(("any", np.maximum(A, C) - S))
        if t.get("footway") == "sidewalk" and t.get("surface") != "asphalt": kinds = kinds[1:]
        for name, D in kinds:
            wmax = (w0 * 1.7 + 2) if road else max(4.5, w0 * 1.8); o, tot = solve(np.clip(D, -6, 6) - .25, np.full(L, NB / 2.), w0 / BIN, (3.0 if road else .8) / BIN, min(wmax, 17) / BIN, 2.5, .5, (.02 if road else .05) * (4 if known else 1), (1.6 if road else 1.3) / BIN)
            a = (o[:, 0] * BIN - REACH); b = (o[:, 1] * BIN - REACH); inside = float(sum(np.clip(D[s], -6, 6)[int(o[s, 0]):int(o[s, 1])].sum() for s in range(L))) / L; res.append((tot / L, name, a, b, inside))
        res.sort(key=lambda x: -x[0]); base = {x[1]: x for x in res}; pick = res[0]
        if not road and pick[1] == "any":  # "any" explains mixtures; prefer the plain material when it is nearly as good
            alt = max((x for x in res if x[1] != "any"), key=lambda x: x[0])
            if alt[0] > pick[0] - 1.0: pick = alt
        r.update(fit=True, mat=pick[1], a=pick[2], b=pick[3], score=pick[4], scores={k: v[0] for k, v in base.items()}); out.append(r)
    pickle.dump(out, open(os.path.join(WORK, "ways.pkl"), "wb")); f = [r for r in out if r["fit"]]
    print(len(out), "pieces,", len(f), "fitted; median score", np.median([r["score"] for r in f]).round(2))
    for k in ("footway", "steps", "path", "service", "residential", "tertiary", "secondary", "pedestrian"):
        s = [r for r in f if r["tags"]["highway"] == k]
        if s: print(k, len(s), "width", np.percentile(np.concatenate([r["b"] - r["a"] for r in s]), [10, 50, 90]).round(2), "offset", np.percentile(np.concatenate([(r["b"] + r["a"]) / 2 for r in s]), [5, 50, 95]).round(2), {m: sum(r["mat"] == m for r in s) for m in ("asphalt", "light", "any")})


if __name__ == "__main__": main()
