"""Pinhole camera in campus coordinates, the same one dev/building.html uses, and pictures taken with it.

    python tools/buildings/camera.py candler-library 0/6/70 30/12/60 "0/2/12/27/-2/3/40"  [--lod 0] [--size 1600x900] [--out .cache/shots/x] [--sheet 2]
    python tools/buildings/camera.py "g-*-eagle-row-*" 25/10/1.1x --sheet 4 --out .cache/shots/row      a contact sheet of many buildings (wildcards or a list with commas)

A view is az/el/dist[/x/y/z[/fov]] in the frame of the building: az 0 = in front of it, 90 = at its right side, 180 = behind; el = degrees above
the horizon; dist = metres from the target (1.2x: so many times the size of the building); x/y/z = target in local coordinates (default: the middle of the building); fov vertical in degrees.

What a visitor sees (eyes 1.65 m above the drawn ground):
    @az/dist/x/y/z[/fov[/floor]]     looking at a point of the building; floor: height of a terrace you stand on
    d0/az/dist[/fov[/floor]]         the first door (main doors come first), az degrees beside its axis; a wildcard for the slugs gives the entrances of many buildings on one sheet"""
from __future__ import annotations
import argparse, json, os, subprocess, sys, tempfile, time
from contextlib import contextmanager
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


class Camera:
    """x east, y north (campus metres), h = world height; head clockwise from north, pitch up, roll clockwise, vertical fov, all in degrees.
    cx, cy: principal point away from the middle of the picture, as a fraction of its width and height (cropped or shifted photographs).
    asp: vertical stretch of the picture (perspective-corrected photographs are often 3-10 % too tall).
    k1: radial distortion of the lens (barrel < 0), straightened by flatten(); the viewer always renders without it."""
    def __init__(self, x, y, h, head, pitch=0.0, roll=0.0, fov=50.0, w=1600, hpx=900, cx=0.0, cy=0.0, asp=1.0, k1=0.0): self.x, self.y, self.h, self.head, self.pitch, self.roll, self.fov, self.w, self.hpx, self.cx, self.cy, self.asp, self.k1 = map(float, (x, y, h, head, pitch, roll, fov, w, hpx, cx, cy, asp, k1))

    def axes(self):
        """Right, up and forward as campus vectors (east, north, up)."""
        a, p, r = np.radians([self.head, self.pitch, self.roll]); f = np.array([np.sin(a) * np.cos(p), np.cos(a) * np.cos(p), np.sin(p)]); s = np.array([np.cos(a), -np.sin(a), 0.0]); u = np.cross(s, f)
        return s * np.cos(r) - u * np.sin(r), s * np.sin(r) + u * np.cos(r), f
    @property
    def focal(self): """Focal length in pixels."""; return self.hpx / 2 / np.tan(np.radians(self.fov) / 2)
    def project(self, P):
        """Campus points (x, y, h) to pixels and depth; points behind the camera become nan."""
        d = np.atleast_2d(np.asarray(P, float)) - [self.x, self.y, self.h]; s, u, f = self.axes(); z = d @ f; z1 = np.where(z > .05, z, np.nan); k = self.focal
        a, b = d @ s / z1, d @ u / z1; e = 1 + self.k1 * np.minimum(a * a + b * b, 2.0) if self.k1 else 1.0; return np.c_[self.w * (.5 + self.cx) + a * e * k, self.hpx * (.5 + self.cy) - b * e * k * self.asp], z
    def rays(self, px):
        """Unit directions through pixels."""
        px = np.atleast_2d(np.asarray(px, float)); s, u, f = self.axes(); k = self.focal; a, b = (px[:, :1] - self.w * (.5 + self.cx)) / k, (px[:, 1:] - self.hpx * (.5 + self.cy)) / k / self.asp; a0, b0 = a, b
        for _ in range(12 if self.k1 else 0): e = 1 + self.k1 * (a * a + b * b); a, b = a0 / e, b0 / e
        d = f + a * s - b * u; return d / np.linalg.norm(d, axis=1, keepdims=True)
    def flatten(self, im):
        """A photograph of this camera (any size) without the distortion of its lens."""
        if not self.k1: return im
        import cv2
        h, w = im.shape[:2]; k = self.focal * w / self.w; x, y = np.meshgrid(np.arange(w) - w * (.5 + self.cx), np.arange(h) - h * (.5 + self.cy)); e = 1 + self.k1 * ((x / k) ** 2 + (y / k) ** 2)
        return cv2.remap(im, (x * e + w * (.5 + self.cx)).astype(np.float32), (y * e + h * (.5 + self.cy)).astype(np.float32), cv2.INTER_LINEAR, borderValue=(40, 40, 40))
    def scaled(self, w, h): return Camera(self.x, self.y, self.h, self.head, self.pitch, self.roll, self.fov, w, h, self.cx, self.cy, self.asp, self.k1)
    def dict(self): return {k: round(getattr(self, k), 5) for k in ("x", "y", "h", "head", "pitch", "roll", "fov", "cx", "cy", "asp") + (("k1",) if self.k1 else ())}
    def js(self): return json.dumps(self.dict())


