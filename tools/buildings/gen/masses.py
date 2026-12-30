"""What a building looks like from above: straight-sided pieces, each with the flat, hipped or gabled roof that fits the lidar of 2018 best.

    python tools/buildings/gen/masses.py way/51310163 way/51297730 ... --sheet .cache/shots/masses.jpg      lidar | model | error, with the error in the title

`masses(id)` returns dict(origin, angle, parts, err): parts are plan polygons in the frame of the building (front towards -y, counter-clockwise, eave line), each with
kind flat|pitched, z (eave or roof), pitch, gables (edge numbers), deck (height of a flat top or None), inner (edges that touch another part). A piece is cut in two only where that
clearly lowers the error, so simple houses stay simple."""
from __future__ import annotations
import functools, json, os, sys
import numpy as np, shapely
from shapely.geometry import Polygon, box
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kit import survey
from kit.mesh import ROOT
from kit.skeleton import facets

CLIP = 1.2  # metres: a chimney or a tree costs no more than this


def ccw(r): r = np.asarray(r, float); return r if (np.roll(r[:, 1], -1) * r[:, 0] - np.roll(r[:, 0], -1) * r[:, 1]).sum() > 0 else r[::-1]


def tidy(r, short=.3):
    """Counter-clockwise ring without double points, points in line and tiny jogs."""
    r = ccw(np.asarray(r, float)[:, :2]); r = r[:-1] if len(r) > 1 and np.allclose(r[0], r[-1]) else r
    while len(r) > 4:
        a, b = r - np.roll(r, 1, 0), np.roll(r, -1, 0) - r; la, lb = np.hypot(*a.T), np.hypot(*b.T); s = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / np.maximum(la * lb, 1e-9); k = np.flatnonzero((lb < short) | (s < .03))
        if not len(k): break
        r = np.delete(r, k[0], 0)
    return r


def square(r, tol=.16):
    """Edges that are nearly parallel to an axis become so (local frame)."""
    r = tidy(r); n = len(r); L = []
    for i in range(n):
        a, b = r[i], r[(i + 1) % n]; d = np.abs(b - a); L.append(("y", (a[1] + b[1]) / 2) if d[1] < tol * d[0] else ("x", (a[0] + b[0]) / 2) if d[0] < tol * d[1] else (None, 0))
    out = []
    for i in range(n):
        (p, u), (q, v) = L[i - 1], L[i]
        if p and q and p != q: out.append((u, v) if p == "x" else (v, u))
        elif p == q or not (p or q): out.append(tuple(r[i]))
        else:  # an axis meets a slanting edge: slide along the slanting one
            a, b = (r[i - 1], r[i]) if p is None else (r[i], r[(i + 1) % n]); k = 0 if (q or p) == "x" else 1; w = v if q else u; d = b - a; t = (w - a[k]) / d[k] if abs(d[k]) > .2 else 1.0; c = a + d * t; out.append(tuple(c) if np.hypot(*(c - r[i])) < 1.2 else tuple(r[i]))
    g = Polygon(out); return tidy(out) if g.is_valid and abs(g.area / Polygon(r).area - 1) < .12 else r


# ---------------------------------------------------------------------------------------------- one piece, one roof
def reach(ring, gables, P):
    """Horizontal distance from the eave to each point, the way a roof of equal pitch grows: 0 at the eaves, largest on the ridge."""
    sp = np.ones(len(ring)); sp[list(gables)] = 0
    if not sp.any(): return None
    try: F, _, front = facets(ring, [np.inf], sp)
    except Exception: return None
    T = np.zeros(len(P)); done = np.zeros(len(P), bool)
    for _, e, r in F: k = shapely.contains_xy(Polygon(r).buffer(.02), P[:, 0], P[:, 1]) & ~done; T[k] = (P[k] @ front.n[e] - front.c[e]) / front.s[e]; done |= k
    return np.maximum(T, 0)


def lad(T, z):
    """Line through (T, z) with the smallest sum of absolute errors."""
    w = np.ones(len(z)); e, k = float(np.median(z)), 0.0
    for _ in range(14):
        W = w.sum(); mt, mz = (w * T).sum() / W, (w * z).sum() / W; v = (w * (T - mt) ** 2).sum(); k = float((w * (T - mt) * (z - mz)).sum() / v) if v > 1e-6 else 0.0; e = float(mz - k * mt); w = 1 / np.maximum(np.abs(z - e - k * T), .05)
    return e, k


