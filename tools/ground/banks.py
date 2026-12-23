"""No paving on steep banks.  The photo shows paving from above and the survey shows a bank under it: where both disagree by half a metre the walk would climb the bank.  Paving that lies on ground
steeper than 1 in 2.4 (beside the steps of a stair: 1 in 4) becomes what grows beside it, unless it belongs to a mapped walk, to the edge of a street, to a door or to the foot or top of a stair; every
stair gets a full pad of paving at both ends.  Heights stay as they are.

Runs after heights.py and kerbs.py and before mesh2d.py; changes final.pkl and the map of surfaces.  BANKS_FROM=final_x.pkl starts from that layout in .cache/ground."""
import gzip, json, os, pickle, time
import numpy as np, cv2, shapely
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from gcommon import *
import cut, stairs, surface
from ribbon import ribbon
LIMIT, BESIDE, RES = .42, .25, .25
PAVED = ("concrete", "brick", "stone")
mitre = dict(join_style="mitre")


def slopes(G):
    """Rise over run of the drawn ground on a raster of 25 cm, row 0 = north; the upright faces of walls do not count."""
    H = G.H; a, b, c, d = H[:-1, :-1], H[:-1, 1:], H[1:, :-1], H[1:, 1:]; up, lo = np.hypot(b - a, d - b).astype(np.float32), np.hypot(d - c, c - a).astype(np.float32); n = H.shape[0] - 1; S = np.empty((n * 4, n * 4), np.float32)
    for j in range(4):
        for i in range(4): S[j::4, i::4] = up if i >= j else lo
    if len(G.T) > 1:
        C = np.flatnonzero(G.cell >= 0); C = C[np.argsort(G.cell[C])]; q = np.repeat(np.arange(len(C)), np.diff(G.tfirst)); r, k = np.divmod(C[q], n); v = G.first[q][:, None] + G.T[:, :3]; x, y, h = G.u[v], G.v[v], G.h[v]
        x1, y1, x2, y2, h1, h2 = x[:, 1] - x[:, 0], y[:, 1] - y[:, 0], x[:, 2] - x[:, 0], y[:, 2] - y[:, 0], h[:, 1] - h[:, 0], h[:, 2] - h[:, 0]; D = x1 * y2 - x2 * y1; ok = np.abs(D) > 1e-9; D = np.where(ok, D, 1); s = np.hypot((h1 * y2 - h2 * y1) / D, (h2 * x1 - h1 * x2) / D)
        for j in range(4):
            for i in range(4): px, py = (i + .5) / 4 - x[:, 0], (j + .5) / 4 - y[:, 0]; l, m = (px * y2 - x2 * py) / D, (x1 * py - px * y1) / D; t = ok & (l >= -1e-6) & (m >= -1e-6) & (l + m <= 1 + 1e-6); S[r[t] * 4 + j, k[t] * 4 + i] = s[t]
    return np.minimum(S, 3)


def outline(m, least=.3):
    """Polygons round the parts of a raster of 25 cm, smoothed."""
    f = cv2.GaussianBlur(np.pad(m.astype(np.float32), 1), (0, 0), 1.4); big = cv2.resize(f, None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR); C, T = cv2.findContours((big > .5).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); out = []
    for c in C if T is None else [c for c, t in zip(C, T[0]) if t[3] < 0]:
        if len(c) > 7: p = c[:, 0].astype(float); q = Polygon(np.c_[X0 + ((p[:, 0] + .5) / 2 - 1) * RES, Y1 - ((p[:, 1] + .5) / 2 - 1) * RES]).buffer(0); out += parts(q, least)
    return unary_union(out).simplify(.05) if out else Polygon()


def under(t, H, M, x0, y1, res):
    """Marks the cells of M over which one of the triangles t hangs, 1.8 to 5.5 m over the ground."""
    n = M.shape[0]
    for q in range(t.shape[0]):
        a, b, c = t[q, 0], t[q, 1], t[q, 2]; D = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(D) < 1e-6: continue
        i0, i1 = max(int((min(a[0], b[0], c[0]) - x0) / res), 0), min(int((max(a[0], b[0], c[0]) - x0) / res) + 1, n); j0, j1 = max(int((y1 - max(a[1], b[1], c[1])) / res), 0), min(int((y1 - min(a[1], b[1], c[1])) / res) + 1, n)
        for j in range(j0, j1):
            y = y1 - (j + .5) * res
            for i in range(i0, i1):
                if M[j, i]: continue
                x = x0 + (i + .5) * res; u = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / D; v = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / D
                if u < 0 or v < 0 or u + v > 1: continue
                z = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]) - H[min(int(y1 - y + .5), 1440), min(int(x - x0 + .5), 1440)]
                if 1.8 < z < 5.5: M[j, i] = 1


