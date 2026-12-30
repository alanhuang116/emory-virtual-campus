"""Every device of kit/roofscape.py on one slab, with pictures: each one near, at the middle level, and as a drone sees it from 60 m.

    python tools/buildings/roofparts.py [kind ...]      -> .cache/roofs/parts/sheet.jpg (near | middle level | 60 m), and the number of triangles of each
    python tools/buildings/roofparts.py --table         the tables of docs/buildings/ROOFS.md; with --write they are put into it, between its two marks
"""
from __future__ import annotations
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Building, bake, roofscape
from camera import Camera, load, many

L = [(0, 0), (4.2, 0), (4.2, 2.6)]  # a path with one corner
SHOW = [("rtu", dict(tons=5)), ("rtu", dict(tons=10, mat="hvac_tan")), ("rtu", dict(tons=20)), ("rtu", dict(tons=60)), ("ahu", dict(walk=True)), ("ahu", dict(w=11, d=3.2, h=3.4, mat="metal_seam_white", flip=True)), ("condenser", {}), ("condenser", dict(w=1.9, d=.95, h=1.2)), ("minisplit", dict(h=1.35)),
        ("chiller", {}), ("cooling_tower", dict(w=3.0, d=3.4, h=4.2)), ("cooling_tower", dict(w=3.0, d=3.6, h=4.4, cells=3)), ("plume_fans", {}), ("stack", dict(r=.2, h=4.5)), ("blower", {}), ("mushroom", {}), ("mushroom", dict(up=True, w=.8, h=.8)), ("relief_vent", dict(w=1.4, d=1.0)), ("louver_house", {}),
        ("turbine", {}), ("vent_pipe", {}), ("flue", {}), ("gooseneck", {}), ("gooseneck", dict(round=True, w=.25, d=.7, h=.7)), ("duct", dict(path=L, flex=True)), ("duct", dict(path=L, round=True, w=.6)), ("pipes", dict(path=L, n=2, valve=True)), ("gas_pipe", dict(path=L)), ("cable_tray", dict(path=L)),
        ("electrical", dict(w=1.4)), ("electrical", dict(w=.3, d=.18, h=1.2, legs=.65)), ("hatch", dict(rail=True)), ("skylight", {}), ("skylight", dict(n=(3, 1), shape="pyramid")), ("skylight", dict(w=4.8, d=1.8, h=1.2, shape="ridge")), ("smoke_vent", {}), ("bulkhead", {}), ("crossover", {}), ("walkway", dict(path=L)), ("guard_rail", dict(path=L)),
        ("anchor", {}), ("lightning", dict(path=L, step=2.2)), ("whip", {}), ("antennas", {}), ("dish", {}), ("roof_camera", {}), ("davit", {}), ("screen", dict(path=[(-3, -2), (3, -2), (3, 2), (-3, 2)], closed=True)), ("screen", dict(path=[(-3, 0), (3, 0)], mat="metal_ribbed", h=2.8)), ("platform", dict(stair=True)),
        ("patch", dict(tint=146)), ("stain", {}), ("ghost", {}), ("ghost", dict(capped=False)), ("sleepers", {}), ("drain", {}), ("solar", {}), ("roof_door", {}), ("ladder", dict(h=4.6)), ("scupper", {}), ("parapet", dict(path=[(-3, 0), (3, 0)], closed=False, cover=True))]
STEP = (13.0, 11.0); COLS = 8


