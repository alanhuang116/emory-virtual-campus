"""The campus shuttle one can ride in: the skin of the traffic's bus with real door and window openings, a furnished cabin, door leaves and a steering wheel of their own.
Frame as in vehicles.py: front toward -Z, origin on the ground in the middle; s = metres from the front bumper = z + L / 2; +X is the kerb side."""
import hashlib, inspect, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from kit import *
from materials import ID as I
from art import cutout
import vehicles as V
from shapely.geometry import Polygon, box as bx
REG = {}; BUS = V.make("bus"); L = V.SPEC["bus"]["L"]; HALF = L / 2
FLOOR, DECK, AT = .36, .75, 6.80                                                      # low floor, platform over the rear axle, where it begins
LEFT = [(.46, 1.36), (1.72, 2.96), (3.10, 4.52), (4.66, 5.90), (6.02, 7.18), (7.30, 8.46), (8.58, 9.40)]; RIGHT = [(1.72, 2.96), (3.10, 4.52), (6.02, 7.18), (7.30, 8.46), (8.58, 9.40)]; DOORS = [(.50, 1.50), (4.70, 5.86)]; SILL, HEAD = .37, 2.40
wall = lambda s, y: float(BUS.hw(np.array(s), np.array(y)))


# ---- openings in the skin -------------------------------------------------------------------------------------------------------------------------------------------------
def split(m, ax, v):
    """Cut every face along the plane where coordinate `ax` equals v; neighbours stay in step because all of them are cut."""
    d = m.P[..., ax] - v; hit = (d.min(1) < -2e-4) & (d.max(1) > 2e-4)
    if not hit.any(): return m
    k = [V.pick(m, ~hit)]; P, T, N, M, S = [], [], [], [], []
    for i in np.flatnonzero(hit):
        n = 3 if np.allclose(m.P[i, 2], m.P[i, 3]) else 4; c = np.c_[m.P[i, :n], m.T[i, :n], m.N[i, :n]]; e = d[i, :n]
        for sg in (1, -1):
            o = []
            for a in range(n):
                b = (a + 1) % n
                if e[a] * sg >= 0: o.append(c[a])
                if e[a] * e[b] < 0: q = c[a] + (c[b] - c[a]) * (e[a] / (e[a] - e[b])); q[ax] = v; o.append(q)
            for a in range(1, len(o) - 1, 2): f = np.array([o[0], o[a], o[a + 1], o[min(a + 2, len(o) - 1)]]); P.append(f[:, :3]); T.append(f[:, 3:5]); N.append(f[:, 5:]); M.append(m.M[i]); S.append(m.S[i])
    r = Mesh(P, T, M, 0, S); r.N = np.array(N); r.N /= np.maximum(np.linalg.norm(r.N, axis=2, keepdims=True), 1e-9); return join([k[0], r])


def openings(m, holes, side, mat=None, whole=False):
    """Take the rectangles (s0, s1, y0, y1) out of one side of the skin, or give those faces another material."""
    far = m.P[..., 0].mean(1) * side > .9; r = V.pick(m, far)
    for s0, s1, y0, y1 in holes:
        for ax, v in ((2, s0 - HALF), (2, s1 - HALF), (1, y0), (1, y1)): r = split(r, ax, v)
    c = r.P.mean(1); n = whole | (np.abs(face_normals(r.P)[0][:, 0]) > .5); hit = np.zeros(len(r), bool)
    for s0, s1, y0, y1 in holes: hit |= n & (c[:, 2] > s0 - HALF) & (c[:, 2] < s1 - HALF) & (c[:, 1] > y0) & (c[:, 1] < y1)
    if mat is None: r = V.pick(r, ~hit)
    else: r.M[hit] = I[mat]
    return join([V.pick(m, ~far), r])


def rounded(a, b, y0, y1, r, n=3):
    """Closed path round a rectangle: points and directions away from the opening."""
    P, N = [], []
    for cx, cy, a0 in ((b - r, y1 - r, 0), (a + r, y1 - r, 90), (a + r, y0 + r, 180), (b - r, y0 + r, 270)):
        for t in np.linspace(0, 90, n + 1): w = np.radians(a0 + t); u = (np.cos(w), np.sin(w)); P.append((cx + r * u[0], cy + r * u[1])); N.append(u)
    return np.array(P), np.array(N)
