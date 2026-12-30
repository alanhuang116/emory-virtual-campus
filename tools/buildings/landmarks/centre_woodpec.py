"""George W. Woodruff P.E. Center (John Portman 1983; hip roof, east portico and entrance tower 2004). Emory no. 1400, OSM way/42614607.

Frame: x east, y north, origin campus (-150, 250), z = world height. The long side above the track (south) is the front.
Roofs, white slopes and bleachers from the 2018 lidar (5 to 10 cm), their colours and what stands on them from the aerial photographs of 2024 and 2025 (roofs/woodpec.json). Facades from photographs solved together (poses/woodpec.json): tower, sign block and portico
5 to 10 cm, south front and track entrance 10 to 20 cm. No photograph shows the west side and the eastern half of the north wall."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from kit import *
from kit.mesh import MAT

# The great roof is a light dusty rose from the air (sRGB 173/142/141), nearly three times lighter than roof_metal_red; concrete_mauve has the same hue but no seams and stands in until the rose metal exists.
RED, RT = ("roof_metal_rose", None) if "roof_metal_rose" in MAT else ("concrete_mauve", 200)
RIB, BITUMEN, STRIPM = "metal_seam_white", "roof_membrane_grey", "roof_capsheet"
CR, TAN, WH, ST, TR, PW, CO = "stucco_ivory", "stucco_greige", "stucco_white", "granite_ashlar", "paint_cream", "paint_white", "step_concrete"

EAVE = 9.86                                              # upper edge of the main roof
WX0, WX1, WY0, WY1 = -77.8, 64.5, -.92, 49.3             # upper walls
TX0, TX1, TY0, TY1 = 61.45, 75.29, 40.81, 49.09          # entrance tower
SX0, SX1, SY1 = 63.86, 70.51, 60.52                      # sign block
RN, RW = 43.2, -67.9                                     # the great roof ends here over the flat strip in the north; only its west corner runs on to y 45.9
BX0, BX1, BY0, BY1 = -29.7, .6, 46.7, 68.4               # raised block over the open deck (its north edge keeps its distance to the wall below, which stands 1 m too far north)
STRIP = 9.33                                             # flat strip between the great roof and the low north part
PIERS = (-77.75, -70.55, -63.0, -55.4, -47.8, -40.15, -32.55, -24.95, -17.4, -12.4, -4.85) + tuple(2.81 + 7.655 * k for k in range(9))   # left edges, 0.70 wide
slope = lambda y: .7073 * y + 3.957                      # the white slopes above the track
SK = np.array([.477, -.879])                             # direction of the skew wall and stair in the track entrance

# ---- profiles (out, up)
BOARD = Profile().by(.02).by(0, .05).by(-.02).by(0, .40).back()                          # eave board with its small trim
LIP = Profile().by(.27).by(0, .085).back()                                               # brown-red edge of the roof
CLAP = Profile().by(.0, .02)                                                             # stepped, ribbed fascia of the portico, foot at 7.74, top at the soffit
for k in range(3): CLAP = CLAP.by(.022 if k else .03, .0).by(-.022, .2)
CLAP = CLAP.by(.05).by(0, .035)
for k in range(4): CLAP = CLAP.by(.022, .0).by(-.022, .195)
CLAP = CLAP.cavetto(.03, .07, 2).torus(.09, .045, 3).back()
CAPST = Profile().by(.19).by(0, .075).by(-.13).torus(.05, .035, 3).torus(.045, .02, 3).back()   # thin slab and double roll on the stone base


def face(b, pts, n, mat, **k):
    """Polygon in space, turned round if it does not look towards n."""
    q = np.asarray(pts, float); m = np.cross(q, np.roll(q, -1, 0)).sum(0); b.poly([tuple(v) for v in (q if m @ np.asarray(n, float) > 0 else q[::-1])], mat, **k)
def down(b, pts, z, mat, **k): b.poly([(x, y, z) for x, y in pts][::-1], mat, **k)        # a soffit over a counter-clockwise plan polygon
def up(b, pts, z, mat, **k): b.poly([(x, y, z) for x, y in pts], mat, **k)
def ring(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# Heights of the paving outside, taken from the lidar and written down as numbers: the ground build lowers the terrain under the floors of the models, so a floor that followed the drawn terrain would sink a little deeper with every export.
PORTICO = ([-1.9, 1.2, 4.2, 7.2, 10.25, 13.3, 16.3, 19.3, 22.35, 25.4, 28.4, 31.4, 34.45, 37.5], [-2.17, -2.08, -1.95, -1.87, -1.82, -1.78, -1.76, -1.71, -1.69, -1.71, -1.76, -1.82, -1.87, -1.95])
PORCH = lambda x: float(np.interp(x, [70.03, 75.5], [-1.84, -2.16]))                      # level before the doors, then a gentle fall to the arch
YARD_IN = ([2, 6.5, 10.39, 10.41, 16, 21.39, 21.41, 25, 30, 35, 41.5], [-9.17, -9.08, -9.02, -8.66, -8.63, -8.62, -9.10, -9.06, -8.98, -8.91, -8.93])   # along the wall below the eave
YARD_OUT = ([2, 21, 41], [-9.31, -9.26, -9.18])                                          # along the walk beside the track


def APRON(x, y):
    """Paving before the arch: -2.16 at the porch, on the walk's own heights at its rim."""
    k = float(np.interp(x, [75.5, 79.1], [0, 1])); a = np.interp(y, [40.5, 42.7, 47.15, 48.4], [-2.02, -2.16, -2.16, -2.19]); c = np.interp(y, [40.5, 42.7, 47.15, 48.4], [-2.12, -2.175, -2.205, -2.215]); return float(a + (c - a) * k)


def far_floor(b, G, mat):
    """The far stage of a paving: one quad, two where the floor is humped along y, lifted until the ground below it nowhere comes through."""
    def under(j, k):                                                                       # how far the quad between the rows j and k lies under the paving
        u, v = np.meshgrid(np.linspace(0, 1, len(G)), (G[0, j:k + 1, 1] - G[0, j, 1]) / (G[0, k, 1] - G[0, j, 1]), indexing="ij"); z = G[..., 2]
        return z[:, j:k + 1] - z[0, j] * (1 - u) * (1 - v) - z[-1, j] * u * (1 - v) - z[0, k] * (1 - u) * v - z[-1, k] * u * v
    n = G.shape[1] - 1; d = under(0, n); rows = [0, int(d.max(0).argmax()), n] if d.max() > .12 else [0, n]; e = (0, 0, max(float(under(j, k).max()) for j, k in zip(rows, rows[1:])))
    for j, k in zip(rows, rows[1:]): b.quad(G[0, j] + e, G[-1, j] + e, G[-1, k] + e, G[0, k] + e, mat, lod=FAR)


def paved(b, x0, x1, y0, y1, mat, level, nx=3, ny=8, skirt="", depth=.7):
    """Paving with the given heights level(x, y); skirt: the edges W E S N that get an apron into the ground."""
    xs, ys = np.linspace(x0, x1, nx), np.linspace(y0, y1, ny); G = np.array([[(x, y, level(x, y)) for y in ys] for x in xs])
    b.grid(G, mat, uv=np.stack([G[..., 0], G[..., 1]], -1), uv_done=True, lod=(0, 1)); far_floor(b, G, mat)
    k = 3 if nx * ny == 100 else 1; H = G[::k, ::k]
    for i in range(len(H) - 1):
        for j in range(H.shape[1] - 1): b.collide_quad(H[i, j], H[i + 1, j], H[i + 1, j + 1], H[i, j + 1])
    for e in skirt:
        q = {"W": G[0, ::-1], "E": G[-1], "S": G[:, 0], "N": G[::-1, -1]}[e]; b.poly([*[(x, y, z - depth) for x, y, z in q], *[tuple(v) for v in q[::-1]]], "concrete_cast" if mat == CO else mat, lod=(0, 1))
    return lambda x, y: float(level(x, y))


def ground_floor(b, x0, x1, y0, y1, mat, nx=3, ny=8, lift=.02, level=None):
    """Paving that lies on the drawn terrain; level(x, y): never lower than this."""
    xs, ys = np.linspace(x0, x1, nx), np.linspace(y0, y1, ny); Z = np.array([[max(b.ground(x, y) + lift, level(x, y) if level else -99) for y in ys] for x in xs])
    G = np.array([[(x, y, Z[i, j]) for j, y in enumerate(ys)] for i, x in enumerate(xs)]); b.grid(G, mat, uv=np.stack([G[..., 0], G[..., 1]], -1), uv_done=True, lod=(0, 1)); far_floor(b, G, mat)
    k = 3 if nx * ny == 100 else 1; G = G[::k, ::k]
    for i in range(len(G) - 1):
        for j in range(G.shape[1] - 1): b.collide_quad(G[i, j], G[i + 1, j], G[i + 1, j + 1], G[i, j + 1])
    return lambda x, y: float(max(b.ground(x, y) + lift, level(x, y) if level else -99))


def roofs(b):
    r = b.roof([(-80.45, -3.42), (75.42, -3.42), (75.42, 45.9), (-80.45, 45.9)], EAVE, 18.33, mat=RED, tint=RT, holes=[[(RW, RN), (TX0 + .1, RN), (TX0 + .1, TY0 + .1), (76.5, TY0 + .1), (76.5, 47), (RW, 47)]], tiles=False, caps=False, name="main roof")
    t = b.roof([(59.95, 38.85), (76.45, 38.85), (76.45, 50.42), (59.95, 50.42)], 13.4, 18.4, mat=RED, tint=RT, tiles=False, caps=False, name="tower roof")
    for q in (r, t):
        L = q.lines()
        with b.at(tint=RT) as p:
            for a, c in list(L["ridge"]) + list(L["hip"]): p.bar([tuple(np.add(a, (0, 0, .015))), tuple(np.add(c, (0, 0, .015)))], .26, .07, RED, lod=MID)
    # edges: brown-red lip, cream board; level soffit. The path leaves out the piece inside the tower
    p = [(RW, 45.63), (-80.18, 45.63), (-80.18, -3.15), (75.15, -3.15), (75.15, TY0)]
    k = dict(tol=(0, .04, .15), min_out=(0, 0, 0)); b.sweep(p, BOARD, TR, z=9.32, **k); b.sweep(p, LIP, RED, z=9.77, tint=RT)      # the board is flat, yet it must stay in every stage: without it one looks through under the whole edge
    zn = EAVE + (45.9 - RN) * .33130; p = [(TX0, RN - .27), (RW, RN - .27)]                   # over the strip the edge lies higher: board, lip and the wall that carries them
    b.sweep(p, BOARD, TR, z=zn - .54, **k); b.sweep(p, LIP, RED, z=zn - .09, tint=RT); down(b, ring(RW, RN - .4, TX0, RN - .27), zn - .53, TR, lod=FINE)
    b.walls([(TX0, RN - .4), (RW, RN - .4)], zn - .5, 9.2, TAN, closed=False, name="under the north edge", shadow=False, below=0)
    face(b, [(RW, RN - .4, 9.2), (RW, 45.9, 9.2), (RW, 45.9, EAVE), (RW, RN, zn), (RW, RN - .4, zn)], (1, 0, 0), TR)      # where the west corner runs on
    q = [(60.22, 39.12), (76.18, 39.12), (76.18, 50.15), (60.22, 50.15)]
    b.sweep(q, Profile().by(.02).by(0, .04).by(-.02).by(0, .14).back(), TR, z=13.12, closed=True); b.sweep(q, Profile().by(.12).by(0, .1).by(.15).by(0, .09).back(), RED, z=13.2, closed=True, tint=RT)
    S = "siding_white"; uv = lambda pts: np.array([(y, x) for x, y in pts][::-1], float)
    for pts, v in (([(-80.18, -3.15), (75.15, -3.15), (72.3, -1.7), (WX1, -1.7), (WX1, WY0), (WX0, WY0)], 1), ([(75.15, -3.15), (75.15, TY0), (72.3, TY0), (72.3, -1.7)], 0), ([(-80.18, 45.63), (-80.18, -3.15), (WX0, WY0), (WX0, 43)], 0), ([(RW, 43), (RW, 45.63), (-80.18, 45.63), (WX0, 43)], 1)):
        down(b, pts, 9.33, S, tint=112, uv=uv(pts) if v else None)
    down(b, ring(60.22, 39.12, 76.18, 50.15), 13.185, S, holes=[[(x, y, 13.185) for x, y in ring(TX0, TY0, TX1, TY1)]], tint=140)
    for x in list(np.arange(-73.8, 62, 7.655)): b.pipe([(x, -3.18, 9.72), (x, -3.18, 9.24), (x, -2.9, 9.2), (x, WY0 - .05, 9.2)], .04, PW, n=(6, 0, 0), lod=FINE)
    for y in np.arange(2.2, 38, 6.16): b.pipe([(75.19, y, 9.79), (75.19, y, 9.6)], .05, PW, n=(8, 0, 0), lod=FINE)
    return r, t


# ---- windows
HALL = Window(5.0, 1.9, Fixed(7, 3), mat=TR, frame=.07, muntin=.04, depth=.10, use="hall", lod2=True)
TOPL = Window(5.08, .82, Fixed(7, 1), mat=PW, frame=.07, muntin=.05, depth=.13, use="hall")
LOWL = Window(5.08, 1.36, Fixed(2, 1), div_x=[-1.13, 1.13], mullion=.2, mat=PW, frame=.07, muntin=.05, depth=.13, use="hall")


