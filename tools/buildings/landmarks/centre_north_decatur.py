"""North Decatur Building (1784 North Decatur Road, opened about 1997): six storeys of offices beside the Lowergate South deck. A curved curtain wall towards the car
park, white panels and square windows towards Lowergate Drive, a glazed stair tower at the street, and over the terrace of the sixth floor a free-standing white ring beam.

Numbers and sources: docs/buildings/centre-north-decatur.md. x runs north along the curved front, y west into the house towards Lowergate Drive; all heights are game heights.
The curve has the centre C; at(R, t) gives a point by radius and by the angle t from the axis of the curve (positive to the north). Uprights stand every 2.186 degrees,
th(n) is the angle of upright n, every sixth is a pair on the 30 ft grid of the columns. The footbridge to the deck is a model of its own (centre_decatur_footbridge.py)."""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rsph_parts import *

C, SM = (42.5, 42.0), 2.186
th = lambda n: 1.30 + SM * (n - 6)
at = lambda r, t: polar(C, r, t - 90)
F = (12.0, 16.48, 20.594, 24.708, 28.822, 32.936)                          # floors; storeys of 4.114 m above the second
LOW, SILL, HEAD, TOP = -.16, .71, 2.21, 3.64                               # rows of the glass above a floor: enamel, window, enamel with fine lines, white band
RM, RS, RR, RB, RP, RO, ZP = 41.0, 40.4, 39.1, 41.05, 41.3, 41.2, 33.30    # glass of the main front, of the south part, of the recess; shelves; parapet; ring beam; top of the parapet
NS, NA, NB, NE = -28.08, -6, .27, 16.36                                    # uprights where the south part begins, the recess begins, the main front begins and ends
YW, YB, ZB = 34.96, 33.86, 18.75                                           # west wall, glass of the open ground floor behind the columns, soffit over it
ZE, ZR, ZH, ZS = 30.95, 37.42, 41.48, 40.55                                # foot of the parapet, main roof, high roof, its underside
YN, X1, X2, X3 = 6.2, 80.8, 77.8, 74.9                                     # north part: east wall, the three steps of the north side
GRID = [34.29 + 9.144 * k for k in range(-2, 5)]                           # columns of the 30 ft grid
WHITE, WT, CREAM, UNDER = "stucco_bright", 112, "stucco_smooth", 150       # panels and their tint, soffits
MINT, MT, VIS, FR = "spandrel_mint", 176, "glass_petrol", "paint_white"      # enamelled glass, windows, frames
DECK, DT, HT, YT = "roof_membrane_grey", 84, 196, 255                       # roofing and its tint: main roof, high roof, yard of the plant
YH, XH, XY = 25.95, 33.31, 66.5                                            # back of the high roof, its corner there, where the roofing of the yard begins


def foot(b, a, c, below=.5):
    """Lowest drawn ground along a line, less a little."""
    t = np.linspace(0, 1, 9)[:, None]; q = np.array(a) + (np.array(c) - a) * t; return float(np.nanmin(b.ground(q[:, 0], q[:, 1]))) - below


def fine_lines(f, u0, u1, z0, z1, d, flat=False):
    """The rows in front of the ceilings: enamel in fine level stripes, nine centimetres apart."""
    n = int(round((z1 - z0 - .08) / .092)); s = (z1 - z0 - .08) / n
    with f.on() as p:
        for i in range(n): z = z0 + .04 + s * (i + .5); p.quad((u0, d - .006, z - .021), (u1, d - .006, z - .021), (u1, d - .006, z + .021), (u0, d - .006, z + .021), "spandrel_teal", tint=60, lod=FINE)
        y = -.09 if flat else d - .02; p.quad((u0, y, z0 + .03), (u1, y, z0 + .03), (u1, y, z1 - .03), (u0, y, z1 - .03), MINT, tint=60, lod=(1,))


def glaze(f, u0, u1, bars, zs, rows, *, half=(False, False), doors=None, use="office", depth=.07, room=None, far=True, flat=False):
    """One field of the curtain wall between u0 and u1. bars: positions of the uprights; zs: heights of the transoms from foot to head; rows: one letter per row from below:
    p pale enamel, l enamel with lines, v window. half: that end is an upright shared with the next facet. In the far stage a sheet of enamel with its strips of glass;
    far=False: nothing, the caller draws the far stage. flat: the wall is flat in the middle stage already."""
    w, h = u1 - u0, zs[-1] - zs[0]; n = len(bars) + 1; strong = {i: (.036, .055) for i, on in ((0, half[0]), (n, half[1])) if on}
    f.put(Glazing(w, h, [(x - u0) / w for x in bars] or 1, [(z - zs[0]) / h for z in zs[1:-1]] or 1, cap=(.066, .055), hcap=(.056, .045), mat=FR, mtint=112, glass=VIS, spandrel=[j for j, k in enumerate(rows) if k in "pl" and "v" in rows],
                  panels={} if "v" in rows else {(i, j): MINT for i in range(n) for j in range(len(rows))}, spandrel_mat=MINT, stint=MT, strong=strong, depth=depth, doors=doors, use=use, lod2=rows == "v" or doors is not None), (u0 + u1) / 2, zs[0], use=use, **({} if room is None else dict(room=room)))
    for j, k in enumerate(rows):
        if k == "l": fine_lines(f, u0 + .02, u1 - .02, zs[j], zs[j + 1], depth, flat)
    if not far or rows == "v" or doors: return
    q = [j for j, k in enumerate(rows) if k == "v"]; runs = [(zs[a], zs[c + 1]) for a, c in zip([j for j in q if j - 1 not in q], [j for j in q if j + 1 not in q])]
    with f.on() as p:
        if set(rows) != {"v"}: p.quad((u0, -.05, zs[0]), (u1, -.05, zs[0]), (u1, -.05, zs[-1]), (u0, -.05, zs[-1]), MINT, tint=MT - 30, lod=FAR)
    if runs: pictures(f, u0, u1, runs, VIS, use=use, y=-.13)


def storey(k, rows="pvl"):
    """Transoms of storey k (0 is the ground floor) and its rows."""
    z = F[k]; return [z + LOW, z + SILL, z + HEAD, z + TOP], rows


