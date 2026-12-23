"""Street network from the smoothed OpenStreetMap ways: junctions, the streets between them, and the lanes the traffic of the campus drives on.

Used by place.py (signals need the arms of a junction) and pack_places.py (lanes). Right-hand traffic, campus metres."""
import math, os, pickle
from collections import defaultdict
import numpy as np
from shapely.geometry import LineString, Point

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RANK = {"secondary": 5, "secondary_link": 4, "tertiary": 4, "tertiary_link": 3, "residential": 3, "unclassified": 2, "living_street": 1, "service": 0}
SERVICE = {"Michael Street Northeast", "Gatewood Road Northeast", "Woodruff Circle", "Pierce Drive Northeast", "Means Drive"}      # named service roads that carry through traffic
SPEED = {5: 14.0, 4: 11.6, 3: 10.2, 2: 7.5, 1: 5.0, 0: 7.0}                      # metres per second wished for on a free street
head = lambda d: float(np.degrees(np.arctan2(d[0], d[1])) % 360)
diff = lambda a, b: abs((a - b + 180) % 360 - 180)


def closed(t):
    """Ways without traffic: closed to cars, or the paved court at the end of a private drive behind its bollards."""
    return "no" in (t.get("access"), t.get("motor_vehicle"), t.get("vehicle")) or t["highway"] == "living_street" or t["highway"] == "unclassified" and t.get("access") in ("private", "permissive")


def cum(p): return np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
def at(p, s, l=None):
    l = cum(p) if l is None else l; s = np.clip(s, 0, l[-1]); return np.stack([np.interp(s, l, p[:, 0]), np.interp(s, l, p[:, 1])], -1)
def part(p, a, b, step=3.):
    """The piece of a line between stations a and b, evenly resampled."""
    l = cum(p); n = max(2, int(math.ceil((b - a) / step)) + 1); return at(p, np.linspace(a, b, n), l)
def shift(p, o):
    """Parallel line, o metres to the right (number or one value per point)."""
    t = np.gradient(p, axis=0); t /= np.maximum(np.hypot(*t.T), 1e-9)[:, None]; return p + np.c_[t[:, 1], -t[:, 0]] * np.broadcast_to(o, len(p))[:, None]


