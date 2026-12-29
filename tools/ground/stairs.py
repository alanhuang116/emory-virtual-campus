"""Where the outdoor stairs lie: axis, width, flights and landings of every stair of the map that no building model brings along, read from the lidar.

Along the axis of a stair (the line of the map, moved onto the photo by smooth_ways.py) the returns are fitted with a path that is either level ground / landing or a flight of
one even slope; the cheapest path decides where flights begin and end.  What the lidar cannot decide (stairs under trees, one or two steps, widths) comes from the hand table EDIT.
Output .cache/ground/stairs.pkl: list of dict(way, tags, name, axis [n,2] campus metres, w, prof [k,2] = distance along the axis and height of the line through the nosings,
flights [(s0, z0, s1, z1, risers)], mat, cheek, rail, poly, guess); read by heights.py (the ground beside a stair lies at its height), mesh2d.py (no ground inside `poly`) and pieces.py (geometry)."""
import os, pickle, sys, time
import numpy as np, shapely
from scipy.spatial import cKDTree
from gcommon import *

SKIP = {124303988, 161880947, 167782397, 171973381, 762657469, 1081976424, 1081976428, 870513744,  # their building models have them
        1081976401,                                                                          # a sloping walk along the Oxford Road Building; its curved flight is in the model
        1081976415, 1169321491, 1490902422, 1490902424, 1490902426, 1490902428, 1490902430, 1490903993, 1491036701, 1491036702,  # the lidar shows an even slope and no step
        1491036703, 1491036705,                                                              # garden of the Health Sciences Research Building: its model draws all four flights
        870475773, 870475775,                                                                # lead to a porch of the school that no model has
        1081976377, 1081976365, 1081976367,                                                  # the model lawley-fountain draws them
        762653235}                                                                           # stair well at Eagle Hall, between walls on all sides
CHEEK = .25  # width of the side walls
# Hand table: way -> dict(any of: axis, w, flights [(s0, z0, s1, z1)] along the axis, side = distance from the axis to the left at which it really lies).  Filled after a look at photo and returns.
EDIT = {
    171973376: dict(axis=[(-42.1, 158.3), (-45.5, 165.0)], w=3.0, flights=[(0, -4.38, 3.0, -6.2), (4.6, -6.25, 7.5, -8.02)]),  # passage beside Tarbutton Hall; the second flight lies under trees and is assumed
    171973380: dict(axis=[(-171.6, -76.0), (-174.24, -77.06)], w=2.4, flights=[(0, -3.15, 2.84, -4.80)]),
    493801914: dict(flights=[(-.3, -1.95, 3.6, -.42)]),  # under trees, only the ground at both ends is measured
    870475733: dict(flights=[(0, 17.65, 1.05, 17.13)]), 870475735: dict(flights=[(0, 17.07, 1.05, 16.55)]),  # three risers each in the map
    1079877531: dict(flights=[(1.0, -10.58, 3.7, -9.28)]), 1081976396: dict(axis=[(-216.8, -106.8), (-229.5, -115.2)], w=2.2), 1081976399: dict(w=1.6, join=6.0),
    547800233: dict(axis=[(-142.38, 39.22), (-148.97, 48.77)], w=3.0),  # sunk court of White Hall: width and place from the returns (its modeller)
    1490903990: dict(flights=[(1.0, 11.65, 3.2, 12.5)]), 1490903995: dict(flights=[(.2, 10.95, 1.4, 11.40)]), 1490903997: dict(flights=[(.2, 11.45, 1.4, 11.90)]), 1490903999: dict(flights=[(0, 11.95, .8, 12.25)]), 1490904001: dict(flights=[(.2, 12.30, 1.4, 12.75)]),
}
# Stairs that the map does not have: name, axis (campus metres), width, flights as above
MORE = [
]
SLOPES = np.array([.30, .36, .40, .44, .48, .52, .57])  # rise over run of flights out of doors: 13/43 cm to 17/30 cm


def along(axis, s):
    """Points at distances s along a polyline, carried on straight beyond its ends, and unit directions there."""
    a = np.asarray(axis, float); d = np.diff(a, axis=0); l = np.hypot(*d.T); S = np.r_[0, np.cumsum(l)]; u = d / l[:, None]; k = np.clip(np.searchsorted(S, s, "right") - 1, 0, len(d) - 1); return a[k] + u[k] * (np.asarray(s) - S[k])[:, None], u[k]