def modules(f, a, c, zs, rows, **k):
    """A facet between the uprights a and c: one light per module; at a pair of uprights the white strip between them stays free."""
    pair = [abs(n / 6 - round(n / 6)) < .01 for n in (a, c)]; m = [.07 if q else .005 for q in pair]; bars = [f.L * (n - a) / (c - a) for n in range(int(np.floor(a)) + 1, int(np.ceil(c - 1e-6)))]
    glaze(f, m[0], f.L - m[1], [u for u in bars if m[0] + .1 < u < f.L - m[1] - .1], zs, rows, half=tuple(not q for q in pair), far=False, flat=True, **k)


def afar(f, bars, zs, foot=16.32, cuts=()):
    """The curve from a distance: in the middle stage the white bars over the flat glass, in the far one a sheet of enamel with a strip of glass per storey. zs: (sill, head) of the windows, bars: (place, half width)."""
    with f.on() as p:
        for u, e in bars: p.quad((u - e, -.12, foot), (u + e, -.12, foot), (u + e, -.12, ZE), (u - e, -.12, ZE), FR, tint=112, lod=(1,))
        for z in [z for q in zs for z in q]: p.quad((0, -.11, z - .03), (f.L, -.11, z - .03), (f.L, -.11, z + .03), (0, -.11, z + .03), FR, tint=112, lod=(1,))
        p.quad((0, -.05, foot), (f.L, -.05, foot), (f.L, -.05, ZE), (0, -.05, ZE), MINT, tint=MT - 30, lod=FAR)
    pictures(f, 0, f.L, zs, VIS, y=-.13)


def wrap(r0, r1, a, c, step=1.0):
    """Plan ring between two radii and two angles."""
    n = max(2, int(round(abs(c - a) / step))); return arc(C, r1, a - 90, c - 90, n) + arc(C, r0, c - 90, a - 90, n)


# ---------------------------------------------------------------------------------------------------------------- walls
def curve(b):
    """The curved front: south part with light shelves, recess with the entrance, main front."""
    S, M = [NS] + list(range(-26, NA + 1, 2)), [NB] + list(range(2, 17, 2)) + [NE]; o = Outline()
    P = [at(RS, th(n)) for n in S]; Q = [at(RR, th(n)) for n in (-6, -4, -2, NB)]; R = [at(RM, th(n)) for n in M]; end = (59.25, YN)
    for p, q in zip(P, P[1:]): o.add("south", p, 36.5, foot(b, p, q))
    o.add("left", P[-1], ZE, foot(b, P[-1], Q[0]))
    for p in Q[:-1]: o.add("recess", p, ZE, 20.12)
    o.add("right", Q[-1], ZE, foot(b, Q[-1], R[0]))
    for p, q in zip(R, R[1:]): o.add("main", p, 33.2, foot(b, p, q))
    o.add("end", R[-1], 33.2, foot(b, R[-1], end))
    N = [("wall0", end, 33.2), ("wall", (60.9, YN), 37.5), ("n1", (X1, YN), 37.5), ("n1pier", (X1, 13.4), ZS), ("n1w", (X1, 16.7), ZS), ("n2", (X2, 16.7), 37.5), ("n2w", (X2, 26.4), 37.5), ("n3", (X3, 26.4), 37.5)]
    for (n, p, z), (_, q, _) in zip(N, N[1:] + [("", (X3, 27.6), 0)]): o.add(n, p, z, foot(b, p, q))
    w = b.walls(o.p + [(X3, 27.6)], o.z, o.f, WHITE, closed=False, name="curved front and north side", tint=WT, shadow=False, thrift=True)

    W = [(F[k] + SILL, F[k] + HEAD) for k in (1, 2, 3)] + [(29.53, ZE - .02)]; up = lambda f, a, c: [(f.L * (n - a) / (c - a), .07 if n % 6 == 0 else .035) for n in range(int(np.ceil(a - .01)), int(np.ceil(c - .01)))]
    for f, a, c in zip(o.all(w, "south"), S, S[1:]):
        for k in (1, 2, 3): modules(f, a, c, *storey(k))
        modules(f, a, c, [28.66, 29.53, ZE], "pv"); modules(f, a, c, [33.33, 35.19, 36.36], "vv"); afar(f, up(f, a, c), W + [(33.33, 36.36)])
    for f, a, c in zip(o.all(w, "recess"), (-6, -4, -2), (-4, -2, NB)):
        modules(f, a, c, storey(2)[0], "vvl", use="lobby"); modules(f, a, c, *storey(3)); modules(f, a, c, [28.66, 29.53, ZE - .02], "pv"); afar(f, up(f, a, c), [(20.43, F[2] + HEAD)] + W[2:], 20.43)
    for n, room in (("left", 3), ("right", 5)):
        f = o.of(w, n)
        for k in (1, 2, 3): glaze(f, .10, f.L - .06, [] if f.L < 1.6 else [f.L / 2], *storey(k), room=room + k, far=False, flat=True)
        glaze(f, .10, f.L - .06, [] if f.L < 1.6 else [f.L / 2], [28.66, 29.53, ZE - .02], "pv", room=room, far=False, flat=True); afar(f, [], W)
    for f, a, c in zip(o.all(w, "main"), M, M[1:]):
        for k in (1, 2, 3): modules(f, a, c, *storey(k))
        modules(f, a, c, [28.66, 29.53, ZE], "pv"); afar(f, up(f, a, c), W)
    f = o.of(w, "end")
    for k in (1, 2, 3): glaze(f, .08, f.L - .08, [], *storey(k), far=False, flat=True)
    glaze(f, .08, f.L - .08, [], [28.66, 29.53, ZE], "pv", far=False, flat=True); afar(f, [], W)
    for k in (2, 3, 4): w.band(F[k] - .47, Profile(0, 0).to(.05, 0).to(.05, .31).to(0, .31), WHITE, sides=[f.i for f in o.all(w, "main")] + [o.of(w, "end").i], tint=WT - 10, lod=FINE)
    for nm, ns in (("south", S), ("main", M)):                             # a dark joint between the pairs of uprights
        for f, a in zip(o.all(w, nm), ns):
            if abs(a / 6 - round(a / 6)) < .01:
                with f.on() as p: p.quad((0, -.004, 16.33), (.012, -.004, 16.33), (.012, -.004, ZE), (0, -.004, ZE), "paint_grey", lod=FINE)
    for f in o.all(w, "south"): joints(f, up=[(f.L - .01, 0, 16.3)], level=[(16.31, 0, f.L)] + ([(14.8, 0, f.L)] if f.z0 < 14.3 else []))

    # ---------------------------------------------------------------- north part
    f = o.of(w, "wall"); u = lambda x: f.u_of(x, YN); rb = [66.2 + 1.572 * i for i in range(10)]
    for k in range(1, 6): glaze(f, u(62.3), u(63.8), [], [F[k] + SILL, F[k] + HEAD], "v"); glaze(f, u(rb[0]), u(rb[-1]), [u(x) for x in rb[1:-1]], [F[k] + SILL, F[k] + HEAD], "v", room=20 + k)
    lv = [z + d for z in F[1:] for d in (LOW, SILL, HEAD)] + [37.05]; joints(f, up=[(u(x), 15, 37.45) for x in (61.9, 64.95)] + [(u(x), 15, F[1] + SILL) for x in rb[2:-1:2]] + [(u(x), F[k] + HEAD, F[k + 1] + SILL if k < 5 else 37.45) for k in range(1, 6) for x in rb[2:-1:2]], level=[(z, 0, f.L) for z in lv])
    f = o.of(w, "n1")
    for k in range(1, 6): glaze(f, .8, 7.0, [2.35, 3.9, 5.45], [F[k] + SILL, F[k] + HEAD], "v", room=30 + k)
    joints(f, up=[(3.9, 12, F[1] + SILL)] + [(3.9, F[k] + HEAD, F[k + 1] + SILL if k < 5 else 37.45) for k in range(1, 6)], level=[(z, 0, f.L) for z in lv]); f = o.of(w, "n1pier"); joints(f, up=[(1.65, 12, ZS)], level=[(z, 0, f.L) for z in lv])
    f = o.of(w, "n2"); g = 26.4 - .5 - 7.6 - 16.7; zg = [12.35, 12.8, 14.33, 15.2, 16.05]
    for k in range(1, 6): glaze(f, g + .0, g + 7.6, [g + 1.52 * i for i in range(1, 5)], *storey(k), room=40 + k)
    glaze(f, g, g + 7.6, [g + 1.52 * i for i in range(1, 5)], zg, "pvvl", room=40)
    for n, a, c in (("n2w", .3, 2.6), ("n1w", .7, 2.7)):
        f = o.of(w, n)
        for k in range(1, 6): glaze(f, a, c, [(a + c) / 2], *storey(k), room=50 + k)
        glaze(f, a, c, [(a + c) / 2], zg, "pvvl", room=50)
    return o, w