def south_wall(b):
    """Upper wall under the eave: piers every 25 ft, six window bays in the west, blank bays east of them, a gutter walk behind the parapet."""
    w = b.walls([(WX0, 6), (WX0, WY0), (-55.4, WY0), (-55.4, -2.15), (-31.85, -2.15), (-31.85, WY0), (WX1, WY0)], 9.34, 2.0, CR, closed=False, name="upper south", shadow=False, below=0)
    a, m, c = w[1], w[3], w[5]
    for x in (-73.35, -66.22, -58.6): a.put(HALL, a.u_of(x, WY0), 6.1)
    for x in (-51.53, -43.9, -36.25): m.put(LOWL, m.u_of(x, -2.15), 5.9, room=int(x)); m.put(TOPL, m.u_of(x, -2.15), 7.33, room=int(x))
    c.put(Window(2.1, 2.1, Louver(.13), mat="louver", glass="louver", frame=.05, depth=.12), c.u_of(-14.55, WY0), 6.85)
    for k, x in enumerate(PIERS):
        y = -2.15 if 3 <= k <= 6 else WY0
        b.box(x, x + .7, y - .12, y, 5.2, 9.34, CR, skip="BTD", lod=(0, 1), bevel=0); b.box(x + .17, x + .53, y - .22, y - .12, 5.2, 9.34, CR, skip="BTD", lod=FINE, bevel=0)
    with a.on(0, 0) as p:
        for x in (-51.2, -28): pass
    for x, y, z, k in ((-51.0, -2.15, 8.75, "flood"), (-47.45, -2.37, 7.2, "pack"), (-28.0, -2.75, 5.65, "flood"), (-61.8, -2.6, 4.35, "flood"), (-41.7, -2.6, 4.35, "flood")):
        with b.at(x, y, z) as p: p.wall_light(k, mat="aluminium")


def parapet(b):
    """Plain panel band in front of the gutter walk; it turns the south-east corner and becomes the stucco band of the portico's back wall."""
    P0, E = -2.6, 64.8
    w = b.walls([(-77.85, 6), (-77.85, P0), (E, P0), (E, TY0)], 5.6, [3.05, 3.05, 2.45], CR, closed=False, thick=.3, inner=CR, name="parapet", shadow=False, below=0)
    w[2].zone(2, 5.6, TAN)
    w.band(5.3, Profile().by(.04).by(0, .27).by(-.02, .03).back(), CR, sides=[w[0], w[1]]); w.band(5.42, Profile().by(.05).by(0, .15).by(-.02, .03).back(), TR, sides=[w[2]])
    w.band(2.42, Profile().by(.05).by(0, .33).by(-.05, .05), TR, sides=[w[2]])
    up(b, ring(-77.55, -2.3, 64.5, WY0), 5.25, "roof_membrane")
    up(b, [(-77.85, 6), (-77.85, P0), (E, P0), (E, TY0), (E - .3, TY0), (E - .3, P0 + .3), (-77.55, P0 + .3), (-77.55, 6)], 5.6, CR)      # its top: from the air one looked into the wall
    up(b, ring(-32.9, P0, E, -2.2), slope(P0) - .004, WH)                                # flashing at the head of the slope: along the wall one looked down behind the steel
    # underside of the band, the cream strip below it and the white flashing on the slope
    b.quad((-77.85, -2.2, 3.05), (E, -2.2, 3.05), (E, P0, 3.05), (-77.85, P0, 3.05), CR)
    b.quad((-77.85, -2.2, 1.45), (-33, -2.2, 1.45), (-33, -2.2, 3.05), (-77.85, -2.2, 3.05), CR); b.quad((-33, -2.2, 1.6), (E, -2.2, 1.6), (E, -2.2, 3.05), (-33, -2.2, 3.05), CR)      # it reaches down behind the head of the slope
    b.quad((-77.82, WY0 + .02, 2.0), (-77.82, P0, 2.0), (-77.82, P0, 3.06), (-77.82, WY0 + .02, 3.06), CR); b.quad((64.28, P0 + .01, 2.2), (E, P0 + .01, 2.2), (E, P0 + .01, 3.06), (64.28, P0 + .01, 3.06), CR)   # ends of the band in the west and beside the portico
    for x in (-70.6, -62.9, -32.2, -24.75, -4.7, 33.5, 48.8): b.pipe([(x, P0 - .05, 5.42), (x, P0 - .05, 2.4), (x, P0 - .16, 2.28)], .035, TR, n=(6, 0, 0), lod=FINE)


SLOTS = {"1": (-77.0, -71.8), "B": (-10.75, -5.3), "C": (4.2, 9.6), "5": (42.8, 48.0), "6": (57.15, 64.3)}


def slot(b, x0, x1):
    """Sunk strip of dark glass at the head of the slope: white kerb, ledge, slanted glass running up behind the parapet."""
    y0, z0 = -3.93, 1.18
    b.quad((x0, y0, z0 - .05), (x1, y0, z0 - .05), (x1, y0, 1.8), (x0, y0, 1.8), WH); b.quad((x0, y0, 1.8), (x1, y0, 1.8), (x1, -3.2, 2.0), (x0, -3.2, 2.0), WH)
    b.quad((x0, -3.2, 2.0), (x1, -3.2, 2.0), (x1, -2.58, 3.06), (x0, -2.58, 3.06), "glass_dark")
    for x, s in ((x0, 1), (x1, -1)):
        q = [(y0, z0 - .06), (y0, 1.8), (-3.3, 2.2), (-2.58, 3.05), (-2.2, 3.05), (-2.2, 2.2)]
        for d, n in ((0, s), (-.12 * s, -s)): face(b, [(x + d, y, z) for y, z in q], (n, 0, 0), WH, lod=(0, 1))
        face(b, [(x - s * .12, y0, 1.8), (x, y0, 1.8), (x, -3.3, 2.2), (x - s * .12, -3.3, 2.2)], (0, 0, 1), WH, lod=MID); face(b, [(x - s * .12, -3.3, 2.2), (x, -3.3, 2.2), (x, -2.58, 3.05), (x - s * .12, -2.58, 3.05)], (0, -.7, .7), WH, lod=MID); face(b, [(x - s * .12, y0, 1.1), (x, y0, 1.1), (x, y0, 1.8), (x - s * .12, y0, 1.8)], (0, -1, 0), WH, lod=MID)


BELL = [(-13.4, -5.5), (-13.9, -5.73), (-14.2, -5.93)]                                   # the bell-cast foot of the slope, (y, z)


def ribs(b, x0, x1, ya, yb, zf, cut=(), xl=None):
    """Standing seams of the white steel, 0.41 m apart: from the foot ya up to yb; cut: rectangles (x0, y0, x1, y1) without steel."""
    for k in range(int(np.ceil((x0 + .05) / .41)), int(np.floor((x1 - .05) / .41)) + 1):
        x = k * .41; run = [[ya, yb]]
        if xl is not None:
            lo = [v for v in np.linspace(ya, yb, 40) if xl(v) < x - .03]
            if not lo: continue
            run = [[min(lo), max(lo)]] if xl(ya) > xl(yb) else run
        for a0, c0, a1, c1 in cut:
            if a0 - .03 < x < a1 + .03: run = [r for u, v in run for r in ([u, min(v, c0)], [max(u, c1), v]) if r[1] - r[0] > .1]
        for u, v in run:
            q = [(t, zf(t)) for t in ([u, -13.4, v] if u < -13.45 < v else [u, v])]
            for (y0, z0), (y1, z1) in zip(q[:-1], q[1:]):
                h, w = .045, .016
                b.quad((x - w, y0, z0 + h), (x + w, y0, z0 + h), (x + w, y1, z1 + h), (x - w, y1, z1 + h), PW, lod=FINE); b.quad((x - w, y1, z1), (x - w, y0, z0), (x - w, y0, z0 + h), (x - w, y1, z1 + h), PW, lod=FINE); b.quad((x + w, y0, z0), (x + w, y1, z1), (x + w, y1, z1 + h), (x + w, y0, z0 + h), PW, lod=FINE)
            b.quad((x - .016, q[0][0], q[0][1]), (x + .016, q[0][0], q[0][1]), (x + .016, q[0][0], q[0][1] + .045), (x - .016, q[0][0], q[0][1] + .045), PW, lod=FINE)


def slope_part(b, x0, x1, foot, slots=(), head=-2.6, holes=(), x0f=None):
    """White ribbed steel from the parapet to the eave above the track; foot: y of its lower edge. x0f: x of the lower left corner if the edge runs askew."""
    xl = lambda y: x0 if x0f is None else x0 + (x0f - x0) * (head - y) / (head - foot); full = [q for q in BELL if q[0] > foot + .12] if foot < -13.5 else []
    ys = [head] + [q[0] for q in full] + [foot]; zf = lambda y: slope(y) if y > -13.45 else float(np.interp(-y, [13.4, 13.9, 14.2, 14.6, 14.95], [-5.5, -5.73, -5.93, -6.12, -6.21]))
    top = [(x1, slope(head)), ]; P = [(xl(ys[1]), ys[1]), (x1, ys[1])]                    # flat part with its slots, anticlockwise
    R = [(x1, head)]
    for s0, s1 in sorted(slots, reverse=True): R += [q for q in ((s1, head), (s1, -3.93), (s0, -3.93), (s0, head))]
    R += [(x0, head)]; pts = P + R; k = [pts[0]]
    for q in pts[1:]:
        if abs(q[0] - k[-1][0]) + abs(q[1] - k[-1][1]) > .02: k.append(q)
    b.poly([(x, y, slope(y)) for x, y in k], RIB, holes=[[(x, y, slope(y)) for x, y in h] for h in holes], uv=np.array([(x, y * 1.225) for x, y in k + [q for h in holes for q in h]], float))
    for ya, yc in zip(ys[1:-1], ys[2:]): b.quad((xl(yc), yc, zf(yc)), (x1, yc, zf(yc)), (x1, ya, zf(ya)), (xl(ya), ya, zf(ya)), RIB, uv=np.array([(xl(yc), yc * 1.2), (x1, yc * 1.2), (x1, ya * 1.2), (xl(ya), ya * 1.2)]))
    z = zf(foot); xa = xl(foot)                                                          # small gutter, underside
    b.sweep([(xa, foot), (x1, foot)], Profile(-.02, -.02).by(.0, -.14).curve(.12, .06, True, 3).by(0, .07).back(-.02), PW, z=z + .025, lod=MID); b.quad((xa, foot, z - .1), (x1, foot, z - .1), (x1, foot, z), (xa, foot, z), PW, lod=FAR)
    b.quad((xa, foot + 2.3, z - .1), (x1, foot + 2.3, z - .1), (x1, foot, z - .1), (xa, foot, z - .1), WH)
    for ya, yc in zip(ys[:-1], ys[1:]):                                                  # what carries follows the bell-cast foot, too, and leaves the holes open
        lv = sorted({ya, yc, *(v for h in holes for v in (h[0][1], h[2][1]) if yc < v < ya)})
        for u, v in zip(lv[:-1], lv[1:]):
            e = [q for h in sorted(holes) if h[0][1] < (u + v) / 2 < h[2][1] for q in (h[0][0], h[1][0])]
            for i in range(0, len(e) + 1, 2): lo, hi = (lambda y: e[i - 1]) if i else xl, e[i] if i < len(e) else x1; b.collide_quad((lo(u), u, zf(u)), (hi, u, zf(u)), (hi, v, zf(v)), (lo(v), v, zf(v)))
    ribs(b, min(x0, xa), x1, foot, head, zf, [(s0, -3.93, s1, 0) for s0, s1 in slots] + [(h[0][0], h[0][1], h[1][0], h[2][1]) for h in holes], xl if x0f is not None else None)
    return z


