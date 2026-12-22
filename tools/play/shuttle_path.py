"""The way of the campus shuttle: public/assets/play/shuttle.bin

Two closed lines through the lanes the traffic uses (tools/props/roads.py, from OpenStreetMap, ODbL), made drivable for a bus of 10.7 m:
the path is that of the middle of the front axle; its curvature is continuous and never tighter than the steering allows, and the whole
body, front and rear overhang included, stays off the kerbs of the surveyed roads (.cache/ground/final.pkl).

    .cache/tools/venv/Scripts/python.exe -I -X utf8 tools/play/shuttle_path.py [--plot folder]

File: u32 length of a JSON header (padded to 4 bytes), then for every line x and z of its points (float32, metres, world frame: X east, Z south),
one point per metre, the last one joined to the first.  Header: {v, lines: [{id, n, step, len, limit: [[from, m/s]…], stops, rules, cross}]};
all stations in metres along the line, of the front axle where a stop is meant, of the painted line where a rule is meant.  A rule is [station, kind: 1 stop
sign, 2 traffic light, 3 the bus reaches into other lanes, group of the light, whether others cross, metres until it is out of their way].
"""
import argparse, gzip, heapq, json, pickle, struct
from pathlib import Path
import cv2, numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu
from shapely.geometry import LineString, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "public/assets/play/shuttle.bin"
# the vehicle (tools/props/vehicles.py, "bus"), metres
BASE, FRONT, REAR, HALF, TRACK, DOOR = 5.60, 2.15, 2.95, 1.295, 1.27, 1.15        # wheelbase, overhangs, half widths of body and tyres, front door ahead of the front axle
KMAX = 0.117                                                                       # curvature of the front axle's path, 41 degrees of lock: the corner of the bumper turns in 10.9 m, as a bus of this length does
WHEEL = .02                                                                        # change of it from one metre to the next
CAR = (2.35, .93)                                                                  # half a car
# what stands on the road beside the lanes, x, y north, radius: parked cars, a pylon of the power line
STAND = [(-252., -190.97, .95), (-210.17, -231.83, .95), (-37.17, -287.52, .55)]
STEP = 1.0

# lanes on the way (indices of places.bin.gz are found by place, so that a new build of the lanes does no harm): x, y north, heading, lane from the kerb
LINES = {
    "a": [(-76, -278, 285, 0), (-272, -159, 320, 0), (-375, 376, 337, 0), (-150, 464, 92, 0), (225, 485, 90, 0), (290, 370, 178, 0), (290, 254, 270, 0), (236, 262, None, 0), (290, 252, 90, 0),
          (306, 300, 0, 1), (308, 364, 0, 0), (290, 470, 350, 1), (275, 515, 340, 1), (120, 540, 270, 0), (-67, 569, 296, 0), (-71, 697, 27, 0), (0, 810, 40, 0), (100, 780, 140, 0), (220, 620, 150, 0),
          (268, 515, 165, 0), (290, 370, 178, 0), (302, 190, 180, 0), (303, -18, 180, 0), (305, -100, 180, 0), (298, -195, 200, 0), (100, -262, 262, 0)],
    "b": [(100, -252, 82, 1), (311, -100, 0, 0), (310, -18, 0, 0), (313, 190, 0, 0), (308, 364, 0, 0), (276, 515, 340, 0), (225, 630, 330, 0), (150, 740, 325, 0), (100, 800, 325, 1), (0, 806, 215, 1), (-75, 690, 210, 0),
          (-60, 565, 120, 0), (120, 535, 90, 0), (235, 531, 90, 0), (268, 515, 165, 0), (225, 490, 270, 0), (80, 484, 270, 0), (-170, 466, 270, 0), (-380, 377, 158, 0), (-302, 190, 180, 0), (-277, -159, 142, 0), (-92, -283.6, 90, 0)],
}
# lanes that meet but are not joined in the file: the eastern way out of the roundabout
LINKS = [((-112, -287.5, 75, 0), (-92, -283.6, 90, 0))]
# stops: name, the sign that stands there, the line that serves it
STOPS = [("Village", "校门口", -79.0, -275.0, "a"), ("Woodruff Circle", "伍德拉夫环岛", 214.4, 269.8, "a"), ("Egleston", "埃格尔斯顿", 313.6, 365.6, "a"), ("Woodruff Administration", "伍德拉夫行政楼", 304.6, 430.0, "a"),
         ("Nursing School", "护理学院", 62.3, 827.5, "a"), ("1525 Clifton", "克利夫顿路1525号", 99.5, 778.2, "a"), ("Gatewood Road", "盖特伍德路", 168.1, 706.3, "a"), ("Clifton Road at Woodruff Circle", "克利夫顿路·伍德拉夫环岛", 292.8, 287.2, "a"),
         ("Emory University Hospital", "埃默里大学医院", 299.4, 131.7, "a"), ("Fishburne Drive", "菲什伯恩路", 296.5, -26.1, "a"), ("Gambrell Hall", "甘布雷尔楼", 302.3, -131.7, "a"),
         ("The Emory Clinic", "埃默里诊所", 316.2, 163.9, "b"), ("Gatewood Road, northbound", "盖特伍德路（北行）", 203.2, 682.0, "b")]