def build(show, slug="_roofparts"):
    b = Building(slug, "Roof devices", origin=(-60, 60), angle=0); z = float(b.ground(0, 0)) + 4; rows = -(-len(show) // COLS); b.services = None; b.extrude([(-8, -8), (COLS * STEP[0] - 5, -8), (COLS * STEP[0] - 5, rows * STEP[1] - 4), (-8, rows * STEP[1] - 4)], z - 3, z, "roof_membrane"); at = []
    for i, (kind, p) in enumerate(show):
        x, y = i % COLS * STEP[0], i // COLS * STEP[1]; k = roofscape.KINDS[kind]; n = b.counts()
        if k.wall: b.box(x - 2, x + 2, y, y + .3, z, z + 5, "stucco_tan")
        if kind == "parapet": b.box(x - 3, x + 3, y - .3, y, z, z + .6, "stucco_tan")
        m = b.counts()
        with b.at(x, y, z) as q: getattr(q, k.method)(**p)
        at.append((x, y, z, [v - w for v, w in zip(b.counts(), m)]))
    b.save(budget=(1 << 30,) * 3, check="--check" in sys.argv); return b, at


if __name__ == "__main__":
    if "--table" in sys.argv:
        t = roofscape.table()
        if "--write" not in sys.argv: print(t); sys.exit()
        f = os.path.join(kit.mesh.ROOT, "docs", "buildings", "ROOFS.md"); s = open(f, encoding="utf8").read(); a, b = "<!-- devices: written by roofparts.py --table --write -->", "<!-- end of devices -->"; i, j = s.index(a) + len(a), s.index(b); open(f, "w", encoding="utf8", newline="\n").write(s[:i] + "\n\n" + t + "\n\n" + s[j:]); print(f); sys.exit()
    want = [a for a in sys.argv[1:] if a[:1] != "-"]; show = [s for s in SHOW if not want or s[0] in want]; b, at = build(show); out = os.path.join(kit.mesh.ROOT, ".cache", "roofs", "parts"); os.makedirs(out, exist_ok=True); m = load("_roofparts")["meta"]; import cv2
    for (kind, p), a in zip(show, at): print(f"{kind:14s} {a[3][0]:5d} {a[3][1]:4d} {a[3][2]:3d}  {p}")
    sizes = [roofscape.KINDS[k].size for k, _ in show]; near, mid, far = [], [], []; W, H = 640, 480
    for i, ((kind, p), (x, y, z, c)) in enumerate(zip(show, at)):
        s = [max(float(v or 0), float(p.get(n) or 0)) for v, n in zip(sizes[i], "wdh")]; s[0] *= p.get("cells", 1); s = [q if q > .05 else 1 for q in s]; path = p.get("path"); r = max(np.hypot(s[0], s[1]) * .62, s[2] * .75, .5); cx, cy = x, y
        if path: P = np.array(path, float); cx, cy = np.r_[x, y] + (P.min(0) + P.max(0)) / 2; r = max(np.ptp(P, 0).max() * .62, s[2] * .6)
        if kind == "skylight": r *= max(p.get("n", (1, 1))[0] * 1.3, 1)
        for lst, dist, el, fov, lod in ((near, r * 3.1, 32, 38, 0), (mid, r * 3.1, 40, 38, 1), (far, 60, 38, 2 * np.degrees(np.arctan(np.tan(np.radians(27.5)) * H / 1080)), 1)):
            az, e = np.radians(-32), np.radians(el); d = np.array([np.sin(az) * np.cos(e), -np.cos(az) * np.cos(e), np.sin(e)]); t = np.array([cx + b.origin[0], cy + b.origin[1], z + (s[2] * .45 if s[2] < 6 else 2)]); q = t + d * dist; f = t - q
            lst.append((lod, Camera(*q, np.degrees(np.arctan2(f[0], f[1])) % 360, np.degrees(np.arcsin(f[2] / np.linalg.norm(f))), 0, fov, W, H), os.path.join(out, f"{i:02d}_{'nmf'[(near, mid, far).index(lst)]}.jpg")))
    for l in (0, 1): many([("_roofparts", c, o) for q in (near, mid, far) for n, c, o in q if n == l], (W, H), l)
    tiles = []
    for i, ((kind, p), (_, _, _, c)) in enumerate(zip(show, at)):
        im = [cv2.imread(q[i][2]) for q in (near, mid, far)]; f = im[2]; im[2] = cv2.resize(f[H // 4:H // 4 * 3, W // 4:W // 4 * 3], (W, H), interpolation=cv2.INTER_CUBIC); im = [cv2.resize(q, (320, 240), interpolation=cv2.INTER_AREA) for q in im]; t = np.hstack(im)
        cv2.rectangle(t, (0, 0), (959, 19), (30, 30, 30), -1); cv2.putText(t, f"{kind} {', '.join(f'{k}={v}' for k, v in p.items() if k != 'path')}   {c[0]} / {c[1]} / {c[2]}", (5, 14), 0, .46, (255, 255, 255), 1, cv2.LINE_AA); tiles.append(t)
    cols = 2; n = 10; pages = []
    while len(tiles) % cols: tiles.append(np.zeros_like(tiles[0]))
    for k in range(0, len(tiles), cols * n): f = os.path.join(out, f"sheet{k // (cols * n) + 1}.jpg"); g = tiles[k:k + cols * n]; cv2.imwrite(f, np.vstack([np.hstack(g[j:j + cols]) for j in range(0, len(g), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 88]); pages.append(f)
    print("\n".join(pages))
