"""Emory University Hospital Tower (2017), 1365 Clifton Road, way 293658372: two slabs of white marble that float above a podium, between them a core of metal with a glass box at either end, in the
middle a glass stair tower; along the street a glass hall 82 m long between two marble gates. North-west corner: the ground floor is open, cars and people pass between white round columns.

Frame: x along the west front to the SOUTH, y east into the building, z height minus 280 m. MEASURED: lidar of 2018 (all roofs and edges), three photographs solved together (euhtower/028, 022, 035;
poses/hospital-tower.points.json, 1.4 to 1.8 px of 3000) from which every front was straightened, three aerials of 2024 for the east side, whose windows mirror the west front.
Roofs, low part and back: lidar, aerial of October 2025 (colours, walks, planting), the three aerials of 2024; machines and small things stand in tools/buildings/roofs/hospital-tower.json.
The skyway over Clifton Road and the glass corridor to the clinic are models of their own (clifton-skyway ends at y .16, clinic-skyway stands in front of x -61.2)."""
import json, os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.mesh import earcut2
from kit.openings import _Leaves, _tilt
from kit.classical import _glyphs
import numpy as np
from shapely.geometry import LineString

_known = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "materials.json"), encoding="utf8").read()
MAR, GATE, GRAN, ROOF, SOFF = "marble_panel", "marble_blue", "stone_panel", "roof_tpo", "plaster_ceiling"      # ROOF: nearly white in the aerials of 2024 and 2025, the brightest roofs of the campus
SEDUM, SEDUM_TINT, SEDUM_FAR = ("roof_sedum", 200, 205) if '"roof_sedum"' in _known else ("roof_gravel_dark", 40, 60)      # thin planting on the podium, 94 86 54 in the aerial of 2025 (its scale makes dark roofs too dark: nearer to 101 95 65)
MOS = "marble_mosaic" if '"marble_mosaic"' in _known else "marble_mixed"
MET, DUSK, DARK, PALE, WHITE = "metal_pewter", "metal_taupe", "metal_panel_dark", "stucco_taupe", "paint_white"
FRAME, DEEPWALL, SCREEN = "paint_grey", "concrete_formed", "glass_frosted"         # SCREEN: milky glass in dark frames round the plant room, lit from inside at dusk (photograph 035)
WIN, SKY, DIM, TEAL, PANEL = "glass_blue", "glass_blue", "glass_dark", "glass_petrol" if '"glass_petrol"' in _known else "glass_teal", "panel"
S0, PITCH, H, DEEP, BOT, TOP = 28.6, 4.572, 3.66, .27, 26.61, 52.53          # slabs: sill of the lowest row, storey, height of an opening, glass behind the marble, underside, top
YW, YES, YEN = 9.72, 38.90, 38.71                                            # marble faces: west, east front south and north of the stair tower
MID1 = (1,)

west = lambda b, y=0., **k: b.at(0, y, 0, **k)                               # four ways to stand in front of the building. In all of them the first coordinate is the x or y of the
east = lambda b, y, **k: b.at(0, y, 0, rot=180, mirror=True, **k)            # building itself (south and north: y), so that both long fronts can be drawn by the same lines
south = lambda b, x, **k: b.at(x, 0, 0, rot=90, **k)
north = lambda b, x, **k: b.at(x, 0, 0, rot=-90, mirror=True, **k)


def face(p, x0, x1, z0, z1, y, mat, lod=ALL, **k): p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), mat, lod=lod, **k)
def side(p, x, y0, y1, z0, z1, mat, right=True, lod=ALL, **k): """Upright face that looks to the right or to the left."""; a, c = (y0, y1) if right else (y1, y0); p.quad((x, a, z0), (x, c, z0), (x, c, z1), (x, a, z1), mat, lod=lod, **k)
def under(p, x0, x1, y0, y1, z, mat, lod=ALL, **k): p.quad((x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z), mat, lod=lod, **k)
def level(p, x0, x1, y0, y1, z, mat, lod=ALL, **k): p.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), mat, lod=lod, **k)


def slabs(p, x0, x1, z0, z1, y=0., lod=ALL, mat=MAR, ku=1.35, kv=1.064, v0=S0, **k):
    """Marble in courses of .915 m, joints on the heads and sills of the windows."""
    p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), mat, uv=[(x * ku, (z - v0) * kv) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))], lod=lod, **k)


def mosaic(p, x0, x1, z0, z1, y=0., lod=ALL, u=0., v=0., sign=1):
    """Mosaic marble. u: distance of x0 from the left edge of the pattern, v: height of the lower edge of a repeat; sign -1 where x of the frame runs to the left for somebody who looks at the wall."""
    p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), MOS, uv=[(u + sign * (x - x0), z - v) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))], seed=0, lod=lod)


def storeys(p, x0, x1, Z, y, mat, use, seed, step=37, low=.3):
    """Glass of the furthest stage: one strip per storey (lower, upper edge), so that rooms are lit one by one at night there too."""
    for k, (u, v) in enumerate(Z):
        with p.at(room=(seed + step * k) % 251, use=use, floor=u - low) as q: face(q, x0, x1, u, v, y, mat, FAR)


def lines(p, X, z0, z1, y=0., w=.014, mat=DUSK): [face(p, x - w / 2, x + w / 2, z0, z1, y - .005, mat, FINE) for x in X]           # upright joints
def courses(p, x0, x1, Z, y=0., w=.012, mat=DUSK): [face(p, x0, x1, z - w / 2, z + w / 2, y - .005, mat, FINE) for z in Z]          # level joints


