"""Measure a building from several photographs at once: cameras and unknown points are solved together, tied to points known from the lidar.

    python tools/buildings/bundle.py SLUG [filter]   reads tools/buildings/poses/SLUG.points.json, prints the solved numbers, stores the cameras for photo.py
                                                     filter: only list points whose name contains this text ("-" = none)

SLUG.points.json (local frame of the building, metres; pixels of the original picture):
{
 "sigma":  0.08,                                         how far numbers taken from the lidar may be off, in metres (default 0.08; 0 = exact)
 "vars":   {"yw": -0.4, "xw": 1.4},                      shared unknowns with a first guess, for example the depth of a wall or a height that repeats
 "points": {"eave L":  [0, -1.91, 12.72],                known from the lidar
            "corner L": ["xw", "yw", null],              a name = that shared unknown, null = an unknown of its own
            "corner R": ["55.3-xw", "yw", null],         simple sums and products are fine: symmetry, equal spacing ("x1+3*dx")
            "line 1":   [null, -1.91, "12.72~0.15"]},    a point somewhere on a line: one coordinate free, and a height that is only known to 0.15 m
 "photos": {"Asa_Griggs": {"mode": "level", "obs": {"eave L": [102, 406], "corner L": [154.5, 797]}}}
}
mode: "" normal photograph, "level" verticals are parallel (perspective corrected), "shift" cropped, "stretch" may follow level or shift ("level stretch"),
"eye": [10.6, 0.15] beside "mode" says how high the camera stood (ground + 1.6 m) and how sure that is: worth a lot when a wall is seen straight on.
"lens" also finds the barrel distortion of a compact camera or an old wide-angle lens (needs points near the edges of the picture).
A photograph needs at least 4, better 6 or more points; at least 3 of them known or seen in other photographs too. Aim for pictures from different
sides: depth comes from the difference between them. Repeats and symmetry are worth more than extra points."""
from __future__ import annotations
import json, os, re, sys
import numpy as np
import cv2
from scipy.optimize import least_squares
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from camera import Camera
from photo import POSES, find, frame, rel, solve, store, to_campus

SC = np.array([1, 1, 1, .5, .5, .5, 2, .02, .02, .02, .05])  # typical size of the camera parameters x y h head pitch roll fov cx cy stretch k1


class Points:
    """All points of the file as functions of one vector of unknowns."""

    def __init__(self, d):
        self.sig = float(d.get("sigma", .08)); self.V = {k: float(v) for k, v in d.get("vars", {}).items()}; self.drift = {}; self.own = {}; self.names = list(d["points"]); src = []
        for n, p in d["points"].items():
            for k, v in zip("xyz", p):
                key = re.sub(r"\W", "_", n) + "_" + k
                if v is None: self.V["p_" + key] = np.nan; self.own["p_" + key] = k; src.append("p_" + key)
                elif isinstance(v, str) and "~" in v: a, e = map(float, v.split("~")); self.V["d_" + key] = 0.0; self.drift["d_" + key] = e; src.append(f"{a}+d_{key}")
                elif isinstance(v, str):
                    if not re.fullmatch(r"[\w\s.+\-*/()]+", v): raise ValueError(f"cannot read '{v}' of point '{n}'")
                    src.append(v)
                elif self.sig > 0: self.V["d_" + key] = 0.0; self.drift["d_" + key] = self.sig; src.append(f"{float(v)}+d_{key}")
                else: src.append(repr(float(v)))
        self.uses = {n: set().union(*[set(re.findall(r"[A-Za-z_]\w*", s)) for s in src[3 * i:3 * i + 3]]) for i, n in enumerate(self.names)}; self.given = {n: not any((isinstance(v, str) and "~" not in v) or v is None for v in p) for n, p in d["points"].items()}
        bad = set().union(*self.uses.values()) - set(self.V)
        if bad: sys.exit(f"not in vars: {sorted(bad)}")
        self.code = compile("(" + ",".join(src) + ",)", "points", "eval"); self.row = {n: i for i, n in enumerate(self.names)}

    def at(self, V): return np.array(eval(self.code, {"__builtins__": {}}, V)).reshape(-1, 3)