def slopes(b):
    pan = ring(-29.9, -12.1, -25.2, -8.8)
    slope_part(b, -32.9, -18.6, -14.3, holes=[pan])                                       # between bleachers and entrance, with the large glass panel
    b.collide_quad((-32.9, -14.3, -9), (-18.6, -14.3, -9), (-18.6, -14.3, slope(-14.3)), (-32.9, -14.3, slope(-14.3))); b.collide_quad((-32.9, -18.1, -9), (-32.9, -14.3, -9), (-32.9, -14.3, slope(-14.3)), (-32.9, -18.1, slope(-14.3)))   # nobody stoops under it, nor from there under the bleachers
    slope_part(b, -10.69, 41.3, -14.3, slots=[SLOTS["B"], SLOTS["C"]], x0f=-4.08)
    face(b, [(10.1, -14.3, -5.99), (20, -14.3, -5.99), (20, -14.68, -6.15), (10.1, -14.68, -6.15)], (0, 0, 1), RIB); face(b, [(10.1, -14.3, -6.005), (20, -14.3, -6.005), (20, -14.68, -6.165), (10.1, -14.68, -6.165)], (0, 0, -1), WH)
    slope_part(b, 41.3, 64.4, -13.0, slots=[SLOTS["5"], SLOTS["6"]])
    xf = -89.2; hip = lambda y: (y - 75.75) / 1.0086 if False else (.7073 * y + 3.957 - 57.54) / .7134; WS = lambda x: .7134 * x + 57.54          # hip at the south-west corner
    q = [(hip(-14.3), -14.3), (-72.2, -14.3), (-72.2, -2.6), (-71.8, -2.6), (-71.8, -3.93), (-77.0, -3.93), (-77.0, -2.6), (-77.8, -2.6), (hip(-3.5), -3.5)]
    q = [(hip(-14.3), -14.3), (-72.2, -14.3), (-72.2, -3.93), (-77.0, -3.93), (-77.0, -2.6), (-77.8, -2.6), (hip(-3.5), -3.5)]
    b.poly([(x, y, slope(y)) for x, y in q], RIB, uv=np.array([(x, y * 1.225) for x, y in q], float)); xw = hip(-14.3)
    t = [(xw, -14.3), (hip(-3.5), -3.5), (xw, -3.5)]; b.poly([(x, y, WS(x)) for x, y in t], RIB, uv=np.array([(-y, x * 1.225) for x, y in t], float))
    b.quad((xw, -14.3, slope(-14.3) - .12), (-72.2, -14.3, slope(-14.3) - .12), (-72.2, -14.3, slope(-14.3)), (xw, -14.3, slope(-14.3)), PW); b.quad((xw, -3.5, slope(-14.3) - .12), (xw, -14.3, slope(-14.3) - .12), (xw, -14.3, slope(-14.3)), (xw, -3.5, slope(-14.3)), PW)
    zz = slope(-14.3) - .12; down(b, ring(xw, -14.3, -72.2, -3.5), zz, WH)
    b.walls([(xw + 2.0, -3.6), (xw + 2.0, -12.3), (-72.2, -12.3)], zz + .05, -9.9, WH, closed=False, name="corner foot", shadow=False); b.collide_quad((xw + 2.25, -3.6, -9.9), (xw + 2.25, -12.3, -9.9), (xw + 2.25, -12.3, zz), (xw + 2.25, -3.6, zz))   # second plate: a grid point of holes.py lies 1 cm in front of the first
    face(b, [(xw, -3.5, zz), (xw, -3.5, slope(-14.3)), (hip(-3.5), -3.5, slope(-3.5)), (-77.8, -3.5, slope(-3.5)), (-77.8, -3.5, -9.5), (xw + 2, -3.5, -9.5), (xw + 2, -3.5, zz)], (0, 1, 0), WH); b.collide_box(xw + 2, -77.8, -4, -3.5, -9.5, -4)
    # the west side: white slope over the bank, slots of glass at its head, service yard south of it
    x0, x1, ya, yb = -85.7, -77.85, 12.7, 41.3; hd = -79.35
    pts = [(x0, yb), (x0, ya), (x1, ya), (x1, 16.0), (hd, 16.0), (hd, 20.5), (x1, 20.5), (x1, 31.2), (hd, 31.2), (hd, 35.7), (x1, 35.7), (x1, yb)]; b.poly([(x, y, WS(x)) for x, y in pts], RIB, uv=np.array([(-y, x * 1.225) for x, y in pts], float))
    b.collide_quad((x0, yb, WS(x0)), (x0, ya, WS(x0)), (x1, ya, WS(x1)), (x1, yb, WS(x1)))
    for y0, y1 in ((16.0, 20.5), (31.2, 35.7)):
        b.quad((hd, y1, WS(hd) - .05), (hd, y0, WS(hd) - .05), (hd, y0, WS(hd) + .5), (hd, y1, WS(hd) + .5), WH); b.quad((hd, y1, WS(hd) + .5), (hd, y0, WS(hd) + .5), (x1, y0, WS(x1) + .9), (x1, y1, WS(x1) + .9), "glass_dark")
        for y, sg in ((y0, 1), (y1, -1)): t = [(hd, y, WS(hd)), (x1, y, WS(x1)), (x1, y, WS(x1) + .92), (hd, y, WS(hd) + .52)]; b.poly(t[::sg], WH)
    b.quad((x0, yb, WS(x0) - .14), (x0, ya, WS(x0) - .14), (x0, ya, WS(x0)), (x0, yb, WS(x0)), PW); down(b, ring(x0, ya, x0 + 1.6, yb), WS(x0) - .14, WH)
    b.walls([(x0 + 1.6, yb), (x0 + 1.6, ya)], WS(x0), None, WH, closed=False, name="west foot", shadow=False)
    for y, sg in ((ya, 1), (yb, -1)): t = [(x0 + 1.6, y, -8.6), (x1 + .06, y, -8.6), (x1 + .06, y, WS(x1)), (x0, y, WS(x0)), (x0 + 1.6, y, WS(x0) - .14)]; b.poly((t[:4] + [(x0, y, WS(x0) - .14)] + t[4:])[::sg], WH); b.collide_quad(*[t[i] for i in (0, 1, 2, 3)][::sg])
    y = b.walls([(-77.8, 12.7), (-77.8, -3.5)], 2.1, -9.0, CR, closed=False, name="yard", shadow=False)[0]
    y.put(Door(2.6, 2.7, leaves=2, leaf=Leaf("p", (1,), handle="lever"), mat="paint_charcoal", frame=.08, depth=.14, kind="service"), y.u_of(-77.8, 5.65), float(b.ground(-78.6, 5.65)) + .02)                              # dark opening in the 2025 aerial photograph
    gy = float(b.ground(-81.95, 1.35))
    with b.at(-81.95, 1.35, gy, rot=90) as p: p.cooling_tower(3.1, 4.1, -1.75 - gy, cells=2, mat="hvac")   # lidar: one flat top at -1.75, x -84 to -80, y -1.8 to 4.5, over a yard at -7.7; pale blue grey with two round openings in the photograph
    b.box(-85.4, -84.0, -3.5, 12.7, -3.1, -2.55, WH); b.collide_box(-83.9, -79.9, -3, 3.5, -9, -1.8)
    for yy in (1.9, 7.3): b.box(-85.0, -84.6, yy - .2, yy + .2, -9.2, -3.1, WH, skip="TD", collide=True)
    b.foot_ok(7, "tip of the eave of the white slope, the wall stands behind it", x=-84.4, y=41.3, r=2); b.foot_ok(7, "glass wall of the entrance porch, stands on the brick floor, photo woodpec/095", x=67.25, y=45.4, r=3)
    b.note("WoodPEC west side: masses from the lidar, the two glass slots and the dark door of the yard from the 2025 aerial photograph; size and height of the cooling tower in the yard from both, its make and the wall below the white slope are guessed; piers and joints on the wall above the slope follow the south side")
    for k in SLOTS: slot(b, *SLOTS[k])
    # opening half a metre deep in the slope, upstand at its head; a black mesh is stretched over the well below it (photograph 055; part of the laser beams went through to floor 0)
    x0, x1, y0, y1 = -29.9, -25.2, -12.1, -8.8; g = lambda y: slope(y) - .55; nn = (0, -.58, .82)
    b.quad((x0, y0, g(y0)), (x1, y0, g(y0)), (x1, y1, g(y1)), (x0, y1, g(y1)), "coil")
    face(b, [(x0, y0, g(y0)), (x1, y0, g(y0)), (x1, y0, slope(y0) + .06), (x0, y0, slope(y0) + .06)], (0, 1, 0), WH); face(b, [(x0, y1, g(y1)), (x1, y1, g(y1)), (x1, y1, slope(y1) + .26), (x0, y1, slope(y1) + .26)], (0, -1, 0), WH)
    for x, s in ((x0, 1), (x1, -1)): face(b, [(x, y0, g(y0)), (x, y1, g(y1)), (x, y1, slope(y1) + .06), (x, y0, slope(y0) + .06)], (s, 0, 0), WH)
    b.slab([(y1, slope(y1) - .05), (y1, slope(y1) + .26), (y1 + .12, slope(y1) + .32), (y1 + .75, slope(y1 + .75) + .03)], x0 - .08, x1 + .08, WH)
    for x in (x0 - .08, x1): b.slab([(y0 - .08, slope(y0 - .08) - .05), (y0 - .08, slope(y0 - .08) + .06), (y1, slope(y1) + .06), (y1, slope(y1) - .05)], x, x + .08, WH, lod=MID)
    b.box(x0 - .08, x1 + .08, y0 - .08, y0, slope(y0) - .2, slope(y0) + .06, WH, lod=MID)


XI = lambda y: -8.80 + .565 * (-7.1 - y)                 # inner face of the skew east wall of the track entrance
XS = lambda y: -10.95 + .565 * (-7.1 - y)                # west face of the stair wall, parallel to it


def bleachers(b):
    """Concrete tiers in the slope (lidar: 23 of 0.43 m), twelve rows of aluminium benches, white flanks with rails, low wall and landing at the foot."""
    x0, x1, n, dz, dy = -71.7, -34.35, 23, .43, .61; z = lambda k: 1.17 - dz * k; y = lambda k: -4.0 - dy * k
    q = [(-2.2, 1.55), (-4.0, 1.5)] + [v for k in range(n) for v in ((y(k), z(k)), (y(k + 1), z(k)))] + [(y(n), -8.42), (-19.62, -8.42)]
    g = np.array([[(x, a, c) for a, c in q[::-1]] for x in (x0, x1)]); b.grid(g, CO, sharp_v=range(1, len(q) - 1), lod=(0, 1))
    b.quad((x0, y(n), -8.42), (x1, y(n), -8.42), (x1, -4, 1.4), (x0, -4, 1.4), CO, tint=0, lod=FAR); b.quad((x0, -19.62, -8.42), (x1, -19.62, -8.42), (x1, y(n), -8.42), (x0, y(n), -8.42), CO, lod=FAR); b.quad((x0, -4, 1.4), (x1, -4, 1.4), (x1, -2.2, 1.55), (x0, -2.2, 1.55), CO, lod=FAR); b.quad((-62.0, y(n) + .1, -8.3), (-42.5, y(n) + .1, -8.3), (-42.5, -4.2, 1.42), (-62.0, -4.2, 1.42), "roof_membrane_grey", tint=0, lod=FAR)   # far: the shade under the benches, each row one leaning board
    for x, s in ((x0, -1), (x1, 1)): face(b, [(x, a, c) for a, c in q[1:-1]] + [(x, y(n), slope(y(n)) - .1), (x, -4.0, slope(-4.0) - .1)], (s, 0, 0), CO, lod=(0, 1))   # ends of the tiers: their edges stand 15 to 19 cm above the flanks
    b.collide_quad((x0, y(n), -8.42), (x1, y(n), -8.42), (x1, -4, 1.45), (x0, -4, 1.45)); b.collide_quad((x0, -19.62, -8.42), (x1, -19.62, -8.42), (x1, y(n), -8.42), (x0, y(n), -8.42)); b.collide_quad((x0, -4, 1.45), (x1, -4, 1.45), (x1, -2.2, 1.55), (x0, -2.2, 1.55))
    for x, s in ((-72.2, 0), (-34.35, 1)):                                                # white flanks, top parallel to the tiers
        w = 1.45 if s else .5; top = [(-2.2, slope(-2.2) + .32), (-18.6, slope(-18.6) + .32), (-19.6, -8.55), (-19.6, -10.2), (-2.2, -9.2)]
        b.slab(top, x, x + w, WH); h0, h1 = slope(-18.6) + .32, slope(-2.2) + .32; b.collide_quad((x, -18.6, h0), (x + w, -18.6, h0), (x + w, -2.2, h1), (x, -2.2, h1)); b.collide_quad((x, -19.6, -8.55), (x + w, -19.6, -8.55), (x + w, -18.6, h0), (x, -18.6, h0)); b.collide_quad((x, -19.6, -10.2), (x + w, -19.6, -10.2), (x + w, -19.6, -8.55), (x, -19.6, -8.55))
        for xx in (x, x + w): b.collide_quad((xx, -18.6, -10.2), (xx, -2.2, -10.2), (xx, -2.2, h1), (xx, -18.6, h0)); b.collide_quad((xx, -19.6, -10.2), (xx, -18.6, -10.2), (xx, -18.6, h0), (xx, -19.6, -8.55))
        xr = x + (.75 if s else .25); b.handrail([(xr, -2.35, slope(-2.35) + .32), (xr, -18.5, slope(-18.5) + .32)], h=1.0, r=.021, mat=PW, kind="bars", rails=5, post=2.45, collide=True)
    b.quad((x0, y(n), -8.95), (x0, -19.62, -8.95), (x0, -19.62, -8.422), (x0, y(n), -8.422), CO); b.quad((x1, -19.62, -8.95), (x1, y(n), -8.95), (x1, y(n), -8.422), (x1, -19.62, -8.422), CO)
    b.garden_wall([(x0, -20.0), (-35.9, -20.0)], -7.95, WH, thick=.75, base=-9.8, coping=.06, coping_mat=WH, over=.0)
    with b.at(-34.95, -19.55, -8.42) as p: p.steps(1.6, 5, .19, .3, CO); p.handrail([(-.75, -.05, 0), (-.75, -1.5, -.95)], mat=PW, r=.021, end=.2); p.handrail([(.75, -.05, 0), (.75, -1.5, -.95)], mat=PW, r=.021, end=.2)
    ends = np.linspace(-62.0, -42.5, 11)
    for r in range(12):
        k = 2 * r; zz = z(k); yy = y(k + 1) + .13; AL = "metal_panel_light"                 # one row: seat, back, foot board, supports; hoops of white pipe behind it
        b.box(-62.0, -42.5, yy - .14, yy + .13, zz + .40, zz + .445, AL, lod=(0, 1), bevel=0); b.box(-62.0, -42.5, yy + .20, yy + .23, zz + .57, zz + .84, AL, lod=(0, 1), bevel=0)
        b.quad((-62.0, yy - .14, zz + .36), (-42.5, yy - .14, zz + .36), (-42.5, yy + .23, zz + .84), (-62.0, yy + .23, zz + .84), AL, lod=FAR)
        if r < 11: b.box(-62.0, -42.5, yy - .42, yy - .17, zz - dz + .10, zz - dz + .14, AL, skip="B", lod=FINE, bevel=0)
        for x in ends: b.box(x - .025, x + .025, yy + .15, yy + .19, zz, zz + .84, PW, skip="TD", lod=FINE, bevel=0); b.box(x - .02, x + .02, yy - .12, yy + .15, zz + .33, zz + .40, PW, skip="TB", lod=FINE, bevel=0); b.box(x - .025, x + .025, yy - .1, yy - .06, zz, zz + .33, PW, skip="TD", lod=FINE, bevel=0)
        for xa, xc in zip(ends[:-1], ends[1:]): b.pipe([(xa + .07, yy + .21, zz + .84), (xa + .07, yy + .21, zz + 1.02), (xa + .14, yy + .21, zz + 1.08), (xc - .14, yy + .21, zz + 1.08), (xc - .07, yy + .21, zz + 1.02), (xc - .07, yy + .21, zz + .84)], .019, PW, n=(5, 0, 0), lod=FINE)
        for x in (-62.4, -42.1): b.pipe([(x, yy + .3, zz), (x, yy + .3, zz + .98), (x, yy - .25, zz + .98), (x, yy - .55, zz + .75 if r < 11 else zz + .98), (x, yy - .55, zz - dz if r < 11 else zz)], .022, PW, n=(6, 0, 0), lod=FINE)
    for k in range(0, 23):
        for x in (-70.9, -40.6): b.box(x - .45, x + .45, y(k) - .31, y(k), z(k), z(k) + .215, CO, skip="BD", lod=FINE, bevel=0)
    b.handrail([(x0 + .1, -19.7, -8.42), (-36.0, -19.7, -8.42)], h=1.02, r=.02, mat=PW, post=1.9, rails=2, collide=True)


