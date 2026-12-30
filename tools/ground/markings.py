"""Road markings: what the aerial photo shows on the streets, read by eye along every street (station and offset in metres, accuracy about 0.3 to 0.5 m), the crossings of the map where nothing was read, and the lines of parking bays.

Input   tools/ground/streets.json: the centre lines the readings refer to (metres, campus frame, one point a metre)
Output  .cache/ground/marks.json (also stage/flat/marks.json): list of {k kind, a age 0-255, w class of the half width, p [[x, y], ...]} for strips along a line and {k, a, f [[x, y], ...]} for filled convex shapes;
        kinds as in src/world/terrain/shader.ts: 1 white, 2 yellow, 3 double yellow, 4 brick of a crossing (age 0 red, from 100 on brown), 5 green lane, 6 blue coating of a running track, 7 mended asphalt. bake.ts lays them on
        the triangles of the streets, those with s = 1 on the lawn and on the running track.
"""
import json, math, os, pickle
import numpy as np, shapely
from shapely.geometry import LineString, Polygon
from gcommon import *
HALF = [0.0, .025, .05, .075, .10, .15, .225, .30]
# One street a line.  a, b stations; o, p offsets (+ = left of the direction of the line), o:p = changes evenly.
#  YY a b o   double yellow      Y single yellow   W solid white   D dashed (3 m line, 9 m gap)   d short dashes (0.9 m, 2.7 m gap)
#  SB a o p   stop bar            LX a b o p  ladder crossing between the offsets;  LX a b o c e p  slanted: a-b at offset o, c-e at offset p;  LXr with brown brick between the bars, LXR with red brick, BX only bars, BR brown brick between two lines
#  A a o kind arrow (l left, r right, s straight, ls, rs; a minus before the station = against the direction)     H a b o p  yellow hatch between two offsets (o:o2 allowed)   G a b o p green lane   HW white hatch
READ = """
0  YY 15 58 -2.1; H 58 70 -2.1:-1.4 -1.7:1.6; W 15 55 1.6; d 55 70 1.6; D 15 222 4.8; D 15 222 -4.7; A -19 0 l; A -42 0 l; H 119 149 2.5:4 -.5:1; YY 164 181 .4; YY 181 193 .4:2.4; YY 193 217 2.4; W 164 180 3.5; d 180 192 3.5; A -167 2.1 l; A -177 2.1 l; d 181 195 -1.1; W 195 222 -1.1; A 198 .6 l; A 217 .6 l; SB 13 7.6 -2.9; SB 222.6 2.6 -7.4; G 190 222 -7.1 -8.4; G 222.95 225.3 2.6 -8.4; LXr 5.5 9 8 8.5 12 -9; LXR 225.5 229 8 -9
2  LXr 8 12 8.5 -8.5; SB 14 9 -1; YY 14 30 -1.2; YY 55 85 .5; YY 85 95 .5:1.6; YY 95 180 1.6; Y 55 125 -1; W 14 30 2; A -22 .4 l; D 14 195 4.3; D 14 195 -4.2; W 128 195 -1.2; SB 195 1.4 -7.9; LX 199 202 8 -8
4  LXr 5 9 8.5 -8.5; SB 11 8 -2; YY 11 47 -1.8; YY 105 160 -.2:1; YY 160 175 1; A -38 0 l; D 11 178 4.5; D 11 178 -3.5
5  YY 0 76 -.8; W 0 70 1.6; D 0 76 4.3; D 0 76 -4.3; A 62 .4 l
14 YY 0 8 -.8; LX 8.8 12 7.2 -7.2; SB 14 7 -1; YY 14 36 -.8; W 14 36 1.6; D 0 8 4.3; D 14 36 4.3; D 0 8 -4.3; D 13 36 -4.3; A -22 .4 l
15 YY 0 24 -.8; W 0 24 1.6; D 0 24 4.3; D 0 24 -4.3
6  LXr 10 13 9 -9; SB 15 9 -1; YY 15 65 -1.6; H 43 73 -1.6 -1.6:1.9; YY 70 110 2.4; W 16 35 1.7; d 35 43 1.7; A -21.5 0 l; A -33.5 0 l; d 63 78 -1; W 78 112 -1; A 84 .5 l; A 107 .5 l; SB 113 2.6 -6; LXr 115 118 8 -8; D 15 112 -4.8; D 15 112 5
7  LXr 8.5 12 8 -8; SB 14 8 0; H 90 105 1.5:2 -1:1; YY 105 120 2; YY 14 48 -1.9; YY 52 70 1.6; W 108 120 -1.7; D 14 120 -4.8; D 14 120 5
12 LXr 9 13.5 8 13.5 18 -8; YY 18 42 -1.3; D 18 42 6; D 18 42 3.5; W 18 42 1.5; A -28 .2 l
13 LX 11 14.5 8 -8; SB 16.5 7.5 -2; W 16.5 40 1.4; YY 16.5 40 -1.8; A -20 0 l; A -36 0 l; D 16 40 -4.9
16 W 0 14 4.8; W 0 14 1.8; YY 0 14 -2
17 Y 12 330 1.9; Y 12 330 -1.9; A -43 0 l; A 313 0 l; D 12 330 5; D 12 330 -5
18 Y 6 210 1.9; Y 6 210 -1.9; A 50 0 l; A 122 0 l; A -183 0 l; A -193 0 l; SB 149 -.5 -6; W 6 210 5.4; W 6 210 -5.4
19 YY 10 140 1.7; YY 10 140 -1.7; H 140 160 1.7 -1.7; YY 160 200 1.7; YY 160 200 -1.7; LX 205 208 6.6 -6.6; D 10 200 5; D 10 200 -5
20 YY 0 150 0; W 0 150 2.9; W 0 150 -2.9; G 48 64 4.2 3.1; G 80 86 -3.1 -4.2
26 YY 0 38 0; SB 40 0 -6; LX 42 47 6.3 -6.3
27 H 30 52 1:-1.2 0:.6
28 H 20 40 -.6 .2:1.2
30 H 24 38 1:-1.2 0:.6
36 H 2 16 1.2 .4:-.6
44 YY 4 194 -.5; SB 196 0 -6; LX 197 199.5 4.6 199.5 202 -4.6
45 LX 198 200 5.6 -5.6
46 YY 4 135 0
53 YY 2 33 0
47 YY 2 76 0; BX 77 82 8 6
55 YY 4 42 .3; YY 56 82 .3; YY 94 137 .3; YY 145 230 .3; W 0 25 -2.5
62 LX 93 96 5 -4
67 LX 5 8 3 -3; A 11 0 s
71 LX 6.5 9 4 -4; YY 13 64 -.6; SB 12.5 4 -.4; LX 65 67 4 -4; HW 68 76 6 3; YY 78 180 -.6; LX 211 213.5 4 212.5 215 -4
72 LX 2 5 4 -4; YY 68 80 0
75 YY 5 175 0; YY 192 262 0; LX 264 272 -4 -8
76 YY 58 160 -.3; YY 160 218 -.3:1.8; LX 111 114 4 -4; W 203 218 -2; d 192 203 -2; A 210 -.4 s; A 210 -3.4 r; SB 219 1.5 -5
78 LX 9 12 3.8 -3.8; YY 12 140 -.3; SB 146 -.3 -3.8
79 LXr 114 117 4 -4
80 LX 7.5 10 4.6 -4.6; YY 11 60 -.3; YY 60 92 -.3:1.2; W 45 92 -1.9; A 59 -.4 l; A 83 -.4 l; A 83 -3.2 r; BR 94 97.6 4.6 -4.6
81 LX 5 8 3.4 -3.4; SB 9.5 3.4 0; YY 10 20 -.6; LXr 23.5 26 3.4 -3.4
83 LX 11 15 4 -4; SB 17.5 4 0; YY 18 52 0; YY 53 147 0; LX 148 151 4 -4; YY 152 215 0
84 LXr 2 5 5.2 -5.2; SB 9 5 .2; YY 10 20 0; HW 10 22 6 3.5; HW 28 40 6 3.5; W 22 130 4.5
87 YY 4 128 .8; D 4 128 4.2; D 4 128 -3.4; SB 130 .8 -6; LX 133 137 6.4 -6.4
88 YY 4 104 0; A 92 -.6 l; A 103 -2.6 s; SB 106 0 -3.2; LX 109 115 3.4 -3.4
89 LX 15 20 6.2 -6.2; YY 20 78 -.5; YY 78 115 -.5:1; D 20 115 3.4; D 20 115 -4
90 YY 0 66 .3; SB 67 .3 -4.6; LX 67.5 71 4.6 -4.6; SB 93 .3 -4.6
91 YY 4 72 .8; LX 74 78 2.4 -2.4; LX 129 132 2.4 -2.4
92 BX 68 75 3 -3; BX 118 124.5 3 -3; BX 209 216 3 -3; BX 276 282 3 -3; YY 140 206 0; YY 219 273 0; YY 285 410 0
93 YY 4 180 -.5; HW 66 73 -1.4 -3.3
94 YY 8 34 .2; LX 35 38 3.9 -3.9; YY 39 95 .2; YY 105 140 .2; SB 142 .2 -3.9
95 LXr 11.5 15 3 -3; SB 17 5 -2; W 17 60 2.4; YY 17 60 -1.5; A -25 3.4 rs; A -25 .5 l; A -40 .5 l; A -59 .5 l
98 YY 4 143 0; SB 145 0 -3.9; YY 150 300 0; LX 303 305 3.9 -3.9
102 LX 30 33 4 -4; W 112 128 -.7; A 102 0 l; A 124 1.6 l; A 124 -2.4 r
105 LX 14 17 4.6 -4.6; SB 32.5 0 4.6; A -39 0 l; YY 116 240 -.5:.8; W 138 170 -2.5
106 YY 4 112 -.2; YY 119 224 -.2; LX 113 116 -4.5 116 118 4.5; A 200 .3 l; A 221 .3 l; W 207 225 -1.7; SB 225.5 0 -4.7; LXr 226.5 230 4.6 -4.6; LX 24 31 -4.5 -8; LXr 82 102 -4.6 -6.5
107 LXR 8.5 11.5 4.5 11 14.5 -7.5; YY 18 175 0
108 LXr 13.5 16 6 15.5 18 -2; SB 19.5 6 1; A -24 3.4 l; YY 48 82 -.4; LX 138 141 5 139 142 -7; LX 168 171.5 3.5 -4; YY 176 190 -.4; HW 175 190 6 4; LX 199 203 6 -4.5; YY 230 236 -.4; LX 257 260 4.5 -4.5
112 LX 7.5 11 5 -3; A 15 1.3 s; HW 53 56 -2.5 -5; HW 102 106 -2.5 -5
122 BX 12 15 9 -6.6; H 28 48 5 2; W 28 48 -3; W 27 44 -6.5; A 29 -4.3 l; A 40 -4.3 l; Y 72 117 -6.8:2.3; A 99 0 l; A 113 0 l; SB 117 1.8 -1.5; LX 138 141 4.5 -6
124 LX 4 9 2.4 -2.4
132 A 93 -1.5 s; A 108 -1.3 s; A 143 2 s; LX 162 165.5 4.5 -5.5; A 200 4.5 l; A -200 1.3 s; A -200 -1.9 s
133 YY 45 61 2:.5; A 53 -1.5 r
134 LXr 17 20.5 2.5 -2.5
135 LXr 17 21 1.5 -5; SB 15.5 -2 -5; A 7.5 -2.2 l
138 LX 8.5 12 5 -5; SB 13 4.6 0; YY 13 20 .3
141 LXr 11 13 5 14 17 -4; SB 16.5 5 .5
"""
OLD = {17: 190, 18: 150, 19: 150, 20: 120, 90: 150, 91: 150, 92: 130, 93: 140, 98: 130, 106: 215, 105: 130, 76: 120, 75: 130}  # how worn the paint is, 0 to 255; streets left out: 105


