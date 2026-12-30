"""Kerbs along every street edge: where they are and how high, from the lidar step between street and verge.

Output .cache/ground/kerbs.pkl: list of closed rings {xy [n,2] (street on the left), h [n] kerb upstand in metres (0 = flush, at crossings, drives and
unkerbed lots), on [n] whether there is a kerb and gutter at all (true also where it is lowered), ext (outer ring or hole)}.
"""
import os, pickle, time
import numpy as np, shapely
from scipy import ndimage as ndi
from shapely.geometry import LineString, Point
from gcommon import *
import edits
from ribbon import ribbon
PUBLIC = ("secondary", "tertiary", "residential", "unclassified")
# mouths of driveways that the map does not have as a drive of their own: a line across the kerb and the width of the lowered kerb (aerial of October 2025)
MOUTHS = [([(619.2, 461.8), (620.5, 469.2)], 11.6),  # Andrews Circle, service drive of the Health Sciences Research Building I
          ([(586.3, 175.0), (586.3, 169.5)], 9.6),  # Ridgewood Drive, concrete driveway beside the parking deck
          ([(528.0, -124.0), (526.2, -116.5)], 5.0),  # North Decatur Road, driveway of the houses south of it
          ([(535.5, 47.6), (546.0, 47.6)], 16.0)]  # apron before the gate of the electrical substation


def ring_stations(r, step=1.0):
    """Keep the corners of a ring and add stations on long straights."""
    c = np.asarray(r.coords)[:-1, :2]; out = []
    for a, b in zip(c, np.roll(c, -1, 0)): n = max(1, int(np.ceil(np.linalg.norm(b - a) / step))); out.append(a + (b - a) * (np.arange(n) / n)[:, None])
    return np.concatenate(out)


def thin(p, h, on, tol=.015):
    """Indices of the stations that matter: bends, changes of height, and at least one every 12 m."""
    q = np.c_[p, h * 1.5]; n = len(q); keep = np.zeros(n, bool); keep[0] = True; i = 0
    while i < n - 1:
        j = i + 1
        while j < n - 1 and on[j + 1] == on[i] and np.linalg.norm(p[j + 1] - p[i]) < 12:
            a, b = q[i], q[j + 1]; m = q[i + 1:j + 1]; t = np.clip(((m - a) @ (b - a)) / max((b - a) @ (b - a), 1e-9), 0, 1); e = np.linalg.norm(m - a - t[:, None] * (b - a), axis=1).max()
            if e > tol: break
            j += 1
        keep[j] = True; i = j
    return np.flatnonzero(keep)


def at_decks(p, under):
    """Where a street goes on as a bridge its kerbs run up to the line and end there: two extra stations on the line, and which stations carry no kerb."""
    d = shapely.contains_xy(under, p[:, 0], p[:, 1]); n = len(p); out, off = [], []
    for i in range(n):
        j = (i + 1) % n; out.append(p[i]); off.append(bool(d[i] and d[i - 1] and d[j])); v = p[j] - p[i]; l = float(np.hypot(*v))
        if d[i] and d[j] and l > .1:
            if not d[i - 1]: out.append(p[i] + v / l * .03); off.append(True)
            if not d[(j + 1) % n]: out.append(p[j] - v / l * .03); off.append(True)
    return np.array(out), np.array(off)


def teeth(p, h, least=4.0):
    """Between two lowered places less than `least` metres apart the kerb stays down: what would rise there is a tooth of a few centimetres with a ramp on both sides."""
    z = np.flatnonzero(h <= 0); m = len(p); n = 0
    if not 1 < len(z) < m: return h, 0
    h = h.copy(); S = np.r_[0, np.cumsum(np.hypot(*(np.roll(p, -1, 0) - p).T))]
    for a, b in zip(z, np.r_[z[1:], z[0] + m]):
        if b - a > 1 and (S[b] if b < m else S[m] + S[b - m]) - S[a] < least: h[np.arange(a + 1, b) % m] = 0; n += 1
    return h, n