def reveal(fn, path, prof, mat, S=40.):
    """Frame of an opening: the profile (outward from its edge, inward from the skin) runs round the path. fn(u, v, depth) -> xyz."""
    P, N = path; V_ = np.array([[fn(p[0] + n[0] * d, p[1] + n[1] * d, e) for d, e in prof] for p, n in zip(P, N)]); k = len(P); q = [[V_[i, j], V_[(i + 1) % k, j], V_[(i + 1) % k, j + 1], V_[i, j + 1]] for i in range(k) for j in range(len(prof) - 1)]; m = Mesh(q, None, I[mat], 0, S)
    c = V_.mean((0, 1)); f = V_[:, 0].mean(0) - np.array(fn(*P.mean(0), prof[0][1] + .3)); n = face_normals(m.P)[0]; ok = ((c - m.P.mean(1)) * n).sum(1) - .5 * (n @ f) > 0; return m if ok.mean() > .5 else m.flipped()
def on_side(sd): return lambda s, y, e: (sd * (wall(s, y) - e), y, s - HALF)
_Z = {}
def front(x, y):
    k = (round(abs(x), 3), round(y, 3))
    if k not in _Z: _Z[k] = V.on_surface(BUS, k[0], k[1], True)
    return _Z[k]
def on_front(x, y, e): return (x, y, front(x, y) + e)


# ---- furniture ---------------------------------------------------------------------------------------------------------------------------------------------------------------
SHELL = [(-.215, .392), (-.232, .414), (-.222, .440), (-.10, .430), (.06, .424), (.132, .440), (.166, .482), (.206, .660), (.246, .860), (.262, .950), (.280, .962), (.297, .944), (.276, .840), (.236, .640), (.202, .460), (.176, .404), (.12, .384), (-.05, .378)]
PAD1 = [(-.205, .438), (-.198, .462), (-.10, .456), (.05, .449), (.112, .456), (.118, .440), (.05, .424), (-.10, .430)]; PAD2 = [(.170, .498), (.200, .640), (.236, .815), (.247, .880), (.226, .880), (.208, .815), (.174, .640), (.150, .520), (.152, .500)]
def side_on(poly, w, mat, b=.010, S=50.): return prism(poly, w, I[mat], b, S).ry(-90)
def seat(q, back=True):
    """One moulded seat with cloth pads; hip above the origin, floor at y = 0, looking toward -Z."""
    if q: return join([box(.43, .06, .42, 0, I["busfabric"], (0, .40, -.02), foot=q > 1), Mesh([[(-.215, .45, .15), (.215, .45, .15), (.215, .95, .25), (-.215, .95, .25)]], None, I["busfabric"], 0, 30.), Mesh([[(.215, .40, .19), (-.215, .40, .19), (-.215, .96, .29), (.215, .96, .29)]], None, I["busseat"], 0, 30.), Mesh([[(-.215, .95, .25), (.215, .95, .25), (.215, .96, .29), (-.215, .96, .29)]], None, I["busseat"], 0, 30.)])
    return join([side_on(SHELL, .43, "busseat", .012), side_on(PAD1, .375, "busfabric", .010), side_on(PAD2, .375, "busfabric", .010)])
def pair(q, sd, deck):
    """Two seats beside the aisle with one leg, a rail under them and a handle for people who stand."""
    m = [seat(q).move(x, 0, 0) for x in (-.22, .22)]; e = -sd                               # e = toward the aisle
    if q == 0:
        m += [rod((-.42 * e, .345, .02), (e * .30, .345, .02), .020, 6, I["bussteel"]), rod((-.42 * e, .345, -.12), (e * .30, .345, -.12), .016, 6, I["bussteel"]), rod((e * .24, .345, .02), (e * .24, .005, .02), .024, 8, I["bussteel"], cap=False), box(.07, .012, .34, .004, I["busblack"], (e * .24, 0, .0)), box(.42, .030, .16, .008, I["busblack"], (0, .355, -.05))]
        m += [tube(fillet([(e * .07, .935, .272), (e * .07, 1.035, .300), (e * .385, 1.035, .300), (e * .385, .935, .272)], .045, 5), .0125, 8, I["busyellow"])]
    elif q == 1: m += [rod((e * .24, 0, .02), (e * .24, .36, .02), .024, 3, I["bussteel"], cap=False)]
    return join(m)


