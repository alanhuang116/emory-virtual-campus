"""A roof as a drone sees it, beside the aerial photograph: the picture to judge a roof by.

    python tools/buildings/roofview.py math-science rich              straight from above and from two sides, each as it is now
    python tools/buildings/roofview.py rich --build                   run the script of the building first (or generate.py for an ordinary house) and show its warnings
    python tools/buildings/roofview.py rich --build --before          also without its roof file (EMORY_ROOFS=0 writes _bare-<slug>.npz), and both beside each other
    python tools/buildings/roofview.py rich --window -20 0 5 25       only this part of the building, larger
    python tools/buildings/roofview.py rich --lod 1                   the middle stage, which a drone sees most of the time

Result: .cache/roofs/<slug>/view.jpg (view_window.jpg). Everything is in the frame of the script, a tick every 5 m, x to the right and y up, so that places can be compared by eye. The photograph is upright at
the height of the roofs; what stands on them leans by a third of its height toward the east."""
from __future__ import annotations
import argparse, json, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cv2
import roofmap
from camera import Camera, many, view

W = 1100


def build(slug, bare=False):
    """Run whatever makes this building; returns its output."""
    q = next((q for q in roofmap.listing() if q["slug"] == slug), None)
    if q is None: sys.exit(f"{slug} is not in .cache/buildings/index.json")
    if q.get("generated"): cmd = ["generate.py", q["osm"][0]]
    else:
        import glob, re
        f = q.get("script") or next((os.path.basename(f) for f in sorted(glob.glob(os.path.join(HERE, "landmarks", "[!_]*.py"))) if re.search(rf"[\"']{re.escape(slug)}[\"']", open(f, encoding="utf8").read())), None)
        if f is None: sys.exit(f"no script in tools/buildings/landmarks mentions {slug!r}")
        cmd = [os.path.join("landmarks", f)]
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, cmd[0]), *cmd[1:], "--check"], cwd=roofmap.ROOT, env={**os.environ, **({"EMORY_ROOFS": "0"} if bare else {})}, capture_output=True, text=True, encoding="utf8"); return (r.stdout + r.stderr).strip(), r.returncode


def above(m, lo, hi, w, h, z):
    """Camera far above the middle of a rectangle of the building frame, looking down with the y axis of the script upward; the scale is right at height z, that of the roofs."""
    a = np.radians(m["angle"]); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); c = (np.asarray(lo) + hi) / 2 @ R + m["origin"]; s = np.asarray(hi) - lo; y = max(s[1], s[0] * h / w); high = float(np.clip(5 * y, 150, 400)); return Camera(*c, m["datum"] + z + high, -m["angle"], -89.99, 0, 2 * np.degrees(np.arctan(y / 2 / high)), w, h), y