def frame(axis, P):
    """Distance along and across (left +) a polyline for points."""
    a = np.asarray(axis, float); d = np.diff(a, axis=0); l = np.hypot(*d.T); S = np.r_[0, np.cumsum(l)]; best = np.full(len(P), 1e9); s, t = np.zeros(len(P)), np.zeros(len(P))
    for i in range(len(d)):
        u = d[i] / l[i]; v = P - a[i]; q = v @ u; lo, hi = (-1e9 if i == 0 else 0), (1e9 if i == len(d) - 1 else l[i]); c = np.clip(q, lo, hi); w = v @ np.array([-u[1], u[0]]); e = np.hypot(q - c, w); m = e < best; best[m] = e[m]; s[m] = S[i] + c[m]; t[m] = w[m]
    return s, t


def fit(s, z, w, L, z0, z1, ext=4.0, ds=.1, dz=.01, switch=3.0):
    """Flights of a stair from returns (distance along the axis, height, weight).  z0, z1: rough heights at both ends.  Returns prof [(s, z)] and flights [(s0, z0, s1, z1)]."""
    lo, hi = min(z0, z1) - .9, max(z0, z1) + .9; g = np.arange(lo, hi, dz); m = int(round((L + 2 * ext) / ds)) + 1; sg = 1 if z1 >= z0 else -1; steps = [0, -1, 1] ; K = 1 + len(SLOPES); n = len(g)
    D = np.zeros((m, n)); i = np.rint((s + ext) / ds).astype(int); ok = (i >= 0) & (i < m) & (z > lo - .3) & (z < hi + .5)
    for a, h, q in zip(i[ok], z[ok], w[ok]): D[a] += q * np.minimum(((g - h) / .07) ** 2, 6.)
    C = np.full((K, n), 1e9); C[0] = D[0]; back = np.zeros((m, K, n), np.int32)  # back: 8 * index of the height before + mode before
    ks = np.rint(sg * SLOPES * ds / dz * 1000) / 1000
    for a in range(1, m):
        N = np.full((K, n), 1e9); B = np.zeros((K, n), np.int32)
        for md in range(K):
            opts = [(0, 0.), (-1, .12), (1, .12)] if md == 0 else [(int(np.floor(ks[md - 1] * a) - np.floor(ks[md - 1] * (a - 1))), .05)]
            for prev in range(K):
                if md and prev and md != prev: continue
                pay = switch if (md > 0) != (prev > 0) else 0.
                for d, p in opts:
                    src = np.arange(n) - d; k = (src >= 0) & (src < n); v = np.full(n, 1e9); v[k] = C[prev, src[k]] + p + pay; u = v < N[md]; N[md][u] = v[u]; B[md][u] = src[u] * 8 + prev
        C = N + D[a]; back[a] = B
    j = int(C[0].argmin()); md = 0; Z, M = np.zeros(m), np.zeros(m, int)
    for a in range(m - 1, -1, -1): Z[a] = g[j]; M[a] = md; q = back[a, md, j]; j, md = q // 8, q % 8
    S = np.arange(m) * ds - ext; fl = []; a = 0
    while a < m:
        if M[a]:
            b = a
            while b + 1 < m and M[b + 1]: b += 1
            fl.append((S[a] - ds, Z[a - 1] if a else Z[a], S[b], Z[b])); a = b
        a += 1
    return np.c_[S, Z], fl, float(C[0].min())


def survey():
    L = lidar(); P = L["xyz"].astype(np.float64); P[:, 2] -= BASE; return P, L["cls"], cKDTree(P[:, :2])


def returns(axis, w, P, c, tree, ext=4.0):
    """Returns on a stair: distance along, height, weight; what hangs above (trees, rails) is left out by the lowest height near by."""
    a = np.asarray(axis, float); L = np.hypot(*np.diff(a, axis=0).T).sum(); q, _ = along(a, np.arange(-ext, L + ext + .01, 1.0)); k = np.unique(np.concatenate([np.array(v, int) for v in tree.query_ball_point(q, w / 2 + 1.2)] + [np.zeros(0, int)])).astype(int)
    if not len(k): return np.zeros(0), np.zeros(0), np.zeros(0)
    s, t = frame(a, P[k, :2]); m = (np.abs(t) < w / 2 + .15) & (s > -ext) & (s < L + ext); k, s, t = k[m], s[m], t[m]; z = P[k, 2]; low = np.array([z[np.abs(s - v) < .45].min() for v in s]) if len(s) else z; m = z < low + .55; return s[m], z[m], np.where(c[k] == 2, 1., .5)[m]