class Street:
    def __init__(s, l): s.l = np.array(l, float); s.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s.l, axis=0), axis=1))]
    def at(s, a, o):
        """Point at station a, o metres to the left; the ends go on straight."""
        a = np.atleast_1d(np.asarray(a, float)); o = np.broadcast_to(np.asarray(o, float), a.shape); k = np.clip(np.searchsorted(s.s, a, "right") - 1, 0, len(s.l) - 2); t = (a - s.s[k]) / np.maximum(s.s[k + 1] - s.s[k], 1e-9); p = s.l[k] + (s.l[k + 1] - s.l[k]) * t[:, None]
        q = [np.array([np.interp(a + e, s.s, s.l[:, i]) for i in (0, 1)]).T for e in (-3.0, 3.0)]; d = q[1] - q[0]; e = s.l[np.minimum(k + 1, len(s.l) - 1)] - s.l[k]; d = np.where(np.linalg.norm(d, axis=1, keepdims=True) > 1e-6, d, e); d /= np.linalg.norm(d, axis=1, keepdims=True); return p + np.c_[-d[:, 1], d[:, 0]] * o[:, None]


def pair(t): q = [float(v) for v in t.split(":")]; return q[0], q[-1]


LEFT = [[(-.06, 0), (.06, 0), (.06, 1.7), (-.06, 1.55)], [(-.06, 1.55), (.06, 1.7), (-.12, 2.02), (-.30, 1.90)], [(-.30, 1.90), (-.12, 2.02), (-.42, 2.12), (-.42, 1.98)], [(-.42, 1.62), (-.42, 2.46), (-.95, 2.04)]]
STRAIGHT = [[(-.06, 0), (.06, 0), (.06, 1.75), (-.06, 1.75)], [(-.32, 1.75), (.32, 1.75), (0, 2.9)]]