def main():
    t0 = time.time(); F = pickle.load(open(os.path.join(WORK, "final.pkl"), "rb")); W = pickle.load(open(os.path.join(WORK, "ways_smooth.pkl"), "rb")); H = np.load(os.path.join(WORK, "heights.npz")); zR, zO = H["zR"].astype(float), H["zO"].astype(float)
    road = F["road"].simplify(.03); pub = shapely.prepare; pubr = shapely.union_all([ribbon(r["line"], r["wid"] + 2.0) for r in W if r["road"] and not r["hidden"] and r["tags"]["highway"] in PUBLIC]); shapely.prepare(pubr); home = F["home"].buffer(4); shapely.prepare(home); flush = shapely.union_all([edits.SCHOOL_TRACK.buffer(1), *[g.buffer(.3) for g in edits.CALM]]); shapely.prepare(flush); under = F["under"].buffer(.08); shapely.prepare(under); lip = shapely.union_all([g.boundary.buffer(.4) for g in edits.APRONS]); shapely.prepare(lip)
    cross = [(LineString(r["line"]), max(r["width"], 1.8)) for r in W if r["tags"].get("footway") == "crossing" and not r["hidden"] and len(r["line"]) > 1]; walk = [(LineString(r["line"]), r["width"]) for r in W if not r["road"] and r["tags"].get("footway") != "crossing" and r["tags"]["highway"] != "steps" and not r["hidden"] and len(r["line"]) > 1]; drive = [(LineString(r["line"]), r["width"]) for r in W if r["road"] and r.get("mat") == "light" and not r["hidden"] and len(r["line"]) > 1] + [(LineString(l), w) for l, w in MOUTHS]
    out = []; stat = []
    for q in getattr(road, "geoms", [road]):
        if q.area < 20: continue
        for ri, r in enumerate([q.exterior, *q.interiors]):
            p = ring_stations(r); n = len(p)
            if n < 6: continue
            if shapely.is_ccw(shapely.linearrings(np.r_[p, p[:1]])) != (ri == 0): p = p[::-1]  # street always to the left
            p, off = at_decks(p, under); n = len(p)
            d = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1); step = bilinear(zO, p[:, 0], p[:, 1], 1.0) - bilinear(zR, p[:, 0], p[:, 1], 1.0); w = np.minimum(d, np.roll(d, 1)); sm = ndi.gaussian_filter1d(np.clip(step, -.05, .3) * w, 7, mode="wrap") / np.maximum(ndi.gaussian_filter1d(w, 7, mode="wrap"), 1e-6)
            P = shapely.points(p); isp = shapely.contains(pubr, P); ho = shapely.contains(home, P); want = np.where(isp, np.clip(np.maximum(sm, .13), .13, .16), np.where(sm > .055, np.clip(sm + .03, .10, .15), 0.)); want[(ho & ~isp) | shapely.contains(flush, P)] = 0; want[shapely.contains(lip, P)] = .06  # an apron that long vehicles roll over
            on = ndi.uniform_filter1d((want > 0).astype(float), 9, mode="wrap") > .5; want = np.where(on, np.where(want > 0, want, .12), 0.)
            s = np.r_[0, np.cumsum(d)]; L = s[-1]; ringl = shapely.linearrings(np.r_[p, p[:1]]); low = np.ones(n)
            for G, pad in ((cross, .25), (walk, .15), (drive, .5)):
                T = shapely.STRtree([g for g, _ in G]); near = np.unique(T.query(shapely.buffer(ringl, 1.2)))
                for i in near:
                    g, wd = G[i]; x = g.intersection(shapely.linestrings(np.r_[p, p[:1]])) if G is not walk else None
                    if G is walk:  # a walk that ends at the kerb
                        ends = [Point(g.coords[0]), Point(g.coords[-1])]; pts = [e for e in ends if ringl.distance(e) < 1.1]
                    else: pts = [k for k in getattr(x, "geoms", [x]) if k.geom_type == "Point"]
                    for k in pts:
                        a = shapely.line_locate_point(shapely.linestrings(np.r_[p, p[:1]]), k); e = np.abs((s[:-1] - a + L / 2) % L - L / 2); low = np.minimum(low, np.clip((e - wd / 2 - pad) / 1.3, 0, 1))
            h = np.where(off, 0, want * low); on &= ~off; h = teeth(p, np.where(h < .012, 0, h))[0]; keep = thin(p, h, on); out.append(dict(xy=p[keep], h=h[keep], on=on[keep], ext=ri == 0)); stat.append((L, (d * (h > .05)).sum(), (d * (low < .5)).sum()))
    S = np.array(stat); pickle.dump(out, open(os.path.join(WORK, "kerbs.pkl"), "wb")); print("rings", len(out), "edge km", round(S[:, 0].sum() / 1e3, 1), "kerbed km", round(S[:, 1].sum() / 1e3, 1), "lowered km", round(S[:, 2].sum() / 1e3, 2), "stations", sum(len(o["h"]) for o in out), round(time.time() - t0, 1), "s")


if __name__ == "__main__": main()