def entrance(b):
    """Storey of the entrance in the recess; the double door is not in the middle of a facet of the storeys above."""
    A = (-24.93, -20.56, -19.39, -14.38, -11.2); P = [at(RR, t) for t in A]; z0 = foot(b, P[0], P[-1]); w = b.walls(P, 20.12, z0, WHITE, closed=False, name="entrance", tint=WT, shadow=False); Z = [16.42, 17.17, 18.68, 20.12]
    glaze(w[0], .06, w[0].L - .005, [w[0].L / 2], Z, "vvl", half=(False, True), use="lobby", room=61); glaze(w[1], .005, w[1].L - .13, [], Z, "vvl", half=(True, False), use="lobby", room=61)
    f = w[2]; g = lambda t: f.L * (t + 19.39) / 5.01; d0, d1 = g(-18.28), g(-15.36); leaf = Leaf("g", (), stile=.11, kick=.0, handle="pull")
    glaze(f, .13, d0 - .03, [], Z[:3], "vv", use="lobby", room=62); glaze(f, d0 - .03, d1 + .03, [(d0 + d1) / 2], [Z[0], Z[2]], "v", doors={0: leaf, 1: leaf}, use="lobby", room=62); glaze(f, d1 + .03, f.L - .005, [], Z[:3], "vv", half=(False, True), use="lobby", room=62)
    glaze(f, .13, f.L - .005, [d0, (d0 + d1) / 2, d1], Z[2:], "l", half=(False, True), use="lobby", room=62)
    glaze(w[3], .005, w[3].L - .06, [], Z, "vvl", half=(True, False), use="lobby", room=63)
    m = np.array(at(RR, -16.82)); b.entrance = (float(m[0]), float(m[1])); return w


