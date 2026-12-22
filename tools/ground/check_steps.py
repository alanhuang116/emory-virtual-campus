"""Where the drawn ground does not make sense: folds steeper than a bank can be, and places far from the survey.
   python tools/ground/check_steps.py [--all] [--stage]     → table; .cache/work/steps.json (for pictures).  --stage: the build that waits in .cache/ground/stage instead of the live one
A bank of soil is at most about 45 degrees. Anything steeper must be a wall, a stair or the edge of a bridge, that is geometry of its own and not a fold of the ground.

Explained and not listed: steps along the walls of walls.py and round pits and courts (the mesh is cut there, cut.py: both sides have their own height), surfaces that the lidar returns prove
although the survey grid runs below them (flats.py: decks, forecourts, drives), and levels given by hand (edits.py, *_terrain.json)."""
import gzip, json, os, pickle, sys
import numpy as np
from scipy import ndimage as ndi
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."); sys.path[:0] = [os.path.join(ROOT, "tools", "geo"), os.path.dirname(os.path.abspath(__file__))]; WORK = os.path.join(ROOT, ".cache", "ground")


def main():
    import shapely, cut
    from scipy.spatial import cKDTree
    stage = "--stage" in sys.argv; G = cut.Ground(stage=stage); H = G.H; D = np.load(os.path.join(ROOT, ".cache/geo/dem_half.npz")); z = D["z"][:2882, :2882] - 280; S = np.pad(z, ((0, 4), (0, 4)), mode="edge")[:2882:2, :2882:2][:1441, :1441]
    E, V = G.edges(); dy, dx = np.pad(np.where(V[:-1], 0, np.abs(np.diff(H, axis=0))), ((0, 1), (0, 0))), np.pad(np.where(E[:, :-1], 0, np.abs(np.diff(H, axis=1))), ((0, 0), (0, 1))); step = lambda a: np.maximum.reduce([np.pad(np.abs(np.diff(a, axis=0)), ((0, 1), (0, 0))), np.pad(np.abs(np.diff(a, axis=1)), ((0, 0), (0, 1)))])
    sh, ss = np.maximum(dx, dy), ndi.maximum_filter(step(S), 5); fold = (sh > 1.1) & (ss < .75 * sh); off = np.abs(H - S) > 1.2; n = lambda m: int(m.sum()); raw = off.copy()
    # ---- what is explained
    f = os.path.join(WORK, "base.npz"); known = np.zeros((1441, 1441), bool); c, r = np.meshgrid(np.arange(1441), np.arange(1441)); P = np.c_[c.ravel() - 620., 960. - r.ravel()]
    if os.path.exists(f): B = np.load(f); T = B["S"][::2, ::2]; known |= (np.abs(H - T) < 1.2)  # as high as the returns say
    if len(G.steps): known |= (cKDTree((G.steps[:, :2] + G.steps[:, 2:]) / 2).query(P, distance_upper_bound=1.6)[0] < 1.6).reshape(1441, 1441)  # beside a step the survey blurs
    f = os.path.join(WORK, "cuts.pkl")
    if os.path.exists(f):
        import edits, wishes
        w = wishes.terrain(); g = [q for q in pickle.load(open(f, "rb"))[0].rings] + [q for q, _ in edits.LEVELS] + [shapely.convex_hull(shapely.multipoints(np.array(q["points"], float)[:, :2])) for q in edits.SET + w["set"]] + [shapely.Polygon(q["poly"]).buffer(0) for q in w["level"] if "poly" in q] + [wishes.decks(w)]; g = shapely.union_all(g).buffer(1.5); known |= shapely.contains_xy(g, P[:, 0], P[:, 1]).reshape(1441, 1441)
    off &= ~known
    F = json.load(open(os.path.join(ROOT, "data/geo/buildings.json"), encoding="utf8")); import rasterio.features as rf; from rasterio.transform import from_origin; from shapely.geometry import Polygon
    fp = rf.geometry_mask([Polygon(b["footprint"]).buffer(.7) for b in F if b["core"]], (1441, 1441), from_origin(-620.5, 960.5, 1, 1), invert=True); bad = (fold | off) & ~fp; print(f"far from the survey {n(raw & ~fp)} m2, of it explained {n(raw & ~off & ~fp)}; steps in the mesh {len(G.steps)} pieces, {np.hypot(*(G.steps[:, 2:] - G.steps[:, :2]).T).sum() if len(G.steps) else 0:.0f} m")
    lab, n = ndi.label(ndi.binary_dilation(bad, iterations=3)); out = []
    import osm; ways = osm.load(); W = named(ways)
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        m = (lab[sl] == i) & bad[sl]; area = int(m.sum())
        if area < 4: continue
        d = (H - S)[sl] * m; r, c = np.unravel_index(np.argmax(np.abs(d) + sh[sl] * m), m.shape); x, zz = c + sl[1].start - 620, r + sl[0].start - 960
        out.append(dict(x=int(x), z=int(zz), m2=area, off=round(float(d[r, c]), 1), step=round(float((sh[sl] * m).max()), 1), near=nearest(W, x, -zz)))
    out.sort(key=lambda o: -(abs(o["off"]) + o["step"]) * o["m2"] ** .5); os.makedirs(os.path.join(ROOT, ".cache/work"), exist_ok=True); json.dump(out, open(os.path.join(ROOT, ".cache/work/steps.json"), "w"), indent=0)
    print(len(out), "places,", int(sum(o["m2"] for o in out)), "m2. off = drawn ground minus survey, step = height over one metre")
    for o in out[: None if "--all" in sys.argv else 40]: print(f"  x {o['x']:5d}  z {o['z']:5d}  {o['m2']:4d} m2  off {o['off']:5.1f}  step {o['step']:4.1f}   {o['near']}")


def named(d):
    """Roads, paths, railways and bridges as (label, points)."""
    out = []
    for k, (nodes, t) in d["ways"].items():
        if not any(q in t for q in ("highway", "railway", "bridge", "tunnel", "man_made")): continue
        i = [d["ids"][n] for n in nodes if n in d["ids"]]; keep = {q: t[q] for q in ("highway", "railway", "bridge", "tunnel", "layer", "covered", "name", "man_made", "service", "footway", "indoor") if q in t}
        if len(i) > 1: out.append((f"way/{k} " + " ".join(f"{a}={b}" for a, b in keep.items()), np.asarray(d["xy"][i], float)))
    return out


def nearest(W, x, y):
    best = (1e9, "")
    for lab, p in W:
        if len(p) < 2 or p[:, 0].min() > x + 12 or p[:, 0].max() < x - 12 or p[:, 1].min() > y + 12 or p[:, 1].max() < y - 12: continue
        a, b = p[:-1], p[1:]; d = b - a; t = np.clip(((np.array([x, y]) - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1); q = np.hypot(*(a + d * t[:, None] - [x, y]).T).min() - (6 if "bridge" in lab or "tunnel" in lab or "layer" in lab else 0)
        if q < best[0]: best = (q, lab)
    return best[1]


if __name__ == "__main__": main()
