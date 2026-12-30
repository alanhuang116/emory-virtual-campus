"""Roofs and rear sides as somebody saw them: three photographs taken from an aeroplane on a June evening of 2024 (0.2 m per pixel), and the model from the very same places.

    python tools/buildings/skyphoto.py emory-university-hospital       every photograph that shows the building, the model beside it, and the roof laid flat -> .cache/roofs/<slug>/sky.jpg
    python tools/buildings/skyphoto.py rich --before                   with the model as it was before, too (_bare-rich, made by roofview.py rich --build --before; or a slug)
    python tools/buildings/skyphoto.py rich --window -20 0 5 25        only this part of it, larger (frame of the script: x0 y0 x1 y1) -> sky_window.jpg
    python tools/buildings/skyphoto.py --list                          which buildings the photographs show, and how much of each

They show the hospital, the clinics, the schools of medicine, nursing and public health, the depot, Clifton Road and the middle of the campus as far as Gambrell Hall and the stadium. The last picture of the sheet
is the photograph laid flat: every place taken from where the camera saw the roof of the model at that place, in the frame of the script with a line every 5 m, like the pictures of roofmap.py. What stands h metres above
the roof leans h metres away from the camera there (white arrow), and what is hidden behind something higher shows that thing twice. The light comes from the west, low;
the model is lit the same way (--hour 15 shows it as the other tools do, 10 with the sun on the sides that lie in the shade here).

The cameras were found by laying the edges of the models over the photographs (1.4 pixels left over, 0.3 m); they are kept in poses/_sky.json. The photographs (.cache/ref/aerial, by Tony Webster, CC BY 2.0,
from Wikimedia Commons) are for looking and measuring only."""
from __future__ import annotations
import argparse, functools, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cv2
import roofmap
from camera import Camera, load, many
from kit.mesh import ROOT

W = 1100


@functools.lru_cache(None)
def cameras():
    q = json.load(open(os.path.join(HERE, "poses", "_sky.json"), encoding="utf8")); return {n: (Camera(*(p[k] for k in ("x", "y", "h", "head", "pitch", "roll", "fov", "w", "hpx", "cx", "cy")), 1, p["k1"]), os.path.join(ROOT, p["file"])) for n, p in q.items()}


@functools.lru_cache(None)
def photo(f): return cv2.imread(f)


def corners(m, window=None, z=None):
    """Points round a building, or round a part of it, in campus coordinates."""
    b = m["bbox"]; lo, hi = b[1], b[4]
    if window is None: return np.array([(x, -y, h) for x in (b[0], b[3]) for y in (b[2], b[5]) for h in (lo, hi)], float)
    a = np.radians(m["angle"]); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); x0, y0, x1, y1 = window; z = hi - 3 if z is None else z + m["datum"]; q = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]) @ R + m["origin"]; return np.vstack([np.c_[q, np.full(4, h)] for h in (z - 1, z + 4)])


def seen(c, P):
    """Box round points in a photograph and the share of it that lies inside the picture."""
    p, _ = c.project(P); lo, hi = p.min(0), p.max(0); a = np.clip(lo, 0, (c.w, c.hpx)); b = np.clip(hi, 0, (c.w, c.hpx)); return lo, hi, float(np.prod(np.maximum(b - a, 0)) / max(np.prod(hi - lo), 1))


def piece(c, f, lo, hi, w=W):
    """A part of a photograph, enlarged and without the distortion of the lens, and the camera that sees just this part."""
    s = hi - lo; h = int(round(w * s[1] / s[0])); k = w / s[0]; d = Camera(c.x, c.y, c.h, c.head, c.pitch, c.roll, 2 * np.degrees(np.arctan(h / 2 / (c.focal * k))), w, h, (c.w * (.5 + c.cx) - lo[0]) * k / w - .5, (c.hpx * (.5 + c.cy) - lo[1]) * k / h - .5)
    X, Y = np.meshgrid(np.arange(w) + .5, np.arange(h) + .5); D = d.rays(np.c_[X.ravel(), Y.ravel()]); p, _ = c.project(np.array([c.x, c.y, c.h]) + D * 1000); m = p.astype(np.float32).reshape(h, w, 2) - .5
    return cv2.remap(photo(f), m[..., 0], m[..., 1], cv2.INTER_CUBIC, borderValue=(40, 40, 40)), d