def west(b):
    """White wall towards Lowergate Drive, hung out over a glazed ground floor with round columns."""
    X = 71.3; w = b.walls([(X, 33.75), (X, YW), (7.1, YW), (6.45, YW), (6.45, 34.2)], 37.6, [ZB, ZB, foot(b, (7.1, YW), (6.45, YW)), foot(b, (6.45, YW), (6.45, 34.2))], WHITE, closed=False, name="west wall", tint=WT, shadow=False)
    f = w[1]; u = lambda x: X - x; sq = (8.38, 11.43, 14.48, 17.53, 20.57, 23.62)
    win = Glazing(1.45, 1.5, 1, 1, cap=(.06, .03), mat=FR, mtint=112, glass=VIS, depth=.16, use="office")
    for k in range(2, 6):
        z = F[k]; T = ([20.45] if k == 2 else [z + LOW]) + [z + SILL, z + HEAD, z + TOP]
        f.row(win, z + SILL, [u(x) for x in sq] + [u(69.35)])
        if k == 2:
            with f.on() as p: a, c = u(32.23) - 1.57, u(32.23) + 1.57; p.quad((a, .30, 20.46), (c, .30, 20.46), (c, .30, 24.32), (a, .30, 24.32), "shadow_void")     # behind the front of the footbridge
            f.put(Void(3.14, 3.86, passage=False, depth=.30), u(32.23), 20.46); glaze(f, u(30.62), u(25.88), [u(28.96), u(27.43)], T, "pvl", room=70)
        else: glaze(f, u(33.5), u(25.88), [u(25.88 + 1.524 * i) for i in (4, 3, 2, 1)], T, "pvl", room=70 + k)
        glaze(f, u(41.88), u(35.79), [u(35.79 + 1.524 * i) for i in (3, 2, 1)], T, "pvl", room=80 + k)
        glaze(f, u(66.27), u(44.93), [u(44.93 + 1.524 * i) for i in range(13, 0, -1)], [z + SILL, z + HEAD], "v", room=90 + k)
    lv = [z + d for z in F[2:] for d in (-.15, SILL, HEAD)]; ups = (9.91, 12.95, 16.0, 19.05, 22.1, 25.2, 34.6, 43.41, 47.98, 51.03, 54.07, 57.12, 60.17, 63.22, 67.4)
    joints(f, up=[(u(x), ZB, 37.55) for x in ups] + [(u(25.88 + 1.524 * i), ZB, 20.2) for i in (1, 2, 3, 4, 7.5, 8.5, 9.5)], level=[(z, 0, f.L) for z in lv] + [(20.16, u(41.88), u(25.88))])
    b.sweep([(X, YW), (6.45, YW)], Profile(-.9, ZR + .02).to(.06, 37.86).to(.06, 37.60).to(0, 37.60), "metal_panel_light", lod=MID, tint=140)

    # ---------------------------------------------------------------- the ground floor under it
    z0 = min(foot(b, (7.1, YB), (40, YB)), foot(b, (40, YB), (X, YB))); g = b.walls([(X, 33.7), (X, YB), (7.1, YB), (7.1, YW)], ZB, z0, WHITE, closed=False, name="ground floor behind the columns", tint=WT, shadow=False); f = g[1]
    pictures(f, 0, f.L - .1, [(12.80, 15.20), (17.27, ZB - .02)], VIS, y=-.13)
    with f.on() as p: p.quad((0, -.05, 11.9), (f.L, -.05, 11.9), (f.L, -.05, ZB), (0, -.05, ZB), MINT, tint=MT - 30, lod=FAR)
    Z = [11.90, 12.80, 14.33, 15.20, 16.05]; j = lambda i: 25.91 + 1.524 * i; leaf = Leaf("g", (), stile=.10, kick=.0, handle="pull")
    for n, i in enumerate(range(-12, 30, 6)):
        a, c = j(i), min(j(i + 6), 71.12); bars = [u(j(q)) for q in range(i + 5, i, -1) if j(q) < c - .3]; k = dict(half=(c < 71, i > -12), use="office")
        glaze(f, u(c) + .005, u(a) - .005, bars, [16.34, 17.27, ZB - .02], "pv", room=110 + n, far=False, **k)
        if i == 0:                                                         # the entrance of the police between the fourth and the fifth upright
            glaze(f, u(j(6)) + .005, u(j(5)), [], Z, "pvvl", half=(True, True), room=120, far=False); glaze(f, u(j(3)), u(j(0)) - .005, [u(j(2)), u(j(1))], Z, "pvvl", half=(True, True), room=121, far=False)
            glaze(f, u(j(5)) + .002, u(j(3)) - .002, [u(33.05), u(32.05), u(31.05)], [11.92, 14.33], "v", doors={1: leaf, 2: leaf}, room=122, use="lobby"); glaze(f, u(j(5)) + .002, u(j(3)) - .002, [u(j(4))], Z[2:], "vl", room=122, use="lobby", far=False)
        elif i == -12:                                                     # a single door at the south end
            glaze(f, u(j(-6)) + .005, u(j(-11)), [u(j(q)) for q in range(-7, -11, -1)], Z, "pvvl", half=(True, True), room=123, far=False)
            glaze(f, u(j(-11)) + .002, u(a) - .005, [u(j(-11)) + 1.0], [11.92, 14.33], "v", doors={0: leaf}, room=124, use="lobby"); glaze(f, u(j(-11)) + .002, u(a) - .005, [], Z[2:], "vl", room=124, far=False)
        else: glaze(f, u(c) + .005, u(a) - .005, bars, Z, "pvvl", room=130 + n, far=False, **k)
    lid(b, [(7.1, YB), (X, YB), (X, YW), (7.1, YW)], ZB, CREAM, down=True, tint=UNDER)
    for x in GRID + [70.87]: round_post(b, x, 34.32, foot(b, (x - .4, 34.3), (x + .4, 34.6)), ZB, .39, WHITE, n=(20, 8, 0), tint=WT + 10)
    b.sweep([(X, YB), (33.53, YB)], Profile(0, z0).to(.05, z0).to(.05, 11.88).to(0, 11.90), "concrete_smooth", lod=MID); b.sweep([(30.48, YB), (9.15, YB)], Profile(0, z0).to(.05, z0).to(.05, 11.88).to(0, 11.90), "concrete_smooth", lod=MID)
    return w