def arrow(kind):
    q = []
    if "l" in kind: q += LEFT
    if "r" in kind: q += [[(-x, y) for x, y in p][::-1] for p in LEFT]
    if "s" in kind: q += STRAIGHT
    return q


def read(streets):
    out = []
    for row in READ.strip().splitlines():
        i, rest = row.split(None, 1); S = Street(streets[i]["line"]); L = S.s[-1]; age = OLD.get(int(i), 105)
        def strip(k, w, a, b, o, p=None): n = max(2, int(math.ceil((b - a) / 2)) + 1); t = np.linspace(a, b, n); out.append(dict(k=k, a=age, w=HALF.index(w), p=S.at(t, np.linspace(o, o if p is None else p, n))))
        def dashes(a, b, o, p, on, off):
            t = a + (off / 2 if b - a > on + off else 0)
            while t + on * .6 < b: e = min(t + on, b); f = lambda s: o + (p - o) * (s - a) / max(b - a, 1e-6); strip(1, .05, t, e, f(t), f(e)); t += on + off
        def ladder(a, b, o, c, e, p, red, bars=False):
            """Between offset o (stations a to b) and offset p (c to e)."""
            if red is not None: out.append(dict(k=4, a=red, f=np.concatenate([S.at([a, b], o), S.at([e, c], p)])))
            if not bars:
                for u, v in ((a, c), (b, e)): out.append(dict(k=1, a=age, w=HALF.index(.10), p=np.concatenate([S.at(u, o), S.at(v, p)])))
            n = max(2, int(round(abs(p - o) / 1.15)))
            g = 0 if bars else .10 * np.sign(b - a)  # up to the lines at both ends, not over them
            for q in (np.arange(n) + .5) / n: f = o + (p - o) * q; out.append(dict(k=1, a=age, w=HALF.index(.30 if bars else .225), p=S.at([a + (c - a) * q + g, b + (e - b) * q - g], f)))
        def hatch(k, a, b, o, p):
            (o0, o1), (p0, p1) = pair(o), pair(p); strip(k, .05, a, b, o0, o1); strip(k, .05, a, b, p0, p1); t = a + 1.5; f = lambda s: (o0 + (o1 - o0) * (s - a) / (b - a), p0 + (p1 - p0) * (s - a) / (b - a))
            while t < b:  # bars at 45 degrees that end at the outline
                u, v = f(t); d = abs(v - u)
                if d > .5 and t + d < b: v = f(t + d)[1]; out.append(dict(k=k, a=age, w=HALF.index(.10), p=np.concatenate([S.at(t, u), S.at(t + d, v)])))
                t += 3.0
        for it in rest.split(";"):
            c, *t = it.split(); red = dict(LXr=max(age, 100), LXR=8, BR=130).get(c)
            if c in ("YY", "Y", "W"):
                a, b = float(t[0]), min(float(t[1]), L); o, p = pair(t[2])
                if b > a: strip({"YY": 3, "Y": 2, "W": 1}[c], .05 if c != "YY" else .15, a, b, o, p)
            elif c in ("D", "d"): o, p = pair(t[2]); dashes(float(t[0]), min(float(t[1]), L), o, p, *((3, 9) if c == "D" else (.9, 2.7)))
            elif c == "SB": out.append(dict(k=1, a=age, w=HALF.index(.225), p=S.at([float(t[0])] * 2, [float(t[1]), float(t[2])])))
            elif c == "BR": a, b, o, p = map(float, t); out += [dict(k=4, a=red, f=np.concatenate([S.at([a, b], o), S.at([b, a], p)])), *[dict(k=1, a=age, w=HALF.index(.10), p=S.at([u, u], [o, p])) for u in (a, b)]]
            elif c in ("LX", "LXr", "LXR", "BX"): v = [float(q) for q in t]; ladder(*(v if len(v) == 6 else [v[0], v[1], v[2], v[0], v[1], v[3]]), red, c == "BX")
            elif c in ("H", "HW"): hatch(2 if c == "H" else 1, float(t[0]), float(t[1]), t[2], t[3])
            elif c == "G":
                a, b, o, p = map(float, t); q = np.linspace(a, b, max(1, int((b - a) / 4)) + 1)
                for u, v in zip(q, q[1:]): out.append(dict(k=5, a=age, f=np.concatenate([S.at([u, v], o), S.at([v, u], p)])))
            elif c == "A":
                a, o = abs(float(t[0])), float(t[1]); p = S.at([a - 1, a + 1], o); d = (p[1] - p[0]) / np.linalg.norm(p[1] - p[0]) * (-1 if t[0][0] == "-" else 1); m = p.mean(0); n = np.array([d[1], -d[0]])
                for q in arrow(t[2]): out.append(dict(k=1, a=age, f=np.array([m + n * x + d * (y - 1.4) for x, y in q])))
            else: raise ValueError(it)
    return out


