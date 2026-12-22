"""How true is a finished building? Its roof against the 2018 lidar, its outline against the lidar and the 2025 aerial photograph.

    python tools/buildings/check.py candler-library [more slugs]      numbers, the worst spots, and a picture .cache/shots/<slug>/check.jpg
    python tools/buildings/check.py --all                             one line per building

Goal for landmarks: median roof error under 0.35 m, outline within 0.5 m. All places are given in the frame of the building (x right along the front, y into
the building, z height), so they can be typed straight into its script. Errors are model minus lidar: + means the model is too high, or too wide.
Buildings changed since 2018 cannot be judged this way: use the photograph in the picture, and photo.py."""
from __future__ import annotations
import glob, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from camera import ROOT, load
from kit import bake
from kit.survey import BASE, BEAM, GEO, Survey


def _local(d):
    m = d["meta"]; a = np.radians(m["angle"]); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); return lambda P: np.c_[(np.c_[P[:, 0], -P[:, 2]] - m["origin"]) @ R.T, P[:, 1]]


def _outline(P, I, ground):
    """Shadow of the building from straight above, without steps, lamps and garden walls: list of polygons."""
    from shapely import polygons, union_all
    t = P[I]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); k = (n[:, 2] > 1e-4) & (t[:, :, 2].min(1) > ground + 2.2); g = union_all(polygons(t[k][:, :, :2]).tolist()).buffer(.04).buffer(-.04).simplify(.05)
    return [q for q in getattr(g, "geoms", [g]) if q.area > 6]


def _edges(polys, s, z=None, min_len=2.4, deep=2.4):
    """For every longer edge of the outline: how far the last lidar roof points lie from it. The count of points grows linearly inward; the edge is where that line starts, less the half width of a beam (kit.survey.BEAM)."""
    out = []; xy = s.xy[s.roof]
    for g in polys:
        r = np.array(g.exterior.coords)[:-1]; r = r if g.exterior.is_ccw else r[::-1]
        for a, b in zip(r, np.roll(r, -1, 0)):
            L = np.hypot(*(b - a))
            if L < min_len: continue
            d = (b - a) / L; n = np.array([-d[1], d[0]]); q = xy - a; u, v = q @ d, q @ n; m = (u > .4) & (u < L - .4) & (v > -2.2) & (v < deep); w = np.sort(v[m]); c = np.arange(1, len(w) + 1); k = (w > .5) & (w < deep - .05)
            if k.sum() < max(8, L * 1.2): continue
            p = np.polyfit(w[k], c[k], 1); e = -p[1] / p[0] + BEAM
            if abs(e) < 2 and p[0] > 0: out.append(dict(at=((a + b) / 2).round(1).tolist(), L=float(L), err=float(e), a=a, b=b))
    return out


def _spots(xy, e, limit=.5, cell=.5):
    """Connected patches where the model is wrong by more than `limit`."""
    from scipy.ndimage import label
    if not len(xy): return []
    mn = xy.min(0); g = ((xy - mn) / cell).astype(int); out = []
    for sg in (1, -1):
        k = e * sg > limit; G = np.zeros(g.max(0) + 1, bool); G[g[k, 0], g[k, 1]] = True; lab, n = label(G, np.ones((3, 3))); L = lab[g[:, 0], g[:, 1]] * k
        for i in np.flatnonzero(np.bincount(L, minlength=n + 1) > 8):
            if i: q = xy[L == i]; out.append(dict(x=q[:, 0].min().round(1).item(), X=q[:, 0].max().round(1).item(), y=q[:, 1].min().round(1).item(), Y=q[:, 1].max().round(1).item(), err=float(np.median(e[L == i])), n=int((L == i).sum())))
    return sorted(out, key=lambda q: -q["n"] * abs(q["err"]))


