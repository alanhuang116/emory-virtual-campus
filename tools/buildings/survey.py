"""First look at a building before modelling it: frame, footprint, roof planes and heights from the lidar, in the coordinates its script will use.

    python tools/buildings/survey.py way/43317371 --front 234        front looks toward compass heading 234 (0 = north, 90 = east)
    python tools/buildings/survey.py candler-library                 the same in the frame of a building that has been built already
    options: --origin X,Y --angle A   a frame of your own;   --more ID,ID   further outlines that belong to it;   --reach 8   metres of surroundings

It prints the first line of the script (Building(...)), the outline, every roof plane as z = a x + b y + c with its pitch, extent and the way it falls, flat
roofs, and the ground; and draws .cache/shots/<slug>/survey.jpg: lidar with numbered planes, the 2025 photograph, and two sections."""
from __future__ import annotations
import os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from camera import ROOT, load
from kit import _fast
from kit.survey import GEO, Survey, buildings, emory_outline, footprint, ground_height, main_angle


def frame(ring, front=None):
    """Origin and angle for a footprint: x along the front, zero point at its left front corner. front: compass heading the front looks to."""
    a = main_angle(ring)
    if front is None: w = [np.ptp(np.asarray(ring) @ np.array([np.cos(np.radians(a + q)), np.sin(np.radians(a + q))])) for q in (0, 90)]; ang = a if w[0] >= w[1] else a + 90
    else: h = np.radians(front); want = np.degrees(np.arctan2(np.sin(h), -np.cos(h))); ang = a + 90 * round((want - a) / 90)
    ang = (ang + 180) % 360 - 180; t = np.radians(ang); R = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]); return np.round((np.asarray(ring) @ R.T).min(0) @ R, 2), round(float(ang), 2)


def planes(xy, z, k=10, tol=.13, turn=9.0, least=25):
    """Cut a cloud of roof points into planes by region growing. Returns (label per point or -1, list of dict(a, b, c, pitch, n, rms))."""
    from scipy.spatial import cKDTree
    n = len(z)
    if n < least: return np.full(n, -1), []
    P = np.c_[xy, z]; _, nb = cKDTree(xy).query(xy, k=min(k, n)); q = P[nb] - P[nb].mean(1, keepdims=True); C = np.einsum("nki,nkj->nij", q, q); w, v = np.linalg.eigh(C); N = v[:, :, 0]; N *= np.sign(N[:, 2:3] + 1e-12); rough = np.sqrt(np.maximum(w[:, 0], 0) / nb.shape[1])
    lab = _fast.grow_planes(P, N, nb.astype(np.int64), np.argsort(rough), rough, tol, np.cos(np.radians(turn)), least); out = []; done = -np.ones(n, np.int64)
    for i in range(lab.max() + 1):
        m = lab == i; s = None
        for _ in range(4): s = np.linalg.lstsq(np.c_[xy[m], np.ones(m.sum())], z[m], rcond=None)[0]; r = np.abs(z - np.c_[xy, np.ones(n)] @ s); m = (lab == i) & (r < .2)
        if m.sum() < least: continue
        done[m] = len(out); out.append(dict(a=float(s[0]), b=float(s[1]), c=float(s[2]), pitch=float(np.degrees(np.arctan(np.hypot(s[0], s[1])))), n=int(m.sum()), rms=float(np.sqrt(np.mean(r[m] ** 2)))))
    return done, out


def _to(p):
    """The way a slope falls, in words."""
    if p["pitch"] < 3: return "flat"
    a = np.degrees(np.arctan2(-p["b"], -p["a"])); return min((("right", 0), ("back", 90), ("left", 180), ("left", -180), ("front", -90)), key=lambda q: abs(a - q[1]))[0] if min(abs((a % 90)), 90 - a % 90) < 12 else f"{a:.0f} deg"


