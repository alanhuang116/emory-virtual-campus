"""The game's trees drawn over a calibrated photo: trunk line from the ground to the top and the crown as an ellipse.
trees.py <pose> out x0 y0 x1 y1 k   (window in photo pixels).  Cyan: planted since 2018, height guessed from the width; magenta: from the lidar."""
import gzip, json, sys, numpy as np, cv2
sys.path.insert(0, "tools/photo"); from campose import Pose
name, out = sys.argv[1:3]; x0, y0, x1, y1, k = map(float, sys.argv[3:8]); p = Pose(name); im = p.image()[int(y0):int(y1), int(x0):int(x1)]; im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC); b = im.copy()
i = json.load(open("public/assets/world/world.json"))["trees"]; n, c = i["count"], i["core"]; F = np.frombuffer(gzip.decompress(open("public/assets/world/trees.bin.gz", "rb").read()), "<f4", n * 5).reshape(5, n)[:, :c]; q = json.load(open("data/geo/new_trees.json")); new = {(round(t["x"], 1), round(t["y"], 1)) for t in q}
for j, (x, z, g, h, r) in enumerate(F.T):
    P = np.array([[x, -z, g], [x, -z, g + h], [x, -z, g + h - min(r, h * .6)]]); u, d = p.project(P)
    if (d < 10).any(): continue
    u = (u - [x0, y0]) * k
    if not (-20 < u[1, 0] < b.shape[1] + 20 and -20 < u[1, 1] < b.shape[0] + 20): continue
    col = (255, 255, 0) if j >= c - len(q) - 40 and (round(float(x), 1), round(float(-z), 1)) in new else (255, 80, 255); rr = r * p.d["focalPx"] / d[1] * k; a, t, m = u.astype(int); cv2.line(b, tuple(a), tuple(t), col, 1, cv2.LINE_AA); cv2.ellipse(b, tuple(m), (int(rr), max(1, m[1] - t[1])), 0, 0, 360, col, 1, cv2.LINE_AA); cv2.putText(b, f"{h:.0f}", (t[0] + 3, t[1] + 10), 0, .4, (255, 255, 255), 1, cv2.LINE_AA)
cv2.imencode(".jpg", np.vstack([im, b]) if im.shape[1] > 1.2 * im.shape[0] else np.hstack([im, b]), [1, 90])[1].tofile(out); print(b.shape)
