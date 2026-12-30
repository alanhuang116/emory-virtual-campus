"""Look at the placement on the aerial photo:  python tools/props/overlay.py out.jpg cx cy half scale [--bare] [--only type,type]
Campus metres; walks outlined in cyan, streets in orange, buildings in magenta. Dots: green lamps, yellow road lights, white seats, red bins, blue signs, cars as boxes."""
import json, os, pickle, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, rasterio
from campus import published
from rasterio.windows import from_bounds
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COL = dict(lamp=(60, 255, 60), lamp_glass=(60, 255, 60), lamp_tall=(60, 255, 160), cobra=(0, 230, 255), cobra2=(0, 230, 255), bin=(40, 40, 255), hoop=(255, 120, 255), boa=(255, 120, 255), bike=(255, 0, 255), phone=(255, 60, 60), upole=(30, 90, 160), pylon=(0, 0, 0), sigpole=(0, 140, 255), sighead=(0, 0, 255), hydrant=(0, 255, 255),
           shelter=(255, 200, 0), cpost=(0, 0, 0), chain=(0, 0, 0), rail=(0, 100, 255), manhole=(120, 120, 120), leafpile=(0, 120, 220), stall=(200, 255, 200))
BOX = dict(sedan=(1.84, 4.88), csuv=(1.86, 4.6), lsuv=(1.99, 5.03), ev=(1.85, 4.5), hatch=(1.8, 4.3), minivan=(1.99, 5.2), pickup=(2.03, 5.9), van=(2.06, 6.), bus=(2.6, 10.7), cart=(1.2, 3.5), bench=(1.5, .6), bench_new=(1.5, .6), bench_low=(1.5, .4), bench_stone=(1.5, .42), bench_white=(2.4, .5), shelter=(3.8, 1.5), shelter_long=(6.9, 2.1), goal=(7.3, 2.), tennisnet=(12.8, .1), bleacher=(6.4, 2.4), table_picnic=(1.7, .85))


def crop(cx, cy, hx, hy, s, gamma=1.2):
    with rasterio.open(os.path.join(ROOT, ".cache", "geo", "naip_reg.tif")) as d: a = d.read([1, 2, 3], window=from_bounds(cx - hx, cy - hy, cx + hx, cy + hy, d.transform), boundless=True, fill_value=0)
    im = cv2.resize(np.moveaxis(a, 0, -1)[..., ::-1].astype(np.uint8), (int(2 * hx * s), int(2 * hy * s)), interpolation=cv2.INTER_CUBIC); return (255 * (im / 255.) ** (1 / gamma)).astype(np.uint8).copy()


def draw(cx, cy, hx, hy, s, bare=False, only=None, items=None):
    im = crop(cx, cy, hx, hy, s); P = lambda x, y: (int(round((x - cx + hx) * s)), int(round((cy + hy - y) * s))); f = published()
    for g, c in ((f["patch"]["concrete"], (255, 255, 0)), (f["patch"]["brick"], (255, 255, 0)), (f["patch"]["asphalt"], (0, 160, 255)), (f["buildings"], (255, 0, 255))):
        for p in g.geoms:
            a, b, c1, d = p.bounds
            if a > cx + hx or c1 < cx - hx or b > cy + hy or d < cy - hy: continue
            for r in [p.exterior, *p.interiors]: cv2.polylines(im, [np.array([P(x, y) for x, y in r.coords], np.int32)], False, c, 1, cv2.LINE_AA)
    if not bare:
        for o in items if items is not None else json.load(open(os.path.join(ROOT, "data", "geo", "props.json"), encoding="utf8")):
            t = o["type"]; x, y = o["x"], o["y"]
            if abs(x - cx) > hx or abs(y - cy) > hy or only and t not in only: continue
            c = COL.get(t, (255, 255, 255) if t.startswith(("bench", "chair", "table", "umb")) else (255, 80, 0) if t.startswith("sign") else (0, 200, 200) if t.startswith("fence") else (255, 255, 255)); a = np.radians(o["heading"]); f_, r = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
            if t in BOX or t == "stall":
                w, l = BOX.get(t, (2.6, 5.5)); q = [np.array([x, y]) + r * i * w / 2 + f_ * j * l / 2 for i, j in ((-1, -1), (-1, 1), (1, 1), (1, -1))]; col = c if t in ("shelter", "shelter_long", "stall") else (255, 255, 255) if t.startswith("bench") or t not in BOX else (0, 0, 255) if o["source"] == "aerial" else (0, 128, 255); cv2.polylines(im, [np.array([P(*v) for v in q], np.int32)], True, col, 1, cv2.LINE_AA); e = np.array([x, y]) + f_ * l / 2; cv2.line(im, P(x, y), P(*e), col, 1, cv2.LINE_AA)
            elif t in ("chain", "rail") or t.startswith("fence"): w = dict(chain=2.6, rail=1.5, fence_picket=2.44).get(t, 3.05) * (o.get("scale") or [1])[0]; u = r if t != "chain" else r; a0, a1 = ((x, y), np.array([x, y]) + u * w) if t != "chain" else (np.array([x, y]) - u * w / 2, np.array([x, y]) + u * w / 2); cv2.line(im, P(*a0), P(*a1), c, 1, cv2.LINE_AA)
            else: k = max(2, int(.25 * s)); cv2.circle(im, P(x, y), k, c, -1, cv2.LINE_AA); cv2.circle(im, P(x, y), k + 1, (0, 0, 0), 1, cv2.LINE_AA); cv2.line(im, P(x, y), P(*(np.array([x, y]) + f_ * .9)), c, 1, cv2.LINE_AA) if t.startswith(("sign", "phone", "cobra", "sighead", "direct")) else None
    st = 10 if hx * 2 > 45 else 5
    for x in np.arange(np.ceil((cx - hx) / st) * st, cx + hx, st): u = P(x, 0)[0]; cv2.line(im, (u, 0), (u, 6), (0, 255, 255), 1); cv2.putText(im, f"{x:.0f}", (u + 2, 12), 0, .42, (0, 255, 255), 1, cv2.LINE_AA)
    for y in np.arange(np.ceil((cy - hy) / st) * st, cy + hy, st): v = P(0, y)[1]; cv2.line(im, (0, v), (6, v), (0, 255, 255), 1); cv2.putText(im, f"{y:.0f}", (2, v - 2), 0, .42, (0, 255, 255), 1, cv2.LINE_AA)
    return im


if __name__ == "__main__":
    a = [v for v in sys.argv[1:] if not v.startswith("--")]; only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None; a = [v for v in a if not only or v != ",".join(only)]; out, cx, cy = a[0], float(a[1]), float(a[2]); h = [float(v) for v in a[3].split("x")]; im = draw(cx, cy, h[0], h[-1], float(a[4]), "--bare" in sys.argv, only); cv2.imwrite(out, im, [cv2.IMWRITE_JPEG_QUALITY, 90]); print(im.shape)