# ---------------------------------------------------------------- lanes
def load():
    b = gzip.open(ROOT / "public/assets/props/places.bin.gz").read(); n = struct.unpack("<I", b[:4])[0]; h = json.loads(b[4:4 + n]); R = h["road"]; T = {"i4": np.int32, "i2": np.int16, "u2": np.uint16, "u1": np.uint8}
    pl = {name: np.frombuffer(b, T[t], c, 4 + n + off) for name, t, off, c in h["planes"]}; P = pl["lane"].reshape(-1, 2) / 100 * [1, -1]; o = 0; lanes = []
    for i, c in enumerate(R["n"]):
        p = P[o:o + c]; o += c; s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        lanes.append(dict(i=i, p=p, s=s, len=float(s[-1]), **{k: R[k][i] for k in ("kind", "rank", "lane", "v", "g", "r", "cross", "hit")}, next=[a[0] for a in R["next"][i]]))
    return lanes


def unit(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
def way(l, k): p = l["p"]; return unit(p[min(k + 1, len(p) - 1)] - p[max(k - 1, 0)])


class Net:
    def __init__(net, lanes):
        net.L = lanes; net.S = [l for l in lanes if l["kind"] == 0]; net.side = {}
        for a in net.S:                                                              # lanes side by side, for changing over
            if a["len"] < 20: continue
            k = len(a["p"]) // 2
            for b in net.S:
                if a is b or abs(a["lane"] - b["lane"]) != 1: continue
                D = np.hypot(*(b["p"] - a["p"][k]).T); m = int(D.argmin())
                if 2.2 < D[m] < 4.6 and way(a, k) @ way(b, m) > .97 and all(np.hypot(*(a["p"][e] - b["p"][e])) < 12 for e in (0, -1)): net.side.setdefault(a["i"], []).append(b["i"])

        for a, b in LINKS: i, j = net.at(*a), net.at(*b); lanes[i]["next"] = lanes[i]["next"] or [j]

    def at(net, x, y, hd, lane):
        best = (1e9, None)
        for l in net.S:
            D = np.hypot(*(l["p"] - [x, y]).T); k = int(D.argmin())
            if (hd is not None and way(l, k) @ [np.sin(np.radians(hd)), np.cos(np.radians(hd))] < .7) or l["lane"] != lane: continue
            best = min(best, (float(D[k]), l["i"]))
        if best[0] > 45: raise SystemExit(f"no lane at {x}, {y}")
        return best[1]

    def route(net, a, b):
        Q = [(0., a, None)]; seen = {}
        while Q:
            c, i, fr = heapq.heappop(Q)
            if i in seen: continue
            seen[i] = fr
            if i == b: break
            for j in net.L[i]["next"]: heapq.heappush(Q, (c + net.L[i]["len"], j, i))
            for j in net.side.get(i, []): heapq.heappush(Q, (c + 40, j, i))
        if b not in seen: raise SystemExit(f"no way from lane {a} to {b}")
        o = [b]
        while seen[o[-1]] is not None: o.append(seen[o[-1]])
        return o[::-1]

    def line(net, via):
        ids = [net.at(*v) for v in via]; o = []
        for a, b in zip(ids, ids[1:] + ids[:1]):
            if a != b: o += net.route(a, b)[:-1]
        return o


# ---------------------------------------------------------------- from lanes to one line of points
def compose(net, ids, stops):
    """Raw points with what is known of them: [x, y, limit], rules at the ends of lanes, crossings, stops. A change of lane takes up to 50 m, behind the last stop and well before the junction."""
    L = net.L; pts, rules, cross, at = [], [], [], []; n = len(ids); start = 0.; k0 = next(k for k in range(n) if ids[k] not in net.side.get(ids[k - 1], [])); ids = ids[k0:] + ids[:k0]
    here = lambda l, x, y: (lambda D: (float(D.min()), float(l["s"][int(D.argmin())])))(np.hypot(*(l["p"] - [x, y]).T))
    for k, i in enumerate(ids):
        l = L[i]; nxt = ids[(k + 1) % n]; swap = nxt in net.side.get(i, []) and nxt not in l["next"]; mine = []
        if l["kind"] == 0 and l["lane"] == 0:
            for q in stops:
                d, s = here(l, q[2], q[3])
                if d < 12 and s >= start - 1 and 2 < s < l["len"] + 6: at[:] = [a for a in at if a[1] != q[0]]; mine.append((s, q))   # a street driven twice: the second time
        end = l["len"]
        if swap:
            m = L[nxt]; last = max([s for s, _ in mine], default=start) ; b0 = last + (12 if mine else 4); wide = min(50., max(28., (l["len"] - b0) * .7)); end = min(b0, l["len"] - wide - 2)
        grid = np.arange(start, end, .5); grid = grid if len(grid) else np.array([start])
        left = l["len"] - grid; p = np.c_[np.interp(grid, l["s"], l["p"][:, 0]), np.interp(grid, l["s"], l["p"][:, 1]), np.full(len(grid), l["v"]), (l["kind"] == 0) & (left > 6) & (left < 45) & (grid > 24)]; base = len(pts); pts += p.tolist()
        idx = lambda s: base + int(round((s - start) * 2))
        for s, q in mine: at.append((idx(min(s, end)), q[0]))
        for s in l["cross"]:
            if start <= s <= end: cross.append(idx(s))
        if swap:
            u = np.arange(0, wide, .5) / wide; w = u * u * u * (10 - 15 * u + 6 * u * u); a = np.c_[np.interp(end + u * wide, l["s"], l["p"][:, 0]), np.interp(end + u * wide, l["s"], l["p"][:, 1])]
            _, s0 = here(m, *a[0]); _, s1 = here(m, *a[-1]); b = np.c_[np.interp(s0 + u * (s1 - s0), m["s"], m["p"][:, 0]), np.interp(s0 + u * (s1 - s0), m["s"], m["p"][:, 1])]; pts += np.c_[a * (1 - w[:, None]) + b * w[:, None], np.full(len(u), l["v"]), np.zeros(len(u))].tolist(); start = s1 + .5
        else:
            start = 0.
            if l["kind"] == 0 and l["r"]: turn = L[nxt]; rules.append((len(pts) - 1, l["r"], l["g"], len(turn["hit"]) > 0, turn["len"]))
    return np.array(pts), rules, cross, at


def resample(pts, step, marks):
    q = np.vstack([pts[:, :2], pts[:1, :2]]); keep = np.r_[True, np.hypot(*np.diff(q, axis=0).T) > 1e-6]; s = np.cumsum(np.r_[0, np.hypot(*np.diff(q, axis=0).T)]); n = int(round(s[-1] / step)); g = np.arange(n) * s[-1] / n
    p = np.c_[np.interp(g, s[keep], q[keep, 0]), np.interp(g, s[keep], q[keep, 1])]; k = np.minimum(np.searchsorted(s, g, "right") - 1, len(pts) - 1); return p, pts[k, 2], pts[k, 3] > 0, [int(round(s[m] / s[-1] * n)) % n for m in marks]


# ---------------------------------------------------------------- the ground it may use
class Kerbs:
    """Distance to the nearest kerb on a grid of 20 cm: positive on the road."""
    def __init__(k, road, b, r=.2):
        k.r = r; k.x0, k.y0 = b[0], b[1]; w, h = int((b[2] - b[0]) / r) + 1, int((b[3] - b[1]) / r) + 1; m = np.zeros((h, w), np.uint8); road = road.intersection(box(*b)); S = 16
        P = lambda c: np.round((np.asarray(c)[:, :2] - [k.x0, k.y0]) / r * S).astype(np.int32)
        for g in getattr(road, "geoms", [road]):
            if g.geom_type != "Polygon": continue
            cv2.fillPoly(m, [P(g.exterior.coords)], 1, cv2.LINE_8, 4)
            for q in g.interiors:
                if abs(q.envelope.area) > .6: cv2.fillPoly(m, [P(q.coords)], 0, cv2.LINE_8, 4)
        q = int(round(1.2 / r)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * q + 1, 2 * q + 1)))   # slits between the pieces of the survey
        k.m = m; k.d = ((cv2.distanceTransform(m, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)) * r).astype(np.float32)
        k.o = np.full_like(k.d, 9.)
    def __call__(k, p, f=None): u = ((np.asarray(p) - [k.x0, k.y0]) / k.r).astype(np.float32); return cv2.remap(k.d if f is None else f, u[..., 0].reshape(-1, 1), u[..., 1].reshape(-1, 1), cv2.INTER_LINEAR, borderValue=-9).reshape(u.shape[:-1])
    def out(k, p, e=.4, f=None): X, Y = np.array([e, 0]), np.array([0, e]); return unit(np.stack([k(p + X, f) - k(p - X, f), k(p + Y, f) - k(p - Y, f)], -1))   # toward the middle of the road
    def others(k, lanes):
        """Distance to the cars on lanes that are not the bus's own."""
        m = np.zeros_like(k.m)
        for p in lanes: cv2.polylines(m, [np.round((p - [k.x0, k.y0]) / k.r * 16).astype(np.int32)], False, 1, int(round(2 * CAR[1] / k.r)), cv2.LINE_8, 4)
        k.o = (cv2.distanceTransform(1 - m, cv2.DIST_L2, 5) * k.r).astype(np.float32) - (cv2.distanceTransform(m, cv2.DIST_L2, 5) * k.r).astype(np.float32)


