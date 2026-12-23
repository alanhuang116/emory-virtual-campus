"""Soil below joints.  Between a slab, a step, the foot of a wall and the ground beside it, gaps of a few millimetres up to a hand's breadth remain; through them one would look at nothing.  At every place of under.json
(found by tools/gaps.mjs, campus metres: x east, z south) a small sheet of soil goes into the model of the ground that lies next to it.  It follows the ground, always DEEP below its lowest point within REACH, so it shows through a gap only.

  .cache/tools/venv/Scripts/python.exe -I -X utf8 tools/ground/under.py            after publish.py, before the packer; a second run changes nothing
  ... --from GAPS.json                                                             takes the places of a new list of tools/gaps.mjs in addition"""
import glob, json, os, sys
import numpy as np
from scipy.ndimage import minimum_filter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from gcommon import *
import cut
OUT = os.path.join(ROOT, ".cache", "buildings"); LIST = os.path.join(HERE, "under.json"); HALF, STEP, REACH, DEEP = 1.75, .25, .4, .25
MAT = next(m["id"] for m in json.load(open(os.path.join(ROOT, "tools", "buildings", "materials.json"), encoding="utf8")) if m["name"] == "mulch_pine")


def sheet(G, x, z):
    """Corners, normals and faces of the sheet round a place, in scene metres (x east, y up, z south)."""
    n = int(round(2 * HALF / STEP)); f = STEP / 2; m = int(round(REACH / f)); a = np.arange(-m, 2 * n + m + 1) * f - HALF; X, Z = np.meshgrid(x + a, z + a); H = G.height(X.ravel(), -Z.ravel()).reshape(X.shape); H = minimum_filter(H, 2 * m + 1, mode="nearest") - DEEP
    dx, dz = np.gradient(H, f, axis=1), np.gradient(H, f, axis=0); k = slice(m, -m, 2); P = np.stack([X[k, k], H[k, k], Z[k, k]], -1).reshape(-1, 3); N = np.stack([-dx[k, k], np.ones((n + 1, n + 1)), -dz[k, k]], -1).reshape(-1, 3); N /= np.linalg.norm(N, axis=1, keepdims=True)
    i = (np.arange(n)[:, None] * (n + 1) + np.arange(n)).ravel(); return P, N, np.concatenate([np.c_[i, i + n + 1, i + 1], np.c_[i + 1, i + n + 1, i + n + 2]])


def main():
    L = json.load(open(LIST, encoding="utf8")) if os.path.exists(LIST) else dict(note="places with a gap between structures and ground: x east, z south, height of the gap; tools/ground/under.py lays soil below them", places=[]); G = cut.Ground()
    if "--from" in sys.argv:
        for g in json.load(open(sys.argv[sys.argv.index("--from") + 1], encoding="utf8")):
            x, y, z = g["at"]; h = float(G.height([x], [-z])[0]); near = any(np.hypot(x - p[0], z - p[1]) < 1.0 for p in L["places"]); print(f"{x:8.1f} {z:8.1f}  gap at {y:6.2f}, ground {h:6.2f}", "is in the list" if near else "" if abs(h - y) < 1.5 else "NOT TAKEN: too far from the ground")
            if not near and abs(h - y) < 1.5: L["places"].append([round(x, 1), round(z, 1), round(y, 1)])
        L["places"].sort(); open(LIST, "w", encoding="utf8", newline="\n").write('{"note": ' + json.dumps(L["note"]) + ',\n"places": [\n' + ",\n".join(json.dumps(p) for p in L["places"]) + "\n]}\n")
    files = sorted(glob.glob(os.path.join(OUT, "ground-*.npz"))); meta = {}
    for f in files:
        with np.load(f) as q: meta[f] = json.loads(str(q["meta"]))
    J = {}
    for x, z, _ in L["places"]:
        d = lambda f: (lambda b: np.hypot(max(b[0] - x, 0, x - b[3]), max(b[2] - z, 0, z - b[5])))(meta[f]["bbox"]); f = min(files, key=d)
        if d(f) > 60: print("no model of the ground near", x, z); continue
        J.setdefault(f, []).append((x, z))
    laid = 0
    for f, P in sorted(J.items()):
        M = meta[f]
        if M.get("under"): continue
        with np.load(f) as q: A = {k: q[k] for k in q.files}
        third = int(A["em0"][0, 2]); new = [sheet(G, x, z) for x, z in P]; k = len(A["pos0"]); idx = []
        for p, _, i in new: idx.append(i + k); k += len(p)
        p = np.concatenate([q[0] for q in new]); c = np.concatenate([np.repeat([[x, z]], len(q[0]), 0) for (x, z), q in zip(P, new)]); em = np.repeat(np.array([[MAT, 120, third, 70]], np.uint8), len(p), 0)
        A["pos0"] = np.concatenate([A["pos0"], p.astype(np.float32)]); A["nrm0"] = np.concatenate([A["nrm0"], np.concatenate([q[1] for q in new]).astype(np.float32)]); A["uv0"] = np.concatenate([A["uv0"], (p[:, [0, 2]] - np.rint(c)).astype(np.float32)]); A["em0"] = np.concatenate([A["em0"], em]); A["idx0"] = np.concatenate([A["idx0"], np.concatenate(idx).astype(np.uint32)])
        b = M["bbox"]; M["bbox"] = [round(float(v), 2) for v in np.r_[np.minimum(b[:3], p.min(0)), np.maximum(b[3:], p.max(0))]]; M["tris"][0], M["verts"][0], M["under"] = len(A["idx0"]), len(A["pos0"]), len(P); A["meta"] = np.array(json.dumps(M, ensure_ascii=False)); tmp = f"{f}.{os.getpid()}.tmp.npz"; np.savez_compressed(tmp, **A); os.replace(tmp, f); laid += len(P)
    print(len(L["places"]), "places,", laid, "sheets laid,", sum(1 for f in J if meta[f].get("under")), "models of the ground with soil below joints")


if __name__ == "__main__": main()
