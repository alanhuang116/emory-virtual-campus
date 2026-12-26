"""The game from where a real photograph was taken, beside that photograph.

  python compare.py aerial_mid out.jpg [--hour 20.17] [--weather clear] [--season summer] [--quality high] [--settle 2500] [--window x0 y0 x1 y1] [--width 1600] [--skip crowd]

--window picks a part of the photo in its own pixels; the game renders just that part at full sharpness.  The photographs are looked at, never shipped."""
import argparse, json, os, subprocess, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from campose import Pose, ROOT

p = argparse.ArgumentParser(); p.add_argument("pose"); p.add_argument("out"); p.add_argument("--hour", default="20.17"); p.add_argument("--weather", default="clear"); p.add_argument("--season", default="summer"); p.add_argument("--quality", default="high"); p.add_argument("--settle", type=int, default=2500); p.add_argument("--window", type=float, nargs=4); p.add_argument("--width", type=int, default=1600); p.add_argument("--skip", default=""); p.add_argument("--stack", action="store_true"); a = p.parse_args()
P = Pose(a.pose); x0, y0, x1, y1 = a.window or (0, 0, P.w, P.h); w = a.width; h = round(w * (y1 - y0) / (x1 - x0)); k = P.d["focalPx"]
# Aim at the middle of the window: a centred camera with a longer lens sees the same picture up to a tiny keystone, which the homography below removes.
mx, my = (x0 + x1) / 2, (y0 + y1) / 2; d = P.f + (mx - P.d["cx"]) / k * P.r - (my - P.d["cy"]) / k * P.u; d /= np.linalg.norm(d); yaw = np.degrees(np.arctan2(d[0], d[1])) % 360; pitch = np.degrees(np.arcsin(d[2]))
r0 = np.array([np.cos(np.radians(yaw)), -np.sin(np.radians(yaw)), 0]); u0 = np.cross(r0, d); right = P.r - (P.r @ d) * d; right /= np.linalg.norm(right); roll = -np.degrees(np.arctan2(right @ u0, right @ r0))      # the page counts it clockwise
corners = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], float); R = np.array([P.f + (c[0] - P.d["cx"]) / k * P.r - (c[1] - P.d["cy"]) / k * P.u for c in corners]); up = np.cross(right, d)
t = np.c_[R @ right, R @ up] / (R @ d)[:, None]; half = np.abs(t).max(0); half[1] = max(half[1], half[0] * h / w); half[0] = half[1] * w / h; fov = 2 * np.degrees(np.arctan(half[1]))
# where the centre of the view meets the ground, for the shadows
g = P.o + d * ((P.o[2] - 5) / max(1e-3, -d[2])) if d[2] < -0.02 else P.o + d * 60
q = f"cam={P.o[0]:.3f},{P.o[1]:.3f},{P.o[2]:.3f},{yaw:.4f},{pitch:.4f},{roll:.4f},{fov:.5f}&focus={g[0]:.1f},{g[1]:.1f}&hour={a.hour}&weather={a.weather}&season={a.season}&quality={a.quality}&solid=0" + (f"&skip={a.skip}" if a.skip else "")
tmp = os.path.join(".cache", "shots", f"_cmp_{a.pose}.png"); r = subprocess.run(["node", "tools/shot.mjs", "--page", "dev/world.html", "--size", f"{w}x{h}", "--query", q, "--settle", str(a.settle), "--timeout", "120", "--out", tmp], cwd=ROOT, capture_output=True, text=True, encoding="utf8", errors="replace"); print("\n".join(l[:260] for l in r.stdout.splitlines() if "X3595" not in l and "X4000" not in l and l.strip())[:3000])
G = cv2.imdecode(np.fromfile(os.path.join(ROOT, tmp), np.uint8), 1); src = np.c_[(t[:, 0] / half[0] + 1) / 2 * w, (1 - t[:, 1] / half[1]) / 2 * h].astype(np.float32); H = cv2.getPerspectiveTransform(src, np.float32([[0, 0], [w, 0], [w, h], [0, h]])); G = cv2.warpPerspective(G, H, (w, h), flags=cv2.INTER_CUBIC)
F = cv2.resize(P.image()[int(y0):int(y1), int(x0):int(x1)], (w, h), interpolation=cv2.INTER_AREA if (x1 - x0) > w else cv2.INTER_CUBIC); cv2.imencode(".jpg", np.vstack([F, G]) if a.stack or w > h * 1.6 else np.hstack([F, G]), [1, 90])[1].tofile(os.path.join(ROOT, a.out)); print(a.out, F.shape)