def rim(b, path, z0, z1, w=.36, mat=MAR, closed=False, far=True):
    """Top and inner face of a parapet. path: its outer edge, the building on its left."""
    q = np.array(path, float); n = len(q); d = np.diff(np.r_[q, q[:1]] if closed else q, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; e = d if closed else np.r_[d, d[-1:]]; f = np.roll(d, 1, 0) if closed else np.r_[d[:1], d]
    m = np.c_[-(e + f)[:, 1], (e + f)[:, 0]]; i = q + m * (2 * w / (m * m).sum(1))[:, None]
    for k in range(n if closed else n - 1):
        j = (k + 1) % n; b.quad((*q[k], z1), (*q[j], z1), (*i[j], z1), (*i[k], z1), mat, lod=ALL if far else MID); b.quad((*i[j], z0), (*i[k], z0), (*i[k], z1), (*i[j], z1), mat, lod=ALL if far and z1 - z0 > 1.2 else MID)


# ---------------------------------------------------------------------------------------------- the two marble slabs
PAIR = 6.84
def pairs(xs, w=PAIR): """Two groups of lights with a metal pier between them."""; return [s for x in xs for s in (("n", x, x + 2.83), ("P", x + 2.83, x + w - 2.83), ("w", x + w - 2.83, x + w))]
def filled(x0, x1, seq, mosaic=()):
    """Marble between the openings of seq; mosaic where the gap lies inside one of the given stretches."""
    out, x = [], x0
    for s in [*seq, ("", x1, x1)]:
        cut = [x, *[m for a, c in mosaic for m in (a, c) if x + .01 < m < s[1] - .01], s[1]]
        out += [("S" if any(a - .01 <= (u + v) / 2 <= c + .01 for a, c in mosaic) else "M", u, v) for u, v in zip(cut[:-1], cut[1:]) if v - u > .01]; out += [s] if s[0] else []; x = s[2]
    return out
SOUTH = [("w", -8.35, -5.45), *pairs([-2.98 + 9.144 * k for k in range(6)])]; NORTH = [*pairs([-54.68, -45.3, -36.02]), ("n", -26.75, -23.8)]
WS = filled(-10.2, 59.35, [*SOUTH, ("n", 51.9, 54.75), ("P", 54.75, 55.93), ("w", 55.93, 58.75), ("P", 58.75, 59.35)], [(-3.6, 50.13)]); WN = filled(-61.1, -22.2, [("P", -61.1, -59.9), ("w", -59.9, -57.0), *NORTH], [(-55.22, -28.5)])
ES = filled(-10.6, 56.0, [*SOUTH, ("n", 51.7, 54.4)]); EN = filled(-56.7, -21.9, NORTH)


def group(w, low):
    """A narrow and a wide light behind the marble with one mullion, a double transom near the head and, except in the lowest row, a low rail. Origin: lower left corner."""
    p = Part(); t, m = 2.40 if low else 2.69, 1.03 + .08; rail = [] if low else [.58]
    p.panes([.04, m], [.04, t, H - .04], DEEP, WIN); p.panes([m, w - .04], [.04, *rail, t, H - .04], DEEP, WIN)
    p.frame(0, w, 0, H, .075, .12, DEEP, MET, lod=FINE); side(p, 0, 0, .12, 0, H, MET, True, FINE); side(p, w, 0, .12, 0, H, MET, False, FINE); under(p, 0, w, 0, .12, H, MET, FINE); level(p, 0, w, 0, .12, 0, MET, FINE)
    p.mbar(m, 0, m, H, .16, .08, DEEP, MET); [p.mbar(0, z, w, z, .065, .05, DEEP, MET) for z in (t - .05, t + .05)]
    for z in rail: p.mbar(m + .08, z, w, z, .05, .18, DEEP, MET)
    face(p, 0, w, 0, H, DEEP, WIN, MID1); face(p, 0, w, t - .085, t + .085, .05, MET, MID1); face(p, m - .08, m + .08, 0, H, .08, MET, MID1)
    return p


def front(b, p, x0, x1, seq, z1=TOP, first=0, seed=0, edge=()):
    """One long marble front in the frame p: bands of one course that run through, between them piers of marble or mosaic and the windows. edge: ends of the zone that a thin dark line frames."""
    zt = S0 + 4 * PITCH + H; Z = [S0 + k * PITCH for k in range(5)]; g = {}
    for z, u in ((BOT if first == 0 else Z[first] - .92, Z[first]), *[(Z[k] + H, Z[k + 1]) for k in range(first, 4)], (zt, z1)): slabs(p, x0, x1, z, u)
    face(p, x0, x1, z1 - .19, z1 - .175, -.004, DUSK, FINE)
    for k in range(first, 5):
        z = Z[k]
        for i, (s, a, c) in enumerate(seq):
            if s in "nw":
                key = (round(c - a, 2), k == 0); g[key] = g.get(key) or group(c - a, k == 0)
                p.put(g[key], a if s == "n" else c, 0, z, mirror=s == "w", room=(seed + 37 * k + 11 * i) % 251, use="bedroom", floor=z - .3)
            elif s == "M": slabs(p, a, c, z, z + H, 0, FINE)
            elif s == "S": mosaic(p, a, c, z, z + H, 0, FINE, u=(i % 9) * .381, v=S0)
            else: face(p, a, c, z, z + H, 0, MET, FINE)
            if s == "P" and c - a > .7: lines(p, [(a + c) / 2], z, z + H); courses(p, a, c, [z + H - .9, z + .7])
        lo, hi = min(a for s, a, c in seq if s in "nwP"), max(c for s, a, c in seq if s in "nwP"); [face(p, lo, hi, u - .03, u + .03, -.004, DUSK, FINE) for u in (z, z + H)]; [face(p, u - .02, u + .02, z, z + H, -.006, DUSK, FINE) for u in edge]
        under(p, lo, hi, 0, DEEP, z + H, MET, MID1); level(p, lo, hi, 0, DEEP, z, MET, COARSE)
    for i, (s, a, c) in enumerate(seq):                                       # further away: the piers in one piece behind the bands
        if s in "nw": continue
        za = Z[first]
        for l, y in ((MID1, .02), (FAR, .13)): slabs(p, a, c, za, zt, y, lod=l) if s == "M" else mosaic(p, a, c, za, zt, y, l, u=(i % 9) * .381, v=S0) if s == "S" else face(p, a, c, za, zt, y, MET, lod=l)
        for x, k, right in ((a, i - 1, False), (c, i + 1, True)):
            if 0 <= k < len(seq) and seq[k][0] in "nw": side(p, x, .02, DEEP, za, zt, MET, right, MID1)
    lo, hi = min(a for s, a, c in seq if s in "nw"), max(c for s, a, c in seq if s in "nw"); storeys(p, lo, hi, [(z, z + H) for z in Z[first:]], DEEP, WIN, "bedroom", seed)


def end(b, p, u0, u1, seed):
    """End of the west slab: bands of marble, between them glass from the corner, where two panes meet without a post, to the core. p looks at it, u = y of the building."""
    zt = S0 + 4 * PITCH + H; cuts = [u0 + DEEP, u0 + 1.0, u0 + 2.75, u0 + 4.5, u0 + 6.25, u1]
    for z, u in ((BOT, S0), *[(S0 + H + k * PITCH, S0 + (k + 1) * PITCH) for k in range(4)], (zt, TOP)): slabs(p, u0, u1, z, u)
    face(p, u0, u1, TOP - .19, TOP - .175, -.004, DUSK, FINE)
    for k in range(5):
        z = S0 + k * PITCH; t = 2.40 if k == 0 else 2.69; rail = [] if k == 0 else [z + .58]
        with p.at(room=seed + 13 * k, use="bedroom", floor=z - .3) as q:
            q.panes(cuts, [z, *rail, z + t, z + H], DEEP, WIN, under=False); face(q, u0 + DEEP, u1, z, z + H, DEEP, WIN, COARSE)
        for u in cuts[1:-1]: p.mbar(u, z, u, z + H, .06, .16, DEEP, DUSK)
        for v in (t - .05, t + .05): p.mbar(u0 + .05, z + v, u1, z + v, .065, .05, DEEP, MET)
        for v in rail: p.mbar(u0 + DEEP, v, u1, v, .05, .18, DEEP, DUSK)
        face(p, u0 + .05, u1, z + t - .085, z + t + .085, .05, MET, MID1); under(p, u0, u1, 0, DEEP, z + H, DUSK, MID); level(p, u0, u1, 0, DEEP, z, DUSK); [face(p, u0, u1, u - .03, u + .03, -.004, DUSK, FINE) for u in (z, z + H)]


def corner(b, p, a, c, seed):
    """The last light of the west front, which meets the glass of the end without a post. a: its inner side, c: corner of the marble."""
    s = 1 if c > a else -1; e = c - s * DEEP; x0, x1 = min(a, e), max(a, e); lo, hi = min(a, c), max(a, c)
    for k in range(5):
        z = S0 + k * PITCH; t = 2.40 if k == 0 else 2.69; rail = [] if k == 0 else [z + .58]
        with p.at(room=seed + 13 * k, use="bedroom", floor=z - .3) as q: q.panes([x0, x1], [z, *rail, z + t, z + H], DEEP, WIN, under=False); face(q, x0, x1, z, z + H, DEEP, WIN, COARSE)
        for v in (t - .05, t + .05): p.mbar(lo + (.05 if s < 0 else 0), z + v, hi - (.05 if s > 0 else 0), z + v, .065, .05, DEEP, MET)
        for v in rail: p.mbar(x0, v, x1, v, .05, .18, DEEP, DUSK)
        face(p, lo, hi, z + t - .085, z + t + .085, .05, MET, MID1); under(p, lo, hi, 0, DEEP, z + H, DUSK, MID); level(p, lo, hi, 0, DEEP, z, DUSK); [face(p, lo, hi, u - .03, u + .03, -.004, DUSK, FINE) for u in (z, z + H)]
    side(p, a, 0, DEEP, S0, S0 + 4 * PITCH + H, MET, s > 0, MID)


def marble(b):
    """West slab in two parts beside the stair tower, east slab as a wall of the same rhythm, their roofs and undersides."""
    with west(b, YW) as p: front(b, p, -10.2, 60.51, WS, seed=5, edge=(-3.6, 50.13)); front(b, p, -61.84, -22.2, WN, seed=90, edge=(-55.22, -28.5)); corner(b, p, 59.35, 60.51, 170); corner(b, p, -61.1, -61.84, 200)
    with south(b, 60.51) as p: end(b, p, YW, 17.3, 170)
    with north(b, -61.84) as p: end(b, p, YW, 17.1, 200)
    with east(b, YES) as p: front(b, p, -10.6, 56.0, ES, seed=130)
    with east(b, YEN) as p: front(b, p, -56.7, -21.9, EN, seed=60)
    for x0, x1, ye in ((-10.2, 60.51, 17.3), (-61.84, -22.2, 17.1)):
        level(b, x0, x1, YW, 18.42, 51.4, ROOF, MID); level(b, x0, x1, YW, 18.42, TOP - .02, ROOF, FAR); b.poly([(x, y, BOT) for x, y in ([(x0, YW), (x0, 18.42), (58.9, 18.42), (58.9, ye), (x1, ye), (x1, YW)] if x0 > -20 else [(x0, YW), (x0, ye), (-61.0, ye), (-61.0, 18.42), (x1, 18.42), (x1, YW)])], SOFF, tint=84)
    rim(b, [(-10.2, 18.42), (-10.2, YW), (60.51, YW), (60.51, 17.3), (58.9, 17.3), (58.9, 18.42)], 51.4, TOP, far=False); rim(b, [(-61.0, 18.42), (-61.0, 17.1), (-61.84, 17.1), (-61.84, YW), (-22.2, YW), (-22.2, 11.0), (-20.0, 11.0)], 51.4, TOP, far=False)
    level(b, -22.2, -20.0, 11.0, 18.42, 51.4, ROOF, MID); level(b, -22.2, -20.0, 11.0, 18.42, TOP - .02, ROOF, FAR)          # the roof goes on without a step over the dark glass between slab and stair tower (lidar)
    for x, y0, y1, r in ((-10.2, YW, 10.1, False), (-22.2, YW, 11.0, True)): side(b, x, y0, y1, BOT, TOP, MAR, r)                    # the slabs end beside the stair tower in plain marble
    for x0, x1, y in ((-10.6, 56.0, YES), (-56.7, -21.9, YEN)):
        level(b, x0, x1, 32.7, y, 51.4, ROOF, MID, tint=70); level(b, x0, x1, 32.7, y, TOP - .02, ROOF, FAR, tint=70); under(b, x0, x1, 37.4, y, BOT, SOFF, tint=84)
        for x, r in ((x0, False), (x1, True)): side(b, x, 32.7, y, BOT, TOP, MAR, r)
        rim(b, [(x1, 32.7), (x1, y), (x0, y), (x0, 32.7)], 51.4, TOP, far=False)
    for y, x0, x1 in ((17.3, 58.9, 60.51), (17.1, -61.84, -61.0)):
        with east(b, y) as p: slabs(p, x0, x1, BOT, TOP)
        with west(b, y) as p: face(p, *((x1 - DEEP, x1) if x0 > 0 else (x0, x0 + DEEP)), S0, S0 + 4 * PITCH + H, 0, DUSK)
    for (y0, y1), x, r in (((17.3, 18.42), 58.9, True), ((17.1, 18.42), -61.0, False)): side(b, x, y0, y1, 22.6, TOP, DUSK, r); level(b, *sorted((x, 60.51 if r else -61.84)), y0, 18.42, TOP - .02, DUSK, MID)


# ---------------------------------------------------------------------------------------------- glass that hangs in front of the floors
BACKED = "glass_petrol" if '"glass_petrol"' in _known else "glass_curtain"      # glass of the light panels behind petrol glass
def panel(p, X, Z, y, lod=FINE, mat="glass_curtain", dark=0.0, seed=200, vary=.2):
    """Panes with something light close behind them: the edge of a floor, a white wall. The shader's painted tube behind bridge glass is just that: v = 10 is the middle of the tube, lower is darker. Seed above 191: no
    light of lamps on it at night, 128 to 191: a little."""
    for i, (x0, x1) in enumerate(zip(X[:-1], X[1:])):
        for j, (z0, z1) in enumerate(zip(Z[:-1], Z[1:])):
            v = 10 - dark + vary * np.sin(3.1 * i + 1.7 * j + 5.3 * x0 + z0); V = np.array([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], float)
            with p.at(floor=0) as q: q.emit(V, [(0, 1, 2), (0, 2, 3)], np.tile(_tilt(i * 7.3 + j * 3.1 + x0 * 5.7 + z0 * 1.3), (4, 1)), np.c_[V[:, 0], [v - .01, v - .01, v + .01, v + .01]], mat, tint=250, seed=seed, lod=lod, uv_done=True)


def glazing(p, X, Z, y, use, floors, *, glass=WIN, dull=None, dim=lambda x, z: False, bar=(.05, .11), rail=(.05, .07), mat=DUSK, bands=(), band=(.22, .14), bmat=MET, seed=0, bays=3, far=COARSE, pane="glass_curtain", bare=(), sights=None, dark=1.0):
    """Curtain wall between mullions X and transoms Z in the plane y of p. floors: heights of the storeys; bands: heights of strong level bands. dull: material of the panes for which dim(x, z) is true (PANEL: panes in front of a floor, of the glass pane). bare: cuts without a bar. sights: for the furthest stage, panes with a room (x0, x1, z0, z1, number of the storey) on one closed pane; without them one strip of glass per storey. dark: how dim the closed panes are."""
    X, Z = np.array(X, float), np.array(Z, float); mx, mz = (X[1:] + X[:-1]) / 2, (Z[1:] + Z[:-1]) / 2; fl = lambda z: max([f for f in floors if f <= z + .3], default=min(floors))
    for j in range(len(mz)):
        for i0 in range(0, len(mx), bays):
            i1 = min(i0 + bays, len(mx))
            with p.at(room=(seed + 29 * int(np.searchsorted(floors, mz[j])) + 7 * i0) % 251, use=use, floor=fl(mz[j])) as q:
                i = i0
                while i < i1:                                               # panes of one kind in one go
                    k = i + 1
                    while k < i1 and dim(mx[k], mz[j]) == dim(mx[i], mz[j]): k += 1
                    d = dull and dim(mx[i], mz[j]); panel(p, X[i:k + 1], Z[j:j + 2], y, mat=pane, dark=dark) if d == PANEL or d and dull == PANEL else q.panes(X[i:k + 1], Z[j:j + 2], y, dull if d else glass, under=False); i = k
    for x in X: p.mbar(x, Z[0], x, Z[-1], bar[0], y - bar[1], y, mat)
    for z in Z: p.mbar(X[0], z, X[-1], z, rail[0], y - rail[1], y, mat) if not any(abs(z - v) < .12 for v in (*bands, *bare)) else None
    for z in bands: p.box(X[0], X[-1], y - band[1], y, z - band[0] / 2, z + band[0] / 2, bmat, skip="BLR", lod=FINE); face(p, X[0], X[-1], z - band[0] / 2, z + band[0] / 2, y - .06, bmat, far)
    cut = sorted({Z[0], *[v for v in bands if Z[0] < v < Z[-1]], Z[-1]})
    for k, (a, c) in enumerate(zip(cut[:-1], cut[1:])):
        rows = []                                                              # stretches of one kind, equal rows of a storey in one piece
        for j in np.flatnonzero((mz > a) & (mz < c)):
            g = []
            for i in range(len(mx)):
                d = bool(dull and dim(mx[i], mz[j])); g = [*g[:-1], (g[-1][0], X[i + 1], d)] if g and g[-1][2] == d else [*g, (X[i], X[i + 1], d)]
            rows = [*rows[:-1], (rows[-1][0], Z[j + 1], g)] if rows and rows[-1][2] == g else [*rows, (Z[j], Z[j + 1], g)]
        with p.at(room=(seed + 29 * k) % 251, use=use, floor=fl((a + c) / 2)) as q:
            for u, v, g in rows: [panel(p, [x0, x1], [u, v], y, MID1, pane, dark) if d and dull == PANEL else face(q, x0, x1, u, v, y, dull if d else glass, MID1) for x0, x1, d in g]
    if sights is None:
        c = [Z[0], *[f for f in sorted(floors) if Z[0] + 1.5 < f < Z[-1] - 1.5], Z[-1]]; c = [*c[:-1][::2 if X[-1] - X[0] > 4 else 9], c[-1]] if far == MID1 else c                 # narrow sides: storeys together
        storeys(p, X[0], X[-1], list(zip(c[:-1], c[1:])), y, glass, use, seed, 29, .0); return
    panel(p, [X[0], X[-1]], [Z[0], Z[-1]], y, FAR, pane, dark, vary=0)
    for x0, x1, u, v, k in sights:
        with p.at(room=(seed + 29 * k) % 251, use=use, floor=fl((u + v) / 2)) as q: face(q, x0, x1, u, v, y - .03, glass, FAR)


BOXZ = [17.3, 22.55, 27.75, 32.9, 37.55, 42.1, 46.6, 51.2]; BOXU = [18.9, *[25.33 + s for s in (-5.45, -4.6, -2.85, -1.7, -1.12, 0, 1.12, 1.7, 2.85, 4.6, 5.45)], 31.75]
def boxes(b):
    """Glass boxes in front of both ends of the core; the southern one goes down to its granite base, the northern one floats."""
    for x0, x1, zb, seed, at, xs in ((61.05, 65.02, 12.57, 20, south, (62.0, 63.15, 64.05)), (-65.2, -61.25, 21.85, 120, north, (-64.35, -63.45, -62.2))):
        bands = [z for z in BOXZ if z > zb + 1]; Z = [zb + .1, *[z for v in [zb + .1 if zb < 15 else None, *bands] if v for z in ((v, v + .72, v + 2.72) if v != zb + .1 else (v + .9, v + 2.6))], 56.42]; Z = sorted(set(Z)); k = dict(use="office", floors=[zb, *bands], bands=bands, glass=SKY, dull=PANEL, bays=4, bar=(.05, .035), rail=(.05, .03), band=(.22, .08))
        dim = lambda u, z: not ((1.12 < abs(u - 25.33) < 5.45) and any(.72 < z - v < 2.75 for v in (zb - .5, *bands)))
        out = x1 if x0 > 0 else x0; rows = [*([(zb + 1.0, zb + 2.7, 0)] if zb < 15 else []), *[(v + .72, v + 2.72, i + 1) for i, v in enumerate(bands)]]          # heights of the windows, number of the storey
        with at(b, out) as p: glazing(p, BOXU, Z, 0, seed=seed, dim=dim, far=MID1, sights=[(25.33 + u, 25.33 + v, *r) for r in rows for u, v in ((-5.45, -1.12), (1.12, 5.45))], **k); p.box(18.75, 32.05, -.05, .1, 56.42, 56.65, DUSK, skip="DB", lod=MID); face(p, 18.9, 31.75, 56.42, 56.65, -.04, DUSK, FAR)
        X = sorted((x0, *xs, x1)); edge = dict(use="office", floors=[zb, *bands], bands=bands, glass=SKY, dull=PANEL, dim=lambda u, z: not any(.72 < z - v < 2.75 for v in (zb - .5, *bands)), bays=4, bar=(.05, .035), rail=(.05, .03), band=(.22, .08))
        with west(b, 18.9) as p: glazing(p, X, Z, 0, seed=seed + 50, far=MID1, sights=[(X[0], X[-1], *r) for r in rows], **edge); p.box(x0 - .1, x1 + .1, -.05, .1, 56.42, 56.65, DUSK, skip="DB", lod=MID)
        with east(b, 31.75) as p: glazing(p, X, Z, 0, seed=seed + 80, far=MID1, sights=[(X[0], X[-1], *r) for r in rows], **edge); p.box(x0 - .1, x1 + .1, -.30, .1, 56.42, 56.65, DUSK, skip="DB", lod=MID)
        level(b, x0 - .1, x1 + .1, 18.8, 32.05, 56.6, ROOF, FAR); a, c = (61.0, x1 - .1) if x0 > 0 else (x0 + .1, -61.25); level(b, a, c, 19.0, 31.65, 56.24, ROOF, MID); side(b, c if x0 > 0 else a, 19.0, 31.65, 56.24, 56.65, DUSK, x0 < 0, MID)
        for fr in (east(b, 19.0), west(b, 31.65)):
            with fr as p: face(p, a, c, 56.24, 56.65, 0, DUSK, MID)
        if zb > 15: under(b, x0 - .1, x1, 18.8, 31.85, zb, "stucco_cream"); [b.box(*q, zb + .004, zb + .16, DUSK, skip="D", lod=FINE) for q in ((x0 - .12, x1, 18.76, 18.9), (x0 - .12, x0, 18.9, 31.85), (x0 - .12, x1, 31.75, 31.87))]


def core(b):
    """What rises between and behind the slabs, all in painted metal: core, stair and lift towers, blank wall in the east, plant room on top."""
    def tower(x0, x1, y0, y1, z0, z1, mat, name, hide="", roof=None, wv=1.22, hv=4.57, tint=None, foot=None, ring=None):
        for s, fr, (u0, u1) in (("W", west(b, y0, tint=tint), (x0, x1)), ("E", east(b, y1, tint=tint), (x0, x1)), ("S", south(b, x1, tint=tint), (y0, y1)), ("N", north(b, x0, tint=tint), (y0, y1))):
            if s in hide: continue
            with fr as p:
                a = foot.get(s, z0) if foot else z0; face(p, u0, u1, a, z1, 0, mat); n = max(1, int(round((u1 - u0) / wv))); X = np.linspace(u0, u1, n + 1); lines(p, X[1:-1], a, z1)
                for k in range(n): courses(p, X[k], X[k + 1], np.arange(a + (.9 if k % 3 == 0 else 2.4 if k % 3 == 1 else 3.6), z1 - .3, hv))
                face(p, u0 - .02, u1 + .02, z1 - .16, z1, -.02, mat, FINE)
        q = ring or [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        if roof: b.poly([(x, y, roof) for x, y in q], ROOF, lod=MID); b.poly([(x, y, z1 - .02) for x, y in q], ROOF, lod=FAR); rim(b, q, roof, z1, .25, mat, closed=True, far=False)
    tower(-61.25, 61.0, 18.42, 32.7, 22.6, 57.58, MET, "core", roof=57.18, foot=dict(W=51.4, E=51.4))
    # the two narrow towers behind the core touch it, only their outer ends begin 1.3 m further back (lidar)
    n0, n1 = [(49.5, 32.7), (61.2, 32.7), (61.2, 34.1), (63.95, 34.1), (63.95, 38.05), (49.5, 38.05)], [(-64.0, 34.0), (-62.0, 34.0), (-62.0, 32.7), (-51.2, 32.7), (-51.2, 37.75), (-64.0, 37.75)]
    tower(49.5, 63.95, 34.1, 38.05, 17.5, 55.2, MET, "south slab", roof=54.65, foot=dict(N=51.4), ring=n0, hide="W"); b.poly([(x, y, 17.5) for x, y in n0[::-1]], DUSK); tower(-64.0, -51.2, 34.0, 37.75, 20.2, 55.2, MET, "north lift tower", roof=54.67, tint=84, ring=n1, hide="W"); b.poly([(x, y, 20.2) for x, y in n1[::-1]], DUSK, lod=MID)
    for x, y, t, z0, r, (u0, u1) in ((61.2, 34.1, None, 17.5, True, (61.2, 63.95)), (-62.0, 34.0, 84, 20.2, False, (-64.0, -62.0))):
        side(b, x, 32.7, y, z0, 55.2, MET, r, tint=t)
        with west(b, y, tint=t) as p: face(p, u0, u1, z0, 55.2, 0, MET); lines(p, [(u0 + u1) / 2], z0, 55.2)
    with north(b, 49.5) as p: face(p, 32.7, 34.1, 51.4, 55.2, 0, MET)
    side(b, -51.2, 32.7, 34.0, 51.4, 55.2, MET, tint=84)
    tower(-20.45, -10.9, 32.7, 39.2, 12.5, 58.44, "metal_panel_light", "east wall", roof=58.1, foot=dict(W=57.1))
    x0, x1, y0, y1, z1, rows = -19.6, -8.35, 10.09, 38.2, 62.28, (55.65, 58.6, 61.5)       # plant room: milky glass, panes 1.355 by 2.95 m in thin dark frames, a low row on top (photographs 028 and 035, straightened)
    for k, (fr, parts) in enumerate(((west(b, y0), ((x0, x1, 51.4),)), (east(b, y1), ((x0, -11.0, 57.2), (-11.0, x1, 51.4))), (south(b, x1), ((y0, y1, 51.4),)), (north(b, x0), ((y0, y1, 51.4),)))):        # east: beside the blank wall it stands on the roof of the slab
        with fr as p:
            for u0, u1, a in parts:
                X = np.linspace(u0, u1, max(2, int(round((u1 - u0) / 1.355))) + 1); Z = [a, *[z for z in rows if z > a + .5], z1]
                for i in range(0, len(X) - 1, 7):                                  # seven panes share a lamp
                    with p.at(room=(33 + 61 * k + 17 * i) % 251, use="stair", floor=57.2) as q: q.panes(X[i:i + 8], Z, 0, SCREEN, under=False)
                with p.at(room=33 + 61 * k, use="stair", floor=57.2) as q: face(q, u0, u1, a, z1, 0, SCREEN, COARSE)
                for x in X: p.mbar(x, a, x, z1, .06, -.05, 0, DUSK)
                for z in Z[1:-1]: p.mbar(u0, z, u1, z, .06, -.04, 0, DUSK); face(p, u0, u1, z - .07, z + .07, -.03, DUSK, MID1)
                p.box(u0, u1, -.06, 0, z1 - .14, z1, DUSK, skip="B", lod=FINE); face(p, u0, u1, z1 - .14, z1, -.03, DUSK, MID1)
    level(b, x0, x1, y0, y1, 61.7, ROOF, MID); level(b, x0, x1, y0, y1, z1 - .02, ROOF, FAR); rim(b, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 61.7, z1, .2, "metal_panel_gloss", closed=True, far=False)
    with east(b, 32.7) as p: face(p, -11.2, -10.4, 22.6, 51.5, 0, MET)                                    # slits beside the blank wall; the northern one, 1.4 m wide, has a roof over its back (lidar)
    with east(b, 34.6) as p: face(p, -21.95, -20.4, 22.6, 52.3, 0, MET)
    level(b, -21.95, -20.4, 32.7, 34.4, 51.4, ROOF, MID); level(b, -21.95, -20.4, 34.4, 34.6, 52.3, MET, MID); level(b, -21.95, -20.4, 32.7, 34.6, 52.2, ROOF, FAR)
    with west(b, 18.42) as p: face(p, 58.9, 61.0, 22.6, 51.4, 0, MET); face(p, -61.25, -61.0, 22.6, 51.4, 0, MET); face(p, -61.0, 58.9, 22.6, BOT + .05, 0, DUSK)
    # gaps beside the stair tower
    with west(b, 11.0) as p: face(p, -22.2, -20.0, 22.63, TOP, 0, DIM)
    with west(b, 10.0) as p: face(p, -11.36, -10.2, 22.63, TOP, 0, DUSK); p.box(-10.75, -10.6, -.18, -.03, 24.2, TOP - .4, PALE, skip="BTD", lod=MID)


STZ = [55.2, 52.5, 49.45, 47.55, 45.0, 43.0, 40.35, 38.35, 35.8, 33.85, 30.95, 28.6]; STB = [27.7, 32.9, 37.5, 42.1, 46.7, 51.7]
def stairs(b):
    """Glass stair tower in the middle of the west front."""
    Z = sorted([22.63, 25.3, *STB, *STZ, 58.1]); k = dict(use="stair", floors=[22.63, *STB], bands=STB, band=(.35, .12), glass=TEAL, bays=9)
    with west(b, 8.57) as p: glazing(p, [-20.0, -19.2, -18.0, -16.85, -15.7, -14.55, -13.35, -12.25, -11.35], Z, 0, seed=77, **k)
    with north(b, -20.0) as p: glazing(p, [8.57, 9.7, 11.3, 12.9, 14.5, 16.1, 18.42], Z, 0, seed=99, far=MID1, **k)
    with south(b, -11.35) as p: glazing(p, [8.57, 9.35, 10.1], Z, 0, seed=101, far=MID1, **k)
    with west(b, 8.57) as p:                                                  # white wall between the posts, seen through the glass (photograph 028)
        for z, h in zip(STB[:-1], (3.1, 2.5, 2.45, 2.45, 2.5)): [panel(p, [x0, x1], [z + .19, z + h], -.021, MID, BACKED, seed=140) for x0, x1 in ((-18.9, -18.2), (-16.6, -16.1), (-15.5, -14.95), (-14.4, -13.85), (-13.25, -12.75))]
    b.box(-20.25, -11.1, 8.32, 10.09, 58.1, 58.45, MET, skip="B", lod=MID); b.box(-20.25, -19.6, 10.09, 18.42, 58.1, 58.45, MET, skip="BF", lod=MID); level(b, -20.25, -11.1, 8.32, 10.09, 58.4, ROOF, FAR); level(b, -20.0, -11.0, 10.09, 32.7, 57.6, ROOF, FAR)


# ---------------------------------------------------------------------------------------------- podium
def planting(b):
    """Roof of the podium: dark olive fields, as thin planting looks in October, in a grid of grey walks; a paved place in front of the stair tower. Aerial of 2025, where only the south end lies in the sun."""
    z = 22.63; F = [(x0, x1, y0, y1) for X, Y in ((((-60.7, -56.65), (-55.75, -44.85), (-43.95, -32.85), (-31.95, -21.5)), ((1.2, 5.15), (6.05, 11.6))), (((.8, 11.15), (12.05, 23.15), (24.05, 35.15), (36.05, 47.15), (48.05, 57.8)), ((1.2, 4.75), (5.65, 8.5)))) for x0, x1 in X for y0, y1 in Y]
    b.poly([(x, y, z) for x, y in ((-61.7, .5), (59.1, .5), (59.1, 18.42), (-61.7, 18.42))], "roof_walkpad", holes=[[(x0, y0, z), (x0, y1, z), (x1, y1, z), (x1, y0, z)] for x0, x1, y0, y1 in F], tint=170, lod=MID); [level(b, x0, x1, .5, 18.42, z, m, FAR, tint=t) for x0, x1, m, t in ((-61.7, -21.5, SEDUM, SEDUM_FAR), (-21.5, .8, "roof_walkpad", 170), (.8, 59.1, SEDUM, SEDUM_FAR))]
    for q in F: level(b, *q, z, SEDUM, MID, tint=SEDUM_TINT)


HX0, HX1, FLOOR, KERB = -25.3, 57.3, 7.72, 7.84
def podium(b):
    """Band of marble over the glass hall, roof terrace, and the storey of glass below the slabs."""
    with west(b, .10) as p: slabs(p, -61.7, 59.1, 21.0, 24.13, 0, mat=GATE, ku=1, kv=1, v0=21.0 - .17); face(p, -61.7, 59.1, 23.99, 24.0, -.004, DUSK, FINE)
    with south(b, 59.1) as p: slabs(p, .10, 17.6, 23.2, 24.13, 0, mat=GATE, ku=1, kv=1, v0=20.83)
    with north(b, -61.7) as p: slabs(p, .10, 17.4, 21.0, 24.13, 0, mat=GATE, ku=1, kv=1, v0=20.83)
    for y, x0, x1 in ((17.4, -61.7, -61.0), (17.6, 58.3, 59.1)):
        with east(b, y) as p: slabs(p, x0, x1, 21.0, 24.13, mat=GATE, ku=1, kv=1, v0=20.83)
    rim(b, [(-61.0, 17.4), (-61.7, 17.4), (-61.7, .10), (59.1, .10), (59.1, 17.6), (58.3, 17.6)], 22.63, 24.13, .8, GATE); planting(b)
    b.box(-11.15, 58.25, 8.4, 18.42, 25.72, 26.2, MET, skip="BD", lod=MID); under(b, -11.15, 58.25, 8.4, 18.42, 25.72, PALE, MID)
    with west(b, 8.72) as p: glazing(p, np.linspace(-11.15, 57.9, 47), [22.63, 25.72], 0, "office", [22.63], seed=31, glass=SKY, mat=MET); face(p, -11.15, 57.9, 25.72, BOT + .02, 0, MET, FAR)
    with south(b, 57.9) as p: glazing(p, np.linspace(8.72, 18.42, 9), [22.63, 25.72], 0, "office", [22.63], seed=33, glass=SKY, mat=MET)
    with west(b, 12.4) as p: glazing(p, np.linspace(-59.6, -20.2, 18), [22.63, BOT], 0, "office", [22.63], seed=35, glass=SKY)
    with north(b, -59.6) as p: glazing(p, [12.4, 14.4, 16.4, 18.42], [22.63, BOT], 0, "office", [22.63], seed=36, glass=SKY)
    b.box(-61.2, -60.2, 9.9, 10.9, 22.63, BOT, MAR, skip="TD", lod=MID)
    with east(b, 37.6) as p: face(p, -64.0, 49.5, 12.5, BOT, 0, DUSK); face(p, -51, 49.5, 22.9, 26.2, -.03, DIM, MID)
    side(b, 56.0, 37.6, YES, 12.5, BOT, DUSK, True); side(b, 17.0, 37.6, YES, FOOT, BOT, DUSK, False)          # the crack under the slab, between podium and low part


LOW, HIGH = dict(dark=.35, seed=140), dict(dark=.75, seed=140)                 # brightness of the edges of the two floors behind the glass
def depth(b, p, wide):
    """Whoever walks along the hall looks into it: the glass itself is one clear sheet per bay (only where one can walk up to it: it mirrors a pale sky, the real one dark trees), the edges of the two floors stand .45 m behind it, round columns of .96 m on the axes of the broad piers (measured in one
    photograph), and the rooms begin 2.6 m behind. All of it carries the green of the glass. p: frame of the glass, y into the house."""
    E, D, R = .45, 2.6, .48; bays = [HX0, *wide, HX1]; inner = dict(lod=FINE); b.paving.append(np.round(b.campus(np.array([(HX0, -.86), (HX1, -.86), (HX1, D - .9), (HX0, D - .9)])), 2).tolist())
    cut = sorted([*bays, 1.57, 8.43, 49.3, 51.6]); [face(p, a, c, KERB, 10.35, 0, "glass_clear", FINE) for a, c in zip(cut[:-1], cut[1:]) if not (1.57 <= a < 8.43 or 49.3 <= a < 51.6)]
    for j, (u, v, f) in enumerate(((FLOOR + .11, 11.24, FLOOR), (12.6, 15.65, 12.6), (17.45, 20.6, 17.35))):
        for i, (a, c) in enumerate(zip(bays[:-1], bays[1:])):
            with p.at(room=(17 * i + 5 * j) % 251, use="lobby", floor=f) as q: q.panes(np.linspace(a, c, 3), [u, v], D, TEAL, under=False)
        level(p, HX0, HX1, E if j else .06, D, u, "paver_sage", tint=84, **inner); under(p, HX0, HX1, 0 if j == 2 else E, D, v, "paint_green", **inner)
        for x in wide:                                                          # the front of the round columns, painted white
            t = np.radians(np.linspace(-105, 105, 11)); P = np.array([[(x + R * np.sin(a), 1.73 - R * np.cos(a), z) for z in (u, v)] for a in t]); p.grid(P, BACKED, uv=np.array([[(R * a, 10 + d) for d in (-.01, .01)] for a in t]), tint=250, seed=0, lod=FINE, uv_done=True)
    panel(p, bays, [11.24, 12.6], E, mat=BACKED, vary=.05, **LOW); panel(p, bays, [15.65, 17.45], E, mat=BACKED, vary=.05, **HIGH)
    panel(p, bays, [10.92, 11.0], 1.0, mat=BACKED, dark=-.6, seed=0, vary=0); panel(p, bays, [17.12, 17.2], E - .02, mat=BACKED, dark=-.6, seed=0, vary=0)          # lines of light
    side(p, HX0 + .03, 0, D, 7.0, 20.6, "paint_green", True, **inner); side(p, HX1 - .03, 0, D, 7.0, 20.6, "paint_green", False, **inner)


def hall(b):
    """The glass hall on Clifton Road: broad metal piers every 9.144 m, three fins in front of the glass between them, a thin eave."""
    fins = [x for x in 1.573 + 2.286 * np.arange(-12, 25) if HX0 + .4 < x < HX1 - .4]; wide = [.43 + 9.144 * k for k in range(-2, 7)]; Z = [KERB, 10.35, 11.1, 12.65, 15.65, 17.5, 20.65]; fl = [FLOOR, 12.6, 17.35]; edge = lambda x, z: 11.1 < z < 12.65 or 15.65 < z < 17.5       # floor edges, light behind the glass
    with west(b, -.90) as p:
        depth(b, p, wide)
        for x in fins:
            z = 12.0 if 1.57 < x < 8.43 else Z[0] - .4; p.box(x - .085, x + .085, -.32, 0, z, 20.65, MET, skip="BTD", lod=FINE); face(p, x - .085, x + .085, z, 20.65, -.30, MET, MID1); side(p, x + .085, -.30, 0, z, 20.65, MET, True, MID1); side(p, x - .085, -.30, 0, z, 20.65, MET, False, MID1)
        for x in wide: p.box(x - .35, x + .35, -.32, 0, Z[0] - .4, 20.65, MET, skip="BTD", lod=FINE); face(p, x - .35, x + .35, Z[0], 20.65, -.30, MET, COARSE); side(p, x + .35, -.30, 0, Z[0], 20.65, MET, True, MID1); side(p, x - .35, -.30, 0, Z[0], 20.65, MET, False, MID1)
        for z in (12.65, 17.5): p.mbar(HX0, z, HX1, z, .09, -.24, 0, MET); face(p, HX0, HX1, z - .05, z + .05, -.20, MET, MID1)
        for z in (10.35, 15.65):
            for a, c in ((HX0, 1.57), (8.43, 49.3), (51.6, HX1)) if z < 11 else ((HX0, HX1),): p.mbar(a, z, c, z, .035, -.02, 0, DUSK)
        for k, (u, v, f) in enumerate(((Z[0], 11.1, FLOOR), (11.1, 12.65, None), (12.65, 15.65, 12.6), (15.65, 17.5, None), (17.5, 20.65, 17.35))):
            for x0, x1 in zip(np.linspace(HX0, HX1, 9)[:-1], np.linspace(HX0, HX1, 9)[1:]):
                if f is None: panel(p, [x0, x1], [u, v], 0, MID1, BACKED, vary=.05, **(HIGH if u > 12 else LOW)); continue
                with p.at(room=40 * k + int(9 * (x0 - HX0) / 10.3), use="lobby", floor=f) as q: face(q, x0, x1, u, v, 0, TEAL, MID1)
            if f is None: panel(p, [HX0, HX1], [u, v], 0, FAR, BACKED, vary=0, **(HIGH if u > 12 else LOW))
            else:
                with p.at(room=40 * k, use="lobby", floor=f) as q: face(q, HX0, HX1, u - (.4 if k == 0 else 0), v, 0, TEAL, FAR)
            for x in wide if f else ():                                       # columns: beside the piers, on the side of the main entrance, from where most people see them
                if k == 0 and 2 < x < 10: continue
                a = x + (.8 if x < 5 else -1.9); p.emit(np.array([(a, -.02, u), (a + 1.1, -.02, u), (a + 1.1, -.02, v), (a, -.02, v)]), [(0, 1, 2), (0, 2, 3)], np.tile((0., -1., 0.), (4, 1)), np.array([(-u, 9.), (-u, 11.), (-v, 11.), (-v, 9.)]), BACKED, tint=250, seed=0, lod=MID1, uv_done=True)
    with north(b, HX0) as p: glazing(p, [-.9, .5, 2.75, 5.0], Z, 0, "lobby", fl, seed=8, glass=TEAL, bar=(.12, .20), dull=PANEL, dim=edge, pane=BACKED, bare=(11.1,), dark=.5)
    with north(b, HX0) as p: face(p, .10, 5.4, 20.65, 21.03, 0, FRAME, MID)
    # eave, dark end panels in the south, base
    b.box(HX0 - .1, 59.1, -1.25, .10, 20.65, 21.03, FRAME, skip="B"); under(b, HX0, HX1, -1.22, .10, 20.645, DUSK, FINE)
    with south(b, HX1) as p: glazing(p, [-.9, .10], Z, 0, "lobby", fl, seed=3, glass=TEAL, dull=PANEL, dim=edge, pane=BACKED, bare=(11.1,), dark=.5); p.box(-1.05, .10, -.03, .12, 6.9, KERB, GRAN, skip="BD", lod=MID)
    with west(b, .10) as p: face(p, HX1, 59.1, 7.2, 20.65, 0, DARK); lines(p, [58.2], 7.6, 20.65); courses(p, HX1, 59.1, (10.35, 12.65, 15.65, 17.5))
    for fr in (north(b, HX0), south(b, HX1)):                                  # ends of the two broad rails
        with fr as p: [face(p, -1.14, -.9, z - .09, z + .09, 0, MET, FINE) for z in (12.65, 17.5)]
    for x0, x1 in ((HX0, 1.57), (8.43, 49.3), (51.6, HX1)): b.box(x0, x1, -1.05, -.88, 6.9, KERB, GRAN, skip="BD", lod=MID)
    with north(b, HX0) as p: p.box(-.9, 5.0, -.03, .12, 6.9, KERB, GRAN, skip="BD", lod=MID)
    b.collide_box(HX0, HX1, -.95, .1, 6.8, 20.6)
    for q in ([(HX1, .1), (59.1, .1)], [(HX0, 5.0), (HX0, .1)]): b.collide(np.array([(*q[0], 6.8), (*q[1], 6.8), (*q[1], 12.0), (*q[0], 12.0)]), np.array([(0, 1, 2), (0, 2, 3)]))          # dark panel in the south, glass behind the columns in the north
    b.foot_ok(4, "hall of glass from the floor behind a kerb of granite; the paved forecourt runs along it at the level of the floor", 16, -.9, 48)


def doors(b):
    """Main entrance in a portal of metal with a thin canopy, and the single door in the south of the hall."""
    f = b.walls([(1.57, -1.15), (8.43, -1.15)], 12.0, 7.2, MET, closed=False, name="portal", shadow=False, collide=False)[0]; leaf = Leaf("g", (), stile=.07, kick=.14, handle="long")
    f.put(Curtain(4.5, 11.3 - FLOOR, cols=[.25, .5, .75], rows=[(10.05 - FLOOR) / (11.3 - FLOOR)], cap=(.07, .06), hcap=(.10, .06), mat=DUSK, glass="glass_teal", depth=.22, doors={1: leaf, 2: Leaf("g", (), stile=.07, kick=.14, handle="long", hand="left")}), 5.0 - 1.57, FLOOR, use="lobby", floor=FLOOR)
    for x, r in ((1.57, False), (8.43, True)): side(b, x, -1.15, -.88, 7.2, 12.0, MET, r)
    level(b, 1.57, 8.43, -1.15, -.88, 12.0, MET); b.box(1.7, 7.5, -4.5, -1.15, 11.50, 11.62, WHITE, skip="B", lod=ALL); b.box(1.7, 7.5, -4.55, -4.45, 11.42, 11.64, MET, skip="B", lod=MID)
    for x in (2.4, 6.8): b.pipe([(x, -4.2, 11.6), (x, -1.2, 13.4)], .025, MET, n=(6, 3, 0), lod=MID)
    for x in (3.2, 5.0, 6.0): b.mark("light", x, -2.8, 11.45, d=(0, 0, -1), light="spot")
    g = b.walls([(49.3, -1.0), (51.6, -1.0)], 10.35, 7.2, MET, closed=False, name="south door", shadow=False, collide=False)[0]
    g.put(Curtain(2.0, 10.2 - FLOOR, cols=1, rows=[(9.95 - FLOOR) / (10.2 - FLOOR)], cap=(.06, .05), mat=DUSK, glass="glass_teal", depth=.12, doors={0: _Leaves(2, leaf)}), 1.15, FLOOR, use="lobby", floor=FLOOR)
    for x, r in ((49.3, False), (51.6, True)): side(b, x, -1.0, -.88, 7.2, 10.35, MET, r)
    for x0, x1, y, w in ((1.57, 8.43, -4.6, -1.15), (49.3, 51.6, -3.0, -1.0)): pave(b, [(x0, y), (x1, y), (x1, w), (x0, w)], FLOOR)
    b.entrance = (5.0, -1.2)


def pave(b, ring, z, mat="walk_concrete", edge=.35, bare=()):
    """Paving at a door that the model draws itself. bare: sides without an edge, because steps begin there."""
    q = [(x, y, z) for x, y in ring]; b.poly(q, mat); b.collide(np.array(q), earcut2([np.array(ring, float)])); b.paving.append(np.round(b.campus(np.array(ring, float)), 2).tolist())
    for i, (a, c) in enumerate(zip(q, q[1:] + q[:1])): b.quad((a[0], a[1], z - edge), (c[0], c[1], z - edge), c, a, mat, lod=MID) if i not in bare else None


# ---------------------------------------------------------------------------------------------- gates
def gates(b):
    """Marble gates at both ends of the hall, on granite, with a field of mosaic that carries the name; the southern one has a deep window, the northern one a portal that is open above its granite foot."""
    VS, VN = 7.873, 7.724                                                    # lower edges of a repeat of the mosaic, read from photographs 059 and 022; it begins at the left edge of each name field
    x0, x1, y0, y1, z1 = 59.1, 60.9, -1.0, 17.9, 23.27                       # ---- south
    b.walls([(x0, .10), (x0, y0), (x1, y0), (x1, 13.35), (x1, y1), (x0, y1)], 11.4, None, GRAN, closed=False, name="granite of the south gate", shadow=False)
    with north(b, x0) as p: mosaic(p, y0, .10, 11.4, 20.2, 0, MID, u=x0 - x1, v=VS, sign=-1); face(p, y0, .10, 20.2, z1, 0, MAR, MID)
    with west(b, y0) as p: slabs(p, x0, x1, 20.2, z1, mat=GATE, ku=1, kv=1, v0=20.2); mosaic(p, x0, x1, 11.4, 20.2, u=x0 - x1, v=VS); courses(p, x0, x1, (11.4, 20.2), w=.09, y=-.012)
    with south(b, x1) as p:
        slabs(p, y0, y1, 20.2, z1, mat=GATE, ku=1, kv=1, v0=20.2); mosaic(p, y0, 7.85, 11.4, 20.2, v=VS); slabs(p, 13.35, y1, 12.43, 20.2, mat=GATE, ku=1, kv=1, v0=20.2); face(p, 13.35, y1, 11.4, 12.43, -.0, GRAN)
        courses(p, y0, 13.35, (20.2,), w=.09, y=-.012); courses(p, y0, 13.35, (11.4,), w=.09, y=-.012)
        p.frame(7.85, 13.35, 11.4, 20.2, (.5, .5, 1.05, .7), -.03, .55, FRAME, lod=MID, outer=.02); a, c, zb, zt = 8.35, 12.85, 12.45, 19.5            # window: two lights with a deep post between them
        with p.at(room=61, use="lobby", floor=12.6) as q: [(q.panes([u, v], [zb, 15.5, 17.35, zt], .55, SKY, under=False), face(q, u, v, zb, zt, .55, SKY, COARSE)) for u, v in ((a, 10.15), (11.05, c))]
        p.box(10.15, 11.05, -.02, .55, zb, zt, FRAME, skip="BTD", lod=MID); [p.mbar(a, z, c, z, .05, .47, .55, DUSK) for z in (15.5, 17.35)]; p.box(7.8, 8.25, -.14, -.03, 13.9, 14.6, DARK, skip="B", lod=FINE)
        name(p, ((.1, 5.9, 16.4, 1.3, "EMORY"), (.1, 7.75, 15.2, 1.0, "UNIVERSITY"), (.1, 6.35, 13.9, .95, "HOSPITAL")))
    with east(b, y1) as p: slabs(p, x0, x1, 12.43, z1, mat=GATE, ku=1, kv=1, v0=20.2); face(p, x0, x1, 11.4, 12.43, 0, GRAN)
    level(b, x0, x1, y0, y1, z1, MAR); b.box(x1 - .02, x1 + .35, y1, y1 + .45, 12.43, 22.7, DUSK, skip="D", lod=FINE)
    x0, x1, y0, y1, z1 = -64.1, -61.7, -1.0, 17.4, 23.24                      # ---- north
    b.walls([(x1, y1), (x0, y1), (x0, y0), (x1, y0)], 7.92, None, GRAN, closed=False, name="granite of the north gate", shadow=False); b.walls([(x1, y0), (x1, y1)], 7.92, None, GRAN, closed=False, name="granite inside", shadow=False)
    with west(b, y0) as p: slabs(p, x0, x1, 20.08, z1, mat=GATE, ku=1, kv=1, v0=20.08); mosaic(p, x0, x1, 7.92, 20.08, u=7.65 - y0, v=VN); courses(p, x0, x1, (7.92, 20.08), w=.09, y=-.012)
    for fr, inner in ((north(b, x0), False), (south(b, x1), True)):
        with fr as p:
            hi = 21.0 if inner else z1; slabs(p, y0, y1, 20.08, hi, mat=GATE, ku=1, kv=1, v0=20.08) if hi > 20.1 else None; slabs(p, 13.17, y1, 7.92, 20.08, mat=GATE, ku=1, kv=1, v0=20.08); (slabs(p, y0, 7.65, 7.92, 20.08, mat=GATE, ku=1, kv=1, v0=20.08) if inner else mosaic(p, y0, 7.65, 7.92, 20.08, u=7.65 - y0, v=VN, sign=-1))
            courses(p, y0, 13.17, (20.08,), w=.09, y=-.012); p.frame(7.65, 13.17, 7.92, 20.08, (.10, .10, 0, .10), -.03, .02, DUSK, lod=FINE)
    with north(b, x0) as p: side(p, 7.65, 0, x1 - x0, 7.92, 20.0, DUSK, True); side(p, 13.17, 0, x1 - x0, 7.92, 20.0, DUSK, False); under(p, 7.65, 13.17, 0, x1 - x0, 20.0, DUSK); level(p, 7.65, 13.17, 0, x1 - x0, 7.92, DUSK)
    with south(b, x1) as p: slabs(p, y0, .10, 21.0, z1, mat=GATE, ku=1, kv=1, v0=20.08)          # the metre that stands out in front of the band
    with east(b, y1) as p: slabs(p, x0, x1, 7.92, z1, mat=GATE, ku=1, kv=1, v0=20.08)
    level(b, x0, x1, y0, y1, z1, MAR)
    with b.at(x0, 0, 0, rot=-90) as p: name(p, ((-7.3, -1.7, 15.4, 1.2, "EMORY"), (-7.25, .2, 14.1, .95, "UNIVERSITY"), (-7.25, -1.1, 12.85, .9, "HOSPITAL")))


def plain(p, text, h, x, z, width):
    """The same letters for the second level of detail: flat, corners closer together than 4 cm left out."""
    G, (b0, b1), cap = _glyphs(text, "STIXGeneral", "bold", 0.); k = h / cap; kx = width / (b1 - b0); o = np.array([x - (b0 + b1) / 2 * kx, z])
    for g in G:
        g = g.simplify(.045 / k); rs = [np.array(q.coords)[:-1] * (kx, k) + o for q in (g.exterior, *g.interiors)]; rs = [q if (_area(q) > 0) == (i == 0) else q[::-1] for i, q in enumerate(rs)]; V = np.vstack(rs)
        p.emit(np.c_[V[:, 0], np.full(len(V), -.06), V[:, 1]], earcut2(rs), np.broadcast_to([0, -1., 0], (len(V), 3)), V, "lamp_cool", lod=MID1)


def _area(q): n = np.roll(q, -1, 0); return ((q[:, 0] * n[:, 1] - n[:, 0] * q[:, 1]).sum()) / 2


def name(p, rows):
    """Raised letters, white by day; their faces shine after dusk (photographs 022 and 035)."""
    with p.at(tint=255) as q:
        for x0, x1, z, h, t in rows:
            k = dict(x=(x0 + x1) / 2, z=z, y=-.05, width=x1 - x0, weight="bold"); q.letters(t, h, "lamp_cool", raised=.12, lod=FINE, **k); plain(q, t, h, (x0 + x1) / 2, z, x1 - x0)


# ---------------------------------------------------------------------------------------------- the open ground floor in the north-west
CEIL, DRIVE = 11.2, 7.88; COLS = [(-51.4, 1.1), (-42.35, 1.1), (-33.3, 1.1)]; INNER = [(-60.6, 28.5), (-60.6, 37.7), (-51.4, 11.0), (-51.4, 19.4), (-51.4, 28.5), (-51.4, 37.7), (-51.4, 46.8), (-42.3, 11.0), (-33.3, 11.0)]
def loggia(b):
    """Behind the band of marble the corridor of the skyway goes on as a wall of glass between white blades; in front of it three round columns, 14 m high."""
    c = Part(); c.revolve(Profile(.61, 0).to(.61, 1), WHITE, n=(24, 12, 5), caps=False); hexa = .56 * np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]); i = np.arange(4); j = (i + 1) % 4; around = np.vstack([np.c_[i, j, j + 4], np.c_[i, j + 4, i + 4]])
    for (x, y), z in (*[(q, 21.0) for q in COLS], *[(q, CEIL) for q in INNER]):
        g = float(b.ground(x, y)) - .35
        with b.at(x, y, 0) as p: p.revolve(Profile(.61, g).to(.61, z), WHITE, n=(24, 12, 5 if z > 20 else 0), caps=False); p.collide(np.vstack([np.c_[hexa, np.full(4, g)], np.c_[hexa, np.full(4, min(z, CEIL))]]), around)
    b.box(-61.05, -59.95, 11.25, 12.35, 6.3, CEIL, WHITE, skip="TD", lod=MID, collide=True)
    under(b, -61.7, HX0, .10, 5.4, 21.0, SOFF, tint=150)
    arc = [(-52.8, .16)] + [(-49.0 - 3.8 * np.cos(a), .16 + 4.84 * np.sin(a)) for a in np.linspace(0, np.pi / 2, 7)][1:]; path = [*arc, (HX0, 5.0)]
    q = np.array(path); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; X = np.unique(np.round(np.r_[L[:-1], np.arange(L[-2] + 1.15, L[-1] - .3, 1.15), L[-1]], 4)); on = lambda s: np.array([np.interp(s, L, q[:, 0]), np.interp(s, L, q[:, 1])])
    for l, C in ((FINE, X), (MID1, np.unique(np.r_[L[:-1:2], L[-2], L[-1]])), (FAR, [0, L[-2], L[-1]])):       # glass and its white foot
        for s0, s1 in zip(C[:-1], C[1:]):
            a, c = on(s0), on(s1)
            with b.at(room=int(s0 / 6) * 7 + 3, use="lobby", floor=12.6) as p: [p.quad((*a, u), (*c, u), (*c, v), (*a, v), m, lod=l) for u, v, m in ((11.45, 12.7, DIM), (12.7, 16.6, SKY), (16.6, 21.0, DIM))]
            d = (c - a) / np.linalg.norm(c - a); n = np.array([d[1], -d[0]]) * .14; p = b; p.quad((*(a + n), CEIL - .02), (*(c + n), CEIL - .02), (*(c + n), 11.45), (*(a + n), 11.45), WHITE, lod=l); p.quad((*(a + n), 11.45), (*(c + n), 11.45), (*c, 11.45), (*a, 11.45), WHITE, lod=l); p.quad((*a, CEIL), (*c, CEIL), (*(c + n), CEIL - .02), (*(a + n), CEIL - .02), WHITE, lod=l) if l != FAR else None
    for s in X[1:-1]:
        a, h = on(s), .02; d = on(min(s + h, L[-1])) - on(max(s - h, 0))
        with b.at(*a, 0, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as p: p.box(-.04, .04, -.24, 0, 11.45, 19.2, WHITE, skip="BTD", lod=FINE); face(p, -.05, .05, 11.45, 19.2, -.2, WHITE, MID1)
    for z in (12.7, 16.6): [b.quad((*(on(a) + (0, -.03)), z - .03), (*(on(c) + (0, -.03)), z - .03), (*(on(c) + (0, -.03)), z + .03), (*(on(a) + (0, -.03)), z + .03), DUSK, lod=FINE) for a, c in zip(X[:-1], X[1:])]
    with west(b, .16) as p: face(p, -61.7, -52.8, CEIL, 21.0, 0, "metal_panel_light", tint=150); face(p, -61.7, -58.75, 11.5, 20.8, -.02, DIM, MID); [p.box(x - .04, x + .04, -.2, 0, 11.5, 20.8, WHITE, skip="BTD", lod=FINE) for x in (-61.0, -59.9, -58.8)]
    with north(b, -60.9) as p: glazing(p, [.16, 2.2, 4.25, 6.3, 8.35, 10.4, 12.45, 14.5, 17.4], [11.45, 12.7, 16.6, 17.6, 21.0], 0, "lobby", [12.6, 17.35], glass=SKY, seed=9, mat=PALE, bar=(.08, .16), rail=(.06, .10), bays=4); face(p, .16, 17.4, CEIL, 11.45, -.18, WHITE, MID); under(p, .16, 17.4, -.18, .3, CEIL, SOFF, MID)
    with north(b, -61.2) as p: face(p, 17.4, 37.7, CEIL, 22.6, 0, "metal_panel_light", tint=150); face(p, 37.7, 42.1, CEIL, 20.5, 0, "metal_panel_light", tint=150)
    level(b, -61.7, -60.9, .16, 40.4, CEIL + .004, "metal_panel_light", tint=150)                      # upper side of the edge of the ceiling


def arrival(b):
    """Covered drop-off: ceiling with lamps, the lobby's glass on two sides, entrance of the garage below, pale walls at the back."""
    x0, x1, y1 = -61.6, HX0, 47.4; W1 = -41.9
    ring = [(-61.7, .16), *[(float(-49.0 - 3.8 * np.cos(a)), float(.16 + 4.84 * np.sin(a))) for a in np.linspace(0, np.pi / 2, 7)], (x1, 5.0), (x1, 19.9), (W1, 19.9), (W1, y1), (-56.55, y1), (-61.4, 42.0), (-61.7, 40.4)]          # the ceiling ends with the cut corner of the floors above it: beside it the ground lies under the open sky (lidar)
    b.poly([(x, y, CEIL) for x, y in ring[::-1]], SOFF, tint=215, lod=MID); b.poly([(x, y, CEIL) for x, y in (ring[:2] + ring[4:5] + ring[7:])[::-1]], SOFF, tint=215, lod=FAR)
    with east(b, .21) as p: face(p, -58.6, -52.5, 11.07, CEIL + .01, 0, SOFF, MID, tint=150)             # joint with the lower underside of the skyway: sky was seen through it
    glass = dict(cap=(.07, .10), hcap=(.08, .10), mat=DUSK, glass=SKY, depth=.10); leaf = lambda h: Leaf("g", (), stile=.07, kick=.14, handle="long", hand=h)
    # lobby: glass toward the drive in the north and toward the street in the west
    n = b.walls([(x1, 19.9), (x1, 5.0)], CEIL, None, MET, closed=False, name="lobby, north side", shadow=False)[0]; h = 10.8 - DRIVE
    n.put(Curtain(n.L - .4, h, cols=[(k + 1) / 10 for k in range(9)], rows=[(10.15 - DRIVE) / h], doors={5: leaf("right"), 6: leaf("left")}, **glass), n.L / 2, DRIVE, use="lobby", floor=DRIVE)
    pave(b, [(x1 - 2.4, 8.4), (x1, 8.4), (x1, 13.6), (x1 - 2.4, 13.6)], DRIVE - .02)
    f = b.walls([(W1, 19.9), (x1, 19.9)], CEIL, None, MET, closed=False, name="lobby, west side", shadow=False)[0]; f.put(Curtain(f.L - .4, 10.8 - 8.05, cols=[(k + 1) / 11 for k in range(10)], rows=[(10.15 - 8.05) / 2.75], **glass), f.L / 2, 8.05, use="lobby", floor=8.0)
    g = b.walls([(W1, y1), (W1, 19.9)], CEIL, 7.1, "stucco_white", closed=False, name="garage wall", shadow=False)[0]; u = lambda y: y1 - y
    g.recess(Void(6.3, 10.15 - 7.7, passage=False, depth=9.0, reveal="stucco_white"), u(25.15), 7.7, mat=DEEPWALL, name="garage, back")
    with g.on(u(25.15), 0) as p: p.box(-3.6, 3.6, -.14, 0, 10.32, 10.95, "sign_dark", skip="B", lod=MID); p.letters("LOWERGATE", .20, WHITE, x=.35, z=10.62, y=-.15); p.letters("Patient & Visitor Parking", .15, WHITE, x=.35, z=10.40, y=-.15); p.disc(-2.55, -.14, 10.63, .20, .012, "paint_hospital"); p.letters("P", .24, WHITE, x=-2.55, z=10.51, y=-.156)
    w = b.walls([(-61.7, y1), (W1, y1)], CEIL, None, "stucco_white", closed=False, name="back wall", shadow=False)[0]
    with w.on(0, 0) as p: lines(p, np.arange(2.4, w.L, 2.4), 7.5, CEIL, w=.02); courses(p, 0, w.L, (9.9,), w=.02)
    b.box(-61.7, -56.1, y1, y1 + .2, 7.8, CEIL, "stucco_white", skip="DFR")                                # its other side, where it stands free
    lamps = [(x, y) for x in (-56, -47, -38, -30) for y in (8.5, 14.5) if y < 19] + [(x, y) for x in (-56, -47) for y in (22.5, 28.5, 34.5, 41.5)]
    for i, (x, y) in enumerate(lamps):
        with b.at(x, y, CEIL - .006, tilt=(180, 0)) as p: p.revolve(Profile(.11, 0).to(0, .004), "lamp_glow", n=(10, 0, 0), caps=False)
        if i % 2 == 0: b.mark("light", x, y, CEIL - .1, d=(0, 0, -1), light="spot")
    b.paving.append(np.round(b.campus(np.array([(-61.6, .1), (x1, .1), (x1, 19.9), (W1 + .7, 19.9), (W1 + .7, y1 + .7), (-61.6, y1 + .7)])), 2).tolist())          # behind the walls too: long needles reach through


# ---------------------------------------------------------------------------------------------- south side and back
CORN, HEAD, FOOT, SILL, BLIND = 33.82, 32.4, 21.55, 22.5, dict(mat="metal_pewter", tint=250)          # low part: top of its parapet (lidar), underside of the upper white band, lower band; its blind walls
POSTS = [round(45.65 + 4.54 * k + d, 2) for k in range(-1, 9) for d in (0, 1.95)]; THIN = [round(45.65 + 4.54 * k + d, 2) for k in range(-1, 9) for d in (.96, 2.92)]
def louvres(p, x0, x1, z0, z1, y=0., step=2.9):
    """Dark bronze louvres between slim posts (photograph 028)."""
    face(p, x0, x1, z0, z1, y, "bronze_dark", tint=140); [face(p, x0, x1, z, z + .035, y - .006, DUSK, FINE) for z in np.arange(z0 + .1, z1 - .05, .16)]; [face(p, x - .03, x + .03, z0, z1, y - .012, DUSK, MID) for x in np.arange(x0 + step, x1 - .5, step)]


def low_part(b):
    """Lower building on Lowergate Drive: white bands and, on the blue glass that lies .45 m behind them, shallow white posts in pairs with thin bars between them in the south (photograph 028, straightened) and round the south-east corner, blind walls of pale metal in the east and north (aerials of 2024); below them a strip window, louvres and the
    entrance of the garage in a granite wall. A corner of its roof is an open court for the plant."""
    x0, x1, y0, y1 = 17.0, 60.95, 38.9, 89.95
    def side_(p, u0, u1, posts, thin, seed, c0=0, c1=.45):
        face(p, u0, u1, HEAD, CORN, 0, WHITE); face(p, u0, u1, FOOT, SILL, 0, WHITE); under(p, u0, u1, 0, .5, HEAD, WHITE, MID); a, c = u0 + c0, u1 - c1; posts = [u for u in posts if a + .3 < u < c - .3]
        level(p, u0, u1, 0, .45, SILL, WHITE, MID); glazing(p, sorted([a, *posts, *[u for u in thin if a + .3 < u < c - .3], c]), [SILL, 23.12, 28.33, HEAD], .45, "office", [SILL], seed=seed, glass=SKY, mat=WHITE, bays=4, bar=(.06, .07), rail=(.12, .09))
        for u in posts: p.box(u - .15, u + .15, .32, .45, SILL, HEAD, WHITE, skip="BTD", lod=FINE); face(p, u - .16, u + .16, SILL, HEAD, .35, WHITE, COARSE)
        for z in (23.12, 28.33): face(p, u0, c, z - .07, z + .07, .40, WHITE, MID1)
    def blind(p, u0, u1):
        face(p, u0, u1, HEAD, CORN, 0, WHITE); under(p, u0, u1, 0, .12, HEAD, WHITE, MID); face(p, u0, u1, 22.9, HEAD, .12, **BLIND); level(p, u0, u1, 0, .12, 22.9, WHITE, MID); face(p, u0, u1, FOOT, 22.9, 0, WHITE)
        n = max(1, int(round((u1 - u0) / 3.04))); lines(p, np.linspace(u0, u1, n + 1)[1:-1], 22.9, HEAD, y=.12, w=.02); courses(p, u0, u1, (25.97, 29.03), y=.12, w=.02); lines(p, np.linspace(u0, u1, n + 1)[1:-1], HEAD, CORN)
    with south(b, x1) as p: side_(p, y0, y1, POSTS, THIN, 11)
    with east(b, y1) as p: side_(p, 51.6, x1, [53.6, 56.05, 58.0], [52.7, 54.55, 57.0, 59.0], 21, c0=.32); blind(p, x0, 51.6); p.box(51.6, 51.94, .06, .5, SILL, HEAD, WHITE, skip="BTD")
    with north(b, x0) as p: blind(p, y0, y1); louvres(p, 75.6, 89.2, 29.55, 32.2, .1)          # slot through which the cooling towers draw their air
    level(b, x0, x1, y0, y1, 33.5, ROOF, FAR); rim(b, [(56.2, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], 33.0, CORN, .5, WHITE, far=False); under(b, x0, x1, y0, y1, FOOT, PALE); court(b, x0 + .5, x1 - .5, y0, y1 - .5)
    with south(b, 60.3) as p:                                                 # storey below: strip window, louvres
        face(p, y0, 63.7, 17.1, FOOT, 0, DUSK); glazing(p, np.linspace(y0 + .3, 63.5, 14), [17.2, 21.2], -.03, "office", [17.1], seed=41, glass=SKY); louvres(p, 63.7, 85.4, 17.0, FOOT, -.02)
    # its back on Lowergate Drive: a dark recess over granite, a dark field in the north (aerials of 2024); the north side toward Clinic B is guessed after it
    with east(b, 85.4) as p: face(p, x0, 60.3, 18.4, FOOT, 0, DUSK); face(p, 36.0, 60.3, 17.05, 18.4, 0, GRAN); face(p, x0, 36.0, 17.05, 18.4, 0, DUSK); lines(p, np.arange(x0 + 2.9, 60, 2.9), 18.4, FOOT, w=.05); louvres(p, x0 + .4, 36.0, 13.6, 17.05, -.02)
    with north(b, x0) as p: face(p, 37.6, 85.4, 17.05, FOOT, 0, DUSK); lines(p, np.arange(40.5, 85, 2.9), 17.05, FOOT, w=.05)
    b.walls([(60.3, 85.4), (x0, 85.4), (x0, 37.6)], 17.05, None, GRAN, closed=False, name="back of the storey below", shadow=False)
    with west(b, y0) as p: face(p, x0, 56.0, 17.0, 33.19, 0, DUSK); face(p, 56.0, x1, 17.0, CORN, 0, DUSK)
    with east(b, y0) as p: face(p, 60.3, x1, 17.05, FOOT, -.01, DUSK, MID); face(p, 60.4, x1, SILL, HEAD, -.01, DUSK, MID)          # the blade beside the recess, from the other side
    w = b.walls([(60.95, 38.2), (60.95, 74.0), (56.0, 74.0)], 17.05, None, GRAN, closed=False, name="granite wall", shadow=False); level(b, 60.3, 60.95, 38.2, 74.0, 17.05, GRAN, MID)
    v = b.walls([(60.3, 74.0), (60.3, 85.4)], 17.0, 10.8, "concrete_smooth", closed=False, name="garage", shadow=False)[0]; v.recess(Void(10.2, 3.45, passage=False, depth=9, reveal="concrete_smooth"), 5.7, 11.55, mat=DEEPWALL, name="garage, back")
    with v.on(0, 0) as p: p.box(.0, 11.4, -.5, 0, 15.5, 17.0, "paint_hospital", skip="B", lod=ALL); p.letters("LOWERGATE WEST", .55, WHITE, x=6.4, z=15.95, y=-.51); p.disc(1.3, -.5, 16.25, .5, .012, WHITE, n=16); p.letters("P", .62, "paint_hospital", x=1.3, z=15.94, y=-.522); p.bar([(1.0, -.6, 13.05), (5.4, -.6, 13.05)], .06, .10, "paint_signal_red", lod=FINE)


def court(b, x0, x1, y0, y1):
    """Roof of the low part inside its parapet and the open court of the plant in it: upper floor with the cooling towers, lower floor with the pumps, a steel stair along the wall. Places and heights: lidar; fans and white plates: aerial of 2025."""
    px0, px1, py0, py1, up, dn, steel = 19.3, 58.7, 76.1, 87.3, 30.55, 28.0, dict(mat="galvanized", tint=120); STEP = 36.6
    level(b, x0, x1, y0, 75.35, 33.19, ROOF, MID); b.poly([(x, y, 33.0) for x, y in ((x0, 75.35), (x1, 75.35), (x1, y1), (x0, y1))], ROOF, holes=[[(x, y, 33.0) for x, y in ((px0, py0), (px0, py1), (px1, py1), (px1, py0))]], lod=MID)
    b.box(x0, x1, 75.35, 75.75, 33.0, 33.8, WHITE, skip="DLR", lod=MID)                                          # kerb between roof and court
    level(b, px0, STEP, py0, py1, up, ROOF, MID, tint=90); level(b, STEP, px1, py0, py1, dn, ROOF, MID, tint=110); side(b, STEP, py0, py1, dn, up, "concrete_smooth", True, MID)
    for (a, c), (e, f), z in (((px0, py0), (STEP, py0), up), ((STEP, py0), (px1, py0), dn), ((px1, py0), (px1, py1), dn), ((px1, py1), (STEP, py1), dn), ((STEP, py1), (px0, py1), up), ((px0, py1), (px0, py0), up)): b.quad((e, f, z), (a, c, z), (a, c, 33.0), (e, f, 33.0), "metal_panel_light", lod=MID, tint=90)
    # cooling towers: three cells under one deck, air through louvres in the long sides, low rings round the fans, two white plates beside every fan
    c0, c1, d0, d1, z = 19.95, 35.25, 78.25, 86.2, 36.1; w = b.walls([(c0, d0), (c1, d0), (c1, d1), (c0, d1)], z, up, "hvac", name="cooling towers", shadow=False, collide=False); level(b, c0, c1, d0, d1, z, "hvac", MID, tint=100); b.box(c0, c1, d0, d1, 33.5, z, "hvac", skip="D", tint=100, lod=FAR)
    for u in (2.85, 8.2, 13.0):
        for f, v in ((w[0], u), (w[2], c1 - c0 - u)): f.put(Panel(4.1, 3.6, "louver", .14), v, up + .5)
    for x, a in ((23.0, 1), (28.5, 1), (32.7, -1)):
        with b.at(x, 82.3, z) as p:
            p.revolve(Profile(1.80, 0).to(1.70, .36).to(1.62, .36).to(1.66, .04), "hvac", n=(24, 0, 0), caps=False, tint=190); p.revolve(Profile(1.78, 0).to(1.68, .36), "hvac", n=(0, 12, 0), caps=False, tint=190)
            for l, m in ((0, 24), (1, 12)): t = 2 * np.pi * np.arange(m) / m; p.poly(np.c_[1.66 * np.cos(t), 1.66 * np.sin(t), np.full(m, .05 if l == 0 else .3)], "paint_black", lod=(l,))
            for t in np.arange(6) * np.pi / 3 + .3: e, n = np.array([np.cos(t), np.sin(t)]), np.array([-np.sin(t), np.cos(t)]); p.quad((*(e * .3 - n * .2), .14), (*(e * 1.5 - n * .3), .12), (*(e * 1.5 + n * .3), .22), (*(e * .3 + n * .2), .26), "hvac", tint=170, lod=FINE)
            p.revolve(Profile(.36, .06).to(.36, .3).to(0, .33), "metal_panel_dark", n=(9, 0, 0), caps=False); level(p, -1.4, 1.4, -1.4, 1.4, .04, "paint_black", FAR)
            for s in (1, -1):
                with p.at(.9 * a, 2.3 * s - .1, 0, rot=-45 * a * s) as q: q.box(-1.25, 1.25, -.08, .08, 0, .6, "paint_white", skip="D", bevel=0, lod=MID)
    b.box(35.45, 36.2, 80.6, 84.0, up, 33.6, "hvac", skip="D", lod=MID)                                            # risers at the end of the towers
    # stair: over the kerb, down to the upper and on to the lower floor
    y2, y3 = 76.2, 77.3; ym = (y2 + y3) / 2
    b.box(29.95, 31.2, 74.55, 75.0, 33.19, 33.5, **steel, skip="D", lod=MID); b.box(29.95, 31.2, 75.0, y3, 33.82, 33.9, **steel, bevel=0, lod=MID); b.box(36.2, 37.6, y2, y3, up + .02, up + .1, **steel, bevel=0, lod=MID)
    for p0, p1 in (((31.2, ym, 33.82), (36.2, ym, up + .06)), ((37.6, ym, up + .06), (41.5, ym, dn + .04))):
        b.bar([p0, p1], y3 - y2, .1, "grating", lod=MID); q = np.array([p0, p1]); [b.bar(q + [0, y - ym, h], .04, .04, "galvanized", lod=FINE) for y in (y2 + .05, y3) for h in (.55, 1.0)]
        for y in (y2 + .05, y3):
            for t in (0, .33, .67, 1): x, _, h = q[0] + (q[1] - q[0]) * t; b.box(x - .02, x + .02, y - .02, y + .02, h, h + 1.0, "galvanized", skip="TD", lod=FINE)


def back(b):
    """What only the air sees between the tower and Clinic B."""
    q = [(-62.2, 37.75), (-50.7, 37.75), (-50.7, 48.5), (-56.0, 48.0), (-61.4, 42.0)]; b.poly([(x, y, 20.5) for x, y in q], ROOF, tint=60)
    for (a, c), m in zip(zip(q[2:], q[3:] + q[:1]), ("metal_panel_light",) * 3): b.quad((*a, CEIL), (*c, CEIL), (*c, 20.5), (*a, 20.5), m, tint=140)
    with west(b, 37.72) as p: face(p, -62.2, -61.2, CEIL, 20.5, 0, "metal_panel_light", tint=140)
    b.poly([(x, y, CEIL - .006) for x, y in ((-62.2, 37.75), (-61.4, 42.0), (-61.4, 37.75))], SOFF, tint=215, lod=MID)
    level(b, -50.7, -21.5, 37.6, 48.5, 18.2, ROOF, tint=60); level(b, -21.5, 17.0, 37.6, 48.0, 12.74, "roof_gravel"); rim(b, [(-21.5, 37.6), (-21.5, 48.5)], 18.2, 18.5, .3, "metal_panel_light", far=False)
    side(b, -50.7, 37.6, 48.5, 18.2, 20.5, "metal_panel_light", tint=140); side(b, -21.5, 37.6, 48.5, 12.7, 18.5, "metal_panel_light", tint=140)          # sides of the steps, toward the south


def outside(b):
    """Granite base of the glass box, steps that rise along the south gate."""
    b.walls([(60.9, 18.2), (65.3, 18.2), (65.3, 38.2), (65.12, 38.2)], 12.6, 8.6, GRAN, closed=False, name="granite base", shadow=False); side(b, 60.7, 17.4, 19.4, 7.0, 22.65, DUSK, True, MID)          # and the slit between gate and glass box
    for fr, u0, u1 in ((west(b, 18.9), 61.0, 65.02), (south(b, 65.02), 18.9, 31.75), (east(b, 31.75), 61.0, 65.02)):
        with fr as p: face(p, u0, u1, 12.45, 12.7, .012, DUSK, MID)
    level(b, 60.9, 65.3, 18.2, 31.8, 12.6, GRAN); level(b, 65.2, 65.3, 31.8, 38.2, 12.6, GRAN, MID)
    with east(b, 31.70) as p: face(p, 60.35, 61.20, 12.58, 22.7, 0, DUSK, MID)                       # joint between glass box and recess: one looked into the hollow house there from the platform
    b.collide_box(60.4, 65.02, 18.9, 31.75, 9.0, 16.0)
    x0, x1 = 60.95, 63.45; r = 1.55 / 10
    with b.at((x0 + x1) / 2, 1.8, 9.27, rot=0) as p: p.steps(x1 - x0, 10, rise=r, run=.305, mat="step_concrete", landing=0)
    with b.at((x0 + x1) / 2, 4.38, 10.04, rot=0) as p: p.steps(x1 - x0, 5, rise=.154, run=.305, mat="step_concrete", landing=0)
    ring = [(x0, 1.8), (x1, 1.8), (x1, 3.16), (x0, 3.16)]; pave(b, ring, 9.27, bare=(0, 2)); pave(b, [(x0, 4.38), (x1, 4.38), (x1, 7.4), (x0, 7.4)], 10.04, bare=(0,))
    for x in (61.1, 62.25, 63.4): b.handrail([(x, -.95, 7.72), (x, 1.8, 9.27), (x, 3.16, 9.27), (x, 4.38, 10.04)], end=.3, rails=2, mat=FRAME, n=(7, 4, 5), collide=x > 63)


# the forecourt lies up to .85 m lower than the footpath of Clifton Road; walls of seat height, .5 m, hold the beds between them. Line and heights: lidar (every return within 5 cm) and the aerial of 2025
SEAT_N = [(-39.6, -9.35, 7.60), (-38.2, -8.05, 7.65), (-36.3, -6.75, 7.72), (-34.4, -5.85, 7.79), (-32.6, -5.3, 7.97), (-30.8, -4.98, 8.05), (-29, -4.9, 8.10), (-27, -5.18, 8.11), (-25, -5.85, 8.11), (-23, -6.7, 8.11), (-21, -7.65, 8.11), (-19, -8.45, 8.11), (-17, -9.05, 8.11), (-15, -9.28, 8.11),
          (-13, -9.05, 8.11), (-11, -8.25, 8.11), (-9, -7.15, 8.11), (-7.2, -5.85, 8.11), (-5.6, -4.6, 8.11)]
SEAT_S = [(.7, -10.35, 8.12), (1.8, -9.2, 8.12), (3.3, -8.0, 8.12), (5, -6.95, 8.12), (7, -6.0, 8.12), (9, -5.35, 8.12), (11, -5.0, 8.12), (13, -4.85, 8.12), (15, -4.82, 8.12), (17, -4.85, 8.12), (19, -4.9, 8.12), (21, -5.1, 8.12), (23, -5.5, 8.12), (25, -6.0, 8.12), (27, -6.65, 8.12), (29, -7.3, 8.12), (31, -7.9, 8.12),
          (33, -8.35, 8.12), (35, -8.7, 8.12), (37, -9.0, 8.12), (39, -9.25, 8.12), (41, -9.5, 8.12), (43, -9.7, 8.12), (45, -9.82, 8.12), (47, -9.85, 8.12), (49, -9.8, 8.12), (51, -9.68, 8.12), (53, -9.5, 8.12), (55, -9.3, 8.12), (57, -8.95, 8.12), (58.8, -8.35, 8.12), (60.3, -7.4, 8.12), (61.4, -6.45, 8.12), (62.1, -5.75, 8.12), (62.65, -5.05, 8.12), (63.05, -4.35, 8.14), (63.32, -3.7, 8.18)]


# kerbs of the beds: outer edge with the bed on its left, and the height of the top, .15 to .2 m above the paving (lidar, aerial of 2025, photographs 022 and 029)
KERB_N = [(-30.2, -4.75, 7.81), (-30.2, -1.5, 7.78), (-34, -1.5, 7.62), (-38, -1.5, 7.50), (-42, -1.5, 7.36), (-46, -1.5, 7.20), (-50, -1.5, 7.05), (-54.3, -1.5, 6.95), (-55.5, -1.63, 6.86), (-56.4, -2.0, 6.76), (-57.0, -2.65, 6.69), (-57.4, -3.6, 6.63), (-57.5, -6, 6.46), (-57.55, -9, 6.27), (-57.6, -12.05, 6.08),
          (-54, -12.05, 6.26), (-50, -12.05, 6.34), (-46, -12.05, 6.47), (-42, -12.05, 6.65), (-38, -12.05, 6.78), (-34, -12.05, 6.92), (-30, -12.05, 7.05), (-26, -12.05, 7.17), (-22, -12.05, 7.28), (-17.5, -12.0, 7.41), (-15.6, -11.9, 7.49), (-13.8, -11.65, 7.54), (-12, -11.15, 7.58), (-10.2, -10.45, 7.61), (-8.6, -9.7, 7.65),
          (-7.2, -8.85, 7.69), (-6.0, -7.85, 7.73), (-5.25, -6.95, 7.77), (-4.9, -5.95, 7.80), (-5.0, -4.9, 7.81)]
KERB_S = [(.15, -10.4, 7.80), (.15, -11.2, 7.79), (.6, -11.85, 7.81), (1.6, -12.1, 7.84), (6, -12.12, 8.02), (10, -12.12, 8.16), (14, -12.12, 8.38), (18, -12.12, 8.50), (22, -12.12, 8.53), (27, -12.12, 8.50)]
KERB_P = [(71.75, 9.0, 9.86), (71.4, 12, 10.03), (70.9, 15, 10.23), (70.7, 18, 10.43), (70.4, 20.5, 10.58), (70.1, 25, 10.83), (69.75, 28.5, 11.02), (69.3, 35, 11.36), (68.8, 40, 11.61), (68.3, 45, 11.81), (67.95, 49.5, 11.98), (67.75, 51.6, 12.05)]     # beside the footpath of Gambrell Drive
KERB_W = [(64.66, 56.3, 12.42), (66.6, 56.3, 12.32), (69.2, 56.3, 12.19)]; KERB_G = [(67.7, 73.35, 12.36), (65.3, 75.12, 12.35), (64.66, 75.12, 12.35)]                                                                             # ends of the bed beside the shafts
SHAFTS = [(-35.7, -32.7, -10.4, -7.7, 7.49), (9.6, 13.8, -12.0, -9.4, 8.42), (66.3, 69.1, -2.2, .75, 9.07)]                    # three air shafts below gratings: x, y with the rim, height (lidar: their floors lie at 2.6)


def strip(b, path, w, foot, mat, lod=ALL, ends=True, left=True):
    """Low wall along (x, y, top); foot: height of its lower edge. Its left side is the y+ side when x grows; left=False: that side is buried."""
    q = np.array(path, float); t = np.gradient(q[:, :2], axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; m = np.c_[-t[:, 1], t[:, 0]] * w / 2; L, R = q[:, :2] + m, q[:, :2] - m; z = q[:, 2]; u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1))]
    for i in range(len(q) - 1):
        j = i + 1; b.quad((*R[i], z[i]), (*R[j], z[j]), (*L[j], z[j]), (*L[i], z[i]), mat, uv=[(u[i], 0), (u[j], 0), (u[j], w), (u[i], w)], lod=lod)
        b.quad((*R[i], foot), (*R[j], foot), (*R[j], z[j]), (*R[i], z[i]), mat, uv=[(u[i], foot), (u[j], foot), (u[j], z[j]), (u[i], z[i])], lod=lod); b.quad((*L[j], foot), (*L[i], foot), (*L[i], z[i]), (*L[j], z[j]), mat, uv=[(-u[j], foot), (-u[i], foot), (-u[i], z[i]), (-u[j], z[j])], lod=lod) if left else None
    if ends: b.quad((*L[0], foot), (*R[0], foot), (*R[0], z[0]), (*L[0], z[0]), mat, lod=lod); b.quad((*R[-1], foot), (*L[-1], foot), (*L[-1], z[-1]), (*R[-1], z[-1]), mat, lod=lod)
    return L, R, z