def load(slug):
    """A finished building: dict of arrays plus 'meta'."""
    f = os.path.join(ROOT, ".cache", "buildings", f"{slug}.npz")
    if not os.path.exists(f): sys.exit(f"{f} is missing; run its script in tools/buildings/landmarks first")
    d = dict(np.load(f)); d["meta"] = json.loads(str(d["meta"])); return d


def view(spec, meta, w=1600, h=900):
    """Camera from az/el/dist/x/y/z/fov in the building frame, or one of the two views at eye level."""
    if isinstance(spec, str) and spec[:1] in "@d": return eye(spec, meta, w, h)
    b = meta["bbox"]; v = [float(q) if q[-1:] != "x" else float(q[:-1]) * max(b[3] - b[0], b[5] - b[2], 1.8 * (b[4] - b[1])) for q in spec.split("/")] if isinstance(spec, str) else list(spec); a = np.radians(meta["angle"]); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); o = np.array(meta["origin"]); b = meta["bbox"]
    if len(v) >= 6: t = np.r_[np.array(v[3:5]) @ R + o, v[5] + meta["datum"]]
    else: t = np.array([(b[0] + b[3]) / 2, -(b[2] + b[5]) / 2, (b[1] + b[4]) / 2])
    az, el = np.radians(v[0]), np.radians(v[1]); d = np.array([np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el)]) @ R; p = t + np.r_[d, np.sin(el)] * v[2]; f = t - p
    return Camera(*p, np.degrees(np.arctan2(f[0], f[1])) % 360, np.degrees(np.arcsin(f[2] / np.linalg.norm(f))), 0, v[6] if len(v) > 6 else 40, w, h)