# ---------------------------------------------------------------- a way a bus can drive
def follow(p, laps=2):
    """Heading of the body when the middle of the front axle runs along p: the rear axle is drawn behind it."""
    n = len(p); t = np.roll(p, -1, 0) - np.roll(p, 1, 0); psi = np.unwrap(np.arctan2(t[:, 1], t[:, 0])); turn = np.arctan2(np.sin(psi[0] - psi[-1]), np.cos(psi[0] - psi[-1])); ds = np.hypot(*(np.roll(p, -1, 0) - p).T); th = psi[0]; o = np.zeros(n)
    for lap in range(laps):
        for i in range(n):
            o[i] = th
            for _ in range(4): a = psi[i]; th += np.sin(a - th) * ds[i] / 4 / BASE
        th += 0
    return o, psi


def curvature(p):
    a, b = p - np.roll(p, 1, 0), np.roll(p, -1, 0) - p; return np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1)) / ((np.hypot(*a.T) + np.hypot(*b.T)) / 2)


# where the body could touch: metres ahead of the rear axle, to the left, room it needs, and how far back along the way the wheel has to be turned to move it
CORNERS = [(BASE + FRONT, HALF, .20, 0), (BASE + FRONT, -HALF, .20, 0), (BASE + 1.2, HALF, .22, 0), (BASE + 1.2, -HALF, .22, 0), (BASE, HALF, .22, 0), (BASE, -HALF, .22, 0), (BASE / 2, HALF, .22, 3), (BASE / 2, -HALF, .22, 3), (0, HALF, .22, 5), (0, -HALF, .22, 5), (-REAR, HALF, .12, 7), (-REAR, -HALF, .12, 7)]


