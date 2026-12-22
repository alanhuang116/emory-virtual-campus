"""Camera poses of reference photographs, in campus metres, and what they allow: projecting, and pulling out any wall or roof as a
flat, scaled picture.  The photographs themselves are only looked at; nothing from them ships.

  python campose.py wall  aerial_ne  x0 y0 x1 y1 z0 z1 out.jpg [px per metre]     wall from (x0,y0) to (x1,y1), left to right as seen from outside
  python campose.py roof  aerial_ne  x0 y0 x1 y1 z out.jpg [px per metre]         horizontal rectangle at height z, north up
  python campose.py look  aerial_ne  x y z half out.jpg                            crop of the photo around a world point, +-half pixels
World heights are Y of the game: elevation - 280 m."""
import json, os, sys
import numpy as np, cv2

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); POSES = os.path.join(ROOT, ".cache", "ref", "poses")


class Pose:
    def __init__(s, name):
        s.d = json.load(open(os.path.join(POSES, name + ".pose.json"))); s.photo = os.path.join(ROOT, s.d["photo"]); s.w, s.h = s.d["w"], s.d["h"]; s.o = np.array(s.d["pos"], float)
        y, p, r = np.radians([s.d["yaw"], s.d["pitch"], s.d["roll"]]); f = np.array([np.sin(y) * np.cos(p), np.cos(y) * np.cos(p), np.sin(p)]); rt = np.array([np.cos(y), -np.sin(y), 0]); up = np.cross(rt, f); c, q = np.cos(r), np.sin(r); s.f, s.r, s.u = f, rt * c + up * q, up * c - rt * q
    def project(s, P):
        d = np.asarray(P, float) - s.o; z = d @ s.f; k = s.d["focalPx"]; return np.stack([s.d["cx"] + k * (d @ s.r) / z, s.d["cy"] - k * (d @ s.u) / z], -1), z
    def image(s): return cv2.imdecode(np.fromfile(s.photo, np.uint8), cv2.IMREAD_COLOR)
    def plane(s, o, du, dv, w, h, ppm, im=None):
        """Picture of the plane o + u du + v dv (v downward), w x h metres."""
        im = s.image() if im is None else im; W, H = int(w * ppm), int(h * ppm); u, v = np.meshgrid((np.arange(W) + .5) / ppm, (np.arange(H) + .5) / ppm); P = np.asarray(o, float) + u[..., None] * du + v[..., None] * dv; q, z = s.project(P); q = q.astype(np.float32); return cv2.remap(im, q[..., 0], q[..., 1], cv2.INTER_CUBIC, borderValue=(0, 0, 0))


def grid(im, w, h, ppm, z1=None):
    for m in range(0, int(w) + 1, 5): cv2.line(im, (int(m * ppm), 0), (int(m * ppm), 6), (0, 255, 255), 1); cv2.putText(im, str(m), (int(m * ppm) + 2, 18), 0, .4, (0, 255, 255), 1)
    for m in range(0, int(h) + 1, 5): cv2.line(im, (0, int(m * ppm)), (6, int(m * ppm)), (0, 255, 255), 1); cv2.putText(im, str(round(z1 - m, 1) if z1 is not None else m), (8, int(m * ppm) + 4), 0, .4, (0, 255, 255), 1)
    return im


def save(p, im): cv2.imencode(".jpg", im, [1, 92])[1].tofile(p)


if __name__ == "__main__":
    a = sys.argv; p = Pose(a[2])
    if a[1] == "wall":
        x0, y0, x1, y1, z0, z1 = map(float, a[3:9]); ppm = float(a[10]) if len(a) > 10 else 16; w = np.hypot(x1 - x0, y1 - y0); save(a[9], grid(p.plane([x0, y0, z1], np.array([(x1 - x0) / w, (y1 - y0) / w, 0]), np.array([0, 0, -1.]), w, z1 - z0, ppm), w, z1 - z0, ppm, z1))
    elif a[1] == "roof":
        x0, y0, x1, y1, z = map(float, a[3:8]); ppm = float(a[9]) if len(a) > 9 else 10; save(a[8], grid(p.plane([min(x0, x1), max(y0, y1), z], np.array([1., 0, 0]), np.array([0, -1., 0]), abs(x1 - x0), abs(y1 - y0), ppm), abs(x1 - x0), abs(y1 - y0), ppm))
    else:
        x, y, z, h = map(float, a[3:7]); q, _ = p.project([x, y, z]); im = p.image(); u, v = map(int, q); h = int(h); save(a[7], im[max(0, v - h):v + h, max(0, u - h):u + h])