def flat(H, c, f, x0, y0, x1, y1, ppm):
    """The photograph laid flat on the roofs of the model; frame and scale like the pictures of roofmap.py."""
    q, w, h = roofmap._frame(H, x0, x1, y0, y1, ppm); k = np.clip(((q - H.lo) / roofmap.CELL).astype(int), 0, (H.nx - 1, H.ny - 1)); z = np.where(H.roof, H.base, H.g)[k[:, 0], k[:, 1]]; p, _ = c.project(np.c_[q @ H.R + H.o, z + H.dat]); m = p.astype(np.float32).reshape(h, w, 2) - .5
    im = roofmap._grid(cv2.remap(photo(f), m[..., 0], m[..., 1], cv2.INTER_CUBIC, borderValue=(40, 40, 40)), x0, y1, ppm); d = H.R @ -(np.array([c.x, c.y]) - H.o); d = d / np.hypot(*d); o = np.array([w - 60, h - 70]); e = np.round(o + d * (34, -34)).astype(int)
    for t, col in ((4, (0, 0, 0)), (2, (255, 255, 255))): cv2.arrowedLine(im, tuple(map(int, o)), tuple(map(int, e)), col, t, cv2.LINE_AA, tipLength=.3)
    roofmap._text(im, "tops lean", (w - 100, h - 14), .4); return im


def one(slug, before=None, window=None, z=None, lod=0, least=.55, hour=17.7):
    d = load(slug); m = d["meta"]; P = corners(m, window, z); out = os.path.join(roofmap.OUT, slug); os.makedirs(out, exist_ok=True); rows = []; shots = []; got = []
    see = [(n, c, f, *seen(c, P)) for n, (c, f) in cameras().items()]; see = [v for v in see if v[5] >= least]
    if not see: print(f"{slug}: not in the photographs"); return None
    tall = max((hi - lo)[1] / (hi - lo)[0] for _, _, _, lo, hi, _ in see)  # one shape for all, then one page load is enough
    for n, c, f, lo, hi, share in see: s = hi - lo; e = np.array([.04 * s[0], (1.08 * s[0] * tall - s[1]) / 2]); im, k = piece(c, f, lo - e, hi + e); got.append((share * s[0] * s[1], n, c, f, im, k))
    got.sort(key=lambda t: -t[0])
    for l, who in ((0, before), (1, slug)):
        if who: shots += [(who, k, os.path.join(out, f"_sky{os.getpid()}_{l}_{n}.png")) for _, n, _, _, _, k in got]
    sizes = sorted({(int(k.w), int(k.hpx)) for _, k, _ in shots})
    for s in sizes: many([q for q in shots if (int(q[1].w), int(q[1].hpx)) == s], s, lod, f"hour={hour:g}")
    H = roofmap.House(slug); lo, hi = (H.lo - .5, H.hi + .5) if window is None else (np.array(window[:2], float), np.array(window[2:], float)); ppm = min(W / (hi[0] - lo[0]), 1.4 * W / (hi[1] - lo[1]), 60)
    def named(im, t): im = im.copy(); cv2.rectangle(im, (0, 0), (im.shape[1], 21), (0, 0, 0), -1); roofmap._text(im, t, (6, 15), .45, (0, 255, 255)); return im
    for _, n, c, f, im, k in got:
        r = [named(im, "photograph, June 2024")]
        for l, who, t in ((0, before, "before"), (1, slug, "model")):
            g = os.path.join(out, f"_sky{os.getpid()}_{l}_{n}.png")
            if who and os.path.exists(g): r.append(named(cv2.imread(g), t)); os.remove(g)
        rows.append(np.hstack(r))
    F = [named(flat(H, c, f, *lo, *hi, ppm), "laid flat on the roofs") for _, n, c, f, _, _ in got[:len(rows[0][0]) // W or 1]]; F = np.hstack(F); width = max(r.shape[1] for r in rows + [F]); rows = [cv2.copyMakeBorder(r, 0, 0, 0, width - r.shape[1], cv2.BORDER_CONSTANT) for r in rows + [F]]
    g = os.path.join(out, "sky_window.jpg" if window else "sky.jpg"); cv2.imwrite(g, np.vstack(rows), [1, 90]); return g


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("slugs", nargs="*"); a.add_argument("--before", nargs="?", const="_bare-", help="a second model beside it: without a name the one without its roof file"); a.add_argument("--window", type=float, nargs=4, metavar=("X0", "Y0", "X1", "Y1")); a.add_argument("--z", type=float, help="height of the roof in the window (default: 3 m under the top of the building)"); a.add_argument("--lod", type=int, default=0); a.add_argument("--hour", type=float, default=17.7, help="time of day for the model; 17.7 is the light of the photographs"); a.add_argument("--list", action="store_true"); g = a.parse_args()
    if g.list:
        for q in roofmap.listing():
            b = q["bbox"]; s = [seen(c, np.array([(x, -y, h) for x in (b[0], b[3]) for y in (b[2], b[5]) for h in (b[1], b[4])], float))[2] for c, _ in cameras().values()]
            if max(s) > .5: print(f"{q['slug']:44s} " + "  ".join(f"{100 * v:3.0f} %" for v in s))
        sys.exit()
    if not g.slugs: sys.exit(__doc__)
    for s in g.slugs: print(one(s, None if g.before is None else g.before + s if g.before == "_bare-" else g.before, g.window, g.z, g.lod, hour=g.hour))
