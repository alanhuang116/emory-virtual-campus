"""Reference photographs: find the camera, pull facades out flat and to scale, and set photograph and render side by side.

All points are in the local frame of the building (metres; x right along the front, y into the building, z height above the datum).
Camera poses are kept in tools/buildings/poses/<slug>.json, so every later build can be compared again with one command. The photographs stay in
.cache/ref and are only looked at.

    python tools/buildings/photo.py crop  PHOTO x0 y0 x1 y1 [zoom] [out.jpg]                 zoomed piece with pixel rulers, to read off points
    python tools/buildings/photo.py frame SLUG ox oy angle [datum]                           once per building, before it has been built
    python tools/buildings/photo.py solve SLUG PHOTO x,y,z=px,py ... [--shift | --level]     camera from six or more points; --shift: cropped picture,
                                                                                             --level: verticals are parallel (corrected or shift lens); --stretch: it is also
                                                                                             too tall or too wide; --fov F; --drop N,N
    python tools/buildings/photo.py flat  SLUG PHOTO x0,y0 x1,y1 z0,z1 [ppm] [out.jpg]       wall from plan point 0 to 1 (left to right seen from outside)
    python tools/buildings/photo.py compare SLUG [PHOTO ...] [--lod 0]                       photograph | render | edges of the render drawn on the photograph
    python tools/buildings/photo.py tone  SLUG PHOTO name=x,y,z[,r] ...                      colour of small patches (radius r, 0.25 m) in the photograph and in the render
    python tools/buildings/photo.py at    SLUG PHOTO y=22.97 a=286,56 b=355,56 x=45.4 c=293,227 ...    where the line of sight through a pixel meets a wall (x= or y=)
                                                                                             or a level (z=); the plane holds for the points after it
    python tools/buildings/photo.py list  SLUG
PHOTO is a path or any unique part of a file name below .cache/ref."""
from __future__ import annotations
import glob, json, os, sys
import numpy as np
import cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from camera import ROOT, Camera, load, shoot

POSES = os.path.join(ROOT, "tools", "buildings", "poses"); REF = os.path.join(ROOT, ".cache", "ref")


def find(name):
    if os.path.exists(name): return os.path.abspath(name)
    if os.path.exists(os.path.join(ROOT, name)): return os.path.join(ROOT, name)
    f = [p for p in glob.glob(os.path.join(REF, "**", "*"), recursive=True) if name.lower() in os.path.basename(p).lower() and p.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))]
    f = [p for p in f if os.sep + "_" not in os.path.relpath(p, REF)] or f; f = f[:1] if len({os.path.basename(p) for p in f}) == 1 else f  # the same picture may lie in several folders
    if len(f) != 1: sys.exit(f"'{name}' matches {len(f)} files: {[os.path.relpath(p, REF) for p in f[:12]]}")
    return f[0]


def rel(p): return os.path.relpath(p, ROOT).replace(os.sep, "/")


def store(slug, d=None):
    f = os.path.join(POSES, f"{slug.removeprefix('_dev-')}.json")
    if d is None: return json.load(open(f, encoding="utf8")) if os.path.exists(f) else dict(photos={})
    os.makedirs(POSES, exist_ok=True); json.dump(d, open(f, "w", encoding="utf8", newline="\n"), indent=1)


def frame(slug):
    """(origin, angle, datum) from the built file or from the pose file."""
    d = store(slug)
    if "frame" in d: return np.array(d["frame"][:2]), d["frame"][2], d["frame"][3]
    m = load(slug)["meta"]; return np.array(m["origin"]), m["angle"], m["datum"]


def to_campus(fr, P):
    """Local points to campus metres and world height."""
    o, ang, datum = fr; a = np.radians(ang); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); P = np.atleast_2d(np.asarray(P, float)); return np.c_[P[:, :2] @ R + o, P[:, 2] + datum]


