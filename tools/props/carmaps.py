"""Skin maps of the vehicles as one two-layer texture: distance fields of windows, lamps, black trim, panel gaps, amber and bright parts, plus one tone channel.
Writes public/assets/props/cars.ktx2 and .cache/props/cars.json (view -> u0, v0, u1, v1 with v up).  python -I -X utf8 tools/props/carmaps.py [preview.jpg]"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
import vehicles as VH
ROOT = VH.ROOT; W, H, GAP = 2048, 1024, 6; RANGE = .025


def pack(sizes, tries=400):
    """Skyline packing with shuffled orders; returns {name: (x, y)} of the lowest result."""
    best = None; rng = np.random.default_rng(1); keys = list(sizes)
    for n in range(tries):
        f = rng.random(len(keys)) * (0 if n == 0 else .5); order = sorted(range(len(keys)), key=lambda i: -(sizes[keys[i]][0] ** .8 * sizes[keys[i]][1] ** .2) * (1 - f[i])); sky = np.zeros(W // 2, int); o = {}
        for i in order:
            h, w = sizes[keys[i]]; w2 = -(-(w + GAP) // 2); v = np.lib.stride_tricks.sliding_window_view(sky, w2); top = v.max(1); waste = (top[:, None] - v).sum(1) if w2 * len(top) < 3e6 else 0; c = top * 1. + waste / w2 * .6; j = int(c.argmin()); o[keys[i]] = (j * 2 + GAP // 2, int(top[j]) + GAP // 2); sky[j:j + w2] = top[j] + h + GAP
        if best is None or sky.max() < best[0]: best = (int(sky.max()), o)
    return best


def build(preview=None):
    A = np.full((H, W, 8), 255, np.uint8); A[..., 7] = 0; R = {}; cells = {f"{n}:{v}": a for n in VH.SPEC for v, a in VH.maps(n).items()}
    n = np.full((12, 12, 8), 9.); n[..., 7] = 0; cells["neutral"] = n; used, at = pack({k: a.shape[:2] for k, a in cells.items()}); assert used <= H, f"map full: {used} rows, area {sum(a.shape[0] * a.shape[1] for a in cells.values()) / W:.0f}"
    for k, a in cells.items():
        h, w = a.shape[:2]; x, y = at[k]
        q = np.clip(np.round(128 + a * VH.SPEC.get(k.split(":")[0], {}).get("px", 1.) / RANGE * 127), 0, 255); q[..., 7] = np.clip(np.round(a[..., 7] * 255), 0, 255); g = GAP // 2; A[y - g:y + h + g, x - g:x + w + g] = np.pad(q.astype(np.uint8), ((g, g), (g, g), (0, 0)), mode="edge"); R[k] = [round(x / W, 6), round(1 - (y + h) / H, 6), round((x + w) / W, 6), round(1 - y / H, 6)]
    d = os.path.join(ROOT, ".cache", "props", "tex"); os.makedirs(d, exist_ok=True); fs = []
    for i in (0, 1): f = os.path.join(d, f"cars{i}.png"); cv2.imwrite(f, cv2.cvtColor(A[..., i * 4:i * 4 + 4], cv2.COLOR_RGBA2BGRA)); fs.append(f)
    json.dump(R, open(os.path.join(ROOT, ".cache", "props", "cars.json"), "w"), indent=0); print("car maps used to row", used, "of", H, len(R), "cells")
    if preview: cv2.imwrite(preview, np.concatenate([A[:used, :, :3][..., ::-1], cv2.cvtColor(A[:used, :, 7], cv2.COLOR_GRAY2BGR), A[:used, :, 4:7][..., ::-1]]))
    exe = next(os.path.join(a, f) for a, _, fs_ in os.walk(os.path.join(ROOT, ".cache", "tools", "ktx", "app")) for f in fs_ if f in ("toktx.exe", "toktx")); out = os.path.join(ROOT, "public", "assets", "props", "cars.ktx2")
    subprocess.run([exe, "--t2", "--genmipmap", "--filter", "box", "--assign_oetf", "linear", "--layers", "2", "--encode", "uastc", "--uastc_quality", "3", "--zcmp", "20", "--", out, *fs], check=True); print(os.path.getsize(out) // 1000, "kB")   # no rate-distortion step: it makes the outlines wavy


if __name__ == "__main__": build(*sys.argv[1:2])