def entrance(b):
    """The track entrance, a notch in the slope: ribbed roof over a balcony, glass doors below it, an open stair along the skew east wall, eight steps and a ramp."""
    F = lambda y: -7.62 + (y + 4.4) * .0257                                               # the floor falls a little to the south
    # floor, ramp beside it, steps
    q = [(-16.75, -18.95), (-14.3, -18.95), (-14.3, -16.3), (XI(-16.3), -16.3), (XI(-4.4), -4.4), (-18.0, -4.4), (-18.0, -9.0), (-16.75, -9.0)]
    b.poly([(x, y, F(y)) for x, y in q], CO)
    for r in (((-16.75, -18.9), (-14.3, -18.9), (-14.3, -9), (-16.75, -9)), ((-14.3, -16.3), (XI(-16.3), -16.3), (XI(-9), -9), (-14.3, -9)), ((-18, -9), (XI(-9), -9), (XI(-4.4), -4.4), (-18, -4.4))): b.collide_quad(*[(x, y, F(y)) for x, y in r])
    zr = lambda x: float(np.interp(x, [-27.6, -18.0], [-9.48, -8.6]))
    b.quad((-27.6, -20.0, zr(-27.6)), (-18.0, -20.0, -8.6), (-18.0, -18.35, -8.6), (-27.6, -18.35, zr(-27.6)), CO); up(b, ring(-18.0, -20.0, -16.75, -17.2), -8.6, CO); b.quad((-18.0, -17.2, -8.6), (-16.75, -17.2, -8.6), (-16.75, -9.0, F(-9)), (-18.0, -9.0, F(-9)), CO)
    b.collide_quad((-27.6, -20.0, zr(-27.6)), (-18.0, -20.0, -8.6), (-18.0, -18.35, -8.6), (-27.6, -18.35, zr(-27.6))); b.collide_quad((-18.0, -20.0, -8.6), (-16.75, -20, -8.6), (-16.75, -17.2, -8.6), (-18.0, -17.2, -8.6)); b.collide_quad((-18.0, -17.2, -8.6), (-16.75, -17.2, -8.6), (-16.75, -9.0, F(-9)), (-18.0, -9.0, F(-9)))
    b.slab([(-17.2, -9.9), (-17.2, F(-17.2) - .003), (-9.0, F(-9) - .003), (-9, -9.9)], -16.77, -16.75, WH, skip="R"); b.quad((-18.0, -18.35, -9.9), (-27.6, -18.35, -10.1), (-27.6, -18.35, zr(-27.6) - .003), (-18.0, -18.35, -8.603), CO)
    b.extrude([(-27.6, -20.2), (-16.6, -20.2), (-16.6, -20.0), (-27.6, -20.0)], -9.9, -9.2, WH, collide=False); b.slab([(-20.2, -9.9), (-20.2, -8.5), (-20.0, -8.5), (-20.0, -9.9)], -18.6, -16.6, WH, lod=(0,)) if False else None
    b.poly([(-27.6, -20.2, zr(-27.6) - .3), (-16.6, -20.2, -9.9), (-16.6, -20.2, -8.42), (-18.0, -20.2, -8.42), (-27.6, -20.2, zr(-27.6) + .16)], WH); b.poly([(-16.6, -20.0, -9.9), (-27.6, -20.0, zr(-27.6) - .3), (-27.6, -20.0, zr(-27.6) + .16), (-18.0, -20.0, -8.42), (-16.6, -20.0, -8.42)], WH)
    b.quad((-27.6, -20.2, zr(-27.6) + .16), (-18.0, -20.2, -8.42), (-18.0, -20.0, -8.42), (-27.6, -20.0, zr(-27.6) + .16), WH); up(b, ring(-18.0, -20.2, -16.6, -20.0), -8.42, WH); b.collide_box(-27.6, -16.6, -20.2, -20.0, -9.9, -8.3); b.collide_box(-16.75, -16.6, -20.0, -18.95, -9.9, -8.3)
    b.quad((-16.6, -20.2, -9.9), (-16.6, -18.95, -9.9), (-16.6, -18.95, -8.42), (-16.6, -20.2, -8.42), WH); up(b, ring(-16.75, -20.0, -16.6, -18.95), -8.42, WH); b.quad((-16.75, -18.95, -8.61), (-16.75, -20.0, -8.61), (-16.75, -20.0, -8.42), (-16.75, -18.95, -8.42), WH)   # the low wall turns the corner
    b.quad((-18.0, -17.75, -9.9), (-18.0, -18.35, -9.9), (-18.0, -18.35, -8.603), (-18.0, -17.75, -8.603), CO); b.quad((-32.9, -16.4, -9.0), (-32.9, -17.7, -9.0), (-32.9, -17.7, -7.783), (-32.9, -16.4, -7.783), WH)
    b.box(-16.75, -14.3, -18.95, -16.3, -9.9, F(-18.9) - .002, WH, skip="TBDR"); b.quad((-14.3, -18.95, -9.9), (-14.3, -16.3, -9.9), (-14.3, -16.3, F(-16.3) - .002), (-14.3, -18.95, F(-18.95) - .002), WH); b.quad((-16.75, -18.95, -9.9), (-16.75, -18.95, F(-18.9)), (-16.75, -17.2, F(-17.2)), (-16.75, -17.2, -9.9), WH)
    for path in ([(-16.68, -18.85, F(-18.85)), (-14.38, -18.85, F(-18.85)), (-14.38, -16.6, F(-16.6))], [(-16.68, -18.85, F(-18.85)), (-16.68, -9.6, F(-9.6))]): b.handrail(path, h=.95, r=.02, mat=PW, kind="pickets", spacing=.13, post=2.0, collide=True)
    b.handrail([(-27.4, -20.1, zr(-27.4) + .16), (-18.0, -20.1, -8.42), (-16.68, -20.1, -8.42), (-16.68, -19.05, -8.42)], h=.8, r=.022, mat=PW, post=1.7, rails=2)
    xe = XI(-17); c = (-14.3 + xe) / 2
    with b.at(c, -16.3, F(-16.3)) as p:
        p.steps(xe + 14.3 + .5, 8, .183, .33, CO)
        for x in (-(xe + 14.3) / 2 + .15, .2): p.handrail([(x, -.1, 0), (x, -2.6, -1.44)], h=.92, r=.024, mat=PW, rails=2, end=.35, post=1.35)
    # terrace behind the low wall in front of the western slope
    up(b, ring(-32.9, -17.7, -18.6, -12.3), -7.78, WH); b.quad((-32.9, -17.7, -9.9), (-18.0, -17.7, -9.9), (-18.0, -17.7, -7.78), (-32.9, -17.7, -7.78), WH); b.quad((-32.9, -12.3, -7.8), (-18.6, -12.3, -7.8), (-18.6, -12.3, -5.5), (-32.9, -12.3, -5.5), WH)
    b.collide_quad((-32.9, -17.7, -9.9), (-18.0, -17.7, -9.9), (-18.0, -17.7, -7.0), (-32.9, -17.7, -7.0))
    # west wall with two doors, its sloping coping
    T = lambda y: slope(y) + .66
    w = b.walls([(-18.0, -17.75), (-18.0, -4.35)], [T(-17.75)], -9.9, WH, closed=False, name="notch west", shadow=False)[0]; w.gable((0, T(-17.75)), (w.L, T(-4.35)))
    D = dict(leaves=2, leaf=Leaf("p", (1,), handle="lever"), mat="metal_panel_light", frame=.13, depth=.16, use="stair", surround=(P.flat(.07, .032), "bronze_dark"))      # a board thinner than 3 cm falls into the plane of the wall at LOD1 and flickers
    w.put(Door(1.65, 2.55, **D), w.u_of(-18, -8.0), F(-8)); w.put(Door(1.85, 2.55, **D), w.u_of(-18, -5.65), F(-5.7))
    b.slab([(-4.0, T(-4.0) - .3), (-4.0, T(-4.0) + .015), (-17.8, T(-17.8) + .015), (-17.8, T(-17.8) - .5)], -18.65, -17.97, WH)
    b.quad((-18.65, -17.75, -9.9), (-18.0, -17.75, -9.9), (-18.0, -17.75, T(-17.75)), (-18.65, -17.75, T(-17.75)), WH); face(b, [(-18.62, -17.75, -9.9), (-18.62, -12.3, -9.9), (-18.62, -12.3, T(-12.3)), (-18.62, -17.75, T(-17.75))], (-1, 0, 0), WH); face(b, [(-18.62, -12.3, slope(-12.3) - .15), (-18.62, -4.0, slope(-4.0) - .15), (-18.62, -4.0, T(-4.0) - .02), (-18.62, -12.3, T(-12.3) - .02)], (-1, 0, 0), WH)
    with w.on(w.u_of(-18, -10.15), -4.25) as p: p.wall_light("flood", mat="aluminium")
    with w.on(0, 0) as p: p.pipe([(w.u_of(-18, -10.0), -.03, -4.12), (w.u_of(-18, -7.3), -.03, -4.12)], .012, "aluminium", n=(5, 0, 0), lod=FINE); p.downpipe(-3.2, .0, x=w.u_of(-18, -7.12), mat=PW, r=.045, head=False)
    # skew east wall: coping, plinth block at its foot
    L = lambda y, dx=0: (XI(y) + dx, y); W = lambda y: slope(y) + .72
    for dx, s in ((0, 1), (.62, -1)):
        o = [(*L(-2.62, dx), -9.9), (*L(-18.0, dx), -9.9), (*L(-18.0, dx), W(-18.0)), (*L(-2.62, dx), W(-2.62))]; face(b, o, (-s, 0, 0), WH)
        b.collide_quad(*(o[::-1] if s > 0 else o))
    b.quad((*L(-18.0), W(-18.0)), (*L(-18.0, .62), W(-18.0)), (*L(-2.62, .62), W(-2.62)), (*L(-2.62), W(-2.62)), WH); b.quad((*L(-18.0), -9.9), (*L(-18.0, .62), -9.9), (*L(-18.0, .62), W(-18.0)), (*L(-18.0), W(-18.0)), WH)
    x = XI(-18.3); b.box(x - .1, x + .95, -18.75, -17.75, -9.9, -8.15, WH, collide=True); b.box(x - .14, x + .99, -18.79, -17.71, -8.15, -8.05, WH, lod=MID)
    # roof over the balcony, slot A above it, beam with two holes
    sec = [(-2.7, 2.3), (-3.4, 2.0), (-4.3, 1.68), (-5.0, 1.2), (-6.0, .55), (-7.1, .07)]
    for (ya, za), (yc, zc) in zip(sec[1:-1], sec[2:]): b.quad((-18.05, yc, zc), (*L(yc), zc), (*L(ya), za), (-18.05, ya, za), RIB, uv=np.array([(-18, yc * 1.2), (XI(yc), yc * 1.2), (XI(ya), ya * 1.2), (-18, ya * 1.2)]))
    b.quad((-18.05, -3.4, 2.0), (*L(-3.4), 2.0), (*L(-2.6), 3.05), (-18.05, -2.6, 3.05), "glass_dark"); b.poly([(-18.05, y, z) for y, z in sec[1:]] + [(-18.05, -7.1, -1.2), (-18.05, -3.4, 1.2)], WH); face(b, [(-18.07, y, z) for y, z in [(-2.6, 3.05)] + sec[1:]] + [(-18.07, -7.1, -1.2), (-18.07, -2.6, -.3)], (-1, 0, 0), WH)
    face(b, [(*L(y), z) for y, z in [(-2.62, 3.04)] + sec[1:]] + [(*L(-7.1), W(-7.1) - .03), (*L(-2.62), W(-2.62) - .03)], (.88, .48, 0), WH, lod=(0, 1))      # its end over the skew wall, which is lower
    b.box(-18.0, XI(-7.0), -7.1, -6.85, -1.12, .0, WH, skip="LR"); b.sweep([(-18.0, -7.1), (XI(-7.1), -7.1)], Profile(0, 0).by(.10).by(0, .1).back(), PW, z=-.04, lod=MID)
    for x in (-17.3, -9.7): 
        with b.at(x, -7.1, -.42) as p: p.disc(0, -.002, 0, .055, .004, "sign_dark", n=10)
    down(b, [(-18.0, -7.1), (XI(-7.1), -7.1), (XI(-2.6), -2.6), (-18.0, -2.6)], -1.1, WH)
    # upper level: dark glazing, balcony with slit parapet, gate at the head of the stair
    up(b, [(-18.0, -7.05), (XI(-7.05), -7.05), (XI(-2.6), -2.6), (-18.0, -2.6)], -3.22, CO); down(b, [(-18.0, -7.05), (XS(-7.05), -7.05), (XS(-4.0), -4.0), (-18.0, -4.0)], -4.1, WH)
    g = b.walls([(-18.0, -2.75), (XI(-2.75), -2.75)], -1.1, -3.22, WH, closed=False, name="balcony back", shadow=False, collide=False, below=0)[0]
    g.put(Curtain(5.6, 2.1, 5, [.75], mat="bronze_dark", glass="glass_dark", cap=(.05, .04), doors={1: Leaf("g", (1,), handle="bar"), 2: Leaf("g", (1,), handle="bar")}), g.L - 2.95, -3.2)
    for x0, x1 in ((-18.0, -14.66), (-14.5, XS(-7.05))): b.box(x0, x1, -7.1, -6.92, -3.16, -2.3, WH, skip="")
    b.box(-18.0, XS(-7.05), -7.1, -6.92, -4.1, -3.33, WH); b.box(-18.0, -16.3, -7.1, -6.92, -3.33, -3.16, WH, skip="TD", lod=MID); b.box(-13.1, XS(-7.05), -7.1, -6.92, -3.33, -3.16, WH, skip="TD", lod=MID); b.quad((-16.3, -6.95, -3.33), (-13.1, -6.95, -3.33), (-13.1, -6.95, -3.16), (-16.3, -6.95, -3.16), "shadow_void")
    b.handrail([(XS(-6.9) + .5, -6.9, -3.22), (XI(-6.9) - .05, -6.9, -3.22)], h=.95, r=.018, mat="aluminium", kind="bars", rails=4, post=1.0)
    # open stair along the skew wall, solid wall on its west side
    n = 27; ax = np.array([(XS(-7.1) + .5 + XI(-7.1)) / 2, -7.1]); ang = np.degrees(np.arctan2(SK[0], -SK[1])); wd = (XI(-7.1) - XS(-7.1) - .5) * -SK[1]
    with b.at(ax[0], ax[1], -3.22, rot=ang) as p: p.steps(wd + .1, n, (7.89 - 3.22) / n, .345, "concrete_cast", below=.2)
    tp = lambda t: np.array([XS(-7.0), -7.0]) + SK * t; zt = lambda t: -2.3 - .455 * t; e = 9.3; o = np.array([-SK[1], SK[0]]) * .44
    A, B = tp(0), tp(e); q = [(*A, -9.9), (*B, -9.9), (*B, zt(e)), (*A, zt(0))]; face(b, q, (-o[0], -o[1], 0), WH); r = [(*(A + o), -9.9), (*(B + o), -9.9), (*(B + o), zt(e)), (*(A + o), zt(0))]; face(b, r, (o[0], o[1], 0), WH)
    face(b, [(*A, -9.9), (*(A + o), -9.9), (*(A + o), zt(0)), (*A, zt(0))], (-SK[0], -SK[1], 0), WH, lod=(0, 1)); face(b, [(*B, zt(e)), (*(B + o), zt(e)), (*(A + o), zt(0)), (*A, zt(0))], (0, 0, 1), WH); face(b, [(*B, -9.9), (*(B + o), -9.9), (*(B + o), zt(e)), (*B, zt(e))], (SK[0], SK[1], 0), WH); b.collide_quad(*q[::-1]); b.collide_quad(*r)
    # lower level under the balcony: strip window, white band, dark glass doors, white wall to the stair
    w = b.walls([(-18.0, -4.35), (XI(-4.35), -4.35)], -4.1, -8.2, WH, closed=False, name="track entrance", shadow=False, below=0)[0]; F0 = F(-4.35)
    w.put(Curtain(4.85, 2.12, 5, 1, mat="bronze_dark", glass="glass_dark", cap=(.06, .05), use="lobby", doors={k: Leaf("g", (1,), handle="long", hmat="aluminium") for k in (1, 2, 3)}), w.u_of(-15.15, 0), F0)
    w.put(Window(4.85, .32, Fixed(5, 1), mat="bronze_dark", glass="glass_dark", frame=.03, depth=.08), w.u_of(-15.15, 0), -4.46)
    b.mark("door", -15.15, -4.4, F0, use="lobby") if False else None
    with b.at(-12.0, -4.38, -6.2) as p: p.camera("dome")
    with b.at(-15.0, -5.6, -4.1) as p: p.mark("light", 0, 0, -.1, light="spot")