BY_HAND = [((172.1, 696.1), (175.35, 689.0), 2.0, True), ((616.7, 461.5), (625.5, 463.1), 2.2, False)]  # ladder crossings that no street of the list has (aerial of October 2025): the middle of both ends, width, red paving between the bars; Rollins School of Public Health, mouth of the brick drive; Health Sciences Research Building I, mouth of the service drive


def by_hand():
    out = []
    for a, b, w, red in BY_HAND:
        a, b = np.array(a), np.array(b); l = np.linalg.norm(b - a); d = (b - a) / l; q = np.array([d[1], -d[0]]) * w / 2; n = max(2, int(round(l / 1.15)))
        if red: out.append(dict(k=4, a=105, f=np.array([a + q, b + q, b - q, a - q])))
        out += [dict(k=1, a=105, w=HALF.index(.10), p=np.array([a + e, b + e])) for e in (-q, q)] + [dict(k=1, a=105, w=HALF.index(.225), p=np.array([a + d * l * u - q * .9, a + d * l * u + q * .9])) for u in (np.arange(n) + .5) / n]
    return out


def crossings(road, done):
    """Marked crossings of the map where nothing was read: bars along the street over the width of the walk."""
    W = pickle.load(open(os.path.join(WORK, "ways_smooth.pkl"), "rb")); near = shapely.STRtree(done); streets = [LineString(r["line"]) for r in W if r["road"] and not r["hidden"]]; tree = shapely.STRtree(streets); out, seen = [], []
    for r in W:
        t = r["tags"]; m = t.get("crossing:markings", "")
        if t.get("footway") != "crossing" or r["hidden"] or len(r["line"]) < 2 or m in ("no", "surface") or t.get("crossing") == "unmarked" or not (m or t.get("crossing") in ("marked", "zebra", "traffic_signals", "uncontrolled")): continue
        c = LineString(r["line"]).intersection(road); c = max(getattr(c, "geoms", [c]), key=lambda q: q.length) if not c.is_empty else c
        if c.is_empty or c.length < 2.5 or c.length > 30 or len(near.query(c.interpolate(.5, normalized=True).buffer(6), predicate="intersects")): continue
        a, b = np.array(c.coords[0]), np.array(c.coords[-1]); l = np.linalg.norm(b - a); d = (b - a) / l; mid = c.interpolate(.5, normalized=True); s = streets[int(tree.nearest(mid))]; k = s.project(mid); q = np.array(s.interpolate(min(k + 1, s.length)).coords[0]) - np.array(s.interpolate(max(k - 1, 0)).coords[0]); q /= max(np.linalg.norm(q), 1e-9)
        if abs(q @ d) > .75: q = np.array([-d[1], d[0]])
        h = max(1.2, min(1.6, r["width"] / 2)) / max(abs(q[0] * d[1] - q[1] * d[0]), .5); n = max(2, int(round(l / 1.15)))
        if m != "zebra": out += [dict(k=1, a=125, w=4, p=np.array([a + d * .15 + q * e, b - d * .15 + q * e])) for e in (-h, h)]
        if m != "lines": out += [dict(k=1, a=125, w=6, p=np.array([a + d * l * u - q * (h - .10), a + d * l * u + q * (h - .10)])) for u in (np.arange(n) + .5) / n]
        seen.append(c)
    print(len(seen), "crossings from the map"); return out