def towers(b):
    """The two stair towers: a nose of glass towards the street at the southern one, a strip of glass in the west wall of the northern one."""
    zt, zg, G = 41.72, 40.95, F + (37.05,); T = lambda z0: sorted({round(z, 3) for z in [z0] + [q + d for q in G for d in (LOW, SILL, HEAD)] if z0 - .001 < z < zg - .4}) + [zg]
    N = [(-.32, 33.74), (-.32, 30.84), (1.0, 30.84), (1.0, 30.3), (3.83, 30.3), (7.1, 30.3), (7.1, 34.2), (1.0, 34.2), (1.0, 33.74)]      # a nose of glass between two white walls that stand out half a metre
    s = b.walls(N, zt, [ZR - .1 if i in (4, 5) else foot(b, p, q) for i, (p, q) in enumerate(zip(N, N[1:] + N[:1]))], WHITE, name="south stair tower", tint=WT, shadow=False)
    zs = T(12.71); kind = lambda z: "p" if any(abs(z - q - LOW) < .01 for q in G) else "l" if any(abs(z - q - HEAD) < .01 for q in G) else "v"
    rows = "".join(kind(z) for z in zs[:-1]); f = s[0]; n = len(zs) - 1       # towards the street one looks into the stairs; pale enamel only at the corner and beside the last strip
    f.put(Glazing(f.L - .04, zg - zs[0], [(x - .02) / (f.L - .04) for x in (.54, 2.32, 2.66)], [(z - zs[0]) / (zg - zs[0]) for z in zs[1:-1]], cap=(.066, .055), hcap=(.056, .045), mat=FR, mtint=112, glass=VIS, panels={(i, j): MINT for i in (0, 2) for j in range(n)}, stint=MT - 60, depth=.07, use="stair", lod2=False), f.L / 2, zs[0], use="stair", room=7)
    pictures(f, .54, 2.32, [(zs[0], zg)], VIS, use="stair", y=-.13); pictures(f, 2.66, f.L, [(zs[0], zg)], VIS, use="stair", y=-.13)
    glaze(s[8], .05, s[8].L - .02, [], zs, rows, use="stair", room=7); glaze(s[1], .02, s[1].L - .05, [], [z for z in zs if z > 14], "".join(kind(z) for z in zs[:-1] if z > 14), use="stair", room=7)
    f = s[6]; glaze(f, .92, 1.36, [], [z for z in zs if z > 12.6], "".join(kind(z) for z in zs[:-1] if z > 12.6), use="stair", room=8)
    f.put(Door(1.0, 2.12, leaves=1, leaf=Leaf("p", (), handle="lever"), mat="paint_white", frame=.06, depth=.09, use="stair", kind="exit", lod2=False), 2.35, 11.94)
    with f.on() as p: p.box(5.44, 5.72, -.10, 0, 12.35, 12.66, "paint_grey", skip="B", lod=FINE)
    lv = [z + d for z in G for d in (LOW, SILL, HEAD)] + [zg + .02]; joints(f, up=[(3.50, 12, zt)], level=[(z, .0, f.L) for z in lv]); joints(s[3], up=[(1.4, 15, zt)], level=[(z, 0, s[3].L) for z in lv if z > 12.6])
    joints(s[4], level=[(zg + .02, 0, s[4].L)]); joints(s[5], up=[(1.95, ZR, zt)], level=[(zg + .02, 0, s[5].L)]); [joints(s[i], level=[(z, 0, s[i].L) for z in lv if z > 12.6]) for i in (2, 7)]
    b.flat_roof(N, zt - .2, "roof_membrane", parapet=.2, thick=.25, wall_mat=WHITE, tint=6)

    n = b.walls([(70.8, 33.75), (70.8, 27.6), (X3, 27.6), (X3, 33.75)], zt, [ZR - .1, ZR - .1, foot(b, (X3, 27.6), (X3, 33.75)), foot(b, (70.8, 33.75), (X3, 33.75))], WHITE, name="north stair tower", tint=WT, shadow=False)
    f = n[3]; zs = T(12.6); rows = "".join(kind(z) for z in zs[:-1]); glaze(f, .8, 3.5, [2.15], [zs[0]] + zs[3:], "v" + rows[3:], use="stair", room=9); f = n[2]
    joints(f, up=[(2.05, 11, zt), (4.1, 11, zt)], level=[(z, 0, f.L) for z in lv]); b.flat_roof([(70.8, 27.6), (X3, 27.6), (X3, 33.75), (70.8, 33.75)], zt - .2, "roof_membrane", parapet=.2, thick=.25, wall_mat=WHITE, tint=6)