def ticks(im, x0, y1, ppm):
    for v in range(int(np.ceil(x0 / 5)), int((x0 + im.shape[1] / ppm) // 5) + 1): x = int((v * 5 - x0) * ppm); cv2.line(im, (x, 0), (x, 7), (255, 255, 255), 1); roofmap._text(im, str(v * 5), (x + 2, 34), .4)
    for v in range(int(np.ceil((y1 - im.shape[0] / ppm) / 5)), int(y1 // 5) + 1): y = int((y1 - v * 5) * ppm); cv2.line(im, (0, y), (7, y), (255, 255, 255), 1); roofmap._text(im, str(v * 5), (10, y + 4), .4)
    return im


def pictures(slug, before=None, window=None, lod=0, az=(-35, 145), el=42, query=""):
    """One sheet: photograph and model from above, then the model from two sides; with before each time the other state first."""
    M = roofmap.House(slug); m = M.meta; lo, hi = (M.lo, M.hi) if window is None else (np.array(window[:2]), np.array(window[2:])); lo, hi = np.asarray(lo, float) - 1, np.asarray(hi, float) + 1; out = os.path.join(roofmap.OUT, slug); os.makedirs(out, exist_ok=True); s = hi - lo; w, h = (W, int(np.clip(W * s[1] / s[0], 500, 1300)))
    tz = float(np.nanpercentile(M.base[M.roof], 70)) if M.roof.any() else 6.0
    if window is not None: at = tuple(slice(*np.clip(((v - M.lo[i]) / roofmap.CELL).astype(int), 0, (M.nx, M.ny)[i])) for i, v in enumerate(np.c_[lo, hi])); k, b = M.roof[at], M.base[at]; tz = float(np.median(b[k])) if k.any() else tz
    cam, y = above(m, lo, hi, w, h, tz); ppm = h / y; c = (lo + hi) / 2; x0, y1 = c[0] - w / ppm / 2, c[1] + y / 2; q, _, _ = roofmap._frame(M, x0, x0 + w / ppm, y1 - h / ppm, y1, ppm); ce = np.clip(((q - M.lo) / roofmap.CELL).astype(int), 0, (M.nx - 1, M.ny - 1)); up = np.where(M.roof, M.base, M.g) - M.g; air = M.photo(q, up[ce[:, 0], ce[:, 1]])[:, :3].reshape(-1, w, 3)[:h]
    air = cv2.resize((255 * (air / 255.0) ** 1.2).astype(np.uint8), (w, h))
    d = 1.25 * max(np.hypot(*s) / 2 / np.tan(np.radians(20)) * .66, 14); side = [view(f"{a}/{el}/{d}/{c[0]}/{c[1]}/{tz}/40", m, w, h) for a in az]; I = []; states = ([before] if before else []) + [slug]
    for k, v in enumerate([cam] + side):
        for j, t in enumerate(states): I.append((t, v, os.path.join(out, f"_v{os.getpid()}_{k}{j}.jpg")))
    I.sort(key=lambda t: t[0]); got = set(many(I, (w, h), lod, query)); rd = lambda k, j: cv2.imread(os.path.join(out, f"_v{os.getpid()}_{k}{j}.jpg")) if os.path.join(out, f"_v{os.getpid()}_{k}{j}.jpg") in got else np.zeros((h, w, 3), np.uint8); n = len(states); name = ["before", "now"] if before else ["now"]
    top = [ticks(air, x0, y1, ppm)] + [ticks(rd(0, j).copy(), x0, y1, ppm) for j in range(n)]; lab = lambda im, t: (cv2.rectangle(im, (0, 0), (im.shape[1], 21), (0, 0, 0), -1), roofmap._text(im, t, (6, 15), .5, (0, 255, 255)), im)[-1]; top = [lab(v, t) for v, t in zip(top, ["photograph, October 2025"] + [f"{slug}, {v}" for v in name])]
    low = [lab(rd(k, j), f"from {'front' if abs(az[k - 1]) < 90 else 'behind'} ({az[k - 1]}), {name[j]}") for k in range(1, len(az) + 1) for j in range(n)]
    row = lambda L, width: np.hstack([cv2.resize(v, (width // len(L), int(v.shape[0] * (width // len(L)) / v.shape[1])), interpolation=cv2.INTER_AREA) for v in L]); full = 1100 * len(top); R = [row(top, full)] + [row(low[i:i + 2], full) for i in range(0, len(low), 2)]; R = [cv2.copyMakeBorder(r, 0, 0, 0, full - r.shape[1], cv2.BORDER_CONSTANT) for r in R]; f = os.path.join(out, "view" + ("_window" if window is not None else "") + (f"_lod{lod}" if str(lod) != "0" else "") + ".jpg"); cv2.imwrite(f, np.vstack(R), [1, 88])
    for _, _, o in I: os.path.exists(o) and os.remove(o)
    return f


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("slugs", nargs="+"); a.add_argument("--before", nargs="?", const="", help="slug of the state to compare with, default _bare-<slug>"); a.add_argument("--window", type=float, nargs=4, metavar=("X0", "Y0", "X1", "Y1")); a.add_argument("--lod", default="0"); a.add_argument("--az", default="-35,145"); a.add_argument("--el", type=float, default=42); a.add_argument("--query", default=""); a.add_argument("--build", action="store_true"); g = a.parse_args()
    for s in g.slugs:
        for bare in ((False, True) if g.before == "" else (False,)) if g.build else ():
            t, bad = build(s, bare); print("\n".join(t.splitlines()[-25 if bad else 0:]) if not bare or bad else "(built once more without the roof file)")
            if bad: sys.exit(1)
        print(pictures(s, None if g.before is None else g.before or "_bare-" + s, g.window, g.lod, tuple(float(v) for v in g.az.split(",")), g.el, g.query), flush=True)