def _creases(P, I, ground):
    """Edges, ridges and hips of the roof as 3-D segments, longer ones only."""
    t = P[I]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); L = np.linalg.norm(n, axis=1); k = (L > .02) & (n[:, 2] > .08 * L) & (t[:, :, 2].min(1) > ground + 2.2); t, n = t[k], n[k] / L[k, None]; seen = {}
    for q, m in zip(t, n):
        for j in range(3): a, b = q[j], q[(j + 1) % 3]; key = tuple(sorted((tuple(np.round(a, 1)), tuple(np.round(b, 1))))); seen.setdefault(key, []).append((a, b, m))
    out = [v[0][:2] for v in seen.values() if len(v) == 1 or min(v[0][2] @ w[2] for w in v[1:]) < .985]; return np.array([(a, b) for a, b in out if np.hypot(*(b - a)[:2]) > 1.5]).reshape(-1, 2, 3)


def _photo(lines, s, ground, half, c):
    """The 2025 orthophoto in the building frame. It is corrected for the ground only, so everything lies k x height away from its true place, k being the same
    for all points of a building; k is found by laying the ridges, hips and eaves of the model onto the strongest edges of the picture."""
    import cv2, rasterio
    from rasterio.windows import from_bounds
    w = s.campus(c); h = half * 1.42 + 1
    with rasterio.open(os.path.join(GEO, "naip_reg.tif")) as f:
        b = f.bounds
        if not (b.left < w[0] - h and w[0] + h < b.right and b.bottom < w[1] - h and w[1] + h < b.top): return None
        im = f.read([1, 2, 3], window=from_bounds(w[0] - h, w[1] - h, w[0] + h, w[1] + h, f.transform)).transpose(1, 2, 0)[:, :, ::-1]
    ppm = 8; n = int(2 * half * ppm); X, Y = np.meshgrid((np.arange(n) + .5) / ppm - half + c[0], half - (np.arange(n) + .5) / ppm + c[1]); P = s.campus(np.c_[X.ravel(), Y.ravel()]); u = (P[:, 0] - w[0] + h) / .3 - .5; v = (w[1] + h - P[:, 1]) / .3 - .5
    im = cv2.remap(im, u.reshape(n, n).astype(np.float32), v.reshape(n, n).astype(np.float32), cv2.INTER_CUBIC); lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32); G = [cv2.GaussianBlur(lab[:, :, i], (0, 0), 3) for i in range(3)]; gx, gy = [cv2.Sobel(g, cv2.CV_32F, 1, 0) for g in G], [-cv2.Sobel(g, cv2.CV_32F, 0, 1) for g in G]
    Q, N, W = [], [], []
    for a, b in lines: d = b - a; L = np.hypot(*d[:2]); t = np.arange(.3, L - .2, .3)[:, None]; Q.append(a + d / L * t); N.append(np.repeat([[d[1] / L, -d[0] / L]], len(t), 0))
    if not Q: return None
    Q, N = np.vstack(Q), np.vstack(N); z = np.maximum(Q[:, 2:] - ground, 0); best = (-1.0, np.zeros(2))
    for st, rad in ((.04, .56), (.012, .04)):
        mid = best[1]
        for dx in np.arange(-rad, rad + 1e-6, st):
            for dy in np.arange(-rad, rad + 1e-6, st):
                v = mid + (dx, dy)
                if np.hypot(*v) > .57: continue
                q = Q[:, :2] + v * z; i = ((q[:, 0] - c[0] + half) * ppm).astype(int); j = ((half - q[:, 1] + c[1]) * ppm).astype(int); k = (i >= 0) & (j >= 0) & (i < n) & (j < n); e = sum(np.minimum(np.abs(a[j[k], i[k]] * N[k, 0] + b[j[k], i[k]] * N[k, 1]), 40).sum() for a, b in zip(gx, gy)) / max(k.sum(), 1)
                if e > best[0]: best = (e, v)
    return im, best[1]