# ---------------------------------------------------------------------------------------------------------------- what is swept along the curve
def bands(b):
    """Light shelves, parapet of the terrace, ring beam."""
    a0, a1, a2, a3 = -73.55, th(NA), th(NB), 23.9
    for z, r in ((20.12, 40.95), (24.24, RB), (28.35, RB)):
        rec = 40.45 if z < 21 else r; ring = arc(C, r, a0 - 90, a1 - 90, 22) + ([] if rec == r else arc(C, rec, a1 - 90, a1 - 90, 0)) + arc(C, rec, a1 - 90 + .01, a2 - 90, 7) + arc(C, RR - .02, a2 - 90, a1 - 90, 4) + arc(C, RS - .05, a1 - 90 - .01, a0 - 90, 11)
        slots = [[at(r - .40, t - .74), at(r - .21, t - .74), at(r - .21, t + .74), at(r - .40, t + .74)] for t in [th(n + .5) for n in range(-28, -6 if z < 21 else 0)]]
        b.extrude(ring, z, z + .31, WHITE, holes=[ccw(s)[::-1] for s in slots], bottom=True, tint=WT, lod=FINE, bevel=0); b.extrude(ring, z, z + .31, WHITE, bottom=True, tint=WT, lod=(1,), tol=(0, .05, .4), bevel=0)
        q = arc(C, r, a0 - 90, a1 - 90, 9) + arc(C, rec, a1 - 90 + .01, a2 - 90, 2)
        for p, s in zip(q, q[1:]): b.quad((*p, z), (*s, z), (*s, z + .31), (*p, z + .31), WHITE, tint=WT, lod=FAR)
    way = lambda r, a, c, s=1.05: arc(C, r, a - 90, c - 90, int(round((c - a) / s)))
    b.sweep(way(RP, a0, a1), Profile(-.92, ZE).to(0, ZE).to(0, ZP).to(-.92, ZP), WHITE, tint=WT, tol=(0, .04, .3), path_tol=(0, .05, .5)); b.sweep(way(RP, a1, a3), Profile(-.34, ZE).to(0, ZE).to(0, ZP).to(-.36, ZP).to(-.36, 33.20), WHITE, tint=WT, tol=(0, .04, .3), path_tol=(0, .05, .5))
    e = at(RP, a3); b.sweep([e, (e[0] + .03, YN)], Profile(-.34, ZE).to(0, ZE).to(0, ZP).to(-.36, ZP).to(-.36, 33.20), WHITE, tint=WT, lod=MID)
    lid(b, wrap(RR - .05, RP - .3, a1, a2, 2.0), ZE + .004, CREAM, down=True, tint=UNDER)
    for k in range(-13, 12):                                               # joints of the parapet panels, 10 ft apart, and the small lights over every second or third
        t = -22.34 + 4.19 * k
        if not a0 < t < a3: continue
        with b.at(*at(RP, t), 0, rot=t) as p:
            p.quad((-.009, -.004, ZE), (.009, -.004, ZE), (.009, -.004, ZP), (-.009, -.004, ZP), "paint_grey", lod=FINE); p.quad((-.009, .9 if t < a1 else .33, ZE - .002), (.009, .9 if t < a1 else .33, ZE - .002), (.009, 0, ZE - .002), (-.009, 0, ZE - .002), "paint_grey", lod=FINE)
            if k in (-6, -3, 0, 2, 3, 5, 6, 8, 9): p.box(-.075, .075, -.09, 0, 32.72, 32.87, "aluminium", skip="B", lod=FINE)
    g = way(RP + .004, a0, a3, 1.05)
    for p, q in zip(g, g[1:]): b.quad((*p, 32.611), (*q, 32.611), (*q, 32.629), (*p, 32.629), "paint_grey", lod=FINE)
    # ---------------------------------------------------------------- ring beam: edge of the roof in the south, free in front of the terrace
    b.sweep(way(RO, a0, a1), Profile(-.86, 36.42).to(0, 36.42).to(0, 37.4).to(-.6, ZR + .01), WHITE, tint=WT - 6, tol=(0, .04, .3), path_tol=(0, .05, .5)); b.sweep(way(RO, a1, 25.2), Profile(-.45, 37.4).to(-.45, 36.42).to(0, 36.42).to(0, 37.4).to(-.45, 37.4), WHITE, tint=WT - 6, tol=(0, .04, .3), path_tol=(0, .05, .5))
    e, i = np.array(at(RO, 25.2)), np.array(at(RO - .45, 25.2)); b.extrude([tuple(e), (60.95, YN), (60.4, YN), tuple(i)], 36.42, 37.4, WHITE, bottom=True, tint=WT - 6, lod=MID, bevel=0)
    for t in [-14.22 - 4.33 * k for k in range(14)] + [-10.75, -9.89, -5.58, -1.25, 1.0, 1.6, 3.1, 7.38, 11.69, 13.9, 14.5, 16.0, 20.4]:
        if t > a0:
            with b.at(*at(RO, t), 0, rot=t) as p: p.quad((-.008, -.004, 36.42), (.008, -.004, 36.42), (.008, -.004, 37.4), (-.008, -.004, 37.4), "paint_grey", lod=FINE)
    for t in (-10.8, 1.3, 14.2): q = at(RO - .22, t); round_post(b, *q, 33.2, 36.42, .245, WHITE, n=(16, 6, 0), collide=False, tint=WT)
    for t, x in ((-11.0, 34.4), (1.1, 43.3), (14.0, 52.45), (23.6, 60.4)):  # square beams from the ring back to the columns of the house
        q = np.array(at(RO - .45, t)); d = np.array([x, 7.0]) - q; L = float(np.hypot(*d))
        with b.at(*q, 0, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as p: p.box(-.02, L, -.14, .14, 36.95, 37.25, FR, skip="LR", lod=MID, tint=130)


def upper(b):
    """Set-back storey behind the terrace, high roof with its wide eaves, the open yard of the cooling plant."""
    e = [at(RS, th(NA)), (26.2, 6.7), (26.2, 7.6), (35.26, 7.6)]; w = b.walls(e, 37.2, 33.1, WHITE, closed=False, name="return of the terrace", tint=WT, shadow=False, collide=False)
    glaze(w[0], .08, w[0].L - .05, [w[0].L / 2], [33.33, 35.19, 36.36], "vv", room=141); glaze(w[1], .05, w[1].L - .05, [], [33.33, 35.19, 36.2], "vv", room=141); glaze(w[2], .05, w[2].L - .06, [1.52 * i for i in range(1, 6)], [33.33, 35.19, 36.2], "vv", room=142)
    H = [(26.45, 7.0), (35.26, 7.0), (35.26, 7.5), (61.9, 7.5), (61.9, 16.4), (62.6, 16.4), (62.6, YH), (XH, YH)]; h = b.walls(H, ZS, [36.2, 36.2, 33.1, 37.3, 37.3, 37.3, 37.3, 36.2], WHITE, name="high storey", tint=WT, shadow=False, collide=False); f = h[0]
    joints(f, up=[(1.66, 36.2, ZS), (4.66, 36.2, ZS)], level=[(37.1, 0, f.L)]); lid(b, [(26.45, 7.0), (35.26, 7.0), (35.26, 7.6), (26.65, 7.6)], 36.2, CREAM, down=True, lod=MID, tint=UNDER)
    f = h[2]; u = lambda x: x - 35.26
    for i, (a, c) in enumerate(((35.36, 42.8), (44.0, 52.0), (53.1, 60.6))): glaze(f, u(a), u(c), [u(a) + (c - a) * q / 5 for q in range(1, 5)], [33.65, 35.19, 36.58], "vv", room=150 + i)
    for a, c in ((35.36, 42.85), (43.85, 52.0), (53.0, 60.6)):             # screen of horizontal slats in front of the plant
        f.put(Panel(c - a, 2.1, "shadow_void", .30, lod2=False), u((a + c) / 2), 38.1)
        with f.on() as p:
            for i in range(11): z = 38.16 + .19 * i; p.quad((u(a), .02, z), (u(c), .02, z), (u(c), -.02, z + .09), (u(a), -.02, z + .09), "aluminium", lod=FINE, tint=112); p.quad((u(a), .02, z), (u(a), .13, z), (u(c), .13, z), (u(c), .02, z), "aluminium", lod=FINE, tint=60)
            p.quad((u(a), 0, 38.1), (u(c), 0, 38.1), (u(c), 0, 40.2), (u(a), 0, 40.2), "louver", tint=215, lod=(1,), uv=np.array([(0, 0), (c - a, 0), (c - a, 1.2), (0, 1.2)]))
            for i in range(20):
                x = 35.6 + 1.53 * i
                if a < x < c: p.box(u(x) - .04, u(x) + .04, -.06, .10, 38.1, 40.2, FR, skip="BTD", lod=FINE, tint=112)
    joints(f, up=[(u(x), 36.6, 38.1) for x in (38.6, 41.7, 47.0, 50.0, 55.6, 58.7)]); s = h[5]; joints(s, up=[(s.L / 2, ZR, ZS)], level=[(39.0, 0, s.L)]); s = h[6]; joints(s, up=[(3.05 * i, ZR, ZS) for i in range(1, 10)], level=[(39.0, 0, s.L)])
    # ---------------------------------------------------------------- roof plates
    S = [(26.2, 6.3), (81.0, 6.0), (81.0, 16.45), (62.6, 16.45), (62.6, YH), (XH, YH)]; hole = [(61.9, 7.4), (79.3, 7.4), (79.3, 14.9), (61.9, 14.9)]
    b.extrude(S, ZS, ZH, WHITE, holes=[hole[::-1]], top=False, tint=WT - 8, bevel=0, tol=(0, .02, .1)); lid(b, S, ZH, DECK, holes=[hole], tint=HT); lid(b, S, ZS, CREAM, down=True, holes=[hole], tint=UNDER)
    for x in range(27, 81, 3):
        y0 = 6.3 - .3 * (x - 26.2) / 54.8
        with b.at(x, y0, 0) as p: p.quad((-.008, -.006, ZS), (.008, -.006, ZS), (.008, -.006, ZH), (-.008, -.006, ZH), "paint_grey", lod=FINE); p.quad((-.008, 1.1, ZS - .002), (.008, 1.1, ZS - .002), (.008, .02, ZS - .002), (-.008, .02, ZS - .002), "paint_grey", lod=FINE)
    for x, y, z in ((34.55, 7.05, 33.2), (43.3, 7.05, 33.2), (52.5, 7.05, 33.2), (61.2, 7.05, 33.2), (70.87, 7.05, ZR), (80.1, 7.05, ZR), (70.87, 15.8, ZR)): round_post(b, x, y, z, ZS, .40, WHITE, n=(20, 9, 4), collide=False, tint=WT + 6)   # the last one stands between tower and chiller, where the yard is open
    T = arc(C, RO, th(NA) - 90, 23.9 - 90, 12) + [(59.2, YN), (60.9, YN), (61.3, 7.5), (35.26, 7.5), (35.26, 7.6), (26.2, 7.6), (26.2, 6.7)]; lid(b, T, 33.2, "roof_gravel", tint=235); b.walls([(61.3, 7.5), (60.9, YN)], 37.5, 33.1, WHITE, closed=False, name="end of the terrace", tint=WT, shadow=False, collide=False)
    main = [(3.83, 30.3)] + arc(C, RO - .55, -73.2 - 90, th(NA) - 90, 11) + [(26.2, 6.7), (26.45, 7.0), (XH, YH), (62.6, YH), (XY, YH), (XY, YW), (6.45, YW), (6.45, 34.2), (7.1, 34.2), (7.1, 30.3)]
    yard = [(62.6, YH), (62.6, 16.4), (61.9, 16.4), (61.9, 7.5), (60.9, 7.5), (60.9, YN), (X1, YN), (X1, 16.7), (X2, 16.7), (X2, 26.4), (X3, 26.4), (X3, 27.6), (70.8, 27.6), (70.8, 33.75), (71.3, 33.75), (71.3, YW), (XY, YW), (XY, YH)]
    lid(b, main, ZR, DECK, tint=DT); lid(b, yard, ZR, DECK, tint=YT)
    b.box(73.9, 74.32, 16.75, 25.9, ZR - .02, ZR + .22, "metal_panel_light", skip="D", lod=MID, tint=140)                      # raised joint across the roof, in line with the stair tower
    for r in (S, hole[::-1]): b.sweep(r, Profile(-.14, ZH - .01).to(-.14, ZH + .09).to(.025, ZH + .09).to(.025, ZH - .09), "metal_panel_light", closed=True, lod=MID, tint=150)   # low metal edge
    with b.at(61.35, 16.2, ZH, rot=-45.5) as p: p.box(-1.45, 1.45, -.13, .13, 0, .82, WHITE, skip="D", lod=ALL, tint=WT)        # low wall set slantwise beside the cooling tower
    for a, c in ([(X1, 16.7), (X2, 16.7)], [(X2, 16.7), (X2, 26.4)], [(X2, 26.4), (X3, 26.4)], [(60.95, YN), (X1, YN)], [(X1, YN), (X1, 13.4)]): b.sweep([a, c], Profile(-.35, ZR).to(-.35, 37.56).to(.05, 37.56).to(.05, 37.40).to(0, 37.40), "metal_panel_light", lod=MID, tint=140)
    # ---------------------------------------------------------------- the yard seen from the car park: thin posts and a low rail under the plate
    for k in range(12): x = 62.75 + 1.524 * k; b.box(x - .035, x + .035, 7.2, 7.27, 37.5, ZS, FR, skip="TB", lod=FINE)
    for y in (8.8, 10.3, 11.8, 13.3): b.box(79.9, 79.97, y - .035, y + .035, 37.5, ZS, FR, skip="TB", lod=FINE)
    for z in (37.72, 38.0): b.bar([(61.4, 7.15, z), (79.9, 7.15, z), (79.9, 13.4, z)], .05, .05, FR, lod=FINE)
    solar(b)


def solar(b):
    """Two fields of solar panels, laid in 2024 at the latest: rows across the house, tilted ten degrees to the south. Rows and panels counted in the photographs of June 2024 and October 2025, for each row from the south
    (panels left out at the west end, panels); one is missing round a vent. Pale spots between the rows at every joint: ballast blocks."""
    A = [(1, 4), (0, 6), (0, 7), (0, 8), (0, 9), (0, 10), (0, 10), (0, 11), (0, 12), (0, 12), (0, 12), (0, 11), (0, 9), (0, 7), (0, 6), (0, 3), (0, 2), (0, 2)]
    B = [(3, 5)] + [(0, 8)] * 6 + [(0, 7), (0, 4, 5, 3), (0, 8), (0, 8), (3, 5), (3, 5), (4, 3)]
    for rows, x0, top, z in ((A, 8.3, 33.4, ZR), (B, 39.3, 24.0, ZH)):
        for i, r in enumerate(rows):
            x = x0 + 1.533 * i
            for s, n in zip(r[::2], r[1::2]):
                y1 = top - 2.03 * s; y0 = y1 - 2.03 * n; q = [(x + 1.0, y0, z + .33), (x + 1.0, y1, z + .33), (x, y1, z + .14), (x, y0, z + .14)]
                b.quad(q[3], q[0], q[1], q[2], "solar_array", uv=np.array([(0, 0), (0, 1.05), (n * 2.03, 1.05), (n * 2.03, 0)])); b.quad((x + 1.05, y0, z), (x + 1.05, y1, z), (x + 1.0, y1, z + .33), (x + 1.0, y0, z + .33), "metal_panel_dark", lod=MID)
                for k in range(n + 1): b.box(x + 1.09, x + 1.47, y1 - 2.03 * k - .24, y1 - 2.03 * k + .24, z, z + .1, "walk_concrete", skip="D", lod=FINE)


def forecourt(b):
    """Landing in front of the entrance and the walk to it, with the black railing on its north side."""
    f = [at(RR + .02, t) for t in np.linspace(-24.93, -11.2, 6)]; land = f + [at(41.3, -11.2), (34.3, -1.1), (33.4, -2.9), (32.15, -3.7), (32.15, -5.0), (28.9, -5.0), (28.9, -.5), at(41.3, -24.93)]
    z = 16.40; b.poly([(*p, z) for p in ccw(land)], "walk_concrete", lod=ALL); b.collide([(*p, z) for p in ccw(land)], earcut_ring(ccw(land)))
    r = [(34.35, 1.55), (34.3, -1.1), (33.4, -2.9), (32.15, -3.7), (32.15, -13.3)]; g = [z, z, z, z, min(z, float(b.ground(31.6, -13.3)) + .02)]
    skirt(b, [(28.9, -.5), (28.9, -5.0), (32.15, -5.0), (32.15, -3.7), (33.4, -2.9), (34.3, -1.1), at(41.3, -11.2)], z, "walk_concrete")
    L = [(x, y, h) for (x, y), h in zip(r, g)]
    with b.at(0, 0, 0, lod=FINE) as p: p.handrail(L, kind="bars", rails=6, h=1.02, mat="paint_black", post=1.25, collide=True, flange=False)
    for h in (.35, .7, 1.0): b.bar([(x, y, z_ + h) for x, y, z_ in L], .05, .05, "paint_black", lod=(1,), caps=False)
    for q in (land, [(7.3, 33.9), (10.2, 33.9), (10.2, 37.2), (7.3, 37.2)], [(30.4, 33.9), (33.6, 33.9), (33.6, 37.5), (30.4, 37.5)], [(3.9, 34.25), (5.6, 34.25), (5.6, 36.3), (3.9, 36.3)]): b.paving.append(np.round(b.campus(ccw(q)), 2).tolist())


def earcut_ring(r): return earcut2([np.array(r, float)])


def masses(b):
    """What throws the shadow: the house up to its roofs, the terrace parapet, the ring and the light shelves."""
    S, M = arc(C, RS, th(NS) - 90, th(NA) - 90, 6), arc(C, RM, th(NB) - 90, th(NE) - 90, 4); REC = arc(C, RR, th(NA) - 90, th(NB) - 90, 1); N = [(59.2, YN), (X1, YN), (X1, 16.7), (X2, 16.7), (X2, 26.4), (X3, 26.4), (X3, 33.75)]
    low = S + REC + M + N + [(71.3, YB), (7.1, YB)]; full = arc(C, RP, th(NS) - 90, 23.9 - 90, 8) + N + [(71.3, 33.75), (71.3, YW), (6.45, YW), (6.45, 34.0)]
    b.shadow(*prism_mesh(low, 10.5, ZE)); b.shadow(*prism_mesh([(7.1, YB - .2), (71.3, YB - .2), (71.3, YW), (7.1, YW)], ZB, ZE)); b.shadow(*prism_mesh(full, ZE, 33.3))
    b.shadow(*prism_mesh(arc(C, RO, th(NS) - 90, th(NA) - 90, 6) + [(26.2, 6.7), (26.45, 7.5), (61, 7.5), (61, YN)] + N[1:] + [(71.3, 33.75), (71.3, YW), (6.45, YW), (6.45, 34.0)], 33.3, ZR)); b.shadow(*prism_mesh([(-.32, 30.84), (1.0, 30.84), (1.0, 30.3), (7.1, 30.3), (7.1, 34.2), (1.0, 34.2), (1.0, 33.74), (-.32, 33.74)], 11, 41.7)); b.shadow(*prism_mesh([(70.8, 27.6), (X3, 27.6), (X3, 33.75), (70.8, 33.75)], ZR, 41.6))
    b.shadow(*prism_mesh([(26.45, 7.2), (61.9, 7.4), (62.6, YH), (XH, YH)], 36.2, ZS)); b.shadow(*prism_mesh([(26.2, 6.3), (81.0, 6.0), (81.0, 7.4), (61.9, 7.4), (62.6, YH), (XH, YH)], ZS, ZH)); b.shadow(*prism_mesh([(79.3, 7.4), (81.0, 7.4), (81.0, 16.4), (62.6, 16.4), (62.6, 14.9), (79.3, 14.9)], ZS, ZH))
    b.shadow(*prism_mesh(wrap(RO - .45, RO, th(NA), 25.2, 6.2), 36.42, 37.4))
    for z in (20.12, 24.24, 28.35): b.shadow(*prism_mesh(wrap(RS - .1, RB - .05, -73.2, th(NA), 15.5), z, z + .31)); b.shadow(*prism_mesh(wrap(RR - .1, 40.45 if z < 21 else RB, th(NA), th(NB), 14.0), z, z + .31))


def build():
    b = Building("north-decatur", "North Decatur Building", osm=["way/41169865"], origin=(594.62, -58.45), angle=92.39); b.thrift = "far"
    curve(b); entrance(b); west(b); towers(b); bands(b); upper(b); forecourt(b); masses(b)
    b.note("South stair tower: the nose of glass at the street is read from three blurred photographs taken from a car (March 2019) and from the lidar; panes and bars of its east side are a guess.")
    b.note("South part of the curve below the second floor: a plain white base, as far as the trees let it be seen; windows there would be hidden.")
    b.note("North side and the west side of the plant yard: windows from two aerial photographs, the ground floor there is a guess.")
    b.note("Ground floor on the west side: the police entrance and the door at the south end are photographed, the northern half behind the bridge repeats the same bays.")
    return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