def foot_east(b):
    """Below the eave east of the entrance: white wall 2 m behind the edge, dark glazed openings, loading dock with its door."""
    z0 = -9.9; w = b.walls([(XI(-12.3) + .5, -12.3), (10.4, -12.3), (10.4, -9.2), (21.4, -9.2), (21.4, -12.3), (41.5, -12.3)], -5.6, z0, WH, closed=False, name="foot", shadow=False)
    G = lambda x: float(np.interp(x, *YARD_IN))
    w[0].put(Door(1.9, 2.3, leaves=2, leaf=Leaf("p", (1,), handle="lever"), mat="paint_white", frame=.08, depth=.12), w[0].u_of(6.9, 0), G(6.9))
    w[2].put(Curtain(10.4, 2.7, 6, [.78], mat="bronze_dark", glass="glass_curtain", use="hall", doors={2: Leaf("g", (1,), handle="bar"), 3: Leaf("g", (1,), handle="bar")}), w[2].L / 2, G(20.9))
    for x in (24.6, 29.4): w[4].put(Window(3.0, 1.7, Fixed(3, 1), mat="bronze_dark", glass="glass_dark", frame=.05, depth=.12, use="hall"), w[4].u_of(x, 0), -8.35)
    w[4].put(Door(1.0, 2.15, leaves=1, leaf=Leaf("p", (1,), handle="lever"), mat="paint_white", frame=.07, depth=.1), w[4].u_of(36.4, 0), G(36.4))
    b.box(9.9, 10.4, -14.9, -12.3, z0, -6.15, WH, skip="BD", collide=True); b.box(21.4, 21.9, -14.9, -12.3, z0, -6.15, WH, skip="BD", collide=True); b.quad((10.41, -14.0, -9.9), (10.41, -17.7, -9.9), (10.41, -17.7, -9.3), (10.41, -14.0, -8.67), CO); b.quad((21.39, -17.7, -9.9), (21.39, -14.0, -9.9), (21.39, -14.0, -8.63), (21.39, -17.7, -9.27), CO)
    # concrete apron from the walls to the walk along the track, level in front of the doors
    lev = lambda x, y: float(np.interp(y, [-17.7, -14.0], [np.interp(x, *YARD_OUT), G(x)]))
    for x0, x1, y1, n, e in ((10.41, 21.39, -9.2, 5, ""), (21.41, 41.5, -12.3, 6, "E"), (2.0, 10.39, -12.3, 4, "W")):
        paved(b, x0, x1, -14.0, y1, CO, lev, n, 2, skirt=e); paved(b, x0, x1, -17.7, -14.0, CO, lev, n, 2, skirt="S" + e)
    b.note("WoodPEC: wall under the white slope east of the track entrance (x 4..40 local): size and number of the dark openings read through trees and a fence, doors guessed")
    for x in (-1.2, 7.9, 19.4, 28.0, 38.4): y = -14.3; z = -6.05; b.pipe([(x, y - .05, z - .05), (x, y - .05, z - .18), (x + .3, y + .9, z - .42), (x + .3, -12.36, z - .5), (x + .3, -12.36, (-9.1 if x > 2 else -9.35) + .1)], .045, PW, n=(7, 0, 0), lod=FINE)
    # dock: ledge at -7.8 with the garage door behind it
    d = b.walls([(41.5, -11.6), (57.6, -11.6), (64.4, -11.6)], -4.6, z0, WH, closed=False, name="dock", shadow=False)
    b.quad((41.5, -12.3, z0), (41.5, -11.58, z0), (41.5, -11.58, -4.55), (41.5, -12.3, -4.55), WH); face(b, [(41.3, y, z) for y, z in [(-14.3, -6.08), (-12.0, -6.08), (-12.0, -5.335), (-13.0, -5.335), (-13.0, -5.24)] + BELL + [(-14.3, -5.98)]], (1, 0, 0), WH)   # the wall steps back 0.7 m, the eave 1.3 m
    d[0].put(Door(2.35, 2.35, leaves=1, leaf=Leaf("p" * 5, (.2,) * 5, handle=None, hardware=False), mat="paint_white", frame=.1, depth=.12, kind="service"), d[0].u_of(47.75, 0), -7.8)
    b.box(41.5, 57.6, -16.0, -11.6, z0, -7.8, "concrete_smooth", skip="BD", collide=True); b.collide_quad((41.5, -16, -7.8), (57.6, -16, -7.8), (57.6, -11.6, -7.8), (41.5, -11.6, -7.8))
    for x in (47.0, 48.5): b.box(x - .13, x + .13, -16.12, -16.0, -8.25, -7.85, "sign_dark", bevel=0, lod=MID)
    with d[0].on(d[0].u_of(50.6, 0), -5.55) as p: p.wall_light("pack")
    with b.at(43.2, -16.0, -7.8) as p: p.ladder(0.0) if False else None
    with b.at(41.49, -13.9, -7.8, rot=-90) as p: p.steps(1.5, 8, .18, .29, CO); p.handrail([(-.7, -.05, 0), (-.7, -2.2, -1.4)], mat=PW, end=.25)
    b.handrail([(42.0, -15.9, -7.8), (46.2, -15.9, -7.8)], h=1.0, mat=PW, rails=2, collide=True); b.handrail([(49.4, -15.9, -7.8), (57.5, -15.9, -7.8), (57.5, -11.8, -7.8)], h=1.0, mat=PW, rails=2, collide=True)
    b.pipe([(64.0, -13.05, -5.05), (64.0, -13.05, -5.25), (64.25, -12.0, -5.4), (64.25, -11.66, -5.5), (64.25, -11.66, b.ground(64.2, -12) + .1)], .045, PW, n=(7, 0, 0), lod=FINE)


def turned(*q):
    """Profile through the points (radius, height)."""
    r = Profile(*q[0])
    for a in q[1:]: r = r.to(*a)
    return r


def joint(p, x0, z0, x1, z1, w=.014, y=-.004):
    """Sealed joint in the stucco on the wall plane, upright or level."""
    if x0 == x1: q = [(x0 - w / 2, y, z0), (x0 + w / 2, y, z0), (x0 + w / 2, y, z1), (x0 - w / 2, y, z1)]
    else: q = [(x0, y, z0 - w / 2), (x1, y, z0 - w / 2), (x1, y, z0 + w / 2), (x0, y, z0 + w / 2)]
    p.quad(*q, "concrete_cast", tint=40, lod=FINE)


PCY = [-.93 + 6.162 * i for i in range(7)]                                                # columns of the portico
PIY = [0.0, 6.4, 12.7, 19.05, 25.4, 31.75, 38.1]                                          # piers between its upper windows