def measure(slug, picture=True):
    """All numbers for one building as a dict; draws the picture when asked."""
    d = load(slug); m = d["meta"]; to = _local(d); P, I = to(d["pos0"].astype(float)), d["idx0"].astype(np.int64); half = float(max(np.ptp(P[:, 0]), np.ptp(P[:, 1])) / 2 + 6); s = Survey(m["origin"], m["angle"], reach=2 * half + 20)
    ctr = (P[:, :2].min(0) + P[:, :2].max(0)) / 2; from kit.survey import ground_height; w = s.campus(ctr); gnd = float(np.median(ground_height(w[0] + half * np.cos(np.arange(16)), w[1] + half * np.sin(np.arange(16)))))
    polys = _outline(P, I, gnd); res = dict(slug=slug, tris=m["tris"])
    if not polys: return dict(res, note="nothing above the ground")
    from shapely import contains_xy, union_all
    U = union_all(polys); core = U.buffer(-.45); r = s.roof; xy, z = s.xy[r], s.z[r]; near = (np.abs(xy - ctr) < half).all(1); xy, z = xy[near], z[near]; ins = contains_xy(core, xy[:, 0], xy[:, 1]) if not core.is_empty else np.zeros(len(xy), bool); q, t = xy[ins], z[ins]
    if len(q) > 40:
        T, K = bake.Rays(P[I]).cast(np.c_[q, np.full(len(q), 200.0)], [0, 0, -1.0]); ok = K >= 0; q, t, e = q[ok], t[ok], 200.0 - T[ok] - t[ok]; a = np.abs(e)
        res.update(points=len(e), median=float(np.median(a)), rmse=float(np.sqrt((e ** 2).mean())), p90=float(np.percentile(a, 90)), bias=float(np.median(e)), spots=_spots(q, e))
        cover = ins.sum() / max(U.area, 1); res["density"] = float(cover)
        ed = _edges(polys, s); er = np.array([x["err"] for x in ed]); L = np.array([x["L"] for x in ed]); res["edges"] = ed
        if len(er): o = np.argsort(np.abs(er)); cum = np.cumsum(L[o]) / L.sum(); res.update(edge_median=float(np.abs(er[o])[np.searchsorted(cum, .5)]), edge_worst=float(np.abs(er).max()), edge_bias=float((er * L).sum() / L.sum()))
        out = near.sum() - ins.sum(); rim = contains_xy(U.buffer(.6), xy[:, 0], xy[:, 1]); far = ~rim & (z > gnd + 2); res["missing"] = _spots(xy[far], np.full(far.sum(), -1.0))[:4] if far.any() else []
    else: q = t = e = np.zeros((0,)); ed = []; res["note"] = "no lidar roof here: newer than 2018?"
    if picture: _draw(slug, res, polys, s, q, e, ed, to(d["pos2"].astype(float)), d["idx2"].astype(np.int64), gnd, half, ctr)
    return res