def survey(rings, origin, angle, slug, name, ids, reach=8.0, out=None):
    import cv2
    s = Survey(origin, angle, reach=140); L = [s.local(r) for r in rings]; from shapely import contains_xy, union_all
    from shapely.geometry import Polygon
    U = union_all([Polygon(r).buffer(0) for r in L]); lo, hi = np.array(U.bounds[:2]) - reach, np.array(U.bounds[2:]) + reach; B = U.buffer(1.6); m = s.roof & contains_xy(B, s.xy[:, 0], s.xy[:, 1]); xy, z = s.xy[m], s.z[m]; lab, pl = planes(xy, z); g = s.campus(np.array(U.buffer(1).exterior.coords if hasattr(U.buffer(1), "exterior") else L[0])); gh = ground_height(g[:, 0], g[:, 1])
    print(f'b = Building("{slug}", "{name}", osm={ids}, origin=({origin[0]:g}, {origin[1]:g}), angle={angle:g}, floors=(...))'); print(f"ground round it {gh.min():.2f} .. {gh.max():.2f}, lidar roof {len(z)} points" + (f", {np.percentile(z, 1):.2f} .. {np.percentile(z, 99):.2f}" if len(z) else " (newer than 2018, or gone)"))
    for i, r in zip(ids, L): r = r if (np.roll(r[:, 1], -1) * r[:, 0] - np.roll(r[:, 0], -1) * r[:, 1]).sum() > 0 else r[::-1]; print(f"outline {i}: " + " ".join(f"({x:.2f}, {y:.2f})" for x, y in r))
    o = sorted(range(len(pl)), key=lambda i: -pl[i]["n"]); dens = len(z) / max(U.area, 1)
    if pl: print("  no.  falls to   pitch   z = a x + b y + c                       x from..to       y from..to       z from..to    area")
    for i in o[:40]:
        p = pl[i]; k = lab == i; q, h = xy[k], z[k]; e = np.percentile(q, [1, 99], 0); print(f"  {i:3d}  {_to(p):<9} {p['pitch']:5.1f}   {p['a']:+.4f} x {p['b']:+.4f} y {p['c']:+8.3f}   {e[0, 0]:7.2f} ..{e[1, 0]:7.2f} {e[0, 1]:7.2f} ..{e[1, 1]:7.2f} {np.percentile(h, 1):7.2f} ..{np.percentile(h, 99):6.2f}  {p['n'] / dens:6.0f}")
    # ---------------------------------------------------------------- picture
    f = cv2.FONT_HERSHEY_SIMPLEX; W = hi - lo; k = 900 / max(W); size = (W * k).astype(int); px = lambda p: np.round(np.c_[(np.asarray(p)[:, 0] - lo[0]) * k, (hi[1] - np.asarray(p)[:, 1]) * k]).astype(np.int32); im = np.full((size[1], size[0], 3), 30, np.uint8); ph = np.zeros_like(im)
    all_ = contains_xy(Polygon([lo, (hi[0], lo[1]), hi, (lo[0], hi[1])]), s.xy[:, 0], s.xy[:, 1]); a = s.roof & all_
    if a.any():
        c = px(s.xy[a]); v = s.z[a]; r = np.percentile(v, [2, 98]); col = cv2.applyColorMap((np.clip((v - r[0]) / max(r[1] - r[0], .1), 0, 1) * 255).astype(np.uint8)[:, None], cv2.COLORMAP_VIRIDIS)[:, 0]
        for p, q in zip(c, col): cv2.circle(im, tuple(map(int, p)), max(1, int(k * .24)), tuple(map(int, q)), -1)
    for r, w in [(r, (90, 230, 90)) for r in L]: cv2.polylines(im, [px(r)], True, w, 1, cv2.LINE_AA)
    for i in o[:30]:
        c = px([np.median(xy[lab == i], 0)])[0]; t = f"{i}"; cv2.putText(im, t, (int(c[0]) - 8, int(c[1]) + 5), f, .5, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(im, t, (int(c[0]) - 8, int(c[1]) + 5), f, .5, (255, 255, 255), 1, cv2.LINE_AA)
    try:
        import rasterio
        from rasterio.windows import from_bounds
        c = s.campus(np.array([lo, (hi[0], lo[1]), hi, (lo[0], hi[1])])); b = (*(c.min(0) - 2), *(c.max(0) + 2))
        with rasterio.open(os.path.join(GEO, "naip_reg.tif")) as t: raw = t.read([1, 2, 3], window=from_bounds(*b, t.transform), boundless=True, fill_value=0).transpose(1, 2, 0)[:, :, ::-1]
        X, Y = np.meshgrid(lo[0] + (np.arange(size[0]) + .5) / k, hi[1] - (np.arange(size[1]) + .5) / k); P = s.campus(np.c_[X.ravel(), Y.ravel()]); ph = cv2.remap(raw, ((P[:, 0] - b[0]) / .3 - .5).reshape(X.shape).astype(np.float32), ((b[3] - P[:, 1]) / .3 - .5).reshape(X.shape).astype(np.float32), cv2.INTER_CUBIC)
        for r in L: cv2.polylines(ph, [px(r)], True, (90, 230, 90), 1, cv2.LINE_AA)
    except Exception as e: print("  (no photograph:", e, ")")
    st = 10 if max(W) > 50 else 5
    for j in (im, ph):
        for v in np.arange(np.ceil(lo[0] / st) * st, hi[0], st): x = int((v - lo[0]) * k); cv2.line(j, (x, size[1] - 7), (x, size[1]), (230, 230, 230), 1); cv2.putText(j, f"{v:g}", (x + 3, size[1] - 5), f, .42, (230, 230, 230), 1, cv2.LINE_AA)
        for v in np.arange(np.ceil(lo[1] / st) * st, hi[1], st): y = int((hi[1] - v) * k); cv2.line(j, (0, y), (7, y), (230, 230, 230), 1); cv2.putText(j, f"{v:g}", (9, y + 4), f, .42, (230, 230, 230), 1, cv2.LINE_AA)
    zz = s.z[a] if a.any() else np.array([0, 10.0]); z0, z1 = min(gh.min(), zz.min()) - 1, np.percentile(zz, 99.8) + 1.5; sec = []
    for ax in (0, 1):  # along x seen from the front, along y seen from the right
        w = size[0]; q = w / (W[ax] if ax == 0 else max(W[1], 1)); h = int((z1 - z0) * q); h = min(max(h, 120), 420); qz = min(q, h / (z1 - z0)); c = np.full((h, w, 3), 30, np.uint8); inside = m
        for p, zt, l in zip(xy, z, lab): u = int((p[ax] - lo[ax]) * q); cv2.circle(c, (u, int((z1 - zt) * qz)), 1, tuple(int(t) for t in np.random.default_rng(l + 5).integers(110, 255, 3)) if l >= 0 else (90, 90, 90), -1)
        for v in np.arange(np.ceil(z0 / 2) * 2, z1, 2): y = int((z1 - v) * qz); cv2.line(c, (0, y), (w, y), (62, 62, 62), 1); cv2.putText(c, f"{v:g}", (3, y - 2), f, .4, (210, 210, 210), 1, cv2.LINE_AA)
        for v in np.arange(np.ceil(lo[ax] / st) * st, hi[ax], st): x = int((v - lo[ax]) * q); cv2.putText(c, f"{'xy'[ax]}={v:g}", (x, h - 5), f, .4, (210, 210, 210), 1, cv2.LINE_AA)
        sec.append(c)
    H = max(c.shape[0] for c in sec); sec = [cv2.copyMakeBorder(c, 0, H - c.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(30, 30, 30)) for c in sec]; pic = np.vstack([np.hstack([im, ph]), np.hstack(sec)]); o2 = out or os.path.join(ROOT, ".cache", "shots", slug, "survey.jpg"); os.makedirs(os.path.dirname(o2), exist_ok=True); cv2.imencode(".jpg", pic, [1, 92])[1].tofile(o2); print(o2); return pl


if __name__ == "__main__":
    a = [v for v in sys.argv[1:] if v[:2] != "--"]; opt = {sys.argv[i][2:]: sys.argv[i + 1] for i in range(1, len(sys.argv) - 1) if sys.argv[i][:2] == "--"}; a = [v for v in a if v not in opt.values()]
    if not a: sys.exit(__doc__)
    k = a[0]
    if "/" in k:
        ids = [k] + [v for v in opt.get("more", "").split(",") if v]; B = buildings(); rings = [footprint(i) for i in ids]; name = B[k].get("name") or k; slug = opt.get("slug") or re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"); origin, angle = frame(np.vstack(rings) if len(rings) > 1 else rings[0], float(opt["front"]) if "front" in opt else None)
        if B[k].get("measured"): print("heights read off the 2024 aerial photographs:", B[k]["measured"])
    else: m = load(k)["meta"]; ids, slug, name = m["osmIds"], k, m["name"]; rings = [footprint(i) for i in ids]; origin, angle = m["origin"], m["angle"]
    if "origin" in opt: origin = [float(v) for v in opt["origin"].split(",")]
    if "angle" in opt: angle = float(opt["angle"])
    survey(rings, np.asarray(origin, float), float(angle), slug, name, ids, float(opt.get("reach", 8)))