def roofs(H, near):
    """Raster of 50 cm: a building model hangs low over the ground (passages, bridges; not the eaves of a high roof).  near: coarse raster of 8 m, the cells one asks for."""
    import glob, numba
    M = np.zeros((2880, 2880), np.uint8); fill = numba.njit(under); H = H.astype(np.float64)
    for f in glob.glob(os.path.join(ROOT, ".cache", "buildings", "*.npz")):
        if os.path.basename(f).startswith(("_", "ground-")) or ".tmp" in f: continue
        try: d = np.load(f, allow_pickle=False); p = d["pos0"].astype(np.float64); t = np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)[d["idx0"].reshape(-1, 3)]
        except Exception: continue
        lo, hi = np.floor(np.c_[t[..., 0].min(1) - X0, Y1 - t[..., 1].max(1)] / 8).astype(int), np.floor(np.c_[t[..., 0].max(1) - X0, Y1 - t[..., 1].min(1)] / 8).astype(int); k = ((hi - lo) > 2).any(1) | near[np.clip(lo[:, 1], 0, 179), np.clip(lo[:, 0], 0, 179)] | near[np.clip(hi[:, 1], 0, 179), np.clip(hi[:, 0], 0, 179)] | near[np.clip(lo[:, 1], 0, 179), np.clip(hi[:, 0], 0, 179)] | near[np.clip(hi[:, 1], 0, 179), np.clip(lo[:, 0], 0, 179)]
        if k.any(): fill(t[k], H, M, float(X0), float(Y1), .5)
    return M


def ends(o):
    """The places before the foot and behind the top of the flights of a stair: (pad of 1.2 m, wider place that keeps its paving)."""
    for u in o["units"]:
        f = u["flights"]
        for s, g in ((f[0]["s0"], -1), (f[-1]["s1"], 1)):
            p, d = stairs.along(o["axis"], np.array([s])); p, d = p[0], d[0] * g; n = np.array([-d[1], d[0]]); box = lambda w, l0, l1: Polygon([p + d * l0 + n * w, p + d * l1 + n * w, p + d * l1 - n * w, p + d * l0 - n * w]).buffer(0); yield box(o["w"] / 2 + .05, -.05, 1.2), box(o["w"] / 2 + .3, -.05, 1.6)