class Net:
    """nodes: id -> point; streets: dicts a, b, line, w (median width), rank, oneway (0 both, 1 along the line), ring (roundabout), tags."""
    def __init__(s, service=SERVICE):
        W = [w for w in pickle.load(open(os.path.join(ROOT, ".cache", "ground", "ways_smooth.pkl"), "rb")) if w["road"] and len(w["line"]) > 1]; P = []
        for w in W:
            t = w["tags"]; h = t.get("highway"); n = t.get("name", "")
            if h not in RANK or (h == "service" and n not in service) or t.get("tunnel") or closed(t): continue
            ow = {"yes": 1, "1": 1, "-1": -1}.get(t.get("oneway"), 1 if t.get("junction") == "roundabout" else 0); l = np.asarray(w["line"], float)[:, :2]; a, b = w["n0"], w["n1"]
            if ow < 0: l = l[::-1]; a, b = b, a; ow = 1
            wd = float(np.median(w["wid"])) if len(w["wid"]) else float(w["width"]); P.append(dict(a=a, b=b, line=l, w=wd, rank=RANK[h], oneway=ow, ring=t.get("junction") == "roundabout", tags=t))
        s.node = {}; A = defaultdict(list)
        for i, p in enumerate(P): s.node[p["a"]] = p["line"][0]; s.node[p["b"]] = p["line"][-1]; A[p["a"]].append(i); A[p["b"]].append(i)
        same = lambda p, q: p["oneway"] == q["oneway"] and p["ring"] == q["ring"] and abs(p["rank"] - q["rank"]) <= 1 and abs(p["w"] - q["w"]) < 4.
        def joint(n):
            if len(A[n]) != 2 or A[n][0] == A[n][1]: return False
            p, q = P[A[n][0]], P[A[n][1]]; return same(p, q) and (not p["oneway"] or (p["b"] == n) != (q["b"] == n))
        used = set(); s.street = []
        def run(i, n):
            """Follow pieces from node n through plain joints."""
            pts, wd, first, end = [], [], n, n; L = []
            while True:
                used.add(i); p = P[i]; f = p["a"] == end; l = p["line"] if f else p["line"][::-1]; pts.append(l if not pts else l[1:]); wd += [(p["w"], cum(l)[-1])]; L.append((p, f)); end = p["b"] if f else p["a"]
                if end == first or not joint(end): break
                i = [j for j in A[end] if j != i][0]
                if i in used: break
            l = np.concatenate(pts); p, f = max(L, key=lambda t: cum(t[0]["line"])[-1]); o = np.argsort([w for w, _ in wd]); c = np.cumsum([wd[k][1] for k in o]); wm = wd[o[np.searchsorted(c, c[-1] / 2)]][0]; a, b = first, end
            if p["oneway"] and not L[0][1]: l = l[::-1]; a, b = b, a
            s.street.append(dict(a=a, b=b, line=l, w=wm, rank=max(q["rank"] for q, _ in L), oneway=p["oneway"], ring=p["ring"], tags=p["tags"], len=cum(l)[-1]))
        for n in list(A):
            if not joint(n):
                for i in A[n]:
                    if i not in used: run(i, n)
        for i in range(len(P)):
            if i not in used: run(i, P[i]["a"])
        s.at = defaultdict(list)
        for i, r in enumerate(s.street): s.at[r["a"]].append((i, 0)); s.at[r["b"]].append((i, 1))

    def arms(s, p, reach=26., look=24.):
        """Streets that leave the junction near p: (heading outward, width, street, end). Short links inside the junction are skipped."""
        p = np.asarray(p, float); C = {n for n, q in s.node.items() if len(s.at[n]) >= 3 and np.hypot(*(q - p)) < reach} or {min(s.node, key=lambda n: np.hypot(*(s.node[n] - p)))}; o = []
        for n in C:
            for i, e in s.at[n]:
                r = s.street[i]; m = r["b"] if e == 0 else r["a"]
                if m in C and r["len"] < 2.2 * reach: continue
                l = r["line"] if e == 0 else r["line"][::-1]; q = at(l, min(look, cum(l)[-1])); h = head(q - p)
                if all(diff(h, k) > 25 for k, *_ in o): o.append((h, r["w"], i, e))
        return sorted(o, key=lambda t: t[0])


def _tan(p): t = np.gradient(p, axis=0); return t / np.maximum(np.hypot(*t.T), 1e-9)[:, None]
def _near(q, p):
    """Distance from each point q to the polyline p, and the direction of p there."""
    a, d = p[:-1], np.diff(p, axis=0); u = np.clip(((q[:, None] - a) * d).sum(2) / np.maximum((d * d).sum(1), 1e-9), 0, 1); v = a + u[..., None] * d - q[:, None]; e = np.hypot(v[..., 0], v[..., 1]); k = e.argmin(1); i = np.arange(len(q)); return e[i, k], v[i, k], (d / np.maximum(np.hypot(*d.T), 1e-9)[:, None])[k]


def apart(links, room=3.0):
    """Where the halves of a divided street come together their middle lines meet: each side gives way to its right until two cars can pass."""
    for _ in range(5):
        new = []
        for l in links:
            P = l["p"]; T = _tan(P); R = np.c_[T[:, 1], -T[:, 0]]; push = np.zeros(len(P)); lo, hi = P.min(0) - 4, P.max(0) + 4
            for k in links:
                if k is l or k["street"] == l["street"] or (k["p"].max(0) < lo).any() or (k["p"].min(0) > hi).any(): continue
                e, v, t = _near(P, k["p"]); side = -(v * R).sum(1); along = np.abs((v * T).sum(1)); m = ((t * T).sum(1) < -.5) & (e < room) & (side > -1.6) & (along < 1.2); push = np.where(m, np.maximum(push, (room - side) / 2), push)
            if push.any(): w = np.exp(-.5 * (np.subtract.outer(cum(P), cum(P)) / 3.5) ** 2); push = np.maximum(push, (w * push[None]).max(1)) * .9
            new.append(P + R * push[:, None])
        for l, p in zip(links, new): l["p"] = p


