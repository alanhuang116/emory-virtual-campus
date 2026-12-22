"""Turn the noisy station-by-station fit into clean connected centrelines: one sparse least-squares problem over the whole network.

Unknowns are 1 m stations; ends of ways that share an OSM node share one unknown, so everything stays joined.  Data pull each station
to the measured middle of the paving (robust weights), second differences keep lines straight or evenly curved, also through junctions
where two pieces continue each other.  Output: ways_smooth.pkl with `line` [n,2] and `width` for every piece.
"""
import os, pickle
import numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import splu
from scipy import ndimage as ndi
from gcommon import *
from fit_ways import frame, rasters, profiles, BIN, REACH, NB


def confidence(r, E):
    """How sharply the evidence fixes the ribbon: loss when it is moved 0.5 m to either side, 0…1 per station."""
    t, n = frame(r["q"]); A, C, S = profiles(E, r["q"], n, t); D = {"asphalt": A - np.maximum(C, S), "light": C - np.maximum(A, S), "any": np.maximum(A, C) - S}[r["mat"]]; D = np.clip(D, -6, 6)
    c = np.concatenate([np.zeros((len(D), 1)), np.cumsum(D, 1)], 1); s = np.arange(len(D)); a = np.rint((r["a"] + REACH) / BIN).astype(int); b = np.rint((r["b"] + REACH) / BIN).astype(int)
    f = lambda k: c[s, np.clip(b + k, 0, NB)] - c[s, np.clip(a + k, 0, NB)]
    g = ndi.uniform_filter1d(np.minimum(f(0) - f(2), f(0) - f(-2)), 7, mode="nearest"); return np.clip(g / 5.0, 0, 1)