def portico(b):
    """Seven plain columns under the deep eave of the east side; behind them windows, a stucco band and a granite wall with stone buttresses, a stair to the upper door and the entrance to the lower floor."""
    lev = lambda x, y: float(np.interp(y, PORTICO[0] + [40.57], PORTICO[1] + [PORCH(x)]))
    # the walk and the planting along its south-east corner: the ground is cut away under the whole portico and a little beyond it
    edge = lambda x, y: float(np.interp(y, [-3.1, -1.9, 0, 2, 4, 6, 8.2, 10, 14, 18, 22, 26, 30, 34, 38, 40.5], [-2.20, -2.17, -2.12, -2.04, -1.96, -1.91, -1.855, -1.825, -1.775, -1.73, -1.69, -1.712, -1.785, -1.86, -1.955, -2.0])); out_ = lambda x, y: (-1.9 - y) / 1.2 * float(np.interp(x, [65, 69, 71, 73], [-2.0, -2.04, -2.16, -2.20])) + (y + 3.1) / 1.2 * -2.17
    paved(b, 73.25, 74.6, -3.1, 40.55, CO, edge, 2, 22, skirt="ES"); paved(b, 71.6, 73.25, -3.1, -1.9, CO, out_, 2, 2); paved(b, 65.0, 71.6, -3.1, -1.9, "mulch_pine", out_, 4, 2, skirt="W", depth=2.3)
    fl = paved(b, 64.8, 73.25, -1.9, 40.57, CO, lev, 4, 15, skirt="E"); paved(b, 70.12, 73.08, 40.57, 41.15, CO, lambda x, y: PORCH(x), 2, 2)   # the piece in the passage to the porch
    q = [(65.0, -1.9), (73.25, -1.9)]; b.poly([(65, -1.9, -4.6), (73.25, -1.9, -4.6), (73.25, -1.9, fl(73.25, -1.9)), (65, -1.9, fl(65, -1.9))], "concrete_cast"); b.collide_quad((65, -1.9, -4.6), (73.25, -1.9, -4.6), (73.25, -1.9, -2.3), (65, -1.9, -2.3))
    # columns: smooth drums with open joints on a dark recessed foot
    for y in PCY:
        z0 = fl(71.8, y); J = [z0 + .11, -.65, 1.05, 2.75, 4.5, 6.25, 7.76]
        with b.at(71.8, y, 0) as c:
            c.revolve(turned((.34, z0 - .3), (.34, z0 + .12)), "concrete_cast", n=(16, 8, 0), tint=60, caps=False, lod=MID); c.revolve(turned((.405, J[0]), (.405, J[-1])), TR, n=(0, 10, 6), caps=True, lod=COARSE)
            for g, h in zip(J[:-1], J[1:]): c.revolve(turned((.405, g + .011), (.405, h - .011)), TR, n=(24, 0, 0), caps=False, lod=FINE)
            for h in J[1:-1]: c.revolve(turned((.405, h - .011), (.39, h - .011), (.39, h + .011), (.405, h + .011)), "concrete_cast", n=(16, 0, 0), caps=False, lod=FINE, tint=20)
        b.collide_box(71.45, 72.15, y - .35, y + .35, -3, 2)
    # beam over the columns, ribbed fascia, ceiling of ribbed boards with a flat strip on every column line
    b.box(71.35, 72.25, -.55, 40.75, 7.74, 9.32, TR, skip="TFB", bevel=0); b.box(WX1, 72.25, -1.4, -.55, 7.74, 9.32, TR, skip="TF", bevel=0)
    b.sweep([(WX1, -1.4), (72.25, -1.4), (72.25, TY0)], CLAP, TR, z=7.74, tol=(0, .03, .3), min_out=(0, 0, 0))
    down(b, ring(WX1, -.55, 71.35, 40.78), 8.95, "siding_white", tint=88); down(b, ring(WX1, -1.72, 72.32, -1.38), 9.33, "siding_white", tint=112)
    for y in PCY[1:]: b.box(WX1, 71.35, y - .42, y + .42, 8.84, 8.95, TR, skip="TLR", bevel=0, lod=MID)
    for y in (2.2, 8.3, 14.5, 20.6, 26.8, 33.0): b.mark("light", 68.2, y, 8.8, light="spot")
    # upper window wall with double piers
    w = b.walls([(WX1, WY0), (WX1, TY0)], 9.0, 5.2, TAN, closed=False, name="portico windows", shadow=False, collide=False, below=0)[0]
    win = Window(5.74, 1.86, Fixed(7, 3), mat=TR, frame=.07, muntin=.036, depth=.13, use="hall")
    for y0, y1 in zip(PIY[:-1], PIY[1:]): w.put(win, w.u_of(WX1, (y0 + y1) / 2), 5.99)
    w.put(Window(1.95, 1.86, Fixed(2, 3), mat=TR, frame=.07, muntin=.036, depth=.13, use="hall"), w.u_of(WX1, 39.4), 5.99)
    for y in PIY:
        for d in (-.17, .17): b.box(WX1, WX1 + .27, y + d - .13, y + d + .13, 5.5, 8.95, TAN, skip="TDL", lod=MID, bevel=0)
        b.box(WX1, WX1 + .2, y - .05, y + .05, 5.5, 8.95, TAN, skip="TDL", lod=FINE, tint=100, bevel=0)
    # granite wall below the stucco band
    g = b.walls([(64.8, -2.6), (64.8, TY0)], 2.444, [-4.4], ST, closed=False, name="portico stone", shadow=False)[0]
    D = Door(2.75, 2.16, leaves=2, leaf=Leaf("g", (1,), handle="bar"), side=.42, mat="bronze_dark", frame=.07, depth=.18, use="hall"); g.put(D, g.u_of(64.8, 3.02), .12)
    with b.at(64.8, 0, 0, rot=90) as e:                                                   # x' = north, -y' = east
        for y in (2.7, 8.9, 15.1, 21.3, 27.5, 33.7, 39.2): e.slab([(0, 3.66), (-.1, 3.66), (-.36, 4.2), (0, 4.2)], y - .15, y + .15, PW, lod=MID); e.mark("light", y, -.5, 4.25, light="wall")
        for y in (5.7, 11.9, 18.1, 24.3, 30.5, 36.7): joint(e, y, 2.76, y, 5.4)
        for y in (7.86, 11.5, 15.15, 18.85, 29.3, 32.95, 36.6):                             # stone buttresses
            z0 = fl(66, y) - .6; e.slab([(0, 2.36), (0, z0), (-2.42, z0), (-2.32, fl(67, y) - .02)], y - .25, y + .25, ST, lod=(0, 1)); e.collide_box(y - .25, y + .25, -2.1, 0, -4, .5)
        # landing and stair to the upper door
        zf = fl(68, 3); e.box(-.9, 7.3, -2.1, 0, -4.4, .12, WH, skip="TBD"); z1 = fl(70.4, 0)
    up(b, ring(64.8, -.9, 66.904, 7.3), .12, CO); b.collide_quad((64.8, -.9, .12), (66.9, -.9, .12), (66.9, 7.3, .12), (64.8, 7.3, .12))
    for c in ([(64.8, -.9), (66.9, -.9)], [(66.9, .85), (66.9, 7.3)], [(66.9, 7.3), (64.8, 7.3)]): (a0, a1), (c0, c1) = c; b.collide_quad((a0, a1, -4), (c0, c1, -4), (c0, c1, 1.1), (a0, a1, 1.1))
    n = 14; rise = (.12 - fl(70.6, 0)) / n
    with b.at(66.904, -.05, .12, rot=90) as p: p.steps(1.62, n, rise, .285, CO, side_mat=WH)      # 4 mm before the face of the landing
    for y in (-.98, .88): 
        with b.at(66.9, 0, 0, rot=90) as p: p.slab([(0, .2), (0, -4.2), (-.285 * n - .1, -4.2), (-.285 * n - .1, .2 - rise * (n - .2)), (-.02, .2)], y - .07, y + .07, WH)
    R = dict(h=.98, r=.02, mat=PW, kind="bars", rails=5, post=1.7)
    b.handrail([(64.95, 7.22, .12), (66.82, 7.22, .12), (66.82, 1.0, .12)], **R); b.handrail([(64.95, -.83, .12), (66.82, -.83, .12)], **R)
    for y in (-.98, .88): b.handrail([(66.95, y, .2), (66.9 + .285 * n, y, .2 - rise * n + .05)], collide=True, **R)
    # entrance to the lower floor: white splayed cheeks, header, small ribbed roof
    F = fl(66, 23.7); d = b.walls([(65.6, 21.9), (65.6, 25.5)], .4, -4.4, WH, closed=False, name="lower door", shadow=False)[0]
    d.put(Door(1.9, 2.15, leaves=2, leaf=Leaf("gp", (.55,), handle="lever"), side=.4, mat="bronze_dark", frame=.07, depth=.1, use="stair"), d.L / 2, F)
    with b.at(64.8, 0, 0, rot=90) as e:
        for y in (21.8, 25.6): e.slab([(0, .4), (0, -4.4), (-5.25, -4.4), (-5.25, F + .02), (-2.45, .4)], y - .1, y + .1, WH); e.collide_box(y - .1, y + .1, -4.8, 0, -4, .4)
        e.box(21.9, 25.5, -2.5, -2.32, .3, .4, WH, skip="T"); e.box(21.35, 26.05, -2.95, 0, .4, .66, TR, skip="T")
        q = [(-2.95, .66), (0, 2.12)]; e.quad((21.35, -2.95, .66), (26.05, -2.95, .66), (26.05, 0, 2.12), (21.35, 0, 2.12), "metal_seam_white", tint=70)
        for y in (21.35, 26.05): t = [(y, -2.95, .66), (y, 0, .66), (y, 0, 2.12)]; e.poly(t if y > 22 else t[::-1], TR)
    b.note("WoodPEC: door under the small ribbed roof in the portico (entrance to the lower floor) is guessed, photographs show a dark opening whose white head is 0.6 m lower, probably over steps going down, which the drawn terrain does not allow; the three northern stone buttresses are guessed too")
    # white flank of the slope beside the portico
    b.slab([(-13.0, -7), (-13.0, slope(-13) + .22), (-2.62, slope(-2.62) + .22), (-2.62, -7)], 64.4, 65.0, WH); b.collide_quad((65.0, -13, -8), (65.0, -2.3, -8), (65.0, -2.3, slope(-2.3) + .22), (65.0, -13, slope(-13) + .22)); b.collide_quad((64.4, -13, -8), (65.0, -13, -8), (65.0, -13, slope(-13) + .22), (64.4, -13, slope(-13) + .22)); b.collide_quad((64.4, -13, slope(-13) + .22), (65.0, -13, slope(-13) + .22), (65.0, -2.3, slope(-2.3) + .22), (64.4, -2.3, slope(-2.3) + .22))
    b.collide_quad((-85.7, 41.3, -8), (-85.7, 18.5, -8), (-85.7, 18.5, -3.6), (-85.7, 41.3, -3.6)); b.collide_quad((-85.7, 18.5, -8), (-84.1, 18.5, -8), (-84.1, 18.5, -3.6), (-85.7, 18.5, -3.6))   # nobody stoops under the white slope


def small_caps(p, text, z, big, small, mat, raised=.03):
    """Capitals and small capitals on one line, centred at x = 0."""
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    fp = FontProperties(family="STIXGeneral", weight="bold"); cap = TextPath((0, 0), "H", size=100, prop=fp).get_extents().height
    adv = lambda t, h: (TextPath((0, 0), t + "|", size=100, prop=fp).get_extents().x1 - TextPath((0, 0), "|", size=100, prop=fp).get_extents().x1) * h / cap if t else 0
    run, x = [], 0.0
    for word in text.split(" "):
        if len(word) > 1 and word[1] != ".": parts = [(word[0], big), (word[1:], small)]
        else: parts = [(word, big)]
        for t, h in parts: q = adv(t, h) + .012 * len(t); run.append((t, h, x, q)); x += q
        x += .55 * small
    w = x - .55 * small
    for t, h, x0, q in run: p.letters(t, h, mat, x=x0 + q / 2 - w / 2, z=z, raised=raised, weight="bold", width=q - .02)
    return w


def stone_cap(b, stone, stucco):
    """Thin slab on the edge of the granite, double roll at the foot of the stucco above it."""
    b.sweep(stone, Profile().by(.045).by(0, .075).back(), TR, z=2.31, lod=ALL, tol=(0, .02, .2)); b.sweep(stucco, Profile().by(.045).torus(.055, .035, 3).torus(.045, .02, 3).back(), TR, z=2.385, lod=MID)