def solve(P, q, w, h, fov=None, shift=False, level=False, stretch=False):
    """Camera from world points P (campus x, y, height) and pixels q. shift: also find the principal point (cropped pictures);
    level: no pitch and roll, the picture is shifted instead; stretch: vertical scale is free. Returns (Camera, errors in pixels)."""
    from scipy.optimize import least_squares
    P, q = np.asarray(P, float), np.asarray(q, float); c = P.mean(0); best = None; start = []; sc = np.array([1, 1, 1, .5, .5, .5, 2, .02, .02, .02]); on = np.array([1, 1, 1, 1, not level, not level, not fov, shift or level, shift or level, stretch], bool)
    for f in ([h / 2 / np.tan(np.radians(fov) / 2)] if fov else w * np.geomspace(.45, 5, 14)):
        K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1.0]])
        try: n, rv, tv, _ = cv2.solvePnPGeneric((P - c), q, K, None, flags=cv2.SOLVEPNP_SQPNP)
        except cv2.error: continue
        for r, t in zip(rv, tv):
            R = cv2.Rodrigues(r)[0]; pos = (-R.T @ t).ravel() + c; fw = R[2]
            if ((P - pos) @ fw).min() < .3 or abs(fw[2]) > .95: continue
            head, pitch = np.degrees(np.arctan2(fw[0], fw[1])), np.degrees(np.arcsin(np.clip(fw[2], -1, 1))); s, u, _ = Camera(0, 0, 0, head, pitch).axes(); roll = np.degrees(np.arctan2(-R[0] @ u, R[0] @ s)); v = np.degrees(2 * np.arctan(h / 2 / f)); x0 = np.r_[pos, head, pitch, roll, v, 0, 0, 1]
            start.append((np.median(np.linalg.norm(Camera(*x0[:7], w, h).project(P)[0] - q, axis=1)), len(start), x0))
    for _, _, x0 in sorted(start)[:4]:  # refine the most promising ones
        if level: x0[8] = np.tan(np.radians(x0[4])) / 2 / np.tan(np.radians(x0[6]) / 2); x0[4] = x0[5] = 0
        def full(z): x = x0.copy(); x[on] += z * sc[on]; return x
        def res(z): x = full(z); p, _ = Camera(*x[:7], w, h, *x[7:]).project(P); return np.r_[(np.nan_to_num(p, nan=1e4) - q).ravel(), x[7] * w * .02, x[8] * w * (.002 if level else .02), x[5] * .05, (x[9] - 1) * 10]
        s = least_squares(res, np.zeros(on.sum()), loss="soft_l1", f_scale=3.0, max_nfev=60); cam = Camera(*full(s.x)[:7], w, h, *full(s.x)[7:]); e = np.linalg.norm(cam.project(P)[0] - q, axis=1)
        if best is None or np.sqrt(np.mean(e ** 2)) < best[0]: best = (np.sqrt(np.mean(e ** 2)), cam, e)
    if best is None: sys.exit("no camera found; check the points")
    return best[1], best[2]


def camera_for(slug, photo):
    d = store(slug)["photos"]; k = rel(photo)
    if k not in d: sys.exit(f"no pose for {k}; run `photo.py solve` first")
    p = d[k]; return Camera(p["x"], p["y"], p["h"], p["head"], p["pitch"], p["roll"], p["fov"], p["w"], p["hpx"], p.get("cx", 0), p.get("cy", 0), p.get("asp", 1), p.get("k1", 0))


def at(slug, photo, plane, px):
    """Where lines of sight through pixels meet a plane ('x' | 'y' | 'z', value): local metres, and metres per pixel there."""
    (o, ang, datum), cam = frame(slug), camera_for(slug, photo); t = np.radians(ang); R = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]); E = np.r_[R @ (np.array([cam.x, cam.y]) - o), cam.h - datum]
    d = cam.rays(px); D = np.c_[d[:, :2] @ R.T, d[:, 2]]; k = "xyz".index(plane[0]); s = (plane[1] - E[k]) / D[:, k]; return E + D * s[:, None], np.where(s > 0, s / cam.focal / np.maximum(np.abs(D[:, k]), .02), np.nan)