def ways():
    import osm
    d = osm.load(); W = {}
    for r in pickle.load(open(os.path.join(WORK, "ways_smooth.pkl"), "rb")):
        if r["tags"].get("highway") == "steps" and r["way"] not in SKIP: W.setdefault(r["way"], []).append(r)
    for i, v in W.items():
        r = max(v, key=lambda r: len(r["line"])); l = np.asarray(r["line"], float)[:, :2]
        if len(v) > 1: l = np.array(osm.coords(d, d["ways"][i][0]), float)
        if (l.min(0) > [X0 + 8, Y0 + 8]).all() and (l.max(0) < [X1 - 8, Y1 - 8]).all(): yield i, r["tags"], l, float(np.clip(np.median(r["wid"]), 1.5, 9)), r


def drawn(polys, lo, hi):
    """Which of these outlines a finished building model fills with steps: upward faces at many heights between lo and hi."""
    import wishes; T = shapely.STRtree(polys); out = {}
    for n, f in wishes.files():
        d = np.load(f); p = d["pos0"].astype(float); t = np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)[d["idx0"].reshape(-1, 3)]; n3 = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(n3, axis=1); k = n3[:, 2] > .9 * a; c, a = t[k].mean(1), a[k] / 2; q, j = T.query(shapely.points(c[:, 0], c[:, 1]), predicate="within")
        for i in np.unique(j):
            m = q[j == i]; m = m[(c[m, 2] > lo[i] - .3) & (c[m, 2] < hi[i] + .3)]
            if a[m].sum() > .45 * polys[i].area and len(np.unique(np.round(c[m, 2], 1))) > max(2, .5 * (hi[i] - lo[i]) / .16): out[i] = n
    return out


def outline(axis, s0, s1, half):
    """Strip along the axis between two distances."""
    a = np.asarray(axis, float); S = np.r_[0, np.cumsum(np.hypot(*np.diff(a, axis=0).T))]; t = np.r_[s0, S[(S > s0 + .02) & (S < s1 - .02)], s1]; q, _ = along(a, t); return shapely.LineString(q).buffer(half, cap_style="flat", join_style="bevel")  # a mitre would shoot far out where a stair turns back on itself


def ramp(o, s):
    """Height of the line through the nosings at distances s along the axis, level beyond the ends and on landings."""
    return np.interp(s, [f[k] for f in o["flights"] for k in ("s0", "s1")], [f[k] for f in o["flights"] for k in ("z0", "z1")])


def beside(axis, w, s, P, c, tree, far=1.5):
    """Ground beside a stair, on the left and on the right, at distances s along the axis: median of the ground returns from the edge to `far` beyond it, nan where there are none."""
    q, u = along(axis, s); n = np.c_[-u[:, 1], u[:, 0]]; out = np.full((2, len(s)), np.nan)
    for e, g in enumerate((1, -1)):
        for i, m in enumerate(q + g * n * (w / 2 + far / 2)):
            k = np.array(tree.query_ball_point(m, max(.75, far / 2)), int); k = k[c[k] == 2] if len(k) else k
            if len(k): out[e, i] = np.median(P[k, 2])
    return out


def lay(o, join=2.6):
    """Whole risers for the flights, the line through the nosings, groups of flights with short landings between them, and the outline that the stair covers."""
    F = []
    for s0, z0, s1, z1 in o["flights"]:
        d = abs(z1 - z0); n = max(1, int(round(d / .156))); run = float(np.clip((s1 - s0) / n, .285, .46)); m = (s0 + s1) / 2; h = n * run / 2; F.append(dict(s0=m - h, z0=z0, s1=m + h, z1=z1, n=n, run=run, rise=d / n))
    for a, b in zip(F[:-1], F[1:]):  # a landing is level: both ends take the mean
        if b["s0"] - a["s1"] < join: z = (a["z1"] + b["z0"]) / 2; a["z1"] = b["z0"] = z
        if b["s0"] < a["s1"] + .9: m = (a["s1"] + b["s0"]) / 2; a["s0"] -= a["s1"] - (m - .45); a["s1"] = m - .45; b["s1"] += m + .45 - b["s0"]; b["s0"] = m + .45
    for f in F: f["rise"] = abs(f["z1"] - f["z0"]) / f["n"]
    o["flights"] = F; G = []
    for f in F: G[-1].append(f) if G and f["s0"] - G[-1][-1]["s1"] < join else G.append([f])
    o["units"] = []
    for g in G:
        o["units"].append(dict(flights=g, poly=outline(o["axis"], g[0]["s0"], g[-1]["s1"], o["w"] / 2 + (CHEEK - .03 if sum(f["n"] for f in g) > 3 else -.02))))
    return o