def _draw(slug, res, polys, s, q, e, ed, P2, I2, gnd, half, ctr):
    import cv2
    n = 900; k = n / (2 * half); px = lambda p: np.round(np.c_[(np.asarray(p)[:, 0] - ctr[0] + half) * k, (half - np.asarray(p)[:, 1] + ctr[1]) * k]).astype(np.int32); im = np.full((n, n, 3), 34, np.uint8); f = cv2.FONT_HERSHEY_SIMPLEX
    if len(q):
        c = px(q); v = np.clip(e / 1.0, -1, 1); col = np.where(v[:, None] > 0, 245 + v[:, None] * (np.array([40, 60, 235]) - 245), 245 - v[:, None] * (np.array([225, 120, 40]) - 245)).astype(np.uint8); rad = max(1, int(k * .28))
        for o in np.argsort(np.abs(e)): cv2.circle(im, tuple(map(int, c[o])), rad, tuple(map(int, col[o])), -1)
    for g in polys: cv2.polylines(im, [px(np.array(g.exterior.coords))], True, (90, 230, 90), 1, cv2.LINE_AA)
    for x in ed:
        if abs(x["err"]) > .12: p = px([x["at"]])[0]; cv2.putText(im, f"{x['err']:+.2f}", (int(p[0]) - 18, int(p[1]) + 4), f, .42, (60, 235, 255), 1, cv2.LINE_AA)
    for i, x in enumerate(res.get("spots", [])[:6]): a, b = px([[x["x"], x["Y"]], [x["X"], x["y"]]]); cv2.rectangle(im, tuple(map(int, a - 3)), tuple(map(int, b + 3)), (255, 200, 60), 1); cv2.putText(im, f"{x['err']:+.1f}", (int(b[0]) + 5, int(a[1]) + 8), f, .42, (255, 200, 60), 1, cv2.LINE_AA)
    st = 10 if half > 25 else 5
    for v in np.arange(np.ceil((ctr[0] - half) / st) * st, ctr[0] + half, st): x = int((v - ctr[0] + half) * k); cv2.line(im, (x, n - 6), (x, n), (200, 200, 200), 1); cv2.putText(im, f"{v:g}", (x + 3, n - 8), f, .4, (200, 200, 200), 1, cv2.LINE_AA)
    for v in np.arange(np.ceil((ctr[1] - half) / st) * st, ctr[1] + half, st): y = int((half - v + ctr[1]) * k); cv2.line(im, (0, y), (6, y), (200, 200, 200), 1); cv2.putText(im, f"{v:g}", (9, y + 4), f, .4, (200, 200, 200), 1, cv2.LINE_AA)
    t = f"{slug}: roof median {res.get('median', np.nan):.2f}  rmse {res.get('rmse', np.nan):.2f}  p90 {res.get('p90', np.nan):.2f} m   red = model too high, blue = too low (1 m)"; cv2.putText(im, t, (10, 20), f, .46, (255, 255, 255), 1, cv2.LINE_AA); ln = _creases(P2, I2, gnd); ph = _photo(ln, s, gnd, half, ctr)
    if ph is not None:
        b, k2 = ph; b = cv2.resize(b, (n, n), interpolation=cv2.INTER_CUBIC); raw = b.copy()
        for l in ln: r = l[:, :2] + k2 * np.maximum(l[:, 2:] - gnd, 0); cv2.line(b, *[tuple(map(int, v)) for v in px(r)], (60, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(b, f"2025 photograph with the roof lines of the model; a point {10} m up is shifted by ({k2[0] * 10:+.1f}, {k2[1] * 10:+.1f}) m in it", (10, 20), f, .42, (255, 255, 255), 1, cv2.LINE_AA); im = np.hstack([im, b])
    o = os.path.join(ROOT, ".cache", "shots", slug); os.makedirs(o, exist_ok=True); cv2.imencode(".jpg", im, [1, 92])[1].tofile(os.path.join(o, "check.jpg")); res["picture"] = os.path.join(o, "check.jpg")


def line(r):
    s = f"{r['slug']:<28} {r['tris'][0]:>6} {r['tris'][1]:>6} {r['tris'][2]:>5}"
    if "median" in r: s += f"   roof: median {r['median']:.2f}  rmse {r['rmse']:.2f}  p90 {r['p90']:.2f}  bias {r['bias']:+.2f}"
    if "edge_median" in r: s += f"   outline: median {r['edge_median']:.2f}  worst {r['edge_worst']:.2f}"
    return s + (f"   {r['note']}" if "note" in r else "")


if __name__ == "__main__":
    a = [v for v in sys.argv[1:] if v[:2] != "--"]; every = "--all" in sys.argv
    if every: a = sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(ROOT, ".cache", "buildings", "[!_]*.npz")) if ".tmp" not in f)
    if not a: sys.exit(__doc__)
    for slug in a:
        r = measure(slug, not every); print(line(r))
        if every: continue
        for x in r.get("spots", [])[:8]: print(f"   roof {x['err']:+.2f} m at x {x['x']:g}..{x['X']:g}, y {x['y']:g}..{x['Y']:g} ({x['n']} points)")
        for x in sorted(r.get("edges", []), key=lambda x: -abs(x["err"]))[:8]:
            if abs(x["err"]) > .2: print(f"   edge {x['err']:+.2f} m at ({x['at'][0]:g}, {x['at'][1]:g}), {x['L']:.1f} m long")
        for x in r.get("missing", []): print(f"   lidar roof outside the model at x {x['x']:g}..{x['X']:g}, y {x['y']:g}..{x['Y']:g} ({x['n']} points)")
        if "picture" in r: print("  ", r["picture"])