def flat(slug, photo, a, c, z0, z1, ppm=60, grid=True):
    """The wall between plan points a and c (left to right as seen from outside), seen straight on, ppm pixels per metre. Rows of the grid are heights."""
    fr = frame(slug); cam = camera_for(slug, photo); im = cv2.imread(photo); a, c = np.asarray(a, float), np.asarray(c, float); L = np.hypot(*(c - a)); W, H = int(L * ppm), int((z1 - z0) * ppm); u, v = np.meshgrid((np.arange(W) + .5) / ppm, z1 - (np.arange(H) + .5) / ppm)
    P = np.c_[a + (c - a) * (u.ravel() / L)[:, None], v.ravel()]; p, z = cam.project(to_campus(fr, P)); m = np.where(z[:, None] > .1, np.nan_to_num(p, nan=-9), -9).reshape(H, W, 2).astype(np.float32); out = cv2.remap(im, m[..., 0], m[..., 1], cv2.INTER_CUBIC, borderValue=(40, 40, 40))
    if grid:
        for k in range(int(L) + 1): x = int(k * ppm); out[:, x:x + 1] = out[:, x:x + 1] // 2 + np.array([0, 110, 110], np.uint8); cv2.putText(out, str(k), (x + 2, 11), 0, .4, (0, 255, 255), 1, cv2.LINE_AA)
        for k in range(int(np.ceil(z0)), int(z1) + 1): y = int((z1 - k) * ppm); out[y:y + 1] = out[y:y + 1] // 2 + np.array([110, 110, 0], np.uint8); cv2.putText(out, str(k), (2, y - 2), 0, .4, (255, 255, 0), 1, cv2.LINE_AA)
    return out


def compare(slug, photos=None, lod=0, width=1100, out=None, extra="near=1"):
    """Sheet with one row per photograph: photograph, render, and the photograph with the edges of the render in red."""
    d = store(slug)["photos"]; keys = [rel(p) for p in photos] if photos else list(d); base = os.path.join(ROOT, ".cache", "shots", slug); os.makedirs(base, exist_ok=True); rows = []; made = []
    groups = {}
    for k in keys: groups.setdefault((d[k]["w"], d[k]["hpx"]), []).append(k)
    for (w, h), ks in groups.items():
        s = min(1600 / w, 1000 / h, 1.0); size = (int(round(w * s / 2)) * 2, int(round(h * s / 2)) * 2); files = [os.path.join(base, "cmp_" + os.path.splitext(os.path.basename(k))[0] + ".jpg") for k in ks]; shoot(slug, [camera_for(slug, os.path.join(ROOT, k)).scaled(*size) for k in ks], files, size, lod, extra); made += list(zip(ks, files))
    for k, f in made:
        a, b = camera_for(slug, os.path.join(ROOT, k)).flatten(cv2.imread(os.path.join(ROOT, k))), cv2.imread(f); H = int(width * b.shape[0] / b.shape[1]); a, b = cv2.resize(a, (width, H), interpolation=cv2.INTER_AREA), cv2.resize(b, (width, H), interpolation=cv2.INTER_AREA); e = cv2.Canny(cv2.GaussianBlur(cv2.cvtColor(b, cv2.COLOR_BGR2GRAY), (3, 3), 0), 40, 110); c = (a * .8).astype(np.uint8); c[e > 0] = (40, 40, 255); row = np.hstack([a, b, c]); cv2.putText(row, os.path.basename(k), (8, H - 8), 0, .5, (0, 255, 255), 1, cv2.LINE_AA); o = f.replace("cmp_", "side_"); cv2.imwrite(o, row, [cv2.IMWRITE_JPEG_QUALITY, 88]); rows.append(o)
    return rows