def bays():
    """Lines between the parking bays of the open car parks (rows of tools/props/sitedata.py: middle of the first and the last bay, number, heading of the cars)."""
    import sys; sys.path.insert(0, os.path.join(ROOT, "tools", "props"))
    from sitedata import ROW
    out = []
    for p, q, n, h, *_ in ROW:
        p, q = np.array(p, float), np.array(q, float); g = (q - p) / max(n - 1, 1); d = np.array([math.sin(math.radians(h)), math.cos(math.radians(h))]) * 2.6
        if n < 2: continue
        out += [dict(k=1, a=150, w=2, p=np.array([p + g * (i - .5) - d, p + g * (i - .5) + d])) for i in range(n + 1)]
    return out


def younger(road, done):
    """Asphalt of another year: trenches across a street, a mended piece of a lane, now and then a stretch over the whole width, each with a sealed seam.  Where they lie is made up; they keep clear of all paint.  Kind 7: age below 200 = how light, from 200 on = tar."""
    import lanes
    rng = np.random.default_rng(20); tree = shapely.STRtree(done); out, own = [], []; inner = road.buffer(-.1); shapely.prepare(inner)
    for q in lanes.main():
        l = LineString(q["p"]); L, w = l.length, q["w"]; s = rng.uniform(12, 70)
        if q["r"] < 2: continue
        def at(u, t): a, b = (np.array(l.interpolate(v).coords[0]) for v in (max(u - .5, 0), min(u + .5, L))); d = (b - a) / max(np.linalg.norm(b - a), 1e-6); return np.array(l.interpolate(u).coords[0]) + np.array([d[1], -d[0]]) * t
        while s < L - 14:
            e = rng.random(); lane = w / q["n"]; i = int(rng.integers(q["n"])); t0, t1 = -w / 2 - 1, w / 2 + 1
            if e < .5: n = rng.uniform(.7, 1.5)
            elif e < .86: n = rng.uniform(2.2, 8); t0, t1 = -w / 2 + i * lane + .2, -w / 2 + (i + 1) * lane - .2; t0, t1 = (t0, t1) if rng.random() < .5 else (t0, t0 + (t1 - t0) * rng.uniform(.45, .7))
            else: n = rng.uniform(12, 34)
            n = min(n, L - 4 - s); k = max(1, int(np.ceil(n / 4))); u = np.linspace(s, s + n, k + 1); shape = Polygon([*[at(v, t0) for v in u], *[at(v, t1) for v in u[::-1]]]).buffer(0)
            if len(tree.query(shape.buffer(1.0), predicate="intersects")) == 0 and not any(shape.distance(z) < 3 for z in own) and shape.intersection(road).area > (.62 if t1 > w / 2 else .97) * shape.area:
                own.append(shape); a = int(rng.integers(20, 130)); h = .028; out += [dict(k=7, a=a, f=np.array([at(b, t0), at(c, t0), at(c, t1), at(b, t1)])) for b, c in zip(u, u[1:])]
                band = lambda p, r: dict(k=7, a=220, f=np.array([p + np.array([-(r - p)[1], (r - p)[0]]) / np.linalg.norm(r - p) * h, p - np.array([-(r - p)[1], (r - p)[0]]) / np.linalg.norm(r - p) * h, r - np.array([-(r - p)[1], (r - p)[0]]) / np.linalg.norm(r - p) * h, r + np.array([-(r - p)[1], (r - p)[0]]) / np.linalg.norm(r - p) * h]))
                out += [band(at(v, t0), at(v, t1)) for v in (u[0], u[-1])]
                for t in (t0, t1):
                    if abs(t) < w / 2 - .1: out += [band(at(b, t), at(c, t)) for b, c in zip(u, u[1:])]
            s += n + (rng.uniform(70, 190) if q["k"] > 230 else rng.uniform(35, 120))
    print(len(own), "pieces of another age"); return out