def loss(r): return float(np.minimum(np.abs(r), CLIP).mean())


def fit(ring, P, z, inner=(), quick=False):
    """Best roof over one polygon: dict(kind, z, pitch, gables, deck, err)."""
    f = float(np.median(z)); lo = np.sort(z); f = min((float(v) for v in np.percentile(z, (30, 40, 50, 60))), key=lambda v: loss(z - v)); best = dict(kind="flat", z=f, pitch=0.0, gables=(), deck=None, err=loss(z - f)); n = len(ring); A = Polygon(ring).area
    if len(z) < 12 or lo[int(.9 * len(z))] - lo[int(.1 * len(z))] < .5: return best
    e = np.roll(ring, -1, 0) - ring; L = np.hypot(*e.T); d = e / L[:, None]; tn = np.roll(d, 1, 0); turn = tn[:, 0] * d[:, 1] - tn[:, 1] * d[:, 0]; convex = turn > .5  # corner i lies before edge i
    ends = [i for i in range(n) if convex[i] and convex[(i + 1) % n] and 2.2 < L[i] < 24]; todo = [frozenset(), frozenset(inner)] + ([frozenset(ends[a::2]) for a in (0, 1)] if n == 4 else []); seen = {}
    def tryit(g):
        if g in seen: return seen[g]
        T = reach(ring, g, P); r = None
        if T is not None and T.max() > 1:
            c, k = lad(T, z)
            if .10 < k < 2.2:
                r = dict(kind="pitched", z=c, pitch=float(np.degrees(np.arctan(k))), gables=tuple(sorted(g)), deck=None, err=loss(z - c - k * T) + .015)
                for q in ((.55, .7, .85) if not quick else ()):  # a flat top?
                    t = T.max() * q; c2, k2 = lad(np.minimum(T, t), z); v = loss(z - c2 - k2 * np.minimum(T, t)) + .035
                    if .10 < k2 < 2.6 and v < r["err"] - .03 and (T > t).mean() > .06: r = dict(kind="pitched", z=c2, pitch=float(np.degrees(np.arctan(k2))), gables=tuple(sorted(g)), deck=c2 + k2 * t, err=v)
        seen[g] = r; return r
    for g in todo:
        r = tryit(g)
        if r and r["err"] < best["err"]: best = r
    if not quick:
        while best["kind"] == "pitched":  # change one end after the other
            c = [r for r in (tryit(frozenset(best["gables"]) ^ {i}) for i in set(ends) | set(inner)) if r and r["err"] < best["err"] - max(.003, .5 / A)]
            if not c: break
            best = min(c, key=lambda r: r["err"])
    return best


def height(p, X):
    """Height of a fitted part at points inside its ring."""
    if p["kind"] == "flat": return np.full(len(X), p["z"])
    T = reach(p["ring"], p["gables"], X); h = p["z"] + np.tan(np.radians(p["pitch"])) * T; return h if p["deck"] is None else np.minimum(h, p["deck"])


# ---------------------------------------------------------------------------------------------- many pieces
def split(ring, axis, c):
    """The two sides of a cut x = c or y = c, or None if they are not two decent polygons."""
    g = Polygon(ring); b = g.bounds; big = 1e4; A, B = (box(-big, -big, c, big), box(c, -big, big, big)) if axis == 0 else (box(-big, -big, big, c), box(-big, c, big, big)); out = []
    for q in (g.intersection(A), g.intersection(B)):
        s = [h for h in getattr(q, "geoms", [q]) if h.geom_type == "Polygon" and h.area > 2]
        if not s: return None
        out += s
    if not 2 <= len(out) <= 3: return None
    for h in out:
        x0, y0, x1, y1 = h.bounds
        if h.area < 9 or min(x1 - x0, y1 - y0) < 1.8: return None
    return [tidy(np.array(h.exterior.coords), .1) for h in out]