def tone(slug, photo, spots, extra="near=1", lod=0):
    """Colours of the same small patches in the photograph and in a render from the same camera. spots: {name: (x, y, z[, r])}, local, the first one is the reference: ratios to it do
    not depend on exposure and white balance. Returns rows of dict(name, photo, render: linear RGB, soft: contrast of what is drawn on the surface) and a picture of the patches."""
    cam = camera_for(slug, photo); im = cv2.imread(photo); s = min(1600 / cam.w, 1000 / cam.hpx, 1.0); size = (int(round(cam.w * s / 2)) * 2, int(round(cam.hpx * s / 2)) * 2); f = os.path.join(ROOT, ".cache", "shots", slug, "tone.jpg"); os.makedirs(os.path.dirname(f), exist_ok=True)
    shoot(slug, [cam.scaled(*size)], [f], size, lod, extra); rn = cv2.imread(f); fr = frame(slug); lin = lambda a: np.where((v := a[..., ::-1] / 255.0) <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4); rows = []; strip = []
    for n, v in spots.items():
        r = v[3] if len(v) > 3 else .25; P = to_campus(fr, [v[:3], [v[0], v[1], v[2] + r]]); row = dict(name=n); pic = []
        for key, I, c in (("photo", im, cam), ("render", rn, cam.scaled(*size))):
            q = c.project(P)[0]; k = max(2, int(np.linalg.norm(q[1] - q[0]))); x, y = np.round(q[0]).astype(int); a = I[max(y - k, 0):y + k + 1, max(x - k, 0):x + k + 1]
            if a.size == 0: sys.exit(f"{n} lies outside of the picture")
            L = lin(a.astype(float)); row[key] = L.reshape(-1, 3).mean(0); lum = cv2.resize(L @ [.2126, .7152, .0722], (12, 12), interpolation=cv2.INTER_AREA); row[key + "_soft"] = float(lum.std() / lum.mean()); pic.append(cv2.resize(a, (150, 150), interpolation=cv2.INTER_AREA if k > 75 else cv2.INTER_NEAREST))
        rows.append(row); p = np.vstack(pic); cv2.putText(p, n[:18], (3, 12), 0, .4, (0, 255, 255), 1, cv2.LINE_AA); strip.append(p)
    return rows, np.hstack(strip)


def crop(photo, x0, y0, x1, y1, zoom=2.0):
    im = cv2.imread(photo)[int(y0):int(y1), int(x0):int(x1)]; im = cv2.resize(im, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_CUBIC); st = next(s for s in (5, 10, 20, 25, 50, 100, 200, 500) if s * zoom >= 45)
    for x in range(int(np.ceil(x0 / st)) * st, int(x1), st): p = int((x - x0) * zoom); cv2.line(im, (p, 0), (p, 9), (0, 255, 255), 1); im[:, p:p + 1] = im[:, p:p + 1] // 4 * 3 + np.array([0, 50, 50], np.uint8); cv2.putText(im, str(x), (p + 2, 20), 0, .38, (0, 255, 255), 1, cv2.LINE_AA)
    for y in range(int(np.ceil(y0 / st)) * st, int(y1), st): p = int((y - y0) * zoom); cv2.line(im, (0, p), (9, p), (0, 255, 255), 1); im[p:p + 1] = im[p:p + 1] // 4 * 3 + np.array([50, 50, 0], np.uint8); cv2.putText(im, str(y), (11, p + 4), 0, .38, (0, 255, 255), 1, cv2.LINE_AA)
    return im