def every(path, step):
    """A smooth line through the measured points, one point every step metres."""
    from scipy.interpolate import CubicSpline
    q = np.array(path, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1))]; t = np.linspace(0, s[-1], max(2, int(round(s[-1] / step)) + 1)); return np.c_[CubicSpline(s, q[:, :2])(t), np.interp(t, s, q[:, 2])]


def beds(b):
    """Kerbs of the beds along the footway, gratings of the two air shafts in them, planter beside the pier of the north gate."""
    for path in (KERB_N, KERB_S, KERB_P, KERB_W, KERB_G):
        for lod, tol in ((FINE, 0), (MID1, .16)):
            q = np.array(path); q = q if not tol else q[[any(np.hypot(*(a - c)[:2]) < 1e-6 for c in np.array(LineString(q).simplify(tol).coords)) for a in q]]; d = np.diff(q[:, :2], axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; m = np.r_[d[:1], d] + np.r_[d, d[-1:]]; n = np.c_[-m[:, 1], m[:, 0]]; n *= (.15 / (n * np.r_[np.c_[-d[:, 1], d[:, 0]], [[-d[-1, 1], d[-1, 0]]]]).sum(1))[:, None]
            i = q + np.c_[n, np.zeros(len(q))]; u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1))]
            for a in range(len(q) - 1):
                c = a + 1; b.quad(q[a], q[c], i[c], i[a], "concrete_smooth", uv=[(u[a], 0), (u[c], 0), (u[c], .15), (u[a], .15)], lod=lod); b.quad((*q[a, :2], q[a, 2] - .55), (*q[c, :2], q[c, 2] - .55), q[c], q[a], "concrete_smooth", uv=[(u[a], 0), (u[c], 0), (u[c], .55), (u[a], .55)], lod=lod)
                b.quad((*i[c, :2], q[c, 2] - .3), (*i[a, :2], q[a, 2] - .3), i[a], i[c], "concrete_smooth", uv=[(-u[c], 0), (-u[a], 0), (-u[a], .3), (-u[c], .3)], lod=lod)
    for x0, x1, y0, y1, z in SHAFTS:
        o, w = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), .3; i = o + np.array([(w, w), (-w, w), (-w, -w), (w, -w)])
        for k in range(4): j = (k + 1) % 4; b.quad((*o[k], z), (*o[j], z), (*i[j], z), (*i[k], z), "concrete_smooth", lod=MID); b.quad((*o[k], z - .5), (*o[j], z - .5), (*o[j], z), (*o[k], z), "concrete_smooth", lod=MID)
        level(b, x0 + w, x1 - w, y0 + w, y1 - w, z - .012, "louver", MID, tint=40); [b.box(x0 + w, x1 - w, y - .02, y + .02, z - .012, z + .004, DARK, skip="BLRFD", lod=FINE) for y in np.linspace(y0 + w, y1 - w, 4)[1:-1]]
    x0, x1, y0, y1, z, t = -60.75, -59.35, -1.3, 1.3, 6.88, .13; b.box(x0, x1, y0, y0 + t, 6.0, z, "concrete_smooth", skip="D", lod=MID); b.box(x0, x1, y1 - t, y1, 6.0, z, "concrete_smooth", skip="D", lod=MID)
    for a, c in ((x0, x0 + t), (x1 - t, x1)): b.box(a, c, y0 + t, y1 - t, 6.0, z, "concrete_smooth", skip="DFB", lod=MID)
    level(b, x0 + t, x1 - t, y0 + t, y1 - t, z - .07, "mulch_pine", MID); b.collide_box(x0, x1, y0, y1, 6.0, z)
    b.box(76.0, 79.7, -9.4, -6.0, 8.2, 9.13, "granite_umber", skip="DT", lod=MID); b.box(75.95, 79.75, -9.45, -5.95, 9.13, 9.2, "concrete_smooth", skip="D", lod=MID)   # low block of dark stone with a pale cap at the corner of Gambrell Drive (photograph 058, aerial)