def cuts(ring, P, z):
    """Places worth trying: corners of the outline and jumps in the lidar."""
    out = []
    for a in (0, 1):
        v = sorted(ring[:, a]); lo, hi = v[0], v[-1]; c = [q for q in v if lo + 1.8 < q < hi - 1.8]; g = np.arange(lo + 2, hi - 2, .5); s = []
        for q in g:
            u = P[:, a] - q; A, B = (u > -1.4) & (u < -.2), (u > .2) & (u < 1.4)
            if A.sum() < 8 or B.sum() < 8: s.append(0.0); continue
            b = np.round(P[:, 1 - a] / 1.5).astype(int); m = {k: np.median(z[A & (b == k)]) for k in np.unique(b[A])}; t = [abs(np.median(z[B & (b == k)]) - m[k]) for k in np.unique(b[B]) if k in m]; s.append(float(np.median(t)) if len(t) > 1 else 0.0)
        s = np.array(s)
        c += [float(g[i]) for i in range(len(s)) if s[i] > .5 and s[i] == s[max(0, i - 3):i + 4].max()]; u = []
        for q in sorted(c):
            if not u or q - u[-1] > .45: u.append(q)
        out += [(a, float(q)) for q in u]
    return out


def touching(ring, others):
    """Edges of ring that lie on another part."""
    e = np.roll(ring, -1, 0) - ring; L = np.maximum(np.hypot(*e.T), 1e-9); n = np.c_[e[:, 1], -e[:, 0]] / L[:, None]; t = np.linspace(.08, .92, 12); out = []
    for i in range(len(ring)):
        q = ring[i] + e[i] * t[:, None] + n[i] * .25; hit = np.zeros(len(t), bool)
        for o in others: hit |= shapely.contains_xy(Polygon(o), q[:, 0], q[:, 1])
        if hit.mean() > .5: out.append(i)
    return out


def ridge(p):
    """Highest point of a piece."""
    r = p["ring"]; X, Y = np.meshgrid(*[np.linspace(a, c, 33) for a, c in zip(r.min(0), r.max(0))]); Q = np.c_[X.ravel(), Y.ravel()]; Q = Q[shapely.contains_xy(Polygon(r).buffer(.01), Q[:, 0], Q[:, 1])]; return float(np.nanmax(height(p, Q)))


def joint(a, b):
    """Do two pitched pieces rise towards the edge between them?"""
    ga = [a["ring"][[i, (i + 1) % len(a["ring"])]] for i in a["gables"]]; gb = [b["ring"][[i, (i + 1) % len(b["ring"])]] for i in b["gables"]]
    for p in ga:
        for q in gb:
            d = p[1] - p[0]; L = np.hypot(*d); d = d / L; o = np.abs((q - p[0]) @ np.array([d[1], -d[0]])); t = np.sort((q - p[0]) @ d)
            if o.max() < .3 and min(t[1], L) - max(t[0], 0) > .5 * L: return True
    return False