if __name__ == "__main__":
    a = sys.argv[1:]; opt = {}
    if not a: sys.exit(__doc__)
    for k in ("--fov", "--lod", "--drop", "--query"):
        if k in a: i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    shift, level, stretch = "--shift" in a, "--level" in a, "--stretch" in a; a = [v for v in a if v not in ("--shift", "--level", "--stretch")]; tmp = os.path.join(ROOT, ".cache", "shots", "photo.jpg"); os.makedirs(os.path.dirname(tmp), exist_ok=True); num = lambda s: [float(v) for v in s.split(",")]
    if a[0] == "crop": z = float(a[6]) if len(a) > 6 else 2; o = a[7] if len(a) > 7 else tmp; cv2.imwrite(o, crop(find(a[1]), *map(float, a[2:6]), z)); print(o)
    elif a[0] == "frame": d = store(a[1]); d["frame"] = [float(v) for v in a[2:5]] + [float(a[5]) if len(a) > 5 else 0.0]; store(a[1], d)
    elif a[0] == "solve":
        f = find(a[2]); im = cv2.imread(f); h, w = im.shape[:2]; pts = [(num(l), num(r)) for l, r in (v.split("=") for v in a[3:])]
        if "--drop" in opt: pts = [p for i, p in enumerate(pts) if i not in {int(v) for v in opt["--drop"].split(",")}]
        L = np.array([p[0] for p in pts]); q = np.array([p[1] for p in pts]); cam, e = solve(to_campus(frame(a[1]), L), q, w, h, float(opt["--fov"]) if "--fov" in opt else None, shift, level, stretch); d = store(a[1])
        o, ang, _ = frame(a[1]); R = np.array([[np.cos(np.radians(ang)), np.sin(np.radians(ang))], [-np.sin(np.radians(ang)), np.cos(np.radians(ang))]]); d["photos"][rel(f)] = {**cam.dict(), "w": w, "hpx": h, "rms": round(float(np.sqrt(np.mean(e ** 2))), 2), "points": [[*np.round(p[0], 3).tolist(), *p[1]] for p in pts]}; store(a[1], d)
        print(f"{os.path.basename(f)}: rms {np.sqrt(np.mean(e ** 2)):.1f} px; camera at local {np.round(R @ (np.array([cam.x, cam.y]) - o), 2)} height {cam.h:.2f}, head {cam.head % 360:.1f}, pitch {cam.pitch:.1f}, roll {cam.roll:.1f}, fov {cam.fov:.1f}, principal point off by {cam.cx:.3f}, {cam.cy:.3f}, vertical stretch {cam.asp:.3f}")
        dv = cam.project(to_campus(frame(a[1]), L))[0] - q
        for i, (p, v) in enumerate(zip(pts, e)): print(f"  {i:2d} {str(p[0]):28s} {v:6.1f} px  ({dv[i, 0]:+.1f}, {dv[i, 1]:+.1f})" + ("  <- check" if v > 3 * np.median(e) + 2 else ""))
    elif a[0] == "at":
        plane = None
        for v in a[3:]:
            n, r = v.split("=", 1); r = num(r)
            if len(r) == 1: plane = (n, r[0]); continue
            if plane is None: sys.exit("give a plane first, for example y=22.97")
            P, m = at(a[1], find(a[2]), plane, [r]); print(f"{n:22s} x {P[0][0]:7.2f}  y {P[0][1]:7.2f}  z {P[0][2]:6.2f}   ({plane[0]} = {plane[1]:g}; 1 px = {m[0] * 100:.1f} cm)" if m[0] > 0 else f"{n:22s} the line of sight does not reach {plane[0]} = {plane[1]:g}")
    elif a[0] == "flat": o = a[7] if len(a) > 7 else tmp; cv2.imwrite(o, flat(a[1], find(a[2]), num(a[3]), num(a[4]), *num(a[5]), float(a[6]) if len(a) > 6 else 60), [cv2.IMWRITE_JPEG_QUALITY, 93]); print(o)
    elif a[0] == "compare": print("\n".join(compare(a[1], [find(v) for v in a[2:]] or None, opt.get("--lod", 0), extra=opt.get("--query", "near=1"))))
    elif a[0] == "tone":
        rows, pic = tone(a[1], find(a[2]), {v.split("=")[0]: num(v.split("=")[1]) for v in a[3:]}, opt.get("--query", "near=1"), opt.get("--lod", 0)); cv2.imwrite(tmp, pic); enc = lambda v: np.round(255 * np.where(v <= .0031308, v * 12.92, 1.055 * np.clip(v, 0, 1) ** (1 / 2.4) - .055)).astype(int); r0 = rows[0]
        print(f"{'patch':18s} {'photo sRGB':>14s} {'render sRGB':>14s}   {'photo / ' + r0['name'][:10]:>20s} {'render / ' + r0['name'][:10]:>20s}   render needs x        contrast photo, render")
        for r in rows: p, q = r["photo"] / r0["photo"], r["render"] / r0["render"]; print(f"{r['name']:18s} {' '.join(f'{v:4d}' for v in enc(r['photo']))} {' '.join(f'{v:4d}' for v in enc(r['render']))}   {' '.join(f'{v:6.3f}' for v in p)} {' '.join(f'{v:6.3f}' for v in q)}   {' '.join(f'{v:5.2f}' for v in p / q)}     {r['photo_soft']:.3f} {r['render_soft']:.3f}")
        print(tmp)
    elif a[0] == "list": [print(f"{k}  rms {v['rms']}  fov {v['fov']:.1f}") for k, v in store(a[1])["photos"].items()]
    else: sys.exit(__doc__)