def keep_in(p, room, gap=1.15, most=1.6, ends=True):
    """Bring a lane that runs too near the kerb back onto the asphalt; room(p) = signed distance to the street surface, negative inside."""
    n = max(4, int(cum(p)[-1] / 1.5) + 1); q0 = q = part(p, 0, cum(p)[-1], cum(p)[-1] / (n - 1)); w = np.exp(-.5 * (np.subtract.outer(cum(q), cum(q)) / 3.) ** 2); w /= w.sum(1, keepdims=True); e = .4; free = np.ones(len(q)) if ends else np.clip(np.minimum(cum(q), cum(q)[-1] - cum(q)) / 6., 0, 1)
    if (room(q) < -gap).all(): return p
    for _ in range(40):
        g = np.stack([room(q + [e, 0]) - room(q - [e, 0]), room(q + [0, e]) - room(q - [0, e])], 1); g /= np.maximum(np.hypot(*g.T), 1e-6)[:, None]; d = q - q0 - g * (np.clip(room(q) + gap, 0, .15) * free)[:, None]; d = w @ d if _ % 4 == 3 else d; m = np.hypot(*d.T); q = q0 + d * np.minimum(1, most / np.maximum(m, 1e-6))[:, None]
    return q if ends else np.r_[p[:1], q[1:-1], p[-1:]]