def tower(b):
    """Entrance tower: great arch on the east, unglazed opening in the north, band of windows under the eave; inside it an open porch with the arched glass wall."""
    fl = paved(b, 67.3, 75.5, 41.15, 48.75, "paver_brick", lambda x, y: PORCH(x), 4, 2); F = fl(75, 45); Fw = fl(67.4, 45)
    t = b.walls(ring(TX0, TY0, TX1, TY1), 13.25, [-3.4, -3.4, -3.4, 4.0], TAN, name="tower", thick=.42, inner=TAN); s, e, n, w = t
    e.put(Void(4.89, 9.9 - F, shape="round", depth=.42), e.u_of(TX1, 44.975), F); n.put(Void(1.87, 3.87, depth=.42), n.u_of(71.975, TY1), 6.51); s.put(Void(3.3, .27 - fl(71.6, 41), depth=.42), s.u_of(71.6, TY0), fl(71.6, 41))
    ST6 = Window(7.1, .6, Fixed(6, 1), mat=PW, glass="glass_dark", frame=.05, muntin=.05, depth=.1, use="hall", lod2=False); e.put(ST6, e.u_of(TX1, 45.3), 12.42)
    for f, sg in ((n, 1), (s, 1)):
        for x0, x1, c in ((71.05, 74.75, [.155, .33, .33, .155]), (67.5, 69.95, [.24, .52, .24]), (65.3, 67.0, [.5, .5]), (62.0, 64.8, [.2, .3, .3, .2])):
            m = np.cumsum(c)[:-1] - .5; f.put(Window(x1 - x0, .6, Fixed(1, 1), div_x=list(m * (x1 - x0) * (1 if f is s else -1)), mullion=.05, mat=PW, glass="glass_dark", frame=.05, depth=.1, use="hall", lod2=False), f.u_of((x0 + x1) / 2, TY0 if f is s else TY1), 12.42)
    w.put(ST6, w.u_of(TX0, 45.0), 12.42)
    for f in t:                                                                          # the row of windows under the eaves from afar
        with f.on(f.L / 2) as p: a = f.L / 2 - .55; p.quad((-a, -.04, 12.42), (a, -.04, 12.42), (a, -.04, 13.02), (-a, -.04, 13.02), "glass_dark", tint=150, lod=FAR)
    down(b, ring(67.3, 41.1, 74.95, 48.8), 12.2, TR); b.mark("light", 71, 45, 12, light="spot")
    for s_ in (-1, 1): a = np.linspace(0, np.pi / 2, 19); face(b, [(TX1 - .42, 44.975 + s_ * 2.436 * np.cos(q), 9.9 - 2.445 + 2.436 * np.sin(q)) for q in a] + [(TX1 - .42, 44.975, 9.97), (TX1 - .42, 44.975 + s_ * 2.446, 9.97)], (-1, 0, 0), TAN, lod=MID)   # corners above the great arch, seen from the porch
    # joints in the stucco
    for f, xs, zs in ((e, (), (5.2,)), (n, (71.99, 69.0, 66.2), (5.2,)), (s, (), ())):
        with f.on(0, 0) as p:
            for x in xs: u = f.u_of(x, TY1); joint(p, u, 2.5, u, 6.5 if abs(x - 71.99) < .1 else 12.3); joint(p, u, 10.4, u, 12.3) if abs(x - 71.99) < .1 else None
            for z in zs: joint(p, 0, z, e.u_of(TX1, 42.53), z) if f is e else joint(p, 0, z, f.u_of(70.6, TY1), z); joint(p, e.u_of(TX1, 47.42), z, f.L, z) if f is e else None
    with b.at(0, 41.23, 0, rot=180) as p:                                                 # south wall of the porch, seen from inside
        for z in (5.2, 4.42, 1.4, .9): joint(p, -74.85, z, -67.35, z)
        joint(p, -73.05, .25, -73.05, 12.1); joint(p, -70.0, .25, -70.0, 12.1)
    # arched glass wall at the back of the porch
    g = b.walls([(67.3, 41.15), (67.3, 48.75)], 12.2, Fw - .4, TAN, closed=False, name="porch glass", shadow=False)[0]
    z = [1.06, 1.62, 2.43, 3.91, 4.64, 5.48, 6.55, 7.95]; H = 9.05 - Fw; P1 = Panel(.5, .5, TR, .02) if False else None
    A = Leaf("g", (1,), handle="bar"); G = Fixed(4, 1); W = Window(3.92, H, G, shape="round", div_z=[q - Fw for q in z], mat=TR, frame=.08, mullion=.09, muntin=.07, glass="glass_curtain", depth=.14, use="lobby")
    g.put(W, g.u_of(67.3, 44.95), Fw)
    with b.at(67.3, 0, 0, rot=90) as p:
        for z0, z1 in ((1.06, 1.62), (4.64, 5.48)): p.box(43.03, 46.87, .03, .12, z0, z1, TR, skip="B", bevel=0, lod=MID)
        for y in (43.52, 44.48, 45.42, 46.4):                                              # four glass doors in two pairs
            p.box(y - .45, y + .45, .05, .1, Fw + .02, Fw + .14, "aluminium", skip="B", bevel=0, lod=FINE); p.box(y - .45, y + .45, .05, .1, 1.0 - .55, 1.0 - .45, "aluminium", skip="B", bevel=0, lod=FINE) if Fw < -2.5 else None
            sx = .36 if y in (43.52, 45.42) else -.36; p.pipe([(y + sx, .06, Fw + .85), (y + sx, .0, Fw + .85), (y + sx, .0, Fw + 1.25), (y + sx, .06, Fw + 1.25)], .013, "aluminium", n=(6, 0, 0), lod=FINE)
        p.box(43.03, 46.87, .04, .1, Fw + 2.2, Fw + 2.28, TR, skip="B", bevel=0, lod=MID)
        p.mark("door", 44.95, 0, Fw, w=3.6)
    # granite base with its jambs in the arch and in the passage to the portico
    J = 47.17; zb = -3.4; k = dict(collide=False)
    b.extrude([(73.08, 40.565), (75.44, 40.565), (75.44, 42.78), (74.72, 42.78), (74.72, 41.19), (73.08, 41.19)], zb, 2.32, ST, **k); b.extrude([(64.82, 40.565), (70.12, 40.565), (70.12, 41.19), (64.82, 41.19)], zb, 2.32, ST, **k)
    b.extrude([(70.12, 40.565), (73.08, 40.565), (73.08, 41.19), (70.12, 41.19)], .23, 2.32, ST, bottom=True, skip=(1, 3), **k); b.extrude([(74.72, J), (75.44, J), (75.44, 49.335), (70.55, 49.335), (70.55, 48.8), (74.72, 48.8)], zb, 2.32, ST, **k)
    for r in (ring(73.08, 40.565, 75.44, 41.19), ring(74.72, 40.565, 75.44, 42.78), ring(74.72, J, 75.44, 49.335), ring(64.82, 40.565, 70.12, 41.19)): b.collide_box(r[0][0], r[1][0], r[0][1], r[2][1], zb, 2.3)
    b.box(74.72 - .045, 75.44, 42.0, 42.78, 2.31, 2.385, TR, skip="LRFBD", lod=FINE) if False else None
    stone_cap(b, [(64.82, 40.565), (75.44, 40.565), (75.44, 42.78), (74.72, 42.78), (74.72, 41.23)], [(64.85, TY0), (TX1, TY0), (TX1, 42.53), (74.87, 42.53)])
    stone_cap(b, [(74.72, 48.67), (74.72, J), (75.44, J), (75.44, 49.335), (70.755, 49.335), (70.755, 60.765), (63.86, 60.765)], [(74.87, 47.42), (TX1, 47.42), (TX1, TY1), (SX1, TY1), (SX1, SY1), (SX0, SY1)])
    up(b, [(75.44, 40.565), (75.44, 42.78), (74.72, 42.78), (74.72, 40.565)], 2.38, TR); up(b, ring(74.72, J, 75.44, 49.335), 2.38, TR); up(b, ring(64.82, 40.565, 75.44, 40.85), 2.38, TR)
    paved(b, 75.5, 77.45, 42.7, 47.15, "paver_brick", APRON, 2, 2)
    paved(b, 77.45, 79.1, 42.7, 47.15, CO, APRON, 2, 2, skirt="E"); paved(b, 75.44, 79.1, 40.5, 42.7, CO, APRON, 4, 3, skirt="SEW"); paved(b, 75.44, 79.1, 47.15, 48.4, CO, APRON, 3, 2, skirt="NEW")


def sign(b):
    """Blank block north of the tower with the name of the building."""
    w = b.walls(ring(SX0, TY1, SX1, SY1), 9.75, [4.8, 1.9, 1.9, 4.8], TAN, name="sign", thick=.55, inner=CR); e, n = w[1], w[2]
    b.extrude([(SX0, 49.34), (70.755, 49.34), (70.755, 60.765), (SX0, 60.765)], -3.2, 2.32, ST, collide=True)
    b.sweep(ring(SX0, TY1, SX1, SY1), Profile().by(.035).by(0, .18).by(-.06).back(-.56).by(0, -.37), CR, z=9.64, closed=True, lod=ALL); up(b, ring(SX0, TY1, SX1, SY1), 9.45, BITUMEN, tint=64)
    with e.on(0, 0) as p:
        for y in (51.36, 53.65, 55.92, 58.2): u = e.u_of(SX1, y); joint(p, u, 2.5, u, 9.6)
        joint(p, 0, 5.2, e.L, 5.2)
    with n.on(0, 0) as p:
        for u in (2.2, 4.45): joint(p, u, 2.5, u, 9.6)
        joint(p, 0, 5.2, n.L, 5.2)
    with e.on(e.u_of(SX1, 54.775), 0) as p: small_caps(p, "GEORGE W. WOODRUFF", 3.93, .40, .275, "sign_dark"); small_caps(p, "P.E. CENTER", 3.40, .38, .27, "sign_dark")
    with e.on(.12, 9.3) as p: p.wall_light("pack", mat="aluminium")
    # curved planter at the corner
    with b.lod(MID): b.garden_wall([(70.9, 59.9), (72.2, 60.2), (73.1, 61.0), (73.5, 62.2), (73.2, 63.6), (72.2, 64.8), (70.6, 65.5), (68.6, 65.7)], -1.32, ST, thick=.35, coping=.07, coping_mat=ST)
    with b.lod(FAR): b.garden_wall([(70.9, 59.9), (73.2, 61.2), (72.9, 64.3), (68.6, 65.7)], -1.32, ST, thick=.35, coping=.07, coping_mat=ST, collide=False)
    b.poly([(x, y, -1.5) for x, y in ((70.8, 59.9), (72.2, 60.2), (73.1, 61.0), (73.5, 62.2), (73.2, 63.6), (72.2, 64.8), (70.6, 65.5), (68.6, 65.7), (66, 65.7), (66, 60.7), (70.7, 60.7))], "planting") if False else None


