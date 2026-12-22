"""Download USGS 3DEP lidar (GA_Statewide_B3_2018, public domain) from the AWS open-data
EPT copy for a box in the campus frame, and store it as .npz in campus metres."""
import argparse, io, json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, laspy
from pyproj import Transformer
from common import LOCAL
ROOT = "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/GA_Statewide_B3_2018/"
ap = argparse.ArgumentParser(); ap.add_argument("--box", nargs=4, type=float, required=True); ap.add_argument("--maxdepth", type=int, default=99)
ap.add_argument("--out", required=True); ap.add_argument("--count-only", action="store_true"); ap.add_argument("--threads", type=int, default=48); a = ap.parse_args()
def get(u, n=5):
    for i in range(n):
        try: return urllib.request.urlopen(ROOT + u, timeout=60).read()
        except Exception:
            if i == n - 1: raise
            time.sleep(0.5 * 2 ** i)
ept = json.loads(get("ept.json")); bx = ept["bounds"]; side = bx[3] - bx[0]
f = Transformer.from_crs(LOCAL, "EPSG:3857", always_xy=True); g = Transformer.from_crs("EPSG:3857", LOCAL, always_xy=True)
X0, Y0, X1, Y1 = a.box
cx, cy = f.transform([X0, X1, X0, X1], [Y0, Y0, Y1, Y1]); q = (min(cx), min(cy), max(cx), max(cy))
def hit(k):
    d, x, y, z = map(int, k.split("-")); s = side / 2 ** d; x0 = bx[0] + x * s; y0 = bx[1] + y * s
    return x0 < q[2] and x0 + s > q[0] and y0 < q[3] and y0 + s > q[1]
nodes = {}; todo = ["0-0-0-0"]
with ThreadPoolExecutor(a.threads) as ex:
    while todo:
        nxt = []
        for h in ex.map(lambda k: json.loads(get(f"ept-hierarchy/{k}.json")), todo):
            for k, c in h.items():
                if not hit(k) or int(k.split("-")[0]) > a.maxdepth: continue
                if c == -1: nxt.append(k)
                elif c > 0: nodes[k] = c
        todo = nxt
    dep = {}
    for k, c in nodes.items(): d = int(k.split("-")[0]); dep.setdefault(d, [0, 0]); dep[d][0] += 1; dep[d][1] += c
    print("nodes", len(nodes), "points (whole nodes)", sum(nodes.values()), "by depth", dep, flush=True)
    if a.count_only: sys.exit()
    def load(k):
        las = laspy.read(io.BytesIO(get(f"ept-data/{k}.laz")))
        x, y = g.transform(np.asarray(las.x), np.asarray(las.y)); m = (x >= X0) & (x < X1) & (y >= Y0) & (y < Y1)
        if not m.any(): return None
        return (np.c_[x[m], y[m], np.asarray(las.z)[m]].astype(np.float32), np.asarray(las.classification)[m].astype(np.uint8), np.asarray(las.return_number)[m].astype(np.uint8), np.asarray(las.number_of_returns)[m].astype(np.uint8), np.asarray(las.intensity)[m].astype(np.uint16))
    P = [r for r in ex.map(load, sorted(nodes)) if r is not None]
xyz, cls, rn, nr, it = (np.concatenate(v) for v in zip(*P))
np.savez(a.out, xyz=xyz, cls=cls, rn=rn, nr=nr, intensity=it)
area = (X1 - X0) * (Y1 - Y0); u, c = np.unique(cls, return_counts=True)
print("kept", len(xyz), "pts", round(len(xyz) / area, 1), "/m2  z", xyz[:, 2].min(), xyz[:, 2].max(), "classes", dict(zip(u.tolist(), c.tolist())))