def main():
    t0 = time.time(); P, c, tree = survey(); import cut
    G = cut.Ground(np.load(os.path.join(WORK, "heights.npz"))["raw"], pickle.load(open(os.path.join(WORK, "cuts.pkl"), "rb"))); F = pickle.load(open(os.path.join(WORK, "final.pkl"), "rb"))["patch"]; out = []
    src = [(i, t, l, w, r) for i, t, l, w, r in ways()] + [(0, dict(name=m["name"]), np.array(m["axis"], float), m["w"], m) for m in MORE]
    for i, tags, l, w, r in src:
        e = EDIT.get(i, {}) if i else r; l = np.array(e.get("axis", l), float); w = e.get("w", w); l = np.array(shapely.LineString(l).simplify(.05).coords); L = float(np.hypot(*np.diff(l, axis=0).T).sum())
        if "flights" in e: fl = [tuple(f) for f in e["flights"]]; s = z = k = np.zeros(0); prof = np.array([(f[a], f[a + 1]) for f in fl for a in (0, 2)]); z0, z1 = prof[0, 1], prof[-1, 1]; cost = 0
        else:
            q, _ = along(l, [-1.5, L + 1.5]); z0, z1 = G.height(q[:, 0], q[:, 1]); s, z, k = returns(l, w, P, c, tree); prof, fl, cost = fit(s, z, k, L, z0, z1); fl = [f for f in fl if abs(f[3] - f[1]) > .22 and -2.5 < (f[0] + f[2]) / 2 < L + 2]
        if not fl: print(i, "no step found"); continue
        o = dict(way=i, tags=tags, axis=l, w=w, L=L, prof=prof, raw=fl, flights=fl, s=s, z=z, k=k, z0=z0, z1=z1, cost=cost, guess="flights" in e); lay(o, e.get("join", 2.6)); m, _ = along(l, [fl[0][0] - 1.5, fl[-1][2] + 1.5]); near = shapely.multipoints(m).buffer(.8)
        a = {n: F[n].intersection(near).area for n in ("brick", "concrete", "stone", "asphalt") if n in F}; o["mat"] = "concrete" if tags.get("surface") == "concrete" else max(a, key=a.get) if max(a.values()) > .3 else "concrete"; t = np.array([v for f in o["flights"] for v in (f["s0"], f["s1"])]); o["side_s"] = np.unique(np.r_[t, np.arange(t.min(), t.max(), .5)]); o["side"] = beside(l, w + 2 * CHEEK, o["side_s"], P, c, tree); out.append(o)
        print(i, "x %.0f z %.0f" % (l[0][0], -l[0][1]), f"w {w:.1f}", o["mat"], " | ".join(f"{f['n']} x {100 * f['rise']:.1f}/{100 * f['run']:.0f}" for f in o["flights"]), "units", len(o["units"]), "beside", np.round(np.nanmedian(o["side"] - ramp(o, o["side_s"]), 1), 2))
    f = [shapely.union_all([u["poly"] for u in o["units"]]) for o in out]; z = np.array([[g(min, o), g(max, o)] for o in out for g in [lambda h, o: h(h(q["z0"], q["z1"]) for q in o["flights"])]]); have = drawn(f, z[:, 0], z[:, 1]); [print("drawn by the model", n, ": way", out[i]["way"], out[i]["tags"].get("name", "")) for i, n in have.items()]; out = [o for i, o in enumerate(out) if i not in have]
    pickle.dump(out, open(os.path.join(WORK, "stairs_raw.pkl"), "wb")); pickle.dump(dict(stairs=out, footprints=[u["poly"] for o in out for u in o["units"]]), open(os.path.join(WORK, "stairs.pkl"), "wb")); print(len(out), "stairs,", sum(len(o["flights"]) for o in out), "flights,", sum(f["n"] for o in out for f in o["flights"]), "steps", round(time.time() - t0, 1), "s")


if __name__ == "__main__": main()