def north(b):
    """Low block of 1983 on the north side: panel band over granite, wide gutter behind the parapet, an open deck in the middle under a cantilevered upper storey."""
    X0, X1, Y1 = -68.2, 63.86, 69.48
    w = b.walls([(X1, 49.2), (X1, Y1), (X0, Y1), (X0, 55.2)], 5.05, None, TAN, closed=False, name="north"); e, n, o = w
    w.zone(-20, 2.62, ST); w.band(2.6, Profile().by(.09).by(0, .07).back(), TR)
    w.band(3.16, Profile().by(.07).by(0, 1.89).back(), TAN, tol=(0, .02, .2), gaps=[(n, n.u_of(-13.72, Y1), n.u_of(-15.28, Y1))])
    for x0, x1 in ((-57.05, -53.76), (-43.64, -40.49), (9.6, 11.8), (15.5, 18.9)): c = (x0 + x1) / 2; g = float(b.ground(c, 69.9)); n.put(Louver(.17) and Window(x1 - x0, 2.58 - g, Louver(.2), mat="louver", glass="louver", frame=.05, depth=.12), n.u_of(c, Y1), g + .02)
    with n.on(0, 0, -.074) as p:
        for x in np.arange(-65.2, 62, 3.05): u = n.u_of(x, Y1); joint(p, u, 3.18, u, 5.78)
    with b.at(-49.2, 70.4, float(b.ground(-49.2, 70.4)), rot=180) as p: p.box(-.05, .05, -.05, .05, -.2, .9, "aluminium", skip="TD", lod=MID); p.box(-.25, .25, -.13, .13, .75, 1.55, "metal_panel_light", lod=MID)
    # parapet from above: wide sloping top, gutter, second kerb, roof
    Y = Y1 + .07; GAP = (-15.28, -13.72)
    for xa, xb, ends in ((X0 - .07, GAP[0], 1), (GAP[1], X1 + .07, 0)):
        b.quad((xa, 68.25, 5.6), (xb, 68.25, 5.6), (xb, Y, 5.8), (xa, Y, 5.8), CR); b.quad((xb, Y, 5.05), (xa, Y, 5.05), (xa, Y, 5.8), (xb, Y, 5.8), TAN); b.quad((xa, 68.25, 5.05), (xb, 68.25, 5.05), (xb, 68.25, 5.6), (xa, 68.25, 5.6), WH)
        b.quad((xa, 67.7, 5.06), (xb, 67.7, 5.06), (xb, 68.25, 5.06), (xa, 68.25, 5.06), BITUMEN, tint=0); b.box(xa, xb, 67.45, 67.7, 5.05, 5.62, WH, skip="D", lod=(0, 1))
        x = xb if ends else xa; t = [(x, 67.45, 5.05), (x, Y, 5.05), (x, Y, 5.8), (x, 68.25, 5.6), (x, 67.45, 5.62)]; face(b, t, (1 if ends else -1, 0, 0), WH) if x in GAP else None; x = xa if ends else xb; face(b, [(x, 68.25, 5.05), (x, Y, 5.05), (x, Y, 5.8), (x, 68.25, 5.6)], (-1 if ends else 1, 0, 0), TAN)
        b.collide_quad((xb, Y, 5.05), (xa, Y, 5.05), (xa, Y, 6.8), (xb, Y, 6.8)); b.collide_quad((xa, 67.45, 5.05), (xb, 67.45, 5.05), (xb, 67.45, 6.6), (xa, 67.45, 6.6))
    # low roofs: they fall 0.3 m to the gutter; a kerb parts them from the deck on both sides
    for xa, xb in ((X0, -32.6), (3.4, X1)): b.quad((xa, 49.2, 5.53), (xb, 49.2, 5.53), (xb, 67.46, 5.22), (xa, 67.46, 5.22), BITUMEN, tint=0, lod=MID)
    up(b, ring(-32.0, 49.2, 2.8, 67.46), 5.3, BITUMEN, tint=10, lod=MID)
    for xa, xb in ((X0, -32.3), (3.1, X1)): b.quad((xa, 49.2, 5.53), (xb, 49.2, 5.53), (xb, 67.75, 5.215), (xa, 67.75, 5.215), BITUMEN, tint=0, lod=FAR)          # from afar the kerbs beside gutter and deck are left out: the roofs run on under them, or one looks through to the lawn
    up(b, ring(-32.3, 49.2, 3.1, 67.75), 5.3, BITUMEN, tint=10, lod=FAR)
    up(b, ring(*[GAP[0], 67.4, GAP[1], Y1]), 5.29, CO); b.collide_quad((-29.6, 60.6, 5.3), (.2, 60.6, 5.3), (.2, 69.5, 5.3), (-29.6, 69.5, 5.3))
    for x in (-32.6, 2.8): b.box(x, x + .6, 49.3, 67.45, 5.1, 6.0, CR, skip="D", collide=True, lod=(0, 1)); b.box(x, x + .6, 49.3, 67.75, 5.1, 6.0, CR, skip="DFB", lod=FAR)
    for x, ya in ((X0 - .08, 55.2), (X1 - .32, 60.8)): b.box(x, x + .4, ya, 68.25, 5.0, 5.8, WH, skip="D")
    # north wall of the hall above the low roof; the stair house stands before it with an open back, its roof is part of the strip
    TOP = 10.0; k = dict(closed=False, shadow=False, below=0)
    he = b.walls([(WX1, WY1), (20.5, WY1), (20.5, 55.6), (8.2, 55.6), (8.2, WY1), (BX1, WY1)], TOP, 5.1, TAN, name="hall north, east part", **k)
    hw = b.walls([(BX0, WY1), (-64.1, WY1), (-64.1, 55.2), (X0, 55.2)], TOP, 5.1, TAN, name="hall north, west part", **k)
    for f, xs in ((he[0], np.arange(23.3, 61, 3.05)), (he[2], np.arange(11.25, 20, 3.05)), (hw[0], np.arange(-62.2, -31, 3.05))):       # panel joints as on the wall below
        with f.on(0, 0) as p:
            for x in xs: u = f.u_of(x, WY1); joint(p, u, 5.3, u, TOP - .1)
    # north-west block, taller than the rest, and the open slot between it and the great roof, down to the ground
    b.walls(ring(-75.3, 48.1, X0, 55.2), 10.31, [-5.2, 9.0, -5.2, -5.2], TAN, name="north-west block", below=0); up(b, ring(-75.3, 48.1, X0, 55.2), 10.33, BITUMEN, tint=0); b.sweep(ring(-75.3, 48.1, X0, 55.2), Profile().by(.03).by(0, .13).back(-.42).by(0, -.08), CR, z=10.28, closed=True, lod=MID)
    b.walls([(-68.5, 48.1), (-68.5, 43.0), (WX0, 43.0), (WX0, 39.5)], [9.94, 9.34, 9.34], -5.2, TAN, name="slot and foot of the west wall", **k)[2].zone(-9, 12, CR)
    o = b.walls([(WX0, 39.5), (WX0, 6)], 9.34, -.5, CR, name="hall west", **k)[0]
    # the blind west wall takes the piers and the joints of the south side; a louvre over the cooling tower
    for y in np.linspace(.9, 41.8, 7): b.box(WX0 - .12, WX0, y - .35, y + .35, 1.0, 9.34, CR, skip="RTD", lod=(0, 1), bevel=0); b.box(WX0 - .22, WX0 - .12, y - .18, y + .18, 1.0, 9.34, CR, skip="RTD", lod=FINE, bevel=0)
    with o.on(0, 0) as p:
        joint(p, 0, 5.6, o.L, 5.6); joint(p, 0, 5.25, o.L, 5.25)
        for y in (4.3, 11.1, 17.9, 24.75, 31.6, 38.4): u = o.u_of(WX0, y); joint(p, u, 2.0, u, 9.3) if 0 < u < o.L else None
    g = -3.84; up(b, ring(WX0, 43.0, -68.5, 48.1), g, CO); b.collide_quad((WX0, 43.0, g), (-68.5, 43.0, g), (-68.5, 48.1, g), (WX0, 48.1, g))
    with b.at(-69.75, 48.1, g) as p: p.roof_door(w=1.0, h=2.1); p.box(-1.0, 1.0, -.95, 0, 2.38, 2.5, CR, skip="B")                                    # lidar: a flat cover 2.4 m over the ground at the closed end of the slot
    # flat strip with the roofs of the stair house and of the low corner, all on one level, and their parapets
    b.poly([(x, y, STRIP) for x, y in ((RW, 42.8), (TX0, 42.8), (TX0, 48.55), (19.9, 48.55), (19.9, 55.0), (8.8, 55.0), (8.8, 48.55), (BX1, 48.55), (BX1, BY0), (BX0, BY0), (BX0, 48.55), (-64.7, 48.55), (-64.7, 54.6), (X0, 54.6), (X0, 48.1), (RW, 48.1))], STRIPM, tint=70)
    for x0, x1, y0, y1, skip in ((-64.1, BX0, 48.55, WY1, "BLD"), (-64.7, -64.1, 48.55, 55.2, "BRD"), (X0, -64.7, 54.6, 55.2, "BRD"), (BX1, 8.2, 48.55, WY1, "BRD"), (8.2, 8.8, 48.55, 55.6, "BLD"), (8.8, 19.9, 55.0, 55.6, "BLRD"), (19.9, 20.5, 48.55, 55.6, "BRD"), (20.5, TX0, 48.55, WY1, "BLD")): b.box(x0, x1, y0, y1, 9.2, TOP, CR, skip=skip, bevel=0)
    b.box(-68.5, RW, 45.9, 48.1, 9.2, 9.94, CR, skip="LD", bevel=0, lod=(0, 1)); b.box(X0, RW, 48.1, 50.3, 9.2, 9.94, CR, skip="LD", bevel=0, lod=(0, 1)); b.box(-68.5, RW, 45.9, 50.3, 9.2, 9.94, CR, skip="LFBD", bevel=0, lod=FAR)
    # upper storey over the open deck
    r = ring(BX0, BY0, BX1, BY1); v = b.walls(r, 9.7, [9.0, 7.97, 7.97, 7.97], TAN, name="deck storey", below=0, collide=False); down(b, ring(BX0, WY1, BX1, BY1), 7.97, WH); up(b, r, 9.64, BITUMEN, tint=70); b.sweep(r, Profile().by(.03).by(0, .16).back(-.5).by(0, -.18), CR, z=9.66, closed=True, lod=MID)
    b.poly([(x, y, 9.72) for x, y in ring(BX0 - .03, BY0 - .03, BX1 + .03, BY1 + .03)], CR, holes=[[(x, y, 9.72) for x, y in ring(BX0 + .47, BY0 + .47, BX1 - .47, BY1 - .47)]], lod=FAR)
    for x, y in ((-20.8, 58.1), (-8.3, 58.1), (-20.8, 51.2), (-8.3, 51.2)):                # its four glass pyramids from afar; near by roofs/woodpec.json draws them, whose far stage would be a light grey box
        q = [(x + 1.73 * i, y + 1.63 * j, 9.64) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; [b.poly([q[n], q[(n + 1) % 4], (x, y, 10.78)], "glass_dark", tint=98, lod=FAR) for n in range(4)]
    with v[2].on(0, 0) as p:
        for x in np.arange(BX0 + 3.03, BX1 - 1, 3.03): u = v[2].u_of(x, BY1); joint(p, u, 7.97, u, 9.66)
    d = b.walls([(BX1, 60.6), (BX0, 60.6)], 7.97, 5.3, TAN, closed=False, name="deck back", shadow=False, below=0)[0]
    d.put(Curtain(24, 2.45, 16, 1, mat="bronze_dark", glass="glass_dark", use="hall"), d.L / 2, 5.45)
    for x in (BX0 + .2, BX1 - .2): b.box(x - .2, x + .2, 60.6, 67.4, 5.3, 7.97, TAN, skip="TD", collide=True)
    for q in ([(BX1, WY1), (BX1, 60.6)], [(BX0, 60.6), (BX0, WY1)]):                        # the two ends of the room behind the deck: dark glass as on its front; the oblique photograph shows them dark under the overhang
        f = b.walls(q, 7.97, 5.3, TAN, closed=False, name="deck end", shadow=False, below=0)[0]; f.put(Curtain(10.4, 2.45, 7, 1, mat="bronze_dark", glass="glass_dark", use="hall"), f.L / 2, 5.45)
    b.handrail([(-29.4, 67.58, 5.62), (0, 67.58, 5.62)], h=1.0, r=.022, mat=PW, kind="bars", rails=4, post=2.2)
    b.note("WoodPEC north side: position of the outside stair from the lidar, its steps and the slanting panels beside it from one oblique photograph; in the eastern half of the wall (x 0..64) only the two louvres have been seen, from the air")


def north_stair(b):
    """Free-standing double stair on the lawn: two flights meet on a landing, a third one bridges to the deck; white solid sides (lidar)."""
    zd, zl, xc = 5.3, 3.58, -14.5; g = lambda x: float(b.ground(x, 72.5)); W0, W1 = 71.3, 73.7                       # inner faces of the side walls
    up(b, ring(-16.3, W0, -12.7, W1), zl, CO); down(b, ring(-16.3, W0, -12.7, W1), zl - .28, WH); b.collide_quad((-16.3, W0, zl), (-12.7, W0, zl), (-12.7, W1, zl), (-16.3, W1, zl))
    for x, rot, s in ((-16.3, -90, -1), (-12.7, 90, 1)):
        xe = x + s * 6.1; n = 17; r = (zl - g(xe) - .005) / n; run = .375
        with b.at(x, 72.5, zl, rot=rot) as p: p.steps(2.4, n, r, run, CO, below=.3)
        xe = x + s * run * n; T = lambda q: zl + 1.02 - (q - x) * s * r / run if (q - x) * s > 0 else zl + 1.02
        for ya, yb, inner in ((W1, W1 + .3, 0), (W0 - .3, W0, 1)):
            xa = xc if not inner else xc + s * .78; Z = [(xa, zl + 1.02 if inner else zl + 1.08), (x, zl + 1.02), (xe, g(xe) + 1.02), (xe + s * .35, g(xe) + .86), (xe + s * .35, g(xe) - .5), (xa, g(xa) - .5)]
            for q, l in ((Z, MID), (Z[:2] + [(xe + s * .35, g(xe) + .9)] + Z[4:], FAR)):
                for y, side in ((yb, 1), (ya, -1)): face(b, [(u, y, z) for u, z in q], (0, side, 0), WH, lod=l)
                for (u0, z0), (u1, z1) in zip(q[:-2], q[1:-1]): face(b, [(u0, ya, z0), (u1, ya, z1), (u1, yb, z1), (u0, yb, z0)], (s * .5, 0, 1), WH, lod=l)
            for y in (ya, yb): b.collide_quad((xa, y, zl - .5), (x, y, zl - .5), (x, y, zl + 1.02), (xa, y, zl + 1.02)); b.collide_quad((x, y, -.5), (xe + s * .35, y, -.5), (xe + s * .35, y, g(xe) + .9), (x, y, zl + 1.02))
    # third flight, up to the deck
    n = 10; r = (zd - zl) / n; run = .31; y0 = W0 - run * (n - 1) - .02
    with b.at(xc, y0, zd, rot=180) as p: p.steps(1.56, n, r, run, CO, below=.0)
    S = lambda y: zl + 1.02 + (W0 - y) * r / run
    for xa, xb in ((-15.73, -15.276), (-13.724, -13.27)):
        t = [(W0 + .02, zl + 1.02), (69.5, S(69.5)), (69.5, S(69.5) - 1.42), (W0 + .02, zl - .3)]; b.slab(t, xa, xb, WH); b.collide_box(xa, xb, 69.5, W0, 3, 6)
    b.quad((-15.3, 69.5, S(69.5) - 1.42), (-13.7, 69.5, S(69.5) - 1.42), (-13.7, W0, zl - .3), (-15.3, W0, zl - .3), WH)
    # below the panel band on both sides of it: white cheek walls and dark ribbed slanting panels over the area behind
    for x, s in ((-25.5, 1), (-3.5, -1)):
        gg = float(b.ground(x, 70.8)); cw = [(69.44, 3.14), (69.44, gg - .4), (71.75, gg - .4), (71.75, gg + .06)]; b.slab(cw, x - .11, x + .11, WH, lod=MID)
        for xx, d in ((x - .11, -1), (x + .11, 1)): face(b, [(xx, *v) for v in cw], (d, 0, 0), WH, lod=FAR)
        face(b, [(x - .11, *cw[0]), (x + .11, *cw[0]), (x + .11, *cw[3]), (x - .11, *cw[3])], (0, 1, 1), WH, lod=FAR); b.collide_box(x - .1, x + .1, 69.4, 71.6, gg - .4, gg + 1.6)
        xa, xb = sorted((x + s * .11, x + s * 8.6)); b.quad((xb, 70.15, 1.85), (xa, 70.15, 1.85), (xa, 69.42, 3.1), (xb, 69.42, 3.1), "roof_metal", tint=150); b.box(xa, xb, 69.45, 70.12, gg - .4, 1.85, "louver", skip="TD"); b.collide_box(xa, xb, 69.4, 70.15, gg - .4, 1.85); b.collide_quad((xb, 70.15, 1.85), (xa, 70.15, 1.85), (xa, 69.42, 3.1), (xb, 69.42, 3.1))


def closed(b):
    """Where the visitor could step behind the picture: an upright face and a floor behind the head of every slope and of the stands, floor, back wall, parapet and closed gate of the balcony."""
    for xa, xc, y, z in ((-77.85, -72.2, -2.58, slope(-2.6)), (-72.2, -32.9, -2.2, 1.55), (-32.9, -18.0, -2.58, slope(-2.6)), (XI(-2.6), 64.8, -2.58, slope(-2.6))):
        b.collide_quad((xa, y - .05, z), (xc, y - .05, z), (xc, y + 1.35, z), (xa, y + 1.35, z)); b.collide_quad((xa, y, z - .6), (xc, y, z - .6), (xc, y, 3.3), (xa, y, 3.3))
    b.collide_quad((-77.87, 12.7, 2.0), (-76.4, 12.7, 2.0), (-76.4, 41.3, 2.0), (-77.87, 41.3, 2.0))
    b.collide_quad((-18.0, -7.12, -3.22), (XI(-7.12), -7.12, -3.22), (XI(-2.6), -2.6, -3.22), (-18.0, -2.6, -3.22))
    b.collide_quad((XS(-7.6) + .5, -7.6, -3.22), (XI(-7.6), -7.6, -3.22), (XI(-7.1), -7.1, -3.22), (XS(-7.1) + .5, -7.1, -3.22))
    for x in (-15.28, -13.72): b.collide_quad((x, 67.45, 5.05), (x, 69.55, 5.05), (x, 69.55, 6.8), (x, 67.45, 6.6))
    b.collide_quad((-18.0, -2.75, -3.3), (XI(-2.75), -2.75, -3.3), (XI(-2.75), -2.75, -1.1), (-18.0, -2.75, -1.1)); b.collide_quad((-18.0, -7.05, -4.1), (XS(-7.05) + .5, -7.05, -4.1), (XS(-7.05) + .5, -7.05, -2.3), (-18.0, -7.05, -2.3))
    b.collide_quad((XS(-6.9) + .5, -6.9, -3.3), (XI(-6.9), -6.9, -3.3), (XI(-6.9), -6.9, -2.27), (XS(-6.9) + .5, -6.9, -2.27))


def build():
    b = Building("woodpec", "George W. Woodruff P.E. Center", osm=["way/42614607", "lidar/5559"], origin=(-150, 250), angle=0, floors=(-7.75, -2.0, 1.5, 5.5)); b.thrift = "far"
    roofs(b); south_wall(b); parapet(b); slopes(b); bleachers(b); entrance(b); foot_east(b); portico(b); tower(b); sign(b); north(b); north_stair(b); closed(b)
    return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 2000), check="--check" in sys.argv)