# Running track (edits.py, TRACK): metres along its inner edge, clockwise from the west end of the north straight; one row for every lane, the innermost first: where the bright blue exchange zones of the relays begin and end (aerial of October 2025)
ZONES = [[(100.4, 128.6), (200.1, 228.4), (300.3, 328.0)], [(100.2, 127.7), (197.3, 225.5), (297.0, 324.0)], [(100.0, 126.6), (194.1, 222.5), (293.7, 320.2)], [(99.8, 125.7), (191.4, 218.9), (290.6, 316.2)],
         [(99.5, 124.8), (188.7, 215.8), (287.2, 312.6)], [(99.4, 123.8), (186.3, 212.4), (284.0, 309.2)], [(99.1, 122.7), (184.0, 208.5), (280.5, 305.9)], [(98.8, 121.8), (181.4, 206.3), (277.2, 302.7)]]
RUNWAYS = [(-263.1, 161.9, 200.8, ()), (-257.3, 152.6, 201.6, (191.9, 193.9)), (-254.9, 162.0, 211.8, (170.9, 172.9)), (-136.7, 164.9, 203.2, ())]  # x, from y, to y, boards


def sports():
    """What is painted on the running track and mown lawn of Woodruff Soccer Field; places read from the aerial, sizes by the rules of the games."""
    import ast
    for line in open(os.path.join(ROOT, "tools", "ground", "edits.py"), encoding="utf8"):  # read as text: edits.py brings a module village of its own, and by now tools/props with another one stands first in the path
        if line.startswith("TRACK = dict("): K = {k.arg: ast.literal_eval(k.value) for k in ast.parse(line).body[0].value.keywords}; break
    cx, cy, h, r, w = K["cx"], K["cy"], K["half"], K["r_in"], K["lane"]; q = math.pi * r; out = []
    def on(t, d):
        """Point t metres along the inner edge, d metres outside of it."""
        t = t % (4 * h + 2 * q); R = r + d
        if t < 2 * h: return cx - h + t, cy + R
        if t < 2 * h + q: a = (t - 2 * h) / r; return cx + h + R * math.sin(a), cy + R * math.cos(a)
        if t < 4 * h + q: return cx + h - (t - 2 * h - q), cy - R
        a = (t - 4 * h - q) / r; return cx - h - R * math.sin(a), cy - R * math.cos(a)
    line = lambda p, half=.05: out.append(dict(k=1, a=60, w=HALF.index(half), s=1, p=np.array(p, float))); fill = lambda k, a, p: out.append(dict(k=k, a=a, s=1, f=np.array(p, float))); rect = lambda k, a, x0, y0, x1, y1: fill(k, a, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    for i, zones in enumerate(ZONES):  # the white lines between the lanes stay free
        for a, b in zones: u = np.linspace(a, b, int((b - a) / 1.4) + 2); [fill(6, 12, [on(s, i * w + .03), on(e, i * w + .03), on(e, (i + 1) * w - .03), on(s, (i + 1) * w - .03)]) for s, e in zip(u, u[1:])]
    for x in (cx - h + 9.8, cx - h + 109.8, cx - h + 119.4): line([(x, cy + r + .03), (x, cy + r + 8 * w - .03)], .025)  # finish; start of the 100 m and of the 110 m hurdles in the chute
    for x, a, b, boards in RUNWAYS:
        e = [a, *[v for m in boards for v in (m - .16, m + .16)], b]
        for s, t in zip(e[::2], e[1::2]): rect(6, 178, x - .58, s, x + .58, t)
        for m in boards: rect(1, 40, x - .58, m - .10, x + .58, m + .10)
        for o in (-.635, .635): line([(x + o, a), (x + o, b)], .025)
    for y in (187.0, 191.0): line([(-140.9, y), (-125.0, y)], .025)  # runway of the javelin
    x0, x1, y0, y1 = -249.1, -144.7, 150.6, 214.5; m, c = (x0 + x1) / 2, (y0 + y1) / 2; arc = lambda x, a, b, n=24: [(x + 9.15 * math.cos(v), c + 9.15 * math.sin(v)) for v in np.linspace(a, b, n)]
    line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]); line([(m, y0), (m, y1)]); line(arc(m, 0, 2 * math.pi, 49))
    for x, d in ((x0, 1), (x1, -1)):
        for deep, half in ((16.5, 20.16), (5.5, 9.16)): line([(x, c - half), (x + d * deep, c - half), (x + d * deep, c + half), (x, c + half)])
        rect(1, 60, x + d * 11 - .11, c - .11, x + d * 11 + .11, c + .11); v = math.acos(5.5 / 9.15); line(arc(x + d * 11, *((-v, v) if d > 0 else (math.pi - v, math.pi + v)), 14))
        for y, e in ((y0, 1), (y1, -1)): line([(x + d * math.cos(b), y + e * math.sin(b)) for b in np.linspace(0, math.pi / 2, 6)])
    rect(1, 60, m - .11, c - .11, m + .11, c + .11); return out