def run(slug, show=None, quiet=False):
    d = json.load(open(os.path.join(POSES, f"{slug}.points.json"), encoding="utf8")); fr = frame(slug); S = Points(d); V = S.V; ph = []; a = np.radians(fr[1]); loc = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
    for name, o in d["photos"].items():
        if o.get("off"): continue
        f = find(name); h, w = cv2.imread(f).shape[:2]; m = o.get("mode", ""); miss = [k for k in o["obs"] if k not in S.row]
        if miss: print("  not in points:", miss)
        k = [k for k in o["obs"] if k in S.row]; ph.append(dict(f=f, w=w, h=h, m=m, keys=k, ix=np.array([S.row[q] for q in k]), q=np.array([o["obs"][q] for q in k], float), fov=o.get("fov"), eye=o.get("eye"), cam=None))
    # first cameras from what is known, then points from the cameras, until everything has a start value
    for _ in range(6):
        X = S.at(V)
        for p in ph:
            ok = np.isfinite(X[p["ix"]]).all(1)
            if p["cam"] is None and ok.sum() >= 4: p["cam"], _e = solve(to_campus(fr, X[p["ix"]][ok]), p["q"][ok], p["w"], p["h"], p["fov"], "shift" in p["m"], "level" in p["m"], False)
        for n in S.names:
            un = [k for k in S.uses[n] if np.isnan(V[k])]; see = [(p["cam"], p["q"][p["keys"].index(n)]) for p in ph if p["cam"] is not None and n in p["keys"]]
            if not un or 2 * len(see) < len(un): continue
            best = None; r = S.row[n]
            for z0 in (2.0, 8.0):
                x0 = [{"x": 25.0, "y": 0.0, "z": z0}[S.own[k]] for k in un]; f = lambda x: np.concatenate([(np.nan_to_num(c.project(to_campus(fr, S.at({**V, **dict(zip(un, x))})[r:r + 1]))[0][0], nan=1e4) - q) / c.w * 1000 for c, q in see] + [(x - x0) * 1e-3]); s = least_squares(f, x0, loss="soft_l1")
                if best is None or s.cost < best.cost: best = s
            V.update(zip(un, best.x))
    for p in ph:
        if p["cam"] is None: print("  no start for", os.path.basename(p["f"]), "- it needs more known points")
    ph = [p for p in ph if p["cam"] is not None]; seen = {k for p in ph for k in p["keys"]}; used = set().union(*[S.uses[n] for n in seen]); names = [k for k in V if k in used and np.isfinite(V[k])]; drift = [k for k in S.drift if k in names]; n0 = len(names); dix = [names.index(k) for k in drift]; dsg = np.array([S.drift[k] for k in drift]); at0 = n0
    for p in ph:
        c = p["cam"]; m = p["m"]; p["v"] = np.array([c.x, c.y, c.h, c.head, c.pitch, c.roll, c.fov, c.cx, c.cy, c.asp, 0.0]); p["on"] = np.flatnonzero([1, 1, 1, 1, "level" not in m, "level" not in m, not p["fov"], "shift" in m or "level" in m, "shift" in m or "level" in m, "stretch" in m, "lens" in m]); p["at"] = at0; at0 += len(p["on"])
    full = lambda x: {**V, **dict(zip(names, x[:n0].tolist()))}
    def cam(p, x): q = p["v"].copy(); q[p["on"]] += x[p["at"]:p["at"] + len(p["on"])] * SC[p["on"]]; return Camera(*q[:7], p["w"], p["h"], *q[7:])
    prior = lambda p, c: np.array([c.cx * 40, c.cy * (4 if "level" in p["m"] else 40), c.roll * .3, (c.asp - 1) * 20, c.k1 * 10, (c.h - p["eye"][0]) / p["eye"][1] if p["eye"] else 0.0])
    def one(p, c, X): ok = np.isfinite(X[p["ix"]]).all(1); e = np.zeros((len(ok), 2)); e[ok] = np.nan_to_num(c.project(to_campus(fr, X[p["ix"]][ok]))[0], nan=1e4) - p["q"][ok]; return e / (p["w"] / 1500)
    def res(x): X = S.at(full(x)); return np.concatenate([np.r_[one(p, c, X).ravel(), prior(p, c)] for p in ph for c in [cam(p, x)]] + ([x[dix] / dsg] if drift else []))
    def jac(x):
        X = S.at(full(x)); J = np.zeros((sum(2 * len(p["ix"]) + 6 for p in ph) + len(drift), len(x))); h = 1e-4; D = []
        for i in range(n0): x2 = x.copy(); x2[i] += h; D.append((S.at(full(x2)) - X) / h)
        D = np.nan_to_num(np.array(D)); r = 0  # unknowns x points x 3
        for p in ph:
            c = cam(p, x); m = 2 * len(p["ix"]); e = one(p, c, X).ravel()
            G = np.stack([(one(p, c, X + np.eye(3)[k] * 1e-3).ravel() - e) / 1e-3 for k in range(3)], 1).reshape(-1, 2, 3); J[r:r + m, :n0] = np.einsum("qak,iqk->qai", G, D[:, p["ix"]]).reshape(m, n0)
            for j in range(len(p["on"])): x2 = x.copy(); x2[p["at"] + j] += 1e-5; c2 = cam(p, x2); J[r:r + m, p["at"] + j] = (one(p, c2, X).ravel() - e) / 1e-5; J[r + m:r + m + 6, p["at"] + j] = (prior(p, c2) - prior(p, c)) / 1e-5
            r += m + 6
        for k, i in enumerate(dix): J[r + k, i] = 1 / dsg[k]
        return J
    x = np.r_[[V[k] for k in names], np.zeros(at0 - n0)]; s = None
    for turn in range(6):  # after each round every camera may start afresh from the improved points, with any focal length: this escapes false minima
        t = least_squares(res, x, jac, loss="soft_l1", f_scale=2.0, x_scale="jac", max_nfev=80, ftol=1e-6, xtol=1e-6)
        if s is not None and t.cost > s.cost * .995: s = t if t.cost < s.cost else s; break
        s = t; X = S.at(full(s.x)); x = s.x.copy()
        for p in ph:
            if "lens" in p["m"]: continue
            ok = np.isfinite(X[p["ix"]]).all(1); c, _e = solve(to_campus(fr, X[p["ix"]][ok]), p["q"][ok], p["w"], p["h"], p["fov"], "shift" in p["m"], "level" in p["m"], "stretch" in p["m"]); old = one(p, cam(p, s.x), X); new = one(p, c, X)
            if np.log1p((new ** 2).sum(1) / 4).sum() < .97 * np.log1p((old ** 2).sum(1) / 4).sum(): p["v"] = np.array([c.x, c.y, c.h, c.head, c.pitch, c.roll, c.fov, c.cx, c.cy, c.asp, 0.0]); x[p["at"]:p["at"] + len(p["on"])] = 0
    X = full(s.x); P = S.at(X)
    try: sd = dict(zip(names, np.sqrt(np.diag(np.linalg.inv(s.jac.T @ s.jac + 1e-9 * np.eye(len(s.x))) * max(1.0, 2 * s.cost / max(len(s.fun) - len(s.x), 1))))))
    except np.linalg.LinAlgError: sd = {}
    st = store(slug)
    for p in ph:
        c = cam(p, s.x); e = one(p, c, P) * p["w"] / 1500; n = np.linalg.norm(e, axis=1); rms = float(np.sqrt(np.mean(n ** 2))); st["photos"][rel(p["f"])] = {**c.dict(), "w": p["w"], "hpx": p["h"], "rms": round(rms, 2)}; o = loc @ (np.array([c.x, c.y]) - fr[0])
        if quiet: continue
        print(f"{os.path.basename(p['f'])[:44]:44s} rms {rms:5.1f} px of {p['w']}  camera {o[0]:7.2f} {o[1]:7.2f} h {c.h:5.2f} head {c.head % 360:6.1f} pitch {c.pitch:5.1f} roll {c.roll:5.1f} fov {c.fov:5.1f} shift {c.cx:+.3f} {c.cy:+.3f} stretch {c.asp:.3f}" + (f" lens {c.k1:+.3f}" if c.k1 else ""))
        for k, v, l in zip(p["keys"], e, n):
            if l > max(3 * np.median(n), 3.0 * p["w"] / 1500): print(f"      {k:22s} {v[0]:+7.1f} {v[1]:+7.1f}  <- check")
    store(slug, st)
    if not quiet:
        print("shared:", "  ".join(f"{k}={X[k]:.3f}±{sd.get(k, 0):.2f}" for k in names if k[:2] not in ("p_", "d_"))); print("moved: ", "  ".join(f"{k[2:]} {X[k]:+.3f}" for k in drift if abs(X[k]) > S.drift[k] * .7) or "nothing")
        for n in S.names:
            if n in seen and not S.given[n] and np.isfinite(P[S.row[n]]).all() and (show is None or show in n): print(f"  {n:22s}", " ".join(f"{v:8.3f}" for v in P[S.row[n]]))
    return X, {n: P[S.row[n]] for n in S.names}


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
