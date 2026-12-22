"""How much redder than ordinary paving each 0.3 m photo pixel is (log red/green against the neutral line at the same brightness): brick shows up at > 0.05.

Output .cache/ground/red.npy, NaN where the pixel is not visible paving.  Run after segment.py, before layout.py.
"""
import os
import numpy as np
from scipy import ndimage as ndi
from gcommon import *


def main():
    im = photo().astype(np.float32); w = np.load(os.path.join(WORK, "evidence.npz"))["photo_w"] > 0; S = np.load(os.path.join(WORK, "seg.npy")); im = np.stack([ndi.gaussian_filter(b, .7) for b in im])
    br = im[:3].mean(0); rg = np.log((im[0] + 2) / (im[1] + 2)); nd = (im[3] - im[0]) / (im[3] + im[0] + 1); hard = (S[..., 2] < 110) & w & (nd < .12)
    e = np.arange(30, 251, 10); k = np.digitize(np.clip(br, 30, 250)[hard], e); med = np.array([np.median(rg[hard][k == i]) if (k == i).sum() > 200 else np.nan for i in range(len(e) + 1)]); ok = np.isfinite(med)
    med = np.interp(np.arange(len(med)), np.flatnonzero(ok), med[ok]); np.save(os.path.join(WORK, "red.npy"), np.where(hard, rg - np.interp(br, np.r_[e - 5, 255], med), np.nan).astype(np.float32))


if __name__ == "__main__": main()