def plate(x0, x1, s0, s1, y, mat, nx=1, ns=1, up=True):
    """Level sheet, cut into pieces so that the shading has corners to live in."""
    X, Z = np.linspace(x0, x1, nx + 1), np.linspace(s0, s1, ns + 1) - HALF; q = [[(X[i], y, Z[j + 1]), (X[i + 1], y, Z[j + 1]), (X[i + 1], y, Z[j]), (X[i], y, Z[j])] for i in range(nx) for j in range(ns)]; m = Mesh(q, [[(p[0], p[2]) for p in f] for f in q], I[mat], 0, 30.); return m if up else m.flipped()
def sweep(prof, ss, mats, S=35.):
    """Panels along the bus from (x, y) points; seen from the inside of the cabin, for the kerb side; the other side is a mirror image."""
    q, m, t = [], [], []
    for a, b in zip(ss[:-1], ss[1:]):
        for i in range(len(prof) - 1): p0, p1 = prof[i], prof[i + 1]; q.append([(*p0, a - HALF), (*p0, b - HALF), (*p1, b - HALF), (*p1, a - HALF)]); m.append(I[mats[i]] if not isinstance(mats, str) else I[mats]); t.append([(a, 0), (b, 0), (b, np.hypot(*np.subtract(p1, p0))), (a, np.hypot(*np.subtract(p1, p0)))])
    r = Mesh(q, t, m, 0, S); n = face_normals(r.P)[0]; c = r.P.mean(1); r = r if ((np.c_[-c[:, 0], 1.55 - c[:, 1], 0 * c[:, 0]]) * n).sum() > 0 else r.flipped(); return join([r, r.mirror(0)])
def slab(xs, y0, y1, mat, b=.02): return prism([(x, HALF - s) for x, s in xs], y1 - y0, I[mat], b).rx(-90).move(0, (y0 + y1) / 2, 0)
def beam(a, b, r, mat, n=6): return tube(fillet([(x, y, s - HALF) for x, y, s in a], b, 3) if b else [(x, y, s - HALF) for x, y, s in a], r, n, I[mat])
def text(name, w, h, mat, ex=1.): r = V.rects()[name]; return quad((w / 2, 0, 0), (-w / 2, 0, 0), (-w / 2, h, 0), (w / 2, h, 0), I[mat], ((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])))


ROWS = [(-1, 3.20, 0), (-1, 3.98, 0), (-1, 4.76, 0), (-1, 5.54, 0), (-1, 6.30, 0), (1, 6.32, 0), (-1, 7.35, 1), (1, 7.35, 1), (-1, 8.13, 1), (1, 8.13, 1), (-1, 8.91, 1), (1, 8.91, 1)]; FLIP = (3.12, 3.58, 4.04); BENCH, BACK = 9.70, (-.92, -.46, 0., .46, .92)
def eyes():
    """Where passengers sit: x, height of the cushion, z and heading (degrees clockwise from straight ahead); the ones with the best view first."""
    o = []
    for sd, s, d in ROWS:
        for w in (1.02, .58): o.append((round((w > .8) * 1. + (not d) * .5 + (3.5 < s < 6.5) * .3, 2), (sd * w, (DECK if d else FLOOR) + .455, s - HALF, 0)))
    o += [(.2, (.93, FLOOR + .455, s - HALF, 270)) for s in FLIP] + [(.1, (x, DECK + .455, BENCH - HALF, 0)) for x in BACK]; o.sort(key=lambda t: -t[0]); return [tuple(round(float(v), 3) for v in p) for _, p in o]