def eye(spec, meta, w, h):
    """Camera of a visitor who stands on the drawn ground."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import survey
    v = [float(q) for q in spec[1:].split("/")]; a = np.radians(meta["angle"]); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
    if spec[0] == "d":
        D = meta["doors"]
        if not D: return view("20/8/1.2x", meta, w, h)
        d = D[min(int(v[0]), len(D) - 1)]; t = np.array([d["x"], -d["z"]]); head = np.radians(d["heading"] - v[1]); o = np.array([np.sin(head), np.cos(head)]); dist, rest, z = v[2], v[3:], d["y"] + 1.9
    else: t = np.array(v[2:4]) @ R + np.array(meta["origin"]); k = np.radians(v[0]); o = np.array([np.sin(k), -np.cos(k)]) @ R; dist, rest, z = v[1], v[5:], v[4] + meta["datum"]
    p = t + o * dist; g = rest[1] if len(rest) > 1 else float(survey.ground_height(*p)); e = g + 1.65; f = np.r_[t - p, z - e]
    return Camera(*p, e, np.degrees(np.arctan2(f[0], f[1])) % 360, np.degrees(np.arctan2(f[2], np.hypot(f[0], f[1]))), 0, rest[0] if rest else 55, w, h)


def _aim(c):
    """JavaScript that puts the camera of the page at c. Far from the building the near plane moves out too: with 0.1 m the depth of the picture is good to 0.2 m only at 600 m, and low things on a roof flicker as they never do in the game, where nobody is that far away."""
    return f"{{const b=__building.meta.bbox,f=(v,l,h)=>Math.max(l-v,0,v-h),d=Math.hypot(f({c.x},b[0],b[3]),f({c.h},b[1],b[4]),f({-c.y},b[2],b[5]));__stage.camera.near=d>60?.3*d:.1;}} __building.cam({c.js()}); __stage.shadows.invalidate();"


PAGES = int(os.environ.get("EMORY_PAGES", 3))  # so many pages are drawn at the same time on this computer, however many people work in this copy


@contextmanager
def turn():
    """Wait for a free place before a browser is started, first come, first served. A place is a lock on a small file, which the system takes back by itself when a process ends, in whatever way; so is the ticket
    of everybody who waits."""
    d = os.path.join(ROOT, ".cache", "tmp"); os.makedirs(d, exist_ok=True); h, t = None, time.time(); me = f"wait{t:.2f}_{os.getpid()}.lock"; mine = open(os.path.join(d, me), "a+b"); _lock(mine)
    try:
        while h is None:
            for k in range(PAGES) if _before(d, me) < PAGES else ():
                f = open(os.path.join(d, f"page{k}.lock"), "a+b")
                try: _lock(f); h = f; break
                except OSError: f.close()
            if h is None:
                if time.time() - t > 1200: raise TimeoutError("waited twenty minutes for a free browser place (.cache/tmp/page*.lock)")
                time.sleep(.25)
    finally: mine.close(); _drop(os.path.join(d, me))
    try: yield
    finally: h.close()


def _before(d, me):
    """How many have waited longer and are still waiting. Tickets that nobody holds any more are thrown away."""
    n = 0
    for f in sorted(q for q in os.listdir(d) if q.startswith("wait") and q.endswith(".lock") and q < me):
        try: g = open(os.path.join(d, f), "r+b")
        except OSError: continue
        try: _lock(g); held = False
        except OSError: held = True
        g.close(); n += held
        if not held: _drop(os.path.join(d, f))
    return n


def _drop(f):
    try: os.remove(f)
    except OSError: pass


def _lock(f):
    if os.name == "nt": import msvcrt; f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    else: import fcntl; fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)


def _page(args):
    """Run tools/shot.mjs when it is our turn."""
    with turn(): return subprocess.run(["node", os.path.join(ROOT, "tools", "shot.mjs"), *args], cwd=ROOT, capture_output=True, text=True, encoding="utf8")


def shoot(slug, cams, outs, size=(1600, 900), lod=0, extra=""):
    """Render one or many cameras in one page load. Stops with the message of the page if that fails; no old picture is left behind that could pass for a new one."""
    for o in outs:
        if os.path.exists(o): os.remove(o)
    os.makedirs(os.path.join(ROOT, ".cache", "tmp"), exist_ok=True); steps = [dict(eval=_aim(c), wait=350, out=os.path.relpath(o, ROOT).replace(os.sep, "/")) for c, o in zip(cams, outs)]
    fd, f = tempfile.mkstemp(".json", dir=os.path.join(ROOT, ".cache", "tmp")); os.write(fd, json.dumps(steps).encode()); os.close(fd)
    q = f"slug={slug}&lod={lod}&quiet=1" + (f"&{extra}" if extra else ""); r = _page(["--page", "dev/building.html", "--size", f"{size[0]}x{size[1]}", "--query", q, "--steps", os.path.relpath(f, ROOT), "--settle", "300"]); os.unlink(f)
    bad = [l for l in (r.stdout + r.stderr).splitlines() if "error" in l.lower() and "X3595" not in l and "warning" not in l[:9]]
    if r.returncode or any("step:" in l for l in bad) or not all(os.path.exists(o) for o in outs):
        for o in outs:
            if os.path.exists(o): os.remove(o)
        sys.exit("the viewer failed, no pictures were made:\n" + ("\n".join(bad[:8]) or (r.stderr or r.stdout)[-800:]))
    if bad: print("\n".join(bad[:8]), file=sys.stderr)


def many(items, size=(1600, 900), lod=0, extra=""):
    """Render cameras of several buildings in one page load: items = [(slug, camera, file)]."""
    for _, _, o in items: os.path.exists(o) and os.remove(o); os.makedirs(os.path.dirname(o), exist_ok=True)
    os.makedirs(os.path.join(ROOT, ".cache", "tmp"), exist_ok=True); steps, last = [], items[0][0]
    for s, c, o in items: steps.append(dict(eval=(f"await __building.swap('{s}'); " if s != last else "") + _aim(c), wait=450, out=os.path.relpath(o, ROOT).replace(os.sep, "/"))); last = s
    fd, f = tempfile.mkstemp(".json", dir=os.path.join(ROOT, ".cache", "tmp")); os.write(fd, json.dumps(steps).encode()); os.close(fd)
    r = _page(["--page", "dev/building.html", "--size", f"{size[0]}x{size[1]}", "--query", f"slug={items[0][0]}&lod={lod}&quiet=1" + (f"&{extra}" if extra else ""), "--steps", os.path.relpath(f, ROOT), "--settle", "300"]); os.unlink(f)
    miss = [o for _, _, o in items if not os.path.exists(o)]
    if miss: print(f"{len(miss)} pictures missing:", (r.stdout + r.stderr)[-1200:], file=sys.stderr)
    return [o for _, _, o in items if os.path.exists(o)]


def sheet(files, out, cols=2, width=1000, labels=None):
    import cv2
    im = [cv2.imread(f) for f in files]; im = [cv2.resize(i, (width, round(i.shape[0] * width / i.shape[1])), interpolation=cv2.INTER_AREA) for i in im]
    for i, l in zip(im, labels or []): cv2.rectangle(i, (0, 0), (9 * len(l) + 8, 20), (0, 0, 0), -1); cv2.putText(i, l, (4, 15), 0, .5, (255, 255, 255), 1, cv2.LINE_AA)
    h = max(i.shape[0] for i in im); im = [cv2.copyMakeBorder(i, 0, h - i.shape[0], 0, 0, cv2.BORDER_CONSTANT) for i in im]
    while len(im) % cols: im.append(np.zeros_like(im[0]))
    cv2.imwrite(out, np.vstack([np.hstack(im[k:k + cols]) for k in range(0, len(im), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 90])


if __name__ == "__main__":
    sys.argv = [" " + v if v[:1] == "-" and v[1:2].isdigit() else v for v in sys.argv]  # az may be negative
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("slug"); a.add_argument("views", nargs="+"); a.add_argument("--lod", default="0"); a.add_argument("--size", default="1600x900"); a.add_argument("--out", default=""); a.add_argument("--sheet", type=int, default=0); a.add_argument("--query", default=""); g = a.parse_args()
    w, h = map(int, g.size.split("x"))
    if "*" in g.slug or "," in g.slug:
        import glob
        S = [s for a in g.slug.split(",") for s in (sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(ROOT, ".cache", "buildings", a + ".npz"))) if "*" in a else [a])]; base = os.path.join(ROOT, g.out or ".cache/shots/many"); I = [(s, view(v, load(s)["meta"], w, h), f"{base}/{s}_{k}.jpg") for s in S for k, v in enumerate(g.views)]
        out = many(I, (w, h), g.lod, g.query); sheet(out, base + ".jpg", g.sheet or 4, 1920 // (g.sheet or 4), [os.path.basename(f)[:-4].replace("_dev-", "") for f in out]); print(base + ".jpg", len(out)); sys.exit()
    m = load(g.slug)["meta"]; base = os.path.join(ROOT, g.out or f".cache/shots/{g.slug}/v"); os.makedirs(os.path.dirname(base), exist_ok=True); outs = [f"{base}{k}_lod{g.lod}.jpg" for k in range(len(g.views))]
    shoot(g.slug, [view(v, m, w, h) for v in g.views], outs, (w, h), g.lod, g.query)
    if g.sheet: sheet(outs, base + "_sheet.jpg", g.sheet); outs = [base + "_sheet.jpg"]
    print("\n".join(outs))