def meets(r, lanes):
    """Lanes the bus drives itself, but at another time: the stations that pass beside each of them in the other direction, and its line."""
    n = len(r); t = unit(np.roll(r, -2, 0) - np.roll(r, 2, 0)); o = []
    for l in lanes:
        q = np.arange(0, l["len"] + .01, .25); p = np.c_[np.interp(q, l["s"], l["p"][:, 0]), np.interp(q, l["s"], l["p"][:, 1])]; f = unit(np.roll(p, -1, 0) - p); f[-1] = f[-2]; near = np.flatnonzero((np.abs(r - p.mean(0)).max(1) < l["len"] / 2 + 12)); D = np.hypot(r[near, None, 0] - p[None, :, 0], r[near, None, 1] - p[None, :, 1]); j = D.argmin(1); d = D[np.arange(len(near)), j]; same = (t[near] * f[j]).sum(1)
        own = near[(d < 1.3) & (same > .8)]; i = near[(d < 8) & (same < -.6)]
        if len(own) and len(i): i = i[np.abs((i[:, None] - own[None] + n // 2) % n - n // 2).min(1) > 30]
        if len(i): o.append((i, p, own, l["i"]))
    return o


def smooth(r, kerbs, stops_w, queue, tell, foreign=(), rounds=220):
    """Least squares: near the lanes, with as little change of curvature as possible; loosely on the open street, closely where it bends. Where a corner of the bus would touch a kerb it is pushed off it, and where the bend is too tight, bending costs more, until all is well."""
    n = len(r); I = sp.identity(n, format="csr"); roll = lambda k: sp.csr_matrix((np.ones(n), (np.arange(n), (np.arange(n) + k) % n)), (n, n)); D3 = roll(2) - 3 * roll(1) + 3 * I - roll(-1); D2 = roll(1) - 2 * I + roll(-1); A = 60. * (D3.T @ D3)
    gauss = lambda a, sd: (lambda k: np.convolve(np.r_[a[-60:], a, a[:60]], k / k.sum(), "same")[60:-60])(np.exp(-.5 * (np.arange(-60, 61) / sd) ** 2))
    # an S in the lanes is driven straight, a corner is not
    t = np.roll(r, -14, 0) - np.roll(r, -4, 0); u = np.roll(r, 4, 0) - np.roll(r, 14, 0); turn = np.abs(np.arctan2(u[:, 0] * t[:, 1] - u[:, 1] * t[:, 0], (u * t).sum(1))); w = 10 ** gauss(np.where(turn > .42, 0., -3.3), 5.); w = np.maximum(w, stops_w); firm = np.where(queue, .02, 0.); w = np.maximum(w, firm); beta = np.zeros(n); gamma = np.zeros(n); hold = np.zeros(n); T = r.copy(); G = np.exp(-.5 * (np.arange(-9, 10) / 3.) ** 2)
    for it in range(rounds):
        K = sp.diags(w + hold) + A + D2.T @ sp.diags(beta) @ D2 + D3.T @ sp.diags(gamma) @ D3; p = splu(K.tocsc()).solve(w[:, None] * r + hold[:, None] * T); th, _ = follow(p, 2 if it == 0 else 1); f, s = np.c_[np.cos(th), np.sin(th)], np.c_[-np.sin(th), np.cos(th)]; push = np.zeros_like(p); need = np.zeros(n); worst = 9.; rear = p - f * BASE; soft = np.zeros_like(p); wish = np.zeros(n)
        for a, b, gap, lag in CORNERS:
            c = rear + f * a + s * b; d = kerbs(c) - gap; worst = min(worst, float(d.min())); hit = np.flatnonzero(d < 0)
            for i in hit:
                e = kerbs.out(c[i]) * min(-d[i], .4)
                for j in range(-9, 10):
                    q = (i - lag + j) % n; g = G[j + 9]
                    if g * -d[i] > need[q]: need[q] = g * -d[i]; push[q] = e * g
            d = kerbs(c, kerbs.o) - .06
            for i in np.flatnonzero(d < 0):                                          # into the way of others only where there is no other way
                e = kerbs.out(c[i], .4, kerbs.o) * min(-d[i], .4)
                for j in range(-9, 10):
                    q = (i - lag + j) % n; g = G[j + 9]
                    if g * -d[i] > wish[q]: wish[q] = g * -d[i]; soft[q] = e * g
            for idx, line, *_ in foreign:
                D = c[idx][:, None] - line[None]; q0 = np.hypot(*D.transpose(2, 0, 1)); j0 = q0.argmin(1); d0 = q0[np.arange(len(idx)), j0] - CAR[1] - .1
                for a0 in np.flatnonzero(d0 < 0):
                    e = unit(D[a0, j0[a0]]) * min(-d0[a0], .4)
                    for j in range(-9, 10):
                        q = (idx[a0] - lag + j) % n; g = G[j + 9]
                        if g * -d0[a0] > wish[q]: wish[q] = g * -d0[a0]; soft[q] = e * g
        k = curvature(p); tight = np.abs(k) > KMAX * .97; mild = (need < .004) & (wish > .01) & (np.abs(k) < KMAX * .9); push[mild] = soft[mild] * .5; busy = (need > .004) | mild; hold *= .97; hold[busy] = np.maximum(hold[busy], np.minimum(hold[busy] * 1.25 + .02, 4.)); T = np.where(busy[:, None], p + push * 1.3, np.where(hold[:, None] > .01, T, p))
        if it > 25: loose = np.convolve(np.r_[tight[-14:] | (need[-14:] > .05), tight | (need > .05), tight[:14] | (need[:14] > .05)], np.ones(29), "same")[14:-14] > 0; w[loose] = np.maximum(w[loose] * .93, np.minimum(w[loose], np.maximum(firm[loose], 1.5e-3)))   # the lanes themselves are too narrow for it
        beta *= .995; beta[tight] += 60 * (np.abs(k[tight]) / KMAX) ** 2; dk = np.abs(np.roll(k, -1) - k); quick = dk > WHEEL; gamma *= .99; gamma[quick] += 90 * (dk[quick] / WHEEL) ** 2; gamma = np.maximum(gamma, .5 * np.maximum(np.roll(gamma, 1), np.roll(gamma, -1)))   # the wheel is turned by hand
        if it > 90 and worst > -.03 and not (np.abs(k) > KMAX * 1.01).any() and dk.max() < WHEEL * 1.15: break
    for i in np.flatnonzero(np.abs(k) > KMAX * 1.04)[:1].tolist() + [int(j) for a, b, gap, _ in CORNERS for j in np.flatnonzero(kerbs(p - f * BASE + f * a + s * b) < 0.02)[:1]][:3]: tell(f"    look at {p[i].round(1).tolist()}, {i} m")
    tell(f"  {it + 1} rounds, room to the kerbs {worst + .2:.2f} m, tightest bend {1 / np.abs(k).max():.1f} m, farthest from the lane {np.hypot(*(p - r).T).max():.2f} m"); return p, th


def narrow(P, th, net, mine, foreign):
    """Where the body reaches into the way of cars on other lanes, wherever they may be there: how deep at each point, and the stretches with where he has to wait before each of them."""
    def cars(l, lo=4.4):
        s = np.arange(min(lo, l["len"]), l["len"] + .01, .7); at = lambda q: np.c_[np.interp(q, l["s"], l["p"][:, 0]), np.interp(q, l["s"], l["p"][:, 1])]; f = unit(at(s) - at(np.maximum(s - 2.7, 0)) + 1e-9); return np.c_[at(s) - f * 1.4, f, np.full(len(s), l["i"])]
    f = np.c_[np.cos(th), np.sin(th)]; mid = P + f * (FRONT - (BASE + FRONT + REAR) / 2); H, W = (BASE + FRONT + REAR) / 2, HALF; h, w = CAR; cross = lambda a, b: np.abs(a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]); m = len(P); N = foreign[0][4] if foreign else 1
    away = {}                                                                        # a lane of his own is somebody else's when he is not on it
    for idx, _, own, l, _ in foreign: a = away.setdefault(l, np.zeros(m, bool)); k = np.unique(np.round(np.asarray(idx) * m / N).astype(int) % m); [a.__setitem__((k + j) % m, True) for j in range(-6, 7)]
    def deep(i, Q, same=.6):
        d = Q[:, :2] - mid[i % m]; near = (np.abs(d).max(1) < 9.5) & (Q[:, 2:4] @ f[i % m] < same); near[near] = [l not in mine or (l in away and away[l][i % m]) for l in Q[near, 4].astype(int)]; d = d[near]; g = Q[near, 2:4]
        if not len(d): return -9., set()
        c, s = np.abs(g @ f[i % m]), cross(g, f[i % m]); o = np.min([H + h * c + w * s - np.abs(d @ f[i % m]), W + h * s + w * c - cross(d, f[i % m]), h + H * c + W * s - np.abs((d * g).sum(1)), w + H * s + W * c - cross(d, g)], 0); return float(o.max()), set(Q[near][o > -.08, 4].astype(int))
    Q = np.vstack([cars(l) for l in net.S if l["i"] not in mine or l["i"] in away]); D = [deep(i, Q) for i in range(m)]; zones = []
    for i in range(m):
        if D[i][0] > -.08:
            if zones and i - zones[-1][1] < 7: zones[-1][1] = i; zones[-1][2] |= D[i][1]; zones[-1][3] = max(zones[-1][3], D[i][0])
            else: zones.append([i, i, set(D[i][1]), D[i][0]])
    for z in zones:                                                                  # waiting there he must not stand in the way of those he waits for
        on = [j for i in z[2] for j in net.L[i]["next"]]
        if on: B = np.vstack([cars(net.L[j], 1.) for j in on]); back = [i for i in range(z[0] - 26, z[0]) if deep(i, B)[0] > -.12]; z[0] = min([z[0]] + [i for i in back if len([q for q in back if q >= i]) >= .6 * (z[0] - i)])
    return zones


def build(name, net, kerbs, plot, tell=print):
    stops = [q for q in STOPS if q[4] == name]; ids = net.line(LINES[name]); mine = set(ids) | {j for i in ids for j in net.side.get(i, [])}; kerbs.others([l["p"] for l in net.S if l["i"] not in mine]); raw, rules, cross, at = compose(net, ids, stops); missing = {q[0] for q in stops} - {a[1] for a in at}; tell(f"line {name}: {len(ids)} lanes, {len(at)} stops" + (f", without {missing}" if missing else ""))
    r, v, queue, marks = resample(raw, STEP, [a[0] for a in rules] + cross + [a[0] for a in at]); n = len(r); mr, mc, ms = marks[:len(rules)], marks[len(rules):len(rules) + len(cross)], marks[len(rules) + len(cross):]
    # at a stop: the bus stands with its front door at the sign and its flank 35 cm from the kerb
    named = {q[0]: q for q in stops}; hold = [(m, named[q]) for m, (_, q) in zip(ms, at)]
    lean = np.zeros(n); near_ = np.zeros(n); u = np.arange(n)
    for m, q in hold:
        t = np.roll(r, -8, 0)[m] - np.roll(r, 10, 0)[m]; t /= np.hypot(*t); right = np.array([t[1], -t[0]]); m = (m + int(round((np.array([q[2], q[3]]) - r[m]) @ t - DOOR))) % n; i = np.arange(m - 7, m + 3); gap = kerbs(r[i % n] + right * HALF); g = float(np.clip(np.percentile(gap, 30) - .36, -.8, 1.3)); d = np.minimum((u - m) % n, (m - u) % n); e = np.clip((34 - np.where((u - m) % n < n / 2, d + 3, d - 4)) / 26, 0, 1); lean = np.maximum(lean, 0) if False else lean + g * e * e * e * (10 - 15 * e + 6 * e * e); near_ = np.maximum(near_, np.where(d < 9, .03, 0))
    d = np.roll(r, -3, 0) - np.roll(r, 3, 0); d = unit(d); r = r + np.c_[d[:, 1], -d[:, 0]] * lean[:, None]
    foreign = [q + (n,) for q in meets(r, [net.L[i] for i in sorted(mine) if net.L[i]["kind"] == 0])]; p, th = smooth(r, kerbs, near_, queue, tell, foreign); s = np.r_[0, np.cumsum(np.hypot(*(np.roll(p, -1, 0) - p).T))]; total = float(s[-1])
    # even steps along the finished way
    m = int(round(total / STEP)); g = np.arange(m) * total / m; q = np.vstack([p, p[:1]]); from scipy.interpolate import CubicSpline
    c = CubicSpline(s, q, bc_type="periodic"); P = c(g); th, _ = follow(P); K = curvature(P); right = np.c_[np.sin(th), -np.cos(th)]; f = np.c_[np.cos(th), np.sin(th)]; S = lambda i: float(s[i % n]); tell(f"  {total:.0f} m, change of curvature at most {np.abs(np.roll(K, -1) - K).max():.4f} per metre")
    out = []
    for i, z in hold:
        near = np.array([(S(i) + j * .5) % total for j in range(-40, 41)]); front = c(near) + np.c_[np.interp(near, g, np.unwrap(th), period=None)] * 0; tt = np.interp(near, g, np.unwrap(th)); door = c(near) + DOOR * np.c_[np.cos(tt), np.sin(tt)]; k = int(np.argmin(np.hypot(*(door - [z[2], z[3]]).T))); at_ = float(near[k]); j = int(at_ / total * m) % m; gap = [float(kerbs(P[j] + f[j] * a + right[j] * HALF)) for a in (DOOR, -3.13)]
        out.append(dict(s=round(at_, 2), name=[z[0], z[1]], sign=[z[2], -z[3]])); tell(f"  stop {z[0]:32s} at {at_:6.0f} m, sign {np.hypot(*(door[k] - [z[2], z[3]])):.1f} m from the door, kerb {gap[0]:.2f} and {gap[1]:.2f} m from the doors, bend {K[j]:+.3f}")
    marks_ = [[S(i), int(a[1]), int(a[2]), int(a[3]), float(a[4])] for i, a in zip(mr, rules)]; 
    for q0, q1, who, d in narrow(P, th, net, mine, foreign):                                  # he looks before he swings out: part of a junction, or a place of its own (kind 3)
        q0, q1 = q0 * total / m, q1 * total / m; own = [a for a in marks_ if -3 < (q0 - a[0] + total / 2) % total - total / 2 < a[4] + 9]; tell(f"  reaches {max(d, 0) * 100:.0f} cm into another lane at {q0:.0f} to {q1:.0f} m" + (f", part of the junction at {own[0][0]:.0f}" if own else ""))
        if own: own[0][4] = max(own[0][4], q1 - own[0][0] + 1); own[0][3] = 1
        else: marks_.append([(q0 - .6 + FRONT) % total, 3, -1, 1, q1 - q0 + 1])
    lim = []; vv = np.interp(g, s[:-1], v)
    for i in range(m):
        if not lim or abs(lim[-1][1] - v[min(n - 1, int(np.searchsorted(s, g[i], 'right') - 1))]) > .05: lim.append([round(float(g[i]), 1), float(v[min(n - 1, int(np.searchsorted(s, g[i], 'right') - 1))])])
    head = dict(id=name, n=m, len=round(total, 3), limit=lim, stops=sorted(out, key=lambda a: a["s"]), rules=[[round(a[0], 1), *a[1:4], round(a[4], 1)] for a in sorted(marks_)], cross=sorted(round(S(i), 1) for i in mc))
    if plot: picture(name, P, th, kerbs, net, head, plot, c)
    return head, P


def picture(name, P, th, kerbs, net, head, folder, c):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    K = np.abs(curvature(P)); picks = []; i = 0; m = len(P); order = np.argsort(-K)
    for i in order:
        if K[i] < .025 or len(picks) >= 12: break
        if all(np.hypot(*(P[i] - P[j])) > 45 for j in picks): picks.append(int(i))
    picks += [int(s["s"] / head["len"] * m) % m for s in head["stops"]][:12]; cols = 6; rows = -(-len(picks) // cols); fig, ax = plt.subplots(rows, cols, figsize=(cols * 4.4, rows * 4.4))
    for a, i in zip(np.ravel(ax), picks):
        x, y = P[i]; R = 27; b = [int((y - R - kerbs.y0) / kerbs.r), int((y + R - kerbs.y0) / kerbs.r), int((x - R - kerbs.x0) / kerbs.r), int((x + R - kerbs.x0) / kerbs.r)]; a.imshow(kerbs.m[b[0]:b[1], b[2]:b[3]], origin="lower", extent=(x - R, x + R, y - R, y + R), cmap="Greys", vmin=0, vmax=3)
        for l in net.L: a.plot(*l["p"].T, color="#888", lw=.5)
        for j in range(i - 40, i + 41, 3): j %= m; f = np.array([np.cos(th[j]), np.sin(th[j])]); s = np.array([-f[1], f[0]]); r = P[j] - f * BASE; q = np.array([r + f * u + s * v for u, v in ((-REAR, -HALF), (BASE + FRONT, -HALF), (BASE + FRONT, HALF), (-REAR, HALF), (-REAR, -HALF))]); a.plot(*q.T, color="#0033a0", lw=.5, alpha=.6)
        a.plot(*P.T, color="#d00", lw=1); [a.plot(q["sign"][0], -q["sign"][1], "g^", ms=7) for q in head["stops"]]; a.set_xlim(x - R, x + R); a.set_ylim(y - R, y + R); a.set_title(f"{name} {i} m  R {1 / max(K[i], 1e-3):.0f}", fontsize=8); a.set_xticks([]); a.set_yticks([])
    for a in np.ravel(ax)[len(picks):]: a.axis("off")
    fig.tight_layout(); fig.savefig(Path(folder) / f"shuttle_{name}.png", dpi=75); plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--plot"); ap.add_argument("--dry", action="store_true"); a = ap.parse_args(); net = Net(load()); road = pickle.load(open(ROOT / ".cache/ground/final.pkl", "rb"))["road"]; used = {i for q in LINES.values() for i in net.line(q)}
    road = unary_union([road] + [LineString(l["p"]).buffer(1.75 if l["kind"] == 0 else 1.35) for l in net.L if len(l["p"]) > 1 and (l["kind"] == 0 or l["i"] in used)])   # the bridge, and seams between the pieces of the survey
    from shapely.geometry import Point
    road = road.difference(unary_union([Point(x, y).buffer(r) for x, y, r in STAND])); kerbs = Kerbs(road, (-440, -440, 420, 920)); heads, blob = [], b""
    for name in LINES: h, P = build(name, net, kerbs, a.plot); heads.append(h); blob += np.ascontiguousarray(P * [1, -1], "<f4").tobytes()
    head = json.dumps(dict(v=1, step=STEP, source="OpenStreetMap contributors (ODbL)", lines=heads), ensure_ascii=False, separators=(",", ":")).encode(); head += b" " * (-(len(head)) % 4)
    if not a.dry: OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_bytes(struct.pack("<I", len(head)) + head + blob); print(OUT, OUT.stat().st_size, "bytes")