def lanes(net, box, signals, crossings, stops, room=None):
    """Directed lanes with junction connectors.

    box      x0, y0, x1, y1: streets are cut here, cars come and go at the cut
    signals  points of traffic lights (OSM); crossings  points of marked crossings; stops  points of stop signs
    returns  links: dicts p [n,2], next [ids], kind 0 lane 1 connector, speed, junction, group (-1 no signal), rule (0 free, 1 stop sign, 2 signal), cross [stations], entry, exit, conflict [ids]"""
    x0, y0, x1, y1 = box; inb = lambda p: x0 < p[0] < x1 and y0 < p[1] < y1; S = []
    for r in net.street:                                                             # cut at the edge of the drawn world
        l = part(r["line"], 0, r["len"], 2.) if r["len"] > 4 else r["line"]; k = np.array([inb(q) for q in l]); i = 0
        while i < len(l):
            if not k[i]: i += 1; continue
            j = i
            while j + 1 < len(l) and k[j + 1]: j += 1
            if j - i >= 2 or j - i == len(l) - 1: S.append({**r, "line": l[i:j + 1], "a": r["a"] if i == 0 else ("cut", len(S), 0), "b": r["b"] if j == len(l) - 1 else ("cut", len(S), 1)})
            i = j + 1
    inside = lambda p: room is not None and bool(((p > ROOMBOX[0]) & (p < ROOMBOX[1])).all())
    def tight(r):
        """Metres of a two-way street whose drawn surface has no room for two cars."""
        if r["oneway"] or r["rank"] > 3 or not inside(r["line"]): return 0.
        d = room(keep_in(r["line"], room, 1.95, 1.)); return cum(r["line"])[-1] * float(((d > -1.88) & (d < 0)).mean())
    S = [r for r in S if tight(r) < 25]
    deg = defaultdict(int)
    for r in S: deg[r["a"]] += 1; deg[r["b"]] += 1
    for i, r in enumerate(S):                                                        # a main street does not end: there the map data does, and cars come and go
        for k, e in enumerate("ab"):
            if r["rank"] >= 4 and deg[r[e]] == 1 and not isinstance(r[e], tuple): r[e] = ("cut", i, k + 2)
    while True:                                                                      # streets that lead nowhere carry no through traffic
        deg = defaultdict(int)
        for r in S: deg[r["a"]] += 1; deg[r["b"]] += 1
        bad = [r for r in S if any(deg[r[e]] == 1 and not isinstance(r[e], tuple) for e in "ab")]
        if not bad: break
        S = [r for r in S if r not in bad] if False else [r for r in S if not any(deg[r[e]] == 1 and not isinstance(r[e], tuple) for e in "ab")]
    # junction clusters: nodes joined by very short streets act as one
    par = {}
    def find(n):
        par.setdefault(n, n)
        while par[n] != n: par[n] = par[par[n]]; n = par[n]
        return n
    for r in S:
        L = cum(r["line"])[-1]
        if (L < 17. and not r["ring"] or L < 3.) and not any(isinstance(r[e], tuple) for e in "ab"): par[find(r["a"])] = find(r["b"])
    S = [r for r in S if find(r["a"]) != find(r["b"]) or cum(r["line"])[-1] >= 40.]; J = defaultdict(list)
    for i, r in enumerate(S): J[find(r["a"])].append((i, 0)); J[find(r["b"])].append((i, 1))
    sig = {}
    for n in J:
        if isinstance(n, tuple): continue
        q = net.node[n]
        for k, p in enumerate(signals):
            if np.hypot(*(q - p)) < 24: sig[n] = k
    links = []; ends = defaultdict(lambda: ([], []))                                 # junction -> incoming, outgoing lanes
    def trim(i, e):
        """How far before the junction a street stops."""
        r = S[i]; n = find(r["ab"[e]]); arms = J[n]
        if isinstance(n, tuple): return 0.
        if len(arms) <= 2 and not sig.get(n): return .5
        l = r["line"] if e == 0 else r["line"][::-1]; h = head(at(l, 8.) - l[0]); t = 2. if r["ring"] else 4.
        for j, f in arms:
            if (j, f) == (i, e): continue
            q = S[j]; m = q["line"] if f == 0 else q["line"][::-1]; g = diff(h, head(at(m, 8.) - m[0])); off = np.hypot(*(l[0] - m[0]))
            if 35 < g < 150: t = max(t, min(20., q["w"] / 2 / max(.45, math.sin(math.radians(g))) + (1. if r["ring"] or q["ring"] else 3.) + off * .5))
        return t
    for i, r in enumerate(S):
        L = cum(r["line"])[-1]; ta, tb = trim(i, 0), trim(i, 1)
        if ta + tb > L - 3: k = max(0., (L - 3) / (ta + tb)); ta, tb = ta * k, tb * k
        c = part(r["line"], ta, L - tb); w = r["w"]; many = w >= 12.6 and r["rank"] >= 3
        if not r["oneway"] and inside(c): c = keep_in(c, room, 1.95, 1.)            # on a narrow street both directions need the true middle
        off = ([0.] if w < 5.6 else [w / 4]) if r["oneway"] else [w * .375, w * .125] if many else [min(max(w / 4, 1.45), 2.4)]
        for d in ((0,) if r["oneway"] else (0, 1)):
            q = c if d == 0 else c[::-1]; a, b = (r["a"], r["b"]) if d == 0 else (r["b"], r["a"])
            for k, o in enumerate(off):
                p = shift(q, o); links.append(dict(p=p, out=o, kind=0, speed=SPEED[r["rank"]], street=i, dir=d, lane=k, lanes=len(off), rank=r["rank"], ring=r["ring"], w=w, next=[], cross=[], junction=-1, group=-1, rule=0, entry=isinstance(a, tuple), exit=isinstance(b, tuple), conflict=[])); m = len(links) - 1
                if not links[m]["exit"]: ends[find(b)][0].append(m)
                if not links[m]["entry"]: ends[find(a)][1].append(m)
    apart(links)
    for l in links:
        if inside(l["p"]): l["p"] = keep_in(l["p"], room, 1.35, 1.6 if S[l["street"]]["oneway"] else max(.15, l["out"] - 1.05))   # opposite lanes stay two metres apart
    def corner(l): """Front corners of a car that waits at the end of a lane."""; p = l["p"]; t = _tan(p)[-1]; e = p[-1] - .5 * t; r = np.array([t[1], -t[0]]) * .95; return np.stack([e - r, e, e + r])
    def hold(I, others):
        """Take back the ends of lanes whose waiting cars would stand in the way of others."""
        for m in I:
            l = links[m]; o = [k for k in others if k["street"] != l["street"] and k.get("src") != m]; L = cum(l["p"])[-1]; cut = 0.
            while o and cut < min(9., L - 7.) and min(_near(corner(l), k["p"])[0].min() for k in o) < 1.35: cut += .5; l["p"] = part(l["p"], 0, L - cut)
    for n, (I, O) in ends.items():
        if n not in sig: hold([m for m in I if not links[m]["ring"]], [links[k] for k in I + O if links[k]["ring"] or k in O])
        if n in sig or len({links[k]["street"] for k in I + O}) < 3: continue
        for m in O:                                                                  # and a street that branches off at a sharp angle begins where it is clear of the other
            l = links[m]; o = [links[k]["p"] for k in I + O if links[k]["street"] != l["street"]]; L = cum(l["p"])[-1]; q = l["p"]; cut = 0.
            while not l["ring"] and cut < min(12., L - 7.) and min(_near(l["p"][:1], k)[0][0] for k in o) < 2.5: cut += .5; l["p"] = part(q, cut, L)
    jid = {n: k for k, n in enumerate(ends)}
    for n, (I, O) in ends.items():
        base = len(links)
        for again in range(8):
            hi = {m: head(links[m]["p"][-1] - links[m]["p"][-2]) for m in I}; ho = {m: head(links[m]["p"][1] - links[m]["p"][0]) for m in O}; con = []; H = sorted({round(hi[m]) for m in I})
            top = max([links[m]["rank"] for m in I] + [links[m]["rank"] for m in O]); plain = len({links[m]["street"] for m in I + O}) <= 2 and n not in sig; rank = lambda m: links[m]["rank"] + (.5 if links[m]["w"] > 11 else 0)
            arms = {links[m]["street"] for m in I + O}; mains = {k for k in arms if max(rank(m) for m in I + O if links[m]["street"] == k) >= max(rank(m) for m in I + O) - .4}
            two = [k for k in arms if S[k]["oneway"]]; halves = len(arms) == 3 and len(two) == 2 and not any(S[k]["ring"] for k in arms) and len({k for k in two if any(links[m]["street"] == k for m in I)}) == 1      # a divided street comes together: nobody stops
            for m in I:
                l = links[m]; l["junction"] = jid[n]
                if n in sig: l["rule"] = 2; l["group"] = int(min(diff(hi[m], hi[I[0]]), 180 - diff(hi[m], hi[I[0]])) > 45)
                elif not plain and not halves and not l["ring"] and (any(links[k]["ring"] for k in O) or (len(mains) <= 2 and l["street"] not in mains) or any(np.hypot(*(p - l["p"][-1])) < 11 for p in stops)): l["rule"] = 1
                for o in O:
                    q = links[o]; same = q["street"] == l["street"] and not (l["ring"] and cum(S[l["street"]]["line"])[-1] < 200 and False)
                    if same and not l["ring"]: continue
                    g = (ho[o] - hi[m] + 180) % 360 - 180                                 # turn: right positive
                    if abs(g) > 118: continue
                    if l["lanes"] > 1 and ((abs(g) < 32 and q["lanes"] > 1 and q["lane"] != l["lane"]) or (g > 32 and l["lane"] != 0) or (g < -32 and l["lane"] != l["lanes"] - 1)): continue
                    if q["lanes"] > 1 and ((g > 32 and q["lane"] != 0) or (g < -32 and q["lane"] != q["lanes"] - 1) or (abs(g) <= 32 and l["lanes"] == 1 and q["lane"] != 0 and l["ring"])): continue
                    a, b = l["p"][-1], q["p"][0]; da, db = np.array([np.sin(np.radians(hi[m])), np.cos(np.radians(hi[m]))]), np.array([np.sin(np.radians(ho[o])), np.cos(np.radians(ho[o]))]); D = np.hypot(*(b - a))
                    if (b - a) @ da < -1.: continue                                  # it begins behind the end of this lane: no hooks
                    if D < .6: l["next"].append((o, 1. if abs(g) < 32 else .3)); continue
                    k = D * (.36 if abs(g) < 32 else .40 if abs(g) < 100 else .55); t = np.linspace(0, 1, max(4, int(D / 1.6) + 2))[:, None]; p = (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * (a + da * k) + 3 * t * t * (1 - t) * (b - db * k) + t ** 3 * b; p = keep_in(p, room, 1.55, ends=False) if inside(p) else p
                    links.append(dict(p=p, kind=1, speed=min(l["speed"], q["speed"]) if abs(g) < 32 else 5.2 if g > 0 else 6.2, street=-1, dir=0, lane=0, lanes=1, rank=l["rank"], ring=False, w=3., next=[(o, 1.)], cross=[], junction=jid[n], group=l["group"], rule=0, entry=False, exit=False, conflict=[], src=m, turn=g)); c = len(links) - 1
                    con.append(c); wt = (1. if abs(g) < 32 else .28 if g > 0 else .22) * (.35 + .2 * q["rank"]) * (.5 if q["lanes"] > l["lanes"] and q["lane"] else 1.); l["next"].append((c, wt))
            for i, a in enumerate(con):                                                   # paths that cross or merge
                for b in con[i + 1:]:
                    A, B = links[a], links[b]
                    if A["src"] == B["src"]: continue
                    d = np.hypot(*(A["p"][:, None] - B["p"][None]).transpose(2, 0, 1));
                    if d.min() < 2.3: A["conflict"].append(b); B["conflict"].append(a)
            # a car that waits must not stand on the way of others: take the line back and join the lanes again
            late = [m for m in I if again < 7 and cum(links[m]["p"])[-1] > 7 and any(_near(corner(links[m]), links[c]["p"])[0].min() < 1.6 for c in con if links[c]["src"] != m)]
            if not late: break
            for m in late: links[m]["p"] = part(links[m]["p"], 0, cum(links[m]["p"])[-1] - .8)
            del links[base:]
            for m in I: links[m]["next"] = []
    for l in links:                                                                  # marked crossings on open street
        if l["kind"]: continue
        g = LineString(l["p"])
        for p in crossings:
            if g.distance(Point(p)) < l["w"] / 2 + .5:
                t = g.project(Point(p))
                if 4 < t < g.length - 1.5: l["cross"].append(round(t, 1))
        l["cross"] = sorted(l["cross"]); l["cross"] = [c for i, c in enumerate(l["cross"]) if i == 0 or c - l["cross"][i - 1] > 4]
    dead = set()
    while True:                                                                      # lanes from which there is no way out
        new = {i for i, l in enumerate(links) if i not in dead and not l["next"] and not l["exit"]}
        if not new: break
        dead |= new
        for l in links: l["next"] = [(a, w) for a, w in l["next"] if a not in dead]
    keep = [i for i in range(len(links)) if i not in dead]; to = {a: b for b, a in enumerate(keep)}
    for i in keep: l = links[i]; l["next"] = [(to[a], w) for a, w in l["next"]]; l["conflict"] = [to[a] for a in l["conflict"] if a in to]; l["src"] = to.get(l.get("src"))
    return [links[i] for i in keep]


BOX = (-680, -540, 880, 1020); ROOMBOX = np.array([[-617, -477], [817, 957]])         # where traffic drives; where the street surface is known
def campus_lanes(S):
    """The lanes of the drawn world; S = campus.Campus(). Crossings paved in concrete or brick belong to the street as well."""
    from campus import Field
    from shapely.geometry import box as rect
    from shapely.ops import unary_union
    net = Net(); B = rect(*ROOMBOX.ravel()); strip = unary_union([LineString(r["line"]).buffer(r["w"] / 2) for r in net.street if LineString(r["line"]).intersects(B)]); paved = unary_union([S.patch[k] if not isinstance(S.patch[k], list) else unary_union(S.patch[k]) for k in ("concrete", "brick", "stone")]); extra = paved.intersection(strip).buffer(4.).buffer(-4.)
    room = Field([S.roads if not isinstance(S.roads, list) else unary_union(S.roads), extra], "drive"); return lanes(net, BOX, [np.array(p) for p, _ in S.node("highway", "traffic_signals")], [p for p, t in S.node("highway", "crossing") if t.get("crossing") != "unmarked"], [np.array(p) for p, _ in S.node("highway", "stop")], room)


if __name__ == "__main__":
    n = Net(); print(len(n.street), "streets", round(sum(r["len"] for r in n.street)), "m")