def tree(ring, P, z, most=7, gain=(2.5, .033)):
    """Cut the outline into parts as long as that pays. gain: square metres times metres of error that a cut must save (fixed, per square metre)."""
    A = Polygon(ring).area; dens = max(len(z) / max(A, 1), .3)
    def leaf(r, others, quick=False):
        k = shapely.contains_xy(Polygon(r).buffer(-.25), P[:, 0], P[:, 1])
        if k.sum() < 6: return None
        i = np.flatnonzero(k); i = i[:: max(1, len(i) // (500 if quick else 1400))]; q = fit(r, P[i], z[i], touching(r, others), quick); q["ring"] = r; q["n"] = Polygon(r).area; return q
    first = leaf(ring, [])
    if first is None: return []
    L = [first]; memo = {}
    while len(L) < most:
        best = None
        for j, p in enumerate(L):
            key = p["ring"].tobytes()
            if key not in memo:
                memo[key] = None
                if p["n"] > 20 and p["err"] * p["n"] > gain[0]:
                    k = shapely.contains_xy(Polygon(p["ring"]), P[:, 0], P[:, 1]); oth = [q["ring"] for q in L if q is not p]; c = []
                    for a, v in cuts(p["ring"], P[k], z[k]):
                        s = split(p["ring"], a, v)
                        if not s: continue
                        f = [leaf(r, oth + [o for o in s if o is not r], True) for r in s]
                        if None not in f: c.append((sum(q["err"] * q["n"] for q in f), a, v))
                    c.sort()
                    for _, a, v in c[:3]:
                        s = split(p["ring"], a, v); f = [leaf(r, oth + [o for o in s if o is not r]) for r in s]; e = sum(q["err"] * q["n"] for q in f)
                        if memo[key] is None or e < memo[key][0]: memo[key] = (e, f)
            m = memo[key]
            if m:
                g = p["err"] * p["n"] - m[0] - gain[0] - gain[1] * p["n"]
                if g > 0 and (best is None or g > best[0]): best = (g, j, m[1])
        if not best: break
        L[best[1]:best[1] + 1] = best[2]
    # what one roof explains as well as two belongs together (cuts along a ridge, flat neighbours at the same height)
    done = False; tried = set()
    while not done and len(L) > 1:
        done = True
        for i in range(len(L)):
            for j in range(i + 1, len(L)):
                a, b = L[i], L[j]; key = (a["ring"].tobytes(), b["ring"].tobytes())
                if key in tried: continue
                tried.add(key); g = Polygon(a["ring"]).buffer(.03, join_style="mitre").union(Polygon(b["ring"]).buffer(.03, join_style="mitre")).buffer(-.03, join_style="mitre")
                if g.geom_type != "Polygon" or any(Polygon(h).area > .5 for h in g.interiors): continue
                r = tidy(np.array(g.exterior.coords), .1); w = leaf(r, [q["ring"] for q in L if q is not a and q is not b])
                half = a["kind"] == b["kind"] == "pitched" and joint(a, b)  # two lean-to halves of one saddle roof: only a big step in height is worth a wall between them
                if w and w["err"] * w["n"] < a["err"] * a["n"] + b["err"] * b["n"] + (.6 * gain[0] + .3 * gain[1] * w["n"]) * (6 if half and abs(a["z"] - b["z"]) < 1.2 else 1): L = [q for q in L if q is not a and q is not b] + [w]; done = False; break
            if not done: break
    return L


# ---------------------------------------------------------------------------------------------- a building
def frame(F, heading=None):
    """Origin and angle of the building frame; the front faces -y. heading: compass direction of the main entrance."""
    a = survey.main_angle(F); want = 180 - heading if heading is not None else a; k = round((want - a) / 90); a = (a + 90 * k + 180) % 360 - 180; c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); R = np.array([[c, s], [-s, c]]); q = F @ R.T; return np.round(q.min(0) @ R, 2), round(float(a), 2)


def points(ring_campus, ground):
    """Roof points of the 2018 lidar over an outline: building returns, or unclassified ones where the classification missed the house."""
    X, C = survey._lidar(); lo, hi = ring_campus.min(0) - 3, ring_campus.max(0) + 3; k = np.flatnonzero((X[:, 0] > lo[0]) & (X[:, 0] < hi[0]) & (X[:, 1] > lo[1]) & (X[:, 1] < hi[1])); P, c = X[k].astype(float) - [0, 0, survey.BASE], C[k]; A = Polygon(ring_campus).area
    k = shapely.contains_xy(Polygon(ring_campus).buffer(1.2), P[:, 0], P[:, 1]) & (P[:, 2] > ground + 1.9); P, c = P[k], c[k]
    return (P[c == 6], "lidar 2018") if (c == 6).sum() > .8 * A else (P[np.isin(c, (1, 6))], "lidar 2018, unclassified") if np.isin(c, (1, 6)).sum() > 1.0 * A else (P[:0], None)


def planar(P, k=9, tol=.10):
    """Points on a smooth surface: everything but leaves, wires and masts."""
    from scipy.spatial import cKDTree
    if len(P) < 3 * k: return np.ones(len(P), bool)
    q = P[cKDTree(P).query(P, k)[1]]; q = q - q.mean(1, keepdims=True); w = np.linalg.eigvalsh(np.einsum("nki,nkj->nij", q, q) / k); return np.sqrt(np.maximum(w[:, 0], 0)) < tol


def without(r, fronts):
    """Outline without its porticos. fronts: list of dict(x0, x1, y): a portico between x0 and x1 with its front near y. Returns the ring and, per portico, the piece of outline in front of the walls (or None:
    it runs along the whole front, under the main roof)."""
    got = []; W = np.ptp(r[:, 0])
    for q in fronts:
        g = Polygon(r); e = np.roll(r, -1, 0) - r; hor = np.flatnonzero((np.abs(e[:, 1]) < .1) & (e[:, 0] > 1.0)); ov = [min(r[i, 0] + e[i, 0], q["x1"]) - max(r[i, 0], q["x0"]) for i in hor]; mine = [i for i, o in zip(hor, ov) if o > .45 * (q["x1"] - q["x0"])]
        if not mine or q["x1"] - q["x0"] > .85 * W: got.append(None); continue
        m = min(mine, key=lambda i: r[i, 1]); yf = float(r[m, 1]); y = [float(r[i, 1]) for i in hor if i != m and .8 < r[i, 1] - yf < 5.5 and (r[i, 0] < r[m, 0] + .2 or r[i, 0] > r[m, 0] + e[m, 0] - .2)]
        if not y: got.append(None); continue
        a = g.intersection(box(r[m, 0] - .3, yf - 1, r[m, 0] + e[m, 0] + .3, min(y))); a = max(getattr(a, "geoms", [a]), key=lambda h: h.area)
        if a.is_empty or a.area < 2: got.append(None); continue
        b = g.difference(a.buffer(.02, join_style="mitre")); b = max(getattr(b, "geoms", [b]), key=lambda h: h.area).buffer(.02, join_style="mitre"); r = square(tidy(np.array(b.exterior.coords), .5)); got.append(tuple(round(v, 2) for v in a.bounds))
    return r, got


SIDES = dict(F=0, R=1, B=2, L=3)


def given(pieces, q, z):
    """Roof pieces whose plan somebody has read off the pictures: dict(box=[x0, y0, x1, y1] or ring, kind flat|hip|gable, gables="LR" or edge numbers; optional z, pitch, deck and whatever the generator
    may want to know). What is missing is fitted to the lidar."""
    out = []
    for c in pieces:
        r = np.array([(c["box"][0], c["box"][1]), (c["box"][2], c["box"][1]), (c["box"][2], c["box"][3]), (c["box"][0], c["box"][3])] if "box" in c else c["ring"], float); r = ccw(r); g = c.get("gables", ""); g = tuple(sorted(SIDES[v] for v in g)) if isinstance(g, str) else tuple(g); kind = c.get("kind", "hip" if g == () else "gable"); k = shapely.contains_xy(Polygon(r).buffer(-.35), q[:, 0], q[:, 1]); P, h = q[k], z[k]
        for o in out:  # an earlier piece has the first right to its points
            if len(P): m = ~shapely.contains_xy(Polygon(o["ring"]), P[:, 0], P[:, 1]); P, h = P[m], h[m]
        w = dict(kind="flat" if kind == "flat" else "pitched", z=c.get("z"), pitch=float(c.get("pitch", 0)), gables=g, deck=c.get("deck"), err=float("nan"), ring=r, n=Polygon(r).area, given=c)
        if kind == "flat":
            if w["z"] is None: w["z"] = float(np.median(h)) if len(h) else 0.0
            w["err"] = loss(h - w["z"]) if len(h) else float("nan")
        else:
            T = reach(r, g, P) if len(P) > 8 else None
            if T is not None:
                if c.get("deck") is not None: m = h < c["deck"] - .15; T, h = T[m], h[m]
                if c.get("ledge"): T = np.maximum(T - c["ledge"], 0); m = T > .1; T, h = T[m], h[m]
                if w["z"] is None and not w["pitch"]: a, b = lad(T, h); w["z"], w["pitch"] = a, float(np.degrees(np.arctan(max(b, .05))))
                elif w["z"] is None: w["z"] = float(np.median(h - np.tan(np.radians(w["pitch"])) * T))
                elif not w["pitch"]: v = (h - w["z"]) / np.maximum(T, .5); w["pitch"] = float(np.degrees(np.arctan(np.median(v[T > .8]))))
                w["err"] = loss(h - w["z"] - np.tan(np.radians(w["pitch"])) * T)
            if w["z"] is None: w["z"], w["pitch"] = 0.0, w["pitch"] or 25.0
        out.append(w)
    return out


def masses(bid, heading=None, ring=None, most=None, snap=True, fronts=(), pieces=None, shift=None, tallest=None):
    """shift: campus metres by which the outline of the map has to be moved to lie under the roof of the lidar. tallest: what stands higher than this above the ground is the crown of a tree, as long as
    a third of the plan has points below it."""
    F = np.array(ring if ring is not None else survey.footprint(bid), float) + (shift or (0, 0)); o, a = frame(F, heading); S = survey.Survey(o, a, reach=float(np.ptp(F, 0).max()) + 20); g = float(survey.ground_height(F[:, 0], F[:, 1]).min()); P, src = points(F, g); r = square(S.local(F))
    if src is None:  # the roof lies under trees or is newer than the lidar: only what the table says
        L = given(pieces, np.zeros((0, 2)), np.zeros(0)) if pieces else []
        for p in L: p["cover"] = 0.0; p["inner"] = touching(p["ring"], [o_["ring"] for o_ in L if o_ is not p])
        return dict(origin=o, angle=a, parts=L, err=None, source=None, ring=r)
    if tallest:
        k = P[:, 2] < float(np.median(survey.ground_height(F[:, 0], F[:, 1]))) + tallest
        if (~k).any() and len(np.unique(np.floor(P[k, :2]), axis=0)) > .33 * Polygon(F).area: P = P[k]
    k = planar(P); P = P[k] if k.sum() > .4 * len(P) else P; q = S.local(P[:, :2]); z = P[:, 2]; bumps = []
    if snap:
        s = S.snap_outline(r, z=(g + 2.0, 200)); k = Polygon(s)
        if k.is_valid and .7 < k.area / Polygon(r).area < 1.25: r = tidy(s)
    whole = r
    if fronts:
        loc = []
        for f in fronts: c = S.local(np.array(f["at"], float)); loc.append(dict(x0=c[0] - f["w"] / 2, x1=c[0] + f["w"] / 2, y=c[1]))
        r, bumps = without(r, loc)
    q0, z0 = q, z; k = shapely.contains_xy(Polygon(r), q[:, 0], q[:, 1]); q, z = q[k], z[k]
    if len(z) > 9000: i = np.random.default_rng(1).permutation(len(z))[:9000]; q, z = q[i], z[i]
    A = Polygon(r).area; L = given(pieces, q0, z0) if pieces else tree(r, q, z, most or (6 if A < 900 else 10 if A < 3000 else 14)); e = np.concatenate([np.abs(z[k] - height(p, q[k])) for p in L if (k := shapely.contains_xy(Polygon(p["ring"]).buffer(-.2), q[:, 0], q[:, 1])).any()] or [np.zeros(1)])
    for p in L: k = shapely.contains_xy(Polygon(p["ring"]), q0[:, 0], q0[:, 1]); p["cover"] = len(np.unique(np.floor(q0[k]), axis=0)) / max(p["n"], 1)
    for p in L: p["inner"] = touching(p["ring"], [o["ring"] for o in L if o is not p])
    return dict(origin=o, angle=a, parts=L, err=(float(np.median(e)), float(np.percentile(e, 80))), source=src, ring=r, whole=whole, bumps=bumps)


# ---------------------------------------------------------------------------------------------- pictures
def picture(bid, m, size=430):
    import cv2
    r = m["ring"]; lo, hi = r.min(0) - 2, r.max(0) + 2; s = min(size / (hi - lo)[0], (size - 40) / (hi - lo)[1]); W, H = [int(v * s) for v in hi - lo]; X, Y = np.meshgrid(lo[0] + (np.arange(W) + .5) / s, hi[1] - (np.arange(H) + .5) / s); G = np.c_[X.ravel(), Y.ravel()]; S = survey.Survey(m["origin"], m["angle"], reach=float(np.ptp(r, 0).max()) + 25); g = float(np.median(survey.ground_height(*S.campus(r).T)))
    M = np.full(len(G), np.nan)
    for p in m["parts"]: k = shapely.contains_xy(Polygon(p["ring"]), X.ravel(), Y.ravel()); M[k] = np.fmax(M[k], height(p, G[k]))
    M = M.reshape(H, W); P, _ = points(S.campus(r), g); q = S.local(P[:, :2]); Z = np.full((H, W), np.nan); c, i = ((q[:, 0] - lo[0]) * s).astype(int).clip(0, W - 1), ((hi[1] - q[:, 1]) * s).astype(int).clip(0, H - 1); o = np.argsort(P[:, 2]); Z[i[o], c[o]] = P[o, 2]
    from scipy import ndimage as ndi
    no = np.isnan(Z); d, ix = ndi.distance_transform_edt(no, return_indices=True); Z = np.where(d < 1.1 * s, Z[ix[0], ix[1]], np.nan)
    def paint(A):
        B = np.nan_to_num(A, nan=g); gy, gx = np.gradient(ndi.uniform_filter(B, 3), 1 / s); sh = np.clip((-.5 * gx + .5 * gy + .8) / np.sqrt(1 + gx * gx + gy * gy), .1, 1.2); c = cv2.applyColorMap((np.clip((B - g) / 15, 0, 1) * 255).astype(np.uint8), cv2.COLORMAP_TURBO) * (.35 + .65 * sh[..., None]); c[np.isnan(A)] = 25; return c.clip(0, 255).astype(np.uint8)
    e = np.abs(Z - M); E = np.full((H, W, 3), 25, np.uint8); k = np.isfinite(e); E[k] = np.stack([np.zeros_like(e), 230 * np.clip(1 - e, 0, 1), 255 * np.clip(e / .8, 0, 1)], -1)[k]; im = [paint(Z), paint(M), E]
    for A in im[1:]:
        for n, p in enumerate(m["parts"]):
            v = np.round(np.c_[p["ring"][:, 0] - lo[0], hi[1] - p["ring"][:, 1]] * s).astype(np.int32); cv2.polylines(A, [v], True, (255, 255, 255), 1, cv2.LINE_AA); c = v.mean(0).astype(int)
            for j in p["gables"]: a, b = v[j], v[(j + 1) % len(v)]; cv2.line(A, tuple(int(t) for t in a), tuple(int(t) for t in b), (255, 0, 255), 2)
            [cv2.line(A, (int((g5 - lo[0]) * s), H - 4), (int((g5 - lo[0]) * s), H - 1), (0, 255, 255), 1) for g5 in range(int(np.ceil(lo[0] / 5)) * 5, int(hi[0]) + 1, 5)]; [cv2.line(A, (0, int((hi[1] - g5) * s)), (3, int((hi[1] - g5) * s)), (0, 255, 255), 1) for g5 in range(int(np.ceil(lo[1] / 5)) * 5, int(hi[1]) + 1, 5)]
            cv2.putText(A, f"{n} {p['z']:.1f}" + (f"/{p['pitch']:.0f}" if p["kind"] != "flat" else ""), (int(c[0]) - 18, int(c[1])), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
    out = np.zeros((size, 3 * (size + 6), 3), np.uint8)
    for n, A in enumerate(im): out[22:22 + H, n * (size + 6):n * (size + 6) + W] = A
    nm = (survey.buildings()[bid]["name"] or "").encode("ascii", "replace").decode(); cv2.putText(out, f"{bid} {nm[:30]}  {len(m['parts'])} parts, median {m['err'][0]:.2f}, p80 {m['err'][1]:.2f}  ground {g:.1f}" if m["err"] else f"{bid} {nm}: not in the lidar", (4, 15), 0, .46, (255, 255, 255), 1, cv2.LINE_AA); return out


def _job(i):
    try:
        from table import table
        i, h = (i.split("@") + [None])[:2]; q = table().get(i, {}); h = h or next((d["side"] for d in q.get("doors", []) if d.get("kind") == "main" and "side" in d), None); m = masses(i, float(h) if h else None, fronts=[q["portico"]] if q.get("portico") and not q.get("pieces") else (), pieces=q.get("pieces"), shift=q.get("shift"))
        if m.get("bumps"): print(i, "portico", m["bumps"])
        return i, m, picture(i, m) if m["parts"] else None
    except Exception as e: import traceback; traceback.print_exc(); return i, None, None


if __name__ == "__main__":
    import cv2, time
    from multiprocessing import Pool
    ids = [a for a in sys.argv[1:] if "/" in a and not a.startswith("--") and not a.endswith(".jpg")]; out = sys.argv[sys.argv.index("--sheet") + 1] if "--sheet" in sys.argv else os.path.join(ROOT, ".cache", "shots", "masses.jpg"); t = time.time()
    with Pool(min(8, len(ids))) as p: R = p.map(_job, ids, chunksize=1)
    T = [im for _, m, im in R if im is not None]
    for i, m, _ in R: print(i, None if m is None else (m["source"], m["err"] and [round(v, 2) for v in m["err"]], [(q["kind"], round(q["z"], 2), round(q["pitch"]), q["gables"], q["deck"] and round(q["deck"], 1)) for q in m["parts"]]))
    cols = 2; T += [np.zeros_like(T[0])] * (-len(T) % cols); cv2.imwrite(out, np.vstack([np.hstack(T[k:k + cols]) for k in range(0, len(T), cols)]), [1, 88]); print(f"{time.time() - t:.1f} s", out)