def main(lam=14.0):
    W = pickle.load(open(os.path.join(WORK, "ways.pkl"), "rb")); E = rasters(); node, X, ids = {}, [], []
    for r in W:
        q = r["q"]; k = []
        for i, p in enumerate(q):
            key = r["n0"] if i == 0 else r["n1"] if i == len(q) - 1 else None
            if key is not None and key in node: k.append(node[key]); continue
            X.append(p); k.append(len(X) - 1)
            if key is not None: node[key] = len(X) - 1
        ids.append(np.array(k)); r["conf"] = confidence(r, E) if r["fit"] else np.zeros(len(q))
    X = np.array(X); N = len(X); rows, cols, vals, rhs, nr = [], [], [], [], 0; print("stations", N, "pieces", len(W))
    I2, J2, V2 = [], [], []; m = 0
    def second(i, j, k, w):
        nonlocal m
        I2.extend([m] * 3); J2.extend([i, j, k]); V2.extend([w, -2 * w, w]); m += 1
    ends = {}
    for r, k in zip(W, ids):
        q = r["q"]; t = np.diff(q, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        for i in range(1, len(k) - 1):
            turn = t[i - 1] @ t[i]
            # OSM draws curves as polylines with small bends; a real corner turns by more than 50 degrees within a metre
            second(k[i - 1], k[i], k[i + 1], np.sqrt(lam) if turn > .64 else np.sqrt(lam) * .05)
        if len(k) > 1: ends.setdefault(k[0], []).append((k[1], t[0], r)); ends.setdefault(k[-1], []).append((k[-2], -t[-1], r))
    for c, e in ends.items():  # let the straightest pairs run through a junction
        P = sorted((float(a[1] @ b[1]), i, j) for i, a in enumerate(e) for j, b in enumerate(e) if i < j and a[2]["road"] == b[2]["road"]); used = set()
        for dot, i, j in P:
            if dot < -.86 and i not in used and j not in used: used |= {i, j}; second(e[i][0], c, e[j][0], np.sqrt(lam) * .8)
    S = sp.csr_matrix((V2, (I2, J2)), (m, N)); SS = (S.T @ S)
    # data rows: position along the local normal
    R = [(k, *frame(r["q"]), (r["a"] + r["b"]) / 2 if r["fit"] else np.zeros(len(k)), r["conf"], r["q"]) for r, k in zip(W, ids)]
    kk = np.concatenate([a[0] for a in R]); T = np.concatenate([a[1] for a in R]); Nn = np.concatenate([a[2] for a in R]); c = np.concatenate([a[3] for a in R]); w = np.concatenate([a[4] for a in R]); q = np.concatenate([a[5] for a in R]); M = len(kk)
    target = ((q + Nn * c[:, None]) * Nn).sum(1); wr = np.ones(M); sol = X.copy()
    for it in range(8):
        wd = w * wr; rowN = sp.csr_matrix((np.r_[Nn[:, 0], Nn[:, 1]], (np.r_[np.arange(M), np.arange(M)], np.r_[kk, kk + N])), (M, 2 * N))
        H = sp.block_diag([SS, SS]) + rowN.T @ sp.diags(wd) @ rowN; b = rowN.T @ (wd * target)
        te = .015 + .05 * (1 - np.bincount(kk, w, N) / np.maximum(np.bincount(kk, minlength=N), 1)); D = sp.diags(np.r_[te, te]); H = H + D; b = b + D @ np.r_[X[:, 0], X[:, 1]]
        s = splu(H.tocsc()).solve(b); sol = np.c_[s[:N], s[N:]]; res = np.abs((sol[kk] * Nn).sum(1) - target); wr = 1 / (1 + (res / .35) ** 2) ** 1.5
    print("station residual |centre - line| m, confident stations: p50 p90", np.percentile(res[w > .5], [50, 90]).round(3), " moved from OSM p50 p90 p98", np.percentile(np.linalg.norm(sol - X, axis=1), [50, 90, 98]).round(2))
    # widths: one value per piece, borrowed from the rest of the same way where a piece is short or hidden
    way = {}
    for r, k in zip(W, ids):
        r["line"] = sol[k]
        if r["fit"]:
            wd = r["b"] - r["a"]; g = r["conf"] > .4; r["w_obs"] = float(np.median(wd[g])) if g.sum() >= 4 else np.nan; r["w_n"] = int(g.sum()); r["w_iqr"] = float(np.subtract(*np.percentile(wd[g], [75, 25]))) if g.sum() >= 4 else np.nan
            if g.sum() >= 4: way.setdefault((r["way"], r["mat"]), []).append((r["w_obs"], r["w_n"]))
        else: r["w_obs"] = np.nan; r["w_n"] = 0; r["w_iqr"] = np.nan
    for r in W:
        o = [x for (i, mt), v in way.items() if i == r["way"] for x in v]; ref = np.average([x[0] for x in o], weights=[x[1] for x in o]) if o else r["w0"]; n = r["w_n"]
        r["width"] = float((np.nan_to_num(r["w_obs"]) * n + ref * 6) / (n + 6)) if n else float(ref)
        # width along the piece: very stiff, so parallel walks stay parallel and only real flares show
        L = len(r["line"]); r["wid"] = np.full(L, r["width"])
        if n >= 6 and L >= 6:
            D2 = sp.diags([1, -2, 1], [0, 1, 2], shape=(L - 2, L)); wd = r["b"] - r["a"]; g = r["conf"] * (np.abs(wd - r["width"]) < max(1.5, .6 * r["width"])); A = sp.diags(g + .03) + 150 * D2.T @ D2
            r["wid"] = splu(A.tocsc()).solve(g * wd + .03 * r["width"])
    pickle.dump(W, open(os.path.join(WORK, "ways_smooth.pkl"), "wb"))
    for h in ("footway", "path", "steps", "service", "residential", "tertiary", "secondary"):
        v = [r["width"] for r in W if r["tags"]["highway"] == h]; i = [r["w_iqr"] for r in W if r["tags"]["highway"] == h and np.isfinite(r["w_iqr"])]; print(h, len(v), "width p10 p50 p90", np.percentile(v, [10, 50, 90]).round(2), "spread along a piece (IQR) median", np.median(i).round(2) if i else None)


if __name__ == "__main__": main()