def forecourt(b):
    """Seat walls of the forecourt, the low wall beside the steps, the ramp with a balustrade of glass along the granite wall in the south-east."""
    for path in (SEAT_N, SEAT_S):
        strip(b, every(path, 1.1), .45, 7.05, GRAN, FINE); strip(b, every(path, 3.4), .45, 7.05, GRAN, MID1)
        c = np.array([(*a[:2], np.interp(a[0], np.array(path)[:, 0], np.array(path)[:, 2])) for a in np.array(LineString(every(path, .5)[:, :2]).simplify(.22).coords)]); t = np.gradient(c[:, :2], axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; m = np.c_[-t[:, 1], t[:, 0]] * .23; n = len(c); v = np.vstack([np.c_[c[:, :2] + m, np.full(n, 7.0)], np.c_[c[:, :2] + m, c[:, 2]], np.c_[c[:, :2] - m, c[:, 2]], np.c_[c[:, :2] - m, np.full(n, 7.0)]]); i = np.arange(n - 1)
        b.collide(v, np.vstack([f for a in (0, 1) for f in (np.c_[i + a * n, i + a * n + n, i + 1 + a * n], np.c_[i + 1 + a * n, i + a * n + n, i + 1 + a * n + n])]))
    strip(b, [(63.4, -3.55, 8.22), (63.56, -2.5, 8.3), (63.62, -1.2, 8.35), (63.62, 1.8, 9.42), (63.62, 3.1, 9.45), (63.62, 4.5, 10.15)], .32, 7.0, GRAN, MID)
    beds(b); south_walk(b)


def south_walk(b):
    """Way out of the stair in the glass box: platform and walk along the granite wall on a wall of its own with a balustrade of glass, three steps down to the footpath; behind it a deep shaft below two gratings (the lidar reaches its floor 16 m lower)."""
    f = b.walls([(60.4, 31.0), (60.4, 39.0)], 22.7, 10.8, DUSK, closed=False, name="recess beside the glass box", shadow=False)[0]; f.put(Door(1.1, 2.3, leaves=1, leaf=Leaf("p", (), handle="long"), frame=.06, mat=DUSK, depth=.08, use="stair"), 5.35, 12.62)
    with f.on(0, 0) as p: lines(p, (1.95, 3.15, 4.35, 6.35, 7.35), 12.62, 17.5)
    z = 12.6; edge = [(65.2, 31.8), (65.2, 38.2), (64.6, 38.2), (64.6, 44.2), (62.75, 46.2), (62.75, 54.2)]; ring = [(60.4, 31.8), *edge, (62.75, 56.6), (60.95, 56.6), (60.95, 39.0), (60.4, 39.0)]; b.poly([(x, y, z) for x, y in ring], "walk_concrete", lod=MID)
    b.collide(np.array([(x, y, z) for x, y in ring]), earcut2([np.array(ring)])); b.paving.append(np.round(b.campus(np.array(ring)), 2).tolist())
    glass = "glass_clear" if '"glass_clear"' in _known else SKY
    way = np.diff(np.array(edge), axis=0); way /= np.linalg.norm(way, axis=1)[:, None]; bend = [0, *[.12 * np.tan(np.arcsin(np.clip(a[0] * c[1] - a[1] * c[0], 0, 1)) / 2) for a, c in zip(way, way[1:])], 0]; bend[1] = .10          # the wall stands .12 outside the edge: longer by this at corners that turn outward
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(edge[:-1], edge[1:])):
        own = y1 > 38.3 or x1 < 65
        d = np.array([x1 - x0, y1 - y0]); L = float(np.hypot(*d)); n = max(1, int(round(L / 1.35))); l0, l1, low = -bend[i], L + bend[i + 1], 10.5 if own else z - .05
        with b.at(x0, y0, 0, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as p:                      # x along the edge, the outside at y < 0
            p.quad((l0, -.12, low), (l1, -.12, low), (l1, -.12, z + .06), (l0, -.12, z + .06), GRAN, lod=MID); p.quad((l0, -.12, z + .06), (l1, -.12, z + .06), (L, .10, z + .06), (0, .10, z + .06), GRAN, lod=MID); p.quad((L, .10, z), (0, .10, z), (0, .10, z + .06), (L, .10, z + .06), GRAN, lod=FINE)
            p.quad((0, 0, z + .08), (L, 0, z + .08), (L, 0, z + 1.0), (0, 0, z + 1.0), glass, lod=MID); p.box(0, L, -.025, .025, z + 1.0, z + 1.045, FRAME, lod=MID); p.box(0, L, -.02, .02, z + .05, z + .085, FRAME, skip="D", lod=FINE)
            for k in range(n + 1): p.box(L * k / n - .018, L * k / n + .018, -.02, .02, z + .06, z + 1.0, FRAME, skip="TD", lod=FINE)
            p.collide_box(0, L, -.05, .05, 10.8, z + 1.0)
    with b.at(62.75, 55.4, z, rot=90) as p: p.steps(2.4, 3, rise=.15, run=.32, mat="step_concrete", landing=0)
    x0, x1, y0, y1, t = 60.95, 64.62, 56.6, 74.9, 12.75; level(b, x0, x1, y0, y1, t, GRAN, MID); side(b, x1, y0, y1, 11.4, t, GRAN, True, MID); face(b, x0, x1, z - 1.2, t, y0, GRAN, MID); b.quad((x1, y1, 10.8), (x0, y1, 10.8), (x0, y1, t), (x1, y1, t), GRAN, lod=MID)
    for a, c in ((57.2, 65.9), (67.4, 74.4)):
        level(b, x0 + .35, x1 - .35, a, c, t + .008, "louver", MID, tint=40); [b.box(x0 + .35, x1 - .35, y - .02, y + .02, t + .004, t + .02, DARK, skip="BLRFD", lod=FINE) for y in np.linspace(a, c, 8)]
    b.collide_box(x0, x1, y0, y1, 10.8, t)


def masses(b):
    """Closed solids for the shadow and for walking."""
    s = b.shadow_box; s(-10.2, 60.51, YW, 18.42, BOT, TOP); s(-61.84, -22.2, YW, 18.42, BOT, TOP); s(-61.25, 61.0, 18.42, 32.7, 11.2, 57.58); s(-10.6, 56, 32.7, YES, BOT, TOP); s(-56.7, -21.9, 32.7, YEN, BOT, TOP); s(-20.2, -11.15, 8.57, 39.1, 12, 58.45); s(-19.6, -8.35, 10.09, 38.2, 57, 62.28)
    s(61, 65.02, 18.9, 31.75, 10, 56.6); s(-65.2, -61.25, 18.9, 31.75, 21.85, 56.6); s(-64, -51.2, 34, 37.75, 20.2, 55.2); s(-62, -51.2, 32.7, 34, 20.2, 55.2); s(49.5, 63.95, 34.1, 38.05, 17.5, 55.2); s(49.5, 61.2, 32.7, 34.1, 17.5, 55.2); s(-61.7, 59.1, .1, 18.42, 21.0, 24.1); s(HX0, 59.1, -1, 37.6, 7, 21.0); s(17, 60.95, 38.9, 89.95, 21.45, 33.7); s(20.2, 35, 78.5, 86, 33, 36.1); s(17, 60.3, 37.6, 85.4, 11, 21.45)
    s(59.1, 60.9, -1, 17.9, 9, 23.27); s(-64.1, -61.7, -1, 7.65, 6, 23.24); s(-64.1, -61.7, 13.17, 17.4, 6, 23.24); s(-64.1, -61.7, 7.65, 13.17, 20, 23.24); s(-61.7, -50.7, 5, 42, CEIL, 20.5); s(-56, -50.7, 42, 48, CEIL, 20.5); s(-50.7, HX0, 5, 47.4, CEIL, 18.2); s(-25.3, 17, 37.6, 47, 7, 12.7)


def build():
    b = Building("hospital-tower", "Emory University Hospital Tower", osm=["way/293658372"], origin=(335.6, 48), angle=270.67, floors=(FLOOR, 12.6, 17.35, 22.63, 28.3, 32.9, 37.45, 42.0, 46.6)); b.paving = getattr(b, "paving", []); b.thrift = "far"; b.services = None
    marble(b); boxes(b); core(b); stairs(b); podium(b); hall(b); doors(b); gates(b); loggia(b); arrival(b); low_part(b); back(b); outside(b); forecourt(b); masses(b)
    b.foot_ok(7, "the model draws the floor of the garage behind the entrance", 55, 80, 12); b.foot_ok(7, "the model draws the floor of the garage behind the entrance", -37, 25, 12)
    b.note("hospital-tower: guessed: the back and the north side of the low part on Lowergate Drive (the south side repeated), how the lobby's glass, the garage entrance and the back wall stand in the covered drop-off (seen in one dusk photograph through columns), everything between tower and Clinic B.")
    return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 1800), check="--check" in sys.argv)