def main():
    F = pickle.load(open(os.path.join(WORK, "final.pkl"), "rb")); road = F["road"].buffer(-.12); shapely.prepare(road)
    M = read(json.load(open(os.path.join(ROOT, "tools", "ground", "streets.json"), encoding="utf8"))) + by_hand(); M += crossings(F["road"], [LineString(m["p"]) if "p" in m else Polygon(m["f"]) for m in M if m["k"] == 1 and m.get("w", 0) >= 6]); M += bays(); M += younger(road, [LineString(m["p"]) if "p" in m else Polygon(m["f"]) for m in M]); out = []
    for m in M:  # only on the street; a line that runs over an island or the kerb is cut there
        if "p" in m:
            l = LineString(m["p"]).simplify(.01); c = l if road.contains(l) else l.intersection(road)
            out += [{**{k: v for k, v in m.items() if k != "p"}, "p": np.round(q.coords, 3).tolist()} for q in getattr(c, "geoms", [c]) if q.geom_type == "LineString" and q.length > .25]
        else: out += [{**{k: v for k, v in m.items() if k != "f"}, "f": np.round(q.exterior.coords[:-1], 3).tolist()} for q in parts(Polygon(m["f"]).buffer(0).intersection(road), .01)]
    S = sports(); out += [{**{k: v for k, v in m.items() if k not in "pf"}, **{k: np.round(m[k], 3).tolist() for k in "pf" if k in m}} for m in S]; print(len(S), "marks of the running track and the soccer field")
    os.makedirs(os.path.join(WORK, "stage", "flat"), exist_ok=True)
    for g in (os.path.join(WORK, "marks.json"), os.path.join(WORK, "stage", "flat", "marks.json")): json.dump(out, open(g, "w"))
    M += S; l = lambda k: round(sum(LineString(m["p"]).length for m in out if m["k"] == k and "p" in m)); print("marks", len(out), "of", len(M), {k: l(k) for k in (1, 2, 3)}, "m of lines")
