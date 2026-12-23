"""Which way the streets run, for the tracks of the wheels: centre lines with their lanes, read by bake.ts (class Streets), which gives the asphalt coordinates along and across the street.
  in:  ways_smooth.pkl (fit_ways.py);  out: stage/flat/streets.json: [{p: [[x, y] ...], w: width, n: lanes, k: how much traffic keeps to its lanes 0 ... 255, r: rank}], the most important street first
Kept up roads (k near 255) have few cracks in the shader, small service roads and aisles between parked cars many."""
import json, os, pickle, sys
from gcommon import *
KEEP = dict(secondary=(255, 6), secondary_link=(240, 5), tertiary=(245, 5), tertiary_link=(235, 4), residential=(200, 3), unclassified=(190, 3), living_street=(175, 3), service=(135, 2))


def main():
    W = pickle.load(open(os.path.join(WORK, "ways_smooth.pkl"), "rb")); out = []
    for r in W:
        t = r["tags"]; q = KEEP.get(t.get("highway"))
        if q is None or not r["road"] or r["hidden"] or len(r["line"]) < 2: continue
        k, rank = q; w = float(r["width"]); one = t.get("oneway") in ("yes", "-1")
        if t.get("service") in ("parking_aisle", "driveway"): k, rank = (85, 0) if t["service"] == "parking_aisle" else (100, 1)
        n = int(t["lanes"]) if t.get("lanes", "").isdigit() else max(1, round(w / 3.4)); n = min(max(n, int(np.ceil(w / 4.6))), max(1, int(w // 2.6)))
        if not one and n == 1 and w > 4.6: n = 2
        out.append(dict(p=[[round(float(x), 2), round(float(y), 2)] for x, y in r["line"][:, :2]], w=round(w, 2), n=n, k=k, r=rank))
    out.sort(key=lambda q: (-q["r"], -len(q["p"]))); f = os.path.join(WORK, "stage", "flat", "streets.json"); json.dump(out, open(f, "w")); print("streets with lanes", len(out), "of", sum(bool(r["road"]) for r in W), round(os.path.getsize(f) / 1000), "kB")
    return out


if __name__ == "__main__": main()