def cabin(q):
    m = []; K = 0 if q == 0 else 1; ns = 8 if q == 0 else 2
    # floor, steps, platform
    m += [plate(-1.24, 1.24, .30, 1.55, FLOOR, "busfloor", 4 if q == 0 else 1, 2 if q == 0 else 1), plate(-.78, .78, 1.55, 2.75, FLOOR, "busfloor", 2 if q == 0 else 1), plate(-1.24, 1.24, 2.75, 6.50, FLOOR, "busfloor", 4 if q == 0 else 1, ns), plate(-1.24, -.365, 6.50, AT, FLOOR, "busfloor"), plate(.365, 1.24, 6.50, AT, FLOOR, "busfloor"), plate(-1.24, 1.24, AT, 7.15, DECK, "busfloor", 4 if q == 0 else 1), plate(-.81, .81, 7.15, 8.35, DECK, "busfloor", 2 if q == 0 else 1), plate(-1.24, 1.24, 8.35, 10.05, DECK, "busfloor", 4 if q == 0 else 1, 2 if q == 0 else 1)]
    m += [box(.73, .195, .32, .006 * (1 - K), I["busfloor"], (0, FLOOR, 6.65 - HALF), foot=True)] + [quad((x1, FLOOR, AT - HALF), (x0, FLOOR, AT - HALF), (x0, DECK, AT - HALF), (x1, DECK, AT - HALF), I["buswall"]) for x0, x1 in ((-1.24, -.365), (.365, 1.24))] + [quad((.365, FLOOR + .195, AT - HALF - .001), (-.365, FLOOR + .195, AT - HALF - .001), (-.365, DECK, AT - HALF - .001), (.365, DECK, AT - HALF - .001), I["busfloor"])]
    m += [box(.73, .010, .040, .002 * (1 - K), I["busyellow"], (0, y, s - HALF)) for y, s in ((FLOOR + .190, 6.512), (DECK - .004, AT + .018))] + [box(.045, .010, b - a - .02, .002 * (1 - K), I["busyellow"], (1.215, FLOOR - .003, (a + b) / 2 - HALF)) for a, b in DOORS] + [plate(1.19, 1.285, a, b, FLOOR - .004, "bussteel") for a, b in DOORS]
    # ceiling with coves and light bands
    top = 2.70; ss = np.linspace(.62, 10.25, 11 if q == 0 else 3); m.append(sweep([(1.215, 2.43), (1.06, 2.535), (.90, 2.625), (.865, 2.632), (.755, 2.655), (.735, 2.690), (.70, top), (0, top)] if q == 0 else [(1.215, 2.43), (.90, 2.625), (.755, 2.655), (0, top)], ss, ["buswall", "buswall", "busblack", "buslight", "busblack", "busceil", "busceil"] if q == 0 else ["buswall", "buslight", "busceil"]))
    # wheel boxes
    for sd in (-1, 1):
        for x0, h, l, y, s, b in ((.76, .72, 1.18, FLOOR, 2.15, .035 * (1 - K)), (.79, .34, 1.20, DECK, 7.75, .03 * (1 - K))): x1 = 1.285 + b; g = box(x1 - x0, h, l, b, I["buswall"], (sd * (x0 + x1) / 2, y, s - HALF), foot=True); m.append(V.pick(g, face_normals(g.P)[0][:, 0] * sd < .3))        # their tops run on through the lining, up to the skin
    m += [slab([(-1.23, 9.98), (1.23, 9.98), (1.23, 10.40), (-1.23, 10.40)], DECK, 1.46, "buswall", .02 * (1 - K))]
    # seats
    for sd, s, d in ROWS: m.append(pair(q, sd, d).move(sd * .80, DECK if d else FLOOR, s - HALF))
    m += [seat(q).move(x, DECK, BENCH - HALF) for x in BACK] + [box(2.30, .36, .34, .02 * (1 - K), I["buswall"], (0, DECK, BENCH + .02 - HALF), foot=True)] + [seat(q).ry(90).move(.93, FLOOR, s - HALF) for s in FLIP]
    # driver's place
    X = -.66; m += [slab([(-1.20, .16), (-.60, .075), (.60, .075), (1.13, .15), (1.13, .43), (.16, .46), (-.06, .58), (-.20, .66), (-1.20, .68)], FLOOR, 1.10, "busblack", .035 * (1 - K)), box(.52, .30, .46, .02 * (1 - K), I["busblack"], (X, FLOOR, 1.24 - HALF), foot=True), box(.48, .11, .48, .035 * (1 - K), I["busseat"], (X, FLOOR + .32, 1.22 - HALF)), box(.48, .66, .11, .040 * (1 - K), I["busseat"]).rx(-9).move(X, FLOOR + .42, 1.47 - HALF), box(.27, .19, .085, .030 * (1 - K), I["busseat"]).rx(-9).move(X, FLOOR + 1.09, 1.575 - HALF)]
    if q == 0:
        m += [box(.60, .17, .24, .055, I["busblack"], S=60.).rx(14).move(X, 1.09, .47 - HALF), quad((X + .24, 1.128, .600 - HALF), (X - .24, 1.128, .600 - HALF), (X - .24, 1.225, .575 - HALF), (X + .24, 1.225, .575 - HALF), I["darkglass"]).flipped(), tube([(X, .82, .50 - HALF), (X, 1.085, .735 - HALF)], .038, 8, I["busblack"]), box(.20, .62, .74, .035, I["busblack"], (-1.10, FLOOR, 1.08 - HALF)), box(.13, .012, .30, .004, I["bussteel"], (-1.10, .978, 1.02 - HALF))]
        for i in range(8): m.append(box(.020, .010, .024, .003, I[("busyellow", "white", "white", "extinguisher")[i % 4]], (-1.135 + .035 * (i % 3), .990, .92 + .045 * (i // 3) + .02 * (i % 2) - HALF)))
        for i, (x, y, r) in enumerate(((X - .13, 1.178, .040), (X + .02, 1.178, .040), (X + .14, 1.178, .026))): z = .588 - (y - 1.128) * .258 - HALF + .004; m.append(tube([(x + r * np.cos(a), y + r * np.sin(a), z - r * np.sin(a) * .258) for a in np.linspace(0, 2 * np.pi, 13)[:-1]], .0022, 3, I["white"], closed=True))
        # partition behind the driver, mirror, roof hatches, lamp housing over the windscreen, extinguisher
        p = lambda x: x; m += [box(.90, .92, .035, .008, I["buswall"], (-.77, FLOOR, 1.70 - HALF)), beam([(-.325, FLOOR, 1.70), (-.325, 2.68, 1.70)], 0, .019, "busyellow", 8), beam([(-1.21, 2.06, 1.70), (-.325, 2.06, 1.70)], 0, .014, "busyellow"), beam([(-.325, 1.02, 1.70), (-.325, 1.02, 1.12), (-.40, 1.02, 1.00)], .10, .016, "busyellow")]
        g = [(-1.20, 1.285, 1.70), (-.345, 1.285, 1.70), (-.345, 2.045, 1.70), (-1.20, 2.045, 1.70)]; g = [(x, y, s - HALF) for x, y, s in g]; m += [quad(*g, I["glass"]), quad(*g, I["glass"]).flipped()]
        m += [box(.30, .125, .030, .012, I["busblack"]).rx(10).move(-.10, 2.33, .40 - HALF), quad((-.235, 2.342, .4185 - HALF), (.035, 2.342, .4185 - HALF), (.035, 2.440, .4355 - HALF), (-.235, 2.440, .4355 - HALF), I["mirror"])] + [box(.62, .035, .62, .012, I["busceil"], (0, top - .034, s - HALF)) for s in (3.55, 8.50)] + [box(.10, .02, .03, .006, I["extinguisher"], (.20, top - .052, s - HALF)) for s in (3.55, 8.50)]
        m += [lathe([(.052, 0), (.055, .02), (.055, .30), (.040, .345), (.018, .36), (.018, .385), (.030, .39), (.030, .42), (0, .425)], 12, I["extinguisher"], (-.44, FLOOR + .06, 1.785 - HALF))]
        # the panel between windscreen and ceiling with a line of lamps that names the bus
        zf = front(0, 2.56) + .05; m += [grid(lambda u, v: ((1.16 - 2.32 * u), 2.555 + (top - 2.555) * v ** .8, front((1.16 - 2.32 * u) * .98, 2.555) + .045 + (.62 - HALF - zf + .045) * v), 10, 3, I["busblack"], 50.).flipped()]; m += [box(1.00, .135, .06, .012, I["busblack"], (0, top - .140, .66 - HALF)), text("led", .88, .110, "screen").ry(180).move(0, top - .1275, .6915 - HALF)]
        # bay for wheelchairs, notes
        m += [text("wheelchair", .16, .16, "signblue").ry(-90).move(wall(3.0, 1.2) - .040, 1.05, 2.90 - HALF), text("exit", .20, .083, "signgreen").ry(-90).move(1.200, 2.432, 1.00 - HALF).tf(np.eye(3)), text("exit", .20, .083, "signgreen").ry(-90).move(1.200, 2.432, 5.28 - HALF), text("hold", .72, .072, "signyellow").move(-.77, 1.13, 1.7185 - HALF).tf(np.diag([1, 1, 1]))]
        # poles, rails, straps, cord
        for x, s, y in ((-.365, 3.50, FLOOR), (-.365, 5.06, FLOOR), (.66, 4.58, FLOOR), (.66, 5.98, FLOOR), (.52, 2.62, FLOOR), (.365, 6.62, FLOOR), (-.365, 7.65, DECK), (.365, 7.65, DECK), (-.365, 9.21, DECK), (.365, 9.21, DECK)): m.append(beam([(x, y, s), (x, 2.69, s)], 0, .0165, "busyellow", 8))
        for x in (-.52, .52): m += [beam([(x, 2.69, 1.90 if x > 0 else 2.0), (x, 2.42, 2.0 if x > 0 else 2.1), (x, 2.42, 6.4), (x, 2.55, 7.0), (x, 2.55, 9.5), (x, 2.69, 9.6)], .06, .0155, "bussteel", 7)]
        for x in (-.52, .52):
            for s in (2.75, 3.25, 3.95, 4.55, 5.15, 5.80): m += [box(.026, .15, .004, 0, I["busblack"], (x, 2.268, s - HALF)), box(.034, .036, .040, .008, I["busblack"], (x, 2.402, s - HALF)), tube([(x, 2.272, s - HALF - .0), (x, 2.250, s - HALF + .028), (x, 2.172, s - HALF + .062), (x, 2.150, s - HALF + .050), (x, 2.150, s - HALF - .050), (x, 2.172, s - HALF - .062), (x, 2.250, s - HALF - .028)], .0085, 5, I["busblack"], closed=True)]
        for sd, w in ((-1, LEFT[1:]), (1, RIGHT)): pts = [(sd * (wall(s, 2.33) - .055 - .004 * (i % 2)), 2.335 - .012 * (i % 2), s - HALF) for i, s in enumerate(np.linspace(w[0][0], w[-1][1], 17)) if sd < 0 or not 4.55 < s < 5.95]; m += [tube(pts, .0030, 3, I["busyellow"], cap=False).ex(1)] if sd < 0 else [tube([p for p in pts if p[2] + HALF < 5], .0030, 3, I["busyellow"], cap=False).ex(1), tube([p for p in pts if p[2] + HALF > 5], .0030, 3, I["busyellow"], cap=False).ex(1)]
        m += [beam([(.655, 1.00, s), (1.17, 1.00, s)], 0, .0155, "busyellow") for s in (4.56, 6.00)] + [box(.50, .56, .022, .006, I["buswall"], (.91, FLOOR + .06, s - HALF)) for s in (4.585, 5.975)] + [tube(fillet([(.80, 1.10, 2.72 - HALF), (.80, 1.30, 2.70 - HALF), (.80, 1.30, 1.62 - HALF), (.80, 1.10, 1.60 - HALF)], .05, 3), .0145, 6, I["bussteel"])]
    # frames of windows, windscreen and doors
    PR = [(-.002, -.001), (.000, .036), (-.010, .046), (.026, .050), (.034, .038)]
    if q == 0:
        for sd, w in ((-1, LEFT), (1, RIGHT)):
            for a, b in w: m += [reveal(on_side(sd), rounded(a + .045, b - .045, 1.405, 2.255, .058, 6), PR, "busblack"), box(.030, .030, b - a - .09, 0, I["busblack"], (sd * (wall(a, 2.065) - .021), 2.050, (a + b) / 2 - HALF))]
        m += [reveal(on_front, rounded(-1.17, 1.17, 1.20, 2.52, .12, 6), [(-.002, 0), (.004, .040), (.030, .046), (.050, .038)], "busblack"), beam([(0, 1.20, front(0, 1.2) + HALF + .018), (0, 1.86, front(0, 1.86) + HALF + .018), (0, 2.52, front(0, 2.52) + HALF + .018)], 0, .017, "busblack", 4)]
    for a, b in DOORS: m += [reveal(on_side(1), rounded(a, b, SILL, HEAD, .012, 1), [(0, 0), (0, .075), (.05, .078), (.052, .036)] if q == 0 else [(0, 0), (0, .06)], "busblack")]
    if q == 0: m += [box(.055, .150, b - a + .20, .012, I["buswall"], (1.222, HEAD + .012, (a + b) / 2 - HALF)) for a, b in DOORS]
    return join([shade(x) if x.N is None else x for x in m])


# ---- letters as real shapes, crisp from near ---------------------------------------------------------------------------------------------------------------------------------
def letters(t, h, mat, face="serif", wght=500, track=.02, eps=.6, size=320):
    """Flat lettering looking toward -Z, centred, lower edge of the capitals at y = 0; h = height of the capitals."""
    from atlas import font
    from PIL import Image, ImageDraw
    from shapely import affinity as A
    f = font(face, size, wght); cap = -f.getbbox("H", anchor="ls")[1]; g, x = [], 0.
    for c in t:
        b = f.getbbox(c, anchor="ls"); w, h_ = int(b[2] - b[0]) + 16, int(b[3] - b[1]) + 16
        if c != " ":
            im = Image.new("L", (w, h_), 0); ImageDraw.Draw(im).text((8 - b[0], 8 - b[1]), c, font=f, fill=255, anchor="ls"); cs, hi = cv2.findContours((np.asarray(im) > 127).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); P = [cv2.approxPolyDP(k, eps, True)[:, 0].astype(float) for k in cs]
            for i, p in enumerate(P):
                if hi[0, i, 3] < 0 and len(p) > 2: q = Polygon(p, [P[j] for j in range(len(P)) if hi[0, j, 3] == i and len(P[j]) > 2]).buffer(0); g += [A.translate(k, x + b[0] - 8, b[1] - 8) for k in getattr(q, "geoms", [q]) if k.area > 30]
        x += f.getlength(c) + track * size
    m = join([cutout(A.scale(A.translate(k, -x / 2, 0), -h / cap, -h / cap, origin=(0, 0)), .0, I[mat], wall=False) for k in g]); return V.pick(m, face_normals(m.P)[0][:, 2] < 0)


def wrap(m, sd, s, y):
    """Lay flat lettering on the side of the bus."""
    m = shade(m)
    for v in (2.71, 2.765, 2.815, 2.86, 2.90): m = split(m, 1, v - y)              # the panel is curved from 2.7 m upward
    p = m.P.copy(); X = p[..., 0]; r = Mesh(p, None, m.M, 0, 60.); r.P = np.stack([np.zeros_like(X), p[..., 1] + y, (X if sd > 0 else -X) * 1. + s - HALF], 2); r.P[..., 0] = sd * (np.vectorize(wall)(r.P[..., 2] + HALF, r.P[..., 1]) + .004); n = face_normals(r.P)[0]; return r if n[:, 0].mean() * sd > 0 else r.flipped()


def shuttle(q):
    if q >= 2: V._M["bus"] = V._M.get("bus") or V.meshes("bus"); return V._M["bus"][1][q][0]
    V.rects(); mp = V.maps("bus"); P, U = I["paint"], I["under"]; b = V.skin("bus", q); lin = V.skin("bus", 1, .035); c = lin.P.mean(1); lin = V.pick(lin, (lin.M == P) & (c[:, 1] > .30)); dr = [(a, e, SILL, HEAD) for a, e in DOORS]; b = openings(b, dr, 1); lin = openings(lin, dr, 1)
    for sd in (-1, 1): lin = openings(lin, [(1.58, 2.72, .2, 1.07), (7.17, 8.33, .2, 1.07)], sd, whole=True)      # behind the wheel boxes
    if q == 0: hit = V.glassy(b, "bus", mp) & (b.M != U); gl = V.pick(b, hit).mat(I["carglass"]); b.M[hit & (b.M == P)] = I["paintbuscut"]
    else:                                                                             # real holes, so that the sun falls into the cabin: glass casts no shadow
        for sd, w in ((-1, LEFT), (1, RIGHT)): h = [(a + .045, e - .045, 1.405, 2.255) for a, e in w]; b = openings(b, h, sd, "carglass"); lin = openings(lin, h, sd)
        gl = None
        for ax, v in ((0, -1.12), (0, 1.12), (1, 1.24), (1, 2.48)): fr = V.pick(b, b.P[..., 2].mean(1) < -HALF + .6); b = join([V.pick(b, b.P[..., 2].mean(1) >= -HALF + .6), split(fr, ax, v)])
        k = b.P.mean(1); b.M[(k[:, 2] < -HALF + .5) & (np.abs(k[:, 0]) < 1.12) & (k[:, 1] > 1.24) & (k[:, 1] < 2.48) & (face_normals(b.P)[0][:, 2] < -.5)] = I["carglass"]
    b.M[b.M == P] = I["paintbus"]; m = [b, gl, lin.mat(I["cablining"]).flipped(), cabin(q)] + [shade(x) if x.N is None else x for x in BUS.fittings(q)]
    if q < 2: m += [shade(wrap(letters("Campus Shuttle", .30, "busink", eps=.9 if q == 0 else 5.), sd, 6.55 if sd > 0 else 5.6, 2.62)) for sd in (-1, 1)] + ([shade(wrap(letters("12", .13, "busink", "sans", 650), sd, 1.05, 2.60)) for sd in (-1, 1)] if q == 0 else [])
    return join([x for x in m if x is not None and len(x)])


# ---- moving parts ---------------------------------------------------------------------------------------------------------------------------------------------------------------
def leaf(q):
    """Door leaf .50 wide: hinge at the origin, leaf along +X, outside toward -Z."""
    W, H = .496, HEAD - SILL - .012; K, G = I["busdoor"], I["glass"]
    if q: m = [box(W, H, .03, 0, I["busdoor"], (W / 2, 0, 0))] if q > 1 else [cutout(bx(0, 0, W, H).difference(bx(.06, .12, W - .06, H - .09)), .032, K)]; return shade(join(m + ([quad((W - .05, .11, 0), (.05, .11, 0), (.05, H - .08, 0), (W - .05, H - .08, 0), G)] if q == 1 else [])))
    hole = lambda y0, y1: bx(.058 + .03, y0 + .03, W - .058 - .03, y1 - .03).buffer(.03, 3); f = cutout(bx(0, 0, W, H).difference(hole(.11, .60)).difference(hole(.66, H - .085)), .034, K); m = [f]
    for y0, y1 in ((.11, .60), (.66, H - .085)):
        g = quad((W - .056, y0, -.004), (.056, y0, -.004), (.056, y1, -.004), (W - .056, y1, -.004), G); m += [g, g.move(0, 0, .008).flipped()]
        P, N = rounded(.058, W - .058, y0, y1, .03); m += [reveal(lambda u, v, e, z=z: (u, v, z + e * (1 if z < 0 else -1)), (P, N), [(-.008, .004), (-.004, -.003), (.012, -.003), (.014, .002)], "busblack") for z in (-.017, .017)]
    m += [box(.014, H - .02, .044, .005, I["busblack"], (W + .001, .01, 0)), box(.012, H, .040, 0, I["busblack"], (-.004, 0, 0)), box(W - .02, .035, .040, .008, I["busblack"], (W / 2, -.004, 0)), tube(fillet([(.085, .86, .017), (.085, .86, .070), (W - .085, 1.20, .070), (W - .085, 1.20, .017)], .035, 3), .0125, 7, I["bussteel"])]
    return shade(join(m))
def helm(q):
    """Steering wheel: turns about +Y; .45 m."""
    R = .225; n = (28, 14, 8)[min(q, 2)]; c = [(R * np.cos(a), 0, R * np.sin(a)) for a in np.arange(n) / n * 2 * np.pi]; m = [tube(c, .0145, (8, 5, 3)[min(q, 2)], I["busblack"], closed=True)]
    if q < 2: m += [tube([(0, -.030, 0), (R * .5 * np.cos(a), -.022, R * .5 * np.sin(a)), (R * np.cos(a), 0, R * np.sin(a))], [.017, .014, .011], 5, I["busblack"], flat=(1.4, .6)) for a in np.radians((90, 205, 335))] + [lathe([(.050, -.050), (.058, -.030), (.052, -.012), (0, -.004)], 14 if q == 0 else 7, I["busblack"], cap=False)]
    return shade(join(m))


VER = hashlib.md5((inspect.getsource(sys.modules[__name__]) + inspect.getsource(V.Bus) + inspect.getsource(V.skin) + repr(V.SPEC["bus"])).encode()).hexdigest()
REG["shuttle"] = dict(fn=shuttle, lods=(18, 42, 90, 420), near=2, proxy=0, shade=(2.38, 10.4, .8), ao=2.0, car=1, beam=-HALF, eyes=eyes(), version=VER)
REG["shuttle_door"] = dict(fn=leaf, lods=(12, 42), near=1, ao=.5, ground=False, version=VER)
REG["shuttle_doorb"] = dict(fn=lambda q: leaf(q).mirror(0), lods=(12, 42), near=1, ao=.5, ground=False, version=VER)
REG["shuttle_helm"] = dict(fn=helm, lods=(5, 12, 24), ao=.3, ground=False, version=VER)