def main():
    t0 = time.time(); start = os.environ.get("BANKS_FROM"); f = os.path.join(WORK, "final.pkl"); F = pickle.load(open(os.path.join(WORK, start) if start else f, "rb")); P = dict(F["patch"]); road, B = F["road"], F["buildings"]; clean = lambda g: shapely.multipolygons(parts(shapely.set_precision(g, 1 / 256), 1e-3)) if not g.is_empty else g
    ST = pickle.load(open(os.path.join(WORK, "stairs.pkl"), "rb")); steps = unary_union(ST["footprints"]); W = pickle.load(open(os.path.join(WORK, "ways_smooth.pkl"), "rb")); G = cut.Ground(stage=True); S = slopes(G); print("  slopes", round(time.time() - t0, 1), "s")
    pads = [q for o in ST["stairs"] for q in ends(o)]; U = unary_union([P[m] for m in PAVED if m in P])
    # ---- what keeps its paving
    doors = [Point(q["x"], -q["z"]).buffer(1.7) for q in json.load(open(os.path.join(ROOT, "public", "assets", "buildings", "doors.json"), encoding="utf8"))]
    ways = [ribbon(r["line"], np.minimum(np.asarray(r["wid"], float), 3.0) + .1) for r in W if not r["road"] and not r["hidden"] and r["tags"].get("highway") != "steps" and len(r["line"]) > 1]; walk = unary_union([g if g.is_valid else g.buffer(0) for g in ways])
    beside = steps.buffer(1.3, **mitre).difference(unary_union([q for _, q in pads])); keep = unary_union([walk, road.buffer(1.4), *doors, *[q for _, q in pads]])
    print("  what stays", round(time.time() - t0, 1), "s", flush=True)
    # ---- steep parts of the rest
    I = lambda g, a=False: fill_poly(parts(g), RES) > 0; pav = I(U) & ~I(steps) & ~I(unary_union([B, F["floors"]])); w = pav.astype(np.float32); blur = lambda x: cv2.GaussianBlur(x, (0, 0), 1.8); mean = np.where(pav, blur(S * w) / np.maximum(blur(w), 1e-3), 0); near = I(beside)
    steep = pav & ((mean > LIMIT) | (near & (mean > BESIDE))); print("  steep paving", round(steep.sum() * RES ** 2), "m2 of", round(pav.sum() * RES ** 2), "beside stairs", round((steep & near).sum() * RES ** 2)); firm = U.difference(unary_union([steps, B, F["floors"]]))
    R = outline(cv2.morphologyEx(steep.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))).buffer(.3).intersection(U).difference(keep); R = R.buffer(-.3).buffer(.3)
    # what would stay as a rag of paving between the bank and the lawn goes too; what would be a strip of lawn under 40 cm stays paved
    print("  kept, steep outlines", round(time.time() - t0, 1), "s", flush=True); rest = firm.intersection(R.buffer(4)).difference(R); rag = rest.difference(rest.buffer(-.45).buffer(.47)).intersection(R.buffer(1.2)).difference(keep); R = unary_union([R, rag]).buffer(.05).buffer(-.05); R = R.buffer(-.28).buffer(.28).difference(keep)
    R = [g.buffer(.2).buffer(-.4).buffer(.2).simplify(.04) for g in parts(R, .8)]; R = [g for q in R for g in parts(q.buffer(.02), .8)]
    # ---- lawn or bed: what lies round it
    soft = fill_poly(parts(P["bed"]), RES) > 0 if "bed" in P else np.zeros_like(pav); free = ~(pav | I(road) | I(B) | I(steps) | I(F["floors"])); at = lambda x, y: (np.clip(((Y1 - y) / RES).astype(int), 0, 5759), np.clip(((x - X0) / RES).astype(int), 0, 5759)); bank, done = {None: [], "bed": []}, []
    hold, isle = free | I(B) | I(steps), []; near8 = np.zeros((180, 180), np.uint8)
    for g in R: x0, y0, x1, y1 = g.bounds; near8[max(int((Y1 - y1) / 8) - 1, 0):int((Y1 - y0) / 8) + 2, max(int((x0 - X0) / 8) - 1, 0):int((x1 - X0) / 8) + 2] = 1
    roof = np.kron(roofs(G.H, near8 > 0), np.ones((2, 2), np.uint8)); print("  roofs", round(time.time() - t0, 1), "s", flush=True)
    for g in R:
        c = shapely.get_coordinates(shapely.segmentize(g.buffer(.35).exterior, .25)); i = at(c[:, 0], c[:, 1]); k = free[i]
        if hold[i].mean() < .08 or roof[I_at(g, at)].mean() > .5: isle.append(g); continue  # an island in the paving or a passage under a building: nothing grows there
        bank["bed" if k.sum() > 4 and soft[i][k].mean() > .6 else None].append(g)
    print("  islands and passages left as they are", len(isle), round(sum(g.area for g in isle)), "m2", [(round(g.centroid.x, 1), round(-g.centroid.y, 1), round(g.area, 1)) for g in sorted(isle, key=lambda g: -g.area)[:12]])
    for m, L in bank.items():
        if not L: continue
        g = unary_union(L)
        for k in P: P[k] = clean(P[k].difference(g)) if k != m else P[k]
        if m: P[m] = clean(P[m].union(g))
        done.append((m, g)); print(f"  {m or 'lawn':5s}{g.area:7.0f} m2 in {len(L)} places")
    # ---- full pads at the stairs
    n = 0; U = unary_union([P[m] for m in PAVED if m in P]); add = {m: [] for m in PAVED}
    hard = shapely.STRtree([q for g in (U, road, B, F["floors"], steps.buffer(-.01)) for q in parts(shapely.intersection(g, unary_union([q for _, q in pads]).buffer(1)))])
    for g, _ in pads:
        miss = g.difference(unary_union(hard.geometries[hard.query(g)])).buffer(-.04).buffer(.05)
        if miss.area < .12: continue
        i = I_at(g, at); s = float(np.mean(S[i])) if len(i[0]) else 9
        if s > .3: continue
        a = {m: P[m].intersection(g.buffer(.8)).area for m in PAVED if m in P}; m = max(a, key=a.get) if max(a.values()) > 0 else "concrete"; add[m] += parts(miss, .05); n += 1
    for m, L in add.items():
        if not L: continue
        g = unary_union(L)
        for k in P: P[k] = clean(P[k].difference(g)) if k != m else P[k]
        P[m] = clean(P[m].union(g)).buffer(0); done.append((m, g)); print(f"  {m} at the ends of stairs {g.area:.1f} m2")
    F["patch"] = {k: clean(g) for k, g in P.items()}; F["banks"] = [(m, g) for m, g in done]; pickle.dump(F, open(f + ".tmp", "wb")); os.replace(f + ".tmp", f)
    # ---- the map of surfaces
    Z = np.frombuffer(gzip.decompress(open(fresh("world/surface.bin.gz"), "rb").read()), np.uint8)[-2880 * 2880:].reshape(2880, 2880).copy(); C = surface.CODE; name = dict(concrete="concrete walk", brick="brick paving", stone="stone paving", bed="planted bed, mulch"); green = [C[k] for k in ("lawn", "woodland floor, leaf litter", "private garden", "golf turf", "sports grass", "rough meadow")]
    for m, g in done:
        for q in parts(g):
            k = fill_poly([q], .5) > 0
            if m: Z[k] = C[name[m]]; continue
            r = fill_poly([q.buffer(1.5)], .5) > 0; a = Z[r & ~k]; a = a[np.isin(a, green)]; Z[k] = np.bincount(a).argmax() if len(a) else C["lawn"]
    surface.write(Z); print("  stairs with a new pad", n, "; road", round(F["road"].area), {k: round(g.area) for k, g in F["patch"].items()}, round(time.time() - t0, 1), "s")


def I_at(g, at):
    x0, y0, x1, y1 = g.bounds; x, y = np.meshgrid(np.arange(x0 + .1, x1, .2), np.arange(y0 + .1, y1, .2)); k = shapely.contains_xy(g, x.ravel(), y.ravel()); return at(x.ravel()[k], y.ravel()[k])


if __name__ == "__main__": main()
