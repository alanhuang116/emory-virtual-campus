"""Does everything in data/geo/props.json stand where a thing can stand?      python tools/props/check.py [other.json]
Lists what stands in the way of people, on a step, on the coping of a wall, in a wall of a building model or in another thing.  Same measures as place.py, but nothing is moved."""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, shapely
from campus import ROOT, Campus
from pack_places import Floors
from room import LINE, Room, flat


def main(f):
    S = Campus(); R = Room(S); F = Floors(S); P = [o for o in json.load(open(f, encoding="utf8")) if o["type"] != "stall"]; out = collections.defaultdict(list); name = lambda o: f"{o['type']} ({o['x']}, {o['y']}) {o['source']}"; rack = lambda o: o["type"].startswith("bike") or o["type"] in ("hoop", "boa")
    L = [(o, g) for o in P if not flat(o["type"]) and o["type"] != "banner" and not (o.get("up", 0) > .2 and not o["type"].startswith("lamp")) and (g := R.shape(o)) is not None]; T = shapely.STRtree([g for _, g in L])
    for i, (o, g) in enumerate(L):
        n = R.need(o, g)
        if n and R.foot.gap(g, n)[0] < n - .05: out["in the way"].append(f"{name(o)}: {R.foot.gap(g, n)[0]:.2f} m")
        elif n and R.lane.gap(g, .45)[0] < .4: out["in a service road"].append(name(o))
        if "z" in o and o["type"] not in LINE:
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
    print(len(P), "things,", len(L), "with a body")
    for k, v in out.items(): print(f"{k}: {len(v)}"); [print("   ", x) for x in v[:60]]
    return out


if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "geo", "props.json"))
